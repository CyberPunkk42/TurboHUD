"""What the boxes of an arena event's drivers show (the King of the hill, the Sumo, the Deathmatch, the Tag): a heading with the time left, a line on
what matters now, and the drivers in TSU's order. Each event makes its own Board (core.hill, core.sumo, core.deathmatch, core.tagevent); turbohud.hud.graphs
draws it in Classic, turbohud.hud.arena in the other HUD styles. No Qt here."""

from dataclasses import dataclass

ROWS = 5  # drivers shown in a box of the usual shape, more in a taller one; one fewer with the teams' line


@dataclass(frozen=True)
class BoardRow:
    place: int
    name: str
    value: str  # at the row's end
    bright: bool = False  # in yellow, with a bar at its left in Classic
    faint: bool = False  # out of the event
    mine: bool = False
    team: int = 0  # TSU's team number, 0 for none
    health: float | None = None  # 0 to 1, a bar before the value; None: none
    share: float | None = None  # of the most, 0 to 1: Turbo's cells and Minimal's line; None: neither


@dataclass(frozen=True)
class Board:
    title: str
    clock: str  # at the heading's end; '' for none
    status: str
    rows: tuple  # BoardRow, as many as fit
    more: str = ''  # right after the status, never cut
    note: str = ''  # at the status line's end
    bright: bool = False  # the status line in yellow
    teams: tuple = ()  # ((team number, text), ...): the last row


def with_mine(drivers, rows):
    """The first `rows` drivers, the last of them the player where they stand further down."""
    first = drivers[:rows]
    mine = next((driver for driver in drivers if driver.mine), None)
    return first if mine is None or mine in first else (*first[:-1], mine)
