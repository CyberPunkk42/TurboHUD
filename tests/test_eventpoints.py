"""Arena events in a session's points: their own ranking and extras (turbohud.core.eventpoints)."""

import dataclasses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import race, settings
from turbohud.core.eventpoints import EXTRAS, IN_TEAMS, RANKINGS, EventScore, compared, leading_team
from turbohud.core.session import SessionDriver, SessionStandings, event_gains, live_standings


def car(name, profile, score=None, **more):
    return race.PlayerState(
        name=name,
        flag=0,
        laps_completed=0,
        finished=False,
        checkpoints=((0,),),
        profile=profile,
        event_score=score,
        **more,
    )


def session(*totals, table=(10, 6, 4)):
    drivers = tuple(SessionDriver(n, total, n) for n, total in enumerate(totals, 1))
    return SessionStandings(4, 1, drivers, table)


class EventPointsTests(unittest.TestCase):
    def test_every_arena_mode_is_known(self):
        modes = {mode for mode, _label in settings.ARENA_MODES} - {'arena'}
        self.assertEqual(set(RANKINGS), modes)
        self.assertLessEqual(set(EXTRAS) | set(IN_TEAMS), modes)

    def test_the_standings_follow_tsus_ranking(self):
        cars = [
            car('Ada', 1, EventScore(2)),
            car('Bo', 2, EventScore(1)),
            car('Late', 3),  # not in TSU's ranking yet
        ]
        self.assertEqual([p.name for p in race.ranked(cars)], ['Bo', 'Ada', 'Late'])

    def test_place_and_extras(self):
        cars = [car('Ada', 1, EventScore(1, 4)), car('Bo', 2, EventScore(2, -8))]
        self.assertEqual(event_gains(session(0, 0), cars), {1: 14, 2: -2})
        teams = [car('Ada', 1, EventScore(1, 10, False)), car('Bo', 2, EventScore(2, 0, False))]
        self.assertEqual(event_gains(session(0, 0), teams), {1: 10, 2: 0})  # no points by place there

    def test_live_standings_and_the_section_with_points_lost(self):
        cars = [car('Ada', 1, EventScore(1)), car('Bo', 2, EventScore(2, -8), local=True)]
        found = live_standings(session(3, 20), cars)
        self.assertEqual([(s.name, s.points) for s in found], [('Bo', 18), ('Ada', 13)])
        rows = race.session_rows(session(3, 20), cars, cars)
        self.assertEqual((rows[0].tail, rows[0].tail_color), ('  -2', 'behind'))
        self.assertEqual((rows[1].tail, rows[1].tail_color), ('  +10', 'ahead'))

    def test_the_points_column_is_live_in_an_arena_event(self):
        cars = [car('Ada', 1, EventScore(1), battle_points=7), car('Bo', 2, EventScore(2), battle_points=3)]
        rows = race.lap_times_rows(cars, session=session(3, 20))
        self.assertEqual([row.points for row in rows], ['Pts', '13 (+10)', '26 (+6)'])
        rows = race.lap_times_rows(cars)  # outside a session: the battle's own, as before
        self.assertEqual([row.points for row in rows], ['Pts', '7', '3'])
        racing = [dataclasses.replace(p, event_score=None, battle_points=None) for p in cars]
        rows = race.lap_times_rows(racing, session=session(3, 20))
        self.assertEqual([row.points for row in rows], ['Pts', '', ''])  # a race: at the finish line

    def test_the_leading_team(self):
        self.assertEqual(leading_team([(0, 0), (1, 3), (7, 5)]), 7)
        self.assertEqual(leading_team([(1, 5), (7, 5)]), 0)  # level
        self.assertEqual(leading_team([(1, 0), (7, 0)]), 0)  # nothing yet
        self.assertEqual(leading_team([]), 0)

    def test_compared_with_what_tsu_gave(self):
        self.assertEqual(compared({1: 5, 2: 3, 3: 1}, {1: 5, 2: 4}), (1, [(2, 3, 4)]))


if __name__ == '__main__':
    unittest.main()
