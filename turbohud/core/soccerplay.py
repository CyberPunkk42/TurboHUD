"""What happens in a Soccer match between the goals: the kickoff, a save and a clear, called out on the Soccer score (asked for
by the user on 2026-12-24). TSU keeps none of them. The kickoff is the moment the cars may drive, never told before it: after a
goal TSU's wait differs each time, and it punishes a car that drives off early. Saves and clears are told from the ball and the
cars, by numbers tried on a recorded match (experiments/README.md). Times in 0.1 ms, as the race's clock; places in game units."""

import math
from dataclasses import dataclass

from turbohud.core.soccer import KMH_PER_MPH, KMH_PER_UNIT

SECOND = 10_000
FRESH = 3 * SECOND  # how long one is called out
KICKOFF, SAVE, CLEAR = 'KICKOFF!', 'SAVE!', 'CLEARED!'
# The kickoff
PUT_BACK = 5 * SECOND  # after a goal the cars stand in their places again: 4.1 s in the 9 seen
WAITED = 12 * SECOND  # and the kickoff was 6.1 to 7.6 s after it
MOVING = 2.0  # units a second: a car that drives
# A touch: the ball's speed over the ground jumps with a car at it (as core.rumble's for your own)
JUMP = 5.0
REACH = 6.0  # from the car's middle to the ball's
AWAY = 0.3  # the cosine between the jump and the way from the car to the ball, at least; else it was a wall
LOST = SECOND  # the ball not read for so long: starts afresh
# A save: the ball was on its way in, and the touch of a car of that goal's team stopped that
SHOT_SPEED = 15.0
SHOT_SECONDS = 1.6  # it would have been in within this
SHOT_WIDER = 1.0  # beside the post, still counted
SHOT_HEIGHT = 7.0  # over the pitch's floor: higher it goes over the bar; the highest seen in a net was 5.3
SURE = SECOND  # and no goal in this time after it
# A clear: from near the own goal, with another team's car near it, to far away without another touch
OWN_AREA = 40.0
CLEARED = 60.0
CLEAR_SPEED = 25.0
CLEAR_SECONDS = 3 * SECOND
PRESSED = 25.0
APART = 4 * SECOND  # between two calls


@dataclass(frozen=True)
class Play:
    kind: str  # KICKOFF, SAVE or CLEAR
    team: int = 0  # whose; 0 for the kickoff
    name: str = ''
    kmh: float | None = None  # how fast the shot was that was saved

    def speed(self, mph=False):
        """'142 km/h', '' without one."""
        if self.kmh is None:
            return ''
        return f'{self.kmh / KMH_PER_MPH:.0f} mph' if mph else f'{self.kmh:.0f} km/h'


def heading_in(goal, at, way, wider=SHOT_WIDER):
    """In how many seconds the ball crosses the goal's line between its posts, as it rolls now; None: it does not."""
    (au, av), (bu, bv) = goal.ends
    long = math.hypot(bu - au, bv - av) or 1.0
    along = ((bu - au) / long, (bv - av) / long)
    middle = ((au + bu) / 2, (av + bv) / 2)
    inward = (-along[1], along[0])
    if inward[0] * middle[0] + inward[1] * middle[1] < 0:  # from the pitch's middle (0, 0) into the goal
        inward = (-inward[0], -inward[1])
    left = (middle[0] - at[0]) * inward[0] + (middle[1] - at[1]) * inward[1]
    pace = way[0] * inward[0] + way[1] * inward[1]
    if left <= 0 or pace <= 0:
        return None
    seconds = left / pace
    aside = sum((at[i] + way[i] * seconds - middle[i]) * along[i] for i in (0, 1))
    return seconds if abs(aside) <= long / 2 + wider else None


def _middle(goal):
    (au, av), (bu, bv) = goal.ends
    return (au + bu) / 2, (av + bv) / 2


