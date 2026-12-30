"""The Rockets sections (asked for by the user on 2026-12-22, for any event with them; the four looks, each a section of its
own to combine, on 2026-12-23): when the player's car can boost or shoot next, and how many it has left. TSU keeps them in
the event's TS.Weapons, one TS.PlayerWeapons a car (read by race.LapReader._rockets; probed live on 2026-12-23): one
loading time for boosters and rockets together. What they do comes from the event's TS.WeaponsSettings (the user, 2026-12-30:
"make it also clear what is being used"): boosters push the own car on, lift it, or both; missiles do damage or only push,
and fly forwards or backwards. Front and rear missiles are one supply. Times in 0.1 ms, as the race's clock. No Qt here; turbohud.hud.rockets
draws them."""

import math
from dataclasses import dataclass

UNLIMITED = (
    15  # TSU's own mark for no limit (PlayerWeapons.UnlimitedAmount); an event's limit is 14 at the most
)
SECOND = 10_000  # the race clock's units in a second
STEP = 0.05  # the seconds left change by this much at a time: drawn no more often than an eye sees

FRONT, REAR, BOOST = 0, 1, 2  # TS.MissileType
LOOKS = {  # the Rockets panel's, for the player to choose (Settings.rockets_look): key -> (name, what it is)
    'lines': ('Lines', 'A line for each kind, with its name and how many are left'),
    'tiles': ('Tiles', 'A tile for each kind, side by side'),
    'compact': ('Compact', 'The kind selected large, the others small beside it'),
}
DEFAULT_LOOK = 'lines'
WORDS = {
    'boost': 'BOOST',
    'jump': 'JUMP',
    'both': 'BOOST + JUMP',
    'damage': 'DAMAGE',
    'push': 'PUSH',
    'missile': 'MISSILE',  # what it does is not read
}

SECTIONS = ('rocketpanel', 'rocketdial', 'rocketrack', 'rocketbar')  # the four, by their look


@dataclass(frozen=True)
class Load:
    """Of the boosters, or of the rockets to shoot."""

    left: int  # UNLIMITED: no limit
    most: int = 0  # what the event gives; 0: not known

    @property
    def unlimited(self):
        return self.left == UNLIMITED

    @property
    def slots(self):
        """How many places the rack has for them."""
        return 1 if self.unlimited else max(self.left, 0 if self.most == UNLIMITED else self.most, 1)


@dataclass(frozen=True)
class Facts:
    """What the event's boosters and missiles do, and which kinds the player's car has."""

    damage: int | None = None  # percent of a car's health a hit takes; 0: it only pushes; None: not read
    jump: bool = False  # a booster lifts the car
    pushes: bool = True  # and pushes it on
    types: tuple = ()  # the kinds the car has (FRONT, REAR, BOOST), as TSU orders them; (): not read
    selected: int = 0  # which of them the next launch is

    @property
    def booster(self):
        return ('both' if self.pushes else 'jump') if self.jump else 'boost'

    @property
    def missile(self):
        return 'missile' if self.damage is None else 'damage' if self.damage > 0 else 'push'


@dataclass(frozen=True)
class Kind:
    """One of the kinds the car has, as the sections show it."""

    load: Load
    sign: str  # a key of WORDS
    rear: bool = False
    selected: bool = True

    @property
    def booster(self):
        return self.sign in ('boost', 'jump', 'both')

    @property
    def word(self):
        return WORDS[self.sign] + (' REAR' if self.rear else '')


