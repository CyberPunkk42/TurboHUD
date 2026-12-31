"""The HUD's windows: one per section, frameless, transparent and always on top, and the
small panel that shows in move mode.

Locked, a section lets every click through and shows only its content. In move mode it
gets a tint, can be dragged, and resized at its corner, which scales its content. A text
section's box fits closely round its text, so its name shows only when the pointer rests
on it; the others show their name. The panel says what to do, shows or hides sections, and locks or quits.
"""

import contextlib
import dataclasses
import functools
import logging
import math
import sys
import textwrap
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path
from typing import ClassVar

from PySide6.QtCore import (
    QEvent,
    QFile,
    QObject,
    QPointF,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTemporaryDir,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QIcon,
    QImage,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QAbstractSlider,
    QAbstractSpinBox,
    QApplication,
    QBoxLayout,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QScrollBar,
    QSizeGrip,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QStyle,
    QStyleOptionFrame,
    QStyleOptionSpinBox,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from turbohud.core.arenamap import ARENA_SAMPLE, ArenaView
from turbohud.core.arrows import ARROW_SECONDS, POINTS_SECONDS, points_shown, turning
from turbohud.core.crosshair import COLOURS as CROSSHAIR_COLOURS
from turbohud.core.crosshair import DEFAULT as DEFAULT_CROSSHAIR
from turbohud.core.crosshair import FAR, OPACITIES, SHAPES, Crosshair, CrosshairView
from turbohud.core.crosshair import LINES as CROSSHAIR_LINES
from turbohud.core.deathmatch import DEATHMATCH_SAMPLE, DeathmatchView
from turbohud.core.hill import HILL_SAMPLE, HillView
from turbohud.core.hud import (
    ANALOGUE_CLOCK,
    ARENA_CATEGORIES,
    BANNER_SHADE,
    BANNER_TEXT,
    BAR_LAYOUTS,
    BROADCAST2_PENALTY,
    BROADCAST_PENALTY,
    COCKPIT_BANNER,
    COLOUR_BLIND,
    FLAG_WIDTH,
    FONT_SIZES,
    GAUGE_LAYOUTS,
    GAUGES_STACKED,
    IMAGE_NAMES,
    IMAGES_HEADING,
    LEADER_GREY,
    MARGIN,
    ON_BOTH_PAGES,
    OVERTAKE_COLOUR,
    PENALTY_LAYOUTS,
    SPACINGS,
    TIGHT_PAD,
    TILES_LAYOUTS,
    TURBO_BANNER,
    TURBO_CARDS,
    TURBO_DASH,
    TURBO_SPEEDS,
    TURBO_STOP,
    WINNER_BLACK_FROM,
    WINNER_FLAG_FROM,
    WINNER_PICTURE,
    WINNER_SIZE,
    Sectors,
    Sizes,
    bar_box,
    base_size,
    blank_rows,
    blank_top,
    car_room,
    car_size,
    centred_text,
    clock_hands,
    compass_layout,
    content_shift,
    content_size,
    drawn_as_one,
    drawn_scale,
    drawn_width,
    driver_rows,
    end_room,
    fitted_name,
    fitted_rows,
    fitting_scale,
    font_for_height,
    font_scale,
    gauge_box,
    gauge_places,
    gauges_size,
    group_tint_boxes,
    hand_room,
    has_border,
    has_box,
    has_style,
    has_tint,
    has_turbo_colours,
    help_lines,
    hud_lines,
    ink_span,
    is_text_section,
    joined_group,
    kept_inside,
    kept_panel_place,
    label_spot,
    laps_box,
    leader_box,
    legacy_bar,
    level_bar,
    level_space,
    only_lettering,
    panel_categories,
    pedal_bars,
    pedal_space,
    penalty_box,
    place_text,
    resize_edges,
    resized,
    ring_box,
    row_bars,
    sector_bars,
    sectors_room,
    speed_parts,
    speed_row_box,
    steady_rows,
    steady_text,
    steer_bar,
    steer_top,
    text_box,
    text_can_centre,
    tight_height,
    tiles_box,
    tint_height,
    without_sectors,
)
from turbohud.core.lapline import LAP_LINE_SAMPLE, LapLineView
from turbohud.core.leader import NEW_LEADER, WINNER
from turbohud.core.lineup import LAYOUTS as TEAMS_LAYOUTS
from turbohud.core.lineup import LINEUP_SAMPLE, LineupView, stacked
from turbohud.core.menu_themes import DEFAULT_MENU_THEME, MENU_THEMES, menu_palette
from turbohud.core.menu_themes import mix as mix_menu
from turbohud.core.pedalgraph import PEDALS_SAMPLE as PEDAL_GRAPH_SAMPLE
from turbohud.core.pedalgraph import PedalView
from turbohud.core.pictures import NONE as NO_PICTURE
from turbohud.core.pictures import OPACITIES as PICTURE_OPACITIES
from turbohud.core.pictures import title_of as picture_title
from turbohud.core.pitch import DEFAULT_LOOK, LOOKS, PITCH_SAMPLE, PitchView
from turbohud.core.pitstops import DEFAULT_PIT_LAYOUT, PIT_LAYOUTS
from turbohud.core.race import (
    CAR_LENGTH,
    RADAR_FULL,
    Blip,
    CompassView,
    DeltaBarView,
    RadarBands,
    RadarView,
    radar_arrow,
    radar_car_size,
    radar_class_colour,
    radar_edge_blips,
    radar_side_blips,
    rev_lights,
)
from turbohud.core.rev_colours import (
    DEFAULT_REV_COLOURS,
    OWN_PALETTE,
    REV_PALETTES,
    REV_SWATCHES,
    SET_LINES,
    section_scheme,
)
from turbohud.core.rockets import DEFAULT_LOOK as DEFAULT_ROCKETS_LOOK
from turbohud.core.rockets import LOOKS as ROCKETS_LOOKS
from turbohud.core.rockets import ROCKETS_SAMPLE, RocketsView
from turbohud.core.savedlaps import AGAINST
from turbohud.core.settings import GROUPS, STANDINGS
from turbohud.core.setup import LOOK_FIRST, NO_TOUR, menu_key
from turbohud.core.soccer import SOCCER_SAMPLE, SoccerView
from turbohud.core.speedometers import DEFAULT_SPEEDOMETER, SPEEDOMETERS
from turbohud.core.styles import (
    ACCENT_SWATCHES,
    BADGE_ROOM,
    BROADCAST2,
    BROADCAST2_BANNER,
    BROADCAST2_BAR,
    BROADCAST2_FASTEST,
    BROADCAST2_LEADER,
    BROADCAST2_LIST,
    BROADCAST2_STATUS,
    BROADCAST_FASTEST,
    BROADCAST_LEADER,
    CLASSIC,
    COCKPIT_LAPS,
    COCKPIT_RING,
    COLOURED_STYLES,
    HEAD_MORE,
    ICON_ROOM,
    LIVE_BATTLE_STYLES,
    MINIMAL_LIST,
    MINIMAL_SPEED,
    PALETTE_KEYS,
    PALETTES,
    PANEL_SWATCHES,
    SHADOW_OUTLINE,
    STYLE_TIPS,
    STYLES,
    TELEMETRY_LAYOUTS,
    TINT_DEFAULT,
    TINT_STEP,
    TITLE_GAP,
    TURBO,
    TURBO_INK,
    TURBO_LEADER,
    TURBO_PURPLE,
    TURBO_YELLOW,
    coloured,
    has_heading,
    laid_out,
    laid_out_rows,
    layout_of,
    lighter,
    palette_of,
    plain_shaped,
    readable_fill,
    row_bands,
    second_panel,
    section_family,
    style_of,
    tinted,
    title_of,
    turbo_blue_row,
)
from turbohud.core.sumo import SUMO_SAMPLE, SumoView
from turbohud.core.tagevent import TAG_SAMPLE, TagView
from turbohud.core.teamscore import TEAM_SCORE_SAMPLE, TeamScoreView
from turbohud.core.trackmap import MapDot, TrackMapView, map_transform, outline_from_path, road_width
from turbohud.core.turbo import FITTED, card, card_for_box
from turbohud.core.turbo import TITLE as TURBO_TITLE
from turbohud.hud import turbo
from turbohud.hud.arena import draw_board, draw_lineup, draw_soccer, draw_team_score
from turbohud.hud.arenamap import draw_arena
from turbohud.hud.crosshair import draw_crosshair
from turbohud.hud.graphs import (
    LINE_HEIGHT,
    LINE_NARROW,
    PEDALS_HEIGHT,
    PEDALS_WIDTH,
    draw_lap_line,
    draw_pedals,
)
from turbohud.hud.painter import (
    AHEAD_COLOR,
    BADGE_SIDE,
    BEHIND_COLOR,
    CLEAR,
    DRAFT_COLOR,
    GAUGE_LINE_COLOUR,
    LIFT_COLOR,
    RULE_LABEL,
    angular_path,
    banner_slant,
    cap_height,
    colours,
    draw_bar,
    draw_bars,
    draw_car,
    draw_carried_at,
    draw_delta_bar,
    draw_gauge,
    draw_hud,
    draw_laps,
    draw_leader2_text,
    draw_leader_text,
    draw_level,
    draw_penalty,
    draw_position,
    draw_ring_speed,
    draw_rule_at,
    draw_sectors,
    draw_speed_row,
    draw_steer,
    draw_stopwatch,
    draw_strip,
    draw_tiles,
    global_family,
    grounded,
    grounds,
    kept_shape,
    load_font_files,
    measures,
    outlined_text,
    panel_edge,
    pick_colour,
    rail_path,
    shaded,
    slanted_path,
    styled,
    text_advance,
    text_ink,
    text_width,
    using,
)
from turbohud.hud.pictures import draw_picture
from turbohud.hud.pitch import draw_close, draw_pitch
from turbohud.hud.rockets import draw_rockets
from turbohud.overlay.dropdown import Dropdown
from turbohud.overlay.flow import FlowGrid, FlowRow
from turbohud.overlay.layouts_window import SCREEN_PAGE, LayoutsWindow
from turbohud.overlay.search import (
    SEARCH_HINT,
    SEARCH_TIP,
    Entry,
    FoundPage,
    matching,
    options_in,
    plain,
    reveal,
)
from turbohud.overlay.settings_window import Swatch, readable_tick
from turbohud.overlay.setup_page import SetupPage, TourLine
from turbohud.overlay.simple_menu import SimpleMenu

TINT = (23, 56, 97, 153)  # move mode's background: red, green, blue, opacity (0-255)
CATCH = (0, 0, 0, 3)  # not seen, but not clear either: a click goes through where a window is wholly clear
# Move mode's place label (SectionWindow.show_place): shown this long after the last move, this
# size, on this background.
PLACE_LABEL_MS = 2000
PLACE_LABEL_PX = 12
PLACE_LABEL_BACK = (12, 16, 24, 240)  # nearly solid: the section's large sample text is under it
BORDER = (120, 170, 230)
LABEL_COLOR = (200, 220, 245)
MIN_WIDTH = 40
CROSSHAIR_LEAST = (20, 20)  # pixels: the Crosshair may be small
MIN_HEIGHT = 10  # a text section's box: any shorter and there is nothing left to grab
BLUE_FLAG = (0, 0, 128)  # navy
BLUE_FLAG_EDGE = (0, 0, 64)  # its outline, a darker blue
BLUE_FLAG_EDGE_WIDTH = 2
BLUE_FLAG_TOP = (24, 78, 220)  # its card's top, brighter, running into the navy
BLUE_FLAG_RADIUS = 0.14  # its corners, as a share of its height
BLUE_FLAG_TWO_ROWS = 36  # pixels: a lower box has the place and the name in one row
BLUE_FLAG_TEXT_LEAST = 0.75  # its text's opacity at least, however faint the flag still is
CHECKER_ROWS = 4  # the race winner's checkered flag: squares down each end of the banner
CHECKER_LIGHT, CHECKER_DARK = '#f2f2f2', '#111111'
TURN_MS = 16  # how often an overtake arrow turning over is drawn (about 60 a second)
BLEND_SECONDS = 0.25  # the Standings' picture going over from one view to the other (SectionWindow.blend)

BLEND_GROUND = 3  # how far from a box's left edge there is only its ground, no text


def blend_share(elapsed):
    """How far a blend is, 0 to 1, `elapsed` seconds after it began: slow at both ends."""
    share = min(max(elapsed / BLEND_SECONDS, 0.0), 1.0)
    return share * share * (3 - 2 * share)


def _arrow_ages(rows, now):
    """How long ago each overtake arrow in a section's `rows` began, at monotonic time `now`; [] for none,
    and for a section whose content is not a list of rows (the compass, the radar)."""
    if not isinstance(rows, (list, tuple)):
        return []
    return [now - row.arrow_since for row in rows if getattr(row, 'arrow', '')]


def _points_ages(rows, now):
    """How long ago each new Standings' points in `rows` came (Row.points_since), at monotonic time `now`; [] for
    none or for content that is not a list of rows."""
    if not isinstance(rows, (list, tuple)):
        return []
    return [now - row.points_since for row in rows if getattr(row, 'points_since', 0.0)]


def _points_shown(rows, now):
    """How the new Standings' points still coming in look at monotonic time `now` (arrows.points_shown), by row; [] for none."""
    if not isinstance(rows, (list, tuple)):
        return []
    return [
        (index, points_shown(row.points, now - row.points_since))
        for index, row in enumerate(rows)
        if getattr(row, 'points_since', 0.0) and now - row.points_since < POINTS_SECONDS
    ]


BLUE_FRAME_EDGE = 3  # the blue frame's top and bottom on the yellow box, in pixels at scale 1
BACKDROP = (0, 0, 0, 40)  # the light tint behind a section's text (option), RGBA
OWN_ROW = (255, 210, 63, 42)  # the Broadcast list's own row: the accent's yellow, faint
# Broadcast Pro (2026-12-10), in the colours chosen for it (styles.set_style_colours): the player's own row lit
# in its accent, restrained, and its own strip in the Standings in the accent (readable_fill), the concept's red row;
# white position badges and P1 with dark text (BADGE_INK); the fastest lap's slab a deep purple, the purple time reads
# on it; the thin line along a banner's foot, in pixels. The yellow flag's rail is the panel's colour.
OWN_ROW2_ALPHA = 64
OWN_ROW2_LIGHT = 0.16  # the player's own strip in its Standings: its panel this much lighter (lighter)
BADGE2_FILL = (255, 255, 255, 240)
FASTEST_SLAB = (46, 16, 82, 235)
BANNER2_EDGE = 2.0
LEADER2_TAB = 0.42  # Broadcast Pro's leader: its raised title tab this share of the banner's height
BATTLE_PASSED = '#3ddc84'  # a live battle's gap box after the pass: the passer's lead
BATTLE_CLOSE = '#ff4d5e'  # its gap box this close
BATTLE_CLOSE_GAP = 0.3  # seconds


def rev_icon(colours):
    """A colour set's three colours side by side, for its name in the list."""
    width, height = REV_ICON
    image = QPixmap(width, height)
    painter = QPainter(image)
    for index, colour in enumerate(colours):
        painter.fillRect(index * width // 3, 0, width // 3, height, QColor(colour))
    painter.end()
    return QIcon(image)


def rev_level(level):
    """How full the revs are, 0 to 1, from the speed's hud.Sectors (its lit lights where it has no share)."""
    if not isinstance(level, Sectors) or not level.colours:
        return 0.0
    if level.share is not None:
        return level.share
    return sum(colour is not None for colour in level.colours) / len(level.colours)


def live_gap_colour(battle):
    """The colour of a live battle's gap: the passer's lead green, this close red, else gold."""
    if battle.passed:
        return BATTLE_PASSED
    return BATTLE_CLOSE if battle.gap < BATTLE_CLOSE_GAP else OVERTAKE_COLOUR


BATTLE_INK = '#111111'  # the gap on its box
ITALIC_LEAN = 0.12  # how far an italic letter's top leans past its advance, in text sizes

BADGE_PLAIN = (
    240,
    244,
    248,
)  # a Cockpit position badge in a race of one class: white, as in the user's ideas
BADGE_OWN = '#ffd23f'  # the player's own badge: yellow
BADGE_INK = (12, 14, 19)  # the number on a white or yellow badge
HEAD_STRIP = (0, 0, 0, 110)  # behind the Cockpit Standings' head bar: darker than its panel
# The Cockpit head bar's words, in its row's text sizes (reported by the user on 2026-12-10: too small): as large as
# the room beside the flag's box and the strip's height allow, never wider than that room (head_words_size).
HEAD_WORDS = 1.35
HEAD_WORDS_FILL = 0.6  # the most of the strip's height their capitals fill


def head_words_size(words, size, room, strip, measure, cap):
    """The size the Cockpit head bar's `words` are drawn at, from its row's `size`: HEAD_WORDS times it, smaller
    where their capitals would fill more than HEAD_WORDS_FILL of the `strip`'s height or where they would be wider
    than the `room` beside the flag's box (then down to what fits, so the Standings' width never changes for them);
    at least 6."""
    grown = round(size * HEAD_WORDS)
    while grown > size and cap(grown) > strip * HEAD_WORDS_FILL:
        grown -= 1
    width = measure(words, grown)
    if room > 0 and width > room:
        grown = int(grown * room / width)
    return max(6, grown)


BADGE_ALPHA = 150  # a class colour's badge: strong enough to see the class, the white number on it reads
ROW_LINE = (255, 255, 255, 16)  # the faint line between the rows of a Broadcast list
BANNER_BLOCK = 0.14  # the Broadcast banner's accent block at its left, as a share of its height
FLAG_INK = '#111111'  # the dark text of the yellow flag and the Penalties (race.YELLOW_TEXT, SHORTCUT_TEXT)
INK_SWAP = 25  # a flag's tint strength under which its dark text takes its box's colour
BANNER_PANEL_ALPHA = 230  # the Cockpit banner's pill: nearly solid, as it sits over the road
MAP_STYLE_ROAD = {'cockpit': (201, 211, 224, 205), 'minimal': (255, 255, 255, 230)}  # no dark edge
TURBO_MAP_SIDE, TURBO_MAP_HEADING = (
    260,
    0.15,
)  # its map drawn at scale 1; the heading's room, as a share of it
TURBO_MAP_ROAD = (246, 247, 250, 255)  # white, on its dark edge
TURBO_DELTA_HEIGHT, TURBO_DELTA_WIDTH = 50, 300  # its delta bar's least box at scale 1
TURBO_RADAR_CAR = 1.3  # its radar's cars, against the other styles'
TURBO_MAP_DOT = 0.034  # its dots' radius, as a share of the map: room for the place
TURBO_MAP_COLOURS = {'me': TURBO_YELLOW, 'leader': TURBO_PURPLE, 'other': '#e4e8f0', 'car': '#e4e8f0'}
MAP_STYLE_WIDTH = {'cockpit': 0.6, 'minimal': 0.4}  # their road, as a share of the usual
BLUE_SAMPLE = 0.6  # the bar's opacity in move mode, to place it
DELTA_BAR_SAMPLE = DeltaBarView(0.4, -1.0, '\u22120.40')  # the delta bar in move mode: ahead, gaining
LEVEL_SAMPLE = (0.7, 'ahead')  # a level bar in move mode, to place the section
# The Theme page's help line.
THEME_NOTE = "The colours of this window: a main neon colour and an accent. The HUD's own colours are on the Colours page."
PANEL_NAV_WIDTH = 190  # the page list at the window's left
# Vehicle status's parts and their names on its Shows line (Settings.car_status_parts).
STATUS_PART_LABELS = (('health', 'Health'), ('tires', 'Tires'), ('fuel', 'Fuel'), ('fuelfinish', 'Finish'))
# Sections drawn as one gauge in Cockpit, their ring from their own bar (SectionWindow._with_gauge_level).
GAUGE_LEVELS = ('fuel', 'tires', 'health')
PANEL_LIST_WIDTH = 230  # the Sections page's list of sections
SIMPLE_MENU, FULL_MENU = 'Simple menu', 'All options'  # the title bar's button, from the one to the other
SHARED_OPTION = 5  # an option on this many sections' cards is every section's (Style, Group ...): found once
SIMPLE_MENU_TIP = 'A smaller menu: only the sections, the look and the size'
FULL_MENU_TIP = 'The full menu: every option of every section, layouts, colours and settings'
RACING_PAGE = 'Racing'  # the Sections page's two entries in the page list (the user, 2026-12-22)
ARENA_PAGE = 'Teams & Arena'
IMAGES_PAGE = 'Images'
SIDE_PAGES = {
    'racing': ('sections', RACING_PAGE),
    'arena': ('arena', ARENA_PAGE),
    'images': ('images', IMAGES_PAGE),
}
NO_IMAGES = (
    'None yet in this layout. Add image… copies a PNG file into TurboHUD\'s images folder and shows it: a background for a part'
    ' of the HUD, a logo, a mark of your own. Show from folder… shows one that is in the folder already. Up to 8 in each layout.'
)
# Between a group's letter and the list's scroll bar: flush with it, the letter's border looked covered by it
# (reported by the user on 2026-12-09).
PANEL_LIST_GAP = 8
PANEL_HEIGHT = 660  # the window's height where the screen has room
STEER_SAMPLE = 0.35  # the steering bar in move mode: a little to the right
SECTORS_SAMPLE = Sectors(
    ('#c77dff', '#5ee07a', None), times=('24.1', '27.8', '')
)  # the sector bars in move mode
PIT_LAYOUT_TIP = 'The Pit stop in the Turbo style: a tall card, or a low and wide strip'
DIAL_COLOURS_TIP = 'What the revs are lit in, from the first to the last, in the Turbo style; its highlight and lines go with them'
DELTA_AGAINST_TIP = 'The lap the delta compares with, on Delta to best and the Delta bar alike'
FORGET_LAP = 'Forget saved lap'
FORGET_LAP_TIP = 'Forget the lap kept for this choice on this track with this car, if it was no real lap'
PITCH_LOOK_TIP = 'How the Pitch map is drawn: grass, dark, or only the lines'
CROSSHAIR_ALWAYS_TIP = 'Show it in every event; not ticked, only in one with missiles to shoot'
MOVING_TIP = "A second mark that shows where your car's nose points, as in a fighter jet. It shows once the HUD is locked"
MOVING_NOT_HERE = 'Only on Windows and the Mac, as the names above the cars'
ROCKETS_LOOK_TIP = 'How the Rockets panel shows the boosters and missiles: a line each, a tile each, or the one selected large'
TEAMS_LAYOUT_TIP = 'The teams side by side, or one under another: a box taller than wide has them so too'
PITCH_DIRECTION_TIP = "The pitch lying, its goals left and right as in TSU's Soccer camera, or upright, the left goal at the bottom"
SPEEDOMETER_TIP = 'The speedometer in the Turbo style. At Tint % 0 it has no background'
SECTION_COLOURS_TIP = (
    "This section's highlight and lines in the Turbo style: Global (the Colours page's), a set, or your own"
)
REV_ICON = 36, 14  # a colour set's three colours beside its name, in pixels
REVS_SAMPLE = Sectors(rev_lights(0.75))  # the gear's rev lights in move mode
# The Cockpit dial a little smaller, this many times at most, where rounding puts it over its box.
DIAL_FIT_STEP, DIAL_FIT_STEPS = 0.98, 10
PANEL_COMBO_WIDTH = 56  # the move-mode panel's group lists: wide enough for '-' and A to G
GROUP_SELECTED = 'Group selected'
UNGROUP_SELECTED = 'Ungroup selected'
SELECTED_TIP = (
    'Ctrl+click sections on the screen (Cmd+click on the Mac) to select several, then group or ungroup them'
)
PANEL_LETTER_BUTTON = 36  # a group's letter, with the window's own button padding
PANEL_SMALL_BUTTON = 32  # its one-character buttons (centre, match a group, delete a preset)
PANEL_FONT_LEAST = 192  # its font lists, wider where a font's name needs it
FONT_GLOBAL = 'global'  # a section's font list: the global font (FONT_GLOBAL_KEY its item's data)
FONT_GLOBAL_KEY = '\x00global'  # not a font's name: Qt keeps no None as an item's data
SYSTEM_FONT = 'System font'


def family_of(data):
    """A font list item's family as the app takes it: None for global, else the family."""
    return None if data == FONT_GLOBAL_KEY else data


LETTERING_TIP = 'The lettering of that HUD style; the rest of this section looks the same in every style'


def fill_styles(box, with_global=False):
    """Fill a list with the HUD styles (turbohud.core.styles), `with_global` first Global ('' its data:
    the section follows the global style)."""
    if with_global:
        box.addItem('Global', '')
        box.setItemData(0, 'The global style (Settings > Look > Style)', Qt.ToolTipRole)
    for name, style in STYLES.items():
        box.addItem(style.label, name)
        box.setItemData(box.count() - 1, STYLE_TIPS[name], Qt.ToolTipRole)


def _show_data(box, data):
    """Pick the item with `data` in a list, saying nothing back."""
    if box is None:
        return
    index = box.findData(data)
    if index >= 0 and index != box.currentIndex():
        box.blockSignals(True)
        box.setCurrentIndex(index)
        box.blockSignals(False)


def fill_fonts(box, families, chosen, with_global=False):
    """Fill the font list `box`: global first (`with_global`, a section's list), the system font,
    then `families` ({family: file name}); `chosen` picked (None global, '' the system font), a
    chosen family no longer there listed as missing. Says nothing while it fills."""
    box.blockSignals(True)
    box.clear()
    if with_global:
        box.addItem(FONT_GLOBAL, FONT_GLOBAL_KEY)
    box.addItem(SYSTEM_FONT, '')
    for family, file in families.items():
        box.addItem(family, family)
        box.setItemData(box.count() - 1, file, Qt.ToolTipRole)
    if chosen and chosen not in families:
        box.addItem(f'{chosen} (missing)', chosen)
    wanted = FONT_GLOBAL_KEY if chosen is None and with_global else chosen
    box.setCurrentIndex(max(box.findData(wanted), 0))
    box.blockSignals(False)


# Its word buttons (All, None, Save, Load, Delete) are at least this wide, and wider where the
# system's buttons need it for the word: with a fixed width macOS cut "None" and "Delete" short.
PANEL_WORD_BUTTON = 54
PANEL_HEADING = '#9fb8d8'  # the panel's small headings: the columns and the kinds of section
PANEL_EMPTY = '#5d7799'  # the dot where a section has no such option
# The panel's text is at most this many pixels: the Mac's own size. Linux desktops use about
# 15 px (Adwaita Sans 11 pt), which made the panel 866 px tall with a row per section.
PANEL_FONT_PX = 15  # Rajdhani is narrow and small for its size: 15 px reads as other fonts' 13
PANEL_NAV_PX = 17  # the page list's names
PANEL_NAV_GAP = 3  # between two of them: all of them fit at PANEL_HEIGHT
# The window's fonts, as in the mockup the user chose (2026-12-09): Rajdhani for its text, Orbitron for
# its name and the pages' headings; both ship in assets/fonts.
PANEL_FONT = 'Rajdhani'
PANEL_TITLE_FONT = 'Orbitron'
PANEL_FONT_FILES = ('Rajdhani-Bold.ttf', 'Orbitron-VariableFont_wght.ttf')
PANEL_FONTS_PATH = Path(__file__).resolve().parents[2] / 'assets' / 'fonts'
PANEL_BAR_HEIGHT = (52, 56)  # the title bar's and the bottom bar's
PANEL_PAGE_MARGINS = (24, 20, 24, 20)  # round the open page
PANEL_FOLDED_HEIGHT = sum(PANEL_BAR_HEIGHT) + 2  # folded: its two bars and its edge
FOLD_SIGNS = {False: '▲', True: '▼'}  # the fold button: fold it up, open it down
FOLD_TIPS = {
    False: 'Fold the window to its two bars, to see and drag the sections under it',
    True: 'Open the window again',
}
PANEL_SIZE_SETTLE_MS = 500  # a size dragged by the grip is kept for the next start once it has held this long
# The window fits the screen it opens on (reported on 2026-11-13: 991 px tall on the Mac, more than a
# small Mac laptop's screen): it keeps this much room above and below, never shorter than
# PANEL_LEAST_HEIGHT; its pages scroll where they do not fit.
PANEL_SCREEN_ROOM = 16
PANEL_LEAST_HEIGHT = 360
PANEL_LEAST_WIDTH = (
    560  # its least, wider where a page needs it (least_width); under it the pages scroll across
)
PANEL_LIST_FOLDED = 250  # how tall the list of sections is above its options, in a narrow window
PANEL_CARD_LEAST = 300  # and at least how tall the options below it
PANEL_SIDE_LEAST = 120  # either of them side by side, in a short window
PANEL_PAGE_ROOM = 24  # beside a page's widest row: its scroll bar
RADAR_ARROW_PEN = (0, 0, 0, 220), 2.0  # the outline of an arrow at the radar's edge (radar_arrow)
RADAR_CLASS_WARNING = 2.5  # a car of another class: the width of its red or yellow warning outline
RADAR_CAR_AT = 0.5  # the local car's height in the radar, from the top: the middle
CONE_STEPS = 8  # points along a slipstream cone's far edge
CONE_OUT, CONE_IN = 30, 80  # a slipstream cone's opacity (0-255): elsewhere, local car in it
RADAR_EDGE = (120, 130, 150, 200)
RADAR_LINES = (120, 130, 150, 90)
# The Cockpit radar's cross: white, as in the user's ideas; bright (a player, 2026-12-12: easier to see)
RADAR_COCKPIT_LINES = (255, 255, 255, 200)
RADAR_COCKPIT_ACROSS = (
    0.009  # the lines across at the local car's nose and tail: thickness, in the radar's width
)
RADAR_COCKPIT_FACE = (12, 14, 19, 70)  # its face: faint, the road shows through
RADAR_COCKPIT_DOTS = (255, 255, 255, 80)
RADAR_COCKPIT_OTHER = '#c3cad6'  # in Cockpit a car not counting is lighter than RADAR_OTHER, to be seen
RADAR_COCKPIT_CAR_PEN = (0, 0, 0, 235), 1.6  # and each car's dark outline, firmer: it shows on any road
FASTEST_ACCENT = '#c77dff'  # the fastest lap banner's block, dot or line: race.SESSION_BEST_COLOR
FLAG_ALERT = '#b45309'  # the flag alerts' block, dot or line: an amber white reads on
# The Cockpit banners' title boxes (hud.COCKPIT_BANNER): the fastest lap's purple, the others each its own colour.
COCKPIT_BANNER_BOXES = {
    'leader': '#2563eb',
    'fastest': '#9d4edd',
    'battle': '#e5484d',
    'watched': '#c2410c',
    'arenawatched': '#c2410c',
    'flagalert': FLAG_ALERT,
}
RADAR_ME = '#f2f2f2'
# Two cars' outlines touching (race.CONTACT_GAP): the other car's outline in this colour, this thick (the user, 2026-12-21:
# players saw no contact on the radar where there was).
RADAR_CONTACT = '#ff9f1a'
RADAR_CONTACT_PEN = 3.0
RADAR_OTHER = '#8c95a3'  # a car near but not counting (far to the side, or further away)
RADAR_ARROW_OTHER = '#d3d9e2'  # such a car's arrow at the edge: lighter, to be seen (2026-11-12)
# In move mode: one car beside, one closing in behind, one ahead.
# A section's border (asked for by the user on 2026-12-12): the Look page's choice, or its own.
BORDER_CHOICES = (('Global', None), ('On', True), ('Off', False))
BORDER_TIP = "The line round this section's panel (Cockpit draws one): Global (the Look page's), on or off"
RADAR_FLAG, RADAR_FLAG_LEAST = (
    0.6,
    13,
)  # a carried flag's size on the radar, in car lengths, and the least in pixels
RADAR_SAMPLE = (
    Blip(-1.0, 3.0, 0.0, 0.0),
    Blip(-9.5, -1.0, 0.1, 0.3),
    Blip(11.0, 0.5, -0.05, None, False),
)
# The compass (asked for by the user on 2026-11-20).
COMPASS_SAMPLE = CompassView(47)  # move mode: 047° NE, to place it
COMPASS_BACK = (10, 14, 22, 140)  # the dark disc behind the dial (its tint), RGBA
COMPASS_RING = (205, 212, 224, 220)  # the ring and its marks
# The needle and N: red, as on a real compass (asked for by the user on 2026-11-20); with the colour-blind
# option, the Okabe-Ito palette's sky blue, told apart from the rest with any of the common kinds of
# colour blindness, where red is what red-green colour blindness sees worst.
COMPASS_NEEDLE = '#e8262c'
COMPASS_COLOURBLIND = '#56b4e9'
COMPASS_LINE = (255, 255, 255, 200)  # the thin line through the dial: white, apart from the needle
COMPASS_TICK = 10  # a mark every this many degrees, a longer one every 30
COMPASS_LETTER = 0.26  # N, E, S and W: their text size, as a share of the dial's radius
COMPASS_SUN = '#ffc83d'  # the small sun by the readout while north comes from the track's sun
COMPASS_SUN_SIZE = 0.9  # that sun across, rays included, as a share of the readout's text size
COMPASS_ARROW = 0.22  # the car's arrow in the middle: its length up from the middle, as a share of the radius
MAP_BACK = (10, 14, 22, 110)  # behind the track map, RGBA
MAP_ROAD = (205, 212, 224, 210)
MAP_ROAD_EDGE = (0, 0, 0, 170)
MAP_START = '#ffffff'
MAP_PADDING = 0.08  # room round the track, as a share of the map
MAP_DOT = 0.026  # a car's dot radius, as a share of the map
MAP_COLORS = {
    'me': '#ffffff',
    'leader': '#ffc61a',  # gold
    'ahead': BEHIND_COLOR,  # red, as a gap ahead in the player list
    'behind': AHEAD_COLOR,  # green, as a gap behind
    'backmarker': '#5b8cff',  # bluish: about to be lapped
    'other': '#8c95a3',
    'car': '#e6ebf2',  # a spectator's map: every car
}
MAP_SIZES = {
    'me': 0.9,  # a little smaller than the cars around: over one, its ring shows inside that car's dot (the user)
    'leader': 1.0,
    'ahead': 1.0,
    'behind': 1.0,
    'backmarker': 0.65,
    'other': 0.55,
    'car': 0.8,
}
MAP_OTHER_ALPHA = 150  # the other cars are faint
MAP_PIT_OPACITY = 0.4  # a car in the pits is dimmed
MAP_RING = 0.4  # the local player's ring: its width, as a share of its radius
MAP_YELLOW = '#ffd400'  # the ring around a car the yellow flag is out for (race.YELLOW_COLOR)
MAP_OWN_YELLOW = 3.0  # the width of the yellow ring round the player's own dot when it caused a flag
MAP_YELLOW_ROAD_ALPHA = 220  # a sector under a yellow flag, over the road


@functools.cache  # the same one each time, so the map's road layer is kept (SectionWindow._road_layer)
def _sample_map():
    """A track map to place the section in move mode: an oval with a car of each kind."""

    def at(step):
        turn = 2 * math.pi * step / 40
        return (100 * math.cos(turn), 60 * math.sin(turn))

    outline = outline_from_path([at(step) for step in range(40)], True, (at(0), (0.0, 1.0)))

    roles = (('leader', 30), ('backmarker', 9), ('ahead', 13), ('behind', 2), ('me', 6))
    return TrackMapView(outline, tuple(MapDot(at(step), role) for role, step in roles))


log = logging.getLogger(__name__)


def free_hidden(widget, native):
    """Where the system's Native says `frees_hidden` (the Mac): a hidden window's native part given back, with the
    drawing surfaces macOS keeps for it while hidden (measured on 2026-12-11: about 44 MB for each full-screen surface
    on a Retina screen, three to a window; move mode's windows kept 100 MB after locking, and TurboHUD in a replay
    used about 760 MB where its canvas alone needs 400). Shown again, Qt makes it anew, and what shows it sets its
    level and place again (raise_window, place_below). Nothing while it shows."""
    if getattr(native, 'frees_hidden', False) and not widget.isVisible():
        widget.destroy()


def window_flags(platform=None):
    platform = platform or sys.platform
    flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    if platform != 'darwin':
        flags |= Qt.Tool  # no taskbar button; on the Mac a tool window hides when inactive
    else:
        # No window shadow: macOS puts one round what a see-through window draws, a dark line round each section's
        # panel that looked like its border (reported by the user on 2026-12-12: borders still there on the Mac with
        # Section borders off). Hyprland's is off the same way (hyprland.py, noshadow).
        flags |= Qt.NoDropShadowWindowHint
    return flags


def _set_input(widget, native, transparent):
    """Make a shown window click-through or not. True if it was done in place; False if
    the flag change hid the window (then it must be shown again)."""
    if getattr(native, 'input_in_place', False) and widget.windowHandle() is not None:
        # Wayland: change it on the shown window. Re-creating it would make the desktop
        # treat it as a new window (Hyprland would tile it again).
        widget.windowHandle().setFlag(Qt.WindowTransparentForInput, transparent)
        return True
    widget.setWindowFlag(Qt.WindowTransparentForInput, transparent)
    return False


# The edges resize_edges names, as Qt has them, and the cursor for each edge or corner.
RESIZE_FLAGS = {
    'left': Qt.LeftEdge,
    'right': Qt.RightEdge,
    'top': Qt.TopEdge,
    'bottom': Qt.BottomEdge,
}
RESIZE_CURSORS = {
    frozenset({'left'}): Qt.SizeHorCursor,
    frozenset({'right'}): Qt.SizeHorCursor,
    frozenset({'top'}): Qt.SizeVerCursor,
    frozenset({'bottom'}): Qt.SizeVerCursor,
    frozenset({'top', 'left'}): Qt.SizeFDiagCursor,
    frozenset({'bottom', 'right'}): Qt.SizeFDiagCursor,
    frozenset({'top', 'right'}): Qt.SizeBDiagCursor,
    frozenset({'bottom', 'left'}): Qt.SizeBDiagCursor,
}


# The Race leader's switch in move mode's panel: only what move mode shows; in a race, the banner turns from
# New Race Leader to Race Winner, with the checkered flag, by itself as the leader finishes.
WINNER_PREVIEW = 'Preview winner'
WINNER_PREVIEW_TIP = (
    'Move mode only: shows the Race Winner banner to place it (pressed again, New Race Leader). Not an option: '
    'in a race the banner becomes Race Winner, with the checkered flag, by itself when the leader finishes'
)
# The user's picture for the race winner's banner (hud.WINNER_PICTURE), next to the code as move mode's preview
# race is, also in the built app.
WINNER_PATH = Path(__file__).resolve().parents[2] / 'assets' / 'resources' / WINNER_PICTURE


@functools.cache
def winner_picture(path=WINNER_PATH):
    """The winner's banner picture, or None where it cannot be read."""
    image = QImage(str(path))
    return None if image.isNull() else image


DRAIN_SHARE = 0.1  # the Penalties' draining bar, as a share of its box's height (SectionWindow._paint_drain)


@functools.lru_cache(maxsize=16)
def panel_image(width, height, radius, colour, edge, ratio=1.0, cut=0.0, rail=None):
    """A HUD style's panel `width` x `height` (logical pixels, at `ratio` device pixels each): its colour,
    rounded corners of `radius` and its `edge` (None: none), half a pixel inside the box as drawn before.
    Made once per size and kept: a large antialiased panel drawn afresh each frame was a good part of the
    Standings' drawing time (measured on 2026-12-08: 0.8 ms of 5.6 a frame). With `cut` (Broadcast Pro,
    Style.cut) its corners cut, not rounded, and with `rail` ((width, '#rrggbb')) a rail of that colour down its left."""
    made = QImage(
        max(1, math.ceil(width * ratio)),
        max(1, math.ceil(height * ratio)),
        QImage.Format_ARGB32_Premultiplied,
    )
    made.setDevicePixelRatio(ratio)
    made.fill(Qt.transparent)
    painter = QPainter(made)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(*edge), 1) if edge else Qt.NoPen)
    painter.setBrush(QColor(*colour))
    box = QRectF(0, 0, width, height).adjusted(0.5, 0.5, -0.5, -0.5)
    if cut:
        outline = angular_path(box, cut)
        painter.drawPath(outline)
        if rail:
            painter.setClipPath(outline)
            painter.fillPath(rail_path(box, cut, rail[0]), QColor(rail[1]))
    else:
        painter.drawRoundedRect(box, radius, radius)
    painter.end()
    return made


@functools.lru_cache(maxsize=4)
def winner_banner(width, height, flag_width, ratio=1.0):
    """The race winner's banner `width` x `height` (logical pixels, at `ratio` device pixels each), made
    once per size: the picture's black stretched to all but `flag_width` at the right end, where its flag
    part keeps its shape; inside rounded corners as the other banners. None without the picture."""
    picture = winner_picture()
    if picture is None or width <= 0 or height <= 0:
        return None
    made = QImage(round(width * ratio), round(height * ratio), QImage.Format_ARGB32_Premultiplied)
    made.setDevicePixelRatio(ratio)
    made.fill(Qt.transparent)
    painter = QPainter(made)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    box = QPainterPath()
    box.addRoundedRect(QRectF(0, 0, width, height), 6, 6)
    painter.setClipPath(box)
    full_width, full_height = WINNER_SIZE
    split = width - flag_width
    painter.drawImage(
        QRectF(0, 0, split, height),
        picture,
        QRectF(WINNER_BLACK_FROM, 0, WINNER_FLAG_FROM - WINNER_BLACK_FROM, full_height),
    )
    painter.drawImage(
        QRectF(split, 0, flag_width, height),
        picture,
        QRectF(WINNER_FLAG_FROM, 0, full_width - WINNER_FLAG_FROM, full_height),
    )
    painter.end()
    return made


PEDALS_SAMPLE = (0.7, 0.0)  # the Broadcast bar's pedals in move mode: some throttle, no brake


def in_box_colour(row, colour):
    """A flag's row (dark on its coloured box) in the box's `colour`, for a box too clear to read dark text on."""
    changes = {
        name: colour
        for name in ('color', 'right_color', 'middle_color', 'tail_color')
        if getattr(row, name) == FLAG_INK
    }
    if row.level and row.level[1] == FLAG_INK:
        changes['level'] = (row.level[0], colour, *row.level[2:])
    return replace(row, **changes)


class SectionWindow(QWidget):
    drawing_time = 0.0  # seconds all sections have spent drawing, for the log
    drawing_by: ClassVar[
        dict
    ] = {}  # section name -> seconds it spent drawing since taken (take_drawing_by), for the log
    text_resized = Signal(str)  # a text section's name, resized by hand: its text size or width changed
    clicked = Signal(str)  # the section's name, clicked in move mode: the arrow keys nudge it
    # Ctrl+click (Cmd on the Mac) in move mode: the section added to the sections selected, or taken out of them, to
    # group or ungroup them together (asked for by the user on 2026-12-11); it does not move.
    toggled = Signal(str)

    def __init__(self, native, theme, section):
        super().__init__(None, window_flags())
        self.native = native
        self.own_colours = None  # its own in the Turbo style (SectionPlace.colours); None: the style's
        self.theme = theme
        self.section = section
        self.rows = []
        self.driver_rows = ()  # ((driver, top, bottom), ...) as last drawn (hud.driver_rows)
        self.pedals = None  # (throttle, brake), 0 to 1, for a section with pedal bars
        self.opacity = None  # the blue flag's opacity, 0 to 1; None: not shown
        self.radar = None  # the radar's turbohud.core.race.RadarView; None: not shown
        self.radar_bands = RadarBands()  # the Cockpit radar's bands, held from one view to the next
        self.trackmap = None  # the track map's turbohud.core.trackmap.TrackMapView; None: not shown
        self.level = None  # (0 to 1, colour) for a section with a level bar
        self.steering = None  # -1 full left to 1 full right, for a section with a steering bar
        self.backdrop = False  # its tint (its own option): behind the text while locked, the map's square
        self.locked = True
        self.wanted = True  # the player wants it shown
        # Draws nothing while another program than TSU is in front (core.front): its window stays, so
        # nothing needs placing again when TSU comes back.
        self.veiled = False
        self._lead = 0.0  # see _whole_box
        self.aside = False  # not shown in move mode now (set_aside)
        # The last size TurboHUD asked for (width, height), for a window held to its size as it opens
        # on Hyprland (overlay.linux.FloatAtOpen), which then gives it this size.
        self.asked_size = None
        self.group = ''  # sections of the same group move together (move mode)
        self.text_centred = False  # its text in the middle of its box (an option)
        # Vehicle status in the Cockpit style: its gauges one under another (Settings.gauges_stacked)
        self.gauges_stacked = False
        self.moving = False  # dragged by the desktop's own move now (mousePressEvent)
        self.taken_at = None  # when (time.monotonic) the player last took hold of it, by mouse or arrow key: app.keep_apart
        # Its own tint strength, 0 to 100 (SectionPlace.tint_strength); None: the Look page's, for all.
        self.tint_level = None
        # The Clock as a round face with hands, in every style (Settings.analogue_clock; the app sets it).
        self.analogue = False
        self.pit_layout = DEFAULT_PIT_LAYOUT  # the Pit stop's in the Turbo style (Settings.pit_layout)
        self.seen_level = 1.0  # less while the play of a Soccer match is under it (see_through)
        self.pitch_look = DEFAULT_LOOK  # the Pitch map's (Settings.pitch_look)
        self.picture = NO_PICTURE  # what an image section shows (SectionPlace.picture)
        self.crosshair = DEFAULT_CROSSHAIR  # the Crosshair's look (SectionPlace.crosshair)
        self.rockets_look = DEFAULT_ROCKETS_LOOK  # the Rockets panel's (Settings.rockets_look)
        self.speedometer = DEFAULT_SPEEDOMETER  # the speed's in the Turbo style (Settings.speedometer)
        self.rev_colours = DEFAULT_REV_COLOURS  # what it is lit in (Settings.rev_palette)
        self.delta_view = None  # the delta bar's content (a DeltaBarView)
        self.banner = None  # the race leader banner's core.leader.Banner while it shows
        self.preview_winner = False  # move mode shows the race winner's banner (the panel's 🏁)
        self.radar_cone = True  # the radar's sample in move mode shows slipstream cones (an option)
        self.radar_lines = True  # Cockpit's radar face, lines and bands (Settings.radar_lines)
        self.borders = False  # the line round its panel where its style has one (Settings.borders)
        self.own_border = None  # its own choice (SectionPlace.border); None: `borders`
        self.compass_colourblind = (
            False  # the compass's needle and N in COMPASS_COLOURBLIND, not red (an option)
        )
        self.compass_sun = True  # the compass's north from the track's sun (an option): its sample shows it
        self.colour_blind = False  # drawn in colour-blind colours (hud.colour_blind_for, an option)
        self.legacy = False  # its bars in TSU's colours (hud.legacy_for, an option)
        self.sector_bars = True  # a section with sector bars shows them (an option)
        # A text section's text size in pixels (core.hud.font_scale): the app sets it, and its box
        # follows (text_box). None: the box sets the size, as before text sizes.
        self.font = None
        self.text = is_text_section(section)  # sized by a text size, not by its box
        self.resizable = True  # at its edges in move mode: a text section by its text size (_resize_text)
        self.own_font = None  # a text section's own text size; None: the global one (the app sets it)
        self.extra_height = (
            0  # height added by hand at its top or bottom edge (Section.extra; the app sets it)
        )
        self.extra_width = (
            0  # width added by hand at its left or right edge (Section.extra_width; the app sets it)
        )
        # Its box's width and height set by hand (Section.set_width, set_height; 0 none): an edge drag sets them,
        # every fit keeps them (2026-12-10).
        self.set_width = 0
        self.set_height = 0
        self._shift = 0.0  # while its content is drawn: how far right of the box's left edge (draw)
        self._content_width = None  # while its content is drawn: its own width, what width() and rect() say
        # A text section's own font family ('' the system's); None: the global one (the app sets it).
        self.own_family = None
        # Its HUD style (turbohud.core.styles, asked for by the user on 2026-12-06): its own, a style's
        # name, or None for the global one, hud_style (the app sets both).
        self.own_style = None
        self.hud_style = CLASSIC
        self.selected = False  # clicked last in move mode, or Ctrl+clicked with others: framed
        # Move mode: where it is and its size while moved, resized or nudged, and a moment after
        # (place_text; asked for by the user on 2026-11-16). '' when not shown.
        self.place_label = ''
        self.label_window = None  # the label's own window (PlaceLabel), made the first time it shows
        self.screens = None  # the screens (x, y, width, height) its place is counted on; the app sets them
        self._place_seen = None  # its place when Qt last said it moved (_moved)
        # On the design screen: (frame, scale), so its place is shown on the designed size (place_text).
        self.design = None
        # Until then (time.monotonic) TurboHUD moves it (a preset, Undo, the design screen): no label.
        self._quiet_until = 0.0
        self._place_timer = QTimer(self)
        self._place_timer.setSingleShot(True)
        self._place_timer.setInterval(PLACE_LABEL_MS)
        self._place_timer.timeout.connect(self.hide_place)
        # The Standings' overtake arrows turning over (core.arrows): drawn each TURN_MS while one turns,
        # the app's frames (FRAME_MS, 50 ms) being too few for a smooth turn; stopped once none is left.
        self._turn_timer = QTimer(self)
        self._turn_timer.setInterval(TURN_MS)
        self._points_drawn = []  # the new points as _turn last had them drawn
        self._turn_timer.timeout.connect(self._turn)
        # Going over from the picture it had to the one it has now (blend): (that picture, its width, the room
        # its names had before them for flags, since when).
        self._blend = None
        self._own_tint = True  # as it was last drawn, for that picture
        self._blend_timer = QTimer(self)
        self._blend_timer.setInterval(TURN_MS)
        self._blend_timer.timeout.connect(self._blend_on)
        # While locked, a HudCanvas may draw this section with every other in one window per
        # screen, and this window stays hidden: 17 windows above the game cost it frames.
        self.canvas = None
        # Its group's one tint is behind it (GroupTints, a window of its own on Windows): no tint
        # of its own then.
        self.under_group_tint = False
        # The track map's square, road and start line, drawn once into an image and kept while
        # the track, the size, the tint and the road's colour stay: (what it was drawn for, image).
        self._road_layer = None
        self.road_draws = 0  # times that image was drawn, for tests
        self.setWindowTitle(f'TurboHUD - {section.label}')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        width, height = base_size(section, theme.scale, text_width)
        if not section.bar:
            height = tight_height(section, theme.scale, text_ink)
        # No room for its name in the box (move mode): its name and what it shows.
        self.setToolTip(f'{section.label}: {section.tip}' if section.tip else section.label)
        self.base = (width, height)
        # Resized at any edge or corner in move mode (resize_edges), by the desktop where it can:
        # Qt's size grip pointed and pulled the wrong way at times (reported by the user on 2026-11-13).
        self._dragging = None  # (the pointer, its place) where a move followed here began
        self._resizing = None  # (edges, where the drag began on the screen, the box then): resized here
        self.setMouseTracking(True)  # the cursor shows the edge under it
        lowest = round(self.base[1] * 0.3)
        if self.text:
            self.setMinimumSize(1, 1)  # its box follows its text size, however small
        elif section.drawing in ('crosshair', 'image'):
            self.setMinimumSize(*CROSSHAIR_LEAST)
        else:
            self.setMinimumSize(MIN_WIDTH, lowest if section.bar else max(lowest, MIN_HEIGHT))

    @property
    def measure(self):
        """text_width in this section's font, for turbohud.core.hud's `measure`."""
        return measures(self.family, self.style.text == 'plain')[0]

    @property
    def ink(self):
        """text_ink in this section's font, for turbohud.core.hud's `ink`."""
        return measures(self.family)[1]

    @property
    def style(self):
        """The Style it is drawn in: its own, else the global one (turbohud.core.styles)."""
        style = style_of(self.own_style, self.hud_style, self.tint_level)
        scheme = section_scheme(self.own_colours)
        if scheme and style.name == TURBO:
            style = coloured(style, scheme[1])
        if style.edge and not (self.borders if self.own_border is None else self.own_border):
            style = replace(style, edge=(), framed=False)  # no border (asked for by the user on 2026-12-12)
        if style.name == BROADCAST2 and self.section.name == 'speed':
            return plain_shaped(style)  # its lower bar a plain rectangle, upright (styles.plain_shaped)
        return style

    @property
    def theme(self):
        """The Theme it is drawn in: the app's, with the highlight of its own colours in the Turbo style."""
        scheme = section_scheme(self.own_colours)
        if scheme and style_of(self.own_style, self.hud_style).name == TURBO:
            return replace(self._theme, accent_color=scheme[0])
        return self._theme

    @theme.setter
    def theme(self, theme):
        self._theme = theme

    @property
    def laid(self):
        """Its section as its HUD style lays it out (core.styles.laid_out): what its box is sized and
        drawn by. `section` stays the app's, as the race and the options make it."""
        if self.analogue and self.section.name == 'localtime':
            layout = ANALOGUE_CLOCK  # its face, whatever the style
        else:
            layout = layout_of(self.style.name, self.section.name, self.text_centred, self.gauges_stacked)
            if layout == TURBO_STOP:
                layout = PIT_LAYOUTS[self.pit_layout][1]
            elif layout == TURBO_DASH:
                layout = SPEEDOMETERS[self.speedometer][1]
        made = laid_out(self.section, layout)
        set_height = self.set_height
        if (
            made.sectors and not self.sector_bars
        ):  # turned off: the box without their room (the user, 2026-12-19)
            if set_height:
                set_height = max(1, set_height - self._sectors_room(made))
            made = without_sectors(made)
        return replace(
            made,
            extra=self.extra_height,  # the height added by hand (SectionPlace.extra_height)
            extra_width=self.extra_width,  # and the width (SectionPlace.extra_width)
            set_width=self.set_width,  # the box's size set by hand (SectionPlace.set_width, set_height)
            set_height=set_height,
        )

    def _sectors_room(self, made):
        """The height its sector bars take. Its height set by hand (set_height) is kept as with them, also when set
        without: the box is shorter by just their room, and as it was once they are on again."""
        return sectors_room(made, self._car_scale(), self.ink)

    @property
    def family(self):
        """The font it is drawn and measured in: its own, else its style's, else None (the global one)."""
        return section_family(self.own_family, self.style)

    def placement(self):
        # On Wayland only the desktop knows where the window is; ask it where possible.
        native = getattr(self.native, 'placement', None)
        return (native and native(self)) or (self.x(), self.y(), self.width(), self.height())

    def show_place(self, place=None):
        """Move mode: show where it is (`place`, else where Qt has it) and its size for a moment."""
        if self.locked or not self.wanted or self.screens is None or time.monotonic() < self._quiet_until:
            return
        box = place or self.geometry().getRect()
        text = place_text(box, self.screens, self.design)
        self.place_label = text
        # Beside the section, in a window of its own (PlaceLabel): above it, or below at the top.
        if self.label_window is None:
            self.label_window = PlaceLabel(self.native, self.windowTitle().removeprefix('TurboHUD - '))
        size = self.label_window.size_for(text)
        self.label_window.show_text(text, (*label_spot(box, size, self.screens), *size))
        self._place_timer.start()  # gone PLACE_LABEL_MS after the last move

    def _keeps_label_open(self):
        """Whether its label's window stays open, empty, all through move mode: on Hyprland a window
        that opens takes the focus, which ends the drag that showed it (reported by the user on
        2026-11-20: the section could not be moved)."""
        return getattr(self.native, 'keeps_labels_open', False) and not self.locked and self.wanted

    def _open_label(self):
        """Move mode begins, or the section shows in it: its label's window opens now, empty."""
        if not self._keeps_label_open() or self.screens is None:
            return
        if self.label_window is None:
            self.label_window = PlaceLabel(self.native, self.windowTitle().removeprefix('TurboHUD - '))
        box = self.geometry().getRect()
        size = self.label_window.size_for(place_text(box, self.screens, self.design))
        self.label_window.show_text('', (*label_spot(box, size, self.screens), *size))

    def hide_place(self):
        self.place_label = ''
        if self.label_window is None or not self.label_window.isVisible():
            return
        if self._keeps_label_open():
            self.label_window.show_text('', None)  # open and empty: no new window at the next drag
        else:
            self.label_window.hide()

    def quiet_place(self, until):
        """TurboHUD moves it now, not the player (a preset, Undo or Redo, the design screen): no label
        until `until` (time.monotonic), as the moves may still be arriving (Wayland lags)."""
        self._quiet_until = until
        self.hide_place()

    def _follows_live(self):
        """Whether Qt knows where it is while it moves (not on Wayland, where the app asks the desktop)."""
        return getattr(self.native, 'placement', None) is None

    def _moved(self):
        """Its place changed for Qt: shown in move mode. Only a real change: a window made again
        as move mode begins reports its place once more without moving."""
        place = self.geometry().getRect()
        if place == self._place_seen:
            return
        self._place_seen = place
        if not self.locked and self._follows_live():
            self.show_place(place)

    def moveEvent(self, event):
        super().moveEvent(event)
        self._moved()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._moved()

    def setGeometry(self, *args):
        rect = args[0] if len(args) == 1 else QRect(*args)
        self.asked_size = (rect.width(), rect.height())
        super().setGeometry(rect)

    def resize(self, *args):
        size = args[0].toTuple() if len(args) == 1 else tuple(args)
        self.asked_size = (size[0], size[1])
        super().resize(*args)

    def show_on_top(self):
        if self.on_canvas:
            self.hide()  # the canvas draws it
            free_hidden(self, self.native)
            return
        self.show()
        log.info('%s: %s', self.section.name, self.native.raise_window(self))

    @property
    def on_canvas(self):
        """Whether the canvas draws this section now, not its own window: while locked."""
        return self.canvas is not None and self.locked

    def update(self, *args):
        """Draw the section again: on the canvas while it draws it, else on this window."""
        if self.on_canvas:
            self.canvas.redraw(self)
        else:
            super().update(*args)

    def show_content(
        self,
        rows,
        pedals=None,
        opacity=None,
        radar=None,
        trackmap=None,
        level=None,
        delta_view=None,
        banner=None,
        steering=None,
    ):
        """Take the latest content; True if it differs from what is shown, so the
        section needs drawing again. A hidden section keeps the content but needs no
        drawing: showing it draws what it has. Locking, showing, the theme and the tint
        ask for a redraw themselves."""
        content = (rows, pedals, opacity, radar, trackmap, level, delta_view, banner, steering)
        shown = (
            self.rows,
            self.pedals,
            self.opacity,
            self.radar,
            self.trackmap,
            self.level,
            self.delta_view,
            self.banner,
            self.steering,
        )
        if content == shown:
            return False
        (
            self.rows,
            self.pedals,
            self.opacity,
            self.radar,
            self.trackmap,
            self.level,
            self.delta_view,
            self.banner,
            self.steering,
        ) = content
        if (_arrow_ages(rows, 0.0) or _points_ages(rows, 0.0)) and not self._turn_timer.isActive():
            self._turn_timer.start()  # an arrow turning, or points coming in
        return self.wanted and not self.veiled

    def _turn(self):
        """Draw the section again while one of its overtake arrows turns over or new points come in (their total
        counting up, their glow fading); stop once none is left."""
        now = time.monotonic()
        arrows = _arrow_ages(self.rows, now)
        points = _points_shown(self.rows, now)
        if not points and not any(elapsed < ARROW_SECONDS for elapsed in arrows):
            self._turn_timer.stop()
        elif (
            (points != self._points_drawn or any(turning(elapsed) for elapsed in arrows))
            and self.wanted
            and not self.veiled
        ):
            self.update()  # only as they look different: the whole list is drawn again
        self._points_drawn = points

    def blend(self):
        """Call before the section's box and columns change: what it shows now goes over into what it shows then,
        its right edge gliding (the Standings' narrow view; asked for by the user on 2026-12-20). Only the
        picture: its box is the new one at once. Not in move mode, and not while nothing of it shows."""
        if not self.locked or not self.wanted or self.veiled or not self.rows:
            return
        now = time.monotonic()
        width = self._blend_width(now)  # in the middle of another one: on from there
        self._blend = (self._picture(self._own_tint), width, self._blend_room(now), now)
        self._blend_timer.start()

    def _blend_width(self, now):
        """How wide the section is drawn `now`: between the two while one view goes over into the other."""
        own = super().width()
        if self._blend is None:
            return own
        _before, width, _room, began = self._blend
        return width + (own - width) * blend_share(now - began)

    def _flag_room(self):
        """How far the flags before its names push them to the right: 0 in a view without flags."""
        if self.section.drawing:
            return 0  # no rows
        scale = font_scale(self.font) if self.font is not None else self.theme.scale
        return max((FLAG_WIDTH * line.size for line in self._lines(self.rows, scale) if line.flag), default=0)

    def _blend_room(self, now):
        """That room `now`: between the two while it blends, so that the names slide to their new place."""
        own = self._flag_room()
        if self._blend is None:
            return own
        _before, _width, room, began = self._blend
        return room + (own - room) * blend_share(now - began)

    def _blend_on(self):
        if self._blend is not None and time.monotonic() - self._blend[-1] >= BLEND_SECONDS:
            self._blend = None
        if self._blend is None:
            self._blend_timer.stop()
        self.update()

    def drawn_width(self):
        """The width it may draw on on a canvas: its box's, and while it blends the wider of the two pictures'."""
        return super().width() if self._blend is None else max(super().width(), math.ceil(self._blend[1]))

    def set_veiled(self, veiled):
        """Draw nothing (TSU is not in front) or draw again what it has. Its window stays where it is,
        see-through and click-through, so showing it again opens nothing a desktop could misplace."""
        if veiled == self.veiled:
            return
        self.veiled = veiled
        self.update()

    def set_aside(self, aside):
        """Out of the way in move mode, or back: of the two Standings only one shows, as both may be at the same place. It
        draws nothing and lets clicks through; it still counts as shown (`wanted`)."""
        if aside == self.aside:
            return
        self.aside = aside
        if self.wanted and not self.locked:
            in_place = _set_input(self, self.native, aside)
            movable = getattr(self.native, 'set_movable', None)
            if movable is not None:
                movable(self, not aside)
            if aside:
                self.hide_place()
            if not in_place:
                self.show_on_top()
        self.update()

    def set_locked(self, locked):
        if locked == self.locked:
            return
        self.locked = locked
        self._dragging, self.moving = None, False  # locked during a drag: over
        self._blend = None
        if locked:
            self.hide_place()  # move mode's place is not shown over the race
        if not self.wanted:
            return  # hidden: stays click-through and empty in both modes
        in_place = _set_input(self, self.native, locked or self.aside)
        movable = getattr(self.native, 'set_movable', None)
        if movable is not None:
            movable(self, not locked)
        self.setCursor(Qt.ArrowCursor if locked else Qt.OpenHandCursor)
        if not in_place or self.canvas is not None:
            self.show_on_top()  # changing a window flag hides the window; the canvas hides it
        self.update()
        self._open_label()  # after the section, so that it opens above it

    def set_wanted(self, wanted):
        """Show or hide the section (the panel's tick boxes). A hidden section keeps its
        window, draws nothing and lets every click through: showing it again then needs
        no new window, which a desktop could place anywhere, or make fullscreen over a
        fullscreen game. A system whose Native says `hides_windows` takes the window off
        the screen instead, so that nothing of it stays above the game."""
        if wanted == self.wanted:
            return
        self.wanted = wanted
        self._dragging, self.moving = None, False
        if not wanted:
            self.hide_place()  # its label goes with it
        in_place = _set_input(self, self.native, self.locked or not wanted or self.aside)
        movable = getattr(self.native, 'set_movable', None)
        if movable is not None:
            movable(self, wanted and not self.locked)
        if not wanted and getattr(self.native, 'hides_windows', False):
            self.hide()
            if self.on_canvas:
                self.canvas.redraw(self)  # its place on the canvas is cleared
            return
        if not in_place:
            self.show_on_top()
        self.update()
        self._open_label()  # shown in move mode: its label's window too, on Hyprland

    def _edges_at(self, event):
        """The edges under the pointer that resize this section (resize_edges); () where none."""
        if self.locked or not self.resizable:
            return ()
        point = event.position()
        return resize_edges(point.x(), point.y(), self.width(), self.height())

    def mousePressEvent(self, event):
        if self.locked or event.button() != Qt.LeftButton:
            return
        if event.modifiers() & Qt.ControlModifier:
            self.toggled.emit(self.section.name)
            self.activateWindow()
            return
        self.clicked.emit(self.section.name)
        self.activateWindow()  # the keyboard to TurboHUD: the arrow keys nudge it
        self.taken_at = time.monotonic()
        edges = self._edges_at(event)
        if self._follows_live():
            self.show_place(self.placement())  # where it is, before it moves
        if not edges and getattr(self.native, 'follows_moves', False):
            # macOS did not move it when asked to (reported by the user on 2026-12-24: no section could be moved, while
            # sizing, followed here, worked): it follows the pointer here.
            self._dragging = (event.globalPosition(), self.pos())
            self.moving = True
            return
        if not edges:
            # Windows' move returns only once the drag is over; Wayland's at once, and its label
            # moves after it, so that nothing comes between the press and the desktop's drag.
            self.moving = True  # on Windows the drag is over when this returns: kept from app.keep_on_screens
            try:
                self.windowHandle().startSystemMove()
            finally:
                self.moving = False
            if not self._follows_live():
                self.show_place(self.placement())
            return
        if not self._follows_live():
            self.show_place(self.placement())
        if self.text:
            # Height sets its text size, width adds room: followed here, to size the text live.
            self._resizing = (edges, event.globalPosition(), self.geometry().getRect())
            log.info(
                'section %s: resized by hand at %s from %s',
                self.section.name,
                '+'.join(edges),
                self._resizing[2],
            )
            return
        flags = Qt.Edges()
        for name in edges:
            flags |= RESIZE_FLAGS[name]
        if not self.windowHandle().startSystemResize(flags):
            # The desktop cannot (macOS): resize it here, following the pointer.
            self._resizing = (edges, event.globalPosition(), self.geometry().getRect())
            log.info(
                'section %s: resized by hand at %s from %s',
                self.section.name,
                '+'.join(edges),
                self._resizing[2],
            )

    def mouseMoveEvent(self, event):
        if self._resizing is not None and self.text:
            edges, start, box = self._resizing
            moved = event.globalPosition() - start
            self._resize_text(edges, box, round(moved.x()), round(moved.y()))
            return
        if self._resizing is not None:
            edges, start, box = self._resizing
            moved = event.globalPosition() - start
            least = (self.minimumWidth(), self.minimumHeight())
            self.setGeometry(*resized(box, edges, round(moved.x()), round(moved.y()), least))
            return
        if self._dragging is not None and not self.locked:
            start, spot = self._dragging
            moved = event.globalPosition() - start
            self.move(spot.x() + round(moved.x()), spot.y() + round(moved.y()))
            return
        if not self.locked:
            self.setCursor(RESIZE_CURSORS.get(frozenset(self._edges_at(event)), Qt.OpenHandCursor))

    def mouseReleaseEvent(self, _event):
        if self._dragging is not None:
            if self.pos() != self._dragging[1]:
                log.info('section %s: moved by hand to %s', self.section.name, self.geometry().getRect())
            self._dragging, self.moving = None, False
        if self._resizing is not None:
            # Where the drag left it: a size put back afterwards shows in the log as a later place (reported for the
            # Mac on 2026-12-07, with no trace of the drags in its log).
            log.info('section %s: resized by hand to %s', self.section.name, self.geometry().getRect())
        if self._resizing is not None and self.text:
            self.text_resized.emit(self.section.name)
        self._resizing = None

    @property
    def resizing_by_hand(self):
        """Whether the player is resizing it now (its edge or corner held, followed here)."""
        return self._resizing is not None

    def _resize_text(self, edges, box, dx, dy):
        """A text section dragged at `edges` by (dx, dy) from `box` (asked for by the user on
        2026-11-13): a corner sets its text size (font_for_height; the box tight round it in
        height), an edge adds room: the top or bottom edge height (longer pedal bars beside the
        speed, the text centred and the same size), the left or right edge width, never less
        than the text needs. The opposite edges stay put."""
        self.setGeometry(*self._text_box(edges, box, dx, dy))
        self.update()

    def typed_size(self, box, width, height):
        """The box `box` (x, y, width, height) becomes at the size typed in its card's W and H boxes (asked for by
        the user on 2026-12-09), as a drag at its right or bottom edge makes it: a text section's room added
        (extra_width, extra_height), never less than its text needs; a drawing sized as asked, not under its least.
        Its top-left corner stays put."""
        dx, dy = width - box[2], height - box[3]
        edges = ('right',) if dx else ('bottom',)
        if self.text:
            return self._text_box(edges, box, dx, dy)
        return resized(box, edges, dx, dy, (self.minimumWidth(), self.minimumHeight()))

    def _text_box(self, edges, box, dx, dy):
        """_resize_text's box, its text size and added room set: what the drag at `edges` by (dx, dy) makes."""
        x, y, width, height = resized(box, edges, dx, dy, (1, 1))
        corner = len(edges) == 2
        # The Standings' box fitted to the race's rows (app.fit_standings_rows): sized by those rows.
        laid = fitted_rows(self.laid, getattr(self, 'rows_fit', None))
        if corner:
            # The text size from the height: the box follows its text again, no size set by hand.
            self.set_width = self.set_height = 0
            laid = replace(laid, set_width=0, set_height=0)
            font = font_for_height(laid, height, self.ink)
            if font != self.font:
                self.font = self.own_font = font
        elif 'top' in edges or 'bottom' in edges:
            # The height over what its content needs, for every section (asked for by the user on 2026-12-09):
            # kept with its place and by every fit of its box, its content centred in it. The height itself is
            # kept as set (2026-12-10), so a fit to fewer rows does not undo it.
            content = replace(laid, extra=0, set_height=0)
            needed = text_box(content, (x, y, width, height), self.font, self.measure, self.ink, True, False)[
                3
            ]
            self.extra_height = max(0, height - needed)
            laid = replace(content, set_height=max(height, needed))
            self.set_height = laid.set_height
            if self.section.sectors and not self.sector_bars:
                whole = laid_out(self.section, laid.layout)
                self.set_height += self._sectors_room(whole)  # kept as with the bars
        else:
            # The width over what its content needs (asked for by the user on 2026-12-09), kept the same way, its
            # content drawn at its own width in the middle; the width itself kept as set (2026-12-10).
            content = replace(laid, extra_width=0, set_width=0)
            needed = text_box(content, (x, y, width, height), self.font, self.measure, self.ink, False)[2]
            self.extra_width = max(0, width - needed)
            self.set_width = max(width, needed)
            laid = replace(content, set_width=self.set_width)
        fitted = text_box(
            laid, (x, y, width, height), self.font, self.measure, self.ink, keep_height=not corner
        )
        if 'top' in edges:  # the bottom edge stays put
            fitted = (fitted[0], box[1] + box[3] - fitted[3], *fitted[2:])
        if 'left' in edges:  # the right edge stays put
            fitted = (box[0] + box[2] - fitted[2], fitted[1], *fitted[2:])
        return fitted

    def _paint_corner(self, painter):
        """Move mode: two short lines in the bottom right corner of a resizable section,
        where it can be resized (and at every edge)."""
        painter.save()
        painter.setPen(QPen(QColor(*BORDER), 2))
        right, bottom = self.width() - 4, self.height() - 4
        for step in (6, 11):
            painter.drawLine(QPointF(right - step, bottom), QPointF(right, bottom - step))
        painter.restore()

    def paintEvent(self, _event):
        began = time.perf_counter()
        painter = QPainter(self)
        placing = not self.locked and self.wanted and not self.aside
        if placing:
            # Grabbed anywhere in its box: a drawn section with a clear box let the clicks through (reported by the user on 2026-12-31).
            painter.fillRect(self.rect(), QColor(*CATCH))
        self.draw(painter, not self.under_group_tint)
        self.drew(time.perf_counter() - began)
        if placing and self.resizable:
            self._paint_corner(painter)
        if placing and self.selected:
            # A section selected (the arrow keys nudge the one clicked last): a frame in the highlight colour.
            # Square corners (asked for by the user on 2026-12-11: rounded ones before), drawn sharp.
            pen = QPen(QColor(LIFT_COLOR), 2)
            pen.setJoinStyle(Qt.MiterJoin)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(QRectF(self.rect()).adjusted(1, 1, -1, -1))
        painter.end()
        SectionWindow.drawing_time += time.perf_counter() - began

    def drew(self, seconds):
        """Count `seconds` of drawing for this section (the log's costliest sections)."""
        name = self.section.name
        SectionWindow.drawing_by[name] = SectionWindow.drawing_by.get(name, 0.0) + seconds

    @staticmethod
    def take_drawing_by():
        """{section name: seconds drawing} since the last call, and start again."""
        taken, SectionWindow.drawing_by = SectionWindow.drawing_by, {}
        return taken

    def tints_itself(self):
        """Whether it draws the light tint behind its text now (locked, its tint on, text to
        show): what a group's one tint stands in for on the HUD canvas."""
        section = self.section
        if section.drawing or section.bar or section.background or self.style.panel:
            return False  # a HUD style's panel is its own, never under a group's tint
        return self.wanted and not self.veiled and self.locked and self.backdrop and bool(self.rows)

    def tint_box(self, box):
        """The part of its `box` (x, y, width, height) its tint is behind, for its group's one tint: without the
        blank rows at its top (hud.blank_top)."""
        x, y, width, height = box
        scale = font_scale(self.font) if self.font is not None else self.theme.scale
        top = min(blank_top(self.rows or (), scale, self.laid.spacing), max(0, height - 1))
        return x, y + top, width, height - top

    def draw(self, painter, own_tint=True, faded=True, blended=True):
        """Draw the section into `painter`, its top-left corner at (0, 0) and as large as
        this window: on the window itself, or on a HudCanvas that holds every section.
        `own_tint` False: no tint of its own, as its group's one tint is behind it.
        `faded` False: the race leader banner at full strength (_paint_faded fades it).
        `blended` False: as it is now, also while it blends (_paint_blend blends it).
        In its own font where it has one (own_family), else its style's. Nothing while veiled (TSU
        not in front)."""
        if not self.wanted or self.veiled or self.aside:
            return
        if self.locked and not self.rows and self.section.name in STANDINGS and self._blend is None:
            return  # the other Standings show, often in the same place
        if self.locked and self.seen_level < 1.0:
            self._paint_seen_through(painter, own_tint)
            return
        self._own_tint = own_tint
        if blended and self._blend is not None:
            self._paint_blend(painter, own_tint)
            return
        if faded and self._fading():
            # Before the room added by hand is shared out below: the picture it fades is drawn through here too,
            # and moved twice a widened banner jumped to the right, its end cut off (reported by the user on
            # 2026-12-15).
            self._paint_faded(painter, own_tint)
            return
        with (
            using(self.family),
            colours(COLOUR_BLIND if self.colour_blind else {}),
            styled(self.style),
            grounds(None if has_tint(self.section) else self.tint_level),
        ):
            painter.save()  # _draw may move the painter (a piece in the middle of a taller box)
            # Width added by hand: its content at its own width in the middle (width() and rect() say that
            # width meanwhile); the move-mode frame, the tint and a style's panel fill the box (_whole_box).
            spare = min(self._room()[0], super().width() - 1) if self.text else 0
            if self.laid.layout in (*TELEMETRY_LAYOUTS, *TURBO_CARDS):
                # A Turbo card is laid out as wide as its box (core.turbo.card_for_box). Broadcast Pro's telemetry fills its box: the name on its tab at the left edge, the value at the
                # right (reported by the user on 2026-12-10: in a Clock widened by hand LOCAL sat in the middle,
                # half off its red tab, which stays at the left).
                spare = 0
            spare = max(spare, 0)
            # The car at the left (Section.car): the rows at their own width right of it, what fills the box as ever.
            car = self._car_room()
            if spare or car:
                self._shift = spare / 2 + car
                self._content_width = super().width() - spare - car
                painter.translate(self._shift, 0)
            try:
                self._draw(painter, own_tint)
            finally:
                self._shift, self._content_width = 0.0, None
                painter.restore()

    def _car_room(self):
        """The width its car takes at the left of its rows (hud.car_room); 0 without one, or no room for it."""
        laid = self.laid
        if not laid.car:  # none, or in its card (Turbo's)
            return 0
        room = car_room(laid, self._car_scale())
        return room if room < super().width() else 0

    def _car_scale(self):
        return font_scale(self.font) if self.font is not None else self.theme.scale

    def _paint_car(self, painter, rows, scale):
        """The car from above left of its rows (Section.car), its top in line with the first row's letters,
        or with the second's where the style has a heading strip (Broadcast)."""
        body = next((row.body for row in rows if row.body is not None), None)
        if body is None or not self._car_room():
            return
        heading = rows[0].heading or (self.style.header and has_heading(rows) and len(rows) > 1)
        first = self._lines(rows, scale)[1 if heading else 0]
        top = first.baseline - cap_height(first.size)
        width, bottom = car_size(self.laid, self._car_scale())
        left = round(MARGIN * self._car_scale()) - self._car_room()
        draw_car(painter, QRectF(left, top, width, bottom - top), body)

    def width(self):
        return super().width() if self._content_width is None else self._content_width

    def rect(self):
        rect = super().rect()
        if self._content_width is not None:
            rect.setWidth(self._content_width)
        return rect

    @contextlib.contextmanager
    def _whole_box(self, painter):
        """While its content is drawn in the middle of a box made wider by hand (draw): the whole box, for what
        fills it (the move-mode frame, the tint, a style's panel and its row marks). Meanwhile `_lead` is how far in the
        content starts: a mark that belongs to the text (a position's badge) goes along with it."""
        shift, width = self._shift, self._content_width
        if width is None:
            yield
            return
        painter.save()
        painter.translate(-shift, 0)
        self._shift, self._content_width, self._lead = 0.0, None, shift
        try:
            yield
        finally:
            self._shift, self._content_width, self._lead = shift, width, 0.0
            painter.restore()

    def _piece_height(self):
        """The height its content is drawn in: a piece drawn as one (hud.drawn_as_one) at its own height, without the
        height added by hand, and moved to the middle (_draw); any other section's content centres itself in the
        whole box."""
        room = self._room()[1]
        if room and drawn_as_one(self.laid):
            return max(1, self.height() - room)
        return self.height()

    def _room(self):
        """(width, height) of its box over what its content needs: the room added by hand (extra_width,
        extra_height), or with a size set by hand (set_width, set_height) whatever that box has over its content."""
        width, height = self.extra_width, self.extra_height
        if (self.set_width or self.set_height) and self.font is not None:
            laid = self.laid
            spare = hand_room(laid, super().width(), super().height(), self.font, self.measure, self.ink)
            width = spare[0] if self.set_width else width
            height = spare[1] if self.set_height else height
        return width, height

    def _piece_rect(self):
        """The rectangle its content is drawn in (_piece_height), from its top left."""
        return QRect(0, 0, self.width(), self._piece_height())

    def _draw(self, painter, own_tint):
        """draw, in the section's font."""
        painter.setRenderHint(QPainter.Antialiasing)
        if self.section.drawing == 'radar':
            self._paint_radar(painter)
            return
        if self.section.drawing == 'map':
            self._paint_map(painter)
            return
        if self.section.drawing == 'compass':
            self._paint_compass(painter)
            return
        if self.section.drawing == 'line':
            self._paint_lap_line(painter)
            return
        if self.section.drawing == 'score':
            self._paint_team_score(painter)
            return
        if self.section.drawing == 'hill':
            self._paint_board(painter, HillView, HILL_SAMPLE)
            return
        if self.section.drawing == 'sumo':
            self._paint_board(painter, SumoView, SUMO_SAMPLE)
            return
        if self.section.drawing == 'deathmatch':
            self._paint_board(painter, DeathmatchView, DEATHMATCH_SAMPLE)
            return
        if self.section.drawing == 'tagevent':
            self._paint_board(painter, TagView, TAG_SAMPLE)
            return
        if self.section.drawing == 'teams':
            self._paint_teams(painter)
            return
        if self.section.drawing == 'soccer':
            self._paint_soccer(painter)
            return
        if self.section.drawing == 'rockets':
            self._paint_rockets(painter)
            return
        if self.section.drawing == 'image':
            self._paint_picture(painter)
            return
        if self.section.drawing == 'crosshair':
            self._paint_crosshair(painter)
            return
        if self.section.drawing == 'arena':
            self._paint_arena(painter)
            return
        if self.section.drawing in ('pitch', 'pitchclose'):
            self._paint_pitch(painter)
            return
        if self.section.drawing == 'pedals':
            self._paint_pedals(painter)
            return
        if self.section.drawing == 'delta':
            self._paint_delta(painter)
            return
        if self.section.bar:
            self._paint_blue_flag(painter)
            return
        # Its rows laid out as its HUD style lays this section out (core.styles.laid_out): the same rows, in
        # their colours and with their bars, only placed otherwise; its samples too, which size its box.
        # The Standings' box fitted to the race's rows (app.fit_standings_rows): placed by those rows, as its box
        # was made, not by its 20 samples, which pushed the list up and cut off its top (reported by the user on
        # 2026-12-06 with 12 drivers).
        section = fitted_rows(self.laid, getattr(self, 'rows_fit', None))
        rows = laid_out_rows(self.rows, section.layout) if self.rows else self.rows
        if not self.locked:
            with self._whole_box(painter):
                painter.setPen(QPen(QColor(*BORDER), 2))
                painter.setBrush(QColor(*TINT))
                painter.drawRoundedRect(
                    QRectF(self.rect()).adjusted(1, 1, -1, -1), 8, 8
                )  # round the whole box
            rows = rows or list(section.samples[0])  # something to place, also before a race
        # A piece drawn as one in a box made taller by hand: in its middle (_piece_height).
        painter.translate(0, (self.height() - self._piece_height()) / 2)
        if self.legacy:  # TSU's colour for each value's bar (hud.LEGACY_BARS), in Vehicle status
            rows = [
                replace(row, level=legacy_bar(row.level, row.level[2])) if len(row.level) > 2 else row
                for row in rows
            ]
        if section.layout == ANALOGUE_CLOCK:
            self._paint_analogue(painter, rows)
            return
        if section.layout in GAUGE_LAYOUTS:  # the Cockpit Vehicle status: a panel of gauges
            self._paint_gauges(painter, self._with_gauge_level(rows), section)
            return
        if section.layout in TILES_LAYOUTS and rows:  # a Cockpit card of tiles, a label over each value
            self._paint_tiles(painter, rows, section)
            return
        if section.layout in TURBO_CARDS and rows:
            self._paint_turbo_card(painter, rows, section)
            return
        painter.save()  # the race leader banner fades as a whole: restored at the end
        winner = False
        if section.banner and self.locked and self.banner is not None:
            winner = self.banner.winner
        elif section.banner and not self.locked and self.preview_winner:
            # Move mode, with the panel's 🏁 on: the winner's banner, to see and place it (2026-11-17).
            winner = True
            rows = [
                replace(
                    row,
                    text=row.text.replace(NEW_LEADER, WINNER, 1).replace(
                        NEW_LEADER.upper(), WINNER.upper(), 1
                    ),
                )
                for row in rows
            ]
        # After the text: the winner's checkered flag. Only with the flag: kept for every banner, it
        # put a new leader's text that far left of the middle (reported by the user on 2026-11-17).
        inset = end_room(section, self._piece_height()) if winner else 0
        if section.layout == BROADCAST_LEADER and rows:  # P1 in its block, the title over the name
            self._paint_leader_banner(painter, rows, winner, inset)
            painter.restore()
            return
        if section.layout == BROADCAST2_LEADER and rows:  # P1 on a slanted red block, the title over the name
            self._paint_leader2(painter, rows, winner, inset)
            painter.restore()
            return
        if section.layout == COCKPIT_LAPS and rows:  # the Cockpit My laps card, its sectors in it
            self._paint_laps(painter, rows, section)
            painter.restore()
            return
        if section.layout in PENALTY_LAYOUTS and rows:  # the style's own penalty box, not the orange one
            self._paint_penalty(painter, rows, section)
            painter.restore()
            return
        bars = pedal_space(self.theme.scale) if section.pedals else 0
        if self.font is not None:
            # Its text size, whatever the box (text_box fits it); only a live text wider than the box
            # is drawn smaller, to fit.
            scale = fitting_scale(
                rows,
                font_scale(self.font),
                self.width() - 2 * inset,
                text_width,
                section.spacing,
                section.pedals,
            )
        else:
            scale = drawn_scale(
                section,
                (self.width(), self._piece_height()),
                rows,
                self.base[1],
                self.theme.scale,
                text_ink,
                text_width,
            )
        left = 0
        down = content_shift(section, self._piece_height(), scale, text_ink)
        self._spread = None
        if rows and not drawn_as_one(section) and not section.pedals and section.layout not in BAR_LAYOUTS:
            # Every row it shows inside its box, whatever its samples were (kept_inside).
            scale, down = kept_inside(section, rows, scale, down, self._piece_height(), text_ink)
            if section.layout in TELEMETRY_LAYOUTS:
                down = self._spread_rows(section, rows, scale, down)
        style = self.style
        if section.background and rows:  # its own colour, also in move mode, to see it
            faint = (
                self.tint_level is not None and self.tint_level < TINT_DEFAULT
            )  # the picture has no clear box
            if (
                section.banner
                and winner
                and style.name == CLASSIC
                and not faint
                and self._paint_winner(painter, inset)
            ):
                pass  # the user's picture: black, the checkered flag at the right end
            elif section.banner:
                if section.layout == BROADCAST_FASTEST:
                    left = self._paint_title_block(painter, rows, scale)  # its text from the slab's start
                elif section.layout == COCKPIT_BANNER:
                    self._paint_cockpit_banner(painter, rows, scale)
                elif section.layout in (BROADCAST2_BANNER, BROADCAST2_FASTEST):
                    self._paint_banner2(painter, rows, scale)
                else:
                    self._paint_shade(painter)
                if winner:
                    self._paint_checkers(painter, inset)  # where the picture is missing
            else:
                self._paint_backdrop(painter, section.background)
                if self.tint_level is not None and self.tint_level < INK_SWAP:
                    rows = [in_box_colour(row, section.background) for row in rows]
                self._paint_drain(painter, rows)
            if self.opacity is not None and not section.banner:
                self._paint_blue_frame(painter, scale)  # the blue flag too (turbohud.core.flagstack)
        elif style.panel and rows and section.layout != COCKPIT_RING:  # a HUD style's panel: always, also in
            # move mode, to see it; the Cockpit gearbox card is its own panel (painter.draw_ring_speed)
            panel_width = self.width()
            if self._content_width is not None:
                panel_width = None  # widened by hand: the panel fills the box (_whole_box)
            elif section.snug and not (self.text_centred and text_can_centre(section)):
                # Only as wide as its columns are drawn (hud.drawn_width): no empty room at the right.
                reserve = self._reserve(section, scale) if self.rows else ()
                lines = self._lines(rows, scale)
                panel_width = min(
                    panel_width, drawn_width(lines, reserve, self.width() - inset, scale, text_advance)
                )
            panel_height = tint_height(
                section, rows, self._piece_height(), scale, text_ink, follow=section.snug
            )
            blank = blank_top(
                rows, scale, section.spacing
            )  # Nearby cars' rows of no car: no panel behind them
            strips = section.layout == BROADCAST2_LIST  # each row on a slanted strip of its own, no panel
            telemetry = section.layout in TELEMETRY_LAYOUTS  # each item on a slanted strip, its name on a tab
            with self._whole_box(painter):
                if strips:
                    self._paint_strips(painter, rows, scale, down, panel_width)
                elif telemetry:
                    self._paint_telemetry(painter, rows, scale, down, panel_width, panel_height)
                else:
                    self._paint_panel(painter, panel_height, panel_width, blank)
                if style.header and has_heading(rows):
                    self._paint_header(painter, rows, scale, down, panel_width)
                if (
                    style.name in ('broadcast', BROADCAST2)
                    and section.layout not in BAR_LAYOUTS
                    and not strips
                    and not telemetry
                ):
                    self._paint_row_marks(painter, rows, scale, down, panel_width)
                if style.name == TURBO:
                    self._paint_turbo_marks(painter, rows, scale, down, panel_width)
            if any(row.heading and (row.right or row.tail) for row in rows):  # drawn with its line
                rows = [replace(row, right='', tail='') if row.heading else row for row in rows]
            if style.header and has_heading(rows):
                heading = rows[0]  # white on the strip, its accent colour would not read there
                rows = [replace(heading, color='text', middle_color='text', right_color='text'), *rows[1:]]
            if style.name == 'cockpit':
                self._paint_badges(painter, rows, scale, down, panel_width, panel_height)
        elif section.layout == MINIMAL_LIST and rows:  # no panel: its faint positions only
            self._paint_badges(painter, rows, scale, down)
        elif self.locked and self.backdrop and rows and own_tint:
            # Vehicle status: to just below its last row where the event has fewer (Section.tint_to_rows).
            self._paint_backdrop(
                painter,
                height=tint_height(section, rows, self._piece_height(), scale, text_ink),
                top=blank_top(rows, scale, section.spacing),
            )
        if section.layout in (
            MINIMAL_SPEED,
            *BAR_LAYOUTS,
            COCKPIT_RING,
        ):  # the speed side by side: drawn on its own
            if rows:
                self._paint_speed_row(painter, rows, section, scale)
            painter.restore()
            return
        if section.pedals and rows:  # no bars without a speed (menu, no game)
            throttle, brake = self.pedals or (None, None)
            draw_bars(painter, pedal_bars(self.width(), self._piece_height(), scale, throttle, brake))
            # The bars keep to the window's edges however small the text gets.
            left, centred_down = centred_text(
                (self.width(), self._piece_height()),
                rows,
                scale,
                text_width,
                cap_height,
                pedal_space(scale) // 2,
                section.spacing,
            )
            if not section.level and not section.steer:
                down = centred_down  # with the rev lights or steering below, those are centred with the text
        # Where each driver's row is drawn, for a click on it (overlay.watch_rows).
        self.driver_rows = driver_rows(
            rows, self._lines(rows, scale), down + (self.height() - self._piece_height()) / 2
        )
        painter.translate(0, down)
        centre = self.text_centred and text_can_centre(section)
        theme = self.theme
        if style.text == 'shadow':  # the Minimal style: a faint edge, softer than the outline
            theme = dataclasses.replace(theme, outline_color=SHADOW_OUTLINE)
        elif (section.background or style.text == 'plain') and rows:
            # On a solid box the text needs no dark edge: on the yellow flag it smudged the letters.
            edge = panel_edge(style)  # Turbo's, where its tint is see-through
            theme = dataclasses.replace(theme, outline_color=f'{edge.name()}{edge.alpha():02x}')
        # The usual content's columns are made room for too, so they stay put (draw_hud).
        reserve = self._reserve(section, scale) if self.rows else ()
        if section.pedals:
            # Between the pedal bars every line in the middle of the box, each measured with its digits
            # as zeros: the gear above the speed, and the speed in its slot, stay put (asked for by the
            # user on 2026-11-13).
            left, centre = 0, True
        parts = self._banner_parts(rows, scale, left, inset)
        names = self._live_battle_names(parts)  # drawn below, with the gap in its box
        for part, at in parts:
            draw_hud(
                painter,
                self._lines(part, scale),
                theme,
                scale,
                at,
                self.width() - at - inset,
                centre,
                reserve,
                snug=section.snug,
                rules=section.layout != BROADCAST2_LIST,
            )
        if names is not None:
            self._paint_battle_names(painter, scale, inset, *names)
        if section.car:
            self._paint_car(painter, rows, scale)
        for bar in (
            row_bars(self._lines(rows, scale), self.width() - inset, scale) if not section.background else ()
        ):
            draw_level(painter, bar)  # Vehicle status: a bar under each of its rows
        if section.level and rows:
            sample = (
                SECTORS_SAMPLE
                if section.sectors
                else REVS_SAMPLE
                if section.name == 'speed'
                else LEVEL_SAMPLE
            )
            level = self.level or (None if self.locked else sample)
            if self.legacy and level is not None and not isinstance(level, Sectors):
                level = legacy_bar(level, section.name)  # TSU's colour for fuel, tires or health
            if level is not None:
                content_height = content_size(rows, scale, text_width, section.spacing)[1]
                # Between the pedal bars where the section has them (the speed's rev lights).
                inner = pedal_space(scale) // 2 if section.pedals else 0
                painter.translate(inner, 0)
                if isinstance(level, Sectors):
                    # Across the whole box where it was widened by hand, the text kept as it is in the middle
                    # (asked for by a player through the user on 2026-12-12: My laps' sector bars to stretch).
                    with self._whole_box(painter):
                        count = len(level.colours)
                        bars = sector_bars(self.width() - 2 * inner, content_height, scale, count)
                        draw_sectors(painter, bars, level.colours)
                else:
                    bar = level_bar(self.width() - 2 * inner, content_height, scale, *level)
                    draw_level(painter, bar, revs=section.name == 'speed')
                painter.translate(-inner, 0)
        if section.steer and rows:
            # Below the speed and its rev lights, between the pedal bars (asked for by the user on
            # 2026-11-28): the marker in the middle going straight, at an end at full lock.
            inner = pedal_space(scale) // 2 if section.pedals else 0
            steering = self.steering if self.locked or self.steering is not None else STEER_SAMPLE
            top = steer_top(section, scale, text_ink)
            painter.translate(inner, 0)
            draw_steer(painter, steer_bar(self.width() - 2 * inner, top, scale, steering))
            painter.translate(-inner, 0)
        painter.translate(0, -down)
        painter.restore()

    def _empty_picture(self, width):
        ratio = self.devicePixelRatioF()
        picture = QImage(
            round(width * ratio), round(self.height() * ratio), QImage.Format_ARGB32_Premultiplied
        )
        picture.setDevicePixelRatio(ratio)
        picture.fill(Qt.transparent)
        return picture

    def _picture(self, own_tint, **how):
        """The section drawn on a see-through picture (`how`: as draw takes it)."""
        picture = self._empty_picture(self.drawn_width())
        painter = QPainter(picture)
        self.draw(painter, own_tint, **how)
        painter.end()
        return picture

    def _paint_blend(self, painter, own_tint):
        """The picture from before giving way to the one now, both cut at the edge between their widths. Added up
        by their shares, so that what is the same in both stays as it is, also see-through. Each moved so that
        its names are where the other's are: a flag column coming or going showed every name twice."""
        before, _width, room, began = self._blend
        now = time.monotonic()
        share = blend_share(now - began)
        both = self._empty_picture(self.drawn_width())
        inner = QPainter(both)
        inner.setClipRect(QRectF(0, 0, self._blend_width(now), self.height()))
        names = self._blend_room(now)
        after = self._picture(own_tint, blended=False)
        # Dimmed by itself, then added: added at an opacity, Qt cuts the sum off first, and half and half made 3/4.
        dim = QPainter(after)
        dim.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        dim.fillRect(QRectF(0, 0, self.drawn_width(), self.height()), QColor(0, 0, 0, round(255 * share)))
        dim.end()
        inner.setOpacity(1 - share)
        for picture, own_room in ((before, room), (after, self._flag_room())):
            if picture is after:
                inner.setOpacity(1.0)
                inner.setCompositionMode(QPainter.CompositionMode_Plus)
            moved = names - own_room
            inner.drawImage(QPointF(moved, 0), picture)
            if moved > 0:  # what it leaves free at the left: its ground there, drawn out
                ratio = picture.devicePixelRatio()
                inner.drawImage(
                    QRectF(0, 0, moved, self.height()),
                    picture,
                    QRectF(BLEND_GROUND * ratio, 0, 1, picture.height()),
                )
        inner.end()
        painter.drawImage(QPointF(0, 0), both)

    def _fading(self):
        """Whether the race leader banner shows part faded in or out now."""
        return self.section.banner and self.locked and self.banner is not None and self.banner.opacity < 1.0

    def _paint_faded(self, painter, own_tint):
        """The race leader banner as it fades: drawn whole at full strength, then laid on at its
        opacity as one picture. Faded piece by piece, the game showed through its box and the
        box through its letters and flags, which looked off colour (reported by the user on
        2026-11-18)."""
        opacity = min(max(self.banner.opacity, 0.0), 1.0)
        if opacity <= 0.0 or self.width() <= 0 or self.height() <= 0:
            return
        whole = self._picture(own_tint, faded=False)
        painter.save()
        painter.setOpacity(painter.opacity() * opacity)
        painter.drawImage(QRectF(0, 0, self.width(), self.height()), whole)
        painter.restore()

    def _paint_backdrop(self, painter, color=None, height=None, top=0):
        """The light tint behind a section's text, filling the section's whole box: one that
        followed the text left part of a box bare, such as the player list's below its last
        driver (reported by the user on 2026-11-14). `color` ('#rrggbb'): a solid box of that
        colour instead (Section.background): a box that followed the text changed its size
        with each incident (the yellow flag, reported by the user on 2026-11-11). Either way
        its size is the one given it in move mode, and the text keeps its size in it. height: only that
        much of it from the top (hud.tint_height: Vehicle status with fewer rows than it has room for); top: not
        that much at its top (hud.blank_top)."""
        with self._whole_box(painter):
            painter.setPen(Qt.NoPen)
            painter.setBrush(grounded(color) if color else QColor(*tinted(BACKDROP, self.tint_level)))
            box = QRectF(self.rect())
            if height is not None:
                box.setHeight(min(height, box.height()))
            box.setTop(min(top, box.bottom()))
            if color and self.style.cut:
                # Broadcast Pro's yellow flag (and any solid box): a plain rectangle, not slanted (the user,
                # 2026-12-10), a dark rail of its panel's colour at its left.
                painter.drawRect(box)
                painter.fillRect(
                    QRectF(box.left(), box.top(), self._rail(), box.height()), grounded(self.style.panel[:3])
                )
            else:
                painter.drawRoundedRect(box, 6, 6)

    def _paint_drain(self, painter, rows):
        """On a solid box (Section.background: the Penalties), a thin dark bar along its bottom, inside its rounded
        corners, as long as the share of the penalty left (its row's level, race.shortcut_rows), draining as it runs
        out (asked for by the user on 2026-12-08); the box keeps its size."""
        level = next((row.level for row in rows if row.level), None)
        if level is None:
            return
        tall = max(2.0, self.height() * DRAIN_SHARE)
        outline = QPainterPath()
        outline.addRoundedRect(QRectF(self.rect()), 6, 6)
        painter.save()
        painter.setClipPath(outline)
        painter.setPen(Qt.NoPen)
        top = self.height() - tall
        painter.fillRect(QRectF(0, top, self.width(), tall), QColor(0, 0, 0, 60))
        share = min(max(level[0], 0.0), 1.0)
        painter.fillRect(QRectF(0, top, self.width() * share, tall), QColor(level[1]))
        painter.restore()

    def _telemetry_extents(self, rows, lines, scale, down):
        """[[top, bottom], ...] of each telemetry row as laid out (`lines`, moved `down`): from above its capitals
        to below its letters, or below its own bar (hud.row_bars)."""
        margin = round(MARGIN * scale)
        bar = max(level_space(scale), 2)
        extents = []
        for row, line in zip(rows, lines):
            baseline = line.baseline + down
            top = baseline - cap_height(line.size) - line.size * 0.3
            bottom = baseline + line.size * 0.3
            if row.level:
                bottom = max(bottom, baseline + margin - margin // 2 + bar + line.size * 0.25)
            extents.append([top, bottom])
        return extents

    def _items_start(self, rows, lines, down):
        """(heading, top): how many heading rows the telemetry rows start with, and where their first item's strip
        begins: right under the heading's strip (_paint_header: twice its capitals' middle), or at the top."""
        if self.style.header and has_heading(rows) and len(rows) > 1:
            return 1, 2 * (lines[0].baseline + down - cap_height(lines[0].size) / 2)
        return 0, 0.0

    def _telemetry_spans(self, rows, lines, scale, down, height):
        """[[top, bottom], ...] of each telemetry row's strip: with room added by hand (_spread_rows) the room under
        the heading in equal strips, else each from halfway to the one before to halfway to the next, the first
        from the heading's strip (or the top), the last to the panel's foot."""
        heading, start = self._items_start(rows, lines, down)
        items = len(rows) - heading
        if getattr(self, '_spread', None) and items > 0:
            share = (height - start) / items
            spans = [[0.0, start]] * heading
            return spans + [[start + share * k, start + share * (k + 1)] for k in range(items)]
        spans = self._telemetry_extents(rows, lines, scale, down)
        spans[heading][0] = start
        spans[-1][1] = height
        for index in range(heading + 1, len(spans)):
            spans[index][0] = spans[index - 1][1] = (spans[index][0] + spans[index - 1][1]) / 2
        return spans

    def _spread_rows(self, section, rows, scale, down):
        """Broadcast Pro's telemetry sections (styles.TELEMETRY_LAYOUTS) in a box taller than their rows (room added
        by hand): the room shared out evenly among their items, each item's text and bar in the middle of its
        taller strip, as a single gauge's one strip fills its box (asked for by the user on 2026-12-10: Vehicle status to
        grow as Health, Fuel and Tires do, its heading kept as it is at the top). Sets self._spread, which _lines
        uses; returns `down` for the rows from the top."""
        shown = replace(section, samples=(tuple(rows),))
        top, bottom = ink_span(shown, scale, text_ink)
        pad = max(1, round(TIGHT_PAD * scale))
        height = self._piece_height()
        if height - (bottom - top + 2 * pad) <= 1:
            return down
        down = round(pad - top)  # its rows from the top, the heading where it always is
        lines = hud_lines(rows, scale, section.spacing)
        heading, start = self._items_start(rows, lines, down)
        items = len(rows) - heading
        if items <= 0:
            return down
        share = (height - start) / items
        extents = self._telemetry_extents(rows, lines, scale, down)
        # Each item's text and bar in the middle of its equal strip (_telemetry_spans).
        moves = [0.0] * heading + [
            start + share * (k + 0.5) - sum(extents[heading + k]) / 2 for k in range(items)
        ]
        self._spread = tuple(moves)
        return down

    def _lines(self, rows, scale):
        """hud_lines of `rows` at `scale` in the section's line spacing, laid out once a frame: the panel, its
        marks, the text and the bars all ask for the same list of rows (asked for by the user on 2026-12-08: the
        Standings took most of the drawing time). Kept for that very list, so new rows are laid out anew."""
        spacing = self.laid.spacing
        spread = getattr(self, '_spread', None)
        kept = getattr(self, '_lines_kept', None)
        if kept is not None and kept[0] is rows and kept[1:4] == (scale, spacing, spread):
            return kept[4]
        lines = hud_lines(rows, scale, spacing)
        if spread and len(spread) == len(lines):  # each item to the middle of its strip (_spread_rows)
            lines = [replace(line, baseline=round(line.baseline + move)) for line, move in zip(lines, spread)]
        self._lines_kept = (rows, scale, spacing, spread, lines)
        return lines

    def _reserve(self, section, scale):
        """The lines of `section`'s usual content with its digits as zeros (steady_rows), whose columns are
        made room for (draw_hud, drawn_width): the same while the section and its text size are, so made once."""
        samples = section.samples[0]
        kept = getattr(self, '_reserve_kept', None)
        if kept is not None and kept[0] is samples and kept[1:3] == (scale, section.spacing):
            return kept[3]
        lines = tuple(hud_lines(steady_rows(samples), scale, section.spacing))
        self._reserve_kept = (samples, scale, section.spacing, lines)
        return lines

    def _paint_panel(self, painter, height=None, width=None, top=0):
        """A HUD style's panel behind the whole section (turbohud.core.styles): its colour, corners
        and edge. height: only that much of it from the top, as the tint (hud.tint_height); width: only
        that much from the left (a snug list's columns, hud.drawn_width); top: not that much at its top
        (hud.blank_top)."""
        style = self.style
        box = QRectF(0, 0, width or self.width(), self.height()).adjusted(0.5, 0.5, -0.5, -0.5)
        if height is not None:
            box.setHeight(min(height, box.height()))
        box.setHeight(max(1.0, box.height() - top))
        radius = min(style.radius, box.height() / 2)
        # Device pixels per logical one as drawn: the screen's scaling (also where the window is drawn into
        # another device, as render() does), so the kept image is as sharp as the panel drawn directly.
        ratio = abs(painter.deviceTransform().m11()) or 1.0
        if style.name == TURBO:
            turbo.draw_panel(painter, box.translated(0, top), style, self._car_scale())
            return
        if style.cut:  # Broadcast Pro: cut corners and the red rail
            image = panel_image(
                box.width() + 1,
                box.height() + 1,
                radius,
                style.panel,
                style.edge,
                ratio,
                self._cut(),
                (self._rail(), shaded(style.accent)) if style.rail else None,
            )
        else:
            image = panel_image(box.width() + 1, box.height() + 1, radius, style.panel, style.edge, ratio)
        painter.drawImage(QPointF(0, top), image)

    def _paint_turbo_card(self, painter, rows, section):
        """A card of the Turbo style (hud.TURBO_CARDS, placed by core.turbo): its panel as large as the box, what is on
        it in its middle where height was added by hand."""
        spare = (self.height() - self._piece_height()) / 2
        live = self._live_battle()
        winner = section.banner and (
            self.banner is not None and self.banner.winner if self.locked else self.preview_winner
        )
        if winner and rows[0].band_label == TURBO_LEADER[NEW_LEADER][0]:  # move mode's sample as the winner's
            word, small = TURBO_LEADER[WINNER]
            rows = [replace(rows[0], band_label=word, tail=small)]
        level = self.level or (
            None if self.locked else SECTORS_SAMPLE if self.section.sectors else LEVEL_SAMPLE
        )
        sectors = level if isinstance(level, Sectors) and self.sector_bars else None
        values = {}
        if section.layout in TURBO_SPEEDS:
            pedals = self.pedals or ((None, None) if self.locked else PEDALS_SAMPLE)
            revs = self.level if self.locked or self.level is not None else REVS_SAMPLE
            values = {
                'revs': rev_level(revs),
                'throttle': pedals[0],
                'brake': pedals[1],
                'colours': self.rev_colours,
            }
        elif self.section.level and not self.section.sectors and level is not None:  # the section's own bar
            level = legacy_bar(level, section.name) if self.legacy else level
            rows = [replace(rows[0], level=tuple(level[:2])), *rows[1:]]
        size = (self.width(), self._piece_height())
        fitted = section.layout in FITTED  # as large as the whole box
        if fitted:
            size, spare = (self.width(), self.height()), 0
        made = card_for_box(section, rows, *size, self.font, text_width, section.end if winner else 0)
        scale = self._car_scale()
        if fitted:
            scale, spare = made.scale, (self.height() - made.height) / 2
        height = self.height()  # every card fills its box
        if section.name == 'yellowflag':  # its box has room for three reports: those there are in its middle
            spare = (height - made.height) / 2
        gap = '' if live is None else live_gap_colour(live)
        painter.save()
        painter.translate(0, 0 if fitted else (self._piece_height() - self.height()) / 2)
        turbo.draw_card(painter, made, self.theme, self.style, scale, sectors, gap, height, spare, values)
        if section.steer and made.steer_top:
            steering = self.steering if self.locked or self.steering is not None else STEER_SAMPLE
            painter.save()
            painter.translate(0, spare)
            draw_steer(painter, steer_bar(made.width, made.steer_top, scale, steering))
            painter.restore()
        if winner:
            outline = turbo.panel_path(
                QRectF(0, 0, self.width(), height), turbo.panel_cut(self.style, height, scale)
            )
            self._paint_checkers(painter, end_room(section, self._piece_height()), outline)
        if self.opacity is not None and not section.banner and self.section.background:
            self._paint_blue_frame(painter, scale)
        painter.restore()

    def _paint_turbo_marks(self, painter, rows, scale, down, width=None):
        """The Turbo style's marks on a list or the Pit stop: the stepped line under its heading (Row.heading), a thin
        line under each driver, the player's own row a solid band in the Highlight colour, each class's colour as a
        strip at the left, and each position (Row.badge) in the room its text keeps."""
        if not rows:
            return
        lines = self._lines(rows, scale)
        bands = row_bands(lines, cap_height)
        width = width or self.width()
        margin = round(MARGIN * scale)
        inset = margin * 0.45
        # Half of each row's height round its text. A row under a class line and the last one have less room: every
        # class strip is as long as theirs (the user, 2026-12-17: the strips had different lengths).
        middles = [line.baseline - cap_height(line.size) / 2 for line in lines]
        halves = [min(bottom - middle, middle - top) for middle, (top, bottom) in zip(middles, bands)]
        if len(halves) > 1 and not rows[-1].rule:
            halves[-1] = (
                middles[-1] - bands[-1][0]
            )  # the last row as tall as the others: there is room under it
        edge = panel_edge(self.style)
        edge_hex = f'{edge.name()}{edge.alpha():02x}'
        strip_half = min((half for row, half in zip(rows, halves) if row.badge), default=0.0) - 1
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        for index, (row, line, middle, half) in enumerate(zip(rows, lines, middles, halves)):
            if row.heading:
                start, right = self._lead + margin, width - self._lead - margin
                self._paint_heading_right(painter, row, line, right, down)
                end = start + text_advance(row.text, line.size)
                turbo.draw_heading_line(
                    painter, start, end, right, line.baseline + down, line.size, self.style.accent
                )
                continue
            if not row.badge:
                continue
            middle += down
            band = QRectF(inset, middle - half, width - 2 * inset, 2 * half)
            if row.own:
                painter.fillRect(band, QColor(shaded(self.theme.accent_color)))
            elif index + 1 == len(rows) or not rows[index + 1].own and not rows[index + 1].rule:
                painter.fillRect(
                    QRectF(band.left(), band.bottom() - 0.5, band.width(), 1), QColor(*turbo.SEPARATOR)
                )
            if row.class_color:
                strip = QRectF(band.left(), middle - strip_half, max(3.0, 3 * scale), 2 * strip_half)
                painter.fillRect(strip, QColor(shaded(row.class_color)))
            draw_position(
                painter,
                self._lead + margin + (FLAG_WIDTH * line.size if row.flag else 0),
                text_advance(BADGE_ROOM[:-1], line.size),
                line.baseline + down,
                line.size,
                row.badge,
                outline=None if row.own else edge_hex,
                arrow=row.arrow,
                since=row.arrow_since,
                ink=QColor(TURBO_INK) if row.own else QColor(self.theme.text_color),
            )
        painter.restore()

    def _paint_heading_right(self, painter, row, line, right, down):
        """What is at a Turbo heading's right (the lap, the time left), a little higher than the heading: over the upper
        part of its line."""
        size = max(6, round(line.size * 0.92))
        baseline = line.baseline + down - line.size * 0.12
        edge = panel_edge(self.style)
        for text, colour in ((row.right, row.right_color), (row.tail.strip(), row.tail_color)):
            if text:
                right -= text_advance(text, size)
                name, _at, share = colour.partition('@')  # 'text@0.40': faded in that far (Final lap)
                painter.save()
                painter.setOpacity(painter.opacity() * (float(share) if share else 1.0))
                outlined_text(painter, right, baseline, text, size, pick_colour(self.theme, name), edge)
                painter.restore()
                right -= size * 0.8

    def _paint_header(self, painter, rows, scale, down, width=None):
        """The Broadcast style's accent strip behind a section's heading: its first row where that is a
        heading over more rows (styles.has_heading), from the top as far below the heading's letters as the top
        is above them, so they sit in its middle (reported by the user on 2026-12-08: with a wide line spacing
        the strip went on halfway to the next row, the heading near its top); never past that halfway."""
        lines = self._lines(rows, scale)
        halfway = down + (lines[0].baseline + lines[1].baseline - cap_height(lines[1].size)) / 2
        middle = down + lines[0].baseline - cap_height(lines[0].size) / 2  # the middle of its capitals
        bottom = min(halfway, 2 * middle)
        if bottom <= 0:
            return
        style = self.style
        outline = QPainterPath()
        radius = min(style.radius, self.height() / 2)
        width = width or self.width()
        box = QRectF(0, 0, width, self.height()).adjusted(0.5, 0.5, -0.5, -0.5)
        if style.cut:  # Broadcast Pro: within its cut corners, the strip's right end slanted
            outline = angular_path(box, self._cut())
        else:
            outline.addRoundedRect(box, radius, radius)
        strip = min(bottom, self.height())
        colour = QColor(shaded(readable_fill(style.accent)))
        lean = min(strip * 0.6, self._cut() * 2) if style.cut else 0.0

        def draw(to):
            to.save()
            to.setRenderHint(QPainter.Antialiasing)
            to.setClipPath(outline)
            if style.cut:
                to.fillPath(slanted_path(0, 0, width, strip, lean), colour)
            else:
                to.fillRect(QRectF(0, 0, width, strip), colour)
            to.restore()

        key = (
            'header',
            style.name,
            self.height(),
            radius,
            self._cut() if style.cut else 0,
            lean,
            strip,
            colour.rgba(),
        )
        kept_shape(painter, key, QRectF(0, 0, width, strip + 1), draw)

    def _cut(self):
        """Broadcast Pro's corner cut (Style.cut) at this section's scale, in pixels."""
        return max(2.0, self.style.cut * self.theme.scale)

    def _rail(self):
        """Broadcast Pro's red rail (Style.rail) at this section's scale, in pixels."""
        return max(1.5, self.style.rail * self.theme.scale)

    def _with_gauge_level(self, rows):
        """A single Cockpit gauge's rows (Fuel, Tire wear, Health): its ring from the section's own bar (its
        `level`, below the text in the other styles), full in move mode before a race. Vehicle status's rows carry
        theirs; Fuel to finish has none (its number big)."""
        name = self.section.name
        if name not in GAUGE_LEVELS:
            return rows
        level = self.level if isinstance(self.level, tuple) and len(self.level) >= 2 else None
        if level is None and not self.locked:
            level = (1.0, 'ahead')  # a sample, to see the ring while placing it
        if level is None:
            return rows
        return [row if row.level else replace(row, level=(*level[:2], name)) for row in rows]

    def _paint_analogue(self, painter, rows):
        """The Clock as a round face (asked for by the user on 2026-12-09): 12 hour marks, the hour and minute
        hands from its 'HH:MM' (hud.clock_hands) in the text colour with their dark edge, a dot in the accent
        at the middle. Behind it the style's panel colour, or with its tint a dark disc. In move mode before
        its first time, ten past ten."""
        text = rows[0].text if rows else ('10:10' if not self.locked else '')
        if not text:
            return
        hour, minute = clock_hands(text)
        width, height = self.width(), self._piece_height()
        radius = max(2.0, min(width, height) / 2 - 2)
        centre = QPointF(width / 2, height / 2)
        style = self.style
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        if style.panel or self.backdrop:
            painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
            painter.setBrush(QColor(*style.panel) if style.panel else QColor(*COMPASS_BACK))
            painter.drawEllipse(centre, radius, radius)
        ink = QColor(self.theme.text_color)
        outline = QColor(self.theme.outline_color[:7])
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(ink, max(1.0, radius / 30)))
        painter.drawEllipse(centre, radius * 0.96, radius * 0.96)
        for mark in range(12):  # longer and thicker at 12, 3, 6 and 9
            quarter = mark % 3 == 0
            angle = math.radians(mark * 30)
            inner = radius * (0.74 if quarter else 0.82)
            outer = radius * 0.9
            painter.setPen(QPen(ink, max(1.0, radius / (12 if quarter else 22)), Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(
                QPointF(centre.x() + inner * math.sin(angle), centre.y() - inner * math.cos(angle)),
                QPointF(centre.x() + outer * math.sin(angle), centre.y() - outer * math.cos(angle)),
            )
        for degrees, length, thickness in ((hour, 0.5, 0.09), (minute, 0.78, 0.06)):
            angle = math.radians(degrees)
            reach = radius * length
            tip = QPointF(centre.x() + reach * math.sin(angle), centre.y() - reach * math.cos(angle))
            for colour, extra in (
                (outline, max(1.5, radius / 25)),
                (ink, 0.0),
            ):  # its dark edge, then the hand
                painter.setPen(QPen(colour, max(1.5, radius * thickness) + extra, Qt.SolidLine, Qt.RoundCap))
                painter.drawLine(centre, tip)
        dot = max(1.5, radius * 0.07)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(shaded(style.accent)) if style.accent else QColor(self.theme.accent_color))
        painter.drawEllipse(centre, dot, dot)
        painter.restore()

    def _paint_gauges(self, painter, rows, section):
        """The Cockpit Vehicle status (hud.gauges_size): one panel with a gauge for each row the event has,
        side by side or one under another, from the top left or in the middle with Mid text; sized as the
        sample sizes them, smaller where the box is smaller, a thin line between two gauges."""
        if not rows:
            return
        stacked = section.layout == GAUGES_STACKED
        scale = font_scale(self.font) if self.font is not None else self.theme.scale
        width, height = gauges_size(section.samples[0], scale, text_width, stacked)
        shrink = min(
            1.0, self.width() / width if width else 1.0, self._piece_height() / height if height else 1.0
        )
        if 0 < shrink < 1:
            scale *= shrink
        box = gauge_box(section.samples[0], scale, text_width, stacked)
        places = gauge_places(len(rows), box, self.width(), self.text_centred)
        style = self.style
        left, top = places[0]
        right, bottom = places[-1][0] + box.width, places[-1][1] + box.height
        panel = QRectF(left, top, right - left, bottom - top).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = min(style.radius, panel.height() / 2, panel.width() / 2)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
        painter.setBrush(QColor(*style.panel))
        painter.drawRoundedRect(panel, radius, radius)
        painter.setPen(QPen(QColor(*GAUGE_LINE_COLOUR), 1))
        inset = box.ring_top
        for x, y in places[1:]:
            if stacked:
                painter.drawLine(QPointF(x + inset, y), QPointF(x + box.width - inset, y))
            else:
                painter.drawLine(QPointF(x, y + inset), QPointF(x, y + box.height - inset))
        painter.restore()
        for (x, y), row in zip(places, rows):
            draw_gauge(painter, x, y, box, row, self.theme)

    def _paint_speed_row(self, painter, rows, section, scale):
        """The Minimal speed side by side (hud.speed_row_box, painter.draw_speed_row): its columns as the
        sample sizes them, smaller where the box is smaller, in the middle of the box; the pedal bars at
        its edges, the rev lights above the gear (in move mode a sample) and the steering bar below. The
        Broadcast bar the same way (hud.bar_box, painter.draw_bar), its pedal bars inside it. The Cockpit
        dial on its own (_paint_dial)."""
        if section.layout == COCKPIT_RING:
            self._paint_dial(painter, rows, section, scale)
            return
        bar = section.layout in BAR_LAYOUTS

        def boxed(scale, width=None):
            if bar:
                return bar_box(section.samples[0], scale, text_width, section.steer, width)
            return speed_row_box(section.samples[0], scale, text_width, section.pedals, section.steer, width)

        box = boxed(scale)
        shrink = min(
            1.0,
            self.width() / box.width if box.width else 1.0,
            self.height() / box.height if box.height else 1.0,
        )
        if 0 < shrink < 1:
            scale *= shrink
        box = boxed(scale, self.width())
        if section.pedals and not bar:
            throttle, brake = self.pedals or (None, None)
            draw_bars(painter, pedal_bars(self.width(), self.height(), scale, throttle, brake))
        _level, revs, theme = self._speed_look()
        down = max(0.0, (self.height() - box.height) / 2)
        painter.translate(0, down)
        if bar:
            pedals = self.pedals or ((None, None) if self.locked else PEDALS_SAMPLE)
            draw_bar(
                painter,
                box,
                speed_parts(rows),
                theme,
                self.style.accent,
                revs,
                pedals,
                modules=section.layout == BROADCAST2_BAR,
            )
        else:
            draw_speed_row(painter, box, speed_parts(rows), theme, revs)
        if section.steer:
            inner = pedal_space(scale) // 2 if section.pedals and not bar else 0
            steering = self.steering if self.locked or self.steering is not None else STEER_SAMPLE
            painter.translate(inner, 0)
            draw_steer(painter, steer_bar(self.width() - 2 * inner, box.steer_top, scale, steering))
            painter.translate(-inner, 0)
        painter.translate(0, -down)

    def _speed_look(self):
        """(level, rev light colours, theme) the speed is drawn with: the revs as they come (in move mode a
        sample), the text's edge as the style has it."""
        level = self.level if self.locked or self.level is not None else REVS_SAMPLE
        revs = level.colours if isinstance(level, Sectors) else None
        theme = self.theme
        if self.style.text == 'shadow':
            theme = dataclasses.replace(theme, outline_color=SHADOW_OUTLINE)
        elif self.style.text == 'plain':  # on its panel: no dark edge
            theme = dataclasses.replace(theme, outline_color='#00000000')
        return level, revs, theme

    def _paint_dial(self, painter, rows, section, scale):
        """The Cockpit dial (hud.ring_box, painter.draw_ring_speed) as large as its box allows, both ways (asked
        for by a player: a larger box was empty room, a smaller one shrank the dial while the pedal bars kept
        to the box's edges): the ring, its text, the pedal bars and the steering bar at one scale, round, in the
        middle of the box."""
        box = ring_box(scale, False, section.steer)  # its pedals as arcs in the ring: no room at its sides
        if box.width > 0 and box.height > 0 and self.width() > 0 and self.height() > 0:
            scale *= min(self.width() / box.width, self.height() / box.height)
            box = ring_box(scale, False, section.steer)
            for _ in range(DIAL_FIT_STEPS):  # sizes round to whole pixels: a little smaller where it is over
                if box.width <= self.width() and box.height <= self.height():
                    break
                scale *= DIAL_FIT_STEP
                box = ring_box(scale, False, section.steer)
        level, revs, theme = self._speed_look()
        across = max(0.0, (self.width() - box.width) / 2)
        down = max(0.0, (self.height() - box.height) / 2)
        painter.save()
        painter.translate(across, down)
        # The pedals as arcs inside the ring (asked for by the user on 2026-12-12), no bars at the box's edges.
        pedals = (self.pedals or ((None, None) if self.locked else PEDALS_SAMPLE)) if section.pedals else None
        draw_ring_speed(painter, box, speed_parts(rows), theme, revs, getattr(level, 'share', None), pedals)
        if section.steer:
            inner = 0
            steering = self.steering if self.locked or self.steering is not None else STEER_SAMPLE
            painter.translate(inner, 0)
            draw_steer(painter, steer_bar(box.width - 2 * inner, box.steer_top, scale, steering))
        painter.restore()

    def _paint_row_marks(self, painter, rows, scale, down, width=None):
        """The Broadcast style's marks on a list: a faint line between its rows, the player's own row
        lit, and each driver's class colour as a strip at the left (Row.own, Row.class_color)."""
        if len(rows) < 3:
            return
        lines = self._lines(rows, scale)
        bands = row_bands(lines, cap_height)
        strip = max(3.0, 4 * scale)
        width = width or self.width()
        # The player's own row in the Highlight colour (Theme.accent_color, yellow at first), faint: never the red
        # accent, which looked as if the driver did something wrong (the user, 2026-12-10).
        own_row = (
            *QColor(self.theme.accent_color).getRgb()[:3],
            OWN_ROW2_ALPHA if self.style.name == BROADCAST2 else OWN_ROW[3],
        )
        blank = blank_rows(rows)  # no lines over rows of no car
        painter.save()
        painter.setPen(Qt.NoPen)
        for index, (row, (top, bottom)) in enumerate(zip(rows, bands)):
            top, bottom = top + down, bottom + down
            if row.own:
                painter.fillRect(QRectF(0, top, width, bottom - top), QColor(*own_row))
            if row.class_color:
                painter.fillRect(QRectF(0, top, strip, bottom - top), QColor(shaded(row.class_color)))
            if index > blank:
                painter.fillRect(QRectF(0, top, width, 1), QColor(*ROW_LINE))
        painter.restore()

    def _paint_strips(self, painter, rows, scale, down, width=None):
        """Broadcast Pro's Standings, as the concept's "Apex Slash" list: each row on a dark strip of its own
        leaning as a forward slash, a thin gap between them, the column headings' strip charcoal, each driver's class
        colour as a slanted strip at its left, and each position (Row.badge, in the room its text keeps,
        styles.BADGE_ROOM) dark on a white slanted badge. The player's own row in the Highlight colour (Theme.accent_color,
        yellow at first; the user, 2026-12-10: red felt as if the driver did something wrong): a lighter strip, a rail
        and the position's badge in it. Every strip as tall as the others, centred on its text, and inside the box,
        whatever the line spacing (reported by the user on 2026-12-10: with a wide spacing the first and the last
        place were cut off), the badge inside its strip. The lap row on top is the red header strip (_paint_header).
        With fewer than three rows the section's panel, as elsewhere."""
        if len(rows) < 3:
            self._paint_panel(painter, width=width)
            return
        lines = self._lines(rows, scale)
        bands = row_bands(lines, cap_height)
        width = width or self.width()
        gap = max(2.0, 2 * scale)
        heading = 1 if self.style.header and has_heading(rows) else 0
        left = round(MARGIN * scale)
        strip = max(3.0, 4 * scale)
        panel = QColor(*self.style.panel)
        highlight = QColor(self.theme.accent_color)
        middles = [line.baseline + down - cap_height(line.size) / 2 for line in lines]
        # Half a strip's height: the narrowest row's band (row_bands; the first and the last rows' reach further,
        # and a row under a class line), so each strip stays inside its own band, the last one inside the box.
        blank = blank_rows(rows)  # no strips for rows of no car
        halves = [(bottom - top) / 2 for top, bottom in bands[heading:]]
        half = min([*halves, *(line.size * 0.95 for line in lines[heading:])]) - gap / 2 if halves else 0.0
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        for index, (row, line, (top, bottom)) in enumerate(zip(rows, lines, bands)):
            if index < max(heading, blank):
                continue
            middle = middles[index]
            box = QRectF(
                0, middle - half, width, max(1.0, 2 * half)
            )  # under a class line as tall as the others
            if row.rule:
                # The class line in the middle of the room between the strip above and this one, its label as
                # large as that room allows (reported by the user on 2026-12-10: the first place of each class was
                # cut off where its strip stopped short of the line).
                above = middles[index - 1] + half if index > 0 else 0.0
                room = box.top() - above
                label = min(round(line.size * RULE_LABEL), round(room * 0.8))
                colour = self.theme.accent_color if not row.rule_color else row.rule_color
                draw_rule_at(
                    painter,
                    self._lead + left,
                    width - self._lead - left,
                    (above + box.top()) / 2,
                    line,
                    label,
                    QColor(shaded(colour)),
                    QColor(0, 0, 0, 0),
                )
                painter.setPen(Qt.NoPen)
            slant = min(box.height() * 0.3, left * 0.8)
            if row.own:
                colour = QColor(*lighter(self.style.panel, OWN_ROW2_LIGHT))
            elif not row.badge and index == heading and heading:
                colour = QColor(*second_panel(self.style))  # the column headings under the lap row: charcoal
            else:
                colour = panel
            rail = QColor(shaded(row.class_color)) if row.class_color else highlight if row.own else None
            draw_strip(painter, box, slant, colour, strip, rail)
            if row.badge:
                x = self._lead + left + (FLAG_WIDTH * line.size if row.flag else 0)
                room = text_advance(BADGE_ROOM[:-1], line.size)
                draw_position(
                    painter,
                    x,
                    room,
                    line.baseline + down,
                    line.size,
                    row.badge,
                    highlight if row.own else QColor(*BADGE2_FILL),
                    2 * min(middle - box.top(), box.bottom() - middle) - gap,
                    None,
                    row.arrow,
                    row.arrow_since,
                    QColor(*BADGE_INK),
                    slant=slant * 0.7,
                )
        painter.restore()

    def _paint_telemetry(self, painter, rows, scale, down, width=None, height=None):
        """Broadcast Pro's Vehicle status and its single gauges (styles.TELEMETRY_LAYOUTS: Health, Fuel, Tires, Fuel to
        finish, Draft; asked for by the user on 2026-12-10, a TV telemetry look): each item on a slanted strip of its
        own with a rail of the accent down its left edge, a gap between them, its bar on the strip; an item's name
        (styles.tab_row) on a slanted tab of the accent, deepened where white would not read on it (readable_fill).
        Vehicle status's VEHICLE is the accent strip on top (_paint_header). `height`: the panel's (it may end above the box's)."""
        if not rows:
            return
        style = self.style
        lines = self._lines(rows, scale)
        width = width or self.width()
        height = min(height or self.height(), self.height())
        heading = 1 if style.header and has_heading(rows) and len(rows) > 1 else 0
        margin = round(MARGIN * scale)
        gap = max(2.0, 2 * scale)
        spans = self._telemetry_spans(rows, lines, scale, down, height)
        panel = QColor(*style.panel)
        rail = QColor(shaded(style.accent))
        tab = QColor(shaded(readable_fill(style.accent)))
        tabbed = self.laid.layout == BROADCAST2_STATUS
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        for index in range(heading, len(rows)):
            row, line = rows[index], lines[index]
            top, bottom = spans[index]
            box = QRectF(0, top + gap / 2, width, max(1.0, bottom - top - gap))
            slant = min(box.height() * 0.3, margin * 0.8)
            painter.fillPath(angular_path(box, slant), panel)
            if row.right and row.text and (tabbed or index == heading):
                lower = min(box.bottom(), line.baseline + down + line.size * 0.3)
                lean = slant * ((lower - box.top()) / box.height())  # the panel's left edge leans that far
                right = margin + text_advance(row.text, line.size) + margin * 0.8
                painter.fillPath(slanted_path(slant - lean, box.top(), right + lean, lower, lean, lean), tab)
            painter.fillPath(rail_path(box, slant, self._rail()), rail)  # the neon edge over the tab too
        painter.restore()

    def _paint_badges(self, painter, rows, scale, down, width=None, height=None):
        """The Cockpit and Minimal Standings' marks, as in their concepts: Cockpit's own row lit in a rounded
        band (the Standings only: Nearby cars marks it by its yellow name and badge), and each position (Row.badge) drawn in the room its text keeps (styles.BADGE_ROOM): on Cockpit
        a square badge in the driver's class colour (a faint one in a race of one class), every badge the
        same size; on Minimal faint, without a badge (painter.draw_position). Cockpit's head bar and flag box
        (Row.band) with any number of rows: the yellow flag for one car is two (reported by the user on 2026-12-10:
        the names showed without the YELLOW FLAG box until a second car joined)."""
        cockpit = self.style.name == 'cockpit'
        banded = cockpit and any(row.band for row in rows)
        if len(rows) < 3 and not banded:
            return
        lines = self._lines(rows, scale)
        bands = row_bands(lines, cap_height)
        width = width or self.width()
        if banded:
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            with self._whole_box(painter):  # the head across the whole panel, also one widened by hand
                across = self.width() if self._lead else width
                self._paint_bands(painter, rows, lines, bands, down, across, height or self.height(), scale)
            painter.restore()
        if len(rows) < 3:
            return  # the badges and the own row only in a list
        inset = max(2.0, 3 * scale)
        left = round(MARGIN * scale)
        outline = None if cockpit else SHADOW_OUTLINE
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        side = None
        for row, line, (top, bottom) in zip(rows, lines, bands):
            top, bottom = top + down, bottom + down
            tall = bottom - top
            # Not in Nearby cars (reported by the user on 2026-12-12: its yellow name and badge are enough, and the
            # band, a little shorter than the row, made the row look narrower).
            if cockpit and row.own and self.section.name != 'players':
                painter.setBrush(QColor(*OWN_ROW))
                # As tall as the row, its middle at the middle of the name's capitals (asked for by the user on
                # 2026-12-12: 2 px shorter, it made the row look narrower, and the name should not sit low in it).
                middle = down + line.baseline - cap_height(line.size) / 2
                # Never up to a class line above it (the user, 2026-12-23: it covered the foot of BLU).
                half = min(middle - top, bottom - middle) if row.rule else tall / 2
                band = QRectF(inset, middle - half, width - 2 * inset, 2 * half)
                painter.drawRoundedRect(band, half * 0.6, half * 0.6)
            if not row.badge:
                continue
            x = left + (FLAG_WIDTH * line.size if row.flag else 0)
            room = text_advance(
                BADGE_ROOM[:-1], line.size
            )  # its digits' room (rstrip takes figure spaces too)
            fill, ink = None, None
            if cockpit:
                if side is None:  # one size for every badge: the first row's, the rows are alike
                    # Clear of a class line in the gap above its row (painter.RULE_MIDDLE).
                    side = min(tall * 0.78, room * 0.92, line.size * BADGE_SIDE)
                if row.class_color:  # its class's colour, the white number on it
                    fill = QColor(shaded(row.class_color))
                    fill.setAlpha(BADGE_ALPHA)
                else:  # white, the player's yellow, the number dark
                    fill = QColor(BADGE_OWN) if row.own else QColor(*BADGE_PLAIN)
                    ink = QColor(*BADGE_INK)
            draw_position(
                painter,
                x,
                room,
                line.baseline + down,
                line.size,
                row.badge,
                fill,
                side or 0.0,
                outline,
                row.arrow,
                row.arrow_since,
                ink,
            )
        painter.restore()

    def _paint_bands(self, painter, rows, lines, bands, down, width, height, scale):
        """The Cockpit Standings' head bar and yellow band (Row.band, styles.list_with_lap; from the user's ideas of
        2026-12-09): the head row on a darker strip across the top with the flag's box in its colour behind its text
        at the right (GREEN FLAG, YELLOW FLAG, FINISH), and a row of its own as a band across in its colour. Each
        reaches halfway into the gaps beside it, the head up to the panel's top and the last row down to its foot
        (`height`: the panel's, it may end above the box's), inside its round corners."""
        panel = QPainterPath()
        panel.addRoundedRect(QRectF(0, 0, width, height), self.style.radius, self.style.radius)
        painter.save()
        painter.setClipPath(panel)
        last = len(rows) - 1

        def strip_of(index):
            # From halfway into the gap above (the box's top for the head) to halfway into the gap below (its foot for
            # the last row), inside the box: the words go in the middle of what shows.
            top, bottom = bands[index]
            above = (top + bands[index - 1][1]) / 2 + down if index else 0.0
            below = (bottom + bands[index + 1][0]) / 2 + down if index < last else float(height)
            return max(0.0, above), min(float(height), below)

        for index, (row, line) in enumerate(zip(rows, lines)):
            if not row.band or row.band == HEAD_MORE:
                continue  # its second line (styles.split_head): drawn with the head
            above, below = strip_of(index)
            more = index == 0 and index < last and rows[1].band == HEAD_MORE
            lines_below = [strip_of(1)] if more else []  # the head's second line, under it
            if lines_below:
                below = lines_below[0][1]
            if below - above < 1:
                continue
            strip = QRectF(0, above, width, below - above)
            margin = round(MARGIN * scale)
            size = line.size
            baseline = strip.center().y() + cap_height(size) / 2
            label = text_advance(row.band_label, size)
            ink = QColor(row.band_ink or '#000000')
            if index == 0:  # the head: its words at the left, the flag's box at the right (none on the grid)
                box = label + 2 * margin if row.band_label else 0.0
                painter.fillRect(strip, QColor(*HEAD_STRIP))
                if box:
                    painter.fillRect(QRectF(width - box, strip.y(), box, strip.height()), QColor(row.band))
                room = width - self._lead - box - 2 * margin
                # Each line of words in the middle of its own row's part of the strip, all at one size.
                parts = [(row.band_text, above, lines_below[0][0] if more else below)]
                if more:
                    parts.append((rows[1].band_text, *lines_below[0]))
                size = min(
                    head_words_size(words, line.size, room, end - start, text_advance, cap_height)
                    for words, start, end in parts
                )
                for words, start, end in parts:
                    at = (start + end) / 2 + cap_height(size) / 2
                    outlined_text(
                        painter, self._lead + margin, at, words, size, QColor(self.theme.text_color), CLEAR
                    )
                outlined_text(painter, width - box + margin, baseline, row.band_label, line.size, ink, CLEAR)
            else:  # the yellow band: the flag and its sector once, in the middle (styles.yellow_band)
                painter.fillRect(strip, QColor(row.band))
                room = width - 2 * margin
                if label > room > 0:  # a narrow Standings: smaller, never cut
                    size *= room / label
                    label = text_advance(row.band_label, size)
                    baseline = strip.center().y() + cap_height(size) / 2
                outlined_text(painter, (width - label) / 2, baseline, row.band_label, size, ink, CLEAR)
        painter.restore()

    def _paint_shade(self, painter):
        """A banner's box: the race leader's in one grey (LEADER_GREY), the Battle and Watched
        banners' shaded from grey at the left to black at the right (BANNER_SHADE). In a HUD style:
        Broadcast's dark slab with an accent block at its left, Cockpit's rounded pill, or Minimal's
        accent line under the text and no box."""
        style = self.style
        if style.name != CLASSIC:
            self._paint_styled_banner(painter, style)
            return
        if self.section.name == 'leader':
            brush = grounded(LEADER_GREY)
        else:
            brush = QLinearGradient(0, 0, self.width(), 0)
            brush.setColorAt(0.0, grounded(BANNER_SHADE[0]))
            brush.setColorAt(1.0, grounded(BANNER_SHADE[1]))
        painter.setPen(Qt.NoPen)
        painter.setBrush(brush)
        painter.drawRoundedRect(QRectF(self._piece_rect()), 6, 6)

    def _paint_styled_banner(self, painter, style):
        """_paint_shade in a HUD style (turbohud.core.styles)."""
        box = QRectF(self.rect())
        # The fastest lap banner in the fastest lap's purple, as in F1's graphics; the others in the style's.
        passed = self._live_battle() is not None and self.banner.passed  # a live battle after the pass
        accent = FASTEST_ACCENT if self.section.name == 'fastest' or passed else style.accent
        if self.section.name == 'flagalert':
            accent = FLAG_ALERT
        painter.setPen(Qt.NoPen)
        if style.name in ('broadcast', BROADCAST2):
            painter.setBrush(QColor(*style.panel))
            painter.drawRoundedRect(box, style.radius, style.radius)
            block = max(4.0, box.height() * BANNER_BLOCK)
            painter.fillRect(QRectF(0, 0, block, box.height()), QColor(shaded(accent)))
        elif style.name == 'cockpit':
            radius = box.height() / 2
            painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
            painter.setBrush(grounded((*style.panel[:3], BANNER_PANEL_ALPHA)))
            painter.drawRoundedRect(box.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)
            dot = box.height() * 0.12
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(shaded(accent)))
            painter.drawEllipse(QPointF(radius * 0.8, box.center().y()), dot, dot)
        else:  # Minimal: only a short accent line under the text
            thick = max(2.0, box.height() * 0.05)
            width = box.width() * 0.3
            painter.fillRect(
                QRectF((box.width() - width) / 2, box.height() - thick - 1, width, thick),
                QColor(shaded(accent)),
            )

    def _paint_leader_banner(self, painter, rows, winner, inset):
        """The Broadcast race leader banner (hud.leader_box), as in the concept: its slab as long as its text
        (the whole box for the winner, the flag at its right end), a block of the accent at the left with P1
        in it, then the title small over the driver's name, in capitals. Its size follows the box's height. A
        new leader's in the middle of a wider box, as the banners always were (2026-12-06)."""
        style = self.style
        sample = leader_box(self.laid.samples[0], 1.0, text_width, self.laid.end)
        scale = self._piece_height() / sample.height if sample.height else 1.0
        box = leader_box(rows, scale, text_width)
        end = self.width()  # the box is the graphic (hud.GRAPHIC_LAYOUTS): its slab fills it
        start = 0.0
        painter.translate(start, 0)
        painter.setPen(Qt.NoPen)
        painter.setBrush(grounded((*style.panel[:3], 235)))
        painter.drawRoundedRect(QRectF(0, 0, end, self._piece_height()), style.radius, style.radius)
        slab = QPainterPath()
        slab.addRoundedRect(QRectF(0, 0, end, self._piece_height()), style.radius, style.radius)
        painter.save()
        painter.setClipPath(slab)  # the block's left corners as round as the slab's, as in the concept
        painter.fillRect(
            QRectF(0, 0, box.block, self._piece_height()), QColor(shaded(readable_fill(style.accent)))
        )
        painter.restore()
        if winner:
            self._paint_checkers(painter, inset)
        draw_leader_text(painter, box, rows, self._piece_height(), self.theme, end - (inset if winner else 0))
        painter.translate(-start, 0)

    def _paint_laps(self, painter, rows, section):
        """The Cockpit My laps card (hud.laps_box, painter.draw_laps) as large as the box's height allows, as wide as
        the box; its sectors as the race has them (in move mode a sample), none with Sector bars off."""
        sample = laps_box(1.0, section.sectors)
        scale = (
            min(self._piece_height() / sample.height, self.width() / sample.width) if sample.height else 1.0
        )
        box = laps_box(scale, section.sectors)
        level = self.level if isinstance(self.level, Sectors) else (None if self.locked else SECTORS_SAMPLE)
        sectors = level.colours if level is not None and self.sector_bars else ()
        draw_laps(painter, box, rows, sectors, self.theme, self.width())

    def _paint_tiles(self, painter, rows, section):
        """A Cockpit card of tiles (hud.tiles_box, painter.draw_tiles) as large as the box's height allows; each tile
        at least as wide as the sample's, so the card keeps its width while its numbers change."""
        sample = tiles_box(section.samples[0], 1.0)
        scale = (
            min(self._piece_height() / sample.height, self.width() / max(sample.width, 1))
            if sample.height
            else 1.0
        )
        draw_tiles(painter, tiles_box(rows, scale, section.samples[0]), rows, self.theme)

    def _paint_penalty(self, painter, rows, section):
        """The Penalties box in Broadcast or Cockpit (hud.penalty_box, painter.draw_penalty): its size follows
        the box's height, as the leader banner's; the box is the graphic (hud.GRAPHIC_LAYOUTS)."""
        sample = penalty_box(section.samples[0], 1.0, text_width, section.layout)
        scale = self._piece_height() / sample.height if sample.height else 1.0
        box = penalty_box(rows, scale, text_width, section.layout)
        orange = section.background or '#ff8c1a'
        draw_penalty(
            painter,
            box,
            rows,
            self.width(),
            self._piece_height(),
            self.theme,
            orange,
            section.layout in (BROADCAST_PENALTY, BROADCAST2_PENALTY),
            angular=section.layout == BROADCAST2_PENALTY,
        )

    def _live_battle(self):
        """The Battle shown live with its gap (core.battle.Battles.live: Broadcast, Broadcast Pro), or None."""
        battle = self.banner if self.section.name == 'battle' and self.locked else None
        if (
            battle is None
            or getattr(battle, 'gap', None) is None
            or self.style.name not in LIVE_BATTLE_STYLES
        ):
            return None
        return battle

    def _live_battle_names(self, parts):
        """For a live battle: the drivers' row taken out of `parts` (its text left empty, its place kept), and
        (its rows, where it is drawn from, the row) for _paint_battle_names; else None. `parts` changed in place."""
        if self._live_battle() is None or not parts:
            return None
        part, at = parts[-1]
        row = part[-1]
        if row.text.count('  ') < 2:
            return None
        parts[-1] = ([*part[:-1], replace(row, text='', tail='')], at)
        return parts[-1][0], at, row

    def _paint_battle_names(self, painter, scale, inset, rows, at, row):
        """A live battle's drivers with the gap between them on a box (asked for by the user on 2026-12-10, from
        the mockups): gold, red under BATTLE_CLOSE_GAP, green after the pass (the passer's lead); slanted in
        Broadcast Pro, rounded in Broadcast. From `at` (Broadcast Pro, after its title) or in the middle (Broadcast)."""
        battle = self._live_battle()
        ahead, gap, behind = row.text.split('  ', 2)  # 'A  0.62  B' (race.battle_banner)
        line = self._lines(rows, scale)[-1]
        size = line.size
        space = text_advance('  ', size)
        pad = size * 0.3
        box_width = text_advance(gap, size) + 2 * pad
        tall = cap_height(size) + size * 0.5
        lean = tall * 0.3 if self.style.name == BROADCAST2 else 0.0  # its box leans: room after it
        total = text_advance(ahead, size) + space + box_width + lean + space + text_advance(behind, size)
        x = at if self.style.name == BROADCAST2 else (self.width() - inset - total) / 2
        white = QColor(self.theme.text_color)
        outline = QColor(0, 0, 0, 0)
        outlined_text(painter, x, line.baseline, ahead, size, white, outline)
        x += text_advance(ahead, size) + space
        colour = live_gap_colour(battle)
        top = line.baseline - cap_height(size) / 2 - tall / 2
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        if lean:
            painter.fillPath(
                slanted_path(x, top, x + box_width + lean, top + tall, lean, lean), QColor(colour)
            )
        else:
            painter.setBrush(QColor(colour))
            painter.drawRoundedRect(QRectF(x, top, box_width, tall), 3, 3)
        painter.restore()
        outlined_text(painter, x + pad, line.baseline, gap, size, QColor(BATTLE_INK), outline)
        x += box_width + lean + space
        outlined_text(painter, x, line.baseline, behind, size, white, outline)

    def _banner_parts(self, rows, scale, left, inset):
        """[(rows, left)] to draw: the rows from `left` as ever, but a banner with its title in a box (the Cockpit
        banners, the Broadcast fastest lap) in two: the title at the left, and the rest (the driver, the time) in the
        middle of the room after it (asked for by the user on 2026-12-10: a short name left the card empty after the
        time). Measured with its digits as zeros, so it stays put; never left of where it was."""
        row = rows[0] if len(rows) == 1 else None
        title = title_of(row) if row is not None else ''
        if not title or self.laid.layout not in (
            COCKPIT_BANNER,
            BROADCAST_FASTEST,
            BROADCAST2_BANNER,
            BROADCAST2_FASTEST,
        ):
            return [(rows, left)]
        size = self._lines(rows, scale)[0].size
        head = title + TITLE_GAP
        rest = replace(row, text=row.text[len(head) :])
        after = left + text_advance(head, size)
        margin = Sizes.for_scale(scale).margin
        room = self.width() - inset - after - 2 * margin
        needed = text_advance(steady_text(rest.text + rest.tail), size)
        shift = max(0.0, (room - needed) / 2)
        return [([replace(row, text=head, tail='')], left), ([rest], after + shift)]

    def _paint_title_block(self, painter, rows, scale):
        """The Broadcast fastest lap banner (styles.BROADCAST_FASTEST): its slab as long as its text, a
        name shorter than the box was made for leaving no empty slab, and the block of the fastest lap's
        purple from the left edge to halfway into the gap after the title, which the text draws in. In the
        middle of a wider box, as the banners always were (reported by the user on 2026-12-06: it hung at
        the box's left, off the screen's middle). Returns where the slab starts, for its text."""
        style = self.style
        sizes = Sizes.for_scale(scale)
        row = rows[0] if rows else None
        size = sizes.title if row is None or row.style == 'title' else sizes.medium
        end = self.width()  # the box is the graphic (hud.GRAPHIC_LAYOUTS): its slab fills it
        start = 0.0
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(*style.panel))
        painter.drawRoundedRect(QRectF(start, 0, end, self._piece_height()), style.radius, style.radius)
        title = title_of(row) if row is not None else ''
        if title:
            right = min(end, sizes.margin + text_advance(title, size) + text_advance(TITLE_GAP, size) / 2)
            slab = QPainterPath()
            slab.addRoundedRect(QRectF(start, 0, end, self._piece_height()), style.radius, style.radius)
            painter.save()
            painter.setClipPath(slab)  # its left corners as round as the slab's, as in the concept
            colour = FLAG_ALERT if self.section.name == 'flagalert' else FASTEST_ACCENT
            painter.fillRect(QRectF(start, 0, right, self._piece_height()), QColor(shaded(colour)))
            painter.restore()
        return start

    def _paint_cockpit_banner(self, painter, rows, scale):
        """A Cockpit banner (hud.COCKPIT_BANNER): a card with round corners, its title (styles.title_of) in a box of
        the banner's colour from the left edge to halfway into the gap after it, white on it."""
        style = self.style
        sizes = Sizes.for_scale(scale)
        row = rows[0] if rows else None
        size = sizes.title if row is None or row.style == 'title' else sizes.medium
        card = QPainterPath()
        card.addRoundedRect(
            QRectF(self._piece_rect()).adjusted(0.5, 0.5, -0.5, -0.5), style.radius, style.radius
        )
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
        painter.setBrush(grounded((*style.panel[:3], BANNER_PANEL_ALPHA)))
        painter.drawPath(card)
        title = title_of(row) if row is not None else ''
        if title:
            right = min(
                self.width(), sizes.margin + text_advance(title, size) + text_advance(TITLE_GAP, size) / 2
            )
            painter.setClipPath(card)
            colour = COCKPIT_BANNER_BOXES.get(self.section.name, style.accent)
            painter.fillRect(QRectF(0, 0, right, self._piece_height()), QColor(shaded(readable_fill(colour))))

        painter.restore()

    def _paint_leader2(self, painter, rows, winner, inset):
        """Broadcast Pro's race leader banner (styles.BROADCAST2_LEADER) in Broadcast's box (hud.leader_box), as the
        user's concept (2026-12-10): a near-black slab under a raised tab, leaning as a forward slash at its right
        end; P1 dark on a white block at its left, a red slash after it; the title (NEW RACE LEADER, RACE WINNER) in
        white on a red tab standing above the slab after the block, a thin red line along the slab's top from the
        tab on and along its foot; the driver's name big in capitals from the left. At its right end, in the room
        kept for the winner's flag (Section.end), two red slashes; for the winner the checkered flag there instead."""
        style = self.style
        height = self._piece_height()
        sample = leader_box(self.laid.samples[0], 1.0, text_width, self.laid.end)
        scale = height / sample.height if sample.height else 1.0
        box = leader_box(rows, scale, text_width)
        end = self.width()
        full = banner_slant(height, Sizes.for_scale(scale).margin)
        room = 0.0 if winner else min(end_room(self.laid, height), height * 0.9)
        slab_end = end - room
        title = rows[0].text if len(rows) > 1 else ''
        tab_bottom = height * LEADER2_TAB if title else 0.0
        top = tab_bottom * 0.6  # the slab under the tab's lower part
        slant = full * (height - top) / height  # every edge at the same angle
        tab_slant = full * tab_bottom / height
        red = QColor(shaded(style.accent))  # the lines and the slashes: the accent as chosen, neon or not
        fill = QColor(shaded(readable_fill(style.accent)))  # the tab: white reads on it
        thin = max(2.0, height * 0.06)
        block = box.block + slant / 2
        slab = slanted_path(0, top, slab_end, height, slant)
        painter.setPen(Qt.NoPen)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillPath(slab, grounded((*style.panel[:3], 235)))
        painter.fillPath(slanted_path(0, top, block, height, slant), QColor(*BADGE2_FILL))
        painter.fillPath(slanted_path(block - slant, top, block + thin, height, slant, slant), red)
        tab = QRectF()
        if title:
            pad = box.title_size * 0.9
            left = block + thin + pad * 0.3
            wide = text_width(title.upper(), box.title_size) + 2 * pad
            tab = QRectF(left, 0, wide, tab_bottom)
            painter.fillPath(
                slanted_path(left, 0, left + wide + tab_slant, tab_bottom, tab_slant, tab_slant), fill
            )
            line = left + wide + tab_slant - (tab_slant * (top / tab_bottom))  # the tab's right edge at `top`
            painter.save()
            painter.setClipPath(slab)
            painter.fillRect(QRectF(line, top, slab_end, BANNER2_EDGE), red)
            painter.restore()
        painter.save()
        painter.setClipPath(slab)
        painter.fillRect(QRectF(0, height - BANNER2_EDGE, slab_end, BANNER2_EDGE), red)
        painter.restore()
        if winner:
            self._paint_checkers(painter, inset, slab)
        else:
            self._paint_slashes(painter, slab_end + slant * 0.6, height, full, red)
        name_left = block + thin + box.title_size * 0.6
        draw_leader2_text(
            painter,
            box,
            rows,
            self.theme,
            (top, height),
            tab,
            name_left,
            QColor(*BADGE_INK),
            QColor(self.theme.text_color),
        )

    @staticmethod
    def _paint_slashes(painter, left, height, slant, colour, thin=None):
        """Broadcast Pro's two slashes ("//", as the concept's banners) from `left` (the first one's bottom
        left), `height` tall, leaning `slant`; each `thin` wide (a share of the height by default)."""
        thin = thin or max(2.0, height * 0.12)
        for index in range(2):
            x = left + index * thin * 1.9
            painter.fillPath(slanted_path(x, 0, x + thin + slant, height, slant, slant), colour)

    def _paint_banner2(self, painter, rows, scale):
        """A Broadcast Pro banner (styles.BROADCAST2_BANNER: the fastest lap, a battle, the watched driver), as
        the concept's "Apex Slash": a slab leaning as a forward slash at its right end, its title (styles.title_of) on
        a block leaning the same way, two slashes after it in the gap before the driver, and a thin line of the
        block's colour along its foot. The fastest lap's block is purple on a deep purple slab (the fastest lap's
        colour in every style), the others red on near-black."""
        style = self.style
        sizes = Sizes.for_scale(scale)
        row = rows[0] if rows else None
        size = sizes.title if row is None or row.style == 'title' else sizes.medium
        height = self._piece_height()
        end = self.width()
        slant = banner_slant(height, sizes.margin)
        slab = slanted_path(0, 0, end, height, slant)
        fastest = self.section.name == 'fastest'
        passed = self._live_battle() is not None and self.banner.passed  # OVERTAKE FOR P3: in purple too
        colour = QColor(shaded(FASTEST_ACCENT if fastest or passed else style.accent))
        if self.laid.layout == BROADCAST2_FASTEST:
            self._paint_fastest2(painter, row, size, sizes, height, slant, colour)
            return
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.fillPath(slab, grounded(FASTEST_SLAB if fastest else (*style.panel[:3], 235)))
        painter.setClipPath(slab)
        title = title_of(row) if row is not None else ''
        if title:
            gap = text_advance(TITLE_GAP, size)
            # Its foot past the title's last letter, its italic lean too: the block leans away at its top (reported
            # by the user on 2026-12-10: WATCHING and FASTEST LAP ran over the block's right end).
            right = min(end, sizes.margin + text_advance(title, size) + size * ITALIC_LEAN + gap * 0.05)
            block = (
                colour if fastest or passed else QColor(shaded(readable_fill(style.accent)))
            )  # white reads on it
            painter.fillPath(slanted_path(0, 0, right + slant, height, slant), block)
            self._paint_slashes(painter, right + gap * 0.1, height, slant, colour, max(2.0, gap * 0.08))

        painter.fillRect(QRectF(0, height - BANNER2_EDGE, end, BANNER2_EDGE), colour)
        painter.restore()

    def _paint_fastest2(self, painter, row, size, sizes, height, slant, colour):
        """Broadcast Pro's fastest lap banner (styles.BROADCAST2_FASTEST), as the user's concept (2026-12-10): a dark
        slab with its corners cut, outlined in the fastest lap's colour; a stopwatch in the room before FASTEST LAP
        (styles.ICON_ROOM), a slanted line after the title, then the driver and the time in that colour."""
        end = self.width()
        edge = max(1.5, height * 0.045)
        cut = slant * 0.7
        outline = angular_path(QRectF(edge / 2, edge / 2, end - edge, height - edge), cut)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.fillPath(outline, grounded((*self.style.panel[:3], 235)))
        painter.setPen(QPen(colour, edge))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(outline)
        title = title_of(row) if row is not None else ''
        if title:
            white = QColor(self.theme.text_color)
            room = text_advance(ICON_ROOM, size)
            middle = height / 2
            draw_stopwatch(
                painter, QPointF(sizes.margin + room * 0.4, middle), min(room * 0.8, height * 0.6), white
            )
            x = sizes.margin + text_advance(title, size) + text_advance(TITLE_GAP, size) * 0.55  # mid-gap
            lean = height * 0.18
            divider = QColor(white)
            divider.setAlpha(150)
            painter.setPen(QPen(divider, max(1.2, height * 0.035)))
            painter.drawLine(QPointF(x + lean, height * 0.2), QPointF(x - lean, height * 0.8))
        painter.restore()

    def _paint_winner(self, painter, flag_width):
        """The race winner's banner from the user's picture (WINNER_PICTURE), the flag part
        `flag_width` wide at the right end; False where the picture cannot be read."""
        ratio = self.devicePixelRatioF()
        made = winner_banner(self.width(), self._piece_height(), round(flag_width), ratio)
        if made is None:
            return False
        painter.drawImage(QRectF(self._piece_rect()), made)
        return True

    def _paint_checkers(self, painter, width, outline=None):
        """The race winner's checkered flag at the right end of the banner's box, `width` pixels
        wide: CHECKER_ROWS squares down, inside the box's rounded corners (or inside `outline`, a QPainterPath:
        Broadcast Pro's slanted slab)."""
        height = self._piece_height()
        if width <= 0 or height <= 0:
            return
        size = height / CHECKER_ROWS
        painter.save()
        box = outline
        if box is None:
            box = QPainterPath()
            box.addRoundedRect(QRectF(self._piece_rect()), 6, 6)
        painter.setClipPath(box)

        painter.setPen(Qt.NoPen)
        left = self.width() - width
        painter.setBrush(QColor(CHECKER_LIGHT))
        painter.drawRect(QRectF(left, 0, width, height))
        painter.setBrush(QColor(CHECKER_DARK))
        for column in range(math.ceil(width / size)):
            for row in range(CHECKER_ROWS):
                if (row + column) % 2:
                    x = left + column * size
                    painter.drawRect(QRectF(x, row * size, min(size, left + width - x), size))
        painter.restore()

    def _paint_blue_frame(self, painter, scale):
        """The blue flag as a frame round this section's box, at the flag's fade: wide at the
        sides, in the margin before the text, and thin at the top and bottom, where the text
        reaches nearly to the edge of a tight box (a frame as wide all round hid the heading)."""
        alpha = round(255 * min(max(self.opacity, 0.0), 1.0))
        colour = QColor(*BLUE_FLAG)
        colour.setAlpha(alpha)
        side = max(4, round(MARGIN * scale) - 3)
        edge = max(3, round(BLUE_FRAME_EDGE * scale))
        width, height = self.width(), self.height()
        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(colour)
        for rect in (
            QRectF(0, 0, side, height),
            QRectF(width - side, 0, side, height),
            QRectF(side, 0, width - 2 * side, edge),
            QRectF(side, height - edge, width - 2 * side, edge),
        ):
            painter.drawRect(rect)
        painter.restore()

    @staticmethod
    def _paint_sun(painter, centre, across):
        """The compass's small sun, `across` wide with its rays: a disc and eight rays, in COMPASS_SUN."""
        reach = across / 2
        colour = QColor(COMPASS_SUN)
        painter.setPen(QPen(colour, max(1.0, across / 10), Qt.SolidLine, Qt.RoundCap))
        for ray in range(8):
            angle = math.radians(ray * 45)
            dx, dy = math.sin(angle), -math.cos(angle)
            painter.drawLine(
                QPointF(centre.x() + dx * reach * 0.62, centre.y() + dy * reach * 0.62),
                QPointF(centre.x() + dx * reach, centre.y() + dy * reach),
            )
        painter.setPen(Qt.NoPen)
        painter.setBrush(colour)
        painter.drawEllipse(centre, reach * 0.42, reach * 0.42)

    def _paint_compass(self, painter):
        """The compass (asked for by the user on 2026-11-20): a dial that turns as the car does, under
        an arrow and a thin line that stay pointing up, the car's way; where the line crosses the
        ring is its heading, also above the dial as '047° NE'. North is up on the track map. In move
        mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, CompassView) else None
        if view is None and not self.locked:
            view = replace(COMPASS_SAMPLE, sun=self.compass_sun)
        if view is None:
            return
        layout = compass_layout(self.width(), self.height())
        if not self.locked:  # to place it
            painter.setPen(QPen(QColor(*RADAR_EDGE), 1.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        outline = QColor(self.theme.outline_color[:7])
        text = view.text
        size = layout.text_size
        advance = text_advance(text, size)
        # North from the track's sun: a small sun after the degrees, the two centred together.
        sun = size * COMPASS_SUN_SIZE if view.sun else 0.0
        gap = size * 0.3 if view.sun else 0.0
        left = (self.width() - advance - gap - sun) / 2
        outlined_text(painter, left, layout.text_baseline, text, size, QColor(self.theme.text_color), outline)
        painter.setRenderHint(QPainter.Antialiasing)
        if view.sun:
            self._paint_sun(
                painter,
                QPointF(left + advance + gap + sun / 2, layout.text_baseline - cap_height(size) / 2),
                sun,
            )
        centre, radius = QPointF(*layout.centre), layout.radius
        if self.backdrop:  # its tint: a dark disc behind the dial
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(*COMPASS_BACK))
            painter.drawEllipse(centre, radius, radius)
        painter.setPen(QPen(QColor(*COMPASS_RING), max(1.0, radius / 40)))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(centre, radius, radius)
        # The dial, turned so that the car's heading is at the top.
        for degrees in range(0, 360, COMPASS_TICK):
            angle = math.radians(degrees - view.heading)
            long = degrees % 30 == 0
            inner = radius * (0.80 if long else 0.88)
            dx, dy = math.sin(angle), -math.cos(angle)
            painter.setPen(QPen(QColor(*COMPASS_RING), max(1.0, radius / (30 if long else 60))))
            painter.drawLine(
                QPointF(centre.x() + dx * inner, centre.y() + dy * inner),
                QPointF(centre.x() + dx * radius * 0.97, centre.y() + dy * radius * 0.97),
            )
        needle = QColor(COMPASS_COLOURBLIND if self.compass_colourblind else shaded(COMPASS_NEEDLE))
        letter = max(6, round(radius * COMPASS_LETTER))
        for degrees, name in ((0, 'N'), (90, 'E'), (180, 'S'), (270, 'W')):
            angle = math.radians(degrees - view.heading)
            reach = radius * 0.60
            x = centre.x() + math.sin(angle) * reach - text_advance(name, letter) / 2
            y = centre.y() - math.cos(angle) * reach + cap_height(letter) / 2
            colour = needle if name == 'N' else QColor(self.theme.text_color)
            outlined_text(painter, x, y, name, letter, colour, outline)
        # The thin line through the dial, straight up and down, and the car's needle on it: both fixed.
        painter.setPen(QPen(QColor(*COMPASS_LINE), max(1.0, radius / 50)))
        painter.drawLine(QPointF(centre.x(), centre.y() - radius), QPointF(centre.x(), centre.y() + radius))
        arrow = radius * COMPASS_ARROW
        painter.setPen(QPen(outline, max(1.0, radius / 45)))
        painter.setBrush(needle)
        painter.drawPolygon(
            QPolygonF(
                [
                    QPointF(centre.x(), centre.y() - arrow),
                    QPointF(centre.x() + arrow * 0.6, centre.y() + arrow * 0.7),
                    QPointF(centre.x(), centre.y() + arrow * 0.35),
                    QPointF(centre.x() - arrow * 0.6, centre.y() + arrow * 0.7),
                ]
            )
        )

    def _paint_radar_face(self, painter, box):
        """The Cockpit radar's face (from the user's ideas, 2026-12-09): a faint dark square with round corners and
        a grid of dots, light enough for the road to show through. The face is its Tint (asked for by the user on
        2026-12-12), at its tint strength like every other section's: off, the dots only."""
        painter.save()
        painter.setPen(Qt.NoPen)
        if self.backdrop:
            painter.setBrush(QColor(*tinted(RADAR_COCKPIT_FACE, self.tint_level)))
            painter.drawRoundedRect(box, self.style.radius, self.style.radius)
        step = max(6.0, box.width() / 22)
        painter.setBrush(QColor(*RADAR_COCKPIT_DOTS))
        radius = max(0.8, step * 0.1)
        y = box.top() + step
        while y < box.bottom() - step / 2:
            x = box.left() + step
            while x < box.right() - step / 2:
                painter.drawEllipse(QPointF(x, y), radius, radius)
                x += step
            y += step
        painter.restore()

    def _paint_radar_band(self, painter, box, centre, per_unit, blip, length, colour):
        """The Cockpit radar's band for the nearest car on one side (race.RadarBands): across from the radar's
        edge on that side to its middle line, at the car's height and as tall as a car, so it follows the car;
        full from the car inwards, fading out towards the edge (the user, 2026-12-09, from their ideas). Red with
        the car alongside, yellow while it is close ahead or behind."""
        x = centre.x() + blip.side * per_unit
        y = centre.y() - blip.ahead * per_unit
        edge = box.left() if blip.side < 0 else box.right()
        band = QRectF(min(edge, centre.x()), y - length * 0.55, abs(centre.x() - edge), length * 1.1)
        if band.width() < 1:
            return
        full = QColor(shaded(colour))
        clear = QColor(full)
        clear.setAlpha(0)
        fade = QLinearGradient(QPointF(edge, y), QPointF(centre.x(), y))
        reach = min(max(abs(x - edge) / band.width(), 0.05), 1.0)  # where the car is along the band
        fade.setColorAt(0.0, clear)
        fade.setColorAt(reach * 0.7, full)
        fade.setColorAt(1.0, full)
        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(fade)
        painter.drawRoundedRect(band, 3, 3)
        painter.restore()

    def _paint_radar(self, painter):
        """The proximity radar: the local car in the middle heading up, the others
        where they are around it; red when beside or within RADAR_FULL behind, yellow
        when closing in behind, grey elsewhere. The whole radar fades with its opacity.
        In move mode a sample, with a border and its name."""
        view = self.radar
        if not self.locked and view is None:
            view = RadarView(BLUE_SAMPLE, RADAR_SAMPLE, cone=(30, 20))
            if not self.radar_cone:  # the sample as the race will show it
                blips = tuple(replace(blip, in_cone=None) for blip in RADAR_SAMPLE)
                view = RadarView(BLUE_SAMPLE, blips)
        if view is None:
            return
        size = min(self.width(), self.height())
        box = QRectF((self.width() - size) / 2, (self.height() - size) / 2, size, size).adjusted(1, 1, -1, -1)
        painter.setOpacity(min(max(view.opacity, 0.0), 1.0))
        painter.setBrush(Qt.NoBrush)  # no fill: the road shows through
        if not self.locked:  # to place it; in a race an outline only gets in the way of the view
            painter.setPen(QPen(QColor(*RADAR_EDGE), 1.5))
            painter.drawRoundedRect(box, 10, 10)
        # The local car sits in the middle: cars ahead count as well as those behind.
        # view.view reaches from it to the top and the bottom edge.
        centre = QPointF(box.center().x(), box.top() + box.height() * RADAR_CAR_AT)
        per_unit = box.height() * (1 - RADAR_CAR_AT) / view.view
        w, h = radar_car_size(per_unit, box.width())
        if self.style.name == TURBO:  # larger, as in its concept
            w, h = w * TURBO_RADAR_CAR, h * TURBO_RADAR_CAR
        cockpit = self.style.name == 'cockpit' and self.radar_lines  # off: the plain radar
        round_face = self.style.name == TURBO
        if round_face:
            turbo.draw_radar_face(painter, box, self.style, self.backdrop)
            banded = (
                self.radar_bands.update(view, time.monotonic())
                if view is self.radar
                else radar_side_blips(view)
            )
            for blip in banded:
                side_colour = BEHIND_COLOR if abs(blip.ahead) < CAR_LENGTH else LIFT_COLOR
                turbo.draw_radar_side(painter, box, centre, blip.side, side_colour)
        elif cockpit:
            # As in the user's ideas (2026-12-09): the bands under the lines, a line down the middle and one across
            # at the nose and at the tail of the local car, so a car beside shows against its length.
            self._paint_radar_face(painter, box)
            painter.setClipRect(box)
            # In a race held from frame to frame (RadarBands); the move-mode sample as it is.
            banded = (
                self.radar_bands.update(view, time.monotonic())
                if view is self.radar
                else radar_side_blips(view)
            )
            for blip in banded:
                band_colour = BEHIND_COLOR if abs(blip.ahead) < CAR_LENGTH else LIFT_COLOR
                self._paint_radar_band(painter, box, centre, per_unit, blip, h, band_colour)
            painter.setClipping(False)
            painter.setPen(QPen(QColor(*RADAR_COCKPIT_LINES), 1))
            painter.drawLine(QPointF(centre.x(), box.top() + 6), QPointF(centre.x(), box.bottom() - 6))
            # The two across thicker (the user, 2026-12-09), growing with the radar.
            painter.setPen(QPen(QColor(*RADAR_COCKPIT_LINES), max(2.0, box.width() * RADAR_COCKPIT_ACROSS)))
            for across in (centre.y() - h / 2, centre.y() + h / 2):
                painter.drawLine(QPointF(box.left() + 6, across), QPointF(box.right() - 6, across))
        else:
            banded = []
            painter.setPen(QPen(QColor(*RADAR_LINES), 1))
            painter.drawLine(QPointF(centre.x(), box.top() + 6), QPointF(centre.x(), box.bottom() - 6))
            painter.drawLine(QPointF(box.left() + 6, centre.y()), QPointF(box.right() - 6, centre.y()))
        painter.setClipRect(box)

        def car(ahead, side, angle, color):
            painter.save()
            painter.translate(centre.x() + side * per_unit, centre.y() - ahead * per_unit)
            painter.rotate(math.degrees(angle))
            if cockpit or round_face:  # brighter cars with a firmer outline (a player, 2026-12-12)
                color = RADAR_COCKPIT_OTHER if color == RADAR_OTHER else color
                pen, width = RADAR_COCKPIT_CAR_PEN
                painter.setPen(QPen(QColor(*pen), width))
            else:
                painter.setPen(QPen(QColor(0, 0, 0, 160), 1))
            painter.setBrush(QColor(shaded(color)))
            painter.drawRoundedRect(QRectF(-w / 2, -h / 2, w, h), w / 4, w / 4)
            painter.restore()

        def cone(blip):
            """The slipstream behind a car ahead: from its tail, the event's reach long
            and its angle to each side; brighter when the local car is in it."""
            reach, spread = view.cone
            painter.save()
            if round_face:  # inside the face
                face = QPainterPath()
                face.addEllipse(box)
                painter.setClipPath(face, Qt.IntersectClip)
            painter.translate(centre.x() + blip.side * per_unit, centre.y() - blip.ahead * per_unit)
            painter.rotate(math.degrees(blip.angle))
            tail, radius = h / 2, reach * per_unit
            points = [QPointF(0, tail)]
            for step in range(CONE_STEPS + 1):
                turn = math.radians(-spread + 2 * spread * step / CONE_STEPS)
                points.append(QPointF(radius * math.sin(turn), tail + radius * math.cos(turn)))
            color = QColor(shaded(DRAFT_COLOR))
            color.setAlpha(CONE_IN if blip.in_cone else CONE_OUT)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawPolygon(QPolygonF(points))
            painter.restore()

        if view.cone is not None:
            for blip in view.blips:
                if blip.in_cone is not None:
                    cone(blip)

        def blip_color(blip):
            if blip.seconds is not None and blip.seconds <= RADAR_FULL:
                return BEHIND_COLOR
            if blip.seconds is not None and blip.seconds <= view.within:
                return LIFT_COLOR
            return RADAR_OTHER

        def edge(blip, color):
            """A car past the bottom edge (behind; radar_edge_blips): an arrow pointing its
            way, fainter the further off it is."""
            points, opacity = radar_arrow(
                centre.x() + blip.side * per_unit,
                blip.ahead > 0,
                (box.left(), box.top(), box.right(), box.bottom()),
                w,
                blip.seconds,
                view.within,
            )
            painter.save()
            painter.setOpacity(painter.opacity() * opacity)
            pen = QPen(QColor(*RADAR_ARROW_PEN[0]), RADAR_ARROW_PEN[1])
            pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(pen)
            painter.setBrush(QColor(shaded(color)))
            painter.drawPolygon(QPolygonF([QPointF(*point) for point in points]))
            painter.restore()
            if blip.flag:
                middle = sum(x for x, _y in points) / len(points)
                carried(blip, middle, min(y for _x, y in points) - flag_size * 0.6)

        flag_size = max(RADAR_FLAG_LEAST, h * RADAR_FLAG)

        def carried(blip, x, y):
            """The flag a car carries (capture the flag), upright and inside the radar."""
            half = flag_size / 2
            x = min(max(x, box.left() + half), box.right() - half)
            draw_carried_at(painter, x, max(y, box.top() + half), flag_size, blip.flag)

        def class_colour(blip):  # its class's colour, in colour-blind colours where chosen
            return radar_class_colour(blip.class_color, self.colour_blind)

        for blip in view.blips:
            if abs(blip.ahead) > view.view:
                continue  # an arrow at the edge, drawn last (edge)
            color = blip_color(blip)
            if any(blip is other for other in banded):  # its band shows the warning: the car white over it
                car(blip.ahead, blip.side, blip.angle, class_colour(blip) or RADAR_ME)
            elif blip.class_color is None:
                car(blip.ahead, blip.side, blip.angle, color)
            else:
                # Another class: filled in its class's colour, the warning (red, yellow) as its outline.
                car(blip.ahead, blip.side, blip.angle, class_colour(blip))
                if color != RADAR_OTHER:
                    painter.save()
                    painter.translate(centre.x() + blip.side * per_unit, centre.y() - blip.ahead * per_unit)
                    painter.rotate(math.degrees(blip.angle))
                    painter.setPen(QPen(QColor(shaded(color)), RADAR_CLASS_WARNING))
                    painter.setBrush(Qt.NoBrush)
                    pad = RADAR_CLASS_WARNING / 2
                    painter.drawRoundedRect(
                        QRectF(-w / 2 - pad, -h / 2 - pad, w + 2 * pad, h + 2 * pad), w / 4, w / 4
                    )
                    painter.restore()
            if blip.touching:  # touching the local car: a thick orange outline, over any other
                painter.save()
                painter.translate(centre.x() + blip.side * per_unit, centre.y() - blip.ahead * per_unit)
                painter.rotate(math.degrees(blip.angle))
                painter.setPen(QPen(QColor(shaded(RADAR_CONTACT)), RADAR_CONTACT_PEN))
                painter.setBrush(Qt.NoBrush)
                pad = RADAR_CONTACT_PEN / 2
                painter.drawRoundedRect(
                    QRectF(-w / 2 - pad, -h / 2 - pad, w + 2 * pad, h + 2 * pad), w / 4, w / 4
                )
                painter.restore()
                continue  # the slipstream's cyan outline would hide it
            if blip.in_cone:  # the car being drafted: a cyan outline
                painter.save()
                painter.translate(centre.x() + blip.side * per_unit, centre.y() - blip.ahead * per_unit)
                painter.rotate(math.degrees(blip.angle))
                painter.setPen(QPen(QColor(shaded(DRAFT_COLOR)), 2))
                painter.setBrush(Qt.NoBrush)
                painter.drawRoundedRect(QRectF(-w / 2 - 1, -h / 2 - 1, w + 2, h + 2), w / 4, w / 4)
                painter.restore()
        car(0.0, 0.0, 0.0, TURBO_YELLOW if round_face else RADAR_ME)
        for blip in view.blips:  # over every car: at its upper right
            if blip.flag and abs(blip.ahead) <= view.view:
                carried(
                    blip,
                    centre.x() + blip.side * per_unit + (w + flag_size) / 2,
                    centre.y() - blip.ahead * per_unit - h / 4,
                )
        painter.setClipping(False)
        for blip in radar_edge_blips(view):  # behind, beyond the radar's reach: an arrow at its edge
            color = class_colour(blip) or blip_color(blip)  # another class: its colour
            edge(blip, RADAR_ARROW_OTHER if color == RADAR_OTHER else color)
        painter.setOpacity(1.0)
        if not self.locked:
            painter.setPen(QPen(QColor(*BORDER), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 8, 8)
            painter.setPen(QColor(*LABEL_COLOR))
            font = painter.font()
            font.setPixelSize(11)
            painter.setFont(font)
            painter.drawText(
                self.rect().adjusted(6, 0, -20, -3), Qt.AlignBottom | Qt.AlignLeft, self.section.label
            )

    def _paint_map(self, painter):
        """The track map: the road seen from above in a square, its start line, and
        the cars as dots (see turbohud.core.trackmap). In move mode a sample oval, with
        a border and its name."""
        view = self.trackmap
        if not self.locked and view is None:
            view = _sample_map()
        if view is not None:
            size = min(self.width(), self.height())
            left, top = (self.width() - size) / 2, (self.height() - size) / 2
            box = QRectF(left, top, size, size).adjusted(1, 1, -1, -1)
            if self.style.name == TURBO and self.backdrop:  # the track under its heading
                room = size * TURBO_MAP_HEADING
                size, left, top = size - room, left + room / 2, top + room
            outline = view.outline
            scale, x_off, y_off = map_transform(outline.bounds, (size, size), size * MAP_PADDING)

            def at(point):
                return QPointF(left + x_off + point[0] * scale, top + y_off - point[1] * scale)

            painter.drawImage(QPointF(0, 0), self._road_image(painter, view, box, at, scale, size))
            if view.yellow:  # a sector under a yellow flag: its road in yellow, over the usual one
                road = road_width(size)
                yellow = QColor(MAP_YELLOW)
                yellow.setAlpha(MAP_YELLOW_ROAD_ALPHA)
                painter.setPen(QPen(yellow, road, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                painter.setBrush(Qt.NoBrush)
                for part in view.yellow:
                    path = QPainterPath(at(part[0]))
                    for point in part[1:]:
                        path.lineTo(at(point))
                    painter.drawPath(path)
            radius = max(2.5, size * MAP_DOT)
            painter.setClipRect(box)  # a car off the learnt track (a road from the grid) stays inside
            for dot in view.dots:
                painter.setOpacity(MAP_PIT_OPACITY if dot.in_pit else 1.0)
                if self.style.name == TURBO:
                    self._paint_turbo_dot(painter, dot, at(dot.position), size)
                    continue
                color = QColor(shaded(MAP_COLORS[dot.role]))
                if dot.role == 'other':
                    color.setAlpha(MAP_OTHER_ALPHA)
                r = radius * MAP_SIZES[dot.role]
                if (
                    dot.yellow and dot.role == 'me'
                ):  # the player's own flag: an outline, never covering a car below
                    ring = max(1.5, r * MAP_RING)
                    painter.setBrush(Qt.NoBrush)
                    painter.setPen(QPen(QColor(MAP_YELLOW), MAP_OWN_YELLOW))
                    painter.drawEllipse(
                        at(dot.position), r + ring / 2 + MAP_OWN_YELLOW / 2, r + ring / 2 + MAP_OWN_YELLOW / 2
                    )
                elif dot.yellow:  # the yellow flag is out for it: a yellow ring, outside any other
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QColor(MAP_YELLOW))
                    painter.drawEllipse(at(dot.position), r + 5, r + 5)
                if dot.ahead_too:  # the leader is also the next car ahead: a red ring
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QColor(shaded(MAP_COLORS['ahead'])))
                    painter.drawEllipse(at(dot.position), r + 3, r + 3)
                if dot.role == 'me':
                    # A ring, open in the middle: a car under it still shows.
                    ring = max(1.5, r * MAP_RING)
                    painter.setBrush(Qt.NoBrush)
                    painter.setPen(QPen(QColor(0, 0, 0, 200), ring + 2))
                    painter.drawEllipse(at(dot.position), r, r)
                    painter.setPen(QPen(color, ring))
                    painter.drawEllipse(at(dot.position), r, r)
                    continue
                painter.setPen(QPen(QColor(0, 0, 0, 200), 1.5))
                painter.setBrush(color)
                painter.drawEllipse(at(dot.position), r, r)
            painter.setClipping(False)
            painter.setOpacity(1.0)
        if not self.locked:
            painter.setPen(QPen(QColor(*BORDER), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 8, 8)
            painter.setPen(QColor(*LABEL_COLOR))
            font = painter.font()
            font.setPixelSize(11)
            painter.setFont(font)
            painter.drawText(
                self.rect().adjusted(6, 0, -20, -3), Qt.AlignBottom | Qt.AlignLeft, self.section.label
            )

    def _road_image(self, painter, view, box, at, scale, size):
        """The map's square (with its tint), road and start line as an image as large as
        this window, drawn again only when what it shows changes: stroking a learnt track
        of a thousand points or more took a few ms at every frame."""
        ratio = painter.device().devicePixelRatioF() if painter.device() else 1.0
        style = self.style
        square = (style.panel or tinted(MAP_BACK, self.tint_level), style.edge) if self.backdrop else None
        key = (self.width(), self.height(), ratio, square, view.road, style.name, style.accent)
        if self._road_layer is not None:
            outline, was, image = self._road_layer
            if outline is view.outline and was == key:
                return image
        image = QImage(
            max(1, round(self.width() * ratio)),
            max(1, round(self.height() * ratio)),
            QImage.Format_ARGB32_Premultiplied,
        )
        image.setDevicePixelRatio(ratio)
        image.fill(Qt.transparent)
        layer = QPainter(image)
        layer.setRenderHint(QPainter.Antialiasing)
        self._paint_road(layer, view, box, at, scale, size)
        layer.end()
        self._road_layer = (view.outline, key, image)
        self.road_draws += 1
        return image

    def _paint_turbo_dot(self, painter, dot, at, size):
        """A car on the Turbo map: a disc with its place on it, the player's yellow and larger, the leader's purple."""
        colour = QColor(shaded(TURBO_MAP_COLOURS.get(dot.role, MAP_COLORS[dot.role])))
        radius = max(5.5, size * TURBO_MAP_DOT) * (1.25 if dot.role == 'me' else 1.0)
        if dot.yellow:  # the yellow flag is out for it
            painter.setPen(QPen(QColor(TURBO_INK), 1))
            painter.setBrush(QColor(MAP_YELLOW))
            painter.drawEllipse(at, radius + 4, radius + 4)
        painter.setPen(QPen(QColor(*turbo.DOT_EDGE), max(1.5, radius * 0.2)))
        painter.setBrush(colour)
        painter.drawEllipse(at, radius, radius)
        if not dot.place:
            return
        text = str(dot.place)
        letters = max(6, round(radius * (1.35 if len(text) == 1 else 1.1)))
        ink = QColor('#ffffff' if colour.lightness() < 160 and dot.role != 'me' else TURBO_INK)
        left = at.x() - text_advance(text, letters) / 2
        outlined_text(painter, left, at.y() + cap_height(letters) / 2, text, letters, ink, CLEAR)

    def _paint_turbo_map(self, painter, box):
        """The track map's panel in the Turbo style, TRACK over its stepped line."""
        scale = box.width() / TURBO_MAP_SIDE
        turbo.draw_panel(painter, box, self.style, scale)
        size = max(6, round(TURBO_TITLE * scale))
        left, baseline = box.left() + MARGIN * scale, box.top() + MARGIN * scale * 0.8 + cap_height(size)
        outlined_text(
            painter, left, baseline, 'TRACK', size, QColor(self.theme.text_color), panel_edge(self.style)
        )
        end = left + text_advance('TRACK', size)
        right = box.right() - MARGIN * scale
        turbo.draw_heading_line(painter, left, end, right, baseline, size, self.style.accent)

    def _paint_road(self, painter, view, box, at, scale, size):
        """The map's square (with its Tint option), the road and the start line. In a HUD style the
        square is the style's panel, and Cockpit's and Minimal's road a thinner light line."""
        style = self.style
        if self.backdrop and style.name == TURBO:
            self._paint_turbo_map(painter, box)
        elif self.backdrop and style.panel:
            painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
            painter.setBrush(QColor(*style.panel))
            painter.drawRoundedRect(box, style.radius, style.radius)
        elif self.backdrop:  # its Tint option, also in move mode, to see what it does
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(*tinted(MAP_BACK, self.tint_level)))
            painter.drawRoundedRect(box, 10, 10)
        outline = view.outline
        path = QPainterPath(at(outline.points[0]))
        for index, point in enumerate(outline.points[1:], 1):
            if index in outline.gaps:  # the track teleports the cars here: no road between
                path.moveTo(at(point))
            else:
                path.lineTo(at(point))
        if outline.closed and 0 not in outline.gaps:
            path.closeSubpath()
        road = road_width(size)
        painter.setBrush(Qt.NoBrush)
        plain = MAP_STYLE_ROAD.get(style.name)
        if plain is None:
            painter.setPen(QPen(QColor(*MAP_ROAD_EDGE), road + 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            painter.drawPath(path)
        else:
            road = max(2.0, road * MAP_STYLE_WIDTH[style.name])
        usual = plain or (TURBO_MAP_ROAD if style.name == TURBO else MAP_ROAD)
        colour = QColor(view.road) if view.road else QColor(*usual)  # a fast lap's, for a moment
        colour.setAlpha(usual[3])
        painter.setPen(QPen(colour, road, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(path)
        if outline.start is not None:
            # The start line: across the road, a little wider than it.
            (sx, sz), (fx, fz) = outline.start
            reach = (road * 0.8 + 2) / scale
            ux, uz = -fz * reach, fx * reach  # across the direction of travel
            line = shaded(style.accent) if style.name == TURBO else MAP_START  # its road is white
            painter.setPen(QPen(QColor(line), max(2.0, road / 3), Qt.SolidLine, Qt.FlatCap))
            painter.drawLine(at((sx - ux, sz - uz)), at((sx + ux, sz + uz)))

    def _paint_pedals(self, painter):
        """The pedal graph (core.pedalgraph). In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, PedalView) else None
        if view is None and not self.locked:
            view = PEDAL_GRAPH_SAMPLE
        if view is None:
            return
        turbo_style = self.style.name == TURBO
        self._paint_drawing_panel(painter, min(self.width() / PEDALS_WIDTH, self.height() / PEDALS_HEIGHT))
        draw_pedals(
            painter,
            self.width(),
            self.height(),
            view,
            self.theme,
            'PEDALS' if turbo_style else '',
            self.style.accent,
            self.backdrop,
        )
        self._paint_drawing_border(painter)

    def _paint_lap_line(self, painter):
        """The lap line (core.lapline). In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, LapLineView) else None
        if view is None and not self.locked:
            view = LAP_LINE_SAMPLE
        if view is None:
            return
        self._paint_drawing_panel(painter, min(self.width() / LINE_NARROW, self.height() / LINE_HEIGHT))
        plain = self.style.name == TURBO and self.backdrop
        draw_lap_line(painter, self.width(), self.height(), view, self.theme, plain)
        self._paint_drawing_border(painter)

    def _paint_drawing_panel(self, painter, scale):
        """The panel of a section that is a drawing (its Tint): the HUD style's, or a dark box where it has none."""
        if not self.backdrop:
            return
        if self.style.name == TURBO:
            turbo.draw_panel(painter, QRectF(self.rect()), self.style, scale)
        elif self.style.panel:
            self._paint_panel(painter)
        else:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(*tinted(MAP_BACK, self.tint_level)))
            painter.drawRoundedRect(QRectF(self.rect()), 10, 10)

    def _paint_team_score(self, painter):
        """The Team score (core.teamscore), in capture the flag only. In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, TeamScoreView) else None
        if view is None and not self.locked:
            view = TEAM_SCORE_SAMPLE
        if view is not None:
            draw_team_score(painter, self.width(), self.height(), view)
        self._paint_drawing_border(painter)

    def _paint_board(self, painter, kind, sample):
        """The King of the hill, the Sumo, the Deathmatch or the Tag (a view of core.board), in that event only. In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, kind) else None
        if view is None and not self.locked:
            view = sample
        if view is not None:
            draw_board(painter, self.width(), self.height(), view)
        self._paint_drawing_border(painter)

    def _paint_teams(self, painter):
        """The Teams (core.lineup), in a team event only. In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, LineupView) else None
        if view is None and not self.locked:
            view = LINEUP_SAMPLE
        if view is not None:
            draw_lineup(painter, self.width(), self.height(), view)
        self._paint_drawing_border(painter)

    def _paint_soccer(self, painter):
        """The Soccer score (core.soccer), in a Soccer match only. In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, SoccerView) else None
        if view is None and not self.locked:
            view = SOCCER_SAMPLE
        if view is not None:
            draw_soccer(painter, self.width(), self.height(), view)
        self._paint_drawing_border(painter)

    def _paint_rockets(self, painter):
        """A Rockets section (core.rockets), in an event with boosters or rockets only. In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, RocketsView) else None
        if view is None and not self.locked:
            view = ROCKETS_SAMPLE
        if view is not None:
            draw_rockets(painter, self.width(), self.height(), view, self.section.name, self.rockets_look)
        self._paint_drawing_border(painter)

    @property
    def layer(self):
        """-1 for an image behind the sections, 1 for one in front of them, else 0."""
        return 0 if not self.picture.file else -1 if self.picture.behind else 1

    def _paint_picture(self, painter):
        """One of the player's images (core.pictures), in every event; always in move mode, with a border."""
        if self.picture.file and (self.rows or not self.locked):
            draw_picture(painter, self.width(), self.height(), self.picture, not self.locked)
            self._paint_drawing_border(painter)

    def _paint_crosshair(self, painter):
        """The Crosshair (core.crosshair), in an event with missiles to shoot, or in any where the player wants it so; always in
        move mode, with a border."""
        view = self.rows if isinstance(self.rows, CrosshairView) else None
        if not self.locked or (view is not None and (view.missiles or self.crosshair.always)):
            draw_crosshair(painter, self.width(), self.height(), self.crosshair)
        self._paint_drawing_border(painter)

    def _paint_arena(self, painter):
        """The Arena map (core.arenamap), in an arena event but Soccer. In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, ArenaView) else None
        if view is None and not self.locked:
            view = ARENA_SAMPLE
        if view is not None:
            draw_arena(painter, self.width(), self.height(), view)
        self._paint_drawing_border(painter)

    def _paint_pitch(self, painter):
        """The Pitch map or the Pitch close-up (core.pitch), in a Soccer match only. In move mode a sample, with a border."""
        view = self.rows if isinstance(self.rows, PitchView) else None
        if view is None and not self.locked:
            view = PITCH_SAMPLE
        if view is not None and self.section.drawing == 'pitch':
            draw_pitch(painter, self.width(), self.height(), view, self.pitch_look)
        elif view is not None:
            draw_close(painter, self.width(), self.height(), view)
        self._paint_drawing_border(painter)

    def see_through(self, level):
        """How much of the section shows (core.pitch.SeeThrough), drawn anew."""
        if level != self.seen_level:
            self.seen_level = level
            self.update()

    def _paint_seen_through(self, painter, own_tint):
        """The section over the play: drawn whole, then laid on as one picture (as _paint_faded, and for its reason)."""
        level, self.seen_level = (
            self.seen_level,
            1.0,
        )  # the picture itself at full strength, also as it blends
        try:
            whole = self._picture(own_tint)
        finally:
            self.seen_level = level
        painter.save()
        painter.setOpacity(painter.opacity() * level)
        painter.drawImage(QPointF(0, 0), whole)
        painter.restore()

    def _paint_drawing_border(self, painter):
        if not self.locked:  # to place it
            painter.setPen(QPen(QColor(*BORDER), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 4, 4)

    def _paint_delta(self, painter):
        """The delta bar. In move mode a sample, with a border and its name."""
        view = self.delta_view
        if not self.locked and view is None:
            view = DELTA_BAR_SAMPLE
        if view is None:
            return
        if self.style.name == TURBO:
            turbo.draw_delta(
                painter,
                self.width(),
                self.height(),
                view.fill,
                view.trend,
                view.text,
                self.theme,
                self.style,
                min(self.height() / TURBO_DELTA_HEIGHT, self.width() / TURBO_DELTA_WIDTH),
            )
        # Cockpit's card shows the running lap and the last and best lap too: the Current lap's and My
        # laps' rows, which the app gives it as its rows (in Classic it has none).
        else:
            draw_delta_bar(
                painter, self.width(), self.height(), view.fill, view.trend, view.text, self.theme, self.rows
            )
        if not self.locked:
            painter.setPen(QPen(QColor(*BORDER), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 4, 4)
            if self.style.name == TURBO:
                return  # its number is at the left, where the name would go
            painter.setPen(QColor(*LABEL_COLOR))
            font = painter.font()
            font.setPixelSize(11)
            painter.setFont(font)
            painter.drawText(
                self.rect().adjusted(6, 0, -20, 0), Qt.AlignVCenter | Qt.AlignLeft, self.section.label
            )

    def _paint_turbo_blue(self, painter, opacity):
        """The blue flag as a Turbo banner: BLUE on its block, the car coming beside it. It fades with the flag."""
        texts = [row.text for row in self.rows or () if row.text]
        if not texts and self.locked:
            return
        row = turbo_blue_row(texts or [self.section.label])
        usual = card(TURBO_BANNER, (row,), 1.0, text_width)
        size = max(0.3, self.height() / usual.height)
        # A narrow box: all of it a little smaller, so the driver's name keeps its size beside BLUE.
        size = max(size * 0.5, min(size, self.width() / usual.width))
        placed = card(TURBO_BANNER, (row,), size, text_width, width=self.width())
        down = (self.height() - placed.height) / 2
        painter.save()
        painter.setOpacity(painter.opacity() * opacity)
        turbo.draw_card(painter, placed, self.theme, self.style, size, height=self.height(), down=down)
        painter.restore()
        if not self.locked:
            painter.setPen(QPen(QColor(*BORDER), 2))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 4, 4)

    def _paint_blue_flag(self, painter):
        """The blue flag: a card with the place of the car coming and its driver below it (race.blue_flag_rows), in
        one row where the box is too low for two. The card fades with the flag; its text stays readable. In move
        mode with a border, and its name where no car is coming, so it can be placed while no flag is out."""
        opacity = self.opacity if self.locked else max(self.opacity or 0.0, BLUE_SAMPLE)
        if opacity is None:
            return
        opacity = min(max(opacity, 0.0), 1.0)
        if self.style.name == TURBO:
            self._paint_turbo_blue(painter, opacity)
            return
        edge = BLUE_FLAG_EDGE_WIDTH
        rect = QRectF(self.rect()).adjusted(edge / 2, edge / 2, -edge / 2, -edge / 2)
        radius = min(rect.height() * BLUE_FLAG_RADIUS, 10)
        painter.save()
        painter.setOpacity(painter.opacity() * opacity)
        ground = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        ground.setColorAt(0.0, grounded(BLUE_FLAG_TOP))
        ground.setColorAt(1.0, grounded(BLUE_FLAG))
        painter.setPen(QPen(grounded(BLUE_FLAG_EDGE) if self.locked else QColor(*BORDER), edge))
        painter.setBrush(ground)
        painter.drawRoundedRect(rect, radius, radius)
        painter.restore()
        texts = [row.text for row in self.rows or () if row.text]
        if not texts:
            if not self.locked:
                texts = [self.section.label]
            else:
                return
        height = rect.height()
        if height < BLUE_FLAG_TWO_ROWS:
            lines = [('  '.join(texts), 0.62)]
        elif len(texts) == 1:
            lines = [(texts[0], 0.42)]
        else:
            lines = [(texts[0], 0.50), (texts[1], 0.36)]
        pad = max(6.0, height * 0.14)
        room = rect.width() - 2 * pad
        fitted = []
        for text, share in lines:
            size = full = max(6, round(height * share))
            while size > max(6, full * 0.6) and text_advance(text, size) > room:
                size -= 1
            fitted.append((fitted_name(text, '', room, size, text_advance), size))
        caps = [cap_height(size) for _text, size in fitted]
        gap = (height - sum(caps)) / (len(caps) + 1)  # as much room above, between and below
        painter.save()
        painter.setOpacity(painter.opacity() * max(opacity, BLUE_FLAG_TEXT_LEAST))
        baseline = rect.top()
        for (text, size), cap in zip(fitted, caps, strict=True):
            baseline += gap + cap
            left = rect.center().x() - text_advance(text, size) / 2
            outlined_text(painter, left, baseline, text, size, QColor(BANNER_TEXT), QColor(*BLUE_FLAG_EDGE))
        painter.restore()


def tint_levels(windows):
    """{group: how much of its one tint shows}: as little as of its faintest section, else the tint would still
    cover the play under that one (SectionWindow.see_through)."""
    levels = {}
    for window in windows:
        if window.tints_itself():
            levels[window.group] = min(levels.get(window.group, 1.0), window.seen_level)
    return levels


class HudCanvas(QWidget):
    """One see-through, click-through window over a whole screen that draws every shown
    section at its place, while locked. Each section in its own window cost the game
    frames: on a Mac 120 FPS fell to 85 with 17 windows, and stayed at 115 with the same
    boxes in one window (experiments/window_count_probe.py, 2026-11-09). The sections'
    own windows stay hidden then and keep their places; in move mode they come back."""

    def __init__(self, native, place, windows):
        super().__init__(None, window_flags())
        self.native = native
        self.windows = windows  # every SectionWindow, in drawing order
        self.drawn = {}  # section name -> QRect (screen) it was last asked to be drawn in
        # One tint behind each group's tinted sections (the option, on by default; 2026-11-15).
        self.group_tint = False
        self.group_boxes = {}  # group -> its tint's QRect (screen), as last drawn
        self.group_levels = {}  # group -> how much of its tint shows (tint_levels)
        self.setWindowTitle('TurboHUD')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        self.setGeometry(*place)

    def redraw(self, window):
        """Draw `window`'s section again, where it is and where it was (it may have moved). A
        group's tint is drawn again whole only where it changed (a section moved, emptied, its
        tint switched): a section's new text alone is drawn on the tint as it is."""
        now = QRect(window.x(), window.y(), window.drawn_width(), window.height())
        before = self.drawn.get(window.section.name)
        self.drawn[window.section.name] = now
        rects = [before, now]
        boxes = self._group_boxes()
        levels = tint_levels(self.windows) if boxes else {}
        if boxes != self.group_boxes or levels != self.group_levels:
            changed = {
                g
                for g in {*boxes, *self.group_boxes}
                if boxes.get(g) != self.group_boxes.get(g) or levels.get(g) != self.group_levels.get(g)
            }
            self.group_levels = levels
            rects += [self.group_boxes.get(g) for g in changed] + [boxes.get(g) for g in changed]
            self.group_boxes = boxes
        for rect in rects:
            if rect is None:
                continue
            local = rect.translated(-self.x(), -self.y()).adjusted(-2, -2, 2, 2).intersected(self.rect())
            if not local.isEmpty():
                QWidget.update(self, local)

    def _group_boxes(self):
        """{group: QRect (screen)} of one tint round each group's tinted sections; {} with the
        option off."""
        if not self.group_tint:
            return {}
        members = [
            (w.group, w.tint_box((w.x(), w.y(), w.width(), w.height())))
            for w in self.windows
            if w.tints_itself()
        ]
        return {group: QRect(*box) for group, box in group_tint_boxes(members).items()}

    def set_group_tint(self, on):
        self.group_tint = on
        self.group_boxes = self._group_boxes()
        self.update()

    def show_on_top(self):
        self.show()
        log.info('canvas: %s', self.native.raise_window(self))

    def paintEvent(self, event):
        began = time.perf_counter()
        painter = QPainter(self)
        # Only the changed sections' own rectangles, not the one rectangle round them all
        # (event.rect()): with the lap times on one side of the screen and the player list on
        # the other, that was most of the screen, every section in it drawn again each frame
        # (the tester's stutter, 2026-11-12: drawing 20 to 24% of the time).
        area = event.region()
        painter.setCompositionMode(QPainter.CompositionMode_Clear)  # what was there goes
        for rect in area:
            painter.fillRect(rect, Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        boxes = self._group_boxes()
        # The player's images behind the sections first, then the groups' tints, the sections, and the images in front.
        layers = {layer: [w for w in self.windows if w.wanted and w.layer == layer] for layer in (-1, 0, 1)}
        self._draw_sections(painter, layers[-1], area, boxes)
        if boxes:
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(*tinted(BACKDROP)))
            levels = tint_levels(self.windows)
            for group, rect in boxes.items():
                local = QRectF(rect.translated(-self.x(), -self.y()))
                painter.setOpacity(levels.get(group, 1.0))
                if area.intersects(local.toAlignedRect()):
                    painter.drawRoundedRect(local, 6, 6)  # as a section's own (_paint_backdrop)
            painter.restore()
        self._draw_sections(painter, layers[0] + layers[1], area, boxes)
        painter.end()
        SectionWindow.drawing_time += time.perf_counter() - began

    def _draw_sections(self, painter, windows, area, boxes):
        """The sections `windows`, in this order, that the changed `area` reaches."""
        for window in windows:
            place = QRect(window.x() - self.x(), window.y() - self.y(), window.drawn_width(), window.height())
            if not area.intersects(place):
                continue
            painter.save()
            painter.translate(place.topLeft())
            painter.setClipRect(QRect(0, 0, place.width(), place.height()))
            drawing = time.perf_counter()
            window.draw(painter, not (window.group in boxes and window.tints_itself()))
            window.drew(time.perf_counter() - drawing)
            painter.restore()


class HudCanvases:
    """A HudCanvas for each screen, as one: a section is drawn on every screen it reaches."""

    def __init__(self, native, screens, windows):
        self.canvases = [HudCanvas(native, screen, windows) for screen in screens]

    def redraw(self, window):
        for canvas in self.canvases:
            canvas.redraw(window)

    def set_group_tint(self, on):
        for canvas in self.canvases:
            canvas.set_group_tint(on)

    def set_shown(self, shown):
        for canvas in self.canvases:
            if shown:
                canvas.show_on_top()
            else:
                canvas.hide()


class GroupTintWindow(QWidget):
    """One group's tint while locked, behind its sections with their tint on and the room between
    them: see-through and click-through, a window of its own below them. Where a window per
    section cannot draw in the gaps between them (Windows); the Mac draws it on its HUD canvas."""

    on_canvas = False

    def __init__(self, native, group):
        super().__init__(None, window_flags())
        self.native = native
        self.level = 1.0  # how much of it shows (tint_levels)
        self.setWindowTitle(f'TurboHUD - Group Tint {group}')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)

    def see_through(self, level):
        if level != self.level:
            self.level = level
            self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setOpacity(self.level)
        painter.setBrush(QColor(*tinted(BACKDROP)))
        painter.drawRoundedRect(QRectF(self.rect()), 6, 6)  # as a section's own (_paint_backdrop)
        painter.end()


class CoverWindow(QWidget):
    """The auto director's black cover (core.director.AutoDirector.cover): faded in over TSU's screen while the
    camera passes several cars, so they are not seen flashing past (asked for by the user on 2026-12-06), and
    out again on the new car, as a TV cut. Below TurboHUD's sections, so the HUD stays; click-through, and it
    never takes the focus from TSU (the keys go to the window in front)."""

    def __init__(self, native, fade):
        super().__init__(None, window_flags())
        self.native = native
        self.fade = fade  # seconds from clear to black
        self.setWindowTitle('TurboHUD - Camera Cut')
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)
        self.level = 0.0  # 0 clear (hidden) to 1 black
        self._at = None

    def step(self, wanted, place, below, now):
        """One frame: towards black while `wanted`, else towards clear; `place` (x, y, width, height) the
        screen to cover, `below` the shown sections it goes under."""
        elapsed = 0.0 if self._at is None else now - self._at
        self._at = now
        change = elapsed / self.fade if self.fade > 0 else 1.0
        level = min(1.0, self.level + change) if wanted else max(0.0, self.level - change)
        if wanted and not self.isVisible() and place is not None:
            self.setGeometry(*place)
            self.setWindowOpacity(0.0)
            self.show()
            if hasattr(self.native, 'place_below'):
                self.native.place_below(self, below)
        self.level = level
        if self.isVisible():
            self.setWindowOpacity(level)
            if level == 0.0 and not wanted:  # faded out
                self.hide()
                free_hidden(self, self.native)
                self._at = None

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0))
        painter.end()


class GroupTints:
    """One tint for each group where every section has its own window (Windows; asked for by the
    user on 2026-11-16, after one window per screen there cost the compositor three times the GPU):
    a small GroupTintWindow behind each group's tinted sections, the box round them as on the Mac
    (core.hud.group_tint_boxes), and those sections without a tint of their own. Shown only while
    locked; a tint window is moved and placed below its sections again only when its box changes,
    so a section's new text costs it nothing."""

    def __init__(self, native, windows):
        self.native = native
        self.windows = windows  # every SectionWindow
        self.on = False
        self.tints = {}  # group -> its GroupTintWindow, made the first time it is needed
        self.boxes = {}  # group -> (x, y, width, height) its tint is shown at now

    def set_on(self, on):
        self.on = on
        self.refresh()

    def refresh(self):
        """Bring the tints in line with the sections: where they are, which have their tint on and
        text to show, and whether locked. Cheap when nothing changed (each frame while locked)."""
        tinted = [w for w in self.windows if w.tints_itself()] if self.on else []
        boxes = group_tint_boxes([(w.group, w.tint_box(w.placement())) for w in tinted])
        for window in self.windows:
            under = window in tinted and window.group in boxes
            if under != window.under_group_tint:
                window.under_group_tint = under
                window.update()
        levels = tint_levels(tinted)
        for group, tint in self.tints.items():
            tint.see_through(levels.get(group, 1.0))
        if boxes == self.boxes:
            return
        for group, tint in self.tints.items():
            if group not in boxes:
                tint.hide()
        for group, box in boxes.items():
            tint = self.tints.get(group)
            if tint is None:
                tint = self.tints[group] = GroupTintWindow(self.native, group)
            elif self.boxes.get(group) == box and tint.isVisible():
                continue
            tint.setGeometry(*box)
            tint.show()
            # Below every shown section, as on the Mac's canvas: a section of another group over its box
            # is not shaded by it.
            shown = [w for w in self.windows if w.isVisible()]
            log.info('group %s tint at %s: %s', group, box, self.native.place_below(tint, shown))
        self.boxes = boxes

    def close(self):
        for tint in self.tints.values():
            tint.close()


class PlaceLabel(QWidget):
    """Move mode's place label (SectionWindow.show_place) as a small window of its own beside the
    section, not drawn inside it (asked for by the user on 2026-11-20: over a small section on a
    small screen it hid what the section shows): see-through and click-through."""

    on_canvas = False  # never drawn on the HUD canvas: its own window, in move mode only
    float_at_open = True  # Hyprland floats it as it opens, at its size (overlay.linux.FloatAtOpen)

    def __init__(self, native, section=''):
        super().__init__(None, window_flags())
        self.native = native
        self.text = ''
        # A title of its own: found in Hyprland by it (overlay.hyprland.own_window).
        self.setWindowTitle(f'TurboHUD - Place: {section}' if section else 'TurboHUD - Place')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)

    def label_font(self):
        font = QFont(self.font())
        font.setPixelSize(PLACE_LABEL_PX)
        font.setBold(True)
        return font

    def size_for(self, text):
        """(width, height) of the label showing `text`."""
        metrics = QFontMetricsF(self.label_font())
        return math.ceil(metrics.horizontalAdvance(text)) + 12, math.ceil(metrics.height()) + 6

    def show_text(self, text, place):
        """Show `text` ('' paints nothing) at `place` (x, y, width, height; None: where it is):
        moved where the desktop must move it. A window opening is given its place and size first,
        or the desktop places Qt's default one (640×480 at the screen's corner)."""
        appears = bool(text) and not self.text
        if text != self.text:
            self.text = text
            self.update()
        to_front = getattr(self.native, 'to_front', None)
        if appears and to_front is not None and self.isVisible():
            # In front of the sections: one clicked earlier went in front of it (Hyprland brings a
            # clicked window to the front), and covered it above the section dragged (2026-11-20).
            to_front(self)
        if place is None:
            return
        if not self.isVisible():
            self.setGeometry(*place)
            self.show()
            self.native.raise_window(self)  # above the sections, where it is now
            return
        if self.size().toTuple() != tuple(place[2:]):
            self.resize(*place[2:])
        move = getattr(self.native, 'move_window', None)
        if move is not None:
            move(self, place, False)
        else:
            self.setGeometry(*place)

    def paintEvent(self, _event):
        if not self.text:
            return  # open but empty (Hyprland, between drags): see-through
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setFont(self.label_font())
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(*PLACE_LABEL_BACK))
        painter.drawRoundedRect(QRectF(self.rect()), 4, 4)
        painter.setPen(QColor(LIFT_COLOR))
        painter.drawText(QRectF(self.rect()), Qt.AlignCenter, self.text)
        painter.end()


HINT_BACK = (8, 12, 18, 215)
HINT_EDGE = (120, 170, 230, 160)


class HintWindow(QWidget):
    """A short hint over the game (core.hints): one line at the top middle of the screen, in the HUD's own font,
    fading in and out; click-through, and it never takes the focus from TSU."""

    on_canvas = False  # its own window, also where the sections share one (the Mac)

    def __init__(self, native):
        super().__init__(None, window_flags())
        self.native = native
        self.text = ''
        self.level = 0.0  # 0 gone to 1 whole
        self.setWindowTitle('TurboHUD - Hint')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        self.setWindowFlag(Qt.WindowDoesNotAcceptFocus, True)

    def step(self, text, level, screen):
        """One frame: `text` at `level`; `screen` its (x, y, width, height), or None."""
        if not text or level <= 0.0 or screen is None:
            if self.isVisible():
                self.hide()
                free_hidden(self, self.native)
            self.text, self.level = '', 0.0
            return
        if text != self.text:
            x, y, width, height = screen
            font = QFont(global_family() or self.font().family())
            font.setPixelSize(max(round(height / 50), 14))
            font.setBold(True)
            room = width * 0.9
            metrics = QFontMetricsF(font)
            needed = metrics.horizontalAdvance(text) + 2 * metrics.height()
            if needed > room:
                font.setPixelSize(max(math.floor(font.pixelSize() * room / needed), 1))
                metrics = QFontMetricsF(font)
            own = math.ceil(min(metrics.horizontalAdvance(text) + 2 * metrics.height(), room))
            self.text, self.hint_font = text, font
            self.setGeometry(x + (width - own) // 2, y + height // 12, own, math.ceil(metrics.height() * 1.8))
            self.update()
        if level != self.level:
            self.level = level
            self.update()
        if not self.isVisible():
            self.show()
            self.native.raise_window(self)

    def paintEvent(self, _event):
        if not self.text:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setOpacity(self.level)
        painter.setPen(QPen(QColor(*HINT_EDGE), 1))
        painter.setBrush(QColor(*HINT_BACK))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
        painter.setFont(self.hint_font)
        painter.setPen(QColor('white'))
        painter.drawText(QRectF(self.rect()), Qt.AlignCenter, self.text)
        painter.end()


MOVE_BADGE = 'MOVE MODE'
SETUP_BADGE = 'SETUP'
DESIGN_LABEL_PX = 18  # the design frame's label
DESIGN_LABEL_ROOM = DESIGN_LABEL_PX + 12  # the strip above or below the frame the label takes
DESIGN_LABEL_SECONDS = 5  # how long a label inside the frame shows (no room outside it), over the sections
DESIGN_HINT = 'Arrange the sections in the yellow frame; Save design… keeps them.'


def design_badge(size):
    """The move panel's badge on the design screen: DESIGN MODE and the size designed for."""
    return f'DESIGN MODE · {size[0]}x{size[1]}'


def design_label(size, scale, source=''):
    """The design frame's own label, at its top right; `source` the preset it started from ("Recording"),
    '' for the layout file for that size."""
    start = f', from {source}' if source else ''
    return f'Design mode: {size[0]} x {size[1]}, shown at {scale * 100:.0f}%{start}'


def design_tip(size, scale, source=''):
    """The badge's tooltip on the design screen."""
    start = (
        f' It started from {source}, fitted to that size where made for another.'
        if source
        else ' It started from your layout file for that size, else TurboHUD\'s.'
    )
    return (
        f'Designing a layout for {size[0]}x{size[1]} (chosen in Design for, on the Screen page), shown at'
        f' {scale * 100:.0f}% inside the yellow frame.{start} Save design… keeps it for that size; Cancel brings'
        ' your own layout back'
    )


class DesignFrame(QWidget):
    """The design screen's frame (move mode): the area that stands for another screen size, with
    its name above it. Clicks go through it to the sections, which are arranged inside it."""

    on_canvas = False  # never drawn on the HUD canvas: its own window, in move mode only

    def __init__(self, native):
        super().__init__(None, window_flags())
        self.native = native
        self.label = ''
        self.label_at = (
            'inside'  # 'above' or 'below' the frame, in a strip of the window; 'inside' for a while
        )
        self.label_shown = True
        self._label_timer = QTimer(self)
        self._label_timer.setSingleShot(True)
        self._label_timer.timeout.connect(self._label_gone)
        self.setWindowTitle('TurboHUD - Design Screen')
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)

    def set_label(self, label, at):
        """`label` drawn `at` ('above', 'below' or 'inside', presets.design_label_place); inside the frame, over its
        sections, it goes after DESIGN_LABEL_SECONDS (the panel's badge still says it)."""
        self.label, self.label_at, self.label_shown = label, at, True
        self._label_timer.stop()
        if at == 'inside':
            self._label_timer.start(DESIGN_LABEL_SECONDS * 1000)
        self.update()

    def _label_gone(self):
        self.label_shown = False
        self.update()

    def frame_rect(self):
        """The frame's own rectangle in the window: all of it but the label's strip."""
        rect = QRectF(self.rect())
        if self.label_at == 'above':
            return rect.adjusted(0, DESIGN_LABEL_ROOM, 0, 0)
        if self.label_at == 'below':
            return rect.adjusted(0, 0, 0, -DESIGN_LABEL_ROOM)
        return rect

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(LIFT_COLOR), 2, Qt.DashLine))
        painter.setBrush(QColor(255, 225, 77, 18))
        frame = self.frame_rect()
        painter.drawRect(frame.adjusted(1, 1, -1, -1))
        if self.label and self.label_shown:
            painter.setPen(QColor(LIFT_COLOR))
            font = QFont(painter.font())
            font.setPixelSize(DESIGN_LABEL_PX)
            font.setBold(True)
            painter.setFont(font)  # big enough to see that this is the design screen, and for which size
            rect = QRectF(self.rect())
            if self.label_at == 'above':
                strip, align = QRectF(rect.x(), 0, rect.width(), frame.top()), Qt.AlignBottom
            elif self.label_at == 'below':
                strip, align = (
                    QRectF(rect.x(), frame.bottom(), rect.width(), rect.bottom() - frame.bottom()),
                    Qt.AlignTop,
                )
            else:
                strip, align = frame.adjusted(0, 8, 0, 0), Qt.AlignTop
            painter.drawText(
                strip.adjusted(10, 0, -10, -4 if align == Qt.AlignBottom else 0),
                align | Qt.AlignRight,
                self.label,
            )
        painter.end()


GRID_STEP = 20  # move mode's grid: a line every this many pixels
GRID_MAJOR = 5  # every fifth line (100 px) stronger
GRID_COLORS = {
    'minor': (255, 255, 255, 22),
    'major': (255, 255, 255, 55),
    'centre': (255, 225, 77, 110),  # the screen's middle, in the highlight colour (LIFT_COLOR)
}


def grid_lines(length, step=GRID_STEP, major=GRID_MAJOR):
    """[(position, kind)] of the grid's lines across `length` pixels, from 0: kind 'minor',
    every `major`-th one 'major', and the line through the middle 'centre' (asked for by the
    user on 2026-11-14, to line the sections up in move mode)."""
    middle = length // 2
    lines = [
        (at, 'major' if (at // step) % major == 0 else 'minor')
        for at in range(step, length, step)
        if at != middle
    ]
    return sorted(lines + [(middle, 'centre')])


class GridWindow(QWidget):
    """Move mode's grid over the main screen, beneath the sections: see-through and click-through,
    so the sections are dragged over it as before; a window of its own, never on the HUD canvas."""

    on_canvas = False

    def __init__(self, native):
        super().__init__(None, window_flags())
        self.native = native
        self.setWindowTitle('TurboHUD - Grid')  # Hyprland finds each window by its title
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowFlag(Qt.WindowTransparentForInput, True)
        # On the design screen it covers only the frame, its lines in the pixels of the size designed for, drawn at
        # the frame's scale (asked for by the user on 2026-12-11); 1 on the screen itself.
        self.scale = 1.0

    def paintEvent(self, _event):
        painter = QPainter(self)
        width, height = self.width(), self.height()
        scale = self.scale or 1.0
        across, down = grid_lines(round(width / scale)), grid_lines(round(height / scale))
        for kind in ('minor', 'major', 'centre'):  # the stronger lines over the fainter ones
            painter.setPen(QPen(QColor(*GRID_COLORS[kind]), 1))
            for at, line in across:
                if line == kind:
                    x = round(at * scale) + 0.5
                    painter.drawLine(QPointF(x, 0), QPointF(x, height))
            for at, line in down:
                if line == kind:
                    y = round(at * scale) + 0.5
                    painter.drawLine(QPointF(0, y), QPointF(width, y))
        painter.end()


def _rgb(colour, alpha=None):
    return f'rgb{tuple(colour)}' if alpha is None else f'rgba{(*colour, alpha)}'


_arrows = None  # TurboHUD's own temporary folder for the arrows (arrow_image), gone when it quits


def arrow_image(direction, colour):
    """The path of a small arrow ('up' or 'down') in `colour` (r, g, b) for a style sheet, drawn once into
    TurboHUD's own temporary folder: a style sheet takes an arrow only from a file."""
    global _arrows
    if _arrows is None:
        _arrows = QTemporaryDir()
    path = f'{_arrows.path()}/{direction}-{"".join(f"{c:02x}" for c in colour)}.png'
    if not QFile.exists(path):
        image = QImage(18, 12, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(*colour))
        points = ((1, 1), (17, 1), (9, 11)) if direction == 'down' else ((1, 11), (17, 11), (9, 1))
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
        painter.end()
        image.save(path)
    return path


def switch_image(on, theme):
    """The path of a Show switch, on or off, in the theme `theme`'s colours (menu_sheet): a pill with its
    knob at the right and lit when on, at the left and dim when off; drawn once, as arrow_image."""
    arrow_image('down', theme.main)  # the folder
    key = 'on' if on else 'off'
    path = f'{_arrows.path()}/switch-{key}-{"".join(f"{c:02x}" for c in theme.main)}.png'
    for scale, name in ((1, path), (2, path.replace('.png', '@2x.png'))):  # @2x: a high-DPI screen's
        if QFile.exists(name):
            continue
        image = QImage(34 * scale, 18 * scale, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(scale, scale)
        main = QColor(*theme.main)
        painter.setPen(QPen(main if on else QColor(*mix_menu(theme.main, (38, 42, 54), 0.25)), 1))
        painter.setBrush(QColor(*theme.main, 90) if on else QColor(*theme.field))
        painter.drawRoundedRect(QRectF(0.5, 0.5, 33, 17), 8.5, 8.5)
        painter.setPen(Qt.NoPen)
        painter.setBrush(main if on else QColor(*mix_menu(theme.main, (74, 80, 94), 0.25)))
        painter.drawEllipse(QRectF(19 if on else 3, 3, 12, 12))
        painter.end()
        image.save(name)
    return path


def menu_sheet(theme):
    """The style sheet of TurboHUD's window in the theme `theme` (core.menu_themes.MenuPalette), as in the
    mockup the user chose (asked for by the user on 2026-12-08, matched to it on 2026-12-09): a near-black
    ground, Rajdhani text, controls edged in the theme's colour, the open page and the chosen buttons outlined
    and lit in it. Widgets take a part by their `menu_role` property: brand and badge (the title bar), hint,
    page_title, nav (a page's name), row (a section's name), switch (its Show tick), group (its group's
    letter), heading, muted, status, title, detail_title, ghost (Undo, Redo), quit, primary (Lock HUD), theme
    (a theme's button). The bars and the list are frames by name: title_bar, nav, bottom_bar, section_list,
    section_card."""
    main, accent, text, muted = theme.main, theme.accent, _rgb(theme.text), _rgb(theme.muted)
    field, border, on_main = _rgb(theme.field), _rgb(theme.border), _rgb(theme.on_main)
    faint = _rgb(theme.muted, 120)
    dim = _rgb(mix_menu(main, (127, 136, 150), 0.18))  # a section that is not shown, Redo while there is none
    band = _rgb(mix_menu(main, (5, 6, 10), 0.04))  # the page list's and the bottom bar's ground
    return (
        f'* {{ font-family: "{PANEL_FONT}"; font-size: {PANEL_FONT_PX}px; }}'
        f' QLabel, QCheckBox, QRadioButton {{ color: {text}; background: transparent; }}'
        f' QLabel[menu_role="brand"] {{ font-family: "{PANEL_TITLE_FONT}"; font-size: 18px; font-weight: 800;'
        f' color: {_rgb(main)}; }}'
        f' QLabel[menu_role="badge"] {{ color: {_rgb(accent)}; border: 1px solid {_rgb(accent, 150)};'
        ' border-radius: 4px; padding: 1px 8px; font-size: 13px; font-weight: bold; }'
        f' QLabel[menu_role="hint"] {{ color: {muted}; font-size: 14px; }}'
        f' QLabel[menu_role="page_title"] {{ font-family: "{PANEL_TITLE_FONT}"; font-size: 15px; font-weight: bold;'
        f' color: {_rgb(main)}; }}'
        f' QLabel[menu_role="heading"] {{ color: {muted}; font-size: 15px; font-weight: bold; padding-top: 4px; }}'
        f' QLabel[menu_role="muted"] {{ color: {muted}; }}'
        f' QLabel[menu_role="status"] {{ color: {_rgb(accent)}; font-weight: bold; }}'
        f' QLabel[menu_role="title"] {{ color: {_rgb(main)}; font-weight: bold; }}'
        ' QLabel[menu_role="detail_title"] { color: #ffffff; font-size: 24px; font-weight: bold; }'
        f' QLabel[menu_role="group"] {{ color: {_rgb(accent)}; border: 1px solid {_rgb(accent, 140)};'
        ' border-radius: 4px; padding: 0 5px; font-size: 12px; font-weight: bold; }'
        f' QFrame#title_bar {{ border: none; border-bottom: 1px solid {_rgb(main, 46)};'
        ' border-top-left-radius: 10px; border-top-right-radius: 10px;'
        f' background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0, stop: 0 {_rgb(main, 20)},'
        f' stop: 1 {_rgb(main, 0)}); }}'
        f' QFrame#nav {{ border: none; border-right: 1px solid {_rgb(main, 36)}; background: {band}; }}'
        f' QFrame#bottom_bar {{ border: none; border-top: 1px solid {_rgb(main, 46)}; background: {band};'
        ' border-bottom-left-radius: 10px; border-bottom-right-radius: 10px; }'
        f' QFrame#section_list {{ border: 1px solid {_rgb(mix_menu(main, (18, 20, 28), 0.22))};'
        f' border-radius: 8px; background: {_rgb(mix_menu(main, (4, 5, 9), 0.04))}; }}'
        f' QFrame#eventCard {{ border: 1px solid {_rgb(accent, 150)}; border-radius: 8px; }}'
        f' QFrame#section_card {{ border: 1px solid {_rgb(main, 64)}; border-radius: 10px;'
        f' background: {_rgb(main, 8)}; }}'
        f' QCheckBox:disabled {{ color: {faint}; }}'
        f' QCheckBox::indicator {{ width: 14px; height: 14px; border: 1px solid {border}; border-radius: 3px;'
        f' background: {field}; }}'
        f' QCheckBox::indicator:hover {{ border-color: {_rgb(main)}; }}'
        f' QCheckBox::indicator:checked {{ background: {_rgb(main)}; border-color: {_rgb(main)}; }}'
        f' QCheckBox::indicator:checked:disabled {{ background: {faint}; border-color: {faint}; }}'
        ' QCheckBox[menu_role="switch"]::indicator { width: 34px; height: 18px; border: none;'
        f' background: transparent; image: url({switch_image(False, theme)}); }}'
        ' QCheckBox[menu_role="switch"]::indicator:checked { border: none; background: transparent;'
        f' image: url({switch_image(True, theme)}); }}'
        f' QPushButton {{ color: {text}; background: {field}; border: 1px solid {border}; border-radius: 6px;'
        ' padding: 4px 12px; font-weight: 600; }'
        f' QPushButton:hover {{ border-color: {_rgb(main)}; }}'
        f' QPushButton:checked {{ color: {_rgb(main)}; background: {_rgb(main, 36)}; border-color: {_rgb(main)}; }}'
        # No focus frame in the picked one of a set: the arrow keys pick as they move, so its own look says where they are
        # (Windows drew a white line inside it; the user, 2026-12-24). Other buttons keep theirs, for the Tab key.
        ' QPushButton:checked, QPushButton[menu_role="nav"], QPushButton[menu_role="row"],'
        ' QPushButton[menu_role="theme"] { outline: none; }'
        f' QPushButton:disabled {{ color: {dim}; border-color: {_rgb(theme.border, 120)}; }}'
        f' QPushButton[menu_role="nav"] {{ color: {text}; background: transparent; border: 1px solid transparent;'
        f' border-radius: 8px; padding: 6px 12px; text-align: left; font-size: {PANEL_NAV_PX}px;'
        ' font-weight: bold; }'
        f' QPushButton[menu_role="nav"]:hover {{ color: {_rgb(main)}; }}'
        f' QPushButton[menu_role="nav"]:checked {{ color: {_rgb(main)}; background: {_rgb(main, 30)};'
        f' border-color: {_rgb(main, 153)}; }}'
        ' QPushButton[menu_role="row"] { background: transparent; border: 1px solid transparent; border-radius: 6px;'
        ' padding: 3px 6px; text-align: left; font-size: 16px; font-weight: 600; }'
        f' QPushButton[menu_role="row"]:hover {{ color: {_rgb(main)}; }}'
        f' QPushButton[menu_role="row"]:checked {{ color: #ffffff; background: {_rgb(main, 30)};'
        f' border-color: {_rgb(main, 128)}; }}'
        # Arrows and a flag: Rajdhani has none, the system font has.
        f' QPushButton[menu_role="symbol"] {{ font-family: "{QFontDatabase.systemFont(QFontDatabase.GeneralFont).family()}";'
        ' padding: 4px 0; }'
        f' QPushButton[menu_role="fold"] {{ font-family: "{QFontDatabase.systemFont(QFontDatabase.GeneralFont).family()}";'
        f' color: {_rgb(main)}; background: transparent; border-color: {_rgb(main, 90)}; padding: 2px 0; }}'
        f' QPushButton[menu_role="ghost"] {{ background: transparent; padding: 6px 14px; }}'
        f' QPushButton[menu_role="quit"] {{ color: {_rgb(accent)}; background: transparent;'
        f' border-color: {_rgb(accent, 153)}; padding: 6px 16px; font-weight: bold; }}'
        f' QPushButton[menu_role="quit"]:hover {{ border-color: {_rgb(accent)}; background: {_rgb(accent, 30)}; }}'
        f' QPushButton[menu_role="simple_row"] {{ background: transparent; border: none; text-align: left;'
        f' padding: 0; font-size: 17px; font-weight: bold; color: {text}; }}'
        f' QPushButton[menu_role="simple_row"]:hover {{ color: {_rgb(main)}; }}'
        f' QToolButton[menu_role="look"] {{ color: {text}; background: {field}; border: 1px solid {border};'
        ' border-radius: 6px; padding: 3px; font-weight: 600; }'
        f' QToolButton[menu_role="look"]:hover {{ border-color: {_rgb(main)}; }}'
        f' QToolButton[menu_role="look"]:checked {{ color: {_rgb(main)}; background: {_rgb(main, 36)};'
        f' border: 2px solid {_rgb(main)}; padding: 2px; }}'
        f' QPushButton[menu_role="card"] {{ text-align: left; padding: 0; border: 2px solid {border}; border-radius: 8px;'
        f' background: {field}; }}'
        f' QPushButton[menu_role="card"]:hover {{ border-color: {_rgb(main)}; }}'
        f' QPushButton[menu_role="card"]:checked {{ background: {_rgb(main, 36)}; border-color: {_rgb(main)}; }}'
        f' QLabel[menu_role="card_title"] {{ font-size: 18px; font-weight: bold; }}'
        f' QLabel[menu_role="setup_title"] {{ font-family: "{PANEL_TITLE_FONT}"; font-size: 20px; font-weight: bold;'
        f' color: {_rgb(main)}; }}'
        f' QLabel[menu_role="tour"] {{ font-size: 17px; font-weight: bold; }}'
        f' QFrame#tour_line {{ border: none; border-bottom: 1px solid {_rgb(accent, 150)};'
        f' background: {_rgb(accent, 26)}; }}'
        f' QPushButton[menu_role="primary"] {{ color: {on_main}; background: {_rgb(main)};'
        f' border-color: {_rgb(main)}; font-size: 16px; font-weight: bold; padding: 7px 22px; }}'
        f' QPushButton[menu_role="primary"]:hover {{ background: {_rgb(accent)}; border-color: {_rgb(accent)}; }}'
        ' QPushButton[menu_role="theme"] { text-align: left; padding: 10px 12px; border-radius: 10px;'
        ' font-size: 16px; }'
        f' QPushButton[menu_role="theme"]:checked {{ color: {text}; background: {_rgb(main, 30)};'
        f' border: 1px solid {_rgb(main)}; }}'
        f' QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{ color: {text}; background: {field};'
        f' border: 1px solid {border}; border-radius: 6px; padding: 3px 8px; selection-background-color:'
        f' {_rgb(main)}; selection-color: {on_main}; }}'
        f' QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover, QLineEdit:hover, QLineEdit:focus'
        f' {{ border-color: {_rgb(main)}; }}'
        f' QComboBox:disabled, QSpinBox:disabled, QLineEdit:disabled {{ color: {faint}; }}'
        # A kind of event without a layout of its own (the Layouts page): paler, what it takes is another's.
        f' QComboBox[inherits="true"] {{ color: {muted}; border-style: dashed; }}'
        # Its list under it, not the Mac's own menu over it, which has no theme (overlay.dropdown).
        ' QComboBox { combobox-popup: 0; }'
        ' QComboBox::drop-down { border: none; width: 18px; }'
        # Arrows in the theme's colour: a style sheet drops the system's own.
        f' QComboBox::down-arrow {{ image: url({arrow_image("down", main)}); width: 9px; height: 6px; }}'
        ' QSpinBox::up-button, QDoubleSpinBox::up-button { subcontrol-origin: border;'
        ' subcontrol-position: top right; width: 16px; border: none; }'
        ' QSpinBox::down-button, QDoubleSpinBox::down-button { subcontrol-origin: border;'
        ' subcontrol-position: bottom right; width: 16px; border: none; }'
        f' QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url({arrow_image("up", main)});'
        ' width: 9px; height: 6px; }'
        f' QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url({arrow_image("down", main)});'
        ' width: 9px; height: 6px; }'
        f' QComboBox QAbstractItemView {{ color: {text}; background: {_rgb(theme.ground)}; border: 1px solid'
        f' {_rgb(main)}; outline: none; selection-background-color: {_rgb(main)}; selection-color: {on_main}; }}'
        ' QComboBox QAbstractItemView::item { padding: 3px 8px; border: none; }'
        f' QComboBox QAbstractItemView::item:selected {{ background: {_rgb(main)}; color: {on_main}; }}'
        f' QComboBoxPrivateContainer {{ background: {_rgb(theme.ground)}; border: none; }}'
        f' QSlider::groove:horizontal {{ height: 4px; background: {border}; border-radius: 2px; }}'
        f' QSlider::sub-page:horizontal {{ background: {_rgb(main)}; border-radius: 2px; }}'
        f' QSlider::handle:horizontal {{ background: {_rgb(main)}; width: 14px; margin: -5px 0; border-radius: 7px; }}'
        ' QScrollBar:vertical { background: transparent; width: 8px; margin: 0; }'
        ' QScrollBar:horizontal { background: transparent; height: 8px; margin: 0; }'
        f' QScrollBar::handle {{ background: {_rgb(main, 64)}; border-radius: 4px; min-height: 24px;'
        ' min-width: 24px; }'
        f' QScrollBar::handle:hover {{ background: {_rgb(main, 170)}; }}'
        ' QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }'
        ' QScrollBar::add-page, QScrollBar::sub-page { background: none; }'
        f' QToolTip {{ color: {text}; background: {_rgb(theme.ground)}; border: 1px solid {_rgb(main)}; }}'
    )


def take_on_theme(root):
    """Hand the widgets under `root` (the settings' and layouts' pages, made for their own windows) to the
    window's theme: their own fixed colours go, their headings, notes and status lines take their part
    (menu_sheet)."""
    from turbohud.overlay import layouts_window, settings_window

    for widget in [root, *root.findChildren(QWidget)]:
        sheet = widget.styleSheet()
        if not sheet:
            continue
        role = None
        if layouts_window.STATUS_COLOUR in sheet:
            role = 'status'
        elif sheet.startswith(f'color: {settings_window.HEADING}; padding-top'):
            role = 'heading'
        elif sheet.startswith(f'color: {settings_window.HEADING}'):
            role = 'muted'
        # Kept: a colour of its own that means something (a swatch, a colour-blind sample).
        elif sheet != settings_window.READS_BUTTON and not sheet.startswith(('QCheckBox {', 'QLabel {', '#')):
            continue
        widget.setStyleSheet('')
        if role:
            widget.setProperty('menu_role', role)


def _rgb_of(colour):
    """(r, g, b) of '#rrggbb'."""
    return tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5))


def theme_dots(main, accent, size=18):
    """A theme's two colours as overlapping dots, for its button."""
    pixmap = QPixmap(round(size * 1.7), size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(*main))
    painter.drawEllipse(QRectF(1, 1, size - 2, size - 2))
    painter.setPen(QPen(QColor(7, 8, 13), 2))
    painter.setBrush(QColor(*accent))
    painter.drawEllipse(QRectF(size * 0.7, 1, size - 2, size - 2))
    painter.end()
    return QIcon(pixmap)


def in_lines(text, metrics, room):
    """`text` with line breaks between its words, so that each line is at most `room` pixels wide where its words
    allow it: for a label that must not wrap by itself (a wrapping one changes the window's height on Windows)."""
    lines = []
    for word in text.split(' '):
        if lines and metrics.horizontalAdvance(f'{lines[-1]} {word}') <= room:
            lines[-1] += f' {word}'
        else:
            lines.append(word)
    return '\n'.join(lines)


def _kept_free(field):
    """The width a style keeps free inside `field` (a QLineEdit), beside its text: 8 in Windows 11's look, none in Qt's own. Without
    it a section's Size px said "lobal" there (reported by the user on 2026-12-24)."""
    option = QStyleOptionFrame()
    field.initStyleOption(option)
    option.rect = QRect(0, 0, 100, max(field.height(), 1))
    return max(100 - field.style().subElementRect(QStyle.SE_LineEditContents, option, field).width(), 0)


def spin_box_width(box):
    """The least width of `box` (a QSpinBox, styled) that shows its widest text whole, left of its arrows: its
    lowest or highest number with its prefix and suffix, or its special text (such as 'global'). Asked for by
    the user on 2026-12-09: the tint strength and text size boxes were wider than their numbers need."""
    box.ensurePolished()
    metrics = box.fontMetrics()
    # Every digit as its widest one: a font's digits may differ in width ('225' was cut off in a box measured for
    # '300', reported by the user on 2026-12-10), with room for the field's own margins.
    widest = max('0123456789', key=metrics.horizontalAdvance)
    texts = [
        f'{box.prefix()}{"".join(widest if c.isdigit() else c for c in str(value))}{box.suffix()}'
        for value in getattr(box, 'room_for', None) or (box.minimum(), box.maximum())
    ]
    texts.append(box.specialValueText())
    need = max(metrics.horizontalAdvance(text) for text in texts) + max(6, metrics.averageCharWidth())
    need += _kept_free(box.lineEdit())
    option = QStyleOptionSpinBox()
    box.initStyleOption(option)
    width, height = need, max(QSpinBox.sizeHint(box).height(), 1)
    for _step in range(200):
        option.rect = QRect(0, 0, width, height)
        field = box.style().subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxEditField, box)
        arrows = box.style().subControlRect(QStyle.CC_SpinBox, option, QStyle.SC_SpinBoxUp, box)
        room = min(field.right(), arrows.left() - 1) - field.left() + 1
        if room >= need:
            return width
        width += need - room  # the field grows with the box, a pixel for each: there in a step or two
    return QSpinBox.sizeHint(box).width()


# A section's card's place and size boxes (asked for by the user on 2026-12-09): (key, label, tip).
PLACE_BOXES = (
    ('x', 'X', "Its left edge, in pixels from its screen's left"),
    ('y', 'Y', "Its top edge, in pixels from its screen's top"),
    ('w', 'W', 'Its width in pixels; a text section never narrower than its text'),
    ('h', 'H', 'Its height in pixels; a text section never lower than its text'),
)
PLACE_RANGE = (-9999, 9999)
SIZE_RANGE = (1, 9999)


CARD_FOOT = 12  # room under a section card's last option, so scrolled to its end it is not cut off


class CardStack(QStackedWidget):
    """The section cards, one shown at a time: as wide as the widest (the panel keeps its width from card to card),
    but as tall as the card shown, with CARD_FOOT under it (asked for by the user on 2026-12-12: a short card had a
    scroll bar, the stack being as tall as the tallest card, and scrolled on into empty room)."""

    def __init__(self):
        super().__init__()
        self.currentChanged.connect(lambda _index: self.updateGeometry())

    def sizeHint(self):
        whole, current = super().sizeHint(), self.currentWidget()
        if current is None:
            return whole
        return QSize(whole.width(), current.sizeHint().height() + CARD_FOOT)

    def minimumSizeHint(self):
        whole, current = super().minimumSizeHint(), self.currentWidget()
        if current is None:
            return whole
        return QSize(whole.width(), current.minimumSizeHint().height() + CARD_FOOT)

    def hasHeightForWidth(self):
        current = self.currentWidget()
        return current is not None and current.hasHeightForWidth()

    def heightForWidth(self, width):
        current = self.currentWidget()
        if current is None or not current.hasHeightForWidth():
            return -1
        return current.heightForWidth(width) + CARD_FOOT


class FittedSpinBox(QSpinBox):
    """A number box as wide as its widest text needs (spin_box_width), in its font and style sheet as they are
    when it is measured: the same whether or not it has been shown yet, so a card not yet seen measures as it
    will look (the panel is sized from its widest card). `room_for`: numbers to have room for instead of its own
    lowest and highest, for boxes under one another to be as wide as each other."""

    def __init__(self, room_for=None):
        super().__init__()
        self.room_for = room_for
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def sizeHint(self):
        return QSize(spin_box_width(self), QSpinBox.sizeHint(self).height())

    def minimumSizeHint(self):
        return self.sizeHint()

    def changeEvent(self, event):
        # Measured again in the font and style it has once in the panel (its menu theme's style sheet).
        if event.type() in (QEvent.FontChange, QEvent.StyleChange):
            self.updateGeometry()
        super().changeEvent(event)


TINT_STRENGTH_TIP = "How strong this section's tint and panel are: Global (the Look page's), or its own"
BOX_STRENGTH_TIP = "How strong the box behind this section is: Global (its style's, as made), or its own; its text always shows"


class TintStrength(QWidget):
    """A section's tint strength on its card (asked for by the user on 2026-12-09): Global ticked, the Look page's
    slider for all; else its own, set on the slider or typed in the box beside it, each following the other.
    `changed` says the strength (0 to 100), or -1 for Global; the slider only once let go (one Undo step)."""

    changed = Signal(int)

    def __init__(self):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.follows = readable_tick(QCheckBox('Global'))
        self.follows.setToolTip(
            "Follow the Tint strength slider on the Look page, as every section does at first"
        )
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setPageStep(TINT_STEP)
        self.slider.setTracking(False)  # said once let go; the box follows it meanwhile
        self.slider.setMinimumWidth(80)
        self.slider.setToolTip("This section's own tint strength: 0 clear, 50 as made, 100 solid")
        self.box = FittedSpinBox()
        self.box.setRange(0, 100)
        self.box.setSuffix(' %')
        self.box.setKeyboardTracking(False)  # the number typed, not each digit on the way
        self.box.setToolTip(self.slider.toolTip())
        for widget in (self.slider, self.box):
            # Laid out by their whole size, as Global (readable_tick): the Mac's style lays them out by a smaller
            # rectangle of its own, and the slider started 3 px inside Global's word (reported by the user on
            # 2026-12-11).
            widget.setAttribute(Qt.WA_LayoutUsesWidgetRect)
        row.addWidget(self.follows)
        row.addWidget(self.slider, 1)
        row.addWidget(self.box)
        self.slider.sliderMoved.connect(self._show_in_box)
        self.slider.valueChanged.connect(self._own)
        self.box.valueChanged.connect(self._own)
        self.follows.toggled.connect(self._global)
        self.show_strength(None)

    def value(self):
        """Its strength: 0 to 100, or -1 for Global."""
        return -1 if self.follows.isChecked() else self.box.value()

    def show_strength(self, strength):
        """Show `strength` (None: Global), saying nothing back."""
        for widget in (self.follows, self.slider, self.box):
            widget.blockSignals(True)
        self.follows.setChecked(strength is None)
        if strength is not None:
            self.slider.setValue(strength)
            self.box.setValue(strength)
        elif self.box.value() == 0:
            self.slider.setValue(TINT_DEFAULT)  # Global at first: its own starts as made
            self.box.setValue(TINT_DEFAULT)
        for widget in (self.follows, self.slider, self.box):
            widget.blockSignals(False)
        self._enable()

    def _enable(self):
        own = not self.follows.isChecked()
        self.slider.setEnabled(own)
        self.box.setEnabled(own)

    def _show_in_box(self, value):
        self.box.blockSignals(True)
        self.box.setValue(value)
        self.box.blockSignals(False)

    def _own(self, value):
        for widget in (self.slider, self.box):
            if widget.value() != value:
                widget.blockSignals(True)
                widget.setValue(value)
                widget.blockSignals(False)
        if not self.follows.isChecked():
            self.changed.emit(value)

    def _global(self, on):
        self._enable()
        self.changed.emit(-1 if on else self.box.value())


VALUE_WIDGETS = (QAbstractSpinBox, QComboBox, QAbstractSlider)  # what a turn of the wheel would change


TIP_LETTERS = 70  # a tooltip's longest line


def tip_in_lines(text):
    """A tooltip's `text` in lines of at most TIP_LETTERS, broken between words; its own line breaks kept. Qt shows
    plain text as one line, however long (reported by the user on 2026-12-15)."""
    return '\n'.join(
        textwrap.fill(line, TIP_LETTERS, break_long_words=False, break_on_hyphens=False)
        for line in text.split('\n')
    )


class WheelScrolls(QObject):
    """In the window `panel`, the mouse wheel over a number box, a list or a slider scrolls the page it is on and
    leaves its value alone (asked for by the user on 2026-12-10: scrolling down the options changed them); its arrows,
    typing and dragging change it as ever. A list's open popup still scrolls its choices, a scroll bar scrolls.
    It also shows the window's tooltips in lines (tip_in_lines): one filter on the app for both, as each costs a call
    for every event."""

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel

    def eventFilter(self, watched, event):
        if (
            event.type() not in (QEvent.Wheel, QEvent.ToolTip)
            or not isinstance(watched, QWidget)
            or watched.window() is not self.panel
        ):
            return False
        if event.type() == QEvent.ToolTip:
            tip = watched.toolTip()
            if not tip:
                return False  # its parent's, asked for next
            QToolTip.showText(
                event.globalPos(), tip_in_lines(tip), watched, QRect(), watched.toolTipDuration()
            )
            return True
        value = watched
        while value is not None and not isinstance(value, (*VALUE_WIDGETS, QScrollArea)):
            value = value.parentWidget()  # the box's own text field, inside the number box
        if not isinstance(value, VALUE_WIDGETS) or isinstance(value, QScrollBar):
            return False
        area = value.parentWidget()
        while area is not None and not isinstance(area, QScrollArea):
            area = area.parentWidget()
        if area is not None:
            QApplication.sendEvent(area.verticalScrollBar(), event)
        return True


def swatch_rows(parts, picked):
    """(a widget, its buttons by part): a row of colours (REV_SWATCHES) for each of `parts`; a click calls
    picked(which part, '#rrggbb')."""
    widget = QWidget()
    rows = QGridLayout(widget)
    rows.setContentsMargins(0, 0, 0, 0)
    rows.setHorizontalSpacing(2)
    swatches = []
    for part, words in enumerate(parts):
        name = QLabel(words)
        name.setProperty('menu_role', 'muted')
        rows.addWidget(name, part, 0)
        buttons = []
        for column, colour in enumerate(REV_SWATCHES, start=1):
            button = Swatch(colour)
            button.clicked.connect(lambda _checked=False, part=part, colour=colour: picked(part, colour))
            rows.addWidget(button, part, column)
            buttons.append(button)
        swatches.append(buttons)
    return widget, swatches


class SectionColours(QWidget):
    """A section's own colours in the Turbo style (SectionPlace.colours; the user, 2026-12-19): Global, a set of
    rev_colours.REV_PALETTES, or the player's own highlight and lines."""

    changed = Signal(object)  # a set's key, the player's own two, or None: Global

    def __init__(self):
        super().__init__()
        self.own = [DEFAULT_REV_COLOURS[0], SET_LINES['turbo']]
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.box = Dropdown()
        self.box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.box.setToolTip(SECTION_COLOURS_TIP)
        self.box.setIconSize(QSize(*REV_ICON))
        self.box.addItem('Global', '')
        for key, (name, three) in REV_PALETTES.items():
            self.box.addItem(rev_icon(three), name, key)
        self.box.addItem('Your own', OWN_PALETTE)
        self.box.currentIndexChanged.connect(lambda _index: self._picked())
        self.column.addWidget(self.box, 0, Qt.AlignLeft)
        self.rows, self.swatches = None, ()  # made once Your own is picked: every section has this list

    def show_colours(self, colours):
        """Show `colours` as `changed` gives them, saying nothing back."""
        own = isinstance(colours, tuple)
        if own:
            self.own = list(colours)
        self.box.blockSignals(True)
        self.box.setCurrentIndex(self.box.findData(OWN_PALETTE if own else colours or ''))
        self.box.blockSignals(False)
        self._show_own()

    def _show_own(self):
        own = self.box.currentData() == OWN_PALETTE
        if own and self.rows is None:
            self.rows, self.swatches = swatch_rows(('Highlight', 'Lines'), self._picked)
            self.column.addWidget(self.rows)
        if self.rows is not None:
            self.rows.setVisible(own)
        for part, buttons in enumerate(self.swatches):
            for button in buttons:
                button.chosen = button.color == self.own[part]
                button.update()

    def _picked(self, part=None, colour=''):
        if part is not None:
            self.own[part] = colour
        self._show_own()
        key = self.box.currentData()
        self.changed.emit(tuple(self.own) if key == OWN_PALETTE else key or None)


def crosshair_icon(shape):
    """The Crosshair's `shape` small, for its name in the list."""
    side = 22
    image = QPixmap(2 * side, 2 * side)
    image.setDevicePixelRatio(2)
    image.fill(QColor('#3a3e44'))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    draw_crosshair(painter, side, side, Crosshair(shape, line=2))
    painter.end()
    return QIcon(image)


SHOW_FROM_FOLDER = 'Show from folder…'
IMAGE_LETTERS = 22  # of an image's name in the lists


class PictureCard(QObject):
    """An image section's options on its card, a line each (`lines`): its file, in front or behind, opacity, shape, and Remove."""

    changed = Signal(object)  # the core.pictures.Picture it shows now; one without a file: removed

    def __init__(self, parent=None):
        super().__init__(parent)
        self.picture = NO_PICTURE
        self.files = []
        self.file = Dropdown()
        self.file.setMaximumWidth(220)
        self.file.currentIndexChanged.connect(lambda index: self._pick(file=self.file.itemData(index)))
        self.where = Dropdown()
        self.where.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for text, behind in (('In front', False), ('Behind the sections', True)):
            self.where.addItem(text, behind)
        self.where.currentIndexChanged.connect(lambda index: self._pick(behind=self.where.itemData(index)))
        self.opacity = FittedSpinBox()
        self.opacity.setRange(*PICTURE_OPACITIES)
        self.opacity.setSingleStep(5)
        self.opacity.setSuffix(' %')
        self.opacity.setKeyboardTracking(False)  # the number typed, not each digit on the way
        self.opacity.valueChanged.connect(lambda value: self._pick(opacity=value))
        self.shape = readable_tick(QCheckBox())
        self.shape.toggled.connect(lambda on: self._pick(keep_shape=on))
        self.remove = QPushButton('Remove')
        self.remove.clicked.connect(lambda: self.changed.emit(NO_PICTURE))
        self.lines = [
            ('File', 'Which of the PNG files in your images folder it shows', self.file),
            ('Where', 'In front of the sections, or behind them as a background', self.where),
            ('Opacity', 'How much of it shows: 100 % as it is, 5 % hardly there', self.opacity),
            (
                'Keep shape',
                'As large as its box allows, in its own shape; not ticked, stretched to the whole box',
                self.shape,
            ),
            ('This layout', 'Take it out of this layout. The file stays in your images folder', self.remove),
        ]
        for _text, tip, widget in self.lines:
            widget.setToolTip(tip)

    def set_files(self, names):
        self.files = list(names)
        self.show_picture(self.picture)

    def show_picture(self, picture):
        """Show `picture`, saying nothing back."""
        self.picture = picture
        widgets = (self.file, self.where, self.opacity, self.shape)
        for widget in widgets:
            widget.blockSignals(True)
        self.file.clear()
        for name in self.files:
            self.file.addItem(name, name)
        if picture.file and picture.file not in self.files:
            self.file.addItem(f'{picture.file} (missing)', picture.file)
        self.file.setCurrentIndex(self.file.findData(picture.file))
        self.where.setCurrentIndex(self.where.findData(picture.behind))
        self.opacity.setValue(picture.opacity)
        self.shape.setChecked(picture.keep_shape)
        for widget in widgets:
            widget.blockSignals(False)

    def _pick(self, **change):
        picture = replace(self.picture, **change)
        if picture.file and picture != self.picture:
            self.picture = picture
            self.changed.emit(picture)


class CardArea(QScrollArea):
    """Where a section's options scroll, as wide as they want to be now. Qt keeps an area's first measure, of the text in the
    system's font, before the menu has its own: with a long text the menu opened up to 150 pixels too wide on Windows and Linux."""

    def sizeHint(self):
        frame, letter = 2 * self.frameWidth(), self.fontMetrics().height()
        wanted = self.widget().sizeHint() if self.widget() is not None else QSize(0, 0)
        return (wanted + QSize(frame, frame)).boundedTo(QSize(36 * letter, 24 * letter))  # Qt's own bounds


class CrosshairLook(QObject):
    """The Crosshair's options on its card, a line each (`lines`): its shape, colour, opacity, line, and when it shows; then the
    moving mark's (core.aim)."""

    changed = Signal(object)  # the core.crosshair.Crosshair picked

    def __init__(self, parent=None):
        super().__init__(parent)
        self.look = DEFAULT_CROSSHAIR
        self.can_move = True  # whether TSU's camera is read here (set_can_move)
        self.shape = self._shapes('shape')
        self.colours, self.swatches = self._swatches('colour')
        self.opacity = self._number(OPACITIES, 10, ' %')
        self.opacity.valueChanged.connect(lambda value: self._pick(opacity=value))
        self.line = self._number(CROSSHAIR_LINES, 1, ' px')
        self.line.valueChanged.connect(lambda value: self._pick(line=value))
        self.always = readable_tick(QCheckBox())
        self.always.toggled.connect(lambda on: self._pick(always=on))
        self.moving = readable_tick(QCheckBox())
        self.moving.toggled.connect(lambda on: self._pick(moving=on))
        self.moving_shape = self._shapes('moving_shape')
        self.moving_colours, self.moving_swatches = self._swatches('moving_colour')
        self.far = self._number(FAR, 10, ' m')
        self.far.valueChanged.connect(lambda value: self._pick(far=value))
        self.joined = readable_tick(QCheckBox())
        self.joined.toggled.connect(lambda on: self._pick(joined=on))
        self.lines = [
            ('Shape', 'What the crosshair looks like', self.shape),
            ('Colour', 'Its colour; the thin dark edge round it stays', self.colours),
            ('Opacity', 'How much of it shows: 100 % solid, 10 % hardly there', self.opacity),
            ('Line', 'How thick its lines are', self.line),
            ('Always', CROSSHAIR_ALWAYS_TIP, self.always),
            ('Moving', MOVING_TIP, self.moving),
            ('Its shape', 'What the moving mark looks like', self.moving_shape),
            ('Its colour', "The moving mark's colour, and the line's", self.moving_colours),
            (
                'Distance',
                'How far ahead of your car the moving mark aims: about as far as the cars you shoot at',
                self.far,
            ),
            ('Line to it', 'A thin line from the mark that stays to the moving one', self.joined),
        ]
        for _text, tip, widget in self.lines:
            widget.setToolTip(tip)
        self.show_look(self.look)

    def _shapes(self, name):
        box = Dropdown()
        box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        box.setIconSize(QSize(22, 22))
        for key, (text, _parts) in SHAPES.items():
            box.addItem(crosshair_icon(key), text, key)
        box.currentIndexChanged.connect(lambda index: self._pick(**{name: box.itemData(index)}))
        return box

    def _swatches(self, name):
        holder, buttons = QWidget(), []
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        for colour in CROSSHAIR_COLOURS:
            button = Swatch(colour)
            button.clicked.connect(lambda _checked=False, colour=colour: self._pick(**{name: colour}))
            row.addWidget(button)
            buttons.append(button)
        return holder, buttons

    def set_can_move(self, can):
        """Whether the moving mark works here: greyed out where TSU's camera is not read (Linux)."""
        self.can_move = can
        self.moving.setToolTip(MOVING_TIP if can else MOVING_NOT_HERE)
        self._show_can()

    def _show_can(self):
        self.moving.setEnabled(self.can_move)
        for widget in (self.moving_shape, self.moving_colours, self.far, self.joined):
            widget.setEnabled(self.can_move and self.look.moving)

    @staticmethod
    def _number(span, step, suffix):
        box = FittedSpinBox()
        box.setRange(*span)
        box.setSingleStep(step)
        box.setSuffix(suffix)
        box.setKeyboardTracking(False)  # the number typed, not each digit on the way
        return box

    def show_look(self, look):
        """Show `look`, saying nothing back."""
        self.look = look
        widgets = (
            self.shape,
            self.opacity,
            self.line,
            self.always,
            self.moving,
            self.moving_shape,
            self.far,
            self.joined,
        )
        for widget in widgets:
            widget.blockSignals(True)
        self.shape.setCurrentIndex(self.shape.findData(look.shape))
        self.opacity.setValue(look.opacity)
        self.line.setValue(look.line)
        self.always.setChecked(look.always)
        self.moving.setChecked(look.moving)
        self.moving_shape.setCurrentIndex(self.moving_shape.findData(look.moving_shape))
        self.far.setValue(look.far)
        self.joined.setChecked(look.joined)
        for widget in widgets:
            widget.blockSignals(False)
        for buttons, colour in ((self.swatches, look.colour), (self.moving_swatches, look.moving_colour)):
            for button in buttons:
                button.chosen = button.color == colour
                button.update()
        self._show_can()

    def _pick(self, **change):
        look = replace(self.look, **change)
        if look != self.look:
            self.show_look(look)
            self.changed.emit(look)


class MovePanel(QWidget):
    """TurboHUD's one window, shown in move mode (asked for by the user on 2026-12-08: the move-mode panel,
    the settings window and the layouts window were three windows, a lot to take in): its pages in a list
    at the left, one shown at a time, and a bar at the bottom with Undo, Redo, Relearn map, the preset in
    use, Quit and Lock. Sections lists every section with its Show tick; the one picked shows its own
    options beside the list. Look holds what goes for every section; the settings window's tabs
    (adopt_settings) and the layouts (LayoutsWindow) are pages of it too. Sections in the same group move
    together."""

    lock_requested = Signal()
    quit_requested = Signal()
    wanted_changed = Signal(str, bool)  # section name, shown
    section_picked = Signal(str)  # a section clicked in the list: selected on the screen too
    all_wanted = Signal(bool)  # every section shown (All) or hidden (None)
    group_changed = Signal(str, str)  # section name, group ('' for none)
    align_requested = Signal(str, bool, bool)  # section name, centre across, centre down
    place_typed = Signal(
        str, str, int
    )  # section name, 'x', 'y', 'w' or 'h', the number typed (place_numbers)
    preset_save_requested = Signal(int)  # the preset's number
    preset_load_requested = Signal(int)
    preset_delete_requested = Signal(int)
    preset_renamed = Signal(int, str)  # the preset's number, its name
    auto_preset_changed = Signal(str, int)  # an event mode, the preset loaded as one begins (0: none)
    preset_key_changed = Signal(
        int, int
    )  # the preset's number, its Ctrl+Shift key (layouts_window.NO_KEY: none)
    preset_camera_changed = Signal(int, str)  # the preset's number, its camera key ('': the usual one)
    preset_new_requested = Signal()  # the layout kept as one more preset
    reachable_changed = Signal(int, bool)  # the preset's number, whether the controller buttons reach it
    preset_moved = Signal(int, int)  # the preset's number, one line up (-1) or down (1) in the list
    layout_button_wanted = Signal(str, bool)  # 'back' or 'next', whether its button is waited for
    layout_button_cleared = Signal(str)
    own_layout_requested = Signal()  # and that one for the kind of event one is in
    ungroup_requested = Signal(str)  # a group's sections out of it (asked for by the user on 2026-12-09)
    ungroup_all_requested = Signal()  # every section out of its group (asked for by the user on 2026-11-20)
    # The sections selected on the screen (Ctrl+click) in one group, or out of theirs (asked for by the user on
    # 2026-12-11).
    group_selected_requested = Signal()
    ungroup_selected_requested = Signal()
    undo_requested = Signal()
    redo_requested = Signal()  # forward again after Undo (asked for by the user on 2026-11-13)
    screen_default_requested = Signal()  # the shipped layout for this screen
    screen_chosen = Signal(int)  # the monitor to move the HUD to (LayoutsWindow.set_screens)
    export_requested = Signal()  # the layout to a file, to share
    import_requested = Signal()  # a layout from a file, fitted to this screen
    design_requested = Signal(int, int)  # the design screen for this size (width, height)
    design_save_requested = Signal()
    design_load_requested = Signal()  # Load design... (2026-12-11)
    design_cancel_requested = Signal()
    save_requested = (
        Signal()
    )  # the layout in use saved as it is now, as Ctrl+S (asked for by the user on 2026-12-24)
    relearn_requested = Signal()  # forget the current track's map and learn it again
    tint_changed = Signal(str, bool)  # section name, a tint behind its text
    status_parts_changed = Signal(tuple)  # what Vehicle status shows (Settings.car_status_parts)

    simple_changed = Signal(bool)  # the Simple menu or the full one (Settings.simple_menu)
    analogue_clock_changed = Signal(bool)  # the Clock as a round face (Settings.analogue_clock)
    pit_layout_changed = Signal(str)  # the Pit stop's in the Turbo style (Settings.pit_layout)
    pitch_turned = Signal(bool)  # the Pitch map to lie (True) or stand: its box turned
    teams_laid = Signal(bool)  # the Teams one under another (True) or side by side: its box changes shape
    delta_against_changed = Signal(str)  # the lap the delta compares with (Settings.delta_against)
    lap_forgotten = Signal()  # forget the lap kept for it on this track
    pitch_look_changed = Signal(str)  # the Pitch map's (Settings.pitch_look)
    picture_changed = Signal(str, object)  # an image section, what it shows now (core.pictures.Picture)
    image_wanted = Signal()  # Add image…
    images_folder_wanted = Signal()  # Images folder…
    image_file_wanted = Signal(str)  # Show from folder…: the name of a file in the images folder
    images_delete_wanted = Signal()  # Delete images…
    crosshair_changed = Signal(object)  # the Crosshair's look (core.crosshair.Crosshair)
    rockets_look_changed = Signal(str)  # the Rockets panel's (Settings.rockets_look)
    speedometer_changed = Signal(str)  # the speed's in the Turbo style (Settings.speedometer)
    section_colours_changed = Signal(
        str, object
    )  # section name, its own Turbo colours (SectionPlace.colours)
    rev_colours_changed = Signal(
        str, tuple
    )  # the Turbo speedometer's colours: the set's key, the player's own three
    text_centred_changed = Signal(str, bool)  # section name, its text in the middle of its box
    winner_preview_changed = Signal(bool)  # the race leader banner's 🏁: the winner's banner in move mode
    font_size_changed = Signal(str, int)  # section name, its own text size in pixels; 0: the global one
    tint_strength_changed = Signal(str, int)  # section name, its own tint strength; -1: the global one
    global_font_changed = Signal(int)  # the global text size in pixels
    all_global_requested = Signal()  # every text section follows the global text size
    # A section's own font (asked for by the user on 2026-11-20): its name and the family, '' the
    # system font, None the global one.
    family_changed = Signal(str, object)
    global_family_changed = Signal(str)  # the global font: a family, '' the system's
    all_global_family_requested = Signal()  # every text section in the global font
    add_font_requested = Signal()  # Add font...: a font file, copied into the fonts folder
    fonts_folder_requested = Signal()  # Fonts folder...: the fonts folder in the file manager
    spacing_changed = Signal(str, int)  # section name, its line spacing in percent of the usual
    # A section's HUD style (asked for by the user on 2026-12-06): its name and the style's name, None
    # the global one; and the global style.
    style_changed = Signal(str, object)
    border_changed = Signal(str, object)  # section name, its own border: True, False or None (global)
    global_style_changed = Signal(str)
    # A HUD style's colours picked on the Colours page (asked for by the user on 2026-12-10): the style's name, its
    # accent and its panel colour ('#rrggbb', '' the style's own).
    style_colour_changed = Signal(str, str, str)
    all_global_style_requested = Signal()  # every section in the global style
    menu_theme_changed = Signal(str)  # the window's colour theme (core.menu_themes), picked on its Theme page
    size_kept = Signal(int, int)  # the size its corner grip was dragged to, once the drag has settled
    place_kept = Signal(int, int)  # where it was dragged to by its background, once the drag has settled

    focusable = True  # it takes clicks on its tick boxes and buttons

    def __init__(
        self,
        native,
        sections,
        shortcuts,
        commands=False,
        saved_presets=(),
        lock_key='Ctrl+Shift+L',
        preset_names=None,
        auto_presets=None,
        menu_theme=DEFAULT_MENU_THEME,
        size=None,
        preset_keys=None,
        reachable=(),
        layout_buttons=None,
        layout_cameras=None,
        preset_order=(),
        simple=False,
    ):
        super().__init__(None, window_flags())
        self.native = native
        self.simple = False  # the Simple menu instead of the pages (set_simple)
        self.simple_menu = SimpleMenu(sections)
        self.setup = SetupPage()  # the first start's questions, over either menu (set_setup)
        self.asking = False  # they show
        self.tour = TourLine()  # the tutorial's step, above the Simple menu (show_tour)
        self.tour.key = menu_key(lock_key, shortcuts)
        self.touring = False
        self.setWindowTitle('TurboHUD - Move Mode')
        # The mouse wheel scrolls the page, never a value under it (WheelScrolls).
        self._wheel = WheelScrolls(self)
        QApplication.instance().installEventFilter(self._wheel)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.theme = menu_palette(menu_theme)
        self.boxes = {}  # section name -> its Show tick
        self.names = {}  # section name -> its name in the list, which picks it
        self.details = {}  # section name -> its options, beside the list
        self.badges = {}  # section name -> its group's letter in the list, shown while it is in one
        self.groups = {}
        self.centres = {}
        self.winner_preview = None  # the race leader banner's 🏁 switch, once its options are made
        self.status_parts = {}  # Vehicle status's tick boxes: part -> its QCheckBox (_status_parts_line)
        self.tints = {}
        self.font_sizes = {}
        self.tint_strengths = {}  # section name -> its TintStrength (Global: the Look page's)
        self.places = {}  # section name -> {'x', 'y', 'w', 'h': its number box} (show_places)
        self.spacings = {}
        self.families = {}  # section name -> its font list
        self.styles = {}  # section name -> its style list
        self.borders = {}  # section name -> its border list (Global, On, Off)
        self.section_colours = {}  # section name -> its SectionColours
        self._fonts = ({}, '')  # the fonts offered and the global one (set_fonts)
        self.pages = {}  # a page's key -> its widget in the stack
        self.sized_by_hand = tuple(size) if size else None  # dragged by its corner grip (fit_height keeps it)
        self._keep_size = QTimer(self)  # size_kept once a drag has settled, not at each step of it
        self._keep_size.setSingleShot(True)
        self._keep_size.setInterval(PANEL_SIZE_SETTLE_MS)
        self._keep_size.timeout.connect(lambda: self.size_kept.emit(*self.sized_by_hand))
        self._moving = False  # dragged by its background (mousePressEvent) since TurboHUD last placed it
        self._keep_place = QTimer(self)  # place_kept once a drag has settled
        self._keep_place.setSingleShot(True)
        self._keep_place.setInterval(PANEL_SIZE_SETTLE_MS)
        self._keep_place.timeout.connect(lambda: self.place_kept.emit(self.x(), self.y()))
        self._fitting = False  # fit_height is sizing it, not the player
        self._room = (None, None)  # the screen room fit_height last had
        self._gripping = False  # its corner grip held (eventFilter)
        self.folded = False  # its two bars alone (set_folded)
        self._open_width = PANEL_LEAST_WIDTH  # its width when it was folded
        self._page_needs = {}  # a page's key -> the width it needs side by side (wanted_width)
        self._sections_folded, self._list_needs = False, PANEL_LIST_WIDTH
        self.nav = {}  # a page's key -> its name in the page list
        self.glows = []  # (widget, its glow): the name and Lock HUD, lit in the theme's colour
        load_font_files(PANEL_FONTS_PATH / name for name in PANEL_FONT_FILES)
        hints = help_lines(shortcuts, commands, lock_key)
        column = QVBoxLayout(self)
        column.setContentsMargins(1, 1, 1, 1)  # inside its edge (paintEvent)
        column.setSpacing(0)
        column.addWidget(self._title_bar(hints[0]))
        self.body = QWidget()  # the page list and the open page: hidden while folded (set_folded)
        body = QHBoxLayout(self.body)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        nav = QFrame()
        nav.setObjectName('nav')
        nav.setFixedWidth(PANEL_NAV_WIDTH)
        self.nav_side = side = QVBoxLayout(nav)
        side.setContentsMargins(12, 12, 12, 16)
        side.setSpacing(10)
        self.search = QLineEdit()  # overlay.search
        self.search.setPlaceholderText(SEARCH_HINT)
        self.search.setToolTip(SEARCH_TIP)
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName(SEARCH_HINT)
        self.search.textChanged.connect(self._searched)
        self.search.returnPressed.connect(self._open_first)
        self.search.installEventFilter(self)  # Escape clears it
        side.addWidget(self.search)
        self.found = FoundPage()
        self.found.chosen.connect(self.open_found)
        self._searched_from = None  # the page's key as the search began, back once it is cleared
        # The page list scrolls where the window is too low for it: with the Images page Car classes and About no longer fit
        # at its usual height, and were gone (2026-12-30).
        pages = QWidget()
        self.nav_column = QVBoxLayout(pages)
        self.nav_column.setContentsMargins(0, 0, 0, 0)
        self.nav_column.setSpacing(PANEL_NAV_GAP)
        self.nav_area = self._scrolling(pages, across=False)
        side.addWidget(self.nav_area, 1)
        self.nav_group = QButtonGroup(self)
        self.nav_column.addStretch()
        self.extra = QVBoxLayout()  # below the page list: Car classes and About (adopt_settings)
        self.extra.setSpacing(PANEL_NAV_GAP)
        self.nav_column.addLayout(self.extra)
        # The preset in use (asked for by the user on 2026-11-19), at the foot of the page list as in the
        # mockup, in the theme's accent.
        self.current_preset = QLabel('Layout: none')
        self.current_preset.setProperty('menu_role', 'status')
        self.current_preset.setContentsMargins(10, 6, 0, 0)
        # One line, as the Sections page's help: a label whose words wrap asks a top-level window for a height
        # to suit its width, which Windows gives it whenever TurboHUD resizes it (seen by the user on 2026-12-09:
        # 773 px where 660 was asked for).
        self.current_preset.setToolTip(
            'The layout in use; (changed): moved on from the one loaded or saved last'
        )
        side.addWidget(self.current_preset)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.found)
        page_room = QVBoxLayout()
        page_room.setContentsMargins(*PANEL_PAGE_MARGINS)
        page_room.addWidget(self.stack)
        body.addWidget(nav)
        body.addLayout(page_room, 1)
        column.addWidget(self.body, 1)
        self.simple_menu.hide()
        self.tour.hide()
        self.setup.hide()
        column.addWidget(self.tour)
        column.addWidget(self.simple_menu, 1)
        column.addWidget(self.setup, 1)
        # The sections in two pages of the list (asked for by the user on 2026-12-22): Racing, and below it Teams &
        # Arena with the sections made only for those events; one page, each showing its own side (_show_side).
        self._add_page(
            'sections',
            RACING_PAGE,
            'Show each section, and where it goes and how it looks',
            self._sections_page(sections, hints[1:]),
        )
        # Each goes right under Racing: the last one added is the first of them.
        if 'images' in self.section_sides.values():
            self._add_side_page(
                'images', IMAGES_PAGE, 'Images of your own, in front of the sections or behind them'
            )
        if 'arena' in self.section_sides.values():
            self._add_side_page(
                'arena', ARENA_PAGE, 'The sections for team events and arena modes: they show only in those'
            )
        self._add_page(
            'look', 'Look', 'The HUD style, text size and font of every section', self._look_page()
        )
        # Every colour of the HUD on one page (the user, 2026-12-24: half of them were on Look).
        self._add_page(
            'colours',
            'Colours',
            "The HUD styles' colours, the text's, and colour-blind friendly ones",
            self._colours_page(),
        )
        # The presets, layout files and the design screen (a window of their own from 2026-11-15 to
        # 2026-12-08): two pages, one under the other in the list (the user, 2026-12-22: files and Design drowned
        # below the presets), their signals passed on as the panel's.
        self.layouts = LayoutsWindow(
            native,
            window_flags(),
            shortcuts,
            saved_presets,
            preset_names,
            auto_presets,
            preset_keys,
            reachable,
            layout_buttons,
            layout_cameras,
            preset_order,
        )
        self.layouts.embed()
        take_on_theme(self.layouts)
        take_on_theme(self.layouts.screen_page)
        for name in (
            'preset_save_requested',
            'preset_load_requested',
            'preset_delete_requested',
            'preset_renamed',
            'auto_preset_changed',
            'preset_key_changed',
            'preset_camera_changed',
            'preset_new_requested',
            'own_layout_requested',
            'reachable_changed',
            'preset_moved',
            'layout_button_wanted',
            'layout_button_cleared',
            'screen_default_requested',
            'screen_chosen',
            'export_requested',
            'import_requested',
            'design_requested',
            'design_save_requested',
            'design_load_requested',
            'design_cancel_requested',
        ):
            getattr(self.layouts, name).connect(getattr(self, name))
        self._add_page(
            'layouts',
            'Layouts',
            'Your layouts, and which one loads for each kind of event',
            self.layouts,
        )
        self._add_page(
            'screen',
            SCREEN_PAGE,
            'Which monitor the HUD is on, layout files, and a layout for another screen size',
            self.layouts.screen_page,
        )
        # This window's colours last, under the layouts' pages (asked for by the user on 2026-12-09).
        self._add_page('theme', 'Theme', "This window's colours", self._theme_page())
        self.foot = self._bottom_bar(sections)
        column.addWidget(self.foot)
        if sections:
            self.show_section(sections[0].name)
        self.show_page('sections')
        self.set_menu_theme(self.theme.key)
        self.set_simple(simple)
        self.fit_height(None)

    def _title_bar(self, hint):
        """The bar along the top, as in the mockup: TURBOHUD in Orbitron, lit; MOVE MODE in the accent; and how
        to move a section."""
        bar = QFrame()
        bar.setObjectName('title_bar')
        bar.setFixedHeight(PANEL_BAR_HEIGHT[0])
        self.title_row = row = QHBoxLayout(bar)
        row.setContentsMargins(20, 0, 20, 0)
        row.setSpacing(14)
        brand = QLabel('TURBOHUD')
        brand.setProperty('menu_role', 'brand')
        self._space_letters(brand, 3)
        self._glow(brand, 12)
        row.addWidget(brand)
        badge = QLabel(MOVE_BADGE)
        badge.setProperty('menu_role', 'badge')
        self._space_letters(badge, 2)
        row.addWidget(badge, 0, Qt.AlignVCenter)
        self.mode_badge = badge  # DESIGN MODE and the size while designing (set_designing)
        row.addStretch()
        note = QLabel(hint)
        note.setProperty('menu_role', 'hint')
        row.addWidget(note)
        self.mode_hint = (
            note,
            hint,
        )  # a shorter one while designing, beside the longer badge (set_designing)
        # The Simple menu or this full one (the user, 2026-12-27: new players found the full one a lot at once).
        self.view = QPushButton(FULL_MENU)
        self.view.setProperty('menu_role', 'ghost')
        self.view.clicked.connect(self._view_clicked)
        row.addWidget(self.view, 0, Qt.AlignVCenter)
        # Fold it to its two bars, to see and drag the sections under it (asked for by the user on 2026-12-09: on
        # one screen it can be in the way).
        self.fold = QPushButton(FOLD_SIGNS[False])
        self.fold.setProperty('menu_role', 'fold')
        self.fold.setFixedWidth(PANEL_SMALL_BUTTON)
        self.fold.setToolTip(FOLD_TIPS[False])
        self.fold.clicked.connect(lambda: self.set_folded(not self.folded))
        row.addWidget(self.fold, 0, Qt.AlignVCenter)
        return bar

    def _view_clicked(self):
        self.set_simple(not self.simple)
        self.simple_changed.emit(self.simple)

    def set_simple(self, simple):
        """The Simple menu (`simple`) or the pages with every option in the window, saying nothing back."""
        if self._searched_from is not None:
            self.show_page(self._searched_from)
        self.simple = simple
        self.view.setText(FULL_MENU if simple else SIMPLE_MENU)
        self.view.setToolTip(FULL_MENU_TIP if simple else SIMPLE_MENU_TIP)
        self._show_view()
        self.fit_height(*self._room)
        if not simple and self.details:
            self._catch_up()

    def _catch_up(self):
        """The full menu opened from the Simple one, which leaves the pages as they were (show_section): the section selected
        there is picked here too (reported by the user on 2026-12-28), else one of the list that shows."""
        if self.selected_names:
            name = self.selected_names[-1]
            self.show_section(name)
            # Once more when the list is laid out: until then it does not scroll as far as it should.
            QTimer.singleShot(0, self, lambda: self.rows_area.ensureWidgetVisible(self.names[name]))
        else:
            self._show_side(self.side)

    def show_simple(self, kind, event=''):
        """The Simple menu's list for `kind` (core.simple.KINDS; `event`: SimpleMenu.show_layout), the window as tall as it needs."""
        self.simple_menu.show_layout(kind, event)
        self.fit_height(*self._room)

    def set_setup(self, asking, look=None, first=True):
        """The first start's questions instead of the menu (`look`: the one picked as they open), or the menu again."""
        if asking:
            self.set_folded(False)
            self.setup.begin(look or LOOK_FIRST, first)
        self.asking = asking
        self._show_view()
        self.fit_height(*self._room)

    def show_tour(self, step):
        """The tutorial at `step` (core.setup), or gone at NO_TOUR."""
        self.touring = step != NO_TOUR
        if self.touring:
            self.tour.show_step(step)
        self._show_view()
        self.fit_height(*self._room)

    def _show_view(self):
        """The pages, the Simple menu, or neither while folded, and the buttons that go with each."""
        self.setup.setVisible(self.asking)
        for widget in (self.foot, self.view, self.fold):  # the questions have their own buttons
            widget.setVisible(not self.asking)
        self.mode_badge.setText(SETUP_BADGE if self.asking else MOVE_BADGE)
        self.tour.setVisible(self.touring and self.simple and not self.folded and not self.asking)
        self.body.setVisible(not self.folded and not self.simple and not self.asking)
        self.simple_menu.setVisible(not self.folded and self.simple and not self.asking)
        self.grip.setVisible(not self.folded and not self.simple)  # the Simple menu has a size of its own
        self.save.setVisible(not self.simple)  # it saves by itself
        if self.relearn is not None:
            self.relearn.setVisible(not self.simple)

    def set_folded(self, folded):
        """Fold the window to its title bar and its bottom bar (Undo, Redo, Quit, Lock HUD), the pages hidden, or
        open it again at the size it had."""
        if folded == self.folded:
            return
        if folded:
            self._open_width = self.width()  # folded as wide as it is open
        self.folded = folded
        self._show_view()
        self.fold.setText(FOLD_SIGNS[folded])
        self.fold.setToolTip(FOLD_TIPS[folded])
        self.fit_height(*self._room)
        screen = self.screen()
        if not folded and self.isVisible() and screen is not None:
            # Opened where it was folded near the screen's foot: moved up, wholly on the screen.
            area = screen.availableGeometry()
            spot = kept_panel_place((self.x(), self.y()), (self.width(), self.height()), [area.getRect()])
            if spot is not None and spot != (self.x(), self.y()):
                self.move(*spot)

    @staticmethod
    def _space_letters(label, pixels):
        """`label`'s letters `pixels` apart, as the mockup's headings (a style sheet has no letter spacing)."""
        font = label.font()
        font.setLetterSpacing(QFont.AbsoluteSpacing, pixels)
        label.setFont(font)

    def _glow(self, widget, radius):
        """A soft glow round `widget` in the theme's main colour (set_menu_theme colours it)."""
        glow = QGraphicsDropShadowEffect(widget)
        glow.setOffset(0, 0)
        glow.setBlurRadius(radius)
        widget.setGraphicsEffect(glow)
        self.glows.append(glow)

    @staticmethod
    def _page_title(text):
        """A page's heading, in Orbitron in the theme's colour."""
        title = QLabel(text.upper())
        title.setProperty('menu_role', 'page_title')
        MovePanel._space_letters(title, 2)
        return title

    @staticmethod
    def _heading(text, tip=''):
        label = QLabel(f'<small><b>{text}</b></small>')
        label.setProperty('menu_role', 'heading')
        if tip:
            label.setToolTip(tip)
        return label

    @staticmethod
    def _scrolling(widget, across=True, area=None):
        """`widget` in an area that scrolls down where the window is too short for it, and across (where
        `across`) where it is too narrow; `area`: that one."""
        area = area or QScrollArea()
        area.setWidget(widget)
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded if across else Qt.ScrollBarAlwaysOff)
        area.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }')
        area.viewport().setAutoFillBackground(False)
        return area

    def _add_page(self, key, label, tip, widget, scrolls=True, before=None):
        """A page named `label` in the list at the left, showing `widget` (in an area that scrolls where
        `scrolls`); placed before the page `before`, else after the others."""
        inner = self._scrolling(widget) if scrolls else widget
        page = QWidget()
        page.setObjectName('page')
        page.content = inner  # what wanted_width measures
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        page.title = self._page_title(label)
        column.addWidget(page.title)
        column.addWidget(inner, 1)
        button = QPushButton(label.replace('&', '&&'))  # one & alone is Qt's mark for a shortcut letter
        button.setCheckable(True)
        button.setProperty('menu_role', 'nav')
        button.setToolTip(tip)
        button.clicked.connect(lambda _checked=False, k=key: self.show_page(k))
        self.nav_group.addButton(button)
        keys = list(self.nav)
        at = keys.index(before) if before in keys else len(keys)
        self.nav_column.insertWidget(at, button)
        self.stack.addWidget(page)
        self.pages[key] = page
        self.nav = {k: self.nav[k] for k in keys[:at]} | {key: button} | {k: self.nav[k] for k in keys[at:]}

    def _add_side_page(self, key, label, tip):
        """A second entry in the page list for the Sections page, under it, showing its `key` side ('arena')."""
        button = QPushButton(label.replace('&', '&&'))  # one & alone is Qt's mark for a shortcut letter
        button.setCheckable(True)
        button.setProperty('menu_role', 'nav')
        button.setToolTip(tip)
        button.clicked.connect(lambda _checked=False, k=key: self.show_page(k))
        self.nav_group.addButton(button)
        keys = list(self.nav)
        at = keys.index('sections') + 1
        self.nav_column.insertWidget(at, button)
        self.pages[key] = self.pages['sections']
        self.nav = {k: self.nav[k] for k in keys[:at]} | {key: button} | {k: self.nav[k] for k in keys[at:]}

    def _show_side(self, side):
        """The Sections page's list with only `side`'s sections ('racing' or 'arena') and its title; a section of
        the other side picked: the side's first instead."""
        self.side = side
        if side != 'images':
            self.event_side = side
        for box in self.images_rows:
            box.setVisible(side == 'images')
        for kept, label in self.side_headings:
            label.setVisible(kept == side)
        for name, kept in self.section_sides.items():
            if side in self.shared_rows.get(name, ()):  # on both pages: its row under this page's heading
                kept, row = side, self.shared_rows[name][side]
                for column, widget in enumerate((self.boxes[name], self.names[name], self.badges[name])):
                    self.rows.layout().addWidget(widget, row, column)
            shown = kept == side and not self._free(name)
            self.boxes[name].setVisible(shown)
            self.names[name].setVisible(shown)
            self.badges[name].setVisible(shown and self.badges[name].text() not in ('', '-'))
        page = self.pages.get('sections')
        if page is not None:
            page.title.setText(SIDE_PAGES[side][1].upper())
            MovePanel._space_letters(page.title, 2)
        picked = self.picked_section() if self.details else None
        if self.details and (picked is None or not self._on_page(picked, side) or self._free(picked)):
            on_it = (
                name for name, kept in self.section_sides.items() if kept == side and not self._free(name)
            )
            first = next(on_it, None)
            if first is not None:
                self.show_section(first)
            elif side == 'images':
                self.details_stack.setCurrentWidget(self.no_images)

    def _free(self, name):
        """Whether `name` is an image section without a file: in no list."""
        return name in IMAGE_NAMES and not self.pictures.get(name, NO_PICTURE).file

    def _on_page(self, name, side):
        """Whether section `name` is in `side`'s list ('racing', 'arena' or 'images')."""
        return side in self.shared_rows.get(name, ()) or self.section_sides.get(name, 'racing') == side

    def show_page(self, key):
        """Open the page `key` ('sections' for Racing, 'arena' for Teams & Arena, 'look', 'layouts', 'screen',
        and the settings' pages)."""
        page = self.pages.get(key)
        if page is None:
            return
        self.asking = False  # the questions wait for the next time
        self._end_search()
        if self.simple:
            self.set_simple(
                False
            )  # a page asked for (Settings... in the icon's menu): only the full menu has it
        if key in ('sections', 'arena', 'images') and getattr(self, 'section_sides', None) is not None:
            self._show_side('racing' if key == 'sections' else key)
        if getattr(self, 'folded', False):
            self.set_folded(False)  # a page asked for (Settings... in the icon's menu): shown
        self.stack.setCurrentWidget(page)
        self.nav[key].setChecked(True)

    def current_page(self):
        """The open page's key ('arena' while the Sections page shows Teams & Arena)."""
        if self._searched_from is not None:
            return self._searched_from
        key = next(key for key, page in self.pages.items() if page is self.stack.currentWidget())
        return SIDE_PAGES[getattr(self, 'side', 'racing')][0] if key == 'sections' else key

    # The search above the page list (overlay.search).

    def _end_search(self):
        """No search any more; what shows next is the caller's."""
        self._searched_from = None
        if self.search.text():
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)

    def _searched(self, text):
        if not text.strip():
            if self._searched_from is not None:
                self.show_page(self._searched_from)
            return
        if self._searched_from is None:
            self._searched_from = self.current_page()
        self.found.show_found(matching(self.entries(), text))
        self.stack.setCurrentWidget(self.found)

    def _open_first(self):
        if self._searched_from is not None and self.found.entries:
            self.open_found(self.found.entries[0])

    def entries(self):
        """Everything the search looks through: the pages, the sections, each section's own options, and the other pages'.
        What every card has (Style, Border ...) once, on the card of the section picked."""
        found = []
        for key, button in self.nav.items():
            found.append(Entry(plain(button.text()), key, 'Page', plain(button.toolTip())))
        cards = {name: options_in(page) for name, page in self.details.items()}
        times = Counter(text for card in cards.values() for text, *_rest in card)
        for name, button in self.names.items():
            if self._free(name):
                continue
            key, page = SIDE_PAGES[self.section_sides.get(name, 'racing')]
            label = plain(button.text())
            found.append(Entry(label, key, f'{page}: a section', plain(button.toolTip()), name, button))
            for text, tip, _heading, widget in cards[name]:
                if times[text] < SHARED_OPTION or name == self.picked_section():
                    found.append(Entry(text, key, f'{page} › {label}', tip, name, widget))
        for key, page in self.pages.items():
            if key in ('sections', 'arena', 'images'):
                continue
            inner = page.content.widget() if isinstance(page.content, QScrollArea) else page.content
            title = plain(self.nav[key].text())
            for text, tip, heading, widget in options_in(inner):
                where = f'{title} › {heading.capitalize()}'.replace('Tsu ', 'TSU ') if heading else title
                found.append(Entry(text, key, where, tip, '', widget))
        return found

    def open_found(self, entry):
        """The page of an Entry found, its section picked, scrolled to it and framed for a moment."""
        self.show_page(entry.page)
        if entry.section:
            self._pick(entry.section)
        self.search.clearFocus()
        if entry.widget is not None:
            # Once the page is laid out: until then it does not scroll as far as it should.
            QTimer.singleShot(0, self, lambda: reveal(entry.widget, self.theme.accent))

    # The Sections page: the list with each section's Show tick, and the picked section's options.

    def _sections_page(self, sections, help_texts):
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(6)
        self.help_labels = []
        for line in help_texts:
            hint = QLabel(line)
            hint.setProperty('menu_role', 'muted')
            column.addWidget(hint)
            self.help_labels.append(hint)
        self.sections_body = body = QHBoxLayout()  # one above the other in a narrow window (_fold)
        body.setSpacing(20)
        listing = QVBoxLayout()
        listing.setSpacing(8)
        show = QHBoxLayout()
        show.setSpacing(4)
        show.addWidget(self._heading('Show', 'Tick to show the section'))
        for text, wanted, tip in (
            ('All', True, 'Show every section (one step for Undo)'),
            ('None', False, 'Hide every section (one step for Undo)'),
        ):
            button = QPushButton(text)
            button.setMinimumWidth(PANEL_WORD_BUTTON)
            button.setToolTip(tip)
            button.clicked.connect(lambda _checked=False, w=wanted: self._set_all(w))
            show.addWidget(button)
        show.addStretch()
        listing.addLayout(show)
        self.pictures = {}  # image section -> what it shows (core.pictures.Picture), as set_picture says
        self.images_rows = []
        for text, tip, signal in (
            (
                'Add image…',
                'Choose a PNG file: it is copied into the images folder and shown',
                self.image_wanted,
            ),
            (
                'Images folder…',
                'Open the folder with your images. A PNG file put there is in Show from folder… as you come back',
                self.images_folder_wanted,
            ),
            (
                'Delete images…',
                'Choose images to delete from your images folder: it shows which layouts use each',
                self.images_delete_wanted,
            ),
        ):
            button = QPushButton(text)
            button.setToolTip(tip)
            button.clicked.connect(lambda _checked=False, signal=signal: signal.emit())
            button.hide()
            listing.addWidget(button)
            self.images_rows.append(button)
        # The folder's files, also while the layout has no image: they were only in the File list of an image's card, so the first
        # one put into the folder by hand was nowhere to be seen (reported by the user on 2026-12-31).
        self.from_folder = Dropdown()
        self.from_folder.setSizeAdjustPolicy(
            QComboBox.AdjustToMinimumContentsLengthWithIcon
        )  # not a long name's
        self.from_folder.setMinimumContentsLength(len(SHOW_FROM_FOLDER))
        self.from_folder.setToolTip('Show one of the PNG files in your images folder in this layout')
        self.from_folder.activated.connect(self._show_from_folder)
        self.from_folder.hide()
        listing.insertWidget(listing.indexOf(self.images_rows[0]) + 1, self.from_folder)
        self.images_rows.append(self.from_folder)
        self._list_folder([])
        self.rows = QWidget()
        grid = QGridLayout(self.rows)
        grid.setContentsMargins(0, 0, PANEL_LIST_GAP, 0)  # counted in its width (fit_list)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(2)
        self.picks = QButtonGroup(self)
        self.details_stack = CardStack()
        row = 0
        self.section_sides = {}  # name -> 'racing' or 'arena' (the Teams & Arena page's: hud.ARENA_CATEGORIES)
        self.shared_rows = {}  # name -> {side: its row in the list}, for one on both pages (hud.ON_BOTH_PAGES)
        self.side_headings = []  # (side, its heading in the list)
        self.side = 'racing'  # the side the list shows (_show_side)
        self.event_side = 'racing'  # the last of Racing and Teams & Arena that it showed
        self.delta_against, self.forget_lap = {}, {}  # the two delta sections' cards
        self.titles, self.picture_cards = (
            {},
            {},
        )  # section -> its card's title; image section -> its PictureCard
        for heading, listed in panel_categories(sections):
            side = (
                'arena'
                if heading in ARENA_CATEGORIES
                else 'images'
                if heading == IMAGES_HEADING
                else 'racing'
            )
            if heading:
                label = self._heading(heading.upper())
                label.setContentsMargins(0, 4 if row else 0, 0, 0)
                grid.addWidget(label, row, 0, 1, 2)
                self.side_headings.append((side, label))
                row += 1
            for section in listed:
                self.section_sides[section.name] = side
                if section.name in ON_BOTH_PAGES:
                    self.shared_rows.setdefault(section.name, {})[side] = row
                box = QCheckBox()
                box.setProperty('menu_role', 'switch')
                box.setToolTip(f'Show {section.label.lower()}')
                box.setAccessibleName(f'Show {section.label}')
                box.toggled.connect(
                    lambda checked, name=section.name: self.wanted_changed.emit(name, checked)
                )
                # Clicked, it picks its section too, as its name does (asked for by the user on 2026-12-11); only a
                # click: All, None and the app setting it leave the section picked as it was.
                box.clicked.connect(lambda _checked=False, n=section.name: self._pick(n))
                self.boxes[section.name] = box
                name = QPushButton(section.label)
                name.setCheckable(True)
                name.setProperty('menu_role', 'row')
                name.setToolTip(section.tip or section.label)
                name.clicked.connect(lambda _checked=False, n=section.name: self._pick(n))
                self.picks.addButton(name)
                self.names[section.name] = name
                badge = QLabel()
                badge.setProperty('menu_role', 'group')
                # In the middle of its box, which is as wide as the widest letter (fit_list): at the left, a
                # narrower letter sat off centre (reported by the user on 2026-12-09).
                badge.setAlignment(Qt.AlignCenter)
                badge.setToolTip('Its group: sections in the same group move together')
                badge.hide()
                self.badges[section.name] = badge
                grid.addWidget(box, row, 0)
                grid.addWidget(name, row, 1)
                grid.addWidget(badge, row, 2)
                row += 1
                detail = self._detail(section)
                self.details[section.name] = detail
                self.details_stack.addWidget(detail)
            for name, under in ON_BOTH_PAGES.items():
                if heading == under and any(section.name == name for section in sections):
                    self.shared_rows.setdefault(name, {})[side] = row  # kept free for it (_show_side)
                    row += 1
        self.no_images = QLabel(NO_IMAGES)
        self.no_images.setProperty('menu_role', 'muted')
        self.no_images.setWordWrap(True)
        self.no_images.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.details_stack.addWidget(self.no_images)
        grid.setRowStretch(row, 1)
        grid.setColumnStretch(1, 1)
        self.rows_area = self._scrolling(self.rows, across=False)
        framed = QFrame()  # the list in a frame of its own, as in the mockup
        framed.setObjectName('section_list')
        framed.setFixedWidth(PANEL_LIST_WIDTH)  # at least; wider where its rows need it (fit_list)
        self.list_frame = framed
        inside_list = QVBoxLayout(framed)
        inside_list.setContentsMargins(6, 6, 2, 6)
        inside_list.addWidget(self.rows_area)
        listing.addWidget(framed, 1)
        body.addLayout(listing)
        self.card_frame = card = QFrame()
        # No height of their own beyond the least: they scroll on their own, and a page with rows that fold gets the
        # height it would like, so it scrolled too although they had room.
        for frame in (self.list_frame, card):
            frame.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Ignored)
            frame.setMinimumHeight(PANEL_SIDE_LEAST)
        card.setObjectName('section_card')
        inside = QVBoxLayout(card)
        inside.setContentsMargins(20, 18, 20, 18)
        # Across too, only where the screen is narrower than the widest card (wanted_width counts it).
        self.details_area = self._scrolling(self.details_stack, area=CardArea())
        inside.addWidget(self.details_area)  # a long tip: it scrolls
        body.addWidget(card, 1)
        column.addLayout(body, 1)
        column.addLayout(self._ungroups())
        return page

    def _status_parts_line(self):
        """Vehicle status's Shows line: a tick box for each of its parts (asked for by the user on 2026-12-09), at
        least one kept ticked."""
        row = FlowRow()
        row.setSpacing(10)
        for part, label in STATUS_PART_LABELS:
            box = readable_tick(QCheckBox(label))
            box.setChecked(True)
            box.setToolTip(f'Show {label.lower()} in Vehicle status')
            box.toggled.connect(lambda _checked, kept=part: self._status_part_toggled(kept))
            row.addWidget(box)
            self.status_parts[part] = box
        row.addStretch()
        return (
            'Shows',
            'What Vehicle status shows: health, tires, fuel and fuel to finish, as the race has them',
            row,
        )

    def _status_part_toggled(self, part):
        chosen = tuple(name for name, box in self.status_parts.items() if box.isChecked())
        if not chosen:  # the last one: Vehicle status shows something
            box = self.status_parts[part]
            box.blockSignals(True)
            box.setChecked(True)
            box.blockSignals(False)
            return
        self.status_parts_changed.emit(chosen)

    def set_status_parts(self, parts):
        """Tick what Vehicle status shows, saying nothing back."""
        for part, box in self.status_parts.items():
            box.blockSignals(True)
            box.setChecked(part in parts)
            box.blockSignals(False)

    def set_analogue_clock(self, on):
        """Tick Analogue on the Clock's card, saying nothing back."""
        box = getattr(self, 'analogue_clock', None)
        if box is not None and box.isChecked() != on:
            box.blockSignals(True)
            box.setChecked(on)
            box.blockSignals(False)

    def set_rev_colours(self, palette, own):
        """Show the Turbo dash's colours on Speed and pedals' card, saying nothing back."""
        box = getattr(self, 'rev_palette', None)
        if box is None:
            return
        self._rev_own = list(own)
        box.blockSignals(True)
        box.setCurrentIndex(max(box.findData(palette), 0))
        box.blockSignals(False)
        self._show_rev_own()

    def set_pit_layout(self, key):
        """Show the Pit stop's Turbo layout on its card, saying nothing back."""
        box = getattr(self, 'pit_layout', None)
        if box is not None:
            box.blockSignals(True)
            box.setCurrentIndex(max(box.findData(key), 0))
            box.blockSignals(False)

    def set_speedometer(self, key):
        """Show the speed's Turbo speedometer on its card, saying nothing back."""
        _show_data(getattr(self, 'speedometer', None), key)

    def set_delta_against(self, key):
        """Show the lap the delta compares with on its cards, saying nothing back."""
        for box in self.delta_against.values():
            _show_data(box, key)

    def set_delta_lap(self, time):
        """The `time` of the lap kept for that choice on this track, as text, on its button; '' none to forget."""
        for button in self.forget_lap.values():
            button.setText(f'Forget {time}' if time else FORGET_LAP)
            button.setEnabled(bool(time))

    def set_pitch_look(self, key):
        """Show the Pitch map's look on its card, saying nothing back."""
        _show_data(getattr(self, 'pitch_look', None), key)

    def set_picture(self, name, picture, label):
        """Show on its card, in the list and in the Simple menu what the image section `name` shows, saying nothing back; `label`:
        its name without a file."""
        if name not in self.picture_cards:
            return
        self.pictures[name] = picture
        title = picture_title(picture, label)
        short = title if len(title) <= IMAGE_LETTERS else f'{title[: IMAGE_LETTERS - 1]}…'
        self.picture_cards[name].show_picture(picture)
        self.titles[name].setText(title)
        self.names[name].setText(short.replace('&', '&&'))  # one & alone is Qt's mark for a shortcut letter
        self.names[name].setToolTip(title)
        self.simple_menu.labels[name] = short.replace('&', '&&')
        if self.side == 'images':
            self._show_side('images')

    def set_image_files(self, names):
        """The files in the images folder, for Show from folder… and the cards' lists."""
        for options in self.picture_cards.values():
            options.set_files(names)
        self._list_folder(names)

    def _list_folder(self, names):
        """Show from folder…: its own name, then the files; greyed out without any."""
        self.from_folder.clear()
        self.from_folder.addItem(SHOW_FROM_FOLDER, '')
        for name in names:
            self.from_folder.addItem(name, name)
        self.from_folder.setEnabled(bool(names))

    def _show_from_folder(self, index):
        name = self.from_folder.itemData(index)
        self.from_folder.setCurrentIndex(0)
        if name:
            self.image_file_wanted.emit(name)

    def set_crosshair(self, look):
        """Show the Crosshair's look on its card, saying nothing back."""
        card = getattr(self, 'crosshair_look', None)
        if card is not None:
            card.show_look(look)

    def set_can_move_crosshair(self, can):
        """Whether the Crosshair's moving mark works here (CrosshairLook.set_can_move)."""
        card = getattr(self, 'crosshair_look', None)
        if card is not None:
            card.set_can_move(can)

    def set_rockets_look(self, key):
        """Show the Rockets panel's look on its card, saying nothing back."""
        _show_data(getattr(self, 'rockets_look', None), key)

    def _teams_layout_line(self):
        self.teams_layout = Dropdown()
        self.teams_layout.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.teams_layout.setToolTip(TEAMS_LAYOUT_TIP)
        for name, stack in TEAMS_LAYOUTS:
            self.teams_layout.addItem(name, stack)
        self.teams_layout.currentIndexChanged.connect(
            lambda index: self.teams_laid.emit(self.teams_layout.itemData(index))
        )
        return 'Layout', TEAMS_LAYOUT_TIP, self.teams_layout

    def _pitch_direction_line(self):
        self.pitch_direction = Dropdown()
        self.pitch_direction.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.pitch_direction.setToolTip(PITCH_DIRECTION_TIP)
        for name, lying in (('Upright', False), ('Lying', True)):
            self.pitch_direction.addItem(name, lying)
        self.pitch_direction.currentIndexChanged.connect(
            lambda index: self.pitch_turned.emit(self.pitch_direction.itemData(index))
        )
        return 'Direction', PITCH_DIRECTION_TIP, self.pitch_direction

    def _delta_lines(self, name):
        box = self.delta_against[name] = Dropdown()
        box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        box.setToolTip(DELTA_AGAINST_TIP)
        for key, (label, tip, _word) in AGAINST.items():
            box.addItem(label, key)
            box.setItemData(box.count() - 1, tip, Qt.ToolTipRole)
        box.currentIndexChanged.connect(lambda index: self.delta_against_changed.emit(box.itemData(index)))
        forget = self.forget_lap[name] = QPushButton(FORGET_LAP)
        forget.setProperty('menu_role', 'ghost')
        forget.setToolTip(FORGET_LAP_TIP)
        forget.setEnabled(False)
        forget.clicked.connect(self.lap_forgotten)
        return [('Against', DELTA_AGAINST_TIP, box), ('Saved', FORGET_LAP_TIP, forget)]

    def _pitch_look_line(self):
        self.pitch_look = Dropdown()
        self.pitch_look.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.pitch_look.setToolTip(PITCH_LOOK_TIP)
        for key, (name, tip) in LOOKS.items():
            self.pitch_look.addItem(name, key)
            self.pitch_look.setItemData(self.pitch_look.count() - 1, tip, Qt.ToolTipRole)
        self.pitch_look.currentIndexChanged.connect(
            lambda index: self.pitch_look_changed.emit(self.pitch_look.itemData(index))
        )
        return 'Look', PITCH_LOOK_TIP, self.pitch_look

    def _rockets_look_line(self):
        self.rockets_look = Dropdown()
        self.rockets_look.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.rockets_look.setToolTip(ROCKETS_LOOK_TIP)
        for key, (name, tip) in ROCKETS_LOOKS.items():
            self.rockets_look.addItem(name, key)
            self.rockets_look.setItemData(self.rockets_look.count() - 1, tip, Qt.ToolTipRole)
        self.rockets_look.currentIndexChanged.connect(
            lambda index: self.rockets_look_changed.emit(self.rockets_look.itemData(index))
        )
        return 'Look', ROCKETS_LOOK_TIP, self.rockets_look

    def _speedometer_line(self):
        self.speedometer = Dropdown()
        self.speedometer.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.speedometer.setToolTip(SPEEDOMETER_TIP)
        for key, (name, _layout, tip) in SPEEDOMETERS.items():
            self.speedometer.addItem(name, key)
            self.speedometer.setItemData(self.speedometer.count() - 1, tip, Qt.ToolTipRole)
        self.speedometer.currentIndexChanged.connect(
            lambda index: self.speedometer_changed.emit(self.speedometer.itemData(index))
        )
        return 'Speedometer', SPEEDOMETER_TIP, self.speedometer

    def set_section_colours(self, name, colours):
        """Show a section's own Turbo colours on its card, saying nothing back."""
        box = self.section_colours.get(name)
        if box is not None:
            box.show_colours(colours)

    def _pit_layout_line(self):
        self.pit_layout = Dropdown()
        self.pit_layout.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.pit_layout.setToolTip(PIT_LAYOUT_TIP)
        for key, (name, _layout, tip) in PIT_LAYOUTS.items():
            self.pit_layout.addItem(name, key)
            self.pit_layout.setItemData(self.pit_layout.count() - 1, tip, Qt.ToolTipRole)
        self.pit_layout.currentIndexChanged.connect(
            lambda index: self.pit_layout_changed.emit(self.pit_layout.itemData(index))
        )
        return 'Turbo\nlayout', PIT_LAYOUT_TIP, self.pit_layout

    def _show_rev_own(self):
        """The player's own three colours: their rows only while Your own is chosen, the ones in use ringed."""
        self.rev_own_rows.setVisible(self.rev_palette.currentData() == OWN_PALETTE)
        for part, buttons in enumerate(self.rev_swatches):
            for button in buttons:
                button.chosen = button.color == self._rev_own[part]
                button.update()
        self.rev_palette.setItemIcon(self.rev_palette.findData(OWN_PALETTE), rev_icon(self._rev_own))

    def _rev_picked(self, part=None, colour=''):
        """A set picked, or one of the player's own three colours."""
        if part is not None:
            self._rev_own[part] = colour
        self._show_rev_own()
        self.rev_colours_changed.emit(self.rev_palette.currentData(), tuple(self._rev_own))

    def _rev_colours_line(self):
        """The colours of the Turbo style's speedometer, for Speed and pedals' card (the user, 2026-12-17)."""
        self.rev_palette = Dropdown()
        self.rev_palette.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.rev_palette.setToolTip(DIAL_COLOURS_TIP)
        self.rev_palette.setIconSize(QSize(*REV_ICON))
        for key, (name, three) in REV_PALETTES.items():
            self.rev_palette.addItem(rev_icon(three), name, key)
        self.rev_palette.addItem('Your own', OWN_PALETTE)
        self.rev_palette.currentIndexChanged.connect(lambda _index: self._rev_picked())
        self._rev_own = list(DEFAULT_REV_COLOURS)
        self.rev_own_rows, self.rev_swatches = swatch_rows(('First', 'Middle', 'Last'), self._rev_picked)
        both = QWidget()
        column = QVBoxLayout(both)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(self.rev_palette, 0, Qt.AlignLeft)
        column.addWidget(self.rev_own_rows)
        self._show_rev_own()
        return 'Dial colours', DIAL_COLOURS_TIP, both

    def _detail(self, section):
        """The options of `section`, shown beside the list while it is picked: its HUD style, group and
        place, its tint, and for text its place in the box, size, line spacing and font. Only those it
        has."""
        page = QWidget()
        form = QGridLayout(page)
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(12)
        title = QLabel(section.label)
        title.setProperty('menu_role', 'detail_title')
        self.titles[section.name] = title
        form.addWidget(title, 0, 0, 1, 2)
        if section.tip:
            about = QLabel(section.tip)
            about.setProperty('menu_role', 'muted')
            about.setWordWrap(True)
            form.addWidget(about, 1, 0, 1, 2)
        lines = []
        style = Dropdown()
        fill_styles(style, True)
        style.setToolTip('How this section looks: its own HUD style, or Global (Look > Global style)')
        style.currentIndexChanged.connect(
            lambda index, name=section.name, box=style: self.style_changed.emit(
                name, box.itemData(index) or None
            )
        )
        about_style = 'Its HUD style, or the global one: mix them as you like'
        if only_lettering(section):
            about_style = LETTERING_TIP
            style.setToolTip(LETTERING_TIP)
        if has_style(section):
            self.styles[section.name] = style
            lines.append(('Style', about_style, style))
        border = Dropdown()
        for text, value in BORDER_CHOICES:
            border.addItem(text, value)
        border.setToolTip(BORDER_TIP)
        # As wide as its longest word: the Group box's narrow width cut Global to "Glo" (reported by the user on
        # 2026-12-12).
        border.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        border.currentIndexChanged.connect(
            lambda index, name=section.name, box=border: self.border_changed.emit(name, box.itemData(index))
        )
        if has_border(section):
            self.borders[section.name] = border
            lines.append(('Border', BORDER_TIP, border))
        group = Dropdown()
        group.addItems(['-', *GROUPS])
        group.setToolTip('Sections in the same group move together')
        group.setFixedWidth(PANEL_COMBO_WIDTH)
        group.currentTextChanged.connect(
            lambda text, name=section.name: self.group_changed.emit(name, '' if text == '-' else text)
        )
        group.currentTextChanged.connect(lambda _text: self._update_ungroups())
        group.currentTextChanged.connect(lambda _text, name=section.name: self._show_badge(name))
        self.groups[section.name] = group
        lines.append(('Group', 'Sections in the same group move together', group))
        centre = QHBoxLayout()
        for text, tip, across, down in (
            ('↔', 'Centre across the screen', True, False),
            ('↕', 'Centre down the screen', False, True),
        ):
            button = QPushButton(text)
            button.setProperty('menu_role', 'symbol')
            button.setToolTip(tip)
            button.setFixedWidth(PANEL_SMALL_BUTTON)
            button.clicked.connect(
                lambda _checked=False, name=section.name, a=across, d=down: self.align_requested.emit(
                    name, a, d
                )
            )
            centre.addWidget(button)
        centre.addStretch()
        lines.append(('Centre', 'Centre the section across (↔) or down (↕) the screen', centre))
        # Its place and size typed (asked for by the user on 2026-12-09), as the label beside it counts them.
        self.places[section.name] = {}
        for key, text, tip in PLACE_BOXES:
            # As wide as X's (a minus), all four. Not a width measured here: the window's font and style come
            # later, and "px" was cut off (reported by the user on 2026-12-15).
            box = FittedSpinBox(room_for=PLACE_RANGE)
            box.setRange(*(PLACE_RANGE if key in ('x', 'y') else SIZE_RANGE))
            box.setSuffix(' px')
            box.setKeyboardTracking(False)  # the number typed, not each digit on the way
            box.setToolTip(tip)
            box.valueChanged.connect(
                lambda value, name=section.name, key=key: self.place_typed.emit(name, key, value)
            )
            self.places[section.name][key] = box
            lines.append((text, tip, box))
        if has_tint(section):
            tint = readable_tick(QCheckBox())
            tint.setToolTip(
                {
                    'map': 'The dark square behind the track map',
                    'compass': 'The dark disc behind the compass',
                    'radar': "The Cockpit radar's dark face",
                    'pedals': 'The panel behind the pedal graph',
                    'line': 'The panel behind the lap line',
                }.get(section.drawing, 'A light tint behind the text of this section while locked')
            )
            tint.toggled.connect(lambda checked, name=section.name: self.tint_changed.emit(name, checked))
            self.tints[section.name] = tint
            lines.append(
                ('Tint', 'A light tint behind the text while locked; on the track map, its dark square', tint)
            )
        # Its strength (asked for by the user on 2026-12-09: a slider, or a number typed): its own, or Global, the Look
        # page's slider. On every section since 2026-12-23: a flag's, a banner's or a drawing's box too.
        tip = TINT_STRENGTH_TIP if has_tint(section) else BOX_STRENGTH_TIP
        strength = TintStrength()
        strength.changed.connect(
            lambda value, name=section.name: self.tint_strength_changed.emit(name, value)
        )
        if has_box(section):
            self.tint_strengths[section.name] = strength
            lines.append(('Tint %', tip, strength))
        if text_can_centre(section):
            middle = readable_tick(QCheckBox())
            middle.setToolTip('Put the text in the middle of the box, not at its left')
            middle.toggled.connect(
                lambda checked, name=section.name: self.text_centred_changed.emit(name, checked)
            )
            self.centres[section.name] = middle
            lines.append(('Mid text', 'Put the text in the middle of the box, not at its left', middle))
        elif section.banner and section.end:
            # Its text is always in the middle, so it has the switch between a new leader's banner and
            # the winner's, to see both in move mode (asked for by the user on 2026-11-17). Only a preview: in a
            # race the banner turns to the winner's by itself (worded so on 2026-12-10, read as an option).
            winner = QPushButton('🏁')
            winner.setProperty('menu_role', 'symbol')
            winner.setCheckable(True)
            winner.setFixedWidth(PANEL_SMALL_BUTTON)
            winner.setToolTip(WINNER_PREVIEW_TIP)
            winner.toggled.connect(self.winner_preview_changed)
            self.winner_preview = winner
            # On two lines, as Turbo colours below: beside Tint % it made this card and the window wider.
            lines.append((WINNER_PREVIEW.replace(' ', '\n'), WINNER_PREVIEW_TIP, winner))
        if section.name == 'carstatus':
            lines.append(self._status_parts_line())
        if section.name == 'speed':
            lines.append(self._speedometer_line())
            lines.append(self._rev_colours_line())
        elif has_turbo_colours(section):
            own = SectionColours()
            own.changed.connect(
                lambda value, name=section.name: self.section_colours_changed.emit(name, value)
            )
            self.section_colours[section.name] = own
            # On two lines: on one it was the widest label by far, and made every card and the window wider.
            lines.append(('Turbo\ncolours', SECTION_COLOURS_TIP, own))
        if section.name == 'pitstop':
            lines.append(self._pit_layout_line())
        if section.name == 'teams':
            lines.append(self._teams_layout_line())
        if section.name in IMAGE_NAMES:
            options = PictureCard(self)
            options.changed.connect(
                lambda picture, name=section.name: self.picture_changed.emit(name, picture)
            )
            self.picture_cards[section.name] = options
            lines[:0] = options.lines
        if section.name == 'crosshair':
            self.crosshair_look = CrosshairLook(self)
            self.crosshair_look.changed.connect(self.crosshair_changed)
            lines[:0] = self.crosshair_look.lines  # first: they are what one comes for
        if section.name == 'rocketpanel':
            lines.append(self._rockets_look_line())
        if section.name in ('delta', 'deltabar'):
            lines[:0] = self._delta_lines(section.name)  # first: below, one had to scroll to find them
        if section.name == 'pitchmap':
            lines.append(self._pitch_look_line())
            lines.append(self._pitch_direction_line())
        if section.name == 'localtime':
            analogue = readable_tick(QCheckBox())
            analogue.setToolTip('The clock as a round face with hands, not digits')
            analogue.toggled.connect(self.analogue_clock_changed)
            self.analogue_clock = analogue
            lines.append(('Analogue', 'The clock as a round face with hands, not digits', analogue))
        if is_text_section(section):
            size = self._size_box(f'The text size of {section.label.lower()}: its own, or the global one')
            size.setMinimum(FONT_SIZES[0] - 1)
            size.setSpecialValueText('global')  # the lowest step: it follows the global size
            size.valueChanged.connect(
                lambda px, name=section.name: self.font_size_changed.emit(
                    name, 0 if px < FONT_SIZES[0] else px
                )
            )
            self.font_sizes[section.name] = size
            lines.append(
                (
                    'Size px',
                    'Its text size in pixels, or the global one; flags, tire rings and bars go with it',
                    size,
                )
            )
        if is_text_section(section) and len(section.samples[0]) > 1:
            spacing = (
                FittedSpinBox()
            )  # as wide as its widest number needs (asked for by the user on 2026-12-09)
            low, high, step = SPACINGS
            spacing.setRange(round(low * 100), round(high * 100))
            spacing.setSingleStep(round(step * 100))
            spacing.setValue(100)
            spacing.setKeyboardTracking(False)
            spacing.setToolTip(
                f'The room between the rows of {section.label.lower()}, in percent of the usual'
            )
            spacing.valueChanged.connect(lambda pct, name=section.name: self.spacing_changed.emit(name, pct))
            self.spacings[section.name] = spacing
            lines.append(('Lines %', 'The room between its rows, in percent of the usual', spacing))
        if is_text_section(section):
            family = Dropdown()
            # As wide as its longest name: at a fixed width a long one was cut off (reported by the user on
            # 2026-12-15).
            family.setSizeAdjustPolicy(QComboBox.AdjustToContents)
            family.setMinimumWidth(PANEL_FONT_LEAST)
            family.setToolTip(f'The font of {section.label.lower()}: its own, or the global one')
            fill_fonts(family, {}, None, True)
            family.currentIndexChanged.connect(
                lambda index, name=section.name, box=family: self.family_changed.emit(
                    name, family_of(box.itemData(index))
                )
            )
            self.families[section.name] = family
            lines.append(('Font', 'Its own font, or the global one (Look > Global font)', family))
        for row, (text, tip, control) in enumerate(lines, start=2):
            name = QLabel(text)  # as the mockup: in the muted colour, not a heading
            name.setProperty('menu_role', 'muted')
            name.setToolTip(tip)
            form.addWidget(name, row, 0)
            if isinstance(control, QLayout):
                form.addLayout(control, row, 1)
            else:
                form.addWidget(control, row, 1, Qt.AlignLeft)
        form.setColumnStretch(1, 1)
        form.setRowStretch(len(lines) + 2, 1)
        page.form, page.rows = (
            form,
            len(lines) + 2,
        )  # the next free row: options added later (add_card_options)
        return page

    def add_card_options(self, name, heading, block):
        """The settings' options of section `name` (`block`, under `heading`) on its card, below its own
        (asked for by the user on 2026-12-09: each section's options with it). False where it has no card."""
        page = self.details.get(name)
        if page is None or not hasattr(page, 'form'):
            return False
        form, row = page.form, page.rows
        form.setRowStretch(row, 0)
        form.addWidget(heading, row, 0, 1, 2)
        form.addWidget(block, row + 1, 0, 1, 2)
        page.rows = row + 2
        form.setRowStretch(page.rows, 1)
        heading.setText('Options')  # its section's name is the card's own title
        heading.show()
        block.show()
        return True

    def _cards_room(self):
        """How much wider than its area the widest card is (with the settings' options on some, the Standings'
        columns and the radar's cameras), its scroll bar beside it: what wanted_width adds to the Sections page,
        so the window opens wide enough for every card."""
        area = getattr(self, 'details_area', None)
        if area is None:
            return 0
        widest = max((page.sizeHint().width() for page in self.details.values()), default=0)
        scroll_bar = area.verticalScrollBar()
        scroll_bar.ensurePolished()  # in the theme's style sheet, also before the window is first shown
        return max(0, widest + scroll_bar.sizeHint().width() + 2 - area.sizeHint().width())

    def show_section(self, name):
        """Pick the section `name` on the Sections page: its name lit in the list, its options beside
        it. Also when it is clicked on the screen in move mode."""
        detail = self.details.get(name)
        if detail is None:
            return
        side = self.section_sides.get(name, 'racing')
        if self.simple:
            return  # its own list, for races or arena events, stays as picked
        if not self._on_page(
            name, self.side
        ):  # clicked on the screen: its own side of the list, and its entry lit where it shows
            self._show_side(side)
            if self.stack.currentWidget() is self.pages.get('sections'):
                self.nav[SIDE_PAGES[side][0]].setChecked(True)
        self.names[name].setChecked(True)
        self.details_stack.setCurrentWidget(detail)
        self.rows_area.ensureWidgetVisible(self.names[name])

    def set_side(self, side):
        """The Racing ('racing') or the Teams & Arena ('arena') list, for the kind of event now, as move mode opens."""
        if side == self.side or side not in self.section_sides.values():
            return
        self._show_side(side)
        if self.stack.currentWidget() is self.pages.get('sections'):
            self.nav[SIDE_PAGES[side][0]].setChecked(True)

    def _pick(self, name):
        """A section clicked in the list: picked here, and selected on the screen as a click there does (reported by the
        user on 2026-12-23: no frame round it, and the arrow keys nudged the one clicked on the screen before)."""
        self.show_section(name)
        self.section_picked.emit(name)

    def picked_section(self):
        """The section whose options show; None on the Images page without any."""
        current = self.details_stack.currentWidget()
        return next((name for name, detail in self.details.items() if detail is current), None)

    def _set_all(self, wanted):
        """All / None: every Show tick, and one request for the lot."""
        for name, box in self.boxes.items():
            box.blockSignals(True)
            box.setChecked(wanted and not self._free(name))
            box.blockSignals(False)
        self.all_wanted.emit(wanted)

    @staticmethod
    def _size_box(tip):
        """A text size in pixels (FONT_SIZES), as wide as its widest number or 'global' needs."""
        box = FittedSpinBox()
        box.setRange(*FONT_SIZES)
        box.setKeyboardTracking(False)  # the size typed, not each digit on the way
        box.setToolTip(tip)
        return box

    def _ungroups(self):
        """Below the list: a button per group that takes its sections out of it, and Ungroup all. They made the
        group's text one size and width before (Match); the user expected a letter to undo its group
        (2026-12-09), and a section's own text size is in its options."""
        self.ungroups = {}
        row = FlowRow()
        row.setSpacing(4)
        row.addWidget(QLabel('Ungroup:'))
        for name in GROUPS:
            button = QPushButton(name)
            button.setFixedWidth(PANEL_LETTER_BUTTON)
            button.setToolTip(f'Take the sections in group {name} out of it (one step for Undo)')
            button.clicked.connect(lambda _checked=False, group=name: self.ungroup_requested.emit(group))
            row.addWidget(button)
            self.ungroups[name] = button
        self.ungroup_all = QPushButton('Ungroup all')
        self.ungroup_all.setToolTip('Take every section out of its group (one step for Undo)')
        self.ungroup_all.clicked.connect(self.ungroup_all_requested)
        row.addWidget(self.ungroup_all)
        row.addStretch()
        # The sections selected on the screen with Ctrl+click (asked for by the user on 2026-12-11).
        self.selected_names = []
        chosen = FlowRow()
        chosen.setSpacing(4)
        self.selected_count = QLabel()
        self.selected_count.setToolTip(SELECTED_TIP)
        chosen.addWidget(self.selected_count)
        self.group_selected = QPushButton(GROUP_SELECTED)
        self.group_selected.setToolTip(
            'Put the sections selected in one group: the group one of them is in already, else a free letter'
            ' (Ctrl+G; one step for Undo)'
        )
        self.group_selected.clicked.connect(self.group_selected_requested)
        chosen.addWidget(self.group_selected)
        self.ungroup_selected = QPushButton(UNGROUP_SELECTED)
        self.ungroup_selected.setToolTip(
            'Take the sections selected out of their groups (Ctrl+Shift+G; one step for Undo)'
        )
        self.ungroup_selected.clicked.connect(self.ungroup_selected_requested)
        chosen.addWidget(self.ungroup_selected)
        chosen.addStretch()
        rows = QVBoxLayout()
        rows.setSpacing(4)
        rows.addLayout(row)
        rows.addLayout(chosen)
        self._update_ungroups()
        return rows

    def set_selected(self, names):
        """The sections selected on the screen now (Ctrl+click adds one), in the order picked."""
        self.selected_names = list(names)
        self._update_ungroups()

    def _group_of(self, name):
        combo = self.groups.get(name)
        return '' if combo is None or combo.currentText() == '-' else combo.currentText()

    # The Look page: what goes for every section; the settings window's Look tab joins it (adopt_settings).

    def _look_page(self):
        page = QWidget()
        page.setObjectName('look_page')
        page.setStyleSheet('#look_page { background: transparent; }')
        self.look_column = QVBoxLayout(page)
        self.look_column.setContentsMargins(2, 0, 2, 0)
        self.look_column.setSpacing(6)
        self.look_column.addWidget(self._heading('HUD STYLE'))
        looks = FlowRow()
        looks.addWidget(QLabel('Global style:'))
        self.global_style = Dropdown()
        fill_styles(self.global_style)
        self.global_style.setToolTip(
            "The HUD style of every section set to Global; a section's own Style (Sections page) wins over it"
        )
        self.global_style.currentIndexChanged.connect(
            lambda index: self.global_style_changed.emit(self.global_style.itemData(index))
        )
        looks.addWidget(self.global_style)
        self.all_global_style = QPushButton('All global')
        self.all_global_style.setToolTip('Every section in the global style (one step for Undo)')
        self.all_global_style.clicked.connect(self.all_global_style_requested)
        looks.addWidget(self.all_global_style)
        looks.addStretch()
        self.look_column.addLayout(looks)
        self.look_column.addWidget(self._heading('TEXT'))
        every = FlowRow()
        every.addWidget(QLabel('Global text size (px):'))
        self.global_size = self._size_box('The text size of every section set to global')
        self.global_size.valueChanged.connect(self.global_font_changed)
        every.addWidget(self.global_size)
        self.all_global_size = QPushButton('All global')
        self.all_global_size.setToolTip('Every text section follows the global text size (one step for Undo)')
        self.all_global_size.clicked.connect(self.all_global_requested)
        every.addWidget(self.all_global_size)
        every.addStretch()
        self.look_column.addLayout(every)
        self.all_sizes = (
            QVBoxLayout()
        )  # every section smaller or bigger, from the settings window (adopt_settings)
        self.look_column.addLayout(self.all_sizes)
        typeface = FlowRow()
        typeface.addWidget(QLabel('Global font:'))
        self.global_family = Dropdown()
        self.global_family.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.global_family.setToolTip(
            'The font of every section set to global; each of your layouts keeps it'
        )
        fill_fonts(self.global_family, {}, '')
        self.global_family.currentIndexChanged.connect(
            lambda index: self.global_family_changed.emit(self.global_family.itemData(index))
        )
        typeface.addWidget(self.global_family)
        self.all_global_family = QPushButton('All global')
        self.all_global_family.setToolTip('Every text section in the global font (one step for Undo)')
        self.all_global_family.clicked.connect(self.all_global_family_requested)
        typeface.addWidget(self.all_global_family)
        typeface.addStretch()
        self.look_column.addLayout(typeface)
        files = FlowRow()
        add_font = QPushButton('Add font...')
        add_font.setToolTip(
            'Choose a font file (.ttf, .otf): it is copied into the fonts folder and used at once'
        )
        add_font.clicked.connect(self.add_font_requested)
        files.addWidget(add_font)
        fonts_folder = QPushButton('Fonts folder...')
        fonts_folder.setToolTip(
            'Open the fonts folder, to add or delete font files. Fonts put there are in the font lists as you come back'
        )
        fonts_folder.clicked.connect(self.fonts_folder_requested)
        files.addWidget(fonts_folder)
        files.addStretch()
        self.look_column.addLayout(files)
        self.look_column.addStretch()
        return page

    def _colours_page(self):
        """The HUD styles' colours; the settings window's Colours tab joins them (adopt_settings)."""
        page = QWidget()
        page.setObjectName('colours_page')
        page.setStyleSheet('#colours_page { background: transparent; }')
        self.colours_column = QVBoxLayout(page)
        self.colours_column.setContentsMargins(2, 0, 2, 0)
        self.colours_column.setSpacing(6)
        self._style_colours_block()
        self.colours_column.addStretch()
        return page

    def _theme_page(self):
        """The window's colour themes, each a main neon colour and an accent (core.menu_themes)."""
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(2, 0, 2, 0)
        column.setSpacing(8)
        note = QLabel(THEME_NOTE)
        note.setProperty('menu_role', 'muted')
        note.setWordWrap(True)
        column.addWidget(note)
        grid = FlowGrid(3, spacing=8, below=8, fill=True)
        self.theme_buttons = {}
        group = QButtonGroup(self)
        for key, name, pair, _main, _accent in MENU_THEMES:
            colours = menu_palette(key)
            button = QPushButton(f'{name}\n{pair}')
            button.setCheckable(True)
            button.setProperty('menu_role', 'theme')
            button.setIcon(theme_dots(colours.main, colours.accent))
            button.setIconSize(QSize(31, 18))
            button.setToolTip(f'{name}: {pair}')
            button.clicked.connect(lambda _checked=False, k=key: self._pick_theme(k))
            group.addButton(button)
            self.theme_buttons[key] = button
            grid.addWidget(button)
        column.addLayout(grid)
        column.addStretch()
        return page

    def _pick_theme(self, key):
        self.set_menu_theme(key)
        self.menu_theme_changed.emit(key)

    def set_menu_theme(self, key):
        """Dress the window in the theme `key` (core.menu_themes), saying nothing back."""
        self.theme = menu_palette(key)
        self.setStyleSheet(menu_sheet(self.theme))
        for glow in self.glows:
            glow.setColor(QColor(*self.theme.main, 170))
        button = getattr(self, 'theme_buttons', {}).get(self.theme.key)
        if button is not None:
            button.setChecked(True)
        self.update()

    def adopt_settings(self, window):
        """Take the settings window's tabs in as pages (turbohud.overlay.settings_window): its Look and Colours tabs
        below this window's own of these pages, Section options right under Sections, the others in the list before
        Layouts; its Car classes and About
        below the list. The settings window itself is not shown; its signals stay its own."""
        window.embed()
        tabs = window.tabs
        while tabs.count():
            widget, name, tip = tabs.widget(0), tabs.tabText(0), tabs.tabToolTip(0)
            tabs.removeTab(0)
            take_on_theme(widget)
            column = {'Look': self.look_column, 'Colours': self.colours_column}.get(name)
            if column is not None:
                column.insertWidget(column.count() - 1, widget)
                widget.show()  # its tab widget hid it while another tab was open
                if name == 'Look':
                    self.all_sizes.addWidget(window.size_row)  # beside the global text size
                continue
            if name == 'Sections':  # each section's options on its card; a page only for what has no card
                moved = [
                    section
                    for section, (heading, block) in getattr(window, 'section_options', {}).items()
                    if self.add_card_options(section, heading, block)
                ]
                if len(moved) == len(getattr(window, 'section_options', {})):
                    widget.deleteLater()
                    continue
            key, label = ('options', 'Section options') if name == 'Sections' else (name.lower(), name)
            # Section options right under Sections (asked for by the user on 2026-12-09), the others before Layouts.
            self._add_page(key, label, tip, widget, before='look' if key == 'options' else 'layouts')
            self.nav[key].setProperty('menu_role', 'nav')
        for text, tip, action in (
            ('Car classes', 'Every car class a clan tag can name, in its colour', window.open_class_sheet),
            ('About', "TurboHUD's name and version", window.about_requested.emit),
        ):
            button = QPushButton(text)
            button.setProperty('menu_role', 'nav')
            button.setToolTip(tip)
            button.clicked.connect(lambda _checked=False, act=action: act())
            self.extra.addWidget(button)
        self.set_menu_theme(self.theme.key)  # the new pages in it
        self.fit_height(None)

    # The bar at the bottom.

    def _bottom_bar(self, sections):
        """The bar along the foot, as in the mockup: Undo and Redo, Save, Relearn map, then Quit TurboHUD in the
        accent and Lock HUD lit in the theme's colour; the corner grip at the right."""
        bar = QFrame()
        bar.setObjectName('bottom_bar')
        bar.setFixedHeight(PANEL_BAR_HEIGHT[1])
        self.foot_row = row = QHBoxLayout(bar)
        row.setContentsMargins(20, 0, 4, 0)
        row.setSpacing(8)
        self.undo = QPushButton('Undo')
        self.undo.setProperty('menu_role', 'ghost')
        self.undo.setToolTip('Go back one change to the layout, as often as there are changes')
        self.undo.setEnabled(False)
        self.undo.clicked.connect(self.undo_requested)
        row.addWidget(self.undo)
        self.redo = QPushButton('Redo')
        self.redo.setProperty('menu_role', 'ghost')
        self.redo.setToolTip('Go forward again to the change Undo went back from')
        self.redo.setEnabled(False)
        self.redo.clicked.connect(self.redo_requested)
        row.addWidget(self.redo)
        self.save = QPushButton('Save')
        self.save.setProperty('menu_role', 'ghost')
        self.save.setToolTip('Keep the HUD as it is now in the layout in use, also with Ctrl+S')
        self.save.setEnabled(False)
        self.save.clicked.connect(self.save_requested)
        row.addWidget(self.save)
        self.relearn = None  # only with a track map
        if any(section.drawing == 'map' for section in sections):
            self.relearn = QPushButton('Relearn map')
            self.relearn.setProperty('menu_role', 'ghost')
            self.relearn.setToolTip(
                'Forget the map of the track or arena you are in (also the saved one);\n'
                'it is drawn again as the cars drive'
            )
            self.relearn.setEnabled(False)
            self.relearn.clicked.connect(self.relearn_requested)
            row.addWidget(self.relearn)
        row.addStretch()
        quit_ = QPushButton('Quit TurboHUD')
        quit_.setProperty('menu_role', 'quit')
        quit_.clicked.connect(self.quit_requested)
        row.addWidget(quit_)
        lock = QPushButton('Lock HUD')
        lock.setProperty('menu_role', 'primary')
        lock.setToolTip('End move mode: the HUD stays as it is now')
        lock.clicked.connect(self.lock_requested)
        self._glow(lock, 16)
        row.addWidget(lock)
        # Its corner, to make the window larger or smaller (reported by the user on 2026-12-08: a page cut off).
        self.grip = QSizeGrip(self)
        self.grip.setToolTip('Drag to make the window larger or smaller')
        self.grip.installEventFilter(self)
        row.addWidget(self.grip, 0, Qt.AlignBottom | Qt.AlignRight)
        return bar

    def fit_list(self):
        """Make the Sections page's list wide enough for its rows: a switch, the longest name and room for a
        group's letter (kept even where no section is in a group yet), beside its scroll
        bar; never narrower than PANEL_LIST_WIDTH. Measured in the window's fonts, which differ by system
        (reported by the user on 2026-12-09: on Windows the letter was cut off by the scroll bar)."""
        badge = next(iter(self.badges.values()), None)
        if badge is None:
            return
        letter = badge.text()
        badge.setText('W')  # the widest letter
        badge.ensurePolished()
        grid = self.rows.layout()
        grid.setColumnMinimumWidth(2, badge.sizeHint().width())
        badge.setText(letter)
        # Both pages' names, Racing's and Teams & Arena's: the layout counts only those shown now.
        for name in self.names.values():
            name.ensurePolished()
        grid.setColumnMinimumWidth(1, max(name.sizeHint().width() for name in self.names.values()))
        rows = self.rows.minimumSizeHint().width()
        if all(shown.isHidden() for shown in self.badges.values()):
            # the gap before the letters: the grid leaves it out while none shows
            rows += grid.horizontalSpacing()
        area = self.rows_area
        frame, inside = self.list_frame.contentsMargins(), self.list_frame.layout().contentsMargins()
        around = frame.left() + frame.right() + inside.left() + inside.right() + 2 * area.frameWidth()
        area.verticalScrollBar().ensurePolished()  # its width in the theme's style sheet, also before it shows
        needed = rows + area.verticalScrollBar().sizeHint().width() + around
        self._list_needs = max(PANEL_LIST_WIDTH, needed)
        self._list_width()

    def wanted_width(self):
        """As wide as the widest page needs, beside the page list, or as the window's own rows need."""
        widest = 0
        for part in (self.details_area, self.card_frame):
            part.updateGeometry()  # what holds it forgets its old measure, as _cards_room takes the new one
        for key, page in self.pages.items():
            area = page.content
            inner = area.widget() if isinstance(area, QScrollArea) else area
            # Measured afresh: before the window is first shown Qt keeps a layout's old measure of a child resized
            # since (the Sections list, fitted by fit_list), and the window opened a few pixels narrower.
            for layout in inner.findChildren(QLayout):
                layout.invalidate()
            wanted = inner.sizeHint().width()
            # The Sections page's list and card scroll on their own: its widest card whole instead.
            if key == 'sections':
                wanted += self._cards_room() + area.verticalScrollBar().sizeHint().width()
            else:
                wanted += PANEL_PAGE_ROOM
            self._page_needs[key] = wanted
            widest = max(widest, wanted)
        margins = self.layout().contentsMargins()
        around = (
            PANEL_NAV_WIDTH + PANEL_PAGE_MARGINS[0] + PANEL_PAGE_MARGINS[2] + margins.left() + margins.right()
        )
        return max(self._bars_width(True), widest + around)

    def _bars_width(self, hint):
        """What the title bar (with its `hint`, or without) and the bottom bar need."""
        note = self.mode_hint[0]
        bars = self.title_row.minimumSize().width(), self.foot_row.minimumSize().width()
        room = note.sizeHint().width() + self.title_row.spacing()
        title = bars[0] + (0 if note.isHidden() else -room) + (room if hint else 0)
        return max(title, bars[1]) + 2  # inside its edge

    def least_width(self):
        """As narrow as it goes with nothing cut off: each page folded (_fold), the title bar without its hint."""
        widest = 0
        for page in self.pages.values():
            area = page.content
            inner = area.widget() if isinstance(area, QScrollArea) else area
            for layout in inner.findChildren(QLayout):
                layout.invalidate()
            widest = max(widest, inner.minimumSizeHint().width() + PANEL_PAGE_ROOM)
        frame = self.card_frame.layout().contentsMargins()
        card = max((page.minimumSizeHint().width() for page in self.details.values()), default=0)
        card += frame.left() + frame.right() + self.details_area.verticalScrollBar().sizeHint().width() + 4
        around = PANEL_NAV_WIDTH + PANEL_PAGE_MARGINS[0] + PANEL_PAGE_MARGINS[2] + 2
        return max(PANEL_LEAST_WIDTH, self._bars_width(False), max(widest, card + PANEL_PAGE_ROOM) + around)

    def _fold(self, folded=None):
        """Its pages as wide as the window, or folded in a narrow one: what stands side by side goes under each other
        (asked for by the user on 2026-12-24). Rows of buttons fold by themselves (overlay.flow); this is for the
        Sections page's list and options and the Layouts page's tables. `folded`: all of it or none, to measure."""
        room = self.width() - PANEL_NAV_WIDTH - PANEL_PAGE_MARGINS[0] - PANEL_PAGE_MARGINS[2] - 2
        sections = room < self._page_needs.get('sections', 0) if folded is None else folded
        layouts = room < self._page_needs.get('layouts', 0) if folded is None else folded
        hint = self.width() >= self._bars_width(True) if folded is None else not folded
        self.mode_hint[0].setVisible(hint)
        self.layouts.set_narrow(layouts)
        if sections != self._sections_folded:
            self._sections_folded = sections
            self.sections_body.setDirection(QBoxLayout.TopToBottom if sections else QBoxLayout.LeftToRight)
            for label in self.help_labels:
                label.setWordWrap(sections)
            self.list_frame.setMinimumHeight(PANEL_LIST_FOLDED if sections else PANEL_SIDE_LEAST)
            self.list_frame.setMaximumHeight(PANEL_LIST_FOLDED if sections else 16777215)
            self.card_frame.setMinimumHeight(PANEL_CARD_LEAST if sections else PANEL_SIDE_LEAST)
            self._list_width()

    def _list_width(self):
        """The list as wide as its rows need beside the options, or as the page above them."""
        self.list_frame.setMinimumWidth(self._list_needs)
        self.list_frame.setMaximumWidth(16777215 if self._sections_folded else self._list_needs)

    def fit_height(self, available, available_width=None):
        """Make the window PANEL_HEIGHT tall and as wide as its widest page, or less where the screen is
        smaller (`available`, `available_width`: its usable height and width; None: no limit), never under
        PANEL_LEAST_HEIGHT; its pages scroll where they do not fit. A size dragged by hand (its corner grip) is
        kept, only made smaller where the screen is. By hand it goes down to least_width, its pages folded (the user,
        2026-12-24; before, never narrower than it opens)."""
        self._room = (available, available_width)
        self._gripping = False  # TurboHUD sizes it now; the grip's drag is over
        if self.folded:  # its two bars alone, as wide as when open
            width = self._open_width
            if available_width is not None:
                width = min(width, available_width - 2 * PANEL_SCREEN_ROOM)
            self.setMinimumSize(width, PANEL_FOLDED_HEIGHT)
            self.setMaximumSize(16777215, PANEL_FOLDED_HEIGHT)
            self._fitting = True
            self.resize(width, PANEL_FOLDED_HEIGHT)
            self._fitting = False
            return
        if self.simple or self.asking:
            if self.asking:
                width, height = self.setup.wanted_size()
                width, height = width + 2, height + PANEL_BAR_HEIGHT[0] + 2
            else:
                width, height = self.simple_menu.wanted_size()
                width = max(width + 2, self._bars_width(False))
                height += sum(PANEL_BAR_HEIGHT) + 2
                if self.touring:
                    height += self.tour.sizeHint().height()
            if available is not None:
                height = min(height, available - 2 * PANEL_SCREEN_ROOM)
            if available_width is not None:
                width = min(width, available_width - 2 * PANEL_SCREEN_ROOM)
            self.mode_hint[0].setVisible(not self.asking and width >= self._bars_width(True))
            self.setMinimumSize(width, PANEL_LEAST_HEIGHT)
            self.setMaximumSize(16777215, 16777215)
            self._fitting = True
            self.resize(width, max(height, PANEL_LEAST_HEIGHT))
            self._fitting = False
            return
        self.fit_list()
        self._fold(False)
        wanted = self.wanted_width()
        self._fold(True)
        least = min(self.least_width(), wanted)
        if self.sized_by_hand is not None:
            width, height = self.sized_by_hand
        else:
            width, height = wanted, PANEL_HEIGHT
        width = max(width, least)
        if available is not None:
            height = min(height, available - 2 * PANEL_SCREEN_ROOM)
        if available_width is not None:
            least = min(least, max(available_width - 2 * PANEL_SCREEN_ROOM, PANEL_LEAST_WIDTH))
            width = min(width, available_width - 2 * PANEL_SCREEN_ROOM)
        width = max(width, least)
        self.setMinimumSize(least, PANEL_LEAST_HEIGHT)
        self.setMaximumSize(16777215, 16777215)
        self._fitting = True
        self.resize(width, max(height, PANEL_LEAST_HEIGHT))
        self._fitting = False
        self._fold()  # as this width has room for

    def showEvent(self, event):
        super().showEvent(event)
        # Fitted again once shown: the settings' pages (adopt_settings) take the window's fonts only then,
        # and were measured in the system's (seen on 2026-12-09: Section options cut off at its right).
        QTimer.singleShot(0, lambda: QTimer.singleShot(0, lambda: self.fit_height(*self._room)))

    def eventFilter(self, watched, event):
        # The player takes its corner grip: the sizes from now until TurboHUD fits it again (fit_height) or the
        # window is clicked elsewhere are theirs (resizeEvent). Not only until the grip is let go: on Windows the
        # system drags it, and its last sizes can come after the release (reported by the user on 2026-12-09: the
        # height they gave it was not kept).
        if watched is getattr(self, 'grip', None) and event.type() == QEvent.MouseButtonPress:
            self._gripping = True
        if (
            watched is getattr(self, 'search', None)
            and event.type() == QEvent.KeyPress
            and event.key() == Qt.Key_Escape
        ):
            self.search.clear()
            return True
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._fitting and not self.folded and not self.simple and not self.asking:
            self._fold()
        # Kept only when dragged by its grip, or on the Mac by any edge (the user, 2026-12-24: not remembered): a size the system gives it is not the player's (seen by the user on
        # 2026-12-09: Windows made it taller once shown, and it kept that height).
        if self._fitting or self.folded or self.simple or self.asking or not self.isVisible():
            return
        if self._gripping or self._edge_dragged():
            self.sized_by_hand = (self.width(), self.height())
            self._keep_size.start()

    def rows_scroll(self):
        """Whether the list of sections scrolls (the window is too short for it all)."""
        return self.rows.sizeHint().height() > self.rows_area.viewport().height()

    def set_wanted(self, name, wanted):
        """Show whether a section shows, saying nothing back."""
        self.simple_menu.set_wanted(name, wanted)
        box = self.boxes.get(name)
        if box is not None and box.isChecked() != wanted:
            box.blockSignals(True)
            box.setChecked(wanted)
            box.blockSignals(False)

    def set_group(self, name, group):
        combo = self.groups.get(name)
        text = group or '-'
        if combo is not None and combo.currentText() != text:
            combo.blockSignals(True)
            combo.setCurrentText(text)
            combo.blockSignals(False)
            self._update_ungroups()
            self._show_badge(name)

    def _show_badge(self, name):
        """The group's letter beside the section's name in the list, as in the mockup; none outside a group."""
        group = self.groups[name].currentText()
        self.badges[name].setText(group)
        self.badges[name].setVisible(group != '-' and self._on_page(name, self.side))

    def _update_ungroups(self):
        """A group's button works while a section is in it; Ungroup all while any is in one."""
        if not hasattr(self, 'group_selected'):  # the options are made before the buttons below them
            return
        used = {combo.currentText() for combo in self.groups.values()}
        for group, button in self.ungroups.items():
            button.setEnabled(group in used)
        self.ungroup_all.setEnabled(any(combo.currentText() != '-' for combo in self.groups.values()))
        names = self.selected_names
        self.selected_count.setText(f'Selected: {len(names)}')
        groups = {name: self._group_of(name) for name in self.groups}
        joined = joined_group(names, groups, GROUPS)
        # Grouping changes something: two sections or more, a letter for them, and not all in it already.
        self.group_selected.setEnabled(
            len(names) > 1 and joined is not None and any(groups.get(name) != joined for name in names)
        )
        self.ungroup_selected.setEnabled(any(groups.get(name) for name in names))

    def set_tint(self, name, tint):
        box = self.tints.get(name)
        if box is not None and box.isChecked() != tint:
            box.blockSignals(True)
            box.setChecked(tint)
            box.blockSignals(False)

    def show_places(self, places, typed=False):
        """Show each section's place and size ({name: (x, y, width, height)} as place_numbers counts them) in its
        X, Y, W and H boxes, saying nothing back; not in a box being typed in, but for `typed`: what a number just
        typed made of it (a size kept within the screen, 2026-12-12), shown in the box it was typed in too."""
        for name, numbers in places.items():
            for key, value in zip('xywh', numbers):
                box = self.places.get(name, {}).get(key)
                if box is None or (box.hasFocus() and not typed) or box.value() == value:
                    continue
                box.blockSignals(True)
                box.setValue(value)
                box.blockSignals(False)
            if name == 'teams':
                _show_data(getattr(self, 'teams_layout', None), stacked(numbers[2], numbers[3]))
            if name == 'pitchmap':  # its box says which way the pitch lies
                _show_data(getattr(self, 'pitch_direction', None), numbers[2] > numbers[3])

    def set_tint_strength(self, name, strength):
        """Show a section's own tint strength (None: global), saying nothing back."""
        box = self.tint_strengths.get(name)
        if box is not None:
            box.show_strength(strength)

    def set_text_centred(self, name, centred):
        box = self.centres.get(name)
        if box is not None and box.isChecked() != centred:
            box.blockSignals(True)
            box.setChecked(centred)
            box.blockSignals(False)

    def set_font_size(self, name, font):
        """Show a section's own text size (None: global), saying nothing back."""
        box = self.font_sizes.get(name)
        value = FONT_SIZES[0] - 1 if font is None else font
        if box is not None and box.value() != value:
            box.blockSignals(True)
            box.setValue(value)
            box.blockSignals(False)

    def set_spacing(self, name, spacing):
        """Show a section's line spacing (a share of the usual), saying nothing back."""
        box = self.spacings.get(name)
        if box is not None and box.value() != round(spacing * 100):
            box.blockSignals(True)
            box.setValue(round(spacing * 100))
            box.blockSignals(False)

    def set_global_font(self, font):
        """Show the global text size, saying nothing back."""
        if self.global_size.value() != font:
            self.global_size.blockSignals(True)
            self.global_size.setValue(font)
            self.global_size.blockSignals(False)

    def set_fonts(self, families, chosen):
        """Offer `families` ({family: file name}) in every font list, `chosen` the global font ('' the
        system's), saying nothing back; each section keeps the font it shows."""
        self._fonts = (dict(families), chosen)
        fill_fonts(self.global_family, families, chosen)
        for box in self.families.values():
            fill_fonts(box, families, family_of(box.currentData()), True)

    def set_family(self, name, family):
        """Show a section's own font (None: the global one), saying nothing back."""
        box = self.families.get(name)
        if box is not None and family_of(box.currentData()) != family:
            fill_fonts(box, self._fonts[0], family, True)

    def set_border(self, name, border):
        """Show a section's own border (True, False; None: the global one), saying nothing back."""
        box = self.borders.get(name)
        if box is None:
            return
        index = next(i for i, (_text, value) in enumerate(BORDER_CHOICES) if value is border)
        if box.currentIndex() != index:
            box.blockSignals(True)
            box.setCurrentIndex(index)
            box.blockSignals(False)

    def set_style(self, name, style):
        """Show a section's own HUD style (None: the global one), saying nothing back."""
        _show_data(self.styles.get(name), style or '')

    def set_global_style(self, style):
        """Show the global HUD style, saying nothing back; the style colours show that style's where it has them."""
        _show_data(self.global_style, style)
        self.simple_menu.set_look(style)
        if style in COLOURED_STYLES:
            _show_data(self.colours_of, style)
            self._show_style_colours()

    # The HUD styles' colours (asked for by the user on 2026-12-10): for the style picked in "Colours of" (the global
    # one at first), a ready-made palette or one's own mix of an accent and a panel colour from the swatches.

    def _style_colours_block(self):
        self.style_colours = {}  # style name -> (accent, panel), as the app has them (set_style_colours)
        self.colours_column.addWidget(self._heading('STYLE COLOURS'))
        row = FlowRow()
        row.addWidget(QLabel('Colours of:'))
        self.colours_of = Dropdown()
        for name in COLOURED_STYLES:
            self.colours_of.addItem(STYLES[name].label, name)
        self.colours_of.setToolTip(
            'The HUD style whose colours you choose here; every section in that style is drawn in them'
        )
        self.colours_of.currentIndexChanged.connect(lambda _index: self._show_style_colours())
        row.addWidget(self.colours_of)
        row.addWidget(QLabel('Palette:'))
        self.palette_choice = Dropdown()
        self.palette_choice.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.palette_choice.setToolTip(
            'Ready-made colours for this style: motorsport ones, then neon ones as the window\'s themes. The'
            " fastest lap's purple, gaining green, losing red and the flags stay in every palette"
        )
        self.palette_choice.currentIndexChanged.connect(self._palette_picked)
        row.addWidget(self.palette_choice)
        self.reset_style_colours = QPushButton('Reset')
        self.reset_style_colours.setToolTip("This style's own colours again (As made)")
        self.reset_style_colours.clicked.connect(lambda: self._pick_style_colours('', ''))
        row.addWidget(self.reset_style_colours)
        row.addStretch()
        self.colours_column.addLayout(row)
        self.colour_swatches = {}
        for part, label, swatch_colours, tip in (
            ('accent', 'Accent:', ACCENT_SWATCHES, "The style's strips, blocks, rails and lines"),
            ('panel', 'Panel:', PANEL_SWATCHES, 'The dark panel behind the sections'),
        ):
            line = FlowRow()
            name = QLabel(label)
            name.setToolTip(tip)
            line.addWidget(name)
            buttons = []
            for colour in swatch_colours:
                button = Swatch(colour)
                button.clicked.connect(
                    lambda _checked=False, part=part, colour=colour: self._swatch_picked(part, colour)
                )
                line.addWidget(button)
                buttons.append(button)
            line.addStretch()
            self.colours_column.addLayout(line)
            self.colour_swatches[part] = (name, buttons)
        self._show_style_colours()

    def set_style_colours(self, colours):
        """Show the styles' colours `colours` ({style: (accent, panel)}), saying nothing back."""
        self.style_colours = dict(colours)
        self._show_style_colours()

    def _colours_style(self):
        return self.colours_of.currentData() or COLOURED_STYLES[0]

    def _show_style_colours(self):
        """The palette list, the swatches' rings and the panel row as the style picked has them."""
        style = self._colours_style()
        own = STYLES[style]
        accent, panel = self.style_colours.get(style, ('', ''))
        chosen = palette_of(style, self.style_colours)
        self.palette_choice.blockSignals(True)
        self.palette_choice.clear()
        parted = False
        for palette in PALETTES:
            if palette.neon and not parted:  # the neon ones after a line
                self.palette_choice.insertSeparator(self.palette_choice.count())
                parted = True
            shown_accent = palette.accent or own.accent
            shown_panel = palette.panel or (
                '#{:02x}{:02x}{:02x}'.format(*own.panel[:3]) if own.panel else '#000000'
            )
            if style == 'minimal':
                shown_panel = '#000000'
            icon = theme_dots(_rgb_of(shown_panel), _rgb_of(shown_accent))
            self.palette_choice.addItem(QIcon(icon), palette.label, palette.key)
        if not chosen:
            self.palette_choice.addItem('Your own mix', '')
        self.palette_choice.setCurrentIndex(max(self.palette_choice.findData(chosen), 0))
        self.palette_choice.blockSignals(False)
        for part, (label, buttons) in self.colour_swatches.items():
            current = accent if part == 'accent' else panel
            usable = part == 'accent' or bool(own.panel)  # Minimal has no panel
            label.setEnabled(usable)
            for button in buttons:
                button.setEnabled(usable)
                button.chosen = usable and button.color == current
                button.update()
        self.reset_style_colours.setEnabled(bool(accent or panel))

    def _palette_picked(self, index):
        palette = PALETTE_KEYS.get(self.palette_choice.itemData(index))
        if palette is not None:
            self._pick_style_colours(palette.accent, palette.panel)

    def _swatch_picked(self, part, colour):
        accent, panel = self.style_colours.get(self._colours_style(), ('', ''))
        if part == 'accent':
            accent = colour
        else:
            panel = colour
        self._pick_style_colours(accent, panel)

    def _pick_style_colours(self, accent, panel):
        style = self._colours_style()
        if style == 'minimal':
            panel = ''
        self.style_colours = {**self.style_colours, style: (accent, panel)}
        self._show_style_colours()
        self.style_colour_changed.emit(style, accent, panel)

    def set_global_family(self, family):
        """Show the global font, saying nothing back."""
        if self.global_family.currentData() != family:
            self._fonts = (self._fonts[0], family)
            fill_fonts(self.global_family, self._fonts[0], family)

    def set_presets_saved(self, numbers):
        self.layouts.set_presets_saved(numbers)

    def set_preset_choices(self, names, auto_presets, keys, cameras=None):
        """Show the presets' names, keys and Load by itself's choices (set elsewhere: Delete, Undo), saying nothing
        back."""
        self.layouts.set_preset_names(names)
        self.layouts.set_auto_presets(auto_presets)
        self.layouts.set_preset_keys(keys)
        self.layouts.set_preset_cameras(cameras or {})

    def set_event(self, mode):
        """The kind of event one is in (race.event_mode), None for none: the Layouts page says so."""
        self.layouts.set_event(mode)

    def show_preset_status(self, text, done=True):
        """What was just done to a preset, below the presets on the Layouts page."""
        self.layouts.show_status(text, done)

    def open_layouts(self):
        """The Layouts page."""
        self.show_page('layouts')

    def set_current_preset(self, text, number=None, changed=False):
        """Show which preset is in use (settings.preset_shown), in the bar and on the Layouts page; Save works while it
        is `changed`."""
        self.save.setEnabled(changed)
        self.current_preset.ensurePolished()
        edges, own = self.nav_side.contentsMargins(), self.current_preset.contentsMargins().left()
        room = PANEL_NAV_WIDTH - edges.left() - edges.right() - own - 2  # a pixel a side to spare
        self.current_preset.setText(in_lines(text, self.current_preset.fontMetrics(), room))
        self.layouts.set_current_preset(text, number)

    def set_undo_available(self, available):
        self.undo.setEnabled(available)

    def set_redo_available(self, available):
        self.redo.setEnabled(available)

    def set_designing(self, designing, size=None, scale=1.0, source=''):
        """The design screen on or off; while on, the title bar's badge says so and names the size designed for
        (`size` (width, height), chosen in Design for), its tooltip the scale it is shown at (asked for by the
        user on 2026-12-11)."""
        self.layouts.set_designing(designing)
        note, hint = self.mode_hint
        if designing and size is not None:
            self.mode_badge.setText(design_badge(size))
            self.mode_badge.setToolTip(design_tip(size, scale, source))
            note.setText(DESIGN_HINT)
        else:
            self.mode_badge.setText(MOVE_BADGE)
            self.mode_badge.setToolTip('')
            note.setText(hint)
        if not self.folded and not self.simple:
            self._fold()  # the badge is longer or shorter: room for the hint or not

    def set_own_screen(self, size):
        self.layouts.set_own_screen(size)

    def set_screens(self, screens):
        self.layouts.set_screens(screens)

    def set_current_screen(self, index):
        self.layouts.set_current_screen(index)

    def set_relearn_available(self, available):
        """Relearn map works only while a track is known (in a race)."""
        if self.relearn is not None:
            self.relearn.setEnabled(available)

    def mousePressEvent(self, event):
        self._gripping = False  # clicked elsewhere than its grip
        # Dragged by its background, out of the way of a section if need be; where it goes is kept (moveEvent).
        self._moving = event.button() == Qt.LeftButton
        if event.button() == Qt.LeftButton and self.windowHandle() is not None:
            self.windowHandle().startSystemMove()

    def moveEvent(self, event):
        super().moveEvent(event)
        # Only where the player dragged it: a system that does not tell windows where they are (Wayland) never
        # gets here from a drag, so nothing is kept there.
        if self.isVisible() and (
            self._moving or self._edge_dragged()
        ):  # the left and the upper edge move it too
            self._keep_place.start()

    def _edge_dragged(self):
        """Whether the player is dragging one of its edges now, where the system tells (macos.Native.resized_by_player)."""
        asked = getattr(self.native, 'resized_by_player', None)
        return asked is not None and asked(self)

    def show_at(self, x, y):
        self._moving = False  # placed by TurboHUD
        self.move(x, y)
        self.show()
        log.info('panel: %s', self.native.raise_window(self))

    def paintEvent(self, _event):
        # The theme's near-black ground, edged in its colour with a soft glow inside.
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        frame = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(*self.theme.ground, 242))
        painter.drawRoundedRect(frame, 10, 10)
        painter.setBrush(Qt.NoBrush)
        for inset, alpha in ((4, 10), (2.5, 22), (1.5, 36)):  # the mockup's faint glow inside
            painter.setPen(QPen(QColor(*self.theme.main, alpha), 2))
            painter.drawRoundedRect(frame.adjusted(inset, inset, -inset, -inset), 9, 9)
        painter.setPen(QPen(QColor(*self.theme.main, 115), 1))  # its edge: the main colour at 45 %
        painter.drawRoundedRect(frame, 10, 10)
        painter.end()
