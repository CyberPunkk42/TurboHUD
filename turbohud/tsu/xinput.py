"""The game controller on Windows, through XInput (Windows' own controller interface, no
install needed), for pedal bars and a steering bar that follow every bit of their travel.

TSU rounds throttle, brake and steering to thirds before the car gets them (measured in a
race on 2026-11-29: steering took only -1, -2/3, ..., 1). XInput reports the controller
finely: the triggers from 0 to 255, the left stick across from -32768 (left) to 32767 (right).
Asked for by the user on 2026-11-29. Read on demand, from the HUD's own loop: one call is a
few microseconds while a controller is connected. With none, the four slots are looked at again
every few seconds only, as asking an empty slot is slow.

XInput sees Xbox-style controllers. Another controller that only Steam Input turns into an Xbox
one for the game is not seen here: the Steam Controller has a reader of its own (turbohud.tsu.steampad), with
any other the bars show TSU's own thirds.
"""

import ctypes
import logging
import time

from turbohud.tsu.controller import stick

log = logging.getLogger(__name__)

SLOTS = 4  # XInput's controllers
RESCAN_SECONDS = 3.0  # how often to look for a controller while none is connected
ERROR_SUCCESS = 0
TRIGGER_MAX = 255
LIBRARIES = ('xinput1_4', 'xinput1_3', 'xinput9_1_0')  # Windows 8 and later, then older ones
# wButtons' bits. Not the triggers (the pedals).
BUTTONS = {
    0x0001: 'D-pad up', 0x0002: 'D-pad down', 0x0004: 'D-pad left', 0x0008: 'D-pad right', 0x0010: 'Menu',
    0x0020: 'View', 0x0040: 'Left stick', 0x0080: 'Right stick', 0x0100: 'LB', 0x0200: 'RB', 0x1000: 'A',
    0x2000: 'B', 0x4000: 'X', 0x8000: 'Y',
}  # fmt: skip


class Gamepad(ctypes.Structure):
    """XINPUT_GAMEPAD."""

    _fields_ = [
        ('wButtons', ctypes.c_ushort),
        ('bLeftTrigger', ctypes.c_ubyte),
        ('bRightTrigger', ctypes.c_ubyte),
        ('sThumbLX', ctypes.c_short),
        ('sThumbLY', ctypes.c_short),
        ('sThumbRX', ctypes.c_short),
        ('sThumbRY', ctypes.c_short),
    ]


class State(ctypes.Structure):
    """XINPUT_STATE."""

    # A DWORD: 32 bits. Not c_ulong, which is 64 bits on macOS and Linux (where the tests run too).
    _fields_ = [('dwPacketNumber', ctypes.c_uint32), ('Gamepad', Gamepad)]


def load_library():
    """XInput's library, or None where there is none (not Windows, or none of LIBRARIES)."""
    loader = getattr(ctypes, 'WinDLL', None)
    if loader is None:
        return None
    for name in LIBRARIES:
        try:
            return loader(name)
        except OSError:
            continue
    log.info('controller: no XInput on this system')
    return None


class XInputPad:
    """The first connected XInput controller: `pedals()` (throttle, brake) from its triggers and
    `steering()` from its left stick, or None without one. The same as the Linux Pad
    (turbohud.tsu.controller) to the app."""

    def __init__(self, library=None, clock=time.monotonic):
        self._library = library if library is not None else load_library()
        self._clock = clock
        self._slot = None  # the controller's slot, once found
        self._next_scan = 0.0  # when to look for one again
        self._held = None  # the buttons held when pressed() was last asked; None: not known

    def start(self):
        """Nothing to start: it is read when asked."""

    def stop(self):
        """Nothing to stop."""

    def pedals(self):
        pad = self._gamepad()
        if pad is None:
            return None
        return pad.bRightTrigger / TRIGGER_MAX, pad.bLeftTrigger / TRIGGER_MAX

    def steering(self):
        pad = self._gamepad()
        return None if pad is None else stick(pad.sThumbLX)

    def pressed(self):
        """The buttons pressed since this was last asked, as 'xbox:LB'. A press is seen only while held, so it is
        asked every few hundredths of a second."""
        pad = self._gamepad()
        if pad is None:
            self._held = None
            return []
        new = 0 if self._held is None else pad.wButtons & ~self._held
        self._held = pad.wButtons
        return [f'xbox:{name}' for bit, name in BUTTONS.items() if new & bit]

    def _get(self, slot):
        state = State()
        if self._library.XInputGetState(slot, ctypes.byref(state)) != ERROR_SUCCESS:
            return None
        return state.Gamepad

    def _gamepad(self):
        """The controller's state now, or None."""
        if self._library is None:
            return None
        if self._slot is not None:
            pad = self._get(self._slot)
            if pad is not None:
                return pad
            log.info('controller: XInput controller %d gone', self._slot + 1)
            self._slot = None
        now = self._clock()
        if now < self._next_scan:
            return None
        self._next_scan = now + RESCAN_SECONDS
        for slot in range(SLOTS):
            pad = self._get(slot)
            if pad is not None:
                self._slot = slot
                log.info('controller: reading the triggers and stick of XInput controller %d', slot + 1)
                return pad
        return None
