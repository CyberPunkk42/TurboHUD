"""The auto director (turbohud.core.director, asked for by the user on 2026-12-06): while spectating, TSU's
camera turned to the battles with its own keys, Down and Up, each press checked against what the camera does."""

import importlib.util
import itertools
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import director as d
from turbohud.core.director import AutoDirector
from turbohud.core.settings import Settings, load_settings, save_settings

CARS = ('Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo')


class FakeTsu:
    """TSU's spectator camera: `next_key` and `prev_key` go one place down and up the race order
    (`order`, CARS at first) and round, as seen in the user's AI race; any other key does nothing."""

    def __init__(self, next_key='down', prev_key='up', on='Alpha'):
        self.next_key, self.prev_key = next_key, prev_key
        self.on = on
        self.order = list(CARS)
        self.pressed = []
        self.front = True

    def press(self, key):
        self.pressed.append(key)
        index = self.order.index(self.on)
        if key == self.next_key:
            self.on = self.order[(index + 1) % len(self.order)]
        elif key == self.prev_key:
            self.on = self.order[(index - 1) % len(self.order)]
        return True


class FakeBattles:
    def __init__(self, order=CARS, held=(), near=(), classes=None, gaps=None):
        self.order, self._held, self.near = order, list(held), set(near)
        self.classes = dict(classes or {})
        self.gaps = dict(gaps or {})  # (ahead, behind) -> seconds, as Battles.gaps

    def tightest(self, names):
        found = [self.gaps[pair] for pair in itertools.pairwise(names) if pair in self.gaps]
        return min(found) if found else None

    def held(self):
        return self._held

    def fighting(self, name):
        return name in self.near


def spectating(followed, hud=False, replay=False, spectating=True, paused=False, controls=None):
    return SimpleNamespace(
        spectating=spectating,
        replay=replay,
        followed=followed,
        native_hud=hud,
        paused=paused,
        replay_controls=controls,
    )


