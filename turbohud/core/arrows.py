"""The Standings' overtake arrows (asked for by a player on 2026-12-07, chosen by the user: in the
number's place, turning over like a card): when a driver's place in the Standings changes, their
position number turns over to a green arrow up (a place gained) or a red arrow down (a place lost),
stays ARROW_SECONDS, then turns back to the new number. Nothing else in the row moves.

The places come from the Standings' order, which takes a new order only once it has lasted
race.SWAP_HOLD: so an arrow is an overtake that held, not cars side by side. A driver joining or
leaving moves the others' numbers without anyone passing: then no arrows, only the new places kept.
"""

import math
from dataclasses import dataclass

ARROW_SECONDS = 3.0  # from the first turn to the number back
FLIP_SECONDS = 0.3  # each turn: the face narrows to a line in half of it, the other opens in the other half
UP, DOWN = 'up', 'down'


@dataclass(frozen=True)
class Turn:
    """What a position's box shows `elapsed` seconds into its arrow: `face` the arrow or the number,
    `height` how open it is, 0 (a line, edge on) to 1 (flat), for the drawing's vertical scale."""

    face: str  # 'arrow' or 'number'
    height: float


SETTLED = Turn('number', 1.0)


def turn_at(elapsed):
    """The Turn `elapsed` seconds after an arrow began: the number turning over to the arrow in the
    first FLIP_SECONDS, the arrow flat, then turning back to the number in the last FLIP_SECONDS."""
    if elapsed < 0 or elapsed >= ARROW_SECONDS:
        return SETTLED
    into = min(elapsed, ARROW_SECONDS - elapsed)  # the way back is the way there, played backwards
    if into >= FLIP_SECONDS:
        return Turn('arrow', 1.0)
    half = FLIP_SECONDS / 2
    if into < half:
        return Turn('number', math.cos(math.pi / 2 * into / half))
    return Turn('arrow', math.sin(math.pi / 2 * (into - half) / half))


def turning(elapsed):
    """Whether a position's box is mid-turn `elapsed` seconds after its arrow began (drawn each
    frame then; while the arrow is flat a frame now and then is enough)."""
    return 0 <= elapsed < ARROW_SECONDS and min(elapsed, ARROW_SECONDS - elapsed) < FLIP_SECONDS


class PositionArrows:
    """Each driver's arrow, from their place in the Standings at each read (update)."""

    def __init__(self):
        self.places = {}  # name -> the place shown at the last read
        self.arrows = {}  # name -> (UP or DOWN, monotonic time it began)

    def reset(self):
        """Forget the places: a new event or race starts with no arrows."""
        self.places, self.arrows = {}, {}

    def update(self, places, now):
        """{name: (UP or DOWN, began)} for the drivers with an arrow at monotonic time `now`, from
        `places` {name: place shown} (the class place in a multi-class race)."""
        if self.places and set(places) == set(self.places):
            for name, place in places.items():
                before = self.places[name]
                if place != before:
                    self.arrows[name] = (UP if place < before else DOWN, now)
        elif set(places) != set(self.places):
            self.arrows = {}  # a driver came or went: the numbers moved, nobody passed
        self.places = dict(places)
        self.arrows = {
            name: arrow
            for name, arrow in self.arrows.items()
            if name in places and now - arrow[1] < ARROW_SECONDS
        }
        return dict(self.arrows)

    def current(self, now):
        """{name: (UP or DOWN, began)} of the arrows still turning at monotonic time `now`, as the last update left
        them: for Nearby cars (asked for by the user on 2026-12-12), the same arrows as the Standings'."""
        return {name: arrow for name, arrow in self.arrows.items() if now - arrow[1] < ARROW_SECONDS}


MOVED_HEADING = '+/-'  # the Standings' column of the places won or lost since the grid (core.gridplaces)


def moved_text(started, place):
    """'+2' for two places won, '-1' for one lost, '0' for none; '' where the place on the grid is not known."""
    if started is None:
        return ''
    return f'{started - place:+d}' if started != place else '0'


STANDING_HEADING = 'Session'  # the Standings' column of the place in the session if the event ended now


def standing_text(place, change):
    """'P3', or with the places won or lost 'P3 +2' (core.session.session_places)."""
    return f'P{place} {change:+d}' if change else f'P{place}'


# The Standings' Points as a driver's points come in (asked for by the user on 2026-12-12: a transition): the session
# total counts up from before to after in POINTS_COUNT, this event's points in green fading to the row's colour by
# POINTS_SECONDS.
POINTS_COUNT = 1.0
POINTS_SECONDS = 3.0
# The green fades in steps: each shade is a picture of its text to make and keep, and in an arena event points come in all
# the time (2026-12-23: the Arena standings took 15 ms of a frame).
GLOW_STEPS = 8


class PointsChanges:
    """When each driver's Points text last changed, from the Standings at each read (update)."""

    def __init__(self):
        self.texts = {}  # name -> the Points text at the last read
        self.since = {}  # name -> monotonic time it changed

    def reset(self):
        """A new event or race: nobody's points are new."""
        self.texts, self.since = {}, {}

    def update(self, texts, now):
        """{name: began} for the drivers whose Points text {name: text} came or changed less than POINTS_SECONDS
        before monotonic time `now`. A text gone ('' or the driver left) is forgotten."""
        for name, text in texts.items():
            if text and text != self.texts.get(name, ''):
                self.since[name] = now
        self.texts = {name: text for name, text in texts.items() if text}
        self.since = {
            name: began
            for name, began in self.since.items()
            if name in self.texts and now - began < POINTS_SECONDS
        }
        return dict(self.since)


def points_shown(text, elapsed):
    """(total, gain, glow) of the Points text 'total (+gain)' (race._points_column) `elapsed` seconds after it came:
    the total counting up from total - gain to total over POINTS_COUNT (fast, then slowing), and how green this
    event's points still are, 1 to 0 over POINTS_SECONDS. The text as it is ('', glow 0) where it is not in that
    form or the transition is over."""
    total, _space, rest = text.partition(' (+')
    if not rest.endswith(')') or not total.isdigit() or not rest[:-1].isdigit() or elapsed >= POINTS_SECONDS:
        return text, '', 0.0
    whole, gain = int(total), int(rest[:-1])
    share = min(max(elapsed / POINTS_COUNT, 0.0), 1.0)
    counted = round(whole - gain + gain * (1 - (1 - share) ** 3))
    glow = math.ceil((1.0 - min(max(elapsed / POINTS_SECONDS, 0.0), 1.0)) * GLOW_STEPS) / GLOW_STEPS
    return str(counted), f' (+{gain})', glow
