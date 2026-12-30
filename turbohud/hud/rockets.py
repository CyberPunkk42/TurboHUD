"""Drawing the Rockets sections (core.rockets), the same in every HUD style: a panel (in three looks), a dial, a rack and a bar,
from the samples the user saw on 2026-12-23 and 2026-12-30. Green is ready, yellow loading, red none left, each with a word, a
number or a picture too. Each kind has its own sign: every rocket lies flat, with a flame behind it (boost), an arrow up
(jump), a burst (damage) or waves (push) before it; blue for the own car, orange to shoot, a rear missile the other way."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF

from turbohud.core.hud import ROCKETS_SIZES
from turbohud.core.rockets import DEFAULT_LOOK
from turbohud.hud.graphs import TEAM_SCORE_BACK, TEAM_SCORE_INK, TEAM_SCORE_LABEL
from turbohud.hud.painter import CLEAR, cap_height, grounded, outlined_text, shaded, text_advance

READY, LOADING, NONE_LEFT = '#5ee07a', '#ffe14d', '#ff6b6b'
OWN, SHOT = '#4db2ff', '#ff9a2e'  # a booster, a missile
FLAME, BURST = '#ffd23f', '#ff5a4d'
OFF = (255, 255, 255, 40)  # what is not loaded
UNDER = (0, 0, 0, 150)  # under the bar's parts, over the game
DARK = '#0c0e12'  # words on a full bar
WIDE, TALL = 36, 20  # the units a sign is drawn in (_sign)


def state_colour(view):
    return QColor(shaded(NONE_LEFT if view.empty else READY if view.ready else LOADING))


def draw_rockets(painter, width, height, view, name, look=DEFAULT_LOOK):
    """The Rockets section `name` (core.rockets.SECTIONS) in a box `width` x `height`: as large as both allow, in its middle."""
    wide, tall = ROCKETS_SIZES[name]
    scale = min(width / wide, height / tall)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate((width - wide * scale) / 2, (height - tall * scale) / 2)
    draw = PANELS[look] if name == 'rocketpanel' else DRAWN[name]
    draw(painter, wide * scale, tall * scale, scale, view)
    painter.restore()


def _size(pixels, scale):
    return max(6, round(pixels * scale))


def _rocket(painter, x, y, tall, colour, booster=True, flame=None):
    """A rocket `tall` high with its middle at (x, y): a booster upright on its flame, one to shoot without."""
    unit = tall / 24
    painter.save()
    painter.translate(x, y)
    painter.scale(unit, unit)
    painter.setPen(Qt.NoPen)
    painter.setBrush(colour)
    top, foot = (-11, 5) if booster else (-10, 8)
    body = QPainterPath(QPointF(0, top))
    body.cubicTo(4.6, top + 4, 4.4, top + 9, 4, foot)
    body.lineTo(-4, foot)
    body.cubicTo(-4.4, top + 9, -4.6, top + 4, 0, top)
    window = QPainterPath()
    window.addEllipse(QPointF(0, top + 7), 1.7, 1.7)
    painter.drawPath(body.subtracted(window))
    for side in (1, -1):
        fin = ((4.9, foot - 6), (8.2, foot + 1), (8.2, foot + 3), (4.7, foot))
        painter.drawPolygon(QPolygonF([QPointF(side * a, b) for a, b in fin]))
    if booster:
        fire = QPainterPath(QPointF(-3, foot + 1.4))
        fire.lineTo(3, foot + 1.4)
        fire.quadTo(2.6, foot + 4, 0, foot + 8)
        fire.quadTo(-2.6, foot + 4, -3, foot + 1.4)
        painter.setBrush(flame or colour)
        painter.drawPath(fire)
    painter.restore()


def _flat(painter, x, y, long, colour, flame=None, burning=False):
    """A rocket lying, its nose to the right, `long` from end to end, its middle at (x, y)."""
    painter.save()
    painter.translate(x, y)
    painter.scale(long / 24, long / 24)
    painter.translate(1 if burning else 0.5, 0)
    painter.rotate(90)
    _rocket(painter, 0, 0, 24, colour, burning, flame)
    painter.restore()


def _burst(painter, x, y, radius):
    points = [(radius * (1 if i % 2 == 0 else 0.5), math.pi * i / 8) for i in range(16)]
    painter.drawPolygon(QPolygonF([QPointF(x + r * math.cos(a), y + r * math.sin(a)) for r, a in points]))


def _sign(painter, x, y, wide, kind, colour=None, lit=True):
    """The sign of `kind` (core.rockets.Kind), `wide` and 20/36 as high, its middle at (x, y). `colour`: all of it in that
    one; not `lit`: without the flame's and the burst's own."""
    one = QColor(colour if colour is not None else kind_colour(kind))
    own = (lambda _own: one) if colour is not None or not lit else QColor
    painter.save()
    painter.translate(x, y)
    painter.scale(wide / WIDE * (-1 if kind.rear else 1), wide / WIDE)
    if kind.sign in ('boost', 'missile'):
        _flat(painter, 0, 0, 27, one, own(FLAME), kind.sign == 'boost')
        painter.restore()
        return
    _flat(painter, -6.5, 0, 22, one, own(FLAME), kind.sign == 'both')
    painter.setPen(Qt.NoPen)
    if kind.booster:
        painter.setBrush(one)
        arrow = ((0, -8), (5.5, -2), (2.4, -2), (2.4, 3.5), (-2.4, 3.5), (-2.4, -2), (-5.5, -2))
        painter.drawPolygon(QPolygonF([QPointF(11.5 + a, b) for a, b in arrow]))
        painter.drawRect(QRectF(6, 5.5, 11, 2))
    elif kind.sign == 'damage':
        painter.setBrush(own(BURST))
        _burst(painter, 11.5, 0, 6.2)
    else:
        pen = QPen(one, 2)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        for radius in (4, 8, 12):
            painter.drawArc(QRectF(4.5 - radius, -radius, 2 * radius, 2 * radius), -42 * 16, 84 * 16)
    painter.restore()


def kind_colour(kind):
    return NONE_LEFT if kind.load.left <= 0 else OWN if kind.booster else SHOT


def _count_width(load, size):
    return cap_height(size) * 1.9 if load.unlimited else text_advance(str(load.left), size)


def _count(painter, x, middle, load, size, colour, edge=CLEAR):
    """How many are left from `x` on, or the sign for no limit, drawn: not every font has it."""
    if not load.unlimited:
        outlined_text(painter, x, middle + cap_height(size) / 2, str(load.left), size, colour, edge)
        return
    tall = cap_height(size)
    wide, near = tall * 1.9, tall * 0.1
    half, quarter = x + wide / 2, wide / 4
    sign = QPainterPath(QPointF(half, middle))
    sign.cubicTo(half + quarter, middle - tall * 0.75, x + wide, middle - tall / 2, x + wide - near, middle)
    sign.cubicTo(x + wide, middle + tall / 2, half + quarter, middle + tall * 0.75, half, middle)
    sign.cubicTo(half - quarter, middle - tall * 0.75, x, middle - tall / 2, x + near, middle)
    sign.cubicTo(x, middle + tall / 2, half - quarter, middle + tall * 0.75, half, middle)
    painter.save()
    painter.setBrush(Qt.NoBrush)
    if edge.alpha():
        painter.setPen(QPen(edge, tall * 0.2 + 2))
        painter.drawPath(sign)
    painter.setPen(QPen(colour, tall * 0.2))
    painter.drawPath(sign)
    painter.restore()


def _left_colour(load, usual):
    return QColor(shaded(NONE_LEFT)) if load.left <= 0 else QColor(usual)


def _counts(painter, right, middle, view, size, wide, scale, edge=CLEAR):
    """Each supply's sign and number, ending at `right`."""
    x = right
    for kind in reversed(view.supplies):
        x -= _count_width(kind.load, size)
        _count(painter, x, middle, kind.load, size, _left_colour(kind.load, '#ffffff'), edge)
        x -= wide + 4 * scale
        _sign(painter, x + wide / 2, middle, wide, kind)
        x -= 7 * scale


