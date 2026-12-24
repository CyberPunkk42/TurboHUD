"""The Soccer score section: its goals and clock (turbohud.core.soccer) and its drawing."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core import soccer
from turbohud.core.soccer import SOCCER_GOAL_SAMPLE, SOCCER_SAMPLE, Goal, GoalList, Tally
from turbohud.core.teamscore import TeamLine

START = 60_000


def tally(blue=0, red=0, last=0, tina=(0, 0), max_=(0, 0), axel=(0, 0), own=(0, 0)):
    """Tina and Max play for Blue, Axel for Red; `own`: goals each team got from the other's drivers."""
    return Tally(
        {1: blue, 2: red},
        {1: blue - own[0], 2: red - own[1]},
        {0: ('Tina', *tina), 1: ('Max', *max_), 2: ('Axel', *axel)},
        last,
    )


class GoalListTests(unittest.TestCase):
    def setUp(self):
        self.goals = GoalList()
        self.look(100_000, tally())

    def look(self, clock, now, match=1):
        return self.goals.update(match, clock, START, now)

    def test_a_goal_has_its_scorer_assist_and_minute(self):
        found = self.look(1_300_500, tally(blue=1, last=1_300_000, tina=(1, 0), max_=(0, 1)))
        self.assertEqual(found, (Goal(1, 1_240_000, 'Tina', 'Max'),))
        self.assertEqual(found[0].minute, "3'")
        self.assertEqual(self.look(1_400_000, tally(blue=1, last=1_300_000, tina=(1, 0), max_=(0, 1))), found)

    def test_how_fast_the_ball_went_in(self):
        speeds = soccer.BallSpeeds()
        for clock, speed in ((1_298_800, 63.0), (1_299_400, 62.7), (1_300_200, 23.0), (1_300_800, 22.0)):
            speeds.add(clock, [speed])  # as recorded in a match: the net takes most of it
        now = tally(blue=1, last=1_300_000, tina=(1, 0))
        (goal,) = self.goals.update(1, 1_300_900, START, now, speeds)
        self.assertEqual((goal.speed(), goal.speed(mph=True)), ('226 km/h', '140 mph'))
        self.assertIsNone(speeds.kmh_at(1_298_000))  # nothing read before it
        self.assertIsNone(speeds.kmh_at(1_400_000))  # too long ago
        speeds.add(1_000_000, [10.0, 80.0])  # a replay moved back; two balls: which one is not known
        self.assertIsNone(speeds.kmh_at(1_000_100))
        self.assertEqual(Goal(1, 5, 'Tina').speed(), '')

    def test_a_scorer_counted_a_moment_later(self):
        self.assertEqual(self.look(500_000, tally(red=1, last=499_000)), ())
        found = self.look(501_000, tally(red=1, last=499_000, axel=(1, 0)))
        self.assertEqual(found, (Goal(2, 439_000, 'Axel'),))

    def test_an_own_goal(self):
        now = tally(blue=1, last=499_000, own=(1, 0))
        self.look(500_000, now)
        self.assertEqual(self.look(511_000, now), (Goal(1, 439_000, own=True),))

    def test_a_goal_nobody_is_credited_with_is_no_own_goal(self):
        now = tally(blue=1, last=499_000)
        self.look(500_000, now)
        self.assertEqual([(g.own, g.name) for g in self.look(511_000, now)], [(False, 'Goal')])

    def test_goals_not_seen_are_not_listed(self):
        self.assertEqual(
            self.look(900_000, tally(blue=2, last=800_000, tina=(2, 0))), ()
        )  # moved on past two
        found = self.look(950_000, tally(blue=3, last=940_000, tina=(3, 0)))
        self.assertEqual([goal.scorer for goal in found], ['Tina'])
        self.assertEqual(
            self.look(100_000, tally(blue=3, last=90_000, tina=(3, 0)), match=2), ()
        )  # another match

    def test_a_replay_moved_back_takes_goals_off_and_gives_them_again(self):
        one = tally(blue=1, last=300_000, tina=(1, 0))
        two = tally(blue=1, red=1, last=600_000, tina=(1, 0), axel=(1, 0))
        self.look(300_100, one)
        self.assertEqual(len(self.look(600_100, two)), 2)
        self.assertEqual([goal.scorer for goal in self.look(400_000, one)], ['Tina'])
        self.assertEqual([goal.scorer for goal in self.look(600_100, two)], ['Tina', 'Axel'])


