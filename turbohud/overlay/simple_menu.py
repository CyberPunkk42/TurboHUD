"""The Simple menu: move mode's window with only the sections' switches, the look and the size, on one page (asked for by the
user on 2026-12-27, the list of the two samples). What it lists and where sections go: turbohud.core.simple; the window
round it, with Undo, Quit and Lock HUD, is the panel's (overlay.window.MovePanel)."""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from turbohud.core.simple import EVENT_OF, KINDS, LARGER, SMALLER, listed
from turbohud.core.styles import STYLES

PICTURES = Path(__file__).resolve().parents[2] / 'assets' / 'preview'  # look-<style>.png: a race in each look
PICTURE_SIZE = 126, 71
SIDE_WIDTH = 304  # the column with the look and the size
NAME_WIDTH = 236  # a section's name and its few words
LIST_COLUMNS = 2
EVENTS_NOTE = 'Sections for one kind of event show only in it. Here you see one event at a time: click a name to see it.'
MOVE_NOTE = 'Drag a section on the screen to move it.'
SETUP, SETUP_TIP = 'Setup…', 'The questions of the first start again: they make your layouts anew'
TUTORIAL, TUTORIAL_TIP = 'Tutorial', 'Three short steps on how to use this menu'
KIND_WORDS = {'race': 'in races', 'watch': 'while watching', 'arena': 'in arena events'}
NO_LAYOUT_TIP = 'No layout for this yet: choose one on the Layouts page (All options)'


