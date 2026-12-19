"""Drawing the Turbo HUD style (asked for by the user on 2026-12-16, from concepts they chose): its panel with cut
corners and the red line round its foot, its headings over a stepped line, its cards (placed by turbohud.core.turbo),
the delta bar and the radar's round face. The text, the bars and the car are turbohud.hud.painter's.
"""

import math
from dataclasses import replace
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF

from turbohud.core.hud import steady_text
from turbohud.core.styles import readable_fill
from turbohud.core.turbo import (
    REV_COLOURS,
    Dial,
    Gauge,
    Level,
    Line,
    Mark,
    Pedal,
    Reading,
    Rising,
    Slants,
    Text,
    Ticks,
    heading_line,
    rev_colour,
)
from turbohud.hud.painter import (
    CELL_OFF,
    CLEAR,
    PILL_TRACK,
    TURBO_TYRE_LETTER,
    cap_height,
    car_glow,
    current_style,
    delta_bar_color,
    draw_car,
    draw_cells,
    outlined_text,
    panel_edge,
    pick_colour,
    shaded,
    slanted_path,
    text_advance,
    using,
)

RAIL_SIDE = 0.34  # how far up its sides the red line goes, as a share of the panel's height
CUT_SHARE = 0.2  # a corner's cut, at most this share of the panel's height
SEPARATOR = (58, 66, 88, 150)  # the thin line between a list's rows
DELTA_CELLS = 14  # the delta bar's cells, half on each side of its middle
DELTA_TEXT = 0.42  # its number's room, as a share of its width
DOT_EDGE = (8, 10, 16, 255)  # round a car on the map
TICK = (235, 238, 245, 210)  # a speedometer's ticks and the thin line round them
RADAR_RING = (170, 178, 200, 150)  # the radar's inner ring


def panel_cut(style, height, scale):
    return min(style.cut * scale, height * CUT_SHARE)


def panel_path(rect, cut):
    """The panel's outline: its top left and both bottom corners cut off, the top right square."""
    x, y, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
    points = ((x + cut, y), (r, y), (r, b - cut), (r - cut, b), (x + cut, b), (x, b - cut), (x, y + cut))
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(*point) for point in points]))
    path.closeSubpath()
    return path


def draw_panel(painter, rect, style, scale):
    """The style's panel in `rect` with its red line (Style.rail)."""
    ratio = abs(painter.deviceTransform().m11()) or 1.0
    image = _panel_image(
        rect.width(),
        rect.height(),
        panel_cut(style, rect.height(), scale),
        style.panel,
        shaded(style.accent),
        max(1.5, style.rail * scale) if style.rail else 0.0,
        ratio,
    )
    painter.drawImage(rect.topLeft(), image)


@lru_cache(maxsize=32)
def _panel_image(width, height, cut, colour, accent, rail, ratio):
    """Made once a size and kept, as window.panel_image: a large panel drawn each frame costs time."""
    made = QImage(
        max(1, math.ceil(width * ratio)),
        max(1, math.ceil(height * ratio)),
        QImage.Format_ARGB32_Premultiplied,
    )
    made.setDevicePixelRatio(ratio)
    made.fill(Qt.transparent)
    painter = QPainter(made)
    painter.setRenderHint(QPainter.Antialiasing)
    path = panel_path(QRectF(0, 0, width, height), cut)
    painter.fillPath(path, QColor(*colour))
    if rail:
        side = height - max(cut * 1.6, height * RAIL_SIDE)
        line = (
            (0, side),
            (0, height - cut),
            (cut, height),
            (width - cut, height),
            (width, height - cut),
            (width, side),
        )
        pen = QPen(QColor(accent), 2 * rail)  # half of it outside the panel, clipped off
        pen.setCapStyle(Qt.FlatCap)
        pen.setJoinStyle(Qt.MiterJoin)
        painter.setClipPath(path)
        painter.setPen(pen)
        painter.drawPolyline(QPolygonF([QPointF(*point) for point in line]))
    painter.end()
    return made


