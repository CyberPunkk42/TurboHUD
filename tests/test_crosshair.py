"""The Crosshair section: its look kept with its place, when it shows, and its drawing."""

import importlib.util
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import simple
from turbohud.core.crosshair import (
    COLOURS,
    DEFAULT,
    SHAPES,
    Crosshair,
    CrosshairView,
    crosshair_data,
    crosshair_value,
)
from turbohud.core.hud import OFF_AT_FIRST, RACE_SECTIONS, drawing_place
from turbohud.core.settings import SectionPlace, Settings, current_preset, load_settings, save_settings

SECTION = next(section for section in RACE_SECTIONS if section.name == 'crosshair')
OWN = Crosshair('diamond', '#2ee06a', 40, 6, True, True, 'dots', '#ff7a00', 120, True)


class LookTests(unittest.TestCase):
    def test_a_file_gives_it_back_and_what_is_wrong_is_as_at_first(self):
        self.assertEqual(crosshair_value(crosshair_data(OWN)), OWN)
        for data in (
            None,
            'dot',
            [],
            {},
            crosshair_data(DEFAULT),
            {'shape': 3, 'colour': 'red', 'line': '5'},
        ):
            self.assertIsNone(crosshair_value(data))
        found = crosshair_value(
            {
                'shape': ['dot'],
                'colour': '#ABCDEF',
                'opacity': 900,
                'line': -4,
                'always': 1,
                'far': 9000,
                'moving_shape': 5,
            }
        )
        self.assertEqual(found, Crosshair(colour='#abcdef', opacity=100, line=1, far=300))

    def test_it_is_kept_with_its_place_and_in_layouts(self):
        from turbohud.core.presets import preset_data, read_preset

        place = SectionPlace(10, 20, 96, 96, crosshair=OWN)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            save_settings(path, Settings(sections={'crosshair': place}, presets={1: {'crosshair': place}}))
            found = load_settings(path)
            self.assertEqual(found.sections['crosshair'].crosshair, OWN)
            self.assertEqual(found.presets[1]['crosshair'].crosshair, OWN)
        _size, places = read_preset(preset_data({'crosshair': place}, (1920, 1080), 20))
        self.assertEqual(places['crosshair'].crosshair, OWN)

    def test_another_look_is_a_changed_layout(self):
        kept = {'crosshair': SectionPlace(10, 20, 96, 96)}
        now = {'crosshair': replace(kept['crosshair'], crosshair=OWN)}
        self.assertEqual(current_preset(now, {1: kept}, [(0, 0, 1920, 1080)], 1), (1, True))

    def test_it_starts_off_in_the_very_middle(self):
        self.assertIn('crosshair', OFF_AT_FIRST)
        x, y, width, height = drawing_place(SECTION, SECTION.bar, (100, 0, 1920, 1080))
        self.assertEqual((x + width / 2, y + height / 2), (1060, 540))

    def test_the_simple_menu_moves_nothing_for_it(self):
        places = {'crosshair': SectionPlace(900, 500, 96, 96), 'radar': SectionPlace(880, 480, 200, 200)}
        self.assertEqual(simple.overlapping(places), set())
        self.assertEqual(simple.parted(places, set(), [(0, 0, 1920, 1080)]), (places, set()))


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

    def picture(self, look, side=96, room=0):
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud.crosshair import draw_crosshair

        image = QImage(side + 2 * room, side + 2 * room, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(room, room)
        draw_crosshair(painter, side, side, look)
        painter.end()
        return image

    def test_every_shape_is_its_own_and_within_its_box(self):
        self.assertEqual(len(SHAPES), 12)
        self.assertEqual(len({bytes(self.picture(Crosshair(shape)).constBits()) for shape in SHAPES}), 12)
        room = 8
        for shape in SHAPES:
            for side in (20, 96, 300):
                for line in (1, 12):
                    with self.subTest(shape=shape, side=side, line=line):
                        image = self.picture(Crosshair(shape, line=line), side, room)
                        whole = side + 2 * room
                        edge = [(i, at) for i in range(whole) for at in (room - 2, whole - room + 1)]
                        inked = [
                            image.pixelColor(x, y).alpha() + image.pixelColor(y, x).alpha() for x, y in edge
                        ]
                        self.assertEqual(max(inked), 0)

    def test_its_colour_and_opacity(self):
        for colour in COLOURS:
            self.assertEqual(self.picture(Crosshair('dot', colour)).pixelColor(48, 48).name(), colour)
        half = self.picture(Crosshair('dot', opacity=50)).pixelColor(48, 48)
        self.assertAlmostEqual(half.alpha(), 128, delta=2)
        self.assertGreater(half.red(), 250)  # not the dark edge through it

    def window(self):
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        window = SectionWindow(Native(), Theme(), SECTION)
        self.addCleanup(window.deleteLater)
        window.resize(96, 96)
        return window

    def test_it_shows_with_missiles_only_or_always(self):
        from PySide6.QtGui import QImage, QPainter

        window = self.window()

        def shown(view, look=DEFAULT):
            window.crosshair = look
            window.show_content(view)
            image = QImage(96, 96, QImage.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            window.draw(painter)
            painter.end()
            return image.pixelColor(48, 48).alpha() > 0

        window.set_locked(True)
        always = Crosshair(always=True)
        found = [shown(CrosshairView(True)), shown(CrosshairView(False)), shown(CrosshairView(False), always)]
        self.assertEqual(found, [True, False, True])
        self.assertEqual([shown([]), shown([], always)], [False, False])  # no event
        window.set_locked(False)
        self.assertTrue(shown([]))

    def test_it_can_be_small(self):
        window = self.window()
        window.resize(20, 20)
        self.assertEqual((window.width(), window.height()), (20, 20))

    def test_its_card(self):
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(panel.deleteLater)
        self.addCleanup(panel.close)
        said = []
        panel.crosshair_changed.connect(said.append)
        panel.set_crosshair(OWN)
        card = panel.crosshair_look
        self.assertEqual((card.shape.currentText(), card.opacity.value(), said), ('Diamond', 40, []))
        self.assertEqual([button.color for button in card.swatches if button.chosen], ['#2ee06a'])
        card.shape.setCurrentIndex(card.shape.findData('dot'))
        card.swatches[0].click()
        card.opacity.setValue(70)
        card.line.setValue(2)
        card.always.setChecked(False)
        self.assertEqual(len(said), 5)
        self.assertEqual(
            said[-1], replace(OWN, shape='dot', colour='#ffffff', opacity=70, line=2, always=False)
        )
        # The moving mark's (the user, 2026-12-31): greyed out while it is off, and where TSU's camera is not read.
        card.moving_shape.setCurrentIndex(card.moving_shape.findData('dot'))
        card.moving_swatches[0].click()
        card.far.setValue(80)
        card.joined.setChecked(False)
        self.assertEqual((said[-1].moving_shape, said[-1].moving_colour), ('dot', '#ffffff'))
        self.assertEqual((said[-1].far, said[-1].joined, said[-1].colour), (80, False, '#ffffff'))
        self.assertTrue(card.far.isEnabled())
        card.moving.setChecked(False)
        self.assertEqual(
            (said[-1].moving, card.far.isEnabled(), card.moving.isEnabled()), (False, False, True)
        )
        panel.set_can_move_crosshair(False)
        self.assertFalse(card.moving.isEnabled())


if __name__ == '__main__':
    unittest.main()
