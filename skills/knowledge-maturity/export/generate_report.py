#!/usr/bin/env python3
"""
generate_report.py - 生成 Markdown 总览报告

输出到 <DATA_ROOT>/reports/status_<YYYYMMDD>.md，包含：

  - 概念数量与 maturity 分布
  - 未 review notes 列表
  - 开放 knowledge gaps 列表（按严重度分组）
  - 推荐下一步学习的概念（前 5）

设计原则：
  - **只读** meta/concepts/, knowledge_gaps.yaml, notes/
  - 不调用 LLM、不引入新事实
  - 报告是"快照"，可以随时重新生成
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SCRIPTS_ROOT = _HERE.parent
sys.path.insert(0, str(_SCRIPTS_ROOT))

from utils.paths import require_data_root, Paths  # noqa: E402
from utils.yaml_io import load_yaml, load_or_default, load_frontmatter  # noqa: E402
from cognition.suggest_next_concepts import collect as collect_suggestions  # noqa: E402


def maturity_distribution(paths: Paths) -> dict[str, int]:
    dist = {l: 0 for l in ["L0", "L1", "L2", "L3", "L4"]}
    if not paths.meta_concepts.exists():
        return dist
    for yf in paths.meta_concepts.glob("*.yaml"):
        try:
            data = load_yaml(yf)
        except Exception:
            continue
        m = data.get("maturity", "L0")
        if m in dist:
            dist[m] += 1
    return dist


def pending_notes(paths: Paths) -> list[str]:
    if not paths.notes.exists():
        return []
    pending = []
    for nf in sorted(paths.notes.glob("*.md")):
        try:
            fm, _ = load_frontmatter(nf)
        except Exception:
            continue
        if not bool(fm.get("reviewed", False)):
            pending.append(nf.name)
    return pending


def open_gaps(paths: Paths) -> dict[str, list[dict]]:
    data = load_or_default(paths.knowledge_gaps, default={"gaps": []})
    by_sev: dict[str, list[dict]] = {"high": [], "medium": [], "low": []}
    for g in data.get("gaps") or []:
        if g.get("status") == "closed":
            continue
        by_sev.setdefault(g.get("severity", "low"), []).append(g)
    return by_sev


def render_report(paths: Paths) -> str:
    today = date.today().isoformat()
    dist = maturity_distribution(paths)
    pending = pending_notes(paths)
    gaps = open_gaps(paths)
    suggestions = collect_suggestions(paths)[:5]

    lines: list[str] = []
    lines.append(f"# knowledge-maturity 状态报告\n")
    lines.append(f"_生成时间: {today}_  \n")
    lines.append(f"_DATA_ROOT: `{paths.root}`_\n")

    lines.append("\n## 1. 概念成熟度分布\n")
    total = sum(dist.values())
    lines.append("| Level | 数量 | 占比 |")
    lines.append("|-------|------|------|")
    for lvl in ["L0", "L1", "L2", "L3", "L4"]:
        pct = (dist[lvl] / total * 100) if total else 0
        lines.append(f"| {lvl}    | {dist[lvl]} | {pct:.1f}% |")
    lines.append(f"\n**合计**: {total} 个概念\n")

    lines.append("\n## 2. 待 review 的 notes\n")
    if pending:
        for n in pending:
            lines.append(f"- `notes/{n}`")
    else:
        lines.append("_无_")
    lines.append("")

    lines.append("\n## 3. 开放的知识缺口\n")
    total_gaps = sum(len(v) for v in gaps.values())
    if total_gaps == 0:
        lines.append("_无_")
    else:
        for sev in ("high", "medium", "low"):
            items = gaps.get(sev, [])
            if not items:
                continue
            lines.append(f"\n### {sev.upper()} ({len(items)})\n")
            for g in items:
                lines.append(f"- **{g.get('concept', '?')}** — {g.get('description', '')}")
    lines.append("")

    lines.append("\n## 4. 推荐下一步学习的概念\n")
    if not suggestions:
        lines.append("_无推荐_")
    else:
        lines.append("| # | concept | maturity | sources | gaps | score |")
        lines.append("|---|---------|----------|---------|------|-------|")
        for i, r in enumerate(suggestions, 1):
            lines.append(
                f"| {i} | {r['concept']} | {r['maturity']} | {r['sources']} | {r['gaps']} | {r['score']} |"
            )
    lines.append("")

    lines.append("\n---\n_本报告由 generate_report.py 生成；只读快照，不修改任何 meta/。_\n")
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="生成 Markdown 状态报告",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--data-root", default=None, metavar="PATH")
    parser.add_argument("--stdout", action="store_true", help="只打印到 stdout，不写文件")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    root = require_data_root(args.data_root)
    paths = Paths(root)

    text = render_report(paths)

    if args.stdout:
        sys.stdout.write(text)
        return

    paths.reports.mkdir(parents=True, exist_ok=True)
    out_path = paths.reports / f"status_{date.today().strftime('%Y%m%d')}.md"
    out_path.write_text(text, encoding="utf-8")
    print(f"[OK] 报告已写入: {out_path}")


if __name__ == "__main__":
    main()
