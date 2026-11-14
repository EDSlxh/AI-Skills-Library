#!/usr/bin/env python3
"""
assess_maturity.py - 给出 maturity 建议（绝不自动升阶）

扫描 meta/concepts/*.yaml，对每个概念输出"建议等级"和"实际等级"的对比表，
方便人类决定是否运行 `认可 <concept> <level>`。

启发式规则（保守、可解释）：
  - 没有 sources                       → 建议 L0
  - 有 sources 但没有 notes_ref        → 建议 L1
  - 有 notes 但 reviewed=false         → 保持当前（提示人工阅读后自行决定）
  - reviewed=true 且 maturity < L3     → 保持当前（提示人工判断是否升阶）
  - 已 L3/L4                           → 不建议变动

⚠️ "有 LLM draft" ≠ "人类能描述"：draft 由 LLM 生成，不能作为升阶依据。

⚠️ 本脚本只**建议**，永不**修改** maturity。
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


LEVEL_ORDER = ["L0", "L1", "L2", "L3", "L4"]


def suggest_level(concept: dict, note_exists: bool) -> tuple[str, str]:
    """
    返回 (建议等级, 解释)。

    ⚠️ 本函数只能依据结构信号（文件是否存在、reviewed 标志）给出建议，
    绝不能因为"LLM 写了 draft"就断言人类已达到某个理解层级——
    这违反 anti-hallucination 原则（文件存在 ≠ 人类读过）。
    """
    maturity = concept.get("maturity", "L0")
    reviewed = bool(concept.get("reviewed", False))
    sources = concept.get("sources") or []
    notes_ref = concept.get("notes_ref")

    if maturity in ("L3", "L4"):
        return maturity, f"已 {maturity}，保持不变（人工升阶过的等级不建议自动调整）"

    if not sources:
        return "L0", "无 sources，应保持 L0"

    if not notes_ref or not note_exists:
        return "L1", "有 sources 但无 note draft → 建议 L1（已识别）"

    if not reviewed:
        # LLM draft 存在 ≠ 人类能描述；不升阶，只提示可 review
        return maturity, f"有 LLM draft note（reviewed=false），请人工阅读后自行决定是否升阶"

    # reviewed=True 且 < L3：交还人类判断
    return maturity, "已 reviewed，等待人工判断是否升到下一级（需通过 promote）"


def assess(paths: Paths) -> list[dict]:
    if not paths.meta_concepts.exists():
        print(f"[ERROR] meta/concepts/ 不存在: {paths.meta_concepts}", file=sys.stderr)
        sys.exit(1)

    results = []
    for yf in sorted(paths.meta_concepts.glob("*.yaml")):
        try:
            data = load_yaml(yf)
        except Exception as e:
            print(f"[WARN] 跳过 {yf.name}: {e}", file=sys.stderr)
            continue
        notes_ref = data.get("notes_ref")
        note_exists = bool(notes_ref) and (paths.root / notes_ref).exists()
        suggestion, reason = suggest_level(data, note_exists)
        results.append({
            "concept": data.get("concept", yf.stem),
            "current": data.get("maturity", "L0"),
            "reviewed": bool(data.get("reviewed", False)),
            "suggested": suggestion,
            "reason": reason,
        })
    return results


def print_table(rows: list[dict]) -> None:
    print()
    print(f"  {'CONCEPT':30}  {'CURRENT':8}  {'REVIEWED':8}  {'SUGGESTED':10}  REASON")
    print("  " + "-" * 100)
    for r in rows:
        diff = "→" if r["current"] != r["suggested"] else " "
        rev = "yes" if r["reviewed"] else "no"
        print(f"  {r['concept'][:30]:30}  {r['current']:8}  {rev:8}  {diff} {r['suggested']:8}  {r['reason']}")
    print()
    print(f"[INFO] 共 {len(rows)} 个概念。要应用建议，请使用 `认可 <concept> <level>`。")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="对每个概念给出 maturity 建议（不自动升阶）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    print(f"DATA_ROOT: {root}")
    rows = assess(paths)
    if not rows:
        print("[INFO] 还没有任何概念。")
        return
    print_table(rows)


if __name__ == "__main__":
    main()
