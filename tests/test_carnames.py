"""The names above the cars (turbohud.core.carnames): the camera and the cars read from a made-up Unity memory laid
out as TSU's, where a name lands in the picture, which names show, and the reads between two race reads."""

import ctypes
import importlib.util
import itertools
import math
import os
import struct
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import carnames
from turbohud.core.carnames import Chooser, NamedCar, NamesRead, Paths, Tag, Tags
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

    def boxes(self, chooser, chosen):
        return [carnames._lifted((s.x - 50, s.y - 20, 100, 20), chooser.lifts[s.name]) for s in chosen]

    def test_no_name_over_another(self):
        queue = [
            NamedCar(f'Car {i}', False, (0, 0, 20 + i)) for i in range(19)
        ]  # nose to tail, straight ahead
        chooser = Chooser()
        chosen = chosen_spots(names_read(queue), True, chooser)
        self.assertEqual([s.name for s in chosen], ['Car 0', 'Car 1', 'Car 2'])  # up a line each
        self.assertEqual([chooser.lifts[s.name] for s in chosen], [0, 1, 2])
        boxes = self.boxes(chooser, chosen)
        for i, box in enumerate(boxes):
            for other in boxes[:i]:
                self.assertFalse(carnames._meet(box, other, 0.0))

    def test_only_the_nearest_go_up_a_line(self):
        """A lifted name pushed a farther car's up in turn, 42 line moves a minute from camera 3 (2026-12-21)."""
        queue = names_read([NamedCar(f'Car {i}', False, (0, 0, 20 + i)) for i in range(19)])
        self.assertEqual([s.name for s in chosen_spots(queue, True, Chooser(2, stacked=1))], ['Car 0'])
        self.assertEqual(
            [s.name for s in chosen_spots(queue, True, Chooser(2, stacked=2))], ['Car 0', 'Car 1']
        )

    def pair(self, apart, far_first=False):
        per_unit = 450 / (20 * math.tan(math.radians(30)))  # pixels to a unit 20 away
        near, far = (20.001, 20) if far_first else (20, 20.001)
        return names_read(
            [NamedCar('Near', False, (0, 0, near)), NamedCar('Far', False, (apart / per_unit, 0, far))]
        )

    def test_two_cars_battling_both_have_a_name(self):
        """The user, 2026-12-20: of two cars battling only one had a name."""
        chooser = Chooser()
        self.assertEqual(self.names(self.pair(30), True, chooser), ['Near', 'Far'])
        self.assertEqual(chooser.lifts, {'Near': 0, 'Far': 1})
        self.assertEqual(self.names(self.pair(105), True, chooser), ['Near', 'Far'])
        self.assertEqual(chooser.lifts['Far'], 1)  # not yet clear of the other's with room to spare
        self.assertEqual(self.names(self.pair(200), True, chooser), ['Near', 'Far'])
        self.assertEqual(chooser.lifts['Far'], 0)  # clear: back down

    def test_without_lines_the_farther_of_two_close_names_is_left_out(self):
        """TURBOHUD_NAMES_STACK=0, to tell whether the lines make the flicker (2026-12-21)."""
        chooser = Chooser(0)
        self.assertEqual(self.names(self.pair(30), True, chooser), ['Near'])
        self.assertEqual(self.names(self.pair(200), True, chooser), ['Near', 'Far'])

    def test_the_switch_sets_the_lines(self):
        old = os.environ.pop(carnames.STACK, None)
        try:
            self.assertEqual(Chooser().lines, carnames.LIFTS_MOST)
            os.environ[carnames.STACK] = '0'
            self.assertEqual(Chooser().lines, 0)
            self.assertEqual(Chooser(1).lines, 1)
        finally:
            os.environ.pop(carnames.STACK, None)
            if old is not None:
                os.environ[carnames.STACK] = old

    def test_a_name_just_shown_stays_and_one_gone_stays_away(self):
        """From a camera where the cars bunch up the names came and went many times a second (the Mac, 2026-12-21)."""
        chooser = Chooser()

        def at(now, *places):
            cars = [NamedCar('ABC'[i], False, place) for i, place in enumerate(places)]
            spots = Paths().take(names_read(cars), SIZE)
            return {spot.name for spot in chooser.choose(spots, SIZE, False, lambda _name: (100, 20), now)}

        apart = [(0, 0, 20), (6, 0, 20)]
        self.assertEqual(at(0.0, *apart), {'A', 'B'})
        line = chooser._line
        chooser._line = lambda name, *rest: None if name == 'B' else line(name, *rest)  # no line left for B
        self.assertIn('B', at(0.3, *apart))  # it stays for now
        self.assertNotIn('B', at(0.3 + carnames.KEEP_MOST, *apart))  # in the end it goes
        chooser._line = line
        self.assertNotIn('B', at(1.4, *apart))  # clear again, but just gone
        self.assertIn('B', at(1.3 + carnames.KEEP_MOST + carnames.AWAY_LEAST, *apart))
        self.assertGreaterEqual(chooser.went, 1)

    def test_a_name_up_a_line_stays_a_while(self):
        """Up and down as the cars bunched and spread, the names bobbed (the user, 2026-12-21)."""
        chooser = Chooser()

        def lifts(now, *places):
            cars = [NamedCar('AB'[i], False, place) for i, place in enumerate(places)]
            chooser.choose(Paths().take(names_read(cars), SIZE), SIZE, False, lambda _name: (100, 20), now)
            return chooser.lifts

        apart, close = [(0, 0, 20), (6, 0, 20)], [(0, 0, 20), (0.5, 0, 20.5)]
        lifts(0.0, *apart)
        self.assertEqual(lifts(0.1, *close)['B'], 1)  # up at once: its line is taken
        self.assertEqual(lifts(0.2, *apart)['B'], 1)  # clear, but up only just now: it stays
        self.assertEqual(lifts(0.1 + carnames.LINE_LEAST, *apart)['B'], 0)  # then down
        self.assertEqual(chooser.moved, 2)

    def test_swapping_places_does_not_swap_lines(self):
        chooser = Chooser()
        self.names(self.pair(30), True, chooser)
        self.assertEqual(self.names(self.pair(30, far_first=True), True, chooser), ['Far', 'Near'])
        self.assertEqual(chooser.lifts, {'Near': 0, 'Far': 1})

    def test_a_new_name_needs_room_on_its_line(self):
        chooser = Chooser()
        crowd = [NamedCar(f'Car {i}', False, (0.1 * i, 0, 20 + 0.001 * i)) for i in range(5)]
        self.assertEqual(len(chosen_spots(names_read(crowd), False, chooser)), carnames.LIFTS_MOST + 1)

    def test_a_name_sits_above_its_car_and_whole_in_the_picture(self):
        read = names_read([NamedCar('A', False, (0, 0, 20)), NamedCar('Edge', False, (20.2, 0, 20))])
        (spot,) = chosen_spots(read)
        self.assertEqual((spot.name, spot.x), ('A', 800))
        self.assertLess(spot.y, 450)

    def test_long_names_are_cut(self):
        self.assertEqual(carnames.short_name('  A   B '), 'A B')
        self.assertEqual(len(carnames.short_name('x' * 40)), carnames.NAME_MOST)

    def test_a_tag_says_the_drivers_code_with_codes(self):
        self.assertEqual(carnames.tag_text('Max Racer'), 'Max Racer')
        self.assertEqual(carnames.tag_text('Max Racer', {'Max Racer': 'MRA'}), 'MRA')
        self.assertEqual(carnames.tag_text('  zed  ', {}), 'ZED')  # not among the codes: the first letters
        self.assertEqual(carnames.tag_text('', {}), '?')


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
        self.assertAlmostEqual(paths.place('A', 9.0)[0], c + (c - a))  # no new read
        self.assertAlmostEqual(paths.place('A', 1.0)[0], c)  # never back
        self.assertLess(a, b)

    def test_how_a_name_goes_on(self):
        """Its speed and how long it goes on before it stops (the Mac's layers move on by themselves with it)."""
        paths = Paths()
        for i in range(3):
            paths.take(names_read([NamedCar('A', True, (0.1 * i, 0, 20))], 1 + 0.02 * i), SIZE)
        speed_x, speed_y, seconds = paths.ahead('A', 1.05)
        self.assertGreater(speed_x, 0)
        self.assertAlmostEqual(speed_y, 0, places=6)
        self.assertAlmostEqual(seconds, min(carnames.AHEAD_MOST, 0.04) - 0.01)  # its last reads 0.04 s apart
        x, _y = paths.place('A', 1.05)
        self.assertAlmostEqual(paths.place('A', 1.05 + seconds)[0], x + speed_x * seconds)
        self.assertEqual(paths.ahead('A', 2.0), (0.0, 0.0, 0.0))  # no read for long: it stands
        self.assertEqual(paths.ahead('B', 1.05), (0.0, 0.0, 0.0))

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


