"""What the HUD shows and where, as plain data that turbohud.hud draws."""

import colorsys
import functools
import math
import time
from dataclasses import dataclass, field, replace

from turbohud.core import class_registry
from turbohud.core.flagalerts import FEED_ROWS
from turbohud.core.lineup import LINEUP_SIDE
from turbohud.core.stalls import STALL, clock_text, slowest_parts

MARGIN = 14  # space between the box's edge and the text, before scaling
MIN_WIDTH = 380  # the last and best lap line fits at scale 1


@dataclass(frozen=True)
class Line:
    text: str
    size: int  # font size in pixels
    color: str  # 'text' or 'accent', a colour from the theme
    baseline: int  # y of the text's baseline, from the box's top
    tail: str = ''  # more text right after it, in its own colour
    tail_color: str = 'text'
    flag: str = ''  # an ISO country code drawn as a flag before the text
    right: str = ''  # text at the right edge of the box (a column that lines up)
    right_color: str = 'text'
    middle: str = ''  # a second column, lined up on the right just before `right`
    middle_color: str = 'text'
    slot: str = ''  # the text is at the right of a slot this wide, with the tail after it
    before: str = ''  # a column lined up on the right just before `middle`, in the text's colour
    rule: str = ''  # a line above it, labelled with this (a class in the lap times)
    centred: bool = False  # in the middle of the box, whatever the section's other lines do
    tag: str = ''  # a column lined up on the left just before `before` (a clan tag in the lap times)
    tag_color: str = ''  # the tag's own colour ('#rrggbb' or a theme name); '' for the text's
    rule_color: str = ''  # the rule's own colour; '' for the accent
    tyre: str = ''  # a tire compound's letter, in a ring, just before `middle` (the lap times)
    tyre_color: str = ''  # its ring's colour, '#rrggbb'
    overall: str = (
        ''  # a column lined up on the right just after the text (the overall place in the lap times)
    )
    lead: str = ''  # a column lined up on the right just before `middle` (the gap to the leader)
    level: tuple = ()  # (0 to 1, colour): a level bar right under it (Row.level)
    lead_color: str = ''  # the lead column's own colour; '' for the text's
    tyre_left: float | None = None  # Row.tyre_left
    arrow: str = ''  # Row.arrow
    arrow_since: float = 0.0  # Row.arrow_since
    fuel_left: float | None = None  # Row.fuel_left
    across: bool = False  # Row.across
    points: str = ''  # Row.points
    points_since: float = 0.0  # Row.points_since
    moved: str = ''  # Row.moved
    sectors: tuple | str = ()  # Row.sectors
    standing: str = ''  # Row.standing


LEADER_LABEL = 'Leader'  # the Standings' row over the first place: the player's own gap to the leader


@dataclass(frozen=True)
class Row:
    """One line of HUD content, before layout."""

    text: str
    style: str  # 'title', 'big', 'medium' or 'small': a font size from Sizes
    color: str = 'text'  # 'text', 'accent', 'ahead' (green), 'behind' (red) or 'lift' (yellow)
    tail: str = ''  # more text right after it, in its own colour
    tail_color: str = 'text'
    flag: str = ''  # an ISO country code drawn as a flag before the text
    right: str = ''  # text at the right edge of the box (a column that lines up)
    right_color: str = 'text'
    middle: str = ''  # a second column, lined up on the right just before `right`
    middle_color: str = 'text'
    slot: str = ''  # the text is at the right of a slot this wide, with the tail after it
    before: str = ''  # a column lined up on the right just before `middle`, in the text's colour
    rule: str = ''  # a line in the gap above it, labelled with this (a class in the lap times)
    centred: bool = False  # in the middle of the box (the yellow flag's heading)
    tag: str = ''  # a column lined up on the left just before `before` (a clan tag in the lap times)
    tag_color: str = ''  # the tag's own colour ('#rrggbb' or a theme name); '' for the text's
    rule_color: str = ''  # the rule's own colour; '' for the accent
    tyre: str = ''  # a tire compound's letter, in a ring, just before `middle` (the lap times)
    tyre_color: str = ''  # its ring's colour, '#rrggbb'
    overall: str = (
        ''  # a column lined up on the right just after the text (the overall place in the lap times)
    )
    lead: str = ''  # a column lined up on the right just before `middle` (the gap to the leader)
    # (0 to 1, colour[, what it shows: 'health', 'tires', 'fuel']): a level bar right under this row, the next row below it
    # (Vehicle status, one bar a row); what it shows gives it TSU's colour with Legacy colours (hud.legacy_bar).
    level: tuple = ()
    # The lead column's own colour; '' for the text's. The Standings' gap is never purple: the fastest
    # lap's purple is the name's and the lap's (asked for by the user on 2026-12-04).
    lead_color: str = ''
    # For the HUD styles that mark them (turbohud.core.styles, the Broadcast Standings): the player's
    # own row, and the driver's class colour ('#rrggbb'; '' in a race of one class). Classic shows
    # neither: the own row has its accent colour already.
    own: bool = False
    class_color: str = ''
    # A list's position drawn by the HUD style apart from the text (turbohud.core.styles: the Cockpit
    # Standings' square badge, the Minimal's faint number), the text keeping room for it; '' none.
    badge: str = ''
    # How much of its tires a car has left, 0 to 1, drawn as how far round its compound's ring is lit (asked
    # for by a player on 2026-12-06, as on TV timing screens); None: the ring whole, as before.
    tyre_left: float | None = None
    # The Standings' overtake arrow (turbohud.core.arrows): 'up' or 'down' in the position number's place,
    # turning over from it at monotonic time `arrow_since` and back to it ARROW_SECONDS later; '' none.
    arrow: str = ''
    arrow_since: float = 0.0
    # How much fuel a car has left, 0 to 1, drawn as a bar standing just after its tire ring that empties
    # downwards (the Standings' Fuel column, asked for by the user on 2026-12-08); None: no bar.
    fuel_left: float | None = None
    # '#rrggbb' of a strip behind the row (the Cockpit Standings, from the user's ideas of 2026-12-09): on its head
    # row the flag's box at the right, on a row of its own the yellow flag's band across.
    band: str = ''
    # The words the window draws on such a row (its own text is only room: they do not widen the Standings' columns): on
    # the head row what is at its left (the kind of event, the lap ...), the flag's name being in its box (band_label).
    band_text: str = ''
    band_label: str = ''  # the flag box's name (GREEN FLAG ...), in band_ink
    band_ink: str = ''
    # Its text runs across the columns, never cut where they start as a name is (the lap on top of the Standings in a
    # list layout: with three-letter names the columns start early, and it was cut to 'LA…', reported on 2026-12-10).
    across: bool = False
    # The Standings' Points column (asked for by the user on 2026-12-12): a finished driver's session total and this
    # event's points ('63 (+25)'), lined up on the right just after the name; '' none.
    points: str = ''
    # When they came, monotonic time (core.arrows.PointsChanges; asked for by the user on 2026-12-12): the total counts
    # up and this event's points glow green for a moment (core.arrows.points_shown); 0: shown as they are.
    points_since: float = 0.0
    # The number of the car's body (TS.VehicleModelType), on the Pit stop section's first row: the window draws that
    # car from above at its left (Section.car); on Vehicle status's rows, for the Turbo style's. None: not known.
    body: int | None = None
    # A section's heading in the Turbo style (STANDINGS, NEARBY): a stepped line under it (HEADING_ROOM).
    heading: bool = False
    # The driver a row of the Standings is of, their whole name, for a click on it (overlay.watch_rows); '' none.
    driver: str = ''
    # The Standings' +/- column, just after the name: the places won ('+2') or lost ('-1') since the grid, drawn as an arrow
    # and the number, '0' as a dash (core.gridplaces.moved_text); on the head row its heading; '' none.
    moved: str = ''
    # The Standings' Sectors column while hotlapping, after that one: a bar a sector, '#rrggbb' or None for one still to come
    # (core.hotlapsectors); on the head row its heading; () none.
    sectors: tuple | str = ()
    # The Standings' Session column, just before the points: the place in the session if the event ended now, and the places
    # that wins or loses, drawn as an arrow and the number: 'P3', 'P3 +2' (core.arrows.standing_text); its heading; '' none.
    standing: str = ''


FLAG_WIDTH = 1.5  # a flag's room before the text, in font sizes
TYRE_WIDTH = 1.0  # a tire compound's ring, in font sizes (no lower than the text's descenders)
FUEL_WIDTH = 0.28  # a car's fuel bar (Row.fuel_left), in font sizes: thin, as tall as the ring
FUEL_GAP = 0.18  # between the tire ring and the fuel bar beside it, in font sizes
LEVEL_LOW = 0.15  # below this a level bar is red
LEVEL_HALF = 0.35  # below this it is yellow


def level_color(left):
    """The colour name of a level bar (fuel, tires, health) with `left` of it, 0 to 1: green, then yellow
    and red when low."""
    return 'behind' if left < LEVEL_LOW else 'lift' if left < LEVEL_HALF else 'ahead'


# Least room between the text and a column, and between columns, in font sizes: 0.6 since 2026-11-15
# (was 1.0; players found the standings too wide, asked for by the user).
COLUMN_GAP = 0.6
# A row starting a class (Row.rule): its own room reaches RULE_MIDDLE font sizes above its baseline (a highlighted
# row's band, a Cockpit badge); above that RULE_GAP more, with the class line in its middle (rule_height), so the
# classes stand a little apart and no band reaches the line (the user, 2026-12-07: the watched driver's band
# overlapped it).
RULE_MIDDLE = 1.06
RULE_GAP = (
    0.56  # its label (painter.RULE_LABEL) clear of both rows: at 0.4 a lit row covered its foot (2026-12-23)
)


def driver_rows(rows, lines, down=0.0):
    """((driver, top, bottom), ...) of the `rows` of a driver as laid out in `lines` (hud_lines), drawn `down` lower."""
    return tuple(
        (row.driver, down + line.baseline - RULE_MIDDLE * line.size, down + line.baseline + 0.3 * line.size)
        for row, line in zip(rows, lines)
        if row.driver
    )


def driver_at(boxes, y):
    """The driver whose row (driver_rows) is at height `y`, or None."""
    return next((name for name, top, bottom in boxes if top <= y < bottom), None)


def rule_height(line):
    """Where the class line above `line` (one with .rule) is drawn: its y, in the middle of the room above it."""
    return line.baseline - (RULE_MIDDLE + RULE_GAP / 2) * line.size


@dataclass(frozen=True)
class Sizes:
    """Font sizes and gaps in pixels for one theme scale."""

    margin: int
    title: int
    big: int
    medium: int
    small: int
    gap: int  # between content rows
    hint_gap: int  # between the content and the hint, and between hint lines
    under: int = 0  # the room a row's own level bar takes below its baseline (Row.level)

    @classmethod
    def for_scale(cls, scale, spacing=1.0):
        """`spacing`: the room between rows, as a share of the usual (Section.spacing)."""

        def scaled(value):
            return max(1, round(value * scale))

        gap = max(0, round(8 * scale * spacing))
        margin = scaled(MARGIN)
        under = margin - margin // 2 + max(level_space(scale), 2)  # as level_bar puts the bar below the text
        return cls(margin, scaled(16), scaled(40), scaled(20), scaled(13), gap, scaled(6), under)


# The gear's colour along the rev bar (gear_blend): (share of the bar, which colour) where each is reached whole.
# White until the red rev lights (the last two of race.REV_LIGHTS, lit from 85 % and 95 % of the bar), then
# gliding to red across them (asked for by the user on 2026-12-09: white the whole time, no yellow).
GEAR_STOPS = ((0.85, 'text'), (0.95, 'red'))


def gear_blend(share, text, red):
    """The gear's colour, '#rrggbb', for a rev bar `share` full: `text` (white) until the red rev lights, then
    gliding to `red` across them (GEAR_STOPS), and back the same way as the revs fall (asked for by the user on
    2026-12-07: a seamless change, not a jump; on 2026-12-09: white the whole time before the red)."""
    named = {'text': text, 'red': red}
    share = min(max(share, 0.0), 1.0)
    before = GEAR_STOPS[0]
    if share <= before[0]:
        return named[before[1]]
    for stop in GEAR_STOPS[1:]:
        if share <= stop[0]:
            return blend(named[before[1]], named[stop[1]], (share - before[0]) / (stop[0] - before[0]))
        before = stop
    return named[before[1]]


def blend(start, end, share):
    """'#rrggbb' that far (0 to 1) from colour `start` to `end`, both '#rrggbb', round
    the colour wheel (hue, saturation and brightness each move evenly): a straight mix
    of cyan and red turns grey halfway, this stays bright (through violet). The hue
    goes the shorter way round."""
    share = min(max(share, 0.0), 1.0)
    if share in (0.0, 1.0):
        return start if share == 0.0 else end
    h1, s1, v1 = colorsys.rgb_to_hsv(*(int(start[i : i + 2], 16) / 255 for i in (1, 3, 5)))
    h2, s2, v2 = colorsys.rgb_to_hsv(*(int(end[i : i + 2], 16) / 255 for i in (1, 3, 5)))
    turn = (h2 - h1 + 0.5) % 1.0 - 0.5  # the shorter way round
    rgb = colorsys.hsv_to_rgb((h1 + turn * share) % 1.0, s1 + (s2 - s1) * share, v1 + (v2 - v1) * share)
    return '#' + ''.join(f'{round(c * 255):02x}' for c in rgb)


def clock(seconds):
    """'m:ss' for a number of seconds, like a lap time."""
    minutes, seconds = divmod(int(seconds), 60)
    return f'{minutes}:{seconds:02d}'


def local_time_rows(now):
    """The local time of day, 'HH:MM' (24 hours), from a time.struct_time."""
    return [Row(f'{now.tm_hour:02d}:{now.tm_min:02d}', 'medium')]


def session_rows(seconds):
    """The content without game data: how long TurboHUD has been running."""
    return [Row('TurboHUD - time since start', 'title'), Row(clock(seconds), 'big', 'accent')]


def help_lines(shortcuts, commands=False, lock_key='Ctrl+Shift+L'):
    """The move-mode hint, as lines, for the move-mode panel. `commands`: the command
    line can switch move mode (turbohud.control), for systems without shortcuts. `lock_key`:
    the key that switches it (Ctrl+Shift+F12 where another program has Ctrl+Shift+L)."""
    finish = f'{lock_key} or Lock HUD finishes.' if shortcuts else 'Lock HUD finishes.'
    lines = [
        'Drag a section, or click it and nudge it with the arrow keys (Shift: 10 px).',
        'At a corner: sizes its text; at an edge: adds room. Size and Lines set them.',
        'Ctrl+click selects several sections; Ctrl+G groups them.',
        'Ctrl+S saves the HUD into the layout in use.',
        finish,
    ]
    if commands and not shortcuts:
        lines.append('Without shortcuts: run_turbohud.sh --toggle (a key can run it).')
    return lines


HEADING_ROOM = 0.75  # the room a heading's stepped line takes below it (Row.heading), in font sizes


def _content(rows, sizes):
    """(lines, bottom baseline) for content rows laid out from the top."""
    lines, baseline = [], sizes.margin
    for index, row in enumerate(rows):
        size = getattr(sizes, row.style)
        baseline += (sizes.gap if index else 0) + size
        if row.rule:
            baseline += round(RULE_GAP * size)  # the classes a little apart, the line between them
        lines.append(
            Line(
                row.text,
                size,
                row.color,
                baseline,
                row.tail,
                row.tail_color,
                row.flag,
                row.right,
                row.right_color,
                row.middle,
                row.middle_color,
                row.slot,
                row.before,
                row.rule,
                row.centred,
                row.tag,
                row.tag_color,
                row.rule_color,
                row.tyre,
                row.tyre_color,
                row.overall,
                row.lead,
                row.level,
                row.lead_color,
                row.tyre_left,
                row.arrow,
                row.arrow_since,
                row.fuel_left,
                row.across,
                row.points,
                row.points_since,
                row.moved,
                row.sectors,
                row.standing,
            )
        )
        if row.level:
            baseline += sizes.under  # its bar, then the next row
        if row.heading:
            baseline += round(HEADING_ROOM * size)
    return lines, baseline


def hud_lines(rows, scale=1.0, spacing=1.0):
    """The lines of a section's content `rows`, top to bottom (`spacing`: Section.spacing)."""
    return _content(rows, Sizes.for_scale(scale, spacing))[0]


def _left_width(line, measure):
    """How wide a line's text is with its flag, without the columns."""
    width = measure((line.slot or line.text) + line.tail, line.size)
    if line.flag:
        width += FLAG_WIDTH * line.size
    return width


def line_width(line, measure):
    """How wide a line is with its flag and its columns."""
    width = _left_width(line, measure)
    if line.moved:
        width += COLUMN_GAP * line.size + moved_width([line], measure)
    if line.sectors:
        width += COLUMN_GAP * line.size + sectors_width([line], measure)
    if line.standing:
        width += COLUMN_GAP * line.size + standing_width([line], measure)
    if line.points:
        width += COLUMN_GAP * line.size + measure(line.points, line.size)
    if line.overall:
        width += COLUMN_GAP * line.size + measure(line.overall, line.size)
    if line.tag:
        width += COLUMN_GAP * line.size + measure(line.tag, line.size)
    if line.before:
        width += COLUMN_GAP * line.size + measure(line.before, line.size)
    if line.tyre or line.fuel_left is not None:
        width += COLUMN_GAP * line.size + tyre_width([line])
    if line.lead:
        width += COLUMN_GAP * line.size + measure(line.lead, line.size)
    if line.middle:
        width += COLUMN_GAP * line.size + measure(line.middle, line.size)
    if line.right:
        width += COLUMN_GAP * line.size + measure(line.right, line.size)
    return width


def lines_width(lines, measure):
    """How wide `lines` are together. With a middle column, the columns line up: the
    widest text, the widest middle and the widest right column side by side. A line across the columns (Line.across)
    only as wide as itself."""
    across = [line for line in lines if line.across]
    if across:
        rest = [line for line in lines if not line.across]
        return max(
            max(line_width(line, measure) for line in across), lines_width(rest, measure) if rest else 0
        )
    if not any(line.middle for line in lines):
        return max((line_width(line, measure) for line in lines), default=0)
    gap = max(COLUMN_GAP * line.size for line in lines)
    before = max((measure(line.before, line.size) for line in lines if line.before), default=None)
    tag = max((measure(line.tag, line.size) for line in lines if line.tag), default=None)
    overall = max((measure(line.overall, line.size) for line in lines if line.overall), default=None)
    points = max((measure(line.points, line.size) for line in lines if line.points), default=None)
    tyre = tyre_width(lines)
    moved = moved_width(lines, measure)
    sectors = sectors_width(lines, measure)
    standing = standing_width(lines, measure)
    lead = max((measure(line.lead, line.size) for line in lines if line.lead), default=None)
    return (
        max(_left_width(line, measure) for line in lines)
        + (moved + gap if moved else 0)
        + (sectors + gap if sectors else 0)
        + (standing + gap if standing else 0)
        + (overall + gap if overall is not None else 0)
        + (points + gap if points is not None else 0)
        + (tag + gap if tag is not None else 0)
        + (before + gap if before is not None else 0)
        + (tyre + gap if tyre is not None else 0)
        + (lead + gap if lead is not None else 0)
        + gap
        + max((measure(line.middle, line.size) for line in lines if line.middle), default=0)
        + gap
        + max((measure(line.right, line.size) for line in lines if line.right), default=0)
    )


def snug_width(lines, reserve, width, margin, measure):
    """How wide the box is for the columns of a snug section (Section.snug): up to just
    after the text field `reserve` (the section's sample) makes room for, with its columns,
    at most `width`; only a text in `lines` wider than that field moves them on. Asked for by
    the user on 2026-11-13: the lap times' columns close to the names, after a field for a
    20-letter name (LAP_NAME_SHOWN), so the list keeps its width whoever joins."""
    return min(width, lines_width(list(lines) + list(reserve), measure) + 2 * margin)


def drawn_width(lines, reserve, width, scale, measure):
    """How wide a snug section's rows are drawn (draw_hud) in a box `width` wide: to just after its last
    column, the room of a column the race does not have (unused_dropped) left out. A HUD style's panel
    ends there, so a list whose race has no classes or clan tags shows no empty room at its right
    (asked for by the user on 2026-12-06; in Classic that room is see-through)."""

    def steady(text, size):
        return measure(steady_text(text), size)

    margin = round(MARGIN * scale)
    return snug_width(lines, unused_dropped(lines, reserve), width, margin, steady)


def middle_right(lines, width, margin, measure):
    """Where the middle column ends (it is right-aligned there) in a box `width` wide:
    before the widest right column, with a gap."""
    right = max((measure(line.right, line.size) for line in lines if line.middle and line.right), default=0)
    gap = max((COLUMN_GAP * line.size for line in lines if line.middle), default=0)
    return width - margin - right - gap


MOVED_ARROW = 0.7  # the +/- column's arrow with the gap after it, in font sizes


def moved_width(lines, measure):
    """How wide the +/- column (Line.moved) is: an arrow and a number of two figures, or its heading; 0 without it."""
    return max(
        (
            max(
                MOVED_ARROW * line.size + measure('00', line.size),
                measure(steady_text(line.moved), line.size),
            )
            for line in lines
            if line.moved
        ),
        default=0,
    )


STANDING_GAP = 0.25  # between the Session column's place and its arrow, in font sizes


def standing_change(lines, measure):
    """How wide the places won or lost are in the Session column (Line.standing), the gap before them too: an arrow and a
    number of two figures, always the same, so the places line up."""
    return max(
        (
            (STANDING_GAP + MOVED_ARROW) * line.size + measure('00', line.size)
            for line in lines
            if line.standing
        ),
        default=0,
    )


