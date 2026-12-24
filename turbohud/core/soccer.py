"""The Soccer score section (asked for by the user on 2026-12-11 and again, with a player's ideas, on 2026-12-23): the score,
the match clock and who scored when. What TSU keeps (read by race.LapReader._soccer_view; probed live on 2026-12-11, the
fields from the game's metadata on 2026-12-23): TS.SoccerStats' times, m_maxGoals and m_lastGoalTime, each player's m_goals
and m_assists, and each team's goals, all of them (m_teamGoalsScoredTotal) and those its own drivers scored
(m_teamGoalsScoredSelf). It keeps no list of goals, so GoalList makes one as the numbers rise. Times in 0.1 ms, as the
race's clock. No Qt here; turbohud.hud.graphs draws it."""

import math
from dataclasses import dataclass, replace

from turbohud.core.teamscore import TeamLine

SECOND = 10_000  # the race clock's units in a second
FRESH = 6 * SECOND  # how long a goal is called out
SETTLE = (
    1 * SECOND
)  # how long a goal waits for its scorer: TSU's numbers may be read halfway through their change
SPEEDS_KEPT = (
    3 * SECOND
)  # how long the ball's speeds are kept: over SETTLE, as a goal can wait for its scorer
SPEED_FRESH = SECOND // 2  # a speed read longer than this before the goal says nothing about it
KMH_PER_UNIT = 3.6  # as the cars' speed (race.SPEED_TO_KMH)
KMH_PER_MPH = 1.609344
# Which car to watch (BallFollower): distances in game units (a car is some 4 long, a pitch 110 by 190), seconds of the watcher.
LOOK_AHEAD = 0.4  # where the ball and the cars will be this much later: the car about to get to it, not the one it left
CLOSER = 12.0  # how much closer to the ball another car must be
CLOSER_FOR = 0.5  # and for how long, so that a duel does not turn the camera to and fro
SHOT_LEAST = 4.0  # a car is watched at least this long
FAR = 35.0  # unless the play is this far from it
FAR_LEAST = 1.5
LONGEST = 24 * 3600 * SECOND  # a time longer than this is no limit


@dataclass(frozen=True)
class Goal:
    team: int  # TSU's number of the team it counts for
    time: int  # since the kickoff
    scorer: str = ''  # '' where not known, as for an own goal
    assist: str = ''
    own: bool = False
    kmh: float | None = None  # how fast the ball went in; None: not known
    hat_trick: bool = False  # the scorer's third in the match, or sixth ...

    def speed(self, mph=False):
        """'142 km/h', '' where not known."""
        if self.kmh is None:
            return ''
        return f'{self.kmh / KMH_PER_MPH:.0f} mph' if mph else f'{self.kmh:.0f} km/h'

    @property
    def call(self):
        """What it is called out as."""
        return 'OWN GOAL!' if self.own else 'HAT-TRICK!' if self.hat_trick else 'GOAL!'

    @property
    def minute(self):
        """As football counts: the first minute is 1'."""
        return f"{self.time // (60 * SECOND) + 1}'"

    @property
    def name(self):
        return self.scorer or ('Own goal' if self.own else 'Goal')


@dataclass(frozen=True)
class Tally:
    """TSU's numbers at one moment."""

    totals: dict  # team -> its goals
    own_drivers: dict  # team -> those its own drivers scored
    players: dict  # player index -> (name, goals, assists)
    last_goal: int  # when the last goal fell, on the race's clock


@dataclass(frozen=True)
class SoccerView:
    teams: tuple  # TeamLine, in TSU's team order; as shown, on their sides of the Pitch map (pitch.as_on_map)
    left: int | None = None  # of the match, or of its extra time; None: no limit, or not known
    extra: bool = False  # extra time runs
    target: int = 0  # the goals that win it; 0: none
    goals: tuple = ()  # Goal, the oldest first: those TurboHUD saw
    fresh: Goal | None = None  # the goal just scored, while it is called out
    scorers: tuple = ()  # (name, goals) of every player with one, by TSU's own count
    order: tuple = ()  # the players' names in TSU's ranking, the way its next and previous car keys go
    mph: bool = False  # the goals' speed in mph
    extra_fresh: bool = False  # extra time has just begun: called out, but for a goal
    play: object = None  # the kickoff, a save or a clear (core.soccerplay.Play), called out but for those two

    @property
    def calling(self):
        """Whether something is called out in the goals' place."""
        return self.fresh is not None or self.extra_fresh or self.play is not None

    def of(self, team):
        return tuple(goal for goal in self.goals if goal.team == team)


class BallSpeeds:
    """The ball's speed over the last moments, for how fast it went in: at the goal itself it is already in the net."""

    def __init__(self):
        self._seen = []  # (race clock, game units a second)

    def add(self, clock, speeds):
        """`speeds`: of each ball; with more than one it is not known which went in, so none is kept."""
        if self._seen and clock < self._seen[-1][0]:  # a replay moved back
            self._seen.clear()
        if len(speeds) == 1 and (not self._seen or clock > self._seen[-1][0]):
            self._seen = [kept for kept in self._seen if clock - kept[0] <= SPEEDS_KEPT] + [
                (clock, speeds[0])
            ]

    def kmh_at(self, clock):
        """Just before `clock`; None where not known."""
        last = next(((at, speed) for at, speed in reversed(self._seen) if at < clock), None)
        if last is None or clock - last[0] > SPEED_FRESH:
            return None
        return last[1] * KMH_PER_UNIT


