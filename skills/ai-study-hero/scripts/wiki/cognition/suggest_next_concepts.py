#!/usr/bin/env python3
"""
suggest_next_concepts.py - 建议下一个应深入学习的概念

策略（基于结构化信号，不发明知识）：
  - 候选 = 所有 L1 / L2 且 reviewed=false 的概念
  - 优先级：
      (a) gaps 字段较多者优先（人为标记的未知点多）
      (b) sources 较多者优先（信息已经堆积，理解债务最大）
      (c) maturity=L2 优先于 L1（接近升阶临界）
  - 排除：L0（材料不足）、L3+（已经稳定）

输出按推荐分数倒序的前 N 个概念。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from utils.yaml_io import load_yaml  # noqa: E402


def score(concept: dict) -> int:
    maturity = concept.get("maturity", "L0")
    if maturity not in ("L1", "L2"):
        return -1
    if concept.get("reviewed", False):
        return -1
    gaps = len(concept.get("gaps") or [])
    sources = len(concept.get("sources") or [])
    base = 10 if maturity == "L2" else 0
    return base + gaps * 5 + sources


def collect(paths: Paths) -> list[dict]:
    if not paths.meta_concepts.exists():
        return []
    rows = []
    for yf in sorted(paths.meta_concepts.glob("*.yaml")):
        try:
            data = load_yaml(yf)
        except Exception:
            continue
        s = score(data)
        if s < 0:
            continue
        rows.append({
            "concept": data.get("concept", yf.stem),
            "maturity": data.get("maturity"),
            "sources": len(data.get("sources") or []),
            "gaps": len(data.get("gaps") or []),
            "score": s,
        })
    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="建议下一个深入学习的概念",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--top", type=int, default=10, help="返回前 N 个，默认 10")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    print(f"DATA_ROOT: {root}")
    rows = collect(paths)
    if not rows:
        print("[INFO] 没有适合推荐的概念（L1/L2 且 reviewed=false 才会进入候选）。")
        return

    print(f"\n推荐学习的概念（前 {min(args.top, len(rows))}）：\n")
    print(f"  {'#':>3}  {'CONCEPT':30}  {'LVL':4}  {'SRC':>3}  {'GAP':>3}  SCORE")
    print("  " + "-" * 70)
    for i, r in enumerate(rows[: args.top], 1):
        print(f"  {i:>3}  {r['concept'][:30]:30}  {r['maturity']:4}  "
              f"{r['sources']:>3}  {r['gaps']:>3}  {r['score']:>5}")


if __name__ == "__main__":
    main()
