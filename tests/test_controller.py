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


class FakePad:
    """A pad that holds what the test says."""

    def __init__(self, pedals=None, steering=None):
        self.now, self.across, self.new = pedals, steering, []

    def pedals(self):
        return self.now

    def steering(self):
        return self.across

    def pressed(self):
        new, self.new = self.new, []
        return new


class FrontTests(unittest.TestCase):
    """Which program in front lets a controller's press count."""

    class Native:
        def __init__(self, tsu, ours):
            self.tsu, self.ours = tsu, ours

        def tsu_in_front(self):
            return self.tsu

        def game_in_front(self):  # TSU or TurboHUD
            return self.tsu or self.ours

    def test_the_layouts_buttons_work_in_move_mode_too(self):
        # Asked for by the user on 2026-12-23: to try them at once.
        for tsu, ours, moving, layouts, others in (
            (True, False, False, True, True),
            (True, False, True, True, True),
            (False, True, True, True, False),  # TurboHUD's window, in move mode
            (False, True, False, False, False),  # its install window, say, with the HUD locked
            (False, False, True, False, False),  # another program
        ):
            with self.subTest(tsu=tsu, ours=ours, moving=moving):
                native = self.Native(tsu, ours)
                self.assertEqual(controller.for_layouts(native, moving), layouts)
                self.assertEqual(controller.for_tsu(native), others)

    def test_where_the_system_cannot_tell(self):
        self.assertTrue(controller.for_tsu(object()) and controller.for_layouts(object(), True))


class PressTests(unittest.TestCase):
    """The controller button for the Standings' narrow view (asked for by the user on 2026-12-15)."""

    def setUp(self):
        self.now = 100.0
        self.pad = FakePad()
        self.button = controller.NarrowButton(self.pad, 'steam:L4', clock=lambda: self.now)

    def look(self, *pressed, in_front=True):
        self.pad.new = list(pressed)
        return self.button.look(lambda: in_front)

    def test_linux_buttons_pressed_not_released_or_held_at_the_start(self):
        pad = controller.Pad()
        pad.feed(event(4, 1, kind=0x81) + event(4, 0, kind=0x01) + event(4, 1, kind=0x01))
        self.assertEqual(pad.pressed(), ['js:5'])
        self.assertEqual(pad.pressed(), [])

    def test_its_press_switches_the_view(self):
        self.assertEqual(self.look('steam:L4'), 'pressed')
        self.assertIsNone(self.look())
        self.assertIsNone(self.look('steam:R4'))
        self.assertIsNone(self.look('xbox:L4'))  # another controller's

    def test_not_with_another_program_in_front(self):
        self.assertIsNone(self.look('steam:L4', in_front=False))

    def test_the_next_press_is_chosen_and_switches_nothing(self):
        self.pad.new = ['steam:A']  # from before Set… was clicked
        self.button.wait()
        self.assertTrue(self.button.waiting)
        self.assertIsNone(self.look(in_front=False))
        self.assertEqual(self.look('steam:R5', in_front=False), 'chosen')  # TurboHUD itself is in front then
        self.assertEqual(self.button.button, 'steam:R5')
        self.assertFalse(self.button.waiting)

    def test_no_press_in_time_keeps_the_button(self):
        self.button.wait()
        self.now += controller.CHOOSE_SECONDS
        self.assertEqual(self.look(), 'gave up')
        self.assertEqual(self.button.button, 'steam:L4')
        self.assertFalse(self.button.waiting)

    def test_nothing_to_look_for_without_a_button(self):
        button = controller.NarrowButton(self.pad)
        self.assertFalse(button.busy)
        button.wait()
        self.assertTrue(button.busy)
        button.wait(False)
        self.assertFalse(button.busy)

    def test_names_for_the_settings(self):
        names = [controller.button_label(b) for b in ('steam:L4', 'xbox:LB', 'js:5', 'pad:Y', '')]
        self.assertEqual(names, ['L4 (Steam Controller)', 'LB', 'Button 5', 'Y (controller)', ''])

    def test_two_pads_as_one(self):
        xbox, steam = FakePad(), FakePad((0.25, 0.0), -0.5)
        both = controller.Pads(xbox, steam)
        self.assertEqual((both.pedals(), both.steering()), ((0.25, 0.0), -0.5))
        xbox.now, xbox.across, xbox.new, steam.new = (1.0, 0.0), 0.0, ['xbox:A'], ['steam:A']
        self.assertEqual((both.pedals(), both.steering()), ((1.0, 0.0), -0.5))
        self.assertEqual(both.pressed(), ['xbox:A', 'steam:A'])
        self.assertIsNone(controller.Pads(FakePad()).steering())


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


class NamesKeyTests(unittest.TestCase):
    """The names above the cars' own key and button (asked for by the user on 2026-12-21)."""

    def test_a_key_as_the_settings_keep_it(self):
        self.assertEqual((controller.key_code('vk:78:N'), controller.key_label('vk:78:N')), (78, 'N'))
        self.assertEqual((controller.key_code('vk:118:'), controller.key_label('vk:118:')), (118, 'Key 118'))
        for none in ('', 'vk:0:A', 'vk:300:A', 'steam:L4', 'vk:x:A'):
            self.assertEqual((controller.key_code(none), controller.key_label(none)), (None, ''))

    def test_a_key_pressed_once_each_time_it_goes_down(self):
        key = controller.KeyPress()
        self.assertFalse(key.look(True))  # held as it began: no press
        self.assertFalse(key.look(False))
        self.assertTrue(key.look(True))
        self.assertFalse(key.look(True))  # still held
        self.assertFalse(key.look(None))  # TSU not in front: afresh
        self.assertFalse(key.look(True))
        self.assertFalse(key.look(False))
        self.assertTrue(key.look(True))

    def test_two_buttons_share_the_presses(self):
        pad = FakePad()
        narrow, names = controller.NarrowButton(pad, 'pad:Y'), controller.NarrowButton(pad, 'pad:X')
        pad.new = ['pad:X']
        pressed = pad.pressed()
        self.assertIsNone(narrow.look(lambda: True, pressed))
        self.assertEqual(names.look(lambda: True, pressed), 'pressed')
