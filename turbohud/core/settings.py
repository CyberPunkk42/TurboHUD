"""TurboHUD's settings: where they live on each system, and reading and writing them.

Settings are one JSON file in the user's settings folder. Reading never fails: a missing,
broken or partly wrong file gives the defaults for whatever is missing or wrong.
"""

import json
import math
import os
import re
import sys
from dataclasses import dataclass, field, fields, replace
from pathlib import Path

from turbohud.core.class_registry import CLASS_TAGS, MAX_CLASS_TAG, class_tag
from turbohud.core.crosshair import Crosshair, crosshair_data, crosshair_value
from turbohud.core.eventcolumns import EVENT, EVENT_FIRST
from turbohud.core.hints import HINTS
from turbohud.core.hud import ARENA_CATEGORIES, ON_BOTH_PAGES, PANEL_CATEGORIES, off_where_left_out
from turbohud.core.menu_themes import DEFAULT_MENU_THEME, menu_theme_key
from turbohud.core.news import seen_value
from turbohud.core.pictures import Picture, picture_data, picture_value
from turbohud.core.pitch import DEFAULT_LOOK, look_value
from turbohud.core.pitstops import DEFAULT_PIT_LAYOUT, pit_layout_value
from turbohud.core.rev_colours import (
    DEFAULT_REV_COLOURS,
    DEFAULT_REV_PALETTE,
    rev_palette_value,
    section_colours_value,
)
from turbohud.core.rockets import DEFAULT_LOOK as DEFAULT_ROCKETS_LOOK
from turbohud.core.rockets import look_value as rockets_look_value
from turbohud.core.rumble import STRENGTH_DEFAULT, strength_value
from turbohud.core.savedlaps import SESSION as DELTA_SESSION
from turbohud.core.savedlaps import against_value
from turbohud.core.speedometers import DEFAULT_SPEEDOMETER, speedometer_value
from turbohud.core.styles import (
    CLASSIC,
    STYLE_NAMES,
    TINT_DEFAULT,
    own_tint_value,
    style_colours_data,
    style_colours_value,
    style_value,
    tint_value,
)
from turbohud.core.watch_camera import CAMERA_KEYS, DEFAULT_CAMERA, NO_CAMERA, SOCCER_CAMERA

COLOUR_BLIND_MODES = ('off', 'all', 'chosen')  # Settings.colour_blind (hud.COLOUR_BLIND_MODES)

APP_NAME = 'TurboHUD'
SETTINGS_FILE = 'settings.json'
LOG_FILE = 'turbohud.log'
PREVIOUS_LOG_FILE = 'turbohud-previous.log'  # the log of the start before
DEFAULT_PLACEMENT = (40, 40, 420, 190)  # x, y, width, height
MIN_WIDTH = 240
MIN_HEIGHT = 100
MIN_SECTION_SIZE = 8  # a saved section smaller than this is broken
SPEED_UNITS = ('kmh', 'mph')
MIN_SCALE = 0.5
MAX_SCALE = 3.0
# 2: a text section's box fits closely round its text; 3: 20 lap times; 4: the track map's
# dark square is its tint (on), where its saved tint meant nothing before; 5: the last and
# best lap has sector bars below its text; 6: text sections have a text size (their own, or the
# global one), and the box follows it; 7: the standings and nearby cars narrower (closer columns);
# 8: nearby cars 4 rows tall where its short list is on (the default since 2026-11-15); 9: the radar's Cockpit
# face became its tint (2026-12-12), off at first as a saved radar's tint already was: nothing to convert; 10: Section
# borders off once (2026-12-12): builds of that day saved them on, their default then, so the line stayed for players
# after the default became off (reported by the user twice); a choice made after this is kept
LAYOUT_VERSION = 10
FONT_LIMITS = (6, 120)  # text sizes in pixels (core.hud.FONT_SIZES)
DEFAULT_FONT = 13  # core.hud.DEFAULT_FONT
_COLOR = re.compile(r'#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?')


@dataclass(frozen=True)
class Theme:
    text_color: str = '#ffffff'
    accent_color: str = '#ffd65a'
    outline_color: str = '#000000c8'  # #rrggbbaa: the dark edge that keeps text readable
    scale: float = 1.0  # size of everything the HUD draws


BLUE_SECONDS = (1.0, 10.0, 0.5)  # the blue flag's warning time: least, most, step
RADAR_SECONDS = (0.2, 3.0, 0.1)  # the proximity radar's
READS_PER_SECOND = (20, 10, 5)  # how often a race may be read; fewer ask less of the game
GROUPS = ('A', 'B', 'C', 'D', 'E', 'F', 'G')  # section groups (E to G since 2026-11-15); '' is none
# The layouts a player keeps ("presets" in the code) have a number each, as many as they like since 2026-12-23 (the user:
# more kinds of event than layouts; ten before). Players see their names; the number is only how the settings know them.
PRESET_NUMBER_MOST = 9999  # a larger number in a file is none
# The layouts' keys: Ctrl+Shift+1 to 9, then 0 (asked for by the user on 2026-12-23), each for the layout the player
# gives it to (Settings.preset_keys).
PRESET_KEYS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 0)
PRESET_NAME_MOST = 24  # letters in a preset's name, such as "Race" or "Recordings"
# The kinds of event a preset can load for by itself as one begins (asked for by players on 2026-11-15), each with a
# layout to drive it and one to watch it (its recordings and spectating): (key, what the settings call it). A kind
# without a layout of its own takes its group's, the first of each (GROUP_MODE; the user's choice of the samples,
# 2026-12-23). turbohud.core.race.event_mode tells them apart. After the group's own, by name (the user, 2026-12-24).
RACING_MODES = (
    ('race', 'Race'),
    ('hotlapping', 'Hotlapping'),
    ('rally', 'Rally'),
    ('specialevent', 'Special Event'),
    ('teamrace', 'Team race'),
)
ARENA_MODES = (
    ('arena', 'All arena events'),  # also one TurboHUD cannot tell apart yet
    ('ctf', 'Capture the flag'),
    ('collector', 'Coin collector'),
    ('deathmatch', 'Deathmatch'),
    ('infiltration', 'Infiltration'),
    ('hill', 'King of the hill'),
    ('soccer', 'Soccer'),
    ('sumo', 'Sumo'),
    ('tag', 'Tag'),
    ('teamdeathmatch', 'Team deathmatch'),
)
EVENT_MODES = RACING_MODES + ARENA_MODES
GROUP_MODE = {
    mode: modes[0][0] for modes in (RACING_MODES, ARENA_MODES) for mode, _label in modes[1:]
}  # 'rally' -> 'race', 'ctf' -> 'arena'; the groups' own not in it
GROUP_NAMES = {'race': 'Race', 'arena': 'Arena'}  # in "Same as Race"
WATCHING = '/watch'  # after a kind, in auto_presets: the layout to watch it ('ctf/watch')
# Before 2026-12-22: a recording and spectating were kinds of their own, every arena mode one 'special'.
OLD_WATCH_MODES = ('recording', 'spectating')
OLD_ARENA_MODE = 'special'


def watched_mode(mode):
    """Whether an auto_presets key (or race.event_mode's answer) is a kind's watching one."""
    return mode.endswith(WATCHING)


def driven_mode(mode):
    """The kind an auto_presets key is of ('ctf/watch' -> 'ctf')."""
    return mode[: -len(WATCHING)] if watched_mode(mode) else mode


def auto_preset_key(mode, chosen):
    """Which of the Load by itself choices `chosen` ({key: preset number}) an event of `mode` (race.event_mode's answer)
    takes, or None: driving, its kind's, else its group's; watching, its kind's watching one, else its group's
    watching one, else as driving it."""
    kind = driven_mode(mode)
    kinds = [kind] + ([GROUP_MODE[kind]] if kind in GROUP_MODE else [])
    keys = [each + WATCHING for each in kinds] if watched_mode(mode) else []
    return next((key for key in keys + kinds if key in chosen), None)


# What else players call a kind of event in a layout's name, as plain letters (_plain), beside its label and its key.
MODE_NICKNAMES = {
    'hotlapping': ('hotlap', 'hotlaps'),
    'deathmatch': ('dm',),
    'teamdeathmatch': ('tdm', 'teamdm'),
    'hill': ('koth',),
    'collector': ('coins', 'coincollection'),
}
WATCHING_WORDS = ('tv', 'watching', 'watch', 'recording', 'recordings', 'replay', 'spectator', 'spectating')


def _plain(name):
    return ''.join(letter for letter in name.casefold() if letter.isalnum())


def named_choices(names, chosen=None):
    """The Load by itself choices `chosen` ({key: preset number}) with those the layouts' `names` {number: name} make by
    themselves (the user, 2026-12-24: their Soccer layout did not load for Soccer): a kind of event without a choice of its own
    takes the layout called as it is ("Soccer", "CTF"), to watch it the one with TV, Recording ... after that ("Soccer TV"). A
    choice made on the Layouts page wins. Not for the groups' own, Race and All arena events: those can be Off."""
    found = {}
    for mode in GROUP_MODE:
        called = {mode, _plain(dict(EVENT_MODES)[mode]), *MODE_NICKNAMES.get(mode, ())}
        for number, name in sorted(names.items(), reverse=True):  # of two with the same name the first
            plain = _plain(name)
            if plain in called:
                found[mode] = number
            elif any(plain == each + word for each in called for word in WATCHING_WORDS):
                found[mode + WATCHING] = number
    return found | (chosen or {})


def set_layout_key(mode, chosen):
    """The key of `chosen` to set so that an event of `mode` takes another layout from now on: the one it goes by where that is
    its own, else as a layout of its own (own_layout_key)."""
    return mode if mode in chosen else own_layout_key(mode, chosen)


