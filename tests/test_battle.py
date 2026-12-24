"""The battle warning (turbohud.core.battle), the first part of the Race Director mode (asked for by
the user on 2026-11-16)."""

import os
import sys
import unittest

from turbohud.core import battle
from turbohud.core.battle import Battles


class Car:
    """What Battles reads of a player: its name, the checkpoints passed, finished, in the pits, the
    laps done (past the opening lap by default)."""

    def __init__(self, name, passed=2, finished=False, in_pit=False, laps_completed=1):
        self.name = name
        self.passed = (0,) * passed
        self.finished = finished
        self.in_pit = in_pit
        self.laps_completed = laps_completed


A, B, C, D, E, F = (Car(name) for name in ('Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot'))


def gaps(**by_pair):
    """gap_of from {'AB': seconds}: the gap of each pair by the cars' first letters; else far apart."""

    def gap_of(ahead, behind):
        return by_pair.get(ahead.name[0] + behind.name[0], 5.0)

    return gap_of


def run(battles, order, gap_at, until, start=0.0, step=0.5, out=frozenset()):
    """Feed one read every `step` seconds from `start` to `until`; `gap_at(clock)` gives the gap_of.
    The battles seen, by time."""
    seen = []
    clock = start
    while clock <= until + 1e-9:
        seen.append((clock, battles.update(order, clock, gap_at(clock), out)))
        clock += step
    return seen


def closing(pair, start_gap, per_second, floor=0.0):
    """A gap_at for one pair whose gap shrinks by `per_second` from `start_gap`."""
    return lambda clock: gaps(**{pair: max(start_gap - per_second * clock, floor)})


def starts(seen):
    """When a banner began: at no opacity, where nothing showed the read before, or another pair's
    banner had just faded out."""

    def began(before, now):
        if now is None or now.opacity != 0.0:
            return False
        return (
            before is None
            or before.opacity == 0.0
            and (before.ahead, before.behind) != (now.ahead, now.behind)
        )

    return [clock for (_, before), (clock, now) in zip([(None, None), *seen], seen) if began(before, now)]


def first_shown(seen):
    return next(((clock, b) for clock, b in seen if b is not None), (None, None))


class LiveBattlesTest(unittest.TestCase):
    """Live battles (asked for by the user on 2026-12-10, for Broadcast and Broadcast Pro): the banner stays while
    the two fight, with the gap; after a pass it says so and goes once the passer is PASS_CLEAR seconds ahead."""

    def live(self):
        battles = Battles()
        battles.live = True
        return battles

    def test_it_stays_while_they_fight_with_the_gap(self):
        battles = self.live()
        seen = run(battles, [A, B], lambda clock: gaps(AB=0.3), 30.0)
        shown = [b for _clock, b in seen if b is not None]
        self.assertTrue(shown)
        self.assertEqual(seen[-1][1].opacity, 1.0)  # 30 s on: still up, unlike the 6 s banner
        self.assertEqual(
            (seen[-1][1].gap, seen[-1][1].passed, seen[-1][1].title), (0.3, False, 'Battle for P1')
        )

    def test_it_goes_when_the_gap_opens_past_a_second(self):
        battles = self.live()
        seen = run(battles, [A, B], lambda clock: gaps(AB=0.3 if clock < 10 else 1.5), 15.0)
        self.assertIsNotNone(dict(seen)[9.5])
        self.assertIsNone(dict(seen)[15.0])  # faded out a second after it opened

    def test_after_the_pass_the_passer_first_until_half_a_second_ahead(self):
        battles = self.live()
        run(battles, [A, B], lambda clock: gaps(AB=0.3), 10.0)
        after = run(battles, [B, A], lambda clock: gaps(BA=0.2 if clock < 14 else 0.6), 18.0, start=10.5)
        passed = dict(after)[12.0]
        self.assertEqual((passed.ahead, passed.behind, passed.passed), ('Bravo', 'Alpha', True))
        self.assertEqual(passed.title, 'Overtake for P1')
        self.assertEqual(passed.gap, 0.2)
        self.assertIsNone(dict(after)[18.0])  # Bravo 0.6 s clear: gone
        self.assertIsNone(
            run(battles, [B, A], lambda clock: gaps(BA=0.3), 30.0, start=18.5)[-1][1]
        )  # not again soon

    def test_off_the_old_banner_as_ever(self):
        seen = run(Battles(), [A, B], lambda clock: gaps(AB=0.3), 30.0)
        self.assertIsNone(seen[-1][1])  # 6 s and gone
        self.assertTrue(all(b is None or b.gap is None for _clock, b in seen))


