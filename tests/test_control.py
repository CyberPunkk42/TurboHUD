import contextlib
import importlib.util
import io
import os
import socket
import sys
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud import app, control
from turbohud.core import hud, presets, settings, simple
from turbohud.core.news import NEWEST
from turbohud.overlay import choose_platform


class UpgradeLayoutTests(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / settings.SETTINGS_FILE

    @staticmethod
    def ink(_text, size):
        return size * 0.7, 0

    def saved(self, **fields):
        place = settings.SectionPlace(100, 200, 300, 155, visible=False, group='A')
        return settings.Settings(sections={'localtime': place}, **fields)

    def test_old_sizes_are_converted_once_and_the_old_file_is_kept(self):
        settings.save_settings(self.path, self.saved())
        old = self.path.read_bytes()
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        place = upgraded.sections['localtime']
        self.assertEqual(place.height, 50)
        self.assertEqual((place.visible, place.group), (False, 'A'))
        self.assertEqual(settings.load_settings(self.path), upgraded)
        backup = f'settings.before-layout-{settings.LAYOUT_VERSION}.json'
        self.assertEqual(self.path.with_name(backup).read_bytes(), old)
        # A second start finds them converted.
        self.assertEqual(app.upgrade_layout(upgraded, self.path, self.ink), upgraded)

    def lap_times(self, layout_version, height):
        place = settings.SectionPlace(100, 200, 500, height)
        return settings.Settings(
            sections={'laptimes': place}, presets={2: {'laptimes': place}}, layout_version=layout_version
        )

    def test_a_tight_lap_times_box_grows_by_its_new_rows_also_in_a_preset(self):
        settings.save_settings(self.path, self.lap_times(2, 300))
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        place = upgraded.sections['laptimes']
        self.assertEqual((place.x, place.y), (100, 200))
        self.assertLessEqual(place.width, 500)  # no wider than its text since layout 7
        # The 4 more rows of 21 px on a box that fits 16 rows and a heading, 354 px at scale 1 (351 before the room
        # under its last row, hud.LIST_ROOM_BELOW, since 2026-12-12).
        self.assertEqual(place.height, round(300 * (354 + 84) / 354))
        self.assertEqual(upgraded.presets[2]['laptimes'], place)
        self.assertEqual(settings.load_settings(self.path).layout_version, settings.LAYOUT_VERSION)

    def test_the_radar_keeps_its_tint_off(self):
        # Layout 9 (2026-12-12): the radar's face became its Tint, off at first (a player: the radar without its box),
        # as a saved radar's tint already was.
        place = settings.SectionPlace(10, 20, 200, 200)
        settings.save_settings(
            self.path,
            settings.Settings(sections={'radar': place}, presets={1: {'radar': place}}, layout_version=8),
        )
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        self.assertFalse(upgraded.sections['radar'].tint)
        self.assertFalse(upgraded.presets[1]['radar'].tint)
        self.assertEqual((upgraded.sections['radar'].width, upgraded.sections['radar'].height), (200, 200))

    def test_section_borders_go_off_once(self):
        # Layout 10 (2026-12-12): builds of that day saved Section borders on, their default then; the line stayed for
        # players after the default became off (reported by the user twice). Off once; a choice after that is kept.
        place = settings.SectionPlace(10, 20, 200, 200)
        settings.save_settings(
            self.path, settings.Settings(sections={'players': place}, borders=True, layout_version=9)
        )
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        self.assertFalse(upgraded.borders)
        self.assertFalse(settings.load_settings(self.path).borders)  # written back
        self.assertEqual(upgraded.layout_version, settings.LAYOUT_VERSION)
        chosen = replace(upgraded, borders=True)  # turned on again on the Look page
        self.assertTrue(app.upgrade_layout(chosen, self.path, self.ink).borders)

    def test_a_section_from_before_tight_boxes_goes_through_both_steps(self):
        old_normal = 14 + 13 + 16 * (13 + 8) + 14 + 14  # the 16 rows and the room for its name
        settings.save_settings(self.path, self.lap_times(1, old_normal * 2))
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        section = next(s for s in hud.RACE_SECTIONS if s.name == 'laptimes')
        self.assertEqual(upgraded.sections['laptimes'].height, 2 * hud.tight_height(section, 1.0, self.ink))

    def test_other_sections_keep_their_size_in_layout_3(self):
        place = settings.SectionPlace(1, 2, 300, 40)
        current = settings.Settings(sections={'localtime': place}, layout_version=2)
        settings.save_settings(self.path, current)
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        self.assertEqual(upgraded.sections['localtime'], place)

    def test_a_lap_times_box_from_layout_3_keeps_its_size(self):
        settings.save_settings(self.path, self.lap_times(3, 300))
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        self.assertEqual(upgraded.sections['laptimes'].height, 300)

    def test_the_track_map_gets_its_dark_square_once_also_in_a_preset(self):
        place = settings.SectionPlace(10, 20, 240, 240, tint=False)  # saved when its tint meant nothing
        old = settings.Settings(
            sections={'trackmap': place}, presets={1: {'trackmap': place}}, layout_version=3
        )
        settings.save_settings(self.path, old)
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        self.assertTrue(upgraded.sections['trackmap'].tint)
        self.assertTrue(upgraded.presets[1]['trackmap'].tint)
        self.assertEqual(upgraded.sections['trackmap'], replace(place, tint=True))
        # Turned off afterwards, it stays off.
        off = replace(upgraded, sections={'trackmap': place})
        self.assertFalse(app.upgrade_layout(off, self.path, self.ink).sections['trackmap'].tint)

    def test_the_last_and_best_lap_grows_by_its_sector_bars_once(self):
        place = settings.SectionPlace(100, 200, 400, 50)
        old = settings.Settings(sections={'times': place}, presets={3: {'times': place}}, layout_version=4)
        settings.save_settings(self.path, old)
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        times = next(s for s in hud.RACE_SECTIONS if s.name == 'times')
        grown = hud.sector_bar_place(times, (100, 200, 400, 50), 1.0, self.ink)
        self.assertGreater(grown[3], 50)
        self.assertEqual((upgraded.sections['times'].x, upgraded.sections['times'].height), (100, grown[3]))
        self.assertEqual(upgraded.presets[3]['times'], upgraded.sections['times'])
        self.assertEqual(app.upgrade_layout(upgraded, self.path, self.ink), upgraded)

    def test_converted_sizes_stay(self):
        current = self.saved(layout_version=settings.LAYOUT_VERSION)
        self.assertEqual(app.upgrade_layout(current, self.path, self.ink), current)
        self.assertFalse(self.path.exists())

    def test_a_first_start_has_nothing_to_convert(self):
        upgraded = app.upgrade_layout(settings.Settings(), self.path, self.ink)
        self.assertEqual(upgraded.layout_version, settings.LAYOUT_VERSION)
        self.assertFalse(self.path.exists())

    def test_a_section_it_does_not_know_stays_as_it_was(self):
        place = settings.SectionPlace(1, 2, 300, 155)
        settings.save_settings(self.path, settings.Settings(sections={'unknown': place}))
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)
        self.assertEqual(upgraded.sections['unknown'], place)

    def test_text_sizes_come_from_the_boxes_the_common_one_global(self):
        # Asked for by the user on 2026-11-13: a global text size, a section's own where it differs.
        sections = {s.name: s for s in hud.RACE_SECTIONS}

        def box_for(name, font):
            return hud.text_box(sections[name], (0, 0, 0, 0), font, self.measure, self.ink)

        def place(name, font):
            x, y, width, height = box_for(name, font)
            return settings.SectionPlace(x, y, width, height)

        old = settings.Settings(
            sections={
                'lap': place('lap', 16),
                'players': place('players', 16),
                'laptimes': place('laptimes', 20),
                'trackmap': settings.SectionPlace(5, 5, 240, 240, tint=True),
            },
            presets={1: {'players': place('players', 26)}},
            layout_version=5,
        )
        settings.save_settings(self.path, old)
        upgraded = app.upgrade_layout(old, self.path, self.ink, self.measure)
        self.assertEqual(upgraded.font_size, 16)  # what most have
        fonts = {name: p.font for name, p in upgraded.sections.items()}
        self.assertEqual(fonts, {'lap': None, 'players': None, 'laptimes': 20, 'trackmap': None})
        self.assertEqual(upgraded.presets[1]['players'].font, 26)
        kept = settings.load_settings(
            self.path
        )  # kept in the file, with the Arena standings beside the Standings
        self.assertEqual(kept.sections.pop('arenatimes'), upgraded.sections['laptimes'])
        self.assertEqual(kept, upgraded)

    @staticmethod
    def measure(text, size):
        return len(text) * size * 0.6

    def test_a_file_that_cannot_be_written_still_gives_the_converted_sizes(self):
        missing = self.path.parent / 'none' / settings.SETTINGS_FILE
        with self.assertLogs('turbohud', level='WARNING'):
            upgraded = app.upgrade_layout(self.saved(), missing, self.ink)
        self.assertEqual(upgraded.sections['localtime'].height, 50)


