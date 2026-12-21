"""The names above the cars on Windows (core.carnames says where): a small window for each, in a thread of their own.

Not Qt's windows and not the app's thread: beside TSU, moved there on DwmFlush, they moved only 46 times a second and
unevenly, 1 to 5 of the game's 120 frames a second apart (measured on the user's drive, 2026-12-20), so the opponents'
names jumped. Here nothing but the screen's own refresh sets the pace, and UpdateLayeredWindow changes a window's place
and how see-through it is at once.

The app's thread draws the tags (`set_tags`) and says what is shown (`source`); this thread touches no Qt.
"""

import ctypes
import logging
import threading
import time
from ctypes import wintypes

from turbohud.core.carnames import STACK, STALE, Tags, lines_most
from turbohud.overlay.windows import kernel32, user32

log = logging.getLogger(__name__)
gdi32 = ctypes.WinDLL('gdi32', use_last_error=True)

WS_POPUP = 0x80000000
# Layered, let clicks through, above the game, no taskbar button, never the focus.
EX_STYLE = 0x80000 | 0x20 | 0x8 | 0x80 | 0x8000000
TOPMOST = -1
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
SWP_PLACE_ONLY = 0x1 | 0x2 | 0x10  # no size, no move, no focus: only above the others
ULW_ALPHA = 2
PM_REMOVE = 1
PER_MONITOR_AWARE_V2 = -4  # places and sizes in the screen's own pixels
CLASS_NAME = 'TurboHUDCarName'
TITLE = 'TurboHUD - Car Name'
PICTURE_EVERY = 0.008  # seconds between two steps where the screen's refresh cannot be waited for
PICTURE_LEAST = 0.0005  # a wait shorter than this was none
TIMES_EVERY = 30.0  # seconds between two log lines on how it goes


class Blend(ctypes.Structure):
    _fields_ = [
        ('op', ctypes.c_ubyte),
        ('flags', ctypes.c_ubyte),
        ('alpha', ctypes.c_ubyte),
        ('format', ctypes.c_ubyte),
    ]


class BitmapInfo(ctypes.Structure):
    _fields_ = [
        ('size', wintypes.DWORD),
        ('width', wintypes.LONG),
        ('height', wintypes.LONG),
        ('planes', wintypes.WORD),
        ('bits', wintypes.WORD),
        ('rest', wintypes.DWORD * 7),
    ]


class WindowClass(ctypes.Structure):
    _fields_ = [
        ('style', wintypes.UINT),
        ('procedure', ctypes.c_void_p),
        ('class_extra', ctypes.c_int),
        ('window_extra', ctypes.c_int),
        ('instance', wintypes.HINSTANCE),
        ('icon', wintypes.HANDLE),
        ('cursor', wintypes.HANDLE),
        ('brush', wintypes.HANDLE),
        ('menu', wintypes.LPCWSTR),
        ('name', wintypes.LPCWSTR),
    ]


class MonitorInfo(ctypes.Structure):
    _fields_ = [
        ('size', wintypes.DWORD),
        ('area', wintypes.RECT),
        ('work', wintypes.RECT),
        ('flags', wintypes.DWORD),
        ('device', wintypes.WCHAR * 32),
    ]


class OpenAdapter(ctypes.Structure):
    _fields_ = [
        ('dc', wintypes.HDC),
        ('adapter', wintypes.UINT),
        ('luid', wintypes.DWORD * 2),
        ('source', wintypes.UINT),
    ]


class WaitRefresh(ctypes.Structure):
    _fields_ = [('adapter', wintypes.UINT), ('device', wintypes.UINT), ('source', wintypes.UINT)]


def _declare(library, name, result, *arguments):
    function = getattr(library, name)
    function.restype, function.argtypes = result, arguments