def own_layout_key(mode, chosen):
    """The key of `chosen` that "Save as ...'s own layout" sets in an event of `mode`: its kind's driving one, which
    watching it takes too; its watching one where watching it would not take the driving one, or where the kind has a
    driving one already (which stays)."""
    kind = driven_mode(mode)
    if not watched_mode(mode):
        return kind
    taken = auto_preset_key(mode, chosen)
    return mode if kind in chosen or (taken is not None and watched_mode(taken)) else kind


def own_layout_name(key, names):
    """A name for the layout saved for the choice `key`: "Capture the flag", to watch it "Capture the flag TV"; with a
    number after it where one of `names` has it."""
    kind = driven_mode(key)
    name = GROUP_NAMES.get(kind) or dict(EVENT_MODES)[kind]
    return free_name(f'{name} TV' if watched_mode(key) else name, names)


def free_name(name, names):
    """`name`, or with 2, 3 ... after it, so that no layout in `names` {number: name} has it."""
    taken = {kept.casefold() for kept in names.values()}
    tries = [name, *(f'{name} {number}' for number in range(2, len(taken) + 3))]
    return next(each for each in tries if each.casefold() not in taken)


def event_label(mode):
    """How the Layouts page names the event one is in: ("Capture the flag", whether it is watched)."""
    kind = driven_mode(mode)
    return ('Arena event' if kind == 'arena' else dict(EVENT_MODES)[kind]), watched_mode(mode)


def free_key(keys):
    """The first of PRESET_KEYS no layout has in `keys` {key: preset number}, or None."""
    return next((key for key in PRESET_KEYS if key not in keys), None)


def in_order(presets, order):
    """The numbers of `presets` as the Layouts page lists them: in the player's `order`, one not in it (new) at the end."""
    listed = [number for number in order if number in presets]
    return listed + sorted(set(presets) - set(listed))


def moved_in_order(presets, order, number, step):
    """The `order` with preset `number` one line up (`step` -1) or down (1) in the list, as it was at the list's end. A
    deleted preset's number in it stays, so Undo brings that one back near its old line."""
    listed = in_order(presets, order)
    to = listed.index(number) + step if number in listed else -1
    if not 0 <= to < len(listed):
        return tuple(order)
    other = listed[to]
    swapped = {number: other, other: number}
    return tuple(swapped.get(n, n) for n in (*order, *(n for n in listed if n not in order)))


def next_reachable(listed, reachable, current, step):
    """The preset `step` (1: the next, -1: the one before) from `current` among the `reachable` ones, in the order
    the layouts are `listed` in (in_order) and round at its ends; from one that is not reachable, the nearest that way,
    and from None (none in use) the first. None where there is no other."""
    way = list(listed)[::step]
    if current in way:
        at = way.index(current)
        way = way[at + 1 :] + way[:at]
    return next((number for number in way if number in reachable), None)


def with_key(keys, number, key):
    """`keys` {key: preset number} with `key` (None: none) given to preset `number`: each layout has one at most, and a
    key another layout had is this one's now."""
    kept = {k: n for k, n in keys.items() if n != number and k != key}
    return kept if key is None else {**kept, key: number}


def keys_back(then, now, had, presets):
    """The keys after Undo or Redo: as they are `now`, without those of presets gone; a preset brought back (in `presets`,
    not in `had`, those before the step) has the one it had `then`, where that is free. So a key given to a layout stays
    whatever is undone after it."""
    keys = {key: number for key, number in now.items() if number in presets}
    for key, number in then.items():
        if number in presets and number not in had and key not in keys:
            keys[key] = number
    return keys


def usual_keys(numbers):
    """The keys of presets from before players could choose them (2026-12-23): 1 to 9 their own number, 10 the 0."""
    return {number % 10: number for number in sorted(numbers) if number <= 10}


def key_name(key):
    return f'Ctrl+Shift+{key}'


@dataclass(frozen=True)
class SectionPlace:
    """Where one HUD section sits and whether it shows."""

    x: int
    y: int
    width: int
    height: int
    visible: bool = True
    group: str = ''  # sections with the same group (one of GROUPS) move together
    text_centred: bool = False  # its text in the middle of its box, not at the left
    tint: bool = False  # a light tint behind its text while locked; for the track map, its dark square
    font: int | None = None  # a text section's own text size in pixels; None: the global one
    spacing: float = 1.0  # the room between its rows, as a share of the usual (core.hud.SPACINGS)
    # The Standings' columns shown (LAP_COLUMNS), kept with its place so each preset has its own
    # (asked for by the user on 2026-11-20); None: not kept (other sections, older presets).
    columns: tuple | None = None
    # A text section's own font (asked for by the user on 2026-11-20): a family from
    # customization/fonts or the system's, '' for the system font; None: the global one
    # (Settings.font_family). Kept with its place, so presets and layout files keep it.
    family: str | None = None
    # Its HUD style (turbohud.core.styles, asked for by the user on 2026-12-06): a style's name, None
    # for the global one (Settings.hud_style). Kept with its place, as its font.
    style: str | None = None
    # Pixels of height added by hand to a box fitted to a race's rows (the Standings, Nearby cars, Vehicle
    # status), over what its rows need: each fit to the rows keeps them (reported by the user on 2026-12-09:
    # a preset brought back the rows' height, not theirs).
    extra_height: int = 0
    # Its own tint strength, 0 to 100 (asked for by the user on 2026-12-09: the tint's strength for each
    # section); None: the one on the Look page (Settings.tint_strength). Its tint and its style's panel.
    tint_strength: int | None = None
    # Pixels of width added by hand at its left or right edge, over what its content needs, its content in the
    # middle (asked for by the user on 2026-12-09): each fit of its box keeps them.
    extra_width: int = 0
    # Its box's width and height set by hand (an edge drag, or W and H typed; 0: none): every fit of its box to
    # what it shows keeps them, never smaller than its content (asked for by the user on 2026-12-10, for every
    # section: Vehicle status went back to its rows' height on loading a preset). hud.Section.set_width, set_height.
    set_width: int = 0
    set_height: int = 0
    # Vehicle status's parts shown (STATUS_PARTS), kept with its place so each preset has its own, as the
    # Standings' columns (asked for by the user on 2026-12-10: Fuel taken off in the Race preset went from the
    # Spectating one too); None: not kept (other sections, older presets).
    parts: tuple | None = None
    # Its border, the line round its panel (asked for by the user on 2026-12-12: some look ugly): True or False its
    # own, None the Look page's (Settings.borders). Only a HUD style with a border draws one (Cockpit).
    border: bool | None = None
    # Its own colours in the Turbo style (asked for by the user on 2026-12-19): a set's key or the player's own two
    # (rev_colours.section_colours_value); None: the style's. Speed and pedals has Settings.rev_palette instead.
    colours: str | tuple | None = None
    picture: Picture | None = None  # what one of the player's images shows (core.pictures); None: no file
    crosshair: Crosshair | None = (
        None  # the Crosshair's look (core.crosshair); None: as at first, and any other section
    )


FAMILY_MOST = 100  # the most letters a font family's name has in the settings file


def font_family_value(value):
    """A font family from a file: a name ('' the system font), or None where there is none."""
    if not isinstance(value, str):
        return None
    return value.strip()[:FAMILY_MOST]


# The clan tags that name a car class, for a multi-class race: turbohud.core.class_registry.
# The settings file can have its own list (`class_tags`); it is saved only when it differs.
# Before the categories (2026-11-12) every settings file was saved with this list: such a file
# reads as the registry's.
OLD_CLASS_TAGS = (
    'LMP', 'LMP1', 'LMP2', 'LMP3', 'LMH', 'LMDH', 'HYPER', 'GTP', 'DPI',
    'GT1', 'GT2', 'GT3', 'GT4', 'GTE', 'GTLM', 'GTD', 'GTC', 'GTS', 'TCR', 'CUP',
    'F1', 'F2', 'F3', 'F4', 'PRO', 'AM', 'PROAM', 'SILV',
)  # fmt: skip


# The lap times' columns one can turn off (asked for by the user on 2026-11-12): the flag, the
# lap number, the tire compound, the best lap and the current lap; since 2026-11-15 also the gap
# to the leader, the class (the tag column in a multi-class race) and the overall place: every
# column but the place and the name. The settings file keeps those shown, in this order, and
# those it knew of (`lap_columns_known`), so a column added later shows until it is turned off.
# Since 2026-12-08 also each car's fuel, a bar beside its tire ring (asked for by the user), which starts off
# (OFF_AT_FIRST): the columns shown at first are LAP_COLUMNS_AT_FIRST.
# Since 2026-12-12 the points of a session (asked for by the user): shown only in a session of several events.
# Since 2026-12-30 the places won or lost since the grid (core.gridplaces), off at first too: it makes the box wider.
# Since 2026-12-31 each driver's sectors while hotlapping (core.hotlapsectors), off at first for the same reason.
# Since 2026-12-31 the place in the session if the event ended now (core.session.session_places), off at first too.
SESSION_PLACE = 'session_place'
LAP_COLUMNS = (
    'flag',
    'moved',
    'sectors',
    'lap',
    'tyre',
    'fuel',
    'gap',
    'best',
    'current',
    'class',
    'overall',
    'points',
    EVENT,
    SESSION_PLACE,
)
OFF_AT_FIRST = (
    'fuel',
    'moved',
    'sectors',
    EVENT,
    SESSION_PLACE,
)  # the event's: the Arena standings' alone (arena_columns)
LAP_COLUMNS_AT_FIRST = tuple(column for column in LAP_COLUMNS if column not in OFF_AT_FIRST)
FIRST_LAP_COLUMNS = ('flag', 'lap', 'tyre', 'best', 'current')  # a file without `lap_columns_known`
# The Standings' narrow view (asked for by the user on 2026-12-04): a second set of columns, switched
# to and back by a key (Ctrl+Shift+S) or the settings window, as TSU's own Tab shows a longer list.
# The place and the name always show; by default the gap besides.
NARROW_COLUMNS = ('gap',)
# An arena event is not run by laps: the Arena standings have neither these columns nor the Leader row, and no lap in
# their heading (the user, 2026-12-23).
LAPS_ONLY = ('moved', 'sectors', 'lap', 'gap', 'best', 'current')
# In their place the event's own columns (core.eventcolumns; the user, 2026-12-31), on wherever one of these was: a list set
# to show only names stays so.
EVENT_FOR = ('gap', 'best', 'current')


