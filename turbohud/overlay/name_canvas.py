"""The names above the cars on the Mac (core.carnames says where): one see-through Qt window over TSU's picture.

On Windows each name is a window of its own, moved in a thread at the screen's refresh (overlay/name_windows.py). The Mac
draws on its windows in the app's thread only, and TSU's picture there is a CrossOver window, so here one window lies over
it and the names are painted in it, about 120 times a second (NAMES_EVERY), each time only where a name was or is. Not yet
seen on a Mac (2026-12-21): the pace, its cost and how it lies over TSU are for the Mac tester to try.

The same `CarNames` as on Windows to the app: `set_tags`, `set_on`, `stop`, `height`; and `ratio`, the screen's pixels to a
point, so the app draws the tags sharp on a Retina screen.
"""

import time

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPainter, QRegion
from PySide6.QtWidgets import QWidget

from turbohud.core.carnames import STALE, Tags
from turbohud.overlay.window import window_flags

NAMES_EVERY = 8  # milliseconds between two pictures of the names: about the screen's 120 Hz, or twice its 60


class NameCanvas(QWidget):
    """The window the names are painted in: nothing but them, clicks going through to TSU."""

    def __init__(self, native):
        super().__init__(None, window_flags())
        self.native = native
        self.shown = {}  # name -> (Tag, x, y, share) in the window
        self.setWindowTitle('TurboHUD - Car Names')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)

    def put(self, shown):
        """The names in `shown` where they now are: only what changed is painted again."""
        changed = QRegion()
        for name in self.shown.keys() | shown.keys():
            before, after = self.shown.get(name), shown.get(name)
            if before == after:
                continue
            for put in (before, after):
                if put is not None:
                    tag, x, y, _share = put
                    changed += QRect(x - 1, y - 1, tag.width + 2, tag.height + 2)
        self.shown = shown
        if not changed.isEmpty():
            self.update(changed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        for rect in event.region():
            painter.fillRect(rect, Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        for tag, x, y, share in self.shown.values():
            painter.setOpacity(share)
            painter.drawImage(x, y, tag.image)
        painter.end()


class CarNames:
    """The names on the screen. `source()`, asked in the app's thread, gives (carnames.NamesRead, TSU's picture
    (x, y, width, height) in Qt's points, whether the camera is the cockpit's), or None while none show."""

    def __init__(self, source, native):
        self.source, self.native = source, native
        self.height = None  # TSU's picture's, for the size of the tags; None: not known yet
        self.ratio = 1.0  # its screen's pixels to a point
        self._tags, self._steps = {}, Tags()
        self._canvas, self._area = None, None
        self._timer = QTimer()
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._step)

    def set_tags(self, tags):
        self._tags = tags

    def set_on(self, on):
        if on:
            self._timer.start(NAMES_EVERY)
        else:
            self._timer.stop()
            self._hide()

    def stop(self):
        self.set_on(False)

    def _hide(self):
        self._steps = Tags()
        if self._canvas is not None:
            self._canvas.put({})
            self._canvas.hide()

    def _step(self):
        now = time.perf_counter()
        found = self.source()
        if found is None or now - found[0].at > STALE:
            self._hide()
            return
        read, area, cockpit = found
        self.height = area[3]
        if self._canvas is None:
            self._canvas = NameCanvas(self.native)
        if area != self._area or not self._canvas.isVisible():
            self._area = area
            left, top, width, height = (round(value) for value in area)
            self._canvas.setGeometry(left, top, width, height)
            screen = QGuiApplication.screenAt(self._canvas.geometry().center())
            self.ratio = screen.devicePixelRatio() if screen is not None else 1.0
            self._canvas.show()
            self.native.raise_window(self._canvas)
        left, top = self._canvas.x(), self._canvas.y()
        shown = self._steps.step(read, (left, top, area[2], area[3]), cockpit, self._tags, now)
        self._canvas.put(
            {name: (tag, x - left, y - top, share) for name, (tag, x, y, share) in shown.items()}
        )