class BattlesTest(unittest.TestCase):
    def test_its_order_for_the_auto_director_leaves_out_finished_and_retired_cars(self):
        # TSU's spectator camera skips finished cars (the user's AI race, 2026-12-06).
        battles = Battles()
        cars = [Car('A', finished=True), Car('B'), Car('C'), Car('D')]
        battles.update(cars, 10.0, lambda ahead, behind: None, out=frozenset({'D'}))
        self.assertEqual(battles.order, ('B', 'C'))

    def test_it_keeps_the_classes_for_the_auto_director(self):
        battles = Battles()
        battles.update(
            [Car('A'), Car('B')], 10.0, lambda ahead, behind: None, classes={'A': 'LMP', 'B': 'GT3'}
        )
        self.assertEqual(battles.classes, {'A': 'LMP', 'B': 'GT3'})
        battles.update([Car('A'), Car('B')], 11.0, lambda ahead, behind: None)
        self.assertEqual(battles.classes, {})

    def test_a_steady_gap_under_a_second_is_still_a_fight_for_the_auto_director(self):
        # The user's AI race on build .99 (2026-12-06): battle shots ended after their 12 s as the gap stopped
        # shrinking; the director stays while the cars are close (Battles.fighting).
        battles = Battles()
        run(battles, [A, B, C], lambda clock: gaps(AB=0.45, BC=1.5), 10.0)
        self.assertEqual(battles.held(), [])
        self.assertTrue(battles.fighting('Alpha'))
        self.assertTrue(battles.fighting('Bravo'))
        self.assertFalse(battles.fighting('Charlie'))
        run(battles, [A, B, C], lambda clock: gaps(AB=1.4), 11.0, start=10.5)
        self.assertFalse(battles.fighting('Bravo'))

    def test_a_car_closing_in_within_a_second_shows_after_the_hold(self):
        battles = Battles()
        # B closes on A from 0.95 s at 0.1 s a second: closing from 1.5 s on (half the span compared),
        # so a battle then, and shown 2 s later.
        clock, shown = first_shown(run(battles, [A, B], closing('AB', 0.95, 0.1), 10.0))
        self.assertEqual(clock, 3.5)
        self.assertEqual((shown.place, shown.ahead, shown.behind), (1, 'Alpha', 'Bravo'))
        self.assertEqual(shown.title, 'Battle for P1')
        self.assertFalse(shown.winner)

    def test_a_steady_gap_under_a_second_is_no_battle(self):
        seen = run(Battles(), [A, B], lambda clock: gaps(AB=0.8), 20.0)
        self.assertIsNone(first_shown(seen)[0])

    def test_a_car_falling_back_is_no_battle(self):
        seen = run(Battles(), [A, B], lambda clock: gaps(AB=0.5 + 0.05 * clock), 10.0)
        self.assertIsNone(first_shown(seen)[0])

    def test_right_behind_is_a_battle_without_closing(self):
        clock, shown = first_shown(run(Battles(), [A, B, C], lambda clock: gaps(BC=0.3), 10.0))
        self.assertEqual(clock, 2.0)  # the hold only
        self.assertEqual((shown.place, shown.ahead, shown.behind), (2, 'Bravo', 'Charlie'))

    def test_a_moment_close_shows_nothing(self):
        # Right behind for 1.5 s only, then far again: shorter than the hold.
        seen = run(Battles(), [A, B], lambda clock: gaps(AB=0.3 if 3.0 <= clock < 4.5 else 2.0), 20.0)
        self.assertIsNone(first_shown(seen)[0])

    def test_the_highest_place_shows(self):
        _clock, shown = first_shown(run(Battles(), [A, B, C, D], lambda clock: gaps(AB=0.3, CD=0.2), 10.0))
        self.assertEqual(shown.place, 1)

    def test_it_fades_in_and_out_over_six_seconds(self):
        seen = dict(run(Battles(), [A, B], lambda clock: gaps(AB=0.3), 12.0))
        self.assertEqual(seen[2.0].opacity, 0.0)
        self.assertEqual(seen[2.5].opacity, 0.5)
        self.assertEqual(seen[4.0].opacity, 1.0)
        self.assertEqual(seen[7.5].opacity, 0.5)
        self.assertIsNone(seen[8.5])

    def test_the_same_pair_not_again_for_a_minute(self):
        seen = dict(run(Battles(), [A, B], lambda clock: gaps(AB=0.3), 70.0))
        again = starts(list(seen.items()))
        self.assertEqual(again, [2.0, 62.0])

    def test_another_battle_shows_after_the_first(self):
        # A and B fight from the start, C and D from 1 s: theirs shows once the first is over.
        seen = run(Battles(), [A, B, C, D], lambda clock: gaps(AB=0.3, CD=0.3 if clock >= 1.0 else 3.0), 12.0)
        found = [(clock, shown.place) for clock, shown in seen if clock in starts(seen)]
        self.assertEqual(found, [(2.0, 1), (8.5, 3)])

    def test_none_for_cars_in_the_pits_finished_or_out(self):
        for order, out in (
            ([A, Car('Bravo', in_pit=True)], frozenset()),
            ([Car('Alpha', finished=True), B], frozenset()),
            ([A, B], frozenset({'Bravo'})),
            ([A, Car('Bravo', passed=1)], frozenset()),  # before the first checkpoint: the grid
        ):
            seen = run(Battles(), order, lambda clock: gaps(AB=0.3), 10.0, out=out)
            self.assertIsNone(first_shown(seen)[0])

    def test_none_in_the_opening_lap(self):
        # Reported by the user on 2026-11-18: too many while the cars were still close from the start.
        for order in ([Car('Alpha', laps_completed=0), B], [A, Car('Bravo', laps_completed=0)]):
            seen = run(Battles(), order, lambda clock: gaps(AB=0.3), 10.0)
            self.assertIsNone(first_shown(seen)[0])

    def test_three_cars_each_within_a_second_are_a_group(self):
        clock, shown = first_shown(run(Battles(), [A, B, C, D, E], lambda clock: gaps(BC=0.9, CD=0.8), 10.0))
        self.assertEqual(clock, 2.0)
        self.assertEqual(shown.place, 2)
        self.assertEqual(shown.group, ('Bravo', 'Charlie', 'Delta'))
        self.assertEqual((shown.ahead, shown.behind), ('Bravo', 'Charlie'))

    def test_a_group_ends_where_a_gap_is_over_a_second(self):
        seen = run(Battles(), [A, B, C, D], lambda clock: gaps(AB=0.9, BC=1.1, CD=0.9), 10.0)
        self.assertIsNone(first_shown(seen)[0])  # two steady pairs, no group, nobody closing

    def test_a_group_takes_the_place_of_the_pairs_in_it(self):
        # B right behind A would be a pair; with C close behind them it is a group of three, shown once.
        seen = run(Battles(), [A, B, C], lambda clock: gaps(AB=0.3, BC=0.6), 70.0)
        shown = [s for _c, s in seen if s is not None]
        self.assertTrue(all(s.group == ('Alpha', 'Bravo', 'Charlie') for s in shown))
        self.assertEqual(starts(seen), [2.0, 62.0])

    def test_a_pair_from_a_group_shown_waits_its_minute(self):
        # A group of three, then C drops back: A and B, still right together, are not told again at once.
        seen = run(Battles(), [A, B, C], lambda clock: gaps(AB=0.3, BC=0.6 if clock < 10 else 3.0), 40.0)
        self.assertEqual(starts(seen), [2.0])

    def test_a_long_group_has_every_driver(self):
        _clock, shown = first_shown(
            run(
                Battles(), [A, B, C, D, E, F], lambda clock: gaps(AB=0.5, BC=0.5, CD=0.5, DE=0.5, EF=0.5), 5.0
            )
        )
        self.assertEqual(shown.group, ('Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot'))
        self.assertEqual(shown.place, 1)

    def test_an_unknown_gap_is_no_battle(self):
        seen = run(Battles(), [A, B], lambda clock: lambda ahead, behind: None, 10.0)
        self.assertIsNone(first_shown(seen)[0])

    def test_a_clock_going_back_starts_afresh(self):
        battles = Battles()
        run(battles, [A, B], lambda clock: gaps(AB=0.3), 70.0)
        # Rewound to the start: the same pair shows again, without waiting for the minute.
        clock, shown = first_shown(run(battles, [A, B], lambda clock: gaps(AB=0.3), 10.0))
        self.assertEqual(clock, 2.0)
        self.assertIsNotNone(shown)

    def test_a_paused_clock_holds_it(self):
        battles = Battles()
        run(battles, [A, B], lambda clock: gaps(AB=0.3), 4.0)
        held = [battles.update([A, B], 4.0, gaps(AB=0.3)).opacity for _ in range(20)]
        self.assertEqual(set(held), {1.0})

    def test_the_numbers(self):
        self.assertEqual(battle.GROUP_GAP, 1.0)
        self.assertEqual(battle.GROUP_CARS, 3)
        self.assertEqual(battle.BATTLE_GAP, 1.0)
        self.assertEqual(battle.BATTLE_CLOSE, 0.4)
        self.assertEqual(battle.BATTLE_HOLD, 2.0)
        self.assertEqual(battle.BATTLE_AGAIN, 60.0)


