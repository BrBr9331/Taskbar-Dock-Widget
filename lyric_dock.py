"""任务栏歌词窗口：右对齐吸附 + 透明穿透 + QQ 音乐退出后显示自定义滚动文字。

- 几何按当前任务栏实时计算（右边界 = 托盘区左边缘 - 4，宽 266 按高度缩放）。
- 歌词窗口加 LAYERED|TRANSPARENT + 纯黑颜色键，可点击穿透、图标可见。
- QQ 音乐进程不存在时，把歌词窗口设为 alpha=0 隐藏；右侧状态块（内存占用、
  网络上下行速率）始终显示，歌词窗口位于状态块左侧，互不遮挡。

用法：
  python lyric_dock.py                     应用一次
  python lyric_dock.py --watch             常驻（2 秒几何校正 + 空闲滚动文字）
  python lyric_dock.py --wait 300 --watch  开机用
  python lyric_dock.py --width 600         自定义宽度（基准 40px 任务栏下）
"""

import ctypes
import os
import sys
import time
import traceback
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# pythonw 没有控制台，把 stderr/stdout 重定向到文件，避免回调异常/退出信息丢失
try:
    if sys.stderr is None:
        sys.stderr = open(os.path.join(HERE, "dock_stderr.log"), "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = sys.stderr
except Exception:
    pass

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

BASE_H = 40
BASE_W = 266
BASE_HGT = 36
BASE_STATUS_W = 112
BASE_GAP = 8
MARGIN = 4

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = 0x00080000
LWA_COLORKEY = 0x00000001
LWA_ALPHA = 0x00000002
SWP = 0x0004 | 0x0010 | 0x0400  # NOZORDER | NOACTIVATE | NOSENDCHANGING

LOG = os.path.join(HERE, "dock.log")

P = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

TH32CS_SNAPPROCESS = 0x00000002


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL
kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL


def log(msg):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200_000:
            os.replace(LOG, LOG + ".old")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def cls(h):
    b = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(h, b, 256)
    return b.value


def rect(h):
    r = wintypes.RECT()
    user32.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def find_lyric(tray):
    kids = []
    user32.EnumChildWindows(tray, P(lambda h, l: (kids.append(h), True)[1]), 0)
    for h in kids:
        if "Lyric" in cls(h):
            r = rect(h)
            if r[2] - r[0] > 50:
                return h
    return 0


def find_child(tray, name):
    kids = []
    user32.EnumChildWindows(tray, P(lambda h, l: (kids.append(h), True)[1]), 0)
    for h in kids:
        if cls(h) == name:
            return h
    return 0


_LAST_TRAY_RIGHT = [None]


def compute_targets(base_w):
    """返回 (歌词窗口目标, 状态浮层目标)。

    任务栏右侧布局（从右向左）：
      托盘 | 4px 边距 | 状态块 | 8px 间隙 | 歌词窗口
    """
    tray = user32.FindWindowW("Shell_TrayWnd", None)
    if not tray:
        return None, None
    L, T, R, B = rect(tray)
    th = B - T
    tray_notify = find_child(tray, "TrayNotifyWnd")
    right_ref = 0
    if tray_notify:
        tr = rect(tray_notify)
        if tr[0] > L and R - tr[0] < 800:
            right_ref = tr[0]
    if right_ref:
        _LAST_TRAY_RIGHT[0] = right_ref
    else:
        # 任务栏悬停预览等瞬间可能枚举不到托盘窗口：沿用上次的托盘左边界，
        # 绝不回退到屏幕右边缘（那会把状态块推到时钟/日期上）
        right_ref = _LAST_TRAY_RIGHT[0] or (R - int(round(266 * th / BASE_H)))
        _LAST_TRAY_RIGHT[0] = right_ref
    scale = th / BASE_H
    right_edge = right_ref - MARGIN
    h = int(round(BASE_HGT * scale))
    y = T + int(round(2 * scale))
    status_w = int(round(BASE_STATUS_W * scale))
    gap = int(round(BASE_GAP * scale))
    status = (right_edge - status_w, y, status_w, h)
    w = int(round(base_w * scale))
    lyric_x = right_edge - status_w - gap - w
    lyric = (lyric_x, y, w, h)
    return lyric, status


def full_apply(hwnd, target):
    """活动状态：分层+穿透样式、纯黑颜色键、几何"""
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & 0xFFFFFFFF
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_LAYERED | WS_EX_TRANSPARENT)
    user32.SetLayeredWindowAttributes(hwnd, 0x00000000, 0, LWA_COLORKEY)
    user32.SetWindowPos(hwnd, 0, target[0], target[1], target[2], target[3], SWP)


