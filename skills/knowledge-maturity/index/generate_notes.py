#!/usr/bin/env python3
"""
generate_notes.py - 为指定概念创建空的 LLM-draft note 骨架

⚠️ 本脚本**不调用 LLM**。它只准备 note 文件骨架，
   note 的实际内容由对话中的 LLM 主体填写（人在回路）。

笔记落盘路径契约（与 gen_knowledge_html.py 严格对齐）：
  - 若概念已记录 notes_ref            → 写到该路径
  - 若概念含 subject/grade/semester   → 写到
        notes/<subject>/G<grade>S<sem>/<concept>.md
    （单元概念经 analyze 自动建好后即走此分支，直接得到 gen 期望的结构正确路径）
  - 否则回落旧的扁平路径 notes/<concept>_draft.md（通用 wiki 用法，保持兼容）

骨架模板使用 gen 抽取的标题：## 知识点 / ## 常见误区 / ## 课文
（禁用 ### 子标题，否则 gen 抽取器遇首个子标题即停止）

用法：
  python generate_notes.py <concept_name> [--data-root PATH] [--force]

  --force  覆盖已有 note 文件

约束：
  - 默认拒绝覆盖，避免误删人类已写的内容
  - 同时把生成的 note 路径写入 concept.yaml 的 notes_ref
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
    load_or_default,
    save_yaml,
    save_frontmatter,
    today_iso,
    with_schema_version,
)


NOTE_BODY_TEMPLATE = """\
## 知识点
- (本单元/课文的核心知识点，平铺 bullet；**禁用 ### 子标题**，否则 gen 抽取器遇首个子标题即停止)

## 常见误区
- (易错点 / 易混点)

## 课文（仅含课文的学科填写；数学等可省略本块）
- (目录级课文标题，勿抄原文)

## 引用的清洗材料
{sources_list}
"""


def build_frontmatter(concept_name: str, sources: list[str]) -> dict:
    return {
        "title": concept_name.replace("_", " ").title(),
        "concept": concept_name,
        "type": "concept-note",
        "maturity_claim": "L2",
        "reviewed": False,
        "created": today_iso(),
        "sources": sources,
        "llm_confidence": "unknown",
        "human_review_required": True,
    }


def build_body(concept_name: str, sources: list[str]) -> str:
    if sources:
        lines = "\n".join(f"- `{s}`" for s in sources)
    else:
        lines = "- (尚无 cleaned source — 请先运行 clean_directory.py 与 build_concept_index.py)"
    return NOTE_BODY_TEMPLATE.format(concept=concept_name, sources_list=lines)


def generate_note(concept_name: str, paths: Paths, force: bool) -> Path:
    yaml_path = paths.meta_concepts / f"{concept_name}.yaml"
    concept = load_or_default(yaml_path, default=None)
    if concept is None:
        print(
            f"[ERROR] 概念不存在: {yaml_path}\n"
            "请先运行 build_concept_index.py 让该概念被注册。",
            file=sys.stderr,
        )
        sys.exit(1)

    sources = list(concept.get("sources") or [])

    # 目标笔记路径契约（与 gen_knowledge_html.py 严格对齐）：
    #   1) 概念已记录 notes_ref            → 用该路径
    #   2) 概念含 subject/grade/semester   → notes/<subject>/G<grade>S<sem>/<concept>.md
    #   3) 否则回落旧的扁平 notes/<concept>_draft.md（通用 wiki 兼容）
    existing_ref = concept.get("notes_ref")
    if existing_ref:
        note_path = paths.root / existing_ref.replace("\\", "/")
        rel_ref = existing_ref
    else:
        subj = concept.get("subject")
        g = concept.get("grade")
        s = concept.get("semester")
        if subj and g and s:
            note_path = paths.notes / subj / f"G{g}S{s}" / f"{concept_name}.md"
            rel_ref = f"notes/{subj}/G{g}S{s}/{concept_name}.md"
        else:
            note_name = f"{concept_name}_draft.md"
            note_path = paths.notes / note_name
            rel_ref = f"notes/{note_name}"

    if note_path.exists() and not force:
        print(
            f"[SKIP] 已存在: {note_path}\n使用 --force 强制覆盖。",
            file=sys.stderr,
        )
        sys.exit(1)

    fm = build_frontmatter(concept_name, sources)
    body = build_body(concept_name, sources)
    note_path.parent.mkdir(parents=True, exist_ok=True)
    save_frontmatter(note_path, with_schema_version(fm), body)

    # 回写 notes_ref，但不触碰 maturity / reviewed
    if concept.get("notes_ref") != rel_ref:
        concept["notes_ref"] = rel_ref
        concept["last_updated"] = today_iso()
        save_yaml(yaml_path, with_schema_version(concept))

    return note_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="为概念创建 LLM-draft note 骨架（不调用 LLM）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("concept", help="概念名称（meta/concepts/<concept>.yaml）")
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--force", action="store_true", help="覆盖已存在的 note")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    print(f"DATA_ROOT: {root}")
    print(f"目标概念 : {args.concept}\n")
    note_path = generate_note(args.concept, paths, force=args.force)
    print(f"[OK] 已创建 note 骨架: {note_path}")
    print("[INFO] 该 note frontmatter 中 reviewed=false；")
    print("        请由 LLM 在对话中填写内容，然后由人类审阅后手动 review。")


if __name__ == "__main__":
    main()
