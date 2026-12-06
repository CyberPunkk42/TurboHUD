"""HUD styles (asked for by the user on 2026-12-06): Classic and three modern looks, Broadcast,
Cockpit and Minimal, any section in any of them (turbohud.core.styles)."""

import importlib.util
import itertools
import json
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from turbohud.core import presets, styles
from turbohud.core.settings import SectionPlace, Settings, load_settings, save_settings


class StyleTests(unittest.TestCase):
    def test_classic_first_then_the_three_modern_ones(self):
        self.assertEqual(styles.STYLE_NAMES, ('classic', 'broadcast', 'cockpit', 'minimal'))
        self.assertEqual(set(styles.STYLE_TIPS), set(styles.STYLES))
        for style in styles.STYLES.values():
            self.assertIn(style.bars, ('classic', 'segments', 'pill', 'line'))
            self.assertIn(style.text, ('outline', 'plain', 'shadow'))
            self.assertEqual(style.text == 'plain', bool(style.panel), style.name)  # plain text needs a box

    def test_each_modern_style_has_its_own_shipped_font(self):
        self.assertEqual(styles.STYLES['classic'].family, '')  # the global font, as before
        fonts = {name: style.family for name, style in styles.STYLES.items() if name != 'classic'}
        self.assertEqual(fonts, {'broadcast': 'Barlow Condensed', 'cockpit': 'Inter', 'minimal': 'Rajdhani'})
        self.assertEqual(styles.STYLES['cockpit'].numbers, 'JetBrains Mono')
        read_me = (Path(__file__).resolve().parents[1] / 'assets' / 'fonts' / 'README.txt').read_text('utf-8')
        for family in ('Barlow Condensed', 'Inter', 'JetBrains Mono', 'Rajdhani'):
            self.assertIn(family, read_me)

    def test_a_style_from_a_file(self):
        self.assertEqual(styles.style_value('cockpit'), 'cockpit')
        for value in (None, '', 'Cockpit', 'neon', 3, ['minimal']):
            self.assertIsNone(styles.style_value(value))

    def test_a_sections_own_style_wins_over_the_global_one(self):
        self.assertEqual(styles.style_of(None, 'minimal').name, 'minimal')
        self.assertEqual(styles.style_of('broadcast', 'minimal').name, 'broadcast')
        self.assertEqual(styles.style_of(None).name, 'classic')
        self.assertEqual(styles.style_of('gone', 'also gone').name, 'classic')

    def test_the_font_its_own_then_its_styles_then_the_global_one(self):
        broadcast, classic = styles.STYLES['broadcast'], styles.STYLES['classic']
        self.assertEqual(styles.section_family('Teko', broadcast), 'Teko')
        self.assertEqual(styles.section_family('', broadcast), '')  # the system font, chosen
        self.assertEqual(styles.section_family(None, broadcast), 'Barlow Condensed')
        self.assertIsNone(styles.section_family(None, classic))

    def test_a_heading_for_the_broadcast_strip(self):
        from turbohud.core.hud import Row

        driver = Row('Driver', 'small', 'accent', middle='Best', right='Last', lead='Gap')
        lap = Row('Lap 3/10', 'title')
        row = Row('1. A driver', 'medium')
        self.assertTrue(styles.has_heading([driver, row]))  # the Standings' column names
        self.assertTrue(styles.has_heading([lap, row]))
        self.assertFalse(styles.has_heading([lap]))  # nothing under it: a banner, not a heading
        self.assertFalse(styles.has_heading([row, row]))
        self.assertFalse(styles.has_heading([Row('Fuel', 'small'), row]))

    def test_lit_cells(self):
        self.assertEqual(
            [styles.lit_count(f) for f in (-1, 0, 0.01, 0.5, 0.94, 1, 2)], [0, 0, 1, 5, 9, 10, 10]
        )

    def test_cells_fill_the_width_with_even_gaps(self):
        boxes = styles.segment_boxes(10, 120, 10)
        self.assertEqual(len(boxes), 10)
        self.assertAlmostEqual(boxes[0][0], 10)
        self.assertAlmostEqual(boxes[-1][0] + boxes[-1][1], 130)
        gaps = {round(b[0] - (a[0] + a[1]), 6) for a, b in itertools.pairwise(boxes)}
        self.assertEqual(len(gaps), 1)
        self.assertGreater(gaps.pop(), 0)

    def test_rev_dots_in_a_row_and_never_overlapping(self):
        centres, radius = styles.dot_centres(0, 100, 30)
        self.assertEqual(len(centres), 10)
        self.assertAlmostEqual(centres[0], 5)
        self.assertLess(2 * radius, centres[1] - centres[0])

    def test_a_thin_line_in_the_middle_of_its_bar(self):
        self.assertEqual(styles.line_band(10, 10), (13.0, 4.0))
        self.assertEqual(styles.line_band(0, 3), (0.5, 2.0))  # at least 2 px
        self.assertEqual(styles.line_band(0, 1), (0.0, 1))  # never past its bar

    def test_the_cockpit_delta_card_leaves_room_for_the_digits_above_its_track(self):
        (x, y, width, height), (top, room) = styles.card_track(300, 60)
        self.assertGreater(x, 0)
        self.assertAlmostEqual(x + width, 300 - x)
        self.assertLess(y + height, 60)
        self.assertLessEqual(top + room, y)
        self.assertGreater(room, 20)


class SavedStyleTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))

    def test_the_global_style_and_each_sections_own_are_kept(self):
        path = self.folder / 'settings.json'
        places = {
            'laptimes': SectionPlace(0, 0, 200, 300, style='broadcast'),
            'speed': SectionPlace(0, 400, 200, 80),
        }
        save_settings(path, replace(Settings(), hud_style='minimal', sections=places))
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data['hud_style'], 'minimal')
        self.assertEqual(data['sections']['laptimes']['style'], 'broadcast')
        self.assertNotIn('style', data['sections']['speed'])  # the global one
        loaded = load_settings(path)
        self.assertEqual(loaded.hud_style, 'minimal')
        self.assertEqual(loaded.sections['laptimes'].style, 'broadcast')
        self.assertIsNone(loaded.sections['speed'].style)

    def test_classic_where_the_file_has_no_style_or_an_unknown_one(self):
        path = self.folder / 'settings.json'
        save_settings(path, Settings(sections={'speed': SectionPlace(0, 0, 200, 80)}))
        data = json.loads(path.read_text(encoding='utf-8'))
        del data['hud_style']
        data['sections']['speed']['style'] = 'neon'
        path.write_text(json.dumps(data), encoding='utf-8')
        loaded = load_settings(path)
        self.assertEqual(loaded.hud_style, 'classic')
        self.assertIsNone(loaded.sections['speed'].style)

    def test_a_layout_file_keeps_each_sections_style_and_the_global_one_it_was_made_in(self):
        places = {
            'laptimes': SectionPlace(0, 0, 200, 300, style='broadcast'),
            'speed': SectionPlace(0, 400, 200, 80),
        }
        made = presets.with_style(places, 'cockpit')
        self.assertEqual((made['laptimes'].style, made['speed'].style), ('broadcast', 'cockpit'))
        self.assertEqual(presets.with_style(places, 'classic'), places)  # nothing to write
        path = self.folder / 'layout.json'
        presets.save_file(path, made, (1920, 1080), 16)
        _size, read = presets.load_file(path)
        self.assertEqual((read['laptimes'].style, read['speed'].style), ('broadcast', 'cockpit'))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawnStyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self, name, own=None, hud='classic', size=(300, 120)):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == name))
        self.addCleanup(window.close)
        window.own_style, window.hud_style = own, hud
        window.resize(*size)
        window.font = 16
        return window

    @staticmethod
    def image(window):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        window.draw(painter)
        painter.end()
        return image

    def test_a_window_takes_its_style_and_its_font(self):
        window = self.window('times', hud='cockpit')
        self.assertEqual((window.style.name, window.family), ('cockpit', 'Inter'))
        window.own_style = 'minimal'
        self.assertEqual((window.style.name, window.family), ('minimal', 'Rajdhani'))
        window.own_family = 'Teko'
        self.assertEqual(window.family, 'Teko')  # its own font still wins

    def test_a_panel_style_draws_its_box_and_takes_no_group_tint(self):
        from turbohud.core.hud import Row

        window = self.window('times', size=(300, 60))
        window.show_content([Row('Last 1:02.345', 'medium')])
        window.backdrop = True
        self.assertTrue(window.tints_itself())
        self.assertEqual(self.image(window).pixelColor(150, 55).alpha(), 40)  # Classic's light tint
        window.own_style = 'broadcast'
        self.assertFalse(window.tints_itself())  # its panel is its own
        self.assertGreater(self.image(window).pixelColor(150, 55).alpha(), 200)
        window.own_style = 'minimal'
        window.backdrop = False
        self.assertEqual(self.image(window).pixelColor(150, 55).alpha(), 0)  # no box at all

    def test_the_broadcast_heading_strip(self):
        from turbohud.core.hud import Row

        window = self.window('times', own='broadcast', size=(300, 90))
        window.show_content([Row('Lap 3/10', 'title'), Row('Last 1:02.345', 'medium')])
        top = self.image(window).pixelColor(295, 4)
        self.assertGreater(top.red(), 150)  # its accent, red
        self.assertLess(top.green(), 60)

    def test_each_style_draws_the_delta_bar_its_own_way(self):
        from turbohud.core.race import DeltaBarView

        drawn = {}
        for name in styles.STYLE_NAMES:
            window = self.window('deltabar', own=name, size=(240, 50))
            window.delta_view = DeltaBarView(0.5, 1.0, '+0.42')
            image = self.image(window)
            self.assertTrue(
                any(image.pixelColor(x, y).alpha() for x in range(0, 240, 4) for y in range(0, 50, 4)), name
            )
            drawn[name] = bytes(image.constBits())
        self.assertEqual(len(set(drawn.values())), 4)

    def test_each_style_draws_the_level_bars_and_rev_lights(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud import painter
        from turbohud.overlay.window import window_flags  # noqa: F401  (Qt is set up)

        class Bar:
            x, y, width, height, fill, color = 0, 0, 100, 10, 0.5, 'ahead'

        looks = set()
        for name in styles.STYLE_NAMES:
            for revs in (False, True):
                image = QImage(100, 10, QImage.Format_ARGB32_Premultiplied)
                image.fill(Qt.transparent)
                with painter.styled(styles.STYLES[name]):
                    drawing = QPainter(image)
                    painter.draw_level(drawing, Bar(), revs)
                    drawing.end()
                looks.add(bytes(image.constBits()))
        self.assertEqual(len(looks), 5)  # rev lights differ only in the Minimal style: its dots
        self.assertEqual(painter.current_style().name, 'classic')  # outside `styled`


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class StyleListTests(unittest.TestCase):
    """The style lists: Settings > Look > Style, and the move-mode panel's Style per section and
    Global style."""

    @classmethod
    def setUpClass(cls):
        DrawnStyleTests.setUpClass()

    def panel(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        class Native:
            def raise_window(self, window):
                return 'test'

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(panel.close)
        return panel

    def test_every_section_has_a_style_list_with_global_first(self):
        from turbohud.core.hud import RACE_SECTIONS

        panel = self.panel()
        self.assertEqual(set(panel.styles), {s.name for s in RACE_SECTIONS})
        box = panel.styles['laptimes']
        self.assertEqual(
            [box.itemText(i) for i in range(box.count())],
            ['Global', 'Classic', 'Broadcast', 'Cockpit', 'Minimal'],
        )

    def test_picking_a_style_says_so_and_showing_one_does_not(self):
        panel = self.panel()
        said, global_said = [], []
        panel.style_changed.connect(lambda name, style: said.append((name, style)))
        panel.global_style_changed.connect(global_said.append)
        panel.set_style('laptimes', 'broadcast')
        panel.set_global_style('minimal')
        self.assertEqual((said, global_said), ([], []))
        self.assertEqual(panel.styles['laptimes'].currentText(), 'Broadcast')
        self.assertEqual(panel.global_style.currentText(), 'Minimal')
        panel.styles['laptimes'].setCurrentIndex(0)
        panel.styles['deltabar'].setCurrentIndex(3)
        panel.global_style.setCurrentIndex(0)
        self.assertEqual(said, [('laptimes', None), ('deltabar', 'cockpit')])
        self.assertEqual(global_said, ['classic'])

    def test_the_settings_windows_style(self):
        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SettingsWindow(Native(), window_flags(), Theme(), hud_style='cockpit')
        self.addCleanup(window.close)
        self.assertEqual(window.style_choice.currentText(), 'Cockpit')
        chosen = []
        window.style_chosen.connect(chosen.append)
        window.set_hud_style('minimal')  # shown, not said
        window.style_choice.setCurrentIndex(1)
        self.assertEqual(chosen, ['broadcast'])


if __name__ == '__main__':
    unittest.main()
