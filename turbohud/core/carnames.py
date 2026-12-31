"""Names above the cars (asked for by the user on 2026-12-20): TSU shows them only with its whole HUD, which lies
under TurboHUD's, so TurboHUD draws its own. Off by default.

Where a name goes is worked out as the game draws its picture: Unity's camera keeps the matrices it renders with,
and each car's transform the place it is drawn at. Both are in Unity's own (native) memory, which has no names to
look fields up by, so the places below are those of TSU's Unity, read from its UnityPlayer.dll (2021.3.27, Windows,
which the Mac runs too) on 2026-12-20: what Camera.worldToCameraMatrix, Camera.projectionMatrix and
Transform.position read. A TSU built with another Unity may have them elsewhere: `sound_camera` then says no, and no
names are drawn rather than names in the wrong place.

The names never block the view (the user, 2026-12-20): letters with a thin outline and nothing behind them, only the
cars nearest to you, fainter the farther away, and no name over another: a name that would lie over a nearer car's goes up a
line, as in a battle (`Chooser`, `Tags`).

No Qt here, and no game: `read(address, size)` gives the bytes.
"""

import math
import os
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
# Lines a name may go up to clear a nearer car's (the user, 2026-12-20: of two cars battling only one had a name), and the space
# between two lines, as a share of a name's height. A name keeps its line while it fits, so two cars swapping places do not swap
# their names' lines, and comes back down once its own place is clear of every other name's.
LIFTS_MOST = 2
LIFT_GAP = 0.15
# Set to 0, no name goes up a line: one over a nearer car's is left out, as before 2026-12-20 (to tell whether the lines make the
# flicker the user still sees, 2026-12-21; experiments/names_trace_replay.py compares both on a trace).
STACK = 'TURBOHUD_NAMES_STACK'
# Only this many of the nearest cars' names go up a line; a farther one over another's is left out. Every name could go up,
# so one lifted landed on a farther car's, higher up the screen, and pushed it up in turn: 42 line moves a minute in a trace
# from TSU's camera 3 (the user's AI race of 20, 2026-12-21).
STACKED_MOST = 3
# A name fades out over this many of its heights as it nears an edge of TSU's picture, and in again the same: it went in a
# single picture as it touched one, and came back as quickly, 127 times in 3.6 minutes of that trace (the camera swinging
# the cars at the sides in and out), most of the flicker left.
EDGE_FADE = 4.0


def lines_most():
    """Lines a name may go up: LIFTS_MOST, or none with STACK set to 0."""
    return 0 if os.environ.get(STACK, '').strip() == '0' else LIFTS_MOST


# Seconds a name shown stays at least, over another's should it come to touch it, and seconds one gone stays away: from a camera
# where the cars bunch up (TSU's camera 3) the names came and went many times a second, each fading in and out (the user on the
# Mac, 2026-12-21).
KEEP_MOST = 1.0
AWAY_LEAST = 0.5
# Seconds a name stays on its line before it comes back down: up and down as the cars bunched and spread, gliding each time,
# the names bobbed (the user, 2026-12-21). One whose line is taken moves at once.
LINE_LEAST = 1.0
# In each frame TSU puts the cars at their raw physics place, then at the smooth one it draws, and about 1.3 ms later (3 at
# most) the camera's view follows (6370 reads while driving, 2026-12-20, 120 frames a second): read in between, a name was up
# to a unit off and jumped. Once the view has changed all stands still until the next frame, so that is when to read.
FRAME_WAIT = 0.02  # seconds to wait for the view to change; longer, and the camera stands still
FRAME_POLL = 0.001  # seconds between looks at it
RUST_POLL = (
    0.00025  # the same in the Rust reader, a look there costing a few microseconds, not a trip over the pipe
)
SETTLED = 0.003  # with a still camera: the cars the same for this long are where they are drawn
SETTLED_TRIES = 4
PATH_READS = 3  # reads a name's way is taken from
PATH_GAP = 0.12  # seconds between two reads that end it
PATH_JUMP = 0.25  # and a way between two reads, as a share of the picture's height, that is no car driving
AHEAD_MOST = 0.05  # seconds a name goes on without a new read, and never farther than its last read's step
# A camera that moved farther than this in the world between two reads cut to another place (the spectator's camera to another
# driver: up to 1039 units in a frame, 2026-12-20; one that follows a car moves about 1 a read): the names start afresh.
CUT = 15.0
# Seconds after which the last read is no longer shown: the reading thread busy elsewhere, as while it looked 20 s for a
# replay after a race (2026-12-20), left the names over TSU's menu. A frame is read 60 times a second.
STALE = 0.3
HELD_MOST = 15  # reads in a row without a camera before the names go: until then they stay where they were
# Seconds the camera and every car may stay just as they are before the names go: after a race TSU's menu leaves them in memory,
# unchanged, and TurboHUD went on reading them for 20 s with each read timed anew, so the names stood frozen over the menu (the
# user on the Mac, 2026-12-21). A paused replay loses its names after this long too.
FROZEN = 1.0
# Seconds TSU's own HUD may be unread, once read in this race, before the names go: aborted to the menu, TSU's camera went on
# drawing, so the reads stayed fresh and the names stood over the menu (the user on the Mac, 2026-12-21), while the race's HUD
# was gone ("TSU's own HUD: not read" in the log at once). Not at once, as one read may miss it.
HUD_GONE = 0.5
STILL = 0.75  # pixels a name must be off its window's place to move it: rounding alone is up to half a pixel
# How much of a name shows by how far its car is from yours, in the world's units: whole up to FULL_TO, then less and less,
# none from GONE_AT on (the user, 2026-12-20: "the further the cars are ahead the more transparent it becomes"). In a race
# of 20 that day the others were 58 (the nearest tenth) to 436 units away, 238 in the middle: 6 seconds at racing speed.
FULL_TO = 50.0
GONE_AT = 450.0
FADE = 0.25  # seconds a name takes to come or go: on their drive names popped up or away 3 times a second, and flickered
KEPT_SHARE = (
    0.85  # a name shown counts as this much nearer, so two cars side by side do not swap theirs to and fro
)
NAME_MOST = 18  # characters of a name


