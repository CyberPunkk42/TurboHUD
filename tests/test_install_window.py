"""The install window, and the app's install offer, start message and --install (asked for by the
user on 2026-12-05). Everything in temporary folders; nothing is installed for real."""

import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # test_install.make_bundle

from turbohud import app
from turbohud.core import install
from turbohud.core.settings import Settings, load_settings


class FakeNative:
    name = 'test'

    def raise_window(self, widget):
        return 'shown'


class FakeClipboard:
    text = ''

    def setText(self, text):
        self.text = text


def places(root, system='linux'):
    if system == 'linux':
        return install.places('linux', environ={}, home=root)
    return install.places('win32', environ={'LOCALAPPDATA': f'{root}/L', 'APPDATA': f'{root}/R'}, home=root)


class StartMessageTests(unittest.TestCase):
    def test_it_says_where_the_icon_is_and_the_move_mode_key(self):
        self.assertEqual(
            app.start_message('Ctrl+Shift+L'),
            'Its icon in the tray has the menu. Ctrl+Shift+L switches move mode.',
        )
        self.assertEqual(app.start_message(None, 'menu bar'), 'Its icon in the menu bar has the menu.')

    def test_the_settings_keep_both_new_options_on_by_default(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'settings.json'
            loaded = load_settings(path)
            self.assertTrue(loaded.ask_install)
            self.assertTrue(loaded.start_message)
            from turbohud.core.settings import save_settings

            save_settings(path, Settings(ask_install=False, start_message=False))
            loaded = load_settings(path)
            self.assertFalse(loaded.ask_install)
            self.assertFalse(loaded.start_message)


class InstallCommandLineTests(unittest.TestCase):
    def test_install_is_an_option_of_a_start(self):
        self.assertTrue(app.parse_args(['--install']).install)
        self.assertFalse(app.parse_args([]).install)

    def test_install_with_turbohud_running_says_to_quit_it_first(self):
        sent = []

        def send(command):
            sent.append(command)
            return 'ok'

        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(app.tell_running(app.parse_args(['--install']), send), 1)
        self.assertEqual(sent, ['ping'])  # not switched to move mode
        self.assertIn('quit it first', err.getvalue())

    def test_a_newer_download_asks_to_update_the_running_one(self):
        # Asked for by the user on 2026-12-10: it only switched the running one to move mode.
        sent, answers = [], iter(['ok', 'ok', None])

        def send(command):
            sent.append(command)
            return next(answers) if command == 'ping' else 'ok'

        args = app.parse_args([])
        with mock.patch('time.sleep'):
            self.assertIsNone(
                app.tell_running(args, send, update=lambda _args: 'update')
            )  # then this one starts
        self.assertEqual(sent[:2], ['ping', 'quit'])  # quit, not switched to move mode
        self.assertNotIn('move', sent)
        self.assertTrue(args.updating)  # main waits for its lock

    def test_no_leaves_the_running_one_as_it_is(self):
        sent = []

        def send(command):
            sent.append(command)
            return 'ok'

        self.assertEqual(app.tell_running(app.parse_args([]), send, update=lambda _args: 'no'), 0)
        self.assertEqual(sent, ['ping'])

    def test_nothing_to_update_switches_to_move_mode_as_before(self):
        sent = []

        def send(command):
            sent.append(command)
            return 'ok'

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(app.tell_running(app.parse_args([]), send, update=lambda _args: None), 0)
            self.assertEqual(app.tell_running(app.parse_args(['--move']), send, update=self.fail), 0)
        self.assertEqual(sent, ['ping', 'move', 'ping', 'move'])

    def test_an_update_stops_when_the_running_one_does_not_quit(self):
        with (
            mock.patch.object(app, 'UNINSTALL_WAIT', 0),
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            self.assertEqual(
                app.tell_running(app.parse_args([]), lambda c: 'ok', update=lambda _a: 'update'), 1
            )
        self.assertIn('did not quit', err.getvalue())

    def test_an_update_is_offered_only_over_an_older_one(self):
        with tempfile.TemporaryDirectory() as root:
            where = places(root, 'win32')
            bundle = Path(root) / 'Downloads' / 'TurboHUD'
            self.assertTrue(app.update_wanted(bundle, where, True, '2026.12.10.17', '2026.12.10.18'))
            self.assertTrue(app.update_wanted(bundle, where, True, None, '2026.12.10.18'))  # none installed
            self.assertFalse(app.update_wanted(bundle, where, True, '2026.12.10.18', '2026.12.10.18'))
            self.assertFalse(app.update_wanted(bundle, where, True, '2026.12.11', '2026.12.10.18'))
            self.assertFalse(
                app.update_wanted(bundle, where, False, '2026.12.10.17', '2026.12.10.18')
            )  # Don't ask
            self.assertFalse(
                app.update_wanted(None, where, True, '2026.12.10.17', '2026.12.10.18')
            )  # the source
            self.assertFalse(app.update_wanted(where.folder, where, True, '2026.12.10.17', '2026.12.10.18'))

    def test_the_update_question_names_both_versions(self):
        text = app.update_question('2026.12.10.17', '2026.12.10.18')
        self.assertIn('TurboHUD 2026.12.10.17 is running', text)
        self.assertIn('update to 2026.12.10.18', text)
        self.assertIn('TurboHUD is running', app.update_question(None, '2026.12.10.18'))

    def test_a_download_over_an_older_one_asks_in_a_box(self):
        texts = []  # (title, text) of each box shown

        class Box:
            pressed = 0  # which button the player presses: the first added (Quit it and update) or the second

            def __init__(self, icon, title, text):
                texts.append((title, text))
                self.buttons = []

            def addButton(self, *what):
                self.buttons.append(what)
                return what

            def exec(self):
                pass

            def clickedButton(self):
                return self.buttons[Box.pressed]

        with tempfile.TemporaryDirectory() as root:
            where = places(root, 'win32')
            with (
                mock.patch.object(install, 'bundle_of', return_value=Path(root) / 'Downloads' / 'TurboHUD'),
                mock.patch.object(install, 'places', return_value=where),
                mock.patch.object(install, 'installed_version', return_value='2000.01.01'),
                mock.patch.object(app, 'settings_dir', return_value=Path(root) / 'settings'),
                mock.patch.object(app, '__version__', '2026.12.10.18'),
            ):
                self.assertEqual(app.ask_update(app.parse_args([]), box_class=Box), 'update')
                Box.pressed = 1
                self.assertEqual(app.ask_update(app.parse_args([]), box_class=Box), 'no')
                self.assertEqual(
                    texts[0], (app.UPDATE_TITLE, app.update_question('2000.01.01', '2026.12.10.18'))
                )
                texts.clear()
                with mock.patch.object(install, 'installed_version', return_value='9999.01.01'):
                    self.assertIsNone(app.ask_update(app.parse_args([]), box_class=Box))  # newer installed
                self.assertEqual(texts, [])

    def test_the_start_after_the_question_uses_its_qt_application(self):
        # Qt allows one QApplication a process: the update box's is the one the start (run) goes on with.
        from PySide6.QtWidgets import QApplication

        made = QApplication.instance() or QApplication([])
        self.assertEqual(app.qt_app(), (made, None))

    def test_from_the_source_folder_no_update_is_asked(self):
        self.assertIsNone(app.ask_update(app.parse_args([]), box_class=self.fail))

    def test_install_with_none_running_starts(self):
        self.assertIsNone(app.tell_running(app.parse_args(['--install']), lambda command: None))

    def test_uninstall_quits_a_running_turbohud_first(self):
        sent, answers = [], iter(['ok', 'ok', 'ok', None])

        def send(command):
            sent.append(command)
            return next(answers) if command == 'ping' else 'ok'

        args = app.parse_args(['--uninstall'])
        with mock.patch('time.sleep'):
            self.assertIsNone(app.tell_running(args, send))  # then this one uninstalls
        self.assertEqual(sent[:2], ['ping', 'quit'])
        self.assertIsNone(app.tell_running(args, lambda command: None))  # none running

    def test_uninstall_stops_when_the_running_one_does_not_quit(self):
        with (
            mock.patch.object(app, 'UNINSTALL_WAIT', 0),
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            self.assertEqual(app.tell_running(app.parse_args(['--uninstall']), lambda command: 'ok'), 1)
        self.assertIn('did not quit', err.getvalue())

    def test_wait_until_gives_up_after_its_time(self):
        now = [0.0]
        self.assertTrue(app.wait_until(lambda: True, 1, sleep=self.fail))
        ticks = []

        def sleep(seconds):
            ticks.append(seconds)
            now[0] += seconds

        self.assertFalse(app.wait_until(lambda: False, 1, sleep=sleep, clock=lambda: now[0]))
        self.assertEqual(len(ticks), 5)

    def test_the_uninstall_box_names_what_goes_and_the_steam_line(self):
        with tempfile.TemporaryDirectory() as root:
            where = places(root)
            text = app.uninstall_text(where, '"/home/u/.local/share/TurboHUD/TurboHUD" --probe %command%')
            self.assertIn('app menu entry', text)
            self.assertIn('Your own things stay', text)
            self.assertIn('Steam cannot start the game', text)
            self.assertIn('--probe %command%', text)
            text = app.uninstall_text(places(root, 'windows'))
            self.assertIn('Settings &gt; Apps', text)
            self.assertNotIn('Steam', text)

    def test_an_installed_copy_as_new_runs_in_place_of_the_window(self):
        plain, asked = app.parse_args([]), app.parse_args(['--install'])
        self.assertTrue(app.installed_instead(plain, '2026.12.05.2', '2026.12.05.2'))
        self.assertTrue(app.installed_instead(plain, '2026.12.06', '2026.12.05.2'))
        self.assertFalse(app.installed_instead(plain, '2026.12.05', '2026.12.05.2'))  # Update offered
        self.assertFalse(app.installed_instead(plain, None, '2026.12.05.2'))  # Install offered
        self.assertFalse(app.installed_instead(asked, '2026.12.05.2', '2026.12.05.2'))  # --install: window


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class InstallWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self, where, **options):
        from turbohud.overlay.install_window import InstallWindow

        return InstallWindow('2026.12.05', Path('/home/u/Downloads/TurboHUD'), where, **options)

    def test_linux_offers_the_menu_entry_and_shows_the_launch_option_to_copy(self):
        from turbohud.overlay.install_window import COPIED, INSTALL, MENU_LABELS

        with tempfile.TemporaryDirectory() as root:
            where = places(root)
            option = app.launch_option(frozen=True, executable=where.program)
            clipboard = FakeClipboard()
            window = self.window(where, launch_option=option, clipboard=clipboard)
            self.assertEqual(window.menu_box.text(), MENU_LABELS['linux'])
            self.assertTrue(window.menu_box.isChecked())
            self.assertFalse(window.login_box.isChecked())
            self.assertEqual(window.install_button.text(), INSTALL)
            self.assertEqual(window.option_line.text(), f'"{where.program}" --probe %command%')
            window.copy_button.click()
            self.assertEqual(clipboard.text, option)
            self.assertEqual(window.copy_button.text(), COPIED)

    def test_windows_offers_the_start_menu_and_no_launch_option(self):
        from turbohud.overlay.install_window import MENU_LABELS

        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root, 'windows'))
            self.assertEqual(window.menu_box.text(), MENU_LABELS['windows'])
            self.assertIsNone(window.option_line)

    def test_the_mac_has_no_menu_tick(self):
        where = install.places('darwin', environ={}, home='/Users/u', writable=lambda *_: True)
        self.assertIsNone(self.window(where).menu_box)

    def test_an_installed_version_makes_it_an_update(self):
        from turbohud.overlay.install_window import UPDATE

        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root), installed='2026.11.28', login=True)
            self.assertEqual(window.install_button.text(), UPDATE)
            self.assertTrue(window.login_box.isChecked())  # as it is now

    # Reported by the user on 2026-12-05: on Hyprland it opened on the small screen above the game's.
    SCREENS = ((0, 0, 5120, 1440), (1280, -1440, 2560, 1440))  # the main screen below a smaller one

    def test_it_opens_in_the_middle_of_the_main_screen(self):
        from turbohud.overlay.install_window import centred_on_main

        self.assertEqual(centred_on_main((552, 302), self.SCREENS), (2284, 569))
        self.assertEqual(centred_on_main((552, 302), list(reversed(self.SCREENS))), (2284, 569))
        self.assertEqual(centred_on_main((400, 200), [(-1920, 0, 1920, 1080)]), (-1160, 440))
        self.assertIsNone(centred_on_main((400, 200), []))

    def test_it_asks_the_desktop_to_place_it_there_in_front(self):
        from PySide6.QtCore import Qt

        class Native:
            def __init__(self):
                self.raised = []

            def raise_window(self, widget):
                self.raised.append((widget.x(), widget.y(), widget.width(), widget.height()))

        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root))
            native = Native()
            x, y = window.show_centred(native, self.SCREENS)
            self.assertEqual((window.x(), window.y()), (x, y))
            self.assertEqual(x, (5120 - window.width()) // 2)
            self.assertEqual(y, (1440 - window.height()) // 2)
            self.assertTrue(window.windowFlags() & Qt.WindowStaysOnTopHint)
            self.assertTrue(window.focusable)  # Hyprland: placed as a window taking clicks
            self.app.processEvents()
            self.assertEqual(native.raised, [(x, y, window.width(), window.height())])

    def test_the_choice_follows_the_buttons_and_ticks(self):
        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root))
            window.login_box.setChecked(True)
            window.menu_box.setChecked(False)
            window.install_button.click()
            choice = window.choice()
            self.assertTrue(choice.install)
            self.assertFalse(choice.launcher)
            self.assertTrue(choice.login)
            window = self.window(places(root))
            window.ask_box.setChecked(True)
            window.skip_button.click()
            self.assertFalse(window.choice().install)
            self.assertFalse(window.choice().ask_again)

    def test_install_says_so_and_installs_with_the_window_open(self):
        from turbohud.overlay.install_window import CLOSE, INSTALLING

        seen = []

        def installer(choice, parent, progress):
            seen.append((choice.install, window.install_button.text(), parent is window))
            progress(3, 10)
            seen.append((window.progress_bar.value(), window.progress_bar.maximum()))
            window.reject()  # Esc while copying: it goes on
            seen.append(window.isVisible())
            return Path('/installed/TurboHUD')

        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root), installer=installer)
            window.show()
            self.assertFalse(window.progress_bar.isVisible())
            window.install_button.click()
            self.assertEqual(seen, [(True, INSTALLING, True), (3, 10), True])
            self.assertFalse(window.skip_button.isEnabled())
            self.assertEqual(window.program, Path('/installed/TurboHUD'))
            self.assertTrue(window.choice().install)
            # Then it says where, and stays until Start TurboHUD (players missed it closing by itself).
            self.assertEqual(window.install_button.text(), CLOSE)
            self.assertTrue(window.install_button.isEnabled())
            self.assertIn('TurboHUD is installed', window.text.text())
            self.assertIn(str(places(root).folder), window.text.text())
            self.assertIn('app menu', window.text.text())  # the menu entry was ticked
            self.assertTrue(window.isVisible())
            self.assertTrue(window.open_button.isVisibleTo(window))
            self.assertFalse(window.skip_button.isVisibleTo(window))
            from PySide6.QtWidgets import QApplication, QDialog

            QApplication.processEvents()
            self.assertTrue(window.isVisible())  # no timer closes it
            window.install_button.click()
            self.assertFalse(window.isVisible())
            self.assertEqual(window.result(), QDialog.Accepted)  # the installed TurboHUD starts

    def test_closing_it_once_installed_starts_the_installed_one_too(self):
        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root), installer=lambda choice, parent, progress: Path('/i/TurboHUD'))
            window.show()
            window.install_button.click()
            window.close()
            from PySide6.QtWidgets import QDialog

            self.assertEqual(window.result(), QDialog.Accepted)
            self.assertTrue(window.choice().install)

    def test_windows_explains_its_warning_about_an_unsigned_app(self):
        from turbohud.overlay.install_window import UNSIGNED_TEXT

        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root, 'windows'))
            self.assertIsNotNone(window.notice)
            self.assertEqual(window.notice.text(), UNSIGNED_TEXT)
            for words in ('Windows protected your PC', 'More info', 'Run anyway', 'not signed'):
                self.assertIn(words, UNSIGNED_TEXT)
            self.assertIsNone(self.window(places(root)).notice)  # Linux: no such warning

    def test_a_failed_install_closes_it_at_once(self):
        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root), installer=lambda choice, parent, progress: None)
            window.show()
            window.install_button.click()
            self.assertFalse(window.isVisible())
            self.assertIsNone(window.program)

    def test_the_uninstall_window_says_what_goes_and_ticks_nothing(self):
        from PySide6.QtWidgets import QDialog

        from turbohud.overlay.install_window import UninstallWindow

        class Window(UninstallWindow):
            ticked, pressed = (), 'uninstall_button'

            def exec(self):
                self.first = self.chosen()
                shown.append(self)
                for part in self.ticked:
                    self.ticks[part].setChecked(True)
                getattr(self, self.pressed).click()
                return self.result()

        shown = []
        with tempfile.TemporaryDirectory() as root:
            where, folder = places(root), Path(root) / 'TurboHUD'
            self.assertEqual(app.confirm_uninstall(where, FakeNative(), folder, Window), frozenset())
            self.assertEqual(shown[0].first, frozenset())
            self.assertTrue(shown[0].cancel_button.isDefault())  # Enter never uninstalls
            Window.ticked = ('files', 'data')
            self.assertEqual(
                app.confirm_uninstall(where, FakeNative(), folder, Window), frozenset({'files', 'data'})
            )
            Window.pressed = 'cancel_button'
            self.assertIsNone(app.confirm_uninstall(where, FakeNative(), folder, Window))
            self.assertEqual(shown[-1].result(), QDialog.Rejected)

    def test_once_uninstalled_it_says_what_stays(self):
        self.assertEqual(app.uninstalled_text('/s', {'settings', 'files', 'data'}), app.UNINSTALLED)
        text = app.uninstalled_text('/s', {'data'})
        self.assertIn('Still in /s:\n- My settings and layouts\n- My fonts, images and layout files', text)
        self.assertNotIn('logs', text)

    def test_closing_it_runs_from_here_and_asks_again_next_time(self):
        with tempfile.TemporaryDirectory() as root:
            window = self.window(places(root))
            window.ask_box.setChecked(True)
            window.reject()  # what the X and Esc do
            self.assertFalse(window.choice().install)
            self.assertTrue(window.choice().ask_again)  # the tick is kept only with Run from here

    def test_start_tsu_is_ticked_with_its_note_and_the_window_no_taller_than_its_texts(self):
        where = places(Path('/home/u'), 'windows')
        window = self.window(where)
        self.assertTrue(window.start_tsu_box.isChecked())
        self.assertTrue(window.choice().start_tsu)
        window.start_tsu_box.setChecked(False)
        self.assertFalse(window.choice().start_tsu)
        window.fit_height()
        # Sized from the texts wrapped at its width: no gap under each (seen on 2026-12-06).
        self.assertEqual(window.height(), window.layout().totalHeightForWidth(window.width()))


