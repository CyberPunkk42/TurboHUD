"""TSU's cars seen from above, for the Pit stop section (asked for by the user on 2026-12-16).

As the flags (gameflags.py), the cars are TSU's art and not shipped with TurboHUD: each player's
TurboHUD draws them from that player's own copy of the game, only reading, and keeps the pictures in
its own folder (`cars/`, a PNG a body, named by its number), drawn again when the game's files change.

A car has one of 18 bodies (TS.VehicleModelType; a downloaded car has no shape of its own). TSU's
VehicleModelFactory gives each number its prefab (BODIES: read from the installed game's code on
2026-12-16, `experiments/README.md`). The prefab's name leads, through globalgamemanagers'
ResourceManager, to a GameObject in `resources.assets`; its children hold the meshes: paint, windows,
wheels, lights. They are drawn in one neutral colour, the lowest triangles first, so the highest end
on top, at SAMPLES times the size and then made smaller, for smooth edges.

The layouts here are Unity 2021.3's, without type trees, as in gameflags.py.
"""

import json
import logging
import math
import re
import struct
from dataclasses import dataclass
from pathlib import Path

from turbohud.tsu.gameflags import UNITY_VERSIONS, Unsupported, _Bytes, asset_table, game_data_folder, stamp

log = logging.getLogger(__name__)

# The prefab of each TS.VehicleModelType, by its number.
BODIES = (
    'SportCar20',  # Sport1
    'RMCar19',  # Sport2
    'CivilianVehicle05',  # Civilian1
    'RMCarDemo',  # Sedan1
    'RMCar12DemoDrift',  # Drifter
    'RMCar20-Super1',
    'RMCar12-Super2',
    'SportCar02',  # HeavyFormula
    'RMCar38-F1',  # Formula
    'Muscle1-RMCar22',
    'Muscle2-RMCar36',
    'Muscle3-RMCar02',
    'Super3-RMCar16',
    'Super4-RMCar25',
    'Super5-RMCar41',
    'Sport3-RMCar34',
    'FormulaRacingCar03c',  # SmallFormula
    'ModernHypercar',  # Hypercar
)
CARS_FOLDER = 'cars'
STAMP_FILE = 'source.json'
DRAWING_VERSION = 1  # raise to draw the cars again after a change here
CAR_HEIGHT = 440  # pixels a car is kept at: more than it is drawn at on a 4K screen
SAMPLES = 3  # drawn this many times larger first
DETAIL = 1  # the level of detail drawn (LOD0 has the most): plenty at this size, in a third of the time

GAME_OBJECT, TRANSFORM, MESH_FILTER, RESOURCE_MANAGER = 1, 4, 33, 147  # Unity's class ids
DEEPEST = 12  # levels of children followed
VERTICES_MOST = 500_000

# A piece is drawn by its name. Left out: lights' glow, collision shapes.
LEFT_OUT = re.compile(r'glow|_col\b|shadow', re.IGNORECASE)
SHADES = (  # (name, how light it is, 0 to 255): the first that matches
    (re.compile(r'window|glass|windshield|dome', re.IGNORECASE), 38),
    (re.compile(r'paint', re.IGNORECASE), 220),
    (re.compile(r'wheel|tire|tyre', re.IGNORECASE), 52),
    (re.compile(r'light|signal', re.IGNORECASE), 165),
)
OTHER_SHADE = 88  # bumpers, grilles, the cockpit: what TSU does not paint
LIGHT = (-0.35, 0.85, 0.25)  # where the light comes from: left, up, ahead
AMBIENT = 0.35


@dataclass(frozen=True)
class Mesh:
    name: str
    vertices: list  # (x, y, z): right, up, ahead
    triangles: list  # three indices each


