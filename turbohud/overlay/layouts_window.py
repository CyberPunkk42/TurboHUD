"""The layouts window, opened from the move-mode panel: the event one is in and its layout, which layout loads by itself
for each kind of event, the player's layouts, layout files and the design screen.

Asked for by players on 2026-11-15: presets that can be named (for recordings, practice, qualifying, racing ...), loaded
by themselves by the kind of event, with one for driving it and one for watching it since 2026-12-22. Since 2026-12-23
(the user: more kinds of event than layouts; their choice of the samples) as many as one likes, called layouts here and
presets in the code, each with a key of the player's choice; a kind without one of its own takes its group's. The user:
the presets and the design screen in a window of their own, so the panel is not crowded. In TurboHUD's window the
monitor, the layout files and the design screen are a page of their own, Screen, since 2026-12-22 (the user: they
drowned below the presets).
"""

import logging

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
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
    GROUP_MODE,
    GROUP_NAMES,
    PRESET_KEYS,
    PRESET_NAME_MOST,
    RACING_MODES,
    WATCHING,
    auto_preset_key,
    event_label,
    in_order,
    key_name,
    moved_in_order,
    named_choices,
    own_layout_key,
    preset_label,
    preset_name,
    set_layout_key,
    watched_mode,
    with_key,
)
from turbohud.core.watch_camera import CAMERA_KEYS, NO_CAMERA, key_label
from turbohud.overlay.dropdown import Dropdown
from turbohud.overlay.flow import FlowGrid, FlowRow
from turbohud.overlay.settings_window import (
    BUTTON_CLEAR,
    BUTTON_NONE,
    BUTTON_SET,
    BUTTON_WAITING,
    HEADING,
    READS_BUTTON,
    ControllerSetButton,
)

log = logging.getLogger(__name__)

