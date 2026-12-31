"""Tint % on every section (asked for by the user on 2026-12-23): the box behind it fades, its text stays."""

import importlib.util
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.hud import RACE_SECTIONS, Row, has_box, has_tint

STYLES = ('classic', 'broadcast', 'cockpit', 'minimal', 'broadcast2', 'turbo')


class Native:
    name = 'test'

    def raise_window(self, _widget):
        return 'shown'


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class BoxStrengthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # Qt's offscreen platform has no fonts there: every letter a filled block
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self, section, style):
        """The section as a race shows it, locked, with its content."""
        from turbohud.core.arenamap import ARENA_SAMPLE
        from turbohud.core.deathmatch import DEATHMATCH_SAMPLE
        from turbohud.core.hill import HILL_SAMPLE
        from turbohud.core.lineup import LINEUP_SAMPLE
        from turbohud.core.pitch import PITCH_SAMPLE
        from turbohud.core.rockets import ROCKETS_SAMPLE
        from turbohud.core.rockets import SECTIONS as ROCKETS_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.core.soccer import SOCCER_SAMPLE
        from turbohud.core.sumo import SUMO_SAMPLE
        from turbohud.core.tagevent import TAG_SAMPLE
        from turbohud.core.teamscore import TEAM_SCORE_SAMPLE
        from turbohud.overlay.window import DELTA_BAR_SAMPLE, SectionWindow

        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.deleteLater)
        window.hud_style = style
        # Wide enough for the longest banner's text, as TurboHUD sizes them: cut off, its letters hid the road.
        window.resize(
            640,
            184
            if section.name in ('hill', 'sumo', 'deathmatch', 'tagevent', 'teamscore', 'soccer', 'teams')
            else 84,
        )
        samples = {'hill': HILL_SAMPLE, 'teamscore': TEAM_SCORE_SAMPLE, 'soccer': SOCCER_SAMPLE}
        samples |= {
            'teams': LINEUP_SAMPLE,
            'sumo': SUMO_SAMPLE,
            'deathmatch': DEATHMATCH_SAMPLE,
            'tagevent': TAG_SAMPLE,
        }
        samples.update(dict.fromkeys(ROCKETS_SECTIONS, ROCKETS_SAMPLE))
        samples['arenamap'] = ARENA_SAMPLE
        samples.update(dict.fromkeys(('pitchmap', 'pitchclose'), PITCH_SAMPLE))
        rows = samples.get(section.name)
        if rows is None:
            rows = list(section.samples[0]) if section.samples else []
        if section.name == 'blueflag':
            rows = [Row('P5', 'title', '#ffffff'), Row('Sunny Rider', 'small', '#ffffff')]
        window.show_content(
            rows,
            opacity=1.0 if section.name == 'blueflag' else None,
            delta_view=DELTA_BAR_SAMPLE if section.name == 'deltabar' else None,
        )
        return window

    def picture(self, window):
        from PySide6.QtGui import QImage, QPainter

        image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        window.draw(painter)
        painter.end()
        return bytes(image.constBits())

    def test_at_50_as_made_and_at_0_the_box_gone_with_its_text_whole(self):
        for section in (s for s in RACE_SECTIONS if has_box(s) and not has_tint(s)):
            for style in STYLES:
                with self.subTest(section=section.name, style=style):
                    window = self.window(section, style)
                    made = self.picture(window)
                    self.assertGreater(max(made[3::4]), 0)
                    window.tint_level = 50
                    self.assertEqual(self.picture(window), made)
                    window.tint_level = 0
                    clear = self.picture(window)[3::4]
                    self.assertGreater(max(clear), 200)  # its text and marks, not faded
                    inside = clear.count(0) / len(clear)
                    self.assertGreater(inside, 0.3)  # the road shows between them

    def test_grabbed_anywhere_in_move_mode_however_clear(self):
        """Windows lets a click through wherever a window is wholly clear."""
        from turbohud.core.hud import IMAGE_SECTIONS

        for section in (*RACE_SECTIONS, IMAGE_SECTIONS[0]):
            with self.subTest(section=section.name):
                window = self.window(section, 'classic')
                window.tint_level, window.backdrop = 0, False
                window.set_wanted(True)
                window.set_locked(False)
                self.assertGreater(min(self.shown(window)), 0)
                if section.name in ('image1', 'crosshair', 'radar', 'trackmap'):
                    window.set_locked(True)
                    self.assertEqual(min(self.shown(window)), 0)  # nothing added over the race

    def shown(self, window):
        """The opacity of each pixel of the window itself, as the system gets it."""
        from PySide6.QtGui import QImage

        image = window.grab().toImage().convertToFormat(QImage.Format_ARGB32_Premultiplied)
        return bytes(image.constBits())[3::4]

    def test_dark_text_takes_its_flags_colour_once_the_box_is_clear(self):
        from turbohud.overlay.window import in_box_colour

        row = Row('SHORTCUT', 'title', '#111111', tail=' 3 s', tail_color='#ffffff', level=(0.5, '#111111'))
        swapped = in_box_colour(row, '#ff8c1a')
        self.assertEqual(
            (swapped.color, swapped.tail_color, swapped.level), ('#ff8c1a', '#ffffff', (0.5, '#ff8c1a'))
        )

    def test_every_card_with_a_box_has_its_slider(self):
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(panel.deleteLater)
        self.addCleanup(panel.close)
        self.assertEqual(
            set(panel.tint_strengths), {section.name for section in RACE_SECTIONS if has_box(section)}
        )
        got = []
        panel.tint_strength_changed.connect(lambda *change: got.append(change))
        panel.set_tint_strength('yellowflag', 20)
        panel.tint_strengths['yellowflag'].slider.setValue(0)
        self.assertEqual(got, [('yellowflag', 0)])


if __name__ == '__main__':
    unittest.main()
