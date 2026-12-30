"""The pitch of a Soccer match from above, worked out from the level's own parts, so every stadium is drawn as it is (asked for
by the user on 2026-12-23: they are all different; measured on nine levels, experiments/README.md). TSU keeps a level as a
list of parts, each with its place, turn and size (read by race.LapReader._pitch_parts), the goal lines and the playable area:
- the walls: the floor is filled from the middle until it meets something high enough to stop a car, within the playable area;
- the lines: the markings painted there, thin flat blocks, and a level's own meshes lying flat on the floor;
- the blocks: what stands inside.
All in the pitch's own frame: u to the right, v up from the first team's goal to the second's, the middle at 0, 0. Then the two
sections' content at a moment, a PitchView. No Qt here; turbohud.hud.pitch draws them."""

import itertools
import math
from dataclasses import dataclass

from turbohud.core.carnames import on_screen

# How a part is drawn, by its kind: 'box' its size is its box, 'round' a ball, 'mesh' triangles of its own, 'mark' painted.
BOXES = ('CuboidMesh', 'SlabMesh', 'RampMesh', 'TriangleMesh', 'IntersectionMesh')  # TS.DynamicMesh classes
MARKS = {  # painted markings of TSU's by prefab id: their width and length at size 1 (from levels whose lines meet)
    210: (0.5, 7.0),  # StartLine, what level makers draw a pitch with
    220: (0.5, 1.0),  # StartGridLine: turned round one point, a spot
    604: (0.15, 5.2),  # Line1
    605: (0.15, 2.6),
    610: (0.4, 5.2),  # LineThick
}
STANDS = 1.0  # what reaches this far over the floor stops a car
OVER = 3.0  # what begins this far over it is over the cars' heads
FLAT = 0.8  # a line lies within this of the floor
THIN = 1.6  # a flat block no wider than this is a line
GAP = 3.0  # a gap in a wall narrower than this is no way out
CELLS = 150  # the longer side of the filled floor, in cells
MOST_LINES = 0.15  # flat meshes covering more of the pitch than this are its floor, not its lines
NOTCH = 3  # notches in the walls' line up to twice this many cells wide are filled
EVENED = 4  # cells before and after a point of that line it is evened out over
LEAST = 0.3  # a floor filled to less of the playable area than this: the middle is walled in, not the pitch
GOAL_DEPTH = 5.0
POST = 3.0  # a part no larger than this is a post or a corner flag, no wall
BY_GOAL = 4.0  # what stands this near a goal is its frame, no wall


@dataclass(frozen=True)
class Part:
    kind: str  # 'box', 'round', 'mesh' or 'mark'
    place: tuple  # position, turn (degrees) and size, x y z each
    prefab: int = 0
    points: tuple = ()  # a mesh's corners, (x, y, z) each
    triangles: tuple = ()  # and its triangles: three places in `points` each, one after another


@dataclass(frozen=True)
class Goal:
    team: int  # whose goal it is, the one that defends it
    ends: tuple  # ((u, v), (u, v)) of its line
    net: tuple  # its corners, the line's ends first


@dataclass(frozen=True, eq=False)  # compared as the object it is: made once an event, looked at every frame
class Pitch:
    middle: tuple  # (x, z) in the game
    up: tuple  # the way of v there, (x, z), length 1
    floor: float  # its height
    walls: tuple  # ((u, v), ...) round it
    lines: tuple = ()  # polygons
    blocks: tuple = ()
    goals: tuple = ()

    def place(self, x, z):
        """(u, v) of a place in the game."""
        x, z = x - self.middle[0], z - self.middle[1]
        return (x * self.up[1] - z * self.up[0], x * self.up[0] + z * self.up[1])

    def turn(self, way):
        """A direction (x, z) in the frame."""
        x, z = way
        return (x * self.up[1] - z * self.up[0], x * self.up[0] + z * self.up[1])

    @property
    def bounds(self):
        """(left, foot, right, head) of the walls and the goals."""
        points = [*self.walls, *(point for goal in self.goals for point in goal.net)]
        across, along = [u for u, _v in points], [v for _u, v in points]
        return min(across), min(along), max(across), max(along)

    def upside_down(self, team):
        """Whether `team`'s own goal is at the head."""
        own = [goal.ends[0][1] + goal.ends[1][1] for goal in self.goals if goal.team == team]
        return bool(own) and own[0] > 0


def _turned(degrees):
    """The rotation of Unity's angles: round z, then x, then y."""
    x, y, z = (math.radians(angle) for angle in degrees)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return (
        (cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx),
        (cx * sz, cx * cz, -sx),
        (-sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx),
    )


