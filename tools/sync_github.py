"""Validate this library; --push explicitly commits and fast-forward pushes it."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile
import sys

ROOT=Path(__file__).resolve().parents[1]

def run(args,capture=False):
    result=subprocess.run(args,cwd=ROOT,text=True,encoding='utf-8',capture_output=capture)
    if result.returncode:
        if capture:print(result.stderr,file=sys.stderr)
        raise SystemExit(result.returncode)
    return result.stdout if capture else ''

def reject_private_paths(names):
    forbidden = []
    for name in names:
        normalized = name.replace('\\', '/')
        parts = PurePosixPath(normalized.casefold()).parts
        if any(part in {'.local', '.local-sync', 'backups', 'plugins', '.git'}
               or (part.startswith('.env') and part != '.env.example')
               or part.endswith(('.key', '.pem')) for part in parts):
            forbidden.append(name)
    if forbidden:
        raise SystemExit('Private paths selected for synchronization: ' + ', '.join(forbidden))

def validator_python(root):
    try:
        runtime = json.loads((root / '.local/runtime.json').read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        return sys.executable
    configured = runtime.get('python')
    if not configured:
        return sys.executable
    return str(root / configured)


def reject_private_history(revision_range):
    history_paths = run(
        ['git', '--no-replace-objects', 'log', '--format=', '--name-only', '-z', '--no-renames', '-m',
         '--diff-filter=ACMRTUXB', revision_range, '--'],
        capture=True,
    )
    reject_private_paths(filter(None, history_paths.split('\x00')))


PRIVATE_TEXT = re.compile(
    r"[a-z]:[/\\]+(?:users[/\\]+18480|ai-home|ai-orca)(?![\w-])"
    r"|\b(?:sk-[\w-]{12,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[\w]{20,})"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----",
    re.IGNORECASE,
)


BINARY_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
                             ".pdf", ".zip", ".woff2", ".exe", ".ttf", ".otf"})


def scan_blob_for_secrets(name, blob):
    if Path(name).suffix.casefold() in BINARY_SUFFIXES and b"\0" in blob and not blob.startswith((b"\xff\xfe", b"\xfe\xff")):
        return
    if blob.startswith((b"\xff\xfe", b"\xfe\xff")):
        variants = [blob.decode("utf-16", errors="replace")]
    else:
        variants = [blob.decode("utf-8-sig", errors="replace"), blob.decode("latin-1")]
        if b"\0" in blob:
            stripped = blob.replace(b"\0", b"")
            variants.extend((stripped.decode("utf-8", errors="replace"), stripped.decode("latin-1"),
                             blob.decode("utf-16-le", errors="replace"),
                             blob.decode("utf-16-be", errors="replace")))
    for content in variants:
        for line_number, line in enumerate(content.splitlines(), 1):
            if PRIVATE_TEXT.search(line):
                raise SystemExit(f"{name}:{line_number}: private path or credential pattern in text")


def scan_history_blobs(revision):
    raw = subprocess.check_output(
        ["git", "--no-replace-objects", "log", "--format=", "--raw", "-z", "--no-renames",
         "--no-abbrev", "--root", "-m", "--diff-filter=ACMRTUXB", revision, "--"], cwd=ROOT,
    )
    records = iter(raw.rstrip(b"\0").split(b"\0")) if raw else iter(())
    seen = set()
    for record in records:
        if not record.strip():
            continue
        _, mode, _, oid, _ = record.lstrip(b"\n").split()
        name = next(records).decode("utf-8")
        reject_private_paths([name])
        if mode == b"160000":
            if name.casefold().startswith("skills/"):
                raise SystemExit(f"{name}:1: embedded repository in skills history")
            continue
        # Binary aliases do not mark the OID scanned for a later text alias.
        key = (oid, Path(name).suffix.casefold() in BINARY_SUFFIXES and mode != b"120000")
        if key in seen:
            continue
        blob = subprocess.check_output(["git", "--no-replace-objects", "cat-file", "blob", oid.decode("ascii")],
                                       cwd=ROOT)
        scan_blob_for_secrets(name if mode != b"120000" else name + ".symlink", blob)
        seen.add(key)


def validate_push_tree(oid, *, lock_only=False):
    with tempfile.TemporaryDirectory(prefix="skills-push-") as folder:
        archive = Path(folder) / "tree.tar"
        target = Path(folder) / "tree"
        target.mkdir()
        with archive.open("wb") as stream:
            subprocess.run(["git", "--no-replace-objects", "archive", oid], cwd=ROOT, stdout=stream, check=True)
        with tarfile.open(archive) as bundle:
            bundle.extractall(target, filter="data")
        # Load code and dependencies from the trusted working checkout. Give the
        # trusted entry point the exported filename so its root is the pushed tree.
        launcher = (
            "from pathlib import Path; import sys; "
            "source, entry, *args = sys.argv[1:]; "
            "sys.path.insert(0, str(Path(source).parent)); sys.argv = [entry, *args]; "
            "exec(compile(Path(source).read_bytes(), source, 'exec'), "
            "{'__name__': '__main__', '__file__': entry})"
        )
        if lock_only:
            verify_lock = (
                "from pathlib import Path; import json,sys; "
                "sys.path.insert(0, sys.argv[1]); from validate_library import build_lock; "
                "root = Path.cwd(); "
                "actual = json.loads((root / 'catalog/content-lock.json').read_text(encoding='utf-8')); "
                "sys.exit(0 if actual['skills'] == build_lock(root)['skills'] else 'stale content-lock.json')"
            )
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", verify_lock, str(ROOT / "tools")],
                           cwd=target, check=True)
            return
        checks = [("validate_library.py", []),("build_mobile_bundle.py", ["--check"]),
                           ("build_function_project.py", ["--check"]),
                           ("audit_local_skills.py", ["--layout", str(ROOT / ".local/agent-links.json"),
                                                     "--installed-root", str(ROOT)])]
        for script, options in checks:
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c", launcher,
                            str(ROOT / "tools" / script), str(target / "tools" / script), *options],
                           cwd=target, check=True)


def reject_non_deleted_candidates(paths):
    deleted = set(run(["git", "ls-files", "--deleted", "-z"], capture=True).split("\0"))
    reject_private_paths(name for name in paths if name not in deleted)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Read-only validation and status (default)')
    mode.add_argument('--push',action='store_true',help='Validate, fetch, commit reviewed working-tree changes, and push HEAD to main')
    parser.add_argument('--message',default='Update personal skill library')
    args=parser.parse_args()
    python = validator_python(ROOT)
    for script,extra in [('validate_library.py',[]),('build_mobile_bundle.py',['--check']),('build_function_project.py',['--check'])]:
        run([python,'-X','utf8',str(ROOT/'tools'/script),*extra])
    if (ROOT/'.local/agent-links.json').exists():run([python,'-X','utf8',str(ROOT/'tools/audit_local_skills.py')])
    run(['git','status','--short'])
    if not args.push:
        print('Read-only checks passed. Review git diff; use --push to commit and push.')
        return
    # A normal fast-forward push preserves remote history. No auto-merge/reset.
    run(['git','fetch','origin','main'])
    run(['git','merge-base','--is-ancestor','origin/main','HEAD'])
    reject_private_history('origin/main..HEAD')
    candidate_paths = run(
        ['git', 'ls-files', '-z', '--modified', '--deleted', '--others', '--exclude-standard'],
        capture=True,
    ).rstrip('\x00').split('\x00')
    candidate_paths = sorted(set(filter(None, candidate_paths)))
    staged_additions = ['git', 'diff', '--cached', '--no-renames', '--diff-filter=ACMRTUXB', '--name-only', '-z']
    reject_non_deleted_candidates(candidate_paths)
    reject_private_paths(filter(None, run(staged_additions, capture=True).split('\x00')))
    for offset in range(0, len(candidate_paths), 25):
        run(['git', '--literal-pathspecs', 'add', '--', *candidate_paths[offset:offset + 25]])
    reject_private_paths(filter(None, run(staged_additions, capture=True).split('\x00')))
    names = run(['git', 'diff', '--cached', '--name-only'], capture=True).splitlines()
    run(['git','-c','core.whitespace=-blank-at-eol,-blank-at-eof,space-before-tab','diff','--cached','--check'])
    if names:run(['git','commit','--quiet','-m',args.message])
    run(['git','push','origin','HEAD:main'])
    print('Published commit '+run(['git','rev-parse','HEAD'],capture=True).strip())

if __name__=='__main__':main()
