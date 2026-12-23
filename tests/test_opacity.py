"""Each section's opacity (asked for by the user on 2026-12-23): the whole section fades, its text too."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import presets
from turbohud.core import settings as s


class KeptTests(unittest.TestCase):
    def test_in_the_settings_each_layout_and_a_layout_file(self):
        faint, whole = s.SectionPlace(0, 0, 500, 195, opacity=60), s.SectionPlace(0, 300, 450, 203)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            sections = {'players': faint, 'carstatus': whole}
            s.save_settings(path, s.Settings(sections=sections, presets={1: {'players': faint}}))
            written = json.loads(path.read_text(encoding='utf-8'))['sections']
            self.assertEqual(written['players']['opacity'], 60)
            self.assertNotIn('opacity', written['carstatus'])
            loaded = s.load_settings(path)
            self.assertEqual([loaded.sections[n].opacity for n in sections], [60, 100])
            self.assertEqual(loaded.presets[1]['players'].opacity, 60)
            layout = Path(folder) / 'layout.json'
            presets.save_file(layout, {'players': faint}, (1920, 1080), 16)
            _size, places = presets.read_preset(json.loads(layout.read_text(encoding='utf-8')))[:2]
            self.assertEqual(places['players'].opacity, 60)

    def test_a_wrong_value_is_all_of_it_and_none_is_too_faint(self):
        for wrong in (None, -5, 101, True, '50', 2.5):
            self.assertEqual(s.opacity_value(wrong), 100, wrong)
        self.assertEqual([s.opacity_value(v) for v in (0, 30, 55)], [s.OPACITY_LEAST, 30, 55])


class Native:
    name = 'test'

    def raise_window(self, _widget):
        return 'shown'


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def alphas(self, window):
        from PySide6.QtGui import QImage, QPainter

        image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        window.draw(painter)
        painter.end()
        return bytes(image.constBits())[3::4]

    def test_every_section_fades_as_a_whole(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        for section in RACE_SECTIONS:
            with self.subTest(section=section.name):
                window = SectionWindow(Native(), Theme(), section)
                self.addCleanup(window.deleteLater)
                window.resize(320, 200)
                window.set_locked(False)  # its sample
                whole = self.alphas(window)
                self.assertGreater(max(whole), 0)
                window.section_opacity = 50
                faint = self.alphas(window)
                self.assertLessEqual(max(abs(a / 2 - b) for a, b in zip(whole, faint)), 1.5)

    def test_with_what_a_race_shows_and_beside_the_blue_flags_own_fade(self):
        # The blue flag's fade is SectionWindow.opacity, None for every other section once it has content.
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        for section in RACE_SECTIONS:
            with self.subTest(section=section.name):
                window = SectionWindow(Native(), Theme(), section)
                self.addCleanup(window.deleteLater)
                window.resize(320, 200)
                rows = list(section.samples[0]) if section.samples else []
                window.show_content(rows, opacity=0.8 if section.name == 'blueflag' else None)
                whole = self.alphas(window)
                if rows or section.name == 'blueflag':
                    self.assertGreater(max(whole), 0)
                window.section_opacity = 50
                faint = self.alphas(window)
                self.assertLessEqual(max(abs(a / 2 - b) for a, b in zip(whole, faint)), 1.5)

    def test_its_slider_and_box_on_every_card(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(panel.deleteLater)
        self.addCleanup(panel.close)
        self.assertEqual(set(panel.opacities), {section.name for section in RACE_SECTIONS})
        got = []
        panel.opacity_changed.connect(lambda *change: got.append(change))
        card = panel.opacities['blueflag']
        self.assertEqual((card.value(), card.slider.minimum(), card.follows.isHidden()), (100, 30, True))
        panel.set_opacity('blueflag', 70)  # by the app: nothing said back
        self.assertEqual((card.slider.value(), card.box.value(), got), (70, 70, []))
        card.box.setValue(45)
        card.slider.setValue(80)
        self.assertEqual((card.box.value(), got), (80, [('blueflag', 45), ('blueflag', 80)]))


if __name__ == '__main__':
    unittest.main()