@dataclass(frozen=True)
class NamedCar:
    name: str
    own: bool  # the car you drive, or the one the camera follows
    place: tuple  # (x, y, z) in the game's world
    forward: tuple | None = None  # (x, z), the way its nose points (forward_of); None where not read
    nose: tuple | None = None  # the same with up and down in it, (x, y, z) (nose_of)


def forward_of(rotation):
    """The (x, z) way a transform's nose (+z) points, of length 1, from its world rotation (a quaternion x, y, z, w);
    None where it points straight up or down, or the rotation makes no sense."""
    x, y, z, w = rotation
    fx, fz = 2 * (x * z + w * y), 1 - 2 * (x * x + y * y)
    length = math.hypot(fx, fz)
    if not math.isfinite(length) or length < 1e-3:
        return None
    return fx / length, fz / length


def nose_of(rotation):
    """The (x, y, z) way a transform's nose (+z) points, of length 1, from its world rotation; None where that makes no sense."""
    if not all(math.isfinite(value) for value in rotation):
        return None
    size = math.hypot(*rotation)
    if abs(size - 1.0) > 0.01:
        return None
    return _turned([value / size for value in rotation], (0.0, 0.0, 1.0))


@dataclass(frozen=True)
class NamesRead:
    """The camera and the cars at one moment."""

    view: tuple  # world to camera, 16 floats, column by column
    projection: tuple
    cars: tuple  # of NamedCar
    at: float = 0.0  # when, as time.perf_counter() gives it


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
    return camera_matrices(read(camera + CAMERA_MATRICES, MATRICES_SIZE))


def camera_matrices(raw):
    """read_camera's (view, projection), from the camera's 128 bytes."""
    values = struct.unpack('<32f', raw)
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


def tag_text(name, codes=None):
    """What a driver's tag says: their three-letter code from `codes` {name: code} (core.codes, as the Standings have
    it; the name's first letters where not there), else the name, cut (short_name). None for `codes`: the name."""
    if codes is None:
        return short_name(name)
    return codes.get(name) or (' '.join(name.split()) or '?')[:3].upper()


def _meet(box, other, room):
    """Whether two boxes (left, top, width, height) are closer than `room`."""
    return (
        box[0] < other[0] + other[2] + room
        and other[0] < box[0] + box[2] + room
        and box[1] < other[1] + other[3] + room
        and other[1] < box[1] + box[3] + room
    )


