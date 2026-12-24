"""The settings window: the HUD's colours and the size of all sections.

Colours are picked from a few swatches rather than a colour dialog: a dialog would be
one more window, which a tiling desktop (Hyprland) could place anywhere. Every change
applies at once and is saved by the app.
"""

import logging
import sys
from dataclasses import replace

from PySide6.QtCore import QEvent, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from turbohud.core.hud import LEGACY_BARS, beside
from turbohud.core.rumble import STRENGTH_LEAST
from turbohud.core.settings import BLUE_SECONDS, RADAR_SECONDS, READS_PER_SECOND, Theme
from turbohud.core.styles import CLASSIC, STYLE_TIPS, STYLES, TINT_DEFAULT, TINT_STEP
from turbohud.core.watch_camera import NO_CAMERA, key_label
from turbohud.overlay.dropdown import Dropdown

log = logging.getLogger(__name__)

# (label, Theme field, swatches as '#rrggbb' or '#rrggbbaa')
COLOURS = (
    ('Text', 'text_color', ('#ffffff', '#d9dee6', '#ffd65a', '#ffa64d', '#5ec8ff', '#5ee07a', '#ff8fd0')),
    (
        'Highlight',
        'accent_color',
        ('#ffd65a', '#ffffff', '#ffa64d', '#5ec8ff', '#5ee07a', '#ff6b6b', '#c79bff'),
    ),
    ('Outline', 'outline_color', ('#000000ff', '#000000c8', '#00000080', '#0b1e3dc8', '#00000000')),
)
# Where each option goes: under its heading, in this order. Options not named here show under More.
GROUPS = {
    'look': ('backdrop', 'borders', 'group_tint'),
    'colours': ('legacy_colours',),
    'standings': (
        'classes',
        'clan_tags',
        'team_tags',
        'tyre_wear',
        'leader_row',
        'standings_arrows',
        'driver_codes',
    ),
    'sections': (
        'nearby_short',
        'nearby_codes',
        'nearby_tyre_wear',
        'nearby_fuel',
        'points_all',
        'sector_bars',
        'gear',
        'steering',
        'map_others',
        'compass_colourblind',
        'compass_sun',
        'final_lap',
        'watched_at_once',
        'watched_stays',
        'arena_watched_at_once',
        'arena_watched_stays',
        'gauges_stacked',
    ),
    'radar': ('radar_cone', 'radar_lines'),
    'flags': ('yellow_flags', 'blue_frame'),
    # The General tab's, a heading each (GENERAL_HEADINGS; the user, 2026-12-24: 13 ticks stood under one).
    'app': ('hide_behind', 'hide_tsu_hud', 'grid', 'mph'),
    'names': ('car_names', 'car_name_codes'),
    'watching': ('auto_director',),
    'soccer': ('ball_arrow', 'pitch_see_through'),
    'messages': ('hints', 'layout_name', 'start_message'),
    'starting': ('start_tsu', 'quit_with_tsu', 'start_at_login'),
}
GENERAL_HEADINGS = {
    'app': 'TurboHUD',
    'names': 'Names above the cars',
    'watching': 'While watching',
    'soccer': 'Soccer',
    'messages': 'Messages',
    'starting': 'Starting and quitting',
}
# The section each option of the Sections tab belongs to (asked for by the user on 2026-12-09: on its card in move
# mode), and the headings of their blocks.
OPTION_OF = {
    'nearby_short': 'players',
    'nearby_codes': 'players',
    'nearby_tyre_wear': 'players',
    'nearby_fuel': 'players',
    'points_all': 'points',
    'sector_bars': 'times',
    'gear': 'speed',
    'steering': 'speed',
    'map_others': 'trackmap',
    'compass_colourblind': 'compass',
    'compass_sun': 'compass',
    'final_lap': 'leader',
    'watched_at_once': 'watched',
    'watched_stays': 'watched',
    'arena_watched_at_once': 'arenawatched',
    'arena_watched_stays': 'arenawatched',
    'gauges_stacked': 'carstatus',
}
OPTION_SECTIONS = {
    'laptimes': 'Standings',
    'arenatimes': 'Arena standings',
    'players': 'Nearby cars',
    'points': 'Session points',
    'times': 'My laps',
    'speed': 'Speed and pedals',
    'carstatus': 'Vehicle status',
    'trackmap': 'Track map',
    'compass': 'Compass',
    'leader': 'Race leader',
    'watched': 'Watched driver',
    'arenawatched': 'Arena watched driver',
    'radar': 'Radar',
    'yellowflag': 'Yellow flag',
    'blueflag': 'Blue flag',
}
# The radar's cameras (asked for by the user on 2026-11-15: in the views from outside the car too):
# (radar_cockpit_only, button, tooltip)
CAMERA_CHOICES = (
    (True, 'Cockpit cameras', 'Only while the camera sits at the driver: first person, "CAM 5"'),
    (False, 'Every camera', 'Also in the views from behind and outside the car (third person)'),
)
# The controller button for the Standings' narrow view (asked for by the user on 2026-12-15).
BUTTON_LABEL = 'Controller button for the narrow view'
BUTTON_TIP = (
    'Press it in TSU to switch the Standings to the narrow view, and again to switch back. The game gets the press'
    ' too, so choose a button that does nothing in TSU'
)
BUTTON_SET, BUTTON_WAITING, BUTTON_CLEAR, BUTTON_NONE = 'Set…', 'Press a button…', 'Clear', 'None'
COLUMNS_PER_ROW = 4  # the standings' column switches in a row
# Options that do something only with another on (reported by the user on 2026-11-20: Class and
# Overall looked the same as Classes in the standings): greyed out, their tick kept, while it is off.
NEEDS = {
    'column_class': 'classes',
    'column_overall': 'classes',
    'narrow_class': 'classes',
    'narrow_overall': 'classes',
}
ARENA_PREFIX = 'arena_'  # before the Standings' option keys: the Arena standings' own
NEEDS |= {ARENA_PREFIX + key: ARENA_PREFIX + needed for key, needed in NEEDS.items()}
NEEDS_TIP = 'Only in a race with classes: turn on Classes in the standings'
UNUSABLE = '#5d7799'  # a greyed-out option's name: the move-mode panel's faint blue (PANEL_EMPTY)
SYSTEM_FONT = 'System font'  # the font choice for the system's own font
HEADING = '#9fb8d8'  # the headings, as in the move-mode panel
# The Mac: the button to the Accessibility permission TurboHUD's keys need (Native.show_key_access), under the
# options that press keys (asked for by the user on 2026-12-11).
KEY_ACCESS_BUTTON = 'Accessibility settings'
KEY_ACCESS_TIP = (
    'Opens System Settings at Privacy & Security > Accessibility and shows TurboHUD in Finder: drag it into the'
    ' list (an old TurboHUD there removed with – first), switch it on, then start TurboHUD again'
)
# TSU's camera while watching (asked for by the user on 2026-12-19): (which, label, when it is pressed)
RUMBLE_HEADING = 'Controller'
RUMBLE_STRENGTH = 'Rumble strength'
RUMBLE_OPTIONS = ('rumble', 'rumble_contact', 'rumble_soccer')
RUMBLE_TRY = 'Try it'
CAMERA_ROWS = (
    ('spectating', 'Spectating camera', 'as you begin to spectate a race'),
    ('recording', 'Recording camera', 'as a recording (replay) begins'),
    ('soccer', 'Soccer camera', 'as you begin to watch a Soccer match, spectating or in a recording'),
)
CAMERA_TIP = (
    "TurboHUD presses this key of TSU's once {when}, then leaves the camera to you.\n"
    'Use the number row above the letters, not the number pad: 0 to 9, alone or with Shift.\n'
    "Ctrl+Shift with a number does not work here: those are TurboHUD's own shortcuts (Ctrl+Shift+0 to 9 load"
    ' your layouts).\n'
    "Cameras on other keys in TSU's settings: choose the number the camera has with TSU's own keys, and TurboHUD"
    ' finds your key.\n'
    '{usual} until you choose another; Clear: nothing is pressed. A layout can have a camera of its own (Layouts)'
)
CAMERA_USUAL = {'soccer': "0 (TSU's Soccer camera, which looks between the car and the ball)"}  # else Shift+5
# TSU's own settings of its Soccer camera, 80, 75 and 55 at first, that show a pitch of 110 x 190 whole (the user, 2026-12-24, who tried
# them in TSU). For every screen: its height is the limit, the same on 16:9 and 32:9. TurboHUD only says them: it never writes TSU's files.
WHOLE_PITCH = (('Distance', 125), ('Angle', 70), ('Field of view', 55))
WHOLE_PITCH_NOTE = "To see the whole pitch, set TSU's own Soccer camera to: " + ', '.join(
    f'{name} {value}' for name, value in WHOLE_PITCH
)
WHOLE_PITCH_TIP = (
    "Type these once in TSU's camera settings; TurboHUD does not change them. They suit every screen, wide or not.\n"
    'On a pitch larger than most, or where an edge is still cut off, raise the distance'
)
CAMERA_WAITING = 'Press 0-9 or Shift+0-9…'
# The names above the cars' own key and controller button (asked for by the user on 2026-12-21).
NAMES_KEY_LABEL = 'Key for the names above the cars'
NAMES_KEY_TIP = (
    'Press it in TSU to show or hide the names above the cars. TSU gets the key too, so choose one that does nothing'
    ' there, and one you do not type in its chat'
)
NAMES_KEY_WAITING = 'Press a key…'
NAMES_BUTTON_LABEL = 'Controller button for the names above the cars'
NAMES_BUTTON_TIP = (
    'Press it in TSU to show or hide the names above the cars. The game gets the press too, so choose a button that'
    ' does nothing in TSU'
)
UNCHOSEN_KEYS = {
    Qt.Key_Escape,
    Qt.Key_Shift,
    Qt.Key_Control,
    Qt.Key_Alt,
    Qt.Key_AltGr,
    Qt.Key_Meta,
    Qt.Key_CapsLock,
}
# The number row by its place on the keyboard, as TurboHUD presses it: Shift+5 is no 5 to Qt on most layouts.
DIGIT_SCANS = {0x02 + (digit - 1) % 10: digit for digit in range(10)}  # Windows' scan codes
DIGIT_CODES = {
    code: digit  # the Mac's key codes (kVK_ANSI_0 ...)
    for digit, code in enumerate((0x1D, 0x12, 0x13, 0x14, 0x15, 0x17, 0x16, 0x1A, 0x1C, 0x19))
}
KEY_ACCESS_KEYS = ('hide_tsu_hud', 'auto_director')  # the options that need it
SIZE_STEP = 1.1  # Bigger: 10 % larger; Smaller: the same back
SECTIONS_PER_ROW = 3  # the Colours tab's section ticks in a row
# Colour-blind friendly colours: (Settings.colour_blind, button, tooltip)
COLOUR_BLIND_CHOICES = (
    ('off', 'Off', "TurboHUD's own colours (or TSU's Legacy colours where on)"),
    ('all', 'All sections', 'Every section but the blue and yellow flags in colour-blind friendly colours'),
    ('chosen', 'Chosen sections', 'Only the sections ticked below in colour-blind friendly colours'),
)
COLOUR_BLIND_NOTE = (
    'Green turns sky blue, red orange, purple reddish purple: told apart with the common kinds of colour'
    ' blindness. The blue and yellow flags keep their colours.'
)
TAB_EDGE = 'rgb(120, 170, 230)'  # the window's border colour (paintEvent)
# Tabs that read as tabs, as move mode's panel has them (window.MovePanel): bold, boxed, the open one filled.
TAB_STYLE = (
    f'QTabWidget::pane {{ border: none; border-top: 2px solid {TAB_EDGE}; background: transparent;'
    ' padding-top: 4px; }'
    f' QTabBar::tab {{ color: {HEADING}; background: rgba(120, 170, 230, 35); border: 1px solid {TAB_EDGE};'
    ' border-bottom: none; border-top-left-radius: 5px; border-top-right-radius: 5px; padding: 5px 18px;'
    ' margin-right: 4px; font-weight: bold; }'
    f' QTabBar::tab:selected {{ color: #0f1e37; background: {TAB_EDGE}; }}'
    ' QTabBar::tab:!selected:hover { color: white; background: rgba(120, 170, 230, 80); }'
)
# Race until 2026-12-22, when the sections' page became Racing: two names too alike (the user).
GENERAL_TAB = 'General'
TAB_PAGE = 'tab_page'  # each tab's page, see-through to the window's own background (_tab)
SWATCH = 22  # pixels
CHOSEN_RING = (120, 190, 255)
# On the Mac a plain checkable button looks the same checked or not.
READS_BUTTON = (
    'QPushButton { color: white; background: transparent; border: 1px solid white;'
    ' border-radius: 6px; padding: 3px 14px; }'
    f' QPushButton:checked {{ color: black; background: rgb{CHOSEN_RING}; border-color: rgb{CHOSEN_RING}; }}'
)


