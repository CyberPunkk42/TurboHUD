"""What a controller should feel of the road: a fine rumble on curbs, a strong one on terrain (asked for by the
user on 2026-12-20). TSU has no rumble of its own. Only the numbers; turbohud.tsu.rumble drives the motors.

Two motors, as controllers have them: `low`, the large slow one, and `high`, the small fast one, 0 to 1 each."""

import math
import threading
import time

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
        self._clock = clock
        self._lock = threading.Lock()
        self._fed = None  # when the wheels were last read
        self._felt = None  # when they were last on something
        self._motors = STILL
        self._hit = STILL  # a hit's levels (hit), until _hit_until
        self._hit_until = None

    def hit(self, share):
        """A hit on another car, `share` (0 to 1) of the strongest: both motors for HIT_SECONDS, over the road's."""
        with self._lock:
            self._hit = (HIT_LOW * share, HIT_HIGH * share)
            self._hit_until = self._clock() + HIT_SECONDS

    def feed(self, speed, layers):
        now, levels = self._clock(), motors(speed, layers)
        with self._lock:
            self._fed = now
            if levels != STILL:
                self._motors, self._felt = levels, now
            elif self._felt is not None and now - self._felt >= HOLD_SECONDS:
                self._motors, self._felt = STILL, None

    def levels(self):
        with self._lock:
            now = self._clock()
            if self.quiet or self._fed is None or now - self._fed > FRESH_SECONDS:
                return STILL
            motors = self._motors
            if self._hit_until is not None and now < self._hit_until:
                motors = tuple(max(road, hit) for road, hit in zip(motors, self._hit, strict=True))
            return tuple(level * self.strength / 100 for level in motors)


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
