# Project-Based Learning (PBL) Framework

This document defines how to frame elementary school self-study plans as project-based learning experiences, integrating with the gamification and cognitive science foundations.

## Why PBL for Elementary Self-Study

Traditional self-study is linear: read chapter -> do exercises -> next chapter. This leads to:
- Shallow engagement (doing without purpose)
- Poor retention (no meaningful context)
- Low motivation (no "why am I learning this")

PBL flips the model: start with a driving question or real-world project, then learn what's needed to complete it. This aligns with:
- **Piaget**: Concrete-to-formal transition benefits from real-world anchoring
- **SDT motivation**: Autonomy and competence are enhanced by meaningful goals
- **CRA method**: The "project" provides the concrete context for abstract concepts

## PBL Structure for Self-Study

### Project Definition Template

Each study period (e.g., summer break) is framed as one mega-project with sub-projects per subject:

```
Mega-Project: "暑假知识探险"
├── Math Sub-Project: "建造一座数学城堡"
│   ├── Driving Question: "如果你要设计一座城堡，需要哪些数学知识？"
│   ├── Deliverable: 城堡设计图（用到面积、周长、角度、预算计算）
│   └── Learning Chapters: 几何、测量、运算、统计
├── English Sub-Project: "My English Adventure Diary"
│   ├── Driving Question: "Can you write a diary of your summer in English?"
│   ├── Deliverable: 8-page illustrated English diary
│   └── Learning Units: daily life, weather, food, activities
└── Chinese Sub-Project: "小小作家成长记"
    ├── Driving Question: "你能写出一个好故事吗？"
    ├── Deliverable: 一篇原创短篇故事（500字）
    └── Learning Units: 词语积累、阅读理解、写作技巧
```

### Project Plan JSON Format

```json
{
  "project_name": "暑假知识探险",
  "period": "8周",
  "child_profile": {
    "grade": "准四年级",
    "age": 9,
    "strengths": ["数学基础扎实"],
    "growth_areas": ["写作表达"]
  },
  "sub_projects": [
    {
      "subject": "数学",
      "name": "建造一座数学城堡",
      "driving_question": "如果你要设计一座城堡，需要哪些数学知识？",
      "deliverable": "城堡设计图 + 预算表",
      "deliverable_date": "第8周周五",
      "milestones": [
        {"week": 2, "name": "城堡地基（大数+运算）", "criteria": "能计算建材数量和费用"},
        {"week": 4, "name": "城堡结构（几何图形）", "criteria": "能画出平面图并标注尺寸"},
        {"week": 6, "name": "城堡装饰（统计+概率）", "criteria": "能做材料预算和优选方案"},
        {"week": 8, "name": "城堡竣工（综合应用）", "criteria": "完成设计图+预算表，通过家长验收"}
      ],
      "chapters_mapped": ["G4S1-U1", "G4S1-U3", "G4S1-U4", "G4S1-U6", "G4S1-U8"],
      "exp_pool": 1310
    }
  ],
  "weekly_rhythm": {
    "mon_fri": "每日1小时任务卡（新学+练习+复习）",
    "saturday": "项目实践日（应用本周所学做项目 deliverable）",
    "sunday": "复盘日（家长检查+EXP结算+下周计划）"
  }
}
```

### Deliverable Examples by Subject

#### Math
| Grade | Project Idea | Driving Question | Deliverable | Key Chapters |
|-------|-------------|-----------------|-------------|--------------|
| G4 | 数学城堡 | 设计城堡需要什么数学知识？ | 设计图+预算表 | 大数、运算、几何、统计 |
| G5 | 分数厨房 | 用分数做一桌菜需要什么？ | 菜谱(含分数运算) | 分数、面积、体积 |
| G6 | 数据分析师 | 我们家一个月花了多少钱？ | 消费分析报告 | 百分数、统计图、比 |

#### English
| Grade | Project Idea | Driving Question | Deliverable | Key Units |
|-------|-------------|-----------------|-------------|-----------|
| G4 | My Summer Diary | Can you write your summer diary in English? | 8-page diary | All units |
| G5 | Travel Guide | Can you make a travel guide for your city? | 4-page guide | Directions, food, places |

#### Chinese
| Grade | Project Idea | Driving Question | Deliverable | Key Units |
|-------|-------------|-----------------|-------------|-----------|
| G4 | 故事创作家 | 你能写一个好故事吗？ | 500字短篇故事 | 词语、阅读、写作 |
| G5 | 新闻小记者 | 你能报道身边的事吗？ | 4篇新闻稿 | 记叙文、说明文 |

### Weekly Rhythm Integration

PBL doesn't replace the daily task card system — it gives it purpose:

| Day | Activity | PBL Connection |
|-----|----------|----------------|
| Mon-Fri | Daily task card (5+25+20+5+5) | "Learn" phase builds skills needed for project |
| Saturday | Project practice (1-2 hours) | Apply this week's knowledge to project deliverable |
| Sunday | Review + planning (15 min) | Assess project progress, adjust next week |

### Assessment Rubric

Project deliverables are assessed on a 4-criteria rubric (not just correct/incorrect):

| Criterion | 1分 (Needs work) | 2分 (OK) | 3分 (Good) | 4分 (Excellent) |
|-----------|-----------------|----------|------------|-----------------|
| **Knowledge use** | Missing key concepts | Uses some concepts | Uses most concepts correctly | Creative application of concepts |
| **Accuracy** | Many errors | Some errors | Few errors | Near-perfect |
| **Creativity** | Copies template | Some original ideas | Original and thoughtful | Surprising and impressive |
| **Presentation** | Messy/illegible | Basic but clear | Well-organized | Professional-looking |

Score → EXP bonus: 4-6分 = +10, 7-9分 = +20, 10-12分 = +30, 13-16分 = +50

### Integration with Adventure Map

The PBL project connects to the adventure map as follows:

- Each **World** = one grade level's knowledge domain
- Each **Stage** = a milestone in the project (e.g., "城堡地基")
- Each **Challenge** = a chapter that provides skills for the project
- **Boss battles** = project milestone reviews (present deliverable to parent)
- **Final Boss** = final project presentation (present complete deliverable)

### Parent Role in PBL

| When | What Parent Does | Time |
|------|-----------------|------|
| Project kickoff (Day 1) | Explain the project, show examples, build excitement | 15 min |
| Saturday project day | Be available for questions, provide materials | As needed |
| Sunday review | Score deliverable using rubric, give feedback | 15 min |
| Milestone (every 2 weeks) | Review milestone deliverable, celebrate progress | 30 min |
| Final presentation | Be the "audience" for the final project, award ceremony | 30 min |
