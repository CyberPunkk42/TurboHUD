"""Names above the cars (asked for by the user on 2026-12-20): TSU shows them only with its whole HUD, which lies
under TurboHUD's, so TurboHUD draws its own. Off by default.

Where a name goes is worked out as the game draws its picture: Unity's camera keeps the matrices it renders with,
and each car's transform the place it is drawn at. Both are in Unity's own (native) memory, which has no names to
look fields up by, so the places below are those of TSU's Unity, read from its UnityPlayer.dll (2021.3.27, Windows,
which the Mac runs too) on 2026-12-20: what Camera.worldToCameraMatrix, Camera.projectionMatrix and
Transform.position read. A TSU built with another Unity may have them elsewhere: `sound_camera` then says no, and no
names are drawn rather than names in the wrong place.

The names never block the view (the user, 2026-12-20): letters with a thin outline and nothing behind them, only the
cars nearest to you, and no name over a nearer car's name (`Chooser`).

No Qt here, and no game: `read(address, size)` gives the bytes.
"""

import math
import struct
from dataclasses import dataclass

# The native Camera (Unity 2021.3.27, 64-bit Windows).
CAMERA_MATRICES = 0x5C  # world to camera, then the projection: two 4x4 float matrices, column by column
MATRICES_SIZE = 128
VIEW_SIZE = 64  # the first of them
# The native Transform and its TransformHierarchy.
TRANSFORM_PLACE = 0x38  # the hierarchy's address, then this transform's index in it (int32)
HIERARCHY_ARRAYS = 0x18  # the local places' address, then the parents' indices' (int32 each)
LOCAL_SIZE = 48  # translation, rotation (a quaternion), scale: four floats each
PARENTS_MOST = 16  # transforms from a car's up to its root
FARTHEST = 100_000.0  # no car is farther from the middle of the world: such a place is misread

COCKPIT_MOST = 3  # names at once from the driver's seat: the nearest cars in view (the user: 2 or 3 ahead)
OUTSIDE_MOST = 10  # and in the other cameras, one's own among them
LIFT = 1.5  # how far above its car's middle, up the screen, a name sits (a car is 4 long and 1.4 wide)
NEAREST = 0.5  # cars closer to the camera than this have no name: they fill the screen or are beside it
# Clear space round a name before it appears, as a share of its height. Once shown it stays until it would touch a
# nearer car's, so names do not flicker.
ROOM = 0.5
# In each frame TSU puts the cars at their raw physics place, then at the smooth one it draws, and about 1.3 ms later (3 at
# most) the camera's view follows (6370 reads while driving, 2026-12-20, 120 frames a second): read in between, a name was up
# to a unit off and jumped. Once the view has changed all stands still until the next frame, so that is when to read.
FRAME_WAIT = 0.02  # seconds to wait for the view to change; longer, and the camera stands still
FRAME_POLL = 0.001  # seconds between looks at it
SETTLED = 0.003  # with a still camera: the cars the same for this long are where they are drawn
SETTLED_TRIES = 4
HELD_MOST = 15  # reads in a row without a camera before the names go: until then they stay where they were
STILL = 0.75  # pixels a name must be off its window's place to move it: rounding alone is up to half a pixel
NAME_MOST = 18  # characters of a name


@dataclass(frozen=True)
class NamedCar:
    name: str
    own: bool  # the car you drive, or the one the camera follows
    place: tuple  # (x, y, z) in the game's world


@dataclass(frozen=True)
class NamesRead:
    """The camera and the cars at one moment."""

    view: tuple  # world to camera, 16 floats, column by column
    projection: tuple
    cars: tuple  # of NamedCar


def sound_camera(view, projection):
    """Whether the two matrices are a camera's: a rotation and a move, and a perspective."""
    if not all(math.isfinite(value) for value in (*view, *projection)):
        return False
    rows = [(view[i], view[4 + i], view[8 + i]) for i in range(3)]
    for i in range(3):
        for k in range(i, 3):
            dot = sum(a * b for a, b in zip(rows[i], rows[k]))
            if abs(dot - (1.0 if i == k else 0.0)) > 0.01:
                return False
    if any(abs(view[4 * i + 3] - (1.0 if i == 3 else 0.0)) > 0.001 for i in range(4)):
        return False
    across, up = projection[0], projection[5]
    return (
        across > 0.0
        and up > 0.0
        and 0.2 < up / across < 10.0  # the picture's width by its height
        and abs(projection[11] + 1.0) < 0.001
        and abs(projection[15]) < 0.001
    )


def blank(view):
    """Whether the view is the bare one Unity puts in the camera for a moment while it draws over the whole picture
    (2 of 1825 reads with the car standing still, 2026-12-20: a name jumped 350 pixels): no turn, at the world's middle."""
    return not any(view[12:15]) and all(abs(abs(view[i]) - 1.0) < 1e-6 for i in (0, 5, 10))


