#!/usr/bin/env python3
"""
test_scripts.py - 本地冒烟测试（无需 pytest）

在临时目录中模拟 DATA_ROOT，验证各脚本核心逻辑。

运行：
  python test_scripts.py
"""

import shutil
import sys
import tempfile
from pathlib import Path
from datetime import date, timedelta


class SkipTest(Exception):
    """测试需要可选依赖或运行环境，当前条件不满足时抛出。
    
    继承自 unittest.SkipTest 使 pytest 也能正确识别为跳过。
    """
    pass


# 让 pytest 能正确识别 SkipTest 为跳过（兼容 standalone 和 pytest 两种运行模式）
try:
    import unittest as _unittest
    SkipTest = type('SkipTest', (_unittest.SkipTest,), {
        '__doc__': '测试需要可选依赖或运行环境，当前条件不满足时抛出。'
    })
except Exception:
    pass

_TEMP_DIRS: list[Path] = []

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from utils.paths import Paths
from utils.yaml_io import load_yaml, save_yaml, load_or_default


def _mkdtemp(prefix: str = "km_test_") -> str:
    tmp = tempfile.mkdtemp(prefix=prefix)
    _TEMP_DIRS.append(Path(tmp))
    return tmp


def make_test_root() -> tuple[Path, Paths]:
    root = Path(_mkdtemp("km_test_"))
    paths = Paths(root)
    paths.ensure_dirs()
    return root, paths


def write_concept(paths: Paths, name: str, data: dict) -> None:
    save_yaml(paths.meta_concepts / f"{name}.yaml", data)


# ── 直接导入被测逻辑 ──────────────────────────────────────────
from review.promote_note import promote, validate_promotion
from cognition.detect_gaps import detect_all, merge_gaps
from ingest.extract_text import normalize_text, is_text_file
from ingest.clean_directory import clean_directory
from index.generate_metadata import run as gen_metadata_run
from index.build_concept_index import run as build_index_run, slugify, concept_candidates_from_file
from index.generate_notes import generate_note
from cognition.assess_maturity import suggest_level
from cognition.update_understanding_map import build_map
from cognition.suggest_next_concepts import collect as collect_suggestions
from review.review_notes import collect as collect_review
from export.generate_report import render_report
from export.export_understanding import render as render_understanding
from utils.yaml_io import load_frontmatter


# ─────────────────────────────────────────────────────────────
# Test: promote L1 → L2 正常升阶
# ─────────────────────────────────────────────────────────────
def test_promote_normal():
    _, paths = make_test_root()
    write_concept(paths, "foo", {
        "concept": "foo",
        "maturity": "L1",
        "reviewed": False,
        "last_updated": date.today().isoformat(),
        "promoted_history": [],
    })
    promote("foo", "L2", paths)
    data = load_yaml(paths.meta_concepts / "foo.yaml")
    assert data["maturity"] == "L2", f"期望 L2，得到 {data['maturity']}"
    assert len(data["promoted_history"]) == 1
    um = load_or_default(paths.understanding_map, {})
    assert um["concepts"]["foo"]["maturity"] == "L2"
    print("  ✅ test_promote_normal")


# ─────────────────────────────────────────────────────────────
# Test: promote L3 自动设置 reviewed=True
# ─────────────────────────────────────────────────────────────
def test_promote_l3_sets_reviewed():
    _, paths = make_test_root()
    write_concept(paths, "bar", {
        "concept": "bar",
        "maturity": "L2",
        "reviewed": False,
        "promoted_history": [],
    })
    promote("bar", "L3", paths)
    data = load_yaml(paths.meta_concepts / "bar.yaml")
    assert data["reviewed"] is True, "L3 升阶后 reviewed 应为 True"
    print("  ✅ test_promote_l3_sets_reviewed")


# ─────────────────────────────────────────────────────────────
# Test: 降阶应被拒绝
# ─────────────────────────────────────────────────────────────
def test_promote_reject_downgrade():
    try:
        validate_promotion("L3", "L2", "test_concept")
        print("  ❌ test_promote_reject_downgrade: 应该 sys.exit 但没有")
        return
    except SystemExit as e:
        assert e.code == 1
    print("  ✅ test_promote_reject_downgrade")


# ─────────────────────────────────────────────────────────────
# Test: detect_gaps 发现 unreviewed + no_source
# ─────────────────────────────────────────────────────────────
def test_detect_unreviewed_and_no_source():
    _, paths = make_test_root()
    write_concept(paths, "alpha", {
        "concept": "alpha",
        "maturity": "L2",
        "reviewed": False,       # ← 应触发 unreviewed
        "sources": [],           # ← 应触发 no_source
        "last_updated": date.today().isoformat(),
    })
    gaps = detect_all(paths, stale_days=30)
    types = {g["type"] for g in gaps}
    assert "unreviewed" in types, f"期望 unreviewed，实际: {types}"
    assert "no_source" in types, f"期望 no_source，实际: {types}"
    print("  ✅ test_detect_unreviewed_and_no_source")


# ─────────────────────────────────────────────────────────────
# Test: detect_gaps 发现 stale
# ─────────────────────────────────────────────────────────────
def test_detect_stale():
    _, paths = make_test_root()
    old_date = (date.today() - timedelta(days=60)).isoformat()
    write_concept(paths, "beta", {
        "concept": "beta",
        "maturity": "L1",
        "reviewed": False,
        "last_updated": old_date,   # ← 60 天未更新
        "sources": ["some_file.md"],
    })
    gaps = detect_all(paths, stale_days=30)
    types = {g["type"] for g in gaps}
    assert "stale" in types, f"期望 stale，实际: {types}"
    print("  ✅ test_detect_stale")


# ─────────────────────────────────────────────────────────────
# Test: merge_gaps 保留 closed 条目
# ─────────────────────────────────────────────────────────────
def test_merge_preserves_closed():
    existing = {
        "gaps": [
            {"id": "gap_old_explicit_1", "concept": "old", "status": "closed"},
            {"id": "gap_open_1", "concept": "open_concept", "status": "open"},
        ]
    }
    new_gaps = [
        {"id": "gap_new_stale_1", "concept": "new", "type": "stale",
         "description": "x", "severity": "low",
         "detected_at": date.today().isoformat(), "status": "open", "source_hint": None}
    ]
    merged = merge_gaps(existing, new_gaps)
    ids = {g["id"] for g in merged["gaps"]}
    assert "gap_old_explicit_1" in ids, "closed 条目应被保留"
    assert "gap_open_1" in ids, "已有 open 条目应被保留"
    assert "gap_new_stale_1" in ids, "新 gap 应被追加"
    print("  ✅ test_merge_preserves_closed")


# ─────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────
# Test: extract_text 规范化文本
# ─────────────────────────────────────────────────────────────
def test_normalize_text_strips_ctrl_and_blanklines():
    raw = "hello\x00world\r\n\n\n\nfoo  \n"
    out = normalize_text(raw)
    assert "\x00" not in out, "控制字符应被移除"
    assert "\r" not in out, "\\r 应被统一为 \\n"
    assert "\n\n\n" not in out, "3+ 空行应被压缩"
    assert out.endswith("\n"), "应以换行结尾"
    print("  ✅ test_normalize_text_strips_ctrl_and_blanklines")


def test_is_text_file():
    assert is_text_file(Path("a.md"))
    assert is_text_file(Path("b.PY"))
    assert not is_text_file(Path("c.exe"))
    print("  ✅ test_is_text_file")


# ─────────────────────────────────────────────────────────────
# Test: clean_directory 写入 cleaned/
# ─────────────────────────────────────────────────────────────
def test_clean_directory_end_to_end():
    _, paths = make_test_root()
    src = paths.root / "src"
    src.mkdir()
    (src / "doc.txt").write_text("# Hello\n\nworld\r\n", encoding="utf-8")
    (src / "ignore.bin").write_bytes(b"\x00\x01\x02")
    stats = clean_directory(src, paths, force=False, dry_run=False)
    assert stats["cleaned"] == 1, f"应清洗 1 个 txt，实际 {stats}"
    out = paths.artifacts_cleaned / "doc.md"
    assert out.exists(), "应输出 .md"
    print("  ✅ test_clean_directory_end_to_end")