class FakeTurboHUD:
    """A socket that answers like a running TurboHUD and notes the commands."""

    def __init__(self, path, answer='ok'):
        self.path, self.answer, self.got = path, answer, []
        control.prepare_folder(path)
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(str(path))
        self.server.listen(4)
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            with conn:
                self.got.append(conn.recv(256).decode().strip())
                conn.sendall(self.answer.encode() + b'\n')

    def close(self):
        self.server.close()


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = control.control_path({'XDG_RUNTIME_DIR': self.folder}, 'linux', uid=1000)

    def test_path_in_the_private_runtime_folder(self):
        self.assertEqual(self.path, Path(self.folder) / 'turbohud' / 'control.sock')
        self.assertEqual(
            control.control_path({}, 'linux', uid=1000), Path('/tmp/turbohud-1000/turbohud/control.sock')
        )

    def test_windows_a_named_pipe_per_user_without_the_name_in_it(self):
        own = control.control_path({'USERDOMAIN': 'HOME', 'USERNAME': 'Ada'}, 'win32')
        self.assertTrue(own.startswith(control.PIPE_PREFIX))
        self.assertNotIn('ada', own.lower())
        self.assertEqual(own, control.control_path({'USERDOMAIN': 'home', 'USERNAME': 'ADA'}, 'win32'))
        self.assertNotEqual(own, control.control_path({'USERDOMAIN': 'HOME', 'USERNAME': 'Bob'}, 'win32'))

    def test_windows_nothing_running_answers_none_at_once(self):
        name = control.PIPE_PREFIX + 'test-none-' + str(os.getpid())
        self.assertIsNone(control.send('ping', name))

    @unittest.skipUnless(hasattr(socket, 'AF_UNIX'), 'the control socket is for macOS and Linux')
    def test_send_reaches_the_running_turbohud(self):
        fake = FakeTurboHUD(self.path)
        try:
            self.assertEqual(control.send('toggle', self.path), 'ok')
            self.assertEqual(fake.got, ['toggle'])
            self.assertEqual(os.stat(self.path.parent).st_mode & 0o777, 0o700)
        finally:
            fake.close()

    @unittest.skipUnless(hasattr(socket, 'AF_UNIX'), 'the control socket is for macOS and Linux')
    def test_nothing_running(self):
        self.assertIsNone(control.send('quit', self.path))
        control.prepare_folder(self.path)
        self.path.write_text('')  # left behind, nobody listening
        self.assertIsNone(control.send('quit', self.path))
        with self.assertRaises(ValueError):
            control.send('format the disk', self.path)


