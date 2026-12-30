"""Click a driver in the Standings to watch them (chosen by the user on 2026-12-30): a see-through window over just the drivers'
rows, there only while the player spectates a race or watches a replay (the app says when: `show_rows`, `put_away`), as the HUD itself
lets every click through to TSU. It never takes the keyboard from TSU: the camera's keys go to the window in front."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from turbohud.core.hud import driver_at
from turbohud.overlay.window import window_flags

CATCH = QColor(
    0, 0, 0, 3
)  # not seen, but not clear either: a click goes through where a window is wholly clear
LIT, EDGE = QColor(255, 255, 255, 36), QColor(255, 255, 255, 150)


class WatchRows(QWidget):
    picked = Signal(str)  # a driver's name

    def __init__(self, native):
        super().__init__(None, window_flags() | Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.native = native
        self.rows = ()  # ((driver, top, bottom), ...) from this window's top
        self.can = frozenset()  # the drivers the camera can go to
        self.over = self._pressed = None
        self.setWindowTitle('TurboHUD - Watch')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setMouseTracking(True)

    def show_rows(self, x, y, width, rows, can):
        """Over `rows` ((driver, top, bottom), ...) of a section whose box begins at `x`, `y`; `can`: those to be clicked."""
        first = min(top for _name, top, _bottom in rows)
        last = max(bottom for _name, _top, bottom in rows)
        top, height = round(y + first), max(1, round(last - first))
        moved = tuple((name, a - first, b - first) for name, a, b in rows)
        if (x, top, width, height) != self.geometry().getRect():
            self.setGeometry(x, top, width, height)
        if (moved, can) != (self.rows, self.can):
            self.rows, self.can = moved, can
            self._point(self.mapFromGlobal(self.cursor().pos()) if self.underMouse() else None)
            self.update()
        if not self.isVisible():
            self.show()
            self.native.raise_window(self)
            if hasattr(self.native, 'keep_inactive'):
                self.native.keep_inactive(self)

    def put_away(self):
        self._pressed = None
        if self.isVisible():
            self.hide()
            self._point(None)

    def _driver(self, place):
        name = driver_at(self.rows, place.y()) if self.rect().contains(place) else None
        return name if name in self.can else None

    def _point(self, place):
        over = self._driver(place) if place is not None else None
        if over != self.over:
            self.over = over
            self.setCursor(Qt.PointingHandCursor if over else Qt.ArrowCursor)
            self.update()

    def mouseMoveEvent(self, event):
        self._point(event.position().toPoint())

    def leaveEvent(self, _event):
        self._point(None)

    def mousePressEvent(self, event):
        # The driver pressed on, whoever is in that row by the time the button is let go.
        self._pressed = self._driver(event.position().toPoint()) if event.button() == Qt.LeftButton else None

    def mouseReleaseEvent(self, event):
        pressed, self._pressed = self._pressed, None
        if pressed and event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.picked.emit(pressed)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), CATCH)
        for name, top, bottom in self.rows:
            if name == self.over:
                painter.setPen(QPen(EDGE, 1))
                painter.setBrush(LIT)
                painter.drawRect(QRectF(0.5, top + 0.5, self.width() - 1, bottom - top - 1))
        painter.end()
