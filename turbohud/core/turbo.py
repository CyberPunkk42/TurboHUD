"""The Turbo HUD style's cards (asked for by the user on 2026-12-16, from concepts they chose): where each part of a
card goes, in pixels from its box's top left, for the box's size (hud.base_size) and for drawing it (turbohud.hud.turbo).
No Qt here.

A card is made from rows laid out for it (turbohud.core.styles.turbo_rows) in one of hud.TURBO_CARDS: a single value
(Fuel), tiles side by side (Race progress), the Clock, My laps, Vehicle status round the car, or a banner. The lists
(Standings, Nearby cars, Session points) and the Pit stop are lines of text under a heading (Row.heading), not cards.

Its height never asks for a text's width, so hud.tight_height can measure it without a font.
"""

from dataclasses import dataclass

from turbohud.core.hud import (
    CAP_SHARE,
    TURBO_BANNER,
    TURBO_CAR,
    TURBO_CLOCK,
    TURBO_LAPS,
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
    color: str = 'text'
    align: str = 'left'  # 'left', 'centre' or 'right'
    room: float = 0.0  # drawn smaller where it is wider than this; 0: never


@dataclass(frozen=True)
class Cells:
    """A bar of square cells, lit `fill` (0 to 1) in `color`."""

    x: float
    y: float
    width: float
    height: float
    fill: float
    color: str


@dataclass(frozen=True)
class CarPlace:
    """Where the car goes (x, y, width, height), its body, the tires left (fill, colour) or None, and the colour of
    the light round it: its health's."""

    box: tuple
    body: int | None = None
    tires: tuple | None = None
    glow: str = ''


@dataclass(frozen=True)
class Block:
    """A banner's block of colour at its left: from the edge to `right` at the top, `slant` less at the foot."""

    right: float
    slant: float
    color: str  # '' the style's accent
    ink: str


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


def card(layout, rows, scale, measure, sample=(), width=None, end=0):
    """The Card of `rows` (styles.turbo_rows) at `scale`, at least as wide as `sample`'s needs, so a value that
    changes moves nothing; `width`: the box's, where that is more. `end`: room kept at a banner's right end for the
    winner's flag, as a share of its height."""
    made = _CARDS.get(layout, _single)

    def wide(text, size):
        return measure(steady_text(text), size) if text else 0

    if layout == TURBO_BANNER:
        return _banner(rows, scale, wide, sample, width, end)
    return made(rows, scale, wide, sample, width)


def card_size(section, scale, measure=None):
    """(width, height) of the card for `section` (laid out) at `scale`; without `measure` only the height counts."""
    sample = section.samples[0]
    made = card(section.layout, sample, scale, measure or (lambda text, size: 0), sample, end=section.end)
    return made.width, made.height


def card_for_box(section, rows, width, height, font, measure, end=0):
    """The Card of `rows` as `section` (laid out) draws it in a box `width` x `height` at text size `font`; with no
    text size of its own (None), as large as the box allows."""
    sample = section.samples[0]
    if font is not None:
        scale = font_scale(font)
    else:
        usual = card_size(section, 1.0, measure)
        scale = min(width / max(usual[0], 1), height / max(usual[1], 1))
    return card(section.layout, rows, scale, measure, sample, width, end)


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
    return baseline + 0.32 * size, baseline + 0.68 * size


def _laps(rows, scale, wide, sample, width):
    """The running lap large at the left, the best and the last at the right, the sectors across the foot."""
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
    bar = lines[3] + 1.4 * gap
    names = bar + SECTOR_BAR * scale + 0.7 * gap + label * CAP_SHARE
    sectors = (pad, bar, width - 2 * pad, SECTOR_BAR * scale)
    return Card(
        round(width),
        round(names + TOP * scale),
        tuple(texts),
        heading=heading,
        sectors=sectors,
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
    texts, bars = [], []
    under = row.tail or row.level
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
    texts.append(Text(row.band_label, pad, (height + label * CAP_SHARE) / 2, label, ink))
    return Card(
        round(width),
        round(height),
        tuple(texts),
        tuple(bars),
        block=Block(block_right(row), slant, row.band, ink),
    )


_CARDS = {TURBO_TILES: _tiles, TURBO_CLOCK: _clock, TURBO_LAPS: _laps, TURBO_CAR: _car}
