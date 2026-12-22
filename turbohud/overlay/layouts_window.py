"""The layouts window, opened from the move-mode panel: the presets, each with a name, which
preset loads by itself as an event of each mode begins, layout files and the design screen.

Asked for by players on 2026-11-15: five presets that can be named (for recordings, practice,
qualifying, racing ...), loaded by themselves by the kind of event (ten since 2026-12-22, and a card per kind of event,
with a list for its driving and its watching layout: the user's choice of the samples); and the user: the presets and
the design screen in a window of their own, so the panel is not crowded. Like the settings window,
choices are buttons rather than drop-downs where it can be (a drop-down's list is one more window,
which a tiling desktop could place anywhere); only Design for keeps its list of sizes. In TurboHUD's window
the monitor, the layout files and the design screen are a page of their own, Screen, since 2026-12-22 (the user: they
drowned below the presets and the cards).
"""

import logging

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from turbohud.core.presets import SCREENS
from turbohud.core.settings import (
    ARENA_MODES,
    PRESET_NAME_MOST,
    PRESETS,
    RACING_MODES,
    WATCHING,
    preset_label,
    preset_name,
)
from turbohud.overlay import HOTKEY_PRESETS
from turbohud.overlay.settings_window import HEADING, READS_BUTTON

log = logging.getLogger(__name__)

WORD_BUTTON = 54  # as the panel's word buttons (window.PANEL_WORD_BUTTON)
NAME_WIDTH = 230  # the name boxes: PRESET_NAME_MOST letters
OFF = 0  # a mode's choice when no preset loads for it
# The line below the presets that says what was just done (asked for by the user on 2026-11-17):
# shown this long, in this neon electric blue (the user's choice), bright on the window's dark blue.
STATUS_SHOWN_MS = 3000
STATUS_COLOUR = '#1fd5ff'
# What each mode covers, for its tooltip.
MODE_TIPS = {
    'race': 'A race: laps of a circuit, or from A to B',
    'teamrace': "A race with teams set in TSU (not by the drivers' tags)",
    'hotlapping': 'A hotlapping event, as qualifying is run',
    'ctf': "A battle in which the teams capture each other's flags",
    'infiltration': "A battle in which the teams get into each other's base",
    'deathmatch': 'A battle every driver for themselves',
    'teamdeathmatch': 'A battle of teams, without flags',
    'sumo': 'Push the others out of the arena',
    'tag': 'Tag: who is it, and passing it on',
    'hill': 'King of the hill: hold the hill',
    'soccer': 'Soccer: goals with a ball',
    'collector': 'Collect the coins',
    'arena': 'An arena event TurboHUD cannot tell apart yet',
}
SAME_AS_DRIVING = 'Same as driving'  # a Watching list's first choice: the Driving layout
MODE_CARDS_A_LINE = 2  # kinds of event side by side, so the page grows no wider
CARD_EDGE = '#3a4150'


SCREEN_PAGE = (
    'Screen'  # the page of TurboHUD's window with the three below (the user's name for it, 2026-12-22)
)
MONITOR_TITLE = 'Monitor'  # shown only with the monitors' buttons (set_screens)
FILES_TITLE = 'Layout files'
DESIGN_TITLE = 'Design for another screen'
DESIGN_LOAD = 'Load design…'
SCREEN_LABEL = 'Show the HUD on:'
SCREENS_A_LINE = 3  # monitor buttons side by side, so the page grows no wider


