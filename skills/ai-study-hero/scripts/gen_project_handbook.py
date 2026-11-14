#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate project management handbook as Markdown.

Usage:
    python gen_project_handbook.py --config config.json --output handbook.md

Config JSON format:
{
    "project_name": "暑假数学大冒险：4-6年级52章自学计划",
    "child_desc": "9岁男孩，准四年级",
    "parent_desc": "白天上班，晚上检查",
    "period": "8周（约56天）",
    "daily_time": "1小时",
    "total_goal": "完成小学4-6年级全部数学知识点",
    "total_challenges": 52,
    "milestones": [
        {"name": "M1: 四年级上册完成", "target": "第2周周五", "criteria": "Stage1-3通关"},
        {"name": "M2: 四年级全部完成", "target": "第4周周五", "criteria": "Boss1击败(80%)"}
    ]
}
"""

import argparse
import json


def generate_md(config):
    project_name = config.get("project_name", "自学计划")
    child_desc = config.get("child_desc", "孩子")
    parent_desc = config.get("parent_desc", "家长")
    period = config.get("period", "")
    daily_time = config.get("daily_time", "1小时")
    total_goal = config.get("total_goal", "")
    total_challenges = config.get("total_challenges", 0)
    milestones = config.get("milestones", [])

    return f"""# 暑假学习项目管理手册

> 本文档是家长与AI助手协作管理孩子暑假学习的总纲。
> 家长提供数据，AI负责分析调度，共同推进项目。

---

## 一、项目概况

| 项目 | 内容 |
|------|------|
| 项目名称 | {project_name} |
| 执行人 | 孩子（{child_desc}） |
| 项目经理 | 家长（{parent_desc}） |
| AI助手 | 负责学习计划管理、错题分析、进度调度 |
| 周期 | {period} |
| 每日投入 | {daily_time}（孩子自主学习） |
| 总目标 | {total_goal} |

---

## 二、家长需要提供什么

### 每天（晚上，2分钟）：
拍照或文字告诉AI以下信息：
```
今日日期：____月____日
今天完成的关卡：________________
自测掌握程度：A/B/C/D
今天做错了几道：____道
求助区有没有问题：________________
家长签字：已完成
```
> 简单版：直接拍「每日任务卡」照片发给AI

### 每周日（15分钟）：
1. 拍本周错题本照片发给AI
2. 拍本周任务卡（看打勾情况）
3. 告诉AI：本周有没有特殊情况（生病/出游/学不进去等）

### 每个Boss战后（闯关测试后）：
1. 拍测试卷照片发给AI
2. 告诉AI分数和错题情况

### AI会回复什么：
- 每天回复：明天的学习任务 + 需要复习的内容
- 每周回复：本周学习分析报告 + 下周调整建议
- Boss战后回复：薄弱点分析 + 针对性练习建议

---

## 三、AI管理的内容

### 1. 每日任务调度
- 根据进度表，给出每天的新学内容
- 根据记忆曲线，给出今天需要复习的内容（1天/3天/7天前学过的）
- 如果某章没通过，调整后续计划

### 2. 错题分析与知识缺口追踪
- 分析错题照片，识别薄弱知识点
- 生成知识缺口清单
- 针对性推荐复习内容

### 3. 进度管理
- 追踪EXP和等级
- 每周生成进度报告
- 如果落后于计划，给出追赶方案

### 4. 记忆曲线复习提醒
每天自动计算并提醒：
- 今天需要复习哪些1天前学的内容
- 今天需要复习哪些3天前学的内容
- 今天需要复习哪些7天前学的内容

---

## 四、记忆曲线复习对照表

### 复习触发规则

| 学过 | 第1天 | 第2天 | 第3天 | 第4-6天 | 第7天 | 第14天 |
|------|-------|-------|-------|---------|-------|--------|
| 周一学A | 周二复习 | - | 周四复习 | - | 下周一复习 | 下下周一复习 |

### 每日复习计算方法

AI每天会自动计算：
```
今天 = X月X日
需要复习的内容 =
  1天前学的（昨天）-> 轻度：翻看笔记默写公式
  3天前学的 -> 中度：做2道题验证
  7天前学的 -> 强度：做3-5道综合题
  14天前学的 -> 强化：做1-2道难题（可选）
```

