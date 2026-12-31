# 技能分类与选择索引

本库共有 **46 项技能、8 个分类**。按当前目标选一项，再读取完整入口及本轮必需资源。先确认依赖可用；索引不会增加工具、账号或发布权限。

## 需求与规划

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [domain-modeling](skills/domain-modeling/SKILL.md) | 构建与打磨项目领域模型，维护 GLOSSARY.md 与架构决策记录（ADR）。 | text reasoning; repository file read/write |
| [grill-with-docs](skills/grill-with-docs/SKILL.md) | 通过追问打磨方案设计，并在过程中同步沉淀 ADR 与术语表文档。 | text reasoning; repository file read/write |
| [grilling](skills/grilling/SKILL.md) | 逐轮追问，压力测试关键产品想法、需求和架构假设。 | text reasoning |
| [prototype](skills/prototype/SKILL.md) | 构建可抛弃式最小原型，快速验证状态模型、核心逻辑或界面方向。 | repository/sandbox file write; optional local runtime |
| [requirement-to-plan](skills/requirement-to-plan/SKILL.md) | 把已明确需求转成实施范围、步骤与验收标准。 | text reasoning; repository access when needed |
| [to-questionnaire](skills/to-questionnaire/SKILL.md) | 把尚无法自行决断的问题整理成结构化问卷交由他人填写拍板。 | text reasoning |
| [to-spec](skills/to-spec/SKILL.md) | 将当前已充分讨论的对话直接整合为规格说明书并发布至项目工单系统。 | text reasoning; optional issue tracker integration |
| [to-tickets](skills/to-tickets/SKILL.md) | 将方案或规格拆解为带阻塞依赖关系的曳光弹式可执行工单。 | text reasoning; local file or issue tracker access |
| [wayfinder](skills/wayfinder/SKILL.md) | 将超单会话的大型工作规划为共享决策工单地图，逐个消解直至路径清晰。 | text reasoning; issue tracker or local ticket files |

## 开发与质量

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [code-review](skills/code-review/SKILL.md) | 按 Standards 与 Spec 双轴并行独立审查分支、PR 或工作区改动。 | git repository access; optional subagent support |
| [codebase-design](skills/codebase-design/SKILL.md) | 提供深模块设计与接口边界划分词汇，提升代码可测性与 AI 可导航性。 | text reasoning; repository access |
| [concise-gemini-coding](skills/concise-gemini-coding/SKILL.md) | 为 Python 和 PowerShell 改动提供精简编码约束、交接前检查和升级判断。 | Python 3.10+ standard library; bundled precheck script and tests |
| [diagnosing-bugs](skills/diagnosing-bugs/SKILL.md) | 针对疑难故障与性能回归执行系统化诊断循环，定位根因。 | repository access; project test/debug tools; optional shell script |
| [impeccable](skills/impeccable/SKILL.md) | 通过 Impeccable 4.9.0 技能和单独获取的固定引擎进行 UI 设计与检查。 | Impeccable engine 0.1.23 from the official release; bundled launchers and supporting browser scripts |
| [implement](skills/implement/SKILL.md) | 依据已确认规格文档或工单列表落地代码实现。 | repository read/write; project build and test toolchain |
| [implement-spec](skills/implement-spec/SKILL.md) | 将 /to-spec 与 /to-tickets 产出的规格和任务卡片逐步实现为代码。 | repository read/write; project build and test toolchain |
| [improve-codebase-architecture](skills/improve-codebase-architecture/SKILL.md) | 扫描代码库发掘模块深化重构机会，输出可视化 HTML 报告并逐项敲定方案。 | repository read access; file write for HTML report |
| [retro](skills/retro/SKILL.md) | 对一次开发会话或里程碑进行结构化复盘，提炼改进动作与反模式。 | text reasoning; session/repository context |
| [setup-matt-pocock-skills](skills/setup-matt-pocock-skills/SKILL.md) | 为目标仓库一次性初始化工单追踪、分诊标签词表与领域文档布局。 | repository read/write; optional GitHub/GitLab issue tracker |
| [tdd](skills/tdd/SKILL.md) | 以垂直切片红-绿-重构循环开展测试驱动开发与集成测试验证。 | repository read/write; project test runner |
| [test-debug-review](skills/test-debug-review/SKILL.md) | 复现与定位故障，审查代码，用实际测试证据验证修复。 | code/repository access; project-specific test tools |
| [triage](skills/triage/SKILL.md) | 按状态机对 Issue 与外部 PR 进行分类、复现核验、追问并输出代理简报。 | issue tracker/PR read-write access |
| [writing-for-agents](skills/writing-for-agents/SKILL.md) | 编写与瘦身面向 Agent 的技能文档、AGENTS.md 与 CLAUDE.md 规范。 | text reasoning; markdown file read/write |

## 学习与知识管理

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [anki-card-generator](skills/anki-card-generator/SKILL.md) | 生成适合主动回忆的 Anki 闪卡，输出 simple-anki-sync 兼容格式。 | text reasoning; optional Anki/simple-anki-sync import workflow |
| [knowledge-maturity](skills/knowledge-maturity/SKILL.md) | 整理个人知识材料、审阅笔记、评估概念成熟度；升阶由人确认。 | Python, PyYAML; writable user-selected data directory |
| [learn-scientifically](skills/learn-scientifically/SKILL.md) | 按目标和基础带学，收集真实作答，纠错、复习和续学。 | text interaction; optional real learning-card service |
| [learn-video](skills/learn-video/SKILL.md) | 取得视频原文、字幕及必要画面后，研读或衔接学习。 | actual video/subtitle/browser tools; optional ASR only as allowed by the entry |
| [learning-cards](skills/learning-cards/SKILL.md) | 在支持服务的聊天中呈现真实可提交题卡并核对作答。 | MCP Apps-compatible host and learning-card service; renderer/service not bundled |
| [teach](skills/teach/SKILL.md) | 在当前工作区内按任务卡与学习记录渐进式讲授新技能或概念。 | text interaction; workspace file read/write |
| [wait-what](skills/wait-what/SKILL.md) | 当上一条解释没听懂时立刻停下，用更直观清晰的方式重新讲明白。 | text interaction |

