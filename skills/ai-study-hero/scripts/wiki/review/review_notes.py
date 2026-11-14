#!/usr/bin/env python3
"""
review_notes.py - 列出待 review 的 notes

扫描 <DATA_ROOT>/notes/*.md，列出 frontmatter 中 `reviewed: false` 的文件。
输出表格便于人类按优先级逐个审查。

用法：
  python review_notes.py [--data-root PATH] [--all]

  --all   同时列出已 reviewed=true 的 notes（默认只列未 review 的）

不修改任何文件。要把一个 note 标记为 reviewed，请：
  1. 手动把 frontmatter 中 `reviewed: false` 改为 `true`
  2. 或运行 `认可 <concept> <level>` 走 promote 流程
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from utils.yaml_io import load_frontmatter  # noqa: E402


def collect(paths: Paths, show_all: bool) -> list[dict]:
    if not paths.notes.exists():
        return []
    rows: list[dict] = []
    for nf in sorted(paths.notes.glob("*.md")):
        try:
            fm, _ = load_frontmatter(nf)
        except Exception as e:
            print(f"[WARN] 跳过 {nf.name}: {e}", file=sys.stderr)
            continue
        reviewed = bool(fm.get("reviewed", False))
        if reviewed and not show_all:
            continue
        rows.append({
            "file": nf.name,
            "concept": fm.get("concept") or fm.get("title") or nf.stem,
            "maturity_claim": fm.get("maturity_claim", "—"),
            "reviewed": reviewed,
            "created": str(fm.get("created", "—")),
        })
    return rows


def print_table(rows: list[dict]) -> None:
    if not rows:
        print("[OK] 没有待 review 的 notes。")
        return
    print()
    print(f"  {'FILE':40}  {'CONCEPT':25}  {'CLAIM':6}  {'REV':4}  CREATED")
    print("  " + "-" * 95)
    for r in rows:
        rev = "yes" if r["reviewed"] else "NO"
        print(f"  {r['file'][:40]:40}  {r['concept'][:25]:25}  "
              f"{r['maturity_claim']:6}  {rev:4}  {r['created']}")
    print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="列出待 review 的 notes",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--all", action="store_true", help="同时列出已 review 的 notes")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    print(f"DATA_ROOT: {root}")
    print(f"notes 目录: {paths.notes}")
    rows = collect(paths, show_all=args.all)
    print_table(rows)


if __name__ == "__main__":
    main()
