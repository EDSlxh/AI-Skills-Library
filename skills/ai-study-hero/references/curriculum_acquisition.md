# Curriculum Acquisition Guide

This document defines the workflow for acquiring and verifying textbook curriculum data when a requested publisher/edition is not already in `curriculum_data.md`.

## When to Use

- User requests a publisher not listed in `curriculum_data.md`
- User requests a new edition (e.g., "2025秋最新版") that may differ from cached data
- User is unsure which publisher their school uses
- Curriculum data has `[inferred - verify]` tags that need confirmation

## Acquisition Workflow

### Method A — 推荐：从官方平台下载电子课本（fetch_textbook.py）

优先用 `scripts/fetch_textbook.py` 从「国家中小学智慧教育平台」拉取官方授权电子课本（PDF + 章节页码映射），落到 `raw/{subject}/`。这是教育部官方数字发行渠道，比 WebSearch 爬取版权文本法律基础更稳，且直接给 Phase 2 wiki 引擎 提供原始材料。

```bash
# 1) 检索平台课本（按 学科/年级/版本 关键词）
python scripts/fetch_textbook.py search "数学 四年级"
# 2) 按 contentId 下载（自动写 PDF + manifest.json + SOURCE_NOTICE.txt）
python scripts/fetch_textbook.py fetch <contentId> --subject 数学
# 3) 或一步到位：按关键词检索并下载第一本匹配
python scripts/fetch_textbook.py fetch-query "数学 四年级 人教版" --subject 数学
```

要点：
- 平台覆盖范围决定可行性：部编/人教版/外研等覆盖好，部分版本/年级可能缺失。检索无结果即说明平台无此书，转方法 B。
- 下载产物 `raw/{subject}/{书名}.pdf` + `{书名}.manifest.json`（含**章节→页码映射**，供 Phase 2 `km.py analyze` 精确定位原文）。
- `raw/` 已被 `.gitignore` 忽略，且每学科目录含 `SOURCE_NOTICE.txt` 版权声明——课本**不入库、不分发**。
- 生成物（notes/HTML/任务卡）仅可为 LLM 提炼摘要，不得复述受版权课文全文。

### Method B — 仅目录级（不下载全文）：WebSearch

下方 Step 1–6 为 WebSearch 回退流程，仅在方法 A 无法取得该书时使用。

### Step 1: Check Cache

First check `references/curriculum_data.md` for the requested publisher and grade range. If found and no `[inferred]` tags, skip to Step 5.

### Step 2: Web Search

Use `WebSearch` to find the official chapter list. Search queries should include:

- Chinese: `{publisher} {grade} {subject} {上册|下册} 目录 {year}新版`
- English: `{publisher} textbook grade {N} {subject} table of contents {year}`
- Cross-reference: `{publisher} {grade} {subject} 单元目录 课文列表`

Example searches:
```
北师大版 四年级 数学 上册 目录 2025新版
沪教版 四年级 英语 下册 单元目录 2024新课标
人教版 四年级 科学 上册 目录 2025
```

### Step 3: Cross-Reference Verification

Cross-check the chapter list against **at least 2 independent sources**:

1. **Publisher official site** (e.g., bnup.com.cn for 北师大版)
2. **Education bureau announcements** (教育厅/教育局文件)
3. **Textbook preview sites** (电子课本网, 21世纪教育网)
4. **Online bookstores** (京东/当当教材页面, often show full TOC)

### Step 4: Handle Uncertainty

If sources conflict or some chapters cannot be confirmed:

- Mark unconfirmed chapters with `[inferred - verify on textbook arrival]`
- Note the conflict in the chapter entry
- Inform the user which chapters need verification
- Suggest the user photograph the textbook TOC when available

### Step 5: Format and Store

Format the confirmed chapter list into the standard structure and append to `curriculum_data.md`:

```markdown
### {Publisher Full Name} ({abbreviation})

Coverage: Grades {N}-{M}, {N} books, {total} chapters total.
Edition: {year} {season} edition

#### Grade {N} Upper (G{N}S1) - {count} units
1. {Chapter title} ({key points})
2. {Chapter title} ({key points})
...
```

### Step 6: Generate Raw Curriculum File

Also write the chapter list as a raw Markdown file in the project's `raw/{subject}/` directory:

```
{DATA_ROOT}/raw/{subject}/{subject}{上册|下册}_{publisher}_{grade}.md
```

This file serves as the source material for the wiki engine's `km.py analyze` command.

## Publisher Reference

### Math Publishers
| Publisher | Abbreviation | Official Site |
|-----------|-------------|---------------|
| Beijing Normal University Press | 北师大版 / BSD | bnup.com.cn |
| People's Education Press | 人教版 / PEP | pep.com.cn |
| Jiangsu Education Press | 苏教版 / JSEP | 1088.cn |
| Beijing Education Press | 北京版 | bjkgedu.com |

### Chinese Publishers
| Publisher | Abbreviation | Notes |
|-----------|-------------|-------|
| Ministry-Compiled | 部编版 / 人教版 | Unified nationwide since 2019 |

### English Publishers
| Publisher | Abbreviation | Notes |
|-----------|-------------|-------|
| Shanghai Education Press | 沪教版 | 2024 new curriculum standard |
| People's Education Press | PEP / 人教版 | 3-year-start (三起) or 4-year-start (四起) |
| Foreign Language Teaching & Research Press | 外研版 | FLTRP |
| Oxford University Press (China) | 牛津版 | Region-specific |

### Science Publishers
| Publisher | Abbreviation | Notes |
|-----------|-------------|-------|
| People's Education + Hubei | 人教鄂教版 | Co-published |
| Education Science Press | 教科版 | ESP |

## Chapter Metadata Format

Each chapter must include the following fields for downstream processing:

```json
{
  "id": "G4S1-U1",
  "number": "1",
  "title": "Chapter title in Chinese",
  "key_points": "Core concepts, comma-separated",
  "details": "Extended description of what the chapter covers",
  "icon": "Emoji matching the topic",
  "exp": 10,
  "publisher": "BSD",
  "grade": 4,
  "semester": "S1",
  "verified": true,
  "source": "bnup.com.cn + 21cnjy.com cross-referenced"
}
```

## Quality Checklist

Before marking curriculum data as verified:

- [ ] Chapter count matches across at least 2 sources
- [ ] Chapter titles match exactly (not paraphrased)
- [ ] Unit grouping is correct (some publishers group chapters into units)
- [ ] Semester assignment is correct (upper/lower or first/second)
- [ ] Edition year is confirmed (publishers update content periodically)
- [ ] No `[inferred]` tags remain (or they are explicitly noted to the user)
