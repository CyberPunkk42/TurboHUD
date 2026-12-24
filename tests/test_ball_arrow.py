"""The arrow to the ball in Soccer: where it points (turbohud.core.ballarrow) and its window (turbohud.overlay.ball_arrow)."""

import importlib.util
import itertools
import math
import os
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core import ballarrow
from turbohud.core.carnames import NamedCar, NamesRead, sound_camera

SIZE = (1600, 900)


def camera(place=(0.0, 10.0, 0.0), tilt=20.0, heading=0.0):
    """(view, projection) of a camera at `place`, `tilt` degrees down, looking along +z turned `heading` degrees to +x."""
    down, turn = math.radians(tilt), math.radians(heading)
    ahead = (math.sin(turn) * math.cos(down), -math.sin(down), math.cos(turn) * math.cos(down))
    right = (math.cos(turn), 0.0, -math.sin(turn))
    up = (math.sin(turn) * math.sin(down), math.cos(down), math.cos(turn) * math.sin(down))
    rows = right, up, tuple(-value for value in ahead)
    view = [0.0] * 16
    for i, row in enumerate(rows):
        for axis in range(3):
            view[4 * axis + i] = row[axis]
        view[12 + i] = -sum(a * b for a, b in zip(row, place))
    view[15] = 1.0
    projection = [0.0] * 16
    projection[5] = 1.0 / math.tan(math.radians(30))
    projection[0] = projection[5] * SIZE[1] / SIZE[0]
    projection[10], projection[11], projection[14] = -1.0, -1.0, -0.6
    return tuple(view), tuple(projection)


def degrees(place, **where):
    out, _middle, angle = ballarrow.way_to(place, *camera(**where), SIZE)
    return out, math.degrees(angle)


class WayTests(unittest.TestCase):
    def test_the_made_up_camera_is_one(self):
        for tilt in (0, 20, 75, 90):
            self.assertTrue(sound_camera(*camera(tilt=tilt, heading=30)))

    def test_in_the_picture_or_out_of_it(self):
        self.assertFalse(degrees((0.0, 0.0, 30.0))[0])
        self.assertTrue(degrees((100.0, 0.0, 30.0))[0])

    def test_left_right_and_behind(self):
        for heading in (0, 90, 200):
            turn = math.radians(heading)

            def at(aside, ahead, turn=turn):
                return (
                    aside * math.cos(turn) + ahead * math.sin(turn),
                    0.0,
                    ahead * math.cos(turn) - aside * math.sin(turn),
                )

            with self.subTest(heading=heading):
                self.assertAlmostEqual(degrees(at(200, 40), heading=heading)[1], 90, delta=15)
                self.assertAlmostEqual(degrees(at(-200, 40), heading=heading)[1], -90, delta=15)
                self.assertAlmostEqual(abs(degrees(at(0, -40), heading=heading)[1]), 180, delta=1)
                self.assertAlmostEqual(degrees(at(40, -40), heading=heading)[1], 135, delta=5)

    def test_from_straight_above(self):
        for tilt in (75, 90):
            self.assertAlmostEqual(degrees((0.0, 0.0, 80.0), tilt=tilt)[1], 0, delta=1)
            self.assertAlmostEqual(degrees((80.0, 0.0, 0.0), tilt=tilt)[1], 90, delta=25)

    def test_no_leap_as_it_goes_behind_the_camera(self):
        ways = [degrees((60.0, 0.0, z / 10))[1] for z in range(400, -400, -1)]
        self.assertLess(max(abs(b - a) for a, b in itertools.pairwise(ways)), 20)

    def test_at_the_edge(self):
        self.assertEqual(ballarrow.at_edge(0.0, SIZE, 50), (800, 50))
        x, y = ballarrow.at_edge(math.radians(90), SIZE, 50)
        self.assertAlmostEqual(x, 1550)
        self.assertAlmostEqual(y, 450)
        for turn in range(0, 360, 7):
            x, y = ballarrow.at_edge(math.radians(turn), SIZE, 50)
            self.assertTrue(49.9 <= x <= 1550.1 and 49.9 <= y <= 850.1)


