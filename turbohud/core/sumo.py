"""The Sumo section (asked for by the user on 2026-12-24): who is still in, who pushed whom out, and the time left. What TSU
keeps (read by race.LapReader._sumo_view, found live in a recording of 20 cars on 2026-12-24): a battle's statistics,
TS.BattleStats' m_startTime and m_maxRegularTimeWithoutStartTime, and its m_ranking, whose m_entries
(TS.BattleRankingEntry) stand in TSU's own order, those still in first, by m_kills, then the others, the last out first, with
m_deaths and m_permanentDeathTime. TSU does not say who pushed a driver out, but the one who did has that very moment as
m_lastKillTime. Times in 0.1 ms, as the race's clock. No Qt here; turbohud.hud draws it (core.board)."""

from dataclasses import dataclass

from turbohud.core.board import Board, BoardRow, with_mine
from turbohud.core.class_registry import TEAMS
from turbohud.core.hill import SECOND, countdown_text, seconds_text

FRESH_FOR = 4 * SECOND  # a driver just out is called out this long


@dataclass(frozen=True)
class SumoDriver:
    place: int  # in TSU's order, from 1
    name: str
    wrecks: int = 0  # others pushed out
    out: int | None = None  # how long they lasted, in 0.1 ms; None: still in
    by: str = ''  # who pushed them out; '' for nobody, or not known
    mine: bool = False  # the player (in a replay: the watched driver)
    team: int = 0  # TSU's team number, 0 for none


@dataclass(frozen=True)
class SumoView:
    drivers: tuple  # SumoDriver, in TSU's order
    left: int | None = None  # until the event ends, in 0.1 ms, by whole seconds; None: not known
    fresh: bool = False  # the last driver out is just out
    playing: bool = True  # "mine" is the player at the wheel, not a driver watched

    @property
    def least_rows(self):
        """The rows its box has: every driver, and the teams' line (asked for by the user on 2026-12-24: always all of them,
        the box as tall as they need; app.fit_board)."""
        return max(1, len(self.drivers) + bool(self.teams))

    @property
    def still_in(self):
        return tuple(driver for driver in self.drivers if driver.out is None)

    @property
    def last_out(self):
        """The driver out last; None while everyone is in. Of several at once, the player."""
        gone = [driver for driver in self.drivers if driver.out is not None]
        return max(gone, key=lambda driver: (driver.out, driver.mine), default=None)

    @property
    def teams(self):
        """((team number, its drivers still in), ...), the most first; empty without two teams."""
        counts = {driver.team: 0 for driver in self.drivers if driver.team}
        for driver in self.still_in:
            if driver.team:
                counts[driver.team] += 1
        return tuple(sorted(counts.items(), key=lambda item: (-item[1], item[0]))) if len(counts) > 1 else ()

    def _winner(self):
        """Who has won: the last team or driver in; '' while several are, or in an event of one."""
        teams, still = self.teams, self.still_in
        if teams:
            alive = [team for team, count in teams if count]
            return f'{TEAMS[alive[0] - 1][1]} wins' if len(alive) == 1 else ''
        if len(still) != 1 or len(self.drivers) < 2:
            return ''
        return 'You win!' if still[0].mine and self.playing else f'{still[0].name} wins'

    def status(self):
        """(what matters now, a note beside it, whether it is new)."""
        still, last = len(self.still_in), self.last_out
        note = '' if last is None or not last.by else f'by {last.by}'
        winner = self._winner()
        if winner:
            return winner, '', True
        if self.left == 0 and still:
            return 'Time is up', f'{still} still in', True
        if self.fresh and last is not None and last.mine and self.playing:
            return f"You're out: {ordinal(last.place)}", note, True
        if still == 2 < len(self.drivers) and not self.teams:
            return 'Last two!', '', True
        if last is None:
            return 'Everyone is in', '', False
        return f'{last.name} out', note, self.fresh

    def board(self, rows):
        """The Board of this moment in a box of `rows` drivers."""
        status, note, bright = self.status()
        teams = self.teams
        still = len(self.still_in)
        return Board(
            f'SUMO: {still} OF {len(self.drivers)} LEFT',
            '' if self.left is None else countdown_text(self.left),
            status,
            tuple(
                BoardRow(
                    driver.place,
                    driver.name,
                    wrecks_text(driver.wrecks) if driver.out is None else f'out {seconds_text(driver.out)}',
                    faint=driver.out is not None,
                    mine=driver.mine,
                    team=driver.team,
                )
                for driver in with_mine(self.drivers, rows - 1 if teams else rows)
            ),
            note=note,
            bright=bright,
            teams=tuple((team, str(count)) for team, count in teams),
        )


def ordinal(place):
    """'1st', '2nd', '3rd', '4th', '11th'."""
    ending = 'th' if place % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(place % 10, 'th')
    return f'{place}{ending}'


def wrecks_text(count):
    return '' if count <= 0 else '1 wreck' if count == 1 else f'{count} wrecks'


def time_left(clock, start, limit):
    """Until an event of `limit` begun at `start` ends, up to the next whole second, so that it changes once a second; its whole
    length before the start, None without a limit."""
    if limit <= 0:
        return None
    left = min(max(start + limit - clock, 0), limit)
    return -(-left // SECOND) * SECOND


class PushedOut:
    """Who pushed whom out: found as a driver goes out, as TSU keeps only the moment of each driver's latest wreck."""

    def __init__(self):
        self.found = {}  # (player index out, when) -> player index

    def update(self, entries):
        """{player index: who pushed them out} from ((player index, latest wreck at, out at or None), ...). Two at one moment
        with two who did it are left open."""
        wrecked, gone = {}, {}
        for index, wreck, out in entries:
            if wreck > 0:
                wrecked.setdefault(wreck, []).append(index)
            if out is not None:
                gone.setdefault(out, []).append(index)
        for when, victims in gone.items():
            for victim in victims:
                causes = [index for index in wrecked.get(when, ()) if index != victim]
                if len(causes) == 1:
                    self.found.setdefault((victim, when), causes[0])
        return {
            victim: self.found[victim, when]
            for when, victims in gone.items()
            for victim in victims
            if (victim, when) in self.found
        }


SUMO_SAMPLE = SumoView(
    (
        SumoDriver(1, 'Sunny Rider', 3),
        SumoDriver(2, 'You', 2, mine=True),
        SumoDriver(3, 'Turbo Tina', 1),
        SumoDriver(4, 'Max Power', 1, 398_000, 'Sunny Rider'),
        SumoDriver(5, 'Lola Lane', 0, 312_000, 'You'),
        SumoDriver(6, 'Rusty Bolt', 0, 267_000, 'Max Power'),
        SumoDriver(7, 'Penny Pitstop', 0, 208_000),
        SumoDriver(8, 'Axel Grease', 0, 191_000, 'You'),
        SumoDriver(9, 'Skid Marks', 0, 126_000, 'Sunny Rider'),
        SumoDriver(10, 'Misty Mirror', 0, 85_000, 'Turbo Tina'),
    ),
    left=760_000,
    fresh=True,
)
