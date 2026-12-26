"""Rumble in the player's controller (turbohud.core.rumble says how strong), on Windows, macOS and Linux.

Through SDL 2 (zlib licence), the library games use for controllers, for Xbox-style, PlayStation, Switch Pro and
other ones. Only its library file is used, from the package pysdl2-dll, not its window or sound. It does not know
the Steam Controller of 2026: that one gets its own rumble report (SDL 3's SDL_hidapi_steam_triton.c,
steam/controller_structs.h), sent through SDL's access to HID devices.

On the Mac the same thread also reads the controllers (SdlPad; asked for by the user on 2026-12-20): the triggers and
the left stick for the pedal and steering bars, the buttons for the Standings' narrow view. Windows and Linux have
readers of their own (turbohud.tsu.controller).

Everything SDL does is on one thread, which runs only while the option is on or the controllers are read. Controllers
are opened shared, beside Steam and the game. Only a controller that was used lately rumbles, not one that lies on the
table.
"""

import ctypes
import importlib.util
import logging
import struct
import sys
import threading
import time
from collections import deque
from pathlib import Path

from turbohud.core.rumble import STILL
from turbohud.tsu.controller import AXIS_MAX, stick

log = logging.getLogger(__name__)

PACKAGE = 'sdl2dll'  # pysdl2-dll's module; never imported: it only holds the files
FOLDER = 'sdl'  # where the built app has the library (tools/build_app.py)
LIBRARIES = {'win32': 'SDL2.dll', 'darwin': 'SDL2.framework/Versions/A/SDL2', 'linux': 'libSDL2-2.0.so'}

INIT_GAMECONTROLLER = 0x2000  # brings the joysticks with it
HINTS = {
    'SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS': '1',  # TSU is in front, not TurboHUD
    'SDL_JOYSTICK_THREAD': '1',  # Windows: its messages on a thread of SDL's own, not Qt's
    'SDL_NO_SIGNAL_HANDLERS': '1',
    'SDL_TIMER_RESOLUTION': '0',  # leave Windows' timer as it is
    'SDL_JOYSTICK_HIDAPI_PS5_PLAYER_LED': '0',
    'SDL_JOYSTICK_HIDAPI_SWITCH_PLAYER_LED': '0',
    # Not set: SDL_JOYSTICK_HIDAPI_PS4_RUMBLE and _PS5_RUMBLE. They make a PlayStation controller rumble by Bluetooth,
    # but also change its reports until it is switched off, and a game that reads them the old way loses it. Where
    # Steam has changed them already, SDL sees it and it rumbles.
}
WINDOWS_HINTS = {  # Xbox-style ones through XInput alone, as turbohud.tsu.xinput reads them
    'SDL_JOYSTICK_RAWINPUT': '0',
    'SDL_JOYSTICK_HIDAPI_XBOX': '0',
}
AXIS_USED = 8000  # of 32767: how far a stick or trigger must move to count as used (not its jitter)
AXIS_KEPT = (
    2500  # and one used lately stays so by this much: flat out for long, the stick moves only a little
)
USED_SECONDS = 30.0
TICK_SECONDS = 0.02
REST_SECONDS = 0.1  # between two looks while nothing is felt
LASTS_MS = 250  # SDL stops the motors after this unless told again
RESTART_SECONDS = 1.0  # after restart(): once TSU is in front again
SAID_SECONDS = 30.0  # between two lines in the log on what was felt
REOPEN_SECONDS = 2.0  # at least, between two times controllers are opened anew because their rumble failed
TRY_SECONDS = 0.9  # each half of try_out()
TRY_CURB, TRY_TERRAIN = (0.0, 0.5), (0.8, 0.5)

