# 论文合规档位、方法专项核验与 `preflight-pack` 配置参考（v0.6.0）

本文件为 [competition-paper.md](competition-paper.md) 第 2 层的按需展开参考。开工选定「1 个合规档位 + 所需方法题型」后，仅读取命中的小节。

---

## 分区 A · 4 类合规与重量级档位（4 选 1）

### 档位 1：美赛 MCM/ICM（重型合规）
- **规则年份严格分离**：将**历史原题当年规则**与**官网现行赛季动态规则**分栏独立落盘在《规则授权表》中，避免用现行赛季动态页覆盖历史旧题政策。
- **匿名与无页码 AI 披露规范**：
  - 全文严格匿名（仅留官方控制号），采用英文学术排版（推荐 `XeLaTeX` 两遍编译生成准确目录与无溢出页面）；
  - 末尾附无页码 `Report on Use of AI`：
    1. **Part A1 全量冻结表**：按编包前冻结快照记录全部 AI 调用（附截止时间、条数、字节数与 64-hex SHA-256；编包后的终审调用追加到主总账，不回头改写已冻结 PDF）；
    2. **Part A2 单 Task ID 英文转录**：每小节严格对应单一完整 Task ID（零缩写），附精确字节数与 64-hex SHA-256 绑定 `<project_root>/01_期刊与资料/raw-ai-qa-archive/` 本地原件；
    3. **历史对话边界如实声明**：分栏标注保留完整 Prompt/Response 原文的条目与仅留结构化交互记录的条目。
- **分段字号与页边距配置**：在 `preflight-pack` 配置中通过 `pdf_typography.page_ranges` **分开配置主报告与附表的 `min_font_pt` 与 `min_margin_pt`**（例如主报告按当年规则设字号与边距下限，末尾无页码 AI 附表单独配置），通过改配置适配不同年份规则。
- **模拟与正式签核隔离**：公开旧题练习产生的模拟签核与模拟回执显式带 `[模拟回执]` 标记，不可混入正式提交。
- **正式赛启用前的公开旧题 8 项准入验证与 5 项基线对照记录**：
  1. **8 项必过验收样例**：① 公开旧题端到端正常接力；② 受限 AI 赛制核心建模仅派队员且消费 `allowed_bot_tasks` 白名单；③ 模型与渠道白名单路由合规；④ 独立质检隔离副本越权写原稿被拦截且零漂移；⑤ 输入版本变更时迟到旧回执仅归档不覆盖新态；⑥ 半成品接入保原稿 + 高级模型超时验通双不同保底原件回退；⑦ 数字不变但润色因果升级触发 `check-semantic` 并作废旧签核；⑧ 缺失可验签外部来源回执维持「待确认提交」、模拟回执严标 `[模拟回执]`。
  2. **5 项对照记录口径**：模型调用量、结果分布（`outcome`）与渠道分桶由 `scripts/summarize_ai_ledger.py --ledger <path>` 自动汇总（含超时与失败全分母）；端到端完成时间、各阶段等待时间、人工返工次数与关键遗漏数由 `.scratch/` 任务板与复盘日志另行记录。

### 档位 2：国赛 CUMCM（重型合规）
- **中文官方模板与必备页**：按当届官方 Word / LaTeX 模板排版，包含承诺书、编号专用页、摘要与关键词，正文及页眉页脚保持匿名（不出现校名、队名与指导教师信息）。
- **当届 AI 边界与支撑材料**：以当届全国/赛区官网正式通知为准核定 AI 使用边界与附录口径；完整整理支撑材料（源码、关键数据与结果表）并按官方命名与体积上限打包。
- **`preflight-pack` 定制**：按当届国赛排版细则配置中文 `min_font_pt`、`min_margin_pt`、页数上限、匿名禁词 `text_lint`（`match_mode: "literal"`）以及支撑材料清单与哈希核验。

