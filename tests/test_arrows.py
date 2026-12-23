"""The Standings' overtake arrows (asked for by a player on 2026-12-07, in the number's place turning
over like a card, chosen by the user): core.arrows, the Standings' rows, the option, the drawing and
the window's turn timer."""

import importlib.util
import json
import os
import sys
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import race
from turbohud.core import settings as s
from turbohud.core.arrows import (
    ARROW_SECONDS,
    DOWN,
    FLIP_SECONDS,
    SETTLED,
    UP,
    PositionArrows,
    turn_at,
    turning,
)
from turbohud.core.hud import Row


def driver(name, checkpoints):
    """A car on its first lap with `checkpoints` passed (race clock, 0.1 ms)."""
    return race.PlayerState(name, 0, 0, (tuple(checkpoints),), False, False, False)


class TurnTests(unittest.TestCase):
    def test_the_number_turns_over_to_the_arrow_and_back(self):
        self.assertEqual(turn_at(0.0), race_turn('number', 1.0))
        edge = turn_at(FLIP_SECONDS / 2 - 0.001)
        self.assertEqual(edge.face, 'number')
        self.assertLess(edge.height, 0.05)  # nearly edge on
        opening = turn_at(FLIP_SECONDS / 2 + 0.05)
        self.assertEqual(opening.face, 'arrow')
        self.assertTrue(0 < opening.height < 1)
        self.assertEqual(turn_at(1.5), race_turn('arrow', 1.0))
        closing = turn_at(ARROW_SECONDS - FLIP_SECONDS / 2 - 0.05)  # the way back, played backwards
        self.assertEqual(closing.face, 'arrow')
        self.assertAlmostEqual(closing.height, opening.height, places=6)
        self.assertEqual(turn_at(ARROW_SECONDS - 0.01).face, 'number')
        self.assertEqual(turn_at(ARROW_SECONDS), SETTLED)
        self.assertEqual(turn_at(-1.0), SETTLED)

    def test_turning_only_while_it_turns(self):
        self.assertTrue(turning(0.1))
        self.assertFalse(turning(1.5))  # flat: no frame of its own needed
        self.assertTrue(turning(ARROW_SECONDS - 0.1))
        self.assertFalse(turning(ARROW_SECONDS))


def race_turn(face, height):
    from turbohud.core.arrows import Turn

    return Turn(face, height)


class PositionArrowsTests(unittest.TestCase):
    def test_no_arrows_for_the_first_places_seen(self):
        self.assertEqual(PositionArrows().update({'A': 1, 'B': 2}, 10.0), {})

    def test_a_pass_gives_an_arrow_up_and_one_down(self):
        arrows = PositionArrows()
        arrows.update({'A': 1, 'B': 2, 'C': 3}, 10.0)
        self.assertEqual(arrows.update({'A': 2, 'B': 1, 'C': 3}, 11.0), {'A': (DOWN, 11.0), 'B': (UP, 11.0)})

    def test_the_arrow_stays_its_time_then_goes(self):
        arrows = PositionArrows()
        arrows.update({'A': 1, 'B': 2}, 10.0)
        arrows.update({'A': 2, 'B': 1}, 11.0)
        self.assertIn('B', arrows.update({'A': 2, 'B': 1}, 11.0 + ARROW_SECONDS - 0.1))
        self.assertEqual(arrows.update({'A': 2, 'B': 1}, 11.0 + ARROW_SECONDS), {})

    def test_passed_again_the_arrow_starts_again_the_other_way(self):
        arrows = PositionArrows()
        arrows.update({'A': 1, 'B': 2}, 10.0)
        arrows.update({'A': 2, 'B': 1}, 11.0)
        self.assertEqual(arrows.update({'A': 1, 'B': 2}, 12.0)['A'], (UP, 12.0))

    def test_a_driver_coming_or_going_gives_no_arrows(self):
        arrows = PositionArrows()
        arrows.update({'A': 1, 'B': 2, 'C': 3}, 10.0)
        self.assertEqual(arrows.update({'B': 1, 'C': 2}, 11.0), {})  # A left: the others moved up
        self.assertEqual(arrows.update({'Z': 1, 'B': 2, 'C': 3}, 12.0), {})  # Z joined ahead
        self.assertEqual(arrows.update({'Z': 1, 'B': 3, 'C': 2}, 13.0), {'B': (DOWN, 13.0), 'C': (UP, 13.0)})

    def test_a_driver_leaving_takes_the_arrows_shown(self):
        arrows = PositionArrows()
        arrows.update({'A': 1, 'B': 2, 'C': 3}, 10.0)
        arrows.update({'A': 2, 'B': 1, 'C': 3}, 11.0)
        self.assertEqual(arrows.update({'A': 2, 'B': 1}, 11.5), {})

    def test_the_arrows_still_turning_without_an_update(self):
        # For Nearby cars (asked for by the user on 2026-12-12): the Standings' arrows, read again.
        arrows = PositionArrows()
        arrows.update({'A': 1, 'B': 2}, 10.0)
        arrows.update({'A': 2, 'B': 1}, 11.0)
        self.assertEqual(arrows.current(11.5), {'A': (DOWN, 11.0), 'B': (UP, 11.0)})
        self.assertEqual(arrows.current(11.0 + ARROW_SECONDS), {})
        self.assertEqual(arrows.places, {'A': 2, 'B': 1})  # nothing changed by reading them

    def test_reset_forgets_the_places(self):
        arrows = PositionArrows()
        arrows.update({'A': 1, 'B': 2}, 10.0)
        arrows.reset()
        self.assertEqual(arrows.update({'A': 2, 'B': 1}, 11.0), {})  # a new race's grid


