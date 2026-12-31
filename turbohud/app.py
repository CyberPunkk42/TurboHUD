"""Starting TurboHUD: settings, log, the overlay window, shortcuts and the tray icon."""

import argparse
import contextlib
import functools
import logging
import math
import os
import shutil
import signal
import sys
import threading
import time
from dataclasses import replace
from functools import partial
from html import escape
from pathlib import Path

from turbohud import __version__
from turbohud.core import packed, stalls
from turbohud.core.arenamap import ArenaMap
from turbohud.core.carnames import STALE, RaceView, Tag, tag_text
from turbohud.core.classorder import ClassOrder
from turbohud.core.codes import FILE as CODES_FILE
from turbohud.core.codes import DriverCodes, turbometrics_folder
from turbohud.core.crosshair import DEFAULT as DEFAULT_CROSSHAIR
from turbohud.core.crosshair import CrosshairView
from turbohud.core.deathmatch import DeathmatchView
from turbohud.core.director import FADE as DIRECTOR_FADE
from turbohud.core.director import AutoDirector
from turbohud.core.errorlog import Told, log_errors, qt_message_hook
from turbohud.core.eventcolumns import EVENT
from turbohud.core.front import FrontWatch, SteppedBack, to_lift
from turbohud.core.game_watch import GameWatch
from turbohud.core.gridplaces import GridPlaces
from turbohud.core.hill import HillView
from turbohud.core.hints import HINTS, Hints, LayoutName
from turbohud.core.hotlapsectors import HotlapSectors
from turbohud.core.hud import (
    CLOCK_SECTIONS,
    IMAGE_NAMES,
    IMAGE_SECTIONS,
    RACE_SECTIONS,
    STATUS_WORDS,
    bar_spot,
    base_size,
    car_status_section,
    common_font,
    default_tint,
    drawing_place,
    first_rows,
    font_of_box,
    font_scale,
    is_text_section,
    joined_group,
    kept_box,
    more_lap_rows_place,
    players_section,
    sector_bar_place,
    status_kinds,
    status_parts_rows,
    text_box,
    tight_height,
    tight_place,
)
from turbohud.core.lineup import laid_box
from turbohud.core.menu_themes import menu_palette
from turbohud.core.native_hud import NativeHudHider
from turbohud.core.news import NEWEST, NEWS, unseen
from turbohud.core.pictures import NONE as NO_PICTURE
from turbohud.core.pictures import (
    Picture,
    add_image_file,
    back_in_place,
    first_box,
    image_names,
    images_folder,
    ready_images_folder,
    title_of,
    used_in,
    without_images,
)
from turbohud.core.pitch import (
    NEVER_THROUGH,
    UNDER_LEVEL,
    UNDER_LEVEL_TEXT,
    PitchMotion,
    SeeThrough,
    assumed_turned,
    is_under,
    turned_box,
)
from turbohud.core.rockets import RocketsNews
from turbohud.core.savedlaps import AGAINST, KEPT, SavedLaps
from turbohud.core.settings import (
    EVENT_MODES,
    GROUPS,
    LAP_COLUMNS,
    LAPS_ONLY,
    LAYOUT_VERSION,
    LOG_FILE,
    PRESET_KEYS,
    PRESET_MATCH_PIXELS,
    PREVIOUS_LOG_FILE,
    RACE_STANDINGS,
    SESSION_PLACE,
    SETTINGS_FILE,
    STANDINGS,
    STATUS_PARTS,
    WATCHING,
    SectionPlace,
    auto_preset_key,
    current_preset,
    driven_mode,
    fit_on_screens,
    free_key,
    in_order,
    kept_on_screen,
    key_name,
    keys_back,
    layout_group,
    load_settings,
    moved_in_order,
    named_choices,
    next_reachable,
    own_layout_key,
    own_layout_name,
    preset_label,
    preset_places,
    preset_shown,
    save_settings,
    settings_dir,
    standings_columns,
    standings_options,
    start_preset,
    style_switch,
    usual_keys,
    with_key,
    with_standings_options,
    without_preset,
)
from turbohud.core.summary import RaceSummary
from turbohud.core.sumo import SumoView
from turbohud.core.tagevent import TagView
from turbohud.core.tsu_keys import PlayerKeys
from turbohud.core.tsu_keys import label as tsu_key_label
from turbohud.core.watch_camera import NO_CAMERA, WatchCamera, key_label, watching_cameras
from turbohud.tsu.controller import for_layouts, for_tsu
from turbohud.tsu.controller import key_code as names_key_code
from turbohud.tsu.controller import key_label as names_key_label

FRAME_MS = 50  # redraw interval, also what checks a race for a late read (hud.FramePacer)
NAMES_KEY_MS = 33  # how often the names above the cars' keyboard key is looked at, where one is chosen
BUTTON_MS = 20  # how often the controller button for the narrow view is looked for, where one is chosen
MIN_SECTION = 20  # pixels: the smallest a section gets from Smaller in the settings
PLACEMENT_EVERY = 0.2  # seconds between position checks in move mode
ICON = 'tsu_turbo_hud.png'  # in assets/, also the bundled app's icon
# The settings window's switches for the lap times' columns (LAP_COLUMNS): (column, label, tooltip)
LAP_COLUMN_OPTIONS = (
    ('flag', 'Flag', "Each driver's country flag before the name"),
    (
        'moved',
        'Places +/-',
        "The places each driver has won (green arrow) or lost (red) since the grid; in their class in a race with classes",
    ),
    (
        'sectors',
        'Sectors',
        "While hotlapping, each driver's sectors as bars: purple the fastest of all, green their own best, yellow slower",
    ),
    ('lap', 'Lap', 'The lap each driver is on (L3)'),
    (
        'tyre',
        'Tire',
        (
            "Each driver's tire compound, as in F1 (S red, M yellow, H white; a blue W where the track's"
            ' name has (WET), (RW), (QW) or (W))'
        ),
    ),
    (
        'fuel',
        'Fuel',
        (
            "Each driver's fuel left, a bar beside the tire that empties as TSU's own over the cars;"
            ' green, then yellow and red when low. Only in events with fuel'
        ),
    ),
    (
        'gap',
        'Gap',
        (
            "Each driver's gap to the car ahead (in the class in a race with classes); +1 L a lap down;"
            ' while hotlapping, from their best lap to the fastest lap;'
            ' in the pits PIT and the time from pit entry to exit'
        ),
    ),
    ('best', 'Best', "Each driver's best lap"),
    ('current', 'Last', "Each driver's last lap, the time standing in the pits, or CUT, JUMP, DNF"),
    # Named for what they show, not "Class" and "Overall": read beside "Classes in the standings" they
    # seemed the same switch (reported by the user on 2026-11-20).
    (
        'class',
        'Class code',
        (
            "In a race with classes, each driver's class code (GT3) after the name; off, the class lines"
            ' still divide the list'
        ),
    ),
    ('overall', 'Overall place', "In a race with classes, each driver's place in the whole race (P7)"),
    (
        'points',
        'Points',
        "In a session of several events, once a driver finishes: their session total and this event's points",
    ),
    (
        SESSION_PLACE,
        'Session place',
        (
            "In a session of several events, each driver's place in the session if this event ended now, and the places that"
            ' wins (green arrow) or loses (red) them'
        ),
    ),
    (
        EVENT,
        'Event columns',
        (
            'What counts in the arena event: goals and assists, wrecks and hits, time on the hill, flags ...'
            ' The narrow view has only the first'
        ),
    ),
)
log = logging.getLogger('turbohud')


NARROWER = ('laptimes', 'arenatimes', 'players')  # the boxes layout 7 makes narrower
LEGACY_LABEL = 'TSU Legacy colours'  # the option, in the settings window's Colours tab
COMPASS_COLOURBLIND_LABEL = 'Compass in colour-blind colours'  # the option, in the settings and the menu
COMPASS_SUN_LABEL = 'Compass north from the sun'  # the option, in the settings and the menu
FINAL_LAP_LABEL = 'Final lap in the race leader banner'  # the option, in the settings window
WATCHED_AT_ONCE_LABEL = 'Show the watched driver at once'  # the option, in the settings window
WATCHED_STAYS_LABEL = 'Keep the watched driver shown'  # the option, in the settings window
GAUGES_STACKED_LABEL = 'Vehicle status gauges one under another'  # the option, in the settings window
QUIT_WITH_TSU_LABEL = 'Quit TurboHUD when TSU quits'  # the option, in the settings window's General tab
ROCKETS = ('rocketpanel', 'rocketdial', 'rocketrack', 'rocketbar')
# While the camera steps past cars in an arena event these stay as they were (steady_watching) ...
WATCHED_KEPT = (
    'arenatimes',
    'arenawatched',
    'arenawatchedbanner',
    'hill',
    'sumo',
    'deathmatch',
    'tagevent',
    'soccer',
    'teams',
    'teamscore',
    *ROCKETS,
)
WATCHED_BLENDED = (
    'arenawatched',
    'pitchclose',
    *ROCKETS,
)  # ... and these then go over into the next driver's
# The sections whose box is as tall as the rows a race gives them (fit_standings_rows), by name for the log.
FITTED_BOARDS = ('hill', 'sumo', 'deathmatch', 'tagevent')  # as tall as all their drivers need (fit_board)
ROW_FITTED = {
    'laptimes': 'standings',
    'arenatimes': 'arena standings',
    'players': 'nearby cars',
    'points': 'session points',
}
ARENA_PREFIX = 'arena_'  # before the Standings' option keys: the Arena standings' own (settings_window)
STANDINGS_REFIT = ('classes', 'clan_tags', 'leader_row', 'driver_codes')  # its options its box is fitted to
START_TSU_LABEL = (
    'Start TSU with TurboHUD'  # the option, in the settings window's General tab and the installer
)
START_MESSAGE_LABEL = 'Say when TurboHUD starts'  # the option, in the settings window's General tab
HIDE_BEHIND_LABEL = (
    'Hide the HUD when TSU is not in front'  # the option, in the settings window's General tab
)
TYRE_WEAR_LABEL = 'Tire wear in the Standings'  # on the compound rings, as Tire wear in Nearby cars
# The option, in the settings window; Nearby cars too since 2026-12-12 (asked for by the user).
BEST_GAP_LABEL = 'Best column as the gap to the fastest lap'
LEADER_ROW_LABEL = 'Leader row in the Standings'  # your own gap to the leader, over the first place
STANDINGS_ARROWS_LABEL = 'Overtake arrows in the Standings and Nearby cars'
TEAM_TAGS_LABEL = 'Team colours from clan tags'  # the option, in the settings window (2026-12-12)
DRIVER_CODES_LABEL = 'Three-letter names in the Standings (F1 style)'  # the option, in the settings window
CLICK_TO_WATCH_LABEL = 'Click a driver in the Standings to watch them'
TSU_FRONT_EVERY = 0.3  # seconds between two looks at whether TSU is in front, for the clicks on the Standings
CAMERA_CONTROL_LABEL = 'Let TurboHUD control the camera'  # over every camera option, in the General tab
AUTO_DIRECTOR_LABEL = 'Auto director: the camera follows the battles'  # the option, in the General tab
NAME_TEXT_SHARE = 1 / 75  # a name above a car: its letters' size, as a share of TSU's picture's height
NAME_TEXT_LEAST = 12  # pixels
NAME_TAGS_KEPT = 200  # drawn names kept
BALL_ARROW_LABEL = 'Soccer: arrow to the ball out of view'  # the option, on the General page
SEE_THROUGH_LABEL = 'Soccer: sections see-through over the play'  # the option, on the General page
CAR_NAMES_LABEL = 'Names above the cars'  # the option, on the General page
CAR_NAME_CODES_LABEL = 'Three-letter names above the cars'  # with it, the Standings' codes
HINTS_LABEL = 'Short hints'  # the option, in the General tab
LAYOUT_NAME_LABEL = 'Layout name when it changes'  # beside it
ROCKETS_SAID_LABEL = 'Boosters and missiles as an event begins'  # and this
ROCKETS_SAID_SECONDS = 6.0
RACE_SUMMARY_LABEL = 'How your race went as you finish'  # and this
RACE_SUMMARY_SECONDS = 12.0
# What each hint says (core.hints); {key} TSU's key for it, or the shortcut for the auto director.
HINT_TEXTS = {
    'tsu_hud': "TSU's own HUD is on. Press {key} to hide it.",
    'director': 'Auto director is off. {key}: the camera follows the battles.',
}
RUMBLE_LABEL = 'Rumble on curbs and terrain'  # the option, on the General page
RUMBLE_CONTACT_LABEL = 'Rumble when cars touch'  # with it, a hit on another car (Windows and the Mac)
RUMBLE_SOCCER_LABEL = (
    'Rumble in Soccer'  # with it, the kickoff, goals, your touches of the ball and the last seconds
)
HIDE_TSU_HUD_LABEL = "Hide TSU's own HUD"  # the option, in the settings window's General tab
START_AT_LOGIN_LABEL = 'Start TurboHUD when I log in'  # the option, in the settings window's General tab
INSTALL_LABEL = 'Install TurboHUD…'  # the tray menu, for the built app run from elsewhere
UNINSTALL_LABEL = 'Uninstall TurboHUD…'  # the tray menu, for the installed app
REPORT_LABEL = 'Report a problem…'  # the tray menu: which log to send, and where
REPORT_OPEN = 'Open log folder'  # the button in its window
OTHER_LOGS = ('bottle_reader.log', 'memory_probe.log')  # the Mac's reader, Linux' probe
UNINSTALLED = 'TurboHUD is uninstalled.'
NEWS_AFTER = 3.0  # seconds after the start: TurboHUD knows by then whether an event runs
# The banners that fade in and out (overlay.window): section name -> the key of what it shows (race_sections).
BANNERS = {
    'leader': 'banner',
    'battle': 'battlebanner',
    'watched': 'watchedbanner',
    'arenawatched': 'arenawatchedbanner',
    'fastest': 'fastestbanner',
    'flagalert': 'flagalertbanner',
}


def upgrade_layout(settings, path, ink, measure=None):
    """The settings with sections saved in an older layout converted, once, and written
    back; the file as it was stays beside it. `ink` is turbohud.hud.painter.text_ink and
    `measure` its text_width (a rough one where not given)."""
    measure = measure or (lambda text, size: len(text) * size * 0.6)
    version = settings.layout_version
    if version >= LAYOUT_VERSION:
        return settings
    known = {section.name: section for section in (*RACE_SECTIONS, *CLOCK_SECTIONS)}
    scale = settings.theme.scale

    def converted(sections):
        places = {}
        for name, place in sections.items():
            if name in known:
                box = (place.x, place.y, place.width, place.height)
                if version < 2:
                    box = tight_place(known[name], box, scale, ink)
                if version < 3:
                    box = more_lap_rows_place(known[name], box, scale, ink)
                if version < 5:
                    box = sector_bar_place(known[name], box, scale, ink)
                x, y, width, height = box
                place = replace(place, x=x, y=y, width=width, height=height)
                if version < 4 and known[name].drawing == 'map':
                    place = replace(place, tint=True)  # its dark square, always there before
            places[name] = place
        return places

    sections = converted(settings.sections)
    presets = {number: converted(kept) for number, kept in settings.presets.items()}
    style_layouts = {style: converted(kept) for style, kept in settings.style_layouts.items()}
    font_size = settings.font_size
    if version < 6:
        # Text sizes: each text section keeps the size its box drew it at; the size most of
        # them have becomes the global one, which those follow; the others keep their own.
        def font(name, place):
            return font_of_box(
                known[name], (place.x, place.y, place.width, place.height), scale, measure, ink
            )

        def text(places):
            return {n: p for n, p in places.items() if n in known and is_text_section(known[n])}

        font_size = common_font([font(n, p) for n, p in text(sections).items()])

        def with_fonts(places):
            fonts = {n: font(n, p) for n, p in text(places).items()}
            return {
                n: replace(p, font=fonts[n] if fonts.get(n, font_size) != font_size else None)
                for n, p in places.items()
            }

        sections = with_fonts(sections)
        presets = {number: with_fonts(kept) for number, kept in presets.items()}
    if version < 7:
        # Closer columns (COLUMN_GAP 0.6, was 1.0): the standings and nearby cars no wider than
        # their text now needs at their text size (players found them too wide, 2026-11-15).
        def narrower(places):
            fitted = {}
            for name, place in places.items():
                if name in NARROWER and name in known:
                    needed = base_size(known[name], font_scale(place.font or font_size), measure)[0]
                    place = replace(place, width=min(place.width, needed))
                fitted[name] = place
            return fitted

        sections = narrower(sections)
        presets = {number: narrower(kept) for number, kept in presets.items()}
    if version < 8 and settings.nearby_short and 'players' in known:
        # Nearby cars' short list, on by default since 2026-11-15 (asked for by players): its box no
        # taller than its 4 rows need, which leaves no empty room below them.
        def shorter(places):
            place = places.get('players')
            if place is None:
                return places
            short = replace(players_section(known['players'], True), spacing=place.spacing)
            height = tight_height(short, font_scale(place.font or font_size), ink)
            return {**places, 'players': replace(place, height=min(place.height, height))}

        sections = shorter(sections)
        presets = {number: shorter(kept) for number, kept in presets.items()}
        style_layouts = {style: shorter(kept) for style, kept in style_layouts.items()}
    settings = replace(
        settings,
        sections=sections,
        presets=presets,
        style_layouts=style_layouts,
        font_size=font_size,
        borders=settings.borders if version >= 10 else False,
        layout_version=LAYOUT_VERSION,
    )
    if settings.sections or settings.presets:
        try:
            shutil.copy2(path, path.with_name(f'{path.stem}.before-layout-{LAYOUT_VERSION}{path.suffix}'))
            save_settings(path, settings)
            log.info('section sizes converted to layout %d', LAYOUT_VERSION)
        except OSError as error:
            log.warning('could not save the converted section sizes: %s', error)
    return settings


def first_start_layout(settings, screen, layout, measure, ink, folder=None):
    """The settings with the shipped layout for `screen` (x, y, width, height) where no section
    has a place yet (a first start): assets/presets' one for its size, else the nearest fitted
    (asked for by the user on 2026-11-13). The text size most sections have becomes the global
    one. Unchanged where there is no shipped layout."""
    from turbohud.core import presets

    sections = {section.name: section for section in layout}
    default = presets.default_for(screen[2:], folder or asset_path('presets'), sections, measure, ink)
    if not default:
        return settings
    log.info('first start: the layout for %dx%d', screen[2], screen[3])
    return with_layout(settings, default, screen, sections, measure, ink)


def with_layout(settings, places, screen, sections, measure=None, ink=None):
    """The settings with `places` (from `screen`'s top left, each text size written out) as the
    sections' places on `screen`: the text size most have becomes the global one. With `measure` and
    `ink`, a banner the layout was made without gets its first place too."""
    from turbohud.core import presets
    from turbohud.core.hud import OFF_AT_FIRST

    laid = presets.kept_sections(presets.absolute(places, screen), sections)
    fonts = [p.font for n, p in laid.items() if is_text_section(sections[n]) and p.font is not None]
    font_size = common_font(fonts)
    laid = {n: replace(p, font=None if p.font == font_size else p.font) for n, p in laid.items()}
    # A drawing the layout was made without (the compass, added after the shipped layouts were
    # designed): its own first place, at its own size.
    for name, section in sections.items():
        if name not in laid and section.bar:
            box = drawing_place(section, section.bar, screen)
            laid[name] = SectionPlace(*box, visible=name not in OFF_AT_FIRST, tint=default_tint(section))
        elif name not in laid and section.banner and measure is not None:
            # A banner added since (the fastest lap's, 2026-12-06): at its own first place, at the common size.
            size = text_box(section, (0, 0, 0, 0), font_size, measure, ink)[2:]
            laid[name] = SectionPlace(*drawing_place(section, size, screen), tint=default_tint(section))
    for name, place in in_fuels_place(laid).items():
        if name in sections:
            laid[name] = replace(place, visible=False)  # off at first (hud.OFF_AT_FIRST)
    return replace(settings, sections=laid, font_size=font_size)


def with_options(kept, now):
    """`kept` {name: SectionPlace} with everything but the boxes as in `now`; a section new to it with its box."""
    places = dict(kept)
    for name, place in now.items():
        old = kept.get(name)
        if old is not None:
            place = replace(place, x=old.x, y=old.y, width=old.width, height=old.height)
        places[name] = place
    return places


def in_fuels_place(places):
    """{name: place} for each section off at first (hud.OFF_AT_FIRST: Vehicle status, Session points) that `places`
    {name: place} has none for, at the Fuel section's place with its text size (or the one hud.OFF_AT_FIRST_AT names:
    Session points at Nearby cars'), for when it is turned on. Nothing where that place is missing."""
    from turbohud.core.hud import EVERY_RACE_SECTION, OFF_AT_FIRST, OFF_AT_FIRST_AT

    # The drawings and the banners have a first place of their own.
    drawings = {section.name for section in EVERY_RACE_SECTION if section.bar or section.banner}
    found = {}
    for name in OFF_AT_FIRST - drawings:
        where = places.get(OFF_AT_FIRST_AT.get(name, 'fuel'))
        if name not in places and where is not None:
            found[name] = where
    return found


def start_layout(settings, screen, layout, measure, ink, folder, shipped=None):
    """The settings at a start on `screen`: the player's own layout in `folder`
    (customization/display_presets) made for its size, where that file is new or changed since it
    was last taken (asked for by the user on 2026-11-13); else on a first start TurboHUD's own one
    for the screen (first_start_layout; the same as its default_name file in `folder`); else as
    they are. TurboHUD's own files there never replace sections already placed (2026-11-15)."""
    from turbohud.core import presets

    sections = {section.name: section for section in layout}
    first = not settings.sections  # a first start: the starting presets too, whichever layout
    own = presets.custom_for(screen[2:], folder) if folder is not None else None
    if own is not None and own[0] != settings.applied_preset:
        log.info('the layout for %dx%d from customization/display_presets', screen[2], screen[3])
        settings = with_layout(
            settings, presets.on_screen(own[1], screen[2:]), screen, sections, measure, ink
        )
        settings = replace(settings, applied_preset=own[0])
    elif first:
        settings = first_start_layout(settings, screen, layout, measure, ink, shipped)
    if first:
        settings = with_starting_presets(settings, screen, layout, measure, ink, shipped)
        # A new player's menu (the user, 2026-12-27), its questions first (2026-12-28).
        settings = replace(
            settings, simple_menu=True, setup_due=True, news_seen=NEWEST
        )  # nothing is new to them
    return settings


def with_starting_presets(settings, screen, layout, measure, ink, folder=None):
    """The settings with TurboHUD's starting presets (presets.starting_for in `folder`, assets/presets)
    for `screen` (x, y, width, height), with their names, Load by itself choices, HUD styles and fonts,
    where the player has no preset yet (asked for by the user on 2026-11-20). Those made for the screen's
    size as they are, else the nearest size's fitted to it and their sections moved apart where fitting
    made them overlap (presets.spread_out). Unchanged without a file."""
    from turbohud.core import presets, simple

    if settings.presets:
        return settings
    found = presets.starting_for(screen[2:], folder or asset_path('presets'))
    if found is None:
        return settings
    size, kept, names, auto, styles, fonts = found
    sections = {section.name: section for section in layout}
    fitted = {}
    for number, places in kept.items():
        if tuple(size) != tuple(screen[2:]):
            made = places
            places = presets.fit_layout(places, size, screen[2:], sections, measure, ink)
            places = presets.spread_out(places, made, screen[2:])
        places = presets.absolute(presets.on_screen(places, screen[2:]), screen)
        places, _left = simple.parted(places, (), [tuple(screen)])  # none on another from the start
        fitted[number] = presets.kept_sections(places, sections)
    log.info('first start: presets %s, made for %dx%d', ', '.join(map(str, sorted(fitted))), *size)
    return replace(
        settings,
        presets=fitted,
        preset_names={**names, **settings.preset_names},
        preset_keys=usual_keys(fitted),
        auto_presets=settings.auto_presets or auto,
        preset_styles={**styles, **settings.preset_styles},
        preset_fonts={**fonts, **settings.preset_fonts},
    )


def asset_path(name, bundle=None):
    """A file from assets/: next to the source, or inside the bundled app, whose folder
    PyInstaller gives as sys._MEIPASS."""
    bundle = getattr(sys, '_MEIPASS', None) if bundle is None else bundle
    return Path(bundle or Path(__file__).resolve().parents[1]) / 'assets' / name


def wants_tsu_started(args, settings, live):
    """Whether TurboHUD asks Steam to start TSU now (Start TSU with TurboHUD): the option on, TSU read
    live here, and started by the player, not at login (install.LOGIN_FLAG) nor for a test."""
    login = getattr(args, 'login', False)
    return bool(
        settings.start_tsu and live is not None and not login and getattr(args, 'seconds', None) is None
    )