class RaceView:
    """Whether TSU still shows the race, by its own HUD (State.native_hud): read once in a race and then unread for
    HUD_GONE seconds, the race's view is gone, as aborted to the menu. A TSU where it is never read keeps its names."""

    def __init__(self):
        self._seen, self._gone_since = False, None

    def gone(self, racing, hud, now):
        """`racing`: TurboHUD reads a race; `hud`: TSU's own HUD shown, hidden or None (unread); `now`: seconds."""
        if not racing:
            self._seen, self._gone_since = False, None
            return False
        if hud is not None:
            self._seen, self._gone_since = True, None
            return False
        if not self._seen:
            return False
        if self._gone_since is None:
            self._gone_since = now
        return now - self._gone_since >= HUD_GONE


@dataclass(frozen=True)
class Spot:
    """A car's name in the picture."""

    name: str
    own: bool
    x: float  # the middle of the name's foot, from the picture's left and top
    y: float
    depth: float  # from the camera
    away: float  # from one's own car, or from the camera where there is none


class Paths:
    """Where the names are between two reads. TSU draws about twice as often as the names are read, so a name standing
    still in between fell behind its car (3 to 12 pixels, 2026-12-20) and jumped after it; one's own name did not, its car
    staying where it is in the picture. Read in step with TSU's frames the places are smooth, so a name goes on from
    the last read the way it came over the last few."""

    def __init__(self):
        self._at = None  # when the last read taken was
        self._paths = {}  # name -> its last reads' (when, x, y), the newest last

    def take(self, read, size):
        """The names' Spots in a picture of `size` where `read` is a new one, else None."""
        if read.at == self._at:
            return None
        self._at = read.at
        own = next((car.place for car in read.cars if car.own), None)
        up = (read.view[1], read.view[5], read.view[9])  # up the screen, in the world
        spots, paths = [], {}
        for car in read.cars:
            name = car.name
            at = on_screen([p + LIFT * u for p, u in zip(car.place, up)], read.view, read.projection, size)
            if not name.strip() or at is None:
                continue
            x, y, depth = at
            path = self._paths.get(name, ())
            if path and (
                read.at - path[-1][0] > PATH_GAP or math.dist(path[-1][1:], (x, y)) > PATH_JUMP * size[1]
            ):
                path = ()  # another camera, or the car put elsewhere: not the way it came
            paths[name] = (*path[1 - PATH_READS :], (read.at, x, y))
            spots.append(
                Spot(name, car.own, x, y, depth, depth if own is None else math.dist(car.place, own))
            )
        self._paths = paths
        return spots

    def place(self, name, now):
        """(x, y) of a name of the last read at `now`."""
        path = self._paths[name]
        (first, x1, y1), (last, x2, y2) = path[0], path[-1]
        if last <= first:
            return x2, y2
        share = min(min(max(now - last, 0.0), AHEAD_MOST) / (last - first), 1.0)
        return x2 + (x2 - x1) * share, y2 + (y2 - y1) * share

    def ahead(self, name, now):
        """(x speed, y speed, seconds): how `place` goes on from `now`, in the picture's units a second, and for how long
        before it stops; (0, 0, 0) for a name standing still or with no way to go by."""
        path = self._paths.get(name)
        if not path:
            return 0.0, 0.0, 0.0
        (first, x1, y1), (last, x2, y2) = path[0], path[-1]
        if last <= first:
            return 0.0, 0.0, 0.0
        left = min(AHEAD_MOST, last - first) - max(now - last, 0.0)
        if left <= 0.0:
            return 0.0, 0.0, 0.0
        return (x2 - x1) / (last - first), (y2 - y1) / (last - first), left


