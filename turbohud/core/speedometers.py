"""The Turbo style's other speedometers beside its dash (core.turbo._dash), from the concepts the user chose on
2026-12-19: Formula (the gear in a gate under shift lights), Rally (rising bars), Hypercar (an arc of
the revs) and Virtual (two round dials); the names are the user's, as is Touring for the dash. Each is placed
in its concept's pixels from the dash's rows (styles.turbo_contents), as large as its box allows (turbo.FITTED), without
the concepts' TurboHUD label. TSU gives the engine's pitch, no RPM: the revs are in percent. No Qt here.
"""

from turbohud.core.hud import TURBO_DASH, TURBO_FORMULA, TURBO_HYPERCAR, TURBO_RALLY, TURBO_VIRTUAL
from turbohud.core.turbo import (
    DASH_FOOT_LINE,
    DASH_SCALE,
    SPEED_UNITS,
    Box,
    Card,
    Dial,
    Level,
    Line,
    Reading,
    Rising,
    Slants,
    Text,
    Ticks,
    fuel_line,
)

# For the player to choose (Settings.speedometer): key -> (name, layout, what it is).
SPEEDOMETERS = {
    'touring': ('Touring', TURBO_DASH, 'The dash: the gear in a ring of the revs, your lap and the fuel too'),
    'formula': ('Formula', TURBO_FORMULA, 'The gear in the middle under a row of shift lights'),
    'rally': ('Rally', TURBO_RALLY, 'The gear over the speed, the revs as bars that rise'),
    'hypercar': ('Hypercar', TURBO_HYPERCAR, 'The gear under an arc of the revs, the speed at its left'),
    'virtual': (
        'Virtual',
        TURBO_VIRTUAL,
        'A round dial for the speed and one for the revs, the gear between',
    ),
}
DEFAULT_SPEEDOMETER = 'touring'

WIDTH = 1640  # the concepts' panels, in their pixels
SCALE = 600 / WIDTH  # to ours at scale 1: as wide as the dash
HEIGHTS = {TURBO_FORMULA: 400, TURBO_RALLY: 400, TURBO_HYPERCAR: 400, TURBO_VIRTUAL: 430}
FUEL_ROOM = 36  # the fuel's line under it, at scale 1, as the dash's; none in an event without fuel
STEER_ROOM = 18  # the steering bar's under it, at scale 1
QUIET = '#9aa0ac'  # the thin lines between the parts
DIAL_TOPS = {'KM/H': 300, 'MPH': 190}  # the speed that fills Virtual's speed dial
HYPERCAR_CUT = 747  # Hypercar's arc, left out without the gear and the revs
VIRTUAL_CUT = 490  # and Virtual's right dial


def speedometer_value(value):
    """A speedometer's key from a file; the dash for anything else."""
    return value if isinstance(value, str) and value in SPEEDOMETERS else DEFAULT_SPEEDOMETER


