"""The window of the Crosshair's moving mark (core.aim says where): see-through, clicks going through to TSU, over TSU's picture as
often as the screen shows a picture. Only as large as the mark, or as the mark and the line to it."""

import math
import sys
import time
from dataclasses import replace

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget

from turbohud.core.aim import Aim, line_between
from turbohud.core.carnames import STALE
from turbohud.hud.crosshair import EDGE, EDGE_COLOUR, draw_crosshair
from turbohud.overlay.ball_arrow import in_points
from turbohud.overlay.window import window_flags

EVERY = 16  # milliseconds between two steps while it may show
ROOM = 3  # pixels round the mark for its dark edge
# With the line the window reaches from one mark to the other. Its edges go in steps this large, so that it seldom changes size.
GRID = 64


def around(points, room):
    """(x, y, width, height) round `points`, `room` clear of each, its edges in steps of GRID."""
    left, top = (math.floor((min(p[i] for p in points) - room) / GRID) * GRID for i in (0, 1))
    right, foot = (math.ceil((max(p[i] for p in points) + room) / GRID) * GRID for i in (0, 1))
    return left, top, right - left, foot - top


class AimWindow(QWidget):
    """`source()` gives (carnames.NamesRead, TSU's picture (native.game_area), the core.crosshair.Crosshair, the box of the mark that
    stays (x, y, width, height)), or None while it may not show."""

    on_canvas = False  # its own window, also where the sections share one (the Mac)

    def __init__(self, source, native):
        super().__init__(None, window_flags())
        self.source, self.native = source, native
        self.mark = None  # core.aim.Mark as shown
        self.look = self.middle = self.line = None
        self.side = 0
        self._motion = Aim()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self.step)
        self.setWindowTitle('TurboHUD - Aim')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)

    def set_on(self, on):
        """Whether it may show in the event that is on."""
        if on == self._timer.isActive():
            return
        if on:
            self._timer.start(EVERY)
        else:
            self._timer.stop()
            self._gone()

    def _gone(self):
        self._motion.reset()
        self.mark = None
        if self.isVisible():
            self.hide()

    def step(self):
        now = time.perf_counter()
        found = self.source()
        if found is None or now - found[0].at > STALE:
            self._gone()
            return
        read, area, look, box = found
        if sys.platform == 'win32':
            area = in_points(area, QGuiApplication.screens())
        side = min(box[2:])
        mark = self._motion.update(read, area[2:], look.far, side / 2, now)
        if mark is None:
            self.mark = None
            if self.isVisible():
                self.hide()
            return
        whole = side + 2 * ROOM
        middle = area[0] + mark.x, area[1] + mark.y
        fixed = box[0] + box[2] / 2, box[1] + box[3] / 2
        line = line_between(fixed, middle, side / 2) if look.joined else None
        if look.joined:
            place = around((fixed, middle), whole / 2)
            middle = middle[0] - place[0], middle[1] - place[1]
            line = line and [(x - place[0], y - place[1]) for x, y in line]
        else:
            place = round(middle[0] - whole / 2), round(middle[1] - whole / 2), whole, whole
            middle = whole / 2, whole / 2
        drawn = replace(look, shape=look.moving_shape, colour=look.moving_colour)
        same = (drawn, middle, line, side, mark.level) == (
            self.look,
            self.middle,
            self.line,
            self.side,
            self.mark and self.mark.level,
        )
        self.mark, self.look, self.middle, self.line, self.side = mark, drawn, middle, line, side
        if self.geometry().getRect() != place:
            self.setGeometry(*place)
        if not self.isVisible():
            self.show()
            self.native.raise_window(self)
        if not same:
            self.update()

    def paintEvent(self, _event):
        if self.mark is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setOpacity(self.mark.level)
        if self.line is not None:
            self._paint_line(painter)
        painter.translate(self.middle[0] - self.side / 2, self.middle[1] - self.side / 2)
        draw_crosshair(painter, self.side, self.side, self.look)
        painter.end()

    def _paint_line(self, painter):
        painter.save()
        painter.setOpacity(painter.opacity() * self.look.opacity / 100)
        thick = max(1.0, self.look.line / 2)
        for colour, width in ((QColor(*EDGE_COLOUR), thick + 2 * EDGE), (QColor(self.look.colour), thick)):
            painter.setPen(QPen(colour, width, Qt.SolidLine, Qt.FlatCap))
            painter.drawLine(*(QPointF(*end) for end in self.line))
        painter.restore()
