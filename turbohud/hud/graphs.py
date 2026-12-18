"""Drawing the sections that came with the Turbo style's concepts (backlog 21), in every HUD style: the pedal graph and the
lap line. What they show is turbohud.core.pedalgraph's and lapline's; the box's panel is drawn by the section's window.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from turbohud.core.hud import CAP_SHARE
from turbohud.core.pedalgraph import SPAN
from turbohud.core.turbo import LABEL_COLOUR
from turbohud.hud.painter import (
    CLEAR,
    cap_height,
    current_style,
    outlined_text,
    panel_edge,
    pick_colour,
    shaded,
    text_advance,
)
from turbohud.hud.turbo import DOT_EDGE, draw_heading_line

PEDALS_WIDTH, PEDALS_HEIGHT = 300, 136  # its box at scale 1 (hud.EVERY_RACE_SECTION)
HEADING_ROOM = 36  # of it, for the heading where the style has one (Turbo)
SIDE = 15.5  # at its sides
GRID = (110, 120, 148, 90)


def draw_pedals(painter, width, height, view, theme, heading='', accent='', panel=True):
    """The pedal graph in a box `width` x `height`, the newest at the right: the throttle a line, the brake a dashed one,
    so they are told apart without their colours too. `heading`: over it, on the style's stepped line in `accent`. `panel`: there is one behind it."""
    edge = panel_edge(current_style(), panel)
    usual = PEDALS_HEIGHT if heading else PEDALS_HEIGHT - HEADING_ROOM
    scale = min(width / PEDALS_WIDTH, height / usual)
    left, right = SIDE * scale, width - SIDE * scale
    top = (12 + (HEADING_ROOM if heading else 0)) * scale
    size = max(6, round(11 * scale))
    words = height - 10 * scale  # the legend's baseline
    foot = words - size * CAP_SHARE - 7 * scale
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    if heading:
        tall = max(6, round(17 * scale))
        outlined_text(painter, left, 23 * scale, heading, tall, pick_colour(theme, 'text'), edge)
        end = left + text_advance(heading, tall)
        draw_heading_line(painter, left, end, right, 23 * scale, tall, accent)
    for share in (0, 0.5, 1):
        y = top + share * (foot - top)
        painter.fillRect(QRectF(left, y - 0.5, right - left, 1), QColor(*GRID))
    line = max(1.5, 2.2 * scale)
    for pedal, colour, dashed in ((2, 'behind', True), (1, 'ahead', False)):
        # From the newest, so the dashes stand still while the line moves.
        points = [
            QPointF(right - sample[0] / SPAN * (right - left), foot - sample[pedal] * (foot - top))
            for sample in reversed(view.samples)
        ]
        pen = QPen(pick_colour(theme, colour), line)
        pen.setJoinStyle(Qt.RoundJoin)
        pen.setCapStyle(Qt.FlatCap)
        if dashed:
            pen.setDashPattern([2.4, 1.2])
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPolyline(QPolygonF(points))
    outline = edge if heading else QColor(theme.outline_color[:7])
    x = left
    for text, colour in (('Throttle', 'ahead'), ('Brake', 'behind')):
        outlined_text(painter, x, words, text, size, pick_colour(theme, colour), outline)
        x += text_advance(text, size) + 18 * scale
    last = f'last {SPAN:.0f} s'
    outlined_text(painter, right - text_advance(last, size), words, last, size, QColor(LABEL_COLOUR), outline)
    painter.restore()


LINE_WIDTH, LINE_HEIGHT = 375, 64  # the lap line's box at scale 1
LINE_NARROW = 200  # it is drawn smaller in a box narrower than this (at scale 1)
LINE_COLOUR = '#5b6380'
DOT_COLOURS = {'leader': '#b04bff', 'lapped': '#6fb7ff', 'other': '#e4e8f0'}
DOT_INK = '#0b0f16'
PIT_OPACITY = 0.45  # a car in the pits, as on the track map


def draw_lap_line(painter, width, height, view, theme, plain=False):
    """The lap line in a box `width` x `height`: a mark at the start, a dot with its place for each car, the player's
    larger in the Highlight colour. `plain`: on a panel, its words without an edge round them."""
    scale = min(width / LINE_NARROW, height / LINE_HEIGHT)
    left, right, y = 20 * scale, width - 20 * scale, height / 2 - 8 * scale
    size = max(6, round(11 * scale))
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    thick = max(1.5, 2 * scale)
    painter.fillRect(QRectF(left, y - thick / 2, right - left, thick), QColor(LINE_COLOUR))
    mark = 16 * scale
    painter.fillRect(QRectF(left - thick / 2, y - mark / 2, thick, mark), pick_colour(theme, 'text'))
    outline = panel_edge(current_style()) if plain else QColor(theme.outline_color[:7])
    words = y + 27 * scale
    outlined_text(painter, left, words, 'Start', size, QColor(LABEL_COLOUR), outline)
    finish = right - text_advance('Finish', size)
    outlined_text(painter, finish, words, 'Finish', size, QColor(LABEL_COLOUR), outline)
    for car in view.cars:
        radius = (11 if car.role == 'me' else 8.5) * scale
        at = QPointF(left + min(max(car.share, 0.0), 1.0) * (right - left), y)
        colour = QColor(shaded(theme.accent_color if car.role == 'me' else DOT_COLOURS[car.role]))
        painter.setOpacity(PIT_OPACITY if car.in_pit else 1.0)
        painter.setPen(QPen(QColor(*DOT_EDGE), max(1.0, 1.2 * scale)))
        painter.setBrush(colour)
        painter.drawEllipse(at, radius, radius)
        text = str(car.place)
        letters = max(6, round(radius * (1.3 if len(text) == 1 else 1.0)))
        ink = QColor('#ffffff' if car.role == 'leader' else DOT_INK)
        x = at.x() - text_advance(text, letters) / 2
        outlined_text(painter, x, y + cap_height(letters) / 2, text, letters, ink, CLEAR)
    painter.restore()
