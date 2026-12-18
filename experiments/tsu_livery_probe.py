"""Find the car and the livery each driver uses, for drawing the car from above (Windows, Linux and the Mac).

Asked for by the user on 2026-12-16: the Pit stop section with the player's own car and livery. TSU's type
information (global-metadata.dat, read offline) names the places:

- TS.VehicleModel.m_vehicleModelType: the car's body, one of TSU's 18 (VehicleModelType, MODELS below)
- TS.EventPlayerInfo.m_vehicleSetup (TS.VehicleSetup) .m_paintJob (TS.PaintJob): colour, metallicness,
  smoothness and the paint commands, each a place, a turn and a brush, as in a livery TSU exports

Start TSU and a race, with TurboHUD closed, then (on Windows .buildtools\\venv\\Scripts\\python.exe):

    .buildtools/venv/bin/python -B experiments/tsu_livery_probe.py          # the numbers only
    .buildtools/venv/bin/python -B experiments/tsu_livery_probe.py --save   # and the own livery, into samples/

It prints each car's body and how many paint commands its livery has, never a driver's or a car's name. --save
writes the own livery to samples/livery_probe.json (samples/ is never committed), in the form of TSU's own
exports but without the exportId, which is the player's Steam ID. It only reads the game.
"""

import json
import struct
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from turbohud.core.il2cpp import SIMPLE_TYPES, NotFound, ReadError

# TS.VehicleModelType's names in the metadata's order. Its values are taken to count from 0 in that order.
MODELS = [
    'Sport1',
    'Sport2',
    'Civilian1',
    'Sedan1',
    'Drifter',
    'Super1',
    'Super2',
    'HeavyFormula',
    'Formula',
    'Muscle1',
    'Muscle2',
    'Muscle3',
    'Super3',
    'Super4',
    'Super5',
    'Sport3',
    'SmallFormula',
    'Hypercar',
]
SAVED = ROOT / 'samples' / 'livery_probe.json'
COMMANDS_MOST = 20000  # more than this is no livery
PRIVATE = {'exportId'}  # the player's Steam ID: neither shown nor saved
VECTORS = {'position', 'rotation', 'scale'}
COLOURS = {'color'}
REFERENCES = {'texture', 'shape', 'tile'}
ENUMS = {'blendMode'}  # small numbers: the lowest byte is the number, whatever size TSU keeps it in


def connect():
    """(race reader, what to close at the end) on the running TSU."""
    if sys.platform == 'darwin':
        from turbohud.tsu.bottle import Bottle

        bottle = Bottle()
        cached, _bottle = bottle.connect()
        return cached.reader, bottle.close
    if sys.platform == 'win32':
        from turbohud.tsu.winmemory import connect as connect_here

        return connect_here()[0].reader, lambda: None
    from turbohud.tsu.client import connect as connect_here

    return connect_here()[0], lambda: None


def model_name(number):
    return MODELS[number] if 0 <= number < len(MODELS) else f'unknown ({number})'


def layout(il, obj):
    """[(name, offset, type code)] of an object's own fields, in the order they lie in memory."""
    fields = il.field_list(il.memory.u64(obj))
    return sorted(((n, o, c) for n, o, static, c in fields if not static), key=lambda field: field[1])


def colour(data):
    """TSU's colour as its exports write it, from its three bytes."""
    return dict(zip(('data1', 'data2', 'data3'), data[:3], strict=True))


def vector(data):
    return dict(zip('xyz', struct.unpack('<3f', data[:12]), strict=True))


