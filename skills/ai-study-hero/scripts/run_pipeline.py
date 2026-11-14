# -*- coding: utf-8 -*-
"""
run_pipeline.py — ai-study-hero 顶层编排器（Phase 0 → 2 → 3 一键串联 + 自动 bootstrap）

═════════════════════════════════════════════════════════════════════════
解决的痛点
─────────
skill 执行时 raw/{subject}/ 为空却没人下载原始教材：各阶段脚本各自独立，
没有「发现空了就先去下载」的跨阶段编排，agent 一旦跳过 Phase 0 就会在
Phase 2 前置关卡处 exit(2)，整条「建库」流程断掉。

本脚本把
    fetch（Phase 0）→ analyze（Phase 2）→ gen_knowledge_html（Phase 3）
结构性串成一条命令，并自动 bootstrap 缺失的 raw：

  · raw/{subject} 已有可分析素材        → 跳过下载（幂等）
  · 为空，且版本已明确：
      --content-id <id>                  → 按 contentId 精确下载（最安全）
      --grade/--semester/--publisher     → 平台检索 + 唯一解析后下载
    → 下载落 raw/{subject}/，随后自动 analyze + gen
  · 为空，仅模糊 --query 且未 --auto-fetch → 不 blind 抓第一本，loud error 提示补参数
        （守 Guardrail 1「先确认再建」：版本歧义不能自动静默下错教材）
  · 下载失败（沙箱/离线/网络异常）         → 回落到 loud error

随后自动跑 analyze 与 gen_knowledge_html，无需 agent 记忆顺序、也无法跳过。

依赖：本脚本仅用标准库；下游 analyze / gen_knowledge_html 需要 pyyaml
（与 km.py / plan_daily.py 同依赖），请用已装 pyyaml 的 Python 运行本脚本。

用法：
  # 版本已确认 → 自动下载 + 建库（推荐日常用法）
  python run_pipeline.py --subject 数学 --grade 4 --semester 1 --publisher 人教版
  python run_pipeline.py --subject 数学 --content-id <id>

  # 仅想先拉教材、稍后手动建库
  python run_pipeline.py --subject 数学 --grade 4 --semester 1 --publisher 人教版 --skip-gen

  # 模糊检索 + 显式同意取第一本
  python run_pipeline.py --subject 数学 --query "数学 四年级" --auto-fetch
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# ── Windows 终端编码兼容：避免 GBK 终端下打印 ✅/═/▶ 等字符抛 UnicodeEncodeError ──
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

_HERE = Path(__file__).resolve().parent  # skill/scripts
_ANALYZE = _HERE / "wiki" / "orchestrator" / "analyze_directory.py"
_GEN = _HERE / "gen_knowledge_html.py"

# ── 原文素材判定（与 analyze_directory._has_source_material 对齐，但自包含，
#    避免为这个轻量检查导入整个 wiki 依赖树）──────────────────────────
_SOURCE_EXTS = {".pdf", ".md", ".txt", ".docx", ".doc", ".html", ".htm"}
_SOURCE_SKIP_NAMES = {"manifest.json", "SOURCE_NOTICE.txt", ".gitignore"}
_SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv"}

_CN_DIGIT = {"1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六",
             "7": "七", "8": "八", "9": "九"}


def _norm_grade(g: str | None) -> str | None:
    if not g:
        return None
    g = g.strip()
    if g.isdigit() and g in _CN_DIGIT:
        return _CN_DIGIT[g] + "年级"
    if g.isdigit():
        return g + "年级"
    return g  # 已是「四年级」等中文写法


def _norm_semester(s: str | None) -> str | None:
    if not s:
        return None
    s = s.strip()
    return {"1": "上册", "2": "下册"}.get(s, s)


def _raw_has_material(d: Path) -> bool:
    """判断 raw/{subject} 是否含有可分析的原文素材（过滤 manifest/notice/隐藏文件）。"""
    if not d.exists():
        return False
    for p in d.rglob("*"):
        if not p.is_file():
            continue
        if p.name in _SOURCE_SKIP_NAMES:
            continue
        if any(part.startswith(".") or part in _SKIP_DIRS for part in p.parts):
            continue
        if p.suffix.lower() in _SOURCE_EXTS:
            return True
    return False


def _pick(books, subject, grade_cn, semester_cn, publisher, auto_fetch, query):
    """在平台课本列表中解析唯一目标。返回 (content_id, error_msg)。"""
    matched = books_module.search_books(query, books)  # type: ignore[name-defined]
    if not matched:
        return None, f"平台上未匹配到含关键词「{query}」的课本，请检查拼写或更换关键词。"

    def score(b):
        t = f"{b['title']} {b['path']}"
        s = 0
        if grade_cn and grade_cn in t:
            s += 1
        if publisher and publisher in t:
            s += 1
        if semester_cn and semester_cn in t:
            s += 1
        return s

    ranked = sorted(matched, key=score, reverse=True)
    top, top_score = ranked[0], score(ranked[0])
    seconds = [b for b in ranked[1:] if score(b) == top_score]
    if top_score > 0 and not seconds:
        return top["id"], None
    if auto_fetch:
        return top["id"], None
    lines = "\n".join(f"  [{i}] {b['title']}  ({b['path']})" for i, b in enumerate(ranked[:10]))
    return None, (
        f"匹配到多本或版本歧义未消（最高命中 {top_score} 项）：\n{lines}\n"
        f"请二选一以明确版本：\n"
        f"  · 指定 --content-id <id> 精确下载（推荐），或\n"
        f"  · 加 --auto-fetch 直接取第一本：{top['title']}"
    )


def _bootstrap(subject, raw_root, *, content_id, grade, semester, publisher, query,
               auto_fetch, no_bookmarks):
    """下载原始教材到 raw/{subject}。成功返回 True；失败打印 loud error 并返回 False。"""
    sys.path.insert(0, str(_HERE))
    global books_module
    import fetch_textbook as books_module  # noqa: E402

    grade_cn = _norm_grade(grade)
    semester_cn = _norm_semester(semester)

    try:
        if content_id:
            print(f"[bootstrap] 按 content-id 下载：{content_id}")
            books_module.download_book(
                content_id, subject, raw_root,
                with_bookmarks=not no_bookmarks, force=False,
            )
            return True

        # 以下分支需要联网检索平台目录
        print("[bootstrap] 检索平台课本目录（首次可能较慢）...")
        books = books_module.fetch_book_list()

        cid = None
        if grade_cn or publisher:
            q = " ".join(filter(None, [subject, grade_cn or "", semester_cn or "", publisher or ""]))
            cid, err = _pick(books, subject, grade_cn, semester_cn, publisher, auto_fetch, q)
            if err:
                print(f"[ERROR] {err}", file=sys.stderr)
                return False
        elif query:
            matched = books_module.search_books(query, books)
            if not matched:
                print(f"[ERROR] 平台上未匹配到含「{query}」的课本。", file=sys.stderr)
                return False
            if not auto_fetch:
                lines = "\n".join(f"  [{i}] {b['title']}  ({b['path']})" for i, b in enumerate(matched[:10]))
                print(
                    "[ERROR] 模糊检索命中多本，为避免下错教材，未自动下载。\n"
                    f"命中：\n{lines}\n"
                    f"请指定 --content-id <id>，或加 --auto-fetch 取第一本：{matched[0]['title']}",
                    file=sys.stderr,
                )
                return False
            cid = matched[0]["id"]
            print(f"[warn] --auto-fetch 已开启，将取第一本：{matched[0]['title']}")
        else:
            # 不应到达（main 已校验 need_version），保险兜底
            print("[ERROR] 无法确定下载目标教材。", file=sys.stderr)
            return False

        if not cid:
            print("[ERROR] 无法解析目标教材，未下载。", file=sys.stderr)
            return False

        books_module.download_book(
            cid, subject, raw_root,
            with_bookmarks=not no_bookmarks, force=False,
        )
        return True

    except Exception as e:  # 网络/解析异常 → 回落 loud error
        print(f"[ERROR] 自动下载原始教材失败（{type(e).__name__}: {e}）。", file=sys.stderr)
        print("        请检查网络，或手动运行 fetch_textbook.py 后再跑本流程。", file=sys.stderr)
        return False


def _run_analyze(data_root: Path, subject: str, grade: str | None = None,
                semester: str | None = None) -> int:
    cmd = [sys.executable, str(_ANALYZE),
           str(data_root / "raw" / subject),
           "--data-root", str(data_root)]
    if subject:
        cmd += ["--subject", subject]
    if grade:
        cmd += ["--grade", str(grade)]
    if semester:
        cmd += ["--semester", str(semester)]
    print(f"\n▶ 运行 Phase 2：analyze raw/{subject}")
    rc = __import__("subprocess").run(cmd).returncode
    if rc != 0:
        print(f"[ERROR] analyze 返回非零退出码 {rc}（详见上方输出）。", file=sys.stderr)
    return rc


def _run_gen(data_root: Path, subject: str, output: Path | None) -> int:
    cmd = [sys.executable, str(_GEN),
           "--data-root", str(data_root), "--subject", subject]
    if output:
        cmd += ["--output", str(output)]
    print(f"\n▶ 运行 Phase 3：gen_knowledge_html {subject}")
    rc = __import__("subprocess").run(cmd).returncode
    if rc != 0:
        print(f"[ERROR] gen_knowledge_html 返回非零退出码 {rc}（详见上方输出）。", file=sys.stderr)
        print("        提示：gen 需要已由 `解读` 生成的笔记（notes_ref）。"
              "若尚未建笔记，可先 --skip-gen，用 `解读 <概念>` 生成笔记后再单独跑 gen。",
              file=sys.stderr)
    return rc


def parse_args():
    p = argparse.ArgumentParser(
        description="ai-study-hero 顶层编排器：自动下载原始教材 → 建知识库 → 生成 HTML",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--subject", required=True, help="学科，如 数学 / 语文")
    p.add_argument("--data-root", default=None,
                   help="wiki 引擎数据根（默认当前目录；raw/ 与 meta/notes 都在此下）")
    p.add_argument("--content-id", default=None, help="平台课本 contentId，最精确，优先于下方模糊参数")
    p.add_argument("--grade", default=None, help="年级，如 4 或 四年级")
    p.add_argument("--semester", default=None, help="学期，如 1/2 或 上册/下册")
    p.add_argument("--publisher", default=None, help="版本，如 人教版 / 北师大版")
    p.add_argument("--query", default=None, help="模糊检索词，需配合 --auto-fetch")
    p.add_argument("--auto-fetch", action="store_true",
                   help="模糊 --query 时，显式同意取检索第一本（绕开版本歧义保护）")
    p.add_argument("--no-bookmarks", action="store_true", help="下载时不获取章节页码映射")
    p.add_argument("--skip-gen", action="store_true", help="只做 fetch + analyze，跳过 HTML 生成")
    p.add_argument("--output", default=None, help="HTML 输出路径（默认 <data-root>/knowledge_base_<subject>.html）")
    return p.parse_args()


def main() -> int:
    # 下游 analyze / gen 需要 pyyaml，提前校验，避免跑到一半才崩
    try:
        import yaml  # noqa: F401
    except ImportError:
        print("[ERROR] 缺少 pyyaml：analyze / gen_knowledge_html 需要它。\n"
              "        请先安装：pip install pyyaml（受管环境用已装好 pyyaml 的 venv 运行本脚本）。",
              file=sys.stderr)
        return 1

    args = parse_args()
    data_root = Path(args.data_root).expanduser().resolve() if args.data_root else Path.cwd()
    raw_root = data_root / "raw"
    subject_dir = raw_root / args.subject

    print(f"═{'═' * 60}\n  ai-study-hero 建库编排器\n  subject={args.subject}  data-root={data_root}\n{'═' * 61}")

    # ── Phase 0 bootstrap ──────────────────────────────────────────────
    if _raw_has_material(subject_dir):
        print(f"[skip] raw/{args.subject} 已有素材，跳过下载。")
    else:
        need_version = bool(args.content_id or args.grade or args.publisher
                             or (args.query and args.auto_fetch))
        if not need_version:
            print(
                f"[ERROR] raw/{args.subject}/ 为空，无法开始建库。\n"
                f"        请提供教材版本以自动下载（满足任一即可）：\n"
                f"          · --content-id <id>                      （最精确）\n"
                f"          · --grade 4 --semester 1 --publisher 人教版\n"
                f"          · --query \"数学 四年级\" --auto-fetch      （模糊，取第一本）\n"
                f"        或先手动：python scripts/fetch_textbook.py fetch-query \"学科 年级 版本\" --subject {args.subject}",
                file=sys.stderr,
            )
            return 2
        ok = _bootstrap(
            args.subject, raw_root,
            content_id=args.content_id, grade=args.grade, semester=args.semester,
            publisher=args.publisher, query=args.query, auto_fetch=args.auto_fetch,
            no_bookmarks=args.no_bookmarks,
        )
        if not ok:
            return 2
        if not _raw_has_material(subject_dir):
            print(f"[ERROR] 下载后 raw/{args.subject}/ 仍无可分析素材，流程中止。", file=sys.stderr)
            return 2

    # ── Phase 2 analyze ────────────────────────────────────────────────
    rc = _run_analyze(data_root, args.subject, args.grade, args.semester)
    if rc != 0:
        return rc

    # ── Phase 3 gen ────────────────────────────────────────────────────
    if args.skip_gen:
        print("\n[skip] 已 --skip-gen，跳过 HTML 生成。可用 `解读` 建笔记后单独跑 gen_knowledge_html。")
        return 0
    out = Path(args.output).expanduser().resolve() if args.output else data_root / f"knowledge_base_{args.subject}.html"
    rc = _run_gen(data_root, args.subject, out)
    if rc == 0:
        print(f"\n✅ 建库完成：{out}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