@unittest.skipUnless(sys.platform == 'win32' and importlib.util.find_spec('PySide6'), 'a named pipe: Windows')
class WindowsPipeTests(unittest.TestCase):
    """The command line reaches a running TurboHUD on Windows too, through a named pipe (asked for by the
    user on 2026-12-08: a key of one's own, through a key tool, where another program has TurboHUD's)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_a_command_reaches_the_running_turbohud_and_gets_its_answer(self):
        from PySide6.QtCore import QCoreApplication
        from PySide6.QtNetwork import QLocalServer

        name = control.PIPE_PREFIX + 'test-' + str(os.getpid())
        got = []

        def on_command(command):
            got.append(command)
            return 'ok' if command == 'standings' else 'preset 2 is empty: save it first'

        self.assertTrue(app.listen_for_commands(self.app, on_command, name))
        for command, wanted in (('standings', 'ok'), ('preset2', 'preset 2 is empty: save it first')):
            answers = []
            sender = threading.Thread(target=lambda c=command, a=answers: a.append(control.send(c, name)))
            sender.start()
            while sender.is_alive():
                QCoreApplication.processEvents()
            self.assertEqual(answers, [wanted])
        self.assertEqual(got, ['standings', 'preset2'])
        for server in self.app.findChildren(QLocalServer):  # as at a quit
            if server.fullServerName() == name:
                server.close()
        self.assertIsNone(control.send('ping', name))


class CommandLineTests(unittest.TestCase):
    def test_commands_go_to_the_running_turbohud(self):
        sent = []

        def send(command):
            sent.append(command)
            return 'ok'

        self.assertEqual(app.tell_running(app.parse_args(['--toggle']), send), 0)
        self.assertEqual(app.tell_running(app.parse_args(['--quit']), send), 0)
        self.assertEqual(sent, ['toggle', 'quit'])

    def test_a_second_start_switches_the_running_one_to_move_mode(self):
        sent = []

        def send(command):
            sent.append(command)
            return 'ok'

        # The fake's answer, not a real TurboHUD: its message is caught, so a test run never prints
        # "already running: switched it to move mode" as if it had switched the player's one.
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(app.tell_running(app.parse_args([]), send), 0)
        self.assertEqual(sent, ['ping', 'move'])
        self.assertIn('switched it to move mode', out.getvalue())

    def test_with_none_running_a_start_starts_and_a_command_fails(self):
        def send(command):
            return None

        self.assertIsNone(app.tell_running(app.parse_args([]), send))
        self.assertIsNone(app.tell_running(app.parse_args(['--move']), send))
        self.assertEqual(app.tell_running(app.parse_args(['--toggle']), send), 1)

    def test_one_command_at_a_time(self):
        with self.assertRaises(SystemExit):
            app.parse_args(['--toggle', '--quit'])
        with self.assertRaises(SystemExit):
            app.parse_args(['--toggle', '--preset', '1'])

    def test_a_preset_goes_to_the_running_turbohud(self):
        sent = []

        def send(command):
            sent.append(command)
            return 'ok'

        self.assertEqual(app.tell_running(app.parse_args(['--preset', '2']), send), 0)
        self.assertEqual(sent, ['preset2'])

    def test_the_standings_view_switches_in_the_running_turbohud(self):
        # Asked for by the user on 2026-12-04: Ctrl+Shift+S, or this command where there are no shortcuts.
        sent = []

        def send(command):
            sent.append(command)
            return 'ok'

        self.assertEqual(app.tell_running(app.parse_args(['--standings']), send), 0)
        self.assertEqual(sent, ['standings'])
        self.assertIn('standings', control.COMMANDS)
        with self.assertRaises(SystemExit):
            app.parse_args(['--standings', '--quit'])

    def test_only_presets_that_exist(self):
        with self.assertRaises(SystemExit):
            app.parse_args(['--preset', '11'])
        self.assertTrue(set(control.COMMANDS) >= {f'preset{key}' for key in settings.PRESET_KEYS})

    def test_the_command_takes_a_layouts_key(self):
        """0 to 9 as Ctrl+Shift with it (asked for by the user on 2026-12-23); 10, preset 10's before, is its 0 now."""
        for given, sent in (('9', 'preset9'), ('0', 'preset0'), ('10', 'preset0')):
            self.assertEqual(app.command_of(app.parse_args(['--preset', given])), sent)
        self.assertIsNone(app.command_of(app.parse_args([])))

    def test_an_empty_preset_is_reported(self):
        self.assertEqual(
            app.tell_running(app.parse_args(['--preset', '1']), lambda _: 'preset 1 is empty: save it first'),
            1,
        )


