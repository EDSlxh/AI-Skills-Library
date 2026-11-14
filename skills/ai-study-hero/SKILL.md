---
name: ai-study-hero
description: 'AI自学勇者 (ai-study-hero): 小学生自学系统构建器。基于认知科学（Piaget/Ebbinghaus/CRA/注意力规律）生成游戏化学习计划、交互式
  HTML 知识库、SVG 任务卡（RPG 闯关风）、冒险地图、奖励商店与间隔重复排程，并内置 wiki 知识成熟度引擎（L0-L4）。支持项目化学习（PBL）。当孩子需要暑假/寒假自学计划、学科知识库或每日可打印任务卡时使用。触发词：自学计划、任务卡、知识库、闯关地图、奖励商店、间隔重复、项目化学习、study
  plan、task card、knowledge base、PBL。'
metadata:
  agent_created: 'True'
---

# AI自学勇者 (ai-study-hero)

> 本项目以 MIT 协议免费开源。商业集成 / 定制教材 / 机构方案等付费增值服务，请联系作者（见仓库根 README「商业合作」小节）。

## 版权边界 (Copyright Boundary)

- 本项目自带内容（理论文档、游戏化框架、脚本、模板、示例）以 MIT 授权，可自由使用。
- **官方电子课本下载（合法渠道，新增能力）**：`scripts/fetch_textbook.py` 从「国家中小学智慧教育平台」下载官方授权电子课本 PDF 到本地 `raw/{subject}/`。这是教育部官方数字发行渠道，仅用于个人学习与教学参考：
  - 下载的课本**仅存于本地 `raw/`**（已被 `.gitignore` 忽略，**不入库、不分发**）；
  - 每学科目录附带 `SOURCE_NOTICE.txt`，声明版权归属与「仅限个人学习、禁止二次分发」；
  - 上游参考工具：tchMaterial-parser（MIT，https://github.com/happycola233/tchMaterial-parser）。
- **生成物不得复述受版权课文全文**：由 `raw/` 课本生成的 notes / HTML 知识库 / 任务卡必须是 LLM 的**提炼摘要与第一人称理解**，不得大段照搬原文。
- 教材版本名（如"北师大版"）可作标签；`references/curriculum_data.md` 仅保留目录结构，不含受版权正文。

## 商业合作 / 付费服务 (Commercial & Paid Services)

本项目 MIT 免费开源，任何人可自由使用、修改与再分发（含商业用途）。如需以下**付费增值服务**，请联系作者：

- 付费托管生成服务（网页端一键生成，无需安装 Python）
- 定制教材版本（特定版本 / 机构私有教材）
- 机构 / 私教方案（多学生看板、成熟度汇总）
- 咨询与培训

联系方式见仓库根 `README.md` 的「商业合作」小节。

## 平台与安装（WorkBuddy / CodeBuddy / 其他 IDR）

本 `skill/` 目录是**平台无关的技能形态**，可被任意兼容的「智能体 / 技能运行时平台（IDR）」加载。
生成器脚本与接口契约见 `SPEC.md` §5（上游项目文档，当前独立包未包含；实际脚本接口以随包 scripts/ 和 --help 为准），与具体平台无关。

- **WorkBuddy**：专家/技能中心 → 安装本地技能 → 选择本仓库的 `skill/` 目录；随后用自然语言对话触发（如"给四年级儿子做一份暑假数学自学计划"）。
- **CodeBuddy**：将 `skill/` 整体作为技能目录导入，对话式触发。
- **其他 IDR 平台**：只要该平台支持加载本地 `skill/`（含 `SKILL.md` + `scripts/` + `references/` + `assets/`），直接复制本目录为其技能目录即可。

> 目标用户与分层定位见 `docs/target-audience.md`（上游项目文档，当前独立包未包含；本轮以用户明确的年龄、目标与范围为准）。
> 不写代码的最终用户（家长/老师）无需安装本技能，见仓库根 README 的「我是家长/老师，不会代码」。

## Overview

This skill builds complete self-study systems for elementary school children (grades 1-6), grounded in cognitive science and project-based learning (PBL). It generates gamified learning content that keeps kids engaged while parents manage remotely. The system is built on a built-in wiki engine (Karpathy-style knowledge-maturity tracker, L0-L4) for deep knowledge base construction.

Core outputs: interactive HTML knowledge bases, RPG-style adventure maps, SVG-illustrated daily task cards (printable PDF), reward shops, spaced-repetition schedules, and PBL project plans.

## Theoretical Foundation

All learning content produced by this skill adheres to four evidence-based principles. See `references/learning_theory.md` for full details.

1. **Piaget Cognitive Development**: Ages 9-10 are in the concrete-to-formal operations transition. Abstract concepts require scaffolding (CRA: Concrete -> Representational -> Abstract). Never present formulas without first grounding in manipulables and visuals.
2. **Ebbinghaus Forgetting Curve**: Spaced repetition at 1-3-7 day intervals achieves 3x retention vs. cramming. Every daily plan must include review items from D-1, D-3, and D-7.
3. **CRA Three-Step Method**: Each new concept must follow Concrete (touch/build) -> Representational (draw/diagram) -> Abstract (symbol/formula). Skipping the concrete stage is the #1 cause of shallow understanding.
4. **Attention Patterns**: 9-year-old boys have a ~20-minute high-efficiency window. A 1-hour session splits into 5+25+20+5+5 (prep + learn + practice + review + settle). Task cards must reflect this segmentation.

## Six Practical Strategies

1. **Gamification (RPG Quest Model)**: Wrap all learning in an adventure narrative. Knowledge = skills, exercises = battles, tests = boss fights, progress = EXP/levels/titles.
2. **Autonomous Learning with Remote Management**: Child works independently from printed task cards. Parent reviews in evening (2 min/day, 15 min/week). AI handles scheduling and analysis.
3. **Error-Driven Feedback Loop**: Errors are "revenge targets." Collect, categorize (concept/calculation/reading/method), and schedule targeted re-tests via spaced repetition. **Error categories are subject-specific**: Math uses A(概念)/B(计算)/C(阅读)/D(方法); Chinese uses A(理解)/B(字词)/C(表达)/D(方法); English uses A(词汇)/B(语法)/C(理解)/D(表达); Cambridge exams use A(词汇)/B(语法)/C(策略)/D(技能). See `references/learning_theory.md` for full category tables.
4. **Feynman Technique**: "Teach to learn" - child explains concepts to parent. Award bonus EXP for successful explanations.
5. **Visual-First Task Cards**: SVG illustrations (hero avatar, monsters, treasure, progress bars) on every card. Pure text cards demotivate 9-year-olds.
6. **Adaptive Pacing**: Accelerate (2 chapters/day) if consistently A-level. Decelerate (0.5 chapter + extra review) if struggling. Never force pace when understanding is shallow. **For Cambridge exam prep**: pacing adjusts by exam Part (not chapter), and includes a mock-test-driven gate (score <80% triggers targeted Part drills; <60% triggers emergency review week).

## Subject-Specific Content Requirements

Different subjects have different content presentation rules. These MUST be followed when generating notes, adventure maps, task cards, and knowledge bases.

### Chinese (语文) — Textbook Lesson Names