# SDL's buttons a player can choose, by its number for them (SDL_GameControllerButton), named as on an Xbox-style
# controller. Not the guide button (the system's and Steam's own) or the triggers (the pedals).
BUTTONS = {
    0: 'A', 1: 'B', 2: 'X', 3: 'Y', 4: 'View', 6: 'Menu', 7: 'Left stick', 8: 'Right stick', 9: 'LB', 10: 'RB',
    11: 'D-pad up', 12: 'D-pad down', 13: 'D-pad left', 14: 'D-pad right', 15: 'Share', 16: 'Paddle 1',
    17: 'Paddle 2', 18: 'Paddle 3', 19: 'Paddle 4', 20: 'Touchpad',
}  # fmt: skip

# The Steam Controller's, as printed on it and as turbohud.tsu.steampad names them on Windows (each pressed by the user
# on the Mac on 2026-12-20). View is the left of the two in the middle; on Windows those two names are the other way
# round (docs/BACKLOG.md). SDL does not give its touchpads' clicks.
STEAM_BUTTONS = {
    **{button: name for button, name in BUTTONS.items() if button < 15},
    7: 'L3', 8: 'R3', 9: 'L1', 10: 'R1', 16: 'R4', 17: 'L4', 18: 'R5', 19: 'L5',
}  # fmt: skip
STEAM_NAME = 'Steam Controller'  # how SDL's name for it begins; the maker's number it gives there is Apple's

PAD_AXES = (4, 5, 0)  # SDL_GameControllerAxis: left trigger, right trigger (0 to 32767), left stick across
PRESSES_KEPT = 32

# 8BitDo's Ultimate 2 Wireless by Bluetooth: SDL has no rumble for it on the Mac, but it takes a report of its own (its
# number, then four strengths of 0 to 100; every one felt by the user on 2026-12-20).
EIGHTBITDO_NAME = '8BitDo Ultimate 2 Wireless'
EIGHTBITDO, EIGHTBITDO_PRODUCT = 0x2DC8, 0x6012
EIGHTBITDO_REPORT = 5
EIGHTBITDO_LEAST, EIGHTBITDO_EVERY = (
    0.04,
    0.2,
)  # seconds between two reports: changed strengths, the same again

# Its extra buttons, which SDL 2 does not name: number here (past SDL's) -> (byte, bit) of its report 1 of 34 bytes, sent
# since its firmware 1.03 (SDL 3's SDL_hidapi_8bitdo.c; the report's form read from the user's on 2026-12-23).
EIGHTBITDO_BUTTONS = {100: 'L4', 101: 'R4', 102: 'PL', 103: 'PR'}
EIGHTBITDO_BITS = {100: (10, 0x01), 101: (10, 0x02), 102: (8, 0x20), 103: (8, 0x04)}
EIGHTBITDO_STATE, EIGHTBITDO_STATE_SIZE = 1, 34
EIGHTBITDO_READS = 64  # reports taken at once, at most

VALVE = 0x28DE
STEAM_PRODUCTS = (0x1302, 0x1303, 0x1304, 0x1305)  # cable, Bluetooth, its receivers (turbohud.tsu.steampad)
VENDOR_PAGE = 0xFF00
STEAM_STATES = (0x42, 0x45, 0x47)
STEAM_STATE = struct.Struct(
    '<BBI3h'
)  # report, count, buttons, left trigger, right trigger, left stick across
STEAM_EVERY = 0.04  # the controller stops by itself after about 50 ms
STEAM_LOOK_SECONDS = 5.0
STEAM_ON_SECONDS = 1.0  # it reports all the time while it is on
STEAM_READS = 64  # reports taken at once, at most


def library_path(bundle=None, system=sys.platform):
    """SDL's library: in the built app, else in the installed package; None where there is none."""
    name = LIBRARIES.get('linux' if system.startswith('linux') else system)
    if name is None:
        return None
    bundle = getattr(sys, '_MEIPASS', None) if bundle is None else bundle
    if bundle:
        path = Path(bundle) / FOLDER / Path(name).name
    else:
        spec = importlib.util.find_spec(PACKAGE)
        if spec is None or not spec.submodule_search_locations:
            return None
        path = Path(next(iter(spec.submodule_search_locations))) / 'dll' / name
    return path if path.is_file() else None