class DirectorTest(unittest.TestCase):
    def setUp(self):
        self.tsu = FakeTsu()
        self.director = AutoDirector(self.tsu.press, lambda: self.tsu.front)

    def run_for(self, seconds, battles, start=0.0, step=0.1, wanted=True, **state):
        for i in range(int(seconds / step) + 1):
            self.director.update(wanted, spectating(self.tsu.on, **state), battles, start + i * step)

    def test_turns_to_the_attacker_of_the_nearest_battle(self):
        battles = FakeBattles(held=[(2, ('Bravo', 'Charlie')), (3, ('Charlie', 'Delta'))])
        self.run_for(5.0, battles)
        self.assertEqual(self.tsu.on, 'Charlie')  # the car behind, fighting for P2: two places down
        self.assertEqual(self.tsu.pressed, ['down', 'down'])
        self.assertTrue(self.director.keys_known)

    def test_down_and_up_from_the_start_never_right(self):
        # The user (2026-12-07): no guessing; TSU's keys are Down and Up, also while spectating.
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(8.0, FakeBattles(held=[(1, ('Alpha', 'Charlie'))]))
        self.assertEqual(self.tsu.on, 'Charlie')
        self.assertEqual(self.tsu.pressed[0], 'down')
        self.assertFalse({'right', 'left'} & set(self.tsu.pressed))
        self.assertIn('down turns the camera to the next car', '\n'.join(said.output))

    def test_tries_again_later_when_the_keys_turn_no_camera(self):
        # Spectating as in a replay: TSU's HUD may have taken the keys for a while; never given up for good.
        self.tsu = FakeTsu(next_key='x', prev_key='y')
        self.director = AutoDirector(self.tsu.press, lambda: self.tsu.front)
        battles = FakeBattles(held=[(1, ('Alpha', 'Charlie'))])
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(3.0, battles)
        self.assertTrue(self.director.given_up)
        self.assertEqual(self.tsu.pressed, ['down'])
        self.assertIn('again in', ' '.join(said.output))
        self.tsu.next_key, self.tsu.prev_key = 'down', 'up'  # the keys work again
        self.run_for(d.KEY_RETRY + 5, battles, start=3.1)
        self.assertEqual(self.tsu.on, 'Charlie')
        self.assertFalse(self.director.given_up)

    def test_the_players_own_keys_where_down_and_up_turn_nothing(self):
        self.tsu = FakeTsu(next_key='s', prev_key='w')
        pairs = (('down', 'up'), ('s', 'w'))
        self.director = AutoDirector(self.tsu.press, lambda: self.tsu.front, find_pairs=lambda: pairs)
        battles = FakeBattles(held=[(1, ('Alpha', 'Charlie'))])
        self.run_for(8.0, battles)
        self.assertEqual((self.tsu.on, self.tsu.pressed), ('Charlie', ['down', 's', 's']))

    def test_keys_changed_in_tsu_are_found_at_the_next_try(self):
        self.tsu = FakeTsu(next_key='s', prev_key='w')
        found = [(('down', 'up'),)]
        self.director = AutoDirector(self.tsu.press, lambda: self.tsu.front, find_pairs=lambda: found[0])
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)
        self.assertTrue(self.director.given_up)
        found[0] = (('s', 'w'),)
        self.run_for(d.KEY_RETRY + 3, battles, start=3.1)
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_the_keys_are_read_once_each_time_watching_begins(self):
        reads = []
        self.director = AutoDirector(
            self.tsu.press, lambda: self.tsu.front, find_pairs=lambda: reads.append(1) or (('down', 'up'),)
        )
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)
        self.assertEqual(len(reads), 1)
        self.run_for(1.0, battles, start=3.1, spectating=False)
        self.run_for(1.0, battles, start=4.2)
        self.assertEqual(len(reads), 2)

    def test_a_key_not_sent_is_tried_again_later(self):
        # The Mac without the Accessibility permission yet: nothing goes out until it is given.
        sent = []
        allowed = [False]

        def press(key):
            if not allowed[0]:
                return False
            sent.append(key)
            return self.tsu.press(key)

        self.director = AutoDirector(press, lambda: self.tsu.front)
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(2.0, battles)
        self.assertEqual(sent, [])
        self.assertTrue(self.director.given_up)
        allowed[0] = True
        self.run_for(d.KEY_RETRY + 4, battles, start=2.1)
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_says_once_why_it_waits(self):
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(3.0, battles, hud=True)
        waits = [line for line in said.output if 'waiting' in line]
        self.assertEqual(len(waits), 1)
        self.assertIn("TSU's own HUD shows", waits[0])
        self.assertEqual(self.tsu.pressed, [])
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(3.0, battles, start=3.1)
        self.assertIn('pressing again', ' '.join(said.output))
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_presses_towards_the_target_in_the_race_order_as_it_changes(self):
        # The user's AI race (2026-12-06): the car on camera had fallen one place behind the attacker it was
        # to reach, and the director went round the whole field with "next" instead of one "previous".
        battles = FakeBattles(held=[(4, ('Delta', 'Echo'))])
        self.run_for(14.0, battles)
        self.assertEqual(self.tsu.on, 'Echo')
        self.tsu.order = battles.order = ['Alpha', 'Bravo', 'Echo', 'Charlie', 'Delta']  # Echo passed two
        battles._held = [(1, ('Alpha', 'Bravo'))]
        self.tsu.pressed.clear()
        self.run_for(5.0, battles, start=14.1)
        self.assertEqual(self.tsu.on, 'Bravo')
        self.assertEqual(self.tsu.pressed, ['up'])  # one place up, not round the field

    def test_the_battle_of_the_highest_place_wherever_it_is(self):
        # The user (2026-12-07): the next battle wherever it is, not the nearest one.
        self.tsu.on = 'Delta'
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo')), (4, ('Delta', 'Echo'))])
        self.run_for(5.0, battles)
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_from_the_last_car_round_to_the_leader_in_one_press(self):
        # The user's AI race on build .98 (2026-12-06): P20 to P1 took 19 presses up instead of one down.
        self.tsu.on = 'Echo'
        battles = FakeBattles(held=[(1, ('Bravo', 'Alpha'))])
        self.run_for(3.0, battles)
        self.assertEqual((self.tsu.on, self.tsu.pressed), ('Alpha', ['down']))

    def test_a_far_battle_is_gone_to_at_once(self):
        cars = tuple(f'Car{i}' for i in range(20))
        self.tsu.order, self.tsu.on = list(cars), 'Car0'
        battles = FakeBattles(order=cars, held=[(10, ('Car9', 'Car10'))])  # 10 places away
        covered = False
        for i in range(int(10 / 0.1)):
            self.director.update(True, spectating(self.tsu.on), battles, i * 0.1)
            covered = covered or self.director.cover
        self.assertEqual(self.tsu.on, 'Car10')
        self.assertTrue(covered)  # behind the black cover

    def test_no_back_and_forth_where_tsus_order_differs(self):
        # The user's AI race (2026-12-06): two cars close together in another order in TSU than in TurboHUD's;
        # Up gave one, Down the other, 21 times, and the target was given up.
        battles = FakeBattles(order=('Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo'))
        self.tsu.order = ['Alpha', 'Bravo', 'Delta', 'Charlie', 'Echo']
        self.tsu.on = 'Echo'
        self.run_for(1.0, battles)  # keys learned on the way to the leader (round the end from Echo)
        self.tsu.on = self.director._last_seen = 'Bravo'  # put there as by the director
        self.director._target, self.director._shot_since = None, None
        battles._held = [(3, ('Bravo', 'Charlie'))]
        self.tsu.pressed.clear()
        self.run_for(4.0, battles, start=10.0)
        self.assertEqual(self.tsu.on, 'Charlie')
        self.assertLessEqual(len(self.tsu.pressed), 3)

    def test_a_move_past_several_cars_is_made_behind_the_cover(self):
        # The user (2026-12-06): the cars flashing past look ugly; behind a black cover it is one cut, as on TV.
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)  # keys learned on the way (one car: no cover)
        self.assertFalse(self.director.cover)
        self.director._target, self.director._shot_since = None, None
        battles._held = [(3, ('Charlie', 'Delta'))]  # two cars on from Bravo
        self.tsu.pressed.clear()
        covers = []
        for i in range(30):
            now = 10.0 + i * 0.05
            before = len(self.tsu.pressed)
            self.director.update(True, spectating(self.tsu.on), battles, now)
            covers.append((now, self.director.cover, len(self.tsu.pressed) > before))
        first_press = next(now for now, _c, pressed in covers if pressed)
        cover_from = next(now for now, cover, _p in covers if cover)
        self.assertGreaterEqual(first_press - cover_from, d.FADE - 1e-9)  # dark first, then the presses
        self.assertEqual(self.tsu.on, 'Delta')
        self.assertFalse(self.director.cover)  # there: the cover goes
        self.assertEqual(len(self.tsu.pressed), 2)

    def test_long_moves_a_few_seconds_apart_are_each_made_behind_the_cover(self):
        # The user's AI race (2026-12-22): 9 cars behind the cover, then 6 s later 10 cars all seen.
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)  # keys learned
        for start, held, target in (
            (10.0, ('Charlie', 'Delta'), 'Delta'),
            (14.0, ('Alpha', 'Bravo'), 'Bravo'),
        ):
            self.director._target, self.director._shot_since = None, None
            battles._held = [(1, held)]
            seen = []
            for i in range(30):
                before = len(self.tsu.pressed)
                covered = self.director.cover
                self.director.update(True, spectating(self.tsu.on), battles, start + i * 0.1)
                if len(self.tsu.pressed) > before:
                    seen.append(covered)
            self.assertEqual(self.tsu.on, target)
            self.assertEqual(seen, [True, True])  # two cars on, each press in the dark
            self.assertFalse(self.director.cover)

    def test_the_cover_goes_whatever_happens(self):
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)
        self.director._target, self.director._shot_since = None, None
        battles._held = [(3, ('Charlie', 'Delta'))]
        self.director.update(True, spectating(self.tsu.on), battles, 10.0)
        self.assertTrue(self.director.cover)
        self.director.update(False, spectating(self.tsu.on), battles, 10.1)  # turned off
        self.assertFalse(self.director.cover)

    def test_a_group_from_its_front_car_until_another_holds_the_front(self):
        # The user (2026-12-06, a three-car fight in a replay): stay with the car at the front of the group, and go
        # to the one that passed it only once it holds that place.
        self.tsu.on = 'Echo'
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo', 'Charlie'))], near={'Alpha', 'Bravo', 'Charlie'})
        self.run_for(5.0, battles)
        self.assertEqual(self.tsu.on, 'Alpha')  # the front car, not the one behind it
        swapped = ['Bravo', 'Alpha', 'Charlie', 'Delta', 'Echo']
        self.tsu.order = swapped
        battles.order, battles._held = tuple(swapped), [(1, ('Bravo', 'Alpha', 'Charlie'))]
        self.run_for(d.FRONT_HOLD - 1, battles, start=5.1)  # passed, not yet held
        self.tsu.order = list(CARS)
        battles.order, battles._held = CARS, [(1, ('Alpha', 'Bravo', 'Charlie'))]
        self.run_for(2.0, battles, start=7.5)  # taken back at once: nothing moves
        self.assertEqual(self.tsu.on, 'Alpha')
        self.tsu.order = swapped
        battles.order, battles._held = tuple(swapped), [(1, ('Bravo', 'Alpha', 'Charlie'))]
        self.run_for(d.FRONT_HOLD + 2, battles, start=10.0)  # held: the camera goes to the new front car
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_the_cover_once_a_move_and_never_longer_than_its_most(self):
        # The user's replay on build .101 (2026-12-06): a car not reached kept the screen black for 20 s and more.
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)  # keys learned
        self.director._target, self.director._shot_since = None, None
        battles._held = [(3, ('Charlie', 'Ghost'))]  # a car TSU's camera never reaches
        battles.order = ('Alpha', 'Bravo', 'Charlie', 'Ghost', 'Delta', 'Echo')
        dark = 0.0
        for i in range(400):
            self.director.update(True, spectating(self.tsu.on), battles, 10.0 + i * 0.1)
            dark += 0.1 if self.director.cover else 0.0
        self.assertLessEqual(dark, d.COVER_MOST + 0.2)

    def stuck(self, blocked):
        """Bravo on screen, the keys known, then a battle of Charlie's; `blocked(target)`: TSU takes no key."""
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)
        self.assertEqual(self.tsu.on, 'Bravo')
        turn = self.tsu.press

        def press(key):
            if blocked(self.director._target[0]):
                self.tsu.pressed.append(key)
                return True
            return turn(key)

        self.director.press = press
        self.director._target, self.director._shot_since = None, None
        self.tsu.pressed.clear()
        battles._held = [(2, ('Bravo', 'Charlie'))]
        return battles

    def test_a_car_the_camera_does_not_move_to_is_left_after_a_few_presses(self):
        # An online race spectated on 2026-12-18: 11 s of presses for a car about to drop out.
        battles = self.stuck(lambda target: target == 'Charlie')
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(d.IGNORED_MOST * d.PRESS_WAIT + 2.0, battles, start=10.0)
        self.assertIn('Charlie not reached', '\n'.join(said.output))
        self.assertEqual(self.tsu.pressed[: d.IGNORED_MOST], ['down'] * d.IGNORED_MOST)
        self.assertNotIn(self.tsu.on, ('Bravo', 'Charlie'))  # on another car within a few seconds
        self.assertFalse(self.director.given_up)

    def test_keys_not_taken_at_all_are_tried_again_later_and_no_car_is_left_out(self):
        self.held_back = True
        battles = self.stuck(lambda target: self.held_back)
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(2 * d.IGNORED_MOST * (d.PRESS_WAIT + 0.1) + 1.0, battles, start=10.0)
        self.assertIn('again in', '\n'.join(said.output))
        self.assertTrue(self.director.given_up)
        self.assertEqual(len(self.tsu.pressed), 2 * d.IGNORED_MOST)  # two cars tried, then a rest
        self.assertEqual(self.director._unreached, {})
        self.held_back = False
        self.run_for(d.KEY_RETRY + 4.0, battles, start=18.0)
        self.assertEqual(self.tsu.on, 'Charlie')

    def test_goes_the_shorter_way_round_once_it_knows_the_order(self):
        battles = FakeBattles(held=[(4, ('Delta', 'Echo'))])
        self.run_for(14.0, battles)  # Alpha to Echo: 4 presses of down, learning the order
        self.assertEqual(self.tsu.on, 'Echo')
        battles._held = [(1, ('Alpha', 'Bravo'))]
        self.tsu.pressed.clear()
        # Echo to Bravo once that battle is over: on 2 round the end (TSU wraps from the last car to the leader), not
        # back 3.
        self.run_for(d.BATTLE_OVER + 4, battles, start=14.1)
        self.assertEqual(self.tsu.on, 'Bravo')
        self.assertEqual(self.tsu.pressed, ['down', 'down'])
        battles._held = [(3, ('Charlie', 'Alpha'))]
        self.tsu.pressed.clear()
        self.run_for(
            d.BATTLE_OVER + 4, battles, start=40.0
        )  # Bravo to Alpha: back one, known from the presses
        self.assertEqual(self.tsu.on, 'Alpha')
        self.assertEqual(self.tsu.pressed, ['up'])

    def test_a_shot_lasts_its_least_then_the_field_in_turn(self):
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))])
        self.run_for(2.0, battles)
        self.assertEqual(self.tsu.on, 'Delta')
        battles._held = [(1, ('Alpha', 'Bravo'))]  # a higher battle at once: the shot lasts first
        self.run_for(d.SHOT_MIN - 4, battles, start=2.1)
        self.assertEqual(self.tsu.on, 'Delta')
        self.run_for(8.0, battles, start=d.SHOT_MIN - 1.8)
        self.assertEqual(self.tsu.on, 'Bravo')
        battles._held = []  # no battle: the round of the field, from the leader (the user, 2026-12-06)
        self.run_for(d.SHOT_MIN + d.BATTLE_OVER + 3, battles, start=30.0)
        self.assertEqual(self.tsu.on, 'Alpha')

    def test_a_battle_shot_stays_while_its_car_still_fights_whatever_other_battles(self):
        # The user (2026-12-07): stay with the battle shown, though another goes on, until it is clear the overtake
        # will not happen; then another battle.
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))], near={'Charlie', 'Delta'})
        self.run_for(2.0, battles)
        self.assertEqual(self.tsu.on, 'Delta')
        battles._held = [(1, ('Alpha', 'Bravo')), (3, ('Charlie', 'Delta'))]  # a higher one while it goes on
        self.run_for(20.0, battles, start=2.1)
        self.assertEqual(self.tsu.on, 'Delta')  # stays while it fights
        battles._held, battles.near = [(1, ('Alpha', 'Bravo'))], {'Alpha', 'Bravo'}  # that fight over
        self.run_for(d.BATTLE_OVER - 1, battles, start=23.0)
        self.assertEqual(self.tsu.on, 'Delta')  # not at once: a gap may close again
        self.run_for(4.0, battles, start=23.0 + d.BATTLE_OVER)
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_a_battle_shot_ends_after_its_time_without_a_swap(self):
        # The user's Mac replay (2026-12-07): two minutes on the fight for P1; at most 45 s, and from 2026-12-11 30 s
        # with no swap of places.
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))], near={'Charlie', 'Delta'})
        self.run_for(2.0, battles)
        self.assertEqual(self.tsu.on, 'Delta')
        battles._held.append((1, ('Alpha', 'Bravo')))
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(d.NO_SWAP + 3, battles, start=2.1)
        self.assertEqual(self.tsu.on, 'Bravo')
        self.assertIn('no swap of places in 30 s', ' '.join(said.output))
        # Not back to it at once though it still fights: the other battle over, the field instead of Delta.
        battles._held = [(3, ('Charlie', 'Delta'))]
        battles.near = {'Charlie', 'Delta'}
        self.run_for(20.0, battles, start=60.0)  # within a minute of its end
        self.assertNotEqual(self.tsu.on, 'Delta')

    def test_a_battle_shot_ends_once_the_position_is_established(self):
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))], near={'Charlie', 'Delta'})
        self.run_for(14.0, battles)
        self.assertEqual(self.tsu.on, 'Delta')
        # Delta passes Charlie and keeps P3.
        self.tsu.order = battles.order = ['Alpha', 'Bravo', 'Delta', 'Charlie', 'Echo']
        battles._held = [(3, ('Delta', 'Charlie'))]
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(d.POSITION_HELD + 3, battles, start=14.1)
        self.assertIn('P3 established', ' '.join(said.output))
        self.assertNotEqual(self.tsu.on, 'Delta')

    def test_a_pass_undone_establishes_nothing(self):
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))], near={'Charlie', 'Delta'})
        self.run_for(14.0, battles)
        self.tsu.order = battles.order = ['Alpha', 'Bravo', 'Delta', 'Charlie', 'Echo']
        self.run_for(d.POSITION_HELD - 2, battles, start=14.1)
        self.tsu.order = battles.order = list(CARS)  # Charlie back ahead
        self.run_for(d.POSITION_HELD + 2, battles, start=17.5)
        self.assertEqual(self.tsu.on, 'Delta')

    def test_places_swapping_keep_the_battle_shot_on(self):
        # The user (2026-12-11): the camera moves on once the places have not swapped for 30 s.
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))], near={'Charlie', 'Delta'})
        swapped = ['Alpha', 'Bravo', 'Delta', 'Charlie', 'Echo']
        self.run_for(20.0, battles)
        self.tsu.order = battles.order = swapped  # Delta by, and back before the place is established
        self.run_for(2.0, battles, start=20.1)
        self.tsu.order = battles.order = list(CARS)
        self.run_for(20.0, battles, start=22.2)
        self.tsu.order = battles.order = swapped
        self.run_for(2.0, battles, start=42.3)
        self.tsu.order = battles.order = list(CARS)
        self.run_for(25.0, battles, start=44.4)  # 30 s from the start long past, not from the last swap
        self.assertEqual(self.tsu.on, 'Delta')
        battles._held.append((1, ('Alpha', 'Bravo')))
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(8.0, battles, start=69.5)  # 30 s with no swap since 44.4
        self.assertIn('no swap of places', ' '.join(said.output))
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_a_hot_battle_elsewhere_takes_the_camera(self):
        # The user (2026-12-07): a battle about to happen, 0.1 s apart, is gone to and stayed with.
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))], near={'Charlie', 'Delta', 'Alpha', 'Bravo'})
        self.run_for(2.0, battles)
        self.assertEqual(self.tsu.on, 'Delta')
        battles._held.append((1, ('Alpha', 'Bravo')))
        battles.gaps = {('Alpha', 'Bravo'): 0.08}
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(d.HOT_LEAST + 2, battles, start=2.1)
        self.assertEqual(self.tsu.on, 'Bravo')
        self.assertIn('0.08 s apart', ' '.join(said.output))
        battles.gaps = {('Charlie', 'Delta'): 0.05}  # another hot one: the hot shot is kept
        self.run_for(10.0, battles, start=10.0)
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_a_battle_not_hot_waits_for_the_shot(self):
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))], near={'Charlie', 'Delta'})
        self.run_for(2.0, battles)
        battles._held.append((1, ('Alpha', 'Bravo')))
        battles.gaps = {('Alpha', 'Bravo'): 0.3}
        self.run_for(20.0, battles, start=2.1)
        self.assertEqual(self.tsu.on, 'Delta')

    def test_a_battle_shot_stays_while_its_car_is_still_close_though_no_longer_a_battle(self):
        # The user's AI race on build .99 (2026-12-06): every battle shot ended after its 12 s.
        battles = FakeBattles(held=[(3, ('Charlie', 'Delta'))])
        self.director._round_started = True  # the round of the field goes on from the car shown
        self.run_for(2.0, battles)
        self.assertEqual(self.tsu.on, 'Delta')
        battles._held, battles.near = [], {'Charlie', 'Delta'}  # the gap no longer shrinks
        self.run_for(20.0, battles, start=2.1)
        self.assertEqual(self.tsu.on, 'Delta')
        battles.near = set()  # apart for a moment: still the battle
        self.run_for(d.BATTLE_OVER - 2, battles, start=22.2)
        battles.near = {'Charlie', 'Delta'}
        self.run_for(2.0, battles, start=26.0)
        self.assertEqual(self.tsu.on, 'Delta')
        battles.near = set()  # apart for good: the round of the field goes on
        self.run_for(d.BATTLE_OVER + 3, battles, start=30.0)
        self.assertEqual(self.tsu.on, 'Echo')

    def test_the_round_of_the_field_passes_by_a_car_shown_a_moment_ago(self):
        # The user's AI race on build .99 (2026-12-06): a battle came and went, and the camera went to and fro
        # between the attacker and the car behind it every 12 s.
        self.tsu.on = 'Delta'
        battles = FakeBattles()
        self.director._round_started = True
        self.run_for(3.0, battles)
        self.assertEqual(self.tsu.on, 'Echo')  # the next car down
        battles._held = [(3, ('Charlie', 'Delta'))]
        self.run_for(d.SHOT_QUIET, battles, start=3.1)
        self.assertEqual(self.tsu.on, 'Delta')
        battles._held = []  # over: not back to Echo, shown a moment ago
        self.run_for(d.SHOT_MIN + 1, battles, start=d.SHOT_QUIET + 3.2)
        self.assertEqual(self.tsu.on, 'Alpha')

    def test_a_one_car_cut_that_misses_goes_on_behind_the_cover(self):
        # The user's AI race on build .99 (2026-12-06): TSU had two close cars the other way round, and nine cars
        # flashed past on a one-car move.
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)  # keys learned
        self.director._target, self.director._shot_since = None, None
        self.tsu.order = ['Alpha', 'Bravo', 'Delta', 'Charlie', 'Echo']  # TSU: Delta ahead of Charlie
        battles._held = [(2, ('Bravo', 'Charlie'))]
        self.tsu.pressed.clear()
        presses = []
        for i in range(60):
            now = 10.0 + i * 0.05
            before = len(self.tsu.pressed)
            self.director.update(True, spectating(self.tsu.on), battles, now)
            if len(self.tsu.pressed) > before:
                presses.append((now, self.director.cover))
        self.assertEqual(self.tsu.on, 'Charlie')
        self.assertFalse(presses[0][1])  # one car: a plain cut
        self.assertTrue(all(cover for _now, cover in presses[1:]))  # missed: the rest in the dark
        self.assertGreaterEqual(presses[1][0] - presses[0][0], d.FADE)
        self.assertFalse(self.director.cover)

    def watch_a_field(self, order, seconds, **state):
        """20 cars, the race order naming only `order`: [(time, behind the cover)] of the presses, the dark seconds."""
        self.tsu.order = [f'Car {i:02}' for i in range(20)]
        self.tsu.on = 'Car 07'
        presses, dark = [], 0.0
        for i in range(int(seconds / 0.05)):
            before = len(self.tsu.pressed)
            self.director.update(
                True, spectating(self.tsu.on, replay=True), FakeBattles(order=order), i * 0.05
            )
            dark += 0.05 if self.director.cover else 0.0
            if len(self.tsu.pressed) > before:
                presses.append((i * 0.05, self.director.cover))
        return presses, dark

    def test_the_tries_after_a_miss_are_never_seen(self):
        # The user's arena replays (2026-12-23): a car not reached, and the tries after it ran through the field
        # uncovered for as long as it went on.
        for order in (('Car 03', 'Car 13'), ('Car 03', 'Ghost'), ('Ghost', 'Spook')):
            with self.subTest(order=order):
                self.setUp()
                presses, dark = self.watch_a_field(order, 120)
                seen = [at for at, covered in presses if not covered]
                self.assertTrue(all(b - a >= d.STAY for a, b in itertools.pairwise(seen)), seen)
                self.assertLess(len(presses), 60)  # it gives up, and stays where it is
                self.assertLess(dark, 10.0)

    def test_in_an_arena_event_tsus_next_car_every_20_s(self):
        self.tsu.order = [f'Car {i:02}' for i in range(20)]
        self.tsu.on = 'Car 07'
        battles = FakeBattles(order=('Car 03', 'Car 13'), held=[(1, ('Car 03', 'Car 13'))])
        seen = []
        for i in range(int(90 / 0.1)):
            state = spectating(self.tsu.on, replay=True)
            state.arena = 'collector'
            self.director.update(True, state, battles, i * 0.1)
            self.assertFalse(self.director.cover)
            if not seen or seen[-1] != self.tsu.on:
                seen.append(self.tsu.on)
        self.assertEqual(seen, ['Car 07', 'Car 08', 'Car 09', 'Car 10', 'Car 11'])
        self.assertEqual(self.tsu.pressed, ['down'] * 4)

    def soccer(self, places, scorer=None):
        from turbohud.core.soccer import Goal, SoccerView

        state = spectating(self.tsu.on, replay=True)
        state.arena, state.balls = 'soccer', ((0.0, 92.0, 0.0, 0.0, 0.0),)
        state.players = [SimpleNamespace(name=n, position=(x, 0.0), velocity=None) for n, x in places.items()]
        fresh = Goal(1, 5, scorer) if scorer is not None else None
        state.soccer = SoccerView((), fresh=fresh, order=tuple(self.tsu.order))
        return state

    def test_in_a_soccer_match_the_car_nearest_to_the_ball_then_the_scorer(self):
        places = {'Alpha': 90.0, 'Bravo': 60.0, 'Charlie': 5.0, 'Delta': 50.0, 'Echo': 70.0}
        for i in range(50):
            self.director.update(True, self.soccer(places), None, i * 0.05)
            self.assertFalse(self.director.cover)  # the play goes on: never dark
        self.assertEqual((self.tsu.on, self.tsu.pressed), ('Charlie', ['down', 'down']))
        self.tsu.order = [
            'Echo',
            'Alpha',
            'Bravo',
            'Charlie',
            'Delta',
        ]  # Echo scored: first in TSU's ranking now
        for i in range(50, 90):
            self.director.update(True, self.soccer(places, 'Echo'), None, i * 0.05)
        self.assertEqual(
            (self.tsu.on, self.tsu.pressed[2:]), ('Echo', ['down', 'down'])
        )  # the shorter way round
        for i in range(90, 190):  # called out no longer: back to the ball
            self.director.update(True, self.soccer(places), None, i * 0.05)
        self.assertEqual(self.tsu.on, 'Charlie')

    def test_in_a_soccer_match_an_own_goal_keeps_to_the_ball_and_a_car_not_reached_is_left(self):
        places = dict.fromkeys(('Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo'), 80.0) | {'Alpha': 2.0}
        for i in range(60):
            self.director.update(True, self.soccer(places, ''), None, i * 0.05)
        self.assertEqual(self.tsu.pressed, [])
        places = {**places, 'Ghost': 0.0, 'Alpha': 80.0}  # TSU's keys pass it by
        for i in range(60, 200):
            self.director.update(True, self.soccer(places), None, i * 0.05)
        self.assertLessEqual(len(self.tsu.pressed), 12)

    def test_in_an_arena_event_keys_not_taken_are_tried_again_later(self):
        self.director.keys_known = True
        self.director.press = lambda key: self.tsu.pressed.append(key) or True
        for i in range(int(60 / 0.1)):
            state = spectating('Alpha', replay=True)
            state.arena = 'tag'
            self.director.update(True, state, FakeBattles(), i * 0.1)
        self.assertTrue(3 <= len(self.tsu.pressed) <= 18, len(self.tsu.pressed))

    def test_without_battles_the_field_from_the_leader_20_s_each(self):
        # The user (2026-12-06): no battle, then P1 to the last car, about 20 s on each, as a TV director.
        self.tsu.on = 'Charlie'
        battles = FakeBattles()
        seen = []
        for i in range(int(110 / 0.1)):
            self.director.update(True, spectating(self.tsu.on), battles, i * 0.1)
            if not seen or seen[-1] != self.tsu.on:
                seen.append(self.tsu.on)
        start = seen.index('Alpha')  # reached behind the cover (Bravo passed unseen)
        self.assertEqual(seen[start:], ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Alpha'])

    def test_with_no_battle_the_field_from_the_top_class_down(self):
        # The user (2026-12-07): with no battle, from the top class down the list.
        classes = {'Alpha': 'GT3', 'Bravo': 'LMP', 'Charlie': 'GT3', 'Delta': 'LMP', 'Echo': 'GT3'}
        battles = FakeBattles(classes=classes)
        seen = []
        for i in range(int((5 * d.SHOT_QUIET + 10) / 0.1)):
            self.director.update(True, spectating(self.tsu.on), battles, i * 0.1)
            if self.director._shot_since is not None and (not seen or seen[-1] != self.tsu.on):
                seen.append(self.tsu.on)  # the shots, not the cars passed behind the cover
        self.assertEqual(seen[:5], ['Bravo', 'Delta', 'Alpha', 'Charlie', 'Echo'])

    def test_a_battle_of_any_class_by_its_place(self):
        classes = {'Alpha': 'GT3', 'Bravo': 'GT3', 'Charlie': 'LMP', 'Delta': 'LMP', 'Echo': 'LMP'}
        self.tsu.on = 'Echo'
        battles = FakeBattles(
            held=[(1, ('Alpha', 'Bravo')), (3, ('Charlie', 'Delta'))],
            classes=classes,
            near={'Alpha', 'Bravo'},
        )
        self.run_for(5.0, battles)
        self.assertEqual(self.tsu.on, 'Bravo')  # the highest place, though in the lower class
        self.run_for(20.0, battles, start=5.1)
        self.assertEqual(self.tsu.on, 'Bravo')  # and kept while it fights (within NO_SWAP)

    def test_never_the_pace_car(self):
        # The user's replay (2026-12-06): PACECAR 1 was taken for P1.
        battles = FakeBattles(order=('PACECAR 1', 'Bravo', 'Charlie', 'Delta', 'Echo'))
        self.tsu.order = ['PACECAR 1', 'Bravo', 'Charlie', 'Delta', 'Echo']
        self.tsu.on = 'Delta'
        seen = []
        for i in range(int(150 / 0.1)):
            self.director.update(True, spectating(self.tsu.on), battles, i * 0.1)
            if self.director._shot_since is not None and (not seen or seen[-1] != self.tsu.on):
                seen.append(self.tsu.on)
        self.assertNotIn('PACECAR 1', seen)
        self.assertIn('Bravo', seen)

    def test_left_alone_when_the_player_turns_the_camera(self):
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles)
        self.assertEqual(self.tsu.on, 'Bravo')
        self.tsu.on = 'Echo'  # by hand
        self.tsu.pressed.clear()
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(d.HANDS_OFF - 1, battles, start=20.0)
        self.assertEqual((self.tsu.on, self.tsu.pressed), ('Echo', []))
        self.assertIn('turned by hand', '\n'.join(said.output))
        self.run_for(3.0, battles, start=20.0 + d.HANDS_OFF + 0.5)
        self.assertEqual(self.tsu.on, 'Bravo')

    def test_in_a_replay_only_down_and_up_never_right(self):
        # The user's replay on build .101 (2026-12-06): Right fast-forwarded the replay while TSU's replay
        # controls showed; once they were gone, Down went to the next car.
        self.tsu = FakeTsu(next_key='down', prev_key='up')
        self.director = AutoDirector(self.tsu.press, lambda: self.tsu.front)
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles, replay=True, spectating=False)
        self.assertEqual((self.tsu.on, self.tsu.pressed), ('Bravo', ['down']))
        battles._held, battles.near = [(2, ('Charlie', 'Delta'))], {'Charlie', 'Delta'}
        self.director._target, self.director._shot_since = None, None
        self.run_for(30.0, battles, start=10.0, replay=True, spectating=False)
        self.assertEqual(self.tsu.on, 'Delta')
        self.assertNotIn('right', self.tsu.pressed)

    def test_in_a_replay_it_tries_the_keys_again_while_its_controls_take_them(self):
        # The user (2026-12-06): TSU's replay controls (pause, fast forward) take the keys while they show.
        self.tsu = FakeTsu(next_key='down', prev_key='up')
        working = self.tsu.press
        self.tsu.press = lambda key: self.tsu.pressed.append(key) or True  # the controls show: nothing turns
        self.director = AutoDirector(lambda key: self.tsu.press(key), lambda: self.tsu.front)
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        with self.assertLogs('turbohud.core.director', 'INFO') as said:
            self.run_for(4.0, battles, replay=True, spectating=False)
        self.assertIn('again in', ' '.join(said.output))
        self.assertTrue(self.director.given_up)
        self.tsu.press = working  # the controls gone
        self.run_for(d.KEY_RETRY + 5, battles, start=4.1, replay=True, spectating=False)
        self.assertEqual(self.tsu.on, 'Bravo')
        self.assertFalse(self.director.given_up)

    def test_in_a_replay_its_control_bar_is_clicked_away_before_the_keys(self):
        # The user (2026-12-07): TSU's replay control bar stayed and took the keys; a left click closes it.
        self.tsu = FakeTsu(next_key='down', prev_key='up')
        clicks = []
        self.director = AutoDirector(
            self.tsu.press, lambda: self.tsu.front, click=lambda: clicks.append(1) or True
        )
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(1.0, battles, replay=True, spectating=False, controls=True)
        self.assertEqual((len(clicks), self.tsu.pressed), (1, []))  # one click, no key while it shows
        self.run_for(1.0, battles, start=1.1, replay=True, spectating=False, controls=True)
        self.assertEqual(len(clicks), 2)  # again once BAR_CLICK_GAP is over
        self.run_for(3.0, battles, start=2.2, replay=True, spectating=False, controls=False)
        self.assertEqual((len(clicks), self.tsu.on), (2, 'Bravo'))  # gone: the keys

    def test_never_without_the_option_tsu_in_front_its_hud_hidden_a_replay_paused_or_driving(self):
        battles = FakeBattles(held=[(1, ('Alpha', 'Bravo'))])
        self.run_for(3.0, battles, wanted=False)
        self.run_for(3.0, battles, hud=True)  # TSU's own HUD in the way
        self.run_for(3.0, battles, replay=True, paused=True)
        self.run_for(3.0, battles, spectating=False)  # driving
        self.tsu.front = False
        self.run_for(3.0, battles)
        self.assertEqual(self.tsu.pressed, [])
        self.assertFalse(AutoDirector(None, None).available)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class CoverWindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_fades_in_while_wanted_and_out_after_then_hides(self):
        from turbohud.overlay.window import CoverWindow

        cover = CoverWindow(SimpleNamespace(), 0.25)
        place = (0, 0, 640, 360)
        cover.step(True, place, [], 0.0)
        self.assertTrue(cover.isVisible())
        cover.step(True, place, [], 0.125)
        self.assertAlmostEqual(cover.level, 0.5)
        cover.step(True, place, [], 0.3)
        self.assertEqual(cover.level, 1.0)
        cover.step(False, place, [], 0.425)
        self.assertAlmostEqual(cover.level, 0.5)
        cover.step(False, place, [], 0.6)
        self.assertEqual(cover.level, 0.0)
        self.assertFalse(cover.isVisible())
        cover.close()

    def test_on_the_mac_faded_out_it_gives_back_its_surfaces_and_shows_again(self):
        # Measured on the Mac on 2026-12-11: a hidden window kept its drawing surfaces (about 130 MB full screen).
        from PySide6.QtCore import Qt

        from turbohud.overlay.window import CoverWindow

        placed = []
        native = SimpleNamespace(frees_hidden=True, place_below=lambda window, below: placed.append(window))
        cover = CoverWindow(native, 0.25)
        self.addCleanup(cover.close)
        place = (0, 0, 640, 360)
        cover.step(True, place, [], 0.0)
        cover.step(False, place, [], 0.5)
        self.assertFalse(cover.isVisible())
        self.assertFalse(cover.testAttribute(Qt.WA_WState_Created))  # its native window given back
        cover.step(True, place, [], 1.0)
        self.assertTrue(cover.isVisible())
        self.assertEqual(cover.geometry().getRect(), place)
        self.assertEqual(len(placed), 2)  # above TSU and below the HUD again, each time it shows
        kept = CoverWindow(SimpleNamespace(), 0.25)  # elsewhere: kept as before
        self.addCleanup(kept.close)
        kept.step(True, place, [], 0.0)
        kept.step(False, place, [], 0.5)
        self.assertTrue(kept.testAttribute(Qt.WA_WState_Created))

    def test_on_the_mac_a_section_the_canvas_draws_gives_back_its_window_and_shows_in_move_mode(self):
        from PySide6.QtCore import Qt

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        drawn = []
        native = SimpleNamespace(frees_hidden=True, raise_window=lambda window: 'test')
        window = SectionWindow(native, Theme(), next(s for s in RACE_SECTIONS if s.name == 'fuel'))
        self.addCleanup(window.close)
        window.setGeometry(100, 100, 200, 40)
        window.canvas = SimpleNamespace(redraw=drawn.append)
        window.show_on_top()  # locked: the canvas draws it
        self.assertFalse(window.isVisible())
        self.assertFalse(window.testAttribute(Qt.WA_WState_Created))
        window.update()
        self.assertEqual(drawn, [window])  # still drawn, on the canvas
        window.locked = False  # move mode: its own window again, where it was
        window.show_on_top()
        self.assertTrue(window.isVisible())
        self.assertEqual(window.geometry().getRect(), (100, 100, 200, 40))

    def test_a_shown_window_is_never_freed(self):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QWidget

        from turbohud.overlay.window import free_hidden

        window = QWidget()
        self.addCleanup(window.close)
        window.show()
        free_hidden(window, SimpleNamespace(frees_hidden=True))
        self.assertTrue(window.isVisible() and window.testAttribute(Qt.WA_WState_Created))