TICK_BOX = '#0f1e37'  # inside a tick box: the windows' own navy, so the white tick shows


def readable_tick(box):
    """`box` (a QCheckBox) with a dark inside: its tick is drawn in its text's colour, white in TurboHUD's
    windows, and on a desktop with a light theme the box was light, the tick hard to see (reported by
    the user on 2026-11-28, Linux with GTK's colours). Laid out by its whole size: the Mac's style lays a tick
    box out by a smaller rectangle of its own, so its word ran under what came next (reported by the user on
    2026-12-11: Global under the Tint % slider, Health, Tires and Fuel touching the next tick box). Returns `box`."""
    palette = box.palette()
    palette.setColor(QPalette.Base, QColor(TICK_BOX))
    box.setPalette(palette)
    box.setAttribute(Qt.WA_LayoutUsesWidgetRect)
    return box


def _qcolor(text):
    """A QColor from '#rrggbb' or '#rrggbbaa'."""
    color = QColor(text[:7])
    if len(text) == 9:
        color.setAlpha(int(text[7:], 16))
    return color


def chosen_key(event):
    """The keyboard key a press stands for, as the settings keep it ('vk:78:N': Windows' virtual-key code, then its name),
    or None: Escape and the modifier keys alone are no choice."""
    code = event.nativeVirtualKey()
    if event.key() in UNCHOSEN_KEYS or not 0 < code < 256:
        return None
    name = QKeySequence(event.key()).toString() or f'Key {code}'
    return f'vk:{code}:{name[:20]}'


