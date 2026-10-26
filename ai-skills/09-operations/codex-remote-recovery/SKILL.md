---
name: codex-remote-recovery
description: Use when Windows Codex cannot enable Remote Control, the phone cannot reach its host, the connection turns off automatically, or native remote WebSocket errors such as os error 10060 occur, especially with Clash or mihomo proxies. 适用于 Codex 手机远程连接失败、远程服务自动关闭、代理或 TUN 相关超时。
---

# Codex 远程连接排查与恢复

用于 Windows 桌面 Codex 与手机之间的 Remote Control。把本机运行、网络传输、原生服务认证、手机实际调用分开验证。普通聊天能用代理，不代表原生远程通道也能用。

## 按当前证据选择操作

1. **先检查。** 读取最新相关日志、当前系统代理和监听端口、Codex 进程、TUN、RemoteAccess、物理接口转发与默认路由。只要求检查时，停在只读检查。详细命令及敏感信息过滤见 [references/workflow.md](references/workflow.md)。
2. **比较网络路径。** 对同一远程入口做无登录凭据的直连/代理探测。需要时比较系统 DNS 与通过代理取得的可信 DNS 结果。使用当前端口，不沿用旧端口、IP、安装包路径或 PID。
3. **验证原生服务。** 当用户已授权继续修复，且现有服务确实失败时，使用当前 CLI 的协议 schema 确认兼容性，再运行 `scripts/probe_native_remote.py` 的临时测试。测试只给子进程设置代理，保留现有 CODEX_HOME、登录和配对；设置 ephemeral、限定时间、关闭自己创建的进程。健康服务不为取证而重启或重复注册。
4. **应用到桌面应用。** 原生测试证明代理有效后，运行 `powershell.exe -NoProfile -File scripts/Start-Codex-With-Proxy.ps1 -CheckOnly`。启动器仅在应用完整退出后打开它，代理只传给该次进程。当前会话已有重启授权时继续执行；需要关闭承载本次聊天的应用而尚未确认重启时机时，先完成启动器自检再说明中断并确认时机。先检查状态，防止重复执行已完成的重启。
5. **验证用户目标。** 查看正式桌面远程状态，并验证手机对原有电脑的实际调用。涉及路由改动时，还要联合验证哔哩哔哩、UU 远程及本次受影响的服务。每项记录 PASS / FAIL / BLOCKED / NOT_TESTED；只报告已经验证到的层级。

## 证据对应的结论

| 证据 | 可以说明什么 |
|---|---|
| 本机代理端口监听 | 本地代理进程可接受连接 |
| 远程入口 HTTP 426 或无凭据 400/401 响应 | HTTP 路径可达；不能证明 WebSocket、认证或手机成功 |
| 临时原生服务稳定 `connected` | 该测试进程的认证连接成功；正式桌面与手机仍需验证 |
| 正式桌面 connected + 手机实际调用成功 | 当前端到端验证通过；重启后的行为需另测 |

## 范围与常见误判

- 优先保留当前可用的网络。若 TUN 关闭时普通网络正常，先测试仅作用于 Codex 的代理启动方式。只有具体证据和对应授权支持时才改 DNS、TUN、转发或服务。
- `RemoteAccess` 与 `RasMan` 用途不同；不要连带停止 RasMan、HNS、SharedAccess、WSL 或 VPN。转发/RemoteAccess 被改动后延迟采样 30–45 秒，避免只看瞬时结果。
- DNS 结果不同可能涉及 CDN 或解析异常；不能仅凭差异确认污染。`SynSent` 也不能单独确定某个 URL 的失败原因。
- 不清除登录、配对或应用数据来代替网络排查；不读取或输出令牌、配对码、账户/设备标识、Cookie 或完整进程参数。辅助脚本只输出允许的诊断字段。
- Codex Sandbox 服务、Reach、Desktop Commander 都不是手机 Remote Control 服务；这些进程运行不能作为远程连接恢复证据。

脚本用法、适配方法与回退路径均在 [references/workflow.md](references/workflow.md)。
