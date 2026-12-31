"""任务栏最右侧的系统状态浮层：CPU/GPU 利用率与温度。

四行数据来源：
- CPU 利用率：Windows GetSystemTimes 差分
- CPU 温度、GPU 温度、GPU 利用率：AMD ATI ADL PMLog（atiadlxx.dll，无需管理员）
  sensor 32 = TEMPERATURE_CPU，28 = TEMPERATURE_GFX，19 = INFO_ACTIVITY_GFX

显示为两行（每 2 秒刷新，数值列固定位置）：
  CPU 30%  52℃
  GPU 31%  49℃
CPU/GPU 品红 #ff7fff，数值与单位浅粉 #ffd7ff。
"""

import ctypes
import time
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

WS_POPUP = 0x80000000
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
ULW_ALPHA = 2
AC_SRC_OVER = 0
AC_SRC_ALPHA = 1
BI_RGB = 0
DIB_RGB_COLORS = 0
TRANSPARENT = 1
FW_NORMAL = 400
DEFAULT_CHARSET = 1
OUT_TT_PRECIS = 4
CLIP_DEFAULT_PRECIS = 0
ANTIALIASED_QUALITY = 4
DEFAULT_PITCH = 0
FF_DONTCARE = 0


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HANDLE),
        ("hIcon", wintypes.HANDLE),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HANDLE),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HANDLE),
    ]


class BIH(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


class BI(ctypes.Structure):
    _fields_ = [("bmiHeader", BIH), ("bmiColors", wintypes.DWORD * 3)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class TEXTMETRICW(ctypes.Structure):
    _fields_ = [
        ("tmHeight", wintypes.LONG), ("tmAscent", wintypes.LONG), ("tmDescent", wintypes.LONG),
        ("tmInternalLeading", wintypes.LONG), ("tmExternalLeading", wintypes.LONG),
        ("tmAveCharWidth", wintypes.LONG), ("tmMaxCharWidth", wintypes.LONG),
        ("tmWeight", wintypes.LONG), ("tmOverhang", wintypes.LONG),
        ("tmDigitizedAspectX", wintypes.LONG), ("tmDigitizedAspectY", wintypes.LONG),
        ("tmFirstChar", wintypes.WCHAR), ("tmLastChar", wintypes.WCHAR),
        ("tmDefaultChar", wintypes.WCHAR), ("tmBreakChar", wintypes.WCHAR),
        ("tmItalic", ctypes.c_ubyte), ("tmUnderlined", ctypes.c_ubyte),
        ("tmStruckOut", ctypes.c_ubyte), ("tmPitchAndFamily", ctypes.c_ubyte),
        ("tmCharSet", ctypes.c_ubyte),
    ]


class MSG(ctypes.Structure):
    _fields_ = [("hwnd", wintypes.HWND), ("message", wintypes.UINT), ("wParam", wintypes.WPARAM),
                ("lParam", wintypes.LPARAM), ("time", wintypes.DWORD), ("pt", wintypes.POINT)]


class FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


# ---- 函数签名 ----
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.RegisterClassExW.restype = wintypes.ATOM
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
user32.CreateWindowExW.restype = wintypes.HWND
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.UpdateLayeredWindow.argtypes = [wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT),
                                       ctypes.POINTER(wintypes.SIZE), wintypes.HDC, ctypes.POINTER(wintypes.POINT),
                                       wintypes.DWORD, ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD]
user32.UpdateLayeredWindow.restype = wintypes.BOOL
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.restype = wintypes.BOOL
user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SetWindowPos.restype = wintypes.BOOL
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE

WinEventProc = ctypes.WINFUNCTYPE(None, wintypes.HANDLE, wintypes.DWORD, wintypes.HWND, wintypes.LONG,
                                  wintypes.LONG, wintypes.DWORD, wintypes.DWORD)
user32.SetWinEventHook.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.HMODULE, WinEventProc,
                                   wintypes.DWORD, wintypes.DWORD, wintypes.DWORD]
user32.SetWinEventHook.restype = wintypes.HANDLE
user32.UnhookWinEvent.argtypes = [wintypes.HANDLE]
user32.UnhookWinEvent.restype = wintypes.BOOL
kernel32.GetSystemTimes.argtypes = [ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME), ctypes.POINTER(FILETIME)]
kernel32.GetSystemTimes.restype = wintypes.BOOL

gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.DeleteDC.argtypes = [wintypes.HDC]
gdi32.DeleteObject.argtypes = [wintypes.HANDLE]
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HANDLE]
gdi32.SelectObject.restype = wintypes.HANDLE
gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BI), wintypes.UINT,
                                   ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
gdi32.CreateDIBSection.restype = wintypes.HANDLE
gdi32.CreateFontW.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                              wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                              wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.LPCWSTR]
gdi32.CreateFontW.restype = wintypes.HANDLE
gdi32.SetBkMode.argtypes = [wintypes.HDC, ctypes.c_int]
gdi32.SetTextColor.argtypes = [wintypes.HDC, wintypes.DWORD]
gdi32.TextOutW.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.LPCWSTR, ctypes.c_int]
gdi32.TextOutW.restype = wintypes.BOOL
gdi32.GetTextExtentPoint32W.argtypes = [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.SIZE)]
gdi32.GetTextExtentPoint32W.restype = wintypes.BOOL
gdi32.GetTextMetricsW.argtypes = [wintypes.HDC, ctypes.POINTER(TEXTMETRICW)]
gdi32.GetTextMetricsW.restype = wintypes.BOOL
gdi32.GetGlyphIndicesW.argtypes = [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int,
                                   ctypes.POINTER(wintypes.WORD), wintypes.DWORD]
gdi32.GetGlyphIndicesW.restype = wintypes.DWORD


def _colref(hex_rgb):
    r = (hex_rgb >> 16) & 0xFF
    g = (hex_rgb >> 8) & 0xFF
    b = hex_rgb & 0xFF
    return r | (g << 8) | (b << 16)


# ---------------- ADL PMLog ----------------
ADL_PMLOG_TEMPERATURE_GFX = 28
ADL_PMLOG_ACTIVITY_GFX = 19
ADL_PMLOG_TEMPERATURE_CPU = 32
ADL_PMLOG_MAX_SENSORS = 256


class _ADL:
    def __init__(self):
        self.ctx = None
        self.adapter = 0
        self.ok = False
        self.sensors = {}
        try:
            self.lib = ctypes.WinDLL("atiadlxx.dll")
            ALLOC = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_int)
            self._alloc_type = ALLOC

            @ALLOC
            def _alloc(size):
                self._keep.append(ctypes.create_string_buffer(size))
                return ctypes.cast(self._keep[-1], ctypes.c_void_p).value

            self._keep = []
            self._alloc = _alloc
            self.lib.ADL2_Main_Control_Create.argtypes = [ALLOC, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
            self.lib.ADL2_Main_Control_Create.restype = ctypes.c_int
            self.lib.ADL2_Main_Control_Destroy.argtypes = [ctypes.c_void_p]
            self.lib.ADL2_Main_Control_Destroy.restype = ctypes.c_int
            self.lib.ADL2_Adapter_NumberOfAdapters_Get.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]
            self.lib.ADL2_Adapter_NumberOfAdapters_Get.restype = ctypes.c_int
            self.lib.ADL2_New_QueryPMLogData_Get.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
            self.lib.ADL2_New_QueryPMLogData_Get.restype = ctypes.c_int

            ctx = ctypes.c_void_p()
            if self.lib.ADL2_Main_Control_Create(_alloc, 1, ctypes.byref(ctx)) != 0 or not ctx.value:
                return
            self.ctx = ctx
            n = ctypes.c_int(0)
            cnt = 0
            if self.lib.ADL2_Adapter_NumberOfAdapters_Get(ctx, ctypes.byref(n)) == 0:
                cnt = max(0, n.value)
            self._buf = (ctypes.c_int * (1 + ADL_PMLOG_MAX_SENSORS * 2))()
            # 选一个 PMLog 能返回有效值的适配器
            for idx in range(max(cnt, 1)):
                self._buf[0] = ctypes.sizeof(self._buf)
                if self.lib.ADL2_New_QueryPMLogData_Get(ctx, idx, ctypes.byref(self._buf)) == 0:
                    vals = self._parse()
                    if vals.get(ADL_PMLOG_TEMPERATURE_GFX) or vals.get(ADL_PMLOG_TEMPERATURE_CPU):
                        self.adapter = idx
                        self.ok = True
                        break
            if not self.ok and cnt:
                self.adapter = 0
                self.ok = True
        except Exception:
            self.ok = False

    def _parse(self):
        """返回 {sensor_id: value}，仅包含 supported 的传感器"""
        vals = {}
        b = self._buf
        for i in range(1, ADL_PMLOG_MAX_SENSORS):
            supported = b[1 + 2 * i]
            if supported:
                vals[i] = b[2 + 2 * i]
        return vals

    def read(self):
        if not self.ok:
            return {}
        try:
            self._buf[0] = ctypes.sizeof(self._buf)
            if self.lib.ADL2_New_QueryPMLogData_Get(self.ctx, self.adapter, ctypes.byref(self._buf)) != 0:
                return {}
            return self._parse()
        except Exception:
            return {}

    def close(self):
        try:
            if self.ctx:
                self.lib.ADL2_Main_Control_Destroy(self.ctx)
                self.ctx = None
        except Exception:
            pass


