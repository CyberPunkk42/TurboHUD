"""The Arena standings' event columns (asked for by the user on 2026-12-31): what counts in the arena event under way, for
every driver, in the place of the Best and Last lap, which no arena event has. Soccer: goals and assists; a deathmatch:
wrecks, hits and health; a King of the hill: the time on it and wrecks ... The events' own sections stay as they are.

The numbers are those of TSU's ranking of the event (core.eventpoints.RANKINGS), read by race.LapReader._event_counts.
The Collector's and an infiltration's fields are from the game's metadata only, not seen live yet. No Qt here."""

from dataclasses import dataclass

EVENT = 'event'  # the column's name (settings.LAP_COLUMNS): the event's columns
EVENT_FIRST = 'event_first'  # in the narrow view: only the first of them (settings.standings_columns)
SECOND = 10_000  # TSU's times are in 0.1 ms

# A kind of event -> (the two headings, the ranking entry's fields they come from).
COLUMNS = {
    'soccer': (('Goals', 'Assists'), ('m_goals', 'm_assists')),
    'hill': (('On hill', 'Wrecks'), ('m_totalOnHillTime', 'm_kills')),
    'tag': (('Tagged', 'State'), ('m_taggedOthersCount', 'm_currentlyTagged')),
    'sumo': (('Wrecks', 'Out'), ('m_kills', 'm_permanentDeathTime')),
    'deathmatch': (('Wrecks', 'Hits'), ('m_kills', 'm_weaponHits')),
    'teamdeathmatch': (('Wrecks', 'Hits'), ('m_kills', 'm_weaponHits')),
    'ctf': (('Flags', 'Wrecks'), ('m_multiRoundCapturesOrInfiltrations', 'm_kills')),
    'infiltration': (('Infiltr.', 'Wrecks'), ('m_multiRoundCapturesOrInfiltrations', 'm_kills')),
    'collector': (('Items', 'Time'), ('m_itemsCollected', 'm_time')),
}
HEALTH = 'Health'  # a third column before them, only in these: it gets room only there (race.StandingsRoom)
HEALTH_KINDS = ('deathmatch', 'teamdeathmatch')
LIT_FIELDS = {'hill': 'm_currentlyOnHill'}  # who is on the hill now: their time lit
OUT_FIELDS = {kind: 'm_permanentDeathTime' for kind in ('sumo', *HEALTH_KINDS)}  # above 0: out for good

OUT_COLOUR = '#8d929b'  # the name of a driver out of the event, but for the player's own
IT_COLOUR = '#ff8c1a'  # who is it: the orange of a penalty
# For the box's room, whatever the event: in the sample's first rows, the headings that are the widest in one font or another (with
# 'Infiltr.' alone a name was cut in Sumo on Linux, 2026-12-31), and in the rest the widest time.
ROOM = (('Wrecks', 'Wrecks'), ('Infiltr.', 'Assists'), ('Tagged', '00:00'))
ROOM_BELOW = ('00:00', '00:00')
HEALTH_ROOM = (HEALTH, '100%')


@dataclass(frozen=True)
class EventCounts:
    """What a driver's event columns show; None: not read."""

    kind: str  # settings.ARENA_MODES
    first: int | None = None
    second: int | None = None
    health: float | None = None  # 0 to 1; only in HEALTH_KINDS, and only with damage on
    lit: bool = False  # on the hill now
    out: bool = False  # out for good


def has_event_columns(columns):
    """Whether a list showing `columns` has the event's: in the lap columns' place, so never beside those."""
    return (EVENT in columns or EVENT_FIRST in columns) and not {'best', 'current'} & set(columns)


def headings(kind):
    """The two columns' headings in an event of `kind`; None where it has none."""
    return COLUMNS[kind][0] if kind in COLUMNS else None


def clock_text(time):
    """'1:02', by whole seconds."""
    seconds = max(int(time), 0) // SECOND
    return f'{seconds // 60}:{seconds % 60:02d}'


def cells(counts):
    """((text, colour), (text, colour)) of a driver's two columns, colours as a Row takes them."""
    kind, first, second = counts.kind, counts.first, counts.second
    one = '-' if first is None else str(first)
    two = '-' if second is None else str(second)
    one_colour = two_colour = 'text'
    if kind == 'hill' and first is not None:
        one = clock_text(first)
        one_colour = 'ahead' if counts.lit else 'text'
    elif kind == 'tag' and second is not None:
        two, two_colour = ('IT', IT_COLOUR) if second else ('free', 'text')
    elif kind == 'sumo':
        two = clock_text(second) if counts.out and second is not None else 'in'
    elif kind == 'collector' and second is not None:
        two = clock_text(second) if second > 0 else '-'
    return (one, one_colour), (two, two_colour)


def health_text(counts):
    """A driver's Health column: '75%', OUT once out for good, '-' where not read."""
    if counts.out:
        return 'OUT'
    return '-' if counts.health is None else f'{round(counts.health * 100)}%'