def tag(width=100, height=20):
    return Tag(width, height, bytes(4 * width * height))


class TagsTests(unittest.TestCase):
    """The names from picture to picture."""

    AREA = (100, 0, *SIZE)

    def cars(self, *places, when=1.0):
        """You at the first place, the others at the rest."""
        return names_read([NamedCar('ABCDEFGH'[i], i == 0, place) for i, place in enumerate(places)], when)

    def test_it_comes_and_goes_gently(self):
        tags, drawn = Tags(), {'A': tag()}
        read = self.cars((0, 0, 20))
        self.assertEqual(tags.step(read, self.AREA, False, drawn, 1.0)['A'][3], 0.0)
        half = tags.step(read, self.AREA, False, drawn, 1.0 + carnames.FADE / 2)['A']
        self.assertAlmostEqual(half[3], 0.5)
        self.assertEqual(half[1], 100 + 800 - 50)
        self.assertEqual(tags.step(read, self.AREA, False, drawn, 2.0)['A'][3], 1.0)
        cockpit = self.cars((0, 0, 20), when=2.1)  # one's own name does not show there
        leaving = tags.step(cockpit, self.AREA, True, drawn, 2.0 + carnames.FADE / 2)
        self.assertAlmostEqual(leaving['A'][3], 0.5)
        self.assertEqual(tags.step(cockpit, self.AREA, True, drawn, 3.0), {})

    def test_fainter_the_farther_from_your_car(self):
        far = 20 + (carnames.FULL_TO + carnames.GONE_AT) / 2
        read = self.cars((0, 0, 20), (10, 0, 30), (-60, 0, far), (90, 0, 20 + carnames.GONE_AT + 5))
        tags, drawn = Tags(), {name: tag() for name in 'ABCD'}
        tags.step(read, self.AREA, False, drawn, 1.0)
        shown = tags.step(read, self.AREA, False, drawn, 2.0)
        self.assertEqual(shown['A'][3], 1.0)
        self.assertEqual(shown['B'][3], 1.0)
        self.assertTrue(0.2 < shown['C'][3] < 0.6)
        self.assertNotIn('D', shown)

    def test_up_and_down_moves_nothing_sideways(self):
        """Its middle halfway between two pixels, as the user's own name was (2026-12-20)."""
        tags, drawn, across, down = Tags(), {'A': tag(width=101)}, set(), set()
        for i in range(60):
            read = self.cars(((-1) ** i * 1e-5, 0.02 * i, 20), when=1 + 0.02 * i)
            _tag, x, y, _share = tags.step(read, self.AREA, False, drawn, 1 + 0.02 * i)['A']
            across.add(x)
            down.add(y)
        self.assertEqual(len(across), 1)
        self.assertGreater(len(down), 10)

    def test_it_goes_on_between_two_reads(self):
        tags, drawn = Tags(), {'A': tag()}
        for i in range(3):
            read = self.cars((0.1 * i, 0, 20), when=1 + 0.02 * i)
            at_read = tags.step(read, self.AREA, False, drawn, 1 + 0.02 * i)['A'][1]
        self.assertGreater(tags.step(read, self.AREA, False, drawn, 1.06)['A'][1], at_read)

    def test_a_name_glides_to_its_line(self):
        tags, drawn = Tags(), {'A': tag(), 'B': tag()}
        apart = self.cars((0, 0, 20), (6, 0, 20))
        tags.step(apart, self.AREA, False, drawn, 1.0)
        low = tags.step(apart, self.AREA, False, drawn, 1.5)['B'][2]
        close = self.cars((0, 0, 20), (0.5, 0, 20.5), when=1.6)
        tags.step(close, self.AREA, False, drawn, 1.6)
        half = tags.step(close, self.AREA, False, drawn, 1.6 + carnames.FADE / 2)['B'][2]
        up = tags.step(close, self.AREA, False, drawn, 2.5)['B'][2]
        self.assertLess(up, half)
        self.assertLess(half, low)
        self.assertAlmostEqual(low - up, 20 * (1 + carnames.LIFT_GAP), delta=2)

    def test_never_outside_the_picture(self):
        """A name fading out goes with its car only as far as the picture's edge (the user, 2026-12-20)."""
        tags, drawn = Tags(), {'A': tag(), 'B': tag()}
        tags.step(self.cars((0, 0, 20), (2, 0, 20)), self.AREA, False, drawn, 1.0)
        tags.step(self.cars((0, 0, 20), (2, 0, 20), when=1.5), self.AREA, False, drawn, 1.5)
        gone = self.cars((0, 0, 20), (40, 0, 20), when=1.6)  # B out of the picture on the right
        shown = tags.step(gone, self.AREA, False, drawn, 1.6)
        self.assertEqual(set(shown), {'A'})
        for _tag, x, y, _share in shown.values():
            self.assertTrue(100 <= x and x + 100 <= 100 + SIZE[0] and 0 <= y and y + 20 <= SIZE[1])

    def test_it_fades_near_the_edge(self):
        """A name went in one picture as it touched an edge, and came back as quickly (2026-12-21)."""
        size = tag()
        self.assertEqual(carnames.edge_share(800, 450, size, *SIZE), 1.0)
        self.assertEqual(carnames.edge_share(50, 450, size, *SIZE), 0.0)  # its left end at the edge
        self.assertAlmostEqual(carnames.edge_share(50 + 2 * 20, 450, size, *SIZE), 2 / carnames.EDGE_FADE)
        self.assertEqual(carnames.edge_share(800, 20, size, *SIZE), 0.0)  # its top at the top

    def test_a_name_near_the_side_shows_in_part(self):
        tags, drawn = Tags(), {'A': tag(), 'B': tag()}
        per_unit = 450 / (20 * math.tan(math.radians(30)))
        near_side = (800 - 50 - 40) / per_unit  # its right end 40 pixels from the right edge
        read = self.cars((0, 0, 20), (near_side, 0, 20))
        tags.step(read, self.AREA, False, drawn, 1.0)
        shown = tags.step(read, self.AREA, False, drawn, 2.0)
        self.assertEqual(shown['A'][3], 1.0)
        self.assertAlmostEqual(shown['B'][3], 40 / (carnames.EDGE_FADE * 20), delta=0.02)

    def test_a_cut_starts_afresh(self):
        tags, drawn = Tags(), {'A': tag(), 'B': tag()}
        tags.step(self.cars((0, 0, 20), (6, 0, 20)), self.AREA, False, drawn, 1.0)
        self.assertEqual(
            tags.step(self.cars((0, 0, 20), (6, 0, 20), when=1.5), self.AREA, False, drawn, 1.5)['B'][3], 1.0
        )
        far = names_read(
            [NamedCar('A', True, (500, 0, 20)), NamedCar('B', False, (506, 0, 20))], 1.6, at=(500, 0, 0)
        )
        after = tags.step(far, self.AREA, False, drawn, 1.6)
        self.assertEqual(set(after), {'A', 'B'})  # both in the new picture
        self.assertTrue(
            all(share == 0.0 for *_rest, share in after.values())
        )  # fading in afresh, none fading out

    def test_camera_place(self):
        self.assertEqual(carnames.camera_place(view(at=(5, 1, -3))), (5, 1, -3))

    def test_no_tag_no_name(self):
        self.assertEqual(Tags().step(self.cars((0, 0, 20)), self.AREA, False, {}, 1.0), {})

    def test_places_to_the_screens_pixel(self):
        """In the Mac's points on a Retina screen (grain 2) a name moves by half points, not whole ones."""
        drawn = {'A': tag(width=101)}
        read = self.cars((0, 0, 20))
        _tag, x, y, _share = Tags().step(read, self.AREA, False, drawn, 1.0)['A']
        self.assertEqual((x, y), (round(x), round(y)))
        _tag, x, _y, _share = Tags().step(read, self.AREA, False, drawn, 1.0, grain=2)['A']
        self.assertEqual(x, 100 + 800 - 50.5)

    def test_unheld_for_the_macs_layers(self):
        """Places as they are, not held back by STILL: the compositor moves them on between two steps (the Mac, 2026-12-21)."""
        tags, drawn = Tags(), {'A': tag(width=101)}
        _tag, x1, _y, _share = tags.step(self.cars((0, 0, 20)), self.AREA, False, drawn, 1.0, grain=None)['A']
        _tag, x2, _y, _share = tags.step(
            self.cars((0.001, 0, 20), when=1.01), self.AREA, False, drawn, 1.01, grain=None
        )['A']
        self.assertEqual(x1, 100 + 800 - 50.5)
        self.assertTrue(0 < x2 - x1 < carnames.STILL)  # a step smaller than STILL still moves it

    def test_two_cars_level_keep_who_shows(self):
        chooser, shown = Chooser(), set()
        for i in range(10):
            wave = 0.5 * (-1) ** i
            read = self.cars((0, 0, 20), (2, 0, 60 + wave), (2.5, 0, 60 - wave), when=1 + i)
            shown.add(frozenset(s.name for s in chosen_spots(read, False, chooser)) - {'A'})
        self.assertEqual(len(shown), 1)


