"""The names above the cars (turbohud.core.carnames): the camera and the cars read from a made-up Unity memory laid
out as TSU's, where a name lands in the picture, which names show, and the reads between two race reads."""

import importlib.util
import math
import os
import struct
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import carnames
from turbohud.core.carnames import Chooser, NamedCar, NamesRead, Paths
from turbohud.core.race import RACING, WAITING_FOR_RACE, Snapshot
from turbohud.tsu import client

SIZE = (1600, 900)


def projection(fov=60.0, aspect=16 / 9, near=0.3, far=1000.0):
    """Unity's Matrix4x4.Perspective, column by column."""
    up = 1 / math.tan(math.radians(fov) / 2)
    depth = -(far + near) / (far - near)
    return (up / aspect, 0, 0, 0, 0, up, 0, 0, 0, 0, depth, -1, 0, 0, -2 * far * near / (far - near), 0)


def view(at=(0.0, 0.0, 0.0), pitch=0.0):
    """The world to camera matrix of a camera at `at` looking along +z, `pitch` degrees down: Unity's camera space
    looks along -z."""
    c, s = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    rows = [(1, 0, 0), (0, c, s), (0, s, -c)]
    move = [-sum(a * b for a, b in zip(row, at)) for row in rows]
    return tuple(v for k in range(3) for v in (rows[0][k], rows[1][k], rows[2][k], 0)) + (*move, 1)


def names_read(cars, when=1.0, **camera):
    return NamesRead(view(**camera), projection(), tuple(cars), when)


def measure(name):
    return 100, 20


def chosen_spots(read, cockpit=False, chooser=None):
    return (chooser or Chooser()).choose(Paths().take(read, SIZE), SIZE, cockpit, measure)


class Memory:
    """Addresses with bytes at them; anything else cannot be read."""

    def __init__(self):
        self.parts = {}

    def put(self, address, fmt, *values):
        self.parts[address] = struct.pack(fmt, *values)

    def read(self, address, size):
        for start, data in self.parts.items():
            if start <= address and address + size <= start + len(data):
                return data[address - start : address - start + size]
        raise OSError('not mapped')


class PictureTests(unittest.TestCase):
    def test_ahead_is_the_middle(self):
        x, y, depth = carnames.on_screen((0, 0, 10), view(), projection(), SIZE)
        self.assertAlmostEqual(x, 800)
        self.assertAlmostEqual(y, 450)
        self.assertAlmostEqual(depth, 10)

    def test_right_and_up(self):
        edge = 10 * math.tan(math.radians(30))  # the top of a 60 degree picture, 10 away
        x, y, _depth = carnames.on_screen((edge * 16 / 9, edge, 10), view(), projection(), SIZE)
        self.assertAlmostEqual(x, 1600, 3)
        self.assertAlmostEqual(y, 0, 3)

    def test_a_camera_above_looking_down(self):
        at = carnames.on_screen((5, 0, 7), view(at=(5, 20, 7), pitch=90), projection(), SIZE)
        self.assertAlmostEqual(at[0], 800)
        self.assertAlmostEqual(at[1], 450)
        self.assertAlmostEqual(at[2], 20)

    def test_behind_the_camera(self):
        self.assertIsNone(carnames.on_screen((0, 0, -10), view(), projection(), SIZE))

    def test_what_is_a_camera(self):
        good = view(at=(3, 4, 5), pitch=30)
        self.assertTrue(carnames.sound_camera(good, projection()))
        self.assertFalse(carnames.sound_camera((0.0,) * 16, projection()))
        self.assertFalse(carnames.sound_camera(good, (0.0,) * 16))
        self.assertFalse(carnames.sound_camera((math.nan, *good[1:]), projection()))
        self.assertFalse(carnames.sound_camera(tuple(2 * v for v in good), projection()))


