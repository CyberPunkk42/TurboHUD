"""The fastest lap banner (asked for by the user on 2026-12-06, from the HUD style concepts, as in
Formula 1's TV graphics): "Fastest Lap - <name>" and the time when a driver beats the fastest lap of
the race so far. It shows BANNER_SHOWN seconds in all, fading in and out over BANNER_FADE.

It works only on the drivers' lap times the standings already read (no read of the game of its own),
and on the race clock, so a paused replay holds it where it is. The first lap anyone sets is not news
(every first lap is the fastest so far), nor is a fastest lap set before TurboHUD looked: only a lap
that beats one already known shows.

In a multi-class race each class has its own fastest lap, told with the class (the user, 2026-12-27: only the faster class's
was ever told). Two at once show one after the other."""

from dataclasses import dataclass

from turbohud.core.leader import BANNER_FADE, BANNER_SHOWN, banner_opacity

TITLE = 'Fastest Lap'


@dataclass(frozen=True)
class FastestBanner:
    """What the banner shows now: the driver's name, their lap (in the race's 0.1 ms units), and how far
    it is faded in, 0 to 1. `winner` is always False: the banner drawing (overlay.window) shares it
    with the race leader banner, which has a winner's flag."""

    name: str
    time: int
    opacity: float
    winner: bool = False
    group: str | None = None  # the class it is the fastest lap of; None in a race of one class


class FastestLaps:
    """Follows the race's fastest lap from one read to the next and says when the banner shows
    (`update`). One for each run of TurboHUD: a race clock that goes back is a new race."""

    def __init__(self, shown=BANNER_SHOWN, fade=BANNER_FADE):
        self.shown, self.fade = shown, fade
        self.reset()

    def reset(self):
        """Forget the race: the next look takes its fastest lap as known."""
        self._fastest = {}  # class (None: the whole race) -> its fastest lap known, in 0.1 ms
        self._bests = {}  # driver -> their best lap at the last look, None for no lap yet
        self._banner = None  # (class, name, time, race clock in seconds when it began)
        self._waiting = {}  # class -> (name, time): told once the banner showing is over
        self._clock = None

    def update(self, laps, clock, groups=None):
        """The FastestBanner to show now, or None. `laps`: (name, lap times in 0.1 ms) of each driver;
        `clock`: the race clock in seconds; `groups`: {name: class} in a multi-class race."""
        if self._clock is not None and clock < self._clock - 1.0:
            self.reset()  # a new race (or a replay rewound)
        self._clock = clock
        bests = {
            name: min((time for time in times if time and time > 0), default=None) for name, times in laps
        }
        fastest = {}  # class -> (time, name)
        for name, time in bests.items():
            if time is not None:
                group = (groups or {}).get(name)
                fastest[group] = min(fastest.get(group, (time, name)), (time, name))
        for group, (time, name) in fastest.items():
            known = self._fastest.get(group)
            if known is not None and time >= known:
                continue
            self._fastest[group] = time
            # Only a lap just driven: a driver whose class was read late brings an old one with them.
            if known is not None and name in self._bests and self._bests[name] != time:
                self._tell(group, name, time, clock)
        self._bests = bests
        return self._showing(clock)

    def _tell(self, group, name, time, clock):
        if self._banner is None or self._banner[0] == group:
            self._banner = (group, name, time, clock)  # a faster one of the same class takes its place
        else:
            self._waiting[group] = (name, time)

    def _showing(self, clock):
        if self._banner is not None and clock - self._banner[-1] > self.shown:
            self._banner = None
            if self._waiting:
                group = next(iter(self._waiting))
                self._banner = (group, *self._waiting.pop(group), clock)
        if self._banner is None:
            return None
        group, name, time, began = self._banner
        opacity = banner_opacity(clock - began, self.shown, self.fade)
        return None if opacity is None else FastestBanner(name, time, opacity, group=group)