### 档位 3：期刊与学位论文（标准科研合规）
- **遵循目标官方模板**：按目标期刊或学校学位办官方模板（IEEE / ACM / Springer / Elsevier / 学位 Word 或 LaTeX 模板）排版，支持通过 `primary_artifact` 指定 `.docx` / `.pdf` / `.zip` 等实际主交付件。
- **引文与审稿闭环**：核查每条引文与正文一致，修回阶段建立逐条《审稿意见回复表》（Response to Reviewers），将每条修改绑定到正文定位与新实验证据。
- **公开与伦理合规**：按目标期刊或学校要求填写数据可用性声明（Data Availability）、代码开源链接、伦理审批、利益冲突及 AI 辅助写作披露声明。

### 档位 4：日常研究与课程报告档（轻量合规）
- **显式覆盖主流程重型阶段**：依据 [competition-paper.md](competition-paper.md) 第 2 层档位覆盖规则，本档**跳过物理 Temp 沙箱、五锁正式提交签核与 `T−24h / T−12h / T−4h` 倒排熔断**。
- **坚守底线**：完整遵守 `SKILL.md` 中的 5 条全赛道通用硬底线（核清课程/作业要求、不编造数字与来源、关键结论独立抽查、如实披露 AI 使用、模型白名单）；纯手工文档交付前按需跑分区 C 模板 ① 做本地快速预检。
- **程序构建硬门禁与推荐起步配置**：凡使用程序构建脚本（如 `build_deliverables.py`）生成 Word/PDF 的项目，**必须在构建脚本末尾硬挂 `wf-gate preflight-pack`（分区 C 模板 ③），门禁零 `blocker` 后再送终审**；推荐将 Word 原生交叉引用（书签 + `REF ... \h \* MERGEFORMAT`）及 `archive_mirror` 归档镜像同步列为标准起步配置。

---

## 分区 B · 4 类方法与题型专项核验（按需勾选，可多选）

### 1. 机理与微分方程
- 量纲与单位全程一致性核查；
- 初值条件、边界条件与物理/生态约束合理性；
- 守恒律、平衡点与稳定性验证（含特征值符号与临界条件）；
- 数值离散步长或网格收敛性检验；
- 正文与主表引用的全部数值指标结构化写入结果 JSON 并提供可回链路径，避免人工转抄漂移；
- 对定理或命题中的强限定词及跨条件对比主动构造边界反例，核验充分/必要条件与光滑性等前提假设。

### 2. 统计与机器学习
- 排查数据泄漏（特征归一化、缺失值填补、特征选择均仅在训练集拟合）；
- 存在时间顺序或分组/个体相关性时，采用严格时间切分或分组交叉验证；
- 设置朴素基线（Naive / 线性 / 简单树模型）对照，客观报告真实增益；
- 报告不确定性区间、置信度或跨折方差，固定并记录随机种子与关键超参数以保证复现；
- **外硬锁 + 内契约 + 对抗反例与矢量图指纹**：原始外部输入强制 raw SHA-256 外硬锁；内部模块间若为兼容跨 OS/BLAS 1-ULP 放宽字节哈希而采用结构/数值域内契约，**须配套编写“保持宏观统计量（如均值/分位数）不变但篡改底层同源明细”的对抗反例测试**并验退出码非 `0`；PDF 矢量图件复现比对可使用 `wf-gate pdf-canonical-hash` 消除 `zlib` 压缩与元数据漂移（注明不跨不同渲染引擎字形）；
- **联合预测区间双口径披露**：报告多步或联合预测区间时，显式区分并标注跨分布族与同分布族双口径，避免单一口径误导。

