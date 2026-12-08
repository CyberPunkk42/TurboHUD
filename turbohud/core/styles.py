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

import functools
from dataclasses import dataclass, replace

from turbohud.core.hud import (
    BAR_DELTA_SLOT,
    BAR_LAYOUT,
    BROADCAST_PENALTY,
    COCKPIT_PENALTY,
    FASTEST_LAYOUT,
    GAUGE_LAYOUTS,
    GAUGES_LAYOUT,
    GAUGES_STACKED,
    LAP_SLOT,
    LEADER_LAYOUT,
    PENALTY_LAYOUTS,
    RING_LAYOUT,
    RULE_GAP,
    RULE_MIDDLE,
    SPEED_ROW_LAYOUT,
    Row,
    blend,
    rule_height,
)

# The Broadcast bar's VS BEST block: green while gaining, red while losing, the delta bar's colours (painter.AHEAD_COLOR
# and BEHIND_COLOR), fading over as its trend turns (race.DeltaBar).
BAR_DELTA_GREEN, BAR_DELTA_RED = '#5ee07a', '#ff6b6b'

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
    """The Style a section is drawn in: its own (`own`, a name or None), else the global one; its panel at
    the tint strength chosen (set_tint_strength)."""
    return _at_strength(STYLES.get(own) or STYLES.get(hud_style) or STYLES[CLASSIC], _tint[0])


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
    strength = _tint[0] if strength is None else strength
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


def segment_shares(fill, count=SEGMENTS):
    """How much of each of a segmented bar's `count` cells is lit at `fill` (0 to 1), each 0 to 1: the
    cells before the last lit one whole, that one in part, so the bar drains smoothly rather than a cell at
    a time (asked for by the user on 2026-12-08 for Car status)."""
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


def card_track(width, height):
    """The Cockpit delta bar's track (x, y, width, height) along the bottom of its card, and the
    room above it for the digits (top, height)."""
    inset = max(4.0, height * CARD_INSET)
    thick = max(4.0, height * CARD_TRACK)
    side = max(inset, min(width * 0.06, 16.0))
    top = height - inset - thick
    return (side, top, width - 2 * side, thick), (inset * 0.5, max(top - inset, 1.0))


# Layouts (asked for by the user on 2026-12-06: the sections as in the concepts, doing all they did):
# a style may lay a section's rows out its own way. A layout only rearranges the rows the race makes, in
# their colours, with their bars and options, so the section shows and does what it does in Classic.
# The section's samples are laid out the same way (laid_out), so its box is sized for the layout.
MINIMAL_STATUS = 'minimal-status'  # Car status: the name and value on a line, its thin bar, the note below
MINIMAL_SPEED = SPEED_ROW_LAYOUT  # the speed side by side: speed, the gear under its rev lights, the lap
COCKPIT_GAUGES = GAUGES_LAYOUT  # Car status: a panel of ring gauges side by side (hud.gauges_size)
COCKPIT_GAUGES_STACKED = GAUGES_STACKED  # ... one under another (the option, Settings.gauges_stacked)
# The fastest lap banner in Broadcast (the concept's pill): its title in capitals in a block of the fastest
# lap's purple at the left, the driver and the time after it (overlay.window paints the block).
BROADCAST_FASTEST = FASTEST_LAYOUT
TITLE_GAP = '    '  # between the title in its block and the driver: the block ends halfway across
BROADCAST_BAR = BAR_LAYOUT  # the speed as the bottom bar: lap, delta, gear and speed, pedals

COCKPIT_RING = RING_LAYOUT  # the speed as a dial: the gear in a ring of the revs, the speed under it

BROADCAST_LEADER = LEADER_LAYOUT  # the leader banner: P1 in a block, the title small over the name
MINIMAL_LEADER = 'minimal-leader'  # the leader banner: the title small in the accent over the name