def draw_heading_line(painter, left, end, right, baseline, size, colour):
    """A heading's stepped line: under its words from `left` to `end`, a step up, then on to `right`."""
    upper, lower = heading_line(baseline, size)
    step = lower - upper
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(shaded(colour)), max(1.5, size * 0.13))
    pen.setJoinStyle(Qt.MiterJoin)
    pen.setCapStyle(Qt.FlatCap)
    painter.setPen(pen)
    end = min(end, right - step)
    points = ((left, lower), (end, lower), (end + step, upper), (right, upper))
    painter.drawPolyline(QPolygonF([QPointF(*point) for point in points]))
    painter.restore()


def _text(painter, item, theme, opacity=1.0, as_drawn=False):
    """A turbo.Text, smaller where it is wider than its room; with `numbers` in the style's font for them
    and, in a ring, in its middle by its own width, not by zeros' (81% sat left of it)."""
    if not item.text:
        return
    if item.numbers and current_style().numbers:
        with using(current_style().numbers):
            _text(painter, replace(item, numbers=False), theme, opacity, True)
        return
    size, wide = item.size, text_advance(steady_text(item.text), item.size)
    if item.room and wide > item.room:
        size = max(5, math.floor(size * item.room / wide))
        wide = text_advance(steady_text(item.text), size)
    x = item.x - (wide if item.align == 'right' else wide / 2 if item.align == 'centre' else 0)
    if item.align == 'right':
        x = item.x - text_advance(item.text, size)
    elif item.align == 'centre' and as_drawn:
        x = item.x - text_advance(item.text, size) / 2
    color = current_style().accent if item.color == 'style' else item.color
    name, _at, share = color.partition('@')  # 'text@0.40': faded in that far (the leader's lap)
    painter.save()
    painter.setOpacity(painter.opacity() * opacity * (float(share) if share else 1.0))
    edge = panel_edge(current_style()) if item.edge else CLEAR
    outlined_text(painter, x, item.baseline, item.text, size, pick_colour(theme, name), edge)
    painter.restore()


def draw_card(
    painter, card, theme, style, scale, sectors=None, gap_colour='', height=None, down=0.0, values=None
):
    """A turbo.Card: its panel, `height` tall (the box's, where room was added by hand: what is on it `down` in it), its
    block, bars, car and texts. `sectors`: My laps' (hud.Sectors). `gap_colour`: a live
    battle's gap, between the two names, in this colour. `values`: how far the dash's cells are lit ({'revs', 'throttle', 'brake'}:
    0 to 1), and the 'colours' they are lit in (the first, the middle and the last)."""
    rect = QRectF(0, 0, card.width, height or card.height)
    values = values or {}
    if card.face == ('style',):
        radius = min(style.radius, rect.height() / 2, rect.width() / 2)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
        painter.setBrush(QColor(*style.panel))
        painter.drawRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
        painter.restore()
    else:
        bare = card.face == ('bare',)
        draw_panel(painter, rect, replace(style, rail=0.0) if bare else style, scale)
    if card.block is not None:
        _block(painter, card.block, rect, style, scale)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate(0, down)
    if card.heading is not None:
        _text(painter, card.heading, theme)
        end = card.heading.x + text_advance(card.heading.text, card.heading.size)
        right = card.width - card.heading.x
        draw_heading_line(
            painter, card.heading.x, end, right, card.heading.baseline, card.heading.size, style.accent
        )
    for shape in card.shapes:
        _shape(painter, shape, theme, values)
    for bar in card.bars:
        box = QRectF(bar.x, bar.y, bar.width, bar.height)
        draw_cells(painter, box, bar.fill, pick_colour(theme, bar.color), bar.across)
    if card.car is not None:
        _car(painter, card.car, theme, scale)
    if card.sectors and sectors:
        _sectors(painter, card, sectors, theme)
    for index, text in enumerate(card.texts):
        if gap_colour and not index and text.text.count('  ') >= 2:
            _names(painter, text, theme, gap_colour)
        else:
            _text(painter, text, theme)
    painter.restore()


