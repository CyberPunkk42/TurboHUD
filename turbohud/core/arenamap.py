"""The Arena map (chosen by the user on 2026-12-31): an arena from above with every car, and who carries a flag. An arena is no walled
pitch (core.pitch): the capture the flag ones looked at are platforms, bridges and ramps over water, partly of TSU's ready-made
models, whose size is not in the level. So its floor is learnt from where the cars drive, as the track map is, and kept in
`arenas` beside the settings for the next event there. No Qt here; turbohud.hud.arenamap draws it."""

import hashlib
import json
import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path

from turbohud.core.pitch import Dot, Pitch, PitchMotion

log = logging.getLogger(__name__)

FOLDER = 'arenas'
CELL = 2.0  # the floor's squares, in the game's units (a car is some 4 long)
REACH = 3.0  # what a car drives over, round its middle
STEP = 15.0  # moved further than this between two reads it was put there, and drove nothing between
MOST = 60_000  # squares at the most: 490 by 490 units all driven
FAR = 2000 / CELL  # a square further from the game's middle than this is none
EVERY = 10_000  # the race clock (0.1 ms) between two redraws of a floor that grows: one second
SAVE_EVERY = 200_000  # and between two saves
ROUND = 10  # squares: the map's edges move by this much at a time, so it seldom changes its scale
LEAST = 40  # and it is never less than this wide

_AROUND = tuple((i, k) for i in range(-2, 3) for k in range(-2, 3) if math.hypot(i * CELL, k * CELL) <= REACH)
_FRAME = Pitch((0.0, 0.0), (0.0, 1.0), 0.0, ())  # x to the right and z up, as on the track map


@dataclass(frozen=True, eq=False)  # compared as the object it is: made anew only once the floor has grown
class Floor:
    runs: tuple  # ((z, first x, after the last x), ...) in squares
    bounds: tuple  # (x, z, x, z) in the game's units


@dataclass(frozen=True)
class ArenaView:
    floor: Floor | None
    cars: tuple = ()  # Dots, the player's last
    bounds: tuple = (-40.0, -40.0, 40.0, 40.0)


def on_the_ground(player):
    """Whether the car drives: not in a jump, nor falling off the arena. True where its wheels are not read."""
    grips = player.wheel_grips
    return grips is None or sum(1 for grip in grips if grip) >= 2


def runs_of(cells):
    found = []
    for z, x in sorted((z, x) for x, z in cells):
        if found and found[-1][0] == z and found[-1][2] == x:
            found[-1][2] = x + 1
        else:
            found.append([z, x, x + 1])
    return tuple(map(tuple, found))


def edges_of(runs):
    """The map's edges round `runs`, by steps of ROUND squares."""

    def side(low, high):
        low, high = math.floor(low / ROUND) * ROUND, math.ceil(high / ROUND) * ROUND
        more = max(LEAST - (high - low), 0) / 2
        return (low - more) * CELL, (high + more) * CELL

    left, right = side(min(run[1] for run in runs), max(run[2] for run in runs))
    foot, head = side(min(run[0] for run in runs), max(run[0] for run in runs) + 1)
    return left, foot, right, head


