#!/usr/bin/env python3
"""
analyze_directory.py - `分析 <dir>` 触发词的编排入口

把"分析目录"这件事拆成 5 个无 LLM 步骤，按顺序执行：

  1. clean_directory      — 清洗到 artifacts/cleaned/
  2. generate_metadata    — 为新 cleaned 文件补 frontmatter
  3. build_concept_index  — 创建/刷新 meta/concepts/*.yaml
  4. update_understanding_map — 把 meta/concepts 投影到 understanding_map.yaml
  5. detect_gaps          — 重新扫描 knowledge_gaps.yaml

⚠️ 本编排**不会**：
  - 自动写 notes/（那是 `解读` 触发词的事）
  - 自动 promote maturity（只有人类通过 `认可` 才能）
  - 调用任何外部 LLM

用法：
  python analyze_directory.py <input_dir> [--data-root PATH] [--force]

  --force  传给 clean_directory，强制覆盖已清洗文件
  --skip-gaps  跳过 detect_gaps（默认会跑）
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402

from ingest.clean_directory import clean_directory, SKIP_DIR_NAMES  # noqa: E402
from index.generate_metadata import run as gen_metadata_run  # noqa: E402
from index.build_concept_index import run as build_index_run  # noqa: E402
from cognition.update_understanding_map import build_map  # noqa: E402
from cognition.detect_gaps import detect_all, merge_gaps  # noqa: E402
from utils.yaml_io import load_or_default, save_yaml, with_schema_version  # noqa: E402

# ── Windows 终端编码兼容：避免 GBK 终端下打印 ✅/═ 等字符抛 UnicodeEncodeError ──
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass


def step(n: int, total: int, title: str) -> None:
    print(f"\n{'═' * 55}")
    print(f"  Step {n}/{total}: {title}")
    print(f"{'═' * 55}\n")


# 可分析的原文素材扩展名（不含 manifest.json / SOURCE_NOTICE.txt / .gitignore）
_SOURCE_EXTS = {".pdf", ".md", ".txt", ".docx", ".doc", ".html", ".htm"}
_SOURCE_SKIP_NAMES = {"manifest.json", "SOURCE_NOTICE.txt", ".gitignore"}


def _has_source_material(src_dir: Path) -> bool:
    """判断 src_dir 是否含有可分析的原文素材（PDF / 章节文本）。

    过滤掉 fetch_textbook.py 产生的 manifest.json、SOURCE_NOTICE.txt、
    隐藏文件与忽略目录，只认真正的课本原文。
    """
    if not src_dir.exists():
        return False
    for p in src_dir.rglob("*"):
        if not p.is_file():
            continue
        if p.name in _SOURCE_SKIP_NAMES:
            continue
        if any(part.startswith(".") or part in SKIP_DIR_NAMES for part in p.parts):
            continue
        if p.suffix.lower() in _SOURCE_EXTS:
            return True
    return False


def analyze(
    src_dir: Path,
    paths: Paths,
    force: bool,
    skip_gaps: bool,
    subject: str | None = None,
    grade: str | None = None,
    semester: str | None = None,
) -> None:
    total_steps = 4 if skip_gaps else 5

    # ── 前置关卡（固化 Phase 2 Prerequisite）──
    # Phase 2 知识库必须以 raw/{subject}/ 真实素材为前提，禁止在空目录上
    # 静默构建"没有知识成熟度层的空壳知识库"。此检查由脚本保证，不依赖 agent 记忆。
    if not _has_source_material(src_dir):
        print(
            "[ERROR] Phase 2 前置失败：输入目录无可分析素材 "
            f"({src_dir})。",
            file=sys.stderr,
        )
        print(
            "        请先完成 Phase 0：\n"
            "          · 方法 A（推荐）：python scripts/fetch_textbook.py fetch-query \"学科 年级 版本\" --subject 学科\n"
            "          · 方法 B：用 WebSearch 取章节列表，存入 raw/{subject}/{subject}{上册|下册}_{publisher}_{grade}.md",
            file=sys.stderr,
        )
        print(
            "        raw/{subject}/ 下需至少含一份课本 PDF 或章节文本，"
            "Phase 2 才会真正产出 understanding_map.yaml。",
            file=sys.stderr,
        )
        sys.exit(2)

    # Step 1 — 清洗
    step(1, total_steps, f"清洗目录 → {paths.artifacts_cleaned}")
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    stats = clean_directory(src_dir, paths, force=force, dry_run=False)
    print(f"\n清洗: {stats['cleaned']} | 跳过: {stats['skipped']} | 失败: {stats['failed']}")

    # Step 2 — 元数据
    step(2, total_steps, "为 cleaned 文件生成 frontmatter")
    md_stats = gen_metadata_run(paths, overwrite=False)
    print(f"\n新增 fm: {md_stats['added']} | 保留: {md_stats['kept']}")

    # Step 3 — 概念索引
    step(3, total_steps, "建立 / 刷新 meta/concepts/*.yaml")
    idx_stats = build_index_run(
        paths, prefix=None,
        subject=subject, grade=grade, semester=semester,
    )
    print(f"\n新建: {idx_stats['created']} | 更新: {idx_stats['updated']} | 未变: {idx_stats['unchanged']}"
          f" | 单元概念: {idx_stats.get('units_created', 0)}")

    # Step 4 — 理解地图投影
    step(4, total_steps, "刷新 understanding_map.yaml")
    um = build_map(paths)
    save_yaml(paths.understanding_map, with_schema_version(um))
    print(f"[OK] 已写入 {paths.understanding_map}")

    # Step 5 — gaps 检测
    if not skip_gaps:
        step(5, total_steps, "检测知识缺口")
        new_gaps = detect_all(paths, stale_days=30)
        existing = load_or_default(paths.knowledge_gaps, default={"gaps": []})
        merged = merge_gaps(existing, new_gaps)
        save_yaml(paths.knowledge_gaps, merged)
        open_count = sum(1 for g in merged["gaps"] if g.get("status") != "closed")
        print(f"[OK] 当前 open gaps: {open_count}")

    print(f"\n{'═' * 55}")
    print("  ✅ 分析完成")
    print(f"{'═' * 55}")
    print("\n下一步建议：")
    print("  - `元认知检查 <topic>`  → 引导反思（不写文件）")
    print("  - `解读 <concept>`      → 生成 LLM-draft note")
    print("  - `认可 <concept> <Lx>` → 人工升阶")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="`分析 <dir>` 编排：clean → metadata → index → map → gaps",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("input_dir", help="待分析的输入目录")
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--force", action="store_true", help="强制覆盖已清洗文件")
    parser.add_argument("--skip-gaps", action="store_true", help="跳过 detect_gaps 步骤")
    parser.add_argument("--subject", default=None, help="学科（如 语文/数学），用于按单元拆概念与定笔记路径")
    parser.add_argument("--grade", default=None, help="年级（如 2 / 二年级），用于定笔记路径 G<grade>S<sem>")
    parser.add_argument("--semester", default=None, help="学期（如 1 / 上册），用于定笔记路径 G<grade>S<sem>")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    src_dir = Path(args.input_dir).expanduser().resolve()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    paths.ensure_dirs()

    print(f"DATA_ROOT : {root}")
    print(f"输入目录  : {src_dir}")

    analyze(src_dir, paths, force=args.force, skip_gaps=args.skip_gaps,
            subject=args.subject, grade=args.grade, semester=args.semester)


if __name__ == "__main__":
    main()