**Rule**: Every challenge, task card, and knowledge base card for Chinese MUST include the specific lesson names (课文名称) from the textbook.

**Why**: The parent needs to quickly locate the exact textbook pages when the child is working on a challenge. Without lesson names, the parent has to cross-reference the unit theme with the textbook table of contents.

**Implementation**:
- In adventure map JSON config: add a `texts` field to each challenge, listing all lesson names in that unit
  ```json
  {"id": "C4A-1-1A", "name": "钱塘观潮", "topic": "第一单元：自然之美", "texts": "观潮 / 走月亮 / 现代诗二首（秋晚的江上·花牛歌）/ 繁星", "condition": "...", "exp": 10}
  ```
- In task cards: display lesson names prominently in the "今日关卡" section
- In knowledge notes: the "核心课文" section must list all lesson names with authors
- In HTML knowledge base: each chapter card shows lesson names in the description

**Source**: Lesson names come from the raw curriculum files at `raw/语文/`.

### English (英语) — Bilingual Content

**Rule**: ALL English content must be presented bilingually — English first, then Chinese translation in parentheses or on a new line.

**Why**: The child is a Chinese elementary student learning English. Pure English content is incomprehensible without Chinese support. The parent also needs Chinese to help check understanding.

**Implementation**:
- In adventure map JSON config: challenge names, topics, and conditions must all be bilingual
  ```json
  {"id": "E4A-1-1A", "name": "居住岛 Where do people live?", "topic": "U1 Where do people live? (人们住在哪里？) · 住所词汇 / Where do you live? 句型", "condition": "Master 8 home words (掌握8个住所单词), complete 3 Where do you live? dialogues (完成3组对话)", "exp": 10}
  ```
- In task cards: all English vocabulary, sentence patterns, and grammar explanations must have Chinese translations
- In knowledge notes: vocabulary tables must have 3 columns (English | Phonetics | Chinese); sentence patterns must show English + Chinese
- In HTML knowledge base: chapter card titles and descriptions must be bilingual
- In clear conditions: English first, Chinese in parentheses

**IMPORTANT — Task Card Structural Labels Must Be English-Only**:
The following structural elements in English task cards must NOT have Chinese translations:
- Stage headers (e.g., `Stage 1: Warm-Up (5 min)` — NOT `Stage 1: Warm-Up (5 min / 5分钟)`)
- EXP table stage labels (e.g., `Warm-Up (Stage 1)` — NOT `Warm-Up (Stage 1 / 热身)`)
- Cleared/通关 messages (e.g., `Vocabulary Sea · Stage 2 Cleared` — NOT `Vocabulary Sea · Stage 2 Cleared (词汇之海 · 第二关通关)`)
- Level/section headers must remain English-only

The bilingual rule applies to **learning content** (vocabulary, sentences, grammar explanations, quest descriptions, reward descriptions) — NOT to **structural UI labels** (Stage names, time labels, section headers). This keeps the card layout clean and reinforces the English immersion environment.

**Format examples**:
- Challenge name: `居住岛 Where do people live?`
- Topic: `U1 Where do people live? (人们住在哪里？) · Home vocabulary (住所词汇)`
- Condition: `Master 8 home words (掌握8个住所单词), complete 3 dialogues (完成3组对话)`
- Vocabulary table: `| city | /ˈsɪti/ | 城市 |`
- Stage header (English-only): `⚔️ Stage 1: Warm-Up · Chief Omega's Greeting (5 min)`

### Math (数学) — Standard Format

Math content follows the standard format (Chinese language, no special bilingual requirement). Challenge names use evocative 2-4 character names as defined in the adventure map guide.

### Science (科学) — Standard Format

Science content follows the standard format. If the child's school uses bilingual science textbooks, apply the English bilingual rule.

### Cambridge Exams (KET/PET/FCE) — Exam-Oriented Format

**Rule**: ALL content must be directly tied to real exam question types. No "exam meta-knowledge" (e.g., "What does KET stand for?") in task cards. Every exercise must be a real exam question type.

**Why**: The sole purpose of this knowledge base is to pass the exam. Meta-knowledge about the exam itself is noise that wastes study time.

**Implementation**:
- Task card exercises must mirror real exam format (e.g., Part 1 = 3-option multiple choice for signs/notices)
- Tag every exercise with `📋 模拟真题 Part X` to make it clear which exam part it simulates
- Knowledge notes must include real exam examples from official sample papers
- Adventure map challenges should map to exam Parts, not abstract topics
- CRA Concrete layer: use real-world language tasks (role-play speaking, card sorting for reading, real audio for listening) — NOT just reading sample papers
- Error categories: A(词汇)/B(语法)/C(策略)/D(技能) — see `references/learning_theory.md`
- Adaptive pacing: Part mastery gate (error rate ≤15% for 2 consecutive cards before advancing to next Part)

## Content Completeness Rules

Two rules ensure that generated content is self-sufficient for autonomous study without requiring the physical textbook.

### Rule 1: Chinese Lesson Reference (课文引用 · 版权边界)

> ⚠️ **版权边界**：教材课文通常受版权保护。本开源项目**不建议、不鼓励、不提供**复制或分发受版权课文全文。
> 正确做法：仅引用**课文名称、作者、单元/章节标题**等目录级信息；完整课文请用户使用自己合法购买的实体课本或官方授权渠道获取，不要在本项目产出中嵌入受版权原文。

**Problem**: The child does not have the physical textbook yet. Knowledge notes that only list lesson names, authors, and analysis are insufficient for navigation.

**Rule**: Every Chinese knowledge note (`notes/语文/`) SHOULD include a `## 课文索引` section that lists, for each lesson: **lesson title, author, and the corresponding textbook page / unit** — but **NOT** the full copyrighted text.

**Implementation**:
- After the "学习建议" section, add a `## 七、课文索引` section
- For each lesson, include: lesson number, title, author, and a note like "见实体课本第 X 页 / 官方授权电子课本"
- Use `---` horizontal rules between lessons
- Mark 略读课文 with `*` as in the textbook

**How to obtain lesson references (目录级，非原文)**:
1. List lesson names from the textbook table of contents only
2. Do NOT scrape or copy full lesson text from the web (copyright risk)
3. If the child needs the text, point them to their own physical textbook or an authorized digital edition

**Format**:
```markdown
## 七、课文索引（仅目录级信息，不含受版权原文）

> 仅列出课文名称与作者，完整课文请使用实体课本或官方授权电子课本查阅。

### 第1课：《观潮》
*作者：赵宗成、朱明元* — 见实体课本第 X 页

### 第2课：《走月亮》
*作者：吴然* — 见实体课本第 Y 页
```

**For English and Math**: This rule applies ONLY to Chinese (语文). English lessons are dialogues/vocabulary that are already included in the notes. Math has no "lesson text" concept.

### Rule 2: Task Card Answer Key (答案页)

**Problem**: Task cards include exercises (battles, practice problems) but no answer key. The child cannot self-check, and the parent cannot quickly verify correctness without working through every problem.

**Rule**: Every task card HTML MUST include an **Answer Key section** as the last page, after the Parent Zone and Ending. This section must be on a new page (for PDF print) and contain accurate answers to ALL exercises in the card.

