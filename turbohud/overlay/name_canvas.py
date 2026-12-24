"""The names above the cars on the Mac (core.carnames says where): one see-through Qt window over TSU's picture.

On Windows each name is a window of its own, moved in a thread at the screen's refresh (overlay/name_windows.py). The Mac
draws on its windows in the app's thread only, and TSU's picture there is a CrossOver window, so here one window lies over
it and the names are painted in it, each time only where a name was or is. They move with the screen's refresh: the window
asks for its next one (QWindow.requestUpdate, macOS's display link) and the names are placed for that moment. On a timer of
8 ms beside a 120 Hz screen the names were placed out of step with the pictures shown and shook round the cars (the user,
2026-12-21); the timer (NAMES_EVERY) now only stands in while the screen gives no refresh. Places are to the screen's pixel,
half a point on a Retina screen (`Tags.step`'s grain).

That alone was not enough: TurboHUD's thread also draws the HUD, about 20 times a second for 15 to 20 ms, and a Python thread
of its own would wait as long, as Qt's drawing keeps Python's lock (measured 2026-12-21). So on the Mac each name is a Core
Animation layer (`Layers`), given where it is and how it goes on (`Tags.ahead`) at each refresh: macOS's compositor moves it on
by itself at every refresh, also while TurboHUD's thread is busy, as TSU's cars go on. Elsewhere, and offscreen in the tests,
Qt paints the names in the window.

The same `CarNames` as on Windows to the app: `set_tags`, `set_on`, `stop`, `height`; and `ratio`, the screen's pixels to a
point, so the app draws the tags sharp on a Retina screen.
"""

import ctypes
import logging
import math
import os
import statistics
import sys
import time

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPainter, QRegion
from PySide6.QtWidgets import QWidget

from turbohud.core.carnames import STACK, STALE, Tags, lines_most
from turbohud.overlay.window import window_flags

log = logging.getLogger(__name__)

# Milliseconds between two looks of the stand-in timer: about the screen's 120 Hz, or twice its 60.
NAMES_EVERY = 8
REFRESH_LOST = 0.05  # seconds without a refresh of the screen before the timer places the names
# Pictures of the names between two log lines on how evenly they came, about 30 s at 120 Hz.
PACE_LOG_EVERY = 3600
# Each new read puts a name where its car really is, off the way it went on since the last by a little: on the Mac (TSU in
# CrossOver, read unevenly) those small jumps flickered (the user, 2026-12-21). One up to this share of its height is eased in
# over BLEND seconds (`Blend`); a larger one, as a cut of the camera, is not.
EASED_MOST = 0.5
BLEND = 0.04
HELD = 0.035  # seconds a larger way off, or a name gone, must hold before it shows: about two reads
TRACE = (
    'TURBOHUD_TRACE_NAMES'  # a file to write every read's places and every place put to (for finding flicker)
)
LATE_GAP = 0.025  # seconds between two pictures that count as late in the log: three refreshes at 120 Hz, more than one at 60