def _fitting(text, size, room):
    """`size`, or as much smaller as `text` needs to fit in `room`."""
    while size > 6 and text_advance(text, size) > room:
        size -= 1
    return size


def _bar(painter, rect, view, radius):
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(*OFF))
    painter.drawRoundedRect(rect, radius, radius)
    if view.share > 0:
        painter.save()
        painter.setClipRect(QRectF(rect.x(), rect.y(), rect.width() * view.share, rect.height()))
        painter.setBrush(state_colour(view))
        painter.drawRoundedRect(rect, radius, radius)
        painter.restore()


def _box(painter, width, height, scale):
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(TEAM_SCORE_BACK))
    painter.drawRoundedRect(QRectF(0, 0, width, height), 6 * scale, 6 * scale)


def _time_bar(painter, rect, view, scale):
    """The wide bar with READY, EMPTY or the seconds in it."""
    _bar(painter, rect, view, 4 * scale)
    text = view.word if view.ready or view.empty else f'{view.word} s'
    size = _size(min(17, rect.height() / scale * 0.75), scale)
    ink, edge = (QColor(DARK), CLEAR) if view.ready else (QColor('#ffffff'), TEAM_SCORE_INK)
    x = rect.center().x() - text_advance(text, size) / 2
    outlined_text(painter, x, rect.center().y() + cap_height(size) / 2, text, size, ink, edge)


