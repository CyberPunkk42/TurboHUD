"""Layouts that fold as TurboHUD's window gets narrower (asked for by the user on 2026-12-24): what stands side by side
moves under each other, so a narrow window is a list and nothing is cut off."""

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QSizePolicy

from turbohud.overlay import layout_items  # noqa: F401 (it mends addLayout)

SLIDER_MOST = 260  # how wide a widget that takes the room left (a slider) gets


class _Folding(QLayout):
    """What both have in common: their items, and a height that follows the width (_place)."""

    def __init__(self, parent=None, spacing=6, below=6):
        super().__init__(parent)
        self._items = []
        self.below = below  # between the lines
        self.setSpacing(spacing)

    def addItem(self, item):
        self._items.append(item)
        self.invalidate()

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        if not 0 <= index < len(self._items):
            return None
        item = self._items.pop(index)
        self.invalidate()
        return item

    def expandingDirections(self):
        return Qt.Orientations()

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._fold(QRect(0, 0, width, 0), False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._fold(rect, True)

    def minimumSize(self):
        """As narrow as its widest item."""
        return self._with_margins(
            max((item.minimumSize().width() for item in self._shown()), default=0),
            max((item.minimumSize().height() for item in self._shown()), default=0),
        )

    def _shown(self):
        return [item for item in self._items if not item.isEmpty()]

    def _with_margins(self, width, height):
        margins = self.contentsMargins()
        return QSize(width + margins.left() + margins.right(), height + margins.top() + margins.bottom())

    def _fold(self, rect, placed):
        """Lay the items out in `rect` (only where `placed`); the height that takes."""
        margins = self.contentsMargins()
        inside = rect.marginsRemoved(margins)
        bottom = self._place(inside, placed)
        return bottom - rect.y() + margins.bottom()


class FlowRow(_Folding):
    """Widgets side by side from the left, going on in the next line where the width is used up, as words do."""

    def addStretch(self, _stretch=0):
        """Nothing to do: its widgets are at the left as they are. So it stands in for a QHBoxLayout."""

    def sizeHint(self):
        hints = [item.sizeHint() for item in self._shown()]
        across = sum(hint.width() for hint in hints) + self.spacing() * max(len(hints) - 1, 0)
        return self._with_margins(across, max((hint.height() for hint in hints), default=0))

    def _place(self, inside, placed):
        lines, line, used = [], [], 0
        for item in self._shown():
            wide = max(min(item.sizeHint().width(), inside.width()), item.minimumSize().width())
            if line and used + self.spacing() + wide > inside.width():
                lines.append((line, used))
                line, used = [], 0
            used += wide + (self.spacing() if line else 0)
            line.append((item, wide))
        if line:
            lines.append((line, used))
        y = inside.y()
        for number, (line, used) in enumerate(lines):
            y += self.below if number else 0
            tall = max(item.sizeHint().height() for item, _wide in line)
            if placed:
                x, left = inside.x(), max(inside.width() - used, 0)
                for item, wide in line:
                    widget = item.widget()
                    if widget is not None and widget.sizePolicy().horizontalPolicy() == QSizePolicy.Expanding:
                        more = min(left, max(SLIDER_MOST - wide, 0))
                        wide, left = wide + more, left - more
                    item.setGeometry(QRect(QPoint(x, y), QSize(wide, tall)))
                    x += wide + self.spacing()
            y += tall
        return y


class FlowGrid(_Folding):
    """Widgets in columns, `most` of them side by side and fewer where they do not fit, each as wide as its widest
    widget; `fill`: all of one width, together as wide as there is room."""

    def __init__(self, most, parent=None, spacing=14, below=6, fill=False):
        super().__init__(parent, spacing, below)
        self.most, self.fill = most, fill

    def _columns(self, count):
        """How wide each of `count` columns is, without the room beside them."""
        hints = [item.sizeHint().width() for item in self._shown()]
        widths = [max(hints[column::count], default=0) for column in range(count)]
        return [max(widths, default=0)] * count if self.fill else widths

    def _height(self, count):
        shown = self._shown()
        lines = -(-len(shown) // count)
        tall = max((item.sizeHint().height() for item in shown), default=0)
        return tall, lines * tall + max(lines - 1, 0) * self.below

    def sizeHint(self):
        widths = self._columns(self.most)
        return self._with_margins(sum(widths) + self.spacing() * (self.most - 1), self._height(self.most)[1])

    def _place(self, inside, placed):
        shown = self._shown()
        if not shown:
            return inside.y()
        for count in range(self.most, 0, -1):
            widths = self._columns(count)
            if sum(widths) + self.spacing() * (count - 1) <= inside.width():
                break
        else:
            widths = [min(widths[0], inside.width())]  # one column, narrower than it would be
        if self.fill:
            widths = [(inside.width() - self.spacing() * (count - 1)) // count] * count
        tall, whole = self._height(count)
        if placed:
            for index, item in enumerate(shown):
                line, column = divmod(index, count)
                x = inside.x() + sum(widths[:column]) + column * self.spacing()
                item.setGeometry(QRect(x, inside.y() + line * (tall + self.below), widths[column], tall))
        return inside.y() + whole
