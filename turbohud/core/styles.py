"""HUD styles (asked for by the user on 2026-12-06, from the concepts on the design canvas): Classic,
TurboHUD's own look, and three modern ones a player can mix, any section in any of them. A style is
how a section is drawn, never what it shows: its font, the panel behind it, how its text stands out,
how its bars, delta bar and banner look.

- Broadcast: a TV graphic. Dark navy slabs with square corners, Barlow Condensed, an accent strip
  behind a heading row, segmented bars.
- Cockpit: a car's dashboard. Rounded dark cards with a thin light edge, Inter (Orbitron's wide digits for
  the numbers), pill-shaped bars; since 2026-12-09 as the user's ideas (a racing game's HUD) have it: the delta
  bar as three pills, the speed as a gearbox card, My laps as a card with its sectors, the Standings under a head
  bar with the flag, the radar with a band for the car beside.
- Minimal: no panels. Rajdhani with a soft shadow, thin line bars, rev lights as dots.
- Broadcast Pro (asked for by the user on 2026-12-10, the "Apex Slash" concept of the TSURA broadcast
  package): near-black panels with small cut corners and a thin red rail at their left, red title blocks with
  slanted ends, Barlow Condensed; the banners as slanted slabs, the lower bar in separate modules. Its own
  layouts (BROADCAST2_*), so Broadcast is drawn as before.
- Turbo (asked for by the user on 2026-12-16, from concepts they chose): dark panels with cut corners and a red line
  round their foot, headings over a stepped red line, wide heavy slanted letters (Saira Expanded), bars of square
  cells, the player's own row solid yellow, banners with a block of colour. Its cards are placed by core.turbo.

Settings.hud_style is the global style; a section's own (SectionPlace.style) wins over it. The
fonts ship in assets/fonts. Drawing is in turbohud.overlay (painter.styled); this module holds no Qt.
"""

import functools
import re
from dataclasses import dataclass, replace

from turbohud.core.fastest import TITLE as FASTEST_TITLE
from turbohud.core.hud import (
    BANNER2_LAYOUT,
    BAR2_LAYOUT,
    BAR_DELTA_SLOT,
    BAR_LAYOUT,
    BAR_LAYOUTS,
    BROADCAST2_PENALTY,
    BROADCAST_PENALTY,
    COCKPIT_BANNER,
    COCKPIT_PENALTY,
    COCKPIT_STOP,
    FASTEST2_LAYOUT,
    FASTEST_LAYOUT,
    FINISH_SLOT,
    FUEL_SLOT,
    GAUGE_LAYOUTS,
    GAUGES_LAYOUT,
    GAUGES_STACKED,
    LAP_SLOT,
    LAPS_LAYOUT,
    LEADER2_LAYOUT,
    LEADER_LABEL,
    LEADER_LAYOUT,
    PENALTY_LAYOUTS,
    PIT_STOPS,
    RING_LAYOUT,
    RULE_GAP,
    RULE_MIDDLE,
    SPEED_ROW_LAYOUT,
    TILES_LAYOUTS,
    TURBO_BANNER,
    TURBO_CAR,
    TURBO_CARD,
    TURBO_CARDS,
    TURBO_CLOCK,
    TURBO_DASH,
    TURBO_LAPS,
    TURBO_NAME,
    TURBO_SPEEDS,
    TURBO_STOP,
    TURBO_TILES,
    Row,
    blend,
    rule_height,
)
from turbohud.core.turbo import LABEL_COLOUR

# The Broadcast bar's VS BEST block: green while gaining, red while losing, the delta bar's colours (painter.AHEAD_COLOR
# and BEHIND_COLOR), fading over as its trend turns (race.DeltaBar).
BAR_DELTA_GREEN, BAR_DELTA_RED = '#5ee07a', '#ff6b6b'

CLASSIC = 'classic'
BROADCAST2 = 'broadcast2'
TURBO = 'turbo'
# Broadcast Pro's second panel colour (#181D27, charcoal: the lower bar's modules) and its quiet text (#AEB8C6).
CHARCOAL = (24, 29, 39, 235)
QUIET_TEXT = '#aeb8c6'


@dataclass(frozen=True)
class Style:
    name: str  # its key in settings.json
    label: str  # how the lists name it
    family: str = ''  # its font, where the section has none of its own; '' the global one
    numbers: str = ''  # the delta bar's digits in this font; '' the style's
    panel: tuple = ()  # (r, g, b, a) of the box behind the whole section, always shown; () none
    radius: float = 6.0  # the panel's corners, in pixels
    edge: tuple = ()  # (r, g, b, a) of a 1 px line round the panel; () none
    # The Penalty box's accent outline, a border too: off with the section's border where the style draws one
    # (reported by the user on 2026-12-12: borders still there in Cockpit with Section borders off).
    framed: bool = True
    # How text stands out: 'outline' (TurboHUD's dark edge), 'plain' (on its panel, no edge needed) or
    # 'shadow' (a faint dark edge, softer than the outline).
    text: str = 'outline'
    bars: str = 'classic'  # level, pedal and sector bars: 'classic', 'segments', 'pill', 'line' or 'cells'
    header: bool = False  # an accent strip behind a section's heading row (its first, a title)
    accent: str = ''  # '#rrggbb': the strip's and the banners' colour; '' none
    # Broadcast Pro's angular look: each panel's top right and bottom left corners cut off this far (pixels;
    # 0 the rounded corners of `radius`), and a rail of the accent this wide down its left edge (0 none). Turbo's: the
    # top left and both bottom corners cut, the rail round the panel's foot.
    cut: float = 0.0
    rail: float = 0.0
    italic: bool = False  # its text slanted (Broadcast Pro's bold italic, as the concept)


# A font family ending in this is drawn and measured in its italic (Style.italic, 2026-12-10): part of the family's
# name everywhere (painter._hud_font), so the kept texts and sizes of the upright font stay apart.
ITALIC = ' *italic'


STYLES = {
    CLASSIC: Style(CLASSIC, 'Classic'),
    'broadcast': Style(
        'broadcast',
        'Broadcast',
        family='Barlow Condensed',
        panel=(11, 16, 28, 220),
        radius=4.0,
        text='plain',
        bars='segments',
        header=True,
        accent='#e10600',
    ),
    'cockpit': Style(
        'cockpit',
        'Cockpit',
        family='Inter',
        numbers='Orbitron',
        panel=(12, 14, 19, 190),
        radius=14.0,
        edge=(255, 255, 255, 26),
        text='plain',
        bars='pill',
        accent='#3ba7ff',
    ),
    'minimal': Style('minimal', 'Minimal', family='Rajdhani', text='shadow', bars='line', accent='#ffd23f'),
    BROADCAST2: Style(
        BROADCAST2,
        'Broadcast Pro',
        family='Barlow Condensed',
        panel=(9, 13, 22, 225),  # #090D16, the concept's near-black navy
        radius=0.0,
        text='plain',
        bars='segments',
        header=True,
        accent='#e10620',  # TSURA's racing red
        cut=6.0,
        italic=True,
        rail=3.0,
    ),
    TURBO: Style(
        TURBO,
        'Turbo',
        family='Saira',  # the shipped cut is its expanded extra bold italic
        panel=(8, 12, 20, 230),
        radius=0.0,
        text='plain',
        bars='cells',
        accent='#ff1f2d',
        cut=10.0,
        rail=2.0,
        italic=True,
    ),
}
STYLE_NAMES = tuple(STYLES)
STYLE_TIPS = {  # what each looks like, for the lists' tooltips
    CLASSIC: "TurboHUD's own look: outlined text right over the game",
    'broadcast': 'Like a TV race graphic: dark slabs, condensed letters, segmented bars',
    'cockpit': "Like a car's dashboard: rounded dark cards, pill-shaped bars",
    'minimal': 'No boxes: clean letters with a soft shadow, thin line bars',
    BROADCAST2: 'A motorsport TV package: angular dark panels, red title blocks, slanted banners',
    TURBO: 'An arcade racing dash: cut dark panels edged in red, wide slanted numbers, bars of square cells',
}
SHADOW_OUTLINE = '#00000078'  # the Minimal style's text edge: TurboHUD's outline, faint

SEGMENTS = 10  # a Broadcast bar's cells, and the Minimal rev lights' dots
SEGMENT_GAP = 0.25  # the room between two cells, as a share of a cell's width
LINE_SHARE = 0.4  # a Minimal bar's line, as a share of the bar's height (at least LINE_LEAST)
LINE_LEAST = 2.0


def style_value(value):
    """A style's name from a file, or None where it names none (the global style)."""
    return value if isinstance(value, str) and value in STYLES else None


def style_of(own, hud_style=CLASSIC, strength=None):
    """The Style a section is drawn in: its own (`own`, a name or None), else the global one, in the colours chosen
    for it (set_style_colours); its panel at the section's own tint strength (`strength`), else the one chosen for
    all (set_tint_strength)."""
    strength = _tint[0] if strength is None else tint_value(strength)
    style = STYLES.get(own) or STYLES.get(hud_style) or STYLES[CLASSIC]
    return _at_strength(coloured(style, *_colours[0].get(style.name, ('', ''))), strength)


# The styles' colours (asked for by the user on 2026-12-10: more of a say in each style's colours, ready-made palettes
# with neon colours like the window's themes, but looking professional): an accent and a panel colour for each style
# with them, '' for the style's own. The meaning colours (the fastest lap's purple, gaining green, losing red, the
# flags) stay in every palette.
COLOURED_STYLES = (
    'broadcast',
    'cockpit',
    'minimal',
    BROADCAST2,
    TURBO,
)  # Classic's colours: Text, Highlight, Outline


@dataclass(frozen=True)
class Palette:
    key: str
    label: str
    accent: str  # '#rrggbb', '' the style's own
    panel: str  # '#rrggbb', '' the style's own
    neon: bool = False  # in the neon part of the list


AS_MADE = 'as_made'
PALETTES = (
    Palette(AS_MADE, 'As made', '', ''),
    # Motorsport colours, deep and calm.
    Palette('scarlet', 'Scarlet', '#e10620', '#0b0e16'),
    Palette('racing_blue', 'Racing blue', '#1e6bff', '#080e1d'),
    Palette('racing_green', 'Racing green', '#12a150', '#08130e'),
    Palette('papaya', 'Papaya', '#ff7a1a', '#120d09'),
    Palette('champagne', 'Champagne', '#d4af5a', '#100e0a'),
    Palette('graphite', 'Graphite', '#9aa4b2', '#0c0e12'),
    # Neon, as the window's themes (core.menu_themes): the neon colour on a near-black panel of its own hue, so it
    # glows without looking loud; blocks that carry white text are deepened (readable_fill).
    Palette('ice', 'Ice', '#00d8ff', '#05121a', True),
    Palette('deep', 'Deep blue', '#3d8bff', '#060b1c', True),
    Palette('ultraviolet', 'Ultraviolet', '#8b5cff', '#0a0718', True),
    Palette('synth', 'Synthwave', '#c05cff', '#0d0818', True),
    Palette('hotpink', 'Hot pink', '#ff3ea5', '#14070f', True),
    Palette('redline', 'Redline', '#ff2a4a', '#14060a', True),
    Palette('blaze', 'Blaze', '#ff8a1f', '#140b05', True),
    Palette('afterburner', 'Afterburner', '#ffd21f', '#12100a', True),
    Palette('neon_city', 'Neon city', '#fcee0a', '#0f0f06', True),
    Palette('acid', 'Acid', '#c8f51f', '#0d1206', True),
    Palette('toxic', 'Toxic', '#39ff6a', '#061209', True),
    Palette('circuit', 'Circuit', '#00f0b4', '#04120f', True),
)
PALETTE_KEYS = {palette.key: palette for palette in PALETTES}
# The swatches beside the palettes, to mix one's own: each palette's accent, and dark panels.
ACCENT_SWATCHES = tuple(dict.fromkeys(palette.accent for palette in PALETTES if palette.accent))
PANEL_SWATCHES = (
    '#0b0e16',
    '#080e1d',
    '#0d0818',
    '#08130e',
    '#14060a',
    '#140b05',
    '#05121a',
    '#0c0e12',
    '#1a1d24',
    '#000000',
)
_colours = [{}]  # style name -> (accent, panel), set_style_colours