class OptionTest(unittest.TestCase):
    def test_off_by_default_and_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(load_settings(path).auto_director)
            save_settings(path, Settings(auto_director=True))
            self.assertTrue(load_settings(path).auto_director)
            path.write_text(json.dumps({'auto_director': 'yes'}))
            self.assertFalse(load_settings(path).auto_director)


@unittest.skipUnless(sys.platform == 'win32', 'Windows only')
class WindowsTest(unittest.TestCase):
    def test_the_arrow_keys_by_scan_code_as_extended_keys(self):
        from turbohud.overlay import windows

        inputs = windows.key_inputs(*windows.ARROW_KEYS['right'])
        self.assertEqual([i.u.ki.wScan for i in inputs], [0x4D, 0x4D])
        down = windows.KEYEVENTF_SCANCODE | windows.KEYEVENTF_EXTENDEDKEY
        self.assertEqual([i.u.ki.dwFlags for i in inputs], [down, down | windows.KEYEVENTF_KEYUP])

    def test_shift_5_held_together(self):
        from turbohud.overlay import windows

        inputs = windows.chord_inputs(windows.chord_keys('shift+5'))
        self.assertEqual(
            [i.u.ki.wScan for i in inputs], [0x2A, 0x06, 0x06, 0x2A]
        )  # Shift down, 5, 5 up, Shift up
        up = [bool(i.u.ki.dwFlags & windows.KEYEVENTF_KEYUP) for i in inputs]
        self.assertEqual(up, [False, False, True, True])

    def test_shift_5_is_held_across_frames(self):
        # The user (2026-12-07): all four sent at once, TSU took only 5 (Shift was up again when it handled it).
        from turbohud.overlay import windows

        steps = list(windows.chord_inputs(windows.chord_keys('shift+5')))
        sent, slept = [], []
        took = windows.send_steps(
            'shift+5', steps, send=lambda item: sent.append(item.u.ki.wScan) or 1, sleep=slept.append
        )
        self.assertTrue(took)
        self.assertEqual(sent, [0x2A, 0x06, 0x06, 0x2A])
        self.assertEqual(slept, [windows.CHORD_STEP] * 3)  # a pause between every two

    def test_shift_5_not_sent_lets_every_key_go_and_says_so(self):
        # One event refused: the rest still go (Shift never left held), and False, so the director tries again.
        from turbohud.overlay import windows

        steps = list(windows.chord_inputs(windows.chord_keys('shift+5')))
        sent = []

        def send(item):
            sent.append(item.u.ki.wScan)
            return 0 if len(sent) == 2 else 1

        with self.assertLogs('turbohud', 'INFO'):
            took = windows.send_steps('shift+5', steps, send=send, sleep=lambda _: None)
        self.assertFalse(took)
        self.assertEqual(sent, [0x2A, 0x06, 0x06, 0x2A])


