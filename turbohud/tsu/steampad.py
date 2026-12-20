"""The Steam Controller (2026) on Windows, read from its own reports: its buttons, triggers and left stick.

XInput (turbohud.tsu.xinput) does not show it: Steam makes it an Xbox-style controller only for the games Steam
starts. This listens to the reports the controller sends anyway (vendor 28DE; by its receiver, by cable or by
Bluetooth). Each channel is opened for reading only and shared, so Steam and the game keep the controller, and
this sends nothing to it (its rumble: turbohud.tsu.rumble). Tried by the user with its receiver on 2026-12-15, Steam
running (experiments/README.md, `steam_controller_probe.py`).

The reports' layout is the one SDL's driver describes (SDL_hidapi_steam_triton.c, steam/controller_structs.h).
"""

import ctypes
import logging
import struct
import threading
import time
from ctypes import wintypes

from turbohud.tsu.controller import AXIS_MAX, stick

log = logging.getLogger(__name__)

VALVE = 0x28DE
PRODUCTS = {0x1302: 'by cable', 0x1303: 'by Bluetooth', 0x1304: 'by its receiver', 0x1305: 'by a receiver'}
VENDOR_PAGE = 0xFF00  # usage pages from here on are the maker's own: not its mouse or keyboard
STATES = (0x42, 0x45, 0x47)  # the reports with the buttons: the same up to the touchpads
STATE = struct.Struct('<BBI3h')  # report, count, buttons, left trigger, right trigger, left stick across
# The buttons a player can choose, by their bit. Not the Steam and quick access buttons (Steam's own), the triggers
# (the pedals) or the touch sensors.
BUTTONS = {
    0: 'A', 1: 'B', 2: 'X', 3: 'Y', 5: 'R3', 6: 'View', 7: 'R4', 8: 'R5', 9: 'R1', 10: 'D-pad down',
    11: 'D-pad right', 12: 'D-pad left', 13: 'D-pad up', 14: 'Menu', 15: 'L3', 17: 'L4', 18: 'L5', 19: 'L1',
    22: 'Right pad', 26: 'Left pad',
}  # fmt: skip
FRESH_SECONDS = 1.0  # a controller that is on reports all the time (about 260 a second): silent, it is off
LOOK_SECONDS = 5.0  # how often to look for a controller while none reports
REST_SECONDS = 0.008  # between two rounds of reading: a few reports at once instead of a wake-up for each
OFF_REST_SECONDS = 0.25  # the same while no controller reports

GENERIC_READ, SHARE_READ_WRITE, OPEN_EXISTING, OVERLAPPED_FLAG = 0x80000000, 3, 3, 0x40000000
PRESENT_INTERFACES = 0x12
INVALID = ctypes.c_void_p(-1).value
IO_PENDING, WAIT_OBJECT_0 = 997, 0


class Guid(ctypes.Structure):
    _fields_ = [
        ('a', ctypes.c_uint32),
        ('b', ctypes.c_uint16),
        ('c', ctypes.c_uint16),
        ('d', ctypes.c_ubyte * 8),
    ]


class Interface(ctypes.Structure):
    """SP_DEVICE_INTERFACE_DATA."""

    _fields_ = [('size', ctypes.c_uint32), ('guid', Guid), ('flags', ctypes.c_uint32), ('r', ctypes.c_void_p)]


class Attributes(ctypes.Structure):
    """HIDD_ATTRIBUTES."""

    _fields_ = [
        ('size', ctypes.c_uint32),
        ('vendor', ctypes.c_uint16),
        ('product', ctypes.c_uint16),
        ('version', ctypes.c_uint16),
    ]


class Caps(ctypes.Structure):
    """HIDP_CAPS."""

    _fields_ = [
        ('usage', ctypes.c_uint16),
        ('page', ctypes.c_uint16),
        ('input', ctypes.c_uint16),
        ('rest', ctypes.c_uint16 * 29),
    ]


class Overlapped(ctypes.Structure):
    _fields_ = [
        ('internal', ctypes.c_void_p),
        ('high', ctypes.c_void_p),
        ('offset', ctypes.c_uint64),
        ('event', wintypes.HANDLE),
    ]


