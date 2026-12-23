"""The Turbo HUD style's cards (asked for by the user on 2026-12-16, from concepts they chose): where each part of a
card goes, in pixels from its box's top left, for the box's size (hud.base_size) and for drawing it (turbohud.hud.turbo).
No Qt here.

A card is made from rows laid out for it (turbohud.core.styles.turbo_rows) in one of hud.TURBO_CARDS: a single value
(Fuel), tiles side by side (Race progress), the Clock, My laps, Vehicle status round the car, or a banner. The lists
(Standings, Nearby cars, Session points) and the Pit stop are lines of text under a heading (Row.heading), not cards.

Its height never asks for a text's width, so hud.tight_height can measure it without a font.
"""

from dataclasses import dataclass, replace

from turbohud.core.hud import (
    CAP_SHARE,
    PIT_STOPS,
    TURBO_BANNER,
    TURBO_CAR,
    TURBO_CLOCK,
    TURBO_DASH,
    TURBO_LAPS,
    TURBO_NAME,
    TURBO_SPEEDS,
    TURBO_STOP,
    TURBO_TILES,
    font_scale,
    steady_text,
)

LABEL_COLOUR = (
    '#aab2c8'  # a label on a card that has a heading (NOW, FUEL), and the lists' column names: quiet
)
NOTE_COLOUR = '#dfe3ee'  # the small line under a value, where it has no colour of its own

# Sizes in pixels at scale 1 (a normal text of 13).
LABEL, VALUE, NOTE = 12, 25, 12
TITLE = 17  # a heading (MY LAPS)
NOW, LAP = 38, 20  # My laps: the running lap, and the best and last
BANNER_LABEL, BANNER_BIG, BANNER_SMALL = 15, 20, 13
PAD, TOP = 13, 12  # at a card's sides, and at its top and foot
GAP = 8  # between two lines, over the lower one's capitals
BAR = 8  # a bar's height
LEAST_WIDTH = 120  # a single value's card: a row of them looks alike
TILES_APART = 22
COLUMNS_APART = 14  # Vehicle status: between its values and the car's tire bars
CAR_SHAPE = 0.47  # the car's width as a share of its length: TSU's widest body
TIRE_BAR = 7  # the width of a tire's bar beside the car
TIRE_GAP = 4
SECTOR_BAR = 10
BANNER_SLANT = 0.28  # how far the end of a banner's block leans, as a share of its height


@dataclass(frozen=True)
class Text:
    text: str
    x: float  # its left, middle or right, as `align` says
    baseline: float
    size: int
    color: str = 'text'  # a name of the theme's, '#rrggbb', or 'style': the style's accent
    align: str = 'left'  # 'left', 'centre' or 'right'
    room: float = 0.0  # drawn smaller where it is wider than this; 0: never
    numbers: bool = False  # in the style's own font for numbers (Style.numbers)
    edge: bool = (
        True  # with a dark edge where the panel is see-through; a banner's word on its block has none
    )


@dataclass(frozen=True)
class Cells:
    """A bar of square cells, lit `fill` (0 to 1) in `color`."""

    x: float
    y: float
    width: float
    height: float
    fill: float
    color: str
    across: bool = True  # lit from the left; else from the bottom


@dataclass(frozen=True)
class CarPlace:
    """Where the car goes (x, y, width, height), its body, the tires left (fill, colour) or None, and the colour of
    the light round it: its health's."""

    box: tuple
    body: int | None = None
    tires: tuple | None = None
    glow: str = ''
    across: bool = False  # on its side, its nose to the right
    pill: bool = False  # the tires' bars with round ends (Cockpit)
    repair: float | None = (
        None  # being repaired: its health (0 to 1), how far up the car the repair's line is
    )


@dataclass(frozen=True)
class Block:
    """A banner's block of colour at its left: from the edge to `right` at the top, `slant` less at the foot."""

    right: float
    slant: float
    color: str  # '' the style's accent
    ink: str


@dataclass(frozen=True)
class Slants:
    """A row of slanted cells, lit as far as `value` ('revs', 'throttle' or 'brake') says when drawn, in `color`, or in
    the rev colours from yellow to red (rev_colour) with ''."""

    x: float
    y: float
    width: float
    height: float
    count: int
    value: str
    color: str = ''
    lean: float = 0.28  # how far each leans, as a share of its height
    grow: float = 0.0  # each of the last four is this much taller than the one before it


@dataclass(frozen=True)
class Pedal:
    """A pedal on the dash: four slanted bars, each taller than the one before it, lit as far as `value` ('throttle' or
    'brake') says in `color`, and how far in percent under them, its middle at `x`."""

    x: float
    y: float
    size: float  # its pixels for one of the concept's
    value: str
    color: str
    baseline: float
    text: int


