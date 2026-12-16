"""The livery probe (experiments/tsu_livery_probe.py) on a made-up game memory."""

import contextlib
import io
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'experiments'))

import tsu_livery_probe as probe

from turbohud.core.il2cpp import NotFound

BOOL, INT, FLOAT, STRUCT, CLASS = 0x02, 0x08, 0x0C, 0x11, 0x12


class Memory:
    def __init__(self):
        self.bytes = {}

    def put(self, address, data):
        self.bytes.update({address + index: byte for index, byte in enumerate(data)})

    def read(self, address, size):
        return bytes(self.bytes.get(address + index, 0) for index in range(size))

    def u64(self, address):
        return struct.unpack('<Q', self.read(address, 8))[0]

    def i32(self, address):
        return struct.unpack('<i', self.read(address, 4))[0]


class Il:
    """A few objects; an object's class record is the object's own address plus 1."""

    def __init__(self):
        self.memory, self.kinds, self.next = Memory(), {}, 0x10000

    def make(self, name, **fields):
        address, self.next = self.next, self.next + 0x1000
        self.memory.put(address, struct.pack('<Q', address + 1))
        at, listed = 0x10, []
        for field, (code, data) in fields.items():
            self.memory.put(address + at, data)
            listed.append((field, at, False, code))
            at += 16
        self.kinds[address + 1] = (name, listed)
        return address

    def list(self, items):
        array = self.make('array')
        self.memory.put(array + 0x20, struct.pack(f'<{len(items)}Q', *items))
        made = self.make('List`1')
        self.memory.put(made + 0x10, struct.pack('<Qi', array, len(items)))
        return made

    def field_list(self, klass):
        return self.kinds[klass][1]

    def class_name(self, obj):
        return self.kinds[obj + 1][0]

    def offset(self, obj, name):
        for field, at, _static, _code in self.kinds[obj + 1][1]:
            if field == name:
                return at
        raise NotFound(name)

    def ref(self, obj, *names):
        for name in names:
            obj = self.memory.u64(obj + self.offset(obj, name))
            if not obj:
                raise NotFound(f'{name} is null')
        return obj

    def list_items(self, lst):
        array, size = self.memory.u64(lst + 0x10), self.memory.i32(lst + 0x18)
        return list(struct.unpack(f'<{size}Q', self.memory.read(array + 0x20, 8 * size)))


def to(address):
    return CLASS, struct.pack('<Q', address)


def number(value):
    return INT, struct.pack('<i', value)


def three(*values):
    return STRUCT, struct.pack('<3f', *values)


class Reader:
    def __init__(self, il, state):
        self.il, self._state = il, state

    def event_state(self):
        return self._state


def paint_job(il, wrapped=True):
    texture = il.make('TS.PaintTextureReference', id=number(27))
    brush = il.make(
        'TS.PaintBrush',
        size=(FLOAT, struct.pack('<f', 0.5)),
        color=(STRUCT, bytes((1, 2, 16))),
        blendMode=(STRUCT, bytes((4,))),
        mirror=(BOOL, b'\1'),
        scale=three(10, 1, 10),
        texture=to(texture),
    )
    command = il.make(
        'TS.PaintCommand', position=three(0.5, 0, -1), rotation=three(0, 90, 0), brush=to(brush)
    )
    commands = il.list([command])
    if wrapped:
        commands = il.make('TS.PaintCommands', commands=to(commands))
    return il.make(
        'TS.PaintJob',
        color=(STRUCT, bytes((1, 1, 42))),
        metallicness=number(55),
        exportId=number(12345),
        commands=to(commands),
    )


def race(il, local=0, job=None):
    model = il.make('TS.VehicleModel', m_vehicleModelType=(STRUCT, bytes((17, 0, 0, 0))))
    vehicle = il.make('TS.Vehicle', m_vehicleModel=to(model))
    setup = il.make('TS.VehicleSetup', m_paintJob=to(paint_job(il) if job is None else job))
    info = il.make('TS.EventPlayerInfo', m_vehicleSetup=to(setup))
    player = il.make(
        'TS.EventPlayer', m_vehicle=to(vehicle), m_playerInfo=to(info), m_localHumanIndex=number(local)
    )
    return Reader(il, il.make('TS.EventState', players=to(il.list([player]))))


class LiveryTest(unittest.TestCase):
    def test_read_as_tsu_exports_it_without_the_steam_id(self):
        for wrapped in (True, False):
            il = Il()
            made = probe.livery(il, paint_job(il, wrapped))
            self.assertNotIn('exportId', made)
            self.assertEqual(
                (made['metallicness'], made['color']), (55, {'data1': 1, 'data2': 1, 'data3': 42})
            )
            (command,) = made['commands']
            self.assertEqual(command['position'], {'x': 0.5, 'y': 0, 'z': -1})
            brush = command['brush']
            self.assertEqual((brush['size'], brush['blendMode'], brush['mirror']), (0.5, 4, True))
            self.assertEqual((brush['texture'], brush['scale']['x']), ({'id': 27}, 10))

    def run_probe(self, reader):
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            probe.probe(reader)
        return shown.getvalue()

    def test_each_car_by_its_body_and_the_size_of_its_livery(self):
        shown = self.run_probe(race(Il()))
        self.assertIn('car  1 (you): Hypercar, 1 paint commands', shown)
        self.assertIn('own livery: 1 commands', shown)
        self.assertNotIn('12345', shown)

    def test_no_livery_and_only_watching(self):
        self.assertIn('no livery (m_paintJob is null)', self.run_probe(race(Il(), job=0)))
        self.assertIn('not driving', self.run_probe(race(Il(), local=-1)))

    def test_a_body_not_known(self):
        self.assertEqual(probe.model_name(99), 'unknown (99)')
        self.assertEqual(len(probe.MODELS), 18)


if __name__ == '__main__':
    unittest.main()