HANDLE, POINTER = wintypes.HANDLE, ctypes.c_void_p
_declare(kernel32, 'GetModuleHandleW', wintypes.HMODULE, wintypes.LPCWSTR)
_declare(user32, 'RegisterClassW', wintypes.ATOM, POINTER)
_declare(
    user32, 'CreateWindowExW', wintypes.HWND, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, HANDLE, HANDLE, HANDLE, POINTER,
)  # fmt: skip
_declare(user32, 'DestroyWindow', wintypes.BOOL, wintypes.HWND)
_declare(user32, 'ShowWindow', wintypes.BOOL, wintypes.HWND, ctypes.c_int)
_declare(user32, 'PeekMessageW', wintypes.BOOL, POINTER, HANDLE, wintypes.UINT, wintypes.UINT, wintypes.UINT)
_declare(user32, 'DispatchMessageW', ctypes.c_ssize_t, POINTER)
_declare(
    user32, 'UpdateLayeredWindow', wintypes.BOOL, wintypes.HWND, HANDLE, POINTER, POINTER, HANDLE, POINTER,
    wintypes.DWORD, POINTER, wintypes.DWORD,
)  # fmt: skip
_declare(user32, 'MonitorFromPoint', HANDLE, wintypes.POINT, wintypes.DWORD)
_declare(user32, 'GetMonitorInfoW', wintypes.BOOL, HANDLE, POINTER)
_declare(user32, 'SetThreadDpiAwarenessContext', HANDLE, HANDLE)
_declare(gdi32, 'CreateDCW', HANDLE, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR, POINTER)
_declare(gdi32, 'CreateCompatibleDC', HANDLE, HANDLE)
_declare(gdi32, 'DeleteDC', wintypes.BOOL, HANDLE)
_declare(gdi32, 'CreateDIBSection', HANDLE, HANDLE, POINTER, wintypes.UINT, POINTER, HANDLE, wintypes.DWORD)
_declare(gdi32, 'SelectObject', HANDLE, HANDLE, HANDLE)
_declare(gdi32, 'DeleteObject', wintypes.BOOL, HANDLE)
_declare(gdi32, 'D3DKMTOpenAdapterFromHdc', ctypes.c_long, POINTER)
_declare(gdi32, 'D3DKMTCloseAdapter', ctypes.c_long, POINTER)
_declare(gdi32, 'D3DKMTWaitForVerticalBlankEvent', ctypes.c_long, POINTER)


class NameWindow:
    """One name's window, made, changed and closed in the same thread."""

    def __init__(self):
        self.hwnd = user32.CreateWindowExW(
            EX_STYLE,
            CLASS_NAME,
            TITLE,
            WS_POPUP,
            0,
            0,
            1,
            1,
            None,
            None,
            kernel32.GetModuleHandleW(None),
            None,
        )
        if not self.hwnd:
            raise OSError(f'no window for a name (error {ctypes.get_last_error()})')
        self.dc = gdi32.CreateCompatibleDC(None)
        self.bitmap = self.before = None
        self.tag, self.put, self.visible = None, None, False

    def _take(self, tag):
        header, bits = BitmapInfo(40, tag.width, -tag.height, 1, 32), ctypes.c_void_p()
        bitmap = gdi32.CreateDIBSection(self.dc, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
        if not bitmap:
            raise OSError('no picture for a name')
        ctypes.memmove(bits, tag.pixels, len(tag.pixels))
        before = gdi32.SelectObject(self.dc, bitmap)
        if self.bitmap:
            gdi32.DeleteObject(self.bitmap)
        else:
            self.before = before
        self.bitmap, self.tag = bitmap, tag

    def show(self, tag, x, y, share):
        """`tag` (core.carnames.Tag) with its top left at (x, y) on the desktop, `share` of it seen (0 to 1)."""
        put = (x, y, round(255 * share))
        if tag is self.tag and put == self.put:
            return
        new = tag is not self.tag
        if new:
            self._take(tag)
        place, blend = wintypes.POINT(x, y), Blend(0, 0, put[2], 1)
        size, corner = wintypes.SIZE(tag.width, tag.height), wintypes.POINT(0, 0)
        user32.UpdateLayeredWindow(
            self.hwnd,
            None,
            ctypes.byref(place),
            ctypes.byref(size) if new else None,
            self.dc if new else None,
            ctypes.byref(corner) if new else None,
            0,
            ctypes.byref(blend),
            ULW_ALPHA,
        )
        self.put = put
        if not self.visible:
            self.visible = True
            user32.SetWindowPos(self.hwnd, TOPMOST, 0, 0, 0, 0, SWP_PLACE_ONLY)
            user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)

    def hide(self):
        if self.visible:
            self.visible = False
            user32.ShowWindow(self.hwnd, SW_HIDE)

    def close(self):
        user32.DestroyWindow(self.hwnd)
        if self.bitmap:
            gdi32.SelectObject(self.dc, self.before)
            gdi32.DeleteObject(self.bitmap)
        gdi32.DeleteDC(self.dc)


