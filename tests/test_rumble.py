"""The controller's rumble on curbs and terrain, with a stand-in for SDL's library."""

import ctypes
import math
import struct
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import rumble as core
from turbohud.core.race import RACING, Snapshot
from turbohud.core.settings import Settings, load_settings, save_settings
from turbohud.tsu import client, steampad
from turbohud.tsu import rumble as pads

TRACK, CURB, TERRAIN, PLASTIC = 13, 17, 18, 24


class MotorsTests(unittest.TestCase):
    def test_a_curb_is_fine_and_terrain_strong(self):
        low, high = core.motors(30.0, (CURB, CURB, TRACK, TRACK))
        self.assertEqual(low, 0.0)
        self.assertGreater(high, 0.0)
        terrain = core.motors(30.0, (TERRAIN, TERRAIN, TRACK, TRACK))
        self.assertGreater(terrain[0], high)
        self.assertEqual(
            core.motors(30.0, (PLASTIC, TRACK, TRACK, TRACK)), core.motors(30.0, (CURB, TRACK, TRACK, TRACK))
        )

    def test_nothing_on_the_track_in_the_air_standing_or_not_read(self):
        for speed, layers in (
            (30.0, (TRACK,) * 4),
            (30.0, (None,) * 4),
            (0.5, (TERRAIN,) * 4),
            (None, (TERRAIN,) * 4),
            (30.0, None),
        ):
            self.assertEqual(core.motors(speed, layers), core.STILL)

    def test_stronger_with_speed_and_wheels_and_never_over_full(self):
        slow, fast = core.motors(5.0, (TERRAIN,) * 4), core.motors(35.0, (TERRAIN,) * 4)
        one = core.motors(35.0, (TERRAIN, TRACK, TRACK, TRACK))
        self.assertLess(slow[0], fast[0])
        self.assertLess(one[0], fast[0])
        self.assertLessEqual(max(core.motors(500.0, (TERRAIN,) * 4)), 1.0)
        self.assertGreater(core.motors(-5.0, (TERRAIN,) * 4)[0], 0.0)  # backwards too

    def test_the_strength_from_the_file(self):
        for value, strength in ((60, 60), (0, 10), (500, 100), ('x', 60), (True, 60), (None, 60)):
            self.assertEqual(core.strength_value(value), strength)


class SettingsTests(unittest.TestCase):
    def test_off_at_first_and_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual((Settings().rumble, Settings().rumble_strength), (False, 60))
            save_settings(path, Settings(rumble=True, rumble_strength=85))
            kept = load_settings(path)
            self.assertEqual((kept.rumble, kept.rumble_strength), (True, 85))

    def test_hits_on_other_cars_on_at_first_and_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertTrue(Settings().rumble_contact)
            save_settings(path, Settings(rumble_contact=False))
            self.assertFalse(load_settings(path).rumble_contact)

    def test_soccer_on_at_first_and_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertTrue(Settings().rumble_soccer)
            save_settings(path, Settings(rumble_soccer=False))
            self.assertFalse(load_settings(path).rumble_soccer)


class FeelTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.feel = core.Feel(50, clock=lambda: self.now)

    def test_half_the_strength(self):
        self.assertEqual(self.feel.levels(), core.STILL)
        self.feel.feed(30.0, (TERRAIN,) * 4)
        self.assertAlmostEqual(self.feel.levels()[0], core.motors(30.0, (TERRAIN,) * 4)[0] / 2)

    def test_a_touch_is_held_for_a_moment(self):
        self.feel.feed(30.0, (CURB, TRACK, TRACK, TRACK))
        self.now += 0.04
        self.feel.feed(30.0, (TRACK,) * 4)
        self.assertNotEqual(self.feel.levels(), core.STILL)
        self.now += core.HOLD_SECONDS
        self.feel.feed(30.0, (TRACK,) * 4)
        self.assertEqual(self.feel.levels(), core.STILL)

    def test_it_stops_without_news_and_behind_another_program(self):
        self.feel.feed(30.0, (TERRAIN,) * 4)
        self.feel.quiet = True
        self.assertEqual(self.feel.levels(), core.STILL)
        self.feel.quiet = False
        self.assertNotEqual(self.feel.levels(), core.STILL)
        self.now += core.FRESH_SECONDS + 0.1
        self.assertEqual(self.feel.levels(), core.STILL)

    def test_news_that_stops_is_counted_once(self):
        self.feel.feed(30.0, (TERRAIN,) * 4)
        self.now += core.FRESH_SECONDS + 0.1
        self.feel.levels()
        self.feel.levels()
        self.assertEqual((self.feel.take_lost(), self.feel.take_lost()), (1, 0))
        self.feel.feed(30.0, (TERRAIN,) * 4)
        self.assertNotEqual(self.feel.levels(), core.STILL)  # and back with the news
        self.feel.feed(30.0, (TRACK,) * 4)
        self.now += core.HOLD_SECONDS
        self.feel.feed(30.0, (TRACK,) * 4)
        self.now += 1.0
        self.feel.levels()
        self.assertEqual(self.feel.take_lost(), 0)  # nothing was felt then

    def test_a_hit_over_the_road_for_a_moment(self):
        self.feel.feed(30.0, (TRACK,) * 4)
        self.feel.hit(1.0)
        self.assertEqual(self.feel.levels(), (core.HIT_LOW / 2, core.HIT_HIGH / 2))  # at half the strength
        self.now += core.HIT_SECONDS
        self.feel.feed(30.0, (TERRAIN,) * 4)
        self.assertEqual(self.feel.levels(), tuple(level / 2 for level in core.motors(30.0, (TERRAIN,) * 4)))

    def test_curbs_and_terrain_only_in_races(self):
        self.feel.arena = True
        self.feel.feed(30.0, (TERRAIN, TERRAIN, CURB, CURB))
        self.assertEqual(self.feel.levels(), core.STILL)
        self.feel.hit(1.0)  # another car as ever
        self.assertEqual(self.feel.levels(), (core.HIT_LOW / 2, core.HIT_HIGH / 2))
        self.now += core.HIT_SECONDS
        self.feel.arena = False
        self.feel.feed(30.0, (TERRAIN,) * 4)
        self.assertGreater(self.feel.levels()[0], 0.0)

    def test_beats_one_after_another_without_news_of_the_wheels(self):
        self.feel.beat(((0.0, 0.1, 1.0, 0.4), (0.2, 0.1, 0.6, 0.0)))
        self.assertEqual(self.feel.levels(), (0.5, 0.2))  # at half the strength
        self.now += 0.15
        self.assertEqual(self.feel.levels(), core.STILL)
        self.feel.beat(core.TICK_BEATS)  # the beat still to come stays
        self.now += 0.1
        self.assertAlmostEqual(self.feel.levels()[0], 0.3)
        self.feel.quiet = True
        self.assertEqual(self.feel.levels(), core.STILL)
        self.feel.quiet = False
        self.now += 1.0
        self.assertEqual(self.feel.levels(), core.STILL)


