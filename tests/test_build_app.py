import contextlib
import hashlib
import importlib.util
import io
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT))

import build_app

from turbohud import app


class LicenceTests(unittest.TestCase):
    """TurboHUD's licence, chosen by the user on 2026-12-05, ships in every download."""

    def test_the_licence_is_the_gpl_with_the_owners_credit(self):
        # GPL-3.0 with the owner's credit kept (section 7), chosen by the user on 2026-12-05.
        licence = build_app.LICENSE.read_text(encoding='utf-8')
        self.assertEqual(
            licence, (build_app.LICENSES / 'GPL-3.0.txt').read_text(encoding='utf-8')
        )  # unchanged
        self.assertIn('GNU GENERAL PUBLIC LICENSE', licence)
        notice = build_app.NOTICE.read_text(encoding='utf-8')
        self.assertIn('Copyright (C) 2026 CyberPunkk42', notice)
        self.assertIn('version 3', notice)
        for term in (
            'section 7(b)',
            'section 7(c)',
            'section 7(e)',
            '"TurboHUD by CyberPunkk42"',
            'another name',
        ):
            self.assertIn(term, notice)

    def test_every_licence_the_notice_names_ships(self):
        notice = build_app.THIRD_PARTY.read_text(encoding='utf-8')
        names = {name for _text, name in build_app.LEGAL}
        for named in ('LGPL-3.0.txt', 'GPL-3.0.txt', 'Python-LICENSE.txt', 'SDL-LICENSE.txt'):
            self.assertIn(f'licenses/{named}', notice)
            self.assertIn(f'licenses/{named}', names)
        self.assertIn('License.txt', names)
        self.assertIn('Notice.txt', names)
        self.assertIn('Third-Party Notices.txt', names)


