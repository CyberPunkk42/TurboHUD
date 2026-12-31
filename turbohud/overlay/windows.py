"""Windows: system-wide hotkeys and handing the focus back, through ctypes."""

import ctypes
import logging
import os
import time
from ctypes import wintypes

from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication

from turbohud.core.front import is_game
from turbohud.overlay import (
    HOTKEY_DIRECTOR,
    HOTKEY_LOCK,
    HOTKEY_LOCK_BACKUP,
    HOTKEY_PRESETS,
    HOTKEY_QUIT,
    HOTKEY_STANDINGS,
    LOCK_KEY,
    LOCK_KEY_BACKUP,
    click_spot,
)

MOD_CONTROL = 0x2
MOD_SHIFT = 0x4
MOD_NOREPEAT = 0x4000
VK_L = 0x4C
VK_F12 = 0x7B
VK_Q = 0x51
VK_S = 0x53
VK_D = 0x44
VK_ZERO = 0x30  # the keys 1 to 9 follow it
WM_HOTKEY = 0x0312
GW_HWNDNEXT = 2
SWP_NOSIZE = 0x1
SWP_NOMOVE = 0x2
SWP_NOACTIVATE = 0x10
SWP_NOOWNERZORDER = 0x200
HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
MOST_WINDOWS = 100_000  # a walk down the window order stops here, whatever happens

log = logging.getLogger(__name__)
user32 = ctypes.WinDLL('user32', use_last_error=True)
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetTopWindow.argtypes = [wintypes.HWND]
user32.GetTopWindow.restype = wintypes.HWND
user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetWindow.restype = wintypes.HWND
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.SetWindowPos.restype = wintypes.BOOL
user32.SetForegroundWindow.restype = wintypes.BOOL
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
user32.AttachThreadInput.restype = wintypes.BOOL
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
kernel32.GetCurrentThreadId.restype = wintypes.DWORD
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPWSTR,
    ctypes.POINTER(wintypes.DWORD),
]
kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008  # the key by its place on the keyboard, as a real press: games read those
SPACE_SCAN = 0x39  # Space's scan code
KEYEVENTF_EXTENDEDKEY = 0x0001  # the arrow keys are extended keys (beside the number pad's)
# The keys the auto director presses (core.director), by name: (scan code, extended).
ARROW_KEYS = {'left': (0x4B, True), 'right': (0x4D, True), 'up': (0x48, True), 'down': (0x50, True)}
# TSU's camera keys (core.watch_camera): the number row's 1 to 9 and 0 by scan code, alone or with Shift.
SHIFT_SCAN = 0x2A
DIGIT_KEYS = {str(digit): (0x02 + (digit - 1) % 10, False) for digit in range(10)}
# The player's own keys (core.tsu_keys), by their place on a US keyboard.
PLAYER_KEYS = {
    **{
        letter: (first + place, False)
        for first, row in ((0x10, 'qwertyuiop'), (0x1E, 'asdfghjkl'), (0x2C, 'zxcvbnm'))
        for place, letter in enumerate(row)
    },
    **{
        f'keypad{digit}': (scan, False)
        for digit, scan in enumerate((0x52, 0x4F, 0x50, 0x51, 0x4B, 0x4C, 0x4D, 0x47, 0x48, 0x49))
    },
    'home': (0x47, True),
    'end': (0x4F, True),
    'pageup': (0x49, True),
    'pagedown': (0x51, True),
}
# The rest of the keys a player may have given a job (core.tsu_keys.ALL_NAMES), and the ones held with another.
OTHER_KEYS = {
    **{f'f{number}': (0x3A + number, False) for number in range(1, 11)},
    'f11': (0x57, False),
    'f12': (0x58, False),
    'comma': (0x33, False),
    'minus': (0x0C, False),
    'period': (0x34, False),
    'slash': (0x35, False),
    'semicolon': (0x27, False),
    'equals': (0x0D, False),
    'leftbracket': (0x1A, False),
    'backslash': (0x2B, False),
    'rightbracket': (0x1B, False),
    'quote': (0x28, False),
    'backquote': (0x29, False),
    'backspace': (0x0E, False),
    'tab': (0x0F, False),
    'enter': (0x1C, False),
    'space': (SPACE_SCAN, False),
    'delete': (0x53, True),
    'insert': (0x52, True),
    'keypadperiod': (0x53, False),
    'keypaddivide': (0x35, True),
    'keypadmultiply': (0x37, False),
    'keypadminus': (0x4A, False),
    'keypadplus': (0x4E, False),
    'keypadenter': (0x1C, True),
}
MODIFIER_KEYS = {
    'shift': (SHIFT_SCAN, False),
    'rightshift': (0x36, False),
    'ctrl': (0x1D, False),
    'rightctrl': (0x1D, True),
}
SINGLE_KEYS = {**ARROW_KEYS, **DIGIT_KEYS, **PLAYER_KEYS, **OTHER_KEYS}
# Seconds between the steps of a chord: a game reads whether Shift is held when it handles the key, a frame or so
# later; all sent at once, Shift was up again by then and TSU took only 5 (the user, 2026-12-07).
CHORD_STEP = 0.06


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ('wVk', wintypes.WORD),
        ('wScan', wintypes.WORD),
        ('dwFlags', wintypes.DWORD),
        ('time', wintypes.DWORD),
        ('dwExtraInfo', ctypes.c_size_t),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ('dx', wintypes.LONG),
        ('dy', wintypes.LONG),
        ('mouseData', wintypes.DWORD),
        ('dwFlags', wintypes.DWORD),
        ('time', wintypes.DWORD),
        ('dwExtraInfo', ctypes.c_size_t),
    ]


