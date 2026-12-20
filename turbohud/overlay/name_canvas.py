"""The names above the cars on the Mac (core.carnames says where): one see-through Qt window over TSU's picture.

On Windows each name is a window of its own, moved in a thread at the screen's refresh (overlay/name_windows.py). The Mac
draws on its windows in the app's thread only, and TSU's picture there is a CrossOver window, so here one window lies over
it and the names are painted in it, each time only where a name was or is. They move with the screen's refresh: the window
asks for its next one (QWindow.requestUpdate, macOS's display link) and the names are placed for that moment. On a timer of
8 ms beside a 120 Hz screen the names were placed out of step with the pictures shown and shook round the cars (the user,
2026-12-21); the timer (NAMES_EVERY) now only stands in while the screen gives no refresh. Places are to the screen's pixel,
half a point on a Retina screen (`Tags.step`'s grain).

The same `CarNames` as on Windows to the app: `set_tags`, `set_on`, `stop`, `height`; and `ratio`, the screen's pixels to a
point, so the app draws the tags sharp on a Retina screen.
"""

import logging
import statistics
import time

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPainter, QRegion
from PySide6.QtWidgets import QWidget

from turbohud.core.carnames import STALE, Tags
from turbohud.overlay.window import window_flags

log = logging.getLogger(__name__)

# Milliseconds between two looks of the stand-in timer: about the screen's 120 Hz, or twice its 60.
NAMES_EVERY = 8
REFRESH_LOST = 0.05  # seconds without a refresh of the screen before the timer places the names
# Pictures of the names between two log lines on how evenly they came, about 30 s at 120 Hz.
PACE_LOG_EVERY = 3600
LATE_GAP = 0.025  # seconds between two pictures that count as late in the log: three refreshes at 120 Hz, more than one at 60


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
                    changed += QRectF(x - 1, y - 1, tag.width + 2, tag.height + 2).toAlignedRect()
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
            painter.drawImage(QPointF(x, y), tag.image)
        painter.end()


class Refreshes(QObject):
    """Calls `step` at each refresh of the screen a window was asked for (QEvent.UpdateRequest) and asks for the next."""

    def __init__(self, window, step):
        super().__init__()
        self.window, self.step = window, step
        window.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.UpdateRequest:
            self.step(by_screen=True)
        return False

    def ask(self):
        self.window.requestUpdate()


class Pace:
    """How evenly the names were placed, for the log: the time between two pictures while they show."""

    def __init__(self):
        self.gaps, self.by_screen, self._last = [], 0, None

    def picture(self, now, by_screen):
        if self._last is not None:
            self.gaps.append(now - self._last)
            self.by_screen += by_screen
        self._last = now
        if len(self.gaps) >= PACE_LOG_EVERY:
            self.log()

    def pause(self):
        self._last = None

    def log(self):
        if self.gaps:
            log.info(
                'names above the cars: %d pictures, %d of them at a refresh of the screen, %.1f ms apart in the middle, '
                'slowest %.1f ms, %d over %d ms',
                len(self.gaps),
                self.by_screen,
                statistics.median(self.gaps) * 1000,
                max(self.gaps) * 1000,
                sum(gap > LATE_GAP for gap in self.gaps),
                round(LATE_GAP * 1000),
            )
        self.gaps, self.by_screen = [], 0


class CarNames:
    """The names on the screen. `source()`, asked in the app's thread, gives (carnames.NamesRead, TSU's picture
    (x, y, width, height) in Qt's points, whether the camera is the cockpit's), or None while none show."""

    def __init__(self, source, native):
        self.source, self.native = source, native
        self.height = None  # TSU's picture's, for the size of the tags; None: not known yet
        self.ratio = 1.0  # its screen's pixels to a point
        self._tags, self._steps = {}, Tags()
        self._canvas, self._area, self._refreshes = None, None, None
        self._on, self._refreshed = False, None  # when the screen's last refresh placed the names
        self._pace = Pace()
        self._timer = QTimer()
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._stand_in)

    def set_tags(self, tags):
        self._tags = tags

    def set_on(self, on):
        self._on = on
        if on:
            self._timer.start(NAMES_EVERY)
        else:
            self._timer.stop()
            self._hide()
            self._pace.log()

    def stop(self):
        self.set_on(False)

    def _hide(self):
        self._steps = Tags()
        self._pace.pause()
        if self._canvas is not None:
            self._canvas.put({})
            self._canvas.hide()

    def _stand_in(self):
        """The timer: the names placed while the screen gives no refresh (the canvas hidden, or not yet asked)."""
        if self._refreshed is None or time.perf_counter() - self._refreshed > REFRESH_LOST:
            self._step()

    def _step(self, by_screen=False):
        now = time.perf_counter()
        if by_screen:
            self._refreshed = now
        if not self._on:
            return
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
            if self._refreshes is None:
                self._refreshes = Refreshes(self._canvas.windowHandle(), self._step)
        left, top = self._canvas.x(), self._canvas.y()
        shown = self._steps.step(read, (left, top, area[2], area[3]), cockpit, self._tags, now, self.ratio)
        self._canvas.put(
            {name: (tag, x - left, y - top, share) for name, (tag, x, y, share) in shown.items()}
        )
        self._pace.picture(now, by_screen)
        self._refreshes.ask()  # the next refresh