def _shape(painter, shape, theme, values):
    """One of a card's shapes: the rev ring, a row of slanted cells, a tire compound's mark or a box."""
    colours = values.get('colours') or REV_COLOURS
    painter.setPen(Qt.NoPen)
    if isinstance(shape, Dial):
        share = values.get(shape.value) if shape.share is None else shape.share
        _dial(painter, shape, share or 0.0, colours)
    elif isinstance(shape, Slants):
        lit = min(max(values.get(shape.value) or 0.0, 0.0), 1.0) * shape.count
        lean = shape.height * shape.lean
        each = (shape.width - lean) / shape.count
        for index in range(shape.count):
            x = shape.x + index * each
            tall = shape.height + shape.grow * max(0, index - (shape.count - 5))
            cell = slanted_path(x, shape.y, x + each * 0.9 + lean, shape.y + tall, lean, lean)
            painter.fillPath(cell, QColor(*CELL_OFF))
            share = min(max(lit - index, 0.0), 1.0)
            if share:
                colour = pick_colour(theme, shape.color) if shape.color else _rev(index, shape.count, colours)
                painter.save()
                painter.setClipRect(QRectF(x, shape.y, (each * 0.9 + lean) * share, tall))
                painter.fillPath(cell, colour)
                painter.restore()
    elif isinstance(shape, Rising):
        _rising(painter, shape, values.get(shape.value) or 0.0, colours)
    elif isinstance(shape, Level):
        _level(painter, shape, values.get(shape.value) or 0.0, theme)
    elif isinstance(shape, Reading):
        share = values.get(shape.value)
        if share is not None:
            words = f'{min(max(share, 0.0), 1.0) * 100:.0f}%'
            place = Text(words, shape.x, shape.baseline, shape.size, 'text', shape.align, shape.room)
            _text(painter, place, theme)
    elif isinstance(shape, Line):
        _line(painter, shape)
    elif isinstance(shape, Ticks):
        _ticks(painter, shape)
    elif isinstance(shape, Pedal):
        _pedal(painter, shape, values.get(shape.value), theme)
    elif isinstance(shape, Gauge):
        middle = shape.radius - shape.thick / 2
        ring = QRectF(shape.x - middle, shape.y - middle, 2 * middle, 2 * middle)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(*PILL_TRACK), shape.thick, Qt.SolidLine, Qt.FlatCap))
        painter.drawEllipse(ring)
        fill = min(max(shape.fill, 0.0), 1.0)
        if fill:
            painter.setPen(QPen(pick_colour(theme, shape.color), shape.thick, Qt.SolidLine, Qt.RoundCap))
            painter.drawArc(ring, 90 * 16, -round(fill * 360 * 16))
    elif isinstance(shape, Mark):
        line = shape.size * 0.12
        painter.setPen(QPen(QColor(shape.color), line))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(
            QRectF(shape.x, shape.y, shape.size, shape.size).adjusted(
                line / 2, line / 2, -line / 2, -line / 2
            )
        )
        size = max(6, round(shape.size * 0.56))
        with using(TURBO_TYRE_LETTER):
            left = shape.x + (shape.size - text_advance(shape.letter, size)) / 2
            baseline = shape.y + (shape.size + cap_height(size)) / 2
            outlined_text(
                painter,
                left,
                baseline,
                shape.letter,
                size,
                pick_colour(theme, 'text'),
                panel_edge(current_style()),
            )
    else:
        box, colour = QRectF(shape.x, shape.y, shape.width, shape.height), QColor(shape.color)
        colour.setAlphaF(shape.opacity)
        if not shape.radius:
            painter.fillRect(box, colour)
            if shape.edge:
                painter.setPen(QPen(QColor(shape.edge), 1.5))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(box)
            return
        painter.setPen(QPen(QColor(shape.edge), 1.5) if shape.edge else Qt.NoPen)
        painter.setBrush(colour)
        painter.drawRoundedRect(box, shape.radius, shape.radius)


