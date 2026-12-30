"""Which class comes first in the Standings: the race's own speed, once shown (core.classorder)."""

import dataclasses
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import race
from turbohud.core.battle import Battles
from turbohud.core.class_registry import CLASS_TAGS
from turbohud.core.classorder import LAPS_ENOUGH, NEW_RACE, ClassOrder, by_speed, class_ranks
from turbohud.core.director import AutoDirector


def laps(**classes):
    """One driver a class, `name=(laps, seconds a lap)`."""
    return [(name, [round(seconds * 10_000)] * count) for name, (count, seconds) in classes.items()]


class BySpeedTests(unittest.TestCase):
    def test_a_clearly_faster_class_goes_over(self):
        self.assertEqual(
            by_speed(['GT3', 'SBF', 'G86'], {'GT3': 80, 'SBF': 95, 'G86': 90}), ('GT3', 'G86', 'SBF')
        )

    def test_close_ones_stay_as_listed(self):
        self.assertEqual(by_speed(['SBF', 'G86'], {'SBF': 100, 'G86': 99.5}), ('SBF', 'G86'))

    def test_one_without_a_time_last(self):
        self.assertEqual(by_speed(['GT3', 'SBF', 'G86'], {'SBF': 95, 'G86': 90}), ('G86', 'SBF', 'GT3'))

    def test_none_under_one_it_clearly_beats(self):
        times = {'a': 100, 'b': 99.5, 'c': 98.7, 'd': 97.6, 'e': 99, 'f': 101.5}
        found = by_speed(list(times), times)
        for index, name in enumerate(found):
            for above in found[:index]:
                self.assertGreaterEqual(times[name], times[above] * 0.99, (above, name))


class ClassOrderTests(unittest.TestCase):
    def test_settled_once_every_class_has_its_laps(self):
        order = ClassOrder()
        self.assertEqual(order.update(laps(SBF=(3, 95), G86=(2, 90)), 'A', 1), ())
        self.assertEqual(order.update(laps(SBF=(3, 95), G86=(3, 90)), 'A', 2), ('G86', 'SBF'))
        self.assertEqual(order.update(laps(SBF=(9, 80), G86=(9, 90)), 'A', 3), ('G86', 'SBF'))  # and stays

    def test_not_held_up_by_a_class_that_sets_no_time(self):
        order = ClassOrder()
        self.assertEqual(order.update(laps(GT3=(0, 0), SBF=(5, 95), G86=(5, 90)), 'A', 1), ())
        now = laps(GT3=(0, 0), SBF=(5, 95), G86=(LAPS_ENOUGH, 90))
        self.assertEqual(order.update(now, 'A', 2), ('G86', 'SBF', 'GT3'))

    def test_afresh_in_the_next_race_but_not_for_a_moment_without_laps(self):
        order, driven, none = ClassOrder(), laps(SBF=(3, 95), G86=(3, 90)), laps(SBF=(0, 0), G86=(0, 0))
        settled = order.update(driven, 'A', 0)
        self.assertEqual(order.update(none, 'A', 1), settled)
        self.assertEqual(order.update(driven, 'A', 2), settled)
        order.update(none, 'A', 10)
        self.assertEqual(order.update(none, 'A', 10 + NEW_RACE), ())  # the grid of the next race
        order.update(driven, 'A', 20)
        self.assertEqual(order.update(none, 'B', 21), ())  # another track

    def test_no_order_in_a_race_of_one_class(self):
        self.assertEqual(ClassOrder().update(laps(GT3=(9, 80)), 'A', 1), ())

    def test_the_rest_after_the_settled_ones_as_listed(self):
        ranks = class_ranks(('G86', 'SBF'))
        self.assertEqual(sorted(['GT4', 'SBF', 'GT3', 'G86'], key=ranks.get), ['G86', 'SBF', 'GT3', 'GT4'])
        self.assertEqual(list(class_ranks()), list(CLASS_TAGS))


class InTheStandingsTests(unittest.TestCase):
    def driver(self, name, tag, seconds, count=3, team=0):
        from tests.test_players import lap, player

        step = seconds * 10_000
        driven = [lap(i * step, step=step // 4) for i in range(count)] + [lap(count * step, count=1)]
        return dataclasses.replace(player(name, driven, laps=count), tag=tag, team=team, car=tag)

    def order(self, players, class_order):
        state = SimpleNamespace(players=tuple(players), track='A')
        top_down = race.classes_by_speed(state, CLASS_TAGS, class_order, 1.0)
        rows = race.lap_times_rows(players, players, class_tags=CLASS_TAGS, top_down=top_down)
        return top_down, [row.rule for row in rows if row.rule]

    def test_the_faster_class_on_top_and_other_last(self):
        cars = [self.driver('A', 'SBF', 95), self.driver('B', 'XYZ', 60), self.driver('C', 'G86', 90)]
        self.assertEqual(self.order(cars, None)[1], ['SBF', 'G86', race.OTHER_CLASS])  # as before
        self.assertEqual(self.order(cars, ClassOrder()), (('G86', 'SBF'), ['G86', 'SBF', race.OTHER_CLASS]))

    def test_through_a_whole_read_driving_watching_and_spectating(self):
        cars = [self.driver('A', 'SBF', 95), self.driver('C', 'G86', 90)]
        for kind in ({}, {'replay': True}, {'spectating': True}):
            with self.subTest(kind=kind):
                own = [dataclasses.replace(cars[0], local='spectating' not in kind), cars[1]]
                state = race.LapState(
                    clock=3_000_000,
                    time_limit=0,
                    laps_completed=3,
                    laps_to_finish=9,
                    lap_starts=[0, 950_000, 1_900_000, 2_850_000],
                    players=tuple(own),
                    **kind,
                )
                snapshot = race.Snapshot(race.RACING, state, True, 0.0, moved_at=0.0)
                battles = Battles()
                shown = race.race_sections(
                    snapshot, 0.0, class_tags=CLASS_TAGS, battles=battles, class_order=ClassOrder()
                )
                self.assertEqual([r.rule for r in shown['laptimes'] if r.rule], ['G86', 'SBF'])
                if kind:  # the auto director's
                    self.assertEqual(battles.top_down, ('G86', 'SBF'))

    def test_teams_keep_their_own_order(self):
        cars = [self.driver('A', 'SBF', 95, team=1), self.driver('B', 'G86', 80, team=2)]
        self.assertEqual(self.order(cars, ClassOrder())[0], ())

    def test_the_auto_director_goes_the_same_way_down(self):
        classes = {'A': 'SBF', 'B': 'G86', 'C': 'SBF'}
        director = AutoDirector.__new__(AutoDirector)
        self.assertEqual(director._top_down(('A', 'B', 'C'), classes), ['A', 'C', 'B'])
        self.assertEqual(director._top_down(('A', 'B', 'C'), classes, ('G86', 'SBF')), ['B', 'A', 'C'])


if __name__ == '__main__':
    unittest.main()
