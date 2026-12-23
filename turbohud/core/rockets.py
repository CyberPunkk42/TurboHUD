"""The Rockets sections (asked for by the user on 2026-12-22, for any event with them; the four looks, each a section of its
own to combine, on 2026-12-23): when the player's car can boost or shoot next, and how many it has left. TSU keeps them in
the event's TS.Weapons, one TS.PlayerWeapons a car (read by race.LapReader._rockets; probed live on 2026-12-23): one
loading time for boosters and rockets together. Times in 0.1 ms, as the race's clock. No Qt here; turbohud.hud.rockets
draws them."""

import math
from dataclasses import dataclass

UNLIMITED = (
    15  # TSU's own mark for no limit (PlayerWeapons.UnlimitedAmount); an event's limit is 14 at the most
)
SECOND = 10_000  # the race clock's units in a second
STEP = 0.05  # the seconds left change by this much at a time: drawn no more often than an eye sees

SECTIONS = ('rocketpanel', 'rocketdial', 'rocketrack', 'rocketbar')  # the four, by their look


@dataclass(frozen=True)
class Load:
    """Of the boosters, or of the rockets to shoot."""

    left: int  # UNLIMITED: no limit
    most: int = 0  # what the event gives; 0: not known

    @property
    def unlimited(self):
        return self.left == UNLIMITED

    @property
    def slots(self):
        """How many places the rack has for them."""
        return 1 if self.unlimited else max(self.left, 0 if self.most == UNLIMITED else self.most, 1)


@dataclass(frozen=True)
class Rockets:
    """TSU's numbers of the player's car at one read."""

    boosters: Load | None  # None: the event has none
    shots: Load | None
    ready_at: int  # on the race's clock
    loading: int  # how long a load takes

    def at(self, clock):
        """The RocketsView at `clock`."""
        wait = max(self.ready_at - clock, 0) / SECOND
        return RocketsView(
            self.boosters, self.shots, round(math.ceil(wait / STEP) * STEP, 2), self.loading / SECOND
        )


@dataclass(frozen=True)
class RocketsView:
    boosters: Load | None
    shots: Load | None
    wait: float = 0.0  # seconds until the next can go
    loading: float = 4.0

    @property
    def kinds(self):
        """((Load, whether boosters), ...) of what the event has."""
        return tuple(
            (load, booster) for load, booster in ((self.boosters, True), (self.shots, False)) if load
        )

    @property
    def empty(self):
        return all(load.left <= 0 for load, _booster in self.kinds)

    @property
    def ready(self):
        return not self.empty and self.wait <= 0

    @property
    def share(self):
        """How far it is loaded, 0 to 1. Longer than one load (after a goal) it stands at 0 until the load begins."""
        if self.empty:
            return 0.0
        if self.wait <= 0:
            return 1.0
        return min(max(1 - self.wait / self.loading, 0.0), 1.0) if self.loading > 0 else 0.0

    @property
    def word(self):
        """READY, EMPTY, or the seconds left, never 0.0 while it still loads."""
        if self.empty:
            return 'EMPTY'
        return 'READY' if self.ready else f'{math.ceil(round(self.wait * 10, 3)) / 10:.1f}'


ROCKETS_SAMPLE = RocketsView(Load(3, 5), None, 1.4)