def _placed(part, points):
    """`points` of a part of size 1 where it stands in the level."""
    px, py, pz, *turn, sx, sy, sz = part.place
    (a, b, c), (d, e, f), (g, h, i) = _turned(turn)
    found = []
    for x, y, z in points:
        x, y, z = x * sx, y * sy, z * sz
        found.append((a * x + b * y + c * z + px, d * x + e * y + f * z + py, g * x + h * y + i * z + pz))
    return found


CORNERS = tuple((x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5))


def _area(polygon):
    """Of a polygon, signed: over 0 against the clock."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(polygon, polygon[1:] + polygon[:1])) / 2


def outline(points):
    """The convex outline round `points` ((u, v), ...), against the clock."""
    points = sorted({(round(u, 3), round(v, 3)) for u, v in points})
    if len(points) < 3:
        return tuple(points)

    def half(row):
        chain = []
        for u, v in row:
            while len(chain) > 1:
                (au, av), (bu, bv) = chain[-2:]
                if (bu - au) * (v - bv) - (bv - av) * (u - bu) > 0:
                    break
                chain.pop()
            chain.append((u, v))
        return chain[:-1]

    return tuple(half(points) + half(points[::-1]))


def _narrow(polygon):
    """The least width of a convex polygon."""
    least = math.inf
    for (au, av), (bu, bv) in zip(polygon, polygon[1:] + polygon[:1]):
        long = math.hypot(bu - au, bv - av)
        if long > 0.01:
            least = min(
                least, max(abs((bu - au) * (v - av) - (bv - av) * (u - au)) for u, v in polygon) / long
            )
    return 0.0 if least is math.inf else least


def _grown(cells, across, steps):
    """`cells`, in rows of `across`, grown by `steps`, round at the corners."""
    count = len(cells)
    for step in range(steps):
        near = (-1, 1, -across, across)
        if not step % 2:
            near += (-across - 1, 1 - across, across - 1, across + 1)
        more = bytearray(cells)
        for at, inside in enumerate(cells):
            if inside:
                x = at % across
                for by in near:
                    there = at + by
                    if 0 <= there < count and abs(there % across - x) < 2:
                        more[there] = 1
        cells = more
    return cells


class _Floor:
    """The floor inside `bounds` (left, foot, right, head) as cells, some of them stopped by walls."""

    def __init__(self, bounds):
        left, foot, right, head = bounds
        self.left, self.foot = left, foot
        self.cell = max(right - left, head - foot, 1.0) / CELLS
        self.across = max(1, math.ceil((right - left) / self.cell - 0.01))
        self.along = max(1, math.ceil((head - foot) / self.cell - 0.01))
        self.stopped = bytearray(self.across * self.along)

    def stop(self, polygon, reach):
        """Stop the cells within `reach` of a convex polygon (against the clock)."""
        cell = self.cell
        us, vs = [u for u, _v in polygon], [v for _u, v in polygon]
        first = max(0, int((min(us) - reach - self.left) / cell))
        last = min(self.across - 1, int((max(us) + reach - self.left) / cell))
        low = max(0, int((min(vs) - reach - self.foot) / cell))
        high = min(self.along - 1, int((max(vs) + reach - self.foot) / cell))
        edges = []
        for (au, av), (bu, bv) in zip(polygon, polygon[1:] + polygon[:1]):
            long = math.hypot(bu - au, bv - av)
            if long > 1e-6:
                du, dv = (bu - au) / long, (bv - av) / long
                edges.append((du, dv, du * av - dv * au))
        for row in range(low, high + 1):
            v = self.foot + (row + 0.5) * cell
            start, end = first, last  # the cells of the row inside every edge
            for du, dv, base in edges:
                # du * v - dv * u - base >= -reach
                rest = du * v - base + reach
                if abs(dv) < 1e-9:
                    if rest < 0:
                        start = end + 1
                elif dv > 0:
                    end = min(end, math.floor((rest / dv - self.left) / cell - 0.5))
                else:
                    start = max(start, math.ceil((rest / dv - self.left) / cell - 0.5))
            if start <= end:
                at = row * self.across
                self.stopped[at + start : at + end + 1] = b'\1' * (end - start + 1)

    def filled(self, u, v):
        """The cells reached from the free one nearest to (u, v)."""
        across, along, stopped = self.across, self.along, self.stopped
        column, row = (u - self.left) / self.cell - 0.5, (v - self.foot) / self.cell - 0.5
        free = [at for at, wall in enumerate(stopped) if not wall]
        reached = bytearray(across * along)
        if not free:
            return reached
        first = min(free, key=lambda at: (at % across - column) ** 2 + (at // across - row) ** 2)
        reached[first] = 1
        todo = [first]
        while todo:
            at = todo.pop()
            x = at % across
            for there, inside in (
                (at - 1, x > 0),
                (at + 1, x < across - 1),
                (at - across, at >= across),
                (at + across, at < across * (along - 1)),
            ):
                if inside and not reached[there] and not stopped[there]:
                    reached[there] = 1
                    todo.append(there)
        return reached

    def smoothed(self, cells, steps):
        """`cells` with their small notches filled: grown by `steps` and taken back as far. Past the floor's edge its outermost
        cells go on, so that a wall near the edge stays one."""
        wide, room = self.across, 2 * steps + 1
        rows = [cells[at : at + wide] for at in range(0, len(cells), wide)]
        rows = [row[:1] * room + row + row[-1:] * room for row in rows]
        rows = rows[:1] * room + rows + rows[-1:] * room
        larger = wide + 2 * room
        found = _grown(b''.join(rows), larger, steps)
        found = _grown(bytes(not inside for inside in found), larger, steps)
        return bytearray(
            not found[(row + room) * larger + room + x] for row in range(self.along) for x in range(wide)
        )

    def contour(self, cells):
        """The outer edge of `cells` as ((u, v), ...), its steps smoothed away."""
        across, along = self.across, self.along
        follows = {}
        for at, inside in enumerate(cells):
            if not inside:
                continue
            x, y = at % across, at // across
            if y == 0 or not cells[at - across]:
                follows.setdefault((x, y), []).append((x + 1, y))
            if x == across - 1 or not cells[at + 1]:
                follows.setdefault((x + 1, y), []).append((x + 1, y + 1))
            if y == along - 1 or not cells[at + across]:
                follows.setdefault((x + 1, y + 1), []).append((x, y + 1))
            if x == 0 or not cells[at - 1]:
                follows.setdefault((x, y + 1), []).append((x, y))
        best = []
        while follows:
            start = here = next(iter(follows))
            loop = []
            while here in follows:
                loop.append(here)
                there = follows[here].pop()
                if not follows[here]:
                    del follows[here]
                here = there
                if here == start:
                    break
            if len(loop) > len(best):
                best = loop
        # Along the playable area's own edge exactly on it, so a straight side stays straight.
        best = [(_to_edge(x, across), _to_edge(y, along)) for x, y in best]
        points = [(self.left + x * self.cell, self.foot + y * self.cell) for x, y in best]
        for _ in range(2):  # the cells' steps along a slanted or curved wall become a smooth line
            points = _evened(points, EVENED)
        return simplified(points, self.cell * 0.12)


def _evened(points, reach):
    """A closed line with each point in the middle of those up to `reach` before and after it."""
    count, whole = len(points), 2 * reach + 1
    if count <= whole:
        return points
    us, vs = (sum(point[axis] for point in points[-reach:] + points[: reach + 1]) for axis in (0, 1))
    found = []
    for at in range(count):
        found.append((us / whole, vs / whole))
        gone, come = points[at - reach], points[(at + reach + 1) % count]
        us, vs = us + come[0] - gone[0], vs + come[1] - gone[1]
    return found


def _to_edge(at, last):
    return 0 if at <= 1 else last if at >= last - 1 else at


def simplified(points, within):
    """A closed line with fewer points, no further than `within` from it."""
    if len(points) < 5:
        return tuple(points)

    def kept(row):
        (au, av), (bu, bv) = row[0], row[-1]
        long = math.hypot(bu - au, bv - av)
        far, at = 0.0, 0
        for index in range(1, len(row) - 1):
            u, v = row[index]
            away = (
                abs((bu - au) * (v - av) - (bv - av) * (u - au)) / long
                if long > 1e-9
                else math.hypot(u - au, v - av)
            )
            if away > far:
                far, at = away, index
        if far <= within:
            return [row[0]]
        return kept(row[: at + 1]) + kept(row[at:])

    first = max(range(len(points)), key=lambda at: math.hypot(*points[at]))  # a corner
    row = points[first:] + points[: first + 1]
    half = max(range(len(row)), key=lambda at: math.dist(row[at], row[0]))
    return tuple(kept(row[: half + 1]) + kept(row[half:]))


def inside(polygon, u, v):
    """Whether (u, v) lies in the closed `polygon`."""
    found = False
    for (au, av), (bu, bv) in zip(polygon, polygon[1:] + polygon[:1]):
        if (av > v) != (bv > v) and u < (bu - au) * (v - av) / (bv - av) + au:
            found = not found
    return found


def usual_lines(bounds, goals, width=0.6):
    """A football pitch's lines for a level that has none of its own: the halfway line, the centre circle and a box before
    each goal, in the size of its goals."""
    left, _foot, right, _head = bounds
    lines = [((left, -width / 2), (right, -width / 2), (right, width / 2), (left, width / 2))]

    def line(a, b):
        long = math.dist(a, b) or 1.0
        du, dv = (b[1] - a[1]) / long * width / 2, (a[0] - b[0]) / long * width / 2
        return (
            (a[0] - du, a[1] - dv),
            (a[0] + du, a[1] + dv),
            (b[0] + du, b[1] + dv),
            (b[0] - du, b[1] - dv),
        )

    wide = min([math.dist(*goal.ends) for goal in goals], default=(right - left) / 5)
    radius = min(wide * 0.7, (right - left) / 5)
    ring = [
        (radius * math.cos(step * math.pi / 18), radius * math.sin(step * math.pi / 18)) for step in range(37)
    ]
    lines += [line(a, b) for a, b in itertools.pairwise(ring)]
    for goal in goals:
        (au, av), (bu, bv) = goal.ends
        long = math.dist(*goal.ends) or 1.0
        eu, ev = (bu - au) / long, (bv - av) / long  # along the goal line
        iu, iv = goal.ends[0][0] - goal.net[3][0], goal.ends[0][1] - goal.net[3][1]
        deep = math.hypot(iu, iv) or 1.0
        iu, iv = iu / deep, iv / deep  # into the pitch
        more, out = long * 0.4, long * 0.75
        a, b = (au - eu * more, av - ev * more), (bu + eu * more, bv + ev * more)
        c, d = (b[0] + iu * out, b[1] + iv * out), (a[0] + iu * out, a[1] + iv * out)
        lines += [line(a, d), line(d, c), line(c, b)]
    return tuple(lines)


def make_pitch(parts, goals, areas=(), half=None):
    """The Pitch of a level's `parts`, or None without goals. `goals`: ((team, (x, y, z), (x, y, z)), ...) the goal lines
    and who defends them; `areas`: the playable areas' corners, ((x, z), ...) each; `half`: the ends of the line across the
    middle, for a level without an area."""
    if not goals:
        return None
    middles = [((a[0] + b[0]) / 2, (a[2] + b[2]) / 2) for _team, a, b in goals]
    middle = (sum(x for x, _z in middles) / len(goals), sum(z for _x, z in middles) / len(goals))
    up = (0.0, 1.0)
    if len(goals) == 2:
        dx, dz = middles[1][0] - middles[0][0], middles[1][1] - middles[0][1]
        long = math.hypot(dx, dz)
        if long > 1:
            up = (dx / long, dz / long)
    frame = Pitch(middle, up, 0.0, ())
    marks = [part for part in parts if part.kind == 'mark' and part.prefab in MARKS]
    line_height = sum(a[1] + b[1] for _team, a, b in goals) / (2 * len(goals))
    heights = sorted(part.place[1] for part in marks if abs(part.place[1] - line_height) < 6)
    floor = heights[len(heights) // 2] if heights else line_height

    nets = []
    for (team, a, b), (mx, mz) in zip(goals, middles):
        ends = (frame.place(a[0], a[2]), frame.place(b[0], b[2]))
        (au, av), (bu, bv) = ends
        mu, mv = frame.place(mx, mz)
        long = math.dist(*ends) or 1.0
        nu, nv = (bv - av) / long * GOAL_DEPTH, (au - bu) / long * GOAL_DEPTH
        if nu * mu + nv * mv < 0:  # away from the middle
            nu, nv = -nu, -nv
        nets.append(Goal(team, ends, (*ends, (bu + nu, bv + nv), (au + nu, av + nv))))

    edges = [frame.place(x, z) for area in areas for x, z in area]
    if not edges:
        reach = max(math.dist(goal.ends[0], (0, 0)) for goal in nets)
        side = max((abs(frame.place(x, z)[0]) for x, _y, z in half or ()), default=0.0) or reach * 0.65
        edges = [(-side, -reach), (side, reach), *(point for goal in nets for point in goal.ends)]
    bounds = (
        min(u for u, _v in edges),
        min(v for _u, v in edges),
        max(u for u, _v in edges),
        max(v for _u, v in edges),
    )
    size = (bounds[2] - bounds[0]) * (bounds[3] - bounds[1])

    stands, flat, posts = [], [], []

    def stand(shapes):
        """Sort a part's `shapes` that stop a car: a wall, or a post, or a goal's frame (drawn as the goal)."""
        us, vs = [u for shape in shapes for u, _v in shape], [v for shape in shapes for _u, v in shape]
        box = (min(us), min(vs), max(us), max(vs))
        for goal in nets:
            gu, gv = [u for u, _v in goal.net], [v for _u, v in goal.net]
            if (
                box[0] > min(gu) - BY_GOAL
                and box[1] > min(gv) - BY_GOAL
                and box[2] < max(gu) + BY_GOAL
                and box[3] < max(gv) + BY_GOAL
            ):
                return
        (posts if max(box[2] - box[0], box[3] - box[1]) < POST else stands).extend(shapes)

    for part in parts:
        if part.kind == 'mark':
            if part.prefab in MARKS and abs(part.place[1] - floor) < FLAT:
                wide, long = MARKS[part.prefab]
                corners = [
                    (x * wide, 0, z * long) for x, z in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
                ]
                flat.append(outline([frame.place(x, z) for x, _y, z in _placed(part, corners)]))
        elif part.kind in ('box', 'round'):
            found = _placed(part, CORNERS)
            low, high = min(y for _x, y, _z in found), max(y for _x, y, _z in found)
            shape = outline([frame.place(x, z) for x, _y, z in found])
            if part.kind == 'round':
                (u, v), radius = frame.place(part.place[0], part.place[2]), abs(part.place[6]) / 2
                shape = tuple(
                    (u + radius * math.cos(step * math.pi / 8), v + radius * math.sin(step * math.pi / 8))
                    for step in range(16)
                )
            if len(shape) < 3:
                continue
            if high > floor + STANDS and low < floor + OVER:
                stand([shape])
            elif abs(high - floor) < FLAT and _narrow(shape) <= THIN:
                flat.append(shape)
        elif part.kind == 'mesh':
            corners = _placed(part, part.points)
            found = [corners[at] for at in part.triangles]
            lying, standing = [], []
            for at in range(0, len(found) - 2, 3):
                three = found[at : at + 3]
                low, high = min(y for _x, y, _z in three), max(y for _x, y, _z in three)
                if high < floor - FLAT or low > floor + OVER:
                    continue
                shape = tuple(frame.place(x, z) for x, _y, z in three)
                if high - low < 0.2 and abs(high - floor) < FLAT:
                    lying.append(shape if _area(shape) > 0 else shape[::-1])
                elif high > floor + STANDS:
                    standing.append(outline(shape))
            if standing:
                stand(standing)
            left, foot, right, head = bounds
            within = all(
                left - 0.5 < u < right + 0.5 and foot - 0.5 < v < head + 0.5
                for shape in lying
                for u, v in shape
            )  # not lettering that lies half outside
            if within and sum(abs(_area(shape)) for shape in lying) < size * MOST_LINES:
                flat += lying

    ground = _Floor(bounds)
    walls = [shape for shape in stands if len(shape) > 1 and not _covers(shape, bounds, size)]
    for shape in walls:
        ground.stop(shape, GAP / 2)
    cells = ground.filled(0.0, 0.0)
    corners = ((bounds[0], bounds[1]), (bounds[2], bounds[1]), (bounds[2], bounds[3]), (bounds[0], bounds[3]))
    share = sum(cells) / len(cells)
    if share < LEAST:
        round_it = corners
    else:
        cells = _grown(cells, ground.across, max(1, round(GAP / 2 / ground.cell)))
        cells = ground.smoothed(cells, NOTCH)
        round_it = corners if sum(cells) / len(cells) > 0.997 else ground.contour(cells)

    def middle_of(shape):
        return sum(u for u, _v in shape) / len(shape), sum(v for _u, v in shape) / len(shape)

    lines = tuple(
        shape for shape in flat if len(shape) > 2 and any(inside(round_it, *point) for point in shape)
    )
    blocks = tuple(
        shape
        for shape in walls + posts
        if len(shape) > 2 and abs(_area(shape)) > 0.5 and inside(round_it, *middle_of(shape))
    )
    if sum(abs(_area(shape)) for shape in lines) < size * 0.0005:
        lines = usual_lines(bounds, nets)
    return Pitch(middle, up, floor, tuple(round_it), lines, blocks, tuple(nets))


def _covers(shape, bounds, size):
    """Whether a part is the floor or a hill over much of it, not a wall."""
    left, foot, right, head = bounds
    us, vs = [u for u, _v in shape], [v for _u, v in shape]
    over = max(0.0, min(max(us), right) - max(min(us), left)) * max(
        0.0, min(max(vs), head) - max(min(vs), foot)
    )
    return min(over, abs(_area(shape))) > 0.4 * size


# The two sections (asked for by the user on 2026-12-23, who chose from samples).
LOOKS = {  # the Pitch map's, for the player to choose (Settings.pitch_look): key -> (name, what it is)
    'grass': ('Grass', 'Like a real pitch; Tint % makes only the grass see-through'),
    'dark': ('Dark', 'A dark box, the ends in the teams\' colours'),
    'lines': ('Lines only', 'Just the lines and the cars, without a box'),
}
DEFAULT_LOOK = 'grass'
BALL_RADIUS = 1.5  # lying on the floor its middle is this far over it (measured)
BALL_HIGH = 15.0  # from this height on the ball is drawn at its largest
MOST_CARRY = (
    0.15  # race seconds a car or the ball is carried on: TSU keeps their places about 12 times a second
)
SECOND = 10_000  # the race clock's units in a second
PACE_STEPS = 5  # changes of the race clock its pace is taken from
JUMP = 25.0  # moved further than this at once it was put there
STEP = (
    0.05  # places change by this much at a time, headings by a degree: drawn no more often than an eye sees
)


def look_value(value):
    return value if isinstance(value, str) and value in LOOKS else DEFAULT_LOOK


def turned_box(box, lying):
    """`box` (x, y, width, height) for the pitch to lie in or, not `lying`, to stand in, round the same middle: the map lies in a
    box wider than tall."""
    x, y, width, height = box
    if (width > height) == lying:
        return box
    if width == height:  # a square stands
        return (x - width // 4, y, width + width // 2, height)
    return (x + (width - height) // 2, y + (height - width) // 2, height, width)


@dataclass(frozen=True)
class Dot:
    """A car on the pitch."""

    place: tuple  # (u, v)
    way: tuple  # where it points, (u, v), length 1
    team: int
    mine: bool = False
    flag: str = ''  # '#rrggbb' of a flag it carries (the Arena map)


@dataclass(frozen=True)
class Ball:
    place: tuple
    height: float = 0.0  # over the floor


@dataclass(frozen=True)
class PitchView:
    pitch: Pitch
    cars: tuple = ()  # Dots, the player's last
    balls: tuple = ()
    team: int = 0  # the player's, or the watched driver's; 0: none
    picture: bool | None = None  # PictureSide.turned

    @property
    def me(self):
        return self.cars[-1] if self.cars and self.cars[-1].mine else None

    @property
    def turned(self):
        """Whether the map is turned round, to have the sides of TSU's Soccer camera."""
        return assumed_turned(self.pitch) if self.picture is None else self.picture

    @property
    def target(self):
        """The goal to shoot at: the nearest of the other teams'."""
        me = self.me
        others = [goal for goal in self.pitch.goals if goal.team != self.team]
        if me is None or not self.team or not others:
            return None
        return min(others, key=lambda goal: math.dist(me.place, middle_between(*goal.ends)))


