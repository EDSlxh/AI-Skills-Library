"""Validate skill packages, catalog, navigation and content integrity (read-only)."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import hashlib
import json
import re
import sys
import argparse
import tempfile


# Item 284 e3855. Matt Pocock upstream tree 558baad362af1352fb24c7998d758ba15ed8d581.
CLAUDE_NATIVE_ENTRIES = {
    'skills/grill-with-docs/SKILL.md': ('7de372c13488f1ee96cc11cd8907b56b6809cc93eef776eeddd37de6b6cbe3fe', None),
    'skills/handoff/SKILL.md': ('b6976f8159ee2d55c4810f955bbf6e16183c80ffcaff6f9627c0d7b6fa96fb05', 'What will the next session be used for?'),
    'skills/implement-spec/SKILL.md': ('345e208863ad4a5404e0a323b2db3b1d974993e1e9f1c49b3044e835a75d3db0', None),
    'skills/implement/SKILL.md': ('0e058861263cb768724e3bbe1a768e10e414268a3a3c617911cd9a8674f6ab69', None),
    'skills/improve-codebase-architecture/SKILL.md': ('8617e4fe3fcbf5d5bcdd21999165cf72573c25b61e545779c84acdd76c8309f2', None),
    'skills/retro/SKILL.md': ('627dbb53d8d985bac9c0b13013e0f343ae975edd8ab0a213f6a18c649f2ff0e1', None),
    'skills/setup-matt-pocock-skills/SKILL.md': ('f127d9014f637ee69c6544477c81835fa675da82490e06aff6d3e6028092cacd', None),
    'skills/teach/SKILL.md': ('daddaa2b6bfad40135e2b422be1b9a6e8b240552d39177264c56ead9b3284add', 'What would you like to learn about?'),
    'skills/to-questionnaire/SKILL.md': ('b5eb929842ee0e93d867c5e906d183d350f2f2d149eaeaa86967d94d8eda1d3b', None),
    'skills/to-spec/SKILL.md': ('43ad9cf318e5e7d3d1fa360253a37021796dc87a0c2e595ad262661a10f85088', None),
    'skills/to-tickets/SKILL.md': ('d952e2e773ace0bf72e06356d37e375f06e7e89c6071668699b3f6dffb3543c1', None),
    'skills/triage/SKILL.md': ('917b0baf74be583e74f110857ed45df2766617f75c00baf61fd136d7af515edf', None),
    'skills/wait-what/SKILL.md': ('d961bb37defd975c539427edb8f450cdbccdcdd552e213c1ece46676a7970905', None),
    'skills/wayfinder/SKILL.md': ('b607096a028c2c22e51d332beca34f31ae03c51a52d2e4c6aed3a2e7561ac514', None),
}


def validate_entry(root, folder, entry, validate_skill):
    from skills_ref.errors import ParseError
    from skills_ref.parser import parse_frontmatter

    pin = CLAUDE_NATIVE_ENTRIES.get(entry.relative_to(root).as_posix())
    if pin is None:
        return validate_skill(folder)

    expected_hash, expected_hint = pin
    data = entry.read_bytes()
    if entry.resolve() != entry or hashlib.sha256(data).hexdigest() != expected_hash:
        return ["Claude Code exception requires the exact pinned original at this path"]

    text = data.decode("utf-8")
    try:
        fields, _ = parse_frontmatter(text)
    except ParseError as error:
        return [str(error)]
    header, separator, body = text.removeprefix("---\n").partition("\n---\n")
    if (not text.startswith("---\n") or not separator
            or fields.get("disable-model-invocation") != "true"
            or len(re.findall(r"^disable-model-invocation: true$", header, re.M)) != 1):
        return ["Claude Code exception requires top-level literal Boolean true"]
    hint_present = "argument-hint" in fields
    hint = fields.get("argument-hint")
    hint_lines = re.findall(r"^argument-hint: (.+)$", header, re.M)
    if (hint_present != (expected_hint is not None) or hint != expected_hint
            or (hint_present and (not isinstance(hint, str) or not hint.strip()
                or len(hint_lines) != 1 or hint_lines[0][0] not in "'\""))):
        return ["Claude Code exception requires the pinned argument-hint"]

    # Remove only explicitly checked keys. Let skills-ref reject everything else.
    projected_header = re.sub(r"(?m)^(?:disable-model-invocation|argument-hint): [^\n]+\n?", "", header)
    with tempfile.TemporaryDirectory(prefix="skills-claude-validation-") as temp:
        projected = Path(temp) / folder.name
        projected.mkdir()
        (projected / "SKILL.md").write_text(
            "---\n" + projected_header + separator + body, encoding="utf-8", newline="\n")
        return validate_skill(projected)


def digest(path):
    data = path.read_bytes()
    # Match the repository's text=auto/eol=lf policy across Windows and Unix.
    if b'\0' not in data:
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def package_hashes(folder):
    return {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')}


def build_lock(root):
    entries = json.loads((root / 'skills.json').read_text(encoding='utf-8'))['skills']
    for e in entries:
        if e['path'] != f"skills/{e['name']}" or not (root / e['path']).resolve().is_relative_to(root):
            raise ValueError('Noncanonical skill path')
    return {'algorithm': 'sha256; CRLF normalized to LF for files without NUL bytes',
            'skills': {e['name']: package_hashes(root / e['path']) for e in entries}}


def validate(root, *, refresh_lock=False):
    from skills_ref import validate as validate_skill
    errors = []
    catalog = json.loads((root / 'skills.json').read_text(encoding='utf-8'))
    entries = catalog['skills']
    names = [e['name'] for e in entries]
    if len(names) != len(set(names)):
        errors.append('Duplicate names in skills.json')
    declared = set()
    categories = {c['id'] for c in catalog['categories']}
    lock_path = root / 'catalog/content-lock.json'
    content = build_lock(root) if refresh_lock else json.loads(lock_path.read_text(encoding='utf-8'))
    lock = content['skills']
    for e in entries:
        name = e['name']
        folder = root / e['path']
        entry = root / e['entrypoint']
        if e['path'] != f'skills/{name}' or entry != folder / 'SKILL.md':
            errors.append(f'{name}: noncanonical path')
        if e['category'] not in categories:
            errors.append(f'{name}: unknown category')
        for message in validate_entry(root, folder, entry, validate_skill):
            errors.append(f'{name}: {message}')
        declared.add(entry.resolve())
        text = entry.read_text(encoding='utf-8')
        if not re.search(r'^name:\s*' + re.escape(name) + r'\s*$', text, re.M):
            errors.append(f'{name}: name mismatch')
        expected = lock.get(name, {})
        actual = package_hashes(folder)
        if expected != actual:
            errors.append(f'{name}: stale content-lock.json; review changes and regenerate hashes')
    discovered = {p.resolve() for p in (root / 'skills').rglob('SKILL.md')}
    if discovered != declared:
        errors.append('Discovered SKILL.md entries differ from catalog (nested/extra/missing entry)')
    index = (root / 'SKILLS.md').read_text(encoding='utf-8')
    for e in entries:
        if f"]({e['entrypoint']})" not in index:
            errors.append(f"{e['name']}: missing classified index link")
    # Check navigation and actual Markdown references, excluding examples inside fences.
    docs = [root / x for x in ['README.md', 'SKILLS.md', 'AI-USAGE.md', 'AGENTS.md',
            'CONTRIBUTING.md', 'docs/SOURCES.md', 'docs/SYNC-2026-11-15.md', 'docs/mobile-setup.md']]
    docs += list((root / 'skills').rglob('*.md'))
    links = 0
    for p in docs:
        text = re.sub(r'```.*?```', '', p.read_text(encoding='utf-8'), flags=re.S)
        text = re.sub(r'`[^`\n]+`', '', text)
        for raw in re.findall(r'!?\[[^\]\n]*\]\(([^)\n]+)\)', text):
            target = raw.strip('<>')
            if any(c in target for c in ['{', '}', '<', '>', '*', ' ']):
                continue
            url = urlsplit(target)
            if url.scheme or target.startswith(('#', '//')) or not url.path:
                continue
            links += 1
            resolved = (p.parent / unquote(url.path)).resolve()
            if not resolved.is_relative_to(root) or not resolved.exists():
                errors.append(f'{p.relative_to(root).as_posix()}: missing relative link: {target}')
    if not (entries and discovered and links > 0):
        errors.append('Empty validation baseline: expected catalog entries, discovered skills and relative links')
    if refresh_lock and not errors:
        lock_path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'skills':len(entries), 'categories':len(categories), 'markdown_links_checked':links,
                      'errors':errors}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--write-lock', action='store_true', help='After reviewing package edits, refresh their integrity hashes before validation')
        args = parser.parse_args()
        root = Path(__file__).resolve().parents[1]
        sys.exit(validate(root, refresh_lock=args.write_lock))
    except ImportError:
        raise SystemExit('Use the pinned validator Python from .local/runtime.json with requirements-validation.txt installed')