class Layers:
    """The names as Core Animation layers in a window's view (macOS): each moved on by the compositor at every refresh of
    the screen, from where it is put, the way it goes (`put`). Called in the app's thread only."""

    def __init__(self, view=None, parent=None):
        from turbohud.overlay import macos

        self.mac = macos
        self.ca = ctypes.CDLL('/System/Library/Frameworks/QuartzCore.framework/QuartzCore')
        self.ca.CACurrentMediaTime.restype, self.ca.CACurrentMediaTime.argtypes = ctypes.c_double, []
        self.cg = cg = ctypes.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
        cg.CFDataCreate.restype = ctypes.c_void_p
        cg.CFDataCreate.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long]
        cg.CFRelease.restype, cg.CFRelease.argtypes = None, [ctypes.c_void_p]
        cg.CGDataProviderCreateWithCFData.restype = ctypes.c_void_p
        cg.CGDataProviderCreateWithCFData.argtypes = [ctypes.c_void_p]
        cg.CGColorSpaceCreateDeviceRGB.restype = ctypes.c_void_p
        cg.CGImageCreate.restype = ctypes.c_void_p
        size = ctypes.c_size_t
        cg.CGImageCreate.argtypes = [size, size, size, size, size, ctypes.c_void_p, ctypes.c_uint32]
        cg.CGImageCreate.argtypes += [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool, ctypes.c_int]
        self.colours = cg.CGColorSpaceCreateDeviceRGB()
        self.root = self._new_layer()
        if parent is None and view is not None:
            parent = self._send(view, 'layer')
            if not parent:
                raise OSError('the window has no layer')
        # From the top left, as Qt places them. Qt's view already counts from there (its layer flipped), and flipped once
        # more the names stood upside down round the middle of TSU's picture, going the other way (the user, 2026-12-21).
        down = parent is not None and self._send(parent, 'contentsAreFlipped', restype=ctypes.c_bool)
        self._call(self.root, 'setGeometryFlipped:', not down, ctypes.c_bool)
        if parent is not None:
            self._call(parent, 'addSublayer:', self.root, ctypes.c_void_p)
        self.names = {}  # name -> [layer, Tag, opacity]
        self._position = self._string('position')
        self._forwards = self._string('forwards')  # kCAFillModeForwards
        self._nearest = self._string('nearest')  # kCAFilterNearest

    def _send(self, receiver, selector, *args, restype=ctypes.c_void_p, argtypes=()):
        return self.mac.send(ctypes.c_void_p(receiver), selector, *args, restype=restype, argtypes=argtypes)

    def _call(self, receiver, selector, value, kind):
        self._send(receiver, selector, value, restype=None, argtypes=[kind])

    def _string(self, text):
        found = self.mac.send(
            self.mac.cls('NSString'), 'stringWithUTF8String:', text.encode(), argtypes=[ctypes.c_char_p]
        )
        self._send(found, 'retain')
        return found

    def _new_layer(self):
        layer = self.mac.send(self.mac.cls('CALayer'), 'layer')
        self._send(layer, 'retain')
        return layer

    def _point(self, x, y):
        return self.mac.send(
            self.mac.cls('NSValue'), 'valueWithPoint:', self.mac.CGPoint(x, y), argtypes=[self.mac.CGPoint]
        )

    def _image(self, tag):
        """A CGImage of a tag's QImage (premultiplied ARGB32, little-endian: BGRA in memory), or None."""
        image = tag.image
        data = bytes(image.constBits())
        cg = self.cg
        buffer = cg.CFDataCreate(None, data, len(data))
        provider = cg.CGDataProviderCreateWithCFData(buffer)
        first_premultiplied, little = (
            2,
            2 << 12,
        )  # kCGImageAlphaPremultipliedFirst, kCGBitmapByteOrder32Little
        made = cg.CGImageCreate(
            image.width(),
            image.height(),
            8,
            32,
            image.bytesPerLine(),
            self.colours,
            first_premultiplied | little,
            provider,
            None,
            False,
            0,
        )
        cg.CFRelease(provider)
        cg.CFRelease(buffer)
        return made

    def resize(self, width, height):
        rect = self.mac.CGRect(self.mac.CGPoint(0, 0), self.mac.CGSize(width, height))
        self._transaction(lambda: self._call(self.root, 'setFrame:', rect, self.mac.CGRect))

    def _transaction(self, change):
        transaction = self.mac.cls('CATransaction')
        self.mac.send(transaction, 'begin', restype=None)
        self.mac.send(transaction, 'setDisableActions:', True, restype=None, argtypes=[ctypes.c_bool])
        try:
            change()
        finally:
            self.mac.send(transaction, 'commit', restype=None)

    def put(self, shown, ahead, now=None):
        """`shown`: {name: (Tag, x, y, share)} in the window at `now` (time.perf_counter, else this moment); `ahead`: {name:
        (x speed, y speed, seconds)} how each goes on from there, which the compositor does by itself (Tags.ahead)."""
        # Each way begins when its place was worked out, not when macOS takes it a few milliseconds later, unevenly.
        begin = self.ca.CACurrentMediaTime() - (0.0 if now is None else max(time.perf_counter() - now, 0.0))
        self._transaction(lambda: self._put(shown, ahead, begin))

    def _put(self, shown, ahead, begin=0.0):
        mac = self.mac
        for name in self.names.keys() - shown.keys():
            layer = self.names.pop(name)[0]
            self._send(layer, 'removeFromSuperlayer', restype=None)
            self._send(layer, 'release', restype=None)
        for name, (tag, x, y, share) in shown.items():
            entry = self.names.get(name)
            if entry is None:
                entry = self.names[name] = [self._new_layer(), None, None]
                self._call(entry[0], 'setAnchorPoint:', mac.CGPoint(0, 0), mac.CGPoint)
                # Each pixel of the name onto one of the screen's, never blended across two: between two pixels a name's thin
                # outline went soft and sharp by turns, and the slow ones, far away or in a group, shimmered (2026-12-21).
                for filter_selector in ('setMagnificationFilter:', 'setMinificationFilter:'):
                    self._call(entry[0], filter_selector, self._nearest, ctypes.c_void_p)
                self._call(self.root, 'addSublayer:', entry[0], ctypes.c_void_p)
            layer = entry[0]
            if entry[1] is not tag:
                entry[1] = tag
                image = self._image(tag)
                self._call(layer, 'setContents:', image, ctypes.c_void_p)
                self.cg.CFRelease(image)
                self._call(layer, 'setContentsScale:', tag.image.devicePixelRatio(), ctypes.c_double)
                bounds = mac.CGRect(mac.CGPoint(0, 0), mac.CGSize(tag.width, tag.height))
                self._call(layer, 'setBounds:', bounds, mac.CGRect)
            if entry[2] != share:
                entry[2] = share
                self._call(layer, 'setOpacity:', share, ctypes.c_float)
            self._call(layer, 'setPosition:', mac.CGPoint(x, y), mac.CGPoint)
            speed_x, speed_y, seconds = ahead.get(name, (0.0, 0.0, 0.0))
            if seconds <= 0.0 or (speed_x == 0.0 and speed_y == 0.0):
                self._call(layer, 'removeAnimationForKey:', self._position, ctypes.c_void_p)
                continue
            # From here the way it goes, held at the end (fillMode forwards) should no new place come by then.
            move = mac.send(
                mac.cls('CABasicAnimation'),
                'animationWithKeyPath:',
                self._position,
                argtypes=[ctypes.c_void_p],
            )
            self._call(move, 'setFromValue:', self._point(x, y), ctypes.c_void_p)
            self._call(
                move,
                'setToValue:',
                self._point(x + speed_x * seconds, y + speed_y * seconds),
                ctypes.c_void_p,
            )
            self._call(move, 'setDuration:', seconds, ctypes.c_double)
            self._call(move, 'setBeginTime:', begin, ctypes.c_double)
            self._call(move, 'setFillMode:', self._forwards, ctypes.c_void_p)
            self._call(move, 'setRemovedOnCompletion:', False, ctypes.c_bool)
            self._send(
                layer,
                'addAnimation:forKey:',
                move,
                self._position,
                restype=None,
                argtypes=[ctypes.c_void_p, ctypes.c_void_p],
            )

    def close(self):
        self._transaction(lambda: self._put({}, {}))


