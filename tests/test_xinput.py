"""The controller through XInput (Windows), with a stand-in for its library."""

import ctypes
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.tsu import xinput


class FakeXInput:
    """XInputGetState over `pads` {slot: (left trigger, right trigger, stick across)}."""

    def __init__(self, pads=None):
        self.pads = dict(pads or {})
        self.asked = []
        self.buttons = 0

    def XInputGetState(self, slot, state):
        self.asked.append(slot)
        if slot not in self.pads:
            return 1167  # ERROR_DEVICE_NOT_CONNECTED
        left, right, across = self.pads[slot]
        target = state._obj  # what ctypes.byref points at
        target.Gamepad.bLeftTrigger = left
        target.Gamepad.bRightTrigger = right
        target.Gamepad.sThumbLX = across
        target.Gamepad.wButtons = self.buttons
        return xinput.ERROR_SUCCESS


class XInputPadTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.library = FakeXInput()
        self.pad = xinput.XInputPad(self.library, clock=lambda: self.now)

    def test_triggers_and_stick(self):
        self.library.pads[1] = (0, 255, -32768)
        self.assertEqual(self.pad.pedals(), (1.0, 0.0))  # the right trigger is the throttle
        self.assertEqual(self.pad.steering(), -1.0)
        self.library.pads[1] = (51, 0, 0)
        throttle, brake = self.pad.pedals()
        self.assertEqual(throttle, 0.0)
        self.assertAlmostEqual(brake, 0.2)
        self.assertEqual(self.pad.steering(), 0.0)

    def test_a_button_counts_once_as_it_goes_down(self):
        self.library.pads[0] = (0, 0, 0)
        self.library.buttons = 0x1000  # A, held since before the first look
        self.assertEqual(self.pad.pressed(), [])
        self.library.buttons = 0x1100
        self.assertEqual(self.pad.pressed(), ['xbox:LB'])
        self.assertEqual(self.pad.pressed(), [])
        self.library.buttons = 0
        self.assertEqual(self.pad.pressed(), [])

    def test_without_a_controller_it_looks_again_only_now_and_then(self):
        self.assertIsNone(self.pad.steering())
        self.assertEqual(self.library.asked, [0, 1, 2, 3])
        self.library.pads[0] = (0, 0, 32767)
        self.assertIsNone(self.pad.steering())  # too soon to look again
        self.assertEqual(len(self.library.asked), 4)
        self.now += xinput.RESCAN_SECONDS
        self.assertEqual(self.pad.steering(), 1.0)

    def test_a_controller_unplugged(self):
        self.library.pads[0] = (0, 0, 32767)
        self.assertEqual(self.pad.steering(), 1.0)
        del self.library.pads[0]
        self.assertIsNone(self.pad.steering())

    def test_nothing_without_xinput(self):
        pad = xinput.XInputPad(None, clock=lambda: 0.0)
        pad._library = None  # as on a system without it
        self.assertIsNone(pad.pedals())
        self.assertIsNone(pad.steering())

    def test_the_structure_is_xinputs(self):
        self.assertEqual(ctypes.sizeof(xinput.Gamepad), 12)
        self.assertEqual(ctypes.sizeof(xinput.State), 16)

    @unittest.skipUnless(sys.platform == 'win32', 'XInput is Windows')
    def test_the_real_library_answers(self):
        pad = xinput.XInputPad()
        self.assertIsNotNone(pad._library)
        pad.steering()  # a controller or none: no error either way


if __name__ == '__main__':
    unittest.main()
