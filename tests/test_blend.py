"""The Standings going over from one view to the other (SectionWindow.blend), on the canvas and on its own window."""

import importlib.util
import os
import sys
import unittest
from unittest import mock


class Native:
    def raise_window(self, _window):
        return 'test'


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class BlendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from turbohud.overlay import window as module

        self.module = module
        self.now = 100.0
        clock = mock.patch.object(module.time, 'monotonic', lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)

    def window(self, width=300, canvas=True):
        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme

        section = next(s for s in RACE_SECTIONS if s.name == 'times')
        window = self.module.SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.setGeometry(10, 10, width, 60)
        window.backdrop = True
        window.show_content([Row('Last 1:02.345', 'medium')])
        window.locked = True
        if canvas:
            window.canvas = self.module.HudCanvas(Native(), (0, 0, 500, 100), [window])
            self.addCleanup(window.canvas.close)
        return window

    @staticmethod
    def reach(picture):
        """How far to the right something is drawn, in the picture's own points."""
        image = picture.toImage()
        row = image.height() // 2
        drawn = [x for x in range(image.width()) if image.pixelColor(x, row).alpha()]
        return (drawn[-1] + 1) / image.devicePixelRatio() if drawn else 0

    def test_a_drawing_goes_over_into_the_next_drivers(self):
        """The user, 2026-12-24: the rockets and the others changed at once with the watched driver, which looked like a flicker."""
        from dataclasses import replace

        from turbohud.core.hud import EVERY_RACE_SECTION
        from turbohud.core.pitch import PITCH_SAMPLE
        from turbohud.core.settings import Theme

        section = next(s for s in EVERY_RACE_SECTION if s.name == 'pitchclose')
        window = self.module.SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.setGeometry(0, 0, 200, 200)
        window.show_content(PITCH_SAMPLE)

        def difference(one, other):
            return sum(
                abs(a - b) for a, b in zip(bytes(one.constBits()), bytes(other.constBits()), strict=True)
            )

        first = window._picture(False)
        window.blend()
        me = PITCH_SAMPLE.cars[-1]
        window.show_content(
            replace(PITCH_SAMPLE, cars=(*PITCH_SAMPLE.cars[:-1], replace(me, place=(20, 40))))
        )
        last = window._picture(False, blended=False)
        whole = difference(first, last)
        self.assertGreater(whole, 0)
        self.assertLess(difference(first, window._picture(False)), whole * 0.05)  # as it was
        self.now += self.module.BLEND_SECONDS / 2
        between = window._picture(False)
        self.assertGreater(difference(first, between), whole * 0.2)
        self.assertGreater(difference(between, last), whole * 0.2)
        self.now += self.module.BLEND_SECONDS / 2
        window._blend_on()
        self.assertEqual(difference(window._picture(False), last), 0)

    def test_the_right_edge_glides_to_the_narrower_box(self):
        window = self.window()
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 310, delta=2)
        window.blend()
        window.setGeometry(10, 10, 200, 60)
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 310, delta=2)  # as it was
        self.assertEqual(window.drawn_width(), 300)
        self.now += self.module.BLEND_SECONDS / 2
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 260, delta=2)
        self.now += self.module.BLEND_SECONDS / 2
        window._blend_on()
        self.assertFalse(window._blend_timer.isActive())
        self.assertEqual(window.drawn_width(), 200)
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 210, delta=2)

    def test_and_back_to_the_wider_one(self):
        window = self.window(200)
        window.blend()
        window.setGeometry(10, 10, 300, 60)
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 210, delta=2)
        self.now += self.module.BLEND_SECONDS / 2
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 260, delta=2)

    def test_what_stays_the_same_does_not_flicker(self):
        def shown(image, x, y):  # as it lies on the game: each colour by how much of it there is
            red, green, blue, alpha = image.pixelColor(x, y).getRgb()
            return red * alpha / 255, green * alpha / 255, blue * alpha / 255, alpha

        window = self.window()
        window.blend()
        before = window.canvas.grab().toImage()
        for part in (0.2, 0.5, 0.8):
            self.now = 100.0 + self.module.BLEND_SECONDS * part
            image = window.canvas.grab().toImage()
            for x in range(12, 300, 7):
                for y in (20, 40):
                    for old, new in zip(shown(before, x, y), shown(image, x, y), strict=True):
                        self.assertAlmostEqual(old, new, delta=3)

    def test_the_names_slide_where_a_flag_column_goes(self):
        from turbohud.core.hud import FLAG_WIDTH, Row

        window = self.window()
        window.show_content([Row('Driver', 'medium', flag='FI')])
        room = window._flag_room()
        self.assertGreater(room, FLAG_WIDTH * 5)
        window.blend()
        window.show_content([Row('Driver', 'medium')])
        self.assertEqual(window._flag_room(), 0)
        self.assertEqual(window._blend_room(self.now), room)  # where they were
        half = self.now + self.module.BLEND_SECONDS / 2
        self.assertAlmostEqual(window._blend_room(half), room / 2)
        self.assertEqual(window._blend_room(self.now + self.module.BLEND_SECONDS), 0)

    def test_pressed_again_half_way_it_goes_on_from_there(self):
        window = self.window()
        window.blend()
        window.setGeometry(10, 10, 200, 60)
        self.now += self.module.BLEND_SECONDS / 2
        window.blend()
        window.setGeometry(10, 10, 300, 60)
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 260, delta=2)
        self.now += self.module.BLEND_SECONDS
        self.assertAlmostEqual(self.reach(window.canvas.grab()), 310, delta=2)

    def test_on_its_own_window_inside_its_box(self):
        window = self.window(canvas=False)
        window.blend()
        window.setGeometry(10, 10, 200, 60)
        self.assertAlmostEqual(self.reach(window.grab()), 200, delta=2)

    def test_not_in_move_mode_nor_unseen(self):
        window = self.window()
        for name, value in (('locked', False), ('wanted', False), ('veiled', True), ('rows', [])):
            with self.subTest(name), mock.patch.object(window, name, value):
                window.blend()
                self.assertIsNone(window._blend)
        window.blend()
        window.set_locked(False)  # move mode in the middle of it
        self.assertIsNone(window._blend)


if __name__ == '__main__':
    unittest.main()
