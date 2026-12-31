# Taskbar-Dock-Widget

一个面向 **Windows 10 x64** 的个人实验性任务栏小工具，基于 Python 标准库（无第三方依赖）：

1. **QQ 音乐播放时**：把桌面歌词窗口（来自单独安装的第三方程序 *windows-taskbar-lyrics*）吸附到任务栏图标区与托盘区之间的空白处，保持透明背景、鼠标穿透。
2. **始终显示**：在任务栏最右侧（紧挨托盘）显示 CPU / GPU 利用率与温度。
3. **QQ 音乐退出后**：歌词窗口整体透明隐藏，不显示任何歌词或「等待播放…」字样，只保留右侧状态块。

状态块效果：

```
CPU  1% 45℃
GPU  8% 49℃
```

- 标签 `CPU` / `GPU` 品红 `#ff7fff`，数值与单位默认浅粉 `#ffd7ff`
- 利用率 **≥ 60%**、温度 **≥ 80℃** 时，对应数值及单位变为品红 `#ff7fff`
- 利用率按 `%` 右对齐，数值列固定宽度，位数变化不会推动右侧温度
- 每 2 秒刷新一次，鼠标穿透

## 效果展示

动图演示（状态每 2 秒刷新，歌词由 QQ 音乐播放驱动）：

![演示动图](docs/demo.gif)

任务栏右侧：歌词在左，CPU/GPU 状态块紧挨托盘：

![任务栏效果](docs/screenshot-taskbar.png)

状态块特写（利用率 ≥ 60% 或温度 ≥ 80℃ 时，对应数值及单位变为品红）：

![状态块特写](docs/screenshot-status.png)

## ⚠️ 免责声明

- 本项目是**非官方、个人自用**的脚本集合，与腾讯（QQ 音乐）、AMD、H0308（windows-taskbar-lyrics）及其他任何厂商/项目**均无关联**，也未获其认可或支持。
- 项目**不包含、不修改也不分发**任何第三方程序、驱动、字体、SDK 或二进制文件；仅在运行时通过公开的 Windows 窗口 API 与系统已安装的 `atiadlxx.dll` 进行互操作。
- 通过窗口句柄修改其他程序窗口的样式/位置属于**未公开行为**，第三方程序更新后可能失效，也可能违反其使用条款。是否使用请自行判断并承担风险。
- 仅在一台特定机器上验证过（见「测试环境与兼容性」），其它环境不保证可用。按「现状」提供，不提供任何明示或暗示担保。

## 测试环境与兼容性

开发与验证环境：

| 项目 | 环境 |
|---|---|
| 系统 | Windows 10 22H2 x64（19045） |
| 任务栏 | 主屏顶部，高度 40px，托盘在右 |
| 分辨率 | 3072×1728（亦在 1920×1080 下验证过基础布局） |
| 显卡 | AMD Ryzen 5 5600U + Radeon 核显，驱动 31.0.21923.11000 |
| 歌词来源 | windows-taskbar-lyrics 2.16.0（H0308/taskbar-lyrics-displayer） |
| Python | 3.14 x64（仅用标准库，3.9+ 应可运行） |

**已知不适用 / 未验证：**

- Windows 11：任务栏为 XAML 结构，子窗口布局不同，**预计不可用**。
- 多显示器、非主屏任务栏：只查找主屏 `Shell_TrayWnd`，不支持。
- 任务栏停靠在底部/左侧/右侧：布局公式假定任务栏在顶部、托盘在右。
- 非 AMD 显卡：CPU 利用率可显示，其余三项显示 `--%` / `--℃`。
- 不同 AMD 驱动版本：ADL PMLog 传感器编号可能不同。
- 第三方歌词程序或 QQ 音乐更新后：窗口类名/行为可能变化，需要调整 `lyric_dock.py`。
- 高 DPI 缩放、其它 Windows 版本、虚拟机等未测试。

## 数据来源

| 指标 | 来源 |
|---|---|
| CPU 利用率 | `kernel32!GetSystemTimes` 差分 |
| CPU 温度 | AMD ADL PMLog sensor 32（`TEMPERATURE_CPU`） |
| GPU 利用率 | AMD ADL PMLog sensor 19（`INFO_ACTIVITY_GFX`） |
| GPU 温度 | AMD ADL PMLog sensor 28（`TEMPERATURE_GFX`） |

以上调用均不需要管理员权限。传感器编号来自公开的 ADL/ADLX 头文件定义，并非 AMD 官方支持的公开稳定接口。

