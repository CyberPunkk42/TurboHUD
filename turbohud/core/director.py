"""The auto director, the Race Director mode's fourth part (asked for by the user on 2026-12-06: an AI race
left running, watched without anyone at the helm): while spectating, TurboHUD turns TSU's camera to the
battles by pressing TSU's own keys for the next and previous car, as the spectator would.

Which car (the user, 2026-12-07): a battle shown stays, whatever other battles there are, until it is clear the
overtake will not come: its car out of the fight (Battles.fighting, looser than a battle) for BATTLE_OVER seconds.
Then the battle of the highest place, wherever it is (core.battle.Battles.held), shown from the car behind (the
one attacking); a long move is made behind the cover. With no battle, the round of the field from the top class
down: its cars in race order, then the next class's (in the Standings' order, core.classorder), SHOT_QUIET
seconds each. A shot lasts at least SHOT_MIN seconds, so the camera does not flick.

How: TSU's keys for the next and previous car are Down and Up (seen in the user's AI race and replays,
2026-12-06; asked for by the user on 2026-12-07: no more guessing, so no Right pressed first while spectating,
nothing to learn or remember between sessions). It presses Down or Up and watches the car the camera follows
(LapState.followed): changed within KEY_CHECK seconds, the keys are taken as working; not (TSU's HUD or its
replay controls may take the keys), it waits KEY_RETRY seconds and tries again, and says so in the log.
"Next" goes one place down the race order and "previous" one place up, so it presses towards the
target in the race order (the places between them); a car missing from the order (out of the race) falls
back on the order seen after its presses. One press at a time, PRESS_GAP apart, each one checked.
A car is left for another after IGNORED_MOST presses in a row that do not move the camera (an online race spectated
on 2026-12-18: 11 s on a car about to drop out). The same at the next car: the keys are not taken at all, so
it waits KEY_RETRY seconds and no car is held against.

A move past COVER_FROM cars or more is made behind a black cover TurboHUD fades in over TSU (`cover`; the
app draws it, overlay.window.CoverWindow): TSU shows every car it passes for an instant, which the user found
ugly; behind the cover the move looks like one cut, as on TV. One car on is a plain cut; if that press misses
the target (TSU's order differs from TurboHUD's for two close cars), the cover comes before the next press (the
user's AI race on build .99, 2026-12-06: nine cars flashed past on a one-car move). A miss and the try after it are
one move behind one cover; after MISSES_MOST misses in a row, or COVER_MOST seconds, the cover goes and the camera
stays on the car it is on for STAY seconds (the user, 2026-12-23: the tries after a miss were seen).

In a Soccer match (the user, 2026-12-24) it watches the car nearest to the ball, and the scorer while a goal is called out
(_follow_ball): TSU's keys go by its own ranking there (SoccerView.order), quickly and without the cover, as the play goes on.

In any other arena event the race order says nothing about TSU's: there it goes to TSU's next car every SHOT_QUIET
seconds, one plain cut each (_arena_round).

The round of the field passes by the cars shown in the last RECENT seconds: as a battle came and went, the
camera went to and fro between the same two cars every 12 s (the user's AI race, 2026-12-06).

A player may have other keys in TSU (the user, 2026-12-20): `find_pairs` (core.tsu_keys.PlayerKeys) gives the pairs
to try, read from TSU's own settings as watching begins and before each new try. One pair after another until
one turns the camera; with TSU's own keys that is Down and Up alone.

It presses only where it is safe, as the HUD hider (core.native_hud) does:
- spectating a race or watching a replay (not driving), the option on; not while the replay stands paused;
- TSU's own HUD reads as hidden (the user: the keys work only without it), or is not read;
- TSU itself is the program in front.
When the camera turns to another car without a press of its own, the player has taken the camera: the
director leaves it alone for HANDS_OFF seconds.

In a replay (asked for by the user on 2026-12-06) TSU's replay controls (pause, fast forward) take the keys
while they show (and there Right would fast-forward the replay, never pressed); once they are gone, Down and Up go
to the next and previous car as while spectating (the user's replay on build .101, 2026-12-06).

A battle shot ends (the user, 2026-12-07, after a replay that stayed two minutes on the fight for P1) once the
car is out of the fight (BATTLE_OVER, above), once the places have not swapped for NO_SWAP seconds (the user,
2026-12-11: battles lasted long; until then at most 45 s whatever), or once a driver has established the position:
the shot car's place changed and the new one held POSITION_HELD seconds. A battle whose shot ended is
not chosen again for RECENT seconds, unless it gets hot. A hot battle (cars HOT_GAP seconds apart or closer, an
overtake about to happen) elsewhere takes the camera from any other shot that lasted HOT_LEAST seconds, and is
stayed with by the same rules.

A battle is shown from its attacker (the car behind); a group of three or more from the car at its front, and
the camera goes to another car only once it has taken the group's front and held it FRONT_HOLD seconds (the user,
2026-12-06, after a three-car fight in a replay in which the camera hunted between the cars).

A pace or safety car is never shown (the replay's PACECAR 1 was taken for P1).

At the finish (the user, 2026-12-08; _finish), by the leader's seconds to the line (race.seconds_to_finish): from
FINISH_WATCH the battle shown stays while its fight lasts (NO_SWAP and a pass no end then), else the battle of
the highest place, else the leader; from FINISH_LEADER the leader, whatever else. Over the line, FINISH_HOLD seconds
on them, then a battle, wherever it is; with none, the car nearest its own finish within FINISH_NEAR, until it is in
(finished cars are out of TSU's next and previous, so the camera can only stay on one, not go to it).

A driver clicked in the Standings (chosen by the user on 2026-12-30; `watch`, `_to_asked`) is gone to in the same way, with the option
off too; then the camera is the player's for HANDS_OFF seconds, as if they had turned it themselves.

TSU's camera it begins with (the player's, else Shift+5) is pressed by core.watch_camera.

The system's Native presses the keys (`press_key`, by name) and tells whether TSU is in front; on a system
without them nothing is pressed. No Qt here.
"""