@dataclass(frozen=True)
class Dial:
    """A ring of `count` cells round (x, y), open at the bottom, lit and coloured as Slants: from `start` (degrees, as
    Qt counts them) `sweep` degrees clockwise, `gap` between two cells."""

    x: float
    y: float
    radius: float
    thick: float
    count: int
    value: str = 'revs'
    start: float = 227
    sweep: float = 276
    gap: float = 2.4
    share: float | None = None  # how far it is lit, where that is known as it is placed, not as it is drawn


@dataclass(frozen=True)
class Rising:
    """A row of slanted bars on the line `y`, from `low` to `high` tall, lit as Slants in the rev colours."""

    x: float
    y: float
    width: float
    low: float
    high: float
    count: int
    value: str
    lean: float = 0.28


@dataclass(frozen=True)
class Level:
    """A plain bar with round corners, lit from its left as far as `value` says when drawn."""

    x: float
    y: float
    width: float
    height: float
    value: str
    color: str
    radius: float


@dataclass(frozen=True)
class Reading:
    """How far `value` is when drawn, in percent; nothing where it is not known."""

    value: str
    x: float
    baseline: float
    size: int
    align: str
    room: float = 0.0


@dataclass(frozen=True)
class Line:
    """A line through `points` ((x, y), ...), fading in and out over `fade` of its way; 'style': the accent."""

    points: tuple
    thick: float
    color: str = 'style'
    fade: tuple = (0.0, 0.0)


@dataclass(frozen=True)
class Ticks:
    """`count` short lines inside the radius, spread over `sweep` degrees from `start` clockwise; `ring`: with a thin
    line round them."""

    x: float
    y: float
    radius: float
    length: float
    count: int
    start: float
    sweep: float
    thick: float
    ring: bool = False


@dataclass(frozen=True)
class Box:
    """A filled box, or a line where it is thin; `edge`: the colour of a line round it."""

    x: float
    y: float
    width: float
    height: float
    color: str
    edge: str = ''
    opacity: float = 1.0
    radius: float = 0.0


@dataclass(frozen=True)
class Gauge:
    """A ring in one piece with round ends, lit `fill` (0 to 1) from the top in `color`: the Cockpit style's."""

    x: float
    y: float
    radius: float
    thick: float
    fill: float
    color: str


@dataclass(frozen=True)
class Mark:
    """A tire compound's ring with its letter, `size` across, from (x, y)."""

    x: float
    y: float
    size: float
    letter: str
    color: str


@dataclass(frozen=True)
class Card:
    width: int
    height: int
    texts: tuple = ()
    bars: tuple = ()
    heading: Text | None = None  # with its stepped line under it
    sectors: tuple = ()  # (x, y, width, height) of My laps' sector bars, their names under them
    sector_text: tuple = ()  # (baseline, size) of those names
    car: CarPlace | None = None
    block: Block | None = None
    shapes: tuple = ()  # Slants, Dial, Rising, Level, Reading, Line, Ticks, Box and Mark, under the texts
    steer_top: float = 0.0  # the dash: where its steering bar goes; 0: none
    scale: float = 1.0  # what the dash and the Pit stop were placed at (FITTED)
    # ('style',): the style's own panel, round and with its border (Cockpit), not Turbo's; ('bare',): Turbo's without
    # its red line, so nothing is left of it at tint 0.
    face: tuple = ()


# The rev colours, the first, the middle and the last cell's, as in the concepts (others: core.rev_colours).
REV_COLOURS = ('#ffd000', '#ff7a00', '#ff1f2d')


def rev_colour(share, colours=REV_COLOURS):
    """'#rrggbb' at `share` (0 to 1) of the way through `colours`."""
    at = min(max(share, 0.0), 1.0) * (len(colours) - 1)
    index = min(int(at), len(colours) - 2)
    parts = zip(*([int(colour[i : i + 2], 16) for i in (1, 3, 5)] for colour in colours[index : index + 2]))
    return '#' + ''.join(f'{round(a + (b - a) * (at - index)):02x}' for a, b in parts)


def card(layout, rows, scale, measure, sample=(), width=None, end=0, steer=False, sectors=True):
    """The Card of `rows` (styles.turbo_rows) at `scale`, at least as wide as `sample`'s needs, so a value that
    changes moves nothing; `width`: the box's, where that is more. `end`: room kept at a banner's right end for the
    winner's flag, as a share of its height. `steer`: the dash with room for the steering bar.
    `sectors`: My laps with room for its sector bars."""
    made = _CARDS.get(layout, _single)

    def wide(text, size):
        return measure(steady_text(text), size) if text else 0

    if layout == TURBO_NAME:
        return _name(rows, scale, wide, sample, width)
    if layout == TURBO_BANNER:
        return _banner(rows, scale, wide, sample, width, end)
    if layout == TURBO_DASH:
        return _dash(rows, scale, wide, width, steer, 'GEAR' in _named(sample or rows))
    if layout in TURBO_SPEEDS:
        from turbohud.core import speedometers

        return speedometers.place(layout, rows, scale, width, wide, steer, 'GEAR' in _named(sample or rows))
    if layout in PIT_STOPS and layout != TURBO_STOP:
        from turbohud.core import pitstops

        return pitstops.place(layout, rows, scale, width)
    if made is _laps:
        return _laps(rows, scale, wide, sample, width, sectors)
    return made(rows, scale, wide, sample, width)


