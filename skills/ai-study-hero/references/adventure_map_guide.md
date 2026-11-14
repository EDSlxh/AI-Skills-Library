# Adventure Map Design Guide

This document defines the naming conventions, structure rules, and design principles for gamified adventure maps.

## Structure Hierarchy

```
World (世界) > Stage (关卡区域) > Challenge (挑战) > Boss (Boss战)
```

### World (世界)
- One world per grade level
- Naming pattern: `世界N：{主题名}（{年级}）`
- Examples: `世界1：数字大陆（四年级）`, `世界2：分数王国（五年级）`
- World names should evoke the mathematical theme of that grade

### Stage (关卡区域)
- A Stage groups 3-6 chapters from the same semester
- Naming pattern: `Stage N：{主题名} ({学期} · 第X-Y单元)`
- Examples: `Stage 1：数的觉醒 (四上 · 第1-3单元)`
- Each Stage has a通关奖励 (clear reward): title + EXP

### Challenge (挑战)
- One challenge per chapter
- ID format: `{world}-{stage}{letter}` e.g., `1-1A`, `2-3B`, `4-1C`
- Each challenge has:
  - Themed name (e.g., `亿万星辰`, `线之峡谷`, `乘法引擎`)
  - Knowledge point description
  - Clear condition (specific, measurable)
  - EXP reward (10 for regular, 15 for advanced, 30-50 for Boss)

### Boss (Boss战)
- One Boss per semester (at the end of each Stage group)
- Boss is a comprehensive test covering all chapters in that semester
- Pass condition: 80%+ correct on a 5-20 question test
- EXP: 30 for regular Boss, 50 for final Boss
- The final Boss (end of all grades) gives 50 EXP and the ultimate title

## Naming Conventions

### Challenge Names
- 2-4 characters, evocative and thematic
- Use fantasy/adventure language: `星辰`, `峡谷`, `引擎`, `密室`, `试炼`, `深渊`, `迷宫`, `工坊`
- Connect to the concept:
  - **Math**: Large numbers -> `亿万星辰`; Lines/angles -> `线之峡谷`; Multiplication -> `乘法引擎`; Negative numbers -> `冰火之境`; Probability -> `命运骰子`
  - **Chinese**: 观潮 -> `钱塘观潮`; 提问策略 -> `提问探险`; 神话 -> `神话降临`; 田园 -> `田园牧歌`; 童话 -> `童话奇境`
  - **English**: Where do people live -> `居住岛`; How do we use numbers -> `数字王国`; How do things change -> `时光变迁`; How do people get along -> `和谐共处`

### Boss Names
- 4-6 characters, authoritative
- Pattern: `{theme}{title}` e.g., `数字大帝`, `图形领主`, `分数女王`, `立体之王`, `百分帝王`
- Final Boss: `传奇数学家` (math) / `语文大导师` (Chinese) / `英语交流大师` (English) with double fire emoji 🔥🔥
- Subject-specific patterns:
  - **Math**: `{concept}大帝/领主/女王/之王/帝王` — 数字大帝, 图形领主, 分数女王
  - **Chinese**: `文学{阶}守护者/领主` + final `语文大导师` — 文学初阶守护者, 文学进阶领主
  - **English**: `{theme}者/师` + final `英语交流大师` — 世界探索者, 生活叙述者, 日常表达者

### World Themes
Worlds map to grade levels for multi-grade subjects, or to content areas for single-grade subjects.

**Math (multi-grade, G4-G6)**:
- World 1 (Grade 4): `数字大陆` - Foundation of numbers
- World 2 (Grade 5): `分数王国` - Fractions and 3D shapes
- World 3 (Grade 6 Upper): `圆与百分` - Circles and percentages
- World 4 (Grade 6 Lower): `终极挑战` - Final culmination

**Chinese (single-grade, G4)**:
- World 1 (Grade 4): `文学大陆` - All of Grade 4 Chinese
  - Stages split by semester: 四上(Stage 1-2), 四下(Stage 3-4)

