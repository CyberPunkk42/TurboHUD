"""HUD styles (asked for by the user on 2026-12-06, from the concepts on the design canvas): Classic,
TurboHUD's own look, and three modern ones a player can mix, any section in any of them. A style is
how a section is drawn, never what it shows: its font, the panel behind it, how its text stands out,
how its bars, delta bar and banner look.

- Broadcast: a TV graphic. Dark navy slabs with square corners, Barlow Condensed, an accent strip
  behind a heading row, segmented bars.
- Cockpit: a car's dashboard. Rounded dark cards with a thin light edge, Inter (JetBrains Mono for
  the delta), pill-shaped bars.
- Minimal: no panels. Rajdhani with a soft shadow, thin line bars, rev lights as dots.

Settings.hud_style is the global style; a section's own (SectionPlace.style) wins over it. The
fonts ship in assets/fonts. Drawing is in turbohud.overlay (painter.styled); this module holds no Qt.
"""

from dataclasses import dataclass

CLASSIC = 'classic'


@dataclass(frozen=True)
class Style:
    name: str  # its key in settings.json
    label: str  # how the lists name it
    family: str = ''  # its font, where the section has none of its own; '' the global one
    numbers: str = ''  # the delta bar's digits in this font; '' the style's
    panel: tuple = ()  # (r, g, b, a) of the box behind the whole section, always shown; () none
    radius: float = 6.0  # the panel's corners, in pixels
    edge: tuple = ()  # (r, g, b, a) of a 1 px line round the panel; () none
    # How text stands out: 'outline' (TurboHUD's dark edge), 'plain' (on its panel, no edge needed) or
    # 'shadow' (a faint dark edge, softer than the outline).
    text: str = 'outline'
    bars: str = 'classic'  # level, pedal and sector bars: 'classic', 'segments', 'pill' or 'line'
    header: bool = False  # an accent strip behind a section's heading row (its first, a title)
    accent: str = ''  # '#rrggbb': the strip's and the banners' colour; '' none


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
        numbers='JetBrains Mono',
        panel=(12, 14, 19, 190),
        radius=14.0,
        edge=(255, 255, 255, 26),
        text='plain',
        bars='pill',
        accent='#3ba7ff',
    ),
    'minimal': Style('minimal', 'Minimal', family='Rajdhani', text='shadow', bars='line', accent='#ffd23f'),
}
STYLE_NAMES = tuple(STYLES)
STYLE_TIPS = {  # what each looks like, for the lists' tooltips
    CLASSIC: "TurboHUD's own look: outlined text right over the game",
    'broadcast': 'Like a TV race graphic: dark slabs, condensed letters, segmented bars',
    'cockpit': "Like a car's dashboard: rounded dark cards, pill-shaped bars",
    'minimal': 'No boxes: clean letters with a soft shadow, thin line bars',
}
SHADOW_OUTLINE = '#00000078'  # the Minimal style's text edge: TurboHUD's outline, faint

SEGMENTS = 10  # a Broadcast bar's cells, and the Minimal rev lights' dots
SEGMENT_GAP = 0.25  # the room between two cells, as a share of a cell's width
LINE_SHARE = 0.4  # a Minimal bar's line, as a share of the bar's height (at least LINE_LEAST)
LINE_LEAST = 2.0
CARD_INSET = 0.12  # the Cockpit delta bar's track: this share of the box's height in from its edges
CARD_TRACK = 0.2  # and this share of its height thick


def style_value(value):
    """A style's name from a file, or None where it names none (the global style)."""
    return value if isinstance(value, str) and value in STYLES else None


def style_of(own, hud_style=CLASSIC):
    """The Style a section is drawn in: its own (`own`, a name or None), else the global one."""
    return STYLES.get(own) or STYLES.get(hud_style) or STYLES[CLASSIC]


def section_family(own_family, style):
    """The font a section is drawn in, for painter.using: its own (`own_family`, '' the system's),
    else its style's, else None for the global one."""
    if own_family is not None:
        return own_family
    return style.family or None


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


def card_track(width, height):
    """The Cockpit delta bar's track (x, y, width, height) along the bottom of its card, and the
    room above it for the digits (top, height)."""
    inset = max(4.0, height * CARD_INSET)
    thick = max(4.0, height * CARD_TRACK)
    side = max(inset, min(width * 0.06, 16.0))
    top = height - inset - thick
    return (side, top, width - 2 * side, thick), (inset * 0.5, max(top - inset, 1.0))