def steam_report(low, high):
    """The Steam Controller's rumble report: its number, kind, intensity, then (speed, gain) left and right."""
    return struct.pack('<BBHHbHb', 0x80, 0, 0, round(low * 0xFFFF), 0, round(high * 0xFFFF), 0)


class HidInfo(ctypes.Structure):
    """SDL_hid_device_info."""


HidInfo._fields_ = [
    ('path', ctypes.c_char_p),
    ('vendor', ctypes.c_ushort),
    ('product', ctypes.c_ushort),
    ('serial', ctypes.c_void_p),
    ('release', ctypes.c_ushort),
    ('maker', ctypes.c_void_p),
    ('name', ctypes.c_void_p),
    ('page', ctypes.c_ushort),
    ('usage', ctypes.c_ushort),
    ('interface', ctypes.c_int),
    ('interface_class', ctypes.c_int),
    ('interface_subclass', ctypes.c_int),
    ('interface_protocol', ctypes.c_int),
    ('next', ctypes.POINTER(HidInfo)),
]


def load_sdl(path):
    """SDL's library with the types of the calls used here."""
    sdl = ctypes.CDLL(str(path))
    integer, pointer, text, size = ctypes.c_int, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t
    u8, u16, u32 = ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint32
    devices = ctypes.POINTER(HidInfo)
    for name, result, *arguments in (
        ('SDL_SetHint', integer, text, text),
        ('SDL_SetMainReady', None),
        ('SDL_Init', integer, u32),
        ('SDL_Quit', None),
        ('SDL_GetError', text),
        ('SDL_FlushEvents', None, u32, u32),
        ('SDL_JoystickUpdate', None),
        ('SDL_NumJoysticks', integer),
        ('SDL_IsGameController', integer, integer),
        ('SDL_JoystickGetDeviceInstanceID', ctypes.c_int32, integer),
        ('SDL_GameControllerOpen', pointer, integer),
        ('SDL_GameControllerClose', None, pointer),
        ('SDL_GameControllerGetButton', u8, pointer, integer),
        ('SDL_GameControllerGetAxis', ctypes.c_int16, pointer, integer),
        ('SDL_JoystickOpen', pointer, integer),
        ('SDL_JoystickClose', None, pointer),
        ('SDL_JoystickName', text, pointer),
        ('SDL_JoystickHasRumble', integer, pointer),
        ('SDL_JoystickRumble', integer, pointer, u16, u16, u32),
        ('SDL_JoystickNumAxes', integer, pointer),
        ('SDL_JoystickNumButtons', integer, pointer),
        ('SDL_JoystickNumHats', integer, pointer),
        ('SDL_JoystickGetAxis', ctypes.c_int16, pointer, integer),
        ('SDL_JoystickGetButton', u8, pointer, integer),
        ('SDL_JoystickGetHat', u8, pointer, integer),
        ('SDL_hid_enumerate', devices, u16, u16),
        ('SDL_hid_free_enumeration', None, devices),
        ('SDL_hid_open_path', pointer, text, integer),
        ('SDL_hid_set_nonblocking', integer, pointer, integer),
        ('SDL_hid_read', integer, pointer, text, size),
        ('SDL_hid_write', integer, pointer, text, size),
        ('SDL_hid_close', None, pointer),
    ):
        call = getattr(sdl, name)
        call.restype, call.argtypes = result, arguments
    return sdl


class Use:
    """When a controller was last used: a button, or a stick or trigger moved further than its jitter. While it is in use
    a smaller move keeps it so: with the throttle held and little steering, its rumble went after USED_SECONDS until the
    next large move."""

    def __init__(self):
        self.at = None
        self._buttons = self._axes = None

    def look(self, buttons, axes, now):
        if self._axes is None:
            self._buttons, self._axes = buttons, axes  # as it was found: not used yet
            return
        least = AXIS_KEPT if self.lately(now) else AXIS_USED
        moved = any(abs(a - b) >= least for a, b in zip(axes, self._axes))
        if moved or buttons != self._buttons:
            self._buttons, self._axes, self.at = buttons, axes, now

    def lately(self, now):
        return self.at is not None and now - self.at < USED_SECONDS