def hide_lyric_for_idle(h):
    """空闲状态：分层窗口整窗 alpha=0（程序自己会重新 ShowWindow，但看不见）"""
    ex = user32.GetWindowLongW(h, GWL_EXSTYLE) & 0xFFFFFFFF
    if (ex & (WS_EX_LAYERED | WS_EX_TRANSPARENT)) != (WS_EX_LAYERED | WS_EX_TRANSPARENT):
        user32.SetWindowLongW(h, GWL_EXSTYLE, ex | WS_EX_LAYERED | WS_EX_TRANSPARENT)
    user32.SetLayeredWindowAttributes(h, 0x00000000, 0, LWA_ALPHA)


def get_qqmusic_pid():
    """找到 QQ 音乐主进程 PID，没有则返回 0"""
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return 0
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            name = pe.szExeFile.lower()
            if name.startswith("qqmusic") and not any(
                x in name for x in ("service", "svr", "agent", "external", "update")
            ):
                return int(pe.th32ProcessID)
            ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
        return 0
    finally:
        kernel32.CloseHandle(snap)


def is_qqmusic_running():
    return get_qqmusic_pid() != 0


LYRIC_EXE = r"C:\Program Files\WindowsTaskbarLyrics\WindowsTaskbarLyrics.exe"


def get_qq_window_song():
    """从 QQ 音乐窗口标题取当前歌名（形如 "青花 - 周传雄   "），拿不到返回 ''"""
    titles = []

    def _cb(h, l):
        if user32.IsWindowVisible(h):
            try:
                cn = cls(h)
                if cn == "TXGuiFoundation":
                    n = user32.GetWindowTextLengthW(h)
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(h, buf, n + 1)
                    t = buf.value.strip()
                    if t and " - " in t:
                        titles.append(t)
            except Exception:
                pass
        return True

    try:
        user32.EnumWindows(P(_cb), 0)
    except Exception:
        return ""
    if not titles:
        return ""
    return titles[0].split(" - ", 1)[0].strip()


def get_lyrics_logged_song():
    """读任务栏歌词程序最新日志里最后记录的曲目名；拿不到返回 ''"""
    appdata = os.environ.get("LOCALAPPDATA", "")
    log_dir = os.path.join(appdata, "Temp", "QQMusicLyric", "logs")
    try:
        files = [os.path.join(log_dir, f) for f in os.listdir(log_dir) if f.endswith(".log")]
        if not files:
            return ""
        latest = max(files, key=os.path.getmtime)
        with open(latest, "rb") as f:
            try:
                f.seek(-65536, os.SEEK_END)
            except Exception:
                f.seek(0)
            data = f.read().decode("utf-8", "ignore")
        song = ""
        marker = "[smtc] QQ Music track: "
        for line in data.splitlines():
            i = line.find(marker)
            if i >= 0:
                rest = line[i + len(marker):]
                if " - " in rest:
                    song = rest.split(" - ", 1)[0].strip()
        return song
    except Exception:
        return ""


