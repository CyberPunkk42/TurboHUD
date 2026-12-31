"""Move mode's small bar beside the section selected (asked for by the user on 2026-12-30: a section changed where it is,
without looking for it in the menu): Smaller and Larger, centred across or down the screen (2026-12-31), its look, Hide (then Show), and More for its options in the full menu. A
window of its own, of either menu; what its buttons do is the app's."""

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QWidget

from turbohud.core.hud import has_style
from turbohud.core.simple import LARGER, SMALLER
from turbohud.overlay.dropdown import Dropdown
from turbohud.overlay.window import fill_styles, free_hidden, menu_sheet, window_flags

HIDE, SHOW, MORE = 'Hide', 'Show', 'More…'
HIDE_TIP = 'Turn this section off; Show, here, brings it back'
SHOW_TIP = 'Turn this section on again'
BUTTONS = (  # text, tooltip, its menu_role
    ('−', 'This section a little smaller', 'symbol'),
    ('+', 'This section a little larger', 'symbol'),
)
CENTRES = (  # text, tooltip, across, down; as on the section's card in the full menu
    ('↔', 'Centre this section across the screen', True, False),
    ('↕', 'Centre this section down the screen', False, True),
)
SYMBOL_WIDTH = 32


class SectionBar(QWidget):
    """It keeps no state of the HUD: the app says which section it is for and where it goes (show_for, step)."""

    size_step = Signal(str, float)  # section name, this many times as large
    centre_wanted = Signal(str, bool, bool)  # section name, across, down
    style_picked = Signal(str, object)  # section name, the style's name, None for the global one
    wanted_picked = Signal(str, bool)  # section name, on or off
    more_wanted = Signal(str)
    left = Signal()  # ×: no section selected any more

    on_canvas = False  # a window of its own, also where the sections share one (the Mac)
    float_at_open = True  # Hyprland floats it as it opens, at its size (overlay.linux.FloatAtOpen)

    def __init__(self, native, theme):
        super().__init__(None, window_flags())
        self.native = native
        self.name = None  # the section it is for
        self.wanted = True  # that section is on
        self.setWindowTitle('TurboHUD - Section bar')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 6, 6, 6)
        row.setSpacing(6)
        self.title = QLabel()
        self.title.setProperty('menu_role', 'title')
        row.addWidget(self.title)
        self.sizes = {}
        for (text, tip, role), step in zip(BUTTONS, (SMALLER, LARGER)):
            button = self._button(text, tip, role)
            button.setFixedWidth(SYMBOL_WIDTH)
            button.clicked.connect(lambda _checked=False, by=step: self.size_step.emit(self.name, by))
            row.addWidget(button)
            self.sizes[step] = button
        self.centres = []
        for text, tip, across, down in CENTRES:
            button = self._button(text, tip, 'symbol')
            button.setFixedWidth(SYMBOL_WIDTH)
            button.clicked.connect(
                lambda _checked=False, a=across, d=down: self.centre_wanted.emit(self.name, a, d)
            )
            row.addWidget(button)
            self.centres.append(button)
        self.style_box = Dropdown()
        fill_styles(self.style_box, True)
        self.style_box.setToolTip('The look of this section alone; Global: as all the others')
        self.style_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.style_box.activated.connect(
            lambda index: self.style_picked.emit(self.name, self.style_box.itemData(index) or None)
        )
        row.addWidget(self.style_box)
        self.hide_button = self._button(HIDE, HIDE_TIP)
        self.hide_button.clicked.connect(lambda: self.wanted_picked.emit(self.name, not self.wanted))
        row.addWidget(self.hide_button)
        self.more = self._button(MORE, 'Every option of this section, in the full menu')
        self.more.clicked.connect(lambda: self.more_wanted.emit(self.name))
        row.addWidget(self.more)
        self.close_button = self._button('×', 'Close this bar: click a section to open it again', 'symbol')
        self.close_button.setFixedWidth(SYMBOL_WIDTH)
        self.close_button.clicked.connect(self.left)
        row.addWidget(self.close_button)
        self.set_theme(theme)

    @staticmethod
    def _button(text, tip, role=None):
        button = QPushButton(text)
        button.setToolTip(tip)
        button.setFocusPolicy(Qt.NoFocus)  # the arrow keys go on nudging the section
        if role is not None:
            button.setProperty('menu_role', role)
        return button

    def set_theme(self, theme):
        """The menu's colours (core.menu_themes)."""
        self.theme = theme
        self.setStyleSheet(menu_sheet(theme))
        self._keep_hide_width()
        self.update()

    def _keep_hide_width(self):
        """As wide with either word: the buttons beside it stay where they are as it changes."""
        button, now = self.hide_button, self.hide_button.text()
        button.setMinimumWidth(0)
        button.ensurePolished()
        widths = []
        for text in (HIDE, SHOW):
            button.setText(text)
            widths.append(button.sizeHint().width())
        button.setText(now)
        button.setMinimumWidth(max(widths))

    def show_for(self, section, style, wanted=True):
        """For `section` (hud.Section), in its own `style` (None: the global one), on or off (`wanted`); says nothing back."""
        if section.name != self.name:
            self.name = section.name
            self.title.setText(section.label)
            self.style_box.setVisible(has_style(section))
        index = self.style_box.findData(style or '')
        if index >= 0 and index != self.style_box.currentIndex():
            self.style_box.setCurrentIndex(index)  # `activated` is only the player's
        if wanted != self.wanted:
            self.wanted = wanted
            self.hide_button.setText(HIDE if wanted else SHOW)
            self.hide_button.setToolTip(HIDE_TIP if wanted else SHOW_TIP)
            for widget in (*self.sizes.values(), *self.centres, self.style_box):
                widget.setEnabled(wanted)  # nothing to see them on while it is off

    def wanted_size(self):
        """(width, height) it needs for the section it is for."""
        self.ensurePolished()
        self.layout().activate()
        return self.sizeHint().toTuple()

    def in_use(self):
        """The pointer on it, or its list of styles open: it stays where it is, not to slip away from under a click."""
        return self.isVisible() and (
            self.geometry().contains(self.cursor().pos()) or self.style_box.view().isVisible()
        )

    def step(self, place):
        """At `place` (x, y, width, height), or gone (None)."""
        if place is None:
            if self.isVisible():
                self.hide()
                free_hidden(self, self.native)
            return
        if not self.isVisible():
            self.setGeometry(*place)
            self.show()
            self.native.raise_window(self)
            self._to_front()
            return
        if self.geometry().getRect() == tuple(place):
            return
        self.resize(*place[2:])
        move = getattr(self.native, 'move_window', None)
        if move is not None:
            move(self, place, False)
        else:
            self.setGeometry(*place)
        self._to_front()

    def _to_front(self):
        """Never behind a section it reaches over (reported by the user on 2026-12-30: More… and × under the Track map)."""
        to_front = getattr(self.native, 'to_front', None)
        if to_front is not None:
            to_front(self)
        else:
            self.raise_()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(*self.theme.main), 1))
        painter.setBrush(QColor(*self.theme.ground))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
        painter.end()
