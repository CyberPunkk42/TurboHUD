"""Installing the built TurboHUD, its launchers, its start at login and uninstalling it
(turbohud.core.install; asked for by the user on 2026-12-05). Everything in temporary folders."""

import importlib.util
import plistlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import install


def make_bundle(root, name='TurboHUD', program='TurboHUD', files=None):
    """A stand-in for an unpacked TurboHUD: the program, a library file, customization/."""
    bundle = Path(root) / name
    (bundle / '_internal' / 'assets').mkdir(parents=True)
    (bundle / program).write_text('new program')
    (bundle / '_internal' / 'lib.so').write_text('new lib')
    (bundle / '_internal' / 'assets' / 'tsu_turbo_hud.png').write_text('icon')
    custom = bundle / 'customization' / 'display_presets'
    custom.mkdir(parents=True)
    (custom / '2560x1440 (TurboHUD default).json').write_text('new default')
    for path, text in (files or {}).items():
        (bundle / path).parent.mkdir(parents=True, exist_ok=True)
        (bundle / path).write_text(text)
    return bundle


def linux_places(home):
    return install.places('linux', environ={}, home=home)


class PlacesTests(unittest.TestCase):
    def test_linux_puts_it_in_the_users_data_folder_with_a_menu_entry_and_autostart(self):
        where = install.places('linux', environ={}, home='/home/u')
        self.assertEqual(where.folder, Path('/home/u/.local/share/TurboHUD'))
        self.assertEqual(where.program, Path('/home/u/.local/share/TurboHUD/TurboHUD'))
        self.assertEqual(where.launcher, Path('/home/u/.local/share/applications/TurboHUD.desktop'))
        self.assertEqual(where.autostart, Path('/home/u/.config/autostart/TurboHUD.desktop'))
        self.assertEqual(where.icon, where.folder / '_internal' / 'assets' / 'tsu_turbo_hud.png')

    def test_linux_follows_the_xdg_folders(self):
        where = install.places('linux', environ={'XDG_DATA_HOME': '/d', 'XDG_CONFIG_HOME': '/c'}, home='/h')
        self.assertEqual(where.folder, Path('/d/TurboHUD'))
        self.assertEqual(where.autostart, Path('/c/autostart/TurboHUD.desktop'))

    def test_windows_puts_it_in_local_programs_with_a_start_menu_shortcut(self):
        environ = {'LOCALAPPDATA': r'C:\Users\u\AppData\Local', 'APPDATA': r'C:\Users\u\AppData\Roaming'}
        where = install.places('win32', environ=environ, home='/h')
        self.assertEqual(where.folder, Path(environ['LOCALAPPDATA']) / 'Programs' / 'TurboHUD')
        self.assertEqual(where.program.name, 'TurboHUD.exe')
        self.assertEqual(where.launcher.name, 'TurboHUD.lnk')
        self.assertEqual(where.launcher.parent.name, 'Programs')
        self.assertIsNone(where.autostart)  # the Run key instead

    def test_the_mac_puts_it_in_applications_or_the_users_own(self):
        where = install.places('darwin', environ={}, home='/Users/u', writable=lambda *_: True)
        self.assertEqual(where.folder, Path('/Applications/TurboHUD.app'))
        self.assertEqual(where.program, Path('/Applications/TurboHUD.app/Contents/MacOS/TurboHUD'))
        self.assertIsNone(where.launcher)
        self.assertEqual(where.autostart, Path('/Users/u/Library/LaunchAgents/local.turbohud.TurboHUD.plist'))
        where = install.places('darwin', environ={}, home='/Users/u', writable=lambda *_: False)
        self.assertEqual(where.folder, Path('/Users/u/Applications/TurboHUD.app'))

    def test_no_places_on_other_systems(self):
        self.assertIsNone(install.places('freebsd', environ={}, home='/h'))