class BallFollower:
    """Which car to watch in a Soccer match (the user, 2026-12-24: the camera stayed on a car far from the play): the one
    nearest to where the ball will be, and it stays there until another is clearly closer."""

    def __init__(self):
        self._shot = None  # (the car watched, since when)
        self._closer = None  # (the car closer than it, since when)

    def choose(self, players, balls, watched, now, skip=()):
        """The name of the car to watch; `watched`: the one the camera is on. None without a ball or cars."""
        gaps = {}
        for player in players:
            if player.position is None or player.name in skip:
                continue
            x, z = self._later(player.position, player.velocity)
            gaps[player.name] = min(
                (math.dist((x, z), self._later((ball[0], ball[2]), ball[3:5])) for ball in balls),
                default=math.inf,
            )
        if not balls or not gaps:
            return None
        nearest = min(gaps, key=gaps.get)
        if watched not in gaps:
            return nearest
        if self._shot is None or self._shot[0] != watched:
            self._shot, self._closer = (watched, now), None
        if gaps[watched] - gaps[nearest] < CLOSER:
            self._closer = None
            return watched
        if self._closer is None:  # since when any car is; which one can change meanwhile
            self._closer = (nearest, now)
        least = FAR_LEAST if gaps[watched] > FAR else SHOT_LEAST
        if now - self._closer[1] < CLOSER_FOR or now - self._shot[1] < least:
            return watched
        return nearest

    @staticmethod
    def _later(place, velocity):
        return tuple(at + v * LOOK_AHEAD for at, v in zip(place, velocity or (0.0, 0.0)))


class ExtraTime:
    """Whether extra time has just begun: for FRESH from the read that first has it. Not where TurboHUD first looks later, or
    a replay moved on to it."""

    def __init__(self):
        self._match = self._clock = self._since = None
        self._extra = True

    def update(self, match, clock, extra):
        steady = match == self._match and 0 <= clock - self._clock < FRESH
        if not (steady and extra):
            self._since = None
        elif not self._extra:
            self._since = clock
        self._match, self._clock, self._extra = match, clock, extra
        return self._since is not None and clock - self._since < FRESH


class GoalList:
    """The match's goals, made from TSU's numbers as they rise. One there before the first look, or among several at once (a
    replay moved on), is in the score only; a replay moved back takes the goals after that moment off again."""

    def __init__(self):
        self._match = self._seen = self._since = None
        self.goals = ()

    def update(self, match, clock, start, tally, speeds=None):
        """`speeds`: the BallSpeeds, for how fast the ball went in."""
        if match != self._match:
            self._match, self._seen, self._since, self.goals = match, tally, None, ()
            return self.goals
        seen = self._seen
        risen = {team: goals - seen.totals.get(team, 0) for team, goals in tally.totals.items()}
        if any(rise < 0 for rise in risen.values()):
            self.goals = tuple(goal for goal in self.goals if start + goal.time <= clock)
            self._take(tally)
        elif sum(risen.values()) > 1:
            self._take(tally)
        elif sum(risen.values()) == 1:
            self._scored(next(team for team, rise in risen.items() if rise), clock, start, tally, speeds)
        else:
            self._since = None
        return self.goals

    def _take(self, tally):
        self._seen, self._since = tally, None

    def _scored(self, team, clock, start, tally, speeds):
        seen = self._seen

        def risen(which):
            """(who has more of them now, how many)."""
            return next(
                (
                    (now[0], now[which])
                    for index, now in tally.players.items()
                    if now[which] > seen.players.get(index, now)[which]
                ),
                ('', 0),
            )

        (scorer, scored), timed = risen(1), tally.last_goal != seen.last_goal
        if self._since is None or clock < self._since:
            self._since = clock
        if not (scorer and timed) and clock - self._since < SETTLE:
            return
        own = not scorer and tally.own_drivers.get(team, 0) == seen.own_drivers.get(team, 0)
        when = tally.last_goal if timed else self._since
        kmh = speeds.kmh_at(when) if speeds is not None and timed else None
        hat_trick = scored > 0 and scored % 3 == 0
        self.goals += (Goal(team, max(when - start, 0), scorer, risen(2)[0], own, kmh, hat_trick),)
        self._take(tally)


def match_left(clock, start, regular, extra_time, extra):
    """Until the match ends, or its extra time once that runs (`extra`); None without a limit."""
    if not 0 < regular < LONGEST or (extra and not 0 < extra_time < LONGEST):
        return None
    length = extra_time if extra else regular
    end = start + regular + (extra_time if extra else 0)
    return min(max(end - clock, 0), length)


def fresh_goal(goals, clock, start):
    """The last goal, for FRESH after it fell."""
    return goals[-1] if goals and 0 <= clock - start - goals[-1].time < FRESH else None


SOCCER_SAMPLE = SoccerView(
    (TeamLine(1, 4, mine=True), TeamLine(2, 2)),
    left=2_720_000,
    target=5,
    goals=(
        Goal(1, 120_000, 'Turbo Tina'),  # a fourth of one team: seen in a taller box
        Goal(1, 300_000, 'Sunny Rider', 'You'),
        Goal(2, 750_000, 'Max Power'),
        Goal(2, 1_400_000, own=True),
        Goal(1, 2_100_000, 'You', 'Turbo Tina', kmh=142),
        Goal(1, 2_900_000, 'Sunny Rider'),
    ),
)
SOCCER_GOAL_SAMPLE = replace(SOCCER_SAMPLE, fresh=SOCCER_SAMPLE.goals[4])
SOCCER_HAT_TRICK_SAMPLE = replace(SOCCER_SAMPLE, fresh=replace(SOCCER_SAMPLE.goals[4], hat_trick=True))
SOCCER_EXTRA_SAMPLE = replace(SOCCER_SAMPLE, left=3_000_000, extra=True, extra_fresh=True)