class RaceViewTests(unittest.TestCase):
    """Aborted to the menu, the names stood over it while TSU's camera went on (the user on the Mac, 2026-12-21)."""

    def test_gone_once_tsus_hud_is_gone_for_a_while(self):
        view = carnames.RaceView()
        self.assertFalse(view.gone(True, True, 0.0))
        self.assertFalse(view.gone(True, None, 1.0))  # one read missing it
        self.assertFalse(view.gone(True, False, 1.1))  # hidden by the player is still the race
        self.assertFalse(view.gone(True, None, 2.0))
        self.assertTrue(view.gone(True, None, 2.0 + carnames.HUD_GONE))
        self.assertFalse(view.gone(False, None, 3.0))  # the next race starts afresh
        self.assertFalse(view.gone(True, None, 10.0))  # never read in it: a TSU where it cannot be

    def test_back_with_tsus_hud(self):
        view = carnames.RaceView()
        view.gone(True, True, 0.0)
        view.gone(True, None, 1.0)
        self.assertTrue(view.gone(True, None, 2.0))
        self.assertFalse(view.gone(True, True, 2.1))


class LabelTests(unittest.TestCase):
    def test_place_and_team_colour_as_the_standings(self):
        from types import SimpleNamespace as Player

        from turbohud.core.race import name_labels, team_colors

        players = [Player(name=n, tag=t, car='x') for n, t in (('A', 'FTR'), ('B', ''), ('C', 'ftr'))]
        labels = name_labels(players, ('C', 'A', 'B'))
        team = team_colors(players)[id(players[0])]
        self.assertEqual(labels, {'C': (1, team), 'A': (2, team), 'B': (3, '')})
        self.assertEqual(name_labels(players, ('C', 'A', 'B'), team_tags=False)['C'], (1, ''))

    def test_place_and_colour_of_the_class(self):
        from types import SimpleNamespace as Player

        from turbohud.core.race import name_labels

        players = [Player(name=n, tag=t, car=t) for n, t in (('A', 'GT3'), ('B', 'GT4'), ('C', 'GT4'))]
        labels = name_labels(players, ('A', 'B', 'C'), ('GT3', 'GT4'))
        self.assertEqual([labels[name][0] for name in 'ABC'], [1, 1, 2])
        self.assertEqual(labels['B'][1], labels['C'][1])
        self.assertNotEqual(labels['A'][1], labels['B'][1])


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

    def patient(self):
        """A view that changes is waited for as long as it takes: in the 20 ms of FRAME_WAIT a busy PC did not always get to
        look four times, and the test failed now and then (2026-12-22)."""
        waiting = mock.patch('turbohud.core.carnames.FRAME_WAIT', 30.0)
        waiting.start()
        self.addCleanup(waiting.stop)

    def test_read_once_the_view_has_changed(self):
        self.patient()
        new = self.at(1)
        cached = self.cached([b'old', b'old', b'old', b'new'], [new, self.at(2)])
        self.assertIs(cached.car_names(), new)
        self.assertEqual(cached.reader.looked, 4)

    def test_the_bare_view_is_no_new_frame(self):
        self.patient()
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