# ─────────────────────────────────────────────────────────────
# Test: generate_metadata 补 frontmatter
# ─────────────────────────────────────────────────────────────
def test_generate_metadata_adds_frontmatter():
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    f = paths.artifacts_cleaned / "x.md"
    f.write_text("# X\n\nhello world\n", encoding="utf-8")
    stats = gen_metadata_run(paths, overwrite=False)
    assert stats["added"] == 1
    fm, _ = load_frontmatter(f)
    assert fm.get("reviewed") is False
    assert fm.get("source") == "x.md"
    assert fm.get("word_count", 0) > 0
    print("  ✅ test_generate_metadata_adds_frontmatter")


# ─────────────────────────────────────────────────────────────
# Test: build_concept_index 创建 yaml + 重跑不重复
# ─────────────────────────────────────────────────────────────
def test_build_concept_index_idempotent():
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    (paths.artifacts_cleaned / "rru.md").write_text("# RRU Architecture\n\nfoo\n", encoding="utf-8")
    s1 = build_index_run(paths, prefix=None)
    s2 = build_index_run(paths, prefix=None)
    assert s1["created"] >= 1, "首次应有 created"
    assert s2["created"] == 0, "再跑不应再 create"
    assert s2["unchanged"] >= 1, "再跑应 unchanged"
    # 关键不变量：索引脚本永远不动 maturity，maturity 是人类领地
    rru = load_yaml(paths.meta_concepts / "rru.yaml")
    assert rru["maturity"] == "L0", f"build_concept_index 不应自动升阶，实际: {rru['maturity']}"
    assert rru["reviewed"] is False, "build_concept_index 不应自动 review"
    assert "schema_version" in rru, "concept yaml 必须带 schema_version"
    print("  ✅ test_build_concept_index_idempotent")


# ─────────────────────────────────────────────────────────────
# Test: build_concept_index 即使有多份 source 仍然保持 L0
# ─────────────────────────────────────────────────────────────
def test_build_concept_index_never_auto_promotes():
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    for i in range(3):
        (paths.artifacts_cleaned / f"src{i}.md").write_text(f"# Topic\n\nbody {i}\n", encoding="utf-8")
    build_index_run(paths, prefix=None)
    topic = load_yaml(paths.meta_concepts / "topic.yaml")
    assert topic["maturity"] == "L0", "即使聚合多份 source 也不应自动升阶"
    print("  ✅ test_build_concept_index_never_auto_promotes")


def test_slugify():
    assert slugify("Hello World") == "hello_world"
    assert slugify("RRU 架构") == "rru_架构"
    print("  ✅ test_slugify")


# ─────────────────────────────────────────────────────────────
# Test: generate_note 创建骨架并写回 notes_ref
# ─────────────────────────────────────────────────────────────
def test_generate_note_creates_skeleton():
    _, paths = make_test_root()
    write_concept(paths, "alpha", {
        "concept": "alpha",
        "maturity": "L1",
        "reviewed": False,
        "sources": ["artifacts/cleaned/alpha.md"],
    })
    note_path = generate_note("alpha", paths, force=False)
    assert note_path.exists()
    fm, body = load_frontmatter(note_path)
    assert fm.get("reviewed") is False
    assert fm.get("human_review_required") is True
    assert "## 关键问题" in body
    # notes_ref 写回
    concept = load_yaml(paths.meta_concepts / "alpha.yaml")
    assert concept["notes_ref"] == "notes/alpha_draft.md"
    print("  ✅ test_generate_note_creates_skeleton")


# ─────────────────────────────────────────────────────────────
# Test: assess_maturity 不修改文件，仅给建议
# ─────────────────────────────────────────────────────────────
def test_suggest_level_rules():
    # 无 sources → L0
    s, _ = suggest_level({"maturity": "L1", "sources": []}, note_exists=False)
    assert s == "L0"
    # 有 sources 无 notes → L1
    s, _ = suggest_level({"maturity": "L0", "sources": ["x"]}, note_exists=False)
    assert s == "L1"
    # 有 LLM draft 但未 review → 保持当前等级（Design 1 修复：不能因文件存在就断言升阶）
    s, _ = suggest_level(
        {"maturity": "L1", "sources": ["x"], "notes_ref": "notes/a.md", "reviewed": False},
        note_exists=True,
    )
    assert s == "L1", f"有 draft 但未 review 时应保持当前等级 L1，而非 {s}"
    # L3 保持不变
    s, _ = suggest_level({"maturity": "L3", "sources": ["x"]}, note_exists=True)
    assert s == "L3"
    print("  ✅ test_suggest_level_rules")


# ─────────────────────────────────────────────────────────────
# Test: build_map 投影 + 保留 notes
# ─────────────────────────────────────────────────────────────
def test_build_map_preserves_human_notes():
    _, paths = make_test_root()
    write_concept(paths, "k", {"concept": "k", "maturity": "L2", "reviewed": True})
    # 模拟已有的 understanding_map（含人写 notes）
    save_yaml(paths.understanding_map, {
        "last_updated": "2026-01-01",
        "concepts": {"k": {"maturity": "L1", "reviewed": False, "notes": "我写的备注"}},
    })
    um = build_map(paths)
    assert um["concepts"]["k"]["maturity"] == "L2", "应反映 concept 实际状态"
    assert um["concepts"]["k"]["reviewed"] is True
    assert um["concepts"]["k"]["notes"] == "我写的备注", "应保留人类备注"
    print("  ✅ test_build_map_preserves_human_notes")


# ─────────────────────────────────────────────────────────────
# Test: suggest_next 候选过滤
# ─────────────────────────────────────────────────────────────
def test_suggest_next_filters_l0_and_reviewed():
    _, paths = make_test_root()
    write_concept(paths, "c0", {"concept": "c0", "maturity": "L0"})
    write_concept(paths, "c1", {"concept": "c1", "maturity": "L1", "reviewed": False, "sources": ["a", "b"]})
    write_concept(paths, "c2", {"concept": "c2", "maturity": "L2", "reviewed": False, "gaps": ["x", "y"]})
    write_concept(paths, "c3", {"concept": "c3", "maturity": "L2", "reviewed": True})
    rows = collect_suggestions(paths)
    names = {r["concept"] for r in rows}
    assert "c0" not in names, "L0 应被排除"
    assert "c3" not in names, "reviewed=True 应被排除"
    assert "c1" in names and "c2" in names
    assert rows[0]["concept"] == "c2", "L2+gaps 应排前"
    print("  ✅ test_suggest_next_filters_l0_and_reviewed")


# ─────────────────────────────────────────────────────────────
# Test: review_notes 只列未 reviewed
# ─────────────────────────────────────────────────────────────
def test_review_notes_pending_only():
    _, paths = make_test_root()
    paths.notes.mkdir(parents=True, exist_ok=True)
    n1 = paths.notes / "draft1.md"
    n2 = paths.notes / "done.md"
    from utils.yaml_io import save_frontmatter
    save_frontmatter(n1, {"reviewed": False, "title": "Draft 1"}, "body")
    save_frontmatter(n2, {"reviewed": True, "title": "Done"}, "body")
    pending = collect_review(paths, show_all=False)
    names = {r["file"] for r in pending}
    assert "draft1.md" in names
    assert "done.md" not in names
    allrows = collect_review(paths, show_all=True)
    assert len(allrows) == 2
    print("  ✅ test_review_notes_pending_only")


# ─────────────────────────────────────────────────────────────
# Test: generate_report 输出包含核心区块
# ─────────────────────────────────────────────────────────────
def test_generate_report_contains_sections():
    _, paths = make_test_root()
    write_concept(paths, "z", {"concept": "z", "maturity": "L1", "reviewed": False, "sources": ["x"]})
    text = render_report(paths)
    assert "概念成熟度分布" in text
    assert "待 review" in text
    assert "开放的知识缺口" in text
    assert "推荐下一步学习" in text
    print("  ✅ test_generate_report_contains_sections")


