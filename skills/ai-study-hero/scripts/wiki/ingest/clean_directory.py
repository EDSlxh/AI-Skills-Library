#!/usr/bin/env python3
"""
clean_directory.py - 批量清洗目录文本

递归扫描输入目录中的所有可读文件，调用 extract_text 做清洗，
将结果写入 <DATA_ROOT>/artifacts/cleaned/<相对路径>.md

规则：
  - 跳过隐藏目录（以 . 开头）和常见忽略目录（.git, node_modules, __pycache__）
  - 保留相对路径结构
  - 输出统一为 .md 后缀（哪怕原文件是 .py / .txt）
  - 已存在的输出文件：默认跳过，--force 强制覆盖

用法：
  python clean_directory.py <input_dir> [--data-root PATH] [--force]

  <input_dir>   待清洗的目录（绝对或相对路径）
  --force       覆盖已有的 cleaned 文件
  --dry-run     只报告将清洗哪些文件，不实际写入

示例：
  python clean_directory.py D:\\notes\\wireless
  python clean_directory.py areas/wireless --data-root D:\\myknowledge --force

环境变量：
  KM_DATA_ROOT  若未传 --data-root，则读取此变量；否则使用 cwd
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from ingest.extract_text import extract, is_text_file  # noqa: E402


SKIP_DIR_NAMES = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__",
    ".venv", "venv", "env", "dist", "build", ".idea", ".vscode",
    ".pytest_cache", ".mypy_cache", ".ruff_cache",
}


def iter_candidate_files(src: Path):
    """递归产出可处理的文件路径，跳过隐藏与忽略目录。"""
    for path in src.rglob("*"):
        if not path.is_file():
            continue
        if any(part.startswith(".") or part in SKIP_DIR_NAMES for part in path.parts):
            continue
        if not is_text_file(path):
            continue
        yield path


def relative_output_path(src_root: Path, src_file: Path, cleaned_root: Path) -> Path:
    """计算 cleaned 目录下的目标路径，统一改为 .md 后缀。"""
    rel = src_file.relative_to(src_root)
    return (cleaned_root / rel).with_suffix(".md")


def clean_one(src_file: Path, dst_file: Path, force: bool, dry_run: bool) -> str:
    """处理单个文件，返回状态字符串 (cleaned / skipped / failed)."""
    if dst_file.exists() and not force:
        return "skipped"
    if dry_run:
        return "cleaned"  # 假装做了，便于统计
    text = extract(src_file)
    if text is None:
        return "failed"
    dst_file.parent.mkdir(parents=True, exist_ok=True)
    dst_file.write_text(text, encoding="utf-8")
    return "cleaned"


def clean_directory(
    src_dir: Path,
    paths: Paths,
    force: bool = False,
    dry_run: bool = False,
) -> dict:
    """
    清洗 src_dir 下所有可读文件，写入 <DATA_ROOT>/artifacts/cleaned/。
    返回统计字典 {cleaned, skipped, failed, total}。
    """
    if not src_dir.exists():
        print(f"[ERROR] 输入目录不存在: {src_dir}", file=sys.stderr)
        sys.exit(1)

    cleaned_root = paths.artifacts_cleaned
    stats = {"cleaned": 0, "skipped": 0, "failed": 0, "total": 0}

    for src_file in iter_candidate_files(src_dir):
        stats["total"] += 1
        dst_file = relative_output_path(src_dir, src_file, cleaned_root)
        result = clean_one(src_file, dst_file, force=force, dry_run=dry_run)
        stats[result] += 1
        marker = {"cleaned": "OK", "skipped": "SKIP", "failed": "FAIL"}[result]
        rel_in = src_file.relative_to(src_dir)
        print(f"  [{marker}] {rel_in}")

    return stats


# ── CLI ──────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="批量清洗目录文本到 artifacts/cleaned/",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("input_dir", help="待清洗的输入目录")
    parser.add_argument(
        "--data-root",
        default=None,
        metavar="PATH",
        help="DATA_ROOT 路径（优先于 KM_DATA_ROOT 环境变量和 cwd）",
    )
    parser.add_argument("--force", action="store_true", help="覆盖已有 cleaned 文件")
    parser.add_argument("--dry-run", action="store_true", help="只报告，不写入")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    src_dir = Path(args.input_dir).expanduser().resolve()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)

    print(f"DATA_ROOT : {root}")
    print(f"输入目录  : {src_dir}")
    print(f"输出目录  : {paths.artifacts_cleaned}")
    if args.dry_run:
        print("[DRY-RUN] 不会写入文件")
    print()

    stats = clean_directory(src_dir, paths, force=args.force, dry_run=args.dry_run)

    print("\n── 清洗摘要 ──")
    print(f"  总计   : {stats['total']}")
    print(f"  清洗   : {stats['cleaned']}")
    print(f"  跳过   : {stats['skipped']}（已存在或不支持）")
    print(f"  失败   : {stats['failed']}")


if __name__ == "__main__":
    main()