def card_size(section, scale, measure=None):
    """(width, height) of the card for `section` (laid out) at `scale`; without `measure` only the height counts."""
    sample = section.samples[0]
    made = card(
        section.layout,
        sample,
        scale,
        measure or (lambda text, size: 0),
        sample,
        None,
        section.end,
        section.steer,
        section.sectors,
    )
    return made.width, made.height


FITTED = (*TURBO_SPEEDS, *PIT_STOPS)  # drawn as large as their box, its text too


def card_for_box(section, rows, width, height, font, measure, end=0):
    """The Card of `rows` as `section` (laid out) draws it in a box `width` x `height` at text size `font`; with no
    text size of its own (None), as large as the box allows."""
    sample = section.samples[0]
    if section.layout in FITTED:  # drawings, not text: as large as the box allows, whatever the text size
        usual = card_size(section, 8.0, measure)  # large, so whole pixels do not matter
        scale = 8.0 * min(width / usual[0], height / usual[1])
    elif font is not None:
        scale = font_scale(font)
    else:
        usual = card_size(section, 1.0, measure)
        scale = min(width / max(usual[0], 1), height / max(usual[1], 1))
    return card(section.layout, rows, scale, measure, sample, width, end, section.steer, section.sectors)


def _sizes(scale, *sizes):
    return tuple(max(6, round(size * scale)) for size in sizes)


def _note_colour(row):
    return NOTE_COLOUR if row.tail_color == 'text' else row.tail_color


def _single(rows, scale, wide, sample, width):
    """A label, its value large, a note and a bar; more rows (who drafts you) as small lines under them."""
    label, value, note = _sizes(scale, LABEL, VALUE, NOTE)
    pad, top, gap = PAD * scale, TOP * scale, GAP * scale
    needed = LEAST_WIDTH * scale - 2 * pad
    for index, row in enumerate(sample or rows):
        parts = ((row.text, note),) if index else ((row.text, label), (row.right, value), (row.tail, note))
        # The lines under a Draft card (the event's limits) may be drawn smaller, not make it twice as wide.
        share = 0.7 if index else 1.0
        needed = max(needed, *(share * wide(text, size) for text, size in parts))
    width = width or needed + 2 * pad
    room = width - 2 * pad
    texts, bars = [], []
    first = top + label * CAP_SHARE
    second = first + gap + value * CAP_SHARE
    third = second + gap + note * CAP_SHARE
    bar = third + gap
    foot = bar + BAR * scale
    if rows:
        row = rows[0]
        texts.append(Text(row.text, pad, first, label, room=room))
        texts.append(Text(row.right, pad, second, value, row.right_color, room=room))
        if row.tail:
            texts.append(Text(row.tail, pad, third, note, _note_colour(row), room=room))
        if row.level:
            bars.append(Cells(pad, bar, room, BAR * scale, row.level[0], row.level[1]))
    for index in range(1, max(len(sample), len(rows))):
        foot += gap + note * CAP_SHARE
        if index < len(rows) and rows[index].text:
            row = rows[index]
            colour = NOTE_COLOUR if row.color == 'text' else row.color
            texts.append(Text(row.text, pad, foot, note, colour, room=room))
    return Card(round(width), round(foot + top), tuple(texts), tuple(bars))


def _clock(rows, scale, wide, sample, width):
    (value,) = _sizes(scale, VALUE)
    pad, top = 2 * PAD * scale, TOP * 1.2 * scale
    needed = max((wide(row.right or row.text, value) for row in (*sample, *rows)), default=0)
    width = width or needed + 2 * pad
    texts = tuple(
        Text(
            row.right or row.text, width / 2, top + value * CAP_SHARE, value, row.color, 'centre', width - pad
        )
        for row in rows[:1]
    )
    return Card(round(width), round(2 * top + value * CAP_SHARE), texts)