LAP = 60.0  # seconds a lap, in the finish tests' race
LINES = 4  # checkpoints a lap, the start line the first
LAPS = 3


def car(name, behind, clock, laps=LAPS):
    """A car `behind` seconds after the leader at every line, at race `clock` (seconds): its checkpoints as TSU's,
    per lap from its start line (0.1 ms), and finished once it is over the line after `laps` laps."""
    units = d.UNITS_PER_SECOND
    checkpoints = []
    for lap in range(laps + 1):
        passed = [
            round((behind + lap * LAP + line * LAP / LINES) * units)
            for line in range(LINES if lap < laps else 1)
            if behind + lap * LAP + line * LAP / LINES <= clock
        ]
        if not passed:
            break
        checkpoints.append(tuple(passed))
    finished = len(checkpoints) > laps
    return SimpleNamespace(
        name=name,
        finished=finished,
        checkpoints=tuple(checkpoints),
        laps_completed=len(checkpoints) - 1,
        passed=tuple(itertools.chain.from_iterable(checkpoints)),
        position=None,
        finish_time=checkpoints[laps][0] if finished else None,
    )


def race_state(clock, followed, behind, laps=LAPS, time_limit=0):
    """The finish tests' race at `clock` seconds, the camera on `followed`; `behind`: {name: seconds behind}."""
    return SimpleNamespace(
        spectating=True,
        replay=False,
        followed=followed,
        native_hud=False,
        paused=False,
        replay_controls=None,
        hotlapping=False,
        on_a_track=True,
        gates=(),
        clock=round(clock * d.UNITS_PER_SECOND),
        laps_to_finish=laps,
        time_limit=round(time_limit * d.UNITS_PER_SECOND),
        players=tuple(
            car(name, gap, clock, laps or 10 * LAPS) for name, gap in behind.items()
        ),  # timed: laps on
    )


