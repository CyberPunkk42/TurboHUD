"""What a controller should feel of the road: a fine rumble on curbs, a strong one on terrain (asked for by the
user on 2026-12-20). TSU has no rumble of its own. Only the numbers; turbohud.tsu.rumble drives the motors.

Two motors, as controllers have them: `low`, the large slow one, and `high`, the small fast one, 0 to 1 each."""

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
            if self.quiet or self._fed is None or self._clock() - self._fed > FRESH_SECONDS:
                return STILL
            return tuple(level * self.strength / 100 for level in self._motors)
