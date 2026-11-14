#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen_knowledge_html.py — 从 wiki 引擎 真实产物生成「单文件交互式 HTML 知识库」

设计定位（与 skill 的「能固化就别靠 agent」原则一致）：
  本脚本是 Phase 3 生成 HTML 知识库的**唯一入口**。它直接消费 Phase 2（wiki 引擎）
  的真实产物，绝不需要 agent 手搓 JSON config，也绝不自己重写生成器：

    understanding_map.yaml   ← 概念成熟度 L0–L4（权威值，来自 `km.py map`）
    meta/concepts/*.yaml     ← 每个概念的 notes_ref（指向笔记）
    notes/{subject}/G{grade}S{sem}/{chapter}_{title}.md  ← 章节/知识点/误区/课文索引

行为约束：
  - 缺失 understanding_map.yaml → 直接报错退出（退出码 2），强制「先 Phase 0→2 再 Phase 3」。
  - 没有任何笔记（notes_ref 全空）→ 报错退出（知识库无内容可渲染）。
  - 产出单文件 HTML（内联 CSS/JS，无外部依赖），并存到 --output。

输出 HTML 特性：
  - 学科 / 年级 / 学期 切换（标签 + 上册/下册切换）
  - 章节卡片可展开：看该章下的「知识点」与「常见误区」
  - 语文含「目录级课文索引」（仅 课文名/作者/页码，不含受版权原文）
  - 成熟度徽章可点击：弹出 L0→L4  rubric 与本概念当前层级（追踪认知进度）
  - 统计栏：知识章节 / 概念数 / 已掌握(L3+)

依赖：pyyaml（与 km.py / plan_daily.py 相同）。

用法：
  python gen_knowledge_html.py --data-root <DATA_ROOT> --subject 数学 \
      [--output knowledge_base.html] [--title "..."] [--publisher "..."] [--publisher-tag "..."]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ── Windows 终端编码兼容：避免 GBK 终端下打印 ✅ 等字符抛 UnicodeEncodeError ──
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass

try:
    import yaml
except ImportError:
    print("[ERROR] 缺少 pyyaml：本脚本需读取 understanding_map.yaml 与 concept YAML。\n"
          "        请先安装：pip install pyyaml", file=sys.stderr)
    sys.exit(1)


# ── 成熟度定义（L0→L4 rubric，供徽章弹窗展示）──────────────────────
MATURITY_LEVELS = ["L0", "L1", "L2", "L3", "L4"]
MATURITY_DESC = {
    "L0": "未接触：仅识别到概念，尚未学习。",
    "L1": "初识：知道概念存在，能回忆名称与最浅显定义。",
    "L2": "理解：能解释核心含义，完成标准例题。",
    "L3": "熟练：能迁移到新情境、讲给别人听（费曼）。",
    "L4": "精通：能纠错、建联结、解决综合开放问题。",
}
MATURITY_RANK = {lv: i for i, lv in enumerate(MATURITY_LEVELS)}
MATURITY_COLORS = {  # (bg, fg) 与 assets/knowledge_base_template.html 对齐
    "L0": ("#ECF0F1", "#BDC3C7"),
    "L1": ("#FFF3CD", "#856404"),
    "L2": ("#D1ECF1", "#0C5460"),
    "L3": ("#D4EDDA", "#155724"),
    "L4": ("#F8D7DA", "#721C24"),
}
GRADE_RE = re.compile(r"G(\d+)S([12])", re.IGNORECASE)
CHAPTER_NUM_RE = re.compile(r"^(\d+)\s*[_－-]?\s*(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$", re.MULTILINE)
BULLET_RE = re.compile(r"^([-*•·]|\d+[.、])\s+(.*)$")


def esc(text: str) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ── 数据读取 ───────────────────────────────────────────────────
def _read_yaml(path: Path) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return data or {}
    except Exception as e:
        print(f"[WARN] 读取失败 {path.name}: {e}", file=sys.stderr)
        return {}


def load_understanding_map(data_root: Path) -> dict:
    """返回 understanding_map.yaml 的 concepts 映射；缺失则报错退出。"""
    um_path = data_root / "meta" / "understanding_map.yaml"
    if not um_path.exists():
        print("[ERROR] Phase 3 前置失败：找不到 meta/understanding_map.yaml。\n"
              "        知识库必须基于 Phase 2（wiki 引擎）的真实产物。请先完成：\n"
              "          python scripts/wiki/km.py analyze <raw/{subject}>\n"
              "          python scripts/wiki/km.py map\n"
              "        （analyze 要求 raw/{subject}/ 已有课本原文；为空会同样报错退出。）",
              file=sys.stderr)
        sys.exit(2)
    data = _read_yaml(um_path)
    return data.get("concepts", {}) or {}


def iter_concepts(data_root: Path) -> list[dict]:
    """遍历 meta/concepts/*.yaml，返回概念字典列表（含 notes_ref）。"""
    concepts_dir = data_root / "meta" / "concepts"
    if not concepts_dir.exists():
        return []
    out = []
    for yf in sorted(concepts_dir.glob("*.yaml")):
        d = _read_yaml(yf)
        if not d:
            continue
        d.setdefault("concept", yf.stem)
        out.append(d)
    return out


def _has_raw_source(data_root: Path, subject: str) -> bool:
    """复用 analyze_directory 的逻辑：raw/{subject}/ 是否含可分析素材（PDF/章节文本）。

    用于 Phase 0 前置门禁——避免「raw 为空却静默产出知识库」的回归。
    """
    raw_dir = data_root / "raw" / subject
    if not raw_dir.exists():
        return False
    exts = {".pdf", ".md", ".txt", ".docx", ".doc", ".html", ".htm"}
    skip = {"manifest.json", "SOURCE_NOTICE.txt", ".gitignore"}
    for p in raw_dir.rglob("*"):
        if not p.is_file():
            continue
        if p.name in skip:
            continue
        if any(part.startswith(".") for part in p.parts):
            continue
        if p.suffix.lower() in exts:
            return True
    return False


def _subjects_from_understanding_map(data_root: Path) -> list:
    """从 understanding_map 的概念 notes_ref 轻量推导学科列表（不解析笔记正文）。

    与 build_model 产出的 model.keys() 语义一致（仅含已建笔记的学科），
    用于 Phase 0 前置门禁在重解析全部笔记之前先做 raw 校验（fail-fast）。
    """
    subjects: set = set()
    for c in iter_concepts(data_root):
        notes_ref = c.get("notes_ref")
        if not notes_ref:
            continue
        ref_info = _parse_note_ref(notes_ref)
        subjects.add(ref_info["subject"] or "未分类")
    return sorted(subjects)


def _parse_note_ref(notes_ref: str) -> dict:
    """从 notes_ref 路径解析 subject / grade / semester / chapter。"""
    ref = notes_ref.replace("\\", "/")
    parts = [p for p in ref.split("/") if p]
    info = {"subject": "", "grade": "", "semester": "S1",
            "chapter_num": 999, "chapter_title": ""}
    # subject：notes/ 之后第一段
    if len(parts) >= 2 and parts[0] in ("notes", "note"):
        info["subject"] = parts[1]
    # grade+semester：任意段含 G4S1 模式
    for p in parts:
        m = GRADE_RE.search(p)
        if m:
            info["grade"] = f"G{m.group(1)}"
            info["semester"] = f"S{m.group(2)}"
            break
    # 末段文件名 → 章节号 + 标题
    fname = parts[-1] if parts else ""
    fname = re.sub(r"\.md$", "", fname, flags=re.IGNORECASE)
    m = CHAPTER_NUM_RE.match(fname)
    if m:
        info["chapter_num"] = int(m.group(1))
        info["chapter_title"] = m.group(2).strip() or fname
    else:
        info["chapter_title"] = fname
    return info


def _extract_block(body: str, keywords: list[str]) -> str:
    """取首个标题含任一关键词的区块正文（到下一标题为止）。"""
    lines = body.splitlines()
    capturing = False
    buf: list[str] = []
    for line in lines:
        hm = HEADING_RE.match(line)
        if hm:
            title = hm.group(2).strip().lower()
            if not capturing and any(k.lower() in title for k in keywords):
                capturing = True
                continue
            elif capturing:
                break
        elif capturing:
            buf.append(line)
    return "\n".join(buf).strip()


def _extract_bullets(block: str) -> list[str]:
    items: list[str] = []
    for line in block.splitlines():
        s = line.strip()
        m = BULLET_RE.match(s)
        if m:
            items.append(m.group(2).strip())
    return items


def load_note_content(data_root: Path, notes_ref: str) -> dict:
    """读 note 正文，抽取 知识点 / 误区 / 课文索引。"""
    note_path = data_root / notes_ref.replace("\\", "/")
    if not note_path.exists():
        return {"key_points": [], "misconceptions": [], "lesson": ""}
    try:
        body = note_path.read_text(encoding="utf-8")
    except Exception:
        return {"key_points": [], "misconceptions": [], "lesson": ""}
    key_points = _extract_bullets(_extract_block(body, ["知识点", "key point", "keypoint", "关键点"]))
    misconceptions = _extract_bullets(_extract_block(body, ["误区", "misconception", "易错", "常见错误"]))
    lesson = _extract_block(body, ["课文", "text", "lesson"])
    return {"key_points": key_points, "misconceptions": misconceptions, "lesson": lesson}


# ── 构建章节模型 ───────────────────────────────────────────────
def build_model(data_root: Path) -> dict:
    """返回 {subject: {grade: {sem: [chapter_dict, ...]}}} 及统计。

    chapter_dict = {chapter_num, chapter_title, lesson, concepts:[...]}
    """
    um = load_understanding_map(data_root)
    concepts = iter_concepts(data_root)

    model: dict = {}
    concept_count = 0
    mastered_count = 0

    for c in concepts:
        notes_ref = c.get("notes_ref")
        if not notes_ref:
            continue  # 未建笔记的概念暂无内容可渲染
        ref_info = _parse_note_ref(notes_ref)
        subject = ref_info["subject"] or "未分类"
        grade = ref_info["grade"] or "G0"
        sem = ref_info["semester"]
        chapter_title = ref_info["chapter_title"] or c.get("concept", "")

        # 成熟度：understanding_map 权威；缺则退回 concept yaml
        maturity = (um.get(c["concept"], {}) or {}).get("maturity") or c.get("maturity", "L0")
        if maturity not in MATURITY_RANK:
            maturity = "L0"

        note = load_note_content(data_root, notes_ref)

        subj = model.setdefault(subject, {})
        g = subj.setdefault(grade, {})
        sem_list = g.setdefault(sem, [])
        ch = next((x for x in sem_list
                   if x["chapter_title"] == chapter_title and x["chapter_num"] == ref_info["chapter_num"]),
                  None)
        if ch is None:
            ch = {
                "chapter_num": ref_info["chapter_num"],
                "chapter_title": chapter_title,
                "lesson": note["lesson"],
                "concepts": [],
            }
            sem_list.append(ch)
        ch["concepts"].append({
            "name": c.get("concept", ""),
            "maturity": maturity,
            "key_points": note["key_points"],
            "misconceptions": note["misconceptions"],
        })
        concept_count += 1
        if MATURITY_RANK[maturity] >= 3:
            mastered_count += 1

    if concept_count == 0:
        print("[ERROR] 没有任何已建笔记的概念（notes_ref 全空）。\n"
              "        请先在 Phase 2 用 `km note` / `解读` 为章节生成 LLM-draft 笔记。",
              file=sys.stderr)
        sys.exit(2)

    # 排序：章节按编号，概念按名称
    for subj in model.values():
        for g in subj.values():
            for sem_list in g.values():
                for ch in sem_list:
                    ch["concepts"].sort(key=lambda x: x["name"])
                sem_list.sort(key=lambda c: (c["chapter_num"], c["chapter_title"]))

    chapter_count = sum(
        len(sem_list) for subj in model.values() for g in subj.values() for sem_list in g.values()
    )
    stats = {
        "chapters": chapter_count,
        "concepts": concept_count,
        "mastered": mastered_count,
    }
    return {"model": model, "stats": stats}


def _chapter_aggregate_maturity(ch: dict) -> str:
    """章节聚合成熟度 = 其概念中最弱的一级（最保守）。"""
    if not ch["concepts"]:
        return "L0"
    return min((c["maturity"] for c in ch["concepts"]), key=lambda m: MATURITY_RANK[m])


# ── HTML 渲染 ──────────────────────────────────────────────────
HEAD = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: "Microsoft YaHei", "PingFang SC", sans-serif; background: #F0F8FF; min-height: 100vh; padding: 20px; color: #2C3E50; }}
.container {{ max-width: 920px; margin: 0 auto; }}
.header {{ background: linear-gradient(135deg, #3498DB, #2ECC71); color: white; border-radius: 20px; padding: 30px; margin-bottom: 20px; text-align: center; box-shadow: 0 4px 15px rgba(52,152,219,0.3); }}
.header h1 {{ font-size: 2em; margin-bottom: 8px; }}
.header .subtitle {{ font-size: 1.1em; opacity: 0.9; }}
.header .tag {{ display: inline-block; background: rgba(255,255,255,0.25); padding: 4px 16px; border-radius: 15px; font-size: 0.85em; margin-top: 8px; }}
.back-link {{ display: inline-block; color: #3498DB; text-decoration: none; font-size: 0.95em; margin-bottom: 16px; padding: 6px 16px; background: white; border-radius: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); transition: all 0.2s; }}
.back-link:hover {{ background: #EBF5FB; transform: translateX(-3px); }}
.subject-tabs, .grade-tabs {{ display: flex; gap: 12px; margin-bottom: 16px; justify-content: center; flex-wrap: wrap; }}
.subj-tab, .grade-tab {{ flex: 1; max-width: 220px; padding: 14px 18px; text-align: center; background: white; border-radius: 16px; cursor: pointer; transition: all 0.3s; box-shadow: 0 2px 10px rgba(0,0,0,0.06); border: 3px solid transparent; }}
.subj-tab.active, .grade-tab.active {{ border-color: #3498DB; background: #EBF5FB; transform: translateY(-3px); box-shadow: 0 6px 20px rgba(52,152,219,0.2); }}
.subj-tab .t-name, .grade-tab .grade-name {{ font-size: 1.1em; font-weight: bold; color: #2C3E50; }}
.subj-tab .t-icon {{ font-size: 1.8em; }}
.semester-toggle {{ display: flex; gap: 10px; justify-content: center; margin-bottom: 20px; }}
.sem-btn {{ padding: 10px 30px; border: none; border-radius: 20px; font-size: 1em; cursor: pointer; transition: all 0.3s; background: white; color: #888; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
.sem-btn.active {{ color: white; transform: scale(1.05); }}
.chapters {{ display: none; }}
.chapters.active {{ display: block; }}
.chapter-card {{ background: white; border-radius: 16px; margin-bottom: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); border-left: 5px solid #3498DB; overflow: hidden; }}
.chapter-card > summary {{ list-style: none; cursor: pointer; padding: 18px 20px; display: flex; align-items: center; gap: 16px; }}
.chapter-card > summary::-webkit-details-marker {{ display: none; }}
.chapter-card > summary:hover {{ background: #FBFDFF; }}
.chapter-icon {{ font-size: 1.8em; min-width: 46px; text-align: center; }}
.chapter-info {{ flex: 1; }}
.chapter-info .ch-num {{ display: inline-block; padding: 2px 10px; border-radius: 10px; font-size: 0.8em; font-weight: bold; margin-bottom: 4px; }}
.chapter-info .ch-title {{ font-size: 1.15em; font-weight: bold; color: #2C3E50; }}
.chapter-status {{ text-align: center; min-width: 64px; }}
.chevron {{ transition: transform 0.2s; color: #888; margin-left: auto; }}
details[open] .chevron {{ transform: rotate(90deg); }}
.maturity-badge {{ display: inline-block; padding: 4px 12px; border-radius: 12px; font-size: 0.8em; font-weight: bold; cursor: pointer; }}
.maturity-badge:hover {{ outline: 2px solid #3498DB; }}
.concept-list {{ padding: 0 20px 16px 20px; }}
.concept-item {{ border-top: 1px dashed #E1E8ED; padding: 12px 0; }}
.concept-head {{ display: flex; align-items: center; gap: 10px; }}
.concept-name {{ font-weight: bold; color: #2C3E50; font-size: 1.02em; }}
.kp-label, .mc-label {{ font-size: 0.82em; font-weight: bold; margin: 8px 0 4px; }}
.kp-label {{ color: #2980B9; }}
.mc-label {{ color: #C0392B; }}
ul.kp, ul.mc {{ margin: 0 0 0 18px; font-size: 0.9em; line-height: 1.7; color: #444; }}
.empty-hint {{ color: #95A5A6; font-size: 0.88em; font-style: italic; }}
.lesson-box {{ margin: 8px 0; padding: 10px 14px; background: #EBF5FB; border-radius: 10px; font-size: 0.88em; color: #1a5276; white-space: pre-wrap; }}
.lesson-box .lb-title {{ font-weight: bold; }}
.stats-bar {{ display: flex; gap: 12px; margin-bottom: 20px; flex-wrap: wrap; }}
.stat-item {{ flex: 1; min-width: 120px; background: white; border-radius: 12px; padding: 12px 16px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
.stat-item .stat-num {{ font-size: 1.8em; font-weight: bold; }}
.stat-item .stat-label {{ font-size: 0.8em; color: #888; margin-top: 2px; }}
.footer {{ text-align: center; margin-top: 30px; padding: 20px; color: #95A5A6; font-size: 0.85em; }}
/* 徽章弹窗 */
#badgeModal {{ display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.45); z-index: 50; align-items: center; justify-content: center; }}
#badgeModal .box {{ background: white; border-radius: 16px; max-width: 460px; width: 90%; padding: 24px; box-shadow: 0 10px 40px rgba(0,0,0,0.3); }}
#badgeModal h3 {{ margin-bottom: 6px; }}
#badgeModal .cur {{ font-weight: bold; margin-bottom: 12px; }}
#badgeModal .lvl {{ padding: 8px 10px; border-radius: 8px; margin-bottom: 6px; font-size: 0.9em; }}
#badgeModal .lvl b {{ margin-right: 8px; }}
#badgeModal .close {{ margin-top: 12px; text-align: right; }}
#badgeModal .close button {{ border: none; background: #3498DB; color: white; padding: 8px 18px; border-radius: 10px; cursor: pointer; }}
</style>
</head>
<body>
<div class="container">
  <a href="index.html" class="back-link">← 返回知识库首页</a>
  <div class="header">
    <h1>{title}</h1>
    <div class="subtitle">{subtitle}</div>
    <div class="tag">📚 {tag}</div>
  </div>
  <div class="stats-bar">
    <div class="stat-item"><div class="stat-num" style="color:#3498DB">{chapters}</div><div class="stat-label">知识章节</div></div>
    <div class="stat-item"><div class="stat-num" style="color:#2ECC71">{concepts}</div><div class="stat-label">知识点</div></div>
    <div class="stat-item"><div class="stat-num" style="color:#E67E22">{concepts}</div><div class="stat-label">概念索引</div></div>
    <div class="stat-item"><div class="stat-num" style="color:#E74C3C">{mastered}</div><div class="stat-label">已掌握(L3+)</div></div>
  </div>