WORD_BUTTON = 54  # as the panel's word buttons (window.PANEL_WORD_BUTTON)
NAME_WIDTH = 200  # the name boxes: PRESET_NAME_MOST letters
LIST_LEAST = 130  # a list of layouts in a narrow window: a long name ends in dots there
OPEN_SIGNS = {False: '▾', True: '▴'}  # on the button that opens or closes a layout's options there
OFF = 0  # a mode's choice when it has no layout of its own
MOVE_WIDTH = 26  # a layout's two arrows, up and down in the list
AS_USUAL = ''  # a layout's choice of camera when it has none of its own
CAMERA_TEXT = 'As usual'
NO_KEY = -1  # a layout's choice of key when it has none
CHOICE_LETTERS = 14  # the least room in a list of layouts, so three columns fit the page
CHILD_INDENT = 18  # pixels a kind of event stands in under its group's
# The line below the presets that says what was just done (asked for by the user on 2026-11-17):
# shown this long, in this neon electric blue (the user's choice), bright on the window's dark blue.
STATUS_SHOWN_MS = 3000
STATUS_COLOUR = '#1fd5ff'
# What each mode covers, for its tooltip.
MODE_TIPS = {
    'race': 'A race: laps of a circuit',
    'teamrace': "A race with teams set in TSU (not by the drivers' tags)",
    'rally': (
        'A race in which at least half of the drivers wear the clan tag of a rally class (WRC, R5, RX1 ...), from A to B'
        ' or on a stage of several laps. Without the tags, load your rally layout yourself: it stays for the session'
    ),
    'specialevent': 'A race from A to B',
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
    'arena': 'Every arena event without a layout of its own, also one TurboHUD cannot tell apart yet',
}
SAME_AS_DRIVING = 'Same as driving'  # a Watching list's first choice, where its group has no Watching layout
NOT_IN_AN_EVENT = 'You are not in an event'
NEW_LAYOUT = '+ New layout'
CARD_EDGE = '#3a4150'
# The two controller buttons that step through the layouts ticked Reachable: (which, label, tooltip's end).
REACHABLE = 'Reachable'
BUTTONS_TITLE = 'Controller buttons'
BUTTONS_ABOUT = f'They step through the layouts ticked {REACHABLE}, from the last on to the first again.'
LAYOUT_BUTTONS = (
    ('back', 'Previous layout', 'the one above it in the list'),
    ('next', 'Next layout', 'the one below it in the list'),
)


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
    """The event one is in, with a layout of its own at one click; per kind of event the layouts that load as one
    begins, to drive it and to watch it; the player's layouts with a name, a key, Save, Load and Delete each; Load screen
    default, Export and Import; the design screen. The move-mode panel passes its signals on to the app."""

    preset_save_requested = Signal(int)  # the layout's number
    preset_load_requested = Signal(int)
    preset_delete_requested = Signal(int)
    preset_renamed = Signal(int, str)  # the layout's number, its name ('' for none)
    preset_key_changed = Signal(int, int)  # the layout's number, one of PRESET_KEYS (NO_KEY: none)
    preset_camera_changed = Signal(int, str)  # the layout's number, one of CAMERA_KEYS, NO_CAMERA or AS_USUAL
    preset_new_requested = Signal()  # the layout as it is now kept as a new one
    reachable_changed = Signal(int, bool)  # the layout's number, whether the controller buttons reach it
    preset_moved = Signal(int, int)  # the layout's number, one line up (-1) or down (1) in the list
    layout_button_wanted = Signal(
        str, bool
    )  # 'back' or 'next': the next button pressed is it; False: no longer
    layout_button_cleared = Signal(str)
    own_layout_requested = Signal()  # the same, for the kind of event one is in
    auto_preset_changed = Signal(
        str, int
    )  # an event mode (EVENT_MODES, or with WATCHING), the layout's number (OFF: none)
    screen_default_requested = Signal()
    screen_chosen = Signal(int)  # a monitor to move the HUD to: its place in set_screens' list
    export_requested = Signal()
    import_requested = Signal()
    design_requested = Signal(int, int)  # width, height
    design_save_requested = Signal()
    design_load_requested = Signal()  # a layout file into the frame (asked for by the user on 2026-12-11)
    design_cancel_requested = Signal()

    focusable = True  # it takes clicks and typed names

    def __init__(
        self,
        native,
        flags,
        shortcuts,
        saved_presets=(),
        names=None,
        auto_presets=None,
        preset_keys=None,
        reachable=(),
        layout_buttons=None,
        layout_cameras=None,
        preset_order=(),
    ):
        """`layout_cameras`: {layout's number: its camera key}, or None where no key can be pressed (no such column then).
        `layout_buttons`: {'back': its name, 'next': its name} ('' for none), or None where no controller is read:
        then neither they nor the Reachable ticks show."""
        super().__init__(None, flags)
        self.narrow = False  # its tables as blocks, one under the other (set_narrow)
        self.native = native
        self.shortcuts = shortcuts
        self.saved = set(saved_presets)
        self.names = dict(names or {})
        self.chosen = dict(auto_presets or {})  # an auto_presets key -> the layout's number
        self.keys = dict(preset_keys or {})  # a key -> the layout's number
        self.with_cameras = layout_cameras is not None
        self.cameras = dict(layout_cameras or {})
        self.reachable = set(reachable)
        self.order = tuple(preset_order)  # the player's (settings.in_order)
        self.mode = None  # the kind of event one is in (race.event_mode), None: none
        self.in_use = None  # the number of the layout in use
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

        outer.addWidget(self._event_card())
        outer.addWidget(self._heading('Which layout loads'))
        about = QLabel(
            'As an event begins, by itself. An event without a layout of its own uses the one above it.'
        )
        about.setWordWrap(True)
        outer.addWidget(about)
        # One table, a kind of event under its group (the user's choice of the samples, 2026-12-23).
        self.mode_boxes = {}  # an auto_presets key (a mode, or one with WATCHING) -> its list
        self.table = table = QGridLayout()
        self.mode_lines = []  # (its name, its two (word, list) for driving and watching) for each kind (_place_modes)
        self.table_heads = []
        table.setHorizontalSpacing(8)
        table.setVerticalSpacing(3)
        for text in ('Event', 'Driving', 'Watching'):
            head = QLabel(f'<b>{text}</b>')
            head.setStyleSheet(f'color: {HEADING};')
            self.table_heads.append(head)
        for mode, text in (*RACING_MODES, *ARENA_MODES):
            name = QLabel(text if mode in GROUP_MODE else f'<b>{text}</b>')
            name.setContentsMargins(CHILD_INDENT if mode in GROUP_MODE else 0, 0, 0, 0)
            name.setToolTip(MODE_TIPS[mode])
            pairs = []
            for word, key in (('Driving', mode), ('Watching', mode + WATCHING)):
                # Beside its list in a narrow window, where the columns' heads are gone. Of this window from the start:
                # shown without one, each was a small window of its own for a moment (the user, 2026-12-24).
                beside = QLabel(word, self)
                beside.hide()
                beside.setStyleSheet(f'color: {HEADING};')
                pairs.append((beside, self._mode_box(key, text)))
            self.mode_lines.append((name, pairs))
        outer.addLayout(table)

        outer.addWidget(self._heading('My layouts'))
        self.no_layouts = QLabel(f'None yet: {NEW_LAYOUT} keeps the HUD as it is now')
        outer.addWidget(self.no_layouts)
        self.rows = QGridLayout()  # a line for each layout (_make_rows)
        self.rows.setHorizontalSpacing(4)
        self.rows.setVerticalSpacing(3)
        # In a narrow window one line for each layout, the rest on a card under the one opened (_place_folded).
        self.opened = None  # the number of the layout opened there
        self.line_names, self.line_keys, self.open_buttons = (
            {},
            {},
            {},
        )  # a layout's number -> its line's parts
        self.cards = {}  # its number -> its card
        self.row_heads = [QLabel(f'<b>{text}</b>') for text in (REACHABLE, 'Name', 'Key', 'Camera')]
        for column, head in zip((0, 3, 4, 5), self.row_heads):  # 1 and 2: the arrows
            head.setStyleSheet(f'color: {HEADING};')
            self.rows.addWidget(head, 0, column)
        self.rows.setColumnStretch(9, 1)
        self.row_heads[0].setContentsMargins(0, 0, 8, 0)
        self.reach_boxes, self.name_boxes, self.key_boxes, self.camera_boxes = {}, {}, {}, {}
        self.preset_ups, self.preset_downs = {}, {}
        self.preset_saves, self.preset_loads, self.preset_deletes = {}, {}, {}
        outer.addLayout(self.rows)
        self.new_layout = QPushButton(NEW_LAYOUT)
        self.new_layout.setToolTip(
            'Keep the HUD as it is now as one more layout; there may be as many as you like'
        )
        self.new_layout.clicked.connect(self.preset_new_requested)
        new_row = FlowRow()
        new_row.addWidget(self.new_layout)
        new_row.addStretch()
        outer.addLayout(new_row)
        self.step_buttons = {}  # 'back' and 'next' -> (its name, Set…, Clear)
        if layout_buttons is not None:
            outer.addWidget(self._heading(BUTTONS_TITLE))
            self.buttons_about = QLabel(BUTTONS_ABOUT)
            outer.addWidget(self.buttons_about)
            outer.addLayout(self._button_grid(layout_buttons))
        self.with_buttons = layout_buttons is not None
        # What was just done to a layout ("Race saved"), for a few seconds; the line keeps its
        # height while empty, so the window does not change size.
        self.status = QLabel('')
        self.status.setStyleSheet(f'color: {STATUS_COLOUR};')
        self.status.setMinimumHeight(self.status.fontMetrics().height())
        outer.addWidget(self.status)
        self.status_timer = QTimer(self)
        self.status_timer.setSingleShot(True)
        self.status_timer.timeout.connect(lambda: self.status.setText(''))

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
        screens = QHBoxLayout(self.screen_row)
        screens.setContentsMargins(0, 0, 0, 0)
        screens.setSpacing(4)
        screens.addWidget(QLabel(SCREEN_LABEL), 0, Qt.AlignTop)
        self.screen_grid = FlowGrid(SCREENS_A_LINE, spacing=4, below=3)
        screens.addLayout(self.screen_grid, 1)
        self.screen_group = QButtonGroup(self)
        self.screen_group.idClicked.connect(self.screen_chosen)
        self.screen_buttons = []
        self.screen_row.hide()
        screen.addWidget(self.screen_row)
        screen.addWidget(self._heading(FILES_TITLE))
        files = FlowRow()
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

        designing = FlowRow()
        designing.addWidget(QLabel('Design for:'))
        self.design_size = Dropdown()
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
        self._place_modes()
        self._make_rows()
        self.set_current_preset('Layout: none')
        self.adjustSize()

    def _event_card(self):
        """The event one is in and the layout in use, with a layout of its own for the event at one click."""
        card = QFrame()
        card.setObjectName('eventCard')
        card.setStyleSheet(f'#eventCard {{ border: 1px solid {CARD_EDGE}; border-radius: 6px; }}')
        self.card_grid = inside = QGridLayout(card)
        inside.setContentsMargins(10, 8, 10, 8)
        inside.setHorizontalSpacing(12)
        self.event_line = QLabel(NOT_IN_AN_EVENT)
        self.event_line.setTextFormat(Qt.PlainText)
        inside.addWidget(self.event_line, 0, 0)
        # The layout in use, as move mode's panel shows it (asked for by the user on 2026-11-21):
        # set_current_preset.
        self.current = QLabel('')
        self.current.setTextFormat(Qt.PlainText)
        self.current.setStyleSheet(f'color: {STATUS_COLOUR}; font-weight: bold;')
        self.current.setToolTip('The layout in use; (changed): moved on from the one loaded or saved last')
        inside.addWidget(self.current, 0, 1)
        buttons = FlowRow()
        buttons.setSpacing(8)
        self.own_layout = QPushButton('')
        self.own_layout.setToolTip(
            'Keep the HUD as it is now as a new layout, which loads by itself for this kind of event from now on'
        )
        self.own_layout.clicked.connect(self.own_layout_requested)
        self.update_layout = QPushButton('')
        self.update_layout.setToolTip('Keep the HUD as it is now in the layout in use, also with Ctrl+S')
        self.update_layout.clicked.connect(lambda: self.preset_save_requested.emit(self.in_use))
        self.use_layout = QPushButton('')
        self.use_layout.setToolTip('The layout in use loads by itself for this kind of event from now on')
        self.use_layout.clicked.connect(self._use_for_event)
        for button in (self.own_layout, self.use_layout, self.update_layout):
            button.setMinimumWidth(WORD_BUTTON)
            buttons.addWidget(button)
        buttons.addStretch()
        inside.addLayout(buttons, 2, 0, 1, 2)
        inside.setColumnStretch(1, 1)
        return card

    def set_narrow(self, narrow):
        """Its tables as columns, or in a narrow window as blocks: each kind of event's two lists under each other, and
        each layout on one line, its options on a card under it (asked for by the user on 2026-12-24)."""
        if narrow == self.narrow:
            return
        self.narrow = narrow
        self._place_modes()
        self._make_rows()
        for label in (self.event_line, self.current):
            self.card_grid.removeWidget(label)
        self.card_grid.addWidget(self.event_line, 0, 0, 1, 2 if narrow else 1)
        self.card_grid.addWidget(self.current, *((1, 0, 1, 2) if narrow else (0, 1)))
        wrapped = [self.event_line, self.current, self.no_layouts, self.status]
        for label in wrapped + ([self.buttons_about] if self.with_buttons else []):
            label.setWordWrap(narrow)

    def _place_modes(self):
        table = self.table
        for column, head in enumerate(self.table_heads):
            table.addWidget(head, 0, column)
            head.setVisible(not self.narrow)
        for line, (name, pairs) in enumerate(self.mode_lines):
            for widget in (name, *(each for pair in pairs for each in pair)):
                table.removeWidget(widget)
            first = 1 + (2 * line if self.narrow else line)
            table.addWidget(name, first, 0)
            for place, (word, box) in enumerate(pairs):
                word.setVisible(self.narrow)
                box.setMinimumWidth(LIST_LEAST if self.narrow else 0)  # 0: what its letters need
                if self.narrow:
                    table.addWidget(word, first + place, 1)
                    table.addWidget(box, first + place, 2)
                else:
                    table.addWidget(box, first, 1 + place)
        table.setColumnStretch(1, 0 if self.narrow else 1)
        table.setColumnStretch(2, 1)

    def _mode_box(self, key, text):
        """The list of layouts for the choice `key` of the kind of event called `text`."""
        box = Dropdown()
        box.setAccessibleName(f'{text}: {"watching" if watched_mode(key) else "driving"} layout')
        box.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        box.setMinimumContentsLength(CHOICE_LETTERS)
        box.activated.connect(lambda index, k=key, b=box: self._mode_chosen(k, b.itemData(index)))
        self.mode_boxes[key] = box
        return box

    def _mode_chosen(self, key, number):
        self.chosen = {k: n for k, n in self.chosen.items() if k != key}
        if number != OFF:
            self.chosen[key] = number
        self._show_choices()
        self.auto_preset_changed.emit(key, number)

    def _choices(self):
        """What loads by itself: the choices made here and those the layouts' names make (settings.named_choices)."""
        return named_choices({n: name for n, name in self.names.items() if n in self.saved}, self.chosen)

    def _use_for_event(self):
        """The layout in use for the kind of event one is in, from now on."""
        if self.mode is not None and self.in_use is not None:
            self._mode_chosen(set_layout_key(self.mode, self._choices()), self.in_use)

    def _without_own(self, key):
        """A list's first choice, no layout chosen for it: what then loads, the one with its name or its group's
        (settings.auto_preset_key)."""
        mode = key.removesuffix(WATCHING)
        group = GROUP_MODE.get(mode)
        choices = self._choices()
        if key not in self.chosen and key in choices:
            return f'{self.names[choices[key]]} (by its name)'
        if watched_mode(key) and (group is None or (group + WATCHING not in choices and mode in choices)):
            return SAME_AS_DRIVING
        return 'Off' if group is None else f'Same as {GROUP_NAMES[group]}'

    def _show_choices(self):
        """Every list of the table with the layouts there are, its choice, and what loads without one."""
        for key, box in self.mode_boxes.items():
            box.clear()  # tells no `activated`
            box.addItem(self._without_own(key), OFF)
            for number in in_order(self.saved, self.order):
                box.addItem(preset_label(number, self.names), number)
            box.setCurrentIndex(max(box.findData(self.chosen.get(key, OFF)), 0))
            own = box.currentData() != OFF
            if box.property('inherits') is not (not own):
                box.setProperty('inherits', not own)  # paler (window.menu_sheet)
                box.style().unpolish(box)
                box.style().polish(box)
        self._show_event()

    def _show_event(self):
        """The card's lines and buttons."""
        self.own_layout.setVisible(self.mode is not None)
        self.use_layout.setVisible(False)
        if self.mode is None:
            self.event_line.setText(NOT_IN_AN_EVENT)
        else:
            called, watching = event_label(self.mode)
            self.event_line.setText(f'You are in: {called}{", watching" if watching else ""}')
            choices = self._choices()
            key = own_layout_key(self.mode, choices)
            self.own_layout.setText(
                f"Save as {called}'s own layout{' for watching' if watched_mode(key) else ''}"
            )
            self.own_layout.setVisible(key not in choices)
            taken = choices.get(auto_preset_key(self.mode, choices))
            if self.in_use is not None and self.in_use != taken:
                name = preset_label(self.in_use, self.names).replace('&', '&&')
                self.use_layout.setText(f'Always load "{name}" here')
                self.use_layout.setVisible(True)
        self.update_layout.setVisible(self.in_use is not None)
        if self.in_use is not None:
            called = preset_label(self.in_use, self.names).replace('&', '&&')  # a lone & would mark a letter
            self.update_layout.setText(f'Update "{called}"')

    def set_event(self, mode):
        """Show the kind of event one is in (race.event_mode), None for none."""
        self.mode = mode
        self._show_event()

    def _make_rows(self):
        """A line for each layout there is, in their order; those there already keep their boxes."""
        stores = (
            self.reach_boxes,
            self.preset_ups,
            self.preset_downs,
            self.name_boxes,
            self.key_boxes,
            self.camera_boxes,
            self.preset_saves,
            self.preset_loads,
            self.preset_deletes,
        )
        folded = (self.line_names, self.line_keys, self.open_buttons, self.cards)
        for number in [n for n in self.name_boxes if n not in self.saved]:
            for store in (*stores, *folded):
                widget = store.pop(number)
                self.rows.removeWidget(widget)
                widget.hide()
                widget.deleteLater()  # later: its own Delete button may have asked for this
        for number in sorted(self.saved - set(self.name_boxes)):
            self._make_row(number)
        if self.opened not in self.saved:
            self.opened = None
        listed = in_order(self.saved, self.order)
        before = None
        for line, number in enumerate(listed, start=1):
            if self.narrow:
                along = self._place_folded(number, 2 * line - 1)
            else:
                along = [store[number] for store in stores]
                for column, widget in enumerate(along):
                    self.rows.addWidget(widget, line, column)
            for widget in along:
                if before is not None:
                    QWidget.setTabOrder(before, widget)  # the Tab key goes along the lines as shown
                before = widget
            self.preset_ups[number].setEnabled(line > 1)
            self.preset_downs[number].setEnabled(line < len(listed))
        for store in stores:  # read in the order shown
            for number in listed:
                store[number] = store.pop(number)
        self.rows.setColumnStretch(1, 1 if self.narrow else 0)  # the names take the room left
        self.rows.setColumnStretch(9, 0 if self.narrow else 1)
        for column, head in zip((0, 1, 2, 5) if self.narrow else (0, 3, 4, 5), self.row_heads):
            self.rows.addWidget(head, 0, column)
            head.setVisible(bool(self.saved))
        for widget in (self.row_heads[0], *self.reach_boxes.values()):
            widget.setVisible(self.with_buttons and bool(self.saved))
        self.row_heads[3].setVisible(self.with_cameras and bool(self.saved) and not self.narrow)
        for widget in self.camera_boxes.values():
            widget.setVisible(self.with_cameras)
        self.no_layouts.setVisible(not self.saved)
        self._show_opened()
        self._show_presets()

    def _place_folded(self, number, line):
        """A layout's line in a narrow window (its tick, name, key, Load and what opens it) and its card under it, with
        all else (the user's choice, 2026-12-24: every box and button of every layout was too much); its widgets, in
        the Tab key's order."""
        first = (
            self.reach_boxes,
            self.line_names,
            self.line_keys,
            self.preset_loads,
            self.open_buttons,
        )
        for column, store in enumerate(first):
            self.rows.addWidget(store[number], line, column)
        card = self.cards[number]
        self.rows.addWidget(card, line + 1, 0, 1, len(first))
        inside = card.layout()
        for row, store in enumerate((self.name_boxes, self.key_boxes, self.camera_boxes)):
            inside.addWidget(store[number], row, 1, Qt.AlignLeft)
        order, buttons = card.order, card.buttons
        for flow, stores in (
            (order, (self.preset_ups, self.preset_downs)),
            (buttons, (self.preset_saves, self.preset_deletes)),
        ):
            for store in stores:
                flow.addWidget(store[number])
        along = (
            self.reach_boxes,
            self.preset_loads,
            self.open_buttons,
            self.name_boxes,
            self.key_boxes,
            self.camera_boxes,
            self.preset_ups,
            self.preset_downs,
            self.preset_saves,
            self.preset_deletes,
        )
        return [store[number] for store in along]

    def _make_card(self, number):
        """A layout's line and card for a narrow window, hidden: _place_folded puts its boxes and buttons there."""
        name, key = QLabel(self), QLabel(self)
        name.setTextFormat(Qt.PlainText)
        name.setWordWrap(True)  # a long name whole, on two lines
        key.setContentsMargins(0, 0, 8, 0)
        opens = QPushButton(OPEN_SIGNS[False], self)
        opens.setProperty('menu_role', 'symbol')
        opens.setFixedWidth(MOVE_WIDTH)
        opens.clicked.connect(lambda: self._open(None if self.opened == number else number))
        card = QFrame(self)
        card.setObjectName('section_card')  # drawn as a section's options are (window.menu_sheet)
        inside = QGridLayout(card)
        inside.setContentsMargins(10, 8, 10, 8)
        inside.setHorizontalSpacing(10)
        inside.setColumnStretch(1, 1)
        words = [QLabel(text, card) for text in ('Name', 'Key', 'Camera', 'Order')]
        for row, word in enumerate(words):
            word.setStyleSheet(f'color: {HEADING};')
            inside.addWidget(word, row, 0)
        words[2].setVisible(self.with_cameras)
        card.order, card.buttons = FlowRow(), FlowRow()
        inside.addLayout(card.order, 3, 1)
        inside.addLayout(card.buttons, 4, 1)
        self.line_names[number], self.line_keys[number] = name, key
        self.open_buttons[number], self.cards[number] = opens, card
        for widget in (name, key, opens, card):
            widget.hide()

    def _open(self, number):
        """In a narrow window: the options of the layout `number` under its line, no other's; None: none."""
        self.opened = number
        self._show_opened()

    def _show_opened(self):
        for store in (self.line_names, self.line_keys, self.open_buttons):
            for widget in store.values():
                widget.setVisible(self.narrow)
        for number, card in self.cards.items():
            is_open = number == self.opened
            card.setVisible(self.narrow and is_open)
            called = preset_label(number, self.names)
            button = self.open_buttons[number]
            button.setText(OPEN_SIGNS[is_open])
            button.setToolTip(
                'Close its options'
                if is_open
                else 'Its name, key, camera and place in the list; Save and Delete'
            )
            button.setAccessibleName(f'{called}: {"close" if is_open else "open"} its options')

    def _button_grid(self, names):
        grid = QGridLayout()
        for line, (which, text, where) in enumerate(LAYOUT_BUTTONS):
            tip = (
                f'Press it in TSU, or here in move mode, to load {where}. The game gets the press too, so choose a button that does nothing'
                ' in TSU (its shoulder buttons change the camera)'
            )
            label, shown = QLabel(f'{text}:'), QLabel()
            choose, clear = ControllerSetButton(), QPushButton(BUTTON_CLEAR)
            choose.setAccessibleName(f'{text}: choose its button')
            choose.clicked.connect(lambda waiting, w=which: self._button_wanted(w, waiting))
            clear.setAccessibleName(f'{text}: no button')
            clear.clicked.connect(lambda _checked=False, w=which: self.layout_button_cleared.emit(w))
            for button in (choose, clear):
                button.setStyleSheet(READS_BUTTON)
            for column, widget in enumerate((label, shown, choose, clear)):
                widget.setToolTip(tip if widget is not clear else f'No controller button for {text.lower()}')
                grid.addWidget(widget, line, column)
            self.step_buttons[which] = (shown, choose, clear)
            self.show_layout_button(which, names.get(which, ''))
        grid.setColumnStretch(4, 1)
        return grid

    def _button_wanted(self, which, waiting):
        for other in self.step_buttons.keys() - {which}:  # one at a time
            if waiting and self.step_buttons[other][1].isChecked():
                self._waiting(other, False)
                self.layout_button_wanted.emit(other, False)
        self._waiting(which, waiting)
        self.layout_button_wanted.emit(which, waiting)

    def _waiting(self, which, waiting):
        choose = self.step_buttons[which][1]
        choose.setChecked(waiting)
        choose.setText(BUTTON_WAITING if waiting else BUTTON_SET)

    def show_layout_button(self, which, name):
        """The button chosen for `which` ('' for none), no longer waiting for one; says nothing back."""
        if which in self.step_buttons:
            shown, _choose, clear = self.step_buttons[which]
            shown.setText(name or BUTTON_NONE)
            self._waiting(which, False)
            clear.setEnabled(bool(name))

    def set_reachable(self, numbers):
        """Show which layouts the buttons step through, saying nothing back."""
        self.reachable = set(numbers)
        for number, box in self.reach_boxes.items():
            box.setChecked(number in self.reachable)  # tells no `clicked`

    def _reach_clicked(self, number, on):
        self.reachable = (self.reachable | {number}) if on else (self.reachable - {number})
        self.reachable_changed.emit(number, on)

    def set_preset_order(self, order):
        """The player's order of the layouts (set elsewhere), saying nothing back; shown with set_presets_saved."""
        self.order = tuple(order)

    def _move(self, number, step):
        """A layout one line up (-1) or down (1): the controller buttons and every list follow (asked for by the user on
        2026-12-24)."""
        self.order = moved_in_order(self.saved, self.order, number, step)
        ends = in_order(self.saved, self.order)
        if number == ends[0]:  # its arrow goes off: the keyboard stays on this line, not in a name box
            self.preset_downs[number].setFocus()
        elif number == ends[-1]:
            self.preset_ups[number].setFocus()
        self._make_rows()
        self.preset_moved.emit(number, step)

    def _make_row(self, number):
        self._make_card(number)
        reach = QCheckBox(self)
        reach.setChecked(number in self.reachable)
        reach.setToolTip('The controller buttons below step to this layout')
        reach.clicked.connect(lambda on: self._reach_clicked(number, on))
        self.reach_boxes[number] = reach
        for sign, store, step in (('▲', self.preset_ups, -1), ('▼', self.preset_downs, 1)):
            arrow = QPushButton(sign, self)
            arrow.setProperty('menu_role', 'symbol')  # a font with arrows, no wide edges (window.menu_sheet)
            arrow.setFixedWidth(MOVE_WIDTH)
            arrow.clicked.connect(lambda _checked=False, s=step: self._move(number, s))
            store[number] = arrow
        name = QLineEdit(self.names.get(number, ''), self)
        name.setMaxLength(PRESET_NAME_MOST)
        name.setPlaceholderText(preset_label(number, {}))
        name.setFixedWidth(NAME_WIDTH)
        name.setToolTip('A name for this layout, such as Race or Recordings')
        name.editingFinished.connect(lambda: self._renamed(number))
        # Enter ends the typing: the box lets go of the keyboard, so its cursor goes (2026-11-17).
        name.returnPressed.connect(name.clearFocus)
        self.name_boxes[number] = name
        keys = Dropdown(self)
        keys.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        keys.setMinimumContentsLength(len(key_name(0)))
        keys.setToolTip(
            'The key that loads this layout, at any time, also during a race. One another layout has moves here'
        )
        keys.activated.connect(lambda index: self._key_chosen(number, keys.itemData(index)))
        self.key_boxes[number] = keys
        camera = Dropdown(self)
        camera.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        camera.setMinimumContentsLength(len(CAMERA_TEXT))
        camera.setToolTip(
            "TSU's camera while you watch (spectating or a recording) with this layout: TurboHUD presses its key once.\n"
            f"{CAMERA_TEXT}: the one chosen on the General page; None: no key is pressed. In Soccer, 0 is TSU's camera that"
            ' also follows the ball'
        )
        camera.addItem(CAMERA_TEXT, AS_USUAL)
        for each in (NO_CAMERA, *CAMERA_KEYS):
            camera.addItem(key_label(each), each)
        camera.activated.connect(lambda index: self._camera_chosen(number, camera.itemData(index)))
        self.camera_boxes[number] = camera
        for text, store, signal in (
            ('Save', self.preset_saves, self.preset_save_requested),
            ('Load', self.preset_loads, self.preset_load_requested),
            ('Delete', self.preset_deletes, self.preset_delete_requested),
        ):
            button = QPushButton(text, self)
            button.setMinimumWidth(WORD_BUTTON)
            button.clicked.connect(lambda _checked=False, s=signal: s.emit(number))
            store[number] = button

    def _key_chosen(self, number, key):
        self.keys = with_key(self.keys, number, None if key == NO_KEY else key)
        self._show_presets()
        self.preset_key_changed.emit(number, key)

    def _camera_chosen(self, number, camera):
        self.cameras = {kept: key for kept, key in self.cameras.items() if kept != number}
        if camera != AS_USUAL:
            self.cameras[number] = camera
        self.preset_camera_changed.emit(number, camera)

    def _key_text(self, key):
        """A key as its list shows it; where the system has no shortcuts, the command that does the same."""
        return key_name(key) if self.shortcuts else f'--preset {key}'

    def edit_name(self, number):
        """The cursor in a layout's name box, its name chosen, so typing replaces it."""
        box = self.name_boxes.get(number)
        if box is not None:
            self._open(number)  # in a narrow window it is on the layout's card
            box.setFocus()
            box.selectAll()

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
        self._show_choices()  # a name can make it load by itself
        self.preset_renamed.emit(number, name)
        self.show_status(
            f'{preset_label(number, {})} named {name}'
            if name
            else f'{preset_label(number, {})}: name removed'
        )

    def show_status(self, text, done=True):
        """`text` below the layouts for STATUS_SHOWN_MS, with a tick where something was `done`."""
        self.status.setText(f'\u2713 {text}' if done else text)
        self.status_timer.start(STATUS_SHOWN_MS)

    def _show_presets(self):
        """Each layout's name in its buttons' tooltips and in every list, and its key."""
        of_number = {number: key for key, number in self.keys.items()}
        for number in sorted(self.saved):
            called = preset_label(number, self.names)
            key = of_number.get(number)
            self.line_names[number].setText(called)
            self.line_keys[number].setText('No key' if key is None else self._key_text(key))
            keys = self.key_boxes[number]
            keys.clear()
            keys.setAccessibleName(f'{called}: key')
            self.reach_boxes[number].setAccessibleName(f'{called}: {REACHABLE.lower()}')
            for store, way in ((self.preset_ups, 'up'), (self.preset_downs, 'down')):
                store[number].setToolTip(
                    f'Move {called} {way} in the list, the order the controller buttons step through'
                    if self.with_buttons
                    else f'Move {called} {way} in the list'
                )
                store[number].setAccessibleName(f'{called}: {way} in the list')
            keys.addItem('No key', NO_KEY)
            for each in PRESET_KEYS:
                owner = self.keys.get(each)
                taken = '' if owner in (None, number) else f' (now {preset_label(owner, self.names)})'
                keys.addItem(self._key_text(each) + taken, each)
            keys.setCurrentIndex(max(keys.findData(key), 0) if key is not None else 0)
            camera = self.camera_boxes[number]
            camera.setAccessibleName(f'{called}: camera')
            camera.setCurrentIndex(max(camera.findData(self.cameras.get(number, AS_USUAL)), 0))
            self.preset_saves[number].setToolTip(
                f'Keep the HUD as it is now in {called}, replacing what was there'
            )
            also = f', also with {key_name(key)}' if self.shortcuts and key is not None else ''
            self.preset_loads[number].setToolTip(f'Put the sections as {called} has them{also}')
            self.preset_deletes[number].setToolTip(f'Delete {called}; Undo brings it back')
            self.preset_deletes[number].setAccessibleName(f'Delete {called}')
        self._show_choices()

    def set_current_preset(self, text, number=None):
        """Show the layout in use, `text` (settings.preset_shown), as move mode's panel does, and its `number`."""
        self.current.setText(text)
        self.in_use = number
        self._show_event()

    def set_presets_saved(self, numbers):
        """The layouts there are now: a line for each."""
        self.saved = set(numbers)
        self._make_rows()

    def set_preset_names(self, names):
        """Show the layouts' names (set elsewhere), saying nothing back."""
        self.names = dict(names)
        for number, box in self.name_boxes.items():
            if box.text() != self.names.get(number, ''):
                box.setText(self.names.get(number, ''))
        self._show_presets()

    def set_auto_presets(self, chosen):
        """Show every kind of event's choice (key -> layout), saying nothing back."""
        self.chosen = dict(chosen)
        self._show_choices()

    def set_preset_keys(self, keys):
        """Show the layouts' keys (key -> layout), saying nothing back."""
        self.keys = dict(keys)
        self._show_presets()

    def set_preset_cameras(self, cameras):
        """Show the layouts' cameras (layout -> camera key), saying nothing back."""
        self.cameras = dict(cameras)
        self._show_presets()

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
            self.screen_grid.removeWidget(button)
            button.hide()
            button.deleteLater()
        self.screen_buttons = []
        for index, ((_x, _y, width, height), name) in enumerate(screens):
            button = QPushButton(f'{index + 1}: {width}x{height}')
            button.setCheckable(True)
            button.setStyleSheet(READS_BUTTON)
            button.setToolTip(
                f'Move the whole HUD and all layouts to this monitor ({name}), fitted to its size; one step for Undo.'
                ' The monitors are numbered from left to right'
            )
            self.screen_group.addButton(button, index)
            self.screen_grid.addWidget(button)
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
        of its own. screen_page is taken out, for a page of its own there."""
        self.embedded = True
        for widget in (self.title, self.close_button):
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