class UnityMemoryTests(unittest.TestCase):
    def test_the_camera(self):
        memory, at = Memory(), view(at=(1, 2, 3), pitch=20)
        memory.put(0x1000 + carnames.CAMERA_MATRICES, '<32f', *at, *projection())
        found = carnames.read_camera(memory.read, 0x1000)
        for got, wanted in zip((*found[0], *found[1]), (*at, *projection())):
            self.assertAlmostEqual(got, wanted, 4)
        memory.put(0x1000 + carnames.CAMERA_MATRICES, '<32f', *([7.0] * 32))
        self.assertIsNone(carnames.read_camera(memory.read, 0x1000))

    def test_the_blank_view_while_unity_draws(self):
        memory = Memory()
        memory.put(0x1000 + carnames.CAMERA_MATRICES, '<32f', *view(), *projection())
        self.assertIsNone(carnames.read_camera(memory.read, 0x1000))

    def test_the_anti_aliasings_shift_is_left_out(self):
        memory, shifted = Memory(), list(projection())
        shifted[8:10] = 0.0001, -0.0001
        memory.put(0x1000 + carnames.CAMERA_MATRICES, '<32f', *view(at=(1, 2, 3)), *shifted)
        self.assertEqual(carnames.read_camera(memory.read, 0x1000)[1][8:10], (0.0, 0.0))

    def transform(self, index, parents, locals_):
        memory = Memory()
        memory.put(0x1000 + carnames.TRANSFORM_PLACE, '<Qi', 0x2000, index)
        memory.put(0x2000 + carnames.HIERARCHY_ARRAYS, '<2Q', 0x3000, 0x4000)
        memory.put(0x3000, f'<{12 * len(locals_)}f', *(v for local in locals_ for v in local))
        memory.put(0x4000, f'<{len(parents)}i', *parents)
        return memory

    def test_a_car_of_its_own(self):
        memory = self.transform(0, [-1], [(10, 1, 20, 0, 0, 0, 0, 1, 1, 1, 1, 0)])
        self.assertEqual(carnames.read_place(memory.read, 0x1000), (10, 1, 20))

    def test_a_car_under_a_turned_and_scaled_parent(self):
        half = math.sqrt(0.5)  # a quarter turn round y: +z becomes +x
        locals_ = [(100, 0, 0, 0, 0, half, 0, half, 2, 2, 2, 0), (0, 1, 5, 0, 0, 0, 0, 1, 1, 1, 1, 0)]
        place = carnames.read_place(self.transform(1, [-1, 0], locals_).read, 0x1000)
        for got, wanted in zip(place, (110, 2, 0)):
            self.assertAlmostEqual(got, wanted, 4)

    def test_nonsense_is_no_place(self):
        wild = self.transform(0, [-1], [(1e9, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0)])
        self.assertIsNone(carnames.read_place(wild.read, 0x1000))
        round_and_round = self.transform(0, [0], [(1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0)])
        self.assertIsNone(carnames.read_place(round_and_round.read, 0x1000))
        with self.assertRaises(OSError):
            carnames.read_place(Memory().read, 0x1000)


