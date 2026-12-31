"""Click a driver in the Standings to watch them (the user, 2026-12-30): the director goes there, and the window over the rows."""

import importlib.util
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_director import CARS, FakeBattles, FakeTsu

from turbohud.core import director as d
from turbohud.core.director import AutoDirector
from turbohud.core.hud import Row, driver_at, driver_rows


class Run:
    """The director, frame by frame, with the camera of FakeTsu."""

    def __init__(self, on='Alpha', order=CARS):
        self.tsu = FakeTsu(on=on)
        self.director = AutoDirector(self.tsu.press, lambda: self.tsu.front)
        self.battles = FakeBattles(order)
        self.now = 100.0

    def go(self, seconds, wanted=False, **changed):
        until = self.now + seconds
        while self.now < until:
            state = SimpleNamespace(
                followed=self.tsu.on, spectating=True, replay=False, players=(), **changed
            )
            self.director.update(wanted, state, self.battles, self.now)
            self.now += 1 / 30


class AskedTests(unittest.TestCase):
    def test_the_camera_goes_to_the_driver_the_shorter_way_and_stays(self):
        run = Run()
        run.go(2)
        self.assertEqual(run.tsu.pressed, [])  # the auto director is off
        run.director.watch('Delta', run.now)
        run.go(5)
        self.assertEqual((run.tsu.on, set(run.tsu.pressed)), ('Delta', {'up'}))
        self.assertIsNone(run.director.asked)
        pressed = len(run.tsu.pressed)
        run.go(60)
        self.assertEqual(len(run.tsu.pressed), pressed)
        self.assertFalse(run.director.cover)

    def test_the_auto_director_leaves_the_camera_there_for_a_while(self):
        run = Run()
        run.go(3, wanted=True)
        run.director.watch('Charlie', run.now)
        run.go(4, wanted=True)
        self.assertEqual(run.tsu.on, 'Charlie')
        run.go(d.HANDS_OFF - 6, wanted=True)
        self.assertEqual(run.tsu.on, 'Charlie')
        pressed = len(run.tsu.pressed)
        run.go(15, wanted=True)
        self.assertGreater(len(run.tsu.pressed), pressed)  # and goes on after it

    def test_a_driver_out_of_the_race_is_not_gone_to(self):
        run = Run(order=CARS[:4])
        run.director.watch('Echo', run.now)
        run.go(3)
        self.assertEqual(run.tsu.pressed, [])
        self.assertIsNone(run.director.asked)

    def test_it_gives_up_when_the_camera_does_not_move_or_tsu_is_not_in_front(self):
        run = Run()
        run.tsu.next_key = run.tsu.prev_key = 'other'
        run.director.watch('Charlie', run.now)
        run.go(d.ASKED_MOST + 1)
        self.assertIsNone(run.director.asked)
        self.assertFalse(run.director.cover)
        run = Run()
        run.tsu.front = False
        run.director.watch('Charlie', run.now)
        run.go(d.ASKED_MOST + 1)
        self.assertEqual(run.tsu.pressed, [])
        self.assertIsNone(run.director.asked)

    def test_another_driver_clicked_on_the_way(self):
        run = Run()
        run.director.watch('Charlie', run.now)
        run.go(0.4)
        run.director.watch('Echo', run.now)
        run.go(6)
        self.assertEqual(run.tsu.on, 'Echo')

    def test_never_while_driving(self):
        run = Run()
        run.director.watch('Charlie', run.now)
        state = SimpleNamespace(followed=None, spectating=False, replay=False, players=())
        self.assertIsNone(run.director.update(False, state, run.battles, run.now + 1))
        self.assertIsNone(run.director.asked)