class PointsChangesTests(unittest.TestCase):
    # Asked for by the user on 2026-12-12: the Standings' points come in with a transition.
    def test_points_coming_or_changing_have_their_time(self):
        from turbohud.core.arrows import POINTS_SECONDS, PointsChanges

        changes = PointsChanges()
        self.assertEqual(changes.update({'A': '', 'B': ''}, 5.0), {})  # still racing
        self.assertEqual(changes.update({'A': '55 (+25)', 'B': ''}, 6.0), {'A': 6.0})
        self.assertEqual(changes.update({'A': '55 (+25)', 'B': '48 (+18)'}, 7.0), {'A': 6.0, 'B': 7.0})
        self.assertEqual(
            changes.update({'A': '56 (+26)', 'B': '48 (+18)'}, 8.0), {'A': 8.0, 'B': 7.0}
        )  # bonus
        self.assertEqual(changes.update({'A': '56 (+26)', 'B': '48 (+18)'}, 7.0 + POINTS_SECONDS), {'A': 8.0})
        changes.reset()
        self.assertEqual(changes.update({'A': '', 'B': ''}, 20.0), {})

    def test_the_total_counts_up_and_the_gain_fades(self):
        from turbohud.core.arrows import POINTS_COUNT, POINTS_SECONDS, points_shown

        self.assertEqual(points_shown('55 (+25)', 0.0), ('30', ' (+25)', 1.0))
        total, _gain, glow = points_shown('55 (+25)', POINTS_COUNT / 2)
        self.assertTrue(30 < int(total) < 55)
        self.assertGreater(int(total), 30 + 25 / 2)  # fast, then slowing
        self.assertEqual(points_shown('55 (+25)', POINTS_COUNT)[0], '55')
        self.assertLess(points_shown('55 (+25)', POINTS_COUNT)[2], glow)
        self.assertEqual(points_shown('55 (+25)', POINTS_SECONDS), ('55 (+25)', '', 0.0))  # over: as it is
        self.assertEqual(points_shown('Pts', 0.0), ('Pts', '', 0.0))  # the heading


