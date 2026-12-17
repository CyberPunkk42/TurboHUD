"""Drawing the sections that came with the Turbo style's concepts (backlog 21), in every HUD style: the pedal graph. What
they show is turbohud.core.pedalgraph's; the box's panel is drawn by the section's window.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from turbohud.core.hud import CAP_SHARE
from turbohud.core.pedalgraph import SPAN
from turbohud.core.turbo import LABEL_COLOUR
from turbohud.hud.painter import CLEAR, outlined_text, pick_colour, text_advance
from turbohud.hud.turbo import draw_heading_line

PEDALS_WIDTH, PEDALS_HEIGHT = 300, 136  # its box at scale 1 (hud.EVERY_RACE_SECTION)
HEADING_ROOM = 36  # of it, for the heading where the style has one (Turbo)
SIDE = 15.5  # at its sides
GRID = (110, 120, 148, 90)


def draw_pedals(painter, width, height, view, theme, heading='', accent=''):
    """The pedal graph in a box `width` x `height`, the newest at the right: the throttle a line, the brake a dashed one,
    so they are told apart without their colours too. `heading`: over it, on the style's stepped line in `accent`."""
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
        outlined_text(painter, left, 23 * scale, heading, tall, pick_colour(theme, 'text'), CLEAR)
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
    outline = CLEAR if heading else QColor(theme.outline_color[:7])
    x = left
    for text, colour in (('Throttle', 'ahead'), ('Brake', 'behind')):
        outlined_text(painter, x, words, text, size, pick_colour(theme, colour), outline)
        x += text_advance(text, size) + 18 * scale
    last = f'last {SPAN:.0f} s'
    outlined_text(painter, right - text_advance(last, size), words, last, size, QColor(LABEL_COLOUR), outline)
    painter.restore()
