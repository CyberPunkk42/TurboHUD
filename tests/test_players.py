import dataclasses
import itertools
import math
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import class_registry, hud, race
from turbohud.core.flags import CHECKERED, FLAGS, flag_code, flag_emoji, flag_text, row_flag

GERMANY = [name for name, _code in FLAGS].index('Germany')
NORTHERN_CYPRUS = [name for name, _code in FLAGS].index('Northern_Cyprus')


def lap(start, step=10_000, count=4):
    return tuple(start + i * step for i in range(count))


def player(name, checkpoints, laps=None, local=False, finished=False, in_pit=False, flag=GERMANY):
    laps = len(checkpoints) - 1 if laps is None else laps
    return race.PlayerState(name, flag, laps, tuple(checkpoints), finished, in_pit, local)


class FlagTests(unittest.TestCase):
    def test_a_driver_who_finished_has_the_checkered_flag(self):
        # Asked for by the user on 2026-12-10: in every standings, always (no option).
        self.assertEqual(row_flag(GERMANY), 'DE')
        self.assertEqual(row_flag(GERMANY, finished=True), CHECKERED)
        self.assertEqual(
            row_flag(0, finished=True), CHECKERED
        )  # no flag of their own: the checkered one all the same
        self.assertEqual(row_flag(0), '')
        done = player('Done', [lap(0), lap(40_000), lap(85_000, count=1)], laps=2, finished=True)
        racing = player('Racing', [lap(0), lap(42_000, count=3)], laps=1, local=True)
        lap_rows = race.lap_times_rows([done, racing], clock=90_000)
        self.assertEqual([row.flag for row in lap_rows[2:]], [CHECKERED, 'DE'])  # the Standings
        self.assertEqual(
            race.lap_times_rows([done, racing], clock=90_000, columns=('lap',))[2].flag, ''
        )  # the Flag column off: no flag at all
        near = race.players_rows([done, racing])
        self.assertEqual({row.flag for row in near if row.flag}, {CHECKERED, 'DE'})  # Nearby cars

    def test_codes_and_emoji(self):
        self.assertEqual(len(FLAGS), 222)
        self.assertEqual(flag_code(GERMANY), 'DE')
        self.assertEqual(flag_emoji('DE'), '\U0001f1e9\U0001f1ea')
        self.assertIsNone(flag_code(0))
        self.assertIsNone(flag_code(999))

    def test_places_without_a_code_show_three_letters(self):
        self.assertIsNone(flag_code(NORTHERN_CYPRUS))
        self.assertEqual(flag_text(NORTHERN_CYPRUS), 'NCY')
        self.assertEqual(flag_text(0), '')


class RankingTests(unittest.TestCase):
    def test_more_checkpoints_first_then_who_got_there_first(self):
        a = player('A', [lap(0), lap(40_000, count=3)])
        b = player('B', [lap(0), lap(41_000, count=3)])
        c = player('C', [lap(0), lap(40_500, count=2)])
        self.assertEqual([p.name for p in race.ranked([c, b, a])], ['A', 'B', 'C'])

    def test_finished_players_lead_by_finish_time(self):
        # A 2-lap race: two are in, one is still on its last lap.
        done_late = player('Late', [lap(0), lap(40_000), lap(90_000, count=1)], laps=2, finished=True)
        done_early = player('Early', [lap(0), lap(40_000), lap(85_000, count=1)], laps=2, finished=True)
        racing = player('Racing', [lap(0), lap(42_000, count=3)], laps=1)
        self.assertEqual(
            [p.name for p in race.ranked([racing, done_late, done_early])], ['Early', 'Late', 'Racing']
        )

    def test_a_lapped_car_finishing_behind_the_winner_stays_behind_the_lead_lap(self):
        # A 3-lap race seen in a drive: the winner is in, and the lapped car (2 laps)
        # finishes right after, before the others on the lead lap come in.
        winner = player(
            'Winner', [lap(0), lap(40_000), lap(80_000), lap(120_000, count=1)], laps=3, finished=True
        )
        lapped = player('Lapped', [lap(0), lap(60_000), lap(121_000, count=1)], laps=2, finished=True)
        second = player(
            'Second', [lap(0), lap(41_000), lap(81_000), lap(125_000, count=1)], laps=3, finished=True
        )
        third = player('Third', [lap(0), lap(42_000), lap(82_000, count=3)], laps=2)
        self.assertEqual(
            [p.name for p in race.ranked([lapped, third, second, winner])],
            ['Winner', 'Second', 'Third', 'Lapped'],
        )


class StartOrderTests(unittest.TestCase):
    """At a race's start every car has passed the same lines at the same moment: the order then was
    TSU's own list order until the first checkpoint (reported by the user on 2026-11-16). Now the
    car nearer the next line is ahead: the grid's order."""

    # The start line across x = 0 and the first checkpoint across x = 100; the grid behind the start.
    GATES = (((0, -20), (0, 20)), ((100, -20), (100, 20)))

    def car(self, name, x, checkpoints=((0,),), z=0):
        return dataclasses.replace(player(name, list(checkpoints)), position=(x, z))

    def test_on_the_grid_the_car_further_forward_leads(self):
        third, first, second = self.car('Third', -30), self.car('First', -10), self.car('Second', -20, z=6)
        order = race.ranked([third, first, second], gates=self.GATES)
        self.assertEqual([p.name for p in order], ['First', 'Second', 'Third'])

    def test_also_before_the_start_counts_as_a_line_passed(self):
        cars = [self.car('Third', -30, ()), self.car('First', -10, ()), self.car('Second', -20, ())]
        self.assertEqual([p.name for p in race.ranked(cars, gates=self.GATES)], ['First', 'Second', 'Third'])

    def test_a_car_through_the_first_checkpoint_leads_whatever_the_distances(self):
        ahead = self.car('Ahead', 105, [(0, 30_000)])
        level = [self.car('Back', -30), self.car('Front', 90)]
        self.assertEqual(
            [p.name for p in race.ranked([*level, ahead], gates=self.GATES)], ['Ahead', 'Front', 'Back']
        )

    def test_a_car_without_a_position_comes_after_those_with_one(self):
        unknown = player('Unknown', [(0,)])
        cars = [unknown, self.car('Back', -30), self.car('Front', -10)]
        self.assertEqual([p.name for p in race.ranked(cars, gates=self.GATES)], ['Front', 'Back', 'Unknown'])

    def test_without_the_lines_as_before(self):
        cars = [self.car('B', -30), self.car('A', -10)]
        self.assertEqual([p.name for p in race.ranked(cars)], ['B', 'A'])  # TSU's order

    def test_the_standings_show_the_grid_order_at_once(self):
        standings = race.Standings()
        cars = [self.car('Third', -30), self.car('First', -10), self.car('Second', -20)]
        order = standings.order(cars, 0.0, gates=self.GATES)
        self.assertEqual([p.name for p in order], ['First', 'Second', 'Third'])


class PassedTests(unittest.TestCase):
    def test_every_checkpoint_in_one_row_worked_out_once(self):
        p = player('P', [lap(0), lap(40_000, count=2)])
        self.assertEqual(p.passed, (0, 10_000, 20_000, 30_000, 40_000, 50_000))
        self.assertIs(p.passed, p.passed)  # kept: the frame asks for it many times
        # A new read (a changed copy) works it out afresh.
        later = dataclasses.replace(p, checkpoints=(lap(0), lap(40_000, count=3)))
        self.assertEqual(len(later.passed), 7)


class GapTests(unittest.TestCase):
    def test_at_the_last_checkpoint_both_passed(self):
        me = player('Me', [lap(0), lap(40_000, count=3)], local=True)
        ahead = player('Ahead', [lap(0), lap(38_000)])
        behind = player('Behind', [lap(0), lap(41_500, count=2)])
        self.assertEqual(race.gap(ahead, me), ('time', -2_000))
        self.assertEqual(race.gap(behind, me), ('time', 1_500))

    def test_a_lap_or_more_apart(self):
        me = player('Me', [lap(0), lap(40_000), lap(80_000, count=2)], local=True)
        lapped = player('Lapped', [lap(0), lap(40_000, count=1)])
        self.assertEqual(race.gap(lapped, me), ('laps', 1))
        self.assertEqual(race.gap(me, lapped), ('laps', -1))

    def test_texts(self):
        self.assertEqual(race.gap_text(('time', -12_345)), '-1.234')
        self.assertEqual(race.gap_text(('laps', 2)), '+2 L')
        self.assertEqual(race.gap_text(None), '')


class RowsTests(unittest.TestCase):
    def test_rows_show_position_flag_name_pit_and_gap(self):
        me = player('Me', [lap(0), lap(40_000, count=3)], local=True)
        ahead = player('Ahead', [lap(0), lap(38_000)], in_pit=True)
        rows = race.players_rows([me, ahead])
        # The cars around me on the track, me always in the middle row (2026-11-12).
        self.assertEqual([r.text for r in rows], ['', '', '', '1. Ahead', '2. Me'])
        self.assertEqual(
            (rows[3].flag, rows[3].tail, rows[3].middle, rows[3].middle_color),
            ('DE', '  PIT', '-1.000', 'behind'),  # a checkpoint ahead, at my 10 s a checkpoint (2026-11-12)
        )
        self.assertEqual((rows[4].color, rows[4].middle), ('accent', ''))

    def test_many_players_show_the_leader_and_those_around_me(self):
        players = [
            player(f'P{i}', [lap(0), lap(40_000 + i * 100, count=3)], local=(i == 12)) for i in range(20)
        ]
        shown = race.shown_players(players)
        positions = [pos for pos, _p in shown]
        self.assertEqual(len(shown), race.MAX_PLAYER_ROWS)
        self.assertEqual(positions[0], 1)
        self.assertIn(13, positions)  # me (P12) is 13th
        self.assertEqual(positions[1:], list(range(10, 17)))

    def test_long_names_are_cut(self):
        rows = race.players_rows([player('A' * 30, [lap(0)], local=True)])
        self.assertEqual(len(rows[race.ME_ROW].text), len('1. ') + race.MAX_NAME_SHOWN)


SECOND = race.UNITS_PER_SECOND


def in_pits(name='Car', moving=False, in_pit=True):
    velocity = (19.0, 3.0) if moving else (0.0, 0.0)
    return race.PlayerState(name, GERMANY, 1, (lap(0),), False, in_pit, False, velocity=velocity)


class PitStopTests(unittest.TestCase):
    def visit(self, pits, stood, rolling=10):
        """In at 0, rolling for `rolling` s, standing for `stood`, out; the car at the exit."""
        pits.update([in_pits(moving=True)], 0)
        pits.update([in_pits()], rolling * SECOND)
        end = (rolling + stood) * SECOND
        pits.update([in_pits(moving=True)], end)
        return pits.update([in_pits(moving=True, in_pit=False)], end + 5 * SECOND)[0]

    def test_the_first_timer_runs_from_the_entry(self):
        pits = race.PitStops()
        self.assertEqual(pits.update([in_pits(moving=True)], 7 * SECOND)[0].pit_seconds, 0.0)
        car = pits.update([in_pits(moving=True)], 10 * SECOND)[0]
        self.assertEqual((car.pit_seconds, car.pit_stopped), (3.0, 0.0))

    def test_nothing_outside_the_pits(self):
        car = race.PitStops().update([in_pits(moving=True, in_pit=False)], SECOND)[0]
        self.assertIsNone(car.pit_seconds)

    def test_the_second_timer_runs_only_while_standing(self):
        pits = race.PitStops()
        pits.update([in_pits(moving=True)], 0)
        pits.update([in_pits()], 10 * SECOND)
        standing = pits.update([in_pits()], 13 * SECOND)[0]
        self.assertEqual((standing.pit_seconds, standing.pit_stopped), (13.0, 3.0))
        pits.update([in_pits(moving=True)], 22 * SECOND)
        rolling = pits.update([in_pits(moving=True)], 25 * SECOND)[0]
        self.assertEqual((rolling.pit_seconds, rolling.pit_stopped), (25.0, 12.0))

    def test_standing_twice_adds_up(self):
        pits = race.PitStops()
        for at, moving in ((0, False), (2, True), (4, False), (7, True)):
            car = pits.update([in_pits(moving=moving)], at * SECOND)[0]
        self.assertEqual(car.pit_stopped, 5.0)

    def test_both_stay_for_six_seconds_after_the_exit(self):
        pits = race.PitStops()
        self.visit(pits, 12)  # the exit is read at 27
        kept = pits.update([in_pits(moving=True, in_pit=False)], 32 * SECOND)[0]
        self.assertEqual((kept.pit_seconds, kept.pit_stopped), (27.0, 12.0))

    def test_they_go_six_seconds_after_the_exit_was_read(self):
        pits = race.PitStops()
        pits.update([in_pits()], 0)
        pits.update([in_pits(moving=True)], 3 * SECOND)
        out = in_pits(moving=True, in_pit=False)
        self.assertEqual(pits.update([out], 4 * SECOND)[0].pit_seconds, 4.0)
        self.assertEqual(pits.update([out], 10 * SECOND - 1)[0].pit_seconds, 4.0)
        self.assertIsNone(pits.update([out], 10 * SECOND)[0].pit_seconds)

    def test_only_standing_in_a_pit_box_counts(self):
        # Reported by the user on 2026-11-13: a car stopped in the pit lane outside a box had its
        # stop timed. Seen in that replay: in the box inPit on, then off in the lane.
        def car(moving, box):
            return dataclasses.replace(in_pits(moving=moving), in_box=box)

        pits = race.PitStops()
        pits.update([car(True, False)], 0)  # in the pit lane
        pits.update([car(False, True)], 5 * SECOND)  # standing in its box ...
        pits.update([car(True, False)], 13 * SECOND)  # ... 8 s, then off
        pits.update([car(False, False)], 17 * SECOND)  # standing in the lane, outside a box
        lane = pits.update([car(False, False)], 22 * SECOND)[0]
        self.assertEqual((lane.pit_seconds, lane.pit_stopped), (22.0, 8.0))  # the entry timer runs on

    def test_a_stop_outside_a_box_shows_no_stop_time(self):
        pits = race.PitStops()
        lane = dataclasses.replace(in_pits(), in_box=False)
        pits.update([lane], 0)
        car = pits.update([lane], 6 * SECOND)[0]
        self.assertEqual((car.pit_seconds, car.pit_stopped), (6.0, 0.0))
        self.assertEqual(race._pit_bracket(car), '')  # nothing in brackets

    def test_standing_over_a_minute_shows_plain_pit(self):
        # Asked for by the user on 2026-11-13: the driver is away (AFK) or out of the race.
        pits = race.PitStops()
        pits.update([in_pits()], 0)
        self.assertEqual(pits.update([in_pits()], 60 * SECOND)[0].pit_stopped, 60.0)
        car = pits.update([in_pits()], 61 * SECOND)[0]
        self.assertIsNone(car.pit_seconds)
        self.assertTrue(car.in_pit)
        self.assertEqual(race.players_rows([car])[0].tail, '  PIT')

    def test_a_minute_standing_outside_a_box_also_stops_the_timers(self):
        lane = dataclasses.replace(in_pits(), in_box=False)
        pits = race.PitStops()
        pits.update([lane], 0)
        self.assertEqual(pits.update([lane], 60 * SECOND)[0].pit_seconds, 60.0)
        self.assertIsNone(pits.update([lane], 61 * SECOND)[0].pit_seconds)

    def test_after_standing_too_long_no_timers_for_the_rest_of_the_visit(self):
        pits = race.PitStops()
        pits.update([in_pits()], 0)
        pits.update([in_pits()], 61 * SECOND)
        self.assertIsNone(pits.update([in_pits(moving=True)], 70 * SECOND)[0].pit_seconds)  # drives on
        out = pits.update([in_pits(moving=True, in_pit=False)], 75 * SECOND)[0]
        self.assertIsNone(out.pit_seconds)  # nothing kept after the exit either
        pits.update([in_pits(moving=True)], 200 * SECOND)  # its next visit is timed again
        self.assertEqual(pits.update([in_pits(moving=True)], 203 * SECOND)[0].pit_seconds, 3.0)

    def test_moving_in_between_starts_the_minute_again(self):
        pits = race.PitStops()
        pits.update([in_pits()], 0)
        pits.update([in_pits(moving=True)], 50 * SECOND)  # rolls a little after 50 s
        pits.update([in_pits()], 51 * SECOND)
        self.assertIsNotNone(pits.update([in_pits()], 100 * SECOND)[0].pit_seconds)

    def test_a_new_visit_starts_afresh(self):
        pits = race.PitStops()
        self.visit(pits, 12)
        pits.update([in_pits(moving=True, in_pit=False)], 30 * SECOND)
        car = pits.update([in_pits(moving=True)], 31 * SECOND)[0]
        self.assertEqual((car.pit_seconds, car.pit_stopped), (0.0, 0.0))

    def test_each_car_has_its_own_timers(self):
        pits = race.PitStops()
        pits.update([in_pits('A'), in_pits('B', moving=True, in_pit=False)], 0)
        pits.update([in_pits('A'), in_pits('B')], 2 * SECOND)
        a, b = pits.update([in_pits('A'), in_pits('B')], 5 * SECOND)
        self.assertEqual((a.pit_seconds, b.pit_seconds), (5.0, 3.0))

    def test_without_a_velocity_the_second_timer_goes_on_as_it_was(self):
        pits = race.PitStops()
        pits.update([in_pits()], 0)
        unknown = dataclasses.replace(in_pits(), velocity=None)
        self.assertEqual(pits.update([unknown], SECOND)[0].pit_stopped, 1.0)

    def test_the_player_list_shows_the_timers_next_to_pit(self):
        car = player('Me', [lap(0)], local=True, in_pit=True)
        self.assertEqual(race.players_rows([car])[race.ME_ROW].tail, '  PIT')
        rolling = dataclasses.replace(car, pit_seconds=8.44)
        self.assertEqual(race.players_rows([rolling])[race.ME_ROW].tail, '  PIT 8.4s')
        standing = dataclasses.replace(rolling, pit_seconds=24.5, pit_stopped=12.034)
        self.assertEqual(race.players_rows([standing])[race.ME_ROW].tail, '  PIT 24.5s (12.03s)')
        out = dataclasses.replace(standing, in_pit=False)
        self.assertEqual(race.players_rows([out])[race.ME_ROW].tail, '  PIT 24.5s (12.03s)')

    def test_a_passing_hold_up_gets_no_bracket(self):
        car = dataclasses.replace(
            player('Me', [lap(0)], local=True, in_pit=True), pit_seconds=8.0, pit_stopped=0.1
        )
        self.assertEqual(race.players_rows([car])[race.ME_ROW].tail, '  PIT 8.0s')

    def test_the_bracket_takes_its_room_from_a_long_name(self):
        car = dataclasses.replace(player('A' * 30, [lap(0)], local=True), pit_seconds=24.5, pit_stopped=12.0)
        row = race.players_rows([car])[race.ME_ROW]
        room = len('1. ') + race.MAX_NAME_SHOWN + len(race.PIT_TAIL_ROOM)
        self.assertEqual(len(row.text + row.tail), room)