def _lap_columns(value, known=None):
    """The lap times' columns shown, from the settings file: all where there is no list; a column
    the file did not know of yet shows, but for one that starts off (OFF_AT_FIRST)."""
    if not isinstance(value, list):
        return LAP_COLUMNS_AT_FIRST
    known = known if isinstance(known, list) else FIRST_LAP_COLUMNS
    return tuple(
        column
        for column in LAP_COLUMNS
        if column in value or (column not in known and column not in OFF_AT_FIRST)
    )


RACE_STANDINGS, ARENA_STANDINGS = 'laptimes', 'arenatimes'
STANDINGS = (RACE_STANDINGS, ARENA_STANDINGS)  # the Standings of races and those of arena events (sections)


@dataclass(frozen=True)
class StandingsOptions:
    """The options of the Arena standings, apart from the Standings' own (asked for by the user on 2026-12-23: setting up one
    does not change the other), which are the fields of the same names in Settings."""

    classes: bool = True
    clan_tags: bool = True
    team_tags: bool = True
    tyre_wear: bool = False
    standings_arrows: bool = True
    leader_row: bool = True
    best_gap: bool = False
    driver_codes: bool = False
    lap_columns: tuple = LAP_COLUMNS_AT_FIRST
    narrow_columns: tuple = NARROW_COLUMNS
    standings_narrow: bool = False


def arena_columns(columns):
    """`columns` for an arena event: without those that mean something only in a race (LAPS_ONLY), with the event's own
    where they had a lap's numbers (EVENT_FOR)."""
    kept = tuple(column for column in columns if column not in LAPS_ONLY)
    return (*kept, EVENT) if EVENT not in kept and set(columns) & set(EVENT_FOR) else kept


def standings_options(settings, name):
    """The StandingsOptions of the section `name` (STANDINGS)."""
    if name == ARENA_STANDINGS:
        options = settings.arena_standings
        return replace(
            options,
            leader_row=False,
            best_gap=False,
            lap_columns=arena_columns(options.lap_columns),
            narrow_columns=arena_columns(options.narrow_columns),
        )
    return StandingsOptions(
        **{field.name: getattr(settings, field.name) for field in fields(StandingsOptions)}
    )


def with_standings_options(settings, name, **changes):
    """`settings` with the options `changes` of the section `name` (STANDINGS), the other's as they are."""
    if name == ARENA_STANDINGS:
        return replace(settings, arena_standings=replace(settings.arena_standings, **changes))
    return replace(settings, **changes)


def with_arena_standings(places):
    """`places` {name: SectionPlace} of a layout from before the Arena standings came (2026-12-23), when the Standings
    showed in arena events too: they start where those are, as they are, but in no group (moved, it would move both).
    Without the columns an arena event has no use for (LAPS_ONLY). The Arena watched driver (2026-12-24) the same."""
    if 'watched' in places and 'arenawatched' not in places:
        places = {**places, 'arenawatched': replace(places['watched'], group='')}
    if RACE_STANDINGS in places and ARENA_STANDINGS not in places:
        places = {**places, ARENA_STANDINGS: replace(places[RACE_STANDINGS], group='')}
    arena = places.get(ARENA_STANDINGS)
    if arena is not None and arena.columns is not None:
        places = {**places, ARENA_STANDINGS: replace(arena, columns=arena_columns(arena.columns))}
    return places


def standings_columns(options):
    """The Standings' columns showing now (StandingsOptions, or Settings): the narrow view's, with only the first of an
    arena event's columns, or the usual ones."""
    if options.standings_narrow:
        return tuple(EVENT_FIRST if column == EVENT else column for column in options.narrow_columns)
    return options.lap_columns


def _names(value):
    """Section names from a saved list (colour_blind_sections), without anything else, each once."""
    if not isinstance(value, list):
        return ()
    return tuple(dict.fromkeys(name for name in value if isinstance(name, str) and name))


def _class_tags(value):
    """The class tags from the settings file, or CLASS_TAGS where there are none."""
    if not isinstance(value, list):
        return CLASS_TAGS
    tags = tuple(dict.fromkeys(class_tag(tag) for tag in value if 0 < len(class_tag(tag)) <= MAX_CLASS_TAG))
    if not tags or tags == OLD_CLASS_TAGS:
        return CLASS_TAGS
    return tags


def group_tint_default(platform=None):
    """One tint for each group before the player chose: on (the Mac, since 2026-11-15), but off on
    Windows, where it is a window of its own behind each group, until the user has seen it over TSU
    (asked for by the user on 2026-11-16, so no player gets it untried)."""
    return (sys.platform if platform is None else platform) != 'win32'


def hide_behind_default(platform=None):
    """Hide the HUD while TSU is not in front, before the player chose: on (asked for by the user on
    2026-12-06), but off on the Mac until it is seen telling TSU in CrossOver from other apps there, so
    no player there loses the HUD over the game to a wrong guess."""
    return (sys.platform if platform is None else platform) != 'darwin'