import logging
import re

from turbohud.core.classorder import class_ranks
from turbohud.core.race import UNITS_PER_SECOND, ranked, seconds_to_finish
from turbohud.core.soccer import BallFollower

log = logging.getLogger(__name__)

SHOT_MIN = 12.0  # seconds a shot lasts at least
SHOT_QUIET = 20.0  # seconds on each car in turn while there is no battle
NO_SWAP = 30.0  # seconds a battle shot lasts with no swap of places (the user, 2026-12-11)
POSITION_HELD = 5.0  # seconds a changed place must hold before the position counts as established
HOT_GAP = 0.1  # seconds apart or closer: an overtake about to happen, gone to from another shot
HOT_LEAST = 4.0  # seconds the shot on screen lasts at least before a hot battle takes the camera
BATTLE_OVER = 5.0  # seconds a battle shot's car must be out of the fight before the battle is taken as over
FRONT_HOLD = 3.0  # seconds a car must hold the front of a group before the camera goes to it
RECENT = 60.0  # seconds after a car's shot in which the round of the field passes it by
PRESS_GAP = 0.35  # seconds between two presses
BALL_PRESS_GAP = 0.1  # the same in a Soccer match
BALL_UNREACHED = 10.0  # seconds a car the camera did not get to is left out there
PRESS_WAIT = 1.0  # seconds a known key's press is waited on before it is taken as missed
IGNORED_MOST = 3  # presses in a row that do not move the camera before the car is left for another
KEY_CHECK = 1.5  # seconds for the camera to turn after a press before the key is taken as not working
ASKED_WAIT = (
    0.2  # seconds after a click on a driver before the first press: TurboHUD's own window is gone by then
)
ASKED_MOST = 10.0  # seconds in which the driver clicked is to be reached
LATE_TURN = 2.0  # seconds after a press of its own in which a turn of the camera is taken as its own
HANDS_OFF = 30.0  # seconds left alone after the player turned the camera themselves
FADE = 0.25  # seconds TurboHUD's black cover takes to fade in before the presses (and out after them)
COVER_FROM = 2  # a move of this many cars or more is made behind the cover; one car is a plain cut
COVER_MOST = 4.0  # seconds the cover stays at most, whatever happens
MISSES_MOST = 2  # cars in a row not reached before the camera stays where it is
STAY = 12.0  # seconds it stays there: no press, no cover
NOT_SHOWN = frozenset({'PC', 'SC'})  # pace and safety cars' class codes: never a shot
NOT_SHOWN_NAME = re.compile(r'^\W*(pace|safety)\s*car\b', re.IGNORECASE)  # or by name, as PACECAR 1
KEY_PAIRS = (('down', 'up'),)  # (next car, previous car): TSU's keys, spectating and in a replay
BAR_CLICK_GAP = 2.0  # seconds between clicks on TSU's replay control bar: it reads closed about a read later
REPLAY_KEY_PAIRS = KEY_PAIRS  # never Right in a replay: it fast-forwards it while TSU's replay controls show
KEY_RETRY = 5.0  # seconds before the keys are tried again where they did not turn the camera
# The finish (the user, 2026-12-08), by the leader's seconds to the line (race.seconds_to_finish): from FINISH_WATCH
# a battle shown stays while its fight lasts, else the highest battle, else the leader; from FINISH_LEADER the
# leader, whatever else; once over the line, FINISH_HOLD seconds on them, then a battle, else a car FINISH_NEAR or
# less from its own finish, the nearest, until it is in.
FINISH_WATCH = 30.0
FINISH_LEADER = 7.0
FINISH_HOLD = 1.6
FINISH_NEAR = 7.0


