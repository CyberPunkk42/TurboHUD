"""The Teams section (asked for by the user on 2026-12-24: in Soccer a list by place says little, who plays with whom does): each
team's players under its name and score, in TSU's own order so nobody jumps about, with the goals (in capture the flag the flags)
each has brought. A box wider than tall has the teams side by side, a taller one one under another (both chosen by the
user from samples). No Qt here; turbohud.hud.arena draws it."""

from collections import Counter
from dataclasses import dataclass

LINEUP_SIDE, LINEUP_STACK = (380, 126), (200, 248)  # its box at scale 1, with four players a team
LAYOUTS = (('Side by side', False), ('One under another', True))  # (name, stacked) for its card


@dataclass(frozen=True)
class Member:
    name: str
    mine: bool = False  # the player (in a replay: the watched driver)
    count: int = 0  # the goals scored, or the flags brought home


@dataclass(frozen=True)
class Side:
    team: int  # TSU's number
    score: int | None  # None: the event keeps none TurboHUD reads
    members: tuple = ()


@dataclass(frozen=True)
class LineupView:
    sides: tuple  # Side, in TSU's team order, in Soccer as on the Soccer score
    mark: str = ''  # what Member.count counts: 'ball', 'flag'


def lineup_view(players, score=None, soccer=None):
    """The LineupView of `players` (race.PlayerState) with the teams' scores from `score` (TeamScoreView) or `soccer`
    (SoccerView), in Soccer in its order; None outside a team event."""
    board = soccer or score
    scores = {line.team: line.score for line in board.teams} if board is not None else {}
    teams = sorted({player.team for player in players if player.team} | set(scores))
    if len(teams) < 2 or not any(player.team for player in players):
        return None
    if soccer is not None:
        order = [line.team for line in soccer.teams]
        teams.sort(key=lambda team: order.index(team) if team in order else len(order))
    goals = Counter()
    for name, scored in soccer.scorers if soccer is not None else ():
        goals[name] += scored

    def member(player):
        count = goals[player.name] if soccer is not None else player.captures or 0
        return Member(player.name, player.local, count)

    sides = tuple(
        Side(team, scores.get(team), tuple(member(player) for player in players if player.team == team))
        for team in teams
    )
    return LineupView(sides, 'ball' if soccer is not None else 'flag' if score is not None else '')


def stacked(width, height):
    """Whether the teams stand one under another in a box `width` x `height`."""
    return height > width


def laid_box(box, stack):
    """`box` (x, y, width, height) for the teams one under another (`stack`) or side by side, its text as large and its top left
    corner where it was."""
    x, y, width, height = box
    if stacked(width, height) == stack:
        return box
    old, new = (LINEUP_SIDE, LINEUP_STACK) if stack else (LINEUP_STACK, LINEUP_SIDE)
    scale = min(width / old[0], height / old[1])
    return x, y, round(new[0] * scale), round(new[1] * scale)


LINEUP_SAMPLE = LineupView(
    (
        Side(
            1,
            4,
            (
                Member('Turbo Tina', count=1),
                Member('Sunny Rider', count=2),
                Member('You', True, 1),
                Member('Rusty Bolt'),
            ),
        ),
        Side(
            2,
            2,
            (
                Member('Max Power', count=1),
                Member('Lola Lane'),
                Member('Axel Grease'),
                Member('Penny Pitstop'),
            ),
        ),
    ),
    'ball',
)
