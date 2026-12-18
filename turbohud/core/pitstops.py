"""The Pit stop's other layouts, from the concepts the user chose: the Turbo style's strip (beside its large one,
core.turbo._stop) and the Cockpit style's card. Each is placed in its concept's pixels, its panel's corner at (0, 0),
from the same rows (styles.turbo_contents), as large as its box allows (turbo.FITTED)."""

import re
from dataclasses import replace

from turbohud.core.hud import CAP_SHARE, COCKPIT_STOP, TURBO_STOP, TURBO_STRIP
from turbohud.core.turbo import (
    CHOICE,
    DASH_LINE,
    LABEL_COLOUR,
    STOP_SCALE,
    TURBO_PICKED,
    Box,
    Card,
    CarPlace,
    Cells,
    Gauge,
    Mark,
    Text,
)

# The Turbo style's, for the player to choose (Settings.pit_layout): key -> (name, layout, what it is).
PIT_LAYOUTS = {
    'large': ('Large', TURBO_STOP, 'A tall card round your car, with the pit lane'),
    'strip': ('Strip', TURBO_STRIP, 'Low and wide: the car on its side, the bars beside it'),
}
DEFAULT_PIT_LAYOUT = 'large'


def pit_layout_value(value):
    return value if isinstance(value, str) and value in PIT_LAYOUTS else DEFAULT_PIT_LAYOUT


def place(layout, rows, scale, width):
    return (_cockpit if layout == COCKPIT_STOP else _strip)(rows, scale, width)


class _Drawing:
    """What is placed, from the concept's pixels: `zones` (two x) parts it in a left, a middle and a right part, which
    stay left, in the middle and right in a box wider than the concept."""

    def __init__(self, rows, scale, width, usual, zones, sizes):
        # '100.0%' is no more than '100%', and has no room in a ring.
        rows = [replace(row, right='100%') if row.right == '100.0%' else row for row in rows]
        self.found = {row.text: row for row in rows}
        self.choices = [row for row in rows if row.tyre]
        self.body = next((row.body for row in rows if row.body is not None), None)
        self.k = STOP_SCALE * scale
        self.width = width or usual * self.k
        self.shift = (self.width - usual * self.k) / 2
        self.zones, self.usual, self.scale = zones, usual, scale
        self.sizes = {name: max(6, round(size * self.k)) for name, size in sizes.items()}
        self.texts, self.shapes, self.bars = [], [], []

    def x(self, x):
        first, second = self.zones
        return x * self.k + (0 if x < first else 2 * self.shift if x > second else self.shift)

    def text(self, words, x, baseline, size, color='text', align='left', room=0, numbers=False):
        if words:
            size = self.sizes[size]
            self.texts.append(
                Text(words, self.x(x), baseline * self.k, size, color, align, room * self.k, numbers)
            )

    def line(self, x, y, width, height):
        thin = max(1.0, 2 * self.k)
        self.shapes.append(Box(x, y, width or thin, height or thin, DASH_LINE, opacity=0.7))

    def chip(self, x, y, width, height, row, radius=0.0):
        """A compound's box, in pixels of the screen; the one picked framed."""
        picked = bool(row.own)
        colour, share = (TURBO_PICKED, 0.22) if picked else (CHOICE, 0.6)
        self.shapes.append(Box(x, y, width, height, colour, TURBO_PICKED if picked else '', share, radius))

    def car(self, box, across=False, glow=False, pill=False):
        levels = {name: row.level for name, row in self.found.items() if row.level}
        return CarPlace(
            box,
            self.body,
            levels['TIRES'][:2] if 'TIRES' in levels else None,
            levels['HEALTH'][1] if glow and 'HEALTH' in levels else '',
            across,
            pill,
        )

    def card(self, height, **more):
        return Card(
            round(self.width),
            round(height * self.k),
            tuple(self.texts),
            tuple(self.bars),
            shapes=tuple(self.shapes),
            scale=self.scale,
            **more,
        )