class StandingsGapTests(unittest.TestCase):
    """Each car's gap to the car ahead, and over the first place the player's own to the leader (asked for by the
    user on 2026-12-20; before, every gap was to the leader)."""

    def leads(self, players, order=None, **options):
        rows = race.lap_times_rows(players, order, clock=90_000, **options)
        return [(row.text.split('. ')[-1], row.lead) for row in rows[1:]]

    @staticmethod
    def field(local='C'):
        starts = {'A': 0, 'B': 12_000, 'C': 15_000, 'D': 35_000}  # 0.1 ms: 1.2 s, 0.3 s and 2 s apart
        return [player(name, [lap(at)], local=name == local) for name, at in starts.items()]

    def test_each_to_the_car_ahead_and_yours_to_the_leader(self):
        self.assertEqual(
            self.leads(self.field()),
            [('Leader', '+1.500'), ('A', ''), ('B', '+1.200'), ('C', '+0.300'), ('D', '+2.000')],
        )

    def test_in_the_lead_the_row_stays(self):
        self.assertEqual(self.leads(self.field('A'))[:2], [('Leader', '-'), ('A', '')])

    def test_no_row_without_a_car_of_yours(self):
        self.assertEqual(self.leads(self.field(None))[0], ('A', ''))

    def test_without_the_gap_column_it_is_right_after_the_word(self):
        for columns in ((), ('best',), ('flag', 'lap', 'best', 'current')):
            with self.subTest(columns=columns):
                row, *cars = race.lap_times_rows(self.field(), clock=90_000, columns=columns)[1:]
                self.assertEqual((row.text, row.tail, row.lead), ('Leader', '  +1.500', ''))
                self.assertFalse(any(car.lead for car in cars))

    def test_the_narrowest_box_has_room_for_it(self):
        # Three-letter codes and no column at all: the row is wider than the drivers'.
        base = next(s for s in hud.RACE_SECTIONS if s.name == 'laptimes')

        def measure(text, size):
            return len(text) * size * 0.6

        made = race.standings_section(base, (), clan_tags=False, classes=False, codes=True)
        row = next(row for row in made.samples[0] if row.text == 'Leader')
        self.assertTrue(row.across)  # never cut as a name is
        alone = hud.content_size([row], 1.0, measure)[0]
        self.assertEqual(hud.content_size(made.samples[0], 1.0, measure)[0], alone)

    def test_a_car_out_of_the_race_is_passed_over(self):
        players = self.field()
        found = dict(self.leads(players, players, retired=frozenset({'B'})))
        self.assertEqual((found['B'], found['C'], found['Leader']), ('', '+1.500', '+1.500'))

    def test_a_lap_behind_the_car_ahead(self):
        ahead = player('A', [lap(0), lap(40_000)])
        behind = player('B', [lap(5_000, count=4)], local=True)
        self.assertEqual(self.leads([ahead, behind]), [('Leader', '+1 L'), ('A', ''), ('B', '+1 L')])

    def test_each_class_by_itself(self):
        players = self.field('D')
        tags = {'A': 'GT3', 'B': 'GT4', 'C': 'GT3', 'D': 'GT4'}
        with mock.patch.object(
            race, 'car_classes', lambda order, _tags: {id(p): tags[p.name] for p in order}
        ):
            found = dict(self.leads(players, players))
        self.assertEqual(found, {'Leader': '+2.300', 'A': '', 'C': '+1.500', 'B': '', 'D': '+2.300'})

    def test_the_turbo_style_keeps_your_gap_bright(self):
        from turbohud.core.styles import LABEL_COLOUR, TURBO_LIST, laid_out_rows

        rows = race.lap_times_rows(self.field(), clock=90_000)
        row = next(row for row in laid_out_rows(rows, TURBO_LIST) if row.text == 'Leader')
        self.assertEqual((row.color, row.lead_color), (LABEL_COLOUR, 'accent'))


class LapTimesPitAndLapTests(unittest.TestCase):
    def row(self, car, columns=race.LAP_COLUMNS):
        return race.lap_times_rows([car], clock=50_000, columns=columns)[-1]

    @staticmethod
    def pitted(stood=12.034, seconds=24.5):
        return dataclasses.replace(
            player('Me', [lap(0), lap(40_000)], laps=1, local=True, in_pit=True),
            pit_seconds=seconds,
            pit_stopped=stood,
        )

    def test_each_driver_shows_the_lap_it_is_on(self):
        car = player('Me', [lap(0), lap(40_000), lap(80_000)], laps=2, local=True)
        self.assertEqual((self.row(car).before, self.row(car).tail), ('L3', ''))

    def test_a_finished_driver_shows_the_laps_it_drove(self):
        car = player('Me', [lap(0), lap(40_000), lap(80_000)], laps=2, local=True, finished=True)
        self.assertEqual((self.row(car).before, self.row(car).right), ('L2', '0:04.000'))  # its last lap

    def test_the_timers_stand_in_the_columns_while_they_show(self):
        # Asked for by the user on 2026-12-04, as F1's timing screens: the pit-lane time in the Gap, the
        # time standing in the Last lap, and the Best lap stays the best lap.
        row = self.row(self.pitted())
        self.assertEqual((row.lead, row.lead_color), ('PIT 24.5', 'lift'))
        self.assertEqual((row.right, row.right_color), ('(12.03s)', 'lift'))
        self.assertEqual((row.middle, row.middle_color), ('0:04.000', race.SESSION_BEST_COLOR))

    def test_names_gap_and_last_show_the_whole_stop(self):
        row = self.row(self.pitted(), ('gap', 'current'))
        self.assertEqual((row.lead, row.middle), ('PIT 24.5', '(12.03s)'))  # Last in Best's place

    def test_before_it_stands_the_last_lap_stays(self):
        car = dataclasses.replace(player('Me', [lap(0)], laps=0, local=True, in_pit=True), pit_seconds=3.0)
        row = self.row(car)
        self.assertEqual((row.lead, row.right, row.right_color), ('PIT 3.0', '-', 'text'))  # no lap yet

    def test_plain_pit_after_a_long_stand(self):
        row = self.row(player('Me', [lap(0)], laps=0, local=True, in_pit=True))
        self.assertEqual((row.lead, row.lead_color, row.right), ('PIT', 'lift', '-'))

    def test_without_the_gap_both_lap_columns_as_before(self):
        columns = tuple(c for c in race.LAP_COLUMNS if c != 'gap')
        row = self.row(self.pitted(), columns)
        self.assertEqual((row.lead, row.middle, row.right), ('', 'PIT 24.5s', '(12.03s)'))
        row = self.row(player('Me', [lap(0)], laps=0, local=True, in_pit=True), columns)
        self.assertEqual((row.right, row.right_color), ('PIT', 'lift'))

    def test_one_lap_column_without_the_gap_has_both_times(self):
        for columns in (('current',), ('best',), ('flag', 'current')):
            with self.subTest(columns=columns):
                row = self.row(self.pitted(), columns)
                self.assertEqual((row.middle, row.middle_color, row.right), ('24.5 (12.0)', 'lift', ''))
                row = self.row(self.pitted(stood=0.0, seconds=3.0), columns)  # not standing yet
                self.assertEqual(row.middle, 'PIT 3.0s')

    def test_a_penalty_still_wins_over_the_pits(self):
        car = self.pitted()
        rows = race.lap_times_rows([car], clock=50_000, cuts={'Me': 2.4})
        self.assertEqual((rows[-1].right, rows[-1].lead), ('CUT 2.4s', ''))

    def test_otherwise_as_ever(self):
        row = self.row(player('Me', [lap(0)], laps=0, local=True))
        self.assertEqual((row.right, row.right_color), ('-', 'text'))  # no lap done yet


SEC = race.UNITS_PER_SECOND


class Lapping:
    """A stand-in for LapState, as much as the delta bar needs."""

    def __init__(self, clock, delta, laps=2):
        self.clock, self.delta_to_best, self.laps_completed = clock, delta, laps


def feed(bar, start, seconds, delta_at, laps=2):
    """Reads at 20 a second from race time `start` for `seconds`, the delta (in seconds) from
    `delta_at(t)`, t from the start; the last view."""
    view = None
    for i in range(round(seconds * 20) + 1):
        t = i / 20
        view = bar.update(Lapping(round((start + t) * SEC), round(delta_at(t) * SEC), laps))
    return view


class DeltaColourTests(unittest.TestCase):
    """Green while gaining and red while losing, keeping its colour while steady, and turning
    only on a clear move the other way (asked for by the user on 2026-11-11: white while steady
    showed more than the colours and hid the text; on 2026-11-08 a hard switch flickered)."""

    def test_a_lap_starts_green_when_ahead_and_red_when_behind(self):
        self.assertEqual(feed(race.DeltaBar(), 10, 0, lambda t: -0.3).trend, -1.0)
        self.assertEqual(feed(race.DeltaBar(), 10, 0, lambda t: 0.3).trend, 1.0)

    def test_steady_it_keeps_its_colour(self):
        for delta, colour in ((-0.5, -1.0), (0.5, 1.0)):
            self.assertEqual(feed(race.DeltaBar(), 10, 4, lambda t, d=delta: d).trend, colour)

    def test_a_slow_loss_turns_it_red(self):
        # 2026-11-14: losing a few hundredths a second the bar stayed green, and turned only when
        # the delta jumped from +0.3 to +0.7 (a turn then needed 0.05 s lost a second).
        bar = race.DeltaBar()
        view = feed(bar, 10, 1, lambda t: -0.1)
        self.assertEqual(view.trend, -1.0)
        view = feed(bar, 11, 4, lambda t: -0.1 + 0.03 * t)  # losing 0.03 s a second
        self.assertGreater(view.trend, 0.9)

    def test_and_a_slow_gain_turns_it_green(self):
        view = feed(race.DeltaBar(), 10, 5, lambda t: 0.5 - 0.02 * t)  # 0.02 s won back a second
        self.assertLess(view.trend, -0.9)

    def test_a_turn_counts_from_the_best_it_reached(self):
        bar = race.DeltaBar()
        feed(bar, 10, 2, lambda t: -0.2 - 0.1 * t)  # gaining, down to -0.4
        view = feed(bar, 12, 2, lambda t: -0.4 + 0.04)  # 0.04 s back from the best: still green
        self.assertEqual(view.trend, -1.0)
        view = feed(bar, 14, 1, lambda t: -0.4 + 0.06)  # 0.06 s back: red
        self.assertGreater(view.trend, 0.9)

    def test_a_short_wobble_does_not_turn_it(self):
        bar = race.DeltaBar()
        feed(bar, 10, 2, lambda t: -0.5)
        # 0.04 s lost and won back within 0.2 s: past DELTA_SWITCH only for a moment
        view = feed(bar, 12, 2, lambda t: -0.5 + (0.04 * min(t, 0.2 - t) / 0.1 if t < 0.2 else 0.0))
        self.assertEqual(view.trend, -1.0)

    def test_a_clear_loss_turns_it_red_with_a_fade(self):
        bar = race.DeltaBar()
        feed(bar, 10, 2, lambda t: -0.5)
        trends = [feed(bar, 12 + i / 20, 0, lambda t, i=i: -0.5 + 0.2 * i / 20).trend for i in range(1, 31)]
        self.assertEqual(trends[2], -1.0)  # not at once
        self.assertGreater(trends[-1], 0.9)  # red after 1.5 s
        self.assertTrue(any(-0.9 < t < 0.9 for t in trends))  # through the colours in between
        self.assertEqual(trends, sorted(trends))  # one way, no flicker

    def test_and_a_clear_gain_turns_it_back_green(self):
        bar = race.DeltaBar()
        feed(bar, 10, 2, lambda t: 0.5)
        view = feed(bar, 12, 1.5, lambda t: 0.5 - 0.2 * t)
        self.assertLess(view.trend, -0.9)


class DeltaBarTests(unittest.TestCase):
    def run_bar(self, *samples, laps=2):
        bar = race.DeltaBar()
        view = None
        for seconds, delta in samples:
            view = bar.update(Lapping(round(seconds * SEC), round(delta * SEC), laps))
        return view, bar

    def test_nothing_without_a_delta(self):
        self.assertIsNone(race.DeltaBar().update(Lapping(SEC, None)))

    def test_ahead_it_fills_right_with_a_minus(self):
        # Improving goes to the right, as in sim racing (the user, 2026-11-08).
        view, _bar = self.run_bar((10.0, -0.25))
        self.assertEqual((view.fill, view.text), (0.25, '\u22120.25'))

    def test_behind_it_fills_left_with_a_plus(self):
        view, _bar = self.run_bar((10.0, 0.5))
        self.assertEqual((view.fill, view.text), (-0.5, '+0.50'))

    def test_the_fill_and_the_number_glide(self):
        # Asked for by the user on 2026-11-11: a smooth bar rather than one that jumps; on
        # 2026-11-12 the number too, which jumped at each read (more so in replays).
        bar = race.DeltaBar()
        feed(bar, 10, 1, lambda t: 0.0)
        view = bar.update(Lapping(round(11.05 * SEC), round(-0.5 * SEC)))  # half a second ahead at once
        shown = float(view.text.replace('−', '-'))
        self.assertLess(shown, 0.0)
        self.assertGreater(shown, -0.5)  # the number on its way, not there at once
        self.assertGreater(view.fill, 0.0)
        self.assertLess(view.fill, 0.5)  # the bar on its way
        view = feed(bar, 11.1, 0.4, lambda t: -0.5)
        self.assertGreater(view.fill, 0.49)
        self.assertEqual(view.text, '−0.50')  # there about 0.4 s on

    def test_a_jumpy_delta_reads_calmly(self):
        bar = race.DeltaBar()
        jumpy = feed(bar, 10, 2, lambda t: -0.3 + (0.1 if round(t * 20) % 2 else -0.1))
        shown = float(jumpy.text.replace('−', '-'))
        self.assertAlmostEqual(shown, -0.3, delta=0.06)  # +-0.1 at each read: the number moves far less
        self.assertEqual(jumpy.trend, -1.0)  # and the colour stays: each jump is undone at the next read

    def test_a_steady_change_is_followed_closely(self):
        bar = race.DeltaBar()
        view = feed(bar, 10, 3, lambda t: -0.1 * t)  # gaining 0.1 s a second, read 20 times a second
        self.assertAlmostEqual(view.fill, 0.3, delta=0.01)  # under 0.1 s behind: 0.008 s of delta

    def test_a_new_lap_puts_the_fill_where_the_delta_is(self):
        bar = race.DeltaBar()
        feed(bar, 10, 1, lambda t: 0.5)
        view = bar.update(Lapping(11 * SEC, round(-0.2 * SEC), laps=3))
        self.assertEqual(view.fill, 0.2)

    def test_the_fill_stops_at_the_end(self):
        self.assertEqual(self.run_bar((10.0, 5.0))[0].fill, -1.0)
        self.assertEqual(self.run_bar((10.0, -5.0))[0].fill, 1.0)

    def test_gaining_on_a_positive_delta_goes_green(self):
        view, _bar = self.run_bar((10.0, 0.6), (10.5, 0.5), (11.0, 0.4))
        self.assertLess(view.trend, 0.0)
        self.assertEqual(view.text, '+0.40')

    def test_losing_on_a_negative_delta_goes_red(self):
        view, _bar = self.run_bar((10.0, -0.6), (10.5, -0.5), (11.0, -0.4))
        self.assertGreater(view.trend, 0.0)
        self.assertEqual(view.text, '\u22120.40')

    def test_the_colour_follows_the_trend_within_a_second_or_so(self):
        bar = race.DeltaBar()
        trend = 0.0
        for i in range(21):  # a second gaining 0.2 s
            trend = bar.update(Lapping(round((10 + i / 20) * SEC), round((0.5 - i / 100) * SEC))).trend
        self.assertLess(trend, 0.0)  # gaining
        for i in range(1, 31):  # then losing as fast, for 1.5 s
            trend = bar.update(Lapping(round((11 + i / 20) * SEC), round((0.3 + i / 100) * SEC))).trend
        self.assertGreater(trend, 0.0)  # losing

    def test_a_new_lap_starts_afresh(self):
        bar = race.DeltaBar()
        bar.update(Lapping(10 * SEC, 1 * SEC, laps=2))
        view = bar.update(Lapping(11 * SEC, -1 * SEC, laps=3))
        self.assertEqual(view.trend, -1.0)  # green for ahead: the 2 s jump is not the driver gaining
        self.assertEqual(bar._extreme, -1 * SEC)  # the turn counts from this lap's delta only

    def test_it_works_once_a_read(self):
        bar = race.DeltaBar()
        first = bar.update(Lapping(SEC, SEC))
        self.assertIs(bar.update(Lapping(SEC, SEC)), first)


