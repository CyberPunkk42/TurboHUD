"""The game controller's triggers and stick, read straight from the device (Linux), for pedal
bars and a steering bar that follow every bit of their travel.

TSU rounds throttle and brake to thirds before the car gets them (checked in a drive:
only 0, 1/3, 2/3 and 1 occur), so its own values move in steps. The controller reports
its triggers finely. This reads a gamepad through the Linux joystick interface
(`/dev/input/js*`), which the logged-in user may read; it never opens a keyboard. With
Steam Input the game sees a virtual "X-Box 360 pad": throttle on the right trigger
(axis 5), brake on the left (axis 2), each from -32767 (released) to 32767 (pressed).
Steering, rounded to thirds by TSU as well (measured in a race on 2026-11-29), is the left
stick across (axis 0), from -32767 (left) to 32767 (right).

Its buttons are read too, for the Standings' narrow view (NarrowButton).

What is here beside the Pad (stick, steered, combined, Pads, NarrowButton) is for Windows' controllers too
(turbohud.tsu.xinput, turbohud.tsu.steampad).
"""

import array
import glob
import logging
import math
import os
import re
import select
import struct
import threading
import time

THROTTLE_AXIS = 5  # right trigger on an Xbox-style pad
BRAKE_AXIS = 2  # left trigger
STEER_AXIS = 0  # left stick, across
# The stick's travel from the middle taken as straight: a stick seldom rests exactly in the middle.
STICK_DEAD = 0.1
AXIS_MIN, AXIS_MAX = -32767, 32767
PAD_NAMES = re.compile(r'x-?box|gamepad|game ?pad|controller|wheel|\bpad\b', re.IGNORECASE)
RESCAN_SECONDS = 2.0
CHOOSE_SECONDS = 10.0  # how long the settings wait for the button to choose (NarrowButton)
FRESH_SECONDS = 1.0  # a pad that has said nothing for longer may be gone

JS_EVENT_BUTTON = 0x01  # 0x81 for one held when the device was opened
JS_EVENT_AXIS = 0x02
JSIOCGNAME = 0x80806A13  # name, 128 bytes

log = logging.getLogger(__name__)


def trigger(value):
    """0 (released) to 1 (pressed) for a trigger axis value."""
    return min(max((value - AXIS_MIN) / (AXIS_MAX - AXIS_MIN), 0.0), 1.0)


def stick(value, top=AXIS_MAX):
    """-1 (full left) to 1 (full right) for a stick axis value from -`top` to `top`: 0 within the
    dead zone in the middle (STICK_DEAD), and from there out to the end."""
    share = min(max(value / top, -1.0), 1.0)
    if abs(share) <= STICK_DEAD:
        return 0.0
    return math.copysign((abs(share) - STICK_DEAD) / (1.0 - STICK_DEAD), share)


def steered(game, pad, active=None):
    """(steering, the controller in use) for the steering bar: the stick (`pad`, from stick()) while
    it is off the middle, so it shows every bit of its travel; else TSU's own value (`game`, in
    thirds), so a keyboard still shows. `active`: whether TSU has the controller active (True), the
    keyboard (False) or not known (None); with the keyboard active the stick is not shown, as TSU
    does not steer by it then. In use: TSU's own word where it has one, else whether the stick is
    off the middle, None where neither is known."""
    if pad is None or active is False:
        return game, active
    if pad != 0.0:
        return pad, True if active is None else active
    return game, False if active is None else active


def device_name(fd):
    import fcntl  # Linux only: the rest of this module is for Windows too

    name = array.array('B', [0] * 128)
    fcntl.ioctl(fd, JSIOCGNAME, name)
    return bytes(name).split(b'\0', 1)[0].decode('utf-8', 'replace')


def is_pad(name):
    return bool(PAD_NAMES.search(name))


