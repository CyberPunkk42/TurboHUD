"""TSU's cars from above (turbohud.tsu.gamecars), from a made-up game: a box with wheels in Unity's layout."""

import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_gameflags import aligned_text, serialized_file

from turbohud.core import race
from turbohud.tsu import gamecars

EXTERNAL = b'\0' + b'\0' * 16 + struct.pack('<i', 0) + b'resources.assets\0'
HERE = (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)


def array(data=b'', items=None):
    out = struct.pack('<i', len(data) if items is None else items) + data
    return out + b'\0' * (-len(out) % 4)


def mesh_bytes(name, vertices, triangles, stream=None, compressed=0):
    """A Mesh's bytes; `stream`: (offset, size, file) of its vertices outside."""
    indices = [i for triangle in triangles for i in triangle]
    out = aligned_text(name)
    out += struct.pack('<i', 1) + struct.pack(
        '<IIiIII6f', 0, len(indices), 0, 0, 0, len(vertices), *[0.0] * 6
    )
    out += array() * 4 + array() * 2 + struct.pack('<I', 0) + array() * 2
    out += struct.pack('<4B', compressed, 1, 1, 1)
    out += struct.pack('<i', 0) + array(struct.pack(f'<{len(indices)}H', *indices))
    out += struct.pack('<I', len(vertices)) + struct.pack('<i', 1) + struct.pack('<4B', 0, 0, 0, 3)
    out += array(b'' if stream else b''.join(struct.pack('<3f', *v) for v in vertices))
    for floats in (True, True, True, True, False, False, False, True, False, False):
        out += struct.pack('<I', 0) + (struct.pack('<2f', 0, 0) if floats else b'') + array() + b'\0' * 4
    out += struct.pack('<I', 0) + struct.pack('<6f', *[0.0] * 6) + struct.pack('<i', 0)
    out += array() * 2 + struct.pack('<2f', 0, 0)
    offset, size, file = stream or (0, 0, '')
    return out + struct.pack('<QI', offset, size) + aligned_text(file)


def flat(left, back, right, nose, height):
    """A level rectangle seen from above: (vertices, triangles)."""
    corners = [(left, height, back), (left, height, nose), (right, height, nose), (right, height, back)]
    return corners, [(0, 1, 2), (0, 2, 3)]


class Prefab:
    """Objects of a made-up resources.assets; path ids count from 1."""

    def __init__(self):
        self.objects = []

    def add(self, class_id, data):
        self.objects.append((class_id, data))
        return len(self.objects)

    def node(self, name, mesh=None, children=(), placed=HERE):
        """A GameObject with its Transform and, with `mesh`, its MeshFilter: (game object, transform)."""
        game_object = len(self.objects) + 1
        transform = struct.pack('<iq', 0, game_object)
        transform += struct.pack('<4f3f3f', *placed[0], *placed[1], *placed[2])
        transform += struct.pack('<i', len(children)) + b''.join(
            struct.pack('<iq', 0, child) for _object, child in children
        )
        parts = [game_object + 1] + ([game_object + 2] if mesh else [])
        data = struct.pack('<i', len(parts)) + b''.join(struct.pack('<iq', 0, part) for part in parts)
        self.add(1, data + struct.pack('<I', 0) + aligned_text(name) + struct.pack('<H?', 0, True))
        self.add(4, transform + struct.pack('<iq', 0, 0))
        if mesh:
            self.add(33, struct.pack('<iqiq', 0, game_object, 0, mesh))
        return game_object, game_object + 1