class OfferTests(unittest.TestCase):
    def test_the_source_folder_is_never_installed(self):
        self.assertIsNone(install.bundle_of(frozen=False))
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            self.assertFalse(install.offer_wanted(None, where, ask=True, asked_by_hand=True))

    def test_the_built_app_from_elsewhere_is_offered_unless_told_not_to_ask(self):
        with tempfile.TemporaryDirectory() as root:
            bundle = make_bundle(Path(root) / 'Downloads')
            where = linux_places(root)
            self.assertEqual(install.bundle_of(True, bundle / 'TurboHUD', 'linux'), bundle.resolve())
            self.assertTrue(install.offer_wanted(bundle, where, ask=True))
            self.assertFalse(install.offer_wanted(bundle, where, ask=False))
            self.assertTrue(install.offer_wanted(bundle, where, ask=False, asked_by_hand=True))  # --install

    def test_the_installed_copy_is_not_offered(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            make_bundle(where.folder.parent)
            self.assertTrue(install.is_installed(where.folder, where))
            self.assertFalse(install.offer_wanted(where.folder, where, ask=True, asked_by_hand=True))

    def test_the_macs_bundle_is_its_app(self):
        program = '/Volumes/TurboHUD/TurboHUD.app/Contents/MacOS/TurboHUD'
        app = Path('/Volumes/TurboHUD/TurboHUD.app').resolve()  # on Windows with its drive letter
        self.assertEqual(install.bundle_of(True, program, 'darwin'), app)


class InstallTests(unittest.TestCase):
    def test_it_copies_the_app_into_its_install_folder(self):
        with tempfile.TemporaryDirectory() as root:
            bundle = make_bundle(Path(root) / 'Downloads')
            where = linux_places(root)
            self.assertEqual(install.install(bundle, where), [])
            self.assertEqual(where.program.read_text(), 'new program')
            self.assertEqual((where.folder / '_internal' / 'lib.so').read_text(), 'new lib')
            self.assertTrue(bundle.exists())  # the download stays
            self.assertFalse(where.folder.with_name('TurboHUD.new').exists())
            self.assertFalse(where.folder.with_name('TurboHUD.old').exists())

    def test_an_update_replaces_the_app_and_keeps_the_players_own_files(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            make_bundle(
                where.folder.parent,
                files={
                    '_internal/gone.so': 'old only',
                    'customization/display_presets/2560x1440 (TurboHUD default).json': 'old default',
                    'customization/display_presets/mine.json': 'my layout',
                    'customization/fonts/My Font.ttf': 'my font',
                },
            )
            bundle = make_bundle(Path(root) / 'Downloads')
            kept = install.install(bundle, where)
            self.assertEqual(kept, ['display_presets/mine.json', 'fonts/My Font.ttf'])
            custom = where.folder / 'customization'
            self.assertEqual((custom / 'display_presets' / 'mine.json').read_text(), 'my layout')
            self.assertEqual((custom / 'fonts' / 'My Font.ttf').read_text(), 'my font')
            default = custom / 'display_presets' / '2560x1440 (TurboHUD default).json'
            self.assertEqual(default.read_text(), 'new default')  # TurboHUD's own come new
            self.assertFalse((where.folder / '_internal' / 'gone.so').exists())  # nothing old left over

    def test_a_failed_copy_leaves_the_installed_app_as_it_was(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            make_bundle(where.folder.parent)
            where.program.write_text('installed')
            broken = Path(root) / 'Downloads' / 'TurboHUD'
            broken.mkdir(parents=True)  # no program in it
            with self.assertRaises(install.InstallError):
                install.install(broken, where)
            self.assertEqual(where.program.read_text(), 'installed')
            self.assertFalse(where.folder.with_name('TurboHUD.new').exists())

    def test_leftovers_of_a_stopped_install_are_cleared_first(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            for leftover in ('TurboHUD.new', 'TurboHUD.old'):
                (where.folder.parent / leftover / 'x').mkdir(parents=True)
            install.install(make_bundle(Path(root) / 'Downloads'), where)
            self.assertTrue(where.program.exists())
            self.assertEqual(sorted(p.name for p in where.folder.parent.iterdir()), ['TurboHUD'])

    def test_the_installed_copy_is_not_installed_over_itself(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            make_bundle(where.folder.parent)
            with self.assertRaises(install.InstallError):
                install.install(where.folder, where)
            self.assertTrue(where.program.exists())

    def test_the_mac_copies_with_ditto(self):
        with tempfile.TemporaryDirectory() as root:
            where = install.places('darwin', environ={}, home=root, writable=lambda *_: False)
            bundle = Path(root) / 'Volumes' / 'TurboHUD.app'
            calls = []

            def ditto(args):
                calls.append(args)
                program = Path(args[2]) / 'Contents' / 'MacOS' / 'TurboHUD'
                program.parent.mkdir(parents=True)
                program.write_text('app')
                return True

            install.install(bundle, where, run=ditto)
            self.assertEqual(calls, [['ditto', str(bundle), str(where.folder.with_name('TurboHUD.app.new'))]])
            self.assertTrue(where.program.exists())

    def test_the_copy_says_how_far_it_is(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            bundle = make_bundle(Path(root) / 'Downloads')
            seen = []
            install.install(bundle, where, progress=lambda done, total: seen.append((done, total)))
            total = sum(1 for p in bundle.rglob('*') if not p.is_dir())
            self.assertEqual(seen[0], (0, total))
            self.assertEqual(seen[-1], (total, total))
            self.assertEqual(len(seen), total + 1)

    def test_the_installed_version_is_asked_of_the_installed_program(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            self.assertIsNone(install.installed_version(where))  # none installed
            make_bundle(where.folder.parent)

            def answer(text):
                return lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=text)

            self.assertEqual(
                install.installed_version(where, run=answer('TurboHUD 2026.11.28\n')), '2026.11.28'
            )
            self.assertIsNone(install.installed_version(where, run=answer('something else entirely')))


class InstalledInsteadTests(unittest.TestCase):
    """Asked for by the user on 2026-12-05: once installed, starting the download runs TurboHUD."""

    def test_versions_compare_as_numbers(self):
        self.assertEqual(install.version_key('2026.12.05.2'), (2026, 12, 5, 2))
        self.assertGreater(install.version_key('2026.12.05.10'), install.version_key('2026.12.05.9'))
        self.assertGreater(install.version_key('2026.12.05.2'), install.version_key('2026.12.05'))
        for no_version in ('dev', None, '', '2026.12.x'):
            self.assertIsNone(install.version_key(no_version))

    def test_the_same_or_a_newer_installed_version_runs_instead(self):
        self.assertTrue(install.runs_installed_instead('2026.12.05.2', '2026.12.05.2'))
        self.assertTrue(install.runs_installed_instead('2026.12.06', '2026.12.05.2'))

    def test_an_older_or_unknown_one_is_offered_the_update(self):
        self.assertFalse(install.runs_installed_instead('2026.12.05', '2026.12.05.2'))
        self.assertFalse(install.runs_installed_instead('2026.11.28', '2026.12.05'))
        self.assertFalse(install.runs_installed_instead(None, '2026.12.05'))  # none installed
        self.assertFalse(install.runs_installed_instead('2026.12.05', 'dev'))


class LauncherTests(unittest.TestCase):
    def test_the_desktop_entry_starts_the_installed_program_with_its_icon(self):
        text = install.desktop_entry('/home/u/.local/share/TurboHUD/TurboHUD', '/i/icon.png')
        self.assertIn('Exec=/home/u/.local/share/TurboHUD/TurboHUD\n', text)
        self.assertIn('Icon=/i/icon.png\n', text)
        self.assertIn('Name=TurboHUD\n', text)
        self.assertIn('Categories=Game;\n', text)
        self.assertIn('Exec=/home/u/.local/share/TurboHUD/TurboHUD --toggle\n', text)
        self.assertIn('Exec=/home/u/.local/share/TurboHUD/TurboHUD --quit\n', text)
        self.assertNotIn('NoDisplay', text)

    def test_the_autostart_entry_has_no_menu_actions(self):
        text = install.desktop_entry('/p/TurboHUD', autostart=True)
        self.assertIn('X-GNOME-Autostart-enabled=true', text)
        self.assertNotIn('Actions=', text)

    def test_exec_lines_are_quoted_as_the_specification_says(self):
        self.assertEqual(install.exec_quoted('/plain/path'), '/plain/path')
        self.assertEqual(install.exec_quoted('/my games/TurboHUD'), '"/my games/TurboHUD"')
        self.assertEqual(install.exec_quoted('/a $b/"c"'), '"/a \\$b/\\"c\\""')
        self.assertEqual(install.exec_quoted('/100%/x'), '/100%%/x')

    def test_linux_writes_and_removes_its_menu_entry(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            self.assertTrue(install.add_launcher(where))
            # As the entry quotes it: on Windows (GitHub's test machine) the path has backslashes.
            self.assertIn(f'Exec={install.exec_quoted(where.program)}\n', where.launcher.read_text())
            install.remove_launcher(where)
            self.assertFalse(where.launcher.exists())
            install.remove_launcher(where)  # gone already: fine

    def test_windows_makes_its_shortcut_through_powershell(self):
        with tempfile.TemporaryDirectory() as root:
            environ = {'LOCALAPPDATA': str(Path(root) / 'L'), 'APPDATA': str(Path(root) / "R'oam")}
            where = install.places('win32', environ=environ, home=root)
            calls = []
            self.assertTrue(install.add_launcher(where, run=lambda args: calls.append(args) or True))
            self.assertEqual(calls[0][0], 'powershell')
            script = calls[0][-1]
            self.assertIn("CreateShortcut('" + str(where.launcher).replace("'", "''") + "')", script)
            self.assertIn(f"TargetPath = '{where.program}'", script)
            self.assertTrue(script.endswith('$s.Save()'))


class FakeRegistry:
    def __init__(self):
        self.values = {}

    def get(self, name):
        return self.values.get(name)

    def set(self, name, value):
        self.values[name] = value

    def delete(self, name):
        self.values.pop(name, None)


class LoginTests(unittest.TestCase):
    def test_linux_starts_at_login_through_an_autostart_entry(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            self.assertFalse(install.starts_at_login(where))
            self.assertTrue(install.set_start_at_login(where, True))
            self.assertTrue(install.starts_at_login(where))
            self.assertIn(f'Exec={install.exec_quoted(where.program)} --login\n', where.autostart.read_text())
            self.assertTrue(install.set_start_at_login(where, True, program='/elsewhere/TurboHUD'))
            elsewhere = install.exec_quoted(Path('/elsewhere/TurboHUD'))  # as written on this system
            self.assertIn(f'Exec={elsewhere} --login\n', where.autostart.read_text())  # the copy running
            self.assertTrue(install.set_start_at_login(where, False))
            self.assertFalse(install.starts_at_login(where))

    def test_windows_starts_at_login_through_its_run_value(self):
        where = install.places('win32', environ={'LOCALAPPDATA': 'L', 'APPDATA': 'R'}, home='h')
        registry = FakeRegistry()
        self.assertTrue(install.set_start_at_login(where, True, registry=registry))
        self.assertEqual(registry.values, {'TurboHUD': f'"{where.program}" --login'})
        self.assertTrue(install.starts_at_login(where, registry))
        install.set_start_at_login(where, False, registry=registry)
        self.assertEqual(registry.values, {})

    def test_the_mac_starts_at_login_through_a_launch_agent_opening_the_app(self):
        with tempfile.TemporaryDirectory() as root:
            where = install.places('darwin', environ={}, home=root, writable=lambda *_: True)
            self.assertTrue(install.set_start_at_login(where, True))
            agent = plistlib.loads(where.autostart.read_bytes())
            app = str(
                Path('/Applications/TurboHUD.app')
            )  # as this system writes it (tests run on Windows too)
            self.assertEqual(agent['ProgramArguments'], ['/usr/bin/open', '-a', app, '--args', '--login'])
            self.assertTrue(agent['RunAtLoad'])
            self.assertEqual(agent['Label'], 'local.turbohud.TurboHUD')

    @unittest.skipUnless(importlib.util.find_spec('winreg'), 'Windows only')
    def test_the_real_registry_class_reads_a_missing_value_as_none(self):
        self.assertIsNone(install.WindowsRun().get('TurboHUD test value that is not there'))


class UninstallTests(unittest.TestCase):
    def test_it_removes_the_launchers_now_and_the_folder_once_turbohud_has_quit(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            make_bundle(where.folder.parent)
            install.add_launcher(where)
            install.set_start_at_login(where, True)
            started = []
            install.uninstall(
                where,
                pid=4242,
                platform='linux',
                popen=lambda *a, **k: started.append((a, k)),
                settings_folder=Path(root) / 'TurboHUD',
            )
            self.assertFalse(where.launcher.exists())
            self.assertFalse(where.autostart.exists())
            self.assertTrue(where.folder.exists())  # until TurboHUD has quit
            (command,), options = started[0]
            self.assertEqual(command[-2:], ['4242', str(where.folder)])
            self.assertTrue(options['start_new_session'])

    @unittest.skipIf(sys.platform == 'win32', 'runs the POSIX shell')
    def test_the_removal_waits_for_the_process_then_deletes_the_folder(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / 'TurboHUD'
            folder.mkdir()
            (folder / 'TurboHUD').write_text('x')
            sleeper = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(1)'])
            command = install.removal_command(folder, sleeper.pid, 'linux')
            remover = subprocess.Popen(command)
            self.assertTrue(folder.exists())  # the process still runs
            sleeper.wait()
            remover.wait(timeout=10)
            self.assertFalse(folder.exists())

    def test_windows_waits_for_turbohud_in_powershell(self):
        command = install.removal_command(Path(r"C:\Users\o'n\TurboHUD"), 99, 'win32')
        self.assertEqual(command[0], 'powershell')
        self.assertIn('Wait-Process -Id 99', command[-1])
        self.assertIn("-LiteralPath 'C:\\Users\\o''n\\TurboHUD' -Recurse -Force", command[-1])

    def test_it_never_deletes_a_folder_that_is_not_an_installed_turbohud(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)  # nothing installed
            with self.assertRaises(install.InstallError):
                install.uninstall(where, pid=1, platform='linux', popen=self.fail)
            other = install.Places('linux', Path(root), Path(root) / 'TurboHUD', None, None, None)
            (Path(root) / 'TurboHUD').write_text('x')
            with self.assertRaises(install.InstallError):  # the folder is not named TurboHUD
                install.uninstall(other, pid=1, platform='linux', popen=self.fail)


class FakeApps:
    def __init__(self):
        self.values = None

    def set(self, values):
        self.values = dict(values)

    def delete(self):
        self.values = None


class CleanUninstallTests(unittest.TestCase):
    """Asked for by the user on 2026-12-05: the player must be able to uninstall TurboHUD cleanly."""

    @unittest.skipIf(sys.platform == 'win32', 'runs the POSIX shell')
    def test_the_settings_folder_goes_too_when_asked(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            make_bundle(where.folder.parent)
            settings = Path(root) / '.config' / 'TurboHUD'
            settings.mkdir(parents=True)
            (settings / 'settings.json').write_text('{}')
            started = []
            install.uninstall(
                where,
                pid=4242,
                platform='linux',
                popen=lambda *a, **k: started.append(a),
                settings_folder=settings,
                remove=install.REMOVABLE,
            )
            ((command,),) = started
            self.assertEqual(command[-3:], ['4242', str(where.folder), str(settings)])
            sleeper = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(0.5)'])
            remover = subprocess.Popen(
                install.removal_command([where.folder, settings], sleeper.pid, 'linux')
            )
            sleeper.wait()
            remover.wait(timeout=10)
            self.assertFalse(where.folder.exists())
            self.assertFalse(settings.exists())
            self.assertTrue(Path(root, '.config').exists())  # only TurboHUD's own folder

    def installed(self, root):
        """An installed TurboHUD with files of the player's, and a settings folder with one of everything."""
        where = linux_places(root)
        make_bundle(
            where.folder.parent,
            files={
                'customization/fonts/My Font.ttf': 'my font',
                'customization/fonts/README.txt': 'read me',
                'customization/images/logo.png': 'my logo',
                'customization/display_presets/mine.json': 'my layout',
            },
        )
        settings = Path(root) / '.config' / 'TurboHUD'
        for name in ('tracks/a.json', 'flags/fi.png', 'cars/a.png', 'recordings/one.gz'):
            (settings / name).parent.mkdir(parents=True, exist_ok=True)
            (settings / name).write_text('x')
        for name in (
            'settings.json',
            'settings.before-layout-9.json',
            'turbohud.log',
            'turbohud-previous.log',
        ):
            (settings / name).write_text('x')
        return where, settings

    def gone(self, where, settings, remove):
        """The names of what an uninstall with `remove` ticked deletes after the install folder."""
        started = []
        install.uninstall(
            where,
            pid=1,
            platform='linux',
            popen=lambda *a, **k: started.append(a),
            settings_folder=settings,
            remove=remove,
        )
        command = started[0][0]
        first = command.index('1')
        self.assertEqual(command[first + 1], str(where.folder))
        return [Path(path).name for path in command[first + 2 :]]

    def test_only_what_is_ticked_goes(self):
        for remove, names in (
            ((), []),
            (('settings',), ['settings.before-layout-9.json', 'settings.json']),
            (('data',), ['cars', 'flags', 'tracks', 'turbohud-previous.log', 'turbohud.log']),
            (('files',), ['customization']),
            (install.REMOVABLE, ['TurboHUD']),
        ):
            with self.subTest(remove=remove), tempfile.TemporaryDirectory() as root:
                where, settings = self.installed(root)
                (settings / 'customization').mkdir()  # kept by an uninstall before
                self.assertEqual(self.gone(where, settings, remove), names)

    def test_the_players_files_are_kept_and_come_back_with_a_new_install(self):
        from turbohud.core import presets

        with tempfile.TemporaryDirectory() as root:
            where, settings = self.installed(root)
            older = settings / 'customization' / 'images' / 'logo.png'
            older.parent.mkdir(parents=True)
            older.write_text('an older logo')
            self.gone(where, settings, ('settings', 'data'))
            kept = settings / 'customization'
            names = sorted(path.relative_to(kept).as_posix() for path in kept.rglob('*') if path.is_file())
            self.assertEqual(
                names,
                ['display_presets/mine.json', 'fonts/My Font.ttf', 'images/logo (2).png', 'images/logo.png'],
            )  # neither the read-me nor TurboHUD's own layouts
            self.assertEqual(older.read_text(), 'my logo')
            self.assertEqual(older.with_name('logo (2).png').read_text(), 'an older logo')
            new = Path(root) / 'new' / 'TurboHUD'
            make_bundle(new.parent)
            self.assertEqual(presets.bring_back_customization(settings, new, applications=()), names)
            self.assertEqual((new / 'customization' / 'fonts' / 'My Font.ttf').read_text(), 'my font')
            self.assertFalse(kept.exists())
            self.assertEqual(presets.bring_back_customization(settings, new, applications=()), [])

    def test_a_macs_applications_has_nothing_to_bring_back(self):
        from turbohud.core import presets

        with tempfile.TemporaryDirectory() as root:
            logo = Path(root) / 'TurboHUD' / 'customization' / 'images' / 'logo.png'
            logo.parent.mkdir(parents=True)
            logo.write_text('my logo')
            apps = Path(root) / 'Applications'
            apps.mkdir()
            self.assertEqual(
                presets.bring_back_customization(Path(root) / 'TurboHUD', apps, applications=(apps,)), []
            )
            self.assertTrue(logo.exists())

    def test_a_file_that_cannot_be_kept_stops_it_with_nothing_deleted(self):
        with tempfile.TemporaryDirectory() as root:
            where, settings = self.installed(root)
            install.add_launcher(where)
            with (
                mock.patch.object(install, 'keep_customization', side_effect=OSError(28, 'No space left')),
                self.assertRaisesRegex(install.InstallError, 'nothing was removed'),
            ):
                install.uninstall(where, pid=1, platform='linux', popen=self.fail, settings_folder=settings)
            with self.assertRaises(install.InstallError):  # nowhere to keep them
                install.uninstall(where, pid=1, platform='linux', popen=self.fail)
            self.assertTrue(where.launcher.exists())
            self.assertTrue(where.program.exists())

    def test_it_never_deletes_a_settings_folder_not_named_turbohud(self):
        with tempfile.TemporaryDirectory() as root:
            where = linux_places(root)
            make_bundle(where.folder.parent)
            with self.assertRaises(install.InstallError):
                install.uninstall(where, pid=1, platform='linux', popen=self.fail, settings_folder=Path(root))
            self.assertTrue(where.program.exists())

    def test_windows_removes_both_folders_in_one_powershell(self):
        command = install.removal_command([Path(r'C:\L\TurboHUD'), Path(r'C:\R\TurboHUD')], 7, 'win32')
        self.assertIn("-LiteralPath 'C:\\L\\TurboHUD','C:\\R\\TurboHUD' -Recurse", command[-1])

    def test_windows_lists_it_in_settings_apps_with_uninstall(self):
        with tempfile.TemporaryDirectory() as root:
            where = install.places(
                'win32', environ={'LOCALAPPDATA': f'{root}/L', 'APPDATA': f'{root}/R'}, home=root
            )
            where.folder.mkdir(parents=True)
            where.program.write_bytes(b'x' * 4096)
            apps = FakeApps()
            self.assertTrue(install.add_apps_entry(where, '2026.12.05.5', apps))
            self.assertEqual(apps.values['DisplayName'], 'TurboHUD')
            self.assertEqual(apps.values['DisplayVersion'], '2026.12.05.5')
            self.assertEqual(apps.values['UninstallString'], f'"{where.program}" --uninstall')
            self.assertEqual(apps.values['EstimatedSize'], 4)
            self.assertEqual(apps.values['InstallLocation'], str(where.folder))
            install.uninstall(
                where, pid=1, platform='win32', registry=FakeRegistry(), popen=lambda *a, **k: None, apps=apps
            )
            self.assertIsNone(apps.values)  # gone from the list

    def test_elsewhere_there_is_no_list_of_apps(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertFalse(install.add_apps_entry(linux_places(root), '1', apps=self))

    def test_the_registry_class_writes_numbers_as_dwords(self):
        calls = []

        class Key:
            def __enter__(self):
                return 'key'

            def __exit__(self, *a):
                return False

        class Reg:
            HKEY_CURRENT_USER, REG_SZ, REG_DWORD = 'HKCU', 'SZ', 'DWORD'

            def CreateKey(self, root, path):
                calls.append(('create', path))
                return Key()

            def SetValueEx(self, key, name, _reserved, kind, value):
                calls.append((name, kind, value))

            def DeleteKey(self, root, path):
                calls.append(('delete', path))

        apps = install.WindowsApps(Reg())
        apps.set({'DisplayName': 'TurboHUD', 'NoModify': 1})
        apps.delete()
        self.assertEqual(
            calls,
            [
                ('create', install.WINDOWS_APPS_KEY),
                ('DisplayName', 'SZ', 'TurboHUD'),
                ('NoModify', 'DWORD', 1),
                ('delete', install.WINDOWS_APPS_KEY),
            ],
        )


class StartTests(unittest.TestCase):
    def test_the_installed_program_starts_on_its_own(self):
        calls = []
        install.start_detached('/p/TurboHUD', 'linux', popen=lambda *a, **k: calls.append((a, k)))
        (args,), options = calls[0]
        self.assertEqual(args, ['/p/TurboHUD'])
        self.assertTrue(options['start_new_session'])
        self.assertEqual(options['cwd'], str(Path('/p')))

    def test_it_starts_with_the_environment_from_before_this_bundle(self):
        # Seen by the user on 2026-12-05: started with the download's library paths, the installed
        # TurboHUD's hyprctl did not start.
        calls = []
        with mock.patch.object(install, 'system_env', return_value={'HOME': '/home/u'}) as clean:
            install.start_detached(
                '/p/TurboHUD', 'linux', popen=lambda *a, **k: calls.append(k), environ={'A': 'b'}
            )
            install.start_detached(
                '/Applications/TurboHUD.app/Contents/MacOS/TurboHUD',
                'darwin',
                popen=lambda *a, **k: calls.append(k),
            )
        self.assertEqual([k['env'] for k in calls], [{'HOME': '/home/u'}] * 2)
        self.assertEqual(clean.call_args_list[0].args, ({'A': 'b'},))

    def test_the_mac_opens_the_app(self):
        calls = []
        install.start_detached(
            '/Applications/TurboHUD.app/Contents/MacOS/TurboHUD',
            'darwin',
            popen=lambda *a, **k: calls.append(a),
        )
        self.assertEqual(calls[0][0], ['/usr/bin/open', '-n', str(Path('/Applications/TurboHUD.app'))])


if __name__ == '__main__':
    unittest.main()