def _tiles(rows, scale, wide, sample, width):
    """Each row a tile, its label over its value; a row with only a tail is the line under them."""
    label, value, note = _sizes(scale, LABEL, VALUE, NOTE)
    pad, top, gap, apart = PAD * scale, TOP * scale, GAP * scale, TILES_APART * scale
    tiles, least = ([row for row in found if not row.tail] for found in (rows, sample))
    notes = [row for row in rows if row.tail]

    def tile_width(row):
        return max(wide(row.text, label), wide(row.right, value))

    usual = [tile_width(row) for row in least]
    needed = sum(usual) + apart * max(len(usual) - 1, 0)
    width = width or needed + 2 * pad
    first = top + label * CAP_SHARE
    second = first + gap + value * CAP_SHARE
    third = second + gap + note * CAP_SHARE
    texts, left = [], pad
    widths = [max(tile_width(row), usual[i] if i < len(usual) else 0) for i, row in enumerate(tiles)]
    total = sum(widths) + apart * max(len(widths) - 1, 0)
    room = width - 2 * pad
    share = min(1.0, room / total) if total else 1.0  # more tiles than the sample's: each a little smaller
    spread = max(0.0, room - total) / max(len(widths) - 1, 1)  # a wider box: the tiles spread over it
    for row, tile in zip(tiles, widths):
        space = tile * share
        if row.right:
            texts.append(Text(row.text, left, first, label, LABEL_COLOUR, room=space))
            texts.append(Text(row.right, left, second, value, row.color, room=space))
        else:  # words only: Waiting for TSU
            texts.append(Text(row.text, left, second, value, row.color, room=space))
        left += space + apart * share + spread
    for row in notes[:1]:
        texts.append(Text(row.tail, pad, third, note, _note_colour(row), room=room))
    return Card(round(width), round(third + top), tuple(texts))


def _heading(text, scale):
    """(the heading, where what is under its line begins)."""
    (size,) = _sizes(scale, TITLE)
    baseline = TOP * scale + size * CAP_SHARE
    return Text(text, PAD * scale, baseline, size), heading_line(baseline, size)[1] + 1.3 * GAP * scale


def heading_line(baseline, size):
    """(upper, lower): the heights of a heading's stepped line, for its text `size` on `baseline`."""
    return baseline + 0.14 * size, baseline + 0.66 * size


def _laps(rows, scale, wide, sample, width, sectors=True):
    """The running lap large at the left, the best and the last at the right, the sectors across the foot (none, nor
    room for them, without `sectors`)."""
    label, now, lap = _sizes(scale, LABEL, NOW, LAP)
    pad, gap = PAD * scale, GAP * scale
    running, best, last = (*rows, None, None, None)[:3]
    found = tuple(sample) or tuple(rows)
    needed = 2 * pad
    if len(found) == 3:
        beside = max(wide(found[1].right, lap), wide(found[2].right, lap))
        needed += wide(found[0].right, now) + 2 * COLUMNS_APART * scale + beside
    width = width or needed
    heading, top = _heading('MY LAPS', scale)
    right = width - pad
    texts = []
    first = top + label * CAP_SHARE
    lines = [first, first + gap * 0.8 + lap * CAP_SHARE]
    lines.append(lines[1] + gap * 1.2 + label * CAP_SHARE)
    lines.append(lines[2] + gap * 0.8 + lap * CAP_SHARE)
    side = width * 0.45 - pad
    if running is not None:
        texts.append(Text(running.text, pad, first, label, LABEL_COLOUR))
        place = first + gap + now * CAP_SHARE
        texts.append(Text(running.right, pad, place, now, running.right_color, room=width * 0.6 - pad))
    for row, (name, time) in ((best, lines[:2]), (last, lines[2:])):
        if row is not None:
            texts.append(Text(row.text, right, name, label, LABEL_COLOUR, 'right'))
            texts.append(Text(row.right, right, time, lap, row.right_color, 'right', side))
    if not sectors:
        return Card(round(width), round(lines[3] + TOP * scale), tuple(texts), heading=heading)
    bar = lines[3] + 1.4 * gap
    names = bar + SECTOR_BAR * scale + 0.7 * gap + label * CAP_SHARE
    blocks = (pad, bar, width - 2 * pad, SECTOR_BAR * scale)
    return Card(
        round(width),
        round(names + TOP * scale),
        tuple(texts),
        heading=heading,
        sectors=blocks,
        sector_text=(names, label),
    )


PARTS = ('FUEL', 'TO FINISH', 'TIRES', 'HEALTH')  # Vehicle status, from its top left to its bottom right
LEFT_PARTS = PARTS[:2]  # at the left of the car, the others at its right


def _sides(rows):
    """Vehicle status's rows at the left and at the right of the car: the fuel at the left, the tires and the health
    at the right; where one side would have none, shared out."""
    rows = sorted(rows, key=lambda row: PARTS.index(row.text) if row.text in PARTS else len(PARTS))
    left = [row for row in rows if row.text in LEFT_PARTS]
    right = [row for row in rows if row.text not in LEFT_PARTS]
    if not left and len(right) > 1:
        left, right = right[:1], right[1:]
    if not right and len(left) > 1:
        left, right = left[:1], left[1:]
    return left, right


