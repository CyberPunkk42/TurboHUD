"""Tests for turbohud.core.deathmatch: python -m unittest tests.test_deathmatch"""

import importlib.util
import os
import unittest
from dataclasses import replace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from turbohud.core.deathmatch import DEATHMATCH_SAMPLE, DeathmatchDriver, DeathmatchView, LastWreck, Wreck

A, B, C = (DeathmatchDriver(place, name, 0, 1.0) for place, name in enumerate(('Ada', 'Bob', 'Cid'), 1))


def out(driver, lasted=100_000):
    return replace(driver, health=0.0, out=True, lasted=lasted)


class StatusTests(unittest.TestCase):
    def status(self, *drivers, **given):
        return DeathmatchView(drivers, **given).status()

    def test_what_matters_now(self):
        self.assertEqual(self.status(A, B, C), ('Everyone is in', '', False))
        four = (A, B, C, out(replace(A, place=4, name='Dee')))
        wreck = Wreck('Dee', 'Ada')
        self.assertEqual(self.status(*four, last=wreck, fresh=True), ('Dee wrecked', 'by Ada', True))
        self.assertEqual(self.status(*four, last=wreck), ('Dee wrecked', 'by Ada', False))
        self.assertEqual(self.status(A, B, out(C), last=Wreck('Cid')), ('Last two!', '', True))
        self.assertEqual(self.status(A, out(B), out(C)), ('Ada wins', '', True))
        self.assertEqual(self.status(A, B, C, left=0), ('Time is up', '3 still in', True))

    def test_the_player(self):
        me = replace(A, mine=True)
        self.assertEqual(self.status(me, out(B))[0], 'You win!')
        self.assertEqual(self.status(me, out(B), playing=False)[0], 'Ada wins')
        gone = out(replace(C, mine=True))
        wreck = Wreck('Cid', 'Bob', mine=True)
        self.assertEqual(self.status(A, B, gone, last=wreck, fresh=True), ("You're out: 3rd", 'by Bob', True))
        back = replace(C, mine=True, health=0.0)
        given = {'last': wreck, 'fresh': True, 'respawning': True}
        self.assertEqual(self.status(A, B, back, **given), ("You're wrecked", 'by Bob', True))

    def test_where_cars_come_back_nobody_wins_by_being_the_last(self):
        view = DeathmatchView((A, replace(B, health=0.0)), respawning=True)
        self.assertEqual(view.status(), ('No wrecks yet', '', False))
        board = view.board(2)
        self.assertEqual(board.title, 'DEATHMATCH')
        self.assertEqual(
            [(row.value, row.faint, row.health) for row in board.rows],
            [('', False, 1.0), ('wrecked', True, None)],
        )


class TeamTests(unittest.TestCase):
    ada, bob, cid = replace(A, team=1, wrecks=2), replace(B, team=2, wrecks=1), replace(C, team=2)

    def test_one_round(self):
        view = DeathmatchView((self.ada, self.bob, out(self.cid)))
        board = view.board(view.least_rows)
        self.assertEqual((view.least_rows, len(board.rows)), (4, 3))
        self.assertEqual((board.title, board.teams), ('TEAM DM: 2 OF 3 LEFT', ((1, '1'), (2, '1'))))
        self.assertTrue(
            DeathmatchView((self.ada, out(self.bob), out(self.cid))).status()[0].endswith(' wins')
        )
        view = replace(view, respawning=True)  # by the wrecks
        self.assertEqual(view.board(4).teams, ((1, '2'), (2, '1')))

    def test_rounds(self):
        view = DeathmatchView((self.ada, self.bob, self.cid), round=3, wins=((0, 0), (1, 2), (2, 0)))
        board = view.board(4)
        self.assertEqual((board.title, board.teams), ('TEAM DM: ROUND 3', ((1, '2 (1 in)'), (2, '0 (2 in)'))))
        won = replace(view, drivers=(self.ada, out(self.bob), out(self.cid)))
        self.assertTrue(won.status()[0].endswith(' wins the round'))
        self.assertEqual(replace(view, extra=True).board(4).title, 'TEAM DM: EXTRA TIME')


class LastWreckTests(unittest.TestCase):
    def test_kept_when_the_car_is_back_and_forgotten_when_wound_back(self):
        last = LastWreck()
        self.assertIsNone(last.update([(0, 1), (0, 2)], 50))
        self.assertEqual(last.update([(100, 1), (0, 2)], 110), (100, 1))
        self.assertEqual(last.update([(0, 1), (0, 2)], 200), (100, 1))
        self.assertEqual(last.update([(100, 1), (300, 2)], 310), (300, 2))
        self.assertEqual(last.update([(100, 1), (0, 2)], 150), (100, 1))
        self.assertIsNone(last.update([(0, 1), (0, 2)], 60))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class BoxTests(unittest.TestCase):
    def test_its_box_has_a_row_for_every_driver(self):
        from turbohud.core.hud import DEATHMATCH_SIZE
        from turbohud.hud.graphs import board_height

        self.assertEqual(DEATHMATCH_SIZE, (300, board_height(300, DEATHMATCH_SAMPLE.least_rows)))


if __name__ == '__main__':
    unittest.main()