### 实际操作

家长只需每天发一条消息给AI：
```
今天是X月X日，请告诉我今天的任务和复习内容。
```

AI会自动回复：
```
\U0001F4CB X月X日 学习任务

\U0001F195 新学内容：
  关卡 X-X X名称（{config.get('subject', '数学')}第X章）
  打开HTML -> 年级 -> 学期 -> 第X章

\U0001F501 今日复习：
  [1天前] X-X X名称 -> 翻看笔记，默写关键公式
  [3天前] X-X X名称 -> 做2道练习题
  [7天前] X-X X名称 -> 做3-5道综合题

\u23F0 预计用时：新学25min + 练习20min + 复习10min = 55分钟
```

---

## 五、项目里程碑

| 里程碑 | 预计完成日 | 检查标准 | 实际完成 |
|--------|-----------|----------|----------|
""" + "\n".join(
        f"| {m['name']} | {m['target']} | {m['criteria']} | ____ |"
        for m in milestones
    ) + f"""

---

## 六、异常处理预案

| 情况 | 处理方式 |
|------|----------|
| 某章卡住超2天 | 跳过先往后学，回头补 |
| 某周生病/出游 | 那周内容顺延，不压缩质量 |
| Boss战未通过(低于80%) | 停下补漏，重新复习薄弱章节 |
| 孩子连续3天没完成 | 家长和AI沟通，调整每日量 |
| 错题集中在某类型 | AI生成专项练习，集中突破 |
| 孩子觉得太简单 | 加速，每天2章 |
| 孩子觉得太难 | 减速，每天半章+多复习 |

---

## 七、每周日复盘流程（家长15分钟）

### Step 1: 收集数据（5分钟）
- 翻看本周5张任务卡的打勾情况
- 统计本周错题数和类型
- 拍照错题本

### Step 2: 发给AI（2分钟）
拍照片 + 发文字：
```
本周是第__周。
本周完成的关卡：________________
本周共错____道题（A概念____道，B计算____道，C审题____道，D方法____道）
孩子状态：________________（如：积极/疲惫/抗拒/一般）
有没有特殊情况：________________
请分析并给出下周建议。
```

### Step 3: AI分析报告（8分钟）
AI会回复：
1. 本周学习效率分析
2. 知识点掌握情况
3. 薄弱环节预警
4. 下周学习调整建议
5. 下周每日任务预排

家长把建议抄到任务卡或记在手机备忘录即可。

---

## 八、与AI助手的沟通模板

### 日常沟通（每天）
```
日期：X月X日
今日完成：X-X 关卡名 \u2703
掌握程度：B（基本会）
错题：2道（类型B计算错误）
求助：无
明天请安排任务。
```

### 简化版（赶时间时）
```
今天完成了X-X，B级，错2道，无求助，明天安排。
```

### 周日复盘
```
第X周复盘：
完成关卡：X-X, X-X, X-X, X-X, StageX闯关
总错题：8道（A概念3道，B计算4道，C审题1道）
最薄弱：XXX
孩子状态：前3天积极，后2天有点疲
下周请安排，重点关注XXX。
```

### Boss战后
```
X年级Boss战结果：
20题对15题（75%），未达标
错题集中在：XXX(2道)、XXX(2道)、XXX(1道)
请分析是否需要补漏再进入下一年级。
```

---

## 九、项目文件清单

| 文件 | 用途 | 打印几份 |
|------|------|----------|
| 闯关地图.md/pdf | 游戏地图+进度追踪 | 1份（贴墙上） |
| 每日任务卡_使用说明.md | 每日任务模板+排期 | 1份参考 |
| 错题收集表_使用说明.md | 错题本使用方法 | 1份参考 |
| 奖励商店.md/pdf | EXP兑换规则 | 1份（孩子留存） |
| 本文档（项目管理手册）| 家长操作指南 | 1份（家长留存） |

### 需要购买/准备的物品
- 一个B5笔记本（做错题本）
- 一个B5笔记本（做练习本）
- 打印纸（每天1张任务卡）
- 彩色笔（打勾、画星用）
- 计算器（可选，高年级可能用到）
"""


def main():
    parser = argparse.ArgumentParser(description="Generate project handbook Markdown")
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
