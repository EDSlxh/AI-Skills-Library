[CmdletBinding()]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$package = Get-AppxPackage -Name OpenAI.Codex |
    Sort-Object Version -Descending | Select-Object -First 1
if (-not $package) { throw '找不到当前用户已安装的 Codex。' }
$appExe = Join-Path $package.InstallLocation 'app\ChatGPT.exe'
if (-not (Test-Path -LiteralPath $appExe -PathType Leaf)) {
    throw '找不到 Codex 的正式启动程序。'
}

$settings = Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings'
if ($settings.ProxyEnable -ne 1 -or $settings.ProxyServer -notmatch '^127\.0\.0\.1:(\d+)$') {
    throw '当前系统代理不是预期的本机代理，请先检查 Clash。'
}
$proxyPort = [int]$Matches[1]
$client = [System.Net.Sockets.TcpClient]::new()
try {
    $connect = $client.ConnectAsync('127.0.0.1', $proxyPort)
    if (-not $connect.Wait(3000) -or -not $client.Connected) {
        throw '当前本机代理端口无法连接。'
    }
} finally {
    $client.Dispose()
}

$running = @(Get-Process -Name ChatGPT -ErrorAction SilentlyContinue |
    Where-Object { $_.Path -eq $appExe })
$proxyUrl = "http://127.0.0.1:$proxyPort"
if ($CheckOnly) {
    [pscustomobject]@{
        Check = 'PASS'
        PackageVersion = $package.Version.ToString()
        Executable = $appExe
        Proxy = $proxyUrl
        RunningProcessCount = $running.Count
        NeedsExitBeforeLaunch = ($running.Count -gt 0)
    } | ConvertTo-Json
    exit 0
}
if ($running.Count -gt 0) {
    Write-Host '请先从 Codex 菜单完整退出应用，再运行本启动器。' -ForegroundColor Yellow
    Write-Host '已有进程会继续使用原来的环境，单独打开第二个窗口无法应用此设置。'
    exit 2
}

# These variables belong only to this launcher and the app it starts.
$env:HTTP_PROXY = $proxyUrl
$env:HTTPS_PROXY = $proxyUrl
$env:ALL_PROXY = $proxyUrl
$env:NO_PROXY = 'localhost,127.0.0.1,::1'
Start-Process -FilePath $appExe -WorkingDirectory (Split-Path -Parent $appExe) -WindowStyle Normal
Write-Host '已通过本机代理启动 Codex。'
