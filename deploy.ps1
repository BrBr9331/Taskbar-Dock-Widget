param(
    [string]$Target = "$env:LOCALAPPDATA\LyricDock",
    [switch]$RegisterAutostart
)

$ErrorActionPreference = "Stop"
$src = Split-Path -Parent $MyInvocation.MyCommand.Path

New-Item -ItemType Directory -Force -Path $Target | Out-Null
foreach ($f in @("lyric_dock.py", "status_overlay.py", "start_dock.bat")) {
    Copy-Item (Join-Path $src $f) (Join-Path $Target $f) -Force
}
Write-Host "已复制脚本到: $Target"

if ($RegisterAutostart) {
    $py = $null
    $cmd = Get-Command pythonw.exe -ErrorAction SilentlyContinue
    if ($cmd) { $py = $cmd.Source }
    if (-not $py) {
        $candidates = @(
            "$env:LOCALAPPDATA\Programs\Python\Python3*\pythonw.exe",
            "$env:LOCALAPPDATA\Python\pythoncore-*\pythonw.exe",
            "C:\Python3*\pythonw.exe"
        )
        foreach ($pat in $candidates) {
            $hit = Get-ChildItem $pat -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($hit) { $py = $hit.FullName; break }
        }
    }
    if (-not $py) {
        Write-Warning "未找到 pythonw.exe，请先安装 Python 或手动往 Run 里写启动项。"
    } else {
        $script = Join-Path $Target "lyric_dock.py"
        $run = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
        Set-ItemProperty -Path $run -Name "LyricDock" -Value "`"$py`" `"$script`" --wait 300 --watch"
        Write-Host "已写入开机自启: LyricDock = `"$py`" `"$script`" --wait 300 --watch"
    }
}

Write-Host "提示: 若已有旧进程在运行，请先结束旧的 pythonw lyric_dock.py 进程，再重新启动。"