class PlatformTests(unittest.TestCase):
    def test_xwayland_on_wayland_desktops_other_than_hyprland(self):
        kde = {'WAYLAND_DISPLAY': 'wayland-0', 'DISPLAY': ':0', 'XDG_SESSION_TYPE': 'wayland'}
        self.assertEqual(choose_platform(kde, 'linux'), 'xcb')

    def test_left_alone_otherwise(self):
        hyprland = {'WAYLAND_DISPLAY': 'wayland-1', 'DISPLAY': ':1', 'HYPRLAND_INSTANCE_SIGNATURE': 'x'}
        self.assertIsNone(choose_platform(hyprland, 'linux'))
        self.assertIsNone(choose_platform({'DISPLAY': ':0'}, 'linux'))  # X11 session
        self.assertIsNone(
            choose_platform({'WAYLAND_DISPLAY': 'w', 'DISPLAY': ':0', 'QT_QPA_PLATFORM': 'wayland'}, 'linux')
        )
        self.assertIsNone(
            choose_platform(
                {'WAYLAND_DISPLAY': 'w', 'DISPLAY': ':0', 'TURBOHUD_PLATFORM': 'wayland'}, 'linux'
            )
        )
        self.assertIsNone(choose_platform({'WAYLAND_DISPLAY': 'w'}, 'linux'))  # no XWayland
        self.assertIsNone(choose_platform({'WAYLAND_DISPLAY': 'w', 'DISPLAY': ':0'}, 'darwin'))