class Refresh:
    """Waits for the refresh of the screen a place is on."""

    def __init__(self):
        self._monitor, self._wait = None, None

    def at(self, x, y):
        monitor = user32.MonitorFromPoint(wintypes.POINT(round(x), round(y)), 2)
        if monitor != self._monitor:
            self.close()
            self._monitor, info = monitor, MonitorInfo(ctypes.sizeof(MonitorInfo))
            if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
                return
            dc = gdi32.CreateDCW(None, info.device, None, None)
            adapter = OpenAdapter(dc)
            if dc and gdi32.D3DKMTOpenAdapterFromHdc(ctypes.byref(adapter)) == 0:
                self._wait = WaitRefresh(adapter.adapter, 0, adapter.source)
            if dc:
                gdi32.DeleteDC(dc)

    def wait(self):
        began = time.perf_counter()
        if (
            self._wait is None
            or gdi32.D3DKMTWaitForVerticalBlankEvent(ctypes.byref(self._wait)) != 0
            or time.perf_counter() - began < PICTURE_LEAST
        ):
            time.sleep(PICTURE_EVERY)  # none to wait for, or it did not wait: never round and round

    def close(self):
        if self._wait is not None:
            gdi32.D3DKMTCloseAdapter(ctypes.byref(wintypes.UINT(self._wait.adapter)))
        self._monitor = self._wait = None


class CarNames:
    """The names on the screen. `source()`, asked in the names' thread, gives (carnames.NamesRead, TSU's picture
    (x, y, width, height) in pixels, whether the camera is the cockpit's), or None while none show."""

    def __init__(self, source):
        self.source = source
        self.height = None  # TSU's picture's, for the size of the tags; None: not known yet
        self._tags = {}  # driver -> their carnames.Tag
        self._on, self._ended = threading.Event(), False
        self._thread = None
        if lines_most() == 0:
            log.info('names above the cars: none goes up a line (%s=0)', STACK)

    def set_tags(self, tags):
        self._tags = tags

    def set_on(self, on):
        if not on:
            self._on.clear()
            return
        self._on.set()
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name='car-names', daemon=True)
            self._thread.start()

    def stop(self):
        self._ended = True
        self._on.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def _run(self):
        try:
            self._show_all()
        except Exception:
            log.exception('names above the cars: stopped')

    def _show_all(self):
        user32.SetThreadDpiAwarenessContext(PER_MONITOR_AWARE_V2)
        procedure = ctypes.cast(user32.DefWindowProcW, ctypes.c_void_p).value
        made = WindowClass(procedure=procedure, instance=kernel32.GetModuleHandleW(None), name=CLASS_NAME)
        user32.RegisterClassW(ctypes.byref(made))  # a second time it is there already
        refresh, tags, windows, spare = Refresh(), Tags(), {}, []
        message, taken, area, cockpit = wintypes.MSG(), None, None, False
        steps, began = [], time.perf_counter()
        try:
            while not self._ended:
                if not self._on.is_set():
                    # No window stays while this thread waits: one that answers nobody would hang whoever asks it.
                    self._close(windows, spare)
                    tags, taken, steps = Tags(), None, []
                    self._on.wait()
                    began = time.perf_counter()
                    continue
                refresh.wait()
                now = time.perf_counter()
                found = self.source()
                if found is not None and now - found[0].at > STALE:
                    found = None  # not read for a while: the race may be over (carnames.STALE)
                if found is None:
                    shown = {}
                    tags, taken = Tags(), None
                else:
                    read, area, cockpit = found
                    if read is not taken:
                        taken, self.height = read, area[3]
                        refresh.at(area[0] + area[2] / 2, area[1] + area[3] / 2)
                    shown = tags.step(read, area, cockpit, self._tags, now)
                self._put(shown, windows, spare)
                while user32.PeekMessageW(ctypes.byref(message), None, 0, 0, PM_REMOVE):
                    user32.DispatchMessageW(ctypes.byref(message))
                if shown:
                    steps.append(time.perf_counter() - now)
                if now - began >= TIMES_EVERY:
                    self._log_steps(steps, now - began)
                    steps, began = [], now
        finally:
            self._close(windows, spare)
            refresh.close()

    def _close(self, windows, spare):
        for window in (*windows.values(), *spare):
            window.close()
        windows.clear()
        spare.clear()

    def _put(self, shown, windows, spare):
        for name in [name for name in windows if name not in shown]:
            window = windows.pop(name)
            window.hide()
            spare.append(window)
        for name, (tag, x, y, share) in shown.items():
            if name not in windows:
                windows[name] = spare.pop() if spare else NameWindow()
            windows[name].show(tag, x, y, share)

    def _log_steps(self, steps, seconds):
        if steps:
            ranked = sorted(steps)
            log.info(
                'names above the cars: moved %.0f times a second, median %.1f ms, slowest %.1f ms',
                len(steps) / seconds,
                1000 * ranked[len(ranked) // 2],
                1000 * ranked[-1],
            )
