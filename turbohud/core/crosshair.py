"""The Crosshair (asked for by the user on 2026-12-30, the shapes chosen from samples): a mark at one place of the screen to aim
missiles by, drawn over the game's picture. A second, moving mark shows where the car's nose points (core.aim). Its look is kept with
its place (SectionPlace.crosshair), so each layout has its own. No Qt here.

A shape is made of parts, in units where the box is 100 wide and its middle is (0, 0): ('line', x, y, x, y, ...), closed where
it ends as it began, ('ring', radius) and ('dot', x, y, radius)."""

import re
from dataclasses import dataclass


def _arms(near, far, top=True):
    ways = ((-1, 0), (1, 0), (0, 1), (0, -1))[: 4 if top else 3]
    return tuple(('line', x * near, y * near, x * far, y * far) for x, y in ways)


def _corners(reach, long):
    return tuple(
        ('line', x * (reach - long), y * reach, x * reach, y * reach, x * reach, y * (reach - long))
        for x in (-1, 1)
        for y in (-1, 1)
    )


SHAPES = {  # key -> (name, its parts)
    'gapdot': ('Gap and dot', (*_arms(16, 46), ('dot', 0, 0, 5))),
    'dot': ('Dot', (('dot', 0, 0, 10),)),
    'cross': ('Cross', (('line', -46, 0, 46, 0), ('line', 0, -46, 0, 46))),
    'gap': ('Cross with a gap', _arms(14, 46)),
    'tee': ('T shape', _arms(14, 46, top=False)),
    'circle': ('Circle', (('ring', 40),)),
    'circledot': ('Circle and dot', (('ring', 40), ('dot', 0, 0, 6))),
    'circlecross': ('Circle and cross', (('ring', 28), *_arms(16, 46))),
    'corners': ('Corner brackets', (*_corners(40, 20), ('dot', 0, 0, 5))),
    'chevron': ('Chevron', (('line', -30, 30, 0, 0, 30, 30),)),
    'diamond': (
        'Diamond',
        (
            ('line', 0, -33, 33, 0, 0, 33, -33, 0, 0, -33),
            ('dot', 0, 0, 5),
        ),
    ),
    'dots': ('Four dots', tuple(('dot', x, y, 7) for x, y in ((0, -34), (34, 0), (0, 34), (-34, 0)))),
}
DEFAULT_SHAPE = 'gapdot'
COLOURS = (  # those of the Turbo style's sets, white first
    '#ffffff',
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
)
LINES = (1, 12)  # the least and the most pixels a line is thick
OPACITIES = (10, 100)  # percent
FAR = (10, 300)  # how far ahead of the nose the moving mark is, in metres (the game's units)


@dataclass(frozen=True)
class Crosshair:
    """How it looks, and when it shows."""

    shape: str = DEFAULT_SHAPE  # a key of SHAPES
    colour: str = COLOURS[0]
    opacity: int = 100
    line: int = 3
    always: bool = False  # in every event; else only in one with missiles to shoot
    moving: bool = False  # a second mark where the car's nose points (core.aim)
    moving_shape: str = 'circle'
    moving_colour: str = '#2ee06a'
    far: int = 60  # in metres: the cars nearest in a race are about that far (core.carnames.FULL_TO)
    joined: bool = False  # a line from the one to the other


DEFAULT = Crosshair()


@dataclass(frozen=True)
class CrosshairView:
    """What the section is given in an event: whether it has missiles to shoot."""

    missiles: bool = True


def crosshair_data(crosshair):
    """`crosshair` for a file."""
    return {
        'shape': crosshair.shape,
        'colour': crosshair.colour,
        'opacity': crosshair.opacity,
        'line': crosshair.line,
        'always': crosshair.always,
        'moving': crosshair.moving,
        'moving_shape': crosshair.moving_shape,
        'moving_colour': crosshair.moving_colour,
        'far': crosshair.far,
        'joined': crosshair.joined,
    }


def crosshair_value(data):
    """A Crosshair from a file, what is wrong in it as at first; None where there is none, or it is as at first."""
    if not isinstance(data, dict):
        return None

    def number(name, least, most):
        value = data.get(name)
        whole = isinstance(value, int) and not isinstance(value, bool)
        return min(max(value, least), most) if whole else getattr(DEFAULT, name)

    def shape(name):
        value = data.get(name)
        return value if isinstance(value, str) and value in SHAPES else getattr(DEFAULT, name)

    def colour(name):
        value = data.get(name)
        good = isinstance(value, str) and re.fullmatch('#[0-9a-fA-F]{6}', value)
        return value.lower() if good else getattr(DEFAULT, name)

    found = Crosshair(
        shape('shape'),
        colour('colour'),
        number('opacity', *OPACITIES),
        number('line', *LINES),
        data.get('always') is True,
        data.get('moving') is True,
        shape('moving_shape'),
        colour('moving_colour'),
        number('far', *FAR),
        data.get('joined') is True,
    )
    return None if found == DEFAULT else found