SHIPPED = Path(__file__).resolve().parents[1] / 'assets' / 'presets'


class HelpTests(unittest.TestCase):
    def test_the_panel_says_how_to_switch_without_shortcuts(self):
        self.assertIn('--toggle', ' '.join(hud.help_lines(shortcuts=False, commands=True)))
        self.assertNotIn('--toggle', ' '.join(hud.help_lines(shortcuts=True, commands=True)))


class FirstStartLayoutTests(unittest.TestCase):
    """A first start gets the shipped layout for its screen (asked for by the user on 2026-11-13)."""

    @staticmethod
    def measure(text, size):
        return len(text) * size * 0.6

    @staticmethod
    def ink(_text, size):
        return size * 0.7, size * 0.2

    def layout(self, screen):
        return app.first_start_layout(settings.Settings(), screen, hud.RACE_SECTIONS, self.measure, self.ink)

    def test_every_section_placed_on_the_screen(self):
        for screen in ((0, 0, 1920, 1080), (0, 0, 5120, 1440), (1920, 0, 2560, 1440), (0, 0, 1366, 768)):
            with self.subTest(screen=screen):
                result = self.layout(screen)
                self.assertEqual(set(result.sections), {s.name for s in hud.RACE_SECTIONS})
                for name, place in result.sections.items():
                    inside = screen[0] <= place.x and place.x + place.width <= screen[0] + screen[2]
                    self.assertTrue(inside and screen[1] <= place.y <= screen[1] + screen[3], name)

    def test_car_status_off_where_fuel_is(self):
        # Asked for by the user on 2026-11-20: one box for the four, turned on in place of them.
        sections = self.layout((0, 0, 1920, 1080)).sections
        status, fuel = sections['carstatus'], sections['fuel']
        self.assertFalse(status.visible)
        self.assertEqual((status.x, status.y, status.font), (fuel.x, fuel.y, fuel.font))
        here = (1, 2, 3, 4)
        # Pit stop (2026-12-16) starts there too, off.
        self.assertEqual(app.in_fuels_place({'fuel': here}), {'carstatus': here, 'pitstop': here})
        placed = {'fuel': here, 'carstatus': (5, 6, 7, 8), 'pitstop': here}
        self.assertEqual(app.in_fuels_place(placed), {})
        self.assertFalse(sections['pitstop'].visible)
        self.assertEqual(app.in_fuels_place({}), {})
        # Session points (2026-12-11): off at first, where Nearby cars is.
        self.assertEqual(
            app.in_fuels_place({'players': (9, 8, 7, 6)}),
            {name: (9, 8, 7, 6) for name in ('points', 'flagfeed')},
        )  # and the Flag feed (2026-12-30)
        self.assertFalse(sections['points'].visible)

    def test_the_common_text_size_is_the_global_one(self):
        result = self.layout((0, 0, 5120, 1440))
        fonts = [p.font for p in result.sections.values()]
        self.assertIn(None, fonts)  # those with the common size follow the global one
        self.assertNotIn(result.font_size, fonts)

    def test_without_shipped_layouts_nothing_changes(self):
        empty = Path(tempfile.mkdtemp())
        before = settings.Settings()
        after = app.first_start_layout(
            before, (0, 0, 1920, 1080), hud.RACE_SECTIONS, self.measure, self.ink, empty
        )
        self.assertEqual(after, before)


