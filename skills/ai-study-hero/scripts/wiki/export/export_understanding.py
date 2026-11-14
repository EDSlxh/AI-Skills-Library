#!/usr/bin/env python3
"""
export_understanding.py - 导出 understanding_map 摘要

把 meta/understanding_map.yaml 导出为人类可读的 Markdown，
默认输出到 <DATA_ROOT>/reports/understanding_<YYYYMMDD>.md。

格式：按 maturity 分组列出概念。
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from utils.yaml_io import load_or_default  # noqa: E402


def render(um: dict, paths: Paths) -> str:
    concepts = um.get("concepts") or {}
    by_level: dict[str, list[tuple[str, dict]]] = {
        l: [] for l in ["L4", "L3", "L2", "L1", "L0"]
    }
    for name, c in concepts.items():
        by_level.setdefault(c.get("maturity", "L0"), []).append((name, c))

    lines: list[str] = []
    lines.append("# 理解地图（understanding map）\n")
    lines.append(f"_DATA_ROOT: `{paths.root}`_  ")
    lines.append(f"_快照时间: {um.get('last_updated', date.today().isoformat())}_\n")
    if um.get("domain"):
        lines.append(f"_领域: {um['domain']}_\n")

    for lvl in ["L4", "L3", "L2", "L1", "L0"]:
        items = sorted(by_level.get(lvl, []), key=lambda x: x[0])
        if not items:
            continue
        lines.append(f"\n## {lvl} ({len(items)})\n")
        for name, c in items:
            rev = "✅" if c.get("reviewed") else "🟡"
            note = c.get("notes") or ""
            note_part = f" — {note}" if note else ""
            lines.append(f"- {rev} **{name}**{note_part}")
    lines.append("\n---\n_由 export_understanding.py 生成。_\n")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="导出 understanding_map 为 Markdown",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--stdout", action="store_true", help="只打印到 stdout")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    um = load_or_default(paths.understanding_map, default={"concepts": {}})
    text = render(um, paths)

    if args.stdout:
        sys.stdout.write(text)
        return

    paths.reports.mkdir(parents=True, exist_ok=True)
    out_path = paths.reports / f"understanding_{date.today().strftime('%Y%m%d')}.md"
    out_path.write_text(text, encoding="utf-8")
    print(f"[OK] 导出已写入: {out_path}")


if __name__ == "__main__":
    main()
