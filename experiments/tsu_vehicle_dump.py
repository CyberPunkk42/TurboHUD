"""Show the local car's state from TSU's memory, to find fuel, tire wear and speed (Linux and Windows).

From the game's type information: the local TS.EventPlayer has `m_vehicle` (TS.Vehicle),
whose `m_state` (TS.VehicleState) has fuelConsumption, tireWear and hitPoints, and whose
`m_stateUpdater` (TS.CarStateUpdater) has m_forwardSpeed and other driving values. Their
types and units are what this tool is for.

Start TSU from Steam with the launch option (see turbohud/tsu/probe.py), start a race
(with fuel and tire wear on, if the event allows), then:

    python3 -B experiments/tsu_vehicle_dump.py          # every simple field once
    python3 -B experiments/tsu_vehicle_dump.py --watch  # the likely ones, twice a second
    python3 -B experiments/tsu_vehicle_dump.py --pit    # a pit stop, 10 times a second

--pit (asked for by the user on 2026-12-12: the fuel and tire gauges to refill in the pits as TSU's own do)
first prints every simple field of the car's settings objects (m_fuelSettings and the others whose name ends in
Settings: the refuel and tire change times, fuelPerEvenPitTick, ...), then a line every 0.1 s: seconds, inPit,
inPitArea, speed, fuelConsumption, tireWear and tireCompoundAndChangeTicks (raw, and its ticks without the
compound bits). Drive into the pits with fuel used and worn tires, stop, wait for TSU to finish, drive out;
Ctrl+C ends it. Once offline, and once online as a client if you can. On Windows:

    .buildtools\\venv\\Scripts\\python.exe -B experiments\\tsu_vehicle_dump.py --pit > pit.txt

Numbers only, no names. Only reads.
"""

import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.il2cpp import SIMPLE_TYPES, TYPE_VALUETYPE, NotFound, ReadError

COMPOUND_BITS = 2  # TS.TireWearSettings.BitsForTireCompound: the compound under the change's ticks
PIT_EVERY = 0.1  # seconds between --pit lines
PIT_FIELDS = [
    ('updater', 'inPit'),
    ('state', 'inPitArea'),
    ('updater', 'm_forwardSpeed'),
    ('state', 'fuelConsumption'),
    ('state', 'tireWear'),
    ('state', 'tireCompoundAndChangeTicks'),
]


def connect():
    """(race reader, connection) on the running TSU: on Windows straight, on Linux through the memory probe."""
    if sys.platform == 'win32':
        from turbohud.tsu.winmemory import connect as connect_here

        cached, connection = connect_here()
        return cached.reader, connection
    from turbohud.tsu.client import connect as connect_here

    return connect_here()


# (object, field) pairs to watch while driving.
WATCH = [
    ('state', 'fuelConsumption'),
    ('state', 'tireWear'),
    ('state', 'hitPoints'),
    ('updater', 'm_forwardSpeed'),
    ('updater', 'm_speedOnFrontSurface'),
    ('updater', 'm_oldSpeed3d'),
    ('updater', 'inPit'),
]


def value(il, obj, offset, code):
    """A field's value as text: simple types as numbers, structs as three floats."""
    if code in SIMPLE_TYPES:
        _name, fmt = SIMPLE_TYPES[code]
        number = struct.unpack(fmt, il.memory.read(obj + offset, struct.calcsize(fmt)))[0]
        return f'{number:.4f}' if isinstance(number, float) else str(number)
    if code == TYPE_VALUETYPE:
        x, y, z = struct.unpack('<3f', il.memory.read(obj + offset, 12))
        return f'({x:.3f}, {y:.3f}, {z:.3f})?'
    return None


def objects(reader):
    il = reader.il
    _state, player = reader.local_player()
    vehicle = il.ref(player, 'm_vehicle')
    return {
        'player': player,
        'vehicle': vehicle,
        'state': il.ref(vehicle, 'm_state'),
        'updater': il.ref(vehicle, 'm_stateUpdater'),
    }


def dump(reader):
    il = reader.il
    for label, obj in objects(reader).items():
        print(f'== {label}: {il.class_name(obj)}')
        for name, offset, is_static, code in il.field_list(il.memory.u64(obj)):
            if is_static:
                continue
            shown = value(il, obj, offset, code)
            if shown is not None:
                print(f'  {offset:#06x} {name:<50} {shown}')


def watch(reader, interval=0.5):
    il = reader.il
    print('  '.join(field for _label, field in WATCH))
    while True:
        found = objects(reader)
        fields = {label: {f[0]: f for f in il.field_list(il.memory.u64(obj))} for label, obj in found.items()}
        parts = []
        for label, field in WATCH:
            info = fields[label].get(field)
            parts.append(value(il, found[label], info[1], info[3]) if info else '-')
        print('  '.join(f'{part:>12}' for part in parts), flush=True)
        time.sleep(interval)


def settings_objects(il, found):
    """{label: object} of the car's settings: the state's and updater's fields whose name ends in Settings."""
    seen = {}
    for label in ('state', 'updater'):
        for name, _offset, is_static, _code in il.field_list(il.memory.u64(found[label])):
            if is_static or not name.endswith('Settings'):
                continue
            try:
                seen[f'{label}.{name}'] = il.ref(found[label], name)
            except (NotFound, ReadError):
                pass
    return seen


def pit(reader):
    """The car's settings once, then the pit fields every PIT_EVERY seconds."""
    il = reader.il
    found = objects(reader)
    for label, obj in settings_objects(il, found).items():
        print(f'== {label}: {il.class_name(obj)}')
        for name, offset, is_static, code in il.field_list(il.memory.u64(obj)):
            shown = None if is_static else value(il, obj, offset, code)
            if shown is not None:
                print(f'  {name:<50} {shown}')
    print('seconds  ' + '  '.join(field for _label, field in PIT_FIELDS) + '  changeTicks', flush=True)
    start = time.monotonic()
    while True:
        found = objects(reader)
        fields = {label: {f[0]: f for f in il.field_list(il.memory.u64(obj))} for label, obj in found.items()}
        parts = []
        for label, field in PIT_FIELDS:
            info = fields[label].get(field)
            parts.append(value(il, found[label], info[1], info[3]) if info else '-')
        raw = parts[-1]
        ticks = str(int(raw) >> COMPOUND_BITS) if raw.lstrip('-').isdigit() else '-'
        print(
            f'{time.monotonic() - start:7.1f}  ' + '  '.join(f'{part:>12}' for part in [*parts, ticks]),
            flush=True,
        )
        time.sleep(PIT_EVERY)


def main(argv):
    try:
        reader, _conn = connect()
    except (OSError, NotFound):
        print(
            'TSU is not running (on Linux: start it from Steam with the launch option), or no race is loaded.'
        )
        return 1
    try:
        if argv == ['--pit']:
            pit(reader)
        elif argv == ['--watch']:
            watch(reader)
        else:
            dump(reader)
    except NotFound as error:
        print(f'No race yet ({error}). Start a race and try again.')
        return 1
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        pass