class StartingPresetsTests(unittest.TestCase):
    """A first start also gets TurboHUD's starting presets, the user's five, fitted to the screen,
    with their names and Load by itself choices (asked for by the user on 2026-11-20)."""

    measure = staticmethod(FirstStartLayoutTests.measure)
    ink = staticmethod(FirstStartLayoutTests.ink)

    def start(self, before, screen=(0, 0, 1920, 1080)):
        return app.with_starting_presets(before, screen, hud.RACE_SECTIONS, self.measure, self.ink)

    def test_a_file_for_every_shipped_size_with_five_named_presets(self):
        # Asked for by the user on 2026-12-10: each size fitted and checked in the app, not only fitted at a start.
        known = {s.name for s in hud.RACE_SECTIONS}
        for size in presets.SCREENS:
            with self.subTest(size=size):
                found = presets.read_starting(SHIPPED / presets.STARTING_FOLDER / presets.starting_name(size))
                self.assertEqual(tuple(found.size), tuple(size))
                self.assertEqual(sorted(found.kept), [1, 2, 3, 4, 5])
                self.assertEqual(sorted(found.names), [1, 2, 3, 4, 5])
                self.assertEqual(found.auto.get('race'), 4)
                self.assertEqual(sorted(found.styles), [1, 2, 3, 4, 5])  # each preset's HUD style with it
                for places in found.kept.values():
                    self.assertTrue(set(places) <= known)
                    shown = {n: (p.x, p.y, p.width, p.height) for n, p in places.items() if p.visible}
                    for x, y, width, height in shown.values():
                        self.assertTrue(0 <= x and x + width <= size[0] and 0 <= y and y + height <= size[1])

    def test_the_nearest_size_for_another_screen(self):
        self.assertEqual(presets.starting_for((2560, 1080), SHIPPED).size, (1920, 1080))  # 21:9 nearest 16:9
        self.assertEqual(presets.starting_for((3440, 1440), SHIPPED).size, (2560, 1440))
        self.assertEqual(presets.starting_for((5120, 1440), SHIPPED).size, (5120, 1440))
        self.assertIsNone(presets.starting_for((1920, 1080), Path(tempfile.mkdtemp())))

    def test_their_styles_and_fonts_come_with_them(self):
        started = self.start(settings.Settings())
        found = presets.starting_for((1920, 1080), SHIPPED)
        self.assertEqual(started.preset_styles, found.styles)
        self.assertEqual(started.preset_fonts, found.fonts)

    def test_fitted_to_the_screen_on_it(self):
        for screen in ((0, 0, 1920, 1080), (1920, 0, 2560, 1440), (0, 0, 5120, 1440)):
            with self.subTest(screen=screen):
                started = self.start(settings.Settings(), screen)
                self.assertEqual(sorted(started.presets), [1, 2, 3, 4, 5])
                self.assertEqual(started.auto_presets.get('race'), 4)
                self.assertEqual(started.preset_keys, {1: 1, 2: 2, 3: 3, 4: 4, 5: 5})
                for places in started.presets.values():
                    for place in places.values():
                        self.assertGreaterEqual(place.x, screen[0])
                        self.assertLessEqual(place.x + place.width, screen[0] + screen[2])
                        self.assertLessEqual(place.y + place.height, screen[1] + screen[3])

    def test_the_standings_columns_come_with_them(self):
        kept = presets.starting_for((1920, 1080), SHIPPED).kept
        started = self.start(settings.Settings())
        for number, places in kept.items():
            self.assertEqual(started.presets[number]['laptimes'].columns, places['laptimes'].columns)

    def test_a_players_own_presets_and_choices_stay(self):
        own = settings.Settings(presets={2: {'lap': settings.SectionPlace(1, 2, 300, 40)}})
        self.assertEqual(self.start(own), own)
        chosen = settings.Settings(auto_presets={'race': 1})
        self.assertEqual(self.start(chosen).auto_presets, {'race': 1})

    def test_without_the_file_nothing_changes(self):
        before = settings.Settings()
        empty = Path(tempfile.mkdtemp())
        after = app.with_starting_presets(
            before, (0, 0, 1920, 1080), hud.RACE_SECTIONS, self.measure, self.ink, empty
        )
        self.assertEqual(after, before)