@dataclass(frozen=True)
class Settings:
    placement: tuple = DEFAULT_PLACEMENT  # the whole HUD before it had sections; new sections start here
    theme: Theme = field(default_factory=Theme)
    sections: dict = field(default_factory=dict)  # section name -> SectionPlace
    speed_unit: str = 'kmh'  # 'kmh' or 'mph'
    backdrop: bool = False  # every section with a tint has it on (see SectionPlace.tint)
    borders: bool = (
        False  # the line round each section's panel, where its style has one (SectionPlace.border);
    )
    # off at first: players found it unneeded (reported by the user on 2026-12-12)
    # One tint behind each group's tinted sections, the room between them too, while locked: on the Mac's
    # one window (asked for by the user on 2026-11-15) and, since 2026-11-16, a window behind each group on
    # Windows. Its default by system: group_tint_default.
    group_tint: bool = field(default_factory=group_tint_default)
    grid: bool = (
        True  # move mode's grid on the main screen (a switch since 2026-11-16, asked for by the user)
    )
    map_others: bool = False  # the track map also shows the other cars, as faint grey dots
    # The compass's needle and N in a blue told apart with colour blindness, not red (asked for by the
    # user on 2026-11-20).
    compass_colourblind: bool = False
    # Colour-blind colours (asked for by the user on 2026-11-21): 'off', 'all' sections or those 'chosen'
    # (colour_blind_sections); never the blue and yellow flags (hud.colour_blind_for).
    colour_blind: str = 'off'
    colour_blind_sections: tuple = ()
    # The car sections' bars in TSU's own colours (asked for by the user on 2026-11-21: hud.LEGACY_BARS).
    legacy_colours: bool = False
    # The compass's north from the track's sun (TSU's sun sets in the west), not up on the track map
    # (asked for by the user on 2026-11-20; on by default).
    compass_sun: bool = True
    # Nearby cars shows only the leader, the car ahead, you and the car behind (asked for by players
    # on 2026-11-15, on by default); off: the 3 cars ahead and the 3 behind.
    nearby_short: bool = True
    points_all: bool = False  # Session points shows every driver, not only those next to you
    radar_cone: bool = True  # the proximity radar shows the slipstream behind cars ahead
    # The Cockpit radar's face: dark, lines across at the car's nose and tail, bands to cars beside (the user,
    # 2026-12-11: off, the plain radar of the other styles).
    radar_lines: bool = True
    radar_cockpit_only: bool = True  # the proximity radar only while the camera sits at the driver
    sector_bars: bool = True  # the sector bars below the last and best lap
    # The Watched driver banner names a driver as soon as the camera follows it, with no fade in (asked
    # for by a player on 2026-12-06); off: after the camera stayed a second on it, fading in.
    watched_at_once: bool = False
    arena_watched_at_once: bool = False  # the Arena watched driver's own, as arena_watched_stays (2026-12-24)
    # The Race leader banner tells the final lap too, as it begins (asked for by the user on 2026-12-15).
    final_lap: bool = True
    # The Watched driver banner stays for as long as the camera follows that driver (asked for by the user on
    # 2026-12-06, for streams without the Standings); off: a few seconds, as the other banners.
    watched_stays: bool = True
    arena_watched_stays: bool = True
    # Vehicle status in the Cockpit style: its gauges one under another in their panel (asked for by the user
    # on 2026-12-06); off: side by side.
    gauges_stacked: bool = False
    # What Vehicle status shows, of STATUS_PARTS, in their order (asked for by the user on 2026-12-09): each one the
    # race has; at least one.
    car_status_parts: tuple = ('health', 'tires', 'fuel', 'fuelfinish')

    # The Clock as a round face with hands (asked for by the user on 2026-12-09, Analogue on its card); off: digits.
    analogue_clock: bool = False
    # Speed and pedals in the Turbo style (the user, 2026-12-19): a key of core.speedometers.SPEEDOMETERS.
    speedometer: str = DEFAULT_SPEEDOMETER
    # The colours the Turbo style's speedometer is lit in with the revs (the user, 2026-12-17): a set's key
    # (core.rev_colours), or 'own' for the three of rev_own.
    rev_palette: str = DEFAULT_REV_PALETTE
    rev_own: tuple = DEFAULT_REV_COLOURS
    ball_arrow: bool = True  # in Soccer an arrow at the picture's edge to a ball out of it (core.ballarrow)
    pitch_see_through: bool = True  # in Soccer the sections fade while a car or the ball is under them
    pitch_look: str = DEFAULT_LOOK  # the Pitch map's look (core.pitch.LOOKS)
    delta_against: str = DELTA_SESSION  # the lap the delta compares with (core.savedlaps.AGAINST)
    rockets_look: str = DEFAULT_ROCKETS_LOOK  # the Rockets panel's look (core.rockets.LOOKS)
    rockets_said: bool = (
        True  # what boosters and missiles an event has, said as it begins (core.rockets.RocketsNews)
    )
    race_summary: bool = True  # how the player's race went, said as they finish (core.summary)
    pit_layout: str = DEFAULT_PIT_LAYOUT  # the Pit stop's in the Turbo style (core.pitstops.PIT_LAYOUTS)
    yellow_flags: bool = True  # the yellow flag section and the yellow rings on the track map
    # A blue frame on the yellow box while both flags are out in one spot (core.flagstack); off since 2026-12-15.
    blue_frame: bool = False
    # TurboHUD quits once TSU has quit (asked for by drivers, 2026-11-28); off: it keeps running.
    quit_with_tsu: bool = False
    # TurboHUD asks Steam to start TSU when it starts, and quits when TSU has quit (core.start_game;
    # asked for by the user on 2026-12-06). Off by default; the installer's box is ticked.
    start_tsu: bool = False
    # TurboHUD presses Space once an event to hide TSU's own HUD, where the system lets it (core.native_hud;
    # asked for by the user on 2026-12-06). On by default: TurboHUD shows the same; Space shows it again.
    hide_tsu_hud: bool = True
    # While spectating, TurboHUD turns TSU's camera to the battles with TSU's keys for the next and previous car
    # (core.director, asked for by the user on 2026-12-06); off at first.
    auto_director: bool = False
    # While watching, a click on a driver in the Standings turns the camera to them (chosen by the user on 2026-12-30).
    click_to_watch: bool = True
    # Whether TurboHUD may press any of TSU's camera keys at all, its Auto director's too (the user, 2026-12-30: one switch).
    camera_control: bool = True
    # TSU's camera key pressed once as the player begins to spectate, and as a recording begins (core.watch_camera.
    # CAMERA_KEYS, asked for by the user on 2026-12-19); NO_CAMERA for none. Never in a preset or a layout file.
    spectating_camera: str = DEFAULT_CAMERA
    recording_camera: str = DEFAULT_CAMERA
    soccer_camera: str = (
        SOCCER_CAMERA  # in a Soccer match, spectated or in a recording, in place of those two
    )
    # The controller rumbles on curbs and terrain (core.rumble, asked for by the user on 2026-12-20), and how strongly,
    # in percent. Off by default. Never in a preset or a layout file.
    rumble: bool = False
    rumble_strength: int = STRENGTH_DEFAULT
    rumble_contact: bool = (
        True  # and a hit when your car touches another (core.rumble.Contacts; Windows and the Mac)
    )
    rumble_soccer: bool = (
        True  # and a goal, your touches of the ball and the last seconds (core.rumble.SoccerFeel)
    )
    # Names above the cars (core.carnames, asked for by the user on 2026-12-20). Off by default. Never in a preset or a
    # layout file.
    car_names: bool = False
    car_name_codes: bool = (
        False  # their three-letter codes, as the Standings' (asked for by the user on 2026-12-21)
    )
    # Short hints over the game (core.hints, asked for by the user on 2026-12-15), and those no longer needed.
    hints: bool = True
    hints_known: tuple = ()
    layout_name: bool = (
        True  # a layout's name for a moment as it loads during an event (the user, 2026-12-23)
    )
    # The HUD draws nothing while another program than TSU or TurboHUD is in front, as after Alt+Tab
    # (asked for by the user on 2026-12-06; core.front). Its default by system: hide_behind_default.
    hide_behind: bool = field(default_factory=hide_behind_default)
    # The built app offers to install itself when started from elsewhere than its install folder (asked
    # for by the user on 2026-12-05); off once the player ticks Don't ask again (core.install).
    ask_install: bool = True
    # A message from the tray icon at each start that TurboHUD runs (asked for by the user on 2026-12-05:
    # it opens no window, so a start looked like nothing happened).
    start_message: bool = True
    gear: bool = True  # the Gear section: the engine sound's gear and revs (read only while on and shown)
    steering: bool = False  # a steering bar below the speed (read only while on and the speed is shown)
    clan_tags: bool = True  # the lap times show each driver's clan tag, outside a multi-class race
    # Drivers who share a clan tag in their team's colour, in a race of one class (asked for by the user on 2026-12-12)
    team_tags: bool = True
    # The compound rings in the Standings lit only as far round as each car has tires left (asked for by a
    # player on 2026-12-06); off at first.
    tyre_wear: bool = False
    # And in Nearby cars, on its own (the user, 2026-12-15: one option for both before, which its first value follows).
    nearby_tyre_wear: bool = False
    # A driver's position number in the Standings turns over to a green arrow up or a red arrow down when
    # their place changes, and back (asked for by a player on 2026-12-07, core.arrows); on at first.
    standings_arrows: bool = True
    leader_row: bool = (
        True  # the Standings' Leader row, your own gap to the leader (an option: the user, 2026-12-21)
    )
    best_gap: bool = False  # their Best column: the gap to the fastest lap (an option: the user, 2026-12-31)
    # The Standings name each driver by a three-letter code, F1's way (asked for by the user on 2026-12-10, as their
    # report TurboMetrics does: core.codes); off at first.
    driver_codes: bool = False
    nearby_codes: bool = False  # and Nearby cars, the same codes (asked for by the user on 2026-12-10)
    # Nearby cars: each car's fuel left, the Standings' Fuel column's bar (asked for by the user on 2026-12-15).
    nearby_fuel: bool = False
    classes: bool = True  # the lap times grouped by class, from the drivers' clan tags (see class_tags)
    class_tags: tuple = CLASS_TAGS  # the clan tags that name a class (upper case, without brackets)
    lap_columns: tuple = LAP_COLUMNS_AT_FIRST  # the lap times' columns shown (see LAP_COLUMNS)
    narrow_columns: tuple = NARROW_COLUMNS  # the Standings' columns in its narrow view
    standings_narrow: bool = False  # the Standings in its narrow view (standings_columns)
    arena_standings: StandingsOptions = StandingsOptions()  # the Arena standings' own of these
    narrow_button: str = ''  # the controller button that switches it ('steam:L4'), '' for none
    # The names above the cars switched by a key of the player's choice (asked for by the user on 2026-12-21): a keyboard
    # key ('vk:78:N', Windows) and a controller button, '' for none.
    names_key: str = ''
    names_button: str = ''
    layout_version: int = 1  # how to read the section sizes: LAYOUT_VERSION is the latest
    presets: dict = field(default_factory=dict)  # number -> a kept `sections`
    preset_names: dict = field(default_factory=dict)  # number -> the player's name for it; none: unnamed
    # Number -> the global font (font_family) the preset was saved with, loaded with it (asked for by
    # the user on 2026-11-20); none: a preset saved before, which leaves the font as it is.
    preset_fonts: dict = field(default_factory=dict)
    # Number -> the global HUD style (hud_style) the preset was saved with, loaded with it (asked for by
    # the user on 2026-12-08); none: a preset saved before, which leaves the style as it is.
    preset_styles: dict = field(default_factory=dict)
    # The HUD styles' colours (asked for by the user on 2026-12-10): a style's name -> (accent, panel), each
    # '#rrggbb' or '' for the style's own; a palette (styles.PALETTES) or the player's own mix. Kept in presets
    # (preset_colours: number -> the same, loaded with it) and layout files.
    style_colours: dict = field(default_factory=dict)
    preset_colours: dict = field(default_factory=dict)
    # Each global HUD style's own layout (asked for by the user on 2026-12-09: Broadcast's places, sized for its
    # slabs, were Classic's too): a style's name -> a kept `sections`, as it was when the player last left that
    # style. The style in use has its layout in `sections`; none kept for a style: it takes the one in
    # use (style_switch). The one for arena events is kept apart, as the style's name with ARENA_LAYOUT
    # (style_layout_key; reported by the user on 2026-12-26: Turbo chosen in a race brought their Soccer layout).
    style_layouts: dict = field(default_factory=dict)
    # Event mode (a key of EVENT_MODES, or one with WATCHING for watching it) -> the preset loaded as such an event
    # begins; none: its group's, or off (auto_preset_key).
    auto_presets: dict = field(default_factory=dict)
    # Key (one of PRESET_KEYS) -> the preset Ctrl+Shift with it loads (the player's choice since 2026-12-23).
    preset_keys: dict = field(default_factory=dict)
    # Preset -> TSU's camera key (core.watch_camera) pressed while watching with it (the user, 2026-12-24); none: the usual ones.
    preset_cameras: dict = field(default_factory=dict)
    # Preset -> the pairs of sections (names in order) the player put on each other in the Simple menu: it parts all others
    # (the user, 2026-12-28).
    simple_overlaps: dict = field(default_factory=dict)
    # The presets two controller buttons step through, back and on (asked for by the user on 2026-12-23, as TSU's
    # shoulder buttons do its "reachable" cameras), and those buttons ('steam:L4'), '' for none. A deleted preset's
    # number stays here until it is given again, so Undo brings its tick back.
    reachable: tuple = ()
    # The presets as the Layouts page lists them and those buttons step (in_order; asked for by the user on 2026-12-24).
    preset_order: tuple = ()
    layout_back_button: str = ''
    layout_next_button: str = ''
    blue_seconds: float = 2.0  # how far behind a car about to lap the player shows the blue flag
    radar_seconds: float = 0.5  # how far ahead or behind a car shows the proximity radar
    # How often a race is read and its sections updated (READS_PER_SECOND); 10 by default since
    # 2026-11-15 (asked for by the user): smooth enough, and half the work for the game.
    reads_per_second: int = 10
    font_size: int = DEFAULT_FONT  # the global text size in pixels, for text sections without their own
    # The HUD's font: a family from customization/fonts (core.fonts), '' for the system's.
    font_family: str = ''
    # The HUD style of every section without its own (turbohud.core.styles): Classic, TurboHUD's own
    # look, by default.
    hud_style: str = CLASSIC
    # How strong the tint behind the sections and the styles' panels is, 0 clear to 100 solid; TINT_DEFAULT
    # as made (asked for by the user on 2026-12-06; core.styles.tinted).
    tint_strength: int = TINT_DEFAULT
    # The colour theme of TurboHUD's window (turbohud.core.menu_themes; asked for by the user on 2026-12-08,
    # kept for the next start).
    menu_theme: str = DEFAULT_MENU_THEME
    # Move mode's window as the Simple menu (overlay.simple_menu): on at a first start (app.start_layout), off for whoever had
    # settings before it (the user, 2026-12-27).
    simple_menu: bool = False
    # The setup's questions still to ask, as move mode opens: from a first start until answered or skipped (core.setup).
    setup_due: bool = False
    tour: int = 0  # the tutorial's step (core.setup: NO_TOUR to DONE)
    news_seen: str = ''  # the key of the last What's new that was read (core.news)
    # The size its corner grip was last dragged to (width, height), kept for the next start (asked for by the user
    # on 2026-12-09); None: its own size.
    panel_size: tuple | None = None
    # Where it was last dragged to (x, y), kept for the next start (asked for by the user on 2026-12-09: on one
    # screen it can be in the way); None: placed by TurboHUD (hud.panel_place).
    panel_place: tuple | None = None
    # The digest of the layout file from customization/display_presets last taken at a start: a file is
    # taken once each time it is new or has changed (turbohud.core.presets.custom_for).
    applied_preset: str = ''


