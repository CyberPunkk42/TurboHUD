"""Short hints over the game: a line that shows for a few seconds at the one moment it helps, then goes.

- 'tsu_hud': TSU's own HUD was just brought up during an event: Space hides it again. A player had looked for it in
  TSU's main menu (told by the user on 2026-12-15).
- 'director': the player began to watch a race with the auto director off: the key that switches it on (asked for by
  the user on 2026-12-15).

So that they never sit in the way (the user: "could be annoying"), each shows at most once while TurboHUD runs, one at
a time, and no more at all once the player has done what it says: hidden TSU's HUD themselves, or had the auto
director on (`known`, kept in the settings). No Qt here.

The same line says a layout's name as it loads during an event (LayoutName, asked for by the user on 2026-12-23).
"""

import logging

log = logging.getLogger(__name__)

SHOW_SECONDS = 6.0  # how long a hint shows, its fading included
FADE_SECONDS = 0.4
SETTLE_SECONDS = 3.0  # TSU's HUD hidden, or a race watched, for this long before its hint may come
OWN_PRESS_SECONDS = 5.0  # TSU's HUD hidden this soon after TurboHUD pressed Space: not the player's doing
HINTS = ('tsu_hud', 'director')
LAYOUT_SECONDS = 2.5  # how long a layout's name shows once it is loaded, its fading included


class Hints:
    """Which hint shows now; `update` each frame."""

    def __init__(self, known=()):
        self.known = set(known)
        self.name = None  # the hint showing
        self._since = 0.0  # since when
        self._told = set()  # shown while TurboHUD runs
        self._hud = None  # TSU's HUD as last read in this event
        self._hidden_since = None
        self._watching_since = None

    def forget(self):
        """The option ticked again: every hint as if new."""
        self.known, self._told = set(), set()

    def update(self, state, grid, now, clear=True, director=None, own_press=None):
        """`state`: the race (LapState) or None; `grid`: on the grid or racing (race.on_grid); `clear`: a hint may
        show (the option on, the HUD locked, TSU in front); `director`: whether the auto director is on, None where
        there is none; `own_press`: when TurboHUD last pressed Space itself. True when `known` grew."""
        before = len(self.known)
        if director:
            self._learned('director')
        if self.name is not None and (not clear or now - self._since >= SHOW_SECONDS):
            self.name = None
        if state is None or not grid:
            self._hud = self._hidden_since = self._watching_since = None
            self.name = None
            return len(self.known) > before
        self._tsu_hud(state.native_hud, now, clear, own_press)
        # The auto director follows battles: of no use in qualifying or an arena.
        if not (state.replay or state.spectating) or state.hotlapping or not state.on_a_track:
            self._watching_since = None
        elif self._watching_since is None:
            self._watching_since = now
        elif director is False and now - self._watching_since >= SETTLE_SECONDS:
            self._show('director', now, clear)
        return len(self.known) > before

    def _tsu_hud(self, shown, now, clear, own_press):
        if shown is None:
            return  # not read this time
        was, self._hud = self._hud, shown
        if not shown:
            if self._hidden_since is None:
                self._hidden_since = now
            if was and not (own_press is not None and now - own_press < OWN_PRESS_SECONDS):
                self._learned('tsu_hud')
            return
        hidden_since, self._hidden_since = self._hidden_since, None
        if was is False and now - hidden_since >= SETTLE_SECONDS:
            self._show('tsu_hud', now, clear)

    def _show(self, name, now, clear):
        if not clear or self.name is not None or name in self._told or name in self.known:
            return
        self.name, self._since = name, now
        self._told.add(name)
        log.info('hint shown: %s', name)

    def _learned(self, name):
        if self.name == name:
            self.name = None
        if name not in self.known:
            self.known.add(name)
            log.info('hint no longer needed: %s', name)

    def level(self, now):
        """How much of the hint shows: 0 to 1, faded in and out."""
        if self.name is None:
            return 0.0
        shown = now - self._since
        return max(min(shown / FADE_SECONDS, (SHOW_SECONDS - shown) / FADE_SECONDS, 1.0), 0.0)


class LayoutName:
    """The layout just loaded, said for LAYOUT_SECONDS. Stepping on while it shows changes the text without a fade."""

    def __init__(self):
        self.text = ''
        self._began = self._until = 0.0

    def loaded(self, number, name, now):
        """Layout `number` was loaded; `name` the player's name for it, '' for none."""
        if self.level(now) <= 0.0:
            self._began = now
        self.text = f'Layout {number}: {name}' if name else f'Layout {number}'
        self._until = now + LAYOUT_SECONDS

    def say(self, text, now, seconds):
        """Another text of TurboHUD's own, for `seconds`."""
        self.text, self._began, self._until = text, now, now + seconds

    def clear(self):
        self.text = ''

    def level(self, now):
        """How much of it shows: 0 to 1, faded in and out."""
        if not self.text:
            return 0.0
        return max(min((now - self._began) / FADE_SECONDS, (self._until - now) / FADE_SECONDS, 1.0), 0.0)