BROADCAST_STATUS = 'broadcast-status'  # Car status under a small CAR heading, as in the concept
# The Standings as in the concepts: the lap and the time left on top (the app gives them, list_with_lap);
# Cockpit's positions on square badges, Minimal's faint, its names and column headings in capitals.
BROADCAST_LIST = 'broadcast-list'
COCKPIT_LIST = 'cockpit-list'
MINIMAL_LIST = 'minimal-list'
LIST_LAYOUTS = (BROADCAST_LIST, COCKPIT_LIST, MINIMAL_LIST)
BADGE_LAYOUTS = (COCKPIT_LIST, MINIMAL_LIST)  # positions drawn apart from the text (Row.badge)
BADGE_ROOM = '    '  # the position's room before a name: three digits wide, then a space
# The lap header's room: its widest, the leader a lap ahead (race.lap_title_row). Without the leader's
# part the box was too narrow for it and the Standings' text shrank to fit (reported by the user on
# 2026-12-06: smaller in the narrow view than in the full one).
LIST_LAP_SAMPLE = Row('Lap 13/13  -  21:00 left', 'title', tail=' · Leader 13')
CAR_HEADING = Row('CAR', 'small', '#9fb8d8')  # the concept's pale blue: no strip, a quiet label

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
    ('cockpit', 'speed'): COCKPIT_RING,
    ('broadcast', 'shortcut'): BROADCAST_PENALTY,
    ('cockpit', 'shortcut'): COCKPIT_PENALTY,
}


CENTRED_AS_THEY_COME = (
    MINIMAL_STATUS,
    BROADCAST_STATUS,
)  # with Mid text on, these keep their rows as they come


def layout_of(style_name, section_name, centred=False, stacked=False):
    """The layout a section is laid out in by a style: one of LAYOUTS, or '' as its rows come. With
    `centred` (its Mid text), a layout whose rows span the box (the Minimal Car status, a name at the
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
    if layout in (MINIMAL_SPEED, BROADCAST_BAR):
        return _speed_rows(rows)
    if layout in GAUGE_LAYOUTS:
        return [_gauge_row(row) for row in rows]
    if layout in (BROADCAST_LEADER, MINIMAL_LEADER):
        return [laid for row in rows for laid in _leader_rows(row)]
    if layout == BROADCAST_FASTEST:
        return [_title_row(row) for row in rows]
    if layout == BROADCAST_STATUS:
        return [CAR_HEADING, *(_split_status_row(row) for row in rows)] if rows else []
    if layout in LIST_LAYOUTS:
        return [_list_row(row, index, layout) for index, row in enumerate(rows)]
    if layout in PENALTY_LAYOUTS:
        return [_penalty_row(row) for row in rows]
    return list(rows)


def _penalty_row(row):
    """A Penalties row in Broadcast or Cockpit (hud.PENALTY_LAYOUTS): its title in capitals as the text and the
    seconds left at the right, its draining bar's share kept. 'SHORTCUT  2.3 s' -> 'SHORTCUT' ... '2.3 s'."""
    title, _gap, seconds = row.text.partition('  ')
    return replace(row, text=title.strip().upper(), right=seconds.strip(), centred=False)


def list_with_lap(contents):
    """The Standings' rows in a HUD style from the app's `contents` {section name: rows}: the Race progress
    row (the lap and the time left) on top, as in the concepts, then the Standings'."""
    rows = list(contents.get('laptimes', []))
    lap = contents.get('lap', [])
    return [lap[0], *rows] if rows and lap else rows


