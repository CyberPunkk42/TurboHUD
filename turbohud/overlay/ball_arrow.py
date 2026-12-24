"""The window of the arrow to the ball (core.ballarrow says where): small, see-through, clicks going through to TSU. It moves
along the edge of TSU's picture, as often as the screen shows a picture, while the ball is out of it."""

import math
import sys
import time

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from turbohud.core.ballarrow import BallArrow
from turbohud.core.carnames import STALE
from turbohud.hud.painter import cap_height, outlined_text, text_advance
from turbohud.hud.pitch import INK, _paint_ball
from turbohud.overlay.window import window_flags

SHARE = 0.165  # the window's side, as a share of TSU's picture's height
LEAST = 110
SIDE = 180  # the side the drawing's measures are for
# How far the ball's middle stays from the picture's edge, as a share of the side: room for the point. The distance is on the
# inner side, so the window reaches over the edge with nothing in it.
INSET = 0.33
EVERY = 16  # milliseconds between two steps while a match is on
BACK = (12, 16, 22, 170)


def draw_arrow(painter, side, angle, far):
    """The ball on a dark disc, a point at the side it is on, its distance at the other."""
    painter.setRenderHint(QPainter.Antialiasing)
    middle, scale = side / 2, side / SIDE
    painter.save()
    painter.translate(middle, middle)
    painter.rotate(math.degrees(angle))
    painter.setPen(QPen(QColor(INK), 1.5 * scale))
    painter.setBrush(QColor('#ffffff'))
    painter.drawPolygon(
        QPolygonF([QPointF(x * scale, y * scale) for x, y in ((0, -50), (15, -29), (-15, -29))])
    )
    painter.restore()
    painter.setPen(QPen(QColor(255, 255, 255, 200), 1.5 * scale))
    painter.setBrush(QColor(*BACK))
    painter.drawEllipse(QPointF(middle, middle), 24 * scale, 24 * scale)
    _paint_ball(painter, QPointF(middle, middle), 0.0, 15 * scale, scale)
    if far is None:
        return
    text, size = f'{far:.0f} m', max(9, round(17 * scale))
    # Beside the disc it has the least room, its outline too: smaller in a wide font (Orbitron was cut off, 2026-12-24).
    room = middle - 29 * scale
    while size > 1 and text_advance(text, size) + 1 + 0.2 * size > room:
        size -= 1
    wide, tall = text_advance(text, size), cap_height(size)
    # Across from the point, clear of the disc all the way round, so that it slides round it as the arrow turns.
    x = middle - math.sin(angle) * (29 * scale + wide / 2)
    y = middle + math.cos(angle) * (31 * scale + tall / 2)
    outlined_text(painter, x - wide / 2, y + tall / 2, text, size, QColor('#ffffff'), QColor(INK))


def in_points(area, screens):
    """`area` (native.game_area) as Qt places windows, on the one of `screens` it lies on: on Windows it is in the screen's
    own pixels."""
    x, y = area[0] + area[2] / 2, area[1] + area[3] / 2
    for screen in screens:
        place, ratio = screen.geometry(), screen.devicePixelRatio()
        left, top = place.x(), place.y()
        if left <= x < left + place.width() * ratio and top <= y < top + place.height() * ratio:
            return (
                left + (area[0] - left) / ratio,
                top + (area[1] - top) / ratio,
                area[2] / ratio,
                area[3] / ratio,
            )
    return area


class BallArrowWindow(QWidget):
    """`source()` gives (carnames.NamesRead, TSU's picture (native.game_area), the balls), or None while no arrow may show."""

    on_canvas = False  # its own window, also where the sections share one (the Mac)

    def __init__(self, source, native):
        super().__init__(None, window_flags())
        self.source, self.native = source, native
        self.arrow = None  # core.ballarrow.Arrow as shown
        self._motion = BallArrow()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self.step)
        self.setWindowTitle('TurboHUD - Ball Arrow')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)

    def set_on(self, on):
        """Whether a match is on in which it may show."""
        if on == self._timer.isActive():
            return
        if on:
            self._timer.start(EVERY)
        else:
            self._timer.stop()
            self._gone()

    def _gone(self):
        self._motion.reset()
        self.arrow = None
        if self.isVisible():
            self.hide()

    def step(self):
        now = time.perf_counter()
        found = self.source()
        if found is None or now - found[0].at > STALE:
            self._gone()
            return
        read, area, balls = found
        if sys.platform == 'win32':
            area = in_points(area, QGuiApplication.screens())
        side = max(round(area[3] * SHARE), LEAST)
        arrow = self._motion.update(read, balls, area[2:], side * INSET, now)
        if arrow is None:
            self.arrow = None
            if self.isVisible():
                self.hide()
            return
        self.arrow = arrow
        self.setGeometry(round(area[0] + arrow.x - side / 2), round(area[1] + arrow.y - side / 2), side, side)
        if not self.isVisible():
            self.show()
            self.native.raise_window(self)
        self.update()

    def paintEvent(self, _event):
        if self.arrow is None:
            return
        painter = QPainter(self)
        painter.setOpacity(self.arrow.level)
        draw_arrow(painter, min(self.width(), self.height()), self.arrow.angle, self.arrow.far)
        painter.end()