## 检索与证据研究

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [agent-reach](skills/agent-reach/SKILL.md) | 跨平台搜索、读帖、评论、字幕与渠道管理；优先已有公开工具。 | shell, network, Agent Reach CLI; browser actions also require its supported browser bridge |
| [cnki-scholar](skills/cnki-scholar/SKILL.md) | 搜索中英文学术论文，覆盖中文数据库与 OpenAlex/Crossref 元数据及引文生成。 | network access (OpenAlex/Crossref APIs); optional browser |
| [reach-research](skills/reach-research/SKILL.md) | 跨中国互联网平台检索、比较证据，给出可核验的原始链接。 | reach MCP; optional authorized browser; installation-specific wrappers are not bundled |
| [research](skills/research/SKILL.md) | 围绕一手高可信来源调研技术问题或 API 事实，并将结论沉淀为仓库 Markdown。 | file read/write; web/docs search tools |

## 文档与办公

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [officecli](skills/officecli/SKILL.md) | 通过 officecli 创建、检查和修改 Word、Excel、PowerPoint 文件。 | officecli executable; optional specialized skills reported by the tool |
| [pandoc-pdf-generation](skills/pandoc-pdf-generation/SKILL.md) | 通过 Pandoc、XeLaTeX 从 Markdown 制作带排版、目录与参考文献的 PDF。 | Bash, Pandoc, XeLaTeX and needed fonts; bundled shell/LaTeX/Lua assets |
| [pdf-process-mineru](skills/pdf-process-mineru/SKILL.md) | 使用本地 MinerU 将 PDF 解析为 Markdown、JSON 与图像等结构化结果。 | Python and installed MinerU/runtime/models; local script/pdf_parser.py |

## 图解与可视化

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [archify](skills/archify/SKILL.md) | 将系统、过程或说明制作成可浏览的独立 HTML 图解。 | Node.js; package dependencies; optional browser for visual verification |

## 账号环境与运维

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [wizard](skills/wizard/SKILL.md) | 生成交互式 Bash 向导，引导人类完成凭据配置、云控制台或一次性切换步骤。 | Bash shell; bundled template.sh |

## 电脑操作与任务编排

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |
| [ego-browser](skills/ego-browser/SKILL.md) | 使用 ego lite CLI 浏览网页、操作界面并做浏览器验真。此包为上游公开版 2.3.0。 | ego lite runtime and ego-browser CLI; platform install scripts |
| [handoff](skills/handoff/SKILL.md) | 将当前长会话压缩整理为可供下游代理直接接续的结构化交接文档。 | text reasoning; file write when saving handoff |
| [orca-cli](skills/orca-cli/SKILL.md) | 管理 Orca 工作树、终端、仓库上下文和内置浏览器。 | Orca application and orca CLI |
| [orca-computer-use](skills/orca-computer-use/SKILL.md) | 通过 Orca 操作可见的桌面应用与外部浏览器。 | Orca computer API/CLI and visible desktop session |
| [orca-linear](skills/orca-linear/SKILL.md) | 通过 Orca 读取、维护 Linear 工单及工作流状态。 | Orca CLI, authorized Linear connection |
| [orchestration](skills/orchestration/SKILL.md) | 在 Orca 中派发、监督并收回独立工作代理的结果。 | Orca worker/dispatch capabilities; selected agent installed |
| [start-workflow](skills/start-workflow/SKILL.md) | 唯一总控工作流渐进入口（「启动工作流」v0.7.0），含小任务快车道及竞赛论文、软件与插件开发、重大选择决策三大完备赛道。 | file read/write; optional Orca CLI decision cards and multi-agent workers |
## 常见任务如何组合

- 不确定该串联哪些技能或启动多阶段大项目（含竞赛论文写作）：直接用唯一总控入口 start-workflow（「启动工作流」），按体量与赛道渐进加载对应细则与底层技能。

- 想法尚未明确：grilling → requirement-to-plan；工程操作后用 test-debug-review 验证。
- 证据闭环质量保障：高风险改动前用 blast-radius，性能/数模提速宣称前用 benchmark-checklist，项目专属验收用 create-verification-skill，长任务决策留痕用 show-me-your-work。
- 学习主题：learn-scientifically；视频材料先用 learn-video。
- 原始平台内容获取用 agent-reach；跨来源证据研究用 reach-research，两者依赖不同工具链。
- 笔记与理解层级用 knowledge-maturity；生成 Anki 闪卡用 anki-card-generator；真实聊天题卡用 learning-cards，需已有服务。
- Markdown 排版导出 PDF 用 pandoc-pdf-generation；从已有 PDF 提取结构用 pdf-process-mineru。

远程加载方法见 [AI-USAGE.md](AI-USAGE.md)。本机共享链接与 GitHub 同步见 [LOCAL-SETUP.md](LOCAL-SETUP.md)。机器清单为 [skills.json](skills.json)。