def layers_for(widget):
    """Layers in `widget`'s window on the Mac's own windows (not offscreen), else None: Qt paints the names."""
    if sys.platform != 'darwin' or QGuiApplication.platformName() != 'cocoa':
        return None
    try:
        layers = Layers(int(widget.winId()))
    except (OSError, AttributeError, ValueError):
        log.exception('names above the cars: no Core Animation layers, Qt paints them')
        return None
    log.info('names above the cars: Core Animation layers, moved on by macOS between two places')
    return layers


class NameCanvas(QWidget):
    """The window the names are in: nothing but them, clicks going through to TSU."""

    def __init__(self, native):
        super().__init__(None, window_flags())
        self.native = native
        self.shown = {}  # name -> (Tag, x, y, share) in the window, where Qt paints them
        self.layers = None  # Layers once shown on the Mac
        self._tried = False
        self.setWindowTitle('TurboHUD - Car Names')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)

    def resizeEvent(self, event):
        if self.layers is not None:
            self.layers.resize(self.width(), self.height())
        super().resizeEvent(event)

    def put(self, shown, ahead=None, now=None):
        """The names in `shown` where they now are, going on as `ahead` says (Tags.ahead) on the Mac's layers; Qt
        paints again only what changed."""
        if not self._tried and self.isVisible():
            self._tried = True
            self.layers = layers_for(self)
            if self.layers is not None:
                self.layers.resize(self.width(), self.height())
                # Nothing for Qt to paint: each time the window showed it painted an empty picture as large as TSU's, and
                # macOS kept up to three (126 MB on a Retina screen, measured 2026-12-24).
                self.setUpdatesEnabled(False)
        if self.layers is not None:
            self.layers.put(shown, ahead or {}, now)
            return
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
    """Calls `step` at each refresh of the screen a window was asked for (QEvent.UpdateRequest) and asks for the next.

    Qt repaints a widget's whole window at each such refresh: over a Retina TSU it cleared the window's picture twice and
    handed it to macOS 120 times a second, about 50% of a core and two thirds of TurboHUD's thread in a replay (2026-12-22),
    for nothing while the names are layers of their own. While `quiet()` says so the refresh goes no further than `step`."""

    def __init__(self, window, step, quiet=lambda: False):
        super().__init__()
        self.window, self.step, self.quiet = window, step, quiet
        window.installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.UpdateRequest:
            self.step(by_screen=True)
            return self.quiet()
        return False

    def ask(self):
        self.window.requestUpdate()


