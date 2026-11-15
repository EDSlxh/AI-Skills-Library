"""Audit this machine's personal-skill links without modifying files."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]

def audit(layout_path):
    layout=json.loads(layout_path.read_text(encoding='utf-8-sig'))
    manifest=json.loads((ROOT/'skills.json').read_text(encoding='utf-8'))
    expected={e['name'] for e in manifest['skills']}
    canonical=(ROOT/'skills').resolve()
    errors=[]; aliases=[]; physical=defaultdict(set)
    for forbidden in layout.get('duplicate_discovery_roots',[]):
        p=Path(forbidden)
        if p.exists() and any(p.glob('*/SKILL.md')):
            errors.append(f'Redundant discovery root recreates same-name warnings: {p}')
    for link in layout['links']:
        p=Path(link['path']);target=Path(link['target'])
        if not (p.is_symlink() or getattr(p,'is_junction',lambda:False)()):errors.append(f'Expected directory link: {p}')
        if not p.exists() or p.resolve()!=target.resolve():errors.append(f'Wrong or missing link target: {p}')
        if link['kind']!='agent-skills-root':continue
        if p.resolve()!=canonical:errors.append(f'Skill root does not resolve to this Git working copy: {p}')
        found=set()
        for entry in p.glob('*/SKILL.md'):
            text=entry.read_text(encoding='utf-8-sig')
            match=re.search(r'^name:\s*([a-z0-9-]+)\s*$',text,re.M)
            if not match:errors.append(f'Unreadable name: {entry}');continue
            name=match.group(1);found.add(name);physical[name].add(str(entry.resolve()))
        if found!=expected:errors.append(f'Catalog mismatch at {p}: missing={sorted(expected-found)}, extra={sorted(found-expected)}')
        aliases.append({'root':str(p),'skills':len(found),'target':str(p.resolve())})
    legacy=Path.home()/'.codex/skills'
    for entry in legacy.glob('*/SKILL.md'):
        if entry.parent.name=='.system':continue
        text=entry.read_text(encoding='utf-8-sig');match=re.search(r'^name:\s*([a-z0-9-]+)\s*$',text,re.M)
        if match:physical[match.group(1)].add(str(entry.resolve()))
        errors.append(f'Legacy Codex personal entry should not duplicate the shared root: {entry}')
    real_main_entries=list(canonical.rglob('SKILL.md'))
    if len(real_main_entries)!=len(expected):errors.append('Unexpected nested or missing SKILL.md in master')
    duplicates={k:sorted(v) for k,v in physical.items() if len(v)>1}
    if duplicates:errors.append('Multiple physical entries exist for the same personal skill')
    report={'master':str(ROOT),'personal_skills':len(expected),'active_alias_roots':len(aliases),
        'unique_physical_entries':len({v for values in physical.values() for v in values}),
        'duplicate_real_copies':duplicates,'aliases':aliases,'errors':errors,
        'scope':'registered personal installation roots; system/plugin skills and archival ZIPs excluded'}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 1 if errors else 0

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layout',type=Path,default=ROOT/'.local/agent-links.json')
    args=parser.parse_args()
    if not args.layout.is_file():raise SystemExit('No local link layout: establish links for this machine, then provide --layout with their recorded paths.')
    sys.exit(audit(args.layout))
