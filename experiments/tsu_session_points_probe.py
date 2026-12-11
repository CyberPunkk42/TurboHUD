"""Find where TSU keeps a session's points, for live cup standings (asked for by a player on 2026-12-11).

A TSU session can hold several events, its points added up over them. TSU's type information names the
likely places (read from its global-metadata.dat on 2026-12-11):

- TS.SessionStats: m_totalEventCount, m_finishedEventsCount, m_playerStats (one TS.PlayerSessionStats each)
- TS.PlayerSessionStats: m_totalPoints, m_rank, m_previousRank, m_lastPointsForgot, m_eventStats, m_player
- TS.PlayerEventStats: m_rank, m_lapRank, m_individualPoints, m_teamPoints (one per event)
- TS.EventPoints: position1 to position20, pointsForFastestLap, eventScoring (the points table)

This tool finds those objects in the running game by their class and prints their numbers, so we learn
whether they are filled in on the player's side (also online, as a client), when the totals change (as
each driver finishes, or only once the event is over), and how the points table reads. It prints numbers
and class names only, never a driver's name. It only reads.

Windows, TSU running, in a session of several events (an offline one set up with 3 or more events will
do; online is worth a second try):

    .buildtools\\venv\\Scripts\\python.exe -B experiments\\tsu_session_points_probe.py > points.txt
    .buildtools\\venv\\Scripts\\python.exe -B experiments\\tsu_session_points_probe.py --watch > watch.txt

Run it once during an event and once between events; --watch prints a line every 2 seconds (Ctrl+C
ends it), best run across a finish. On Linux it reads through the memory probe (TSU started with the
launch option, User Guide section 9); the Mac is not supported yet.
"""

import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.il2cpp import ARRAY_DATA, ARRAY_LENGTH, SIMPLE_TYPES, NotFound, ReadError

SESSION, PLAYER, EVENT, POINTS = 'SessionStats', 'PlayerSessionStats', 'PlayerEventStats', 'EventPoints'
HITS_MOST = 8  # objects of one class shown at most
ITEMS_MOST = 40  # items of one list or array followed at most
WATCH_EVERY = 2.0  # seconds between --watch lines


def connect():
    """(il2cpp, the page cache) on the running TSU."""
    if sys.platform == 'win32':
        from turbohud.tsu.winmemory import connect as connect_here
    elif sys.platform.startswith('linux'):
        from turbohud.tsu.client import connect as connect_here
    else:
        raise OSError('this probe reads TSU on Windows and Linux only for now')
    cached, _connection = connect_here()
    return cached.reader.il, cached.cache


def simple_fields(il, obj):
    """{name: number} of the object's simple fields (no strings: nothing that could be a name)."""
    found = {}
    for name, offset, is_static, code in il.field_list(il.memory.u64(obj)):
        if is_static or code not in SIMPLE_TYPES:
            continue
        fmt = SIMPLE_TYPES[code][1]
        try:
            found[name] = struct.unpack(fmt, il.memory.read(obj + offset, struct.calcsize(fmt)))[0]
        except (OSError, ReadError):
            found[name] = '?'
    return found


def shown(fields, names=None):
    picked = fields if names is None else {name: fields[name] for name in names if name in fields}
    return '  '.join(
        f'{name}={value:.3f}' if isinstance(value, float) else f'{name}={value}'
        for name, value in picked.items()
    )


def items(il, obj):
    """The objects in a List<> or an array (by its class name), or [] for anything else."""
    if not obj:
        return []
    name = il.class_name(obj)
    if name.endswith('[]'):
        size = il.memory.i32(obj + ARRAY_LENGTH)
        if not 0 <= size <= ITEMS_MOST:
            return []
        return (
            [v for v in struct.unpack(f'<{size}Q', il.memory.read(obj + ARRAY_DATA, 8 * size)) if v]
            if size
            else []
        )
    if 'List' in name:
        return [v for v in il.list_items(obj) if v][:ITEMS_MOST]
    return []


def ref(il, obj, name):
    try:
        return il.memory.u64(obj + il.offset(obj, name))
    except NotFound:
        return 0


def instances(il, name):
    """Addresses of live TS.<name> objects: memory that holds the class record's address, checked by reading the
    object's class name back."""
    try:
        klass = il.find_class('TS', name)
    except NotFound:
        print(f'TS.{name}: not loaded yet')
        return []
    found = []
    for hit in il.memory.find_pointers(klass):
        try:
            if il.class_name(hit) == f'TS.{name}':
                found.append(hit)
        except (OSError, ReadError, UnicodeDecodeError):
            continue
        if len(found) >= HITS_MOST:
            break
    print(f'TS.{name}: {len(found)} found', flush=True)
    return found


def player_line(il, stats):
    """One driver's session numbers, and the event they belong to (as an index, never a name)."""
    player = ref(il, stats, 'm_player')
    who = '-'
    if player:
        try:
            who = il.class_name(player)
            index = simple_fields(il, player).get('m_playerIndex')
            if index is not None:
                who += f' #{index}'
        except (OSError, ReadError, UnicodeDecodeError):
            who = '?'
    return f'{shown(simple_fields(il, stats))}  player: {who}'


def dump(il):
    for session in instances(il, SESSION):
        print(f'\n== TS.{SESSION} at {session:#x}')
        print('  ' + shown(simple_fields(il, session)))
        players = items(il, ref(il, session, 'm_playerStats'))
        print(f'  m_playerStats: {len(players)}')
        for number, stats in enumerate(players, 1):
            print(f'  [{number}] {player_line(il, stats)}')
            for event, per_event in enumerate(items(il, ref(il, stats, 'm_eventStats')), 1):
                print(f'        event {event}: {shown(simple_fields(il, per_event))}')
    for table in instances(il, POINTS):
        print(f'\n== TS.{POINTS} at {table:#x}')
        print('  ' + shown(simple_fields(il, table)))
    for name in (PLAYER, EVENT):  # also those no SessionStats led to (a client's own copy, say)
        for obj in instances(il, name):
            print(f'  TS.{name} at {obj:#x}: {shown(simple_fields(il, obj))}')


def watch(il, cache):
    """A line every WATCH_EVERY seconds: the session's event count and each driver's total, rank and points of
    the event, to see when they change."""
    sessions = instances(il, SESSION)
    if not sessions:
        print('No TS.SessionStats yet: start a session and try again.')
        return
    session = sessions[0]
    print(f'watching TS.{SESSION} at {session:#x}; per driver: total/rank (event points)', flush=True)
    while True:
        cache.clear()  # fresh values each time, not the pages read before
        head = shown(simple_fields(il, session), ('m_totalEventCount', 'm_finishedEventsCount'))
        parts = []
        for stats in items(il, ref(il, session, 'm_playerStats')):
            numbers = simple_fields(il, stats)
            events = items(il, ref(il, stats, 'm_eventStats'))
            last = simple_fields(il, events[-1]).get('m_individualPoints', '-') if events else '-'
            parts.append(f'{numbers.get("m_totalPoints", "?")}/{numbers.get("m_rank", "?")} ({last})')
        print(f'{time.strftime("%H:%M:%S")}  {head}  ' + '  '.join(parts), flush=True)
        time.sleep(WATCH_EVERY)


def main(argv):
    try:
        il, cache = connect()
    except NotFound as error:
        print(f'TSU is still starting ({error}). Try again in a moment.')
        return 1
    except OSError as error:
        print(f'TSU could not be read: {error}')
        return 1
    try:
        watch(il, cache) if argv == ['--watch'] else dump(il)
    except NotFound as error:
        print(f'Not found: {error}')
        return 1
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        pass