## 项目结构

```
Taskbar-Dock-Widget/
├── lyric_dock.py       # 歌词窗口吸附/穿透/模式切换
├── status_overlay.py   # 右侧 CPU/GPU 状态块
├── start_dock.bat      # 双击启动（便携路径）
├── watchdog.vbs        # 看门狗：守护 lyric_dock.py，异常退出后自动拉起
├── deploy.ps1          # 部署到 %LOCALAPPDATA%\LyricDock（可选注册自启）
├── README.md
├── NOTICE              # 版权与免责声明
└── LICENSE             # Apache License 2.0
```

## 安装与使用

前置条件：

1. 单独安装并运行 [H0308/taskbar-lyrics-displayer](https://github.com/H0308/taskbar-lyrics-displayer)（Apache-2.0），确保任务栏里出现它的歌词窗口。
2. Python 3.9+。AMD 显卡驱动（`C:\Windows\System32\atiadlxx.dll`）用于温度/GPU 读数。

运行方式：

```powershell
# 直接运行（仓库目录）
python lyric_dock.py --wait 300 --watch

# 或部署到 %LOCALAPPDATA%\LyricDock 并注册开机自启
powershell -ExecutionPolicy Bypass -File .\deploy.ps1 -RegisterAutostart
```

常用参数：

- `--wait 300`：最多等待 300 秒直到找到歌词窗口（开机自启时用）
- `--watch`：常驻（校正窗口位置、维护状态块、检测 QQ 音乐进程）
- `--width 266`：歌词窗口宽度（以任务栏高度 40px 为基准）
- 不带 `--watch`：只应用一次后退出

手工添加自启项（当前用户，使用看门狗守护）：

```powershell
$vbs = "$env:LOCALAPPDATA\LyricDock\watchdog.vbs"
Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name "LyricDock" `
  -Value "`"$env:SystemRoot\System32\wscript.exe`" `"$vbs`""
```

`watchdog.vbs` 会隐藏运行 `pythonw lyric_dock.py --wait 300 --watch`，如果进程退出会自动重新拉起，并把退出码记录到 `watchdog.log`；`lyric_dock.py` 的 stderr 记录在 `dock_stderr.log`，异常堆栈记录在 `dock.log`。

## 工作原理

- `lyric_dock.py`
  - 找到任务栏 `Shell_TrayWnd` 下的歌词子窗口；通过 `TrayNotifyWnd` 算出托盘左边界。
  - 布局（从右向左）：托盘 | 4px | 状态块 112px | 8px | 歌词窗口 266px（按任务栏高度缩放）。
  - 歌词窗口设置 `WS_EX_LAYERED | WS_EX_TRANSPARENT` + 纯黑颜色键实现透明穿透；QQ 音乐未运行时整窗 alpha 置 0。
  - 每 0.5 秒检测 QQ 音乐进程，切换歌词 / 仅状态模式；窗口被程序重排时自动拉回目标位置。
- `status_overlay.py`
  - 作为任务栏 `Shell_TrayWnd` 的子窗口（`WS_CHILD | WS_EX_LAYERED | WS_EX_TRANSPARENT`）创建，用 `UpdateLayeredWindow` 绘制；与歌词窗口处于同一显示层级，任务栏缩略图/托盘弹窗出现时不会被压掉，同时保持鼠标穿透。
  - `GetSystemTimes` + `atiadlxx.dll` ADL2 PMLog 采样，固定列布局绘制两行。

## 卸载

1. 删除 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 下的 `LyricDock` 值。
2. 结束运行 `lyric_dock.py` 的 `pythonw.exe` 进程，删除 `%LOCALAPPDATA%\LyricDock`。
3. 重启 `WindowsTaskbarLyrics` 可恢复歌词窗口原始样式。

## 许可协议

本项目采用 **Apache License 2.0**（全文见 `LICENSE`）。

简单说明（不构成法律意见）：

- 允许使用、修改、再分发、商用；再分发时需保留 `LICENSE` 与 `NOTICE`，并标明你做了哪些修改（如有）。
- 附带明确的专利授权：贡献者授予你使用其专利的许可；同时有「专利报复」条款——如果你拿本项目代码去起诉他人专利侵权，你对该项目的专利许可会终止。
- 软件按「现状」提供，不附带担保。

第三方程序 *windows-taskbar-lyrics*、QQ 音乐、AMD 驱动均为各自权利人所有，本项目不包含其代码或资源，使用它们需遵守各自的许可/条款。
