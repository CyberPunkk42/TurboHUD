"""Drawing the Rockets sections (core.rockets), the same in every HUD style: a panel, a dial, a rack and a bar, from the samples
the user saw on 2026-12-23. Green is ready, yellow loading, red none left, each with a word, a number or a picture too."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF

from turbohud.core.hud import ROCKETS_SIZES
from turbohud.hud.graphs import TEAM_SCORE_BACK, TEAM_SCORE_INK, TEAM_SCORE_LABEL
from turbohud.hud.painter import CLEAR, cap_height, grounded, outlined_text, shaded, text_advance

READY, LOADING, NONE_LEFT = '#5ee07a', '#ffe14d', '#ff6b6b'
FLAME = '#ff9a2e'
OFF = (255, 255, 255, 40)  # what is not loaded
UNDER = (0, 0, 0, 150)  # under the bar's parts, over the game
DARK = '#0c0e12'  # words on a full bar
TILT = 45  # a rocket to shoot leans, a booster stands on its flame


def state_colour(view):
    return QColor(shaded(NONE_LEFT if view.empty else READY if view.ready else LOADING))


def draw_rockets(painter, width, height, view, name):
    """The Rockets section `name` (core.rockets.SECTIONS) in a box `width` x `height`: as large as both allow, in its middle."""
    wide, tall = ROCKETS_SIZES[name]
    scale = min(width / wide, height / tall)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate((width - wide * scale) / 2, (height - tall * scale) / 2)
    LOOKS[name](painter, wide * scale, tall * scale, scale, view)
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


def _icon(painter, x, y, tall, colour, booster, flame=None):
    """A small rocket beside a number: one to shoot leaning, so the two are told apart."""
    painter.save()
    painter.translate(x, y)
    painter.rotate(0 if booster else TILT)
    _rocket(painter, 0, 0, tall, colour, booster, flame)
    painter.restore()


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


def _counts(painter, right, middle, view, size, icon, scale, edge=CLEAR):
    """Each kind's rocket and number, ending at `right`."""
    x = right
    for load, booster in reversed(view.kinds):
        colour = _left_colour(load, '#ffffff')
        x -= _count_width(load, size)
        _count(painter, x, middle, load, size, colour, edge)
        x -= icon * 0.65
        _icon(painter, x, middle, icon, colour, booster, QColor(FLAME) if load.left > 0 else None)
        x -= icon * 0.55 + 6 * scale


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


def _panel(painter, width, height, scale, view):
    """A heading with what is left, and a wide bar with READY or the seconds in it."""
    _box(painter, width, height, scale)
    side, head, small = 12 * scale, 16 * scale, _size(11, scale)
    title = 'BOOST' if view.shots is None else 'ROCKETS'
    outlined_text(painter, side, head + cap_height(small) / 2, title, small, QColor(TEAM_SCORE_LABEL), CLEAR)
    _counts(painter, width - side, head, view, _size(17, scale), 20 * scale, scale)
    bar = QRectF(side, 32 * scale, width - 2 * side, height - 44 * scale)
    _bar(painter, bar, view, 4 * scale)
    text, size = view.word if view.ready or view.empty else f'{view.word} s', _size(17, scale)
    ink, edge = (QColor(DARK), CLEAR) if view.ready else (QColor('#ffffff'), TEAM_SCORE_INK)
    x = bar.center().x() - text_advance(text, size) / 2
    outlined_text(painter, x, bar.center().y() + cap_height(size) / 2, text, size, ink, edge)