**English (single-grade, G4)**:
- World 1 (Grade 4): `英语大陆` - All of Grade 4 English
  - Stages split by Module: M1(Stage 1,3), M2(Stage 2,4)

## EXP System

### EXP Values
| Challenge Type | EXP |
|---------------|-----|
| Regular challenge | 10 |
| Advanced challenge (G6) | 15 |
| Stage clear bonus | 20-40 |
| Boss defeat | 30 |
| Final Boss defeat | 50 |
| Feynman teaching (per concept) | 20 |
| Error revenge (per problem) | 15 |

### Level System
Each subject has its own level/title system. See the "Subject-Specific Theming" section below for per-subject titles.

**Math (default)**:
| Level | Total EXP Needed | Title |
|-------|-----------------|-------|
| Lv1 | 0 | 数学新手 |
| Lv2 | 100 | 数字战士 |
| Lv3 | 300 | 计算高手 |
| Lv4 | 600 | 几何骑士 |
| Lv5 | 1000 | 代数法师 |
| Lv6 | 1310+ | 传奇数学家 |

### Achievement Badges
| Badge | Condition | EXP |
|-------|-----------|-----|
| First Battle | Complete first challenge | +5 |
| Triple Win | 3 consecutive perfect days | +20 |
| Speed Demon | Complete all tasks in 30 min | +15 |
| Comeback King | Successfully revenge 5 errors | +25 |
| Scholar | Complete an entire world | +50 |
| Sharpshooter | Perfect score on a Stage | +30 |
| Teacher | Explain 3 concepts to parent | +30 |
| Unbreakable | Pass Boss after failing | +40 |
| Flawless Week | Zero errors for a week | +50 |
| Legend | Complete all challenges | +100 |

## Clear Conditions

Clear conditions must be **specific and measurable**:

Good examples:
- `会读写亿以内的数，四舍五入` (can read/write numbers up to 100 million, round numbers)
- `笔算全对，3分钟5题` (all written calculations correct, 5 problems in 3 minutes)
- `5条运算律，简便计算5题` (5 arithmetic laws, 5 shortcut calculation problems)
- `综合测试80分以上` (comprehensive test 80%+)

Bad examples:
- `理解大数` (too vague)
- `会做乘法` (not measurable)
- `掌握概念` (no clear criteria)

## Map Output Format

The adventure map is generated as Markdown, then converted to PDF. Structure:

```markdown
# {Subject}大冒险 · 闯关地图（{Publisher}版）

> 勇者，欢迎来到{subject}大陆！
> {N}个世界 · {M}个Stage · {X}个挑战 · {B}个Boss
> 打通全部关卡，你将成为"传奇{subject}家"！

---

## 世界1：{WorldName}（{Grade}）

> {World description - 2-3 sentences setting the scene}

### Stage 1：{StageName} ({Semester} · 第X-Y单元)

| 挑战 | 关卡名 | 知识点 | 通关条件 | EXP |
|------|--------|--------|----------|-----|
| 1-1A | {Name} | {Topic} | {Condition} | 10 |
| 1-1B | {Name} | {Topic} | {Condition} | 10 |

通关奖励：解锁「{Title}」称号 + {EXP} EXP

---

### Stage 2：...

## EXP 总览

| 世界 | 挑战数 | EXP合计 | Boss |
|------|--------|---------|------|
| ... | ... | ... | ... |
| **合计** | **{N}** | **{Total}** | **{B}个Boss** |

## 称号一览

| 称号 | 获取条件 |
|------|----------|
| ... | ... |
```

## Subject-Specific Theming

