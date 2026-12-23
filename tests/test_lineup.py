"""The Teams section: who plays with whom (core.lineup, hud.arena.draw_lineup)."""

import importlib.util
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import lineup, race, styles
from turbohud.core.lineup import LINEUP_SAMPLE, LINEUP_SIDE, LINEUP_STACK, LineupView, Member, Side
from turbohud.core.soccer import SoccerView
from turbohud.core.teamscore import TeamLine, TeamScoreView


def player(name, team, **more):
    return race.PlayerState(name, 0, 0, (), team=team, **more)


PLAYERS = (player('Tina', 7), player('Axel', 3, local=True), player('Lola', 7), player('Watcher', 0))


class ViewTests(unittest.TestCase):
    def test_each_teams_players_in_tsus_order_with_their_goals(self):
        soccer = SoccerView((TeamLine(3, 1), TeamLine(7, 2)), scorers=(('Lola', 2), ('Axel', 1)))
        view = lineup.lineup_view(PLAYERS, soccer=soccer)
        self.assertEqual(
            view,
            LineupView(
                (
                    Side(3, 1, (Member('Axel', True, 1),)),
                    Side(7, 2, (Member('Tina'), Member('Lola', count=2))),
                ),
                'ball',
            ),
        )

    def test_the_flags_brought_home_in_capture_the_flag(self):
        score = TeamScoreView((TeamLine(1, 0), TeamLine(2, 3)))
        view = lineup.lineup_view((player('Tina', 1), player('Axel', 2, captures=3)), score)
        self.assertEqual((view.mark, view.sides[1].members[0].count), ('flag', 3))

    def test_a_team_event_without_a_score_and_none_outside_one(self):
        view = lineup.lineup_view(PLAYERS)
        self.assertEqual([(side.team, side.score) for side in view.sides], [(3, None), (7, None)])
        self.assertIsNone(lineup.lineup_view((player('Tina', 0), player('Axel', 0))))
        self.assertIsNone(lineup.lineup_view(()))

    def test_the_layout_is_the_boxs_shape(self):
        side, stack = (5, 6, *LINEUP_SIDE), (5, 6, *LINEUP_STACK)
        self.assertEqual(lineup.laid_box(side, True), stack)
        self.assertEqual(lineup.laid_box(stack, False), side)
        self.assertEqual(lineup.laid_box(side, False), side)
        double = (0, 0, 2 * LINEUP_SIDE[0], 2 * LINEUP_SIDE[1])
        self.assertEqual(lineup.laid_box(double, True)[2:], (2 * LINEUP_STACK[0], 2 * LINEUP_STACK[1]))

    def test_shown_in_a_match_driven_and_watched(self):
        for how in ({}, {'spectating': True}):
            with self.subTest(**how):
                members = tuple(p if not how else player(p.name, p.team) for p in PLAYERS)
                state = race.LapState(
                    50_000, 0, 0, 5, [0], players=members, arena=True, on_a_track=False, **how
                )
                snapshot = race.Snapshot(race.RACING, state, True, 0.0, moved_at=0.0)
                self.assertEqual(len(race.race_sections(snapshot, 0.0)['teams'].sides), 2)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        from turbohud.hud.painter import load_font_files

        cls.app = QApplication.instance() or QApplication([])
        load_font_files(sorted((Path(__file__).resolve().parents[1] / 'assets' / 'fonts').glob('*.ttf')))

    def places(self, view, size, style):
        """{text: (x, y)} as drawn."""
        from unittest import mock

        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud import arena, painter

        found, look = {}, styles.STYLES[style]
        image = QImage(*size, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        on = QPainter(image)
        with (
            painter.using(styles.section_family(None, look)),
            painter.styled(look),
            mock.patch.object(
                arena, 'outlined_text', lambda _on, x, y, text, *rest: found.update({text: (x, y)})
            ),
        ):
            arena.draw_lineup(on, *size, view)
        on.end()
        return found

    def test_side_by_side_or_one_under_another_by_the_box_in_every_style(self):
        for style in styles.STYLE_NAMES:
            with self.subTest(style=style):
                side = self.places(LINEUP_SAMPLE, LINEUP_SIDE, style)
                self.assertEqual(side['BLUE'][1], side['RED'][1])
                self.assertEqual(side['Turbo Tina'][1], side['Max Power'][1])
                self.assertGreater(side['Max Power'][0], LINEUP_SIDE[0] / 2)
                stack = self.places(LINEUP_SAMPLE, LINEUP_STACK, style)
                self.assertGreater(stack['RED'][1], stack['Rusty Bolt'][1])
                self.assertEqual(stack['Turbo Tina'][0], stack['Max Power'][0])

    def test_twenty_players_and_ten_teams_stay_in_the_box(self):
        full = LineupView(
            tuple(Side(t, 9, tuple(Member(f'P{t}-{n}', count=n) for n in range(10))) for t in (1, 2)), 'ball'
        )
        many = LineupView(
            tuple(Side(t, 1, (Member(f'P{t}-0'), Member(f'P{t}-1'))) for t in range(1, 11)), 'flag'
        )
        for style in styles.STYLE_NAMES:
            for view in (full, many):
                for size in (LINEUP_SIDE, LINEUP_STACK):
                    with self.subTest(style=style, size=size, teams=len(view.sides)):
                        found = self.places(view, size, style)
                        for side in view.sides:
                            for member in side.members:
                                x, y = found[member.name]
                                self.assertTrue(0 <= x < size[0] and 0 < y <= size[1])


if __name__ == '__main__':
    unittest.main()