def camera_key(event, platform=sys.platform):
    """The camera key (core.watch_camera.CAMERA_KEYS) a key press stands for, or None."""
    modifiers = event.modifiers()
    if modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier | Qt.KeypadModifier):
        return None
    digit = None
    if platform == 'win32':
        digit = DIGIT_SCANS.get(event.nativeScanCode())
    elif platform == 'darwin':
        digit = DIGIT_CODES.get(event.nativeVirtualKey())
    if digit is None and Qt.Key_0 <= event.key() <= Qt.Key_9:
        digit = int(event.key()) - int(Qt.Key_0)
    if digit is None:
        return None
    return f'shift+{digit}' if modifiers & Qt.ShiftModifier else str(digit)


class CameraKeyButton(QPushButton):
    """Set…: clicked, it waits for a camera key on the keyboard; Escape, another click or a click elsewhere
    ends the wait."""

    caught = Signal(str)
    waiting_text = CAMERA_WAITING
    catch = staticmethod(camera_key)  # a key press -> what it stands for, or None

    def __init__(self):
        super().__init__(BUTTON_SET)
        self.setCheckable(True)
        self.setStyleSheet(READS_BUTTON)
        self.setFocusPolicy(Qt.StrongFocus)  # on the Mac a button takes no focus by itself
        self.toggled.connect(self._waits)

    def _waits(self, waiting):
        self.setText(self.waiting_text if waiting else BUTTON_SET)
        if waiting:
            self.setFocus()

    def event(self, event):
        if event.type() == QEvent.ShortcutOverride and self.isChecked():
            event.accept()  # the key is for here, not a shortcut of the window's
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if not self.isChecked():
            super().keyPressEvent(event)
            return
        if event.key() == Qt.Key_Escape:
            self.setChecked(False)
            return
        key = self.catch(event)
        if key is not None:
            self.setChecked(False)
            self.caught.emit(key)

    def focusOutEvent(self, event):
        self.setChecked(False)
        super().focusOutEvent(event)

    def hideEvent(self, event):
        self.setChecked(False)
        super().hideEvent(event)


class NamesKeyButton(CameraKeyButton):
    """Set… for the names above the cars' key: any key but Escape and the modifiers alone (chosen_key)."""

    waiting_text = NAMES_KEY_WAITING
    catch = staticmethod(chosen_key)


class ControllerSetButton(QPushButton):
    """Set… for a controller button: on while it waits for a press; Escape stops it, as another click does (the user,
    2026-12-23: Escape did nothing). `clicked` tells either way."""

    def __init__(self):
        super().__init__(BUTTON_SET)
        self.setCheckable(True)
        self.setStyleSheet(READS_BUTTON)
        self.setFocusPolicy(Qt.StrongFocus)  # on the Mac a button takes no focus by itself
        self.clicked.connect(self._take_keys)

    def _take_keys(self, waiting):
        if waiting:
            self.setFocus()  # so Escape comes here

    def event(self, event):
        if event.type() == QEvent.ShortcutOverride and self.isChecked() and event.key() == Qt.Key_Escape:
            event.accept()  # for here, not a shortcut of the window's
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if self.isChecked() and event.key() == Qt.Key_Escape:
            self.click()
            return
        super().keyPressEvent(event)


