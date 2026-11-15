# 本地主库、Agent 链接与 GitHub 同步

本库可以同时作为 Git 工作副本和已纳管个人技能的统一来源。分类保存在索引中，运行时通过目录链接复用同一份文件。主库之外可以存在独立安装的其他技能；目录位置本身不能证明重复，也不是删除依据。

## 当前 Windows 布局

当前主库位于 `D:\AI-Home\Skills\AI-Skills-Library`，真实技能位于它的 `skills/`。这是当前电脑的选择，不是其他用户必须采用的绝对路径。

| Agent 或入口 | 用户级目录（相对用户主目录） |
| --- | --- |
| Codex 桌面端、Codex CLI、通用发现 | `.agents/skills` |
| Claude Code | `.claude/skills` |
| Cursor | `.cursor/skills` |
| Gemini CLI | `.agents/skills`，不另设 `.gemini/skills`，避免双重发现 |
| Antigravity / Antigravity CLI | `.gemini/config/skills` |
| GitHub Copilot | `.copilot/skills` |
| OpenCode | `.config/opencode/skills` |
| Qoder CN | `.qoder-cn/skills` |
| Qwen Code | `.qwen/skills` |
| Trae CN | `.trae-cn/skills` |
| ZCode | `.zcode/skills` |

表中的独立安装入口使用 Windows Junction 指向同一主库的 skills/。新增或修改一个主库技能，各链接立即看到同一份内容。迁移时，原 `.codex/skills` 中的 `codex-remote-recovery`、`reach-research` 两项已纳入共享入口；这不是要求清空整个 `.codex/skills`。系统 `.system` 和插件缓存沿用各自管理器。独立的其他技能可以保留。

Orca 在本机启动的 CLI 读取相应用户目录。WSL、容器、远端账号需要在实际执行环境建立挂载或链接，Windows Junction 不会自动变成远程共享。旧会话若没刷新技能列表，可新开会话；发现技能不等于工具、账号或渲染服务已经具备。

## 怎样判断重复

先读取 SKILL.md 的 `name`、用途和工具依赖，再比较实际解析后的文件路径。不能仅凭“都操作 Linear”或“位于 .codex/skills”判断重复，更不能据此自动删除。

| 情况 | 审计含义 | 处理方式 |
| --- | --- | --- |
| 同名技能位于两份不同的真实文件中 | 同名实体重复，需要比较内容 | 查清差异并按当前用户授权合并，不直接删其中一份 |
| 多个目录链接解析到同一份文件 | 共享同一实体；可能另有重复发现提示 | 按实际客户端的发现结果调整冗余入口，不删除源文件 |
| 名称不同，仅目标服务或部分用途相同 | 不能据此认定为重复 | 核对具体流程与依赖后分别保留 |
| 主库清单以外的独有技能 | 未纳入主库管理，不属于重复 | 显示提示；迁移、入库或删除需要符合用户请求 |

### 已核对的 Linear 示例

- `linear`：独立安装在 `~/.codex/skills/linear/`，通过 Linear MCP 管理工单、项目和团队工作流。
- `orca-linear`：主库中的另一项技能，通过 Orca CLI 完成 Linear 工单流程。

两项的名称、正文和工具依赖不同，均应保留。此次复核时，主库仍是 25 项，另有主库外的 `linear` 1 项，共发现 26 项个人技能；真实重复为 0。这里的 25 是主库清单数量，不是电脑全部技能数量。用户已选择保留 `linear`，本次没有移动、覆盖或删除它。

`audit_local_skills.py` 的 `library_skills` 表示主库清单数量，`personal_skills` 表示此次扫描发现的个人技能名称数量，`duplicate_real_copies` 才是同名不同实体的集合。`out_of_library_skills` 和对应 warnings 是未纳管提示，不是删除清单；不会单独导致审计失败。

## 日常编辑

直接编辑主库的 skills/<name>/。不要在 Agent 路径上执行会删除链接并重建实体目录的安装流程；第三方安装器若改变布局，审计工具会报告偏离。系统与插件自带技能不属于这 25 项个人技能的去重范围。

当前电脑的精确链接与备份路径保存在被 Git 忽略的 `.local/agent-links.json`。迁移前内容已压缩备份，并校验每个归档文件的 SHA256；备份是历史恢复资料，不参与技能发现。

## 验证与同步

使用装有 requirements-validation.txt 的 Python 环境：

```bash
python -X utf8 tools/audit_local_skills.py
python -X utf8 tools/validate_library.py --write-lock
python tools/build_mobile_bundle.py
python tools/build_function_project.py
python -X utf8 tools/sync_github.py --check
```

审阅 git diff 和暂存内容后，明确执行提交与普通快进推送：

```bash
python -X utf8 tools/sync_github.py --push --message "Update personal skills"
```

sync_github 默认只验证并显示状态；只有 --push 才获取远端基线、提交当前仓库改动并推送。它不强制推送，遇到远端分支无法快进、格式失败、内容锁过期或资料包过期即停止。不要把密码、Cookie、会话数据或个人任务材料放入可提交目录。

主库在当前电脑移动时，先核对所有链接目标，再迁移；仅修改 Git remote 不会改变本地目录。新电脑可先 clone 本仓库，再按实际 Agent 的文档建立目录链接。普通 Git 历史与压缩备份会保存旧版本，不属于重复的活动安装。

## 当前 Windows 一步入口

主库根目录的 `Sync-GitHub.ps1` 默认只检查；执行 `./Sync-GitHub.ps1 -Push -Message "Update personal skills"` 才提交并推送。本机验证 Python 的位置保存在被忽略的 `.local/runtime.json`，其他电脑可自行配置，未配置时使用 PATH 中的 python。
