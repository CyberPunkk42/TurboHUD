"""Start TSU with TurboHUD (turbohud.core.start_game, asked for by the user on 2026-12-06)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import start_game
from turbohud.core.settings import Settings, load_settings, save_settings


class StartTsuTest(unittest.TestCase):
    def test_windows_and_linux_ask_steam_through_its_link(self):
        opened = []
        for system in ('windows', 'linux'):
            self.assertTrue(start_game.start_tsu(system, lambda link: opened.append(link) or True))
        self.assertEqual(opened, ['steam://rungameid/1478340'] * 2)
        self.assertFalse(start_game.start_tsu('windows', lambda link: False))  # no Steam to open it

    def make_bottle(self, home, name, manifest=True, library=False):
        from turbohud.tsu.bottle import BOTTLES

        steamapps = Path(home) / BOTTLES / name / start_game.BOTTLE_STEAM / 'steamapps'
        steamapps.mkdir(parents=True)
        if manifest:
            (steamapps / start_game.MANIFEST).write_text('"AppState" {}')
        if library:
            (steamapps / 'libraryfolders.vdf').write_text(
                '"libraryfolders" { "1" { "apps" { "1478340" "1" } } }'
            )

    def test_the_mac_asks_the_steam_in_the_bottle_that_has_tsu(self):
        with tempfile.TemporaryDirectory() as home:
            self.make_bottle(home, 'Another', manifest=False)
            self.make_bottle(home, 'Steam', manifest=False, library=True)
            self.assertEqual(start_game.tsu_bottle(home), 'Steam')
            started = []
            self.assertTrue(
                start_game.start_tsu(
                    'mac', None, home, popen=lambda cmd, **_: started.append(cmd), wine='/cx/wine'
                )
            )
            self.assertEqual(
                started,
                [
                    [
                        '/cx/wine',
                        '--bottle',
                        'Steam',
                        'C:\\Program Files (x86)\\Steam\\steam.exe',
                        start_game.STEAM_LINK,
                    ]
                ],
            )

    def test_the_mac_without_crossover_or_tsu_starts_nothing(self):
        with tempfile.TemporaryDirectory() as home:
            self.assertIsNone(start_game.tsu_bottle(home))
            self.assertFalse(start_game.start_tsu('mac', None, home, popen=self.fail, wine='/cx/wine'))
            self.make_bottle(home, 'Steam')
            self.assertEqual(start_game.mac_command(home, wine='/cx/wine')[2], 'Steam')


class RunningTest(unittest.TestCase):
    # The user (2026-12-06): TurboHUD closed and started again while TSU ran asked Steam to start TSU again.
    def test_windows_by_its_program(self):
        self.assertTrue(start_game.tsu_running('windows', find_windows=lambda name: 4242))
        self.assertFalse(start_game.tsu_running('windows', find_windows=lambda name: None))

    def test_the_mac_by_wines_command_line(self):
        listing = '  101 /bin/zsh\n  103 C:\\Games\\TSU\\TSU.exe\n'  # Wine shows TSU by its Windows path
        self.assertTrue(start_game.tsu_running('mac', ps=lambda: listing))
        self.assertFalse(start_game.tsu_running('mac', ps=lambda: '  7 /usr/bin/steam\n'))

    def test_linux_by_its_process_name(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / '12').mkdir()
            (Path(root) / '12' / 'comm').write_text('bash\n')
            self.assertFalse(start_game.tsu_running('linux', proc_root=root))
            (Path(root) / '34').mkdir()
            (Path(root) / '34' / 'comm').write_text('TSU.x64\n')
            self.assertTrue(start_game.tsu_running('linux', proc_root=root))

    def test_unknown_where_it_cannot_be_told(self):
        def fails(name):
            raise OSError('no snapshot')

        self.assertIsNone(start_game.tsu_running('windows', find_windows=fails))


class WhenTest(unittest.TestCase):
    def test_only_started_by_hand_with_the_option_on_and_tsu_read(self):
        from turbohud.app import parse_args, wants_tsu_started

        on = Settings(start_tsu=True)
        live = object()
        self.assertTrue(wants_tsu_started(parse_args([]), on, live))
        self.assertFalse(wants_tsu_started(parse_args(['--login']), on, live))  # at login: not the game too
        self.assertFalse(wants_tsu_started(parse_args([]), Settings(), live))  # off by default
        self.assertFalse(wants_tsu_started(parse_args([]), on, None))  # TSU not read here
        self.assertFalse(wants_tsu_started(parse_args(['--seconds', '5']), on, live))  # a test run
        self.assertFalse(wants_tsu_started(SimpleNamespace(), Settings(), live))

    def test_a_start_at_login_while_it_runs_changes_nothing(self):
        from turbohud.app import parse_args, tell_running

        sent = []
        self.assertEqual(tell_running(parse_args(['--login']), send=lambda c: sent.append(c) or 'ok'), 0)
        self.assertEqual(sent, ['ping'])  # not switched to move mode

    def test_the_option_is_saved_and_off_by_default(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(load_settings(path).start_tsu)
            save_settings(path, Settings(start_tsu=True))
            self.assertTrue(load_settings(path).start_tsu)
            path.write_text(json.dumps({'start_tsu': 'yes'}))
            self.assertFalse(load_settings(path).start_tsu)


class InstallerTextTest(unittest.TestCase):
    def test_the_last_step_says_what_starting_turbohud_now_does(self):
        from turbohud.overlay.install_window import installed_text

        self.assertIn('also starts TSU', installed_text('/apps/TurboHUD', True, 'windows', start_tsu=True))
        self.assertNotIn('also starts TSU', installed_text('/apps/TurboHUD', True, 'windows'))

    def test_the_last_step_starts_nothing_and_says_where_to_start_it(self):
        # Asked for by the user on 2026-12-06: starting TurboHUD and TSU right after the install felt forced.
        from turbohud.overlay.install_window import CLOSE, installed_text

        self.assertEqual(CLOSE, 'Close')
        text = installed_text('/apps/TurboHUD', True, 'windows', start_tsu=True)
        self.assertIn('Start it from the Start menu (TurboHUD) whenever you want', text)


if __name__ == '__main__':
    unittest.main()