class Chooser:
    """Which names show, and on which line, read after read."""

    def __init__(self, lines=None, stacked=STACKED_MOST):
        self.lines = lines_most() if lines is None else lines  # lines a name may go up
        self.stacked = stacked  # the nearest names that may
        self.shown = frozenset()  # the names of the last read shown
        self.lifts = {}  # name shown -> the lines it is up (0: just above its car)
        self._since, self._gone = {}, {}  # name -> since when shown; name -> when it went
        self._on_line = {}  # name -> since when it has been on its line
        self.came = self.went = self.moved = (
            0  # names come, gone, gone up or down a line, for the log (set back to 0 there)
        )

    def choose(self, spots, size, cockpit, measure, now=None):
        """The Spots that show in a picture of `size` (their lines in `lifts`). `cockpit`: the camera sits at the
        driver, so one's own car has no name and only the nearest few others do. `measure(name)` gives a name's (width,
        height), None without one. `now` (seconds): a name just shown stays (KEEP_MOST) and one just gone stays away
        (AWAY_LEAST); None: read by read alone."""
        found = []
        for spot in spots:
            measured = None if cockpit and spot.own or spot.away >= GONE_AT else measure(spot.name)
            if measured is None:
                continue
            width, height = measured
            box = (spot.x - width / 2, spot.y - height, width, height)
            if box[0] < 0 or box[1] < 0 or box[0] + width > size[0] or box[1] + height > size[1]:
                continue
            away = spot.depth if cockpit else spot.away
            found.append((away * (KEPT_SHARE if spot.name in self.shown else 1.0), spot.name, box, spot))
        found.sort(key=lambda item: item[:2])
        chosen, boxes, lifts = [], [], {}
        for rank, (_away, name, box, spot) in enumerate(found):
            if len(chosen) == (COCKPIT_MOST if cockpit else OUTSIDE_MOST):
                break
            if (
                now is not None
                and name not in self.shown
                and now - self._gone.get(name, -math.inf) < AWAY_LEAST
            ):
                continue
            settled = now is None or now - self._on_line.get(name, -math.inf) >= LINE_LEAST
            level = self._line(
                name,
                box,
                boxes,
                [other for *_rest, other, _spot in found if other is not box],
                settled,
                self.lines if rank < self.stacked else 0,
            )
            if (
                level is None
                and now is not None
                and name in self.shown
                and now - self._since[name] < KEEP_MOST
            ):
                level = self.lifts.get(name, 0)  # just shown: it stays, over another's for a moment
            if level is None:
                continue
            chosen.append(spot)
            boxes.append(_lifted(box, level))
            lifts[name] = level
        shown = frozenset(lifts)
        moved = {
            name for name, level in lifts.items() if name in self.shown and self.lifts.get(name) != level
        }
        self.moved += len(moved)
        if now is not None:
            for name in self.shown - shown:
                self._gone[name] = now
                self._since.pop(name, None)
                self._on_line.pop(name, None)
            for name in (shown - self.shown) | moved:
                self._since.setdefault(name, now)
                self._on_line[name] = now
            self._gone = {name: at for name, at in self._gone.items() if now - at < AWAY_LEAST}
        self.came += len(shown - self.shown)
        self.went += len(self.shown - shown)
        self.shown, self.lifts = shown, lifts
        return chosen

    def _line(self, name, box, taken, others, settled=True, lines=None):
        """The line `box` goes on clear of the names placed (`taken`), or None. `others`: every other car's name just
        above it, to tell whether a name up a line may come back down; `settled`: it has been on its line long enough to;
        `lines`: how many it may go up (None: self.lines)."""
        lines = self.lines if lines is None else lines
        room = ROOM * box[3]
        now = self.lifts.get(name) if name in self.shown else None
        tries = []
        if now and settled and not any(_meet(box, other, room) for other in others):
            tries.append(0)  # clear of all, it comes down
        if now is not None:
            tries.append(now)
        tries = [level for level in tries if level <= lines]
        tries += [level for level in range(lines + 1) if level not in tries]
        for level in tries:
            lifted = _lifted(box, level)
            margin = (
                room if level == 0 and level != now else 0.0
            )  # a new name's room: up a line it has its own
            if lifted[1] >= 0 and not any(_meet(lifted, other, margin) for other in taken):
                return level
        return None


def edge_share(x, y, tag, width, height):
    """How much of a name shows by how near it is to an edge of a picture `width` by `height`: (x, y) the middle of its
    foot, `tag` its size. Whole from EDGE_FADE of its heights in, none at the edge."""
    room = min(x - tag.width / 2, width - tag.width / 2 - x, y - tag.height, height - y)
    return min(max(room / (EDGE_FADE * tag.height), 0.0), 1.0) if tag.height > 0 else 1.0


def _lifted(box, level):
    return box[0], box[1] - level * box[3] * (1 + LIFT_GAP), box[2], box[3]


def camera_place(view):
    """Where a camera is in the world, from its view (world to camera, column by column)."""
    move = view[12:15]
    return tuple(-sum(view[4 * k + i] * move[i] for i in range(3)) for k in range(3))


def strength(away):
    """How much of a name shows, 0 to 1, with its car `away` from one's own."""
    return min(max((GONE_AT - away) / (GONE_AT - FULL_TO), 0.0), 1.0)


@dataclass(frozen=True)
class Tag:
    """A driver's name drawn: premultiplied BGRA pixels, row by row from the top (Windows' windows), or the QImage itself
    (the Mac's window); `width` and `height` in the picture's own units, pixels or points."""

    width: int
    height: int
    pixels: bytes
    image: object = None


