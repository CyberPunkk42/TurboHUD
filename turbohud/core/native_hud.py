"""Hide TSU's own HUD: once an event, TurboHUD presses Space, TSU's own key for hiding its HUD, as the
player would (asked for by the user on 2026-12-06: TurboHUD shows the same and more). The player shows
it again with Space; TurboHUD then leaves it for the rest of the event.

It presses only where it is safe:
- the race is on the grid or running (core.race.on_grid), or a replay plays (Space hides TSU's HUD there too,
  the user, 2026-12-06);
- TSU's HUD reads as shown (LapState.native_hud): Space toggles, so a press on a hidden HUD would show it;
- TSU itself is the program in front (the key goes to the window in front), not TurboHUD's own windows.
If TSU's HUD still shows after the press (Space bound to something else, say), TurboHUD gives up for the
session and says so in the log.

In a replay TSU's replay control bar (pause, play, fast forward) may show; it takes the keys, and a left click
anywhere closes it (the user, 2026-12-07: TSU's HUD and the bar stayed in the replays). While it reads as shown
(LapState.replay_controls) TurboHUD clicks once, as the player would (`click`), and presses Space once it is
gone, or after BAR_WAIT if it stays. A click on a closed bar would open it, so only while it reads as shown.

The system's Native presses the key (`press_space`) and tells whether TSU is in front (`tsu_in_front`);
on a system without them nothing is pressed. No Qt here.
"""

import logging

log = logging.getLogger(__name__)

PRESS_AFTER = 1.0  # seconds on the grid before the press: TSU's HUD settles as the event begins
CHECK_AFTER = 3.0  # seconds after the press for the HUD to read hidden (it is read about once a second)
BAR_WAIT = 2.0  # seconds after the click for TSU's replay control bar to read closed, before Space anyway


class NativeHudHider:
    """Presses Space once an event while TSU's own HUD shows; `update` each frame."""

    def __init__(self, press, tsu_in_front, click=None):
        self.press = press  # sends Space to the window in front; True if it went out
        self.tsu_in_front = tsu_in_front  # True only while TSU itself is in front
        self.click = click  # clicks the left mouse button in the window in front; True if it went out
        self._clicked_at = None  # when the replay control bar was clicked in this event
        self._grid_since = None  # when the event was first seen on the grid
        self._done = False  # this event needs nothing more
        self._pressed_at = None  # when Space was pressed in this event
        self.given_up = False  # a press did not hide it: none again this session

    @property
    def available(self):
        return self.press is not None and self.tsu_in_front is not None

    def update(self, wanted, state, grid, now):
        """`wanted`: the option is on; `state`: the race (LapState) or None; `grid`: on the grid or
        racing (race.on_grid); `now`: time.monotonic(). Returns True when it pressed Space."""
        if state is None or not grid:
            self._grid_since, self._done, self._pressed_at = None, False, None  # the next event afresh
            self._clicked_at = None
            return False
        if self._grid_since is None:
            self._grid_since = now
        if self._done or self.given_up or not self.available:
            return False
        shown = state.native_hud
        if self._pressed_at is not None:
            if shown is False:
                log.info("TSU's own HUD: hidden by TurboHUD (Space shows it again)")
                self._done = True
            elif now - self._pressed_at >= CHECK_AFTER and state.replay:
                # In a replay Space may have met TSU's replay controls: only this replay is left alone.
                log.info("TSU's own HUD: still shown after Space in the replay: not pressed again in it")
                self._done = True
            elif now - self._pressed_at >= CHECK_AFTER:
                log.info("TSU's own HUD: still shown after Space: not pressed again this session")
                self.given_up, self._done = True, True
            return False
        if shown is False:
            self._done = True  # hidden already (by the player, or kept from the event before)
            return False
        if not wanted or shown is not True or now - self._grid_since < PRESS_AFTER:
            return False
        if self.tsu_in_front() is not True:
            return False  # pressed once TSU is in front again
        if self._bar_in_the_way(state, now):
            return False
        if not self.press():
            log.info("TSU's own HUD: Space could not be pressed")
            self.given_up, self._done = True, True
            return False
        self._pressed_at = now
        log.info("TSU's own HUD: Space pressed to hide it")
        return True

    def _bar_in_the_way(self, state, now):
        """In a replay, whether to wait for TSU's replay control bar: clicked once while it shows, then waited on
        for BAR_WAIT; False once it is gone (or cannot be clicked, or stays), and Space may go."""
        if not getattr(state, 'replay', False) or getattr(state, 'replay_controls', None) is not True:
            return False
        if self.click is None:
            return False
        if self._clicked_at is None:
            if not self.click():
                log.info("TSU's replay controls: the click to close them could not be made")
                self._clicked_at = now - BAR_WAIT  # Space anyway
                return False
            self._clicked_at = now
            log.info("TSU's replay controls: clicked to close them, before Space")
            return True
        return now - self._clicked_at < BAR_WAIT
