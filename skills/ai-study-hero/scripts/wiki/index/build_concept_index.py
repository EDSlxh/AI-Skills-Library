#!/usr/bin/env python3
"""
build_concept_index.py - 建立 / 更新概念索引

扫描 <DATA_ROOT>/artifacts/cleaned/ 与 <DATA_ROOT>/notes/，
为每个出现的"概念"建立或刷新 meta/concepts/<concept>.yaml。

概念识别策略（保守、不发明知识）：
  1. 从 Markdown 文件名（.md 去后缀，路径分隔符转换为下划线）取候选
  2. 从一级标题 (`# title`) 取候选
  3. 多个候选合并 → 同一个 concept 名

⚠️ 重要约束：
  - 本脚本**只创建** maturity=L0/L1 的占位 yaml
  - 已存在的 yaml 文件**不会**被降阶或改写 maturity
  - 只会追加新发现的 source 文件到 sources 字段
  - 若提供了 subject/grade/semester（或能从 raw 的 manifest 推导），**额外**为每个顶层
    单元章节建一个概念，并预填 subject/grade/semester 元数据，使 `km note` 能把笔记直接
    写到 gen 期望路径 notes/<subject>/G<grade>S<sem>/<N>_单元.md（首用者无需手动建单元概念）

用法：
  python build_concept_index.py [--data-root PATH] [--prefix areas/wireless]

  --prefix  仅处理 cleaned/<prefix>/ 下的文件（限定范围）
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from utils.yaml_io import (  # noqa: E402
    load_frontmatter,
    load_or_default,
    save_yaml,
    today_iso,
    with_schema_version,
)


_H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
_H2_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
_SLUG_RE = re.compile(r"[^a-z0-9一-鿿]+")


def slugify(name: str) -> str:
    """生成稳定、安全的概念 slug（保留 CJK）。"""
    s = name.strip().lower()
    s = _SLUG_RE.sub("_", s)
    return s.strip("_")


# ── 单元拆分（让首用者无需手动建单元概念即可得结构正确的分单元 KB）──
_CN_DIGIT = {"一": "1", "二": "2", "三": "3", "四": "4", "五": "5",
             "六": "6", "七": "7", "八": "8", "九": "9"}


def _grade_code(g) -> str | None:
    """把『2 / 四年级 / 二年级』统一为数字字符串；无则返回 None。"""
    if not g:
        return None
    g = str(g)
    m = re.search(r"(\d+)\s*年级", g)
    if m:
        return m.group(1)
    m = re.search(r"([一二三四五六七八九])\s*年级", g)
    if m:
        return _CN_DIGIT.get(m.group(1))
    m = re.search(r"\d+", g)
    return m.group(0) if m else None


def _sem_code(s) -> str | None:
    """把『1 / 上册 / 下』统一为 '1'/'2'；无则返回 None。"""
    if not s:
        return None
    s = str(s)
    if s in ("1", "2"):
        return s
    if "上册" in s or s.strip() == "上":
        return "1"
    if "下册" in s or s.strip() == "下":
        return "2"
    m = re.search(r"\d+", s)
    return m.group(0) if m else None


def _derive_gsm(paths, subject, grade, semester):
    """best-effort：从 raw/<subject> 的 manifest 文件名推导 subject/grade/semester。

    仅当调用方未显式提供时使用（run_pipeline 总是显式传入，此分支是 standalone 兜底）。
    """
    if subject is None or grade is None or semester is None:
        for mf in sorted(paths.raw.rglob("*.manifest.json")):
            subj = mf.parent.name
            name = mf.stem
            if subject is None:
                subject = subj
            if grade is None:
                grade = _grade_code(name)
            if semester is None:
                semester = _sem_code(name)
            break
    return subject, grade, semester


def _create_unit_concepts(paths, subject, grade, semester) -> int:
    """读 manifest 顶层章节（单元），为每个单元建一个概念，并预填 subject/grade/
    semester 元数据（便于 `km note` 直接把笔记写到 gen 期望路径
    notes/<subject>/G<grade>S<sem>/<N>_单元.md）。

    ⚠️ 不预设 notes_ref（保持 gen 的 fail-loud：未写笔记则 notes_ref 仍为空，
    gen 会因「没有任何已建笔记的概念」而 exit 2，而非产出空壳 KB）。
    """
    grade_c = _grade_code(grade) or "0"
    sem_c = _sem_code(semester) or "1"
    manifests = sorted((paths.raw / subject).rglob("*.manifest.json")) \
        if (paths.raw / subject).exists() else []
    created = 0
    today = today_iso()
    for mf in manifests:
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            continue
        chapters = data.get("chapters", []) or []
        for idx, ch in enumerate(chapters, start=1):
            title = (ch.get("title") or f"第{idx}单元").strip()
            if not title:
                continue
            slug = slugify(title)
            concept_name = f"{idx}_{slug}"
            yaml_path = paths.meta_concepts / f"{concept_name}.yaml"
            existing = load_or_default(yaml_path, default=None)
            if existing is None:
                data_c = {
                    "concept": concept_name,
                    "aliases": [],
                    "subject": subject,
                    "grade": grade_c,
                    "semester": sem_c,
                    "chapter_num": idx,
                    "maturity": "L0",
                    "reviewed": False,
                    "first_seen": today,
                    "last_updated": today,
                    "sources": [],
                    "notes_ref": None,
                    "promoted_history": [],
                    "gaps": [],
                }
                save_yaml(yaml_path, with_schema_version(data_c))
                created += 1
                print(f"  [CREATED] {concept_name}  ← 单元概念 "
                      f"(笔记将落: notes/{subject}/G{grade_c}S{sem_c}/{concept_name}.md)")
            else:
                # 不动 maturity / reviewed；仅补缺失的学科元数据（供 km note 定位路径）
                changed = False
                for k, v in (("subject", subject), ("grade", grade_c), ("semester", sem_c)):
                    if not existing.get(k):
                        existing[k] = v
                        changed = True
                if changed:
                    existing["last_updated"] = today
                    save_yaml(yaml_path, with_schema_version(existing))
    return created


def concept_candidates_from_file(md_path: Path, cleaned_root: Path, depth: int = 1) -> list[str]:
    """从文件名 + 标题提取候选概念名（已 slugify）。

    depth=1: 文件名 + 所有 H1 标题
    depth=2: 文件名 + 所有 H1 + 所有 H2 标题
    """
    candidates: list[str] = []

    # 文件名：去 .md，把路径拍平
    rel = md_path.relative_to(cleaned_root).with_suffix("")
    name_slug = slugify("_".join(rel.parts))
    if name_slug:
        candidates.append(name_slug)

    try:
        frontmatter, body = load_frontmatter(md_path)
    except Exception:
        return candidates

    # Frontmatter concepts field — always parsed regardless of --depth
    fm_concepts = frontmatter.get("concepts") if isinstance(frontmatter, dict) else None
    if fm_concepts and isinstance(fm_concepts, list):
        for c in fm_concepts:
            slug = slugify(str(c))
            if slug and slug not in candidates:
                candidates.append(slug)

    # H1 (always — capture all H1 headings)
    for m in _H1_RE.finditer(body):
        h_slug = slugify(m.group(1))
        if h_slug and h_slug not in candidates:
            candidates.append(h_slug)

    # H2 (only if depth >= 2)
    if depth >= 2:
        for m in _H2_RE.finditer(body):
            h_slug = slugify(m.group(1))
            if h_slug and h_slug not in candidates:
                candidates.append(h_slug)

    return candidates


def upsert_concept(
    concept_name: str,
    source_rel: str,
    paths: Paths,
) -> str:
    """
    创建或更新一个概念 YAML。返回 'created' / 'updated' / 'unchanged'。

    ⚠️ 不自动升阶 maturity：
       本脚本只追加 sources 和刷新 last_updated。
       maturity 永远保持 L0，直到人类通过 `km promote <concept> <level>` 显式升阶。
       这是 anti-hallucination 原则：文件存在 ≠ 人类读过。
    """
    yaml_path = paths.meta_concepts / f"{concept_name}.yaml"
    today = today_iso()
    existing = load_or_default(yaml_path, default=None)

    if existing is None:
        data = {
            "concept": concept_name,
            "aliases": [],
            "maturity": "L0",
            "reviewed": False,
            "first_seen": today,
            "last_updated": today,
            "sources": [source_rel],
            "notes_ref": None,
            "promoted_history": [],
            "gaps": [],
        }
        save_yaml(yaml_path, with_schema_version(data))
        return "created"

    sources = list(existing.get("sources") or [])
    if source_rel in sources:
        return "unchanged"
    sources.append(source_rel)
    existing["sources"] = sorted(set(sources))
    existing["last_updated"] = today
    # 注意：不动 maturity / reviewed —— 这是人类的判断领地
    save_yaml(yaml_path, with_schema_version(existing))
    return "updated"


def run(paths: Paths, prefix: str | None, depth: int = 1,
        subject: str | None = None, grade: str | None = None,
        semester: str | None = None) -> dict:
    cleaned_root = paths.artifacts_cleaned
    if not cleaned_root.exists():
        print(f"[ERROR] cleaned 目录不存在: {cleaned_root}", file=sys.stderr)
        sys.exit(1)
    paths.meta_concepts.mkdir(parents=True, exist_ok=True)

    base = cleaned_root / prefix if prefix else cleaned_root
    if not base.exists():
        print(f"[ERROR] prefix 路径不存在: {base}", file=sys.stderr)
        sys.exit(1)

    stats = {"created": 0, "updated": 0, "unchanged": 0, "files": 0}

    for md_path in sorted(base.rglob("*.md")):
        stats["files"] += 1
        source_rel = "artifacts/cleaned/" + str(
            md_path.relative_to(cleaned_root)
        ).replace("\\", "/")
        for cand in concept_candidates_from_file(md_path, cleaned_root, depth=depth):
            result = upsert_concept(cand, source_rel, paths)
            stats[result] += 1
            print(f"  [{result.upper():9}] {cand}  ←  {md_path.name}")

    # ── 按单元拆分（首用者无需手动建单元概念即可得结构正确的分单元 KB）──
    # 需要 subject/grade/semester 来确定笔记落盘路径
    # notes/<subject>/G<grade>S<sem>/<N>_单元.md
    if subject is None or grade is None or semester is None:
        subject, grade, semester = _derive_gsm(paths, subject, grade, semester)
    if subject and grade and semester:
        n = _create_unit_concepts(paths, subject, grade, semester)
        stats["units_created"] = n
        if n:
            print(f"\n  [OK] 已据教材目录为 {subject} G{grade}S{semester} "
                  f"自动建 {n} 个单元概念（notes_ref 待 `km note` 填充后生效）")

    return stats


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="建立 / 更新 meta/concepts/*.yaml",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--prefix", default=None, metavar="PATH",
                        help="只处理 cleaned/<prefix>/ 下的文件")
    parser.add_argument("--depth", type=int, choices=[1, 2], default=1,
                        help="标题扫描深度: 1=仅 H1, 2=H1+H2 (default: 1)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)
    print(f"DATA_ROOT: {root}")
    print(f"目标目录 : {paths.artifacts_cleaned}{('/' + args.prefix) if args.prefix else ''}\n")

    stats = run(paths, prefix=args.prefix, depth=args.depth)

    print("\n── 索引摘要 ──")
    print(f"  扫描文件 : {stats['files']}")
    print(f"  新建概念 : {stats['created']}")
    print(f"  更新概念 : {stats['updated']}")
    print(f"  未变概念 : {stats['unchanged']}")
    print(f"\n[OK] 概念目录: {paths.meta_concepts}")


if __name__ == "__main__":
    main()
