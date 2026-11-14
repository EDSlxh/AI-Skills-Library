#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate gamified adventure map as Markdown.

Usage:
    python gen_adventure_map.py --config config.json --output adventure_map.md

Config JSON format:
{
    "subject": "数学",
    "publisher": "北师大版（BSD）",
    "publisher_tag": "2025秋最新版",
    "hero_title": "传奇数学家",
    "worlds": [
        {
            "name": "数字大陆",
            "grade": "四年级",
            "description": "在这片大陆上，你将掌握数字的力量、图形的奥秘和运算的法则。",
            "stages": [
                {
                    "name": "数的觉醒",
                    "semester": "四上",
                    "units": "第1-3单元",
                    "challenges": [
                        {"id": "1-1A", "name": "亿万星辰", "topic": "认识更大的数", "condition": "会读写亿以内的数，四舍五入", "exp": 10},
                        {"id": "1-1B", "name": "线之峡谷", "topic": "线与角", "condition": "分清线段/射线/直线，会量角画角", "exp": 10}
                    ],
                    "clear_title": "数字守护者",
                    "clear_exp": 20
                }
            ]
        }
    ]
}
"""

import argparse
import json


def generate_md(config):
    subject = config.get("subject", "数学")
    publisher = config.get("publisher", "")
    publisher_tag = config.get("publisher_tag", "")
    hero_title = config.get("hero_title", f"传奇{subject}家")
    worlds = config.get("worlds", [])

    total_challenges = 0
    total_exp = 0
    total_bosses = 0
    all_titles = []

    for world in worlds:
        for stage in world.get("stages", []):
            for ch in stage.get("challenges", []):
                total_challenges += 1
                total_exp += ch.get("exp", 10)
                if "Boss" in ch.get("id", "") or "Boss" in ch.get("name", ""):
                    total_bosses += 1
            if stage.get("clear_title"):
                all_titles.append((stage["clear_title"], f"Stage通关"))

    lines = []
    lines.append(f"# {subject}大冒险 \u00B7 闯关地图（{publisher}版）")
    lines.append("")
    lines.append(f"> 勇者，欢迎来到{subject}大陆！")
    lines.append(f"> {len(worlds)}个世界 \u00B7 {sum(len(w.get('stages', [])) for w in worlds)}个Stage \u00B7 {total_challenges}个挑战 \u00B7 {total_bosses}个Boss")
    lines.append(f"> 打通全部关卡，你将成为\"{hero_title}\"！")
    lines.append(f"> 教材版本：{publisher} \u00B7 {publisher_tag}")
    lines.append("")
    lines.append("---")
    lines.append("")

    for wi, world in enumerate(worlds):
        wname = world["name"]
        grade = world["grade"]
        wdesc = world.get("description", "")
        stages = world.get("stages", [])

        lines.append(f"## 世界{wi+1}：{wname}（{grade}）")
        lines.append("")
        if wdesc:
            lines.append(f"> {wdesc}")
            lines.append("")

        for si, stage in enumerate(stages):
            sname = stage["name"]
            semester = stage.get("semester", "")
            units = stage.get("units", "")
            challenges = stage.get("challenges", [])
            clear_title = stage.get("clear_title", "")
            clear_exp = stage.get("clear_exp", 20)

            lines.append(f"### Stage {si+1}：{sname} ({semester} \u00B7 {units})")
            lines.append("")

            # Check if any challenge has 'texts' field
            has_texts = any("texts" in ch for ch in challenges)

            if has_texts:
                lines.append("| 挑战 | 关卡名 | 知识点 | 课文 | 通关条件 | EXP |")
                lines.append("|------|--------|--------|------|----------|-----|")
                for ch in challenges:
                    boss_marker = ""
                    if "Boss" in ch.get("name", ""):
                        boss_marker = "\U0001F525 "
                    texts_val = ch.get("texts", "")
                    lines.append(
                        f"| {ch['id']} | {boss_marker}{ch['name']} | {ch['topic']} | {texts_val} | {ch['condition']} | {ch['exp']} |"
                    )
            else:
                lines.append("| 挑战 | 关卡名 | 知识点 | 通关条件 | EXP |")
                lines.append("|------|--------|--------|----------|-----|")
                for ch in challenges:
                    boss_marker = ""
                    if "Boss" in ch.get("name", ""):
                        boss_marker = "\U0001F525 "
                    lines.append(
                        f"| {ch['id']} | {boss_marker}{ch['name']} | {ch['topic']} | {ch['condition']} | {ch['exp']} |"
                    )
            lines.append("")
            if clear_title:
                lines.append(f"通关奖励：解锁「{clear_title}」称号 + {clear_exp} EXP")
                lines.append("")

            # Add transition note between worlds
            if si == len(stages) - 1 and wi < len(worlds) - 1:
                next_world = worlds[wi + 1]
                lines.append(f"---")
                lines.append("")
                lines.append(f"> \u2192 进入世界{wi+2}：{next_world['name']}（{next_world['grade']}）！")
                lines.append("")

        lines.append("---")
        lines.append("")

    # EXP summary
    lines.append("## EXP 总览")
    lines.append("")
    lines.append("| 世界 | 挑战数 | EXP合计 | Boss |")
    lines.append("|------|--------|---------|------|")
    grand_total_challenges = 0
    grand_total_exp = 0
    for wi, world in enumerate(worlds):
        w_challenges = 0
        w_exp = 0
        w_bosses = []
        for stage in world.get("stages", []):
            for ch in stage.get("challenges", []):
                w_challenges += 1
                w_exp += ch.get("exp", 10)
                if "Boss" in ch.get("name", ""):
                    w_bosses.append(ch["name"].replace("\U0001F525 ", ""))
            w_exp += stage.get("clear_exp", 20)
        grand_total_challenges += w_challenges
        grand_total_exp += w_exp
        boss_str = " + ".join(w_bosses) if w_bosses else "-"
        lines.append(f"| 世界{wi+1} {world['name']}({world['grade']}) | {w_challenges} | {w_exp} | {boss_str} |")
    lines.append(f"| **合计** | **{grand_total_challenges}** | **{grand_total_exp}** | **{total_bosses}个Boss** |")
    lines.append("")

    # Titles
    lines.append("## 称号一览")
    lines.append("")
    lines.append("| 称号 | 获取条件 |")
    lines.append("|------|----------|")
    for title, condition in all_titles:
        lines.append(f"| {title} | {condition} |")
    lines.append(f"| \U0001F3C6 {hero_title} | 全部通关 |")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("> \U0001F4A1 **提示**：每个挑战可以做对应的今日任务卡（图文版），通关后在任务卡上打\u2705并记录EXP。")
    lines.append("> 连续3个挑战一次通过 \u2192 连击奖励 +5 EXP/挑战")
    lines.append("> Boss战需要家长出题（5题综合卷），答对4题以上算通关。")
    lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate adventure map Markdown")
    parser.add_argument("--config", required=True, help="Path to JSON config file")
    parser.add_argument("--output", required=True, help="Output MD file path")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        config = json.load(f)

    md = generate_md(config)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(md)

    print(f"Markdown generated: {len(md)} bytes, {md.count(chr(10))} lines")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