class LeaderLapTests(unittest.TestCase):
    """The label at the end of the lap title as the leader crosses the line: its lap where it is ahead,
    or "Final lap", for LEADER_SHOWN, fading in and out (asked for by the user on 2026-11-13)."""

    CROSSED = 500_000  # race clock when the leader began its lap

    def driver(self, name, laps, began, local=False, finished=False):
        done = [lap(i * 1000) for i in range(laps)]
        return dataclasses.replace(
            player(name, [*done, (began, began + 100)], laps=laps, local=local, finished=finished)
        )

    def state(self, laps, leader_laps, seconds=1.0, to_finish=20, time_limit=0, others=(), me_began=100_000):
        players = (
            self.driver('Leader', leader_laps, self.CROSSED),
            self.driver('Me', laps, me_began, local=True),
            *others,
        )
        return race.LapState(
            clock=self.CROSSED + round(seconds * race.UNITS_PER_SECOND),
            time_limit=time_limit,
            laps_completed=laps,
            laps_to_finish=to_finish,
            lap_starts=[0],
            players=players,
        )

    @staticmethod
    def title(state):
        row = race.lap_title_row(state)
        return row.text + row.tail

    def test_a_lapped_driver_sees_the_leaders_lap_after_the_time_left(self):
        state = dataclasses.replace(self.state(8, 11), time_limit=self.CROSSED + 10_000 + 600_000)
        self.assertEqual(self.title(state), 'Lap 9/20  -  1:00 left · Leader 12')
        self.assertEqual(race.lap_title_row(state).text, 'Lap 9/20  -  1:00 left')  # stays put

    def test_left_out_on_the_leaders_lap(self):
        self.assertEqual(self.title(self.state(8, 8)), 'Lap 9/20')

    def test_for_six_seconds_fading_in_and_out(self):
        def shown(seconds):
            return race.lap_title_row(self.state(8, 11, seconds)).tail_color

        self.assertEqual(shown(0.0), 'text@0.00')
        self.assertEqual(shown(0.25), 'text@0.50')
        self.assertEqual(shown(3.0), 'text@1.00')
        self.assertEqual(shown(race.LEADER_SHOWN - 0.25), 'text@0.50')
        self.assertEqual(self.title(self.state(8, 11, race.LEADER_SHOWN + 0.1)), 'Lap 9/20')  # gone

    def test_final_lap_for_everyone(self):
        self.assertEqual(self.title(self.state(19, 19, me_began=self.CROSSED)), 'Lap 20/20 · Final lap')
        self.assertEqual(self.title(self.state(15, 19)), 'Lap 16/20 · Final lap')

    def test_final_lap_in_a_timed_race(self):
        # TSU's rule (the user's recordings, 2026-12-15): the lap a car is on as the time runs out is its last,
        # so it begins for everyone at that moment, whenever the leader crossed the line.
        limit = self.CROSSED + 300_000  # 30 s into the leader's lap
        for seconds, title in (
            (29.5, 'Lap 9  -  0:01 left'),
            (31.0, 'Lap 9  -  time is up · Final lap'),
            (37.0, 'Lap 9  -  time is up'),
        ):
            timed = self.state(8, 11, seconds, to_finish=0, time_limit=limit)
            self.assertEqual(self.title(timed), title)
        running = self.state(8, 11, to_finish=0, time_limit=self.CROSSED + 10_000 + 600_000)
        self.assertEqual(self.title(running), 'Lap 9  -  1:00 left · Leader 12')

    def test_when_the_final_lap_began(self):
        limit = self.CROSSED + 300_000
        self.assertIsNone(race.final_lap_began(self.state(8, 11)))
        self.assertEqual(race.final_lap_began(self.state(15, 19)), self.CROSSED)  # the leader on lap 20 of 20
        timed = self.state(8, 11, 31.0, time_limit=limit)  # lap 12 of 20, but the time is up
        self.assertEqual(race.final_lap_began(timed), limit)
        both = self.state(15, 19, 31.0, time_limit=limit)
        self.assertEqual(race.final_lap_began(both), self.CROSSED)  # the sooner
        # None in hotlapping, in an arena event (over as its time runs out) and in a race of one lap.
        for none in (
            dataclasses.replace(timed, hotlapping=True),
            dataclasses.replace(timed, on_a_track=False),
            self.state(0, 0, to_finish=1),
        ):
            self.assertIsNone(race.final_lap_began(none))
            self.assertFalse(race.on_final_lap(none))

    def test_on_the_final_lap_until_the_race_is_over(self):
        self.assertFalse(race.on_final_lap(self.state(8, 11)))
        self.assertTrue(race.on_final_lap(self.state(15, 19)))
        winner = dataclasses.replace(self.driver('Winner', 20, 400_000), finished=True)
        self.assertTrue(race.on_final_lap(self.state(15, 18, others=(winner,))))

    def test_no_label_once_the_winner_is_in(self):
        winner = dataclasses.replace(self.driver('Winner', 20, 400_000), finished=True)
        self.assertEqual(self.title(self.state(15, 19, others=(winner,))), 'Lap 16/20')

    def test_the_crossing_stays_as_others_follow(self):
        # Reported by the user on 2026-11-13: the label flickered as cars on the leader's lap took turns.
        follower = self.driver('Second', 11, self.CROSSED + 20_000)
        alone = race.lap_title_row(self.state(8, 11, 1.0)).tail_color
        followed = race.lap_title_row(self.state(8, 11, 1.0, others=(follower,))).tail_color
        self.assertEqual(alone, followed)

    def test_without_players(self):
        state = dataclasses.replace(self.state(8, 11), players=())
        self.assertEqual(self.title(state), 'Lap 9/20')


class SpeedUnitTests(unittest.TestCase):
    def test_mph(self):
        car = race.CarState(True, 0, 1, True, 0, 200 / 3.6)
        kmh, mph = race.car_sections(car)['speed'][0], race.car_sections(car, speed_unit='mph')['speed'][0]
        self.assertEqual((kmh.text, kmh.tail), ('200', ' km/h'))
        self.assertEqual((mph.text, mph.tail), ('124', ' mph'))


if __name__ == '__main__':
    unittest.main()


N = 4  # checkpoints per lap in these tests


class BlueFlagTests(unittest.TestCase):
    """The local player has done one lap and 3 of 4 checkpoints of the next; a car a lap
    ahead comes up behind them."""

    me = player('Me', [lap(0), lap(400_000, 10_000, 3)], local=True)  # 40.0, 41.0, 42.0 s

    def test_a_car_a_lap_ahead_close_behind_on_track(self):
        # Its last checkpoint is my second of this lap (41.0 s), which it passed at 42.2 s.
        fast = player('Fast', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 422_000)], laps=2)
        # theirs: 4 + 4 + 2 = 10 checkpoints, mine 4 + 3 = 7: 3 ahead, 1 behind on the track.
        self.assertAlmostEqual(race.blue_flag([self.me, fast], now=425_000), 1.2)

    def test_the_gap_grows_while_it_does_not_reach_my_next_checkpoint(self):
        fast = player('Fast', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 422_000)], laps=2)
        # I passed my third at 42.0 s; at 43.5 s it still has not: at least 1.5 s behind.
        self.assertAlmostEqual(race.blue_flag([self.me, fast], now=435_000), 1.5)
        self.assertIsNone(race.blue_flag([self.me, fast], now=445_000))  # over 2 s

    def test_at_my_checkpoint_it_has_not_passed_yet(self):
        fast = player('Fast', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 411_000, 421_000)], laps=2)
        self.assertAlmostEqual(race.blue_flag([self.me, fast], now=422_000), 0.1)

    def test_gone_once_it_passed(self):
        fast = player(
            'Fast', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 411_000, 421_000, 424_000)], laps=2
        )
        self.assertIsNone(race.blue_flag([self.me, fast], now=425_000))

    def test_a_car_on_the_same_lap_just_ahead_is_no_blue_flag(self):
        near = player('Near', [lap(0), lap(390_000, 10_000)])
        self.assertIsNone(race.blue_flag([self.me, near], now=430_000))

    def test_any_car_counts_and_the_nearest_wins(self):
        first = player('First', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 422_000)], laps=2)
        second = player('Second', [lap(0, 40_000), lap(160_000, 40_000), (404_000, 418_000)], laps=2)
        self.assertAlmostEqual(race.blue_flag([self.me, first, second], now=421_000), 0.8)

    def test_none_before_anyone_completed_a_lap_or_in_the_pits(self):
        start = player('Me', [lap(0, count=3)], local=True)
        other = player('Other', [lap(0, count=2)])
        self.assertIsNone(race.blue_flag([start, other], now=300_000))
        fast = player('Fast', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 422_000)], laps=2, in_pit=True)
        self.assertIsNone(race.blue_flag([self.me, fast], now=425_000))

    def test_opacity_from_faint_at_two_seconds_to_full_at_half_a_second(self):
        self.assertIsNone(race.blue_flag_opacity(None))
        self.assertIsNone(race.blue_flag_opacity(2.01))
        self.assertAlmostEqual(race.blue_flag_opacity(2.0), race.BLUE_FAINT)
        self.assertAlmostEqual(race.blue_flag_opacity(1.25), (race.BLUE_FAINT + 1) / 2)
        self.assertEqual(race.blue_flag_opacity(0.5), 1.0)
        self.assertEqual(race.blue_flag_opacity(0.0), 1.0)


class BlueFlagSectionTests(unittest.TestCase):
    def test_no_flag_in_a_ghosted_race(self):
        # The user (2026-12-20): ghosts drive through each other, so nobody is in the way.
        me = player('Me', [lap(0), lap(400_000, 10_000, 3)], local=True)
        fast = player('Fast', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 422_000)], laps=2)
        for ghosted in (False, True):
            state = race.LapState(
                clock=425_000,
                time_limit=0,
                laps_completed=1,
                laps_to_finish=5,
                lap_starts=(0, 400_000),
                players=(me, fast),
                ghosted=ghosted,
            )
            snapshot = race.Snapshot(status=race.RACING, state=state, read_at=10.0, moved_at=10.0)
            sections = race.race_sections(snapshot, 10.0)
            self.assertEqual(('blue' in sections, 'blueflag' in sections), (not ghosted, not ghosted))

    def test_race_sections_carry_the_opacity_only_while_a_car_comes(self):
        me = player('Me', [lap(0), lap(400_000, 10_000, 3)], local=True)
        fast = player('Fast', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 422_000)], laps=2)
        state = race.LapState(
            lap_starts=(0, 400_000),
            laps_completed=1,
            laps_to_finish=5,
            clock=425_000,
            time_limit=0,
            checkpoints=(),
            players=(me, fast),
        )
        snapshot = race.Snapshot(status=race.RACING, state=state, running=False, read_at=10.0, moved_at=10.0)
        sections = race.race_sections(snapshot, 10.5)
        self.assertAlmostEqual(sections['blue'], race.blue_flag_opacity(1.2))
        # A player's wish, 2026-12-15: the place of the car coming, its driver below it.
        self.assertEqual([row.text for row in sections['blueflag']], ['P1', 'Fast'])
        alone = race.Snapshot(
            status=race.RACING, state=dataclasses.replace(state, players=(me,)), moved_at=10.0
        )
        self.assertNotIn('blue', race.race_sections(alone, 10.5))
        self.assertNotIn('blueflag', race.race_sections(alone, 10.5))

    def test_the_nearest_car_is_the_one_named(self):
        me = BlueFlagTests.me
        first = player('First', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 422_000)], laps=2)
        second = player('Second', [lap(0, 40_000), lap(160_000, 40_000), (404_000, 418_000)], laps=2)
        seconds, lapper = race.lapping_car([me, first, second], now=421_000)
        self.assertAlmostEqual(seconds, race.blue_flag([me, first, second], now=421_000))
        self.assertIs(lapper, second)
        rows = race.blue_flag_rows(lapper, [first, second, me])
        self.assertEqual([row.text for row in rows], ['P2', 'Second'])
        self.assertEqual(race.lapping_car([me], now=421_000), (None, None))


class StandingsTests(unittest.TestCase):
    def test_a_swap_shows_only_once_it_lasted(self):
        a = player('A', [lap(0), lap(40_000, count=3)])
        b = player('B', [lap(0), lap(40_500, count=3)])
        swapped_b = player('B', [lap(0), lap(40_500, count=4)])  # B passed one more: ahead
        standings = race.Standings(hold=0.3)
        self.assertEqual([p.name for p in standings.order([a, b], 10.0)], ['A', 'B'])
        self.assertEqual([p.name for p in standings.order([a, swapped_b], 10.1)], ['A', 'B'])  # held
        self.assertEqual([p.name for p in standings.order([a, b], 10.2)], ['A', 'B'])  # swapped back
        self.assertEqual([p.name for p in standings.order([a, swapped_b], 10.3)], ['A', 'B'])
        self.assertEqual([p.name for p in standings.order([a, swapped_b], 10.5)], ['A', 'B'])
        shown = standings.order([a, swapped_b], 10.65)
        self.assertEqual([p.name for p in shown], ['B', 'A'])  # lasted 0.3 s
        self.assertIs(shown[0], swapped_b)  # the latest data, for live gaps

    def test_held_order_keeps_the_latest_data(self):
        a = player('A', [lap(0), lap(40_000, count=3)])
        b = player('B', [lap(0), lap(40_500, count=4)])
        standings = race.Standings()
        standings.order([a, player('B', [lap(0), lap(40_500, count=2)])], 0.0)
        held = standings.order([a, b], 0.1)
        self.assertEqual([p.name for p in held], ['A', 'B'])
        self.assertIs(held[1], b)

    def test_joining_players_show_at_once(self):
        a = player('A', [lap(0), lap(40_000, count=3)])
        c = player('C', [lap(0), lap(39_000, count=4)])
        standings = race.Standings()
        standings.order([a], 0.0)
        self.assertEqual([p.name for p in standings.order([a, c], 0.1)], ['C', 'A'])


def car(name, position, local=False, in_pit=False):
    return race.PlayerState(name, GERMANY, 1, (lap(0),), False, in_pit, local, position)


class RadarTests(unittest.TestCase):
    """The local car drives north (+z) at 40 a second; reads come every 0.05 s."""

    def drive(self, others_at, steps=4, speed=40.0, others_move=True):
        radar = race.Radar()
        view = None
        for step in range(steps):
            t = step * 0.05
            me = car('Me', (0.0, speed * t), local=True)
            others = [
                car(name, (x, z + (speed * t if others_move else 0.0))) for name, (x, z) in others_at.items()
            ]
            view = radar.update([me, *others], t)
        return view

    def test_nothing_without_a_car_close_behind(self):
        self.assertIsNone(self.drive({}))
        self.assertIsNone(self.drive({'Far': (0.0, -40.0)}))  # 1 s behind
        self.assertIsNone(self.drive({'Far ahead': (0.0, 40.0)}))  # 0.9 s ahead

    def test_a_car_close_ahead_counts_too(self):
        # 10 ahead: nose to tail 10 less a car length, at 40 a second.
        view = self.drive({'Ahead': (0.0, 10.0)})
        self.assertAlmostEqual(view.blips[0].seconds, (10 - race.CAR_LENGTH) / 40, places=3)
        self.assertGreater(view.opacity, 0.85)  # 0.15 s: close to full

    def test_faint_at_half_a_second_full_from_a_tenth(self):
        # Behind by 0.5 s: nose to tail 20 at 40 a second; centres are a car length more apart.
        half = self.drive({'Behind': (0.0, -(20.0 + race.CAR_LENGTH))})
        self.assertAlmostEqual(half.opacity, race.RADAR_FAINT, places=2)
        tenth = self.drive({'Behind': (0.0, -(4.0 + race.CAR_LENGTH))})
        self.assertAlmostEqual(tenth.opacity, 1.0)
        beside = self.drive({'Beside': (3.0, 0.0)})
        self.assertEqual(beside.opacity, 1.0)
        self.assertEqual(beside.blips[0].seconds, 0.0)

    def test_sides_and_directions(self):
        view = self.drive({'Right': (3.0, -1.0)})
        blip = view.blips[0]
        self.assertAlmostEqual(blip.side, 3.0)  # on the right: positive
        self.assertAlmostEqual(blip.ahead, -1.0)
        self.assertAlmostEqual(blip.angle, 0.0)  # same direction

    def test_the_gap_between_two_outlines(self):
        width, length = race.CAR_WIDTH, race.CAR_LENGTH
        self.assertAlmostEqual(race.radar_gap(length, 0.0, 0.0), 0.0)  # nose to tail
        self.assertAlmostEqual(race.radar_gap(0.0, width + 0.2, 0.0), 0.2)  # side by side
        self.assertAlmostEqual(
            race.radar_gap(0.0, width / 2 + length / 2, math.pi / 2), 0.0
        )  # across, at the side
        self.assertLess(race.radar_gap(1.0, 1.0, 0.3), 0.0)  # overlapping

    def test_exact_places_from_the_frames_and_contact(self):
        radar = race.Radar()
        for step in range(4):
            t = step * 0.05
            me, other = car('Me', (0.0, 40 * t), local=True), car('Side', (5.0, 40 * t))
            # TSU draws the other car right beside, touching: its rough position is 5 to the side.
            poses = {'Me': ((0.0, 40 * t), (0.0, 1.0)), 'Side': ((race.CAR_WIDTH, 40 * t), (0.0, 1.0))}
            view = radar.update([me, other], t, poses=poses)
        (blip,) = view.blips
        self.assertAlmostEqual(blip.side, race.CAR_WIDTH)
        self.assertTrue(blip.touching)
        apart = {'Me': ((0.0, 8.0), (0.0, 1.0)), 'Side': ((3.0, 8.0), (0.0, 1.0))}
        held = radar.update([car('Me', (0.0, 8.0), local=True), car('Side', (5.0, 8.0))], 0.2, poses=apart)
        self.assertTrue(held.blips[0].touching)  # shown a while, so a bump is seen
        later = 0.2 + race.CONTACT_HOLD + 0.05
        z = 40 * later
        apart = {'Me': ((0.0, z), (0.0, 1.0)), 'Side': ((3.0, z), (0.0, 1.0))}
        gone = radar.update([car('Me', (0.0, z), local=True), car('Side', (5.0, z))], later, poses=apart)
        self.assertFalse(gone.blips[0].touching)

    def test_no_contact_between_ghosts(self):
        radar = race.Radar()
        for step in range(4):
            t = step * 0.05
            poses = {'Me': ((0.0, 40 * t), (0.0, 1.0)), 'Side': ((race.CAR_WIDTH, 40 * t), (0.0, 1.0))}
            players = [car('Me', (0.0, 40 * t), local=True), car('Side', (race.CAR_WIDTH, 40 * t))]
            view = radar.update(players, t, poses=poses, ghosted=True)
        self.assertFalse(view.blips[0].touching)

    def test_no_contact_from_rough_places(self):
        view = self.drive({'Side': (race.CAR_WIDTH, 0.0)})  # touching, but carried on from TSU's positions
        self.assertFalse(view.blips[0].touching)

    def test_poses_only_from_a_fresh_frame(self):
        from turbohud.core import carnames

        read = carnames.NamesRead(
            (), (), (carnames.NamedCar('A', True, (1.0, 2.0, 3.0), (0.0, 1.0)),), at=10.0
        )
        self.assertEqual(race.poses_of(read, 10.1), {'A': ((1.0, 3.0), (0.0, 1.0))})
        self.assertIsNone(race.poses_of(read, 10.0 + carnames.STALE + 0.01))
        self.assertIsNone(race.poses_of(None, 10.0))

    def test_far_to_the_side_does_not_count(self):
        # Another part of the track next to this one, 15 to the side.
        self.assertIsNone(self.drive({'Other road': (15.0, -2.0)}))

    def test_standing_still_or_in_the_pits_shows_nothing(self):
        self.assertIsNone(self.drive({'Beside': (3.0, 0.0)}, speed=0.0))
        radar = race.Radar()
        for step in range(4):
            t = step * 0.05
            me = car('Me', (0.0, 40 * t), local=True)
            view = radar.update([me, car('Pit', (3.0, 40 * t), in_pit=True)], t)
        self.assertIsNone(view)

    def test_opacity_curve(self):
        self.assertIsNone(race.radar_opacity(None))
        self.assertIsNone(race.radar_opacity(0.51))
        self.assertAlmostEqual(race.radar_opacity(0.3), (race.RADAR_FAINT + 1) / 2)
        self.assertEqual(race.radar_opacity(0.05), 1.0)