class SimpleMenu(QWidget):
    """The page. It keeps no state of the HUD: the app says what is on (show_layout), and hears what is clicked."""

    wanted_changed = Signal(str, bool)  # a section's switch
    picked = Signal(str)  # a section's name clicked: framed on the screen
    kind_picked = Signal(str)  # Races, Watching or Arena events (core.simple.KINDS)
    look_picked = Signal(str)  # a HUD style's name
    size_step = Signal(float)  # every section this many times as large
    setup_requested = Signal()  # the first start's questions again (overlay.setup_page)
    tour_requested = Signal()  # the tutorial again

    def __init__(self, sections):
        super().__init__()
        self.labels = {section.name: section.label for section in sections}
        self.tips = {section.name: section.tip for section in sections}
        self.kind = 'race'
        self.event_shown = (
            ''  # the kind of arena event whose sections show in move mode (core.simple.EVENT_OF)
        )
        self.shown = set()  # the sections on
        self.switches = {}  # section name -> its switch, of those listed now
        self.names = {}  # section name -> its name in the list
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 18, 24, 14)
        row.setSpacing(22)
        left = QVBoxLayout()
        left.setSpacing(10)
        left.addLayout(self._kinds())
        self.rows = QWidget()
        self.grid = QGridLayout(self.rows)
        self.grid.setContentsMargins(0, 0, 8, 0)
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(0)
        self.area = QScrollArea()
        self.area.setWidget(self.rows)
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.area.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }')
        self.area.viewport().setAutoFillBackground(False)
        left.addWidget(self.area, 1)
        self.note = QLabel()
        self.note.setProperty('menu_role', 'status')
        self.note.setWordWrap(True)
        left.addWidget(self.note)
        row.addLayout(left, 1)
        row.addWidget(self._side())
        self._fill()
        self.say('')

    def _kinds(self):
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(QLabel('Show in'))
        self.kinds = {}
        self.kind_group = QButtonGroup(self)
        for key, text, _mode in KINDS:
            button = QPushButton(text)
            button.setCheckable(True)
            button.setMinimumHeight(34)
            button.clicked.connect(lambda _checked=False, k=key: self.kind_picked.emit(k))
            self.kind_group.addButton(button)
            self.kinds[key] = button
            row.addWidget(button)
        row.addStretch()
        return row

    def _side(self):
        side = QFrame()
        side.setObjectName('section_card')
        side.setFixedWidth(SIDE_WIDTH)
        column = QVBoxLayout(side)
        column.setContentsMargins(16, 14, 16, 14)
        column.setSpacing(8)
        self.look_heading = self._heading('')
        column.addWidget(self.look_heading)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.looks = {}
        self.look_group = QButtonGroup(self)
        for at, (name, style) in enumerate(STYLES.items()):
            button = QToolButton()
            button.setText(style.label)
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setIcon(QIcon(str(PICTURES / f'look-{name}.png')))
            button.setIconSize(QSize(*PICTURE_SIZE))
            button.setCheckable(True)
            button.setProperty('menu_role', 'look')
            button.clicked.connect(lambda _checked=False, n=name: self.look_picked.emit(n))
            self.look_group.addButton(button)
            self.looks[name] = button
            grid.addWidget(button, at // 2, at % 2)
        column.addLayout(grid)
        self.size_heading = self._heading('')
        column.addWidget(self.size_heading)
        sizes = QHBoxLayout()
        sizes.setSpacing(8)
        self.sizes = {}
        for text, step, tip in (
            ('Smaller', SMALLER, 'Every section a little smaller'),
            ('Larger', LARGER, 'Every section a little larger, as far as they all have room'),
        ):
            button = QPushButton(text)
            button.setMinimumHeight(34)
            button.setToolTip(tip)
            button.clicked.connect(lambda _checked=False, s=step: self.size_step.emit(s))
            sizes.addWidget(button)
            self.sizes[text] = button
        column.addLayout(sizes)
        column.addStretch()
        again = QHBoxLayout()
        again.setSpacing(8)
        self.again = {}
        for text, tip, signal in (
            (SETUP, SETUP_TIP, self.setup_requested),
            (TUTORIAL, TUTORIAL_TIP, self.tour_requested),
        ):
            button = QPushButton(text)
            button.setProperty('menu_role', 'ghost')
            button.setToolTip(tip)
            button.clicked.connect(signal)
            again.addWidget(button)
            self.again[text] = button
        column.addLayout(again)
        hint = QLabel(MOVE_NOTE)
        hint.setProperty('menu_role', 'muted')
        hint.setWordWrap(True)
        column.addWidget(hint)
        return side

    @staticmethod
    def _heading(text):
        label = QLabel(text)
        label.setProperty('menu_role', 'heading')
        return label

    def _fill(self):
        """The list for the kind of event picked, and what is on in its layout."""
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        self.switches, self.names = {}, {}
        rows = listed(self.kind, self.shown, tuple(self.labels))
        for at, (name, words) in enumerate(rows):
            row, column = at // LIST_COLUMNS, at % LIST_COLUMNS * 2
            switch = QCheckBox()
            switch.setProperty('menu_role', 'switch')
            switch.setAccessibleName(f'Show {self.labels[name]}')
            switch.setToolTip(self.tips[name])
            switch.setChecked(name in self.shown)
            switch.toggled.connect(lambda on, n=name: self._switched(n, on))
            entry = QWidget()
            entry.setMinimumWidth(NAME_WIDTH)
            lines = QVBoxLayout(entry)
            lines.setContentsMargins(0, 3, 0, 3)
            lines.setSpacing(0)
            button = QPushButton(self.labels[name])
            button.setProperty('menu_role', 'simple_row')
            button.setToolTip(self.tips[name])
            button.clicked.connect(lambda _checked=False, n=name: self._picked(n))
            lines.addWidget(button)
            if words:
                about = QLabel(words)
                about.setProperty('menu_role', 'muted')
                lines.addWidget(about)
            self.grid.addWidget(switch, row, column)
            self.grid.addWidget(entry, row, column + 1)
            switch.show()  # now: a layout leaves out what is not shown yet, and the window was fitted to an empty list
            entry.show()
            self.switches[name], self.names[name] = switch, button
        for row in range(self.grid.rowCount()):
            self.grid.setRowStretch(row, 0)
        self.grid.setRowStretch((len(rows) + LIST_COLUMNS - 1) // LIST_COLUMNS, 1)
        self.kinds[self.kind].setChecked(True)
        words = KIND_WORDS[self.kind]
        self.look_heading.setText(f'Look {words}')
        self.size_heading.setText(f'Size {words}')

    def _show_event(self, name):
        if name in EVENT_OF:
            self.event_shown = EVENT_OF[name]

    def _switched(self, name, on):
        if on:
            self._show_event(name)
        self.wanted_changed.emit(name, on)

    def _picked(self, name):
        self._show_event(name)
        self.picked.emit(name)

    def say(self, text):
        """A line under the list on what could not be done; '' for the usual one."""
        self.note.setProperty('menu_role', 'status' if text else 'muted')
        self.note.style().unpolish(self.note)
        self.note.style().polish(self.note)
        self.note.setText(text or (EVENTS_NOTE if self.kind == 'arena' else ''))

    def show_layout(self, kind, event=''):
        """The list for `kind`, after another layout is loaded or move mode opens; of an arena layout the sections of
        `event` (its heading in EVENT_OF) show, else of the first one that has any on."""
        self.kind = kind
        self._fill()
        on = [EVENT_OF[name] for name in self.switches if name in self.shown and name in EVENT_OF]
        self.event_shown = event or (on[0] if on else next(iter(EVENT_OF.values())))
        self.say('')

    def set_kinds(self, available):
        """Races, Watching and Arena events work where one has a layout to show."""
        for key, button in self.kinds.items():
            button.setEnabled(key in available)
            button.setToolTip('' if key in available else NO_LAYOUT_TIP)

    def set_wanted(self, name, wanted):
        """Show whether a section is on, saying nothing back; one not listed yet joins the list."""
        (self.shown.add if wanted else self.shown.discard)(name)
        switch = self.switches.get(name)
        if switch is not None:
            switch.blockSignals(True)
            switch.setChecked(wanted)
            switch.blockSignals(False)
        elif wanted and name in dict(listed(self.kind, self.shown, tuple(self.labels))):
            self._fill()

    def set_look(self, name):
        if name in self.looks:
            self.looks[name].setChecked(True)

    def wanted_size(self):
        """(width, height) that shows the whole list without scrolling."""
        self.grid.invalidate()
        around = self.layout().contentsMargins()
        inner = self.rows.sizeHint()
        width = around.left() + around.right() + self.layout().spacing() + SIDE_WIDTH + inner.width() + 20
        listing = self.area.sizeHint().height()
        height = self.sizeHint().height() - listing + inner.height()
        return width, height
