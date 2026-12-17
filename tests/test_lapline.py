"""The lap line (backlog 21): where each car is on it (race.lap_line, turbohud.core.lapline) and its section."""

import dataclasses
import unittest

from tests.test_relative import LAP, car
from turbohud import app
from turbohud.core import hud, race
from turbohud.core.lapline import LAP_LINE_SAMPLE, gate_shares, lap_share
from turbohud.core.settings import SectionPlace

# A lap 100 round: its checkpoints at 0, 10, 50 and 60 along a 50 x 0 road there and back.
GATES = tuple(((x, -1.0), (x, 1.0)) for x in (0.0, 10.0, 50.0, 40.0))


def state(players, **changes):
    made = race.LapState(90_000, 0, 2, 5, [0], players=tuple(players))
    return dataclasses.replace(made, **changes)


class LapShareTests(unittest.TestCase):
    def test_a_car_is_placed_by_distance_not_by_checkpoints(self):
        self.assertEqual([round(share, 3) for share in gate_shares(GATES)], [0, 0.1, 0.5, 0.6, 1.0])
        self.assertAlmostEqual(lap_share(1, LAP, GATES), 0.1)
        self.assertAlmostEqual(lap_share(LAP + 1.5, LAP, GATES), 0.3)  # in its second lap
        self.assertAlmostEqual(lap_share(3.999, LAP, GATES), 1.0, delta=0.001)

    def test_without_the_lines_by_checkpoints(self):
        self.assertEqual(lap_share(5, LAP), 0.25)
        self.assertEqual(lap_share(5, LAP, GATES[:2]), 0.25)  # not this lap's


class LapLineTests(unittest.TestCase):
    def setUp(self):
        self.me = car('Me', 40_000, 10, local=True)
        self.first = car('First', 40_000, 11)
        self.lapped = car('Slow', 60_000, 5)
        self.order = [self.first, self.me, self.lapped]

    def line(self, order=None, retired=frozenset(), **changes):
        order = self.order if order is None else order
        return race.lap_line(state(order, **changes), order, 90_000, retired)

    def test_each_car_with_its_place_and_what_it_is_to_me(self):
        cars = {one.place: one for one in self.line().cars}
        self.assertEqual(
            {place: one.role for place, one in cars.items()}, {1: 'leader', 2: 'me', 3: 'lapped'}
        )
        self.assertEqual(self.line().cars[-1].role, 'me')  # on top
        self.assertTrue(all(0 <= one.share <= 1 for one in cars.values()))
        self.assertAlmostEqual(cars[2].share, 0.25, delta=0.25)  # past its lap's second checkpoint

    def test_the_lead_is_mine(self):
        order = [self.me, self.lapped]
        self.assertEqual([one.role for one in self.line(order).cars], ['lapped', 'me'])

    def test_a_spectator_has_every_car_and_the_leader(self):
        order = [dataclasses.replace(one, local=False) for one in self.order]
        self.assertEqual(sorted(one.role for one in self.line(order).cars), ['leader', 'other', 'other'])

    def test_cars_that_finished_or_are_out_leave_it_but_never_mine(self):
        done = [dataclasses.replace(one, finished=True) for one in (self.first, self.me)]
        self.assertEqual([one.place for one in self.line([*done, self.lapped]).cars], [3, 2])
        self.assertEqual([one.place for one in self.line(retired=frozenset({'Slow', 'Me'})).cars], [1, 2])

    def test_on_the_grid_the_cars_stand_at_the_start(self):
        grid = dataclasses.replace(self.me, checkpoints=(), laps_completed=0)
        self.assertEqual([one.share for one in self.line([grid], gates=GATES).cars], [0])

    def test_none_in_an_arena_nor_without_a_lap(self):
        self.assertIsNone(self.line(on_a_track=False))
        grid = dataclasses.replace(self.me, checkpoints=(), laps_completed=0)
        self.assertIsNone(self.line([grid]))

    def test_nobody_is_lapped_while_hotlapping(self):
        self.assertNotIn('lapped', [one.role for one in self.line(hotlapping=True).cars])


class LapLineSectionTests(unittest.TestCase):
    section = next(one for one in hud.RACE_SECTIONS if one.name == 'lapline')

    def test_it_starts_off_with_a_place_of_its_own_on_the_screen(self):
        self.assertIn('lapline', hud.OFF_AT_FIRST)
        self.assertNotIn('lapline', app.in_fuels_place({'fuel': SectionPlace(1, 2, 3, 4)}))
        self.assertTrue(hud.has_tint(self.section) and hud.default_tint(self.section))
        x, y, width, height = hud.drawing_place(self.section, self.section.bar, (100, 50, 1280, 720))
        self.assertAlmostEqual(x + width / 2, 100 + 640, delta=1)
        self.assertLessEqual(y + height, 50 + 720)

    def test_the_sample_has_the_player_on_top(self):
        self.assertEqual(LAP_LINE_SAMPLE.cars[-1].role, 'me')


if __name__ == '__main__':
    unittest.main()
