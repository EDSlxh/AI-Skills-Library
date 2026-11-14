#!/usr/bin/env python3
"""
promote_note.py - 人工升阶 Concept Maturity

用法：
  python promote_note.py <concept_name> <level> [--data-root PATH]

  <concept_name>  meta/concepts/ 下的概念名（不含 .yaml 后缀）
  <level>         目标等级，L0 / L1 / L2 / L3 / L4

示例：
  python promote_note.py rru_architecture L3
  python promote_note.py beamforming L2 --data-root D:\\myknowledge

环境变量：
  KM_DATA_ROOT    若未传 --data-root，则读取此变量；否则使用 cwd

退出码：
  0  成功
  1  参数错误 / 文件不存在 / 违反升阶规则
"""

import argparse
import sys
from pathlib import Path

# ── 支持从项目根目录或 scripts/ 下直接运行 ─────────────────────
_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from utils.yaml_io import (  # noqa: E402
    load_or_default,
    save_yaml,
    today_iso,
    with_schema_version,
)

# ── 常量 ─────────────────────────────────────────────────────
VALID_LEVELS = ["L0", "L1", "L2", "L3", "L4"]
LEVEL_RANK = {lvl: i for i, lvl in enumerate(VALID_LEVELS)}

# L2+ 升阶意味着"我承认理解了"，自动标记 reviewed=True
REVIEWED_LEVELS = {"L2", "L3", "L4"}

# 哪些 gap 类型可以被 promote 自动关闭
AUTO_CLOSABLE_GAP_TYPES = {"unreviewed", "stale"}


# ── 核心逻辑 ─────────────────────────────────────────────────

def load_concept(concept_path: Path) -> dict:
    data = load_or_default(concept_path, default=None)
    if data is None:
        print(f"[ERROR] 概念文件不存在: {concept_path}", file=sys.stderr)
        print("请先运行 build_concept_index.py 创建概念文件，或手动创建。", file=sys.stderr)
        sys.exit(1)
    return data


def validate_promotion(current_level: str, target_level: str, concept_name: str, yes: bool = False) -> None:
    """检查升阶合法性，不合法则打印原因并退出。"""

    if target_level not in VALID_LEVELS:
        print(f"[ERROR] 无效等级 '{target_level}'，合法值: {', '.join(VALID_LEVELS)}", file=sys.stderr)
        sys.exit(1)

    current_rank = LEVEL_RANK.get(current_level, -1)
    target_rank = LEVEL_RANK[target_level]

    if target_rank <= current_rank:
        print(
            f"[ERROR] 不能降阶或保持不变：{concept_name} 当前 {current_level} → 目标 {target_level}",
            file=sys.stderr,
        )
        print("如需降阶，请直接手动编辑 YAML 文件。", file=sys.stderr)
        sys.exit(1)

    if target_rank - current_rank > 1:
        print(
            f"[WARN] 跨级升阶：{concept_name} 从 {current_level} 跳到 {target_level}（跨 {target_rank - current_rank} 级）",
        )
        if yes:
            print("[--yes] 自动确认跨级升阶。")
            return
        try:
            answer = input("确认跨级升阶？[y/N] ").strip().lower()
        except EOFError:
            print(
                "[ERROR] 非交互环境下无法确认跨级升阶，请传入 --yes 跳过确认。",
                file=sys.stderr,
            )
            sys.exit(1)
        if answer != "y":
            print("已取消。")
            sys.exit(0)