class Assets:
    """The objects of a serialized file, by path id, read when asked for."""

    def __init__(self, file):
        self.folder = Path(file).parent
        unity, objects, meta = asset_table(file)
        if not unity.startswith(UNITY_VERSIONS):
            raise Unsupported(f'Unity {unity}')
        self.objects = {path_id: (class_id, start, size) for path_id, class_id, start, size in objects}
        for _ in range(meta.take('i')):  # scripts
            meta.take('i')
            meta.align()
            meta.take('q')
        self.externals = []
        for _ in range(meta.take('i')):
            meta.text_to_null()
            meta.raw(16)
            meta.take('i')
            self.externals.append(meta.text_to_null())
        self._handle = open(file, 'rb')  # noqa: SIM115 (kept open until close)

    def close(self):
        self._handle.close()

    def read(self, path_id):
        """(class id, its bytes) of an object."""
        if path_id not in self.objects:
            raise Unsupported(f'no object {path_id}')
        class_id, start, size = self.objects[path_id]
        self._handle.seek(start)
        return class_id, _Bytes(self._handle.read(size))


def prefab_objects(data_folder, names):
    """{name: path id} of the prefabs `Vehicles/<name>` that lie in resources.assets."""
    managers = Assets(Path(data_folder) / 'globalgamemanagers')
    try:
        manager = next((pid for pid, entry in managers.objects.items() if entry[0] == RESOURCE_MANAGER), None)
        if manager is None:
            raise Unsupported('no ResourceManager')
        wanted = {f'vehicles/{name.lower()}': name for name in names}
        _class_id, data = managers.read(manager)
        found = {}
        for _ in range(data.take('i')):
            path = data.text()
            file, path_id = data.take('iq')
            if path not in wanted or not 0 < file <= len(managers.externals):
                continue
            if Path(managers.externals[file - 1]).name == 'resources.assets':
                found[wanted[path]] = path_id
        return found
    finally:
        managers.close()


def prefab_pieces(assets, root):
    """[(name, mesh path id, [(rotation, position, scale)] from the root down)] of a prefab's meshes."""
    found = []

    def follow(path_id, above, depth):
        if depth > DEEPEST:
            return
        class_id, data = assets.read(path_id)
        if class_id != GAME_OBJECT:
            raise Unsupported(f'class {class_id}, not a GameObject')
        components = [data.take('iq') for _ in range(data.take('i'))]
        data.take('I')  # layer
        name = data.text()
        placed, children, mesh = above, [], None
        for file, component in components:
            if file or component not in assets.objects:
                continue
            kind = assets.objects[component][0]
            if kind == TRANSFORM:
                _kind, data = assets.read(component)
                data.take('iq')  # its GameObject
                placed = [*above, (data.take('4f'), data.take('3f'), data.take('3f'))]
                children = [data.take('iq') for _ in range(data.take('i'))]
            elif kind == MESH_FILTER:
                _kind, data = assets.read(component)
                data.take('iq')
                file, mesh = data.take('iq')
                mesh = mesh if not file and mesh in assets.objects else None
        if mesh:
            found.append((name, mesh, placed))
        for file, child in children:
            if not file:
                _kind, data = assets.read(child)
                follow(data.take('iq')[1], placed, depth + 1)

    follow(root, [], 0)
    return found


def drawn_pieces(pieces, detail=DETAIL):
    """Of each piece kept in several levels of detail (`..._LOD0` to `..._LOD4`), the one nearest `detail`;
    without those that are not part of the car's look (LEFT_OUT) or have no levels (collision shapes)."""
    best = {}
    for name, mesh, placed in pieces:
        level = re.fullmatch(r'(.*)_LOD(\d)', name)
        if level is None or LEFT_OUT.search(name):
            continue
        away = abs(int(level[2]) - detail)
        if level[1] not in best or away < best[level[1]][0]:
            best[level[1]] = (away, name, mesh, placed)
    return [entry[1:] for entry in best.values()]


def _skip(data, size, align=False):
    """Past an array of items `size` bytes each."""
    data.raw(data.take('i') * size)
    if align:
        data.align()


