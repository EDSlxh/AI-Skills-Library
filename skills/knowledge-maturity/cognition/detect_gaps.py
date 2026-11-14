#!/usr/bin/env python3
"""
detect_gaps.py - 知识缺口检测

扫描 meta/concepts/ 下所有概念 YAML，检测：
  1. reviewed: false 且 maturity >= L2（有内容但未经人工确认）
  2. 显式 gaps 字段非空（概念文件中主动记录的未知点）
  3. maturity 停滞：last_updated 超过 N 天未变化且 maturity < L3
  4. 没有 sources 支持的概念（孤立概念）

将所有未闭合的 gap 写入 meta/knowledge_gaps.yaml（增量更新，不覆盖已 closed 的条目）。

用法：
  python detect_gaps.py [--data-root PATH] [--stale-days N]

  --stale-days N   停滞天数阈值，默认 30 天

示例：
  python detect_gaps.py
  python detect_gaps.py --data-root D:\\myknowledge --stale-days 14

环境变量：
  KM_DATA_ROOT    若未传 --data-root，则读取此变量；否则使用 cwd
"""

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from utils.yaml_io import (  # noqa: E402
    load_yaml,
    load_or_default,
    save_yaml,
    today_iso,
    parse_date as _yaml_parse_date,
    with_schema_version,
)


# ── Gap 类型标签 ──────────────────────────────────────────────
GAP_TYPE_UNREVIEWED = "unreviewed"       # 有内容但未人工确认
GAP_TYPE_EXPLICIT   = "explicit"         # 概念文件中有 gaps 字段
GAP_TYPE_STALE      = "stale"            # 长时间未更新
GAP_TYPE_NO_SOURCE  = "no_source"        # 缺乏 sources 支持


# ── 检测器 ───────────────────────────────────────────────────

def detect_all(paths: Paths, stale_days: int) -> list[dict]:
    """
    扫描所有 concept YAML，返回新发现的 gap 列表。
    每个 gap 是一个 dict，符合 knowledge_gaps.yaml schema。
    """
    concepts_dir = paths.meta_concepts
    if not concepts_dir.exists():
        print(f"[WARN] meta/concepts/ 不存在: {concepts_dir}", file=sys.stderr)
        return []

    yaml_files = sorted(concepts_dir.glob("*.yaml"))
    if not yaml_files:
        print("[INFO] 没有找到任何 concept YAML 文件。")
        return []

    today = date.today()
    stale_threshold = today - timedelta(days=stale_days)
    new_gaps: list[dict] = []

    for yf in yaml_files:
        try:
            data = load_yaml(yf)
        except Exception as e:
            print(f"[WARN] 跳过 {yf.name}（读取失败: {e}）", file=sys.stderr)
            continue

        concept_name = data.get("concept") or yf.stem
        maturity = data.get("maturity", "L0")
        reviewed = data.get("reviewed", False)
        last_updated_raw = data.get("last_updated")
        sources = data.get("sources") or []
        explicit_gaps = data.get("gaps") or []

        # ── 1. 未 review 但有内容（maturity >= L2）─────────────
        if not reviewed and maturity in ("L2", "L3", "L4"):
            new_gaps.append(_make_gap(
                concept=concept_name,
                gap_type=GAP_TYPE_UNREVIEWED,
                description=f"maturity={maturity} 但 reviewed=false，尚未经过人工确认",
                severity="medium" if maturity == "L2" else "high",
            ))

        # ── 2. 显式 gaps 字段 ────────────────────────────────────
        for i, gap_desc in enumerate(explicit_gaps):
            if gap_desc:
                new_gaps.append(_make_gap(
                    concept=concept_name,
                    gap_type=GAP_TYPE_EXPLICIT,
                    description=str(gap_desc),
                    severity="medium",
                    sub_id=str(i + 1),
                ))

        # ── 3. 停滞检测 ───────────────────────────────────────────
        if last_updated_raw and maturity not in ("L0", "L3", "L4"):
            try:
                last_updated = _yaml_parse_date(last_updated_raw)
                if last_updated < stale_threshold:
                    days_stale = (today - last_updated).days
                    new_gaps.append(_make_gap(
                        concept=concept_name,
                        gap_type=GAP_TYPE_STALE,
                        description=(
                            f"maturity={maturity}，已 {days_stale} 天未更新"
                            f"（最后更新: {last_updated.isoformat()}）"
                        ),
                        severity="low",
                    ))
            except ValueError:
                pass  # 日期格式不合法，跳过

        # ── 4. 无 sources 支持 ────────────────────────────────────
        if not sources and maturity != "L0":
            new_gaps.append(_make_gap(
                concept=concept_name,
                gap_type=GAP_TYPE_NO_SOURCE,
                description=f"maturity={maturity} 但没有任何 sources 记录",
                severity="medium",
            ))

    return new_gaps


