"""The Tag section (asked for by the user on 2026-12-24): who is it, who tagged whom, who is still free, the time left. What TSU
keeps (read by race.LapReader._tag_view, found live in TSU's demo 7, 20 cars, on 2026-12-24): TS.TagStats' m_startTime and
m_maxTimeWithoutStartTime, and its m_ranking, whose m_entries (TS.TagRankingEntry) stand in TSU's own order, with
m_currentlyTagged, m_lastTaggedTime, m_lastUntaggedTime and m_taggedOthersCount; TS.TagSettings.tagRules: 0 the tag spreads (who is
tagged stays it: the demo), 1 it is passed on (from the metadata, not seen live yet). TSU does not say who tagged a driver
(TagWatch works it out). Times in 0.1 ms, as the race's clock. No Qt here; turbohud.hud draws it (core.board)."""

from dataclasses import dataclass

from turbohud.core.board import Board, BoardRow
from turbohud.core.hill import SECOND, countdown_text


@dataclass(frozen=True)
class TagDriver:
    place: int  # in TSU's order, from 1
    name: str
    it: bool = False
    tagged: int = 0  # others tagged
    it_for: int | None = None  # whole seconds it so far; None: not known
    mine: bool = False  # the player (in a replay: the watched driver)
    team: int = 0  # TSU's team number, 0 for none


@dataclass(frozen=True)
class TagView:
    drivers: tuple  # TagDriver, in TSU's order
    spreads: bool = True  # who is tagged stays it; False: the tag is passed on
    left: int | None = None  # until the event ends, in 0.1 ms, by whole seconds; None: not known
    last: str = ''  # who was tagged last; '' for nobody yet
    by: str = ''  # by whom; '' for nobody, or not known
    last_mine: bool = False  # that was the player
    fresh: bool = False  # and has just happened
    playing: bool = True  # "mine" is the player at the wheel, not a driver watched

    @property
    def least_rows(self):
        """The rows its box has: every driver, and the teams' line (app.fit_board)."""
        return max(1, len(self.drivers) + bool(self.teams))

    @property
    def its(self):
        return tuple(driver for driver in self.drivers if driver.it)

    @property
    def free(self):
        return tuple(driver for driver in self.drivers if not driver.it)

    @property
    def teams(self):
        """((team number, its drivers free), ...) by team number; empty without two teams."""
        numbers = sorted({driver.team for driver in self.drivers if driver.team})
        if len(numbers) < 2:
            return ()
        return tuple((team, sum(driver.team == team for driver in self.free)) for team in numbers)

    def status(self):
        """(what matters now, a note beside it, whether it is new)."""
        its, free = self.its, self.free
        note = f'by {self.by}' if self.by else ''
        mine = next((driver for driver in self.drivers if driver.mine), None) if self.playing else None
        if not its:
            return 'Nobody is it yet', '', False
        if self.left == 0:
            return 'Time is up', f'{len(free)} still free', True
        if mine is not None and mine.it and (not self.spreads or (self.fresh and self.last_mine)):
            return "You're it!", note if self.last_mine else '', True
        if self.spreads and not free:
            return 'Everyone is it', '', True
        if self.spreads and len(free) == 1 and len(self.drivers) > 2:
            return (
                ("You're the last one free!" if free[0] is mine else f'{free[0].name} is the last'),
                '',
                True,
            )
        if self.last:
            return f'{self.last} is it', note, self.fresh
        return (f'{its[0].name} is it' if len(its) == 1 else f'{len(its)} are it'), '', False

    def _value(self, driver):
        if not driver.it:
            return ''
        if self.spreads:
            return f'it, tagged {driver.tagged}' if driver.tagged else 'it'
        return 'it' if driver.it_for is None else f'it {driver.it_for} s'

    def board(self, rows):
        """The Board of this moment in a box of `rows` drivers (all of them: least_rows)."""
        status, note, bright = self.status()
        teams = self.teams
        title = (
            f'TAG: {len(self.free)} OF {len(self.drivers)} FREE'
            if self.spreads
            else f'TAG: {len(self.its)} IT'
        )
        return Board(
            title,
            '' if self.left is None else countdown_text(self.left),
            status,
            tuple(
                BoardRow(
                    driver.place,
                    driver.name,
                    self._value(driver),
                    bright=driver.it,
                    mine=driver.mine,
                    team=driver.team,
                )
                for driver in self.drivers[: rows - 1 if teams else rows]
            ),
            note=note,
            bright=bright,
            teams=tuple((team, f'{count} free') for team, count in teams),
        )


@dataclass(frozen=True)
class TagEntry:
    """A driver in TSU's ranking."""

    index: int  # the player's
    it: bool
    tagged_at: int  # the latest time, 0 for none (also who begins as it)
    freed_at: int
    tagged: int  # others tagged


class TagWatch:
    """Who tagged whom. Where the tag is passed on, the one freed at that very moment; else the one whose count of others
    tagged has gone up since the last look."""

    def __init__(self):
        self.by = {}  # (player index tagged, when) -> player index
        self.before = {}  # player index -> its TagEntry at the last look

    def update(self, entries):
        """(player index tagged last, when, by whom or None) from the TagEntry list; None before the first tag."""
        now = {entry.index: entry for entry in entries}
        fresh = [
            entry
            for entry in entries
            if entry.it and entry.tagged_at and (entry.index, entry.tagged_at) not in self.by
        ]
        taggers = [
            (entry.index, entry.tagged - self.before[entry.index].tagged)
            for entry in entries
            if entry.index in self.before and entry.tagged > self.before[entry.index].tagged
        ]
        for entry in fresh:
            freed = [e.index for e in entries if e.freed_at == entry.tagged_at and e.index != entry.index]
            cause = None
            if len(freed) == 1:
                cause = freed[0]
            elif len(taggers) == 1 and taggers[0][1] == len(fresh) and taggers[0][0] != entry.index:
                cause = taggers[0][0]
            self.by[entry.index, entry.tagged_at] = cause
        self.before = now
        its = [(entry.tagged_at, entry.index) for entry in entries if entry.it and entry.tagged_at]
        if not its:
            return None
        when, index = max(its)
        return index, when, self.by.get((index, when))


def seconds_it(entry, clock):
    """How many whole seconds `entry`'s driver has been it at race clock `clock`; None where not it or since when is not known."""
    return max(clock - entry.tagged_at, 0) // SECOND if entry.it and entry.tagged_at else None


TAG_SAMPLE = TagView(
    (
        TagDriver(1, 'Sunny Rider'),
        TagDriver(2, 'You', mine=True),
        TagDriver(3, 'Turbo Tina'),
        TagDriver(4, 'Rusty Bolt'),
        TagDriver(5, 'Lola Lane'),
        TagDriver(6, 'Max Power', True),
        TagDriver(7, 'Penny Pitstop', True, 2),
        TagDriver(8, 'Axel Grease', True, 1),
    ),
    left=760_000,
    last='Max Power',
    by='Penny Pitstop',
    fresh=True,
)