class BuildArgsTests(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(build_app.parse_args([]).version, 'dev')
        self.assertEqual(build_app.parse_args(['--version', 'v2026.10.24']).version, '2026.10.24')

    def test_a_second_build_of_a_day(self):
        self.assertEqual(build_app.parse_args(['--version', '2026.11.06.2']).version, '2026.11.06.2')

    def test_rejects_other_versions(self):
        for version in ('1.0', '2026-10-24', 'v26.1.1'):
            with (
                self.subTest(version=version),
                self.assertRaises(SystemExit),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                build_app.parse_args(['--version', version])


class NamingTests(unittest.TestCase):
    def test_platform_tags(self):
        self.assertEqual(build_app.platform_tag('win32', 'AMD64'), 'windows-x64')
        self.assertEqual(build_app.platform_tag('darwin', 'arm64'), 'macos-arm64')
        self.assertEqual(build_app.platform_tag('linux', 'x86_64'), 'linux-x64')
        self.assertEqual(build_app.platform_tag('linux', 'aarch64'), 'linux-arm64')

    def test_archive_names(self):
        self.assertEqual(
            build_app.archive_name('2026.10.24', 'windows-x64'), 'TurboHUD-2026.10.24-windows-x64.zip'
        )
        self.assertEqual(build_app.archive_name('dev', 'linux-x64'), 'TurboHUD-dev-linux-x64.tar.gz')

    def test_the_mac_app_comes_as_a_disk_image(self):
        self.assertEqual(build_app.archive_name('dev', 'macos-arm64'), 'TurboHUD-dev-macos-arm64.dmg')

    def test_executables(self):
        dist = Path('dist')
        self.assertEqual(build_app.executable(dist, 'win32'), dist / 'TurboHUD' / 'TurboHUD.exe')
        self.assertEqual(build_app.executable(dist, 'linux'), dist / 'TurboHUD' / 'TurboHUD')
        self.assertEqual(
            build_app.executable(dist, 'darwin'), dist / 'TurboHUD.app' / 'Contents' / 'MacOS' / 'TurboHUD'
        )

    def test_the_macos_a_program_needs(self):
        text = (
            'program (architecture arm64):\n'
            'Load command 8\n'
            '      cmd LC_BUILD_VERSION\n'
            ' platform MACOS\n'
            '    minos 11.0\n'
            '      sdk 14.2\n'
            '   ntools 1\n'
            '     tool LD\n'
            '  version 27037.1\n'
        )
        self.assertEqual(build_app.minimum_in(text), (11, 0))
        self.assertEqual(build_app.minimum_in(text + '    minos 13.4\n'), (13, 4))
        self.assertEqual(
            build_app.minimum_in('      cmd LC_VERSION_MIN_MACOSX\n  cmdsize 16\n  version 10.15\n'), (10, 15)
        )
        self.assertIsNone(build_app.minimum_in('no build version\n'))

    def test_the_build_stops_if_the_app_would_need_too_new_a_macos(self):
        build_app.check_mac_minimum((13, 0), Path('fine'), most=(15, 0))
        build_app.check_mac_minimum((15, 0), Path('fine'), most=(15, 0))
        with self.assertRaises(SystemExit) as stopped:
            build_app.check_mac_minimum((27, 0), Path('Python'), most=(15, 0))
        self.assertIn('Python needs macOS 27.0', str(stopped.exception))

    def test_programs_are_told_from_other_files(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder)
            (app / 'library.dylib').write_bytes(b'\xcf\xfa\xed\xfe' + b'x' * 20)
            (app / 'universal').write_bytes(b'\xca\xfe\xba\xbe' + b'x' * 20)
            (app / 'windows.exe').write_bytes(b'MZ' + b'x' * 20)
            (app / 'text.txt').write_text('hello')
            (app / 'empty').write_bytes(b'')
            with contextlib.suppress(OSError):  # Windows makes links only with the right to (developer mode)
                (app / 'link').symlink_to(app / 'library.dylib')
            found = [path.name for path in build_app.mac_programs(app)]
        self.assertEqual(found, ['library.dylib', 'universal'])

    def test_the_quick_start_has_every_shortcut(self):
        text = build_app.QUICK_START.read_text(encoding='utf-8')
        for keys in ('Ctrl+Shift+L', 'Ctrl+Shift+F12', 'Ctrl+Shift+1', 'Ctrl+Shift+Q', 'AMD Software'):
            self.assertIn(keys, text)

    def test_the_read_me_says_what_to_do(self):
        text = build_app.MAC_READ_ME.read_text(encoding='utf-8')
        self.assertIn('{minimum}', text)
        self.assertIn('Open Anyway', text)
        self.assertIn('D3DMetal', text)

    def test_the_linux_read_me_gives_the_launch_option(self):
        text = build_app.LINUX_READ_ME.read_text(encoding='utf-8')
        self.assertIn('TurboHUD --launch-option', text)
        self.assertIn('--probe %command%', text)
        self.assertIn(f'{app.PROBE_FLAG} %command%', app.launch_option(frozen=True, executable='/x/TurboHUD'))
        self.assertIn('glibc 2.35', text)

    @unittest.skipUnless(sys.platform == 'darwin', 'makes a disk image')
    def test_the_disk_image_holds_the_app_the_link_and_the_read_me(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            app = root / 'dist' / 'TurboHUD.app'
            (app / 'Contents').mkdir(parents=True)
            (app / 'Contents' / 'Info.plist').write_text('x')
            archive = root / 'out' / 'TurboHUD-dev-macos-arm64.dmg'
            build_app.pack(root / 'dist', archive, 'darwin', (13, 0))
            mount = root / 'mount'
            subprocess.run(
                [
                    'hdiutil',
                    'attach',
                    '-quiet',
                    '-nobrowse',
                    '-readonly',
                    '-mountpoint',
                    str(mount),
                    str(archive),
                ],
                check=True,
            )
            try:
                self.assertEqual(
                    sorted(path.name for path in mount.iterdir() if not path.name.startswith('.')),
                    [
                        'Applications',
                        'License.txt',
                        'Notice.txt',
                        'Quick Start.txt',
                        'Read Me First.txt',
                        'Third-Party Notices.txt',
                        'TurboHUD.app',
                        'User Guide.txt',
                        'licenses',
                    ],
                )
                for text, name in build_app.DOWNLOAD_TEXTS:
                    self.assertEqual((mount / name).read_bytes(), text.read_bytes())
                self.assertEqual(os.readlink(mount / 'Applications'), '/Applications')
                read_me = (mount / 'Read Me First.txt').read_text(encoding='utf-8')
                self.assertIn('macOS 13.0 or newer', read_me)
                self.assertNotIn('{minimum}', read_me)
            finally:
                subprocess.run(['hdiutil', 'detach', '-quiet', str(mount)], check=True)
            self.assertTrue(archive.with_name(archive.name + '.sha256').exists())

    def test_bundle_id_only_on_the_mac(self):
        self.assertIn('--osx-bundle-identifier', build_app.pyinstaller_args('darwin'))
        self.assertNotIn('--osx-bundle-identifier', build_app.pyinstaller_args('win32'))
        self.assertIn('--windowed', build_app.pyinstaller_args('linux'))

    def test_icon_is_the_app_icon_and_ships_inside(self):
        args = build_app.pyinstaller_args('win32')
        self.assertEqual(args[args.index('--icon') + 1], str(build_app.ICON))
        self.assertEqual(args[args.index('--add-data') + 1], f'{build_app.ICON}:assets')
        self.assertTrue(build_app.ICON.is_file())


class PackTests(unittest.TestCase):
    def make_dist(self, folder):
        dist = Path(folder) / 'dist'
        (dist / 'TurboHUD' / '_internal').mkdir(parents=True)
        (dist / 'TurboHUD' / 'TurboHUD.exe').write_bytes(b'program')
        (dist / 'TurboHUD' / '_internal' / 'lib.dll').write_bytes(b'library')
        # Left by a smoke run of an older build: pack writes this folder itself.
        stale = dist / 'TurboHUD' / 'customization' / 'display_presets'
        stale.mkdir(parents=True)
        (stale / 'old.json').write_text('{}', encoding='utf-8')
        return dist

    LAYOUTS = (
        '1920x1080 (TurboHUD default).json',
        '2294x1490 (TurboHUD default).json',
        '2560x1440 (TurboHUD default).json',
        '2560x1600 (TurboHUD default).json',
        '3840x2160 (TurboHUD default).json',
        '5120x1440 (TurboHUD default).json',
    )

    def check_layouts(self, read):
        """TurboHUD's own layouts beside the program (asked for by the user on 2026-11-15)."""
        for name in self.LAYOUTS:
            size = name.split(' ')[0]
            self.assertEqual(
                read(f'TurboHUD/customization/display_presets/{name}'),
                (build_app.PRESETS / f'{size}.json').read_bytes(),
            )

    def check_digest(self, archive):
        line = archive.with_name(archive.name + '.sha256').read_text(encoding='utf-8')
        self.assertEqual(line, f'{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n')

    def test_zip_holds_the_app_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / 'out' / 'TurboHUD-dev-windows-x64.zip'
            build_app.pack(self.make_dist(folder), archive, system='win32')
            with zipfile.ZipFile(archive) as zip_file:
                self.assertEqual(sorted(zip_file.namelist()), [
                    'TurboHUD/License.txt', 'TurboHUD/Notice.txt', 'TurboHUD/Quick Start.txt', 'TurboHUD/Third-Party Notices.txt',
                    'TurboHUD/TurboHUD.exe', 'TurboHUD/User Guide.txt',
                    'TurboHUD/_internal/', 'TurboHUD/_internal/lib.dll',
                    'TurboHUD/customization/display_presets/1920x1080 (TurboHUD default).json',
                    'TurboHUD/customization/display_presets/2294x1490 (TurboHUD default).json',
                    'TurboHUD/customization/display_presets/2560x1440 (TurboHUD default).json',
                    'TurboHUD/customization/display_presets/2560x1600 (TurboHUD default).json',
                    'TurboHUD/customization/display_presets/3840x2160 (TurboHUD default).json',
                    'TurboHUD/customization/display_presets/5120x1440 (TurboHUD default).json',
                    'TurboHUD/customization/display_presets/README.txt',
                    'TurboHUD/licenses/GPL-3.0.txt', 'TurboHUD/licenses/LGPL-3.0.txt',
                    'TurboHUD/licenses/Python-LICENSE.txt', 'TurboHUD/licenses/SDL-LICENSE.txt',
                ])  # fmt: skip
                self.check_layouts(zip_file.read)
                for text, name in build_app.DOWNLOAD_TEXTS:  # TurboHUD's licence and the third parties'
                    self.assertEqual(zip_file.read(f'TurboHUD/{name}'), text.read_bytes())
                self.assertEqual(
                    zip_file.read('TurboHUD/Quick Start.txt'), build_app.QUICK_START.read_bytes()
                )
                self.assertEqual(zip_file.read('TurboHUD/User Guide.txt'), build_app.USER_GUIDE.read_bytes())
            self.check_digest(archive)

    def test_tar_holds_the_app_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            archive = Path(folder) / 'TurboHUD-dev-linux-x64.tar.gz'
            build_app.pack(self.make_dist(folder), archive, system='linux')
            with tarfile.open(archive) as tar:
                self.assertIn('TurboHUD/_internal/lib.dll', tar.getnames())
                for text, name in build_app.DOWNLOAD_TEXTS:
                    self.assertEqual(tar.extractfile(f'TurboHUD/{name}').read(), text.read_bytes())
                read_me = tar.extractfile('TurboHUD/Read Me First.txt').read()
                self.assertEqual(read_me, build_app.LINUX_READ_ME.read_bytes())
                readme = tar.extractfile('TurboHUD/customization/display_presets/README.txt').read()
                self.assertEqual(readme, build_app.custom_readme())
                self.check_layouts(lambda name: tar.extractfile(name).read())
                self.assertNotIn('TurboHUD/customization/display_presets/old.json', tar.getnames())
                self.assertEqual(len(tar.getnames()), len(set(tar.getnames())))  # nothing twice
            self.check_digest(archive)


class AssetPathTests(unittest.TestCase):
    def test_from_the_source_folder(self):
        self.assertEqual(app.asset_path(app.ICON), ROOT / 'assets' / app.ICON)
        self.assertTrue(app.asset_path(app.ICON).is_file())

    def test_inside_the_bundle(self):
        self.assertEqual(app.asset_path(app.ICON, bundle='/b'), Path('/b') / 'assets' / app.ICON)


class SmokeEnvTests(unittest.TestCase):
    """The smoke test's own settings and socket folder: never the player's, never a running TurboHUD."""

    def test_each_system(self):
        windows = build_app.smoke_env({'APPDATA': 'real'}, 'tmp', 'win32')
        self.assertEqual(windows['APPDATA'], 'tmp')
        mac = build_app.smoke_env({'HOME': 'real'}, 'tmp', 'darwin')
        self.assertEqual((mac['HOME'], mac['XDG_RUNTIME_DIR']), ('tmp', 'tmp'))
        linux = build_app.smoke_env({'XDG_CONFIG_HOME': 'real'}, 'tmp', 'linux')
        self.assertEqual((linux['XDG_CONFIG_HOME'], linux['XDG_RUNTIME_DIR']), ('tmp', 'tmp'))
        self.assertEqual(linux['QT_QPA_PLATFORM'], 'offscreen')  # no display given

    def test_the_log_is_in_that_folder(self):
        self.assertEqual(build_app.smoke_log('tmp', 'win32'), Path('tmp') / 'TurboHUD' / 'turbohud.log')
        self.assertEqual(
            build_app.smoke_log('tmp', 'darwin'),
            Path('tmp') / 'Library' / 'Application Support' / 'TurboHUD' / 'turbohud.log',
        )
        self.assertEqual(build_app.smoke_log('tmp', 'linux'), Path('tmp') / 'TurboHUD' / 'turbohud.log')


class AboutTests(unittest.TestCase):
    def test_name_and_version(self):
        text = app.about_text('2026.11.13.2')
        self.assertIn('TurboHUD', text)
        self.assertIn('Version 2026.11.13.2', text)

    def test_run_from_source(self):
        self.assertIn('development', app.about_text('dev'))

    def test_the_credit_and_legal_notices(self):
        # GPL-3.0 with the owner's credit (NOTICE.md), chosen by the user on 2026-12-05.
        text = app.about_text('2026.12.05')
        for part in (
            'TurboHUD by CyberPunkk42',
            'Copyright © 2026 CyberPunkk42',
            'GNU General Public License',
            'no warranty',
            'https://github.com/CyberPunkk42/TurboHUD',
        ):
            self.assertIn(part, text)

    def test_the_icon_is_there(self):
        self.assertEqual(app.ICON, 'tsu_turbo_hud.png')
        self.assertTrue(app.asset_path(app.ICON).is_file())
        self.assertEqual(build_app.ICON, ROOT / 'assets' / app.ICON)


class AppArgsTests(unittest.TestCase):
    def test_defaults(self):
        args = app.parse_args([])
        self.assertFalse(args.move)
        self.assertFalse(args.launch_option)
        self.assertIsNone(args.seconds)

    def test_probe_hands_the_games_command_to_the_probe(self):
        # Steam: TurboHUD --probe <the game's command>, whose arguments argparse must not see.
        command = ['/steam/run', '--', '/game/TSU.x64', '-screen-fullscreen', '0', '--move']
        with mock.patch('turbohud.tsu.probe.main', return_value=7) as probe_main:
            self.assertEqual(app.main(['--probe', *command]), 7)
        probe_main.assert_called_once_with(command)

    def test_the_launch_option_for_steam(self):
        self.assertEqual(
            app.launch_option(frozen=True, executable='/home/a/Turbo HUD/TurboHUD'),
            '"/home/a/Turbo HUD/TurboHUD" --probe %command%',
        )
        self.assertEqual(
            app.launch_option(frozen=False, source='/src/TurboHUD'),
            'python3 "/src/TurboHUD/tsu_memory_probe.py" %command%',
        )

    def test_launch_option_prints_it_and_starts_nothing(self):
        with (
            mock.patch('turbohud.control.send') as send,
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(app.main(['--launch-option']), 0)
        send.assert_not_called()
        self.assertTrue(out.getvalue().rstrip().endswith('%command%'))

    def test_rejects_bad_seconds(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            app.parse_args(['--seconds', '0'])

    @unittest.skipIf(importlib.util.find_spec('PySide6'), 'checks the message shown without Qt')
    def test_without_qt_points_to_the_start_scripts(self):
        # As if no TurboHUD runs: main() first asks a running one over the real command
        # socket, and a test run once switched the player's TurboHUD to move mode mid-race.
        with (
            mock.patch('turbohud.control.send', return_value=None) as send,
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            self.assertEqual(app.main(['--seconds', '1']), 2)
        send.assert_called_once_with('ping')
        self.assertIn('run_turbohud', err.getvalue())


@unittest.skipUnless(importlib.util.find_spec('PySide6'), "the lock is Qt's")
class SingleInstanceTests(unittest.TestCase):
    """Only one TurboHUD at a time (asked for by the user on 2026-11-13)."""

    def test_a_second_copy_does_not_get_the_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            first = app.single_instance(Path(folder))
            self.assertIsNotNone(first)
            self.assertIsNone(app.single_instance(Path(folder)))
            first.unlock()
            again = app.single_instance(Path(folder))
            self.assertIsNotNone(again)
            again.unlock()

    def test_another_process_holds_it_until_it_is_gone(self):
        # Another TurboHUD: a process holding the lock, then killed as if it crashed.
        holder = (
            'import sys, time\n'
            f'sys.path.insert(0, {str(ROOT)!r})\n'
            'from pathlib import Path\n'
            'from turbohud import app\n'
            'lock = app.single_instance(Path(sys.argv[1]))\n'  # kept: a freed lock lets go
            "print('held' if lock else 'refused', flush=True)\n"
            'time.sleep(60)\n'
        )
        # Windows lets go of the killed one's lock file a moment later: the folder may stay behind.
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            other = subprocess.Popen(
                [sys.executable, '-c', holder, folder], stdout=subprocess.PIPE, text=True
            )
            try:
                self.assertEqual(other.stdout.readline().strip(), 'held')
                self.assertIsNone(app.single_instance(Path(folder)))
            finally:
                other.kill()
                other.wait()
                other.stdout.close()
            lock = app.single_instance(Path(folder))  # the crashed one's lock is taken over
            self.assertIsNotNone(lock)
            lock.unlock()

    def test_main_stops_while_another_runs(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch('turbohud.control.send', return_value=None),
            mock.patch.object(app, 'settings_dir', return_value=Path(folder)),
            mock.patch.object(app, 'setup_log'),
            mock.patch.object(app, 'already_running') as told,
            mock.patch.object(app, 'run') as run,
        ):
            held = app.single_instance(Path(folder))
            self.assertEqual(app.main(['--seconds', '1']), 0)
            told.assert_called_once()
            run.assert_not_called()
            held.unlock()
            app.main(['--seconds', '1'])
            run.assert_called_once()


if __name__ == '__main__':
    unittest.main()


class PreviewAssetTests(unittest.TestCase):
    def test_the_preview_race_ships_with_the_app(self):
        args = build_app.pyinstaller_args('linux')
        self.assertIn(f'{build_app.PREVIEW}:assets/preview', args)
        self.assertTrue((build_app.PREVIEW / 'laguna_seca.json').is_file())
        self.assertIn(f'{build_app.WINNER_PICTURE}:assets/resources', args)  # the winner's banner
        self.assertTrue(build_app.WINNER_PICTURE.is_file())

    def test_only_sdls_own_library_goes_inside(self):
        library = build_app.sdl_library()
        args = build_app.pyinstaller_args()
        self.assertEqual(args[args.index('--add-binary') + 1], f'{library}:sdl')
        self.assertEqual(args.count('--add-binary'), 1)

    def test_the_shipped_fonts_go_inside(self):
        self.assertIn(f'{build_app.FONTS}:assets/fonts', build_app.pyinstaller_args('win32'))
        self.assertTrue((build_app.FONTS / 'OFL.txt').is_file())