**Implementation**:
- Add `<div class="answer-key" style="page-break-before: always;">` after the ending section
- Include a clear header: `📖 答案揭晓 / Answer Key`
- List every exercise from the card with its answer, grouped by Stage
- For Chinese: include correct answers for vocabulary, reading comprehension, and writing exercises
- For English: include correct translations, fill-in-the-blank answers, and dialogue completions
- For Math: include final numerical answers AND key solution steps (not just the number)
- Use a clean table or numbered list format
- Mark the section clearly so the parent knows to check it

**CSS for answer key** (add to task_card_template.html):
```css
.answer-key {
  page-break-before: always;
  background: #f0f8ff;
  border: 2px solid #2980b9;
  border-radius: 10px;
  padding: 16px 20px;
  margin-top: 10px;
}
.answer-key h2 {
  color: #2980b9;
  border-bottom: 2px solid #2980b9;
  padding-bottom: 6px;
  margin-bottom: 10px;
}
.answer-key .ak-stage {
  font-weight: bold;
  color: #1a5276;
  margin: 10px 0 4px 0;
  font-size: 13px;
}
.answer-key .ak-item {
  margin: 4px 0;
  font-size: 12px;
  padding-left: 16px;
}
.answer-key .ak-answer {
  color: #c0392b;
  font-weight: bold;
}
```

**Format example**:
```html
<div class="answer-key">
  <h2>📖 答案揭晓 / Answer Key</h2>
  <p style="font-size:11px;color:#666;">家长核对用 · 请在孩子完成后检查</p>
  
  <div class="ak-stage">Stage 2: Learn</div>
  <div class="ak-item">1. <span class="ak-answer">答案内容</span></div>
  
  <div class="ak-stage">Stage 3: Battle</div>
  <div class="ak-item">1. <span class="ak-answer">答案内容</span></div>
</div>
```

**Important**: The answer key must contain ACCURATE answers. Do not use placeholder text. If you are unsure of an answer, work it out step by step before writing it.

### Rule 3: Chinese Task Card Lesson Reference (课文索引前置 · 版权边界)

> ⚠️ **版权边界**：与 Rule 1 一致，任务卡**不得嵌入受版权课文原文**。改用"课文索引"提示孩子去自己的课本查阅。

**Problem**: The child does not have the physical textbook. Task cards reference lessons by name, but the child cannot read the text while working through the card.

**Rule**: Every **Chinese** task card HTML MAY include a short **Lesson Reference bar** near the top (after the code bar), listing the lesson titles/authors and a pointer like "请翻到实体课本第 X 页阅读课文"。**Do NOT embed the full copyrighted text.**

**Implementation**:
- Place a compact lesson-reference bar AFTER the scroll header + card code bar, BEFORE the hero panel
- For each lesson, include: lesson number, title, author, and "见实体课本第 X 页"
- Use a readable font size (12px) with adequate line spacing (1.8)
- Add a clear header: `📖 课文索引（请先阅读实体课本）`
- Mark 略读课文 with `*` as in the textbook

**CSS for lesson text preface** (add to task_card_template.html):
```css
.lesson-preface {
  background: #fffde7;
  border: 2px solid #f9a825;
  border-radius: 10px;
  padding: 16px 20px;
  margin-top: 8px;
  page-break-after: always;
}
.lesson-preface h2 {
  color: #e65100;
  border-bottom: 2px solid #f9a825;
  padding-bottom: 6px;
  margin-bottom: 10px;
  font-size: 16px;
}
.lesson-preface .lp-lesson {
  margin: 12px 0;
  padding: 8px 0;
  border-bottom: 1px dashed #ccc;
}
.lesson-preface .lp-lesson:last-child {
  border-bottom: none;
}
.lesson-preface .lp-title {
  font-weight: bold;
  font-size: 13px;
  color: #33691e;
  margin-bottom: 4px;
}
.lesson-preface .lp-author {
  font-size: 11px;
  color: #888;
  font-style: italic;
  margin-bottom: 6px;
}
.lesson-preface .lp-content {
  font-size: 12px;
  line-height: 1.8;
  color: #333;
  text-indent: 2em;
}
.lesson-preface .lp-content p {
  margin: 6px 0;
}
```

**Format example**:
```html
<div class="lesson-preface">
  <h2>📖 课文原文（请先阅读）</h2>
  
  <div class="lp-lesson">
    <div class="lp-title">第5课：《一个豆荚里的五粒豆》</div>
    <div class="lp-author">作者：安徒生（丹麦）</div>
    <div class="lp-content">
      <p>有一个豆荚，里面有五粒豌豆……</p>
      <p>（全文）</p>
    </div>
  </div>
  
  <div class="lp-lesson">
    <div class="lp-title">第6课：《夜间飞行的秘密》</div>
    <div class="lp-author">科普说明文</div>
    <div class="lp-content">
      <p>清朗的夜空出现两个亮点……</p>
    </div>
  </div>
</div>
```

**For English and Math**: This rule applies ONLY to Chinese (语文). English dialogues and vocabulary are already embedded in the card content. Math has no "lesson text" concept.

**Relationship to Rule 1**: Rule 1 requires lesson texts in knowledge notes. Rule 3 requires lesson texts in task cards. The SAME text content is used in both places — do not search twice. When generating a task card, copy the text from the corresponding knowledge note's `## 课文原文` section.

## 错题集分析（Error Collection Analysis）

### Overview

When the user asks to analyze the 错题集 (error collection), scan the directory for answer sheets, perform visual analysis of the student's handwritten answers, and generate a structured diagnostic report. This is a recurring feature — each analysis session creates a **new, persistent record** file.

### Trigger

User says: "分析错题集" / "分析 H:\4年级\错题集" / "帮我看看错题" / "analyze error collection"

### Rules (MUST Follow)

1. **Always Create a New Record**: Every analysis session produces a new `.md` file in `{DATA_ROOT}/错题集/`. NEVER overwrite or modify existing analysis records. Each record is an immutable historical snapshot.
2. **Naming Convention**: `错题分析_{YYYY-MM-DD}_{学科}{卡号}.md`
   - Example: `错题分析_2026-07-05_英语E4A-1-1A.md`
   - If analyzing multiple cards in one session, use `错题分析_{YYYY-MM-DD}_综合.md`
3. **Preserve Original Files**: Answer images (.jpg, .jfif, .png) are NEVER modified, moved, or deleted. Only markdown analysis files are created.
4. **Skip Previously Analyzed Files**: If an analysis record already exists for a specific answer image+date combination, skip it (or note "previously analyzed") unless the user explicitly asks for re-analysis.

### Analysis Process

**Step 1: Scan the Directory**
- List all files in `{DATA_ROOT}/错题集/` (excluding `.md` analysis records)
- Identify answer images: `.jpg`, `.jfif`, `.png`, `.jpeg`
- Identify any companion files (e.g., audio recordings for English oral tests)

**Step 2: Read Each Answer Image**
- Use `Read` tool to visually inspect each answer sheet
- If the image format is `.jfif` (not natively supported), copy to `.jpg` first: `cp "错题集/xxx.jfif" "错题集/xxx.jpg"`
- Identify: subject, task card number, unit theme, and date (from filename or image content)