class SdlPad:
    """The controllers SDL knows as one, from their thread to the app's: to the app the same as the other systems'
    pads (turbohud.tsu.controller.Pad): `pedals()`, `steering()` and `pressed()`."""

    def __init__(self):
        self._lock = threading.Lock()
        self._held = {}  # a controller -> its buttons held at the last look
        self._axes = {}  # a controller -> its (throttle, brake, steering) at the last look
        self._pressed = deque(maxlen=PRESSES_KEPT)  # nobody asks while no button is chosen

    def stop(self):
        """Nothing to stop: the thread is Rumble's."""

    def feed(self, controller, held, axes, steam=False):
        """`held`: its buttons held; `steam`: whether it is a Steam Controller, with names of its own; `axes`: SDL's left trigger, right trigger and left stick across."""
        left, right, across = axes
        now = max(right, 0) / AXIS_MAX, max(left, 0) / AXIS_MAX, stick(across)
        with self._lock:
            new = held - self._held.get(controller, held)  # held since before the first look: no press
            self._held[controller] = held
            self._axes[controller] = now
            kind, names = ('steam', STEAM_BUTTONS) if steam else ('pad', {**BUTTONS, **EIGHTBITDO_BUTTONS})
            self._pressed += [f'{kind}:{names[button]}' for button in sorted(new) if button in names]

    def gone(self, controller):
        with self._lock:
            self._held.pop(controller, None)
            self._axes.pop(controller, None)

    def pedals(self):
        """(throttle, brake), 0 to 1 each, or None without a controller."""
        with self._lock:
            if not self._axes:
                return None
            return tuple(max(axes[i] for axes in self._axes.values()) for i in (0, 1))

    def steering(self):
        """The left stick across, -1 to 1, or None without a controller."""
        with self._lock:
            return max((axes[2] for axes in self._axes.values()), key=abs, default=None)

    def pressed(self):
        """The buttons pressed since this was last asked, as 'pad:LB' or 'steam:L4'."""
        with self._lock:
            pressed = list(self._pressed)
            self._pressed.clear()
        return pressed


class EightBitDo:
    """An 8BitDo's rumble, which SDL cannot give it, and its extra buttons, through its HID device `handle`."""

    STILL = bytes((EIGHTBITDO_REPORT, 0, 0, 0, 0))

    def __init__(self, sdl, handle):
        self.sdl, self.handle = sdl, handle
        self._sent, self._at = self.STILL, None  # the last report, and when
        self._extra = frozenset()  # its extra buttons held at the last read
        self._buffer = ctypes.create_string_buffer(64)
        sdl.SDL_hid_set_nonblocking(handle, 1)

    @classmethod
    def found(cls, sdl):
        """The first one there is, or None."""
        path, first = None, sdl.SDL_hid_enumerate(EIGHTBITDO, EIGHTBITDO_PRODUCT)
        device = first
        while device and path is None:
            info = device.contents
            if (info.vendor, info.product) == (EIGHTBITDO, EIGHTBITDO_PRODUCT):
                path = info.path
            device = info.next
        handle = sdl.SDL_hid_open_path(path, 0) if path else None  # 0: shared
        if first:
            sdl.SDL_hid_free_enumeration(first)
        return cls(sdl, handle) if handle else None

    def rumble(self, low, high, now):
        """False where the report could not be sent."""
        report = bytes((EIGHTBITDO_REPORT, round(low * 100), round(high * 100), 0, 0))
        if report == self.STILL:
            if self._sent == self.STILL:
                return True
        elif self._at is not None:
            wait = EIGHTBITDO_EVERY if report == self._sent else EIGHTBITDO_LEAST
            if now - self._at < wait - TICK_SECONDS / 2:
                return True
        self._sent, self._at = report, now
        return self.sdl.SDL_hid_write(self.handle, report, len(report)) >= 0

    def held(self):
        """Its extra buttons (EIGHTBITDO_BUTTONS) held in any report since the last call, so a quick press is not
        missed; without a new report those of the last one."""
        seen = None
        for _ in range(EIGHTBITDO_READS):
            size = self.sdl.SDL_hid_read(self.handle, self._buffer, len(self._buffer))
            if size <= 0:
                break
            data = self._buffer.raw
            if size < EIGHTBITDO_STATE_SIZE or data[0] != EIGHTBITDO_STATE:
                continue
            self._extra = frozenset(b for b, (byte, bit) in EIGHTBITDO_BITS.items() if data[byte] & bit)
            seen = (seen or frozenset()) | self._extra
        return self._extra if seen is None else seen

    def close(self):
        self.rumble(*STILL, 0.0)
        self.sdl.SDL_hid_close(self.handle)