def _make_gap(
    concept: str,
    gap_type: str,
    description: str,
    severity: str,
    sub_id: str = "",
) -> dict:
    today_str = today_iso()
    # 用 :: 分隔，避免与 concept 名中的下划线产生歧义
    # 格式：gap::<concept>::<type>[::<sub_id>]
    gap_id = f"gap::{concept}::{gap_type}"
    if sub_id:
        gap_id += f"::{sub_id}"
    return {
        "id": gap_id,
        "concept": concept,
        "type": gap_type,
        "description": description,
        "severity": severity,
        "detected_at": today_str,
        "status": "open",
        "source_hint": None,
    }


# ── 增量合并：保留已 closed 的条目，补充新发现 ────────────────

def merge_gaps(existing: dict, new_gaps: list[dict]) -> dict:
    """
    合并新 gap 到已有 knowledge_gaps.yaml 数据结构中。
    - 已 closed 的条目保留不动
    - 已存在相同 id 的 open 条目更新 detected_at
    - 全新条目追加
    """
    gaps_list: list[dict] = existing.get("gaps") or []

    # 建立 id 索引（只对 open 条目）
    open_by_id: dict[str, dict] = {
        g["id"]: g for g in gaps_list if g.get("status") != "closed"
    }
    closed = [g for g in gaps_list if g.get("status") == "closed"]

    for new_g in new_gaps:
        gid = new_g["id"]
        if gid in open_by_id:
            # 已存在：更新检测时间
            open_by_id[gid]["detected_at"] = new_g["detected_at"]
        else:
            open_by_id[gid] = new_g

    merged = closed + sorted(open_by_id.values(), key=lambda g: g["id"])
    return {"gaps": merged}


# ── 输出摘要 ─────────────────────────────────────────────────

def print_summary(gaps_data: dict) -> None:
    gaps = gaps_data.get("gaps") or []
    open_gaps = [g for g in gaps if g.get("status") != "closed"]
    closed_gaps = [g for g in gaps if g.get("status") == "closed"]

    print(f"\n{'─'*55}")
    print(f"  知识缺口检测摘要")
    print(f"{'─'*55}")
    print(f"  开放缺口: {len(open_gaps)}  |  已闭合: {len(closed_gaps)}")

    if not open_gaps:
        print("  ✅ 没有发现新的知识缺口。")
        print(f"{'─'*55}\n")
        return

    # 按严重度分组
    by_severity: dict[str, list[dict]] = {"high": [], "medium": [], "low": []}
    for g in open_gaps:
        sev = g.get("severity", "low")
        by_severity.setdefault(sev, []).append(g)

    icons = {"high": "🔴", "medium": "🟡", "low": "⚪"}
    for sev in ("high", "medium", "low"):
        items = by_severity.get(sev, [])
        if items:
            print(f"\n  {icons[sev]} {sev.upper()} ({len(items)})")
            for g in items:
                print(f"    [{g['concept']}] {g['description']}")

    print(f"\n{'─'*55}\n")


# ── CLI ──────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="检测知识缺口并写入 knowledge_gaps.yaml",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--data-root",
        default=None,
        metavar="PATH",
        help="DATA_ROOT 路径（优先于 KM_DATA_ROOT 环境变量和 cwd）",
    )
    parser.add_argument(
        "--stale-days",
        type=int,
        default=30,
        metavar="N",
        help="停滞天数阈值（默认 30）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只打印缺口，不写入文件",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)

    print(f"DATA_ROOT : {root}")
    print(f"停滞阈值  : {args.stale_days} 天")
    if args.dry_run:
        print("[DRY-RUN] 不会写入文件\n")

    new_gaps = detect_all(paths, stale_days=args.stale_days)
    print(f"\n本次扫描发现 {len(new_gaps)} 个潜在缺口。")

    existing = load_or_default(paths.knowledge_gaps, default={"gaps": []})
    merged = merge_gaps(existing, new_gaps)

    print_summary(merged)

    if not args.dry_run:
        save_yaml(paths.knowledge_gaps, with_schema_version(merged))
        print(f"[OK] 已写入: {paths.knowledge_gaps}")
    else:
        print("[DRY-RUN] 跳过写入。")


if __name__ == "__main__":
    main()
