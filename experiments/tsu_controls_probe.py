"""Where does TSU keep the controller's stick before it rounds steering to thirds? (Windows)

TSU gives the car its steering in thirds (CarControls.steer: -1, -2/3, ..., 1, measured
2026-11-29). A Steam Controller is seen only by the games Steam starts, so TurboHUD cannot
read it itself (XInput sees nothing); TSU's own copy of the stick could serve any controller.

This connects to the running TSU (read only, as TurboHUD does), walks the objects from
TS.Joysticks.sm_instance, TS.ApplicationManager.sm_instance.m_controls and the local
EventPlayer a few references deep, and samples every number in them while you steer, beside
TSU's rounded steering. It lists the numbers that take many values and follow the steering.

Run while in a race (practice is fine), then steer slowly from full left to full right and
back a few times, with the stick:
    .buildtools\\venv\\Scripts\\python.exe -B experiments\\tsu_controls_probe.py [--seconds 15]
"""

import argparse
import math
import re
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.il2cpp import ARRAY_DATA, ARRAY_LENGTH, LIST_ITEMS, LIST_SIZE, NotFound, ReadError
from turbohud.core.race import LapReader
from turbohud.tsu.winmemory import connect

NUMBERS = {0x02: '<?', 0x05: '<B', 0x06: '<h', 0x07: '<H', 0x08: '<i', 0x09: '<I', 0x0C: '<f', 0x0D: '<d'}
REFERENCES = {0x12, 0x15, 0x1C, 0x1D}  # class, generic instance, object, array
VALUE_TYPE = 0x11
DEPTH, OBJECTS, ITEMS = 5, 1500, 32
WANTED = re.compile(r'Joystick|Control|Input|Profile|Steer')  # the objects followed


def class_name(il, obj):
    """'TS.Joystick' for an object, or None where `obj` is no object."""
    if not obj or obj % 8:
        return None
    try:
        name = il.class_name(obj)
    except (ReadError, NotFound, OSError, UnicodeError):
        return None
    if not name or len(name) > 120 or not all(31 < ord(c) < 127 for c in name):
        return None
    return name


def walk(il, roots):
    """[(path, address, struct format)] of the numbers in the objects reachable from `roots`."""
    memory = il.memory
    seen, found, queue = set(), [], [(path, obj, 0) for path, obj in roots]
    while queue and len(seen) < OBJECTS:
        path, obj, depth = queue.pop(0)
        if obj in seen:
            continue
        name = class_name(il, obj)
        if name is None:
            continue
        if depth and not (name.endswith(('[]', 'List`1')) or WANTED.search(name)):
            continue  # not about the controls: the server, the GUI, ...
        seen.add(obj)
        if name.endswith('[]'):  # an array: references, or numbers (read as floats and ints)
            try:
                length = memory.i32(obj + ARRAY_LENGTH)
            except (ReadError, OSError):
                continue
            for index in range(max(0, min(length, ITEMS))):
                item = obj + ARRAY_DATA + 8 * index
                pointed = memory.u64(item)
                if class_name(il, pointed):
                    queue.append((f'{path}[{index}]', pointed, depth + 1))
            for index in range(max(0, min(length, ITEMS))):
                found.append((f'{path}[{index}] as float', obj + ARRAY_DATA + 4 * index, '<f'))
            continue
        if name.endswith('List`1'):
            try:
                items, size = memory.u64(obj + LIST_ITEMS), memory.i32(obj + LIST_SIZE)
            except (ReadError, OSError):
                continue
            if items and 0 <= size <= 256:
                queue.append((f'{path}.items', items, depth + 1))
            continue
        try:
            fields = il.field_list(memory.u64(obj))
        except (ReadError, NotFound, OSError):
            continue
        for field, offset, static, code in fields:
            if static:
                continue
            where = f'{path}.{field}'
            if code in NUMBERS:
                found.append((where, obj + offset, NUMBERS[code]))
            elif code == VALUE_TYPE:  # a struct: its first 16 bytes as floats and ints
                for part in range(4):
                    found.append((f'{where}+{4 * part} as float', obj + offset + 4 * part, '<f'))
                    found.append((f'{where}+{4 * part} as int', obj + offset + 4 * part, '<i'))
            elif code in REFERENCES and depth < DEPTH:
                try:
                    pointed = memory.u64(obj + offset)
                except (ReadError, OSError):
                    continue
                if pointed:
                    queue.append((where, pointed, depth + 1))
    return found, len(seen)