**Step 3: Cross-Reference with Answer Key**
- Locate the corresponding task card answer key (embedded in the task card HTML)
- For each exercise on the answer sheet, compare the student's handwritten answer with the correct answer
- Mark each item as: Correct ✅ / Error ❌ / Partial ⚠️ / Unclear ?

**Step 4: Diagnose and Categorize**
- For each error, classify the **error type**:
  - **Concept gap** (概念缺失): Student doesn't know the concept at all
  - **Transfer error** (迁移错误): Chinese language habits interfering (e.g., missing articles)
  - **Careless mistake** (粗心): Student knows it but made a slip
  - **Handwriting confusion** (书写混淆): Spelling/phonics confusion
  - **Incomplete answer** (不完整): Answer is partially correct
- For each error type, identify the **root cause** and **misconception**

**Step 5: Generate Correctness Statistics**
- Per exercise type: % correct
- Overall score / deductions
- Highlight strongest and weakest areas

**Step 6: Write Remedial Plan**
- Targeted exercises for each weakness
- Spaced repetition schedule (D+1, D+3, D+7) for re-testing
- Suggested booster tasks from the knowledge base

**Step 7: Save Analysis Report**
- Write the report to `{DATA_ROOT}/错题集/错题分析_{YYYY-MM-DD}_{学科}{卡号}.md`
- Include a follow-up checklist at the bottom

### Analysis Report Template

```markdown
# 错题分析报告

| 字段 | 内容 |
|------|------|
| **分析日期** | YYYY-MM-DD |
| **学科** | {学科} |
| **任务卡编号** | {卡号} |
| **单元主题** | {主题} |
| **答题图片** | {图片文件名} |
| **整体得分** | {扣分情况} |

---

## 错误明细

### 1. ⚠️ {错误分类}（{题型}）— 扣{分数}分

| 题目 | 学生答案 | 正确写法 | 错误原因 |
|------|----------|----------|----------|
| ... | ... | ... | ... |

---

## 正确率统计

| 题型 | 结果 | 说明 |
|------|------|------|
| ... | ... | ... |

---

## 薄弱点诊断

| 薄弱领域 | 严重程度 | 优先级 |
|----------|----------|--------|
| ... | ⭐⭐⭐ 高 / ⭐⭐ 中 / ⭐ 低 | P0 / P1 / P2 |

---

## 核心问题根因

> {用通俗语言解释为什么会犯这个错误}

---

## 针对性补救方案

### Day 1：{主题}
- {具体练习}

### Day 2：{主题}
- {具体练习}

---

## 后续追踪

- [ ] Day 1-3 补救方案完成
- [ ] 重做后正确率 ≥ 90%
- [ ] 下次同类任务卡答题时重点观察
```

### Cross-Subject Analysis

When the user asks for cross-subject analysis (e.g., "分析所有错题" / "综合薄弱分析"):

1. Analyze all answer images in the directory
2. Group errors by subject and by error type
3. Identify cross-subject patterns (e.g., "careless across all subjects" suggests a focus/habit issue, not a knowledge gap)
4. Generate a consolidated `错题分析_{YYYY-MM-DD}_综合.md` report
5. Always also generate per-card individual reports if not already done

### Integration with Spaced Repetition