class _INPUT_UNION(ctypes.Union):
    # Room for the largest member (MOUSEINPUT), so the size matches Windows' INPUT.
    _fields_ = [('ki', KEYBDINPUT), ('mi', MOUSEINPUT), ('padding', ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('u', _INPUT_UNION)]


user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.SendInput.restype = wintypes.UINT


user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowRect.restype = wintypes.BOOL
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetClientRect.restype = wintypes.BOOL
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user32.ClientToScreen.restype = wintypes.BOOL
user32.GetCursorPos.argtypes = [ctypes.POINTER(wintypes.POINT)]
user32.GetCursorPos.restype = wintypes.BOOL
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = wintypes.BOOL


def click_inputs():
    """The left mouse button down and up where the pointer is: the two INPUTs SendInput takes."""
    inputs = (INPUT * 2)()
    for item, flags in zip(inputs, (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)):
        item.type = INPUT_MOUSE
        item.u.mi = MOUSEINPUT(0, 0, 0, flags, 0, 0)
    return inputs


def chord_keys(name):
    """The keys of a chord such as 'shift+5', (scan code, extended) each, held down in this order."""
    return tuple({**SINGLE_KEYS, **MODIFIER_KEYS}[part] for part in name.split('+'))


def chord_inputs(keys):
    """Keys held down together and let go (`keys`: (scan code, extended) each, the modifier first): down in
    order, up in reverse, the INPUTs SendInput takes."""
    inputs = (INPUT * (2 * len(keys)))()
    sequence = [(scan, extended, 0) for scan, extended in keys]
    sequence += [(scan, extended, KEYEVENTF_KEYUP) for scan, extended in reversed(keys)]
    for item, (scan, extended, up) in zip(inputs, sequence):
        item.type = INPUT_KEYBOARD
        flags = KEYEVENTF_SCANCODE | (KEYEVENTF_EXTENDEDKEY if extended else 0) | up
        item.u.ki = KEYBDINPUT(0, scan, flags, 0, 0)
    return inputs


def send_steps(name, steps, step=CHORD_STEP, send=None, sleep=time.sleep):
    """Send `steps` (INPUTs) one at a time, `step` seconds apart: a chord's keys held as the keyboard would hold
    them. Every key let go even when one could not be sent. True if Windows took them all."""
    send = send or (lambda item: user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT)))
    failed = 0
    for index, item in enumerate(steps):
        if index:
            sleep(step)
        if send(item) != 1:
            failed += 1
    if failed:
        log.info('%s: %d of its key events not sent (error %d)', name, failed, ctypes.get_last_error())
    return not failed