### 3. 运筹与优化调度
- 硬约束可行性前置独立校验（任何解先验可行性，再评目标函数）；
- 明确约束残差容差：**目标值更优但硬约束超差的解不认定为有效改进**；
- 与标准基准算例或启发式基线对比；涉及整数或混合整数规划（MILP/MINLP）等精确求解器时，记录求解器版本、求解时间与最优性间隙（MIP gap）；
- **外硬锁 + 内契约对抗验真**：原始算例与外部参数输入强制 raw SHA-256 外硬锁；若求解器输出跨平台采用结构/数值域内契约，须配套“保持汇总指标（如目标值/均值）不变但篡改底层同源明细”的对抗反例测试并验退出码非 `0`，矢量调度图件复现比对可用 `wf-gate pdf-canonical-hash`（不跨不同渲染引擎字形）；
- **原型期异常锚点三检与前后端产能回代**：写第一版主代码前先用零成本沙盒核查「异常基数/极小分母、单期贡献 >50% 或隐含响应 >1.5× 历史峰值（触发稳健基期锚点重解并在摘要首屏并置披露）、重配后需求回代后端约束防突破产能上限」，正文禁用“防爆单/足额承接”等过度承诺词。

### 4. 综述、评价与案例分析
- 建立来源 4 态核查表（`原文已核` / `仅摘要` / `二手转引` / `待核`），核心论断仅引用原文已核来源；
- 涉及综合评价或打分模型时，明确披露权重来源、主观假设及权重扰动敏感性；
- 均衡呈现支持与反面证据及适用局限，不强行编造无依据的量化模型。

---

## 分区 C · `preflight-pack` 通用配置骨架

不同档位只需调整配置 JSON，无需改动 `scripts/workflow_gate.py` 源码（`pdf_typography` 依赖 `PyMuPDF`，缺库时门禁会报明确 blocker；`section_length_checks` 锚点按正则解析，含括号等元字符需转义，支持独立标题段与同段标签两种写法）。按阶段拆分使用：

### 模板 ①：包装与双门前快速预检（不检查尚未生成的双门与签核字段）

```json
{
  "base_dir": "<project_root>",
  "required_files": [
    { "path": "05_最终提交包/<final_artifact>.pdf", "non_empty": true }
  ],
  "pdf_typography": {
    "path": "05_最终提交包/<final_artifact>.pdf",
    "max_pages": 25,
    "page_ranges": [
      { "pages": "1-20", "min_font_pt": 11.5, "min_margin_pt": 36.0, "severity": "blocker" },
      { "pages": "21-end", "min_font_pt": 9.0, "min_margin_pt": 28.0, "severity": "warning" }
    ]
  },
  "text_lint": [
    {
      "rule_id": "NO_PLACEHOLDER_LITERAL",
      "files": ["03_科研图表与成稿/<main_source>"],
      "forbidden_patterns": ["[TODO]", "TBD", "PLACEHOLDER"],
      "match_mode": "literal",
      "severity": "blocker",
      "message": "源稿存在未清理占位符，须修复后再进双门。"
    },
    {
      "rule_id": "WARN_INTERNAL_NOTE",
      "files": ["03_科研图表与成稿/<main_source>"],
      "forbidden_patterns": ["NOTE:", "FIXME"],
      "match_mode": "literal",
      "severity": "warning",
      "message": "检测到内部批注词，建议按时间预算清理（不阻断放行）。"
    }
  ]
}
```

### 模板 ②：正式提交前签核复检（双门通过且完成人工签核后启用）

```json
{
  "base_dir": "<project_root>",
  "required_files": [
    { "path": "05_最终提交包/<final_artifact>.pdf", "non_empty": true },
    { "path": "05_最终提交包/submission-manifest.json", "non_empty": true }
  ],
  "manifest_check": {
    "path": "05_最终提交包/submission-manifest.json",
    "required_keys": ["upload_slot", "dual_gate.overall", "team_signoff.status"],
    "exclusive_keys": [
      ["human_signoff", "team_signoff"],
      ["tri_state", "tri_state_status"]
    ],
    "verify_package_files": true
  }
}
```

### 模板 ③：Word / 课程论文构建后预检配置骨架（`docx_check` + `crossref_check` + 可选 `archive_mirror`）

> 顶层 `archive_mirror` 为可选配置数组，用于核验主交付物与归档副本的字节数及 64-hex SHA-256 一致性；无归档镜像需求时删除该顶层键即可。

