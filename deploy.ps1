param(
    [string]$Target = "$env:LOCALAPPDATA\LyricDock",
    [switch]$RegisterAutostart
)

$ErrorActionPreference = "Stop"
$src = Split-Path -Parent $MyInvocation.MyCommand.Path

New-Item -ItemType Directory -Force -Path $Target | Out-Null
foreach ($f in @("lyric_dock.py", "status_overlay.py", "start_dock.bat", "watchdog.vbs")) {
    Copy-Item (Join-Path $src $f) (Join-Path $Target $f) -Force
}
Write-Host "已复制脚本到: $Target"

if ($RegisterAutostart) {
    $vbs = Join-Path $Target "watchdog.vbs"
    $wscript = Join-Path $env:SystemRoot "System32\wscript.exe"
    $run = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
    Set-ItemProperty -Path $run -Name "LyricDock" -Value "`"$wscript`" `"$vbs`""
    Write-Host "已写入开机自启: LyricDock = `"$wscript`" `"$vbs`"（看门狗，自动守护并重启 lyric_dock.py）"
}

Write-Host "提示: 若已有旧进程在运行，请先结束旧的 pythonw lyric_dock.py / wscript watchdog.vbs 进程，再重新启动。"