class BallArrowTests(unittest.TestCase):
    def setUp(self):
        self.arrow, self.now = ballarrow.BallArrow(), 10.0
        cars = (NamedCar('Me', True, (0.0, 0.0, 10.0)), NamedCar('Other', False, (90.0, 0.0, 0.0)))
        self.read = NamesRead(*camera(), cars, 0.0)

    def run_for(self, seconds, *balls):
        shown = None
        for _ in range(round(seconds / 0.02)):
            self.now += 0.02
            shown = self.arrow.update(self.read, balls, SIZE, 50, self.now)
        return shown

    def test_it_comes_once_the_ball_is_out_and_goes_as_it_is_back(self):
        out, seen = (100.0, 0.0, 10.0, 0.0, 0.0), (0.0, 0.0, 30.0, 0.0, 0.0)
        self.assertIsNone(self.run_for(1, seen))
        self.assertIsNone(self.run_for(0.1, out))  # only just out
        shown = self.run_for(1, out)
        self.assertEqual((shown.level, round(shown.far)), (1.0, 100))
        self.assertAlmostEqual(shown.x, 1550)
        self.assertLess(self.run_for(0.06, seen).level, 1.0)
        self.assertIsNone(self.run_for(0.3, seen))
        self.run_for(1, out)
        self.assertIsNone(self.run_for(0.3))  # no ball

    def test_it_glides_the_short_way_round(self):
        left, right = (-3.0, 0.0, -40.0, 0.0, 0.0), (3.0, 0.0, -40.0, 0.0, 0.0)
        self.run_for(1, left)
        for _ in range(20):
            shown = self.run_for(0.02, right)
            self.assertGreater(
                abs(math.degrees(math.remainder(shown.angle, 2 * math.pi))), 170
            )  # behind all the way
        self.assertGreater(math.remainder(shown.angle, 2 * math.pi), 0)

    def test_the_ball_nearest_to_you(self):
        near, far = (0.0, 0.0, -20.0, 0.0, 0.0), (100.0, 0.0, 10.0, 0.0, 0.0)
        self.assertEqual(round(self.run_for(1, far, near).far), 30)

    def test_without_a_car_of_your_own_no_distance(self):
        self.read = NamesRead(*camera(), (), 0.0)
        self.assertIsNone(self.run_for(1, (100.0, 0.0, 10.0, 0.0, 0.0)).far)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_shown_at_the_edge_and_gone_without_a_picture(self):
        from turbohud.overlay.ball_arrow import INSET, BallArrowWindow

        cars = (NamedCar('Me', True, (0.0, 0.0, 10.0)),)
        found = [None]
        raised = []
        window = BallArrowWindow(lambda: found[0], SimpleNamespace(raise_window=raised.append))
        window.step()
        self.assertFalse(window.isVisible())
        ends = time.monotonic() + 5
        while (window.arrow is None or window.arrow.level < 1.0) and time.monotonic() < ends:
            read = NamesRead(*camera(), cars, time.perf_counter())
            found[0] = (read, (0, 0, *SIZE), ((100.0, 0.0, 10.0, 0.0, 0.0),))
            window.step()
            time.sleep(0.01)
        self.assertTrue(window.isVisible())
        self.assertEqual(raised, [window])
        middle = window.geometry().center()
        self.assertEqual(window.width(), 148)
        self.assertAlmostEqual(1600 - middle.x(), INSET * 148, delta=1.5)
        self.assertGreater(window.grab().toImage().pixelColor(74, 74).alpha(), 0)
        found[0] = (NamesRead(*camera(), cars, time.perf_counter() - 1), *found[0][1:])  # an old read
        window.step()
        self.assertFalse(window.isVisible())
        window.set_on(True)
        window.set_on(False)

    def at_the_edge(self, image):
        """Whether anything is drawn in the picture's outermost pixels: then more of it may be cut off."""
        side, line, data = image.width(), image.bytesPerLine(), bytes(image.constBits())
        rows = data[:line], data[(side - 1) * line : side * line]
        return any(map(any, (*rows, data[3::line], data[(side - 1) * 4 + 3 :: line])))

    def test_the_distance_fits_in_a_wide_font_too(self):
        # Found on 2026-12-24: Orbitron, chosen as the global font, was cut off at the sides.
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud import painter as hud_painter
        from turbohud.overlay import ball_arrow

        fonts = Path(__file__).resolve().parents[1] / 'assets' / 'fonts'
        families = hud_painter.load_font_files([fonts / 'Orbitron-VariableFont_wght.ttf'])
        self.assertTrue(families)
        self.addCleanup(hud_painter.set_family, hud_painter.global_family())
        for family in families:
            hud_painter.set_family(family)
            for side in (110, 178, 356):
                for turn in range(0, 360, 6):
                    image = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
                    image.fill(0)
                    painter = QPainter(image)
                    ball_arrow.draw_arrow(painter, side, math.radians(turn), 888)
                    painter.end()
                    self.assertFalse(self.at_the_edge(image), (family, side, turn))

    def test_all_of_it_fits_and_the_distance_slides_round(self):
        from PySide6.QtGui import QImage, QPainter

        from turbohud.overlay import ball_arrow

        places, drawn = [], ball_arrow.outlined_text
        for side in (110, 178, 356):
            for turn in range(0, 361, 3):
                image = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
                image.fill(0)
                painter = QPainter(image)
                with mock.patch.object(
                    ball_arrow,
                    'outlined_text',
                    lambda on, x, y, *rest, side=side: (places.append((side, x, y)), drawn(on, x, y, *rest)),
                ):
                    ball_arrow.draw_arrow(painter, side, math.radians(turn), 188)
                painter.end()
                self.assertFalse(self.at_the_edge(image), (side, turn))
        for (side, x, y), (after, x2, y2) in itertools.pairwise(places):
            if side == after:
                self.assertLess(math.dist((x, y), (x2, y2)), 0.05 * side)

    def test_windows_own_pixels(self):
        from PySide6.QtCore import QRect

        from turbohud.overlay.ball_arrow import in_points

        def screen(x, y, width, height, ratio):
            return SimpleNamespace(
                geometry=lambda: QRect(x, y, width, height), devicePixelRatio=lambda: ratio
            )

        screens = [screen(0, 0, 1280, 720, 2.0), screen(2560, 0, 1920, 1080, 1.0)]
        self.assertEqual(in_points((0, 0, 2560, 1440), screens), (0, 0, 1280, 720))
        self.assertEqual(in_points((2560, 0, 1920, 1080), screens), (2560, 0, 1920, 1080))
        self.assertEqual(in_points((9000, 0, 100, 100), screens), (9000, 0, 100, 100))


if __name__ == '__main__':
    unittest.main()