def space_inputs():
    """Space down and up, by scan code: the two INPUTs SendInput takes."""
    return key_inputs(SPACE_SCAN)


def key_inputs(scan, extended=False):
    """A key down and up by its scan code (`extended`: an arrow key's): the two INPUTs SendInput takes."""
    inputs = (INPUT * 2)()
    down = KEYEVENTF_SCANCODE | (KEYEVENTF_EXTENDEDKEY if extended else 0)
    for item, flags in zip(inputs, (down, down | KEYEVENTF_KEYUP)):
        item.type = INPUT_KEYBOARD
        item.u.ki = KEYBDINPUT(0, scan, flags, 0, 0)
    return inputs


PROCESS_QUERY_LIMITED_INFORMATION = 0x1000  # enough for a program's path, also of another user's
NAMES_KEPT = 64  # programs' names kept by window (front_program), cleared beyond


def program_of(pid):
    """The path of a process's program, or None where Windows does not say."""
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        size = wintypes.DWORD(1024)
        buffer = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
            return None
        return buffer.value
    finally:
        kernel32.CloseHandle(handle)


def front_answer(pid, own_pid, program):
    """core.front's answer for the window in front: True for TurboHUD's own or TSU's, False for
    another program's, None where it is not known (no window in front, or no program found)."""
    if not pid:
        return None
    if pid == own_pid:
        return True
    if program is None:
        return None
    return is_game(program)


def lowest(order, wanted):
    """The last of `wanted` in `order` (the windows, front first), or None if none is there."""
    found = None
    for hwnd in order:
        if hwnd in wanted:
            found = hwnd
    return found


def window_order():
    """Every top-level window's handle, front first."""
    hwnd = user32.GetTopWindow(None)
    for _ in range(MOST_WINDOWS):
        if not hwnd:
            return
        yield hwnd
        hwnd = user32.GetWindow(hwnd, GW_HWNDNEXT)


class _HotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, on_hotkey):
        super().__init__()
        self.on_hotkey = on_hotkey

    def nativeEventFilter(self, event_type, message):
        # Hotkeys registered without a window arrive as thread messages, which Qt's event
        # loop passes here as a pointer to the MSG.
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == WM_HOTKEY:
            self.on_hotkey(int(msg.wParam))
            return True, 0
        return False, 0