class ArenaMap:
    def __init__(self, folder=None):
        self.folder = Path(folder) / FOLDER if folder is not None else None  # None: not saved
        self.motion = PitchMotion()
        self._begin('')

    def _begin(self, track):
        self._track = track
        self._cells = set()
        self._last = {}  # {name: where it was read last, driving}
        self._clock = None
        self._drawn = self._saved = 0  # squares in `_floor`, and in the file
        self._drawn_at = self._saved_at = 0
        self._floor = None

    @property
    def has_arena(self):
        """Whether a floor is known now, so it can be learnt again."""
        return bool(self._cells)

    def relearn(self):
        """Forget the floor of the arena in view; it is learnt anew from now on."""
        if not self._cells:
            return False
        track = self._track
        self._begin(track)
        path = self._file()
        if path is not None:
            path.unlink(missing_ok=True)
        log.info('arena map: forgotten, to be learnt again')
        return True

    def update(self, state):
        """Learn from the read `state` (a LapState) of an arena event."""
        if state.on_a_track or state.arena == 'soccer':  # Soccer has the Pitch map
            if self._cells or self._track:
                self._save()
                self._begin('')
            return
        if state.track != self._track:
            self._save()
            self._begin(state.track)
            self._load()
        if state.clock == self._clock:
            return
        if self._clock is not None and state.clock < self._clock:  # another round, or a recording moved back
            self._last = {}
            self._drawn_at = self._saved_at = 0
        self._clock = state.clock
        now = {}
        for player in state.players:
            if player.position is None or player.estimated or not on_the_ground(player):
                continue
            now[player.name] = place = tuple(player.position)
            self._drive(self._last.get(player.name, place), place)
        self._last = now
        if len(self._cells) != self._drawn and (self._floor is None or state.clock - self._drawn_at >= EVERY):
            self._draw()
        if len(self._cells) > self._saved and state.clock - self._saved_at >= SAVE_EVERY:
            self._save()

    def _drive(self, start, end):
        long = math.dist(start, end)
        if long > STEP:
            start, long = end, 0.0
        steps = max(math.ceil(long / CELL), 1)
        for step in range(steps + 1):
            x = start[0] + (end[0] - start[0]) * step / steps
            z = start[1] + (end[1] - start[1]) * step / steps
            i, k = math.floor(x / CELL), math.floor(z / CELL)
            if abs(i) > FAR or abs(k) > FAR or len(self._cells) > MOST:
                return
            self._cells.update((i + di, k + dk) for di, dk in _AROUND)

    def _draw(self):
        runs = runs_of(self._cells)
        self._floor = Floor(runs, edges_of(runs))
        self._drawn, self._drawn_at = len(self._cells), self._clock or 0

    def view(self, state, now, flags=None):
        """The ArenaView at `now`, or None outside an arena event. `flags`: {name: the colour of the flag they carry}."""
        if self._floor is None or state.on_a_track or state.arena == 'soccer':
            return None
        shown = self.motion.view(
            _FRAME, state.players, (), state.followed, now, state.clock, flags=flags or {}
        )
        return ArenaView(self._floor, shown.cars, self._floor.bounds)

    def _file(self):
        if self.folder is None or not self._track:
            return None
        return self.folder / f'{hashlib.sha1(self._track.encode("utf-8")).hexdigest()[:16]}.json'

    def _load(self):
        path = self._file()
        if path is None:
            return
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            cells = set()
            for z, first, after in data['runs']:
                if not all(type(value) is int and abs(value) <= FAR + 3 for value in (z, first, after)):
                    return
                cells.update((x, z) for x in range(first, after))
        except (OSError, ValueError, KeyError, TypeError):
            return
        if cells and len(cells) <= 2 * MOST:
            self._cells = cells
            self._draw()
            self._saved = len(cells)
            log.info('arena map: learnt arena loaded (%s)', path.name)

    def _save(self):
        path = self._file()
        if path is None or len(self._cells) <= self._saved:
            return
        self._saved, self._saved_at = len(self._cells), self._clock or 0
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + '.tmp')
            temporary.write_text(json.dumps({'runs': runs_of(self._cells)}) + '\n', encoding='utf-8')
            os.replace(temporary, path)
        except OSError as error:
            log.warning('arena map: could not save the learnt arena: %s', error)


def _sample():
    """Two platforms with a bridge and a way round, for move mode."""
    cells = set()
    for left, foot, right, head in (
        (-30, -48, 30, -24),
        (-30, 24, 30, 48),
        (-8, -24, 8, 24),
        (-44, -40, -36, 40),
        (-44, -40, -30, -32),
        (-44, 32, -30, 40),
        (36, -40, 44, 40),
        (30, -40, 44, -32),
        (30, 32, 44, 40),
    ):
        cells.update((x, z) for x in range(left // 2, right // 2) for z in range(foot // 2, head // 2))
    runs = runs_of(cells)
    cars = tuple(
        Dot((x, z), (math.sin(math.radians(way)), math.cos(math.radians(way))), team, mine, flag)
        for x, z, way, team, mine, flag in (
            (-14, 38, 160, 2, False, ''),
            (12, 32, 200, 2, False, ''),
            (40, 6, 180, 1, False, '#FF3716'),
            (18, -36, 20, 1, False, ''),
            (-40, -12, 0, 2, False, '#007FFF'),
            (0, -10, 10, 1, True, ''),
        )
    )
    floor = Floor(runs, edges_of(runs))
    return ArenaView(floor, cars, floor.bounds)


ARENA_SAMPLE = _sample()
