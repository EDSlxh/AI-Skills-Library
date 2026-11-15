# 本地主库、Agent 链接与 GitHub 同步

本库可以同时作为 Git 工作副本和所有本机 Agent 的唯一个人技能来源。分类保存在索引中，运行时通过目录链接复用同一份文件。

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

表中的独立安装入口使用 Windows Junction 指向同一主库的 skills/。新增或修改一个主库技能，各链接立即看到同一份内容。原 `.codex/skills` 中的两项个人技能已纳入共享入口，系统 `.system` 和插件缓存沿用各自管理器；不要再在两个 Codex 扫描根中放同名个人入口。

Orca 在本机启动的 CLI 读取相应用户目录。WSL、容器、远端账号需要在实际执行环境建立挂载或链接，Windows Junction 不会自动变成远程共享。旧会话若没刷新技能列表，可新开会话；发现技能不等于工具、账号或渲染服务已经具备。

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