def read_mesh(data, folder):
    """The Mesh in a Mesh object's bytes (Unity 2021.3's layout), its vertices from the `.resS` file in
    `folder` where they are streamed."""
    name = data.text()
    parts = [data.take('IIiIII6f')[:4] for _ in range(data.take('i'))]  # first byte, count, topology, base
    _skip(data, 40)  # blend shapes' vertices
    _skip(data, 12, align=True)  # blend shapes
    for _ in range(data.take('i')):  # blend shape channels
        data.text()
        data.take('Iii')
    _skip(data, 4)  # their weights
    _skip(data, 64)  # bind poses
    _skip(data, 4)  # bone names
    data.take('I')  # root bone
    _skip(data, 24)  # bones' bounds
    _skip(data, 4)  # bone weights
    if data.take('B'):
        raise Unsupported(f'{name}: compressed')
    data.take('???')  # readable, keep vertices, keep indices
    data.align()
    wide = data.take('i') == 1
    raw = data.raw(data.take('i'))
    data.align()
    count = data.take('I')
    channels = [data.take('4B') for _ in range(data.take('i'))]  # stream, offset, format, dimension
    vertices = data.raw(data.take('i'))
    data.align()
    _skip_compressed(data)
    data.take('6f')  # bounds
    data.take('i')  # usage
    _skip(data, 1, align=True)  # collision shapes
    _skip(data, 1, align=True)
    data.take('2f')  # metrics
    data.align()
    offset, size = data.take('QI')
    path = data.text()
    if not vertices and size:
        with open(Path(folder) / Path(path).name, 'rb') as handle:  # only ever beside the file read
            handle.seek(offset)
            vertices = handle.read(size)
    indices = struct.unpack(f'<{len(raw) // (4 if wide else 2)}{"I" if wide else "H"}', raw)
    triangles = []
    for first, length, topology, base in parts:
        if topology:  # lines, points
            continue
        start = first // (4 if wide else 2)
        for i in range(start, start + length - 2, 3):
            triangles.append((indices[i] + base, indices[i + 1] + base, indices[i + 2] + base))
    return Mesh(name, _positions(name, count, channels, vertices), triangles)


def _skip_compressed(data):
    """Past a CompressedMesh, empty in a mesh that is not compressed."""
    for floats in (True, True, True, True, False, False, False, True, False, False):
        data.take('I')  # items
        if floats:
            data.take('2f')  # range and start
        _skip(data, 1, align=True)
        data.take('B')  # bits an item
        data.align()
    data.take('I')  # texture coordinates' layout


CHANNEL_SIZES = (4, 2, 1, 1, 2, 2, 1, 1, 2, 2, 4, 4)  # bytes of each vertex format


def _positions(name, count, channels, data):
    """[(x, y, z)] of each vertex: the first channel, in stream 0."""
    stream, offset, form, dimension = channels[0]
    if stream or form > 1 or dimension & 15 < 3 or not 0 < count <= VERTICES_MOST:
        raise Unsupported(f'{name}: vertex layout')
    stride = max(
        start + CHANNEL_SIZES[kind] * (size & 15)
        for where, start, kind, size in channels
        if not where and size
    )
    stride = (stride + 3) & ~3
    reader = struct.Struct('<3e' if form else '<3f')
    if offset + stride * (count - 1) + reader.size > len(data):
        raise Unsupported(f'{name}: short vertices')
    return [reader.unpack_from(data, offset + stride * i) for i in range(count)]


def in_place(point, placed):
    """A mesh's point where the prefab puts it: through each parent's scale, rotation and position."""
    x, y, z = point
    for (qx, qy, qz, qw), (px, py, pz), (sx, sy, sz) in reversed(placed):
        x, y, z = x * sx, y * sy, z * sz
        tx, ty, tz = 2 * (qy * z - qz * y), 2 * (qz * x - qx * z), 2 * (qx * y - qy * x)
        x, y, z = (
            x + qw * tx + qy * tz - qz * ty + px,
            y + qw * ty + qz * tx - qx * tz + py,
            z + qw * tz + qx * ty - qy * tx + pz,
        )
    return x, y, z


def shade_of(name):
    return next((shade for pattern, shade in SHADES if pattern.search(name)), OTHER_SHADE)


