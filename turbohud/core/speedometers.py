"""The Turbo style's other speedometers beside its dash (the user, 2026-12-17, from a concept they chose): round dials of
segments, with a needle or with two rings, and rising bars; and the colour sets they and the dash are lit in. Where each
part goes, as turbohud.core.turbo; drawn by turbohud.hud.turbo. No Qt here.

The places are measured off the concept: its pixels, each dial's middle at (0, 0).
"""

import math
from dataclasses import replace

from turbohud.core.hud import (
    CAP_SHARE,
    TURBO_DASH,
    TURBO_NEEDLE,
    TURBO_RINGS,
    TURBO_RISING,
    TURBO_SEGMENTS,
)
from turbohud.core.turbo import (
    DASH_STEER,
    LABEL_COLOUR,
    SPEED_UNITS,
    Arc,
    Card,
    Dial,
    Needle,
    Rising,
    Slants,
    Text,
)

# The choices (Settings.speedometer): key -> (its name, its layout, what it looks like).
SPEEDOMETERS = {
    'dash': ('Dash', TURBO_DASH, 'The gear in a ring of the revs, the speed, the pedals and the fuel'),
    'segments': ('Segments', TURBO_SEGMENTS, 'A round dial of cells that fill up with the speed'),
    'needle': ('Needle', TURBO_NEEDLE, 'A round dial with numbers and a needle, the gear under its hub'),
    'rings': (
        'Double ring',
        TURBO_RINGS,
        'The speed as a ring, the throttle and the brake as a ring inside it',
    ),
    'rising': (
        'Rising bars',
        TURBO_RISING,
        'Bars that rise with the revs, or with the speed without the gear',
    ),
}
DEFAULT_SPEEDOMETER = 'dash'
# The colour sets (Settings.rev_palette): key -> (its name, the first, the middle and the last cell's colour).
REV_PALETTES = {
    'turbo': ('Turbo', ('#ffd000', '#ff7a00', '#ff1f2d')),
    'ice': ('Ice', ('#b8f3ff', '#35b6ff', '#2f5bff')),
    'acid': ('Acid', ('#e8ff3a', '#5be04a', '#00a88f')),
    'neon': ('Neon', ('#4af2ff', '#a06bff', '#ff3ea5')),
    'mono': ('Mono', ('#ffffff', '#c3cad6', '#ff3b4a')),
}
DEFAULT_REV_PALETTE = 'turbo'
OWN_PALETTE = 'own'  # the player's three colours (Settings.rev_own)
DEFAULT_REV_COLOURS = REV_PALETTES[DEFAULT_REV_PALETTE][1]
# What each of the player's own three can be, beside those of the sets.
REV_SWATCHES = (
    '#ffd000',
    '#ff7a00',
    '#ff1f2d',
    '#ff3ea5',
    '#a06bff',
    '#2f5bff',
    '#35b6ff',
    '#4af2ff',
    '#2ee06a',
    '#e8ff3a',
    '#ffffff',
)


def speedometer_value(value):
    """A speedometer's key from a file; the dash where it names none."""
    return value if isinstance(value, str) and value in SPEEDOMETERS else DEFAULT_SPEEDOMETER


def rev_palette_value(value):
    """A colour set's key from a file (OWN_PALETTE: the player's own)."""
    known = isinstance(value, str) and (value in REV_PALETTES or value == OWN_PALETTE)
    return value if known else DEFAULT_REV_PALETTE


def rev_colours_of(palette, own):
    """The three colours of the set `palette`, or the player's `own`."""
    return REV_PALETTES[palette][1] if palette in REV_PALETTES else tuple(own)


# How far a dial goes, and the step between its numbers: the first, and the larger ones for a car faster than that.
DIAL_TOPS = {
    SPEED_UNITS[0]: ((280, 40), (420, 60), (560, 80)),
    SPEED_UNITS[1]: ((180, 30), (270, 45), (360, 60)),
}


def dial_top(unit, fastest):
    """(the dial's last number, the step between its numbers) for a car that has gone `fastest` in `unit`."""
    tops = DIAL_TOPS.get(unit, DIAL_TOPS[SPEED_UNITS[0]])
    return next((top for top in tops if fastest <= top[0]), tops[-1])