After generating an analysis report, automatically update the spaced repetition schedule:
- Errors become D+1 review targets (next day's task card)
- If the user provides feedback that the error was resolved, schedule D+3 and D+7 re-checks
- Use `scripts/spaced_repetition.py` to track error review schedules

### File Organization

Expected directory structure:
```
{DATA_ROOT}/错题集/
├── 英语1-1A答题.jfif              # Original answer image (NEVER modified)
├── 英语1-1A答题.jpg               # Temp copy for reading (can be deleted after analysis)
├── 错题分析_2026-07-05_英语E4A-1-1A.md   # Analysis record (one per session)
├── 错题分析_2026-07-12_综合.md           # Cross-subject consolidated report
└── ...
```

---

## Efficiency Guardrails (Cost Optimization)

These guardrails prevent the most common sources of wasted effort (token/credit consumption). They are derived from real project retrospectives where ~40% of effort was wasted on avoidable rework. ALL guardrails MUST be followed.

### Guardrail 1: Confirm Before Build (saves ~40% on wrong-version rebuilds)

**Problem**: Starting content generation before confirming textbook version leads to massive rebuilds (e.g., 52 notes regenerated when math switched from PEP to BSD).

**Rule**: BEFORE any content generation (Phase 2+), use `AskUserQuestion` to confirm ALL of:
- Textbook publisher/edition for EACH subject (do not assume — "人教版" colloquially refers to multiple publishers; clarify PEP vs BSD vs SUEP)
- Grade range (e.g., G4-G6, not just "G4" which may later expand)
- Subject scope (e.g., math + Chinese + English, not just math which may later expand)

**Enforcement**: If any of the above is unclear after the user's initial message, ask via `AskUserQuestion` before proceeding to Phase 0. Do NOT start generating notes, concepts, or HTML until the user confirms.
The **exact textbook (contentId) is confirmed DURING Phase 0**: run `fetch_textbook.py search`, inspect each candidate's `分类路径`, and only `fetch` the precise contentId. For ambiguous subjects (esp. 语文 统编版 六三/五四 学制、2016版/2024新课标版) use `AskUserQuestion` to let the user pick the exact book — never assume the first search hit is correct, and never use `fetch-query` to silently grab the first match.

### Guardrail 2: Define Full Scope Upfront (saves ~8% on scope-creep rebuilds)

**Problem**: Incremental scope expansion (G4 only → later add G5-G6; math only → later add Chinese+English) forces HTML knowledge bases and adventure maps to be regenerated from scratch.

**Rule**: In the FIRST interaction, explicitly propose the full scope and ask the user to confirm:
> "This plan will cover G4-G6, 3 subjects (math/Chinese/English), 6 textbooks. Total ~162 chapters. Confirm before I start?"

**Enforcement**: If the user only mentions one subject or grade, proactively ask: "Do you also want to include other subjects/grades? It's more efficient to build them together."

### Guardrail 3: Sample-First, Then Batch (saves ~5% on format iteration)

**Problem**: Generating 50+ task cards in a format the user later rejects wastes all effort. Real history: 3 iterations (plain text → game version → SVG illustrated) before settling on the final format.

**Rule**: 
- For task cards: generate ONE sample card first, present it, get explicit user approval on format (layout, SVG style, RPG elements), THEN batch generate the rest
- For knowledge notes: generate ONE chapter note first as a quality template, verify it meets standards, THEN spawn parallel subagents for the remaining chapters
- Default format: SVG-illustrated RPG quest-scroll style (pure text was rejected by actual users)

**Enforcement**: Never batch-generate more than 1 card/note without a user-approved sample.

### Guardrail 4: Script + Parallel Agents (saves ~10% via automation)

**Problem**: Hand-writing HTML/MD for 162 chapters manually consumes excessive tokens.

**Rule**:
- ALWAYS use the Python generator scripts (`gen_*.py`) for structured output — never hand-write HTML/MD for more than 1-2 items
- For 20+ chapters of notes: spawn subagents in parallel (one agent per grade-semester or per 5-10 chapters)
- Reuse JSON configs across regenerations — changing a subject only requires a new config, not new scripts
- Each subagent receives the approved sample note as a template to ensure consistency

### Guardrail 5: Clean Up Obsolete Files Immediately (saves ~3% on confusion/rework)

**Problem**: Old files left in place after regeneration cause confusion — the AI may accidentally read/reference stale content, and the user sees duplicate files.

**Rule**: When regenerating due to version/scope change:
1. Generate new files first
2. Verify new files are correct (spot-check 1-2)
3. Delete old files IMMEDIATELY (old notes, old concepts, old HTML, old maps)
4. Never leave both old and new versions coexisting

**Enforcement**: After any rebuild, list all replaced files and confirm deletion.

### Guardrail 6: Cache Search Results (saves ~2% on repeated web searches)

**Problem**: Repeatedly searching the same curriculum data wastes tokens, and some sources (e.g., dzkbw.com) return 403 errors requiring retries.

**Rule**:
- Store ALL verified curriculum data in `references/curriculum_data.md` — this is the first place to check before any web search
- If WebSearch returns 403 on one source, immediately switch to alternative sources (sohu.com, baidu wenku, haoduoyun.cc, quark docs) rather than retrying
- Cross-reference 2+ sources for accuracy, but cache the final result — never re-search the same textbook next session
- Mark uncertain data with `[inferred - verify]` so future runs know to verify but don't re-search from scratch

### Guardrail 7: Verify raw/ and Subagent Output Counts (prevents silent Phase-0 skip & missing chapters)

**Problem (observed in production)**:
- The HTML generator does NOT historically check `raw/` — it only checked `understanding_map.yaml`. An agent that skipped Phase 0 (raw empty) could still produce a "looks-fine" knowledge base; the gap only surfaced when the user inspected `raw/`. This is a **silent regression**, not an error.
- Parallel subagents (Agent tool) can silently produce NO files for some chapters (tool/network hiccups). The main agent then proceeds, and 6–7 of 17 chapters silently have no notes/concepts. No error is raised.

**Rule**:
- **Before Phase 3 HTML gen**: confirm `raw/{subject}/` contains the official textbook PDF (or chapter `.md`). If empty, stop and run Phase 0 first. This is now also enforced by `gen_knowledge_html.py` (exits code 2 if `raw/{subject}` empty) — treat that exit as a HARD stop, never a warning.
- **After dispatching parallel subagents** (Phase 2 note/concept generation): ALWAYS verify output counts before moving on:
  1. `ls notes/{subject}/` — count `.md`; must equal expected chapter count (e.g., 17 for G5 数学 人教版 上+下册).
  2. `ls meta/concepts/` — count `.yaml`; must match.
  3. Any missing chapter → re-dispatch a subagent for exactly those missing units. Do NOT silently continue.
- **Note-format contract**: each note MUST contain `## 知识点` and `## 常见误区` as flat H2 bullet blocks (see Phase 2 Step 2 hard-constraint). A `###` inside those blocks silently drops following bullets.

**Enforcement**: After parallel subagent dispatch, list `notes/` and `meta/concepts/` and compare counts; re-dispatch missing. If `gen_knowledge_html.py` prints `[WARN] 以下章节...未抽取到知识点` or exits 2, fix notes/raw before delivering.

### Guardrail Summary Table

| # | Guardrail | Savings | Enforcement Point |
|---|-----------|---------|-------------------|
| 1 | Confirm Before Build | ~40% | Before Phase 0 |
| 2 | Define Full Scope Upfront | ~8% | Phase 1 |
| 3 | Sample-First, Then Batch | ~5% | Phase 2 & Phase 5 |
| 4 | Script + Parallel Agents | ~10% | Phase 2 & Phase 5 |
| 5 | Clean Up Obsolete Files | ~3% | After any rebuild |
| 6 | Cache Search Results | ~2% | Phase 0 |
| 7 | Verify raw/ & Subagent Counts | ~5% (silent rework) | Phase 0 & Phase 2 |
| **Total** | | **~73% waste eliminated** | |

## Workflow

### Phase 0: Curriculum Acquisition（下载正确课程原文 — 本 skill 第一要素，不可跳过）

> **这是整个 skill 的第一要素**：先拿到「对的课程原文」，才能建立素材 wiki（Phase 2），进而按认知理论生成课程（Phase 3+）。
> **`references/curriculum_data.md` 仅用于交叉核对单元数，绝不能作为「课程原文」的替代品**——有目录结构 ≠ 有课本。没有真实课本，`raw/{subject}/` 为空，Phase 2 会被脚本前置关卡拒绝（退出码 2），也不会产出带知识成熟度层（L0-L4）的知识库。

**⚠️ 版本歧义是第一风险，必须消歧义后才能下载**：
平台同一学科/年级常有**多本**课本（如 语文 统编版 同时存在 **六三制 / 五四制** 与 **2016 版 / 2024 新课标版**）。
**严禁用 `fetch-query "…" 取第一本` 静默下载**——它会下错书（违反 Guardrail 1「先确认再建」）。
正确流程：**`search` → 看每本的「分类路径」辨别学制/版本 → `fetch <contentId>` 精确下载**。

**正确流程（每学科必走）**：
```bash
# 1) 检索平台课本：列出候选 + 每本「分类路径」(path) + contentId
python scripts/fetch_textbook.py search "语文 二年级"
# 2) 在输出里按「分类路径」辨别 学制/版本/上下册，挑出正确 contentId（见下方「如何辨别对的课本」）
# 3) 按精确 contentId 下载 → raw/{subject}/{书名}.pdf + {书名}.manifest.json
python scripts/fetch_textbook.py fetch <contentId> --subject 语文
```

**如何辨别「对的课本」**（同时看 `search` 输出的**标题**与**分类路径**）：
- **语文 统编版（歧义集中在学制）**：`search "语文 二年级"` 会同时返回六三制与「(五•四学制)」多本。
  - **学制（首要区分点）**：标题或路径含「(五•四学制)」的是**五四制**；无此标记即**六三制**。用户未说明时**默认六三制**（全国绝大多数地区，含深圳南山），并在确认时向用户点明学制。
  - **版本年份**：标题含「根据2022年版课程标准修订」即现行新课标版；个别学科/年级平台可能同时挂旧版，认准「2022课标修订/新课标版」即可（二年级语文目前平台全为 2022 课标修订版）。
- **上下册 / 年级**：严格匹配用户需求（路径里的「二年级」「上册·下册」）。
- 若多本都满足、仍无法判定 → 用 `AskUserQuestion` 把候选「标题 + 分类路径」列给用户选（守 Guardrail 1），**绝不猜**。

**推荐入口（仍需先拿到正确 contentId）**：
```bash
# run_pipeline 把 下载→analyze→gen 串成一条命令；但对歧义学科（尤其语文），
# 必须先 search 拿 contentId，再用 --content-id 精确下载。
# 仅给 --query 而让它取第一本同样会下错书——所以一律用 --content-id。
python scripts/run_pipeline.py --subject 语文 --content-id <id>
```

**下载产物与落点**：`raw/{subject}/{书名}.pdf` + `{书名}.manifest.json`（含**章节→页码映射**，供 Phase 2 wiki 引擎 精确定位原文）。默认落到**工作区根目录**的 `raw/`（不在 skill 目录内），可用 `--raw-root` 覆盖。`raw/` 已被 `.gitignore` 忽略，课本不入库；每学科目录含 `SOURCE_NOTICE.txt` 版权声明。

**缓存与刷新（关键）**：`raw/` 是持久本地缓存，跨次复用。`fetch` 默认**幂等**（PDF 已存在则跳过，仅补全 manifest）；`--refresh` 强制拉平台当前版本。需最新版时先 `search` 确认最当前的 contentId 再 `fetch --refresh`（不同版本常是不同 contentId，`fetch-query` 取第一本未必最新）。

**何时转方法 B（仅目录级，不下载全文）**：仅当平台确实无该书（`search` 无结果）才用 WebSearch 取章节列表写入 `raw/{subject}/{...}.md`；这是**兜底，不是默认路径**。

See `references/curriculum_acquisition.md` for the full acquisition workflow, search queries, and verification checklist.

### Phase 1: Define Project Scope

**Step 1: Pre-Flight Confirmation (MANDATORY — Guardrail 1 & 2)**

Before any content generation, confirm with the user via `AskUserQuestion`:

| Confirmation Item | Question | Options Example |
|-------------------|----------|-----------------|
| Subject(s) | Which subjects to include? | Math only / Math+Chinese / All 3 |
| Grade range | Which grade range? | G4 only / G4-G5 / G4-G6 |
| Publisher per subject | Which textbook edition for each subject? | BSD / PEP / SUEP (per subject) |
| Scope summary | "This plan covers {N} subjects × {M} grades = ~{X} chapters. Confirm?" | Confirm / Adjust |

CRITICAL: Do NOT proceed to Phase 2 until the user explicitly confirms. If the user's initial message already specifies all of the above clearly, skip the question but state the scope summary and proceed.

**Step 2: Gather Additional Context**

Gather from user:
- Study period: e.g., 8-week summer break
- Daily time budget: e.g., 1 hour
- Child profile: age, current level, attitude toward the subject
- Project framing: choose a PBL driving question (see `references/pbl_framework.md`)

Refer to `references/curriculum_data.md` for known publisher structures.

### Phase 2: Build Knowledge Base (Wiki Engine Integration)

Construct a deep knowledge base using the built-in wiki engine (knowledge-maturity). This is the infrastructure layer that feeds all downstream outputs.

**⚠️ Prerequisite（强制前置 — 修复"Phase 2 被静默跳过"的问题）**:
- 进入本阶段前，`raw/{subject}/` **必须已存在官方课本 PDF（或章节文本）**。Phase 1 确认版本后，应先用 `fetch_textbook.py`（方法 A）拉取；`raw/{subject}/{书名}.manifest.json`（位于**工作区根目录**的 `raw/`，非 skill 目录内）提供的**章节→页码映射**正是 wiki 引擎 精确定位原文的依据。
- 若 `raw/{subject}/` 为空（无 PDF、无文本），Phase 2 **必须由脚本中止并显式报错（退出码 2）**，**绝不可静默跳过**直接去生成下游可见产物（任务卡/地图），否则产物会缺知识成熟度层（L0-L4）。**此前置已由脚本固化**：`km.py analyze` / `analyze_directory.py` 在空目录上会直接报错退出并提示先跑 Phase 0，不再依赖 agent 记忆。
- `km.py` 依赖 `pyyaml`（见仓库根 `requirements.txt`）。运行前确认已安装；缺依赖应直接报错，而非跳过本阶段。
- **下游依赖链校验**：Phase 3-7 生成 HTML 知识库成熟度徽章、闯关地图解锁逻辑、任务卡复习项、间隔重复排程，全部依赖本阶段产出的 `meta/understanding_map.yaml`。若该校验文件缺失，Phase 3+ 视为未就绪，应回退到本阶段。其中 **Phase 5 已通过 `plan_daily.py` 脚本结构性消费本产物（知识库→任务卡 的耦合被固化），不再依赖 agent 记忆**——见 Phase 5。

**Step 1: Initialize Wiki Engine**
```bash
python scripts/wiki/km.py init --data-root "{DATA_ROOT}"
```

**Step 2: Generate Knowledge Notes**

**Guardrail 3 (Sample-First):** Generate ONE chapter note first as a quality template. Present it (or at minimum verify it internally) before spawning parallel agents. This prevents 50+ notes being generated in the wrong format.

For each chapter, generate a detailed note at `{DATA_ROOT}/notes/{subject}/G{grade}S{semester}/{chapter_id}_{title}.md`. Each note must include:
- Concept definition (simple terms)
- Key knowledge points (bullet list)
- CRA breakdown (Concrete example, Representational drawing, Abstract formula)
- Common misconceptions
- Practice examples (2-3 worked problems)
  - Connection to prior knowledge

> **💡 落盘路径（已由 `km note` 自动对齐）**：`analyze` 建好单元概念后，直接 `python scripts/wiki/km.py note <单元概念名>`（如 `km note 1_第一单元阅读`）即可在 `notes/<subject>/G<grade>S<sem>/<N>_单元.md` 生成笔记骨架——路径与下面格式约束完全一致，LLM 只需往里填内容，无需手动建目录/命名。骨架模板已预置 `## 知识点 / ## 常见误区 / ## 课文` 三段（与下方抽取器对齐）。

> **⚠️ 笔记格式硬约束（决定 HTML 知识库能否抽到内容 — 这是上一轮"空卡片"回归的直接成因）**：每篇笔记必须包含且只能是**平铺**结构的两个 H2 块：
> - `## 知识点` —— 下面**直接跟** `- 要点` 平铺列表（不要用 `### 子标题`；抽取器 `gen_knowledge_html.py` 遇到块内首个 `###` 即停止，后续要点会整段丢失）。
> - `## 常见误区` —— 同样平铺 `- 误区` 列表。
> 同篇可含 `## 概念定义` / `## CRA拆解` / `## 练习` / `## 关联旧知` 等其它 H2 块（不影响抽取），但**知识点与误区必须平铺**。如需分组，用嵌套 `-` 列表而非 `###`。生成后务必跑一次 `gen_knowledge_html.py` 确认**无 `[WARN] 以下章节未抽取到知识点`** 输出，再交付。

For large curricula (20+ chapters), use subagents to generate notes in parallel — one agent per grade-semester or per 5-10 chapters. Each subagent must receive the approved sample note as a template **AND the format hard-constraint block above**, so every chapter note follows the flat `## 知识点` / `## 常见误区` structure.

**Step 3: Generate Concept YAML Indexes**

> **已自动化（无需手动建单元概念）**：`km.py analyze` 在 `analyze` 阶段会读取教材 `manifest.json` 的**顶层单元章节**，为每个单元自动建一个概念 YAML（命名 `<chapter_id>_<title_slug>`，含 `subject/grade/semester` 元数据、`notes_ref` 预留）。首用者跑完 `analyze` 即已拥有完整单元概念，无需像旧版那样手动逐个建。

仅在需要为某个具体知识点**额外**拆概念时，才手动建 `meta/concepts/<name>.yaml`（maturity=L0、sources、notes_ref）。

**Step 4: Run Wiki Analysis**
```bash
python scripts/wiki/km.py analyze "{DATA_ROOT}/raw/{subject}" --data-root "{DATA_ROOT}" --subject 语文 --grade 2 --semester 1
python scripts/wiki/km.py map --export --data-root "{DATA_ROOT}"
python scripts/wiki/km.py gaps --data-root "{DATA_ROOT}"
```

> `--subject/--grade/--semester` 让 `analyze` 能按单元拆概念并把笔记落到正确路径 `notes/<subject>/G<grade>S<sem>/<N>_单元.md`；`run_pipeline` 会自动透传这些参数。若省略，analyze 会尝试从 manifest 文件名 best-effort 推导。

This generates:
- `meta/understanding_map.yaml` — concept topology with maturity levels
- `meta/knowledge_gaps.yaml` — gap tracking (unreviewed, stale, explicit)

**Step 5: Generate HTML Knowledge Base**

⚠️ **此步由 `scripts/gen_knowledge_html.py` 脚本强制完成，agent 不得自行编写 HTML 生成器（含不得手搓 JSON config 再渲染）。**
该脚本直接消费 Phase 2（wiki 引擎）的真实产物，是 **Phase 0→2→3 顺序的结构性锁**：

- 前置门禁（**两道，已固化，修复"raw 为空却静默产出知识库"的回归**）：
1. **先查 `raw/{subject}/` 是否含官方课本 PDF 或章节文本**；**若为空则直接报错退出（退出码 2）**，并提示先跑 Phase 0（方法 A/B）。这是这次新增的门禁——旧版只查 understanding_map，导致跳过 Phase 0 也能"看似正常"产出知识库。
2. 再查 `meta/understanding_map.yaml`（概念成熟度 L0–L4 权威值）；**文件缺失同样报错退出（退出码 2）**。
两道门禁（均已固化、退出码 2）物理上强制「先 Phase 0 下载 raw → Phase 2 `km.py analyze` 建索引」之后，才能产出知识库 HTML。除此之外，脚本会对「空卡片」（某章所有概念都未抽到知识点/误区，通常是笔记格式错误）打印 **`[WARN]` 可见告警**——`[WARN]` **不会**自动阻断构建（HTML 仍会生成），但它是交付前**必须人工核查**的信号：空卡片几乎必是 `## 知识点`/`## 误区` 块格式不对（如混入 `###` 子标题导致抽取中断），应在交付前修复并重跑，不得忽视。
- 读取 `meta/concepts/*.yaml` 的 `notes_ref`，再从 `notes/{subject}/G{grade}S{sem}/{chapter}_{title}.md` 抽取每章的**知识点**与**常见误区**（章节/年级/学期从笔记路径解析）。
- 按 (学科, 年级, 学期, 章节) 归组，渲染**单文件交互式 HTML**（内联 CSS/JS，可离线打开）：
  - 学科 / 年级 / 学期 切换标签
  - 章节卡片 `<details>` **可展开**看该章知识点与误区
  - **语文含目录级课文索引**（仅 课文名/作者/页码，不含受版权原文）
  - 成熟度徽章**可点击**弹出 L0→L4 rubric 与当前层级（追踪认知进度）
  - 统计栏（知识章节 / 知识点 / 概念索引 / 已掌握 L3+）

```bash
# 必需：wiki 引擎 的 DATA_ROOT；可选 --subject 指定默认学科、--title/--publisher/--publisher-tag
python scripts/gen_knowledge_html.py --data-root <DATA_ROOT> --subject 数学 --output knowledge_base.html
```

脚本接口与数据契约见文件头 docstring。参考布局：`assets/knowledge_base_template.html`。
完整数据流见图 `references/llm_wiki_integration.md`。

**Guardrail 5 (Cleanup):** If this is a rebuild due to version/scope change, delete all old notes, concepts, and HTML files immediately after verifying the new ones are correct. Never leave old and new versions coexisting.

### Phase 3: Generate PBL Project Plan

Frame the study period as a project-based learning experience. Use `references/pbl_framework.md` to:

1. Define a driving question for each subject (e.g., "设计一座城堡需要什么数学知识？")
2. Define a tangible deliverable (e.g., 城堡设计图+预算表)
3. Map chapters to project milestones
4. Set up weekly rhythm: Mon-Fri task cards, Saturday project practice, Sunday review
5. Create assessment rubric (knowledge use, accuracy, creativity, presentation)

Write the project plan to `{DATA_ROOT}/项目计划_{subject}_{period}.md`.

### Phase 4: Generate Adventure Map

Create a gamified adventure map (Markdown -> PDF) using `scripts/gen_adventure_map.py`. The map structures the entire curriculum into:
- **Worlds**: One per grade level (e.g., World 1 = Grade 4)
- **Stages**: Groups of 3-4 chapters, aligned with PBL milestones
- **Challenges**: Individual chapters, each with a themed name, clear objectives, and EXP reward
- **Boss fights**: End-of-semester comprehensive tests (30-50 EXP) = PBL milestone reviews

The script accepts a JSON config mapping chapters to adventure stages. See `references/adventure_map_guide.md` for naming conventions and structure rules.

### Phase 5: Generate Daily Task Cards

This is the core daily deliverable. Each day, generate an SVG-illustrated HTML task card that the parent prints as PDF for the child.

**⚠️ 知识库→任务卡 的耦合由脚本保证（不可由 agent 凭记忆编写）**：
任务卡的知识性内容（今日新概念、技能点、复习项）必须来自 Phase 2 的
`understanding_map.yaml` / concept YAML / notes，而非 agent 即兴编写。
一律先用 `plan_daily.py` 生成 config，再交给 `gen_task_card.py` 渲染：

```bash
# 读 understanding_map + concept YAML + notes + knowledge_gaps + learning_log
# 自动算出当日 config：skills 来自 key_points，monsters 来自笔记练习例题，
# reviews 来自间隔重复(D-1/D-3/D-7) + 未闭合知识缺口
python scripts/plan_daily.py --data-root "{DATA_ROOT}" --date 2026-08-02 \
    --day-number 1 --week-number 1 --world-name "世界1·数字大陆" \
    --output task_card_config.json
python scripts/gen_task_card.py --config task_card_config.json --output task_card.html
```

- `plan_daily.py` 缺失 `understanding_map.yaml` 会**直接报错退出**，绝不会产出"脱钩"任务卡（与 Phase 2 前置关卡呼应）。
- agent 只负责**风格化润色**（欢迎语、怪物命名、SVG 造型），**不得重写 skills / monsters / reviews 的知识性内容**——那些已锚定到知识库，改写会破坏成熟度追踪的一致性。
- 进阶：若需按学科选概念，加 `--subject 数学`（按 concept YAML 的 `domain` 字段过滤）。

**Guardrail 3 (Sample-First):** For the FIRST task card of a new project, generate it, present to user, and get explicit approval on format (SVG style, RPG layout, color scheme) before generating subsequent cards. Default format: SVG-illustrated RPG quest-scroll style.

The card uses RPG quest-scroll aesthetics: parchment background, hero avatar SVG, monster SVGs, treasure chest SVGs, EXP progress bar, skill badges. See `references/svg_library.md` for the SVG snippet catalog and `assets/task_card_template.html` for the full CSS template.

Convert to PDF using `scripts/convert_to_pdf.py` (Edge headless mode).

### Phase 6: Generate Reward Shop

Use `scripts/gen_reward_shop.py` to create a reward shop document (MD -> PDF) with:
- EXP earning rules (daily tasks, combos, boss fights, Feynman teaching, PBL deliverable scores)
- Virtual rewards: level titles (Lv1-Lv6), achievement badges (10 types)
- Physical rewards: small (50 EXP), medium (150), large (300), super (500), ultimate (clear all)
- Parent privilege rewards (no EXP cost)
- EXP recording table
- Penalty rules (used sparingly)

### Phase 7: Generate Project Management Handbook

Use `scripts/gen_project_handbook.py` to create a parent-facing handbook (MD -> PDF) with:
- Project overview table (includes PBL driving question and deliverable)
- Daily/weekly/Boss parent reporting templates
- AI management responsibilities
- Spaced repetition schedule rules
- PBL milestone tracker (aligned with adventure map stages)
- Exception handling playbook
- Communication templates

### Phase 8: Daily Operation

Each day during the study period:
1. Calculate spaced repetition: use `scripts/spaced_repetition.py` to compute D-1/D-3/D-7 review items based on the learning log
2. 生成当日任务卡：`plan_daily.py` 产出 config → `gen_task_card.py` 渲染（见 Phase 5，脚本保证耦合）
3. Convert to PDF via `scripts/convert_to_pdf.py`
4. Present the PDF for the parent to print

Each evening:
1. Parent sends brief feedback (completed chapter, self-rating A/B/C/D, error count, questions)
2. Update the learning log
3. Promote concept maturity via `km.py promote` if child demonstrates understanding
4. Adjust next day's plan if needed (accelerate/decelerate/remediate)

Saturday (PBL project day):
1. Generate a "project practice card" with deliverable-focused activities
2. Child applies this week's knowledge to the project deliverable
3. Parent provides materials and guidance as needed

Sunday (review day):
1. Collect week's error data
2. Generate weekly analysis report (see **错题集分析** section above — save to `{DATA_ROOT}/错题集/错题分析_{date}_综合.md`)
3. Score Saturday's project deliverable using PBL rubric
4. Award PBL bonus EXP
5. Adjust next week's schedule
6. Update spaced repetition with error targets (D+1, D+3, D+7)

## Key Design Decisions

- **Wiki engine as infrastructure**: The built-in wiki engine provides the knowledge backbone (notes, concepts, maturity, gaps). ai-study-hero provides the presentation and gamification layer on top.
- **PBL as purpose**: Every study period has a driving question and tangible deliverable. Chapters are not learned in isolation — they serve the project.
- **HTML over PDF-native**: All visual outputs are HTML first, then converted to PDF via Edge headless. This allows interactive elements (knowledge base) and easy styling (task cards).
- **SVG over raster images**: All illustrations are inline SVG. No external image dependencies, no broken links, scales perfectly for print.
- **Python generators over manual HTML**: Every output type has a dedicated Python generator (never hand-write HTML/MD for more than 1-2 items). Task cards consume a JSON config produced by `plan_daily.py`; the knowledge base consumes wiki-engine data directly (`understanding_map.yaml` + `notes/`). This ensures consistency and reusability across subjects and grades, and keeps the workflow order enforced by the scripts rather than by memory.
- **Single-file HTML**: Knowledge bases are self-contained (no external CSS/JS). Easy to share, open offline, and archive.
- **Maturity levels (L0-L4)**: Every concept starts at L0 (unknown). Child/parent manually upgrades via `km.py promote` after learning. The system never auto-promotes - human judgment drives mastery assessment.
- **Efficiency guardrails**: 6 cost-optimization rules (confirm before build, full scope upfront, sample-first, script+parallel, cleanup, cache) are embedded in the workflow to prevent ~40% wasted effort.

## File Structure

```
ai-study-hero/
├── SKILL.md                              # This file
├── scripts/
│   ├── run_pipeline.py                   # 顶层编排器：fetch→analyze→gen 一键串联 + 空 raw 自动 bootstrap（建库规范入口）
│   ├── gen_knowledge_html.py             # HTML 知识库生成器：读 understanding_map+notes 渲染单文件交互 HTML（缺 understanding_map 报错；固化 Phase 0→2→3 顺序）
│   ├── gen_adventure_map.py              # Gamified adventure map generator
│   ├── gen_task_card.py                  # SVG task card generator
│   ├── gen_reward_shop.py                # Reward shop template generator
│   ├── gen_project_handbook.py           # Project management handbook generator
│   ├── convert_to_pdf.py                 # MD/HTML -> PDF (Edge headless)
│   ├── spaced_repetition.py              # Spaced repetition calculator (D-1/D-3/D-7)
│   └── plan_daily.py                     # 每日任务卡规划器：从 understanding_map 算出 config（固化 知识库→任务卡 耦合）
├── references/
│   ├── learning_theory.md                # Full educational theory reference
│   ├── curriculum_data.md                # Known publisher chapter structures
│   ├── curriculum_acquisition.md         # Curriculum search & verification workflow
│   ├── llm_wiki_integration.md           # LLM Wiki skill integration guide
│   ├── pbl_framework.md                  # Project-based learning framework
│   ├── svg_library.md                    # SVG snippet catalog
│   ├── adventure_map_guide.md            # Adventure map naming and structure rules
│   └── usage_guide.md                    # End-user usage guide (5 scenarios)
└── assets/
    ├── task_card_template.html           # Full CSS template for task cards
    └── knowledge_base_template.html      # Full CSS template for knowledge bases
```

## External Skill Dependencies

- **Wiki engine (knowledge-maturity)**: 内置 wiki 引擎 `scripts/wiki/`（随本仓库分发，无需额外安装）
  - CLI: `scripts/wiki/km.py` (init, analyze, note, promote, map, gaps, suggest, report)
  - Provides: knowledge notes, concept YAML, understanding map, knowledge gaps, maturity tracking
  - See `references/llm_wiki_integration.md` for full integration workflow

## Runtime Notes

- Python: 任意 Python 3.10+（大部分生成器用标准库即可）。使用知识成熟度引擎（`scripts/wiki/km.py`）与每日规划器（`scripts/plan_daily.py`）时需安装 `pyyaml`（见仓库根 `requirements.txt`）。`plan_daily.py` 读取 `understanding_map.yaml` / concept YAML，缺 pyyaml 会明确报错。
- PDF conversion: 可选。需 Microsoft Edge（路径可由环境变量 `EDGE_BIN` 指定，默认回退常见安装路径）；若不可用，可改用浏览器打印为 PDF 或 `weasyprint`。详见 `scripts/convert_to_pdf.py` 说明。
- All output files use UTF-8 encoding.
- File paths in scripts use raw strings (`r"..."`) for Windows compatibility.
- The scripts are designed to be self-contained: no pip install needed beyond the standard library.
- The wiki engine's `km.py` requires pyyaml (already installed in system Python).