class Plays:
    """Fed at each read of a match; tells the Play called out now, or None."""

    def __init__(self):
        self._match = self._clock = None
        self._told = None  # the goal (its time; 0: the start) whose kickoff was called
        self._reset()

    def _reset(self):
        self._released = self._stood = (
            None  # (the last goal, when the cars may drive); the goal after which they stood
        )
        self._shown = None  # (Play, since)
        self._dead()

    def _dead(self):
        """No ball in play."""
        self._ball = None  # (clock, the ball, name -> place) at the last read with a new ball
        self._last = None  # who touched it last: (name, team)
        self._waiting = None  # a save or a clear not sure yet: (Play, since, the goal)

    def update(self, match, clock, start, last_goal, players, balls, pitch, releases=()):
        """`start`, `last_goal`: TSU's times of the first kickoff and the last goal, 0 without. `releases`: for each car
        with boosters its next boost less the time of a load; the same moment for all once they are put back: the kickoff."""
        if match != self._match or not 0 <= clock - self._clock < 3 * SECOND:  # another, or a replay moved
            self._match, self._told = match, None
            self._reset()
        self._clock = clock
        waits = last_goal > 0 and self._told != last_goal and 0 <= clock - last_goal < WAITED
        if self._kickoff(clock, start, last_goal, waits, players, balls, releases):
            self._told = last_goal
            self._shown = (Play(KICKOFF), clock)
            self._dead()
        elif waits or clock < start:
            self._dead()
        elif pitch is not None and len(balls) == 1:
            self._watch(clock, players, balls[0], pitch)
        if self._shown is not None and clock - self._shown[1] >= FRESH:
            self._shown = None
        return self._shown[0] if self._shown is not None else None

    def _kickoff(self, clock, start, last_goal, waits, players, balls, releases):
        """Whether the cars may drive since this read. Never before: the player is not told what TSU keeps from them."""
        if not last_goal:
            return start > 0 and self._told != 0 and 0 <= clock - start < FRESH
        if not waits:
            return False
        if self._released is None or self._released[0] != last_goal:
            same = len(set(releases)) == 1 and PUT_BACK <= releases[0] - last_goal < WAITED
            self._released = (last_goal, releases[0]) if same else None
        if self._released is not None:
            return 0 <= clock - self._released[1] < FRESH  # not long after it, where TurboHUD looks only then
        # Without boosters: the first car that drives, once all of them stood in their places.
        if clock - last_goal < PUT_BACK:
            return False
        moving = any(player.velocity and math.hypot(*player.velocity) > MOVING for player in players)
        if not moving and all(math.hypot(ball[3], ball[4]) < MOVING for ball in balls):
            self._stood = last_goal
        return moving and self._stood == last_goal

    def _watch(self, clock, players, ball, pitch):
        cars = {player.name: player for player in players if player.position is not None}
        before = self._ball
        if before is not None and before[1] == ball:
            self._settle(clock, ball, pitch)
            return
        self._ball = (clock, ball, {name: car.position for name, car in cars.items()})
        if before is None or clock - before[0] > LOST:
            self._last = self._waiting = None
            return
        touched = self._touch(before, ball, cars)
        if touched is not None:
            self._touched(clock, touched, before, ball, cars, pitch)
        self._settle(clock, ball, pitch)

    @staticmethod
    def _touch(before, ball, cars):
        """The car that touched the ball between two reads, or None."""
        _clock, old, places = before
        dx, dz = ball[3] - old[3], ball[4] - old[4]
        jump = math.hypot(dx, dz)
        if jump < JUMP:
            return None

        def gap(name):
            now = math.dist(cars[name].position, (ball[0], ball[2]))
            return min(now, math.dist(places[name], (old[0], old[2]))) if name in places else now

        nearest = min(cars, key=gap, default=None)
        if nearest is None or gap(nearest) > REACH:
            return None
        x, z = places.get(nearest, cars[nearest].position)
        ax, az = old[0] - x, old[2] - z
        away = (dx * ax + dz * az) / (jump * (math.hypot(ax, az) or 1.0))
        faster = math.hypot(*ball[3:5]) - math.hypot(*old[3:5])
        return cars[nearest] if away >= AWAY or faster >= JUMP else None

    def _touched(self, clock, car, before, ball, cars, pitch):
        last, self._last = self._last, (car.name, car.team)
        if self._waiting is not None and self._waiting[0].kind == CLEAR:
            self._waiting = None  # not away yet, someone has it
        goal = next((goal for goal in pitch.goals if goal.team == car.team), None)
        if goal is None or self._waiting is not None:
            return
        old = before[1]
        at, way = pitch.place(old[0], old[2]), pitch.turn(old[3:5])
        now, on = pitch.place(ball[0], ball[2]), pitch.turn(ball[3:5])
        pace = math.hypot(*way)
        seconds = heading_in(goal, at, way)
        low = old[1] - pitch.floor <= SHOT_HEIGHT
        shot = low and last is not None and last[1] != car.team and pace >= SHOT_SPEED
        if shot and seconds is not None and seconds < SHOT_SECONDS and heading_in(goal, now, on) is None:
            self._waiting = (Play(SAVE, car.team, car.name, pace * KMH_PER_UNIT), clock, goal)
            return
        middle = _middle(goal)
        pressed = any(
            other.team != car.team and math.dist(other.position, (ball[0], ball[2])) < PRESSED
            for other in cars.values()
        )
        if math.dist(now, middle) < OWN_AREA and pressed and math.hypot(*on) >= CLEAR_SPEED:
            self._waiting = (Play(CLEAR, car.team, car.name), clock, goal)

    def _settle(self, clock, ball, pitch):
        """Whether the save or the clear waiting came to be one."""
        if self._waiting is None:
            return
        play, since, goal = self._waiting
        if play.kind == SAVE:
            sure = clock - since >= SURE
        else:
            sure = math.dist(pitch.place(ball[0], ball[2]), _middle(goal)) > CLEARED
            if not sure and clock - since > CLEAR_SECONDS:
                self._waiting = None
        if not sure:
            return
        self._waiting = None
        if self._shown is None or clock - self._shown[1] >= APART or play.kind == SAVE:
            self._shown = (play, clock)