def _frame(painter, rect, kind, scale):
    """Round the kind the next launch is."""
    colour = QColor(kind_colour(kind))
    painter.setPen(QPen(colour, 1.3 * scale))
    painter.setBrush(QColor(colour.red(), colour.green(), colour.blue(), 45))
    painter.drawRoundedRect(rect, 3 * scale, 3 * scale)


def _lines(painter, width, height, scale, view):
    """A line for each kind: its sign, its name, how many are left. One wide bar under them, as they load together."""
    _box(painter, width, height, scale)
    kinds = view.kinds
    first, step, wide, word, number, top = (
        (17, 0, 34, 15, 18, 33),
        (14, 19, 27, 12, 14, 47),
        (11.5, 16, 23, 11, 12, 54),
    )[len(kinds) - 1]
    side = 12 * scale
    for row, kind in enumerate(kinds):
        middle = (first + row * step) * scale
        if kind.selected and len(kinds) > 1:
            tall = (step - 1.5) * scale
            _frame(painter, QRectF(6 * scale, middle - tall / 2, width - 12 * scale, tall), kind, scale)
        _sign(painter, side + wide * scale / 2, middle, wide * scale, kind)
        size, count = _size(word, scale), _size(number, scale)
        x = side + (wide + 9) * scale
        ink = QColor(kind_colour(kind))
        outlined_text(painter, x, middle + cap_height(size) / 2, kind.word, size, ink, CLEAR)
        x = width - side - _count_width(kind.load, count)
        _count(painter, x, middle, kind.load, count, _left_colour(kind.load, '#ffffff'))
    _time_bar(painter, QRectF(side, top * scale, width - 2 * side, height - (top + 8) * scale), view, scale)