def read_camera(read, camera):
    """(view, projection) of the native Camera at `camera`, or None where they are not a camera's. The projection
    without the shift TSU gives each frame for its anti-aliasing: at most 0.06 pixels, but a name halfway between two
    pixels went to and fro with it, the car standing still (the user, 2026-12-20)."""
    values = struct.unpack('<32f', read(camera + CAMERA_MATRICES, MATRICES_SIZE))
    view, projection = values[:16], (*values[16:24], 0.0, 0.0, *values[26:])
    return (view, projection) if sound_camera(view, projection) and not blank(view) else None


def _turned(rotation, point):
    """`point` turned by a quaternion (x, y, z, w)."""
    x, y, z, w = rotation
    px, py, pz = point
    tx, ty, tz = 2 * (y * pz - z * py), 2 * (z * px - x * pz), 2 * (x * py - y * px)
    return (
        px + w * tx + y * tz - z * ty,
        py + w * ty + z * tx - x * tz,
        pz + w * tz + x * ty - y * tx,
    )


def read_place(read, transform):
    """The world place (x, y, z) of the native Transform at `transform`, or None where it makes no sense."""
    hierarchy, index = struct.unpack('<Qi', read(transform + TRANSFORM_PLACE, 12))
    places, parents = struct.unpack('<2Q', read(hierarchy + HIERARCHY_ARRAYS, 16))
    if index < 0:
        return None
    point = struct.unpack('<3f', read(places + LOCAL_SIZE * index, 12))
    for _step in range(PARENTS_MOST):
        index = struct.unpack('<i', read(parents + 4 * index, 4))[0]
        if index < 0:
            sound = all(math.isfinite(value) and abs(value) < FARTHEST for value in point)
            return point if sound else None
        local = struct.unpack('<12f', read(places + LOCAL_SIZE * index, LOCAL_SIZE))
        turned = _turned(local[4:8], [a * b for a, b in zip(point, local[8:11])])
        point = tuple(a + b for a, b in zip(turned, local[:3]))
    return None


def on_screen(point, view, projection, size):
    """(x, y, depth) of a world point in a picture of `size`, from its top left; None behind the camera."""
    x, y, z = point
    seen = [view[i] * x + view[4 + i] * y + view[8 + i] * z + view[12 + i] for i in range(3)]
    cx, cy, depth = (
        sum(projection[4 * k + i] * seen[k] for k in range(3)) + projection[12 + i] for i in (0, 1, 3)
    )
    if depth < NEAREST:
        return None
    return (cx / depth + 1) / 2 * size[0], (1 - cy / depth) / 2 * size[1], depth


def short_name(name):
    name = ' '.join(name.split())
    return name if len(name) <= NAME_MOST else name[: NAME_MOST - 1].rstrip() + '…'


def _meet(box, other, room):
    """Whether two boxes (left, top, width, height) are closer than `room`."""
    return (
        box[0] < other[0] + other[2] + room
        and other[0] < box[0] + box[2] + room
        and box[1] < other[1] + other[3] + room
        and other[1] < box[1] + box[3] + room
    )


class Chooser:
    """Which names show, and where, read after read."""

    def __init__(self):
        self.shown = frozenset()  # the names of the last read shown

    def choose(self, read, size, cockpit, measure):
        """[(name, left, top)] in a picture of `size`. `cockpit`: the camera sits at the driver, so one's own car
        has no name and only the nearest few others do. `measure(name)` gives a name's (width, height)."""
        own = next((car.place for car in read.cars if car.own), None)
        up = (read.view[1], read.view[5], read.view[9])  # up the screen, in the world
        found = []
        for car in read.cars:
            if cockpit and car.own:
                continue
            name = short_name(car.name)
            at = on_screen([p + LIFT * u for p, u in zip(car.place, up)], read.view, read.projection, size)
            if not name or at is None:
                continue
            width, height = measure(name)
            box = (at[0] - width / 2, at[1] - height, width, height)
            if box[0] < 0 or box[1] < 0 or box[0] + width > size[0] or box[1] + height > size[1]:
                continue
            away = at[2] if cockpit or own is None else math.dist(car.place, own)
            found.append((away, name, box))
        found.sort()
        names, boxes = [], []
        for _away, name, box in found:
            if len(names) == (COCKPIT_MOST if cockpit else OUTSIDE_MOST):
                break
            room = 0.0 if name in self.shown else ROOM * box[3]
            if any(_meet(box, other, room) for other in boxes):
                continue
            names.append((name, box[0], box[1]))
            boxes.append(box)
        self.shown = frozenset(name for name, _left, _top in names)
        return names


def logical_area(area, screens):
    """The game's picture (x, y, width, height), in the system's pixels, as Qt counts: `screens` are Qt's, as
    (x, y, width, height, ratio), each screen's corner the same in both. None where it is on none of them."""
    x, y, width, height = area
    middle = x + width / 2, y + height / 2
    for left, top, across, down, ratio in screens:
        if left <= middle[0] < left + across * ratio and top <= middle[1] < top + down * ratio:
            return left + (x - left) / ratio, top + (y - top) / ratio, width / ratio, height / ratio
    return None
