param(
    [switch]$Push,
    [string]$Message = 'Update personal skill library'
)
$ErrorActionPreference = 'Stop'
$repoRoot = $PSScriptRoot
$runtimeFile = Join-Path $repoRoot '.local\runtime.json'
$skillPython = 'python'
if (Test-Path -LiteralPath $runtimeFile) {
    $runtime = Get-Content -LiteralPath $runtimeFile -Raw | ConvertFrom-Json
    if ($runtime.python) { $skillPython = $runtime.python }
}
$syncScript = Join-Path $repoRoot 'tools\sync_github.py'
if ($Push) {
    & $skillPython -X utf8 $syncScript --push --message $Message
} else {
    & $skillPython -X utf8 $syncScript --check
}
if ($LASTEXITCODE -ne 0) { throw "Skill library checks/sync failed (exit $LASTEXITCODE)." }