class LayoutsWindow(QWidget):
    """Presets 1 to 10 with a name, Save, Load and Delete each; per kind of event the presets that
    load as one begins, to drive it (or Off) and to watch it (or the same); Load screen default, Export and Import; the design
    screen. The move-mode panel passes its signals on to the app."""

    preset_save_requested = Signal(int)  # the preset's number
    preset_load_requested = Signal(int)
    preset_delete_requested = Signal(int)
    preset_renamed = Signal(int, str)  # the preset's number, its name ('' for none)
    auto_preset_changed = Signal(
        str, int
    )  # an event mode (EVENT_MODES, or with WATCHING), the preset (OFF: none)
    screen_default_requested = Signal()
    screen_chosen = Signal(int)  # a monitor to move the HUD to: its place in set_screens' list
    export_requested = Signal()
    import_requested = Signal()
    design_requested = Signal(int, int)  # width, height
    design_save_requested = Signal()
    design_load_requested = Signal()  # a layout file into the frame (asked for by the user on 2026-12-11)
    design_cancel_requested = Signal()

    focusable = True  # it takes clicks and typed names

    def __init__(self, native, flags, shortcuts, saved_presets=(), names=None, auto_presets=None):
        super().__init__(None, flags)
        self.native = native
        self.shortcuts = shortcuts
        self.saved = set(saved_presets)
        self.names = dict(names or {})
        self.setWindowTitle('TurboHUD - Layouts')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setStyleSheet('QLabel { color: white; }')
        self.embedded = False  # a page of TurboHUD's window (embed), not a window of its own
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(6)
        self.title = QLabel('<b>TurboHUD - Layouts</b>')
        outer.addWidget(self.title)

        outer.addWidget(self._heading('Presets'))
        # The preset in use, as move mode's panel shows it (asked for by the user on 2026-11-21):
        # set_current_preset.
        self.current = QLabel('Preset: none')
        self.current.setStyleSheet(f'color: {STATUS_COLOUR}; font-weight: bold;')
        self.current.setToolTip(
            'The preset the layout is in now; (changed): moved on from the one loaded or saved last'
        )
        outer.addWidget(self.current)
        grid = QGridLayout()
        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(3)
        self.name_boxes, self.preset_saves, self.preset_loads, self.preset_deletes = {}, {}, {}, {}
        for line, number in enumerate(PRESETS):
            grid.addWidget(QLabel(f'<b>{number}</b>'), line, 0, Qt.AlignRight)
            name = QLineEdit(self.names.get(number, ''))
            name.setMaxLength(PRESET_NAME_MOST)
            name.setPlaceholderText('Name')
            name.setFixedWidth(NAME_WIDTH)
            name.setToolTip(f'A name for preset {number}, such as Race or Recordings')
            name.editingFinished.connect(lambda n=number: self._renamed(n))
            # Enter ends the typing: the box lets go of the keyboard, so its cursor goes (2026-11-17).
            name.returnPressed.connect(name.clearFocus)
            grid.addWidget(name, line, 1)
            self.name_boxes[number] = name
            for column, (text, store, signal) in enumerate(
                (
                    ('Save', self.preset_saves, self.preset_save_requested),
                    ('Load', self.preset_loads, self.preset_load_requested),
                    ('Delete', self.preset_deletes, self.preset_delete_requested),
                ),
                start=2,
            ):
                button = QPushButton(text)
                button.setMinimumWidth(WORD_BUTTON)
                button.clicked.connect(lambda _checked=False, n=number, s=signal: s.emit(n))
                grid.addWidget(button, line, column)
                store[number] = button
            self.preset_deletes[number].setAccessibleName(f'Delete preset {number}')
        grid.setColumnStretch(5, 1)
        outer.addLayout(grid)
        # What was just done to a preset ("Preset 2 saved"), for a few seconds; the line keeps its
        # height while empty, so the window does not change size.
        self.status = QLabel('')
        self.status.setStyleSheet(f'color: {STATUS_COLOUR};')
        self.status.setMinimumHeight(self.status.fontMetrics().height())
        outer.addWidget(self.status)
        self.status_timer = QTimer(self)
        self.status_timer.setSingleShot(True)
        self.status_timer.timeout.connect(lambda: self.status.setText(''))

        outer.addWidget(self._heading('Load by itself'))
        about = QLabel('As an event begins, the preset chosen for its kind')
        about.setWordWrap(True)
        outer.addWidget(about)
        # A card per kind of event, two a line (the user's choice of the samples on 2026-12-22: CTF loads CTF, Team
        # deathmatch loads Team deathmatch; a recording is no kind of its own).
        self.mode_boxes = {}  # an auto_presets key (a mode, or one with WATCHING) -> its list
        chosen = dict(auto_presets or {})
        for title, modes in (('Racing', RACING_MODES), ('Teams & arena', ARENA_MODES)):
            group = QLabel(f'<b>{title}</b>')
            group.setStyleSheet(f'color: {STATUS_COLOUR}; padding-top: 4px;')
            outer.addWidget(group)
            cards = QGridLayout()
            cards.setHorizontalSpacing(8)
            cards.setVerticalSpacing(8)
            for index, (mode, text) in enumerate(modes):
                cards.addWidget(
                    self._mode_card(mode, text, chosen), index // MODE_CARDS_A_LINE, index % MODE_CARDS_A_LINE
                )
            outer.addLayout(cards)

        # The monitor, the layout files and Design in a widget of their own, which embed hands on as a page.
        self.screen_page = QWidget()
        screen = QVBoxLayout(self.screen_page)
        screen.setContentsMargins(0, 0, 0, 0)
        screen.setSpacing(6)
        outer.addWidget(self.screen_page)
        self.monitor_heading = self._heading(MONITOR_TITLE)
        self.monitor_heading.hide()
        screen.addWidget(self.monitor_heading)
        # Which monitor the HUD is on (a player's HUD came up on the one they do not play on, 2026-12-20): a button
        # for each, only where there is more than one (set_screens).
        self.screen_row = QWidget()
        self.screen_grid = QGridLayout(self.screen_row)
        self.screen_grid.setContentsMargins(0, 0, 0, 0)
        self.screen_grid.setHorizontalSpacing(4)
        self.screen_grid.setVerticalSpacing(3)
        self.screen_grid.addWidget(QLabel(SCREEN_LABEL), 0, 0)
        self.screen_grid.setColumnStretch(SCREENS_A_LINE + 1, 1)
        self.screen_group = QButtonGroup(self)
        self.screen_group.idClicked.connect(self.screen_chosen)
        self.screen_buttons = []
        self.screen_row.hide()
        screen.addWidget(self.screen_row)
        screen.addWidget(self._heading(FILES_TITLE))
        files = QHBoxLayout()
        self.layout_buttons = {}
        for text, tip, signal in (
            (
                'Load screen default',
                (
                    "The layout TurboHUD comes with for this screen's size (fitted where none is made for it);"
                    ' one step for Undo'
                ),
                self.screen_default_requested,
            ),
            ('Export…', 'Save the layout to a file, to share it or keep it', self.export_requested),
            (
                'Import…',
                'Load a layout from a file, fitted to this screen if made for another; one step for Undo',
                self.import_requested,
            ),
        ):
            button = QPushButton(text)
            button.setMinimumWidth(WORD_BUTTON)
            button.setToolTip(tip)
            button.clicked.connect(signal)
            files.addWidget(button)
            self.layout_buttons[text] = button
        files.addStretch()
        screen.addLayout(files)
        screen.addWidget(self._heading(DESIGN_TITLE))

        designing = QHBoxLayout()
        designing.addWidget(QLabel('Design for:'))
        self.design_size = QComboBox()
        # As wide as its longest size, "(this screen)" included (set_own_screen).
        self.design_size.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for width, height in SCREENS:
            self.design_size.addItem(f'{width}x{height}', (width, height))
        self.design_size.setToolTip('A screen size to make the layout for, shown to scale on this screen')
        designing.addWidget(self.design_size)
        self.design = QPushButton('Design')
        self.design.setToolTip('Show that screen size as a frame here, its layout inside to arrange')
        self.design.clicked.connect(lambda: self.design_requested.emit(*self.design_size.currentData()))
        self.design_save = QPushButton('Save design…')
        self.design_save.setToolTip(
            'Save the layout in the frame, at full size, as a file for that screen size'
        )
        self.design_save.clicked.connect(self.design_save_requested)
        # A design saved before, to go on with it: only here, never Import (which is for one's own screen), so each
        # button keeps one meaning.
        self.design_load = QPushButton(DESIGN_LOAD)
        self.design_load.setToolTip(
            'Load a layout file into the frame, fitted to that screen size if made for another, to go on with it;'
            ' one step for Undo'
        )
        self.design_load.clicked.connect(self.design_load_requested)
        self.design_cancel = QPushButton('Cancel')
        self.design_cancel.setToolTip('Leave the design screen; your own layout comes back')
        self.design_cancel.clicked.connect(self.design_cancel_requested)
        for button in (self.design, self.design_load, self.design_save, self.design_cancel):
            button.setMinimumWidth(WORD_BUTTON)
            designing.addWidget(button)
        designing.addStretch()
        screen.addLayout(designing)

        row = QHBoxLayout()
        row.addStretch()
        self.close_button = QPushButton('Close')
        self.close_button.clicked.connect(self.hide)
        row.addWidget(self.close_button)
        outer.addLayout(row)
        self.set_designing(False)
        self._show_presets()
        self.set_current_preset('Preset: none')
        self.adjustSize()

    def _mode_card(self, mode, text, chosen):
        """A kind of event's card: its name, and a list of the presets for Driving and one for Watching it."""
        card = QFrame()
        card.setObjectName('modeCard')
        card.setStyleSheet(f'QFrame#modeCard {{ border: 1px solid {CARD_EDGE}; border-radius: 6px; }}')
        card.setToolTip(MODE_TIPS[mode])
        inside = QGridLayout(card)
        inside.setContentsMargins(10, 8, 10, 8)
        inside.setHorizontalSpacing(6)
        inside.setVerticalSpacing(4)
        inside.addWidget(QLabel(f'<b>{text}</b>'), 0, 0, 1, 2)
        for line, (label, key, none) in enumerate(
            (('Driving', mode, 'Off'), ('Watching', mode + WATCHING, SAME_AS_DRIVING)), start=1
        ):
            inside.addWidget(QLabel(label), line, 0)
            box = QComboBox()
            box.setAccessibleName(f'{text}: {label.lower()} layout')
            box.addItem(none, OFF)
            for number in PRESETS:
                box.addItem(preset_label(number, self.names), number)
            box.setCurrentIndex(max(box.findData(chosen.get(key, OFF)), 0))
            box.activated.connect(
                lambda index, k=key, b=box: self.auto_preset_changed.emit(k, b.itemData(index))
            )
            inside.addWidget(box, line, 1)
            self.mode_boxes[key] = box
        inside.setColumnStretch(1, 1)
        return card

    @staticmethod
    def _heading(text):
        label = QLabel(f'<small><b>{text.upper()}</b></small>')
        label.setStyleSheet(f'color: {HEADING}; padding-top: 6px;')
        return label

    def _renamed(self, number):
        box = self.name_boxes[number]
        name = preset_name(box.text())
        if box.text() != name:
            box.setText(name)
        if self.names.get(number, '') == name:
            return
        self.names = {n: kept for n, kept in self.names.items() if n != number}
        if name:
            self.names[number] = name
        self._show_presets()
        self.preset_renamed.emit(number, name)
        self.show_status(f'Preset {number} named {name}' if name else f'Preset {number}: name removed')

    def show_status(self, text):
        """`text` below the presets, with a tick, for STATUS_SHOWN_MS."""
        self.status.setText(f'\u2713 {text}')
        self.status_timer.start(STATUS_SHOWN_MS)

    def _show_presets(self):
        """Load and Delete only for a saved preset; the tooltips with each preset's name."""
        for number in PRESETS:
            called = preset_label(number, self.names)
            saved = number in self.saved
            self.preset_saves[number].setToolTip(
                f'Keep the layout as it is now in preset {called}, replacing what was there'
            )
            load = self.preset_loads[number]
            load.setEnabled(saved)
            load.setToolTip(
                f'Put the sections as preset {called} has them'
                + (
                    f', also with Ctrl+Shift+{number}'
                    if self.shortcuts and number in HOTKEY_PRESETS.values()
                    else ''
                )
            )
            self.preset_deletes[number].setEnabled(saved)
            self.preset_deletes[number].setToolTip(f'Delete preset {called}; Undo brings it back')
        for box in self.mode_boxes.values():  # each preset by its name, an empty one said so
            for number in PRESETS:
                at = box.findData(number)
                called = preset_label(number, self.names)
                box.setItemText(at, called if number in self.saved else f'{called} (empty)')

    def set_current_preset(self, text):
        """Show the preset in use, `text` (settings.preset_shown), as move mode's panel does."""
        self.current.setText(text)

    def set_presets_saved(self, numbers):
        self.saved = set(numbers)
        self._show_presets()

    def set_preset_names(self, names):
        """Show the presets' names (set elsewhere), saying nothing back."""
        self.names = dict(names)
        for number, box in self.name_boxes.items():
            if box.text() != self.names.get(number, ''):
                box.setText(self.names.get(number, ''))
        self._show_presets()

    def set_auto_preset(self, mode, number):
        """Show a mode's choice (an auto_presets key; OFF: none, or Same as driving), saying nothing back."""
        box = self.mode_boxes.get(mode)
        if box is not None:
            box.setCurrentIndex(max(box.findData(number), 0))  # setCurrentIndex tells no `activated`

    def set_auto_presets(self, chosen):
        """Show every mode's choice (key -> preset; a key not in it: Off, or Same as driving), saying nothing back."""
        for mode in self.mode_boxes:
            self.set_auto_preset(mode, chosen.get(mode, OFF))

    def set_designing(self, designing):
        """Save design and Cancel only while the design screen shows; meanwhile Load screen default
        and Import... are off (they would put a full-size layout over the design). Export... then
        saves the design (the app does it)."""
        self.design_save.setEnabled(designing)
        self.design_load.setEnabled(designing)
        self.design_cancel.setEnabled(designing)
        for text in ('Load screen default', 'Import…'):
            self.layout_buttons[text].setEnabled(not designing)
        self.screen_row.setEnabled(not designing)

    def set_screens(self, screens):
        """A button for each of the desktop's `screens` ((x, y, width, height), name), in their order; none shown
        where there is only one."""
        for button in self.screen_buttons:
            self.screen_group.removeButton(button)
            button.deleteLater()
        self.screen_buttons = []
        for index, ((_x, _y, width, height), name) in enumerate(screens):
            button = QPushButton(f'{index + 1}: {width}x{height}')
            button.setCheckable(True)
            button.setStyleSheet(READS_BUTTON)
            button.setToolTip(
                f'Move the whole HUD and all presets to this monitor ({name}), fitted to its size; one step for Undo.'
                ' The monitors are numbered from left to right'
            )
            self.screen_group.addButton(button, index)
            self.screen_grid.addWidget(button, index // SCREENS_A_LINE, 1 + index % SCREENS_A_LINE)
            self.screen_buttons.append(button)
        for widget in (self.monitor_heading, self.screen_row):
            widget.setVisible(len(self.screen_buttons) > 1)

    def set_current_screen(self, index):
        """Show which monitor the HUD is on, saying nothing back."""
        self.screen_buttons[index].setChecked(True)  # a button group: the others go off

    def set_own_screen(self, size):
        """The Design for list with this screen's `size` (width, height) chosen, so Design shows
        one's own layout at 100% straight away (asked for by the user on 2026-11-15); a size the
        list lacks is put in it, in order. It is marked "(this screen)"."""
        own = tuple(size)
        sizes = sorted(set(SCREENS) | {own})
        self.design_size.clear()
        for width, height in sizes:
            mark = ' (this screen)' if (width, height) == own else ''
            self.design_size.addItem(f'{width}x{height}{mark}', (width, height))
        self.design_size.setCurrentIndex(sizes.index(own))
        # The list is wider now: the window grows with it, or the buttons beside it were cut off
        # (reported by the user on 2026-11-15).
        self.design_size.updateGeometry()
        for part in (self.screen_page, self):
            part.layout().invalidate()
            part.layout().activate()
        self.resize(self.sizeHint())

    def embed(self):
        """Made a page of TurboHUD's window (window.MovePanel, since 2026-12-08): no title, Close or frame
        of its own; that window shows the preset in use too, so its line here goes. screen_page is taken out,
        for a page of its own there."""
        self.embedded = True
        for widget in (self.title, self.close_button, self.current):
            widget.hide()
        self.layout().removeWidget(self.screen_page)
        self.screen_page.setParent(None)
        for page in (self, self.screen_page):
            page.layout().setContentsMargins(2, 0, 2, 0)
            page.layout().addStretch()  # its rows at the top of the page, the room below them

    def mousePressEvent(self, event):
        # Dragged by its background, out of the way of a section if need be.
        if not self.embedded and event.button() == Qt.LeftButton and self.windowHandle() is not None:
            self.windowHandle().startSystemMove()

    def show_at(self, x, y):
        self.move(x, y)
        self.show()
        log.info('layouts: %s', self.native.raise_window(self))

    def paintEvent(self, _event):
        if self.embedded:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(120, 170, 230), 2))
        painter.setBrush(QColor(15, 30, 55, 235))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        painter.end()
