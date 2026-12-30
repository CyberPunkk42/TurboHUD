"""The flag alerts (asked for by the user on 2026-12-23, from the capture the flag samples): a banner when a flag is taken,
dropped or brought home in capture the flag: "Your flag is taken  -  <name>", "Red flag dropped  -  <name>", "Blue
captures the flag  -  <name>".

It works only on what the players already have read (PlayerState.carrying_flag, captures, team), and on the race clock, so a
paused replay holds it. TSU's lists say who carries a flag, not why one stops: a flag gone from a carrier counts as brought
home where their captures rose, else as dropped once DROP_HOLD has passed, as TSU may count the capture a moment later. As a
round ends every flag goes back: no drops then. With more than two teams TSU does not say whose flag a carrier has."""

from dataclasses import dataclass

from turbohud.core.class_registry import TEAMS
from turbohud.core.leader import banner_opacity

ALERT_SHOWN = 4.0  # seconds, fades included: the next one often comes soon
ALERT_FADE = 0.4
ALERT_LEAST = 1.5  # an alert stays this long before the next takes its place
DROP_HOLD = 0.5  # seconds after which a flag gone from its carrier counts as dropped
ROUND_QUIET = 1.5  # seconds after a capture or a new round in which a flag gone is only back at its base
FEED_ROWS = 5  # how many moves the feed shows
SLIP = 1.0  # the race clock runs on between two reads, so the next one can be a little earlier: not a replay moved back
JUMP = 5.0  # a race clock further on than this since the last look: a replay moved on, its news is old

TAKEN, DROPPED, CAPTURED = 'took', 'dropped', 'captured'


@dataclass(frozen=True)
class FlagAlert:
    """What the banner shows now. `winner` is always False: the banner drawing (overlay.window) shares it with the race
    leader banner, which has a winner's flag."""

    title: str
    name: str
    opacity: float
    winner: bool = False


def team_name(team):
    return TEAMS[team - 1][1] if 1 <= team <= len(TEAMS) else 'A team'


def flag_words(team, teams, mine):
    """Whose flag a carrier of `team` has: ('Your flag', 'Blue flag', or 'A flag' where not known)."""
    others = teams - {team}
    if len(teams) != 2 or len(others) != 1:
        return 'A flag'
    other = next(iter(others))
    return 'Your flag' if other == mine else f'{team_name(other)} flag'


def alert_title(move, mine):
    if move.kind == CAPTURED:
        who = 'Your team' if move.team and move.team == mine else team_name(move.team)
        return f'{who} captures the flag'
    return f'{flag_words(move.team, move.teams, mine)} is {"taken" if move.kind == TAKEN else "dropped"}'


@dataclass(frozen=True)
class FlagMove:
    """What happened to a flag."""

    kind: str  # TAKEN, DROPPED or CAPTURED
    name: str  # by whom
    team: int  # their team; 0: not known
    clock: float  # when, on the race clock in seconds
    teams: frozenset = frozenset()  # the teams playing, to tell whose flag it is (flag_words)


class FlagMoves:
    """Follows the flags from one read to the next (`update`), for the alerts and for the feed."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._known = None  # {name: (carrying, captures)} at the last look
        self._gone = {}  # name -> (their team, when their flag went), not yet told
        self._quiet = None  # since when flags only go back to their bases
        self._round = None
        self._clock = None

    def update(self, players, clock, round_number=0):
        """The FlagMoves since the last look; None at a first look, also after a race clock that goes back or jumps on."""
        if self._clock is not None and not -SLIP <= clock - self._clock <= JUMP:
            self.reset()
        self._clock = clock
        now = {p.name: (p.carrying_flag, p.captures or 0, p.team) for p in players if p.name}
        known, self._known = self._known, now
        if self._round != round_number:
            if self._round is not None:
                self._round_over(clock)
            self._round = round_number
        if known is None:
            return None  # what is carried as TurboHUD looks first is no news
        teams = frozenset(team for _carrying, _captures, team in now.values()) - {0}
        moves = []

        def tell(kind, name, team):
            moves.append(FlagMove(kind, name, team, clock, teams))

        captured = [
            (name, team)
            for name, (_carrying, captures, team) in now.items()
            if name in known and captures > known[name][1]
        ]
        if captured:
            self._round_over(clock)
            for name, team in captured:
                tell(CAPTURED, name, team)
        quiet = self._quiet is not None and clock - self._quiet < ROUND_QUIET
        for name, (carrying, _captures, team) in now.items():
            before = known.get(name, (False, 0, 0))[0]
            if carrying and not before:
                if self._gone.pop(name, None) is None:  # not one read without it
                    tell(TAKEN, name, team)
            elif before and not carrying and not quiet and not captured:
                self._gone[name] = (team, clock)
        for name, (team, since) in list(self._gone.items()):
            if clock - since >= DROP_HOLD:
                del self._gone[name]
                tell(DROPPED, name, team)
        return moves

    def _round_over(self, clock):
        self._quiet = clock
        self._gone.clear()


class FlagFeed:
    """The last flag moves of the event, for the Flag feed (from the samples; the user, 2026-12-30)."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._follow = FlagMoves()
        self._moves = []
        self._event = None

    def update(self, players, clock, round_number=0, event=None):
        """The last FEED_ROWS FlagMoves, the newest first. A replay moved back forgets those after its moment, another
        `event` (its track) all of them."""
        if event != self._event:
            self.reset()
            self._event = event
        found = self._follow.update(players, clock, round_number)
        self._moves = [move for move in self._moves if move.clock <= clock + SLIP] + (found or [])
        del self._moves[:-FEED_ROWS]
        return tuple(reversed(self._moves))


def feed_words(move, mine):
    """What the feed says after the driver's name: 'took your flag', 'captured the Blue flag'."""
    whose = flag_words(move.team, move.teams, mine)
    whose = whose[0].lower() + whose[1:] if whose[:2] in ('Yo', 'A ') else f'the {whose}'
    return f'{move.kind} {whose}'


def flag_team(move):
    """The team whose flag it is; 0 where TSU does not say (more than two teams)."""
    others = move.teams - {move.team}
    return next(iter(others)) if len(move.teams) == 2 and len(others) == 1 else 0


class FlagAlerts:
    """Says when the banner shows (`update`). One for each run of TurboHUD: a race clock that goes back, or jumps on,
    starts afresh."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._follow = FlagMoves()
        self._forget()

    def _forget(self):
        self._shown = None  # (title, name, when it began)
        self._waiting = []  # the alerts to show next, the same

    def update(self, players, clock, mine=0, round_number=0):
        """The FlagAlert to show now, or None. `players` (PlayerState), `clock` the race clock in seconds, `mine` the
        player's own team (0: none), `round_number` the round under way."""
        moves = self._follow.update(players, clock, round_number)
        if moves is None:
            self._forget()
            return None
        self._waiting += [(alert_title(move, mine), move.name, clock) for move in moves]
        return self._showing(clock)

    def _showing(self, clock):
        if self._waiting and (self._shown is None or clock - self._shown[2] >= ALERT_LEAST):
            title, name, _told = self._waiting.pop(0)
            self._shown = (title, name, clock)
        self._waiting = [
            alert for alert in self._waiting if clock - alert[2] < ALERT_SHOWN
        ]  # the rest is old news
        if self._shown is None:
            return None
        title, name, began = self._shown
        opacity = banner_opacity(max(clock - began, 0.0), ALERT_SHOWN, ALERT_FADE)
        if opacity is None:
            self._shown = None
            return None
        return FlagAlert(title, name, opacity)
