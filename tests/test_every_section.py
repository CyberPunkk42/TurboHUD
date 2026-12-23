"""What every section must do, those added later too (asked for by the user on 2026-12-23, after King of the hill came
without some of it): change as it is resized, and be said (changed) once moved or resized."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.hud import OFF_AT_FIRST, RACE_SECTIONS
from turbohud.core.settings import SectionPlace, current_preset

# On at first, from when no layout could be older than them. A section added now goes in hud.OFF_AT_FIRST: a layout saved
# before it cannot say where it was, so only its being on tells a change (reported by the user on 2026-12-23).
ON_AT_FIRST = {
    *(
        'lap',
        'current',
        'delta',
        'times',
        'fuel',
        'fuelfinish',
        'tires',
        'health',
        'draft',
        'speed',
        'localtime',
    ),
    *('players', 'laptimes', 'yellowflag', 'shortcut', 'leader', 'fastest', 'battle', 'watched', 'blueflag'),
    *('deltabar', 'radar', 'trackmap', 'compass'),
}
KEPT = {'laptimes': {'columns': ('flag', 'lap')}, 'carstatus': {'parts': ('fuel',)}}  # as the app keeps them
FIXED_SHAPE = {'teamscore'}  # a strip: a box only taller leaves room under it


class Native:
    name = 'test'

    def raise_window(self, _widget):
        return 'shown'


class ChangedTests(unittest.TestCase):
    def test_a_section_moved_or_resized_is_a_changed_layout(self):
        screens = [(0, 0, 1920, 1080)]
        saved = {s.name: SectionPlace(200, 200, 300, 200, **KEPT.get(s.name, {})) for s in RACE_SECTIONS}
        self.assertEqual(current_preset(saved, {1: saved}, screens, 1), (1, False))
        for section in RACE_SECTIONS:
            for change in ({'x': 240}, {'y': 240}, {'width': 340}, {'height': 240}, {'tint_strength': 0}):
                with self.subTest(section=section.name, change=change):
                    now = {**saved, section.name: replace(saved[section.name], **change)}
                    self.assertEqual(current_preset(now, {1: saved}, screens, 1), (1, True))

    def test_a_section_newer_than_the_layout_turned_on_is_a_change(self):
        self.assertEqual({s.name for s in RACE_SECTIONS} - OFF_AT_FIRST - ON_AT_FIRST, set())
        screens = [(0, 0, 1920, 1080)]
        off = {
            s.name: SectionPlace(200, 200, 300, 200, s.name not in OFF_AT_FIRST, **KEPT.get(s.name, {}))
            for s in RACE_SECTIONS
        }
        for name in OFF_AT_FIRST:
            with self.subTest(section=name):
                older = {other: place for other, place in off.items() if other != name}
                self.assertEqual(current_preset(off, {1: older}, screens, 1), (1, False))
                now = {**off, name: replace(off[name], visible=True)}
                self.assertEqual(current_preset(now, {1: older}, screens, 1), (1, True))

    def test_every_action_keeps_what_it_changed_but_the_box(self):
        from turbohud.app import with_options

        kept = {'lap': SectionPlace(1, 2, 3, 4)}
        now = {'lap': SectionPlace(9, 9, 9, 9, visible=False, font=17), 'hill': SectionPlace(5, 5, 5, 5)}
        self.assertEqual(
            with_options(kept, now),
            {'lap': SectionPlace(1, 2, 3, 4, visible=False, font=17), 'hill': now['hill']},
        )
        self.assertEqual(with_options(kept, kept), kept)

    def test_the_styles_colours_changed_are_a_change(self):
        screens = [(0, 0, 1920, 1080)]
        kept = {'lap': SectionPlace(200, 200, 300, 200)}
        for saved, now, changed in (({}, {}, False), ({}, {'turbo': ('#ff0000', '')}, True)):
            found = current_preset(kept, {1: kept}, screens, 1, colours={1: saved}, style_colours=now)
            self.assertEqual(found, (1, changed))
        self.assertEqual(  # a layout from before they were kept: any
            current_preset(kept, {1: kept}, screens, 1, style_colours={'turbo': ('#ff0000', '')}), (1, False)
        )


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class ResizedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def drawn(self, section, width, height):
        """Its sample in move mode without the frame round the box, always on a picture of the same size."""
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.deleteLater)
        window.resize(width, height)
        window.set_locked(False)
        window._paint_drawing_border = lambda _painter: None
        picture = QImage(700, 500, QImage.Format_ARGB32_Premultiplied)
        picture.fill(0)
        painter = QPainter(picture)
        window.draw(painter)
        painter.end()
        return bytes(picture.constBits())

    def test_every_drawing_answers_a_taller_a_wider_and_a_larger_box(self):
        for section in (s for s in RACE_SECTIONS if s.bar):
            width, height = section.bar
            usual = self.drawn(section, width, height)
            for wider, taller in ((0, 80), (80, 0), (80, 80)):
                if section.name in FIXED_SHAPE and not wider:
                    continue
                with self.subTest(section=section.name, wider=wider, taller=taller):
                    self.assertNotEqual(self.drawn(section, width + wider, height + taller), usual)


if __name__ == '__main__':
    unittest.main()