def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog='TurboHUD', description='A HUD overlay for Turbo Sliders Unlimited.'
    )
    parser.add_argument('--version', action='version', version=f'TurboHUD {__version__}')
    parser.add_argument(
        '--move',
        action='store_true',
        help='start in move mode instead of locked (or switch a running TurboHUD to it)',
    )
    commands = parser.add_mutually_exclusive_group()
    commands.add_argument(
        '--toggle', action='store_true', help='switch a running TurboHUD\'s move mode on or off'
    )
    commands.add_argument('--lock', action='store_true', help='end a running TurboHUD\'s move mode')
    commands.add_argument(
        '--settings', action='store_true', help='open a running TurboHUD\'s settings window'
    )
    commands.add_argument(
        '--preset',
        type=preset_key,
        choices=PRESET_KEYS,
        help='load the layout with this key (Ctrl+Shift+0 to 9) in a running TurboHUD',
    )
    commands.add_argument(
        '--standings',
        action='store_true',
        help="switch a running TurboHUD's Standings to its narrow view or back",
    )
    commands.add_argument(
        '--director', action='store_true', help="switch a running TurboHUD's auto director on or off"
    )
    commands.add_argument('--quit', action='store_true', help='quit a running TurboHUD')
    parser.add_argument(
        '--launch-option',
        action='store_true',
        help="Linux: print the line for TSU's launch options in Steam (live race data)",
    )
    parser.add_argument(
        '--install',
        action='store_true',
        help='offer to install this TurboHUD (also after Don\'t ask again)',
    )
    parser.add_argument(
        '--uninstall',
        action='store_true',
        help='uninstall the installed TurboHUD, after asking (quits a running one first)',
    )
    parser.add_argument('--seconds', type=float, help='quit after this many seconds (for tests)')
    # Given by the start at login (core.install.LOGIN_FLAG): Start TSU with TurboHUD waits for a start by hand.
    parser.add_argument('--login', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.seconds is not None and args.seconds <= 0:
        parser.error('--seconds must be positive')
    return args


LOCK_FILE = 'turbohud.lock'


def single_instance(folder):
    """The lock that lets only one TurboHUD run at a time for this user (asked for by the user on
    2026-11-13: a second copy could be started; it also covers a command socket that does not answer),
    or None where another TurboHUD holds it. A lock left by a TurboHUD that is gone
    (its process no longer runs) is taken over."""
    from PySide6.QtCore import QLockFile

    try:
        Path(folder).mkdir(parents=True, exist_ok=True)
    except OSError:
        pass  # QLockFile then fails: run anyway rather than not at all
    lock = QLockFile(str(Path(folder) / LOCK_FILE))
    lock.setStaleLockTime(0)  # stale only when its process is gone, however long it ran
    if lock.tryLock(0):
        return lock
    if lock.error() == QLockFile.LockFailedError:
        return None
    return _NoLock()  # the folder cannot be written to: no lock, but TurboHUD still starts


class _NoLock:
    def unlock(self):
        pass


ALREADY_RUNNING = (
    'TurboHUD is already running. Its icon in the system tray (Mac: the menu bar) has its menu; '
    'Ctrl+Shift+L switches move mode (Windows, Mac).'
)


def already_running():
    """Tell that TurboHUD runs already: in the terminal, and in a window (a started app has no
    terminal)."""
    if sys.stderr:
        print(ALREADY_RUNNING, file=sys.stderr)
    from PySide6.QtWidgets import QApplication, QMessageBox

    app = QApplication.instance() or QApplication([])
    QMessageBox.information(None, 'TurboHUD', ALREADY_RUNNING)
    del app


ABOUT_CREDIT = 'TurboHUD by CyberPunkk42'
ABOUT_COPYRIGHT = 'Copyright © 2026 CyberPunkk42'
ABOUT_LICENCE = (
    'Free software under the GNU General Public License version 3, with additional terms '
    '(Notice.txt in the download); it comes with no warranty.'
)
SOURCE_URL = 'https://github.com/CyberPunkk42/TurboHUD'
DISCORD_NAME = 'CyberPunk_42'  # the owner's there, not spelled as on GitHub


def about_text(version):
    """What About shows (asked for by the user on 2026-11-13): the app's name and version (rich
    text). Run from the source folder the version is 'dev'. Also its legal notices: the credit and
    copyright that every copy and changed version keeps (NOTICE.md, GPL-3.0 section 7(b), asked for
    by the user on 2026-12-05), the licence, no warranty, and where the source is (section 5(d))."""
    shown = 'development (run from source)' if version == 'dev' else version
    return (
        '<p><b style="font-size: 16pt">TurboHUD</b></p>'
        f'<p>Version {shown}</p>'
        '<p>A HUD overlay for Turbo Sliders Unlimited.</p>'
        f'<p>{ABOUT_CREDIT}<br>{ABOUT_COPYRIGHT}</p>'
        f'<p><small>{ABOUT_LICENCE}<br>Source code, licence and credits: {SOURCE_URL}</small></p>'
    )


def report_text(others=()):
    """What Report a problem says (asked for by the user on 2026-12-30): the logs go to the owner on Discord, by the
    player; TurboHUD sends nothing, and not on GitHub, as its issues are public and a log can hold player names.
    `others`: the names of the logs there beside TurboHUD's own (the reader's or the probe's)."""
    also = ''.join(f'<br>Please add <b>{name}</b> too.' for name in others)
    return (
        f'<p><b>Send the log to {DISCORD_NAME} on Discord</b></p>'
        '<p>Say what you did and what you saw, and send this file as a direct message:</p>'
        f'<p><b>{LOG_FILE}</b><br>Started TurboHUD again since the problem? Then send <b>{PREVIOUS_LOG_FILE}</b>.{also}</p>'
        '<p><small>The log can hold player names, so do not post it in public. TurboHUD sends nothing by itself.</small></p>'
    )


def setup_log(folder):
    """Log to the terminal and to turbohud.log in the settings folder, new each run; the run before's is kept as
    turbohud-previous.log, so a player who started TurboHUD again after a problem still has it (2026-12-30)."""
    handlers = [logging.StreamHandler()] if sys.stderr else []  # a windowed app has no terminal
    try:
        folder.mkdir(parents=True, exist_ok=True)
        # None yet, or held by another program: this run's log goes on without it.
        with contextlib.suppress(OSError):
            os.replace(folder / LOG_FILE, folder / PREVIOUS_LOG_FILE)
        handlers.append(logging.FileHandler(folder / LOG_FILE, mode='w', encoding='utf-8'))
    except OSError:
        pass  # the terminal still gets the log
    logging.basicConfig(
        level=logging.INFO, format='[%(asctime)s] %(message)s', datefmt='%H:%M:%S', handlers=handlers
    )


def one_window_wanted(native, environ=os.environ):
    """Whether the sections are drawn in one window per screen while locked: where the
    platform's Native says it works (the Mac), unless TURBOHUD_ONE_WINDOW=0 turns it off."""
    return bool(getattr(native, 'one_window', False)) and environ.get('TURBOHUD_ONE_WINDOW', '1') != '0'


def own_layout_parts(state):
    """(sections, font size, font family) of a layout state (the app's layout_state: also the presets, the
    preset fonts, the HUD style and the preset styles): what leaving the design screen brings back. It took
    the state as five parts after it had grown to seven, so leaving failed, and locking from the design screen
    stopped half-way (reported by the user on 2026-12-10: the HUD could not be locked after designing)."""
    sections, _presets, font_size, family, *_rest = state
    return sections, font_size, family


def taken_note(lock_keys, lock_key='Ctrl+Shift+L', taken_by='another program (AMD Software?)'):
    """What the tooltip and the log say where another program has Ctrl+Shift+L (AMD Software
    does; on Hyprland another bind) and the second key works instead; None where Ctrl+Shift+L
    works or neither does."""
    if not lock_keys or lock_key in lock_keys:
        return None
    return f'{lock_key} is taken by {taken_by}: {lock_keys[0]} switches move mode'


def tray_text(status, warning=None):
    """The tray icon's tooltip: what TurboHUD is doing, and a warning if there is one."""
    return f'TurboHUD - {status}' + (f'\n{warning}' if warning else '')


def start_live_race(platform=sys.platform):
    """Start reading TSU's race: on Linux through the memory probe (TSU started from Steam
    with the launch option), on the Mac through a reader in TSU's CrossOver bottle, on
    Windows through the Rust reader started beside TSU (or, where it is missing, read from
    TurboHUD itself in Python). None elsewhere, where the HUD keeps its session clock."""
    if platform == 'darwin':
        from turbohud.tsu.bottle import Bottle
        from turbohud.tsu.client import LiveRace

        bottle = Bottle()
        live = LiveRace(
            connect=bottle.connect,
            close=bottle.close,
            warning=lambda: bottle.warning,
            tsu_data=bottle.tsu_data,
        )
        way = 'a reader in the CrossOver bottle'
    elif platform.startswith('linux'):
        from turbohud.tsu.client import LiveRace

        live = LiveRace()
        way = 'the memory probe'
    elif platform == 'win32':
        from turbohud.tsu.bottle import LocalReader, rust_reader
        from turbohud.tsu.client import LiveRace

        if rust_reader().exists():
            reader = LocalReader()
            live = LiveRace(connect=reader.connect, close=reader.close, tsu_data=reader.tsu_data)
            way = 'the Rust reader'
        else:
            from turbohud.tsu import winmemory

            live = LiveRace(connect=winmemory.connect, tsu_data=winmemory.tsu_data)
            way = 'TurboHUD itself (the Rust reader is missing: Python)'
    else:
        return None
    live.start()
    log.info('reading TSU live through %s', way)
    return live


def listen_for_commands(app, on_command, path=None):
    """Answer commands from turbohud.control on its socket (Windows: its named pipe, only the user's
    own programs may open it); True if listening."""
    from PySide6.QtNetwork import QLocalServer

    from turbohud import control

    path = path or control.control_path()
    pipe = str(path).startswith(control.PIPES)
    if not pipe:
        try:
            control.prepare_folder(path)
        except OSError as error:
            log.info('no command socket: %s', error)
            return False
        QLocalServer.removeServer(str(path))  # left behind by a TurboHUD that is gone (none answered)
    server = QLocalServer(app)
    if pipe:
        server.setSocketOptions(QLocalServer.UserAccessOption)
    if not server.listen(str(path)):
        log.info('no command socket: %s', server.errorString())
        return False

    def connected():
        conn = server.nextPendingConnection()

        def read():
            if not conn.canReadLine():
                return
            command = bytes(conn.readLine()).decode('utf-8', 'replace').strip()
            conn.write((on_command(command) + '\n').encode())
            conn.flush()
            conn.disconnectFromServer()

        conn.readyRead.connect(read)
        conn.disconnected.connect(conn.deleteLater)

    server.newConnection.connect(connected)
    app.aboutToQuit.connect(server.close)
    return True


KEY_ACCESS_TITLE = 'TurboHUD cannot press keys in TSU'
KEY_ACCESS_NOTE = (
    'No Accessibility permission: TSU\'s own HUD stays and the auto director cannot turn the camera. Allow'
    ' TurboHUD in System Settings > Privacy & Security > Accessibility, then start TurboHUD again (after an'
    ' update, remove TurboHUD there with – and add it again).'
)
KEY_ACCESS_CLICK = ' Click here to open it.'  # after KEY_ACCESS_NOTE in the notice


class KeyAccessWarning:
    """The Mac: says once a session, in the menu bar and the log, that macOS refuses TurboHUD's key presses and
    clicks for TSU (asked for by the user on 2026-12-11: after an update the permission no longer counted, and
    only the log said why TSU's HUD stayed and the camera did not turn). `allowed()`: whether the system lets
    TurboHUD press keys (None where it has no such check); `warn()`: tells the player."""

    def __init__(self, allowed, warn):
        self.allowed = allowed
        self.warn = warn
        self.warned = False

    def wrap(self, action):
        """`action` (a press or a click, True if it went out) that warns when it does not go out for lack of the
        permission; None stays None (the system cannot press), and so does an action where nothing is checked."""
        if action is None or self.allowed is None:
            return action

        def wrapped(*args):
            done = action(*args)
            if not done and not self.warned and self.allowed() is False:
                self.warned = True
                self.warn()
            return done

        return wrapped


def start_message(lock_key=None, tray_name='tray'):
    """What the tray icon says at a start (asked for by the user on 2026-12-05: TurboHUD opens no
    window, so a start looked like nothing happened)."""
    where = 'menu bar' if tray_name == 'menu bar' else 'tray'
    text = f'Its icon in the {where} has the menu.'
    return text + (f' {lock_key} switches move mode.' if lock_key else '')


def qt_app():
    """(the one QApplication, the platform chosen for it or None): made on the platform TurboHUD wants
    (overlay.choose_platform), or the one made already, at this start, for the update question (ask_update):
    Qt allows one a process."""
    from PySide6.QtCore import qInstallMessageHandler
    from PySide6.QtWidgets import QApplication

    existing = QApplication.instance()
    if existing is not None:
        return existing, None
    from turbohud.overlay import choose_platform

    qInstallMessageHandler(qt_message_hook(Told()))
    platform = choose_platform()
    if platform is not None:
        os.environ['QT_QPA_PLATFORM'] = platform
    return QApplication([sys.argv[0]]), platform


def install_places():
    """The install folder and launchers of this system (core.install), and the built app this runs
    from (None from the source folder)."""
    from turbohud.core import install

    return install.places(), install.bundle_of()


def installed_instead(args, installed, version=__version__):
    """Whether this TurboHUD, which would offer to install, starts the installed one instead: that one
    is the same version or newer, and --install did not ask for the window (asked for by the user on
    2026-12-05: a double-click on the download simply runs TurboHUD once it is installed)."""
    from turbohud.core import install

    return not args.install and install.runs_installed_instead(installed, version)


def uninstall_text(where, steam_line=None):
    """What the uninstall window says first (rich text)."""
    entry = {
        'windows': 'its Start menu shortcut, its entry in Settings > Apps',
        'linux': 'its app menu entry',
    }
    text = (
        f'<p>Remove TurboHUD from <code>{escape(str(where.folder))}</code>, with {escape(entry.get(where.system, ""))}'
        f'{" and " if where.system in entry else ""}its start at login?</p>'
        '<p>Your own things stay, unless you tick them below.</p>'
    )
    if steam_line:
        text += (
            "<p>Then clear TSU's Launch Options in Steam (right-click Turbo Sliders Unlimited &gt; Properties "
            '&gt; General): with this line there, Steam cannot start the game once TurboHUD is gone:</p>'
            f'<p><code>{escape(steam_line)}</code></p>'
        )
    return text


def uninstalled_text(settings_folder, remove):
    """What it says once done: what stays, and where."""
    from turbohud.overlay.install_window import REMOVE_CHOICES

    stay = [label for part, label, _about in REMOVE_CHOICES if part not in remove]
    if not stay:
        return UNINSTALLED
    return f'{UNINSTALLED}\n\nStill in {settings_folder}:\n' + '\n'.join(f'- {label}' for label in stay)


def confirm_uninstall(where, native, settings_folder, window_class=None):
    """Ask before uninstalling: None (cancelled), or which of the player's own things go too (install.REMOVABLE)."""
    from PySide6.QtWidgets import QDialog

    from turbohud.overlay.install_window import UninstallWindow, show_on_main

    steam = launch_option(frozen=True, executable=where.program) if where.system == 'linux' else None
    window = (window_class or UninstallWindow)(uninstall_text(where, steam), settings_folder)
    show_on_main(window, native)  # not on whichever screen has the focus, as the install window
    return window.chosen() if window.exec() == QDialog.Accepted else None


def uninstall_now(where, native, settings_folder, remove):
    """Uninstall (the folders go once this TurboHUD has quit) and say so. Whether it was."""
    from PySide6.QtWidgets import QMessageBox

    from turbohud.core import install
    from turbohud.overlay.dialogs import warn
    from turbohud.overlay.install_window import show_on_main

    try:
        kept = install.uninstall(where, settings_folder=settings_folder, remove=remove)
    except (install.InstallError, OSError) as error:
        log.warning('uninstall failed: %s', error)
        warn(None, native, f'TurboHUD could not be uninstalled: {error}')
        return False
    log.info(
        'uninstalled from %s, with: %s; files kept: %d: quitting',
        where.folder,
        ', '.join(sorted(remove)) or 'nothing else',
        len(kept),
    )
    box = QMessageBox(
        QMessageBox.Information, 'TurboHUD', uninstalled_text(settings_folder, remove), QMessageBox.Ok
    )
    show_on_main(box, native)
    box.exec()
    return True


def ask_and_install(settings, settings_path, native, icon, where, bundle, window_class=None, installed=False):
    """Show the install window and install where the player says so: (settings, the installed
    program to start in place of this one, or None to go on here). `installed`: the installed
    version, when already asked (None: none installed)."""
    from PySide6.QtWidgets import QMessageBox

    from turbohud.core import install
    from turbohud.overlay.dialogs import on_top

    if window_class is None:
        from turbohud.overlay.install_window import InstallWindow as window_class
    if installed is False:
        installed = install.installed_version(where)
    option = launch_option(frozen=True, executable=where.program) if where.system == 'linux' else None

    def do_install(choice, parent=None, progress=None):
        # Run by the window, which shows the copy's progress and then that it is installed.
        try:
            kept = install.install(bundle, where, progress=progress)
        except install.InstallError as error:
            log.warning('install failed: %s', error)
            QMessageBox.warning(
                parent, 'TurboHUD', f'TurboHUD could not be installed: {error}.\n\nIt runs from here.'
            )
            return None
        log.info(
            'installed %s in %s%s', __version__, where.folder, f', kept {", ".join(kept)}' if kept else ''
        )
        if where.system == 'windows' and not install.add_apps_entry(where, __version__):
            log.warning('install: not listed in Settings > Apps')
        if choice.launcher and not install.add_launcher(where):
            log.warning('install: no launcher made at %s', where.launcher)
        # Written again when on: an entry from before carries no LOGIN_FLAG, and TSU would start at login.
        if (choice.login or install.starts_at_login(where)) and not install.set_start_at_login(
            where, choice.login
        ):
            log.warning('install: start at login not changed')
        return where.program

    window = window_class(
        __version__,
        bundle,
        where,
        installed,
        option,
        install.starts_at_login(where),
        installer=do_install,
        # Ticked for a first install, so every player sees it; an update shows what they chose.
        start_tsu=settings.start_tsu or not installed,
    )
    window.setWindowIcon(icon)
    window.show_centred(native)
    on_top(window, native).exec()
    choice = window.choice()
    if choice.install and choice.start_tsu != settings.start_tsu:
        settings = replace(settings, start_tsu=choice.start_tsu)
        save_settings(settings_path, settings)
        log.info('install: start TSU with TurboHUD %s', 'on' if choice.start_tsu else 'off')
    if not choice.install:
        log.info('install: run from %s%s', bundle, '' if choice.ask_again else ", don't ask again")
        if choice.ask_again != settings.ask_install:
            settings = replace(settings, ask_install=choice.ask_again)
            save_settings(settings_path, settings)
        return settings, None
    return settings, window.program


def run(args, folder):
    import PySide6
    from PySide6.QtCore import QEvent, QFile, QObject, QStandardPaths, Qt, QTimer, QUrl, Signal
    from PySide6.QtGui import QAction, QDesktopServices, QFontDatabase, QGuiApplication, QIcon
    from PySide6.QtWidgets import (
        QAbstractItemView,
        QAbstractSpinBox,
        QApplication,
        QComboBox,
        QLineEdit,
        QMenu,
        QMessageBox,
        QSystemTrayIcon,
    )

    from turbohud.core import presets as layout_presets
    from turbohud.core import simple
    from turbohud.core.flagstack import blue_shown, combined
    from turbohud.core.fonts import (
        add_font_file,
        all_font_files,
        font_filter,
        fonts_folder,
        ready_fonts_folder,
    )
    from turbohud.core.hud import (
        CLOCK_SECTIONS,
        FONT_SIZES,
        LEGACY_SECTIONS,
        NO_COLOUR_CHOICE,
        OFF_AT_FIRST,
        RACE_SECTIONS,
        FramePacer,
        FrameTimes,
        GroupMover,
        LayoutHistory,
        Settled,
        back_in_frame,
        below,
        centred,
        colour_blind_for,
        drawing_place,
        first_launch,
        grid_screen,
        has_tint,
        inside,
        kept_panel_place,
        legacy_for,
        local_time_rows,
        main_screen,
        nudge,
        off_where_left_out,
        panel_place,
        place_numbers,
        points_section,
        pulled_along,
        screen_of,
        session_rows,
        slow_frame_after,
        speed_section,
        text_box,
        typed_place,
    )
    from turbohud.core.hud import players_section as nearby_section
    from turbohud.core.rev_colours import OWN_PALETTE, rev_colours_of, speed_colours
    from turbohud.core.setup import CHANGE, DRAG, ESSENTIAL, LOCK, NO_TOUR, sections_for, tour_after
    from turbohud.core.styles import (
        BROADCAST2_BAR,
        BROADCAST_BAR,
        CARD_STYLES,
        COCKPIT_LAPS,
        COCKPIT_LIST,
        COCKPIT_RING,
        LIST_LAYOUTS,
        LIVE_BATTLE_STYLES,
        MINIMAL_SPEED,
        TURBO_LAID,
        card_room_height,
        card_rows,
        list_with_lap,
        needs_card_room,
        set_style_colours,
        set_tint_strength,
        speed_contents,
        split_head,
        times_contents,
        turbo_contents,
    )
    from turbohud.hud.graphs import board_height
    from turbohud.hud.painter import (
        cached_images,
        files_of,
        global_family,
        load_font_files,
        name_tag,
        set_family,
        text_ink,
        text_width,
        use_game_cars,
        use_game_flags,
    )
    from turbohud.hud.pictures import forget_images, image_size, read_image, set_images_folder
    from turbohud.overlay import (
        DIRECTOR_KEY,
        HOTKEY_DIRECTOR,
        HOTKEY_LOCK,
        HOTKEY_LOCK_BACKUP,
        HOTKEY_PRESETS,
        HOTKEY_QUIT,
        HOTKEY_STANDINGS,
        LOCK_KEY,
        STANDINGS_KEY,
        native_for,
    )
    from turbohud.overlay.dialogs import ask_delete_images, ask_packed, on_top, open_path, save_path, warn
    from turbohud.overlay.install_window import show_on_main
    from turbohud.overlay.layouts_window import NEW_LAYOUT
    from turbohud.overlay.news_window import NewsWindow
    from turbohud.overlay.section_bar import SectionBar
    from turbohud.overlay.settings_window import SettingsWindow
    from turbohud.overlay.window import (
        DESIGN_LABEL_ROOM,
        CoverWindow,
        DesignFrame,
        GridWindow,
        GroupTints,
        HintWindow,
        HudCanvases,
        MovePanel,
        SectionWindow,
        design_label,
        free_hidden,
        window_flags,
    )

    app, platform = qt_app()
    if platform is not None:
        log.info('Wayland without Hyprland: running through XWayland, where staying on top works')
    app.setApplicationName('TurboHUD')
    app.setQuitOnLastWindowClosed(False)
    icon = QIcon(str(asset_path(ICON)))
    if icon.isNull():
        log.warning('icon not found: %s', asset_path(ICON))
    app.setWindowIcon(icon)
    native = native_for()()
    native.prepare_app()
    path = folder / SETTINGS_FILE
    settings = load_settings(path)
    set_tint_strength(settings.tint_strength)  # every section's tint and panel drawn at it
    set_style_colours(settings.style_colours)  # and each HUD style in the colours chosen for it
    log.info(
        'TurboHUD %s on %s, Python %s, PySide6 %s',
        __version__,
        native.name,
        sys.version.split()[0],
        PySide6.__version__,
    )
    log.info('Qt platform: %s', QGuiApplication.platformName())
    from turbohud.core import install

    where, bundle = install_places()
    installed_copy = install.is_installed(bundle, where)
    if args.uninstall:  # from a terminal, or Windows' Settings > Apps: no HUD, only this
        if where is None or not install.is_installed_somewhere(where):
            log.info('--uninstall: no installed TurboHUD')
            warn(None, native, f'No installed TurboHUD in {where.folder if where else "this system"}.')
            return 1
        remove = confirm_uninstall(where, native, folder)
        if remove is None:
            return 0
        return 0 if uninstall_now(where, native, folder, remove) else 1
    if args.install and bundle is None:
        log.info('--install: only the built TurboHUD installs, not the source folder')
    if args.seconds is None and install.offer_wanted(bundle, where, settings.ask_install, args.install):
        installed = install.installed_version(where)
        if installed_instead(args, installed):
            log.info('TurboHUD %s is installed in %s: it starts instead', installed, where.folder)
            return where.program  # main() starts it once this one has let go of its lock
        settings, program = ask_and_install(settings, path, native, icon, where, bundle, installed=installed)
        if program is not None:
            # Installed: this copy quits and nothing starts; the player starts TurboHUD (and with it TSU) from
            # the Start menu when they want (asked for by the user on 2026-12-06: starting both felt forced).
            log.info('installed: TurboHUD starts when the player starts it')
            return 0

    live = start_live_race()
    from turbohud.core.start_game import start_tsu, tsu_running

    started_tsu = False  # TSU and TurboHUD go together this session (Start TSU with TurboHUD): quit with it
    if wants_tsu_started(args, settings, live):
        if tsu_running(install.system()):
            # Started again while TSU runs (the user, 2026-12-06: Steam was asked to start it a second time).
            log.info('start TSU: TSU is already running')
            started_tsu = True
        else:
            started_tsu = start_tsu(install.system(), lambda link: QDesktopServices.openUrl(QUrl(link)))
    pad = None
    rumble = None  # the controllers' motors (turbohud.tsu.rumble)
    contacts = None  # its hits on other cars (core.rumble.Contacts)
    soccer_feel = None  # and a Soccer match's (core.rumble.SoccerFeel)
    narrow_button = None  # the controller button for the Standings' narrow view, where a controller is read
    names_button = None  # and the one for the names above the cars
    layout_buttons = {}  # 'back' and 'next' -> the ones that step through the reachable layouts
    names_key_timer = QTimer()  # looks at the names above the cars' keyboard key (watch_names_key)
    names_key = None  # its presses (controller.KeyPress)
    button_timer = QTimer()  # looks for its presses (watch_narrow_button)
    track_map = None  # the live race's TrackMap, for Relearn
    saved_laps = None  # and its SavedLaps
    arena_map = None  # and its ArenaMap
    from turbohud.core.race import SessionPresets, StandingsRoom, format_time
    from turbohud.core.settings import watched_mode

    session_presets = SessionPresets()  # the preset each kind of event loads this session
    key_note = None  # the tooltip's warning once macOS refused TurboHUD's keys (KeyAccessWarning)
    message_shown = [None]  # the tray's last notice: 'key access' or None (start_message)

    def warn_key_access():
        nonlocal key_note
        key_note = KEY_ACCESS_NOTE
        log.warning('%s: %s', KEY_ACCESS_TITLE, KEY_ACCESS_NOTE)
        if tray.isVisible() and tray.supportsMessages():
            tray.showMessage(KEY_ACCESS_TITLE, KEY_ACCESS_NOTE + KEY_ACCESS_CLICK, icon, 15000)
            message_shown[0] = 'key access'  # a click on it opens Accessibility (show_key_access)

    def show_key_access():
        """The Mac: System Settings at Accessibility and TurboHUD in Finder (Native.show_key_access), from the Race
        page's button or a click on the notice."""
        opener = getattr(native, 'show_key_access', None)
        if opener is not None:
            opener()

    key_access = KeyAccessWarning(getattr(native, 'key_access', None), warn_key_access)
    # The player's own keys in TSU, for the keys TurboHUD presses there (core.tsu_keys).
    player_keys = PlayerKeys(live.tsu_data if live is not None else lambda: None)
    # Presses Space, or the player's own key for it, once an event to hide TSU's own HUD (core.native_hud); only where the system can.
    native_hud = NativeHudHider(
        key_access.wrap(getattr(native, 'press_space', None)),
        getattr(native, 'tsu_in_front', None),
        key_access.wrap(getattr(native, 'click', None)),
        press_key=key_access.wrap(getattr(native, 'press_key', None)),
        find_key=player_keys.hud_key,
    )

    def directing():
        """Whether the auto director is on, and TurboHUD may control the camera at all."""
        return settings.auto_director and settings.camera_control

    def click_wanted():
        """Whether a click on a driver in the Standings may turn the camera to them."""
        return settings.click_to_watch and settings.camera_control and live is not None and director.available

    def ask_key_access(clicked=False):
        """The Mac: macOS posts TurboHUD's keys (Space, the auto director's, the camera's) and its click only with the Accessibility
        permission. Asked for as any of these is on, at the start or when turned on, so that the system's window
        does not come on the grid."""
        ask = getattr(native, 'ask_key_access', None)
        if (
            ask is not None
            and live is not None
            and (
                clicked
                or settings.hide_tsu_hud
                or settings.camera_control
                and (
                    settings.auto_director
                    or settings.spectating_camera != NO_CAMERA
                    or settings.recording_camera != NO_CAMERA
                    or settings.soccer_camera != NO_CAMERA
                    or any(camera != NO_CAMERA for camera in settings.preset_cameras.values())
                )
            )
        ):
            given = ask()
            log.info('key presses for TSU: Accessibility permission %s', 'given' if given else 'asked for')

    ask_key_access()
    # While spectating or in a replay, turns TSU's camera to the battles with its own keys (core.director); where the system can.
    director = AutoDirector(
        key_access.wrap(getattr(native, 'press_key', None)),
        getattr(native, 'tsu_in_front', None),
        click=key_access.wrap(getattr(native, 'click', None)),
        find_pairs=player_keys.car_pairs,
    )
    # TSU's camera as the player begins to spectate or a recording begins (core.watch_camera).
    watch_camera = WatchCamera(director.press, director.tsu_in_front, find_key=player_keys.camera_key)
    cover_window = (
        None  # the director's black cover over TSU (overlay.window.CoverWindow), made when first needed
    )
    hints = Hints(settings.hints_known)
    # Not on Hyprland, where a window that opens takes the focus from TSU.
    layout_said = LayoutName()  # the layout just loaded, on the same line
    rockets_news, rockets_line = (
        RocketsNews(),
        LayoutName(),
    )  # what boosters and missiles the event has, on it too
    race_summary, summary_line = RaceSummary(), LayoutName()  # how the player's race went
    tour_said = LayoutName()  # the tutorial's: how the menu comes back, once locked
    hints_possible = live is not None and not getattr(native, 'keeps_labels_open', False)
    hint_said = (None, '')  # the hint on screen and its text: TSU's key is looked up once a hint
    hint_window = None  # overlay.window.HintWindow, made when first needed
    # The names above the cars (core.carnames), where the system can say where TSU's picture is (Windows).
    car_names = None
    if live is not None and hasattr(native, 'game_area'):
        if sys.platform == 'win32':
            from turbohud.overlay.name_windows import CarNames

            car_names = CarNames(lambda: names_shown())
        else:  # the Mac
            from turbohud.overlay.name_canvas import CarNames

            car_names = CarNames(lambda: names_shown(), native)
    standings_room = StandingsRoom()  # what the Standings' optional columns need to know of the drivers
    if live is not None:
        from turbohud.core.arrows import PointsChanges, PositionArrows
        from turbohud.core.battle import Battles
        from turbohud.core.fastest import FastestLaps
        from turbohud.core.flagalerts import FlagAlerts, FlagFeed
        from turbohud.core.leader import LeadChanges
        from turbohud.core.pedalgraph import PedalTrace
        from turbohud.core.race import (
            RACING,
            DeltaBar,
            EventModes,
            LapReader,
            RaceStarts,
            Radar,
            Retirements,
            ShortcutPenalties,
            Standings,
            SteeringValues,
            YellowFlags,
            carried_flags,
            name_labels,
            on_grid,
            poses_of,
            race_sections,
            standings_section,
            status_text,
            with_local_time,
        )
        from turbohud.core.watched import SteadyWatched, WatchedDriver, kept_while_turning

        layout = RACE_SECTIONS + IMAGE_SECTIONS
        # The controller itself, for pedal and steering bars finer than TSU's thirds: the Linux joystick
        # interface, or on Windows XInput (asked for by the user on 2026-11-29) and the Steam Controller's own
        # reports; on the Mac SDL, on the rumble's thread (below).
        # Not `combined`: in run() that is the flags' one (turbohud.core.flagstack).
        from turbohud.tsu.controller import combined as with_pad
        from turbohud.tsu.controller import steered

        if sys.platform.startswith('linux'):
            from turbohud.tsu.controller import Pad

            pad = Pad()
            pad.start()
        elif sys.platform == 'win32':
            from turbohud.tsu.controller import Pads
            from turbohud.tsu.steampad import SteamPad
            from turbohud.tsu.xinput import XInputPad

            pad = Pads(XInputPad(), SteamPad())
            pad.start()
        if pad is not None:
            from turbohud.tsu.controller import NarrowButton, button_label

            narrow_button = NarrowButton(pad, settings.narrow_button)
            names_button = NarrowButton(pad, settings.names_button)
            layout_buttons = {
                'back': NarrowButton(pad, settings.layout_back_button),
                'next': NarrowButton(pad, settings.layout_next_button),
            }
        from turbohud.core.rumble import Contacts, Feel, SoccerFeel
        from turbohud.core.trackmap import TrackMap
        from turbohud.tsu.rumble import Rumble

        rumble = Rumble(Feel(settings.rumble_strength))
        contacts = Contacts(rumble.feel)
        soccer_feel = SoccerFeel(rumble.feel)
        if not rumble.available:
            log.info('rumble: no SDL library')
        elif sys.platform == 'darwin':
            from turbohud.tsu.controller import NarrowButton, button_label

            pad = rumble.pad
            rumble.listen(True)
            narrow_button = NarrowButton(pad, settings.narrow_button)
            names_button = NarrowButton(pad, settings.names_button)
            layout_buttons = {
                'back': NarrowButton(pad, settings.layout_back_button),
                'next': NarrowButton(pad, settings.layout_next_button),
            }
        standings = Standings()
        radar = Radar()
        pitch_motion = PitchMotion()
        delta_bar = DeltaBar()
        yellow_flags = YellowFlags()
        shortcut_penalties = (
            ShortcutPenalties()
        )  # not `shortcuts`: that name holds whether the hotkeys are there
        track_map = TrackMap(settings.map_others, folder)  # learnt tracks beside the settings
        saved_laps = SavedLaps(folder)  # the best laps kept for the delta, beside the settings
        arena_map = ArenaMap(folder)  # the arenas learnt, beside the settings too
        race_starts = RaceStarts()
        event_modes = EventModes()
        retirements = Retirements()
        lead_changes = LeadChanges()
        lead_changes.final_lap = settings.final_lap
        fastest_laps = FastestLaps()
        flag_alerts, flag_feed = FlagAlerts(), FlagFeed()
        battles = Battles()
        position_arrows = PositionArrows()  # the Standings' overtake arrows
        class_order = ClassOrder()  # which class is on top in the Standings
        grid_places = GridPlaces()  # for the Standings' +/- column
        hotlap_sectors = HotlapSectors()  # and its Sectors column
        points_changes = PointsChanges()  # when the Standings' points came, for their transition
        # The Standings' three-letter codes, the user's own first: TurboMetrics' list, read only (core.codes).
        codes_folder = turbometrics_folder(QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation))
        driver_codes = DriverCodes(codes_folder / CODES_FILE if codes_folder else None)
        steady_watched = (
            SteadyWatched()
        )  # the driver the sections are on while the camera steps from car to car
        watched_before = {}  # WATCHED_KEPT's contents on that driver
        watched_driver = WatchedDriver()  # its options those of the event's section (contents)
        pedal_trace = PedalTrace()
        steering_values = SteeringValues()  # TSU's steering values, by device, for the log

        def contents():
            nonlocal watched_before
            speed = windows.get('speed')
            LapReader.read_gear = settings.gear and speed is not None and speed.wanted
            LapReader.read_steering = settings.steering and speed is not None and speed.wanted
            # The session's standings cost reads only while shown: Session points, or the Standings' Points or Session place column.
            points = windows.get('points')
            LapReader.read_session = (points is not None and points.wanted) or any(
                name in windows
                and windows[name].wanted
                and {'points', SESSION_PLACE} & set(standings_columns(standings_options(settings, name)))
                for name in STANDINGS
            )
            read_frames()  # for the names above the cars, and the radar while it is in the layout
            snapshot = live.snapshot()
            began = race_starts.started(snapshot, time.monotonic())
            if began:
                position_arrows.reset()  # the grid's order is no overtake
                points_changes.reset()
            if began and not locked:
                log.info('a race began: locking')
                set_locked(True)  # move mode forgotten: the race is no time for it
            if session_presets.over(snapshot.status, time.monotonic()):
                event_modes.reset()  # the next session's first event loads its preset, whatever its kind
                show_event()
                log.info('the session is over: presets as Load by itself has them again')
            mode = event_modes.began(snapshot, time.monotonic())
            if mode is not None:
                standings_room.reset()  # its drivers, read below, set the room afresh
                position_arrows.reset()
                points_changes.reset()
                session_presets.began(mode)
                show_event()
                QTimer.singleShot(0, lambda: preset_for_mode(mode))  # after this read is shown
            track_map.others = settings.map_others
            radar.within = settings.radar_seconds
            radar.cone = settings.radar_cone
            # The race leader banner follows the leader only while it is ticked; ticked again, it
            # starts afresh, so a lead change from while it was off is not told late.
            leader = windows.get('leader')
            following = leader is not None and leader.wanted
            if not following:
                lead_changes.reset()
            # The same for the fastest lap banner: ticked again, only a lap from then on is told.
            fastest = windows.get('fastest')
            timing_fastest = fastest is not None and fastest.wanted
            if not timing_fastest:
                fastest_laps.reset()
            alerting = windows.get('flagalert')
            telling_flags = alerting is not None and alerting.wanted
            if not telling_flags:
                flag_alerts.reset()
            feeding = windows.get('flagfeed')
            battle = windows.get('battle')
            watching_battles = battle is not None and battle.wanted
            battles.live = battle is not None and battle.style.name in LIVE_BATTLE_STYLES
            by_director = directing() or click_wanted()
            if not watching_battles and not by_director:
                battles.reset()
            listed = standings_now()  # the Standings of the event now: races' or arena events'
            in_arena = listed == 'arenatimes'
            watched = windows.get('arenawatched' if in_arena else 'watched')
            naming_watched = watched is not None and watched.wanted
            watched_driver.at_once = settings.arena_watched_at_once if in_arena else settings.watched_at_once
            watched_driver.stays = settings.arena_watched_stays if in_arena else settings.watched_stays
            if not naming_watched:
                watched_driver.reset()
            passing = steady_watching(snapshot.state)
            shown = standings_options(settings, listed)
            if snapshot.state is not None:
                saved_laps.update(snapshot.state)
                arena_map.update(snapshot.state)  # also while its section is off: known when it is turned on
            arena = windows.get('arenamap')
            target = saved_laps.lap(settings.delta_against)
            current = race_sections(
                snapshot,
                time.monotonic(),
                settings.speed_unit,
                standings,
                radar,
                track_map,
                settings.blue_seconds,
                delta_bar,
                settings.sector_bars,
                yellow_flags if settings.yellow_flags else None,
                settings.class_tags if shown.classes else (),
                shortcut_penalties,
                shown.clan_tags,
                standings_columns(shown),
                retirements,
                settings.radar_cockpit_only,
                settings.nearby_short,
                lead_changes if following else None,
                battles if watching_battles or by_director else None,
                watched_driver if naming_watched else None,
                compass_sun=settings.compass_sun,
                fastest_laps=fastest_laps if timing_fastest else None,
                flag_alerts=flag_alerts if telling_flags else None,
                flag_feed=flag_feed if feeding is not None and feeding.wanted else None,
                position_arrows=position_arrows if shown.standings_arrows else None,
                leader_row=shown.leader_row,
                best_gap=shown.best_gap,
                points_changes=points_changes,
                driver_codes=driver_codes if shown.driver_codes else None,
                nearby_codes=driver_codes if settings.nearby_codes else None,
                team_tags=shown.team_tags,
                nearby_fuel=settings.nearby_fuel,
                tyre_wear=shown.tyre_wear,
                nearby_tyre_wear=settings.nearby_tyre_wear,
                poses=poses_of(live.names(), time.perf_counter()) if live.on_names is not None else None,
                pitch_motion=pitch_motion,
                points_all=settings.points_all,
                class_order=class_order,
                grid_places=grid_places,
                hotlap_sectors=hotlap_sectors if 'sectors' in standings_columns(shown) else None,
                arena_map=arena_map if arena is not None and arena.wanted else None,
                delta_lap=(target, AGAINST[settings.delta_against][2]) if target else (None, 'best'),
            )
            if 'crosshair' in current:  # in an event: the player's images show
                current.update(dict.fromkeys(IMAGE_NAMES, True))
            if listed != 'laptimes' and 'laptimes' in current:
                current[listed] = current.pop('laptimes')
            if passing:
                current = kept_while_turning(current, watched_before, WATCHED_KEPT)
            else:
                watched_before = {name: current[name] for name in WATCHED_KEPT if name in current}
            if car_names is not None and settings.car_names and snapshot.state is not None:  # no race: none
                tag_cars(snapshot.state.players)
            if not settings.yellow_flags:
                yellow_flags.reset()  # turned on again, it starts afresh
            if pad is not None and 'pedals' in current:
                current['pedals'] = with_pad(current['pedals'], pad.pedals())
            if 'pedals' in current:
                me = next((player.name for player in snapshot.state.players if player.local), None)
                graph = pedal_trace.view(snapshot.state.clock / 10000, me, current['pedals'])
                if graph is not None:
                    current['pedalgraph'] = graph  # in the section's own slot: a PedalView, not rows
            active = current.pop('controller', None)  # not a section: which device TSU has active
            if settings.steering and 'speed' in current:
                game = current.get('steering')
                shown, in_use = steered(game, pad.steering() if pad is not None else None, active)
                if shown is not None:
                    current['steering'] = shown
                if game is not None:  # TSU's own values, by device, for the log
                    line = steering_values.seen(in_use, game, time.monotonic())
                    if line:
                        log.info(line)
            return with_local_time(current, snapshot, time.localtime())

    else:
        layout = CLOCK_SECTIONS

        def contents():
            return {
                'clock': session_rows(time.monotonic() - started),
                'localtime': local_time_rows(time.localtime()),
            }

    def preview():
        """Move mode's preview race (turbohud.core.preview, made once per speed unit); {} if
        it cannot be made."""
        if preview_failed:
            return {}
        try:
            from turbohud.core.preview import preview_sections

            def made(options):
                return preview_sections(
                    str(asset_path('')),
                    settings.speed_unit,
                    settings.gear,
                    settings.sector_bars,
                    options.clan_tags,
                    tuple(standings_columns(options)),
                    settings.radar_cone,
                    options.classes,
                    tuple(settings.class_tags),
                    settings.nearby_short,
                    settings.steering,
                    options.driver_codes,
                    settings.nearby_codes,
                    settings.nearby_fuel,
                    options.tyre_wear,
                    settings.nearby_tyre_wear,
                    options.leader_row,
                    settings.points_all,
                    options.best_gap,
                )

            race, arena = (made(standings_options(settings, name)) for name in STANDINGS)
            facts = race['standingsfacts'] | arena['standingsfacts']  # each made with its own options
            return {**race, 'arenatimes': arena['laptimes'], 'standingsfacts': facts}
        except Exception:
            log.exception('move mode: no preview race')
            preview_failed.append(True)
            return {}

    preview_failed = []
    started = time.monotonic()
    # TSU's own flags, read from the game in the background (a fraction of a second, or
    # nothing when they are kept from before); emoji flags until then.
    game_flags = []  # the folder, once the reading is over (None: none)

    def read_game_flags():
        from turbohud.tsu.gameflags import prepare_flags

        try:
            game_flags.append(prepare_flags(folder))
        except Exception:
            log.exception('flags: not read from the game')
            game_flags.append(None)

        # Then TSU's cars from above, for the Pit stop section (about 2 s, once for each version of the game).
        from turbohud.tsu.gamecars import prepare_cars

        try:
            game_cars.append(prepare_cars(folder))
        except Exception:
            log.exception('cars: not read from the game')
            game_cars.append(None)

    game_cars = []  # as game_flags
    threading.Thread(target=read_game_flags, name='game flags', daemon=True).start()
    flags_used = cars_used = False
    screens = [screen.geometry().getRect() for screen in QGuiApplication.screens()]
    # Where TurboHUD's own windows (the panel, the settings) go: not under the menu bar or Dock.
    usable = [screen.availableGeometry().getRect() for screen in QGuiApplication.screens()]
    # The player's own fonts (customization/fonts, asked for by the user on 2026-11-16): given to Qt
    # and the chosen one set before any text is measured.
    # A customization folder an earlier TurboHUD made in the Mac's Applications: the player's files
    # in it moved to the settings folder's, where an app there keeps them now (2026-11-24).
    moved_files = layout_presets.move_old_customization(settings_dir())
    if moved_files:
        log.info(
            'customization: moved from beside the app to the settings folder: %s', ', '.join(moved_files)
        )
    if installed_copy:  # after a new install: the files the uninstall before it kept
        back = layout_presets.bring_back_customization(settings_dir())
        if back:
            log.info('customization: back from the settings folder: %s', ', '.join(back))
    fonts_dir = ready_fonts_folder(fonts_folder(layout_presets.custom_folder(settings_dir())))

    # The player's own images (customization/images), beside them.
    images_dir = ready_images_folder(images_folder(layout_presets.custom_folder(settings_dir())))
    set_images_folder(images_dir)

    shipped_fonts = asset_path('fonts')  # free fonts in every download (2026-11-29)

    def own_fonts():
        """{family: file name} of the shipped fonts and those in customization/fonts (read again
        each time)."""
        return load_font_files(all_font_files(shipped_fonts, fonts_dir))

    def font_there(family):
        return not family or family in own_fonts() or family in QFontDatabase.families()

    # The shipped fonts and the player's own, before any box is fitted: the HUD styles' fonts (Barlow
    # Condensed, Inter, Rajdhani) measured before their files are loaded would be measured in a stand-in.
    own_fonts()
    if settings.font_family:
        if font_there(settings.font_family):
            set_family(settings.font_family)
            log.info('font: %s', settings.font_family)
        else:
            log.info('font %s not found: the system font', settings.font_family)
    settings = upgrade_layout(settings, path, text_ink, text_width)
    windows = {section.name: SectionWindow(native, settings.theme, section) for section in layout}
    canvas = None
    if one_window_wanted(native):
        # While locked, every section in one window per screen: one window per section cost the
        # game frames (experiments/window_count_probe.py). Before the sections are first shown.
        canvas = HudCanvases(native, screens, list(windows.values()))
        for window in windows.values():
            window.canvas = canvas
        canvas.set_group_tint(settings.group_tint)
        canvas.set_shown(True)
        log.info('locked: the sections in one window per screen (%d)', len(screens))
    # Where each section keeps its own window and the system can stack windows (Windows): one tint for
    # each group is a small window of its own behind each group. Set going once the sections are placed.
    group_tints = None
    if canvas is None and getattr(native, 'group_tint_windows', False):
        group_tints = GroupTints(native, list(windows.values()))
    first = {name: window.base for name, window in windows.items()}
    # The screen the HUD was left on, so what is placed at a start goes there too; on a first start the largest.
    placed = [(p.x, p.y, p.width, p.height) for p in settings.sections.values() if p.visible]
    screen = grid_screen(screens, placed, main_screen(screens))
    own_folder = layout_presets.custom_folder(settings_dir())
    # TurboHUD's own layouts beside the player's, to see and start from (asked for by the user on
    # 2026-11-15); they never replace a placed layout (start_layout).
    written = layout_presets.default_files(own_folder, asset_path('presets'))
    if written:
        log.info('customization/display_presets: wrote %s', ', '.join(written))
    if screen is not None:
        settings = start_layout(settings, screen, layout, text_width, text_ink, own_folder)
    defaults = first_launch(layout, first, screen[:2] if screen else (0, 0))
    saved_places = {
        name: (place.x, place.y, place.width, place.height)
        for name, place in settings.sections.items()
        if name in windows
    }
    new = [section for section in layout if section.name not in saved_places and not section.bar]
    if saved_places and new:
        # Sections added in a later version: below the ones the player already placed.
        defaults.update(below(new, saved_places, first, screens))
        defaults.update(in_fuels_place(saved_places))  # Vehicle status where Fuel is, off until turned on
    for section in layout:
        if section.bar or section.banner:
            # The blue flag, the radar and the track map: their own spots; the race leader banner too.
            defaults[section.name] = drawing_place(section, first[section.name], screen or (0, 0, 1920, 1080))

    def with_columns(window):
        """The standings' window made for the columns shown (race.standings_section), its line
        spacing kept."""
        base = next(section for section in layout if section.name == window.section.name)
        options = standings_options(settings, window.section.name)
        columns = standings_columns(options)
        used = standings_room.used(
            columns, options.clan_tags, options.classes
        )  # the view shown, from the drivers
        made = standings_section(
            base,
            columns,
            options.clan_tags,
            options.classes,
            used,
            options.driver_codes,
            options.leader_row,
        )
        window.section = replace(made, spacing=window.section.spacing)
        window.room = used  # what its box was made for (fit_standings_room)

    def with_nearby(window):
        """Nearby cars' window made for its short list or its long one (hud.players_section),
        its line spacing kept."""
        base = next(section for section in layout if section.name == 'players')
        # Room for the fuel bars only in an event with fuel, as the Standings' (fit_standings_room).
        window.fuel_room = settings.nearby_fuel and 'fuel' in standings_room.facts
        made = nearby_section(base, settings.nearby_short, settings.nearby_codes, window.fuel_room)
        window.section = replace(made, spacing=window.section.spacing)

    def with_points(window):
        """Session points' window made for every driver or for its short list (hud.points_section)."""
        base = next(section for section in layout if section.name == 'points')
        window.section = replace(points_section(base, settings.points_all), spacing=window.section.spacing)
        window.rows_fit = None  # fitted to the drivers there are at the next frame (fit_standings_rows)

    def with_status_parts(window):
        """Vehicle status's window made for the parts it shows (Settings.car_status_parts): its samples, so its box
        is as tall as those; made again for the race's rows at the next frame (fit_car_status)."""
        base = next(section for section in layout if section.name == 'carstatus')
        kinds = tuple(STATUS_WORDS[part] for part in settings.car_status_parts)
        window.section = replace(car_status_section(base, kinds), spacing=window.section.spacing)
        window.kinds = None

    def show_picture(window, picture):
        """An image section shows `picture` (core.pictures.Picture; None: it is free), and has its name."""
        base = next(section for section in layout if section.name == window.section.name)
        window.picture = picture or NO_PICTURE
        window.section = replace(base, label=title_of(window.picture, base.label))
        window.setToolTip(window.section.label)

    def may_show(window):
        """Whether a section can be switched on: an image section only with a file."""
        return window.section.name not in IMAGE_NAMES or bool(window.picture.file)

    def keeps_height(window):
        """Whether a saved box may stay taller than its content: not My laps without its sector bars, whose box may
        have been saved with them."""
        return window.sector_bars or not window.section.sectors

    for name, window in windows.items():
        saved = settings.sections.get(name)
        place = (saved.x, saved.y, saved.width, saved.height) if saved else defaults[name]
        window.own_style = saved.style if saved else None  # its HUD style (core.styles); None: global
        window.own_border = saved.border if saved else None  # its border; None: Settings.borders
        window.borders = settings.borders
        # Height added by hand over its rows (SectionPlace.extra_height). Not `room`: the Standings' window has
        # that for the columns its box was made for (fit_standings_room).
        window.extra_height = saved.extra_height if saved else 0
        window.tint_level = saved.tint_strength if saved else None  # its own tint strength; None: global
        window.extra_width = saved.extra_width if saved else 0  # and width, its content in the middle
        window.set_width = saved.set_width if saved else 0  # its size set by hand, kept by every fit
        window.set_height = saved.set_height if saved else 0
        window.hud_style = settings.hud_style
        # Before its box is fitted: with Mid text a layout may keep its rows as they come (styles.layout_of).
        window.text_centred = saved.text_centred if saved else False
        window.gauges_stacked = settings.gauges_stacked
        window.analogue = settings.analogue_clock and name == 'localtime'
        window.sector_bars = settings.sector_bars
        window.pit_layout = settings.pit_layout
        window.pitch_look = settings.pitch_look
        window.rockets_look = settings.rockets_look
        window.speedometer = settings.speedometer
        window.crosshair = (saved.crosshair if saved else None) or DEFAULT_CROSSHAIR
        if name in IMAGE_NAMES:
            show_picture(window, saved.picture if saved else None)
        window.own_colours = saved.colours if saved else None  # in the Turbo style; None: the style's
        if name == 'speed':
            window.own_colours = speed_colours(settings.rev_palette, settings.rev_own)
        window.rev_colours = rev_colours_of(settings.rev_palette, settings.rev_own)
        if is_text_section(window.section):
            window.own_font = saved.font if saved else None
            window.font = window.own_font or settings.font_size
            window.own_family = saved.family if saved else None
            window.section = replace(window.section, spacing=saved.spacing if saved else 1.0)
            if name == 'speed':
                window.section = replace(
                    speed_section(window.section, settings.gear, settings.steering),
                    spacing=window.section.spacing,
                )
            if name in STANDINGS:
                with_columns(window)
            if name == 'players':
                with_nearby(window)
            if name == 'points':
                with_points(window)
            if name == 'carstatus':
                with_status_parts(window)
            window.text_resized.connect(lambda name: resized_by_hand(name))
            # A snug section (the standings) is as wide as its columns need, no more: its columns
            # sit after the names whatever the box's width, so more would only be empty room.
            snug = window.section.snug
            tall = keeps_height(window)
            place = text_box(window.laid, place, window.font, window.measure, window.ink, not snug, tall)
        place = fit_on_screens(place, screens)
        window.setGeometry(*place)
        window.backdrop = saved.tint if saved else default_tint(window.section, settings.backdrop)
        window.radar_cone = settings.radar_cone
        window.radar_lines = settings.radar_lines
        window.compass_colourblind = settings.compass_colourblind
        chosen = (settings.colour_blind, settings.colour_blind_sections)
        window.colour_blind = colour_blind_for(name, *chosen)
        window.legacy = legacy_for(name, *chosen, settings.legacy_colours)
        window.compass_sun = settings.compass_sun
        window.screens = screens  # move mode shows its place counted on the screen it is on
        window.show_on_top()
        wanted = saved.visible if saved else name not in OFF_AT_FIRST
        window.set_wanted(wanted and may_show(window))
        window.group = saved.group if saved else ''
        window.text_centred = saved.text_centred if saved else False
        log.info('section %s at %s%s', name, place, '' if window.wanted else ' (hidden)')
    if group_tints is not None:
        group_tints.set_on(settings.group_tint)  # shown once grouped sections have text (tick)
    shortcuts = False
    panel = None  # made once the shortcuts are known
    locked = True

    def save():
        nonlocal settings
        places = {}
        for name, window in windows.items():
            places[name] = section_place(window, window.placement())
        kept = {
            name: place for name, place in settings.sections.items() if name not in windows
        }  # hidden ones
        settings = replace(settings, sections={**kept, **places}, backdrop=all_tinted())
        write_settings()

    def section_place(window, box):
        """A section's SectionPlace in `box` (x, y, width, height), with its options."""
        x, y, width, height = box
        return SectionPlace(
            x,
            y,
            width,
            height,
            window.wanted,
            window.group,
            window.text_centred,
            window.backdrop,
            getattr(window, 'own_font', None),
            window.section.spacing,
            standings_options(settings, window.section.name).lap_columns
            if window.section.name in STANDINGS
            else None,
            window.own_family if is_text_section(window.section) else None,
            window.own_style,
            extra_height=getattr(window, 'extra_height', 0),
            tint_strength=window.tint_level,
            extra_width=getattr(window, 'extra_width', 0),
            border=window.own_border,
            set_width=getattr(window, 'set_width', 0),
            set_height=getattr(window, 'set_height', 0),
            parts=settings.car_status_parts if window is windows.get('carstatus') else None,
            colours=None if window is windows.get('speed') else window.own_colours,  # its: rev_palette
            picture=window.picture if window.picture.file else None,
            crosshair=None if window.crosshair == DEFAULT_CROSSHAIR else window.crosshair,
        )

    def all_tinted():
        return all(w.backdrop for w in windows.values() if has_tint(w.section))

    def write_settings():
        try:
            save_settings(path, settings)
        except OSError as error:
            log.warning('could not save the settings: %s', error)
        show_current_preset()

    last_preset = None  # the preset loaded or saved last (current_preset)

    def preset_in_use():
        """(number, changed) of the preset the layout is in now (current_preset), or None."""
        names = [name for name in windows if name in settings.sections]
        return current_preset(
            {name: settings.sections[name] for name in names},
            settings.presets,
            screens,
            last_preset,
            settings.preset_fonts,
            settings.font_family,
            settings.preset_styles,
            settings.hud_style,
            settings.preset_colours,
            settings.style_colours,
            own_sizes,
        )

    def show_current_preset():
        """The preset in use, in move mode's panel; after every change, as each goes through the
        settings."""
        if panel is None:
            return
        current = preset_in_use()
        number, changed = current or (None, False)
        panel.set_current_preset(preset_shown(current, settings.preset_names), number, changed)

    def show_event():
        """The kind of event one is in, on the Layouts page."""
        if panel is not None:
            panel.set_event(session_presets.mode)

    def panel_spot():
        """Where the move-mode panel goes: where the player last dragged it (wholly on a screen), else on the
        screen that holds the first shown section, near the middle a third down, but never over a shown section
        (it would hide it from dragging)."""
        shown = [w for w in windows.values() if w.wanted] or list(windows.values())
        boxes = [w.placement() for w in shown]
        screen = screen_of(boxes[0], usable) if boxes else main_screen(usable)
        # Its pages scroll on a small screen.
        panel.fit_height(screen[3] if screen else None, screen[2] if screen else None)
        size = (panel.width(), panel.height())
        if settings.panel_place is not None:  # where the player last dragged it, wholly on a screen
            kept = kept_panel_place(settings.panel_place, size, usable)
            if kept is not None:
                return kept
        return panel_place(size, boxes, usable)

    grid_window = None  # move mode's grid, on the main screen only, made the first time
    news_window = None  # What's new (show_news)
    stepped_back = None  # a SteppedBack while a folder opened from move mode is in front (open_folder)
    grid_frame = None  # on the design screen: (frame (x, y, w, h), scale), where the grid goes instead

    def show_grid(shown):
        """Move mode's grid on the main screen, beneath the sections; gone while locked, and
        always with its switch off (Move mode grid)."""
        nonlocal grid_window
        if not shown or not settings.grid:
            if grid_window is not None:
                grid_window.hide()
                free_hidden(grid_window, native)  # the Mac: its full-screen surfaces back while locked
            return
        scale = 1.0
        if grid_frame is not None:
            # Designing: only the frame that stands for the size designed for, never the whole screen (asked for
            # by the user on 2026-12-11).
            place, scale = grid_frame
        else:
            primary = QGuiApplication.primaryScreen()
            sections = [tuple(w.placement()) for w in windows.values() if w.wanted]
            place = grid_screen(screens, sections, primary.geometry().getRect() if primary else None)
        if place is None:
            return
        if grid_window is None:
            grid_window = GridWindow(native)
        grid_window.scale = scale
        grid_window.setGeometry(*place)
        grid_window.update()
        grid_window.show()
        log.info('grid on %s: %s', place, native.raise_window(grid_window))
        for window in windows.values():
            if window.wanted:
                window.show_on_top()  # above the grid
        # Sections already showing are not brought forward by that on the Mac and Windows, so the
        # grid lay over them (reported by the user on 2026-11-17): it goes beneath them instead.
        below = getattr(native, 'place_below', None)
        shown = [window for window in windows.values() if window.wanted and window.isVisible()]
        if below is not None and shown:
            log.info('grid: %s', below(grid_window, shown))

    def set_locked(value):
        nonlocal locked
        if stepped_back is not None:
            step_forward()
        if value == locked:
            return
        locked = value
        if value:
            show_grid(False)
            section_bar.step(None)
        for window in windows.values():
            window.set_locked(value)
        if canvas is not None:
            canvas.set_shown(value)  # locked: the canvas; move mode: the sections' own windows
        if group_tints is not None:
            group_tints.refresh()  # gone in move mode, back below the sections once locked
        if not value:
            show_grid(True)
        move_action.setChecked(not value)
        if value:
            design_end()  # locking leaves the design screen
            if narrow_button is not None and narrow_button.waiting:
                want_narrow_button(False)  # none pressed yet: a press in the race does not choose it
                show_narrow_button()
            for which, button in layout_buttons.items():
                if button.waiting:
                    want_layout_button(which, False)
                    show_layout_button(which)
            select(None)
            panel.hide()
            native.give_focus_back()
            if sys.platform == 'darwin' and rumble is not None and rumble.on:
                # A player on the Mac lost the rumble after changing the HUD, until TurboHUD was started again (2026-12-24).
                rumble.restart()
            history.record(layout_state())
            save()
            if panel.simple:
                end_simple()
            if panel.touring and not panel.asking:  # the one thing to remember, over the game
                tour_on(LOCK)
                tour_said.say(f'{panel.tour.key} brings the menu back', time.monotonic(), TOUR_SAID_SECONDS)
            panel.asking = False
            log.info('locked')
        else:
            if panel is not None and arena_event() is not None:  # the page of the event now
                panel.set_side('arena' if arena_event() else 'racing')
            mover.known.clear()  # compare from where the sections are now
            mover.pending.clear()
            seen_places.clear()  # a place label only for what moves from now on
            native.take_focus()
            # Fonts put in the fonts folder by hand (Fonts folder...) in the panel's lists.
            if panel is not None:
                list_own_files()
            history.resume(layout_state())
            show_history(history.current)
            relearn_available()
            show_hud_screen()  # Design for: this screen's size first
            panel.set_simple(settings.simple_menu)  # back from a page opened out of the icon's menu
            if panel.simple:
                begin_simple()
            tour_said.clear()
            panel.show_tour(settings.tour)
            if settings.setup_due:
                panel.set_setup(True)
            panel.show_at(*panel_spot())
            log.info('move mode: panel %s', native.activate(panel))
            if news_window is not None and news_window.isVisible():
                menu_forward()  # the grid and the menu came in front of it

    def set_menu_theme(key):
        """The window's colour theme picked on its Theme page, kept for the next start."""
        nonlocal settings
        settings = replace(settings, menu_theme=key)
        section_bar.set_theme(menu_palette(key))
        save()
        log.info('menu theme: %s', key)

    def keep_panel_size(width, height):
        """The size the window's corner grip was dragged to, kept for the next start (asked for by the user on
        2026-12-09)."""
        nonlocal settings
        settings = replace(settings, panel_size=(width, height))
        write_settings()
        log.info('panel size: %dx%d', width, height)

    def keep_panel_place(x, y):
        """Where the window was dragged to, kept for the next time move mode opens (asked for by the user on
        2026-12-09: on one screen it can be in the way)."""
        nonlocal settings
        settings = replace(settings, panel_place=(x, y))
        write_settings()
        log.info('panel place: %d, %d', x, y)

    def set_mph(mph):
        nonlocal settings
        settings = replace(settings, speed_unit='mph' if mph else 'kmh')
        mph_action.setChecked(mph)
        show_option('mph', mph)
        save()
        log.info('speed in %s', settings.speed_unit)

    def set_backdrop(backdrop):
        """The tint on or off for every section that has one, the track map's square too."""
        for name, window in windows.items():
            if not has_tint(window.section):
                continue
            window.backdrop = backdrop
            panel.set_tint(name, backdrop)
            window.update()
        show_all_tinted()
        save()
        log.info('tint behind all sections %s', 'on' if backdrop else 'off')

    def set_group_tint(on):
        """One tint for each group on or off (the Mac's HUD canvas; a window behind each group on
        Windows)."""
        nonlocal settings
        settings = replace(settings, group_tint=on)
        group_tint_action.setChecked(on)
        show_option('group_tint', on)
        if canvas is not None:
            canvas.set_group_tint(on)
        if group_tints is not None:
            group_tints.set_on(on)
        save()
        log.info('one tint for each group %s', 'on' if on else 'off')

    def set_grid(shown):
        """Move mode's grid on or off; in move mode it goes or comes at once."""
        nonlocal settings
        settings = replace(settings, grid=shown)
        grid_action.setChecked(shown)
        show_option('grid', shown)
        show_grid(shown and not locked)
        save()
        log.info('move mode grid %s', 'on' if shown else 'off')

    def show_all_tinted():
        backdrop_action.setChecked(all_tinted())
        show_option('backdrop', all_tinted())

    settings_window = None  # its tabs are pages of the panel (make_settings)

    def show_option(key, on):
        """An option changed: the settings window's tick box shows it, where it is open."""
        if settings_window is not None:
            settings_window.set_option(key, on)

    def options():
        """The settings window's options for the whole HUD: (key, label, on, tooltip)."""
        listed = [
            ('mph', 'Speed in mph', settings.speed_unit == 'mph', 'The speed in mph instead of km/h'),
            (
                'backdrop',
                'Light tint behind all sections',
                all_tinted(),
                'A light tint behind every section; each has its own Tint in the move-mode panel',
            ),
            (
                'borders',
                'Section borders',
                settings.borders,
                "The line round each section's panel (the Cockpit style draws one); each section can have its own",
            ),
            (
                'grid',
                'Move mode grid',
                settings.grid,
                'The faint grid on the main screen in move mode, to line the sections up',
            ),
        ]
        if canvas is not None or group_tints is not None:  # the Mac's one window, or Windows
            listed.append(
                (
                    'group_tint',
                    'One tint for each group',
                    settings.group_tint,
                    "Grouped sections with their tint on share one tint, the room between them too",
                )
            )
        if any(section.drawing == 'radar' for section in layout):
            listed.append(
                (
                    'radar_cone',
                    'Slipstream cones on the radar',
                    settings.radar_cone,
                    'The slipstream behind each car ahead on the radar',
                )
            )
            listed.append(
                (
                    'radar_lines',
                    'Cockpit radar: bands and lines',
                    settings.radar_lines,
                    (
                        'In the Cockpit style: the lines across at your car and the bands to cars beside you; '
                        'off, the plain radar'
                    ),
                )
            )
            listed.append(
                (
                    'radar_cockpit_only',
                    'Radar in every camera',  # the settings window shows it as Show in: Cockpit / Every camera
                    settings.radar_cockpit_only,
                    'Which of TSU\'s cameras the radar shows in',
                )
            )
        if any(section.name == 'points' for section in layout):
            listed.append(
                (
                    'points_all',
                    'Every driver in Session points',
                    settings.points_all,
                    (
                        'Every driver of the session, the box as tall as they need; off: the leader, the drivers above and '
                        'below you, and you'
                    ),
                )
            )
        if any(section.name == 'players' for section in layout):
            listed.append(
                (
                    'nearby_short',
                    'Nearby cars: only the leader and the cars next to you',
                    settings.nearby_short,
                    'The leader, the car ahead, you and the car behind; off: the 3 cars ahead and the 3 behind',
                )
            )
            listed.append(
                (
                    'nearby_codes',
                    'Three-letter names in Nearby cars',
                    settings.nearby_codes,
                    'Each driver by the same three-letter code as in the Standings (VER, HAM), not the whole name',
                )
            )
            listed.append(
                (
                    'nearby_tyre_wear',
                    'Tire wear in Nearby cars',
                    settings.nearby_tyre_wear,
                    (
                        "Each car's tire compound ring lit only as far round as its tires have left, the worn"
                        ' part faint (in events with tire wear)'
                    ),
                )
            )
            listed.append(
                (
                    'nearby_fuel',
                    'Fuel in Nearby cars',
                    settings.nearby_fuel,
                    (
                        "Each car's fuel left, the same bar beside the tire as the Standings' Fuel column;"
                        ' green, then yellow and red when low. Only in events with fuel'
                    ),
                )
            )
        if any(section.drawing == 'map' for section in layout):
            listed.append(
                (
                    'map_others',
                    'Other cars on the track map',
                    settings.map_others,
                    'Every other car as a faint grey dot',
                )
            )
        if any(section.drawing == 'compass' for section in layout):
            listed.append(
                (
                    'compass_colourblind',
                    COMPASS_COLOURBLIND_LABEL,
                    settings.compass_colourblind,
                    "The compass's needle and N in blue, told apart with colour blindness, not red",
                )
            )
            listed.append(
                (
                    'compass_sun',
                    COMPASS_SUN_LABEL,
                    settings.compass_sun,
                    "North where the track's sun says (it sets in the west); off: up on the track map",
                )
            )
        if any(section.name in LEGACY_SECTIONS for section in layout):
            listed.append(
                (
                    'legacy_colours',
                    LEGACY_LABEL,
                    settings.legacy_colours,
                    (
                        "The bars of Vehicle status, Fuel, Tire wear and Health in the colours of TSU's own HUD:"
                        ' health red, tires teal, fuel olive yellow; colour-blind friendly colours win where chosen'
                    ),
                )
            )
        if any(section.name == 'leader' for section in layout):
            listed.append(
                (
                    'final_lap',
                    FINAL_LAP_LABEL,
                    settings.final_lap,
                    (
                        "The Race leader banner says Final Lap for 6 s, with the leader's name, as the last lap"
                        ' begins; in a timed race as the time runs out'
                    ),
                )
            )
        for name, prefix in (('watched', ''), ('arenawatched', ARENA_PREFIX)):
            if not any(section.name == name for section in layout):
                continue
            banner = 'Arena watched driver' if prefix else 'Watched driver'
            listed.append(
                (
                    f'{prefix}watched_at_once',
                    WATCHED_AT_ONCE_LABEL,
                    getattr(settings, f'{prefix}watched_at_once'),
                    (
                        f'While watching, the {banner} banner names the driver as soon as the camera'
                        ' turns to them, like TSU\'s replays; off: after a second on them, fading in'
                    ),
                )
            )
            listed.append(
                (
                    f'{prefix}watched_stays',
                    WATCHED_STAYS_LABEL,
                    getattr(settings, f'{prefix}watched_stays'),
                    (
                        f'While watching, the {banner} banner stays for as long as the camera follows that'
                        ' driver, so their name is always on screen (with the Standings off, say, when'
                        ' streaming); off: it shows a few seconds each time the camera turns to a driver'
                    ),
                )
            )
        if any(section.name == 'carstatus' for section in layout):
            listed.append(
                (
                    'gauges_stacked',
                    GAUGES_STACKED_LABEL,
                    settings.gauges_stacked,
                    (
                        'Vehicle status in the Cockpit style: Health, Tires and Fuel as ring gauges one under'
                        ' another in their panel; off: side by side'
                    ),
                )
            )
        if any(section.sectors for section in layout):
            listed.append(
                (
                    'sector_bars',
                    'Sector bars in My laps',
                    settings.sector_bars,
                    (
                        'One bar per stretch between checkpoints: purple, green or dark yellow. Off: the box is'
                        ' as much shorter'
                    ),
                )
            )
        if any(section.name == 'yellowflag' for section in layout):
            listed.append(
                (
                    'yellow_flags',
                    'Yellow flags',
                    settings.yellow_flags,
                    (
                        'When another car is off the track, slow, stopped, spun or going the wrong way in your sector or the next:'
                        ' the Yellow flag section and a yellow ring on the track map'
                    ),
                )
            )
            listed.append(
                (
                    'blue_frame',
                    'Blue frame on the yellow flag',
                    settings.blue_frame,
                    (
                        'With both flags placed in the same spot and both out, the yellow box gets a blue frame;'
                        ' off, it shows as it is'
                    ),
                )
            )
        if any(section.name == 'speed' for section in layout):
            listed.append(
                (
                    'gear',
                    'Gear and revs in the speed section',
                    settings.gear,
                    (
                        'The gear above the speed and rev lights below it, from the engine sound;'
                        ' off, they are not read at all'
                    ),
                )
            )
            listed.append(
                (
                    'steering',
                    'Steering in the speed section',
                    settings.steering,
                    (
                        'A bar below the speed whose marker swings left and right as far as you steer,'
                        ' in the middle going straight; off, it is not read at all'
                    ),
                )
            )
        for name in STANDINGS if any(section.name == 'laptimes' for section in layout) else ():
            options_of = standings_options(settings, name)
            listed.append(
                (
                    standings_key(name, 'classes'),
                    'Classes in the standings',
                    options_of.classes,
                    (
                        'In a race with two or more classes, named by the drivers\' clan tags ([GT3], [LMP], ...):'
                        " the lap times by class, each below a line with its name, and each driver's class"
                        ' in its colour after the name'
                    ),
                )
            )
            listed.append(
                (
                    standings_key(name, 'clan_tags'),
                    'Clan tags in the standings',
                    options_of.clan_tags,
                    (
                        "Each driver's clan tag in a column after the name (in a race with classes: for the"
                        ' drivers of no class)'
                    ),
                )
            )
            listed.append(
                (
                    standings_key(name, 'team_tags'),
                    TEAM_TAGS_LABEL,
                    options_of.team_tags,
                    (
                        'In a race of one class, drivers who share a clan tag in a colour of their own: their tag,'
                        ' and in the Broadcast and Cockpit styles a strip or their position badge'
                    ),
                )
            )
            listed.append(
                (
                    standings_key(name, 'tyre_wear'),
                    TYRE_WEAR_LABEL,
                    options_of.tyre_wear,
                    (
                        "Each driver's tire compound ring lit only as far round as their tires have left, the"
                        ' worn part faint (in events with tire wear)'
                    ),
                )
            )
            listed.append(
                (
                    standings_key(name, 'driver_codes'),
                    DRIVER_CODES_LABEL,
                    options_of.driver_codes,
                    (
                        "Each driver by a three-letter code as in F1 (VER, HAM): from the surname or the name, no"
                        " two alike; your own codes first, from TurboMetrics' driver_codes.txt where it is there"
                    ),
                )
            )
            if name != 'arenatimes':  # no laps there, so no gap to a leader (settings.LAPS_ONLY)
                listed.append(
                    (
                        standings_key(name, 'leader_row'),
                        LEADER_ROW_LABEL,
                        options_of.leader_row,
                        'Above the first place, your own gap to the leader (of your class), in both views',
                    )
                )
                listed.append(
                    (
                        standings_key(name, 'best_gap'),
                        BEST_GAP_LABEL,
                        options_of.best_gap,
                        'In the Best column the fastest lap (of the class) as it is, and how far off it the others are: +0.500',
                    )
                )
            offered = [
                option
                for option in LAP_COLUMN_OPTIONS
                if (option[0] not in LAPS_ONLY if name == 'arenatimes' else option[0] != EVENT)
            ]
            listed.append(
                (
                    standings_key(name, 'standings_arrows'),
                    STANDINGS_ARROWS_LABEL,
                    options_of.standings_arrows,
                    (
                        "When a driver's place changes, their position number turns over to a green arrow up or"
                        ' a red arrow down for 3 seconds, then back to the new number, in the Standings and'
                        ' Nearby cars'
                    ),
                )
            )
            for column, label, tip in offered:
                listed.append(
                    (standings_key(name, f'column_{column}'), label, column in options_of.lap_columns, tip)
                )
            listed.append(
                (
                    standings_key(name, 'standings_narrow'),
                    f'Narrow view ({STANDINGS_KEY})',
                    options_of.standings_narrow,
                    (
                        "The Standings with the narrow view's columns only; the place and the name always"
                        f' show. {STANDINGS_KEY} switches it on and off during a race'
                    ),
                )
            )
            for column, label, tip in offered:
                listed.append(
                    (
                        standings_key(name, f'narrow_{column}'),
                        label,
                        column in options_of.narrow_columns,
                        f'In the narrow view: {tip[0].lower()}{tip[1:]}',
                    )
                )
        listed.append(
            (
                'start_message',
                START_MESSAGE_LABEL,
                settings.start_message,
                'A message from the tray icon at each start, so you know TurboHUD runs (it opens no window)',
            )
        )
        if bundle is not None and where is not None:  # the built app: it can start at login
            listed.append(
                (
                    'start_at_login',
                    START_AT_LOGIN_LABEL,
                    install.starts_at_login(where),
                    'TurboHUD starts by itself when you log in to your computer',
                )
            )
        if getattr(native, 'tells_front', False):  # this system says which program is in front
            listed.append(
                (
                    'hide_behind',
                    HIDE_BEHIND_LABEL,
                    settings.hide_behind,
                    (
                        'The sections draw nothing while another program is in front, as after Alt+Tab,'
                        ' and come back with TSU; never in move mode'
                    ),
                )
            )
        if live is not None and native_hud.available:  # reads TSU's HUD, and can press its key
            listed.append(
                (
                    'hide_tsu_hud',
                    HIDE_TSU_HUD_LABEL,
                    settings.hide_tsu_hud,
                    (
                        "TurboHUD presses Space (or your key for it in TSU) once a race to hide TSU's own HUD, only while it shows and"
                        ' TSU is in front; press it to bring the HUD back for that race'
                    ),
                )
            )
        if car_names is not None:
            listed.append(
                (
                    'car_names',
                    CAR_NAMES_LABEL,
                    settings.car_names,
                    (
                        "Each driver's name above their car, with nothing behind the letters: from the driver's seat the"
                        ' nearest 3 cars in view, in the other cameras the nearest 10. TurboHUD reads the game more'
                        ' often for it; if TSU stutters, switch it off'
                    ),
                )
            )
            listed.append(
                (
                    'car_name_codes',
                    CAR_NAME_CODES_LABEL,
                    settings.car_name_codes,
                    'Each name above a car as the same three-letter code as in the Standings (VER, HAM), not the whole name',
                )
            )
            listed.append(
                (
                    'ball_arrow',
                    BALL_ARROW_LABEL,
                    settings.ball_arrow,
                    (
                        "In a Soccer match, while the ball is outside TSU's picture, an arrow at the picture's edge"
                        ' points to it and says how far it is from your car, or from the one you watch'
                    ),
                )
            )
            listed.append(
                (
                    'pitch_see_through',
                    SEE_THROUGH_LABEL,
                    settings.pitch_see_through,
                    (
                        'In a Soccer match a section turns see-through while a car or the ball is under it, and comes back once'
                        ' they have gone. The Radar and the Compass stay as they are'
                    ),
                )
            )
        if live is not None and (director.available or watch_camera.available):
            listed.append(
                (
                    'camera_control',
                    CAMERA_CONTROL_LABEL,
                    settings.camera_control,
                    (
                        "While you spectate or watch a recording, TurboHUD may press TSU's camera keys: the cameras"
                        ' below, a layout\'s own Camera and the Auto director. Off: it never touches the camera, and'
                        ' what you chose is kept'
                    ),
                )
            )
        if live is not None and director.available:
            listed.append(
                (
                    'auto_director',
                    AUTO_DIRECTOR_LABEL,
                    settings.auto_director,
                    (
                        "While you spectate a race or watch a replay, TurboHUD turns TSU's camera to the closest battle, else"
                        " through the field from the leader, pressing TSU's keys for the next car (only with"
                        " TSU in front and its own HUD hidden); turn the camera yourself and it leaves it"
                        ' alone for 30 seconds'
                    ),
                )
            )
            listed.append(
                (
                    'click_to_watch',
                    CLICK_TO_WATCH_LABEL,
                    settings.click_to_watch,
                    (
                        'While you spectate a race or watch a replay, a click on a driver in the Standings turns the camera to'
                        " them, with TSU's keys for the next car. Off: every click there goes to TSU"
                    ),
                )
            )
        if rumble is not None and rumble.available:
            listed.append(
                (
                    'rumble',
                    RUMBLE_LABEL,
                    settings.rumble,
                    'In a race your controller rumbles finely on curbs and strongly on terrain, more the faster you drive',
                )
            )
            if car_names is not None:  # from TSU's frames, as the names (Windows and the Mac)
                listed.append(
                    (
                        'rumble_contact',
                        RUMBLE_CONTACT_LABEL,
                        settings.rumble_contact,
                        'With the rumble on, a short hit when your car touches another, stronger the harder the hit',
                    )
                )
            listed.append(
                (
                    'rumble_soccer',
                    RUMBLE_SOCCER_LABEL,
                    settings.rumble_soccer,
                    (
                        'With the rumble on, in a Soccer match you play: the kickoff, a goal, your own touches of the ball, stronger the'
                        ' harder the shot, and a soft tick for each of the last 30 seconds'
                    ),
                )
            )
        if hints_possible:
            listed.append(
                (
                    'hints',
                    HINTS_LABEL,
                    settings.hints,
                    (
                        "A line at the top of the screen for a few seconds when it helps: how to hide TSU's own HUD"
                        ' after it was brought up, and how to switch on the auto director while you watch a race. Each'
                        ' stops for good once you have done it; off and on again brings them back'
                    ),
                )
            )
            listed.append(
                (
                    'layout_name',
                    LAYOUT_NAME_LABEL,
                    settings.layout_name,
                    (
                        'During an event, the number and name of a layout for a moment at the top of the screen as'
                        ' it loads, by its key, your controller or by itself'
                    ),
                )
            )
            listed.append(
                (
                    'rockets_said',
                    ROCKETS_SAID_LABEL,
                    settings.rockets_said,
                    (
                        'In an event with boosters or missiles, a line at the top of the screen as it begins: what they'
                        ' do (boost, jump, damage or push only) and how many each driver has'
                    ),
                )
            )
            listed.append(
                (
                    'race_summary',
                    RACE_SUMMARY_LABEL,
                    settings.race_summary,
                    (
                        'A line at the top of the screen as you finish a race: your place and the places won or lost since the'
                        ' grid, your best lap and your pit stops'
                    ),
                )
            )
        if live is not None:  # TurboHUD reads TSU here, so it knows when the game quits
            listed.append(
                (
                    'start_tsu',
                    START_TSU_LABEL,
                    settings.start_tsu,
                    (
                        'Starting TurboHUD also starts TSU through Steam, and TurboHUD quits when you close'
                        ' the game; not when TurboHUD starts at login'
                    ),
                )
            )
            listed.append(
                (
                    'quit_with_tsu',
                    QUIT_WITH_TSU_LABEL,
                    settings.quit_with_tsu,
                    (
                        'TurboHUD quits by itself once TSU has been closed for a few seconds;'
                        ' started before TSU, it waits for it as before'
                    ),
                )
            )
        return listed

    def set_radar_cone(cone):
        nonlocal settings
        settings = replace(settings, radar_cone=cone)
        show_option('radar_cone', cone)
        for window in windows.values():
            window.radar_cone = cone
            if window.section.drawing == 'radar':
                window.update()
        save()
        log.info('slipstream cones on the radar %s', 'on' if cone else 'off')

    def set_radar_lines(lines):
        nonlocal settings
        settings = replace(settings, radar_lines=lines)
        show_option('radar_lines', lines)
        for window in windows.values():
            window.radar_lines = lines
            if window.section.drawing == 'radar':
                window.update()
        save()
        log.info('Cockpit radar bands and lines %s', 'on' if lines else 'off')

    def set_radar_cockpit_only(only):
        nonlocal settings
        settings = replace(settings, radar_cockpit_only=only)
        show_option('radar_cockpit_only', only)
        save()
        log.info('proximity radar %s', 'only in cockpit cameras' if only else 'in every camera')

    def set_start_message(on):
        nonlocal settings
        settings = replace(settings, start_message=on)
        show_option('start_message', on)
        save()
        log.info('start message %s', 'on' if on else 'off')

    def set_start_at_login(on):
        program = sys.executable  # this copy: the installed one, or the one run from elsewhere
        if not install.set_start_at_login(where, on, program=program):
            log.warning('start at login: could not be changed')
            show_option('start_at_login', install.starts_at_login(where))
            return
        show_option('start_at_login', on)
        log.info('start at login %s', f'on ({program})' if on else 'off')

    def set_hide_behind(on):
        nonlocal settings
        settings = replace(settings, hide_behind=on)
        show_option('hide_behind', on)
        save()
        log.info('hide the HUD when TSU is not in front %s', 'on' if on else 'off')

    def set_start_tsu(on):
        nonlocal settings
        settings = replace(settings, start_tsu=on)
        show_option('start_tsu', on)
        if on and bundle is not None and where is not None and install.starts_at_login(where):
            # An entry from before carries no LOGIN_FLAG: written again, so TSU does not start at login.
            install.set_start_at_login(where, True, program=sys.executable)
        save()
        log.info('start TSU with TurboHUD %s', 'on' if on else 'off')

    def set_camera_control(on):
        """Whether TurboHUD may press TSU's camera keys at all; off, what is chosen for them is kept."""
        nonlocal settings
        settings = replace(settings, camera_control=on)
        show_option('camera_control', on)
        director_action.setChecked(directing())
        if not on:
            director.reset()
            director.asked = None
        save()
        log.info('camera: %s', 'TurboHUD may control it' if on else 'left alone')
        if on:
            ask_key_access()  # the Mac: its keys need the Accessibility permission

    def set_auto_director(on):
        nonlocal settings
        if on and not settings.camera_control:  # by its key or the icon's menu: it needs the camera
            set_camera_control(True)
        settings = replace(settings, auto_director=on)
        show_option('auto_director', on)
        director_action.setChecked(on)
        if not on:
            director.reset()
        save()
        log.info('auto director %s', 'on' if on else 'off')
        if on:
            ask_key_access()  # the Mac: its keys need the Accessibility permission

    def set_click_to_watch(on):
        nonlocal settings
        settings = replace(settings, click_to_watch=on)
        show_option('click_to_watch', on)
        save()
        log.info('click a driver to watch them: %s', 'on' if on else 'off')

    def set_watch_camera(which, key):
        """TSU's camera key for `which` ('spectating', 'recording' or 'soccer'), NO_CAMERA for none; in no preset or layout."""
        nonlocal settings
        settings = replace(settings, **{f'{which}_camera': key})
        save()
        log.info('%s camera: %s', which, key_label(key))
        if key != NO_CAMERA:
            ask_key_access()  # the Mac: its key needs the Accessibility permission

    def set_hints(on):
        """Short hints on or off; on again, those no longer needed show once more."""
        nonlocal settings
        settings = replace(settings, hints=on, hints_known=() if on else settings.hints_known)
        if on:
            hints.forget()
        show_option('hints', on)
        save()
        log.info('short hints %s', 'on' if on else 'off')

    def set_layout_name(on):
        nonlocal settings
        settings = replace(settings, layout_name=on)
        if not on:
            layout_said.clear()
        show_option('layout_name', on)
        save()
        log.info('layout name as it changes %s', 'on' if on else 'off')

    def set_rockets_said(on):
        nonlocal settings
        settings = replace(settings, rockets_said=on)
        if not on:
            rockets_line.clear()
        show_option('rockets_said', on)
        save()
        log.info('boosters and missiles as an event begins %s', 'on' if on else 'off')

    def set_race_summary(on):
        nonlocal settings
        settings = replace(settings, race_summary=on)
        if not on:
            summary_line.clear()
        show_option('race_summary', on)
        save()
        log.info('how your race went as you finish %s', 'on' if on else 'off')

    def apply_rumble():
        """The controllers' motors, and the reading of the wheels for them, on or off as the option says."""
        if rumble is None:
            return
        on = settings.rumble and live is not None and rumble.available
        if live is not None:
            live.on_wheels = rumble.feel.feed if on else None
        rumble.set_on(on)
        read_frames()  # hits on other cars come from TSU's frames

    def set_rumble(on):
        nonlocal settings
        settings = replace(settings, rumble=on)
        show_option('rumble', on)
        save()
        log.info('controller rumble %s', 'on' if on else 'off')
        apply_rumble()

    def set_rumble_contact(on):
        """The option Rumble when cars touch, from the settings window."""
        nonlocal settings
        settings = replace(settings, rumble_contact=on)
        show_option('rumble_contact', on)
        save()
        log.info('rumble when cars touch %s', 'on' if on else 'off')
        read_frames()

    def set_rumble_soccer(on):
        """The option Rumble in Soccer, from the settings window."""
        nonlocal settings
        settings = replace(settings, rumble_soccer=on)
        show_option('rumble_soccer', on)
        save()
        log.info('rumble in soccer %s', 'on' if on else 'off')

    def race_read():
        """After each race read, in the reading thread: a Soccer match for the rumble, then the HUD."""
        if soccer_feel is not None:
            state = live.snapshot().state
            rumble.feel.arena = state is not None and bool(state.arena)
            on = rumble.available and settings.rumble and settings.rumble_soccer
            soccer_feel.feed(state if on else None)
        reads.arrived.emit()

    def set_rumble_strength(strength):
        nonlocal settings
        settings = replace(settings, rumble_strength=strength)
        rumble.feel.strength = strength
        save()

    @functools.lru_cache(maxsize=NAME_TAGS_KEPT)
    def drawn_tag(place, color, name, size, family, ratio, flag=''):
        """A tag for Windows' name windows: its pixels; for the Mac's: the image, sharp at the screen's `ratio`. `flag`:
        the colour of a flag the driver carries (race.carried_flags)."""
        image = name_tag(place, color, name, round(size * ratio), family, flag)
        if sys.platform == 'win32':
            return Tag(image.width(), image.height(), bytes(image.constBits()))
        image.setDevicePixelRatio(ratio)
        return Tag(math.ceil(image.width() / ratio), math.ceil(image.height() / ratio), b'', image)

    seen_through = {}  # section name -> its SeeThrough (step_see_through)
    ball_arrow = None  # overlay.ball_arrow.BallArrowWindow, made when first needed
    aim_mark = None  # overlay.aim_mark.AimWindow, made when first needed
    watch_rows = None  # overlay.watch_rows.WatchRows, made when first needed
    tsu_front = (0.0, False)  # when TSU was last looked for, and whether it was in front
    names_area = (None, None)  # the last read of the names and where TSU's picture was then
    race_view = (
        RaceView()
    )  # whether TSU still shows the race, by its own HUD (aborted: no names over the menu)

    def names_shown():
        """What car_names shows now, asked in its thread: (read, TSU's picture, the cockpit), or None."""
        return picture_read() if settings.car_names else None

    def ball_wanted():
        """Whether the arrow to the ball may show: in a Soccer match, locked, where TSU's frames are read."""
        if car_names is None or not settings.ball_arrow or not locked:
            return False
        snapshot = live.snapshot()
        return snapshot.status == RACING and snapshot.state is not None and bool(snapshot.state.balls)

    def ball_seen():
        """What the arrow to the ball goes by: (read, TSU's picture, the balls), or None."""
        found = picture_read() if ball_wanted() else None
        return None if found is None else (*found[:2], live.snapshot().state.balls)

    def aim_wanted():
        """Whether the Crosshair's moving mark may show: with the Crosshair itself, locked, where TSU's frames are read."""
        window = windows.get('crosshair')
        if (
            car_names is None
            or not locked
            or window is None
            or not (window.wanted and window.crosshair.moving)
        ):
            return False
        view = window.rows if live.snapshot().status == RACING else None
        return isinstance(view, CrosshairView) and (view.missiles or window.crosshair.always)

    def aim_seen():
        """What the moving mark goes by: (read, TSU's picture, the Crosshair's look, its box), or None."""
        found = picture_read() if aim_wanted() else None
        window = windows.get('crosshair')
        return None if found is None else (*found[:2], window.crosshair, window.geometry().getRect())

    def step_aim_mark():
        nonlocal aim_mark
        wanted = aim_wanted()
        if aim_mark is None:
            if not wanted:
                return
            from turbohud.overlay.aim_mark import AimWindow

            aim_mark = AimWindow(aim_seen, native)
        aim_mark.set_on(wanted)

    def watch_driver(name):
        """A driver clicked in the Standings: the camera to them."""
        ask_key_access(clicked=True)  # the Mac: its keys need the Accessibility permission
        director.watch(name, time.monotonic())
        watch_rows.put_away()

    def step_watch_rows(racing, state, now):
        """The window that takes the clicks over the Standings' rows: only while a race is watched, with TSU in front. Not while the
        camera is on its way, nor while the director may click TSU's replay controls away: that click must reach TSU."""
        nonlocal watch_rows, tsu_front
        window = windows.get(RACE_STANDINGS)
        watching = racing and state is not None and (state.replay or state.spectating) and not state.paused
        wanted = watching and locked and not front.veiled and state.on_a_track and not state.arena
        wanted = wanted and click_wanted() and director.asked is None and not director.cover
        wanted = wanted and not (directing() and state.replay_controls)
        wanted = (
            wanted and window is not None and window.wanted and bool(window.rows) and bool(window.driver_rows)
        )
        if wanted and now - tsu_front[0] >= TSU_FRONT_EVERY:
            tsu_front = (now, director.tsu_in_front() is True)
        if not wanted or not tsu_front[1]:
            if watch_rows is not None:
                watch_rows.put_away()
            return
        if watch_rows is None:
            from turbohud.overlay.watch_rows import WatchRows

            watch_rows = WatchRows(native)
            watch_rows.picked.connect(watch_driver)
        can = frozenset(battles.order) - {state.followed}
        watch_rows.show_rows(window.x(), window.y(), window.drawn_width(), window.driver_rows, can)

    def step_ball_arrow():
        nonlocal ball_arrow
        wanted = ball_wanted()
        if ball_arrow is None:
            if not wanted:
                return
            from turbohud.overlay.ball_arrow import BallArrowWindow

            ball_arrow = BallArrowWindow(ball_seen, native)
        ball_arrow.set_on(wanted)

    def picture_read():
        """TSU's frame as last read and where it is on the screen: (read, TSU's picture, the cockpit), or None while nothing
        may be drawn over it."""
        nonlocal names_area
        read = live.names() if locked and not front.veiled else None
        # Not over the director's black cover while it moves the camera past several cars (the user, 2026-12-20).
        covered = director.cover or cover_window is not None and cover_window.level > 0.0
        if read is None or covered:
            return None
        if read is not names_area[0]:  # looked up once a read
            names_area = (read, native.game_area())
        snapshot = live.snapshot()
        state, area = snapshot.state, names_area[1]
        hud = None if state is None else state.native_hud
        if race_view.gone(snapshot.status == RACING, hud, time.monotonic()):
            return None
        return None if area is None else (read, area, state is not None and state.cockpit is True)

    def tag_cars(players):
        """Each driver's tag above their car, drawn anew when their place or the picture's size has changed."""
        if car_names.height is None:
            return
        size = max(round(car_names.height * NAME_TEXT_SHARE), NAME_TEXT_LEAST)
        shown = standings_options(settings, standings_now())
        labels = name_labels(
            players, standings.shown, settings.class_tags if shown.classes else (), shown.team_tags
        )
        family = global_family()
        codes = driver_codes.codes(player.name for player in players) if settings.car_name_codes else None
        flags = carried_flags(players)
        tags = {
            name: drawn_tag(
                place,
                color,
                tag_text(name, codes),
                size,
                family,
                getattr(car_names, 'ratio', 1.0),
                flags.get(name, ''),
            )
            for name, (place, color) in labels.items()
        }
        car_names.set_tags(tags)

    def frames_wanted():
        """Whether TSU's frames (the camera and where it draws each car) are read: for the names above the cars, and on
        Windows for the radar while it is in the layout (race.poses_of). Not for the radar on the Mac, where each read
        through CrossOver costs more and is not yet measured."""
        radar_shown = sys.platform == 'win32' and any(section.drawing == 'radar' for section in layout)
        soccer = ball_wanted() or bool(over_play()) or side_wanted()
        return settings.car_names or radar_shown or contacts_felt() or soccer or aim_wanted()

    def contacts_felt():
        """Whether hits on other cars rumble: where TSU's frames are read (Windows and the Mac, car_names; on the Mac since
        2026-12-21, as the Rust reader reads all the cars there within half a millisecond), the rumble on, and its option."""
        on = rumble is not None and rumble.available and settings.rumble and settings.rumble_contact
        return on and car_names is not None

    def frame_read():
        """After each frame, in the reading thread: nothing to do (the names and the radar ask for it)."""

    def frame_felt():
        """After each frame, in the reading thread: hits on other cars for the rumble."""
        contacts.feed(live.names())

    def read_frames():
        """The reading thread reads the frames, or not, as frames_wanted says, and feels hits in them."""
        if car_names is None:
            return
        told = (frame_felt if contacts_felt() else frame_read) if frames_wanted() else None
        if live.on_names is not told:
            live.on_names = told
        if contacts is not None:
            state = live.snapshot().state  # no car of your own to feel, or ghosts
            contacts.quiet = state is None or state.ghosted or state.spectating or state.replay

    def apply_car_names():
        """The reading of the camera and the cars, on or off as the option says."""
        if car_names is None:
            return
        read_frames()
        car_names.set_on(settings.car_names)

    def set_car_names(on):
        nonlocal settings
        settings = replace(settings, car_names=on)
        show_option('car_names', on)
        save()
        log.info('names above the cars %s', 'on' if on else 'off')
        apply_car_names()

    def set_car_name_codes(on):
        nonlocal settings
        settings = replace(settings, car_name_codes=on)
        show_option('car_name_codes', on)
        save()
        log.info('three-letter names above the cars %s', 'on' if on else 'off')

    def set_hide_tsu_hud(on):
        nonlocal settings
        settings = replace(settings, hide_tsu_hud=on)
        show_option('hide_tsu_hud', on)
        save()
        log.info("hide TSU's own HUD %s", 'on' if on else 'off')
        ask_key_access()

    def set_quit_with_tsu(on):
        nonlocal settings
        settings = replace(settings, quit_with_tsu=on)
        show_option('quit_with_tsu', on)
        save()
        log.info('quit with TSU %s', 'on' if on else 'off')

    def set_watched_option(key, on):
        """An option of the Watched driver or, its `key` with ARENA_PREFIX, of the Arena watched driver."""
        nonlocal settings
        settings = replace(settings, **{key: on})  # contents() hands it on
        show_option(key, on)
        save()
        log.info('%s %s', key.replace('_', ' '), 'on' if on else 'off')

    def set_final_lap(on):
        nonlocal settings
        settings = replace(settings, final_lap=on)
        show_option('final_lap', on)
        if live is not None:
            lead_changes.final_lap = on
        save()
        log.info('final lap banner %s', 'on' if on else 'off')

    def set_gauges_stacked(on):
        nonlocal settings
        settings = replace(settings, gauges_stacked=on)
        show_option('gauges_stacked', on)
        window = windows.get('carstatus')
        if window is not None:
            laid = window.laid
            window.gauges_stacked = on
            if window.laid != laid:  # in the Cockpit style: its box fitted to the gauges' new order
                resize_sections({'carstatus': fitted(window)})
            window.update()
        save()
        log.info('vehicle status gauges %s', 'one under another' if on else 'side by side')

    def set_analogue_clock(on):
        """The Clock as a round face or as digits (its card in the move-mode panel; asked for by the user on
        2026-12-09): its box fitted at once."""
        nonlocal settings
        settings = replace(settings, analogue_clock=on)
        panel.set_analogue_clock(on)
        window = windows.get('localtime')
        if window is not None:
            window.analogue = on
            box = fitted(window)
            resize_sections({'localtime': box})
            fitted_by_itself({'localtime': box})
            window.update()
        save()
        log.info('clock: %s', 'analogue' if on else 'digits')

    def set_pit_layout(key):
        """The Pit stop's layout in the Turbo style (its card in the move-mode panel), its box fitted at once too."""
        nonlocal settings
        settings = replace(settings, pit_layout=key)
        turbo_layout_changed('pitstop', 'pit_layout', key)
        log.info('turbo pit stop: %s', key)

    def set_ball_arrow(on):
        nonlocal settings
        settings = replace(settings, ball_arrow=on)
        show_option('ball_arrow', on)
        save()
        log.info('arrow to the ball in Soccer: %s', 'on' if on else 'off')

    def set_pitch_see_through(on):
        nonlocal settings
        settings = replace(settings, pitch_see_through=on)
        show_option('pitch_see_through', on)
        save()
        log.info('sections see-through over the play in Soccer: %s', 'on' if on else 'off')

    def steady_watching(state):
        """In an arena event watched: whether the camera only passes a car on its way to another. The sections stay on
        the one before then (core.watched.SteadyWatched), and go over gently once it stays."""
        pitch_motion.marked = None
        if state is None or not state.arena or not (state.replay or state.spectating):
            steady_watched.update(None, 0.0)
            return False
        on = state.followed or next((player.name for player in state.players if player.local), None)
        if steady_watched.update(on, time.monotonic()):
            for name in WATCHED_BLENDED:
                if name in windows:
                    windows[name].blend()  # what it shows now goes over into the new driver's
        pitch_motion.marked = steady_watched.name
        return steady_watched.turning(on)

    def side_wanted():
        """Whether TSU's camera is still to say which way round the pitch is (core.pitch.PictureSide)."""
        if car_names is None or pitch_motion.side.settled:
            return False
        state = live.snapshot().state
        shown = any(name in windows and windows[name].wanted for name in ('pitchmap', 'soccer', 'teams'))
        return shown and state is not None and state.pitch is not None

    def step_side(state, now):
        """In a Soccer match: the Pitch map, the Soccer score and the Teams the way round TSU's picture has the goals as it begins."""
        read = live.names() if side_wanted() else None
        fresh = read is not None and time.perf_counter() - read.at < STALE
        side = pitch_motion.side
        if side.update(state, read.view if fresh else None, now):
            log.info(
                "pitch: turned by TSU's Soccer camera: measured %s, assumed %s; up the map is (%.2f, %.2f)",
                side.turned,
                assumed_turned(state.pitch),
                *state.pitch.up,
            )

    def over_play():
        """The sections shown that turn see-through while the play is under them: in a Soccer match, locked."""
        if car_names is None or not settings.pitch_see_through or not locked:
            return []
        state = live.snapshot().state
        if state is None or not state.balls:
            return []
        return [name for name, window in windows.items() if window.wanted and name not in NEVER_THROUGH]

    def step_see_through(now):
        """The sections a frame on, in Soccer: see-through while a car or the ball is under them in TSU's picture."""
        shown = over_play()
        for name in shown:
            if name not in seen_through:
                least = UNDER_LEVEL if name in ('pitchmap', 'pitchclose', 'arenamap') else UNDER_LEVEL_TEXT
                seen_through[name] = SeeThrough(least)
        read = live.names() if shown else None
        fresh = read is not None and time.perf_counter() - read.at < STALE
        area = native.game_area() if fresh else None
        balls = live.snapshot().state.balls if area is not None else ()
        changed = False
        for name, fade in seen_through.items():
            window = windows.get(name)
            if window is None:
                continue
            under = False
            if area is not None and name in shown:
                places = [car.place for car in read.cars] + [ball[:3] for ball in balls]
                picture = in_units(area, window.screen())
                under = is_under(tuple(window.placement())[:4], picture, read.view, read.projection, places)
            before = window.seen_level
            window.see_through(fade.update(under, now) if name in shown else 1.0)
            changed = changed or window.seen_level != before
        if changed and group_tints is not None:
            group_tints.refresh()  # the tint behind them goes and comes with them

    def in_units(area, screen):
        """`area` (native.game_area) as Qt places windows: on Windows it is in the screen's own pixels."""
        ratio = screen.devicePixelRatio() if sys.platform == 'win32' and screen is not None else 1.0
        if ratio == 1.0:
            return area
        left, top = screen.geometry().x(), screen.geometry().y()
        return (
            left + (area[0] - left) / ratio,
            top + (area[1] - top) / ratio,
            area[2] / ratio,
            area[3] / ratio,
        )

    def set_pitch_look(key):
        """The Pitch map's look (its card in the move-mode panel)."""
        nonlocal settings
        settings = replace(settings, pitch_look=key)
        window = windows.get('pitchmap')
        if window is not None:
            window.pitch_look = key
            window.update()
        save()
        log.info('pitch map: %s', key)

    def set_rockets_look(key):
        """The Rockets panel's look (its card in the move-mode panel)."""
        nonlocal settings
        settings = replace(settings, rockets_look=key)
        window = windows.get('rocketpanel')
        if window is not None:
            window.rockets_look = key
            window.update()
        save()
        log.info('rockets panel: %s', key)

    def set_speedometer(key):
        """Speed and pedals' speedometer in the Turbo style (its card in the move-mode panel; the user, 2026-12-19), its
        box fitted at once too."""
        nonlocal settings
        settings = replace(settings, speedometer=key)
        turbo_layout_changed('speed', 'speedometer', key)
        log.info('turbo speedometer: %s', key)

    def turbo_layout_changed(name, option, key):
        window = windows.get(name)
        if window is not None:
            laid = window.laid
            setattr(window, option, key)
            if window.laid != laid:  # in the Turbo style
                box = fitted(window)
                resize_sections({name: box})
                fitted_by_itself({name: box})
            window.update()
        save()

    def set_rev_colours(palette, own):
        """The colours of the Turbo speedometer: a set's, or the player's own three."""
        nonlocal settings
        settings = replace(settings, rev_palette=palette, rev_own=own)
        window = windows.get('speed')
        if window is not None:
            window.rev_colours = rev_colours_of(palette, own)
            window.own_colours = speed_colours(palette, own)
            window.update()
        save()
        log.info('turbo dial colours: %s', ' '.join(own) if palette == OWN_PALETTE else palette)

    def set_sector_bars(shown):
        """My laps' sector bars on or off, its box as tall as what it then shows (the user, 2026-12-19); its width
        and the room added by hand stay."""
        nonlocal settings
        settings = replace(settings, sector_bars=shown)
        show_option('sector_bars', shown)
        for window in windows.values():
            window.sector_bars = shown
        window = windows.get('times')
        if window is not None:
            box = text_box(
                window.laid, tuple(window.placement()), window.font, window.measure, window.ink, True, False
            )
            resize_sections({'times': box})
            fitted_by_itself({'times': box})
            window.update()
        save()
        log.info('sector bars %s', 'on' if shown else 'off')

    def set_blue_frame(on):
        nonlocal settings
        settings = replace(settings, blue_frame=on)
        show_option('blue_frame', on)
        save()
        log.info('blue frame on the yellow flag %s', 'on' if on else 'off')

    def set_yellow_flags(shown):
        nonlocal settings
        settings = replace(settings, yellow_flags=shown)
        show_option('yellow_flags', shown)
        save()
        log.info('yellow flags %s', 'on' if shown else 'off')

    def set_gear(shown):
        """The Gear section on or off (asked for by the user on 2026-11-13: off, nothing of it is
        read, for a slower PC)."""
        nonlocal settings
        settings = replace(settings, gear=shown)
        show_option('gear', shown)
        window = windows.get('speed')
        if window is not None:
            with_gear(window)
            resize_sections({'speed': fitted(window, keep_width=True)})
            window.update()
        save()
        log.info('gear and revs %s', 'on' if shown else 'off')

    def set_steering(shown):
        """The steering bar below the speed on or off (asked for by the user on 2026-11-28; off, it
        is not read)."""
        nonlocal settings
        settings = replace(settings, steering=shown)
        show_option('steering', shown)
        window = windows.get('speed')
        if window is not None:
            with_gear(window)
            resize_sections({'speed': fitted(window, keep_width=True)})
            window.update()
        save()
        log.info('steering %s', 'on' if shown else 'off')

    def with_gear(window):
        """The speed section's window with the gear and rev lights, and the steering bar, or without
        (hud.speed_section), its line spacing kept."""
        base = next(section for section in layout if section.name == 'speed')
        window.section = replace(
            speed_section(base, settings.gear, settings.steering), spacing=window.section.spacing
        )

    def refit_standings(name):
        """A column on or off: the box of the Standings `name` (STANDINGS) as wide as its columns now need."""
        window = windows.get(name)
        if window is None:
            return
        with_columns(window)
        box = fitted(window, keep_width=False)
        resize_sections({name: box})
        window.update()
        return box

    own_sizes = {}  # section name -> the sizes TurboHUD gave it by itself since its layout was loaded or saved
    sized_from = {}  # section name -> its size before resize_sections last changed it

    def own_size(name, before, after):
        """TurboHUD itself made a section `after` (width, height) from `before`: no change to the layout in use (current_preset)
        where `before` was none. Else a layout whose text now fits a little differently was (changed) as it was loaded
        (seen on 2026-12-23: the Pit stop at the start, the Standings in every layout)."""
        place = preset_places(settings.presets.get(last_preset, {}), windows, screens).get(name)
        sizes = own_sizes.setdefault(name, set())
        if tuple(before) in sizes or (
            place is not None
            and max(abs(before[0] - place.width), abs(before[1] - place.height)) <= PRESET_MATCH_PIXELS
        ):
            sizes.add(tuple(after))

    def fitted_by_itself(boxes):
        """Sections TurboHUD has just fitted by itself to what a race shows (resize_sections; {name: box}):
        the step Undo is at takes their sizes (LayoutHistory.amend), so going back is not undone by the fit.
        Inside a change of the player's (undoable) the fit is part of that change."""
        if not acting:
            for name, box in boxes.items():
                if name in sized_from:
                    own_size(name, sized_from[name], box[2:])
            show_current_preset()
        if history is None or acting:
            return

        def change(state):
            sections, *rest = state
            sized = dict(sections)
            for name, (_x, _y, width, height) in boxes.items():
                if name in sized:
                    sized[name] = replace(sized[name], width=width, height=height)
            return (sized, *rest)

        history.amend(change)

    def show_cars(folder):
        """The game's cars are drawn (`folder`): shown in the Pit stop section; None (the game not found, or another
        Unity version): no room kept for one."""
        if folder is not None:
            use_game_cars(folder)
        for name, window in windows.items():
            if not window.section.car:
                continue
            if folder is None:
                window.section = replace(window.section, car=False)
                box = fitted(window)
                resize_sections({name: box})
                fitted_by_itself({name: box})
            window.update()

    def fit_car_status(rows):
        """The Vehicle status box as tall as the rows the race shows (hud.car_status_section): an event without
        fuel, tire wear or damage has fewer than its four, and the panel is drawn to its rows (reported by
        the user on 2026-12-06: the panel shorter than its box). Its width kept: room added by hand. Without
        rows (between races) the box stays as it was."""
        window = windows.get('carstatus')
        kinds = status_kinds(rows or ())
        if window is None or not kinds or getattr(window, 'kinds', None) == kinds:
            return
        base = next(section for section in layout if section.name == 'carstatus')
        window.section = replace(car_status_section(base, kinds), spacing=window.section.spacing)
        window.kinds = kinds
        box = text_box(  # with the height added by hand (Section.extra in window.laid)
            window.laid, tuple(window.placement()), window.font, window.measure, window.ink, True, False
        )
        if box != tuple(window.placement()):
            resize_sections({'carstatus': box})
            fitted_by_itself({'carstatus': box})
            log.info('vehicle status: its box made for %s', ', '.join(kinds))

    def set_status_parts(parts):
        """What Vehicle status shows, from its options in the move-mode panel (asked for by the user on 2026-12-09):
        its box refitted to them at once."""
        nonlocal settings
        parts = tuple(part for part in STATUS_PARTS if part in parts) or settings.car_status_parts
        settings = replace(settings, car_status_parts=parts)
        panel.set_status_parts(parts)
        window = windows.get('carstatus')
        if window is not None:
            with_status_parts(window)
            box = text_box(
                window.laid, tuple(window.placement()), window.font, window.measure, window.ink, True, False
            )
            resize_sections({'carstatus': box})
            fitted_by_itself({'carstatus': box})
            window.update()
        save()
        log.info('vehicle status shows: %s', ', '.join(parts))

    settled = Settled()

    def mouse_held():
        """Whether the player holds the mouse button, also in a drag the system runs itself, where it tells."""
        asked = getattr(native, 'mouse_held', None)
        return QGuiApplication.mouseButtons() != Qt.NoButton or (asked is not None and asked())

    def in_hand(window):
        """Move mode: `window` is being dragged or sized, or was a moment ago: not to be fitted now (hud.Settled)."""
        if locked:
            return False
        held = window.moving or window.resizing_by_hand or mouse_held()
        return not settled.still(window.section.name, tuple(window.placement()), held, time.monotonic())

    def fit_standings_rows(window, rows):
        """The Standings' box as tall as the rows it shows (hud.first_rows): 10 drivers, not the 20 its
        samples hold (asked for by the user on 2026-12-06). Its width as it is. Nearby cars' too (ROW_FITTED:
        reported by the user on 2026-12-06, its box stayed as it was with fewer cars ahead or behind, and with
        the short list). Without rows (between races)
        the box stays; refitted when the rows' number changes, or when something else set its height (a
        preset, a column, a text size)."""
        if not rows or window.resizing_by_hand or in_hand(window):
            # Not while the player resizes it: fitted on every frame of a race, it went back at once (reported for
            # the Mac on 2026-12-07). The height given by hand is kept after (resized_by_hand).
            return
        x, y, width, height = window.placement()
        rules = tuple(row.rule for row in rows)  # a multi-class race's room between its classes counted too
        if getattr(window, 'rows_fit', None) == (len(rows), height, rules):
            return
        tall = text_box(
            first_rows(window.laid, len(rows), rules),
            (x, y, width, height),
            window.font,
            window.measure,
            window.ink,
            True,
            False,
        )[3]  # with the height added by hand (Section.extra in window.laid)
        window.rows_fit = (len(rows), tall, rules)
        if tall != height:
            resize_sections({window.section.name: (x, y, width, tall)})
            fitted_by_itself({window.section.name: (x, y, width, tall)})
            log.info('%s: its box made for %d rows', ROW_FITTED[window.section.name], len(rows))

    def fit_board(name, view):
        """A board's box (FITTED_BOARDS) as tall as all its drivers need at its width, down to the screen's foot at the most (asked for by the
        user on 2026-12-24): its width alone sets how large the text is. Without that event the box stays."""
        window = windows[name]
        if (
            not isinstance(view, (HillView, SumoView, DeathmatchView, TagView))
            or window.resizing_by_hand
            or in_hand(window)
        ):
            return
        x, y, width, height = window.placement()
        screen = screen_of((x, y, width, 1), usable)
        tall = board_height(width, view.least_rows)
        if screen is not None:
            tall = max(min(tall, screen[1] + screen[3] - y), board_height(width, 1))
        if tall != height:
            resize_sections({name: (x, y, width, tall)})
            fitted_by_itself({name: (x, y, width, tall)})
            log.info('%s: its box made for %d drivers', name, len(view.drivers))

    def fit_standings_room(facts, made_up=False):
        """The Standings' box refitted where the drivers now need other optional columns (a clan
        tag, the overall place) than it was made for: before their rows are drawn, so no row is
        drawn in a box too narrow for it. Within an event only wider (StandingsRoom)."""
        standings_room.seen(facts, made_up)
        nearby = windows.get('players')
        if nearby is not None and nearby.fuel_room != (
            settings.nearby_fuel and 'fuel' in standings_room.facts
        ):
            fitted_by_itself({'players': refit_nearby()})
            log.info('nearby cars: %s', 'room for fuel' if nearby.fuel_room else 'no room for fuel')
        for name in STANDINGS if made_up else (standings_now(),):  # the preview fills both
            window = windows.get(name)
            if window is None:
                continue
            options = standings_options(settings, name)
            used = standings_room.used(standings_columns(options), options.clan_tags, options.classes)
            if getattr(window, 'room', None) == used:
                continue
            fitted_by_itself({name: refit_standings(name)})
            log.info(
                '%s: room for %s',
                ROW_FITTED[name],
                ', '.join(sorted(used)) or 'no clan tag nor overall place',
            )

    def arena_event():
        """Whether the event now is an arena one; None between events."""
        state = live.snapshot().state if live is not None else None
        return None if state is None else bool(state.arena)

    def standings_now():
        """The Standings (STANDINGS) of the event now; between events the one of the page open in move mode."""
        arena = arena_event()
        if arena is None:
            arena = not locked and panel is not None and panel.event_side == 'arena'
        return 'arenatimes' if arena else 'laptimes'

    def standings_key(name, key):
        """An option's key in the settings window for the Standings `name` (STANDINGS)."""
        return ARENA_PREFIX + key if name == 'arenatimes' else key

    def set_standings_option(name, key, on):
        """An option (a field of StandingsOptions) of the Standings `name` (STANDINGS) alone, from its card."""
        nonlocal settings
        settings = with_standings_options(settings, name, **{key: on})
        show_option(standings_key(name, key), on)
        if key in STANDINGS_REFIT:
            refit_standings(name)
        if key == 'standings_arrows' and live is not None:
            position_arrows.reset()  # turned on again, only a change from then on has an arrow
        save()
        log.info('%s: %s %s', ROW_FITTED[name], key, 'on' if on else 'off')

    def set_nearby_tyre_wear(shown):
        """The option Tire wear in Nearby cars (its compound rings)."""
        nonlocal settings
        settings = replace(settings, nearby_tyre_wear=shown)
        show_option('nearby_tyre_wear', shown)
        save()
        log.info('tire wear in nearby cars %s', 'on' if shown else 'off')

    def set_standings_column(name, field, column, shown):
        """A column (LAP_COLUMNS) of the Standings `name` (STANDINGS) on or off, from its card: `field` lap_columns, or
        narrow_columns for its narrow view."""
        nonlocal settings
        options = standings_options(settings, name)
        kept = set(getattr(options, field))
        kept = kept | {column} if shown else kept - {column}
        settings = with_standings_options(
            settings, name, **{field: tuple(c for c in LAP_COLUMNS if c in kept)}
        )
        narrow = field == 'narrow_columns'
        show_option(standings_key(name, f'{"narrow" if narrow else "column"}_{column}'), shown)
        if options.standings_narrow or not narrow:
            refit_standings(name)
        save()
        log.info(
            '%s: %scolumn %s %s',
            ROW_FITTED[name],
            'narrow view ' if narrow else '',
            column,
            'on' if shown else 'off',
        )

    def set_standings_narrow(name, narrow):
        """The narrow view of the Standings `name` on or off: its box as wide as the view's columns need."""
        nonlocal settings
        if narrow == standings_options(settings, name).standings_narrow:
            return
        if name in windows:
            windows[name].blend()
        settings = with_standings_options(settings, name, standings_narrow=narrow)
        show_option(standings_key(name, 'standings_narrow'), narrow)
        refit_standings(name)
        save()
        log.info('%s: %s view', ROW_FITTED[name], 'narrow' if narrow else 'full')

    def toggle_standings_narrow():
        """The narrow view's key, controller button or command: of the Standings the event now shows."""
        name = standings_now()
        set_standings_narrow(name, not standings_options(settings, name).standings_narrow)

    def set_narrow_button(button):
        """The controller button for the narrow view ('' for none), kept for the next start."""
        nonlocal settings
        settings = replace(settings, narrow_button=button)
        narrow_button.button = button
        show_narrow_button()
        save()
        log.info('controller button for the narrow view: %s', button or 'none')

    def show_narrow_button():
        """The chosen button in the settings, no longer waiting for one."""
        if settings_window is not None:
            settings_window.show_narrow_button(button_label(narrow_button.button))
        watch_narrow_button()

    def watch_narrow_button():
        """Its presses looked for only while there is one, or one to choose (it or the names')."""
        if not any(button.busy for button in (narrow_button, names_button, *layout_buttons.values())):
            button_timer.stop()
        elif not button_timer.isActive():
            narrow_button.forget()
            button_timer.start(BUTTON_MS)

    def want_narrow_button(wanted):
        """Set… in the settings: the next button pressed is the one (or, clicked again, no longer)."""
        narrow_button.wait(wanted)
        watch_narrow_button()

    def tsu_has_controller():
        return for_tsu(native)

    def layouts_have_controller():
        """Whether a press may step through the layouts: not on the design screen, whose design it would cover."""
        return design is None and for_layouts(native, not locked)

    def look_at_narrow_button():
        """The controller's presses, taken once for all the buttons (the narrow view's, the names' and the layouts');
        while one waits to be chosen, a press switches nothing."""
        pressed = narrow_button.pad.pressed()
        choosing = any(button.waiting for button in (narrow_button, names_button, *layout_buttons.values()))
        happened = narrow_button.look(tsu_has_controller, pressed)
        if happened == 'chosen':
            set_narrow_button(narrow_button.button)
        elif happened == 'gave up':
            show_narrow_button()
        elif happened == 'pressed' and not choosing:
            log.info('controller button %s pressed', narrow_button.button)
            toggle_standings_narrow()
        happened = names_button.look(tsu_has_controller, pressed)
        if happened == 'chosen':
            set_names_button(names_button.button)
        elif happened == 'gave up':
            show_names_button()
        elif happened == 'pressed' and not choosing and car_names is not None:
            log.info('controller button %s pressed: names above the cars', names_button.button)
            set_car_names(not settings.car_names)
        for which, button in layout_buttons.items():
            happened = button.look(layouts_have_controller, pressed)
            if happened == 'chosen':
                set_layout_button(which, button.button)
            elif happened == 'gave up':
                show_layout_button(which)
            elif happened == 'pressed' and not choosing:
                log.info('controller button %s pressed: the %s layout', button.button, which)
                step_layout(1 if which == 'next' else -1)
                break

    def set_layout_button(which, name):
        """The controller button for the layout before or after ('' for none), kept for the next start. One button
        cannot do both: the other one gives it up."""
        nonlocal settings
        other = 'back' if which == 'next' else 'next'
        chosen = {which: name}
        if name and layout_buttons[other].button == name:
            chosen[other] = ''
        settings = replace(settings, **{f'layout_{each}_button': button for each, button in chosen.items()})
        for each, button in chosen.items():
            layout_buttons[each].button = button
            show_layout_button(each)
            log.info('controller button for the %s layout: %s', each, button or 'none')
        save()

    def show_layout_button(which):
        if panel is not None:
            panel.layouts.show_layout_button(which, button_label(layout_buttons[which].button))
        watch_narrow_button()

    def want_layout_button(which, wanted):
        layout_buttons[which].wait(wanted)
        watch_narrow_button()

    def step_layout(step):
        """The next reachable layout (`step` 1) or the one before (-1), from the one loaded or saved last."""
        listed = in_order(settings.presets, settings.preset_order)
        number = next_reachable(listed, settings.reachable, last_preset, step)
        if number is None:
            log.info('no other reachable layout')
            if not locked:
                preset_status('No other layout is ticked Reachable', done=False)
        else:
            load_preset_by_hand(number)

    def set_reachable(number, on):
        """Whether the two buttons step to a preset."""
        nonlocal settings
        kept = set(settings.reachable) - {number}
        settings = replace(settings, reachable=tuple(sorted(kept | {number} if on else kept)))
        write_settings()
        log.info('preset %d: %s', number, 'reachable' if on else 'not reachable')

    def move_preset(number, step):
        """A preset one line up (-1) or down (1) in the Layouts page's list, which the two buttons follow."""
        nonlocal settings
        order = moved_in_order(settings.presets, settings.preset_order, number, step)
        settings = replace(settings, preset_order=order)
        write_settings()
        log.info('presets in order: %s', in_order(settings.presets, order))

    def set_names_button(button):
        """The controller button for the names above the cars ('' for none), kept for the next start."""
        nonlocal settings
        settings = replace(settings, names_button=button)
        names_button.button = button
        show_names_button()
        save()
        log.info('controller button for the names above the cars: %s', button or 'none')

    def show_names_button():
        if settings_window is not None:
            settings_window.show_names_button(button_label(names_button.button))
        watch_narrow_button()

    def want_names_button(wanted):
        names_button.wait(wanted)
        watch_narrow_button()

    def set_names_key(key):
        """The keyboard key for the names above the cars ('vk:78:N', '' for none), kept for the next start."""
        nonlocal settings
        settings = replace(settings, names_key=key)
        if settings_window is not None:
            settings_window.show_names_key(names_key_label(key))
        save()
        log.info('key for the names above the cars: %s', names_key_label(key) or 'none')
        watch_names_key()

    def watch_names_key():
        """Its state looked at, NAMES_KEY_MS apart, only while there is one."""
        if names_key_code(settings.names_key) is None:
            names_key_timer.stop()
        elif not names_key_timer.isActive():
            names_key.look(None)
            names_key_timer.start(NAMES_KEY_MS)

    def look_at_names_key():
        """A press of the names' key while TSU is in front switches them; TSU gets the key as ever."""
        code = names_key_code(settings.names_key)
        down = native.key_down(code) if code is not None and tsu_has_controller() else None
        if names_key.look(down):
            log.info('%s pressed: names above the cars', names_key_label(settings.names_key))
            set_car_names(not settings.car_names)

    def set_nearby_short(short):
        """Nearby cars' short list on or off: its box as tall as its rows now need."""
        nonlocal settings
        settings = replace(settings, nearby_short=short)
        show_option('nearby_short', short)
        refit_nearby()
        save()
        log.info(
            'nearby cars: %s', 'the leader and the cars next to you' if short else '3 ahead and 3 behind'
        )

    def set_points_all(on):
        """The option Every driver in Session points: its box as tall as its rows now need."""
        nonlocal settings
        settings = replace(settings, points_all=on)
        show_option('points_all', on)
        window = windows.get('points')
        if window is not None:
            with_points(window)
            place = tuple(window.placement())
            box = text_box(window.laid, place, window.font, window.measure, window.ink, True, False)
            resize_sections({'points': box})
            window.update()
        save()
        log.info('session points: %s', 'every driver' if on else 'the leader and the drivers next to you')

    def set_nearby_codes(on):
        """The option Three-letter names in Nearby cars: its box fitted to them."""
        nonlocal settings
        settings = replace(settings, nearby_codes=on)
        show_option('nearby_codes', on)
        refit_nearby(keep_width=False)
        save()
        log.info('three-letter names in nearby cars %s', 'on' if on else 'off')

    def set_nearby_fuel(on):
        """The option Fuel in Nearby cars: its box with room for the bars, or without."""
        nonlocal settings
        settings = replace(settings, nearby_fuel=on)
        show_option('nearby_fuel', on)
        refit_nearby(keep_width=on)
        save()
        log.info('fuel in nearby cars %s', 'on' if on else 'off')

    def refit_nearby(keep_width=True):
        """Nearby cars' box made again for its options (with_nearby) and fitted to it: as tall as its rows, as wide
        as it was where `keep_width`, else as its content (the codes on or off: narrower or wider)."""
        window = windows.get('players')
        if window is not None:
            with_nearby(window)
            place = text_box(
                window.laid,
                tuple(window.placement()),
                window.font,
                window.measure,
                window.ink,
                keep_width,
                False,
            )
            resize_sections({'players': place})
            window.update()
            return place
        return None

    def show_colours():
        """Each section in the colours the settings choose for it (colour-blind, Legacy or TurboHUD's own,
        asked for by the user on 2026-11-21), drawn again where that changed."""
        for name, window in windows.items():
            chosen = (settings.colour_blind, settings.colour_blind_sections)
            blind = colour_blind_for(name, *chosen)
            legacy = legacy_for(name, *chosen, settings.legacy_colours)
            if (window.colour_blind, window.legacy) != (blind, legacy):
                window.colour_blind, window.legacy = blind, legacy
                window.update()

    def set_colour_blind(mode, chosen):
        """Colour-blind friendly colours off, for every section or for those `chosen` (the settings window)."""
        nonlocal settings
        settings = replace(settings, colour_blind=mode, colour_blind_sections=tuple(chosen))
        show_colours()
        save()
        log.info(
            'colour-blind friendly colours: %s%s',
            mode,
            f' ({", ".join(chosen) or "none"})' if mode == 'chosen' else '',
        )

    def set_legacy_colours(on):
        """The car sections' bars in TSU's own colours, or TurboHUD's."""
        nonlocal settings
        settings = replace(settings, legacy_colours=on)
        show_option('legacy_colours', on)
        show_colours()
        save()
        log.info('legacy colours %s', 'on' if on else 'off')

    def set_compass_colourblind(on):
        """The compass's needle and N in the colour-blind blue, or red."""
        nonlocal settings
        settings = replace(settings, compass_colourblind=on)
        show_option('compass_colourblind', on)
        for window in windows.values():
            window.compass_colourblind = on
            if window.section.drawing == 'compass':
                window.update()
        save()
        log.info('compass in colour-blind colours %s', 'on' if on else 'off')

    def set_compass_sun(on):
        """The compass's north from the track's sun, or up on the track map (at the next read)."""
        nonlocal settings
        settings = replace(settings, compass_sun=on)
        show_option('compass_sun', on)
        for window in windows.values():
            window.compass_sun = on  # move mode's sample
            if window.section.drawing == 'compass':
                window.update()
        save()
        log.info('compass north %s', 'from the sun' if on else 'up on the track map')

    def set_map_others(others):
        nonlocal settings
        settings = replace(settings, map_others=others)
        show_option('map_others', others)
        save()
        log.info('other cars on the track map %s', 'on' if others else 'off')

    def relearn_track():
        """Forget the current track's map; the next clean lap learns it again."""
        if arena_map is not None and arena_map.relearn():
            return
        if track_map is None or not track_map.relearn():
            log.info('relearn the track map: no track known yet')

    def set_delta_against(key):
        """The lap the delta compares with (its cards in the move-mode panel)."""
        nonlocal settings
        settings = replace(settings, delta_against=key)
        panel.set_delta_against(key)  # on the other card too
        show_saved_lap()
        save()
        log.info('the delta compares with: %s', key)

    def show_saved_lap():
        """The time of the lap kept for that choice, on the cards' button."""
        kept = (
            saved_laps.lap(settings.delta_against) if saved_laps and settings.delta_against in KEPT else None
        )
        panel.set_delta_lap(format_time(kept[-1]) if kept else '')

    def forget_lap():
        if saved_laps is not None:
            saved_laps.forget(settings.delta_against)
            show_saved_lap()

    def relearn_available():
        available = (track_map is not None and track_map.has_track) or (
            arena_map is not None and arena_map.has_arena
        )
        relearn_action.setEnabled(available)
        panel.set_relearn_available(available)

    mover = GroupMover()
    group_moving = False  # a group followed a drag at the last look

    history = None  # made once the panel is there
    acting = 0  # an Undo step being made (undoable): what TurboHUD fits meanwhile belongs to it

    def layout_state():
        """The sections as they are now and the presets: what Undo goes back through."""
        found = placements()
        sections = {}
        for name, window in windows.items():
            sections[name] = section_place(window, found.get(name) or window.placement())
        return (
            sections,
            settings.presets,
            settings.font_size,
            settings.font_family,
            settings.preset_fonts,
            settings.hud_style,
            settings.preset_styles,
            # Since 2026-12-11, so that Undo brings a deleted preset back whole (its colours were lost before).
            settings.preset_colours,
            settings.preset_names,
            settings.auto_presets,
            settings.preset_keys,
            settings.preset_cameras,
        )

    def undoable(action):
        """A change from a button or a shortcut: one step for Undo. A drag it comes right
        after counts as a step of its own."""

        def run(*arguments):
            nonlocal acting
            history.record(layout_state())
            acting += 1
            try:
                action(*arguments)
            finally:
                acting -= 1
            state = layout_state()
            history.record(state)
            show_history(state)
            if not acting and design is None:
                keep_options(state[0])

        return run

    def keep_options(sections):
        """What an action changed in `sections` {name: SectionPlace} besides their boxes, kept in the settings at once
        where it did not do so itself, so the panel says (changed) whatever the action (reported by the user on 2026-12-23: a
        section turned on or off waited for the lock). The boxes stay the settings': the desktop's may lag behind."""
        nonlocal settings
        kept = with_options(settings.sections, sections)
        if kept != settings.sections:
            settings = replace(settings, sections=kept, backdrop=all_tinted())
            write_settings()

    @undoable
    def set_group(name, group):
        windows[name].group = group
        mover.known.clear()  # start comparing afresh
        save()
        log.info('section %s in group %s', name, group or '(none)')

    def take_out_of_groups(names):
        for name in names:
            windows[name].group = ''
            panel.set_group(name, '')
        mover.known.clear()  # start comparing afresh
        save()

    @undoable
    def ungroup_all():
        """Every section out of its group (the panel's Ungroup all; asked for by the user on 2026-11-20)."""
        grouped = [name for name, window in windows.items() if window.group]
        take_out_of_groups(grouped)
        log.info('ungrouped: %s', ', '.join(grouped) or 'none were grouped')

    @undoable
    def ungroup(group):
        """The sections of one group out of it (the panel's letters below the list; asked for by the user on
        2026-12-09)."""
        members = [name for name, window in windows.items() if window.group == group]
        take_out_of_groups(members)
        log.info('group %s ungrouped: %s', group, ', '.join(members) or 'none was in it')

    # Move mode on Wayland: Qt does not know where the sections are, so their place labels follow
    # what the desktop says at each look (on Windows and the Mac each window shows its own as it moves).
    seen_places = {}

    def show_moved_places(sections):
        if getattr(native, 'placement', None) is None:
            return
        for name, place in sections.items():
            box = (place.x, place.y, place.width, place.height)
            if seen_places.get(name, box) != box:
                windows[name].show_place(box)
            seen_places[name] = box

    def placements():
        batch = getattr(native, 'placements', None)
        if batch is not None:
            found = batch(list(windows.values()))
            return {name: found[id(w)] for name, w in windows.items() if id(w) in found}
        return {name: w.placement() for name, w in windows.items()}

    def flags_combined(current):
        """Locked, both flags out and placed to overlap: the yellow box alone, with a blue frame
        where the player wants it (turbohud.core.flagstack)."""
        yellow, blue = windows.get('yellowflag'), windows.get('blueflag')
        if not locked or yellow is None or blue is None:
            return False
        return combined(
            yellow.placement(),
            blue.placement(),
            yellow.wanted and bool(current.get('yellowflag')),
            blue.wanted and current.get('blue') is not None,
        )

    def move_window(window, place, settle):
        native_move = getattr(native, 'move_window', None)
        if native_move is not None:
            native_move(window, place, settle)
        else:
            window.setGeometry(*place)
        if getattr(window, 'on_canvas', False):  # a section's window (not the design frame)
            window.update()  # a hidden window does not draw itself again: the canvas does

    still = {}  # move mode: where each shown section was at the last check (keep_on_screens)

    def keep_on_screens():
        """Move mode: a section dragged partly off its screen (past its bottom edge, reported by the user on
        2026-12-09) moved back wholly onto it once it stays put, a group as one so that it keeps its shape.
        Never during a drag or a resize: only what stood still since the last check."""
        nonlocal still
        busy = group_moving or mouse_held()
        if busy or any(w.moving or w.resizing_by_hand for w in windows.values()):
            still = {}
            return
        places = {name: tuple(place) for name, place in placements().items() if windows[name].wanted}
        settled = {name: place for name, place in places.items() if still.get(name) == place}
        pulled = pull_onto_screens(places, settled, screens)
        still = {**places, **pulled}
        if pulled and history is not None:
            # No step of its own: Undo put it back over the edge, it was pulled in again, and the next Undo took only that back,
            # for ever (found on 2026-12-30: after All, Undo did nothing).
            history.amend(lambda state: pulled_along(state, settled, pulled))

    def pull_onto_screens(places, settled, onto):
        """The sections of `places` {name: box} that stick out of the screens `onto` moved wholly onto them, a group
        as one; only those whose boxes are all in `settled`. The boxes moved to, {name: box}."""
        units = {}  # a group's sections together, every other section on its own
        for name in places:
            units.setdefault(windows[name].group or f' {name}', []).append(name)
        boxes = {}
        for names in units.values():
            if any(name not in settled for name in names):
                continue
            left = min(settled[name][0] for name in names)
            top = min(settled[name][1] for name in names)
            right = max(settled[name][0] + settled[name][2] for name in names)
            bottom = max(settled[name][1] + settled[name][3] for name in names)
            x, y, _w, _h = kept_on_screen((left, top, right - left, bottom - top), onto)
            if (x, y) != (left, top):
                for name in names:
                    bx, by, bw, bh = settled[name]
                    boxes[name] = (bx + x - left, by + y - top, bw, bh)
        if boxes:
            resize_sections(boxes)
            for name, box in boxes.items():
                log.info('section %s: moved back onto its screen, to %s', name, box)
        return boxes

    def follow_groups(now):
        """Move mode: move the rest of a group along with the section being dragged; once
        the drag is over, settle the moved ones (workspace and pin on Hyprland)."""
        nonlocal group_moving
        groups = {name: w.group for name, w in windows.items()}
        moves = mover.follow(placements(), groups, now)
        for name, place in moves.items():
            move_window(windows[name], place, settle=False)
        if group_moving and not moves:
            for name, window in windows.items():
                if window.group and name in mover.known:
                    move_window(window, mover.known[name], settle=True)
        group_moving = bool(moves)

    set_backdrop = undoable(set_backdrop)

    @undoable
    def set_tint(name, tint):
        windows[name].backdrop = tint
        windows[name].update()
        show_all_tinted()
        save()
        log.info('section %s: tint %s', name, 'on' if tint else 'off')

    @undoable
    def set_section_tint_strength(name, strength):
        """A section's own tint strength from its card in the move-mode panel (asked for by the user on
        2026-12-09): 0 to 100, or below 0 for the Look page's, for all."""
        window = windows[name]
        window.tint_level = None if strength < 0 else strength
        window.update()
        if group_tints is not None:
            group_tints.refresh()
        save()
        log.info(
            'section %s: tint strength %s', name, 'global' if window.tint_level is None else window.tint_level
        )

    @undoable
    def set_text_centred(name, centred):
        window = windows[name]
        laid = window.laid
        window.text_centred = centred
        if window.laid != laid:  # a layout that keeps it centred (styles.layout_of): its box fitted to it
            resize_sections({name: fitted(window)})
        window.update()
        save()
        log.info('section %s: text %s', name, 'in the middle' if centred else 'at the left')

    @undoable
    def align(name, across, down):
        """Centre a section on the screen that holds it (the panel's Centre buttons); on the
        design screen, in its frame."""
        window = windows[name]
        place = tuple(window.placement())
        screen = design[1] if design is not None else screen_of(place, screens)
        if screen is None:
            return
        target = centred(place, screen, across, down)
        move_window(window, target, settle=True)
        mover.known[name] = target  # TurboHUD moved it: its group stays where it is
        mover.pending[name] = (target[:2], time.monotonic() + 1.0)
        if design is None:
            save()
        log.info(
            'section %s centred%s%s at %s', name, ' across' if across else '', ' down' if down else '', target
        )

    def type_place(name, which, value):
        """A number typed in a section's X, Y, W or H box on its card (asked for by the user on 2026-12-09), counted as
        its place label counts (place_numbers): X and Y move it as a nudge does, so its group follows and Undo takes
        it as a drag; W and H size it as a drag at its right or bottom edge does (type_size)."""
        window = windows[name]
        place = tuple(window.placement())
        frame = design[1:3] if design is not None else None
        target = typed_place(place, screens, which, value, frame)
        if which in ('x', 'y'):
            move_window(window, target, settle=True)
            log.info('section %s: %s typed, to %s', name, which.upper(), target)
        else:
            type_size(name, place, target)
            if panel is not None:  # a size past the screen's edge was kept within it: the box says so at once
                panel.show_places(
                    {name: place_numbers(tuple(window.placement()), screens, frame)}, typed=True
                )

    @undoable
    def type_size(name, place, target):
        window = windows[name]
        box = tuple(window.typed_size(place, target[2], target[3]))
        resize_sections({name: box})
        fit = getattr(window, 'rows_fit', None)
        if fit is not None:  # a box fitted to the race's rows keeps the height typed (as resized_by_hand)
            window.rows_fit = (fit[0], box[3], *fit[2:])
        save()
        log.info('section %s: size typed, to %s', name, box)

    @undoable
    def lay_teams(stack):
        """The Teams one under another or side by side (its card's Layout): its box changes shape, so a layout keeps it."""
        resize_sections({'teams': laid_box(tuple(windows['teams'].placement()), stack)})
        save()
        log.info('teams: %s', 'one under another' if stack else 'side by side')

    @undoable
    def turn_pitch(lying):
        """The Pitch map to lie or stand (its card's Direction; the user, 2026-12-23): its box turned, so a layout keeps it."""
        resize_sections({'pitchmap': turned_box(tuple(windows['pitchmap'].placement()), lying)})
        save()
        log.info('pitch map: %s', 'lying' if lying else 'upright')

    def set_seconds(name, seconds):
        """When the blue flag or the proximity radar shows, from the settings window."""
        nonlocal settings
        settings = replace(settings, **{name: seconds})
        save()
        log.info('%s: %.1f s', name, seconds)

    def set_tint_level(strength):
        """The tint's strength from the settings window: every section and group tint drawn again with it."""
        nonlocal settings
        if strength == settings.tint_strength:
            return
        settings = replace(settings, tint_strength=strength)
        set_tint_strength(strength)
        for window in windows.values():
            window.update()
        if group_tints is not None:
            for tint in group_tints.tints.values():
                tint.update()
        save()
        log.info('tint strength: %d', strength)

    def use_style_colours(colours, why):
        """The HUD styles drawn in `colours` ({style: (accent, panel)}) from now on: a palette or swatch picked, or a
        preset or layout file loaded with its colours (asked for by the user on 2026-12-10)."""
        nonlocal settings
        colours = {name: pair for name, pair in colours.items() if any(pair)}
        if colours == settings.style_colours:
            return
        settings = replace(settings, style_colours=colours)
        set_style_colours(colours)
        panel.set_style_colours(colours)
        for window in windows.values():
            window.update()
        save()
        log.info(
            'style colours (%s): %s',
            why,
            ', '.join(
                f'{name} {accent or "own"}/{tone or "own"}'
                for name, (accent, tone) in sorted(colours.items())
            )
            or 'as made',
        )

    def set_style_colour(style, accent, tone):
        """One HUD style's accent and panel colour, from the Colours page ('' the style's own)."""
        use_style_colours({**settings.style_colours, style: (accent, tone)}, 'chosen')

    def set_reads(reads):
        """How often a race is read, from the settings window."""
        nonlocal settings
        settings = replace(settings, reads_per_second=reads)
        save()
        apply_reads()

    def set_theme(theme):
        """New colours from the settings window: every section draws with them."""
        nonlocal settings
        settings = replace(settings, theme=theme)
        for window in windows.values():
            window.theme = theme
            window.update()
        save()
        log.info(
            'colours: text %s, highlight %s, outline %s',
            theme.text_color,
            theme.accent_color,
            theme.outline_color,
        )

    @undoable
    def resize_all(factor):
        """Every section bigger or smaller by `factor`, from its top-left corner: the text
        sections by their text sizes, the drawings by their boxes."""
        nonlocal settings

        def stepped(font):
            moved = round(font * factor)
            moved = moved if moved != font else font + (1 if factor > 1 else -1)
            return min(max(moved, FONT_SIZES[0]), FONT_SIZES[1])

        settings = replace(settings, font_size=stepped(settings.font_size))
        for window in text_windows().values():
            window.own_font = stepped(window.own_font) if window.own_font else None
            window.font = window.own_font or settings.font_size
        resize_sections({name: fitted(window) for name, window in text_windows().items()})
        show_fonts()
        for name, window in windows.items():
            if is_text_section(window.section):
                continue
            x, y, width, height = window.placement()
            place = (x, y, max(MIN_SECTION, round(width * factor)), max(MIN_SECTION, round(height * factor)))
            move_window(window, place, settle=True)
            mover.known[name] = place  # TurboHUD resized it: not a drag
        save()
        log.info('all sections %s', 'bigger' if factor > 1 else 'smaller')

    def make_settings():
        """The settings, as pages of the panel (asked for by the user on 2026-12-08: one window, not three)."""
        nonlocal settings_window
        if settings_window is None:
            settings_window = SettingsWindow(
                native,
                window_flags(),
                settings.theme,
                settings.blue_seconds,
                settings.radar_seconds,
                settings.reads_per_second if live is not None else None,
                options(),
                colours=(
                    settings.colour_blind,
                    settings.colour_blind_sections,
                    [
                        (s.name, s.label)
                        for s in layout
                        if s.name not in NO_COLOUR_CHOICE and s.name not in IMAGE_NAMES
                    ],
                ),
                hud_style=settings.hud_style,
                tint_strength=settings.tint_strength,
                narrow_button=None if narrow_button is None else button_label(settings.narrow_button),
                names_key=names_key_label(settings.names_key) if names_key is not None else None,
                names_button=(
                    None if names_button is None or car_names is None else button_label(settings.names_button)
                ),
                cameras=(
                    (settings.spectating_camera, settings.recording_camera, settings.soccer_camera)
                    if live is not None and watch_camera.available
                    else None
                ),
                rumble_strength=(
                    settings.rumble_strength if rumble is not None and rumble.available else None
                ),
            )
            setters = {
                'mph': set_mph,
                'backdrop': set_backdrop,
                'borders': set_borders,
                'group_tint': set_group_tint,
                'grid': set_grid,
                'radar_cone': set_radar_cone,
                'radar_lines': set_radar_lines,
                'radar_cockpit_only': set_radar_cockpit_only,
                'map_others': set_map_others,
                'compass_colourblind': set_compass_colourblind,
                'legacy_colours': set_legacy_colours,
                'compass_sun': set_compass_sun,
                'nearby_short': set_nearby_short,
                'nearby_codes': set_nearby_codes,
                'points_all': set_points_all,
                'nearby_fuel': set_nearby_fuel,
                'sector_bars': set_sector_bars,
                'final_lap': set_final_lap,
                **{
                    key: partial(set_watched_option, key)
                    for key in (
                        'watched_at_once',
                        'watched_stays',
                        'arena_watched_at_once',
                        'arena_watched_stays',
                    )
                },
                'gauges_stacked': set_gauges_stacked,
                'quit_with_tsu': set_quit_with_tsu,
                'start_tsu': set_start_tsu,
                'hide_behind': set_hide_behind,
                'camera_control': set_camera_control,
                'auto_director': set_auto_director,
                'click_to_watch': set_click_to_watch,
                'hide_tsu_hud': set_hide_tsu_hud,
                'car_names': set_car_names,
                'car_name_codes': set_car_name_codes,
                'ball_arrow': set_ball_arrow,
                'pitch_see_through': set_pitch_see_through,
                'rumble': set_rumble,
                'rumble_contact': set_rumble_contact,
                'rumble_soccer': set_rumble_soccer,
                'hints': set_hints,
                'layout_name': set_layout_name,
                'rockets_said': set_rockets_said,
                'race_summary': set_race_summary,
                'start_message': set_start_message,
                'start_at_login': set_start_at_login,
                'yellow_flags': set_yellow_flags,
                'blue_frame': set_blue_frame,
                'gear': set_gear,
                'steering': set_steering,
                'nearby_tyre_wear': set_nearby_tyre_wear,
            }
            for name in STANDINGS:
                for key in (
                    'classes',
                    'clan_tags',
                    'team_tags',
                    'tyre_wear',
                    'standings_arrows',
                    'leader_row',
                    'best_gap',
                    'driver_codes',
                ):
                    setters[standings_key(name, key)] = partial(set_standings_option, name, key)
                setters[standings_key(name, 'standings_narrow')] = partial(set_standings_narrow, name)
                for column in LAP_COLUMNS:
                    for kind, field in (('column', 'lap_columns'), ('narrow', 'narrow_columns')):
                        setters[standings_key(name, f'{kind}_{column}')] = partial(
                            set_standings_column, name, field, column
                        )
            settings_window.option_changed.connect(lambda key, on: setters[key](on))
            settings_window.reads_changed.connect(set_reads)
            settings_window.tint_changed.connect(set_tint_level)
            settings_window.colour_blind_changed.connect(set_colour_blind)
            settings_window.theme_changed.connect(set_theme)
            settings_window.blue_seconds_changed.connect(lambda seconds: set_seconds('blue_seconds', seconds))
            settings_window.radar_seconds_changed.connect(
                lambda seconds: set_seconds('radar_seconds', seconds)
            )
            settings_window.resize_requested.connect(resize_all)
            if narrow_button is not None:
                settings_window.narrow_button_wanted.connect(want_narrow_button)
                settings_window.narrow_button_cleared.connect(lambda: set_narrow_button(''))
                settings_window.names_button_wanted.connect(want_names_button)
                settings_window.names_button_cleared.connect(lambda: set_names_button(''))
            if names_key is not None:
                settings_window.names_key_caught.connect(set_names_key)
                settings_window.names_key_cleared.connect(lambda: set_names_key(''))
            settings_window.camera_chosen.connect(set_watch_camera)
            if rumble is not None:
                settings_window.rumble_changed.connect(set_rumble_strength)
                settings_window.rumble_tried.connect(rumble.try_out)
            settings_window.about_requested.connect(lambda: show_about(panel))
            settings_window.key_access_requested.connect(show_key_access)
            settings_window.font_chosen.connect(set_font_family)
            settings_window.style_chosen.connect(set_hud_style)
            settings_window.fonts_folder_requested.connect(open_fonts_folder)
            settings_window.add_font_requested.connect(lambda: add_font(panel))
            panel.adopt_settings(settings_window)

    def open_settings():
        """Settings (the tray, --settings): move mode, with the panel's Look page open."""
        set_locked(False)
        if panel.simple:
            keep_simple_layout()  # the page is the full menu's, where Save does it
        panel.show_page('look')

    @undoable
    def set_wanted(name, wanted):
        windows[name].set_wanted(wanted)
        log.info('section %s %s', name, 'shown' if wanted else 'hidden')

    # The Simple menu (overlay.simple_menu, core.simple; asked for by the user on 2026-12-27): no section on another by anything
    # done in it, and its layout kept without a Save.
    simple_opened = (
        None  # the sections as move mode opened or a tab was picked: changed since, the layout is saved
    )
    simple_allowed = set()  # the pairs the layout was opened with on each other, or the player put so in this menu: they stay so (simple.parted)
    simple_stuck = set()  # the pairs no move parts: not tried again at every look
    simple_came_from = None  # the layout in use as move mode opened, back once locked between events

    def set_simple_menu(on):
        nonlocal settings
        if not on:
            keep_simple_layout()
        settings = replace(settings, simple_menu=on)
        write_settings()
        if on:
            design_end()  # the design screen is the full menu's
            begin_simple()
        log.info('menu: %s', 'simple' if on else 'full')

    def simple_numbers():
        """{kind (simple.KINDS): the number of its layout}, of those that have one."""
        choices = auto_choices()
        found = {key: auto_preset_key(mode, choices) for key, _name, mode in simple.KINDS}
        return {
            key: choices[mode] for key, mode in found.items() if mode and choices[mode] in settings.presets
        }

    def begin_simple():
        """Move mode opens in the Simple menu, or goes over to it: the list for the kind of event now, else for the kind the
        layout in use is for."""
        nonlocal simple_came_from
        current = preset_in_use()
        simple_came_from = current[0] if current else None
        numbers = simple_numbers()
        mode = session_presets.mode
        if mode is None:
            kind = next((key for key, number in numbers.items() if number == simple_came_from), 'race')
        elif arena_event():
            kind = 'arena'
        else:
            kind = 'watch' if watched_mode(mode) else 'race'
        show_simple_layout(kind)

    def show_simple_layout(kind):
        nonlocal simple_opened, simple_allowed
        simple_allowed = set(settings.simple_overlaps.get(last_preset, ()))
        simple_stuck.clear()
        log.info('simple menu: layout %s', last_preset)
        panel.simple_menu.set_kinds(simple_numbers())
        event = dict(EVENT_MODES).get(driven_mode(session_presets.mode or ''), '')
        if event == 'Team deathmatch':
            event = 'Deathmatch'  # the same section
        panel.simple_menu.shown = {name for name, window in windows.items() if window.wanted}
        panel.show_simple(kind, event if event in simple.EVENT_OF.values() else '')
        panel.set_side('arena' if kind == 'arena' else 'racing')
        simple_opened = layout_state()[0]
        # What a layout was saved with on each other is so by the player's own hand: opening it here moves nothing (reported by the
        # user on 2026-12-31: going over from the full menu moved a finished layout's sections, and saved it so).
        simple_allowed = simple.opened_with(shown_here(places_now()), simple_allowed)
        log.info('simple menu: left on each other: %s', sorted(simple_allowed) or 'none')

    def below_bars():
        """The screens without the menu bar at their top: a section moved there lay under it, and under a MacBook's notch."""
        return simple.below_bars(screens, usable)

    def shown_here(places):
        """Those of `places` {name: SectionPlace} that show in the kind of event the Simple menu is at."""
        return simple.counted(places, panel.simple_menu.kind)

    def allow_overlaps(places, names=None):
        """The sections of `places` on each other are so by the player's own hand (of `names` alone, where given): the Simple
        menu leaves them, also after a restart."""
        nonlocal settings
        lying = simple.overlapping(shown_here(places))
        simple_allowed.update(pair for pair in lying if names is None or names & set(pair))
        kept = {number: pairs for number, pairs in settings.simple_overlaps.items() if number != last_preset}
        if last_preset is not None and simple_allowed & lying:
            kept[last_preset] = tuple(sorted(simple_allowed & lying))
        if kept != settings.simple_overlaps:
            settings = replace(settings, simple_overlaps=kept)
            write_settings()

    def show_simple_kind(kind):
        """Races, Watching or Arena events picked: the layout so far kept, that kind's loaded. Undo begins afresh: a step back
        into the other layout would be saved as this one."""
        nonlocal history
        number = simple_numbers().get(kind)
        if number is None or kind == panel.simple_menu.kind:
            panel.simple_menu.kinds[panel.simple_menu.kind].setChecked(True)
            return
        keep_simple_layout()
        if last_preset != number:
            load_preset(number)
        history = LayoutHistory(layout_state())
        show_history(history.current)
        show_simple_layout(kind)

    def keep_simple_layout():
        """What was changed in the Simple menu saved into its layout, the one in use."""
        nonlocal simple_opened
        if simple_opened is None or design is not None:
            return
        if not taken_in_hand():
            set_apart(layout_state()[0])  # never saved on each other, however soon after a layout is loaded
        now = layout_state()[0]
        if now == simple_opened:
            return
        simple_opened = now
        current = preset_in_use()
        if current is not None and current[1]:
            keep_preset(current[0])

    def end_simple():
        """Locked from the Simple menu: its layout kept, then the one for the event now, or between events the one there was,
        where another was looked at."""
        nonlocal simple_opened
        keep_simple_layout()
        simple_opened = None
        number = simple_came_from
        if session_presets.mode is not None:
            number = session_presets.preset(session_presets.mode, auto_choices())[0] or number
        if number is not None and number in settings.presets and number != last_preset:
            load_preset(number)

    def quit_from_panel():
        if panel.simple:
            keep_simple_layout()
        app.quit()

    def places_now():
        """Each section's SectionPlace where TurboHUD last put it: right after a change the desktop's may lag behind."""
        return {
            name: section_place(window, mover.known.get(name) or window.placement())
            for name, window in windows.items()
        }

    def part_sections(first=None):
        """The sections moved apart that lie on each other (simple.parted), but for those the player put so, where all can
        be; else none, and the pairs left."""
        now = shown_here(places_now())
        places, left = simple.parted(now, simple_allowed, below_bars(), first)
        moved = {name: place for name, place in places.items() if place != now[name]}
        if moved and not left:
            put_places(moved)
            log.info('sections moved apart: %s', ', '.join(sorted(moved)))
        return left

    simple_seen = None  # move mode: where the sections were at the last check (keep_apart)

    def taken_in_hand():
        """The sections the player took hold of in the last moments (SectionWindow.taken_at), their groups with them."""
        since = time.monotonic() - TAKEN_SECONDS
        names = {
            name
            for name, window in windows.items()
            if window.taken_at is not None and window.taken_at > since
        }
        groups = {windows[name].group for name in names} - {''}
        return names | {name for name, window in windows.items() if window.group in groups}

    def keep_apart():
        """The Simple menu open: sections TurboHUD itself made larger (the Standings fitted to the rows shown, just after a
        layout is loaded) moved apart, as part of the step Undo is at. Never during a drag, and only what stood still since
        the last check."""
        nonlocal simple_seen
        busy = group_moving or mouse_held() or any(w.moving or w.resizing_by_hand for w in windows.values())
        now = None if busy or not panel.simple else layout_state()[0]
        if now is not None and taken_in_hand() and now != history.current[0]:
            now = None  # a drag not yet a step for Undo (LayoutHistory.look), which says what it put on what
        settled, simple_seen = now is not None and now == simple_seen, now
        if settled:
            set_apart(now)

    def set_apart(now):
        """The sections `now` {name: SectionPlace} moved apart that TurboHUD itself put on each other, no step for Undo."""
        now = shown_here(now)
        if not simple.overlapping(now) - simple_allowed - simple_stuck:
            return
        places, left = simple.parted(now, simple_allowed | simple_stuck, below_bars())
        simple_stuck.update(left)
        if left:
            log.info('sections with no room apart: %s', sorted(left))
        moved = {name: place for name, place in places.items() if place != now[name]}
        if moved:
            put_places(moved)
            if history is not None:
                history.amend(lambda state: ({**state[0], **moved}, *state[1:]))
            log.info('sections moved apart: %s', ', '.join(sorted(moved)))

    def put_places(places):
        nonlocal settings
        apply_places(places)
        settings = replace(settings, sections={**settings.sections, **places})
        write_settings()

    def sized(places, factor):
        """`places` {name: SectionPlace} `factor` times as large, by their text size where they have one."""
        fonts, sizes = {}, {}
        for name, place in places.items():
            window = windows[name]
            if is_text_section(window.section):
                old = place.font or settings.font_size
                font = round(old * factor)
                if font == old and factor != 1:
                    font += 1 if factor > 1 else -1  # a small text too, a pixel at a time
                font = min(max(font, FONT_SIZES[0]), FONT_SIZES[1])
                by = font / old
                box = (0, 0, round(place.width * by), round(place.height * by))
                fonts[name] = font
                sizes[name] = text_box(window.laid, box, font, window.measure, window.ink, True)[2:]
            else:
                least = window.minimumWidth(), window.minimumHeight()
                sizes[name] = tuple(
                    max(round(side * factor), low) for side, low in zip((place.width, place.height), least)
                )
        found = simple.resized(places, sizes, screens)
        return {
            name: replace(
                place,
                font=fonts.get(name, place.font),
                set_width=place.width if place.set_width else 0,
                set_height=place.height if place.set_height else 0,
            )
            for name, place in found.items()
        }

    @undoable
    def set_simple_wanted(name, wanted):
        """A section's switch in the Simple menu. Switched on it goes to the nearest free spot, smaller where there is little
        room; without any it stays off, and the menu says so."""
        window = windows[name]
        panel.simple_menu.say('')
        if wanted:
            if not switch_on(name):
                label = window.section.label
                panel.simple_menu.say(
                    f'No room for {label}: turn another section off, or pick Smaller, first.'
                )
            return
        window.set_wanted(False)
        panel.set_wanted(name, False)
        log.info('section %s hidden', name)

    def switch_on(name):
        """Section `name` on, at a spot clear of the others; False: none has room, it stays off."""
        before = layout_state()[0]
        windows[name].set_wanted(True)
        panel.set_wanted(name, True)
        log.info('section %s shown', name)
        put_within()  # it may have had its place past an edge
        now = shown_here(places_now())
        start = now[name]
        if any(name in pair for pair in simple.overlapping(now) - simple_allowed):  # its own place is taken
            start = simple.beside(now, name)
        for step in simple.ROOM_STEPS:
            if step != 1 or start != now[name]:
                put_places({name: replace(sized({name: start}, step)[name], visible=True)})
            if not part_sections(name):
                return True
        put_places(before)
        log.info('section %s: no room, off again', name)
        return False

    def show_tour(step):
        """The tutorial at `step` (core.setup), kept for the next start."""
        nonlocal settings
        settings = replace(settings, tour=step)
        write_settings()
        panel.show_tour(step)
        log.info('tutorial: step %d', step)

    def tour_on(done):
        """The player did what the tutorial's step `done` asks for."""
        after = tour_after(settings.tour, done)
        if after != settings.tour and panel.simple:
            show_tour(after)

    def leave_setup():
        """The questions skipped (at a first start: the layouts stay as shipped, the tutorial still comes) or cancelled."""
        nonlocal settings
        first = settings.setup_due
        settings = replace(settings, setup_due=False)
        write_settings()
        panel.set_setup(False)
        log.info('setup: %s', 'skipped' if first else 'cancelled')
        if first:
            open_layout('race')
            show_tour(DRAG)
        panel.show_at(*panel_spot())

    def open_layout(kind):
        """The layout for events of `kind` loaded and shown in the Simple menu, where there is one."""
        nonlocal simple_came_from
        number = simple_numbers().get(kind)
        if number is None:
            return
        if last_preset != number:
            load_preset(number)
        simple_came_from = number
        show_simple_layout(kind)

    def finish_setup(kinds, look, amount):
        """The questions answered: a layout for each kind of event, in `look`, with what `amount` shows in those of `kinds` and
        the essential ones in the others. At a first start every other shipped layout takes the look too."""
        nonlocal settings
        first = settings.setup_due
        settings = replace(settings, setup_due=False)
        make_layouts(kinds, look, amount, first)
        panel.set_setup(False)
        open_layout(kinds[0])
        log.info('setup: %s, %s, %s', ', '.join(kinds), look, amount)
        if first:
            show_tour(DRAG)
        panel.show_at(*panel_spot())

    def make_layouts(kinds, look, amount, everywhere):
        """The layouts of finish_setup made one after another, all of them one step for Undo."""
        nonlocal simple_allowed
        history.record(layout_state())
        steps = len(history.past)
        numbers = simple_numbers()
        simple_allowed = set()
        if everywhere:
            for number in sorted(settings.presets.keys() - set(numbers.values())):
                panel.simple_menu.kind = 'race'
                make_layout(number, look, None)
        # Those ticked last, the first of them at the very end: it is the one shown.
        for kind in sorted(
            numbers, key=lambda kind: (kind in kinds, -[k for k, _n, _m in simple.KINDS].index(kind))
        ):
            panel.simple_menu.kind = kind
            make_layout(numbers[kind], look, sections_for(kind, amount if kind in kinds else ESSENTIAL))
        history.record(layout_state())
        history.join(steps)
        show_history(history.current)

    def make_layout(number, look, names):
        """Layout `number` in `look` with the sections `names` alone (None: those it has), none on another, and kept."""
        load_preset(number)
        for name in shown_here(windows):
            if names is not None and name not in names:
                windows[name].set_wanted(False)
        for name, window in windows.items():  # one look for everything
            window.own_style = None
            panel.set_style(name, None)
        use_hud_style(look)
        for _try in range(LOOK_TRIES):
            put_within()
            if not part_sections():
                break
            put_places(sized(places_now(), simple.SMALLER))
        for name in names or ():
            if name in windows and not windows[name].wanted:
                switch_on(name)
        put_within()
        keep_preset(number)

    def front_windows():
        """Move mode's windows in front of the sections and the grid, those shown, the foremost last: What's new was left behind
        the grid when move mode began with it open (reported by the user on 2026-12-31)."""
        return [w for w in (panel, section_bar, news_window) if w is not None and w.isVisible()]

    def keep_menu_in_front():
        """Move mode: no section in front of the menu, the section's bar or What's new (asked for by the user on 2026-12-30: My laps
        lay over the menu's corner), nor the grid. A section comes forward when it is clicked or turned on. Not with a dialog or a list open, which
        are in front of the menu."""
        if QApplication.activeModalWidget() is not None or QApplication.activePopupWidget() is not None:
            return
        tops = front_windows()
        sections = [
            window for window in (*windows.values(), grid_window) if window is not None and window.isVisible()
        ]
        in_order = getattr(native, 'front_to_back', None)
        # Hyprland tells no order: forward after a click there (window.clicked).
        order = in_order([*sections, *tops]) if in_order is not None else [*reversed(tops), *sections]
        for widget in to_lift(order, sections, tops):
            bring_forward(widget)

    def bring_forward(widget):
        to_front = getattr(native, 'to_front', None)
        if to_front is not None:
            to_front(widget)
        else:
            widget.raise_()

    def menu_forward():
        """After a click on a section, once it has come forward itself."""
        if not locked:
            for widget in front_windows():
                bring_forward(widget)

    bar_at = None  # what the section bar's spot was found for: it stays there until that changes
    bar_hid = None  # the section turned off from its bar, which stays for it, with Show (asked for by the user on 2026-12-30)

    def step_bar(places):
        """Move mode's small bar (overlay.section_bar) beside the section selected, where `places` {name: SectionPlace} has it; gone
        while that is dragged or sized, with several selected, or none."""
        nonlocal bar_at, bar_hid
        name = chosen[0] if len(chosen) == 1 else None
        window = windows.get(name)
        if window is None or window.wanted or name != bar_hid:
            bar_hid = None
        if section_bar.in_use():
            if window is not None and name == section_bar.name:  # on or off by a shortcut meanwhile
                section_bar.show_for(window.section, window.own_style, window.wanted)
            return
        if (
            window is None
            or (not window.wanted and bar_hid is None)
            or window.aside
            or panel.asking
            or not panel.isVisible()
            or group_moving
            or window.moving
            or window.resizing_by_hand
        ):
            section_bar.step(None)
            bar_at = None
            return
        section_bar.show_for(window.section, window.own_style, window.wanted)
        if not window.wanted and bar_at is not None and bar_at[0][0] == name and bar_at[1] is not None:
            section_bar.step(bar_at[1])  # where it was as the section went
            return
        box = (places[name].x, places[name].y, places[name].width, places[name].height)
        size = section_bar.wanted_size()
        if bar_at is not None and bar_at[0] == (name, box, size):
            section_bar.step(bar_at[1])
            return
        if bar_at is not None and bar_at[0][0] == name and bar_at[0][1] != box and section_bar.isVisible():
            section_bar.step(None)  # it moves: back beside it once it stands still
            bar_at = ((name, box, None), None)
            return
        others = [
            (p.x, p.y, p.width, p.height)
            for n, p in places.items()
            if n != name and p.visible and not windows[n].aside
        ]
        others.append(panel.geometry().getRect())
        spot = (*bar_spot(box, size, usable or screens, others), *size)
        bar_at = ((name, box, size), spot)
        section_bar.step(spot)

    def bar_changed(name, change, words):
        """`change()` made to section `name` alone from its bar. In the Simple menu the others make room, or it is all as it was."""
        before = layout_state()[0]
        panel.simple_menu.say('')
        change()
        put_within()
        if panel.simple and part_sections(name):
            put_places(before)
            log.info('section %s: no room for it %s', name, words)
            panel.simple_menu.say(
                f'No room for {windows[name].section.label} {words}: turn another section off first.'
            )
            return
        show_fonts()
        tour_on(CHANGE)

    @undoable
    def size_section(name, factor):
        """Smaller or larger, from the section's bar."""
        bar_changed(name, lambda: put_places(sized({name: places_now()[name]}, factor)), 'at that size')
        log.info('section %s: %.2f times as large, from its bar', name, factor)

    def centre_from_bar(name, across, down):
        """↔ and ↕ on the bar: as the card's Centre buttons. It goes where the player says, as a drag does, so in the Simple menu
        too the others stay where they are."""
        align(name, across, down)
        tour_on(CHANGE)

    @undoable
    def style_from_bar(name, style):
        def change():
            use_section_style(
                name, style
            )  # not the undoable one: with the sections moved apart after it, two steps
            panel.set_style(name, style)

        bar_changed(name, change, 'in that look')

    def wanted_from_bar(name, wanted):
        """Hide, then Show: the bar stays until another section is clicked. With no room in the Simple menu it stays off."""
        nonlocal bar_hid
        (set_simple_wanted if panel.simple else set_wanted)(name, wanted)
        window = windows[name]
        panel.set_wanted(name, window.wanted)
        bar_hid = None if window.wanted else name
        section_bar.show_for(window.section, window.own_style, window.wanted)  # at once, under the pointer
        tour_on(CHANGE)

    def options_from_bar(name):
        """More…: the section's card in the full menu, for this time where the Simple menu is the usual one (open_settings)."""
        if panel.simple:
            keep_simple_layout()
        panel.show_page({'racing': 'sections'}.get(side := panel.section_sides.get(name, 'racing'), side))
        panel.show_section(name)
        panel.show_at(*panel_spot())

    def put_within():
        """Every section wholly on its screen: another look may make one larger than its room at the edge."""
        now = places_now()
        moved = {name: p for name, p in simple.within(now, screens).items() if p != now[name]}
        if moved:
            put_places(moved)

    @undoable
    def set_simple_size(factor):
        """Smaller or Larger in the Simple menu: every section, still none on another; else all as they were."""
        before = layout_state()[0]
        panel.simple_menu.say('')
        put_places(sized(before, factor))
        if part_sections():
            put_places(before)
            words = 'larger' if factor > 1 else 'smaller'
            panel.simple_menu.say(f'No room to make them all {words}: turn a section off first.')
            log.info('no room for every section %s', words)
        else:
            log.info('every section %.2f times as large', factor)
        show_fonts()

    @undoable
    def set_simple_look(name):
        """A look picked in the Simple menu: the same sections in it, not the layout the style may have of its own
        (set_hud_style), smaller where the new look needs more room than there is."""
        nonlocal settings
        before = layout_state()[0]
        old = settings.hud_style
        if name == old:
            return
        layouts, _kept = style_switch(
            settings.style_layouts, old, before, name, group_in_use(session_presets.mode)
        )
        settings = replace(settings, style_layouts=layouts)
        panel.simple_menu.say('')
        use_hud_style(name)
        for _try in range(LOOK_TRIES):
            if not part_sections():
                break
            put_places(sized(places_now(), simple.SMALLER))
        else:
            use_hud_style(old)
            put_places(before)
            panel.simple_menu.say('No room for that look: turn a section off first.')
        show_fonts()
        log.info('HUD style: %s, from the Simple menu', settings.hud_style)

    @undoable
    def set_all_wanted(wanted):
        """Select all or Deselect all in the panel: every section, one step for Undo."""
        for window in windows.values():
            window.set_wanted(wanted and may_show(window))
        log.info('every section %s', 'shown' if wanted else 'hidden')

    def resize_sections(boxes):
        """Put sections in `boxes` {name: (x, y, width, height)}, resized by TurboHUD (Match,
        a text size); the settings take these places, not what the desktop says yet."""
        nonlocal settings
        until = time.monotonic() + 1.0
        places = dict(settings.sections)
        for name, box in boxes.items():
            window = windows[name]
            sized_from[name] = (places[name].width, places[name].height) if name in places else tuple(box[2:])
            move_window(window, box, settle=True)
            window.update()
            mover.known[name] = box  # TurboHUD resized it: not a drag
            mover.pending[name] = (box, until)
            places[name] = section_place(window, box)
        settings = replace(settings, sections=places)
        write_settings()

    @undoable
    def set_font_family(family):
        """The global font, from the settings window or the panel ('' for the system's): every
        text section in it is fitted to it and drawn again."""
        use_global_family(family)
        log.info('font: %s', family or 'the system font')

    def use_global_family(family):
        """The global font `family` in the settings, both font lists and the sections that follow it."""
        nonlocal settings
        settings = replace(settings, font_family=family)
        if panel is not None:
            panel.set_global_family(family)
        if settings_window is not None and settings_window.font_choice.currentData() != family:
            settings_window.set_fonts(own_fonts(), family)  # not while it tells its own pick
        if set_family(family if font_there(family) else ''):
            following = {n: w for n, w in text_windows().items() if w.own_family is None}
            resize_sections({name: fitted(window) for name, window in following.items()})
            for window in windows.values():
                window.update()
        else:
            write_settings()

    @undoable
    def set_section_family(name, family):
        """A section's own font from the move-mode panel (None: the global one; asked for by the
        user on 2026-11-20): its box fitted to it."""
        window = windows[name]
        window.own_family = family
        resize_sections({name: fitted(window)})
        log.info('section %s: font %s', name, 'global' if family is None else family or 'the system font')

    @undoable
    def set_hud_style(name):
        """The global HUD style, from the settings window or the panel (asked for by the user on
        2026-12-06): every section without a style of its own drawn in it, its text fitted to its font. Each
        style has its own layout (asked for by the user on 2026-12-09: Broadcast's places, sized for its slabs,
        were Classic's too): the one left is kept as its own, the one chosen comes back where it was left, but always with
        the sections on now (core.presets.in_style); a style with none yet takes the one in use (the user, 2026-12-26),
        with those apart that the new style's sizes put on each other. One for races and one for arena events each
        (reported by the user on 2026-12-26)."""
        nonlocal settings
        old, group = settings.hud_style, group_in_use(session_presets.mode)
        before = layout_state()[0]
        layouts, kept = style_switch(settings.style_layouts, old, before, name, group)
        settings = replace(settings, style_layouts=layouts)
        was = settings.sections
        use_hud_style(name)
        if name == old:
            return
        # Those it resized from the settings, as the desktop's may lag behind; the others as they are, also one
        # dragged since the settings last took the places.
        resized = {n: place for n, place in settings.sections.items() if place != was.get(n)}
        fitted_now = {section: resized.get(section, place) for section, place in before.items()}
        if kept:
            places = layout_presets.in_style(
                preset_places(kept, windows, screens), fitted_now, before, below_bars()
            )
            apply_places(places)
            settings = replace(settings, sections={**settings.sections, **places})
            write_settings()
            log.info('HUD style: %s, with its own places (%s)', name, group)
            return
        places = layout_presets.spread_on_screens(fitted_now, before, screens)
        apply_places(places)
        settings = replace(settings, sections={**settings.sections, **places})
        write_settings()
        log.info('HUD style: %s, no layout of its own yet: the one in use (%s)', name, group)

    def group_in_use(mode=None):
        """Whether the layout in use is for races or arena events (settings.layout_group)."""
        current = preset_in_use()
        return layout_group(current[0] if current else None, auto_choices(), mode)

    def keep_style_layout(group):
        """The layout as it is now, for the `group` of events, kept as the global HUD style's own, before a
        preset with another style changes it. Not before Undo or Redo: they step back through the changes, so
        the style's layout as it was before them stays."""
        nonlocal settings
        layouts, _kept = style_switch(
            settings.style_layouts, settings.hud_style, layout_state()[0], settings.hud_style, group
        )
        settings = replace(settings, style_layouts=layouts)

    def use_hud_style(name):
        """The global HUD style `name` in the settings, both lists and every section following it."""
        nonlocal settings
        settings = replace(settings, hud_style=name)
        if panel is not None:
            panel.set_global_style(name)
        if settings_window is not None:
            settings_window.set_hud_style(name)
        for window in windows.values():
            window.hud_style = name
        following = {n: w for n, w in text_windows().items() if w.own_style is None}
        resize_sections({n: fitted(w) for n, w in following.items()})
        card_room()
        for window in windows.values():
            window.update()

    @undoable
    def set_section_style(name, style):
        use_section_style(name, style)

    def use_section_style(name, style):
        """A section's own HUD style from the move-mode panel or its bar (None: the global one), its box
        fitted to the style's font."""
        window = windows[name]
        window.own_style = style
        if is_text_section(window.section):
            resize_sections({name: fitted(window)})
        else:
            save()
        card_room(name)
        window.update()
        log.info('section %s: style %s', name, style or 'global')

    @undoable
    def set_section_border(name, border):
        """A section's own border from the move-mode panel: True, False, or None for the Look page's."""
        window = windows[name]
        window.own_border = border
        window.update()
        save()
        log.info('section %s: border %s', name, 'global' if border is None else 'on' if border else 'off')

    @undoable
    def set_section_colours(name, colours):
        """A section's own colours in the Turbo style, from its card in the move-mode panel (the user, 2026-12-19): a
        set's key, the player's own two, or None for the style's."""
        window = windows[name]
        window.own_colours = colours
        window.update()
        save()
        log.info('section %s: turbo colours %s', name, colours or 'global')

    @undoable
    def set_crosshair(look):
        """The Crosshair's look (core.crosshair.Crosshair), from its card in the move-mode panel."""
        window = windows['crosshair']
        window.crosshair = look
        window.update()
        save()
        log.info('crosshair: %s', look)

    def set_borders(on):
        """The border round every section's panel, from the Look page (each section's own choice kept)."""
        nonlocal settings
        settings = replace(settings, borders=on)
        show_option('borders', on)
        for window in windows.values():
            window.borders = on
            window.update()
        save()
        log.info('section borders %s', 'on' if on else 'off')

    card_grown = None  # the delta bar's height before card_room made it taller (styles.card_room_height)

    def card_room(changed=None):
        """After a style change (`changed`: the section given its own, None: the global one), the delta bar in
        the Cockpit or Minimal style made tall enough for its whole card (styles.card_height): the running lap,
        the delta, the bar, the last and best lap; in another style as low again as it was before. Its width and
        a taller box stay."""
        nonlocal card_grown
        window = windows.get('deltabar')
        if window is None or not needs_card_room(changed, window.own_style):
            return
        x, y, width, height = window.placement()
        fits, card_grown = card_room_height(width, height, window.style.name, card_grown)
        if fits != height:
            resize_sections({'deltabar': (x, y, width, fits)})

    @undoable
    def all_global_style():
        """Every section in the global HUD style (the panel's All global beside Global style)."""
        for name, window in windows.items():
            window.own_style = None
            panel.set_style(name, None)
        resize_sections({n: fitted(w) for n, w in text_windows().items()})
        save()  # the drawings' too
        card_room()
        for window in windows.values():
            window.update()
        log.info('every section: the global style')

    @undoable
    def all_global_family():
        """Every text section in the global font (the panel's All global beside Global font)."""
        for window in text_windows().values():
            window.own_family = None
        resize_sections({name: fitted(window) for name, window in text_windows().items()})
        show_fonts()
        log.info('every section: the global font')

    def open_folder(path):
        """`path` in the system's file manager, whose window opens beneath TurboHUD's, which stay on top of everything (reported by the
        user on 2026-11-17). On Windows move mode stays open and its windows step back behind the folder until the player is back
        (reported by the user on 2026-12-31: with move mode ended, and the HUD hidden while TSU is not in front, all of TurboHUD was
        gone). Elsewhere move mode ends first: locked, the sections let clicks through and the folder shows."""
        nonlocal stepped_back
        if not locked:
            if hasattr(native, 'step_back'):
                native.step_back(own_on_top())
                stepped_back = SteppedBack(native.game_in_front, time.monotonic())
            else:
                set_locked(True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        log.info('opened %s', path)

    def own_on_top():
        """TurboHUD's shown windows that stay on top of the other programs'."""
        return [
            w
            for w in QApplication.topLevelWidgets()
            if w.isVisible() and w.windowFlags() & Qt.WindowStaysOnTopHint
        ]

    def step_forward():
        """Back from the folder: move mode on top again, with the files put there in its lists."""
        nonlocal stepped_back
        stepped_back = None
        native.step_forward(own_on_top())
        list_own_files()
        log.info('back from the folder: on top again')

    def list_own_files():
        """Fonts and images put into their folders by hand, in the panel's lists."""
        panel.set_fonts(own_fonts(), settings.font_family)
        forget_images()
        panel.set_image_files(image_names(images_dir))

    def open_fonts_folder():
        """The fonts folder in the system's file manager."""
        if fonts_dir is None:
            log.warning('customization/fonts could not be made')
            return
        open_folder(fonts_dir)

    def open_images_folder():
        """The images folder in the system's file manager."""
        if images_dir is None:
            log.warning('customization/images could not be made')
            return
        open_folder(images_dir)

    def add_image():
        """Add image…: a PNG file chosen in a file window, copied into the images folder and shown in a free image section."""
        if images_dir is None:
            log.warning('customization/images could not be made')
            return
        free = free_image()
        if free is None:
            return
        pictures, downloads = Path.home() / 'Pictures', Path.home() / 'Downloads'
        start = next((folder for folder in (downloads, pictures) if folder.is_dir()), Path.home())
        chosen = open_path(panel, native, 'Add an image', start, 'Images (*.png)')
        if chosen:
            put_image(free, chosen)

    def free_image():
        """An image section without a file, or None, said to the player, where all have one."""
        free = next(
            (name for name in IMAGE_NAMES if name in windows and not windows[name].picture.file), None
        )
        if free is None:
            warn(panel, native, f'This layout has {len(IMAGE_NAMES)} images already. Remove one first.')
        return free

    def show_from_folder(file):
        """Show from folder…: `file`, in the images folder already, in a free image section."""
        free = free_image()
        if free is None:
            return
        forget_images()
        size = image_size(images_dir / file)
        if size is None:
            warn(panel, native, f'{file} could not be used as an image. It must be a PNG file.')
            log.warning('image not shown: %s', file)
            return
        show_new_image(free, file, size)

    def put_image(name, chosen):
        size = image_size(chosen)
        copied = add_image_file(chosen, images_dir) if size is not None else None
        if copied is None:
            warn(panel, native, f'{Path(chosen).name} could not be used as an image. It must be a PNG file.')
            log.warning('image not added: %s', Path(chosen).name)
            return
        forget_images()
        panel.set_image_files(image_names(images_dir))
        show_new_image(name, copied.name, size)

    @undoable
    def show_new_image(name, file, size):
        window = windows[name]
        show_picture(window, Picture(file))
        panel.set_picture(name, window.picture, window.section.label)
        onto = design[1] if design is not None else busiest_screen()
        window.set_wanted(True)
        panel.set_wanted(name, True)
        resize_sections({name: first_box(size, onto)})
        select(name)
        order_soon()
        log.info('image added: %s as %s', file, name)

    def delete_images():
        """Delete images…: those ticked go to the system's bin, never deleted for good here, and out of every layout."""
        names = image_names(images_dir) if images_dir is not None else []
        if not names:
            warn(panel, native, 'There are no images in your images folder.')
            return
        forget_images()
        layouts = [('the HUD now', layout_state()[0])]
        layouts += [
            (preset_label(n, settings.preset_names), settings.presets[n]) for n in sorted(settings.presets)
        ]
        layouts += [('the layout kept for another style', kept) for kept in settings.style_layouts.values()]
        chosen = ask_delete_images(
            panel, native, names, used_in(layouts), lambda name: (read_image(name) or (None, None))[1]
        )
        for name in chosen:
            QFile.moveToTrash(str(images_dir / name))
        gone = {name for name in chosen if not (images_dir / name).exists()}
        forget_images()
        panel.set_image_files(image_names(images_dir))
        if gone:
            take_images_out(gone)
            log.info('images deleted: %d', len(gone))
        if len(gone) < len(chosen):
            left = ', '.join(name for name in chosen if name not in gone)
            warn(panel, native, f'Could not be deleted: {left}. Is it open in another program?')

    @undoable
    def take_images_out(files):
        """The image `files` out of the sections now, the saved layouts and those kept for the other styles."""
        nonlocal settings
        for name in IMAGE_NAMES:
            if windows[name].picture.file in files:
                change_picture(name, Picture())  # not the undoable one: that and the layouts, two steps
        settings = replace(
            settings,
            presets={n: without_images(places, files) for n, places in settings.presets.items()},
            style_layouts={k: without_images(places, files) for k, places in settings.style_layouts.items()},
        )
        write_settings()
        panel.set_presets_saved(settings.presets)

    @undoable
    def set_picture(name, picture):
        """What an image section shows, from its card."""
        change_picture(name, picture)

    def change_picture(name, picture):
        """An image section shows `picture`; without a file it is taken out of the layout."""
        window = windows[name]
        show_picture(window, picture)
        if not picture.file:
            window.set_wanted(False)
            panel.set_wanted(name, False)
            window.group = ''
            panel.set_group(name, '')
        panel.set_picture(name, window.picture, window.section.label)
        window.update()
        save()
        order_soon()
        log.info('%s: %s', name, picture)

    # The images behind the sections, where each section has a window of its own: everywhere in move mode, and on Windows and
    # Linux while locked (the Mac's canvas draws them in order: window.HudCanvas).
    order_due = []  # when to put them behind again: a window that has just opened, or was raised, may come a moment later
    order_seen = None  # what was on the screen at the last look

    def order_soon():
        now = time.monotonic()
        order_due[:] = [now, now + 1.0, now + 3.0]

    def keep_behind(now):
        nonlocal order_seen
        if canvas is not None and locked:
            return
        shown = [window for window in windows.values() if window.wanted and window.isVisible()]
        behind = [window for window in shown if window.layer < 0]
        tints = [t for t in group_tints.tints.values() if t.isVisible()] if group_tints is not None else []
        others = [window for window in shown if window.layer >= 0] + tints
        seen = (locked, *map(id, behind), None, *map(id, others))
        if seen != order_seen:
            order_seen = seen
            order_soon()
        due = [at for at in order_due if at <= now]
        order_due[:] = [at for at in order_due if at > now]
        if not behind or not others:
            return
        in_order = getattr(native, 'front_to_back', None)
        if in_order is not None:
            if (locked and not due) or back_in_place(in_order([*behind, *others]), behind):
                return
        elif not due:
            return
        below = getattr(native, 'place_below', None)
        if below is not None:
            # On the Mac each goes to the very back, so the last one is lowest; on Windows just under the others.
            for window in reversed(behind) if sys.platform == 'darwin' else behind:
                below(window, others)
        else:
            for window in others:
                bring_forward(window)
            menu_forward()

    def add_font(parent):
        """Add font... (in the settings window or the panel's Text tab, `parent`): a font file chosen
        in a file window above TurboHUD's, copied into the fonts folder, and the HUD drawn with it at
        once."""
        if fonts_dir is None:
            log.warning('customization/fonts could not be made')
            return
        downloads = Path.home() / 'Downloads'
        start = downloads if downloads.is_dir() else Path.home()
        chosen = open_path(parent, native, 'Add a font', start, font_filter())
        if not chosen:
            return
        copied = add_font_file(chosen, fonts_dir)
        families = own_fonts()
        family = next((f for f, file in families.items() if copied and file == copied.name), None)
        if family is None:
            warn(parent, native, f'{Path(chosen).name} could not be used as a font.')
            log.warning('font file not added: %s', Path(chosen).name)
            return
        log.info('font added: %s (%s)', family, copied.name)
        if settings_window is not None:
            settings_window.set_fonts(families, family)
        panel.set_fonts(families, settings.font_family)  # the new font in the panel's lists too
        set_font_family(family)

    def fitted(window, keep_width=False):
        """A text section's box at its text size, where it is now."""
        return text_box(
            window.laid, tuple(window.placement()), window.font, window.measure, window.ink, keep_width
        )

    def text_windows():
        return {name: w for name, w in windows.items() if is_text_section(w.section)}

    @undoable
    def set_own_font(name, font):
        """A section's own text size from the move-mode panel, 0 for the global one (asked
        for by the user on 2026-11-13)."""
        window = windows[name]
        window.own_font = font or None
        window.font = window.own_font or settings.font_size
        resize_sections({name: fitted(window)})
        log.info('section %s: text size %s', name, f'{font} px' if font else 'global')

    @undoable
    def set_global_font(font):
        """The global text size, for every text section without its own."""
        nonlocal settings
        settings = replace(settings, font_size=font)
        following = {n: w for n, w in text_windows().items() if w.own_font is None}
        for window in following.values():
            window.font = font
        resize_sections({name: fitted(window) for name, window in following.items()})
        log.info('global text size %d px', font)

    @undoable
    def all_global():
        """Every text section follows the global text size."""
        for window in text_windows().values():
            window.own_font = None
            window.font = settings.font_size
        resize_sections({name: fitted(window) for name, window in text_windows().items()})
        show_fonts()
        log.info('every section: the global text size')

    def show_fonts():
        if panel is None:
            return
        panel.set_global_font(settings.font_size)
        panel.set_global_family(settings.font_family)
        for name, window in text_windows().items():
            panel.set_font_size(name, window.own_font)
            panel.set_spacing(name, window.section.spacing)
            panel.set_family(name, window.own_family)

    @undoable
    def set_spacing(name, percent):
        """A section's line spacing from the move-mode panel (asked for by the user on 2026-11-13)."""
        window = windows[name]
        window.section = replace(window.section, spacing=percent / 100)
        resize_sections({name: fitted(window, keep_width=True)})
        log.info('section %s: line spacing %d%%', name, percent)

    def resized_by_hand(name):
        """A text section dragged at its edge: its text size or width is kept (Undo takes the
        drag as a step of its own, as any drag)."""
        window = windows[name]
        saved = settings.sections.get(name)
        if window.own_font == settings.font_size and saved is not None and saved.font is None:
            window.own_font = None  # dragged back to the global size: it follows it again
        fit = getattr(window, 'rows_fit', None)
        box = tuple(window.placement())
        if fit is not None:
            # A box fitted to the race's rows keeps the height given by hand: it went back at once
            # (fit_standings_rows took it for a height set elsewhere).
            window.rows_fit = (fit[0], box[3], *fit[2:])
        save()
        show_fonts()
        log.info(
            'section %s resized by hand: text size %s, %d px added in height, %d in width, size set %s x %s',
            name,
            window.own_font or 'global',
            window.extra_height,
            window.extra_width,
            window.set_width or 'none',
            window.set_height or 'none',
        )

    def keep_text_boxes(found, now):
        """Move mode: a text section's box follows its text, so one the desktop resized
        (Hyprland lets one) goes back to its height, and to its width where it got narrower."""
        for name, window in text_windows().items():
            box = found.get(name)
            pending = mover.pending.get(name)
            if box is None or (pending is not None and now < pending[1]):
                continue
            right = kept_box(
                window.laid, getattr(window, 'rows_fit', None), box, window.font, window.measure, window.ink
            )
            off = max(abs(a - b) for a, b in zip(box[2:], right[2:]))
            # Once per size: a desktop that keeps a box a pixel or two off is left alone.
            if off > 1 and refits.get(name) != tuple(box[2:]):
                refits[name] = tuple(box[2:])
                resize_sections({name: right})
                own_size(name, sized_from[name], right[2:])
                show_current_preset()

    refits = {}  # section name -> the size keep_text_boxes last put back

    def show_winner_preview(on):
        """Move mode's race leader banner as the winner's (the panel's 🏁) or a new leader's."""
        banner = windows.get('leader')
        if banner is not None:
            banner.preview_winner = on
            banner.update()
        log.info("move mode: the %s banner", 'winner' if on else 'new leader')

    def preset_status(text, done=True):
        """What was just done to a preset, below the presets in the layouts window (2026-11-17)."""
        if panel is not None:
            panel.show_preset_status(text, done)

    def keep_preset(number):
        """Keep the layout as it is now in a preset, and in the settings as well."""
        nonlocal settings, last_preset
        last_preset = number
        own_sizes.clear()
        save()
        # A section not offered now (hud.HIDDEN_SECTIONS) keeps its place in the preset.
        kept = {
            name: place for name, place in settings.presets.get(number, {}).items() if name not in windows
        }
        presets = {
            **settings.presets,
            number: {**kept, **{name: settings.sections[name] for name in windows}},
        }
        fonts = {**settings.preset_fonts, number: settings.font_family}  # its global font with it
        styles = {**settings.preset_styles, number: settings.hud_style}  # and its global HUD style
        colours = {**settings.preset_colours, number: dict(settings.style_colours)}  # and the styles' colours
        settings = replace(
            settings, presets=presets, preset_fonts=fonts, preset_styles=styles, preset_colours=colours
        )
        write_settings()
        panel.set_presets_saved(settings.presets)
        preset_status(f'{preset_label(number, settings.preset_names)} saved')
        log.info('preset %d saved', number)

    save_preset = undoable(keep_preset)

    def add_preset(name, mode=None):
        """The layout as it is now kept as one more preset called `name` ('': none), with the first free key, and
        chosen for an auto_presets key `mode` where one is given; its number."""
        nonlocal settings
        number = max(settings.presets, default=0) + 1
        key = free_key(settings.preset_keys)
        settings = replace(
            settings,
            preset_names={**settings.preset_names, number: name} if name else settings.preset_names,
            preset_keys=with_key(settings.preset_keys, number, key),
            auto_presets={**settings.auto_presets, mode: number} if mode else settings.auto_presets,
            reachable=tuple(n for n in settings.reachable if n != number),  # a deleted one's number
            preset_order=tuple(n for n in settings.preset_order if n != number),  # so it is listed last
        )
        panel.layouts.set_reachable(settings.reachable)
        panel.layouts.set_preset_order(settings.preset_order)
        keep_preset(number)
        panel.set_preset_choices(
            settings.preset_names, settings.auto_presets, settings.preset_keys, settings.preset_cameras
        )
        log.info('preset %d is new: %r, %s', number, name, 'no key' if key is None else key_name(key))
        return number

    @undoable
    def new_preset():
        panel.layouts.edit_name(add_preset(''))  # a name for it is typed next

    @undoable
    def save_own_layout():
        """A layout of its own for the kind of event one is in, from the one it is in now (the user's choice of the
        samples, 2026-12-23)."""
        mode = session_presets.mode
        if mode is None:
            return
        key = own_layout_key(mode, auto_choices())
        name = own_layout_name(key, settings.preset_names)
        session_presets.chosen.pop(mode, None)  # one loaded by hand before gives way to it
        add_preset(name, key)
        preset_status(f'{name} saved: it loads by itself for this kind of event')
        log.info('as a %s begins: the new one', key)

    def set_preset_key(number, key):
        """The Ctrl+Shift key that loads a preset (NO_KEY: none), from the preset that had it."""
        nonlocal settings
        key = key if key in PRESET_KEYS else None
        settings = replace(settings, preset_keys=with_key(settings.preset_keys, number, key))
        write_settings()
        log.info('preset %d: %s', number, 'no key' if key is None else key_name(key))

    def set_preset_camera(number, camera):
        """TSU's camera while watching with a preset ('': the usual one)."""
        nonlocal settings
        cameras = {kept: key for kept, key in settings.preset_cameras.items() if kept != number}
        if camera:
            cameras[number] = camera
        settings = replace(settings, preset_cameras=cameras)
        write_settings()
        log.info('preset %d: camera %s', number, key_label(camera) if camera else 'as usual')
        if camera and camera != NO_CAMERA:
            ask_key_access()  # the Mac: its key needs the Accessibility permission

    @undoable
    def delete_preset(number):
        """All of it: its name and Load by itself's choices of it too (settings.without_preset)."""
        nonlocal settings
        label = preset_label(number, settings.preset_names)
        modes = sorted(mode for mode, chosen in settings.auto_presets.items() if chosen == number)
        settings = without_preset(settings, number)
        write_settings()
        panel.set_presets_saved(settings.presets)
        panel.set_preset_choices(
            settings.preset_names, settings.auto_presets, settings.preset_keys, settings.preset_cameras
        )
        preset_status(f'{label} deleted')
        log.info(
            'preset %d deleted%s', number, f'; Load by itself off for {", ".join(modes)}' if modes else ''
        )

    def rename_preset(number, name):
        """A preset's name, as typed in the layouts window ('' for none)."""
        nonlocal settings
        names = {kept: called for kept, called in settings.preset_names.items() if kept != number}
        if name:
            names[number] = name
        settings = replace(settings, preset_names=names)
        write_settings()  # the panel's preset in use shows the new name
        log.info('preset %d named %r', number, name)

    def set_auto_preset(mode, number):
        """The preset that loads as an event of `mode` begins (0: none)."""
        nonlocal settings
        chosen = {kept: n for kept, n in settings.auto_presets.items() if kept != mode}
        if number in settings.presets:
            chosen[mode] = number
        settings = replace(settings, auto_presets=chosen)
        for kept in (mode, mode + WATCHING):  # one loaded by hand this session gives way to it
            session_presets.chosen.pop(kept, None)
        write_settings()
        log.info(
            'as a %s begins: %s', mode, f'preset {number}' if number in chosen.values() else 'none of its own'
        )

    def auto_choices():
        """The layouts that load by themselves: those chosen on the Layouts page, and those named after an event."""
        names = {number: name for number, name in settings.preset_names.items() if number in settings.presets}
        return named_choices(names, settings.auto_presets)

    def preset_for_mode(mode):
        """An event of `mode` began (race.EventModes): its preset, where one is chosen and saved:
        the one loaded by hand during an event of that kind this session, else Load by itself's
        (race.SessionPresets). Not in move mode or on the design screen, where the player is placing
        sections."""
        choices = auto_choices()
        number, by_hand = session_presets.preset(mode, choices)
        if by_hand:
            log.info('a %s began: preset %d, loaded by hand this session', mode, number)
        if number is None:
            log.info('a %s began; no preset chosen for it', mode)
        elif not locked or design is not None:
            log.info('a %s began; preset %d not loaded in move mode', mode, number)
        elif number not in settings.presets:
            log.info('a %s began; preset %d is empty', mode, number)
        else:
            if not by_hand:
                key = auto_preset_key(mode, choices)
                whose = '' if key == mode else f' (no layout of its own: the one for {key})'
                whose += '' if key in settings.auto_presets else ', by its name'
                log.info('a %s began: preset %d%s', mode, number, whose)
            load_preset(number)

    def load_key(key):
        """The layout the player gave Ctrl+Shift+`key`, if any."""
        number = settings.preset_keys.get(key)
        if number is None:
            log.info('%s: no layout has it', key_name(key))
        else:
            load_preset_by_hand(number)

    def load_preset_by_hand(number):
        """A preset the player loads (its key, the command line, the panel): during a session, kept
        for the kind of event it is in until the session is over (race.SessionPresets)."""
        mode = session_presets.by_hand(number, auto_choices())
        if mode is not None:
            log.info('preset %d for every %s this session', number, mode)
        elif session_presets.mode is not None and watched_mode(session_presets.mode):
            log.info(
                'preset %d for this %s only: Load by itself has one for it', number, session_presets.mode
            )
        load_preset(number)

    @undoable
    def load_preset(number):
        """Put every section as the preset has it. What the desktop reports may lag behind
        the move (Wayland), so the settings take the preset's places, not what it says."""
        nonlocal settings
        nonlocal last_preset
        places = preset_places(settings.presets.get(number, {}), windows, screens)
        places = off_where_left_out(places, settings.sections)
        if not places:
            log.info('preset %d is empty', number)
            return
        # The layout left, not by the event one is in: that may have begun just now, and this is its layout.
        left = group_in_use()
        last_preset = number
        own_sizes.clear()
        family = settings.preset_fonts.get(number)  # None: a preset saved before presets kept the font
        if family is not None and family != settings.font_family:
            use_global_family(family)
            log.info('preset %d: font %s', number, family or 'the system font')
        style = settings.preset_styles.get(number)  # None: a preset saved before presets kept the style
        if style is not None and style != settings.hud_style:
            keep_style_layout(left)
            use_hud_style(style)
            log.info('preset %d: HUD style %s', number, style)
        if number in settings.preset_colours:  # none: a preset saved before presets kept the colours
            use_style_colours(settings.preset_colours[number], f'preset {number}')
        apply_places(places)
        settings = replace(settings, sections={**settings.sections, **places})
        write_settings()
        preset_status(f'{preset_label(number, settings.preset_names)} loaded')
        log.info('preset %d loaded', number)
        if settings.layout_name:
            layout_said.loaded(number, settings.preset_names.get(number, ''), time.monotonic())

    def apply_places(places):
        """Put sections as `places` {name: SectionPlace} has them, moved by TurboHUD: their
        groups stay where they are. The Standings' place brings its columns where it keeps them, Vehicle
        status's its parts."""
        nonlocal settings
        until = time.monotonic() + 1.0
        for name, place in places.items():
            window = windows[name]
            if (
                name in STANDINGS
                and place.columns is not None
                and place.columns != standings_options(settings, name).lap_columns
            ):
                settings = with_standings_options(settings, name, lap_columns=place.columns)
                with_columns(window)
                for column in LAP_COLUMNS:
                    show_option(standings_key(name, f'column_{column}'), column in place.columns)
                log.info('%s columns: %s', ROW_FITTED[name], ', '.join(place.columns) or 'none')
            if name == 'carstatus' and place.parts is not None and place.parts != settings.car_status_parts:
                settings = replace(settings, car_status_parts=place.parts)
                if panel is not None:
                    panel.set_status_parts(place.parts)
                with_status_parts(window)  # its box from the place, below
                log.info('vehicle status shows: %s', ', '.join(place.parts))
            box = (place.x, place.y, place.width, place.height)
            window.quiet_place(until)  # moved by TurboHUD, not dragged: no place label
            move_window(window, box, settle=True)
            mover.known[name] = box
            mover.pending[name] = (box, until)
            if name in IMAGE_NAMES:
                show_picture(window, place.picture)
                panel.set_picture(name, window.picture, window.section.label)
            window.set_wanted(place.visible and may_show(window))
            window.group = place.group
            window.text_centred = place.text_centred
            window.backdrop = place.tint
            window.own_style = place.style
            window.own_border = place.border
            if name != 'speed':  # it has Settings.rev_palette
                window.own_colours = place.colours
                panel.set_section_colours(name, place.colours)
            if name == 'crosshair':
                window.crosshair = place.crosshair or DEFAULT_CROSSHAIR
                panel.set_crosshair(window.crosshair)
            window.extra_height = place.extra_height  # added again by the next fit to the race's rows
            window.tint_level = place.tint_strength
            window.extra_width = place.extra_width
            window.set_width = place.set_width  # its size set by hand: the next fit keeps it
            window.set_height = place.set_height
            panel.set_style(name, place.style)
            panel.set_border(name, place.border)
            if is_text_section(window.section):
                window.own_font = place.font
                window.font = place.font or settings.font_size
                window.own_family = place.family
                window.section = replace(window.section, spacing=place.spacing)
                panel.set_family(name, place.family)
                tall = keeps_height(window)
                fixed = text_box(window.laid, box, window.font, window.measure, window.ink, True, tall)
                if fixed != box:
                    own_size(name, box[2:], fixed[2:])
                    move_window(window, fixed, settle=True)
                    mover.known[name] = fixed
                    mover.pending[name] = (fixed, until)
            window.update()
            panel.set_wanted(name, place.visible)
            panel.set_group(name, place.group)
            panel.set_text_centred(name, place.text_centred)
            panel.set_tint(name, place.tint)
            panel.set_tint_strength(name, place.tint_strength)
            window.update()
        if 'carstatus' in places and 'carstatus' in windows:
            windows['carstatus'].kinds = None  # made again for the race's rows at the next frame
        show_all_tinted()

    def show_history(state):
        """Undo and Redo, each where there is a step to take."""
        panel.set_undo_available(history.can_undo(state))
        panel.set_redo_available(history.can_redo(state))

    def redo():
        """Forward again to the layout the last Undo went back from (asked for by the user on
        2026-11-13)."""
        nonlocal settings
        state = history.redo(layout_state())
        if state is None:
            return
        sections, kept, font_size, family, fonts, hud_style, styles, colours, names, auto, keys, cameras = (
            state
        )
        keys = keys_back(keys, settings.preset_keys, settings.presets, kept)
        settings = replace(
            settings,
            font_size=font_size,
            preset_fonts=fonts,
            preset_styles=styles,
            preset_colours=colours,
            preset_names=names,
            auto_presets=auto,
            preset_keys=keys,
            preset_cameras=cameras,
        )
        if family != settings.font_family:
            use_global_family(family)
        if hud_style != settings.hud_style:
            use_hud_style(hud_style)
        apply_places(sections)
        show_fonts()
        settings = replace(settings, sections={**settings.sections, **sections}, presets=kept)
        write_settings()
        panel.set_presets_saved(kept)
        panel.set_preset_choices(names, auto, keys, cameras)
        show_history(state)
        log.info('redone; %d more to go forward', len(history.future))

    def busiest_screen():
        """The screen (x, y, width, height) most shown sections are on: the one a layout file is
        made for and fitted to."""
        counts = {}
        for window in windows.values():
            if window.wanted:
                found = screen_of(tuple(window.placement()), screens)
                if found is not None:
                    counts[tuple(found)] = counts.get(tuple(found), 0) + 1
        return max(counts, key=counts.get) if counts else tuple(screen or screens[0])

    @undoable
    def load_layout(places, what):
        """Put the sections as `places` {name: SectionPlace} has them: one step for Undo."""
        nonlocal settings
        places = {name: place for name, place in places.items() if name in windows}
        apply_places(places)
        settings = replace(settings, sections={**settings.sections, **places})
        write_settings()
        log.info('layout: %s', what)

    # The monitors as the Screen page numbers them: from left to right, then from the top.
    monitors = sorted(
        {s.geometry().getRect(): s.model() or s.name() for s in QGuiApplication.screens()}.items()
    )
    hud_screen = None  # the screen the Screen page shows the HUD on

    def show_hud_screen(found=None):
        """The monitor the HUD is on (`found`, else busiest_screen) on the Screen page."""
        nonlocal hud_screen
        hud_screen = found or busiest_screen()
        panel.set_own_screen(hud_screen[2:])
        panel.set_current_screen([place for place, _name in monitors].index(hud_screen))

    def follow_hud_screen():
        """Move mode: the HUD on another monitor than before (moved there, dragged, Undo): the page and the grid
        with it, once no mouse button is held."""
        if QGuiApplication.mouseButtons() == Qt.NoButton and busiest_screen() != hud_screen:
            show_hud_screen()
            show_grid(True)

    @undoable
    def move_to_monitor(index):
        """The whole HUD and every preset on the monitor chosen on the Screen page (a player's HUD came up on the
        wrong one, 2026-12-20). The presets too: they keep places on the desktop, so loading one, also by itself as a
        race begins, would take the HUD back."""
        nonlocal settings
        if design is not None:
            return
        target, _name = monitors[index]
        known = {section.name: section for section in layout}

        def moved(places):
            return layout_presets.on_monitor(
                places, screens, target, known, text_width, text_ink, settings.font_size
            )

        places = moved(layout_state()[0])
        kept = {number: moved(preset) for number, preset in settings.presets.items()}
        # The panel's own place forgotten: it opens beside the sections the next time.
        settings = replace(settings, presets=kept, panel_place=None)
        apply_places(places)
        settings = replace(settings, sections={**settings.sections, **places})
        # A box its content needs larger than the fit made it: onto the screen now, in the same step for Undo.
        boxes = {name: mover.known[name] for name in places if windows[name].wanted}
        pull_onto_screens(boxes, boxes, [target])
        write_settings()
        show_hud_screen(target)  # at once: an Undo before the next look is then seen as a move back
        show_grid(True)
        log.info('the HUD and %d presets moved to the monitor at %s', len(kept), target)

    def screen_default():
        """The shipped layout for the screen the sections are on."""
        target = busiest_screen()
        known = {section.name: section for section in layout}
        laid = layout_presets.layout_for(
            target[2:], own_folder, asset_path('presets'), known, text_width, text_ink
        )
        if laid:
            load_layout(layout_presets.absolute(laid, target), f'the default for {target[2]}x{target[3]}')

    def files_for(places):
        """The player's own images and fonts that `places` use, for the file they are saved to (packed.packed), as the
        player says; {} without any, None where they cancelled or one could not be read."""
        images = [images_dir / name for name in packed.images_of(places)] if images_dir is not None else []
        images = [path for path in images if path.is_file()]
        own_fonts()  # the files put in the folder since are known too
        families = packed.families_of(places, settings.font_family)
        fonts = files_of(families, fonts_dir) if fonts_dir is not None else []
        if not images and not fonts:
            return {}
        try:
            said = [
                f'{", ".join(path.name for path in paths)} ({packed.in_words(sum(p.stat().st_size for p in paths))})'
                if paths
                else ''
                for paths in (images, fonts)
            ]
            answer = ask_packed(panel, native, *said)
            if answer is None:
                return None
            log.info('layout file: images in it %s, fonts in it %s', *answer)
            return packed.packed(images if answer[0] else [], fonts if answer[1] else [])
        except OSError as error:
            log.warning('own files not read for a layout file: %s', error.strerror or error)
            warn(panel, native, f'Your images or fonts could not be read ({error.strerror}).')
            return None

    def files_from(chosen, places):
        """The images and fonts in the layout file `chosen` put into the player's folders; `places`, its sections, with the
        images' names there."""
        images, fonts = packed.unpacked(chosen)
        if not images and not fonts:
            return places
        names, failed = packed.put_in(images, images_dir)
        added, not_added = packed.put_in(fonts, fonts_dir)
        if added:
            panel.set_fonts(own_fonts(), settings.font_family)
        if names:
            forget_images()
            panel.set_image_files(image_names(images_dir))
        log.info('from the layout file: %d images, %d font files', len(names), len(added))
        if failed or not_added:
            log.warning('from the layout file, not written: %d', len(failed) + len(not_added))
            warn(
                panel,
                native,
                f'These files of the layout could not be saved: {", ".join(failed + not_added)}.',
            )
        return packed.with_images(places, names)

    def export_layout():
        """The layout to a file, for the screen the sections are on. On the design screen: the
        design, as Save design (exported there, it was the shrunken layout in the frame saved as one
        for this screen: found in the user's files on 2026-11-13)."""
        if design is not None:
            design_save()
            return
        files = files_for(layout_state()[0])
        if files is None:
            return
        target = busiest_screen()
        # customization/display_presets beside the app (asked for by the user on 2026-11-13).
        folder = layout_presets.ready_folder(own_folder) or Path.home()
        suggested = folder / layout_presets.file_name(target[2:])
        chosen = save_path(panel, native, 'Export layout', suggested, 'TurboHUD layouts (*.json)')
        if not chosen:
            return
        places = layout_presets.with_style(
            layout_presets.relative(layout_state()[0], target), settings.hud_style
        )
        try:
            layout_presets.save_file(
                chosen,
                places,
                target[2:],
                settings.font_size,
                settings.font_family,
                settings.style_colours,
                files,
            )
        except OSError as error:
            log.warning('the layout could not be exported: %s', error.strerror or error)
            warn(panel, native, f'The layout could not be saved there ({error.strerror}).')
            return
        log.info('layout exported, for %dx%d', target[2], target[3])

    def import_layout():
        """A layout from a file, fitted to the screen the sections are on where made for another."""
        start = layout_presets.ready_folder(own_folder) or Path.home()
        chosen = open_path(panel, native, 'Import layout', start, 'TurboHUD layouts (*.json)')
        if not chosen:
            return
        found = layout_presets.load_file(chosen)
        if found is None:
            warn(panel, native, 'That file is not a TurboHUD layout.')
            return
        size, places = found
        places = files_from(chosen, places)
        target = busiest_screen()
        if tuple(size) != tuple(target[2:]):
            known = {section.name: section for section in layout}
            places = layout_presets.fit_layout(places, size, target[2:], known, text_width, text_ink)
        colours = layout_presets.file_colours(chosen)
        if colours is not None:  # the styles' colours it was made in
            use_style_colours(colours, 'imported layout')
        load_layout(layout_presets.absolute(places, target), f'imported, made for {size[0]}x{size[1]}')

    def design_load():
        """Load design... on the design screen (asked for by the user on 2026-12-11: a design saved before, to go on
        with it): a layout file's sections in the frame, fitted to the size designed for where made for another; one
        step for Undo. The frame's label and the badge name the file."""
        if design is None:
            return
        designed, frame, scale, _own = design
        start = layout_presets.ready_folder(own_folder) or Path.home()
        chosen = open_path(panel, native, 'Load design', start, 'TurboHUD layouts (*.json)')
        if not chosen:
            return
        found = layout_presets.load_file(chosen)
        if found is None:
            warn(panel, native, 'That file is not a TurboHUD layout.')
            return
        size, places = found
        places = files_from(chosen, places)
        known = {section.name: section for section in layout}
        laid = layout_presets.fitted_to(places, size, designed, known, text_width, text_ink)
        colours = layout_presets.file_colours(chosen)
        if colours is not None:  # the styles' colours it was made in
            use_style_colours(colours, 'loaded design')
        source = Path(chosen).name
        load_layout(
            layout_presets.into_frame(laid, frame, scale),
            f'design for {designed[0]}x{designed[1]} loaded from a file made for {size[0]}x{size[1]}',
        )
        design_frame_window.set_label(design_label(designed, scale, source), design_frame_window.label_at)
        panel.set_designing(True, designed, scale, source)

    design = None  # while designing: (screen size, frame (x, y, w, h), scale, the own layout state)
    design_frame_window = None

    def design_start(width, height):
        """The design screen for a screen of width x height: a frame on the screen the sections
        are on, standing for it to scale, that size's layout shown in it (asked for by the user on
        2026-11-13: presets for screens one does not have)."""
        nonlocal design, design_frame_window, grid_frame
        if design is not None:
            design_end()
        size = (width, height)
        known = {section.name: section for section in layout}
        source_screen = busiest_screen()
        current = preset_in_use()
        if current is not None:
            # A preset in use (a Recording one, say): its sections, fitted to that size where it is not this
            # screen's (asked for by the user on 2026-12-11).
            source = preset_label(current[0], settings.preset_names)
            laid = layout_presets.design_places(
                layout_state()[0], source_screen, size, known, text_width, text_ink
            )
        else:
            # One's own layout for that size first (customization/display_presets), else the shipped one.
            source = ''
            laid = layout_presets.layout_for(
                size, own_folder, asset_path('presets'), known, text_width, text_ink
            )
        if not laid:
            return
        frame, scale = layout_presets.design_frame(size, source_screen)
        design = (size, frame, scale, layout_state())
        if design_frame_window is None:
            design_frame_window = DesignFrame(native)
        # Its label outside the frame where the screen has room, never over the sections (2026-12-11).
        label_at, frame_box = layout_presets.design_label_place(frame, source_screen, DESIGN_LABEL_ROOM)
        design_frame_window.set_label(design_label(size, scale, source), label_at)
        move_window(design_frame_window, frame_box, settle=True)
        design_frame_window.show()
        native.raise_window(design_frame_window)
        for window in windows.values():
            window.design = (frame, scale)  # its place label on the size being designed for
        grid_frame = (frame, scale)
        show_grid(not locked)  # in the frame only
        load_layout(layout_presets.into_frame(laid, frame, scale), f'designing for {width}x{height}')
        for window in windows.values():
            window.show_on_top()  # above the frame
        panel.set_designing(True, size, scale, source)
        log.info(
            'design screen: %dx%d at %.0f%%, from %s', width, height, scale * 100, source or 'its layout file'
        )

    def design_save():
        """The layout in the frame, at full size, to a file for that screen size; then the own
        layout back. Run from the source folder, assets/presets is offered: the shipped ones."""
        if design is None:
            return
        size, frame, scale, _own = design
        shown = layout_state()[0]
        for name, window in windows.items():
            if is_text_section(window.section) and name in shown:
                shown[name] = replace(shown[name], font=window.own_font or settings.font_size)
        places = layout_presets.with_style(
            layout_presets.out_of_frame(shown, frame, scale, size), settings.hud_style
        )
        files = files_for(places)
        if files is None:
            return  # still designing
        folder = layout_presets.ready_folder(own_folder) or Path.home()
        suggested = folder / layout_presets.file_name(size)
        chosen = save_path(panel, native, 'Save design', suggested, 'TurboHUD layouts (*.json)')
        if not chosen:
            return  # still designing
        try:
            layout_presets.save_file(
                chosen,
                places,
                size,
                settings.font_size,
                settings.font_family,
                settings.style_colours,
                files,
            )
        except OSError as error:
            log.warning('the design could not be saved: %s', error.strerror or error)
            warn(panel, native, f'The design could not be saved there ({error.strerror}).')
            return
        log.info('design for %dx%d saved', size[0], size[1])
        design_end()

    def design_end():
        """Leave the design screen: the frame goes, the own layout comes back."""
        nonlocal design, settings, grid_frame
        if design is None:
            return
        _size, _frame, _scale, own = design
        design = None
        if design_frame_window is not None:
            design_frame_window.hide()
        frame_seen.clear()
        for window in windows.values():
            window.design = None  # its place label on this screen again
        grid_frame = None
        show_grid(not locked)  # the whole screen again
        sections, font_size, family = own_layout_parts(own)
        settings = replace(settings, font_size=font_size)
        if family != settings.font_family:
            use_global_family(family)
        load_layout(sections, 'own layout back after designing')
        show_fonts()
        panel.set_designing(False)

    selected = None  # the section clicked last in move mode: the arrow keys nudge it
    chosen = []  # the sections selected in move mode, in the order picked: a click one, Ctrl+click adds or takes out

    def show_chosen():
        for window in windows.values():
            if window.selected != (window.section.name in chosen):
                window.selected = window.section.name in chosen
                window.update()
        if panel is not None:
            panel.set_selected(chosen)

    def select(name):
        nonlocal selected
        chosen[:] = [] if name is None else [name]
        selected = name
        show_chosen()
        if name is not None:
            panel.show_section(name)  # its options on the panel's Sections page

    def toggle(name):
        """Ctrl+click on a section in move mode (asked for by the user on 2026-12-11): it joins the sections selected,
        or leaves them, to group or ungroup them at once; the arrow keys nudge the one picked last."""
        nonlocal selected
        if name in chosen:
            chosen.remove(name)
        else:
            chosen.append(name)
        selected = chosen[-1] if chosen else None
        show_chosen()
        if selected is not None:
            panel.show_section(selected)
        log.info('move mode: selected %s', ', '.join(chosen) or 'none')

    @undoable
    def group_chosen():
        """The sections selected in one group (joined_group): the group one of them is in, else a free letter."""
        names = [name for name in chosen if name in windows]
        letter = joined_group(names, {name: window.group for name, window in windows.items()}, GROUPS)
        if len(names) < 2 or letter is None:
            log.info('group selected: nothing to do (%s)', ', '.join(names) or 'none selected')
            return
        for name in names:
            windows[name].group = letter
            panel.set_group(name, letter)
        mover.known.clear()  # start comparing afresh
        save()
        log.info('group %s: %s', letter, ', '.join(names))

    @undoable
    def ungroup_chosen():
        """The sections selected out of their groups."""
        names = [name for name in chosen if name in windows and windows[name].group]
        take_out_of_groups(names)
        log.info('ungrouped selected: %s', ', '.join(names) or 'none was in a group')

    frame_seen = {}  # section name -> its box at the last look, on the design screen

    def keep_in_frame():
        """The design screen: a section (or a whole group) dragged or sized out of the frame goes
        back in once it stands still, so a drag is never fought (asked for by the user on
        2026-11-20: sections stay in the design frame; the panel and TurboHUD's other windows
        may go anywhere)."""
        now = time.monotonic()
        boxes = {name: tuple(window.placement()) for name, window in windows.items()}
        still = {name: frame_seen.get(name) == box for name, box in boxes.items()}
        frame_seen.update(boxes)

        def movable(name):  # not while dragged or sized, nor right after TurboHUD moved it
            pending = mover.pending.get(name)
            return still[name] and (pending is None or now >= pending[1])

        groups = {name: window.group for name, window in windows.items()}
        moves = back_in_frame(boxes, groups, design[1], movable)
        for name, target in moves.items():
            move_window(windows[name], target, settle=True)
            mover.known[name] = target  # TurboHUD moved it: the group is not dragged along twice
            mover.pending[name] = (target, now + 1.0)
            frame_seen[name] = target
        if moves:
            log.info('design screen: back in the frame: %s', ', '.join(sorted(moves)))

    def nudge_selected(dx, dy):
        """Move the section clicked last by (dx, dy): as a drag, so its group follows and a run
        of nudges is one step for Undo (asked for by the user on 2026-11-13)."""
        window = windows.get(selected)
        if window is None or not window.wanted:  # a hidden one picked in the list: never moved unseen
            return
        x, y, width, height = window.placement()
        target = (x + dx, y + dy, width, height)
        if design is not None:
            target = inside(target, design[1])  # never out of the design frame
        window.taken_at = time.monotonic()
        move_window(window, target, settle=True)

    arrows = {Qt.Key_Left: 'left', Qt.Key_Right: 'right', Qt.Key_Up: 'up', Qt.Key_Down: 'down'}

    def save_preset_in_use():
        """Ctrl+S in move mode (asked for by the user on 2026-12-09) and the panel's Save: the layout saved into the preset in use, the
        one the panel shows (current_preset); none in use: said, nothing saved."""
        current = preset_in_use()
        if current is None:
            preset_status(f'No layout in use: {NEW_LAYOUT} keeps it', done=False)
            log.info('save: no preset in use, nothing saved')
            return
        log.info('save: preset %d', current[0])
        save_preset(current[0])

    class ArrowKeys(QObject):
        """In move mode, the arrow keys nudge the section clicked last; not while a text, number
        or list box has the keyboard (there they change its value). Ctrl+S saves the preset in use (only while
        TurboHUD has the keyboard: never a shortcut of the whole system)."""

        def eventFilter(self, watched, event):
            if locked or event.type() != QEvent.KeyPress:
                return False
            if (
                event.key() == Qt.Key_S
                and event.modifiers() & Qt.KeyboardModifierMask == Qt.ControlModifier
                and QApplication.activeModalWidget() is None
                and not event.isAutoRepeat()
            ):
                save_preset_in_use()
                return True
            if (
                event.key() == Qt.Key_G
                and event.modifiers() & Qt.ControlModifier
                and not event.modifiers() & (Qt.AltModifier | Qt.MetaModifier)
                and QApplication.activeModalWidget() is None
                and not event.isAutoRepeat()
            ):
                # Ctrl+G groups the sections selected, Ctrl+Shift+G ungroups them (2026-12-11).
                (ungroup_chosen if event.modifiers() & Qt.ShiftModifier else group_chosen)()
                return True
            if selected is None:
                return False
            key = arrows.get(event.key())
            if key is None or QApplication.activeModalWidget() is not None:  # a dialog: its own keys
                return False
            if isinstance(
                QApplication.focusWidget(), (QAbstractItemView, QAbstractSpinBox, QComboBox, QLineEdit)
            ):
                return False
            nudge_selected(*nudge(key, bool(event.modifiers() & Qt.ShiftModifier)))
            return True

    arrow_keys = ArrowKeys()
    app.installEventFilter(arrow_keys)
    for window in windows.values():
        window.clicked.connect(select)
        window.clicked.connect(lambda _name: (order_soon(), QTimer.singleShot(0, menu_forward)))
        window.toggled.connect(toggle)

    def undo():
        """Back one change. What the desktop reports may lag behind the move (see
        load_preset), so the settings take the earlier places, not what it says."""
        nonlocal settings
        previous = history.undo(layout_state())
        if previous is None:
            return
        (
            sections,
            presets,
            font_size,
            family,
            fonts,
            hud_style,
            styles,
            colours,
            names,
            auto,
            keys,
            cameras,
        ) = previous
        keys = keys_back(keys, settings.preset_keys, settings.presets, presets)
        settings = replace(
            settings,
            font_size=font_size,
            preset_fonts=fonts,
            preset_styles=styles,
            preset_colours=colours,
            preset_names=names,
            auto_presets=auto,
            preset_keys=keys,
            preset_cameras=cameras,
        )
        if family != settings.font_family:
            use_global_family(family)
        if hud_style != settings.hud_style:
            use_hud_style(hud_style)
        apply_places(sections)
        show_fonts()
        settings = replace(settings, sections={**settings.sections, **sections}, presets=presets)
        write_settings()
        panel.set_presets_saved(presets)
        panel.set_preset_choices(names, auto, keys, cameras)
        if panel.simple:
            allow_overlaps(sections)  # as they were, wanted so
            panel.simple_menu.say('')
        show_history(previous)
        log.info('undone; %d more to go back', len(history.past))

    # Tray icon (menu bar on the Mac): the way to move mode where there are no shortcuts.
    tray = QSystemTrayIcon(icon)
    tray.setToolTip('TurboHUD')
    menu = QMenu()
    move_action = QAction('Move mode', menu, checkable=True)
    move_action.triggered.connect(lambda checked: set_locked(not checked))
    quit_action = QAction('Quit TurboHUD', menu)

    def show_about(parent=None):
        """The app's icon, name and version in a small window."""
        box = QMessageBox(parent)
        box.setWindowTitle('About TurboHUD')
        box.setTextFormat(Qt.RichText)
        box.setText(about_text(__version__))
        box.setIconPixmap(icon.pixmap(96, 96))
        on_top(box, native).exec()  # above TurboHUD's windows on the Mac, as the settings it opens from

    about_action = QAction('About TurboHUD…', menu)
    about_action.triggered.connect(lambda: show_about())

    def show_report():
        """Which log to send and where, with a button to its folder (open_folder)."""
        box = QMessageBox()
        box.setWindowTitle('Report a problem')
        box.setTextFormat(Qt.RichText)
        box.setText(report_text([name for name in OTHER_LOGS if (folder / name).exists()]))
        open_folder = box.addButton(REPORT_OPEN, QMessageBox.AcceptRole)
        box.addButton(QMessageBox.Close)
        box.setDefaultButton(open_folder)
        on_top(box, native).exec()
        if box.clickedButton() is open_folder:
            open_folder(folder)

    news_due = time.monotonic() + NEWS_AFTER if unseen(settings.news_seen) and args.seconds is None else None

    def show_news(entries):
        """What's new, in front, without waiting for it to be closed."""
        nonlocal news_window
        if news_window is not None:
            news_window.deleteLater()
        news_window = on_top(NewsWindow(entries), native)
        news_window.read.connect(news_read)
        news_window.menu_wanted.connect(lambda: set_locked(False))
        show_on_main(news_window, native)
        news_window.show()
        log.info("what's new: shown")

    def news_read():
        nonlocal settings, news_due
        news_due = None
        if settings.news_seen != NEWEST:
            settings = replace(settings, news_seen=NEWEST)
            write_settings()

    def step_news(racing, now):
        """After an update What's new shows once, a moment after the start: never over an event or move mode, where it waits until
        they are over; hidden as an event begins."""
        showing = news_window is not None and news_window.isVisible()
        if racing and showing:
            news_window.hide()
        elif news_due is not None and now >= news_due and not racing and locked and not showing:
            if news_window is None:
                show_news(unseen(settings.news_seen))
            else:
                news_window.show()
                native.raise_window(news_window)

    news_action = QAction("What's new…", menu)
    news_action.triggered.connect(lambda: show_news(NEWS[:1]))
    report_action = QAction(REPORT_LABEL, menu)
    report_action.triggered.connect(lambda: show_report())
    quit_action.triggered.connect(app.quit)
    menu.addAction(move_action)
    # The on/off options for the whole HUD; a section's own are on its card alone (the user, 2026-12-15). In a
    # submenu, as in Settings: with them all in the menu it was 15 rows, and
    # omarchy's bar shows about 13 before it scrolls, so Quit was out of sight (reported by the user
    # on 2026-11-14).
    options_menu = menu.addMenu('Options')
    mph_action = QAction('Speed in mph', menu, checkable=True)
    mph_action.setChecked(settings.speed_unit == 'mph')
    mph_action.triggered.connect(lambda checked: set_mph(checked))
    options_menu.addAction(mph_action)
    backdrop_action = QAction('Light tint behind all sections', menu, checkable=True)
    backdrop_action.setChecked(settings.backdrop)
    backdrop_action.triggered.connect(lambda checked: set_backdrop(checked))
    options_menu.addAction(backdrop_action)
    group_tint_action = QAction('One tint for each group', menu, checkable=True)
    group_tint_action.setChecked(settings.group_tint)
    group_tint_action.triggered.connect(lambda checked: set_group_tint(checked))
    if canvas is not None or group_tints is not None:
        options_menu.addAction(group_tint_action)
    grid_action = QAction('Move mode grid', menu, checkable=True)
    grid_action.setChecked(settings.grid)
    grid_action.triggered.connect(lambda checked: set_grid(checked))
    options_menu.addAction(grid_action)
    director_action = QAction(f'{AUTO_DIRECTOR_LABEL} ({DIRECTOR_KEY})', menu, checkable=True)
    director_action.setChecked(directing())
    director_action.triggered.connect(lambda checked: set_auto_director(checked))
    if live is not None and director.available:
        options_menu.addAction(director_action)
    relearn_action = QAction('Relearn this track\'s map', menu)
    relearn_action.setToolTip(
        'Forget the map of the track or arena you are in; it is drawn again as it is driven'
    )
    relearn_action.triggered.connect(lambda: relearn_track())
    if any(section.drawing == 'map' for section in layout):
        menu.addAction(relearn_action)
    settings_action = QAction('Settings…', menu)
    settings_action.triggered.connect(lambda: open_settings())
    menu.addAction(settings_action)
    menu.addAction(report_action)
    menu.addAction(about_action)

    def install_from_menu():
        nonlocal settings
        settings, program = ask_and_install(settings, path, native, icon, where, bundle)
        if program is not None:
            log.info('installed: TurboHUD starts when the player starts it')
            app.quit()  # this copy, run from the download, quits; nothing starts by itself

    def uninstall_from_menu():
        remove = confirm_uninstall(where, native, folder)
        if remove is not None and uninstall_now(where, native, folder, remove):
            app.quit()

    if bundle is not None and where is not None:
        if installed_copy:
            uninstall_action = QAction(UNINSTALL_LABEL, menu)
            uninstall_action.triggered.connect(lambda: uninstall_from_menu())
            menu.addAction(uninstall_action)
        else:
            install_action = QAction(INSTALL_LABEL, menu)
            install_action.triggered.connect(lambda: install_from_menu())
            menu.addAction(install_action)
    menu.addSeparator()
    menu.addAction(quit_action)
    tray.setContextMenu(menu)
    if QSystemTrayIcon.isSystemTrayAvailable():
        tray.show()
    else:
        log.info('no tray on this desktop')

    def on_hotkey(number):
        # Leave the system's callback first, then act.
        if number in (HOTKEY_LOCK, HOTKEY_LOCK_BACKUP):
            log.info('%s pressed', LOCK_KEY if number == HOTKEY_LOCK else 'the second move-mode key')
            QTimer.singleShot(0, lambda: set_locked(not locked))
        elif number == HOTKEY_QUIT:
            log.info('Ctrl+Shift+Q pressed')
            QTimer.singleShot(0, app.quit)
        elif number == HOTKEY_STANDINGS:
            log.info('%s pressed', STANDINGS_KEY)
            QTimer.singleShot(0, toggle_standings_narrow)
        elif number == HOTKEY_DIRECTOR:
            log.info('%s pressed', DIRECTOR_KEY)
            QTimer.singleShot(0, lambda: set_auto_director(not directing()))
        elif number in HOTKEY_PRESETS:
            key = HOTKEY_PRESETS[number]
            log.info('%s pressed', key_name(key))
            QTimer.singleShot(0, lambda: load_key(key))

    shortcuts = native.register_hotkeys(on_hotkey)
    lock_keys = getattr(native, 'lock_keys', [])
    log.info(
        'shortcuts: %s' % (', '.join([*lock_keys, 'Ctrl+Shift+Q']) if shortcuts else 'none, system-wide')
    )
    shortcut_note = taken_note(
        lock_keys, taken_by=getattr(native, 'taken_by', 'another program (AMD Software?)')
    )
    if shortcut_note:
        log.warning(shortcut_note)
        tray.setToolTip(tray_text('starting', shortcut_note))
    if settings.start_message and args.seconds is None and tray.isVisible() and tray.supportsMessages():
        lock_key = (lock_keys[0] if lock_keys else LOCK_KEY) if shortcuts else None
        tray_name = 'menu bar' if sys.platform == 'darwin' else 'tray'
        tray.showMessage('TurboHUD is running', start_message(lock_key, tray_name), icon, 6000)
    # A click on the notice of the missing Accessibility permission opens it (asked for by the user on 2026-12-11).
    tray.messageClicked.connect(lambda: show_key_access() if message_shown[0] == 'key access' else None)

    def on_command(command):
        """A command from the command line (turbohud.control): 'ok' or an error text."""
        actions = {
            'ping': lambda: None,
            'toggle': lambda: set_locked(not locked),
            'move': lambda: set_locked(False),
            'lock': lambda: set_locked(True),
            'settings': open_settings,
            'standings': toggle_standings_narrow,
            'director': lambda: set_auto_director(not directing()),
            'quit': app.quit,
            **{f'preset{key}': partial(load_key, key) for key in PRESET_KEYS},
        }
        action = actions.get(command)
        if action is None:
            return f'unknown command {command!r}'
        for key in PRESET_KEYS:
            if command == f'preset{key}' and key not in settings.preset_keys:
                return f'no layout has the key {key}: give it one on the Layouts page'
        log.info('command: %s', command)
        QTimer.singleShot(0, action)  # answer first, then act
        return 'ok'

    commands = listen_for_commands(app, on_command)
    if shortcuts and not commands and getattr(native, 'bound', None):
        # Hyprland's keys run the command line, which needs the command socket.
        log.warning('no command socket: the Hyprland shortcuts would do nothing, so none')
        native.unregister_hotkeys()
        shortcuts, lock_keys = False, []
    log.info('commands: TurboHUD --toggle / --quit and the rest' if commands else 'no command socket')
    panel = MovePanel(
        native,
        layout,
        shortcuts,
        commands,
        tuple(settings.presets),
        lock_keys[0] if lock_keys else LOCK_KEY,
        settings.preset_names,
        settings.auto_presets,
        settings.menu_theme,
        settings.panel_size,
        settings.preset_keys,
        settings.reachable,
        {which: button_label(button.button) for which, button in layout_buttons.items()} or None,
        settings.preset_cameras if live is not None and watch_camera.available else None,
        settings.preset_order,
        settings.simple_menu,
    )
    section_bar = SectionBar(native, panel.theme)  # beside the section selected in move mode
    show_current_preset()
    show_event()
    make_settings()
    panel.preset_save_requested.connect(save_preset)
    panel.menu_theme_changed.connect(set_menu_theme)
    panel.simple_changed.connect(set_simple_menu)
    panel.simple_menu.wanted_changed.connect(set_simple_wanted)
    panel.simple_menu.picked.connect(select)
    panel.simple_menu.kind_picked.connect(show_simple_kind)
    panel.simple_menu.look_picked.connect(set_simple_look)
    panel.simple_menu.size_step.connect(set_simple_size)
    panel.simple_menu.setup_requested.connect(lambda: panel.set_setup(True, settings.hud_style, first=False))
    panel.simple_menu.tour_requested.connect(lambda: show_tour(DRAG))
    panel.simple_menu.wanted_changed.connect(lambda *_: tour_on(CHANGE))
    panel.simple_menu.look_picked.connect(lambda _look: tour_on(CHANGE))
    panel.tour.ended.connect(lambda: show_tour(NO_TOUR))
    panel.setup.left.connect(leave_setup)
    panel.setup.finished.connect(finish_setup)
    panel.size_kept.connect(keep_panel_size)
    panel.place_kept.connect(keep_panel_place)
    panel.preset_renamed.connect(rename_preset)
    panel.auto_preset_changed.connect(set_auto_preset)
    panel.preset_key_changed.connect(set_preset_key)
    panel.preset_camera_changed.connect(set_preset_camera)
    panel.preset_new_requested.connect(new_preset)
    panel.own_layout_requested.connect(save_own_layout)
    panel.reachable_changed.connect(set_reachable)
    panel.preset_moved.connect(move_preset)
    panel.layout_button_wanted.connect(want_layout_button)
    panel.layout_button_cleared.connect(lambda which: set_layout_button(which, ''))
    panel.preset_load_requested.connect(load_preset_by_hand)
    panel.preset_delete_requested.connect(delete_preset)
    panel.ungroup_requested.connect(ungroup)
    panel.font_size_changed.connect(set_own_font)
    panel.global_font_changed.connect(set_global_font)
    panel.all_global_requested.connect(all_global)
    panel.set_fonts(own_fonts(), settings.font_family)  # each section's own: show_fonts, below
    panel.family_changed.connect(set_section_family)
    panel.global_family_changed.connect(set_font_family)
    panel.all_global_family_requested.connect(all_global_family)
    panel.add_font_requested.connect(lambda: add_font(panel))
    panel.fonts_folder_requested.connect(open_fonts_folder)
    panel.spacing_changed.connect(set_spacing)
    panel.set_global_style(settings.hud_style)
    for name, window in windows.items():
        panel.set_style(name, window.own_style)
        panel.set_border(name, window.own_border)
        panel.set_section_colours(name, window.own_colours)
    panel.section_colours_changed.connect(set_section_colours)
    panel.set_image_files(image_names(images_dir))
    for name in IMAGE_NAMES:
        if name in windows:
            panel.set_picture(name, windows[name].picture, windows[name].section.label)
    panel.picture_changed.connect(set_picture)
    panel.image_wanted.connect(add_image)
    panel.images_folder_wanted.connect(open_images_folder)
    panel.image_file_wanted.connect(show_from_folder)
    panel.images_delete_wanted.connect(delete_images)
    if 'crosshair' in windows:
        panel.set_crosshair(windows['crosshair'].crosshair)
        panel.set_can_move_crosshair(car_names is not None)
    panel.crosshair_changed.connect(set_crosshair)
    panel.style_changed.connect(set_section_style)
    panel.border_changed.connect(set_section_border)
    panel.global_style_changed.connect(set_hud_style)
    panel.set_style_colours(settings.style_colours)
    panel.style_colour_changed.connect(set_style_colour)
    panel.all_global_style_requested.connect(all_global_style)
    panel.undo_requested.connect(undo)
    panel.redo_requested.connect(redo)
    panel.screen_default_requested.connect(screen_default)
    panel.set_screens(monitors)
    panel.screen_chosen.connect(move_to_monitor)
    panel.export_requested.connect(export_layout)
    panel.import_requested.connect(import_layout)
    panel.design_requested.connect(design_start)
    panel.design_save_requested.connect(design_save)
    panel.design_load_requested.connect(design_load)
    panel.design_cancel_requested.connect(design_end)
    panel.relearn_requested.connect(relearn_track)
    panel.save_requested.connect(save_preset_in_use)
    menu.aboutToShow.connect(relearn_available)
    panel.text_centred_changed.connect(set_text_centred)
    panel.winner_preview_changed.connect(show_winner_preview)
    panel.tint_changed.connect(set_tint)
    panel.tint_strength_changed.connect(set_section_tint_strength)
    panel.set_status_parts(settings.car_status_parts)
    panel.status_parts_changed.connect(set_status_parts)

    panel.set_analogue_clock(settings.analogue_clock)
    panel.analogue_clock_changed.connect(set_analogue_clock)
    panel.set_rev_colours(settings.rev_palette, settings.rev_own)
    panel.set_speedometer(settings.speedometer)
    panel.speedometer_changed.connect(set_speedometer)
    panel.set_pitch_look(settings.pitch_look)
    panel.set_delta_against(settings.delta_against)
    panel.delta_against_changed.connect(set_delta_against)
    panel.lap_forgotten.connect(forget_lap)
    panel.set_rockets_look(settings.rockets_look)
    panel.rockets_look_changed.connect(set_rockets_look)
    panel.pitch_look_changed.connect(set_pitch_look)
    panel.pitch_turned.connect(turn_pitch)
    panel.teams_laid.connect(lay_teams)
    panel.set_pit_layout(settings.pit_layout)
    panel.pit_layout_changed.connect(set_pit_layout)
    panel.rev_colours_changed.connect(set_rev_colours)
    for name, window in windows.items():
        panel.set_wanted(name, window.wanted)
    panel.lock_requested.connect(lambda: set_locked(True))
    panel.quit_requested.connect(quit_from_panel)
    panel.wanted_changed.connect(set_wanted)
    panel.section_picked.connect(select)
    section_bar.size_step.connect(size_section)
    section_bar.centre_wanted.connect(centre_from_bar)
    section_bar.style_picked.connect(style_from_bar)
    section_bar.wanted_picked.connect(wanted_from_bar)
    section_bar.more_wanted.connect(options_from_bar)
    section_bar.left.connect(lambda: select(None))
    panel.all_wanted.connect(set_all_wanted)
    panel.group_changed.connect(set_group)
    panel.ungroup_all_requested.connect(ungroup_all)
    panel.group_selected_requested.connect(group_chosen)
    panel.ungroup_selected_requested.connect(ungroup_chosen)
    panel.align_requested.connect(align)
    panel.place_typed.connect(type_place)
    show_fonts()
    for name, window in windows.items():
        panel.set_group(name, window.group)
        panel.set_text_centred(name, window.text_centred)
        panel.set_tint(name, window.backdrop)
        panel.set_tint_strength(name, window.tint_level)

    starting = start_preset(settings)
    if starting is not None:
        last_preset = starting  # before its sections are placed (own_size)
        # The Race preset is the default layout: TurboHUD starts in it, not in the one left at the
        # last quit (a recording's, say). Before the history, so Undo does not go back past it.
        places = preset_places(settings.presets[starting], windows, screens)
        places = off_where_left_out(places, settings.sections)  # as loading it does
        family = settings.preset_fonts.get(starting)  # its global font, where it keeps one
        if family is not None and family != settings.font_family:
            use_global_family(family)
        style = settings.preset_styles.get(starting)  # its global HUD style, where it keeps one
        if style is not None and style != settings.hud_style:
            use_hud_style(style)
        if starting in settings.preset_colours:  # and the styles' colours
            use_style_colours(settings.preset_colours[starting], f'preset {starting}')
        apply_places(places)
        settings = replace(settings, sections={**settings.sections, **places})
        # The preset in use (current_preset) from the start: changed by hand, the panel still names it and
        # Ctrl+S saves into it (reported on 2026-12-09: neither knew the preset TurboHUD started in): last_preset.
        write_settings()
        log.info('started in preset %d, the one for a race', starting)
    history = LayoutHistory(layout_state())
    # Move mode ends only by its shortcut or the panel's Lock (asked for by the user on
    # 2026-11-13): a click elsewhere, on the game or the desktop, no longer locks it.

    last_seen = 0.0

    shown_status = None
    game_watch = GameWatch()  # Quit with TSU

    # The tester's stutter (2026-11-13): slow frames and reads with their time and the garbage
    # collections in them, and which sections cost the drawing (turbohud.core.stalls).
    stalls.watch.install()
    from turbohud.core import memory

    def flush_summaries():
        """With the 30 s summary of reads and frames: the collections, and TurboHUD's own memory
        (a tester's Mac had 2.9 GB left, 2026-11-16; one system call, about 8 microseconds)."""
        stalls.watch.flush()
        memory.watch.flush()

    # Where its memory is (looked into with the user on 2026-11-20: +350 MB in 18 min of racing on Linux).
    memory.watch.add_part('Python objects', memory.python_objects)
    memory.watch.add_part('C heap', memory.c_heap_text)
    memory.watch.add_part('drawn texts', cached_images)
    if memory.tracing_asked():
        memory.watch.trace()
    memory.watch.flush()  # once at the start, so a log without a race has it too
    frames = FrameTimes(
        time.monotonic,
        log.info,
        gc_during=stalls.watch.during,
        parts=SectionWindow.take_drawing_by,
        on_flush=flush_summaries,
    )
    pacer = FramePacer()
    drawn_before = 0.0

    def apply_reads():
        reads = settings.reads_per_second
        pacer.most = 2 / reads
        frames.slow_after = slow_frame_after(reads)  # a slow frame by the rhythm the reads set
        if live is not None:
            live.read_interval = 1 / reads
            log.info('race reads: at most %d a second', reads)

    apply_reads()

    front = FrontWatch(getattr(native, 'game_in_front', None))
    rumble_front = FrontWatch(getattr(native, 'game_in_front', None))  # no rumble behind another program
    apply_rumble()

    def step_cover(now):
        """The director's black cover a frame on: in while it moves the camera past several cars, out after."""
        nonlocal cover_window
        if not director.cover and (cover_window is None or cover_window.level == 0.0):
            return
        if cover_window is None:
            cover_window = CoverWindow(native, DIRECTOR_FADE)
        primary = QGuiApplication.primaryScreen()
        sections = [tuple(w.placement()) for w in windows.values() if w.wanted]
        place = grid_screen(screens, sections, primary.geometry().getRect() if primary else None)
        cover_window.step(director.cover, place, [w for w in windows.values() if w.isVisible()], now)

    def step_hints(snapshot, now):
        """The short hints and a loaded layout's name a frame on (core.hints)."""
        nonlocal hint_window, hint_said, settings
        if not hints_possible:
            return
        clear = settings.hints and locked and not front.veiled
        # No hint about it where the player wants the camera left alone.
        director_on = settings.auto_director if director.available and settings.camera_control else None
        grid = on_grid(snapshot, now)
        if hints.update(snapshot.state, grid, now, clear, director_on, native_hud.last_press):
            settings = replace(settings, hints_known=tuple(name for name in HINTS if name in hints.known))
            save()
        if not grid or front.veiled or design is not None:
            layout_said.clear()  # during an event only
            rockets_line.clear()
        name_level = layout_said.level(now)
        tour_level = tour_said.level(now) if locked else 0.0
        rockets = snapshot.state.rockets if grid and snapshot.state is not None else None
        may_say = settings.rockets_said and locked and not front.veiled and hints.name is None
        news = rockets_news.due(rockets, now, may_say and max(name_level, tour_level) <= 0.0)
        if news:
            rockets_line.say(news, now, ROCKETS_SAID_SECONDS)
        rockets_level = rockets_line.level(now) if locked else 0.0
        # Not cleared as the event ends: whoever is the last one in reads it over TSU's results.
        tags = settings.class_tags if standings_options(settings, RACE_STANDINGS).classes else ()
        how = race_summary.update(snapshot.state if snapshot.status == RACING else None, tags)
        if how:
            log.info('race summary: %s', how)
            if settings.race_summary and locked:
                summary_line.say(how, now, RACE_SUMMARY_SECONDS)
        summary_level = summary_line.level(now) if locked and not front.veiled else 0.0
        if (
            hints.name is None
            and max(name_level, tour_level, rockets_level, summary_level) <= 0.0
            and (hint_window is None or not hint_window.isVisible())
        ):
            return
        if hint_window is None:
            hint_window = HintWindow(native)
        primary = QGuiApplication.primaryScreen()
        sections = [tuple(w.placement()) for w in windows.values() if w.wanted]
        screen = grid_screen(screens, sections, primary.geometry().getRect() if primary else None)
        if hints.name != hint_said[0]:
            key = DIRECTOR_KEY
            if hints.name == 'tsu_hud':
                own = player_keys.hud_key()
                key = tsu_key_label(own) if own is not None else "TSU's Hide UI key"
            hint_said = (hints.name, HINT_TEXTS.get(hints.name, '').format(key=key))
        if tour_level > 0.0:
            hint_window.step(tour_said.text, tour_level, screen)
        elif name_level > 0.0:  # over a hint: it is what the player just did
            hint_window.step(layout_said.text, name_level, screen)
        elif summary_level > 0.0:
            hint_window.step(summary_line.text, summary_level, screen)
        elif rockets_level > 0.0:
            hint_window.step(rockets_line.text, rockets_level, screen)
        else:
            hint_window.step(hint_said[1], hints.level(now), screen)

    def tick():
        nonlocal last_seen, shown_status, drawn_before, flags_used, cars_used
        if stepped_back is not None and stepped_back.update(time.monotonic()):
            step_forward()
        if front.update(settings.hide_behind, locked, time.monotonic()):
            for window in windows.values():
                window.set_veiled(front.veiled)
            if group_tints is not None:
                group_tints.refresh()
            log.info(
                'TSU %s: the HUD %s',
                'not in front' if front.veiled else 'in front',
                'hidden' if front.veiled else 'shown',
            )
        if game_flags and not flags_used:
            flags_used = True
            if game_flags[0] is not None:
                use_game_flags(game_flags[0])
                for window in windows.values():
                    window.update()  # drawn again with the game's flags
        if game_cars and not cars_used:
            cars_used = True
            show_cars(game_cars[0])
        if rumble is not None and rumble_front.update(rumble.on, True, time.monotonic()):
            rumble.feel.quiet = rumble_front.veiled
            log.info(
                'rumble: %s', 'quiet, TSU is not in front' if rumble_front.veiled else 'TSU is in front again'
            )
        racing, fresh = False, True
        if live is None:
            step_news(False, time.monotonic())
        else:
            snapshot = live.snapshot()
            if game_watch.gone(snapshot.status, time.monotonic()) and (settings.quit_with_tsu or started_tsu):
                log.info(
                    'TSU has quit: TurboHUD quits with it (%s)',
                    'Quit with TSU' if settings.quit_with_tsu else 'Start TSU with TurboHUD',
                )
                app.quit()
                return
            racing = snapshot.status == RACING
            moment = time.monotonic()
            step_news(racing, moment)
            native_hud.update(settings.hide_tsu_hud, snapshot.state, on_grid(snapshot, moment), moment)
            own_cameras = watching_cameras(settings, last_preset)
            camera = watch_camera.update(
                snapshot.state if racing else None,
                own_cameras[0],
                own_cameras[1],
                moment,
                own_cameras[2],
            )
            if camera is None:  # one key at a time: the camera first, the director's a frame on
                director.update(directing() and racing, snapshot.state, battles, moment)
            step_cover(moment)
            if camera is not None:
                pitch_motion.side.reset()  # the camera it was looked up by is about to go
            step_side(snapshot.state, moment)
            step_see_through(moment)
            step_ball_arrow()
            step_aim_mark()
            step_watch_rows(on_grid(snapshot, moment), snapshot.state, moment)
            step_hints(snapshot, moment)
            due, fresh = pacer.due(snapshot.read_at, racing, time.monotonic())
            if not due:
                return
        began = time.perf_counter()
        # One of each two in move mode: the open page's (they may be at the same place).
        for name in (*STANDINGS, 'watched', 'arenawatched'):
            if name in windows:
                side = 'arena' if name in ('arenatimes', 'arenawatched') else 'racing'
                windows[name].set_aside(not locked and panel is not None and side != panel.event_side)
        # In the Simple menu the sections of one kind of arena event at a time: they may all be at the same place.
        # In Races and Watching none of them (''): they never show there.
        event = None
        if not locked and panel is not None and panel.simple:
            event = panel.simple_menu.event_shown if panel.simple_menu.kind == 'arena' else ''
        for name, kind in simple.EVENT_OF.items():
            if name in windows:
                windows[name].set_aside(event is not None and kind != event)
        current = contents()
        previewing = False
        if not locked:
            relearn_available()  # a race may start or end while the panel is open
            show_saved_lap()
            if 'lap' not in current and live is not None:
                current = {**preview(), **current}  # no race: the preview race, to place the sections by
                previewing = True
        # Not a section: facts for its box; the preview race's are not the event's (StandingsRoom.seen).
        fit_standings_room(current.pop('standingsfacts', None), previewing)
        if 'carstatus' in current:  # only the parts the player picked (Settings.car_status_parts)
            current['carstatus'] = status_parts_rows(current['carstatus'], settings.car_status_parts)
        fit_car_status(current.get('carstatus'))
        together = flags_combined(current)
        if live is not None:
            text = tray_text(status_text(live.snapshot()), live.warning() or key_note or shortcut_note)
            if text != shown_status:
                tray.setToolTip(text)
                shown_status = text
        for name, window in windows.items():
            blue = blue_shown(name, current.get('blue'), together, settings.blue_frame)
            if name in BANNERS:
                blue = None  # the banners draw no blue frame
            rows = current.get(name, [])
            if name == 'deltabar' and window.style.name in CARD_STYLES:
                rows = card_rows(current)  # its card shows the running lap and the last and best lap
            elif window.laid.layout in TURBO_LAID:
                rows = turbo_contents(current, name, window.laid.layout)
            elif name == 'speed' and window.laid.layout in (
                MINIMAL_SPEED,
                BROADCAST_BAR,
                BROADCAST2_BAR,
                COCKPIT_RING,
            ):
                # Side by side with the running lap (and the delta in the bar, the fuel in the card).
                rows = speed_contents(current, window.laid.layout)
            elif name == 'times' and window.laid.layout == COCKPIT_LAPS:
                rows = times_contents(current, window.laid.layout)  # with the running and the fastest lap
            elif name in STANDINGS and window.laid.layout in LIST_LAYOUTS:
                rows = list_with_lap(
                    current, window.laid.layout, name
                )  # the lap and the time left on top, as in the concepts
                if window.laid.layout == COCKPIT_LIST:
                    # Its words always on two lines (asked for by the user on 2026-12-12; before, only where one
                    # was too narrow): the box always had room for both.
                    rows = split_head(rows)
            if name in ROW_FITTED and (name != 'points' or settings.points_all):
                fit_standings_rows(window, rows)
            elif name in FITTED_BOARDS:
                fit_board(name, rows)
            if window.show_content(
                rows,
                current.get('pedals'),
                blue,
                current.get('radar'),
                current.get('trackmap'),
                current.get('levels', {}).get(name),
                current.get('deltaview'),
                current.get(BANNERS[name]) if name in BANNERS else None,
                current.get('steering') if name == 'speed' else None,  # the others need no redraw for it
            ):
                window.update()  # only what changed: drawing every section each frame stutters
        if group_tints is not None and locked:
            group_tints.refresh()  # a section emptied, filled or moved (a preset): its group's tint follows
        if locked:
            keep_behind(time.monotonic())
        if racing:
            frames.frame(time.perf_counter() - began, SectionWindow.drawing_time - drawn_before, fresh)
        else:
            frames.flush()
        drawn_before = SectionWindow.drawing_time
        if not locked and time.monotonic() - last_seen >= PLACEMENT_EVERY:
            # In move mode, note where the sections are: on Wayland only the desktop
            # knows, and it may no longer say once TurboHUD is quitting. Grouped sections
            # follow the one being dragged, and a drag that ends is one step for Undo.
            last_seen = time.monotonic()
            if any(w.group for w in windows.values()):
                follow_groups(last_seen)
            if design is not None:
                keep_in_frame()
            else:
                keep_on_screens()
                keep_apart()
                follow_hud_screen()
            state = layout_state()
            show_moved_places(state[0])
            step_bar(state[0])
            if stepped_back is None:
                keep_behind(time.monotonic())
                keep_menu_in_front()
            if panel is not None:  # each card's X, Y, W and H follow the sections
                frame = design[1:3] if design is not None else None
                panel.show_places(
                    {
                        n: place_numbers((p.x, p.y, p.width, p.height), screens, frame)
                        for n, p in state[0].items()
                    }
                )
            keep_text_boxes({n: (p.x, p.y, p.width, p.height) for n, p in state[0].items()}, last_seen)
            if history.look(state, last_seen) and design is None:
                # Dragged or resized: kept now, not only once locked, so the panel says (changed) (reported by the user
                # on 2026-12-23).
                save()
                in_hand_now = taken_in_hand()
                if in_hand_now:  # dragged onto another: where the player wants it
                    tour_on(DRAG)
                    if panel.simple:
                        allow_overlaps(state[0], in_hand_now)
                    for window in windows.values():
                        window.taken_at = None
            show_history(state)
        if args.seconds is not None and time.monotonic() - started >= args.seconds:
            log.info('time is up')
            app.quit()

    if narrow_button is not None:
        button_timer.timeout.connect(look_at_narrow_button)
        watch_narrow_button()
    if car_names is not None and hasattr(
        native, 'key_down'
    ):  # Windows: the names above the cars' keyboard key
        from turbohud.tsu.controller import KeyPress

        names_key = KeyPress()
        names_key_timer.timeout.connect(look_at_names_key)
        watch_names_key()
    timer = QTimer()
    timer.timeout.connect(tick)
    timer.start(FRAME_MS)  # also lets Python see Ctrl+C between frames
    if live is not None:

        class Reads(QObject):
            arrived = Signal()

        reads = Reads()
        reads.arrived.connect(tick, Qt.QueuedConnection)  # from the reading thread to this one
        live.on_read = race_read
        apply_car_names()
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    # Without shortcuts or tray, locked could not be undone; a first start begins with the setup's questions.
    if args.move or settings.setup_due or not shortcuts and not tray.isVisible():
        set_locked(False)
    app.exec()
    if not locked:
        set_locked(True)  # saves and hands the focus back
    else:
        save()
    if live is not None:
        live.on_read = None
        live.on_names = None
        live.stop()
    if ball_arrow is not None:
        ball_arrow.set_on(False)
    if aim_mark is not None:
        aim_mark.set_on(False)
    if car_names is not None:
        car_names.stop()
    if pad is not None:
        pad.stop()
    if rumble is not None:
        rumble.set_on(False)
        rumble.listen(False)
    native.unregister_hotkeys()
    tray.hide()
    log.info('done')
    return 0


def preset_key(text):
    """--preset's key; 10, preset 10's until 2026-12-23, is the 0 it has now."""
    return int(text) % 10 if text.strip() == '10' else int(text)


def command_of(args):
    """The command for a running TurboHUD that the arguments ask for, or None."""
    for name in ('toggle', 'lock', 'settings', 'standings', 'director', 'quit'):
        if getattr(args, name):
            return name
    return None if args.preset is None else f'preset{args.preset}'


TAKEN_SECONDS = 30  # after taking hold of a section, a change of its place is the player's (taken_in_hand)
TOUR_SAID_SECONDS = 8.0  # how long the tutorial's line stays over the game once locked
LOOK_TRIES = 8  # steps smaller a new look in the Simple menu may take to have room (set_simple_look)
UNINSTALL_WAIT = 10  # seconds for a running TurboHUD to quit before --uninstall (or an update) goes on


def wait_until(done, seconds, sleep=time.sleep, clock=time.monotonic):
    """Whether `done()` came true within `seconds`, asked every 0.2 s."""
    end = clock() + seconds
    while not done():
        if clock() >= end:
            return False
        sleep(0.2)
    return True


UPDATE_TITLE = 'Update TurboHUD'
UPDATE_YES = 'Quit it and update'


def update_question(installed, version=__version__):
    """What a newer download asks when a TurboHUD is running (update_wanted)."""
    running = f'TurboHUD {installed}' if installed else 'TurboHUD'
    return (
        f'{running} is running. This download is TurboHUD {version}.\n\n'
        f'Quit the running one and update to {version}? No leaves it running as it is.'
    )


def update_wanted(bundle, where, ask, installed, version=__version__):
    """Whether a start while a TurboHUD runs offers to update: this is the built app from elsewhere than the
    install folder, which would offer to install (install.offer_wanted, `ask` the player's Ask to install), and
    the installed one is older or none (asked for by the user on 2026-12-10: a newer download only switched the
    running one to move mode, its install window never showing)."""
    from turbohud.core import install

    return install.offer_wanted(bundle, where, ask) and not install.runs_installed_instead(installed, version)


def ask_update(args, box_class=None):
    """For tell_running, at a plain start while a TurboHUD runs: 'update' (the player said to quit it and
    update), 'no' (said not to) or None (nothing to offer: see update_wanted)."""
    from turbohud.core import install

    bundle = install.bundle_of()
    if bundle is None:
        return None  # the source folder: never installs
    where = install.places()
    ask = load_settings(settings_dir() / SETTINGS_FILE).ask_install
    if not install.offer_wanted(bundle, where, ask):
        return None
    installed = install.installed_version(where)
    if not update_wanted(bundle, where, ask, installed, __version__):
        return None
    from PySide6.QtWidgets import QMessageBox

    qt_app()  # kept for the start that follows on 'update' (run)
    box = (box_class or QMessageBox)(
        QMessageBox.Question, UPDATE_TITLE, update_question(installed, __version__)
    )
    yes = box.addButton(UPDATE_YES, QMessageBox.AcceptRole)
    box.addButton(QMessageBox.No)
    box.exec()
    return 'update' if box.clickedButton() is yes else 'no'


def tell_running(args, send=None, update=ask_update):
    """Pass a command to a running TurboHUD (see turbohud.control). Returns an exit code
    when that is all there is to do, or None to start TurboHUD: no command and none
    running, or --move with none running, or a newer download asked to update the running
    one (`update`, ask_update: then the running one has quit, and args.updating is set)."""
    from turbohud import control

    send = send or control.send
    command = command_of(args)
    if command is None:
        # A plain start (or --move) while TurboHUD runs: move mode there, no second copy.
        if send('ping') != 'ok':
            return None
        if getattr(args, 'uninstall', False):
            # Windows' Settings > Apps runs this with TurboHUD maybe running: quit it, then go on.
            send('quit')
            if not wait_until(lambda: send('ping') != 'ok', UNINSTALL_WAIT):
                print('TurboHUD is running and did not quit: quit it, then uninstall.', file=sys.stderr)
                return 1
            return None
        if getattr(args, 'login', False):
            return 0  # started at login while it already runs: nothing to change
        if getattr(args, 'install', False):
            print(
                'TurboHUD is running: quit it first (--quit), then start this one with --install.',
                file=sys.stderr,
            )
            return 1
        offer = update(args) if update is not None and not args.move else None
        if offer == 'no':
            return 0
        if offer == 'update':
            send('quit')
            if not wait_until(lambda: send('ping') != 'ok', UNINSTALL_WAIT):
                print('TurboHUD is running and did not quit: quit it, then start this one.', file=sys.stderr)
                return 1
            args.updating = True  # main waits for the running one's lock to go
            return None
        send('move')
        print('TurboHUD is already running: switched it to move mode (quit it with --quit).')
        return 0
    answer = send(command)
    if answer is None:
        print('TurboHUD is not running.', file=sys.stderr)
        return 1
    if answer != 'ok':
        print(f'TurboHUD: {answer}', file=sys.stderr)
        return 1
    return 0


PROBE_FLAG = '--probe'  # Steam's launch option: TurboHUD --probe %command% (turbohud.tsu.probe)


def launch_option(frozen=None, executable=None, source=None):
    """The line for TSU's launch options in Steam that starts the game through the memory probe:
    the bundled app itself, or from the source folder the probe script."""
    frozen = getattr(sys, 'frozen', False) if frozen is None else frozen
    if frozen:
        return f'"{executable or sys.executable}" {PROBE_FLAG} %command%'
    source = Path(source or Path(__file__).resolve().parents[1])
    # With '/' on every system: the line is for Steam on Linux.
    return f'python3 "{(source / "tsu_memory_probe.py").as_posix()}" %command%'


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == [PROBE_FLAG]:
        # Steam starts the bundled app in place of TSU; the game's own arguments follow, so
        # they must not go through argparse. No Qt and no settings: only the probe runs.
        from turbohud.tsu import probe

        return probe.main(argv[1:])
    args = parse_args(argv)
    if args.launch_option:
        print(launch_option())
        return 0
    code = tell_running(args)
    if code is not None:
        return code
    try:
        import PySide6  # noqa: F401 - only checks that Qt is there
    except ImportError:
        print('TurboHUD needs PySide6. Start it with run_turbohud.sh (macOS, Linux) or', file=sys.stderr)
        print('run_turbohud.cmd (Windows), which set it up first.', file=sys.stderr)
        return 2
    folder = settings_dir()
    lock = single_instance(folder)  # before the log: a second copy would empty the running one's
    if lock is None and (args.uninstall or getattr(args, 'updating', False)):
        # The running one just quit (tell_running): its lock goes soon.
        locks = []

        def locked():
            locks.append(single_instance(folder))
            return locks[-1] is not None

        wait_until(locked, 5)
        lock = locks[-1] if locks else None
    if lock is None:
        already_running()
        return 0
    setup_log(folder)
    log_errors()
    try:
        result = run(args, folder)
    finally:
        lock.unlock()
    if isinstance(result, Path):  # installed: the installed TurboHUD runs in place of this one
        from turbohud.core import install

        install.start_detached(result)
        return 0
    return result