# The strip. Its foot (the compounds, the fuel to finish) is not in the concept, which leaves it free: a player in the
# box needs both.
STRIP_WIDTH, STRIP_HEIGHT, STRIP_FOOT = 2080, 500, 60
STRIP_SIZES = {
    'title': 44, 'label': 32, 'value': 56, 'note': 36, 'part': 36, 'huge': 152, 'stood': 88, 'foot': 34,
}  # fmt: skip
STRIP_LEFT, STRIP_VALUES, STRIP_BARS, STRIP_TIMES, STRIP_RIGHT = 48, 852, 1012, 1472, 2024
STRIP_BAR = 360


def _strip(rows, scale, width):
    made = _Drawing(rows, scale, width, STRIP_WIDTH, (830, 1400), STRIP_SIZES)
    found, k = made.found, made.k
    head, stood = found.get('PIT STOP'), found.get('STOPPED')
    made.text('PIT STOP', STRIP_LEFT, 63, 'title')
    if head is not None:
        made.text(head.tail, 348, 63, 'title', head.tail_color, room=470)
    for index, name in enumerate(('FUEL', 'TIRES', 'HEALTH')):
        row, y = found.get(name), 136 * index
        if row is None:
            continue
        made.text(name, STRIP_VALUES, y + 75, 'label', LABEL_COLOUR, room=150)
        made.text(row.right, STRIP_VALUES, y + 136, 'value', row.right_color, room=162)
        made.text(row.tail, STRIP_BARS + 24, y + 131, 'note', row.tail_color, room=STRIP_BAR)
        if row.level:
            made.bars.append(
                Cells(made.x(STRIP_BARS), (y + 52) * k, STRIP_BAR * k, 28 * k, row.level[0], row.level[1])
            )
    made.line(made.x(1425), 48 * k, 0, 372 * k)
    for row, name, at, under, size, colour in (
        (head, 'PIT TIME', 76, 217, 'huge', 'text'),
        (stood, 'STOPPED', 312, 390, 'stood', TURBO_PICKED),
    ):
        if row is not None:
            made.text(name, STRIP_TIMES, at, 'part')
            made.text(row.right, STRIP_RIGHT, under, size, colour, 'right', 560)
    finish = found.get('TO FINISH')
    if finish is not None:
        made.text('TO FINISH', STRIP_VALUES, 482, 'label', LABEL_COLOUR, room=150)
        made.text(finish.right.split(' ')[0], STRIP_BARS, 482, 'foot', finish.right_color, room=110)
        made.text(finish.tail, STRIP_BARS + 124, 482, 'foot', finish.tail_color, room=STRIP_BAR - 100)
    each = 760 / max(len(made.choices), 3)
    for index, row in enumerate(made.choices):  # the letter says which, beside the laps a new set lasts
        x = STRIP_LEFT + index * each
        made.chip(x * k, 440 * k, (each - 12) * k, 60 * k, row)
        made.shapes.append(Mark((x + 14) * k, 450 * k, 40 * k, row.tyre, row.tyre_color))
        colour = 'text' if row.own else LABEL_COLOUR
        made.text(row.right or row.text, x + 68, 482, 'foot', colour, room=each - 92)
    foot = STRIP_FOOT if 'FUEL' in found or made.choices else 0  # not by what comes and goes in a stop
    return made.card(STRIP_HEIGHT + foot, car=made.car((68 * k, 150 * k, 712 * k, 220 * k), True, True))


# The Cockpit style's card: each value in a ring, as that style's other gauges.
COCKPIT_WIDTH, COCKPIT_HEIGHT = 880, 1280
COCKPIT_SIZES = {
    'title': 32, 'ring': 34, 'label': 27, 'middle': 47, 'huge': 108, 'stood': 72,
}  # fmt: skip
RING_RADIUS, RING_THICK = 84, 16
COCKPIT_LEFT, COCKPIT_RIGHT = 44, 836