class StartLayoutTests(unittest.TestCase):
    """A layout in customization/display_presets for the screen's size is taken at a start, once
    each time it is new or changed (asked for by the user on 2026-11-13)."""

    measure = staticmethod(FirstStartLayoutTests.measure)
    ink = staticmethod(FirstStartLayoutTests.ink)
    screen = (0, 0, 1920, 1080)

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.own = {s.name: settings.SectionPlace(100, 200, 300, 40) for s in hud.RACE_SECTIONS}

    def start(self, before):
        return app.start_layout(before, self.screen, hud.RACE_SECTIONS, self.measure, self.ink, self.folder)

    def test_own_layout_taken_once(self):
        presets.save_file(self.folder / '1920x1080.json', self.own, (1920, 1080), 13)
        first = self.start(settings.Settings())
        self.assertEqual(first.sections['speed'].x, 100)
        self.assertTrue(first.applied_preset)
        moved = replace(first, sections={**first.sections, 'speed': replace(first.sections['speed'], x=5)})
        self.assertEqual(self.start(moved), moved)  # moving sections afterwards sticks

    def test_a_first_start_with_ones_own_file_gets_the_starting_presets_too(self):
        presets.save_file(self.folder / '1920x1080.json', self.own, (1920, 1080), 13)
        first = self.start(settings.Settings())
        self.assertEqual(first.sections['speed'].x, 100)  # one's own layout
        self.assertEqual(sorted(first.presets), [1, 2, 3, 4, 5])
        again = self.start(replace(first, presets={}))  # not a first start: none added
        self.assertEqual(again.presets, {})

    def test_changed_file_taken_again(self):
        presets.save_file(self.folder / '1920x1080.json', self.own, (1920, 1080), 13)
        first = self.start(settings.Settings())
        changed = {**self.own, 'speed': settings.SectionPlace(600, 200, 300, 40)}
        presets.save_file(self.folder / '1920x1080.json', changed, (1920, 1080), 13)
        self.assertEqual(self.start(first).sections['speed'].x, 600)

    def shipped(self):
        """A first start's settings: the screen's layout and the starting presets."""
        laid = app.first_start_layout(
            settings.Settings(), self.screen, hud.RACE_SECTIONS, self.measure, self.ink
        )
        laid = app.with_starting_presets(laid, self.screen, hud.RACE_SECTIONS, self.measure, self.ink)
        return replace(
            laid, simple_menu=True, setup_due=True, news_seen=NEWEST
        )  # a new player's menu, its questions first

    def test_no_starting_preset_has_a_section_on_another(self):
        # The user, 2026-12-27: sections must not overlap while they are shown.
        for screen in ((1366, 768), (1920, 1080), (2560, 1440), (3440, 1440), (5120, 1440)):
            laid = app.with_starting_presets(
                settings.Settings(), (0, 0, *screen), hud.RACE_SECTIONS, self.measure, self.ink
            )
            for number, places in laid.presets.items():
                self.assertEqual(simple.overlapping(places), set(), f'{screen}: {number}')

    def test_other_size_not_taken(self):
        presets.save_file(self.folder / '2560x1440.json', self.own, (2560, 1440), 13)
        self.assertEqual(self.start(settings.Settings()), self.shipped())

    def test_default_files_never_replace_placed_sections(self):
        presets.default_files(self.folder, SHIPPED)  # as at every start (2026-11-15)
        placed = replace(settings.Settings(), sections={'speed': settings.SectionPlace(1, 2, 3, 4)})
        self.assertEqual(self.start(placed), placed)

    def test_first_start_with_default_files_takes_the_one_for_the_screen(self):
        presets.default_files(self.folder, SHIPPED)
        shipped = self.shipped()
        made = presets.load_file(self.folder / '1920x1080 (TurboHUD default).json')[1]
        first = self.start(settings.Settings())
        self.assertEqual(first, shipped)
        self.assertEqual(first.sections['speed'].x, made['speed'].x)
        self.assertEqual(first.sections['speed'].y, made['speed'].y)

    def test_own_layout_wins_over_default_files(self):
        presets.default_files(self.folder, SHIPPED)
        presets.save_file(self.folder / '1920x1080.json', self.own, (1920, 1080), 13)
        self.assertEqual(self.start(settings.Settings()).sections['speed'].x, 100)

    def test_placed_sections_kept_without_own_layout(self):
        placed = replace(settings.Settings(), sections={'speed': settings.SectionPlace(1, 2, 3, 4)})
        self.assertEqual(self.start(placed), placed)