def settings_dir(platform=sys.platform, environ=None, home=None):
    """The folder for TurboHUD's settings and log on this system."""
    environ = os.environ if environ is None else environ
    home = Path.home() if home is None else Path(home)
    if platform == 'win32':
        base = environ.get('APPDATA')
        return (Path(base) if base else home / 'AppData' / 'Roaming') / APP_NAME
    if platform == 'darwin':
        return home / 'Library' / 'Application Support' / APP_NAME
    base = environ.get('XDG_CONFIG_HOME')
    return (Path(base) if base else home / '.config') / APP_NAME


def clamped_size(width, height):
    return max(width, MIN_WIDTH), max(height, MIN_HEIGHT)


def fit_on_screens(placement, screens):
    """The placement, moved to the default spot on the largest screen if no part of its
    top edge is on any screen (for example after a monitor was unplugged). `screens` are
    (x, y, width, height) boxes; with none known, the placement is kept."""
    x, y, width, height = placement
    for sx, sy, sw, sh in screens:
        if sy <= y < sy + sh and x < sx + sw and x + width > sx:
            return placement
    if not screens:
        return placement
    sx, sy = max(screens, key=lambda s: s[2] * s[3])[:2]
    return (sx + DEFAULT_PLACEMENT[0], sy + DEFAULT_PLACEMENT[1], width, height)


def kept_on_screen(box, screens):
    """`box` (x, y, width, height) moved, as little as it takes, to lie wholly on the screen that holds the
    most of it (the one nearest it where none does): a section dragged past a screen's bottom edge was left
    partly off it (reported by the user on 2026-12-09). Larger than the screen: its top left corner on it.
    `screens` are (x, y, width, height); with none known, `box` as it is."""
    if not screens:
        return box
    x, y, width, height = box

    def overlap(screen):
        sx, sy, sw, sh = screen
        return max(0, min(x + width, sx + sw) - max(x, sx)) * max(0, min(y + height, sy + sh) - max(y, sy))

    def distance(screen):
        sx, sy, sw, sh = screen
        cx, cy = x + width / 2, y + height / 2
        return max(sx - cx, 0, cx - sx - sw) ** 2 + max(sy - cy, 0, cy - sy - sh) ** 2

    sx, sy, sw, sh = max(screens, key=lambda screen: (overlap(screen), -distance(screen)))
    return (max(sx, min(x, sx + sw - width)), max(sy, min(y, sy + sh - height)), width, height)


def preset_places(preset, names, screens):
    """{name: SectionPlace} to load from `preset`, for the sections in `names`: each on a
    screen (see fit_on_screens). A section the preset does not have stays out of it. The Standings
    of a preset saved before presets kept its columns gets TurboHUD's default ones (LAP_COLUMNS_AT_FIRST),
    not the columns another preset left (reported by the user on 2026-11-20); Vehicle status of one saved before
    presets kept its parts, every part (STATUS_PARTS)."""
    places = {}
    for name in names:
        place = preset.get(name)
        if place is not None:
            box = (place.x, place.y, place.width, place.height)
            x, y, width, height = fit_on_screens(box, screens)
            places[name] = replace(place, x=x, y=y, width=width, height=height)
            if name in STANDINGS and place.columns is None:
                first = LAP_COLUMNS_AT_FIRST
                places[name] = replace(
                    places[name], columns=arena_columns(first) if name == ARENA_STANDINGS else first
                )
            if name == 'carstatus' and place.parts is None:
                places[name] = replace(places[name], parts=STATUS_PARTS)  # every part: not another preset's
    return places


PRESET_MATCH_PIXELS = 2  # how far a section may be off a preset's place and still count as there


def _same_place(a, b):
    """Whether two SectionPlaces are the same, the box within PRESET_MATCH_PIXELS (a desktop may
    report a moved window a pixel off)."""
    boxes = ((a.x, b.x), (a.y, b.y), (a.width, b.width), (a.height, b.height))
    if any(abs(one - other) > PRESET_MATCH_PIXELS for one, other in boxes):
        return False
    if b.columns is None:
        b = replace(b, columns=a.columns)  # a preset kept without its columns: any count
    if b.parts is None:
        b = replace(b, parts=a.parts)  # nor Vehicle status's parts
    return replace(a, x=b.x, y=b.y, width=b.width, height=b.height) == b


def _unchanged(now, place, own_sizes):
    """Whether a section is as its preset's `place` has it, or so but for one of TurboHUD's `own_sizes`."""
    return _same_place(now, place) or any(
        _same_place(now, replace(place, width=width, height=height)) for width, height in own_sizes
    )


def current_preset(
    sections,
    presets,
    screens,
    last=None,
    fonts=None,
    family='',
    styles=None,
    style=None,
    colours=None,
    style_colours=None,
    own_sizes=None,
):
    """(number, changed): the preset the layout `sections` {name: SectionPlace} is in now (asked
    for by the user on 2026-11-19: which preset move mode shows), or None. A preset whose every
    section is where `sections` has it, as loading it would put them (preset_places), counts, `last`
    (the preset loaded or saved last) first; else `last`, changed since, where it is still kept.
    A preset that keeps a global font (`fonts` {number: family}) counts only with `family`, the
    global font now; one that keeps a global HUD style (`styles` {number: style}) only with `style`, and one that keeps the
    styles' colours (`colours` {number: them}) only with `style_colours`. A section a preset was saved without, being older
    than it, counts as off, as loading it leaves it (off_where_left_out; reported by the user on 2026-12-23: Flag alerts
    turned on and moved in such a layout was no change). `own_sizes` {name: {(width, height)}}: the sizes TurboHUD gave
    sections by itself since `last` was loaded, fitting them to their text or to a race's rows: no change of the player's."""
    fonts = fonts or {}
    styles = styles or {}
    colours = colours or {}
    order = ([last] if last in presets else []) + [number for number in sorted(presets) if number != last]
    for number in order:
        if fonts.get(number, family) != family or styles.get(number, style) != style:
            continue
        if number in colours and colours[number] != (style_colours or {}):
            continue
        places = off_where_left_out(preset_places(presets[number], sections, screens), sections)
        sizes = own_sizes if own_sizes and number == last else {}
        if places and all(
            _unchanged(sections[name], place, sizes.get(name, ())) for name, place in places.items()
        ):
            return number, False
    if last in presets:
        return last, True
    return None


def preset_shown(current, names):
    """How move mode's panel names the preset in use (current_preset): "Layout: Race", with
    "(changed)" after it where the layout has moved on, or "Layout: none"."""
    if current is None:
        return 'Layout: none'
    number, changed = current
    text = f'Layout: {preset_label(number, names)}'
    return f'{text} (changed)' if changed else text


def without_preset(settings, number):
    """The settings with preset `number` deleted, all of it (asked for by the user on 2026-12-11): its layout, font,
    HUD style and colours, its name, its key, and every Load by itself choice of it, set to off. Kept before, the name
    stayed in its box and the choice stayed on, loading nothing, until a layout saved there later loaded by itself
    under the old name."""

    def other(kept):
        return {key: value for key, value in kept.items() if key != number}

    return replace(
        settings,
        presets=other(settings.presets),
        preset_fonts=other(settings.preset_fonts),
        preset_styles=other(settings.preset_styles),
        preset_colours=other(settings.preset_colours),
        preset_names=other(settings.preset_names),
        preset_cameras=other(settings.preset_cameras),
        simple_overlaps=other(settings.simple_overlaps),
        auto_presets={mode: chosen for mode, chosen in settings.auto_presets.items() if chosen != number},
        preset_keys={key: chosen for key, chosen in settings.preset_keys.items() if chosen != number},
    )


START_MODE = 'race'  # the kind of event whose preset is also the layout TurboHUD starts with


def start_preset(settings):
    """The preset TurboHUD puts the sections in as it starts, or None: the one chosen for a race
    (Layouts > Load by itself), where it is saved (asked for by the user on 2026-11-19: the Race
    preset is the default one). None keeps the layout as it was at the last quit."""
    number = settings.auto_presets.get(START_MODE)
    return number if number in settings.presets else None


def _color(value, default):
    return value if isinstance(value, str) and _COLOR.fullmatch(value) else default