def game(folder, unity='2021.3.27f1', names=('SportCar20',)):
    """A fake TSU_Data whose cars are 2 wide and 4 long: paint, a window on top, a light's glow over it all."""
    folder.mkdir(parents=True, exist_ok=True)
    made = Prefab()
    paint, window, glow = flat(-1, -2, 1, 2, 1), flat(-1, -1, 1, 1, 0), flat(-9, -9, 9, 9, 5)
    streamed = b''.join(struct.pack('<3f', *v) for v in paint[0])
    (folder / 'resources.assets.resS').write_bytes(b'xxxx' + streamed)
    stream = (4, len(streamed), 'archive:/x/resources.assets.resS')
    meshes = [
        made.add(43, mesh_bytes('Paint', *paint, stream=stream)),
        made.add(43, mesh_bytes('Window', *window)),
        made.add(43, mesh_bytes('Glow', *glow)),
    ]
    raised = (HERE[0], (0.0, 2.0, 0.0), (0.5, 1.0, 1.0))  # over the paint, half as wide
    root = made.node(
        'Car',
        children=(
            made.node('Car_Paint_LOD1', meshes[0]),
            made.node('Car_Paint_LOD0', meshes[2]),  # another level of detail
            made.node('Car_Window_LOD1', meshes[1], placed=raised),
            made.node('Car_BrakeGlow_LOD1', meshes[2]),
            made.node('Car_Body_col', meshes[2]),
        ),
    )[0]
    (folder / 'resources.assets').write_bytes(serialized_file(made.objects, unity))
    entries = [(f'vehicles/{name.lower()}', root) for name in names] + [('levels/x', 3)]
    manager = struct.pack('<i', len(entries))
    manager += b''.join(aligned_text(path) + struct.pack('<iq', 1, path_id) for path, path_id in entries)
    (folder / 'globalgamemanagers').write_bytes(
        serialized_file([(147, manager)], unity, externals=[EXTERNAL])
    )
    return folder


class CarTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.temp))

    def picture(self, body=0):
        from PySide6.QtGui import QImage

        return QImage(str(self.temp / 'settings' / gamecars.CARS_FOLDER / f'{body}.png'))

    def test_a_body_for_each_number_tsu_has(self):
        self.assertEqual(len(gamecars.BODIES), race.VEHICLE_BODIES)
        self.assertEqual(len(set(gamecars.BODIES)), race.VEHICLE_BODIES)
        self.assertEqual(gamecars.BODIES[17], 'ModernHypercar')  # seen in a race

    def test_drawn_from_above_from_the_game_and_kept(self):
        data = game(self.temp / 'TSU_Data')
        folder = gamecars.prepare_cars(self.temp / 'settings', data)
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ['0.png', gamecars.STAMP_FILE])
        image = self.picture()
        self.assertEqual((image.width(), image.height()), (gamecars.CAR_HEIGHT // 2, gamecars.CAR_HEIGHT))
        middle, nose = image.pixelColor(110, 220), image.pixelColor(110, 20)
        side = image.pixelColor(10, 220)  # beside the window, half as wide as the car
        self.assertEqual((middle.alpha(), nose.alpha()), (255, 255))
        self.assertLess(middle.red(), 60)
        self.assertGreater(nose.red(), 150)
        self.assertEqual(side, nose)
        # Kept: not drawn again until the game's files change.
        (folder / '0.png').unlink()
        self.assertEqual(gamecars.prepare_cars(self.temp / 'settings', data), folder)
        self.assertFalse((folder / '0.png').exists())
        stamp = json.loads((folder / gamecars.STAMP_FILE).read_text())
        (folder / gamecars.STAMP_FILE).write_text(json.dumps({**stamp, 'drawing': 0}))
        gamecars.prepare_cars(self.temp / 'settings', data)
        self.assertTrue((folder / '0.png').exists())

    def test_no_game_another_unity_or_no_cars(self):
        settings = self.temp / 'settings'
        self.assertIsNone(gamecars.prepare_cars(settings, self.temp / 'nowhere'))
        self.assertIsNone(gamecars.prepare_cars(settings, game(self.temp / 'new', unity='2022.3.1f1')))
        self.assertIsNone(gamecars.prepare_cars(settings, game(self.temp / 'other', names=('Boat',))))

    def test_a_compressed_mesh_is_not_read(self):
        data = gamecars._Bytes(mesh_bytes('x', *flat(0, 0, 1, 1, 0), compressed=1))
        with self.assertRaises(gamecars.Unsupported):
            gamecars.read_mesh(data, self.temp)

    def test_turned_and_moved_as_the_prefab_says(self):
        half = 0.5**0.5
        turned = ((0.0, half, 0.0, half), (10.0, 0.0, 0.0), (2.0, 1.0, 1.0))  # a quarter turn to the right
        x, y, z = gamecars.in_place((1.0, 3.0, 0.0), [turned])
        self.assertAlmostEqual(x, 10.0)
        self.assertAlmostEqual(y, 3.0)
        self.assertAlmostEqual(z, -2.0)


class SectionTests(unittest.TestCase):
    """The car in the Pit stop section's window."""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from PySide6.QtGui import QColor, QImage

        from turbohud.hud import painter

        self.temp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: shutil.rmtree(self.temp))
        picture = QImage(220, 440, QImage.Format_ARGB32_Premultiplied)
        picture.fill(QColor(255, 0, 255))
        picture.save(str(self.temp / '17.png'), 'PNG')
        painter.use_game_cars(self.temp)
        self.addCleanup(painter.use_game_cars, None)

    def drawn(self, style='classic', **car):
        """(the window, the box (left, top, right, bottom) of the car's colour in it or None)."""
        from dataclasses import replace

        from PySide6.QtGui import QImage, QPainter

        from turbohud.core import hud, preview
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in hud.RACE_SECTIONS if s.name == 'pitstop')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.hud_style, window.font = style, 13
        state = preview.preview_pit_stop(preview.preview_state()[0])
        window.show_content(race.pit_stop_rows(replace(state, car=replace(state.car, **car))))
        window.setGeometry(*hud.text_box(window.laid, (0, 0, 0, 0), 13, window.measure, window.ink))
        image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        window.draw(painter, True)
        painter.end()
        self.image = image
        spots = [
            (x, y)
            for y in range(0, image.height(), 2)
            for x in range(0, image.width(), 2)
            if image.pixelColor(x, y).getRgb()[:3] == (255, 0, 255)
        ]
        if not spots:
            return window, None
        across, down = zip(*spots, strict=True)
        return window, (min(across), min(down), max(across), max(down))

    def test_beside_the_rows_in_every_style(self):
        from turbohud.core import hud, styles

        for style in styles.STYLES:
            with self.subTest(style=style):
                window, (left, top, right, bottom) = self.drawn(style)
                self.assertGreater(left, 0)
                if window.laid.car:  # beside the rows; in Cockpit and Turbo it is in the card itself
                    self.assertLess(right, hud.car_room(window.laid, hud.font_scale(13)))  # clear of the text
                else:
                    self.assertLess(right, window.width())
                self.assertGreaterEqual(top, 0)
                self.assertLess(bottom, window.height())

    def test_under_the_heading_strip(self):
        _window, classic = self.drawn('classic')
        _window, broadcast = self.drawn('broadcast')
        self.assertGreater(broadcast[1], classic[1] + 5)

    def test_the_panel_reaches_below_the_car_with_few_rows(self):
        # Reported by the user on 2026-12-16: with fewer rows than the car is tall the panel ended across it.
        few = {'compounds': (), 'health': None, 'tires_on': False}
        for style in ('broadcast', 'broadcast2'):  # in Cockpit and Turbo it is in a card of one size
            with self.subTest(style=style):
                _window, (_left, _top, _right, bottom) = self.drawn(style, **few)
                # Right of the rows' texts, in line with the car's foot: the panel.
                self.assertGreater(self.image.pixelColor(self.image.width() // 2, bottom).alpha(), 0)
                self.assertEqual(
                    self.image.pixelColor(self.image.width() // 2, self.image.height() - 3).alpha(), 0
                )
        self.drawn('broadcast2', body=None, **few)  # no car: the panel to the rows, as before
        self.assertEqual(self.image.pixelColor(self.image.width() // 2, bottom).alpha(), 0)

    def test_a_body_not_read_or_with_no_picture_draws_none(self):
        self.assertIsNone(self.drawn(body=None)[1])
        self.assertIsNone(self.drawn(body=3)[1])


if __name__ == '__main__':
    unittest.main()
