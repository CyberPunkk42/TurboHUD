"""The Steam Controller's own reports (Windows), with a stand-in for Windows' calls."""

import struct
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.tsu import steampad

L4, A, STEAM, LEFT_GRIP_TOUCHED = 1 << 17, 1 << 0, 1 << 16, 1 << 29


def report(buttons=0, left=0, right=0, across=0, number=0x42):
    """A report as the controller sends it: 54 bytes, the rest (sticks, pads, sensors) left at 0."""
    return struct.pack('<BBI3h', number, 7, buttons, left, right, across).ljust(54, b'\0')


class SteamPadTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.pad = steampad.SteamPad(clock=lambda: self.now)

    def test_nothing_before_a_report(self):
        self.assertIsNone(self.pad.pedals())
        self.assertIsNone(self.pad.steering())
        self.assertEqual(self.pad.pressed(), [])

    def test_triggers_and_stick(self):
        self.pad.feed(0, report(left=0, right=32767, across=-32767))
        self.assertEqual(self.pad.pedals(), (1.0, 0.0))  # the right trigger is the throttle
        self.assertEqual(self.pad.steering(), -1.0)

    def test_a_press_counts_once(self):
        for buttons in (0, L4, L4, 0, L4 | A):
            self.pad.feed(0, report(buttons))
        self.assertEqual(self.pad.pressed(), ['steam:L4', 'steam:A', 'steam:L4'])
        self.assertEqual(self.pad.pressed(), [])

    def test_held_before_the_first_report_is_no_press(self):
        self.pad.feed(0, report(L4))
        self.assertEqual(self.pad.pressed(), [])

    def test_steams_own_button_and_touches_are_left_out(self):
        self.pad.feed(0, report())
        self.pad.feed(0, report(STEAM | LEFT_GRIP_TOUCHED))
        self.assertEqual(self.pad.pressed(), [])

    def test_other_reports_say_nothing(self):
        self.pad.feed(0, report(right=32767, number=0x43))  # the battery
        self.pad.feed(0, b'\x42\x01')
        self.assertIsNone(self.pad.pedals())

    def test_a_controller_switched_off(self):
        self.pad.feed(0, report(right=32767))
        self.now += steampad.FRESH_SECONDS + 0.1
        self.assertIsNone(self.pad.pedals())
        self.assertIsNone(self.pad.steering())


class FakeChannel:
    product = 0x1304

    def __init__(self, reports, gone=False):
        self.reports, self.gone, self.closed = list(reports), gone, 0

    def read(self):
        if self.reports:
            return self.reports.pop(0)
        if self.gone:
            raise OSError('unplugged')
        return None

    def close(self):
        self.closed += 1


class FakeWindows:
    """`channels`: what each opening finds, one after the other."""

    def __init__(self, *channels):
        self.channels = list(channels)

    def paths(self):
        return ['mouse', 'controller']

    def open(self, path):
        return self.channels.pop(0) if path == 'controller' and self.channels else None


class ThreadTests(unittest.TestCase):
    def test_read_in_the_background_and_again_after_it_was_unplugged(self):
        first = FakeChannel([report(), report(L4)], gone=True)
        second = FakeChannel([report(), report(A)])
        pad = steampad.SteamPad(FakeWindows(first, second))
        pressed, end = [], time.monotonic() + 10
        pad.start()
        while len(pressed) < 2 and time.monotonic() < end:
            pressed += pad.pressed()
            time.sleep(0.01)
        pad.stop()
        self.assertEqual(pressed, ['steam:L4', 'steam:A'])
        self.assertEqual((first.closed, second.closed), (1, 1))

    @unittest.skipUnless(sys.platform == 'win32', 'Windows')
    def test_windows_can_be_asked_for_the_controllers(self):
        self.assertIsInstance(steampad.Windows().paths(), list)


if __name__ == '__main__':
    unittest.main()
