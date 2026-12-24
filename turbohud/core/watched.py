"""The watched driver's banner, the second part of the Race Director mode (asked for by the user on
2026-11-16, started on 2026-11-19): while watching, "Watching" and "P<n>  <name>" each time the
camera turns to another driver, as a TV broadcast names the car it shows.

In a replay the driver is the one TSU's replay camera follows (LapReader._followed, the snapshot's
local player); spectating, the one the spectator camera follows (LapState.followed, the Race
Director mode's third part). The camera must stay on a driver for WATCH_HOLD seconds of
race clock before the banner shows, so flicking through the drivers names only the one stopped at;
it shows BANNER_SHOWN seconds with the race leader banner's fade, and a driver the camera turns to
while one shows takes its place at once, without fading in again. The same driver is not named
again until the camera has turned away from it. A race clock that goes back (a replay rewound)
starts afresh, so the driver is named again.

**Show the watched driver at once** (an option, asked for by a player on 2026-12-06: "instantaneous,
like TSU's replay"): the banner names a driver at the first read the camera follows it, at full
strength with no fade in; it still fades out at the end.

**Keep the watched driver shown** (an option, on by default, asked for by the user on 2026-12-06: with the
Standings off, as when streaming, the name was gone after a few seconds): the banner stays for as long as
the camera follows that driver, and fades out only once it turns away (to no driver, or to another, who is
then named as above). Back on a driver before the fade ends, the banner comes back up from where it was."""

from dataclasses import dataclass

from turbohud.core.leader import BANNER_FADE, BANNER_SHOWN, banner_opacity

WATCH_HOLD = 1.0  # seconds of race clock the camera must stay on a driver before the banner names it
WATCHING = 'Watching'


@dataclass(frozen=True)
class Watched:
    """What the watched driver's banner shows now: the driver's name and how far it is faded in,
    0 to 1. `winner` is always False: the banner drawing (overlay.window) shares it with the race
    leader banner, which has a winner's flag."""

    name: str
    opacity: float
    winner: bool = False


class WatchedDriver:
    """Follows the driver the camera follows from one read to the next and says when the
    banner shows (`update`)."""

    def __init__(self, hold=WATCH_HOLD, shown=BANNER_SHOWN, fade=BANNER_FADE, at_once=False, stays=False):
        self.hold, self.shown, self.fade = hold, shown, fade
        self.at_once = at_once  # the option: named at once, no fade in (changed while running)
        self.stays = stays  # the option: shown while the camera follows the driver (changed while running)
        self.reset()

    def reset(self):
        """Forget the race: the next driver followed is named again."""
        self._named = None  # the driver last named
        self._candidate = None  # (name, race clock since when the camera follows it), not named yet
        self._banner = None  # (name, race clock when it began)
        self._clock = None
        self._out = None  # kept shown (stays): (race clock when it began fading out, its opacity then)

    def update(self, name, clock):
        """The Watched to show now, or None. `name`: the driver the camera follows, or None where
        none is known; `clock`: the race clock in seconds."""
        if self._clock is not None and clock < self._clock - 1.0:
            self.reset()
        self._clock = clock
        if name is None or name == self._named:
            self._candidate = None
            return self._showing(clock, name)
        if self._candidate is None or self._candidate[0] != name:
            self._candidate = (name, clock)
        if self.at_once or clock - self._candidate[1] >= self.hold:
            began = clock
            if self.at_once or self._showing(clock, name) is not None:
                began = clock - self.fade  # at full strength: at once, or in the place of one shown
            self._named, self._candidate, self._out = name, None, None
            self._banner = (name, began)
        return self._showing(clock, name)

    def _showing(self, clock, following=None):
        """The Watched to show at `clock`, the camera following `following` (a name or None)."""
        if self.stays:
            return self._kept(clock, following)
        self._out = None
        if self._banner is None:
            return None
        name, began = self._banner
        opacity = banner_opacity(clock - began, self.shown, self.fade)
        if opacity is None:
            if clock - began > self.shown:
                self._banner = None
            return None
        return Watched(name, opacity)

    def _kept(self, clock, following):
        """_showing with Keep the watched driver shown: up while the camera follows the driver named,
        fading out over `fade` seconds once it does not."""
        if self._banner is None:
            if following is None or following != self._named:
                return None
            self._banner, self._out = (following, clock), None  # back on it after the fade: in again
        name, began = self._banner
        fade = self.fade if self.fade > 0 else 1e-9
        if following == name:
            if self._out is not None:  # back on it while fading out: up again from where it got to
                now = max(0.0, self._out[1] - (clock - self._out[0]) / fade)
                began = clock - now * fade
                self._banner, self._out = (name, began), None
            return Watched(name, max(0.0, min(1.0, (clock - began) / fade)))
        if self._out is None:
            self._out = (clock, max(0.0, min(1.0, (clock - began) / fade)))
        opacity = self._out[1] - (clock - self._out[0]) / fade
        if opacity <= 0:
            self._banner = self._out = None
            return None
        return Watched(name, opacity)


STEADY = 0.2  # seconds the camera must stay on a driver before the HUD goes over to them
STEADY_MOST = 0.8  # but never longer behind the camera than this, while it is turned on and on


class SteadyWatched:
    """The driver the HUD is on while the camera is turned from car to car. TSU's keys step through the cars between, three
    in 0.15 s, and every section flashed each of them (the user, 2026-12-24, in a Soccer recording with the Auto director)."""

    def __init__(self):
        self.name = None
        self._next = self._next_since = self._left = None

    def update(self, name, now):
        """Whether the HUD goes over to another driver now (`name` then says whom); `name`: the camera's, `now`: seconds."""
        if self.name is None or name is None:  # nobody before, or nobody now: at once
            self.name, self._next, self._left = name, None, None
            return False
        if name != self._next:
            self._next, self._next_since = name, now
        steady = now - self._next_since >= STEADY
        if name == self.name:  # back on the driver shown, or only past them once more
            if steady:
                self._left = None
            return False
        if self._left is None:
            self._left = now
        if not steady and now - self._left < STEADY_MOST:
            return False
        self.name, self._next, self._left = name, None, None
        return True

    def turning(self, name):
        """Whether the camera is on `name` only in passing yet."""
        return name != self.name


def kept_while_turning(current, before, sections):
    """`current` (the sections' contents) with those of `sections` as they were `before`."""
    kept = {name: content for name, content in current.items() if name not in sections}
    kept.update((name, before[name]) for name in sections if name in before)
    return kept