class Swatch(QPushButton):
    """A colour button; shows a ring when it is the chosen one."""

    def __init__(self, color):
        super().__init__()
        self.color = color
        self.chosen = False
        self.setFixedSize(SWATCH, SWATCH)
        self.setToolTip(color)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(3, 3, -3, -3)
        # A checked background shows how see-through an outline colour is.
        painter.setPen(Qt.NoPen)
        for i in range(2):
            for j in range(2):
                painter.setBrush(QColor(150, 150, 150) if (i + j) % 2 else QColor(90, 90, 90))
                half = rect.width() / 2
                painter.drawRect(QRectF(rect.x() + i * half, rect.y() + j * half, half, half))
        painter.setBrush(_qcolor(self.color))
        painter.setPen(QPen(QColor(0, 0, 0, 120), 1))
        painter.drawRoundedRect(rect, 3, 3)
        if self.chosen:  # a light blue ring around it, visible on every colour
            painter.setPen(QPen(QColor(*CHOSEN_RING), 2.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 5, 5)
        painter.end()


TINT_LABEL = 'Tint strength'


def tint_text(value):
    """The tint strength as the settings window shows it beside its slider."""
    return 'as made' if value == TINT_DEFAULT else f'{value}%'


class SettingsWindow(QWidget):
    """Colours for text, highlight and outline; all sections bigger or smaller; the options
    for the whole HUD; when the blue flag and the proximity radar show; how often a race is
    read (where one can be); reset."""

    theme_changed = Signal(object)  # the new Theme
    resize_requested = Signal(float)  # factor for every section's size
    blue_seconds_changed = Signal(float)
    radar_seconds_changed = Signal(float)
    reads_changed = Signal(int)
    tint_changed = Signal(int)  # the tint strength, 0 (clear) to 100 (solid), TINT_DEFAULT as designed
    option_changed = Signal(str, bool)  # an option's key (see `options`), on or off
    # Colour-blind friendly colours: 'off', 'all' or 'chosen' (hud.COLOUR_BLIND_MODES), and the sections chosen.
    colour_blind_changed = Signal(str, tuple)
    about_requested = Signal()  # About: the app's name and version
    key_access_requested = Signal()  # the Mac's Accessibility settings (KEY_ACCESS_BUTTON)
    font_chosen = Signal(str)  # a font family from customization/fonts, '' for the system's
    style_chosen = Signal(str)  # the global HUD style's name (turbohud.core.styles)
    fonts_folder_requested = Signal()  # Fonts folder...: open customization/fonts
    add_font_requested = Signal()  # Add font...: pick a font file, copied into customization/fonts
    narrow_button_wanted = Signal(bool)  # the next controller button pressed is the one; False: no longer
    narrow_button_cleared = Signal()
    names_key_caught = Signal(str)  # the names above the cars' keyboard key ('vk:78:N')
    names_key_cleared = Signal()
    names_button_wanted = Signal(
        bool
    )  # their controller button: the next one pressed is it; False: no longer
    names_button_cleared = Signal()
    camera_chosen = Signal(str, str)  # 'spectating', 'recording' or 'soccer', the camera key or NO_CAMERA
    rumble_changed = Signal(int)  # the rumble's strength in percent
    rumble_tried = Signal()
    closed = Signal()

    focusable = True  # it takes clicks on its buttons

    def __init__(
        self,
        native,
        flags,
        theme,
        blue_seconds=2.0,
        radar_seconds=0.5,
        reads_per_second=None,
        options=(),
        colours=None,
        hud_style=CLASSIC,
        tint_strength=TINT_DEFAULT,
        narrow_button=None,
        cameras=None,
        names_key=None,
        names_button=None,
        rumble_strength=None,
    ):
        """`options` are tick boxes for the whole HUD: (key, label, on, tooltip) each; a
        change says its key through option_changed. `colours`: (mode, chosen sections, [(name, label)
        of each section that can have colour-blind friendly colours]) for the Colours tab, or None. `narrow_button`:
        the name of the controller button for the narrow view, '' for none; None where no controller is read.
        `cameras`: the camera keys for spectating, for recordings and for Soccer (or NO_CAMERA), or None where no key can be pressed.
        `rumble_strength`: the controller rumble's, in percent, or None where there is none."""
        super().__init__(None, flags)
        self.native = native
        self.flags = flags
        self.theme = theme
        self.class_sheet = None  # made when first opened (open_class_sheet)
        self.setWindowTitle('TurboHUD - Settings')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setStyleSheet('QLabel { color: white; }')
        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.addWidget(QLabel('<b>TurboHUD - Settings</b>'))
        self.doubled = []  # what TurboHUD's window has on its own Look page (embed)
        listed = {key: (label, on, tip) for key, label, on, tip in options}
        self.options = {}
        self.camera_buttons = {}
        # Tabs, as move mode's panel has (asked for by the user on 2026-11-21: a tidier window): each a
        # column of headings, in the order a player looks for them.
        self.tabs = QTabWidget()
        self.tabs.tabBar().setDrawBase(False)
        self.tabs.setStyleSheet(TAB_STYLE)
        outer.addWidget(self.tabs)

        look = self._tab('Look', 'Text colours, size and font, and how the sections look')
        # The HUD style (asked for by the user on 2026-12-06): TurboHUD's own look or a modern one, for
        # every section without a style of its own (each section's Style in move mode).
        style_heading = self._heading('HUD style')
        look.addWidget(style_heading)
        self.style_choice = Dropdown()
        for name, style in STYLES.items():
            self.style_choice.addItem(style.label, name)
            self.style_choice.setItemData(self.style_choice.count() - 1, STYLE_TIPS[name], Qt.ToolTipRole)
        self.style_choice.setToolTip(
            'How every section looks, where it has no style of its own (Style in move mode, to mix them)'
        )
        self.style_choice.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.set_hud_style(hud_style)
        self.style_choice.currentIndexChanged.connect(
            lambda index: self.style_chosen.emit(self.style_choice.itemData(index))
        )
        style_label = QLabel('Style:')
        look.addLayout(self._row(style_label, self.style_choice))
        size_heading = self._heading('Text')
        look.addWidget(size_heading)
        smaller, bigger = QPushButton('Smaller'), QPushButton('Bigger')
        smaller.clicked.connect(lambda: self.resize_requested.emit(1 / SIZE_STEP))
        bigger.clicked.connect(lambda: self.resize_requested.emit(SIZE_STEP))
        self.size_row = (
            QWidget()
        )  # one widget: TurboHUD's window has it beside its own text size (adopt_settings)
        sizes = self._row(QLabel('All sections:'), smaller, bigger)
        sizes.setContentsMargins(0, 0, 0, 0)
        self.size_row.setLayout(sizes)
        look.addWidget(self.size_row)
        # The player's own fonts (asked for by the user on 2026-11-16): those in customization/fonts.
        self.font_choice = Dropdown()
        self.font_choice.setToolTip(
            'The font of every section: one of yours from the fonts folder, or the system font'
        )
        self.font_choice.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.font_choice.currentIndexChanged.connect(self._font_picked)
        # Add font... opens a file window above TurboHUD's; the folder opens in the system's file
        # manager, beneath TurboHUD's windows, so that one first closes this window and leaves move
        # mode (reported by the user on 2026-11-17).
        add = QPushButton('Add font...')
        add.setToolTip('Choose a font file (.ttf, .otf): it is copied into the fonts folder and used at once')
        add.clicked.connect(self.add_font_requested)
        folder = QPushButton('Fonts folder...')
        folder.setToolTip(
            'Open the fonts folder, to add or delete font files; this window closes and move mode ends,'
            ' so the folder can be seen'
        )
        folder.clicked.connect(self.fonts_folder_requested)
        font_label = QLabel('Font:')
        look.addLayout(self._row(font_label, self.font_choice, add, folder))
        self.doubled += [
            style_heading,
            style_label,
            self.style_choice,
            size_heading,
            font_label,
            self.font_choice,
            add,
            folder,
        ]
        self.set_fonts({}, '')
        if any(key in listed for key in GROUPS['look']):
            look.addWidget(self._heading('Sections'))
            self._boxes(look, listed, GROUPS['look'])
        # How strong the tint behind the sections is, the styles' panels too (asked for by the user on
        # 2026-12-06): the middle as designed, left clear, right solid. In whole percent (the user, 2026-12-07: 5%
        # steps only were too coarse): dragged, the arrow keys and the - and + buttons by 1, a click beside the
        # handle and Page Up/Down by TINT_STEP.
        self.tint_slider = QSlider(Qt.Horizontal)
        self.tint_slider.setRange(0, 100)
        self.tint_slider.setSingleStep(1)
        self.tint_slider.setPageStep(TINT_STEP)
        self.tint_slider.setTickInterval(TINT_DEFAULT)
        self.tint_slider.setTickPosition(QSlider.TicksBelow)
        self.tint_slider.setValue(tint_strength)
        self.tint_slider.setToolTip(
            "How strong the tint behind the sections and the HUD styles' panels is: in the middle as they"
            ' were made, to the left lighter (clear at the end), to the right darker (solid at the end)'
        )
        self.tint_label = QLabel(tint_text(tint_strength))
        self.tint_slider.valueChanged.connect(self._tint_moved)
        self.tint_buttons = {}
        for step, text, tip in ((-1, '−', 'Lighter by 1%'), (1, '+', 'Darker by 1%')):
            button = QPushButton(text)
            button.setToolTip(tip)
            # Its own width: one set here, before the window's style gave it its padding, left no room for the
            # sign (seen on 2026-12-15: two empty buttons).
            button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            button.setAutoRepeat(True)  # held: on by 1% at a time
            button.clicked.connect(
                lambda _=False, step=step: self.tint_slider.setValue(self.tint_slider.value() + step)
            )
            self.tint_buttons[step] = button
        look.addLayout(
            self._row(
                QLabel(TINT_LABEL + ':'),
                self.tint_buttons[-1],
                self.tint_slider,
                self.tint_buttons[1],
                self.tint_label,
            )
        )
        look.addStretch()

        self.colour_boxes = {}
        self.colour_buttons = {}
        tab = self._tab(
            'Colours',
            "Text colours, colour-blind friendly colours, and TSU's Legacy colours for the car sections",
        )
        self._text_colours(tab)
        if colours is not None:
            self._colour_blind(tab, *colours)
        if any(key in listed for key in GROUPS['colours']):
            tab.addWidget(self._heading('TSU Legacy colours'))
            self._boxes(tab, listed, GROUPS['colours'])
            tab.addLayout(self._legacy_swatches())
        tab.addStretch()

        sections = self._tab('Sections', 'Standings, nearby cars, the radar, flags and the other sections')
        # Each section's options in a block of its own, under its name: move mode's panel puts each block on its
        # section's card (asked for by the user on 2026-12-09); one whose section has no card stays here.
        self.section_options = {}  # section name -> (its heading, its block)

        def block(name):
            if name not in self.section_options:
                heading = self._heading(OPTION_SECTIONS[name])
                holder = QWidget()
                column = QVBoxLayout(holder)
                column.setContentsMargins(0, 0, 0, 0)
                sections.addWidget(heading)
                sections.addWidget(holder)
                self.section_options[name] = (heading, holder)
            return self.section_options[name][1].layout()

        for section, prefix in (('laptimes', ''), ('arenatimes', ARENA_PREFIX)):
            standings = [prefix + key for key in GROUPS['standings'] if prefix + key in listed]
            column_keys = [key for key in listed if key.startswith(prefix + 'column_')]
            narrow_keys = [key for key in listed if key.startswith(prefix + 'narrow_')]
            if standings or column_keys:
                here = block(section)
                self._boxes(here, listed, standings)
                if column_keys:
                    # Rows of COLUMNS_PER_ROW under their label, so the window keeps its width as columns are
                    # added (and the label takes no column of its own: on the Standings' card it left a wide gap,
                    # 2026-12-09). The narrow view's columns below, under its own on/off tick.
                    grid = QGridLayout()
                    grid.setHorizontalSpacing(14)
                    grid.addWidget(QLabel('Columns:'), 0, 0, 1, COLUMNS_PER_ROW)
                    first = self._column_rows(grid, listed, column_keys, 1)
                    if narrow_keys and prefix + 'standings_narrow' in listed:
                        narrow = self._box(prefix + 'standings_narrow', *listed[prefix + 'standings_narrow'])
                        grid.addWidget(narrow, first, 0, 1, COLUMNS_PER_ROW)
                        self._column_rows(grid, listed, narrow_keys, first + 1)
                    grid.setColumnStretch(COLUMNS_PER_ROW, 1)
                    here.addLayout(grid)
                    if narrow_button is not None and not prefix:  # one button for both
                        self._button_rows(here, narrow_button)
            self._follow_needs()
        for key in GROUPS['sections']:
            if key in listed:
                self._boxes(block(OPTION_OF[key]), listed, (key,))
        here = block('radar')
        if 'radar_cockpit_only' in listed:
            here.addLayout(self._camera_row(*listed['radar_cockpit_only']))
        self._boxes(here, listed, GROUPS['radar'])
        self.radar_seconds = self._seconds_box(radar_seconds, RADAR_SECONDS, self.radar_seconds_changed)
        self.radar_seconds.setToolTip('How far ahead of or behind you a car shows the radar')
        here.addLayout(self._row(QLabel('Shows a car within:'), self.radar_seconds))
        if any(key in listed for key in GROUPS['flags']):
            self._boxes(block('yellowflag'), listed, GROUPS['flags'])
        self.blue_seconds = self._seconds_box(blue_seconds, BLUE_SECONDS, self.blue_seconds_changed)
        self.blue_seconds.setToolTip('How far behind you a car about to lap you shows the blue flag')
        block('blueflag').addLayout(self._row(QLabel('Shows for a car within:'), self.blue_seconds))
        sections.addStretch()

        # Anything not placed above (a new option) still shows, in the last tab.
        app_keys = [key for group in GENERAL_HEADINGS for key in GROUPS[group] if key in listed]
        rest = [
            key
            for key in listed
            if key not in self.options and key not in ('radar_cockpit_only', *RUMBLE_OPTIONS, *app_keys)
        ]
        self.read_buttons = {}
        rumbles = rumble_strength is not None
        if rest or app_keys or rumbles or reads_per_second is not None or cameras is not None:
            general = self._tab(
                GENERAL_TAB, 'TurboHUD itself, names above the cars, cameras, Soccer, the controller and more'
            )
            key_access = getattr(native, 'show_key_access', None) and any(
                key in app_keys for key in KEY_ACCESS_KEYS
            )
            if cameras is not None:
                self.camera_keys = {}  # 'spectating', 'recording' or 'soccer' -> (the key's label, Set…, Clear)

            def group(name, more=False):
                """The options of GROUPS[`name`] under their heading, which shows without them where there is `more`."""
                keys = [key for key in GROUPS[name] if key in listed]
                if keys or more:
                    general.addWidget(self._heading(GENERAL_HEADINGS[name]))
                    self._boxes(general, listed, keys)

            group('app', key_access)
            if key_access:
                general.addLayout(self._key_access_row(native))
            group('names')
            if 'car_names' in app_keys and (names_key is not None or names_button is not None):
                self._names_rows(general, names_key, names_button)
            group('watching', cameras is not None)
            if cameras is not None:
                self._camera_key_rows(general, cameras, ('spectating', 'recording'))
            group('soccer', cameras is not None)
            if cameras is not None:
                self._camera_key_rows(general, cameras, ('soccer',))
                self.whole_pitch = QLabel(WHOLE_PITCH_NOTE)
                self.whole_pitch.setWordWrap(True)  # else the widest line of the page
                self.whole_pitch.setToolTip(WHOLE_PITCH_TIP)
                general.addWidget(self.whole_pitch)
            if rumbles:
                general.addWidget(self._heading(RUMBLE_HEADING))
                self._boxes(general, listed, tuple(key for key in RUMBLE_OPTIONS if key in listed))
                general.addLayout(self._rumble_row(rumble_strength))
            group('messages')
            group('starting')
            if reads_per_second is not None:
                general.addWidget(self._heading('Reading the race'))
                general.addLayout(self._reads_row(reads_per_second))
            if rest:
                general.addWidget(self._heading('More'))
                self._boxes(general, listed, rest)
            general.addStretch()
        row = QHBoxLayout()
        close = QPushButton('Close')
        close.clicked.connect(self.close_window)
        # Without the three dots (asked for by the user on 2026-11-20), as the move-mode panel's buttons.
        classes = QPushButton('Car classes')
        classes.setToolTip('Every car class a clan tag can name, in its colour')
        classes.clicked.connect(self.open_class_sheet)
        about = QPushButton('About')
        about.setToolTip("TurboHUD's name and version")
        about.clicked.connect(self.about_requested)
        row.addWidget(classes)
        row.addWidget(about)
        row.addStretch()
        row.addWidget(close)
        outer.addLayout(row)
        self.show_chosen()
        self.adjustSize()

    def embed(self):
        """Its tabs taken in as pages of TurboHUD's window (window.MovePanel.adopt_settings, since 2026-12-08):
        the HUD style and the font are on that window's own Look page, so they go here."""
        for widget in self.doubled:
            widget.hide()

    def set_hud_style(self, name):
        """Show the global HUD style, saying nothing back."""
        index = self.style_choice.findData(name)
        if index >= 0 and index != self.style_choice.currentIndex():
            self.style_choice.blockSignals(True)
            self.style_choice.setCurrentIndex(index)
            self.style_choice.blockSignals(False)

    def set_fonts(self, families, chosen):
        """Offer `families` ({family: file name}) and the system font, `chosen` ('' for the system's)
        picked; a chosen family no longer there is listed as missing."""
        self.font_choice.blockSignals(True)
        self.font_choice.clear()
        self.font_choice.addItem(SYSTEM_FONT, '')
        for family, file in families.items():
            self.font_choice.addItem(family, family)
            self.font_choice.setItemData(self.font_choice.count() - 1, file, Qt.ToolTipRole)
        if chosen and chosen not in families:
            self.font_choice.addItem(f'{chosen} (missing)', chosen)
        self.font_choice.setCurrentIndex(max(self.font_choice.findData(chosen), 0))
        self.font_choice.blockSignals(False)

    def _font_picked(self, index):
        family = self.font_choice.itemData(index)
        if family is not None:
            self.font_chosen.emit(family)

    def _tab(self, name, tip):
        """A new tab named `name`: its column, to fill from the top."""
        page = QWidget()
        # The page alone see-through: a rule without a selector reached its buttons, drop-down and
        # number boxes too, leaving their dark text on the window's navy on Linux (reported by the
        # user on 2026-11-28), while Close beneath the tabs kept its button face.
        page.setObjectName(TAB_PAGE)
        page.setStyleSheet(f'#{TAB_PAGE} {{ background: transparent; }}')
        column = QVBoxLayout(page)
        column.setContentsMargins(2, 0, 2, 0)
        column.setSpacing(6)
        self.tabs.addTab(page, name)
        self.tabs.setTabToolTip(self.tabs.count() - 1, tip)
        return column

    @staticmethod
    def _row(*widgets):
        """`widgets` side by side from the left."""
        row = QHBoxLayout()
        for widget in widgets:
            row.addWidget(widget)
        row.addStretch()
        return row

    def _text_colours(self, column):
        """The text, highlight and outline colours, on the Colours tab since 2026-12-24 (the user: every colour in one
        place)."""
        column.addWidget(self._heading('Text colours'))
        grid = QGridLayout()
        self.swatches = {}
        for row, (label, field, colors) in enumerate(COLOURS):
            grid.addWidget(QLabel(label), row, 0)
            line = QHBoxLayout()
            buttons = []
            for color in colors:
                button = Swatch(color)
                button.clicked.connect(lambda _checked=False, f=field, c=color: self.choose(f, c))
                line.addWidget(button)
                buttons.append(button)
            line.addStretch()
            grid.addLayout(line, row, 1)
            self.swatches[field] = buttons
        column.addLayout(grid)
        reset = QPushButton('Reset colours')
        reset.setToolTip('Text, highlight and outline back to TurboHUD\'s own')
        reset.clicked.connect(self.reset)
        column.addLayout(self._row(reset))

    def _colour_blind(self, column, mode, chosen, sections):
        """Colour-blind friendly colours as Off, All sections or Chosen sections, with a tick for each section
        (asked for by the user on 2026-11-21: for all of them or for the ones chosen)."""
        column.addWidget(self._heading('Colour-blind friendly colours'))
        group = QButtonGroup(self)
        buttons = []
        for key, text, about in COLOUR_BLIND_CHOICES:
            button = QPushButton(text)
            button.setCheckable(True)
            button.setChecked(key == mode)
            button.setStyleSheet(READS_BUTTON)
            button.setToolTip(about)
            group.addButton(button)
            button.clicked.connect(lambda _checked=False: self._colour_blind_picked())
            self.colour_buttons[key] = button
            buttons.append(button)
        column.addLayout(self._row(*buttons))
        note = QLabel(COLOUR_BLIND_NOTE)
        note.setWordWrap(True)
        note.setStyleSheet(f'color: {HEADING};')
        column.addWidget(note)
        self.colour_ticks = QWidget()  # shown only with Chosen sections (_follow_colour_blind)
        grid = QGridLayout(self.colour_ticks)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(14)
        for index, (name, label) in enumerate(sections):
            box = readable_tick(QCheckBox(label))
            box.setStyleSheet(f'QCheckBox {{ color: white; }} QCheckBox:disabled {{ color: {UNUSABLE}; }}')
            box.setChecked(name in chosen)
            box.setToolTip(f'{label} in colour-blind friendly colours (with Chosen sections)')
            box.toggled.connect(lambda _checked: self._colour_blind_picked())
            row, place = divmod(index, SECTIONS_PER_ROW)
            grid.addWidget(box, row, place)
            self.colour_boxes[name] = box
        grid.setColumnStretch(SECTIONS_PER_ROW, 1)
        column.addWidget(self.colour_ticks)
        self._follow_colour_blind()

    def colour_blind(self):
        """(mode, chosen sections) as the Colours tab shows them."""
        mode = next((key for key, button in self.colour_buttons.items() if button.isChecked()), 'off')
        return mode, tuple(name for name, box in self.colour_boxes.items() if box.isChecked())

    def _follow_colour_blind(self):
        """The section ticks there only with Chosen sections (their ticks kept): greyed out before, 42 of them in the
        way of what the page is for (the user, 2026-12-24)."""
        self.colour_ticks.setVisible(self.colour_blind()[0] == 'chosen')

    def _colour_blind_picked(self):
        self._follow_colour_blind()
        self.colour_blind_changed.emit(*self.colour_blind())

    @staticmethod
    def _legacy_swatches():
        """TSU's colours, to see what Legacy colours draws: each value's name on its colour."""
        row = QHBoxLayout()
        for kind, colour in LEGACY_BARS.items():
            label = QLabel(kind.capitalize())
            label.setStyleSheet(f'background: {colour}; color: white; border-radius: 4px; padding: 2px 10px;')
            label.setToolTip(f"TSU's {kind} colour, {colour}")
            row.addWidget(label)
        row.addStretch()
        return row

    def _column_rows(self, grid, listed, keys, first):
        """The tick boxes `keys` in `grid`'s rows from `first`, COLUMNS_PER_ROW a row below their label's
        row; the row after them."""
        for index, key in enumerate(keys):
            row, place = divmod(index, COLUMNS_PER_ROW)
            grid.addWidget(self._box(key, *listed[key]), first + row, place)
        return first + -(-len(keys) // COLUMNS_PER_ROW)

    @staticmethod
    def _heading(text):
        label = QLabel(f'<small><b>{text.upper()}</b></small>')
        label.setStyleSheet(f'color: {HEADING}; padding-top: 6px;')
        return label

    def _box(self, key, label, on, tip):
        box = readable_tick(QCheckBox(label))
        box.setStyleSheet(f'QCheckBox {{ color: white; }} QCheckBox:disabled {{ color: {UNUSABLE}; }}')
        box.setChecked(on)
        box.setToolTip(tip)
        box.setProperty('tip', tip)  # its own tooltip, back once what it needs is on (_follow_needs)
        box.toggled.connect(lambda checked, k=key: self.option_changed.emit(k, checked))
        box.toggled.connect(lambda _checked: self._follow_needs())
        self.options[key] = box
        return box

    def _follow_needs(self):
        """Grey out each option whose NEEDS is off (keeping its tick), with NEEDS_TIP as its tooltip."""
        for key, needed in NEEDS.items():
            box, other = self.options.get(key), self.options.get(needed)
            if box is None or other is None:
                continue
            usable = other.isChecked()
            box.setEnabled(usable)
            box.setToolTip(box.property('tip') if usable else NEEDS_TIP)

    def _boxes(self, layout, listed, keys):
        for key in keys:
            if key in listed and key not in self.options:
                layout.addWidget(self._box(key, *listed[key]))

    def _key_access_row(self, native):
        """The Mac: Accessibility settings, and whether macOS lets TurboHUD press keys now."""
        button = QPushButton(KEY_ACCESS_BUTTON)
        button.setToolTip(KEY_ACCESS_TIP)
        button.clicked.connect(self.key_access_requested)
        self.key_access_button = button
        given = native.key_access() if hasattr(native, 'key_access') else None
        state = QLabel('Keys for TSU: allowed' if given else 'Keys for TSU: not allowed yet')
        state.setStyleSheet(f'color: {HEADING};')
        self.key_access_state = state
        return self._row(button, state)

    def _camera_row(self, _label, cockpit_only, tip):
        """The radar's cameras as a choice of two: in the cockpit cameras only, or in every
        camera, the views from behind the car too (radar_cockpit_only)."""
        row = QHBoxLayout()
        row.addWidget(QLabel('Show in:'))
        group = QButtonGroup(self)
        for only, text, about in CAMERA_CHOICES:
            button = QPushButton(text)
            button.setCheckable(True)
            button.setChecked(only == cockpit_only)
            button.setStyleSheet(READS_BUTTON)
            button.setToolTip(about)
            group.addButton(button)
            button.clicked.connect(
                lambda _checked=False, o=only: self.option_changed.emit('radar_cockpit_only', o)
            )
            row.addWidget(button)
            self.camera_buttons[only] = button
        row.addStretch()
        return row

    def _button_rows(self, column, name):
        """The controller button for the narrow view: its name, Set… and Clear."""
        label = QLabel(BUTTON_LABEL + ':')
        label.setToolTip(BUTTON_TIP)
        column.addWidget(label)
        self.narrow_button = QLabel()
        self.narrow_button_set = ControllerSetButton()
        self.narrow_button_set.setToolTip(BUTTON_TIP)
        self.narrow_button_set.clicked.connect(self._narrow_button_clicked)
        self.narrow_button_clear = QPushButton(BUTTON_CLEAR)
        self.narrow_button_clear.setStyleSheet(READS_BUTTON)
        self.narrow_button_clear.setToolTip('No controller button for the narrow view')
        self.narrow_button_clear.clicked.connect(lambda _checked=False: self.narrow_button_cleared.emit())
        column.addLayout(self._row(self.narrow_button, self.narrow_button_set, self.narrow_button_clear))
        self.show_narrow_button(name)

    def _names_rows(self, column, key, button):
        """The names above the cars' keyboard key (None: not offered) and controller button (None: none read), each its
        name, Set… and Clear."""
        grid = QGridLayout()
        self.names_key = self.names_button = None
        if key is not None:
            label = QLabel(NAMES_KEY_LABEL + ':')
            label.setToolTip(NAMES_KEY_TIP)
            self.names_key = (QLabel(), NamesKeyButton(), QPushButton(BUTTON_CLEAR))
            shown, choose, clear = self.names_key
            choose.setToolTip(NAMES_KEY_TIP)
            choose.caught.connect(self.names_key_caught.emit)
            clear.setStyleSheet(READS_BUTTON)
            clear.setToolTip('No key for the names above the cars')
            clear.clicked.connect(lambda _checked=False: self.names_key_cleared.emit())
            for place, widget in enumerate((label, shown, choose, clear)):
                grid.addWidget(widget, 0, place)
            self.show_names_key(key)
        if button is not None:
            label = QLabel(NAMES_BUTTON_LABEL + ':')
            label.setToolTip(NAMES_BUTTON_TIP)
            self.names_button = (QLabel(), ControllerSetButton(), QPushButton(BUTTON_CLEAR))
            shown, choose, clear = self.names_button
            choose.setToolTip(NAMES_BUTTON_TIP)
            choose.clicked.connect(self._names_button_clicked)
            clear.setStyleSheet(READS_BUTTON)
            clear.setToolTip('No controller button for the names above the cars')
            clear.clicked.connect(lambda _checked=False: self.names_button_cleared.emit())
            for place, widget in enumerate((label, shown, choose, clear)):
                grid.addWidget(widget, 1, place)
            self.show_names_button(button)
        grid.setColumnStretch(4, 1)
        column.addLayout(grid)

    def _names_button_clicked(self, waiting):
        self.names_button[1].setText(BUTTON_WAITING if waiting else BUTTON_SET)
        self.names_button_wanted.emit(waiting)

    def show_names_key(self, name):
        """The names' keyboard key chosen ('' for none); says nothing back."""
        if getattr(self, 'names_key', None) is not None:
            shown, choose, clear = self.names_key
            shown.setText(name or BUTTON_NONE)
            choose.setChecked(False)
            clear.setEnabled(bool(name))

    def show_names_button(self, name):
        """The names' controller button chosen ('' for none), no longer waiting for one; says nothing back."""
        if getattr(self, 'names_button', None) is not None:
            shown, choose, clear = self.names_button
            shown.setText(name or BUTTON_NONE)
            choose.setChecked(False)
            choose.setText(BUTTON_SET)
            clear.setEnabled(bool(name))

    def _narrow_button_clicked(self, waiting):
        self.narrow_button_set.setText(BUTTON_WAITING if waiting else BUTTON_SET)
        self.narrow_button_wanted.emit(waiting)

    def show_narrow_button(self, name):
        """The button chosen ('' for none), no longer waiting for one; says nothing back."""
        self.narrow_button.setText(name or BUTTON_NONE)
        self.narrow_button_set.setChecked(False)
        self.narrow_button_set.setText(BUTTON_SET)
        self.narrow_button_clear.setEnabled(bool(name))

    def _camera_key_rows(self, column, keys, wanted):
        """TSU's camera key for each of CAMERA_ROWS `wanted`, of `keys` for all of them: its name, Set… and Clear."""
        grid = QGridLayout()
        for row, ((which, label, when), key) in enumerate(zip(CAMERA_ROWS, keys)):
            if which not in wanted:
                continue
            tip = CAMERA_TIP.format(when=when, usual=CAMERA_USUAL.get(which, 'Shift+5'))
            name, chosen, choose, clear = (
                QLabel(label + ':'),
                QLabel(),
                CameraKeyButton(),
                QPushButton(BUTTON_CLEAR),
            )
            clear.setStyleSheet(READS_BUTTON)
            for widget in (name, chosen, choose):
                widget.setToolTip(tip)
            clear.setToolTip('TurboHUD presses no camera key')
            choose.caught.connect(lambda key, which=which: self._camera_chosen(which, key))
            clear.clicked.connect(lambda _checked=False, which=which: self._camera_chosen(which, NO_CAMERA))
            for place, widget in enumerate((name, chosen, choose, clear)):
                grid.addWidget(widget, row, place)
            self.camera_keys[which] = (chosen, choose, clear)
            self._show_camera(which, key)
        grid.setColumnStretch(4, 1)
        column.addLayout(grid)

    def _rumble_row(self, strength):
        """The rumble's strength, and a try of it."""
        self.rumble_slider = QSlider(Qt.Horizontal)
        self.rumble_slider.setRange(STRENGTH_LEAST, 100)
        self.rumble_slider.setPageStep(10)
        self.rumble_slider.setValue(strength)
        self.rumble_slider.setToolTip('How strongly the controller rumbles')
        self.rumble_label = QLabel(f'{strength}%')
        self.rumble_slider.valueChanged.connect(self._rumble_moved)
        self.rumble_try = QPushButton(RUMBLE_TRY)
        self.rumble_try.setToolTip('Every controller feels a curb for a second, then terrain')
        self.rumble_try.clicked.connect(self.rumble_tried)
        box = self.options.get('rumble')
        self.rumble_try.setEnabled(box is not None and box.isChecked())
        return self._row(
            QLabel(RUMBLE_STRENGTH + ':'), self.rumble_slider, self.rumble_label, self.rumble_try
        )

    def _rumble_moved(self, value):
        self.rumble_label.setText(f'{value}%')
        self.rumble_changed.emit(value)

    def _camera_chosen(self, which, key):
        self._show_camera(which, key)
        self.camera_chosen.emit(which, key)

    def _show_camera(self, which, key):
        chosen, _choose, clear = self.camera_keys[which]
        chosen.setText(key_label(key))
        clear.setEnabled(key != NO_CAMERA)

    def _reads_row(self, chosen):
        """Buttons rather than a drop-down, whose list would be one more window."""
        row = QHBoxLayout()
        row.addWidget(QLabel('Race reads a second:'))
        group = QButtonGroup(self)
        for reads in READS_PER_SECOND:
            button = QPushButton(str(reads))
            button.setCheckable(True)
            button.setChecked(reads == chosen)
            button.setStyleSheet(READS_BUTTON)
            button.setToolTip(
                'Fewer reads ask less of the game; the delta and the track map move less smoothly'
            )
            group.addButton(button, reads)
            row.addWidget(button)
            self.read_buttons[reads] = button
        group.idClicked.connect(self.reads_changed)
        row.addStretch()
        return row

    @staticmethod
    def _seconds_box(value, limits, changed):
        low, high, step = limits
        box = QDoubleSpinBox()
        box.setRange(low, high)
        box.setSingleStep(step)
        box.setDecimals(1)
        box.setSuffix(' s')
        box.setValue(value)
        box.setKeyboardTracking(False)  # the time typed, not each digit on the way
        box.valueChanged.connect(changed)
        return box

    def _tint_moved(self, value):
        self.tint_label.setText(tint_text(value))
        self.tint_changed.emit(value)

    def set_option(self, key, on):
        """Show an option changed elsewhere (the menu, the panel), saying nothing back."""
        if key == 'rumble' and 'rumble' in self.options:
            self.rumble_try.setEnabled(on)
        if key == 'radar_cockpit_only' and self.camera_buttons:
            self.camera_buttons[bool(on)].setChecked(True)  # a button group: the other goes off
            return
        box = self.options.get(key)
        if box is not None and box.isChecked() != on:
            box.blockSignals(True)
            box.setChecked(on)
            box.blockSignals(False)
            self._follow_needs()  # its signals were held: the options that need it follow here

    def choose(self, field, color):
        self.theme = replace(self.theme, **{field: color})
        self.show_chosen()
        self.theme_changed.emit(self.theme)

    def reset(self):
        defaults = Theme()
        self.theme = replace(
            self.theme,
            text_color=defaults.text_color,
            accent_color=defaults.accent_color,
            outline_color=defaults.outline_color,
        )
        self.show_chosen()
        self.theme_changed.emit(self.theme)

    def show_chosen(self):
        for field, buttons in self.swatches.items():
            current = getattr(self.theme, field).lower()
            for button in buttons:
                button.chosen = button.color.lower() == current
                button.update()

    def open_class_sheet(self):
        """The class sheet beside this window: on its right, or on its left where the screen
        ends; it stays open until closed."""
        from turbohud.overlay.class_sheet import ClassSheet

        if self.class_sheet is None:
            self.class_sheet = ClassSheet(self.native, self.flags)
        sheet = self.class_sheet
        anchor = self.frameGeometry().getRect()
        screen = self.screen().availableGeometry().getRect() if self.screen() is not None else anchor
        sheet.show_at(*beside((sheet.width(), sheet.height()), anchor, screen))

    def mousePressEvent(self, event):
        # Dragged by its background, out of the way of a section if need be.
        if event.button() == Qt.LeftButton and self.windowHandle() is not None:
            self.windowHandle().startSystemMove()

    def show_at(self, x, y):
        self.move(x, y)
        self.show()
        log.info('settings: %s', self.native.raise_window(self))

    def close_window(self):
        self.hide()
        self.closed.emit()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(120, 170, 230), 2))
        painter.setBrush(QColor(15, 30, 55, 235))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        painter.end()