def _car(rows, scale, wide, sample, width):
    """The fuel at the left, the tires and the health at the right, the car from above between them, a bar for the
    tires beside each of its wheels."""
    label, value, note = _sizes(scale, LABEL, VALUE, NOTE)
    pad, gap, bar = PAD * scale, GAP * scale, BAR * scale
    heading, top = _heading('CAR', scale)
    sides = _sides(rows)
    usual = _sides(sample or rows)
    steps = (label * CAP_SHARE, gap * 0.8 + value * CAP_SHARE, gap * 0.8 + note * CAP_SHARE, gap * 0.8)
    part = sum(steps) + bar
    count = max(1, *(len(side) for side in usual))
    tall = count * part + (count - 1) * 1.6 * gap
    column = 0.0
    for row in (*usual[0], *usual[1]):
        # A long note (the laps and the fuel saved) may be drawn a little smaller, not widen the whole card.
        column = max(column, wide(row.text, label), wide(row.right, value), 0.8 * wide(row.tail, note))
    beside = (TIRE_BAR + TIRE_GAP) * scale
    car_width = tall * CAR_SHAPE
    middle = car_width + 2 * beside + 2 * COLUMNS_APART * scale
    width = width or 2 * column + middle + 2 * pad
    column = (width - middle) / 2 - pad
    texts, bars = [], []
    for side, align, x, left in (
        (sides[0], 'left', pad, pad),
        (sides[1], 'right', width - pad, width - pad - column),
    ):
        y = top
        for row in side:
            lines = [y + sum(steps[: index + 1]) for index in range(4)]
            texts.append(Text(row.text, x, lines[0], label, LABEL_COLOUR, align, column))
            texts.append(Text(row.right, x, lines[1], value, row.right_color, align, column))
            if row.tail:
                texts.append(Text(row.tail, x, lines[2], note, _note_colour(row), align, column))
            if row.level:
                bars.append(Cells(left, lines[3], column, bar, row.level[0], row.level[1]))
            y += part + 1.6 * gap
    levels = {row.text: row.level[:2] for row in rows if row.level}
    body = next((row.body for row in rows if row.body is not None), None)
    place = CarPlace(
        ((width - car_width) / 2, top, car_width, tall),
        body,
        levels.get('TIRES'),
        levels['HEALTH'][1] if 'HEALTH' in levels else '',
    )
    return Card(
        round(width), round(top + tall + TOP * scale), tuple(texts), tuple(bars), heading=heading, car=place
    )


def _banner(rows, scale, wide, sample, width, end):
    """A block of colour with a word in it (Row.band_label on Row.band), the news large beside it and a small line
    under that; a penalty's bar in that line's place, more reports of a yellow flag under it."""
    label, big, small = _sizes(scale, BANNER_LABEL, BANNER_BIG, BANNER_SMALL)
    pad, top, gap = PAD * scale, TOP * scale, GAP * scale
    height = 2 * top + big * CAP_SHARE + gap + small * CAP_SHARE
    step = gap * 0.8 + small * CAP_SHARE
    slant = height * BANNER_SLANT

    def block_right(row):
        return pad + wide(row.band_label, label) + 0.8 * pad + slant

    needed = 0
    for row in (*sample[:1], *rows[:1]) if not width else ():
        texts = [wide(row.text, big), wide(row.tail, small)]
        texts += [wide(extra.text, small) for extra in (*sample[1:], *rows[1:])]
        needed = max(needed, block_right(row) + 1.6 * pad + max(texts))
    width = width or needed + end * height
    if not rows:
        return Card(round(width), round(height))
    row, more = rows[0], [extra for extra in rows[1:] if extra.text]
    height += step * len(more)
    left = block_right(row) + pad * 0.6
    room = width - left - pad - end * height
    needs = wide(row.text, big)
    if needs > room > 0:  # a narrow box: the news smaller, the small line never larger than it
        big = max(6, int(big * room / needs))
        small = min(small, max(6, round(big * 0.75)))
    texts, bars = [], []
    under = row.tail or row.level
    both = big * CAP_SHARE + gap + small * CAP_SHARE + step * len(more)
    top = (height - both) / 2
    first = top + big * CAP_SHARE if under else (height + big * CAP_SHARE) / 2
    texts.append(Text(row.text, left, first, big, row.color, room=room))
    second = top + big * CAP_SHARE + gap + small * CAP_SHARE
    if row.level:
        bars.append(Cells(left, second - BAR * scale, room, BAR * scale, row.level[0], row.level[1]))
    elif row.tail:
        texts.append(Text(row.tail, left, second, small, _note_colour(row), room=room))
    for index, extra in enumerate(more, 1):
        texts.append(Text(extra.text, left, second + index * step, small, NOTE_COLOUR, room=room))
    ink = row.band_ink or '#ffffff'
    texts.append(Text(row.band_label, pad, (height + label * CAP_SHARE) / 2, label, ink, edge=False))
    return Card(
        round(width),
        round(height),
        tuple(texts),
        tuple(bars),
        block=Block(block_right(row), slant, row.band, ink),
    )


