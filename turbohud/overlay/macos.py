"""macOS: what Qt cannot do, through ctypes. The window level above TSU's Fullscreen (26
while TSU is active) and on every Space, the app's activation around move mode, and
Carbon's system-wide hotkeys, which need no permission, and Space pressed for TSU (Quartz key
events, which need the Accessibility permission). Proven by the probes in experiments/, but for
the key events (2026-12-07, not yet seen on a Mac)."""

import ctypes
import ctypes.util
import logging
import os
import subprocess
from ctypes import c_bool, c_char_p, c_int32, c_long, c_uint32, c_ulong, c_void_p

from turbohud.core.front import front_is_tsu, runs_game
from turbohud.overlay import HOTKEY_DIRECTOR, HOTKEY_LOCK, HOTKEY_PRESETS, HOTKEY_QUIT, HOTKEY_STANDINGS

WINDOW_LEVEL = 1000  # NSScreenSaverWindowLevel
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
KEYS_PRESET = {1: 0x12, 2: 0x13, 3: 0x14, 4: 0x15, 5: 0x17}  # the keys 1 to 5 (kVK_ANSI_1 ...)
CARBON_CONTROL = 1 << 12
CARBON_SHIFT = 1 << 9
KEY_SPACE = 0x31  # kVK_Space: TSU's own key to hide and show its HUD (core.native_hud)
HID_EVENT_TAP = 0  # kCGHIDEventTap: posted as the keyboard's, so the app in front takes it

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

    def place_below(self, widget, above):
        """`widget`'s window at the back of TurboHUD's level, beneath its other windows there (`above`
        among them): move mode's grid. Raised to the level after the sections already showed, the
        grid lay in front of them, and raising them again did not bring them forward (reported by
        the user on 2026-11-17)."""
        if not above:
            return 'nothing to go below'
        window = send(c_void_p(int(widget.winId())), 'window')
        send(window, 'orderWindow:relativeTo:', NS_WINDOW_BELOW, 0, restype=None, argtypes=[c_long, c_long])
        return "beneath TurboHUD's windows"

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
        for number, preset in HOTKEY_PRESETS.items():
            register(KEYS_PRESET[preset], number)
        register(KEY_S, HOTKEY_STANDINGS)
        register(KEY_D, HOTKEY_DIRECTOR)
        return status == 0 and lock and quit_

    def unregister_hotkeys(self):
        for ref in self.hotkeys:
            carbon.UnregisterEventHotKey(ref)
        self.hotkeys.clear()
