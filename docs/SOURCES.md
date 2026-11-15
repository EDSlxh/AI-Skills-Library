# 来源、许可与兼容性

以下是收录时可核对的来源信息，不是对所有内容的统一再授权。未提供固定上游版本的本地包，以 catalog/content-lock.json 的内容哈希定位。

| 技能 | 来源 | 许可记录 | 依赖类型 |
| --- | --- | --- |
| [agent-reach](../skills/agent-reach/SKILL.md) | [来源](https://github.com/Panniantong/Agent-Reach/tree/v1.6.1) | MIT; skills/agent-reach/LICENSE | cli-dependent |
| [ai-study-hero](../skills/ai-study-hero/SKILL.md) | 本机独立安装版本；来源记录待补充 | 入口声明 MIT；本地包未附完整许可证文本 | scripts-dependent |
| [android-app-engineering](../skills/android-app-engineering/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库内容；未统一再许可 | methodology |
| [archify](../skills/archify/SKILL.md) | [来源](https://github.com/tt-a1i/archify) | MIT and bundled third-party notices | scripts-dependent |
| [claude-guardian](../skills/claude-guardian/SKILL.md) | 本机独立安装版本；来源记录待补充 | GPL-3.0 text bundled; source materials retain their individual notices | scripts-dependent |
| [codex-remote-recovery](../skills/codex-remote-recovery/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库内容；未统一再许可 | target-specific |
| [geo-sleuth](../skills/geo-sleuth/SKILL.md) | [来源](https://github.com/EDSlxh/AI-Skills-Library/blob/main/skills/geo-sleuth/UPSTREAM.md) | MIT; bundled LICENSE and UPSTREAM.md | scripts-dependent |
| [grilling](../skills/grilling/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库中文适配；未统一再许可 | methodology |
| [knowledge-maturity](../skills/knowledge-maturity/SKILL.md) | 本机独立安装版本；来源记录待补充 | 随 ai-study-hero 收录；未单独声明 | scripts-dependent |
| [learn-scientifically](../skills/learn-scientifically/SKILL.md) | 原仓库保留 | 保留远端原内容；未统一再许可 | methodology |
| [learn-video](../skills/learn-video/SKILL.md) | 原仓库保留 | 保留远端原内容；未统一再许可 | adapter-dependent |
| [learning-cards](../skills/learning-cards/SKILL.md) | 原仓库保留 | 保留远端原内容；未统一再许可 | adapter-dependent |
| [ledger-data-sync](../skills/ledger-data-sync/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库内容；未统一再许可 | methodology |
| [officecli](../skills/officecli/SKILL.md) | [来源](https://officecli.ai) | 本地入口未声明；上游许可另查 | cli-dependent |
| [orca-cli](../skills/orca-cli/SKILL.md) | [来源](https://orca.dev/docs) | 本地入口未声明 | cli-dependent |
| [orca-computer-use](../skills/orca-computer-use/SKILL.md) | [来源](https://orca.dev/docs) | 本地入口未声明 | cli-dependent |
| [orca-linear](../skills/orca-linear/SKILL.md) | [来源](https://orca.dev/docs) | 本地入口未声明 | cli-dependent |
| [orchestration](../skills/orchestration/SKILL.md) | [来源](https://orca.dev/docs) | 本地入口未声明 | cli-dependent |
| [reach-research](../skills/reach-research/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库内容；未统一再许可 | adapter-dependent |
| [requirement-to-plan](../skills/requirement-to-plan/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库内容；未统一再许可 | methodology |
| [test-debug-review](../skills/test-debug-review/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库内容；未统一再许可 | methodology |
| [transaction-screenshot-ocr](../skills/transaction-screenshot-ocr/SKILL.md) | 本机独立安装版本；来源记录待补充 | 原仓库内容；未统一再许可 | methodology |
## 收录说明

Agent Reach 为 1.6.1 的技能入口与三个引用，附其 v1.6.1 上游 MIT LICENSE；不收录已安装程序、浏览器配置与网站会话。Archify 的 skill-release.json 声明版本 3.2.0，保留 LICENSE、THIRD_PARTY_NOTICES 和资源自带许可。geo-sleuth 保留已有 UPSTREAM.md 和 LICENSE。claude-guardian 保留 GPL-3.0 文本及 sources/manifest.json 中的各资料声明，资料声明不替代第三方条款。

未把 Codex 系统技能、官方商业/服务插件缓存整包收录。它们属于各自安装与分发渠道，原有盘点不能当作可移植技能发布包清单。

knowledge-maturity 原来是 ai-study-hero 内嵌入口，现独立收录且统一了 frontmatter。母技能保留内嵌运行模块，但不再保留嵌套 SKILL.md，避免重复发现；两个包可分别安装，模块来源相同。

reach-research 的个人浏览器名与固定本机路径已改为明确的当前环境配置；独立 MCP 与只读包装器不随库提供。geo-sleuth 的文档资源变量改为 SKILL_ROOT，可由任意宿主解析。除这些包装规范化，不把本地旧版替换成不同的上游新版。

## 本地包缺少的上游附件

ai-study-hero 本地独立包未包含上游 SPEC.md、docs/target-audience.md 与四张家长指南示意插图。已将无效链接改为明确的缺失说明，保留图注；没有生成或冒充这些附件。claude-guardian 的历史资料 S04 内 LICENSE/CONTRIBUTING 相对链接已指回该资料注明的上游仓库，并更新随包来源记录。Archify 文中的 /abs/path/ 是交付链接语法示例，不是本库附件。

## 本次保留的 Qoder CN 独有技能

- **anki-card-generator**：[来源](https://github.com/majiayu000/claude-skill-registry-data/tree/main/data/anki-card-generator-niracler-skill)；保留本地 metadata.json 来源；本地包未附许可证。text reasoning; optional Anki/simple-anki-sync import workflow。
- **pandoc-pdf-generation**：[来源](https://github.com/terrylica/cc-skills/tree/main/plugins/doc-tools/skills/pandoc-pdf-generation)；保留本地技能及资源；本地包未附独立许可证。Bash, Pandoc, XeLaTeX and needed fonts; bundled shell/LaTeX/Lua assets。
- **pdf-process-mineru**：[来源](https://github.com/openclaw/skills/commit/4144bd1feecc70741c9e1c619240ba52b7a67777)；保留 _meta.json 中的作者与版本来源；本地包未附独立许可证。Python and installed MinerU/runtime/models; local script/pdf_parser.py。
