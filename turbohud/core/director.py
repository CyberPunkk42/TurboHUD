"""The auto director, the Race Director mode's fourth part (asked for by the user on 2026-12-06: an AI race
left running, watched without anyone at the helm): while spectating, TurboHUD turns TSU's camera to the
battles by pressing TSU's own keys for the next and previous car, as the spectator would.

Which car: of the battles that have lasted a moment (core.battle.Battles.held), the one nearest the car on
screen, shown from the car behind (the one attacking); with none, the next car down the order, SHOT_QUIET
seconds each. Near, so the camera passes few cars on its way: TSU has only next and previous car, and the
cars flashing past looked ugly to the user (their AI race, 2026-12-06).
A shot lasts at least SHOT_MIN seconds, so the camera does not flick. A battle shot stays while its car is
still in a battle, up to SHOT_BATTLE seconds (in the user's AI race it hopped between battles every 12 s as
they came and went); then, or once that fight is over, the nearest battle takes over.

How: TSU's keys for the next car are not known for certain (the user believed the arrow keys, left and
right or up and down; in their AI race on 2026-12-06 it was Down, and it goes one place down the race
order), so the director learns them. It presses a pair's "next" key and watches the car the
camera follows (LapState.followed): changed within KEY_CHECK seconds, the pair works and is kept for the
session; not, it tries the next pair; with none working it gives up for the session and says so in the
log. "Next" goes one place down the race order and "previous" one place up, so it presses towards the
target in the race order (the places between them); a car missing from the order (out of the race) falls
back on the order seen after its presses. One press at a time, PRESS_GAP apart, each one checked.

A move past COVER_FROM cars or more is made behind a black cover TurboHUD fades in over TSU (`cover`; the
app draws it, overlay.window.CoverWindow): TSU shows every car it passes for an instant, which the user found
ugly; behind the cover the move looks like one cut, as on TV. One car on is a plain cut; if that press misses
the target (TSU's order differs from TurboHUD's for two close cars), the cover comes before the next press (the
user's AI race on build .99, 2026-12-06: nine cars flashed past on a one-car move).

A battle shot stays while its car is still close to another (Battles.fighting, looser than a battle), and the
round of the field passes by the cars shown in the last RECENT seconds: as a battle came and went, the camera
went to and fro between the same two cars every 12 s (the same race).

It presses only where it is safe, as the HUD hider (core.native_hud) does:
- spectating a race or watching a replay (not driving), the option on; not while the replay stands paused;
- TSU's own HUD reads as hidden (the user: the keys work only without it), or is not read;
- TSU itself is the program in front.
When the camera turns to another car without a press of its own, the player has taken the camera: the
director leaves it alone for HANDS_OFF seconds.

In a replay (asked for by the user on 2026-12-06) the keys are learned afresh, as they may differ, and TSU's
replay controls (pause, fast forward) take the keys while they show: so where no key turned the camera in a
replay, the director tries again every REPLAY_RETRY seconds instead of giving up. There only Down and Up are
pressed (REPLAY_KEY_PAIRS): while the controls show, Right fast-forwards the replay; once they are gone, Down and
Up go to the next and previous car as while spectating (the user's replay on build .101, 2026-12-06).

A battle is shown from its attacker (the car behind); a group of three or more from the car at its front, and
the camera goes to another car only once it has taken the group's front and held it FRONT_HOLD seconds (the user,
2026-12-06, after a three-car fight in a replay in which the camera hunted between the cars).

In a multi-class race (Battles.classes, the Standings' classes) the classes take turns (the user's choice on
2026-12-06, after a replay in which the camera stayed with the GT battles and never reached the LMP cars): at
each new shot the next class's best battle (its highest place), else that class's leader; a long move is made
behind the cover. A pace or safety car is never shown (the replay's PACECAR 1 was taken for P1).

The system's Native presses the keys (`press_key`, by name) and tells whether TSU is in front; on a system
without them nothing is pressed. No Qt here.
"""

import logging
import re

from turbohud.core.class_registry import CLASS_TAGS

log = logging.getLogger(__name__)

