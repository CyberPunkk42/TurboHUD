"""The Standings' +/- column: the places won or lost since the grid (turbohud.core.gridplaces)."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import race
from turbohud.core.arrows import moved_text
from turbohud.core.gridplaces import GridPlaces
from turbohud.core.hud import RACE_SECTIONS, hud_lines, lines_width, moved_width
from turbohud.core.race import lap_times_rows, standings_facts, standings_section
from turbohud.core.settings import Settings, standings_columns, standings_options

COLUMNS = ('flag', 'moved', 'gap', 'best', 'current', 'class')


def car(name, *passed, **more):
    return race.PlayerState(
        name=name, flag=0, laps_completed=0, finished=False, checkpoints=(passed,) if passed else (), **more
    )


def state(clock, *players, **more):
    return race.LapState(clock, 0, 0, 0, [], players=players, **more)


def grid(clock=10_000, lights=50_000, **more):
    """Ada, Bo and Cy on the grid, the lights to go out at `lights`."""
    return state(clock, *(car(name, lights) for name in ('Ada', 'Bo', 'Cy')), **more)


class TextTests(unittest.TestCase):
    def test_won_lost_none_and_not_known(self):
        self.assertEqual(
            [moved_text(5, 3), moved_text(3, 4), moved_text(2, 2), moved_text(None, 2)], ['+2', '-1', '0', '']
        )


class GridTests(unittest.TestCase):
    def setUp(self):
        self.places = GridPlaces()

    def test_the_grid_is_kept_through_the_race(self):
        self.places.update(grid())
        self.assertEqual(self.places.places(), {'Ada': 1, 'Bo': 2, 'Cy': 3})
        self.places.update(state(90_000, car('Ada', 50_000), car('Bo', 50_000), car('Cy', 50_000, 80_000)))
        self.assertEqual(self.places.places(), {'Ada': 1, 'Bo': 2, 'Cy': 3})

    def test_the_last_look_before_the_lights_counts(self):
        self.places.update(state(10_000, car('Bo', 50_000)))
        self.places.update(grid(20_000))
        self.assertEqual(self.places.places()['Bo'], 2)

    def test_watched_and_replayed_races_too(self):
        for kind in ('spectating', 'replay'):
            places = GridPlaces()
            places.update(grid(**{kind: True}))
            self.assertEqual(len(places.places()), 3, kind)

    def test_a_race_joined_later_has_none(self):
        self.places.update(grid(90_000))
        self.assertEqual(self.places.places(), {})
        self.places.update(state(55_000, car('Ada', 50_000, 54_000), car('Bo', 50_000)))
        self.assertEqual(self.places.places(), {})

    def test_just_after_the_lights_is_still_the_grid(self):
        self.places.update(grid(55_000))
        self.assertEqual(len(self.places.places()), 3)

    def test_another_race_forgets_it_and_a_replay_moved_back_does_not(self):
        self.places.update(grid(replay=True))
        self.places.update(grid(400_000, replay=True))
        self.places.update(grid(300_000, replay=True))
        self.assertEqual(len(self.places.places()), 3)
        self.places.update(grid(200_000))
        self.assertEqual(self.places.places(), {})

    def test_another_track_forgets_it(self):
        self.places.update(grid(replay=True, track='One'))
        self.places.update(grid(400_000, replay=True, track='One'))
        self.assertEqual(len(self.places.places()), 3)
        self.places.update(grid(500_000, replay=True, track='Two'))
        self.assertEqual(self.places.places(), {})

    def test_none_in_hotlapping_nor_arena_events(self):
        for more in ({'hotlapping': True}, {'arena': 'ctf'}):
            self.places.update(grid(**more))
            self.assertEqual(self.places.places(), {}, more)

    def test_in_their_class(self):
        cars = [
            car('Ada', 50_000, tag='GT3', car='One'),
            car('Bo', 50_000, tag='GT4', car='Two'),
            car('Cy', 50_000, tag='GT3', car='One'),
            car('Di', 50_000, tag='GT4', car='Two'),
        ]
        self.places.update(state(10_000, *cars))
        self.assertEqual(self.places.places(('GT3', 'GT4')), {'Ada': 1, 'Cy': 2, 'Bo': 1, 'Di': 2})
        self.assertEqual(self.places.places(), {'Ada': 1, 'Bo': 2, 'Cy': 3, 'Di': 4})


class ColumnTests(unittest.TestCase):
    def setUp(self):
        self.places = GridPlaces()
        self.places.update(grid())
        self.order = [car('Cy', 1, 2, 3), car('Bo', 1, 2), car('Ada', 1), car('Late', 1)]

    def rows(self, columns=COLUMNS, places=None, **more):
        return lap_times_rows(
            self.order, self.order, columns=columns, grid_places=places or self.places, **more
        )

    def test_each_driver_and_the_heading(self):
        self.assertEqual([row.moved for row in self.rows()], ['+/-', '+2', '0', '-2', ''])
        self.assertEqual({row.moved for row in self.rows(('gap', 'best'))}, {''})
        self.assertEqual({row.moved for row in self.rows(places=GridPlaces())}, {''})
        self.assertEqual(self.rows(retired=frozenset({'Bo'}))[2].moved, '')

    def test_room_only_where_the_grid_is_known(self):
        room = race.StandingsRoom()
        room.seen(standings_facts(self.order, self.order, grid_places=GridPlaces()))
        self.assertNotIn('moved', room.used(COLUMNS))
        room.seen(standings_facts(self.order, self.order, grid_places=self.places))
        self.assertIn('moved', room.used(COLUMNS))
        self.assertNotIn('moved', room.used(('gap',)))
        section = next(section for section in RACE_SECTIONS if section.name == 'laptimes')

        def width(used):
            rows = standings_section(section, COLUMNS, used=used).samples[0]
            return lines_width(hud_lines(rows), lambda text, size: len(text) * size / 2)

        lines = hud_lines(self.rows())
        room = moved_width(lines, lambda text, size: len(text) * size / 2)
        self.assertGreater(room, 0)
        self.assertGreater(width(frozenset({'moved'})), width(frozenset()) + room)

    def test_off_at_first_and_not_in_arena_events(self):
        self.assertNotIn('moved', standings_columns(standings_options(Settings(), 'laptimes')))
        on = replace(Settings(), arena_standings=replace(Settings().arena_standings, lap_columns=COLUMNS))
        self.assertNotIn('moved', standings_columns(standings_options(on, 'arenatimes')))


if __name__ == '__main__':
    unittest.main()
