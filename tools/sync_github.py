"""Validate this library; --push explicitly commits and fast-forward pushes it."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def run(args,capture=False):
    result=subprocess.run(args,cwd=ROOT,text=True,encoding='utf-8',capture_output=capture)
    if result.returncode:
        if capture:print(result.stderr,file=sys.stderr)
        raise SystemExit(result.returncode)
    return result.stdout.strip() if capture else ''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='Read-only validation and status (default)')
    mode.add_argument('--push',action='store_true',help='Validate, fetch, commit reviewed working-tree changes, and push HEAD to main')
    parser.add_argument('--message',default='Update personal skill library')
    args=parser.parse_args()
    for script,extra in [('validate_library.py',[]),('build_mobile_bundle.py',['--check']),('build_function_project.py',['--check'])]:
        run([sys.executable,'-X','utf8',str(ROOT/'tools'/script),*extra])
    if (ROOT/'.local/agent-links.json').exists():run([sys.executable,'-X','utf8',str(ROOT/'tools/audit_local_skills.py')])
    run(['git','status','--short'])
    if not args.push:
        print('Read-only checks passed. Review git diff; use --push to commit and push.')
        return
    # A normal fast-forward push preserves remote history. No auto-merge/reset.
    run(['git','fetch','origin','main'])
    run(['git','merge-base','--is-ancestor','origin/main','HEAD'])
    run(['git','add','--all'])
    names=run(['git','diff','--cached','--name-only'],capture=True).splitlines()
    forbidden=[n for n in names if n.startswith(('.local/','.local-sync/')) or Path(n).name.startswith('.env') and Path(n).name!='.env.example']
    if forbidden:raise SystemExit('Private local metadata staged; unstage it before pushing: '+', '.join(forbidden))
    run(['git','-c','core.whitespace=-blank-at-eol,-blank-at-eof,space-before-tab','diff','--cached','--check'])
    if names:run(['git','commit','--quiet','-m',args.message])
    run(['git','push','origin','HEAD:main'])
    print('Published commit '+run(['git','rev-parse','HEAD'],capture=True))

if __name__=='__main__':main()
