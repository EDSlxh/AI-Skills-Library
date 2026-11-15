# 技能分类与选择索引

本库共有 **25 项技能、8 个分类**。按当前目标选一项，再读取完整入口及本轮必需资源。先确认依赖可用；索引不会增加工具、账号或发布权限。

## 需求与规划

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [grilling](skills/grilling/SKILL.md) | 逐轮追问，压力测试关键产品想法、需求和架构假设。 | text reasoning |

| [requirement-to-plan](skills/requirement-to-plan/SKILL.md) | 把已明确需求转成实施范围、步骤与验收标准。 | text reasoning; repository access when needed |

## 开发与质量

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [android-app-engineering](skills/android-app-engineering/SKILL.md) | 实现或修改 Kotlin / Compose 安卓应用。 | Android SDK/build toolchain when building |

| [ledger-data-sync](skills/ledger-data-sync/SKILL.md) | 设计账本数据、报表、迁移、导入导出和多设备同步。 | text reasoning; project toolchain when implementing |

| [test-debug-review](skills/test-debug-review/SKILL.md) | 复现与定位故障，审查代码，用实际测试证据验证修复。 | code/repository access; project-specific test tools |

| [transaction-screenshot-ocr](skills/transaction-screenshot-ocr/SKILL.md) | 设计交易截图 OCR、字段抽取、置信度和人工确认流程。 | image/OCR tools when implementing |

## 学习与知识管理

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [ai-study-hero](skills/ai-study-hero/SKILL.md) | 为小学生设计自学计划、任务卡、知识库和闯关学习资料。 | Python; PyYAML; optional PDF renderer; authorized textbook sources |

| [anki-card-generator](skills/anki-card-generator/SKILL.md) | 生成适合主动回忆的 Anki 闪卡，输出 simple-anki-sync 兼容格式。 | text reasoning; optional Anki/simple-anki-sync import workflow |

| [knowledge-maturity](skills/knowledge-maturity/SKILL.md) | 整理个人知识材料、审阅笔记、评估概念成熟度；升阶由人确认。 | Python, PyYAML; writable user-selected data directory |

| [learn-scientifically](skills/learn-scientifically/SKILL.md) | 按目标和基础带学，收集真实作答，纠错、复习和续学。 | text interaction; optional real learning-card service |

| [learn-video](skills/learn-video/SKILL.md) | 取得视频原文、字幕及必要画面后，研读或衔接学习。 | actual video/subtitle/browser tools; optional ASR only as allowed by the entry |

| [learning-cards](skills/learning-cards/SKILL.md) | 在支持服务的聊天中呈现真实可提交题卡并核对作答。 | MCP Apps-compatible host and learning-card service; renderer/service not bundled |

## 检索与证据研究

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [agent-reach](skills/agent-reach/SKILL.md) | 跨平台搜索、读帖、评论、字幕与渠道管理；优先已有公开工具。 | shell, network, Agent Reach CLI; browser actions also require its supported browser bridge |

| [geo-sleuth](skills/geo-sleuth/SKILL.md) | 用图像、地图与可验证线索推断照片地点或拍摄时间。 | uv/Python; map/search/browser tools; optional model dependencies |

| [reach-research](skills/reach-research/SKILL.md) | 跨中国互联网平台检索、比较证据，给出可核验的原始链接。 | reach MCP; optional authorized browser; installation-specific wrappers are not bundled |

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

| [claude-guardian](skills/claude-guardian/SKILL.md) | 准备 Claude 账号与网络环境，检查出口、代理、防火墙及运行故障。 | Python; optional OS/network administration tools; target-service account |

| [codex-remote-recovery](skills/codex-remote-recovery/SKILL.md) | 排查 Windows Codex 手机远程连接与代理相关故障。 | Windows, PowerShell, Python, compatible Codex CLI; target is Codex, caller can be another agent |

## 电脑操作与任务编排

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [orca-cli](skills/orca-cli/SKILL.md) | 管理 Orca 工作树、终端、仓库上下文和内置浏览器。 | Orca application and orca CLI |

| [orca-computer-use](skills/orca-computer-use/SKILL.md) | 通过 Orca 操作可见的桌面应用与外部浏览器。 | Orca computer API/CLI and visible desktop session |

| [orca-linear](skills/orca-linear/SKILL.md) | 通过 Orca 读取、维护 Linear 工单及工作流状态。 | Orca CLI, authorized Linear connection |

| [orchestration](skills/orchestration/SKILL.md) | 在 Orca 中派发、监督并收回独立工作代理的结果。 | Orca worker/dispatch capabilities; selected agent installed |

## 常见任务如何组合

- 想法尚未明确：grilling → requirement-to-plan；工程操作后用 test-debug-review 验证。
- 学习主题：learn-scientifically；视频材料先用 learn-video；制作儿童自学资料用 ai-study-hero。
- 原始平台内容获取用 agent-reach；跨来源证据研究用 reach-research，两者依赖不同工具链。
- 笔记与理解层级用 knowledge-maturity；生成 Anki 闪卡用 anki-card-generator；真实聊天题卡用 learning-cards，需已有服务。
- Markdown 排版导出 PDF 用 pandoc-pdf-generation；从已有 PDF 提取结构用 pdf-process-mineru。

远程加载方法见 [AI-USAGE.md](AI-USAGE.md)。本机共享链接与 GitHub 同步见 [LOCAL-SETUP.md](LOCAL-SETUP.md)。机器清单为 [skills.json](skills.json)。