def _rev_own(value):
    """The player's own three rev colours from a file, '#rrggbb' each; one it cannot use is the Turbo set's."""
    given = value if isinstance(value, list) and len(value) == 3 else DEFAULT_REV_COLOURS
    return tuple(_color(one, usual)[:7] for one, usual in zip(given, DEFAULT_REV_COLOURS))


def _theme(data):
    theme = Theme()
    if not isinstance(data, dict):
        return theme
    scale = data.get('scale')
    if isinstance(scale, (int, float)) and not isinstance(scale, bool):
        theme = replace(theme, scale=min(max(float(scale), MIN_SCALE), MAX_SCALE))
    return replace(
        theme,
        text_color=_color(data.get('text_color'), theme.text_color),
        accent_color=_color(data.get('accent_color'), theme.accent_color),
        outline_color=_color(data.get('outline_color'), theme.outline_color),
    )


def _placement(data):
    try:
        x, y, width, height = (int(data[key]) for key in ('x', 'y', 'width', 'height'))
    except (KeyError, TypeError, ValueError):
        return DEFAULT_PLACEMENT
    return (x, y, *clamped_size(width, height))


def _sections(data, tint=False):
    """{name: SectionPlace} from the file; a broken entry is left out (it then starts
    at its default place). `tint` is for a file from before each section had its own."""
    places = {}
    if not isinstance(data, dict):
        return places
    for name, entry in data.items():
        if not isinstance(entry, dict):
            continue
        try:
            x, y, width, height = (int(entry[key]) for key in ('x', 'y', 'width', 'height'))
        except (KeyError, TypeError, ValueError):
            continue
        if width < MIN_SECTION_SIZE or height < MIN_SECTION_SIZE:
            continue
        group = entry.get('group', '')
        group = group if group in GROUPS else ''
        places[str(name)] = SectionPlace(
            x,
            y,
            width,
            height,
            entry.get('visible', True) is not False,
            group,
            entry.get('text_centred') is True,
            entry.get('tint', tint) is True,
            _font(entry.get('font')),
            _spacing(entry.get('spacing')),
            _columns(entry.get('columns')),
            font_family_value(entry.get('family')),
            style_value(entry.get('style')),
            _extra_height(entry.get('extra_height')),
            own_tint_value(entry.get('tint_strength')),
            extra_width=_extra_height(entry.get('extra_width')),
            set_width=_extra_height(entry.get('set_width')),
            set_height=_extra_height(entry.get('set_height')),
            parts=_place_parts(entry.get('parts')),
            border=entry.get('border') if isinstance(entry.get('border'), bool) else None,
            colours=section_colours_value(entry.get('colours')),
            crosshair=crosshair_value(entry.get('crosshair')),
            picture=picture_value(entry.get('picture')),
        )
    return with_arena_standings(places)


EXTRA_HEIGHT_MOST = 4000  # the most height added by hand a section keeps, in pixels


def _extra_height(value):
    """Height added by hand from the file (SectionPlace.extra_height), from 0 to EXTRA_HEIGHT_MOST."""
    if not isinstance(value, int) or isinstance(value, bool):
        return 0
    return min(max(value, 0), EXTRA_HEIGHT_MOST)


def _button(value):
    """A controller button from the file, as its reader names it (turbohud.tsu.controller); '' for anything else."""
    return (
        value if isinstance(value, str) and re.fullmatch(r'(steam|xbox|js|pad):[\w -]{1,20}', value) else ''
    )


def _key(value):
    """A keyboard key from the file ('vk:78:N': Windows' virtual-key code and its name); '' for anything else."""
    return value if isinstance(value, str) and re.fullmatch(r'vk:\d{1,3}:[^\n]{0,20}', value) else ''


def _camera_key(value, usual=DEFAULT_CAMERA):
    """A camera key from the file (core.watch_camera.CAMERA_KEYS) or NO_CAMERA; `usual` for anything else."""
    return value if isinstance(value, str) and value in (*CAMERA_KEYS, NO_CAMERA) else usual


def _hints_known(value):
    """The hints no longer needed, from the file (core.hints.HINTS)."""
    return tuple(name for name in HINTS if name in value) if isinstance(value, list) else ()


def _narrow_columns(value):
    """The narrow view's columns from the file: NARROW_COLUMNS where there is no list."""
    columns = _columns(value)
    return NARROW_COLUMNS if columns is None else columns


def _standings_options(data):
    """StandingsOptions from the file: the settings themselves (the Standings'), or its `arena_standings`."""
    return StandingsOptions(
        classes=data.get('classes') is not False,
        clan_tags=data.get('clan_tags') is not False,
        team_tags=data.get('team_tags') is not False,
        tyre_wear=data.get('tyre_wear') is True,
        standings_arrows=data.get('standings_arrows') is not False,
        leader_row=data.get('leader_row') is not False,
        best_gap=data.get('best_gap') is True,
        driver_codes=data.get('driver_codes') is True,
        lap_columns=_lap_columns(data.get('lap_columns'), data.get('lap_columns_known')),
        narrow_columns=_narrow_columns(data.get('narrow_columns')),
        standings_narrow=data.get('standings_narrow') is True,
    )


def _standings_data(options):
    """StandingsOptions for the file."""
    return {
        **{field.name: getattr(options, field.name) for field in fields(StandingsOptions)},
        'lap_columns': list(options.lap_columns),
        'lap_columns_known': list(LAP_COLUMNS),
        'narrow_columns': list(options.narrow_columns),
    }


def _colour_blind_names(data):
    """The sections chosen for colour-blind colours; a file from before the Arena standings: they as the Standings."""
    names = _names(data.get('colour_blind_sections'))
    if RACE_STANDINGS in names and ARENA_STANDINGS not in names and 'arena_standings' not in data:
        names = (*names, ARENA_STANDINGS)
    return names


def _columns(value):
    """The Standings' columns from the file (SectionPlace.columns), in LAP_COLUMNS' order; None
    where there is no list. Unknown columns are left out; an empty list is every one off."""
    if not isinstance(value, list):
        return None
    return tuple(column for column in LAP_COLUMNS if column in value)


STATUS_PARTS = (
    'health',
    'tires',
    'fuel',
    'fuelfinish',
)  # Vehicle status's rows, in its order (race.CAR_STATUS_ORDER)


def _status_parts(value):
    """What Vehicle status shows, from the file (Settings.car_status_parts): the known parts listed, in STATUS_PARTS'
    order; every one where there is no list or none of them is known."""
    if not isinstance(value, list):
        return STATUS_PARTS
    return tuple(part for part in STATUS_PARTS if part in value) or STATUS_PARTS


def _place_parts(value):
    """Vehicle status's parts kept with its place (SectionPlace.parts), in STATUS_PARTS' order; None where there is
    no list or none of them is known (it shows at least one)."""
    if not isinstance(value, list):
        return None
    return tuple(part for part in STATUS_PARTS if part in value) or None


def _spacing(value):
    """A line spacing from the file, from none to three times the usual; 1 where there is none."""
    if not isinstance(value, (int, float)) or isinstance(value, bool) or math.isnan(value):
        return 1.0
    return min(max(float(value), 0.0), 3.0)


def _font(value):
    """A text size from the file, within FONT_LIMITS; None where there is none."""
    if not isinstance(value, int) or isinstance(value, bool):
        return None
    return min(max(value, FONT_LIMITS[0]), FONT_LIMITS[1])


def _numbered(data):
    """{number: value} of a file's {"number": value}; a key that is no preset's number is left out."""
    if not isinstance(data, dict):
        return {}
    found = {
        int(key): value for key, value in data.items() if key.isascii() and key.isdigit() and len(key) <= 4
    }
    return {number: found[number] for number in sorted(found) if 1 <= number <= PRESET_NUMBER_MOST}


def _presets(data, tint=False):
    """{number: sections} from the file; an empty preset is left out."""
    kept = {number: _sections(value, tint) for number, value in _numbered(data).items()}
    return {number: sections for number, sections in kept.items() if sections}


def _preset_fonts(data):
    """{number: font family} from the file; no name is left out."""
    fonts = {number: font_family_value(value) for number, value in _numbered(data).items()}
    return {number: family for number, family in fonts.items() if family is not None}


def _preset_styles(data):
    """{number: HUD style} from the file; an unknown style is left out."""
    styles = {number: style_value(value) for number, value in _numbered(data).items()}
    return {number: style for number, style in styles.items() if style is not None}


def _preset_colours(data):
    """{number: {style: (accent, panel)}} from the file. A preset with none kept is left out: loading it leaves the
    colours as they are (one saved before presets kept them)."""
    return {
        number: style_colours_value(value)
        for number, value in _numbered(data).items()
        if isinstance(value, dict)
    }


PANEL_SIZE_MOST = 20000  # pixels: larger is no window's size


def _panel_size(value):
    """The window's size from the file (width, height), or None where there is none or it is no size."""
    if not isinstance(value, list) or len(value) != 2:
        return None
    if not all(isinstance(n, int) and not isinstance(n, bool) and 0 < n <= PANEL_SIZE_MOST for n in value):
        return None
    return tuple(value)


def _panel_place(value):
    """The window's place from the file (x, y; negative on a screen left of or above the main one), or None."""
    if not isinstance(value, list) or len(value) != 2:
        return None
    if not all(isinstance(n, int) and not isinstance(n, bool) and abs(n) <= PANEL_SIZE_MOST for n in value):
        return None
    return tuple(value)


def _style_layouts(data):
    """{style: sections} from the file; an unknown style or an empty layout is left out."""
    if not isinstance(data, dict):
        return {}
    keys = [style_layout_key(style, group) for style in STYLE_NAMES for group in GROUP_NAMES]
    kept = {key: _sections(data.get(key)) for key in keys}
    kept = {key: sections for key, sections in kept.items() if sections}
    for style in STYLE_NAMES:  # from before 2026-12-26 a style kept one, which could be an arena event's
        arena = style_layout_key(style, 'arena')
        if style in kept and arena not in kept and _only_arena(kept[style]):
            kept[arena] = kept.pop(style)
    return kept


