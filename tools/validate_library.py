"""Validate skill packages, catalog, navigation and content integrity (read-only)."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import hashlib
import json
import re
import sys
import argparse


def digest(path):
    data = path.read_bytes()
    # Match the repository's text=auto/eol=lf policy across Windows and Unix.
    if b'\0' not in data:
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def package_hashes(folder):
    return {p.relative_to(folder).as_posix(): digest(p) for p in sorted(folder.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc', '.pyo')}


def write_lock(root):
    entries = json.loads((root / 'skills.json').read_text(encoding='utf-8'))['skills']
    for e in entries:
        if e['path'] != f"skills/{e['name']}" or not (root / e['path']).resolve().is_relative_to(root):
            raise ValueError('Noncanonical skill path')
    content = {'algorithm': 'sha256; CRLF normalized to LF for files without NUL bytes',
               'skills': {e['name']: package_hashes(root / e['path']) for e in entries}}
    (root / 'catalog/content-lock.json').write_text(json.dumps(content, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def validate(root):
    from skills_ref import validate as validate_skill
    errors = []
    catalog = json.loads((root / 'skills.json').read_text(encoding='utf-8'))
    entries = catalog['skills']
    names = [e['name'] for e in entries]
    if len(names) != len(set(names)):
        errors.append('Duplicate names in skills.json')
    declared = set()
    categories = {c['id'] for c in catalog['categories']}
    lock = json.loads((root / 'catalog/content-lock.json').read_text(encoding='utf-8'))['skills']
    for e in entries:
        name = e['name']
        folder = root / e['path']
        entry = root / e['entrypoint']
        if e['path'] != f'skills/{name}' or entry != folder / 'SKILL.md':
            errors.append(f'{name}: noncanonical path')
        if e['category'] not in categories:
            errors.append(f'{name}: unknown category')
        for message in validate_skill(folder):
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
    print(json.dumps({'skills':len(entries), 'categories':len(categories), 'markdown_links_checked':links,
                      'errors':errors}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--write-lock', action='store_true', help='After reviewing package edits, refresh their integrity hashes before validation')
        args = parser.parse_args()
        root = Path(__file__).resolve().parents[1]
        if args.write_lock:
            write_lock(root)
        sys.exit(validate(root))
    except ImportError:
        raise SystemExit('Install the pinned validator: python -m pip install -r requirements-validation.txt')