def car(name, x, z, local=False):
    return SimpleNamespace(name=name, position=(x, z), local=local)


class BallTouchesTests(unittest.TestCase):
    """Your car behind the ball, both on the z axis; the ball as (x, y, z, velocity x, velocity z)."""

    STEP = 800  # 0.08 s of the race clock

    def setUp(self):
        self.touches, self.clock = core.BallTouches(), 0

    def see(self, ball, *cars, step=STEP):
        self.clock += step
        return self.touches.update(self.clock, (ball,), cars)

    def test_a_shot_is_felt_once(self):
        me = car('Me', 0, -4, local=True)
        self.assertIsNone(self.see((0, 0, 0, 0, 0), me))
        self.assertAlmostEqual(self.see((0, 0, 1, 0, 20), me), 20)
        self.assertIsNone(self.see((0, 0, 1, 0, 20), me))  # the same ball, read again
        self.assertIsNone(self.see((0, 0, 2.6, 0, 19.5), me))  # rolling out

    def test_a_ball_pushed_along_does_not_buzz(self):
        me = car('Me', 0, -4, local=True)
        self.see((0, 0, 0, 0, 0), me)
        felt = [self.see((0, 0, 0.1 * n, 0, 4.0 * n), me) is not None for n in range(1, 8)]
        self.assertEqual(felt, [True, False, False, False, True, False, False])

    def test_another_car_closer_or_yours_too_far(self):
        me, other = car('Me', 0, -5, local=True), car('Other', 0, -3)
        self.see((0, 0, 0, 0, 0), me, other)
        self.assertIsNone(self.see((0, 0, 1, 0, 20), me, other))
        far = car('Me', 0, -12, local=True)
        self.see((0, 0, 0, 0, 0), far)
        self.assertIsNone(self.see((0, 0, 1, 0, 20), far))

    def test_a_ball_off_the_wall_beside_you(self):
        me = car('Me', 0, -4, local=True)
        self.see((0, 0, 0, 0, 20), me)
        self.assertIsNone(self.see((0, 0, 1, 0, -15), me))  # it comes back towards you

    def test_a_shot_not_straight_away_from_you(self):
        me = car('Me', 0, -3, local=True)
        self.see((0, 0, 0, 10, 0), me)
        self.assertAlmostEqual(
            self.see((1, 0, 0, 30, -5), me), math.hypot(20, 5)
        )  # faster: no wall does that

    def test_the_kickoff_after_a_long_wait(self):
        for z in range(-40, -3):  # you drive up to a ball that lies still
            self.assertIsNone(self.see((0, 0, 0, 0, 0), car('Me', 0, z, local=True)))
        self.assertAlmostEqual(self.see((0, 0, 1, 0, 50), car('Me', 0, -3, local=True)), 50)

    def test_afresh_after_a_jump_in_time_or_without_a_ball(self):
        me = car('Me', 0, -4, local=True)
        self.see((0, 0, 0, 0, 0), me)
        self.assertIsNone(self.see((0, 0, 1, 0, 20), me, step=core.BALL_LOST + 1))
        self.assertIsNone(self.see((0, 0, 1, 0, 0), me, step=-100))
        self.assertIsNone(self.touches.update(self.clock + 100, (), (me,)))
        self.assertIsNone(self.touches.update(self.clock + 200, ((0, 0, 1, 0, 20),), (me,)))
        self.assertIsNone(core.BallTouches().update(1, ((0, 0, 0, 0, 0),), ()))

    def test_harder_shots_are_stronger_and_never_over_full(self):
        soft, hard, most = (core.touch_beats(jump)[0][2:] for jump in (2.0, 15.0, 500.0))
        self.assertLess(soft, hard)
        self.assertEqual(most, (core.TOUCH_LOW[1], core.TOUCH_HIGH[1]))