# ─────────────────────────────────────────────────────────────
# Test: export_understanding 按 level 分组
# ─────────────────────────────────────────────────────────────
def test_export_understanding_groups_by_level():
    _, paths = make_test_root()
    um = {
        "last_updated": "2026-05-21",
        "concepts": {
            "a": {"maturity": "L3", "reviewed": True, "notes": None},
            "b": {"maturity": "L1", "reviewed": False, "notes": None},
        },
    }
    text = render_understanding(um, paths)
    assert "## L3" in text and "## L1" in text
    assert "**a**" in text and "**b**" in text
    print("  ✅ test_export_understanding_groups_by_level")


# ─────────────────────────────────────────────────────────────
# Test: promote 联动关闭 unreviewed/stale 类型的 gap
# ─────────────────────────────────────────────────────────────
def test_promote_closes_unreviewed_and_stale_gaps():
    _, paths = make_test_root()
    write_concept(paths, "gamma", {
        "concept": "gamma",
        "maturity": "L1",
        "reviewed": False,
        "sources": ["x"],
        "promoted_history": [],
    })
    save_yaml(paths.knowledge_gaps, {"gaps": [
        {"id": "gap_gamma_unreviewed", "concept": "gamma", "type": "unreviewed",
         "description": "x", "severity": "medium",
         "detected_at": date.today().isoformat(), "status": "open"},
        {"id": "gap_gamma_stale", "concept": "gamma", "type": "stale",
         "description": "y", "severity": "low",
         "detected_at": date.today().isoformat(), "status": "open"},
        {"id": "gap_other_unreviewed", "concept": "other", "type": "unreviewed",
         "description": "z", "severity": "medium",
         "detected_at": date.today().isoformat(), "status": "open"},
    ]})
    promote("gamma", "L2", paths)
    gaps = load_yaml(paths.knowledge_gaps)["gaps"]
    by_id = {g["id"]: g for g in gaps}
    assert by_id["gap_gamma_unreviewed"]["status"] == "closed", "同概念 unreviewed 应被关闭"
    assert "closed_at" in by_id["gap_gamma_unreviewed"]
    assert by_id["gap_gamma_stale"]["status"] == "closed", "同概念 stale 应被关闭"
    assert by_id["gap_other_unreviewed"]["status"] == "open", "其它概念的 gap 不该被动"
    print("  ✅ test_promote_closes_unreviewed_and_stale_gaps")


# ─────────────────────────────────────────────────────────────
# Test: promote 不关闭 explicit 类型 gap（人类主权）
# ─────────────────────────────────────────────────────────────
def test_promote_preserves_explicit_gaps():
    _, paths = make_test_root()
    write_concept(paths, "delta", {
        "concept": "delta",
        "maturity": "L2",
        "reviewed": False,
        "sources": ["x"],
        "promoted_history": [],
    })
    save_yaml(paths.knowledge_gaps, {"gaps": [
        {"id": "gap_delta_explicit_1", "concept": "delta", "type": "explicit",
         "description": "我还不懂某子主题", "severity": "high",
         "detected_at": date.today().isoformat(), "status": "open"},
    ]})
    promote("delta", "L3", paths)
    gaps = load_yaml(paths.knowledge_gaps)["gaps"]
    assert gaps[0]["status"] == "open", "explicit 类型 gap 必须由人类手动 close"
    print("  ✅ test_promote_preserves_explicit_gaps")


# ─────────────────────────────────────────────────────────────
# Test: promote 写入的 yaml 必带 schema_version 与 reviewed_at
# ─────────────────────────────────────────────────────────────
def test_promote_writes_schema_and_reviewed_at():
    _, paths = make_test_root()
    write_concept(paths, "epsilon", {
        "concept": "epsilon", "maturity": "L1", "reviewed": False,
        "promoted_history": [],
    })
    promote("epsilon", "L2", paths)
    data = load_yaml(paths.meta_concepts / "epsilon.yaml")
    assert data.get("schema_version") == 1, "concept yaml 必带 schema_version=1"
    assert data.get("reviewed_at"), "L2+ 升阶应记录 reviewed_at"
    um = load_yaml(paths.understanding_map)
    assert um.get("schema_version") == 1, "understanding_map 必带 schema_version=1"
    print("  ✅ test_promote_writes_schema_and_reviewed_at")


# ─────────────────────────────────────────────────────────────
# Test: yaml_io 时间工具
# ─────────────────────────────────────────────────────────────
def test_today_iso_format():
    from utils.yaml_io import today_iso
    s = today_iso()
    assert len(s) == 10 and s[4] == "-" and s[7] == "-", f"非 ISO 格式: {s}"
    print("  ✅ test_today_iso_format")


def test_parse_date_accepts_str_and_date():
    from utils.yaml_io import parse_date
    assert parse_date("2026-05-21") == date(2026, 5, 21)
    assert parse_date(date(2026, 5, 21)) == date(2026, 5, 21)
    try:
        parse_date(None)
    except ValueError:
        pass
    else:
        assert False, "parse_date(None) 应抛 ValueError"
    print("  ✅ test_parse_date_accepts_str_and_date")


def test_with_schema_version_preserves_existing():
    from utils.yaml_io import with_schema_version
    out = with_schema_version({"a": 1})
    assert out["schema_version"] == 1
    assert list(out.keys())[0] == "schema_version", "schema_version 应在最前"
    out2 = with_schema_version({"schema_version": 99, "a": 1})
    assert out2["schema_version"] == 99, "已有版本号应被保留"
    print("  ✅ test_with_schema_version_preserves_existing")


# ─────────────────────────────────────────────────────────────
# Test: km.py 子命令调度
# ─────────────────────────────────────────────────────────────
def test_km_dispatches_init():
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    km_main(["init", "--data-root", tmp])
    p = Paths(Path(tmp))
    assert p.meta_concepts.exists(), "init 应创建 meta/concepts"
    assert p.notes.exists()
    print("  ✅ test_km_dispatches_init")


def test_km_promote_end_to_end():
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    save_yaml(p.meta_concepts / "zeta.yaml", {
        "concept": "zeta", "maturity": "L1", "reviewed": False, "promoted_history": [],
    })
    km_main(["promote", "zeta", "L2", "--data-root", tmp])
    data = load_yaml(p.meta_concepts / "zeta.yaml")
    assert data["maturity"] == "L2"
    assert data["reviewed"] is True
    print("  ✅ test_km_promote_end_to_end")


def test_km_unknown_subcommand_errors():
    from km import main as km_main
    try:
        km_main(["bogus"])
    except SystemExit:
        pass
    else:
        assert False, "未知子命令应触发 argparse SystemExit"
    print("  ✅ test_km_unknown_subcommand_errors")


# ─────────────────────────────────────────────────────────────
# Test: km set / delete / gc / analyze
# ─────────────────────────────────────────────────────────────

def test_km_set_domain():
    """`km set domain <name>` 应写入 understanding_map.yaml 的 domain 字段。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    km_main(["set", "domain", "无线通信", "--data-root", tmp])
    um = load_yaml(p.understanding_map)
    assert um.get("domain") == "无线通信", "domain 字段应被写入"
    assert um.get("schema_version") == 1, "schema_version 应存在"
    print("  ✅ test_km_set_domain")


def test_km_delete_concept():
    """`km delete <concept> --yes` 应删除 YAML 并从 understanding_map 移除。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    save_yaml(p.meta_concepts / "alpha.yaml", {
        "concept": "alpha", "maturity": "L1",
        "reviewed": False, "sources": [], "promoted_history": [],
    })
    save_yaml(p.understanding_map, {
        "schema_version": 1,
        "concepts": {"alpha": {"maturity": "L1"}},
    })
    km_main(["delete", "alpha", "--yes", "--data-root", tmp])
    assert not (p.meta_concepts / "alpha.yaml").exists(), "YAML 应被删除"
    um = load_yaml(p.understanding_map)
    assert "alpha" not in (um.get("concepts") or {}), "应从 understanding_map 移除"
    print("  ✅ test_km_delete_concept")