class _Drawing:
    """What is placed, from the concept's pixels, in the middle of a box wider than it."""

    def __init__(self, rows, scale, width, usual):
        self.found = {row.text: row for row in rows}
        self.gear = self.found.get('GEAR')
        self.speed = next((row for name, row in self.found.items() if name in SPEED_UNITS), None)
        self.k = SCALE * scale
        self.width = width or usual * self.k
        self.left = (self.width - usual * self.k) / 2
        self.texts, self.shapes = [], []

    def x(self, x):
        return self.left + x * self.k

    def size(self, size):
        return max(5, round(size * self.k))

    def text(self, words, x, baseline, size, color='text', align='left', room=0):
        place = self.x(x), baseline * self.k, self.size(size)
        self.texts.append(Text(words, *place, color, align, room * self.k))

    def gear_at(self, x, baseline, size, room):
        if self.gear is not None:
            self.text(self.gear.right, x, baseline, size, self.gear.right_color, 'centre', room)

    def speed_at(self, x, baseline, size, room, unit, align='centre'):
        """The speed, and its unit at `unit` (x, baseline, size, align, room)."""
        if self.speed is not None:
            self.text(self.speed.right, x, baseline, size, self.speed.right_color, align, room)
            at, under, small, side, most = unit
            self.text(self.speed.text.lower(), at, under, small, align=side, room=most)

    def reading(self, value, x, baseline, size, align, room=0):
        """How far `value` is, in percent: told as it is drawn."""
        place = self.x(x), baseline * self.k, self.size(size)
        self.shapes.append(Reading(value, *place, align, room * self.k))

    def pedal(self, name, label, baseline, bar, percent, size=44, room=0):
        """A pedal's name at `label`, its bar (x, y, width, height) and its percentage, its right end at `percent`."""
        value, colour = ('brake', 'behind') if name == 'BRAKE' else ('throttle', 'ahead')
        self.text(name, label, baseline, size, room=room)
        x, y, width, height = bar
        box = self.x(x), y * self.k, width * self.k, height * self.k
        self.shapes.append(Level(*box, value, colour, 6 * self.k))
        self.reading(value, percent, baseline, size, 'right')

    def line(self, *points, color='style', thick=6, fade=(0.0, 0.0)):
        placed = tuple((self.x(x), y * self.k) for x, y in points)
        self.shapes.append(Line(placed, max(1.0, thick * self.k), color, fade))

    def rule(self, x, y, right):
        """A thin line across, from `x` to `right`, fading out at both ends."""
        self.line((x, y), (right, y), color=QUIET, thick=3, fade=(0.1, 0.1))


def place(layout, rows, scale, width, wide, steer, geared):
    """The Card of the dash's `rows` as `layout`; `geared`: with the gear and the revs (the option Gear and revs)."""
    usual = WIDTH
    if not geared:
        usual -= {TURBO_HYPERCAR: HYPERCAR_CUT, TURBO_VIRTUAL: VIRTUAL_CUT}.get(layout, 0)
    drawing = _Drawing(rows, scale, width, usual)
    _PLACED[layout](drawing, geared)
    tall = HEIGHTS[layout] * drawing.k
    if 'FUEL' in drawing.found:  # else the card is that much shorter, in the middle of its box
        edge = 11 * scale
        line = drawing.width - 2 * edge, max(1.0, DASH_SCALE * scale)
        drawing.shapes.append(Box(edge, tall, *line, DASH_FOOT_LINE))
        fuel_line(drawing.found, drawing.texts, wide, drawing.width, tall + 21 * scale, DASH_SCALE * scale)
        tall += FUEL_ROOM * scale
    return Card(
        round(drawing.width),
        round(tall + (STEER_ROOM * scale if steer else 0)),
        tuple(drawing.texts),
        shapes=tuple(drawing.shapes),
        steer_top=tall - 4 * scale if steer else 0.0,
        scale=scale,
        face=('bare',),
    )


def _formula(d, geared):
    # Half the gate's width at its top and its foot: the speed needs more than the gear.
    top, foot = (116, 208) if geared else (250, 342)
    left = (60, 288), (820 - foot, 276), (820 - top, 104)
    right = (820 + top, 104), (820 + foot, 276), (1580, 288)
    d.line(*left, *right, fade=(0.25, 0.25))
    if geared:
        d.shapes.append(Slants(d.x(490), 38 * d.k, 660 * d.k, 26 * d.k, 10, 'revs', lean=0.0))
        d.text('REVS', 346, 152, 44, align='centre')
        d.reading('revs', 346, 246, 100, 'centre', 400)
        d.gear_at(820, 300, 225, 210)
        d.speed_at(1385, 240, 136, 330, (1410, 240, 46, 'left', 190), 'right')
    else:
        d.speed_at(820, 270, 170, 480, (820, 78, 46, 'centre', 300))
    d.pedal('BRAKE', 100, 366, (465, 340, 270, 28), 440, room=180)
    d.pedal('THROTTLE', 890, 366, (1150, 340, 260, 28), 1580, room=240)


