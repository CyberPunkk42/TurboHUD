"""What a controller should feel of the road: a fine rumble on curbs, a strong one on terrain (asked for by the
user on 2026-12-20). TSU has no rumble of its own. Only the numbers; turbohud.tsu.rumble drives the motors.

Two motors, as controllers have them: `low`, the large slow one, and `high`, the small fast one, 0 to 1 each."""

import math
import threading
import time

from turbohud.core.soccerplay import KICKOFF

CURB_LAYERS = frozenset({17, 24})  # Curb, and Plastic: the wide smooth kerbs (core.trackmap's layers)
TERRAIN_LAYERS = frozenset({18})
LEAST_SPEED = 1.5  # m_forwardSpeed, either way: slower than this is standing
FULL_SPEED = 40.0  # from here on as strong as it gets
CURB_HIGH = (0.30, 0.70)  # at the least speed with one wheel on it, at full speed with all four
TERRAIN_LOW = (0.55, 1.0)
TERRAIN_HIGH = (0.35, 0.70)
HOLD_SECONDS = 0.12  # a touch lasts at least this long: a wheel hopping over a curb stays one rumble
FRESH_SECONDS = 0.3  # no news of the wheels for this long (paused, the race over, TSU gone): nothing
STRENGTH_DEFAULT = 60  # percent
STRENGTH_LEAST = 10
STILL = (0.0, 0.0)
# A hit on another car (asked for by the user on 2026-12-21): both motors for HIT_SECONDS, from HIT_LEAST of HIT_LOW and
# HIT_HIGH for a touch to all of them for two cars closing at HIT_FULL game units a second (about 30 km/h) or more.
HIT_SECONDS = 0.2
HIT_LOW = 1.0
HIT_HIGH = 0.8
HIT_LEAST = 0.3
HIT_FULL = 8.0
APART = 0.1  # further apart than race.CONTACT_GAP by this, two cars are no longer touching: the next touch is a hit
# Soccer (asked for by the user on 2026-12-24, a player's idea): beats of (seconds from now, how long, low, high).
GOAL_BEATS = ((0.0, 0.35, 1.0, 1.0), (0.45, 0.2, 0.8, 0.6), (0.75, 0.5, 1.0, 0.9))  # your team scored
AGAINST_BEATS = ((0.0, 0.45, 0.6, 0.0),)  # the other team did: one dull thud
KICKOFF_BEATS = ((0.0, 0.25, 0.5, 0.8),)  # the cars may drive
TICK_BEATS = ((0.0, 0.08, 0.0, 0.45),)  # each of the last seconds
LAST_TICKS = 30  # seconds before the end of the match, or of its extra time
# Your touch of the ball: its velocity over the ground jumps, away from your car or to a higher speed, and your car is the
# closest one to it. By the size of the jump, in game units a second (1 is 3.6 km/h). Measured in 50 s of a match with 5
# cars on 2026-12-24 (experiments/README.md).
TOUCH_SECONDS = 0.12
TOUCH_LOW = (0.15, 0.7)  # for the least touch, for the hardest shot
TOUCH_HIGH = (0.25, 0.8)
TOUCH_LEAST = 3.0  # less is the ball rolling out; the lightest touch seen was 7
TOUCH_FULL = 50.0  # the middle one was 27, the hardest 81
TOUCH_REACH = 5.0  # from the car's middle to the ball's, at the closer of the two reads round it: 4.4 at most
TOUCH_AWAY = 0.3  # the cosine of the angle between the jump and the way from the car to the ball, at least
TOUCH_FASTER = 6.0  # or the ball is this much faster after it: no wall does that
TOUCH_APART = 2_500  # race clock units (0.25 s) between two touches felt: a ball pushed along is no buzz
BALL_LOST = 5_000  # the ball not read for this long, or the clock moved back: starts afresh


def strength_value(value):
    """The strength from the settings file, in percent; STRENGTH_DEFAULT for anything else."""
    if isinstance(value, bool) or not isinstance(value, int):
        return STRENGTH_DEFAULT
    return min(max(value, STRENGTH_LEAST), 100)


def motors(speed, layers):
    """(low, high) at full strength for a car's speed and the layers under its wheels (None: in the air);
    STILL where one of the two was not read."""
    if speed is None or layers is None or abs(speed) < LEAST_SPEED:
        return STILL
    pace = min((abs(speed) - LEAST_SPEED) / (FULL_SPEED - LEAST_SPEED), 1.0)

    def between(ends, wheels):
        return ends[0] + (ends[1] - ends[0]) * (pace + (wheels - 1) / 3) / 2 if wheels else 0.0

    curb = sum(layer in CURB_LAYERS for layer in layers)
    terrain = sum(layer in TERRAIN_LAYERS for layer in layers)
    return between(TERRAIN_LOW, terrain), max(between(TERRAIN_HIGH, terrain), between(CURB_HIGH, curb))