class SoccerFeelTests(unittest.TestCase):
    def setUp(self):
        self.beats, self.clock = [], 0
        self.feel = core.SoccerFeel(SimpleNamespace(beat=self.beats.append))

    def read(self, goals=(), left=None, fresh=None, ball=(0, 0, 0, 0, 0), play=None, **flags):
        from turbohud.core.soccer import SoccerView
        from turbohud.core.teamscore import TeamLine

        self.clock += 800
        teams = TeamLine(1, 0), TeamLine(2, 0, mine=True)
        flags = {'spectating': False, 'replay': False, **flags}
        soccer = SoccerView(teams, left, goals=goals, fresh=fresh, play=play)
        players = (car('Me', 0, -4, local=True),)
        self.feel.feed(
            SimpleNamespace(clock=self.clock, soccer=soccer, balls=(ball,), players=players, **flags)
        )

    def test_a_goal_of_yours_and_one_against(self):
        from turbohud.core.soccer import Goal

        first, second = Goal(1, 5), Goal(2, 9)
        self.read((first,), fresh=first)  # there before the first look
        self.assertEqual(self.beats, [])
        self.read((first, second), fresh=second)
        self.read((first, second), fresh=second)
        self.assertEqual(self.beats, [core.GOAL_BEATS])
        third = Goal(1, 12)
        self.read((first, second, third), fresh=third)
        self.assertEqual(self.beats[1:], [core.AGAINST_BEATS])

    def test_a_beat_at_the_kickoff_only(self):
        from turbohud.core.soccerplay import KICKOFF, SAVE, Play

        for play in (None, Play(KICKOFF), Play(KICKOFF), None, Play(SAVE, 1, 'Me'), None, Play(KICKOFF)):
            self.read(play=play)
        self.assertEqual(self.beats, [core.KICKOFF_BEATS] * 2)

    def test_a_tick_for_each_of_the_last_seconds(self):
        for tenths in range(320, -1, -1):
            self.read(left=tenths * 1000)
        self.assertEqual(self.beats, [core.TICK_BEATS] * core.LAST_TICKS)
        self.beats.clear()
        self.read(left=100_000)  # a replay moved, or extra time begins
        self.read(left=50_000)
        self.assertEqual(self.beats, [])

    def test_a_touch_but_not_as_the_ball_is_put_back(self):
        from turbohud.core.soccer import Goal

        self.read()
        self.read(ball=(0, 0, 1, 0, 20))
        self.assertEqual(self.beats, [core.touch_beats(20)])
        goal = Goal(1, 5)
        self.read((goal,), fresh=goal)
        self.beats.clear()
        for speed in (0, 20, 0, 20):
            self.read((goal,), fresh=goal, ball=(0, 0, 0, 0, speed))
        self.assertEqual(self.beats, [])

    def test_nothing_while_watching_or_in_another_event(self):
        for flags in ({'replay': True}, {'spectating': True}):
            for left in (100_000, 90_000):
                self.read(left=left, **flags)
        self.feel.feed(None)
        self.feel.feed(SimpleNamespace(spectating=False, replay=False, soccer=None))
        self.assertEqual(self.beats, [])


class ContactsTests(unittest.TestCase):
    """Your car drives up +z; another beside it, `side` to its right, both pointing the same way."""

    def setUp(self):
        self.hits = []
        feel = type('Feel', (), {'hit': lambda _self, share: self.hits.append(share)})()
        self.contacts = core.Contacts(feel)
        self.contacts.quiet = False

    def frame(self, at, side, z=0.0, forward=(0.0, 1.0)):
        from turbohud.core.carnames import NamedCar, NamesRead

        cars = (
            NamedCar('Me', True, (0.0, 0.0, z), (0.0, 1.0)),
            NamedCar('Other', False, (side, 0.0, z), forward),
        )
        self.contacts.feed(NamesRead((), (), cars, at))

    def test_a_touch_is_one_hit_as_strong_as_the_cars_closed(self):
        from turbohud.core.race import CAR_WIDTH

        self.frame(0.0, CAR_WIDTH + 0.5)
        self.frame(0.1, CAR_WIDTH)  # closed 0.5 in 0.1 s: 5 a second
        self.assertEqual(len(self.hits), 1)
        self.assertAlmostEqual(self.hits[0], core.hit_share(5.0))
        self.frame(0.2, CAR_WIDTH - 0.1)  # still touching: no second hit
        self.frame(0.3, CAR_WIDTH + 0.05)  # only just apart: still the same touch
        self.frame(0.4, CAR_WIDTH)
        self.assertEqual(len(self.hits), 1)
        self.frame(0.5, CAR_WIDTH + 0.5)  # apart
        self.frame(0.6, CAR_WIDTH)  # and again
        self.assertEqual(len(self.hits), 2)

    def test_from_a_touch_to_a_hard_hit(self):
        self.assertAlmostEqual(core.hit_share(0.0), core.HIT_LEAST)
        self.assertAlmostEqual(core.hit_share(core.HIT_FULL * 2), 1.0)
        self.assertLess(core.hit_share(2.0), core.hit_share(6.0))

    def test_quiet_without_a_car_of_your_own_or_between_ghosts(self):
        self.contacts.quiet = True
        self.frame(0.0, 3.0)
        self.frame(0.1, 1.0)
        self.assertEqual(self.hits, [])

    def test_nothing_without_the_way_a_car_points(self):
        self.frame(0.0, 3.0, forward=None)
        self.frame(0.1, 1.0, forward=None)
        self.assertEqual(self.hits, [])

    def test_the_same_frame_counts_once(self):
        from turbohud.core.carnames import NamedCar, NamesRead

        cars = (
            NamedCar('Me', True, (0.0, 0.0, 0.0), (0.0, 1.0)),
            NamedCar('Other', False, (1.0, 0.0, 0.0), (0.0, 1.0)),
        )
        read = NamesRead((), (), cars, 1.0)
        self.contacts.feed(read)
        self.contacts.feed(None)  # no frame: starts afresh
        self.contacts.feed(read)
        self.assertEqual(len(self.hits), 2)
        self.contacts.feed(read)
        self.assertEqual(len(self.hits), 2)


