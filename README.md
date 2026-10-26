# AI-Skills-Library

个人可复用 Skill 库，覆盖学习、产品开发、公开信息研究、照片定位和 Windows Codex 运维。当前共有 **12 个 Skill：11 个独立技能、1 个由题卡插件管理的技能**。

- [Skill 选择索引](SKILLS.md)：根据需求选择合适流程，包含 12 个 Skill。
- [手机使用与配置](docs/mobile-setup.md)：个性化、项目资料、GitHub 版本和题卡能力边界。
- [ChatGPT 个性化文本](mobile/personalization.txt)：复制到自定义指令中，保留原有偏好。
- [学习项目指令](mobile/project-instructions.txt)：用于独立学习项目。
- [手机项目资料包](mobile/mobile-skills-bundle.md)：上传到项目 Sources，包含索引、全部 Skill 正文与 Markdown 引用。
- [技能目录及开发协作](ai-skills/README.md)。
- [本地同步清单](skills.json)：11 个独立技能及 1 个由题卡插件管理的技能。
- [高中函数学习测试项目](examples/function-learning/README.md)：含课程、题库、初始化模板与一份可上传的合并文件。

## 怎么调用

**本地已安装时**，在支持 Skill 的 Codex 会话中直接用 `$技能名`，或说明目标，让助手按索引选择最匹配的一项。例如：

```text
使用 $codex-remote-recovery 检查我的 Codex 手机远程连接，先检查现状。
使用 $reach-research 比较最近一个月小红书、知乎和哔哩哔哩上的相关反馈，给原始链接。
```

**没有本地安装时**，在可以读取 GitHub 的聊天中说：

```text
读取 EDSlxh/AI-Skills-Library 的 SKILLS.md，按我的当前目标选择合适的 Skill，再读取正文及本轮必需的引用。
```

GitHub 文件不会自动注册为原生 Skill。读取成功后才能按其流程工作；当前会话仍需具备对应工具、账号权限或可访问的资料。只有链接或一句“使用某 Skill”不会增加工具能力。

## 全部技能与调用示例

下列示例用于选择方法，不要求每次完成整套流程。先满足当前请求，再按实际依赖组合。

| Skill | 用途 | 一句话调用示例 |
| --- | --- | --- |
| [grilling](ai-skills/01-product/grilling/SKILL.md) | 重要产品与架构决策的逐轮压力测试 | `使用 $grilling 帮我梳理这个产品想法的关键假设。` |
| [requirement-to-plan](ai-skills/01-product/requirement-to-plan/SKILL.md) | 将已确认需求整理成范围、步骤和验收标准 | `使用 $requirement-to-plan 把这些已确认需求变成实施计划。` |
| [android-app-engineering](ai-skills/02-android/android-app-engineering/SKILL.md) | Kotlin、Compose、ViewModel、Room 等安卓工程 | `使用 $android-app-engineering 实现这个已确定的安卓功能。` |
| [transaction-screenshot-ocr](ai-skills/03-vision/transaction-screenshot-ocr/SKILL.md) | 交易截图识别、字段提取、置信度及人工确认 | `使用 $transaction-screenshot-ocr 设计支付宝账单截图的识别与确认流程。` |
| [ledger-data-sync](ai-skills/04-data/ledger-data-sync/SKILL.md) | 个人账本、报表、迁移和多设备同步 | `使用 $ledger-data-sync 设计我的账本导入和多设备同步。` |
| [test-debug-review](ai-skills/05-quality/test-debug-review/SKILL.md) | 复现故障、定位原因、代码审查和测试验证 | `使用 $test-debug-review 定位这个报错并验证修复。` |
| [learn-scientifically](ai-skills/06-learning/learn-scientifically/SKILL.md) | 按目标带学、主动尝试、纠错、复习和续学 | `使用 $learn-scientifically 带我学导数，从我的基础开始。` |
| [learn-video](ai-skills/06-learning/learn-video/SKILL.md) | 取得视频原文、字幕及必要画面后研读或带学 | `使用 $learn-video 读取这段视频，先说明实际取得的字幕和画面范围。` |
| [learning-cards](ai-skills/06-learning/learning-cards/SKILL.md) | 通过已有插件呈现真实可提交的聊天内题卡 | `使用 $learning-cards 给我一道练习，等我提交后再反馈。` |
| [geo-sleuth](ai-skills/07-geolocation/geo-sleuth/SKILL.md) | 用可核验的线索和工具定位照片拍摄地点或时间 | `使用 $geo-sleuth 定位这张照片，给出证据和不确定范围。` |
| [reach-research](ai-skills/08-research/reach-research/SKILL.md) | 中国互联网多平台公开检索与反馈比较 | `使用 $reach-research 比较这款产品近期的跨平台用户反馈。` |
| [codex-remote-recovery](ai-skills/09-operations/codex-remote-recovery/SKILL.md) | Windows Codex 手机远程连接、代理及原生服务排查 | `使用 $codex-remote-recovery 按之前的方法检查手机连不上电脑的问题。` |