class Pad:
    """Reads the first gamepad found in a background thread; `pedals()` gives the latest
    (throttle, brake), or None without a pad."""

    def __init__(
        self,
        pattern='/dev/input/js*',
        throttle_axis=THROTTLE_AXIS,
        brake_axis=BRAKE_AXIS,
        clock=time.monotonic,
        steer_axis=STEER_AXIS,
    ):
        self.pattern = pattern
        self.throttle_axis = throttle_axis
        self.brake_axis = brake_axis
        self.steer_axis = steer_axis
        self._clock = clock
        self._axes = {}
        self._pressed = []
        self._heard = 0.0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None

    def pedals(self):
        with self._lock:
            if not self._heard or self._clock() - self._heard > FRESH_SECONDS:
                return None
            if self.throttle_axis not in self._axes or self.brake_axis not in self._axes:
                return None
            return trigger(self._axes[self.throttle_axis]), trigger(self._axes[self.brake_axis])

    def steering(self):
        """The left stick across, -1 to 1 (stick()), or None without a pad or before it moved. Not
        taken as gone when silent, as the pedals are: the device tells only changes, and a stick held
        in a turn says nothing."""
        with self._lock:
            if self.steer_axis not in self._axes:
                return None
            return stick(self._axes[self.steer_axis])

    def pressed(self):
        """The buttons pressed since this was last asked, as 'js:5' (its fifth: the interface gives numbers)."""
        with self._lock:
            pressed, self._pressed = self._pressed, []
        return pressed

    def feed(self, data):
        """Take raw joystick events (8 bytes each: time, value, type, number)."""
        with self._lock:
            for index in range(0, len(data) - 7, 8):
                _time, value, kind, number = struct.unpack_from('<IhBB', data, index)
                if kind & JS_EVENT_AXIS:
                    self._axes[number] = value
                elif kind == JS_EVENT_BUTTON and value:
                    self._pressed.append(f'js:{number + 1}')
            self._heard = self._clock()

    def start(self):
        self._thread = threading.Thread(target=self._run, name='turbohud-pad', daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def _open(self):
        for path in sorted(glob.glob(self.pattern)):
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            try:
                name = device_name(fd)
            except OSError:
                name = ''
            if is_pad(name):
                log.info('controller: reading the triggers and stick of %s (%s)', name, path)
                return fd
            os.close(fd)
        return None

    def _run(self):
        fd = None
        while not self._stop.is_set():
            if fd is None:
                fd = self._open()
                if fd is None:
                    self._stop.wait(RESCAN_SECONDS)
                    continue
            try:
                if select.select([fd], [], [], 0.2)[0]:
                    self.feed(os.read(fd, 8 * 256))
            except BlockingIOError:
                continue
            except OSError:
                # Unplugged, or Steam took its virtual pad away: look again.
                os.close(fd)
                fd = None
                with self._lock:
                    self._axes, self._heard = {}, 0.0
        if fd is not None:
            os.close(fd)


def combined(game, pad):
    """The pedal bars' (throttle, brake): the greater of the game's value and the pad's,
    so a pad shows its full travel and a keyboard still shows through the game."""
    if pad is None:
        return game
    if game is None:
        return pad
    return tuple(None if g is None and p is None else max(g or 0.0, p or 0.0) for g, p in zip(game, pad))


class Pads:
    """Several pads as one (Windows: XInput's and the Steam Controller): the one used shows."""

    def __init__(self, *pads):
        self.pads = pads

    def start(self):
        for pad in self.pads:
            pad.start()

    def stop(self):
        for pad in self.pads:
            pad.stop()

    def pedals(self):
        pedals = None
        for pad in self.pads:
            pedals = combined(pedals, pad.pedals())
        return pedals

    def steering(self):
        return max((s for pad in self.pads if (s := pad.steering()) is not None), key=abs, default=None)

    def pressed(self):
        return [button for pad in self.pads for button in pad.pressed()]


def button_label(button):
    """What the settings call a button ('steam:L4', 'xbox:LB', 'js:5', 'pad:Y'), '' for none."""
    kind, _colon, name = button.partition(':')
    labels = {'steam': f'{name} (Steam Controller)', 'js': f'Button {name}', 'pad': f'{name} (controller)'}
    return labels.get(kind, name)  # a letter alone was overlooked on the Mac (the user, 2026-12-20)


class NarrowButton:
    """The controller button that switches the Standings' narrow view (asked for by the user on 2026-12-15): which
    one it is, and the waiting for the player to press the one they want. `look()` is asked often, while `busy`."""

    def __init__(self, pad, button='', clock=time.monotonic):
        self.pad = pad
        self.button = button
        self._clock = clock
        self._until = None  # when the waiting for a button to choose ends

    @property
    def waiting(self):
        return self._until is not None

    @property
    def busy(self):
        """Whether there is anything to look for."""
        return self.waiting or bool(self.button)

    def forget(self):
        """Presses from before now count for nothing."""
        self.pad.pressed()

    def wait(self, on=True):
        """Take the next button pressed as the one, within CHOOSE_SECONDS; or stop waiting."""
        self.forget()
        self._until = self._clock() + CHOOSE_SECONDS if on else None

    def look(self, in_front, pressed=None):
        """'chosen' (the button is in `button`), 'gave up' (none was pressed in time), 'pressed' (switch the view)
        or None. `in_front()`: whether TSU is in front, so that a controller used for something else leaves the
        HUD alone. `pressed`: the buttons pressed, taken from the pad once for several buttons (else taken here)."""
        pressed = self.pad.pressed() if pressed is None else pressed
        if self.waiting:
            if pressed:
                self.button, self._until = pressed[0], None
                return 'chosen'
            if self._clock() >= self._until:
                self._until = None
                return 'gave up'
            return None
        return 'pressed' if self.button and self.button in pressed and in_front() else None


def for_tsu(native):
    """Whether a controller's press is meant for TSU: it is in front, or the system cannot tell."""
    if hasattr(native, 'tsu_in_front'):
        return native.tsu_in_front() is True
    ask = getattr(native, 'game_in_front', None)
    return ask is None or ask() is not False


def for_layouts(native, moving):
    """The same for the buttons that step through the layouts: in move mode (`moving`) also with TurboHUD itself in
    front, to try them at once (asked for by the user on 2026-12-23); never with another program there."""
    return for_tsu(native) or (moving and native.game_in_front() is True)


def key_code(key):
    """A chosen keyboard key's code ('vk:78:N', Windows' virtual-key code 78), or None for none."""
    kind, _colon, rest = key.partition(':')
    code = rest.partition(':')[0]
    return int(code) if kind == 'vk' and code.isdigit() and 0 < int(code) < 256 else None


def key_label(key):
    """What the settings call a chosen keyboard key ('vk:78:N' -> 'N'), '' for none."""
    if key_code(key) is None:
        return ''
    return key.split(':', 2)[2] or f'Key {key_code(key)}'


class KeyPress:
    """A keyboard key's presses (the names above the cars' key, asked for by the user on 2026-12-21), from whether it
    is down, asked often: True once each time it goes down. None (TSU not in front): it starts afresh, so a key held
    as TSU comes to the front is no press."""

    def __init__(self):
        self.down = None

    def look(self, down):
        pressed = down is True and self.down is False
        self.down = None if down is None else bool(down)
        return pressed