class Windows:
    """The calls of Windows this needs, with their types."""

    def __init__(self):
        self.kernel = kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.setup = setup = ctypes.WinDLL('setupapi', use_last_error=True)
        self.hid = hid = ctypes.WinDLL('hid', use_last_error=True)
        handle, dword, pointer = wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p
        kernel.CreateFileW.restype = handle
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, dword, dword, pointer, dword, dword, handle]
        kernel.CreateEventW.restype = handle
        kernel.CreateEventW.argtypes = [pointer, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        kernel.ReadFile.argtypes = [handle, pointer, dword, pointer, pointer]
        kernel.GetOverlappedResult.argtypes = [handle, pointer, pointer, wintypes.BOOL]
        kernel.WaitForSingleObject.argtypes = [handle, dword]
        kernel.ResetEvent.argtypes = [handle]
        kernel.CloseHandle.argtypes = [handle]
        kernel.CancelIo.argtypes = [handle]
        setup.SetupDiGetClassDevsW.restype = pointer
        setup.SetupDiGetClassDevsW.argtypes = [pointer, wintypes.LPCWSTR, wintypes.HWND, dword]
        setup.SetupDiEnumDeviceInterfaces.argtypes = [pointer, pointer, pointer, dword, pointer]
        setup.SetupDiGetDeviceInterfaceDetailW.argtypes = [pointer, pointer, pointer, dword, pointer, pointer]
        setup.SetupDiDestroyDeviceInfoList.argtypes = [pointer]
        hid.HidD_GetHidGuid.argtypes = [pointer]
        hid.HidD_GetAttributes.argtypes = [handle, pointer]
        hid.HidD_GetPreparsedData.argtypes = [handle, pointer]
        hid.HidD_FreePreparsedData.argtypes = [pointer]
        hid.HidP_GetCaps.argtypes = [pointer, pointer]

    def paths(self):
        """The path of each of Valve's HID devices there is now."""
        guid = Guid()
        self.hid.HidD_GetHidGuid(ctypes.byref(guid))
        devices = self.setup.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, PRESENT_INTERFACES)
        if devices in (None, INVALID):
            return []
        ask = self.setup.SetupDiGetDeviceInterfaceDetailW
        paths, index = [], 0
        while True:
            found = Interface(size=ctypes.sizeof(Interface))
            if not self.setup.SetupDiEnumDeviceInterfaces(
                devices, None, ctypes.byref(guid), index, ctypes.byref(found)
            ):
                break
            index += 1
            needed = wintypes.DWORD()
            ask(devices, ctypes.byref(found), None, 0, ctypes.byref(needed), None)
            text = ctypes.create_string_buffer(max(needed.value, 8) + 2)
            struct.pack_into('<I', text, 0, 8)  # SP_DEVICE_INTERFACE_DETAIL_DATA_W's own size, 64-bit
            if ask(devices, ctypes.byref(found), text, needed, None, None):
                path = ctypes.wstring_at(ctypes.addressof(text) + 4)
                if '28de' in path.lower():  # vid_28de, by Bluetooth vid&0228de
                    paths.append(path)
        self.setup.SetupDiDestroyDeviceInfoList(devices)
        return paths

    def open(self, path):
        """The Channel at `path`, or None where it is not a Steam Controller's own report channel."""
        handle = self.kernel.CreateFileW(
            path, GENERIC_READ, SHARE_READ_WRITE, None, OPEN_EXISTING, OVERLAPPED_FLAG, None
        )
        if handle in (None, INVALID):
            return None  # its mouse and keyboard: Windows keeps those to itself
        about, parsed, caps = Attributes(size=ctypes.sizeof(Attributes)), ctypes.c_void_p(), Caps()
        self.hid.HidD_GetAttributes(handle, ctypes.byref(about))
        if self.hid.HidD_GetPreparsedData(handle, ctypes.byref(parsed)):
            self.hid.HidP_GetCaps(parsed, ctypes.byref(caps))
            self.hid.HidD_FreePreparsedData(parsed)
        if about.vendor == VALVE and about.product in PRODUCTS and caps.page >= VENDOR_PAGE and caps.input:
            return Channel(self.kernel, handle, about.product, caps.input)
        self.kernel.CloseHandle(handle)
        return None


