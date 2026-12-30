"""macOS: what Qt cannot do, through ctypes. The window level above TSU's Fullscreen (26
while TSU is active) and on every Space, the app's activation around move mode, and
Carbon's system-wide hotkeys, which need no permission, and Space, the auto director's keys and a click
to close TSU's replay control bar sent to TSU (Quartz events, which need the Accessibility permission).
Proven by the probes in experiments/, but for the key and mouse events (2026-12-07, not yet seen on a
Mac)."""

import ctypes
import ctypes.util
import logging
import os
import subprocess
import sys
import time
from ctypes import c_bool, c_char_p, c_double, c_int32, c_long, c_uint32, c_uint64, c_ulong, c_void_p

from turbohud.core.front import front_is_tsu, runs_game
from turbohud.overlay import (
    HOTKEY_DIRECTOR,
    HOTKEY_LOCK,
    HOTKEY_PRESETS,
    HOTKEY_QUIT,
    HOTKEY_STANDINGS,
    click_spot,
)

WINDOW_LEVEL = 1000  # NSScreenSaverWindowLevel
NONACTIVATING_PANEL = 1 << 7  # NSWindowStyleMaskNonactivatingPanel
GAME_AREA_EVERY = 0.5  # seconds TSU's picture's place is kept (game_area)
NS_WINDOW_BELOW = -1  # NSWindowOrderingMode: with no window to go by, the back of the level
NS_ACTIVATION_POLICY_ACCESSORY = 1
NS_APPLICATION_ACTIVATE_IGNORING_OTHER_APPS = 1 << 1
# NSWindowCollectionBehavior: on every Space, allowed next to a full-screen window, and
# left alone by Mission Control and window cycling.
COLLECTION_BEHAVIOR = (1 << 0) | (1 << 4) | (1 << 6) | (1 << 8)
# Carbon hotkeys: virtual key codes (kVK_ANSI_*) and modifier flags (controlKey, shiftKey).
KEY_L = 0x25
KEY_Q = 0x0C
KEY_S = 0x01  # kVK_ANSI_S
KEY_D = 0x02  # kVK_ANSI_D
# The keys 0 to 9 (kVK_ANSI_0 ...).
KEYS_PRESET = {
    1: 0x12,
    2: 0x13,
    3: 0x14,
    4: 0x15,
    5: 0x17,
    6: 0x16,
    7: 0x1A,
    8: 0x1C,
    9: 0x19,
    0: 0x1D,
}
CARBON_CONTROL = 1 << 12
CARBON_SHIFT = 1 << 9
KEY_SPACE = 0x31  # kVK_Space: TSU's own key to hide and show its HUD (core.native_hud)
HID_EVENT_TAP = 0  # kCGHIDEventTap: posted as the keyboard's, so the app in front takes it
# The auto director's keys (core.director), by name: virtual key codes (kVK_*). The arrow keys carry the flags a
# real arrow key's events have (kCGEventFlagMaskNumericPad and kCGEventFlagMaskSecondaryFn).
ARROW_KEYS = {'left': 0x7B, 'right': 0x7C, 'down': 0x7D, 'up': 0x7E}
ARROW_FLAGS = 0x00200000 | 0x00800000
KEY_SHIFT = 0x38  # kVK_Shift
FLAG_SHIFT = 0x00020000  # kCGEventFlagMaskShift
FLAGS_CHANGED = 12  # kCGEventFlagsChanged: how a modifier key's press reaches an app
# TSU's camera keys (core.watch_camera): the number row by key code (kVK_ANSI_0 ...), alone or with Shift.
DIGIT_KEYS = dict(zip('0123456789', (0x1D, 0x12, 0x13, 0x14, 0x15, 0x17, 0x16, 0x1A, 0x1C, 0x19)))
# The player's own keys (core.tsu_keys), by their place on a US keyboard (kVK_ANSI_*),
# with the flags a real key's events have: the number pad's, the keys beside it.
FLAG_KEYPAD, FLAG_FN = 0x00200000, 0x00800000
LETTER_CODES = (
    *(0x00, 0x0B, 0x08, 0x02, 0x0E, 0x03, 0x05, 0x04, 0x22, 0x26, 0x28, 0x25, 0x2E),  # a to m
    *(0x2D, 0x1F, 0x23, 0x0C, 0x0F, 0x01, 0x11, 0x20, 0x09, 0x0D, 0x07, 0x10, 0x06),  # n to z
)
PLAYER_KEYS = {
    **{letter: (code, 0) for letter, code in zip('abcdefghijklmnopqrstuvwxyz', LETTER_CODES)},
    **{
        f'keypad{digit}': (code, FLAG_KEYPAD)
        for digit, code in enumerate((0x52, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5B, 0x5C))
    },
    'home': (0x73, FLAG_FN),
    'end': (0x77, FLAG_FN),
    'pageup': (0x74, FLAG_FN),
    'pagedown': (0x79, FLAG_FN),
}
# The rest of the keys a player may have given a job (core.tsu_keys.ALL_NAMES), and the ones held with another:
# (key code, the flags of its events).
F_KEY_CODES = (0x7A, 0x78, 0x63, 0x76, 0x60, 0x61, 0x62, 0x64, 0x65, 0x6D, 0x67, 0x6F)  # F1 to F12
OTHER_KEYS = {
    **{f'f{number}': (code, FLAG_FN) for number, code in enumerate(F_KEY_CODES, start=1)},
    'comma': (0x2B, 0),
    'minus': (0x1B, 0),
    'period': (0x2F, 0),
    'slash': (0x2C, 0),
    'semicolon': (0x29, 0),
    'equals': (0x18, 0),
    'leftbracket': (0x21, 0),
    'backslash': (0x2A, 0),
    'rightbracket': (0x1E, 0),
    'quote': (0x27, 0),
    'backquote': (0x32, 0),
    'backspace': (0x33, 0),
    'tab': (0x30, 0),
    'enter': (0x24, 0),
    'space': (KEY_SPACE, 0),
    'delete': (0x75, FLAG_FN),
    'insert': (0x72, FLAG_FN),
    'keypadperiod': (0x41, FLAG_KEYPAD),
    'keypaddivide': (0x4B, FLAG_KEYPAD),
    'keypadmultiply': (0x43, FLAG_KEYPAD),
    'keypadminus': (0x4E, FLAG_KEYPAD),
    'keypadplus': (0x45, FLAG_KEYPAD),
    'keypadenter': (0x4C, FLAG_KEYPAD),
}
FLAG_CONTROL = 0x00040000  # kCGEventFlagMaskControl
MODIFIER_KEYS = {
    'shift': (KEY_SHIFT, FLAG_SHIFT),
    'rightshift': (0x3C, FLAG_SHIFT),
    'ctrl': (0x3B, FLAG_CONTROL),
    'rightctrl': (0x3E, FLAG_CONTROL),
}
SINGLE_KEYS = {
    **{name: (code, ARROW_FLAGS) for name, code in ARROW_KEYS.items()},
    **{name: (code, 0) for name, code in DIGIT_KEYS.items()},
    **PLAYER_KEYS,
    **OTHER_KEYS,
}
# Seconds between a chord's events, as a hand holds Shift: sent at once, TSU (a frame each 16 ms) saw Shift up again
# by its next frame and took a plain 5 (the user's replay on build .5, 2026-12-07). The arrows go at once: they worked.
CHORD_STEP = 0.04
MOUSE_DOWN, MOUSE_UP, MOUSE_LEFT = 1, 2, 0  # kCGEventLeftMouseDown, kCGEventLeftMouseUp, kCGMouseButtonLeft
# CGWindowListCopyWindowInfo: the windows on screen, without the desktop's (kCGWindowListOptionOnScreenOnly,
# kCGWindowListExcludeDesktopElements); a number read as a 32-bit integer (kCFNumberSInt32Type).
WINDOWS_ON_SCREEN = 1 | 16
# System Settings at Privacy & Security > Accessibility, where the player allows TurboHUD's keys (show_key_access).
ACCESSIBILITY_PANE = 'x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility'
CF_NUMBER_INT32 = 3

