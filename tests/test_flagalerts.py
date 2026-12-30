"""The flag alerts, the round clock and the carried flags in the Standings (turbohud.core.flagalerts, teamscore, race)."""

import dataclasses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import flags, race
from turbohud.core.flagalerts import ALERT_LEAST, ALERT_SHOWN, FEED_ROWS, FlagAlerts, FlagFeed, feed_words
from turbohud.core.teamscore import battle_left


def car(name, team, carrying=False, captures=0, **more):
    return race.PlayerState(
        name=name,
        flag=0,
        laps_completed=0,
        finished=False,
        checkpoints=((0,),),
        team=team,
        carrying_flag=carrying,
        captures=captures,
        **more,
    )


def cars(ada=(False, 0), bo=(False, 0), teams=(1, 2)):
    return (car('Ada', teams[0], *ada, local=True), car('Bo', teams[1], *bo))


def said(alert):
    return None if alert is None else (alert.title, alert.name)


class FlagAlertsTests(unittest.TestCase):
    def setUp(self):
        self.alerts = FlagAlerts()
        self.alerts.update(cars(), 10.0, mine=1, round_number=1)

    def look(self, clock, round_number=1, mine=1, **now):
        return said(self.alerts.update(cars(**now), clock, mine, round_number))

    def test_your_flag_and_the_other_teams(self):
        self.assertEqual(self.look(11.0, bo=(True, 0)), ('Your flag is taken', 'Bo'))
        self.alerts.reset()
        self.look(20.0)
        self.assertEqual(self.look(21.0, ada=(True, 0)), ('Red flag is taken', 'Ada'))

    def test_while_watching_no_flag_is_yours(self):
        self.assertEqual(self.look(11.0, mine=0, bo=(True, 0)), ('Blue flag is taken', 'Bo'))

    def test_a_flag_dropped_is_told_a_moment_later(self):
        self.look(11.0, bo=(True, 0))
        self.look(16.0)  # the first alert is over
        self.assertIsNone(self.look(16.2))
        self.assertEqual(self.look(16.6), ('Your flag is dropped', 'Bo'))

    def test_one_read_without_it_is_nothing(self):
        self.look(11.0, bo=(True, 0))
        self.look(15.5, bo=(False, 0))
        self.look(15.7, bo=(True, 0))
        self.assertIsNone(self.look(17.0, bo=(True, 0)))

    def test_a_capture_counted_a_moment_after_the_flag_went(self):
        self.look(11.0, bo=(True, 0))
        self.look(16.0)
        self.assertEqual(self.look(16.2, bo=(False, 1)), ('Red captures the flag', 'Bo'))
        self.assertEqual(self.look(17.0, bo=(False, 1)), ('Red captures the flag', 'Bo'))  # and no drop

    def test_your_team_captures_and_the_other_carrier_dropped_nothing(self):
        self.look(11.0, ada=(True, 0), bo=(True, 0))
        self.look(16.0, ada=(True, 0), bo=(True, 0))
        found = self.look(20.0, ada=(False, 1), bo=(False, 0))
        self.assertEqual(found, ('Your team captures the flag', 'Ada'))
        self.assertIsNone(self.look(20.5 + ALERT_SHOWN, ada=(False, 1)))

    def test_a_new_round_puts_the_flags_back(self):
        self.look(11.0, bo=(True, 0))
        self.look(16.0, bo=(True, 0))
        self.look(16.5, round_number=2)
        self.assertIsNone(self.look(17.5, round_number=2))

    def test_two_at_once_come_one_after_the_other(self):
        first = self.look(11.0, ada=(True, 0), bo=(True, 0))
        second = self.look(11.0 + ALERT_LEAST, ada=(True, 0), bo=(True, 0))
        self.assertEqual({first, second}, {('Red flag is taken', 'Ada'), ('Your flag is taken', 'Bo')})

    def test_what_is_carried_already_or_after_a_jump_is_no_news(self):
        late = FlagAlerts()
        self.assertIsNone(late.update(cars(bo=(True, 0)), 5.0, 1, 1))
        self.assertIsNone(self.look(60.0, bo=(True, 0)))  # a replay moved on
        self.assertIsNone(self.look(2.0))  # and back

    def test_more_teams_do_not_say_whose(self):
        players = (*cars(), car('Cy', 7))
        alerts = FlagAlerts()
        alerts.update(players, 1.0)
        now = (*cars(bo=(True, 0)), car('Cy', 7))
        self.assertEqual(said(alerts.update(now, 2.0)), ('A flag is taken', 'Bo'))

    def test_the_section_in_capture_the_flag_only(self):
        state = race.LapState(0, 0, 0, 0, [], players=cars(), arena='ctf')
        taken = dataclasses.replace(state, players=cars(bo=(True, 0)))
        for arena, shown in (('ctf', 'Your flag is taken  -  Bo'), ('deathmatch', None)):
            alerts = FlagAlerts()
            race.flag_alert(dataclasses.replace(state, arena=arena), 10_000, alerts)
            found = race.flag_alert(dataclasses.replace(taken, arena=arena), 20_000, alerts)
            self.assertEqual(found['flagalert'][0].text if found else None, shown)
        alerts = FlagAlerts()
        race.flag_alert(dataclasses.replace(state, replay=True), 10_000, alerts)
        found = race.flag_alert(dataclasses.replace(taken, replay=True), 20_000, alerts)
        self.assertEqual(found['flagalert'][0].text, 'Blue flag is taken  -  Bo')