def _tiles(painter, width, height, scale, view):
    """A tile for each kind, side by side, over the bar."""
    _box(painter, width, height, scale)
    kinds, side, gap = view.kinds, 7 * scale, 5 * scale
    across = (width - 2 * side - gap * (len(kinds) - 1)) / len(kinds)
    wide = (38, 34, 27)[len(kinds) - 1] * scale
    for index, kind in enumerate(kinds):
        tile = QRectF(side + index * (across + gap), 6 * scale, across, 42 * scale)
        if kind.selected and len(kinds) > 1:
            _frame(painter, tile, kind, scale)
        else:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(255, 255, 255, 16))
            painter.drawRoundedRect(tile, 3 * scale, 3 * scale)
        middle, count = tile.top() + 15 * scale, _size(18 if len(kinds) < 3 else 15, scale)
        left = tile.center().x() - (wide + 7 * scale + _count_width(kind.load, count)) / 2
        _sign(painter, left + wide / 2, middle, wide, kind)
        _count(
            painter,
            left + wide + 7 * scale,
            middle,
            kind.load,
            count,
            _left_colour(kind.load, '#ffffff'),
        )
        size = _fitting(kind.word, _size(11, scale), across - 6 * scale)
        x = tile.center().x() - text_advance(kind.word, size) / 2
        foot = tile.top() + 34 * scale + cap_height(size) / 2
        outlined_text(painter, x, foot, kind.word, size, QColor(kind_colour(kind)), CLEAR)
    _time_bar(painter, QRectF(side, 52 * scale, width - 2 * side, height - 58 * scale), view, scale)


def _compact(painter, width, height, scale, view):
    """The kind the next launch is, large, with a strip in its colour; the others small at the right."""
    _box(painter, width, height, scale)
    main = view.main
    colour = QColor(kind_colour(main))
    painter.setPen(Qt.NoPen)
    painter.setBrush(colour)
    painter.drawRoundedRect(QRectF(0, 0, 6 * scale, height), 3 * scale, 3 * scale)
    side, middle = 14 * scale, 22 * scale
    x = width - 10 * scale
    size, wide = _size(12, scale), 22 * scale
    for kind in reversed([kind for kind in view.kinds if not kind.selected]):
        x -= _count_width(kind.load, size)
        _count(painter, x, middle, kind.load, size, _left_colour(kind.load, TEAM_SCORE_LABEL))
        x -= wide + 4 * scale
        _sign(painter, x + wide / 2, middle, wide, kind)
        x -= 8 * scale
    _sign(painter, side + 20 * scale, middle, 40 * scale, main)
    left = side + 49 * scale
    size = _fitting(main.word, _size(15, scale), x - left)
    outlined_text(painter, left, 14 * scale + cap_height(size) / 2, main.word, size, colour, CLEAR)
    size, foot = _size(12, scale), 32 * scale
    _count(painter, left, foot, main.load, size, _left_colour(main.load, '#ffffff'))
    at = left + _count_width(main.load, size) + 5 * scale
    outlined_text(painter, at, foot + cap_height(size) / 2, 'left', size, QColor(TEAM_SCORE_LABEL), CLEAR)
    _time_bar(painter, QRectF(side, 44 * scale, width - side - 10 * scale, height - 52 * scale), view, scale)


def _dial(painter, width, height, scale, view):
    """A ring that fills as it loads; in it the sign of what goes next, the seconds until then, and what is left."""
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(TEAM_SCORE_BACK))
    painter.drawEllipse(QRectF(0, 0, width, height))
    inset = 8 * scale
    ring = QRectF(inset, inset, width - 2 * inset, height - 2 * inset)
    pen = QPen(QColor(*OFF), 9 * scale)
    pen.setCapStyle(Qt.FlatCap)
    painter.setBrush(Qt.NoBrush)
    painter.setPen(pen)
    painter.drawEllipse(ring)
    if view.share > 0:
        pen.setColor(state_colour(view))
        painter.setPen(pen)
        painter.drawArc(ring, 90 * 16, -round(360 * 16 * view.share))
    middle, main = width / 2, view.main
    if view.ready or view.empty:
        _sign(painter, middle, 45 * scale, 52 * scale, main)
    else:
        _sign(painter, middle, 31 * scale, 32 * scale, main)
        size = _size(23 if len(view.word) < 4 else 20, scale)
        x = middle - text_advance(view.word, size) / 2
        foot = 53 * scale + cap_height(size) / 2
        outlined_text(painter, x, foot, view.word, size, QColor('#ffffff'), CLEAR)
    kinds = view.supplies
    size = _size(14 if len(kinds) == 1 else 11, scale)
    sign = 15 * scale if len(kinds) > 1 else 0.0
    while True:  # as large as the ring leaves room for
        icon, gap = sign * 1.13, 5 * scale
        wide = sum(_count_width(kind.load, size) + icon for kind in kinds) + gap * (len(kinds) - 1)
        if wide <= 62 * scale or size <= 6:
            break
        size, sign = size - 1, sign * 0.94
    x = middle - wide / 2
    for kind in kinds:
        if icon:
            _sign(painter, x + sign / 2, 74 * scale, sign, kind)
        _count(painter, x + icon, 74 * scale, kind.load, size, _left_colour(kind.load, TEAM_SCORE_LABEL))
        x += icon + _count_width(kind.load, size) + gap


