"""The Crosshair's moving mark (asked for by the user on 2026-12-31, after a fighter jet's): where in TSU's picture the car's nose
points, beside the mark that stays. Missiles fly straight, without a drop (the user), so it is a point on the line out of the nose,
as far ahead as the player says. By TSU's own camera and where TSU draws the car, read for the names above the cars
(core.carnames), so on Windows and the Mac.

No Qt here; turbohud.overlay.aim_mark draws it."""

import math
from dataclasses import dataclass

from turbohud.core.carnames import CUT, on_screen

GLIDE = 0.05  # seconds in which it goes most of the way to where the nose points now: the car shakes on its springs
FADE = 0.15  # seconds it takes to come or go


@dataclass(frozen=True)
class Mark:
    x: float  # its middle, from the picture's left and top
    y: float
    level: float  # 0 gone to 1 whole
    held: bool  # at the picture's edge, the place itself out of it


def point_ahead(car, far):
    """The world place `far` ahead of a carnames.NamedCar's nose; None where its way is not read."""
    return None if car.nose is None else tuple(at + far * way for at, way in zip(car.place, car.nose))


def within(x, y, size, inset):
    """(x, y, whether it was out): a place out of a picture of `size` drawn in to `inset` within its edge, on the line from its
    middle."""
    middle_x, middle_y = size[0] / 2, size[1] / 2
    across, down = max(middle_x - inset, 1.0), max(middle_y - inset, 1.0)
    over = max(abs(x - middle_x) / across, abs(y - middle_y) / down)
    if over <= 1.0:
        return x, y, False
    return middle_x + (x - middle_x) / over, middle_y + (y - middle_y) / over, True


class Aim:
    """The moving mark from one look to the next (`update`)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._at = self._place = self._held = self._camera = self._driver = None
        self._level = 0.0

    def update(self, read, size, far, inset, now):
        """The Mark to show at `now` (seconds), or None. `read`: carnames.NamesRead; `size`: of TSU's picture; `far`: how far
        ahead of the nose; `inset`: how far within the picture's edge its middle stays."""
        passed = 0.0 if self._at is None else max(now - self._at, 0.0)
        self._at = now
        own = next((car for car in read.cars if car.own), None)
        point = None if own is None else point_ahead(own, far)
        # Behind the camera (one that looks at the car's front) it has no place in the picture.
        seen = None if point is None else on_screen(point, read.view, read.projection, size)
        if seen is not None:
            x, y, held = within(*seen[:2], size, inset)
            camera = _eye(read.view)
            cut = self._camera is not None and math.dist(camera, self._camera) > CUT
            if self._place is None or self._level <= 0.0 or cut or own.name != self._driver:
                self._place = x, y  # another camera or car: there at once, not across the picture
            else:
                share = 1.0 - math.exp(-passed / GLIDE)
                self._place = tuple(old + (new - old) * share for old, new in zip(self._place, (x, y)))
            self._held, self._camera, self._driver = held, camera, own.name
        self._level = min(max(self._level + (passed if seen is not None else -passed) / FADE, 0.0), 1.0)
        if self._level <= 0.0 or self._place is None:
            return None
        return Mark(*self._place, self._level, self._held)


def _eye(view):
    """Where in the world the camera of `view` stands."""
    return tuple(-sum(view[4 * axis + i] * view[12 + i] for i in range(3)) for axis in range(3))


def line_between(fixed, moving, gap):
    """The line from the mark that stays to the moving one, `gap` clear of the middle of each: ((x, y), (x, y)), or None where they
    are too close for one."""
    dx, dy = moving[0] - fixed[0], moving[1] - fixed[1]
    long = math.hypot(dx, dy)
    if long <= 2 * gap + 1:
        return None
    ux, uy = dx / long, dy / long
    return (fixed[0] + ux * gap, fixed[1] + uy * gap), (moving[0] - ux * gap, moving[1] - uy * gap)
