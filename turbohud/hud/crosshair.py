"""Drawing the Crosshair (core.crosshair), the same in every HUD style: its shape in its colour, with a thin dark edge so that it
shows on snow and sand too."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPainterPathStroker

from turbohud.core.crosshair import SHAPES

EDGE = 1.5  # pixels of dark round it
EDGE_COLOUR = (0, 0, 0, 190)


def _stroked(path, width):
    stroker = QPainterPathStroker()
    stroker.setWidth(width)
    stroker.setJoinStyle(Qt.MiterJoin)
    stroker.setCapStyle(Qt.FlatCap)
    return stroker.createStroke(path)


def shape_path(shape, side, line):
    """The shape `shape` as one outline in a box `side` wide, its middle at (0, 0), its lines `line` thick."""
    unit = side / 100
    whole = QPainterPath()
    for kind, *numbers in SHAPES[shape][1]:
        numbers = [number * unit for number in numbers]
        part = QPainterPath()
        if kind == 'line':
            part.moveTo(numbers[0], numbers[1])
            for at in range(2, len(numbers), 2):
                part.lineTo(numbers[at], numbers[at + 1])
            if numbers[:2] == numbers[-2:]:
                part.closeSubpath()  # its corner there as pointed as the others
            part = _stroked(part, line)
        elif kind == 'ring':
            part.addEllipse(QPointF(0, 0), numbers[0], numbers[0])
            part = _stroked(part, line)
        else:
            part.addEllipse(QPointF(numbers[0], numbers[1]), numbers[2], numbers[2])
        whole = whole.united(part)
    return whole


def draw_crosshair(painter, width, height, look):
    """The Crosshair `look` in the middle of a box `width` x `height`, as large as it allows."""
    side = min(width, height)
    path = shape_path(look.shape, side, min(look.line, side / 8))
    painter.save()
    painter.translate(width / 2, height / 2)
    painter.setOpacity(painter.opacity() * look.opacity / 100)
    # Beside the shape, not under it: see-through, the dark would show in the colour.
    painter.fillPath(_stroked(path, 2 * EDGE).subtracted(path), QColor(*EDGE_COLOUR))
    painter.fillPath(path, QColor(look.colour))
    painter.restore()