def _pedal(painter, pedal, share, theme):
    """A pedal's four bars, the first darker and the last lighter, as the concept's, and its percentage."""
    k, lit = pedal.size, min(max(share or 0.0, 0.0), 1.0)
    colour = pick_colour(theme, pedal.color)
    for index in range(4):
        x, top = pedal.x + (index * 26 - 52) * k, pedal.y - index * 15 * k
        points = ((4, top + 56 * k), (27, top + 43 * k), (23, pedal.y + 78 * k), (0, pedal.y + 78 * k))
        bar = QPainterPath()
        bar.addPolygon(QPolygonF([QPointF(x + right * k, y) for right, y in points]))
        bar.closeSubpath()
        painter.fillPath(bar, QColor(*CELL_OFF))
        part = min(max(lit * 4 - index, 0.0), 1.0)
        if part:
            painter.save()
            painter.setClipRect(QRectF(x, pedal.y - 10 * k, 27 * k * part, 100 * k))
            painter.fillPath(bar, colour.darker(130 - index * 10) if index < 3 else colour.lighter(112))
            painter.restore()
    if share is not None:
        text = Text(f'{lit * 100:.0f}%', pedal.x, pedal.baseline, pedal.text, 'text', 'centre')
        _text(painter, text, theme)


def _rising(painter, bars, share, colours):
    """A row of slanted bars, each taller than the one before it."""
    lit = min(max(share, 0.0), 1.0) * bars.count
    each = (bars.width - bars.high * bars.lean) / bars.count
    for index in range(bars.count):
        tall = bars.low + (bars.high - bars.low) * index / max(bars.count - 1, 1)
        x, lean = bars.x + index * each, tall * bars.lean
        bar = slanted_path(x, bars.y - tall, x + each * 0.8 + lean, bars.y, lean, lean)
        painter.fillPath(bar, QColor(*CELL_OFF))
        part = min(max(lit - index, 0.0), 1.0)
        if part:
            painter.save()
            painter.setClipRect(QRectF(x, bars.y - tall, (each * 0.8 + lean) * part, tall))
            painter.fillPath(bar, _rev(index, bars.count, colours))
            painter.restore()


def _level(painter, bar, share, theme):
    path = QPainterPath()
    path.addRoundedRect(QRectF(bar.x, bar.y, bar.width, bar.height), bar.radius, bar.radius)
    painter.fillPath(path, QColor(*CELL_OFF))
    share = min(max(share, 0.0), 1.0)
    if share:
        painter.save()
        painter.setClipRect(QRectF(bar.x, bar.y, bar.width * share, bar.height))
        painter.fillPath(path, pick_colour(theme, bar.color))
        painter.restore()


def _line(painter, line):
    """A line through its points, its ends fading out along the way from the first to the last."""
    colour = QColor(shaded(current_style().accent) if line.color == 'style' else line.color)
    clear = QColor(colour)
    clear.setAlpha(0)
    first, last = line.fade
    brush = QLinearGradient(QPointF(*line.points[0]), QPointF(*line.points[-1]))
    brush.setColorAt(0, clear if first else colour)
    brush.setColorAt(first, colour)
    brush.setColorAt(1 - last, colour)
    brush.setColorAt(1, clear if last else colour)
    pen = QPen(brush, line.thick)
    pen.setCapStyle(Qt.FlatCap)
    pen.setJoinStyle(Qt.MiterJoin)
    painter.setBrush(Qt.NoBrush)
    painter.setPen(pen)
    painter.drawPolyline(QPolygonF([QPointF(*point) for point in line.points]))


def _ticks(painter, ticks):
    painter.setBrush(Qt.NoBrush)
    painter.setPen(QPen(QColor(*TICK), max(1.0, ticks.thick)))
    if ticks.ring:
        radius = ticks.radius
        ring = QRectF(ticks.x - radius, ticks.y - radius, 2 * radius, 2 * radius)
        painter.drawArc(ring, round(ticks.start * 16), -round(ticks.sweep * 16))
    inner = ticks.radius - ticks.length
    for index in range(ticks.count):
        angle = math.radians(ticks.start - ticks.sweep * index / max(ticks.count - 1, 1))
        across, up = math.cos(angle), math.sin(angle)
        painter.drawLine(
            QPointF(ticks.x + ticks.radius * across, ticks.y - ticks.radius * up),
            QPointF(ticks.x + inner * across, ticks.y - inner * up),
        )


def _rev(index, count, colours):
    return QColor(rev_colour(index / max(count - 1, 1), colours))