class StandingsRowsTests(unittest.TestCase):
    def rows(self, players, arrows, now):
        return race.lap_times_rows(players, clock=200_000, arrows=arrows, now=now)

    def test_the_passing_drivers_rows_have_the_arrows(self):
        arrows = PositionArrows()
        ahead, behind = driver('Ada Example', (1000, 2000, 3000)), driver('Bo Sample', (1100, 2100))
        self.rows([ahead, behind], arrows, 10.0)
        ahead, behind = (
            driver('Ada Example', (1000, 2000, 3000)),
            driver('Bo Sample', (1100, 2100, 2900, 3900)),
        )
        rows = self.rows([ahead, behind], arrows, 11.0)
        self.assertTrue(rows[1].text.endswith('Bo Sample'))
        self.assertEqual((rows[1].arrow, rows[1].arrow_since), (UP, 11.0))
        self.assertEqual((rows[2].arrow, rows[2].arrow_since), (DOWN, 11.0))
        self.assertEqual(rows[0].arrow, '')  # the heading

    def test_without_the_tracker_no_arrows(self):
        rows = race.lap_times_rows(
            [driver('Ada Example', (1000,)), driver('Bo Sample', (1100, 2000))], clock=1
        )
        self.assertFalse(any(row.arrow for row in rows))

    def test_nearby_cars_have_the_same_arrows(self):
        # Asked for by the user on 2026-12-12: Nearby cars turns the Standings' arrows too, racing and spectating.
        ahead, behind = (
            driver('Ada Example', (1000, 2000, 3000)),
            driver('Bo Sample', (1100, 2100, 2900, 3900)),
        )
        behind = replace(behind, local=True)
        marks = {'Bo Sample': (UP, 11.0), 'Ada Example': (DOWN, 11.0)}
        rows = race.players_rows([ahead, behind], [behind, ahead], 200_000, arrows=marks)
        named = {row.text.split('. ')[-1]: row for row in rows if row.text}
        self.assertEqual((named['Bo Sample'].arrow, named['Bo Sample'].arrow_since), (UP, 11.0))
        self.assertEqual(named['Ada Example'].arrow, DOWN)
        watched = race.players_rows([ahead, behind], [behind, ahead], 200_000, watching=True, arrows=marks)
        self.assertEqual([row.arrow for row in watched], [UP, DOWN])
        plain = race.players_rows([ahead, behind], [behind, ahead], 200_000)
        self.assertFalse(any(row.arrow for row in plain))

    def test_race_sections_passes_the_tracker_on(self):
        import inspect

        self.assertIn('position_arrows', inspect.signature(race.race_sections).parameters)


class OptionTests(unittest.TestCase):
    def test_on_at_first_and_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertTrue(s.load_settings(path).standings_arrows)
            s.save_settings(path, s.Settings(standings_arrows=False))
            self.assertFalse(s.load_settings(path).standings_arrows)
            path.write_text(json.dumps({'standings_arrows': 0}))
            self.assertTrue(s.load_settings(path).standings_arrows)  # only false turns it off
            self.assertTrue(s.load_settings(path).leader_row)
            s.save_settings(path, s.Settings(leader_row=False))
            self.assertFalse(s.load_settings(path).leader_row)

    def test_in_the_standings_group_of_the_settings_window(self):
        from turbohud.overlay.settings_window import GROUPS

        self.assertIn('standings_arrows', GROUPS['standings'])
        self.assertIn('leader_row', GROUPS['standings'])