def values(il, obj):
    """{field: value} of an object, as TSU's exports name them; what is not understood is left out."""
    found = {}
    for name, offset, code in layout(il, obj):
        at = obj + offset
        if name in PRIVATE:
            continue
        if name in VECTORS:
            found[name] = vector(il.memory.read(at, 12))
        elif name in COLOURS:
            found[name] = colour(il.memory.read(at, 3))
        elif name in ENUMS:
            found[name] = il.memory.read(at, 1)[0]
        elif name in REFERENCES:
            held = il.memory.u64(at)
            found[name] = {'id': il.memory.i32(held + il.offset(held, 'id'))} if held else None
        elif code in SIMPLE_TYPES:
            form = SIMPLE_TYPES[code][1]
            found[name] = struct.unpack(form, il.memory.read(at, struct.calcsize(form)))[0]
    return found


def command_objects(il, job):
    """The livery's TS.PaintCommand objects: PaintJob.commands is a list, or an object holding one."""
    held = il.ref(job, 'commands')
    if il.class_name(held).startswith('TS.'):
        held = il.ref(held, 'commands')
    size = il.memory.i32(held + 0x18)  # a list's size
    if not 0 <= size <= COMMANDS_MOST:
        raise NotFound(f'{size} paint commands: not a livery')
    array = il.memory.u64(held + 0x10)
    return struct.unpack(f'<{size}Q', il.memory.read(array + 0x20, 8 * size)) if size else ()


def livery(il, job):
    """The livery as TSU would export it, without the exportId."""
    made = values(il, job)
    made['commands'] = [
        {**values(il, command), 'brush': values(il, il.ref(command, 'brush'))}
        for command in command_objects(il, job)
    ]
    return made


def show_layout(il, label, obj):
    print(f'== {label}: {il.class_name(obj)}')
    for name, offset, code in layout(il, obj):
        print(f'  {offset:#06x} {name:<32} type {code:#04x}')


def cars(reader):
    """One line a car: its body and its livery's size. Returns the own (player, paint job) or None."""
    il, own = reader.il, None
    for number, player in enumerate(il.list_items(il.ref(reader.event_state(), 'players')), 1):
        if not player:
            continue
        local = il.memory.i32(player + il.offset(player, 'm_localHumanIndex')) >= 0
        try:
            model = il.ref(player, 'm_vehicle', 'm_vehicleModel')
            body = model_name(il.memory.read(model + il.offset(model, 'm_vehicleModelType'), 1)[0])
        except (NotFound, ReadError) as error:
            body = f'not read ({error})'
        try:
            job = il.ref(player, 'm_playerInfo', 'm_vehicleSetup', 'm_paintJob')
            paint = f'{len(command_objects(il, job))} paint commands'
        except (NotFound, ReadError) as error:
            job, paint = None, f'no livery ({error})'
        print(f'car {number:>2}{" (you)" if local else ""}: {body}, {paint}')
        if local:
            own = player, job
    return own


def probe(reader, save=False):
    il = reader.il
    own = cars(reader)
    if own is None:
        print('You are not driving in this event: no own livery to read.')
        return
    player, job = own
    info = il.ref(player, 'm_playerInfo')
    show_layout(il, 'player info', info)
    show_layout(il, 'vehicle setup', il.ref(info, 'm_vehicleSetup'))
    if job is None:
        return
    show_layout(il, 'paint job', job)
    commands = command_objects(il, job)
    if commands:
        show_layout(il, 'paint command', commands[0])
        show_layout(il, 'brush', il.ref(commands[0], 'brush'))
    start = time.monotonic()
    made = livery(il, job)
    print(f'own livery: {len(made["commands"])} commands read in {time.monotonic() - start:.2f} s')
    if save:
        SAVED.parent.mkdir(exist_ok=True)
        SAVED.write_text(json.dumps(made, indent=1), encoding='utf-8')
        print('saved to samples/livery_probe.json')


def main(argv):
    try:
        reader, close = connect()
    except (OSError, NotFound) as error:
        print(f'TSU is not running, or still loading ({error}).')
        return 1
    try:
        probe(reader, '--save' in argv)
    except NotFound as error:
        print(f'No race yet ({error}). Start a race and try again.')
        return 1
    finally:
        close()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
