"""The Team score (capture the flag, from the samples the user chose on 2026-12-22): each team's score in TSU's team
colours and how many flags each team carries. What TSU keeps (read by race.LapReader._team_score, found live on
2026-12-22): TS.BattleTeamRanking's m_teamWins (rounds won, by team number), m_teamFlagCarrierCount and m_teamSizes, and
TS.BattleStats' m_maxMultiroundTeamBattleWins (the wins that take the battle) and m_startedRoundsCount. No Qt here;
turbohud.hud.graphs draws it."""

from dataclasses import dataclass

from turbohud.core.class_registry import TEAMS


@dataclass(frozen=True)
class TeamLine:
    team: int  # TSU's team number, 1 to 10 (class_registry.TEAMS)
    score: int  # rounds won
    carriers: int = 0  # its drivers carrying a flag now
    mine: bool = False  # the player's own team (in a replay: the watched driver's)

    @property
    def short(self):
        return TEAMS[self.team - 1][0]

    @property
    def name(self):
        return TEAMS[self.team - 1][1]

    @property
    def colour(self):
        return TEAMS[self.team - 1][2]


@dataclass(frozen=True)
class TeamScoreView:
    teams: tuple  # TeamLine, in TSU's team order
    target: int = 0  # the wins that take the battle; 0: not known (one round)
    round: int = 0  # the round under way, from 1; 0: not known
    left: int | None = (
        None  # the time left (0.1 ms), of the extra time in `extra`; None: not known, or no limit
    )
    extra: bool = False

    def taken(self, line):
        """How many of `line`'s team's flags others carry now: with two teams, the other team's carriers; None with more,
        where TSU does not say whose flag a carrier has."""
        if len(self.teams) != 2:
            return None
        return next(other.carriers for other in self.teams if other is not line)


def battle_left(clock, start, regular, extra, in_extra):
    """The time left (0.1 ms) at race clock `clock` of a battle begun at `start` that takes `regular`, and, once its extra
    time is on (`in_extra`), `extra` more; None without a limit."""
    if regular <= 0 or (in_extra and extra <= 0):
        return None
    whole = extra if in_extra else regular
    return min(max(start + regular + (extra if in_extra else 0) - clock, 0), whole)


def team_score_view(teams, wins, carriers, target, started, mine=0, numbers=()):
    """The TeamScoreView of a battle of `teams` teams from TSU's lists by team number (index 0 unused): `wins`,
    `carriers`; `target` the wins that take it, `started` the rounds started, `mine` the player's team (0: none), `numbers`
    the teams the drivers are in (TSU may pick any, as 1 and 7), filled up from 1. None with fewer than two teams."""
    if teams < 2:
        return None

    def at(values, team):
        return int(values[team]) if team < len(values) else 0

    used = sorted(numbers)[:teams]
    used += [team for team in range(1, len(TEAMS) + 1) if team not in used][: teams - len(used)]
    lines = tuple(TeamLine(team, at(wins, team), at(carriers, team), team == mine) for team in sorted(used))
    return TeamScoreView(lines, max(int(target), 0), max(int(started), 0))


TEAM_SCORE_SAMPLE = TeamScoreView(
    (TeamLine(1, 3, 1, True), TeamLine(2, 2, 2)), target=8, round=6, left=1_540_000
)