def qt_app():
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    if sys.platform == 'win32':  # offscreen finds no fonts there without this
        os.environ.setdefault(
            'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
        )
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def greenish(image, right):
    """Whether any pixel left of x `right` is the arrow's green (or its colour-blind blue: not here)."""
    for x in range(min(right, image.width())):
        for y in range(image.height()):
            colour = image.pixelColor(x, y)
            if colour.alpha() > 200 and colour.green() > 180 and colour.red() < 150:
                return True
    return False


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = qt_app()

    def drawn(self, row):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.hud import hud_lines
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import draw_hud

        image = QImage(300, 40, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        draw_hud(painter, hud_lines([row], 1.0), Theme(), 1.0, 0, 300)
        painter.end()
        return image

    def number_room(self):
        from turbohud.core.hud import MARGIN
        from turbohud.hud.painter import text_advance

        return MARGIN + round(text_advance(' 3.', 13))

    def test_the_arrow_in_the_numbers_place_the_name_as_it_was(self):
        plain = Row(' 3. Ada Example', 'small')
        arrow = Row(' 3. Ada Example', 'small', arrow=UP, arrow_since=time.monotonic() - 1.0)
        with_arrow, without = self.drawn(arrow), self.drawn(plain)
        room = self.number_room()
        self.assertTrue(greenish(with_arrow, room))
        self.assertFalse(greenish(without, room))
        # The name not moved nor cut: the same pixels from just after the number on.
        self.assertEqual(with_arrow.copy(room + 2, 0, 200, 40), without.copy(room + 2, 0, 200, 40))

    def test_new_points_glow_green_then_settle(self):
        # Asked for by the user on 2026-12-12: the points come in with a transition.
        from turbohud.core.arrows import POINTS_SECONDS

        def row(ago):
            since = time.monotonic() - ago if ago is not None else 0.0
            return Row(' 1. Ada Example', 'small', points='55 (+25)', points_since=since)

        self.assertTrue(greenish(self.drawn(row(0.2)), 300))  # (+25) in green
        self.assertFalse(greenish(self.drawn(row(None)), 300))  # as it was before
        self.assertEqual(self.drawn(row(POINTS_SECONDS + 0.1)), self.drawn(row(None)))  # over: as it is

    def test_the_arrow_opens_as_it_turns(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.hud import Line
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import draw_hud

        def arrow_height(elapsed):
            image = QImage(400, 100, QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            painter = QPainter(image)
            line = Line('2. Bo Sample', 40, 'text', 70, arrow=UP, arrow_since=time.monotonic() - elapsed)
            draw_hud(painter, [line], Theme(), 1.0, 0, 400)
            painter.end()
            rows = [
                y
                for x in range(80)
                for y in range(100)
                if (c := image.pixelColor(x, y)).alpha() > 200 and c.green() > 180 and c.red() < 150
            ]
            return max(rows) - min(rows) + 1 if rows else 0

        self.assertEqual(arrow_height(0.05), 0)  # still the number, turning edge on
        self.assertLess(0, arrow_height(0.2))
        self.assertLess(arrow_height(0.2), arrow_height(1.0))  # opening
        self.assertEqual(arrow_height(ARROW_SECONDS - 0.05), 0)  # the number again, turning back

    def test_an_arrow_over_is_the_number_again(self):
        old = Row(' 3. Ada Example', 'small', arrow=UP, arrow_since=time.monotonic() - ARROW_SECONDS - 1)
        self.assertEqual(self.drawn(old), self.drawn(Row(' 3. Ada Example', 'small')))

    def test_the_badges_turn_too(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud.painter import draw_position

        for fill in (QColor(80, 80, 80), None):  # Cockpit's badge, Minimal's faint number
            image = QImage(60, 30, QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            painter = QPainter(image)
            draw_position(painter, 2, 30, 20, 13, '3', fill, 15.0, None, UP, time.monotonic() - 1.0)
            painter.end()
            self.assertTrue(greenish(image, 40), fill)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class TurnTimerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = qt_app()

    def window(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        return window

    def test_new_points_are_drawn_only_as_they_look_different(self):
        # The user (2026-12-23): in capture the flag points come in all the time, and the whole list was drawn 60 times a
        # second for them.
        from unittest import mock

        from turbohud.core.arrows import GLOW_STEPS, POINTS_SECONDS
        from turbohud.overlay import window as overlay

        window, drawn = self.window(), []
        window.update = lambda: drawn.append(True)
        window.show_content([Row(' 1. Ada Example', 'small', points='12 (+3)', points_since=100.0)])
        ticks = int(POINTS_SECONDS * 60)
        with mock.patch.object(overlay.time, 'monotonic') as clock:
            for tick in range(ticks + 2):
                clock.return_value = 100.0 + tick / 60
                window._turn()
        self.assertGreaterEqual(len(drawn), GLOW_STEPS)  # it still counts and fades
        self.assertLessEqual(len(drawn), GLOW_STEPS + 4)  # the counts 9 to 12 besides
        self.assertFalse(window._turn_timer.isActive())

    def test_runs_while_an_arrow_is_there_then_stops(self):
        window = self.window()
        window.show_content([Row(' 1. Ada Example', 'small')])
        self.assertFalse(window._turn_timer.isActive())  # no arrow, no extra frames
        window.show_content([Row(' 1. Ada Example', 'small', arrow=UP, arrow_since=time.monotonic())])
        self.assertTrue(window._turn_timer.isActive())
        window.show_content([Row(' 1. Ada Example', 'small', arrow=UP, arrow_since=time.monotonic() - 10)])
        window._turn()
        self.assertFalse(window._turn_timer.isActive())


if __name__ == '__main__':
    unittest.main()