def test_km_delete_closes_gaps():
    """`km delete --yes` 应关闭该概念的所有 open gap。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    save_yaml(p.meta_concepts / "beta.yaml", {
        "concept": "beta", "maturity": "L1", "sources": [],
    })
    save_yaml(p.knowledge_gaps, {
        "schema_version": 1,
        "gaps": [
            {"id": "gap::beta::unreviewed", "concept": "beta", "gap_type": "unreviewed", "status": "open"},
            {"id": "gap::gamma::stale", "concept": "gamma", "gap_type": "stale", "status": "open"},
        ],
    })
    km_main(["delete", "beta", "--yes", "--data-root", tmp])
    gaps_data = load_yaml(p.knowledge_gaps)
    beta_gaps = [g for g in gaps_data["gaps"] if g["concept"] == "beta"]
    assert all(g["status"] == "closed" for g in beta_gaps), "beta 的 gap 应被关闭"
    gamma_gaps = [g for g in gaps_data["gaps"] if g["concept"] == "gamma"]
    assert all(g["status"] == "open" for g in gamma_gaps), "gamma 的 gap 不应被影响"
    print("  ✅ test_km_delete_closes_gaps")


def test_km_delete_with_note():
    """`km delete --yes --delete-note` 应同时删除 note 文件。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    note_rel = "notes/beta.md"
    note_abs = p.root / note_rel
    note_abs.parent.mkdir(parents=True, exist_ok=True)
    note_abs.write_text("# beta\n草稿内容\n", encoding="utf-8")
    save_yaml(p.meta_concepts / "beta.yaml", {
        "concept": "beta", "maturity": "L1", "notes_ref": note_rel, "sources": [],
    })
    km_main(["delete", "beta", "--yes", "--delete-note", "--data-root", tmp])
    assert not (p.meta_concepts / "beta.yaml").exists()
    assert not note_abs.exists(), "--delete-note 应删除 note 文件"
    print("  ✅ test_km_delete_with_note")


def test_km_gc_reports_orphaned():
    """`km gc`（无 --prune）应报告孤立概念但不删除文件。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    save_yaml(p.meta_concepts / "orphan.yaml", {
        "concept": "orphan", "maturity": "L1",
        "sources": ["artifacts/cleaned/missing_source.md"],
    })
    km_main(["gc", "--data-root", tmp])
    assert (p.meta_concepts / "orphan.yaml").exists(), "dry-run 不应删除文件"
    print("  ✅ test_km_gc_reports_orphaned")


def test_km_gc_prune_removes_orphaned():
    """`km gc --prune` 应删除所有 sources 均已消失的概念 YAML。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    save_yaml(p.meta_concepts / "orphan.yaml", {
        "concept": "orphan", "maturity": "L1",
        "sources": ["artifacts/cleaned/missing_source.md"],
    })
    save_yaml(p.understanding_map, {
        "schema_version": 1,
        "concepts": {"orphan": {"maturity": "L1"}},
    })
    km_main(["gc", "--prune", "--data-root", tmp])
    assert not (p.meta_concepts / "orphan.yaml").exists(), "--prune 应删除孤立 YAML"
    um = load_yaml(p.understanding_map)
    assert "orphan" not in (um.get("concepts") or {}), "understanding_map 应同步移除"
    print("  ✅ test_km_gc_prune_removes_orphaned")


def test_km_gc_nulls_stale_notes_ref():
    """`km gc --prune` 应将 notes_ref 指向已消失文件的字段置 None。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    p = Paths(Path(tmp))
    p.ensure_dirs()
    # concept 有 source（存在），但 notes_ref 指向不存在的 note 文件
    src_file = p.artifacts_cleaned / "real_source.md"
    src_file.parent.mkdir(parents=True, exist_ok=True)
    src_file.write_text("real content", encoding="utf-8")
    save_yaml(p.meta_concepts / "delta.yaml", {
        "concept": "delta", "maturity": "L2",
        "sources": [str(src_file.relative_to(p.root))],
        "notes_ref": "notes/delta_missing.md",
    })
    km_main(["gc", "--prune", "--data-root", tmp])
    data = load_yaml(p.meta_concepts / "delta.yaml")
    assert data.get("notes_ref") is None, "失效 notes_ref 应被清空"
    assert (p.meta_concepts / "delta.yaml").exists(), "concept 本身不应被删除（有存活 source）"
    print("  ✅ test_km_gc_nulls_stale_notes_ref")


def test_km_analyze_pipeline():
    """`km analyze` 应完整跑完 5 个阶段，产出 cleaned 文件和 understanding_map.yaml。"""
    import tempfile
    from km import main as km_main
    tmp = _mkdtemp("km_cli_")
    src = Path(tmp) / "src"
    src.mkdir()
    (src / "intro.md").write_text(
        "# 深度学习\n\n反向传播算法是训练神经网络的核心方法。\n",
        encoding="utf-8",
    )
    km_main(["analyze", str(src), "--data-root", tmp, "--skip-gaps"])
    p = Paths(Path(tmp))
    assert (p.artifacts_cleaned / "intro.md").exists(), "cleaned 文件应存在"
    assert p.understanding_map.exists(), "understanding_map.yaml 应被创建"
    um = load_yaml(p.understanding_map)
    assert um.get("schema_version") == 1, "understanding_map 应有 schema_version"
    print("  ✅ test_km_analyze_pipeline")


# ═════════════════════════════════════════════════════════════
# ── 格式支持测试（TDD：先写，实现后通过）────────────────────────
# ═════════════════════════════════════════════════════════════

def _make_test_pdf(text: str = "Hello PDF") -> bytes:
    """动态构造含 ASCII 文本的最小合法 PDF（仅用于测试）。"""
    content = f"BT /F1 12 Tf 100 700 Td ({text}) Tj ET".encode("latin-1")
    header = b"%PDF-1.4\n"
    obj1   = b"1 0 obj\n<</Type /Catalog /Pages 2 0 R>>\nendobj\n"
    obj2   = b"2 0 obj\n<</Type /Pages /Kids [3 0 R] /Count 1>>\nendobj\n"
    obj3   = (b"3 0 obj\n"
              b"<</Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]"
              b" /Contents 4 0 R /Resources <</Font <</F1 5 0 R>>>>>>\n"
              b"endobj\n")
    obj4   = (b"4 0 obj\n<</Length " + str(len(content)).encode()
              + b">>\nstream\n" + content + b"\nendstream\nendobj\n")
    obj5   = b"5 0 obj\n<</Type /Font /Subtype /Type1 /BaseFont /Helvetica>>\nendobj\n"

    o1 = len(header)
    o2 = o1 + len(obj1)
    o3 = o2 + len(obj2)
    o4 = o3 + len(obj3)
    o5 = o4 + len(obj4)
    xref_pos = o5 + len(obj5)

    body = header + obj1 + obj2 + obj3 + obj4 + obj5
    xref = (
        b"xref\n0 6\n"
        b"0000000000 65535 f \n"
        + f"{o1:010d} 00000 n \n".encode()
        + f"{o2:010d} 00000 n \n".encode()
        + f"{o3:010d} 00000 n \n".encode()
        + f"{o4:010d} 00000 n \n".encode()
        + f"{o5:010d} 00000 n \n".encode()
    )
    trailer = (
        b"trailer\n<</Size 6 /Root 1 0 R>>\nstartxref\n"
        + str(xref_pos).encode()
        + b"\n%%EOF\n"
    )
    return body + xref + trailer


# ─────────────────────────────────────────────────────────────
# Test: .tex / .latex 被识别为文本文件，数学公式原样保留
# ─────────────────────────────────────────────────────────────
def test_tex_recognized_as_text_file():
    from ingest.extract_text import is_text_file
    assert is_text_file(Path("paper.tex")), ".tex 应被识别"
    assert is_text_file(Path("math.latex")), ".latex 应被识别"
    print("  ✅ test_tex_recognized_as_text_file")


def test_tex_extract_preserves_math():
    from ingest.extract_text import extract
    latex = r"""
\documentclass{article}
\begin{document}
爱因斯坦方程：$E = mc^2$