def as_on_map(lines, pitch, turned=False):
    """The two teams' `lines` (each with its `team`) in the order of their ends on the Pitch map: first the one at the bottom, or at
    the left where it lies. A viewer of the user's video saw Yellow left on the score and right on the map (2026-12-24). `turned`:
    the map is (PitchView.turned). As they are without a pitch, with other than two teams, or where the goals are not these teams'."""
    ends = {goal.team for goal in pitch.goals} if pitch is not None else set()
    if len(lines) != 2 or {line.team for line in lines} != ends:
        return lines
    return tuple(sorted(lines, key=lambda line: pitch.upside_down(line.team) != turned))


def assumed_turned(pitch):
    """Whether the map has to be turned to have the sides of TSU's Soccer camera (key 0), whatever camera is in use: the user,
    2026-12-24. It has the pitch's long side across the picture (`verticalLongSide` false in TSU's camera.json). That it looks
    along +z, or along +x at a pitch along z, is assumed until measured: PictureSide's line in the log tells."""
    x, z = pitch.up
    return x < 0 if abs(x) > abs(z) else z > 0


def picture_turned(pitch, view):
    """Whether the goal at the map's foot is the right one in TSU's picture, by its camera's `view` (carnames.NamesRead), so
    that the map has to be turned to have the picture's sides. None where it is not as the Soccer camera's: steeply down, the
    goals straight left and right."""
    if view[6] < math.sin(math.radians(STEEP)):  # how much the camera looks down
        return None
    x, z = pitch.up
    across = view[0] * x + view[8] * z
    # Up the picture over the ground, also with the camera looking straight down.
    along = (view[1] - view[2]) * x + (view[9] - view[10]) * z
    return across < 0 if abs(along) < STRAIGHT * abs(across) else None


