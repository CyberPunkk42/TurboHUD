import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.tsu import controller


def event(number, value, kind=0x02):
    return struct.pack('<IhBB', 0, value, kind, number)


class TriggerTests(unittest.TestCase):
    def test_released_half_and_pressed(self):
        self.assertEqual(controller.trigger(-32767), 0.0)
        self.assertAlmostEqual(controller.trigger(0), 0.5)
        self.assertEqual(controller.trigger(32767), 1.0)

    def test_only_gamepads_are_read(self):
        self.assertTrue(controller.is_pad('Microsoft X-Box 360 pad 0'))
        self.assertTrue(controller.is_pad('Logitech G29 Driving Force Racing Wheel'))
        self.assertFalse(controller.is_pad('2.4G Dongle'))
        self.assertFalse(controller.is_pad('Razer Basilisk V3 X HyperSpeed Keyboard'))


class PadTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.pad = controller.Pad(clock=lambda: self.now)

    def test_nothing_before_the_pad_said_anything(self):
        self.assertIsNone(self.pad.pedals())

    def test_triggers_from_events(self):
        self.pad.feed(event(5, 16383) + event(2, -32767) + event(0, 1200) + event(3, 1, kind=0x01))
        throttle, brake = self.pad.pedals()
        self.assertAlmostEqual(throttle, 0.75, places=3)
        self.assertEqual(brake, 0.0)

    def test_a_silent_pad_counts_as_gone(self):
        self.pad.feed(event(5, 32767) + event(2, -32767))
        self.now += 5
        self.assertIsNone(self.pad.pedals())


class StickTests(unittest.TestCase):
    """The steering bar from the controller's stick (asked for by the user on 2026-11-29: finer than
    TSU's thirds)."""

    def test_from_full_left_to_full_right(self):
        self.assertEqual(controller.stick(-32767), -1.0)
        self.assertEqual(controller.stick(32767), 1.0)
        self.assertEqual(controller.stick(-32768), -1.0)  # XInput's one further left
        halfway = controller.STICK_DEAD + (1 - controller.STICK_DEAD) / 2
        self.assertAlmostEqual(controller.stick(halfway * 32767), 0.5, places=4)

    def test_straight_near_the_middle(self):
        self.assertEqual(controller.stick(0), 0.0)
        self.assertEqual(controller.stick(controller.STICK_DEAD * 32767), 0.0)
        self.assertEqual(controller.stick(-controller.STICK_DEAD * 32767), 0.0)
        self.assertGreater(controller.stick((controller.STICK_DEAD + 0.01) * 32767), 0.0)

    def test_from_events(self):
        pad = controller.Pad(clock=lambda: 0.0)
        self.assertIsNone(pad.steering())  # not moved yet
        pad.feed(event(0, -32767))
        self.assertEqual(pad.steering(), -1.0)

    def test_held_in_a_turn_it_stays(self):
        now = [100.0]
        pad = controller.Pad(clock=lambda: now[0])
        pad.feed(event(0, 32767))
        now[0] += 60  # the device tells only changes
        self.assertEqual(pad.steering(), 1.0)


class SteeredTests(unittest.TestCase):
    def test_the_stick_while_it_is_used(self):
        self.assertEqual(controller.steered(1 / 3, 0.42), (0.42, True))

    def test_the_game_while_the_stick_rests(self):
        self.assertEqual(controller.steered(-1.0, 0.0), (-1.0, False))  # the keyboard
        self.assertEqual(controller.steered(0.0, 0.0), (0.0, False))

    def test_the_game_without_a_controller(self):
        self.assertEqual(controller.steered(2 / 3, None), (2 / 3, None))
        self.assertEqual(controller.steered(None, None), (None, None))

    def test_tsus_word_on_the_device(self):
        # A Steam Controller: TurboHUD cannot see it, TSU says it is in use (found 2026-11-29).
        self.assertEqual(controller.steered(1 / 3, None, True), (1 / 3, True))
        self.assertEqual(controller.steered(1 / 3, None, False), (1 / 3, False))
        # The keyboard active: a stick nudged on a controller lying by is not shown.
        self.assertEqual(controller.steered(-1.0, 0.3, False), (-1.0, False))
        self.assertEqual(controller.steered(1 / 3, 0.42, True), (0.42, True))
        self.assertEqual(controller.steered(0.0, 0.0, True), (0.0, True))  # straight, with the controller


class CombinedTests(unittest.TestCase):
    def test_the_greater_of_game_and_pad(self):
        self.assertEqual(controller.combined((1 / 3, 0.0), (0.4, 0.1)), (0.4, 0.1))
        self.assertEqual(controller.combined((1.0, 0.0), (0.2, 0.0)), (1.0, 0.0))  # keyboard

    def test_either_alone(self):
        self.assertEqual(controller.combined((1.0, 0.0), None), (1.0, 0.0))
        self.assertEqual(controller.combined(None, (0.5, 0.0)), (0.5, 0.0))
        self.assertEqual(controller.combined((None, None), (0.5, 0.2)), (0.5, 0.2))


if __name__ == '__main__':
    unittest.main()
