"""Each driver's sectors in a hotlapping event, for the Standings' Sectors column (chosen by the user on 2026-12-31, from the Cockpit
pictures): one bar a sector, coloured as My laps' (race.lap_sectors): purple the fastest of anyone, green the driver's own best, dark
yellow slower, None still to come. The lap being driven once its first sector is done, until then the lap before. No Qt here."""

from turbohud.core.race import (
    PERSONAL_BEST_COLOR,
    SECTOR_SLOW_COLOR,
    SESSION_BEST_COLOR,
    _sector_times,
    sector_starts,
)


class _Driver:
    """A driver's finished laps, each looked at once: a session can have hundreds of them."""

    def __init__(self, first):
        self.first = first  # their first lap's first checkpoints: another session has others
        self.laps = []  # _sector_times of each finished lap
        self.bests = []  # the best (time, end) of each sector up to and with that lap


def _better(a, b):
    return b if a is None else a if b is None else min(a, b)


class HotlapSectors:
    def __init__(self):
        self.reset()

    def reset(self):
        self.colours = {}  # {name: (colour or None, ...)} of the last look
        self._drivers = {}
        self._starts = ()
        self._seen = None  # the read looked at last: the HUD draws more often than TSU is read

    def update(self, state):
        """Look at the read `state` (a LapState); {} outside a hotlapping event."""
        if state is self._seen:
            return self.colours
        starts = sector_starts(len(state.gates), state.sector_lines) if state.gates else ()
        if not state.hotlapping or not state.on_a_track or not starts:
            if self.colours or self._drivers:
                self.reset()
            self._seen = state
            return self.colours
        if starts != self._starts:
            self.reset()
            self._starts = starts
        self._seen = state
        players = [player for player in state.players if player.name]
        self._drivers = {player.name: self._driver(player, starts) for player in players}
        now = {}  # name -> the sectors of the lap being driven
        for player in players:
            done = player.laps_completed
            driving = not player.finished and done < len(player.checkpoints)
            now[player.name] = (
                _sector_times(player.checkpoints, done, starts) if driving else [None] * len(starts)
            )
        fastest = [
            sorted(
                (best, name)
                for name in now
                if (best := _better(now[name][number], self._best(name, number))) is not None
            )[:2]
            for number in range(len(starts))
        ]
        self.colours = {name: self._row(name, mine, fastest) for name, mine in now.items()}
        return self.colours

    def _best(self, name, number, before=0):
        """The best of sector `number` in the finished laps but the last `before`."""
        bests = self._drivers[name].bests
        return bests[-1 - before][number] if len(bests) > before else None

    def _driver(self, player, starts):
        laps, done = player.checkpoints, min(player.laps_completed, len(player.checkpoints))
        first = laps[0][:1] if laps else ()
        known = self._drivers.get(player.name)
        if known is None or known.first != first or len(known.laps) > done:
            known = _Driver(first)
        # The last of them again: its end, the next lap's start, can be written a moment later.
        for index in range(max(len(known.laps) - 1, 0), done):
            del known.laps[index:], known.bests[index:]
            lap = _sector_times(laps, index, starts)
            before = known.bests[-1] if known.bests else [None] * len(starts)
            known.laps.append(lap)
            known.bests.append([_better(a, b) for a, b in zip(before, lap)])
        return known

    def _row(self, name, mine, fastest):
        laps = self._drivers[name].laps
        before = 0
        if not any(mine) and laps:
            mine, before = laps[-1], 1
        colours = []
        for number, sector in enumerate(mine):
            if sector is None:
                colours.append(None)
                continue
            earlier = self._best(name, number, before)
            if earlier is not None and sector[0] >= earlier[0]:
                colours.append(SECTOR_SLOW_COLOR)
                continue
            other = next((best for best, who in fastest[number] if who != name), None)
            colours.append(
                PERSONAL_BEST_COLOR if other is not None and other < sector else SESSION_BEST_COLOR
            )
        return tuple(colours)