def restart_lyrics_program():
    """QQ 音乐重启后，原歌词程序的 SMTC 会话已失效，需要整程序重启重新订阅"""
    import subprocess
    try:
        subprocess.run(["taskkill", "/IM", "WindowsTaskbarLyrics.exe", "/F"],
                       creationflags=0x08000000, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass
    time.sleep(0.4)
    try:
        subprocess.Popen([LYRIC_EXE], creationflags=0x00000008 | 0x00000200,
                         close_fds=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log("已重启歌词程序以重新订阅 SMTC")
    except Exception as e:
        log(f"重启歌词程序失败: {e}")


def main():
    log(f"启动 pid={os.getpid()} argv={' '.join(sys.argv[1:])}")
    do_watch = "--watch" in sys.argv
    wait = 0
    if "--wait" in sys.argv:
        i = sys.argv.index("--wait")
        try:
            wait = int(sys.argv[i + 1])
        except (IndexError, ValueError):
            wait = 120
    base_w = BASE_W
    if "--width" in sys.argv:
        i = sys.argv.index("--width")
        try:
            base_w = int(sys.argv[i + 1])
        except (IndexError, ValueError):
            pass

    deadline = time.time() + wait
    found = False
    while True:
        tray = user32.FindWindowW("Shell_TrayWnd", None)
        if tray and find_lyric(tray):
            found = True
            break
        if time.time() >= deadline:
            break
        time.sleep(2)

    tray = user32.FindWindowW("Shell_TrayWnd", None)
    h = find_lyric(tray) if tray else 0
    lyric_t, status_t = compute_targets(base_w)
    if h and lyric_t:
        full_apply(h, lyric_t)
        log(f"首次应用 hwnd={h} 歌词目标={lyric_t} 实际={rect(h)} 状态目标={status_t}")
    else:
        log(f"未找到歌词窗口（播放器未启动），仅显示状态 {status_t}")
        if not do_watch:
            return 1
    if not do_watch:
        return 0

    from status_overlay import StatusOverlay
    overlay = StatusOverlay()
    if status_t:
        overlay.show(status_t)
    log("进入常驻校正（右侧状态显示已启用）")

    mode = "lyric" if h else "idle"
    last_hwnd = h
    last_check = 0.0
    last_alpha = 0.0
    qq_pid = get_qqmusic_pid()
    qq_running = qq_pid != 0
    qq_stale = False
    last_lyric_check = 0.0
    last_lyric_restart = 0.0
    lyric_stale_count = 0

    while True:
        try:
            now = time.time()
            if now - last_check >= 0.5:
                new_pid = get_qqmusic_pid()
                if new_pid != qq_pid:
                    if qq_pid and new_pid:
                        log(f"QQ音乐进程变化 {qq_pid}->{new_pid}，重启歌词程序")
                        restart_lyrics_program()
                        last_hwnd = 0
                    elif qq_pid and not new_pid:
                        qq_stale = True
                    elif new_pid and qq_stale:
                        log(f"QQ音乐重新启动 pid={new_pid}，重启歌词程序")
                        restart_lyrics_program()
                        last_hwnd = 0
                        qq_stale = False
                    qq_pid = new_pid
                qq_running = new_pid != 0
                last_check = now

            # 歌词程序偶发卡在旧曲目（界面显示"暂无歌词"）：发现曲目与 QQ 窗口标题不一致持续 ~9 秒则重启它
            if qq_running and now - last_lyric_check >= 3.0:
                last_lyric_check = now
                if now - last_lyric_restart > 30.0:
                    ui_song = get_qq_window_song()
                    log_song = get_lyrics_logged_song()
                    if ui_song and log_song and not (ui_song in log_song or log_song in ui_song):
                        lyric_stale_count += 1
                        if lyric_stale_count >= 3:
                            log(f"歌词程序曲目滞后（QQ={ui_song} 日志={log_song}），重启歌词程序")
                            restart_lyrics_program()
                            last_hwnd = 0
                            last_lyric_restart = now
                            lyric_stale_count = 0
                    else:
                        lyric_stale_count = 0

            tray_now = user32.FindWindowW("Shell_TrayWnd", None)
            h = find_lyric(tray_now) if tray_now else 0
            lyric_t, status_t = compute_targets(base_w) if tray_now else (None, None)

            # 状态窗口若因资源管理器重建而销毁，自动重建
            if not user32.IsWindow(overlay.hwnd):
                log("状态窗口已失效，重新创建")
                overlay = StatusOverlay()
                if status_t:
                    overlay.show(status_t)

            # 状态块永远显示在最右边
            if status_t:
                overlay.step(now, status_t)

            if qq_running:
                if mode != "lyric":
                    log("切回歌词模式")
                    mode = "lyric"
                    last_hwnd = 0
                    if h and lyric_t:
                        full_apply(h, lyric_t)
                        last_hwnd = h
                    overlay.bring_to_top()
                if h and lyric_t:
                    want = (lyric_t[0], lyric_t[1], lyric_t[0] + lyric_t[2], lyric_t[1] + lyric_t[3])
                    if h != last_hwnd or rect(h) != want:
                        full_apply(h, lyric_t)
                        log(f"歌词窗口校正 hwnd={h} -> {rect(h)}")
                        last_hwnd = h
            else:
                if mode != "idle":
                    log("进入空闲模式（仅显示状态）")
                    mode = "idle"
                    last_hwnd = 0
                    last_alpha = 0.0
                if h:
                    if h != last_hwnd or now - last_alpha >= 1.0:
                        hide_lyric_for_idle(h)
                        last_hwnd = h
                        last_alpha = now
                    if lyric_t:
                        want = (lyric_t[0], lyric_t[1], lyric_t[0] + lyric_t[2], lyric_t[1] + lyric_t[3])
                        if rect(h) != want:
                            user32.SetWindowPos(h, 0, lyric_t[0], lyric_t[1], lyric_t[2], lyric_t[3], SWP)

            overlay.pump()
        except Exception:
            log("主循环异常:\n" + traceback.format_exc())
            time.sleep(1)
        time.sleep(0.04)


if __name__ == "__main__":
    while True:
        try:
            rc = main()
            sys.exit(rc)
        except SystemExit:
            raise
        except Exception:
            log("main 异常:\n" + traceback.format_exc())
            time.sleep(2)