"""

TAIL = """
  <div class="footer">
    <p>知识库 · 使用 wiki 知识成熟度引擎管理（L0→L4）</p>
    <p>成熟度由学习者/家长在复习后手动升级；点击徽章查看各级定义。</p>
  </div>
</div>

<div id="badgeModal">
  <div class="box">
    <h3 id="bmName">概念</h3>
    <div class="cur" id="bmCur"></div>
    <div id="bmLevels"></div>
    <div class="close"><button onclick="closeModal()">关闭</button></div>
  </div>
</div>

<script>
const RUBRIC = {
  L0: "未接触：仅识别到概念，尚未学习。",
  L1: "初识：知道概念存在，能回忆名称与最浅显定义。",
  L2: "理解：能解释核心含义，完成标准例题。",
  L3: "熟练：能迁移到新情境、讲给别人听（费曼）。",
  L4: "精通：能纠错、建联结、解决综合开放问题。"
};
const ORDER = ["L0","L1","L2","L3","L4"];
function showSubject(s){
  document.querySelectorAll('[data-pane]').forEach(p=>p.style.display = (p.getAttribute('data-pane')===s)?'block':'none');
  document.querySelectorAll('.subj-tab').forEach(t=>t.classList.toggle('active', t.getAttribute('data-subj')===s));
  var firstGrade = document.querySelector('[data-grade-btn="'+s+'"]');
  if(firstGrade) selectGrade(s, firstGrade.getAttribute('data-grade'));
}
function selectGrade(s,g){
  document.querySelectorAll('[data-grade-btn="'+s+'"]').forEach(t=>t.classList.toggle('active', t.getAttribute('data-grade')===g));
  // 默认切到上册
  showSem(s,g,'S1');
}
function showSem(s,g,sem){
  document.querySelectorAll('[data-sem-btn="'+s+'"]').forEach(b=>{
    var on = (b.getAttribute('data-grade')===g && b.getAttribute('data-sem')===sem);
    b.classList.toggle('active', on);
    if(on){ b.style.background='#3498DB'; b.style.color='white'; }
    else { b.style.background='white'; b.style.color='#888'; }
  });
  document.querySelectorAll('[data-chsec]').forEach(c=>{
    var on = (c.getAttribute('data-subject')===s && c.getAttribute('data-grade')===g && c.getAttribute('data-sem')===sem);
    c.classList.toggle('active', on);
  });
}
function openBadge(name, level){
  document.getElementById('bmName').textContent = name;
  document.getElementById('bmCur').textContent = '当前层级：' + level;
  var html = '';
  for(var i=0;i<ORDER.length;i++){
    var lv = ORDER[i];
    var bg = (lv==='L0')?'#ECF0F1':(lv==='L1')?'#FFF3CD':(lv==='L2')?'#D1ECF1':(lv==='L3')?'#D4EDDA':'#F8D7DA';
    var fg = (lv==='L0')?'#BDC3C7':(lv==='L1')?'#856404':(lv==='L2')?'#0C5460':(lv==='L3')?'#155724':'#721C24';
    var mark = (lv===level)?' ← 当前':'';
    html += '<div class="lvl" style="background:'+bg+';color:'+fg+'"><b>'+lv+'</b>'+RUBRIC[lv]+mark+'</div>';
  }
  document.getElementById('bmLevels').innerHTML = html;
  document.getElementById('badgeModal').style.display = 'flex';
}
function closeModal(){ document.getElementById('badgeModal').style.display='none'; }
document.getElementById('badgeModal').addEventListener('click', function(e){ if(e.target===this) closeModal(); });
</script>
</body>
</html>"""


def _render_concept(c: dict) -> str:
    bg, fg = MATURITY_COLORS.get(c["maturity"], MATURITY_COLORS["L0"])
    parts = [f'<div class="concept-item">']
    parts.append(
        f'<div class="concept-head"><span class="concept-name">{esc(c["name"])}</span>'
        f'<span class="maturity-badge" style="background:{bg};color:{fg}" '
        f'onclick="openBadge(\'{esc(c["name"])}\',\'{c["maturity"]}\')">{c["maturity"]}</span></div>'
    )
    if c["key_points"]:
        parts.append('<div class="kp-label">✅ 知识点</div><ul class="kp">')
        for kp in c["key_points"]:
            parts.append(f"<li>{esc(kp)}</li>")
        parts.append("</ul>")
    else:
        parts.append('<div class="empty-hint">（暂无知识点摘要）</div>')
    if c["misconceptions"]:
        parts.append('<div class="mc-label">⚠️ 常见误区</div><ul class="mc">')
        for mc in c["misconceptions"]:
            parts.append(f"<li>{esc(mc)}</li>")
        parts.append("</ul>")
    parts.append("</div>")
    return "".join(parts)


def _render_chapter(ch: dict, color: str, light: str) -> str:
    agg = _chapter_aggregate_maturity(ch)
    bg, fg = MATURITY_COLORS.get(agg, MATURITY_COLORS["L0"])
    lesson_html = ""
    if ch.get("lesson"):
        lesson_html = (
            f'<div class="lesson-box"><span class="lb-title">📖 课文索引（目录级，不含原文）</span><br>'
            f'{esc(ch["lesson"])}</div>'
        )
    concepts_html = "".join(_render_concept(c) for c in ch["concepts"])
    return f"""<details class="chapter-card" style="border-left-color:{color};">
  <summary>
    <div class="chapter-icon">📘</div>
    <div class="chapter-info">
      <span class="ch-num" style="background:{light};color:{color};">第 {ch['chapter_num']} 单元</span>
      <div class="ch-title">{esc(ch['chapter_title'])}</div>
    </div>
    <div class="chapter-status"><span class="maturity-badge" style="background:{bg};color:{fg}">{agg}</span></div>
    <span class="chevron">▶</span>
  </summary>
  <div class="concept-list">
    {lesson_html}
    {concepts_html}
  </div>