class SdlPads:
    """The controllers SDL knows."""

    def __init__(self, sdl, pad=None):
        self.sdl = sdl
        self.pad = pad  # what they do goes there while listening (SdlPad)
        self._mapped = {}  # SDL's number for one listened to -> its handle as a gamepad, all by name
        self._steam = set()  # SDL's numbers of the Steam Controllers among them
        self._own = {}  # a controller's handle -> its own rumble (EightBitDo), where SDL has none for it
        self._open = {}  # SDL's number for it -> (its handle, Use), or None for one left alone
        self._uses = {}  # SDL's number for one closed to be opened anew -> its Use
        self._reopen_at = None  # not before then again

    def look(self, now, listen=False):
        sdl = self.sdl
        sdl.SDL_JoystickUpdate()
        sdl.SDL_FlushEvents(0, 0xFFFF)  # nobody reads them
        there = {sdl.SDL_JoystickGetDeviceInstanceID(i): i for i in range(sdl.SDL_NumJoysticks())}
        for number in [n for n in self._open if n not in there]:
            self._close(number)
        for number, index in there.items():
            if number not in self._open and number >= 0:
                self._open[number] = self._opened(index, self._uses.pop(number, None))
        self._uses.clear()
        for pad in self._open.values():
            if pad is not None:
                handle, use = pad
                use.look(*self._state(handle), now)
        if listen:
            self._listen(there)
        else:
            for number in list(self._mapped):
                self._unmap(number)

    def _listen(self, there):
        sdl = self.sdl
        for number, index in there.items():
            if self._open.get(number) is not None and number not in self._mapped:
                handle = sdl.SDL_GameControllerOpen(index)
                if handle:
                    self._mapped[number] = handle
                    name = (sdl.SDL_JoystickName(self._open[number][0]) or b'').decode('utf-8', 'replace')
                    if name.startswith(STEAM_NAME):
                        self._steam.add(number)
        for number, handle in self._mapped.items():
            held = frozenset(b for b in BUTTONS if sdl.SDL_GameControllerGetButton(handle, b))
            own = self._own.get(self._open[number][0]) if self._open.get(number) else None
            if own is not None:
                held |= own.held()
            axes = [sdl.SDL_GameControllerGetAxis(handle, axis) for axis in PAD_AXES]
            self.pad.feed(number, held, axes, number in self._steam)

    def _unmap(self, number):
        handle = self._mapped.pop(number, None)
        if handle is not None:
            self.sdl.SDL_GameControllerClose(handle)
            self._steam.discard(number)
            self.pad.gone(number)

    def _opened(self, index, use=None):
        sdl = self.sdl
        if not sdl.SDL_IsGameController(index):
            return None  # a wheel keeps its force feedback for the game
        handle = sdl.SDL_JoystickOpen(index)
        if not handle:
            return None
        name = (sdl.SDL_JoystickName(handle) or b'').decode('utf-8', 'replace')
        # Kept open either way: a PlayStation one by Bluetooth can rumble once Steam has set it up.
        rumbles = sdl.SDL_JoystickHasRumble(handle)
        if not rumbles and name.startswith(EIGHTBITDO_NAME):
            own = EightBitDo.found(sdl)
            if own is not None:
                self._own[handle], rumbles = own, True
        log.info('controller: %s%s', name, '' if rumbles else ' (no rumble now)')
        return handle, use or Use()

    def _state(self, handle):
        sdl = self.sdl
        buttons = [sdl.SDL_JoystickGetButton(handle, i) for i in range(sdl.SDL_JoystickNumButtons(handle))]
        buttons += [sdl.SDL_JoystickGetHat(handle, i) for i in range(sdl.SDL_JoystickNumHats(handle))]
        axes = [sdl.SDL_JoystickGetAxis(handle, i) for i in range(sdl.SDL_JoystickNumAxes(handle))]
        return buttons, axes

    def rumble(self, low, high, now, every=False):
        """Drive the controllers used lately (`every`: all of them), and stop the others. How many it drove."""
        failed, driven = [], 0
        for number, pad in self._open.items():
            if pad is not None:
                handle, use = pad
                on = every or use.lately(now)
                driven += on
                if handle in self._own:
                    if not self._own[handle].rumble(*((low, high) if on else STILL), now):
                        failed.append(number)
                    continue
                levels = (round(low * 0xFFFF), round(high * 0xFFFF)) if on else (0, 0)
                sent = self.sdl.SDL_JoystickRumble(handle, *levels, LASTS_MS)
                if sent < 0 and on and self.sdl.SDL_JoystickHasRumble(handle):
                    failed.append(number)
        if failed and (self._reopen_at is None or now >= self._reopen_at):
            self._reopen(failed, now)
        return driven

    def _reopen(self, numbers, now):
        """Close controllers whose rumble failed; the next look opens them anew. On the Mac SDL drives many through Apple's
        haptics engine: once macOS stops it, SDL never starts it again for a controller that stays open
        (SDL_mfijoystick.m, stoppedHandler). Not an Xbox one by Bluetooth: SDL writes to that itself and does not say
        whether it arrived (SDL_hidapi_rumble.c)."""
        self._reopen_at = now + REOPEN_SECONDS
        error = (self.sdl.SDL_GetError() or b'').decode('utf-8', 'replace')
        log.info('rumble: it failed (%s): the controller is opened anew', error)
        for number in numbers:
            _handle, self._uses[number] = self._open[number]
            self._close(number)

    def _close(self, number):
        self._unmap(number)
        pad = self._open.pop(number)
        if pad is not None:
            own = self._own.pop(pad[0], None)
            if own is not None:
                own.close()
            self.sdl.SDL_JoystickClose(pad[0])

    def close(self):
        for number in list(self._open):
            self._close(number)


