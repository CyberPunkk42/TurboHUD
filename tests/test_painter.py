import importlib.util
import itertools
import os
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class TextPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_overlapping_parts_of_a_letter_are_filled(self):
        # A plus is two overlapping bars in many fonts; filled odd-even, its centre was
        # a hole, which is what made letters such as the 4 look broken.
        from turbohud.hud.painter import text_path

        path = text_path('+', 80)
        self.assertTrue(path.contains(path.boundingRect().center()))

    def test_paths_are_reused(self):
        from turbohud.hud.painter import text_path

        self.assertIs(text_path('0:44', 40), text_path('0:44', 40))

    def test_outlines_go_round_the_text_and_are_not_kept(self):
        # About 220 KB each: 512 kept held about 114 MB in a race (2026-11-20). Their images are kept.
        from turbohud.hud.painter import outline_path, text_path

        outline = outline_path('0:44', 40)
        self.assertIsNot(outline, outline_path('0:44', 40))
        self.assertEqual(outline, outline_path('0:44', 40))
        # The outline reaches a little beyond the letters on every side.
        self.assertTrue(outline.boundingRect().contains(text_path('0:44', 40).boundingRect()))

    def test_measures_are_kept_and_the_same_as_qt_s(self):
        # The lap times and the player list measure their columns every frame: asking Qt
        # each time took most of their drawing (2026-11-12).
        from PySide6.QtGui import QFontMetricsF

        from turbohud.hud import painter
        from turbohud.hud.painter import cap_height, hud_font, text_advance, text_ink, text_path, text_width

        metrics = QFontMetricsF(hud_font(17))
        self.assertEqual(text_advance('+00.000', 17), metrics.horizontalAdvance('+00.000'))
        self.assertEqual(cap_height(17), metrics.capHeight())
        box = text_path('L12', 17).boundingRect()
        self.assertEqual(text_width('L12', 17), box.right() + 17 / 7)
        self.assertAlmostEqual(text_ink('L12', 17)[0], -box.top() + 17 / 14)
        hits = painter._advance.cache_info().hits
        text_advance('+00.000', 17)
        self.assertEqual(painter._advance.cache_info().hits, hits + 1)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class OutlineTests(unittest.TestCase):
    def test_the_outline_is_thick_enough_to_read_without_the_tint(self):
        from turbohud.hud.painter import outline_width

        self.assertEqual(outline_width(70), 10.0)

    def test_small_text_keeps_a_thin_outline_that_leaves_its_letters_open(self):
        from turbohud.hud.painter import outline_width

        self.assertEqual(outline_width(5), 1.2)
        self.assertAlmostEqual(outline_width(10), 10 / 7)
        self.assertLess(outline_width(13), 2.0)
        self.assertLess(outline_width(15), 2.2)


class TextImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_a_text_is_filled_once_and_then_copied(self):
        from turbohud.hud.painter import text_image

        first = text_image('1:23.4', 40, 0xFFFFFFFF, 0xC8000000, 1.0)
        self.assertIs(text_image('1:23.4', 40, 0xFFFFFFFF, 0xC8000000, 1.0), first)
        self.assertIsNot(text_image('1:23.4', 40, 0xFFFF0000, 0xC8000000, 1.0), first)
        self.assertIsNot(text_image('1:23.4', 40, 0xFFFFFFFF, 0xC8000000, 2.0), first)

    def test_large_images_cannot_fill_the_memory(self):
        from turbohud.hud import painter

        limit = painter.IMAGES_LIMIT
        self.addCleanup(setattr, painter, 'IMAGES_LIMIT', limit)
        painter.IMAGES_LIMIT = 200 * 1024
        first = painter.text_image('oldest', 60, 0xFFFFFFFF, 0xC8000000, 2.0)
        for number in range(40):
            painter.text_image(f'{number:04d}', 60, 0xFFFFFFFF, 0xC8000000, 2.0)
        self.assertLessEqual(painter._images_size, 200 * 1024 + 500 * 1024)
        self.assertEqual(
            painter._images_size, sum(entry[0].sizeInBytes() for entry in painter._images.values())
        )
        self.assertIsNot(painter.text_image('oldest', 60, 0xFFFFFFFF, 0xC8000000, 2.0), first)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class ComposedTextTests(unittest.TestCase):
    """Running times and gaps put together from glyph images, each filled once (the tester's
    stutter, 2026-11-12: about 0.9 ms a new text at 2x, 17 new texts a frame)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    @staticmethod
    def placed(found, ratio):
        """{device pixel from the text's start: (r, g, b, a)}, as outlined_text places the image."""
        image, left, top = found
        x0, y0 = round(left * ratio), round(top * ratio)
        pixels = {}
        for y in range(image.height()):
            for x in range(image.width()):
                color = image.pixelColor(x, y)
                if color.alpha():
                    pixels[(x0 + x, y0 + y)] = color.getRgb()
        return pixels

    def differences(self, text, size, ratio):
        from turbohud.hud.painter import _filled_image, composed_image

        filled = self.placed(_filled_image(text, size, 0xFFFFFFFF, 0xC8000000, ratio), ratio)
        composed = self.placed(composed_image(text, size, 0xFFFFFFFF, 0xC8000000, ratio), ratio)
        blank = (0, 0, 0, 0)
        return [
            max(abs(a - b) for a, b in zip(filled.get(at, blank), composed.get(at, blank)))
            for at in set(filled) | set(composed)
        ]

    def test_numbers_are_composed_and_names_are_filled(self):
        from turbohud.hud.painter import composable

        for text in ('1:23.456', '+0.123', '−0.250', '(12.03s)', 'PIT 24.5s', 'CUT 3.0s', 'L12', '+2 L'):
            self.assertTrue(composable(text), text)
        for text in ('Driver01', 'Lap 12/30', 'GT3 P12', ''):
            self.assertFalse(composable(text), text)

    def test_a_composed_number_looks_as_a_filled_one(self):
        # The same places and shapes: only a few edge pixels a little lighter or darker. A
        # colon on its own sits lower than between digits; drawn so, it was off by 255.
        for ratio in (1.0, 2.0):
            for text in ('1:23.456', '+0.123', '(23.45s)', 'PIT 12.3s', '−0.250'):
                for size in (13, 20):
                    differences = self.differences(text, size, ratio)
                    self.assertLess(max(differences), 80, (text, size, ratio))
                    off = sum(d > 8 for d in differences)
                    self.assertLess(off, len(differences) * 0.05, (text, size, ratio))

    def test_a_number_from_kept_places_is_as_one_laid_out_by_itself(self):
        """The Standings' numbers change every frame (2026-12-24): in a font with even digits each is put together from
        the places of its zeros, in another laid out by itself. Either way the same to the pixel."""
        from unittest import mock

        from turbohud.hud import painter

        folder = Path(__file__).resolve().parents[1] / 'assets' / 'fonts'
        families = painter.load_font_files(sorted(folder.glob('*.ttf')))
        texts = ('1:23.456', '+0.123', '−0.250', '-11.747', '(23.45s)', 'PIT 12.3s', 'L14', '14/40', '+2 L')
        even = set()
        for family in families:
            with painter.using(family):
                even.add(painter._even_digits(18, family) is not None)
                for text in texts:
                    for ratio in (1.0, 1.5, 2.0):
                        found = painter.composed_image(text, 18, 0xFF33CC55, 0xC8000000, ratio)
                        with mock.patch.object(painter, '_even_digits', return_value=None):
                            alone = painter.composed_image(text, 18, 0xFF33CC55, 0xC8000000, ratio)
                        with self.subTest(family=family, text=text, ratio=ratio):
                            self.assertEqual(found[1:], alone[1:])
                            self.assertEqual(found[0], alone[0])
        self.assertEqual(even, {True, False})  # the shipped fonts have both kinds

    def test_a_new_number_asks_qt_for_no_layout(self):
        from unittest import mock

        from turbohud.hud import painter

        folder = Path(__file__).resolve().parents[1] / 'assets' / 'fonts'
        painter.load_font_files(sorted(folder.glob('*.ttf')))
        with painter.using('Barlow Condensed'):
            painter.composed_image('+1.234', 18, 0xFFFFFFFF, 0xC8000000, 2.0)
            with mock.patch.object(painter, '_shaped', side_effect=AssertionError('laid out')):
                self.assertIsNotNone(painter.composed_image('+5.678', 18, 0xFFFFFFFF, 0xC8000000, 2.0))

    def test_without_fonts_a_number_is_filled_whole(self):
        # Qt's offscreen platform on Windows has no fonts unless given a folder, and its fallback
        # font's glyphs crashed Python when composed (2026-11-12): such texts are filled instead.
        from unittest import mock

        from turbohud.hud import painter

        with (
            mock.patch.object(painter, 'have_fonts', return_value=False),
            mock.patch.object(painter, 'composed_image', side_effect=AssertionError('composed')),
        ):
            image, _left, _top = painter.text_image('9:87.654', 19, 0xFFFFFFFF, 0xC8000000, 1.0)
        self.assertGreater(image.width(), 0)
        self.assertTrue(painter.have_fonts())  # these tests give Qt the system's fonts

    def test_glyphs_are_kept_so_a_new_number_fills_nothing(self):
        from turbohud.hud import painter

        painter.text_image('0:12.345', 17, 0xFFFFFFFF, 0xC8000000, 2.0)
        kept = len(painter._pieces)
        for number in range(30):
            painter.text_image(f'0:12.{number:03d}', 17, 0xFFFFFFFF, 0xC8000000, 2.0)
        # Only glyphs at places within a device pixel not seen yet: far fewer than 30 texts' worth.
        self.assertLess(len(painter._pieces) - kept, 30)

    def shapes(self, ratio, kept, scale=1.0, tyre='M', step=33, down=0.0):
        """A flag, a tire, a fuel bar, a badge and a strip on 7 rows, from kept images or each drawn anew."""
        from types import SimpleNamespace
        from unittest import mock

        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud import painter

        image = QImage(round(300 * ratio), round(270 * ratio), QImage.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(0)
        to = QPainter(image)
        to.scale(scale, scale)
        to.translate(0, down)
        colours = {name: QColor('#40c060') for name in ('ahead', 'behind', 'lift', 'text', 'accent', 'draft')}
        flag = QImage(
            round(21 * ratio), round(14 * ratio), QImage.Format_ARGB32_Premultiplied
        )  # as TSU's own
        flag.setDevicePixelRatio(ratio)
        flag.fill(QColor('#c03040'))
        for row in range(7):
            if not kept:
                painter._forget_shapes()
            line = SimpleNamespace(
                size=20,
                baseline=30 + step * row,
                tyre=tyre,
                tyre_color='#ffd23f',
                tyre_left=0.6,
                fuel_left=0.8,
            )
            box = QRectF(0, line.baseline - 22.3, 280, 29.4)
            painter.draw_strip(to, box, 8.0, QColor(10, 12, 16, 200), 4.0, QColor('#3fa0ff'))
            with mock.patch.object(painter, '_flag_image', return_value=flag):
                painter.draw_flag(to, 60, line.baseline, 'DE', 20, QColor(0, 0, 0, 220))
            painter.draw_tyre(to, 200.4, line, QColor(0, 0, 0, 220))
            painter.draw_fuel(to, 230.7, line, colours)
            painter.draw_position(to, 12, 30, line.baseline, 20, '7', QColor('white'), 24.0, slant=5.0)
        to.end()
        return image

    def test_kept_shapes_look_as_drawn_anew(self):
        # The Standings' rings, bars, badges and strips from kept images (2026-12-22): the same picture.
        from turbohud.hud import painter

        cases = itertools.product((1.0, 1.25, 1.5, 1.75, 2.0), 'SMH', (31, 33, 34), (0.0, 0.5, 7.0))
        for ratio, tyre, step, down in cases:
            with self.subTest(ratio=ratio, tyre=tyre, step=step, down=down):
                look = {'tyre': tyre, 'step': step, 'down': down}
                images = [self.shapes(ratio, kept=False, **look)]
                painter._forget_shapes()
                images.append(self.shapes(ratio, kept=True, **look))
                anew, kept = (bytes(image.constBits()) for image in images)
                self.assertTrue(any(kept))
                if kept != anew:
                    self.assertLessEqual(max(abs(a - b) for a, b in zip(anew, kept, strict=True)), 4)

    def test_shapes_are_drawn_once_and_cannot_fill_the_memory(self):
        from unittest import mock

        from turbohud.hud import painter

        painter._forget_shapes()
        self.shapes(1.0, kept=True)
        count = len(painter._shapes)
        self.assertLess(count, 20)  # 35 shapes on 7 rows
        self.shapes(1.0, kept=True)
        self.assertEqual(len(painter._shapes), count)
        with mock.patch.object(painter, 'SHAPES_LIMIT', 40 * 1024):
            self.shapes(2.0, kept=True)
            self.assertTrue(painter._shapes_size <= 40 * 1024 or len(painter._shapes) == 1)
        self.assertEqual(painter._shapes_size, sum(image.sizeInBytes() for image in painter._shapes.values()))
        painter._forget_shapes()
        self.shapes(1.0, kept=True, scale=1.3)  # stretched: drawn directly, none kept
        self.assertEqual(len(painter._shapes), 0)

    def test_a_text_reaches_as_far_as_its_letters(self):
        from turbohud.hud import painter

        for text in ('+12.3 1:04.7', '12. Driver Example', 'gj', '...'):
            for size in (13, 20, 36):
                box = painter.text_path(text, size).boundingRect()
                edge = painter.outline_width(size) / 2
                above, below = painter.text_ink(text, size)
                self.assertAlmostEqual(above, edge - box.top(), places=2)
                self.assertAlmostEqual(below, box.bottom() + edge, places=2)

    def test_glyph_images_cannot_fill_the_memory(self):
        from turbohud.hud import painter

        limit = painter.PIECES_LIMIT
        self.addCleanup(setattr, painter, 'PIECES_LIMIT', limit)
        painter.PIECES_LIMIT = 100 * 1024
        for size in range(30, 60):
            painter.composed_image('0123456789', size, 0xFFFFFFFF, 0xC8000000, 2.0)
        self.assertLessEqual(painter._pieces_size, 100 * 1024 + 60 * 1024)
        self.assertEqual(
            painter._pieces_size, sum(found[0].sizeInBytes() for found in painter._pieces.values() if found)
        )

    def test_it_holds_the_whole_text_and_its_outline_for_the_screen(self):
        from turbohud.hud.painter import outline_path, text_image

        image, left, top = text_image('Fuel', 20, 0xFFFFFFFF, 0xC8000000, 2.0)
        self.assertEqual(image.devicePixelRatio(), 2.0)
        box = outline_path('Fuel', 20).boundingRect()
        self.assertLessEqual(left, box.left())
        self.assertLessEqual(top, box.top())
        self.assertGreaterEqual(left + image.width() / 2, box.right())
        self.assertGreaterEqual(top + image.height() / 2, box.bottom())

    def draw(self, draw_it, ratio=1.0):
        from PySide6.QtGui import QImage, QPainter

        image = QImage(round(300 * ratio), round(60 * ratio), QImage.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(0)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        draw_it(painter)
        painter.end()
        return image

    def test_it_looks_as_filling_the_shapes_did(self):
        from PySide6.QtGui import QColor

        from turbohud.hud.painter import outline_path, outlined_text, text_path

        white, dark = QColor('#ffffff'), QColor(0, 0, 0, 200)

        def by_shapes(painter):
            painter.translate(10, 40)
            painter.fillPath(outline_path('Lap 3/13', 24), dark)
            painter.fillPath(text_path('Lap 3/13', 24), white)

        for ratio in (1.0, 2.0):
            with self.subTest(ratio=ratio):
                shapes = self.draw(by_shapes, ratio)
                copied = self.draw(lambda p: outlined_text(p, 10, 40, 'Lap 3/13', 24, white, dark), ratio)
                differ = 0
                for x in range(shapes.width()):
                    for y in range(shapes.height()):
                        one, two = shapes.pixelColor(x, y), copied.pixelColor(x, y)
                        if max(abs(a - b) for a, b in zip(one.getRgb(), two.getRgb())) > 12:
                            differ += 1
                self.assertLess(differ, 8)


class RedrawTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_the_radar_has_no_fill_behind_it(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import Blip, RadarView
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)
        window.show_content([], radar=RadarView(1.0, (Blip(10.0, 0.0, 0.0, 0.3),)))
        image = window.grab().toImage()
        self.assertEqual(image.pixelColor(40, 40).alpha(), 0)  # away from the lines and the cars
        self.assertGreater(image.pixelColor(100, 100).alpha(), 0)  # the local car, in the middle

    def test_a_carried_flag_is_drawn_on_the_radar(self):
        from PySide6.QtGui import QColor

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import Blip, RadarView
        from turbohud.core.settings import Theme
        from turbohud.core.styles import STYLE_NAMES
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(300, 300)
        for style in STYLE_NAMES:
            window.hud_style = style
            for ahead in (6.0, -30.0):  # beside, and behind past the edge: over its arrow
                for flag in ('', '#007FFF'):
                    blip = Blip(ahead, 3.0, 0.0, 0.2, flag=flag)
                    window.show_content([], radar=RadarView(1.0, (blip,), 20.0))
                    image = window.grab().toImage()
                    blue = sum(
                        image.pixelColor(x, y).rgb() == QColor('#007FFF').rgb()
                        for x in range(image.width())
                        for y in range(image.height())
                    )
                    self.assertEqual(blue > 10, bool(flag), (style, ahead))

    def test_a_car_past_the_radars_edge_is_an_arrow_there(self):
        # Asked for by the user on 2026-11-11: the radar no longer zooms out to fit a far car.
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import RADAR_VIEW_MAX, Blip, RadarView
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)

        def shown(ahead, rows):
            view = RadarView(1.0, (Blip(ahead, 0.0, 0.0, 0.2),), RADAR_VIEW_MAX, within=1.0)
            window.show_content([], radar=view)
            image = window.grab().toImage()
            return sum(image.pixelColor(x, y).alpha() > 0 for x in range(85, 116) for y in rows)

        top, bottom = range(3, 14), range(186, 197)
        none = shown(0.0, bottom)  # a car on the local one: what the bottom edge shows anyway
        self.assertGreater(shown(-RADAR_VIEW_MAX * 2, bottom), none + 20)  # far behind: an arrow there
        # Far ahead: no arrow at the top edge (asked for by the user on 2026-11-13).
        self.assertEqual(shown(RADAR_VIEW_MAX * 2, top), shown(0.0, top))

    def test_a_car_of_another_class_is_its_class_colour_with_the_warning_round_it(self):
        # Asked for by the user on 2026-11-11.
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import RADAR_CLASS_COLORS, Blip, RadarView
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)
        blue = RADAR_CLASS_COLORS[0]
        window.show_content([], radar=RadarView(1.0, (Blip(10.0, 0.0, 0.0, 0.3, None, blue),), within=1.0))
        image = window.grab().toImage()
        pixels = [image.pixelColor(x, y) for x in range(80, 121) for y in range(20, 80)]
        self.assertTrue(any(c.blue() > 200 and c.red() < 120 for c in pixels))  # the class colour
        self.assertTrue(
            any(c.red() > 200 and c.green() > 160 and c.blue() < 100 for c in pixels)
        )  # yellow warning

    def test_the_move_mode_sample_follows_the_cone_option(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)
        window.set_locked(False)

        with_cone = window.grab().toImage()
        window.radar_cone = False
        without = window.grab().toImage()
        self.assertNotEqual(with_cone, without)  # only the cone differs between them
        window.radar_cone = True
        self.assertEqual(window.grab().toImage(), with_cone)

    def test_the_cockpit_radar_without_its_bands_and_lines_is_the_plain_one(self):
        # The user, 2026-12-11: a choice between Cockpit's radar and the plain one of before.
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)
        window.set_locked(False)
        plain = window.grab().toImage()
        window.hud_style = 'cockpit'
        with_lines = window.grab().toImage()
        self.assertNotEqual(with_lines, plain)
        window.radar_lines = False
        self.assertEqual(window.grab().toImage(), plain)

    def test_the_cockpit_radar_face_is_its_tint_at_its_strength(self):
        # Asked for by the user on 2026-12-12: the Cockpit radar with the tint options of every other section.
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)
        window.set_locked(False)
        window.hud_style = 'cockpit'

        def corner():  # inside the face, away from its dots and lines
            return window.grab().toImage().pixelColor(14, 100).alpha()

        window.backdrop = False
        bare = corner()
        window.backdrop = True
        usual = corner()
        window.tint_level = 100
        solid = corner()
        window.tint_level = 0
        clear = corner()
        self.assertLess(bare, usual)
        self.assertLess(usual, solid)
        self.assertEqual(clear, bare)

    def test_my_laps_sector_bars_stretch_across_a_box_widened_by_hand(self):
        # Asked for by a player through the user on 2026-12-12: the text stays as it is, the bars stretch.
        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'times'))
        self.addCleanup(window.close)
        window.set_locked(False)  # the move-mode sample: purple, green, a sector to come
        window.show_content([Row('Last 1:21.058', 'medium'), Row('Best 1:20.877', 'medium')])

        def lit_columns():
            image = window.grab().toImage()
            return [
                x
                for x in range(image.width())
                if any(
                    image.pixelColor(x, y).green() > 180 and image.pixelColor(x, y).red() < 140
                    for y in range(image.height())
                )
            ]  # the green sector bar's columns

        window.resize(300, 90)
        plain = lit_columns()
        window.extra_width = 200
        window.resize(500, 90)
        wide = lit_columns()
        self.assertTrue(plain and wide)
        self.assertGreater(len(wide), len(plain) * 1.4)  # the bar about a third of a wider box

    def test_the_cockpit_radar_is_brighter_than_the_plain_one(self):
        # A player, 2026-12-12: the Cockpit radar easier to see; its lines brighter than the plain radar's.
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)
        window.set_locked(False)

        def brightest_line():  # the line down the middle, above the local car
            image = window.grab().toImage()
            return max(image.pixelColor(100, y).alpha() for y in range(15, 40))

        plain = brightest_line()
        window.hud_style = 'cockpit'
        self.assertFalse(window.backdrop)  # no face unless its Tint is on
        self.assertGreater(brightest_line(), plain)

    def test_the_delta_bar_fills_from_the_middle_towards_the_right_side(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import DeltaBarView
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'deltabar'))
        self.addCleanup(window.close)
        window.resize(400, 40)
        window.set_locked(True)
        self.assertTrue(window.show_content([], delta_view=DeltaBarView(0.5, -1.0, '')))
        image = window.grab().toImage()
        green = image.pixelColor(280, 20)
        self.assertGreater(green.green(), green.red())  # ahead and gaining: on the right, green
        self.assertLess(image.pixelColor(100, 20).alpha(), 200)  # the left stays the dark track
        window.show_content([], delta_view=DeltaBarView(-0.5, 1.0, ''))
        image = window.grab().toImage()
        red = image.pixelColor(120, 20)
        self.assertGreater(red.red(), red.green())  # behind and losing: on the left, red
        self.assertLess(
            max(red.red(), red.green(), red.blue()), 230
        )  # never near white: the text reads on it
        window.show_content([], delta_view=DeltaBarView(-1.0, 1.0, ''))
        image = window.grab().toImage()
        self.assertEqual(image.pixelColor(3, 3).alpha(), 0)  # round ends, even filled to the end
        self.assertGreater(image.pixelColor(20, 20).red(), 150)  # but filled inside them
        window.show_content([])
        self.assertEqual(window.grab().toImage().pixelColor(200, 20).alpha(), 0)  # no delta, no bar

    def test_the_delta_bar_colour_fades_from_green_to_red_through_yellow(self):
        from PySide6.QtGui import QColor

        from turbohud.hud.painter import AHEAD_COLOR, BEHIND_COLOR, delta_bar_color

        self.assertEqual(delta_bar_color(-1.0), AHEAD_COLOR)
        self.assertEqual(delta_bar_color(1.0), BEHIND_COLOR)
        half = QColor(delta_bar_color(0.0))
        self.assertGreater(min(half.red(), half.green()), 150)  # yellowish on the way, never white
        self.assertLess(half.blue(), 150)

    def test_the_radar_has_an_outline_only_in_move_mode(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import Blip, RadarView
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'radar'))
        self.addCleanup(window.close)
        window.resize(200, 200)
        window.show_content([], radar=RadarView(1.0, (Blip(10.0, 0.0, 0.0, 0.3),)))
        window.locked = True
        image = window.grab().toImage()
        self.assertEqual(image.pixelColor(40, 1).alpha(), 0)  # on the top edge, away from the lines
        self.assertEqual(image.pixelColor(1, 40).alpha(), 0)  # on the left edge
        self.assertGreater(image.pixelColor(100, 100).alpha(), 0)  # the cars still show
        window.locked = False
        image = window.grab().toImage()
        self.assertGreater(image.pixelColor(40, 1).alpha(), 0)
        self.assertGreater(image.pixelColor(1, 40).alpha(), 0)

    def test_a_section_is_drawn_again_only_when_its_content_changes(self):
        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), RACE_SECTIONS[0])
        self.addCleanup(window.close)
        rows = [Row('Lap 1/3', 'title')]
        self.assertTrue(window.show_content(rows))
        self.assertFalse(window.show_content([Row('Lap 1/3', 'title')]))  # equal, not the same list
        self.assertTrue(window.show_content([Row('Lap 2/3', 'title')]))
        self.assertTrue(window.show_content(window.rows, level=(0.5, 'ahead')))
        self.assertEqual(window.level, (0.5, 'ahead'))

    def section_window(self, **native):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        fake = Native()
        vars(fake).update(native)
        window = SectionWindow(fake, Theme(), RACE_SECTIONS[0])
        self.addCleanup(window.close)
        return window

    def test_a_hidden_section_keeps_its_content_but_needs_no_drawing(self):
        from turbohud.core.race import Row

        window = self.section_window()
        window.set_wanted(False)
        self.assertFalse(window.show_content([Row('Lap 1/3', 'title')]))
        self.assertEqual(window.rows, [Row('Lap 1/3', 'title')])
        window.set_wanted(True)
        self.assertEqual(window.rows, [Row('Lap 1/3', 'title')])  # what showing it draws
        self.assertTrue(window.show_content([Row('Lap 2/3', 'title')]))

    def test_where_the_system_says_so_a_hidden_section_leaves_the_screen(self):
        window = self.section_window(hides_windows=True)
        window.setGeometry(50, 60, 300, 80)
        window.show_on_top()
        window.set_wanted(False)
        self.assertFalse(window.isVisible())
        window.set_locked(False)  # move mode does not bring it back
        self.assertFalse(window.isVisible())
        window.set_locked(True)
        window.set_wanted(True)
        self.assertTrue(window.isVisible())
        self.assertEqual(window.size().toTuple(), (300, 80))
        self.assertEqual(window.pos().toTuple(), (50, 60))

    def test_elsewhere_a_hidden_section_keeps_its_window_on_the_screen(self):
        window = self.section_window()
        window.show_on_top()
        window.set_wanted(False)
        self.assertTrue(window.isVisible())

    def text_box(self, name, rows, size_share=1.0, height=None, centred=False, wider=1.0):
        """(left, top, right, bottom) of the bright pixels in a section at that share of
        its size, and the window's size: the text is white, the pedal bars are not, and
        text this small has hardly a pixel of its exact colour."""
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(section for section in RACE_SECTIONS if section.name == name)
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.text_centred = centred
        window.resize(round(window.base[0] * wider), height or round(window.base[1] * size_share))
        window.show_content(rows)
        image = window.grab().toImage()
        found = [
            (x, y)
            for x in range(image.width())
            for y in range(image.height())
            # Bright and solid: white text, and coloured text (the yellow flag's) too.
            if max(image.pixelColor(x, y).getRgb()[:3]) >= 150 and image.pixelColor(x, y).alpha() >= 150
        ]
        xs, ys = [x for x, _y in found], [y for _x, y in found]
        return (min(xs), min(ys), max(xs), max(ys)), (image.width(), image.height())

    def test_the_speed_stays_centred_between_its_bars_when_shrunk(self):
        from turbohud.core.hud import Row

        for share in (1.0, 0.6, 0.35):
            with self.subTest(share=share):
                # Digits only: it centres on their height.
                (left, top, right, bottom), (width, height) = self.text_box(
                    'speed', [Row('000', 'medium')], share
                )
                self.assertLessEqual(abs(left - (width - 1 - right)), 3)
                self.assertLessEqual(abs(top - (height - 1 - bottom)), 3)

    def test_text_without_bars_keeps_to_the_left_when_shrunk(self):
        from turbohud.core.hud import MARGIN, Row

        (left, _top, _right, _bottom), _size = self.text_box('localtime', [Row('12:34', 'medium')], 0.5)
        self.assertLessEqual(left, MARGIN + 3)

    def test_centred_text_sits_in_the_middle_of_a_wide_box(self):
        from turbohud.core.hud import Row

        rows = [Row('00:00', 'medium')]
        (left, _top, right, _bottom), (width, _height) = self.text_box(
            'localtime', rows, centred=True, wider=4.0
        )
        self.assertLessEqual(abs(left - (width - 1 - right)), 4)
        (left, _top, _right, _bottom), _size = self.text_box('localtime', rows, wider=4.0)
        self.assertLessEqual(left, 18)  # without the option

    def test_digits_do_not_move_centred_text(self):
        from turbohud.core.hud import Row, hud_lines
        from turbohud.hud.painter import centred_x

        narrow, wide = (hud_lines([Row(text, 'medium')])[0] for text in ('11:11', '00:00'))
        self.assertEqual(centred_x(narrow, 400, 14), centred_x(wide, 400, 14))

    def test_every_gear_sits_in_the_middle(self):
        # Measured as a zero, a narrow 1 sat left of the middle and N or R right of it (the user, 2026-12-11).
        from turbohud.core.hud import Row

        for gear in ('1', '4', '7', 'N', 'R'):
            (left, _top, right, _bottom), (width, _height) = self.text_box(
                'localtime', [Row(gear, 'big')], centred=True, wider=4.0
            )
            self.assertLessEqual(abs(left - (width - 1 - right)), 2, gear)

    def test_a_gauges_value_sits_in_the_middle_of_its_ring(self):
        # Measured as zeros, 11% and 100% sat left of the middle: a 1 is narrow (the user, 2026-12-16).
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.hud import Row, gauge_box
        from turbohud.core.settings import Theme
        from turbohud.core.styles import STYLES
        from turbohud.hud.painter import draw_gauge, styled, text_width

        sample = Row('Health', 'medium', right='100%', tail='full', level=(1.0, 'ahead', 'health'))
        for value in ('1%', '11%', '48%', '71%', '100%', '-11.1'):
            with self.subTest(value=value), styled(STYLES['cockpit']):
                box = gauge_box([sample], 2.0, text_width)
                image = QImage(round(box.width), round(box.height), QImage.Format_ARGB32_Premultiplied)
                image.fill(0)
                painter = QPainter(image)
                draw_gauge(
                    painter, 0, 0, box, Row('', 'medium', right=value), Theme()
                )  # no bar: no ring drawn
                painter.end()
                inked = [
                    x
                    for x in range(image.width())
                    if any(image.pixelColor(x, y).alpha() > 90 for y in range(image.height()))
                ]
                self.assertLessEqual(abs((inked[0] + inked[-1] + 1) / 2 - box.width / 2), 1.5)

    def test_a_gear_by_its_ink_in_a_box(self):
        from turbohud.hud.painter import glyph_left, text_advance

        for gear in ('1', 'N', 'R'):
            x = glyph_left(gear, 40, 100, 60)
            self.assertLess(
                abs(x - (100 + (60 - text_advance(gear, 40)) / 2)), 8, gear
            )  # near the advance's middle

    def test_text_stays_inside_narrow_boxes_at_any_size(self):
        from PySide6.QtGui import QColor

        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'times')
        rows = [Row('Last 0:48.442   Best 0:48.442', 'medium')]
        for width, height in ((120, 60), (160, 60), (200, 120), (240, 40), (284, 69), (391, 88)):
            with self.subTest(width=width, height=height):
                window = SectionWindow(Native(), Theme(), section)
                self.addCleanup(window.close)
                window.resize(width, height)
                window.show_content(rows)
                image = window.grab().toImage()
                # The window cuts the text off at its edge: look for ink in its last column.
                edge = [image.pixelColor(image.width() - 1, y) for y in range(image.height())]
                self.assertEqual([c for c in edge if c.alpha() > 0 and c != QColor(0, 0, 0, 0)], [])

    def drawn(self, name, rows, size, backdrop=False, locked=True):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == name))
        self.addCleanup(window.close)
        window.resize(*size)
        window.backdrop = backdrop
        window.locked = locked
        window.show_content(rows)
        return window.grab().toImage()

    def test_the_maps_tint_is_its_dark_square(self):
        from PySide6.QtGui import QColor

        from turbohud.overlay.window import CATCH, MAP_BACK

        def corner(backdrop):
            image = self.drawn('trackmap', [], (240, 240), backdrop=backdrop, locked=False)
            return image.pixelColor(14, 14)

        self.assertGreater(corner(True).alpha(), 0)
        # In move mode over the fill that catches the clicks, too faint to see.
        self.assertAlmostEqual(corner(True).alpha(), QColor(*MAP_BACK).alpha(), delta=CATCH[3])
        self.assertEqual(corner(False).alpha(), CATCH[3])

    def test_the_maps_road_takes_a_fast_laps_colour(self):
        from dataclasses import replace

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow, _sample_map

        class Native:
            def raise_window(self, window):
                return 'test'

        def purple_pixels(road):
            window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'trackmap'))
            self.addCleanup(window.close)
            window.resize(240, 240)
            window.show_content([], trackmap=replace(_sample_map(), road=road))
            image = window.grab().toImage()
            colours = (image.pixelColor(x, y) for x in range(0, 240, 2) for y in range(0, 240, 2))
            return sum(
                1 for c in colours if c.alpha() > 0 and c.red() > c.green() + 60 and c.blue() > c.green() + 60
            )

        self.assertGreater(purple_pixels('#c77dff'), 50)
        self.assertEqual(purple_pixels(''), 0)

    def map_window(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'trackmap'))
        self.addCleanup(window.close)
        window.resize(240, 240)
        return window

    def test_the_maps_road_is_drawn_once_while_only_the_cars_move(self):
        from dataclasses import replace

        from turbohud.core.trackmap import MapDot
        from turbohud.overlay.window import _sample_map

        window = self.map_window()
        sample = _sample_map()
        for step in range(5):
            dot = MapDot(sample.outline.points[step * 7], 'me')
            window.show_content([], trackmap=replace(sample, dots=(dot,)))
            window.grab()
        self.assertEqual(window.road_draws, 1)

    def test_my_own_dot_stays_on_top_and_its_yellow_ring_covers_no_car_below(self):
        # Asked for by the user on 2026-11-11: my dot a little smaller and on top, ringed in yellow
        # when I caused a flag.
        from dataclasses import replace

        from turbohud.core.trackmap import MapDot
        from turbohud.overlay.window import MAP_PADDING, MAP_SIZES, _sample_map, map_transform

        self.assertLess(MAP_SIZES['me'], MAP_SIZES['ahead'])
        window = self.map_window()
        sample = _sample_map()
        where = sample.outline.points[0]
        dots = (MapDot(where, 'ahead'), MapDot(where, 'me', yellow=True))
        window.show_content([], trackmap=replace(sample, dots=dots))
        image = window.grab().toImage()
        size = min(window.width(), window.height())
        scale, x_off, y_off = map_transform(sample.outline.bounds, (size, size), size * MAP_PADDING)
        left, top = (window.width() - size) / 2, (window.height() - size) / 2
        x, y = round(left + x_off + where[0] * scale), round(top + y_off - where[1] * scale)
        middle = image.pixelColor(x, y)
        self.assertGreater(middle.red(), 150)  # the red car below still shows in my ring's middle
        self.assertLess(middle.green(), 120)
        yellow = 0
        for dx in range(-14, 15):
            for dy in range(-14, 15):
                c = image.pixelColor(x + dx, y + dy)
                yellow += c.red() > 200 and c.green() > 180 and c.blue() < 80
        self.assertGreater(yellow, 10)  # the yellow ring round it

    def test_the_maps_road_is_drawn_again_when_what_it_shows_changes(self):
        from dataclasses import replace

        from turbohud.core.trackmap import outline_from_path
        from turbohud.overlay.window import _sample_map

        window = self.map_window()
        sample = _sample_map()
        window.show_content([], trackmap=sample)
        window.grab()
        changes = (
            ('size', lambda: window.resize(200, 200)),
            ('tint', lambda: setattr(window, 'backdrop', True)),
            ('road colour', lambda: window.show_content([], trackmap=replace(sample, road='#c77dff'))),
            (
                'track',
                lambda: window.show_content(
                    [],
                    trackmap=replace(sample, outline=outline_from_path([(0, 0), (30, 10), (60, 30)], False)),
                ),
            ),
        )
        for count, (what, change) in enumerate(changes, start=2):
            with self.subTest(what=what):
                change()
                window.grab()
                self.assertEqual(window.road_draws, count)

    def test_the_kept_road_shows_the_same_map(self):
        from turbohud.overlay.window import _sample_map

        window = self.map_window()
        window.backdrop = True
        window.show_content([], trackmap=_sample_map())
        first = window.grab().toImage()
        second = window.grab().toImage()
        self.assertEqual(window.road_draws, 1)
        self.assertEqual(first, second)
        road = [first.pixelColor(x, 120) for x in range(240)]
        self.assertTrue(
            any(c.alpha() > 200 and c.red() > 150 for c in road)
        )  # the light road crosses the middle row

    def test_sector_bars_turned_off_are_not_drawn(self):
        from turbohud.core.hud import RACE_SECTIONS, Row, Sectors
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        def purple_pixels(shown):
            window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'times'))
            self.addCleanup(window.close)
            window.resize(400, 60)
            window.sector_bars = shown
            window.show_content(
                [Row('Last 1:20.000   Best 1:19.000', 'medium')], level=Sectors(('#c77dff',) * 3)
            )
            image = window.grab().toImage()
            colours = (image.pixelColor(x, y) for x in range(0, 400, 2) for y in range(0, 60, 2))
            return sum(
                1 for c in colours if c.alpha() > 0 and c.red() > c.green() + 60 and c.blue() > c.green() + 60
            )

        self.assertGreater(purple_pixels(True), 20)
        self.assertEqual(purple_pixels(False), 0)

    def test_my_laps_box_is_shorter_without_its_sector_bars(self):
        # Asked for by the user on 2026-12-19, in every style: the box fits what is left, the text as large as before.
        from turbohud.core.hud import RACE_SECTIONS, text_box
        from turbohud.core.settings import Theme
        from turbohud.core.styles import STYLES
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        def box(window, place=(10, 20, 0, 0)):
            return text_box(window.laid, place, window.font, window.measure, window.ink, True, False)

        for style in STYLES:
            with self.subTest(style=style):
                window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'times'))
                self.addCleanup(window.close)
                window.hud_style, window.font = style, 16
                whole = box(window)
                window.sector_bars = False
                short = box(window, whole)
                self.assertEqual(short[:3], whole[:3])  # its corner and its width stay
                self.assertLess(short[3], whole[3])
                bars = whole[3] - short[3]
                window.set_locked(True)
                window.setGeometry(*short)
                window.show_content([])
                window.grab()  # drawn without them
                # A height set by hand with the bars: shorter by just their room, and back with them.
                window.set_height = whole[3] + 30
                self.assertEqual(box(window)[3], whole[3] + 30 - bars)
                window.set_height = whole[3]  # no room added: it fits the content
                self.assertEqual(box(window)[3], short[3])
                # An edge dragged without the bars stays where it was let go, and has their room once they are back.
                window.set_height = 0
                window.set_locked(False)
                dragged = window._text_box(('bottom',), short, 0, 25)
                self.assertEqual(dragged[3], short[3] + 25)
                self.assertEqual(box(window)[3], short[3] + 25)
                window.sector_bars = True
                self.assertEqual(box(window)[3], whole[3] + 25)

    def test_car_status_tint_ends_below_its_last_row(self):
        from turbohud.core.hud import RACE_SECTIONS, Row, text_box
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'carstatus')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.font = 16
        window.backdrop = True
        window.resize(*text_box(section, (0, 0, 0, 0), 16, text_width, text_ink)[2:])
        window.set_locked(True)
        window.show_content([Row('Health 60%', 'medium', level=(0.6, 'behind'))])
        image = window.grab().toImage()
        middle = image.width() // 2
        self.assertGreater(image.pixelColor(middle, 4).alpha(), 0)  # tinted behind the row
        self.assertEqual(image.pixelColor(middle, image.height() - 4).alpha(), 0)  # see-through below

    def test_colour_blind_and_legacy_colours_on_a_bar(self):
        # Asked for by the user on 2026-11-21.
        from turbohud.core.hud import RACE_SECTIONS, Row, text_box
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        def colours(colour_blind=False, legacy=False):
            section = next(s for s in RACE_SECTIONS if s.name == 'tires')
            window = SectionWindow(Native(), Theme(), section)
            self.addCleanup(window.close)
            window.font = 16
            window.resize(*text_box(section, (0, 0, 0, 0), 16, text_width, text_ink)[2:])
            window.colour_blind, window.legacy = colour_blind, legacy
            window.set_locked(True)
            window.show_content([Row('Tires 100%', 'medium')], level=(1.0, 'ahead'))
            image = window.grab().toImage()
            found = set()
            for x in range(0, image.width(), 2):
                for y in range(image.height()):
                    c = image.pixelColor(x, y)
                    if c.alpha() == 255:
                        found.add(c.name())
            return found

        self.assertIn('#5ee07a', colours())  # TurboHUD's green
        blind = colours(colour_blind=True)
        self.assertIn('#56b4e9', blind)  # sky blue instead
        self.assertNotIn('#5ee07a', blind)
        legacy = colours(legacy=True)
        self.assertIn('#3a7878', legacy)  # TSU's tire colour
        self.assertNotIn('#5ee07a', legacy)

    def test_car_status_draws_a_bar_under_each_row_that_has_one(self):
        from turbohud.core.hud import RACE_SECTIONS, Row, text_box
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'carstatus')

        def coloured(rows):
            window = SectionWindow(Native(), Theme(), section)
            self.addCleanup(window.close)
            window.font = 13
            window.resize(*text_box(section, (0, 0, 0, 0), 13, text_width, text_ink)[2:])
            window.set_locked(True)
            window.show_content(rows)
            image = window.grab().toImage()
            pixels = [
                image.pixelColor(x, y) for x in range(0, image.width(), 2) for y in range(image.height())
            ]
            green = sum(1 for c in pixels if c.alpha() > 0 and c.green() > c.red() + 60)
            red = sum(1 for c in pixels if c.alpha() > 0 and c.red() > c.green() + 60)
            return green, red

        with_bars = [
            Row('Health 100%', 'medium', level=(1.0, 'ahead')),
            Row('Fuel 20.0%', 'medium', level=(1.0, 'behind')),
            Row('Finish -2.0 laps', 'medium'),
        ]
        green, red = coloured(with_bars)
        self.assertGreater(green, 20)
        self.assertGreater(red, 20)
        self.assertEqual(coloured([Row('Health 100%', 'medium'), Row('Fuel 20.0%', 'medium')]), (0, 0))

    def test_only_the_number_changes_and_the_label_stays(self):
        from turbohud.core.hud import Row

        def picture(number):
            row = Row(number, 'medium', 'ahead', tail=' vs best', tail_color='ahead', slot='+00.000')
            return self.drawn('delta', [row], (300, 40))

        first = picture('+1.111')
        # The label starts past the widest number, whatever the size the box gives.
        from turbohud.core.hud import MARGIN, RACE_SECTIONS, drawn_scale, hud_lines, tight_height
        from turbohud.hud.painter import text_advance, text_ink, text_width

        section = next(s for s in RACE_SECTIONS if s.name == 'delta')
        normal = tight_height(section, 1.0, text_ink)
        row = Row('+1.111', 'medium', tail=' vs best', slot='+00.000')
        scale = drawn_scale(section, (300, 40), [row], normal, 1.0, text_ink, text_width)
        size = hud_lines([row], scale)[0].size
        from_x = round(MARGIN * scale + text_advance('+00.000 ', size))  # past the space before it
        for number in ('+8.888', '\u22120.505', '+7.417', '+10.250', '\u221212.000', '0.000'):
            other = picture(number)
            with self.subTest(number=number):
                differ = sum(
                    first.pixelColor(x, y) != other.pixelColor(x, y)
                    for x in range(from_x, first.width())
                    for y in range(first.height())
                )
                self.assertEqual(differ, 0)
        self.assertNotEqual(first, picture('+8.888'))

    def test_digits_are_all_as_wide_in_the_hud_s_font(self):
        from PySide6.QtGui import QFontInfo

        from turbohud.hud.painter import hud_font, text_advance

        widths = {round(text_advance(digit, 40), 2) for digit in '0123456789'}
        if len(widths) > 1 and QFontInfo(hud_font(40)).family() != '.AppleSystemUIFont':
            self.skipTest('this font has no digits of one width')
        self.assertEqual(len(widths), 1)

    def test_a_running_number_keeps_its_height_on_screen(self):
        from turbohud.core.hud import Row

        def tall(text, style, name, size):
            image = self.drawn(name, [Row(text, style)], size)
            rows = [
                y
                for y in range(image.height())
                if any(image.pixelColor(x, y).alpha() > 40 for x in range(image.width()))
            ]
            return rows[-1] - rows[0]

        for name, style, first, second, size in (
            ('current', 'big', '1:11.1', '8:00.8', (210, 46)),
            ('delta', 'medium', '+1.111 vs best', '+8.800 vs best', (230, 26)),
        ):
            with self.subTest(section=name):
                # Within a pixel: round digits reach a little further than flat ones.
                self.assertAlmostEqual(
                    tall(first, style, name, size), tall(second, style, name, size), delta=1
                )

    def test_the_tint_does_not_follow_the_digits(self):
        from turbohud.core.hud import Row

        def tint_right(text):
            image = self.drawn('current', [Row(text, 'big')], (400, 46), backdrop=True)
            return max(x for x in range(image.width()) if image.pixelColor(x, 2).alpha() > 0)

        self.assertEqual(tint_right('1:11.1'), tint_right('8:88.8'))

    def test_the_tint_fills_the_whole_section(self):
        # The player list with two drivers in a box made for more: the tint reached only to the
        # last driver (reported by the user on 2026-11-14).
        from turbohud.core.hud import Row

        rows = [Row('1. Somebody', 'small', right='+1.000'), Row('2. Another', 'small', right='+2.000')]
        for name, size in (('players', (260, 300)), ('current', (400, 120)), ('fuel', (300, 200))):
            with self.subTest(section=name):
                image = self.drawn(name, rows, size, backdrop=True)
                w, h = image.width(), image.height()
                for x, y in ((w // 2, 1), (w // 2, h - 2), (1, h // 2), (w - 2, h // 2), (w // 2, h - 8)):
                    self.assertGreater(image.pixelColor(x, y).alpha(), 0, (x, y))

    def test_no_tint_without_the_option(self):
        from turbohud.core.hud import Row

        image = self.drawn('players', [Row('1. Somebody', 'small', right='+1.000')], (260, 300))
        self.assertEqual(image.pixelColor(130, 290).alpha(), 0)

    def test_the_move_mode_grid(self):
        from turbohud.overlay.window import grid_lines

        lines = grid_lines(1920)
        self.assertIn((960, 'centre'), lines)
        self.assertEqual([at for at, kind in lines if kind == 'centre'], [960])
        self.assertIn((100, 'major'), lines)
        self.assertIn((20, 'minor'), lines)
        self.assertNotIn(0, [at for at, _ in lines])  # no line on the screen's edge
        self.assertEqual(len(lines), 1920 // 20 - 1)  # 960 is a grid line and the centre once
        self.assertEqual([at for at, _ in lines], sorted(at for at, _ in lines))
        self.assertIn((541, 'centre'), grid_lines(1083))  # an odd size: the centre between lines

    def test_the_grid_window_draws_lines_and_lets_clicks_through(self):
        from PySide6.QtCore import Qt

        from turbohud.overlay.window import GridWindow

        grid = GridWindow(None)
        self.addCleanup(grid.close)
        grid.resize(400, 300)
        self.assertTrue(grid.windowFlags() & Qt.WindowTransparentForInput)
        image = grid.grab().toImage()
        self.assertGreater(image.pixelColor(200, 10).alpha(), 0)  # the centre line
        self.assertGreater(image.pixelColor(100, 37).alpha(), 0)  # a major line
        self.assertEqual(image.pixelColor(110, 37).alpha(), 0)  # between the lines

    def test_on_the_design_screen_the_grid_is_in_the_sizes_pixels(self):
        # Asked for by the user on 2026-12-11: only the design frame, its lines at the frame's scale.
        from turbohud.overlay.window import GridWindow

        grid = GridWindow(None)
        self.addCleanup(grid.close)
        grid.scale = 0.5
        grid.resize(400, 300)  # stands for 800 x 600
        image = grid.grab().toImage()
        self.assertGreater(image.pixelColor(200, 37).alpha(), 0)  # the centre line, 400 of 800
        self.assertGreater(image.pixelColor(50, 37).alpha(), 0)  # a major line: 100 of the size, 50 here
        self.assertGreater(image.pixelColor(10, 37).alpha(), 0)  # a minor one every 10 here
        self.assertEqual(image.pixelColor(52, 37).alpha(), 0)  # between the lines

    def test_each_line_is_centred_on_its_own(self):
        from turbohud.core.hud import Row

        rows = [Row('Draft 000%', 'medium'), Row('Another line of small text', 'small')]
        (left, _t, right, _b), (width, _h) = self.text_box('draft', rows, centred=True, wider=2.0)
        self.assertLessEqual(abs(left - (width - 1 - right)), 6)

    def test_the_speed_and_a_list_ignore_the_option(self):
        from turbohud.core.hud import Row

        rows = [Row('1. Somebody', 'small', right='+1.000')]
        self.assertEqual(self.text_box('players', rows, centred=True), self.text_box('players', rows))
        rows = [Row('000', 'medium')]
        self.assertEqual(self.text_box('speed', rows, centred=True), self.text_box('speed', rows))

    def test_a_full_lap_times_list_fits_its_box(self):
        from turbohud.core.hud import Row

        rows = [Row('Driver', 'small', 'accent', middle='Best', right='Lap')]
        rows += [
            Row(f'{n}. Driver', 'small', flag='DE', middle='0:00.000', right='0:00.0') for n in range(1, 21)
        ]
        (_left, top, _right, bottom), (_width, height) = self.text_box('laptimes', rows)
        self.assertGreaterEqual(top, 1)
        self.assertLessEqual(bottom, height - 2)

    def test_the_text_shrinks_with_the_box(self):
        from turbohud.core.hud import Row

        rows = [Row('12:34', 'medium')]

        def tall(share):
            # Wide enough for the height to set the size.
            (_left, top, _right, bottom), _size = self.text_box('localtime', rows, share, wider=3.0)
            return bottom - top

        self.assertGreater(tall(2.0), tall(1.0))
        self.assertLess(tall(0.7), tall(1.0))

    def test_every_text_section_fits_closely_in_its_box(self):
        from turbohud.core.hud import RACE_SECTIONS

        for section in RACE_SECTIONS:
            if section.bar or section.background:  # a bright box, not text: see the yellow flag's test
                continue
            for share in (1.0, 2.0, 0.6):
                with self.subTest(section=section.name, share=share):
                    (_left, top, _right, bottom), (_width, height) = self.text_box(
                        section.name, list(section.samples[0]), share
                    )
                    self.assertGreaterEqual(top, 1)
                    self.assertLessEqual(bottom, height - 2)


class YellowFlagLookTests(unittest.TestCase):
    """The yellow flag on a yellow box with dark text (asked for by the user on 2026-11-11)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_a_yellow_box_behind_dark_text_only_while_there_is_a_flag(self):
        from turbohud.core import race
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'yellowflag')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.resize(*window.base)
        window.set_locked(True)
        rows = race.yellow_rows((race.Incident('Someone', 'stopped', 0),), self._state())
        window.show_content(rows)
        image = window.grab().toImage()
        colours = [image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())]
        yellow = [
            c for c in colours if c.alpha() > 200 and c.red() > 220 and c.green() > 180 and c.blue() < 80
        ]
        dark = [c for c in colours if c.alpha() > 200 and max(c.red(), c.green(), c.blue()) < 60]
        self.assertGreater(len(yellow), len(colours) // 10)  # a solid yellow box
        self.assertGreater(len(dark), 50)  # with dark text on it
        window.show_content([])
        self.assertEqual(
            window.grab().toImage().pixelColor(window.width() // 2, 10).alpha(), 0
        )  # no flag, no box

    def test_the_box_keeps_its_size_and_the_text_too_whatever_is_listed(self):
        # Reported by the user on 2026-11-11: the box grew and shrank with each incident.
        from turbohud.core import race
        from turbohud.core.hud import RACE_SECTIONS, drawn_scale, tight_height
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'yellowflag')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.resize(*window.base)
        window.set_locked(True)

        def yellow_box(names, kind):
            rows = race.yellow_rows(tuple(race.Incident(n, kind, 0) for n in names), self._state())
            window.show_content(rows)
            image = window.grab().toImage()
            spots = [
                (x, y)
                for x in range(image.width())
                for y in range(image.height())
                if image.pixelColor(x, y).alpha() > 200
                and image.pixelColor(x, y).blue() < 80
                and image.pixelColor(x, y).red() > 220
            ]
            xs, ys = [x for x, _y in spots], [y for _x, y in spots]
            scale = drawn_scale(
                section,
                (window.width(), window.height()),
                rows,
                tight_height(section, 1.0, text_ink),
                1.0,
                text_ink,
                text_width,
            )
            return (min(xs), min(ys), max(xs), max(ys)), scale

        one, one_scale = yellow_box(['A'], 'slow')
        three, three_scale = yellow_box(['Someone', 'Somebody else', 'Third driver'], 'respawned')
        self.assertEqual(one, three)
        self.assertGreater(one[2] - one[0], window.width() - 4)  # the whole box, as move mode sized it
        self.assertGreater(one[3] - one[1], window.height() - 4)
        self.assertEqual(one_scale, three_scale)  # the text keeps its size

    def test_the_heading_is_in_the_middle_and_the_drivers_on_the_left(self):
        # Asked for by the user on 2026-11-11.
        from turbohud.core import race
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'yellowflag')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.resize(*window.base)
        window.set_locked(True)
        rows = race.yellow_rows((race.Incident('Ab', 'slow', 0),), self._state())
        self.assertEqual([row.centred for row in rows], [True, False])
        window.show_content(rows)
        image = window.grab().toImage()
        dark = [
            (x, y)
            for x in range(image.width())
            for y in range(image.height())
            if image.pixelColor(x, y).alpha() > 200 and max(image.pixelColor(x, y).getRgb()[:3]) < 60
        ]
        middle_y = (min(y for _x, y in dark) + max(y for _x, y in dark)) / 2
        heading = [x for x, y in dark if y < middle_y]
        driver = [x for x, y in dark if y > middle_y]
        self.assertAlmostEqual((min(heading) + max(heading)) / 2, image.width() / 2, delta=6)
        self.assertLess(min(driver), image.width() / 6)  # the driver's line starts on the left

    def test_cockpit_shows_its_yellow_flag_box_for_a_single_car(self):
        # Reported by the user on 2026-12-10: in Cockpit the names showed without the YELLOW FLAG box until a
        # second car joined (a heading and one car are two rows; the box was drawn only from three).
        from turbohud.core import race, styles
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'yellowflag')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.hud_style = 'cockpit'
        window.resize(*window.base)
        window.set_locked(True)
        box = styles.FLAG_BOXES['yellow'][1]
        target = (int(box[1:3], 16), int(box[3:5], 16), int(box[5:7], 16))

        def box_pixels(names):
            window.show_content(
                race.yellow_rows(tuple(race.Incident(n, 'stopped', 0) for n in names), self._state())
            )
            image = window.grab().toImage()
            return sum(
                1
                for x in range(image.width())
                for y in range(image.height())
                if image.pixelColor(x, y).getRgb()[:3] == target
            )

        one, two = box_pixels(['Someone']), box_pixels(['Someone', 'Somebody else'])
        self.assertGreater(one, 100)  # the YELLOW FLAG box with one car
        self.assertGreater(one, two // 2)  # about as large as with two

    def _state(self):
        from turbohud.core import race

        me = race.PlayerState('Me', 0, 1, ((0,), (0, 1000)), local=True)
        return race.LapState(
            clock=0,
            time_limit=0,
            laps_completed=1,
            laps_to_finish=5,
            lap_starts=[0, 0],
            players=(me,),
            gates=(((0, 0), (1, 1)),) * 9,
        )


class MovePanelPresetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def panel(self, **options):
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        class Native:
            def raise_window(self, window):
                return 'test'

        panel = MovePanel(Native(), RACE_SECTIONS, True, **options)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        return panel

    def test_nothing_in_the_window_is_cut_off(self):
        # Reported by the user on 2026-12-15: drop-downs cut off. Found with it: "px" in the place boxes, long font
        # names, and the tint strength's - and + (empty), all given a width before the window's own style.
        self._nothing_cut_off()

    def test_nothing_in_the_window_is_cut_off_in_windows_11s_look(self):
        # Reported by the user on 2026-12-24: Size px said "lobal". The tests draw in Qt's Fusion look; Windows 11's own, which the
        # app has there, keeps more room free inside a number box.
        from PySide6.QtWidgets import QStyleFactory

        styles = QStyleFactory.keys()
        if 'windows11' not in styles:
            self.skipTest('only on Windows 11')
        usual = self.app.style().objectName()
        self.app.setStyle('windows11')
        self.addCleanup(self.app.setStyle, usual)
        self._nothing_cut_off()

    def test_no_part_of_the_window_shows_as_a_window_of_its_own(self):
        # Reported by the user on 2026-12-24: as TurboHUD started, very small windows came and went in the middle of the
        # screen. They were the narrow Layouts page's words, shown while they belonged to no window yet.
        from PySide6.QtCore import QEvent, QObject
        from PySide6.QtWidgets import QApplication, QWidget

        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        names = []

        class Shown(QObject):
            def eventFilter(self, watched, event):
                if event.type() == QEvent.Show and isinstance(watched, QWidget) and QWidget.isWindow(watched):
                    names.append(type(watched).__name__)
                return False

        shown = Shown()
        self.app.installEventFilter(shown)
        self.addCleanup(self.app.removeEventFilter, shown)
        panel = self.panel(saved_presets=(1, 2), layout_cameras={}, layout_buttons={})
        panel.adopt_settings(SettingsWindow(panel.native, window_flags(), Theme()))
        panel.fit_height(None)
        self.assertEqual(names, [])  # measured wide and narrow, before it shows
        panel.show()
        panel.resize(panel.minimumWidth(), 800)
        panel.layouts.set_presets_saved({1, 3})  # a layout gone and a new one, folded
        QApplication.processEvents()
        panel.resize(1300, 800)
        QApplication.processEvents()
        self.assertEqual(names, ['MovePanel'])

    def test_a_narrow_window_is_a_list_with_nothing_cut_off(self):
        # Asked for by the user on 2026-12-24: made narrower, what stands side by side goes under each other.
        from PySide6.QtCore import QPoint
        from PySide6.QtWidgets import (
            QAbstractButton,
            QAbstractSpinBox,
            QApplication,
            QComboBox,
            QLabel,
            QScrollArea,
            QWidget,
        )

        from turbohud.core.settings import Theme
        from turbohud.overlay.layouts_window import LIST_LEAST
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        panel = self.panel(
            saved_presets=(1, 2), preset_names={1: 'A layout with a long name'}, layout_cameras={}
        )
        window = SettingsWindow(
            panel.native, window_flags(), Theme(), colours=('chosen', ('lap',), [('lap', 'Race progress')])
        )
        panel.adopt_settings(window)
        panel.fit_height(None)
        panel.set_screens([((i * 1920, 0, 1920, 1080), f'Screen {i}') for i in range(3)])
        panel.show()
        QApplication.processEvents()
        layouts, race = panel.layouts, panel.layouts.mode_boxes

        def at(widget):
            return widget.mapTo(panel, QPoint(0, 0))

        opened, least = panel.width(), panel.minimumWidth()
        self.assertLess(least, opened - 100)
        self.assertFalse(panel.layout().hasHeightForWidth())  # else Windows gives the window that height
        kinds = (QLabel, QAbstractButton, QComboBox, QAbstractSpinBox)
        cut = []
        for width in (least, (least + opened) // 2, opened):
            panel.resize(width, 800)
            for page in panel.pages:
                panel.show_page(page)
                for name in panel.details if page == 'sections' else ('',):
                    if name:
                        panel.show_section(name)
                    QApplication.processEvents()
                    for area in panel.pages[page].findChildren(QScrollArea):
                        if area.isVisible() and area.horizontalScrollBar().maximum():
                            cut.append((width, page, name, 'scrolls across'))
                    for widget in panel.findChildren(QWidget):
                        if not isinstance(widget, kinds) or not widget.isVisible():
                            continue
                        need = min(
                            widget.minimumSizeHint().width(), widget.maximumWidth()
                        )  # a swatch is small
                        need = min(need, LIST_LEAST) if isinstance(widget, QComboBox) else need
                        right = at(widget).x() + widget.width()
                        if widget.width() < need or right > panel.width():
                            cut.append((width, page, name, type(widget).__name__, widget.width(), need))
        self.assertEqual(cut, [])

        panel.resize(least, 800)
        panel.show_page('layouts')
        QApplication.processEvents()
        self.assertGreater(at(race['race/watch']).y(), at(race['race']).y())  # Watching under Driving
        self.assertEqual(at(race['race/watch']).x(), at(race['race']).x())
        name = layouts.name_boxes[1]
        self.assertFalse(name.isVisible())  # one line for each layout, its options once opened
        self.assertEqual(at(layouts.line_names[1]).y() // 40, at(layouts.preset_loads[1]).y() // 40)
        panel.show_page('sections')
        QApplication.processEvents()
        self.assertGreater(at(panel.card_frame).y(), at(panel.list_frame).y())  # the options under the list
        panel.resize(opened, 800)  # wide again: side by side as before
        QApplication.processEvents()
        self.assertGreater(at(panel.card_frame).x(), at(panel.list_frame).x())
        panel.show_page('layouts')
        QApplication.processEvents()
        self.assertEqual(at(race['race/watch']).y(), at(race['race']).y())
        self.assertEqual(at(layouts.preset_loads[1]).y(), at(name).y())

    def test_a_narrow_windows_layouts_are_one_line_each_and_open_one_at_a_time(self):
        # The user's choice, 2026-12-24: every box and button of every layout was too much under each other.
        from PySide6.QtWidgets import QApplication

        panel = self.panel(
            saved_presets=(1, 2, 3),
            preset_names={1: 'Race', 2: 'Soccer'},
            preset_keys={1: 2},
            layout_cameras={},
        )
        layouts = panel.layouts
        panel.fit_height(None)
        panel.show()
        for _ in range(3):  # its one fit after it shows, which would make it wide again
            QApplication.processEvents()
        panel.resize(panel.minimumWidth(), 800)
        panel.show_page('layouts')
        QApplication.processEvents()

        def seen(number):
            stores = (layouts.name_boxes, layouts.key_boxes, layouts.camera_boxes, layouts.preset_ups)
            stores += (layouts.preset_downs, layouts.preset_saves, layouts.preset_deletes)
            return {store[number].isVisible() for store in stores}

        self.assertEqual([seen(n) for n in (1, 2, 3)], [{False}] * 3)
        self.assertTrue(all(layouts.preset_loads[n].isVisible() for n in (1, 2, 3)))
        self.assertEqual(layouts.line_names[1].text(), 'Race')
        self.assertIn('1', layouts.line_keys[2].text())
        self.assertEqual(layouts.line_keys[1].text(), 'No key')
        layouts.open_buttons[1].click()
        self.assertEqual([seen(n) for n in (1, 2, 3)], [{True}, {False}, {False}])
        layouts.open_buttons[2].click()  # another one: the first closes
        self.assertEqual([seen(n) for n in (1, 2, 3)], [{False}, {True}, {False}])
        layouts.name_boxes[2].setText('Goals')
        layouts._renamed(2)
        self.assertEqual(layouts.line_names[2].text(), 'Goals')
        layouts.preset_downs[2].click()  # moved, it stays open
        QApplication.processEvents()
        self.assertTrue(layouts.narrow)
        self.assertEqual(seen(2), {True})
        self.assertGreater(layouts.open_buttons[2].y(), layouts.open_buttons[3].y())
        layouts.open_buttons[2].click()
        self.assertEqual(seen(2), {False})
        layouts.set_presets_saved({1, 2, 3, 4})
        layouts.edit_name(4)  # a new one: open, for its name to be typed
        self.assertEqual(seen(4), {True})
        layouts.set_presets_saved({1, 2, 3})  # deleted while open
        QApplication.processEvents()
        self.assertIsNone(layouts.opened)
        panel.resize(1300, 800)  # wide: everything on its line, as before
        QApplication.processEvents()
        self.assertEqual([seen(n) for n in (1, 2, 3)], [{True}] * 3)
        self.assertFalse(layouts.open_buttons[1].isVisible())
        self.assertEqual(layouts.name_boxes[1].y(), layouts.preset_loads[1].y())

    def _nothing_cut_off(self):
        from PySide6.QtWidgets import (
            QAbstractButton,
            QApplication,
            QComboBox,
            QLineEdit,
            QSpinBox,
            QStyle,
            QStyleOptionComboBox,
            QStyleOptionFrame,
        )

        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        panel = self.panel()
        window = SettingsWindow(panel.native, window_flags(), Theme())
        panel.adopt_settings(window)
        panel.set_fonts({'A Font With Quite A Long Name Bold': 'long.ttf'}, '')
        panel.resize(1400, 1400)
        panel.show()
        cut = []
        for page in panel.pages:
            panel.show_page(page)
            for name in panel.details if page == 'sections' else ('',):
                if name:
                    panel.show_section(name)
                QApplication.processEvents()
                for box in panel.findChildren(QComboBox):
                    option = QStyleOptionComboBox()
                    box.initStyleOption(option)
                    field = box.style().subControlRect(
                        QStyle.CC_ComboBox, option, QStyle.SC_ComboBoxEditField, box
                    )
                    texts = [box.itemText(i) for i in range(box.count())]
                    need = max(map(box.fontMetrics().horizontalAdvance, texts), default=0)
                    if box.isVisible() and need > field.width():
                        cut.append((page, name, texts[-1]))
                for box in panel.findChildren(QSpinBox):
                    inner = box.findChild(QLineEdit)  # what draws its text, with room of its own round it
                    option = QStyleOptionFrame()
                    inner.initStyleOption(option)
                    field = inner.style().subElementRect(QStyle.SE_LineEditContents, option, inner)
                    texts = [f'{box.prefix()}{n}{box.suffix()}' for n in (box.minimum(), box.maximum())]
                    texts.append(box.specialValueText())  # 'global'
                    if (
                        box.isVisible()
                        and max(map(box.fontMetrics().horizontalAdvance, texts)) + 5 > field.width()
                    ):  # 5: the 2 Qt keeps free at each side, and its cursor
                        cut.append((page, name, texts))
                for button in panel.findChildren(QAbstractButton):
                    if button.isVisible() and button.text() and button.width() < button.sizeHint().width():
                        cut.append((page, name, button.text()))
        self.assertEqual(cut, [])
        self.assertEqual(len({box.width() for box in panel.places['laptimes'].values()}), 1)  # all as wide

    def test_a_long_preset_name_goes_on_in_a_second_line(self):
        panel = self.panel()
        panel.set_current_preset('Layout: Endurance Qualifying 24h (changed)')
        self.assertEqual(panel.current_preset.text().replace('\n', ' '), panel.layouts.current.text())
        self.assertIn('\n', panel.current_preset.text())
        self.assertFalse(panel.current_preset.wordWrap())

    def test_the_lines_box_shows_its_numbers_whole(self):
        # Reported by the user on 2026-12-10: 225 was cut off in the Lines % box.
        from PySide6.QtWidgets import QStyle, QStyleOptionSpinBox

        panel = self.panel()
        panel.show()
        box = panel.spacings['laptimes']
        for value in (225, 300, 100):
            box.setValue(value)
            box.resize(box.sizeHint())
            option = QStyleOptionSpinBox()
            box.initStyleOption(option)
            field = box.style().subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxEditField, box)
            metrics = box.fontMetrics()
            # Room past the text for the panel's style sheet padding, which the style's field does not count: a
            # box of the text's width plus 4 drew "22" and half a "5".
            room = metrics.horizontalAdvance(str(value)) + max(6, metrics.averageCharWidth())
            self.assertGreaterEqual(field.width(), room, value)

    def test_the_style_colours_on_the_colours_page(self):
        # Asked for by the user on 2026-12-10: a palette or swatches for each HUD style's colours.
        panel = self.panel()
        asked = []
        panel.style_colour_changed.connect(lambda *args: asked.append(args))
        panel.set_global_style('broadcast2')
        self.assertTrue(panel.pages['colours'].isAncestorOf(panel.colours_of))
        self.assertEqual(panel.colours_of.currentData(), 'broadcast2')  # the global style's colours at first
        self.assertEqual(panel.palette_choice.currentData(), 'as_made')
        self.assertFalse(panel.reset_style_colours.isEnabled())
        panel.palette_choice.setCurrentIndex(panel.palette_choice.findData('ice'))
        self.assertEqual(asked[-1], ('broadcast2', '#00d8ff', '#05121a'))
        self.assertTrue(panel.reset_style_colours.isEnabled())
        _label, panels = panel.colour_swatches['panel']
        panels[-1].click()  # black: one's own mix
        self.assertEqual(asked[-1], ('broadcast2', '#00d8ff', '#000000'))
        self.assertEqual(panel.palette_choice.currentData(), '')  # "Your own mix"
        panel.reset_style_colours.click()
        self.assertEqual(asked[-1], ('broadcast2', '', ''))
        panel.colours_of.setCurrentIndex(panel.colours_of.findData('minimal'))
        label, panels = panel.colour_swatches['panel']
        self.assertFalse(label.isEnabled())  # Minimal has no panel
        panel.set_style_colours({'minimal': ('#39ff6a', '')})
        self.assertEqual(panel.palette_choice.currentData(), 'toxic')
        self.assertEqual(len(asked), 3)  # shown, not said back

    def test_ungroup_all_only_with_a_group_and_it_asks_for_it(self):
        # Asked for by the user on 2026-11-20.
        panel = self.panel()
        asked = []
        panel.ungroup_all_requested.connect(lambda: asked.append(True))
        self.assertFalse(panel.ungroup_all.isEnabled())  # no group yet
        panel.groups['fuel'].setCurrentText('A')
        self.assertTrue(panel.ungroup_all.isEnabled())
        panel.ungroup_all.click()
        self.assertEqual(asked, [True])
        panel.set_group('fuel', '')  # as the app does for each section
        self.assertFalse(panel.ungroup_all.isEnabled())

    def test_group_and_ungroup_selected_only_when_they_change_something(self):
        # Asked for by the user on 2026-12-11: sections selected with Ctrl+click grouped or ungrouped at once.
        from turbohud.overlay.window import GROUP_SELECTED, SELECTED_TIP, UNGROUP_SELECTED

        panel = self.panel()
        asked = []
        panel.group_selected_requested.connect(lambda: asked.append('group'))
        panel.ungroup_selected_requested.connect(lambda: asked.append('ungroup'))
        self.assertEqual(
            (panel.group_selected.text(), panel.ungroup_selected.text()), (GROUP_SELECTED, UNGROUP_SELECTED)
        )
        self.assertIn('Ctrl+click', SELECTED_TIP)
        self.assertFalse(panel.group_selected.isEnabled())  # none selected
        panel.set_selected(['fuel'])
        self.assertEqual(panel.selected_count.text(), 'Selected: 1')
        self.assertFalse(panel.group_selected.isEnabled())  # one alone is no group
        self.assertFalse(panel.ungroup_selected.isEnabled())  # in none
        panel.set_selected(['fuel', 'lap'])
        self.assertTrue(panel.group_selected.isEnabled())
        panel.group_selected.click()
        for name in ('fuel', 'lap'):
            panel.set_group(name, 'A')  # as the app does
        self.assertFalse(panel.group_selected.isEnabled())  # in it already
        self.assertTrue(panel.ungroup_selected.isEnabled())
        panel.ungroup_selected.click()
        self.assertEqual(asked, ['group', 'ungroup'])

    def test_grouping_selected_greyed_out_when_every_letter_is_taken(self):
        from turbohud.core.settings import GROUPS

        panel = self.panel()
        names = list(panel.groups)
        for name, letter in zip(names, GROUPS, strict=False):
            panel.set_group(name, letter)
        free = names[len(GROUPS) :]
        panel.set_selected(free[:2])
        self.assertFalse(panel.group_selected.isEnabled())
        panel.set_selected([names[0], free[0]])  # joins group A
        self.assertTrue(panel.group_selected.isEnabled())

    def test_it_shows_the_preset_in_use(self):
        panel = self.panel()
        self.assertEqual(panel.current_preset.text(), 'Layout: none')
        panel.set_current_preset('Layout: Race (changed)')
        self.assertEqual(panel.current_preset.text(), 'Layout: Race (changed)')

    def test_it_looks_like_the_mockup(self):
        # Reported by the user on 2026-12-09: the window was not like the mockup they chose (its title bar,
        # fonts, buttons and the rest).
        from PySide6.QtWidgets import QFrame, QLabel, QPushButton

        from turbohud.overlay.window import PANEL_FONT, PANEL_TITLE_FONT

        panel = self.panel()
        frames = {frame.objectName() for frame in panel.findChildren(QFrame)}
        self.assertLessEqual({'title_bar', 'nav', 'bottom_bar', 'section_list', 'section_card'}, frames)
        labels = {label.text(): label for label in panel.findChildren(QLabel)}
        self.assertEqual(labels['TURBOHUD'].property('menu_role'), 'brand')
        self.assertEqual(labels['MOVE MODE'].property('menu_role'), 'badge')
        self.assertEqual(labels['RACING'].property('menu_role'), 'page_title')  # each page under its name
        sheet = panel.styleSheet()
        self.assertIn(f'font-family: "{PANEL_FONT}"', sheet)
        self.assertIn(f'font-family: "{PANEL_TITLE_FONT}"', sheet)
        roles = {button.text(): button.property('menu_role') for button in panel.findChildren(QPushButton)}
        self.assertEqual(roles['Lock HUD'], 'primary')
        self.assertEqual(roles['Quit TurboHUD'], 'quit')
        self.assertEqual(roles['Undo'], 'ghost')
        self.assertEqual(panel.current_preset.parent().objectName(), 'nav')  # at the foot of the page list

    def test_show_is_a_switch_and_a_group_shows_its_letter(self):
        from PySide6.QtCore import Qt

        panel = self.panel()
        self.assertEqual(panel.boxes['fuel'].property('menu_role'), 'switch')
        self.assertTrue(panel.badges['fuel'].isHidden())
        panel.set_group('fuel', 'B')
        self.assertEqual(panel.badges['fuel'].text(), 'B')
        self.assertEqual(panel.badges['fuel'].alignment(), Qt.AlignCenter)  # in the middle of its box
        self.assertFalse(panel.badges['fuel'].isHidden())
        panel.groups['fuel'].setCurrentText('-')  # picked in its options
        self.assertTrue(panel.badges['fuel'].isHidden())

    def test_a_groups_letter_is_never_under_the_list_scroll_bar(self):
        # Reported by the user on 2026-12-09: on Windows, whose fonts are a little wider, the letter of a
        # section's group was cut off by the list's scroll bar. A longer name stands for the wider font.
        from PySide6.QtWidgets import QApplication

        from turbohud.overlay.window import PANEL_LIST_GAP, PANEL_LIST_WIDTH

        panel = self.panel()
        panel.names['shortcut'].setText('Penalties and jump starts')
        panel.fit_list()
        panel.show()
        panel.set_group('shortcut', 'G')
        for _ in range(3):
            QApplication.processEvents()
        badge, viewport = panel.badges['shortcut'], panel.rows_area.viewport()
        # All of it in sight, and clear of the scroll bar (reported again on 2026-12-09: flush with it).
        self.assertLessEqual(badge.geometry().right(), viewport.width() - 1 - PANEL_LIST_GAP)
        self.assertLessEqual(panel.rows.width(), viewport.width())
        self.assertGreaterEqual(panel.list_frame.width(), PANEL_LIST_WIDTH)

    def test_the_list_is_wide_enough_for_both_pages(self):
        # Found on 2026-12-24: fitted to Racing's names alone, so on Teams & Arena a lower section picked slid the
        # switches out of sight.
        from PySide6.QtWidgets import QApplication

        panel = self.panel()
        panel.names['pitchclose'].setText('Pitch close-up with a long name')
        panel.show_page('sections')
        panel.fit_list()
        panel.show()
        for _ in range(3):
            QApplication.processEvents()  # its own refit as it shows, still on Racing
        panel.show_page('arena')
        panel.show_section('pitchclose')
        for _ in range(3):
            QApplication.processEvents()
        self.assertLessEqual(panel.rows.width(), panel.rows_area.viewport().width())
        self.assertEqual(panel.rows_area.horizontalScrollBar().value(), 0)

    def test_car_status_has_a_tick_box_for_each_part_and_keeps_one(self):
        # Asked for by the user on 2026-12-09: what Vehicle status shows, among its options.
        panel = self.panel()
        got = []
        panel.status_parts_changed.connect(got.append)
        self.assertEqual(list(panel.status_parts), ['health', 'tires', 'fuel', 'fuelfinish'])
        panel.set_status_parts(('health', 'fuel'))
        self.assertEqual([box.isChecked() for box in panel.status_parts.values()], [True, False, True, False])
        self.assertEqual(got, [])  # set by the app: nothing said back
        panel.status_parts['health'].setChecked(False)
        self.assertEqual(got, [('fuel',)])
        panel.status_parts['fuel'].setChecked(False)  # the last one
        self.assertTrue(panel.status_parts['fuel'].isChecked())
        self.assertEqual(got, [('fuel',)])  # nothing asked

    def test_the_clock_has_an_analogue_tick_box(self):
        # Asked for by the user on 2026-12-09: the Clock as a round face, among its options.
        panel = self.panel()
        got = []
        panel.analogue_clock_changed.connect(got.append)
        panel.set_analogue_clock(True)
        self.assertTrue(panel.analogue_clock.isChecked())
        self.assertEqual(got, [])  # set by the app: nothing said back
        panel.analogue_clock.setChecked(False)
        self.assertEqual(got, [False])

    def test_the_pit_stop_has_its_turbo_layouts(self):
        panel = self.panel()
        said = []
        panel.pit_layout_changed.connect(said.append)
        panel.set_pit_layout('strip')
        self.assertEqual(
            (panel.pit_layout.currentText(), said), ('Strip', [])
        )  # set by the app: not said back
        panel.pit_layout.setCurrentIndex(panel.pit_layout.findData('large'))
        self.assertEqual(said, ['large'])

    def test_the_speed_section_has_its_turbo_speedometers(self):
        panel = self.panel()
        said = []
        panel.speedometer_changed.connect(said.append)
        panel.set_speedometer('hypercar')
        self.assertEqual(
            (panel.speedometer.currentText(), said), ('Hypercar', [])
        )  # set by the app: not said back
        panel.speedometer.setCurrentIndex(panel.speedometer.findData('virtual'))
        self.assertEqual(said, ['virtual'])

    def test_both_deltas_have_the_lap_they_compare_with(self):
        panel = self.panel()
        said, forgotten = [], []
        panel.delta_against_changed.connect(said.append)
        panel.lap_forgotten.connect(lambda: forgotten.append(True))
        panel.set_delta_against('saved')
        self.assertEqual({box.currentData() for box in panel.delta_against.values()}, {'saved'})
        self.assertEqual((set(panel.delta_against), said), ({'delta', 'deltabar'}, []))
        panel.delta_against['deltabar'].setCurrentIndex(panel.delta_against['deltabar'].findData('record'))
        self.assertEqual(said, ['record'])
        button = panel.forget_lap['delta']
        self.assertFalse(button.isEnabled())
        panel.set_delta_lap('1:21.058')
        self.assertEqual((button.text(), button.isEnabled()), ('Forget 1:21.058', True))
        button.click()
        self.assertEqual(forgotten, [True])

    def test_the_pitch_map_has_its_looks(self):
        panel = self.panel()
        said = []
        panel.pitch_look_changed.connect(said.append)
        panel.set_pitch_look('lines')
        self.assertEqual(
            (panel.pitch_look.currentText(), said), ('Lines only', [])
        )  # set by the app: not said back
        panel.pitch_look.setCurrentIndex(panel.pitch_look.findData('dark'))
        self.assertEqual(said, ['dark'])

    def test_the_rockets_panel_has_its_looks(self):
        panel = self.panel()
        said = []
        panel.rockets_look_changed.connect(said.append)
        panel.set_rockets_look('tiles')
        self.assertEqual(
            (panel.rockets_look.currentText(), said), ('Tiles', [])
        )  # set by the app: not said back
        panel.rockets_look.setCurrentIndex(panel.rockets_look.findData('compact'))
        self.assertEqual(said, ['compact'])

    def test_any_section_turns_see_through_whole(self):
        """The user, 2026-12-24: with TSU's Soccer camera the score and the others hid the cars at the far side line."""
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.hud import EVERY_RACE_SECTION, Row
        from turbohud.core.pitch import LOOKS, PITCH_SAMPLE
        from turbohud.core.settings import Theme
        from turbohud.core.soccer import SOCCER_SAMPLE
        from turbohud.overlay.window import SectionWindow

        class Native:
            pass

        def drawn(window):
            image = QImage(200, 300, QImage.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            window.draw(painter)
            painter.end()
            return bytes(image.constBits())[3::4]  # how solid each pixel is

        def window_of(name, content, look='grass'):
            window = SectionWindow(Native(), Theme(), next(s for s in EVERY_RACE_SECTION if s.name == name))
            self.addCleanup(window.deleteLater)
            window.pitch_look = look
            window.resize(200, 300)
            window.show_content(content)
            return window

        rows = (Row('LAP 3/10', 'medium'),)
        cases = [('pitchmap', PITCH_SAMPLE, look) for look in LOOKS]
        cases += [
            ('pitchclose', PITCH_SAMPLE, 'grass'),
            ('lap', rows, 'grass'),
            ('soccer', SOCCER_SAMPLE, 'grass'),
        ]
        for name, content, look in cases:
            with self.subTest(name=name, look=look):
                window = window_of(name, content, look)
                whole = drawn(window)
                self.assertGreater(max(whole), 0)
                window.see_through(0.3)
                faint = drawn(window)
                # Every pixel as much fainter, its box and its letters alike.
                self.assertTrue(
                    all(abs(now - before * 0.3) <= 2 for before, now in zip(whole, faint, strict=True))
                )
                self.assertEqual(window.seen_level, 0.3)
                window.see_through(1.0)
                self.assertEqual(drawn(window), whole)

    def test_a_groups_tint_is_as_faint_as_its_faintest_section(self):
        from types import SimpleNamespace

        from turbohud.overlay.window import tint_levels

        def section(group, level, tinted=True):
            return SimpleNamespace(group=group, seen_level=level, tints_itself=lambda: tinted)

        windows = [section(1, 1.0), section(1, 0.3), section(2, 1.0), section(2, 0.3, tinted=False)]
        self.assertEqual(tint_levels(windows), {1: 0.3, 2: 1.0})

    def test_the_arrow_keys_move_the_page_lists_mark_alone(self):
        """Reported by the user on 2026-12-24: a white frame inside the page picked with the arrow keys."""
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        panel = self.panel()
        panel.show()
        panel.activateWindow()
        self.app.processEvents()
        first, second = list(panel.nav.values())[:2]
        first.setFocus(Qt.TabFocusReason)
        self.app.processEvents()
        QTest.keyClick(first, Qt.Key_Down)
        self.app.processEvents()
        self.assertEqual((panel.current_page(), second.isChecked()), (list(panel.nav)[1], True))
        self.assertTrue(second.hasFocus())
        focused = second.grab().toImage()
        second.clearFocus()
        self.app.processEvents()
        self.assertEqual(second.grab().toImage(), focused)

    def test_the_pitch_maps_direction_follows_its_box(self):
        panel = self.panel()
        said = []
        panel.pitch_turned.connect(said.append)
        panel.show_places({'pitchmap': (0, 0, 300, 180)})
        self.assertEqual((panel.pitch_direction.currentText(), said), ('Lying', []))
        panel.pitch_direction.setCurrentIndex(0)
        self.assertEqual(said, [False])

    def test_the_teams_layout_follows_its_box(self):
        panel = self.panel()
        said = []
        panel.teams_laid.connect(said.append)
        panel.show_places({'teams': (0, 0, 200, 248)})
        self.assertEqual((panel.teams_layout.currentText(), said), ('One under another', []))
        panel.teams_layout.setCurrentIndex(0)
        self.assertEqual(said, [False])

    def test_every_other_section_has_its_turbo_colours(self):
        # Asked for by the user on 2026-12-19; Speed and pedals has Dial colours.
        panel = self.panel()
        from turbohud.core.hud import RACE_SECTIONS, has_border, has_turbo_colours

        having = {section.name for section in RACE_SECTIONS if has_turbo_colours(section)}
        self.assertEqual(set(panel.section_colours), having - {'speed'})
        self.assertEqual(
            set(panel.borders), {section.name for section in RACE_SECTIONS if has_border(section)}
        )
        for name in (
            'soccer',
            'teamscore',
            'pitchmap',
            'rocketpanel',
        ):  # no option without effect (2026-12-24)
            self.assertNotIn(name, panel.section_colours)
        self.assertNotIn('pitchmap', panel.borders)
        said = []
        panel.section_colours_changed.connect(lambda name, colours: said.append((name, colours)))
        picker = panel.section_colours['fuel']
        panel.set_section_colours('fuel', 'neon')
        self.assertEqual((picker.box.currentText(), said), ('Neon', []))  # set by the app: not said back
        self.assertIsNone(picker.rows)
        picker.box.setCurrentIndex(picker.box.findData('own'))
        self.assertFalse(picker.rows.isHidden())
        next(button for button in picker.swatches[1] if button.color == '#2f5bff').click()
        picker.box.setCurrentIndex(0)
        self.assertTrue(picker.rows.isHidden())
        first = '#ffd000'
        self.assertEqual(said, [('fuel', (first, '#ff1f2d')), ('fuel', (first, '#2f5bff')), ('fuel', None)])
        panel.set_section_colours('fuel', ('#ffffff', '#a06bff'))
        self.assertEqual(
            [b.color for row in picker.swatches for b in row if b.chosen], ['#ffffff', '#a06bff']
        )

    def test_the_speed_section_has_the_turbo_dashs_colours(self):
        # Asked for by the user on 2026-12-17, the player's to choose; since 2026-12-19 the dash alone, no other dials.
        panel = self.panel()
        colours = []
        panel.rev_colours_changed.connect(lambda palette, own: colours.append((palette, own)))
        own = ('#ffffff', '#ff7a00', '#ff1f2d')
        panel.set_rev_colours('ice', own)
        self.assertEqual(panel.rev_palette.currentText(), 'Ice')
        self.assertTrue(panel.rev_own_rows.isHidden())
        self.assertEqual(colours, [])  # set by the app: nothing said back
        panel.rev_palette.setCurrentIndex(panel.rev_palette.findData('own'))
        self.assertFalse(panel.rev_own_rows.isHidden())
        blue = next(button for button in panel.rev_swatches[2] if button.color == '#2f5bff')
        blue.click()
        self.assertEqual(colours, [('own', own), ('own', ('#ffffff', '#ff7a00', '#2f5bff'))])
        self.assertEqual([b.color for b in panel.rev_swatches[2] if b.chosen], ['#2f5bff'])

    def test_no_window_shadow_on_the_mac(self):
        # Reported by the user on 2026-12-12: macOS's shadow round each see-through window looked like a border.
        from PySide6.QtCore import Qt

        from turbohud.overlay.window import window_flags

        self.assertTrue(window_flags('darwin') & Qt.NoDropShadowWindowHint)
        self.assertFalse(window_flags('darwin') & Qt.Tool)  # a tool window hides there when inactive
        self.assertFalse(window_flags('win32') & Qt.NoDropShadowWindowHint)  # elsewhere as before
        self.assertTrue(window_flags('linux') & Qt.Tool)

    def test_each_section_has_a_border_choice_global_at_first(self):
        # Asked for by the user on 2026-12-12: the border round each section optional, on its card too.
        panel = self.panel()
        got = []
        panel.border_changed.connect(lambda name, value: got.append((name, value)))
        border = panel.borders['players']
        self.assertEqual(border.currentText(), 'Global')
        panel.set_border('players', False)
        self.assertEqual(border.currentText(), 'Off')
        self.assertEqual(got, [])  # set by the app: nothing said back
        border.setCurrentIndex(1)
        panel.set_border('players', None)
        self.assertEqual(got, [('players', True)])
        self.assertEqual(border.currentText(), 'Global')

    def test_the_border_box_shows_its_words_whole(self):
        # Reported by the user on 2026-12-12: Global cut to "Glo" in a box as narrow as the Group box.
        panel = self.panel()
        border = panel.borders['players']
        border.ensurePolished()
        words = max(border.fontMetrics().horizontalAdvance(border.itemText(i)) for i in range(border.count()))
        self.assertGreater(border.sizeHint().width(), words + 20)  # the words and the arrow
        self.assertLessEqual(border.minimumWidth(), border.sizeHint().width())
        self.assertGreaterEqual(border.maximumWidth(), border.sizeHint().width())

    def test_a_section_without_its_border(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'fuel'))
        self.addCleanup(window.close)
        window.hud_style = 'cockpit'
        self.assertEqual(window.style.edge, ())  # off at first (2026-12-12)
        window.borders = True
        self.assertTrue(window.style.edge)  # Cockpit draws one
        window.borders = False
        self.assertEqual(window.style.edge, ())
        window.own_border = True  # its own beats the global one
        self.assertTrue(window.style.edge)
        window.borders, window.own_border = True, False
        self.assertEqual(window.style.edge, ())
        self.assertFalse(window.style.framed)  # the Penalty box's outline goes with it
        window.hud_style = 'classic'  # a style with no border keeps its Penalty outline
        self.assertTrue(window.style.framed)

    def test_each_section_has_a_tint_strength_global_at_first(self):
        # Asked for by the user on 2026-12-09: the tint's strength for each section, on a slider or typed in a
        # box beside it; Global (the Look page's) at first.
        panel = self.panel()
        got = []
        panel.tint_strength_changed.connect(lambda name, value: got.append((name, value)))
        strength = panel.tint_strengths['players']
        self.assertTrue(strength.follows.isChecked())
        self.assertFalse(strength.slider.isEnabled() or strength.box.isEnabled())
        self.assertEqual(strength.value(), -1)
        panel.set_tint_strength('players', 80)
        self.assertEqual((strength.slider.value(), strength.box.value(), strength.value()), (80, 80, 80))
        self.assertTrue(strength.slider.isEnabled())
        self.assertEqual(got, [])  # set by the app: nothing said back
        strength.box.setValue(30)  # typed: the slider follows
        self.assertEqual(strength.slider.value(), 30)
        strength.slider.setValue(65)  # the slider let go: the box follows
        self.assertEqual(strength.box.value(), 65)
        strength.follows.setChecked(True)
        self.assertEqual(got, [('players', 30), ('players', 65), ('players', -1)])
        strength.follows.setChecked(False)  # its own again, where it was
        self.assertEqual(got[-1], ('players', 65))
        panel.set_tint_strength('players', None)
        self.assertTrue(strength.follows.isChecked())

    def test_a_show_switch_clicked_picks_its_section(self):
        # Asked for by the user on 2026-12-11: as its name does; All and None leave the section picked as it was.
        panel = self.panel()
        panel.show_section('players')
        got = []
        panel.wanted_changed.connect(lambda name, shown: got.append((name, shown)))
        switch = panel.boxes['radar']
        switch.click()
        self.assertEqual(panel.picked_section(), 'radar')
        self.assertTrue(panel.names['radar'].isChecked())
        self.assertEqual(got, [('radar', switch.isChecked())])  # shown or hidden as before
        panel.show_section('players')
        panel._set_all(False)
        panel.boxes['fuel'].setChecked(True)  # set by the app, not clicked
        self.assertEqual(panel.picked_section(), 'players')

    def test_a_tick_box_s_word_never_under_what_comes_next(self):
        # Reported by the user on 2026-12-11 (the Mac): the Tint % slider over Global's last letter, and Vehicle
        # status's Health, Tires and Fuel touching the next tick box; the Mac's style laid them out by a smaller
        # rectangle than their own.
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication

        panel = self.panel()
        panel.show_page('sections')
        panel.show_section('carstatus')
        panel.show()
        QApplication.processEvents()
        strength = panel.tint_strengths['carstatus']
        rows = [
            [strength.follows, strength.slider, strength.box],
            [panel.status_parts[part] for part in ('health', 'tires', 'fuel', 'fuelfinish')],
        ]
        for row in rows:
            for (
                widget
            ) in row:  # the fix: the tests' style (offscreen) has no such rectangle to show the overlap
                self.assertTrue(widget.testAttribute(Qt.WA_LayoutUsesWidgetRect), widget)
            for left, right in itertools.pairwise(row):
                with self.subTest(left=left.text() if hasattr(left, 'text') else left):
                    self.assertGreaterEqual(right.geometry().left(), left.geometry().right() + 4)

    def test_the_tint_and_size_boxes_are_as_wide_as_their_widest_text_needs(self):
        # Asked for by the user on 2026-12-09: narrower, but "100 %" (Size px: "global") whole, not under the arrows.
        from PySide6.QtWidgets import QApplication, QSpinBox, QStyle, QStyleOptionSpinBox

        panel = self.panel()
        panel.show_page('sections')
        panel.show_section('players')
        panel.show()
        QApplication.processEvents()
        tint, size = panel.tint_strengths['players'].box, panel.font_sizes['players']  # and Size px
        lines = panel.spacings['players']  # and Lines %
        cases = ((tint, 100), (size, size.minimum()), (size, size.maximum()), (lines, lines.maximum()))
        for box, widest in cases:
            with self.subTest(text=widest):
                box.setValue(widest)
                QApplication.processEvents()
                self.assertLess(box.width(), QSpinBox.sizeHint(box).width())  # narrower than Qt makes it
                option = QStyleOptionSpinBox()
                box.initStyleOption(option)
                arrows = box.style().subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxUp, box)
                field = box.lineEdit().geometry()
                self.assertLess(
                    field.right(), arrows.left()
                )  # "100 %", "global" or "120" not under the arrows
                self.assertGreaterEqual(
                    field.width(), box.lineEdit().fontMetrics().horizontalAdvance(box.text())
                )
        panel.hide()

    def test_switches_are_drawn_in_the_themes_colour(self):
        from PySide6.QtGui import QImage

        from turbohud.core.menu_themes import menu_palette
        from turbohud.overlay.window import switch_image

        theme = menu_palette('redline')
        on = QImage(switch_image(True, theme))
        self.assertEqual((on.width(), on.height()), (34, 18))
        knob = on.pixelColor(25, 9)
        self.assertEqual((knob.red(), knob.green(), knob.blue()), theme.main)
        self.assertNotEqual(switch_image(True, theme), switch_image(False, theme))

    def test_the_preset_in_use_is_bold_in_the_themes_accent(self):
        # In the presets' electric blue until 2026-12-08; since then in the window theme's accent.
        panel = self.panel()
        self.assertEqual(panel.current_preset.property('menu_role'), 'status')
        accent = 'rgb' + str(panel.theme.accent)
        self.assertIn(
            f'QLabel[menu_role="status"] {{ color: {accent}; font-weight: bold; }}', panel.styleSheet()
        )

    def button(self, panel, number, text):
        from PySide6.QtWidgets import QPushButton

        # Since 2026-11-15 in the layouts window the panel opens (panel.layouts).
        found = [
            b
            for b in panel.layouts.findChildren(QPushButton)
            if b.text() == text and re.search(rf'Layout {number}\b', b.toolTip())  # not layout 10's for 1
        ]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_design_for_starts_on_this_screens_size(self):
        """Asked for by the user on 2026-11-15: one's own size chosen, marked, any size added."""
        from turbohud.core.presets import SCREENS

        panel = self.panel()
        sizes = panel.layouts.design_size
        panel.set_own_screen((2560, 1440))
        self.assertEqual(sizes.currentData(), (2560, 1440))
        self.assertEqual(sizes.currentText(), '2560x1440 (this screen)')
        self.assertEqual(sizes.count(), len(SCREENS))
        panel.set_own_screen((1707, 960))  # a scaled screen the list lacks: put in, in order
        self.assertEqual(sizes.currentData(), (1707, 960))
        self.assertEqual([sizes.itemData(i) for i in range(sizes.count())], sorted({*SCREENS, (1707, 960)}))
        self.assertEqual(sum('(this screen)' in sizes.itemText(i) for i in range(sizes.count())), 1)
        panel.set_own_screen((1920, 1080))  # another screen: the added size goes again
        self.assertEqual(sizes.count(), len(SCREENS))
        self.assertEqual(sizes.currentData(), (1920, 1080))

    def test_only_a_saved_preset_can_be_loaded(self):
        panel = self.panel(saved_presets=(2,))
        self.assertEqual(
            list(panel.layouts.preset_loads), [2]
        )  # a line only for those there are (2026-12-23)
        self.assertTrue(self.button(panel, 2, 'Load').isEnabled())
        panel.set_presets_saved((1, 2))
        self.assertTrue(self.button(panel, 1, 'Load').isEnabled())

    def test_the_buttons_say_which_preset(self):
        panel = self.panel(saved_presets=(1, 2, 3))
        saved, loaded = [], []
        panel.preset_save_requested.connect(saved.append)
        panel.preset_load_requested.connect(loaded.append)
        self.button(panel, 2, 'Save').click()
        self.button(panel, 3, 'Load').click()
        self.assertEqual((saved, loaded), ([2], [3]))

    def test_a_text_section_draws_at_its_text_size_whatever_its_box(self):
        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        def inked(font, size):
            window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'localtime'))
            self.addCleanup(window.close)
            window.font = font
            window.resize(*size)
            window.show_content([Row('12:34', 'medium')])
            image = window.grab().toImage()
            return sum(
                image.pixelColor(x, y).alpha() > 0
                for x in range(image.width())
                for y in range(image.height())
            )

        self.assertEqual(inked(20, (200, 80)), inked(20, (400, 300)))  # a bigger box: no bigger text
        self.assertGreater(inked(30, (400, 300)), inked(20, (400, 300)) * 1.5)
        drawn = {
            'deltabar',
            'trackmap',
            'radar',
            'blueflag',
            'pedalgraph',
            'lapline',
            'compass',
            'teamscore',
            'hill',
            'sumo',
            'deathmatch',
            'tagevent',
            'soccer',
            'teams',
            'rocketpanel',
            'rocketdial',
            'rocketrack',
            'rocketbar',
            'crosshair',
            'pitchmap',
            'pitchclose',
            'arenamap',
        }
        by_text = {s.name for s in RACE_SECTIONS if SectionWindow(Native(), Theme(), s).text}
        self.assertEqual(by_text, {s.name for s in RACE_SECTIONS} - drawn)

    def test_text_sizes_per_section_and_global(self):
        # Asked for by the user on 2026-11-13: a text size per section, or the global one.
        from turbohud.core.hud import FONT_SIZES, RACE_SECTIONS, is_text_section

        panel = self.panel()
        self.assertEqual(set(panel.font_sizes), {s.name for s in RACE_SECTIONS if is_text_section(s)})
        own, every, back = [], [], []
        panel.font_size_changed.connect(lambda name, px: own.append((name, px)))
        panel.global_font_changed.connect(every.append)
        panel.all_global_requested.connect(lambda: back.append(True))
        box = panel.font_sizes['laptimes']
        panel.set_font_size('laptimes', None)  # shown: no request back
        self.assertEqual((box.text(), own), ('global', []))
        box.setValue(17)
        box.setValue(FONT_SIZES[0] - 1)  # down to global again
        self.assertEqual(own, [('laptimes', 17), ('laptimes', 0)])
        panel.set_global_font(15)
        self.assertEqual(every, [])
        panel.global_size.setValue(18)
        panel.all_global_size.click()
        self.assertEqual((every, back), ([18], [True]))

    def test_the_design_frame_is_never_on_the_canvas(self):
        # Reported by the user on 2026-11-13: Design did nothing, as placing the frame asked it
        # whether the HUD canvas draws it, which only a section's window could answer.
        from turbohud.overlay.window import DesignFrame

        class Native:
            def raise_window(self, window):
                return 'test'

        frame = DesignFrame(Native())
        self.addCleanup(frame.close)
        self.assertFalse(frame.on_canvas)

    def test_the_design_label_outside_the_frame_or_inside_for_a_while(self):
        # Reported by the user on 2026-12-11: over the sections in the frame it was in the way.
        from turbohud.overlay.window import DESIGN_LABEL_ROOM, DesignFrame

        class Native:
            def raise_window(self, window):
                return 'test'

        frame = DesignFrame(Native())
        self.addCleanup(frame.close)
        frame.resize(600, 300 + DESIGN_LABEL_ROOM)
        frame.set_label('Design mode: 1920 x 1080, shown at 75%', 'above')
        self.assertEqual(frame.frame_rect().top(), DESIGN_LABEL_ROOM)
        self.assertFalse(frame._label_timer.isActive())  # outside: it stays
        image = frame.grab().toImage()
        text = [image.pixelColor(x, y).alpha() for x in range(300, 590) for y in range(DESIGN_LABEL_ROOM - 2)]
        self.assertGreater(max(text), 150)  # the label in the strip above the dashed line
        inside = [
            image.pixelColor(x, y).alpha() for x in range(300, 590) for y in range(DESIGN_LABEL_ROOM + 4, 80)
        ]
        self.assertLess(max(inside), 60)  # only the frame's faint fill under it
        frame.resize(600, 300)
        frame.set_label('Design mode: 2560 x 1440, shown at 100%', 'inside')
        self.assertTrue(frame._label_timer.isActive())  # no room outside: over the sections for a while only
        frame._label_gone()
        self.assertFalse(frame.label_shown)

    def test_the_layout_rows_redo_and_the_design_screen(self):
        # Asked for by the user on 2026-11-13: shipped layouts, files, Redo and a design screen.
        panel = self.panel()
        got = []
        for name in (
            'redo',
            'screen_default',
            'export',
            'import',
            'design_save',
            'design_load',
            'design_cancel',
        ):
            getattr(panel, f'{name}_requested').connect(lambda *_a, n=name: got.append(n))
        panel.design_requested.connect(lambda w, h: got.append((w, h)))
        self.assertFalse(panel.redo.isEnabled())
        panel.set_redo_available(True)
        panel.redo.click()
        layouts = panel.layouts  # since 2026-11-15 in a window of their own
        for text in ('Load screen default', 'Export…', 'Import…'):
            layouts.layout_buttons[text].click()
        self.assertFalse(layouts.design_save.isEnabled())  # only while designing
        self.assertFalse(layouts.design_load.isEnabled())
        layouts.design_size.setCurrentText('3840x2160')
        layouts.design.click()
        panel.set_designing(True, (3840, 2160), 0.5)
        # The title bar says so, and for which size (asked for by the user on 2026-12-11).
        self.assertEqual(panel.mode_badge.text(), 'DESIGN MODE · 3840x2160')
        self.assertIn('3840x2160', panel.mode_badge.toolTip())
        self.assertIn('50%', panel.mode_badge.toolTip())
        self.assertIn('yellow frame', panel.mode_hint[0].text())
        panel.set_designing(True, (1920, 1080), 1.0, 'Recording')  # started from the preset in use
        self.assertIn('started from Recording', panel.mode_badge.toolTip())
        # Loading a full-size layout would cover the design: off while designing; Export saves it.
        self.assertFalse(layouts.layout_buttons['Load screen default'].isEnabled())
        self.assertFalse(layouts.layout_buttons['Import…'].isEnabled())
        self.assertTrue(layouts.layout_buttons['Export…'].isEnabled())
        # A design saved before, into the frame: its own button, Import keeps one meaning (2026-12-11).
        self.assertTrue(layouts.design_load.isEnabled())
        layouts.design_load.click()
        layouts.design_save.click()
        layouts.design_cancel.click()
        panel.set_designing(False)
        self.assertTrue(layouts.layout_buttons['Import…'].isEnabled())
        self.assertEqual((panel.mode_badge.text(), panel.mode_badge.toolTip()), ('MOVE MODE', ''))
        self.assertEqual(panel.mode_hint[0].text(), panel.mode_hint[1])
        self.assertEqual(
            got,
            [
                'redo',
                'screen_default',
                'export',
                'import',
                (3840, 2160),
                'design_load',
                'design_save',
                'design_cancel',
            ],
        )
        panel.fit_height(800)  # as the app does for the screen it opens on
        panel.show()
        self.assertLessEqual(panel.height(), 800)  # still within a small screen

    def test_seven_groups_to_choose_and_ungroup(self):
        # A to G since 2026-11-15 (asked for by players; A to D before).
        panel = self.panel()
        letters = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
        combo = panel.groups['lap']
        self.assertEqual([combo.itemText(i) for i in range(combo.count())], ['-', *letters])
        self.assertEqual(list(panel.ungroups), letters)
        panel.set_group('lap', 'G')
        self.assertTrue(panel.ungroups['G'].isEnabled())

    def test_a_groups_letter_below_the_list_ungroups_it(self):
        # Asked for by the user on 2026-12-09: A ungroups group A (it made the group's text one size before).
        panel = self.panel()
        got = []
        panel.ungroup_requested.connect(got.append)
        self.assertFalse(panel.ungroups['A'].isEnabled())  # nothing in it
        panel.set_group('radar', 'A')  # a drawing too
        self.assertTrue(panel.ungroups['A'].isEnabled())
        panel.groups['delta'].setCurrentText('A')  # changed by the player
        self.assertFalse(panel.ungroups['B'].isEnabled())
        panel.ungroups['A'].click()
        self.assertEqual(got, ['A'])
        for name in ('radar', 'delta'):  # as the app does for each section
            panel.set_group(name, '')
        self.assertFalse(panel.ungroups['A'].isEnabled())

    def test_a_matched_group_is_drawn_at_one_font_size(self):
        from turbohud.core import hud
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width

        by_name = {section.name: section for section in hud.RACE_SECTIONS}
        groups = (
            ('localtime', 'delta', 'fuel', 'speed'),
            ('lap', 'current', 'times', 'tires', 'draft'),
            ('localtime', 'players', 'laptimes'),
        )
        theme = Theme()
        for names in groups:
            places = {}
            for name in names:
                section = by_name[name]
                width = hud.base_size(section, theme.scale, text_width)[0]
                places[section] = (0, 0, width, hud.tight_height(section, theme.scale, text_ink))
            matched = hud.match_sizes(places, theme.scale, text_width, text_ink)
            fonts = set()
            for name, box in matched.items():
                section = by_name[name]
                base = hud.tight_height(section, theme.scale, text_ink)
                # As paintEvent works it out.
                rows = list(section.samples[0])
                scale = hud.drawn_scale(section, box[2:], rows, base, theme.scale, text_ink, text_width)
                fonts.add(hud.hud_lines(list(section.samples[0]), scale)[0].size)
            with self.subTest(group=names):
                self.assertEqual(len(fonts), 1, matched)
                self.assertEqual(len({box[2] for box in matched.values()}), 1)

    def test_every_section_can_be_centred_both_ways(self):
        from PySide6.QtWidgets import QPushButton

        from turbohud.core.hud import RACE_SECTIONS

        panel = self.panel()
        got = []
        panel.align_requested.connect(lambda *request: got.append(request))
        for text in ('↔', '↕'):
            for button in panel.findChildren(QPushButton):
                if button.text() == text:
                    button.click()
        names = [section.name for section in RACE_SECTIONS]
        self.assertEqual(
            sorted(got),
            sorted([(name, True, False) for name in names] + [(name, False, True) for name in names]),
        )

    def test_the_option_shows_where_it_works_and_says_which_section(self):
        from turbohud.core.hud import RACE_SECTIONS, text_can_centre

        panel = self.panel()
        got = []
        panel.text_centred_changed.connect(lambda *change: got.append(change))
        self.assertEqual(
            set(panel.centres), {section.name for section in RACE_SECTIONS if text_can_centre(section)}
        )
        panel.centres['lap'].setChecked(True)
        self.assertEqual(got, [('lap', True)])
        panel.set_text_centred('lap', False)  # from a preset: no change to report
        self.assertEqual(got, [('lap', True)])
        self.assertFalse(panel.centres['lap'].isChecked())
        panel.set_text_centred('speed', True)  # not one of them: nothing happens

    def test_only_a_saved_preset_can_be_deleted(self):
        panel = self.panel(saved_presets=(2,))
        got = []
        panel.preset_delete_requested.connect(got.append)
        deletes = panel.layouts.preset_deletes
        self.assertEqual(list(deletes), [2])
        self.assertEqual(deletes[2].text(), 'Delete')  # a word, as Save and Load
        deletes[2].click()
        self.assertEqual(got, [2])
        panel.set_presets_saved(())
        self.assertEqual(deletes, {})

    def test_a_preset_can_go_back_to_empty(self):
        panel = self.panel(saved_presets=(1, 2))
        panel.set_presets_saved((2,))
        self.assertEqual(list(panel.layouts.preset_loads), [2])
        self.assertTrue(self.button(panel, 2, 'Load').isEnabled())

    def test_undo_starts_greyed_out_and_asks_when_clicked(self):
        panel = self.panel()
        got = []
        panel.undo_requested.connect(lambda: got.append(True))
        self.assertFalse(panel.undo.isEnabled())
        panel.set_undo_available(True)
        panel.undo.click()
        self.assertEqual(got, [True])

    def test_the_lap_times_keep_their_font_size_through_the_conversion(self):
        from dataclasses import replace

        from turbohud.core import hud
        from turbohud.hud.painter import text_ink

        section = next(s for s in hud.RACE_SECTIONS if s.name == 'laptimes')
        old = replace(section, samples=(section.samples[0][:17],))
        old_normal = hud.tight_height(old, 1.0, text_ink)
        for height in (old_normal, 357, 500, 200):
            with self.subTest(height=height):
                box = hud.more_lap_rows_place(section, (0, 0, 2000, height), 1.0, text_ink)
                before = hud.fitted_scale(old, height, height / old_normal, text_ink)
                now = hud.fitted_scale(
                    section, box[3], box[3] / hud.tight_height(section, 1.0, text_ink), text_ink
                )
                self.assertEqual(hud.Sizes.for_scale(before).small, hud.Sizes.for_scale(now).small)

    def test_a_card_scrolls_only_as_far_as_its_own_options(self):
        # Asked for by the user on 2026-12-12: a short card had a scroll bar (the cards' stack as tall as the tallest)
        # and every card scrolled on into empty room.
        from PySide6.QtWidgets import QApplication

        from turbohud.overlay.window import CARD_FOOT

        panel = self.panel()
        panel.show_page('sections')
        panel.resize(1000, 900)
        panel.show()
        area = panel.details_area
        area.setMinimumHeight(600)
        QApplication.processEvents()
        heights = {}
        for name in ('blueflag', 'laptimes', 'localtime'):
            panel.show_section(name)
            QApplication.processEvents()
            card = panel.details[name].heightForWidth(area.viewport().width())
            heights[name] = card
            bar = area.verticalScrollBar()
            if card + CARD_FOOT <= area.viewport().height():
                self.assertFalse(bar.isVisible(), name)
            else:
                self.assertEqual(bar.maximum(), card + CARD_FOOT - area.viewport().height(), name)
        self.assertLess(
            heights['blueflag'] + CARD_FOOT, area.viewport().height()
        )  # one card that fits, checked
        self.assertGreater(heights['laptimes'] + CARD_FOOT, area.viewport().height())  # and one that scrolls

    def test_text_sections_and_the_map_have_a_tint_tick_box_and_other_drawings_none(self):
        from turbohud.core.hud import RACE_SECTIONS

        panel = self.panel()
        got = []
        panel.tint_changed.connect(lambda *change: got.append(change))
        tinted = {
            s.name for s in RACE_SECTIONS if not s.drawing and not s.background
        }  # a background is its own
        offered = {s.name for s in RACE_SECTIONS}
        self.assertEqual(
            set(panel.tints), tinted | ({'trackmap', 'compass', 'radar', 'pedalgraph', 'lapline'} & offered)
        )  # the compass: its disc; the radar: its Cockpit face (2026-12-12)
        panel.tints['trackmap'].setChecked(True)
        self.assertEqual(got.pop(), ('trackmap', True))
        panel.tints['fuel'].setChecked(True)
        self.assertEqual(got, [('fuel', True)])
        panel.set_tint('fuel', False)  # from a preset or Undo: no change to report
        self.assertEqual(got, [('fuel', True)])
        self.assertFalse(panel.tints['fuel'].isChecked())
        panel.set_tint('radar', True)  # none: nothing happens

    def test_select_all_and_deselect_all_tick_every_box_in_one_request(self):
        from PySide6.QtWidgets import QPushButton

        panel = self.panel()
        one_by_one, at_once = [], []
        panel.wanted_changed.connect(lambda *change: one_by_one.append(change))
        panel.all_wanted.connect(at_once.append)
        buttons = {b.text(): b for b in panel.findChildren(QPushButton) if b.text() in ('All', 'None')}
        buttons['All'].click()
        self.assertTrue(all(box.isChecked() for box in panel.boxes.values()))
        buttons['None'].click()
        self.assertFalse(any(box.isChecked() for box in panel.boxes.values()))
        self.assertEqual(at_once, [True, False])  # one request each: one step for Undo
        self.assertEqual(one_by_one, [])

    def test_the_sections_are_listed_under_headings(self):
        from PySide6.QtWidgets import QLabel

        from turbohud.core.hud import RACE_SECTIONS

        panel = self.panel()
        texts = [label.text() for label in panel.findChildren(QLabel)]
        for heading in ('TIMING', 'CAR', 'RACE', 'OTHER'):
            self.assertTrue(any(heading in text for text in texts), heading)
        self.assertEqual(len(panel.boxes), len(RACE_SECTIONS))  # every section still there

    def test_every_word_button_is_wide_enough_for_its_word(self):
        # Reported by the user on 2026-11-11: with a fixed width macOS cut "None" and "Delete" short.
        from PySide6.QtWidgets import QPushButton

        panel = self.panel(saved_presets=(1,))
        panel.show()
        words = (
            'All',
            'None',
            'Undo',
            'Save',
            'Relearn map',
            'Lock HUD',
            'Quit TurboHUD',
        )
        buttons = [b for b in panel.findChildren(QPushButton) if b.text() in words]
        self.assertEqual({b.text() for b in buttons}, set(words))
        for button in buttons:
            self.assertGreaterEqual(button.width(), button.sizeHint().width(), button.text())

    def test_save_works_while_the_layout_in_use_is_changed(self):
        # Asked for by the user on 2026-12-24, between Redo and Relearn map.
        panel = self.panel()
        asked = []
        panel.save_requested.connect(lambda: asked.append(True))
        self.assertFalse(panel.save.isEnabled())  # no layout in use
        panel.set_current_preset('Layout: Race (changed)', 1, True)
        panel.save.click()
        self.assertEqual(asked, [True])
        panel.set_current_preset('Layout: Race', 1)
        self.assertFalse(panel.save.isEnabled())  # nothing to save
        row = panel.save.parentWidget().layout()
        places = [row.indexOf(button) for button in (panel.redo, panel.save, panel.relearn)]
        self.assertEqual(places, [places[0], places[0] + 1, places[0] + 2])

    def test_relearn_map_works_only_while_a_track_is_known(self):
        from shiboken6 import delete

        from turbohud.core.hud import CLOCK_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = self.panel()
        self.assertFalse(panel.relearn.isEnabled())
        asked = []
        panel.relearn_requested.connect(lambda: asked.append(True))
        panel.set_relearn_available(True)
        self.assertTrue(panel.relearn.isEnabled())
        panel.relearn.click()
        self.assertEqual(asked, [True])
        clock = MovePanel(
            type('Native', (), {'raise_window': lambda self, w: 'test'})(), CLOCK_SECTIONS, True
        )
        self.addCleanup(delete, clock)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(clock.close)
        self.assertIsNone(clock.relearn)  # no track map, no button
        clock.set_relearn_available(True)

    # One window (asked for by the user on 2026-12-08): pages in a list at the left; on Sections, the
    # picked section's options beside the list of sections.

    def test_the_standings_of_the_other_page_stand_aside_in_move_mode(self):
        """Both Standings may be at the same place: the one put aside draws nothing and takes no click."""
        from PySide6.QtCore import QPoint, Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        panel = self.panel()
        section = next(s for s in RACE_SECTIONS if s.name == 'arenatimes')
        window = SectionWindow(panel.native, Theme(), section)
        self.addCleanup(window.close)
        window.resize(300, 200)
        window.show()
        window.set_locked(False)

        def drawn():
            image = QImage(300, 200, QImage.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            window.render(painter, QPoint())  # all of it, the corner mark and the selection's frame too
            painter.end()
            return any(bytes(image.constBits()))

        def clickable():
            return not window.windowFlags() & Qt.WindowTransparentForInput

        self.assertEqual((drawn(), clickable()), (True, True))
        window.set_aside(True)
        self.assertFalse(drawn())  # its corner mark stayed (reported by the user on 2026-12-24)
        window.selected = True
        self.assertEqual((drawn(), clickable(), window.wanted), (False, False, True))
        window.set_locked(True)
        window.set_locked(False)  # still aside
        self.assertFalse(clickable())
        window.set_aside(False)
        self.assertEqual((drawn(), clickable()), (True, True))

    def test_racing_and_teams_and_arena_show_their_own_sections(self):
        """The Sections page as two in the list (the user, 2026-12-22): Racing, and Teams & Arena with the sections made
        only for those events; a section clicked on the screen opens its own side."""
        panel = self.panel()
        panel.show()
        panel.show_page('sections')
        self.assertTrue(panel.boxes['laptimes'].isVisibleTo(panel))
        self.assertFalse(panel.boxes['teamscore'].isVisibleTo(panel))
        self.assertEqual(panel.pages['sections'].title.text(), 'RACING')
        panel.show_page('arena')
        self.assertEqual(panel.current_page(), 'arena')
        self.assertTrue(panel.boxes['teamscore'].isVisibleTo(panel))
        self.assertFalse(panel.boxes['laptimes'].isVisibleTo(panel))
        self.assertTrue(panel.boxes['arenatimes'].isVisibleTo(panel))
        self.assertEqual(panel.picked_section(), 'arenatimes')
        self.assertEqual(panel.pages['sections'].title.text(), 'TEAMS & ARENA')
        panel.show_section('laptimes')  # clicked on the screen
        self.assertEqual(panel.current_page(), 'sections')
        self.assertTrue(panel.nav['sections'].isChecked())
        self.assertTrue(panel.boxes['laptimes'].isVisibleTo(panel))
        panel.set_side('arena')  # move mode opened in an arena event
        self.assertTrue(panel.nav['arena'].isChecked())
        self.assertTrue(panel.boxes['arenatimes'].isVisibleTo(panel))
        self.assertFalse(panel.boxes['laptimes'].isVisibleTo(panel))

    def test_a_section_clicked_in_the_list_is_selected_on_the_screen(self):
        # Reported by the user on 2026-12-23: its options opened, but no frame showed round it on the screen.
        panel = self.panel()
        picked = []
        panel.section_picked.connect(picked.append)
        panel.names['laptimes'].click()
        panel.boxes['fuel' if 'fuel' in panel.boxes else 'current'].click()
        self.assertEqual(picked[0], 'laptimes')
        self.assertEqual(picked[1], panel.picked_section())
        panel.show_section('laptimes')  # clicked on the screen: says nothing back
        panel._set_all(True)
        self.assertEqual(len(picked), 2)

    def test_its_pages_and_the_one_shown(self):
        panel = self.panel()
        self.assertEqual(
            list(panel.nav), ['sections', 'arena', 'look', 'colours', 'layouts', 'screen', 'theme']
        )
        self.assertEqual(
            panel.nav['arena'].text(), 'Teams && Arena'
        )  # shown as Teams & Arena: a lone & is not
        self.assertEqual(panel.current_page(), 'sections')
        panel.nav['look'].click()
        self.assertEqual(panel.current_page(), 'look')
        self.assertTrue(panel.nav['look'].isChecked() and not panel.nav['sections'].isChecked())
        panel.open_layouts()  # the presets' page, where the Layouts window was
        self.assertIs(panel.stack.currentWidget(), panel.pages['layouts'])
        panel.show_page('nothing')  # no such page: stays
        self.assertEqual(panel.current_page(), 'layouts')

    def test_a_picked_section_shows_only_its_own_options(self):
        panel = self.panel()
        self.assertEqual(panel.picked_section(), 'lap')  # the first, at the start
        panel.names['radar'].click()
        self.assertEqual(panel.picked_section(), 'radar')
        self.assertTrue(panel.names['radar'].isChecked() and not panel.names['lap'].isChecked())
        detail = panel.details['radar']
        self.assertTrue(detail.isAncestorOf(panel.groups['radar']))
        self.assertTrue(detail.isAncestorOf(panel.styles['radar']))
        self.assertNotIn('radar', panel.font_sizes)  # a drawing: no text options at all
        laptimes = panel.details['laptimes']
        for boxes in (panel.groups, panel.font_sizes, panel.spacings, panel.families):
            self.assertTrue(laptimes.isAncestorOf(boxes['laptimes']))
        self.assertTrue(panel.details['lap'].isAncestorOf(panel.centres['lap']))
        self.assertTrue(panel.details['leader'].isAncestorOf(panel.winner_preview))  # the 🏁 with its banner
        texts = [label.text() for label in laptimes.findChildren(type(panel.current_preset))]
        self.assertTrue(any(panel.names['laptimes'].text() in text for text in texts))  # its name over them

    def test_show_asks_once_and_says_nothing_back(self):
        panel = self.panel()
        asked = []
        panel.wanted_changed.connect(lambda name, wanted: asked.append((name, wanted)))
        panel.boxes['fuel'].setChecked(True)
        panel.boxes['fuel'].setChecked(False)
        self.assertEqual(asked, [('fuel', True), ('fuel', False)])
        panel.set_wanted('lap', True)  # from the app: shown, saying nothing back
        self.assertTrue(panel.boxes['lap'].isChecked())
        self.assertEqual(len(asked), 2)

    def test_all_and_none(self):
        from PySide6.QtWidgets import QPushButton

        panel = self.panel()
        every = []
        panel.all_wanted.connect(every.append)
        button = next(b for b in panel.pages['sections'].findChildren(QPushButton) if b.text() == 'All')
        button.click()
        self.assertEqual(every, [True])
        self.assertTrue(all(box.isChecked() for box in panel.boxes.values()))

    def test_switching_pages_moves_nothing_in_the_bar(self):
        panel = self.panel()
        panel.show()
        place, size = panel.undo.geometry(), panel.size()
        for key in panel.nav:
            panel.show_page(key)
            self.assertEqual((panel.undo.geometry(), panel.size()), (place, size), key)

    def test_the_page_list_stands_out(self):
        panel = self.panel()
        self.assertEqual(panel.nav['sections'].property('menu_role'), 'nav')
        style = panel.styleSheet()
        self.assertIn('QPushButton[menu_role="nav"]:checked', style)  # the open page lit
        self.assertIn('font-weight: bold', style)

    def test_the_panel_is_as_wide_whatever_the_systems_font(self):
        # The options were measured in the system's font, before the menu had its own: the note for no images made it
        # 979 px wide on Windows and 1065 on Linux, seen only in the release's build (2026-12-31).
        from PySide6.QtWidgets import QApplication

        usual = self.panel().width()
        before = QApplication.font()
        self.addCleanup(QApplication.setFont, before)
        wide = QApplication.font()
        wide.setPixelSize(24)
        QApplication.setFont(wide)
        self.assertEqual(self.panel().width(), usual)

    def test_the_panel_stays_compact(self):
        # The old panel was 675 x 978 px with the options and a row per preset: most of a laptop's screen.
        panel = self.panel()
        panel.fit_height(800)
        self.assertLess(panel.height(), 800)
        # Rajdhani and the mockup's wider page list (2026-12-09). The Mac's controls make it about 15 px wider: 896 px
        # on Windows was 911 there, seen only in the release's build (2026-12-19). 26 px more since 2026-12-24: the list
        # has room for Teams & Arena's longer names; and 8 for the page's own scroll bar, in a short window.
        # One limit for every system since 2026-12-31: with the Simple menu button the title bar came to 919 on Windows and 920
        # on Linux, just at the 919 there was for them. It stays clear of the pages, which are to set the width.
        needs = f'title and bottom bar {panel._bars_width(True)}, pages {panel._page_needs}'
        self.assertLess(panel.width(), 934, needs)
        self.assertLess(panel._bars_width(True), 900, needs)
        self.assertFalse(hasattr(panel, 'mph'))  # the options for the whole HUD are on the settings' pages

    def test_the_panel_fits_a_small_screen(self):
        # Reported on 2026-11-13: 991 px tall on the Mac, more than a small Mac laptop's screen,
        # so Lock and Quit were off it. The list of sections scrolls; the bar always shows.
        from turbohud.overlay.window import PANEL_HEIGHT, PANEL_LEAST_HEIGHT, PANEL_SCREEN_ROOM

        panel = self.panel()
        panel.fit_height(None)
        self.assertEqual(panel.height(), PANEL_HEIGHT)
        panel.fit_height(PANEL_HEIGHT + 2 * PANEL_SCREEN_ROOM)  # just room enough
        self.assertEqual(panel.height(), PANEL_HEIGHT)
        panel.fit_height(600)
        panel.show()
        self.assertLessEqual(panel.height(), 600 - 2 * PANEL_SCREEN_ROOM)
        self.assertTrue(panel.rows_scroll())
        self.assertFalse(panel.rows_area.isAncestorOf(panel.undo))  # the bar stays outside the scrolling
        self.assertTrue(panel.rows_area.isAncestorOf(next(iter(panel.boxes.values()))))
        panel.fit_height(100)  # absurdly short: still a window to use
        self.assertEqual(panel.height(), PANEL_LEAST_HEIGHT)
        panel.fit_height(None)  # back on a tall screen
        self.assertEqual(panel.height(), PANEL_HEIGHT)

    def test_it_is_as_wide_as_its_widest_page_and_resizable(self):
        # Reported by the user on 2026-12-08: the window kept one size, and Section options was cut off.
        from PySide6.QtCore import QEvent, Qt
        from PySide6.QtWidgets import QScrollArea

        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import PANEL_LEAST_WIDTH, PANEL_NAV_WIDTH, window_flags

        panel = self.panel()
        long_label = 'A very long option name that needs a lot of room in its row ' * 3
        window = SettingsWindow(
            panel.native,
            window_flags(),
            Theme(),
            options=[('classes', long_label, True, '')],
            colours=('off', (), [('lap', 'Race progress')]),
        )
        self.addCleanup(window.close)
        panel.adopt_settings(window)
        # The option is on the Standings' card now (2026-12-09): the window wide enough for that card.
        card = panel.details['laptimes']
        self.assertTrue(card.isAncestorOf(window.options['classes']))
        self.assertGreaterEqual(panel.width(), card.sizeHint().width() + PANEL_NAV_WIDTH)  # nothing cut off
        self.assertEqual(
            panel.details_area.horizontalScrollBarPolicy(), Qt.ScrollBarAsNeeded
        )  # where the screen is narrower
        panel.fit_height(800, 900)
        self.assertLessEqual(panel.width(), 900)
        self.assertGreaterEqual(panel.width(), PANEL_LEAST_WIDTH)
        self.assertIsInstance(panel.pages['look'].content, QScrollArea)
        self.assertTrue(panel.grip.isVisibleTo(panel))
        panel.fit_height(None)
        opened = panel.width()
        panel.show()
        panel.resize(opened + 100, 400)  # the system resizing it, not the player: not kept
        panel.fit_height(None)
        self.assertEqual(panel.height(), 660)
        self.grip(panel, QEvent.MouseButtonPress)
        panel.resize(opened + 100, 500)  # dragged by its grip: wider and shorter
        self.grip(panel, QEvent.MouseButtonRelease)
        panel.fit_height(None)  # move mode again: the size kept
        self.assertEqual(panel.size().toTuple(), (opened + 100, 500))
        self.grip(panel, QEvent.MouseButtonPress)
        panel.resize(100, 500)  # as narrow as its folded pages need, and kept too (the user, 2026-12-24)
        self.grip(panel, QEvent.MouseButtonRelease)
        self.assertEqual(panel.width(), panel.minimumWidth())
        panel.fit_height(None)
        self.assertEqual(panel.width(), panel.minimumWidth())
        panel.fit_height(400)  # a smaller screen: smaller still
        self.assertEqual(panel.height(), 400 - 32)

    @staticmethod
    def grip(panel, kind):
        """The player pressing or letting go of the window's corner grip."""
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        event = QMouseEvent(kind, QPointF(2, 2), QPointF(2, 2), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
        panel.eventFilter(panel.grip, event)

    def test_a_size_dragged_by_the_grip_is_kept_also_when_it_comes_after_the_release(self):
        # Reported by the user on 2026-12-09: the height they gave it was not kept. On Windows the system drags
        # it, and its last sizes can come after the grip is let go.
        from PySide6.QtCore import QCoreApplication, QEvent, QThread

        panel = self.panel()
        panel.fit_height(None)
        panel.show()
        kept = []
        panel.size_kept.connect(lambda width, height: kept.append((width, height)))
        self.grip(panel, QEvent.MouseButtonPress)
        self.grip(panel, QEvent.MouseButtonRelease)
        panel.resize(panel.width() + 50, 500)  # after the release
        panel.fit_height(None)  # move mode again
        self.assertEqual(panel.height(), 500)
        for _ in range(40):  # the drag settles, then it is kept for the next start
            QCoreApplication.processEvents()
            QThread.msleep(20)
            if kept:
                break
        self.assertEqual(kept, [panel.size().toTuple()])
        panel.resize(panel.width(), 600)  # TurboHUD fitted it since: the system's, not the player's
        panel.fit_height(None)
        self.assertEqual(panel.height(), 500)

    def test_session_points_is_on_both_pages(self):
        # Asked for by the user on 2026-12-24: one section, its row on Racing and on Teams & Arena.
        panel = self.panel()
        panel.fit_height(None)
        panel.show()
        grid = panel.rows.layout()

        def row(widget):
            return grid.getItemPosition(grid.indexOf(widget))[0]

        rows = {}
        for key, above, hidden in (
            ('sections', 'players', 'teams'),
            ('arena', 'arenatimes', 'players'),
            ('sections', 'players', 'teams'),
        ):
            panel.show_page(key)
            self.assertTrue(panel.names['points'].isVisibleTo(panel.rows))
            self.assertTrue(panel.boxes['points'].isVisibleTo(panel.rows))
            self.assertFalse(panel.names[hidden].isVisibleTo(panel.rows))
            self.assertGreater(row(panel.names['points']), row(panel.names[above]))
            self.assertEqual(row(panel.names['points']), row(panel.boxes['points']))
            rows.setdefault(key, set()).add(row(panel.names['points']))
        self.assertTrue(all(len(found) == 1 for found in rows.values()))
        self.assertNotEqual(rows['sections'], rows['arena'])
        panel.show_page('arena')
        panel.show_section('points')  # picked there: the page stays
        self.assertEqual((panel.side, panel.picked_section()), ('arena', 'points'))
        panel.show_page('sections')  # and stays picked on the other
        self.assertEqual(panel.picked_section(), 'points')

    def test_a_section_follows_the_mouse_where_the_system_does_not_move_it(self):
        # The user (2026-12-24, the Mac): no section could be moved, macOS asked to do it.
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            follows_moves = True

            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'deathmatch'))
        self.addCleanup(window.close)
        window.set_locked(False)
        window.setGeometry(100, 120, 300, 250)

        def mouse(kind, x, y, held=Qt.LeftButton):
            return QMouseEvent(kind, QPointF(150, 120), QPointF(x, y), Qt.LeftButton, held, Qt.NoModifier)

        window.mousePressEvent(mouse(QMouseEvent.MouseButtonPress, 250, 240))
        self.assertTrue(window.moving)
        window.mouseMoveEvent(mouse(QMouseEvent.MouseMove, 300, 210))
        window.mouseMoveEvent(mouse(QMouseEvent.MouseMove, 320, 260))
        self.assertEqual(window.geometry().getRect(), (170, 140, 300, 250))
        with self.assertLogs('turbohud', 'INFO') as said:
            window.mouseReleaseEvent(mouse(QMouseEvent.MouseButtonRelease, 320, 260, Qt.NoButton))
        self.assertIn('moved by hand to (170, 140, 300, 250)', said.output[-1])
        self.assertFalse(window.moving)
        window.mouseMoveEvent(mouse(QMouseEvent.MouseMove, 500, 500, Qt.NoButton))  # let go: it stays
        self.assertEqual(window.pos().toTuple(), (170, 140))
        window.mousePressEvent(mouse(QMouseEvent.MouseButtonPress, 320, 260))
        window.set_locked(True)  # locked in the middle of it
        self.assertFalse(window.moving)

    def test_a_size_dragged_by_an_edge_is_kept_where_the_system_tells(self):
        # The user (2026-12-24): the size was not remembered. macOS lets every edge be dragged, not only the grip.
        panel = self.panel()
        panel.fit_height(None)
        panel.show()
        self.settle()
        dragging = [True]
        panel.native.resized_by_player = lambda _window: dragging[0]
        sizes, places = [], []
        panel.size_kept.connect(lambda width, height: sizes.append((width, height)))
        panel.place_kept.connect(lambda x, y: places.append((x, y)))
        panel._keep_size.setInterval(10)
        panel._keep_place.setInterval(10)
        size = (panel.width() + 60, 500)
        panel.move(90, 80)  # its left edge: it moves as well
        panel.resize(*size)
        self.settle()
        self.assertEqual((sizes, places), ([size], [(90, 80)]))
        dragging[0] = False
        panel.resize(size[0], 640)  # the system's own
        panel.fit_height(None)
        self.assertEqual(panel.size().toTuple(), size)
        dragging[0] = True
        panel.set_folded(True)
        panel.resize(size[0] + 40, panel.height())
        dragging[0] = False  # let go, then opened
        panel.set_folded(False)
        self.assertEqual(panel.sized_by_hand, size)  # folded, its height is not the player's

    def test_where_it_is_dragged_is_kept_but_not_where_turbohud_puts_it(self):
        from PySide6.QtCore import QCoreApplication, QPointF, Qt, QThread
        from PySide6.QtGui import QMouseEvent

        panel = self.panel()
        kept = []
        panel.place_kept.connect(lambda x, y: kept.append((x, y)))
        panel.show_at(50, 60)
        panel._keep_place.setInterval(10)
        self.settle()
        self.assertEqual(kept, [])  # placed by TurboHUD
        press = QMouseEvent(
            QMouseEvent.MouseButtonPress,
            QPointF(5, 5),
            QPointF(5, 5),
            Qt.LeftButton,
            Qt.LeftButton,
            Qt.NoModifier,
        )
        panel.mousePressEvent(press)  # its background taken
        panel.move(300, 200)  # as the system moves it
        for _ in range(40):
            QCoreApplication.processEvents()
            QThread.msleep(10)
            if kept:
                break
        self.assertEqual(kept, [(300, 200)])
        kept.clear()
        panel.show_at(20, 30)  # move mode again, placed by TurboHUD
        self.settle()
        self.assertEqual(kept, [])

    @staticmethod
    def settle():
        from PySide6.QtCore import QCoreApplication, QThread

        for _ in range(10):
            QCoreApplication.processEvents()
            QThread.msleep(10)

    def test_it_opens_at_the_size_kept_from_last_time(self):
        panel = self.panel(size=(1000, 520))
        panel.fit_height(None)
        self.assertEqual(panel.size().toTuple(), (1000, 520))
        panel.fit_height(450)  # a smaller screen: smaller still
        self.assertEqual(panel.height(), 450 - 32)

    def test_it_folds_to_its_two_bars_and_opens_again_as_it_was(self):
        # Asked for by the user on 2026-12-09: on one screen the window can be in the way of the sections.
        from turbohud.overlay.window import PANEL_FOLDED_HEIGHT

        panel = self.panel()
        panel.fit_height(None)
        panel.show()
        opened = panel.size().toTuple()
        panel.fold.click()
        self.assertTrue(panel.folded)
        self.assertEqual(panel.size().toTuple(), (opened[0], PANEL_FOLDED_HEIGHT))
        self.assertFalse(panel.body.isVisible())
        self.assertTrue(panel.undo.isVisible())  # its bars stay: Undo, Quit, Lock HUD
        self.assertFalse(panel.grip.isVisible())
        panel.fit_height(None)  # move mode again: still folded
        self.assertEqual(panel.height(), PANEL_FOLDED_HEIGHT)
        self.assertIsNone(panel.sized_by_hand)  # folding is not a size of the player's
        panel.fold.click()
        self.assertEqual(panel.size().toTuple(), opened)
        self.assertTrue(panel.body.isVisible())
        panel.set_folded(True)
        panel.show_page('look')  # Settings... asked for: opened on its page
        self.assertFalse(panel.folded)
        self.assertEqual(panel.size().toTuple(), opened)

    def test_a_wrapping_label_does_not_make_windows_resize_it(self):
        # Seen by the user on 2026-12-09: it opened 660 px tall, and Windows made it 773 as soon as TurboHUD
        # resized it, a label whose words wrap asking for a height to suit the width.
        panel = self.panel()
        self.assertFalse(panel.layout().hasHeightForWidth())

    # The window's colour themes (asked for by the user on 2026-12-08), kept in the settings.

    def test_a_theme_picked_dresses_the_window_and_is_asked_to_be_kept(self):
        from turbohud.core.menu_themes import MENU_THEMES, menu_palette

        panel = self.panel()
        self.assertEqual(len(panel.theme_buttons), len(MENU_THEMES))
        self.assertTrue(panel.theme_buttons['ice'].isChecked())  # the default
        picked = []
        panel.menu_theme_changed.connect(picked.append)
        panel.theme_buttons['redline'].click()
        self.assertEqual(picked, ['redline'])
        self.assertEqual(panel.theme.key, 'redline')
        self.assertIn('rgb' + str(menu_palette('redline').main), panel.styleSheet())
        self.assertNotIn('rgb' + str(menu_palette('ice').main), panel.styleSheet())
        panel.set_menu_theme('acid')  # from the app: shown, saying nothing back
        self.assertEqual(picked, ['redline'])
        self.assertTrue(panel.theme_buttons['acid'].isChecked())

    def test_it_opens_in_the_theme_kept(self):
        panel = self.panel(menu_theme='blaze')
        self.assertEqual(panel.theme.key, 'blaze')
        self.assertTrue(panel.theme_buttons['blaze'].isChecked())
        self.assertEqual(self.panel(menu_theme='gone').theme.key, 'ice')  # an unknown one: the default

    def test_the_adopted_pages_lose_their_own_blue(self):
        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import READS_BUTTON, SettingsWindow
        from turbohud.overlay.window import window_flags

        panel = self.panel()
        window = SettingsWindow(
            panel.native,
            window_flags(),
            Theme(),
            reads_per_second=20,
            options=[('classes', 'Classes in the standings', True, '')],
            colours=('off', (), [('lap', 'Race progress')]),
        )
        self.addCleanup(window.close)
        panel.adopt_settings(window)
        self.assertEqual(window.read_buttons[20].styleSheet(), '')  # was READS_BUTTON's blue
        self.assertNotEqual(READS_BUTTON, '')
        self.assertEqual(panel.layouts.current.property('menu_role'), 'status')
        self.assertEqual(panel.layouts.styleSheet(), '')

    def test_the_settings_tabs_become_its_pages(self):
        from PySide6.QtWidgets import QPushButton

        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        panel = self.panel()
        window = SettingsWindow(
            panel.native,
            window_flags(),
            Theme(),
            reads_per_second=20,
            options=[('classes', 'Classes in the standings', True, '')],
            colours=('off', (), [('lap', 'Race progress')]),
        )
        self.addCleanup(window.close)
        panel.adopt_settings(window)
        self.assertEqual(
            list(panel.nav),
            ['sections', 'arena', 'look', 'colours', 'general', 'layouts', 'screen', 'theme'],
        )  # no Section options page: each section's options on its card (asked for by the user on 2026-12-09)
        self.assertEqual(window.tabs.count(), 0)  # every tab taken in
        look = panel.pages['look']
        colours = panel.pages['colours']  # every colour on one page (the user, 2026-12-24)
        self.assertTrue(colours.isAncestorOf(window.swatches['text_color'][0]))
        self.assertTrue(colours.isAncestorOf(window.colour_buttons['off']))
        self.assertTrue(look.isAncestorOf(window.size_row))
        self.assertLess(
            panel.look_column.indexOf(panel.all_sizes), panel.look_column.count() - 2
        )  # under Text
        self.assertTrue(look.isAncestorOf(window.tint_slider))
        self.assertTrue(look.isAncestorOf(window.style_choice))
        self.assertTrue(window.style_choice.isHidden())  # the panel's own Global style instead
        self.assertTrue(window.font_choice.isHidden())
        self.assertTrue(panel.details['laptimes'].isAncestorOf(window.options['classes']))
        self.assertTrue(panel.pages['general'].isAncestorOf(window.read_buttons[20]))
        about = []
        window.about_requested.connect(lambda: about.append(True))
        next(b for b in panel.findChildren(QPushButton) if b.text() == 'About').click()
        self.assertEqual(about, [True])

    def test_each_sections_options_go_on_its_card(self):
        # Asked for by the user on 2026-12-09: the Section options page's options on their sections' cards; a
        # section without a card (the compass where it is hidden) keeps a Section options page for its own.
        from PySide6.QtWidgets import QLabel

        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        cases = {
            'nearby_short': 'players',
            'points_all': 'points',
            'nearby_fuel': 'players',
            'nearby_tyre_wear': 'players',
            'sector_bars': 'times',
            'gear': 'speed',
            'steering': 'speed',
            'map_others': 'trackmap',
            'final_lap': 'leader',
            'watched_at_once': 'watched',
            'watched_stays': 'watched',
            'arena_watched_at_once': 'arenawatched',
            'arena_watched_stays': 'arenawatched',
            'gauges_stacked': 'carstatus',
            'radar_cone': 'radar',
            'radar_lines': 'radar',
            'yellow_flags': 'yellowflag',
            'blue_frame': 'yellowflag',
            'clan_tags': 'laptimes',
            'arena_clan_tags': 'arenatimes',
            'column_class': 'laptimes',
            'arena_column_class': 'arenatimes',
            'arena_standings_narrow': 'arenatimes',
            'arena_narrow_best': 'arenatimes',
            'compass_sun': 'compass',
        }
        panel = self.panel()
        window = SettingsWindow(
            panel.native, window_flags(), Theme(), options=[(key, key, True, '') for key in cases]
        )
        self.addCleanup(window.close)
        got = []
        window.option_changed.connect(lambda key, on: got.append((key, on)))
        panel.adopt_settings(window)
        for key, name in cases.items():
            with self.subTest(option=key):
                if name in panel.details:
                    self.assertTrue(panel.details[name].isAncestorOf(window.options[key]))
                else:  # no card for it here: on the page that stays
                    self.assertTrue(panel.pages['options'].isAncestorOf(window.options[key]))
        self.assertTrue(panel.details['radar'].isAncestorOf(window.radar_seconds))
        self.assertTrue(panel.details['blueflag'].isAncestorOf(window.blue_seconds))
        headings = [label.text() for label in panel.details['speed'].findChildren(QLabel)]
        self.assertTrue(any('Options' in text for text in headings))
        window.options['gear'].click()  # still the settings' own signal, as before
        self.assertEqual(got, [('gear', False)])
        self.assertEqual('compass' in panel.details, 'options' not in panel.pages)

    def test_the_panel_stays_compact_with_linux_sized_text(self):
        # Linux desktops use about 15 px text, also given to buttons and lists on their own,
        # which made the panel 866 px tall (2026-11-12). Its text is held at its own size on every
        # system: Rajdhani at PANEL_FONT_PX, the page list's names at PANEL_NAV_PX (2026-12-09).
        from PySide6.QtGui import QFontInfo
        from PySide6.QtWidgets import QApplication, QComboBox, QPushButton

        from turbohud.overlay.window import PANEL_NAV_PX

        before = QApplication.font()
        self.addCleanup(QApplication.setFont, before)
        large = QApplication.font()
        large.setPixelSize(15)
        QApplication.setFont(large)
        for kind in ('QPushButton', 'QComboBox', 'QCheckBox'):
            self.addCleanup(QApplication.setFont, QApplication.font(kind), kind)
            QApplication.setFont(large, kind)
        panel = self.panel()
        panel.fit_height(800)
        self.assertLess(panel.height(), 800)
        for widget in (*panel.findChildren(QPushButton), *panel.findChildren(QComboBox)):
            self.assertLessEqual(QFontInfo(widget.font()).pixelSize(), PANEL_NAV_PX)

    def test_load_names_its_shortcut_where_there_are_shortcuts(self):
        self.assertIn(
            'Ctrl+Shift+2',
            self.button(self.panel(saved_presets=(2,), preset_keys={2: 2}), 2, 'Load').toolTip(),
        )


