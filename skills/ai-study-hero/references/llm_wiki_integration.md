# Wiki Engine Integration Guide

This document defines how the ai-study-hero skill integrates with the built-in wiki engine (knowledge-maturity) for deep knowledge base construction.

## Overview

The ai-study-hero skill generates visual outputs (HTML knowledge bases, task cards, adventure maps). The wiki engine provides the underlying knowledge infrastructure: structured notes, concept maturity tracking (L0-L4), understanding maps, and knowledge gap detection.

**Division of labor:**
- ai-study-hero: What to teach, how to present it, gamification, scheduling
- Wiki engine: Knowledge structure, maturity tracking, gap analysis, metacognition

## Wiki Engine Location

- Skill path: 内置子技能 `scripts/wiki/`（随本仓库 `skill/` 目录分发）
- CLI entry: `scripts/wiki/km.py`
- Python: 任意 Python 3.10+；使用本引擎需 `pyyaml`（见仓库根 `requirements.txt`）

## Integration Workflow

### Step 1: Initialize DATA_ROOT

Set the project directory as DATA_ROOT for the wiki engine:

```bash
python scripts/wiki/km.py init --data-root "{DATA_ROOT}"
```

This creates the directory structure:
```
{DATA_ROOT}/
├── raw/              # Original textbook content (already exists)
├── artifacts/cleaned/  # Cleaned text (km.py generates)
├── notes/            # LLM-generated knowledge notes (draft)
├── meta/
│   ├── concepts/     # Concept YAML indexes
│   ├── understanding_map.yaml
│   └── knowledge_gaps.yaml
└── reports/
```

### Step 2: Generate Knowledge Notes

For each chapter in the curriculum, generate a detailed knowledge note. This is done by the LLM (not a script) — the LLM writes the note content based on the raw textbook material.

Note file path: `{DATA_ROOT}/notes/{subject}/G{grade}S{semester}/{chapter_id}_{chapter_title}.md`

Note frontmatter format:
```yaml
---
concept: "G4S1-U1_认识更大的数"
maturity: L0
reviewed: false
sources:
  - path: "raw/数学/数学上册_北师大版_四年级.md"
    sections: ["第一单元 认识更大的数"]
tags: [math, grade4, semester1, number_concept]
created: "2026-07-04"
---
```

Note body should include:
1. **Concept definition** (what is this about, in simple terms)
2. **Key knowledge points** (bullet list of facts/rules)
3. **CRA breakdown** (Concrete example, Representational drawing, Abstract formula)
4. **Common misconceptions** (what kids typically get wrong)
5. **Practice examples** (2-3 worked problems)
6. **Connection to prior knowledge** (what this builds on)

### Step 3: Generate Concept YAML Indexes

For each chapter, create a concept YAML file in `{DATA_ROOT}/meta/concepts/`:

File: `{DATA_ROOT}/meta/concepts/{subject}_G{grade}S{semester}_{chapter_id}.yaml`

```yaml
concept: "G4S1-U1_认识更大的数"
maturity: L0
domain: "数学"
grade: 4
semester: "S1"
publisher: "BSD"
chapter_title: "认识更大的数"
key_points:
  - "十万→百万→千万→亿的计数单位"
  - "数位顺序表（个级、万级、亿级）"
  - "大数的读写规则"
  - "四舍五入法"
sources:
  - path: "raw/数学/数学上册_北师大版_四年级.md"
notes_ref: "notes/数学/G4S1/G4S1-U1_认识更大的数.md"
created: "2026-07-04"
```

### Step 4: Run km.py Analyze

After all notes and concept YAMLs are generated, run the wiki analysis pipeline:

```bash
python scripts/wiki/km.py analyze "{DATA_ROOT}/notes/{subject}" --data-root "{DATA_ROOT}"
```

This executes:
1. **clean**: Cleans raw text into `artifacts/cleaned/`
2. **metadata**: Extracts metadata from notes
3. **concept_index**: Builds concept index from YAML files
4. **map**: Generates `meta/understanding_map.yaml`
5. **gaps**: Generates `meta/knowledge_gaps.yaml`

### Step 5: Generate Understanding Map

```bash
python scripts/wiki/km.py map --export --data-root "{DATA_ROOT}"
```

Output: `meta/understanding_map.yaml` (and optionally `reports/understanding_map.md`)

The understanding map provides a topological view of all concepts and their maturity levels. This data feeds into:
- The HTML knowledge base (maturity badges per chapter)
- The adventure map (which challenges are unlocked)
- The task card generator (which review items to include)

### Step 6: Track Knowledge Gaps

```bash
python scripts/wiki/km.py gaps --data-root "{DATA_ROOT}"
```

Output: `meta/knowledge_gaps.yaml`

Gap types:
- `unreviewed`: Note exists but not yet reviewed by human
- `stale`: Note reviewed long ago, may need refresh
- `explicit`: Manually flagged knowledge gap

### Step 7: Promote Maturity (Human-in-the-Loop)

After a child learns a concept and demonstrates understanding:

```bash
python scripts/wiki/km.py promote "{concept_id}" L1 --yes --data-root "{DATA_ROOT}"
```

Maturity levels:
| Level | Name | Meaning | Who decides |
|-------|------|---------|-------------|
| L0 | Unexplored | Concept indexed, not yet learned | Default |
| L1 | Recognized | Child has read the note, can identify the topic | Human (parent/child) |
| L2 | Described | Child can describe the concept in own words | Human |
| L3 | Explained | Child can explain it to others (Feynman test) | Human |
| L4 | Applied | Child successfully uses it in new contexts | Human |

**Critical rule**: LLM never auto-promotes. All maturity transitions require human judgment via `km.py promote`.

### Step 8: Suggest Next Concept

```bash
python scripts/wiki/km.py suggest --data-root "{DATA_ROOT}"
```

This recommends the next concept to learn based on:
- Current maturity levels
- Prerequisite relationships
- Knowledge gaps
- Learning streak data

## Data Flow Summary

```
curriculum_data.md  →  raw/{subject}/  (textbook content)
                          ↓
                    km.py analyze
                          ↓
                    notes/{subject}/  (LLM draft notes)
                    meta/concepts/    (YAML indexes)
                          ↓
                    km.py map --export
                          ↓
                    meta/understanding_map.yaml  (maturity topology)
                    meta/knowledge_gaps.yaml     (gap tracking)
                          ↓
              gen_knowledge_html.py  →  HTML knowledge base (maturity badges)
              gen_adventure_map.py   →  Adventure map (unlock logic)
              gen_task_card.py       →  Daily task cards (review items)
              spaced_repetition.py   →  D-1/D-3/D-7 schedule
```

## Parallel Note Generation

For large curricula (e.g., 52 chapters), use subagents to generate notes in parallel:

1. Launch N agents (one per grade-semester, or one per 5-10 chapters)
2. Each agent receives: chapter list + raw textbook file path + note template
3. Each agent generates notes and concept YAMLs independently
4. After all agents complete, run `km.py analyze` once to unify

Agent prompt template:
```
You are generating knowledge notes for elementary school {subject}.
Read the raw textbook at: {raw_file_path}
Generate notes for chapters: {chapter_list}
Write each note to: {notes_dir}/{chapter_id}_{title}.md
Write each concept YAML to: {concepts_dir}/{subject}_{chapter_id}.yaml
Follow the note format in references/llm_wiki_integration.md.
All notes must include CRA breakdown section.
All concepts start at maturity: L0.
```