class _CpuTimes:
    def __init__(self):
        self.prev = None

    def util(self):
        i, k, u = FILETIME(), FILETIME(), FILETIME()
        if not kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u)):
            return None
        idle = (i.dwHighDateTime << 32) | i.dwLowDateTime
        kernel = (k.dwHighDateTime << 32) | k.dwLowDateTime
        user = (u.dwHighDateTime << 32) | u.dwLowDateTime
        if self.prev is None:
            self.prev = (idle, kernel, user)
            return None
        pi, pk, pu = self.prev
        self.prev = (idle, kernel, user)
        total = (kernel - pk) + (user - pu)
        busy = total - (idle - pi)
        if total <= 0:
            return None
        pct = int(round(busy * 100.0 / total))
        return max(0, min(100, pct))


class StatusOverlay:
    CLASS_NAME = "TaskbarDockStatus"
    LABEL_COLOR = 0xFF7FFF
    VALUE_COLOR = 0xFFD7FF

    def __init__(self, font_name="Microsoft YaHei", font_px=12):
        self.font_name = font_name
        self.font_px = font_px

        self.hwnd = None
        self.visible = False
        self.W = 112
        self.H = 36
        self._memdc = None
        self._dib = None
        self._old_bmp = None
        self._dib_ptr = None
        self._font = None
        self._font_symbol = None
        self._dest_x = 0
        self._dest_y = 0
        self._last_sample = 0.0
        self._adl = None
        self._cpu_times = None
        self._cpu_util = None
        self._cpu_temp = None
        self._gpu_util = None
        self._gpu_temp = None
        self._x1 = 4
        self._x2 = 4
        self._need_top = False
        self._hooks = []
        self._create_window()
        self._event_proc = WinEventProc(self._on_win_event)
        # 前台切换 / 新窗口显示（托盘弹出、任务栏缩略图等）时立即重新置顶
        for ev in (0x0003, 0x8002, 0x0006):
            hk = user32.SetWinEventHook(ev, ev, None, self._event_proc, 0, 0, 2)
            if hk:
                self._hooks.append(hk)

    def _on_win_event(self, hook, event, hwnd, id_obj, id_child, thread, ev_time):
        self._need_top = True

    # ---------- 窗口 ----------
    def _wndproc(self, hwnd, msg, wparam, lparam):
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _create_window(self):
        self._proc = WNDPROC(self._wndproc)
        hinst = kernel32.GetModuleHandleW(None)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.style = 0
        wc.lpfnWndProc = self._proc
        wc.hInstance = hinst
        wc.lpszClassName = self.CLASS_NAME
        atom = user32.RegisterClassExW(ctypes.byref(wc))
        if not atom:
            err = ctypes.get_last_error()
            if err not in (0, 1410):
                raise OSError(f"RegisterClassExW failed: {err}")
        tray = user32.FindWindowW("Shell_TrayWnd", None)
        if tray:
            # 作为任务栏子窗口：与歌词窗口同一显示层级，不受任务栏缩略图/弹出面板的顶层窗口影响
            exstyle = WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            style = 0x40000000  # WS_CHILD
            parent = tray
        else:
            exstyle = WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            style = WS_POPUP
            parent = None
        self.hwnd = user32.CreateWindowExW(exstyle, self.CLASS_NAME, "TaskbarDockStatus",
                                           style, 0, 0, self.W, self.H,
                                           parent, None, hinst, None)
        if not self.hwnd:
            raise OSError(f"CreateWindowExW failed: {ctypes.get_last_error()}")
        self._create_resources()

    def _create_resources(self):
        screen_dc = user32.GetDC(None)
        self._memdc = gdi32.CreateCompatibleDC(screen_dc)
        bi = BI()
        bi.bmiHeader.biSize = ctypes.sizeof(BIH)
        bi.bmiHeader.biWidth = self.W
        bi.bmiHeader.biHeight = -self.H
        bi.bmiHeader.biPlanes = 1
        bi.bmiHeader.biBitCount = 32
        bi.bmiHeader.biCompression = BI_RGB
        self._dib_ptr = ctypes.c_void_p()
        self._dib = gdi32.CreateDIBSection(screen_dc, ctypes.byref(bi), DIB_RGB_COLORS,
                                           ctypes.byref(self._dib_ptr), None, 0)
        user32.ReleaseDC(None, screen_dc)
        self._old_bmp = gdi32.SelectObject(self._memdc, self._dib)
        self._font = gdi32.CreateFontW(-self.font_px, 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET,
                                       OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY,
                                       DEFAULT_PITCH | FF_DONTCARE, self.font_name)
        self._font_symbol = gdi32.CreateFontW(-self.font_px, 0, 0, 0, FW_NORMAL, 0, 0, 0, DEFAULT_CHARSET,
                                              OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY,
                                              DEFAULT_PITCH | FF_DONTCARE, "Segoe UI Symbol")
        gdi32.SelectObject(self._memdc, self._font)
        gdi32.SetBkMode(self._memdc, TRANSPARENT)
        # 固定列布局：数值槽位按最宽 "100%" 预留，保证温度参数不随利用率位数变化而位移
        label_w = max(self._measure("CPU", self._font), self._measure("GPU", self._font))
        util_w = self._measure("100%", self._font)
        temp_w = self._measure("100℃", self._font)
        gap_label = 4
        gap_temp = 3
        total = label_w + gap_label + util_w + gap_temp + temp_w
        self._label_w = label_w
        self._util_slot = util_w
        self._x0 = max(2, (self.W - total) // 2)
        self._util_x = self._x0 + label_w + gap_label
        self._temp_x = self._util_x + util_w + gap_temp

    def _glyph_missing(self, ch):
        gdi32.SelectObject(self._memdc, self._font)
        gi = (wintypes.WORD * 1)()
        r = gdi32.GetGlyphIndicesW(self._memdc, ch, 1, gi, 1)
        return r != 0 and gi[0] == 0xFFFF

    def _measure(self, s, font=None):
        gdi32.SelectObject(self._memdc, font or self._font)
        sz = wintypes.SIZE()
        gdi32.GetTextExtentPoint32W(self._memdc, s, len(s), ctypes.byref(sz))
        return sz.cx

    def _draw_text(self, text, x, y, color):
        """逐字符绘制（自动后备字体），返回绘制结束的 x"""
        gdi32.SetTextColor(self._memdc, _colref(color))
        cur = x
        for ch in text:
            font = self._font_symbol if self._glyph_missing(ch) else self._font
            gdi32.SelectObject(self._memdc, font)
            gdi32.TextOutW(self._memdc, cur, y, ch, 1)
            cur += self._measure(ch, font)
        gdi32.SelectObject(self._memdc, self._font)
        return cur

    def _draw_segments(self, segments, x, y):
        cur = x
        for text, color in segments:
            cur = self._draw_text(text, cur, y, color)
        return cur

    @staticmethod
    def _fmt_value(v, unit):
        return f"{v}{unit}" if v is not None else f"--{unit}"

    def _values(self):
        return (self._fmt_value(self._cpu_util, "%"),
                self._fmt_value(self._cpu_temp, "℃"),
                self._fmt_value(self._gpu_util, "%"),
                self._fmt_value(self._gpu_temp, "℃"))

    def _draw(self):
        W, H = self.W, self.H
        size = W * H * 4
        ctypes.memset(self._dib_ptr, 0, size)
        tm = TEXTMETRICW()
        gdi32.SelectObject(self._memdc, self._font)
        gdi32.GetTextMetricsW(self._memdc, ctypes.byref(tm))
        line_h = tm.tmHeight
        total = line_h * 2
        y1 = max(0, (H - total) // 2)
        y2 = y1 + line_h

        cu, ct, gu, gt = self._values()
        M, P = self.LABEL_COLOR, self.VALUE_COLOR

        def vcol(v, limit):
            return M if (v is not None and v >= limit) else P

        # 利用率右对齐到固定槽位终点：温度位置恒定，且数值到温度的间距保持紧凑
        x_cu = self._util_x + self._util_slot - self._measure(cu, self._font)
        x_gu = self._util_x + self._util_slot - self._measure(gu, self._font)
        self._draw_text("CPU", self._x0, y1, M)
        self._draw_text(cu, x_cu, y1, vcol(self._cpu_util, 60))
        self._draw_text(ct, self._temp_x, y1, vcol(self._cpu_temp, 80))
        self._draw_text("GPU", self._x0, y2, M)
        self._draw_text(gu, x_gu, y2, vcol(self._gpu_util, 60))
        self._draw_text(gt, self._temp_x, y2, vcol(self._gpu_temp, 80))

        arr = (ctypes.c_ubyte * size).from_address(self._dib_ptr.value)
        for i in range(0, size, 4):
            b, g, r = arr[i], arr[i + 1], arr[i + 2]
            a = r if r >= b and r >= g else (b if b >= g else g)
            if a:
                arr[i + 3] = a

    def _update(self, x, y):
        screen_dc = user32.GetDC(None)
        pt_dst = wintypes.POINT(x, y)
        sz = wintypes.SIZE(self.W, self.H)
        pt_src = wintypes.POINT(0, 0)
        blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
        ok = user32.UpdateLayeredWindow(self.hwnd, screen_dc, ctypes.byref(pt_dst), ctypes.byref(sz),
                                        self._memdc, ctypes.byref(pt_src), 0, ctypes.byref(blend), ULW_ALPHA)
        user32.ReleaseDC(None, screen_dc)
        return ok

    # ---------- 采样 ----------
    def _sample(self, now):
        if self._cpu_times is not None:
            v = self._cpu_times.util()
            if v is not None:
                self._cpu_util = v
        if self._adl is not None:
            vals = self._adl.read()
            if ADL_PMLOG_TEMPERATURE_CPU in vals:
                self._cpu_temp = int(vals[ADL_PMLOG_TEMPERATURE_CPU])
            if ADL_PMLOG_ACTIVITY_GFX in vals:
                self._gpu_util = max(0, min(100, int(vals[ADL_PMLOG_ACTIVITY_GFX])))
            if ADL_PMLOG_TEMPERATURE_GFX in vals:
                self._gpu_temp = int(vals[ADL_PMLOG_TEMPERATURE_GFX])

    def _ensure_backends(self):
        if self._cpu_times is None:
            self._cpu_times = _CpuTimes()
        if self._adl is None:
            self._adl = _ADL()

    # ---------- 对外 ----------
    def show(self, target):
        x, y, w, h = target
        if (w, h) != (self.W, self.H):
            self.resize(w, h)
        self._dest_x, self._dest_y = x, y
        self._ensure_backends()
        now = time.monotonic()
        self._sample(now)          # 建立基线
        self._last_sample = now
        self._draw()
        self._update(x, y)
        # HWND_TOP(0)：在任务栏子窗口里排到最上面
        user32.SetWindowPos(self.hwnd, 0, x, y, w, h, 0x0010)
        if not self.visible:
            user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
            self.visible = True
        self.bring_to_top()

    def resize(self, w, h):
        if self._memdc:
            gdi32.SelectObject(self._memdc, self._old_bmp)
            gdi32.DeleteObject(self._dib)
            gdi32.DeleteObject(self._font)
            gdi32.DeleteObject(self._font_symbol)
            gdi32.DeleteDC(self._memdc)
        self.W, self.H = w, h
        self._create_resources()

    def hide(self):
        if self.visible:
            user32.ShowWindow(self.hwnd, SW_HIDE)
            self.visible = False

    def step(self, now, target):
        if self._need_top:
            self._need_top = False
            self.bring_to_top()
        x, y, w, h = target
        if (w, h) != (self.W, self.H):
            self.resize(w, h)
        if (x, y) != (self._dest_x, self._dest_y):
            self._dest_x, self._dest_y = x, y
            self._draw()
            self._update(x, y)
        if not self.visible:
            self.show(target)
            return
        mono = time.monotonic()
        if mono - self._last_sample >= 2.0:
            self._last_sample = mono
            self._sample(mono)
            self._draw()
            self._update(x, y)
            self.bring_to_top()

    def bring_to_top(self):
        """在任务栏的子窗口层级中排到最前（不再依赖 topmost 桌面层级）"""
        if self.visible:
            user32.SetWindowPos(self.hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)

    def pump(self):
        msg = MSG()
        while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