RADIUS = 228  # a dial's, in the concept's pixels
DIAL_SCALE = 160 / (2 * RADIUS)  # its pixels to ours at scale 1: about as tall as the dash
BARS_WIDTH, BARS_HEIGHT = 482, 374
# The pedals and the fuel on the dials (Settings.dial_extras; the user, 2026-12-17: as the dash has), in the same pixels.
FOOT_HEIGHT, FOOT_GAP, FOOT_SIDE = (
    88,
    8,
    26,
)  # the fuel's plate under a round dial: its height, over it, at its sides
FOOT_LINE = 32  # between its two lines
BARS_PEDALS, BARS_FOOT = 62, 76  # what the pedals and the fuel add to the rising bars' height
RED_FROM = 0.82  # where the needle's dial turns to the last colour, as a share of it


def place(layout, rows, scale, width, steer, geared, extras=False):
    """The Card of a speedometer for `rows` (styles.turbo_contents') at `scale`, in the middle of a box `width` wide.
    `extras`: with the pedals and the fuel (the double ring has its pedals either way)."""
    found = {row.text: row for row in rows}
    k = DIAL_SCALE * scale
    if layout == TURBO_RISING:
        return _rising(found, k, scale, width, steer, geared, extras)
    width = width or 2 * RADIUS * k
    middle = width / 2
    texts, shapes = [], []

    def text(words, x, baseline, cap, color='text', room=0.0):
        size = max(5, round(cap / CAP_SHARE * k))
        texts.append(Text(words, middle + x * k, (RADIUS + baseline) * k, size, color, 'centre', room * k))

    def arc(radius, thick, start, sweep, value='', color=''):
        shapes.append(Arc(middle, RADIUS * k, radius * k, thick * k, start, sweep, value, color))

    def pedals(radius, thick, start, sweep):
        """The throttle up the left side and the brake up the right one, `start` degrees from the dial's right."""
        for first, turn, value, colour in (
            (start, sweep, 'throttle', 'ahead'),
            (180 - start, -sweep, 'brake', 'behind'),
        ):
            arc(radius, thick, first, turn)
            arc(radius, thick, first, turn, value, colour)

    unit = next((name for name in SPEED_UNITS if name in found), SPEED_UNITS[0])
    speed, gear = found.get(unit), found.get('GEAR')
    small = unit.lower()
    if layout == TURBO_SEGMENTS:
        shapes.append(Dial(middle, RADIUS * k, 213 * k, 41 * k, 28, 'speed', 225, 270, 2.6))
        if extras:
            pedals(164, 12, 225, 132)
        if speed is not None:
            text(speed.right, 0, 37, 82, speed.right_color, 270 if extras else 300)
        text(small, 0, 85, 20, LABEL_COLOUR)
        if gear is not None:
            text(gear.right, 0, 178, 48, 'rev')
    elif layout == TURBO_NEEDLE:
        _needle_face(text, arc, dial_top(unit, float(found['TOP'].right) if 'TOP' in found else 0))
        if extras:
            pedals(114, 10, 200, 98)
        if gear is not None:  # between the hub and the speed, where the needle never points
            text(gear.right, 0, 78, 40, 'rev')
        if speed is not None:
            text(speed.right, 0, 141, 50, speed.right_color, 150)
        text(small, 0, 179, 18, LABEL_COLOUR)
        shapes.append(
            Needle(middle, RADIUS * k, 178 * k, 20 * k, NEEDLE_START, NEEDLE_SWEEP, *_ticks(unit, found, k))
        )
    else:
        arc(216, 26, 225, 270)
        arc(216, 26, 225, 270, 'speed', 'rev')
        pedals(180, 25, 225, 132)
        if speed is not None:
            text(speed.right, 0, 5, 67, speed.right_color, 270)
        text(small, 0, 51, 20, LABEL_COLOUR)
        if gear is not None:
            text(gear.right, 0, 124, 44, gear.right_color)
            text('GEAR', 0, 180, 18, LABEL_COLOUR)
    side = 2 * RADIUS * k
    face = (middle, side / 2, side / 2)
    if extras:
        top = side + FOOT_GAP * k
        if _fuel_lines(found, texts, middle - RADIUS * k, middle + RADIUS * k, top, FOOT_HEIGHT * k, k):
            face = (*face, top, FOOT_HEIGHT * k)
        side = top + FOOT_HEIGHT * k
    return Card(
        round(width),
        round(side + (DASH_STEER * scale if steer else 0)),
        tuple(texts),
        shapes=tuple(shapes),
        steer_top=side + 4 * scale if steer else 0.0,
        scale=scale,
        face=face,
    )


NEEDLE_START, NEEDLE_SWEEP = 220, 260  # the needle's way: degrees, from the lower left clockwise