def _ring_part(ring, start, turn):
    """The path of `turn` degrees of `ring` (a Dial) from `start`, clockwise."""
    inner = ring.radius - ring.thick
    outer_box = QRectF(ring.x - ring.radius, ring.y - ring.radius, 2 * ring.radius, 2 * ring.radius)
    inner_box = QRectF(ring.x - inner, ring.y - inner, 2 * inner, 2 * inner)
    path = QPainterPath()
    path.arcMoveTo(outer_box, start)
    path.arcTo(outer_box, start, -turn)
    path.arcTo(inner_box, start - turn, turn)
    path.closeSubpath()
    return path


def _dial(painter, dial, share, colours):
    """A ring of cells, from the lower left over the top to the lower right, a thin gap between them."""
    lit = min(max(share, 0.0), 1.0) * dial.count
    sweep = dial.sweep / dial.count
    for index in range(dial.count):
        start, turn = dial.start - index * sweep, sweep - dial.gap
        painter.fillPath(_ring_part(dial, start, turn), QColor(*CELL_OFF))
        part = min(max(lit - index, 0.0), 1.0)
        if part:
            painter.fillPath(_ring_part(dial, start, turn * part), _rev(index, dial.count, colours))


def _block(painter, block, rect, style, scale):
    colour = shaded(block.color or readable_fill(style.accent))
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setClipPath(panel_path(rect, panel_cut(style, rect.height(), scale)))
    painter.fillPath(slanted_path(0, 0, block.right, rect.height(), block.slant), QColor(colour))
    painter.restore()


def _names(painter, text, theme, gap_colour):
    """A live battle's two drivers with the gap between them in its own colour."""
    ahead, gap, behind = text.text.split('  ', 2)
    whole = text_advance(steady_text(text.text), text.size)
    size = text.size if not text.room or whole <= text.room else math.floor(text.size * text.room / whole)
    x = text.x
    for part, colour in ((ahead, text.color), (gap, gap_colour), (behind, text.color)):
        outlined_text(
            painter, x, text.baseline, part, size, pick_colour(theme, colour), panel_edge(current_style())
        )
        x += text_advance(steady_text(part) + '  ', size)


def _car(painter, place, theme, scale):
    """The car from above, a light round it in its health's colour, and a bar beside each wheel for the tires."""
    from turbohud.core.turbo import TIRE_GAP

    if place.body is None:
        return
    if place.across:  # drawn upright in a turned painter
        x, y, length, width = place.box
        painter.save()
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.translate(x + length / 2, y + width / 2)
        painter.rotate(90)
        _car(
            painter, replace(place, across=False, box=(-width / 2, -length / 2, width, length)), theme, scale
        )
        painter.restore()
        return
    box = QRectF(*place.box)
    if place.glow:
        car_glow(painter, box, place.body, pick_colour(theme, place.glow))
    draw_car(painter, box, place.body)
    if place.repair is not None:
        _repair(painter, box, place.repair, pick_colour(theme, 'ahead'))
    if place.tires is None:
        return
    fill, colour = place.tires
    wide, tall = box.height() * 0.04 + 1.4 * scale, box.height() * 0.18
    round_share = 0.5 if place.pill else 0.25
    for x in (box.left() - TIRE_GAP * scale - wide, box.right() + TIRE_GAP * scale):
        for y in (box.top() + box.height() * 0.12, box.top() + box.height() * 0.68):
            bar = QPainterPath()
            bar.addRoundedRect(QRectF(x, y, wide, tall), wide * round_share, wide * round_share)
            painter.fillPath(bar, QColor(*CELL_OFF))
            lit = tall * min(max(fill, 0.0), 1.0)
            painter.save()
            painter.setClipRect(QRectF(x, y + tall - lit, wide, lit))
            painter.fillPath(bar, pick_colour(theme, colour))
            painter.restore()


def _repair(painter, box, share, colour):
    """The repair's line: a glowing line across the car, as far up it as its health."""
    y = box.bottom() - min(max(share, 0.0), 1.0) * box.height()
    left, wide = box.left() - box.width() * 0.04, box.width() * 1.08
    tall = box.height() * 0.035
    for part, alpha in ((1.0, 30), (0.65, 55), (0.35, 95)):
        colour.setAlpha(alpha)
        half = tall * part
        painter.fillRect(QRectF(left - half, y - half, wide + 2 * half, 2 * half), colour)
    colour.setAlpha(255)
    line = max(1.5, box.height() * 0.007)
    painter.fillRect(QRectF(left, y - line / 2, wide, line), colour)