log = logging.getLogger(__name__)


def fourcc(code):
    """A four-character code such as 'keyb' as the 32-bit number Carbon uses."""
    if len(code) != 4:
        raise ValueError(f'a four-character code needs 4 characters: {code!r}')
    return int.from_bytes(code.encode('ascii'), 'big')


objc = ctypes.CDLL('/usr/lib/libobjc.A.dylib')
carbon = ctypes.CDLL(ctypes.util.find_library('Carbon'))
objc.objc_getClass.restype = c_void_p
objc.objc_getClass.argtypes = [c_char_p]
objc.sel_registerName.restype = c_void_p
objc.sel_registerName.argtypes = [c_char_p]
_msg_send = ctypes.cast(objc.objc_msgSend, c_void_p).value


def send(receiver, selector, *args, restype=c_void_p, argtypes=()):
    """Send an Objective-C message. arm64 needs the exact prototype, so give it."""
    function = ctypes.CFUNCTYPE(restype, c_void_p, c_void_p, *argtypes)(_msg_send)
    return function(receiver, objc.sel_registerName(selector.encode()), *args)


def cls(name):
    return objc.objc_getClass(name.encode())


def app_bundle(executable):
    """The .app TurboHUD runs from (the built app: its executable in TurboHUD.app/Contents/MacOS), or None from the
    source, where macOS asks the permission of the program that started Python (a terminal, say)."""
    parts = os.path.normpath(executable).split(os.sep)
    for index in range(len(parts) - 1, 0, -1):
        if parts[index].endswith('.app') and parts[index + 1 : index + 3] == ['Contents', 'MacOS']:
            return os.sep.join(parts[: index + 1]) or None
    return None