def _name(rows, scale, wide, sample, width):
    """A name alone (Row.text), as large as a banner's news, beside a slim block of its colour."""
    (big,) = _sizes(scale, BANNER_BIG)
    pad = PAD * scale
    height = 2 * TOP * scale + big * CAP_SHARE
    slant = height * BANNER_SLANT
    left = pad + slant + 0.6 * pad
    if not width:
        width = left + max((wide(row.text, big) for row in (*sample[:1], *rows[:1])), default=0) + 1.6 * pad
    if not rows:
        return Card(round(width), round(height))
    row, room = rows[0], width - left - pad
    needs = wide(row.text, big)
    if needs > room > 0:
        big = max(6, int(big * room / needs))
    text = Text(row.text, left, (height + big * CAP_SHARE) / 2, big, row.color, room=room)
    return Card(round(width), round(height), (text,), block=Block(pad + slant, slant, row.band, row.band_ink))


def _named(rows):
    return {row.text: row for row in rows}


# The dash (Speed and pedals), measured off its concept in the concept's pixels: a dial at the left (the gear in a ring of
# the revs), beside it the revs as a row of cells, the speed, the running lap and the pedals,
# and the fuel along the foot. The concept's heading is left out (the user, 2026-12-18).
DASH_WIDTH, DASH_HEIGHT = 1320, 368
DASH_SCALE = 1 / 2.2  # its pixels to ours at scale 1
DASH_ZONES = 336  # where the parts beside the dial begin; a wider box stretches them from here
DASH_DIAL = 169, 154, 126  # the dial's middle and radius
DASH_REVS = 66  # how much higher the parts sit without the gear, so without the row of cells
DASH_FUEL_LESS = 24  # everything this much lower in an event without fuel: its foot is empty
DASH_STEER = 14  # the steering bar's room under it, at scale 1
DASH_BLOCKS, DASH_RING = 14, 12  # their cells
DASH_LINE = '#5b6380'  # the thin lines between its parts
DASH_FOOT_LINE = '#3a4358'
SPEED_UNITS = ('KM/H', 'MPH')


def _dash(rows, scale, wide, width, steer, geared):
    found = _named(rows)
    k = DASH_SCALE * scale
    cut = 0 if geared else DASH_ZONES - 12  # no gear, no ring: the parts beside it alone
    usual = DASH_WIDTH - cut
    width = width or usual * k
    stretch = max(1.0, (width / k + cut - DASH_ZONES) / (DASH_WIDTH - DASH_ZONES))
    down = 0 if 'FUEL' in found else DASH_FUEL_LESS
    up = 0 if geared else DASH_REVS  # the whole dash that much lower too
    texts, shapes = [], []

    def x_of(x):
        return (DASH_ZONES + (x - DASH_ZONES) * stretch - cut) * k

    def text(words, x, baseline, size, color='text', align='left', room=0.0):
        size = max(5, round(size * k))
        texts.append(Text(words, x_of(x), (baseline - up + down) * k, size, color, align, room * stretch * k))

    if geared:
        x, y, radius = DASH_DIAL
        y = (y + down) * k
        shapes.append(Dial(x * k, y, radius * k, 26 * k, DASH_RING, 'revs', 228, 276, 2))
        texts.append(Text('GEAR', x * k, y - 41 * k, max(5, round(20 * k)), 'text', 'centre'))
        row = found.get('GEAR')
        if row is not None:
            size = max(5, round(84 * k))
            texts.append(Text(row.right, x * k, y + 36 * k, size, row.right_color, 'centre', 150 * k))
        cells = (DASH_BLOCKS * 67.5 * stretch + 6) * k
        shapes.append(
            Slants(x_of(350), (30 + down) * k, cells, 38 * k, DASH_BLOCKS, 'revs', '', 0.16, 2.5 * k)
        )
    for x in (336, 652, 1010, 1156)[1 if cut else 0 :]:
        shapes.append(Box(x_of(x), (102 - up + down) * k, max(1.0, 2 * k), 158 * k, DASH_LINE))
    row = next((row for name, row in found.items() if name in SPEED_UNITS), None)
    if row is not None:
        text(row.text, 360, 122, 24)
        text(row.right, 632, 235, 112, row.right_color, 'right', 280)
    lap = found.get('LAP')
    text('LAP', 676, 122, 24)
    if lap is not None:
        text(lap.right, 830, 223, 88, lap.right_color, 'centre', 330)
    for name, x, value, colour in (
        ('THROTTLE', 1083, 'throttle', 'ahead'),
        ('BRAKE', 1228, 'brake', 'behind'),
    ):
        text(name, x, 120, 18, align='centre', room=134)
        at = (134 - up + down) * k, k, value, colour, (250 - up + down) * k
        shapes.append(Pedal(x_of(x), *at, max(5, round(28 * k))))
    if not down:
        shapes.append(Box(24 * k, (288 - up) * k, width - 48 * k, max(1.0, k), DASH_FOOT_LINE))
        fuel_line(found, texts, wide, width, (333 - up) * k, k)
    tall = (DASH_HEIGHT - up) * k
    return Card(
        round(width),
        round(tall + (DASH_STEER * scale if steer else 0)),
        tuple(texts),
        shapes=tuple(shapes),
        steer_top=tall - 8 * scale if steer else 0.0,
        scale=scale,
    )