class Channel:
    """One of the controller's report channels, read without waiting. Its receiver has one for each controller."""

    def __init__(self, kernel, handle, product, length):
        self.kernel, self.handle, self.product = kernel, handle, product
        self.buffer = ctypes.create_string_buffer(length)
        self.waiting = Overlapped(event=kernel.CreateEventW(None, True, False, None))
        self.pending = False

    def read(self):
        """The next report's bytes, or None while there is none. OSError once the device is gone."""
        if not self.pending:
            self.kernel.ResetEvent(self.waiting.event)
            if not self.kernel.ReadFile(
                self.handle, self.buffer, len(self.buffer), None, ctypes.byref(self.waiting)
            ):
                error = ctypes.get_last_error()
                if error != IO_PENDING:
                    raise ctypes.WinError(error)
            self.pending = True
        if self.kernel.WaitForSingleObject(self.waiting.event, 0) != WAIT_OBJECT_0:
            return None
        self.pending = False
        size = wintypes.DWORD()
        if not self.kernel.GetOverlappedResult(
            self.handle, ctypes.byref(self.waiting), ctypes.byref(size), False
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return self.buffer.raw[: size.value]

    def close(self):
        """On the thread that read: CancelIo stops that thread's reads only."""
        self.kernel.CancelIo(self.handle)
        if self.pending:  # Windows writes into the buffer until the read has ended
            size = wintypes.DWORD()
            self.kernel.GetOverlappedResult(self.handle, ctypes.byref(self.waiting), ctypes.byref(size), True)
        self.kernel.CloseHandle(self.handle)
        self.kernel.CloseHandle(self.waiting.event)


def parse(data):
    """(buttons' bits, left trigger, right trigger, left stick across) of a report, or None for another kind."""
    if len(data) < STATE.size or data[0] not in STATES:
        return None
    return STATE.unpack_from(data)[2:]


class SteamPad:
    """The Steam Controller, read in a background thread; to the app the same as the other pads
    (turbohud.tsu.controller.Pad): `pedals()`, `steering()` and `pressed()`."""

    def __init__(self, system=None, clock=time.monotonic):
        self._system = system  # Windows, or a stand-in in the tests
        self._clock = clock
        self._lock = threading.Lock()
        self._held = {}  # channel -> its buttons' bits at the last report
        self._pressed = []
        self._latest = None  # the last report's (left trigger, right trigger, stick)
        self._heard = None
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self._run, name='turbohud-steampad', daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def feed(self, channel, data):
        """Take one report of `channel` (any key that tells the controllers apart)."""
        state = parse(data)
        if state is None:
            return
        buttons, *latest = state
        with self._lock:
            new = buttons & ~self._held.get(channel, buttons)  # held since before the first report: no press
            self._held[channel] = buttons
            self._pressed += [f'steam:{name}' for bit, name in BUTTONS.items() if new >> bit & 1]
            self._latest, self._heard = latest, self._clock()

    def _now(self):
        """The last report's (left trigger, right trigger, stick), or None with the controller off."""
        with self._lock:
            if self._heard is None or self._clock() - self._heard > FRESH_SECONDS:
                return None
            return self._latest

    def pedals(self):
        now = self._now()
        return None if now is None else (max(now[1], 0) / AXIS_MAX, max(now[0], 0) / AXIS_MAX)

    def steering(self):
        now = self._now()
        return None if now is None else stick(now[2])

    def pressed(self):
        """The buttons pressed since this was last asked."""
        with self._lock:
            pressed, self._pressed = self._pressed, []
        return pressed

    def _run(self):
        channels, paths = [], None
        try:
            if self._system is None:
                self._system = Windows()
            while not self._stop.is_set():
                # Looked for again while nothing reports: plugged in, or its receiver moved to another port.
                there = self._system.paths()
                if there != paths:
                    self._close(channels)
                    paths, channels = there, []
                    for path in paths:
                        channel = self._system.open(path)
                        if channel is not None:
                            channels.append(channel)
                    if channels:
                        log.info('controller: a Steam Controller %s', PRODUCTS[channels[0].product])
                if not self._listen(channels):
                    paths = None  # unplugged: open what is there now
                    self._stop.wait(FRESH_SECONDS)
        except Exception:  # without it the HUD goes on: the bars in TSU's thirds, no button
            log.exception('controller: the Steam Controller cannot be read')
        finally:
            self._close(channels)

    def _listen(self, channels):
        """Read until nothing came for LOOK_SECONDS (True) or a channel is gone (False)."""
        heard = self._clock()
        while not self._stop.is_set() and self._clock() - heard < LOOK_SECONDS:
            for channel in channels:
                try:
                    while not self._stop.is_set() and (data := channel.read()) is not None:
                        if parse(data) is not None:
                            heard = self._clock()
                            self.feed(channel, data)
                except OSError:
                    return False
            on = channels and self._clock() - heard < FRESH_SECONDS
            self._stop.wait(REST_SECONDS if on else OFF_REST_SECONDS)
        return True

    def _close(self, channels):
        for channel in channels:
            channel.close()
        with self._lock:
            self._held.clear()
