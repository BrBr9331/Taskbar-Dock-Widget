@echo off
setlocal
rem 启动任务栏歌词吸附 + 右侧 CPU/GPU 状态块（需要已安装 WindowsTaskbarLyrics 与 Python 3）
start "" pythonw "%~dp0lyric_dock.py" --wait 60 --watch