BEHIND = {
    'Alpha': 0.0,
    'Bravo': 3.0,
    'Charlie': 10.0,
    'Delta': 10.5,
    'Echo': 30.0,
}  # seconds behind the leader


class FinishTest(unittest.TestCase):
    """The camera at the finish (the user, 2026-12-08): from 30 s before the leader's finish the leader or a battle,
    from 7 s the leader, 1.6 s on the winner over the line, then a battle, else a car about to finish."""

    def setUp(self):
        self.behind = dict(BEHIND)
        self.tsu = FakeTsu()
        self.director = AutoDirector(self.tsu.press, lambda: self.tsu.front)

    def run_race(self, start, end, held=(), near=(), step=0.1):
        for i in range(int((end - start) / step) + 1):
            clock = start + i * step
            state = race_state(clock, self.tsu.on, self.behind)
            order = tuple(p.name for p in state.players if not p.finished)  # finished cars: past TSU's keys
            self.director.update(True, state, FakeBattles(order=order, held=held, near=near), clock)

    def test_the_time_to_the_finish(self):
        from turbohud.core.race import seconds_to_finish, seconds_to_line

        state = race_state(150.0, 'Alpha', self.behind)
        alpha, bravo = state.players[0], state.players[1]
        self.assertAlmostEqual(
            seconds_to_line(alpha, state.clock), 30.0
        )  # its last lap from 45 s on: 15 s a line
        self.assertAlmostEqual(seconds_to_finish(state, alpha), 30.0)  # on its last lap
        self.assertAlmostEqual(seconds_to_finish(state, bravo), 33.0)
        early = race_state(70.0, 'Alpha', self.behind)
        self.assertAlmostEqual(
            seconds_to_finish(early, early.players[0]), 110.0
        )  # this lap's rest and one more
        timed = race_state(70.0, 'Alpha', self.behind, laps=0, time_limit=100.0)
        self.assertAlmostEqual(
            seconds_to_finish(timed, timed.players[0]), 50.0
        )  # time runs out in lap 2: its end
        timed = race_state(30.0, 'Alpha', self.behind, laps=0, time_limit=100.0)
        self.assertIsNone(seconds_to_finish(timed, timed.players[0]))  # no lap done: no pace to go by
        over = race_state(181.0, 'Alpha', self.behind)
        self.assertEqual(seconds_to_finish(over, over.players[0]), 0.0)
        self.assertAlmostEqual(
            seconds_to_finish(over, over.players[2]), 9.0
        )  # the winner in: its next crossing
        self.assertIsNone(
            seconds_to_finish(race_state(150.0, 'Alpha', self.behind, laps=0), alpha)
        )  # no limit

    def test_the_leader_from_30_s_out_without_a_battle(self):
        self.run_race(100.0, 149.0)  # the round of the field: on another car by now
        self.assertNotEqual(self.tsu.on, 'Alpha')
        self.run_race(149.1, 152.0)  # the leader 30 s from the finish: there at once, its least not waited
        self.assertEqual(self.tsu.on, 'Alpha')
        self.run_race(152.1, 175.0)
        self.assertEqual(self.tsu.on, 'Alpha')  # stays

    def test_a_battle_from_30_s_out_until_7_s(self):
        held, near = [(3, ('Charlie', 'Delta'))], {'Delta', 'Charlie'}
        self.run_race(140.0, 172.5, held, near)
        self.assertEqual(self.tsu.on, 'Delta')  # the battle, past the 45 s it may last otherwise
        self.run_race(172.6, 175.0, held, near)
        self.assertEqual(self.tsu.on, 'Alpha')  # the leader 7 s from the finish, whatever else

    def test_on_the_winner_a_moment_then_a_battle(self):
        held, near = [(3, ('Charlie', 'Delta'))], {'Delta', 'Charlie'}
        self.run_race(170.0, 181.4, held, near)
        self.assertEqual(self.tsu.on, 'Alpha')  # over the line at 180: on them still
        self.run_race(181.5, 184.0, held, near)
        self.assertEqual(self.tsu.on, 'Delta')  # then the battle

    def test_after_the_winner_the_cars_about_to_finish(self):
        self.run_race(170.0, 181.4)
        self.assertEqual(self.tsu.on, 'Alpha')
        self.run_race(181.5, 182.5)
        self.assertEqual(self.tsu.on, 'Bravo')  # in at 183
        self.run_race(182.6, 186.0)
        self.assertEqual(self.tsu.on, 'Charlie')  # in at 190, then 7 s or less away
        self.run_race(186.1, 189.9)
        self.assertEqual(self.tsu.on, 'Charlie')  # until it is in

    def test_a_pace_car_is_no_leader(self):
        self.behind = {'PACECAR 1': -5.0, **self.behind}
        self.tsu.order = ['PACECAR 1', *CARS]
        self.run_race(100.0, 149.0)
        self.run_race(149.1, 152.0)
        self.assertEqual(self.tsu.on, 'Alpha')  # the race's leader, not the pace car ahead of it