SHOT_MIN = 12.0  # seconds a shot lasts at least
SHOT_QUIET = 20.0  # seconds on each car in turn while there is no battle
SHOT_BATTLE = 30.0  # seconds a battle shot stays while its car still fights, before another takes over
FRONT_HOLD = 3.0  # seconds a car must hold the front of a group before the camera goes to it
RECENT = 60.0  # seconds after a car's shot in which the round of the field passes it by
MAX_JUMP = 6  # places at most the camera jumps to a battle; one further away is neared a car at a time
PRESS_GAP = 0.35  # seconds between two presses
PRESS_WAIT = 1.0  # seconds a known key's press is waited on before it is taken as missed
KEY_CHECK = 1.5  # seconds for the camera to turn after a press before the key is taken as not working
LATE_TURN = 2.0  # seconds after a press of its own in which a turn of the camera is taken as its own
HANDS_OFF = 30.0  # seconds left alone after the player turned the camera themselves
FADE = 0.25  # seconds TurboHUD's black cover takes to fade in before the presses (and out after them)
COVER_FROM = 2  # a move of this many cars or more is made behind the cover; one car is a plain cut
COVER_MOST = 4.0  # seconds the cover stays at most, whatever happens
COVER_REST = 12.0  # seconds after the cover went before it may come again (never a screen black on and off)
NOT_SHOWN = frozenset({'PC', 'SC'})  # pace and safety cars' class codes: never a shot
NOT_SHOWN_NAME = re.compile(r'^\W*(pace|safety)\s*car\b', re.IGNORECASE)  # or by name, as PACECAR 1
KEY_PAIRS = (('right', 'left'), ('down', 'up'))  # (next car, previous car), tried in this order
BAR_CLICK_GAP = 2.0  # seconds between clicks on TSU's replay control bar: it reads closed about a read later
REPLAY_KEY_PAIRS = (('down', 'up'),)  # in a replay: Right fast-forwards it while TSU's replay controls show
REPLAY_RETRY = 5.0  # seconds before the keys are tried again in a replay where none turned the camera