def moving(name, position, velocity, local=False):
    return race.PlayerState(name, GERMANY, 1, (lap(0),), False, False, local, position, velocity, (0.0, 1.0))


class RadarArrowTests(unittest.TestCase):
    """A car past the radar's edge: a bigger, clearer arrow (asked for by the user on 2026-11-12)."""

    BOX = (0.0, 0.0, 200.0, 300.0)

    def test_an_arrow_points_the_cars_way_and_is_twice_a_car_wide_each_side(self):
        (tip, left, right), _opacity = race.radar_arrow(100, True, self.BOX, 10, None, 2.0)
        self.assertEqual(tip, (100, race.RADAR_ARROW_INSET))
        self.assertEqual((left, right), ((80, 23), (120, 23)))  # 20 px each side and long
        (tip, left, _right), _opacity = race.radar_arrow(100, False, self.BOX, 10, None, 2.0)
        self.assertEqual(tip, (100, 300 - race.RADAR_ARROW_INSET))
        self.assertLess(left[1], tip[1])  # behind: pointing down

    def test_never_too_small_nor_too_big_and_kept_inside(self):
        (_tip, left, right), _ = race.radar_arrow(100, True, self.BOX, 1, None, 2.0)
        self.assertEqual(right[0] - left[0], 2 * race.RADAR_ARROW_LEAST)
        (_tip, left, right), _ = race.radar_arrow(100, True, (0, 0, 80, 300), 30, None, 2.0)
        self.assertEqual(right[0] - left[0], 2 * 80 * race.RADAR_ARROW_MOST)  # a small radar
        (_tip, left, _right), _ = race.radar_arrow(-50, True, self.BOX, 10, None, 2.0)
        self.assertEqual(left[0], 0)  # far to the side: at the edge, wholly inside

    def test_fainter_further_off_but_never_faint(self):
        near = race.radar_arrow(100, True, self.BOX, 10, 0.0, 2.0)[1]
        far = race.radar_arrow(100, True, self.BOX, 10, 5.0, 2.0)[1]
        unknown = race.radar_arrow(100, True, self.BOX, 10, None, 2.0)[1]
        self.assertEqual(near, 1.0)
        self.assertEqual(far, 1.0 - race.RADAR_ARROW_FADE)
        self.assertEqual(unknown, far)
        self.assertGreaterEqual(far, 0.75)

    def test_only_cars_behind_get_an_arrow(self):
        # Asked for by the user on 2026-11-13: no arrows to the cars ahead.
        ahead = race.Blip(30.0, 0.0, 0.0, 1.0)
        behind = race.Blip(-30.0, 1.0, 0.0, 1.0)
        on_it = race.Blip(-10.0, 0.0, 0.0, 0.5)  # within reach: drawn as a car, no arrow
        view = race.RadarView(1.0, (ahead, behind, on_it), view=20.0)
        self.assertEqual(race.radar_edge_blips(view), (behind,))


class TeamTagTests(unittest.TestCase):
    """Team colours from clan tags in a race of one class (asked for by the user on 2026-12-12)."""

    def setUp(self):
        def tagged(name, tag, start, local=False):
            return dataclasses.replace(player(name, [lap(start)], local=local), tag=tag)

        self.cars = [
            tagged('Ada Example', 'abc', 0),
            tagged('Bo Sample', 'ABC', 1000, local=True),  # the same team in another case
            tagged('Cy Test', 'XYZ', 2000),  # nobody else has it
            tagged('Di Demo', '', 3000),
        ]

    def test_only_drivers_sharing_a_tag_have_a_colour(self):
        colors = race.team_colors(self.cars)
        ada, bo, cy, di = self.cars
        self.assertEqual(colors[id(ada)], colors[id(bo)])
        self.assertIn(colors[id(ada)], race.TEAM_COLOURS)
        self.assertNotIn(id(cy), colors)
        self.assertNotIn(id(di), colors)
        self.assertEqual(race.team_colors(self.cars, {id(ada): 'GT3'}), {})  # classes: their own colours

    def test_a_tag_keeps_its_colour_and_two_teams_differ(self):
        ada, bo, cy, di = self.cars
        first = race.team_colors([ada, bo])[id(ada)]
        more = [*self.cars, dataclasses.replace(di, tag='xyz')]
        colors = race.team_colors(more)
        self.assertEqual(colors[id(ada)], first)  # the same tag, the same colour, whoever else races
        self.assertNotEqual(colors[id(ada)], colors[id(cy)])

    def test_the_standings_and_nearby_cars_show_it(self):
        ada = self.cars[0]
        color = race.team_colors(self.cars)[id(ada)]
        rows = race.lap_times_rows(self.cars, self.cars, clan_tags=True, team_tags=True)
        named = {row.text.split('. ')[-1]: row for row in rows[1:]}
        self.assertEqual((named['Ada Example'].tag_color, named['Ada Example'].class_color), (color, color))
        self.assertEqual(named['Cy Test'].class_color, '')
        self.assertEqual(named['Cy Test'].tag_color, '')
        off = race.lap_times_rows(self.cars, self.cars, clan_tags=True)
        self.assertEqual({row.class_color for row in off}, {''})
        nearby = race.players_rows(self.cars, self.cars, 0, team_tags=True)
        coloured = [row for row in nearby if row.tag_color == color]
        self.assertEqual(len(coloured), 2)


BLUE_TEAM, RED_TEAM = race.team_tag(1), race.team_tag(2)


class TsuTeamTests(unittest.TestCase):
    """A team event: the drivers split into TSU's own teams, in TSU's colours, not by clan tags (the user, 2026-12-22,
    in a capture the flag replay)."""

    def setUp(self):
        def in_team(name, team, tag, start, local=False):
            return dataclasses.replace(player(name, [lap(start)], local=local), team=team, tag=tag)

        self.cars = [
            in_team('Ada Example', 2, 'abc', 0),  # Red leads
            in_team('Bo Sample', 1, 'abc', 1000, local=True),  # the same clan, the other team
            in_team('Cy Test', 2, '', 2000),
            in_team('Di Demo', 1, 'xyz', 3000),
        ]

    def test_the_teams_are_the_classes_in_tsus_colours(self):
        classes = race.car_classes(self.cars, ())
        self.assertEqual([classes[id(car)] for car in self.cars], [RED_TEAM, BLUE_TEAM, RED_TEAM, BLUE_TEAM])
        self.assertEqual(
            race.class_colors({BLUE_TEAM, RED_TEAM}), {BLUE_TEAM: '#007FFF', RED_TEAM: '#FF3716'}
        )
        self.assertEqual(race.team_colors(self.cars, classes), {})  # no clan colours over them
        alone = [dataclasses.replace(car, team=0) for car in self.cars]
        self.assertEqual(race.car_classes(alone, ()), {})  # no team event: as before

    def test_the_standings_are_split_by_team_in_tsus_order(self):
        rows = race.lap_times_rows(self.cars, self.cars, clan_tags=True, team_tags=True)
        named = [row for row in rows if any(car.name in row.text for car in self.cars)]
        names = [next(car.name for car in self.cars if car.name in row.text) for row in named]
        self.assertEqual(
            names, ['Bo Sample', 'Di Demo', 'Ada Example', 'Cy Test']
        )  # Blue first, though Red leads
        colours = {name: row.class_color for name, row in zip(names, named)}
        self.assertEqual(colours['Bo Sample'], '#007FFF')
        self.assertEqual(colours['Ada Example'], '#FF3716')
        bo = named[0]
        self.assertEqual((bo.tag, bo.tag_color), ('abc', '#007FFF'))  # the clan tag, in the team's colour
        self.assertEqual(named[3].tag, '')  # no clan tag: none
        self.assertEqual([row.rule for row in rows if row.rule], ['BLU', 'RED'])  # TSU's short names, no code

    def test_the_names_above_the_cars_and_the_radar_take_the_team(self):
        labels = race.name_labels(self.cars, team_tags=False)
        self.assertEqual(labels['Ada Example'], (1, '#FF3716'))
        self.assertEqual(labels['Di Demo'], (2, '#007FFF'))  # second in Blue
        classes = race.car_classes(self.cars, ())
        self.assertEqual(race.radar_class_colors(classes), {BLUE_TEAM: '#007FFF', RED_TEAM: '#FF3716'})

    def test_a_carried_flag_is_the_other_teams(self):
        ada, bo, cy, di = self.cars
        cars = [
            dataclasses.replace(ada, carrying_flag=True),
            dataclasses.replace(bo, carrying_flag=True),
            cy,
            di,
        ]
        self.assertEqual(race.carried_flags(cars), {'Ada Example': '#007FFF', 'Bo Sample': '#FF3716'})
        third = dataclasses.replace(di, team=3)  # three teams: whose flag is not known
        self.assertEqual(race.carried_flags([cars[0], bo, third])['Ada Example'], race.FLAG_OF_SOMEONE)
        self.assertEqual(race.carried_flags(self.cars), {})

    def test_the_points_column_in_a_team_battle(self):
        """In capture the flag the Standings' Points column has each driver's battle points (the user, 2026-12-22),
        under its heading, also outside a session; switched off, none."""
        cars = [
            dataclasses.replace(car, battle_points=points) for car, points in zip(self.cars, (7, 3, 0, 12))
        ]
        rows = race.lap_times_rows(cars, clock=90_000)
        self.assertEqual(rows[0].points, 'Pts')
        shown = {row.text.split()[-1]: row.points for row in rows if row.points and row.points != 'Pts'}
        self.assertEqual(sorted(shown.values()), ['0', '12', '3', '7'])
        self.assertFalse(
            any(row.points for row in race.lap_times_rows(self.cars, clock=90_000))
        )  # not a battle
        columns = tuple(column for column in race.LAP_COLUMNS if column != 'points')
        self.assertFalse(any(row.points for row in race.lap_times_rows(cars, clock=90_000, columns=columns)))

    def test_nearby_cars_puts_the_race_leader_on_top(self):
        classes = race.car_classes(self.cars, ())
        self.assertIs(race.class_leader(self.cars, classes, self.cars[1]), self.cars[0])

    def test_a_class_with_a_teams_short_name_stays_a_class(self):
        """GRN is Group N as well as TSU's Green team; in a normal race it is the class."""
        tags = ('GT3', 'GRN', 'GT3', 'GRN')
        cars = [
            dataclasses.replace(car, team=0, tag=tag, car=f'car {tag}') for car, tag in zip(self.cars, tags)
        ]
        classes = race.car_classes(cars, class_registry.CLASS_TAGS)
        self.assertEqual([classes[id(car)] for car in cars], list(tags))
        self.assertIs(
            race.class_leader(cars, classes, cars[3]), cars[1]
        )  # their class's leader, not the race's
        rows = race.lap_times_rows(cars, cars, class_tags=class_registry.CLASS_TAGS)
        self.assertEqual([row.rule for row in rows if row.rule], ['GT3', 'GRN'])


class RadarClassTests(unittest.TestCase):
    """Asked for by the user on 2026-11-11: in a multi-class race, cars of another class show on
    the radar in their class's colour."""

    def drive(self, me_tag, other_tag, classes_on=True):
        me = lambda t: dataclasses.replace(moving('Me', (0.0, 40.0 * t), (0.0, 40.0), local=True), tag=me_tag)
        other = lambda t: dataclasses.replace(
            moving('Other', (2.0, 40.0 * t - 6.0), (0.0, 40.0)), tag=other_tag
        )
        third = lambda t: dataclasses.replace(
            moving('Third', (40.0, 40.0 * t), (0.0, 40.0)), tag='GT3' if me_tag == 'LMP2' else 'LMP2'
        )
        radar = race.Radar()
        view = None
        for step in range(4):
            t = step * 0.05
            players = [me(t), other(t), third(t)]
            tags = ('LMP2', 'GT3') if classes_on else ()
            view = radar.update(players, t, None, race.car_classes(players, tags))
        return view

    def test_another_class_gets_its_colour_and_mine_none(self):
        colors = race.radar_class_colors({1: 'LMP2', 2: 'GT3', 3: race.OTHER_CLASS})
        self.assertEqual(colors, {'GT3': race.RADAR_CLASS_COLORS[0], 'LMP2': race.RADAR_CLASS_COLORS[1]})
        (blip,) = self.drive('LMP2', 'GT3').blips
        self.assertEqual(blip.class_color, colors['GT3'])
        (blip,) = self.drive('LMP2', 'LMP2').blips
        self.assertIsNone(blip.class_color)  # my own class: as before

    def test_no_colours_with_classes_off_or_in_a_one_class_race(self):
        (blip,) = self.drive('LMP2', 'GT3', classes_on=False).blips
        self.assertIsNone(blip.class_color)
        self.assertEqual(race.radar_class_colors({}), {})


