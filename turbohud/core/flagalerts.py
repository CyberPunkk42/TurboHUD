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
JUMP = 5.0  # a race clock further on than this since the last look: a replay moved on, its news is old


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


class FlagAlerts:
    """Follows the flags from one read to the next and says when the banner shows (`update`). One for each run of
    TurboHUD: a race clock that goes back, or jumps on, starts afresh."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._known = None  # {name: (carrying, captures)} at the last look
        self._gone = {}  # name -> (their team, when their flag went), not yet told
        self._quiet = None  # since when flags only go back to their bases
        self._round = None
        self._shown = None  # (title, name, when it began)
        self._waiting = []  # the alerts to show next, the same
        self._clock = None

    def update(self, players, clock, mine=0, round_number=0):
        """The FlagAlert to show now, or None. `players` (PlayerState), `clock` the race clock in seconds, `mine` the
        player's own team (0: none), `round_number` the round under way."""
        if self._clock is not None and not -1.0 <= clock - self._clock <= JUMP:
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
        teams = {team for _carrying, _captures, team in now.values()} - {0}
        captured = [
            (name, team)
            for name, (_carrying, captures, team) in now.items()
            if name in known and captures > known[name][1]
        ]
        if captured:
            self._round_over(clock)
            for name, team in captured:
                who = 'Your team' if team and team == mine else team_name(team)
                self._tell(f'{who} captures the flag', name, clock)
        quiet = self._quiet is not None and clock - self._quiet < ROUND_QUIET
        for name, (carrying, _captures, team) in now.items():
            before = known.get(name, (False, 0, 0))[0]
            if carrying and not before:
                if self._gone.pop(name, None) is None:  # not one read without it
                    self._tell(f'{flag_words(team, teams, mine)} is taken', name, clock)
            elif before and not carrying and not quiet and not captured:
                self._gone[name] = (team, clock)
        for name, (team, since) in list(self._gone.items()):
            if clock - since >= DROP_HOLD:
                del self._gone[name]
                self._tell(f'{flag_words(team, teams, mine)} is dropped', name, clock)
        return self._showing(clock)

    def _round_over(self, clock):
        self._quiet = clock
        self._gone.clear()

    def _tell(self, title, name, clock):
        self._waiting.append((title, name, clock))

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
        opacity = banner_opacity(clock - began, ALERT_SHOWN, ALERT_FADE)
        if opacity is None:
            self._shown = None
            return None
        return FlagAlert(title, name, opacity)
