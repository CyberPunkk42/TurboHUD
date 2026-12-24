"""The King of the hill section (asked for by the user on 2026-12-23): who is on the hill, each driver's time on it, the
time left and when the hill moves. What TSU keeps (read by race.LapReader._hill_view, found live in a replay on
2026-12-23): TS.HillStats' m_startTime and m_ranking, whose m_entries (TS.HillRankingEntry) stand in TSU's own order with
m_totalOnHillTime and m_currentlyOnHill; TS.HillSettings' maxHillMinutes and secondsPerHill; TS.HillLogic's
m_hillLastChangedTime. Times in 0.1 ms, as the race's clock. No Qt here; turbohud.hud.graphs draws it."""

from dataclasses import dataclass

from turbohud.core.board import ROWS, Board, BoardRow, with_mine

SECOND = 10_000  # the race clock's units in a second


@dataclass(frozen=True)
class HillDriver:
    place: int  # in TSU's order, from 1
    name: str
    time: int  # on the hill, in 0.1 ms
    on_hill: bool = False
    mine: bool = False  # the player (in a replay: the watched driver)
    team: int = 0  # TSU's team number, 0 for none


@dataclass(frozen=True)
class HillView:
    drivers: tuple  # HillDriver, in TSU's order
    left: int | None = None  # until the event ends, in 0.1 ms; None: not known
    moves: int | None = None  # until the hill moves; None: it stays, or not known
    least_rows = ROWS  # a box of the usual shape has room for (graphs.board_rows)

    @property
    def holders(self):
        return tuple(driver for driver in self.drivers if driver.on_hill)

    @property
    def teams(self):
        """((team number, its drivers' times together), ...), the longest first; empty without two teams."""
        times = {}
        for driver in self.drivers:
            if driver.team:
                times[driver.team] = times.get(driver.team, 0) + driver.time
        return tuple(sorted(times.items(), key=lambda item: (-item[1], item[0]))) if len(times) > 1 else ()

    def board(self, rows):
        """The Board (core.board) of this moment in a box of `rows` drivers."""
        holders, teams = self.holders, self.teams
        most = max((driver.time for driver in self.drivers), default=0) or 1
        return Board(
            'KING OF THE HILL',
            '' if self.left is None else countdown_text(self.left),
            holders[0].name if holders else 'Hill free',
            tuple(
                BoardRow(
                    driver.place,
                    driver.name,
                    seconds_text(driver.time),
                    bright=driver.on_hill,
                    mine=driver.mine,
                    team=driver.team,
                    share=driver.time / most,
                )
                for driver in with_mine(self.drivers, rows - 1 if teams else rows)
            ),
            more=f' +{len(holders) - 1}' if len(holders) > 1 else '',
            note='' if self.moves is None else f'moves in {countdown_text(self.moves)}',
            bright=bool(holders),
            teams=tuple((team, seconds_text(time)) for team, time in teams),
        )


def time_left(clock, start, minutes):
    """Until an event of `minutes` begun at `start` ends; its whole length before the start, None without a limit."""
    if minutes <= 0:
        return None
    whole = round(minutes * 60 * SECOND)
    return min(max(start + whole - clock, 0), whole)


def hill_moves(clock, changed, seconds, hills, left):
    """Until the hill moves, `seconds` after it last did (`changed`); None with one hill, or where the event ends first."""
    if seconds <= 0 or hills < 2:
        return None
    until = max(changed + seconds * SECOND - clock, 0)
    if until > seconds * SECOND or (left is not None and until >= left):
        return None
    return until


def seconds_text(time):
    """A time on the hill: '22.5', '1:02.5'."""
    tenths = time // (SECOND // 10)
    minutes, tenths = divmod(tenths, 600)
    return f'{minutes}:{tenths // 10:02d}.{tenths % 10}' if minutes else f'{tenths // 10}.{tenths % 10}'


def countdown_text(time):
    """What is left, as a clock counts down: '1:59', the last second still 0:01."""
    seconds = -(-time // SECOND)
    return f'{seconds // 60}:{seconds % 60:02d}'


HILL_SAMPLE = HillView(
    (
        HillDriver(1, 'Sunny Rider', 225_400, on_hill=True),
        HillDriver(2, 'Max Power', 222_000),
        HillDriver(3, 'You', 187_400, mine=True),
        HillDriver(4, 'Turbo Tina', 134_800),
        HillDriver(5, 'Lola Lane', 92_000),
        # In a taller box (graphs.hill_rows).
        HillDriver(6, 'Rusty Bolt', 81_000),
        HillDriver(7, 'Penny Pitstop', 74_500),
        HillDriver(8, 'Axel Grease', 60_200),
        HillDriver(9, 'Skid Marks', 41_000),
        HillDriver(10, 'Misty Mirror', 28_700),
        HillDriver(11, 'Dusty Trail', 12_300),
        HillDriver(12, 'Gus Gravel', 0),
    ),
    left=750_000,
    moves=120_000,
)