def _list_row(row, index, layout):
    """A Standings row in a list layout (LIST_LAYOUTS): the lap row on top (a title, first) as a header,
    the lap at the left and the time left at the right, in capitals; with badges, a driver's position
    taken out of the text into Row.badge, the text keeping BADGE_ROOM for it; Minimal's in capitals."""
    if index == 0 and row.style == 'title':
        lap, _dash, left = row.text.rpartition('  -  ')
        if not (left.endswith(' left') or left == 'time is up'):  # no time left: all of it at the left
            lap, left = row.text, ''
        lap = lap.replace('  -  ', ' · ')  # 'Spectating  -  Lap 3/10'
        return replace(
            row, text=lap.upper(), style='small', color='accent', right=left.upper(), right_color='text'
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
    """A Car status row in the Broadcast layout (BROADCAST_STATUS), as in the concept: its name at the left,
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
        )
    return row


def _title_row(row):
    """A banner's row with its title in a block (BROADCAST_FASTEST): 'Fastest Lap  -  Name' ->
    'FASTEST LAP    Name', from the left; the time after it kept. The title is title_of."""
    title, dash, name = row.text.partition('  -  ')
    if not dash:
        return row
    return replace(row, text=f'{title.upper()}{TITLE_GAP}{name}', centred=False)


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
    if layout in LIST_LAYOUTS:
        samples = tuple((laid_out_rows([LIST_LAP_SAMPLE], layout)[0], *sample) for sample in samples)
        return replace(section, samples=samples, layout=layout)
    if layout == BROADCAST_BAR:
        # Room for the running lap and the delta (speed_with_lap); the rev lights in the bar (the window
        # paints them beside the gear), not below the text.
        samples = tuple((*sample, LAP_SAMPLE, DELTA_SAMPLE) for sample in samples)
        return replace(section, samples=samples, level=False, layout=layout)
    return replace(section, samples=samples, layout=layout)


def _status_rows(row):
    """A Car status row in the Minimal layout: its name (upper case) at the left and its value at the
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
    """A Car status row as a Cockpit gauge card: its name as the text, its value at the right in the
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


@dataclass(frozen=True)
class CardLayout:
    """Where the Cockpit delta card's parts go, in a box from (0, 0)."""

    left: float  # the text's left edge; the right edge is as far in from the right
    top_size: int  # the running lap and the delta: their text size ...
    top_baseline: float  # ... and baseline
    track: tuple  # the bar's track (x, y, width, height)
    bottom_size: int  # the last and best lap: their text size ...
    bottom_baseline: float  # ... and baseline


def card_layout(width, height):
    """The Cockpit delta card in a box `width` x `height`: the running lap at the left and the delta at
    the right on top, the bar across the middle, the last and best lap below."""
    pad = max(6.0, height * 0.12)
    side = max(pad, min(width * 0.05, 16.0))
    top_size = max(8, round(height * 0.28))
    thick = max(4.0, height * 0.075)
    bottom_size = max(7, round(height * 0.16))
    return CardLayout(
        left=side,
        top_size=top_size,
        top_baseline=pad + top_size * 0.75,
        track=(side, height * 0.52, width - 2 * side, thick),
        bottom_size=bottom_size,
        bottom_baseline=height - pad,
    )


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
    ({section: rows}): the Current lap's and My laps', as those sections have them."""
    return [*contents.get('current', []), *contents.get('times', [])]


MINIMAL_DELTA_SHARE = 0.24  # the Minimal delta with LAST and BEST under it: its height, a share of its width
CARD_STYLES = {'cockpit': CARD_SHARE, 'minimal': MINIMAL_DELTA_SHARE}  # delta bars with the laps beside


def card_height(width, height, style='cockpit'):
    """The delta bar's height for the whole Cockpit card (or the Minimal delta with LAST and BEST under
    it) in a box `width` wide: at least that style's share of its width; taller ones stay."""
    return max(height, round(width * CARD_STYLES.get(style, CARD_SHARE)))


def minimal_delta_layout(height):
    """(delta's size, its baseline, line top, line thickness, laps' size, their baseline) of the Minimal
    delta bar `height` tall with LAST and BEST under it (as in the concept): the delta big, the thin line
    under it, the laps below."""
    size = max(8, round(height * 0.46))
    baseline = height * 0.5
    top, thick = line_band(height * 0.6, height * 0.1)
    small = max(7, round(height * 0.2))
    return size, baseline, top, thick, small, height - max(3.0, height * 0.08)
