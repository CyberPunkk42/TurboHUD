import importlib.util
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core.teamscore import TEAM_SCORE_SAMPLE, TeamLine, team_score_view


class TeamScoreTests(unittest.TestCase):
    def test_the_lists_by_team_number(self):
        """TSU's lists by team number, index 0 unused (seen in TSU on 2026-12-22); a list too short gives 0."""
        view = team_score_view(3, (0, 2, 5), (0, 1, 0, 3), target=8, started=4, mine=2)
        self.assertEqual(
            [(line.team, line.score, line.carriers, line.mine) for line in view.teams],
            [(1, 2, 1, False), (2, 5, 0, True), (3, 0, 3, False)],
        )
        self.assertEqual((view.target, view.round), (8, 4))
        self.assertEqual(
            (view.teams[2].short, view.teams[2].name, view.teams[2].colour), ('YEL', 'Yellow', '#F3EB11')
        )
        picked = team_score_view(2, (0, 2, 9, 0, 0, 0, 0, 5), (0,) * 8, 0, 0, mine=7, numbers={7, 1})
        self.assertEqual([(t.team, t.score, t.mine) for t in picked.teams], [(1, 2, False), (7, 5, True)])
        alone = team_score_view(2, (0, 2, 0), (0, 0, 0), 0, 0, numbers={7})  # the other team without a driver
        self.assertEqual([t.team for t in alone.teams], [1, 7])
        self.assertIsNone(team_score_view(1, (0, 1), (0, 0), 8, 1))

    def test_flags_taken_only_with_two_teams(self):
        """With two teams a team's flags taken are the other team's carriers; with more TSU does not say whose."""
        blue, red = TEAM_SCORE_SAMPLE.teams
        self.assertEqual(
            (TEAM_SCORE_SAMPLE.taken(blue), TEAM_SCORE_SAMPLE.taken(red)), (red.carriers, blue.carriers)
        )
        three = team_score_view(3, (0, 0, 0, 0), (0, 1, 1, 1), 0, 0)
        self.assertIsNone(three.taken(three.teams[0]))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def colours(self, view, width=420, height=92):
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud.graphs import draw_team_score

        image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
        image.fill(QColor(0, 0, 0, 0))
        painter = QPainter(image)
        draw_team_score(painter, width, height, view)
        painter.end()
        return {image.pixelColor(x, y).name() for x in range(width) for y in range(height)}

    def test_the_teams_in_their_colours(self):
        from turbohud.hud.graphs import FLAGS_TAKEN

        two = self.colours(TEAM_SCORE_SAMPLE)
        self.assertTrue({'#007fff', '#ff3716', FLAGS_TAKEN} <= two)  # Blue, Red, and flags taken in yellow
        calm = self.colours(team_score_view(2, (0, 0, 0), (0, 0, 0), 8, 1))
        self.assertNotIn(FLAGS_TAKEN, calm)  # every flag at its base
        ten = team_score_view(10, tuple(range(11)), (0,) * 11, 0, 0)
        self.assertTrue({line.colour.lower() for line in ten.teams} <= self.colours(ten))

    def test_a_line_of_its_own_for_the_players_team(self):
        self.assertTrue(TeamLine(1, 0, mine=True).mine)
        self.assertIn('#ffffff', self.colours(TEAM_SCORE_SAMPLE))


if __name__ == '__main__':
    unittest.main()