def hex_colour(value):
    """A '#rrggbb' colour from a file, in lower case; '' where it is none."""
    if not isinstance(value, str) or len(value) != 7 or value[0] != '#':
        return ''
    try:
        int(value[1:], 16)
    except ValueError:
        return ''
    return value.lower()


def style_colours_value(data):
    """{style: (accent, panel)} from a file's {style: {'accent': '#rrggbb', 'panel': '#rrggbb'}}: only the styles
    with colours (COLOURED_STYLES), only good colours, none where both are the style's own."""
    if not isinstance(data, dict):
        return {}
    colours = {}
    for name, entry in data.items():
        if name in COLOURED_STYLES and isinstance(entry, dict):
            accent, panel = hex_colour(entry.get('accent')), hex_colour(entry.get('panel'))
            if name == 'minimal':
                panel = ''  # no panel to colour
            if accent or panel:
                colours[name] = (accent, panel)
    return colours


def style_colours_data(colours):
    """The file's form of {style: (accent, panel)} (style_colours_value reads it)."""
    return {
        name: {**({'accent': accent} if accent else {}), **({'panel': panel} if panel else {})}
        for name, (accent, panel) in sorted(colours.items())
        if accent or panel
    }


def set_style_colours(colours):
    """The styles' colours every section is drawn in from now on (Settings.style_colours)."""
    _colours[0] = dict(colours or {})


def style_colours():
    return dict(_colours[0])


def palette_of(style_name, colours):
    """The key of the palette `colours` {style: (accent, panel)} has for `style_name`, or '' for one of the
    player's own (a mix of swatches)."""
    accent, panel = colours.get(style_name, ('', ''))
    for palette in PALETTES:
        if palette.accent == accent and (style_name == 'minimal' or palette.panel == panel):
            return palette.key  # Minimal has no panel: its accent alone
    return ''


def _rgb(colour):
    return tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5))


@functools.lru_cache(maxsize=64)
def coloured(style, accent='', panel=''):
    """`style` with its accent and its panel's colour (its own alpha kept) as chosen; '' keeps its own. Cockpit's
    thin edge takes a faint glow of the chosen accent."""
    changes = {}
    if accent:
        changes['accent'] = accent
        if style.name == 'cockpit' and style.edge:
            changes['edge'] = (*_rgb(accent), 70)
    if panel and style.panel:
        changes['panel'] = (*_rgb(panel), style.panel[3])
    return replace(style, **changes) if changes else style