class FightGapTest(unittest.TestCase):
    """The auto director's fight and gaps (the user, 2026-12-11: a driver 0.5 s away has got away)."""

    def test_fighting_under_0_5_s(self):
        from turbohud.core.battle import FIGHT_GAP, Battles

        self.assertEqual(FIGHT_GAP, 0.5)
        battles = Battles()
        battles.update([A, B, C, D], 10.0, gaps(AB=0.45, BC=0.5, CD=3.0))
        self.assertTrue(battles.fighting('Alpha') and battles.fighting('Bravo'))
        self.assertFalse(battles.fighting('Charlie'))  # 0.5 s behind Bravo: got away
        self.assertFalse(battles.fighting('Delta'))

    def test_the_tightest_gap_of_a_battle(self):
        from turbohud.core.battle import Battles

        battles = Battles()
        battles.update([A, B, C, D], 10.0, gaps(AB=0.5, BC=0.08, CD=3.0))
        self.assertEqual(battles.tightest(('Alpha', 'Bravo', 'Charlie')), 0.08)
        self.assertEqual(battles.tightest(('Charlie', 'Delta')), 3.0)
        self.assertIsNone(battles.tightest(('Delta', 'Alpha')))  # not neighbours


class RaceBattleTest(unittest.TestCase):
    """The battle warning through the race sections: only while watching."""

    def players(self, behind_by=2000):
        from turbohud.core import race

        # Two checkpoints each; the gap at the last one both passed is `behind_by` (0.1 ms).
        ahead = race.PlayerState('Speedy Driver', 0, 1, ((0, 10_000, 20_000),))
        behind = race.PlayerState('A' * 30, 0, 1, ((0, 10_000 + behind_by, 20_000 + behind_by),))
        return ahead, behind

    def snapshot(self, clock, **state):
        from turbohud.core import race

        lap = race.LapState(clock, 0, 0, 5, [0], players=self.players(), **state)
        return race.Snapshot(race.RACING, lap, True, 0.0, moved_at=0.0)

    def watch(self, **state):
        from turbohud.core import race

        battles = Battles()
        units = race.UNITS_PER_SECOND
        shown = {}
        for tenth in range(25, 60, 5):  # 2.5 s to 5.5 s of race clock
            shown = race.race_sections(self.snapshot(tenth * units // 10, **state), 0.0, battles=battles)
        return shown

    def test_spectating_it_shows_its_two_rows(self):
        # No "Possible Overtake" row (the user, 2026-12-10): the title, then the two drivers.
        shown = self.watch(spectating=True)
        self.assertEqual(shown['battlebanner'].place, 1)
        title, names = shown['battle']
        self.assertEqual(title.text, 'Battle for P1')
        self.assertEqual(names.text, f'Speedy Driver  vs  {"A" * 17}…')  # cut as in the lists
        self.assertTrue(all(row.centred for row in shown['battle']))

    def test_spectating_the_cameras_car_shows_what_a_driver_sees(self):
        # Asked for by the user on 2026-12-06: the car the spectator camera follows is read as the
        # player's (LapReader._watched), so its speed, laps and car show as a driver's.
        import dataclasses

        from turbohud.core import race

        ahead, behind = self.players()
        car = race.CarState(True, 1_000, 168_000, True, 0, 50.0)
        lap = race.LapState(
            50_000,
            0,
            0,
            5,
            [0],
            players=(ahead, dataclasses.replace(behind, local=True)),
            spectating=True,
            followed=behind.name,
            car=car,
        )
        shown = race.race_sections(race.Snapshot(race.RACING, lap, True, 0.0, moved_at=0.0), 0.0)
        self.assertTrue(shown['lap'][0].text.startswith('Spectating  -  Lap'))
        self.assertIn('speed', shown)
        self.assertIn('current', shown)
        # Without the camera's car read: the race only, nothing of a car.
        lap = dataclasses.replace(lap, players=self.players(), car=None)
        shown = race.race_sections(race.Snapshot(race.RACING, lap, True, 0.0, moved_at=0.0), 0.0)
        self.assertTrue(shown['lap'][0].text.startswith('Spectating'))
        self.assertNotIn('speed', shown)
        self.assertNotIn('current', shown)

    def test_a_groups_rows(self):
        from turbohud.core import race
        from turbohud.core.battle import Battle

        class Shown:
            def __init__(self, battle):
                self.battle = battle

            def update(self, *args):
                return self.battle

        state = race.LapState(50_000, 0, 0, 5, [0], players=self.players(), spectating=True)
        names = ('Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot')
        rows = race.battle_banner(state, None, 50_000, Shown(Battle(4, 'Alpha', 'Bravo', 1.0, group=names)))
        self.assertEqual(
            [row.text for row in rows['battle']],
            ['Battle for P4', 'Group around Alpha', 'Bravo  ·  Charlie  ·  Delta  ·  +2'],
        )
        three = race.battle_banner(
            state, None, 50_000, Shown(Battle(1, 'Alpha', 'Bravo', 1.0, group=names[:3]))
        )
        self.assertEqual(three['battle'][2].text, 'Bravo  ·  Charlie')

    def test_in_a_replay_it_shows(self):
        self.assertIn('battle', self.watch(replay=True))

    def test_never_while_driving(self):
        self.assertNotIn('battle', self.watch())

    def test_none_in_hotlapping_nor_in_an_arena(self):
        from turbohud.core import race

        for kwargs in ({'hotlapping': True}, {'on_a_track': False}):
            state = race.LapState(50_000, 0, 0, 5, [0], players=self.players(), spectating=True, **kwargs)
            self.assertEqual(race.battle_banner(state, None, 50_000, Battles()), {})

    def test_none_without_a_follower(self):
        from turbohud.core import race

        state = race.LapState(50_000, 0, 0, 5, [0], players=self.players(), spectating=True)
        self.assertEqual(race.battle_banner(state, None, 50_000, None), {})


class BattleSectionTest(unittest.TestCase):
    """The Battle section: under While watching in the panel, a banner, first placed below the race leader's."""

    def sections(self):
        from turbohud.core.hud import RACE_SECTIONS

        return {s.name: s for s in RACE_SECTIONS}

    def test_it_is_under_while_watching_in_the_panel(self):
        from turbohud.core.hud import PANEL_CATEGORIES

        self.assertIn('battle', dict(PANEL_CATEGORIES)['While watching'])

    def test_a_banner_without_a_flag(self):
        section = self.sections()['battle']
        self.assertTrue(section.banner)
        self.assertEqual(section.end, 0.0)
        self.assertEqual(len(section.samples[0]), 2)  # the title and the two drivers

    def test_it_starts_below_the_race_leader_banner(self):
        from turbohud.core import hud

        screen = (0, 0, 1920, 1080)
        sections = self.sections()
        leader = hud.drawing_place(sections['leader'], (600, 40), screen)
        x, y, width, _height = hud.drawing_place(sections['battle'], (600, 100), screen)
        self.assertEqual(x + width // 2, 960)
        self.assertGreater(y, leader[1] + leader[3])

    def test_on_the_screen_in_every_shipped_layout(self):
        import json
        from pathlib import Path

        # Where it goes is the user's: their designs (2026-11-20) put it over the shortcut penalty's
        # box, which never shows at the same time (that only while driving, this only while watching).
        folder = Path(__file__).resolve().parent.parent / 'assets' / 'presets'
        for path in sorted(folder.glob('*.json')):
            with self.subTest(path.name):
                layout = json.loads(path.read_text(encoding='utf-8'))
                mine, (width, height) = layout['sections']['battle'], layout['screen']
                self.assertTrue(0 <= mine['x'] and mine['x'] + mine['width'] <= width)
                self.assertTrue(0 <= mine['y'] and mine['y'] + mine['height'] <= height)


class BattleDrawingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Offscreen, as the drawing tests (test_painter): this file runs first, and the Qt it starts
        # is the one every later test draws with.
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_drawn_as_a_banner_that_fades_as_one(self):
        from turbohud.core import race
        from turbohud.core.battle import Battle
        from turbohud.core.hud import RACE_SECTIONS, text_box
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'battle')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.font = 26
        box = text_box(section, (0, 0, 10, 10), 26, text_width, text_ink)
        window.resize(box[2], box[3])
        window.set_locked(True)
        shown = {}
        battles = Battles()
        players = RaceBattleTest().players(1000)
        for clock in range(25_000, 60_000, 5000):
            state = race.LapState(clock, 0, 0, 5, [0], players=players, spectating=True)
            shown = race.battle_banner(state, None, clock, battles) or shown
        for opacity, top in ((1.0, 255), (0.5, 130)):
            window.show_content(shown['battle'], None, None, banner=Battle(1, 'a', 'b', opacity))
            image = window.grab().toImage()
            alphas = [
                image.pixelColor(x, y).alpha() for x in range(image.width()) for y in range(image.height())
            ]
            self.assertLessEqual(max(alphas), top)
            self.assertGreater(max(alphas), top - 20)
            if opacity == 1.0:  # no gold "Possible Overtake" any more
                gold = [
                    (x, y)
                    for x in range(image.width())
                    for y in range(image.height())
                    if image.pixelColor(x, y).red() > 200 and image.pixelColor(x, y).blue() < 80
                ]
                self.assertFalse(gold)


class LiveBattleDrawingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BattleDrawingTest.setUpClass()

    def drawn(self, style, battle_now):
        from turbohud.core.hud import BANNER_TEXT, RACE_SECTIONS, Row, text_box
        from turbohud.core.race import battle_gap
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'battle')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.hud_style = style
        window.font = 20
        box = text_box(window.laid, (0, 0, 10, 10), 20, text_width, text_ink)
        window.resize(box[2], box[3])
        window.set_locked(True)
        between = 'vs' if battle_now.gap is None else battle_gap(battle_now)
        rows = [
            Row(battle_now.title, 'title', BANNER_TEXT, centred=True),
            Row(f'{battle_now.ahead}  {between}  {battle_now.behind}', 'title', BANNER_TEXT, centred=True),
        ]
        window.show_content(rows, banner=battle_now)
        return window.grab().toImage()

    @staticmethod
    def count(image, test):
        return sum(
            1 for x in range(image.width()) for y in range(image.height()) if test(image.pixelColor(x, y))
        )

    def test_the_gap_on_its_box_in_the_broadcast_styles_only(self):
        from turbohud.core.battle import Battle

        gold = lambda c: c.red() > 230 and 170 < c.green() < 215 and c.blue() < 60
        green = lambda c: c.red() < 100 and c.green() > 190 and c.blue() < 150
        fighting = Battle(3, 'Ada', 'Bea', 1.0, gap=0.62)
        passed = Battle(3, 'Bea', 'Ada', 1.0, gap=0.21, passed=True)
        for style in ('broadcast', 'broadcast2'):
            self.assertGreater(self.count(self.drawn(style, fighting), gold), 30, style)
            self.assertGreater(self.count(self.drawn(style, passed), green), 30, style)
        self.assertEqual(self.count(self.drawn('classic', Battle(3, 'Ada', 'Bea', 1.0)), gold), 0)


class ClassTitleTests(unittest.TestCase):
    """A multi-class race: the battle's place in its class, then overall, in turn (asked for by the user on
    2026-12-11: a battle for the lead of the second class said P9)."""

    def test_the_place_in_the_class_first_then_overall_in_turn(self):
        from turbohud.core.battle import CLASS_TITLE_FOR, OVERALL_TITLE_FOR, Battle, class_title

        fight = Battle(9, 'Golf', 'Hotel', 1.0, began=100.0)
        self.assertEqual(class_title(fight, 1, 'GT3', 100.0), 'Battle for P1 in GT3')
        self.assertEqual(class_title(fight, 1, 'GT3', 100.0 + CLASS_TITLE_FOR), 'Battle for P9 overall')
        again = 100.0 + CLASS_TITLE_FOR + OVERALL_TITLE_FOR
        self.assertEqual(class_title(fight, 1, 'GT3', again), 'Battle for P1 in GT3')
        self.assertEqual(class_title(fight, 2, None, 100.0), 'Battle for P2 in class')  # no named class
        passed = Battle(9, 'Hotel', 'Golf', 1.0, gap=0.3, passed=True, began=100.0)
        self.assertEqual(class_title(passed, 1, 'GT3', 101.0), 'Overtake for P1 in GT3')
        self.assertEqual(class_title(fight, None, None, 100.0), 'Battle for P9')  # one class: as ever

    def test_the_class_place_counts_only_the_class_ahead(self):
        from turbohud.core.battle import Battle
        from turbohud.core.race import OTHER_CLASS, battle_class_place

        order = [Car(name) for name in ('Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot')]
        classes = {
            'Alpha': 'LMP',
            'Bravo': 'LMP',
            'Charlie': 'GT3',
            'Delta': 'LMP',
            'Echo': 'GT3',
            'Foxtrot': 'GT3',
        }
        self.assertEqual(battle_class_place(Battle(5, 'Echo', 'Foxtrot', 1.0), order, classes), (2, 'GT3'))
        self.assertEqual(battle_class_place(Battle(1, 'Alpha', 'Bravo', 1.0), order, classes), (1, 'LMP'))
        # Two classes fighting, or one class only: the place overall.
        self.assertEqual(battle_class_place(Battle(3, 'Charlie', 'Delta', 1.0), order, classes), (None, None))
        self.assertEqual(battle_class_place(Battle(5, 'Echo', 'Foxtrot', 1.0), order, {}), (None, None))
        group = Battle(4, 'Delta', 'Echo', 1.0, group=('Delta', 'Echo', 'Foxtrot'))
        self.assertEqual(battle_class_place(group, order, classes), (None, None))  # a group of two classes
        others = dict(classes, Echo=OTHER_CLASS, Foxtrot=OTHER_CLASS)
        self.assertEqual(battle_class_place(Battle(5, 'Echo', 'Foxtrot', 1.0), order, others), (1, None))

    def test_a_banner_says_when_it_began(self):
        battles = Battles()
        seen = run(battles, [A, B], lambda clock: gaps(AB=0.3), until=4.0)
        shown = [b for _clock, b in seen if b is not None]
        self.assertTrue(shown)
        self.assertTrue(all(b.began == shown[0].began for b in shown))
        battles = Battles()
        battles.live = True
        seen = run(battles, [A, B], lambda clock: gaps(AB=0.3), until=4.0)
        self.assertTrue(any(b is not None and b.began > 0 for _clock, b in seen))


if __name__ == '__main__':
    unittest.main()
