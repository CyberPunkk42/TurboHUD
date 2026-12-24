"""The Sumo section: who is still in, who pushed whom out, and what it says (turbohud.core.sumo)."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core import sumo
from turbohud.core.sumo import SUMO_SAMPLE, PushedOut, SumoDriver, SumoView

IN = tuple(SumoDriver(place, f'Driver {place}') for place in range(1, 5))


def out(driver, when, by='', **more):
    return replace(driver, out=when, by=by, **more)


class StatusTests(unittest.TestCase):
    def test_from_everyone_in_to_the_winner(self):
        a, b, c, d = IN
        self.assertEqual(SumoView(IN).status(), ('Everyone is in', '', False))
        view = SumoView((a, b, c, out(d, 100, 'Driver 1')), fresh=True)
        self.assertEqual(view.status(), ('Driver 4 out', 'by Driver 1', True))
        self.assertEqual(replace(view, fresh=False).status(), ('Driver 4 out', 'by Driver 1', False))
        view = SumoView((a, b, out(c, 200), out(d, 100)), fresh=True)
        self.assertEqual(view.status(), ('Last two!', '', True))
        view = SumoView((a, out(b, 300), out(c, 200), out(d, 100)))
        self.assertEqual(view.status(), ('Driver 1 wins', '', True))
        mine = SumoView((replace(a, mine=True), *view.drivers[1:]))
        self.assertEqual(mine.status()[0], 'You win!')
        self.assertEqual(replace(mine, playing=False).status()[0], 'Driver 1 wins')  # a recording

    def test_the_player_out(self):
        a, b, c, d = IN
        view = SumoView((a, b, c, out(d, 100, 'Driver 2', mine=True)), fresh=True)
        self.assertEqual(view.status(), ("You're out: 4th", 'by Driver 2', True))
        self.assertEqual(replace(view, playing=False).status()[0], 'Driver 4 out')
        both = SumoView((a, out(b, 100, mine=True), out(c, 100), d), fresh=True)  # two at one moment
        self.assertEqual(both.status()[0], "You're out: 2nd")

    def test_the_time_up_with_several_in(self):
        """As the recording of 2026-12-24 ended, with 12 of 20 in."""
        self.assertEqual(SumoView(IN, left=0).status(), ('Time is up', '4 still in', True))

    def test_teams(self):
        self.assertEqual(SumoView(IN).teams, ())
        a, b, c, d = (replace(driver, team=team) for driver, team in zip(IN, (2, 1, 1, 2)))
        view = SumoView((b, c, a, out(d, 100)))
        self.assertEqual(view.teams, ((1, 2), (2, 1)))
        self.assertEqual(view.board(5).teams, ((1, '2'), (2, '1')))
        view = SumoView((b, c, out(a, 200), out(d, 100)))
        self.assertEqual(view.status()[0], 'Blue wins')  # two in, both of one team
        self.assertEqual(
            SumoView((b, a, out(c, 9), out(d, 8))).status()[0], 'Driver 3 out'
        )  # not "Last two!"

    def test_one_driver_alone_has_not_won(self):
        self.assertEqual(SumoView(IN[:1]).status()[0], 'Everyone is in')


class BoardTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
    def test_its_box_has_a_row_for_every_driver(self):
        from turbohud.core.hud import SUMO_SIZE
        from turbohud.hud.graphs import board_height, board_rows

        self.assertEqual(SUMO_SIZE, (300, board_height(300, SUMO_SAMPLE.least_rows)))
        for count in (1, 2, 5, 13, 20, 40):
            view = SumoView(tuple(SumoDriver(place, 'x') for place in range(1, count + 1)))
            for width in (180, 300, 410):
                scale, rows, tall = board_rows(width, board_height(width, view.least_rows), view.least_rows)
                self.assertEqual(rows, count)
                self.assertAlmostEqual(scale, width / 300, places=6)  # the width alone sets the text's size
                self.assertAlmostEqual(tall, 22 * scale, delta=1)
        scale, rows, _tall = board_rows(
            410, 500, 20
        )  # no more room on the screen: smaller, still all of them
        self.assertEqual(rows, 20)
        self.assertLess(scale, 410 / 300)
        teams = SumoView(tuple(replace(driver, team=1 + driver.place % 2) for driver in IN))
        self.assertEqual(teams.least_rows, 5)  # and the teams' line
        self.assertEqual(len(teams.board(5).rows), 4)

    def test_the_rows(self):
        board = SUMO_SAMPLE.board(5)
        self.assertEqual((board.title, board.clock), ('SUMO: 3 OF 10 LEFT', '1:16'))
        self.assertEqual(
            [(row.value, row.faint) for row in board.rows],
            [
                ('3 wrecks', False),
                ('2 wrecks', False),
                ('1 wreck', False),
                ('out 39.8', True),
                ('out 31.2', True),
            ],
        )
        self.assertEqual(sumo.wrecks_text(0), '')

    def test_every_driver_is_shown(self):
        drivers = tuple(SumoDriver(place, f'Driver {place}', mine=place == 9) for place in range(1, 12))
        view = SumoView(drivers)
        self.assertEqual([row.place for row in view.board(view.least_rows).rows], list(range(1, 12)))

    def test_places(self):
        places = {1: '1st', 2: '2nd', 3: '3rd', 4: '4th', 11: '11th', 12: '12th', 21: '21st', 22: '22nd'}
        for place, text in places.items():
            self.assertEqual(sumo.ordinal(place), text)

    def test_the_time_left_by_whole_seconds(self):
        """Begun at 6 s, 2 minutes: it changes once a second, so the section is drawn no more often for it."""
        self.assertEqual(sumo.time_left(0, 60_000, 1_200_000), 1_200_000)
        self.assertEqual(sumo.time_left(445_000, 60_000, 1_200_000), 820_000)
        self.assertEqual(sumo.time_left(451_000, 60_000, 1_200_000), 810_000)
        self.assertEqual(sumo.time_left(1_260_000, 60_000, 1_200_000), 0)
        self.assertIsNone(sumo.time_left(0, 60_000, 0))


class PushedOutTests(unittest.TestCase):
    def test_kept_when_the_same_driver_pushes_another_out(self):
        pushed = PushedOut()
        self.assertEqual(pushed.update(((1, 0, None), (2, 0, None))), {})
        self.assertEqual(pushed.update(((1, 100, None), (2, 0, 100), (3, 0, None))), {2: 1})
        self.assertEqual(pushed.update(((1, 200, None), (2, 0, 100), (3, 0, 200))), {2: 1, 3: 1})

    def test_nobody_or_not_known(self):
        self.assertEqual(PushedOut().update(((1, 50, None), (2, 0, 100))), {})  # out alone
        both = ((1, 100, None), (2, 100, None), (3, 0, 100), (4, 0, 100))
        self.assertEqual(PushedOut().update(both), {})  # which of the two, not known
        self.assertEqual(PushedOut().update(((1, 100, 100), (2, 100, 100))), {1: 2, 2: 1})  # each other

    def test_a_recording_played_again_from_the_start(self):
        pushed = PushedOut()
        pushed.update(((1, 100, None), (2, 0, 100)))
        self.assertEqual(pushed.update(((1, 0, None), (2, 0, None))), {})


if __name__ == '__main__':
    unittest.main()
