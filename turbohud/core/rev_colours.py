"""The Turbo style's colour sets, or the player's own: what its speedometer is lit in with the revs (the user,
2026-12-17), and any section's highlight and lines (the user, 2026-12-19). No Qt here.
"""

import re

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
# The colour of a set's lines (a card's red line, a heading's stepped one): the one the set is named for.
SET_LINES = {
    'turbo': '#ff1f2d',
    'ice': '#35b6ff',
    'acid': '#5be04a',
    'neon': '#a06bff',
    'mono': '#c3cad6',
}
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


def rev_palette_value(value):
    """A colour set's key from a file (OWN_PALETTE: the player's own)."""
    known = isinstance(value, str) and (value in REV_PALETTES or value == OWN_PALETTE)
    return value if known else DEFAULT_REV_PALETTE


def rev_colours_of(palette, own):
    """The three colours of the set `palette`, or the player's `own`."""
    return REV_PALETTES[palette][1] if palette in REV_PALETTES else tuple(own)


def section_colours_value(value):
    """A section's own Turbo colours from a file (SectionPlace.colours): a set's key, the player's own two
    ('#rrggbb', '#rrggbb'), or None for the style's."""
    if isinstance(value, str):
        return value if value in REV_PALETTES else None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    good = all(isinstance(one, str) and re.fullmatch('#[0-9a-fA-F]{6}', one) for one in value)
    return tuple(one.lower() for one in value) if good else None


def section_scheme(colours):
    """(the highlight, the lines) of a section's own Turbo colours (section_colours_value); None: the style's."""
    if colours in REV_PALETTES:
        return REV_PALETTES[colours][1][0], SET_LINES[colours]
    return colours


def speed_colours(palette, own):
    """The same for Speed and pedals, whose one choice of colours (Settings.rev_palette) lights its revs too: the Turbo
    set leaves its highlight and lines in the style's colours, as they were before."""
    if palette == OWN_PALETTE:
        return tuple(own[:2])
    return None if palette == DEFAULT_REV_PALETTE else palette