def standing_width(lines, measure):
    """How wide the Session column (Line.standing) is: a place of two figures and the change, or its heading; 0 without it."""
    shown = [line for line in lines if line.standing]
    if not shown:
        return 0
    place = max(measure('P00', line.size) for line in shown) + standing_change(shown, measure)
    return max(
        place,
        *(measure(steady_text(line.standing), line.size) for line in shown if line.standing[:1] != 'P'),
        0,
    )


SECTORS_WIDE = 3.4  # the Sectors column's bars together, in font sizes, however many a track has


def sectors_width(lines, measure):
    """How wide the Sectors column (Line.sectors) is: its bars, or its heading; 0 without it."""
    return max(
        (
            max(
                SECTORS_WIDE * line.size,
                measure(line.sectors, line.size) if isinstance(line.sectors, str) else 0,
            )
            for line in lines
            if line.sectors
        ),
        default=0,
    )


def tyre_width(lines):
    """How wide the tire column is: the largest ring, and the fuel bars after it (fuel_room); None without
    either."""
    ring = max((TYRE_WIDTH * line.size for line in lines if line.tyre), default=None)
    fuel = fuel_room(lines)
    if ring is None:
        return fuel - _fuel_gap(lines) if fuel else None
    return ring + fuel


def _fuel_gap(lines):
    return max((FUEL_GAP * line.size for line in lines if line.fuel_left is not None), default=0)


def fuel_room(lines):
    """How much of the tire column the fuel bars take at its right end, with the gap before them; 0 without
    any."""
    bar = max((FUEL_WIDTH * line.size for line in lines if line.fuel_left is not None), default=0)
    return bar + _fuel_gap(lines) if bar else 0


def lead_right(lines, middle_end, measure):
    """Where the `lead` column (the gap to the leader) ends, right-aligned: before the widest
    middle column, whose right edge is at `middle_end`, with a gap."""
    middle = max((measure(line.middle, line.size) for line in lines if line.middle), default=0)
    gap = max((COLUMN_GAP * line.size for line in lines if line.middle), default=0)
    return middle_end - middle - gap


def tyre_right(lines, middle_end, measure):
    """Where the tire column ends: before the gap to the leader if there is one, else before
    the widest middle column, whose right edge is at `middle_end`, with a gap."""
    end = lead_right(lines, middle_end, measure)
    lead = max((measure(line.lead, line.size) for line in lines if line.lead), default=None)
    if lead is None:
        return end
    return end - lead - max(COLUMN_GAP * line.size for line in lines)


def before_right(lines, middle_end, measure, tyre_end=None):
    """Where the `before` column ends (it is right-aligned there): before the tire column, if
    any, else before the widest middle column, whose right edge is at `middle_end`, with a gap.
    `tyre_end`: tyre_right's answer for the same lines, if the caller has it (draw_hud does,
    each frame), so the middle column is not measured twice."""
    end = tyre_right(lines, middle_end, measure) if tyre_end is None else tyre_end
    tyre = tyre_width(lines)
    if tyre is None:
        return end
    return end - tyre - max(COLUMN_GAP * line.size for line in lines)


def tag_left(lines, before_end, measure):
    """Where the `tag` column starts (it is left-aligned there): before the widest `before`
    column, which ends at `before_end`, and the widest tag, with a gap; None without tags."""
    tag = max((measure(line.tag, line.size) for line in lines if line.tag), default=None)
    if tag is None:
        return None
    before = max((measure(line.before, line.size) for line in lines if line.before), default=None)
    gap = max(COLUMN_GAP * line.size for line in lines)
    start = before_end - before - gap if before is not None else before_end
    return start - tag


def unused_dropped(lines, reserve):
    """The `reserve` (a snug section's usual content, whose columns are made room for) without
    the overall place and the clan tag where no line of `lines` has one: the race has no classes
    or no tags, so their room goes to the box's right edge rather than between the names and
    the laps (asked for by the user on 2026-11-15). The other columns keep their room for their
    widest text (L99, PIT, CUT, JUMP, DNF), so a pit stop or a penalty moves nothing."""
    drop = tuple(
        name
        for name in ('overall', 'tag', 'points', 'moved', 'sectors', 'standing')
        if not any(getattr(line, name) for line in lines)
    )
    if not drop:
        return list(reserve)
    kept = _dropped_kept[0]
    if kept is not None and kept[0] is reserve and kept[1] == drop:
        return list(kept[2])  # the same reserve (SectionWindow._reserve keeps it): made once, not each frame
    made = [replace(line, **dict.fromkeys(drop, '')) for line in reserve]
    _dropped_kept[0] = (reserve, drop, made)
    return list(made)


_dropped_kept = [
    None
]  # (reserve, the columns dropped, the reserve without them): unused_dropped's last answer


def first_column(lines, measure, middle_end, tyre_end, before_end, tag_start, overall_end, points_end=None):
    """Where the leftmost column starts (x), for a name to end before; None without columns."""

    def widest(name):
        return max(
            (measure(getattr(line, name), line.size) for line in lines if getattr(line, name)), default=0
        )

    starts = [
        points_end - widest('points') if points_end is not None and widest('points') else None,
        overall_end - widest('overall') if overall_end is not None and widest('overall') else None,
        tag_start,
        before_end - widest('before') if before_end is not None and widest('before') else None,
        lead_right(lines, middle_end, measure) - widest('lead')
        if middle_end is not None and widest('lead')
        else None,
        tyre_end - tyre_width(lines) if tyre_end is not None and tyre_width(lines) is not None else None,
        middle_end - widest('middle') if middle_end is not None and widest('middle') else None,
    ]
    starts = [start for start in starts if start is not None]
    return min(starts) if starts else None


def fitted_name(text, tail, room, size, measure):
    """`text` cut with '…' so that it and its `tail` (a pit time) fit in `room` pixels: names are
    cut by letters to leave room for the columns, but a name of wide letters (MMWW) could still
    reach the next column (asked about by the user on 2026-11-15). Unchanged where it fits."""
    if measure(text + tail, size) <= room:
        return text
    base = text.removesuffix('…')
    while len(base) > 1 and measure(base + '…' + tail, size) > room:
        base = base[:-1]
    return base.rstrip() + '…'


def overall_right(lines, middle_end, tyre_end, before_end, tag_start, measure, name='overall'):
    """Where the `overall` column ends (it is right-aligned there): a gap before the leftmost
    of the other columns (the tag, `before`, the tire, the gap (`lead`), the middle one); None without it. `name` another column
    there (points_right)."""
    if not any(getattr(line, name) for line in lines):
        return None

    def widest(name):
        return max(
            (measure(getattr(line, name), line.size) for line in lines if getattr(line, name)), default=None
        )

    if tag_start is not None:
        start = tag_start
    elif widest('before') is not None:
        start = before_end - widest('before')
    elif tyre_width(lines) is not None:
        start = tyre_end - tyre_width(lines)
    elif widest('lead') is not None:
        start = lead_right(lines, middle_end, measure) - widest('lead')
    else:
        start = middle_end - (widest('middle') or 0)
    return start - max(COLUMN_GAP * line.size for line in lines)


def points_right(lines, overall_end, measure, *others):
    """Where the `points` column (the Standings' Points) ends, right-aligned: just after the name, a gap before the
    overall place where there is one (which ends at `overall_end`), else where the overall place would end
    (overall_right with `others`: middle_end, tyre_end, before_end, tag_start); None without it."""
    if not any(line.points for line in lines):
        return None
    overall = max((measure(line.overall, line.size) for line in lines if line.overall), default=None)
    if overall is None or overall_end is None:
        return overall_right(lines, *others, measure, name='points')
    return overall_end - overall - max(COLUMN_GAP * line.size for line in lines)


def content_size(rows, scale, measure, spacing=1.0):
    """(width, height) a section needs for `rows` at `scale`. `measure(text, size)` gives
    a text's width in pixels (Qt knows the font). `spacing`: Section.spacing."""
    sizes = Sizes.for_scale(scale, spacing)
    lines, bottom = _content(rows, sizes)
    width = lines_width(lines, measure)
    # Below the last baseline: room for letters such as g and p, then the margin.
    return round(width + 2 * sizes.margin), round(bottom + sizes.margin)


ALL_ZEROS = str.maketrans('123456789-\u2212', '000000000++')  # and signs as wide as a plus


@functools.lru_cache(maxsize=8192)
def steady_text(text):
    """`text` with its digits as zeros and its signs as plus, to measure it: in a font
    whose digits differ in width, text centred by its real width would shake as a number
    changes."""
    return text.translate(ALL_ZEROS)


def steady_rows(rows):
    """`rows` with their digits as zeros (steady_text), to measure them."""
    return [
        replace(
            row,
            text=steady_text(row.text),
            tail=steady_text(row.tail),
            middle=steady_text(row.middle),
            before=steady_text(row.before),
            overall=steady_text(row.overall),
            points=steady_text(row.points),
            lead=steady_text(row.lead),
            tag=steady_text(row.tag),
            right=steady_text(row.right),
        )
        for row in rows
    ]


