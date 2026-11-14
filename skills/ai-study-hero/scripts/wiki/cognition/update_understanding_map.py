#!/usr/bin/env python3
"""
update_understanding_map.py - 重建 meta/understanding_map.yaml

把 meta/concepts/*.yaml 中的 (maturity, reviewed) 投影到一张全局地图，
让 `理解地图` 命令能够一次性展示当前的认知拓扑。

⚠️ 本脚本只是**投影**——它从 concept yaml 读取真实状态，
   并不引入任何新信息，也不会改变 maturity。
"""

from __future__ import annotations

import argparse
import sys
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
    with_schema_version,
)


def build_map(paths: Paths) -> dict:
    if not paths.meta_concepts.exists():
        print(f"[ERROR] meta/concepts/ 不存在", file=sys.stderr)
        sys.exit(1)

    # 保留已有 notes 字段（人类可能手写过备注）
    existing = load_or_default(paths.understanding_map, default={"concepts": {}})
    prev_concepts = existing.get("concepts") or {}

    concepts_map: dict[str, dict] = {}
    for yf in sorted(paths.meta_concepts.glob("*.yaml")):
        try:
            data = load_yaml(yf)
        except Exception as e:
            print(f"[WARN] 跳过 {yf.name}: {e}", file=sys.stderr)
            continue
        name = data.get("concept", yf.stem)
        prev = prev_concepts.get(name) or {}
        concepts_map[name] = {
            "maturity": data.get("maturity", "L0"),
            "reviewed": bool(data.get("reviewed", False)),
            "notes": prev.get("notes"),  # 保留人写的简短说明
        }

    return {
        "last_updated": today_iso(),
        "domain": existing.get("domain"),
        "concepts": concepts_map,
    }


def print_distribution(um: dict) -> None:
    concepts = um.get("concepts") or {}
    dist: dict[str, int] = {l: 0 for l in ["L0", "L1", "L2", "L3", "L4"]}
    for c in concepts.values():
        dist[c.get("maturity", "L0")] = dist.get(c.get("maturity", "L0"), 0) + 1

    total = sum(dist.values())
    print("\n── 理解地图分布 ──")
    for lvl in ["L0", "L1", "L2", "L3", "L4"]:
        bar = "█" * dist[lvl]
        print(f"  {lvl}: {dist[lvl]:3} {bar}")
    print(f"  ──────────────")
    print(f"  合计: {total}\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="从 meta/concepts/ 重建 understanding_map.yaml",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--dry-run", action="store_true", help="只展示分布，不写入文件")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    print(f"DATA_ROOT: {root}")

    um = build_map(paths)
    print_distribution(um)

    if args.dry_run:
        print("[DRY-RUN] 不写入文件。")
        return

    save_yaml(paths.understanding_map, with_schema_version(um))
    print(f"[OK] 已更新: {paths.understanding_map}")


if __name__ == "__main__":
    main()
