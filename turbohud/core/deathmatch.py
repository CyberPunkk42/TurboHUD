"""The Deathmatch section, for both a deathmatch and a team deathmatch (asked for by the user on 2026-12-24): each car's
health, who was wrecked and by whom, who is still in, the time left. What TSU keeps (read by
race.LapReader._deathmatch_view, found live in TSU's demo 12, 19 cars without teams or respawning, on 2026-12-24): the
statistics of a battle as in a Sumo (core.sumo), with m_weaponHits, m_currentRoundDeathTime and TS.BattleStats'
m_respawningAllowed and m_multiRoundTeamBattle; the health is each car's TS.VehicleState.hitPoints. Teams, rounds and
respawning are from the metadata's names, not seen live yet. Times in 0.1 ms. No Qt here; turbohud.hud draws it (core.board)."""

from dataclasses import dataclass

from turbohud.core.board import Board, BoardRow
from turbohud.core.class_registry import TEAMS
from turbohud.core.hill import countdown_text, seconds_text
from turbohud.core.sumo import ordinal, wrecks_text


@dataclass(frozen=True)
class DeathmatchDriver:
    place: int  # in TSU's order, from 1
    name: str
    wrecks: int = 0  # others wrecked
    health: float | None = None  # 0 to 1; None: not read
    out: bool = False  # for good, or until the next round
    lasted: int | None = None  # how long, in 0.1 ms, where out for good
    mine: bool = False  # the player (in a replay: the watched driver)
    team: int = 0  # TSU's team number, 0 for none

    @property
    def down(self):
        """Out, or wrecked and not yet back."""
        return self.out or (self.health is not None and self.health <= 0)


@dataclass(frozen=True)
class Wreck:
    """The latest one."""

    name: str
    by: str = ''  # '' for nobody, or not known
    mine: bool = False


@dataclass(frozen=True)
class DeathmatchView:
    drivers: tuple  # DeathmatchDriver, in TSU's order
    left: int | None = None  # until the event (or its extra time) ends, by whole seconds; None: not known
    extra: bool = False  # the extra time is on
    last: Wreck | None = None
    fresh: bool = False  # that wreck has just happened
    respawning: bool = False  # wrecked cars come back
    round: int = 0  # the round under way of a battle in rounds, from 1; else 0
    wins: tuple = ()  # ((team number, rounds won), ...) of a battle in rounds
    playing: bool = True  # "mine" is the player at the wheel, not a driver watched

    @property
    def least_rows(self):
        """The rows its box has: every driver, and the teams' line (app.fit_board)."""
        return max(1, len(self.drivers) + bool(self.teams))

    @property
    def still_in(self):
        return tuple(driver for driver in self.drivers if not driver.out)

    @property
    def teams(self):
        """((team number, its drivers in, its wrecks), ...) by team number; empty without two teams."""
        numbers = sorted({driver.team for driver in self.drivers if driver.team})
        if len(numbers) < 2:
            return ()
        return tuple(
            (
                team,
                sum(driver.team == team and not driver.out for driver in self.drivers),
                sum(driver.wrecks for driver in self.drivers if driver.team == team),
            )
            for team in numbers
        )

    def _winner(self):
        """Who has won (the round): the last team or driver in; '' while several are, or where cars come back."""
        if self.respawning:
            return ''
        teams, still = self.teams, self.still_in
        if teams:
            alive = [team for team, count, _wrecks in teams if count]
            if len(alive) != 1:
                return ''
            return f'{TEAMS[alive[0] - 1][1]} wins{" the round" if self.round else ""}'
        if len(still) != 1 or len(self.drivers) < 2:
            return ''
        return 'You win!' if still[0].mine and self.playing else f'{still[0].name} wins'

    def status(self):
        """(what matters now, a note beside it, whether it is new)."""
        last = self.last
        note = f'by {last.by}' if last is not None and last.by else ''
        winner = self._winner()
        if winner:
            return winner, '', True
        if self.left == 0:
            return 'Time is up', '' if self.respawning else f'{len(self.still_in)} still in', True
        if self.fresh and last is not None and last.mine and self.playing:
            mine = next((driver for driver in self.drivers if driver.mine), None)
            if mine is not None and mine.out and not self.teams:
                return f"You're out: {ordinal(mine.place)}", note, True
            return "You're wrecked", note, True
        if not self.respawning and not self.teams and len(self.still_in) == 2 < len(self.drivers):
            return 'Last two!', '', True
        if last is None:
            return ('No wrecks yet' if self.respawning else 'Everyone is in'), '', False
        return f'{last.name} wrecked', note, self.fresh

    def _title(self):
        name = 'TEAM DM' if self.teams else 'DEATHMATCH'
        if self.extra:
            return f'{name}: EXTRA TIME'
        if self.round:
            return f'{name}: ROUND {self.round}'
        if self.respawning:
            return name
        return f'{name}: {len(self.still_in)} OF {len(self.drivers)} LEFT'

    def _value(self, driver):
        if driver.out:
            return 'out' if driver.lasted is None else f'out {seconds_text(driver.lasted)}'
        return 'wrecked' if driver.down else wrecks_text(driver.wrecks)

    def _team_text(self, team, still, wrecks):
        """A team's part of the last line: its rounds won and how many are in; in one round how many are in, or its wrecks
        where cars come back."""
        if self.round:
            won = dict(self.wins).get(team, 0)
            return str(won) if self.respawning or len(self.teams) > 3 else f'{won} ({still} in)'
        return str(wrecks if self.respawning else still)

    def board(self, rows):
        """The Board of this moment in a box of `rows` drivers (all of them: least_rows)."""
        status, note, bright = self.status()
        teams = self.teams
        return Board(
            self._title(),
            '' if self.left is None else countdown_text(self.left),
            status,
            tuple(
                BoardRow(
                    driver.place,
                    driver.name,
                    self._value(driver),
                    faint=driver.down,
                    mine=driver.mine,
                    team=driver.team,
                    health=None if driver.down else driver.health,
                )
                for driver in self.drivers[: rows - 1 if teams else rows]
            ),
            note=note,
            bright=bright,
            teams=tuple((team, self._team_text(team, still, wrecks)) for team, still, wrecks in teams),
        )


class LastWreck:
    """The latest wreck of a battle, kept as TSU may forget the moment once the car is back."""

    def __init__(self):
        self.found = None  # (when, player index)

    def update(self, wrecks, clock):
        """(when, player index) of the latest of `wrecks` ((when, player index), ...) or an earlier one; None before the
        first, and again where a recording is wound back before it."""
        if self.found is not None and self.found[0] > clock:
            self.found = None
        self.found = max([wreck for wreck in wrecks if wreck[0] > 0] + [self.found or (0, 0)])
        if not self.found[0]:
            self.found = None
        return self.found


DEATHMATCH_SAMPLE = DeathmatchView(
    (
        DeathmatchDriver(1, 'Sunny Rider', 3, 1.0),
        DeathmatchDriver(2, 'You', 2, 0.5, mine=True),
        DeathmatchDriver(3, 'Turbo Tina', 1, 0.75),
        DeathmatchDriver(4, 'Rusty Bolt', 0, 0.2),
        DeathmatchDriver(5, 'Max Power', 1, 0.0, True, 398_000),
        DeathmatchDriver(6, 'Lola Lane', 0, 0.0, True, 312_000),
        DeathmatchDriver(7, 'Penny Pitstop', 0, 0.0, True, 208_000),
        DeathmatchDriver(8, 'Axel Grease', 0, 0.0, True, 126_000),
    ),
    left=760_000,
    last=Wreck('Max Power', 'Sunny Rider'),
    fresh=True,
)