def fuel_line(found, texts, wide, width, baseline, k):
    """The line along a speedometer's foot, in its middle (`k`: the dash's pixels to ours): the fuel, its laps and the laps to spare at the finish."""
    fuel, finish = found['FUEL'], found.get('FINISH')
    parts = [(('FUEL', 'text'), (fuel.right, fuel.right_color))]
    if fuel.tail:
        parts.append(((fuel.tail, 'text'),))
    if finish is not None:
        laps = (('LAPS', 'text'),) if finish.right[-1:].isdigit() else ()
        parts.append((('FINISH', 'style'), (finish.right, finish.right_color), *laps))
    for size in (28 * k, 28 * k * 0.8, 28 * k * 0.65):  # long words: smaller, inside the panel
        size = max(5, round(size))
        apart, space = 1.93 * size, 0.32 * size
        widths = [sum(wide(words, size) + space for words, _colour in part) - space for part in parts]
        whole = sum(widths) + apart * (len(parts) - 1)
        if whole <= width - 48 * k:
            break
    x = (width - whole) / 2
    for part in parts:
        for words, colour in part:
            texts.append(Text(words, x, baseline, size, colour))
            x += wide(words, size) + space
        x += apart - space


# The Pit stop (large), measured off its concept: the picture's pixels, its panel's corner at (0, 0).
STOP_WIDTH, STOP_HEIGHT = 1520, 1600
STOP_SCALE = 1 / 2.8  # its pixels to ours at scale 1
STOP_LEFT, STOP_RIGHT = 44, 1476
STOP_CELLS = 20


