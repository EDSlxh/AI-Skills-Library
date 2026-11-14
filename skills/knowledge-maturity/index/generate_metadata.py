#!/usr/bin/env python3
"""
generate_metadata.py - 为 cleaned 文件生成 YAML frontmatter

扫描 <DATA_ROOT>/artifacts/cleaned/ 下的 .md 文件，
若文件**没有** frontmatter，则补充一个最小化的 frontmatter，包含：

  source        清洗来源（相对 cleaned 目录的路径）
  ingested_at   首次处理日期
  word_count    粗略字数（用空白切分）
  reviewed      false（默认未 review）

设计原则：
  - **不解读内容**：只统计 / 注录元信息
  - 已有 frontmatter 的文件不会被修改
  - 这是"形式索引"，不是"语义索引"

用法：
  python generate_metadata.py [--data-root PATH] [--overwrite]

  --overwrite   覆盖已有 frontmatter（默认只补全缺失的）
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
    load_frontmatter,
    save_frontmatter,
    today_iso,
    with_schema_version,
)


def count_words(text: str) -> int:
    """粗略字数：按空白切分。中文按字符数估算（每个 CJK 字符计 1）。"""
    cjk = sum(1 for ch in text if "一" <= ch <= "鿿")
    ascii_words = len([w for w in text.split() if w])
    return cjk + ascii_words


def make_default_frontmatter(source_rel: str, body: str) -> dict:
    return {
        "source": source_rel,
        "ingested_at": today_iso(),
        "word_count": count_words(body),
        "reviewed": False,
    }


def process_file(
    md_path: Path,
    cleaned_root: Path,
    overwrite: bool,
) -> str:
    """返回 'added' / 'kept' / 'overwritten'."""
    fm, body = load_frontmatter(md_path)
    source_rel = str(md_path.relative_to(cleaned_root)).replace("\\", "/")

    if fm and not overwrite:
        return "kept"

    default_fm = make_default_frontmatter(source_rel, body)
    if overwrite and fm:
        # 用默认覆盖关键字段，保留其它人工字段
        fm.update(default_fm)
        new_fm = fm
        status = "overwritten"
    else:
        new_fm = default_fm
        status = "added"

    save_frontmatter(md_path, with_schema_version(new_fm), body)
    return status


def run(paths: Paths, overwrite: bool) -> dict:
    cleaned_root = paths.artifacts_cleaned
    if not cleaned_root.exists():
        print(f"[ERROR] cleaned 目录不存在: {cleaned_root}", file=sys.stderr)
        sys.exit(1)

    stats = {"added": 0, "kept": 0, "overwritten": 0, "total": 0}
    for md_path in sorted(cleaned_root.rglob("*.md")):
        stats["total"] += 1
        result = process_file(md_path, cleaned_root, overwrite=overwrite)
        stats[result] += 1
        rel = md_path.relative_to(cleaned_root)
        print(f"  [{result.upper()}] {rel}")
    return stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="为 cleaned 文件补充 YAML frontmatter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--overwrite", action="store_true", help="覆盖已有 frontmatter 的关键字段")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)

    print(f"DATA_ROOT: {root}")
    print(f"目标目录 : {paths.artifacts_cleaned}\n")

    stats = run(paths, overwrite=args.overwrite)

    print("\n── 元数据摘要 ──")
    print(f"  总计       : {stats['total']}")
    print(f"  新增 fm    : {stats['added']}")
    print(f"  已有保留   : {stats['kept']}")
    print(f"  覆盖更新   : {stats['overwritten']}")


if __name__ == "__main__":
    main()
