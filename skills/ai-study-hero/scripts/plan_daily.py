#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
plan_daily.py - 每日任务卡规划器（把"知识库喂任务卡"固化成脚本）

设计原则：任务卡的知识性内容必须来自 Phase 2 的知识库（understanding_map /
concept YAML / notes），而非由 agent 凭记忆编写。本脚本读知识库状态，自动算出
当天任务卡的 JSON config，交给 gen_task_card.py 渲染。agent 只负责风格化润色
（欢迎语、怪物命名、SVG 造型），不得重写知识性内容。

依赖：与 km.py 相同，需 pyyaml（读 understanding_map.yaml 与 concept YAML）。

用法：
    python plan_daily.py --data-root ./mydata --date 2026-08-02 \
        --day-number 1 --week-number 1 --world-name "世界1·数字大陆" \
        --learning-log ./mydata/meta/learning_log.json \
        --output task_card_config.json

    # 直接连渲染：plan_daily.py ... | 交给 gen_task_card.py
    python plan_daily.py --data-root ./mydata --date 2026-08-02 --output cfg.json
    python gen_task_card.py --config cfg.json --output task_card.html

输出：gen_task_card.py 兼容的 JSON config（含今日新概念 skills、复习项 reviews）。

前置：understanding_map.yaml 必须存在（Phase 2 产物）。若缺失，脚本报错退出，
      不生产"脱钩"的任务卡。
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    print(
        "[ERROR] 缺少 pyyaml。plan_daily.py 需读取 understanding_map.yaml，"
        "请先安装：pip install pyyaml（与 km.py 同依赖）",
        file=sys.stderr,
    )
    sys.exit(1)

# 复用间隔重复算法（同目录）
from spaced_repetition import calculate_reviews

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
INTENSITY = {
    "D-1": "light",
    "D-3": "medium",
    "D-7": "heavy",
    "D-14": "heavy",
}
MATURITY_RANK = {"L0": 0, "L1": 1, "L2": 2, "L3": 3, "L4": 4}