```json
{
  "base_dir": "<project_root>",
  "required_files": [
    { "path": "05_最终提交包/<final_artifact>.docx", "non_empty": true },
    { "path": "05_最终提交包/<final_artifact>.pdf", "non_empty": true }
  ],
  "archive_mirror": [
    {
      "source": "05_最终提交包/<final_artifact>.pdf",
      "mirror": "<archive_dir>/<final_artifact>.pdf",
      "severity": "blocker"
    }
  ],
  "docx_check": {
    "path": "05_最终提交包/<final_artifact>.docx",
    "run_officecli_validate": true,
    "officecli_bin": "officecli",
    "validate_severity": "blocker",
    "metadata_blacklist": {
      "patterns": ["<template_author>", "<template_brand>"],
      "match_mode": "literal",
      "severity": "blocker"
    },
    "xml_text_lint": [
      {
        "rule_id": "NO_RAW_LATEX_OR_PLACEHOLDER",
        "forbidden_patterns": ["[TODO]", "$$"],
        "match_mode": "literal",
        "severity": "blocker",
        "message": "Word 正文段落检出未渲染标记或占位符，须清理后重导。"
      }
    ],
    "section_length_checks": [
      {
        "rule_id": "ABSTRACT_LENGTH_RANGE",
        "start_pattern": "^摘\\s*要[：:]?",
        "end_pattern": "^关键词[：:]?",
        "min_chars": 150,
        "max_chars": 600,
        "severity": "warning"
      }
    ],
    "crossref_check": {
      "enabled": true,
      "min_bookmarks": 1,
      "min_ref_fields": 1,
      "require_mergeformat": true,
      "severity": "blocker"
    }
  },
  "pdf_typography": {
    "path": "05_最终提交包/<final_artifact>.pdf",
    "footer_check": {
      "bottom_band_pt": 62.0,
      "allowed_font_substrings": ["SimHei", "Times"],
      "min_font_pt": 8.5,
      "max_font_pt": 10.5,
      "page_ranges": "2-end",
      "require_non_empty": true,
      "severity": "blocker"
    },
    "table_integrity": {
      "caption_pattern": "^表\\s*\\d+",
      "max_pages_per_table": 1,
      "continuation_patterns": ["续表"],
      "severity": "warning"
    },
    "trailing_formula_warning": {
      "enabled": true,
      "bottom_band_pt": 85.0,
      "severity": "warning"
    },
    "crossref_check": {
      "enabled": true,
      "min_internal_links": 1,
      "check_broken_links": true,
      "check_black_link_text": true,
      "severity": "blocker"
    }
  }
}
```

### 模板 ④：v0.6 可选机械扩展键片段（按需并入 `preflight-pack` 顶层）

> 论文编译脚本应动态读取 `src/*.py` 生成附录源码，禁止手工拷贝；下述三键按需并入模板 ①/③ 顶层使用。

```json
{
  "base_dir": "<project_root>",
  "planned_method_audit": {
    "files": ["03_科研图表与成稿/<main_source>.tex"],
    "placeholder_patterns": ["\\plannedmethod{", "[PLANNED:"],
    "unimplemented_methods": ["SARIMA", "Diebold-Mariano"],
    "placeholder_severity": "blocker",
    "unimplemented_severity": "warning",
    "case_sensitive": false
  },
  "appendix_source_sync": {
    "src_dir": "02_建模与实跑代码/src",
    "appendix_tex": "03_科研图表与成稿/appendix_code.tex",
    "pdf_path": "05_最终提交包/<final_artifact>.pdf",
    "exclude_filenames": ["__init__.py"],
    "severity": "blocker"
  },
  "readme_env_fallback_check": {
    "readme_files": ["02_建模与实跑代码/README.md"],
    "uv_lock_path": "02_建模与实跑代码/uv.lock",
    "require_uv_lock": true,
    "locked_pattern": "uv sync --locked",
    "fallback_patterns": ["uv sync -p", "uv sync --python", "pip install"],
    "severity": "warning"
  }
}
```
