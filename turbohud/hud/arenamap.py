"""Drawing the Arena map (core.arenamap), the same in every HUD style: the floor learnt so far, kept as an image until it has
grown, and the cars on it as on the Pitch map, a flag beside whoever carries one."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath

from turbohud.core.arenamap import CELL
from turbohud.core.hud import ARENA_MAP_SIZE
from turbohud.core.trackmap import map_transform
from turbohud.hud.graphs import TEAM_SCORE_BACK
from turbohud.hud.painter import draw_carried_at, grounded, kept_shape
from turbohud.hud.pitch import _paint_car, _panel, _round_pen

FLOOR, EDGE = '#59626d', '#a4acb5'
CAR = 6.5  # its size at scale 1, in pixels
FLAG = 15  # the carried flag's font size


def draw_arena(painter, width, height, view):
    """`view` (an ArenaView) in a box `width` x `height`, x to the right and z up as on the track map."""
    scale = min(width, height) / min(ARENA_MAP_SIZE)
    fit, across, down = map_transform(view.bounds, (width, height), 9 * scale)

    def place(x, z):
        return QPointF(across + x * fit, down - z * fit)

    def still(inside):
        inside.setRenderHint(QPainter.Antialiasing)
        _panel(inside, width, height, scale)
        if view.floor is None:
            return
        path = QPainterPath()
        path.setFillRule(Qt.WindingFill)
        for z, first, after in view.floor.runs:
            path.addRect(QRectF(place(first * CELL, (z + 1) * CELL), place(after * CELL, z * CELL)))
        # The edge first, round all of it, then the floor over its inner half: no line between two rows.
        inside.setPen(_round_pen(QColor(EDGE), CELL * fit + 2.4 * scale))
        inside.drawPath(path)
        inside.setPen(_round_pen(QColor(FLOOR), CELL * fit))
        inside.setBrush(QColor(FLOOR))
        inside.drawPath(path)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    key = ('arena', view.floor, grounded(TEAM_SCORE_BACK).rgba())
    kept_shape(painter, key, QRectF(0, 0, width, height), still)
    painter.setClipRect(QRectF(0, 0, width, height), Qt.IntersectClip)
    for car in sorted(view.cars, key=lambda car: (bool(car.flag), car.mine)):  # the carriers over the others
        at = place(*car.place)
        _paint_car(painter, at, math.degrees(math.atan2(*car.way)), CAR * scale, car, scale)
        if car.flag:
            draw_carried_at(painter, at.x() + 9 * scale, at.y() - 8 * scale, FLAG * scale, car.flag)
    painter.restore()