class NearbyShortListUpgradeTests(unittest.TestCase):
    """Layout 8: Nearby cars no taller than its short list's 4 rows, on by default since 2026-11-15."""

    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / settings.SETTINGS_FILE

    @staticmethod
    def ink(_text, size):
        return size * 0.7, 0

    def upgraded(self, **fields):
        tall = settings.SectionPlace(10, 20, 400, 300, font=14)
        clock = settings.SectionPlace(10, 500, 200, 300)
        saved = settings.Settings(
            sections={'players': tall, 'localtime': clock},
            presets={3: {'players': tall}},
            layout_version=7,
            **fields,
        )
        settings.save_settings(self.path, saved)
        return app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink)

    def test_its_box_shrinks_to_four_rows_also_in_presets(self):
        from dataclasses import replace as changed

        from turbohud.core.hud import RACE_SECTIONS, font_scale, players_section, tight_height

        upgraded = self.upgraded()
        players = next(s for s in RACE_SECTIONS if s.name == 'players')
        four = tight_height(players_section(changed(players, spacing=1.0), True), font_scale(14), self.ink)
        place = upgraded.sections['players']
        self.assertEqual((place.x, place.y, place.width, place.height), (10, 20, 400, four))
        self.assertEqual(upgraded.presets[3]['players'], place)
        self.assertEqual(upgraded.sections['localtime'].height, 300)  # not Nearby cars

    def test_with_the_long_list_kept_the_box_stays(self):
        self.assertEqual(self.upgraded(nearby_short=False).sections['players'].height, 300)


class NarrowerStandingsTests(unittest.TestCase):
    """Layout 7: the standings and nearby cars no wider than their text needs (2026-11-15)."""

    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / settings.SETTINGS_FILE

    @staticmethod
    def ink(_text, size):
        return size * 0.7, 0

    @staticmethod
    def measure(text, size):
        return len(text) * size * 0.6

    def test_wide_boxes_become_as_wide_as_their_text_also_in_presets(self):
        from turbohud.core.hud import RACE_SECTIONS, base_size, font_scale

        wide = settings.SectionPlace(10, 20, 2000, 400, font=20)
        clock = settings.SectionPlace(10, 500, 900, 60)
        saved = settings.Settings(
            sections={'laptimes': wide, 'players': wide, 'localtime': clock},
            presets={1: {'laptimes': wide}},
            layout_version=6,
        )
        settings.save_settings(self.path, saved)
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink, self.measure)
        laptimes = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        needed = base_size(laptimes, font_scale(20), self.measure)[0]
        self.assertEqual(upgraded.sections['laptimes'].width, needed)
        self.assertEqual(upgraded.presets[1]['laptimes'].width, needed)
        self.assertLess(upgraded.sections['players'].width, 2000)
        self.assertEqual(upgraded.sections['localtime'].width, 900)  # not one of them
        self.assertEqual(upgraded.sections['laptimes'].height, 400)  # only the width

    def test_a_box_already_narrow_enough_stays(self):
        narrow = settings.SectionPlace(10, 20, 100, 400)
        settings.save_settings(self.path, settings.Settings(sections={'laptimes': narrow}, layout_version=6))
        upgraded = app.upgrade_layout(settings.load_settings(self.path), self.path, self.ink, self.measure)
        self.assertEqual(upgraded.sections['laptimes'].width, 100)
