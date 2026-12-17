"""The lap line (backlog 21, from the Turbo concepts the user chose on 2026-12-16): the lap drawn as a straight line from
start to finish, each car a dot where it is on it. No Qt here; race.lap_line places the cars, turbohud.hud.graphs draws.
"""

import functools
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class LineCar:
    share: float  # how far round the lap it is, 0 to 1
    place: int  # its place in the race, written on it
    role: str  # 'me', 'leader', 'lapped' (a lap or more behind you) or 'other'
    in_pit: bool = False


@dataclass(frozen=True)
class LapLineView:
    cars: tuple  # LineCar, drawn in this order: the player's last, on top


def _middle(gate):
    """The middle of a checkpoint line ((x, z), (x, z)), or of the first of its pieces."""
    if not isinstance(gate[0][0], (int, float)):
        gate = gate[0]
    (x1, z1), (x2, z2) = gate
    return (x1 + x2) / 2, (z1 + z2) / 2


@functools.lru_cache(maxsize=4)
def gate_shares(gates):
    """How far round the lap each checkpoint is, 0 to 1, and 1.0 for the lap's end: by the distance from one to the next.
    Checkpoints are not evenly spread, so counting them would make a car jump ahead on one stretch and crawl on another."""
    middles = [_middle(gate) for gate in gates]
    lengths = [math.dist(here, after) for here, after in zip(middles, [*middles[1:], *middles[:1]])]
    whole = sum(lengths)
    if not whole:
        return ()
    shares, at = [], 0.0
    for length in lengths:
        shares.append(at / whole)
        at += length
    return (*shares, 1.0)


def lap_share(progress, lap, gates=()):
    """How far round the lap a car `progress` checkpoints into the race is, of `lap` a lap, 0 to 1."""
    at = progress % lap
    shares = gate_shares(tuple(gates)) if len(gates) == lap else ()
    if not shares:
        return at / lap
    index = int(at)
    return shares[index] + (at - index) * (shares[index + 1] - shares[index])


# Move mode's, to place it by.
LAP_LINE_SAMPLE = LapLineView(
    (
        LineCar(0.24, 7, 'lapped'),
        LineCar(0.51, 5, 'other'),
        LineCar(0.665, 3, 'other'),
        LineCar(0.745, 2, 'other'),
        LineCar(0.8, 1, 'leader'),
        LineCar(0.615, 4, 'me'),
    )
)
