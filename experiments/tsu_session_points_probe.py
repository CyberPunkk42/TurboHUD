"""Find where TSU keeps a session's points, for live cup standings (asked for by a player on 2026-12-11).

A TSU session can hold several events, its points added up over them. TSU's type information names the
likely places (read from its global-metadata.dat on 2026-12-11):

- TS.SessionStats: m_totalEventCount, m_finishedEventsCount, m_playerStats (one TS.PlayerSessionStats each)
- TS.PlayerSessionStats: m_totalPoints, m_rank, m_previousRank, m_lastPointsForgot, m_eventStats, m_player
- TS.PlayerEventStats: m_rank, m_lapRank, m_individualPoints, m_teamPoints (one per event)
- TS.EventPoints: position1 to position20, pointsForFastestLap, eventScoring (the points table)

This tool prints their numbers, so we learn whether they are filled in on the player's side (also online, as a
client), when the totals change, and how the points table reads. A session this game hosts it reaches through
TS.Services (found on 2026-12-11, experiments/README.md); without one it searches by class, where most hits
are false. It prints numbers and class names only, never a driver's name. It only reads.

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
STRAY_BELOW = 0x1000  # a "pointer" below this is no object (1 was seen in an unfilled SessionStats)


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
    """The objects in a List<> or an array (by its class name), or [] for anything else or unreadable (a session
    object not filled in yet can hold a stray small number where the list would be)."""
    if obj < STRAY_BELOW:
        return []
    try:
        return _items(il, obj)
    except (OSError, ReadError, UnicodeDecodeError):
        return []


def _items(il, obj):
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


def hosted(il):
    """(session stats, points table) of the session this game hosts, or (0, 0): found on the host's PC on
    2026-12-11 at TS.Services.sm_instance.m_activeServer.m_listener (a TS.HostSessionController), its
    m_sessionStats and m_currentEventSettings.race.points. A search by class finds mostly false hits (memory
    that holds the class's address but is no object), so this path comes first."""
    try:
        services = il.static_ref(il.find_class('TS', 'Services'), 'sm_instance')
        controller = il.ref(services, 'm_activeServer', 'm_listener')
    except (NotFound, OSError, ReadError):
        return 0, 0
    return session_of(il, controller)


def joined_controller(il):
    """The TS.ClientSessionController of a session this game joined, or 0. No static field leads to it (as a
    client Services.m_activeServer is null, 2026-12-11), so it is searched for by class and taken only where its
    m_client is a TS.Client whose m_listener is the controller itself: false hits cannot pass that."""
    try:
        klass = il.find_class('TS', 'ClientSessionController')
    except NotFound:
        return 0
    for hit in il.memory.find_pointers(klass):
        try:
            if il.class_name(hit) != 'TS.ClientSessionController':
                continue
            client = ref(il, hit, 'm_client')
            if client >= STRAY_BELOW and ref(il, client, 'm_listener') == hit:
                return hit
        except (OSError, ReadError, UnicodeDecodeError):
            continue
    return 0


def session_of(il, controller):
    """(session stats, points table) of a session controller, host's or client's (the same fields)."""
    session = ref(il, controller, 'm_sessionStats')
    try:
        table = il.ref(controller, 'm_currentEventSettings', 'race', 'points')
    except (NotFound, OSError, ReadError):
        table = 0
    return session, table


def show_session(il, session):
    print(f'\n== TS.{SESSION} at {session:#x}')
    print('  ' + shown(simple_fields(il, session)))
    players = items(il, ref(il, session, 'm_playerStats'))
    print(f'  m_playerStats: {len(players)}')
    for number, stats in enumerate(players, 1):
        print(f'  [{number}] {player_line(il, stats)}')
        for event, per_event in enumerate(items(il, ref(il, stats, 'm_eventStats')), 1):
            print(f'        event {event}: {shown(simple_fields(il, per_event))}')


def dump(il):
    session, table = hosted(il)
    if session:
        print('The session this game hosts (Services.m_activeServer.m_listener):')
        show_session(il, session)
        if table:
            print(f'\n== its points table, TS.{POINTS} at {table:#x}')
            print('  ' + shown(simple_fields(il, table)))
        return
    controller = joined_controller(il)
    if controller:
        session, table = session_of(il, controller)
        print(f'The session this game joined (TS.ClientSessionController at {controller:#x}):')
        if session >= STRAY_BELOW:
            show_session(il, session)
        else:
            print('  no m_sessionStats')
        if table:
            print(f'\n== its points table, TS.{POINTS} at {table:#x}')
            print('  ' + shown(simple_fields(il, table)))
        return
    print(
        'No hosted or joined session: searching by class (most hits are false: memory that only holds the class '
        'address)'
    )
    for session in instances(il, SESSION):
        show_session(il, session)
    for table in instances(il, POINTS):
        print(f'\n== TS.{POINTS} at {table:#x}')
        print('  ' + shown(simple_fields(il, table)))
    for name in (PLAYER, EVENT):  # also those no SessionStats led to (a client's own copy, say)
        for obj in instances(il, name):
            print(f'  TS.{name} at {obj:#x}: {shown(simple_fields(il, obj))}')


def watch(il, cache):
    """A line every WATCH_EVERY seconds: the session's event count and each driver's total, rank and points of
    the event, to see when they change. Follows the hosted session, found again each time."""
    print(
        'per driver: total/rank (points of their last event); then the points table when it changes',
        flush=True,
    )
    last_table = None
    joined = 0  # a client's session controller, kept between lines (finding it is a search)
    while True:
        cache.clear()  # fresh values each time, not the pages read before
        session, table = hosted(il)
        if not session:
            if joined and il.class_name(joined) != 'TS.ClientSessionController':
                joined = 0
            joined = joined or joined_controller(il)
            session, table = session_of(il, joined) if joined else (0, 0)
        if session < STRAY_BELOW:
            print(f'{time.strftime("%H:%M:%S")}  no session found', flush=True)
            time.sleep(WATCH_EVERY)
            continue
        table_line = shown(simple_fields(il, table)) if table else 'no points table'
        if table_line != last_table:
            print(f'{time.strftime("%H:%M:%S")}  points: {table_line}', flush=True)
            last_table = table_line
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
