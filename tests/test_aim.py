"""The Crosshair's moving mark: where the car's nose points in TSU's picture (turbohud.core.aim) and its window
(turbohud.overlay.aim_mark)."""

import importlib.util
import math
import os
import sys
import time
import unittest
from dataclasses import replace
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tests.test_ball_arrow import SIZE, camera
from turbohud.core.aim import FADE, Aim, line_between, point_ahead, within
from turbohud.core.carnames import NamedCar, NamesRead, nose_of
from turbohud.core.crosshair import Crosshair


def turned(yaw=0.0, pitch=0.0):
    """The rotation of a car turned `yaw` degrees to the right with its nose `pitch` degrees up."""
    a, b = math.radians(yaw) / 2, math.radians(-pitch) / 2
    return (
        math.cos(a) * math.sin(b),
        math.sin(a) * math.cos(b),
        -math.sin(a) * math.sin(b),
        math.cos(a) * math.cos(b),
    )


def car(yaw=0.0, pitch=0.0, name='Me', own=True, place=(0.0, 0.0, 10.0)):
    return NamedCar(name, own, place, nose=nose_of(turned(yaw, pitch)))


class NoseTests(unittest.TestCase):
    def test_the_way_a_car_points_with_up_and_down(self):
        for yaw, pitch, way in (
            (0, 0, (0, 0, 1)),
            (90, 0, (1, 0, 0)),
            (-90, 0, (-1, 0, 0)),
            (0, 30, (0, 0.5, math.sqrt(0.75))),
            (90, -30, (math.sqrt(0.75), -0.5, 0)),
        ):
            for found, expected in zip(nose_of(turned(yaw, pitch)), way, strict=True):
                self.assertAlmostEqual(found, expected, places=6)
        self.assertIsNone(nose_of((0.0, 0.0, 0.0, 0.0)))
        self.assertIsNone(nose_of((math.nan, 0.0, 0.0, 1.0)))

    def test_a_point_ahead_of_it(self):
        self.assertEqual(point_ahead(car(), 60), (0.0, 0.0, 70.0))
        self.assertIsNone(point_ahead(NamedCar('Me', True, (0, 0, 0)), 60))


class AimTests(unittest.TestCase):
    def settled(self, *cars, far=60, view=None, aim=None):
        aim = aim or Aim()
        mark = None
        for step in range(60):
            now = step / 60
            mark = aim.update(NamesRead(*(view or camera()), cars, now), SIZE, far, 48, now)
        return mark

    def test_it_goes_with_the_nose(self):
        ahead = self.settled(car())
        self.assertAlmostEqual(ahead.x, SIZE[0] / 2, places=3)
        self.assertEqual((ahead.level, ahead.held), (1.0, False))
        self.assertLess(self.settled(car(yaw=-10)).x, ahead.x - 50)
        self.assertGreater(self.settled(car(yaw=10)).x, ahead.x + 50)
        self.assertLess(self.settled(car(pitch=5)).y, ahead.y - 20)
        self.assertGreater(self.settled(car(pitch=-5)).y, ahead.y + 20)

    def test_the_distance_counts_with_the_camera_above_the_car(self):
        self.assertLess(self.settled(car(), far=300).y, self.settled(car(), far=10).y - 20)

    def test_out_of_the_picture_it_waits_at_the_edge(self):
        mark = self.settled(car(yaw=70))
        self.assertTrue(mark.held)
        self.assertAlmostEqual(mark.x, SIZE[0] - 48, places=3)
        self.assertEqual(within(100, 100, SIZE, 48), (100, 100, False))
        x, y, out = within(-5000, 450, SIZE, 48)
        self.assertEqual((round(x), round(y), out), (48, 450, True))

    def test_none_facing_the_camera_nor_without_a_car_of_your_own(self):
        self.assertIsNone(self.settled(car(yaw=180)))
        self.assertIsNone(self.settled(car(own=False)))
        self.assertIsNone(self.settled(NamedCar('Me', True, (0, 0, 10))))

    def test_it_glides_but_not_across_to_another_car(self):
        aim = Aim()
        ahead = self.settled(car(), aim=aim)
        right = self.settled(car(yaw=10))
        now = 1.0
        found = aim.update(NamesRead(*camera(), (car(yaw=10),), now), SIZE, 60, 48, now)
        self.assertTrue(ahead.x < found.x < right.x)
        other = aim.update(NamesRead(*camera(), (car(yaw=10, name='Other'),), now), SIZE, 60, 48, now + 0.01)
        self.assertAlmostEqual(other.x, right.x, places=3)

    def test_it_fades_out(self):
        aim = Aim()
        self.settled(car(), aim=aim)
        found = aim.update(NamesRead(*camera(), (), 1.0), SIZE, 60, 48, 59 / 60 + FADE / 2)
        self.assertAlmostEqual(found.level, 0.5, places=3)
        self.assertIsNone(aim.update(NamesRead(*camera(), (), 1.0), SIZE, 60, 48, 2.0))

    def test_the_line_keeps_clear_of_both_marks(self):
        self.assertEqual(line_between((0, 0), (100, 0), 10), ((10, 0), (90, 0)))
        self.assertIsNone(line_between((0, 0), (20, 0), 10))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def shown(self, look, yaw=10, side=96):
        from turbohud.overlay.aim_mark import AimWindow

        found, raised = [None], []
        window = AimWindow(lambda: found[0], SimpleNamespace(raise_window=raised.append))
        self.addCleanup(window.deleteLater)
        window.step()
        self.assertFalse(window.isVisible())
        ends = time.monotonic() + 5
        box = (800 - side // 2, 450 - side // 2, side, side)
        while (window.mark is None or window.mark.level < 1.0) and time.monotonic() < ends:
            read = NamesRead(*camera(), (car(yaw=yaw),), time.perf_counter())
            found[0] = (read, (0, 0, *SIZE), look, box)
            window.step()
            time.sleep(0.01)
        self.assertEqual(raised, [window])
        return window, found

    def test_the_mark_in_its_own_shape_and_colour(self):
        look = Crosshair(moving=True, moving_shape='dot', moving_colour='#ff1f2d')
        window, found = self.shown(look)
        middle = window.geometry().center()
        self.assertAlmostEqual(middle.x(), window.mark.x, delta=1.5)
        self.assertAlmostEqual(middle.y(), window.mark.y, delta=1.5)
        self.assertEqual(window.width(), 102)
        self.assertEqual(window.grab().toImage().pixelColor(51, 51).name(), '#ff1f2d')
        found[0] = (NamesRead(*camera(), (car(),), time.perf_counter() - 1), *found[0][1:])  # an old read
        window.step()
        self.assertFalse(window.isVisible())
        window.set_on(True)
        window.set_on(False)

    def test_the_line_reaches_from_one_to_the_other(self):
        look = Crosshair(moving=True, moving_shape='dot', moving_colour='#ff1f2d', joined=True)
        window, _found = self.shown(look, yaw=20)
        box = window.geometry()
        self.assertTrue(box.contains(800, 450) and box.contains(round(window.mark.x), round(window.mark.y)))
        half = [(window.line[0][i] + window.line[1][i]) / 2 for i in (0, 1)]
        self.assertGreater(window.grab().toImage().pixelColor(*map(int, half)).red(), 200)
        window, _found = self.shown(replace(look, far=300), yaw=0, side=400)
        self.assertIsNone(window.line)  # the two over each other


if __name__ == '__main__':
    unittest.main()
