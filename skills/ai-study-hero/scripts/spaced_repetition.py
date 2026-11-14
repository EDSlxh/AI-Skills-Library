#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Calculate spaced repetition schedule based on learning log.

Usage:
    python spaced_repetition.py --log learning_log.json --date 2026-07-10

Learning log JSON format:
{
    "entries": [
        {"date": "2026-07-04", "challenge_id": "1-1A", "title": "亿万星辰", "mastery": "B"},
        {"date": "2026-07-05", "challenge_id": "1-1B", "title": "线之峡谷", "mastery": "A"},
        {"date": "2026-07-07", "challenge_id": "1-1C", "title": "乘法引擎", "mastery": "B"}
    ]
}

Output: Today's review items organized by interval (D-1, D-3, D-7, D-14)
"""

import argparse
import json
from datetime import datetime, timedelta


def calculate_reviews(entries, target_date):
    """Calculate which entries need review on the target date."""
    target = datetime.strptime(target_date, "%Y-%m-%d").date()

    reviews = {
        "D-1": [],   # Learned 1 day ago: light review
        "D-3": [],   # Learned 3 days ago: medium review
        "D-7": [],   # Learned 7 days ago: heavy review
        "D-14": [],  # Learned 14 days ago: reinforcement (optional)
    }

    for entry in entries:
        entry_date = datetime.strptime(entry["date"], "%Y-%m-%d").date()
        delta = (target - entry_date).days

        if delta == 1:
            reviews["D-1"].append(entry)
        elif delta == 3:
            reviews["D-3"].append(entry)
        elif delta == 7:
            reviews["D-7"].append(entry)
        elif delta == 14:
            # Only include D-14 if mastery was C or D (difficult)
            if entry.get("mastery", "B") in ("C", "D"):
                reviews["D-14"].append(entry)

    return reviews


def format_output(reviews, target_date):
    """Format the review schedule as readable text."""
    lines = []
    lines.append(f"=== {target_date} 复习计划 ===")
    lines.append("")

    total_items = 0
    for interval, items in reviews.items():
        if items:
            intensity = {
                "D-1": "轻度：翻看笔记，默写公式/关键点",
                "D-3": "中度：做2道练习题验证",
                "D-7": "强度：做3-5道综合题",
                "D-14": "强化：做1-2道难题（可选）"
            }[interval]

            lines.append(f"[{interval}] {intensity}")
            for item in items:
                mastery_label = {"A": "A级(全懂)", "B": "B级(基本会)", "C": "C级(半懂)", "D": "D级(不懂)"}.get(item.get("mastery", "B"), "B级")
                lines.append(f"  - {item['challenge_id']} {item['title']} ({mastery_label})")
            lines.append("")
            total_items += len(items)

    if total_items == 0:
        lines.append("(今日无复习项目)")
    else:
        lines.append(f"复习项目总计：{total_items}个")
        lines.append("")

        # Priority warning
        if len(reviews["D-7"]) > 3:
            lines.append("⚠️ D-7复习项目较多(>3个)，建议减少新学内容，专注复习。")
        if total_items > 5:
            lines.append("⚠️ 复习总量较大(>5个)，优先D-7 > D-3 > D-1。")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Calculate spaced repetition schedule")
    parser.add_argument("--log", required=True, help="Path to learning log JSON file")
    parser.add_argument("--date", required=True, help="Target date (YYYY-MM-DD)")
    parser.add_argument("--output", help="Output file path (optional, defaults to stdout)")
    args = parser.parse_args()

    with open(args.log, "r", encoding="utf-8") as f:
        log_data = json.load(f)

    entries = log_data.get("entries", [])
    reviews = calculate_reviews(entries, args.date)
    output = format_output(reviews, args.date)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"Output written to: {args.output}")
    else:
        print(output)


if __name__ == "__main__":
    main()