class Feel:
    """The motors' levels now, from the wheels fed by the reading thread; asked by the controllers' thread."""

    def __init__(self, strength=STRENGTH_DEFAULT, clock=time.monotonic):
        self.strength = strength  # percent
        self.quiet = False  # TSU is not in front: nothing
        # An arena event (Soccer, Sumo ...): no curbs or terrain felt, only in races (the user, 2026-12-24).
        self.arena = False
        self._clock = clock
        self._lock = threading.Lock()
        self._fed = None  # when the wheels were last read
        self._felt = None  # when they were last on something
        self._motors = STILL
        self._hit = STILL  # a hit's levels (hit), until _hit_until
        self._hit_until = None
        self._lost = 0  # how often the news of the wheels stopped while they were on something (take_lost)
        self._beats = ()  # (from, until, low, high) of what is felt whatever the wheels do (beat)

    def beat(self, beats):
        """Soccer's beats (seconds from now, how long, low, high), over all else and without news of the wheels. Those still
        to come of an earlier call stay."""
        with self._lock:
            now = self._clock()
            kept = tuple(beat for beat in self._beats if beat[1] > now)
            self._beats = kept + tuple(
                (now + at, now + at + long, low, high) for at, long, low, high in beats
            )

    def hit(self, share):
        """A hit on another car, `share` (0 to 1) of the strongest: both motors for HIT_SECONDS, over the road's."""
        with self._lock:
            self._hit = (HIT_LOW * share, HIT_HIGH * share)
            self._hit_until = self._clock() + HIT_SECONDS

    def feed(self, speed, layers):
        now, levels = self._clock(), STILL if self.arena else motors(speed, layers)
        with self._lock:
            self._fed = now
            if levels != STILL:
                self._motors, self._felt = levels, now
            elif self._felt is not None and now - self._felt >= HOLD_SECONDS:
                self._motors, self._felt = STILL, None

    def levels(self):
        with self._lock:
            now = self._clock()
            if self.quiet:
                return STILL
            motors = STILL
            if self._fed is not None and now - self._fed <= FRESH_SECONDS:
                motors = self._motors
                if self._hit_until is not None and now < self._hit_until:
                    motors = tuple(max(road, hit) for road, hit in zip(motors, self._hit, strict=True))
            elif self._motors != STILL:
                self._motors, self._felt = STILL, None
                self._lost += 1
            for start, until, *beat in self._beats:
                if start <= now < until:
                    motors = tuple(max(level, felt) for level, felt in zip(motors, beat, strict=True))
            return tuple(level * self.strength / 100 for level in motors)

    def take_lost(self):
        """How often the rumble of the road ended for want of news since this was last asked, for the log (a pause too)."""
        with self._lock:
            lost, self._lost = self._lost, 0
            return lost


def hit_share(closing):
    """How strong a hit is (HIT_LEAST to 1) for two cars closing at `closing` game units a second."""
    return HIT_LEAST + (1 - HIT_LEAST) * min(max(closing, 0.0) / HIT_FULL, 1.0)


class Contacts:
    """Hits on other cars, for `feel` (Feel.hit), from TSU's frames (carnames.NamesRead, where it draws the cars, 60 a
    second): fed by the reading thread after each. A hit is the moment the outline of your car (CAR_LENGTH by
    CAR_WIDTH, as the radar's) meets another's (race.radar_gap within race.CONTACT_GAP), as strong as they closed; the
    next one once they have been APART. `quiet`, set by the app: no car of your own to feel (spectating, a replay) or
    ghosts, who drive through each other."""

    def __init__(self, feel):
        self.feel = feel
        self.quiet = True
        self._at = None  # the last frame's time
        self._gaps = {}  # driver -> the gap to your car in the last frame
        self._touching = set()

    def feed(self, read):
        from turbohud.core.race import CONTACT_GAP, radar_gap

        if read is None or self.quiet:
            self._at, self._gaps, self._touching = None, {}, set()
            return
        if read.at == self._at:
            return
        own = next((car for car in read.cars if car.own), None)
        if own is None or own.forward is None:
            return
        (fx, fz), seconds = own.forward, None if self._at is None else read.at - self._at
        self._at, gaps = read.at, {}
        for car in read.cars:
            if car.own or car.forward is None:
                continue
            dx, dz = car.place[0] - own.place[0], car.place[2] - own.place[2]
            ahead, side = dx * fx + dz * fz, dx * fz - dz * fx
            angle = math.atan2(
                car.forward[0] * fz - car.forward[1] * fx, car.forward[0] * fx + car.forward[1] * fz
            )
            gap = gaps[car.name] = radar_gap(ahead, side, angle)
            if gap <= CONTACT_GAP and car.name not in self._touching:
                self._touching.add(car.name)
                before = self._gaps.get(car.name)
                closing = (before - gap) / seconds if before is not None and seconds else 0.0
                self.feel.hit(hit_share(closing))
            elif gap > CONTACT_GAP + APART:
                self._touching.discard(car.name)
        self._gaps = gaps
        self._touching &= gaps.keys()


