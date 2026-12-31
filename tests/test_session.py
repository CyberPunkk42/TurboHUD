"""The session's live points standings (turbohud.core.session) and the Session points section (race.session_rows)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import race
from turbohud.core.session import (
    SessionDriver,
    SessionStandings,
    earned,
    finish_points,
    live_standings,
    session_places,
    worth_showing,
)

TOP3 = (3, 2, 1) + (0,) * 17  # one host's table (seen 2026-12-11)
TOP10 = (25, 18, 15, 12, 10, 8, 6, 4, 2, 1) + (0,) * 10


def car(name, profile, local=False, laps=()):
    """A car in race order with its profile; `laps` its lap starts (0.1 ms) for the fastest lap."""
    checkpoints = tuple((start,) for start in laps) or ((0,),)
    return race.PlayerState(
        name=name,
        flag=0,
        laps_completed=max(len(laps) - 1, 0),
        finished=False,
        checkpoints=checkpoints,
        local=local,
        profile=profile,
    )


def session(drivers, table=TOP3, fastest_lap=0, events=4, finished=1, counted=False):
    return SessionStandings(events, finished, tuple(drivers), table, fastest_lap, counted)


class EarnedTests(unittest.TestCase):
    def test_a_place_earns_by_the_table(self):
        self.assertEqual([earned(TOP3, place) for place in (1, 2, 3, 4, 20, 21)], [3, 2, 1, 0, 0, 0])

    def test_the_fastest_lap_only_where_the_place_scores(self):
        # Seen 2026-12-11: the bonus went to a scorer; a driver outside the points with the fastest lap got none.
        self.assertEqual(earned(TOP3, 2, 1, fastest=True), 3)
        self.assertEqual(earned(TOP3, 4, 1, fastest=True), 0)
        self.assertEqual(earned(TOP3, 2, 1, fastest=False), 2)


class SessionPlacesTests(unittest.TestCase):
    """Where each driver would end up in the session (asked for by the user on 2026-12-31): the Standings' Session column."""

    def places(self, of, order, **more):
        found = session_places(of, order, **more)
        return {player.name: found.get(id(player)) for player in order}

    def test_the_place_now_and_the_places_it_wins_or_loses(self):
        drivers = [SessionDriver(1, 10, 1), SessionDriver(2, 9, 2), SessionDriver(3, 8, 3)]
        order = [car('C', 3), car('B', 2), car('A', 1)]  # 11, 11 and 11: TSU's rank breaks the tie
        self.assertEqual(self.places(session(drivers), order), {'A': (1, 0), 'B': (2, 0), 'C': (3, 0)})
        order = [car('C', 3), car('A', 1), car('B', 2)]  # C 11, A 12, B 10
        self.assertEqual(self.places(session(drivers), order), {'A': (1, 0), 'C': (2, 1), 'B': (3, -1)})

    def test_as_the_session_points_section_has_them(self):
        drivers = [
            SessionDriver(n, total, rank) for n, total, rank in ((1, 5, 2), (2, 5, 1), (3, 0, 0), (9, 6, 1))
        ]
        for order in ([1, 2, 3, 4], [4, 3, 2, 1], [3, 1, 4, 2]):
            for counted in (False, True):
                cars = [car(f'D{n}', n) for n in order]  # 4 is new to the session, 9 is away
                with self.subTest(order=order, counted=counted):
                    of = session(drivers, TOP10, fastest_lap=1, counted=counted)
                    listed = [s.name for s in live_standings(of, cars, 'D3')]
                    for name, (place, _change) in self.places(of, cars, fastest_name='D3').items():
                        self.assertEqual(listed.index(name) + 1, place)

    def test_no_change_in_the_first_event_nor_once_counted(self):
        none = [SessionDriver(1, 0, 0), SessionDriver(2, 0, 0)]
        self.assertEqual(self.places(session(none), [car('B', 2), car('A', 1)]), {'B': (1, 0), 'A': (2, 0)})
        some = [SessionDriver(1, 1, 2), SessionDriver(2, 3, 1)]
        self.assertEqual(
            self.places(session(some, counted=True), [car('A', 1), car('B', 2)]), {'B': (1, 0), 'A': (2, 0)}
        )

    def test_none_outside_a_session_of_several_events(self):
        self.assertEqual(session_places(None, [car('A', 1)]), {})
        self.assertEqual(session_places(session([SessionDriver(1, 3, 1)], events=1), [car('A', 1)]), {})

    def test_in_the_standings_live_during_a_race_only_where_ticked(self):
        of = session([SessionDriver(1, 10, 1), SessionDriver(2, 10, 2)])
        order = [car('B', 2), car('A', 1)]
        rows = race.lap_times_rows(order, order, session=of, columns=('session_place',), leader_row=False)
        self.assertEqual([row.standing for row in rows], ['Session', 'P1 +1', 'P2 -1'])  # 13 to 12
        rows = race.lap_times_rows(order, order, session=of, columns=('points',), leader_row=False)
        self.assertEqual({row.standing for row in rows}, {''})
        rows = race.lap_times_rows(order, order, columns=('session_place',), leader_row=False)
        self.assertEqual({row.standing for row in rows}, {''})

    def test_its_room_only_in_such_a_session(self):
        room = race.StandingsRoom()
        cars = [car('A', 1)]
        room.seen(race.standings_facts(cars, None))
        self.assertNotIn('standing', room.used(('session_place',)))
        room.seen(race.standings_facts(cars, None, session=session([SessionDriver(1, 3, 1)])))
        self.assertIn('standing', room.used(('session_place',)))
        self.assertNotIn('standing', room.used(('points',)))


