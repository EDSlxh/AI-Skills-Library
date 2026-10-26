# Windows 现场检查与代理恢复

## 只读检查

先记录客户端时间。以下命令按需要选择，不必每次全部运行。

```powershell
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' |
  Select-Object ProxyEnable,ProxyServer
Get-CimInstance Win32_Process |
  Where-Object { $_.Name -eq 'codex.exe' -and $_.CommandLine -match 'app-server' } |
  Select-Object ProcessId,ParentProcessId,ExecutablePath
Get-Service RemoteAccess,RasMan |
  Select-Object Name,Status,StartType
Get-NetIPInterface |
  Where-Object ConnectionState -eq Connected |
  Select-Object InterfaceAlias,AddressFamily,Forwarding,InterfaceMetric
Get-NetRoute -DestinationPrefix '0.0.0.0/0','::/0' |
  Select-Object InterfaceAlias,DestinationPrefix,NextHop,RouteMetric
```

由当前代理地址查对应监听及进程，避免默认认为是 7890 或 7897。CIM/网络命令在受限执行环境可能被拒绝；这是检查受限，不是服务损坏。改用获准的本机只读执行渠道，不重设 WMI 或服务。

Codex 日志通常位于 `$env:LOCALAPPDATA\Codex\Logs`，Clash Verge 配置通常位于 `$env:APPDATA\io.github.clash-verge-rev.clash-verge-rev`。先确定当前存在的路径和最近文件，再只提取远程连接相关事件。输出时间、事件名、错误码和状态；不要直接回显整行，因为 JSON 错误字符串可能嵌套账户/设备 ID。

Clash 配置只读取所需字段，例如 mixed-port、tun.enable、stack、auto-route、auto-detect-interface、interface-name、ipv6；不转储订阅、节点或 secret。日志中的 `reject loopback connection` 表示应调查接口/路由回环，不是看到它就添加分流规则。

## 网络 A/B

从当前日志确认远程入口。下例使用已见过的入口和端口，调用前替换为现场值：

```powershell
$endpoint='https://chatgpt.com/backend-api/wham/remote/control/server'
$proxyUrl='http://127.0.0.1:7897'
curl.exe --silent --show-error --noproxy '*' --connect-timeout 8 --max-time 12 -o NUL -w 'direct_http=%{http_code} total=%{time_total}\n' $endpoint
curl.exe --silent --show-error --http1.1 --proxy $proxyUrl --noproxy '' --connect-timeout 8 --max-time 12 -o NUL -w 'proxy_http=%{http_code} connect=%{http_connect} total=%{time_total}\n' $endpoint
```

不附加账户凭据，不使用 `--insecure`，不需要打印响应头或正文。426 只说明 HTTP 可达。只有该响应加上原生日志/状态才能进一步定位故障。

如果检查 DNS，比较同一时段、同一域名的系统解析与经当前代理取得的可信 DoH 结果。区分域名、A/AAAA、系统 DNS 和代理端解析。进程的直连等待、域名解析和原生错误可共同支持假设，但不把单项差异当成根因。

## 有限原生连接测试

这是会临时启用远程连接的操作，要求当前任务已授权修复；“只检查”不包含此步骤。保留原 CODEX_HOME。不要创建空配置目录或复制 auth.json。若已有健康服务，则直接检查其状态，不启动重复测试服务。

先发现现场 CLI（优先实际运行进程的 ExecutablePath）并检查帮助，再导出该版本的 schema 到当前 D 盘项目的 work 目录：

```powershell
& $cli app-server --help
& $cli app-server generate-json-schema --experimental --out $schemaDir
python $probeScript --cli $cli --proxy $proxyUrl --schema-dir $schemaDir --check-only
python $probeScript --cli $cli --proxy $proxyUrl --schema-dir $schemaDir --execute
```

其中 `$probeScript` 为本 Skill 的 `scripts\probe_native_remote.py`；`$schemaDir` 应为当前项目的绝对路径，例如 `work\remote-schema`，不能写入已安装的 Skill 目录。CLI 若不支持当前协议，停在兼容性判断，不猜参数或改用持久的 `remote-control start` 冒充临时测试。

辅助脚本核对 schema 后，以进程内 `HTTP_PROXY`、`HTTPS_PROXY`、`ALL_PROXY` 和仅包含本机的 `NO_PROXY` 启动 `app-server --listen stdio://`。只接受无凭据的本机 HTTP 代理 URL。它使用以下已验证的协议：

1. `initialize`：clientInfo + capabilities.experimentalApi=true；收到成功后发 `initialized` 通知。
2. `remoteControl/status/read`，params=null。
3. 若初始状态 disabled 或 errored，调用 `remoteControl/enable`，params={"ephemeral":true}。若已 connected/connecting，停止，避免干扰现有服务。
4. 每 5 秒读取状态，同时接收 `remoteControl/status/changed` 通知。连续 connected 至少 12 秒且有至少 3 次状态观测，才报告临时原生测试通过；非 connected 状态会重新计时，明确的原生 WebSocket 连接失败会立即结束本次测试为 NOT_PASSED。
5. 总时限默认 48 秒。关闭 stdin，等待正常退出；必要时只终止该次 Popen 创建的进程。输出状态与 PID，不记录原始 RPC 或 stderr。

临时连接可能让服务器端暂时出现测试主机；退出并不等于用户配对删除，也不能保证服务端立刻移除临时条目。若出现多主机/注册冲突，先检查现场，不撤销用户原配对。

## 正式启动与回退

`scripts\Start-Codex-With-Proxy.ps1` 是 Windows 启动器。先用 `-CheckOnly`：读取当前用户的 OpenAI.Codex 安装包、发现本机代理、连接代理端口，返回计划，不启动应用。

正式启动前完整退出旧 Codex。用户本轮已授权重启时，延续该授权；发现已重启就不再重启。需要结束进程时核对可执行文件绝对路径、PID 和启动时间，先请求正常退出；不得按 `ChatGPT` 或 `codex` 名称批量强制结束。当前聊天会中断时，应先留下已完成的检查和可恢复启动入口，再执行受授权的重启。

```powershell
powershell.exe -NoProfile -File $launcher -CheckOnly
powershell.exe -NoProfile -File $launcher
```

启动器发现现有 Codex 进程会拒绝重复启动。它不会帮用户退出应用。新进程继承代理环境；已运行的实例和从原图标启动的未来实例不会自动取得这些变量。若日后要改快捷方式/自启动，仅在用户要求时修改具体入口，保留原入口以便回退。

回退：退出通过此启动器打开的 Codex，再从原图标启动。未写入全局环境、DNS、TUN 或服务设置。启动器不满足当前安装方式时应适配已发现的正式可执行文件，不写死旧版本安装路径。

## 结果表达

分别记录：端口、HTTP、临时原生、正式桌面、手机实际调用、相关应用回归。每项给 PASS/FAIL/BLOCKED/NOT_TESTED 和直接证据；服务运行、一次 426、临时 connected、用户一句“好了”不能相互替代。

2026-10-26 的适用性边界：临时原生代理测试在约 5.5 秒连上，后续观测仍 connected，测试进程正常退出；当时没有在同一记录中完成正式桌面重启与手机端到端验证。上次 RRAS/转发修改也不证明所有 VPN、WSL、UU 路径无影响。这些是方法来源，不是当前机器状态。

官方功能及配对排障参考：[Remote connections](https://learn.chatgpt.com/docs/remote-connections#troubleshooting)。遇到版本/账号行为变化时核对当前官方说明。
