"""What every section must do, those added later too (asked for by the user on 2026-12-23, after King of the hill came
without some of it): change as it is resized, and be said (changed) once moved or resized."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.hud import RACE_SECTIONS
from turbohud.core.settings import SectionPlace, current_preset

FIXED_SHAPE = {'teamscore'}  # a strip: a box only taller leaves room under it


class Native:
    name = 'test'

    def raise_window(self, _widget):
        return 'shown'


class ChangedTests(unittest.TestCase):
    def test_a_section_moved_or_resized_is_a_changed_layout(self):
        screens = [(0, 0, 1920, 1080)]
        kept = {
            'laptimes': {'columns': ('flag', 'lap')},
            'arenatimes': {'columns': ('flag', 'lap')},
            'carstatus': {'parts': ('fuel',)},
        }  # as the app keeps them
        saved = {s.name: SectionPlace(200, 200, 300, 200, **kept.get(s.name, {})) for s in RACE_SECTIONS}
        self.assertEqual(current_preset(saved, {1: saved}, screens, 1), (1, False))
        for section in RACE_SECTIONS:
            for change in ({'x': 240}, {'y': 240}, {'width': 340}, {'height': 240}, {'tint_strength': 0}):
                with self.subTest(section=section.name, change=change):
                    now = {**saved, section.name: replace(saved[section.name], **change)}
                    self.assertEqual(current_preset(now, {1: saved}, screens, 1), (1, True))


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