PYTHON_READ = NamesRead((), (), ())  # what Python's own reading gives in RustFrameTests


class RustFrameTests(unittest.TestCase):
    """A frame read in one go by the Rust reader (bottle.Pipe.names_frame), and the way back without it."""

    def cached(self, frame):
        from turbohud.tsu.winmemory import CachedReader, PageCache

        class Reader:
            def __init__(self):
                self.got = []

            def name_targets(self):
                return 0x900, [0x10, 0x20]

            def names_from(self, raw, places, at):
                self.got.append((raw, places, at))
                return 'read'

            def names_view(self):
                return b'same'

            def car_names(self, _at):
                return PYTHON_READ

        cached = CachedReader(Reader(), PageCache(lambda _address, size: bytes(size)))
        cached.names_frame = frame
        return cached

    def test_the_frame_and_when_it_was_seen(self):
        asked = []

        def frame(camera, transforms, pace):
            asked.append((camera, transforms, pace))
            return b'm' * 128, [(1.0, 2.0, 3.0), None], 12.5

        cached = self.cached(frame)
        self.assertEqual(cached.car_names(), 'read')
        self.assertEqual(cached.reader.got, [(b'm' * 128, [(1.0, 2.0, 3.0), None], 12.5)])
        self.assertEqual(asked[0][:2], (0x900, [0x10, 0x20]))
        self.assertEqual(asked[0][2][1], carnames.RUST_POLL)

    def test_a_still_camera_is_timed_now(self):
        cached = self.cached(lambda *_: (b'm' * 128, [None, None], None))
        before = time.perf_counter()
        cached.car_names()
        self.assertGreaterEqual(cached.reader.got[0][2], before)

    def test_a_frozen_picture_is_too_old_to_show(self):
        """After a race TSU's menu left the camera and the cars unchanged, and their names stood over it (the user on the
        Mac, 2026-12-21)."""
        places = [[(1.0, 2.0, 3.0), None]]
        cached = self.cached(lambda *_: (b'm' * 128, places[0], None))
        cached.car_names()
        first = cached.reader.got[-1][2]
        cached._still = (cached._still[0], cached._still[1] - carnames.FROZEN - 0.1)  # the same for longer
        cached.car_names()
        self.assertLess(cached.reader.got[-1][2], time.perf_counter() - carnames.STALE)
        places[0] = [(1.5, 2.0, 3.0), None]  # a car moved: shown again
        before = time.perf_counter()
        cached.car_names()
        self.assertGreaterEqual(cached.reader.got[-1][2], before)
        self.assertGreaterEqual(before, first)

    def test_no_camera_keeps_the_names_a_while(self):
        from turbohud.core.il2cpp import ReadError

        def frame(*_):
            raise ReadError('cannot read 64 bytes')

        cached = self.cached(frame)
        cached.car_names()
        self.assertEqual(cached.reader.got[0][:2], (None, [None, None]))
        self.assertIsNotNone(cached.names_frame)

    def test_an_older_reader_leaves_it_to_python(self):
        from turbohud.core.il2cpp import ReadError

        def frame(*_):
            raise ReadError("unknown op 'names_frame'")

        cached = self.cached(frame)
        with self.assertLogs('turbohud.tsu.winmemory', 'INFO'):
            self.assertIs(cached.car_names(), PYTHON_READ)
        self.assertIsNone(cached.names_frame)

    def test_the_pipe_unpacks_the_answer(self):
        from turbohud.tsu.bottle import Pipe

        pipe = Pipe.__new__(Pipe)
        payload = b'm' * 128 + struct.pack('<6f', 1, 2, 3, *[float('nan')] * 3)
        pipe.ask = lambda request: ({'ok': True, 'changed': True, 'age': 0.004}, payload)
        raw, places, seen = pipe.names_frame(0x900, [0x10, 0x20], (0.02, 0.00025, 0.003, 4))
        self.assertEqual((raw, places), (b'm' * 128, [(1.0, 2.0, 3.0), None]))
        self.assertAlmostEqual(seen, time.perf_counter() - 0.004, delta=0.05)
        pipe.ask = lambda request: ({'ok': True, 'changed': False, 'age': 0.0}, payload)
        self.assertIsNone(pipe.names_frame(0x900, [0x10, 0x20], (0.02, 0.00025, 0.003, 4))[2])

    def test_frames_late_by_turns_are_timed_by_the_readers_clock(self):
        """Frames 1/60 s apart that came here 1 to 9 ms late by turns: the times taken stay 1/60 s apart (the Mac,
        2026-12-21: from "age" the names went on unevenly and shook)."""
        from turbohud.tsu import bottle

        pipe = bottle.Pipe(None, None, threaded=False)
        late = (0.001, 0.009, 0.004, 0.001, 0.007)
        seen = []
        for i, delay in enumerate(late):
            header = {'changed': True, 'age': 0.0, 'seen': 10.0 + i / 60}
            seen.append(pipe._seen(header, 500.0 + i / 60 + delay))
        for a, b in itertools.pairwise(seen):
            self.assertAlmostEqual(b - a, 1 / 60)
        self.assertAlmostEqual(seen[-1], 500.0 + 4 / 60 + 0.001)
        self.assertEqual(pipe._seen({'changed': True, 'age': 0.004}, 7.0), 7.0 - 0.004)  # an older reader
        self.assertIsNone(pipe._seen({'changed': False, 'seen': 3.0}, 7.0))

    def test_how_long_the_cars_took_in_the_log(self):
        from turbohud.tsu import bottle

        pipe = bottle.Pipe(None, None, threaded=False)
        with (
            mock.patch.object(bottle, 'LATE_LOG_EVERY', 2),
            self.assertLogs('turbohud.tsu.bottle', 'INFO') as logged,
        ):
            for i, reading in enumerate((0.002, 0.006)):
                pipe._seen({'changed': True, 'seen': 1.0 + i, 'reading': reading}, 5.0 + i)
        self.assertIn(
            'the cars read 4.0 ms after the camera changed in the middle, 6.0 ms at most', logged.output[-1]
        )

    def test_the_pipe_unpacks_the_rotation_too(self):
        from turbohud.tsu.bottle import Pipe

        pipe = Pipe.__new__(Pipe)
        payload = b'm' * 128 + struct.pack('<14f', 1, 2, 3, 0, 0, 0, 1, *[float('nan')] * 7)
        pipe.ask = lambda request: ({'ok': True, 'changed': True, 'age': 0.0, 'fields': 7}, payload)
        _raw, places, _seen = pipe.names_frame(0x900, [0x10, 0x20], (0.02, 0.00025, 0.003, 4))
        self.assertEqual(places, [(1.0, 2.0, 3.0, 0.0, 0.0, 0.0, 1.0), None])
        pipe.ask = lambda request: ({'ok': True, 'fields': 7}, payload[:-4])
        from turbohud.core.il2cpp import ReadError

        with self.assertRaises(ReadError):
            pipe.names_frame(0x900, [0x10, 0x20], (0.02, 0.00025, 0.003, 4))

    def test_the_heading_from_the_rotation(self):
        self.assertEqual(
            carnames.forward_of((0.0, 0.0, 0.0, 1.0)), (0.0, 1.0)
        )  # none: the nose up the z axis
        half = math.sqrt(0.5)
        heading = carnames.forward_of((0.0, half, 0.0, half))  # a quarter round up: to +x
        self.assertAlmostEqual(heading[0], 1.0)
        self.assertAlmostEqual(heading[1], 0.0)
        self.assertIsNone(
            carnames.forward_of((half, 0.0, 0.0, half))
        )  # the nose straight down: no way on the ground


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

    def test_the_same_from_a_frame_read_in_one_go(self):
        reader = self.reader()
        reader.wants_names = True
        reader.read()
        camera, transforms = reader.name_targets()
        raw = reader.il.memory.read(camera + carnames.CAMERA_MATRICES, carnames.MATRICES_SIZE)
        found = reader.names_from(raw, [(5.0, 1.0, 7.0)], 2.0)
        self.assertEqual(found.cars, reader.car_names().cars)
        self.assertEqual(len(transforms), 1)
        self.assertEqual(reader.names_from(raw, [None], 3.0).cars, ())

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

    def test_the_tag(self):
        from PySide6.QtGui import QColor

        from turbohud.hud.painter import name_tag

        image = name_tag(3, '#ff0000', 'A I', 40, '')
        pixels = [image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())]
        self.assertIn(QColor('#ff0000'), pixels)  # the team's line
        self.assertIn(QColor('white'), pixels)
        self.assertGreater(sum(p.alpha() == 0 for p in pixels), 0.2 * len(pixels))  # nothing behind it
        self.assertNotIn(QColor('#ff0000'), self.colours(name_tag(None, '#ff0000', 'A I', 40, '')))
        self.assertGreater(image.width(), name_tag(None, '', 'A I', 40, '').width())

    def test_a_carried_flag_first(self):
        """The small flag over a flag carrier's name (the user, 2026-12-22): the flag's colour, edged in yellow, so a
        black one shows too."""
        from PySide6.QtGui import QColor

        from turbohud.hud.painter import FLAG_RIM, name_tag

        plain = name_tag(3, '#ff0000', 'A I', 40, '')
        flagged = name_tag(3, '#ff0000', 'A I', 40, '', '#007fff')
        self.assertGreater(flagged.width(), plain.width())
        colours = self.colours(flagged)
        self.assertIn(QColor('#007fff'), colours)
        self.assertIn(QColor(FLAG_RIM), colours)
        self.assertNotIn(QColor(FLAG_RIM), self.colours(plain))
        self.assertIn(QColor(FLAG_RIM), self.colours(name_tag(None, '', 'A', 40, '', '#000000')))

    def test_the_name_stays_put_when_a_flag_comes(self):
        """The tag is centred over the car: with a flag first, as much room after the name, so the place and name do not
        jump aside when a driver takes or loses a flag (the user, 2026-12-22)."""
        from PySide6.QtGui import QColor

        from turbohud.hud.painter import name_tag

        def line_from_middle(image):
            xs = [
                x
                for x in range(image.width())
                for y in range(image.height())
                if image.pixelColor(x, y) == QColor('#ff0000')
            ]
            return sum(xs) / len(xs) - image.width() / 2

        for size in (20, 40, 61):
            plain = line_from_middle(name_tag(3, '#ff0000', 'A Long Name', size, ''))
            flagged = line_from_middle(name_tag(3, '#ff0000', 'A Long Name', size, '', '#007fff'))
            self.assertAlmostEqual(plain, flagged, delta=1.0)

    def colours(self, image):
        return [image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height())]


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class NameCanvasTests(unittest.TestCase):
    """The Mac's names (overlay/name_canvas.py), Qt only, so they test anywhere: offscreen here."""

    @classmethod
    def setUpClass(cls):
        WindowTests.setUpClass()

    def test_painted_moved_and_gone(self):
        from PySide6.QtGui import QColor, QImage

        from turbohud.overlay.name_canvas import CarNames

        image = QImage(100, 20, QImage.Format_ARGB32_Premultiplied)
        image.fill(QColor('white'))
        now, raised = {'read': None}, []

        class Native:
            def raise_window(self, window):
                raised.append(window)

        names = CarNames(lambda: now['read'] and (now['read'], (100, 0, *SIZE), False), Native())
        names.set_tags({'A': Tag(100, 20, b'', image)})
        names.set_on(True)
        now['read'] = names_read([NamedCar('A', True, (0, 0, 20))], time.perf_counter())
        names._step()
        canvas = names._canvas
        self.assertTrue(canvas.isVisible())
        self.assertEqual((canvas.x(), canvas.width(), names.height), (100, SIZE[0], SIZE[1]))
        self.assertEqual(raised, [canvas])
        names._step()
        time.sleep(carnames.FADE)
        # A new read, as in a race: the first is nearly STALE by now, and on GitHub's slow Mac it was (2026-12-24).
        now['read'] = names_read([NamedCar('A', True, (0, 0, 20))], time.perf_counter())
        names._step()
        (_tag, x, y, share) = canvas.shown["A"]
        self.assertEqual((x, share), (800 - 50, 1.0))
        picture = canvas.grab().toImage()
        self.assertEqual(picture.pixelColor(x + 50, y + 10).alpha(), 255)  # the name
        self.assertEqual(picture.pixelColor(10, 10).alpha(), 0)  # nothing else: TSU shows through
        now['read'] = names_read(
            [NamedCar('A', True, (0, 0, 20))], time.perf_counter() - carnames.STALE - 0.1
        )
        names._step()
        self.assertFalse(canvas.isVisible())  # an old read: the race may be over
        names.set_on(False)

    def names(self, ratio=1.0):
        from PySide6.QtGui import QColor, QImage

        from turbohud.overlay.name_canvas import CarNames

        image = QImage(100, 20, QImage.Format_ARGB32_Premultiplied)
        image.fill(QColor('white'))

        class Native:
            def raise_window(self, window):
                pass

        read = names_read([NamedCar('A', True, (0, 0, 20))], time.perf_counter() + 5)
        names = CarNames(lambda: (read, (100, 0, *SIZE), False), Native())
        names.set_tags({'A': Tag(100, 20, b'', image)})
        names.set_on(True)
        self.addCleanup(names.stop)
        names._step()
        return names

    def refresh(self, names):
        from PySide6.QtCore import QCoreApplication, QEvent

        QCoreApplication.sendEvent(names._canvas.windowHandle(), QEvent(QEvent.UpdateRequest))

    def test_placed_at_each_refresh_of_the_screen(self):
        """Out of step with the screen, on a timer, the names shook round the cars on the Mac (the user, 2026-12-21)."""
        names = self.names()
        self.assertIsNotNone(names._refreshes)  # the next refresh asked for
        self.refresh(names)
        self.refresh(names)
        self.assertEqual((len(names._pace.gaps), names._pace.by_screen), (2, 2))
        names._stand_in()  # the timer stands back while the screen refreshes
        self.assertEqual(len(names._pace.gaps), 2)
        names._refreshed -= 1.0  # no refresh for a second: the timer places them
        names._stand_in()
        self.assertEqual((len(names._pace.gaps), names._pace.by_screen), (3, 2))

    def test_layers_keep_qt_from_repainting_at_each_refresh(self):
        """Qt repainted the whole window at each refresh, about 50% of a core over a Retina TSU (2026-12-22): not while
        the names are layers, which Qt never paints. (Offscreen Qt does not repaint at a refresh, so this looks at
        whether the refresh goes on to Qt.)"""
        from PySide6.QtCore import QEvent

        names = self.names()
        canvas, refreshes = names._canvas, names._refreshes
        window = canvas.windowHandle()
        refresh = QEvent(QEvent.UpdateRequest)
        self.assertFalse(refreshes.eventFilter(window, refresh))  # Qt paints them: on to Qt

        class Layers:
            def put(self, shown, ahead, now):
                self.shown = shown

        canvas.layers = Layers()
        self.assertTrue(refreshes.eventFilter(window, refresh))  # no further than the names
        self.assertIn('A', canvas.layers.shown)  # still placed at each refresh
        self.assertEqual(names._pace.by_screen, 2)
        self.assertFalse(refreshes.eventFilter(window, QEvent(QEvent.Paint)))  # anything else goes on

    def test_with_layers_qt_paints_no_picture_of_the_window(self):
        """Each was as large as TSU's picture, empty, and macOS kept up to three (2026-12-24). Without layers Qt paints."""
        from unittest import mock

        from turbohud.overlay import name_canvas

        self.assertTrue(self.names()._canvas.updatesEnabled())  # offscreen: no layers
        layers = mock.Mock()
        with mock.patch.object(name_canvas, 'layers_for', return_value=layers):
            canvas = self.names()._canvas
        self.assertIs(canvas.layers, layers)
        self.assertFalse(canvas.updatesEnabled())
        layers.put.assert_called()  # the names themselves go on

    def test_off_a_late_refresh_shows_nothing(self):
        names = self.names()
        names.set_on(False)
        self.refresh(names)
        self.assertFalse(names._canvas.isVisible())

    def test_half_points_on_a_retina_screen(self):
        names = self.names()
        names.ratio = 2.0
        names._steps = Tags()
        names._steps._paths.take = lambda read, size: None  # no new read: the places below stand
        from turbohud.core.carnames import Spot

        names._steps._spots = {'A': Spot('A', True, 400.3, 300.0, 20.0, 0.0)}
        names._steps._paths._paths = {'A': ((1.0, 400.3, 300.0),)}
        names._steps._chooser.shown, names._steps._chooser.lifts = frozenset('A'), {'A': 0}
        names._step()
        _tag, x, _y, _share = names._canvas.shown['A']
        self.assertEqual(x, 350.5)  # 400.3 less half the name's width, to half a point

    def test_a_small_jump_is_eased_in(self):
        """A new read a little off the way a name went: it goes on from where its layer is and turns towards its place,
        not jumping there (the Mac, 2026-12-21); a large one, as a cut, jumps."""
        from turbohud.overlay.name_canvas import BLEND, Blend, Pace

        pace, drawn = Pace(), tag()
        eased = pace.eased
        blend = Blend(pace)
        blend.apply({'A': (drawn, 100.0, 50.0, 1.0)}, {'A': (200.0, 0.0, 0.05)}, 1.0)
        # 10 ms on its layer is at 102; the new read says 104.
        places, ways = blend.apply({'A': (drawn, 104.0, 50.0, 1.0)}, {'A': (200.0, 0.0, 0.05)}, 1.01)
        self.assertAlmostEqual(places['A'][1], 102.0)
        speed_x, _speed_y, seconds = ways['A']
        self.assertAlmostEqual(speed_x, 200.0 + 2.0 / max(BLEND, 0.05))  # catching up, never past it
        self.assertLessEqual(102.0 + speed_x * seconds, 104.0 + 200.0 * seconds + 1e-9)
        self.assertEqual(eased, [2.0])
        places, _ways = blend.apply({'A': (drawn, 400.0, 50.0, 1.0)}, {}, 1.02, cut=True)
        self.assertEqual(places['A'][1], 400.0)  # a cut of the camera

    def test_a_jump_for_a_frame_and_a_moment_gone_do_not_show(self):
        """A car resetting, or read in TSU's next frame, sent its name off and back; one unread for a moment blinked out (the
        Mac, 2026-12-21). A jump that holds is taken."""
        from turbohud.overlay.name_canvas import HELD, Blend, Pace

        pace, drawn = Pace(), tag()
        blend = Blend(pace)
        still = {'A': (0.0, 0.0, 0.0)}
        blend.apply({'A': (drawn, 100.0, 50.0, 1.0)}, still, 1.0)
        places, _ = blend.apply({'A': (drawn, 300.0, 50.0, 1.0)}, still, 1.01)  # off for a frame
        self.assertEqual(places['A'][1], 100.0)
        places, _ = blend.apply({'A': (drawn, 100.5, 50.0, 1.0)}, still, 1.02)  # back
        self.assertAlmostEqual(places['A'][1], 100.0)
        places, _ = blend.apply({}, still, 1.03)  # gone a moment: on its way, still easing the half point in
        self.assertAlmostEqual(places['A'][1], 100.0, delta=0.5)
        places, _ = blend.apply({}, still, 1.03 + HELD + 0.01)
        self.assertEqual(places, {})
        blend.apply({'A': (drawn, 100.0, 50.0, 1.0)}, still, 2.0)
        blend.apply({'A': (drawn, 300.0, 50.0, 1.0)}, still, 2.01)
        places, _ = blend.apply({'A': (drawn, 300.0, 50.0, 1.0)}, still, 2.01 + HELD)  # it holds: taken
        self.assertEqual(places['A'][1], 300.0)
        self.assertEqual((pace.held, pace.jumps, pace.bridged), (2, 1, 1))

    def test_the_pace_in_the_log(self):
        from turbohud.overlay import name_canvas

        pace = name_canvas.Pace()
        with self.assertLogs('turbohud.overlay.name_canvas', 'INFO') as logged:
            for i, at in enumerate((0.0, 0.008, 0.016, 0.05)):
                pace.picture(at, i % 2 == 0)
            pace.log()
        self.assertIn(
            '3 pictures, 1 of them at a refresh of the screen, 8.0 ms apart in the middle', logged.output[0]
        )
        self.assertIn('slowest 34.0 ms, 1 over 25 ms', logged.output[0])


