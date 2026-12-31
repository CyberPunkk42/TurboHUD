"""The player's own images: their files, what is kept of them, their drawing, their order and their page in the menu."""

import importlib.util
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import simple
from turbohud.core.hud import (
    IMAGE_NAMES,
    IMAGE_SECTIONS,
    IMAGES_HEADING,
    RACE_SECTIONS,
    off_where_left_out,
    panel_categories,
)
from turbohud.core.pictures import (
    NONE,
    Picture,
    add_image_file,
    back_in_place,
    file_name,
    first_box,
    image_names,
    picture_data,
    picture_value,
    ready_images_folder,
    title_of,
    used_in,
    without_images,
)
from turbohud.core.settings import SectionPlace, Settings, current_preset, load_settings, save_settings

OWN = Picture('logo.png', True, 40, False)
SCREEN = (0, 0, 1920, 1080)


class KeptTests(unittest.TestCase):
    def test_only_the_name_of_a_png_is_kept_never_a_path(self):
        self.assertEqual(file_name('My Logo.PNG'), 'My Logo.PNG')
        for bad in (
            '',
            None,
            3,
            'a.jpg',
            '../a.png',
            'x/a.png',
            'C:a.png',
            'x\\a.png',
            'a\0.png',
            'a' * 300 + '.png',
        ):
            self.assertEqual(file_name(bad), '')

    def test_a_file_gives_it_back(self):
        self.assertEqual(picture_value(picture_data(OWN)), OWN)
        for data in (None, [], {}, {'file': '../a.png'}, picture_data(NONE)):
            self.assertIsNone(picture_value(data))
        self.assertEqual(
            picture_value({'file': 'a.png', 'opacity': 0, 'behind': 1}), Picture('a.png', opacity=5)
        )
        self.assertEqual(picture_value({'file': 'a.png', 'opacity': 'x'}), Picture('a.png'))

    def test_each_layout_has_its_own(self):
        from turbohud.core.presets import preset_data, read_preset

        place = SectionPlace(10, 20, 96, 96, picture=OWN)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            save_settings(path, Settings(sections={'image1': place}, presets={1: {'image1': place}}))
            found = load_settings(path)
            self.assertEqual(found.sections['image1'].picture, OWN)
            self.assertEqual(found.presets[1]['image1'].picture, OWN)
        _size, places = read_preset(preset_data({'image1': place}, (1920, 1080), 20))
        self.assertEqual(places['image1'].picture, OWN)
        now = {'image1': replace(place, picture=replace(OWN, opacity=90))}
        self.assertEqual(current_preset(now, {1: {'image1': place}}, [SCREEN], 1), (1, True))

    def test_a_layout_from_before_hides_them(self):
        now = {'lap': SectionPlace(1, 2, 300, 40), 'image1': SectionPlace(10, 20, 96, 96, picture=OWN)}
        found = off_where_left_out({'lap': now['lap']}, now)
        self.assertFalse(found['image1'].visible)

    def test_they_are_beside_the_sections_not_among_them(self):
        self.assertEqual(len(IMAGE_SECTIONS), 8)
        self.assertFalse({section.name for section in RACE_SECTIONS} & set(IMAGE_NAMES))
        heading, listed = panel_categories(RACE_SECTIONS + IMAGE_SECTIONS)[-1]
        self.assertEqual((heading, listed), (IMAGES_HEADING, list(IMAGE_SECTIONS)))

    def test_the_simple_menu_moves_nothing_for_them(self):
        places = {'image1': SectionPlace(0, 0, 900, 900), 'lap': SectionPlace(10, 10, 300, 40)}
        self.assertEqual(simple.parted(places, set(), [SCREEN]), (places, set()))

    def test_where_one_goes_first(self):
        self.assertEqual(first_box((100, 60), SCREEN), (910, 510, 100, 60))
        self.assertEqual(first_box((4000, 2000), SCREEN), (480, 300, 960, 480))
        self.assertEqual(first_box((2, 2), SCREEN)[2:], (20, 20))

    def test_its_name(self):
        self.assertEqual((title_of(OWN, 'Image 1'), title_of(NONE, 'Image 1')), ('logo', 'Image 1'))

    def test_the_order_of_the_windows(self):
        self.assertTrue(back_in_place(['lap', 'fuel', 'b', 'a'], ['a', 'b']))
        self.assertFalse(back_in_place(['lap', 'a', 'fuel'], ['a']))
        self.assertTrue(back_in_place(['lap'], []))


