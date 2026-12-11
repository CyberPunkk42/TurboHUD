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
