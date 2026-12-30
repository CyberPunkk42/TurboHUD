"""The laps to race against: the best lap on a track is kept from one event to the next, so the delta can compare with it (asked for by
the user on 2026-12-31: to hotlap against another best time than the session's). For each track and car, in `bestlaps` beside the
settings: the player's own best, and the fastest TurboHUD has seen there by anyone, recordings watched included. A lap is only its
times, from its start to each checkpoint and to the line: no name, no way driven. No Qt here."""

import itertools
import json
import logging
import os
from pathlib import Path

from turbohud.core.trackmap import NO_CHECKPOINT, track_key

log = logging.getLogger(__name__)

FOLDER = 'bestlaps'
OWN, ANYONE = 'own', 'anyone'  # the two laps kept
SESSION, SAVED, EVENT, RECORD = 'session', 'saved', 'event', 'record'
AGAINST = {  # what the delta compares with (Settings.delta_against): key -> (name, what it is, its word after the number)
    SESSION: ('My best here', 'Your best lap of this event', 'best'),
    SAVED: (
        'My saved best',
        'Your best lap ever on this track with this car, kept from event to event',
        'PB',
    ),
    EVENT: ('Event\'s fastest', 'The fastest lap of anyone in this event', 'top'),
    RECORD: (
        'Fastest saved',
        'The fastest lap TurboHUD has seen on this track with this car, by anyone, also in a recording you watched',
        'rec',
    ),
}
KEPT = {SAVED: OWN, RECORD: ANYONE}
BACK = 10_000  # the race clock this far back (0.1 ms): another event, or a recording moved back
LONGEST = 24 * 3600 * 10_000  # a lap of a saved file longer than this is not one


def against_value(value):
    return value if isinstance(value, str) and value in AGAINST else SESSION


def whole_lap(checkpoints, index, count):
    """Lap `index` as its times from its start to each of the track's `count` checkpoints and to the line, or None: not at its
    end yet, or a checkpoint missed."""
    if index + 1 >= len(checkpoints) or not checkpoints[index + 1] or len(checkpoints[index]) != count:
        return None
    passed = (*checkpoints[index], checkpoints[index + 1][0])
    if (
        NO_CHECKPOINT in passed
        or any(a > b for a, b in itertools.pairwise(passed))
        or passed[-1] <= passed[0]
    ):
        return None
    return tuple(time - passed[0] for time in passed)


def _faster(lap, than):
    return lap is not None and (than is None or lap[-1] < than[-1])


class SavedLaps:
    def __init__(self, folder=None):
        self.folder = Path(folder) / FOLDER if folder is not None else None  # None: not saved
        self._gates = None
        self._kept = {}  # {car: {OWN or ANYONE: lap}} of the track
        self._car = ''  # the player's (or the watched driver's)
        self._state = None  # the read looked at last
        self._again()

    def _again(self):
        """Another event, or a recording moved back: its laps are looked at from the first."""
        self._clock = 0
        self._looked = {}  # {name: laps looked at}
        self._event = None  # the event's fastest lap
        self._from = 0  # laps begun before this race clock count no more (forget)

    def update(self, state):
        """Look at the laps that ended since the last look at a read `state` (a LapState)."""
        if state is self._state:
            return
        self._state = state
        if not state.on_a_track or not state.gates:
            return
        if state.gates != self._gates:
            self._gates = state.gates
            self._kept = self._load()
            self._again()
        elif state.clock < self._clock - BACK:
            self._again()
        self._clock = state.clock
        better = False
        for player in state.players:
            if player.local:
                self._car = player.car
            looked = self._looked.get(player.name, 0)
            if player.laps_completed < looked:
                looked = 0
            while looked < player.laps_completed:
                if looked + 1 >= len(player.checkpoints) or not player.checkpoints[looked + 1]:
                    break  # its end is written a moment later
                lap = whole_lap(player.checkpoints, looked, len(state.gates))
                if lap is not None and player.checkpoints[looked][0] >= self._from:
                    better |= self._take(lap, player, state)
                looked += 1
            self._looked[player.name] = looked
        if better:
            self._save()

    def _take(self, lap, player, state):
        """Whether `lap` is a better one to keep."""
        if _faster(lap, self._event):
            self._event = lap
        kept, better = self._kept.setdefault(player.car, {}), False
        if _faster(lap, kept.get(ANYONE)):
            kept[ANYONE], better = lap, True
        if player.local and not state.replay and not state.spectating and _faster(lap, kept.get(OWN)):
            kept[OWN], better = lap, True
        return better

    def lap(self, against):
        """The lap the delta compares with under the choice `against`, or None: the event's own best then."""
        if self._state is None or not self._state.on_a_track or self._state.gates != self._gates:
            return None
        if against == EVENT:
            return self._event
        return self._kept.get(self._car, {}).get(KEPT.get(against))

    def forget(self, against):
        """Forget the lap kept under `against` on this track with this car, for one that was no real lap; those driven until now do
        not come back in its place."""
        kept = self._kept.get(self._car, {})
        if kept.pop(KEPT.get(against), None) is None:
            return False
        self._from = self._clock
        self._save()
        log.info('saved laps: one forgotten (%s)', against)
        return True

    def _file(self):
        return self.folder / f'{track_key(self._gates)}.json' if self.folder is not None else None

    def _load(self):
        path = self._file()
        if path is None:
            return {}
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            found = {}
            for car, laps in data['cars'].items():
                for which in (OWN, ANYONE):
                    lap = laps.get(which)
                    if self._right(lap):
                        found.setdefault(car, {})[which] = tuple(lap)
            return found
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}

    def _right(self, lap):
        return (
            isinstance(lap, list)
            and len(lap) == len(self._gates) + 1
            and all(type(time) is int for time in lap)
            and lap[0] == 0 < lap[-1] < LONGEST
            and all(a <= b for a, b in itertools.pairwise(lap))
        )

    def _save(self):
        path = self._file()
        if path is None:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + '.tmp')
            temporary.write_text(json.dumps({'cars': self._kept}) + '\n', encoding='utf-8')
            os.replace(temporary, path)
        except OSError as error:
            log.warning('saved laps: could not save: %s', error)