def correlation(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None and math.isfinite(x)]
    if len(pairs) < 10:
        return 0.0
    mx = sum(x for x, _ in pairs) / len(pairs)
    my = sum(y for _, y in pairs) / len(pairs)
    sx = math.sqrt(sum((x - mx) ** 2 for x, _ in pairs))
    sy = math.sqrt(sum((y - my) ** 2 for _, y in pairs))
    if sx == 0 or sy == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in pairs) / (sx * sy)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--seconds', type=float, default=15.0)
    parser.add_argument('--delay', type=float, default=0.0, help='seconds to wait before sampling')
    args = parser.parse_args()

    LapReader.read_steering = True
    cached, process = connect()
    il = cached.reader.il
    state = cached.read()
    if state is None or state.car is None:
        print('No race read: start this while driving (practice is fine).')
        return 1
    roots = []
    try:
        roots.append(('Joysticks', il.static_ref(il.find_class('TS', 'Joysticks'), 'sm_instance')))
    except NotFound as error:
        print('TS.Joysticks:', error)
    try:
        app = il.static_ref(il.find_class('TS', 'ApplicationManager'), 'sm_instance')
        roots.append(('ApplicationManager.m_controls', il.ref(app, 'm_controls')))
    except NotFound as error:
        print('TS.ApplicationManager:', error)
    player = getattr(cached.reader, '_player', None)
    # Only the player's controls: the whole player leads into the server's objects.
    for field in (
        'm_controlsSettings',
        'm_localControls',
        'm_localControls2',
        'm_vehicleControlsThisFrame',
        'm_controlsQueue',
        'm_urlControls',
    ):
        try:
            roots.append((f'player.{field}', il.ref(player, field)))
        except (NotFound, ReadError, OSError) as error:
            print(f'player.{field}: {error}')
    try:
        roots.append(('car controls', il.ref(player, 'm_vehicle', 'm_stateUpdater', 'm_controls')))
    except (NotFound, ReadError, OSError) as error:
        print('car controls:', error)
    found, objects = walk(il, roots)
    print(f'{len(found)} numbers in {objects} objects. Steer slowly from full left to full right and back,')
    print(f'with the stick, for {args.seconds:.0f} seconds...')

    time.sleep(args.delay)
    game, columns = [], {where: [] for where, _address, _fmt in found}
    end = time.monotonic() + args.seconds
    while time.monotonic() < end:
        state = cached.read()  # clears the page cache: every sample sees the game as it is now
        game.append(state.car.steering if state is not None and state.car is not None else None)
        for where, address, fmt in found:
            try:
                value = struct.unpack(fmt, il.memory.read(address, struct.calcsize(fmt)))[0]
            except (ReadError, OSError, struct.error):
                value = None
            columns[where].append(float(value) if value is not None else None)
        time.sleep(0.05)
    process.close()

    print(f'TSU steering: {len({g for g in game if g is not None})} values seen in {len(game)} samples')
    ranked = []
    for where, values in columns.items():
        kept = [v for v in values if v is not None and math.isfinite(v)]
        distinct = len(set(kept))
        if distinct < 2:
            continue
        ranked.append(
            (abs(correlation(values, game)), distinct, where, min(kept), max(kept), correlation(values, game))
        )
    ranked.sort(reverse=True)
    print('follows TSU steering (|corr|), values, where, from, to:')
    for strength, distinct, where, low, high, signed in ranked[:40]:
        print(f'{signed:+.2f}  {distinct:4d}  {where}  {low:.4g} .. {high:.4g}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