def load_yaml(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def select_next_concept(meta_root: Path, subject: str | None):
    """从 understanding_map 选下一个要学的概念。

    规则：成熟度最低（L0/L1 优先）的概念；同一成熟度内按 understanding_map
    中的插入顺序（≈章节顺序）。返回 (concept_name, um_entry)。
    若指定 subject，则仅在该学科的 concept YAML 中筛选。
    """
    um_path = meta_root / "understanding_map.yaml"
    if not um_path.exists():
        print(f"[ERROR] 找不到 understanding_map.yaml：{um_path}", file=sys.stderr)
        print("        这是 Phase 2 的产物。请先完成知识库构建（km.py analyze/map）。", file=sys.stderr)
        sys.exit(1)

    um = load_yaml(um_path)
    concepts = um.get("concepts", {})
    if not concepts:
        print("[ERROR] understanding_map.yaml 中没有任何概念。", file=sys.stderr)
        sys.exit(1)

    candidates = []
    for name, entry in concepts.items():
        if subject:
            cy_path = meta_root / "concepts" / f"{name}.yaml"
            if cy_path.exists():
                cy = load_yaml(cy_path)
                if (cy.get("domain") or cy.get("subject")) != subject:
                    continue
        maturity = entry.get("maturity", "L0")
        candidates.append((MATURITY_RANK.get(maturity, 0), name, entry))

    # 按成熟度升序；同成熟度保持原顺序
    candidates.sort(key=lambda x: x[0])
    if not candidates:
        print(f"[ERROR] 指定学科 {subject} 下没有可学概念。", file=sys.stderr)
        sys.exit(1)

    _, name, entry = candidates[0]
    return name, entry


def extract_practice(note_path: Path, limit: int = 4):
    """从笔记的「练习」小节抽取例题，作为任务卡战斗怪物任务。

    简单稳健：定位含「练习 / Practice」的二级标题，取其下直到下一个二级标题
    之间的条目（数字/项目符号开头的行）。抽不到则返回空列表（由调用方兜底）。
    """
    if not note_path.exists():
        return []
    text = note_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    items = []
    in_section = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("##"):
            if any(k in stripped for k in ("练习", "Practice", "例题", "习题")):
                in_section = True
                continue
            else:
                in_section = False
                continue
        if in_section:
            s = stripped.lstrip("-*0123456789.、() ")
            if not s:
                continue
            if s.startswith("#"):
                continue
            items.append(s)
            if len(items) >= limit:
                break
    return items


def build_reviews(learning_log_entries, target_date, gaps):
    """合并间隔重复（D-1/D-3/D-7）与未闭合知识缺口，产出 review 列表。"""
    sr = calculate_reviews(learning_log_entries, target_date)
    reviews = []
    for interval in ("D-1", "D-3", "D-7"):
        for item in sr.get(interval, []):
            reviews.append({
                "timing": interval,
                "content": f"{item.get('challenge_id','?')} {item.get('title','')}（{item.get('mastery','B')}级）",
                "intensity": INTENSITY[interval],
            })
    for gap in gaps:
        # 未闭合的缺口 → 作为中等强度复习项补强
        reviews.append({
            "timing": "D-3",
            "content": f"补强弱点：{gap.get('concept','?')} — {gap.get('description','')}",
            "intensity": "medium",
        })
    if not reviews:
        reviews.append({"timing": "D-1", "content": "（无）", "intensity": "none"})
    return reviews


def load_gaps(meta_root: Path):
    """读取未闭合的知识缺口（type != closed）。"""
    gp = meta_root / "knowledge_gaps.yaml"
    if not gp.exists():
        return []
    data = load_yaml(gp)
    out = []
    for g in data.get("gaps", []):
        if g.get("status") == "closed":
            continue
        out.append(g)
    return out


def build_config(args, meta_root: Path):
    concept_name, um_entry = select_next_concept(meta_root, args.subject)
    cy_path = meta_root / "concepts" / f"{concept_name}.yaml"
    cy = load_yaml(cy_path) if cy_path.exists() else {}

    chapter_title = cy.get("chapter_title") or concept_name
    key_points = cy.get("key_points", []) or []
    skills = [
        {"num": i + 1, "title": kp, "desc": kp}
        for i, kp in enumerate(key_points)
    ] or [{"num": 1, "title": chapter_title, "desc": ""}]

    # 战斗怪物：优先用笔记中的练习例题，否则占位（agent 润色时补题）
    notes_ref = cy.get("notes_ref", "")
    practice = []
    if notes_ref:
        practice = extract_practice(meta_root.parent / notes_ref)
    if practice:
        monsters = [
            {"name": f"练习怪{i+1}", "svg_type": "slime", "task": t, "answer_lines": 1}
            for i, t in enumerate(practice)
        ]
    else:
        monsters = [{
            "name": "概念兽", "svg_type": "goblin",
            "task": f"围绕「{chapter_title}」出 2-3 道练习题（参照知识库 notes）",
            "answer_lines": 2,
        }]

    # 复习项：间隔重复 + 知识缺口
    log_entries = []
    if args.learning_log and Path(args.learning_log).exists():
        log_entries = json.loads(Path(args.learning_log).read_text(encoding="utf-8")).get("entries", [])
    elif (meta_root / "learning_log.json").exists():
        log_entries = json.loads((meta_root / "learning_log.json").read_text(encoding="utf-8")).get("entries", [])
    gaps = load_gaps(meta_root)
    reviews = build_reviews(log_entries, args.date, gaps)

    d = datetime.strptime(args.date, "%Y-%m-%d").date()
    weekday = WEEKDAYS[d.weekday()]
    date_cn = f"{d.year}年{d.month}月{d.day}日"

    hero = {
        "level": args.hero_level,
        "level_title": args.hero_title,
        "exp": args.hero_exp,
        "next_level_exp": args.next_level_exp,
        "next_level_title": args.next_level_title,
        "current_challenge": concept_name,
        "knowledge_topic": chapter_title,
        "combo": args.combo,
    }

    config = {
        "date": date_cn,
        "weekday": weekday,
        "day_number": args.day_number,
        "week_number": args.week_number,
        "world_name": args.world_name,
        "hero": hero,
        "welcome_message": f"勇者，今天攻克「{chapter_title}」！先打开知识库复习昨日内容。",
        "levels": [
            {
                "type": "prep", "title": "冒险准备", "duration": "5分钟", "icon": "backpack",
                "tasks": ["看一眼墙上的闯关地图，找到今天的概念", "在地图旁写上今天日期",
                          "准备装备：练习本、铅笔、错题本"],
                "reward_text": "准备就绪 +0 EXP（这是义务！）",
            },
            {
                "type": "learn", "title": "知识获取", "duration": "25分钟", "icon": "book",
                "tasks": ["打开知识库HTML", f"点击今天概念：{chapter_title}", "仔细阅读卡片内容"],
                "skills": skills,
            },
            {
                "type": "battle", "title": "实战战斗", "duration": "20分钟", "icon": "sword",
                "monsters": monsters,
            },
            {
                "type": "review", "title": "知识巩固", "duration": "5分钟", "icon": "shield",
                "reviews": reviews,
            },
            {
                "type": "loot", "title": "战利品", "duration": "5分钟", "icon": "treasure",
                "exp_table": [
                    {"item": "完成挑战", "exp": 10},
                    {"item": "自测A级", "exp": 5},
                    {"item": f"{len(monsters)}题全对", "exp": 5},
                ],
                "total_exp": 20,
                "badges": [{"name": "初次上阵", "icon": "⭐", "condition": f"掌握「{chapter_title}」"}],
            },
        ],
        "parent_zone": {"self_rating": True, "error_count": True, "questions": True, "signature": True},
    }

    print(f"[OK] 今日概念：{concept_name}（{chapter_title}）maturity={um_entry.get('maturity','L0')}", file=sys.stderr)
    print(f"[OK] skills={len(skills)}  monsters={len(monsters)}  reviews={len(reviews)}  gaps={len(gaps)}", file=sys.stderr)
    return config


def main():
    p = argparse.ArgumentParser(description="每日任务卡规划器（知识库→任务卡 固化耦合）")
    p.add_argument("--data-root", default=".", help="DATA_ROOT（含 meta/ 的目录）")
    p.add_argument("--date", required=True, help="目标日期 YYYY-MM-DD")
    p.add_argument("--subject", help="仅在该学科下选概念（concept YAML 的 domain 字段）")
    p.add_argument("--day-number", type=int, default=1)
    p.add_argument("--week-number", type=int, default=1)
    p.add_argument("--world-name", default="世界1")
    p.add_argument("--learning-log", help="学习日志 JSON（默认 {data-root}/meta/learning_log.json）")
    p.add_argument("--hero-level", type=int, default=1)
    p.add_argument("--hero-title", default="新手")
    p.add_argument("--hero-exp", type=int, default=0)
    p.add_argument("--next-level-exp", type=int, default=100)
    p.add_argument("--next-level-title", default="下一级")
    p.add_argument("--combo", type=int, default=0)
    p.add_argument("--output", help="输出 JSON config 路径（默认 stdout）")
    args = p.parse_args()

    meta_root = Path(args.data_root).resolve() / "meta"
    config = build_config(args, meta_root)

    text = json.dumps(config, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"[OK] 已写出 config：{args.output}", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