class SteamPads:
    """The Steam Controller of 2026. Its receiver has a channel for each controller: only one that reports, a
    controller that is on, is ever sent anything."""

    def __init__(self, sdl):
        self.sdl = sdl
        self._paths = None
        self._channels = []  # [handle, Use, when it last reported]
        self._next_look = self._next_send = 0.0
        self._buffer = ctypes.create_string_buffer(64)

    def _found(self):
        found, first = [], self.sdl.SDL_hid_enumerate(VALVE, 0)
        device = first
        while device:
            info = device.contents
            # Linux may give no usage page (0): there the reports tell.
            if info.product in STEAM_PRODUCTS and (not info.page or info.page >= VENDOR_PAGE):
                found.append(info.path)
            device = info.next
        if first:
            self.sdl.SDL_hid_free_enumeration(first)
        return sorted(found)

    def _on(self, channel, now):
        return channel[2] is not None and now - channel[2] < STEAM_ON_SECONDS

    def look(self, now):
        if now >= self._next_look and not any(self._on(channel, now) for channel in self._channels):
            self._next_look = now + STEAM_LOOK_SECONDS
            paths = self._found()
            if paths != self._paths:
                self.close()
                self._paths = paths
                for path in paths:
                    handle = self.sdl.SDL_hid_open_path(path, 0)  # 0: shared
                    if handle:
                        self.sdl.SDL_hid_set_nonblocking(handle, 1)
                        self._channels.append([handle, Use(), None])
        if not all(self._read(channel, now) for channel in self._channels):
            self.close()  # unplugged: opened anew at a later look

    def _read(self, channel, now):
        """Take what the channel has sent; False once it is gone."""
        handle, use, heard = channel
        latest = None
        for _ in range(STEAM_READS):
            size = self.sdl.SDL_hid_read(handle, self._buffer, len(self._buffer))
            if size < 0:
                return False
            if not size:
                break
            data = self._buffer.raw
            if size >= STEAM_STATE.size and data[0] in STEAM_STATES:
                latest = STEAM_STATE.unpack_from(data)
        if latest is not None:
            if heard is None:
                log.info('rumble: a Steam Controller')
            channel[2] = now
            use.look(latest[2], latest[3:], now)
        return True

    def rumble(self, low, high, now, every=False):
        """Drive those that are on and used lately (`every`: all that are on). How many."""
        driven = [c for c in self._channels if self._on(c, now) and (every or c[1].lately(now))]
        if not (low or high):
            self._next_send = 0.0  # a stop goes out at once
        elif now < self._next_send:
            return len(driven)
        else:
            self._next_send = now + STEAM_EVERY - TICK_SECONDS / 2  # at the tick nearest to it
        report = steam_report(low, high)
        for handle, _use, _heard in driven:
            self.sdl.SDL_hid_write(handle, report, len(report))
        return len(driven)

    def close(self):
        for handle, _use, _heard in self._channels:
            self.sdl.SDL_hid_close(handle)
        self._channels, self._paths = [], None