class Blend:
    """The Mac's layers: each name goes on from where its layer is now, and a small way off where it should be is eased in
    by turning its way towards it (EASED_MOST, BLEND), so the compositor glides it there instead of it jumping. A larger way
    off is taken only once it has held for HELD seconds, and a name gone from one read to the next stays on its way as long:
    a car resetting, or a distant one read already in TSU's next frame, sent its name off and back for a frame, and one
    whose place could not be read for a moment blinked out (the user, 2026-12-21)."""

    def __init__(self, pace):
        self.pace = pace  # Pace, for the log
        self.reset()

    def reset(self):
        self._last = {}  # name -> (Tag, x, y, share, x speed, y speed, seconds, when) as last put
        self._off_since = {}  # name -> since when its place has been far off its way
        self._gone_since = {}  # name -> since when it has been gone

    def apply(self, shown, ahead, now, cut=False):
        """`shown` ({name: (Tag, x, y, share)}) and `ahead` ({name: (x speed, y speed, seconds)}), eased. `cut`: the
        camera cut to another place, where nothing goes on from before."""
        if cut:
            self.reset()
        places, ways, last = {}, {}, {}

        def put(name, tag, x, y, share, speed_x, speed_y, seconds):
            places[name], ways[name] = (tag, x, y, share), (speed_x, speed_y, seconds)
            last[name] = (tag, x, y, share, speed_x, speed_y, seconds, now)

        def going_on(before):
            """Where a name last put is now on its way, and the rest of its way."""
            _tag, was_x, was_y, _share, speed_x, speed_y, seconds, at = before
            run = min(max(now - at, 0.0), seconds)
            return was_x + speed_x * run, was_y + speed_y * run, speed_x, speed_y, seconds - run

        for name, (tag, x, y, share) in shown.items():
            self._gone_since.pop(name, None)
            speed_x, speed_y, seconds = ahead.get(name, (0.0, 0.0, 0.0))
            before = self._last.get(name)
            if before is None:
                put(name, tag, x, y, share, speed_x, speed_y, seconds)
                continue
            now_x, now_y, was_speed_x, was_speed_y, was_left = going_on(before)
            off_x, off_y = now_x - x, now_y - y
            off = math.hypot(off_x, off_y)
            if off > EASED_MOST * tag.height:
                since = self._off_since.setdefault(name, now)
                if now - since < HELD:  # not yet: on its way, as a read off for a frame comes back
                    self.pace.held += since == now
                    put(name, tag, now_x, now_y, share, was_speed_x, was_speed_y, was_left)
                    continue
                self.pace.jumps += 1
                off_x = off_y = 0.0
            elif off > 0.0:
                self.pace.eased.append(off)
            self._off_since.pop(name, None)
            if off_x or off_y:
                seconds = seconds if seconds > 0.0 else BLEND
                stretch = max(BLEND, seconds)  # never past where it should be
                speed_x, speed_y = speed_x - off_x / stretch, speed_y - off_y / stretch
            put(name, tag, x + off_x, y + off_y, share, speed_x, speed_y, seconds)
        for name in self._last.keys() - shown.keys():
            since = self._gone_since.setdefault(name, now)
            if now - since < HELD:
                self.pace.bridged += since == now
                tag, _x, _y, share = self._last[name][:4]
                put(name, tag, *going_on(self._last[name])[:2], share, *going_on(self._last[name])[2:])
            else:
                self._gone_since.pop(name, None)
                self._off_since.pop(name, None)
        self._last = last
        return places, ways