ARENA_LAYOUT = '/arena'  # after a HUD style's name, in style_layouts: its layout for arena events


def style_layout_key(style, group):
    """Where style_layouts keeps the `style`'s layout for a `group` of events ('race' or 'arena')."""
    return style + ARENA_LAYOUT if group == 'arena' else style


def _only_arena(places):
    """Whether a layout shows sections made for arena events and none for races."""
    shown = {name for name, place in places.items() if place.visible}
    arena, racing = set(), set()
    for category, names in PANEL_CATEGORIES:
        if category != 'Other':  # the clocks tell nothing
            (arena if category in ARENA_CATEGORIES else racing).update(names)
    return bool(shown & arena) and not shown & (racing - set(ON_BOTH_PAGES))


def layout_group(number, choices, mode=None):
    """Whether the layout in use is for races ('race') or arena events ('arena'): by the events the preset `number` it
    comes from (None: none) loads for (`choices`, the auto_presets); where that is for neither or both, by the event
    one is in (`mode`, race.event_mode's answer), else for races. Which sections it shows does not tell: an arena
    layout made from the Race one shows those too, empty in the event."""

    def group(key):
        return GROUP_MODE.get(driven_mode(key), driven_mode(key))

    groups = {group(key) for key, chosen in choices.items() if chosen == number}
    if len(groups) == 1:
        return groups.pop()
    return group(mode) if mode else 'race'


def style_switch(style_layouts, old, current, new, group='race'):
    """The global HUD style changed by the player from `old` to `new`, the sections as they are now `current`
    ({name: SectionPlace}), a layout for the `group` of events (layout_group): (the style layouts with `current`
    kept as `old`'s for it, the layout kept for `new` for it or None where it has none yet)."""
    kept = {**style_layouts, style_layout_key(old, group): dict(current)}
    return kept, (kept.get(style_layout_key(new, group)) if new != old else None)


def preset_name(value):
    """A preset's name as kept: one line, no spaces round it, at most PRESET_NAME_MOST letters."""
    if not isinstance(value, str):
        return ''
    return ' '.join(value.split())[:PRESET_NAME_MOST].strip()


def _preset_names(data):
    """{number: name} from the file; an empty one is left out."""
    names = {number: preset_name(value) for number, value in _numbered(data).items()}
    return {number: name for number, name in names.items() if name}


def _is_number(value):
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= PRESET_NUMBER_MOST


def _numbers(data):
    return {value for value in data if _is_number(value)} if isinstance(data, list) else set()


def _auto_presets(data, older=True):
    """{event mode: preset number} from the file; an unknown mode or number is left out. A file from before 2026-12-22
    has a recording's and spectating's choice (the race's watching one now, the recording's first) and one for every
    arena mode ('special': all arena events' now), where it has none of the new ones. One from before kinds took their
    group's layout (`older`) has the arena one's number on each kind: those are left out, so they follow it."""
    if not isinstance(data, dict):
        return {}
    keys = [mode for mode, _label in EVENT_MODES]
    found = {key: data[key] for mode in keys for key in (mode, mode + WATCHING) if _is_number(data.get(key))}
    if not older:
        return found
    old_watch = next((data[key] for key in OLD_WATCH_MODES if _is_number(data.get(key))), None)
    if old_watch is not None:
        found.setdefault('race' + WATCHING, old_watch)
    if _is_number(data.get(OLD_ARENA_MODE)):
        found.setdefault('arena', data[OLD_ARENA_MODE])
    return {
        key: number
        for key, number in found.items()
        if GROUP_MODE.get(key) != 'arena' or number != found.get('arena')
    }


def _preset_cameras(data):
    """{preset number: camera key or NO_CAMERA} from the file; anything else is left out."""
    return {number: key for number, key in _numbered(data).items() if key in (*CAMERA_KEYS, NO_CAMERA)}


def _simple_overlaps(data):
    """{preset number: ((section name, section name), ...)} from the file; anything else is left out."""
    found = {}
    for number, pairs in _numbered(data).items():
        kept = {
            tuple(sorted(pair))
            for pair in (pairs if isinstance(pairs, list) else ())
            if isinstance(pair, list) and len(pair) == 2 and all(isinstance(name, str) for name in pair)
        }
        if kept:
            found[number] = tuple(sorted(kept))
    return found


def _preset_keys(data, presets):
    """{key: preset number} from the file; a file from before 2026-12-23 has none: the presets' usual ones."""
    if not isinstance(data, dict):
        return usual_keys(presets)
    found = {}
    for key in PRESET_KEYS:
        number = data.get(str(key))
        if _is_number(number) and number in presets and number not in found.values():
            found[key] = number
    return found


def _preset_order(data, presets):
    """The presets' order from the file, each once; anything else is left out."""
    if not isinstance(data, list):
        return ()
    return tuple(dict.fromkeys(number for number in data if _is_number(number) and number in presets))


def _kept_presets(data):
    """The settings' fields about the presets, from the file. What is left of one that has no layout (a name given
    before it was saved, until 2026-12-23) is dropped: no row on the Layouts page would show it."""
    presets = _presets(data.get('presets'), data.get('backdrop') is True)

    def kept(found):
        return {number: value for number, value in found.items() if number in presets}

    auto = _auto_presets(data.get('auto_presets'), older='preset_keys' not in data)
    return {
        'presets': presets,
        'preset_names': kept(_preset_names(data.get('preset_names'))),
        'preset_fonts': kept(_preset_fonts(data.get('preset_fonts'))),
        'preset_styles': kept(_preset_styles(data.get('preset_styles'))),
        'preset_colours': kept(_preset_colours(data.get('preset_colours'))),
        'auto_presets': {mode: number for mode, number in auto.items() if number in presets},
        'preset_keys': _preset_keys(data.get('preset_keys'), presets),
        'preset_cameras': kept(_preset_cameras(data.get('preset_cameras'))),
        'simple_overlaps': kept(_simple_overlaps(data.get('simple_overlaps'))),
        'reachable': tuple(sorted(presets.keys() & _numbers(data.get('reachable')))),
        'preset_order': _preset_order(data.get('preset_order'), presets),
    }


def preset_label(number, names):
    """How the app names preset `number`: by its name in `names`, else "Layout 3"."""
    return names.get(number, '') or f'Layout {number}'


def _section_data(sections):
    return {
        name: {
            'x': place.x,
            'y': place.y,
            'width': place.width,
            'height': place.height,
            'visible': place.visible,
            'group': place.group,
            'text_centred': place.text_centred,
            'tint': place.tint,
            **({'font': place.font} if place.font is not None else {}),
            **({'spacing': place.spacing} if place.spacing != 1.0 else {}),
            **({'columns': list(place.columns)} if place.columns is not None else {}),
            **({'family': place.family} if place.family is not None else {}),
            **({'style': place.style} if place.style is not None else {}),
            **({'extra_height': place.extra_height} if place.extra_height else {}),
            **({'tint_strength': place.tint_strength} if place.tint_strength is not None else {}),
            **({'extra_width': place.extra_width} if place.extra_width else {}),
            **({'set_width': place.set_width} if place.set_width else {}),
            **({'set_height': place.set_height} if place.set_height else {}),
            **({'parts': list(place.parts)} if place.parts is not None else {}),
            **({'border': place.border} if place.border is not None else {}),
            **({'colours': place.colours} if place.colours is not None else {}),
            **({'crosshair': crosshair_data(place.crosshair)} if place.crosshair is not None else {}),
            **({'picture': picture_data(place.picture)} if place.picture is not None else {}),
        }
        for name, place in sections.items()
    }


def _seconds(value, default, limits):
    """A warning time from the file, within its `limits`; `default` if it is no number."""
    if not isinstance(value, (int, float)) or isinstance(value, bool) or math.isnan(value):
        return default
    return min(max(float(value), limits[0]), limits[1])


def _layout_version(value):
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 1 else 1