class RowsTests(unittest.TestCase):
    def test_where_each_drivers_row_is(self):
        rows = [Row('Driver', 'small'), Row('1. A', 'small', driver='A'), Row('2. B', 'small', driver='B')]
        lines = [SimpleNamespace(baseline=y, size=10) for y in (10, 30, 50)]
        boxes = driver_rows(rows, lines, 5)
        self.assertEqual([name for name, _top, _bottom in boxes], ['A', 'B'])
        self.assertEqual([driver_at(boxes, y) for y in (12, 30, 50, 70)], [None, 'A', 'B', None])


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # Qt's offscreen platform has no fonts there: every letter a filled block
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_a_click_names_the_driver_pressed_on(self):
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtTest import QTest

        from turbohud.overlay.watch_rows import WatchRows

        window, picked = WatchRows(SimpleNamespace(raise_window=lambda _w: '')), []
        self.addCleanup(window.deleteLater)
        window.picked.connect(picked.append)
        window.show_rows(100, 50, 200, (('A', 20, 40), ('B', 40, 60), ('C', 60, 80)), frozenset({'A', 'B'}))
        self.assertEqual(window.geometry().getRect(), (100, 70, 200, 60))
        self.assertTrue(window.windowFlags() & Qt.WindowDoesNotAcceptFocus)
        self.assertFalse(window.windowFlags() & Qt.WindowTransparentForInput)
        clear = window.grab().toImage()
        for y, over in ((30, 'B'), (50, None), (5, 'A')):  # the row under the pointer is framed, C's is not
            QTest.mouseMove(window, QPoint(20, y))
            self.app.processEvents()
            self.assertEqual(window.over, over)
            self.assertEqual(window.grab().toImage() == clear, over is None)
        QTest.mouseClick(window, Qt.LeftButton, pos=QPoint(20, 30))
        QTest.mouseClick(window, Qt.LeftButton, pos=QPoint(20, 50))  # C: the camera cannot go there
        QTest.mouseClick(window, Qt.RightButton, pos=QPoint(20, 5))
        self.assertEqual(picked, ['B'])
        QTest.mousePress(window, Qt.LeftButton, pos=QPoint(20, 5))
        window.show_rows(
            100, 50, 200, (('B', 20, 40), ('A', 40, 60)), frozenset({'A', 'B'})
        )  # they swap meanwhile
        QTest.mouseRelease(window, Qt.LeftButton, pos=QPoint(20, 5))
        self.assertEqual(picked, ['B', 'A'])
        self.assertGreater(
            window.grab().toImage().pixelColor(5, 5).alpha(), 0
        )  # else the click would go through
        window.put_away()
        self.assertFalse(window.isVisible())

    def test_every_style_of_the_standings_says_where_its_rows_are(self):
        """A driver's text changed changes the picture only between the top and bottom said for their row."""
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.core.styles import STYLE_NAMES
        from turbohud.overlay.window import SectionWindow

        section = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        names = ('Ada', 'Ben', 'Cleo', 'Dora')

        def rows(changed=None):
            return [
                Row('Driver', 'small', 'accent', right='Last', middle='Best', lead='Gap'),
                *(
                    Row(f'{at}. {"WWW" if name == changed else name}', 'small', right='1:20.0', driver=name)
                    for at, name in enumerate(names, 1)
                ),
            ]

        for style in STYLE_NAMES:
            window = SectionWindow(SimpleNamespace(raise_window=lambda _w: ''), Theme(), section)
            self.addCleanup(window.close)
            window.hud_style = style
            window.setGeometry(0, 0, 420, 400)
            window.set_locked(True)

            def picture(shown, window=window):
                window.show_content(shown)
                image = QImage(420, 400, QImage.Format_ARGB32_Premultiplied)
                image.fill(Qt.transparent)
                painter = QPainter(image)
                window.draw(painter)
                painter.end()
                return image

            before = picture(rows())
            boxes = {name: (top, bottom) for name, top, bottom in window.driver_rows}
            self.assertEqual(tuple(boxes), names, style)
            for name, (top, bottom) in boxes.items():
                after = picture(rows(name))
                differs = [
                    y for y in range(400) if any(before.pixel(x, y) != after.pixel(x, y) for x in range(420))
                ]
                self.assertTrue(differs, (style, name))
                self.assertGreaterEqual(differs[0], top - 2, (style, name))
                self.assertLessEqual(differs[-1], bottom + 2, (style, name))


if __name__ == '__main__':
    unittest.main()