class Said:
    """What was felt, for the log, a line each SAID_SECONDS at most: without it a log cannot tell a rumble TurboHUD did not
    send from one the controller did not get. With it how often TurboHUD itself cut it off, and why. `lost`: how often the
    news of the wheels stopped since it was last asked (Feel.take_lost)."""

    def __init__(self, lost=lambda: 0):
        self._lost = lost
        self._since = None  # when the first one not yet told of began
        self._times, self._strongest, self._driven = 0, 0.0, 0
        self._at, self._to = None, None  # the last time it was sent, and to how many
        self._unused = self._late = 0

    def felt(self, low, high, driven, began, now):
        """`driven`: how many controllers were sent it; `began`: it was still before."""
        if self._since is None:
            self._since = now
        self._times += began
        self._strongest = max(self._strongest, low, high)
        self._driven = max(self._driven, driven)
        self._unused += not driven and (began or self._to != 0)
        self._late += not began and self._at is not None and now - self._at > LASTS_MS / 1000
        self._at, self._to = now, driven

    def tell(self, now, ended=False):
        if self._since is None or (now - self._since < SAID_SECONDS and not ended):
            return
        cuts = (
            (self._unused, 'no controller used lately'),
            (self._lost(), 'no news of the wheels'),
            (self._late, 'sent too late'),
        )
        cut = ', '.join(f'{why} {times} times' for times, why in cuts if times)
        log.info(
            'rumble: felt %d times in %.0f s, at most %.0f%% strong, sent to %d controllers%s',
            self._times,
            now - self._since,
            self._strongest * 100,
            self._driven,
            f'; cut off: {cut}' if cut else '',
        )
        self.__init__(self._lost)


