"""Whether the HUD shows: hidden while another program than TSU is in front (asked for by the user on
2026-12-06: after Alt+Tab, the sections stayed on top of the browser or Discord).

The system's Native says what is in front (`game_in_front`): True for TSU or one of TurboHUD's own
windows (its settings, say), False for any other program, None where it cannot tell at that moment (no
window has the focus while Alt+Tab switches): then the HUD stays as it is. A system that cannot tell at
all has no `game_in_front`, and the HUD never hides there. Move mode never hides it.
"""

FRONT_EVERY = 0.25  # seconds between questions to the system: an Alt+Tab shows within a quarter second
BACK_EVERY = (
    0.04  # while the HUD is hidden, so each frame: back in TSU it is there at once (the user, 2026-12-24)
)
FOLDER_WAIT = 10.0  # seconds a folder opened from move mode may take to come in front (SteppedBack)
GAME_NAMES = frozenset({'tsu.exe', 'tsu.x64'})  # TSU's program: Windows and CrossOver, Linux


def is_game(name):
    """Whether a program's name or path ('C:\\...\\TSU.exe', 'TSU.x64') is TSU's."""
    if not name:
        return False
    return name.replace('\\', '/').rsplit('/', 1)[-1].strip().lower() in GAME_NAMES


def runs_game(args):
    """Whether a process's command line ('ps -o args=') runs TSU: in CrossOver, Wine runs TSU.exe as a
    Mac process of its own, its Windows path (spaces and all) in the arguments."""
    return any(is_game(part) for part in args.split()) or is_game(args)


class FrontWatch:
    """Whether the HUD is veiled (draws nothing) now; asked each frame, it asks the system at most
    every FRONT_EVERY seconds, BACK_EVERY while veiled."""

    def __init__(self, ask):
        self.ask = ask  # the Native's game_in_front, or None where the system cannot tell
        self.veiled = False
        self._asked = None  # when the system was last asked (time.monotonic)

    def update(self, wanted, locked, now):
        """Whether the veil changed. `wanted`: the option is on; `locked`: not in move mode."""
        veiled = self.veiled
        if not wanted or not locked or self.ask is None:
            veiled = False
            self._asked = None  # asked at once when it counts again
        elif self._asked is None or now - self._asked >= (BACK_EVERY if self.veiled else FRONT_EVERY):
            self._asked = now
            answer = self.ask()
            if answer is not None:
                veiled = not answer
        if veiled == self.veiled:
            return False
        self.veiled = veiled
        return True


class SteppedBack:
    """Move mode's windows behind a folder just opened from it: update() says once when to put them on top again: as TurboHUD or TSU
    is in front after the folder was, or where the folder never came."""

    def __init__(self, ask, now):
        self.ask = ask  # the Native's game_in_front
        self._until = now + FOLDER_WAIT
        self._asked = None
        self._folder_seen = False

    def update(self, now):
        if self._asked is not None and now - self._asked < FRONT_EVERY:
            return False
        self._asked = now
        answer = self.ask()
        if answer is False:
            self._folder_seen = True
        return answer is True and (self._folder_seen or now >= self._until)


def front_is_tsu(pid, own_pid, runs):
    """The Mac (overlay.macos.tsu_in_front): whether the app in front, process `pid`, is TSU itself: not TurboHUD (`own_pid`), and `runs(pid)`
    (whether it runs TSU.exe) says so; None where that cannot be told."""
    if pid <= 0:
        return None
    if pid == own_pid:
        return False
    return runs(pid)


def to_lift(order, sections, tops):
    """Which of `tops` (the menu, then the section's bar) to bring forward, in this order, so that they are in front of all the
    `sections`, the last one foremost; () where they are. `order`: the windows, the foremost first."""
    seen = [window for window in order if window in sections or window in tops]
    return () if seen[: len(tops)] == list(reversed(tops)) else tuple(tops)