class DeletedTests(unittest.TestCase):
    """Delete images… (asked for by the user on 2026-12-31)."""

    def layout(self, **files):
        return {
            'speed': SectionPlace(0, 0, 200, 100),
            **{
                name: SectionPlace(5, 5, 50, 50, group='A', picture=Picture(file))
                for name, file in files.items()
            },
        }

    def test_which_layouts_show_each(self):
        race, soccer = self.layout(image1='logo.png', image2='logo.png'), self.layout(image1='grid.png')
        used = used_in([('Race', race), ('Soccer', soccer), ('Style', race), ('Style', soccer)])
        self.assertEqual(used, {'logo.png': ['Race', 'Style'], 'grid.png': ['Soccer', 'Style']})

    def test_taken_out_of_a_layout_and_nothing_else_changed(self):
        before = self.layout(image1='logo.png', image2='grid.png')
        after = without_images(before, {'logo.png'})
        self.assertEqual((after['speed'], after['image2']), (before['speed'], before['image2']))
        self.assertEqual(
            (after['image1'].picture, after['image1'].visible, after['image1'].group), (None, False, '')
        )


class FolderTests(unittest.TestCase):
    def test_a_file_is_copied_in_and_none_replaced(self):
        with tempfile.TemporaryDirectory() as folder:
            source, images = Path(folder) / 'logo.png', ready_images_folder(Path(folder) / 'images')
            self.assertTrue((images / 'README.txt').exists())
            source.write_bytes(b'one')
            self.assertEqual(add_image_file(source, images), images / 'logo.png')
            self.assertEqual(add_image_file(source, images), images / 'logo.png')  # the same one
            source.write_bytes(b'two')
            self.assertEqual(add_image_file(source, images).name, 'logo (2).png')
            other = Path(folder) / 'a.txt'
            other.write_bytes(b'x')
            self.assertIsNone(add_image_file(other, images))
            self.assertEqual(image_names(images), ['logo (2).png', 'logo.png'])
        self.assertEqual((image_names(images), image_names(None)), ([], []))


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

    def setUp(self):
        from PySide6.QtGui import QColor, QImage

        from turbohud.hud import pictures

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for name, colour, size in (('wide.png', '#ff0000', (80, 40)), ('blue.png', '#0000ff', (50, 50))):
            image = QImage(*size, QImage.Format_ARGB32)
            image.fill(QColor(colour))
            image.save(str(self.folder / name))
        pictures.set_images_folder(self.folder)
        self.addCleanup(pictures.set_images_folder, None)
        self.pictures = pictures

    def window(self, picture, section=IMAGE_SECTIONS[0], box=(0, 0, 100, 100), rows=True, locked=True):
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.deleteLater)
        window.setGeometry(*box)
        window.picture = picture
        window.set_locked(locked)
        window.show_content(rows)
        return window

    def picture_of(self, window):
        from PySide6.QtGui import QImage, QPainter

        image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        window.draw(painter)
        painter.end()
        return image

    def inked(self, window):
        image = self.picture_of(window)  # kept: its bytes go with it
        return any(bytes(image.constBits()))

    def test_its_shape_kept_or_stretched_and_its_opacity(self):
        kept = self.picture_of(self.window(Picture('wide.png')))
        self.assertEqual(kept.pixelColor(50, 50).name(), '#ff0000')
        self.assertEqual((kept.pixelColor(50, 10).alpha(), kept.pixelColor(50, 40).alpha()), (0, 255))
        whole = self.picture_of(self.window(Picture('wide.png', keep_shape=False)))
        self.assertEqual(whole.pixelColor(50, 5).alpha(), 255)
        half = self.picture_of(self.window(Picture('wide.png', opacity=50)))
        self.assertAlmostEqual(half.pixelColor(50, 50).alpha(), 128, delta=2)

    def test_it_shows_in_an_event_and_in_move_mode(self):
        self.assertEqual(
            self.picture_of(self.window(Picture('blue.png'), rows=[])).pixelColor(50, 50).alpha(), 0
        )
        placing = self.window(Picture('blue.png'), rows=[], locked=False)
        self.assertEqual(self.picture_of(placing).pixelColor(50, 50).name(), '#0000ff')

    def test_a_missing_file_is_nothing_locked_and_said_in_move_mode(self):
        gone = Picture('gone.png')
        self.assertFalse(self.inked(self.window(gone)))
        self.assertTrue(self.inked(self.window(gone, locked=False)))
        self.assertFalse(self.inked(self.window(NONE, locked=False)))  # a free one
        (self.folder / 'broken.png').write_bytes(b'no image')
        self.assertIsNone(self.pictures.read_image('broken.png'))
        self.assertIsNone(self.pictures.image_size(self.folder / 'broken.png'))
        self.assertEqual(self.pictures.image_size(self.folder / 'wide.png'), (80, 40))

    def test_a_large_file_is_read_smaller(self):
        with mock.patch.object(self.pictures, 'LARGEST', 40):
            _stamp, image = self.pictures.read_image('wide.png')
        self.assertEqual((image.width(), image.height()), (40, 20))

    def test_the_canvas_draws_them_behind_and_in_front(self):
        from PySide6.QtGui import QImage

        from turbohud.overlay.window import HudCanvas

        crosshair = next(section for section in RACE_SECTIONS if section.name == 'crosshair')
        from turbohud.core.crosshair import Crosshair, CrosshairView

        for behind, colour in ((True, '#ffffff'), (False, '#0000ff')):
            image = self.window(Picture('blue.png', behind=behind))
            section = self.window(NONE, crosshair, rows=CrosshairView())
            section.crosshair = Crosshair('dot')
            canvas = HudCanvas(
                Native(), (0, 0, 100, 100), [image, section] if not behind else [section, image]
            )
            self.addCleanup(canvas.deleteLater)
            for window in (image, section):
                window.wanted = True
            shown = QImage(100, 100, QImage.Format_ARGB32_Premultiplied)
            shown.fill(0)
            canvas.render(shown)
            with self.subTest(behind=behind):
                self.assertEqual(shown.pixelColor(50, 50).name(), colour)
                self.assertEqual(shown.pixelColor(10, 10).name(), '#0000ff')

    def test_the_window_to_delete_them(self):
        from turbohud.overlay.dialogs import DeleteImagesWindow

        names = ['blue.png', 'gone.png', 'R&D.png', 'wide.png']
        read = self.pictures.read_image
        window = DeleteImagesWindow(
            names, {'wide.png': ['Race', 'Soccer']}, lambda n: (read(n) or (0, None))[1]
        )
        self.addCleanup(window.deleteLater)
        self.assertEqual((window.chosen(), window.delete_button.isEnabled()), ([], False))
        self.assertEqual(window.ticks['wide.png'].text(), 'wide.png\nUsed in: Race, Soccer')
        self.assertEqual(window.ticks['R&D.png'].text(), 'R&&D.png\nNot used in any layout')
        self.assertFalse(window.ticks['blue.png'].icon().isNull())
        self.assertTrue(window.ticks['gone.png'].icon().isNull())  # not readable: its name alone
        window.unused_button.click()
        self.assertEqual(window.chosen(), ['blue.png', 'gone.png', 'R&D.png'])
        self.assertEqual((window.delete_button.text(), window.delete_button.isEnabled()), ('Delete 3', True))

    def test_the_images_page(self):
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(Native(), RACE_SECTIONS + IMAGE_SECTIONS, True)
        self.addCleanup(panel.deleteLater)
        self.addCleanup(panel.close)
        said, wanted = [], []
        panel.picture_changed.connect(lambda *change: said.append(change))
        panel.image_wanted.connect(lambda: wanted.append(True))
        panel.show_page('images')
        self.assertEqual((panel.current_page(), panel.picked_section()), ('images', None))
        self.assertTrue(all(panel.names[name].isHidden() for name in IMAGE_NAMES))
        self.assertFalse(any('Image 1' == entry.text for entry in panel.entries()))
        panel.images_rows[0].click()
        self.assertEqual(wanted, [True])
        self.assertFalse(panel.from_folder.isEnabled())
        from_folder = []
        panel.image_file_wanted.connect(from_folder.append)
        panel.set_image_files(['blue.png', 'logo.png'])
        # With no image in the layout yet: a file put into the folder by hand was nowhere (2026-12-31).
        self.assertTrue(panel.from_folder.isEnabled() and not panel.from_folder.isHidden())
        self.assertEqual([panel.from_folder.itemData(i) for i in (1, 2)], ['blue.png', 'logo.png'])
        for index in (0, 2):
            panel.from_folder.setCurrentIndex(index)
            panel.from_folder.activated.emit(index)
        self.assertEqual((from_folder, panel.from_folder.currentIndex()), (['logo.png'], 0))
        panel.set_picture('image2', OWN, 'Image 2')
        self.assertEqual([name for name in IMAGE_NAMES if not panel.names[name].isHidden()], ['image2'])
        self.assertEqual((panel.picked_section(), panel.names['image2'].text()), ('image2', 'logo'))
        self.assertEqual(panel.titles['image2'].text(), 'logo')
        card = panel.picture_cards['image2']
        self.assertEqual((card.file.currentText(), card.opacity.value(), said), ('logo.png', 40, []))
        card.file.setCurrentIndex(card.file.findData('blue.png'))
        card.where.setCurrentIndex(0)
        card.opacity.setValue(70)
        card.shape.setChecked(True)
        card.remove.click()
        self.assertEqual(said[-2:], [('image2', Picture('blue.png', opacity=70)), ('image2', NONE)])
        self.assertEqual(len(said), 5)
        panel.set_picture('image2', Picture('gone.png'), 'Image 2')
        self.assertEqual(card.file.currentText(), 'gone.png (missing)')
        panel.set_picture('image2', NONE, 'Image 2')
        self.assertIsNone(panel.picked_section())
        panel.show_page('arena')
        self.assertEqual((panel.current_page(), panel.event_side), ('arena', 'arena'))
        self.assertTrue(all(row.isHidden() for row in panel.images_rows))
        panel.show_page('images')
        self.assertEqual(panel.event_side, 'arena')  # the Standings of the page before stay on the screen


if __name__ == '__main__':
    unittest.main()
