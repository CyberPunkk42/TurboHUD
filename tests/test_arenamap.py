"""The Arena map (turbohud.core.arenamap, turbohud.hud.arenamap)."""

import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import arenamap, race
from turbohud.core.arenamap import CELL, ArenaMap, edges_of, runs_of


def car(name, x, z, **more):
    return race.PlayerState(
        name=name, flag=0, laps_completed=0, finished=False, checkpoints=(), position=(x, z), **more
    )


def state(clock, *players, **more):
    more = {'arena': 'ctf', 'on_a_track': False, 'track': 'Islands', **more}
    return race.LapState(clock, 0, 0, 0, [], players=players, **more)


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.map = ArenaMap(self.folder)

    def drive(self, *places, **more):
        for clock, (x, z) in enumerate(places, start=1):
            self.map.update(state(clock * 1000, car('Ada', x, z, **more)))

    def known(self, x, z):
        return (int(x // CELL), int(z // CELL)) in self.map._cells


class FloorTests(Case):
    def test_learnt_where_a_car_drives(self):
        self.drive((0.0, 0.0), (10.0, 0.0))
        for x in (0, 5, 10):
            self.assertTrue(self.known(x, 0), x)
        self.assertFalse(self.known(5, 12))

    def test_nothing_between_two_places_it_was_put_at(self):
        self.drive((0.0, 0.0), (60.0, 0.0))
        self.assertTrue(self.known(60, 0))
        self.assertFalse(self.known(30, 0))

    def test_nothing_in_the_air_nor_worked_out(self):
        self.drive((0.0, 0.0), wheel_grips=(0, 0, 0, 0))
        self.drive((0.0, 0.0), estimated=True)
        self.assertFalse(self.map.has_arena)
        self.map.update(state(9000, car('Ada', 0.0, 0.0, wheel_grips=(1, 1, 0, 0))))
        self.assertTrue(self.map.has_arena)

    def test_none_on_a_track_nor_in_soccer(self):
        for more in ({'on_a_track': True, 'arena': ''}, {'arena': 'soccer'}):
            self.map.update(state(1000, car('Ada', 0, 0), **more))
            self.assertFalse(self.map.has_arena)

    def test_runs_and_edges(self):
        runs = runs_of({(0, 0), (1, 0), (3, 0), (0, 1)})
        self.assertEqual(runs, ((0, 0, 2), (0, 3, 4), (1, 0, 1)))
        left, foot, right, head = edges_of(runs)
        self.assertGreaterEqual(right - left, arenamap.LEAST * CELL)
        self.assertTrue(left <= 0 and right >= 8 and foot <= 0 and head >= 4)

    def test_drawn_anew_only_once_it_has_grown(self):
        self.drive((0.0, 0.0))
        first = self.map._floor
        self.map.update(state(50_000, car('Ada', 0.0, 0.0)))
        self.assertIs(self.map._floor, first)
        self.map.update(state(60_000, car('Ada', 10.0, 0.0)))
        self.assertIsNot(self.map._floor, first)


class KeptTests(Case):
    def test_kept_for_the_next_event_there(self):
        self.drive((0.0, 0.0), (10.0, 0.0))
        self.map.update(state(5000, on_a_track=True, arena='', track='A track'))  # the event is over
        again = ArenaMap(self.folder)
        again.update(state(1000, track='Islands'))
        self.assertEqual(again.has_arena, True)
        again.update(state(1000, track='Another'))
        self.assertFalse(again.has_arena)

    def test_a_broken_file_is_none(self):
        self.drive((0.0, 0.0))
        self.map._save()
        (path,) = (self.folder / arenamap.FOLDER).iterdir()
        for text in ('x', '[]', '{"runs": [[0, 1]]}', '{"runs": [[0, 0, 99999999]]}'):
            path.write_text(text)
            again = ArenaMap(self.folder)
            again.update(state(1000))
            self.assertFalse(again.has_arena, text)

    def test_relearnt(self):
        self.drive((0.0, 0.0))
        self.map._save()
        self.assertTrue(self.map.relearn())
        self.assertFalse(self.map.has_arena)
        self.assertEqual(list((self.folder / arenamap.FOLDER).iterdir()), [])
        self.assertFalse(self.map.relearn())


class SectionTests(Case):
    def test_the_cars_and_who_carries_a_flag(self):
        players = (
            car('Ada', 0, 0, team=1, local=True),
            car('Bo', 10, 0, team=2, carrying_flag=True),
        )
        now = state(1000, *players)
        self.map.update(now)
        view = race.arena_shown(now, 0.0, self.map)['arenamap']
        self.assertEqual([car.mine for car in view.cars], [False, True])
        self.assertEqual([car.flag for car in view.cars], [race.carried_flags(players)['Bo'], ''])
        other = replace(now, arena='sumo')
        self.assertEqual({car.flag for car in race.arena_shown(other, 0.0, self.map)['arenamap'].cars}, {''})
        self.assertEqual(race.arena_shown(replace(now, on_a_track=True), 0.0, self.map), {})
        self.assertEqual(race.arena_shown(now, 0.0, None), {})

    def test_drawn(self):
        from PySide6.QtGui import QColor, QImage, QPainter
        from PySide6.QtWidgets import QApplication

        from turbohud.hud.arenamap import FLOOR, draw_arena

        self.app = QApplication.instance() or QApplication([])
        image = QImage(230, 230, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        draw_arena(painter, 230, 230, arenamap.ARENA_SAMPLE)
        painter.end()
        found = {image.pixelColor(x, y).name() for x in range(0, 230, 2) for y in range(0, 230, 2)}
        self.assertIn(QColor(FLOOR).name(), found)
        self.assertIn('#ff3716', found)  # the flag of the red team, and its cars


if __name__ == '__main__':
    unittest.main()