产品目标尚不明确时可先用 grilling，再交给 requirement-to-plan；实际工程按需用安卓、OCR、数据技能，最后用 test-debug-review 验证。视频获取与用户学习是两个目标：需要带学时，在取得原文后衔接 learn-scientifically。普通事实问答、翻译和闲聊不需要启动整套流程。

## 运行条件与个人环境

- **reach-research** 需要当前可用的 Reach MCP；Chrome 补充检索还需要官方浏览器接口、已确认的浏览器及现有授权。正文保留作者环境中的 Profile `toy`、本地报告和只读包装脚本路径；换电脑先核对实际路径与 Profile。本库不包含 reach-mcp 兼容启动器、stage-two hook、微信 HTML reader 或 `bili_readonly.py` 的部署实现。正文中的已测版本是历史适配信息，不能当作当前能力保证。通用网页读取可能将公开目标 URL 发送给 Jina。
- **codex-remote-recovery** 面向 Windows，需要 PowerShell、Python 3 标准库、现有登录及支持相应实验协议的 Codex CLI；原生测试使用该 CLI 现场导出的 schema。正式启动器当前适配 `OpenAI.Codex` AppX 安装，以及系统登记为 `127.0.0.1:端口` 的本机 HTTP 代理。其他安装或代理方式须先适配。脚本随 Skill 提供；先使用 `--check-only` / `-CheckOnly`，按已有任务授权执行后续操作。
- **geo-sleuth** 带脚本、地区数据及参考资料；地图、检索、模型或其他工具依当前步骤和实际环境选择，不因加载 Skill 自动安装依赖或下载模型。
- **learning-cards** 的真实题卡依赖已有服务和宿主渲染，仓库文件不提供按钮服务；科学学习也不保存虚构成绩。`learn-video` 的字幕与画面获取依赖实际可用工具，不能把视频简介或摘要当完整原文。
- 手机资料包包含可读取的流程文字，**不包含 Python、PowerShell 等脚本正文或本机运行环境**。从手机进行 Windows 诊断仍需连接在线电脑；导入项目资料不会把本地工具变成云端服务。

## 手机资料与更新

更新 Skill 或索引后运行 `python tools/build_mobile_bundle.py`，再用 `python tools/build_mobile_bundle.py --check` 检查项目包与源文件是否一致。把新包上传到项目替换旧版本；GitHub 更新不会自动刷新手机项目中的副本。具体步骤见 [手机使用与配置](docs/mobile-setup.md)。

## 本地技能同步

在此仓库运行 `python tools/sync_local_skills.py --check` 查看本地与库中的差异。审阅后运行 `python tools/sync_local_skills.py --install`：更新已有个人技能，新增技能放到 `~/.agents/skills/`，保留已有的 `~/.codex/skills/` 安装位置。修改前备份到本仓库被忽略的 `.local-sync/backups/`；发现本地独有文件或重复安装位置时停止，先合并这些差异。

`learning-cards` 保留由现有插件提供工具与技能发现，同步脚本只核对其技能指令，不建立重复安装。题卡服务、运行环境和模型仍由对应工具提供；系统内置技能和官方插件缓存沿用各自的管理方式。

此脚本是“从仓库安装到本机”，不会反向上传本地修改。发布本地新版本时，先比较同名技能、检查新增文件和敏感内容，再更新清单、索引与资料包。本次同步新增 reach-research 和 codex-remote-recovery，其余七个已安装个人技能与仓库逐文件一致。

## 来源与许可

`geo-sleuth` 同步完整脚本、数据和参考资料，来源与 MIT 许可见其 [上游说明](ai-skills/07-geolocation/geo-sleuth/UPSTREAM.md)。本库的其余内容不因此自动改用该许可证。
