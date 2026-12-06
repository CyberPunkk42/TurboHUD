"""The fastest lap banner (asked for by the user on 2026-12-06, from the HUD style concepts, as in
Formula 1's TV graphics): "Fastest Lap - <name>" and the time when a driver beats the fastest lap of
the race so far. It shows BANNER_SHOWN seconds in all, fading in and out over BANNER_FADE.

It works only on the drivers' lap times the standings already read (no read of the game of its own),
and on the race clock, so a paused replay holds it where it is. The first lap anyone sets is not news
(every first lap is the fastest so far), nor is a fastest lap set before TurboHUD looked: only a lap
that beats one already known shows."""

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


class FastestLaps:
    """Follows the race's fastest lap from one read to the next and says when the banner shows
    (`update`). One for each run of TurboHUD: a race clock that goes back is a new race."""

    def __init__(self, shown=BANNER_SHOWN, fade=BANNER_FADE):
        self.shown, self.fade = shown, fade
        self.reset()

    def reset(self):
        """Forget the race: the next look takes its fastest lap as known."""
        self._fastest = None  # the fastest lap known, in 0.1 ms
        self._looked = False  # whether the race was looked at yet
        self._banner = None  # (name, time, race clock in seconds when it began)
        self._clock = None

    def update(self, laps, clock):
        """The FastestBanner to show now, or None. `laps`: (name, lap times in 0.1 ms) of each driver;
        `clock`: the race clock in seconds."""
        if self._clock is not None and clock < self._clock - 1.0:
            self.reset()  # a new race (or a replay rewound)
        self._clock = clock
        best = min(
            ((time, name) for name, times in laps for time in times if time and time > 0),
            default=None,
        )
        if best is not None:
            time, name = best
            if self._looked and self._fastest is not None and time < self._fastest:
                self._banner = (name, time, clock)
            if self._fastest is None or time < self._fastest:
                self._fastest = time
        self._looked = True
        return self._showing(clock)

    def _showing(self, clock):
        if self._banner is None:
            return None
        name, time, began = self._banner
        opacity = banner_opacity(clock - began, self.shown, self.fade)
        if opacity is None:
            if clock - began > self.shown:
                self._banner = None  # over: nothing kept that would draw
            return None
        return FastestBanner(name, time, opacity)