class LiveStandingsTests(unittest.TestCase):
    def test_totals_plus_this_events_points_reorder_the_drivers(self):
        drivers = [SessionDriver(1, 10, 1), SessionDriver(2, 9, 2), SessionDriver(3, 2, 3)]
        order = [car('Third', 3), car('Second', 2), car('First', 1)]  # the last in points leads the race
        standings = live_standings(session(drivers), order)
        self.assertEqual(
            [(s.name, s.total, s.earned) for s in standings],
            [('First', 10, 1), ('Second', 9, 2), ('Third', 2, 3)],
        )
        self.assertEqual(
            [s.points for s in standings], [11, 11, 5]
        )  # a tie: TSU's rank breaks it (First is 1st)

    def test_ties_by_tsus_rank_then_the_race(self):
        drivers = [SessionDriver(1, 5, 2), SessionDriver(2, 5, 1)]
        standings = live_standings(session(drivers, table=(0,) * 20), [car('A', 1), car('B', 2)])
        self.assertEqual([s.name for s in standings], ['B', 'A'])

    def test_a_table_of_its_own_each_event(self):
        # The host's table may change from event to event: always the one session.table gives.
        drivers = [SessionDriver(1, 0, 0), SessionDriver(2, 0, 0)]
        order = [car('A', 1), car('B', 2)]
        self.assertEqual([s.earned for s in live_standings(session(drivers, TOP3), order)], [3, 2])
        self.assertEqual([s.earned for s in live_standings(session(drivers, TOP10), order)], [25, 18])

    def test_a_car_new_to_the_session_starts_from_nothing(self):
        standings = live_standings(session([SessionDriver(1, 4, 1)]), [car('New', 9), car('Old', 1)])
        self.assertEqual([(s.name, s.total, s.points) for s in standings], [('Old', 4, 6), ('New', 0, 3)])

    def test_a_driver_not_in_this_event_keeps_their_points(self):
        drivers = [SessionDriver(1, 1, 2), SessionDriver(7, 8, 1, name='Away', flag=75)]
        standings = live_standings(session(drivers), [car('Here', 1)])
        self.assertEqual([(s.name, s.points, s.earned) for s in standings], [('Away', 8, 0), ('Here', 4, 3)])

    def test_the_fastest_lap_by_name(self):
        drivers = [SessionDriver(1, 0, 0), SessionDriver(2, 0, 0)]
        standings = live_standings(
            session(drivers, fastest_lap=1), [car('A', 1), car('B', 2)], fastest_name='B'
        )
        self.assertEqual([(s.name, s.earned) for s in standings], [('A', 3), ('B', 3)])

    def test_an_event_already_scored_adds_nothing(self):
        drivers = [SessionDriver(1, 10, 1), SessionDriver(2, 9, 2)]
        standings = live_standings(session(drivers, counted=True), [car('B', 2), car('A', 1)])
        self.assertEqual([(s.name, s.points) for s in standings], [('A', 10), ('B', 9)])

    def test_shown_only_in_sessions_of_several_events(self):
        driver = SessionDriver(1, 0, 0)
        self.assertTrue(worth_showing(session([driver], events=2)))
        self.assertFalse(worth_showing(session([driver], events=1)))
        self.assertFalse(worth_showing(session([], events=5)))
        self.assertFalse(worth_showing(None))


