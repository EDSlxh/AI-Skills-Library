# 技能分类与选择索引

本库共有 **22 项技能、8 个分类**。按当前目标选一项，再读取完整入口及本轮必需资源。先确认依赖可用；索引不会增加工具、账号或发布权限。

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

| [transaction-screenshot-ocr](skills/transaction-screenshot-ocr/SKILL.md) | 设计交易截图 OCR、字段抽取、置信度和人工确认流程。 | image/OCR tools when implementing |

| [test-debug-review](skills/test-debug-review/SKILL.md) | 复现与定位故障，审查代码，用实际测试证据验证修复。 | code/repository access; project-specific test tools |

## 学习与知识管理

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [ai-study-hero](skills/ai-study-hero/SKILL.md) | 为小学生设计自学计划、任务卡、知识库和闯关学习资料。 | Python; PyYAML; optional PDF renderer; authorized textbook sources |

| [knowledge-maturity](skills/knowledge-maturity/SKILL.md) | 整理个人知识材料、审阅笔记、评估概念成熟度；升阶由人确认。 | Python, PyYAML; writable user-selected data directory |

| [learn-scientifically](skills/learn-scientifically/SKILL.md) | 按目标和基础带学，收集真实作答，纠错、复习和续学。 | text interaction; optional real learning-card service |

| [learn-video](skills/learn-video/SKILL.md) | 取得视频原文、字幕及必要画面后，研读或衔接学习。 | actual video/subtitle/browser tools; optional ASR only as allowed by the entry |

| [learning-cards](skills/learning-cards/SKILL.md) | 在支持服务的聊天中呈现真实可提交题卡并核对作答。 | MCP Apps-compatible host and learning-card service; renderer/service not bundled |

## 检索与证据研究

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [agent-reach](skills/agent-reach/SKILL.md) | 跨平台搜索、读帖、评论、字幕与渠道管理；优先已有公开工具。 | shell, network, Agent Reach CLI; browser actions also require its supported browser bridge |

| [reach-research](skills/reach-research/SKILL.md) | 跨中国互联网平台检索、比较证据，给出可核验的原始链接。 | reach MCP; optional authorized browser; installation-specific wrappers are not bundled |

| [geo-sleuth](skills/geo-sleuth/SKILL.md) | 用图像、地图与可验证线索推断照片地点或拍摄时间。 | uv/Python; map/search/browser tools; optional model dependencies |

## 文档与办公

| 技能 | 何时使用 | 依赖范围 |
| --- | --- | --- |

| [officecli](skills/officecli/SKILL.md) | 通过 officecli 创建、检查和修改 Word、Excel、PowerPoint 文件。 | officecli executable; optional specialized skills reported by the tool |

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

- 想法尚未明确：grilling → requirement-to-plan；开发阶段按需补工程技能，再用 test-debug-review 验证。
- 学习一个主题：learn-scientifically；材料来自视频时先用 learn-video，儿童自学资料制作可用 ai-study-hero。
- 从平台获取原始内容：agent-reach；跨来源比较与证据研究：reach-research。两者是独立工具链，不能互相假定已安装。
- 文字理解度和笔记审阅：knowledge-maturity；真实互动题卡：learning-cards，需现有服务，不用 Markdown 冒充已提交。
- 原生宿主不支持题卡或 Orca 时，说明依赖缺口；不假定当前 AI 自带这些接口。

路径相对于仓库根目录。远程读取、安装与上下文加载方法见 [AI-USAGE.md](AI-USAGE.md)；机器可读元数据见 [skills.json](skills.json)。
