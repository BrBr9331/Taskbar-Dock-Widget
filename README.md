# taskbar-status-lyrics

在 Windows 任务栏上做两件事的小工具（基于 Python 标准库，无第三方依赖）：

1. **QQ 音乐播放时**：把桌面歌词窗口吸附到任务栏图标区与托盘区之间的空白处，保持透明背景、鼠标穿透、可点击下层图标。
2. **始终显示**：在任务栏最右侧（紧挨托盘）显示 CPU / GPU 利用率与温度。
3. **QQ 音乐退出后**：歌词窗口整体透明隐藏，不显示任何歌词或「等待播放…」字样，只保留右侧状态块。

状态块效果：

```
CPU 1%  45℃
GPU 8%  49℃
```

- 标签 `CPU` / `GPU` 品红 `#ff7fff`，数值与单位默认浅粉 `#ffd7ff`
- 任意一项 **≥ 90** 时，该项数值与单位变为品红 `#ff7fff`
- 利用率按 `%` 右对齐，数值列固定宽度，位数变化不会推动右侧温度位置
- 每 2 秒刷新一次，鼠标穿透

## 前置条件

- Windows 10 x64（在 22H2 / 3072×1728 下开发测试；Windows 11 未验证）
- Python 3.9+（只用到标准库）
- [H0308/taskbar-lyrics-displayer](https://github.com/H0308/taskbar-lyrics-displayer)（windows-taskbar-lyrics）：本项目不包含它，需要单独安装并运行，用于提供 `QQMusicLyricTaskbar` 歌词窗口
- AMD 显卡驱动（`C:\Windows\System32\atiadlxx.dll`）：CPU 温度、GPU 利用率、GPU 温度通过 ADL PMLog 读取

## 数据来源

| 指标 | 来源 |
|---|---|
| CPU 利用率 | `kernel32!GetSystemTimes` 差分 |
| CPU 温度 | ADL PMLog sensor 32（`TEMPERATURE_CPU`） |
| GPU 利用率 | ADL PMLog sensor 19（`INFO_ACTIVITY_GFX`） |
| GPU 温度 | ADL PMLog sensor 28（`TEMPERATURE_GFX`） |

以上接口均不需要管理员权限。非 AMD 显卡或传感器不可用时对应位置显示 `--%` / `--℃`。

## 安装

1. 安装并运行 [windows-taskbar-lyrics](https://github.com/H0308/taskbar-lyrics-displayer)，确保任务栏里出现它的歌词窗口（建议在它的设置里关闭歌名/封面、使用双行歌词、透明/穿透等按需配置）。
2. 把 `lyric_dock.py`、`status_overlay.py`、`start_dock.bat` 放到任意目录，例如 `%LOCALAPPDATA%\LyricDock`。
3. 双击 `start_dock.bat` 试运行，或者直接运行：

   ```bat
   python lyric_dock.py --watch
   ```

   常用参数：

   - `--wait 300`：最多等待 300 秒直到找到歌词窗口（开机自启时用，避免顺序问题）
   - `--watch`：常驻（校正窗口位置/透明穿透样式、维护状态块、检测 QQ 音乐进程）
   - `--width 266`：歌词窗口宽度（以 40px 任务栏高度为基准）
   - 不带 `--watch`：只应用一次后退出

4. 设置开机自启（可选），在当前用户下添加注册表启动项：

   ```powershell
   $py = (Get-Command pythonw).Source
   $script = "$env:LOCALAPPDATA\LyricDock\lyric_dock.py"
   Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "LyricDock" `
     -Value "`"$py`" `"$script`" --wait 300 --watch"
   ```

   同时确保 windows-taskbar-lyrics 本身开机启动。

## 工作原理

- `lyric_dock.py`
  - 找到任务栏 `Shell_TrayWnd` 下的歌词子窗口；通过 `TrayNotifyWnd` 算出托盘左边界。
  - 布局（从右向左）：托盘 | 4px | 状态块 112px | 8px | 歌词窗口 266px（均按任务栏高度缩放）。
  - 给歌词窗口加 `WS_EX_LAYERED | WS_EX_TRANSPARENT` 并设置纯黑颜色键，实现穿透明；QQ 音乐未运行时把整窗 alpha 置 0。
  - 每 0.5 秒检测 `QQMusic.exe` 进程，切换歌词模式 / 仅状态模式；歌词窗口被程序重排时自动拉回目标位置。
- `status_overlay.py`
  - 独立分层窗口（`WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE`），用 `UpdateLayeredWindow` 绘制。
  - 通过 `GetSystemTimes` 和 `atiadlxx.dll` 的 ADL2 PMLog 采样，固定列布局绘制两行文字。

## 卸载

1. 删除 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 下的 `LyricDock` 值。
2. 结束 `pythonw.exe` 中运行 `lyric_dock.py` 的进程，删除脚本目录。
3. 如需恢复歌词窗口的原始样式，重启 `WindowsTaskbarLyrics` 即可（或在 windows-taskbar-lyrics 中切换一次显示模式）。

## 已知限制

- 依赖 windows-taskbar-lyrics 的内部窗口类名 `QQMusicLyricTaskbar`，上游更新改名时可能需要调整 `lyric_dock.py` 中的 `find_lyric`。
- 歌词窗口的宽度/位置由程序自身计算，遇到长歌词时仍会被状态块或托盘截断。
- 状态读数来自 AMD ADL PMLog；不同驱动版本传感器编号可能不同。
- 仅屏幕 1 的顶部任务栏测试过，其它任务栏位置/多显示器未适配。

## 许可

本项目代码采用 MIT License（见 `LICENSE`）。不包含也不修改 windows-taskbar-lyrics 的代码；使用、分发上游程序时请遵循其 Apache-2.0 许可。与腾讯、AMD 无关联。