def _dial(painter, width, height, scale, view):
    """A ring that fills as it loads; in it a rocket once ready, the seconds before, and what is left."""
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
    middle, heart = width / 2, 42 * scale
    if view.ready:
        _rocket(
            painter,
            middle,
            heart,
            38 * scale,
            QColor('#ffffff'),
            view.boosters is not None,
            QColor(FLAME),
        )
    elif view.empty:
        _rocket(painter, middle, heart, 38 * scale, state_colour(view), view.boosters is not None)
    else:
        size = _size(27 if len(view.word) < 4 else 22, scale)
        x = middle - text_advance(view.word, size) / 2
        outlined_text(painter, x, heart + cap_height(size) / 2, view.word, size, QColor('#ffffff'), CLEAR)
    size, kinds = _size(14, scale), view.kinds
    icon = 14 * scale if len(kinds) > 1 else 0.0
    gap = 6 * scale
    x = (
        middle
        - (sum(_count_width(load, size) + icon for load, _booster in kinds) + gap * (len(kinds) - 1)) / 2
    )
    for load, booster in kinds:
        colour = _left_colour(load, TEAM_SCORE_LABEL)
        if icon:
            _icon(painter, x + 5 * scale, 73 * scale, icon, colour, booster)
        _count(painter, x + icon, 73 * scale, load, size, colour)
        x += icon + _count_width(load, size) + gap


def _rack(painter, width, height, scale, view):
    """A rocket for each one the event gives: white those left, the next one filling up, faint those gone."""
    _box(painter, width, height, scale)
    side = 12 * scale
    size = _size(15 if view.ready or view.empty else 20, scale)
    right = width - side
    x = right - text_advance(view.word, size)
    outlined_text(painter, x, height / 2 + cap_height(size) / 2, view.word, size, state_colour(view), CLEAR)
    kinds = view.kinds
    across = height / max(len(kinds), 1)
    room = width - 2 * side - 56 * scale  # the word's
    for row, (load, booster) in enumerate(kinds):
        middle = height * (0.5 if len(kinds) == 1 else (0.28, 0.72)[row])
        step = min(across * (0.47 if len(kinds) == 1 else 0.72), room / load.slots)
        tall = min(step * 1.27, across * 0.8)
        for slot in range(load.slots):
            at = side + (slot + 0.5) * step
            _rocket(painter, at, middle, tall, QColor(*OFF), booster)
            if not load.unlimited and slot >= load.left:
                continue
            following = load.unlimited or slot == load.left - 1
            share = view.share if following else 1.0
            colour = state_colour(view) if following else QColor('#ffffff')
            painter.save()
            painter.setClipRect(
                QRectF(at - tall / 2, middle + tall * 0.55 - tall * 1.1 * share, tall, tall * 1.1 * share)
            )
            _rocket(painter, at, middle, tall, colour, booster, QColor(FLAME))
            painter.restore()
        if load.unlimited:
            sign = max(6, round(tall * 0.5))
            _count(painter, side + step + 6 * scale, middle, load, sign, QColor('#ffffff'))


def _slim(painter, width, height, scale, view):
    """A thin bar without a box, to stand close to the car."""
    colour = state_colour(view)
    bar = QRectF(26 * scale, 20 * scale, width - 28 * scale, 8 * scale)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(*UNDER))
    painter.drawRoundedRect(bar.adjusted(-2 * scale, -2 * scale, 2 * scale, 2 * scale), 4 * scale, 4 * scale)
    _bar(painter, bar, view, 3 * scale)
    booster = view.boosters is not None
    at, middle = 11 * scale, height / 2 - scale
    _rocket(painter, at, middle, 28 * scale, QColor(*UNDER), booster)
    body = QColor('#ffffff') if view.ready else colour
    _rocket(painter, at, middle, 24.5 * scale, body, booster, None if view.empty else QColor(FLAME))
    size, line = _size(13, scale), 9 * scale
    outlined_text(painter, 28 * scale, line + cap_height(size) / 2, view.word, size, colour, TEAM_SCORE_INK)
    right = width - 2 * scale
    if len(view.kinds) > 1:
        _counts(painter, right, line, view, size, 14 * scale, scale, TEAM_SCORE_INK)
        return
    for load, _booster in view.kinds:
        x = right - _count_width(load, size)
        _count(painter, x, line, load, size, _left_colour(load, '#ffffff'), TEAM_SCORE_INK)


LOOKS = {'rocketpanel': _panel, 'rocketdial': _dial, 'rocketrack': _rack, 'rocketbar': _slim}
