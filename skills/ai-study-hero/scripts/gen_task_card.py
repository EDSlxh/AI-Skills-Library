#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate SVG-illustrated RPG-style daily task card as HTML.

Usage:
    python gen_task_card.py --config config.json --output task_card.html

Config JSON format:
{
    "date": "2026年7月4日",
    "weekday": "星期六",
    "day_number": 1,
    "week_number": 1,
    "world_name": "世界1\u00b7数字大陆",
    "hero": {
        "level": 1,
        "level_title": "数学新手",
        "exp": 0,
        "next_level_exp": 100,
        "next_level_title": "数字战士",
        "current_challenge": "1-1A 亿万星辰",
        "knowledge_topic": "大数的认识",
        "combo": 0
    },
    "welcome_message": "勇者，欢迎来到数学大陆！你的第一个任务是掌握\"大数\"的力量...",
    "levels": [
        {
            "type": "prep",
            "title": "冒险准备",
            "duration": "5分钟",
            "icon": "backpack",
            "tasks": ["看一眼墙上的闯关地图，找到 1-1A", "在地图旁写上今天日期", "准备装备：练习本、铅笔、错题本"],
            "reward_text": "准备就绪 +0 EXP（这是义务！）"
        },
        {
            "type": "learn",
            "title": "知识获取",
            "duration": "25分钟",
            "icon": "book",
            "tasks": ["打开知识库HTML", "点击四年级\u2192上册\u2192第1章", "仔细阅读卡片内容"],
            "skills": [
                {"num": 1, "title": "计数单位", "desc": "一、十、百、千、万、十万、百万、千万、亿。相邻计数单位的进率是10"},
                {"num": 2, "title": "数位顺序表", "desc": "从右到左：个位、十位...亿位。每4位一级：个级、万级、亿级"}
            ]
        },
        {
            "type": "battle",
            "title": "实战战斗",
            "duration": "20分钟",
            "icon": "sword",
            "monsters": [
                {"name": "小数怪", "svg_type": "slime", "task": "读出下列数：30245000", "answer_lines": 1},
                {"name": "大数兽", "svg_type": "goblin", "task": "用四舍五入省略万后面的尾数：78453", "answer_lines": 1}
            ]
        },
        {
            "type": "review",
            "title": "知识巩固",
            "duration": "5分钟",
            "icon": "shield",
            "reviews": [
                {"timing": "D-1", "content": "翻看今天笔记，默写计数单位", "intensity": "light"},
                {"timing": "D-3", "content": "(无)", "intensity": "none"},
                {"timing": "D-7", "content": "(无)", "intensity": "none"}
            ]
        },
        {
            "type": "loot",
            "title": "战利品",
            "duration": "5分钟",
            "icon": "treasure",
            "exp_table": [
                {"item": "完成挑战", "exp": 10},
                {"item": "自测A级", "exp": 5},
                {"item": "5题全对", "exp": 5}
            ],
            "total_exp": 20,
            "badges": [{"name": "初次上阵", "icon": "\U0001F31F", "condition": "完成第1个挑战"}]
        }
    ],
    "parent_zone": {
        "self_rating": true,
        "error_count": true,
        "questions": true,
        "signature": true
    }
}
"""

import argparse
import json

# SVG snippets
SVG_STAR = '<svg width="36" height="36" viewBox="0 0 36 36"><path d="M18 2 L22 14 L34 14 L24 22 L28 34 L18 26 L8 34 L12 22 L2 14 L14 14 Z" fill="#ffd700" stroke="#5a2d0c" stroke-width="1.5"/></svg>'

SVG_HERO = '''<svg width="72" height="72" viewBox="0 0 72 72">
  <path d="M22 18 Q36 6 50 18 L52 34 L46 34 L46 28 L26 28 L26 34 L20 34 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1.5"/>
  <path d="M36 6 L40 0 L32 0 Z" fill="#ffd700" stroke="#5a2d0c" stroke-width="1"/>
  <circle cx="36" cy="3" r="2" fill="#ffd700"/>
  <rect x="26" y="28" width="20" height="16" fill="#fdebd0" stroke="#5a2d0c" stroke-width="1"/>
  <rect x="30" y="34" width="4" height="3" fill="#2c3e50"/>
  <rect x="38" y="34" width="4" height="3" fill="#2c3e50"/>
  <path d="M32 40 Q36 42 40 40" fill="none" stroke="#5a2d0c" stroke-width="1.2"/>
  <rect x="22" y="44" width="28" height="20" fill="#3498db" stroke="#5a2d0c" stroke-width="1.5" rx="3"/>
  <line x1="36" y1="44" x2="36" y2="64" stroke="#1a5276" stroke-width="1"/>
  <line x1="22" y1="54" x2="50" y2="54" stroke="#1a5276" stroke-width="1"/>
  <circle cx="36" cy="54" r="3" fill="#ffd700" stroke="#5a2d0c" stroke-width="1"/>
  <line x1="56" y1="20" x2="56" y2="60" stroke="#95a5a6" stroke-width="3"/>
  <line x1="52" y1="20" x2="60" y2="20" stroke="#5a2d0c" stroke-width="2"/>
  <path d="M12 48 Q12 42 18 42 L18 58 Q18 62 12 62 Z" fill="#27ae60" stroke="#5a2d0c" stroke-width="1.5"/>
</svg>'''

SVG_MONSTERS = {
    "slime": '<svg width="64" height="64" viewBox="0 0 64 64"><path d="M12 40 Q12 20 32 20 Q52 20 52 40 L52 50 Q52 54 48 54 L16 54 Q12 54 12 50 Z" fill="#27ae60" stroke="#1a5276" stroke-width="1.5"/><circle cx="24" cy="36" r="3" fill="#fff"/><circle cx="40" cy="36" r="3" fill="#fff"/><circle cx="24" cy="36" r="1.5" fill="#2c3e50"/><circle cx="40" cy="36" r="1.5" fill="#2c3e50"/><path d="M26 44 Q32 48 38 44" fill="none" stroke="#1a5276" stroke-width="1.2"/></svg>',
    "goblin": '<svg width="64" height="64" viewBox="0 0 64 64"><path d="M20 20 L32 8 L44 20 L40 28 L24 28 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1.5"/><rect x="22" y="28" width="20" height="18" fill="#e74c3c" stroke="#5a2d0c" stroke-width="1"/><path d="M18 28 L22 24 L22 32 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1"/><path d="M46 28 L42 24 L42 32 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1"/><rect x="26" y="34" width="3" height="3" fill="#ffd700"/><rect x="35" y="34" width="3" height="3" fill="#ffd700"/><path d="M27 42 L32 40 L37 42" fill="none" stroke="#5a2d0c" stroke-width="1.2"/></svg>',
    "dragon": '<svg width="64" height="64" viewBox="0 0 64 64"><path d="M32 8 L40 4 L38 14 L48 10 L44 20 L54 18 L48 28 L56 32 L46 36 L50 46 L40 42 L38 52 L32 46 L26 52 L24 42 L14 46 L18 36 L8 32 L16 28 L10 18 L20 20 L16 10 L26 14 L24 4 Z" fill="#8e44ad" stroke="#4a235a" stroke-width="1.5"/><circle cx="28" cy="28" r="3" fill="#ffd700"/><circle cx="36" cy="28" r="3" fill="#ffd700"/><circle cx="28" cy="28" r="1.5" fill="#c0392b"/><circle cx="36" cy="28" r="1.5" fill="#c0392b"/><path d="M28 38 Q32 42 36 38" fill="none" stroke="#4a235a" stroke-width="1.5"/></svg>',
    "number": '<svg width="64" height="64" viewBox="0 0 64 64"><circle cx="32" cy="32" r="24" fill="#e74c3c" stroke="#5a2d0c" stroke-width="2"/><text x="32" y="40" text-anchor="middle" fill="#fff" font-size="24" font-weight="bold" font-family="Arial">?</text><circle cx="24" cy="26" r="3" fill="#fff"/><circle cx="40" cy="26" r="3" fill="#fff"/><circle cx="24" cy="26" r="1.5" fill="#2c3e50"/><circle cx="40" cy="26" r="1.5" fill="#2c3e50"/></svg>',
}

SVG_ICONS = {
    "backpack": '<svg width="22" height="22" viewBox="0 0 22 22"><rect x="4" y="8" width="14" height="10" fill="#f39c12" stroke="#5a2d0c" stroke-width="1" rx="2"/><rect x="7" y="10" width="8" height="6" fill="#fff"/><path d="M8 4 L14 4 L14 8 L8 8 Z" fill="#c0392b" stroke="#5a2d0c" stroke-width="1"/><circle cx="11" cy="13" r="1.5" fill="#c0392b"/></svg>',
    "book": '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M4 4 Q4 3 5 3 L10 3 Q11 3 11 4 L11 18 Q11 17 10 17 L5 17 Q4 17 4 18 Z" fill="#27ae60" stroke="#5a2d0c" stroke-width="1"/><path d="M11 4 Q11 3 12 3 L17 3 Q18 3 18 4 L18 18 Q18 17 17 17 L12 17 Q11 17 11 18 Z" fill="#2ecc71" stroke="#5a2d0c" stroke-width="1"/><line x1="6" y1="7" x2="9" y2="7" stroke="#fff" stroke-width="0.5"/><line x1="6" y1="9" x2="9" y2="9" stroke="#fff" stroke-width="0.5"/><line x1="13" y1="7" x2="16" y2="7" stroke="#fff" stroke-width="0.5"/><line x1="13" y1="9" x2="16" y2="9" stroke="#fff" stroke-width="0.5"/></svg>',
    "sword": '<svg width="22" height="22" viewBox="0 0 22 22"><line x1="11" y1="3" x2="11" y2="16" stroke="#95a5a6" stroke-width="2.5"/><path d="M7 16 L15 16 L15 19 L7 19 Z" fill="#5a2d0c"/><line x1="7" y1="5" x2="15" y2="5" stroke="#5a2d0c" stroke-width="1.5"/></svg>',
    "shield": '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M11 3 L17 5 L17 12 Q17 16 11 19 Q5 16 5 12 L5 5 Z" fill="#2980b9" stroke="#1a5276" stroke-width="1"/></svg>',
    "treasure": '<svg width="22" height="22" viewBox="0 0 22 22"><rect x="4" y="10" width="14" height="9" fill="#8B4513" stroke="#5a2d0c" stroke-width="1" rx="1"/><path d="M4 10 Q4 5 11 5 Q18 5 18 10" fill="#A0522D" stroke="#5a2d0c" stroke-width="1"/><rect x="9" y="12" width="3" height="5" fill="#ffd700" stroke="#5a2d0c" stroke-width="0.5"/></svg>',
}

SVG_EQUIPMENT = {
    "notebook": '<svg width="40" height="40" viewBox="0 0 40 40"><path d="M20 4 L23 14 L33 14 L25 20 L28 30 L20 24 L12 30 L15 20 L7 14 L17 14 Z" fill="#f1c40f" stroke="#5a2d0c" stroke-width="1"/></svg>',
    "pencil": '<svg width="40" height="40" viewBox="0 0 40 40"><line x1="20" y1="6" x2="20" y2="32" stroke="#95a5a6" stroke-width="3"/><path d="M14 32 L26 32 L26 36 L14 36 Z" fill="#5a2d0c"/><line x1="14" y1="8" x2="26" y2="8" stroke="#5a2d0c" stroke-width="2"/></svg>',
    "errorbook": '<svg width="40" height="40" viewBox="0 0 40 40"><path d="M10 8 L30 8 L30 30 Q30 34 20 34 Q10 34 10 30 Z" fill="#e74c3c" stroke="#5a2d0c" stroke-width="1.5"/><line x1="20" y1="8" x2="20" y2="34" stroke="#fff" stroke-width="1"/><text x="14" y="22" fill="#fff" font-size="8">错</text><text x="22" y="22" fill="#fff" font-size="8">题</text></svg>',
}


def generate_html(config):
    date = config.get("date", "")
    weekday = config.get("weekday", "")
    day_number = config.get("day_number", 1)
    week_number = config.get("week_number", 1)
    world_name = config.get("world_name", "")
    hero = config.get("hero", {})
    welcome = config.get("welcome_message", "")
    levels = config.get("levels", [])
    parent_zone = config.get("parent_zone", {})

    h_level = hero.get("level", 1)
    h_title = hero.get("level_title", "新手")
    h_exp = hero.get("exp", 0)
    h_next_exp = hero.get("next_level_exp", 100)
    h_next_title = hero.get("next_level_title", "下一级")
    h_challenge = hero.get("current_challenge", "")
    h_topic = hero.get("knowledge_topic", "")
    h_combo = hero.get("combo", 0)

    exp_pct = min(100, int(h_exp / h_next_exp * 100)) if h_next_exp > 0 else 0

    parts = []
    # CSS
    parts.append("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>勇者任务卷轴 \u00B7 第""" + str(day_number) + """天</title>
<style>
@page { size: A4; margin: 1.2cm 1.4cm; }
* { box-sizing: border-box; }
body { font-family: 'Microsoft YaHei','SimHei',sans-serif; font-size: 12px; line-height: 1.6; color: #2c1810; background: #fff; margin: 0; padding: 0; }
.scroll-header { background: linear-gradient(135deg, #8B4513 0%, #A0522D 50%, #8B4513 100%); border: 3px solid #5a2d0c; border-radius: 12px; padding: 14px 18px; color: #fff8e7; text-align: center; position: relative; overflow: hidden; }
.scroll-header::before, .scroll-header::after { content: ''; position: absolute; top: 0; bottom: 0; width: 20px; background: linear-gradient(90deg, #5a2d0c, transparent); }
.scroll-header::before { left: 0; }
.scroll-header::after { right: 0; background: linear-gradient(270deg, #5a2d0c, transparent); }
.scroll-title { font-size: 22px; font-weight: bold; letter-spacing: 3px; text-shadow: 2px 2px 0 #5a2d0c; margin: 0; }
.scroll-subtitle { font-size: 11px; margin-top: 4px; opacity: 0.9; }
.hero-panel { display: flex; align-items: center; gap: 12px; background: #fff9ef; border: 2px solid #c9a96e; border-radius: 10px; padding: 10px 14px; margin-top: 8px; }
.hero-avatar { flex-shrink: 0; }
.hero-stats { flex: 1; font-size: 11px; }
.hero-stats table { width: 100%; border-collapse: collapse; }
.hero-stats td { padding: 2px 6px; border: none; }
.hero-stats .label { color: #8B4513; font-weight: bold; width: 70px; }
.hero-stats .value { color: #2c1810; }
.level-card { border: 2px solid #c9a96e; border-radius: 10px; margin: 10px 0; overflow: hidden; page-break-inside: avoid; }
.level-header { background: linear-gradient(90deg, #e8d5a3, #f5e6c8); padding: 6px 12px; font-weight: bold; font-size: 14px; color: #5a3e1b; border-bottom: 2px solid #c9a96e; display: flex; align-items: center; gap: 8px; }
.level-body { padding: 10px 14px; background: #fffdf7; }
.level-body p { margin: 4px 0; }
.level-body ul { margin: 4px 0; padding-left: 20px; }
.level-body li { margin: 3px 0; }
.level-prep .level-header { background: linear-gradient(90deg, #b8d4e3, #d6e8f0); border-color: #5a8fa6; }
.level-prep { border-color: #5a8fa6; }
.level-learn .level-header { background: linear-gradient(90deg, #c8e6c9, #e0f0e0); border-color: #4a7a4a; }
.level-learn { border-color: #4a7a4a; }
.level-battle .level-header { background: linear-gradient(90deg, #ffcdd2, #ffe0e0); border-color: #c0392b; }
.level-battle { border-color: #c0392b; }
.level-review .level-header { background: linear-gradient(90deg, #ffe0b2, #fff0d0); border-color: #e69500; }
.level-review { border-color: #e69500; }
.level-loot .level-header { background: linear-gradient(90deg, #e1bee7, #f0d8f5); border-color: #7b3f8a; }
.level-loot { border-color: #7b3f8a; }
.monster-card { display: flex; align-items: center; gap: 10px; background: #fff; border: 2px dashed #c0392b; border-radius: 8px; padding: 8px 10px; page-break-inside: avoid; margin: 6px 0; }
.monster-img { flex-shrink: 0; width: 64px; height: 64px; }
.monster-info { flex: 1; }
.monster-name { font-weight: bold; color: #c0392b; font-size: 12px; }
.monster-task { font-size: 11px; color: #444; margin-top: 2px; }
.monster-answer { border-bottom: 1.5px solid #999; min-height: 18px; margin-top: 4px; font-size: 11px; padding: 2px 4px; }
.skill-item { display: flex; align-items: flex-start; gap: 8px; background: #f5f9f5; border-left: 3px solid #4a7a4a; padding: 6px 10px; margin: 4px 0; border-radius: 0 6px 6px 0; font-size: 11px; }
.exp-bar-container { background: #fff; border: 2px solid #8B4513; border-radius: 8px; padding: 8px 12px; margin: 6px 0; }
.exp-bar { height: 22px; background: #e8e0d0; border-radius: 11px; overflow: hidden; position: relative; border: 1px solid #8B4513; }
.exp-fill { height: 100%; background: linear-gradient(90deg, #ffd700, #ffb000, #ff8c00); border-radius: 11px; display: flex; align-items: center; justify-content: flex-end; padding-right: 6px; font-size: 10px; color: #5a2d0c; font-weight: bold; }
.exp-labels { display: flex; justify-content: space-between; font-size: 10px; color: #8B4513; margin-top: 2px; }
.exp-table { width: 100%; border-collapse: collapse; font-size: 11px; margin: 6px 0; }
.exp-table th, .exp-table td { border: 1px solid #c9a96e; padding: 5px 8px; text-align: left; }
.exp-table th { background: #e8d5a3; color: #5a3e1b; }
.exp-table tr:nth-child(even) td { background: #fff9ef; }
.exp-total td { background: #ffd700 !important; font-weight: bold; font-size: 13px; }
.parent-zone { background: #f5f5f5; border: 2px solid #666; border-radius: 8px; padding: 10px 14px; margin-top: 8px; page-break-inside: avoid; }
.parent-zone h3 { margin: 0 0 6px 0; font-size: 13px; color: #333; border-bottom: 1px solid #999; padding-bottom: 3px; }
.badge-row { display: flex; gap: 8px; flex-wrap: wrap; margin: 6px 0; }
.badge { display: flex; flex-direction: column; align-items: center; width: 90px; font-size: 10px; text-align: center; }
.chk { display: inline-block; width: 13px; height: 13px; border: 1.5px solid #8B4513; border-radius: 2px; margin-right: 4px; vertical-align: middle; }
.ending { text-align: center; background: linear-gradient(135deg, #2c3e50, #34495e); color: #f9e79f; border-radius: 10px; padding: 12px; margin-top: 10px; }
.ending p { margin: 4px 0; font-size: 11px; }
.blank { display: inline-block; border-bottom: 1px solid #999; min-width: 80px; height: 14px; }
hr { border: none; border-top: 1px dashed #ccc; margin: 10px 0; }
strong { color: #c0392b; }
</style>
</head>
<body>
""")

    # Scroll header
    parts.append(f"""<!-- Scroll Header -->
<div class="scroll-header">
  <div style="display:flex;justify-content:center;align-items:center;gap:12px;">
    {SVG_STAR}
    <div>
      <div class="scroll-title">\U0001F4DC 勇者任务卷轴</div>
      <div class="scroll-subtitle">QUEST SCROLL \u00B7 DAY {day_number}</div>
    </div>
    {SVG_STAR}
  </div>
  <div style="margin-top:8px;font-size:11px;">
    日期：{date} {weekday} \uFF5C 冒险日：第{week_number}周 第{day_number}天 \uFF5C {world_name}
  </div>
</div>
""")

    # Hero panel
    parts.append(f"""<!-- Hero Panel -->
<div class="hero-panel">
  <div class="hero-avatar">{SVG_HERO}</div>
  <div class="hero-stats">
    <table>
      <tr><td class="label">\U0001F451 勇者等级</td><td class="value">Lv{h_level} {h_title}</td><td class="label">\U0001F4CD 当前关卡</td><td class="value">{h_challenge}</td></tr>
      <tr><td class="label">\u26A1 当前EXP</td><td class="value">{h_exp}</td><td class="label">\U0001F4DA 知识点</td><td class="value">{h_topic}</td></tr>
      <tr><td class="label">\U0001F3AF 下一级</td><td class="value">Lv{h_level+1} {h_next_title} (需{h_next_exp} EXP)</td><td class="label">\U0001F525 连击</td><td class="value">{h_combo} 天</td></tr>
    </table>
  </div>
</div>
""")

    # Welcome message
    if welcome:
        parts.append(f"""<div style="background:#fff9e6;border:1px solid #e6c200;border-radius:6px;padding:8px 12px;margin:8px 0;font-size:11px;">
  <strong>\U0001F44B {welcome}</strong>
</div>""")

    # Levels
    for level in levels:
        ltype = level.get("type", "prep")
        ltitle = level.get("title", "")
        lduration = level.get("duration", "")
        licon = SVG_ICONS.get(level.get("icon", "backpack"), SVG_ICONS["backpack"])

        parts.append(f"""<!-- Level: {ltitle} -->
<div class="level-card level-{ltype}">
  <div class="level-header">
    {licon}
    \U0001F5DD\uFE0F 迷你关卡：{ltitle}（{lduration}）
  </div>
  <div class="level-body">
""")

        # Tasks
        tasks = level.get("tasks", [])
        if tasks:
            parts.append(f'    <p><strong>任务：</strong>{level.get("task_desc", "")}</p>\n    <ul>\n')
            for task in tasks:
                parts.append(f'      <li><span class="chk"></span>{task}</li>\n')
            parts.append('    </ul>\n')

        # Equipment icons (for prep level)
        if ltype == "prep":
            parts.append(f"""    <div style="display:flex;gap:10px;margin:6px 0;">
      <div style="text-align:center;font-size:10px;">{SVG_EQUIPMENT["notebook"]}<br/>练习本<br/><span style="color:#888;">战斗记录</span></div>
      <div style="text-align:center;font-size:10px;">{SVG_EQUIPMENT["pencil"]}<br/>铅笔<br/><span style="color:#888;">武器</span></div>
      <div style="text-align:center;font-size:10px;">{SVG_EQUIPMENT["errorbook"]}<br/>错题本<br/><span style="color:#888;">复仇笔记</span></div>
    </div>""")

        # Skills (for learn level)
        skills = level.get("skills", [])
        if skills:
            parts.append(f'    <p style="font-weight:bold;color:#4a7a4a;margin-top:8px;">\u2728 今天要掌握的{len(skills)}个技能点：</p>\n')
            for skill in skills:
                snum = skill.get("num", 1)
                stitle = skill.get("title", "")
                sdesc = skill.get("desc", "")
                parts.append(f"""    <div class="skill-item">
      <div><svg width="28" height="28" viewBox="0 0 28 28"><circle cx="14" cy="14" r="11" fill="#3498db" stroke="#1a5276" stroke-width="1.5"/><text x="14" y="18" text-anchor="middle" fill="#fff" font-size="12" font-weight="bold">{snum}</text></svg></div>
      <div><strong>{stitle}</strong>：{sdesc}</div>
    </div>\n""")

        # Monsters (for battle level)
        monsters = level.get("monsters", [])
        if monsters:
            for mon in monsters:
                mname = mon.get("name", "")
                mtype = mon.get("svg_type", "number")
                mtask = mon.get("task", "")
                msvg = SVG_MONSTERS.get(mtype, SVG_MONSTERS["number"])
                parts.append(f"""    <div class="monster-card">
      <div class="monster-img">{msvg}</div>
      <div class="monster-info">
        <div class="monster-name">{mname}</div>
        <div class="monster-task">{mtask}</div>
        <div class="monster-answer">答：</div>
      </div>
    </div>\n""")

        # Reviews (for review level)
        reviews = level.get("reviews", [])
        if reviews:
            parts.append('    <p style="font-weight:bold;color:#e69500;">\U0001F501 今日复习：</p>\n    <ul>\n')
            for rev in reviews:
                timing = rev.get("timing", "")
                content = rev.get("content", "")
                intensity = rev.get("intensity", "light")
                intensity_label = {"light": "轻度：翻看笔记", "medium": "中度：做2道题", "heavy": "强度：做3-5道题", "none": "(无)"}.get(intensity, "")
                parts.append(f'      <li><span class="chk"></span><strong>[{timing}]</strong> {content} <span style="color:#888;">({intensity_label})</span></li>\n')
            parts.append('    </ul>\n')

        # EXP table (for loot level)
        exp_table = level.get("exp_table", [])
        if exp_table:
            total_exp = level.get("total_exp", 0)
            parts.append('    <table class="exp-table">\n      <tr><th>EXP项目</th><th>获得</th><th>确认</th></tr>\n')
            for item in exp_table:
                parts.append(f'      <tr><td>{item["item"]}</td><td>+{item["exp"]}</td><td><span class="chk"></span></td></tr>\n')
            parts.append(f'      <tr class="exp-total"><td>合计</td><td>+{total_exp}</td><td></td></tr>\n    </table>\n')

            # EXP bar
            parts.append(f"""    <div class="exp-bar-container">
      <div class="exp-bar">
        <div class="exp-fill" style="width:{exp_pct}%;">
          <span>{h_exp}/{h_next_exp}</span>
        </div>
      </div>
      <div class="exp-labels">
        <span>Lv{h_level} {h_title}</span>
        <span>Lv{h_level+1} {h_next_title}</span>
      </div>
    </div>""")

            # Badges
            badges = level.get("badges", [])
            if badges:
                parts.append('    <div class="badge-row">\n')
                for badge in badges:
                    parts.append(f'      <div class="badge">{badge.get("icon", "")}<br/>{badge.get("name", "")}<br/><span style="color:#888;">{badge.get("condition", "")}</span></div>\n')
                parts.append('    </div>\n')

        # Reward text
        reward_text = level.get("reward_text", "")
        if reward_text:
            parts.append(f'    <p style="background:#e8f4f8;padding:4px 8px;border-radius:4px;font-size:11px;">\U0001F3C5 <strong>通关奖励：</strong>{reward_text}</p>\n')

        parts.append("  </div>\n</div>\n")

    # Parent zone
    if parent_zone:
        parts.append("""<!-- Parent Zone -->
<div class="parent-zone">
  <h3>\U0001F468\u200D\U0001F4BC 家长检查区（晚上填写）</h3>
  <table style="width:100%;font-size:11px;border-collapse:collapse;">
    <tr>""")
        if parent_zone.get("self_rating"):
            parts.append('<td style="padding:4px;">自测掌握：\u2610 A(全懂) \u2610 B(基本会) \u2610 C(半懂) \u2610 D(不懂)</td>')
        if parent_zone.get("error_count"):
            parts.append('<td style="padding:4px;">今日错题：____道（A概念__ / B计算__ / C审题__ / D方法__）</td>')
        parts.append('    </tr>\n    <tr>')
        if parent_zone.get("questions"):
            parts.append('<td style="padding:4px;">求助区：________________________________________</td>')
        if parent_zone.get("signature"):
            parts.append('<td style="padding:4px;">家长签字：____________</td>')
        parts.append('    </tr>\n  </table>\n</div>')

    # Ending
    parts.append(f"""
<!-- Ending -->
<div class="ending">
  <p>\U0001F3C6 完成今天的冒险！把卷轴交给家长检查，获得EXP！</p>
  <p>明天将解锁新的挑战，敬请期待！\u2728</p>
</div>

</body>
</html>""")

    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description="Generate SVG task card HTML")
    parser.add_argument("--config", required=True, help="Path to JSON config file")
    parser.add_argument("--output", required=True, help="Output HTML file path")
    args = parser.parse_args()

    with open(args.config, "r", encoding="utf-8") as f:
        config = json.load(f)

    html = generate_html(config)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"HTML generated: {len(html)} bytes, {html.count(chr(10))} lines")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