class ChooserTests(unittest.TestCase):
    def names(self, read, cockpit=False, chooser=None):
        return [spot.name for spot in chosen_spots(read, cockpit, chooser)]

    def test_from_the_drivers_seat_the_nearest_three_ahead(self):
        cars = [NamedCar('Me', True, (0, 0, 0))]
        cars += [NamedCar(f'Car {i}', False, (3 * (i % 5) - 6, 0, 10 + 4 * i)) for i in range(19)]
        cars.append(NamedCar('Behind', False, (0, 0, -5)))
        names = self.names(names_read(cars), cockpit=True)
        self.assertEqual(names, ['Car 0', 'Car 1', 'Car 2'])

    def test_outside_ones_own_first_and_at_most_ten(self):
        cars = [NamedCar(f'Car {i}', False, (8 * (i % 5) - 16, 0, 8 * (i // 5) - 12)) for i in range(19)]
        cars.append(NamedCar('Me', True, (3, 0, 2)))
        names = self.names(names_read(cars, at=(0, 60, 0), pitch=90))
        self.assertEqual(names[0], 'Me')
        self.assertEqual(len(names), carnames.OUTSIDE_MOST)

    def test_no_name_over_a_nearer_cars_name(self):
        queue = [
            NamedCar(f'Car {i}', False, (0, 0, 20 + i)) for i in range(19)
        ]  # nose to tail, straight ahead
        chosen = chosen_spots(names_read(queue), True)
        self.assertEqual(chosen[0].name, 'Car 0')
        for i, spot in enumerate(chosen):
            for other in chosen[:i]:
                self.assertTrue(abs(spot.x - other.x) >= 100 or abs(spot.y - other.y) >= 20)

    def test_a_name_needs_room_to_appear_and_goes_before_it_touches(self):
        def pair(apart):
            per_unit = 450 / (20 * math.tan(math.radians(30)))  # pixels to a unit 20 away
            return names_read(
                [NamedCar('Near', False, (0, 0, 20)), NamedCar('Far', False, (apart / per_unit, 0, 20.001))]
            )

        chooser = Chooser()
        self.assertEqual(self.names(pair(105), True, chooser), ['Near'])
        self.assertEqual(self.names(pair(115), True, chooser), ['Near', 'Far'])
        self.assertEqual(self.names(pair(105), True, chooser), ['Near', 'Far'])
        self.assertEqual(self.names(pair(95), True, chooser), ['Near'])

    def test_a_name_sits_above_its_car_and_whole_in_the_picture(self):
        read = names_read([NamedCar('A', False, (0, 0, 20)), NamedCar('Edge', False, (20.2, 0, 20))])
        (spot,) = chosen_spots(read)
        self.assertEqual((spot.name, spot.x), ('A', 800))
        self.assertLess(spot.y, 450)

    def test_long_names_are_cut(self):
        self.assertEqual(carnames.short_name('  A   B '), 'A B')
        self.assertEqual(len(carnames.short_name('x' * 40)), carnames.NAME_MOST)


class PathsTests(unittest.TestCase):
    """A name goes on between two reads the way it came, as TSU draws its car (the user, 2026-12-20: the opponents'
    names jumped)."""

    def taken(self, *places):
        """Paths after a read every 0.02 s with the car at these x, and each read's x in the picture."""
        paths, seen = Paths(), []
        for i, x in enumerate(places):
            (spot,) = paths.take(names_read([NamedCar('A', False, (x, 0, 20))], 1 + 0.02 * i), SIZE)
            seen.append(spot.x)
        return paths, seen

    def test_on_between_two_reads(self):
        paths, (a, b, c) = self.taken(0.0, 0.1, 0.2)
        self.assertAlmostEqual(paths.place('A', 1.04)[0], c)
        self.assertAlmostEqual(paths.place('A', 1.05)[0], c + (c - b) / 2)
        self.assertAlmostEqual(paths.place('A', 1.06)[0], c + (c - b))
        self.assertAlmostEqual(
            paths.place('A', 9.0)[0], c + (c - b) * carnames.AHEAD_MOST / 0.02
        )  # no new read
        self.assertAlmostEqual(paths.place('A', 1.0)[0], c)  # never back
        self.assertLess(a, b)

    def test_a_first_read_stands(self):
        paths, (a,) = self.taken(0.3)
        self.assertEqual(paths.place('A', 1.01)[0], a)

    def test_another_camera_is_no_way_to_go_on(self):
        paths, seen = self.taken(0.0, 0.1, 9.0)
        self.assertEqual(paths.place('A', 1.06)[0], seen[-1])

    def test_the_same_read_is_taken_once(self):
        paths, read = Paths(), names_read([NamedCar('A', False, (0, 0, 20))])
        self.assertIsNotNone(paths.take(read, SIZE))
        self.assertIsNone(paths.take(read, SIZE))


class AreaTests(unittest.TestCase):
    def test_the_picture_in_qts_pixels(self):
        screens = [(0, 0, 5120, 1440, 1.0), (5120, 0, 1280, 720, 2.0)]
        self.assertEqual(carnames.logical_area((0, 0, 5120, 1440), screens), (0, 0, 5120, 1440))
        self.assertEqual(carnames.logical_area((5220, 100, 1000, 800), screens), (5170, 50, 500, 400))
        self.assertIsNone(carnames.logical_area((-4000, 0, 100, 100), screens))


class ReadsBetweenTests(unittest.TestCase):
    """The reading thread between two race reads (tsu.client.LiveRace)."""

    def live(self):
        class Reader:
            def __init__(self):
                self.reads = 0

            def car_names(self):
                self.reads += 1
                return self.reads

        live = client.LiveRace(connect=None)
        live._reader = Reader()
        return live

    def test_read_many_times_a_second_only_when_on(self):
        live, told = self.live(), []
        live._set(Snapshot(RACING, None, True, 0.0))
        live._rest(0.01)
        self.assertEqual(live._reader.reads, 0)
        live.on_names = lambda: told.append(live.names())
        began = time.monotonic()
        live._rest(0.2)
        self.assertGreaterEqual(time.monotonic() - began, 0.19)
        self.assertGreaterEqual(len(told), 4)  # about 12; fewer on a busy machine
        self.assertEqual(told, list(range(1, len(told) + 1)))

    def test_gone_with_the_race(self):
        live, told = self.live(), []
        live.on_names = lambda: told.append(live.names())
        live._set(Snapshot(RACING, None, True, 0.0))
        live._rest(0.02)
        live._set(Snapshot(WAITING_FOR_RACE))
        live._rest(0.0)
        self.assertIsNone(told[-1])

    def test_a_failed_read_shows_none(self):
        live = self.live()

        def fails():
            raise OSError('gone')

        live._reader.car_names, live.on_names = fails, lambda: None
        live._set(Snapshot(RACING, None, True, 0.0))
        live._rest(0.0)
        self.assertIsNone(live.names())


class InStepTests(unittest.TestCase):
    """The names are read with the cars and the camera of one frame (winmemory.CachedReader.car_names)."""

    def cached(self, views, reads):
        """A reader whose view and names are the next of `views` and `reads` at each look, the last one staying."""
        from turbohud.tsu.winmemory import CachedReader, PageCache

        class Reader:
            looked = 0

            def names_view(self):
                self.looked += 1
                return views.pop(0) if len(views) > 1 else views[0]

            def car_names(self, _at):
                return reads.pop(0) if len(reads) > 1 else reads[0]

        return CachedReader(Reader(), PageCache(lambda _address, size: bytes(size)))

    def at(self, x):
        return names_read([NamedCar('A', True, (x, 0, 0))])

    def test_read_once_the_view_has_changed(self):
        new = self.at(1)
        cached = self.cached([b'old', b'old', b'old', b'new'], [new, self.at(2)])
        self.assertIs(cached.car_names(), new)
        self.assertEqual(cached.reader.looked, 4)

    def test_the_bare_view_is_no_new_frame(self):
        cached = self.cached([b'old', None, b'old', b'new'], [self.at(1)])
        cached.car_names()
        self.assertEqual(cached.reader.looked, 4)

    def test_a_still_camera_waits_for_the_cars_to_stay_put(self):
        smooth = self.at(1.0)
        cached = self.cached([b'same'], [self.at(1.4), smooth, self.at(1.0), self.at(9)])
        self.assertEqual(cached.car_names(), smooth)

    def test_cars_that_never_stay_put_are_shown_all_the_same(self):
        cached = self.cached([b'same'], [self.at(i) for i in range(20)])
        self.assertIsNotNone(cached.car_names())


class ReaderTests(unittest.TestCase):
    """From TSU's objects to the names: LapReader over the made-up game of tests/test_race.py."""

    def reader(self, matrices=None):
        from tests import test_race

        reader = test_race.build(
            [10_000], laps_completed=0, clock=20_000, limit=0, name='A', car=(5.0, 7.0), camera=(1, 35.0)
        )
        g, memory = reader.game, reader.il.memory
        state = reader.event_state()
        audio = reader.il.ref(reader._listener, 'm_audio')
        player = reader.il.list_items(reader.il.ref(state, 'players'))[-1]  # the local one
        vehicle = reader.il.ref(player, 'm_vehicle')
        unity = g.klass('UnityEngine', 'Object', [('m_CachedPtr', 0x10, False)])

        def native(klass, size):
            obj = g.alloc_obj(g.klass('UnityEngine', klass, [], parent=unity))
            address = g.alloc_obj(0, size)
            g.q(obj + 0x10, address)
            return obj, address

        camera, camera_at = native('Camera', 0x200)
        g.put(
            camera_at + carnames.CAMERA_MATRICES,
            struct.pack('<32f', *(matrices or (*view(at=(5, 1, 0)), *projection()))),
        )
        race_camera = g.alloc_obj(g.klass('TS', 'RaceCamera', [('m_camera', 0x20, False)]))
        g.q(race_camera + 0x20, camera)
        cameras = g.alloc_obj(g.klass('TS', 'RaceCameras', [('m_cameras', 0x10, False)]))
        g.q(cameras + 0x10, g.list_of([race_camera]))
        g.q(audio + reader.il.offset(audio, 'm_raceCameras'), cameras)
        transform, transform_at = native('Transform', 0x100)
        hierarchy, places, parents = (g.alloc_obj(0) for _ in range(3))
        g.put(transform_at + carnames.TRANSFORM_PLACE, struct.pack('<Qi', hierarchy, 0))
        g.put(hierarchy + carnames.HIERARCHY_ARRAYS, struct.pack('<2Q', places, parents))
        g.put(places, struct.pack('<12f', 5, 1, 7, 0, 0, 0, 0, 1, 1, 1, 1, 0))
        g.put(parents, struct.pack('<i', -1))
        vehicle_state = g.alloc_obj(
            g.klass('TS', 'VehicleState', [('transform', 0x18, False), ('disabled', 0x40, False, 0x05)])
        )
        g.q(vehicle_state + 0x18, transform)
        g.put(vehicle_state + 0x40, b'\x00')
        g.q(vehicle + reader.il.offset(vehicle, 'm_state'), vehicle_state)
        self.assertIs(memory, reader.il.memory)
        self.vehicle_state = vehicle_state
        return reader

    def test_off_reads_nothing(self):
        reader = self.reader()
        reader.read()
        self.assertIsNone(reader.car_names())

    def test_the_players_car(self):
        reader = self.reader()
        reader.wants_names = True
        reader.read()
        with self.assertLogs('turbohud.core.race', 'INFO') as logged:
            found = reader.car_names()
        self.assertEqual(found.cars, (NamedCar('A', True, (5.0, 1.0, 7.0)),))
        self.assertIn('50% across and 50% down', logged.output[0])
        self.assertNotIn("'A'", logged.output[0])  # no names in the log

    def test_a_moment_without_a_camera_keeps_the_names(self):
        reader = self.reader()
        reader.wants_names = True
        reader.read()
        found = reader.car_names()
        where = reader._name_spots[0] + carnames.CAMERA_MATRICES
        reader.game.put(where, struct.pack('<32f', *view(), *projection()))
        for _read in range(carnames.HELD_MOST):
            self.assertIs(reader.car_names(), found)
        self.assertIsNone(reader.car_names())  # gone for good
        reader.game.put(where, struct.pack('<32f', *view(at=(5, 1, 0)), *projection()))
        self.assertIsNotNone(reader.car_names())

    def test_a_car_out_of_the_race_has_no_name(self):
        reader = self.reader()
        reader.game.put(self.vehicle_state + 0x40, b'\x01')
        reader.wants_names = True
        reader.read()
        self.assertEqual(reader.car_names().cars, ())

    def test_matrices_elsewhere_show_none(self):
        reader = self.reader(matrices=(3.0,) * 32)
        reader.wants_names = True
        reader.read()
        with self.assertLogs('turbohud.core.race', 'INFO') as logged:
            self.assertIsNone(reader.car_names())
            reader.car_names()
        self.assertEqual(len(logged.output), 1)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':
            fonts = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            os.environ.setdefault('QT_QPA_FONTDIR', fonts)
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def names(self):
        from turbohud.overlay.window import CarNames

        class Native:
            def raise_window(self, window):
                pass

        return CarNames(Native())

    def test_shown_moved_and_hidden(self):
        names = self.names()
        names.show(names_read([NamedCar('A', False, (0, 0, 20))]), (100, 0, *SIZE), False, 1.0, 1.0)
        window = names.windows['A']
        self.assertTrue(window.isVisible())
        self.assertAlmostEqual(window.x() + window.width() / 2, 900, delta=1)
        read = names_read([NamedCar('A', False, (5, 0, 20))], 1.02)
        names.show(read, (100, 0, *SIZE), False, 1.0, 1.02)
        self.assertIs(names.windows['A'], window)
        there = window.x()
        self.assertGreater(there, 900)
        names.show(read, (100, 0, *SIZE), False, 1.0, 1.03)  # the screen's next picture, no new read
        self.assertGreater(window.x(), there)
        names.show(None, None, False, 1.0, 1.04)
        self.assertFalse(window.isVisible())
        names.show(names_read([NamedCar('B', False, (0, 0, 20))], 1.05), (0, 0, *SIZE), False, 1.0, 1.05)
        self.assertIs(names.windows['B'], window)  # used again

    def test_the_clock_waits_for_what_it_said(self):
        from PySide6.QtCore import Qt

        from turbohud.overlay.window import PictureClock

        said, waits = [], []

        def wait():
            waits.append(1)
            time.sleep(0.001)
            return True

        def until(wanted):
            end = time.monotonic() + 5
            while not wanted() and time.monotonic() < end:
                time.sleep(0.001)
            self.assertTrue(wanted())

        clock = PictureClock(wait)
        clock.picture.connect(lambda: said.append(1), Qt.DirectConnection)
        self.assertEqual(waits, [])  # nothing to show: it does not even wait
        clock.set_running(True)
        until(lambda: len(waits) > 5)
        self.assertEqual(len(said), 1)  # not dealt with yet
        clock.done()
        until(lambda: len(said) == 2)
        clock.stop()
        self.assertFalse(clock._thread.is_alive())

    def test_a_tiny_shift_moves_no_window(self):
        names = self.names()
        per_unit = 450 / (20 * math.tan(math.radians(30)))
        places = set()
        for i, pixels in enumerate((0.0, 0.2, 0.0, -0.2, 0.1)):
            read = names_read([NamedCar('A', False, (pixels / per_unit, 0, 20))], 1 + i)
            names.show(read, (0.5, 0, *SIZE), False, 1.0, 1 + i)
            places.add(names.windows['A'].x())
        self.assertEqual(len(places), 1)

    def test_nothing_behind_the_letters(self):
        names = self.names()
        names.show(names_read([NamedCar('A I', False, (0, 0, 20))]), (0, 0, 5120, 2880), False, 1.0, 1.0)
        image = names.windows['A I'].image
        clear = sum(
            image.pixelColor(x, y).alpha() == 0 for x in range(image.width()) for y in range(image.height())
        )
        self.assertGreater(clear, 0.2 * image.width() * image.height())
        self.assertEqual(
            image.pixelColor(image.width() // 2 - 1, 0).alpha(), 0
        )  # the room between the letters


if __name__ == '__main__':
    unittest.main()
