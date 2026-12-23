"""The dropdowns of TurboHUD's window: their open list in the theme's look, as wide as its longest line."""

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import QComboBox, QStyledItemDelegate

LIST_ROOM = 6  # pixels over the longest line: the list's border, and a little air
MOST_LINES = 20  # shown before the list scrolls
SEPARATOR_TALL = 9


def is_separator(index):
    return index.data(Qt.AccessibleDescriptionRole) == 'separator'  # as Qt marks QComboBox.insertSeparator's


class _Lines(QStyledItemDelegate):
    """The list's lines by the style sheet's ::item, which a QComboBox's usual delegate does not follow; and its
    separators, which this one does not know."""

    def sizeHint(self, option, index):
        return QSize(0, SEPARATOR_TALL) if is_separator(index) else super().sizeHint(option, index)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if not option.icon.isNull():  # a colour sample: its own colours on the line picked too, not tinted
            icon = QIcon()
            pixmap = option.icon.pixmap(option.decorationSize)
            for mode in (QIcon.Normal, QIcon.Selected):
                icon.addPixmap(pixmap, mode)
            option.icon = icon

    def paint(self, painter, option, index):
        if not is_separator(index):
            super().paint(painter, option, index)
            return
        colour = QColor(option.palette.text().color())
        colour.setAlpha(70)
        middle = option.rect.center().y()
        painter.fillRect(option.rect.left() + 8, middle, option.rect.width() - 16, 1, colour)


class Dropdown(QComboBox):
    """A QComboBox whose list opens under it (window.menu_sheet: combobox-popup), never narrower than the box or than
    what it lists. The Mac's own list ignored the theme, lay over the box and cut Broadcast Pro off (reported by the
    user on 2026-12-23)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setItemDelegate(_Lines(self))
        self.setMaxVisibleItems(MOST_LINES)

    def showPopup(self):
        view = self.view()
        view.setTextElideMode(Qt.ElideNone)
        bar = view.verticalScrollBar().sizeHint().width() if self.count() > self.maxVisibleItems() else 0
        view.setMinimumWidth(max(self.width(), view.sizeHintForColumn(0) + bar + LIST_ROOM))
        super().showPopup()
        self._beside_the_box(view.window())

    def _beside_the_box(self, shown):
        """Move the open list off its box, which the Mac lays it over: under it, or above it with more room there."""
        top = self.mapToGlobal(QPoint(0, 0)).y()
        bottom = top + self.height()
        if shown.y() >= bottom - 2 or shown.y() + shown.height() <= top + 2:
            return
        screen = self.screen().availableGeometry()
        if bottom + shown.height() <= screen.y() + screen.height():
            shown.move(shown.x(), bottom)
        elif top - shown.height() >= screen.y():
            shown.move(shown.x(), top - shown.height())
