"""The Soccer score section (asked for by the user on 2026-12-11 and again, with a player's ideas, on 2026-12-23): the score,
the match clock and who scored when. What TSU keeps (read by race.LapReader._soccer_view; probed live on 2026-12-11, the
fields from the game's metadata on 2026-12-23): TS.SoccerStats' times, m_maxGoals and m_lastGoalTime, each player's m_goals
and m_assists, and each team's goals, all of them (m_teamGoalsScoredTotal) and those its own drivers scored
(m_teamGoalsScoredSelf). It keeps no list of goals, so GoalList makes one as the numbers rise. Times in 0.1 ms, as the
race's clock. No Qt here; turbohud.hud.graphs draws it."""

from dataclasses import dataclass, replace

from turbohud.core.teamscore import TeamLine

SECOND = 10_000  # the race clock's units in a second
FRESH = 6 * SECOND  # how long a goal is called out
SETTLE = (
    1 * SECOND
)  # how long a goal waits for its scorer: TSU's numbers may be read halfway through their change
LONGEST = 24 * 3600 * SECOND  # a time longer than this is no limit


@dataclass(frozen=True)
class Goal:
    team: int  # TSU's number of the team it counts for
    time: int  # since the kickoff
    scorer: str = ''  # '' where not known, as for an own goal
    assist: str = ''
    own: bool = False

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
    teams: tuple  # TeamLine, in TSU's team order
    left: int | None = None  # of the match, or of its extra time; None: no limit, or not known
    extra: bool = False  # extra time runs
    target: int = 0  # the goals that win it; 0: none
    goals: tuple = ()  # Goal, the oldest first: those TurboHUD saw
    fresh: Goal | None = None  # the goal just scored, while it is called out
    scorers: tuple = ()  # (name, goals) of every player with one, by TSU's own count

    def of(self, team):
        return tuple(goal for goal in self.goals if goal.team == team)


class GoalList:
    """The match's goals, made from TSU's numbers as they rise. One there before the first look, or among several at once (a
    replay moved on), is in the score only; a replay moved back takes the goals after that moment off again."""

    def __init__(self):
        self._match = self._seen = self._since = None
        self.goals = ()

    def update(self, match, clock, start, tally):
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
            self._scored(next(team for team, rise in risen.items() if rise), clock, start, tally)
        else:
            self._since = None
        return self.goals

    def _take(self, tally):
        self._seen, self._since = tally, None

    def _scored(self, team, clock, start, tally):
        seen = self._seen

        def risen(which):
            return next(
                (
                    now[0]
                    for index, now in tally.players.items()
                    if now[which] > seen.players.get(index, now)[which]
                ),
                '',
            )

        scorer, timed = risen(1), tally.last_goal != seen.last_goal
        if self._since is None or clock < self._since:
            self._since = clock
        if not (scorer and timed) and clock - self._since < SETTLE:
            return
        own = not scorer and tally.own_drivers.get(team, 0) == seen.own_drivers.get(team, 0)
        when = tally.last_goal if timed else self._since
        self.goals += (Goal(team, max(when - start, 0), scorer, risen(2), own),)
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
        Goal(1, 2_100_000, 'You', 'Turbo Tina'),
        Goal(1, 2_900_000, 'Sunny Rider'),
    ),
)
SOCCER_GOAL_SAMPLE = replace(SOCCER_SAMPLE, fresh=SOCCER_SAMPLE.goals[4])