if __name__ == '__main__':
    unittest.main()


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class GroupTintTests(unittest.TestCase):
    """One tint for each group on the Mac's one window (asked for by the user on 2026-11-15)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import HudCanvases, SectionWindow

        class Native:
            hides_windows = True
            one_window = True

            def raise_window(self, window):
                return 'test'

        native = Native()
        self.windows = []
        for name, place in (('fuel', (100, 100, 200, 40)), ('tires', (100, 200, 200, 40))):
            window = SectionWindow(native, Theme(), next(s for s in RACE_SECTIONS if s.name == name))
            self.addCleanup(window.close)
            window.setGeometry(*place)
            window.backdrop, window.group = True, 'A'
            self.windows.append(window)
        self.canvases = HudCanvases(native, [(0, 0, 800, 600)], self.windows)
        self.canvas = self.canvases.canvases[0]
        self.addCleanup(self.canvas.close)
        for window in self.windows:
            window.canvas = self.canvases
            window.show_on_top()
            window.show_content([Row('Fuel 50.0%', 'medium')])

    def alpha(self, x, y):
        return self.canvas.grab().toImage().pixelColor(x, y).alpha()

    def test_the_room_between_grouped_sections_is_tinted_too(self):
        self.canvases.set_group_tint(True)
        self.assertGreater(self.alpha(150, 170), 0)  # between them: the group's tint
        self.assertGreater(self.alpha(290, 105), 0)  # inside one, beside its text
        self.assertEqual(self.alpha(50, 50), 0)  # outside the group the game shows through

    def test_off_each_keeps_its_own_tint_and_the_room_between_shows_the_game(self):
        self.canvases.set_group_tint(False)
        self.assertEqual(self.alpha(150, 170), 0)
        self.assertGreater(self.alpha(290, 105), 0)

    def test_grouped_sections_add_no_tint_of_their_own_over_the_groups(self):
        # One tint, as light as a section's own: not the group's and each section's on top.
        self.canvases.set_group_tint(True)
        between, inside = self.alpha(150, 170), self.alpha(290, 105)
        self.assertEqual(inside, between)

    def test_a_section_without_its_tint_or_group_is_left_out(self):
        self.windows[1].group = ''
        self.canvases.set_group_tint(True)
        self.assertEqual(self.alpha(150, 170), 0)  # one in the group: its box only
        self.windows[1].group, self.windows[1].backdrop = 'A', False
        self.canvases.set_group_tint(True)
        self.assertEqual(self.alpha(290, 205), 0)  # its tint off: not drawn behind it (beside its text)

    def test_a_moved_section_moves_the_groups_tint(self):
        self.canvases.set_group_tint(True)
        self.alpha(0, 0)  # drawn once
        self.windows[1].setGeometry(100, 400, 200, 40)
        self.windows[1].update()
        self.assertGreater(self.alpha(150, 300), 0)  # the group reaches further down now
        self.windows[1].setGeometry(100, 150, 200, 40)
        self.windows[1].update()
        self.assertEqual(self.alpha(150, 300), 0)  # and back: nothing left where it reached


class GroupTintWindowTests(unittest.TestCase):
    """One tint for each group where every section has its own window: a window behind each group
    (Windows, asked for by the user on 2026-11-16)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import GroupTints, SectionWindow

        class Native:
            group_tint_windows = True

            def __init__(self):
                self.placed = []  # (tint window, the windows it went below)

            def raise_window(self, window):
                return 'test'

            def place_below(self, window, above):
                self.placed.append((window, list(above)))
                return 'test'

        self.native = Native()
        self.windows = []
        for name, place in (
            ('fuel', (100, 100, 200, 40)),
            ('tires', (100, 200, 200, 40)),
            ('health', (500, 100, 200, 40)),
        ):
            window = SectionWindow(self.native, Theme(), next(s for s in RACE_SECTIONS if s.name == name))
            self.addCleanup(window.close)
            window.setGeometry(*place)
            window.backdrop = True
            window.group = 'A' if name != 'health' else ''
            window.show_on_top()
            window.show_content([Row('Fuel 50.0%', 'medium')])
            self.windows.append(window)
        self.tints = GroupTints(self.native, self.windows)
        self.addCleanup(self.tints.close)

    def shown(self):
        return {
            group: tint.geometry().getRect() for group, tint in self.tints.tints.items() if tint.isVisible()
        }

    def test_a_group_gets_one_tint_window_round_its_sections_and_they_none_of_their_own(self):
        from PySide6.QtCore import Qt

        self.tints.set_on(True)
        self.assertEqual(self.shown(), {'A': (100, 100, 200, 140)})  # the room between them too
        self.assertEqual([w.under_group_tint for w in self.windows], [True, True, False])
        tint = self.tints.tints['A']
        self.assertTrue(tint.windowFlags() & Qt.WindowTransparentForInput)  # clicks go through
        self.assertGreater(tint.grab().toImage().pixelColor(100, 70).alpha(), 0)  # between the two
        own = self.windows[0].grab().toImage().pixelColor(195, 3)  # the section's corner, beside its text
        self.assertEqual(own.alpha(), 0)  # no tint of its own over the group's
        self.assertGreater(
            self.windows[2].grab().toImage().pixelColor(195, 3).alpha(), 0
        )  # no group: its own

    def test_the_tint_goes_below_every_shown_section(self):
        self.tints.set_on(True)
        tint, above = self.native.placed[-1]
        self.assertIs(tint, self.tints.tints['A'])
        self.assertEqual(above, self.windows)

    def test_off_no_tint_window_and_each_section_its_own_tint(self):
        self.tints.set_on(True)
        self.tints.set_on(False)
        self.assertEqual(self.shown(), {})
        self.assertFalse(any(w.under_group_tint for w in self.windows))

    def test_in_move_mode_no_group_tint(self):
        self.tints.set_on(True)
        for window in self.windows:
            window.locked = False
        self.tints.refresh()
        self.assertEqual(self.shown(), {})
        for window in self.windows:
            window.locked = True
        self.tints.refresh()
        self.assertEqual(self.shown(), {'A': (100, 100, 200, 140)})  # back once locked

    def test_it_follows_a_moved_or_emptied_section_and_is_left_alone_otherwise(self):
        from turbohud.core.hud import Row

        self.tints.set_on(True)
        placed = len(self.native.placed)
        self.windows[0].show_content([Row('Fuel 49.9%', 'medium')])  # new text only
        self.tints.refresh()
        self.assertEqual(len(self.native.placed), placed)  # not moved or stacked again
        self.windows[1].setGeometry(100, 300, 200, 40)
        self.tints.refresh()
        self.assertEqual(self.shown(), {'A': (100, 100, 200, 240)})
        self.assertEqual(len(self.native.placed), placed + 1)
        self.windows[1].show_content([])  # emptied: the group is the one section left
        self.tints.refresh()
        self.assertEqual(self.shown(), {'A': (100, 100, 200, 40)})
        self.assertFalse(self.windows[1].under_group_tint)

    def test_a_section_with_its_tint_off_is_left_out(self):
        self.windows[1].backdrop = False
        self.tints.set_on(True)
        self.assertEqual(self.shown(), {'A': (100, 100, 200, 40)})
        self.assertFalse(self.windows[1].under_group_tint)