def touch_beats(jump):
    """What a touch feels like that changed the ball's velocity by `jump` game units a second."""
    share = min(max(jump - TOUCH_LEAST, 0.0) / (TOUCH_FULL - TOUCH_LEAST), 1.0)
    low, high = (least + (most - least) * share for least, most in (TOUCH_LOW, TOUCH_HIGH))
    return ((0.0, TOUCH_SECONDS, low, high),)


class BallTouches:
    """Your own touches of the ball, from the race reads: TSU tells only the match's host who touched it. It keeps the ball
    about 12 times a second, so a read may have the same one as the last."""

    def __init__(self):
        self._clock = None  # the race clock at the last read
        self._balls = ()
        self._places = {}  # driver -> (x, z) then
        self._felt = None  # the race clock at the last touch

    def update(self, clock, balls, players):
        """How much your touch since the last read changed the ball's velocity; None without one."""
        places = {p.name: p.position for p in players if p.position is not None}
        own = next((p.name for p in players if p.local), None)
        before, balls_before, places_before = self._clock, self._balls, self._places
        if balls and balls == balls_before and 0 <= clock - before <= BALL_LOST:
            self._clock, self._places = clock, places
            return None
        self._clock, self._balls, self._places = clock, balls, places
        if before is None or not 0 < clock - before <= BALL_LOST or len(balls) != len(balls_before):
            self._felt = None
            return None
        if own not in places or own not in places_before:
            return None
        if self._felt is not None and clock - self._felt < TOUCH_APART:
            return None
        jumps = [
            self._jump(*pair, own, places, places_before) for pair in zip(balls_before, balls, strict=True)
        ]
        jump = max((jump for jump in jumps if jump is not None), default=None)
        if jump is not None:
            self._felt = clock
        return jump

    @staticmethod
    def _jump(old, new, own, places, places_before):
        dx, dz = new[3] - old[3], new[4] - old[4]
        jump = math.hypot(dx, dz)
        if jump < TOUCH_LEAST:
            return None

        def gap(name):
            """The least from a car to the ball, at the two reads round the touch."""
            now = math.dist(places[name], (new[0], new[2]))
            if name not in places_before:
                return now
            return min(now, math.dist(places_before[name], (old[0], old[2])))

        reach = gap(own)
        if reach > TOUCH_REACH or any(gap(name) < reach for name in places if name != own):
            return None
        x, z = places_before[own]
        ax, az = old[0] - x, old[2] - z
        away = (dx * ax + dz * az) / (jump * (math.hypot(ax, az) or 1.0))
        faster = math.hypot(*new[3:]) - math.hypot(*old[3:])
        # Else off a wall beside you, or slowing down just after a hit.
        return jump if away >= TOUCH_AWAY or faster >= TOUCH_FASTER else None


class SoccerFeel:
    """What a Soccer match makes the controller do, for `feel` (Feel.beat): the kickoff, a goal, your own touches of the ball and
    each of the last seconds. Fed by the reading thread after each race read, only while you play."""

    def __init__(self, feel):
        self.feel = feel
        self.touches = BallTouches()
        self._play = None  # what was called out then (soccerplay.Play)
        self._goals = None  # how many were known at the last read
        self._second = None  # the seconds left then

    def reset(self):
        if self._goals is not None:
            self.touches, self._goals, self._second = BallTouches(), None, None

    def feed(self, state):
        soccer = None if state is None or state.spectating or state.replay else state.soccer
        if soccer is None:
            self.reset()
            return
        known, self._goals = self._goals, len(soccer.goals)
        if known is not None and self._goals > known and soccer.fresh is not None:
            mine = next((team.team for team in soccer.teams if team.mine), None)
            self.feel.beat(GOAL_BEATS if soccer.fresh.team == mine else AGAINST_BEATS)
        play, self._play = self._play, soccer.play
        if (
            known is not None
            and play != soccer.play
            and soccer.play is not None
            and soccer.play.kind == KICKOFF
        ):
            self.feel.beat(KICKOFF_BEATS)
        jump = self.touches.update(state.clock, state.balls, state.players)
        if jump is not None and soccer.fresh is None:  # after a goal the ball is put back
            self.feel.beat(touch_beats(jump))
        before, self._second = self._second, None if soccer.left is None else math.ceil(soccer.left / 10_000)
        if before is not None and self._second == before - 1 and 1 <= self._second <= LAST_TICKS:
            self.feel.beat(TICK_BEATS)