### Math (数学)
- **World names**: 数字大陆, 分数王国, 圆与百分, 终极挑战
- **Stage naming vocabulary**: 觉醒, 峡谷, 引擎, 迷宫, 工坊, 试炼, 深渊, 冰火, 命运, 密室
- **Challenge naming**: 2-4 chars evocative — 亿万星辰, 线之峡谷, 乘法引擎, 运算迷宫, 方程密室, 分数厨房, 圆之圣殿, 比例天平
- **Monster types**: Number monsters, formula creatures, shape beasts, gear golems
- **Boss names**: 数字大帝, 图形领主, 分数女王, 立体之王, 百分帝王, 传奇数学家
- **Level system**:
  | Level | Total EXP | Title |
  |-------|-----------|-------|
  | Lv1 | 0 | 数学新手 |
  | Lv2 | 100 | 数字战士 |
  | Lv3 | 300 | 计算高手 |
  | Lv4 | 600 | 几何骑士 |
  | Lv5 | 1000 | 代数法师 |
  | Lv6 | 1310+ | 传奇数学家 |
- **Clear condition examples**: `笔算全对，3分钟5题`, `5条运算律，简便计算5题`, `综合测试80分以上`

### Chinese (语文)
- **World names**: 文学大陆 (single world for one grade, stages split by semester)
- **Stage naming vocabulary**: 自然, 提问, 观察, 神话, 田园, 诗韵, 成长, 品格, 童话, 历史回声
- **Challenge naming**: 2-4 chars evocative — 钱塘观潮, 提问探险, 观察之眼, 神话降临, 田园牧歌, 科技之翼, 诗歌之门, 动物情深, 成长之路, 童话奇境
- **MANDATORY: `texts` field**: Every challenge MUST include a `texts` field listing the specific lesson names (课文名称) from the textbook. This allows parents to quickly locate the exact textbook pages. Format: `"texts": "观潮 / 走月亮 / 现代诗二首（秋晚的江上·花牛歌）/ 繁星"`. Source: raw/语文/ curriculum files.
- **Monster types**: 生字迷雾妖, 修辞幻影, 阅读理解兽, 习作拦路虎, 古诗文守护者
- **Boss names**: 文学初阶守护者, 文学进阶领主, 文学深度守护者, 语文大导师
- **Level system**:
  | Level | Total EXP | Title |
  |-------|-----------|-------|
  | Lv1 | 0 | 文学新手 |
  | Lv2 | 80 | 阅读战士 |
  | Lv3 | 200 | 表达高手 |
  | Lv4 | 350 | 习作骑士 |
  | Lv5 | 480 | 阅读法师 |
  | Lv6 | 620+ | 语文大导师 |
- **Clear condition examples**: `流利朗读课文，背诵指定段落`, `掌握8个生字+4个四字词语`, `独立完成单元习作，字数400+`
- **4 Content Areas (板块地图)**: 阅读之森 / 习作之塔 / 口语之谷 / 语文园地
- **JSON config example** (Chinese):
  ```json
  {
    "id": "C4A-1-1A",
    "name": "钱塘观潮",
    "topic": "第一单元：自然之美",
    "texts": "观潮 / 走月亮 / 现代诗二首（秋晚的江上·花牛歌）/ 繁星",
    "condition": "流利朗读4篇课文，背诵《观潮》3-4段，掌握13个生字",
    "exp": 10
  }
  ```

### English (英语)
- **World names**: 英语大陆 (single world for one grade, stages split by Module)
- **Stage naming vocabulary**: 认识世界, 自然生活, 我的日常, 变化联系 (based on Module themes) — must also include English: e.g., `认识世界 Getting to know the world`
- **Challenge naming**: 2-4 chars evocative + English unit title — `居住岛 Where do people live?`, `动物家园 Where do animals live?`, `数字王国 How do we use numbers?`
- **MANDATORY: Bilingual content**: ALL challenge fields must be bilingual (English + Chinese):
  - `name`: Chinese evocative name + English unit title, e.g., `居住岛 Where do people live?`
  - `topic`: English unit title + Chinese Big Question + key grammar/vocab in both languages, e.g., `U1 Where do people live? (人们住在哪里？) · Home vocabulary (住所词汇) / Where do you live? (你住在哪里？)`
  - `condition`: English first, Chinese in parentheses, e.g., `Master 8 home words (掌握8个住所单词), complete 3 dialogues (完成3组对话)`
