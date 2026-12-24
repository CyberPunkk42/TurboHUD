"""The King of the hill section: its times (turbohud.core.hill) and its drawing."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core import hill
from turbohud.core.hill import HILL_SAMPLE, HillDriver, HillView


class HillTests(unittest.TestCase):
    def test_the_time_left(self):
        """As in the replay of 2026-12-23: begun at 6 s, 2 minutes, over at 2:06."""
        self.assertEqual(hill.time_left(0, 60_000, 2.0), 1_200_000)  # before the start: all of it
        self.assertEqual(hill.time_left(1_250_000, 60_000, 2.0), 10_000)
        self.assertEqual(hill.time_left(1_300_000, 60_000, 2.0), 0)
        self.assertIsNone(hill.time_left(0, 60_000, 0))

    def test_when_the_hill_moves(self):
        self.assertEqual(hill.hill_moves(460_000, 360_000, 30, 3, 800_000), 200_000)
        self.assertIsNone(hill.hill_moves(460_000, 360_000, 30, 1, 800_000))  # one hill: it stays
        self.assertIsNone(hill.hill_moves(1_000_000, 960_000, 30, 3, 260_000))  # the event ends then
        self.assertIsNone(hill.hill_moves(100_000, 360_000, 30, 3, None))  # moved later than now: rewound

    def test_the_texts(self):
        self.assertEqual([hill.seconds_text(t) for t in (0, 225_400, 625_000)], ['0.0', '22.5', '1:02.5'])
        self.assertEqual(
            [hill.countdown_text(t) for t in (0, 1, 10_000, 1_200_000)], ['0:00', '0:01', '0:01', '2:00']
        )

    def test_the_player_is_always_shown(self):
        drivers = tuple(HillDriver(n, f'Driver {n}', 0, mine=n == 9) for n in range(1, 12))
        self.assertEqual([r.place for r in HillView(drivers).board(5).rows], [1, 2, 3, 4, 9])
        self.assertEqual([r.place for r in HILL_SAMPLE.board(5).rows], [1, 2, 3, 4, 5])

    def test_the_teams_times_together(self):
        self.assertEqual(HILL_SAMPLE.teams, ())
        times = ((1, 30), (7, 50), (1, 5), (0, 99))
        view = HillView(tuple(HillDriver(1, 'x', time, team=team) for team, time in times))
        self.assertEqual(view.teams, ((7, 50), (1, 35)))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def colours(self, view):
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud.graphs import draw_board

        image = QImage(300, 184, QImage.Format_ARGB32_Premultiplied)
        image.fill(QColor(0, 0, 0, 0))
        painter = QPainter(image)
        draw_board(painter, 300, 184, view)
        painter.end()
        return {image.pixelColor(x, y).name() for x in range(300) for y in range(184)}

    def test_who_is_on_the_hill_in_yellow(self):
        from turbohud.hud.graphs import HILL_GOLD

        self.assertIn(HILL_GOLD, self.colours(HILL_SAMPLE))
        free = HillView(tuple(replace(d, on_hill=False) for d in HILL_SAMPLE.drivers))
        self.assertNotIn(HILL_GOLD, self.colours(free))

    def test_a_taller_box_shows_more_drivers_and_a_larger_one_larger_text(self):
        # Reported by the user on 2026-12-23: made taller, the section did not change.
        from turbohud.hud.graphs import board_rows

        self.assertEqual(board_rows(300, 184), (1.0, 5, 22.0))  # the usual size, as made
        self.assertEqual(board_rows(450, 184)[:2], (1.0, 5))  # wider: room for the names
        self.assertEqual(board_rows(600, 368)[:2], (2.0, 5))
        scale, rows, tall = board_rows(300, 280)
        self.assertEqual((scale, rows), (1.0, 9))
        self.assertAlmostEqual(74 + rows * tall, 280)  # the box is filled
        self.assertGreater(board_rows(300, 200)[2], 22)  # a little taller: the rows a little too

    def test_the_teams_in_their_colours(self):
        teams = HillView(tuple(replace(d, team=(1, 7)[d.place % 2]) for d in HILL_SAMPLE.drivers))
        self.assertTrue({'#007fff', '#57daa1'} <= self.colours(teams))


if __name__ == '__main__':
    unittest.main()