class Rumble:
    """The controllers' motors, following `feel` (turbohud.core.rumble.Feel) while switched on, and what the
    player does with them (`pad`) while listened to (listen): apart from each other, on the one thread."""

    def __init__(self, feel, path=None, load=load_sdl, clock=time.monotonic, system=sys.platform):
        self.feel = feel
        self.path = library_path() if path is None else path
        self._load = load
        self._clock = clock
        self._system = system
        self.pad = SdlPad()
        self._rumbles = self._listens = False
        self._stop = None  # the running thread's Event
        self._thread = None
        self._try_from = None
        self._restart_at = None  # when SDL is started anew (restart)

    @property
    def available(self):
        return self.path is not None

    @property
    def on(self):
        return self._rumbles

    def set_on(self, on):
        self._rumbles = on and self.available
        self._run_or_stop()

    def listen(self, on):
        """Read the controllers into `pad`, or no longer."""
        self._listens = on and self.available
        self._run_or_stop()

    def _run_or_stop(self):
        if self._rumbles or self._listens:
            if self._thread is not None:
                return
            self._stop = threading.Event()
            self._thread = threading.Thread(
                target=self._run, args=(self._stop,), name='turbohud-rumble', daemon=True
            )
            self._thread.start()
            return
        if self._thread is None:
            return
        self._stop.set()
        self._thread.join(timeout=2)
        self._thread = None

    def restart(self):
        """Start SDL anew in a moment, with every controller: what starting TurboHUD again does for a rumble that is gone."""
        self._restart_at = self._clock() + RESTART_SECONDS

    def _restart_due(self):
        at = self._restart_at
        return at is not None and self._clock() >= at

    def try_out(self):
        """Let every controller feel a curb, then terrain, for a moment each."""
        self._try_from = self._clock()

    def _wanted(self, now):
        """(low, high, whether in every controller) now."""
        if not self._rumbles:
            self._try_from = None
            return *STILL, False
        started = self._try_from
        if started is not None:
            if now - started < 2 * TRY_SECONDS:
                low, high = TRY_CURB if now - started < TRY_SECONDS else TRY_TERRAIN
                return low * self.feel.strength / 100, high * self.feel.strength / 100, True
            self._try_from = None
        return *self.feel.levels(), False

    def _run(self, stop):
        sdl = None
        try:
            sdl = self._load(self.path)
            while not stop.is_set():
                self._restart_at = None
                for name, value in {**HINTS, **(WINDOWS_HINTS if self._system == 'win32' else {})}.items():
                    sdl.SDL_SetHint(name.encode(), value.encode())  # SDL_Quit forgets them
                sdl.SDL_SetMainReady()
                if sdl.SDL_Init(INIT_GAMECONTROLLER) != 0:
                    log.warning('rumble: SDL does not start (%s)', sdl.SDL_GetError())
                    return
                self._drive(stop, SdlPads(sdl, self.pad), SteamPads(sdl))
                if not stop.is_set():
                    log.info('rumble: SDL started anew')
                    sdl.SDL_Quit()
        except Exception:  # without it the HUD goes on
            log.exception('rumble: the controllers cannot be reached')
        finally:
            if sdl is not None:
                sdl.SDL_Quit()

    def _drive(self, stop, known, steam):
        pads = (known, steam)
        felt, looked, said = False, None, Said(self.feel.take_lost)
        try:
            while not stop.is_set() and not self._restart_due():
                now = self._clock()
                low, high, every = self._wanted(now)
                feels = (low, high) != STILL
                listens = self._listens  # each tick: a press is seen only while the button is held
                if listens or feels or felt or looked is None or now - looked >= REST_SECONDS:
                    looked = now
                    known.look(now, listens)
                    if self._rumbles:
                        steam.look(now)
                    if feels or felt:  # once more as it ends: stop, in every one
                        driven = sum([pad.rumble(low, high, now, every or not feels) for pad in pads])
                        if feels:
                            said.felt(low, high, driven, not felt, now)
                said.tell(now)
                felt = feels
                stop.wait(TICK_SECONDS)
        finally:
            said.tell(self._clock(), ended=True)
            for pad in pads:
                pad.rumble(*STILL, self._clock(), True)
                pad.close()