def _luminance(colour):
    def channel(value):
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(v) for v in _rgb(colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


WHITE_CONTRAST = 3.0  # the least contrast of white text on a block of the accent (large bold text, WCAG)


# Bright accents' blocks chosen by eye: darkened as they are, neon yellow and lime turn olive; a broadcast's gold and a
# deep lime keep them looking made (readable_fill still checks white reads on them).
BRIGHT_BLOCKS = {
    '#fcee0a': '#b88a00',  # Neon city: amber gold
    '#ffd21f': '#c27c00',  # Afterburner: deep gold
    '#c8f51f': '#4f8a00',  # Acid: deep lime
}


@functools.lru_cache(maxsize=128)
def readable_fill(colour):
    """`colour` ('#rrggbb') for a block that carries white text: as it is where white reads on it, else deepened
    (its hue kept) until it does, so a neon yellow or green block stays readable. Thin lines keep the neon."""
    if not hex_colour(colour):
        return colour
    rgb = _rgb(BRIGHT_BLOCKS.get(colour.lower(), colour))
    for _step in range(40):
        hexed = '#{:02x}{:02x}{:02x}'.format(*(round(v) for v in rgb))
        if 1.05 / (_luminance(hexed) + 0.05) >= WHITE_CONTRAST:
            return hexed
        rgb = tuple(v * 0.92 for v in rgb)
    return hexed


def second_panel(style):
    """(r, g, b, a) of a style's second panel colour: Broadcast Pro's charcoal (CHARCOAL) on its own panel,
    else its panel's colour made a little lighter (lighter), for its lower bar's modules and the column headings."""
    if not style.panel or style.panel[:3] == STYLES[BROADCAST2].panel[:3]:
        return CHARCOAL
    return (*lighter(style.panel)[:3], CHARCOAL[3])


def lighter(rgba, share=0.065):
    """(r, g, b, a) `share` of the way to white: a second panel colour from the first (Broadcast Pro's
    charcoal modules from its panel, as #181D27 from #090D16)."""
    r, g, b, *alpha = rgba
    return (*(round(v + (255 - v) * share) for v in (r, g, b)), *(alpha or (255,)))


# The tint's strength (asked for by the user on 2026-12-06: the tint behind the sections adjustable), in
# percent: TINT_DEFAULT draws every style's tint and panel as designed, 0 clear, 100 solid.
TINT_DEFAULT = 50
TINT_STEP = 5
_tint = [TINT_DEFAULT]


def tint_value(value):
    """A tint strength from a file: a whole number from 0 to 100, else TINT_DEFAULT."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        return TINT_DEFAULT
    return value


def own_tint_value(value):
    """A section's own tint strength from a file (SectionPlace.tint_strength): a whole number from 0 to 100,
    else None (the one chosen for all)."""
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
        return None
    return value


def set_tint_strength(strength):
    """The tint strength every section is drawn at from now on (Settings.tint_strength)."""
    _tint[0] = tint_value(strength)


def tint_strength():
    return _tint[0]


def tinted(rgba, strength=None):
    """`rgba` (r, g, b, a) at a tint strength (tint_strength by default): its own alpha at TINT_DEFAULT,
    less towards clear at 0, more towards solid at 100. () stays ()."""
    if not rgba:
        return rgba
    strength = _tint[0] if strength is None else tint_value(strength)
    *rgb, alpha = rgba
    if strength <= TINT_DEFAULT:
        alpha = alpha * strength / TINT_DEFAULT
    else:
        alpha += (255 - alpha) * (strength - TINT_DEFAULT) / (100 - TINT_DEFAULT)
    return (*rgb, round(alpha))


@functools.lru_cache(maxsize=32)
def _at_strength(style, strength):
    return (
        style
        if strength == TINT_DEFAULT or not style.panel
        else replace(style, panel=tinted(style.panel, strength))
    )


@functools.lru_cache(maxsize=64)
def plain_shaped(style):
    """`style` with square corners, no rail and upright text: Broadcast Pro's Speed and pedals bar (asked for by
    the user on 2026-12-10: a plain rectangle, without the red line at its left, not in italic)."""
    return replace(style, cut=0.0, rail=0.0, italic=False)


def section_family(own_family, style):
    """The font a section is drawn in, for painter.using: its own (`own_family`, '' the system's),
    else its style's, else None for the global one."""
    family = own_family if own_family is not None else style.family or None
    if style.italic and family is not None:
        return family + ITALIC
    return family


def has_heading(rows):
    """Whether `rows` start with a heading over more rows, for the Broadcast style's strip: a title
    (the race progress) or a small accent row of column names (the Standings' Driver, Gap, Best)."""
    if len(rows) < 2:
        return False
    first = rows[0]
    return first.style == 'title' or (first.style == 'small' and first.color == 'accent')


def lit_count(fill, count=SEGMENTS):
    """How many of a segmented bar's `count` cells are lit at `fill` (0 to 1): any fill lights one,
    a full bar all of them."""
    fill = min(max(fill, 0.0), 1.0)
    if fill <= 0.0:
        return 0
    return max(1, min(count, round(fill * count)))


def segment_shares(fill, count=SEGMENTS):
    """How much of each of a segmented bar's `count` cells is lit at `fill` (0 to 1), each 0 to 1: the
    cells before the last lit one whole, that one in part, so the bar drains smoothly rather than a cell at
    a time (asked for by the user on 2026-12-08 for Vehicle status)."""
    lit = min(max(fill, 0.0), 1.0) * count
    return [min(max(lit - index, 0.0), 1.0) for index in range(count)]


def segment_boxes(x, width, count=SEGMENTS, gap=SEGMENT_GAP):
    """[(left, width)] of `count` cells across `width` from `x`, `gap` of a cell's width apart."""
    cell = width / (count + (count - 1) * gap)
    return [(x + i * cell * (1 + gap), cell) for i in range(count)]


def dot_centres(x, width, height, count=SEGMENTS):
    """([centre x], radius) of `count` round lights in a row across a box `width` x `height`."""
    step = width / count
    radius = max(1.0, min(height / 2, step * 0.35))
    return [x + step * (i + 0.5) for i in range(count)], radius


def line_band(y, height):
    """(top, thickness) of a Minimal style's thin line in the middle of a bar's box."""
    thick = min(height, max(LINE_LEAST, height * LINE_SHARE))
    return y + (height - thick) / 2, thick


# Layouts (asked for by the user on 2026-12-06: the sections as in the concepts, doing all they did):
# a style may lay a section's rows out its own way. A layout only rearranges the rows the race makes, in
# their colours, with their bars and options, so the section shows and does what it does in Classic.
# The section's samples are laid out the same way (laid_out), so its box is sized for the layout.
MINIMAL_STATUS = (
    'minimal-status'  # Vehicle status: the name and value on a line, its thin bar, the note below
)
MINIMAL_SPEED = SPEED_ROW_LAYOUT  # the speed side by side: speed, the gear under its rev lights, the lap
COCKPIT_GAUGES = GAUGES_LAYOUT  # Vehicle status: a panel of ring gauges side by side (hud.gauges_size)
COCKPIT_GAUGES_STACKED = GAUGES_STACKED  # ... one under another (the option, Settings.gauges_stacked)
# The fastest lap banner in Broadcast (the concept's pill): its title in capitals in a block of the fastest
# lap's purple at the left, the driver and the time after it (overlay.window paints the block).
BROADCAST_FASTEST = FASTEST_LAYOUT
TITLE_GAP = '    '  # between the title in its block and the driver: the block ends halfway across
BROADCAST_BAR = BAR_LAYOUT  # the speed as the bottom bar: lap, delta, gear and speed, pedals

COCKPIT_LAPS = LAPS_LAYOUT  # My laps as a card: the four laps two by two over the sectors
# Cards of tiles, a label over each value (hud.TILES_LAYOUTS): race progress, the running lap, the delta, the clock.
COCKPIT_PROGRESS, COCKPIT_CURRENT, COCKPIT_DELTA, COCKPIT_CLOCK = TILES_LAYOUTS
# A value with no label of its own; the clock needs none (the user, 2026-12-09).
TILE_NAMES = {COCKPIT_CURRENT: 'LAP TIME', COCKPIT_DELTA: 'DELTA'}
COCKPIT_RING = RING_LAYOUT  # the speed as a dial: the gear in a ring of the revs, the speed under it

BROADCAST_LEADER = LEADER_LAYOUT  # the leader banner: P1 in a block, the title small over the name
MINIMAL_LEADER = 'minimal-leader'  # the leader banner: the title small in the accent over the name

BROADCAST_STATUS = 'broadcast-status'  # Vehicle status under a small VEHICLE heading, as in the concept
# Broadcast Pro's layouts (2026-12-10): its own names, so Broadcast's drawing is never taken by mistake. The rows
# are arranged as Broadcast's where the data is the same (the Vehicle status, the Standings, the leader, the bar).
BROADCAST2_STATUS = (
    'broadcast2-status'  # Vehicle status under VEHICLE on the red strip, each name on a slanted tab
)
# Health, Fuel, Tires, Fuel to finish and Draft as Vehicle status's items (asked for by the user on 2026-12-10: more of a
# TV look): the first row's name on a slanted tab, its value at the right, on a slanted strip of its own.
BROADCAST2_GAUGE = 'broadcast2-gauge'
# The Clock (the same request): LOCAL on the slanted tab, the time beside it, as a TV broadcast's local time.
BROADCAST2_CLOCK = 'broadcast2-clock'
CLOCK_LABEL = 'LOCAL'
# The styles whose Battle banner is live (asked for by the user on 2026-12-10): it stays while the two fight, with
# the gap between them in a box, then says who passed (core.battle.Battles.live, window._paint_battle_names).
LIVE_BATTLE_STYLES = ('broadcast', BROADCAST2, TURBO)
TELEMETRY_LAYOUTS = (
    BROADCAST2_STATUS,
    BROADCAST2_GAUGE,
    BROADCAST2_CLOCK,
)  # drawn as rows on slanted strips (window._paint_telemetry)
BROADCAST2_LIST = 'broadcast2-list'  # the Standings: the lap on the red strip on top, the player's row in red
BROADCAST2_LEADER = LEADER2_LAYOUT  # P1 on a slanted red block, the title small over the name
BROADCAST2_BANNER = BANNER2_LAYOUT  # battle, watched driver: the title on a slanted block
BROADCAST2_FASTEST = FASTEST2_LAYOUT  # the fastest lap: a stopwatch in the room before its title (ICON_ROOM)
ICON_ROOM = '\u2007\u2007'  # two figure spaces: the stopwatch's room before FASTEST LAP
BROADCAST2_BAR = BAR2_LAYOUT  # the lower bar: lap, delta, gear and speed, pedals, each on its own module
# The Standings as in the concepts: the lap and the time left on top (the app gives them, list_with_lap);
# Cockpit's positions on square badges, Minimal's faint, its names and column headings in capitals.
BROADCAST_LIST = 'broadcast-list'
COCKPIT_LIST = 'cockpit-list'
MINIMAL_LIST = 'minimal-list'
# Turbo's lists: the Standings under the kind of event and the lap; Nearby cars and Session points under their names.
TURBO_LIST = 'turbo-list'
TURBO_NEARBY = 'turbo-nearby'
TURBO_POINTS = 'turbo-points'
TURBO_LISTS = (TURBO_LIST, TURBO_NEARBY, TURBO_POINTS)
LIST_LAYOUTS = (BROADCAST_LIST, COCKPIT_LIST, MINIMAL_LIST, BROADCAST2_LIST, TURBO_LIST)
# Nearby in Cockpit (the user, 2026-12-09: the other sections in the look of those made from their ideas): the
# positions on the Standings' badges, white and the player's yellow; no head bar, no lap on top.
COCKPIT_NEARBY = 'cockpit-nearby'
# The yellow flag in Cockpit (the same request): a dark card under the Standings' head bar, its place at the left and
# YELLOW FLAG on its box at the right, the reports under it in white; not the yellow box.
COCKPIT_YELLOW = 'cockpit-yellow'
BADGE_LAYOUTS = (
    BROADCAST2_LIST,
    COCKPIT_LIST,
    MINIMAL_LIST,
    COCKPIT_NEARBY,
    *TURBO_LISTS,
)  # positions drawn apart from the text (Row.badge)
BADGE_ROOM = '    '  # the position's room before a name: three digits wide, then a space
# The lap header's room: its widest, the leader a lap ahead (race.lap_title_row). Without the leader's
# part the box was too narrow for it and the Standings' text shrank to fit (reported by the user on
# 2026-12-06: smaller in the narrow view than in the full one).
LIST_LAP_SAMPLE = Row('Lap 13/13  -  21:00 left', 'title', tail=' · Leader 13')
ARENA_LAP_SAMPLE = Row(
    'INFILTRATION  -  21:00 left', 'title'
)  # the Arena standings' (arena_title), its longest kind
CAR_HEADING = Row('VEHICLE', 'small', '#9fb8d8')  # the concept's pale blue: no strip, a quiet label
CAR2_HEADING = Row('VEHICLE', 'small', 'accent')  # Broadcast Pro: on the red strip (styles.has_heading)

LAYOUTS = {
    ('broadcast', 'carstatus'): BROADCAST_STATUS,
    ('minimal', 'laptimes'): MINIMAL_LIST,
    ('broadcast', 'laptimes'): BROADCAST_LIST,
    ('cockpit', 'laptimes'): COCKPIT_LIST,
    ('broadcast', 'leader'): BROADCAST_LEADER,
    ('minimal', 'leader'): MINIMAL_LEADER,
    ('broadcast', 'speed'): BROADCAST_BAR,
    ('broadcast', 'fastest'): BROADCAST_FASTEST,
    ('minimal', 'carstatus'): MINIMAL_STATUS,
    ('minimal', 'speed'): MINIMAL_SPEED,
    ('cockpit', 'carstatus'): COCKPIT_GAUGES,
    # Fuel, Fuel to finish, Tire wear and Health each as one gauge, as in Vehicle status, not a bar (asked
    # for by the user on 2026-12-09); the ring from the section's own bar (SectionWindow._with_gauge_level).
    ('cockpit', 'fuel'): COCKPIT_GAUGES,
    ('cockpit', 'fuelfinish'): COCKPIT_GAUGES,
    ('cockpit', 'tires'): COCKPIT_GAUGES,
    ('cockpit', 'health'): COCKPIT_GAUGES,
    ('cockpit', 'speed'): COCKPIT_RING,
    ('cockpit', 'times'): COCKPIT_LAPS,
    ('cockpit', 'lap'): COCKPIT_PROGRESS,
    ('cockpit', 'current'): COCKPIT_CURRENT,
    ('cockpit', 'delta'): COCKPIT_DELTA,
    ('cockpit', 'localtime'): COCKPIT_CLOCK,
    ('cockpit', 'players'): COCKPIT_NEARBY,
    ('cockpit', 'yellowflag'): COCKPIT_YELLOW,
    ('cockpit', 'pitstop'): COCKPIT_STOP,
    ('cockpit', 'leader'): COCKPIT_BANNER,
    ('cockpit', 'fastest'): COCKPIT_BANNER,
    ('cockpit', 'battle'): COCKPIT_BANNER,
    ('cockpit', 'flagalert'): COCKPIT_BANNER,
    ('broadcast', 'flagalert'): BROADCAST_FASTEST,
    ('cockpit', 'watched'): COCKPIT_BANNER,
    ('broadcast', 'shortcut'): BROADCAST_PENALTY,
    ('cockpit', 'shortcut'): COCKPIT_PENALTY,
    (BROADCAST2, 'carstatus'): BROADCAST2_STATUS,
    (BROADCAST2, 'laptimes'): BROADCAST2_LIST,
    (BROADCAST2, 'leader'): BROADCAST2_LEADER,
    (BROADCAST2, 'fastest'): BROADCAST2_FASTEST,
    (BROADCAST2, 'battle'): BROADCAST2_BANNER,
    (BROADCAST2, 'flagalert'): BROADCAST2_BANNER,
    (BROADCAST2, 'watched'): BROADCAST2_BANNER,
    (BROADCAST2, 'speed'): BROADCAST2_BAR,
    (BROADCAST2, 'shortcut'): BROADCAST2_PENALTY,
    (BROADCAST2, 'health'): BROADCAST2_GAUGE,
    (BROADCAST2, 'fuel'): BROADCAST2_GAUGE,
    (BROADCAST2, 'fuelfinish'): BROADCAST2_GAUGE,
    (BROADCAST2, 'tires'): BROADCAST2_GAUGE,
    (BROADCAST2, 'draft'): BROADCAST2_GAUGE,
    (BROADCAST2, 'localtime'): BROADCAST2_CLOCK,
    **{
        (TURBO, name): TURBO_CARD
        for name in ('current', 'delta', 'fuel', 'fuelfinish', 'tires', 'health', 'draft')
    },
    **{
        (TURBO, name): TURBO_BANNER
        for name in ('yellowflag', 'shortcut', 'leader', 'fastest', 'battle', 'watched', 'flagalert')
    },
    (TURBO, 'lap'): TURBO_TILES,
    (TURBO, 'localtime'): TURBO_CLOCK,
    (TURBO, 'times'): TURBO_LAPS,
    (TURBO, 'carstatus'): TURBO_CAR,
    (TURBO, 'laptimes'): TURBO_LIST,
    (TURBO, 'players'): TURBO_NEARBY,
    (TURBO, 'points'): TURBO_POINTS,
    (TURBO, 'pitstop'): TURBO_STOP,
    (TURBO, 'speed'): TURBO_DASH,
}
# The Arena standings (hud.EVERY_RACE_SECTION) as the Standings in every style.
LAYOUTS |= {(style, 'arenatimes'): layout for (style, name), layout in LAYOUTS.items() if name == 'laptimes'}
LAYOUTS |= {(style, 'arenawatched'): layout for (style, name), layout in LAYOUTS.items() if name == 'watched'}
LAYOUTS[TURBO, 'arenawatched'] = TURBO_NAME


CENTRED_AS_THEY_COME = (
    MINIMAL_STATUS,
    BROADCAST_STATUS,
    BROADCAST2_STATUS,
    BROADCAST2_GAUGE,
    BROADCAST2_CLOCK,
)  # with Mid text on, these keep their rows as they come


def layout_of(style_name, section_name, centred=False, stacked=False):
    """The layout a section is laid out in by a style: one of LAYOUTS, or '' as its rows come. With
    `centred` (its Mid text), a layout whose rows span the box (the Minimal Vehicle status, a name at the
    left and its value at the right) keeps the rows as they come, so Mid text centres them as before.
    With `stacked` (Settings.gauges_stacked), the Cockpit gauges one under another."""
    layout = LAYOUTS.get((style_name, section_name), '')
    if centred and layout in CENTRED_AS_THEY_COME:
        return ''
    return COCKPIT_GAUGES_STACKED if stacked and layout == COCKPIT_GAUGES else layout


def laid_out_rows(rows, layout):
    """`rows` (a section's, as the race makes them) laid out in `layout`."""
    if layout == MINIMAL_STATUS:
        return [laid for row in rows for laid in _status_rows(row)]
    if layout in (MINIMAL_SPEED, *BAR_LAYOUTS):
        return _speed_rows(rows)
    if layout in GAUGE_LAYOUTS:
        return [_gauge_row(row) for row in rows]
    if layout in (BROADCAST_LEADER, MINIMAL_LEADER, BROADCAST2_LEADER):
        return [laid for row in rows for laid in _leader_rows(row)]
    if layout == BROADCAST_FASTEST:
        return [_title_row(row) for row in rows]
    if layout == COCKPIT_BANNER:
        return banner_rows(rows)
    if layout == BROADCAST2_BANNER:
        return broadcast2_banner_rows(rows)
    if layout == BROADCAST2_FASTEST:
        laid = broadcast2_banner_rows(rows)
        return [replace(laid[0], text=ICON_ROOM + laid[0].text), *laid[1:]] if title_of_text(laid) else laid
    if layout == BROADCAST_STATUS:
        return [CAR_HEADING, *(_split_status_row(row) for row in rows)] if rows else []
    if layout == BROADCAST2_STATUS:
        return [CAR2_HEADING, *(tab_row(row) for row in rows)] if rows else []
    if layout == BROADCAST2_GAUGE:
        return [tab_row(rows[0]), *rows[1:]] if rows else []
    if layout == BROADCAST2_CLOCK:
        return [clock_row(row) for row in rows]
    if layout in TURBO_LAID:
        return TURBO_LAID[layout](list(rows)) if rows else []
    if layout in LIST_LAYOUTS:
        return [_list_row(row, index, layout) for index, row in enumerate(rows)]
    if layout == COCKPIT_YELLOW:
        return yellow_rows(rows)
    if (
        layout == COCKPIT_NEARBY
    ):  # no lap on top: every row a driver's; the player's (in the accent) lit as theirs
        return [
            _list_row(replace(row, own=row.own or row.color == 'accent'), index + 1, layout)
            for index, row in enumerate(rows)
        ]
    if layout in PENALTY_LAYOUTS:
        return [_penalty_row(row) for row in rows]
    if layout in TILES_LAYOUTS:
        return tile_rows(rows, TILE_NAMES.get(layout, ''))
    return list(rows)


# The Turbo style's rows (asked for by the user on 2026-12-16).
TURBO_INK = '#10131c'  # dark text on a bright block or row
TURBO_YELLOW, TURBO_ORANGE, TURBO_PURPLE, TURBO_BLUE = '#ffd000', '#ff8c1f', '#8a2be2', '#1f6fff'
TURBO_LABELS = {'Finish': 'TO FINISH'}  # a value's name where it is not its row's first word in capitals


def _turbo_value(row):
    """A value's row as a card shows it (core.turbo): its name as the text, the value at the right, what follows it as
    the tail. 'Fuel 62.0%' + '  ~9.9 laps' -> 'FUEL', '62.0%', '~9.9 laps'. A row made ready (turbo_contents) or of a
    number alone stays as it is."""
    if row.right:
        return row
    if (
        not row.text or row.text[0] in '+-\u2212' or _is_value(row.text.split()[0])
    ):  # a number alone: the delta, a lap
        return replace(row, text='', right=row.text.strip(), right_color=row.color, tail=row.tail.strip())
    laid = _gauge_row(replace(row, level=()))  # the number alone, its unit in the note
    value, _space, unit = laid.right.partition(' ')
    note = laid.tail if not unit else f'{unit} {laid.tail}'.strip()
    colour = laid.tail_color if row.tail else 'text'  # the laps quiet, also under a coloured value
    name = TURBO_LABELS.get(laid.text, laid.text.upper())
    return replace(laid, text=name, right=value, tail=note, tail_color=colour, level=row.level)


def _turbo_card(rows):
    return [_turbo_value(rows[0]), *(replace(row, tail='') for row in rows[1:])]


def _turbo_car(rows):
    values = [_turbo_value(row) for row in rows]
    return [replace(row, tail='') if row.tail in ('lap', 'laps') else row for row in values]


def _turbo_tiles(rows):
    """Race progress: the lap, the place (turbo_contents) and the time left as tiles, the leader's lap or Final lap in
    the line under them."""
    lap = rows[0]
    tiles = [
        replace(tile, text='TIME LEFT') if tile.text == 'LEFT' else tile
        for tile in tile_rows([replace(lap, tail='')])
    ]
    tiles[1:1] = tile_rows(rows[1:])
    note = lap.tail.strip(' \u00b7')
    return [*tiles, Row('', 'small', tail=note, tail_color=lap.tail_color)] if note else tiles


TURBO_LAPS_SAMPLE = (
    Row('NOW', 'medium', right='0:00.000'),
    Row('BEST', 'medium', right='0:00.000'),
    Row('LAST', 'medium', right='0:00.000'),
)


def _turbo_laps(rows):
    return rows if rows[0].right else list(TURBO_LAPS_SAMPLE)  # rows come made ready (turbo_contents)


def _turbo_name(rows):
    """A lone name (TURBO_NAME) beside a slim block of the watched driver's yellow."""
    return [_news('', row.text, '', TURBO_YELLOW, TURBO_INK) for row in rows[-1:]]


def _turbo_banner(rows):
    """A banner, the yellow flag or a penalty as one row: the word in its block (Row.band_label on Row.band, '' the
    accent, in Row.band_ink), the news large as the text and a small line as the tail; a yellow flag's other reports
    as rows after it."""
    first = rows[0]
    if first.text.startswith(('SHORTCUT', 'JUMP START')):
        level = (first.level[0], TURBO_ORANGE) if first.level else ()
        return [_news('PENALTY', first.text.replace('  ', ' '), '', TURBO_ORANGE, TURBO_INK, level=level)]
    title, dash, name = first.text.partition('  -  ')
    if len(rows) > 1 and (title == 'YELLOW' or title.endswith('AHEAD')):  # race.yellow_rows
        return _turbo_yellow(title, name, rows[1:])
    if dash and first.tail:  # the fastest lap: its time large
        time = replace(first, text=first.tail.strip(), color='text')
        group = title.removeprefix(FASTEST_TITLE).strip()  # in a multi-class race the class before the name
        return [_news('FASTEST', time.text, f'{group} \u00b7 {name}' if group else name, TURBO_PURPLE)]
    if dash:
        word, small = TURBO_LEADER.get(title, (title.upper(), ''))
        return [_news(word, name, small, '')]
    if len(rows) == 1:
        return [_news(title.upper(), '', '', '')]
    last = rows[-1].text
    place, gap, driver = last.partition('  ')
    if place[:1] == 'P' and place[1:].isdigit() and gap and '  ' not in driver:  # the watched driver
        return [_news(place, driver, title, TURBO_YELLOW, TURBO_INK)]
    middle = ' \u00b7 '.join(row.text for row in rows[1:-1])
    small = f'{title} \u00b7 {middle}' if middle else title
    word = title.split()[0].upper()
    if word == 'WATCHING':  # no place: an arena event
        return [_news(word, last, '', TURBO_YELLOW, TURBO_INK)]
    return [_news(word, last, small, TURBO_PURPLE if word == 'OVERTAKE' else '')]


# The leader banner's words (core.leader's titles): (in the block, the small line).
TURBO_LEADER = {
    'New Race Leader': ('LEADER', 'New race leader'),
    'Final Lap': ('FINAL LAP', 'Race leader'),
    'Race Winner': ('WINNER', 'Race winner'),
}


def _news(word, text, small, colour, ink='#ffffff', level=()):
    return Row(text, 'title', tail=small, level=level, band=colour, band_label=word, band_ink=ink)


def turbo_blue_row(texts):
    """The blue flag as a banner's row: the car coming (race.blue_flag_rows' place and name) beside BLUE."""
    return _news('BLUE', ' '.join(texts), 'lapping you', TURBO_BLUE)


def _turbo_yellow(title, place, reports):
    """The yellow flag: its first report large ('S3  name  stopped' -> 'name stopped' over Sector 3), the others small
    under it; a hazard's own words (CAR STOPPED AHEAD) in the small line."""
    found = YELLOW_PLACE.match(reports[0].text)
    where = place or (f'Sector {found[1]}' if found else '')
    news = reports[0].text[found.end() :] if found else reports[0].text
    small = (
        where
        if title == 'YELLOW'
        else f'{title.capitalize()} \u00b7 {where}'
        if where
        else title.capitalize()
    )
    head = _news('YELLOW', news.replace('  ', ' '), small, TURBO_YELLOW, TURBO_INK)
    return [head, *(replace(row, text=row.text.replace('  ', ' '), color='text') for row in reports[1:])]


def turbo_heading(text, right='', tail='', tail_color='text'):
    """A list's heading in the Turbo style, over its stepped line (Row.heading)."""
    return Row(text, 'title', right=right, tail=tail, tail_color=tail_color, across=True, heading=True)


def _turbo_list(rows):
    """A list's rows: its heading as it comes, the column names quiet, each position apart from the name (Row.badge),
    the player's own row all in dark ink for its yellow band."""
    laid = []
    gaps = any(row.lead for row in rows)  # the Gap column is on
    for row in rows:
        if row.heading or not (row.text or row.middle):
            laid.append(row)
            continue
        if not position_part(row.text):  # the column names
            quiet = {name: LABEL_COLOUR for name in ('color', 'middle_color', 'right_color', 'lead_color')}
            if row.text == LEADER_LABEL:  # the player's own gap to the leader stays bright
                del quiet['lead_color']
            laid.append(replace(row, **quiet))
            continue
        row = _list_row(replace(row, own=row.own or row.color == 'accent'), 1, TURBO_LIST)
        if gaps and not row.lead and row.badge.strip(' .') == '1':
            row = replace(row, lead='leader')
        if row.own:
            names = (
                'color',
                'tail_color',
                'right_color',
                'middle_color',
                'lead_color',
                'tag_color',
                'tyre_color',
            )
            row = replace(row, **dict.fromkeys(names, TURBO_INK))
        row = replace(row, text=row.text.replace(BADGE_ROOM, BADGE_ROOM + ' ', 1))  # clear of its position
        laid.append(row)
    return laid


def _turbo_speed(contents):
    """The dash's rows (core.turbo._dash), each a name with its value at the right: the gear, the speed under its unit,
    the running lap, the fuel with its laps and the fuel to finish; those there are."""
    speed = contents.get('speed', [])
    if not speed:
        return []
    rows = [
        Row('GEAR', 'medium', right=row.text, right_color=row.color) for row in speed if row.style == 'big'
    ]
    row = speed[-1]
    rows.append(Row(row.tail.strip().upper(), 'medium', right=row.text, right_color=row.color))
    for lap in contents.get('current', [])[:1]:
        rows.append(Row('LAP', 'medium', right=lap.text, right_color='accent'))
    for fuel in contents.get('fuel', [])[:1]:
        value = _turbo_value(fuel)
        level = contents.get('levels', {}).get('fuel')
        colour = level[1] if isinstance(level, tuple) and len(level) == 2 else 'text'
        laps = value.tail.split('  ')[0].upper()
        rows.append(Row('FUEL', 'medium', right=value.right, right_color=colour, tail=laps))
    for finish in contents.get('fuelfinish', [])[:1]:
        value = _turbo_value(finish)
        rows.append(Row('FINISH', 'medium', right=value.right, right_color=value.right_color))
    return rows


def _seconds_small(text):
    """'ready in 7.6s' in capitals but for its seconds: 'READY IN 7.6s'."""
    return f'{text[:-1].upper()}s' if re.search(r'\d+s$', text) else text.upper()


def _turbo_stop(contents):
    """The Pit stop card's rows (core.turbo._stop) from race.pit_stop_rows: the whole time in the pits with what is left
    to wait for, the time stopped, the part of the pit lane, each value with its countdown, the compounds."""
    head, *rest = contents['pitstop']
    status, colour = head.tail.strip(), head.tail_color
    if status == 'ready' or status.startswith('stopped'):
        lane = contents.get('pitlane', [head])[0]
        # Nothing left to wait for: GO while still in the box, as in the concept, DONE once out of it.
        done = 'GO' if status == 'ready' and lane.text == 'box' else 'DONE'
        status, colour = done if lane.right != '0.0' else 'READY', 'ahead'
    rows = [
        Row(
            'PIT STOP',
            'medium',
            right=head.text.split()[-1].removesuffix('s'),
            tail=_seconds_small(status),
            tail_color=colour,
        )
    ]
    rows[0] = replace(rows[0], body=head.body)
    for lane in contents.get('pitlane', []):
        # How far the stop is: the seconds stood still of those and the ones left ('ready in 7.6s').
        left = re.search(r'ready in ([\d.]+)s', head.tail)
        stood = float(lane.right or 0)
        share = stood / (stood + float(left[1])) if left and stood + float(left[1]) > 0 else 1.0
        rows += [
            Row('STOPPED', 'medium', right=lane.right),
            Row('LANE', 'medium', right=lane.text, level=(share, 'lift')),
        ]
    for row in rest:
        if row.tyre:
            laps = row.middle.lstrip('~')
            number, _space, unit = laps.partition(' ')
            if number.replace('.', '', 1).isdigit():
                laps = f'{float(number):.0f} {unit}'
            rows.append(
                Row(
                    row.text,
                    'medium',
                    right=laps,
                    tyre=row.tyre,
                    tyre_color=row.tyre_color,
                    own=bool(row.tail),
                )
            )
            continue
        if not row.level and not row.text.startswith('Finish'):
            rows.append(Row('HINT', 'medium', right='Steer left or right to pick the next tires'))
            continue
        value = _turbo_value(row)
        note, note_colour = row.tail.strip(), row.tail_color
        if value.text == 'TO FINISH':
            laps = value.tail.split(' ')[0] if value.tail else ''
            value = replace(value, right=f'{value.right} {laps}'.strip())
            if not note:
                enough = row.color == 'ahead'
                note, note_colour = ('enough fuel', 'ahead') if enough else ('not enough', 'behind')
        elif not note and row.level and row.level[0] > 0.995:
            note, note_colour = TURBO_WHOLE[value.text], 'ahead'
        rows.append(replace(value, tail=note, tail_color=note_colour))
    return rows


TURBO_WHOLE = {'FUEL': 'full', 'TIRES': 'new', 'HEALTH': 'no damage'}  # a value with nothing to wait for


TURBO_LAID = {
    TURBO_CARD: _turbo_card,
    TURBO_TILES: _turbo_tiles,
    TURBO_CLOCK: list,
    TURBO_LAPS: _turbo_laps,
    TURBO_CAR: _turbo_car,
    TURBO_BANNER: _turbo_banner,
    TURBO_NAME: _turbo_name,
    **dict.fromkeys(TURBO_SPEEDS, list),  # rows made ready (turbo_contents)
    **dict.fromkeys(PIT_STOPS, list),
    **dict.fromkeys(TURBO_LISTS, _turbo_list),
}
TURBO_NAMES = {TURBO_NEARBY: 'NEARBY', TURBO_POINTS: 'SESSION POINTS'}


def turbo_contents(contents, name, layout):
    """Section `name`'s rows for its Turbo `layout` from the app's `contents` {section name: rows}, with what its card
    shows beside them: a list its heading (the Standings the kind of event, the lap and the time left), Race progress
    the place, the Current lap its number, My laps the running lap. None where the section shows nothing."""
    rows = list(contents.get(name, []))
    lap = contents.get('lap', [])
    if layout == TURBO_LAPS:
        return _turbo_lap_times(contents)
    if not rows:
        return rows
    if layout in TURBO_SPEEDS:
        return _turbo_speed(contents)
    if layout in PIT_STOPS:
        return _turbo_stop(contents)
    if layout == TURBO_LIST:
        kind = contents.get('eventkind', [])
        title = kind[0].text if kind else 'RACE'
        if name == 'arenatimes':
            title, lap = arena_kind(title), [without_lap(row) for row in lap]
        if not lap:
            return [turbo_heading(title), *rows]
        # As in the concept: the event, the lap and the time left; the final lap too, the leader's lap not.
        where = _list_row(lap[0], 0, TURBO_LIST)
        right = '  '.join(part for part in (where.text, where.right) if part)
        tail = lap[0].tail if 'final' in lap[0].tail.lower() else ''
        return [turbo_heading(title, right, tail, lap[0].tail_color), *rows]
    if layout in TURBO_NAMES:
        # Under the rows Nearby cars keeps empty for cars not there, so the player's own row stays in its place.
        blank = next((i for i, row in enumerate(rows) if row.text.strip() or row.middle or row.flag), 0)
        return [*rows[:blank], turbo_heading(TURBO_NAMES[layout]), *rows[blank:]]
    if layout == TURBO_TILES and not rows[0].text.startswith(('Finished', 'Waiting')):
        return [*rows, *contents.get('place', [])]
    if name == 'current':
        number = lap_number(lap)
        note = f'lap {number}' if number else ''
        return [Row('CURRENT LAP', 'medium', right=rows[0].text, right_color=rows[0].color, tail=note)]
    if name == 'delta':
        if not rows[0].tail:  # 'vs best  -': no best lap yet
            return [Row('DELTA', 'medium', right='-', tail=rows[0].text.removesuffix('-').strip())]
        return [
            replace(_turbo_value(rows[0]), text='DELTA', tail_color='text')
        ]  # its colour on the number alone
    if name == 'fuelfinish':
        value = _turbo_value(rows[0])
        if value.tail in ('lap', 'laps'):
            value = replace(value, tail='laps short' if value.right[0] in '-\u2212' else 'laps to spare')
        return [value, *rows[1:]]
    return rows


def _turbo_lap_times(contents):
    """My laps' card: the running lap (the Current lap's), the best and the last; [] without any lap, as in the other
    styles."""
    running = contents.get('current', [])
    _lap, pairs = card_parts(contents.get('times', []))
    if not running and not pairs:
        return []
    found = {label: (value.removeprefix('lap').strip(), colour) for label, value, colour in pairs}
    if found.get('Best') == ('', 'text'):  # finished: the Current lap shows the best lap (race.race_sections)
        found['Best'] = (running[0].text, running[0].color) if running else ('-', 'text')
    elif running:
        found['Now'] = (running[0].text, running[0].color)
    shown = {name: found.get(name) or ('-', 'text') for name in ('Now', 'Best', 'Last')}
    return [
        Row(name.upper(), 'medium', right=value, right_color=colour)
        for name, (value, colour) in shown.items()
    ]


def tile_rows(rows, name=''):
    """`rows` as a Cockpit card's tiles (hud.TILES_LAYOUTS): each piece of a row's text and tail (split at ' - '
    and ' · ') a tile, its words as the label in capitals over its number: 'Lap 10/15  -  7:14 left' and
    ' · Leader 11' -> LAP 10/15, LEFT 7:14, LEADER 11; '+1.54' with ' vs best' -> VS BEST over +1.54. A piece of
    words only ('Spectating') goes on the next tile's label; a number with no words gets `name`."""
    tiles = []
    for row in rows:
        pieces = [(piece, row.color) for piece in _pieces(row.text)]
        tail = row.tail.strip(' ·-')
        if (
            tail and not any(_is_value(word) for word in tail.split()) and pieces
        ):  # words after a number: its label
            pieces[-1] = (f'{tail} {pieces[-1][0]}', pieces[-1][1])
        elif tail:
            colour = row.tail_color.partition('@')[0]  # without its fade in (the leader's lap): a tile whole
            pieces += [(piece, colour) for piece in _pieces(tail)]
        words = ''
        for piece, colour in pieces:
            label, value = _tile_parts(piece)
            if not value:
                words = f'{words} · {label}' if words else label
                continue
            label = f'{words} · {label}' if words and label else words or label or name
            tiles.append(Row(label.upper(), row.style, colour, right=value))
            words = ''
        if words:
            tiles.append(Row(words.upper(), row.style, row.color))
    return tiles


def _pieces(text):
    """A row's text split at its dashes and dots ('Lap 10/15  -  7:14 left' -> 'Lap 10/15', '7:14 left')."""
    return [
        piece.strip() for part in re.split(r'\s+-\s+', text) for piece in part.split('·') if piece.strip()
    ]


def _is_value(word):
    """Whether a word is a tile's value: a number, a time, or dashes for one not known yet ('-', '-:--.---')."""
    return any(ch.isdigit() for ch in word) or (word and set(word) <= set('-:.'))


def _tile_parts(piece):
    """(label, value) of a piece of text: its number (the word with a digit) and its other words; 'left' after
    the time left goes in front ('7:14 left' -> ('LEFT', '7:14'))."""
    words = piece.split()
    numbers = [word for word in words if _is_value(word)]
    if not numbers:
        return piece, ''
    value = numbers[0]
    label = ' '.join(word for word in words if word is not value)
    return label, value


def _penalty_row(row):
    """A Penalties row in Broadcast or Cockpit (hud.PENALTY_LAYOUTS): its title in capitals as the text and the
    seconds left at the right, its draining bar's share kept. 'SHORTCUT  2.3 s' -> 'SHORTCUT' ... '2.3 s'."""
    title, _gap, seconds = row.text.partition('  ')
    return replace(row, text=title.strip().upper(), right=seconds.strip(), centred=False)


def arena_kind(word):
    """The kind of event over the Arena standings: race.event_kind's `word`, but ARENA for move mode's preview, a race."""
    return 'ARENA' if word == 'RACE' else word


def without_lap(row):
    """The lap title `row` (race.lap_title_row) for an arena event, which has no laps (the user, 2026-12-23): 'Lap 1/5  -
    7:14 left' -> '7:14 left', 'Finished - 0 laps' -> 'Finished', without the leader's lap."""
    parts = row.text.removeprefix('Spectating  -  ').split('  -  ')
    kept = [part for part in parts if not part.startswith('Lap ')]
    text = 'Finished' if row.text.startswith('Finished') else '  -  '.join(kept)
    return replace(row, text=text, tail='')


def list_with_lap(contents, layout='', name='laptimes'):
    """The Standings' rows (`name`: the Arena standings') in a HUD style from the app's `contents` {section name: rows}: the Race progress
    row (the lap and the time left) on top, as in the concepts, then the Standings'. In Cockpit (COCKPIT_LIST)
    that row is its head bar (cockpit_head) and, with a yellow flag out near the player, the yellow band at the
    foot (YELLOW_BAND); a green flag only in the head bar's box, no band and no frame. In an arena event neither, in
    both Standings."""
    rows = list(contents.get(name, []))
    lap = contents.get('lap', [])
    if not (rows and lap):
        return rows
    kind = contents.get('eventkind', [])
    word = kind[0].text if kind else 'RACE'
    title = lap[0]
    if name == 'arenatimes':
        word, title = arena_kind(word), without_lap(title)
        if layout != COCKPIT_LIST:  # the kind of event in the lap's place
            title = replace(title, text='  -  '.join(part for part in (word, title.text) if part))
    if layout != COCKPIT_LIST:
        return [title, *rows]
    if name == 'arenatimes' or contents.get('noflags'):
        return [cockpit_head(title, word, flags=False), *rows]
    flag = contents.get('yellowflag', [])
    grid = bool(contents.get('onthegrid'))
    final = bool(contents.get('finallap'))
    head = cockpit_head(title, word, bool(flag), grid, final)
    return [head, *rows, yellow_band(flag)] if flag else [head, *rows]


# The Cockpit Standings' flag box at the right of its head bar (asked for by the user on 2026-12-09, from their
# ideas): (its text, the box's colour, the text's), the flags' colours in every colour choice.
FLAG_BOXES = {
    'green': ('GREEN FLAG', '#22c55e', '#06200f'),
    'yellow': ('YELLOW FLAG', '#ffd23f', '#2a2000'),
    'final': ('FINAL LAP', '#f2f4f7', '#0c0e13'),
    'finish': ('FINISH', '#f2f4f7', '#0c0e13'),
}
# A band row's own text: a line's height of capitals, unseen (a clear colour), narrower than any name; the window
# draws the band's words over it (Row.band_text).
BAND_ROOM = 'LAP'
BAND_INK = '#00000000'
YELLOW_BAND = Row(
    BAND_ROOM,
    'small',
    BAND_INK,
    band=FLAG_BOXES['yellow'][1],
    band_label=FLAG_BOXES['yellow'][0],
    band_ink=FLAG_BOXES['yellow'][2],
)
YELLOW_PLACE = re.compile(r'S(\d+)  ')  # a report's sector in the Yellow flag section (race.yellow_rows)


def yellow_band(rows):
    """The Cockpit Standings' yellow band from the Yellow flag section's `rows` (race.yellow_rows): YELLOW FLAG and
    where, once (asked for by the user on 2026-12-10, instead of YELLOW FLAG over and over): the heading's sector
    ('YELLOW  -  Sector 2' -> YELLOW FLAG  ·  SECTOR 2), or a hazard's own words with its car's sector from its
    report ('S2  name  stopped'); YELLOW FLAG alone where no sector is known."""
    if not rows:
        return YELLOW_BAND
    title, dash, place = rows[0].text.partition('  -  ')
    title = title.strip().upper()
    label = YELLOW_BAND.band_label if title == 'YELLOW' else title
    if dash:
        where = place.strip().upper()
    else:
        found = YELLOW_PLACE.match(rows[1].text) if len(rows) > 1 else None
        where = f'SECTOR {found[1]}' if found else ''
    return replace(YELLOW_BAND, band_label=f'{label}  ·  {where}' if where else label)


def cockpit_head(row, kind, yellow=False, grid=False, final=False, flags=True):
    """The Cockpit Standings' head bar from the Race progress row: at its left the kind of event (race.event_kind), a
    bar, the lap, the time left and the leader's lap as the row has them, in capitals; at its right the flag on its box:
    FINISH once the race is over, YELLOW FLAG with a yellow flag near the player, FINAL LAP on the final lap (`final`,
    race.on_final_lap; asked for by the user on 2026-12-15), else GREEN FLAG once the lights are out; on the grid (`grid`, race.LapState.before_lights_out) no box (asked for by the user on 2026-12-09).
    Without `flags` (an arena event, which is not run under any: the user, 2026-12-31) only FINISH. The window
    draws them (Row.band_text): the row's own text is only room (BAND_ROOM), so the head never widens the columns under
    it."""
    lap, _dash, left = row.text.rpartition('  -  ')
    if not (left.endswith(' left') or left == 'time is up'):
        lap, left = row.text, ''
    lap = lap.removeprefix('Spectating  -  ').replace('  -  ', ' · ')
    if row.text.startswith('Finished'):
        flag = 'finish'
    elif not flags:
        flag = None
    elif yellow:
        flag = 'yellow'
    else:
        flag = None if grid else 'final' if final else 'green'
    tail = '' if flag == 'final' else row.tail  # the lap title's own "Final lap": once is enough
    words = kind + (f'  |  {lap}' if lap else '') + (f'  ·  {left}' if left else '') + tail
    label, box, ink = FLAG_BOXES[flag] if flag else ('', BAND_INK, BAND_INK)
    return Row(
        BAND_ROOM, 'small', BAND_INK, band=box, band_text=words.upper(), band_label=label, band_ink=ink
    )


HEAD_MORE = (
    'head'  # Row.band of the Cockpit head bar's second line (split_head): drawn with the head, in its strip
)
HEAD_MORE_ROOM = Row(BAND_ROOM, 'small', BAND_INK, band=HEAD_MORE)  # its room in the samples
HEAD_SPLIT = '  ·  '  # where the head's words go on to its second line: after the lap, before the time left


def split_head(rows):
    """The Cockpit Standings' `rows` (list_with_lap) with their head bar on two lines: the kind of event and the lap on
    the first, beside the flag's box, the time left and the leader's lap on a row of their own under it (HEAD_MORE),
    the box over both. Always (asked for by the user on 2026-12-12; from 2026-12-10 only for a Standings too narrow
    for its words on one line, where they shrank to a speck with three-letter names): the words stay large and the
    Standings keeps its width. Unchanged where there is nothing to split."""
    head = rows[0] if rows else None
    if head is None or not head.band or head.band == HEAD_MORE or HEAD_SPLIT not in head.band_text:
        return rows
    first, _split, rest = head.band_text.partition(HEAD_SPLIT)
    more = Row(BAND_ROOM, head.style, BAND_INK, band=HEAD_MORE, band_text=rest)
    return [replace(head, band_text=first), more, *rows[1:]]


def yellow_rows(rows):
    """The yellow flag's rows in Cockpit (COCKPIT_YELLOW): its heading as a head bar ('YELLOW  -  Sector 2' ->
    SECTOR 2 at the left, YELLOW FLAG on the yellow box at the right; a heading without a place all on the box),
    the reports under it in the text's colour, not the dark ink of the yellow box."""
    if not rows:
        return []
    title, dash, place = rows[0].text.partition('  -  ')
    title = title.strip().upper()
    label = title if 'FLAG' in title else f'{title} FLAG'
    _label, box, ink = FLAG_BOXES['yellow']
    head = Row(
        BAND_ROOM,
        'small',
        BAND_INK,
        band=box,
        band_text=place.strip().upper() if dash else '',
        band_label=label,
        band_ink=ink,
    )
    return [head, *(replace(row, color='text', centred=False) for row in rows[1:])]


def _list_row(row, index, layout):
    """A Standings row in a list layout (LIST_LAYOUTS): the lap row on top (a title, first) as a header,
    the lap at the left and the time left at the right, in capitals; with badges, a driver's position
    taken out of the text into Row.badge, the text keeping BADGE_ROOM for it; Minimal's in capitals."""
    if row.band:
        return row  # the Cockpit head bar and yellow band, made ready (list_with_lap)
    if index == 0 and row.style == 'title':
        lap, _dash, left = row.text.rpartition('  -  ')
        if not (left.endswith(' left') or left == 'time is up'):  # no time left: all of it at the left
            lap, left = row.text, ''
        lap = lap.replace('  -  ', ' · ')  # 'Spectating  -  Lap 3/10'
        return replace(
            row,
            text=lap.upper(),
            style='small',
            color='accent',
            right=left.upper(),
            right_color='text',
            across=True,  # over the columns, never cut at them (Row.across)
        )
    if layout == MINIMAL_LIST:
        row = _capital_row(row)
    position = position_part(row.text)
    if layout in BADGE_LAYOUTS and position:
        return replace(
            row, text=BADGE_ROOM + row.text[len(position) :].lstrip(), badge=position.strip().rstrip('.')
        )
    return row


def _split_status_row(row):
    """A Vehicle status row in the Broadcast layout (BROADCAST_STATUS), as in the concept: its name at the left,
    the value and what follows it at the right in one colour (the value's, or the note's where the value
    is plain), its bar kept. 'Fuel 62.0%' + '  ~9.9 laps' -> 'Fuel' ... '62.0%  ~9.9 laps'."""
    name, _space, rest = row.text.partition(' ')
    if not rest:
        return row
    value, _gap, after = rest.partition('  ')
    note = (after + row.tail).strip()
    colour = row.color if row.color != 'text' or not note else (row.tail_color if row.tail else row.color)
    shown = f'{value.strip()}  {note}' if note else value.strip()
    return replace(row, text=name, color='text', tail='', right=shown, right_color=colour)


def tab_row(row):
    """A Broadcast Pro telemetry row (TELEMETRY_LAYOUTS): its name in capitals for its slanted tab at the left, the
    value and what follows it at the right (_split_status_row). 'Fuel 62.0%' -> 'FUEL' ... '62.0%'. A row with no
    value after its name stays as it is."""
    split = _split_status_row(row)
    return replace(split, text=split.text.upper()) if split.right else row


def clock_row(row):
    """The Clock in Broadcast Pro (BROADCAST2_CLOCK): LOCAL on its tab, the time (and anything after it) at the right
    in its colour. A row with no text stays empty."""
    if not row.text:
        return row
    return replace(
        row, text=CLOCK_LABEL, color='text', tail='', right=row.text + row.tail, right_color=row.color
    )


def _capital_row(row):
    """A Standings row in the Minimal layout (MINIMAL_LIST): a driver's name in capitals after the
    position (' 1. Ada Example' -> ' 1. ADA EXAMPLE'), a heading's column names in capitals; the
    rest (times, gaps, colours, tags) as it comes."""
    position = position_part(row.text)
    if position:
        return replace(row, text=position + row.text[len(position) :].upper())
    if row.style == 'small' and row.color == 'accent':  # the column headings
        return replace(
            row,
            text=row.text.upper(),
            right=row.right.upper(),
            middle=row.middle.upper(),
            lead=row.lead.upper(),
            overall=row.overall.upper(),
            standing=row.standing.upper(),
        )
    return row


def _title_row(row):
    """A banner's row with its title in a block (BROADCAST_FASTEST): 'Fastest Lap  -  Name' ->
    'FASTEST LAP    Name', from the left; the time after it kept. The title is title_of."""
    title, dash, name = row.text.partition('  -  ')
    if not dash:
        return row
    return replace(row, text=f'{title.upper()}{TITLE_GAP}{name}', centred=False)


def banner_rows(rows):
    """A banner's rows as one with its title first (COCKPIT_BANNER, title_of finds it): 'New Race Leader  -  Name'
    -> 'NEW RACE LEADER    Name'; on several rows the first is the title and the last follows it, those between
    left out ('Battle for P2', 'Possible Overtake', 'A  vs  B' -> 'BATTLE FOR P2    A  vs  B': the user, 2026-12-09,
    the title says it is a battle)."""
    if len(rows) == 1:
        title, dash, name = rows[0].text.partition('  -  ')
        return (
            [replace(rows[0], text=f'{title.upper()}{TITLE_GAP}{name}', centred=False)]
            if dash
            else list(rows)
        )
    if not rows:
        return []
    first, last = rows[0], rows[-1]
    return [
        replace(
            last,
            text=f'{first.text.upper()}{TITLE_GAP}{last.text}',
            centred=False,
        )
    ]


def broadcast2_banner_rows(rows):
    """A Broadcast Pro banner's rows as one (BROADCAST2_BANNER), its title first for the slanted block (title_of
    finds it), nothing left out: 'Fastest Lap  -  Name' with its time -> 'FASTEST LAP    Name' and the time; 'Watching',
    'P20  Name' -> 'WATCHING    P20  Name'; 'Battle for P2', 'Possible Overtake', 'A  vs  B' -> 'BATTLE FOR P2    A  vs
    B' with POSSIBLE OVERTAKE after it in its own colour (the Cockpit banners leave that middle row out)."""
    if not rows:
        return []
    if len(rows) == 1:
        title, dash, name = rows[0].text.partition('  -  ')
        if not dash:
            return list(rows)
        return [replace(rows[0], text=f'{title.upper()}{TITLE_GAP}{name}', centred=False)]
    first, middle, last = rows[0], rows[1:-1], rows[-1]
    row = replace(last, text=f'{first.text.upper()}{TITLE_GAP}{last.text}', centred=False)
    if middle and not last.tail:
        row = replace(
            row, tail='  ' + ' · '.join(part.text.upper() for part in middle), tail_color=middle[0].color
        )
    return [row]


def _leader_rows(row):
    """The leader banner's row in two (BROADCAST_LEADER, MINIMAL_LEADER): 'New Race Leader  -  Name' ->
    the title small in capitals in the accent, then the name in capitals at the banner's size, both in the
    middle (Broadcast draws them from the left, after its P1 block). A row without the dash stays."""
    title, dash, name = row.text.partition('  -  ')
    if not dash:
        return [row]
    return [
        Row(title.upper(), 'small', 'accent', centred=True),
        replace(row, text=name.upper(), centred=True),
    ]


def position_part(text):
    """The position at the start of a list row's text, with its padding (' 1. Name' -> ' 1.'), or ''
    where it starts with none: what the Cockpit Standings put on a badge in the class colour."""
    head, dot, _rest = text.partition('. ')
    return head + dot.strip() if dot and head.strip().isdigit() else ''


def title_of_text(rows):
    """Whether laid banner `rows` start with a title (title_of)."""
    return bool(rows) and bool(title_of(rows[0]))


def title_of(row):
    """The title at the start of a row laid out by _title_row ('FASTEST LAP'), or ''."""
    title, gap, _name = row.text.partition(TITLE_GAP)
    return title if gap else ''


@functools.lru_cache(maxsize=128)
def laid_out(section, layout):
    """`section` with its samples laid out in `layout`, and the layout named in it: what its box is
    sized and drawn by. The section itself (the app's) is left as it is."""
    if not layout:
        return section
    samples = tuple(tuple(laid_out_rows(sample, layout)) for sample in section.samples)
    if layout == MINIMAL_SPEED:
        # Room for the running lap at the right (speed_with_lap), and the rev lights above the gear (the
        # window paints them there), not below the text.
        samples = tuple((*sample, LAP_SAMPLE) for sample in samples)
        return replace(section, samples=samples, level=False, layout=layout)
    if layout == COCKPIT_RING:
        if not any(row.style == 'big' and not row.slot for row in section.samples[0]):
            return section  # no gear, no revs: the speed as it comes
        return replace(section, samples=samples, level=False, layout=layout)
    if layout == COCKPIT_YELLOW:  # no yellow box behind it: the style's dark card
        return replace(section, samples=samples, layout=layout, background='')
    if layout in (
        TURBO_CARD,
        TURBO_TILES,
        TURBO_LISTS[0],
        *TURBO_NAMES,
        TURBO_BANNER,
        TURBO_NAME,
        *TURBO_SPEEDS,
        *PIT_STOPS,
    ):
        return _turbo_section(section, samples, layout)
    if layout in LIST_LAYOUTS:
        heading = ARENA_LAP_SAMPLE if section.name == 'arenatimes' else LIST_LAP_SAMPLE
        head = (
            cockpit_head(LIST_LAP_SAMPLE, 'HOTLAP', True)  # only room: the head never widens the Standings
            if layout == COCKPIT_LIST
            else laid_out_rows([heading], layout)[0]
        )
        # Room for the yellow band at the foot, which an arena event has not.
        band = (YELLOW_BAND,) if layout == COCKPIT_LIST and section.name != 'arenatimes' else ()
        # Room for the head bar's second line (split_head) too: the box fitted to the rows (hud.first_rows) is
        # measured by as many samples as it has rows.
        more = (HEAD_MORE_ROOM,) if layout == COCKPIT_LIST else ()
        samples = tuple((head, *more, *sample, *band) for sample in samples)
        return replace(section, samples=samples, layout=layout)
    if layout in BAR_LAYOUTS:
        # Room for the running lap and the delta (speed_with_lap); the rev lights in the bar (the window
        # paints them beside the gear), not below the text.
        samples = tuple((*sample, LAP_SAMPLE, DELTA_SAMPLE) for sample in samples)
        return replace(section, samples=samples, level=False, layout=layout)
    return replace(section, samples=samples, layout=layout)


def _turbo_section(section, samples, layout):
    """laid_out for the Turbo style where its rows come with more than the section's own (turbo_contents), or its box
    differs: a heading's room over a list, its cards with the labels the app gives them, no solid box."""
    if layout in TURBO_CARDS:
        if section.name == 'lap':
            samples = ((*_turbo_tiles([Row('Lap 13/13  -  21:00 left', 'title'), PLACE_SAMPLE]),),)
        elif layout in TURBO_SPEEDS:
            geared = any(row.style == 'big' for row in section.samples[0])
            samples = (TURBO_DASH_SAMPLE if geared else TURBO_DASH_SAMPLE[1:],)
        elif layout in PIT_STOPS:
            samples = (TURBO_STOP_SAMPLE,)
            section = replace(section, car=False)  # it is in the card
        elif section.name in TURBO_CARD_SAMPLES:
            samples = ((TURBO_CARD_SAMPLES[section.name],),)
        return replace(section, samples=samples, layout=layout, background='', level=False)
    if layout == TURBO_LIST and section.name == 'arenatimes':
        head = turbo_heading('INFILTRATION', '21:00 LEFT')
    elif layout == TURBO_LIST:
        head = turbo_heading('HOTLAP', 'LAP 13/13  21:00 LEFT')
    else:
        head = turbo_heading(TURBO_NAMES[layout])
    samples = tuple((head, *sample) for sample in samples)
    spacing = section.spacing + min(max((2.25 - section.spacing) * 0.68, 0.0), TURBO_LIST_SPACING)
    return replace(
        section,
        samples=samples,
        layout=layout,
        spacing=spacing,
        room_above=TURBO_ROOM,
        room_below=TURBO_ROOM_BELOW,
    )


TURBO_ROOM = (
    8.0  # over a Turbo list's heading and under its last row (Section.room_above), clear of the cut corners
)
TURBO_ROOM_BELOW = 20.0  # under its last row: half a row and the line under it, then the concepts' free strip
TURBO_LIST_SPACING = (
    0.85  # more room between a Turbo list's rows, less where the player's own line spacing is wide
)
TURBO_DASH_SAMPLE = (
    Row('GEAR', 'medium', right='4'),
    Row('KM/H', 'medium', right='154'),
    Row('LAP', 'medium', right='0:00.0', right_color='accent'),
    Row('FUEL', 'medium', right='62.0%', tail='~9.9 LAPS'),
    Row('FINISH', 'medium', right='+4.8', right_color='ahead'),
)
TURBO_STOP_SAMPLE = (
    Row('PIT STOP', 'medium', right='14.2', tail='READY IN 7.6s', tail_color='lift'),
    Row('STOPPED', 'medium', right='6.0'),
    Row('LANE', 'medium', right='box'),
    Row(
        'FUEL', 'medium', right='62.0%', tail='full in 7.6s', tail_color='lift', level=(0.6, 'ahead', 'fuel')
    ),
    Row(
        'HEALTH',
        'medium',
        right='78%',
        tail='repaired in 4.4s',
        tail_color='lift',
        level=(0.8, 'ahead', 'health'),
    ),
)
PLACE_SAMPLE = Row('Place 20/20', 'small', 'accent')
TURBO_CARD_SAMPLES = {
    'current': Row('CURRENT LAP', 'medium', right='0:00.000', tail='lap 13'),
    'delta': Row('DELTA', 'medium', right='+00.00', tail='vs best'),
}


def _status_rows(row):
    """A Vehicle status row in the Minimal layout: its name (upper case) at the left and its value at the
    right in the row's colour, its bar under them, then what follows the value (laps, the damage) at
    the right, smaller, in its own colour. 'Health 78%' + '  less downforce' -> 'HEALTH ... 78%' and
    'less downforce'."""
    name, _space, rest = row.text.partition(' ')
    value, _gap, after = rest.partition('  ')
    note = (after + row.tail).strip()
    head = replace(
        row,
        text=name.upper(),
        color='text',
        tail='',
        right=value.strip(),
        right_color=row.color,
    )
    if not note:
        return [head]
    colour = row.tail_color if row.tail else row.color
    return [head, Row('', 'small', right=note, right_color=colour)]


def _gauge_row(row):
    """A Vehicle status row as a Cockpit gauge card: its name as the text, its value at the right in the
    row's colour (inside the ring), what follows the value as the tail in its own colour (the note
    under the name), its bar kept (the ring). 'Health 78%' + '  less downforce' -> 'Health', '78%',
    'less downforce'."""
    name, _space, rest = row.text.partition(' ')
    value, _gap, after = rest.partition('  ')
    note = (after + row.tail).strip()
    value = value.strip()
    if not row.level and ' ' in value:  # no ring (fuel to finish): the number big, its unit below
        value, _space, unit = value.partition(' ')
        note = f'{unit} {note}'.strip()
    return replace(
        row,
        text=name,
        color='text',
        right=value,
        right_color=row.color,
        tail=note,
        tail_color=row.tail_color if row.tail else row.color,
    )


LAP_SAMPLE = Row('0:00.000', 'big', slot=LAP_SLOT)  # the running lap's room in the Minimal speed


def _speed_rows(rows):
    """The speed in the Minimal layout (hud.speed_row_box): its rows as they come, the unit in capitals;
    the running lap's row, where the app adds it (speed_with_lap), kept."""
    return [replace(row, tail=row.tail.upper()) if row.tail and row.slot != LAP_SLOT else row for row in rows]


DELTA_SAMPLE = Row('+00.00', 'big', slot=BAR_DELTA_SLOT)  # the delta's room in the Broadcast bar


def times_contents(contents, layout):
    """My laps' rows for its layout from the app's `contents`: in the Cockpit card (COCKPIT_LAPS) one row a lap, its
    name as the text and its time at the right in its colour, in the card's order (Current, Best, Last, Fastest:
    two by two); a lap not there yet as NO_LAP. Else My laps' own rows. Without any lap (no race, before one) none, so
    the card is not shown, as My laps in the other styles (reported by the user on 2026-12-10: it showed before the
    race, four dashes)."""
    if layout != COCKPIT_LAPS:
        return list(contents.get('times', []))
    if not any(contents.get(name) for name in ('times', 'current', 'fastestlap')):
        return []
    running = contents.get('current', [])
    _lap, pairs = card_parts(contents.get('times', []))
    found = {label: (value, colour) for label, value, colour in pairs}
    if running:
        found['Current'] = (running[0].text, running[0].color)
    fastest = contents.get('fastestlap', [])
    if fastest:
        label, _space, value = fastest[0].text.partition(' ')
        found[label] = (value, fastest[0].color)
    return [
        Row(
            name,
            'medium',
            right=found.get(name, (NO_LAP, 'text'))[0],
            right_color=found.get(name, (NO_LAP, 'text'))[1],
        )
        for name in LAPS_NAMES
    ]


NO_LAP = '-:--.---'  # a lap not there yet: as long as a time (a lone dash sat oddly: the user, 2026-12-23)
LAPS_NAMES = ('Current', 'Best', 'Last', 'Fastest')  # the Cockpit My laps card's, two by two


def speed_contents(contents, layout):
    """The speed's rows for its layout from the app's `contents`: the Minimal speed and the Broadcast bar with the
    running lap (and the bar with the delta: speed_with_lap); the Cockpit card with the running lap and the fuel
    for its strip (FUEL_SLOT), coloured as the Fuel section's bar is, and the fuel to finish at its right end
    (FINISH_SLOT, in its own colour: the user, 2026-12-09); else the speed's own rows."""
    if layout in (MINIMAL_SPEED, *BAR_LAYOUTS):
        return speed_with_lap(contents, delta=layout in BAR_LAYOUTS)

    if layout != COCKPIT_RING:
        return list(contents.get('speed', []))
    rows = speed_with_lap(contents)
    fuel = contents.get('fuel', [])
    if rows and fuel:
        level = contents.get('levels', {}).get('fuel')
        colour = level[1] if isinstance(level, tuple) and len(level) == 2 else 'text'
        rows.append(replace(fuel[0], slot=FUEL_SLOT, color=colour, centred=False))
        finish = contents.get('fuelfinish', [])
        if finish:
            rows.append(replace(finish[0], slot=FINISH_SLOT, centred=False))
    return rows


def speed_with_lap(contents, delta=False):
    """The Minimal speed's rows from the app's `contents` {section name: rows}: the speed's, and the
    running lap's (the Current lap section's first row) at its right, marked by its slot (hud.LAP_SLOT).
    With `delta` (the Broadcast bar), the Delta to best's number too (hud.BAR_DELTA_SLOT), '-' in white
    without a best lap yet. Where the delta bar's view is there ('deltaview', race.DeltaBarView), its colour and
    number: they turn only once the delta has truly gone the other way, and ease (reported by the user on
    2026-12-07: the block changed colour fast, undecided, as the delta bar did before it was made steady)."""
    rows = list(contents.get('speed', []))
    lap = contents.get('current', [])
    if rows and lap:
        rows.append(replace(lap[0], slot=LAP_SLOT, tail='', centred=False))
    if rows and delta:
        shown = contents.get('delta', [])
        view = contents.get('deltaview')
        if shown and shown[0].tail and view is not None:
            colour = blend(BAR_DELTA_GREEN, BAR_DELTA_RED, (view.trend + 1) / 2)
            rows.append(
                replace(shown[0], text=view.text, color=colour, slot=BAR_DELTA_SLOT, tail='', centred=False)
            )
        elif shown and shown[0].tail:  # the number, with ' vs best' after it
            rows.append(replace(shown[0], slot=BAR_DELTA_SLOT, tail='', centred=False))
        else:
            rows.append(Row('-', 'big', slot=BAR_DELTA_SLOT))
    return rows


def row_bands(lines, cap_height):
    """[(top, bottom)] of each line's band, for the Broadcast style's row lines and marks: from
    halfway up the gap above it to halfway down the gap below. A class line (.rule) between two
    rows keeps clear of both bands: the room above a class's first row (hud.RULE_GAP) is left
    between them, the line in its middle (the user, 2026-12-07: the watched driver's band overlapped
    the line). `cap_height(size)` gives a capital's height. Each line needs .baseline, .size and
    .rule (hud.hud_lines)."""
    bands = []
    for index, line in enumerate(lines):
        top_of = line.baseline - cap_height(line.size)
        if index:
            above = lines[index - 1]
            top = (above.baseline + top_of) / 2
        else:
            top = top_of - line.size * 0.35
        if line.rule:
            top = max(top, line.baseline - RULE_MIDDLE * line.size)
        if index + 1 < len(lines):
            below = lines[index + 1]
            bottom = (line.baseline + below.baseline - cap_height(below.size)) / 2
            if below.rule:
                bottom = min(bottom, rule_height(below) - RULE_GAP / 2 * below.size)
        else:
            bottom = line.baseline + line.size * 0.35
        bands.append((top, bottom))
    return bands


CARD_FULL_LEAST = 56  # a Cockpit delta bar this tall (pixels) or more shows the whole card
CARD_SHARE = 0.3  # the box's height for the whole card, as a share of its width (the app sizes it so)


def card_parts(rows):
    """The Cockpit delta card's texts from the Current lap's and My laps' rows (as the race makes them):
    (running lap, [(label, value, colour), (label, value, colour)] for the last and best lap). Either may
    be missing (None, or fewer pairs); colours are the rows' own, so the lap colours stay."""
    lap, pairs = None, []
    for row in rows:
        if row.style == 'big' and lap is None:
            lap = (row.text, row.color)
        elif row.style == 'medium':
            for text, colour in ((row.text, row.color), (row.tail, row.tail_color)):
                label, _space, value = text.strip().partition(' ')
                if label:
                    pairs.append((label, value, colour))
    return lap, pairs[:2]


def card_rows(contents):
    """The rows the Cockpit delta card shows besides the delta, from the sections' contents
    ({section: rows}): the Current lap's and My laps', as those sections have them, and the Race progress
    title (the lap's number, for the Cockpit pills: pill_parts)."""
    return [*contents.get('current', []), *contents.get('times', []), *contents.get('lap', [])[:1]]


def lap_seconds(text):
    """A lap time as TurboHUD writes it ('1:22.935', '58.120') in seconds; None for anything else ('-:--.---')."""
    minutes, _colon, seconds = text.strip().rpartition(':')
    try:
        whole = float(seconds) + (int(minutes) * 60 if minutes else 0)
    except ValueError:
        return None
    return whole if whole >= 0 else None


def lap_number(rows):
    """The lap's number from the Race progress title among `rows` ('Lap 10/15  -  7:14 left' -> 10), or None."""
    for row in rows:
        if row.style == 'title':
            words = row.text.split()
            for index, word in enumerate(words[:-1]):
                if word == 'Lap':
                    number = words[index + 1].partition('/')[0]
                    return int(number) if number.isdigit() else None
    return None


@dataclass(frozen=True)
class PillParts:
    """The Cockpit delta bar's top pill (asked for by the user on 2026-12-09, from their ideas): the lap's number,
    its time in its colour, and, for the last lap, how far it was off the best ('+1.37'; '' for the best itself)."""

    number: int | None
    time: str
    colour: str
    gap: str


def pill_parts(rows):
    """The top pill from the card's rows (card_rows): the last lap with its number and its gap to the best lap
    where a last lap is there, else the running lap with this lap's number; None with neither."""
    number = lap_number(rows)
    lap, pairs = card_parts(rows)
    times = {label: (value, colour) for label, value, colour in pairs}
    last, best = times.get('Last'), times.get('Best')
    if last is not None and lap_seconds(last[0]) is not None:
        gap = ''
        if best is not None and lap_seconds(best[0]) is not None:
            off = lap_seconds(last[0]) - lap_seconds(best[0])
            gap = f'+{off:.2f}' if off >= 0.005 else ''
        return PillParts(number - 1 if number and number > 1 else None, last[0], last[1], gap)
    if lap is not None:
        return PillParts(number, lap[0], lap[1], '')
    return None


PILL_TOP, PILL_BAR, PILL_DELTA = 0.27, 0.19, 0.4  # the three pills' heights, as shares of the box's
PILL_TEXT = 0.6  # a pill's digits, as a share of its height


@dataclass(frozen=True)
class PillsLayout:
    """Where the Cockpit delta bar's three pills go in a box from (0, 0): (top, height) of each; the top pill
    and the delta's are as wide as their text, in the middle; the bar is as wide as the box less `side`."""

    top: tuple  # the last lap's pill; None in a box too short for it
    bar: tuple
    delta: tuple
    side: float


def pills_layout(width, height, full=True):
    """The PillsLayout in a box `width` x `height`: with `full`, the three pills one under another (the last
    lap, the bar, the delta), else the bar and the delta only, sharing the height."""
    shares = (PILL_TOP, PILL_BAR, PILL_DELTA) if full else (0.0, PILL_BAR / (PILL_BAR + PILL_DELTA), 0.0)
    if not full:
        shares = (0.0, shares[1] * 0.92, (1 - shares[1]) * 0.92)
    gap = height * (1 - sum(shares)) / (3 if full else 1)
    y, places = (gap / 2 if full else 0.0), []
    for share in shares:
        if share:
            places.append((y, height * share))
            y += height * share + gap
        else:
            places.append(None)
    side = max(2.0, min(width * 0.02, 8.0))
    return PillsLayout(places[0], places[1], places[2], side)


MINIMAL_DELTA_SHARE = 0.24  # the Minimal delta with LAST and BEST under it: its height, a share of its width
CARD_STYLES = {'cockpit': CARD_SHARE, 'minimal': MINIMAL_DELTA_SHARE}  # delta bars with the laps beside


def card_height(width, height, style='cockpit'):
    """The delta bar's height for the whole Cockpit card (or the Minimal delta with LAST and BEST under
    it) in a box `width` wide: at least that style's share of its width; taller ones stay."""
    return max(height, round(width * CARD_STYLES.get(style, CARD_SHARE)))


def needs_card_room(changed, own_style):
    """Whether the delta bar's box is to be made tall enough for its card (card_height) after a style change: only
    where its own style changed. `changed`: the section given a style of its own, None for the global one, which a
    delta bar with its own (`own_style`) does not follow. Any other change left a box the player had made lower
    (reported by the user on 2026-12-26: it grew as My laps got another style)."""
    return own_style is None if changed is None else changed == 'deltabar'


def card_room_height(width, height, style, grown=None):
    """The delta bar's height as it gets `style`, in a box `width` x `height`: (it, what to remember for the next
    change). In a style with a card, room for that (card_height); in another, or one that needs less, the height it
    had before it grew (`grown`, as remembered: width, height before, height after), unless the box was sized
    since (the user, 2026-12-26: trying styles left it taller and taller)."""
    before = grown[1] if grown is not None and grown[::2] == (width, height) else height
    after = card_height(width, before, style) if style in CARD_STYLES else before
    return after, ((width, before, after) if after != before else None)


def minimal_delta_layout(height):
    """(delta's size, its baseline, line top, line thickness, laps' size, their baseline) of the Minimal
    delta bar `height` tall with LAST and BEST under it (as in the concept): the delta big, the thin line
    under it, the laps below."""
    size = max(8, round(height * 0.46))
    baseline = height * 0.5
    top, thick = line_band(height * 0.6, height * 0.1)
    small = max(7, round(height * 0.2))
    return size, baseline, top, thick, small, height - max(3.0, height * 0.08)