class PlaceLabelTests(unittest.TestCase):
    """Move mode: a section shows where it is and its size while it moves (asked for by the user on
    2026-11-16)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self, **native):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        for name, value in native.items():
            setattr(Native, name, value)
        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'fuel'))
        self.addCleanup(window.close)
        window.screens = [(0, 0, 1920, 1080), (1920, 0, 1920, 1080)]
        window.setGeometry(100, 100, 300, 60)
        window.show_on_top()
        return window

    def test_moved_in_move_mode_it_shows_where_it_is_on_its_screen(self):
        window = self.window()
        window.set_locked(False)
        self.assertEqual(window.place_label, '')  # move mode alone: nothing moved
        window.move(2000, 300)
        self.assertEqual(window.place_label, 'X 80  Y 300  300×60')  # on the second screen
        window.resize(320, 60)
        self.assertEqual(window.place_label, 'X 80  Y 300  320×60')

    def test_it_shows_above_the_section_not_over_it_and_goes_after_a_moment(self):
        # Asked for by the user on 2026-11-20: over a small section it hid what the section shows.
        from turbohud.core.hud import PLACE_LABEL_GAP

        window = self.window()
        window.set_locked(False)
        window.move(150, 100)
        label = window.label_window
        self.assertTrue(label.isVisible())
        self.assertEqual(label.text, 'X 150  Y 100  300×60')
        self.assertEqual(label.x(), 150)
        self.assertEqual(label.y() + label.height() + PLACE_LABEL_GAP, 100)  # just above it
        self.assertTrue(window._place_timer.isActive())
        window.hide_place()  # as the timer does
        self.assertEqual(window.place_label, '')
        self.assertFalse(label.isVisible())

    def test_at_the_top_of_the_screen_it_shows_below_the_section(self):
        from turbohud.core.hud import PLACE_LABEL_GAP

        window = self.window()
        window.set_locked(False)
        window.move(150, 0)
        self.assertEqual(window.label_window.y(), 60 + PLACE_LABEL_GAP)

    def test_hidden_or_locked_the_label_goes(self):
        window = self.window()
        window.set_locked(False)
        window.move(150, 100)
        window.set_wanted(False)
        self.assertFalse(window.label_window.isVisible())
        window.set_wanted(True)
        window.move(160, 100)
        window.set_locked(True)
        self.assertFalse(window.label_window.isVisible())

    def test_where_the_desktop_moves_windows_it_moves_the_label_too(self):
        moved = []
        window = self.window(move_window=lambda self, widget, place, settle: moved.append((place, settle)))
        window.set_locked(False)
        window.show_place((480, 400, 300, 60))  # opens there: placed as it opens
        window.show_place((500, 400, 300, 60))
        place, settle = moved[-1]
        self.assertEqual(place[:2], (500, 400 - place[3] - 4))
        self.assertFalse(settle)  # it follows a drag: no settling at each move

    def test_never_while_locked(self):
        window = self.window()
        window.move(200, 100)
        self.assertEqual(window.place_label, '')
        window.set_locked(False)
        window.move(250, 100)
        window.set_locked(True)
        self.assertEqual(window.place_label, '')  # gone as it locks

    def test_moved_by_turbohud_no_label(self):
        # A preset, Undo or the design screen moves many sections at once: no labels on them all.
        import time

        window = self.window()
        window.set_locked(False)
        window.move(150, 100)
        window.quiet_place(time.monotonic() + 60)
        self.assertEqual(window.place_label, '')  # the one shown goes too
        window.move(400, 100)
        self.assertEqual(window.place_label, '')
        window.quiet_place(time.monotonic() - 1)  # over: a drag shows it again
        window.move(450, 100)
        self.assertEqual(window.place_label, 'X 450  Y 100  300×60')

    def test_on_the_design_screen_its_place_on_the_designed_size(self):
        window = self.window()
        window.set_locked(False)
        window.design = ((1000, 200, 960, 540), 0.5)  # 1920x1080 shown at 50%
        window.setGeometry(1100, 300, 200, 50)
        self.assertEqual(window.place_label, 'X 200  Y 200  400×100')

    def test_it_opens_at_its_place_and_size_not_qts_default(self):
        # Hyprland placed it where Qt had it as it opened: 640×480 at the screen's corner (2026-11-20).
        window = self.window()
        window.set_locked(False)
        window.show_place((500, 400, 300, 60))
        label = window.label_window
        self.assertEqual(label.size().toTuple(), label.size_for(label.text))
        self.assertEqual(label.x(), 500)

    def test_on_hyprland_its_window_stays_open_all_through_move_mode(self):
        # A window that opens there takes the focus and ends the drag (reported by the user on 2026-11-20).
        window = self.window(keeps_labels_open=True)
        window.set_locked(False)
        label = window.label_window
        self.assertTrue(label.isVisible())  # open as move mode begins
        self.assertEqual(label.text, '')  # and empty
        window.show_place((500, 400, 300, 60))
        self.assertIs(window.label_window, label)
        self.assertEqual(label.text, 'X 500  Y 400  300×60')
        window.hide_place()  # as the timer does
        self.assertTrue(label.isVisible())
        self.assertEqual((window.place_label, label.text), ('', ''))
        window.set_wanted(False)
        self.assertFalse(label.isVisible())  # hidden with its section
        window.set_wanted(True)
        self.assertTrue(label.isVisible())
        window.set_locked(True)
        self.assertFalse(label.isVisible())  # closed as it locks

    def test_on_hyprland_it_comes_in_front_each_time_it_shows(self):
        # A section clicked before went in front of it and covered it (reported by the user on 2026-11-20).
        fronts = []
        window = self.window(keeps_labels_open=True, to_front=lambda self, widget: fronts.append(widget))
        window.set_locked(False)
        self.assertEqual(fronts, [])  # opened empty: nothing to see yet
        window.show_place((500, 400, 300, 60))
        window.show_place((510, 400, 300, 60))  # moving on: already in front
        self.assertEqual(fronts, [window.label_window])
        window.hide_place()
        window.show_place((520, 400, 300, 60))
        self.assertEqual(fronts, [window.label_window] * 2)

    def test_elsewhere_no_label_window_until_it_moves(self):
        window = self.window()
        window.set_locked(False)
        self.assertIsNone(window.label_window)

    def test_on_wayland_the_app_shows_what_the_desktop_says(self):
        window = self.window(placement=lambda self, widget: (500, 400, 300, 60))
        window.set_locked(False)
        window.move(300, 100)
        self.assertEqual(window.place_label, '')  # Qt does not know where it is there
        window.show_place((500, 400, 300, 60))
        self.assertEqual(window.place_label, 'X 500  Y 400  300×60')


class CanvasTests(unittest.TestCase):
    """Locked, every section drawn in one window per screen (asked for on 2026-11-09: on a
    Mac 17 windows cost 35 FPS where one window with the same boxes cost 5)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import DeltaBarView
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import HudCanvases, SectionWindow

        class Native:
            hides_windows = True
            one_window = True

            def raise_window(self, window):
                return 'test'

        self.native = Native()
        self.bar = SectionWindow(self.native, Theme(), next(s for s in RACE_SECTIONS if s.name == 'deltabar'))
        self.addCleanup(self.bar.close)
        self.bar.setGeometry(100, 100, 400, 40)
        self.canvases = HudCanvases(self.native, [(0, 0, 800, 600)], [self.bar])
        self.canvas = self.canvases.canvases[0]
        self.addCleanup(self.canvas.close)
        self.bar.canvas = self.canvases
        self.bar.show_on_top()
        self.bar.show_content([], delta_view=DeltaBarView(0.5, -1.0, ''))
        self.bar.update()

    def pixel(self, x, y):
        return self.canvas.grab().toImage().pixelColor(x, y)

    def test_the_canvas_draws_the_section_at_its_place_and_its_window_stays_hidden(self):
        green = self.pixel(100 + 280, 120)  # ahead and gaining: the right half, green
        self.assertGreater(green.green(), green.red())
        self.assertEqual(self.pixel(50, 50).alpha(), 0)  # elsewhere the game shows through
        self.assertFalse(self.bar.isVisible())

    def test_a_redraw_while_locked_goes_to_the_canvas(self):
        asked = []
        self.bar.canvas = type('Canvas', (), {'redraw': lambda _self, window: asked.append(window)})()
        self.bar.update()
        self.assertEqual(asked, [self.bar])

    def test_a_moved_section_leaves_nothing_where_it_was(self):
        self.pixel(0, 0)  # drawn once at (100, 100)
        self.bar.setGeometry(100, 300, 400, 40)
        self.bar.update()
        self.assertEqual(self.pixel(100 + 280, 120).alpha(), 0)
        moved = self.pixel(100 + 280, 320)
        self.assertGreater(moved.green(), moved.red())

    def test_a_hidden_window_moved_without_a_redraw_is_still_drawn_where_it_now_is(self):
        # As a preset or "all sections bigger" moves it while locked: the canvas draws from
        # where the window is, not from where it was last asked to.
        self.bar.setGeometry(300, 400, 400, 40)
        moved = self.pixel(300 + 280, 420)
        self.assertGreater(moved.green(), moved.red())

    def test_a_section_hidden_by_its_tick_box_goes_from_the_canvas(self):
        self.bar.set_wanted(False)
        self.assertEqual(self.pixel(100 + 280, 120).alpha(), 0)

    def test_in_move_mode_the_section_has_its_own_window_again(self):
        self.bar.set_locked(False)
        self.assertTrue(self.bar.isVisible())
        self.bar.set_locked(True)
        self.assertFalse(self.bar.isVisible())

    def test_it_is_on_where_the_platform_says_so_unless_turned_off(self):
        from turbohud.app import one_window_wanted

        self.assertTrue(one_window_wanted(self.native, {}))
        self.assertFalse(one_window_wanted(self.native, {'TURBOHUD_ONE_WINDOW': '0'}))
        self.assertFalse(one_window_wanted(object(), {}))  # Linux and Windows: not yet

    def test_only_the_changed_sections_are_drawn_again_not_those_between_them(self):
        # Two sections far apart changed: the one between them, inside the rectangle round
        # both, stays as it is (the tester's layout drew most of the screen each frame, 2026-11-12).
        from PySide6.QtCore import QPoint, QRect
        from PySide6.QtGui import QImage, QRegion
        from PySide6.QtWidgets import QWidget

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.race import DeltaBarView
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import HudCanvases, SectionWindow

        section = next(s for s in RACE_SECTIONS if s.name == 'deltabar')
        bars = []
        for y in (0, 280, 560):
            bar = SectionWindow(self.native, Theme(), section)
            self.addCleanup(bar.close)
            bar.setGeometry(100 + y, y, 200, 40)
            bars.append(bar)
        canvases = HudCanvases(self.native, [(0, 0, 900, 600)], bars)
        canvas = canvases.canvases[0]
        self.addCleanup(canvas.close)
        drawn = []
        for bar in bars:
            bar.canvas = canvases
            bar.show_on_top()
            bar.show_content([], delta_view=DeltaBarView(0.5, -1.0, ''))
            bar.draw = lambda painter, own_tint=True, bar=bar, draw=bar.draw: (
                drawn.append(bar),
                draw(painter, own_tint),
            )
        top, middle, bottom = bars
        changed = QRegion()
        for bar in (top, bottom):
            changed = changed.united(QRect(bar.x() - 2, bar.y() - 2, bar.width() + 4, bar.height() + 4))
        image = QImage(900, 600, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        canvas.render(image, QPoint(), changed, QWidget.RenderFlag(0))
        self.assertEqual(drawn, [top, bottom])
        colors = [image.pixelColor(x, top.y() + 20) for x in range(top.x(), top.x() + top.width())]
        self.assertTrue(any(c.alpha() == 255 and c.green() > c.red() for c in colors))  # green: drawn
        self.assertEqual(image.pixelColor(middle.x() + 20, middle.y() + 20).alpha(), 0)  # not drawn again


class ResizeCursorTests(unittest.TestCase):
    def test_every_edge_and_corner_has_its_cursor(self):
        from turbohud.overlay.window import RESIZE_CURSORS, RESIZE_FLAGS

        corners = {
            frozenset(c) for c in (('left', 'top'), ('left', 'bottom'), ('right', 'top'), ('right', 'bottom'))
        }
        self.assertEqual(set(RESIZE_CURSORS), {frozenset({e}) for e in RESIZE_FLAGS} | corners)


class TextResizeTests(unittest.TestCase):
    """A text section dragged at its edges (asked for by the user on 2026-11-13): height sets
    its text size, width adds room, never narrower than its text."""

    @classmethod
    def setUpClass(cls):
        MovePanelPresetTests.setUpClass()

    def window(self, name='players', font=13):
        from turbohud.core.hud import RACE_SECTIONS, text_box
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import text_ink, text_width
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == name))
        self.addCleanup(window.close)
        window.font = font
        box = text_box(window.section, (100, 100, 0, 0), font, text_width, text_ink)
        window.setGeometry(*box)
        return window, box

    def test_a_corner_sets_the_text_size_and_the_box_stays_tight(self):
        window, box = self.window()
        window._resize_text(('right', 'bottom'), box, 0, box[3])  # twice as tall
        self.assertGreater(window.font, 20)
        self.assertEqual(window.own_font, window.font)
        self.assertEqual(window.geometry().getRect()[:2], box[:2])
        from turbohud.core.hud import text_box
        from turbohud.hud.painter import text_ink, text_width

        self.assertEqual(window.height(), text_box(window.section, box, window.font, text_width, text_ink)[3])

    def test_the_selection_frame_has_square_corners(self):
        # Asked for by the user on 2026-12-11: its corners were rounded.
        from PySide6.QtGui import QColor

        from turbohud.overlay.window import LIFT_COLOR

        window, _box = self.window()
        window.set_locked(False)
        window.wanted = True
        window.selected = True
        image = window.grab().toImage()
        lift = QColor(LIFT_COLOR)
        for x, y in (
            (1, 1),
            (window.width() - 2, 1),
            (1, window.height() - 2),
            (window.width() - 2, window.height() - 2),
        ):
            colour = image.pixelColor(x, y)
            self.assertEqual(
                (colour.red(), colour.green(), colour.blue()), (lift.red(), lift.green(), lift.blue()), (x, y)
            )

    def test_ctrl_click_selects_it_without_moving_it(self):
        # Asked for by the user on 2026-12-11: Ctrl+click adds a section to the ones selected.
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        window, box = self.window()
        window.set_locked(False)
        got = []
        window.toggled.connect(lambda name: got.append(('toggled', name)))
        window.clicked.connect(lambda name: got.append(('clicked', name)))
        point = QPointF(box[2] / 2, box[3] / 2)
        press = QMouseEvent(
            QMouseEvent.Type.MouseButtonPress, point, point, Qt.LeftButton, Qt.LeftButton, Qt.ControlModifier
        )
        window.mousePressEvent(press)
        self.assertEqual(got, [('toggled', 'players')])
        self.assertEqual(window.geometry().getRect(), box)

    def test_the_bottom_edge_adds_room_and_keeps_the_text_size(self):
        # Asked for by the user on 2026-11-13: longer pedal bars beside the speed, the same text.
        window, box = self.window('speed')
        window._resize_text(('bottom',), box, 0, 60)
        self.assertEqual((window.font, window.own_font), (13, None))
        self.assertEqual(window.geometry().getRect(), (box[0], box[1], box[2], box[3] + 60))
        window._resize_text(('bottom',), box, 0, -500)  # never shorter than its text
        self.assertEqual(window.height(), box[3])

    def test_the_top_edge_keeps_the_bottom_in_place(self):
        window, box = self.window()
        window._resize_text(('top',), box, 0, -40)
        _x, y, _width, height = window.geometry().getRect()
        self.assertEqual((y + height, height, window.font), (box[1] + box[3], box[3] + 40, 13))

    def test_the_side_edges_add_room_and_keep_the_text_size(self):
        window, box = self.window()
        window._resize_text(('right',), box, 80, 0)
        self.assertEqual((window.font, window.width(), window.height()), (13, box[2] + 80, box[3]))
        window._resize_text(('right',), box, -500, 0)  # never narrower than its text
        self.assertEqual(window.width(), box[2])
        window._resize_text(('left',), box, -40, 0)
        self.assertEqual(window.geometry().getRect()[0] + window.width(), box[0] + box[2])

    def test_a_size_set_by_hand_is_kept_when_the_content_shrinks(self):
        # Reported by the user on 2026-12-10: Vehicle status went back to the height of its rows on loading a preset,
        # not the one set; a height or width set by hand is kept by every fit, for every section.
        from dataclasses import replace

        from turbohud.core.hud import car_status_section, hand_room, text_box

        window, box = self.window('carstatus')
        window._resize_text(('bottom',), box, 0, 30)
        tall = box[3] + 30
        self.assertEqual((window.height(), window.set_height, window.set_width), (tall, tall, 0))
        window.section = car_status_section(window.section, ('Health', 'Tires'))  # an event with two rows
        fitted = text_box(
            window.laid, tuple(window.placement()), window.font, window.measure, window.ink, True, False
        )
        self.assertEqual(fitted[3], tall)  # its height as set, not the two rows'
        bare = text_box(
            replace(window.laid, set_height=0, extra=0),
            box,
            window.font,
            window.measure,
            window.ink,
            True,
            False,
        )
        self.assertLess(bare[3], tall)  # which are less
        room = hand_room(window.laid, box[2], tall, window.font, window.measure, window.ink)[1]
        self.assertEqual(room, tall - bare[3])  # the room its content is centred in
        window._resize_text(('right',), box, 50, 0)
        self.assertEqual(window.set_width, box[2] + 50)
        wider = text_box(window.laid, (0, 0, 10, 10), window.font, window.measure, window.ink, False)
        self.assertEqual(wider[2], box[2] + 50)  # kept, also by a fit that would make it narrower
        window._resize_text(('right', 'bottom'), box, 0, 10)  # a corner: the text size, the box follows it
        self.assertEqual((window.set_width, window.set_height), (0, 0))

    def test_a_size_set_by_hand_never_cuts_the_content(self):
        from dataclasses import replace

        from turbohud.core.hud import text_box

        window, box = self.window('carstatus')
        laid = replace(window.laid, set_height=10, set_width=10)
        self.assertEqual(
            text_box(laid, box, window.font, window.measure, window.ink, True, False)[2:], box[2:]
        )

    def test_a_typed_size_is_as_a_drag_at_the_right_or_bottom_edge(self):

        # Asked for by the user on 2026-12-09: W and H typed on its card; the text size kept, never under the text.
        window, box = self.window()
        wide = window.typed_size(box, box[2] + 80, box[3])
        self.assertEqual((wide, window.font, window.extra_width), ((*box[:2], box[2] + 80, box[3]), 13, 80))
        self.assertEqual(window.typed_size(box, 5, box[3])[2], box[2])  # never narrower than its text
        tall = window.typed_size(box, box[2], box[3] + 30)
        self.assertEqual((tall[3], window.extra_height), (box[3] + 30, 30))
        self.assertEqual(window.geometry().getRect(), box)  # worked out only: the app puts it there

    def test_each_card_has_place_and_size_boxes(self):
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        class Native:
            def raise_window(self, window):
                return 'test'

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        self.assertEqual(set(panel.places['fuel']), {'x', 'y', 'w', 'h'})
        self.assertIn('radar', panel.places)  # drawings too
        got = []
        panel.place_typed.connect(lambda *typed: got.append(typed))
        panel.show_places({'fuel': (220, 140, 480, 24)})  # shown: no request back
        self.assertEqual([panel.places['fuel'][k].value() for k in 'xywh'], [220, 140, 480, 24])
        self.assertEqual(got, [])
        panel.places['fuel']['x'].setValue(300)
        panel.places['fuel']['h'].setValue(40)
        self.assertEqual(got, [('fuel', 'x', 300), ('fuel', 'h', 40)])
        # A box being typed in keeps what is typed; a size kept within the screen is shown there at once (2026-12-12).
        width = panel.places['fuel']['w']
        width.hasFocus = lambda: True
        panel.show_places({'fuel': (300, 140, 9000, 40)})
        self.assertEqual(width.value(), 480)
        panel.show_places({'fuel': (300, 140, 4820, 40)}, typed=True)
        self.assertEqual(width.value(), 4820)
        self.assertEqual(got, [('fuel', 'x', 300), ('fuel', 'h', 40)])  # still no request back

    def test_a_long_tooltip_is_shown_in_lines(self):
        # Reported by the user on 2026-12-15: one very long line.
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QHelpEvent
        from PySide6.QtWidgets import QApplication, QToolTip
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import TIP_LETTERS, MovePanel, tip_in_lines

        class Native:
            def raise_window(self, window):
                return 'test'

        self.assertEqual(tip_in_lines('Short\nand its own break'), 'Short\nand its own break')
        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its filter on the app slowed each later test
        self.addCleanup(panel.close)
        panel.show()
        self.addCleanup(QToolTip.hideText)
        tip = 'A line that says what this does, with every case it has, and so goes on. ' * 4
        panel.undo.setToolTip(tip.strip())
        at = QPoint(5, 5)
        QApplication.sendEvent(
            panel.undo, QHelpEvent(QHelpEvent.Type.ToolTip, at, panel.undo.mapToGlobal(at))
        )
        lines = QToolTip.text().split('\n')
        self.assertGreater(len(lines), 3)
        self.assertLessEqual(max(map(len, lines)), TIP_LETTERS)
        self.assertEqual(' '.join(lines), tip.strip())

    def test_the_wheel_scrolls_and_changes_no_value(self):
        # Asked for by the user on 2026-12-10: scrolling the options turned the values under the mouse.
        from PySide6.QtCore import QPoint, QPointF, Qt
        from PySide6.QtGui import QWheelEvent
        from PySide6.QtWidgets import QApplication, QSpinBox
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        class Native:
            def raise_window(self, window):
                return 'test'

        def turn(widget):
            event = QWheelEvent(
                QPointF(5, 5),
                QPointF(5, 5),
                QPoint(0, 0),
                QPoint(0, -120),
                Qt.NoButton,
                Qt.NoModifier,
                Qt.NoScrollPhase,
                False,
            )
            QApplication.sendEvent(widget, event)

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        size = panel.font_sizes['laptimes']
        size.setValue(20)
        spacing = panel.spacings['laptimes']
        style = panel.styles['laptimes']
        x = panel.places['laptimes']['x']
        slider = panel.tint_strengths['laptimes'].slider
        slider.setEnabled(True)
        slider.setValue(40)
        before = (size.value(), spacing.value(), style.currentIndex(), x.value(), slider.value())
        for widget in (size, size.lineEdit(), spacing, style, x, slider):
            turn(widget)
        self.assertEqual(
            (size.value(), spacing.value(), style.currentIndex(), x.value(), slider.value()), before
        )
        elsewhere = QSpinBox()  # not TurboHUD's window: as Qt has it
        self.addCleanup(elsewhere.close)
        elsewhere.setRange(0, 10)
        elsewhere.setValue(5)
        turn(elsewhere)
        self.assertNotEqual(elsewhere.value(), 5)

    def test_lines_boxes_for_sections_of_several_rows(self):
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS, is_text_section
        from turbohud.overlay.window import MovePanel

        class Native:
            def raise_window(self, window):
                return 'test'

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        several = {s.name for s in RACE_SECTIONS if is_text_section(s) and len(s.samples[0]) > 1}
        self.assertEqual(set(panel.spacings), several)
        self.assertIn('laptimes', several)
        got = []
        panel.spacing_changed.connect(lambda name, pct: got.append((name, pct)))
        panel.spacings['laptimes'].setValue(150)
        panel.set_spacing('laptimes', 2.0)  # shown: no request back
        self.assertEqual((got, panel.spacings['laptimes'].value()), ([('laptimes', 150)], 200))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class CockpitDialBoxTests(unittest.TestCase):
    """The Cockpit dial as large as its box allows, both ways, round and in the middle (asked for by a player: a
    larger box was empty room, a smaller one shrank the dial while the pedal bars kept to the box's edges); its
    pedals as arcs in its ring since 2026-12-12 (asked for by the user), no bars beside it."""

    @classmethod
    def setUpClass(cls):
        MovePanelPresetTests.setUpClass()

    def drawn(self, width, height):
        """(where the dial's box is in the window, its RingBox, the pedals given to its ring, the bars drawn
        beside it) drawn in a box this size."""
        from unittest import mock

        from turbohud.core.hud import RACE_SECTIONS, speed_section
        from turbohud.core.settings import Theme
        from turbohud.overlay import window as module

        class Native:
            def raise_window(self, window):
                return 'test'

        speed = next(s for s in RACE_SECTIONS if s.name == 'speed')
        window = module.SectionWindow(Native(), Theme(), speed_section(speed, True, True))
        self.addCleanup(window.close)
        window.hud_style = 'cockpit'
        window.set_locked(False)
        window.resize(width, height)
        got = {}

        def ring(painter, box, *args):
            got['ring'] = (painter.transform().dx(), painter.transform().dy(), box)
            got['pedals'] = args[4] if len(args) > 4 else None

        def bars(painter, drawn):
            got['bars'] = drawn

        with mock.patch.object(module, 'draw_ring_speed', ring), mock.patch.object(module, 'draw_bars', bars):
            window.grab()
        left, top, box = got['ring']
        return left, top, box, (got['pedals'], got.get('bars'))

    def test_the_dial_grows_and_shrinks_with_its_box(self):
        _left, _top, normal, _bars = self.drawn(160, 180)
        _left, _top, big, _bars = self.drawn(320, 360)
        _left, _top, small, _bars = self.drawn(80, 90)
        self.assertGreater(big.ring, 1.9 * normal.ring)
        self.assertGreater(big.gear_size, normal.gear_size)
        self.assertLess(small.ring, 0.6 * normal.ring)
        for (width, height), box in (((320, 360), big), ((80, 90), small)):
            self.assertLessEqual((box.width, box.height), (width, height))
            self.assertGreater(
                max(box.width / width, box.height / height), 0.93
            )  # it fills one way, to a pixel

    def test_round_and_in_the_middle_its_pedals_in_its_ring(self):
        from turbohud.overlay.window import PEDALS_SAMPLE

        for width, height in ((400, 180), (160, 400)):
            left, top, box, (pedals, bars) = self.drawn(width, height)
            self.assertAlmostEqual(left, (width - box.width) / 2, delta=1)
            self.assertAlmostEqual(top, (height - box.height) / 2, delta=1)
            self.assertEqual(pedals, PEDALS_SAMPLE)  # in move mode the sample, to the ring
            self.assertIsNone(bars)  # no bars at its sides
        from turbohud.core.hud import RACE_SECTIONS, ring_box, ring_size, speed_section

        speed = speed_section(next(s for s in RACE_SECTIONS if s.name == 'speed'), True)
        plain = ring_box(1.0, False)
        self.assertEqual(
            ring_size(speed, 1.0, None), (round(plain.width), round(plain.height))
        )  # no side room
        _left, _top, wide, _bars = self.drawn(400, 180)
        _left, _top, tall, _bars = self.drawn(160, 400)
        self.assertGreater(wide.ring, tall.ring)  # sized by the shorter way, not stretched