def _stop(rows, scale, wide, sample, width):
    found = _named(rows)
    width = width or STOP_WIDTH * STOP_SCALE * scale
    k = STOP_SCALE * scale
    shift = (width - STOP_WIDTH * k) / 2  # a wider box: the car in the middle, the sides at its edges
    texts, bars, shapes = [], [], []
    head = found.get('PIT STOP')
    sizes = {name: max(6, round(size * k)) for name, size in STOP_SIZES.items()}

    def x_of(x):
        return x * k + (0 if x < 420 else 2 * shift if x > 1100 else shift)

    def text(words, x, baseline, size, color='text', align='left', room=375):
        if words:
            texts.append(Text(words, x_of(x), baseline * k, sizes[size], color, align, room * k + shift))

    for name, x, align, value, at, size in (
        ('FUEL', STOP_LEFT, 'left', 268, (178, 326), 'large'),
        ('TO FINISH', STOP_LEFT, 'left', 528, (458, 583), 'middle'),
        ('HEALTH', STOP_RIGHT, 'right', 268, (178, 326), 'large'),
        ('TIRES', STOP_RIGHT, 'right', 528, (458, 583), 'middle'),
    ):
        row = found.get(name)
        if row is None:
            continue
        text(name, x, at[0], 'label', LABEL_COLOUR, align)
        text(row.right, x, value, size, row.right_color, align)
        text(row.tail, x, at[1], 'note', _note_colour(row), align)
    for name, x in (('FUEL', 444), ('HEALTH', 1036)):
        row = found.get(name)
        if row is not None and row.level:
            bars.append(Cells(x_of(x), 140 * k, 40 * k, 850 * k, row.level[0], row.level[1], across=False))
    choices = [row for row in rows if row.tyre]
    if choices:
        text('NEXT TIRES', STOP_LEFT, 733, 'label', LABEL_COLOUR)
    tall = 68 if len(choices) <= 3 else 228 / len(choices) - 10
    for index, row in enumerate(choices):
        y = 760 + index * (tall + 12)
        picked = bool(row.own)
        box = (STOP_LEFT * k, y * k, 368 * k, tall * k)
        shapes.append(
            Box(
                *box,
                TURBO_PICKED if picked else CHOICE,
                TURBO_PICKED if picked else '',
                0.22 if picked else 0.6,
            )
        )
        ring = min(44, tall * 0.7)
        shapes.append(
            Mark((STOP_LEFT + 20) * k, (y + (tall - ring) / 2) * k, ring * k, row.tyre, row.tyre_color)
        )
        baseline = (y + tall / 2) * k + sizes['choice'] * CAP_SHARE / 2
        colour = 'text' if picked else LABEL_COLOUR
        texts.append(Text(row.text, (STOP_LEFT + 82) * k, baseline, sizes['choice'], 'text', 'left', 150 * k))
        texts.append(
            Text(row.right, (STOP_LEFT + 348) * k, baseline, sizes['choice'], colour, 'right', 125 * k)
        )
    hint = next((row for row in rows if row.text == 'HINT'), None)
    if hint is not None:
        text(hint.right, 760, 1047, 'label', LABEL_COLOUR, 'centre', 1200)
    lane = found.get('LANE')
    if lane is not None:
        done = lane.level[0] if lane.level else 1.0
        _stop_lane(lane.right, done, texts, shapes, width, k, sizes['label'])
    stood = found.get('STOPPED')
    for row, baseline, under, small, size, color in (
        (head, 1278, 1350, 'entry to exit', 'huge', 'text'),
        (stood, 1474, 1516, 'standing in the box', 'stood', TURBO_PICKED),
    ):
        if row is None:
            continue
        text('PIT TIME' if row is head else row.text, STOP_LEFT, baseline, 'part', room=600)
        text(small, STOP_LEFT, baseline + 48, 'label', LABEL_COLOUR, room=600)
        text(row.right, STOP_RIGHT, under, size, color, 'right', 700)
    if stood is not None:
        shapes.append(
            Box(STOP_LEFT * k, 1404 * k, width - 2 * STOP_LEFT * k, max(1.0, 2 * k), DASH_LINE, opacity=0.7)
        )
    if head is not None:
        texts.append(
            Text(head.tail, width - STOP_LEFT * k, 50 * k, sizes['status'], head.tail_color, 'right', 800 * k)
        )
    levels = {row.text: row.level[:2] for row in rows if row.level}
    car_place = CarPlace(
        ((width - 406 * k) / 2, 135 * k, 406 * k, 865 * k),
        next((row.body for row in rows if row.body is not None), None),
        levels.get('TIRES'),
        levels['HEALTH'][1] if 'HEALTH' in levels else '',
    )
    health = found.get('HEALTH')
    in_box = lane is not None and lane.right == 'box'
    if in_box and health is not None and health.level and health.tail.startswith('repaired in'):
        car_place = replace(car_place, repair=health.level[0])
    heading = Text('PIT STOP', STOP_LEFT * k, 64 * k, sizes['title'])
    return Card(
        round(width),
        round(STOP_HEIGHT * k),
        tuple(texts),
        tuple(bars),
        heading=heading,
        car=car_place,
        shapes=tuple(shapes),
        scale=scale,
    )


STOP_SIZES = {
    'title': 46, 'status': 44, 'label': 32, 'note': 36, 'large': 90, 'middle': 68,
    'choice': 31, 'part': 42, 'huge': 168, 'stood': 106,
}  # fmt: skip
TURBO_PICKED = '#ffd000'  # the tires picked, the part of the pit lane the car is in, the time stopped
CHOICE = '#161b30'  # behind a compound that is not picked
LANE_AHEAD, LANE_BOX = '#232a3a', '#4a3c00'  # not yet driven, and the box before the stop
LANE_PARTS = (('entry', 0.0, 0.226), ('box', 0.226, 0.762), ('exit', 0.762, 1.0))  # of the pit lane's line


def _stop_lane(where, done, texts, shapes, width, k, size):
    """The pit lane as a line that fills up: dark ahead of the car, white behind it, the box thick and yellow as far as
    the stop is `done` (0 to 1). How far along the way in or out the car is TSU does not say: that part fills at once."""
    left, room = STOP_LEFT * k, width - 2 * STOP_LEFT * k
    at = [name for name, _start, _end in LANE_PARTS].index(where)
    for index, (name, start, end) in enumerate(LANE_PARTS):
        x, wide = left + start * room, (end - start) * room
        top, tall = (1080, 28) if name == 'box' else (1088, 12)
        shapes.append(Box(x, top * k, wide, tall * k, LANE_BOX if name == 'box' else LANE_AHEAD))
        share = min(max(done, 0.0), 1.0) if name == 'box' and index == at else float(index <= at)
        if share:
            shapes.append(
                Box(x, top * k, wide * share, tall * k, TURBO_PICKED if name == 'box' else '#ffffff')
            )
    for words, x, align in (
        ('Pit entry', left, 'left'),
        ('In the box', width / 2, 'centre'),
        ('Pit exit', left + room, 'right'),
    ):
        texts.append(Text(words, x, 1150 * k, size, LABEL_COLOUR, align))


_CARDS = {TURBO_STOP: _stop, TURBO_TILES: _tiles, TURBO_CLOCK: _clock, TURBO_LAPS: _laps, TURBO_CAR: _car}
