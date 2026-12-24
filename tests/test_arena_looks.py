"""The Team score, the Soccer score and the King of the hill in each HUD style's look (hud.arena)."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import styles
from turbohud.core.class_registry import TEAMS
from turbohud.core.deathmatch import DEATHMATCH_SAMPLE
from turbohud.core.hill import HILL_SAMPLE
from turbohud.core.soccer import (
    SOCCER_EXTRA_SAMPLE,
    SOCCER_GOAL_SAMPLE,
    SOCCER_HAT_TRICK_SAMPLE,
    SOCCER_SAMPLE,
    Goal,
)
from turbohud.core.sumo import SUMO_SAMPLE
from turbohud.core.tagevent import TAG_SAMPLE
from turbohud.core.teamscore import TEAM_SCORE_SAMPLE, TeamLine
from turbohud.hud.graphs import goal_details

LOOKS = tuple(name for name in styles.STYLE_NAMES if name != styles.CLASSIC)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class ArenaLooksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        from turbohud.hud.painter import load_font_files

        cls.app = QApplication.instance() or QApplication([])
        load_font_files(sorted((Path(__file__).resolve().parents[1] / 'assets' / 'fonts').glob('*.ttf')))

    def drawn(self, draw, view, width, height, style):
        """(the picture, the texts drawn) of `view`."""
        from unittest import mock

        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud import arena, painter

        image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        texts, outlined = [], arena.outlined_text

        def note(on, x, y, text, *rest):
            texts.append(text)
            outlined(on, x, y, text, *rest)

        look = styles.STYLES[style]
        on = QPainter(image)
        with (
            painter.using(styles.section_family(None, look)),
            painter.styled(look),
            mock.patch.object(arena, 'outlined_text', note),
        ):
            getattr(arena, draw)(on, width, height, view)
        on.end()
        return image, texts

    def colours(self, image):
        return {
            image.pixelColor(x, y).name() for x in range(0, image.width(), 2) for y in range(image.height())
        }

    def test_the_teams_colours_in_every_look(self):
        lines = (TeamLine(3, 1, mine=True), TeamLine(7, 2))
        for style in LOOKS:
            for draw, view, size in (
                ('draw_team_score', replace(TEAM_SCORE_SAMPLE, teams=lines), (420, 92)),
                ('draw_soccer', replace(SOCCER_SAMPLE, teams=lines, goals=()), (420, 124)),
            ):
                with self.subTest(style=style, draw=draw):
                    image, texts = self.drawn(draw, view, *size, style)
                    found = self.colours(image)
                    for team in (3, 7):
                        self.assertIn(TEAMS[team - 1][2].lower(), found)
                    self.assertIn('YELLOW', texts)
                    self.assertIn('EMERALD', texts)

    def test_a_hat_trick_and_extra_time_called_out_in_every_look(self):
        for style in LOOKS:
            with self.subTest(style=style):
                texts = ' '.join(self.drawn('draw_soccer', SOCCER_HAT_TRICK_SAMPLE, 420, 124, style)[1])
                self.assertIn('HAT-TRICK!', texts)
                self.assertIn('YOU', texts.upper())
                texts = ' '.join(self.drawn('draw_soccer', SOCCER_EXTRA_SAMPLE, 420, 124, style)[1])
                self.assertIn('EXTRA TIME!', texts)
                self.assertIn('Next goal wins', texts)

    def test_the_kickoff_a_save_and_a_clear_called_out_in_every_look(self):
        from turbohud.core.soccerplay import CLEAR, KICKOFF, SAVE, Play

        for style in LOOKS:
            for play, said in (
                (Play(KICKOFF), ('KICKOFF!',)),
                (Play(SAVE, 2, 'Tina', 142), ('SAVE!', 'TINA', '142 KM/H')),
                (Play(CLEAR, 1, 'Max'), ('CLEARED!', 'MAX')),
            ):
                with self.subTest(style=style, play=play.kind):
                    texts = self.drawn('draw_soccer', replace(SOCCER_SAMPLE, play=play), 420, 124, style)[1]
                    for part in said:
                        self.assertIn(part, ' '.join(texts).upper())
                    self.assertNotIn('…', ' '.join(texts))
                    goal = replace(SOCCER_GOAL_SAMPLE, play=play)
                    self.assertIn('GOAL!', ' '.join(self.drawn('draw_soccer', goal, 420, 124, style)[1]))

    def test_a_goal_called_out_says_how_fast(self):
        goal = Goal(1, 5, 'Tina', 'Max', kmh=142)
        self.assertEqual(goal_details(goal, False), '142 km/h  \u00b7  Assist: Max')
        self.assertEqual(goal_details(replace(goal, assist=''), True), '88 mph')
        self.assertEqual(goal_details(replace(goal, kmh=None), False), 'Assist: Max')

    def test_an_own_goals_speed_is_told_in_every_look(self):
        view = replace(SOCCER_GOAL_SAMPLE, fresh=Goal(2, 5, own=True, kmh=98))
        for style in LOOKS:
            with self.subTest(style=style):
                self.assertIn('98 km/h', self.drawn('draw_soccer', view, 420, 124, style)[1])

    def test_a_goal_called_out_says_who_and_in_which_teams_colour(self):
        for style in LOOKS:
            with self.subTest(style=style):
                texts = ' '.join(self.drawn('draw_soccer', SOCCER_GOAL_SAMPLE, 420, 124, style)[1])
                self.assertIn('GOAL!', texts)
                self.assertIn('you', texts.lower())
                self.assertIn('Assist: Turbo Tina', texts)
                own = replace(SOCCER_GOAL_SAMPLE, fresh=Goal(2, 5, own=True))
                texts = self.drawn('draw_soccer', own, 420, 124, style)[1]
                self.assertIn('OWN GOAL!', texts)
                self.assertNotIn('…', texts)  # nothing for the scorer nobody is

    def test_more_goals_in_a_taller_box_and_every_driver_on_the_hill(self):
        for style in LOOKS:
            with self.subTest(style=style):
                usual = self.drawn('draw_soccer', SOCCER_SAMPLE, 420, 124, style)[1]
                taller = self.drawn('draw_soccer', SOCCER_SAMPLE, 420, 164, style)[1]
                self.assertEqual((usual.count("1'"), taller.count("1'")), (1, 2))
                for height in (250, 184):  # also in a box too low for them: smaller
                    self.assertIn('Axel Grease', self.drawn('draw_board', HILL_SAMPLE, 300, height, style)[1])

    def test_a_deathmatch_shows_every_car_in_every_look(self):
        for style in LOOKS:
            with self.subTest(style=style):
                texts = self.drawn('draw_board', DEATHMATCH_SAMPLE, 300, 250, style)[1]
                for text in (
                    'DEATHMATCH: 4 OF 8 LEFT',
                    '1:16',
                    'by Sunny Rider',
                    '3 wrecks',
                    'out 12.6',
                    'Axel Grease',
                ):
                    self.assertIn(text, texts)

    def test_a_tag_shows_who_is_it_in_every_look(self):
        for style in LOOKS:
            with self.subTest(style=style):
                texts = self.drawn('draw_board', TAG_SAMPLE, 300, 250, style)[1]
                for text in ('TAG: 5 OF 8 FREE', '1:16', 'by Penny Pitstop', 'it, tagged 2', 'Axel Grease'):
                    self.assertIn(text, texts)

    def test_a_sumo_says_who_is_out_and_by_whom_in_every_look(self):
        for style in LOOKS:
            with self.subTest(style=style):
                texts = self.drawn('draw_board', SUMO_SAMPLE, 300, 294, style)[1]
                self.assertIn('max power out', [text.lower() for text in texts])
                for text in ('SUMO: 3 OF 10 LEFT', '1:16', 'by Sunny Rider', '3 wrecks', 'out 31.2'):
                    self.assertIn(text, texts)
                # Every driver, also in a box too low for them: smaller (asked for by the user on 2026-12-24).
                self.assertIn('Misty Mirror', texts)
                self.assertIn('out 8.5', self.drawn('draw_board', SUMO_SAMPLE, 300, 184, style)[1])

    def test_more_than_two_teams_and_a_free_hill(self):
        teams = tuple(TeamLine(team, team, mine=team == 1) for team in range(1, 11))
        free = replace(
            HILL_SAMPLE, drivers=tuple(replace(driver, on_hill=False) for driver in HILL_SAMPLE.drivers)
        )
        for style in LOOKS:
            with self.subTest(style=style):
                for draw, sample in (('draw_team_score', TEAM_SCORE_SAMPLE), ('draw_soccer', SOCCER_SAMPLE)):
                    texts = self.drawn(draw, replace(sample, teams=teams), 420, 124, style)[1]
                    self.assertEqual(
                        [text for text in texts if text in {t[0] for t in TEAMS}], [t[0] for t in TEAMS]
                    )
                self.assertIn(
                    'hill free', [t.lower() for t in self.drawn('draw_board', free, 300, 184, style)[1]]
                )


if __name__ == '__main__':
    unittest.main()
