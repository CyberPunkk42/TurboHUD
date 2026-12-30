"""TSU's camera while watching (asked for by the user on 2026-12-19): the player chooses a camera key for spectating
and one for recordings (replays), and TurboHUD presses it once as each begins. Never part of a layout: presets and
layout files do not hold it.

A Soccer match, spectated or in a recording, has a key of its own (the user, 2026-12-24: the trackside camera on Shift+5 looks only at
the car): SOCCER_CAMERA until the player chooses, TSU's camera made for Soccer, which looks between the car and the ball.

A layout can have a camera of its own too (the user, 2026-12-24; Settings.preset_cameras): while it is the one in use, that key is
pressed whatever is watched (watching_cameras).

TSU's cameras are on the keys 0 to 9, alone or with Shift (CAMERA_KEYS). Until the player chooses, both are
DEFAULT_CAMERA (the user, 2026-12-19; the auto director's camera since 2026-12-07), with the director on or off; cleared
(NO_CAMERA), nothing is pressed. A camera chosen by hand afterwards is left as it is: the key is pressed again only in the next
event or replay, or once another key is chosen. TSU ends and starts a recording anew at every rewind, for about a second: one back
within REWIND_GAP is still the same (the user, 2026-12-27: camera 3 went back to Shift+5 at each rewind).

It presses only where it is safe, as the auto director does: spectating or in a replay (never while driving, nor
while the replay stands paused), TSU in front, its own HUD and its replay control bar not showing (they take keys).
A player may have the cameras on other keys in TSU (the user, 2026-12-20): `find_key` (core.tsu_keys.PlayerKeys
.camera_key) says which key to press for the one chosen, None where there is none TurboHUD can press.
Whether TSU changed its camera is not checked. No Qt here.
"""

import logging

log = logging.getLogger(__name__)

CAMERA_KEYS = tuple(f'{shift}{digit}' for shift in ('', 'shift+') for digit in range(10))
DEFAULT_CAMERA = 'shift+5'
SOCCER_CAMERA = '0'  # TSU's special preset: in Soccer its TS.SoccerCameraSettings (followBallAmount)
NO_CAMERA = 'none'  # cleared by the player: no key pressed
REWIND_GAP = 5.0  # seconds a recording may be gone and still be the same one: a rewind takes about 1 s
KEY_RETRY = 5.0  # seconds before a key that could not be sent is tried again


def key_label(key):
    """A camera key as the player reads it: 'Shift+5', or 'None' (NO_CAMERA)."""
    return key.capitalize()


def watching_cameras(settings, layout):
    """The keys for `update` (spectating, a recording, a Soccer match) with the layout number `layout` in use; none
    with Settings.camera_control off."""
    if not settings.camera_control:
        return NO_CAMERA, NO_CAMERA, NO_CAMERA
    own = settings.preset_cameras.get(layout)
    if own is not None:
        return own, own, own
    return settings.spectating_camera, settings.recording_camera, settings.soccer_camera


class WatchCamera:
    """Presses the player's camera key once as they begin to watch; `update` each frame."""

    def __init__(self, press, tsu_in_front, find_key=None):
        self.press = press  # press(key name) -> True if it went out; None where the system cannot
        self.tsu_in_front = tsu_in_front
        self.find_key = find_key or (
            lambda key: key
        )  # the camera key chosen -> the player's key in TSU for it
        self._done = None  # (in a replay, the key) pressed in this event or replay
        self._gone_at = None  # since when no race is read, after a replay: a rewind, or its end
        self._retry_at = None  # a key not sent: when to try it again
        self._waiting_for = None  # why it holds its press, as last logged

    @property
    def available(self):
        return self.press is not None and self.tsu_in_front is not None

    def update(self, state, spectating, recording, now, soccer=None):
        """`state`: the race (LapState) or None; `spectating`, `recording`: the keys chosen, or
        NO_CAMERA; `soccer`: the one for a Soccer match, None for the same as in any event; `now`: time.monotonic(). Returns the key pressed, or None."""
        if not self.available:
            return None
        if state is None and self._done is not None and self._done[0]:
            if self._gone_at is None:
                self._gone_at = now
            if now - self._gone_at < REWIND_GAP:
                return None
        elif self._gone_at is not None:
            if now - self._gone_at >= REWIND_GAP:
                self._done = None  # another recording
            self._gone_at = None
        replay = bool(getattr(state, 'replay', False))
        watching = replay or bool(getattr(state, 'spectating', False))
        key = recording if replay else spectating
        if soccer is not None and getattr(state, 'arena', '') == 'soccer':
            key = soccer
        if not watching or key == NO_CAMERA:
            self._done = self._retry_at = self._waiting_for = None  # pressed again when it next begins
            return None
        if self._done == (replay, key) or getattr(state, 'paused', False):
            return None
        why = self._held_by(state, replay)
        if why != self._waiting_for:
            self._waiting_for = why
            if why is not None:
                log.info('camera for watching: %s waits: %s', key_label(key), why)
        if why is not None or (self._retry_at is not None and now < self._retry_at):
            return None
        own = self.find_key(key)
        if own is None:
            log.info('camera for watching: %s is on no key in TSU that TurboHUD can press', key_label(key))
            self._done = (replay, key)
            return None
        if not self.press(own):
            # On the Mac, no Accessibility permission yet: again in a moment, once it may be given.
            self._retry_at = now + KEY_RETRY
            log.info('camera for watching: %s could not be pressed: again in %d s', key_label(key), KEY_RETRY)
            return None
        self._done, self._retry_at = (replay, key), None
        log.info('camera for watching: %s pressed (%s)', key_label(own), 'replay' if replay else 'spectating')
        return own

    def _held_by(self, state, replay):
        """What keeps the key from reaching TSU's camera now, or None."""
        if getattr(state, 'native_hud', None) is True:
            return "TSU's own HUD shows"
        if replay and getattr(state, 'replay_controls', None) is True:
            return "TSU's replay controls show"
        if self.tsu_in_front() is not True:
            return 'TSU is not in front'
        return None