def centred_text(size, rows, scale, measure, cap_height, least_left=0, spacing=1.0):
    """(left, down) that centre `rows` in a box of `size`: where the content starts
    across (at least `least_left`, to keep clear of what is at the side), and how far to
    move it down. `cap_height(font_size)` gives how tall a capital letter is.

    Digits count as zeros (steady_text), so it only shifts when a number gets another
    digit."""

    def steady(text, font_size):
        return measure(steady_text(text), font_size)

    lines = hud_lines(rows, scale, spacing)
    top = lines[0].baseline - cap_height(lines[0].size)
    left = max((size[0] - content_size(rows, scale, steady, spacing)[0]) // 2, least_left)
    return left, round((size[1] - top - lines[-1].baseline) / 2)


@dataclass(frozen=True)
class Section:
    """One part of the HUD in its own window, placed by the player."""

    name: str  # its key in settings.json
    label: str  # how menus and move mode name it
    samples: tuple  # row lists it may show; the widest and tallest sets its size
    pedals: bool = False  # a brake bar on its left and a throttle bar on its right, as the pedals are
    bar: tuple = ()  # (width, height) at scale 1 for a drawing without text
    drawing: str = ''  # what it draws instead of text: 'flag' (blue flag), 'radar' or 'map'
    level: bool = False  # a bar below the text showing how much is left (fuel, tires, health)
    sectors: bool = False  # with `level`: the room below the text holds the lap's sector bars
    background: str = ''  # '#rrggbb': a solid box behind its text, in place of the Tint (the yellow flag)
    # Its columns right after the longest text shown, not at the box's right edge (snug_width).
    snug: bool = False
    # Pixels of room under its last row at scale 1, over TIGHT_PAD (asked for by the user on 2026-12-12: the Standings
    # and Nearby cars looked cut off at their foot); counted in its ink span, so its box, centring and tint follow.
    room_below: float = 0.0
    room_above: float = 0.0  # the same over its first row (Nearby cars)
    spacing: float = 1.0  # the room between its rows, as a share of the usual (a section's own option)
    # Pixels of height added by hand at its top or bottom edge (SectionPlace.extra_height): its box that much
    # taller than its content, which is centred in it (asked for by the user on 2026-12-09, for every section).
    extra: int = 0
    # Pixels of width added by hand at its left or right edge (SectionPlace.extra_width): its box that much wider
    # than its content, which is drawn at its own width in the middle (asked for by the user on 2026-12-09).
    extra_width: int = 0
    # The box's height and width set by hand (an edge drag, or W and H typed in its card; 0: none), kept as they
    # are by every fit to what it shows (asked for by the user on 2026-12-10: Vehicle status went back to its rows'
    # height on loading a preset): never smaller than its content needs, which is centred in it. With one, the
    # room added by hand (`extra`, `extra_width`) on that side is not counted.
    set_width: int = 0
    set_height: int = 0
    tip: str = ''  # what it shows, in a line: the tooltip on its name in the panel and on its box
    # A banner: the race leader's grey, the Battle and Watched ones shaded from grey to black, the whole box fading in and out (its
    # Banner's opacity), and the race's winner has a checkered flag at its right end.
    banner: bool = False
    end: float = 0.0  # room at the right end of the box, after its text, as a share of its height
    # Its tint ends just below the last row shown, where it shows fewer rows than its sample (Vehicle status).
    tint_to_rows: bool = False
    # Room at its left for the player's car from above (the Pit stop section, asked for by the user on 2026-12-16).
    car: bool = False
    steer: bool = False  # a steering bar below the text and its level bar (the speed's option)
    # The HUD style's layout its rows are laid out in (turbohud.core.styles.laid_out); '' as they come.
    layout: str = ''


# The race winner's banner picture, given by the user on 2026-11-17 (assets/resources): 2128 x 252, transparent
# up to x 12, then black, the waving checkered flag from about x 1533. The part from WINNER_FLAG_FROM is drawn at
# the banner's height in its own shape, the black before it stretched to the rest of the box.
WINNER_PICTURE = 'banner_winner.png'
WINNER_SIZE = (2128, 252)
WINNER_BLACK_FROM = 12
WINNER_FLAG_FROM = 1500
WINNER_FLAG_SHARE = (WINNER_SIZE[0] - WINNER_FLAG_FROM) / WINNER_SIZE[
    1
]  # the flag part's width over its height
BANNER_BACK = '#15151e'  # the race leader banner's box (BANNER_SHADE draws it shaded)
BANNER_SHADE = ('#5c5c5c', '#0a0a0a')  # grey at its left edge to black at its right (Battle, Watched)
# The race leader banner in one grey, not shaded (asked for by the user on 2026-11-20: shaded, it
# looked broken as it faded in and out).
LEADER_GREY = '#4a4a4a'
BANNER_TEXT = '#ffffff'
OVERTAKE_COLOUR = '#ffc61a'  # the battle warning's "Possible Overtake": gold, as the leader on the map


LAP_TIME_ROWS = 20  # how many drivers the lap times section is made for
SESSION_SAMPLE_ROWS = 4  # Session points' rows (race.SESSION_ROWS)
LIST_ROOM_BELOW = 6  # the Standings' and Nearby cars' room under their last row, over TIGHT_PAD, at scale 1
LIST_ROOM_ABOVE = 4  # and Nearby cars' over its first (a player, 2026-12-12: both ends looked cut off)
OLD_LAP_TIME_ROWS = 16  # before layout 3


TINTED_DRAWINGS = (
    'map',
    'compass',
    'radar',
    'pedals',
    'line',
)  # drawings with a Tint option (all but the radar's on at first)


# Which drawings answer an option of their card (measured by tests/test_every_section.py; the user, 2026-12-24: options that
# did nothing). A text section answers them all. The Team score, the Soccer score and the Teams have the teams' colours alone.
BORDERED_DRAWINGS = (
    'delta',
    'map',
    'pedals',
    'line',
    'score',
    'hill',
    'sumo',
    'deathmatch',
    'tagevent',
    'soccer',
    'teams',
)
ONE_LOOK_DRAWINGS = ('rockets', 'pitch', 'pitchclose', 'arena', 'crosshair', 'image')
TEAM_COLOURED_DRAWINGS = ('score', 'soccer', 'teams')


def has_style(section):
    """Whether a section has a Style option: all but the Pitch map, the Arena map and the Crosshair, which have looks of their own and no
    lettering."""
    return section.drawing not in ('pitch', 'arena', 'crosshair', 'image')


def has_box(section):
    """Whether a section has something behind its content that Tint % makes see-through: all but the Crosshair and
    the player's images."""
    return section.drawing not in ('crosshair', 'image')


def only_lettering(section):
    """Whether a HUD style changes only a section's lettering."""
    return section.drawing in ONE_LOOK_DRAWINGS


def has_border(section):
    """Whether a section has a Border option: some style draws a line round it."""
    return not section.drawing or section.drawing in BORDERED_DRAWINGS


def has_turbo_colours(section):
    """Whether a section has colours of its own in the Turbo style (Speed and pedals picks them as Dial colours)."""
    return section.drawing not in ONE_LOOK_DRAWINGS + TEAM_COLOURED_DRAWINGS


def has_tint(section):
    """Whether a section has a Tint option: every text section (a light tint behind its
    text), the track map (its dark square), the compass (its dark disc) and the radar (its Cockpit face, asked for
    by the user on 2026-12-12)."""
    return (not section.drawing and not section.background) or section.drawing in TINTED_DRAWINGS


def default_tint(section, backdrop=False):
    """A section's tint where nothing saved says: the track map has its dark square, as
    before it had the option, and the compass its dark disc; a text section follows `backdrop`
    (Settings.backdrop); so does the radar's Cockpit face (a player, 2026-12-12: the radar without its box, its face
    optional)."""
    return True if section.drawing in TINTED_DRAWINGS and section.drawing != 'radar' else backdrop


def text_can_centre(section):
    """Whether a section's text can go in the middle of its box: not the speed, which is
    always between its pedal bars, nor a drawing, nor a list with columns, nor the race leader
    banner, always in the middle."""
    if section.bar or section.pedals or section.banner:  # the banner is always in the middle
        return False
    rows = [row for sample in section.samples for row in sample]
    return not any(row.right or row.middle or row.flag for row in rows)


# The widest lap count the fuel and tire texts show (race.laps_number): one decimal up to 99.9, then whole.
WIDE_LAPS = '100.0'
SAMPLE_FASTEST_COLOR = '#c77dff'  # race.SESSION_BEST_COLOR (race imports this module): the fastest lap

TEAM_SCORE_SIZE = (420, 92)  # the Team score's box at scale 1 (turbohud.hud.graphs.draw_team_score)
HILL_SIZE = (
    300,
    250,
)  # and the King of the hill's (draw_board), for its sample's eight drivers (app.fit_board)
SUMO_SIZE = (300, 294)  # as tall as its sample's ten drivers need; in an event as all of its (app.fit_board)
DEATHMATCH_SIZE = TAG_SIZE = (300, 250)  # the same, for eight
SOCCER_SIZE = (420, 124)  # and the Soccer score's (draw_soccer)
ROCKETS_SIZES = {  # and the Rockets sections' (turbohud.hud.rockets.draw_rockets)
    'rocketpanel': (260, 74),
    'rocketdial': (104, 104),
    'rocketrack': (236, 64),
    'rocketbar': (220, 30),
}
CROSSHAIR_SIZE = (96, 96)  # the Crosshair's (turbohud.hud.crosshair)
PITCH_SIZES = {'pitchmap': (182, 298), 'pitchclose': (212, 212)}  # and the pitch's (turbohud.hud.pitch)
ARENA_MAP_SIZE = (230, 230)  # the Arena map's (turbohud.hud.arenamap)

EVERY_RACE_SECTION = (
    Section(
        'lap',
        'Race progress',
        (
            # The widest it gets, the leader a lap ahead (reported by the user on 2026-11-13: cut off).
            (Row('Lap 13/13  -  21:00 left', 'title', tail=' · Leader 13'),),
            (Row('Waiting for TSU (launch option)', 'title'),),
        ),
        tip='Your lap (Lap 2/13), the time left in a timed race, and when the leader starts a new or the final lap',
    ),
    Section(
        'current',
        'Current lap',
        ((Row('0:00.0', 'big'),), (Row('10:00.000', 'big'),)),
        tip="The lap you're driving, counting up; for 6 s after the line the lap just done: purple fastest, "
        'green your best, yellow slower',
    ),
    Section(
        'delta',
        'Delta to best',
        ((Row('+00.00 vs best', 'medium'),),),
        tip='Ahead (-, green) or behind (+, red) your best lap of this race, right now',
    ),
    Section(
        'times',
        'My laps',
        ((Row('Last 0:00.000   Best 0:00.000', 'medium'),),),
        level=True,
        sectors=True,
        tip='Your last and best lap, with a bar for each sector: purple the fastest of anyone, green your own best',
    ),
    Section(
        'fuel',
        'Fuel',
        ((Row('Fuel 100.0%', 'medium', tail=f'  ~{WIDE_LAPS} laps  +0.00%'),),),
        level=True,
        tip='Fuel left, how many laps it lasts, and how much you saved or burnt more than usual this lap',
    ),
    Section(
        'fuelfinish',
        'Fuel to finish',
        ((Row(f'Finish +{WIDE_LAPS} laps', 'medium'),),),
        tip='Laps of fuel to spare (green) or missing (red) at the finish: red means pit for fuel',
    ),
    Section(
        'tires',
        'Tire wear',
        ((Row(f'Tires 100%  ~{WIDE_LAPS} laps', 'medium'),),),
        level=True,
        tip='Tire life left and the laps it lasts; only in events with tire wear',
    ),
    Section(
        'health',
        'Health',
        ((Row('Health 100%', 'medium', tail='  less downforce'),),),
        level=True,
        tip="Your car's health, and when damage costs grip or speed; only in events with damage",
    ),
    Section(
        'carstatus',
        'Vehicle status',
        (
            (
                Row('Health 100%', 'medium', tail='  less downforce', level=(1.0, 'ahead', 'health')),
                Row(f'Tires 100%  ~{WIDE_LAPS} laps', 'medium', level=(0.8, 'ahead', 'tires')),
                Row(
                    'Fuel 100.0%', 'medium', tail=f'  ~{WIDE_LAPS} laps  +0.00%', level=(0.6, 'ahead', 'fuel')
                ),
                Row(f'Finish +{WIDE_LAPS} laps', 'medium'),
            ),
        ),
        tint_to_rows=True,
        tip='Health, tire wear, fuel and fuel to finish in one box, each with its bar; only the rows the event has',
    ),
    Section(
        'draft',
        'Slipstream',
        (
            (
                Row('Draft 100%', 'medium', tail='  -80% downforce'),
                Row('Playername drafts you 100%', 'medium'),  # race.DRAFTER_NAME_SHOWN letters
                Row('Up to -10% drag, -80% downforce, 30 m, 20°', 'small'),
            ),
        ),
        level=True,
        tip="How strong the slipstream (draft) you're in is, what it costs in downforce, and who is drafting you",
    ),
    Section(
        'speed',
        'Speed and pedals',
        ((Row('000', 'medium', tail=' km/h', slot='000'),),),
        pedals=True,
        tip='Your speed with throttle and brake bars; the gear, rev lights and steering too where turned on',
    ),
    Section('localtime', 'Clock', ((Row('00:00', 'medium'),),), tip="Your computer's clock"),
    Section(
        'players',
        'Nearby cars',
        (
            tuple(
                Row(
                    f'{n}. Playername1234567',
                    'small',
                    tail='  PIT 00.0s',
                    flag='DE',
                    middle='+00.000',
                    tag='PROAM P20',  # the longest class and its place
                    tyre='M',
                )
                for n in range(10, 10 + 8)
            ),
        ),
        tip='The leader and the cars ahead of and behind you on the track, with live gaps; '
        'orange: let them by, blue: a lap down',
        room_below=LIST_ROOM_BELOW,
        room_above=LIST_ROOM_ABOVE,
    ),
    Section(
        'points',
        'Session points',
        (
            tuple(
                Row(
                    f'{n}. Playername12345678',  # race.MAX_NAME_SHOWN letters
                    'small',
                    tail='  +50',  # what the event running gives them (a table's most seen: 50)
                    flag='DE',
                    middle='9999 pts',
                    right='+9999',
                )
                for n in range(97, 97 + SESSION_SAMPLE_ROWS)
            ),
        ),
        tip='Session standings if this event ended now: the leader, the drivers above and below you, '
        'points between you; or everyone',
    ),
    Section(
        'laptimes',
        'Standings',
        (
            (Row('Driver', 'small', 'accent', middle='Best', right='Lap', lead='Gap'),)
            + tuple(
                Row(
                    f'{n}. Playername12345678',  # an 18-letter name (race.LAP_NAME_SHOWN)
                    'small',
                    before='L99',
                    flag='DE',
                    # The first driver has the fastest lap, in its purple (race.SESSION_BEST_COLOR), so
                    # move mode shows how it looks (asked for by the user on 2026-11-20); the others the
                    # widest there.
                    middle='0:00.000' if n == 10 else 'PIT 00.0s',
                    middle_color=SAMPLE_FASTEST_COLOR if n == 10 else 'text',
                    right='CUT 00.0s',  # the widest there: wider than (00.00s), JUMP and 0:00.0
                    tag='PROAM',  # a clan tag or class has up to 5 letters
                    tyre='M',
                    fuel_left=0.5,  # with the Fuel column on (race._only_columns)
                    overall='P20',  # the overall place, in a multi-class race
                    # The gap to the car ahead (a lap behind it: +1 L), or a pit stop's PIT and its time
                    # (race._pit_columns): the widest kept, so a stop moves nothing.
                    lead='PIT 00.0' if n == 11 else '+00.000',
                    lead_color='text',  # never the purple of the name above it
                )
                for n in range(10, 10 + LAP_TIME_ROWS)
            ),
        ),
        snug=True,
        room_below=LIST_ROOM_BELOW,
        tip='Every driver in race order: lap, tires, best and last lap (purple fastest, green own best, '
        'yellow slower), pits, penalties',
    ),
    Section(
        'yellowflag',
        'Yellow flag',
        (
            (
                Row('YELLOW  -  Sector 3', 'title', '#111111', centred=True),
                Row('S3  Playername1234567  respawned', 'small', '#111111'),
                Row('S3  Playername1234567  off track', 'small', '#111111'),
                Row('S4  Playername1234567  stopped', 'small', '#111111'),
            ),
        ),
        background='#ffd400',
        tip='An incident in your sector or the next one: who, where and what happened',
    ),
    Section(
        'shortcut',
        'Penalties',
        # Its bar draining as the penalty runs out (race.shortcut_rows), along the box's bottom: no room of its own.
        ((Row('SHORTCUT  0.0 s', 'title', '#111111', centred=True),),),
        background='#ff8c1a',
        tip='Shortcut and jump-start penalties, with the seconds left',
    ),
    Section(
        'pitstop',
        'Pit stop',
        (
            (
                Row('Pit stop 100.0s', 'title', tail='  ready in 100.0s'),
                Row('Fuel 100.0%', 'medium', tail='  full in 100.0s', level=(0.6, 'ahead', 'fuel')),
                Row(f'Finish +{WIDE_LAPS} laps', 'medium', tail='  enough in 100.0s'),
                Row('Tires 100%', 'medium', tail='  change 100.0s', level=(0.8, 'ahead', 'tires')),
                Row('Health 100%', 'medium', tail='  repaired in 100.0s', level=(1.0, 'ahead', 'health')),
                *(
                    Row(name, 'small', tail='  picked', middle=f'~{WIDE_LAPS} laps', tyre=name[0])
                    for name in ('Soft', 'Medium', 'Hard')
                ),
                Row('Stopped: steer left or right to pick', 'small'),  # race.PICK_TIRES
            ),
        ),
        tint_to_rows=True,
        car=True,
        tip='In the pits: seconds until fuel, tires and repairs are done, and the tire compound you picked',
    ),
    Section(
        'leader',
        'Race leader',
        ((Row('New Race Leader  -  Playername1234567', 'title', BANNER_TEXT, centred=True),),),
        background=BANNER_BACK,
        banner=True,
        end=WINNER_FLAG_SHARE,  # the winner's flag (the picture's flag part)
        tip='A new race leader, once they have led for 5 s, the final lap as it begins, and the race winner',
    ),
    Section(
        'fastest',
        'Fastest lap',
        (
            (
                Row(
                    'Fastest Lap  -  Playername1234567',
                    'title',
                    BANNER_TEXT,
                    centred=True,
                    tail='  0:00.000',
                    tail_color='#c77dff',
                ),
            ),
        ),
        background=BANNER_BACK,
        banner=True,
        tip='A driver beating the fastest lap of the race, with the time',
    ),
    Section(
        'battle',
        'Battle',
        (
            (
                Row('Battle for P20', 'title', BANNER_TEXT, centred=True),
                Row('Playername1234567  vs  Playername1234567', 'title', BANNER_TEXT, centred=True),
            ),
        ),
        background=BANNER_BACK,
        banner=True,
        tip='While watching a replay or spectating: two cars close together, the one behind closing in',
    ),
    Section(
        'watched',
        'Watched driver',
        (
            (
                Row('Watching', 'title', OVERTAKE_COLOUR, centred=True),
                Row('P20  Playername1234567', 'title', BANNER_TEXT, centred=True),
            ),
        ),
        background=BANNER_BACK,
        banner=True,
        tip='In a replay: the driver the camera turns to, with their place',
    ),
    Section(
        'blueflag',
        'Blue flag',
        (),
        bar=(280, 52),
        drawing='flag',
        tip='A faster car about to lap you is close behind, with its place and driver: let it by',
    ),
    Section(
        'deltabar',
        'Delta bar',
        (),
        bar=(360, 36),
        drawing='delta',
        tip='The live delta as a bar: to the right and green while you gain time, to the left and red while you lose it',
    ),
    Section(
        'radar',
        'Radar',
        (),
        bar=(160, 160),
        drawing='radar',
        tip='Cars beside you or close behind or ahead: red alongside, yellow closing in',
    ),
    Section(
        'trackmap',
        'Track map',
        (),
        bar=(240, 240),
        drawing='map',
        tip='The track from above: you, the leader, and the cars just ahead and behind',
    ),
    Section(
        'pedalgraph',
        'Pedal graph',
        (),
        bar=(300, 136),
        drawing='pedals',
        tip='Your throttle and brake over the last 10 seconds',
    ),
    Section(
        'flagalert',
        'Flag alerts',
        ((Row('Emerald captures the flag  -  Playername1234567', 'title', BANNER_TEXT, centred=True),),),
        background=BANNER_BACK,
        banner=True,
        tip='In capture the flag: a flag taken, dropped or brought home, and by whom',
    ),
    Section(
        'flagfeed',
        'Flag feed',
        (
            tuple(
                Row(
                    'Playername12345678',  # race.MAX_NAME_SHOWN letters
                    'small',
                    tail='  captured the Emerald flag',
                    flag='DE',
                    right='00:00',
                )
                for _row in range(FEED_ROWS)
            ),
        ),
        tip='In capture the flag: the last flags taken, dropped and captured, by whom and when',
    ),
    Section(
        'teamscore',
        'Team score',
        (),
        bar=TEAM_SCORE_SIZE,
        drawing='score',
        tip="In capture the flag: each team's score in TSU's team colours, and how many of its flags are taken",
    ),
    Section(
        'hill',
        'King of the hill',
        (),
        bar=HILL_SIZE,
        drawing='hill',
        tip="In a King of the hill: who is on the hill, each driver's time on it, the time left and when the hill moves",
    ),
    Section(
        'sumo',
        'Sumo',
        (),
        bar=SUMO_SIZE,
        drawing='sumo',
        tip='In a Sumo: how many are still in, who was just pushed out and by whom, the time left and the wrecks of each driver',
    ),
    Section(
        'deathmatch',
        'Deathmatch',
        (),
        bar=DEATHMATCH_SIZE,
        drawing='deathmatch',
        tip="In a deathmatch, with teams or without: each car's health and wrecks, who was just wrecked and by whom, the time left",
    ),
    Section(
        'tagevent',
        'Tag',
        (),
        bar=TAG_SIZE,
        drawing='tagevent',
        tip='In a Tag: who is it, who was just tagged and by whom, how many are still free and the time left',
    ),
    Section(
        'soccer',
        'Soccer score',
        (),
        bar=SOCCER_SIZE,
        drawing='soccer',
        tip='In a Soccer match: the score, the time left, and who scored in which minute; a goal is called out',
    ),
    Section(
        'teams',
        'Teams',
        (),
        bar=LINEUP_SIDE,
        drawing='teams',
        tip='In a team event: who plays with whom, each team under its name and score, with the goals or flags of each player',
    ),
    Section(
        'rocketpanel',
        'Rockets panel',
        (),
        bar=ROCKETS_SIZES['rocketpanel'],
        drawing='rockets',
        tip='In an event with boosters or rockets: a wide bar that fills until you can boost or shoot again, and how many are left',
    ),
    Section(
        'rocketdial',
        'Rockets dial',
        (),
        bar=ROCKETS_SIZES['rocketdial'],
        drawing='rockets',
        tip='In an event with boosters or rockets: a ring that fills until you can boost or shoot again, small enough to stand by the speed',
    ),
    Section(
        'rocketrack',
        'Rockets rack',
        (),
        bar=ROCKETS_SIZES['rocketrack'],
        drawing='rockets',
        tip='In an event with boosters or rockets: a rocket for each one left, the next one filling up',
    ),
    Section(
        'rocketbar',
        'Rockets bar',
        (),
        bar=ROCKETS_SIZES['rocketbar'],
        drawing='rockets',
        tip='In an event with boosters or rockets: a thin bar without a box, to stand close to your car',
    ),
    Section(
        'crosshair',
        'Crosshair',
        (),
        bar=CROSSHAIR_SIZE,
        drawing='crosshair',
        tip='In an event with missiles to shoot: a mark in the middle of the screen, or where you put it, to aim by',
    ),
    Section(
        'pitchmap',
        'Pitch map',
        (),
        bar=PITCH_SIZES['pitchmap'],
        drawing='pitch',
        tip='In a Soccer match: the whole stadium from above with every car and the ball, sides as in TSU\'s Soccer camera',
    ),
    Section(
        'pitchclose',
        'Pitch close-up',
        (),
        bar=PITCH_SIZES['pitchclose'],
        drawing='pitchclose',
        tip='In a Soccer match: the pitch around your car, turning with it, and where the ball and the goal to shoot at are',
    ),
    Section(
        'arenamap',
        'Arena map',
        (),
        bar=ARENA_MAP_SIZE,
        drawing='arena',
        tip='In an arena event but Soccer: the arena from above, learnt as it is driven, with every car and who carries a flag',
    ),
    Section(
        'lapline',
        'Lap line',
        (),
        bar=(375, 64),
        drawing='line',
        tip='The lap as a line from start to finish, with each car where it is on it',
    ),
    Section(
        'compass',
        'Compass',
        (),
        bar=(150, 176),  # the dial, and the degrees above it
        drawing='compass',
        tip="Which way your car points, in degrees clockwise from north (from the track's sun)",
    ),
)
# The Standings of arena events (asked for by the user on 2026-12-23): the same section, with its own place, look, columns
# and options (settings.StandingsOptions). TurboHUD shows the one of the two the event is for.
EVERY_RACE_SECTION += tuple(
    replace(
        section,
        name='arenatimes',
        label='Arena standings',
        tip="Every driver in an arena event, in TSU's own order: the Standings of those events, set up on their own",
    )
    for section in EVERY_RACE_SECTION
    if section.name == 'laptimes'
)
# And their own watched driver (asked for by the user on 2026-12-24): only the name, as there is no place to tell.
EVERY_RACE_SECTION += tuple(
    replace(
        section,
        name='arenawatched',
        label='Arena watched driver',
        samples=((replace(section.samples[0][-1], text='Playername1234567'),),),
        tip='While watching an arena event: the name of the driver the camera follows',
    )
    for section in EVERY_RACE_SECTION
    if section.name == 'watched'
)
# Sections built but not offered yet (asked for by the user on 2026-11-20: the compass, not for players
# for now). Left out of RACE_SECTIONS, they get no window, no row in the panel and no options; their
# places in the settings and the presets are kept for when they come (app.save, save_preset).
COMPASS_AVAILABLE = False
HIDDEN_SECTIONS = frozenset() if COMPASS_AVAILABLE else frozenset({'compass'})
# The player's own images (core.pictures): the app has them beside RACE_SECTIONS, each free until it is given a file.
IMAGE_NAMES = tuple(f'image{number}' for number in range(1, 9))
IMAGES_HEADING = 'Your images'
IMAGE_SECTIONS = tuple(
    Section(
        name,
        f'Image {number}',
        (),
        bar=(200, 200),
        drawing='image',
        tip='An image of your own, in every event while this layout is in use',
    )
    for number, name in enumerate(IMAGE_NAMES, start=1)
)
RACE_SECTIONS = tuple(section for section in EVERY_RACE_SECTION if section.name not in HIDDEN_SECTIONS)
# Sections off where no layout says (asked for by the user on 2026-11-20): Vehicle status shows what the
# Fuel, Fuel to finish, Tire wear and Health sections do, so it is one to turn on instead of them.
# Session points too (2026-12-11): it shows only in sessions of several events, so it is one to turn on.
# Pit stop (2026-12-16): a large box, so the player turns it on and places it where there is room.
# The pedal graph and the lap line (2026-12-17): more than most players need on the screen.
# The Team score (2026-12-22): it shows only in capture the flag, as Session points only in a session; and King of the
# hill, the Sumo, the Flag alerts, the Soccer score, the Rockets sections and the pitch's (2026-12-23) only in those events.
OFF_AT_FIRST = frozenset(
    {
        'carstatus',
        'points',
        'pitstop',
        'pedalgraph',
        'lapline',
        'teamscore',
        'hill',
        'sumo',
        'deathmatch',
        'tagevent',
        'flagalert',
        'flagfeed',
        'soccer',
        'teams',
        'crosshair',
        'arenamap',
    }
    | set(ROCKETS_SIZES)
    | set(PITCH_SIZES)
)
OFF_AT_FIRST_AT = {
    'points': 'players',
    'flagfeed': 'players',
}  # where one starts, hidden (app.in_fuels_place): else at Fuel's place


def off_where_left_out(places, current):
    """`places` {name: SectionPlace} a preset loads, with each OFF_AT_FIRST section it leaves out
    hidden where it is now (`current`: the settings' places): a preset saved before Vehicle status came
    shows the four sections it stands for, so it is not shown twice. An empty preset loads nothing."""
    if not places:
        return places
    hidden = {
        name: replace(current[name], visible=False)
        for name in (*OFF_AT_FIRST, *IMAGE_NAMES)
        if name not in places and name in current
    }
    return {**hidden, **places}


# Colour choices (asked for by the user on 2026-11-21). A section draws with at most one: colour-blind
# where the player chose it for that section, else Legacy for the car sections where it is on. The blue
# and yellow flags keep their colours whatever is chosen; so does the Crosshair, whose colour is the player's own.
NO_COLOUR_CHOICE = frozenset({'blueflag', 'yellowflag', 'crosshair'})
COLOUR_BLIND_MODES = ('off', 'all', 'chosen')  # Settings.colour_blind
# From TurboHUD's own colours ('#rrggbb', lower case) to the Okabe-Ito palette's, told apart with each of
# the common kinds of colour blindness: green (gaining, a level well up, a personal best) to sky blue, red
# (losing, low, damage) to orange, the fastest lap's purple (which looks blue with red-green colour
# blindness) to reddish purple, dark yellow to vermillion and yellow to its yellow. Others stay.
COLOUR_BLIND = {
    '#5ee07a': '#56b4e9',  # green: ahead, a full bar, a personal best sector
    '#3ecf7a': '#56b4e9',
    '#ff6b6b': '#e69f00',  # red: behind, an empty bar, slowed by damage
    '#ff3b3b': '#e69f00',
    '#e8262c': '#56b4e9',  # the compass's red needle
    '#c77dff': '#cc79a7',  # purple: the fastest lap or sector of anyone
    '#c9a227': '#d55e00',  # dark yellow: a sector slower than your best
    '#ffe14d': '#f0e442',  # yellow: lifting, half a bar, less downforce
    # The HUD styles' accents (turbohud.core.styles, asked for by the user on 2026-12-06): Broadcast's red
    # strip behind a heading and on a banner to the palette's blue, which white text reads on, and
    # Minimal's yellow line to its yellow. Cockpit's blue stays.
    '#e10600': '#0072b2',
    '#e10620': '#0072b2',  # Broadcast Pro's red (2026-12-10), as Broadcast's
    '#ff1f2d': '#0072b2',  # Turbo's red: its lines and blocks
    '#8a2be2': '#cc79a7',  # Turbo's purple block: the fastest lap
    '#ffd23f': '#f0e442',
}
# The car classes' colours (class_registry, the Standings' class lines, names and strips): each category's
# to an Okabe-Ito colour of its own (asked for by the user on 2026-12-06), so GT3's blue and GT4's red, or
# the Formula red and the Touring green, stay apart; the Custom grey stays. Their paler kind too (a class
# known from a driver's car, class_registry.paler).
CLASS_COLOUR_BLIND = {
    class_registry.PROTOTYPE.color: '#cc79a7',  # purple to reddish purple
    class_registry.GT.color: '#56b4e9',  # blue to sky blue
    class_registry.FORMULA.color: '#d55e00',  # red to vermillion
    class_registry.TOURING.color: '#009e73',  # green to bluish green
    class_registry.STOCK.color: '#e69f00',  # orange to orange
    class_registry.RALLY.color: '#f0e442',  # brown to yellow
    class_registry.ONE_MAKE.color: '#0072b2',  # gold to blue
}
COLOUR_BLIND.update({colour.lower(): blind for colour, blind in CLASS_COLOUR_BLIND.items()})
COLOUR_BLIND.update(
    {
        class_registry.paler(colour).lower(): class_registry.paler(blind)
        for colour, blind in CLASS_COLOUR_BLIND.items()
    }
)
# TSU's own colours (asked for by the user on 2026-11-21, read from a screenshot of TSU's HUD): each value
# has its colour, whatever is left of it: health red, tires teal, fuel olive yellow. With Legacy colours on,
# the car sections' bars are in these.
LEGACY_SECTIONS = frozenset({'carstatus', 'fuel', 'fuelfinish', 'tires', 'health', 'pitstop'})
LEGACY_BARS = {'health': '#783c37', 'tires': '#3a7878', 'fuel': '#807927'}


def colour_blind_for(name, colour_blind='off', chosen=()):
    """Whether section `name` draws in colour-blind colours: `colour_blind` (COLOUR_BLIND_MODES) for
    every section or for those `chosen`; never the flags (NO_COLOUR_CHOICE)."""
    if name in NO_COLOUR_CHOICE:
        return False
    return colour_blind == 'all' or (colour_blind == 'chosen' and name in chosen)


def legacy_for(name, colour_blind='off', chosen=(), legacy=False):
    """Whether section `name` draws its bars in TSU's colours (LEGACY_BARS): a car section with Legacy
    colours on, where it is not in colour-blind colours, which win."""
    return legacy and name in LEGACY_SECTIONS and not colour_blind_for(name, colour_blind, chosen)


def shade(colour, colours):
    """`colour` ('#rrggbb', any case) as the colour map `colours` (COLOUR_BLIND, or {}) draws it."""
    return colours.get(colour.lower(), colour) if colours else colour


def legacy_bar(level, kind):
    """A level bar's (0 to 1, colour) in TSU's colour for `kind` ('health', 'tires', 'fuel'), or as it is
    where TSU has none (LEGACY_BARS)."""
    colour = LEGACY_BARS.get(kind)
    return (level[0], colour) if colour and level else level


# The move-mode panel lists the sections under these headings (asked for by the user on
# 2026-11-11); a section not named here comes under the last.
PANEL_CATEGORIES = (
    ('Timing', ('lap', 'current', 'delta', 'deltabar', 'times', 'laptimes')),
    (
        'Car',
        ('carstatus', 'fuel', 'fuelfinish', 'tires', 'health', 'pitstop', 'draft', 'speed', 'pedalgraph'),
    ),
    (
        'Race',
        (
            'players',
            'points',
            'trackmap',
            'lapline',
            'radar',
            'compass',
            'blueflag',
            'yellowflag',
            'shortcut',
            'leader',
            'fastest',
        ),
    ),
    (
        'While watching',
        ('battle', 'watched'),
    ),  # only then do they show (the user, 2026-12-24: a long Race list)
    # The Teams & Arena page's (asked for by the user on 2026-12-22): the sections made only for team and arena events.
    ('Every arena event', ('arenatimes', 'arenawatched', 'arenamap')),
    ('Team events', ('teams',)),  # in any of them with teams set, empty in the others (the user, 2026-12-24)
    ('Rockets', (*ROCKETS_SIZES, 'crosshair')),  # in any event that has them, a race too
    ('Capture the flag', ('teamscore', 'flagalert', 'flagfeed')),
    ('King of the hill', ('hill',)),
    ('Sumo', ('sumo',)),
    ('Deathmatch', ('deathmatch',)),
    ('Tag', ('tagevent',)),
    ('Soccer', ('soccer', *PITCH_SIZES)),
    ('Other', ('localtime', 'clock')),
)
ARENA_CATEGORIES = frozenset(
    {
        'Every arena event',
        'Team events',
        'Rockets',
        'Capture the flag',
        'King of the hill',
        'Sumo',
        'Deathmatch',
        'Tag',
        'Soccer',
    }
)  # PANEL_CATEGORIES on the Teams & Arena page, not on Racing
# On Racing in their own category and on Teams & Arena last under this one: the same section, one switch, one box (the user,
# 2026-12-24: who leads a session of arena events on points).
ON_BOTH_PAGES = {'points': 'Every arena event'}


def speed_section(section, gear, steering=False):
    """The speed section with the gear above the speed and rev lights below it (`gear`: the
    option "Gear and revs", asked for by the user on 2026-11-13 in the speedometer, like a race
    car's dash), and with `steering` a steering bar below those (asked for by the user on
    2026-11-28), or as it is without them."""
    if gear:
        section = replace(section, samples=((Row('6', 'big'), *section.samples[0]),), level=True)
    return replace(section, steer=True) if steering else section


def joined_group(chosen, groups, letters):
    """The group the sections `chosen` (names, in the order picked) go in together, for the panel's Group selected
    (asked for by the user on 2026-12-11): the group of the first one already in a group (the others join it),
    else the first of `letters` no section is in; None when every letter is taken. `groups`: {name: its group,
    '' for none} of every section."""
    for name in chosen:
        if groups.get(name):
            return groups[name]
    used = set(groups.values())
    return next((letter for letter in letters if letter not in used), None)


def group_tint_boxes(members):
    """{group: (x, y, width, height)}: one box round each group's tinted sections, for one tint
    behind the whole group (asked for by the user on 2026-11-15; on the Mac's one window, where the
    room between them can be drawn too). `members`: (group, (x, y, width, height)) of each section
    that would draw its own tint; one in no group ('') keeps its own."""
    boxes = {}
    for group, (x, y, width, height) in members:
        if not group:
            continue
        if group in boxes:
            left, top, w, h = boxes[group]
            right, bottom = max(left + w, x + width), max(top + h, y + height)
            left, top = min(left, x), min(top, y)
            boxes[group] = (left, top, right - left, bottom - top)
        else:
            boxes[group] = (x, y, width, height)
    return boxes


NEARBY_SHORT_ROWS = 4  # Nearby cars' short list: the leader, the car ahead, you, the car behind


def status_kinds(rows):
    """The kinds of Vehicle status rows in `rows`, in order: each row's first word ('Health', 'Tires', 'Fuel',
    'Finish'). What its box is made for (car_status_section)."""
    return tuple(dict.fromkeys(row.text.split(' ', 1)[0] for row in rows if row.text))


STATUS_WORDS = {
    'health': 'Health',
    'tires': 'Tires',
    'fuel': 'Fuel',
    'fuelfinish': 'Finish',
}  # a row's first word


def status_parts_rows(rows, parts):
    """Vehicle status's `rows` of the `parts` it shows (Settings.car_status_parts: 'health', 'tires', 'fuel',
    'fuelfinish'), the others left out (asked for by the user on 2026-12-09)."""
    words = {STATUS_WORDS[part] for part in parts if part in STATUS_WORDS}
    return [row for row in rows if row.text.split(' ', 1)[0] in words]


def car_status_section(section, kinds):
    """The Vehicle status `section` with only the sample rows of `kinds` (status_kinds): its box as tall as
    the rows the race shows, so the panel drawn to its rows fills it (reported by the user on 2026-12-06:
    the panel shorter than its box in an event with fewer rows). Without kinds, or none of them among the
    samples, the section as it is."""
    kept = tuple(row for row in section.samples[0] if row.text.split(' ', 1)[0] in kinds)
    return replace(section, samples=(kept,)) if kept else section


def first_rows(section, count, rules=()):
    """`section` with only the first `count` rows of each sample: the Standings' box as tall as the drivers
    in the race, not the 20 its samples hold (asked for by the user on 2026-12-06: its background as high
    as there are drivers). `rules`: the race's rows' class lines (Row.rule) by place, put on the sample
    rows in the same places, so the box has the room between the classes (RULE_GAP; reported by the user
    on 2026-12-07: without it the last driver was cut off). The section as it is where `count` is not fewer
    and there are no class lines."""
    if count <= 0 or (all(count >= len(rows) for rows in section.samples) and not any(rules)):
        return section

    def kept(rows):
        return tuple(
            replace(row, rule=rules[index]) if index < len(rules) and rules[index] else row
            for index, row in enumerate(rows[:count])
        )

    return replace(section, samples=tuple(kept(rows) for rows in section.samples))


def fitted_rows(section, rows_fit):
    """`section` as a box fitted to the race's rows measures it (app.fit_standings_rows): `rows_fit` is
    (their number, the box's height, their class lines), or None for the section as it is."""
    if not rows_fit:
        return section
    return first_rows(section, rows_fit[0], rows_fit[2] if len(rows_fit) > 2 else ())


def kept_box(section, rows_fit, place, font, measure, ink):
    """Move mode's check of a text section's box at `place` (app.keep_text_boxes): as large as its text needs,
    any room added kept. A box fitted to the race's rows (`rows_fit`, as fitted_rows takes it, or None) is measured
    by those rows, as its drag is: by its 20 samples it went back to their height after every resize (reported for
    the Mac on 2026-12-07)."""
    return text_box(fitted_rows(section, rows_fit), place, font, measure, ink)


def points_section(section, everyone):
    """Session points made for every driver (`everyone`, asked for by the user on 2026-12-24): as many sample rows as
    the Standings have, its box then fitted to the drivers there are (app.fit_standings_rows); else as it is."""
    if not everyone:
        return section
    row = section.samples[0][0]
    return replace(section, samples=((row,) * LAP_TIME_ROWS,))


def players_section(section, short, codes=False, fuel=False):
    """Nearby cars made for its short list (`short`: the leader, the car ahead, you and the car
    behind, asked for by players on 2026-11-15), so its box is 4 rows tall, or as it is; with `codes` (the drivers by
    their three-letter codes) room for a code, not a whole name; with `fuel` room for the fuel bars beside the
    tires, as the Standings' Fuel column (asked for by the user on 2026-12-15)."""
    if not short and not codes and not fuel:
        return section
    rows = section.samples[0][:NEARBY_SHORT_ROWS] if short else section.samples[0]
    if codes:
        rows = tuple(with_code_room(row) for row in rows)
    if fuel:
        rows = tuple(replace(row, fuel_left=0.5) for row in rows)
    return replace(section, samples=(tuple(rows),))


CODE_ROOM = 'WWW'  # the widest three-letter code: a driver's room with the codes on (core.codes)
# Nearby cars' PIT after a code, its widest with both its timers (race._pit_tail): a whole name was cut to make room
# for it, a code is not, so its room is kept (a car in the pits lost its code to '…' without it).
CODE_PIT_ROOM = '  PIT 00.0s (00.00s)'


def with_code_room(row):
    """A sample driver's row with CODE_ROOM for its name ('10. Playername12345678' -> '10. WWW') and, where it has
    one, CODE_PIT_ROOM for what follows it; others as they are."""
    number, dot, _name = row.text.partition('. ')
    if not (dot and number.strip().isdigit()):
        return row
    return replace(row, text=f'{number}. {CODE_ROOM}', tail=CODE_PIT_ROOM if row.tail else row.tail)


def panel_categories(sections):
    """[(heading, [sections])] for the move-mode panel, in PANEL_CATEGORIES' order, the player's images last, empty
    headings left out; one heading alone is no heading ('', [all])."""
    named = {name: index for index, (_heading, names) in enumerate(PANEL_CATEGORIES) for name in names}
    found = [(heading, []) for heading, _names in PANEL_CATEGORIES]
    images = [section for section in sections if section.name in IMAGE_NAMES]
    for section in sections:
        if section not in images:
            found[named.get(section.name, len(found) - 1)][1].append(section)
    order = {name: place for _heading, names in PANEL_CATEGORIES for place, name in enumerate(names)}
    kept = [
        (heading, sorted(listed, key=lambda s: order.get(s.name, len(order))))
        for heading, listed in found
        if listed
    ]
    if images:
        kept.append((IMAGES_HEADING, images))
    if len(kept) == 1:
        return [('', kept[0][1])]
    return kept


CLOCK_SECTIONS = (
    Section(
        'clock',
        'Time since start',
        ((Row('TurboHUD - time since start', 'title'), Row('00:00', 'big')),),
        tip="How long TurboHUD has been running; shown only while there's no race",
    ),
    Section('localtime', 'Clock', ((Row('00:00', 'medium'),),), tip="Your computer's clock"),
)


# The Clock as a round face with hands (asked for by the user on 2026-12-09, the option Analogue on its card):
# a square box, its side in medium text sizes, so Size px and a corner drag size it as any text section.
ANALOGUE_CLOCK = 'analogue-clock'
ANALOGUE_SIDE = 4.0  # the face's width across, in medium text sizes


def analogue_side(scale):
    """The analogue clock's box side at `scale`."""
    return max(8, round(ANALOGUE_SIDE * Sizes.for_scale(scale).medium))


def clock_hands(text):
    """(hour hand, minute hand) angles in degrees clockwise from 12 for a time 'HH:MM' (local_time_rows); the
    hour hand moves on with the minutes. (0, 0) where the text is no time."""
    hours, _colon, minutes = text.strip().partition(':')
    try:
        hour, minute = int(hours) % 12, int(minutes) % 60
    except ValueError:
        return 0.0, 0.0
    return (hour + minute / 60) * 30.0, minute * 6.0


def _turbo_size(section, scale, measure=None):
    from turbohud.core.turbo import card_size  # it takes its sizes from here

    return card_size(section, scale, measure)


def base_size(section, scale, measure):
    """(width, height) of a section at scale 1 of its own: as wide as its usual content
    (the first sample, and its pedal bars) and as tall as its tallest."""
    if section.layout == ANALOGUE_CLOCK:
        side = analogue_side(scale)
        return side, side
    if section.layout in GAUGE_LAYOUTS:
        return gauges_size(section.samples[0], scale, measure, section.layout == GAUGES_STACKED)
    if section.layout == SPEED_ROW_LAYOUT:
        return speed_row_size(section, scale, measure)
    if section.layout in BAR_LAYOUTS:
        return bar_size(section, scale, measure)
    if section.layout == RING_LAYOUT:
        return ring_size(section, scale, measure)
    if section.layout in LEADER_LAYOUTS:
        return leader_size(section, scale, measure)
    if section.layout in PENALTY_LAYOUTS:
        return penalty_size(section, scale, measure)
    if section.layout == LAPS_LAYOUT:
        box = laps_box(scale, section.sectors)
        return round(box.width), round(box.height)
    if section.layout in TILES_LAYOUTS:
        return tiles_size(section, scale)
    if section.layout in TURBO_CARDS:
        return _turbo_size(section, scale, measure)
    if section.bar:
        return round(section.bar[0] * scale), round(section.bar[1] * scale)
    sizes = [content_size(rows, scale, measure, section.spacing) for rows in section.samples]
    extra = pedal_space(scale) if section.pedals else 0
    below = (level_space(scale) if section.level else 0) + (steer_space(scale) if section.steer else 0)
    height = max(h for _w, h in sizes) + below
    return sizes[0][0] + extra + end_room(section, height) + car_room(section, scale), height


CAR_ROWS = 5  # the car is as tall as this many of its section's rows: those a stop has all through
CAR_WIDTH = 0.5  # its room's width, as a share of its height: TSU's widest body is 0.47 of its length


def car_size(section, scale):
    """(width, height) of the room for the car drawn beside a section's rows (Section.car) at `scale`, the same
    however many rows it shows, so that the car stays as it is when the compounds' rows go."""
    rows = section.samples[0][:CAR_ROWS]
    sizes = Sizes.for_scale(scale, section.spacing)
    height = content_size(rows, scale, lambda _text, _size: 0, section.spacing)[1] - sizes.margin
    return round(height * CAR_WIDTH), height


def car_room(section, scale):
    """How much wider the car makes its section's box; its rows begin that much further right. 0 without one."""
    if not section.car:
        return 0
    return car_size(section, scale)[0] + Sizes.for_scale(scale, section.spacing).margin


# The Cockpit style's Vehicle status (turbohud.core.styles, asked for by the user on 2026-12-06, from the
# concept): one panel holding a gauge for each row, side by side (GAUGES_LAYOUT) or, with the option
# "Vehicle status gauges one under another", one under another (GAUGES_STACKED). A gauge is a ring for the
# row's bar with its value inside; side by side its name and note go below the ring, one under another at
# its right. Its rows come laid out (styles.laid_out): the name as `text`, the value as `right`, the note
# as `tail`, the bar as `level`. Sized here, so its box fits, drags and takes a text size as any section.
GAUGES_LAYOUT = 'cockpit-gauges'
GAUGES_STACKED = 'cockpit-gauges-stacked'
GAUGE_LAYOUTS = (GAUGES_LAYOUT, GAUGES_STACKED)
GAUGE_RING = 3.0  # the ring's width across side by side, in medium text sizes
GAUGE_RING_STACKED = 2.4  # one under another
GAUGE_STROKE = 0.1  # its line, as a share of its width across
GAUGE_VALUE = 0.72  # the value inside it, in medium text sizes (smaller where it would not fit)
GAUGE_PAD = 10  # round a gauge in the panel, at scale 1
GAUGE_GAP = 5  # between a gauge's ring and its name
GAUGE_LINE = 1.3  # a line of the name or note, in small text sizes


@dataclass(frozen=True)
class GaugeBox:
    """Where a gauge's parts go, from its own top left in the panel; every gauge has the same."""

    width: float
    height: float
    ring: float  # the ring's width across
    ring_left: float
    ring_top: float
    text_left: float | None  # one under another: where the name and note begin; side by side None, centred
    label_baseline: float  # the name's (one under another: where there is no note)
    note_baseline: float  # the note's
    value_size: int
    label_size: int
    line: float  # from the name's baseline to the note's
    stacked: bool


def _gauge_measures(scale, stacked):
    sizes = Sizes.for_scale(scale)
    ring = round((GAUGE_RING_STACKED if stacked else GAUGE_RING) * sizes.medium)
    pad, gap = max(2, round(GAUGE_PAD * scale)), max(1, round(GAUGE_GAP * scale))
    return sizes, ring, pad, gap, GAUGE_LINE * sizes.small


def gauge_box(rows, scale, measure, stacked=False):
    """The GaugeBox of each gauge of `rows` (the widest name or note sets their width)."""
    sizes, ring, pad, gap, line = _gauge_measures(scale, stacked)
    value_size = max(6, round(GAUGE_VALUE * sizes.medium))
    widest = max(
        (
            measure(steady_text(text), sizes.small)
            for row in rows
            for text in (row.text, row.tail.strip())
            if text
        ),
        default=0,
    )
    if stacked:
        height = 2 * pad + ring
        middle = pad + ring / 2 + sizes.small * 0.35  # a single line's baseline, level with the ring's middle
        return GaugeBox(
            2 * pad + ring + 2 * gap + widest,
            height,
            ring,
            pad,
            pad,
            pad + ring + 2 * gap,
            middle,
            middle + line / 2,
            value_size,
            sizes.small,
            line,
            True,
        )
    label_baseline = pad + ring + gap + sizes.small
    return GaugeBox(
        max(ring, widest) + 2 * pad,
        _across_height(rows, scale),
        ring,
        None,
        pad,
        None,
        label_baseline,
        label_baseline + line,
        value_size,
        sizes.small,
        line,
        False,
    )


def _across_height(rows, scale):
    _sizes, ring, pad, gap, line = _gauge_measures(scale, False)
    lines = 2 if any(row.tail.strip() for row in rows) else 1
    return round(2 * pad + ring + gap + lines * line)


def gauges_height(rows, scale, stacked=False):
    """How tall the panel of gauges for `rows` is: one gauge's height side by side, all of theirs one
    under another."""
    if stacked:
        _sizes, ring, pad, _gap, _line = _gauge_measures(scale, True)
        return round(max(1, len(rows)) * (2 * pad + ring))
    return _across_height(rows, scale)


def gauges_size(rows, scale, measure, stacked=False):
    """(width, height) of the panel of gauges for `rows`."""
    if not rows:
        return 1, 1
    box = gauge_box(rows, scale, measure, stacked)
    if stacked:
        return round(box.width), round(len(rows) * box.height)
    return round(len(rows) * box.width), round(box.height)


def gauge_places(count, box, width=None, centred=False):
    """The top left of each of `count` gauges (GaugeBox `box`) in a box `width` wide: side by side or one
    under another from the top left, or in the middle across with `centred` (its Mid text)."""
    whole = box.width if box.stacked else count * box.width
    left = max(0.0, (width - whole) / 2) if centred and width is not None else 0.0
    if box.stacked:
        return [(left, index * box.height) for index in range(count)]
    return [(left + index * box.width, 0.0) for index in range(count)]


# The Minimal style's speed (turbohud.core.styles, asked for by the user on 2026-12-06, from the concept):
# side by side, the speed with its unit above it at the left, the rev lights as dots above the gear in the
# middle (with Gear and revs on), and the running lap with LAP above it at the right; the pedal bars at
# the box's edges and the steering bar below, as in any style. Its rows come laid out (styles.laid_out):
# the gear a 'big' row without a slot, the speed the row with its unit in `tail`, the running lap the row
# whose slot is LAP_SLOT. Sized here, so its box fits, drags and takes a text size as any section.
SPEED_ROW_LAYOUT = 'minimal-speed'
LAP_SLOT = '0:00.000'  # the running lap's row: as wide as the widest lap time
SPEED_GEAR = 1.75  # the gear's size, in big text sizes
SPEED_APART = 22  # between two columns, at scale 1
SPEED_LABEL_GAP = 4  # between a label (or the rev lights) and the number under it, at scale 1
SPEED_PAD = 6  # above and below, at scale 1
CAP_SHARE = 0.72  # a capital's height, as a share of its font size: to place the columns before drawing


@dataclass(frozen=True)
class SpeedColumn:
    """One column of the Minimal speed: its kind ('speed', 'gear' or 'lap'), its row, where it starts and
    how wide it is."""

    kind: str
    row: Row
    left: float
    width: float


@dataclass(frozen=True)
class SpeedRowBox:
    """Where the Minimal speed's parts go, from the box's top left (speed_row_box)."""

    width: float
    height: float
    columns: tuple  # SpeedColumn, left to right
    label_size: int
    number_size: int
    gear_size: int
    baseline: float  # every number's and the gear's
    label_baseline: float  # the labels' (KM/H, LAP)
    dots_top: float  # the rev lights' band above the gear
    dots_height: float
    steer_top: float  # where the steering bar goes, with Steering on


def speed_parts(rows):
    """{'gear': row, 'speed': row, 'lap': row, 'delta': row, 'fuel': row, 'finish': row} of the Minimal speed's,
    the Broadcast bar's or the Cockpit card's rows (each where there is one)."""
    parts = {}
    for row in rows:
        if row.slot == LAP_SLOT:
            parts['lap'] = row
        elif row.slot == BAR_DELTA_SLOT:
            parts['delta'] = row
        elif row.slot == FUEL_SLOT:
            parts['fuel'] = row
        elif row.slot == FINISH_SLOT:
            parts['finish'] = row
        elif row.tail.strip():
            parts['speed'] = row
        elif row.style == 'big' and 'gear' not in parts and not row.slot:
            parts['gear'] = row
    return parts


def speed_label(row):
    """The label above the speed: its unit in capitals ('KM/H')."""
    return row.tail.strip().upper()


LAP_LABEL = 'LAP'


def speed_row_box(rows, scale, measure, pedals=True, steer=False, width=None):
    """The SpeedRowBox for `rows` (a section's sample: the box keeps its size as the numbers change) at
    `scale`; with `width`, its columns in the middle of a box that wide (else from its left)."""
    sizes = Sizes.for_scale(scale)
    parts = speed_parts(rows)
    label, number = sizes.small, sizes.big
    gear = round(sizes.big * SPEED_GEAR)
    apart = round(SPEED_APART * scale)
    label_gap = max(1, round(SPEED_LABEL_GAP * scale))
    pad = max(1, round(SPEED_PAD * scale))

    def steady(text, size):
        return measure(steady_text(text), size) if text else 0

    widths = []
    if 'speed' in parts:
        row = parts['speed']
        widths.append(
            ('speed', row, max(steady(row.slot or row.text, number), steady(speed_label(row), label)))
        )
    if 'gear' in parts:
        row = parts['gear']
        widths.append(('gear', row, max(steady('0', gear), REV_DOTS_SHARE * gear)))
    if 'lap' in parts:
        row = parts['lap']
        widths.append(('lap', row, max(steady(LAP_SLOT, number), steady(LAP_LABEL, label))))
    side = pedal_space(scale) // 2 if pedals else 0  # the pedal bars' room at each edge
    content = sum(w for _kind, _row, w in widths) + apart * max(0, len(widths) - 1)
    whole = content + 2 * (side + sizes.margin)
    start = side + sizes.margin
    if width is not None and width > whole:
        start += (width - whole) / 2
    columns, x = [], start
    for kind, row, w in widths:
        columns.append(SpeedColumn(kind, row, x, w))
        x += w + apart
    tall_side = label * CAP_SHARE + label_gap + number * CAP_SHARE
    dots = label * CAP_SHARE
    tall_gear = (dots + label_gap + gear * CAP_SHARE) if 'gear' in parts else 0
    content_height = max(tall_side, tall_gear)
    baseline = pad + content_height
    steer_top = baseline + round(STEER_GAP * scale) + pad // 2
    height = baseline + pad + (steer_space(scale) if steer else 0)
    return SpeedRowBox(
        whole,
        round(height),
        tuple(columns),
        label,
        number,
        gear,
        baseline,
        baseline - number * CAP_SHARE - label_gap,
        baseline - gear * CAP_SHARE - label_gap - dots,
        dots,
        steer_top,
    )


REV_DOTS_SHARE = (
    1.6  # the rev lights' width above the gear, in gear sizes (the gear's column at least that wide)
)


def speed_row_size(section, scale, measure):
    """(width, height) of the Minimal speed's box for `section` (laid out) at `scale`."""
    box = speed_row_box(section.samples[0], scale, measure, section.pedals, section.steer)
    return round(box.width), round(box.height)


# The Broadcast style's speed as the concept's bottom bar (asked for by the user on 2026-12-06): one slab,
# side by side, CURRENT and the running lap, VS BEST and the delta on a block in its colour, the gear in
# the accent with the speed and its unit beside it under the rev lights as segments, and THR and BRK as
# bars across; the steering bar below, with Steering on. The rows as for the Minimal speed (speed_parts),
# with the delta row marked by its slot (BAR_DELTA_SLOT).
BAR_LAYOUT = 'broadcast-bar'
# Broadcast Pro's lower bar (asked for by the user on 2026-12-10, the Apex Slash concept): the same columns and
# box as Broadcast's, each drawn on a module of its own (painter.draw_bar, `modules`).
BAR2_LAYOUT = 'broadcast2-bar'
BAR_LAYOUTS = (BAR_LAYOUT, BAR2_LAYOUT)
BAR_DELTA_SLOT = '+00.00'  # the delta's row: as wide as its widest number
BAR_LAP_LABEL = 'CURRENT'
BAR_DELTA_LABEL = 'VS BEST'
BAR_THROTTLE = 'THR'
BAR_BRAKE = 'BRK'
BAR_APART = 26  # between two columns (with a faint line in the middle), at scale 1
BAR_BLOCK_PAD = 6  # round the delta inside its block, at scale 1
BAR_PEDAL_LENGTH = 2.4  # a pedal bar's length, in big text sizes
BAR_UNIT_GAP = 4  # between the speed and its unit, and the gear and the speed, at scale 1
BAR_PAD = 9  # above and below, at scale 1


@dataclass(frozen=True)
class BarBox:
    """Where the Broadcast bar's parts go, from the box's top left (bar_box). Columns: 'lap', 'delta',
    'speed' (the gear, where there is one, then the speed) and 'pedals'."""

    width: float
    height: float
    columns: tuple  # SpeedColumn, left to right
    label_size: int
    number_size: int
    gear_size: int
    gear_width: float  # the gear's part of the speed column; 0 without the gear
    unit_gap: float
    baseline: float  # every number's and the gear's
    label_baseline: float  # the labels' and the rev lights' line (their bottom)
    block_pad: float
    steer_top: float


def bar_box(rows, scale, measure, steer=False, width=None):
    """The BarBox for `rows` (a section's sample, so the box keeps its size) at `scale`; with `width`, its
    columns in the middle of a box that wide (else from its left)."""
    sizes = Sizes.for_scale(scale)
    parts = speed_parts(rows)
    label, number = sizes.small, sizes.big
    gear = round(sizes.big * SPEED_GEAR)
    apart = round(BAR_APART * scale)
    label_gap = max(1, round(SPEED_LABEL_GAP * scale))
    block_pad = max(1, round(BAR_BLOCK_PAD * scale))
    unit_gap = max(1, round(BAR_UNIT_GAP * scale))
    pad = max(1, round(BAR_PAD * scale))

    def steady(text, size):
        return measure(steady_text(text), size) if text else 0

    widths = []
    if 'lap' in parts:
        widths.append(('lap', parts['lap'], max(steady(LAP_SLOT, number), steady(BAR_LAP_LABEL, label))))
    if 'delta' in parts:
        block = steady(BAR_DELTA_SLOT, number) + 2 * block_pad
        widths.append(('delta', parts['delta'], max(block, steady(BAR_DELTA_LABEL, label))))
    gear_width = steady('0', gear) if 'gear' in parts else 0
    if 'speed' in parts:
        row = parts['speed']
        speed = steady(row.slot or row.text, number) + unit_gap + steady(speed_label(row), label)
        widths.append(('speed', row, gear_width + (unit_gap * 2 if gear_width else 0) + speed))
        widths.append(('pedals', row, steady(BAR_BRAKE, label) + unit_gap * 2 + BAR_PEDAL_LENGTH * number))
    content = sum(w for _kind, _row, w in widths) + apart * max(0, len(widths) - 1)
    whole = content + 2 * sizes.margin
    start = sizes.margin
    if width is not None and width > whole:
        start += (width - whole) / 2
    columns, x = [], start
    for kind, row, w in widths:
        columns.append(SpeedColumn(kind, row, x, w))
        x += w + apart
    label_gap += block_pad  # clear of the delta's block
    content_height = max(
        label * CAP_SHARE + label_gap + number * CAP_SHARE, gear * CAP_SHARE if gear_width else 0
    )
    baseline = pad + content_height
    steer_top = baseline + pad
    height = baseline + pad + (steer_space(scale) + pad // 2 if steer else 0)
    return BarBox(
        whole,
        round(height),
        tuple(columns),
        label,
        number,
        gear,
        gear_width,
        unit_gap,
        baseline,
        baseline - number * CAP_SHARE - label_gap,
        block_pad,
        steer_top,
    )


# The Cockpit style's speed as a gearbox card (asked for by the user on 2026-12-09, from their ideas; a dial before):
# the gear big in a ring that fills round with the revs (270 degrees, from the bottom left), at the left of a
# card with round ends holding the rev lights over the speed and the running lap, each under a small label,
# and a strip along the card's foot with the fuel. The pedal bars at the box's edges, the steering bar below.
# Only with Gear and revs on (no revs to show without); else the speed as it comes.
RING_LAYOUT = 'cockpit-ring'
RING_ACROSS = 2.9  # the ring's width across, in big text sizes
RING_PAD = 4  # above and below, at scale 1
RING_CARD = 0.74  # the card's height, as a share of the ring's
RING_NUMBER = 1.05  # the speed's and the lap's size, in big text sizes
RING_SPEED_COLUMN = 2.6  # the speed's column, in its sizes: three of the style's wide digits
RING_LAP_COLUMN = 4.6  # the running lap's column ('1:18.4')
FUEL_SLOT = 'fuel-strip'  # the fuel's row in the Cockpit speed (styles.speed_contents)
FINISH_SLOT = 'fuel-finish'  # and the fuel to finish's, at the strip's right end (the user, 2026-12-09)


@dataclass(frozen=True)
class RingBox:
    """Where the Cockpit gearbox card's parts go, from the box's top left (ring_box)."""

    width: float
    height: float
    ring: float  # its width across
    ring_left: float
    ring_top: float
    gear_size: int
    speed_size: int  # the speed's and the lap's digits
    steer_top: float
    card: tuple = (0.0, 0.0, 0.0, 0.0)  # (x, y, width, height) of the card behind the text
    content_left: float = 0.0  # where the rev lights and the speed begin
    lap_left: float = 0.0  # where the running lap begins
    content_right: float = 0.0  # where the rev lights end
    lights_middle: float = 0.0  # the rev lights' middle, down
    label_size: int = 0
    label_baseline: float = 0.0  # KM/H and LAP
    number_baseline: float = 0.0  # the speed and the lap
    strip: tuple = (0.0, 0.0, 0.0, 0.0)  # (x, y, width, height) of the fuel strip


def ring_box(scale, pedals=True, steer=False):
    """The RingBox at `scale`, the box as tight round it as its pedal bars allow."""
    sizes = Sizes.for_scale(scale)
    ring = round(sizes.big * RING_ACROSS)
    pad = max(1, round(RING_PAD * scale))
    side = pedal_space(scale) // 2 if pedals else 0
    left = side + sizes.margin
    number = max(6, round(sizes.big * RING_NUMBER))
    label = max(6, round(sizes.small * 0.8))
    card_height = ring * RING_CARD
    card_top = pad + (ring - card_height) / 2 - ring * 0.06
    content_left = left + ring + sizes.big * 0.45
    lap_left = content_left + number * RING_SPEED_COLUMN + sizes.big * 0.6
    content_right = lap_left + number * RING_LAP_COLUMN
    card_right = content_right + card_height * 0.4
    strip_height = card_height * 0.32
    strip_top = card_top + card_height - strip_height * 0.4
    strip_left = left + ring * 0.8
    height = max(pad + ring, strip_top + strip_height) + pad
    steer_top = height
    if steer:
        height += steer_space(scale) + pad
    return RingBox(
        round(card_right + sizes.margin + side),
        round(height),
        ring,
        left,
        pad,
        round(sizes.big * SPEED_GEAR),
        number,
        steer_top,
        card=(left + ring * 0.45, card_top, card_right - left - ring * 0.45, card_height),
        content_left=content_left,
        lap_left=lap_left,
        content_right=content_right,
        lights_middle=card_top + card_height * 0.17,
        label_size=label,
        label_baseline=card_top + card_height * 0.43,
        number_baseline=card_top + card_height * 0.43 + label * 0.35 + number * CAP_SHARE,
        strip=(strip_left, strip_top, card_right - card_height * 0.3 - strip_left, strip_height),
    )


def ring_size(section, scale, measure):
    """(width, height) of the Cockpit dial's box for `section` at `scale` (no text widths needed)."""
    box = ring_box(
        scale, False, section.steer
    )  # its pedals as arcs in the ring (2026-12-12), none at its sides
    return round(box.width), round(box.height)


# The Broadcast style's race leader banner as in the concept (asked for by the user on 2026-12-06): a block
# of the accent at the left with P1 in it, then the title small (NEW RACE LEADER, RACE WINNER) over the
# driver's name; the winner's checkered flag at the right end as in every style. Its rows come laid out as
# two (styles.LEADER_ROWS): the title, then the name.
LEADER_LAYOUT = 'broadcast-leader'
FASTEST_LAYOUT = 'broadcast-fastest'  # the fastest lap banner in Broadcast (styles.BROADCAST_FASTEST)
# Broadcast Pro (asked for by the user on 2026-12-10, the Apex Slash concept): the leader banner in the same box
# as Broadcast's, drawn with slanted ends; the fastest lap, battle and watched driver banners as a slanted slab with
# their title on a block (styles.broadcast2_banner_rows); its penalty box the size of Broadcast's.
LEADER2_LAYOUT = 'broadcast2-leader'
LEADER_LAYOUTS = (LEADER_LAYOUT, LEADER2_LAYOUT)
BANNER2_LAYOUT = 'broadcast2-banner'
# Broadcast Pro's fastest lap (the user's concept, 2026-12-10): an outlined slab, a stopwatch, FASTEST LAP | the driver,
# the time in the fastest lap's colour.
FASTEST2_LAYOUT = 'broadcast2-fastest'
# The Penalties box in Broadcast and Cockpit (asked for by the user on 2026-12-08, from a player: the same orange
# box in every style): drawn as one graphic (penalty_box), its box exactly as large.
BROADCAST_PENALTY = 'broadcast-penalty'
BROADCAST2_PENALTY = 'broadcast2-penalty'
COCKPIT_PENALTY = 'cockpit-penalty'
PENALTY_LAYOUTS = (BROADCAST_PENALTY, BROADCAST2_PENALTY, COCKPIT_PENALTY)
# The Cockpit banners (the user, 2026-12-09: the other sections in the look of those made from their ideas): a card
# with the title in a box of the banner's colour at its left, as the Standings' flag box, the rest after it.
COCKPIT_BANNER = 'cockpit-banner'
# The Turbo style's cards (asked for by the user on 2026-12-16): placed by turbohud.core.turbo, drawn by turbohud.hud.turbo.
TURBO_CARD = 'turbo-card'  # a value with its label, note and bar: Fuel, Tire wear, Current lap ...
TURBO_TILES = 'turbo-tiles'  # Race progress
TURBO_CLOCK = 'turbo-clock'
TURBO_LAPS = 'turbo-laps'
TURBO_CAR = 'turbo-car'  # Vehicle status round the car
TURBO_BANNER = 'turbo-banner'  # every banner, the Yellow flag and the Penalties
TURBO_NAME = 'turbo-name'  # the Arena watched driver: only a name
TURBO_DASH = (
    'turbo-dash'  # Speed and pedals: the gear in a ring of the revs, the speed, the pedals and the fuel
)
TURBO_FORMULA = 'turbo-formula'  # the speedometers to choose instead (core.speedometers)
TURBO_RALLY = 'turbo-rally'
TURBO_HYPERCAR = 'turbo-hypercar'
TURBO_VIRTUAL = 'turbo-virtual'
TURBO_SPEEDS = (TURBO_DASH, TURBO_FORMULA, TURBO_RALLY, TURBO_HYPERCAR, TURBO_VIRTUAL)
TURBO_STOP = 'turbo-stop'  # the Pit stop round the car, with the pit time
TURBO_STRIP = 'turbo-strip'  # the same low and wide (core.pitstops)
COCKPIT_STOP = 'cockpit-stop'  # the Cockpit style's, its values in rings; placed as a Turbo card
PIT_STOPS = (TURBO_STOP, TURBO_STRIP, COCKPIT_STOP)
TURBO_CARDS = (
    TURBO_CARD,
    TURBO_TILES,
    TURBO_CLOCK,
    TURBO_LAPS,
    TURBO_CAR,
    TURBO_BANNER,
    TURBO_NAME,
    *TURBO_SPEEDS,
    *PIT_STOPS,
)
GRAPHIC_LAYOUTS = (
    TURBO_BANNER,
    TURBO_NAME,
    LEADER_LAYOUT,
    FASTEST_LAYOUT,
    COCKPIT_BANNER,
    LEADER2_LAYOUT,
    BANNER2_LAYOUT,
    FASTEST2_LAYOUT,
    *PENALTY_LAYOUTS,
)  # banners whose box is exactly their graphic
LEADER_BADGE = 'P1'
LEADER_BADGE_SIZE = 1.25  # P1's size, in title text sizes
LEADER_PAD = 9  # round the text and in the block, at scale 1
LEADER_GAP = 4  # between the title and the name, at scale 1


@dataclass(frozen=True)
class LeaderBox:
    """Where the Broadcast leader banner's parts go, from the box's top left (leader_box)."""

    width: float
    height: float
    block: float  # the P1 block's width
    text_left: float
    badge_size: int
    title_size: int  # the small title's
    name_size: int
    title_baseline: float
    name_baseline: float


def leader_box(rows, scale, measure, end=0.0):
    """The LeaderBox for `rows` (the title row, then the name's) at `scale`; `end`: the share of its height
    kept at the right end for the winner's flag (Section.end)."""
    sizes = Sizes.for_scale(scale)
    title, name = (rows[0].text, rows[1].text) if len(rows) > 1 else ('', rows[0].text if rows else '')
    small, big = sizes.small, sizes.title
    badge = round(big * LEADER_BADGE_SIZE)
    pad = max(1, round(LEADER_PAD * scale))
    gap = max(1, round(LEADER_GAP * scale))
    block = measure(LEADER_BADGE, badge) + 2 * pad
    text = max(measure(title.upper(), small), measure(name.upper(), big))
    title_baseline = pad + small * CAP_SHARE
    name_baseline = title_baseline + gap + big * CAP_SHARE
    height = name_baseline + pad
    width = block + 2 * pad + text + round(end * height)
    return LeaderBox(
        width, round(height), block, block + pad, badge, small, big, title_baseline, name_baseline
    )


def leader_size(section, scale, measure):
    """(width, height) of the Broadcast leader banner's box for `section` (laid out) at `scale`."""
    box = leader_box(section.samples[0], scale, measure or (lambda text, size: 0), section.end)
    return round(box.width), round(box.height)


PENALTY_LABEL = 'PENALTY'
PENALTY_TITLES = ('SHORTCUT', 'JUMP START')  # what a penalty box may say: room for the longest
PENALTY_SECONDS = '00.0 s'  # the widest seconds left
PENALTY_PAD = 9  # round the text and in the block, at scale 1
PENALTY_GAP = 4  # between the label and the title (Cockpit), at scale 1
PENALTY_BAR = 4  # the Broadcast slab's draining bar along its bottom, at scale 1


@dataclass(frozen=True)
class PenaltyBox:
    """Where a penalty box's parts go in Broadcast and Cockpit, from the box's top left (penalty_box). `lead`:
    Broadcast's PENALTY block, or the width of Cockpit's countdown ring."""

    width: float
    height: float
    lead: float
    text_left: float
    label_size: int
    title_size: int
    label_baseline: float
    title_baseline: float
    pad: float
    bar: float  # the draining bar's height (Broadcast)


def penalty_parts(rows):
    """(title, seconds left as shown, share of the penalty left or None) of a penalty box's row: laid out by
    the style (styles.laid_out_rows), the title as `text`, the seconds as `right`, the share as its level."""
    row = rows[0] if rows else None
    if row is None:
        return '', '', None
    return row.text, row.right, row.level[0] if row.level else None


def penalty_box(rows, scale, measure, layout):
    """The PenaltyBox for `rows` at `scale` in `layout` (one of PENALTY_LAYOUTS). Broadcast: an orange block
    with PENALTY, the title, the seconds big at the right, a draining bar along the bottom. Cockpit: a countdown
    ring with the seconds in it, PENALTY small over the title. Room for the longest title and seconds, so a jump
    start or a long penalty moves nothing."""
    sizes = Sizes.for_scale(scale)
    small, big = sizes.small, sizes.title
    pad = max(1, round(PENALTY_PAD * scale))
    title, seconds, _share = penalty_parts(rows)
    title_width = max(measure(text, big) for text in (*PENALTY_TITLES, title.upper()))
    if layout in (BROADCAST_PENALTY, BROADCAST2_PENALTY):
        bar = max(2, round(PENALTY_BAR * scale))
        lead = measure(PENALTY_LABEL, small) + 2 * pad
        height = pad + big * CAP_SHARE + pad + bar
        seconds_width = max(measure(PENALTY_SECONDS, big), measure(seconds, big))
        width = lead + pad + title_width + 2 * pad + seconds_width + pad
        baseline = (height - bar) / 2 + big * CAP_SHARE / 2
        return PenaltyBox(width, round(height), lead, lead + pad, small, big, baseline, baseline, pad, bar)
    gap = max(1, round(PENALTY_GAP * scale))
    label_baseline = pad + small * CAP_SHARE
    title_baseline = label_baseline + gap + big * CAP_SHARE
    height = title_baseline + pad
    ring = height - pad
    lead = pad / 2 + ring
    text = max(measure(PENALTY_LABEL, small), title_width)
    width = lead + pad + text + pad
    return PenaltyBox(
        width, round(height), lead, lead + pad, small, big, label_baseline, title_baseline, pad, 0
    )


# The Cockpit My laps as a card (asked for by the user on 2026-12-09, from their ideas): the running, best, last and
# the race's fastest lap two by two, each name at the left of its half and its time at the right, and under them
# a block per sector of the lap, its name over a bar, both in the sector's colour (purple, green, dark yellow).
LAPS_LAYOUT = 'cockpit-laps'
LAPS_NAME = 5.0  # a lap's name ('Current'), in its text sizes
LAPS_TIME = 6.6  # its time, in the style's wide digits ('1:22.935')
LAPS_GAP = 1.4  # between the two halves
LAPS_LINE = 1.7  # from one line of laps to the next


@dataclass(frozen=True)
class LapsBox:
    """Where the Cockpit My laps card's parts go, from the box's top left (laps_box)."""

    width: float
    height: float
    size: int  # the names' and times' text size
    pad: float
    half: float  # a half's width: a name and its time
    gap: float
    baselines: tuple  # the two lines of laps
    sectors: tuple  # (top, height) of the sector blocks; () without them


def laps_box(scale, sectors=True):
    """The LapsBox at `scale` (its size needs no text widths: the times are as wide as their slot); without
    `sectors` (Sector bars in My laps off) it ends below the laps."""
    size = max(6, Sizes.for_scale(scale).medium)
    pad = size * 0.85
    half = size * (LAPS_NAME + LAPS_TIME)
    gap = size * LAPS_GAP
    first = pad + size * 0.72
    second = first + size * LAPS_LINE
    top = second + size * 0.75
    height = round(top + size * 2.1 if sectors else second + pad)
    return LapsBox(
        round(2 * pad + 2 * half + gap),
        height,
        size,
        pad,
        half,
        gap,
        (first, second),
        (top, height - top) if sectors else (),
    )


# Cockpit sections as cards of tiles (asked for by the user on 2026-12-09: the other sections in the look of the
# ones made from their ideas): each tile a small grey label in capitals over its value in the style's wide digits,
# as KM/H and LAP over theirs on the gearbox card; a thin line between two tiles. A tile is a Row: its label as the
# text, its value at the right (Row.right) in its colour (Row.color), its size from Row.style.
TILES_LAYOUTS = ('cockpit-progress', 'cockpit-current', 'cockpit-delta', 'cockpit-clock')
TILE_LABEL = 0.42  # a label's size, in its value's
TILE_LETTER = 0.68  # a label's capital's width, in its size (Inter bold)
TILE_DIGIT = 0.7  # a value's character's width, in its size (Orbitron: wide digits, a narrow colon and dot)


@dataclass(frozen=True)
class TilesBox:
    """Where a Cockpit card of tiles' parts go, from the box's top left (tiles_box)."""

    width: float
    height: float
    size: int  # the values' size
    label_size: int
    pad: float
    lefts: tuple  # each tile's left
    widths: tuple  # and its width
    label_baseline: float
    value_baseline: float


def tile_value_size(row, sizes):
    """A tile's value's size: its row's text size, at least the medium one."""
    return max(getattr(sizes, row.style, sizes.medium), sizes.medium)


def tiles_box(rows, scale, least=()):
    """The TilesBox of the tiles `rows` at `scale`; `least`: tiles (a section's sample) each tile is at least as
    wide as, the one at the same place, so a value that changes keeps its room."""
    sizes = Sizes.for_scale(scale)
    size = max((tile_value_size(row, sizes) for row in rows), default=sizes.medium)
    label_size = max(6, round(max(size * TILE_LABEL, sizes.small * 0.8)))  # readable beside a medium value
    pad = size * 0.6
    gap = size * 0.9

    def wide(row):
        return max(len(row.text) * label_size * TILE_LETTER, len(row.right) * size * TILE_DIGIT)

    widths = []
    for index, row in enumerate(rows):
        sample = least[index] if index < len(least) else None
        widths.append(max(wide(row), wide(sample) if sample is not None else 0.0))
    lefts, left = [], pad
    for width in widths:
        lefts.append(left)
        left += width + gap
    width = left - gap + pad if widths else 2 * pad
    labelled = any(row.text for row in (*rows, *least))
    label_baseline = pad + label_size * 0.75 if labelled else pad
    value_baseline = (
        label_baseline + (label_size * 0.45 if labelled else 0.0) + size * 0.8
    )  # no labels: no room
    height = round(value_baseline + pad * 0.85)
    return TilesBox(
        round(width),
        height,
        size,
        label_size,
        pad,
        tuple(lefts),
        tuple(widths),
        label_baseline,
        value_baseline,
    )


def tiles_size(section, scale):
    """(width, height) of a card of tiles (TILES_LAYOUTS) for `section` (laid out) at `scale`: its widest sample."""
    boxes = [tiles_box(rows, scale) for rows in section.samples] or [tiles_box((), scale)]
    return round(max(box.width for box in boxes)), round(max(box.height for box in boxes))


def penalty_size(section, scale, measure):
    """(width, height) of a penalty box (PENALTY_LAYOUTS) for `section` (laid out) at `scale`."""
    box = penalty_box(section.samples[0], scale, measure or (lambda text, size: 0), section.layout)
    return round(box.width), round(box.height)


def bar_size(section, scale, measure):
    """(width, height) of the Broadcast bar's box for `section` (laid out) at `scale`."""
    box = bar_box(section.samples[0], scale, measure, section.steer)
    return round(box.width), round(box.height)


def end_room(section, height):
    """The room at the right end of a section's box after its text (Section.end), in pixels, for
    a box `height` pixels tall: where the race winner's checkered flag goes."""
    return round(section.end * height)


LEVEL_HEIGHT = 8  # the level bar's height below the text, at scale 1


def level_space(scale):
    """The height the level bar adds below a section's text."""
    return round(LEVEL_HEIGHT * scale)


STEER_HEIGHT = 7  # the steering bar's height, at scale 1
STEER_GAP = 4  # between the text (or the rev lights) and the steering bar, at scale 1
STEER_MARKER = 2.0  # the marker's width, as a share of the bar's height


def steer_space(scale):
    """The height the steering bar adds below a section's text and level bar, with its gap."""
    return round((STEER_GAP + STEER_HEIGHT) * scale)


@dataclass(frozen=True)
class SteerBar:
    """The steering bar (hud.steer_bar): a track, its middle, and the marker on it."""

    x: int
    y: int
    width: int
    height: int
    middle: float  # x of the track's middle: straight ahead
    marker: float | None  # x of the marker's middle; None: not known (no marker)
    marker_width: float


def steer_bar(width, top, scale, steering):
    """The steering bar of a box `width` wide, its top at `top`: as wide as the box between its
    margins, the marker in the middle going straight and at an end at full lock (`steering`: -1
    full left to 1 full right, None where not known). Its marker stays wholly on the track."""
    margin = round(MARGIN * scale)
    tall = max(round(STEER_HEIGHT * scale), 3)
    wide = max(width - 2 * margin, 1)
    marker = min(max(tall * STEER_MARKER, 3), wide)
    middle = margin + wide / 2
    at = None
    if steering is not None:
        at = middle + min(max(steering, -1.0), 1.0) * (wide - marker) / 2
    return SteerBar(margin, round(top), wide, tall, middle, at, marker)


def level_bar(width, content_height, scale, fill, color):
    """The level bar below a section's text: as wide as the section between its
    margins, just under the text (whose height with margins is `content_height`), lit
    from the left to `fill` (0 to 1) in `color` ('ahead', 'lift' or 'behind')."""
    margin = round(MARGIN * scale)
    top = content_height - margin // 2
    return Bar(
        margin, top, max(width - 2 * margin, 1), max(level_space(scale), 2), min(max(fill, 0.0), 1.0), color
    )


def row_bars(lines, width, scale):
    """[Bar, ...] for the lines that have their own level bar (Row.level), each right under
    its text as level_bar puts a section's (Vehicle status, asked for by the user on 2026-11-20), as
    wide as the box between its margins."""
    margin = round(MARGIN * scale)
    tall = max(level_space(scale), 2)
    return [
        Bar(
            margin,
            line.baseline + margin - margin // 2,
            max(width - 2 * margin, 1),
            tall,
            min(max(line.level[0], 0.0), 1.0),
            line.level[1],
        )
        for line in lines
        if line.level
    ]


@dataclass(frozen=True)
class Sectors:
    """The sector bars below the last and best lap: one colour per sector of the lap
    shown ('#rrggbb', or None while that sector is still to come). As the speed's rev lights, also `share`:
    how full the rev bar is, 0 to 1, before it was rounded to lights (the Cockpit dial's ring, smooth). `times`: each
    sector's time ('24.1', '' while to come), which the Turbo style shows."""

    colours: tuple
    share: float | None = None
    times: tuple = ()


SECTOR_GAP = 4  # between two sector bars, at scale 1, at most
SECTOR_GAP_SHARE = 0.25  # and at most this share of a bar's room: many sectors, thin gaps


def sector_bars(width, content_height, scale, count):
    """`count` equal bars side by side where a level bar goes (see level_bar), as Bars
    with no fill: the caller colours them."""
    whole = level_bar(width, content_height, scale, 0.0, '')
    gap = max(min(SECTOR_GAP * scale, whole.width / count * SECTOR_GAP_SHARE), 1) if count > 1 else 0
    each = max((whole.width - gap * (count - 1)) / count, 1)
    bars = []
    for index in range(count):
        left = round(whole.x + index * (each + gap))
        right = round(whole.x + index * (each + gap) + each)
        bars.append(Bar(left, whole.y, max(right - left, 1), whole.height, 0.0, ''))
    return bars


def without_sectors(section):
    """My laps without its sector bars (the option off): no room for them either (the user, 2026-12-19)."""
    return replace(section, level=False, sectors=False)


def sectors_room(section, scale, ink):
    """How much taller a section's box is for its sector bars, as its style draws them."""
    return tight_height(section, scale, ink) - tight_height(without_sectors(section), scale, ink)


def sector_bar_place(section, place, scale, ink):
    """`place` (x, y, width, height) of a section saved before it had sector bars (layout
    5): taller by their room, so that its text stays the same size."""
    if not section.sectors:
        return place
    x, y, width, height = place
    old = tight_height(without_sectors(section), scale, ink)
    return x, y, width, round(height / old * tight_height(section, scale, ink))


PEDAL_WIDTH = 10  # a pedal bar's width at scale 1
PEDAL_GAP = 4  # between a bar and the text


def pedal_space(scale):
    """The width both pedal bars take, with their gaps to the text."""
    return 2 * round((PEDAL_WIDTH + PEDAL_GAP) * scale)


@dataclass(frozen=True)
class Bar:
    x: int
    y: int
    width: int
    height: int
    fill: float  # 0 to 1: how much of it lights up, from the bottom
    color: str  # 'ahead' (green) or 'behind' (red) where lit


def pedal_bars(width, height, scale, throttle, brake, inset=4):
    """[throttle bar, brake bar] of a section `width` x `height`, as tall as the section: the brake
    (red) at the left edge and the throttle (green) at the right, in the order of the pedals under
    the driver's feet, as sim racing HUDs have them (asked for by the user on 2026-11-29; the other
    way round before). `throttle` and `brake` are 0 to 1, or None when unknown (then grey, like no
    input)."""
    bar = max(2, round(PEDAL_WIDTH * scale))
    top, tall = inset, max(1, height - 2 * inset)

    def amount(value):
        return min(max(value or 0.0, 0.0), 1.0)

    return [
        Bar(width - inset - bar, top, bar, tall, amount(throttle), 'ahead'),
        Bar(inset, top, bar, tall, amount(brake), 'behind'),
    ]


TIGHT_PAD = 3  # room between a box's edge and its content, at scale 1
FIT_ROOM = 2  # pixels kept free in a box that its content only just fits
FIT_STEP, FIT_STEPS = 0.98, 40  # how far fitted_scale goes, and how often at most
OLD_LABEL_SPACE = 14  # room boxes kept for the section's name before they were tight


def ink_span(section, scale, ink):
    """(top, bottom) of what a text section draws, from its box's top, in pixels: from
    the top of its first letters to the bottom of its last, or of its level bar, or of its
    steering bar below those (steer_top)."""
    top, bottom = _text_ink_span(section, scale, ink)
    below = round(section.room_below * scale)  # a list's room under its last row (Section.room_below)
    above = round(section.room_above * scale)  # and over its first (Section.room_above)
    return top - above, bottom + (steer_space(scale) if section.steer else 0) + below


def steer_top(section, scale, ink):
    """Where a section's steering bar begins, from the top of its layout (as ink_span counts)."""
    return _text_ink_span(section, scale, ink)[1] + round(STEER_GAP * scale)


def _text_ink_span(section, scale, ink):
    """ink_span without the steering bar: from the top of its first letters to the bottom of
    its last, or of its level bar. Taken
    from its tallest sample, so that it stays put as the text changes. Where the sample
    has letters, room for those that hang below the line, as the live text may have
    them. `ink(text, size)` gives how far a text reaches (above, below) its baseline."""
    sizes = Sizes.for_scale(scale, section.spacing)
    lines, bottom_baseline = max(
        (_content(rows, sizes) for rows in section.samples), key=lambda content: content[1]
    )

    def whole(line):
        return line.text + line.tail + line.middle + line.right

    top = lines[0].baseline - ink(whole(lines[0]), lines[0].size)[0]
    if section.level:
        content_height = bottom_baseline + sizes.margin
        return top, content_height - sizes.margin // 2 + max(level_space(scale), 2)
    last = whole(lines[-1])
    hanging = 'g' if any(letter.isalpha() for letter in last) else ''
    bottom = lines[-1].baseline + ink(last + hanging, lines[-1].size)[1]
    if lines[
        -1
    ].level:  # the last row's own bar under it (Vehicle status's), as row_bars puts it: never cut off
        bottom = max(bottom, lines[-1].baseline + sizes.under)
    return top, bottom


def kept_inside(section, rows, scale, down, height, ink):
    """(scale, down) that keep the `rows` a text section shows now wholly inside its box `height` tall (asked for by
    the user on 2026-12-10: no section may hide any of its content because its box is not tall enough): `down` (its
    content_shift, worked out from its samples) moved where the rows would reach past the top or the foot, and the
    text drawn smaller where they are taller than the box, as fitting_scale does for a text wider than it. More rows
    than its samples (more cars drafting than the Draft section was made for) are shown whole that way too."""
    if not rows:
        return scale, down
    shown = replace(section, samples=(tuple(rows),))
    for _ in range(24):  # its letters and bars up to the box's very edges (TIGHT_PAD may go), never past them
        top, bottom = ink_span(shown, scale, ink)
        if bottom - top <= height or scale <= 0.3:
            break
        scale = max(0.3, scale * max(0.85, min(0.98, height / max(1.0, bottom - top))))
        down = None  # a smaller text: in the middle of the box
    top, bottom = ink_span(shown, scale, ink)
    if down is None:
        return scale, round((height - top - bottom) / 2)
    return scale, round(max(min(down, height - bottom), -top))


def tight_height(section, scale, ink):
    """A text section's normal height: its box fits closely round its content."""
    if section.layout == ANALOGUE_CLOCK:
        return analogue_side(scale)
    if section.layout in GAUGE_LAYOUTS:
        return gauges_height(section.samples[0], scale, section.layout == GAUGES_STACKED)
    if section.layout == SPEED_ROW_LAYOUT:
        return speed_row_size(section, scale, lambda text, size: 0)[1]  # its height needs no widths
    if section.layout in BAR_LAYOUTS:
        return bar_size(section, scale, lambda text, size: 0)[1]
    if section.layout == RING_LAYOUT:
        return ring_size(section, scale, None)[1]
    if section.layout in LEADER_LAYOUTS:
        return leader_size(section, scale, None)[1]
    if section.layout in PENALTY_LAYOUTS:
        return penalty_size(section, scale, None)[1]
    if section.layout == LAPS_LAYOUT:
        return round(laps_box(scale, section.sectors).height)
    if section.layout in TILES_LAYOUTS:
        return tiles_size(section, scale)[1]
    if section.layout in TURBO_CARDS:
        return _turbo_size(section, scale)[1]
    top, bottom = ink_span(section, scale, ink)
    return round(bottom - top + 2 * max(1, round(TIGHT_PAD * scale)))


def fitted_scale(section, height, scale, ink, width=None, rows=(), measure=None):
    """`scale`, a little smaller if the content would not fit a box of `height`: font
    sizes and gaps round to whole pixels, which in a long list adds up. As small as the
    box allows, within reason: a box can be shorter than any readable text. With `width`,
    `rows` and `measure` the same goes across: text is not as wide as its font size says
    (at 8 px, a quarter wider than in proportion to 20 px in the Mac's system font), so
    only measuring it at the size it is drawn tells whether it fits."""

    def fits(scale):
        top, bottom = ink_span(section, scale, ink)
        if bottom - top + FIT_ROOM > height:
            return False
        if width is None or not rows:
            return True
        bars = pedal_space(scale) if section.pedals else 0
        return content_size(rows, scale, measure)[0] + bars <= width

    for _step in range(FIT_STEPS):
        if fits(scale):
            break
        scale *= FIT_STEP
    return scale


def tint_height(section, rows, height, scale, ink, follow=False):
    """How far down from the top of a box `height` tall the tint goes behind `rows` drawn at `scale`:
    for a section whose tint follows its rows (Section.tint_to_rows: Vehicle status, asked for by the user
    on 2026-11-20), just below the last row where it shows fewer rows than its sample, so the empty
    room below is see-through; else the whole box. With `follow`, any section's (a HUD style's panel
    behind the standings with fewer drivers than its box holds, asked for by the user on 2026-12-06)."""
    if not (section.tint_to_rows or follow) or not rows or len(rows) >= len(section.samples[0]):
        return height
    _top, bottom = ink_span(replace(section, samples=(tuple(rows),)), scale, ink)
    if rows[-1].level:  # down to the bottom of its bar
        sizes = Sizes.for_scale(scale, section.spacing)
        bottom = max(bottom, hud_lines(rows, scale, section.spacing)[-1].baseline + sizes.under)
    if section.car and any(row.body is not None for row in rows):
        # Never ending across the car, taller than the few rows of an event with only fuel, say (reported by the
        # user on 2026-12-16: the section looked cut off).
        bottom = max(bottom, car_size(section, scale)[1])
    pad = max(1, round(TIGHT_PAD * scale))
    return min(height, round(content_shift(section, height, scale, ink) + bottom + pad))


def blank_rows(rows):
    """How many of `rows` at the top show nothing: the room Nearby cars keeps for cars not there (no car ahead, or
    the leader already in the list), so that your own row stays where it is (race.players_rows)."""
    for index, row in enumerate(rows):
        if row.text.strip() or row.tail or row.flag or row.middle or row.right or row.badge or row.band:
            return index
    return 0  # none shows anything


def blank_top(rows, scale, spacing=1.0):
    """How far down from the top of a box the panel or tint behind `rows` begins, in pixels: at the first row that
    shows something, with the room over it the first row has (reported by a player on 2026-12-12: in the lead, or
    with few cars, Nearby cars was a box half empty). 0 without blank rows at the top."""
    count = blank_rows(rows)
    if not count:
        return 0
    lines = hud_lines(rows, scale, spacing)
    return round(lines[count].baseline - lines[0].baseline)


def content_shift(section, height, scale, ink):
    """How far to move a section's content down (negative: up) to centre it in a box of
    `height`. Its layout starts a margin from the top, which a tight box does not have."""
    top, bottom = ink_span(section, scale, ink)
    return round((height - top - bottom) / 2)


def _with_old_lap_rows(section):
    """The lap times section as it was before layout 3; any other section as it is."""
    if section.name not in ('laptimes', 'arenatimes'):
        return section
    rows = section.samples[0][: 1 + OLD_LAP_TIME_ROWS]  # the heading and the drivers
    return replace(section, samples=(rows,))


def more_lap_rows_place(section, place, scale, ink):
    """`place` (x, y, width, height) of a section saved before the lap times list had room
    for more drivers (layout 3): as tall as needs be for the text to stay the same size.
    The box grows downwards, so the rows it had stay where they were."""
    if section.name not in ('laptimes', 'arenatimes'):
        return place
    x, y, width, height = place
    old_normal = tight_height(_with_old_lap_rows(section), scale, ink)
    return x, y, width, round(height / old_normal * tight_height(section, scale, ink))


def tight_place(section, place, scale, ink):
    """`place` (x, y, width, height) of a section saved before boxes were tight (layout
    2), as a tight box with its text the same size and in the same spot. The text's size
    came from the height's share of a taller normal height. Pedal bars were as tall as the
    box, with the speed centred between them, so that box keeps its middle."""
    x, y, width, height = place
    section = _with_old_lap_rows(section)
    if section.bar:
        return place
    old_normal = base_size(section, scale, lambda _text, _size: 0)[1] + round(OLD_LABEL_SPACE * scale)
    share = height / old_normal
    new_height = round(share * tight_height(section, scale, ink))
    if section.pedals:
        return x, y + (height - new_height) // 2, width, new_height
    return x, y - content_shift(section, new_height, scale * share, ink), width, new_height


def widest_rows(section, rows, scale, measure):
    """What a section's text size is worked out from, so that it stays as the content
    changes: the `rows` or the section's usual content, whichever is wider, with digits
    as zeros. Without any `rows`, nothing."""
    if not rows:
        return []
    # Together, so each column is as wide as the wider of the two: before, the wider of the
    # two whole lists, and a CUT or PIT made the lap times wider than their usual content
    # though the names were shorter: the text shrank and grew back (reported 2026-11-12).
    return steady_rows(section.samples[0]) + steady_rows(rows)


def drawn_scale(section, size, rows, normal_height, scale, ink, measure):
    """The scale a section draws `rows` at in a box of `size`; `normal_height` is its
    normal height at the theme's `scale`."""
    widest = widest_rows(section, rows, scale, measure)
    needed = None
    if widest:
        needed = content_size(widest, scale, measure)[0] + (pedal_space(scale) if section.pedals else 0)
    drawn = scale * section_scale(size, normal_height, needed)
    return fitted_scale(section, size[1], drawn, ink, size[0], widest, measure)


def _first_font(section, scale):
    """The font size of a section's first row at `scale`."""
    return getattr(Sizes.for_scale(scale), section.samples[0][0].style)


def match_sizes(places, scale, measure, ink):
    """{name: (x, y, width, height)} giving `places` {section: (x, y, width, height)} the
    same font size, the largest they have, and the same width, the widest they then need.
    A section's height sets its font size, so heights stay as different as the content
    is (level bars, several rows). They stay where they are. `scale` is the theme's."""

    def usual(section):
        return list(section.samples[0])

    normal = {section: tight_height(section, scale, ink) for section in places}
    font = max(
        _first_font(
            section, drawn_scale(section, place[2:], usual(section), normal[section], scale, ink, measure)
        )
        for section, place in places.items()
    )

    def width_at(section, at):
        bars = pedal_space(at) if section.pedals else 0
        return content_size(steady_rows(usual(section)), at, measure)[0] + bars

    heights, needed = {}, 0
    for section, height in normal.items():
        near = round(font / _first_font(section, scale) * height)
        heights[section] = next(
            (
                tried
                for tried in range(max(near - 2, 1), near + 4)
                if _first_font(section, fitted_scale(section, tried, scale * tried / height, ink)) == font
            ),
            near,
        )
        # Both: what the height's share of the normal width allows the text, and how wide
        # it really is at that size.
        share = heights[section] / height
        needed = max(needed, width_at(section, scale) * share, width_at(section, scale * share))
    return {
        section.name: (place[0], place[1], math.ceil(needed), heights[section])
        for section, place in places.items()
    }


# Text sizes (asked for by the user on 2026-11-13). A text section's size is that of its normal
# text (the 'small' style: the lap times' names), in whole pixels; its other text (a heading, a
# big number) and its flags, tire rings, bars and gaps keep their proportion to it. One global
# size, which a section follows unless it has its own. The box follows the text: as tall as the
# text needs, and at least as wide; a box no longer sets the text's size.
FONT_SIZES = (6, 120)  # the text sizes in pixels one can choose
DEFAULT_FONT = 13  # the normal text at scale 1: the HUD as it was drawn before text sizes


def is_text_section(section):
    """Whether a section draws text, sized by a text size (not the radar, the track map,
    the delta bar or the blue flag, whose boxes set their size)."""
    return not section.drawing and not section.bar


def font_scale(font):
    """The scale a text section is drawn at for a normal text size of `font` pixels."""
    return min(max(font, FONT_SIZES[0]), FONT_SIZES[1]) / DEFAULT_FONT


def text_box(section, place, font, measure, ink, keep_width=True, keep_height=None):
    """The box (x, y, width, height) of a text section at `place` with text size `font`: as
    wide and as tall as its text needs, or with `keep_width` and `keep_height` (the same as
    `keep_width` where not given) as wide and as tall as `place` where that is more: room an
    edge added (asked for by the user on 2026-11-13: longer pedal bars beside the speed, its
    text the same size). Always the height added by hand (Section.extra) taller than its content, also a
    piece drawn as one (drawn_as_one), centred in it; and with width added by hand (Section.extra_width) exactly
    that much wider than its content, which is drawn in its middle. It keeps its top left corner."""
    keep_height = keep_width if keep_height is None else keep_height
    if section.snug:
        keep_width = False  # its columns sit after the names: more width would be empty room
    scale = font_scale(font)
    x, y, width, height = place
    content = base_size(section, scale, measure)[0]
    needed = max(content, section.set_width) if section.set_width else content + section.extra_width
    tall = tight_height(section, scale, ink)
    tall = max(tall, section.set_height) if section.set_height else tall + section.extra
    if section.layout in GRAPHIC_LAYOUTS:
        # A banner drawn as one graphic: the box exactly as large as it, around the same middle (asked for
        # by the user on 2026-12-06: a box left from the one-line Classic banner was far wider and taller).
        if width and height:
            x, y = round(x + (width - needed) / 2), round(y + (height - tall) / 2)
        return x, y, needed, tall
    if section.layout in (*GAUGE_LAYOUTS, LAPS_LAYOUT, *TILES_LAYOUTS, *TURBO_CARDS, ANALOGUE_CLOCK):
        # The Cockpit Vehicle status (and My laps and the cards of tiles), one panel drawn from the top left: the box exactly as large as it, its
        # corner kept (reported by the user on 2026-12-06: the panel smaller than its box, as the banners were).
        return x, y, needed, tall
    if section.extra_width or section.set_width:
        keep_width = False  # its width is its content's and what was added by hand, or the one set by hand
    if section.set_height:
        keep_height = False  # the height set by hand, or its content's where that is more
    return x, y, max(width, needed) if keep_width else needed, max(height, tall) if keep_height else tall


def hand_room(section, width, height, font, measure, ink):
    """(width, height) of room in a box `width` x `height` over what `section`'s content needs at text size `font`,
    with no room added by hand: how far a box sized by hand (Section.set_width, set_height) is larger than its
    content, which is drawn in its middle."""
    scale = font_scale(font)
    return (
        max(0, width - base_size(section, scale, measure)[0]),
        max(0, height - tight_height(section, scale, ink)),
    )


SPACINGS = (0.0, 3.0, 0.25)  # line spacing: least, most and step, as a share of the usual


def drawn_as_one(section):
    """Whether a text section is one piece drawn from its top left at its own size (a banner of a HUD style,
    a Cockpit card or its gauges): in a taller box (Section.extra) it is drawn in the middle."""
    cards = (*GAUGE_LAYOUTS, LAPS_LAYOUT, *TILES_LAYOUTS, *TURBO_CARDS, ANALOGUE_CLOCK)
    return section.layout in (*GRAPHIC_LAYOUTS, *cards)


def font_for_height(section, height, ink):
    """The largest text size whose box (text_box) is at most `height` tall: what dragging a
    text section's corner sets (asked for by the user on 2026-11-13: height changes the size,
    width adds room); at least the smallest size. The height added by hand (Section.extra) stays."""
    height -= section.extra
    fitting = [font for font, tall in _box_heights(section, ink) if tall <= height]
    return max(fitting, default=FONT_SIZES[0])


@functools.lru_cache(maxsize=64)
def _box_heights(section, ink):
    """((text size, its box's height), ...) for every text size: worked out once per section
    and line spacing, as a drag asks at every move. Not always rising by one size to the
    next: a big number rounds to whole pixels on its own."""
    return tuple(
        (font, tight_height(section, font_scale(font), ink))
        for font in range(FONT_SIZES[0], FONT_SIZES[1] + 1)
    )


def forget_measures():
    """Forget the box heights measured per text size: another font measures differently."""
    _box_heights.cache_clear()


def fitting_scale(rows, scale, width, measure, spacing=1.0, pedals=False):
    """`scale`, or smaller where `rows` would be wider than `width` at it: a live text wider
    than the box its text size made (a title longer than the section's sample) is drawn to
    fit rather than cut off (reported by the user on 2026-11-13). Digits count as zeros."""
    if not rows or width <= 0:
        return scale
    needed = content_size(rows, scale, lambda text, size: measure(steady_text(text), size), spacing)[0]
    needed += pedal_space(scale) if pedals else 0
    return scale if needed <= width else scale * width / needed


def font_of_box(section, place, scale, measure, ink):
    """The text size in pixels a text section was drawn at in `place` (x, y, width, height)
    while its box set its size: to keep a layout as it looked, once, when text sizes came."""
    rows = list(section.samples[0])
    drawn = drawn_scale(section, place[2:], rows, tight_height(section, scale, ink), scale, ink, measure)
    return min(max(round(DEFAULT_FONT * drawn), FONT_SIZES[0]), FONT_SIZES[1])


def common_font(fonts):
    """The text size most of `fonts` have (the one nearest their middle where several are as
    common): the global size for a layout from before text sizes. DEFAULT_FONT without any."""
    fonts = sorted(fonts)
    if not fonts:
        return DEFAULT_FONT
    middle = fonts[len(fonts) // 2]
    return max(set(fonts), key=lambda font: (fonts.count(font), -abs(font - middle), font))


RESIZE_EDGE = 8  # pixels along a resizable section's edges that resize it in move mode
NUDGE, NUDGE_FAR = 1, 10  # pixels an arrow key moves the section clicked last, and with Shift
NUDGE_KEYS = {'left': (-1, 0), 'right': (1, 0), 'up': (0, -1), 'down': (0, 1)}


def nudge(key, shift):
    """(dx, dy) an arrow key moves the section clicked last in move mode (asked for by the user
    on 2026-11-13, for fine adjustments): NUDGE pixels, NUDGE_FAR with Shift; None for another key.
    `key`: 'left', 'right', 'up' or 'down'."""
    if key not in NUDGE_KEYS:
        return None
    step = NUDGE_FAR if shift else NUDGE
    dx, dy = NUDGE_KEYS[key]
    return dx * step, dy * step


def resize_edges(x, y, width, height, edge=RESIZE_EDGE):
    """Which edges of a box `width` by `height` the point (x, y) in it is on, for resizing
    (reported by the user on 2026-11-13: only a corner grip, which pointed and pulled the
    wrong way at times): a tuple of 'left', 'right', 'top', 'bottom', two of them at a
    corner; () in the middle. In a box too small for both, the nearer edge wins."""
    edge = max(1, min(edge, width // 3 or 1, height // 3 or 1))
    found = []
    if x < edge:
        found.append('left')
    elif x >= width - edge:
        found.append('right')
    if y < edge:
        found.append('top')
    elif y >= height - edge:
        found.append('bottom')
    return tuple(found)


def resized(box, edges, dx, dy, least=(40, 10)):
    """`box` (x, y, width, height) dragged by (dx, dy) at `edges` (resize_edges), where the
    desktop cannot resize it itself: the opposite edges stay put, and it keeps at least
    `least` in size."""
    x, y, width, height = box
    if 'left' in edges:
        moved = min(dx, width - least[0])
        x, width = x + moved, width - moved
    if 'right' in edges:
        width = max(width + dx, least[0])
    if 'top' in edges:
        moved = min(dy, height - least[1])
        y, height = y + moved, height - moved
    if 'bottom' in edges:
        height = max(height + dy, least[1])
    return x, y, width, height


def section_scale(size, base_height, needed_width=None, low=0.3, high=8.0):
    """How much a section of `size` scales its content: the box's height sets it, so
    resizing taller or shorter makes the text bigger or smaller. `needed_width` is how
    wide the content is at scale 1; it only shrinks further if the box is too narrow
    for it, so the text never sticks out."""
    width, height = size
    scale = min(max(height / base_height, low), high)
    if needed_width and needed_width * scale > width:
        scale = max(width / needed_width, low)
    return scale


def stacked(sections, x, y, sizes, gap=8):
    """{name: (x, y, width, height)}: sections one below the other from (x, y), where
    the HUD used to be, for a first start."""
    places = {}
    for section in sections:
        width, height = sizes[section.name]
        places[section.name] = (x, y, width, height)
        y += height + gap
    return places


def below(sections, placed, sizes, screens=(), gap=8):
    """{name: place} for sections new to a player who has placed others: stacked one
    below the other under the lowest placed one, lined up with the first. If they would
    run off the bottom of that screen, they start a new column to the right of the placed
    sections instead, from the top of the highest one."""
    first = next(iter(placed.values()))
    screen = next(
        (s for s in screens if s[0] <= first[0] < s[0] + s[2] and s[1] <= first[1] < s[1] + s[3]), None
    )
    if screen is not None:
        # Only the sections on that screen count (some may sit on another monitor).
        placed = {
            name: place
            for name, place in placed.items()
            if screen[0] <= place[0] < screen[0] + screen[2] and screen[1] <= place[1] < screen[1] + screen[3]
        }
    bottom = max(y + height for _x, y, _w, height in placed.values())
    places = stacked(sections, first[0], bottom + gap, sizes, gap)
    if screen is None or all(y + h <= screen[1] + screen[3] for _x, y, _w, h in places.values()):
        return places
    right = max(x + width for x, _y, width, _h in placed.values())
    top = min(y for _x, y, _w, _h in placed.values())
    return stacked(sections, right + gap, top, sizes, gap)


REFERENCE_SCREEN = (1920, 1080)  # the first-launch layout is made for this size
LAYOUT_MARGIN = 40  # from the screen's edges


def main_screen(screens):
    """The screen the first-launch layout goes on: the largest (where games usually run);
    of equal ones, the first. None without screens."""
    return max(screens, key=lambda s: s[2] * s[3], default=None)


def grid_screen(screens, sections=(), primary=None):
    """The one screen move mode's grid goes on: the one holding the middles of most shown
    `sections` (their places), as that is where they are lined up; with none there, the system's
    main screen (`primary`, as Qt reports it), else the largest (main_screen). A tie goes to the
    main screen, then the larger. A grid on every screen reached across all the monitors
    (reported by the user on 2026-11-14). Qt's main screen alone is not enough: on Wayland it is
    only the first monitor the desktop named, on the user's PC the small one above the game's
    (reported on 2026-11-15). None without screens."""
    screens = [tuple(screen) for screen in screens]
    if not screens:
        return None
    primary = tuple(primary) if primary is not None and tuple(primary) in screens else None
    counts = dict.fromkeys(screens, 0)
    for x, y, width, height in sections:
        cx, cy = x + width / 2, y + height / 2
        for screen in screens:
            sx, sy, sw, sh = screen
            if sx <= cx < sx + sw and sy <= cy < sy + sh:
                counts[screen] += 1
                break
    if not any(counts.values()):
        return primary or main_screen(screens)
    return max(screens, key=lambda s: (counts[s], s == primary, s[2] * s[3]))


def first_launch(sections, sizes, origin=(0, 0), reference=REFERENCE_SCREEN, margin=LAYOUT_MARGIN, gap=8):
    """{name: (x, y, width, height)} for a first launch: the sections one below the other
    at the left of a `reference`-sized screen whose top-left corner is `origin`,
    vertically centred, so the middle stays free. What does not fit in the height starts
    another column to the right; nothing overlaps. Bars (the blue flag) and the banners (race
    leader, battle, watched driver) are not in the column: see drawing_place. The Arena standings go where the
    Standings do, as only one of the two shows at a time, and the Flag feed, off at first, where Nearby cars does."""
    beside = {'arenatimes': 'laptimes', 'flagfeed': 'players'}
    beside = {name: other for name, other in beside.items() if any(s.name == name for s in sections)}
    sections = [s for s in sections if not s.bar and not s.banner and s.name not in beside]
    room = reference[1] - 2 * margin
    columns, column, height = [], [], 0
    for section in sections:
        section_height = sizes[section.name][1]
        if column and height + gap + section_height > room:
            columns.append(column)
            column, height = [], 0
        height += (gap if column else 0) + section_height
        column.append(section)
    if column:
        columns.append(column)
    places = {}
    x = origin[0] + margin
    for column in columns:
        total = sum(sizes[s.name][1] for s in column) + gap * (len(column) - 1)
        y = origin[1] + margin + max((room - total) // 2, 0)
        for section in column:
            width, section_height = sizes[section.name]
            places[section.name] = (x, y, width, section_height)
            y += section_height + gap
        x += max(sizes[s.name][0] for s in column) + gap
    places |= {name: places[other] for name, other in beside.items() if other in places}
    return places


def top_centre(size, screen, margin=LAYOUT_MARGIN):
    """(x, y, width, height) of a `size` box at the top centre of `screen` (x, y, width,
    height): where a bar such as the blue flag goes first."""
    width, height = size
    x, y, screen_width, _screen_height = screen
    return (x + (screen_width - width) // 2, y + margin, width, height)


RADAR_DOWN = 0.6  # the radar starts centred, this far down the screen (below the car)


DELTA_BAR_DOWN = 0.07  # how far below the blue flag the delta bar goes first, of the screen


BANNER_DOWN = 0.12  # the race leader banner's first place: this share of the screen below the top centre
BATTLE_DOWN = 0.17  # the battle warning's: below the race leader banner
FASTEST_DOWN = 0.22  # the fastest lap banner's: below the battle warning
FLAG_ALERT_DOWN = 0.15  # the flag alerts': below the Team score
WATCHED_DOWN = 0.75  # the watched driver's: in the middle below the radar, as a TV broadcast's driver name


def drawing_place(section, size, screen, margin=LAYOUT_MARGIN):
    """Where a drawing section goes first (and the race leader banner): the blue flag at the top centre, the radar
    in the middle a little below the centre, where the eyes are while driving, and the
    track map at the right edge, half way down (the other sections start at the left)."""
    if section.drawing == 'map':
        width, height = size
        x, y, screen_width, screen_height = screen
        return (x + screen_width - margin - width, y + (screen_height - height) // 2, width, height)
    if section.banner:
        # The race leader banner under the blue flag, clear of the lap title; the battle below it;
        # the watched driver's low in the middle.
        x, y, width, height = top_centre(size, screen)
        down = {
            'battle': BATTLE_DOWN,
            'watched': WATCHED_DOWN,
            'arenawatched': WATCHED_DOWN,
            'fastest': FASTEST_DOWN,
            'flagalert': FLAG_ALERT_DOWN,
        }.get(section.name, BANNER_DOWN)
        return (x, y + round(screen[3] * down), width, height)
    if (
        section.drawing == 'rockets'
    ):  # low, round the middle, each at a place of its own: they can be on together
        width, height = size
        x, y, screen_width, screen_height = screen
        across, down = ROCKETS_PLACES[section.name]
        return (x + round(screen_width * across - width / 2), y + round(screen_height * down), width, height)
    if section.drawing in ('crosshair', 'image'):  # in the very middle
        width, height = size
        x, y, screen_width, screen_height = screen
        return (x + (screen_width - width) // 2, y + (screen_height - height) // 2, width, height)
    if section.drawing in (
        'pitch',
        'pitchclose',
        'arena',
    ):  # the maps at the right edge, the close-up at its left
        width, height = size
        x, y, screen_width, screen_height = screen
        beside = PITCH_SIZES['pitchmap'][0] + margin if section.drawing == 'pitchclose' else 0
        down = min(round(screen_height * PITCH_DOWN), screen_height - margin - height)
        return (x + screen_width - margin - width - beside, y + down, width, height)
    if section.drawing == 'teams':  # at the left edge, high up: the scores are in the middle
        width, height = size
        x, y, _screen_width, screen_height = screen
        return (x + margin, y + round(screen_height * TEAMS_DOWN), width, height)
    if section.drawing == 'delta':  # below where the blue flag goes
        x, y, width, height = top_centre(size, screen)
        return (x, y + round(screen[3] * DELTA_BAR_DOWN), width, height)
    if section.drawing == 'radar':
        width, height = size
        x, y, screen_width, screen_height = screen
        return (x + (screen_width - width) // 2, y + round(screen_height * RADAR_DOWN), width, height)
    if section.drawing == 'line':  # along the foot of the screen, in the middle
        width, height = size
        x, y, screen_width, screen_height = screen
        return (x + (screen_width - width) // 2, y + screen_height - margin - height, width, height)
    if section.drawing == 'pedals':  # at the right edge, below where the track map goes
        width, height = size
        x, y, screen_width, screen_height = screen
        down = min(round(screen_height * PEDALS_DOWN), screen_height - margin - height)
        return (x + screen_width - margin - width, y + down, width, height)
    if section.drawing == 'compass':  # at the right edge, above where the track map starts
        width, height = size
        x, y, screen_width, screen_height = screen
        return (x + screen_width - margin - width, y + round(screen_height * COMPASS_DOWN), width, height)
    return top_centre(size, screen)


ROCKETS_PLACES = {  # the Rockets sections' first places: the middle's and the top's share of the screen
    'rocketpanel': (0.33, 0.8),
    'rocketdial': (0.67, 0.78),
    'rocketrack': (0.33, 0.7),
    'rocketbar': (0.5, 0.57),  # just under the car, above the radar
}
TEAMS_DOWN = 0.12  # the Teams' first place: this share of the screen down, at its left edge
PITCH_DOWN = 0.62  # the pitch sections' first place: this share of the screen down, at its right edge
PEDALS_DOWN = 0.7  # the pedal graph's first place: this share of the screen down, at its right edge
COMPASS_DOWN = 0.12  # the compass's first place: this share of the screen down, at its right edge
COMPASS_TEXT_SHARE = 0.17  # the compass's readout (047° NE): this share of its box's height, above the dial
COMPASS_INSET = 2  # pixels between the dial and its box


@dataclass(frozen=True)
class CompassLayout:
    text_size: int  # the readout's text size in pixels
    text_baseline: float  # where its baseline is, from the box's top
    centre: tuple  # the dial's middle (x, y) in the box
    radius: float


def compass_layout(width, height):
    """Where the compass's readout and dial go in a box `width` x `height`: the readout across the
    top, the dial as large as fits below it, in the middle. Sized by the box (a drawing section)."""
    strip = max(10.0, height * COMPASS_TEXT_SHARE)
    room_width = max(width - 2 * COMPASS_INSET, 2)
    room_height = max(height - strip - 2 * COMPASS_INSET, 2)
    radius = min(room_width, room_height) / 2
    centre = (width / 2, strip + COMPASS_INSET + room_height / 2)
    return CompassLayout(max(6, round(strip * 0.75)), strip * 0.82, centre, radius)


GROUP_TOLERANCE = 3  # pixels: a window this close to where TurboHUD moved it has arrived
GROUP_PENDING = 1.0  # seconds a move TurboHUD asked for may take to arrive


@dataclass
class GroupMover:
    """Moves and resizes a group's sections along when the player drags or resizes one of
    them (move mode).

    The desktop changes the dragged window; TurboHUD only sees where windows are when it
    looks (on Wayland only the desktop knows). So `follow` compares each look with the
    one before: if exactly one section of a group has moved, the others are moved by the
    same amount; if exactly one has changed size, the others change by the same factors.
    Their own arrival is then expected, not taken for a drag. Sizes are worked out from
    those at the start of a resize, so rounding does not add up over a long one.
    """

    known: dict = field(default_factory=dict)  # name -> (x, y, width, height) last seen or set
    # name -> (place asked for: (x, y) or (x, y, width, height), until)
    pending: dict = field(default_factory=dict)
    # group -> (the section being resized, {name: (width, height) when it began})
    resizing: dict = field(default_factory=dict)

    def follow(self, seen, groups, now):
        """{name: (x, y, width, height)} to give group mates, for `seen` {name: place} at
        monotonic time `now`; `groups` is {name: group or ''}."""
        moved, resized = {}, {}
        for name, place in seen.items():
            before = self.known.get(name)
            target = self.pending.get(name)
            if target is not None:
                goal, until = target
                arrived = all(abs(got - wanted) <= GROUP_TOLERANCE for got, wanted in zip(place, goal))
                if arrived or now > until:
                    # There (or it never got there): this is its place, not a drag.
                    del self.pending[name]
                    self.known[name] = place
                continue  # else still on its way: neither a drag nor its new place
            if before is not None:
                if tuple(place[:2]) != tuple(before[:2]):
                    moved[name] = (place[0] - before[0], place[1] - before[1])
                if tuple(place[2:]) != tuple(before[2:]):
                    resized[name] = tuple(before[2:])
            self.known[name] = place
        moves = {}
        for group in {g for g in groups.values() if g}:
            members = [name for name in seen if groups.get(name) == group]
            movers = [name for name in members if name in moved]
            resizers = [name for name in members if name in resized]
            if not resizers:
                self.resizing.pop(group, None)
            dx, dy = moved[movers[0]] if len(movers) == 1 else (0, 0)
            sizes = None
            if len(resizers) == 1:
                sizes = self._sizes(group, resizers[0], resized[resizers[0]], members)
            elif len(movers) != 1:
                continue  # nobody dragged, or several changed (not by one drag)
            leaders = {*movers, *resizers}
            for name in members:
                if name in leaders or name not in self.known:
                    continue
                x, y, width, height = self.known[name]
                if sizes is not None and name in sizes:
                    width, height = sizes[name]
                place = (x + dx, y + dy, width, height)
                if place != self.known[name]:
                    moves[name] = place
        for name, place in moves.items():
            self.known[name] = place
            self.pending[name] = (place, now + GROUP_PENDING)
        return moves

    def _sizes(self, group, leader, leader_before, members):
        """{name: (width, height)} for a group whose `leader` is being resized."""
        started = self.resizing.get(group)
        if started is None or started[0] != leader:
            start = {name: tuple(self.known[name][2:]) for name in members if name in self.known}
            start[leader] = leader_before
            started = self.resizing[group] = (leader, start)
        start = started[1]
        across = self.known[leader][2] / start[leader][0]
        down = self.known[leader][3] / start[leader][1]
        return {
            name: (max(1, round(width * across)), max(1, round(height * down)))
            for name, (width, height) in start.items()
        }


FRAMES_EVERY = 30.0  # seconds between the log's lines about how the overlay draws
RACE_FRAME_MOST = 0.1  # seconds without a read before a race frame is drawn anyway
# A race frame is as far behind the last as one read interval (one frame a read), so one is logged
# as slow only past this many intervals, and never below stalls.STALL (slow_frame_after).
SLOW_FRAME_INTERVALS = 1.5


def slow_frame_after(reads_per_second):
    """Seconds after the last at which a frame with a new read is logged as slow. A fixed 0.1 s was
    made for 20 reads a second (frames 50 ms apart); at the default of 10 since 2026-11-15 frames come
    100 to 115 ms apart, and nearly each was logged (found on 2026-11-16, about 9 lines a second in a
    race). 1.5 intervals: 150 ms at 10 a second, still 100 ms at 20."""
    return max(STALL, SLOW_FRAME_INTERVALS / reads_per_second)


class FramePacer:
    """Whether to draw a frame now. In a race, one for each new read: on timers of their
    own, 19 reads and 20 frames a second left a frame with nothing new about once a
    second, and the track map's dots stood still and then jumped. A late read still gets a
    frame after `most` seconds, for the times that run on: two read intervals, so that
    fewer reads also mean fewer frames. Otherwise at every call."""

    def __init__(self, most=RACE_FRAME_MOST):
        self.most = most
        self._read_at = self._drawn_at = None

    def due(self, read_at, racing, now):
        """(draw now, the frame has a new read). `read_at`: when the latest read was made."""
        fresh = read_at != self._read_at
        late = self._drawn_at is None or now - self._drawn_at >= self.most
        if not (fresh or late or not racing):
            return False, False
        self._read_at, self._drawn_at = read_at, now
        return True, fresh


class FrameTimes:
    """How smoothly the overlay's frames come and how busy they keep its thread, for the
    log, over FRAMES_EVERY seconds at a time. `frame(worked, drawn, fresh)` at each frame:
    the seconds it spent on the content, on drawing since the last one, and whether it
    has a new read.

    For a tester's stutter (2026-11-13) also: a frame with a new read at least `slow_after`
    (slow_frame_after, by the reads a second) after the last is logged at once (one without waited for the reader, which logs its slow
    reads; at a race's end they came every 100 to 150 ms and filled the log), with its time and how much of the wait was garbage collection (`gc_during`,
    on `clock`); `parts()` gives and clears each section's drawing seconds, logged with the
    summary as milliseconds a frame; `on_flush` is called with each summary (the collections')."""

    def __init__(self, clock, log_line, gc_during=None, wall=time.time, parts=None, on_flush=None):
        self._clock = clock
        self.slow_after = STALL  # a frame this far after the last is slow (slow_frame_after)
        self._log_line = log_line
        self._gc_during = gc_during
        self._wall = wall
        self._parts = parts
        self._on_flush = on_flush
        self.clear()

    def clear(self):
        self._gaps, self._last, self._since = [], None, None
        self._worked = self._drawn = 0.0
        self._stale = 0

    def frame(self, worked, drawn, fresh=True):
        now = self._clock()
        if self._last is not None:
            gap = now - self._last
            self._gaps.append(gap)
            if gap >= self.slow_after and fresh:
                self._slow(gap, now, worked, drawn)
        else:
            self._since = now
        self._last = now
        self._worked += worked
        self._drawn += drawn
        self._stale += not fresh
        if now - self._since >= FRAMES_EVERY:
            self.flush()

    def _slow(self, gap, now, worked, drawn):
        collected = self._gc_during(now - gap, now) if self._gc_during else 0.0
        self._log_line(
            'slow frame: %.0f ms after the last, ended %s; garbage collection in it %.0f ms; '
            'this frame: content %.1f ms, drawing %.1f ms',
            gap * 1000,
            clock_text(self._wall()),
            collected * 1000,
            worked * 1000,
            drawn * 1000,
        )

    def flush(self):
        if self._gaps:
            span = max(self._clock() - self._since, 1e-6)
            gaps = sorted(self._gaps)
            self._log_line(
                'HUD frames: %d in %.0f s, %.0f ms apart, slowest %.0f ms, %d with no new read; '
                'content %.0f%% and drawing %.0f%% of the time',
                len(gaps),
                span,
                gaps[len(gaps) // 2] * 1000,
                gaps[-1] * 1000,
                self._stale,
                self._worked / span * 100,
                self._drawn / span * 100,
            )
            costliest = slowest_parts(self._parts(), len(gaps) + 1) if self._parts else ''
            if costliest:
                self._log_line('drawing by section, ms a frame: %s', costliest)
            if self._on_flush:
                self._on_flush()
        elif self._parts:
            self._parts()  # what was drawn outside a race does not count for the next one
        self.clear()


HISTORY_SETTLE = 1.0  # seconds a dragged layout stays still before it counts as one change


class LayoutHistory:
    """The earlier layouts, for Undo, as long as TurboHUD runs. A state is whatever can be
    compared: the sections and presets. Buttons `record` their change at once. Dragging is
    the desktop's, and TurboHUD only sees where things are when it looks, so `look` takes
    it for one change when it has stood still, however many looks it took."""

    def __init__(self, state):
        self.current = state
        self.past = []
        self.future = []  # the layouts Undo went back from, for Redo (asked for by the user on 2026-11-13)
        self._seen = state
        self._changed = None

    def record(self, state):
        """The layout is now `state`: one change, if it differs. A change after Undo ends Redo."""
        if state != self.current:
            self.past.append(self.current)
            self.current = state
            self.future.clear()
        self._seen = state

    def join(self, count):
        """Every step since there were `count` of them is one: Undo goes back over them all at once."""
        del self.past[count + 1 :]

    def look(self, state, now):
        """What TurboHUD sees at monotonic time `now`, perhaps in the middle of a drag. True once, as a drag has ended."""
        if state != self._seen:
            self._seen = state
            self._changed = now
        elif state != self.current and now - self._changed >= HISTORY_SETTLE:
            self.record(state)
            return True
        return False

    def resume(self, state):
        """Move mode begins at `state`. With nothing to undo yet, this is simply the start:
        at first the desktop may report windows a little off from where they were asked."""
        if self.past:
            self.record(state)
        else:
            self.current = self._seen = state

    def amend(self, change):
        """TurboHUD changed the layout by itself (a box fitted to the rows a race shows): the step Undo is at
        becomes `change(step)`, with no step of its own. Else an Undo to a box made for other rows was fitted
        again at once and taken for a new change, and the next Undo came back to it (reported by the user on
        2026-12-09: Undo went no further)."""
        self.current = change(self.current)
        self._seen = change(self._seen)

    def can_undo(self, state):
        return bool(self.past) or state != self.current

    def undo(self, state):
        """The layout before the last change, a drag still going on being one; None if
        there is nothing left to go back to."""
        self.record(state)
        if not self.past:
            return None
        self.future.append(self.current)
        self.current = self._seen = self.past.pop()
        return self.current

    def can_redo(self, state):
        return bool(self.future) and state == self.current

    def redo(self, state):
        """The layout the last Undo went back from; None if there is none, or the layout was
        changed since (a drag after Undo)."""
        self.record(state)
        if not self.future:
            return None
        self.past.append(self.current)
        self.current = self._seen = self.future.pop()
        return self.current


def pulled_along(state, before, after):
    """The step `state` (its first part {name: SectionPlace}) with the sections TurboHUD moved by itself from the boxes `before` to
    `after` ({name: box}) at their new spots, for LayoutHistory.amend: only those the step has where they were moved from. A
    drag not yet a step keeps the place it started at, so that Undo goes back there."""
    sections, *rest = state
    moved = {
        name: replace(sections[name], x=box[0], y=box[1])
        for name, box in after.items()
        if name in sections and (sections[name].x, sections[name].y) == tuple(before[name][:2])
    }
    return ({**sections, **moved}, *rest)


FREE_STEP = 40  # pixels between the spots free_spot tries
FREE_GAP = 12  # room kept between the panel and a section


def _overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return max(0, min(ax + aw, bx + bw) - max(ax, bx)) * max(0, min(ay + ah, by + bh) - max(ay, by))


def free_spot(size, screen, boxes, wanted, margin=LAYOUT_MARGIN, step=FREE_STEP, gap=FREE_GAP):
    """(x, y) for a box of `size` on `screen` (x, y, width, height) that covers none of
    `boxes` (x, y, width, height), as near `wanted` (x, y) as possible; if every spot
    covers something, the one covering least. For the move-mode panel, which must not
    hide a section the player wants to drag."""
    width, height = size
    sx, sy, sw, sh = screen
    padded = [(x - gap, y - gap, w + 2 * gap, h + 2 * gap) for x, y, w, h in boxes]
    left, top = sx + margin, sy + margin
    right, bottom = max(left, sx + sw - margin - width), max(top, sy + sh - margin - height)
    xs = sorted({*range(left, right + 1, step), right, min(max(wanted[0], left), right)})
    ys = sorted({*range(top, bottom + 1, step), bottom, min(max(wanted[1], top), bottom)})

    def cost(spot):
        covered = sum(_overlap((spot[0], spot[1], width, height), box) for box in padded)
        return covered, abs(spot[0] - wanted[0]) + abs(spot[1] - wanted[1])

    return min(((x, y) for x in xs for y in ys), key=cost)


def panel_place(size, boxes, screens, margin=LAYOUT_MARGIN):
    """(x, y) for the move-mode panel of `size`: on the screen holding the middle of the
    first of `boxes` (the shown sections; else the main screen), near its middle a third
    down, and covering none of them where it can. `screens` are the usable areas (without
    the menu bar and the Dock). A section just past a screen's edge (seen: at x = -1) no
    longer sends the panel off the screen with it."""
    screen = (screen_of(boxes[0], screens) if boxes else main_screen(screens)) or (0, 0, 1920, 1080)
    sx, sy, sw, sh = screen
    wanted = (sx + (sw - size[0]) // 2, sy + sh // 3)
    return free_spot(size, screen, boxes, wanted, margin=min(margin, max(0, (sh - size[1]) // 2)))


def kept_panel_place(place, size, screens):
    """(x, y) for the move-mode panel of `size` where the player last dragged it (`place`, asked for by the user
    on 2026-12-09: on one screen it can be in the way), moved just far enough to be wholly on the screen holding
    its middle (else the largest: a screen gone since); None without screens."""
    screen = screen_of((*place, *size), screens)
    if screen is None:
        return None
    sx, sy, sw, sh = screen
    x = max(sx, min(place[0], sx + sw - size[0]))
    y = max(sy, min(place[1], sy + sh - size[1]))
    return x, y


BESIDE_GAP = 20  # between the move-mode panel and the settings window
SCREEN_EDGE = 8  # the least room a window beside the panel keeps from the screen's edges


def beside(size, anchor, screen, gap=BESIDE_GAP, edge=SCREEN_EDGE):
    """(x, y) for a window of `size` next to `anchor` (x, y, width, height), wholly on
    `screen`: to its right if it fits there, else to its left, else as near as the screen
    allows. Its top is level with the anchor's, moved up if it would run off the bottom.
    For the settings window beside the move-mode panel, which may be anywhere."""
    width, height = size
    ax, ay, aw, _ah = anchor
    sx, sy, sw, sh = screen
    left_most, right_most = sx + edge, sx + sw - edge - width
    top_most, bottom_most = sy + edge, sy + sh - edge - height
    if ax + aw + gap <= right_most:
        x = ax + aw + gap
    elif ax - gap - width >= left_most:
        x = ax - gap - width
    else:
        x = right_most
    x = max(left_most, min(x, right_most))  # a window wider than the screen keeps its left edge
    y = max(top_most, min(ay, bottom_most))
    return x, y


class Settled:
    """Which sections stand still in move mode: only those are fitted, as a box fitted while it is dragged jumps back under
    the mouse (reported by the user on 2026-12-24: the Deathmatch could not be moved on the Mac)."""

    def __init__(self, seconds=0.3):
        self.seconds = seconds
        self.seen = {}  # section name -> (its place, since when)

    def still(self, name, place, held, now):
        """Whether section `name`, now at `place`, has stood there for `seconds` with no mouse button `held`."""
        kept = self.seen.get(name)
        if held or kept is None or kept[0] != place:
            self.seen[name] = (place, now)
            return False
        return now - kept[1] >= self.seconds


def screen_of(place, screens):
    """The screen (x, y, width, height) that holds the middle of `place`, else the
    largest; None without screens."""
    x, y, width, height = place
    cx, cy = x + width / 2, y + height / 2
    for screen in screens:
        sx, sy, sw, sh = screen
        if sx <= cx < sx + sw and sy <= cy < sy + sh:
            return screen
    return main_screen(screens)


def place_text(place, screens, design=None):
    """What a section shows in move mode while it is moved, resized or nudged (asked for by the user
    on 2026-11-16): where its top-left corner is, counted from the top-left of the screen it is on
    (screen_of), and its size, as 'X 1580  Y 1110  506×270'. On the design screen (`design`: the
    frame (x, y, width, height) and the scale it is shown at) its place and size on the screen size
    being designed for, as Save design writes them (presets.out_of_frame): not on this screen."""
    x, y, width, height = place_numbers(place, screens, design)
    return f'X {x}  Y {y}  {width}×{height}'


def place_numbers(place, screens, design=None):
    """A section's place and size as place_text and its card's X, Y, W and H boxes show them: (x, y, width, height),
    its top-left corner counted from the top-left of its screen (screen_of), or on the design screen (`design`: the
    frame and its scale) on the screen size being designed for."""
    if design is not None:
        frame, scale = design
        x, y, width, height = place
        return (
            round((x - frame[0]) / scale),
            round((y - frame[1]) / scale),
            max(round(width / scale), 1),
            max(round(height / scale), 1),
        )
    x, y, width, height = (round(v) for v in place)
    screen = screen_of((x, y, width, height), screens)
    left, top = (screen[0], screen[1]) if screen else (0, 0)
    return x - left, y - top, width, height


def typed_place(place, screens, which, value, design=None):
    """The box (x, y, width, height) on the desktop a section's `place` becomes when its card's box `which` ('x',
    'y', 'w' or 'h') is set to `value`, counted as place_numbers counts (asked for by the user on 2026-12-09): X and Y
    move it on its screen, its size kept; W and H size it from its top-left corner, never under a pixel and never past
    its screen's right or bottom edge (the user, 2026-12-12; on the design screen, its frame's)."""
    x, y, width, height = (round(v) for v in place)
    screen = screen_of((x, y, width, height), screens)
    if design is not None:
        frame, scale = design
        at = {'x': (frame[0], scale), 'y': (frame[1], scale), 'w': (0, scale), 'h': (0, scale)}[which]
        value = round(at[0] + value * at[1])
        screen = frame
    elif which in ('x', 'y'):
        value += (screen[0] if which == 'x' else screen[1]) if screen else 0
    if which == 'x':
        return value, y, width, height
    if which == 'y':
        return x, value, width, height
    if which == 'w':
        room = screen[0] + screen[2] - x if screen else value
        return x, y, max(min(value, room), 1), height
    room = screen[1] + screen[3] - y if screen else value
    return x, y, width, max(min(value, room), 1)


PLACE_LABEL_GAP = 4  # pixels between a section and its place label, above or below it


BAR_GAP = 10  # pixels between a section and its bar: its edges stay free to size it by
BAR_LABEL_GAP = 40  # the same with the place label (label_spot) between them


def label_spot(place, size, screens, gap=PLACE_LABEL_GAP):
    """(x, y) of the place label (`size`: width, height) for a section at `place` (x, y, width,
    height): just above the section, out of its way (asked for by the user on 2026-11-20: over a
    small section on a small screen it hid what the section shows as it was sized); below it where
    there is no room above on its screen (screen_of), at the very top; over its top-left corner only
    where neither fits. Left-aligned with the section, kept on its screen."""
    x, y, _width, height = place
    label_width, label_height = size
    # No screens known: room enough above.
    screen = screen_of(place, screens) or (x, y - label_height - gap, label_width, height + 2 * label_height)
    left, top, screen_width, screen_height = screen
    above = y - gap - label_height
    below = y + height + gap
    if above >= top:
        spot_y = above
    elif below + label_height <= top + screen_height:
        spot_y = below
    else:
        spot_y = max(y, top)  # a section as tall as its screen: over its corner, as before
    spot_x = min(max(x, left), left + screen_width - label_width)
    return round(max(spot_x, left)), round(spot_y)


def bar_spot(place, size, screens, others=(), gap=BAR_GAP):
    """(x, y) of move mode's small bar (`size`: width, height) for the section at `place`: above it, below it, or at its right or
    left, wholly on its screen, where it covers least of `others` (boxes: the other sections, the menu); above and below with
    room for the place label between them where there is; over its top where nothing has room."""
    x, y, width, height = place
    own_width, own_height = size
    screen = screen_of(place, screens)
    if screen is None:
        return round(x), round(y - gap - own_height)
    left, top, screen_width, screen_height = screen
    right, bottom = left + screen_width - own_width, top + screen_height - own_height
    across, down = max(min(x, right), left), max(min(y, bottom), top)
    spots = [
        (across, y - BAR_LABEL_GAP - own_height),
        (across, y + height + BAR_LABEL_GAP),
        (across, y - gap - own_height),
        (across, y + height + gap),
        (x + width + gap, down),
        (x - gap - own_width, down),
    ]

    def covered(spot):
        return sum(
            max(min(spot[0] + own_width, ox + ow) - max(spot[0], ox), 0)
            * max(min(spot[1] + own_height, oy + oh) - max(spot[1], oy), 0)
            for ox, oy, ow, oh in others
        )

    fitting = [spot for spot in spots if left <= spot[0] <= right and top <= spot[1] <= bottom]
    best = min(fitting, key=covered, default=(across, down))
    return round(best[0]), round(best[1])


def inside(place, frame):
    """`place` (x, y, width, height) moved the least to lie wholly in `frame` (x, y, width,
    height): the design screen's frame keeps its sections in it (asked for by the user on
    2026-11-20). One larger than the frame gets its top left corner there; its size stays."""
    x, y, width, height = place
    fx, fy, fw, fh = frame
    x = max(min(x, fx + fw - width), fx)
    y = max(min(y, fy + fh - height), fy)
    return (x, y, width, height)


def back_in_frame(boxes, groups, frame, movable=None):
    """{name: box} for the sections of `boxes` {name: (x, y, width, height)} to move so that each
    lies in `frame`: a group (`groups` {name: group letter, '' for none}) as one, by the same
    amount, so it keeps its shape; a section on its own alone. `movable(name)` False (being
    dragged, or just moved by TurboHUD) leaves its whole group as it is."""
    units = {}
    for name in boxes:
        units.setdefault(groups.get(name) or f' {name}', []).append(name)
    moves = {}
    for names in units.values():
        if movable is not None and not all(movable(name) for name in names):
            continue
        left = min(boxes[n][0] for n in names)
        top = min(boxes[n][1] for n in names)
        right = max(boxes[n][0] + boxes[n][2] for n in names)
        bottom = max(boxes[n][1] + boxes[n][3] for n in names)
        x, y, _w, _h = inside((left, top, right - left, bottom - top), frame)
        if x != left or y != top:
            for name in names:
                bx, by, bw, bh = boxes[name]
                moves[name] = (bx + x - left, by + y - top, bw, bh)
    return moves


def centred(place, screen, horizontal=False, vertical=False):
    """`place` (x, y, width, height) centred on `screen` across (horizontal), down
    (vertical) or both; its size stays."""
    x, y, width, height = place
    sx, sy, sw, sh = screen
    if horizontal:
        x = sx + (sw - width) // 2
    if vertical:
        y = sy + (sh - height) // 2
    return (x, y, width, height)