class Native:
    name = 'Windows'

    def key_down(self, code):
        """Whether the keyboard key with virtual-key code `code` is down now (the names above the cars' key): only asked,
        never taken, so the program in front gets it as ever."""
        return bool(user32.GetAsyncKeyState(code) & 0x8000)

    # A window per section stays (one per screen cost DWM three times the GPU, 2026-11-16), so one tint
    # for each group is a window of its own behind each group (turbohud.overlay.window.GroupTints).
    group_tint_windows = True
    tells_front = True  # game_in_front: the foreground window's program

    def __init__(self):
        self.previous = None
        self.filter = None
        self.programs = {}  # (window, process) -> its program's path: asked once for each window

    def prepare_app(self):
        pass

    def game_in_front(self):
        """Whether TSU or TurboHUD is the program in front (core.front): the foreground window's
        process, by its program's name."""
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None  # none in front for a moment, as while Alt+Tab switches
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        key = (hwnd, pid.value)
        if key not in self.programs and pid.value and pid.value != os.getpid():
            if len(self.programs) >= NAMES_KEPT:
                self.programs.clear()
            self.programs[key] = program_of(pid.value)
        return front_answer(pid.value, os.getpid(), self.programs.get(key))

    def game_area(self):
        """Where TSU's picture is on the desktop, (x, y, width, height) in pixels, for the names above the cars
        (core.carnames); None while TSU is not the program in front."""
        if self.tsu_in_front() is not True:
            return None
        hwnd = user32.GetForegroundWindow()
        rect, corner = wintypes.RECT(), wintypes.POINT(0, 0)
        if not user32.GetClientRect(hwnd, ctypes.byref(rect)) or not user32.ClientToScreen(
            hwnd, ctypes.byref(corner)
        ):
            return None
        return (corner.x, corner.y, rect.right, rect.bottom) if rect.right > 0 and rect.bottom > 0 else None

    def tsu_in_front(self):
        """Whether TSU itself is the program in front (not TurboHUD's own windows): where a key press
        goes (core.native_hud)."""
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value or pid.value == os.getpid():
            return False
        key = (hwnd, pid.value)
        if key not in self.programs:
            if len(self.programs) >= NAMES_KEPT:
                self.programs.clear()
            self.programs[key] = program_of(pid.value)
        return is_game(self.programs.get(key))

    def press_space(self):
        """Press and let go of Space, as the keyboard would: to TSU in front, TSU's own key for hiding
        its HUD (core.native_hud). True if Windows took both."""
        inputs = space_inputs()
        sent = user32.SendInput(len(inputs), inputs, ctypes.sizeof(INPUT))
        if sent != len(inputs):
            log.info('Space not pressed (error %d)', ctypes.get_last_error())
        return sent == len(inputs)

    def click(self):
        """Click the left mouse button in TSU in front, as the player would: it closes TSU's replay control bar,
        which takes the keys while it shows (core.native_hud, core.director; the user, 2026-12-07). Where the
        pointer is, or the window's middle if it is outside TSU's window or over the bar (click_spot). True if
        Windows took both."""
        hwnd = user32.GetForegroundWindow()
        rect, point = wintypes.RECT(), wintypes.POINT()
        if (
            not hwnd
            or not user32.GetWindowRect(hwnd, ctypes.byref(rect))
            or not user32.GetCursorPos(ctypes.byref(point))
        ):
            return False
        spot = click_spot((point.x, point.y), (rect.left, rect.top, rect.right, rect.bottom))
        if spot is not None:
            user32.SetCursorPos(*spot)
        inputs = click_inputs()
        sent = user32.SendInput(len(inputs), inputs, ctypes.sizeof(INPUT))
        if sent != len(inputs):
            log.info('click not made (error %d)', ctypes.get_last_error())
        return sent == len(inputs)

    def press_key(self, name):
        """Press and let go of a key by name (SINGLE_KEYS), or several held together ('shift+5': chord_keys), as
        the keyboard would, to TSU in front: the next and previous car (core.director), a camera
        (core.watch_camera), the player's key that hides TSU's HUD (core.native_hud). True if Windows took them all."""
        if '+' in name:
            # Step by step, CHORD_STEP apart, as on the Mac: pressed once as the director begins, so the HUD's short
            # wait is no matter, and a chord not sent is tried again (core.director's KEY_RETRY).
            return send_steps(name, chord_inputs(chord_keys(name)))
        scan, extended = SINGLE_KEYS[name]
        inputs = key_inputs(scan, extended)
        sent = user32.SendInput(len(inputs), inputs, ctypes.sizeof(INPUT))
        if sent != len(inputs):
            log.info('%s not pressed (error %d)', name, ctypes.get_last_error())
        return sent == len(inputs)

    def raise_window(self, widget):
        return 'always on top through Qt'

    def place_below(self, widget, above):
        """`widget`'s window just beneath the lowest of the `above` windows, without taking the
        focus: a group's tint below the sections. All are always on top, so it stays above the game."""
        wanted = {int(window.winId()) for window in above}
        under = lowest(window_order(), wanted)
        if under is None:
            return 'nothing to go below'
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER
        if user32.SetWindowPos(int(widget.winId()), under, 0, 0, 0, 0, flags):
            return 'below its sections'
        return f'not placed (error {ctypes.get_last_error()})'

    def front_to_back(self, widgets):
        """`widgets` (shown) in the order of their windows, the foremost first."""
        found = {int(widget.winId()): widget for widget in widgets}
        return [found[hwnd] for hwnd in window_order() if hwnd in found]

    def step_back(self, widgets):
        """TurboHUD's shown windows `widgets` no longer above every program's, in the order they are in: a folder opened from move
        mode comes in front of them, as of any window."""
        self._put_all(widgets, HWND_NOTOPMOST)

    def step_forward(self, widgets):
        """The same on top of every program again."""
        self._put_all(widgets, HWND_TOPMOST)

    def _put_all(self, widgets, where):
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_NOOWNERZORDER
        for widget in reversed(self.front_to_back(widgets)):  # each goes over those before it
            user32.SetWindowPos(int(widget.winId()), where, 0, 0, 0, 0, flags)

    def take_focus(self):
        self.previous = user32.GetForegroundWindow()

    def activate(self, widget):
        """Move mode: `widget` (the panel) in front with the focus, so TSU is no longer the
        foreground window. While it is, a race keeps its own pointer hidden and held, so move mode
        showed no pointer until TSU's menu (ESC) let go of it (reported by players, 2026-11-16).
        Windows may refuse a foreground change to a program that did not get the last input (a
        hotkey counts, mostly); then once more with TurboHUD's input joined to the game's."""
        hwnd = int(widget.winId())
        if user32.SetForegroundWindow(hwnd):
            return 'in front'
        front = user32.GetForegroundWindow()
        theirs = user32.GetWindowThreadProcessId(front, None) if front else 0
        ours = kernel32.GetCurrentThreadId()
        if not theirs or theirs == ours:
            return f'not in front (error {ctypes.get_last_error()})'
        user32.AttachThreadInput(ours, theirs, True)
        try:
            done = user32.SetForegroundWindow(hwnd)
        finally:
            user32.AttachThreadInput(ours, theirs, False)
        if done:
            return "in front, joined to the game's input"
        return f'not in front (error {ctypes.get_last_error()})'

    def give_focus_back(self):
        previous, self.previous = self.previous, None
        if previous:
            user32.SetForegroundWindow(previous)

    def register_hotkeys(self, on_hotkey):
        self.filter = _HotkeyFilter(on_hotkey)
        QCoreApplication.instance().installNativeEventFilter(self.filter)
        modifiers = MOD_CONTROL | MOD_SHIFT | MOD_NOREPEAT

        def register(key, number):
            if user32.RegisterHotKey(None, number, modifiers, key):
                return True
            log.warning('hotkey %d not available (error %d)', number, ctypes.get_last_error())
            return False

        # Move mode on either key: the second is there when another program has the first.
        self.lock_keys = [
            name
            for name, key, number in (
                (LOCK_KEY, VK_L, HOTKEY_LOCK),
                (LOCK_KEY_BACKUP, VK_F12, HOTKEY_LOCK_BACKUP),
            )
            if register(key, number)
        ]
        ok = bool(self.lock_keys) and register(VK_Q, HOTKEY_QUIT)
        # Not in `ok`: without them, a preset still loads from the panel, the narrow view from
        # the settings window.
        for number, key in HOTKEY_PRESETS.items():
            if not user32.RegisterHotKey(None, number, modifiers, VK_ZERO + key):
                log.warning('hotkey %d not available (error %d)', number, ctypes.get_last_error())
        register(VK_S, HOTKEY_STANDINGS)
        register(VK_D, HOTKEY_DIRECTOR)
        return ok

    def unregister_hotkeys(self):
        for number in (
            HOTKEY_LOCK,
            HOTKEY_LOCK_BACKUP,
            HOTKEY_QUIT,
            HOTKEY_STANDINGS,
            HOTKEY_DIRECTOR,
            *HOTKEY_PRESETS,
        ):
            user32.UnregisterHotKey(None, number)