class ClockTests(unittest.TestCase):
    def test_the_time_left(self):
        regular, extra = 6_000_000, 3_000_000
        self.assertEqual(soccer.match_left(0, START, regular, extra, False), regular)  # before the kickoff
        self.assertEqual(soccer.match_left(1_060_000, START, regular, extra, False), 5_000_000)
        self.assertEqual(soccer.match_left(7_060_000, START, regular, extra, False), 0)
        self.assertEqual(soccer.match_left(7_060_000, START, regular, extra, True), 2_000_000)
        self.assertIsNone(soccer.match_left(0, START, 0, 0, False))
        self.assertIsNone(soccer.match_left(0, START, 0xFFFFFFFF, 0, False))

    def test_the_car_nearest_to_the_ball_is_watched(self):
        def cars(**places):
            return [SimpleNamespace(name=n, position=at, velocity=(0.0, 0.0)) for n, at in places.items()]

        ball, follower = ((0.0, 92.0, 0.0, 0.0, 0.0),), soccer.BallFollower()
        near = cars(tina=(5.0, 0.0), max=(10.0, 0.0), axel=(80.0, 0.0))
        self.assertEqual(follower.choose(near, ball, 'max', 0.0), 'max')  # as good as nearest: no cut
        self.assertEqual(follower.choose(near, ball, 'max', 60.0), 'max')
        self.assertEqual(follower.choose(near, ball, 'axel', 61.0), 'axel')
        self.assertEqual(follower.choose(near, ball, 'axel', 62.0), 'axel')  # not at once
        self.assertEqual(follower.choose(near, ball, 'axel', 63.0), 'tina')  # far from the play: soon
        self.assertEqual(follower.choose(near, ball, 'axel', 64.0, skip={'tina'}), 'max')
        self.assertIsNone(follower.choose(near, (), 'axel', 65.0))
        follower, mid = soccer.BallFollower(), cars(tina=(5.0, 0.0), max=(25.0, 0.0))
        shown = [follower.choose(mid, ball, 'max', at / 10) for at in range(60)]
        self.assertEqual(shown.index('tina'), 40)  # a car still near the play: SHOT_LEAST

    def test_a_goal_is_called_out_for_a_while(self):
        goal = Goal(1, 100_000, 'Tina')
        self.assertEqual(soccer.fresh_goal((goal,), START + 110_000, START), goal)
        self.assertIsNone(soccer.fresh_goal((goal,), START + 100_000 + soccer.FRESH, START))
        self.assertIsNone(soccer.fresh_goal((goal,), START, START))
        self.assertIsNone(soccer.fresh_goal((), START, START))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def picture(self, view, width=420, height=124):
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud.graphs import draw_soccer

        image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        draw_soccer(painter, width, height, view)
        painter.end()
        return image

    def test_a_goal_called_out_on_its_teams_colour(self):
        def at_foot(view):
            return self.picture(view).pixelColor(210, 118).name()

        self.assertEqual(at_foot(SOCCER_GOAL_SAMPLE), '#007fff')
        self.assertNotEqual(at_foot(SOCCER_SAMPLE), '#007fff')

    def test_a_taller_box_shows_more_goals(self):
        from turbohud.hud.graphs import soccer_rows

        self.assertEqual(soccer_rows(420, 124), (1.0, 3, 20.0))
        self.assertEqual(soccer_rows(420, 184)[:2], (1.0, 6))

    def test_nothing_hangs_under_the_score_before_the_first_goal(self):
        # The user, 2026-12-23: an empty dark panel under 0 - 0 looked broken.
        def lowest(view):
            image = self.picture(view)
            return max(y for y in range(image.height()) if image.pixelColor(image.width() // 2, y).alpha())

        bar = 56  # graphs.SOCCER_BAR in a box of the usual size
        none = replace(SOCCER_SAMPLE, goals=())
        self.assertLessEqual(lowest(none), bar + 1)
        one = lowest(replace(SOCCER_SAMPLE, goals=SOCCER_SAMPLE.goals[:1]))
        self.assertGreater(one, bar + 10)
        self.assertGreater(lowest(SOCCER_SAMPLE), one)

    def test_other_numbers_of_teams_and_no_clock(self):
        for count in (3, 10):
            teams = tuple(TeamLine(team, team) for team in range(1, count + 1))
            for fresh in (None, SOCCER_SAMPLE.goals[2]):
                self.picture(replace(SOCCER_SAMPLE, teams=teams, left=None, target=0, fresh=fresh))


if __name__ == '__main__':
    unittest.main()