class PictureSide:
    """Which way round the map is, by TSU's Soccer camera, looked up once a match and kept (asked for by the user on 2026-12-24):
    measured while that camera shows, else assumed_turned."""

    def __init__(self):
        self.reset()

    def reset(self):
        """Look again: another match, or TurboHUD has just pressed a camera's key."""
        self.turned = None  # as measured; None: assumed_turned
        self.settled = False
        self._match = self._answer = self._since = self._began = None
        self._clock = 0

    def update(self, state, view, now):
        """`state`: the race (race.LapState) or None; `view`: TSU's camera as just read, or None. True as it is settled."""
        if state is None or state.pitch is None:
            self.reset()
            return False
        pitch = state.pitch
        match = (pitch.middle, pitch.up, state.replay, state.spectating)
        if match != self._match or (not state.replay and state.clock < self._clock):
            self.reset()
            self._match = match
        self._clock = state.clock
        if self.settled or view is None:
            return False
        if self._began is None:
            self._began = now
        turned = picture_turned(pitch, view)
        if turned is None or turned != self._answer:
            self._answer, self._since = turned, now
        measured = turned is not None and now - self._since >= SIDE_STEADY
        if not measured and now - self._began < SIDE_LOOK:
            return False
        self.settled, self.turned = True, turned if measured else None
        return True