def load_settings(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    return Settings(
        placement=_placement(data.get('placement')),
        theme=_theme(data.get('theme')),
        sections=_sections(data.get('sections'), data.get('backdrop') is True),
        speed_unit=data.get('speed_unit') if data.get('speed_unit') in SPEED_UNITS else 'kmh',
        backdrop=data.get('backdrop') is True,
        borders=data.get('borders') is True,
        group_tint=data['group_tint'] if isinstance(data.get('group_tint'), bool) else group_tint_default(),
        grid=data.get('grid') is not False,
        map_others=data.get('map_others') is True,
        compass_colourblind=data.get('compass_colourblind') is True,
        colour_blind=data.get('colour_blind') if data.get('colour_blind') in COLOUR_BLIND_MODES else 'off',
        colour_blind_sections=_colour_blind_names(data),
        legacy_colours=data.get('legacy_colours') is True,
        compass_sun=data.get('compass_sun') is not False,
        nearby_short=data.get('nearby_short') is not False,
        points_all=data.get('points_all') is True,
        car_status_parts=_status_parts(data.get('car_status_parts')),
        radar_cone=data.get('radar_cone') is not False,
        radar_lines=data.get('radar_lines') is not False,
        radar_cockpit_only=data.get('radar_cockpit_only') is not False,
        sector_bars=data.get('sector_bars') is not False,
        watched_at_once=data.get('watched_at_once') is True,
        arena_watched_at_once=data.get('arena_watched_at_once', data.get('watched_at_once')) is True,
        final_lap=data.get('final_lap') is not False,
        watched_stays=data.get('watched_stays') is not False,
        arena_watched_stays=data.get('arena_watched_stays', data.get('watched_stays')) is not False,
        gauges_stacked=data.get('gauges_stacked') is True,
        analogue_clock=data.get('analogue_clock') is True,
        speedometer=speedometer_value(data.get('speedometer')),
        rev_palette=rev_palette_value(data.get('rev_palette')),
        rev_own=_rev_own(data.get('rev_own')),
        pitch_look=look_value(data.get('pitch_look')),
        delta_against=against_value(data.get('delta_against')),
        rockets_look=rockets_look_value(data.get('rockets_look')),
        rockets_said=data.get('rockets_said') is not False,
        race_summary=data.get('race_summary') is not False,
        ball_arrow=data.get('ball_arrow') is not False,
        pitch_see_through=data.get('pitch_see_through') is not False,
        pit_layout=pit_layout_value(data.get('pit_layout')),
        yellow_flags=data.get('yellow_flags') is not False,
        blue_frame=data.get('blue_frame') is True,
        gear=data.get('gear') is not False,
        steering=data.get('steering') is True,
        quit_with_tsu=data.get('quit_with_tsu') is True,
        start_tsu=data.get('start_tsu') is True,
        hide_tsu_hud=data.get('hide_tsu_hud') is not False,
        hints=data.get('hints') is not False,
        car_names=data.get('car_names') is True,
        car_name_codes=data.get('car_name_codes') is True,
        hints_known=_hints_known(data.get('hints_known')),
        layout_name=data.get('layout_name') is not False,
        auto_director=data.get('auto_director') is True,
        click_to_watch=data.get('click_to_watch') is not False,
        camera_control=data.get('camera_control') is not False,
        spectating_camera=_camera_key(data.get('spectating_camera')),
        recording_camera=_camera_key(data.get('recording_camera')),
        soccer_camera=_camera_key(data.get('soccer_camera'), SOCCER_CAMERA),
        rumble=data.get('rumble') is True,
        rumble_strength=strength_value(data.get('rumble_strength')),
        rumble_contact=data.get('rumble_contact') is not False,
        rumble_soccer=data.get('rumble_soccer') is not False,
        hide_behind=data['hide_behind']
        if isinstance(data.get('hide_behind'), bool)
        else hide_behind_default(),
        ask_install=data.get('ask_install') is not False,
        start_message=data.get('start_message') is not False,
        **vars(_standings_options(data)),
        # A file from before them: as the Standings, which showed in arena events too.
        arena_standings=_standings_options(
            data['arena_standings'] if isinstance(data.get('arena_standings'), dict) else data
        ),
        nearby_tyre_wear=data.get('nearby_tyre_wear', data.get('tyre_wear')) is True,
        nearby_codes=data.get('nearby_codes') is True,
        nearby_fuel=data.get('nearby_fuel') is True,
        class_tags=_class_tags(data.get('class_tags')),
        narrow_button=_button(data.get('narrow_button')),
        names_key=_key(data.get('names_key')),
        names_button=_button(data.get('names_button')),
        layout_back_button=_button(data.get('layout_back_button')),
        layout_next_button=_button(data.get('layout_next_button')),
        layout_version=_layout_version(data.get('layout_version')),
        **_kept_presets(data),
        style_layouts=_style_layouts(data.get('style_layouts')),
        blue_seconds=_seconds(data.get('blue_seconds'), Settings.blue_seconds, BLUE_SECONDS),
        radar_seconds=_seconds(data.get('radar_seconds'), Settings.radar_seconds, RADAR_SECONDS),
        reads_per_second=(
            data['reads_per_second']
            if data.get('reads_per_second') in READS_PER_SECOND
            else Settings.reads_per_second
        ),
        font_size=_font(data.get('font_size')) or DEFAULT_FONT,
        font_family=data.get('font_family') if isinstance(data.get('font_family'), str) else '',
        hud_style=style_value(data.get('hud_style')) or CLASSIC,
        tint_strength=tint_value(data.get('tint_strength')),
        style_colours=style_colours_value(data.get('style_colours')),
        menu_theme=menu_theme_key(data.get('menu_theme')),
        simple_menu=data.get('simple_menu') is True,
        setup_due=data.get('setup_due') is True,
        news_seen=seen_value(data.get('news_seen')),
        tour=data['tour'] if _is_number(data.get('tour')) and 0 <= data['tour'] <= 4 else 0,
        panel_size=_panel_size(data.get('panel_size')),
        panel_place=_panel_place(data.get('panel_place')),
        applied_preset=data.get('applied_preset') if isinstance(data.get('applied_preset'), str) else '',
    )


def save_settings(path, settings):
    """Write the settings; a temporary file and a rename keep the old file whole if
    writing fails halfway."""
    path = Path(path)
    x, y, width, height = settings.placement
    data = {
        'placement': {'x': x, 'y': y, 'width': width, 'height': height},
        'theme': {
            'text_color': settings.theme.text_color,
            'accent_color': settings.theme.accent_color,
            'outline_color': settings.theme.outline_color,
            'scale': settings.theme.scale,
        },
        'speed_unit': settings.speed_unit,
        'backdrop': settings.backdrop,
        'borders': settings.borders,
        'group_tint': settings.group_tint,
        'grid': settings.grid,
        'map_others': settings.map_others,
        'compass_colourblind': settings.compass_colourblind,
        'colour_blind': settings.colour_blind,
        'colour_blind_sections': list(settings.colour_blind_sections),
        'legacy_colours': settings.legacy_colours,
        'compass_sun': settings.compass_sun,
        'nearby_short': settings.nearby_short,
        'points_all': settings.points_all,
        'car_status_parts': list(settings.car_status_parts),
        'radar_cone': settings.radar_cone,
        'radar_lines': settings.radar_lines,
        'radar_cockpit_only': settings.radar_cockpit_only,
        'sector_bars': settings.sector_bars,
        'watched_at_once': settings.watched_at_once,
        'arena_watched_at_once': settings.arena_watched_at_once,
        'final_lap': settings.final_lap,
        'watched_stays': settings.watched_stays,
        'arena_watched_stays': settings.arena_watched_stays,
        'gauges_stacked': settings.gauges_stacked,
        'analogue_clock': settings.analogue_clock,
        'speedometer': settings.speedometer,
        'rev_palette': settings.rev_palette,
        'rev_own': list(settings.rev_own),
        'pitch_look': settings.pitch_look,
        'delta_against': settings.delta_against,
        'rockets_look': settings.rockets_look,
        'rockets_said': settings.rockets_said,
        'race_summary': settings.race_summary,
        'ball_arrow': settings.ball_arrow,
        'pitch_see_through': settings.pitch_see_through,
        'pit_layout': settings.pit_layout,
        'yellow_flags': settings.yellow_flags,
        'blue_frame': settings.blue_frame,
        'gear': settings.gear,
        'steering': settings.steering,
        'quit_with_tsu': settings.quit_with_tsu,
        'start_tsu': settings.start_tsu,
        'hide_tsu_hud': settings.hide_tsu_hud,
        'hints': settings.hints,
        'car_names': settings.car_names,
        'car_name_codes': settings.car_name_codes,
        'hints_known': list(settings.hints_known),
        'layout_name': settings.layout_name,
        'auto_director': settings.auto_director,
        'click_to_watch': settings.click_to_watch,
        'camera_control': settings.camera_control,
        'spectating_camera': settings.spectating_camera,
        'recording_camera': settings.recording_camera,
        'soccer_camera': settings.soccer_camera,
        'rumble': settings.rumble,
        'rumble_strength': settings.rumble_strength,
        'rumble_contact': settings.rumble_contact,
        'rumble_soccer': settings.rumble_soccer,
        'hide_behind': settings.hide_behind,
        'ask_install': settings.ask_install,
        'start_message': settings.start_message,
        **_standings_data(standings_options(settings, RACE_STANDINGS)),
        'arena_standings': _standings_data(settings.arena_standings),
        'nearby_tyre_wear': settings.nearby_tyre_wear,
        'nearby_codes': settings.nearby_codes,
        'nearby_fuel': settings.nearby_fuel,
        'narrow_button': settings.narrow_button,
        'names_key': settings.names_key,
        'names_button': settings.names_button,
        'layout_back_button': settings.layout_back_button,
        'layout_next_button': settings.layout_next_button,
        'reachable': [number for number in settings.reachable if number in settings.presets],
        'preset_order': [number for number in settings.preset_order if number in settings.presets],
        'layout_version': settings.layout_version,
        'blue_seconds': settings.blue_seconds,
        'radar_seconds': settings.radar_seconds,
        'reads_per_second': settings.reads_per_second,
        'font_size': settings.font_size,
        'font_family': settings.font_family,
        'hud_style': settings.hud_style,
        'tint_strength': settings.tint_strength,
        'style_colours': style_colours_data(settings.style_colours),
        'preset_colours': {
            str(number): style_colours_data(colours) for number, colours in settings.preset_colours.items()
        },
        'menu_theme': settings.menu_theme,
        'simple_menu': settings.simple_menu,
        'setup_due': settings.setup_due,
        'news_seen': settings.news_seen,
        'tour': settings.tour,
        'panel_size': list(settings.panel_size) if settings.panel_size else None,
        'panel_place': list(settings.panel_place) if settings.panel_place else None,
        'applied_preset': settings.applied_preset,
        'sections': _section_data(settings.sections),
        'presets': {str(number): _section_data(kept) for number, kept in settings.presets.items()},
        'preset_names': {str(number): name for number, name in settings.preset_names.items()},
        'preset_fonts': {str(number): family for number, family in settings.preset_fonts.items()},
        'preset_styles': {str(number): style for number, style in settings.preset_styles.items()},
        'style_layouts': {style: _section_data(kept) for style, kept in settings.style_layouts.items()},
        'auto_presets': dict(settings.auto_presets),
        'preset_keys': {str(key): number for key, number in settings.preset_keys.items()},
        'preset_cameras': {str(number): camera for number, camera in settings.preset_cameras.items()},
        'simple_overlaps': {
            str(number): [list(pair) for pair in pairs] for number, pairs in settings.simple_overlaps.items()
        },
    }
    if settings.class_tags != CLASS_TAGS:  # else the registry's, which may grow
        data['class_tags'] = list(settings.class_tags)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    os.replace(temporary, path)