@unittest.skipUnless(sys.platform == 'darwin' and importlib.util.find_spec('PySide6'), 'the Mac only')
class LayersTests(unittest.TestCase):
    """The Mac's Core Animation layers (name_canvas.Layers), by themselves: no window, nothing on the screen."""

    @classmethod
    def setUpClass(cls):
        WindowTests.setUpClass()

    def test_put_going_on_and_gone(self):
        from PySide6.QtGui import QColor, QImage

        from turbohud.overlay import macos
        from turbohud.overlay.name_canvas import Layers

        image = QImage(80, 40, QImage.Format_ARGB32_Premultiplied)
        image.fill(QColor('white'))
        image.setDevicePixelRatio(2.0)
        a, b = Tag(40, 20, b'', image), Tag(40, 20, b'', image)
        layers = Layers()

        def look(name, selector, restype):
            return macos.send(ctypes.c_void_p(layers.names[name][0]), selector, restype=restype)

        def moving(name):
            return macos.send(
                ctypes.c_void_p(layers.names[name][0]),
                'animationForKey:',
                layers._position,
                argtypes=[ctypes.c_void_p],
            )

        layers.put({'A': (a, 10.5, 20.0, 1.0), 'B': (b, 50.0, 60.0, 0.5)}, {'A': (100.0, 0.0, 0.04)})
        position = look('A', 'position', macos.CGPoint)
        self.assertEqual((position.x, position.y), (10.5, 20.0))
        self.assertAlmostEqual(look('B', 'opacity', ctypes.c_float), 0.5)
        self.assertEqual(look('A', 'contentsScale', ctypes.c_double), 2.0)
        filtered = macos.send(ctypes.c_void_p(layers.names['A'][0]), 'magnificationFilter')
        self.assertEqual(
            ctypes.string_at(macos.send(ctypes.c_void_p(filtered), 'UTF8String')), b'nearest'
        )  # never blended
        self.assertTrue(moving('A'))  # the compositor takes it on
        self.assertFalse(moving('B'))  # standing still
        layers.put({'A': (a, 11.0, 20.0, 1.0)}, {})
        self.assertEqual(set(layers.names), {'A'})
        self.assertFalse(moving('A'))
        layers.close()
        self.assertEqual(layers.names, {})

    def test_from_the_top_left_whatever_the_window(self):
        """In Qt's view, which counts from the top left already, the names stood upside down (the user, 2026-12-21)."""
        from turbohud.overlay import macos
        from turbohud.overlay.name_canvas import Layers

        def flipped(layer):
            return macos.send(ctypes.c_void_p(layer), 'isGeometryFlipped', restype=ctypes.c_bool)

        for parent_flipped in (True, False):
            parent = macos.send(macos.cls('CALayer'), 'layer')
            macos.send(
                ctypes.c_void_p(parent),
                'setGeometryFlipped:',
                parent_flipped,
                restype=None,
                argtypes=[ctypes.c_bool],
            )
            layers = Layers(parent=parent)
            self.assertEqual(flipped(layers.root), not parent_flipped)
        self.assertTrue(flipped(Layers().root))