def seen_triangles(pieces):
    """[(height, shade, ((x, z), (x, z), (x, z)))] of the triangles that face up, the lowest first, from
    [(name, vertices in place, triangles)]."""
    seen = []
    for name, points, triangles in pieces:
        base = shade_of(name)
        for i, j, k in triangles:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = points[i], points[j], points[k]
            ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            if ny <= 0:
                continue  # seen from below or from the side
            lit = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / math.sqrt(nx * nx + ny * ny + nz * nz)
            shade = min(255, round(base * (AMBIENT + (1 - AMBIENT) * max(0.0, lit))))
            seen.append(((ay + by + cy) / 3, shade, ((ax, az), (bx, bz), (cx, cz))))
    seen.sort(key=lambda triangle: triangle[0])
    return seen


def draw_car(seen, height=CAR_HEIGHT):
    """A QImage of the car from above, its nose up, `height` pixels tall and as wide as it is; None for nothing."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QImage, QPainter, QPolygonF

    if not seen:
        return None
    across = [x for _height, _shade, corners in seen for x, _z in corners]
    along = [z for _height, _shade, corners in seen for _x, z in corners]
    left, right, back, nose = min(across), max(across), min(along), max(along)
    if not (0 < right - left < 100 and 0 < nose - back < 100):
        return None
    scale = height * SAMPLES / (nose - back)
    width = max(1, round((right - left) * scale / SAMPLES))
    large = QImage(width * SAMPLES, height * SAMPLES, QImage.Format_ARGB32_Premultiplied)
    large.fill(Qt.transparent)
    painter = QPainter(large)
    for _height, shade, corners in seen:
        colour = QColor(shade, min(255, shade + 3), min(255, shade + 8))
        painter.setPen(colour)  # its edge too: no gaps between neighbours
        painter.setBrush(colour)
        painter.drawPolygon(QPolygonF([QPointF((x - left) * scale, (nose - z) * scale) for x, z in corners]))
    painter.end()
    return large.scaled(width, height, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


def car_picture(assets, root):
    """The picture of one prefab."""
    pieces = []
    for name, mesh, placed in drawn_pieces(prefab_pieces(assets, root)):
        shape = read_mesh(assets.read(mesh)[1], assets.folder)
        pieces.append((name, [in_place(point, placed) for point in shape.vertices], shape.triangles))
    return draw_car(seen_triangles(pieces))


def save_cars(data_folder, folder):
    """Every body as `folder/<number>.png`; returns how many. Raises Unsupported for an unknown Unity version."""
    roots = prefab_objects(data_folder, BODIES)
    assets = Assets(Path(data_folder) / 'resources.assets')
    saved = 0
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for number, name in enumerate(BODIES):
            try:
                picture = car_picture(assets, roots[name]) if name in roots else None
            except (Unsupported, OSError, struct.error, ValueError, IndexError) as error:
                log.info('cars: %s not drawn (%s)', name, error)
                continue
            if picture is None:
                log.info('cars: %s not in the game\'s files', name)
            elif picture.save(str(folder / f'{number}.png'), 'PNG'):
                saved += 1
    finally:
        assets.close()
    return saved


def prepare_cars(settings_folder, data_folder=None):
    """Make sure `settings_folder/cars` holds the bodies, drawn from the game when they are not there yet or
    the game's files changed. The folder, or None where there are none. For a background thread, as
    gameflags.prepare_flags."""
    folder = Path(settings_folder) / CARS_FOLDER
    kept = folder if (folder / STAMP_FILE).exists() else None
    data_folder = data_folder or game_data_folder()
    if data_folder is None:
        return kept
    try:
        current = {**stamp(data_folder), 'drawing': DRAWING_VERSION}
    except OSError as error:
        log.info('cars: the game\'s files not read (%s)', error)
        return kept
    try:
        if json.loads((folder / STAMP_FILE).read_text(encoding='utf-8')) == current:
            return folder
    except (OSError, ValueError):
        pass
    try:
        count = save_cars(data_folder, folder)
    except (Unsupported, OSError, struct.error, ValueError) as error:
        log.info('cars: not read from the game (%s)', error)
        return None
    log.info('cars: %d of the game\'s %d bodies drawn', count, len(BODIES))
    if not count:
        return None
    (folder / STAMP_FILE).write_text(json.dumps(current) + '\n', encoding='utf-8')
    return folder