def _rally(d, geared):
    d.line((662, 40), (662, 370), thick=5, fade=(0.12, 0.12))
    if geared:
        d.text('GEAR', 90, 138, 46, room=175)
        d.gear_at(400, 172, 170, 220)
        d.rule(80, 207, 628)
        d.text('REVS', 718, 104, 46, room=160)
        d.reading('revs', 890, 108, 70, 'left')
        d.shapes.append(Rising(d.x(718), 221 * d.k, 830 * d.k, 48 * d.k, 111 * d.k, 18, 'revs'))
        d.rule(718, 247, 1560)
    up = 0 if geared else 115  # alone: in the middle
    d.text('SPEED', 90, 342 - up, 46, room=175)
    d.speed_at(506, 352 - up, 120, 232, (516, 352 - up, 38, 'left', 112), 'right')
    up = 0 if geared else 110
    d.pedal('BRAKE', 718, 302 - up, (995, 273 - up, 390, 30), 1560, room=245)
    d.pedal('THROTTLE', 718, 372 - up, (995, 343 - up, 390, 30), 1560, room=245)


def _hypercar(d, geared):
    d.speed_at(205, 232, 122, 330, (205, 296, 46, 'centre', 300))
    cut = 0 if geared else HYPERCAR_CUT
    if geared:
        d.line((396, 80), (396, 350), color=QUIET, thick=3, fade=(0.12, 0.12))
        x, y = d.x(770), 364 * d.k
        d.shapes.append(Dial(x, y, 324 * d.k, 32 * d.k, 20, 'revs', 180, 180, 1.0))
        d.shapes.append(Ticks(x, y, 282 * d.k, 14 * d.k, 21, 180, 180, 2.5 * d.k))
        d.text('REVS', 770, 140, 34, align='centre')
        d.reading('revs', 770, 198, 60, 'centre', 330)
        d.gear_at(770, 360, 190, 300)
    d.line((1143 - cut, 80), (1143 - cut, 350), thick=5, fade=(0.12, 0.12))
    d.pedal('BRAKE', 1186 - cut, 146, (1186 - cut, 166, 400, 28), 1586 - cut, room=240)
    d.pedal('THROTTLE', 1186 - cut, 276, (1186 - cut, 296, 400, 28), 1586 - cut, room=240)


def _virtual(d, geared):
    y = 218
    _round(d, 300, y, 'speed', _speed_share(d.speed))
    d.speed_at(300, y + 26, 100, 270, (300, y + 84, 40, 'centre', 200))
    if geared:
        _round(d, 1340, y, 'revs')
        d.text('REVS', 1340, y - 42, 36, align='centre')
        d.reading('revs', 1340, y + 40, 86, 'centre', 270)
        d.text('GEAR', 820, 62, 38, align='centre')
        d.gear_at(820, 222, 190, 220)
        d.line((530, 212), (640, 212), (695, 125), thick=5, fade=(0.4, 0.2))
        d.line((1110, 212), (1000, 212), (945, 125), thick=5, fade=(0.4, 0.2))
    up = 0 if geared else 108  # alone: in the middle
    d.pedal('BRAKE', 530, 308 - up, (752, 281 - up, 223, 28), 1110, 38, 200)
    d.rule(530, 332 - up, 1110)
    d.pedal('THROTTLE', 530, 382 - up, (752, 355 - up, 223, 28), 1110, 38, 200)


def _speed_share(row):
    """How far Virtual's speed dial is lit: 0 for a speed not known ('-')."""
    try:
        return float(row.right) / DIAL_TOPS[row.text] if row is not None else 0.0
    except ValueError:
        return 0.0


def _round(d, x, y, value, share=None):
    """A dial of Virtual: its ring lit as far as `value` (or `share`), a thin line with ticks inside it."""
    x, y = d.x(x), y * d.k
    d.shapes.append(Dial(x, y, 190 * d.k, 14 * d.k, 45, value, 225, 270, 1.0, share))
    d.shapes.append(Ticks(x, y, 166 * d.k, 13 * d.k, 10, 225, 270, 2.5 * d.k, True))


_PLACED = {TURBO_FORMULA: _formula, TURBO_RALLY: _rally, TURBO_HYPERCAR: _hypercar, TURBO_VIRTUAL: _virtual}