class Tags:
    """The names on the screen from picture to picture: where each is, coming and going gently."""

    def __init__(self):
        self._paths, self._chooser = Paths(), Chooser()
        self._spots = {}  # name -> its Spot in the last read
        self._shares = {}  # name on the screen -> how far it has come, 0 to 1
        self._places = {}  # and where its window is
        self._lifts = {}  # and how far up it is, in pixels, easing to its line
        self._at = None
        self._camera = None  # where the camera of the last read was, in the world
        self.cuts = 0  # cuts of the camera so far: where the names started afresh

    @property
    def chooser(self):
        return self._chooser

    @property
    def spots(self):
        """{name: Spot} of the last read taken (for a trace of the names)."""
        return self._spots

    def step(self, read, area, cockpit, tags, now, grain=1):
        """{name: (Tag, x, y, share)} at `now` (time.perf_counter): each window's top left on the desktop, in pixels, and
        how much of it shows. `area`: the game's picture there; `tags`: {name: Tag}. `grain`: the screen's pixels to a unit
        of `area`, the places rounded to them (the Mac's points: 2 on a Retina screen, where whole points moved a name in
        steps of 2 pixels); 1 gives whole numbers; None leaves them as they are, unheld (the Mac's layers, moved on smoothly
        by the compositor between two steps: rounded and held back at each, they went to and fro 120 times a second)."""
        left, top, width, height = area

        def measure(name):
            tag = tags.get(name)
            return None if tag is None else (tag.width, tag.height)

        camera = camera_place(read.view)
        if self._camera is not None and math.dist(camera, self._camera) > CUT and read.at != self._paths._at:
            # Another place: no name goes on from the last picture, nor fades out over the new one (the user, 2026-12-20:
            # names flew across the other monitor while spectating).
            self._paths, self._shares, self._places, self._lifts, self._at = Paths(), {}, {}, {}, None
            self.cuts += 1
        self._camera = camera
        spots = self._paths.take(read, (width, height))
        if spots is not None:
            self._spots = {spot.name: spot for spot in spots}
            self._chooser.choose(spots, (width, height), cockpit, measure, now)
        change = 0.0 if self._at is None else max(now - self._at, 0.0) / FADE
        self._at, shown, shares, places, lifts = now, {}, {}, {}, {}
        for name in self._shares.keys() | self._chooser.shown:
            spot, tag = self._spots.get(name), tags.get(name)
            if spot is None or tag is None:
                continue  # its car has left the picture
            wanted = name in self._chooser.shown
            share = min(max(self._shares.get(name, 0.0) + (change if wanted else -change), 0.0), 1.0)
            if share <= 0.0 and not wanted:
                continue
            x, y = self._paths.place(name, now)
            step = tag.height * (1 + LIFT_GAP)
            line = (
                self._chooser.lifts.get(name, self._lifts.get(name, 0.0) / step) * step
            )  # going: where it was
            lift = self._lifts.get(name, line)
            lifts[name] = lift = (
                line
                if abs(line - lift) <= change * step
                else lift + math.copysign(change * step, line - lift)
            )
            y -= lift
            x_mid, y_foot = x, y
            if not (tag.width / 2 <= x <= width - tag.width / 2 and tag.height <= y <= height):
                continue  # wholly inside TSU's picture or not at all, also while it fades: it never flies off it
            x, y = left + x - tag.width / 2, top + y - tag.height
            before = self._places.get(name, (x, y))
            # Each way for itself: with both rounded anew, a name going up or down also went a pixel to and fro sideways
            # (3 times a second on the user's own car, 2026-12-20).
            if grain is None:
                places[name], shares[name] = (x, y), share
            else:
                x, y = (old if abs(new - old) <= STILL / grain else new for new, old in zip((x, y), before))
                places[name], shares[name] = (
                    (
                        (round(x), round(y))
                        if grain == 1
                        else (round(x * grain) / grain, round(y * grain) / grain)
                    ),
                    share,
                )
            shown[name] = (
                tag,
                *places[name],
                share * strength(spot.away) * edge_share(x_mid, y_foot, tag, width, height),
            )
        self._shares, self._places, self._lifts = shares, places, lifts
        return shown

    def ahead(self, names, now):
        """{name: Paths.ahead} for `names`, as the last step showed them: how each goes on from `now` (the Mac's layers
        move on by themselves with it while TurboHUD's thread is busy drawing, `overlay/name_canvas.py`)."""
        return {name: self._paths.ahead(name, now) for name in names}