def promote(concept_name: str, target_level: str, paths: Paths, yes: bool = False) -> None:
    concept_path = paths.meta_concepts / f"{concept_name}.yaml"
    data = load_concept(concept_path)

    current_level = data.get("maturity", "L0")
    validate_promotion(current_level, target_level, concept_name, yes=yes)

    today = today_iso()

    # 记录升阶历史
    history_entry = {
        "from": current_level,
        "to": target_level,
        "promoted_at": today,
        "promoted_by": "human",
    }
    if "promoted_history" not in data or data["promoted_history"] is None:
        data["promoted_history"] = []
    data["promoted_history"].append(history_entry)

    # 更新字段
    data["maturity"] = target_level
    data["last_updated"] = today

    # L2+ 升阶 = 人类承认"我能描述/解释/应用"，自动标记 reviewed
    if target_level in REVIEWED_LEVELS:
        data["reviewed"] = True
        data["reviewed_at"] = today

    save_yaml(concept_path, with_schema_version(data))
    print(f"[OK] {concept_name}: {current_level} → {target_level}  (reviewed: {data.get('reviewed', False)})")

    # 同步更新 understanding_map
    _update_understanding_map(concept_name, target_level, data, paths)

    # 联动关闭由本次 promote 已经解决掉的 unreviewed/stale 类型 gap
    closed_ids = _close_resolved_gaps(concept_name, paths)
    if closed_ids:
        print(f"[OK] 自动关闭 {len(closed_ids)} 个 gap: {', '.join(closed_ids)}")


def _update_understanding_map(
    concept_name: str,
    target_level: str,
    concept_data: dict,
    paths: Paths,
) -> None:
    um_path = paths.understanding_map
    um = load_or_default(um_path, default={"concepts": {}})

    if "concepts" not in um or um["concepts"] is None:
        um["concepts"] = {}

    existing = um["concepts"].get(concept_name, {})
    existing["maturity"] = target_level
    existing["reviewed"] = concept_data.get("reviewed", False)
    # 保留原有 notes，或初始化为空
    if "notes" not in existing:
        existing["notes"] = None

    um["concepts"][concept_name] = existing
    um["last_updated"] = today_iso()

    save_yaml(um_path, with_schema_version(um))
    print(f"[OK] understanding_map.yaml 已同步更新")


def _close_resolved_gaps(concept_name: str, paths: Paths) -> list[str]:
    """
    promote 完成后调用：把该 concept 的 unreviewed/stale 类型 open gap 标为 closed。

    ⚠️ 不动 explicit 类型 —— 那是人类亲手写的"我知道我不知道"，
       只能由人通过编辑 yaml 主动 close。
    """
    gaps_path = paths.knowledge_gaps
    data = load_or_default(gaps_path, default={"gaps": []})
    gaps = data.get("gaps") or []
    if not gaps:
        return []

    today = today_iso()
    closed_ids: list[str] = []
    for g in gaps:
        if g.get("concept") != concept_name:
            continue
        if g.get("status") == "closed":
            continue
        if g.get("type") not in AUTO_CLOSABLE_GAP_TYPES:
            continue
        g["status"] = "closed"
        g["closed_at"] = today
        g["closed_reason"] = f"auto-closed by promote (type={g.get('type')})"
        closed_ids.append(g.get("id", "?"))

    if closed_ids:
        data["gaps"] = gaps
        save_yaml(gaps_path, with_schema_version(data))
    return closed_ids


# ── CLI ──────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="人工升阶 Concept Maturity（knowledge-maturity skill）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("concept", help="概念名称，对应 meta/concepts/<concept>.yaml")
    parser.add_argument(
        "level",
        choices=VALID_LEVELS,
        help="目标 maturity 等级（L0~L4）",
    )
    parser.add_argument(
        "--data-root",
        default=None,
        metavar="PATH",
        help="DATA_ROOT 路径（优先于 KM_DATA_ROOT 环境变量和 cwd）",
    )
    parser.add_argument(
        "--yes", "-y",
        action="store_true",
        help="跨级升阶时跳过交互确认（非交互环境必须传此参数）",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    root = require_data_root(args.data_root)
    paths = Paths(root)

    print(f"DATA_ROOT: {root}")
    print(f"升阶目标: {args.concept} → {args.level}")
    print()

    promote(args.concept, args.level, paths, yes=args.yes)


if __name__ == "__main__":
    main()
