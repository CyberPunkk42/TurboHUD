"""The colour themes of TurboHUD's window, the move-mode panel (asked for by the user on 2026-12-08: neon,
futuristic colours to choose from, the choice kept). Each is a main neon colour and an accent; the window's
other colours are worked out from them over a near-black ground. The HUD's own colours are not in it
(Settings > Look)."""

from dataclasses import dataclass

# (key, name, its two colours in words, main, accent): the pairs of the mockup the user liked.
MENU_THEMES = (
    ('ice', 'Ice', 'Cyan · magenta', '#00e5ff', '#ff4fd8'),
    ('deep', 'Deep blue', 'Blue · purple', '#3d8bff', '#b45cff'),
    ('synth', 'Synthwave', 'Purple · pink', '#b45cff', '#ff4fd8'),
    ('violet', 'Violet gold', 'Purple · yellow', '#b45cff', '#fcee0a'),
    ('neon', 'Neon city', 'Yellow · cyan', '#fcee0a', '#00e5ff'),
    ('acid', 'Acid', 'Yellow · green', '#e8ff2a', '#39ff6a'),
    ('toxic', 'Toxic', 'Green · yellow', '#39ff6a', '#fcee0a'),
    ('circuit', 'Circuit', 'Green · cyan', '#39ff6a', '#00e5ff'),
    ('redline', 'Redline', 'Red · yellow', '#ff2a4a', '#fcee0a'),
    ('afterburner', 'Afterburner', 'Yellow · red', '#ffd21f', '#ff2a4a'),
    ('blaze', 'Blaze', 'Orange · pink', '#ff8a1f', '#ff4fd8'),
    ('hotpink', 'Hot pink', 'Pink · cyan', '#ff3ea5', '#00e5ff'),
)
DEFAULT_MENU_THEME = 'ice'
GROUND = (5, 6, 10)  # the window's near-black ground, a little of the main colour mixed in
TEXT = (236, 239, 244)
MUTED = (163, 172, 184)
DARK_TEXT = (7, 8, 13)  # on a button filled with the main colour


@dataclass(frozen=True)
class MenuPalette:
    """A theme's colours, as (r, g, b)."""

    key: str
    name: str
    main: tuple
    accent: tuple
    ground: tuple  # the window
    field: tuple  # buttons, lists and boxes
    border: tuple  # their edges
    text: tuple
    muted: tuple  # headings and help
    on_main: tuple  # text on the main colour


def _rgb(hex_colour):
    value = hex_colour.lstrip('#')
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def mix(colour, other, share):
    """`share` (0 to 1) of `colour` in `other`, as CSS's color-mix."""
    return tuple(round(a * share + b * (1 - share)) for a, b in zip(colour, other))


def menu_theme_key(value):
    """`value` where it names a theme, else the default (an old or hand-edited settings file)."""
    return value if any(value == key for key, *_ in MENU_THEMES) else DEFAULT_MENU_THEME


def menu_palette(key):
    """The colours of the theme `key` (the default for an unknown one)."""
    key = menu_theme_key(key)
    _, name, _, main, accent = next(theme for theme in MENU_THEMES if theme[0] == key)
    main, accent = _rgb(main), _rgb(accent)
    return MenuPalette(
        key=key,
        name=name,
        main=main,
        accent=accent,
        ground=mix(main, GROUND, 0.05),
        field=mix(main, (10, 11, 18), 0.10),
        border=mix(main, (26, 29, 39), 0.35),
        text=mix(main, TEXT, 0.08),
        muted=mix(main, MUTED, 0.20),
        on_main=DARK_TEXT,
    )