class FakeSdl:
    """`joysticks` {number: [is a gamepad, buttons, axes]}, `steam` {path: reports waiting}; what was sent is in
    `rumbled` and `written`."""

    def __init__(self, joysticks=None, steam=None, starts=True):
        self.joysticks = joysticks or {}
        self.steam = steam or {}
        self.starts = starts
        self.hints, self.rumbled, self.written, self.opened = {}, [], [], []
        self.names = {}  # a controller's, else 'Pad'
        self.eightbitdo = False  # whether its HID device is there
        self.eightbitdo_reports = []  # what it has sent
        self.mapped = []  # opened as gamepads, for their buttons
        self.stopped = set()  # those whose rumble fails until they are closed (the Mac's haptics engine)
        self.ended = False
        self.threads = set()
        self._devices = None

    def SDL_SetHint(self, name, value):
        self.hints[name.decode()] = value.decode()

    def SDL_SetMainReady(self):
        pass

    def SDL_Init(self, _flags):
        self.threads.add(threading.get_ident())
        return 0 if self.starts else -1

    def SDL_Quit(self):
        self.ended = True

    def SDL_GetError(self):
        return b'why'

    def SDL_FlushEvents(self, _first, _last):
        pass

    def SDL_JoystickUpdate(self):
        self.threads.add(threading.get_ident())

    def SDL_NumJoysticks(self):
        return len(self.joysticks)

    def SDL_JoystickGetDeviceInstanceID(self, index):
        return list(self.joysticks)[index]

    def SDL_IsGameController(self, index):
        return int(list(self.joysticks.values())[index][0])

    def SDL_GameControllerOpen(self, index):
        self.mapped.append(list(self.joysticks)[index])
        return self.mapped[-1]

    def SDL_GameControllerClose(self, handle):
        self.mapped.remove(handle)

    def SDL_GameControllerGetButton(self, handle, button):
        buttons = self.joysticks[handle][1]
        return buttons[button] if button < len(buttons) else 0

    def SDL_GameControllerGetAxis(self, handle, axis):
        axes = self.joysticks[handle][2]
        return axes[axis] if axis < len(axes) else 0

    def SDL_JoystickOpen(self, index):
        self.opened.append(list(self.joysticks)[index])
        return self.opened[-1]

    def SDL_JoystickClose(self, handle):
        self.opened.remove(handle)
        if handle not in self.mapped:  # SDL keeps it while it is open as a gamepad
            self.stopped.discard(handle)

    def SDL_JoystickName(self, handle):
        return self.names.get(handle, b'Pad')

    def SDL_JoystickHasRumble(self, handle):
        return int(self.names.get(handle) != b'8BitDo Ultimate 2 Wireless')

    def SDL_JoystickRumble(self, handle, low, high, _lasts):
        if handle in self.stopped:
            return -1
        self.rumbled.append((handle, low, high))
        return 0

    def SDL_JoystickNumAxes(self, handle):
        return len(self.joysticks[handle][2])

    def SDL_JoystickNumButtons(self, handle):
        return len(self.joysticks[handle][1])

    def SDL_JoystickNumHats(self, _handle):
        return 0

    def SDL_JoystickGetAxis(self, handle, i):
        return self.joysticks[handle][2][i]

    def SDL_JoystickGetButton(self, handle, i):
        return self.joysticks[handle][1][i]

    def SDL_hid_enumerate(self, _vendor, _product):
        devices = [(path, 0x1304, 0xFF00) for path in self.steam] + [
            (b'mouse', 0x1304, 1),
            (b'old', 0x1142, 0xFF00),
        ]
        self._devices = [pads.HidInfo(path=p, product=product, page=page) for p, product, page in devices]
        if self.eightbitdo:
            self._devices.append(pads.HidInfo(path=b'8bitdo', vendor=0x2DC8, product=0x6012, page=1, usage=5))
        for device, after in zip(self._devices, self._devices[1:]):
            device.next = ctypes.pointer(after)
        return ctypes.pointer(self._devices[0])

    def SDL_hid_free_enumeration(self, _devices):
        pass

    def SDL_hid_open_path(self, path, exclusive):
        assert not exclusive
        return path

    def SDL_hid_set_nonblocking(self, _handle, _on):
        return 0

    def SDL_hid_read(self, handle, buffer, _size):
        reports = self.eightbitdo_reports if handle == b'8bitdo' else self.steam[handle]
        if reports is None:
            return -1
        if not reports:
            return 0
        data = reports.pop(0)
        buffer[: len(data)] = data
        return len(data)

    def SDL_hid_write(self, handle, data, size):
        if handle in self.stopped:
            return -1
        self.written.append((handle, data[:size]))
        return size

    def SDL_hid_close(self, handle):
        self.stopped.discard(handle)


