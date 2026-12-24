"""The arrow to the ball (asked for by the user on 2026-12-24, a player's idea): in a Soccer match, while the ball is outside
TSU's picture, a mark at the picture's edge says which way it is and how far. By TSU's own camera, read for the names above the
cars (core.carnames), so on Windows and the Mac.

No Qt here; turbohud.overlay.ball_arrow draws it."""

import math
from dataclasses import dataclass

from turbohud.core.carnames import NEAREST, on_screen
from turbohud.core.pitch import BALL_RADIUS

OUT_FOR = 0.15  # seconds the ball is out before the arrow comes: not as it only touches the edge
FADE = 0.15  # seconds the arrow takes to come or go
GLIDE = 0.07  # seconds in which it turns most of the way to where the ball is now: TSU keeps the ball 12 times a second


@dataclass(frozen=True)
class Arrow:
    x: float  # its middle, from the picture's left and top
    y: float
    angle: float  # where it points, in radians clockwise from up the screen
    far: float | None  # from your car (or the watched one) to the ball, in metres; None: not known
    level: float  # 0 gone to 1 whole


def way_to(place, view, projection, size):
    """(whether the ball at `place` is wholly out of a picture of `size`, whether its middle is, the angle to it from the
    picture's middle, in radians clockwise from up)."""
    width, height = size
    seen = on_screen(place, view, projection, size)
    if seen is not None:
        x, y, depth = seen
        room = BALL_RADIUS * abs(projection[5]) / max(depth, NEAREST) * height / 2
        middle_out = not (0 <= x <= width and 0 <= y <= height)
        out = x < -room or x > width + room or y < -room or y > height + room
        return out, middle_out, math.atan2(x - width / 2, height / 2 - y)
    # Behind the camera nothing has a place in the picture: by the ground instead, straight behind is down.
    back = [sum(view[4 * axis + i] * place[axis] for axis in range(3)) + view[12 + i] for i in range(3)]
    dx, dz = (sum(view[4 * axis + i] * back[i] for i in range(3)) for axis in (0, 2))
    # Ahead over the ground, also for a camera that looks straight down.
    ahead = dx * (view[1] - view[2]) + dz * (view[9] - view[10])
    aside = dx * view[0] + dz * view[8]
    long = math.hypot(view[1] - view[2], view[9] - view[10]) or 1.0
    return True, True, math.atan2(aside, ahead / long)


def at_edge(angle, size, inset):
    """Where the line from the picture's middle at `angle` meets its edge, `inset` within it."""
    dx, dy = math.sin(angle), -math.cos(angle)
    across, down = max(size[0] / 2 - inset, 1.0), max(size[1] / 2 - inset, 1.0)
    reach = min(
        across / abs(dx) if abs(dx) > 1e-9 else math.inf, down / abs(dy) if abs(dy) > 1e-9 else math.inf
    )
    return size[0] / 2 + dx * reach, size[1] / 2 + dy * reach


class BallArrow:
    """The arrow from one look to the next (`update`)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._since = None  # since when the ball has been out
        self._out = False
        self._angle = self._far = self._at = None
        self._level = 0.0

    def update(self, read, balls, size, inset, now):
        """The Arrow to show at `now` (seconds), or None. `read`: carnames.NamesRead; `balls`: (x, y, z, ...) each; `size`: of
        TSU's picture; `inset`: how far within its edge the arrow's middle stays."""
        passed = 0.0 if self._at is None else max(now - self._at, 0.0)
        self._at = now
        own = next((car.place for car in read.cars if car.own), None)
        ball = min(balls, key=lambda b: 0.0 if own is None else math.dist(b[:3], own), default=None)
        if ball is None:
            self._out, self._since = False, None
        else:
            out, middle_out, angle = way_to(ball[:3], read.view, read.projection, size)
            self._out = middle_out if self._out else out  # once out, until its middle is in again
            if not self._out:
                self._since = None
            else:
                if self._since is None:
                    self._since = now
                if self._level <= 0.0 or self._angle is None:
                    self._angle = angle
                else:
                    turn = (angle - self._angle + math.pi) % (2 * math.pi) - math.pi  # the short way round
                    self._angle += turn * (1.0 - math.exp(-passed / GLIDE))
                self._far = None if own is None else math.hypot(ball[0] - own[0], ball[2] - own[2])
        shown = self._out and now - self._since >= OUT_FOR
        self._level = min(max(self._level + (passed if shown else -passed) / FADE, 0.0), 1.0)
        if self._level <= 0.0:
            return None
        return Arrow(*at_edge(self._angle, size, inset), self._angle, self._far, self._level)