def _sectors(painter, card, sectors, theme):
    times, sectors = sectors.times, sectors.colours
    x, y, width, height = card.sectors
    baseline, size = card.sector_text
    each = width / len(sectors)
    lean = height * 0.35
    for index, colour in enumerate(sectors):
        left = x + index * each
        path = slanted_path(left, y, left + each - height * 0.15, y + height, lean, lean)
        painter.fillPath(path, QColor(shaded(colour)) if colour else QColor(*CELL_OFF))
        name = f'S{index + 1}'
        if index < len(times) and times[index]:
            timed = f'{name} {times[index]}'
            name = (
                timed if text_advance(timed, size) < each * 0.95 else name
            )  # many sectors: their names alone
        middle = left + each / 2 - text_advance(name, size) / 2
        outlined_text(
            painter, middle, baseline, name, size, pick_colour(theme, 'text'), panel_edge(current_style())
        )


def draw_delta(painter, width, height, fill, trend, text, theme, style, scale):
    """The delta bar: the delta large at the left, slanted cells at the right lit from their middle, to the right and
    green while gaining, to the left and red while losing."""
    draw_panel(painter, QRectF(0, 0, width, height), style, scale)
    colour = QColor(delta_bar_color(trend))
    fill = min(max(fill, -1.0), 1.0)
    pad = height * 0.3
    size = max(8, round(height * 0.52))
    room = width * DELTA_TEXT - pad
    wide = text_advance(steady_text(text), size)
    if wide > room:
        size = max(6, math.floor(size * room / wide))
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    outlined_text(painter, pad, (height + cap_height(size)) / 2, text, size, colour, panel_edge(style))
    left, right = width * DELTA_TEXT + pad * 0.5, width - pad
    tall = min(height * 0.42, (right - left) * 0.32)
    top = (height - tall) / 2
    lean = tall * 0.2
    each = (right - left - lean) / DELTA_CELLS
    half = DELTA_CELLS // 2
    for index in range(DELTA_CELLS):
        x = left + index * each
        cell = slanted_path(x, top, x + each * 0.82 + lean, top + tall, lean, lean)
        painter.fillPath(cell, QColor(*CELL_OFF))
        # How much of it is lit, from the middle outwards.
        out = index - half if index >= half else half - 1 - index
        lit = min(max(abs(fill) * half - out, 0.0), 1.0) if (index >= half) == (fill > 0) else 0.0
        if lit:
            part = each + lean
            start = x if fill > 0 else x + part * (1 - lit)
            painter.save()
            painter.setClipRect(QRectF(start, top, part * lit, tall))
            painter.fillPath(cell, colour)
            painter.restore()
    middle = left + half * each + lean / 2 - each * 0.09
    painter.fillRect(QRectF(middle - 1, top - tall * 0.15, 2, tall * 1.3), QColor(255, 255, 255))
    painter.restore()


def draw_radar_face(painter, box, style, tint):
    """The radar's round face: the panel's colour (with its Tint on), the red ring round it and a quiet one inside."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    line = max(1.5, box.width() * 0.012)
    face = box.adjusted(line / 2, line / 2, -line / 2, -line / 2)
    painter.setBrush(QColor(*style.panel) if tint else Qt.NoBrush)
    painter.setPen(QPen(QColor(shaded(style.accent)), line))
    painter.drawEllipse(face)
    inner = box.width() * 0.2
    painter.setBrush(Qt.NoBrush)
    painter.setPen(QPen(QColor(*RADAR_RING), max(1.0, box.width() * 0.006)))
    painter.drawEllipse(box.adjusted(inner, inner, -inner, -inner))
    painter.restore()


def draw_radar_side(painter, box, centre, side, colour):
    """The sector of the face a car beside or close by is in (`side`: under 0 the left), in `colour`."""
    colour = QColor(shaded(colour))
    colour.setAlpha(150)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(colour)
    radius = box.width() * 0.485
    round_box = QRectF(centre.x() - radius, centre.y() - radius, 2 * radius, 2 * radius)
    painter.drawPie(round_box, (140 if side < 0 else -40) * 16, 80 * 16)
    painter.restore()