class SessionRowsTests(unittest.TestCase):
    def standings(self, count, mine):
        drivers = [SessionDriver(n + 1, 100 - 10 * n, n + 1) for n in range(count)]
        order = [car('You' if n == mine else f'Driver {n + 1}', n + 1, local=n == mine) for n in range(count)]
        return session(drivers, table=(0,) * 20), order

    def test_the_leader_the_drivers_around_you_and_the_gaps(self):
        stats, order = self.standings(8, mine=4)
        rows = race.session_rows(stats, order, order)
        self.assertEqual(
            [row.text.split('. ')[1] for row in rows], ['Driver 1', 'Driver 4', 'You', 'Driver 6']
        )
        self.assertEqual([row.right for row in rows], ['+40', '+10', '', '-10'])
        self.assertEqual([row.middle for row in rows], ['100 pts', '70 pts', '60 pts', '50 pts'])
        self.assertEqual(rows[2].color, 'accent')
        self.assertEqual(rows[0].text, '1. Driver 1')

    def test_the_leader_is_not_shown_twice(self):
        stats, order = self.standings(5, mine=0)
        rows = race.session_rows(stats, order, order)
        self.assertEqual([row.text.split('. ')[1] for row in rows], ['You', 'Driver 2'])

    def test_what_this_event_gives_shows_after_the_name(self):
        drivers = [SessionDriver(1, 0, 0), SessionDriver(2, 0, 0)]
        order = [car('You', 1, local=True), car('B', 2)]
        rows = race.session_rows(session(drivers), order, order)
        self.assertEqual((rows[0].tail, rows[0].tail_color, rows[0].middle), ('  +3', 'ahead', '3 pts'))

    def test_spectating_the_top_four(self):
        stats, order = self.standings(6, mine=None)
        rows = race.session_rows(stats, order, order)
        self.assertEqual(len(rows), race.SESSION_ROWS)
        self.assertTrue(all(row.right == '' for row in rows))

    def test_every_driver(self):
        # Asked for by the user on 2026-12-24: who leads a session on points, the box as tall as they need.
        for count, mine in ((8, 4), (20, 0)):
            stats, order = self.standings(count, mine=mine)
            rows = race.session_rows(stats, order, order, everyone=True)
            self.assertEqual(len(rows), count)
            self.assertEqual(rows[mine].color, 'accent')
        stats, order = self.standings(24, mine=22)  # more than the Standings show: the player last
        rows = race.session_rows(stats, order, order, everyone=True)
        self.assertEqual((len(rows), rows[-1].text), (race.MAX_LAP_TIME_ROWS, '23. You'))

    def test_the_section_made_for_every_driver(self):
        from turbohud.core import hud

        section = next(s for s in hud.RACE_SECTIONS if s.name == 'points')
        self.assertIs(hud.points_section(section, False), section)
        self.assertEqual(len(hud.points_section(section, True).samples[0]), race.MAX_LAP_TIME_ROWS)

    def test_nothing_without_a_session_of_several_events(self):
        stats, order = self.standings(3, mine=0)
        self.assertEqual(race.session_rows(None, order, order), [])
        single = SessionStandings(1, 0, stats.drivers, stats.table)
        self.assertEqual(race.session_rows(single, order, order), [])

    def test_the_fastest_lap_holder(self):
        fast = car('Fast', 1, laps=(0, 600_000))
        slow = car('Slow', 2, laps=(0, 700_000))
        self.assertEqual(race.fastest_driver([slow, fast]), 'Fast')
        self.assertIsNone(race.fastest_driver([car('None', 3)]))