- **Monster types**: 词汇水母, 句型章鱼, 语法海妖, 语音鹦鹉, 听力蝙蝠
- **Boss names**: 世界探索者, 生活叙述者, 日常表达者, 英语交流大师
- **Level system**:
  | Level | Total EXP | Title |
  |-------|-----------|-------|
  | Lv1 | 0 | 英语新手 |
  | Lv2 | 80 | 词汇战士 |
  | Lv3 | 200 | 句型高手 |
  | Lv4 | 350 | 语法骑士 |
  | Lv5 | 480 | 交流法师 |
  | Lv6 | 620+ | 英语交流大师 |
- **Clear condition examples**: `Master 8 core words, match all correctly (掌握8个核心单词，中英连线全对)`, `Complete Where do you live? fill-in-blank 5 questions (完成句型填空5题)`, `Write 3 sentences describing family home (写3句描述家人住处的英语句子)`
- **4 Content Areas (板块地图)**: 词汇之海 / 句型之城 / 语法之山 / 语音之林
- **JSON config example** (English):
  ```json
  {
    "id": "E4A-1-1A",
    "name": "居住岛 Where do people live?",
    "topic": "U1 Where do people live? (人们住在哪里？) · Home vocabulary (住所词汇) / Where do you live? (你住在哪里？)",
    "condition": "Master 8 home words (掌握8个住所单词), complete 3 Where do you live? dialogues (完成3组对话)",
    "exp": 10
  }
  ```

### Science (科学)
- **World names**: 观察之谷, 实验之塔, 探索之洋, 创造之峰
- **Stage naming vocabulary**: 观察, 实验, 探索, 创造, 发现, 设计, 制作, 测试
- **Challenge naming**: 2-4 chars — 显微之眼, 电路迷宫, 磁力深渊, 光影工坊, 声波试炼
- **Monster types**: Phenomenon creatures, experiment guardians, data beasts
- **Boss names**: 观察大师, 实验领主, 探索女王, 创造之神
- **Level system**:
  | Level | Total EXP | Title |
  |-------|-----------|-------|
  | Lv1 | 0 | 科学新手 |
  | Lv2 | 80 | 观察战士 |
  | Lv3 | 200 | 实验高手 |
  | Lv4 | 350 | 探索骑士 |
  | Lv5 | 480 | 创造法师 |
  | Lv6 | 620+ | 科学创造者 |

## Multi-Subject Structure Patterns

### Single-Grade Subject (e.g., Chinese/English for G4 only)
When a subject covers only one grade level, use a single world with stages split by semester:
```
World 1: {Subject}大陆 (四年级)
  Stage 1: {Theme} (四上 · 第1-4单元) → 4 challenges + 1 Boss
  Stage 2: {Theme} (四上 · 第5-8单元) → 4 challenges + 1 Boss
  Stage 3: {Theme} (四下 · 第1-4单元) → 4 challenges + 1 Boss
  Stage 4: {Theme} (四下 · 第5-8单元) → 4 challenges + 1 Boss (final)
```
- 16 challenges + 4 Bosses = 320 EXP total
- Boss at end of each Stage (semester half)
- Final Boss = double fire emoji 🔥🔥

### Multi-Grade Subject (e.g., Math for G4-G6)
When a subject spans multiple grade levels, use one world per grade:
```
World 1: {Theme} (四年级) → 2 stages (四上 + 四下)
World 2: {Theme} (五年级) → 2 stages (五上 + 五下)
World 3: {Theme} (六年级) → 2 stages (六上 + 六下)
```
- Each stage groups 3-6 chapters
- Boss at end of each semester
- Final Boss at end of World 3
