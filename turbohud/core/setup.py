"""The setup of a first start and the tutorial after it (asked for by the user on 2026-12-28; the questions are those of the
pictures the user was shown on 2026-12-27): what the player does in TSU, which look, how much to show; then three steps to do
once on the real HUD. The pages: overlay.setup_page; the layouts are made by the app (finish_setup)."""

from turbohud.core.simple import OVER_ALL, SECTIONS
from turbohud.core.styles import BROADCAST2, CLASSIC, TURBO

# What the player does: (a kind of event (core.simple.KINDS), its name, a few words).
DOES = (
    ('race', 'Race', 'Your place, laps, car and the cars around you'),
    ('watch', 'Watch', 'Recordings and spectating: who is on camera and who is fighting'),
    ('arena', 'Arena events', 'Soccer, Sumo, Tag, Capture the flag and the others'),
)
DOES_FIRST = ('race', 'watch')  # ticked at first
LOOK_FIRST = 'cockpit'
LOOKS = (
    (LOOK_FIRST, "A car's dashboard with round gauges"),
    (TURBO, 'Dark cards, red edges, big numbers'),
    ('broadcast', 'Like a race on TV'),
    (BROADCAST2, 'TV with slanted bars'),
    ('minimal', 'Only the text, almost no boxes'),
    (CLASSIC, 'Simple see-through boxes'),
)
ESSENTIAL, STANDARD, EVERYTHING = 'essential', 'standard', 'everything'
AMOUNTS = (
    (ESSENTIAL, 'Essential', 'the order, your laps, your car, the map, flags and penalties'),
    (STANDARD, 'Standard', 'also the cars near you, the radar, your lap times and speed'),
    (EVERYTHING, 'Everything', 'also the slipstream and a clock'),
)
AMOUNT_FIRST = STANDARD
# How many of each kind's list (core.simple.SECTIONS, the most useful first) an amount shows; Everything: all of it but the
# Crosshair.
_COUNTS = {
    ESSENTIAL: {'race': 7, 'watch': 6, 'arena': 7},
    STANDARD: {'race': 14, 'watch': 11, 'arena': 12},
}

# The tutorial's steps (Settings.tour): what each asks for once; DONE says how to go on, NO_TOUR: none.
NO_TOUR, DRAG, CHANGE, LOCK, DONE = range(5)
TOUR_TEXTS = {
    DRAG: 'Drag any section on the screen to where you want it.',
    CHANGE: 'Switch a section on or off in the list, or pick another look.',
    LOCK: 'Press Lock HUD: this menu goes, the HUD stays over the game. {key} brings the menu back.',
    DONE: 'That is all you need. {key} opens this menu whenever you want to change something.',
}
TOUR_STEPS = 3  # those counted: DONE is none to do


def sections_for(kind, amount):
    """The sections `amount` shows in events of `kind`, the most useful first; never the Crosshair, in the middle of the
    picture: only for who turns it on."""
    names = tuple(name for name, _words in SECTIONS[kind] if name not in OVER_ALL)
    return names[: _COUNTS.get(amount, {}).get(kind, len(names))]


def tour_text(step, key):
    """The tutorial's line at `step`; `key`: how to come back to the menu (menu_key)."""
    return TOUR_TEXTS[step].format(key=key)


def menu_key(lock_key, shortcuts):
    """What opens move mode: its shortcut, or the icon's menu where the system gives TurboHUD none."""
    return lock_key if shortcuts else "Move mode in the TurboHUD icon's menu"


def tour_after(step, done):
    """The step after the player did what step `done` asks for: the next one, or `step` still where it asks for another."""
    return step + 1 if step == done and step in (DRAG, CHANGE, LOCK) else step
