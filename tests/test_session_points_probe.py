"""The session points probe (experiments/tsu_session_points_probe.py) on a made-up game memory."""

import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'experiments'))

import tsu_session_points_probe as probe

from turbohud.core.il2cpp import ARRAY_DATA, ARRAY_LENGTH

INT, STRING, CLASS = 0x08, 0x0E, 0x12


class Memory:
    def __init__(self):
        self.bytes = {}

    def put(self, address, data):
        for index, byte in enumerate(data):
            self.bytes[address + index] = byte

    def read(self, address, size):
        return bytes(self.bytes.get(address + index, 0) for index in range(size))

    def u64(self, address):
        return struct.unpack('<Q', self.read(address, 8))[0]

    def i32(self, address):
        return struct.unpack('<i', self.read(address, 4))[0]


class Il:
    """Objects as {address: (class name, {field: (offset, type code, value)})}; class records are their names."""

    def __init__(self, objects, hits=()):
        self.memory = Memory()
        self.objects = objects
        self.memory.find_pointers = lambda klass: list(hits)
        for address, (name, fields) in objects.items():
            self.memory.put(address, struct.pack('<Q', hash(name) & 0xFFFFFFFF))
            for offset, code, value in fields.values():
                if code == INT:
                    self.memory.put(address + offset, struct.pack('<i', value))
                elif code == CLASS:
                    self.memory.put(address + offset, struct.pack('<Q', value))

    def field_list(self, _klass):
        raise AssertionError('use fields_of')

    def class_name(self, obj):
        return self.objects[obj][0] if obj in self.objects else 'Unknown.Thing'

    def offset(self, obj, name):
        fields = self.objects[obj][1]
        if name not in fields:
            raise probe.NotFound(name)
        return fields[name][0]

    def list_items(self, obj):
        return list(self.objects[obj][1]['items'][2])

    def find_class(self, namespace, name):
        return hash(f'{namespace}.{name}') & 0xFFFFFFFF


def with_fields(il):
    """field_list for each object by its class record (the first 8 bytes)."""
    by_class = {}
    for name, fields in il.objects.values():
        by_class[hash(name) & 0xFFFFFFFF] = [
            (field, offset, False, code) for field, (offset, code, _value) in fields.items()
        ]
    il.field_list = lambda klass: by_class.get(klass, [])
    return il


class SessionPointsProbeTests(unittest.TestCase):
    def test_numbers_only_never_a_name(self):
        il = with_fields(
            Il(
                {
                    0x1000: (
                        'TS.PlayerSessionStats',
                        {'m_totalPoints': (0x10, INT, 23), 'm_name': (0x18, STRING, 0)},
                    )
                }
            )
        )
        self.assertEqual(probe.simple_fields(il, 0x1000), {'m_totalPoints': 23})
        self.assertEqual(probe.shown({'m_totalPoints': 23, 'f': 0.5}), 'm_totalPoints=23  f=0.500')

    def test_a_list_and_an_array_are_followed(self):
        il = with_fields(
            Il(
                {
                    0x2000: ('System.Collections.Generic.List`1', {'items': (0, 0, [0x3000, 0, 0x3100])}),
                    0x4000: ('TS.PlayerEventStats[]', {}),
                }
            )
        )
        self.assertEqual(probe.items(il, 0x2000), [0x3000, 0x3100])  # no empty slots
        il.memory.put(0x4000 + ARRAY_LENGTH, struct.pack('<i', 2))
        il.memory.put(0x4000 + ARRAY_DATA, struct.pack('<2Q', 0x5000, 0x5100))
        self.assertEqual(probe.items(il, 0x4000), [0x5000, 0x5100])
        self.assertEqual(probe.items(il, 0), [])

    def test_a_stray_or_unreadable_list_is_empty(self):
        il = with_fields(Il({}))
        self.assertEqual(probe.items(il, 1), [])  # a small number where a list would be (seen 2026-12-11)

        def unreadable(_obj):
            raise OSError('cannot read')

        il.class_name = unreadable
        self.assertEqual(probe.items(il, 0x2000), [])

    def test_a_hosted_session_is_reached_through_services(self):
        il = Il(
            {
                0x8000: ('TS.HostSessionController', {'m_sessionStats': (0x10, CLASS, 0x9000)}),
                0x9000: ('TS.SessionStats', {}),
            }
        )
        paths = {
            ('m_activeServer', 'm_listener'): 0x8000,
            ('m_currentEventSettings', 'race', 'points'): 0xA000,
        }
        il.static_ref = lambda klass, name: 0x7000 if name == 'sm_instance' else 0
        il.ref = lambda obj, *names: paths[names]
        self.assertEqual(probe.hosted(il), (0x9000, 0xA000))

        def no_server(obj, *names):
            raise probe.NotFound('m_activeServer is null')

        il.ref = no_server
        self.assertEqual(probe.hosted(il), (0, 0))  # not hosting: the search by class instead

    def test_a_joined_session_is_the_controller_its_client_listens_to(self):
        il = Il(
            {
                0xB000: ('TS.ClientSessionController', {'m_client': (0x10, CLASS, 0xD000)}),  # a stale one
                0xC000: ('TS.ClientSessionController', {'m_client': (0x10, CLASS, 0xD000)}),
                0xD000: ('TS.Client', {'m_listener': (0x18, CLASS, 0xC000)}),
            },
            hits=[0xA000, 0xB000, 0xC000],  # 0xA000: a stray pointer
        )
        self.assertEqual(probe.joined_controller(il), 0xC000)
        il.objects[0xD000][1]['m_listener'] = (0x18, CLASS, 0)
        il.memory.put(0xD000 + 0x18, struct.pack('<Q', 0))
        self.assertEqual(probe.joined_controller(il), 0)  # no client listens: none

    def test_only_objects_of_the_class_count(self):
        il = Il({0x6000: ('TS.SessionStats', {})}, hits=[0x6000, 0x7000])  # 0x7000: a stray pointer
        self.assertEqual(probe.instances(il, 'SessionStats'), [0x6000])


if __name__ == '__main__':
    unittest.main()