if __name__ == '__main__':
    unittest.main()


@unittest.skipUnless(sys.platform == 'darwin', 'Mac only')
class MacTest(unittest.TestCase):
    """The Mac's director keys and click (overlay.macos, 2026-12-07): the events made, never posted here."""

    def test_the_arrow_keys_with_a_real_arrows_flags(self):
        from turbohud.overlay import macos

        self.assertEqual(
            macos.key_events('down'),
            [(0x7D, True, macos.ARROW_FLAGS, False), (0x7D, False, macos.ARROW_FLAGS, False)],
        )
        self.assertEqual(macos.key_events('up')[0][0], 0x7E)

    def test_shift_5_shift_around_the_5(self):
        from turbohud.overlay import macos

        events = macos.key_events('shift+5')
        self.assertEqual(
            [(code, down) for code, down, _flags, _mod in events],
            [(0x38, True), (0x17, True), (0x17, False), (0x38, False)],
        )
        self.assertEqual(
            [mod for *_rest, mod in events], [True, False, False, True]
        )  # Shift as a modifier's change
        self.assertEqual([flags for _code, _down, flags, _mod in events], [macos.FLAG_SHIFT] * 3 + [0])

    def test_every_event_can_be_made(self):
        from turbohud.overlay import macos

        for name in ('down', 'up', 'shift+5'):
            for code, down, flags, modifier in macos.key_events(name):
                event = macos.quartz.CGEventCreateKeyboardEvent(None, code, down)
                self.assertTrue(event)
                if modifier:
                    macos.quartz.CGEventSetType(event, macos.FLAGS_CHANGED)
                macos.quartz.CGEventSetFlags(event, flags)
                macos.quartz.CFRelease(event)
        event = macos.quartz.CGEventCreateMouseEvent(
            None, macos.MOUSE_DOWN, macos.CGPoint(5, 5), macos.MOUSE_LEFT
        )
        self.assertTrue(event)
        macos.quartz.CFRelease(event)

    def test_no_window_for_a_process_with_none(self):
        from turbohud.overlay import macos

        self.assertIsNone(macos.window_bounds(2_000_000_000))

    def test_the_director_is_offered_on_the_mac(self):
        from turbohud.overlay import macos

        native = macos.Native()
        director = AutoDirector(getattr(native, 'press_key', None), getattr(native, 'tsu_in_front', None))
        self.assertTrue(director.available)
        self.assertTrue(callable(getattr(native, 'click', None)))