class AutoDirector:
    """Turns the spectator camera to the battles; `update` each frame."""

    def __init__(self, press, tsu_in_front, pairs=KEY_PAIRS, replay_pairs=REPLAY_KEY_PAIRS, click=None):
        self.press = press  # press(key name) -> True if it went out
        self.tsu_in_front = tsu_in_front
        self.click = (
            click  # click() -> True if it went out: closes TSU's replay control bar (core.native_hud)
        )
        self._bar_clicked_at = None  # when the replay control bar was last clicked to close it
        self.spectating_pairs, self.replay_pairs = pairs, replay_pairs
        self._pair = 0  # the pair being tried or kept
        self.keys_known = False  # a press of the pair turned the camera
        self.given_up = False  # no pair turned it: nothing more this session
        self._after = {}  # name -> the car the camera went to after it with the pair's "next" key
        self._before = {}  # with its "previous" key
        self._replay = None  # whether the keys were learned in a replay (True) or spectating (False)
        self._retry_at = None  # in a replay with no key found: when to try the keys again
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
        self._heading = None  # 'next' or 'previous': the way chosen for the target, kept until it is reached
        self._expected = 0  # the presses by which the target should be reached on that way
        self._order = ()  # the drivers' names in race order (Battles.order), the way TSU's keys go
        self._cover_since = None  # when the cover was asked for, while a move is made behind it
        self._covered = False  # the cover was used for this target: once a move at most (COVER_MOST in all)
        self._cover_ended = None  # when the cover last went: not again within COVER_REST
        self._unreached = {}  # name -> when it was not reached: not a target again within RECENT
        self._front = None  # (name, since when) of a new car at the front of the group shown
        self._round_started = False  # the round of the field has begun (at the leader)
        self._shown = {}  # name -> when its shot was last on screen
        self._last_class = None  # in a multi-class race, the class of the last shot chosen

    @property
    def cover(self):
        """Whether TurboHUD's black cover should be over TSU now: a move past several cars is made behind
        it, so the cars in between are not seen flashing past (the user, 2026-12-06: they look ugly)."""
        return self._cover_since is not None

    def update(self, wanted, state, battles, now):
        """`wanted`: the option is on; `state`: the race (LapState) or None; `battles`: the Battles kept
        up to date, or None; `now`: time.monotonic(). Returns the key pressed, or None."""
        key = self._update(wanted, state, battles, now)
        if self._cover_since is not None:
            followed = getattr(state, 'followed', None) if state is not None else None
            done = self._target is None or self._shot_since is not None or followed == self._target[0]
            stopped = not wanted or self.given_up or self._hands_off_until is not None
            if done or stopped or now - self._cover_since > COVER_MOST:
                self._cover_since, self._cover_ended = None, now
        return key

    def _update(self, wanted, state, battles, now):
        replay = bool(getattr(state, 'replay', False)) if state is not None else False
        watching = state is not None and (replay or getattr(state, 'spectating', False))
        if not wanted or not watching or getattr(state, 'paused', False):
            if self._target is not None:
                self.reset()
            return None
        if self._replay is not None and self._replay != replay:
            self._learn_afresh()  # from spectating to a replay or back: its keys may differ
        self._replay = replay
        if self._retry_at is not None and now >= self._retry_at:
            self._retry_at, self.given_up = None, False
        if self.given_up or not self.available:
            return None
        followed = getattr(state, 'followed', None)
        if self._watch_presses(followed, now):
            return None
        if self._hands_off_until is not None and now < self._hands_off_until:
            return None
        self._hands_off_until = None
        self._choose(followed, battles, now)
        if self._target is None or followed is None or followed == self._target[0]:
            return None
        if self._pressed is not None or getattr(state, 'native_hud', None) is True:
            return None  # one press at a time; TSU's HUD in the way
        if self.tsu_in_front() is not True:
            return None
        if replay and getattr(state, 'replay_controls', None) is True and self.click is not None:
            # TSU's replay control bar takes the keys while it shows (the user, 2026-12-07: it stayed, and no key
            # turned the camera): a left click closes it, as the player would. Not again before it can have gone (a
            # click on a closed bar opens it).
            if self._bar_clicked_at is None or now - self._bar_clicked_at >= BAR_CLICK_GAP:
                self._bar_clicked_at = now
                if self.click():
                    log.info("auto director: TSU's replay controls clicked away")
            return None
        places = self._places(followed, self._target[0])
        far = self._presses == 0 and places is not None and places >= COVER_FROM
        rested = self._cover_ended is None or now - self._cover_ended >= COVER_REST
        if (
            self.keys_known
            and self._cover_since is None
            and not self._covered
            and rested
            and (far or self._presses > 0)
        ):
            # Dark first, then the presses: the cars between are not seen. Once a move: a target not reached kept
            # the screen black for 20 s and more in the user's replay on build .101 (2026-12-06).
            self._cover_since, self._covered = now, True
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
        if not self.press(key):
            log.info('auto director: %s could not be pressed: given up', key)
            self.given_up = True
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
            (self._after if way == 'next' else self._before)[before] = followed
            if not self.keys_known:
                self.keys_known = True
                log.info('auto director: %s turns the camera to the next car', key)
            (self._before if way == 'next' else self._after).setdefault(followed, before)
            if self._target is not None and followed == self._target[0]:
                self._shot_since = now
                log.info('auto director: on %s (%s)', followed, self._target[1])
            self._pressed = None
            return now - at < PRESS_GAP
        if now - at < (PRESS_WAIT if self.keys_known else KEY_CHECK):
            return True
        if self.keys_known:
            self._pressed = None  # one press not taken: pressed again
            return False
        self._pressed = None
        self._pair += 1
        if self._pair >= len(self.keys):
            self.given_up, self._pair = True, 0
            if self._replay:  # TSU's replay controls may have taken the keys: again in a moment
                self._retry_at = now + REPLAY_RETRY
                log.info(
                    'auto director: no key turned the replay camera (%s): again in %d s',
                    self._tried(),
                    REPLAY_RETRY,
                )
            else:
                log.info(
                    'auto director: no key turned the camera (%s): given up for the session', self._tried()
                )
            return True
        log.info('auto director: %s did not turn the camera; trying %s', key, self.keys[self._pair][0])
        return False

    @property
    def keys(self):
        """The (next car, previous car) key pairs to try: in a replay never Right, which fast-forwards it."""
        return self.replay_pairs if self._replay else self.spectating_pairs

    def _learn_afresh(self):
        self._pair, self.keys_known, self.given_up, self._retry_at = 0, False, False, None
        self._after, self._before = {}, {}
        self.reset()

    def _tried(self):
        return ', '.join(pair[0] for pair in self.keys)

    def _choose(self, followed, battles, now):
        """Set the target: the nearest battle, else the next car down the order."""
        if self._target is not None and self._shot_since is None:
            if followed == self._target[0]:
                self._shot_since = now  # there already, or got there
            elif self._presses > max(len(battles.order) if battles is not None else 0, 1) + 2:
                log.info('auto director: %s not reached: on to another', self._target[0])
                self._unreached[self._target[0]] = now
                self._target = None
        on_it = self._shot_since is not None
        lasted = now - self._shot_since if on_it else 0.0
        if on_it:
            self._shown[self._target[0]] = now
        if self._target is not None and not on_it and followed != self._target[0]:
            return  # still turning to it
        held = battles.held() if battles is not None else []
        # A car not reached lately is left out a while (the user's replay on .101: the same car tried again and again).
        late = {name for name, when in self._unreached.items() if now - when < RECENT}
        held = [(place, names) for place, names in held if (self._shot_car(names)) not in late]
        order = self._order = tuple(battles.order) if battles is not None else ()
        best = None
        current_battle = self._target is not None and self._target[1].startswith('battle')
        if current_battle and on_it and self._group_front(held, now):
            return
        if current_battle and on_it and lasted >= SHOT_BATTLE:
            others = [battle for battle in held if self._target[0] not in battle[1]]
            held = others or held  # long enough on that fight: another, if there is one
        toward = None  # the attacker of a battle too far to jump to: neared a car at a time
        if held:
            place, names = self._nearest(held, followed, order)
            car = self._shot_car(names)
            places = self._places(followed, car)
            if places is not None and places > MAX_JUMP:
                toward = car
            else:
                best = (car, f'battle for P{place}')
        if self._target is not None and on_it and lasted < SHOT_MIN:
            return  # the shot lasts its least
        if (
            current_battle
            and on_it
            and lasted < SHOT_BATTLE
            and (
                any(self._target[0] in names for _p, names in held)
                or getattr(battles, 'fighting', lambda _name: False)(self._target[0])
            )
        ):
            return  # its car still fights: stay with it, as a TV director does (the user's AI race, 2026-12-06)
        classes = getattr(battles, 'classes', None) or {}
        turns = self._class_turns(order, classes)
        if len(turns) >= 2:
            self._classes_in_turn(held, order, classes, turns, on_it, lasted, current_battle)
            return
        if best is not None and not self._not_shown(best[0], classes):
            if self._target is None or self._target[0] != best[0]:
                self._set(best)
            return
        if not order:
            return
        if self._target is not None and on_it and not current_battle and lasted < SHOT_QUIET:
            return
        if self._target is not None and not current_battle and not on_it:
            return
        # The next car down the order from the one shown, one press (the user: the quick jumps through the
        # cars between look ugly); from the last car, the leader.
        # The round of the field starts at the leader when the director begins (the user: from P1 to the last car,
        # 20 s each, as a TV director), then goes on from the car shown.
        index = order.index(followed) + 1 if followed in order and self._round_started else 0
        self._round_started = True
        why = 'no battle'
        if toward is not None and followed in order:  # a car nearer the battle, the shorter way round
            down = (order.index(toward) - order.index(followed)) % len(order)
            index = order.index(followed) + (1 if down <= len(order) - down else -1)
            why = f'towards the battle of {toward}'
        if toward is None:  # not one shown a moment ago: to and fro between two cars (the user's race, .99)
            for step in range(len(order)):
                name = order[(index + step) % len(order)]
                shown = self._shown.get(name)
                if (
                    (shown is None or now - shown >= RECENT)
                    and not self._not_shown(name, classes)
                    and name not in late
                ):
                    index += step
                    break
        name = order[index % len(order)]
        self._set((name, f'P{order.index(name) + 1}, {why}'))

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

    def _class_turns(self, order, classes):
        """The classes racing, in the class list's order (Prototype before GT), without pace and safety cars."""
        rank = {tag: index for index, tag in enumerate(CLASS_TAGS)}
        found = []
        for name in order:
            group = classes.get(name)
            if group is not None and group not in found and not self._not_shown(name, classes):
                found.append(group)
        return sorted(found, key=lambda group: (rank.get(group, len(rank)), found.index(group)))

    def _classes_in_turn(self, held, order, classes, turns, on_it, lasted, current_battle):
        """A multi-class race: the next class's best battle (its highest place), else its leader."""
        turn = (
            turns[(turns.index(self._last_class) + 1) % len(turns)] if self._last_class in turns else turns[0]
        )
        fights = sorted((place, names) for place, names in held if classes.get(self._shot_car(names)) == turn)
        if self._target is not None and on_it and not current_battle and lasted < SHOT_QUIET and not fights:
            return  # a class leader shown: its 20 s, unless the next class has a battle
        self._last_class = turn
        if fights:
            place, names = fights[0]
            target = (self._shot_car(names), f'battle for P{place}, {turn}')
        else:
            leader = next(
                (n for n in order if classes.get(n) == turn and not self._not_shown(n, classes)), None
            )
            if leader is None:
                return
            target = (leader, f'P{order.index(leader) + 1}, {turn} leader, no battle')
        self._set(target)

    def _places(self, followed, target):
        """How many presses apart two cars are in the race order, the shorter way round; None if not known."""
        order = self._order
        if followed not in order or target not in order:
            return None
        down = (order.index(target) - order.index(followed)) % len(order)
        return min(down, len(order) - down)

    @staticmethod
    def _nearest(held, followed, order):
        """The battle to show of those held: the one nearest the car on screen in places, the higher place on
        a tie, so the camera passes as few cars as it can on its way (the user: those quick jumps look ugly)."""
        if followed not in order:
            return held[0]
        n, here = len(order), order.index(followed)

        def distance(battle):
            place, names = battle
            car = AutoDirector._shot_car(names)
            if car not in order:
                return (n, place)
            down = (order.index(car) - here) % n
            return (min(down, n - down), place)

        return min(held, key=distance)

    def _set(self, target):
        self._target, self._shot_since, self._presses = target, None, 0
        self._heading, self._covered = None, False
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