def _needle_face(text, arc, top):
    """The needle dial's rim, its last part in the last colour, and its numbers."""
    last, step = top
    arc(222, 10, NEEDLE_START, NEEDLE_SWEEP)
    arc(222, 10, NEEDLE_START - RED_FROM * NEEDLE_SWEEP, (1 - RED_FROM) * NEEDLE_SWEEP, 'whole', 'rev-last')
    for number in range(0, last + 1, step):
        angle = math.radians(NEEDLE_START - number / last * NEEDLE_SWEEP)
        text(str(number), 158 * math.cos(angle), -158 * math.sin(angle) + 11, 22)


def _ticks(unit, found, k):
    """(how many spaces between ticks, every how many a long one, the ticks' outer radius) of the needle's dial."""
    last, step = dial_top(unit, float(found['TOP'].right) if 'TOP' in found else 0)
    each = 4 if unit == SPEED_UNITS[0] else 3
    return last // step * each, each, 212 * k


def _fuel_lines(found, texts, left, right, top, height, k):
    """The fuel, the laps it lasts and the laps to spare at the finish, in two lines in the middle of `height`; the
    running lap where the event has no fuel, as at the dash's foot. How many lines there are."""
    fuel, finish, lap = found.get('FUEL'), found.get('FINISH'), found.get('LAP')
    lines = []
    if fuel is not None:
        lines.append(('FUEL', 'text', fuel, fuel.tail))
        if finish is not None:
            words = f'{finish.right} LAPS' if finish.right[-1:].isdigit() else finish.right
            lines.append(('FINISH', 'style', replace(finish, right=words), ''))
    elif lap is not None:
        lines.append(('LAP', 'text', lap, ''))
    size = max(5, round(18 / CAP_SHARE * k))
    first = top + (height + (18 - (len(lines) - 1) * FOOT_LINE) * k) / 2
    for index, (name, colour, row, tail) in enumerate(lines):
        baseline = first + index * FOOT_LINE * k
        texts.append(Text(name, left + FOOT_SIDE * k, baseline, size, colour))
        if tail:
            texts.append(Text(row.right, left + 246 * k, baseline, size, row.right_color, 'right', 100 * k))
            texts.append(Text(tail, right - FOOT_SIDE * k, baseline, size, 'text', 'right', 180 * k))
        else:
            texts.append(
                Text(row.right, right - FOOT_SIDE * k, baseline, size, row.right_color, 'right', 270 * k)
            )
    return len(lines)


def _rising(found, k, scale, width, steer, geared, extras):
    """The bars rising to the right over the speed and the gear; the revs, or without them the speed. With `extras` the
    pedals as rows of cells under those, and the fuel at the foot."""
    width = width or BARS_WIDTH * k
    texts = []

    def text(words, x, baseline, cap, color, align, room=0.0):
        size = max(5, round(cap / CAP_SHARE * k))
        texts.append(Text(words, x, baseline * k, size, color, align, room * k))

    right = width - 33 * k
    unit = next((name for name in SPEED_UNITS if name in found), SPEED_UNITS[0])
    text(unit, 30 * k, 48, 22, 'text', 'left')
    if unit in found:
        text(found[unit].right, 30 * k, 322, 77, found[unit].right_color, 'left', 290)
    if 'GEAR' in found:
        text(found['GEAR'].right, right, 322, 77, 'rev', 'right', 100)
    bars = Rising(33 * k, 36 * k, right - 33 * k, 170 * k, 16, 'revs' if geared else 'speed')
    shapes, height = [bars], BARS_HEIGHT * k
    if extras:
        half = (right - 33 * k - 24 * k) / 2
        for x, name, value, colour in (
            (33 * k, 'THROTTLE', 'throttle', 'ahead'),
            (right - half, 'BRAKE', 'brake', 'behind'),
        ):
            text(name, x, 368, 16, 'text', 'left')
            shapes.append(Slants(x, 378 * k, half, 24 * k, 8, value, colour))
        top = height + (BARS_PEDALS - 10) * k
        _fuel_lines(found, texts, 7 * k, width - 7 * k, top, BARS_FOOT * k, k)
        height += (BARS_PEDALS + BARS_FOOT) * k
    return Card(
        round(width),
        round(height + (DASH_STEER * scale if steer else 0)),
        tuple(texts),
        shapes=tuple(shapes),
        steer_top=height - 2 * scale if steer else 0.0,
        scale=scale,
        face=('plain',),
    )
