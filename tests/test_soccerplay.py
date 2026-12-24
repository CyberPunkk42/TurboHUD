"""The kickoff, saves and clears called out in Soccer (turbohud.core.soccerplay)."""

import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core import soccerplay as core
from turbohud.core.pitch import Goal, Pitch
from turbohud.core.soccerplay import CLEAR, KICKOFF, SAVE, Plays

START, GOAL = 80_000, 1_000_000
PITCH = Pitch(
    (0, 0), (0, 1), 90.0, (), goals=(Goal(1, ((-10, -80), (10, -80)), ()), Goal(2, ((-10, 80), (10, 80)), ()))
)


def car(name, team, x, z, velocity=(0.0, 0.0)):
    return SimpleNamespace(name=name, team=team, position=(x, z), velocity=velocity)


class Reads(unittest.TestCase):
    def setUp(self):
        self.plays, self.clock, self.goal = Plays(), 500_000, 0

    def read(self, ball=(0, 0, 0, 0), cars=(), step=1_000, releases=(), height=91.0, match=1):
        """`ball`: (x, z, velocity x, velocity z)."""
        self.clock += step
        x, z, vx, vz = ball
        balls = ((x, height, z, vx, vz),)
        play = self.plays.update(match, self.clock, START, self.goal, cars, balls, PITCH, releases)
        return play.kind if play is not None else None


class KickoffTests(Reads):
    def test_the_first_is_told_as_it_begins_and_not_before(self):
        self.clock = START - 3_000
        self.assertEqual([self.read() for _ in range(5)], [None, None, KICKOFF, KICKOFF, KICKOFF])
        self.clock = START + core.FRESH - 1_000
        self.assertIsNone(self.read())

    def test_not_long_after_it_or_before_a_start_is_known(self):
        self.assertIsNone(self.read())
        self.assertIsNone(Plays().update(1, 500, 0, 0, (), (), PITCH))

    def after_goal(self, releases, drives=70_000):
        """The moments after the goal, in 0.1 s, KICKOFF was shown at."""
        self.read()
        self.goal, shown = GOAL, []
        self.clock = GOAL - 1_000
        for tenth in range(150):
            moving = tenth < 41 or tenth * 1_000 >= drives  # celebrating, then put back
            cars = [car(name, 1, 0, 0, (9.0, 0.0) if moving else (0.0, 0.0)) for name in ('A', 'B')]
            if self.read(cars=cars, releases=releases if tenth >= 41 else (5, 900_000)):
                shown.append(tenth)
        return shown

    def test_after_a_goal_when_the_boosters_say_the_cars_may_drive(self):
        self.clock = GOAL - 5_000
        shown = self.after_goal((GOAL + 65_000, GOAL + 65_000))
        self.assertEqual((shown[0], len(shown)), (65, 30))  # once, three seconds

    def test_without_boosters_as_the_first_car_drives(self):
        self.clock = GOAL - 5_000
        self.assertEqual(self.after_goal(())[0], 70)

    def test_none_after_the_goal_that_ends_the_match(self):
        self.clock = GOAL - 5_000
        self.assertEqual(self.after_goal((), drives=41_000), [])  # never put back


class SaveTests(Reads):
    def shot(self, x=0.0, speed=40.0, after=(20.0, -10.0), keeper=2, height=91.0, goal=False):
        """A car of team 1 shoots at team 2's goal; one of `keeper`'s team stands in the way."""
        me, other = car('Shooter', 1, x, 46), car('Keeper', keeper, x, 72)
        seen = [
            self.read((x, 50, 0, 0), (me, other)),
            self.read((x, 51, 0, speed), (me, other), height=height),
        ]
        seen.append(self.read((x, 68, 0, speed), (me, other), height=height))
        seen.append(self.read((x, 69, *after), (me, other), height=height))
        if goal:
            self.goal = self.clock
        for step in range(1, 15):
            seen.append(self.read((x + after[0] * step / 10, 69 + after[1] * step / 10, *after), (me, other)))
        return SAVE in seen

    def test_a_shot_going_in_stopped_by_that_goals_team(self):
        self.assertTrue(self.shot())
        play = self.plays.update(1, self.clock, START, 0, (), (), PITCH)
        self.assertEqual(
            (play.name, play.team, play.speed(), play.speed(True)), ('Keeper', 2, '144 km/h', '89 mph')
        )

    def test_what_is_none(self):
        for name, options in {
            'beside the goal': {'x': 20.0},
            'over it': {'height': 105.0},
            'rolling': {'speed': 8.0, 'after': (10.0, -8.0)},
            'still going in': {'after': (0.0, 60.0)},
            'its own team in the way': {'keeper': 1},
            'a goal all the same': {'goal': True},
        }.items():
            with self.subTest(name):
                self.setUp()
                self.assertFalse(self.shot(**options))


class ClearTests(Reads):
    def clear(self, rival=(5, -50), speed=40.0, met=False):
        """A car of team 1 shoots the ball away from before its own goal."""
        mine, other = car('Back', 1, 0, -74), car('Rival', 2, *rival)
        seen = [self.read((0, -70, 0, 0), (mine, other)), self.read((0, -69, 0, speed), (mine, other))]
        for step in range(1, 25):
            z = -69 + speed * step / 10
            if met and step == 5:
                other, speed = car('Rival', 2, 0, z - 2), speed + 10
            seen.append(self.read((0, z, 0, speed), (mine, other)))
        return CLEAR in seen

    def test_far_away_from_the_own_goal(self):
        self.assertTrue(self.clear())

    def test_what_is_none(self):
        self.assertFalse(self.clear(rival=(0, 60)))  # nobody near
        self.setUp()
        self.assertFalse(self.clear(speed=15.0))
        self.setUp()
        self.assertFalse(self.clear(met=True))  # another had it on the way

    def test_afresh_when_a_replay_moves_or_with_two_balls(self):
        self.assertTrue(self.clear())
        self.assertIsNone(self.read(step=-200_000))
        two = ((0, 91, 0, 0, 0),) * 2
        self.assertIsNone(self.plays.update(1, self.clock + 1_000, START, 0, (), two, PITCH))


if __name__ == '__main__':
    unittest.main()
