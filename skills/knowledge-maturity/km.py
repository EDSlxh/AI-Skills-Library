#!/usr/bin/env python3
"""
km - knowledge-maturity 统一 CLI

SKILL.md 中所有中文触发词 1:1 对应到这里的子命令。
LLM 在对话中应该只调用 `python km.py <subcmd> ...`，
不要直接调用底层脚本——这一层是 prompt 契约与实现之间的缓冲。

子命令一览：
  init        初始化 DATA_ROOT 目录结构
  analyze     完整分析：clean → metadata → index → map → gaps
  clean       只跑清洗步骤（调试用）
  note        为概念创建 LLM-draft note 骨架
  promote     人工升阶 maturity（联动关闭已解决的 gap）
  pending     列出 reviewed=false 的 notes
  gaps        扫描并更新 knowledge_gaps.yaml
  assess      给每个概念建议 maturity（只读）
  suggest     推荐下一个应深入的概念（只读）
  map         重建 understanding_map.yaml（--export 同时导出 markdown）
  report      生成 Markdown 状态报告
  snapshot    本地 git 快照（可选）

全局参数：
  --data-root PATH   覆盖 KM_DATA_ROOT 环境变量与 cwd 默认值

示例：
  python km.py init --data-root D:\\myknowledge
  python km.py analyze D:\\notes\\wireless
  python km.py promote rru_architecture L3
  python km.py map --export
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# ── Windows 终端编码兼容：避免 GBK 终端下打印 ✅ 等字符抛 UnicodeEncodeError ──
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from utils.paths import require_data_root, Paths  # noqa: E402


def _add_data_root(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--data-root",
        default=None,
        metavar="PATH",
        help="DATA_ROOT 路径（覆盖 KM_DATA_ROOT 与 cwd）",
    )


# ─── subcommand handlers ───────────────────────────────────────

def cmd_init(args: argparse.Namespace) -> None:
    root = Path(args.data_root).expanduser().resolve() if args.data_root else Path.cwd()
    paths = Paths(root)
    paths.ensure_dirs()
    print(f"[OK] 初始化完成: {root}")


def cmd_analyze(args: argparse.Namespace) -> None:
    from orchestrator.analyze_directory import analyze
    src_dir = Path(args.input_dir).expanduser().resolve()
    paths = Paths(require_data_root(args.data_root))
    paths.ensure_dirs()
    analyze(src_dir, paths, force=args.force, skip_gaps=args.skip_gaps,
            subject=args.subject, grade=args.grade, semester=args.semester)


def cmd_clean(args: argparse.Namespace) -> None:
    from ingest.clean_directory import clean_directory
    src_dir = Path(args.input_dir).expanduser().resolve()
    paths = Paths(require_data_root(args.data_root))
    paths.artifacts_cleaned.mkdir(parents=True, exist_ok=True)
    clean_directory(src_dir, paths, force=args.force, dry_run=args.dry_run)


def cmd_note(args: argparse.Namespace) -> None:
    from index.generate_notes import generate_note
    paths = Paths(require_data_root(args.data_root))
    note_path = generate_note(args.concept, paths, force=args.force)
    print(f"[OK] note 骨架: {note_path}")


def cmd_promote(args: argparse.Namespace) -> None:
    from review.promote_note import promote
    paths = Paths(require_data_root(args.data_root))
    promote(args.concept, args.level, paths, yes=args.yes)


def cmd_pending(args: argparse.Namespace) -> None:
    from review.review_notes import collect, print_table
    paths = Paths(require_data_root(args.data_root))
    rows = collect(paths, show_all=args.all)
    print_table(rows)


def cmd_gaps(args: argparse.Namespace) -> None:
    from cognition.detect_gaps import detect_all, merge_gaps, print_summary
    from utils.yaml_io import load_or_default, save_yaml, with_schema_version
    paths = Paths(require_data_root(args.data_root))
    new_gaps = detect_all(paths, stale_days=args.stale_days)
    existing = load_or_default(paths.knowledge_gaps, default={"gaps": []})
    merged = merge_gaps(existing, new_gaps)
    print_summary(merged)
    if not args.dry_run:
        save_yaml(paths.knowledge_gaps, with_schema_version(merged))
        print(f"[OK] 已写入: {paths.knowledge_gaps}")
    else:
        print("[DRY-RUN] 跳过写入。")


def cmd_assess(args: argparse.Namespace) -> None:
    from cognition.assess_maturity import assess, print_table
    paths = Paths(require_data_root(args.data_root))
    rows = assess(paths)
    if not rows:
        print("[INFO] 还没有任何概念。")
        return
    print_table(rows)


def cmd_suggest(args: argparse.Namespace) -> None:
    from cognition.suggest_next_concepts import collect
    paths = Paths(require_data_root(args.data_root))
    rows = collect(paths)
    if not rows:
        print("[INFO] 没有候选概念（L1/L2 且 reviewed=false 才会进入候选）。")
        return
    print(f"\n推荐学习（前 {min(args.top, len(rows))}）：\n")
    print(f"  {'#':>3}  {'CONCEPT':30}  {'LVL':4}  {'SRC':>3}  {'GAP':>3}  SCORE")
    print("  " + "-" * 70)
    for i, r in enumerate(rows[: args.top], 1):
        print(f"  {i:>3}  {r['concept'][:30]:30}  {r['maturity']:4}  "
              f"{r['sources']:>3}  {r['gaps']:>3}  {r['score']:>5}")


def cmd_map(args: argparse.Namespace) -> None:
    from cognition.update_understanding_map import build_map, print_distribution
    from utils.yaml_io import save_yaml, with_schema_version
    paths = Paths(require_data_root(args.data_root))
    um = build_map(paths)
    print_distribution(um)
    save_yaml(paths.understanding_map, with_schema_version(um))
    print(f"[OK] 已更新: {paths.understanding_map}")

    if args.export:
        from datetime import date
        from export.export_understanding import render
        paths.reports.mkdir(parents=True, exist_ok=True)
        out = paths.reports / f"understanding_{date.today().strftime('%Y%m%d')}.md"
        out.write_text(render(um, paths), encoding="utf-8")
        print(f"[OK] 已导出: {out}")


def cmd_report(args: argparse.Namespace) -> None:
    from datetime import date
    from export.generate_report import render_report
    paths = Paths(require_data_root(args.data_root))
    text = render_report(paths)
    if args.stdout:
        sys.stdout.write(text)
        return
    paths.reports.mkdir(parents=True, exist_ok=True)
    out = paths.reports / f"status_{date.today().strftime('%Y%m%d')}.md"
    out.write_text(text, encoding="utf-8")
    print(f"[OK] 报告已写入: {out}")


def cmd_snapshot(args: argparse.Namespace) -> None:
    from utils.git_snapshot import have_git, snapshot
    if not have_git():
        print("[SKIP] 系统未安装 git，跳过快照。")
        return
    root = require_data_root(args.data_root)
    snapshot(root, args.message)


def cmd_set(args: argparse.Namespace) -> None:
    from utils.yaml_io import load_or_default, save_yaml, with_schema_version, today_iso
    paths = Paths(require_data_root(args.data_root))
    um = load_or_default(paths.understanding_map, default={"concepts": {}})
    old = um.get(args.key)
    um[args.key] = args.value
    um["last_updated"] = today_iso()
    save_yaml(paths.understanding_map, with_schema_version(um))
    print(f"[OK] {args.key}: {old!r} → {args.value!r}")
    print(f"[OK] 已写入: {paths.understanding_map}")


def cmd_delete(args: argparse.Namespace) -> None:
    from utils.yaml_io import load_yaml, load_or_default, save_yaml, with_schema_version, today_iso
    paths = Paths(require_data_root(args.data_root))
    concept_name = args.concept
    concept_path = paths.meta_concepts / f"{concept_name}.yaml"

    if not concept_path.exists():
        print(f"[ERROR] 概念不存在: {concept_path}", file=sys.stderr)
        sys.exit(1)

    data = load_yaml(concept_path)
    notes_ref = data.get("notes_ref")
    print(f"将删除概念: {concept_name}")
    print(f"  maturity : {data.get('maturity', 'L0')}")
    print(f"  reviewed : {data.get('reviewed', False)}")
    if notes_ref:
        print(f"  notes_ref: {notes_ref}")
    print()

    if not args.yes:
        try:
            answer = input("确认删除？[y/N] ").strip().lower()
        except EOFError:
            print("[ERROR] 非交互环境：请传入 --yes 确认删除。", file=sys.stderr)
            sys.exit(1)
        if answer != "y":
            print("已取消。")
            return

    today = today_iso()

    concept_path.unlink()
    print(f"[DELETED] meta/concepts/{concept_name}.yaml")

    # 从 understanding_map 移除
    um = load_or_default(paths.understanding_map, default={"concepts": {}})
    concepts = um.get("concepts") or {}
    if concept_name in concepts:
        del concepts[concept_name]
        um["concepts"] = concepts
        um["last_updated"] = today
        save_yaml(paths.understanding_map, with_schema_version(um))
        print(f"[OK] 已从 understanding_map.yaml 移除")

    # 关闭该概念所有 open gap
    gaps_data = load_or_default(paths.knowledge_gaps, default={"gaps": []})
    gaps = gaps_data.get("gaps") or []
    closed_count = sum(
        1 for g in gaps
        if g.get("concept") == concept_name and g.get("status") != "closed"
    )
    if closed_count:
        for g in gaps:
            if g.get("concept") == concept_name and g.get("status") != "closed":
                g["status"] = "closed"
                g["closed_at"] = today
                g["closed_reason"] = "concept deleted by user"
        save_yaml(paths.knowledge_gaps, with_schema_version(gaps_data))
        print(f"[OK] 已关闭 {closed_count} 个相关 gap")

    # 可选同时删除 note 文件
    if notes_ref:
        note_path = paths.root / notes_ref
        if note_path.exists():
            if args.delete_note:
                note_path.unlink()
                print(f"[DELETED] {notes_ref}")
            else:
                print(f"[INFO] note 文件保留: {notes_ref}（传 --delete-note 同时删除）")

    print(f"\n[OK] 概念 '{concept_name}' 已删除。")


def cmd_gc(args: argparse.Namespace) -> None:
    from utils.yaml_io import load_yaml, load_or_default, save_yaml, with_schema_version, today_iso
    paths = Paths(require_data_root(args.data_root))

    if not paths.meta_concepts.exists():
        print("[INFO] meta/concepts/ 不存在，无需 gc。")
        return

    orphaned: list[str] = []
    has_missing: dict[str, list[str]] = {}
    stale_notes: list[tuple[str, str]] = []

    for yf in sorted(paths.meta_concepts.glob("*.yaml")):
        try:
            data = load_yaml(yf)
        except Exception as e:
            print(f"[WARN] 跳过 {yf.name}: {e}", file=sys.stderr)
            continue
        concept_name = data.get("concept", yf.stem)
        sources = list(data.get("sources") or [])
        notes_ref = data.get("notes_ref")

        missing = [s for s in sources if not (paths.root / s).exists()]
        if missing:
            has_missing[concept_name] = missing
        if sources and len(missing) == len(sources):
            orphaned.append(concept_name)
        if notes_ref and not (paths.root / notes_ref).exists():
            stale_notes.append((concept_name, notes_ref))

    print(f"\n── GC 扫描结果 ──")
    print(f"  孤立概念（所有 sources 已消失，候选删除）: {len(orphaned)}")
    for c in orphaned:
        print(f"    - {c}")
    print(f"  有缺失 sources 的概念: {len(has_missing)}")
    for c, missing in has_missing.items():
        for s in missing:
            print(f"    - [{c}] 缺失: {s}")
    print(f"  notes_ref 指向已消失文件: {len(stale_notes)}")
    for c, ref in stale_notes:
        print(f"    - [{c}] {ref}")

    if not args.prune:
        print("\n[DRY-RUN] 传入 --prune 执行清理（孤立概念将被删除，缺失 sources 将被移除）。")
        return

    today = today_iso()
    deleted: list[str] = []

    for yf in sorted(paths.meta_concepts.glob("*.yaml")):
        try:
            data = load_yaml(yf)
        except Exception:
            continue
        concept_name = data.get("concept", yf.stem)
        sources = list(data.get("sources") or [])
        existing = [s for s in sources if (paths.root / s).exists()]
        notes_ref = data.get("notes_ref")
        changed = False

        if notes_ref and not (paths.root / notes_ref).exists():
            data["notes_ref"] = None
            changed = True

        if sources and not existing:
            yf.unlink()
            deleted.append(concept_name)
            print(f"[DELETED] {concept_name}")
            continue

        if len(existing) < len(sources):
            data["sources"] = existing
            changed = True

        if changed:
            data["last_updated"] = today
            save_yaml(yf, with_schema_version(data))
            print(f"[PRUNED]  {concept_name}")

    if deleted:
        um = load_or_default(paths.understanding_map, default={"concepts": {}})
        concepts = um.get("concepts") or {}
        for name in deleted:
            concepts.pop(name, None)
        um["concepts"] = concepts
        um["last_updated"] = today
        save_yaml(paths.understanding_map, with_schema_version(um))
        print(f"[OK] understanding_map.yaml 已同步（移除 {len(deleted)} 个概念）")

    print(f"\n[OK] GC 完成：删除 {len(deleted)} 个孤立概念。")


# ─── parser ────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="km",
        description="knowledge-maturity 统一 CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = p.add_subparsers(dest="cmd", required=True, metavar="<subcommand>")

    # init
    sp = sub.add_parser("init", help="初始化 DATA_ROOT 目录结构")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_init)

    # analyze
    sp = sub.add_parser("analyze", help="完整分析流水线")
    sp.add_argument("input_dir", help="待分析的输入目录")
    sp.add_argument("--force", action="store_true", help="强制覆盖已清洗文件")
    sp.add_argument("--skip-gaps", action="store_true", help="跳过 gap 检测步骤")
    sp.add_argument("--subject", default=None, help="学科（如 语文/数学），用于按单元拆概念与定笔记路径")
    sp.add_argument("--grade", default=None, help="年级（如 2 / 二年级），用于定笔记路径 G<grade>S<sem>")
    sp.add_argument("--semester", default=None, help="学期（如 1 / 上册），用于定笔记路径 G<grade>S<sem>")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_analyze)

    # clean
    sp = sub.add_parser("clean", help="只跑清洗步骤")
    sp.add_argument("input_dir")
    sp.add_argument("--force", action="store_true")
    sp.add_argument("--dry-run", action="store_true")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_clean)

    # note
    sp = sub.add_parser("note", help="创建 LLM-draft note 骨架")
    sp.add_argument("concept")
    sp.add_argument("--force", action="store_true")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_note)

    # promote
    sp = sub.add_parser("promote", help="人工升阶 maturity")
    sp.add_argument("concept")
    sp.add_argument("level", choices=["L0", "L1", "L2", "L3", "L4"])
    sp.add_argument("--yes", "-y", action="store_true",
                    help="跨级升阶时跳过交互确认（非交互环境必须传此参数）")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_promote)

    # pending
    sp = sub.add_parser("pending", help="列出待 review 的 notes")
    sp.add_argument("--all", action="store_true", help="同时列出已 reviewed 的")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_pending)

    # gaps
    sp = sub.add_parser("gaps", help="扫描并更新 knowledge_gaps.yaml")
    sp.add_argument("--stale-days", type=int, default=30)
    sp.add_argument("--dry-run", action="store_true")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_gaps)

    # assess
    sp = sub.add_parser("assess", help="给每个概念建议 maturity（只读）")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_assess)

    # suggest
    sp = sub.add_parser("suggest", help="推荐下一个深入概念")
    sp.add_argument("--top", type=int, default=10)
    _add_data_root(sp)
    sp.set_defaults(func=cmd_suggest)

    # map
    sp = sub.add_parser("map", help="重建 understanding_map.yaml")
    sp.add_argument("--export", action="store_true", help="同时导出 markdown 到 reports/")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_map)

    # report
    sp = sub.add_parser("report", help="生成 markdown 状态报告")
    sp.add_argument("--stdout", action="store_true", help="只打印到 stdout，不写文件")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_report)

    # snapshot
    sp = sub.add_parser("snapshot", help="本地 git 快照（可选）")
    sp.add_argument("-m", "--message", default=None)
    _add_data_root(sp)
    sp.set_defaults(func=cmd_snapshot)

    # set
    sp = sub.add_parser("set", help="设置 understanding_map 中的字段（如 domain）")
    sp.add_argument("key", choices=["domain"], help="字段名（当前仅支持 domain）")
    sp.add_argument("value", help="字段值")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_set)

    # delete
    sp = sub.add_parser("delete", help="删除一个概念及其相关元数据")
    sp.add_argument("concept", help="要删除的概念名称")
    sp.add_argument("--yes", "-y", action="store_true", help="跳过确认提示")
    sp.add_argument("--delete-note", action="store_true", help="同时删除对应的 note 文件")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_delete)

    # gc
    sp = sub.add_parser("gc", help="扫描并清理孤立概念和失效文件引用")
    sp.add_argument("--prune", action="store_true",
                    help="实际执行清理（默认只报告，不修改文件）")
    _add_data_root(sp)
    sp.set_defaults(func=cmd_gc)

    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
