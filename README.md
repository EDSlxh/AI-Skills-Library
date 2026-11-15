# AI-Skills-Library

个人维护的通用 Agent Skills 技能库，收集可复用的工作方法、脚本与参考资料。技能入口采用 [Agent Skills 开放规范](https://agentskills.io/specification)，不要求由某一个 AI 平台来调用。具体业务工具、操作系统和服务依赖按技能单独说明。

当前主库收录 **25 项技能，分为 8 类**。这是主库清单数量，不代表电脑全部已安装技能；主库外的独有入口会单独提示，不因位置或用途相近就判为重复。

| 分类 | 数量 | 内容 |
| --- | ---: | --- |
| 需求与规划 | 2 | 想法压力测试、需求到计划 |
| 开发与质量 | 4 | Android、账本同步、截图 OCR、测试调试 |
| 学习与知识管理 | 6 | 自学资料、概念成熟度、科学带学、视频学习、题卡 |
| 检索与证据研究 | 3 | Agent Reach、多平台研究、照片定位 |
| 文档与办公 | 3 | officecli、Pandoc PDF、MinerU 解析 |
| 图解与可视化 | 1 | Archify |
| 账号环境与运维 | 2 | Claude 环境、Codex 远程连接 |
| 电脑操作与任务编排 | 4 | Orca CLI、桌面操作、Linear、工作代理 |

## 从哪里开始

- **人阅读**：[SKILLS.md](SKILLS.md) 按任务选技能。
- **其他 AI 读取**：[AI-USAGE.md](AI-USAGE.md) 说明发现、选择、加载、依赖判断与调用方式。
- **程序读取**：[skills.json](skills.json) 提供名称、用途、分类、入口、依赖、来源与合并状态。
- **维护仓库**：[AGENTS.md](AGENTS.md) 和 [CONTRIBUTING.md](CONTRIBUTING.md)。
- **来源与兼容性**：[docs/SOURCES.md](docs/SOURCES.md)；本次合并见 [docs/SYNC-2026-11-15.md](docs/SYNC-2026-11-15.md)。

本机统一主库、Agent 链接与后续同步见 [LOCAL-SETUP.md](LOCAL-SETUP.md)。

## 怎么使用

把以下文字发给具备 GitHub/网页读取能力的 AI：

```text
请读取 https://github.com/EDSlxh/AI-Skills-Library/blob/main/AI-USAGE.md，
根据我的任务选择技能，再读取其 SKILL.md 和本轮必要引用。先核对工具依赖，
按实际取得的结果工作；不要一次加载全库，也不要把读取文档当成已安装工具。
我的任务是：……
```

支持原生技能发现的客户端，可将选中技能的整个 `skills/<name>/` 目录复制到该客户端支持的技能目录。不同宿主的发现路径、调用语法和权限不同；`$技能名` 仅在客户端支持时使用。也可让 AI 显式读取入口后按其流程工作。

例如：需要 YouTube 字幕或站内内容时选 `agent-reach`；需要依据真实作答带学时选 `learn-scientifically`；需要架构图解时选 `archify`。加载技能不会自动获得外部服务或浏览器权限。

## 目录结构

```text
skills/<name>/SKILL.md    # 每个技能唯一的可发现入口
  scripts/               # 可选脚本
  references/            # 按需读取的资料
  assets/                # 模板和资源
skills.json              # 当前机器可读索引
SKILLS.md                # 当前分类与选择索引
AI-USAGE.md              # 给任意 AI 的使用协议
llms.txt                 # 远程读取导航
tools/                   # 检查与资料包生成工具
docs/                    # 来源、维护和历史说明
mobile/                  # 可选的宿主适配与上传资料包
examples/                # 保留的学习示例
```

分类只存在于索引中，不因分类复制技能。`ai-skills/` 旧目录已迁移至 `skills/`，历史版本可从 Git 历史取回。原有 examples、materials、backups、手机配置等独有内容保留。

## 兼容性与边界

“平台中立”指调用者不必是某一个 AI 产品；不代表所有技能均无依赖或跨操作系统可执行。Orca 技能需要 Orca，officecli 需要该 CLI，learning-cards 需要真实题卡服务和支持的渲染宿主，reach-research 需要独立 Reach MCP。Codex/Claude 是部分技能处理的业务目标，不是本库统一指定的调用者。

本轮完成格式、目录和索引验证，未在多个 AI 宿主逐项重跑全部业务流程。Agent Reach 入库不代表平台限制已解除；字幕、评论、正文应按实际动作结果核验。不要发布 Cookie、浏览器配置、令牌或个人学习记录。

## 验证与更新

```bash
python -m pip install -r requirements-validation.txt
python -X utf8 tools/validate_library.py
python tools/build_mobile_bundle.py
python tools/build_mobile_bundle.py --check
python tools/build_function_project.py --check
```

官方验证器固定到具体 Git 提交。更新技能后同步 `skills.json`、`SKILLS.md` 和可选资料包。`tools/sync_local_skills.py --check` 是已有本机安装比较工具；不带写入选项时只比较，使用 `--install` 会修改本机安装，请按其帮助和当前任务授权执行。本次上传没有反向改动已安装技能。

## 许可

本库为混合来源集合，不对全部内容统一套用一个许可证。Agent Reach、Archify、geo-sleuth 保留各自 MIT 许可；claude-guardian 保留 GPL 文本与资料署名。其他条目的原始声明、来源和待确认事项见 [来源表](docs/SOURCES.md)。可被 AI 读取、格式合规与允许自由再分发是不同条件，不能相互推定。