@dataclass(frozen=True)
class Rockets:
    """TSU's numbers of the player's car at one read."""

    boosters: Load | None  # None: the event has none
    shots: Load | None
    ready_at: int  # on the race's clock
    loading: int  # how long a load takes
    facts: Facts = Facts()

    def at(self, clock):
        """The RocketsView at `clock`."""
        wait = max(self.ready_at - clock, 0) / SECOND
        return RocketsView(
            self.boosters,
            self.shots,
            round(math.ceil(wait / STEP) * STEP, 2),
            self.loading / SECOND,
            self.facts,
        )

    @property
    def text(self):
        """What the event has, in a line: "Boosters: jump, 5 each  ·  Missiles: damage 50%, no limit"."""
        said = []
        if self.boosters:
            does = {'boost': 'boost', 'jump': 'jump', 'both': 'boost and jump'}[self.facts.booster]
            said.append(f'Boosters: {does}, {_each(self.boosters)}')
        if self.shots:
            does = {'damage': f'damage {self.facts.damage}%, ', 'push': 'push only, ', 'missile': ''}
            rear, front = REAR in self.facts.types, FRONT in self.facts.types
            name = 'Front and rear missiles' if rear and front else 'Rear missiles' if rear else 'Missiles'
            said.append(f'{name}: {does[self.facts.missile]}{_each(self.shots)}')
        return '  ·  '.join(said)


@dataclass(frozen=True)
class RocketsView:
    boosters: Load | None
    shots: Load | None
    wait: float = 0.0  # seconds until the next can go
    loading: float = 4.0
    facts: Facts = Facts()

    @property
    def kinds(self):
        """The Kinds the car has: boosters, then the missiles to the front, then those to the rear."""
        facts = self.facts
        chosen = facts.types[facts.selected] if facts.selected < len(facts.types) else None
        found = []
        if self.boosters:
            found.append((BOOST, self.boosters, facts.booster))
        if self.shots:
            to = [way for way in (FRONT, REAR) if way in facts.types] or [FRONT]
            found += [(way, self.shots, facts.missile) for way in to]
        if chosen not in {kind for kind, _load, _sign in found}:
            chosen = found[0][0] if found else None
        return tuple(Kind(load, sign, kind == REAR, kind == chosen) for kind, load, sign in found)

    @property
    def main(self):
        """The Kind the next launch is."""
        return next(kind for kind in self.kinds if kind.selected)

    @property
    def supplies(self):
        """The Kinds with front and rear missiles as one, as they are one supply: the way selected, else the front."""
        kinds = self.kinds
        missiles = [kind for kind in kinds if not kind.booster]
        shown = next((kind for kind in missiles if kind.selected), missiles[0] if missiles else None)
        return tuple(kind for kind in kinds if kind.booster or kind is shown)

    @property
    def empty(self):
        return all(kind.load.left <= 0 for kind in self.kinds)

    @property
    def ready(self):
        return not self.empty and self.wait <= 0

    @property
    def share(self):
        """How far it is loaded, 0 to 1. Longer than one load (after a goal) it stands at 0 until the load begins."""
        if self.empty:
            return 0.0
        if self.wait <= 0:
            return 1.0
        return min(max(1 - self.wait / self.loading, 0.0), 1.0) if self.loading > 0 else 0.0

    @property
    def word(self):
        """READY, EMPTY, or the seconds left, never 0.0 while it still loads."""
        if self.empty:
            return 'EMPTY'
        return 'READY' if self.ready else f'{math.ceil(round(self.wait * 10, 3)) / 10:.1f}'


ROCKETS_SAMPLE = RocketsView(Load(3, 5), Load(4, 5), 1.4, facts=Facts(50, types=(FRONT, BOOST)))


def _each(load):
    return 'no limit' if UNLIMITED in (load.left, load.most) else f'{load.most or load.left} each'


def look_value(value):
    return value if isinstance(value, str) and value in LOOKS else DEFAULT_LOOK


class RocketsNews:
    """Says what an event has (Rockets.text) once as it begins, or as the player comes to it."""

    AWAY = 3.0  # seconds without rockets before the next are another event's: a camera on its way reads none

    def __init__(self):
        self._told = False
        self._away_since = None

    def due(self, rockets, now, clear=True):
        """The text to say now, or ''. `clear`: it may be said; else it waits."""
        if rockets is None:
            if self._away_since is None:
                self._away_since = now
            elif now - self._away_since >= self.AWAY:
                self._told = False
            return ''
        self._away_since = None
        if self._told or not clear:
            return ''
        self._told = True
        return rockets.text