def fake_window(choice):
    """An install window that is never shown and gives `choice`."""

    class Window:
        def __init__(self, *args, installer=None, **kwargs):
            self.args = args
            self.kwargs = kwargs
            self.installer = installer
            self.program = None

        def setWindowIcon(self, icon):
            pass

        def setStyleSheet(self, sheet):
            pass

        def show_centred(self, native):
            self.centred = True

        def exec(self):
            if choice.install:  # as Install does: the installer runs with the window open
                self.program = self.installer(choice)
            return 0

        def choice(self):
            return choice

    return Window


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class AskAndInstallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from test_install import make_bundle

        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        root = Path(self.root.name)
        self.where = places(root)
        self.bundle = make_bundle(root / 'Downloads')
        self.settings_path = root / 'config' / 'settings.json'

    def ask(self, choice):
        from turbohud.overlay.install_window import InstallChoice

        return app.ask_and_install(
            Settings(),
            self.settings_path,
            FakeNative(),
            None,
            self.where,
            self.bundle,
            window_class=fake_window(InstallChoice(**choice)),
        )

    def test_install_copies_adds_the_menu_entry_and_gives_the_program_to_start(self):
        settings, program = self.ask({'install': True, 'launcher': True, 'login': True, 'ask_again': True})
        self.assertEqual(program, self.where.program)
        self.assertTrue(self.where.program.exists())
        self.assertTrue(self.where.launcher.exists())
        self.assertTrue(self.where.autostart.exists())
        self.assertTrue(settings.ask_install)

    def test_run_from_here_with_dont_ask_again_is_saved(self):
        settings, program = self.ask({'install': False, 'launcher': True, 'login': False, 'ask_again': False})
        self.assertIsNone(program)
        self.assertFalse(settings.ask_install)
        self.assertFalse(load_settings(self.settings_path).ask_install)
        self.assertFalse(self.where.folder.exists())  # nothing installed

    def test_a_failed_install_says_so_and_runs_from_here(self):
        with (
            mock.patch.object(install, 'install', side_effect=install.InstallError('disk full')),
            mock.patch('PySide6.QtWidgets.QMessageBox.warning') as warning,
        ):
            _, program = self.ask({'install': True, 'launcher': True, 'login': False, 'ask_again': True})
        self.assertIsNone(program)
        self.assertIn('disk full', warning.call_args[0][2])
        self.assertFalse(self.where.launcher.exists())


if __name__ == '__main__':
    unittest.main()
