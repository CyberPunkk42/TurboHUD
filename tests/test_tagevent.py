"""Tests for turbohud.core.tagevent: python -m unittest tests.test_tagevent"""

import importlib.util
import os
import unittest
from dataclasses import replace

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from turbohud.core.tagevent import TAG_SAMPLE, TagDriver, TagEntry, TagView, TagWatch, seconds_it

A, B, C, D = (TagDriver(place, name) for place, name in enumerate(('Ada', 'Bob', 'Cid', 'Dee'), 1))


def it(driver, **given):
    return replace(driver, it=True, **given)


class StatusTests(unittest.TestCase):
    def status(self, *drivers, **given):
        return TagView(drivers, **given).status()

    def test_a_tag_that_spreads(self):
        self.assertEqual(self.status(A, B, C, D), ('Nobody is it yet', '', False))
        self.assertEqual(self.status(A, B, C, it(D)), ('Dee is it', '', False))
        self.assertEqual(self.status(A, B, it(C), it(D)), ('2 are it', '', False))
        given = {'last': 'Cid', 'by': 'Dee'}
        self.assertEqual(self.status(A, B, it(C), it(D), fresh=True, **given), ('Cid is it', 'by Dee', True))
        self.assertEqual(self.status(A, B, it(C), it(D), **given), ('Cid is it', 'by Dee', False))
        self.assertEqual(self.status(A, it(B), it(C), it(D), **given), ('Ada is the last', '', True))
        self.assertEqual(self.status(it(A), it(B), it(C)), ('Everyone is it', '', True))
        self.assertEqual(self.status(A, B, it(C), left=0), ('Time is up', '2 still free', True))

    def test_the_player(self):
        me = it(C, mine=True)
        given = {'last': 'Cid', 'by': 'Dee', 'last_mine': True}
        self.assertEqual(self.status(A, B, me, it(D), fresh=True, **given), ("You're it!", 'by Dee', True))
        self.assertEqual(self.status(A, B, me, it(D), **given), ('Cid is it', 'by Dee', False))  # it stays it
        self.assertEqual(self.status(A, B, me, it(D), fresh=True, playing=False, **given)[0], 'Cid is it')
        # Passed on: said as long as it is the player.
        self.assertEqual(self.status(A, B, me, D, spreads=False, **given), ("You're it!", 'by Dee', True))
        mine = replace(A, mine=True)
        self.assertEqual(self.status(mine, it(B), it(C))[0], "You're the last one free!")

    def test_the_rows(self):
        board = TagView((A, B, it(C, tagged=2), it(D))).board(4)
        self.assertEqual(board.title, 'TAG: 2 OF 4 FREE')
        self.assertEqual(
            [(row.value, row.bright) for row in board.rows],
            [('', False)] * 2 + [('it, tagged 2', True), ('it', True)],
        )
        board = TagView((A, it(B, it_for=12, tagged=2)), spreads=False).board(2)
        self.assertEqual((board.title, board.rows[1].value), ('TAG: 1 IT', 'it 12 s'))

    def test_teams(self):
        view = TagView((replace(A, team=1), replace(B, team=2), it(C, team=2)))
        self.assertEqual(view.least_rows, 4)
        board = view.board(4)
        self.assertEqual((len(board.rows), board.teams), (3, ((1, '1 free'), (2, '1 free'))))


class WatchTests(unittest.TestCase):
    def test_who_tagged_whom_by_the_count_going_up(self):
        """The demo: at 69.08 s player 18 it, and player 1's count from 0 to 1."""
        watch = TagWatch()
        first = [TagEntry(18, False, 0, 0, 0), TagEntry(1, True, 633_800, 0, 0), TagEntry(19, True, 0, 0, 2)]
        self.assertEqual(watch.update(first), (1, 633_800, None))  # tagged before TurboHUD looked
        second = [TagEntry(1, True, 633_800, 0, 1), TagEntry(18, True, 690_800, 0, 0), first[2]]
        self.assertEqual(watch.update(second), (18, 690_800, 1))
        self.assertEqual(watch.update(second), (18, 690_800, 1))  # kept
        self.assertEqual(watch.update(first), (1, 633_800, None))  # a recording wound back

    def test_a_wreck_is_nobodys_and_two_taggers_at_once_are_left_open(self):
        watch = TagWatch()
        watch.update(
            [
                TagEntry(1, True, 0, 0, 0),
                TagEntry(2, True, 0, 0, 0),
                TagEntry(3, False, 0, 0, 0),
                TagEntry(4, False, 0, 0, 0),
            ]
        )
        wrecked = [
            TagEntry(1, True, 0, 0, 0),
            TagEntry(2, True, 0, 0, 0),
            TagEntry(3, True, 100, 0, 0),
            TagEntry(4, False, 0, 0, 0),
        ]
        self.assertEqual(watch.update(wrecked), (3, 100, None))
        self.assertEqual(
            watch.update(
                [
                    TagEntry(1, True, 0, 0, 1),
                    TagEntry(2, True, 0, 0, 1),
                    wrecked[2],
                    TagEntry(4, True, 200, 0, 0),
                ]
            ),
            (4, 200, None),
        )

    def test_passed_on_the_one_freed_at_that_moment(self):
        entries = [TagEntry(16, False, 0, 116_200, 0), TagEntry(17, True, 116_200, 0, 0)]
        self.assertEqual(TagWatch().update(entries), (17, 116_200, 16))
        self.assertIsNone(TagWatch().update([TagEntry(1, True, 0, 0, 0)]))  # it from the start

    def test_how_long_it(self):
        self.assertEqual(seconds_it(TagEntry(1, True, 100_000, 0, 0), 125_900), 2)
        self.assertIsNone(seconds_it(TagEntry(1, False, 100_000, 120_000, 0), 125_900))
        self.assertIsNone(seconds_it(TagEntry(1, True, 0, 0, 0), 125_900))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class BoxTests(unittest.TestCase):
    def test_its_box_has_a_row_for_every_driver(self):
        from turbohud.core.hud import TAG_SIZE
        from turbohud.hud.graphs import board_height

        self.assertEqual(TAG_SIZE, (300, board_height(300, TAG_SAMPLE.least_rows)))


if __name__ == '__main__':
    unittest.main()