class ClickSpotTest(unittest.TestCase):
    def test_where_the_pointer_is_in_tsu_else_its_middle(self):
        from turbohud.overlay import click_spot

        window = (0, 0, 1000, 800)
        self.assertIsNone(click_spot((300, 200), window))
        self.assertEqual(click_spot((300, 700), window), (500, 400))  # over the replay bar's buttons
        self.assertEqual(click_spot((1500, 200), window), (500, 400))  # on another screen: never there


@unittest.skipUnless(sys.platform == 'darwin', 'Mac only')
class MacChordTimingTest(unittest.TestCase):
    def test_shift_is_held_a_while_around_the_5(self):
        # The user's replay on build .5 (2026-12-07): sent at once, TSU took a plain 5.
        from unittest import mock

        from turbohud.overlay import macos

        native = macos.Native.__new__(macos.Native)
        posted, slept = [], []
        with (
            mock.patch.object(native, 'key_access', return_value=True),
            mock.patch.object(
                macos.quartz, 'CGEventPost', side_effect=lambda tap, event: posted.append(event)
            ),
            mock.patch.object(macos.time, 'sleep', side_effect=slept.append),
        ):
            self.assertTrue(native.press_key('shift+5'))
            self.assertEqual((len(posted), slept), (4, [macos.CHORD_STEP] * 3))
            posted.clear(), slept.clear()
            self.assertTrue(native.press_key('down'))
            self.assertEqual((len(posted), slept), (2, []))  # the arrows at once, as they worked
