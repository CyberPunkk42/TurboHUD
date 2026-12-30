"""A layout file with the player's images and fonts in it: packed, checked as it comes in, and never over a file of theirs."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import packed, presets
from turbohud.core.pictures import Picture
from turbohud.core.settings import SectionPlace

PNG = packed.PNG_START + b'a picture'
FONT = b'OTTO' + b'a font'


class PackedTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.path = self.folder / 'layout.json'
        self.places = {
            'image1': SectionPlace(1, 2, 90, 90, picture=Picture('logo.png', True)),
            'lap': SectionPlace(1, 2, 300, 40, family='Alpha'),
            'fuel': SectionPlace(1, 60, 300, 40),
        }

    def write(self, files):
        self.path.write_text(json.dumps({'format': presets.FORMAT, 'files': files}))
        return packed.unpacked(self.path)

    def test_what_a_layout_uses(self):
        self.assertEqual(packed.images_of(self.places), ['logo.png'])
        self.assertEqual(packed.families_of(self.places, 'Beta'), ['Alpha', 'Beta'])
        self.assertEqual(packed.families_of(self.places), ['Alpha'])  # '': the system's

    def test_there_and_back_in_a_layout_file(self):
        (self.folder / 'logo.png').write_bytes(PNG)
        (self.folder / 'Alpha.otf').write_bytes(FONT)
        files = packed.packed([self.folder / 'logo.png'], [self.folder / 'Alpha.otf'])
        presets.save_file(self.path, self.places, (1920, 1080), 20, files=files)
        self.assertEqual(packed.unpacked(self.path), ({'logo.png': PNG}, {'Alpha.otf': FONT}))
        size, places = presets.load_file(self.path)  # and still a layout, also for a TurboHUD from before
        self.assertEqual((size, places['image1'].picture), ((1920, 1080), Picture('logo.png', True)))
        presets.save_file(self.path, self.places, (1920, 1080), 20, files=packed.packed([], []))
        self.assertNotIn('files', json.loads(self.path.read_text()))
        self.assertEqual(packed.unpacked(self.path), ({}, {}))

    def test_what_is_not_an_image_or_a_font_stays_out(self):
        import base64

        def text(content):
            return base64.b64encode(content).decode()

        images = {
            '../logo.png': text(PNG),
            'C:\\logo.png': text(PNG),
            'logo.exe': text(PNG),
            'a.png': text(b'MZ no image'),
            'b.png': 'not base64!',
            'c.png': 7,
            'good.png': text(PNG),
        }
        fonts = {'/etc/a.ttf': text(FONT), 'a.ttf': text(PNG), 'b.sh': text(FONT), 'good.ttf': text(FONT)}
        self.assertEqual(
            self.write({'images': images, 'fonts': fonts}), ({'good.png': PNG}, {'good.ttf': FONT})
        )
        for broken in (None, [], {'images': [], 'fonts': 'x'}):
            self.assertEqual(self.write(broken), ({}, {}))
        self.path.write_text('no json')
        self.assertEqual(packed.unpacked(self.path), ({}, {}))
        self.assertEqual(packed.unpacked(self.folder / 'none.json'), ({}, {}))

    def test_no_file_of_the_players_is_replaced(self):
        (self.folder / 'logo.png').write_bytes(b'mine')
        (self.folder / 'same.png').write_bytes(PNG)
        names, failed = packed.put_in({'logo.png': PNG, 'same.png': PNG, 'new.png': PNG}, self.folder)
        self.assertEqual(names, {'logo.png': 'logo (2).png', 'same.png': 'same.png', 'new.png': 'new.png'})
        self.assertEqual((failed, (self.folder / 'logo.png').read_bytes()), ([], b'mine'))
        self.assertEqual(
            packed.put_in({'logo.png': PNG}, self.folder)[0], {'logo.png': 'logo (2).png'}
        )  # again
        places = packed.with_images(self.places, names)
        self.assertEqual(places['image1'].picture, Picture('logo (2).png', True))
        self.assertEqual(places['lap'], self.places['lap'])
        self.assertEqual(packed.put_in({'x.png': PNG}, self.folder / 'gone'), ({}, ['x.png']))
        self.assertEqual(packed.put_in({'x.png': PNG}, None), ({}, ['x.png']))

    def test_sizes_in_words(self):
        self.assertEqual([packed.in_words(n) for n in (10, 348160, 2516582)], ['1 KB', '340 KB', '2.4 MB'])


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class AskingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_the_fonts_are_never_ticked_at_first(self):
        from turbohud.overlay.dialogs import PackWindow

        window = PackWindow('logo.png (2 KB)', 'Alpha.otf (90 KB)')
        self.addCleanup(window.deleteLater)
        self.assertEqual(window.chosen(), (True, False))
        window.fonts.setChecked(True)
        self.assertEqual(window.chosen(), (True, True))
        only = PackWindow('', 'Alpha.otf (90 KB)')
        self.addCleanup(only.deleteLater)
        self.assertEqual((only.images, only.chosen()), (None, (False, False)))

    def test_every_file_of_a_family_is_found(self):
        from unittest import mock

        from turbohud.hud import painter

        with tempfile.TemporaryDirectory() as folder:
            names = ('Alpha-Bold.otf', 'Alpha.otf', 'Beta.otf')
            loaded = {}
            for name in names:
                (Path(folder) / name).write_bytes(FONT)
                loaded[str(Path(folder) / name)] = (name.split('-')[0].split('.')[0],)
            loaded[str(Path(folder) / 'gone.otf')] = ('Alpha',)
            loaded['/elsewhere/Alpha.otf'] = ('Alpha',)
            with mock.patch.object(painter, '_loaded', loaded):
                found = painter.files_of(['Alpha'], folder)
        self.assertEqual([path.name for path in found], ['Alpha-Bold.otf', 'Alpha.otf'])


if __name__ == '__main__':
    unittest.main()