class Pace:
    """How evenly the names were placed, for the log: the time between two pictures while they show, and how far off
    the places eased in were (Blend)."""

    def __init__(self):
        self.gaps, self.by_screen, self._last, self.eased = [], 0, None, []
        # By Blend: jumps held back, jumps taken, names gone a moment; and names come and gone (carnames.Chooser).
        self.held = self.jumps = self.bridged = self.came = self.went = self.moved = 0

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
        if self.eased:
            log.info(
                'names above the cars: %d places eased in, %.2f points off in the middle, %.2f at most',
                len(self.eased),
                statistics.median(self.eased),
                max(self.eased),
            )
        if self.held or self.jumps or self.bridged:
            log.info(
                'names above the cars: %d jumps held back, %d taken; %d names gone for a moment kept on their way',
                self.held,
                self.jumps,
                self.bridged,
            )
        if self.came or self.went or self.moved:
            log.info(
                'names above the cars: %d names came, %d went, %d went up or down a line',
                self.came,
                self.went,
                self.moved,
            )
        self.gaps, self.by_screen = [], 0
        self.eased.clear()
        self.held = self.jumps = self.bridged = self.came = self.went = self.moved = 0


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
        self._blend = Blend(self._pace)
        self._cuts = 0  # the camera's cuts Tags has seen (Blend starts afresh at each)
        self._timer = QTimer()
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._stand_in)
        trace = os.environ.get(TRACE)
        self._trace = open(trace, 'w', encoding='utf-8') if trace else None  # noqa: SIM115 (open while it runs)
        self._traced = None  # the read last written to the trace
        self._traced_size = None  # and TSU's picture's size
        if self._trace is not None:
            log.info('names above the cars: traced to %s', trace)
        if lines_most() == 0:
            log.info('names above the cars: none goes up a line (%s=0)', STACK)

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
            if self._trace is not None:
                self._trace.flush()

    def stop(self):
        self.set_on(False)

    def _hide(self):
        self._steps, self._cuts = Tags(), 0
        self._blend.reset()
        self._pace.pause()
        if self._canvas is not None:
            self._canvas.put({})
            self._canvas.hide()

    def _write_trace(self, read, shown, ahead, now, area, cockpit):
        """Lines for the trace: `size,width,height` when TSU's picture changes size; `read,when,name,x,y,depth,away,own,
        tag width,tag height,cockpit` once a read (in TSU's picture; experiments/names_trace_replay.py chooses the names
        again from them), then `put,now,name,x,y,share,x speed,y speed,seconds` for each name put (in the window)."""
        write = self._trace.write
        if area[2:] != self._traced_size:
            self._traced_size = area[2:]
            write(f'size,{area[2]:.0f},{area[3]:.0f}\n')
        if read is not self._traced:
            self._traced = read
            for name, spot in self._steps.spots.items():
                tag = self._tags.get(name)
                width, height = (0, 0) if tag is None else (tag.width, tag.height)
                write(
                    f'read,{read.at:.6f},{name},{spot.x:.2f},{spot.y:.2f},{spot.depth:.2f},{spot.away:.2f},'
                    f'{int(spot.own)},{width},{height},{int(cockpit)}\n'
                )
        for name, (_tag, x, y, share) in shown.items():
            speed_x, speed_y, seconds = ahead.get(name, (0.0, 0.0, 0.0))
            write(
                f'put,{now:.6f},{name},{x:.2f},{y:.2f},{share:.2f},{speed_x:.1f},{speed_y:.1f},{seconds:.4f}\n'
            )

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
                canvas = self._canvas
                self._refreshes = Refreshes(
                    canvas.windowHandle(), self._step, lambda: canvas.layers is not None
                )
        left, top = self._canvas.x(), self._canvas.y()
        grain = None if self._canvas.layers is not None else self.ratio  # the layers take places as they are
        shown = self._steps.step(read, (left, top, area[2], area[3]), cockpit, self._tags, now, grain)
        shown = {name: (tag, x - left, y - top, share) for name, (tag, x, y, share) in shown.items()}
        ahead = self._steps.ahead(shown, now)
        if self._canvas.layers is not None:
            cut, self._cuts = self._steps.cuts != self._cuts, self._steps.cuts
            shown, ahead = self._blend.apply(shown, ahead, now, cut)
        self._canvas.put(shown, ahead, now)
        if self._trace is not None:
            self._write_trace(read, shown, ahead, now, area, cockpit)
        chooser = self._steps.chooser
        self._pace.came += chooser.came
        self._pace.went += chooser.went
        self._pace.moved += chooser.moved
        chooser.came = chooser.went = chooser.moved = 0
        self._pace.picture(now, by_screen)
        self._refreshes.ask()  # the next refresh