def _rack(painter, width, height, scale, view):
    """The sign of each supply, then a rocket for each one the event gives: in its colour those left, the next one filling
    up, faint those gone."""
    _box(painter, width, height, scale)
    side = 10 * scale
    size = _size(15 if view.ready or view.empty else 20, scale)
    x = width - side - text_advance(view.word, size)
    outlined_text(painter, x, height / 2 + cap_height(size) / 2, view.word, size, state_colour(view), CLEAR)
    kinds, wide = view.supplies, 32 * scale
    left = side + wide + 7 * scale
    room = width - side - 56 * scale - left  # beside the word's
    for row, kind in enumerate(kinds):
        load, middle = kind.load, height * (0.5 if len(kinds) == 1 else (0.28, 0.72)[row])
        if kind.selected and len(kinds) > 1:
            tall = height * 0.4
            _frame(painter, QRectF(side - 4 * scale, middle - tall / 2, wide + 8 * scale, tall), kind, scale)
        _sign(painter, side + wide / 2, middle, wide, kind)
        if load.unlimited:
            _count(painter, left + 6 * scale, middle, load, _size(19, scale), QColor('#ffffff'))
            continue
        lines = 2 if len(kinds) == 1 and load.slots > 7 else 1
        across = math.ceil(load.slots / lines)
        step = min(room / across, 25 * scale)
        for slot in range(load.slots):
            at = left + (slot % across + 0.5) * step
            down = middle + (slot // across - (lines - 1) / 2) * 24 * scale
            long = step * 0.92
            _flat(painter, at, down, long, QColor(*OFF))
            if slot >= load.left:
                continue
            following = slot == load.left - 1
            share = view.share if following else 1.0
            painter.save()
            painter.setClipRect(QRectF(at - long / 2, down - long / 2, long * share, long))
            _flat(painter, at, down, long, state_colour(view) if following else QColor(kind_colour(kind)))
            painter.restore()


def _slim(painter, width, height, scale, view):
    """A thin bar without a box, to stand close to the car."""
    colour, main = state_colour(view), view.main
    bar = QRectF(34 * scale, 20 * scale, width - 36 * scale, 8 * scale)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(*UNDER))
    painter.drawRoundedRect(bar.adjusted(-2 * scale, -2 * scale, 2 * scale, 2 * scale), 4 * scale, 4 * scale)
    _bar(painter, bar, view, 3 * scale)
    at, middle = 16 * scale, height / 2
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(*UNDER))
    painter.drawRoundedRect(QRectF(0, middle - 10 * scale, 31 * scale, 20 * scale), 4 * scale, 4 * scale)
    _sign(painter, at, middle, 27 * scale, main)
    size, line = _size(13, scale), 9 * scale
    outlined_text(painter, 35 * scale, line + cap_height(size) / 2, view.word, size, colour, TEAM_SCORE_INK)
    right = width - 2 * scale
    if len(view.supplies) > 1:
        _counts(painter, right, line, view, size, 20 * scale, scale, TEAM_SCORE_INK)
        return
    x = right - _count_width(main.load, size)
    _count(painter, x, line, main.load, size, _left_colour(main.load, '#ffffff'), TEAM_SCORE_INK)


PANELS = {'lines': _lines, 'tiles': _tiles, 'compact': _compact}  # core.rockets.LOOKS
DRAWN = {'rocketdial': _dial, 'rocketrack': _rack, 'rocketbar': _slim}