def key_access_commands(executable):
    """What Accessibility settings runs (asked for by the user on 2026-12-11): System Settings opened at
    Accessibility, and Finder showing TurboHUD.app, ready to drag into the list. Only opens them: the player
    allows TurboHUD there, or not (TurboHUD changes no setting)."""
    commands = [['open', ACCESSIBILITY_PANE]]
    bundle = app_bundle(executable)
    if bundle is not None:
        commands.append(['open', '-R', bundle])
    return commands


def command_line(pid):
    """A process's command line, or None where ps does not say."""
    try:
        result = subprocess.run(
            ['ps', '-o', 'args=', '-p', str(pid)], capture_output=True, text=True, timeout=2, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


class EventTypeSpec(ctypes.Structure):
    _fields_ = [('eventClass', c_uint32), ('eventKind', c_uint32)]


class EventHotKeyID(ctypes.Structure):
    _fields_ = [('signature', c_uint32), ('id', c_uint32)]


quartz = ctypes.CDLL(ctypes.util.find_library('ApplicationServices'))
quartz.CGEventCreateKeyboardEvent.restype = c_void_p
quartz.CGEventCreateKeyboardEvent.argtypes = [c_void_p, ctypes.c_uint16, c_bool]
quartz.CGEventPost.restype = None
quartz.CGEventPost.argtypes = [c_uint32, c_void_p]
quartz.CFRelease.restype = None
quartz.CFRelease.argtypes = [c_void_p]
for _name in ('CGPreflightPostEventAccess', 'CGRequestPostEventAccess'):  # macOS 10.15 and later
    if hasattr(quartz, _name):
        getattr(quartz, _name).restype = c_bool
        getattr(quartz, _name).argtypes = []


class CGPoint(ctypes.Structure):
    _fields_ = [('x', c_double), ('y', c_double)]


class CGSize(ctypes.Structure):
    _fields_ = [('width', c_double), ('height', c_double)]


class CGRect(ctypes.Structure):
    _fields_ = [('origin', CGPoint), ('size', CGSize)]


quartz.CGEventSetFlags.restype = None
quartz.CGEventSetFlags.argtypes = [c_void_p, c_uint64]
quartz.CGEventSetType.restype = None
quartz.CGEventSetType.argtypes = [c_void_p, c_uint32]
quartz.CGEventCreate.restype = c_void_p
quartz.CGEventCreate.argtypes = [c_void_p]
quartz.CGEventGetLocation.restype = CGPoint
quartz.CGEventGetLocation.argtypes = [c_void_p]
quartz.CGEventCreateMouseEvent.restype = c_void_p
quartz.CGEventCreateMouseEvent.argtypes = [c_void_p, c_uint32, CGPoint, c_uint32]
quartz.CGWindowListCopyWindowInfo.restype = c_void_p
quartz.CGWindowListCopyWindowInfo.argtypes = [c_uint32, c_uint32]
quartz.CGRectMakeWithDictionaryRepresentation.restype = c_bool
quartz.CGRectMakeWithDictionaryRepresentation.argtypes = [c_void_p, ctypes.POINTER(CGRect)]
quartz.CFArrayGetCount.restype = c_long
quartz.CFArrayGetCount.argtypes = [c_void_p]
quartz.CFArrayGetValueAtIndex.restype = c_void_p
quartz.CFArrayGetValueAtIndex.argtypes = [c_void_p, c_long]
quartz.CFDictionaryGetValue.restype = c_void_p
quartz.CFDictionaryGetValue.argtypes = [c_void_p, c_void_p]
quartz.CFNumberGetValue.restype = c_bool
quartz.CFNumberGetValue.argtypes = [c_void_p, c_int32, c_void_p]


def key_events(name):
    """The key events for key `name` (SINGLE_KEYS), or several held together ('shift+5'), pressed and let go, in order:
    (key code, down, flags, as a modifier's change). The keys go down in order and up in reverse; a modifier's
    (MODIFIER_KEYS) are a flags change, and the keys between carry its flag."""
    down, up, held = [], [], 0
    for part in name.split('+'):
        modifier = part in MODIFIER_KEYS
        code, flags = MODIFIER_KEYS[part] if modifier else SINGLE_KEYS[part]
        before, during = held, held | flags
        down.append((code, True, during, modifier))
        up.insert(0, (code, False, before if modifier else during, modifier))
        held = during if modifier else held
    return down + up


def _number(dictionary, key):
    """A CFDictionary's 32-bit number under the CFString `key`, or None."""
    value = quartz.CFDictionaryGetValue(dictionary, key)
    number = ctypes.c_int32()
    if not value or not quartz.CFNumberGetValue(value, CF_NUMBER_INT32, ctypes.byref(number)):
        return None
    return number.value


def window_bounds(pid):
    """The largest window on screen of process `pid`, at any level (TSU's full screen in CrossOver is above the
    ordinary windows' level 0: 26 while it is active, the user's replay on 2026-12-07), as (left, top, right, bottom) in the
    screen's points with the top left of the main screen at 0, 0 (as the pointer's place); None where it has none.
    The bounds need no permission (only the windows' names would)."""
    keys = {}
    for name in ('kCGWindowOwnerPID', 'kCGWindowBounds'):
        try:
            keys[name] = c_void_p.in_dll(quartz, name).value
        except ValueError:
            return None
    found = quartz.CGWindowListCopyWindowInfo(WINDOWS_ON_SCREEN, 0)
    if not found:
        return None
    best = None
    try:
        for index in range(quartz.CFArrayGetCount(found)):
            info = quartz.CFArrayGetValueAtIndex(found, index)
            if _number(info, keys['kCGWindowOwnerPID']) != pid:
                continue
            bounds, rect = quartz.CFDictionaryGetValue(info, keys['kCGWindowBounds']), CGRect()
            if not bounds or not quartz.CGRectMakeWithDictionaryRepresentation(bounds, ctypes.byref(rect)):
                continue
            area = rect.size.width * rect.size.height
            if best is None or area > best[0]:
                left, top = rect.origin.x, rect.origin.y
                best = (area, (left, top, left + rect.size.width, top + rect.size.height))
    finally:
        quartz.CFRelease(found)
    return best[1] if best is not None else None


HANDLER = ctypes.CFUNCTYPE(c_int32, c_void_p, c_void_p, c_void_p)
carbon.GetApplicationEventTarget.restype = c_void_p
carbon.InstallEventHandler.restype = c_int32
carbon.InstallEventHandler.argtypes = [
    c_void_p, HANDLER, c_ulong, ctypes.POINTER(EventTypeSpec), c_void_p, ctypes.POINTER(c_void_p),
]  # fmt: skip
carbon.RegisterEventHotKey.restype = c_int32
carbon.RegisterEventHotKey.argtypes = [
    c_uint32, c_uint32, EventHotKeyID, c_void_p, c_uint32, ctypes.POINTER(c_void_p),
]  # fmt: skip
carbon.UnregisterEventHotKey.argtypes = [c_void_p]
carbon.GetEventParameter.restype = c_int32
carbon.GetEventParameter.argtypes = [c_void_p, c_uint32, c_uint32, c_void_p, c_ulong, c_void_p, c_void_p]


class Native:
    name = 'macOS'
    hides_windows = True  # a hidden section leaves the screen; showing it again stays in place
    one_window = True  # locked, every section drawn in one window per screen (HudCanvas)
    follows_moves = True  # a section moved by the mouse follows it here (SectionWindow), not left to macOS
    frees_hidden = True  # a hidden window gives back its drawing surfaces (overlay.window.free_hidden)
    # File and message windows open on TurboHUD's level, above its windows (turbohud.overlay.dialogs):
    # the system's own opened behind them (reported by the user on 2026-11-15).
    dialogs_on_top = True
    tells_front = True  # game_in_front: the frontmost app

    def __init__(self):
        self.app = send(cls('NSApplication'), 'sharedApplication')
        self.previous = None
        self.handler = None
        self.hotkeys = []
        self.games = {}  # process -> whether it runs TSU (game_in_front): ps asked once for each
        self.area = None  # (TSU's process, when, its picture) as game_area last found it

    def game_in_front(self):
        """Whether TSU or TurboHUD is the app in front (core.front): the frontmost app's process, TSU's
        when its command line runs TSU.exe. Not yet seen in CrossOver: off by default on the Mac
        (settings.hide_behind_default)."""
        pid = self._front_pid()
        if pid is None or pid <= 0:
            return None
        if pid == os.getpid():
            return True
        return self._runs_game(pid)

    def game_area(self):
        """Where TSU's picture is, (x, y, width, height) in points with the main screen's top left at 0, 0 (as Qt places
        windows), for the names above the cars (core.carnames); None while TSU is not the app in front. Its largest window
        (window_bounds), looked up at most every GAME_AREA_EVERY seconds: the list of windows is long to ask for."""
        pid = self._front_pid()
        if pid is None or front_is_tsu(pid, os.getpid(), self._runs_game) is not True:
            return None
        now = time.monotonic()
        if self.area is None or self.area[0] != pid or now - self.area[1] >= GAME_AREA_EVERY:
            bounds = window_bounds(pid)
            area = (
                None
                if bounds is None
                else (bounds[0], bounds[1], bounds[2] - bounds[0], bounds[3] - bounds[1])
            )
            self.area = pid, now, area
        return self.area[2]

    def tsu_in_front(self):
        """Whether TSU itself is the app in front (not TurboHUD): where a key press goes (core.native_hud)."""
        pid = self._front_pid()
        return None if pid is None else front_is_tsu(pid, os.getpid(), self._runs_game)

    def press_space(self):
        """Press and let go of Space, as the keyboard would: to TSU in front, TSU's own key for hiding its
        HUD (core.native_hud). macOS posts it only for an app given the Accessibility permission (System
        Settings > Privacy & Security > Accessibility): without it, False (ask_key_access asks for it)."""
        if not self.key_access():
            log.info('Space not pressed: TurboHUD has no Accessibility permission')
            return False
        for down in (True, False):
            event = quartz.CGEventCreateKeyboardEvent(None, KEY_SPACE, down)
            if not event:
                log.info('Space not pressed: no key event')
                return False
            quartz.CGEventPost(HID_EVENT_TAP, event)
            quartz.CFRelease(event)
        return True

    def press_key(self, name):
        """Press and let go of a key by name (SINGLE_KEYS), or several held together ('shift+5'), as the keyboard
        would, to TSU in front: the next and previous car (core.director), a camera (core.watch_camera), the
        player's key that hides TSU's HUD (core.native_hud). Only with the Accessibility permission, as press_space; False without it."""
        if not self.key_access():
            log.info('%s not pressed: TurboHUD has no Accessibility permission', name)
            return False
        for index, (code, down, flags, modifier) in enumerate(key_events(name)):
            if index and '+' in name:
                time.sleep(CHORD_STEP)
            event = quartz.CGEventCreateKeyboardEvent(None, code, down)
            if not event:
                log.info('%s not pressed: no key event', name)
                return False
            if modifier:
                quartz.CGEventSetType(event, FLAGS_CHANGED)
            quartz.CGEventSetFlags(event, flags)
            quartz.CGEventPost(HID_EVENT_TAP, event)
            quartz.CFRelease(event)
        return True

    def click(self):
        """Click the left mouse button in TSU in front, as the player would: it closes TSU's replay control bar,
        which takes the keys while it shows (core.native_hud, core.director). Where the pointer is, or the middle
        of TSU's window if the pointer is outside it or over the bar (click_spot): never in another app's window,
        which the click would bring to the front. Only with the Accessibility permission; True if it went out."""
        pid = self._front_pid()
        window = window_bounds(pid) if pid else None
        if window is None or not self.key_access():
            log.info(
                'click not made: %s', 'no TSU window' if window is None else 'no Accessibility permission'
            )
            return False
        here = quartz.CGEventCreate(None)
        if not here:
            return False
        pointer = quartz.CGEventGetLocation(here)
        quartz.CFRelease(here)
        spot = click_spot((pointer.x, pointer.y), window)
        at = CGPoint(*spot) if spot is not None else pointer
        for kind in (MOUSE_DOWN, MOUSE_UP):
            event = quartz.CGEventCreateMouseEvent(None, kind, at, MOUSE_LEFT)
            if not event:
                return False
            quartz.CGEventPost(HID_EVENT_TAP, event)
            quartz.CFRelease(event)
        return True

    def key_access(self):
        """Whether macOS lets TurboHUD post key events (asks nothing); True where the system has no such
        check (before 10.15)."""
        preflight = getattr(quartz, 'CGPreflightPostEventAccess', None)
        return True if preflight is None else bool(preflight())

    def ask_key_access(self):
        """Ask macOS once for the permission to post key events: without it the system shows its own
        window pointing to Accessibility, which the player allows or not (TurboHUD changes no setting).
        True if it is given already."""
        if self.key_access():
            return True
        request = getattr(quartz, 'CGRequestPostEventAccess', None)
        return bool(request()) if request is not None else False

    def show_key_access(self, executable=None, run=None):
        """System Settings at Accessibility and TurboHUD.app in Finder (key_access_commands); `open` returns at
        once."""
        run = run or (lambda command: subprocess.run(command, capture_output=True, timeout=5, check=False))
        for command in key_access_commands(executable or sys.executable):
            try:
                run(command)
            except (OSError, subprocess.SubprocessError) as error:
                log.info('Accessibility settings: %s not opened (%s)', command[-1], error)
        log.info('Accessibility settings opened')

    def _front_pid(self):
        workspace = send(cls('NSWorkspace'), 'sharedWorkspace')
        front = send(workspace, 'frontmostApplication')
        return send(front, 'processIdentifier', restype=c_int32) if front else None

    def _runs_game(self, pid):
        """Whether process `pid` runs TSU (its command line, ps asked once a process); None where ps does not say."""
        if pid not in self.games:
            args = command_line(pid)
            if args is None:
                return None
            if len(self.games) >= 64:
                self.games.clear()
            self.games[pid] = runs_game(args)
        return self.games[pid]

    def prepare_app(self):
        # An accessory app: no Dock icon, and it may show over another app's full screen.
        # The bundled app says the same in its Info.plist (LSUIElement).
        send(
            self.app,
            'setActivationPolicy:',
            NS_ACTIVATION_POLICY_ACCESSORY,
            restype=c_bool,
            argtypes=[c_long],
        )

    def raise_window(self, widget):
        window = send(c_void_p(int(widget.winId())), 'window')
        send(window, 'setLevel:', WINDOW_LEVEL, restype=None, argtypes=[c_long])
        send(window, 'setCollectionBehavior:', COLLECTION_BEHAVIOR, restype=None, argtypes=[c_ulong])
        send(window, 'setHidesOnDeactivate:', False, restype=None, argtypes=[c_bool])
        return f'window level {WINDOW_LEVEL}, on every Space'

    def resized_by_player(self, widget):
        """Whether the player is dragging `widget`'s window larger or smaller now. macOS lets a window without a frame be
        taken at any edge, which Qt says nothing of (NSWindow inLiveResize)."""
        window = send(c_void_p(int(widget.winId())), 'window')
        return bool(window and send(window, 'inLiveResize', restype=c_bool))

    def mouse_held(self):
        """Whether the left mouse button is down now, also in a drag macOS runs itself, which Qt says nothing of."""
        return bool(send(cls('NSEvent'), 'pressedMouseButtons', restype=c_ulong) & 1)

    def keep_inactive(self, widget):
        """A click on `widget` (a Qt.Tool, so an NSPanel) leaves TSU the app in front (overlay.watch_rows). The style alone, set
        once the panel is made, does not reach the window server; _setPreventsActivation: does, where macOS has it."""
        window = send(c_void_p(int(widget.winId())), 'window')
        if not send(window, 'isKindOfClass:', cls('NSPanel'), restype=c_bool, argtypes=[c_void_p]):
            return
        style = send(window, 'styleMask', restype=c_ulong)
        send(window, 'setStyleMask:', style | NONACTIVATING_PANEL, restype=None, argtypes=[c_ulong])
        prevents = objc.sel_registerName(b'_setPreventsActivation:')
        if send(window, 'respondsToSelector:', prevents, restype=c_bool, argtypes=[c_void_p]):
            send(window, '_setPreventsActivation:', True, restype=None, argtypes=[c_bool])

    def place_below(self, widget, above):
        """`widget`'s window at the back of TurboHUD's level, beneath its other windows there (`above`
        among them): move mode's grid. Raised to the level after the sections already showed, the
        grid lay in front of them, and raising them again did not bring them forward (reported by
        the user on 2026-11-17)."""
        # On TurboHUD's level first, above TSU's full screen: the auto director's black cover (CoverWindow) was
        # never raised there, so it went below TSU, unseen. Also with nothing to go below: locked, the sections are
        # drawn in the canvas (one_window), their own windows hidden, so the cover had none and stayed below TSU
        # (reported by the user on 2026-12-11: no black screen on the Mac); the back of the level is beneath the
        # canvas all the same.
        self.raise_window(widget)
        window = send(c_void_p(int(widget.winId())), 'window')
        send(window, 'orderWindow:relativeTo:', NS_WINDOW_BELOW, 0, restype=None, argtypes=[c_long, c_long])
        return "beneath TurboHUD's windows" if above else "at the back of TurboHUD's level"

    def take_focus(self):
        # Become the active app, so the game (which hides the pointer) is not.
        workspace = send(cls('NSWorkspace'), 'sharedWorkspace')
        previous = send(workspace, 'frontmostApplication')
        self.previous = send(previous, 'retain') if previous else None
        send(self.app, 'activateIgnoringOtherApps:', True, restype=None, argtypes=[c_bool])

    def activate(self, widget):
        """`widget` in front of TurboHUD's other windows, with the keyboard. Raised to TurboHUD's level
        after it showed, a window went behind those already there: a file window opened behind the
        settings window and the sections (Add font..., reported by the user on 2026-11-17)."""
        window = send(c_void_p(int(widget.winId())), 'window')
        send(window, 'makeKeyAndOrderFront:', None, restype=None, argtypes=[c_void_p])
        send(window, 'orderFrontRegardless', restype=None)
        return 'in front'

    def to_front(self, widget):
        """`widget` in front of TurboHUD's other windows, the keyboard left where it is: raise_window alone puts it behind those
        already on the level (see activate; the section's bar lay behind the Track map, the user, 2026-12-30)."""
        window = send(c_void_p(int(widget.winId())), 'window')
        send(window, 'orderFrontRegardless', restype=None)

    def front_to_back(self, widgets):
        """`widgets` (shown) in the order of their windows, the foremost first."""

        def index(widget):
            window = send(c_void_p(int(widget.winId())), 'window')
            return send(window, 'orderedIndex', restype=c_long)

        return sorted(widgets, key=index)

    def give_focus_back(self):
        previous, self.previous = self.previous, None
        if previous:
            options = NS_APPLICATION_ACTIVATE_IGNORING_OTHER_APPS
            send(previous, 'activateWithOptions:', options, restype=c_bool, argtypes=[c_ulong])
            send(previous, 'release', restype=None)

    def register_hotkeys(self, on_hotkey):
        def handle(_call, event, _data):
            try:
                hotkey = EventHotKeyID()
                carbon.GetEventParameter(
                    event,
                    fourcc('----'),
                    fourcc('hkid'),
                    None,
                    ctypes.sizeof(hotkey),
                    None,
                    ctypes.byref(hotkey),
                )
                on_hotkey(hotkey.id)
            except Exception:  # an exception must not cross back into Carbon
                log.exception('hotkey handling failed')
            return 0

        self.handler = HANDLER(handle)  # keep a reference while it is installed
        spec = EventTypeSpec(fourcc('keyb'), 5)  # kEventClassKeyboard, kEventHotKeyPressed
        target = carbon.GetApplicationEventTarget()
        status = carbon.InstallEventHandler(target, self.handler, 1, ctypes.byref(spec), None, None)

        def register(key, number):
            ref = c_void_p()
            hotkey_id = EventHotKeyID(fourcc('TKit'), number)
            result = carbon.RegisterEventHotKey(
                key, CARBON_CONTROL | CARBON_SHIFT, hotkey_id, target, 0, ctypes.byref(ref)
            )
            if result == 0:
                self.hotkeys.append(ref)
            else:
                log.warning('hotkey %d not available (error %d)', number, result)
            return result == 0

        # Both, whatever the first gives. Only these two say whether there are shortcuts:
        # without one, move mode needs another way; a preset still loads from the panel.
        lock, quit_ = register(KEY_L, HOTKEY_LOCK), register(KEY_Q, HOTKEY_QUIT)
        self.lock_keys = ['Ctrl+Shift+L'] if lock else []
        for number, key in HOTKEY_PRESETS.items():
            register(KEYS_PRESET[key], number)
        register(KEY_S, HOTKEY_STANDINGS)
        register(KEY_D, HOTKEY_DIRECTOR)
        return status == 0 and lock and quit_

    def unregister_hotkeys(self):
        for ref in self.hotkeys:
            carbon.UnregisterEventHotKey(ref)
        self.hotkeys.clear()