</details>"""


def _grade_label(grade: str) -> str:
    m = re.match(r"G(\d+)$", grade)
    return f"{m.group(1)}年级" if m else grade


def generate_html(model: dict, stats: dict, title: str, subtitle: str, tag: str) -> str:
    subjects = sorted(model.keys())
    parts = [HEAD.format(title=esc(title), subtitle=esc(subtitle), tag=esc(tag),
                         chapters=stats["chapters"], concepts=stats["concepts"],
                         mastered=stats["mastered"])]

    # 学科 tabs
    if len(subjects) > 1:
        parts.append('<div class="subject-tabs">')
        for i, s in enumerate(subjects):
            active = "active" if i == 0 else ""
            icon = "📐" if "数学" in s else ("📚" if "语文" in s else "🔤")
            parts.append(
                f'<div class="subj-tab {active}" data-subj="{esc(s)}" onclick="showSubject(\'{esc(s)}\')">'
                f'<div class="t-icon">{icon}</div><div class="t-name">{esc(s)}</div></div>'
            )
        parts.append("</div>")

    # 每个学科一个 pane
    for s in subjects:
        pane_active = "block" if s == subjects[0] else "none"
        parts.append(f'<div data-pane="{esc(s)}" style="display:{pane_active};">')
        subj = model[s]
        grades = sorted(subj.keys())
        # 年级 tabs
        parts.append('<div class="grade-tabs">')
        for g in grades:
            parts.append(
                f'<div class="grade-tab" data-grade-btn="{esc(s)}" data-grade="{esc(g)}" '
                f'onclick="selectGrade(\'{esc(s)}\',\'{esc(g)}\')">'
                f'<div class="grade-name">{esc(_grade_label(g))}</div></div>'
            )
        parts.append("</div>")
        # 学期切换 + 章节区（每个 grade×sem 一个切换组）
        for g in grades:
            semesters = sorted(subj[g].keys())
            parts.append('<div class="semester-toggle">')
            for sem in semesters:
                label = "上册" if sem == "S1" else "下册"
                parts.append(
                    f'<button class="sem-btn" data-sem-btn="{esc(s)}" data-grade="{esc(g)}" '
                    f'data-sem="{sem}" onclick="showSem(\'{esc(s)}\',\'{esc(g)}\',\'{sem}\')">{label}</button>'
                )
            parts.append("</div>")
            color = "#3498DB" if "数学" in s else ("#9B59B6" if "语文" in s else "#E67E22")
            light = "#EBF5FB" if "数学" in s else ("#F5EEF8" if "语文" in s else "#FDEDEC")
            for sem in semesters:
                chapters = subj[g][sem]  # 已是按章节号排序的列表
                parts.append(
                    f'<div class="chapters" data-chsec data-subject="{esc(s)}" '
                    f'data-grade="{esc(g)}" data-sem="{sem}">'
                )
                if not chapters:
                    parts.append('<div class="empty-hint">（该学期暂无章节）</div>')
                for ch in chapters:
                    parts.append(_render_chapter(ch, color, light))
                parts.append("</div>")
        parts.append("</div>")  # pane end

    parts.append(TAIL)
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(
        description="从 wiki 引擎 真实产物生成单文件交互式 HTML 知识库")
    parser.add_argument("--data-root", required=True, help="wiki 引擎 的 DATA_ROOT（含 meta/ 与 notes/）")
    parser.add_argument("--subject", default=None, help="默认展示学科（不传则展示首个）；UI 内可切换")
    parser.add_argument("--output", default="knowledge_base.html", help="输出 HTML 路径")
    parser.add_argument("--title", default=None, help="知识库标题（默认「<学科>知识宝库」）")
    parser.add_argument("--publisher", default="", help="出版社/版本信息，显示在副标题")
    parser.add_argument("--publisher-tag", default="wiki 成熟度引擎", help="版本标签")
    args = parser.parse_args()

    data_root = Path(args.data_root).expanduser().resolve()

    # ── Phase 0 前置门禁（fail-fast：在重解析全部笔记之前先查 raw）──
    # 与 analyze_directory.py 的空目录门禁保持一致：raw/{subject}/ 必须含官方课本
    # PDF 或章节文本，否则直接报错退出（退出码 2），强制先完成 Phase 0。
    # 此处仅依据 understanding_map 的概念 notes_ref 轻量推导学科（不解析笔记正文），
    # 避免先对全部笔记做重解析才发现 raw 缺失、白做大量工作。
    load_understanding_map(data_root)   # understanding_map 缺失会在此 exit(2)
    subjects = _subjects_from_understanding_map(data_root)
    missing_raw = [s for s in subjects if not _has_raw_source(data_root, s)]
    if missing_raw:
        print("[ERROR] Phase 0 前置失败：以下学科的 raw/ 为空（无官方课本 PDF 或章节文本）："
              f" {missing_raw}", file=sys.stderr)
        print("        请先完成 Phase 0（方法 A 下载 / 方法 B 写章节 .md）：", file=sys.stderr)
        print('          python scripts/fetch_textbook.py fetch-query "学科 年级 版本" --subject 学科',
              file=sys.stderr)
        print(f"         raw 应位于：{data_root / 'raw'}", file=sys.stderr)
        sys.exit(2)

    built = build_model(data_root)
    model = built["model"]
    stats = built["stats"]

    # ── 空卡片告警（修复「知识点/误区抽取失败却无任何提示」的回归）──
    # 若某章所有概念都未抽取到知识点与误区，极可能是笔记格式不对
    # （如 ## 知识点 / ## 误区 块内混入了 ### 子标题，抽取器遇首个子标题即停）。
    # 注意：此处仅打印 [WARN] 可见告警，**不**调用 sys.exit —— 空卡片不阻断构建
    # （单篇笔记格式错不应拖垮整库），但属于交付前必须人工核查的信号。
    # 与 SKILL.md 的「WARN = 可见告警、非硬阻断」表述保持一致。
    empty_chapters = []
    for s, subj in model.items():
        for g, semesters in subj.items():
            for sem, chs in semesters.items():
                for ch in chs:
                    if not ch["concepts"] or all(
                        (not c["key_points"] and not c["misconceptions"]) for c in ch["concepts"]
                    ):
                        empty_chapters.append(f"{s} {g}{sem} 第{ch['chapter_num']}单元 {ch['chapter_title']}")
    if empty_chapters:
        print("[WARN] 以下章节在笔记中未抽取到「知识点」或「常见误区」（可能笔记格式不对，"
              "或 ## 知识点/## 误区 块内混入了 ### 子标题导致抽取中断）：", file=sys.stderr)
        for e in empty_chapters:
            print(f"        - {e}", file=sys.stderr)
    default_subject = args.subject or subjects[0]
    title = args.title or f"{default_subject}知识宝库"
    subtitle = args.publisher or " · ".join(f"{_grade_label(g)}" for g in sorted(model.get(default_subject, {}).keys())) or default_subject

    html = generate_html(model, stats, title, subtitle, args.publisher_tag)

    out_path = Path(args.output).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"[OK] HTML 知识库已生成: {out_path}")
    print(f"     学科={len(subjects)} 章节={stats['chapters']} 知识点={stats['concepts']} 已掌握(L3+)={stats['mastered']}")


if __name__ == "__main__":
    main()