def _waiting(row):
    """What is under a ring: the seconds left alone, as in the concept ('full in 4.9s' -> '4.9 s'), or the words."""
    seconds = re.search(r'([\d.]+)s$', row.tail)
    return f'{seconds[1]} s' if seconds else row.tail


def _cockpit(rows, scale, width):
    made = _Drawing(rows, scale, width, COCKPIT_WIDTH, (45, 835), COCKPIT_SIZES)
    found, k = made.found, made.k
    head, stood = found.get('PIT STOP'), found.get('STOPPED')
    made.text('PIT STOP', COCKPIT_LEFT, 68, 'title')
    if head is not None:
        made.text(
            head.tail if head.tail == 'GO' else head.tail.lower(),
            COCKPIT_RIGHT,
            68,
            'title',
            head.tail_color,
            'right',
            480,
        )
    for name, x, y in (('FUEL', 146, 230), ('HEALTH', 734, 230), ('TIRES', 146, 554)):
        row = found.get(name)
        if row is None:
            continue
        if row.level:
            made.shapes.append(
                Gauge(made.x(x), y * k, RING_RADIUS * k, RING_THICK * k, row.level[0], row.level[1])
            )
        ring = y + COCKPIT_SIZES['ring'] * CAP_SHARE / 2
        made.text(row.right, x, ring, 'ring', row.right_color, 'centre', 120, True)
        made.text(name, x, y + 126, 'label', 'text', 'centre', 210)
        made.text(_waiting(row), x, y + 162, 'label', row.tail_color, 'centre', 210)
    finish = found.get('TO FINISH')
    if finish is not None:
        made.text('TO FINISH', 734, 504, 'label', 'text', 'centre', 210)
        number = finish.right.split(' ')[0]
        made.text(number, 734, 566, 'middle', finish.right_color, 'centre', 190, True)
        words, seconds = finish.tail, ''
        if re.search(r'\d+s$', words):
            words, seconds = words.rsplit(' ', 1)[0], _waiting(finish)
        made.text(words, 734, 612, 'label', finish.tail_color, 'centre', 210)
        made.text(seconds, 734, 648, 'label', finish.tail_color, 'centre', 210)
    room = made.width - 2 * COCKPIT_LEFT * k
    each = (room + 12 * k) / max(len(made.choices), 3)
    for index, row in enumerate(made.choices):
        x, wide = COCKPIT_LEFT * k + index * each, each - 12 * k
        made.chip(x, 800 * k, wide, 96 * k, row, 48 * k)
        ring = min(40 * k, wide * 0.2)
        made.shapes.append(Mark(x + 28 * k, 848 * k - ring / 2, ring, row.tyre, row.tyre_color))
        left, size = x + 44 * k + ring, made.sizes['label']
        for words, baseline, colour in (
            (row.text, 842 if row.right else 858, 'text'),
            (row.right, 874, LABEL_COLOUR),
        ):
            if words:
                space = wide - (left - x) - 18 * k
                made.texts.append(Text(words, left, baseline * k, size, colour, 'left', space))
    made.line(COCKPIT_LEFT * k, 932 * k, room, 0)
    for row, name, small, at, under, size, colour in (
        (head, 'PIT TIME', 'entry to exit', 1012, 1068, 'huge', 'text'),
        (stood, 'STOPPED', 'standing', 1168, 1204, 'stood', TURBO_PICKED),
    ):
        if row is not None:
            made.text(name, COCKPIT_LEFT, at, 'title')
            made.text(small, COCKPIT_LEFT, at + 40, 'label', LABEL_COLOUR)
            made.text(row.right, COCKPIT_RIGHT, under, size, colour, 'right', 480, True)
    car = made.car((made.x(300), 115 * k, 280 * k, 638 * k), pill=True)
    return made.card(COCKPIT_HEIGHT, car=car, face=('style',))