class AutoDirector:
    """Turns the spectator camera to the battles; `update` each frame."""

    def __init__(
        self, press, tsu_in_front, pairs=KEY_PAIRS, replay_pairs=REPLAY_KEY_PAIRS, click=None, find_pairs=None
    ):
        self.press = press  # press(key name) -> True if it went out
        self.tsu_in_front = tsu_in_front
        self.click = (
            click  # click() -> True if it went out: closes TSU's replay control bar (core.native_hud)
        )
        self._bar_clicked_at = None  # when the replay control bar was last clicked to close it
        self.spectating_pairs, self.replay_pairs = pairs, replay_pairs
        self.find_pairs = find_pairs  # () -> the pairs to try, by the player's keys in TSU; None: as given
        self._keys_read = False  # the player's keys were looked up since they began to watch
        self._pair = 0  # the pair being tried or kept
        self.keys_known = False  # a press of the pair turned the camera
        self.given_up = False  # no pair turned it: nothing more this session
        self._after = {}  # name -> the car the camera went to after it with the pair's "next" key
        self._before = {}  # with its "previous" key
        self._replay = None  # whether the keys were learned in a replay (True) or spectating (False)
        self.asked = None  # (name, when): the driver the player clicked, until reached or given up (watch)
        self._retry_at = None  # in a replay with no key found: when to try the keys again
        self._waiting_for = None  # why it holds its presses, as last logged (_waiting)
        self.reset()

    @property
    def available(self):
        return self.press is not None and self.tsu_in_front is not None

    def reset(self):
        """Forget the shot (out of the race, or the option turned off); the keys learned are kept."""
        self._target = None  # (name, why) the camera is being turned to, or is on
        self._shot_since = None  # when the camera got to the target
        self._pressed = None  # (when, the key, which way, the car followed before it)
        self._last_seen = None  # the car followed at the last update
        self._hands_off_until = None
        self._last_press_at = None
        self._presses = 0  # presses towards the target: too many and it is taken as out of reach
        self._ignored = 0  # presses in a row that did not move the camera, towards this target
        self._stuck_on = None  # the car last left for that, until the camera moves again
        self._heading = None  # 'next' or 'previous': the way chosen for the target, kept until it is reached
        self._expected = 0  # the presses by which the target should be reached on that way
        self._order = ()  # the drivers' names in race order (Battles.order), the way TSU's keys go
        self._cover_since = None  # when the cover was asked for, while a move is made behind it
        self._misses = 0  # targets in a row not reached: MISSES_MOST and the camera stays where it is
        self._stay_until = None  # until when it stays there (_stay)
        self._turned = True  # the last presses turned the camera; not: no cover until one does
        self._arena_car = self._arena_since = None  # in an arena event: the car shown and since when
        self._unreached = {}  # name -> when it was not reached: not a target again within RECENT
        self._front = None  # (name, since when) of a new car at the front of the group shown
        self._round_started = False  # the round of the field has begun (at the leader)
        self._ball = BallFollower()  # in a Soccer match: the car to watch
        self._press_gap = PRESS_GAP
        self._shown = {}  # name -> when its shot was last on screen
        self._calm_since = None  # when the battle shot's car was last seen out of the fight
        self._hot = False  # the target is a hot battle (HOT_GAP)
        self._place = (
            None  # (the shot car's place as the battle shot began, when it last changed from it, or None)
        )
        self._swap = None  # (the battle shot car's place, when it last changed, or the shot began)
        self._ended = {}  # name -> when its battle shot ended: not chosen again within RECENT unless hot

    def watch(self, name, now):
        """Turn the camera to `name`, whom the player clicked in the Standings, whatever it was at."""
        last = self._last_press_at
        self.reset()
        self._last_press_at = last  # a press of a moment ago may still turn the camera
        self.given_up, self._retry_at = False, None
        self.asked = (name, now)
        log.info('camera: to a driver clicked in the Standings')

    def _to_asked(self, followed, state, battles, now):
        """On to the driver asked for. Reached, or not within ASKED_MOST seconds: the camera stays, the player's."""
        name, since = self.asked
        self._order = tuple(battles.order) if battles is not None else ()
        aimed = self._target is not None and self._target[0] == name
        begun = self._presses > 0 or self._shot_since is not None
        lost = name not in self._order or begun and not aimed or self._presses > len(self._order) + 2
        if followed == name or lost or now - since > ASKED_MOST:
            log.info('camera: %s', 'there' if followed == name else 'the driver was not reached')
            self.reset()
            self.asked, self._hands_off_until = None, now + HANDS_OFF
            return None
        if now - since < ASKED_WAIT:
            return None
        if not aimed:
            self._set((name, 'asked for'))
        return self._turn(followed, state, now)

    @property
    def cover(self):
        """Whether TurboHUD's black cover should be over TSU now: a move past several cars is made behind
        it, so the cars in between are not seen flashing past (the user, 2026-12-06: they look ugly)."""
        return self._cover_since is not None

    def update(self, wanted, state, battles, now):
        """`wanted`: the option is on; `state`: the race (LapState) or None; `battles`: the Battles kept
        up to date, or None; `now`: time.monotonic(). Returns the key pressed, or None."""
        wanted = wanted or self.asked is not None
        key = self._update(wanted, state, battles, now)
        if self._cover_since is not None:
            followed = getattr(state, 'followed', None) if state is not None else None
            reached = self._target is not None and followed == self._target[0]
            stopped = not wanted or self.given_up or self._hands_off_until is not None
            if reached or self._shot_since is not None or stopped:
                self._cover_since = None
            elif self._target is None or now - self._cover_since > COVER_MOST:
                self._stay(now)
        return key

    def _update(self, wanted, state, battles, now):
        replay = bool(getattr(state, 'replay', False)) if state is not None else False
        watching = state is not None and (replay or getattr(state, 'spectating', False))
        if not wanted or not watching or getattr(state, 'paused', False):
            self.asked = None
            if self._target is not None:
                self.reset()
            if not watching:
                self._keys_read = False  # the player's keys are read again as they next watch
            return None
        if self._replay is not None and self._replay != replay:
            self._learn_afresh()  # from spectating to a replay or back: its keys may differ
        if not self._keys_read:
            self._keys_read = True
            self._look_up_keys()
        self._replay = replay
        if self._retry_at is not None and now >= self._retry_at:
            self._retry_at, self.given_up = None, False
            self._look_up_keys()  # the player may have changed them since
        if not self.available:
            return None
        followed = getattr(state, 'followed', None)
        if self.given_up:
            if self.asked is not None and now - self.asked[1] > ASKED_MOST:
                self._to_asked(followed, state, battles, now)
            return None
        if self._watch_presses(followed, now):
            return None
        if self.asked is not None:
            return self._to_asked(followed, state, battles, now)
        if self._hands_off_until is not None and now < self._hands_off_until:
            return None
        self._hands_off_until = None
        self._press_gap = PRESS_GAP
        if getattr(state, 'arena', '') == 'soccer' and getattr(state, 'balls', ()):
            return self._follow_ball(followed, state, now)
        if getattr(state, 'arena', '') or not getattr(state, 'on_a_track', True):
            return self._arena_round(followed, state, now)
        if self._stay_until is not None and now < self._stay_until:
            return None
        self._stay_until = None
        self._choose(followed, battles, now, state)
        return self._turn(followed, state, now)

    def _turn(self, followed, state, now):
        """The next press towards the target, or None: there already, one press still on its way, or the cover not black yet."""
        if self._target is None or followed is None or followed == self._target[0]:
            return None
        if self._pressed is not None or not self._may_press(state, now):
            return None  # one press at a time
        places = self._places(followed, self._target[0])
        far = self._presses == 0 and places is not None and places >= COVER_FROM
        unseen = far or self._presses > 0 or self._misses > 0
        if self.keys_known and self._turned and self._cover_since is None and unseen:
            # Dark first, then the presses: the cars between are not seen. A miss and the next try are one move
            # behind one cover; when that goes with no car reached, the camera stays (_stay), so no press of a long
            # move is ever seen and the screen is not kept black (the user's replay on build .101, 2026-12-06).
            self._cover_since = now
        if self._cover_since is not None and now - self._cover_since < FADE:
            return None
        expected = self._places(followed, self._target[0])
        if self._heading is not None and expected is not None and self._presses > self._expected + 2:
            self._heading = None  # far more presses than places: the way was wrong (lap 1's changing order)
        if self.keys_known and self._heading is not None:
            # On the way chosen at the first press, not back: where TSU's order and TurboHUD's differ for two
            # close cars, turning back went to and fro between them (the user's AI race, 2026-12-06).
            way = self._heading
            key = self.keys[self._pair][0 if way == 'next' else 1]
        else:
            key, way = self._way(followed, self._target[0])
        if self._heading is None:
            self._expected = self._presses + (expected if expected is not None else len(self._order))
        self._heading = way if self.keys_known else None
        return self._press(key, way, followed, now)

    def _may_press(self, state, now):
        """Whether TSU takes the keys now; its replay control bar in the way is clicked away."""
        if getattr(state, 'native_hud', None) is True:
            self._waiting("TSU's own HUD shows (the keys work only without it: Hide TSU's own HUD)")
            return False
        if self.tsu_in_front() is not True:
            self._waiting('TSU is not in front')
            return False
        self._waiting(None)
        if self._replay and getattr(state, 'replay_controls', None) is True and self.click is not None:
            # TSU's replay control bar takes the keys while it shows (the user, 2026-12-07: it stayed, and no key
            # turned the camera): a left click closes it, as the player would. Not again before it can have gone (a
            # click on a closed bar opens it).
            if self._bar_clicked_at is None or now - self._bar_clicked_at >= BAR_CLICK_GAP:
                self._bar_clicked_at = now
                if self.click():
                    log.info("auto director: TSU's replay controls clicked away")
            return False
        return True

    def _arena_round(self, followed, state, now):
        """In an arena event (sumo, tag, capture the flag ...): TSU's next car every SHOT_QUIET seconds, one press, one
        cut. The race order (by checkpoints) says nothing there about TSU's: aimed at a car, the camera ran through
        the field without end (the user's Collector replay, 2026-12-23: 16 cars a second)."""
        self._target = self._shot_since = self._cover_since = None
        if followed != self._arena_car:
            self._arena_car, self._arena_since = followed, now
        if followed is None or self._pressed is not None or now - self._arena_since < SHOT_QUIET:
            return None
        if not self._may_press(state, now):
            return None
        return self._press(self.keys[self._pair][0], 'next', followed, now)

    def _follow_ball(self, followed, state, now):
        """In a Soccer match: to the scorer while a goal is called out, else to the car nearest to the ball."""
        self._press_gap, self._cover_since = BALL_PRESS_GAP, None
        soccer = getattr(state, 'soccer', None)
        names = {player.name for player in state.players}
        order = getattr(soccer, 'order', ())
        self._order = order if names <= set(order) else ()
        late = {name for name, when in self._unreached.items() if now - when < BALL_UNREACHED}
        goal = getattr(soccer, 'fresh', None)
        if goal is not None and goal.scorer in names - late:
            name, why = goal.scorer, 'scored'
        elif self._target is not None and self._target[0] in names - late:
            name, why = self._target  # still turning to it: the cars passed are no shots
        else:
            name, why = (
                self._ball.choose(state.players, state.balls, followed, now, late),
                'nearest to the ball',
            )
        if name is None or followed is None or name == followed:
            self._target = None
            return None
        if self._pressed is not None or not self._may_press(state, now):
            return None
        if self._target is None or self._target[0] != name:
            self._set((name, why))
        if self._presses > len(names):  # once round the field and not reached
            log.info('auto director: %s not reached', name)
            self._unreached[name], self._target = now, None
            return None
        if self._heading is None:
            _key, self._heading = self._way(followed, name)  # kept until there: no to and fro
        key = self.keys[self._pair][0 if self._heading == 'next' else 1]
        return self._press(key, self._heading, followed, now)

    def _press(self, key, way, followed, now):
        """Press `key`; returns it, or None where it could not be sent."""
        if not self.press(key):
            # Not sent (on the Mac, no Accessibility permission yet): again in a moment, once it may be given.
            log.info('auto director: %s could not be pressed: again in %d s', key, KEY_RETRY)
            self.given_up, self._retry_at = True, now + KEY_RETRY
            return None
        self._pressed, self._last_press_at = (now, key, way, followed), now
        self._presses += 1
        return key

    def _watch_presses(self, followed, now):
        """Learn from the camera since the last press; True while waiting on it."""
        last, self._last_seen = self._last_seen, followed
        if self._pressed is None:
            ours = self._last_press_at is not None and now - self._last_press_at < LATE_TURN
            if last is not None and followed is not None and followed != last and not ours:
                log.info('auto director: the camera was turned by hand: left alone for %d s', HANDS_OFF)
                self._hands_off_until = now + HANDS_OFF
                self._target, self._shot_since = None, None
            return False
        at, key, way, before = self._pressed
        if followed is not None and followed != before:
            self._ignored, self._stuck_on, self._turned = 0, None, True
            (self._after if way == 'next' else self._before)[before] = followed
            if not self.keys_known:
                self.keys_known = True
                log.info('auto director: %s turns the camera to the next car', key)
            (self._before if way == 'next' else self._after).setdefault(followed, before)
            if self._target is not None and followed == self._target[0]:
                self._shot_since, self._misses = now, 0
                log.info('auto director: on %s (%s)', followed, self._target[1])
            self._pressed = None
            return now - at < self._press_gap
        if now - at < (PRESS_WAIT if self.keys_known else KEY_CHECK):
            return True
        if self.keys_known:
            self._pressed = None  # one press not taken: pressed again, IGNORED_MOST times
            self._ignored += 1
            return self._ignored >= IGNORED_MOST and self._leave_stuck(now)
        self._pressed = None
        self._pair += 1
        if self._pair >= len(self.keys):
            # TSU's own HUD or its replay controls may have taken the keys: again in a moment, never given up.
            self.given_up, self._pair = True, 0
            self._retry_at = now + KEY_RETRY
            where = 'replay camera' if self._replay else 'camera'
            log.info('auto director: %s did not turn the %s: again in %d s', self._tried(), where, KEY_RETRY)
            return True
        log.info('auto director: %s did not turn the camera; trying %s', key, self.keys[self._pair][0])
        return False

    def _leave_stuck(self, now):
        """The target's presses do not move the camera: on to another car; True if the one before it did not move it
        either, so the keys are not taken at all: wait, and hold it against neither car."""
        if self._target is None:  # in an arena event: no car aimed at
            log.info('auto director: the camera does not move: again in %d s', KEY_RETRY)
            self._ignored = 0
            self.given_up, self._retry_at = True, now + KEY_RETRY
            return True
        name, before = self._target[0], self._stuck_on
        self._target, self._shot_since, self._ignored = None, None, 0
        self._cover_since, self._turned = None, False  # nothing moves: nothing to hide
        if before is None:
            log.info('auto director: %s not reached, the camera does not move: on to another', name)
            self._unreached[name] = now
            self._stuck_on = name
            return False
        log.info('auto director: the camera does not move: again in %d s', KEY_RETRY)
        self._unreached.pop(before, None)
        self._stuck_on = None
        self.given_up, self._retry_at = True, now + KEY_RETRY
        return True

    def _stay(self, now):
        """No car reached behind the cover: the cover goes and the camera stays on the car it is on for STAY seconds."""
        log.info('auto director: no car reached: stays where it is for %d s', STAY)
        self._target = self._shot_since = self._cover_since = None
        self._misses, self._stay_until = 0, now + STAY

    def _waiting(self, why):
        """Say once in the log why the presses wait (`why`), or that they go on (None) after a wait: a camera that
        never turns otherwise left the log silent (the user's Mac replay, 2026-12-07)."""
        if why == self._waiting_for:
            return
        if why is not None:
            log.info('auto director: waiting: %s', why)
        elif self._waiting_for is not None:
            log.info('auto director: pressing again')
        self._waiting_for = why

    @property
    def keys(self):
        """The (next car, previous car) key pairs to try: in a replay never Right, which fast-forwards it."""
        return self.replay_pairs if self._replay else self.spectating_pairs

    def _look_up_keys(self):
        """Take the player's keys in TSU; changed, they are learned afresh, the shot kept."""
        pairs = self.find_pairs() if self.find_pairs is not None else None
        if pairs and (pairs != self.spectating_pairs or pairs != self.replay_pairs):
            self.spectating_pairs = self.replay_pairs = pairs
            self._pair, self.keys_known = 0, False

    def _learn_afresh(self):
        self._pair, self.keys_known, self.given_up, self._retry_at = 0, False, False, None
        self._after, self._before = {}, {}
        self.reset()

    def _tried(self):
        return ', '.join(pair[0] for pair in self.keys)

    def _choose(self, followed, battles, now, state=None):
        """Set the target: near and at the finish, as _finish says; else the battle shown while it lasts, else the
        battle of the highest place, else the next car of the round, from the top class down."""
        if self._target is not None and self._shot_since is None:
            if followed == self._target[0]:
                self._shot_since, self._misses = now, 0  # there already, or got there
            elif self._presses > max(len(battles.order) if battles is not None else 0, 1) + 2:
                log.info('auto director: %s not reached: on to another', self._target[0])
                self._unreached[self._target[0]] = now
                self._target = None
                self._misses += 1
                if self._misses >= MISSES_MOST:
                    self._stay(now)
                    return
        on_it = self._shot_since is not None
        lasted = now - self._shot_since if on_it else 0.0
        if on_it:
            self._shown[self._target[0]] = now
        if self._target is not None and not on_it and followed != self._target[0]:
            return  # still turning to it
        classes = getattr(battles, 'classes', None) or {}
        held = battles.held() if battles is not None else []
        # A car not reached lately is left out a while (the user's replay on .101: the same car tried again and again).
        late = {name for name, when in self._unreached.items() if now - when < RECENT}
        held = [
            (place, names)
            for place, names in held
            if self._shot_car(names) not in late and not self._not_shown(self._shot_car(names), classes)
        ]
        order = self._order = tuple(battles.order) if battles is not None else ()
        current_battle = self._target is not None and self._target[1].startswith('battle')
        if self._finish(state, held, battles, classes, late, on_it, current_battle, now):
            return
        if current_battle and on_it and self._group_front(held, now):
            return
        hot = self._hot_battles(held, battles)
        if on_it and not self._hot and hot and lasted >= HOT_LEAST:
            # An overtake about to happen elsewhere: there, whatever is shown (the user, 2026-12-07).
            if current_battle:
                self._ended[self._target[0]] = now
            place, names, gap = min(hot)
            self._set((self._shot_car(names), f'battle for P{place}, {gap:.2f} s apart'), hot=True)
            return
        if self._target is not None and on_it and lasted < SHOT_MIN:
            return  # the shot lasts its least
        if current_battle and on_it:
            why = self._battle_end(lasted, now)
            if why is None and self._still_fighting(held, battles, now):
                return  # stay with it until the overtake is clearly off, whatever other battles there are
            if why is not None:
                log.info('auto director: the battle of %s: %s', self._target[0], why)
            self._ended[self._target[0]] = now
        others = [
            (place, names)
            for place, names in held
            if (self._target is None or self._shot_car(names) != self._target[0])
            and now - self._ended.get(self._shot_car(names), -RECENT) >= RECENT
        ]
        if others:
            place, names = min(others)  # the highest place, wherever it is
            self._set((self._shot_car(names), f'battle for P{place}'))
            return
        if not order:
            return
        if self._target is not None and on_it and not current_battle and lasted < SHOT_QUIET:
            return
        if self._target is not None and not current_battle and not on_it:
            return
        # The round of the field from the top class down (the user, 2026-12-07), one car after another, SHOT_QUIET
        # each; from the leader of the top class as the director begins, then on from the car shown.
        line = self._top_down(order, classes, getattr(battles, 'top_down', ()))
        if not line:
            return
        index = line.index(followed) + 1 if followed in line and self._round_started else 0
        self._round_started = True
        for step in range(
            len(line)
        ):  # not one shown a moment ago: to and fro between two cars (the user's race, .99)
            name = line[(index + step) % len(line)]
            shown = self._shown.get(name)
            if (shown is None or now - shown >= RECENT) and name not in late:
                index += step
                break
        else:
            step = next((s for s in range(len(line)) if line[(index + s) % len(line)] not in late), None)
            if step is None:
                return  # no car the camera gets to: it stays where it is
            index += step
        name = line[index % len(line)]
        group = classes.get(name)
        self._set((name, f'P{order.index(name) + 1}, {group + ", " if group else ""}no battle'))

    def _finish(self, state, held, battles, classes, late, on_it, current_battle, now):
        """Near and at the finish (FINISH_WATCH and the rest): set or keep the target and return True, or False to
        leave it to the usual rules. The leader is the first car in race order that is not a pace or safety car."""
        if state is None or getattr(state, 'hotlapping', False) or not getattr(state, 'on_a_track', True):
            return False
        players = getattr(state, 'players', None)
        if not players:
            return False
        racing = [
            p
            for p in ranked(players, False, getattr(state, 'gates', ()))
            if not self._not_shown(p.name, classes)
        ]
        if not racing:
            return False
        leader = racing[0]
        if not leader.finished:
            left = seconds_to_finish(state, leader)
            if left is None or left > FINISH_WATCH:
                return False
            if left <= FINISH_LEADER:
                self._to(leader.name, f'the finish: P1, {left:.0f} s to go')
                return True
            if current_battle and (not on_it or self._still_fighting(held, battles, now)):
                return True  # the battle shown stays while its fight lasts, its longest and a pass no end now
            if held:
                place, names = min(held)  # the highest place, wherever it is
                self._to(
                    self._shot_car(names), f'battle for P{place}, the leader {left:.0f} s from the finish'
                )
                return True
            self._to(leader.name, f'the finish: P1, {left:.0f} s to go, no battle')
            return True
        since = (state.clock - leader.finish_time) / UNITS_PER_SECOND
        if since < 0:
            return False  # a replay rewound past the finish: read afresh
        if since < FINISH_HOLD:
            return True  # a moment on the winner over the line (the camera stays where it is)
        if current_battle:
            return False  # its fight as usual
        target = self._target[0] if self._target is not None else None
        if self._target is not None and self._target[1].startswith('the finish: ') and target in self._order:
            return (
                True  # a car about to finish, until it is in (then out of the order: TSU's keys pass it by)
            )
        battles_now = [
            (place, names)
            for place, names in held
            if now - self._ended.get(self._shot_car(names), -RECENT) >= RECENT
        ]
        if battles_now:
            place, names = min(battles_now)
            self._to(self._shot_car(names), f'battle for P{place}, after the finish')
            return True
        coming = []
        for player in racing:
            if player.finished or player.name not in self._order or player.name in late:
                continue
            left = seconds_to_finish(state, player)
            if left is not None and left <= FINISH_NEAR:
                coming.append((left, player.name))
        if coming:
            left, name = min(coming)
            self._to(name, f'the finish: {left:.0f} s to go, no battle')
            return True
        return False

    def _to(self, name, why):
        """The target `name`, unless it already is (a shot is not begun again every frame)."""
        if self._target is None or self._target[0] != name:
            self._set((name, why))

    def _hot_battles(self, held, battles):
        """[(place, names, gap)] of the held battles whose cars are HOT_GAP seconds apart or closer, not the one shown."""
        tightest = getattr(battles, 'tightest', None)
        if tightest is None:
            return []
        found = []
        for place, names in held:
            gap = tightest(names)
            if (
                gap is not None
                and gap <= HOT_GAP
                and (self._target is None or self._shot_car(names) != self._target[0])
            ):
                found.append((place, names, gap))
        return found

    def _battle_end(self, lasted, now):
        """Why the battle shot ends now apart from its fight (NO_SWAP, a position established), or None."""
        name = self._target[0]
        place = self._order.index(name) if name in self._order else None
        if self._swap is None:
            self._swap = (place, now - lasted)
        elif place is not None and place != self._swap[0]:
            self._swap = (place, now)  # a swap of places, either way: NO_SWAP from it
        if now - self._swap[1] >= NO_SWAP:
            return f'no swap of places in {NO_SWAP:.0f} s'
        if self._place is None:
            self._place = (place, None)
            return None
        began, moved = self._place
        if place == began or place is None:
            self._place = (began, None)  # a pass undone, or not known: no change
            return None
        if moved is None:
            self._place = (began, now)
            return None
        if now - moved >= POSITION_HELD:
            return f'P{place + 1} established'
        return None

    def _still_fighting(self, held, battles, now):
        """Whether the battle shot's car is still in its fight, or out of it for less than BATTLE_OVER seconds: a
        gap that opens for a moment is no end of the battle. Still in it: within Battles.fight_gap (0.5 s) of the car
        ahead or behind (the user, 2026-12-07: the gap has opened past 0.6 s, not 1 s); without that, while a battle."""
        name = self._target[0]
        fighting = getattr(battles, 'fighting', None)
        if fighting(name) if fighting is not None else any(name in names for _place, names in held):
            self._calm_since = None
            return True
        if self._calm_since is None:
            self._calm_since = now
        if now - self._calm_since < BATTLE_OVER:
            return True
        log.info('auto director: the battle of %s is over', name)
        return False

    def _top_down(self, order, classes, by_speed=()):
        """The cars of the round: the top class's in race order, then the next class's, and so on (as the Standings: `by_speed`,
        else the class list's order, Prototype before GT); one class, the race order. Never a pace or safety car."""
        rank = class_ranks(by_speed)
        seen = []
        for name in order:
            group = classes.get(name)
            if group not in seen:
                seen.append(group)

        def key(name):
            group = classes.get(name)
            return (rank.get(group, len(rank)), seen.index(group), order.index(name))

        return sorted((n for n in order if not self._not_shown(n, classes)), key=key)

    @staticmethod
    def _shot_car(names):
        """The car a battle is shown from: a pair's attacker (the car behind), a group's front car."""
        if len(names) > 2:
            return names[0]
        return names[1] if len(names) > 1 else names[0]

    def _group_front(self, held, now):
        """While a group is shown: once another car has held its front FRONT_HOLD seconds, the camera goes to
        it (True); a pass that is undone at once moves nothing."""
        group = next((names for _place, names in held if len(names) > 2 and self._target[0] in names), None)
        if group is None or group[0] == self._target[0]:
            self._front = None
            return False
        if self._front is None or self._front[0] != group[0]:
            self._front = (group[0], now)
            return False
        if now - self._front[1] < FRONT_HOLD:
            return False
        place = next(place for place, names in held if names is group)
        self._front = None
        self._set((group[0], f'battle for P{place}, the front of the group'))
        return True

    @staticmethod
    def _not_shown(name, classes):
        return classes.get(name) in NOT_SHOWN or bool(NOT_SHOWN_NAME.match(name or ''))

    def _places(self, followed, target):
        """How many presses apart two cars are in the race order, the shorter way round; None if not known."""
        order = self._order
        if followed not in order or target not in order:
            return None
        down = (order.index(target) - order.index(followed)) % len(order)
        return min(down, len(order) - down)

    def _set(self, target, hot=False):
        self._target, self._shot_since, self._presses, self._ignored = target, None, 0, 0
        self._heading, self._calm_since = None, None
        self._hot, self._place, self._swap = hot, None, None
        log.info('auto director: to %s (%s)', target[0], target[1])

    def _way(self, followed, target):
        """(key, 'next' or 'previous'): towards the target in the race order, which TSU's keys follow (seen
        in the user's AI race on 2026-12-06: Down went P1, P2, P3 ... and wrapped round to P1), so the number
        of presses is the places between the two cars; where the race order lacks one of them, the shorter
        way round as far as the presses have shown it."""
        nxt, prev = self.keys[self._pair]
        order = self._order
        if followed in order and target in order:
            down = (order.index(target) - order.index(followed)) % len(order)
            return (nxt, 'next') if down <= len(order) - down else (prev, 'previous')  # round the end too
        ahead = self._steps(self._after, followed, target)
        back = self._steps(self._before, followed, target)
        if back is not None and (ahead is None or back < ahead):
            return prev, 'previous'
        return nxt, 'next'

    @staticmethod
    def _steps(links, start, target):
        name, steps = start, 0
        while name in links and steps < 40:
            name, steps = links[name], steps + 1
            if name == target:
                return steps
        return None