class WarningTimeTests(unittest.TestCase):
    def test_the_blue_flag_can_show_earlier(self):
        self.assertIsNone(race.blue_flag_opacity(3.0))
        self.assertAlmostEqual(race.blue_flag_opacity(3.0, 3.0), race.BLUE_FAINT)
        self.assertIsNone(race.blue_flag_opacity(3.1, 3.0))
        self.assertEqual(race.blue_flag_opacity(0.5, 3.0), 1.0)

    def test_the_radar_can_show_earlier_and_later(self):
        self.assertIsNone(race.radar_opacity(1.0))
        self.assertAlmostEqual(race.radar_opacity(1.0, 1.0), race.RADAR_FAINT)
        self.assertIsNone(race.radar_opacity(0.3, 0.2))
        self.assertEqual(race.radar_opacity(0.05, 0.2), 1.0)

    def test_a_car_at_the_warning_time_counts_but_the_radar_never_zooms_out_too_far(self):
        # Asked for by the user on 2026-11-11: players found the cars too small.
        speed = 80.0
        me = ((0.0, 0.0), (0.0, 1.0))
        for within in (0.2, 0.5, 1.5, 3.0):
            self.assertLessEqual(race.radar_view(speed, within), race.RADAR_VIEW_MAX)
            self.assertGreaterEqual(race.radar_reach(speed, within), speed * within)
            behind = (0.0, -(speed * within + race.CAR_LENGTH) + 1.0)  # just within the warning time
            (blip,) = race.radar_blips(me, speed, [(behind, (0.0, 1.0))], within=within)
            self.assertLessEqual(blip.seconds, within)
        self.assertEqual(race.radar_view(10.0, 0.5), race.RADAR_VIEW)  # slow: as before

    def test_a_radar_tells_its_view_when_a_car_counts(self):
        def me(t):
            return moving('Me', (0.0, 40.0 * t), (0.0, 40.0), local=True)

        def other(t):
            return moving('Far', (2.0, 40.0 * t - 34.0), (0.0, 40.0))  # 0.75 s behind

        for within, shown in ((0.5, False), (1.0, True)):
            radar = race.Radar(within)
            view = None
            for step in range(4):
                t = step * 0.05
                view = radar.update([me(t), other(t)], t)
            with self.subTest(within=within):
                self.assertEqual(view is not None, shown)
                if shown:
                    self.assertEqual(view.within, 1.0)

    def test_cars_are_drawn_at_their_real_size_and_never_too_small(self):
        # Reported by the user on 2026-11-16: drawn 1.4 times as large, cars half a metre apart touched.
        self.assertEqual(race.RADAR_CAR_SCALE, 1.0)
        width, length = race.radar_car_size(7.9, 316)
        self.assertAlmostEqual(width, race.CAR_WIDTH * 7.9)
        self.assertAlmostEqual(length, race.CAR_LENGTH * 7.9)
        self.assertEqual(race.radar_car_size(0.5, 316)[0], 316 * race.RADAR_CAR_LEAST)

    def test_cars_side_by_side_with_room_do_not_touch_on_the_radar(self):
        per_unit = 10.0
        width, _length = race.radar_car_size(per_unit, 160)
        apart = (race.CAR_WIDTH + 0.5) * per_unit  # half a unit between them
        self.assertLess(width, apart)

    def test_zoom_in_on_the_cars_that_count(self):
        view = 24.0
        self.assertEqual(race.radar_zoom((), view), view)
        beside = race.Blip(0.5, 1.6, 0.0, 0.0)
        self.assertEqual(race.radar_zoom((beside,), view), race.RADAR_ZOOM_LEAST)  # never closer
        self.assertEqual(race.RADAR_ZOOM_LEAST, 3.5 * race.CAR_LENGTH)  # asked for by the user, 2026-11-21
        behind = race.Blip(-12.0, 0.0, 0.0, 0.2)
        self.assertAlmostEqual(
            race.radar_zoom((behind,), view), (12.0 + race.CAR_LENGTH / 2) * race.RADAR_ZOOM_ROOM
        )
        # The nearest one sets it: the car further behind goes past the edge, an arrow (2026-11-20).
        self.assertEqual(race.radar_zoom((beside, behind), view), race.RADAR_ZOOM_LEAST)
        self.assertLessEqual(race.radar_zoom((race.Blip(-20.0, 0.0, 0.0, 0.4),), view), view)
        # A car that does not count (far to the side) or past the view (an arrow) keeps it out.
        self.assertEqual(race.radar_zoom((race.Blip(-2.0, 9.0, 0.0, None),), view), view)
        self.assertEqual(race.radar_zoom((race.Blip(-30.0, 0.0, 0.0, 0.5),), view), view)

    def test_the_radar_zooms_in_gently_and_out_quickly(self):
        def me(t):
            return moving('Me', (0.0, 40.0 * t), (0.0, 40.0), local=True)

        def behind(t):
            return moving('Behind', (0.0, 40.0 * t - 14.0), (0.0, 40.0))

        def close(t):
            return moving('Close', (0.0, 40.0 * t - 8.0), (0.0, 40.0))

        radar = race.Radar()
        far = (14.0 + race.CAR_LENGTH / 2) * race.RADAR_ZOOM_ROOM
        near = (8.0 + race.CAR_LENGTH / 2) * race.RADAR_ZOOM_ROOM
        self.assertAlmostEqual(radar.update([me(0.0), behind(0.0)], 0.0).view, far)
        # A car comes up close: in on it, a step a read.
        views = [radar.update([me(t), behind(t), close(t)], t).view for t in (i * 0.05 for i in range(1, 80))]
        self.assertTrue(all(a > b for a, b in itertools.pairwise(views)))
        self.assertGreater(views[0], near + 2)
        self.assertAlmostEqual(views[-1], near, places=1)
        # It drops back: out to the one behind quickly, over a few reads, not in one snap.
        outs = [radar.update([me(t), behind(t)], t).view for t in (4.0, 4.05, 4.1, 4.15, 4.2, 4.25)]
        self.assertLess(outs[0], far - 1.0)
        self.assertTrue(all(a < b for a, b in itertools.pairwise(outs)))
        self.assertGreater(outs[-1], far - 0.5)

    def test_it_stays_on_the_closest_car_whatever_comes_and_goes_further_back(self):
        # It pumped, then snapped out again and again with cars spread around (reported by the user on
        # 2026-11-20): it stays on the car closest, the others arrows at the edge.
        def me(t):
            return moving('Me', (0.0, 40.0 * t), (0.0, 40.0), local=True)

        def beside(t):
            return moving('Beside', (1.8, 40.0 * t), (0.0, 40.0))

        def behind(t):
            return moving('Behind', (0.0, 40.0 * t - 18.0), (0.0, 40.0))

        radar = race.Radar()
        views = []
        for i in range(200):  # the car further back counts for a second, then not for three, over and over
            t = i * 0.05
            cars = [me(t), beside(t)] + ([behind(t)] if (i // 20) % 4 == 0 else [])
            view = radar.update(cars, t)
            views.append(view.view)
            if (i // 20) % 4 == 0:
                self.assertIn(-18.0, [round(b.ahead, 1) for b in race.radar_edge_blips(view)])  # an arrow
        self.assertAlmostEqual(min(views), max(views))  # steady
        self.assertAlmostEqual(views[0], race.RADAR_ZOOM_LEAST)


class RadarFlagTests(unittest.TestCase):
    """A car carrying a flag in capture the flag has it on the radar (the user, 2026-12-30)."""

    def test_only_the_carrier_has_it(self):
        me = moving('Me', (0.0, 0.0), (0.0, 40.0), local=True)
        cars = [me, moving('Ada', (3.0, 2.0), (0.0, 40.0)), moving('Bo', (-3.0, 2.0), (0.0, 40.0))]
        for flags, shown in (
            ({'Ada': '#007FFF'}, {'Ada': '#007FFF', 'Bo': ''}),
            (None, {'Ada': '', 'Bo': ''}),
        ):
            view = race.Radar().update(cars, 1.0, flags=flags)
            self.assertEqual({blip.name: blip.flag for blip in view.blips}, shown)


class RadarSteadyTests(unittest.TestCase):
    """As on a hosted online server: positions move on only every other read (0.1 s),
    reads come every 0.05 s, and the game gives each car's velocity and direction."""

    def test_no_blinking_when_positions_update_every_other_read(self):
        radar = race.Radar()
        shown = []
        for step in range(20):
            t = step * 0.05
            updated = (step // 2) * 0.1  # the time of the game's last position update
            me = moving('Me', (0.0, 40.0 * updated), (0.0, 40.0), local=True)
            behind = moving('Behind', (1.0, 40.0 * updated - 12.0), (0.0, 40.0))  # ~0.19 s behind
            view = radar.update([me, behind], t)
            shown.append(view is not None)
            if view is not None:
                blip = view.blips[0]
                self.assertAlmostEqual(blip.ahead, -12.0, delta=0.01)  # carried on together: steady
        self.assertTrue(all(shown[1:]))

    def test_it_stays_a_moment_and_fades_after_the_car_drops_back(self):
        radar = race.Radar()
        me = lambda t: moving('Me', (0.0, 40.0 * t), (0.0, 40.0), local=True)
        for step in range(3):
            t = step * 0.05
            view = radar.update([me(t), moving('Close', (3.0, 40.0 * t), (0.0, 40.0))], t)
        self.assertEqual(view.opacity, 1.0)
        gone = [
            radar.update([me(t), moving('Close', (3.0, 40.0 * t - 60), (0.0, 40.0))], t)
            for t in (0.2, 0.3, 0.4)
        ]
        self.assertTrue(all(v is not None for v in gone))  # held
        self.assertLess(gone[-1].opacity, gone[0].opacity)  # fading
        self.assertIsNone(radar.update([me(0.8), moving('Close', (3.0, 40.0 * 0.8 - 60), (0.0, 40.0))], 0.8))

    def test_a_car_beside_shows_at_once_at_full(self):
        radar = race.Radar()
        view = radar.update(
            [moving('Me', (0.0, 0.0), (0.0, 40.0), local=True), moving('B', (3.0, 0.0), (0.0, 40.0))], 0.0
        )
        self.assertEqual(view.opacity, 1.0)


class BlueFlagAfterPassingTests(unittest.TestCase):
    def test_a_lapper_just_ahead_at_the_same_checkpoint_is_no_flag(self):
        # Seen online: the leader, a lap ahead, drives just in front. Each time the local
        # player reaches the checkpoint it passed a moment before, both are exactly a lap
        # apart in count; it got there first, so it is past: no blue flag (it blinked).
        me = player('Me', [lap(0), lap(400_000, 10_000, 3)], local=True)  # last at 42.0 s
        leader = player('Leader', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 411_000, 419_500)], laps=2)
        self.assertIsNone(race.blue_flag([me, leader], now=422_000))

    def test_same_count_but_it_got_there_later_is_still_a_flag(self):
        me = player('Me', [lap(0), lap(400_000, 10_000, 3)], local=True)
        lapper = player('Lapper', [lap(0, 40_000), lap(160_000, 40_000), (405_000, 411_000, 421_000)], laps=2)
        self.assertAlmostEqual(race.blue_flag([me, lapper], now=421_500), 0.1)


class HealthRowTests(unittest.TestCase):
    def car(self, health):
        return race.CarState(False, 0, 0, False, 0, 30.0, health=health, downforce_from=0.9, slowed_from=0.75)

    def test_colours_follow_the_damage_effect(self):
        self.assertEqual(race.car_sections(self.car(0.99))['health'][0].text, 'Health 99%')
        self.assertEqual(race.car_sections(self.car(126 / 500))['health'][0].text, 'Health 26%')  # as in game
        self.assertEqual(race.car_sections(self.car(1.0))['health'][0].text, 'Health 100%')
        self.assertEqual(race.car_sections(self.car(0.0))['health'][0].text, 'Health 0%')
        self.assertEqual(race.car_sections(self.car(0.99))['health'][0].color, 'text')
        row = race.car_sections(self.car(0.85))['health'][0]
        self.assertEqual((row.color, row.tail), ('lift', '  less downforce'))
        row = race.car_sections(self.car(0.6))['health'][0]
        self.assertEqual((row.color, row.tail), ('behind', '  slowed'))


# A straight track of four lines, 10 apart along z (line i at z = 10 * i).
LINES = tuple(((-5.0, 10.0 * i), (5.0, 10.0 * i)) for i in range(4))


def driving(name, times, z, local=False):
    return race.PlayerState(name, GERMANY, 0, (tuple(times),), local=local, position=(0.0, z))


class LiveGapTests(unittest.TestCase):
    def test_live_between_checkpoints_like_the_delta(self):
        leader = driving('Leader', (0, 10_000, 20_000), z=25.0)  # passed lines 0-2 at 0, 1, 2 s
        me = driving('Me', (5_000, 15_000), z=15.0, local=True)  # halfway from line 1 to line 2
        # The leader was halfway (z = 15) at 1.5 s; the clock says 2.05 s: 0.55 s behind.
        self.assertEqual(race.gap(leader, me, clock=20_500, gates=LINES), ('time', -5_500))
        # It runs on with the clock and my place, not only at checkpoints.
        later = driving('Me', (5_000, 15_000), z=18.0, local=True)
        self.assertEqual(race.gap(leader, later, clock=21_000, gates=LINES), ('time', -3_000))

    def test_a_car_behind_is_live_too(self):
        me = driving('Me', (0, 10_000, 20_000), z=25.0, local=True)
        chaser = driving('Chaser', (5_000, 15_000), z=12.0)
        # I was at z = 12 at 1.2 s; the clock says 2.0 s: it is 0.8 s behind.
        self.assertEqual(race.gap(chaser, me, clock=20_000, gates=LINES), ('time', 8_000))

    def test_without_positions_the_gap_is_at_the_last_common_checkpoint(self):
        leader = race.PlayerState('Leader', GERMANY, 0, ((0, 10_000, 20_000),))
        me = race.PlayerState('Me', GERMANY, 0, ((5_000, 15_000),), local=True)
        self.assertEqual(race.gap(leader, me, clock=20_500, gates=LINES), ('time', -5_000))
        self.assertEqual(race.gap(leader, me), ('time', -5_000))

    def test_lines_written_together_do_not_jump(self):
        # Lines 1 and 2 at the same spot (same time for the leader): my place counts
        # against line 3, the next line with a time of its own.
        lines = (LINES[0], LINES[1], LINES[1], ((-5.0, 30.0), (5.0, 30.0)))
        leader = driving('Leader', (0, 10_000, 10_000, 30_000), z=35.0)
        me = driving('Me', (5_000, 15_000), z=20.0, local=True)  # passed line 1, not yet written 2
        self.assertEqual(race.gap(leader, me, clock=30_000, gates=lines), ('time', -10_000))


class LevelBarTests(unittest.TestCase):
    def test_fuel_tires_and_health_get_levels_with_colours(self):
        car = race.CarState(
            True,
            84_000,
            168_000,
            True,
            int(race.MAX_TIRE_WEAR * 0.9),
            30.0,
            fuel_per_lap=10_000,
            health=0.6,
            downforce_from=0.9,
            slowed_from=0.75,
        )
        levels = race.car_sections(car, laps_to_go=5)['levels']
        self.assertEqual(levels['fuel'], (0.5, 'ahead'))  # 8.4 laps left for 5 to go
        self.assertAlmostEqual(levels['tires'][0], 0.1)
        self.assertEqual(levels['tires'][1], 'behind')  # under 15 %
        self.assertEqual(levels['health'], (0.6, 'behind'))  # slowed

    def test_fuel_bar_is_red_when_it_will_not_last(self):
        car = race.CarState(True, 84_000, 168_000, False, 0, 30.0, fuel_per_lap=20_000)
        self.assertEqual(race.car_sections(car, laps_to_go=5)['levels']['fuel'], (0.5, 'behind'))

    def test_the_bar_sits_below_the_text_across_the_section(self):
        from turbohud.core import hud

        bar = hud.level_bar(300, 50, 1.0, 0.4, 'lift')
        self.assertEqual((bar.x, bar.y, bar.width, bar.height), (14, 43, 272, 8))
        self.assertEqual((bar.fill, bar.color), (0.4, 'lift'))
        fuel = next(s for s in hud.RACE_SECTIONS if s.name == 'fuel')
        plain = hud.base_size(hud.RACE_SECTIONS[0], 1.0, lambda t, size: len(t) * size)
        self.assertTrue(fuel.level and not hud.RACE_SECTIONS[0].level and plain)


class TwentyDriversTests(unittest.TestCase):
    def drivers(self, count):
        return [
            player(f'P{i}', [lap(0), lap(40_000 + i * 100, count=3)], local=(i == count - 1))
            for i in range(count)
        ]

    def test_twenty_drivers_are_all_in_the_lap_times(self):
        self.assertEqual(len(race.lap_times_rows(self.drivers(20))), 2 + 20)  # with the Leader row

    def test_more_show_the_leader_and_those_around_me(self):
        shown = race.shown_players(self.drivers(25), race.MAX_LAP_TIME_ROWS)
        self.assertEqual(len(shown), 20)
        self.assertEqual(shown[0][0], 1)
        self.assertEqual(shown[-1][0], 25)

    def test_the_section_has_room_for_as_many_as_it_shows(self):
        section = next(s for s in hud.RACE_SECTIONS if s.name == 'laptimes')
        self.assertEqual(len(section.samples[0]), 1 + race.MAX_LAP_TIME_ROWS)


def client_car(name, times, velocity, local=False):
    """A car as the game keeps it online as a client: no position, but a velocity."""
    return race.PlayerState(name, GERMANY, 0, (tuple(times),), local=local, velocity=velocity)


class DeadReckoningTests(unittest.TestCase):
    def test_from_the_last_line_on_by_the_velocity(self):
        reckoning = race.DeadReckoning()
        car = client_car('Me', (0, 10_000), (0.0, 10.0), local=True)  # passed line 1 (z = 10) at 1 s
        self.assertEqual(reckoning.position(car, LINES, clock=15_000), (0.0, 15.0))  # 0.5 s later
        self.assertEqual(reckoning.position(car, LINES, clock=17_500), (0.0, 17.5))  # runs on

    def test_the_next_line_starts_it_again(self):
        reckoning = race.DeadReckoning()
        reckoning.position(
            client_car('Me', (0, 10_000), (0.0, 30.0), local=True), LINES, clock=19_000
        )  # drifted on
        car = client_car('Me', (0, 10_000, 20_000), (0.0, 10.0), local=True)
        self.assertEqual(
            reckoning.position(car, LINES, clock=21_000), (0.0, 21.0)
        )  # from line 2, not the drift

    def test_anchors_move_from_off_road_line_middles_onto_the_road(self):
        # A round road (radius 100), its 8 checkpoint lines long and all off to the
        # outside: their middles lie 100 units off the road, as on some real tracks.
        import math

        lines, radius, lap_seconds = 8, 100.0, 30.0
        gates = tuple(
            (
                (radius * math.cos(2 * math.pi * k / lines), radius * math.sin(2 * math.pi * k / lines)),
                (
                    3 * radius * math.cos(2 * math.pi * k / lines),
                    3 * radius * math.sin(2 * math.pi * k / lines),
                ),
            )
            for k in range(lines)
        )
        speed = 2 * math.pi / lap_seconds  # radians a second

        def car_at(seconds):
            turn = speed * seconds
            passed = math.floor(turn / (2 * math.pi / lines)) + 1
            times = tuple(round(k * lap_seconds / lines * 10_000) for k in range(passed))
            laps = tuple(times[i : i + lines] for i in range(0, passed, lines))
            velocity = (-radius * speed * math.sin(turn), radius * speed * math.cos(turn))
            truth = (radius * math.cos(turn), radius * math.sin(turn))
            return race.PlayerState('Guess', GERMANY, len(laps) - 1, laps, velocity=velocity), truth

        reckoning = race.DeadReckoning()
        errors = []
        for step in range(round(3 * lap_seconds * 20)):  # three laps, 20 reads a second
            seconds = step / 20
            player, truth = car_at(seconds)
            position = reckoning.position(player, gates, round(seconds * 10_000))
            errors.append(math.dist(position, truth))
        first_line = errors[: round(lap_seconds / lines * 20)]
        self.assertGreater(min(first_line), 90)  # from the line's middle: far off the road
        third_lap = errors[round(2 * lap_seconds * 20) :]
        self.assertLess(max(third_lap), 3)  # on the road
        for index in range(lines):
            # Where a new car starts: near the road (it began 100 off), still settling.
            self.assertAlmostEqual(math.hypot(*reckoning.anchor(gates, index)), radius, delta=5)

    def test_filled_in_only_where_the_game_has_none_and_not_for_the_radar(self):
        reckoning = race.DeadReckoning()
        known = race.PlayerState(
            'Known', GERMANY, 0, ((0, 10_000),), position=(1.0, 12.0), velocity=(0.0, 10.0)
        )
        filled = reckoning.fill([known, client_car('Guess', (0, 10_000), (0.0, 10.0))], LINES, clock=12_000)
        self.assertEqual(filled[0].position, (1.0, 12.0))
        self.assertFalse(filled[0].estimated)
        self.assertEqual(filled[1].position, (0.0, 12.0))
        self.assertTrue(filled[1].estimated)
        me = race.PlayerState(
            'Me',
            GERMANY,
            0,
            ((0,),),
            local=True,
            position=(0.0, 0.0),
            velocity=(0.0, 40.0),
            estimated=True,
            forward=(0.0, 1.0),
        )
        self.assertIsNone(race.Radar().update([me, filled[1]], 0.0))

    def test_the_live_delta_runs_between_checkpoints_with_it(self):
        best = (0, 10_000, 20_000, 30_000)
        reckoning = race.DeadReckoning()
        me = client_car('Me', (40_000, 49_000), (0.0, 10.0), local=True)  # 1 s faster to line 1
        position = reckoning.position(me, LINES, clock=54_000)  # z = 15, halfway to line 2
        state = race.LapState(
            clock=54_000,
            time_limit=0,
            laps_completed=1,
            laps_to_finish=3,
            lap_starts=[0, 40_000],
            checkpoints=(best, (40_000, 49_000)),
            position=position,
            gates=LINES,
        )
        # The best lap was at z = 15 after 1.5 s; this lap after 1.4 s: 0.1 s ahead.
        self.assertEqual(state.delta_to_best, -1_000)


class SameStretchGapTests(unittest.TestCase):
    def test_both_between_the_same_checkpoints(self):
        # Both passed line 1 last; the leader at 1.0 s and now at z = 18, I at 1.4 s and
        # at z = 12. Clock 2.0 s: the leader went 8 of 10 in 1 s, so it was at z = 12
        # (a quarter of its way) at 1.25 s: 0.75 s ahead.
        leader = driving('Leader', (0, 10_000), z=18.0)
        me = driving('Me', (4_000, 14_000), z=12.0, local=True)
        self.assertEqual(race.gap(leader, me, clock=20_000, gates=LINES), ('time', -7_500))

    def test_no_live_gap_when_it_is_not_further_on(self):
        leader = driving('Leader', (0, 10_000), z=11.0)
        me = driving('Me', (4_000, 14_000), z=12.0, local=True)
        self.assertIsNone(race.live_gap(leader, me, 20_000, LINES))


class DraftTests(unittest.TestCase):
    def car(self, draft, loss):
        return race.CarState(False, 0, 0, False, 0, 40.0, draft=draft, draft_downforce_loss=loss)

    def test_meter_and_downforce_warning(self):
        sections = race.car_sections(self.car(0.727, 0.582))
        row = sections['draft'][0]
        self.assertEqual(
            (row.text, row.color, row.tail, row.tail_color),
            ('Draft 73%', 'draft', '  -58% downforce', 'lift'),
        )
        self.assertEqual(sections['levels']['draft'], (0.727, 'draft'))

    def test_out_of_the_draft(self):
        row = race.car_sections(self.car(0.0, 0.0))['draft'][0]
        self.assertEqual((row.text, row.color, row.tail), ('Draft 0%', 'text', ''))

    def test_no_section_without_drafting(self):
        self.assertNotIn('draft', race.car_sections(self.car(None, 0.0)))


SERVER_DRAFT = race.DraftSettings(0.10, 0.80, 30, 20)  # the online server's: 10 %, 80 %, reach 30, 20°


def heading_north(name, position, local=False, drag=None):
    return race.PlayerState(
        name,
        GERMANY,
        1,
        ((0, 10_000),),
        local=local,
        position=position,
        velocity=(0.0, 40.0),
        forward=(0.0, 1.0),
        draft_drag=drag,
    )


class DraftExtrasTests(unittest.TestCase):
    def test_a_car_close_behind_in_line_and_drafting_drafts_you(self):
        me = heading_north('Me', (0.0, 100.0), local=True)
        chaser = heading_north('Chaser', (1.0, 85.0), drag=0.95)  # 15 behind, half the effect
        self.assertEqual(race.drafted_by([me, chaser], SERVER_DRAFT), ('Chaser', 0.5000000000000004))

    def test_not_when_off_line_too_far_or_not_drafting(self):
        me = heading_north('Me', (0.0, 100.0), local=True)
        self.assertIsNone(race.drafted_by([me, heading_north('Side', (12.0, 88.0), drag=0.95)], SERVER_DRAFT))
        self.assertIsNone(race.drafted_by([me, heading_north('Far', (0.0, 50.0), drag=0.95)], SERVER_DRAFT))
        self.assertIsNone(race.drafted_by([me, heading_north('Free', (0.0, 90.0), drag=1.0)], SERVER_DRAFT))

    def test_rows_card_at_the_start_then_the_last_lap(self):
        car = race.CarState(False, 0, 0, False, 0, 40.0, draft=0.3, draft_last_lap=0.234)
        start = race.LapState(
            clock=50_000,
            time_limit=0,
            laps_completed=0,
            laps_to_finish=3,
            lap_starts=[0],
            car=car,
            draft=SERVER_DRAFT,
        )
        self.assertEqual(
            [r.text for r in race.draft_rows(start)], ['', 'Up to -10% drag, -80% downforce, 30 m, 20°']
        )
        later = dataclasses.replace(start, clock=900_000)
        self.assertEqual([r.text for r in race.draft_rows(later)], ['', 'Last lap 23% in a slipstream'])

    def test_always_two_rows_so_nothing_moves(self):
        # Who drafts you, as big as the meter (players missed it small), then the small line; an
        # empty row keeps its place, so the text and the bar below stay put (2026-11-15).
        state = race.LapState(
            clock=900_000, time_limit=0, laps_completed=1, laps_to_finish=3, lap_starts=[0, 800_000],
            draft=SERVER_DRAFT,
        )  # fmt: skip
        rows = race.draft_rows(state)
        self.assertEqual([(r.text, r.style) for r in rows], [('', 'medium'), ('', 'small')])

    def test_who_drafts_you_in_the_bigger_text_and_a_name_cut_to_fit(self):
        me = heading_north('Me', (0.0, 100.0), local=True)
        chaser = heading_north('Christopher Abernathy', (0.5, 92.0), drag=0.9)
        state = race.LapState(
            clock=900_000, time_limit=0, laps_completed=1, laps_to_finish=3, lap_starts=[0, 800_000],
            car=race.CarState(False, 0, 0, False, 0, 40.0, draft=0.0), draft=SERVER_DRAFT, players=(me, chaser),
        )  # fmt: skip
        giving = race.draft_rows(state)[0]
        self.assertEqual(giving.style, 'medium')
        self.assertTrue(giving.text.startswith('Christoph… drafts you '), giving.text)

    def test_the_slipstream_on_the_radar_can_be_turned_off(self):
        def view(cone):
            radar = race.Radar()
            radar.cone = cone
            shown = None
            for i in range(6):
                t = i * 0.05
                players = [car('Me', (0.0, 40 * t), local=True), car('Ahead', (0.0, 40 * t + 12))]
                shown = radar.update(players, t, SERVER_DRAFT)
            return shown

        self.assertIsNotNone(view(True).cone)
        off = view(False)
        self.assertIsNone(off.cone)
        self.assertEqual([blip.in_cone for blip in off.blips], [None])

    def test_the_radar_draws_the_slipstream_of_cars_ahead(self):
        # A car 12 ahead in line: its tail is 9.75 ahead, well within the reach of 30.
        blips = race.radar_blips(((0.0, 0.0), (0.0, 1.0)), 40.0, [((0.0, 12.0), (0.0, 1.0))], SERVER_DRAFT)
        self.assertTrue(blips[0].in_cone)
        aside = race.radar_blips(((0.0, 0.0), (0.0, 1.0)), 40.0, [((8.0, 12.0), (0.0, 1.0))], SERVER_DRAFT)
        self.assertFalse(aside[0].in_cone)  # 39° off its line
        behind = race.radar_blips(((0.0, 0.0), (0.0, 1.0)), 40.0, [((0.0, -12.0), (0.0, 1.0))], SERVER_DRAFT)
        self.assertIsNone(behind[0].in_cone)  # cars behind get no cone


class DraftTimeTests(unittest.TestCase):
    def test_time_in_a_slipstream_per_lap(self):
        reader = race.LapReader.__new__(race.LapReader)
        reader._draft_time, reader._draft_clock = {}, None
        car = lambda draft: race.CarState(False, 0, 0, False, 0, 40.0, draft=draft)
        state = lambda clock, draft, starts: race.LapState(
            clock=clock,
            time_limit=0,
            laps_completed=len(starts) - 1,
            laps_to_finish=3,
            lap_starts=starts,
            checkpoints=tuple((s,) for s in starts),
            car=car(draft),
        )
        self.assertIsNone(reader._count_draft(state(10_000, 0.5, [0])))
        for clock in range(15_000, 100_001, 5_000):  # in a slipstream from 1 to 10 s: 9 s of a 100 s lap
            reader._count_draft(state(clock, 0.5, [0]))
        self.assertAlmostEqual(reader._count_draft(state(1_000_000, 0.0, [0, 1_000_000])), 0.09)


class DraftedColourTests(unittest.TestCase):
    def test_blend(self):
        from turbohud.core.hud import blend

        middle = blend('#5ec8ff', '#ff3b3b', 0.5)
        self.assertGreater(max(int(middle[i : i + 2], 16) for i in (1, 3, 5)), 220)  # bright, not grey
        self.assertEqual(blend('#5ec8ff', '#ff3b3b', 0.0), '#5ec8ff')
        self.assertEqual(blend('#5ec8ff', '#ff3b3b', 1.0), '#ff3b3b')
        self.assertEqual(blend('#5ec8ff', '#ff3b3b', 2.0), '#ff3b3b')  # kept within the two

    def test_the_closer_the_redder(self):
        me = heading_north('Me', (0.0, 100.0), local=True)
        car = race.CarState(False, 0, 0, False, 0, 40.0, draft=0.0)

        def colour(drag):
            chaser = heading_north('Chaser', (0.5, 90.0), drag=drag)
            state = race.LapState(
                clock=900_000,
                time_limit=0,
                laps_completed=1,
                laps_to_finish=3,
                lap_starts=[0, 800_000],
                car=car,
                draft=SERVER_DRAFT,
                players=(me, chaser),
            )
            return race.draft_rows(state)[0].color  # who drafts you: the first row

        weak, strong = colour(0.99), colour(0.905)  # 10 % and 95 % of the slipstream
        red = lambda c: int(c[1:3], 16) - int(c[5:7], 16)  # red over blue
        self.assertLess(red(weak), 0)  # still bluish
        self.assertGreater(red(strong), 150)  # nearly red


class LapTimesTests(unittest.TestCase):
    def test_finished_laps_and_the_running_one(self):
        # Laps start at 0, 40_000 and 78_000: two laps done (4.0 s and 3.8 s), a third running.
        p = player('P', [lap(0), lap(40_000), lap(78_000, count=2)], laps=2)
        self.assertEqual(race.player_lap_times(p), [40_000, 38_000])
        self.assertEqual(race.player_current_lap(p, 90_000), 12_000)

    def test_missed_start_lines_and_finished_players(self):
        p = player('P', [lap(0), (race.NO_CHECKPOINT, 50_000), lap(80_000, count=1)], laps=2)
        self.assertEqual(race.player_lap_times(p), [])
        done = player('Done', [lap(0), lap(40_000)], laps=1, finished=True)
        self.assertIsNone(race.player_current_lap(done, 60_000))
        self.assertIsNone(race.player_current_lap(player('Grid', []), 1_000))

    def test_rows_show_best_and_last_lap_in_race_order(self):
        me = player('Me', [lap(0), lap(42_000), lap(80_000, count=2)], laps=2, local=True)
        ahead = player('Ahead', [lap(0), lap(39_000), lap(78_000, count=3)], laps=2)
        # A 3-lap race: Done is in (laps of 3.0, 3.0 and 2.9 s); the others are on their last lap.
        done = player('Done', [lap(0), lap(30_000), lap(60_000), lap(89_000, count=1)], laps=3, finished=True)
        fresh = player('Fresh', [lap(0, count=2)], laps=0)
        rows = race.lap_times_rows([me, fresh, ahead, done], clock=90_000)
        self.assertEqual((rows[0].text, rows[0].middle, rows[0].right), ('Driver', 'Best', 'Last'))
        self.assertEqual([r.text for r in rows[2:]], ['1. Done', '2. Ahead', '3. Me', '4. Fresh'])
        self.assertEqual([r.middle for r in rows[2:]], ['0:02.900', '0:03.900', '0:03.800', '-'])
        # The last lap, not the running one (asked for by the user on 2026-11-12).
        self.assertEqual([r.right for r in rows[2:]], ['0:02.900', '0:03.900', '0:03.800', '-'])
        # The race's fastest lap is purple, as in F1; my name in the accent colour.
        self.assertEqual(
            [r.middle_color for r in rows[2:]], [race.SESSION_BEST_COLOR, 'text', 'text', 'text']
        )
        self.assertEqual(rows[4].color, 'accent')

    def last_colours(self, *players):
        rows = race.lap_times_rows(list(players), clock=200_000)
        return {row.text.split('. ')[1]: row.right_color for row in rows[1:]}

    def test_the_last_lap_purple_green_or_yellow(self):
        # Asked for by the user on 2026-12-04: purple the race's fastest, green one's own best, else
        # yellow (the accent); white before the first lap.
        fast = player('Fast', [lap(0), lap(40_000), lap(78_000, count=1)], laps=2)  # 4.0, then 3.8 s
        best = player('Best', [lap(0), lap(42_000), lap(81_000, count=1)], laps=2)  # 4.2, then 3.9 s
        slow = player('Slow', [lap(0), lap(39_000), lap(80_000, count=1)], laps=2)  # 3.9, then 4.1 s
        fresh = player('Fresh', [lap(0, count=2)], laps=0)
        self.assertEqual(
            self.last_colours(fast, best, slow, fresh),
            {
                'Fast': race.SESSION_BEST_COLOR,
                'Best': race.PERSONAL_BEST_COLOR,
                'Slow': 'accent',
                'Fresh': 'text',
            },
        )

    def test_a_purple_last_lap_turns_green_once_someone_is_faster(self):
        first = player('First', [lap(0), lap(40_000, count=1)], laps=1)
        self.assertEqual(self.last_colours(first), {'First': race.SESSION_BEST_COLOR})  # alone: purple
        faster = player('Faster', [lap(0), lap(39_000, count=1)], laps=1)
        self.assertEqual(
            self.last_colours(first, faster),
            {'Faster': race.SESSION_BEST_COLOR, 'First': race.PERSONAL_BEST_COLOR},
        )

    def test_a_lap_as_fast_as_ones_best_is_no_improvement(self):
        same = player('Same', [lap(0), lap(40_000), lap(80_000, count=1)], laps=2)
        other = player('Other', [lap(0), lap(39_000, count=1)], laps=1)
        self.assertEqual(self.last_colours(same, other)['Same'], 'accent')

    def fastest_names(self, **options):
        me = player('Me', [lap(0), lap(42_000), lap(80_000, count=2)], laps=2, local=True)
        ahead = player('Ahead', [lap(0), lap(39_000), lap(78_000, count=3)], laps=2)
        rows = race.lap_times_rows([me, ahead], clock=90_000, **options)
        return {row.text: row.color for row in rows[1:]}

    def test_watching_without_best_the_fastest_drivers_name_is_purple(self):
        columns = tuple(c for c in race.LAP_COLUMNS if c != 'best')
        names = self.fastest_names(columns=columns, watching=True)
        # Me has the fastest lap (3.8 s): purple, over the accent of the driver followed.
        self.assertEqual(names, {'Leader': 'accent', '1. Ahead': 'text', '2. Me': race.SESSION_BEST_COLOR})

    def test_the_gap_is_never_purple(self):
        # Asked for by the user on 2026-12-04: the purple is the name's and the lap's, not the gap's.
        me = player('Me', [lap(0), lap(42_000), lap(80_000, count=2)], laps=2, local=True)
        ahead = player('Ahead', [lap(0), lap(39_000), lap(78_000, count=3)], laps=2)
        for columns in (('gap', 'current'), race.LAP_COLUMNS):
            rows = race.lap_times_rows([me, ahead], clock=90_000, columns=columns, watching=True)
            gaps = {row.text: row.lead_color for row in rows[1:]}
            self.assertEqual(
                gaps, {'Leader': 'accent', '1. Ahead': 'text', '2. Me': 'accent'}
            )  # yours in the accent, as before

    def test_the_fastest_name_only_while_watching_and_without_best(self):
        columns = tuple(c for c in race.LAP_COLUMNS if c != 'best')
        self.assertEqual(self.fastest_names(columns=columns)['2. Me'], 'accent')  # driving
        self.assertEqual(self.fastest_names(watching=True)['2. Me'], 'accent')  # Best shows it

    def test_in_the_pits_too(self):
        me = player('Me', [lap(0), lap(38_000), lap(80_000, count=2)], laps=2)
        me = race.dataclasses.replace(me, in_pit=True, pit_seconds=3.0)
        rows = race.lap_times_rows([me], clock=90_000, columns=('flag',), watching=True)
        self.assertEqual(rows[1].color, race.SESSION_BEST_COLOR)  # still the fastest lap's holder

    def test_at_most_the_most_drivers_it_shows(self):
        players = [
            player(f'P{i}', [lap(0), lap(40_000 + i * 100, count=3)], local=(i == 18)) for i in range(25)
        ]
        rows = race.lap_times_rows(players, clock=50_000)
        self.assertEqual(len(rows), 2 + race.MAX_LAP_TIME_ROWS)
        self.assertEqual(rows[2].text, race.numbered(1, 'P0', 25))  # lined up to 25
        self.assertIn('19. P18', [r.text for r in rows])


class ClanTagColumnTests(unittest.TestCase):
    """Asked for by the user on 2026-11-11: clan tags in a column of their own, outside a
    multi-class race."""

    def driver(self, name, tag, start):
        return dataclasses.replace(player(name, [lap(start), lap(start + 40_000, count=1)], laps=1), tag=tag)

    def test_tags_show_cut_to_five_and_not_without_the_option(self):
        drivers = [self.driver('A', 'FTR', 0), self.driver('B', '', 100), self.driver('C', 'TOOLONGTAG', 200)]
        rows = race.lap_times_rows(drivers, clock=50_000, clan_tags=True)
        self.assertEqual([r.tag for r in rows[1:]], ['FTR', '', 'TOOLO'])
        rows = race.lap_times_rows(drivers, clock=50_000)
        self.assertEqual([r.tag for r in rows[1:]], ['', '', ''])

    def test_in_a_multi_class_race_the_column_shows_the_classes_in_colour(self):
        # Since 2026-11-12 (before, the column was empty there): see test_class_registry.
        drivers = [self.driver('A', 'GT3', 0), self.driver('B', 'LMP', 100), self.driver('C', 'FTR', 200)]
        rows = race.lap_times_rows(drivers, clock=50_000, class_tags=('GT3', 'LMP'), clan_tags=True)
        self.assertEqual(
            [(r.tag, r.tag_color) for r in rows[1:]], [('LMP', '#805AD5'), ('GT3', '#2586CC'), ('FTR', '')]
        )  # the classes in the class list's order: LMP before GT3 (2026-11-12)
        rows = race.lap_times_rows(drivers, clock=50_000, class_tags=('GT3', 'LMP'))  # clan tags off
        self.assertEqual([r.tag for r in rows[1:]], ['LMP', 'GT3', ''])
        rows = race.lap_times_rows(drivers, clock=50_000, class_tags=(), clan_tags=True)  # classes off
        self.assertEqual([(r.tag, r.tag_color) for r in rows[1:]], [('GT3', ''), ('LMP', ''), ('FTR', '')])


class ClassTests(unittest.TestCase):
    """A multi-class race (asked for by the user on 2026-11-11): classes from the clan tags."""

    TAGS = ('LMP', 'GT3', 'GT4')

    def driver(self, name, tag, best, start=0, local=False):
        """Two laps done: the first `best` long, the second a second slower."""
        laps = [lap(start), lap(start + best, step=best // 4), lap(start + 2 * best + 1000, count=1)]
        return dataclasses.replace(player(name, laps, laps=2, local=local), tag=tag)

    def test_two_classes_are_needed_and_other_tags_are_no_class(self):
        one = [self.driver('A', 'LMP', 60_000), self.driver('B', 'FTR', 61_000)]
        self.assertEqual(race.car_classes(one, self.TAGS), {})
        two = [*one, self.driver('C', '[gt3]', 70_000)]
        classes = race.car_classes(two, self.TAGS)
        self.assertEqual(sorted(classes.values()), ['GT3', 'LMP', race.OTHER_CLASS])
        self.assertEqual(race.car_classes(two, ()), {})  # turned off

    def test_a_driver_without_a_tag_takes_the_class_of_its_car(self):
        def driver(name, tag, car):
            return dataclasses.replace(self.driver(name, tag, 60_000), car=car)

        drivers = [
            driver('Gt tagged', 'GT3', 'Porsche GT3'),
            driver('Gt untagged', '', 'Porsche GT3'),
            driver('Team tag', 'FTR', 'Porsche GT3'),  # a tag that is no class: the car's
            driver('Proto', 'LMP', 'Ligier JS320'),
            driver('Proto untagged', '', 'Ligier JS320'),
            driver('Says GT3', 'GT3', 'Ligier JS320'),  # the tag goes first
            driver('Unknown car', '', 'Tatuus'),  # no tagged driver in it
            driver('No car read', '', ''),
        ]
        classes = race.car_classes(drivers, self.TAGS)
        self.assertEqual(
            [classes[id(d)] for d in drivers],
            ['GT3', 'GT3', 'GT3', 'LMP', 'LMP', 'GT3', race.OTHER_CLASS, race.OTHER_CLASS],
        )
        # Most of the tagged drivers in a car name its class; a tie: the one seen first.
        other = driver('E', 'GT4', 'Y')  # another car, so the race is not all one car
        mixed = [
            driver('A', 'LMP', 'X'),
            driver('B', 'GT3', 'X'),
            driver('C', 'GT3', 'X'),
            driver('D', '', 'X'),
            other,
        ]
        self.assertEqual(race.car_classes(mixed, self.TAGS)[id(mixed[3])], 'GT3')
        tie = [driver('A', 'LMP', 'X'), driver('B', 'GT3', 'X'), driver('D', '', 'X'), other]
        self.assertEqual(race.car_classes(tie, self.TAGS)[id(tie[2])], 'LMP')
        one_class = [
            driver('A', 'GT3', 'X'),
            driver('B', '', 'X'),
            driver('C', '', 'Y'),
            driver('D', 'FTR', 'Y'),
        ]
        self.assertEqual(race.car_classes(one_class, self.TAGS), {})  # one class, many cars: as before
        rows = race.lap_times_rows(one_class, clock=2_000_000, class_tags=self.TAGS)
        self.assertEqual([row.rule for row in rows], [''] * len(rows))
        untagged = [driver('A', '', 'X'), driver('B', '', 'Y')]
        self.assertEqual(race.car_classes(untagged, self.TAGS), {})  # no tags: no classes

    def test_class_tags_in_one_car_for_all_are_no_classes(self):
        # Reported by the user on 2026-11-13: LMP and GT4 tags, every car the same, split in two.
        def driver(name, tag, car):
            return dataclasses.replace(self.driver(name, tag, 60_000), car=car)

        same = [
            driver('A', 'LMP', 'X'),
            driver('B', 'GT4', 'X'),
            driver('C', 'LMP', 'X'),
            driver('D', '', 'X'),
        ]
        self.assertEqual(race.car_classes(same, self.TAGS), {})
        rows = race.lap_times_rows(same, clock=2_000_000, class_tags=self.TAGS)
        self.assertEqual([row.rule for row in rows], [''] * len(rows))  # no class lines
        two_cars = [driver('A', 'LMP', 'X'), driver('B', 'GT4', 'Y')]
        self.assertEqual(sorted(race.car_classes(two_cars, self.TAGS).values()), ['GT4', 'LMP'])
        unread = [driver('A', 'LMP', 'X'), driver('B', 'GT4', '')]  # a car not read: by the tags, as before
        self.assertEqual(sorted(race.car_classes(unread, self.TAGS).values()), ['GT4', 'LMP'])

    def test_by_class_with_places_in_each_its_fastest_lap_purple(self):
        drivers = [
            self.driver('Proto', 'LMP', 600_000),
            self.driver('Gt fast', 'GT3', 700_000, start=10),
            self.driver('Me', 'FTR', 650_000, start=20, local=True),
            self.driver('Proto 2', 'LMP', 610_000, start=30),
            self.driver('Gt slow', 'GT3', 720_000, start=40),
        ]
        rows = race.lap_times_rows(drivers, clock=2_000_000, class_tags=self.TAGS)
        self.assertEqual(
            [(row.text, row.rule) for row in rows[2:]],
            [
                ('1. Proto', 'LMP'),
                ('2. Proto 2', ''),
                ('1. Gt fast', 'GT3'),
                ('2. Gt slow', ''),
                ('1. Me', race.OTHER_CLASS),  # no class tag: last
            ],
        )
        purple = [row.text for row in rows[2:] if row.middle_color == race.SESSION_BEST_COLOR]
        self.assertEqual(purple, ['1. Proto', '1. Gt fast', '1. Me'])
        plain = race.lap_times_rows(drivers, clock=2_000_000)
        self.assertEqual([row.rule for row in plain], [''] * len(plain))  # no classes: as before
        self.assertEqual([row.text for row in plain[2:5]], ['1. Proto', '2. Proto 2', '3. Me'])  # overall

    def test_the_rule_is_kept_on_the_laid_out_line(self):
        from turbohud.core.hud import hud_lines

        rows = race.lap_times_rows(
            [self.driver('Proto', 'LMP', 600_000), self.driver('Gt', 'GT3', 700_000, start=10)],
            clock=2_000_000,
            class_tags=self.TAGS,
        )
        self.assertEqual([line.rule for line in hud_lines(rows)], ['', 'LMP', 'GT3'])


class ShortcutTests(unittest.TestCase):
    """TSU's shortcut slowdown (asked for by the user on 2026-11-11): the player's own as an
    orange box counting down, every driver's as CUT in the lap times."""

    def state(self, seconds, *players, length=3.0):
        return race.LapState(
            clock=round(seconds * race.UNITS_PER_SECOND),
            time_limit=0,
            laps_completed=1,
            laps_to_finish=5,
            lap_starts=[0, 0],
            players=tuple(players),
            shortcut_seconds=length,
        )

    def driver(self, name, shortcut, local=False):
        laps = [lap(0), lap(40_000, count=2)]
        return dataclasses.replace(player(name, laps, laps=1, local=local), shortcut=shortcut)

    def test_counts_down_from_when_it_began(self):
        penalties = race.ShortcutPenalties()
        me, other = self.driver('Me', True, local=True), self.driver('Other', False)
        self.assertEqual(penalties.left(self.state(10.0, me, other)), {'Me': 3.0})
        self.assertEqual(penalties.left(self.state(11.5, me, other)), {'Me': 1.5})
        self.assertEqual(penalties.left(self.state(14.0, me, other)), {'Me': 0.0})  # not below 0
        free = self.driver('Me', False, local=True)
        self.assertEqual(penalties.left(self.state(15.0, free, other)), {})
        self.assertEqual(penalties.left(self.state(20.0, me, other)), {'Me': 3.0})  # a new one
        unknown = race.ShortcutPenalties().left(self.state(10.0, me, length=0.0))
        self.assertEqual(unknown, {'Me': None})

    def test_the_players_own_box_and_cut_in_the_lap_times(self):
        me, other = self.driver('Me', False, local=True), self.driver('Other', True)
        state = self.state(10.0, me, other)
        self.assertEqual(race.shortcut_rows(state, {'Other': 2.0}), [])  # not the player's
        rows = race.shortcut_rows(state, {'Me': 2.44})
        self.assertEqual(rows[0].text, 'SHORTCUT  2.4 s')
        self.assertTrue(rows[0].centred)
        self.assertEqual(race.shortcut_rows(state, {'Me': None})[0].text, 'SHORTCUT')
        # Its bar: the share of the penalty left (asked for by the user on 2026-12-08); none without the seconds.
        share, colour = rows[0].level
        self.assertAlmostEqual(share, 2.44 / state.shortcut_seconds)
        self.assertEqual(colour, race.SHORTCUT_TEXT)
        self.assertEqual(race.shortcut_rows(state, {'Me': None})[0].level, ())
        self.assertEqual(race.shortcut_rows(state, {}, {'Me'})[0].level, ())  # a jump start: no seconds
        table = race.lap_times_rows([me, other], clock=60_000, cuts={'Other': 2.44})
        cut = next(row for row in table if 'Other' in row.text)
        self.assertEqual((cut.right, cut.right_color), ('CUT 2.4s', race.SHORTCUT_COLOR))
        plain = next(row for row in table if 'Me' in row.text)
        self.assertNotIn('CUT', plain.right)


class JumpStartTests(ShortcutTests):
    """TSU's false-start penalty (asked for by the user on 2026-11-11): JUMP START."""

    def jumper(self, name, on, local=False):
        return dataclasses.replace(self.driver(name, False, local=local), jump_start=on)

    def test_shown_while_tsu_flags_it_then_a_second_and_a_half_more(self):
        # The user (2026-11-11): while the throttle is held on the red lights, then 1.5 s.
        penalties = race.ShortcutPenalties()
        me = self.jumper('Me', True, local=True)
        for seconds in (5.0, 7.0, 9.2):  # held for seconds: shown all along
            self.assertEqual(penalties.jump_starts(self.state(seconds, me)), {'Me'})
        later = self.jumper('Me', False, local=True)
        self.assertEqual(penalties.jump_starts(self.state(10.6, later)), {'Me'})
        self.assertEqual(penalties.jump_starts(self.state(10.8, later)), frozenset())

    def test_the_box_says_jump_start_and_the_lap_times_jump(self):
        me, other = self.jumper('Me', True, local=True), self.jumper('Other', True)
        state = self.state(9.2, me, other)
        self.assertEqual(race.shortcut_rows(state, {}, {'Me'})[0].text, 'JUMP START')
        self.assertEqual(race.shortcut_rows(state, {}, {'Other'}), [])
        self.assertEqual(race.shortcut_rows(state, {'Me': 2.0}, {'Me'})[0].text, 'SHORTCUT  2.0 s')  # first
        table = race.lap_times_rows([me, other], clock=60_000, jumped={'Other'})
        row = next(r for r in table if 'Other' in r.text)
        self.assertEqual((row.right, row.right_color), ('JUMP', race.SHORTCUT_COLOR))


class OverallPlaceTests(unittest.TestCase):
    """The overall place beside the class place in a multi-class lap times list (asked for
    by the user on 2026-11-13)."""

    TAGS = ('LMP', 'GT3')

    def driver(self, name, tag, start, car):
        laps = [lap(start), lap(start + 60_000, step=15_000), lap(start + 121_000, count=1)]
        return dataclasses.replace(player(name, laps, laps=2), tag=tag, car=car)

    def test_each_driver_has_its_overall_place(self):
        # Race order: GT3 leads, then LMP, GT3, LMP; grouped LMP first, numbered in the class.
        order = [
            self.driver('Gt one', 'GT3', 0, 'Porsche'),
            self.driver('Proto one', 'LMP', 100, 'Ligier'),
            self.driver('Gt two', 'GT3', 200, 'Porsche'),
            self.driver('Proto two', 'LMP', 300, 'Ligier'),
        ]
        rows = race.lap_times_rows(order, order=order, clock=200_000, class_tags=self.TAGS)
        self.assertEqual(rows[0].overall, 'Ovr')
        shown = [(row.text, row.overall) for row in rows[1:]]
        self.assertEqual(
            shown,
            [('1. Proto one', 'P2'), ('2. Proto two', 'P4'), ('1. Gt one', 'P1'), ('2. Gt two', 'P3')],
        )

    def test_none_in_a_one_class_race(self):
        order = [self.driver('A', '', 0, 'X'), self.driver('B', '', 100, 'Y')]
        rows = race.lap_times_rows(order, order=order, clock=200_000, class_tags=self.TAGS)
        self.assertEqual([row.overall for row in rows], ['', '', ''])


class DnfTests(unittest.TestCase):
    """DNF for a car out of the race (asked for by the user on 2026-11-13): in the lap times
    where the Last lap is, and in the player list in the gap's place, in the shortcut colour."""

    def car(self, name, speed, local=False, in_pit=False, finished=False):
        driven = player(name, [lap(0), lap(40_000), lap(80_000, count=1)], laps=2, local=local)
        return dataclasses.replace(driven, forward_speed=speed, in_pit=in_pit, finished=finished)

    def state(self, seconds, *players):
        return race.LapState(
            clock=round(seconds * race.UNITS_PER_SECOND),
            time_limit=0,
            laps_completed=2,
            laps_to_finish=0,
            lap_starts=[],
            players=tuple(players),
        )

    # Changed on 2026-11-20 (asked for by the user): an idle car is AFK; DNF only for one TSU has retired
    # (/retire in the chat), DSQ for one it disqualified, both from TSU's flags on the car.

    def test_a_car_standing_for_a_minute_is_afk_until_it_drives_again(self):
        out = race.Retirements()
        stopped, racing = self.car('Stopped', 0.0), self.car('Racer', 30.0)
        self.assertEqual(out.update(self.state(100, stopped, racing)), {})
        self.assertEqual(out.update(self.state(100 + race.YELLOW_IDLE_AFTER - 1, stopped, racing)), {})
        self.assertEqual(
            out.update(self.state(100 + race.YELLOW_IDLE_AFTER, stopped, racing)), {'Stopped': 'AFK'}
        )
        unread = self.car('Stopped', None)  # its speed not read this time: no change
        self.assertEqual(out.update(self.state(170, unread, racing)), {'Stopped': 'AFK'})
        self.assertEqual(out.update(self.state(171, self.car('Stopped', 20.0), racing)), {})

    def test_finished_or_on_the_grid_is_not_afk(self):
        out = race.Retirements()
        cars = (
            self.car('Done', 0.0, finished=True),
            dataclasses.replace(self.car('Grid', 0.0), checkpoints=((0,),)),
        )
        out.update(self.state(0, *cars))
        self.assertEqual(out.update(self.state(500, *cars)), {})

    def test_a_minute_standing_in_the_pits_is_afk_too(self):
        # Asked for by the user on 2026-11-20: a driver may stop in the pits and leave the computer.
        out = race.Retirements()
        parked = self.car('Parked', 0.0, in_pit=True)
        out.update(self.state(0, parked))
        self.assertEqual(out.update(self.state(30, parked)), {})  # a pit stop: not yet
        self.assertEqual(out.update(self.state(61, parked)), {'Parked': 'AFK'})
        leaving = self.car('Parked', 40 / 3.6, in_pit=True)  # driving off down the lane at 40 km/h
        self.assertEqual(out.update(self.state(62, leaving)), {})

    def test_afk_shows_in_the_pits_in_place_of_pit(self):
        parked = self.car('Parked', 0.0, in_pit=True)
        rows = race.lap_times_rows([parked], order=[parked], clock=100_000, retired={'Parked': 'AFK'})
        self.assertEqual((rows[1].right, rows[1].right_color), ('AFK', race.SHORTCUT_COLOR))

    def test_dnf_only_for_a_car_tsu_has_retired_at_once(self):
        out = race.Retirements()
        retired = dataclasses.replace(self.car('Gone', 30.0), disabled=race.DISABLED_RETIRED)
        wrecked = dataclasses.replace(self.car('Wreck', 30.0), disabled=4)  # Wrecked: not out by /retire
        self.assertEqual(out.update(self.state(100, retired, wrecked)), {'Gone': 'DNF'})
        # Retired in the pits, or with TSU's Permanent flag too, it is still DNF.
        in_pit = dataclasses.replace(self.car('Gone', 0.0, in_pit=True), disabled=race.DISABLED_RETIRED | 1)
        self.assertEqual(out.update(self.state(101, in_pit)), {'Gone': 'DNF'})

    def test_dsq_for_a_disqualified_car_over_the_rest(self):
        out = race.Retirements()
        both = race.DISABLED_DISQUALIFIED | race.DISABLED_RETIRED
        cars = (
            dataclasses.replace(self.car('Banned', 0.0), disabled=race.DISABLED_DISQUALIFIED),
            dataclasses.replace(self.car('Both', 0.0, finished=True), disabled=both),
        )
        self.assertEqual(out.update(self.state(100, *cars)), {'Banned': 'DSQ', 'Both': 'DSQ'})

    def test_afk_goes_as_soon_as_the_car_is_faster_than_10_kmh(self):
        # Asked for by the user on 2026-11-20. Speeds in game units a second: km/h is 3.6 times as much.
        out = race.Retirements()
        out.update(self.state(0, self.car('Idle', 0.0)))
        self.assertEqual(out.update(self.state(61, self.car('Idle', 0.0))), {'Idle': 'AFK'})
        self.assertEqual(out.update(self.state(62, self.car('Idle', 9.5 / 3.6))), {'Idle': 'AFK'})  # 9.5 km/h
        self.assertEqual(out.update(self.state(63, self.car('Idle', 10.5 / 3.6))), {})  # 10.5 km/h: gone
        self.assertEqual(out.update(self.state(64, self.car('Idle', 0.0))), {})  # a minute again before AFK

    def test_a_car_crawling_above_10_kmh_is_never_afk(self):
        out = race.Retirements()
        crawling = self.car('Crawl', 15 / 3.6)  # 15 km/h: slow, but driving
        out.update(self.state(0, crawling))
        self.assertEqual(out.update(self.state(500, crawling)), {})
        self.assertAlmostEqual(race.AFK_SPEED * race.SPEED_TO_KMH, 10.0)

    def test_an_idle_car_is_no_longer_dnf(self):
        out = race.Retirements()
        out.update(self.state(0, self.car('Stopped', 0.0)))
        self.assertEqual(out.update(self.state(500, self.car('Stopped', 0.0))), {'Stopped': 'AFK'})

    def test_a_change_of_flags_is_logged_once(self):
        out = race.Retirements()
        gone = dataclasses.replace(self.car('Gone', 30.0), disabled=race.DISABLED_RETIRED)
        with self.assertLogs('turbohud.core.race', level='INFO') as logged:
            out.update(self.state(100, gone))
            out.update(self.state(101, gone))
        self.assertEqual(logged.output, ['INFO:turbohud.core.race:player Gone: disabled flags 32 (were 0)'])

    def test_each_label_in_both_lists(self):
        cars = [self.car(name, 0.0) for name in ('Gone', 'Banned', 'Idle', 'Racer')]
        out = {'Gone': 'DNF', 'Banned': 'DSQ', 'Idle': 'AFK'}
        rows = race.lap_times_rows(cars, order=cars, clock=100_000, retired=out)
        self.assertEqual([r.right for r in rows[1:4]], ['DNF', 'DSQ', 'AFK'])
        self.assertTrue(all(r.right_color == race.SHORTCUT_COLOR for r in rows[1:4]))
        listed = race.players_rows(cars, cars, 100_000, watching=True, retired=out)
        self.assertEqual(
            sorted(r.right for r in listed if r.right in ('DNF', 'DSQ', 'AFK')), ['AFK', 'DNF', 'DSQ']
        )

    def test_the_game_flags_are_read_from_the_cars_state(self):
        # TS.DisabledFlags, from the game's metadata (2026-11-20).
        self.assertEqual((race.DISABLED_DISQUALIFIED, race.DISABLED_RETIRED), (2, 32))
        self.assertIsNone(race.PlayerState('A', 0, 0, ()).disabled)

    def test_dnf_in_the_lap_times_last_column(self):
        cars = [self.car('Stopped', 0.0), self.car('Racer', 30.0)]
        rows = race.lap_times_rows(cars, order=cars, clock=100_000, retired=frozenset({'Stopped'}))
        self.assertEqual((rows[1].right, rows[1].right_color), ('DNF', race.SHORTCUT_COLOR))
        self.assertNotEqual(rows[2].right, 'DNF')
        plain = race.lap_times_rows(cars, order=cars, clock=100_000)
        self.assertEqual(rows[1].middle, plain[1].middle)  # the rest of the row stays

    def test_dnf_in_the_player_list_in_the_gaps_place(self):
        me, stopped = self.car('Me', 30.0, local=True), self.car('Stopped', 0.0)
        rows = race.players_rows([me, stopped], [me, stopped], 100_000, retired=frozenset({'Stopped'}))
        row = next(r for r in rows if 'Stopped' in r.text)
        self.assertEqual((row.middle, row.middle_color), ('DNF', race.SHORTCUT_COLOR))
        watching = race.players_rows(
            [me, stopped], [me, stopped], 100_000, watching=True, retired=frozenset({'Stopped'})
        )
        self.assertEqual(next(r for r in watching if 'Stopped' in r.text).right, 'DNF')


class RaceStartTests(unittest.TestCase):
    """Move mode ends when a race the player drives begins (asked for by the user on 2026-11-13)."""

    def snapshot(self, racing=True, clock=50_000, moved_at=0.0, **state):
        lap_state = race.LapState(
            clock=clock, time_limit=0, laps_completed=0, laps_to_finish=0, lap_starts=[], **state
        )
        status = race.RACING if racing else race.WAITING_FOR_RACE
        return race.Snapshot(status, lap_state if racing else None, moved_at=moved_at)

    def test_once_when_the_clock_starts(self):
        starts = race.RaceStarts()
        self.assertFalse(starts.started(self.snapshot(racing=False), 1.0))  # the lobby
        self.assertTrue(starts.started(self.snapshot(moved_at=2.0), 2.0))  # the grid is set
        self.assertFalse(starts.started(self.snapshot(moved_at=3.0), 3.0))  # racing on: told once

    def test_a_race_running_already_is_no_start(self):
        starts = race.RaceStarts()
        self.assertFalse(starts.started(self.snapshot(moved_at=1.0), 1.0))  # TurboHUD started mid-race

    def test_the_next_race_is_a_start_again(self):
        starts = race.RaceStarts()
        starts.started(self.snapshot(racing=False), 0.0)
        starts.started(self.snapshot(moved_at=1.0), 1.0)
        still = self.snapshot(moved_at=1.0)  # its clock stands: over, back in the lobby
        self.assertFalse(starts.started(still, 1.0 + race.STILL_SECONDS + 1))
        self.assertTrue(starts.started(self.snapshot(moved_at=30.0), 30.0))

    def test_not_in_a_replay_nor_spectating(self):
        for kind in ({'replay': True}, {'spectating': True}):
            with self.subTest(**kind):
                starts = race.RaceStarts()
                starts.started(self.snapshot(racing=False), 0.0)
                self.assertFalse(starts.started(self.snapshot(moved_at=1.0, **kind), 1.0))


class NearbyShortListTests(unittest.TestCase):
    """Nearby cars' short list: the leader, the car ahead, you and the car behind (asked for by
    players on 2026-11-15, on by default)."""

    def field(self, me=5, count=9):
        # On a lap of 40 checkpoints, each car a checkpoint behind the one before: P1 leads, `me` is
        # local; all within half a lap, so the order on the track is the race order.
        return [
            player(f'P{i + 1}', [lap(0, count=40), lap(400_000, count=30 - i)], local=(i == me))
            for i in range(count)
        ]

    def test_the_leader_the_car_ahead_you_and_the_car_behind(self):
        rows = race.players_rows(self.field(), short=True)
        self.assertEqual([r.text for r in rows], ['1. P1', '5. P5', '6. P6', '7. P7'])
        self.assertEqual(rows[2].color, 'accent')  # you, in the same row as ever in it
        self.assertEqual(len(rows), hud.NEARBY_SHORT_ROWS)

    def test_off_the_three_ahead_and_the_three_behind(self):
        rows = race.players_rows(self.field())
        self.assertEqual(
            [r.text for r in rows], ['1. P1', '3. P3', '4. P4', '5. P5', '6. P6', '7. P7', '8. P8', '9. P9']
        )

    def test_right_behind_the_leader_it_is_not_shown_twice(self):
        rows = race.players_rows(self.field(me=1), short=True)
        self.assertEqual([r.text for r in rows], ['', '1. P1', '2. P2', '3. P3'])  # you stay in row 3

    def test_leading_there_is_no_car_ahead(self):
        rows = race.players_rows(self.field(me=0), short=True)
        self.assertEqual([r.text for r in rows], ['', '', '1. P1', '2. P2'])

    def test_spectating_four_rows_too(self):
        players = [dataclasses.replace(p, local=False) for p in self.field()]
        self.assertEqual(len(race.players_rows(players, watching=True, short=True)), hud.NEARBY_SHORT_ROWS)
        self.assertEqual(len(race.players_rows(players, watching=True)), race.MAX_PLAYER_ROWS)

    def test_its_box_is_made_for_four_rows(self):
        section = next(s for s in hud.RACE_SECTIONS if s.name == 'players')
        self.assertEqual(len(hud.players_section(section, True).samples[0]), hud.NEARBY_SHORT_ROWS)
        self.assertIs(hud.players_section(section, False), section)


class EventModeTests(unittest.TestCase):
    """The preset for each kind of event loads as one begins (asked for by players on 2026-11-15)."""

    snapshot = RaceStartTests.snapshot

    def test_each_kind_of_event(self):
        """Since 2026-12-22 (the user: "CTF loads CTF") each arena mode is a kind, and watching one (a recording,
        spectating) is its kind's watching layout, no kind of its own."""
        teams = tuple(race.PlayerState('', 0, 0, (), team=team) for team in (1, 2, 1))
        for state, mode in (
            ({}, 'race'),
            ({'players': teams}, 'teamrace'),  # teams set in TSU
            ({'replay': True}, 'race/watch'),
            ({'replay': True, 'hotlapping': True}, 'hotlapping/watch'),  # a qualifying's recording
            ({'hotlapping': True}, 'hotlapping'),
            ({'on_a_track': False, 'arena': 'ctf'}, 'ctf'),
            ({'on_a_track': False, 'arena': 'sumo'}, 'sumo'),
            ({'on_a_track': False}, 'arena'),  # an arena whose mode is not told apart
            ({'replay': True, 'on_a_track': False, 'arena': 'ctf'}, 'ctf/watch'),  # a CTF recording loads CTF
            ({'spectating': True}, 'race/watch'),
            ({'special_stage': True}, 'specialevent'),  # from A to B
            ({'special_stage': True, 'replay': True}, 'specialevent/watch'),
            ({'spectating': True, 'on_a_track': False, 'arena': 'soccer'}, 'soccer/watch'),
        ):
            with self.subTest(**state):
                self.assertEqual(race.event_mode(self.snapshot(**state).state), mode)

    @staticmethod
    def tagged(*tags, **options):
        return tuple(race.PlayerState('', 0, 0, (), tag=tag, **options) for tag in tags)

    def test_a_rally_by_its_drivers_class_tags_on_any_track(self):
        """TSU has no rally mode (the user, 2026-12-23: by the class tags; from A to B, or a stage of 2 laps or more)."""
        for tags, options, mode in (
            (('WRX', 'R5', ''), {}, 'rally'),
            (('WRX', 'R5'), {'special_stage': True}, 'rally'),
            (('[r5]', ''), {'replay': True}, 'rally/watch'),  # half of them is enough
            (('R5', '', ''), {}, 'race'),  # one of three is not
            (('GT3', 'GT4'), {}, 'race'),
            (('R5', 'R5'), {'hotlapping': True}, 'hotlapping'),
        ):
            with self.subTest(tags=tags, **options):
                state = self.snapshot(players=self.tagged(*tags), **options).state
                self.assertEqual(race.event_mode(state), mode)

    def test_whether_it_is_a_rally_is_settled_early_in_the_event(self):
        modes = race.EventModes()
        rally, not_one = self.tagged('R5', 'R5'), self.tagged('R5', '', '')
        self.assertEqual(modes.began(self.snapshot(moved_at=1.0), 1.0), 'race')  # no driver read yet
        self.assertEqual(modes.began(self.snapshot(players=rally, moved_at=3.0), 3.0), 'rally')
        late = 3.0 + race.RALLY_SETTLE
        self.assertIsNone(modes.began(self.snapshot(players=not_one, moved_at=late), late))  # drivers left
        self.assertIsNone(modes.began(self.snapshot(racing=False), late + 1))
        self.assertEqual(modes.began(self.snapshot(players=not_one, moved_at=late + 2), late + 2), 'race')

    def test_once_as_an_event_begins_even_one_running_at_the_start(self):
        modes = race.EventModes()
        self.assertIsNone(modes.began(self.snapshot(racing=False), 0.0))  # the menus
        self.assertEqual(modes.began(self.snapshot(moved_at=1.0), 1.0), 'race')
        self.assertIsNone(modes.began(self.snapshot(moved_at=2.0), 2.0))  # racing on: told once

    def test_the_next_event_of_the_same_mode_keeps_the_layout(self):
        # A section moved during a race stays through the next race, and a replay rewound (TSU
        # rebuilds it for a moment) is no new one.
        modes = race.EventModes()
        modes.began(self.snapshot(replay=True, moved_at=1.0), 1.0)
        self.assertIsNone(modes.began(self.snapshot(racing=False), 2.0))
        self.assertIsNone(modes.began(self.snapshot(replay=True, moved_at=3.0), 3.0))

    def test_another_mode_is_told(self):
        modes = race.EventModes()
        modes.began(self.snapshot(hotlapping=True, moved_at=1.0), 1.0)
        modes.began(self.snapshot(racing=False), 2.0)
        self.assertEqual(modes.began(self.snapshot(moved_at=3.0), 3.0), 'race')
        # An arena's mode read a moment later than the race began: told when known.
        self.assertEqual(modes.began(self.snapshot(on_a_track=False, arena='ctf', moved_at=4.0), 4.0), 'ctf')

    def test_joining_a_spectated_race_as_a_driver_is_told(self):
        modes = race.EventModes()
        self.assertEqual(modes.began(self.snapshot(spectating=True, moved_at=1.0), 1.0), 'race/watch')
        self.assertEqual(modes.began(self.snapshot(moved_at=2.0), 2.0), 'race')

    def test_not_while_the_clock_stands(self):
        modes = race.EventModes()
        self.assertIsNone(modes.began(self.snapshot(moved_at=0.0), race.STILL_SECONDS + 5))

    def test_a_new_session_tells_its_first_event_whatever_its_mode(self):
        modes = race.EventModes()
        modes.began(self.snapshot(moved_at=1.0), 1.0)
        modes.reset()  # the session is over (SessionPresets)
        self.assertEqual(modes.began(self.snapshot(moved_at=9.0), 9.0), 'race')


class SessionPresetTests(unittest.TestCase):
    """A preset loaded by hand during an event stays for that kind of event for the rest of the session
    (asked for by the user on 2026-11-20)."""

    def setUp(self):
        self.usual = {'race': 4, 'hotlapping': 3, 'race/watch': 1, 'ctf': 2}

    def test_load_by_itself_until_one_is_loaded_by_hand(self):
        session = race.SessionPresets()
        session.began('race')
        self.assertEqual(session.preset('race', self.usual), (4, False))
        self.assertEqual(session.by_hand(5), 'race')
        self.assertEqual(session.preset('race', self.usual), (5, True))
        self.assertEqual(session.preset('hotlapping', self.usual), (3, False))  # each kind its own
        session.began('hotlapping')
        session.by_hand(1)
        self.assertEqual(session.preset('hotlapping', self.usual), (1, True))
        self.assertEqual(session.preset('race', self.usual), (5, True))
        self.assertEqual(session.preset('sumo', self.usual), (None, False))

    def test_watching_with_a_layout_of_its_own_always_takes_it(self):
        # The user (2026-12-07): preset 2 loaded by hand in a replay stayed for every replay over their Recording one.
        session = race.SessionPresets()
        session.began('race/watch')
        self.assertIsNone(session.by_hand(3, self.usual))  # for this event only
        self.assertEqual(session.preset('race/watch', self.usual), (1, False))

    def test_watching_without_one_takes_its_kinds_driving_layout(self):
        """A CTF recording loads the CTF layout (the user, 2026-12-22), else the one loaded by hand while watching
        that kind this session."""
        session = race.SessionPresets()
        self.assertEqual(session.preset('ctf/watch', self.usual), (2, False))  # CTF's
        self.assertEqual(
            session.preset('sumo/watch', self.usual), (None, False)
        )  # none at all: the layout stays
        session.began('ctf/watch')
        self.assertEqual(session.by_hand(5, self.usual), 'ctf/watch')  # nothing chosen to watch it: kept
        self.assertEqual(session.preset('ctf/watch', self.usual), (5, True))
        self.assertEqual(session.preset('ctf', self.usual), (2, False))  # driving it: its own

    def test_a_kind_without_its_own_takes_its_groups(self):
        session = race.SessionPresets()
        self.assertEqual(session.preset('rally', self.usual), (4, False))
        self.assertEqual(session.preset('rally/watch', self.usual), (1, False))  # the race's Watching one
        session.began('rally')
        self.assertEqual(session.by_hand(5, self.usual), 'rally')  # its own for this session
        self.assertEqual(session.preset('rally', self.usual), (5, True))
        self.assertEqual(session.preset('race', self.usual), (4, False))
        session.began('rally/watch')
        self.assertIsNone(session.by_hand(3, self.usual))

    def test_the_driven_kinds_keep_the_one_by_hand_over_load_by_itself(self):
        session = race.SessionPresets()
        session.began('race')
        self.assertEqual(session.by_hand(5, self.usual), 'race')
        self.assertEqual(session.preset('race', self.usual), (5, True))

    def test_outside_a_session_a_preset_is_only_loaded(self):
        session = race.SessionPresets()
        self.assertIsNone(session.by_hand(5))  # TSU's menu, before any event
        self.assertEqual(session.preset('race', self.usual), (4, False))

    def test_over_after_some_seconds_in_tsus_menu_not_between_events(self):
        session = race.SessionPresets(gap=5.0)
        session.began('race')
        session.by_hand(5)
        self.assertFalse(session.over(race.STARTING, 10.0))  # the next race being set up
        self.assertFalse(session.over(race.WAITING_FOR_RACE, 11.0))
        self.assertFalse(session.over(race.WAITING_FOR_RACE, 15.0))  # a moment only
        self.assertFalse(session.over(race.RACING, 16.0))
        self.assertEqual(session.preset('race', self.usual), (5, True))
        self.assertFalse(session.over(race.WAITING_FOR_RACE, 20.0))
        self.assertTrue(session.over(race.WAITING_FOR_RACE, 25.0))  # the menu, long enough
        self.assertEqual(session.preset('race', self.usual), (4, False))  # Load by itself's again
        self.assertIsNone(session.by_hand(3))  # in the menu now
        self.assertFalse(session.over(race.WAITING_FOR_RACE, 40.0))  # told once
        self.assertFalse(race.SessionPresets().over(race.WAITING_FOR_GAME, 99.0))  # never one: nothing to end

    def test_tsu_closed_ends_it_too(self):
        session = race.SessionPresets(gap=5.0)
        session.began('hotlapping')
        session.over(race.WAITING_FOR_GAME, 0.0)
        self.assertTrue(session.over(race.WAITING_FOR_GAME, 6.0))


class GearSectionTests(unittest.TestCase):
    """The Gear section: the gear and its rev lights, green, yellow and red (asked for by the user
    on 2026-11-13)."""

    def car(self, gear, revs):
        return race.CarState(
            fuel_on=False,
            fuel_used=0,
            fuel_tank=1,
            tires_on=False,
            tire_wear=0,
            speed=30.0,
            gear=gear,
            revs=revs,
        )

    def test_the_lights_light_up_one_by_one(self):
        self.assertEqual(race.rev_lights(0.0), (None,) * len(race.REV_LIGHTS))
        self.assertEqual(race.rev_lights(1.0), race.REV_LIGHTS)
        half = race.rev_lights(0.5)
        self.assertEqual(sum(colour is not None for colour in half), len(race.REV_LIGHTS) // 2)
        self.assertEqual(set(race.REV_LIGHTS[:5]), {'#5ee07a'})  # green, then yellow, then red
        self.assertEqual(race.REV_LIGHTS[-1], '#ff6b6b')

    def test_the_revs_fill_from_low_to_the_shift(self):
        self.assertEqual(race.rev_share(race.REVS_LOW), 0.0)
        self.assertEqual(race.rev_share(race.REVS_TOP), 1.0)
        self.assertEqual(race.rev_share(0.2), 0.0)  # below: empty
        self.assertEqual(race.rev_share(None), 0.0)

    def test_in_the_speed_section(self):
        sections = race.car_sections(self.car(4, 0.75))
        self.assertEqual([row.text + row.tail for row in sections['speed']], ['4', '108 km/h'])
        # A yellow rev light lit: still white (the user, 2026-12-09: white until the red lights).
        self.assertEqual(sections['speed'][0].color, 'text')
        red = race.REVS_LOW + 0.9 * (race.REVS_TOP - race.REVS_LOW)  # the first red light lit
        gliding = race.car_sections(self.car(4, red))['speed'][0].color
        self.assertTrue(gliding.startswith('#'))  # on its way to red
        low = race.car_sections(self.car(4, race.REVS_LOW))
        self.assertEqual(low['speed'][0].color, 'text')  # low revs: white
        self.assertIsInstance(sections['levels']['speed'], race.Sectors)  # the rev lights below
        self.assertEqual(
            sections['levels']['speed'].share, race.rev_share(0.75)
        )  # for the dial's smooth ring
        shifting = race.car_sections(self.car(4, race.REVS_TOP))
        self.assertEqual(shifting['speed'][0].color, race.REV_LIGHTS[-1])  # red: about to shift up
        without = race.car_sections(self.car(None, None))
        self.assertEqual([row.text + row.tail for row in without['speed']], ['108 km/h'])  # as before
        self.assertNotIn('speed', without.get('levels', {}))
        self.assertNotIn('gear', without)

    def test_the_speed_stays_put_as_it_changes(self):
        # Asked for by the user on 2026-11-13: the number in a three-digit slot, the unit after it.
        for kmh in (8, 98, 171):
            row = race.car_sections(dataclasses.replace(self.car(None, None), speed=kmh / 3.6))['speed'][0]
            self.assertEqual((row.slot, row.tail), (race.SPEED_SLOT, ' km/h'))