def finished(name, profile, done=True):
    return race.PlayerState(
        name=name, flag=0, laps_completed=3, finished=done, checkpoints=((0,),), profile=profile
    )


class StandingsPointsTests(unittest.TestCase):
    """The Standings' Points column (asked for by the user on 2026-12-12): as each driver crosses the line."""

    def setUp(self):
        drivers = [SessionDriver(1, 30, 1), SessionDriver(2, 40, 2), SessionDriver(3, 10, 3)]
        self.session = session(drivers, table=TOP10, fastest_lap=1)
        self.order = [finished('A', 1), finished('B', 2), finished('C', 3, done=False)]

    def test_points_and_the_new_total_from_the_finish(self):
        scored = finish_points(self.session, self.order, fastest_name='B')
        self.assertEqual(scored[id(self.order[0])], (25, 55))
        self.assertEqual(scored[id(self.order[1])], (19, 59))  # 18 and the fastest lap's 1
        self.assertNotIn(id(self.order[2]), scored)  # still racing: nothing yet

    def test_once_counted_the_total_is_tsus(self):
        counted = SessionStandings(4, 2, self.session.drivers, TOP10, 1, counted=True)
        self.assertEqual(finish_points(counted, self.order)[id(self.order[0])], (25, 30))

    def test_nothing_outside_a_session(self):
        self.assertEqual(finish_points(None, self.order), {})

    def test_the_column_in_the_standings(self):
        rows = race.lap_times_rows(self.order, self.order, session=self.session)
        self.assertEqual([row.points for row in rows], ['Pts', '55 (+25)', '58 (+18)', ''])
        off = race.lap_times_rows(self.order, self.order, session=self.session, columns=('best',))
        self.assertEqual({row.points for row in off}, {''})
        alone = race.lap_times_rows(self.order, self.order)  # a single race: no column
        self.assertEqual({row.points for row in alone}, {''})

    def test_points_that_just_came_have_their_time(self):
        # Asked for by the user on 2026-12-12: a transition as the points come in (core.arrows.PointsChanges).
        from turbohud.core.arrows import POINTS_SECONDS, PointsChanges

        changes = PointsChanges()
        rows = race.lap_times_rows(
            self.order, self.order, session=self.session, points_changes=changes, now=10.0
        )
        self.assertEqual([row.points_since for row in rows], [0.0, 10.0, 10.0, 0.0])
        rows = race.lap_times_rows(
            self.order, self.order, session=self.session, points_changes=changes, now=11.0
        )
        self.assertEqual(
            [row.points_since for row in rows], [0.0, 10.0, 10.0, 0.0]
        )  # the same points: as they came
        later = 10.0 + POINTS_SECONDS
        rows = race.lap_times_rows(
            self.order, self.order, session=self.session, points_changes=changes, now=later
        )
        self.assertEqual({row.points_since for row in rows}, {0.0})

    def test_room_only_in_a_session(self):
        from turbohud.core.hud import RACE_SECTIONS

        section = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        room = race.StandingsRoom()
        room.seen(race.standings_facts(self.order, self.order, session=self.session))
        used = room.used(race.LAP_COLUMNS)
        self.assertIn('points', used)
        made = race.standings_section(section, race.LAP_COLUMNS, used=used)
        self.assertEqual(made.samples[0][0].points, 'Pts')
        self.assertEqual(made.samples[0][2].points, race.POINTS_SAMPLE)
        plain = race.StandingsRoom()
        plain.seen(race.standings_facts(self.order, self.order))
        made = race.standings_section(section, race.LAP_COLUMNS, used=plain.used(race.LAP_COLUMNS))
        self.assertEqual({row.points for sample in made.samples for row in sample}, {''})
        made = race.standings_section(section, race.LAP_COLUMNS)  # a layout, no event known: no room
        self.assertEqual({row.points for sample in made.samples for row in sample}, {''})


if __name__ == '__main__':
    unittest.main()