def steam_state(buttons=0, throttle=0):
    return struct.pack('<BBI3h', 0x42, 7, buttons, 0, throttle, 0).ljust(54, b'\0')


class SdlPadsTests(unittest.TestCase):
    def test_only_a_controller_used_lately_rumbles(self):
        sdl = FakeSdl({1: [True, [0], [0, 100]], 2: [True, [0], [0, 0]], 3: [False, [0], [0]]})
        found = pads.SdlPads(sdl)
        found.look(10.0)
        self.assertEqual(sdl.opened, [1, 2])  # not the wheel
        sdl.joysticks[1][2][1] = 20_000  # the throttle
        sdl.joysticks[2][2][1] = 300  # jitter
        found.look(10.1)
        found.rumble(1.0, 0.5, 10.1)
        self.assertEqual(sdl.rumbled, [(1, 0xFFFF, 32768), (2, 0, 0)])
        sdl.rumbled.clear()
        found.rumble(1.0, 0.0, 10.1 + pads.USED_SECONDS)
        self.assertEqual(sdl.rumbled, [(1, 0, 0), (2, 0, 0)])

    def test_flat_out_with_little_steering_it_goes_on(self):
        sdl = FakeSdl({1: [True, [0], [0, 0]], 2: [True, [0], [0, 0]]})
        found = pads.SdlPads(sdl)
        found.look(10.0)
        sdl.joysticks[1][2][1] = sdl.joysticks[2][2][1] = 32_000  # the throttle, held from here on
        found.look(10.1)
        for second in range(11, 80):
            sdl.joysticks[1][2][0] = 3000 if second % 10 < 5 else 0  # a little steering
            sdl.joysticks[2][2][0] = 300 if second % 2 else 0  # jitter: laid down
            found.look(float(second))
        found.rumble(1.0, 0.0, 80.0)
        self.assertEqual(sdl.rumbled, [(1, 0xFFFF, 0), (2, 0, 0)])

    def test_an_8bitdo_by_its_own_report(self):
        sdl = FakeSdl({1: [True, [0], [0]], 2: [True, [0], [0]]})
        sdl.names[1], sdl.eightbitdo = b'8BitDo Ultimate 2 Wireless', True
        found = pads.SdlPads(sdl)
        found.look(10.0)
        found.rumble(0.8, 0.5, 10.0)
        self.assertEqual((sdl.written, sdl.rumbled), ([], [(2, 0, 0)]))  # neither used yet
        found.rumble(0.8, 0.5, 10.0, every=True)
        for tick in range(1, 11):  # the same again every 0.2 s only
            found.rumble(0.8, 0.5, 10.0 + tick * pads.TICK_SECONDS, every=True)
        self.assertEqual(sdl.written, [(b'8bitdo', bytes((5, 80, 50, 0, 0)))] * 2)
        found.rumble(0.0, 0.5, 10.22, every=True)  # changed, but too soon
        found.rumble(0.0, 0.5, 10.24, every=True)
        self.assertEqual(sdl.written[2:], [(b'8bitdo', bytes((5, 0, 50, 0, 0)))])
        found.rumble(0.0, 0.0, 10.25)  # the stop at once, and once
        found.rumble(0.0, 0.0, 10.27)
        self.assertEqual(sdl.written[3:], [(b'8bitdo', bytes((5, 0, 0, 0, 0)))])
        found.rumble(1.0, 1.0, 10.4, every=True)
        found.close()
        self.assertEqual(sdl.written[-1][1], bytes((5, 0, 0, 0, 0)))  # never left on

    def test_an_8bitdo_without_its_device(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        sdl.names[1] = b'8BitDo Ultimate 2 Wireless'
        found = pads.SdlPads(sdl)
        found.look(10.0)
        found.rumble(1.0, 1.0, 10.0, every=True)
        self.assertEqual((sdl.written, sdl.rumbled), ([], [(1, 0xFFFF, 0xFFFF)]))  # as any other

    def test_opened_anew_once_its_rumble_fails(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        found = pads.SdlPads(sdl, pads.SdlPad())
        found.look(10.0, listen=True)
        sdl.joysticks[1][1] = [1]
        found.look(10.1, listen=True)  # used
        sdl.stopped.add(1)  # macOS stops the haptics engine
        with self.assertLogs('turbohud.tsu.rumble', 'INFO') as logged:
            found.rumble(1.0, 1.0, 10.2)
        self.assertIn('opened anew', logged.output[0])
        self.assertEqual((sdl.rumbled, sdl.opened, sdl.mapped), ([], [], []))
        found.look(10.22, listen=True)
        found.rumble(1.0, 1.0, 10.22)  # still the one used lately: no button needed first
        self.assertEqual((sdl.rumbled, sdl.opened, sdl.mapped), ([(1, 0xFFFF, 0xFFFF)], [1], [1]))

    def test_not_opened_anew_all_the_time(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        found = pads.SdlPads(sdl)
        times = 0
        for tick in range(150):  # 3 s, failing all along
            now = 10.0 + tick * pads.TICK_SECONDS
            found.look(now)
            sdl.stopped.add(1)
            found.rumble(1.0, 1.0, now, every=True)
            times += not sdl.opened
        self.assertEqual(times, 2)

    def test_one_that_cannot_rumble_stays_open(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        sdl.names[1] = b'8BitDo Ultimate 2 Wireless'  # without its device: SDL has no rumble for it
        found = pads.SdlPads(sdl)
        found.look(10.0)
        sdl.stopped.add(1)
        found.rumble(1.0, 1.0, 10.0, every=True)
        self.assertEqual(sdl.opened, [1])

    def test_an_8bitdo_opened_anew(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        sdl.names[1], sdl.eightbitdo = b'8BitDo Ultimate 2 Wireless', True
        found = pads.SdlPads(sdl)
        found.look(10.0)
        sdl.stopped.add(b'8bitdo')
        found.rumble(1.0, 1.0, 10.0, every=True)
        found.look(10.02)
        found.rumble(1.0, 1.0, 10.02, every=True)
        self.assertEqual(sdl.written, [(b'8bitdo', bytes((5, 100, 100, 0, 0)))])

    def test_unplugged_and_plugged_in(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        found = pads.SdlPads(sdl)
        found.look(10.0)
        sdl.joysticks = {2: [True, [0], [0]]}
        found.look(10.1)
        self.assertEqual(sdl.opened, [2])


class SdlPadTests(unittest.TestCase):
    def test_a_press_once_and_none_held_from_before(self):
        sdl = FakeSdl({1: [True, [1, 0, 0, 0, 0, 0], [0]], 2: [False, [0], [0]]})
        pad = pads.SdlPad()
        known = pads.SdlPads(sdl, pad)
        known.look(0.0, True)
        self.assertEqual((sdl.mapped, pad.pressed()), ([1], []))  # A held as it was found; no wheel
        sdl.joysticks[1][1][1] = sdl.joysticks[1][1][5] = 1
        known.look(0.1, True)
        known.look(0.2, True)
        self.assertEqual(pad.pressed(), ['pad:B'])  # once, and not the guide button
        self.assertEqual(pad.pressed(), [])
        sdl.joysticks[1][1][1] = 0
        known.look(0.3, True)
        sdl.joysticks[1][1][1] = 1
        known.look(0.4, True)
        self.assertEqual(pad.pressed(), ['pad:B'])

    def test_the_triggers_and_the_stick_finely(self):
        sdl = FakeSdl({1: [True, [0], [0] * 6], 2: [True, [0], [0] * 6]})
        pad = pads.SdlPad()
        known = pads.SdlPads(sdl, pad)
        self.assertEqual((pad.pedals(), pad.steering()), (None, None))  # no controller: TSU's own values
        known.look(0.0, True)
        self.assertEqual((pad.pedals(), pad.steering()), ((0.0, 0.0), 0.0))
        sdl.joysticks[2][2][:] = [-32768, 0, 0, 0, 3277, 16384]
        known.look(0.1, True)
        throttle, brake = pad.pedals()
        self.assertAlmostEqual(throttle, 0.5, places=3)  # the right trigger
        self.assertAlmostEqual(brake, 0.1, places=3)
        self.assertEqual(pad.steering(), -1.0)
        del sdl.joysticks[2]
        known.look(0.2, True)
        self.assertEqual((pad.pedals(), pad.steering()), ((0.0, 0.0), 0.0))  # the other one's
        known.look(0.3)
        self.assertIsNone(pad.pedals())

    def test_a_steam_controllers_own_names(self):
        sdl = FakeSdl({1: [True, [0] * 21, [0]], 2: [True, [0] * 21, [0]]})
        sdl.names[1] = b'Steam Controller Puck'
        pad = pads.SdlPad()
        known = pads.SdlPads(sdl, pad)
        known.look(0.0, True)
        for button in (3, 9, 17, 20):
            sdl.joysticks[1][1][button] = sdl.joysticks[2][1][button] = 1
        known.look(0.1, True)
        self.assertEqual(
            pad.pressed(),
            ['steam:Y', 'steam:L1', 'steam:L4', 'pad:Y', 'pad:LB', 'pad:Paddle 2', 'pad:Touchpad'],
        )
        windows = set(steampad.BUTTONS.values()) - {'Left pad', 'Right pad'}
        self.assertEqual(set(pads.STEAM_BUTTONS.values()), windows)  # so a setting means the same there

    def test_an_8bitdos_extra_buttons(self):
        """PL, PR, L4 and R4 from its own report (SDL 3's SDL_hidapi_8bitdo.c), beside those SDL names."""

        def report(eighth=0, tenth=0, size=34):
            data = bytearray(size)
            data[0], data[8], data[10] = 1, eighth, tenth
            return bytes(data)

        sdl = FakeSdl({1: [True, [0] * 21, [0]], 2: [True, [0] * 21, [0]]})
        sdl.names[1], sdl.eightbitdo = b'8BitDo Ultimate 2 Wireless', True
        pad = pads.SdlPad()
        known = pads.SdlPads(sdl, pad)
        sdl.eightbitdo_reports[:] = [report(eighth=0x20)]
        known.look(0.0, True)
        self.assertEqual(pad.pressed(), [])  # PL held as it was found
        sdl.eightbitdo_reports[:] = [report()]
        known.look(0.1, True)
        sdl.eightbitdo_reports[:] = [report(eighth=0x20), report()]  # pressed and let go between two looks
        known.look(0.2, True)
        known.look(0.3, True)  # no new report
        self.assertEqual(pad.pressed(), ['pad:PL'])
        sdl.eightbitdo_reports[:] = [report(eighth=0x04 | 0x01, tenth=0x03)]
        sdl.joysticks[1][1][0] = 1
        known.look(0.4, True)
        known.look(0.5, True)  # still held
        self.assertEqual(pad.pressed(), ['pad:A', 'pad:L4', 'pad:R4', 'pad:PR'])
        sdl.eightbitdo_reports[:] = [report()]
        known.look(0.6, True)
        sdl.eightbitdo_reports[:] = [report(eighth=0x20, size=12)]  # older firmware: another form
        known.look(0.7, True)
        self.assertEqual(pad.pressed(), [])

    def test_presses_nobody_asks_for_do_not_pile_up(self):
        pad = pads.SdlPad()
        for _ in range(200):
            pad.feed(1, frozenset(), (0, 0, 0))
            pad.feed(1, frozenset({0}), (0, 0, 0))
        self.assertEqual(len(pad.pressed()), pads.PRESSES_KEPT)

    def test_not_listened_to_and_unplugged(self):
        sdl = FakeSdl({1: [True, [0, 0], [0]]})
        pad = pads.SdlPad()
        known = pads.SdlPads(sdl, pad)
        known.look(0.0)
        self.assertEqual(sdl.mapped, [])
        known.look(0.1, True)
        known.look(0.2)  # no longer
        self.assertEqual(sdl.mapped, [])
        sdl.joysticks[1][1][0] = 1
        known.look(0.3, True)  # held as the listening began again
        self.assertEqual(pad.pressed(), [])
        sdl.joysticks.clear()
        known.look(0.4, True)
        self.assertEqual((sdl.mapped, sdl.opened), ([], []))


class SteamPadsTests(unittest.TestCase):
    def test_the_report(self):
        report = pads.steam_report(1.0, 0.5)
        self.assertEqual(len(report), 10)
        self.assertEqual(report, bytes([0x80, 0, 0, 0, 0xFF, 0xFF, 0, 0x00, 0x80, 0]))

    def test_only_a_controller_that_is_on_is_sent_anything_every_40_ms(self):
        sdl = FakeSdl(steam={b'a': [steam_state()], b'b': []})
        found = pads.SteamPads(sdl)
        found.look(10.0)
        found.rumble(0.5, 0.5, 10.0)
        self.assertEqual(sdl.written, [])  # on, but not used yet
        sdl.steam[b'a'].append(steam_state(throttle=30_000))
        found.look(10.1)
        for tick in range(5):
            found.rumble(0.5, 0.5, 10.1 + tick * pads.TICK_SECONDS)
        self.assertEqual([handle for handle, _data in sdl.written], [b'a'] * 3)
        found.rumble(0.0, 0.0, 10.19)
        self.assertEqual(sdl.written[-1], (b'a', pads.steam_report(0, 0)))  # the stop at once

    def test_unplugged(self):
        sdl = FakeSdl(steam={b'a': [steam_state()]})
        found = pads.SteamPads(sdl)
        found.look(10.0)
        sdl.steam[b'a'] = None
        found.look(10.1)
        sdl.steam[b'a'] = [steam_state()]
        found.look(10.0 + pads.STEAM_LOOK_SECONDS)
        found.rumble(0.5, 0.5, 10.0 + pads.STEAM_LOOK_SECONDS, every=True)
        self.assertEqual(len(sdl.written), 1)


class SaidTests(unittest.TestCase):
    def test_a_line_each_half_minute_and_none_while_nothing_is_felt(self):
        said = pads.Said()
        said.tell(5.0, ended=True)  # nothing felt: no line
        with self.assertLogs('turbohud.tsu.rumble', 'INFO') as logged:
            said.felt(0.2, 0.4, 1, True, 10.0)
            said.felt(0.6, 0.4, 0, False, 10.1)
            said.felt(0.1, 0.1, 0, True, 20.0)
            said.tell(39.0)
            self.assertEqual(logged.output, [])
            said.tell(40.0)
            said.tell(80.0)
            said.felt(0.5, 0.0, 0, True, 90.0)
            said.tell(91.0, ended=True)
        self.assertEqual(
            [line.split('rumble: ')[1] for line in logged.output],
            [
                'felt 2 times in 30 s, at most 60% strong, sent to 1 controllers; cut off: no controller used lately 2 times',
                'felt 1 times in 1 s, at most 50% strong, sent to 0 controllers; cut off: no controller used lately 1 times',
            ],
        )

    def test_why_it_was_cut_off(self):
        lost = [2]
        said = pads.Said(lambda: lost.pop() if lost else 0)
        with self.assertLogs('turbohud.tsu.rumble', 'INFO') as logged:
            for at in (10.0, 10.02, 10.5, 10.52):  # the motors stop by themselves in between
                said.felt(0.5, 0.0, 1, at == 10.0, at)
            said.felt(0.5, 0.0, 1, True, 20.0)  # felt again after a rest: not late
            said.tell(20.0, ended=True)
            said.felt(0.5, 0.0, 1, True, 30.0)
            said.tell(31.0, ended=True)
        self.assertTrue(
            logged.output[0].endswith('; cut off: no news of the wheels 2 times, sent too late 1 times')
        )
        self.assertTrue(logged.output[1].endswith('sent to 1 controllers'))

    def test_how_many_were_driven(self):
        sdl = FakeSdl({1: [True, [0], [0]], 2: [True, [0], [0]]})
        found = pads.SdlPads(sdl)
        found.look(10.0)
        self.assertEqual(found.rumble(1.0, 1.0, 10.0), 0)  # neither used yet
        self.assertEqual(found.rumble(1.0, 1.0, 10.0, every=True), 2)


class RumbleTests(unittest.TestCase):
    def wait(self, until):
        end = time.monotonic() + 10
        while not until() and time.monotonic() < end:
            time.sleep(0.005)
        self.assertTrue(until())

    def test_try_it_then_off(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        rumble = pads.Rumble(core.Feel(100), Path('sdl'), lambda _path: sdl, system='win32')
        self.assertFalse(rumble.on)
        rumble.set_on(True)
        rumble.try_out()
        self.wait(lambda: any(low == 0 and high for _pad, low, high in sdl.rumbled))
        self.wait(lambda: any(low for _pad, low, _high in sdl.rumbled))
        rumble.set_on(False)
        self.assertEqual(sdl.rumbled[-1], (1, 0, 0))
        self.assertTrue(sdl.ended)
        self.assertEqual((sdl.opened, rumble.on), ([], False))
        self.assertEqual(len(sdl.threads), 1)  # all of SDL on one thread
        self.assertEqual(sdl.hints['SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS'], '1')

    def test_the_buttons_with_the_rumble_off(self):
        sdl = FakeSdl({1: [True, [0, 0], [0]]}, steam={b'a': []})
        rumble = pads.Rumble(core.Feel(100), Path('sdl'), lambda _path: sdl, system='darwin')
        rumble.listen(True)
        self.assertFalse(rumble.on)
        self.wait(lambda: sdl.mapped)
        self.wait(lambda: rumble.pad._held)
        sdl.joysticks[1][1][1] = 1
        pressed = []
        self.wait(lambda: pressed.extend(rumble.pad.pressed()) or pressed)
        self.assertEqual(pressed, ['pad:B'])
        self.assertFalse(any(low or high for _pad, low, high in sdl.rumbled))
        rumble.set_on(True)  # both, on the same thread
        rumble.try_out()
        self.wait(lambda: any(high for _pad, _low, high in sdl.rumbled))
        rumble.set_on(False)
        self.assertFalse(sdl.ended)  # still listening
        self.wait(lambda: sdl.rumbled[-1] == (1, 0, 0))
        rumble.listen(False)
        self.assertTrue(sdl.ended)
        self.assertEqual((sdl.mapped, sdl.opened, len(sdl.threads)), ([], [], 1))

    def test_started_anew(self):
        sdl = FakeSdl({1: [True, [0], [0]]})
        starts = []
        start = sdl.SDL_Init
        sdl.SDL_Init = lambda flags: (starts.append(dict(sdl.hints)), start(flags))[1]
        sdl.SDL_Quit = lambda: (sdl.hints.clear(), setattr(sdl, 'ended', True))
        rumble = pads.Rumble(core.Feel(100), Path('sdl'), lambda _path: sdl, system='darwin')
        with mock.patch.object(pads, 'RESTART_SECONDS', 0.05):
            rumble.restart()  # before it runs: nothing to start anew
            rumble.set_on(True)
            rumble.listen(True)
            self.wait(lambda: sdl.mapped)
            rumble.restart()
            self.wait(lambda: len(starts) == 2 and sdl.mapped)
        self.assertEqual(starts[0], starts[1])  # its hints too
        self.assertEqual((sdl.opened, sdl.mapped), ([1], [1]))
        rumble.try_out()
        self.wait(lambda: any(high for _pad, _low, high in sdl.rumbled))
        rumble.listen(False)
        rumble.set_on(False)
        self.assertEqual((sdl.opened, len(starts), len(sdl.threads)), ([], 2, 1))

    def test_without_sdl(self):
        rumble = pads.Rumble(core.Feel(), Path('sdl'), lambda _path: FakeSdl(starts=False))
        with self.assertLogs('turbohud.tsu.rumble', 'WARNING'):
            rumble.set_on(True)
            rumble.set_on(False)
        self.assertIsNone(pads.library_path(bundle='/nonexistent'))

    def test_the_real_library_loads(self):
        path = pads.library_path()
        self.assertIsNotNone(path, 'pysdl2-dll is not installed (requirements.txt)')
        pads.load_sdl(path)  # every call is there


class WheelsBetweenReadsTests(unittest.TestCase):
    def test_the_wheels_are_read_while_the_race_runs(self):
        class Reader:
            def __init__(self):
                self.fresh = []

            def own_wheels(self, fresh):
                self.fresh.append(fresh)
                return 30.0, (CURB,) * 4

        live, fed = client.LiveRace(connect=None), []
        reader = live._reader = Reader()
        live._set(Snapshot(RACING, None, True, 0.0))
        live._rest(0.01)
        self.assertEqual(reader.fresh, [])  # the option is off
        live.on_wheels = lambda *wheels: fed.append(wheels)
        began = time.monotonic()
        live._rest(0.15)
        self.assertGreaterEqual(time.monotonic() - began, 0.14)
        self.assertEqual(reader.fresh[:2], [False, True])
        self.assertEqual(fed[0], (30.0, (CURB,) * 4))
        reader.fresh.clear()
        live._set(Snapshot(RACING, None, False, 0.0))  # paused
        live._rest(0.01)
        self.assertEqual(reader.fresh, [])


if __name__ == '__main__':
    unittest.main()