积分公式：$$\int_0^\infty e^{-x^2} dx = \frac{\sqrt{\pi}}{2}$$
\end{document}
"""
    with tempfile.NamedTemporaryFile(suffix=".tex", mode="w", delete=False,
                                     encoding="utf-8") as f:
        f.write(latex)
        path = Path(f.name)
    try:
        text = extract(path)
        assert text is not None, ".tex 提取不应返回 None"
        assert "E = mc^2" in text, "数学公式应被保留"
        assert r"\frac{\sqrt{\pi}}{2}" in text, "LaTeX 命令应原样保留"
    finally:
        path.unlink()
    print("  ✅ test_tex_extract_preserves_math")


# ─────────────────────────────────────────────────────────────
# Test: .ipynb Jupyter Notebook 提取（stdlib json，无额外依赖）
# ─────────────────────────────────────────────────────────────
def test_ipynb_recognized_as_supported():
    from ingest.extract_text import is_text_file
    assert is_text_file(Path("analysis.ipynb")), ".ipynb 应被识别"
    print("  ✅ test_ipynb_recognized_as_supported")


def test_ipynb_extract_markdown_and_code():
    import json
    from ingest.format_extractors import extract_ipynb
    nb = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"language": "python"}},
        "cells": [
            {"cell_type": "markdown", "source": ["# 标题\n", "这是说明文字。"],
             "metadata": {}},
            {"cell_type": "code",
             "source": ["x = 1 + 1\n", "print(x)"],
             "outputs": [{"output_type": "stream", "text": ["2\n"]}],
             "metadata": {}},
        ],
    }
    with tempfile.NamedTemporaryFile(suffix=".ipynb", mode="w", delete=False,
                                     encoding="utf-8") as f:
        json.dump(nb, f)
        path = Path(f.name)
    try:
        text = extract_ipynb(path)
        assert text is not None
        assert "标题" in text, "Markdown cell 应被提取"
        assert "x = 1 + 1" in text, "code cell 应被提取"
        assert "2" in text, "输出应被提取"
    finally:
        path.unlink()
    print("  ✅ test_ipynb_extract_markdown_and_code")


def test_ipynb_empty_cells_skipped():
    import json
    from ingest.format_extractors import extract_ipynb
    nb = {
        "nbformat": 4, "nbformat_minor": 5,
        "metadata": {},
        "cells": [
            {"cell_type": "markdown", "source": [], "metadata": {}},
            {"cell_type": "code", "source": ["   "], "outputs": [], "metadata": {}},
            {"cell_type": "markdown", "source": ["有内容"], "metadata": {}},
        ],
    }
    with tempfile.NamedTemporaryFile(suffix=".ipynb", mode="w", delete=False,
                                     encoding="utf-8") as f:
        json.dump(nb, f)
        path = Path(f.name)
    try:
        text = extract_ipynb(path)
        assert text is not None
        assert text.strip() == "有内容", f"空 cell 不应出现在输出中，实际: {text!r}"
    finally:
        path.unlink()
    print("  ✅ test_ipynb_empty_cells_skipped")


def test_ipynb_via_extract_dispatches():
    """extract() 对 .ipynb 应走 BINARY_EXTRACTORS 分发路径。"""
    import json
    from ingest.extract_text import extract
    nb = {"nbformat": 4, "nbformat_minor": 5, "metadata": {},
          "cells": [{"cell_type": "markdown", "source": ["dispatch test"],
                     "metadata": {}}]}
    with tempfile.NamedTemporaryFile(suffix=".ipynb", mode="w", delete=False,
                                     encoding="utf-8") as f:
        json.dump(nb, f)
        path = Path(f.name)
    try:
        text = extract(path)
        assert text is not None
        assert "dispatch test" in text
    finally:
        path.unlink()
    print("  ✅ test_ipynb_via_extract_dispatches")


# ─────────────────────────────────────────────────────────────
# Test: PDF 提取（pdfplumber，可选）
# ─────────────────────────────────────────────────────────────
def test_pdf_missing_dep_returns_none():
    """pdfplumber 不可用时应优雅返回 None。"""
    import sys
    from ingest.format_extractors import extract_pdf
    sentinel = object()
    saved = sys.modules.pop("pdfplumber", sentinel)
    sys.modules["pdfplumber"] = None  # 阻断 import
    try:
        result = extract_pdf(Path("dummy.pdf"))
        assert result is None, "缺少 pdfplumber 时应返回 None"
    finally:
        sys.modules.pop("pdfplumber", None)
        if saved is not sentinel:
            sys.modules["pdfplumber"] = saved
    print("  ✅ test_pdf_missing_dep_returns_none")


def test_pdf_extract_text():
    """从最小合法 PDF 中提取文字（需要 pdfplumber）。"""
    try:
        import pdfplumber  # noqa: F401
    except ImportError:
        raise SkipTest("pdfplumber 未安装，跳过 PDF 提取测试")
    from ingest.format_extractors import extract_pdf
    pdf_bytes = _make_test_pdf("Hello PDF")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(pdf_bytes)
        path = Path(f.name)
    try:
        text = extract_pdf(path)
        assert text is not None, "PDF 提取不应返回 None"
        assert "Hello PDF" in text, f"应包含原文本，实际: {text!r}"
    finally:
        path.unlink()
    print("  ✅ test_pdf_extract_text")


def test_pdf_via_extract_dispatches():
    """extract() 对 .pdf 应走 BINARY_EXTRACTORS 路径。"""
    try:
        import pdfplumber  # noqa: F401
    except ImportError:
        raise SkipTest("pdfplumber 未安装")
    from ingest.extract_text import extract, is_text_file
    assert is_text_file(Path("doc.pdf")), ".pdf 应被 is_text_file 识别"
    pdf_bytes = _make_test_pdf("dispatch")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(pdf_bytes)
        path = Path(f.name)
    try:
        text = extract(path)
        assert text is not None
        assert "dispatch" in text
    finally:
        path.unlink()
    print("  ✅ test_pdf_via_extract_dispatches")


# ─────────────────────────────────────────────────────────────
# Test: Word .docx 提取（python-docx，可选）
# ─────────────────────────────────────────────────────────────
def test_docx_missing_dep_returns_none():
    import sys
    from ingest.format_extractors import extract_docx
    sentinel = object()
    saved = sys.modules.pop("docx", sentinel)
    sys.modules["docx"] = None
    try:
        result = extract_docx(Path("dummy.docx"))
        assert result is None
    finally:
        sys.modules.pop("docx", None)
        if saved is not sentinel:
            sys.modules["docx"] = saved
    print("  ✅ test_docx_missing_dep_returns_none")


def test_docx_extract_paragraphs():
    try:
        import docx  # noqa: F401
    except ImportError:
        raise SkipTest("python-docx 未安装")
    import docx as _docx
    from ingest.format_extractors import extract_docx
    doc = _docx.Document()
    doc.add_heading("测试标题", level=1)
    doc.add_paragraph("第一段：普通文字。")
    doc.add_paragraph("数学符号：E = mc²")
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        doc.save(f.name)
        path = Path(f.name)
    try:
        text = extract_docx(path)
        assert text is not None
        assert "测试标题" in text, "标题应被提取"
        assert "第一段" in text, "段落应被提取"
        assert "E = mc²" in text, "特殊字符应被保留"
    finally:
        path.unlink()
    print("  ✅ test_docx_extract_paragraphs")


def test_docx_extract_table():
    try:
        import docx  # noqa: F401
    except ImportError:
        raise SkipTest("python-docx 未安装")
    import docx as _docx
    from ingest.format_extractors import extract_docx
    doc = _docx.Document()
    table = doc.add_table(rows=2, cols=3)
    table.cell(0, 0).text = "概念"
    table.cell(0, 1).text = "等级"
    table.cell(0, 2).text = "备注"
    table.cell(1, 0).text = "beamforming"
    table.cell(1, 1).text = "L2"
    table.cell(1, 2).text = "已掌握"
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        doc.save(f.name)
        path = Path(f.name)
    try:
        text = extract_docx(path)
        assert text is not None
        assert "beamforming" in text, "表格内容应被提取"
        assert "已掌握" in text
    finally:
        path.unlink()
    print("  ✅ test_docx_extract_table")


# ─────────────────────────────────────────────────────────────
# Test: PowerPoint .pptx 提取（python-pptx，可选）
# ─────────────────────────────────────────────────────────────
def test_pptx_missing_dep_returns_none():
    import sys
    from ingest.format_extractors import extract_pptx
    sentinel = object()
    saved = sys.modules.pop("pptx", sentinel)
    sys.modules["pptx"] = None
    try:
        result = extract_pptx(Path("dummy.pptx"))
        assert result is None
    finally:
        sys.modules.pop("pptx", None)
        if saved is not sentinel:
            sys.modules["pptx"] = saved
    print("  ✅ test_pptx_missing_dep_returns_none")


def test_pptx_extract_slides():
    try:
        from pptx import Presentation  # noqa: F401
    except ImportError:
        raise SkipTest("python-pptx 未安装")
    from pptx import Presentation as _Prs
    from pptx.util import Inches
    from ingest.format_extractors import extract_pptx
    prs = _Prs()
    slide_layout = prs.slide_layouts[1]  # Title and Content
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = "RRU 架构概述"
    slide.placeholders[1].text = "天线端 → 射频模块 → 光纤 → BBU"
    with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
        prs.save(f.name)
        path = Path(f.name)
    try:
        text = extract_pptx(path)
        assert text is not None
        assert "RRU 架构概述" in text, "幻灯片标题应被提取"
        assert "天线端" in text, "幻灯片正文应被提取"
    finally:
        path.unlink()
    print("  ✅ test_pptx_extract_slides")


# ─────────────────────────────────────────────────────────────
# Test: Excel .xlsx 提取（openpyxl，可选）
# ─────────────────────────────────────────────────────────────
def test_xlsx_missing_dep_returns_none():
    import sys
    from ingest.format_extractors import extract_xlsx
    sentinel = object()
    saved = sys.modules.pop("openpyxl", sentinel)
    sys.modules["openpyxl"] = None
    try:
        result = extract_xlsx(Path("dummy.xlsx"))
        assert result is None
    finally:
        sys.modules.pop("openpyxl", None)
        if saved is not sentinel:
            sys.modules["openpyxl"] = saved
    print("  ✅ test_xlsx_missing_dep_returns_none")


def test_xlsx_extract_table():
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        raise SkipTest("openpyxl 未安装")
    import openpyxl as _xl
    from ingest.format_extractors import extract_xlsx
    wb = _xl.Workbook()
    ws = wb.active
    ws.title = "知识点"
    ws.append(["概念", "成熟度", "来源"])
    ws.append(["beamforming", "L2", "3GPP TS 38.214"])
    ws.append(["CPRI", "L1", "CPRI spec v7"])
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        wb.save(f.name)
        path = Path(f.name)
    try:
        text = extract_xlsx(path)
        assert text is not None
        assert "知识点" in text, "Sheet 名应出现"
        assert "beamforming" in text, "单元格内容应被提取"
        assert "3GPP TS 38.214" in text, "来源列应被提取"
    finally:
        path.unlink()
    print("  ✅ test_xlsx_extract_table")


def test_xlsx_multi_sheet():
    try:
        import openpyxl  # noqa: F401
    except ImportError:
        raise SkipTest("openpyxl 未安装")
    import openpyxl as _xl
    from ingest.format_extractors import extract_xlsx
    wb = _xl.Workbook()
    ws1 = wb.active
    ws1.title = "Sheet1"
    ws1.append(["数据A"])
    ws2 = wb.create_sheet("Sheet2")
    ws2.append(["数据B"])
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        wb.save(f.name)
        path = Path(f.name)
    try:
        text = extract_xlsx(path)
        assert "数据A" in text and "数据B" in text, "多 Sheet 均应被提取"
    finally:
        path.unlink()
    print("  ✅ test_xlsx_multi_sheet")


# ─────────────────────────────────────────────────────────────
# Test: clean_directory 流水线处理新格式
# ─────────────────────────────────────────────────────────────
def test_clean_directory_processes_tex():
    """.tex 文件应经由 clean_directory 输出到 artifacts/cleaned/。"""
    _, paths = make_test_root()
    src = paths.root / "src"
    src.mkdir()
    (src / "paper.tex").write_text(
        r"\documentclass{article}\begin{document}$E=mc^2$\end{document}",
        encoding="utf-8",
    )
    stats = clean_directory(src, paths, force=False, dry_run=False)
    assert stats["cleaned"] == 1, f".tex 应被清洗，实际 stats: {stats}"
    out = paths.artifacts_cleaned / "paper.md"
    assert out.exists(), "应输出 paper.md"
    content = out.read_text(encoding="utf-8")
    assert "E=mc^2" in content
    print("  ✅ test_clean_directory_processes_tex")


def test_clean_directory_processes_ipynb():
    """.ipynb 文件应经由 clean_directory 输出到 artifacts/cleaned/。"""
    import json
    _, paths = make_test_root()
    src = paths.root / "src"
    src.mkdir()
    nb = {"nbformat": 4, "nbformat_minor": 5, "metadata": {},
          "cells": [{"cell_type": "markdown", "source": ["notebook test"],
                     "metadata": {}}]}
    (src / "nb.ipynb").write_text(json.dumps(nb), encoding="utf-8")
    stats = clean_directory(src, paths, force=False, dry_run=False)
    assert stats["cleaned"] == 1, f".ipynb 应被清洗，实际: {stats}"
    out = paths.artifacts_cleaned / "nb.md"
    assert out.exists()
    content = out.read_text(encoding="utf-8")
    assert "notebook test" in content
    print("  ✅ test_clean_directory_processes_ipynb")


# ─────────────────────────────────────────────────────────────
# Test helpers: EPUB / ODT 内存文件构造
# ─────────────────────────────────────────────────────────────

def _make_test_epub(chapter_xhtml: str) -> bytes:
    """构造最小合法 EPUB（ZIP 结构）用于测试。"""
    import io, zipfile as _zf
    buf = io.BytesIO()
    with _zf.ZipFile(buf, "w") as zf:
        info = _zf.ZipInfo("mimetype")
        info.compress_type = _zf.ZIP_STORED
        zf.writestr(info, "application/epub+zip")
        zf.writestr("META-INF/container.xml", (
            '<?xml version="1.0"?>'
            '<container version="1.0"'
            ' xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            '<rootfiles>'
            '<rootfile full-path="OEBPS/content.opf"'
            ' media-type="application/oebps-package+xml"/>'
            '</rootfiles></container>'
        ))
        zf.writestr("OEBPS/content.opf", (
            '<?xml version="1.0"?>'
            '<package xmlns="http://www.idpf.org/2007/opf" version="2.0">'
            '<metadata/>'
            '<manifest>'
            '<item id="ch1" href="chapter1.xhtml"'
            ' media-type="application/xhtml+xml"/>'
            '</manifest>'
            '<spine><itemref idref="ch1"/></spine>'
            '</package>'
        ))
        zf.writestr("OEBPS/chapter1.xhtml", chapter_xhtml)
    return buf.getvalue()


def _make_test_odt(paragraphs: list, headings: dict | None = None) -> bytes:
    """构造最小合法 ODT（ZIP 结构）用于测试。headings: {index: level}"""
    import io, zipfile as _zf
    if headings is None:
        headings = {}
    T = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    rows = []
    for i, text in enumerate(paragraphs):
        if i in headings:
            lvl = headings[i]
            rows.append(
                f'<text:h xmlns:text="{T}" text:outline-level="{lvl}">{text}</text:h>'
            )
        else:
            rows.append(f'<text:p xmlns:text="{T}">{text}</text:p>')
    body = "\n".join(rows)
    O = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
    content_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<office:document-content xmlns:office="{O}">'
        f'<office:body><office:text>{body}</office:text></office:body>'
        '</office:document-content>'
    )
    buf = io.BytesIO()
    with _zf.ZipFile(buf, "w") as zf:
        zf.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        zf.writestr("content.xml", content_xml)
    return buf.getvalue()


# ─────────────────────────────────────────────────────────────
# Test: EPUB 提取（stdlib zipfile，无额外依赖）
# ─────────────────────────────────────────────────────────────

def test_epub_recognized_as_supported():
    from ingest.extract_text import is_text_file
    assert is_text_file(Path("book.epub")), ".epub 应被 is_text_file 识别"
    print("  ✅ test_epub_recognized_as_supported")


def test_epub_extract_chapter_text():
    from ingest.format_extractors import extract_epub
    chapter = "<html><body><h1>深度学习</h1><p>反向传播算法。</p></body></html>"
    epub_bytes = _make_test_epub(chapter)
    with tempfile.NamedTemporaryFile(suffix=".epub", delete=False) as f:
        f.write(epub_bytes)
        path = Path(f.name)
    try:
        text = extract_epub(path)
        assert text is not None, "应返回文本，非 None"
        assert "深度学习" in text, "章节标题应被提取"
        assert "反向传播算法" in text, "段落正文应被提取"
    finally:
        path.unlink()
    print("  ✅ test_epub_extract_chapter_text")


def test_epub_strips_html_tags():
    from ingest.format_extractors import extract_epub
    chapter = (
        "<html><head><style>body{color:red}</style></head>"
        "<body><p>可见文字</p><script>alert(1)</script></body></html>"
    )
    epub_bytes = _make_test_epub(chapter)
    with tempfile.NamedTemporaryFile(suffix=".epub", delete=False) as f:
        f.write(epub_bytes)
        path = Path(f.name)
    try:
        text = extract_epub(path)
        assert text is not None
        assert "<p>" not in text, "HTML 标签不应出现在输出中"
        assert "可见文字" in text
        assert "alert" not in text, "script 内容应被跳过"
        assert "color:red" not in text, "style 内容应被跳过"
    finally:
        path.unlink()
    print("  ✅ test_epub_strips_html_tags")


def test_epub_bad_file_returns_none():
    from ingest.format_extractors import extract_epub
    with tempfile.NamedTemporaryFile(suffix=".epub", delete=False) as f:
        f.write(b"not a zip file at all")
        path = Path(f.name)
    try:
        result = extract_epub(path)
        assert result is None, "无效 ZIP 应返回 None"
    finally:
        path.unlink()
    print("  ✅ test_epub_bad_file_returns_none")


def test_epub_via_extract_dispatches():
    from ingest.extract_text import extract, is_text_file
    chapter = "<html><body><p>dispatch test</p></body></html>"
    epub_bytes = _make_test_epub(chapter)
    with tempfile.NamedTemporaryFile(suffix=".epub", delete=False) as f:
        f.write(epub_bytes)
        path = Path(f.name)
    try:
        assert is_text_file(path)
        text = extract(path)
        assert text is not None
        assert "dispatch test" in text
    finally:
        path.unlink()
    print("  ✅ test_epub_via_extract_dispatches")


# ─────────────────────────────────────────────────────────────
# Test: ODT 提取（stdlib zipfile + xml.etree，无额外依赖）
# ─────────────────────────────────────────────────────────────

def test_odt_recognized_as_supported():
    from ingest.extract_text import is_text_file
    assert is_text_file(Path("doc.odt")), ".odt 应被 is_text_file 识别"
    print("  ✅ test_odt_recognized_as_supported")


def test_odt_extract_paragraphs():
    from ingest.format_extractors import extract_odt
    odt_bytes = _make_test_odt(["第一段", "矩阵分解与特征值", "第三段"])
    with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as f:
        f.write(odt_bytes)
        path = Path(f.name)
    try:
        text = extract_odt(path)
        assert text is not None
        assert "第一段" in text
        assert "矩阵分解与特征值" in text
        assert "第三段" in text
    finally:
        path.unlink()
    print("  ✅ test_odt_extract_paragraphs")


def test_odt_extract_headings():
    from ingest.format_extractors import extract_odt
    odt_bytes = _make_test_odt(
        ["章节标题", "正文段落"],
        headings={0: 1},  # 第一项为 H1
    )
    with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as f:
        f.write(odt_bytes)
        path = Path(f.name)
    try:
        text = extract_odt(path)
        assert text is not None
        assert "# 章节标题" in text, "H1 应转为 markdown # 标题"
        assert "正文段落" in text
    finally:
        path.unlink()
    print("  ✅ test_odt_extract_headings")


def test_odt_bad_file_returns_none():
    from ingest.format_extractors import extract_odt
    with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as f:
        f.write(b"not a zip")
        path = Path(f.name)
    try:
        result = extract_odt(path)
        assert result is None, "无效 ZIP 应返回 None"
    finally:
        path.unlink()
    print("  ✅ test_odt_bad_file_returns_none")


def test_odt_via_extract_dispatches():
    from ingest.extract_text import extract, is_text_file
    odt_bytes = _make_test_odt(["odt dispatch 测试"])
    with tempfile.NamedTemporaryFile(suffix=".odt", delete=False) as f:
        f.write(odt_bytes)
        path = Path(f.name)
    try:
        assert is_text_file(path)
        text = extract(path)
        assert text is not None
        assert "odt dispatch 测试" in text
    finally:
        path.unlink()
    print("  ✅ test_odt_via_extract_dispatches")


def test_clean_directory_processes_epub():
    """.epub 文件应经由 clean_directory 输出到 artifacts/cleaned/。"""
    _, paths = make_test_root()
    src = paths.root / "src"
    src.mkdir()
    chapter = "<html><body><h1>epub pipeline</h1><p>测试内容</p></body></html>"
    (src / "book.epub").write_bytes(_make_test_epub(chapter))
    stats = clean_directory(src, paths, force=False, dry_run=False)
    assert stats["cleaned"] == 1, f".epub 应被清洗，实际: {stats}"
    out = paths.artifacts_cleaned / "book.md"
    assert out.exists(), "应输出 book.md"
    content = out.read_text(encoding="utf-8")
    assert "epub pipeline" in content
    print("  ✅ test_clean_directory_processes_epub")


def test_clean_directory_processes_odt():
    """.odt 文件应经由 clean_directory 输出到 artifacts/cleaned/。"""
    _, paths = make_test_root()
    src = paths.root / "src"
    src.mkdir()
    (src / "doc.odt").write_bytes(_make_test_odt(["odt pipeline 测试"]))
    stats = clean_directory(src, paths, force=False, dry_run=False)
    assert stats["cleaned"] == 1, f".odt 应被清洗，实际: {stats}"
    out = paths.artifacts_cleaned / "doc.md"
    assert out.exists(), "应输出 doc.md"
    content = out.read_text(encoding="utf-8")
    assert "odt pipeline" in content
    print("  ✅ test_clean_directory_processes_odt")


# ─────────────────────────────────────────────────────────────
# Test: frontmatter concepts 字段解析
# ─────────────────────────────────────────────────────────────
def test_frontmatter_concepts_basic():
    """frontmatter 中的 concepts 列表应被 slugify 后加入候选。"""
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    f = paths.artifacts_cleaned / "doc.md"
    f.write_text("---\ntitle: Test\nconcepts: [Beam Forming, MIMO技术]\n---\n\n# Intro\n\nbody\n", encoding="utf-8")
    candidates = concept_candidates_from_file(f, paths.artifacts_cleaned)
    assert "beam_forming" in candidates, f"'Beam Forming' slugified 应在候选中，实际: {candidates}"
    assert "mimo技术" in candidates, f"'MIMO技术' slugified 应在候选中，实际: {candidates}"
    print("  ✅ test_frontmatter_concepts_basic")


def test_frontmatter_concepts_empty_list():
    """空 concepts 列表应不影响候选（仅有文件名和标题）。"""
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    f = paths.artifacts_cleaned / "doc.md"
    f.write_text("---\ntitle: Test\nconcepts: []\n---\n\n# Hello\n\nbody\n", encoding="utf-8")
    candidates = concept_candidates_from_file(f, paths.artifacts_cleaned)
    assert "doc" in candidates, "文件名 slug 应存在"
    assert "hello" in candidates, "H1 slug 应存在"
    assert len(candidates) == 2, f"空 concepts 不应增加候选，实际: {candidates}"
    print("  ✅ test_frontmatter_concepts_empty_list")


def test_frontmatter_concepts_missing():
    """缺少 concepts 字段时应正常工作（仅文件名+标题）。"""
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    f = paths.artifacts_cleaned / "doc.md"
    f.write_text("---\ntitle: Test\n---\n\n# World\n\nbody\n", encoding="utf-8")
    candidates = concept_candidates_from_file(f, paths.artifacts_cleaned)
    assert "doc" in candidates
    assert "world" in candidates
    print("  ✅ test_frontmatter_concepts_missing")


def test_frontmatter_concepts_non_string_values():
    """concepts 列表中的非字符串值应被 str() 转换后 slugify。"""
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    f = paths.artifacts_cleaned / "doc.md"
    # YAML 中 123 是整数，true 是布尔
    f.write_text("---\nconcepts: [123, true, 'normal']\n---\n\n# X\n\nbody\n", encoding="utf-8")
    candidates = concept_candidates_from_file(f, paths.artifacts_cleaned)
    assert "123" in candidates, f"整数 123 应被转为字符串后 slugify，实际: {candidates}"
    assert "true" in candidates, f"布尔 True 应被转为字符串后 slugify，实际: {candidates}"
    assert "normal" in candidates
    print("  ✅ test_frontmatter_concepts_non_string_values")


def test_frontmatter_concepts_deduplication():
    """frontmatter concepts 不应与文件名/标题产生的候选重复。"""
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    f = paths.artifacts_cleaned / "alpha.md"
    # concepts 里包含与文件名相同的 slug
    f.write_text("---\nconcepts: [alpha, beta]\n---\n\n# Alpha\n\nbody\n", encoding="utf-8")
    candidates = concept_candidates_from_file(f, paths.artifacts_cleaned)
    # "alpha" 应只出现一次（文件名已经产生了）
    assert candidates.count("alpha") == 1, f"alpha 应只出现一次，实际: {candidates}"
    assert "beta" in candidates
    print("  ✅ test_frontmatter_concepts_deduplication")


def test_frontmatter_concepts_whitespace_only():
    """全空白的 concept 名应被丢弃。"""
    _, paths = make_test_root()
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    f = paths.artifacts_cleaned / "doc.md"
    f.write_text("---\nconcepts: ['   ', 'valid']\n---\n\nbody\n", encoding="utf-8")
    candidates = concept_candidates_from_file(f, paths.artifacts_cleaned)
    # 空白 slugify 后为空字符串，不应加入
    for c in candidates:
        assert c.strip() != "", f"空 slug 不应出现在候选中: {candidates}"
    assert "valid" in candidates
    print("  ✅ test_frontmatter_concepts_whitespace_only")


# ─────────────────────────────────────────────────────────────
# Test: ensure_dirs 创建 views/ 子目录并且不创建 artifacts/raw/
# ─────────────────────────────────────────────────────────────
def test_ensure_dirs_creates_views_subdirs():
    """ensure_dirs() 应创建 views/projects, views/areas, views/resources, views/archive。"""
    root, paths = make_test_root()
    assert paths.views_projects.exists(), "views/projects 应被创建"
    assert paths.views_areas.exists(), "views/areas 应被创建"
    assert paths.views_resources.exists(), "views/resources 应被创建"
    assert paths.views_archive.exists(), "views/archive 应被创建"
    print("  ✅ test_ensure_dirs_creates_views_subdirs")


def test_ensure_dirs_no_artifacts_raw():
    """ensure_dirs() 不应创建 artifacts/raw/，只创建根级 raw/。"""
    root, paths = make_test_root()
    artifacts_raw = root / "artifacts" / "raw"
    assert not artifacts_raw.exists(), "artifacts/raw/ 不应被创建"
    assert paths.raw.exists(), "raw/ 应在根目录下被创建"
    print("  ✅ test_ensure_dirs_no_artifacts_raw")


def run_all():
    print("\n── knowledge-maturity 脚本冒烟测试 ──\n")
    tests = [
        # ── 核心流程 ──
        test_promote_normal,
        test_promote_l3_sets_reviewed,
        test_promote_reject_downgrade,
        test_detect_unreviewed_and_no_source,
        test_detect_stale,
        test_merge_preserves_closed,
        test_normalize_text_strips_ctrl_and_blanklines,
        test_is_text_file,
        test_clean_directory_end_to_end,
        test_generate_metadata_adds_frontmatter,
        test_build_concept_index_idempotent,
        test_build_concept_index_never_auto_promotes,
        test_slugify,
        test_generate_note_creates_skeleton,
        test_suggest_level_rules,
        test_build_map_preserves_human_notes,
        test_suggest_next_filters_l0_and_reviewed,
        test_review_notes_pending_only,
        test_generate_report_contains_sections,
        test_export_understanding_groups_by_level,
        test_promote_closes_unreviewed_and_stale_gaps,
        test_promote_preserves_explicit_gaps,
        test_promote_writes_schema_and_reviewed_at,
        test_today_iso_format,
        test_parse_date_accepts_str_and_date,
        test_with_schema_version_preserves_existing,
        test_km_dispatches_init,
        test_km_promote_end_to_end,
        test_km_unknown_subcommand_errors,
        # ── km set / delete / gc / analyze ──
        test_km_set_domain,
        test_km_delete_concept,
        test_km_delete_closes_gaps,
        test_km_delete_with_note,
        test_km_gc_reports_orphaned,
        test_km_gc_prune_removes_orphaned,
        test_km_gc_nulls_stale_notes_ref,
        test_km_analyze_pipeline,
        # ── 格式支持 ──
        test_tex_recognized_as_text_file,
        test_tex_extract_preserves_math,
        test_ipynb_recognized_as_supported,
        test_ipynb_extract_markdown_and_code,
        test_ipynb_empty_cells_skipped,
        test_ipynb_via_extract_dispatches,
        test_pdf_missing_dep_returns_none,
        test_pdf_extract_text,
        test_pdf_via_extract_dispatches,
        test_docx_missing_dep_returns_none,
        test_docx_extract_paragraphs,
        test_docx_extract_table,
        test_pptx_missing_dep_returns_none,
        test_pptx_extract_slides,
        test_xlsx_missing_dep_returns_none,
        test_xlsx_extract_table,
        test_xlsx_multi_sheet,
        test_clean_directory_processes_tex,
        test_clean_directory_processes_ipynb,
        # ── EPUB ──
        test_epub_recognized_as_supported,
        test_epub_extract_chapter_text,
        test_epub_strips_html_tags,
        test_epub_bad_file_returns_none,
        test_epub_via_extract_dispatches,
        test_clean_directory_processes_epub,
        # ── ODT ──
        test_odt_recognized_as_supported,
        test_odt_extract_paragraphs,
        test_odt_extract_headings,
        test_odt_bad_file_returns_none,
        test_odt_via_extract_dispatches,
        test_clean_directory_processes_odt,
        # ── Paths ensure_dirs ──
        test_ensure_dirs_creates_views_subdirs,
        test_ensure_dirs_no_artifacts_raw,
        # ── Frontmatter concepts ──
        test_frontmatter_concepts_basic,
        test_frontmatter_concepts_empty_list,
        test_frontmatter_concepts_missing,
        test_frontmatter_concepts_non_string_values,
        test_frontmatter_concepts_deduplication,
        test_frontmatter_concepts_whitespace_only,
    ]
    passed = 0
    failed = 0
    skipped = 0
    for t in tests:
        try:
            t()
            passed += 1
        except SkipTest as e:
            print(f"  ⏭  {t.__name__}: {e}")
            skipped += 1
        except Exception as e:
            print(f"  ❌ {t.__name__}: {e}")
            failed += 1

    print(f"\n{'─'*40}")
    print(f"  通过: {passed}  跳过: {skipped}  失败: {failed}")
    print(f"{'─'*40}\n")

    for d in _TEMP_DIRS:
        shutil.rmtree(d, ignore_errors=True)

    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    run_all()