class FlagFeedTests(unittest.TestCase):
    def setUp(self):
        self.feed = FlagFeed()
        self.feed.update(cars(), 10.0, 1)

    def look(self, clock, round_number=1, mine=1, **now):
        moves = self.feed.update(cars(**now), clock, round_number)
        return [f'{move.clock:.0f} {move.name} {feed_words(move, mine)}' for move in moves]

    def test_the_moves_stay_the_newest_first(self):
        self.look(11.0, bo=(True, 0))
        self.look(12.0)
        self.look(13.0)
        self.look(14.0, ada=(True, 0))
        self.assertEqual(
            self.look(16.0, ada=(False, 1)),
            [
                '16 Ada captured the Red flag',
                '14 Ada took the Red flag',
                '13 Bo dropped your flag',
                '11 Bo took your flag',
            ],
        )
        self.assertEqual(len(self.look(20.0, ada=(False, 1))), 4)
        self.assertIn('16 Ada captured the Red flag', self.look(21.0, 2, mine=0, ada=(False, 1)))

    def test_a_clock_that_slips_back_between_two_reads_loses_nothing(self):
        # It runs on by itself between them (race.clock_now): a move told that very moment was gone at the next (2026-12-30).
        self.look(11.05, bo=(True, 0))
        self.assertEqual(self.look(11.0, bo=(True, 0)), ['11 Bo took your flag'])
        alerts = FlagAlerts()
        alerts.update(cars(), 10.0, 1, 1)
        alerts.update(cars(bo=(True, 0)), 11.05, 1, 1)
        alerts.update(cars(bo=(True, 0)), 11.0, 1, 1)
        self.assertEqual(said(alerts.update(cars(bo=(True, 0)), 12.0, 1, 1)), ('Your flag is taken', 'Bo'))

    def test_another_event_starts_afresh(self):
        self.look(11.0, bo=(True, 0))
        self.assertEqual(self.feed.update(cars(bo=(True, 0)), 12.0, 1, 'Another arena'), ())

    def test_no_more_than_it_has_room_for(self):
        for captures in range(1, FEED_ROWS + 4):
            shown = self.look(10.0 + captures, ada=(False, captures))
        self.assertEqual(len(shown), FEED_ROWS)
        self.assertTrue(shown[0].startswith(f'{13 + FEED_ROWS} Ada'))

    def test_a_replay_moved_back_forgets_what_comes_after(self):
        self.look(11.0, bo=(True, 0))
        self.look(14.0, ada=(True, 0), bo=(True, 0))
        self.assertEqual(self.look(12.0, bo=(True, 0)), ['11 Bo took your flag'])
        self.assertEqual(self.look(2.0), [])

    def test_the_section(self):
        from turbohud.core.flags import CARRIED

        state = race.LapState(0, 0, 0, 0, [], players=cars(), arena='ctf')
        taken = dataclasses.replace(state, players=cars(bo=(True, 0)))
        for arena, rows in (('ctf', 1), ('deathmatch', 0)):
            feed = FlagFeed()
            race.flag_feed_rows(dataclasses.replace(state, arena=arena), 600_000, feed)
            found = race.flag_feed_rows(dataclasses.replace(taken, arena=arena), 610_000, feed)
            self.assertEqual(len(found), rows, arena)
            if rows:
                self.assertEqual(
                    (found[0].text, found[0].tail, found[0].right), ('Bo', '  took your flag', '1:01')
                )
                self.assertTrue(found[0].flag.startswith(CARRIED))
                self.assertNotEqual(found[0].flag, f'{CARRIED}{found[0].color}')  # the other team's flag
        self.assertEqual(race.flag_feed_rows(taken, 0, None), [])


class BattleLeftTests(unittest.TestCase):
    def test_regular_and_extra_time(self):
        self.assertEqual(battle_left(160_000, 60_000, 600_000, 300_000, False), 500_000)
        self.assertEqual(battle_left(0, 60_000, 600_000, 0, False), 600_000)  # before the start
        self.assertEqual(battle_left(900_000, 60_000, 600_000, 0, False), 0)
        self.assertEqual(battle_left(760_000, 60_000, 600_000, 300_000, True), 200_000)
        self.assertIsNone(battle_left(5, 0, 0, 0, False))


class StandingsTests(unittest.TestCase):
    def test_the_carried_flag_and_the_flags_brought_home(self):
        rows = race.lap_times_rows(cars(ada=(True, 2)), team_tags=True)
        self.assertEqual(rows[0].right, 'Flags')
        mine = next(row for row in rows if 'Ada' in row.text)
        self.assertEqual((mine.flag, mine.right), (flags.carried_mark('#FF3716'), '2'))  # Red's flag
        other = next(row for row in rows if 'Bo' in row.text)
        self.assertEqual((other.flag, other.right), ('', '0'))
        plain = race.lap_times_rows([car('Ada', 0, captures=None)])
        self.assertEqual(plain[0].right, 'Last')


if __name__ == '__main__':
    unittest.main()