class PedalArcsTests(unittest.TestCase):
    """The Cockpit dial's pedals as arcs in its ring (asked for by the user on 2026-12-12, as in F1's graphics): the
    brake red up the left half, the throttle green up the right."""

    @classmethod
    def setUpClass(cls):
        MovePanelPresetTests.setUpClass()

    def drawn(self, pedals):
        from PySide6.QtCore import QRectF, Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.settings import Theme
        from turbohud.hud.painter import _theme_colours, draw_pedal_arcs

        image = QImage(200, 200, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        from PySide6.QtGui import QColor

        draw_pedal_arcs(
            painter, QRectF(0, 0, 200, 200), 15.0, pedals, _theme_colours(Theme()), QColor('white')
        )
        painter.end()
        return image

    @staticmethod
    def lit(image, left):
        """Whether the left (else the right) half has the brake's red (else the throttle's green)."""
        xs = range(100) if left else range(100, 200)
        for x in xs:
            for y in range(100, 200):
                colour = image.pixelColor(x, y)
                if colour.alpha() > 200 and (
                    (left and colour.red() > 200 and colour.green() < 140)
                    or (not left and colour.green() > 180 and colour.red() < 150)
                ):
                    return True
        return False

    def test_both_names_the_same_size(self):
        # Asked for by the user on 2026-12-12: THROTTLE was drawn smaller than BRAKE, each fitted on its own.
        from unittest import mock

        from turbohud.hud import painter

        sizes = set()
        real = painter.outlined_text

        def note(qp, x, y, text, size, *rest):
            sizes.add(size)
            return real(qp, x, y, text, size, *rest)

        with mock.patch.object(painter, 'outlined_text', note):
            self.drawn((0.5, 0.5))
        self.assertEqual(len(sizes), 1)

    def test_brake_left_throttle_right(self):
        both = self.drawn((0.8, 0.6))
        self.assertTrue(self.lit(both, left=True))
        self.assertTrue(self.lit(both, left=False))
        brake = self.drawn((0.0, 0.6))
        self.assertTrue(self.lit(brake, left=True))
        self.assertFalse(self.lit(brake, left=False))
        none = self.drawn((None, None))
        self.assertFalse(self.lit(none, left=True) or self.lit(none, left=False))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class SectionTipTests(unittest.TestCase):
    """Each section says in a line what it shows (asked for by the user on 2026-11-15)."""

    @classmethod
    def setUpClass(cls):
        MovePanelPresetTests.setUpClass()

    class Native:
        def raise_window(self, window):
            return 'test'

    def test_every_section_has_a_short_tip(self):
        from turbohud.core.hud import CLOCK_SECTIONS, RACE_SECTIONS

        for section in (*RACE_SECTIONS, *CLOCK_SECTIONS):
            with self.subTest(section=section.name):
                self.assertTrue(section.tip)
                self.assertLessEqual(len(section.tip), 130)  # a line, not a manual
                self.assertFalse(section.tip.endswith('.'))

    def test_the_panel_shows_it_on_each_name(self):
        from PySide6.QtWidgets import QCheckBox
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(self.Native(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        for section in RACE_SECTIONS:
            with self.subTest(section=section.name):
                self.assertEqual(panel.names[section.name].toolTip(), section.tip)
                self.assertIsInstance(panel.boxes[section.name], QCheckBox)

    def test_a_section_box_names_itself_and_says_what_it_shows(self):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        for name in ('laptimes', 'radar'):  # text, and a drawing
            section = next(s for s in RACE_SECTIONS if s.name == name)
            window = SectionWindow(self.Native(), Theme(), section)
            self.addCleanup(window.close)
            self.assertEqual(window.toolTip(), f'{section.label}: {section.tip}')

    def test_the_clearer_names(self):
        from turbohud.core.hud import CLOCK_SECTIONS, RACE_SECTIONS

        labels = {s.name: s.label for s in (*RACE_SECTIONS, *CLOCK_SECTIONS)}
        self.assertEqual(labels['laptimes'], 'Standings')
        self.assertEqual(labels['players'], 'Nearby cars')
        self.assertEqual(labels['times'], 'My laps')


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class CompassDrawingTests(unittest.TestCase):
    """The compass's dial (asked for by the user on 2026-11-20): a red needle, blue with the option."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        # Offscreen finds no fonts on Windows without this: a part of the tests starting here crashed in the
        # glyphs of ComposedTextTests (2026-12-10).
        if sys.platform == 'win32':
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self):
        from turbohud.core.hud import EVERY_RACE_SECTION
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        # Built, though not offered yet (hud.HIDDEN_SECTIONS): from every section.
        window = SectionWindow(Native(), Theme(), next(s for s in EVERY_RACE_SECTION if s.name == 'compass'))
        self.addCleanup(window.close)
        window.resize(150, 176)
        window.set_locked(True)
        return window

    def needle(self, window, heading=0):
        """The colour just above the dial's middle: the needle's."""
        from turbohud.core.hud import compass_layout
        from turbohud.core.race import CompassView

        window.show_content(CompassView(heading))
        image = window.grab().toImage()
        layout = compass_layout(window.width(), window.height())
        x, y = layout.centre
        return image.pixelColor(round(x), round(y - layout.radius * 0.1))  # on the needle, over the line

    def test_the_needle_is_red(self):
        colour = self.needle(self.window())
        self.assertGreater(colour.red(), 150)
        self.assertGreater(colour.red(), colour.green() + 100)

    def test_colour_blind_the_needle_is_blue(self):
        window = self.window()
        window.compass_colourblind = True
        colour = self.needle(window)
        self.assertGreater(colour.blue(), 150)
        self.assertGreater(colour.blue(), colour.red() + 60)

    def test_the_needle_stays_up_as_the_dial_turns(self):
        window = self.window()
        self.assertEqual(self.needle(window, 0).rgb(), self.needle(window, 135).rgb())

    def sun_pixels(self, window):
        """How many pixels of the readout's strip are the small sun's yellow."""
        from turbohud.core.hud import compass_layout

        image = window.grab().toImage()
        strip = round(compass_layout(window.width(), window.height()).text_baseline) + 2
        return sum(
            1
            for x in range(window.width())
            for y in range(strip)
            if (c := image.pixelColor(x, y)).alpha() > 200
            and c.red() > 200
            and c.green() > 150
            and c.blue() < 120
        )

    def test_a_small_sun_by_the_readout_while_north_is_from_the_sun(self):
        from turbohud.core.race import CompassView

        window = self.window()
        window.resize(220, 260)
        window.show_content(CompassView(8, sun=True))
        self.assertGreater(self.sun_pixels(window), 5)
        window.show_content(CompassView(8))  # up on the map: none
        self.assertEqual(self.sun_pixels(window), 0)

    def test_move_modes_sample_shows_the_option(self):
        window = self.window()
        window.resize(220, 260)
        window.set_locked(False)
        self.assertGreater(self.sun_pixels(window), 5)
        window.compass_sun = False
        window.update()
        self.assertEqual(self.sun_pixels(window), 0)

    def test_nothing_without_a_heading_and_a_sample_in_move_mode(self):
        window = self.window()
        window.show_content([])
        blank = window.grab().toImage()
        self.assertFalse(
            any(blank.pixelColor(x, y).alpha() for x in range(0, 150, 5) for y in range(0, 176, 5))
        )
        window.set_locked(False)
        sample = window.grab().toImage()
        self.assertTrue(
            any(sample.pixelColor(x, y).alpha() for x in range(0, 150, 5) for y in range(0, 176, 5))
        )


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class BroadcastStyle2DrawingTests(unittest.TestCase):
    """Broadcast Pro's shapes (asked for by the user on 2026-12-10): cut corners, slanted ends, the lower bar's
    modules and its penalty box, as vector paths that scale with the box."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    @staticmethod
    def blank(width, height):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage

        image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        return image

    def test_cut_corners_and_slanted_ends(self):
        from PySide6.QtCore import QPointF, QRectF

        from turbohud.hud.painter import angular_path, banner_slant, rail_path, slanted_path

        cut = angular_path(QRectF(0, 0, 100, 40), 8)  # a parallelogram leaning as a forward slash
        self.assertFalse(cut.contains(QPointF(1, 1)))  # its top left cut
        self.assertFalse(cut.contains(QPointF(99, 39)))  # its bottom right cut
        self.assertTrue(cut.contains(QPointF(99, 1)))  # the others there
        self.assertTrue(cut.contains(QPointF(1, 39)))
        rail = rail_path(QRectF(0, 0, 100, 40), 8, 3)
        self.assertTrue(rail.contains(QPointF(9, 1)))  # the rail leans with the left edge
        self.assertTrue(rail.contains(QPointF(1, 38)))
        self.assertFalse(rail.contains(QPointF(1, 1)))
        self.assertEqual(angular_path(QRectF(0, 0, 100, 6), 8).boundingRect().height(), 6)  # never past half
        slab = slanted_path(0, 0, 100, 40, 10)
        self.assertTrue(slab.contains(QPointF(98, 2)))  # its top right
        self.assertFalse(slab.contains(QPointF(98, 38)))  # its bottom right leans away
        self.assertTrue(slab.contains(QPointF(1, 38)))  # its left end straight
        self.assertLessEqual(banner_slant(40, 14), 14 * 0.9)  # within the text's margin
        self.assertGreater(banner_slant(80, 28), banner_slant(40, 14))  # it scales with the box

    def test_the_lower_bar_in_modules(self):
        from PySide6.QtGui import QPainter

        from turbohud.core.hud import Row, bar_box, speed_parts
        from turbohud.core.settings import Theme
        from turbohud.core.styles import CHARCOAL
        from turbohud.hud.painter import draw_bar, text_width

        rows = [
            Row('123', 'big', tail=' km/h'),
            Row('1:02.3', 'big', slot='0:00.000'),
            Row('+0.42', 'big', slot='+00.00'),
        ]
        box = bar_box(rows, 1.0, text_width)
        looks = {}
        for modules in (False, True):
            image = self.blank(round(box.width), round(box.height))
            painter = QPainter(image)
            draw_bar(painter, box, speed_parts(rows), Theme(), '#e10620', None, (0.5, 0.2), modules=modules)
            painter.end()
            looks[modules] = image
        first = box.columns[0]
        spot = looks[True].pixelColor(round(first.left + 1), round(box.label_baseline + 2))
        self.assertEqual((spot.red(), spot.green(), spot.blue()), CHARCOAL[:3])  # behind its column
        self.assertEqual(
            looks[False].pixelColor(round(first.left + 1), round(box.label_baseline + 2)).alpha(), 0
        )

    def test_the_penalty_box_cut_and_its_block_slanted(self):
        from PySide6.QtGui import QPainter

        from turbohud.core.hud import BROADCAST2_PENALTY, BROADCAST_PENALTY, Row, penalty_box
        from turbohud.core.settings import Theme
        from turbohud.core.styles import STYLES
        from turbohud.hud.painter import draw_penalty, styled, text_width

        rows = [Row('SHORTCUT  2.3 s', 'title', level=(0.5, '#ff8c1a'))]
        images = {}
        for layout, style in ((BROADCAST_PENALTY, 'broadcast'), (BROADCAST2_PENALTY, 'broadcast2')):
            box = penalty_box(rows, 1.0, text_width, layout)
            width, height = round(box.width), round(box.height)
            image = self.blank(width, height)
            painter = QPainter(image)
            with styled(STYLES[style]):
                draw_penalty(
                    painter,
                    box,
                    rows,
                    width,
                    height,
                    Theme(),
                    '#ff8c1a',
                    True,
                    angular=layout == BROADCAST2_PENALTY,
                )
            painter.end()
            images[style] = (image, box)
        angular, box = images['broadcast2']
        self.assertEqual(
            angular.pixelColor(angular.width() - 1, angular.height() - 1).alpha(), 0
        )  # bottom right cut

        top = angular.pixelColor(round(box.lead + 1), 1)
        self.assertGreater(top.red(), 200)  # the orange block reaches past PENALTY at its top ...
        bottom = angular.pixelColor(round(box.lead + 1), round(box.height) - box.bar - 2)
        self.assertLess(bottom.red(), 100)  # ... but not at its foot: slanted
        plain, _box = images['broadcast']
        self.assertGreater(plain.pixelColor(round(box.lead + 1), round(box.height) - box.bar - 2).alpha(), 0)