def goals_of(numbers, teams):
    """Whose goal each is, by TSU's team numbers (their colours), from the `numbers` of its goal list and the `teams` playing,
    in their order. TSU's teams can be any two of ten, Yellow and Emerald as well as Blue and Red: where the list only counts
    the teams (first, second), the first goal is the first team's. As they are where they cannot be told."""
    if not teams or set(numbers) <= set(teams):
        return tuple(numbers)
    first = min(numbers, default=0)
    places = [number - (0 if first == 0 else 1) for number in numbers]
    if all(0 <= place < len(teams) for place in places):
        return tuple(teams[place] for place in places)
    return tuple(numbers)


def middle_between(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def _stepped(value, step=STEP):
    return round(round(value / step) * step, 3)


@dataclass(frozen=True)
class _Seen:
    """A car or the ball as last read."""

    place: tuple
    velocity: tuple
    way: tuple | None  # where it last pointed
    came: float  # when the place came, and the race clock then
    clock: int
    gap: float  # race seconds from the place before to this one: about when the next is due
    miss: tuple  # from the place to where it was shown just before

    def at(self, now, pace):
        """Where it is shown at `now`: carried on, what it was off by gone when the next place is due."""
        ahead = min(max(now - self.came, 0.0) * pace, self.gap)
        left = 1 - ahead / self.gap if self.gap else 0.0
        return tuple(at + v * ahead + off * left for at, v, off in zip(self.place, self.velocity, self.miss))


# A map over the play (the user, 2026-12-24, with TSU's Soccer camera, which shows the pitch from above): see-through while a
# car or the ball is under it.
UNDER_LEVEL = 0.15  # how much of it is left then
UNDER_LEVEL_TEXT = 0.3  # of any other section, such as the score: still readable
SIDE_STEADY = (
    2.0  # seconds TSU's camera shows the goals the same way round before the map takes it (PictureSide)
)
SIDE_LOOK = 10.0  # and how long it is looked for at most
STRAIGHT = 0.05  # the goals this near to level in the picture: some 3 degrees
STEEP = 60  # degrees down: TSU's Soccer camera has 75, the trackside one 40
NEVER_THROUGH = (
    'radar',
    'compass',
    'crosshair',
)  # meant to be round the player's own car, or over the others
# A car's room round its middle, in the game's units (one is some 4 long): only once part of it is under the map. With 5 the map
# faded for cars beside it more often than for those under it (the user, 2026-12-24).
UNDER_REACH = 1.0
UNDER_HOLD = 0.35  # seconds after the last one has left before it comes back
UNDER_GO, UNDER_COME = 0.15, 0.3  # seconds it takes to go and to come back


def is_under(box, area, view, projection, places):
    """Whether any of `places` ((x, y, z) in the game) is drawn under `box` (x, y, width, height), by TSU's camera
    (carnames.NamesRead) and `area`, where its picture is, both on the desktop."""
    left, top, width, height = box
    for place in places:
        seen = on_screen(place, view, projection, area[2:])
        if seen is None or not (0 <= seen[0] <= area[2] and 0 <= seen[1] <= area[3]):
            continue  # behind the camera or outside the picture
        x, y, room = (
            area[0] + seen[0],
            area[1] + seen[1],
            UNDER_REACH * abs(projection[5]) / seen[2] * area[3] / 2,
        )
        if left - room < x < left + width + room and top - room < y < top + height + room:
            return True
    return False


class SeeThrough:
    """How much of a section shows, 1 to `least`, gently."""

    def __init__(self, least=UNDER_LEVEL):
        self.least = least
        self.level = 1.0
        self._last_under = self._at = None

    def update(self, under, now):
        if under:
            self._last_under = now
        gone = self._last_under is not None and now - self._last_under < UNDER_HOLD
        since = 0.0 if self._at is None else max(now - self._at, 0.0)
        self._at, room = now, 1.0 - self.least
        if gone:
            self.level = max(self.level - since / UNDER_GO * room, self.least)
        else:
            self.level = min(self.level + since / UNDER_COME * room, 1.0)
        return self.level


class PitchMotion:
    """Carries the cars and the ball on between the game's updates, so that they move smoothly: at the pace the race clock
    goes, so in a recording played slower or faster too (at full pace they shot ahead and jumped back, seen as flicker by the user on
    2026-12-23), and never further than one update's time. What an update puts elsewhere than shown is made up for by the next."""

    def __init__(self):
        self.marked = (
            None  # the driver shown as the watched one, where not the camera's (watched.SteadyWatched)
        )
        self.side = PictureSide()
        self.seen = {}  # who -> _Seen
        self.steps = []  # (now, clock) of the last changes of the race clock

    def _pace(self, now, clock):
        """Race seconds to a second."""
        if self.steps and (
            clock < self.steps[-1][1] or clock - self.steps[-1][1] > SECOND
        ):  # moved in a replay
            self.steps.clear()
            self.seen.clear()
        if not self.steps or clock != self.steps[-1][1]:
            self.steps = [*self.steps[1 - PACE_STEPS :], (now, clock)]
        (began, first), (ended, last) = self.steps[0], self.steps[-1]
        return (last - first) / SECOND / (ended - began) if ended > began else 0.0

    def _moved(self, who, place, velocity, forward, now, clock, pace):
        """(place now, way) of `who`, last read at `place`, (x, z) in the game."""
        last = self.seen.get(who)
        if last is None or last.place != place:
            way, gap, miss = None, 0.0, (0.0, 0.0)
            if last is not None:
                way, gap = last.way, (clock - last.clock) / SECOND
                shown = last.at(now, pace)
                if math.dist(place, shown) < JUMP:
                    miss = (shown[0] - place[0], shown[1] - place[1])
            if velocity is None:  # online a client gets places only
                velocity = (0.0, 0.0)
                if last is not None and 0.01 < gap < 0.5 and math.dist(place, last.place) < JUMP:
                    velocity = tuple((b - a) / gap for a, b in zip(last.place, place))
            speed = math.hypot(*velocity)
            if speed > 1.5:
                way = (velocity[0] / speed, velocity[1] / speed)
            last = self.seen[who] = _Seen(place, velocity, way, now, clock, min(gap, MOST_CARRY), miss)
        way = last.way
        if forward is not None and any(forward):
            long = math.hypot(*forward)
            way = (forward[0] / long, forward[1] / long)
        return last.at(now, pace), way

    def view(self, pitch, players, balls, followed=None, now=0.0, clock=0, flags=None):
        """The PitchView of `players` (race.PlayerState) and `balls` ((x, y, z, velocity x, velocity z), ...) read at `clock`
        and drawn at `now`; `followed`: the driver a spectator watches; `flags`: {name: the colour of the flag they carry}."""
        if pitch is None:
            self.seen.clear()
            self.steps.clear()
            return None
        pace = self._pace(now, clock)
        cars, team = [], 0
        for player in players:
            if player.position is None:
                continue
            place, way = self._moved(
                player.name, tuple(player.position), player.velocity, player.forward, now, clock, pace
            )
            if self.marked is not None:
                mine = player.name == self.marked
            else:
                mine = player.local or (followed is not None and player.name == followed)
            if mine:
                team = player.team
            u, v = pitch.turn(way or pitch.up)
            angle = math.radians(round(math.degrees(math.atan2(u, v))))
            place = tuple(_stepped(value) for value in pitch.place(*place))
            cars.append(
                Dot(
                    place,
                    (math.sin(angle), math.cos(angle)),
                    player.team,
                    mine,
                    (flags or {}).get(player.name, ''),
                )
            )
        cars.sort(key=lambda car: car.mine)
        shown = []
        for index, (x, y, z, vx, vz) in enumerate(balls):
            place, _way = self._moved(('ball', index), (x, z), (vx, vz), None, now, clock, pace)
            place = tuple(_stepped(value) for value in pitch.place(*place))
            shown.append(Ball(place, _stepped(max(y - pitch.floor - BALL_RADIUS, 0.0), 0.1)))
        return PitchView(pitch, tuple(cars), tuple(shown), team, self.side.turned)


def _sample():
    pitch = make_pitch(
        (),
        ((1, (-10, 0, -82), (10, 0, -82)), (2, (-10, 0, 82), (10, 0, 82))),
        (((-55, -95), (55, -95), (55, 95), (-55, 95)),),
    )
    cars = [
        Dot((u, v), (math.sin(math.radians(way)), math.cos(math.radians(way))), team, mine)
        for u, v, way, team, mine in (
            (24, -48, -10, 1, False),
            (3, -74, 5, 1, False),
            (18, 30, 200, 2, False),
            (-14, 52, 170, 2, False),
            (2, 76, 180, 2, False),
            (-32, 22, 20, 1, False),
            (-6, -8, 40, 1, True),
        )
    ]
    return PitchView(pitch, tuple(cars), (Ball((10, 12), 6.0),), 1, picture=False)


PITCH_SAMPLE = _sample()