@unittest.skipUnless(sys.platform == 'win32' and importlib.util.find_spec('PySide6'), 'Windows only')
class NameWindowTests(unittest.TestCase):
    """The real windows in their own thread, off the screen and clear, so nothing shows while the tests run."""

    def test_shown_moved_and_gone(self):
        import ctypes
        from ctypes import wintypes

        from turbohud.overlay.name_windows import TITLE, CarNames, user32

        def rects():
            found, buffer = [], ctypes.create_unicode_buffer(64)

            def each(hwnd, _):
                pid, rect = wintypes.DWORD(), wintypes.RECT()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                user32.GetWindowTextW(wintypes.HWND(hwnd), buffer, 64)
                if (
                    pid.value == os.getpid()
                    and buffer.value == TITLE
                    and user32.IsWindowVisible(wintypes.HWND(hwnd))
                ):
                    user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect))
                    found.append((rect.left, rect.right - rect.left, rect.bottom - rect.top))
                return True

            user32.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(each), 0)
            return found

        def until(wanted):
            end = time.monotonic() + 5
            while not wanted() and time.monotonic() < end:
                time.sleep(0.002)
            self.assertTrue(wanted(), rects())

        area, now = (-30000, -30000, *SIZE), {'read': None}
        names = CarNames(lambda: now['read'] and (now['read'], area, False))
        names.set_tags({'A': tag()})
        names.set_on(True)
        self.addCleanup(names.stop)
        now['read'] = names_read([NamedCar('A', True, (0, 0, 20))], time.perf_counter() + 5)
        until(lambda: rects() == [(-30000 + 800 - 50, 100, 20)])
        self.assertEqual(names.height, SIZE[1])
        now['read'] = names_read([NamedCar('A', True, (3, 0, 20))], time.perf_counter() + 5.1)
        until(lambda: rects() and rects()[0][0] > -30000 + 800)
        now['read'] = None
        until(lambda: rects() == [])
        now['read'] = names_read([NamedCar('A', True, (0, 0, 20))], time.perf_counter() + 6)
        until(lambda: len(rects()) == 1)
        now['read'] = names_read(
            [NamedCar('A', True, (0, 0, 20))], time.perf_counter() - carnames.STALE - 0.1
        )
        until(lambda: rects() == [])  # an old read: the reading thread busy elsewhere
        now['read'] = names_read([NamedCar('A', True, (0, 0, 20))], time.perf_counter() + 5)
        until(lambda: len(rects()) == 1)
        names.set_on(False)
        until(lambda: rects() == [])
        names.stop()
        self.assertFalse(names._thread.is_alive())


if __name__ == '__main__':
    unittest.main()
