"""The colours the Turbo style's dash lights its gear ring and its row of cells in with the revs (the user, 2026-12-17):
the sets, or the player's own three. No Qt here.
"""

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


def rev_palette_value(value):
    """A colour set's key from a file (OWN_PALETTE: the player's own)."""
    known = isinstance(value, str) and (value in REV_PALETTES or value == OWN_PALETTE)
    return value if known else DEFAULT_REV_PALETTE


def rev_colours_of(palette, own):
    """The three colours of the set `palette`, or the player's `own`."""
    return REV_PALETTES[palette][1] if palette in REV_PALETTES else tuple(own)
