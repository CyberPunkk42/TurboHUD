"""The HUD hidden while TSU is not in front (asked for by the user on 2026-12-06): core.front, the
systems' answers, the option and the sections' veil."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import settings as s
from turbohud.core.front import BACK_EVERY, FRONT_EVERY, FrontWatch, front_is_tsu, is_game, runs_game


class Asked:
    """A system's game_in_front, answering from a list and counting the questions."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.asked = 0

    def __call__(self):
        self.asked += 1
        return self.answers.pop(0) if self.answers else None


class GameNameTests(unittest.TestCase):
    def test_tsu_by_its_program_on_each_system(self):
        self.assertTrue(
            is_game(r'C:\Program Files (x86)\Steam\steamapps\common\Turbo Sliders Unlimited\TSU.exe')
        )
        self.assertTrue(is_game('tsu.exe'))
        self.assertTrue(is_game('TSU.x64'))
        self.assertTrue(
            is_game('/home/someone/.steam/steam/steamapps/common/Turbo Sliders Unlimited/TSU.x64')
        )
        for other in ('chrome.exe', 'Discord.exe', 'TurboHUD.exe', 'TSU.exe.bak', 'MyTSU.exe', '', None):
            self.assertFalse(is_game(other), other)

    def test_the_macs_wine_process_by_its_command_line(self):
        # CrossOver: TSU.exe runs in a Mac process of its own, its Windows path (with spaces) among the arguments.
        self.assertTrue(
            runs_game(r'C:\Program Files (x86)\Steam\steamapps\common\Turbo Sliders Unlimited\TSU.exe')
        )
        self.assertTrue(runs_game(r'wine64-preloader C:\games\TSU.exe -screen-fullscreen 1'))
        self.assertFalse(runs_game('/Applications/Safari.app/Contents/MacOS/Safari'))
        self.assertFalse(runs_game(r'wine64-preloader C:\windows\system32\explorer.exe'))


class FrontWatchTests(unittest.TestCase):
    def test_hidden_while_another_program_is_in_front_and_back_with_tsu(self):
        watch = FrontWatch(Asked(True, False, False, True))
        self.assertFalse(watch.update(True, True, 0.0))  # TSU in front: shown, nothing changed
        self.assertTrue(watch.update(True, True, 1.0))  # Alt+Tab to another program
        self.assertTrue(watch.veiled)
        self.assertFalse(watch.update(True, True, 2.0))  # still away: no change
        self.assertTrue(watch.update(True, True, 3.0))  # back in TSU
        self.assertFalse(watch.veiled)

    def test_back_in_tsu_it_shows_at_once(self):
        watch = FrontWatch(Asked(False, False, True))
        watch.update(True, True, 0.0)
        self.assertFalse(watch.update(True, True, BACK_EVERY))
        self.assertTrue(watch.update(True, True, 2 * BACK_EVERY))
        self.assertFalse(watch.veiled)

    def test_not_known_keeps_it_as_it_is(self):
        # While Alt+Tab switches, no window has the focus for a moment.
        watch = FrontWatch(Asked(False, None, None, True))
        watch.update(True, True, 0.0)
        self.assertTrue(watch.veiled)
        watch.update(True, True, 1.0)
        watch.update(True, True, 2.0)
        self.assertTrue(watch.veiled)
        watch.update(True, True, 3.0)
        self.assertFalse(watch.veiled)

    def test_the_system_is_asked_at_most_every_quarter_second(self):
        asked = Asked(*[True] * 10)
        watch = FrontWatch(asked)
        for frame in range(10):  # 10 frames in 0.18 s
            watch.update(True, True, frame * 0.02)
        self.assertEqual(asked.asked, 1)
        watch.update(True, True, FRONT_EVERY)
        self.assertEqual(asked.asked, 2)

    def test_never_hidden_in_move_mode_with_the_option_off_or_where_the_system_cannot_tell(self):
        watch = FrontWatch(Asked(False, False))
        watch.update(True, True, 0.0)
        self.assertTrue(watch.veiled)
        self.assertTrue(watch.update(True, False, 1.0))  # move mode: shown at once
        self.assertFalse(watch.veiled)
        watch.update(True, True, 1.01)  # locked again: asked at once, not a quarter second later
        self.assertTrue(watch.veiled)
        watch.update(False, True, 2.0)  # the option turned off
        self.assertFalse(watch.veiled)
        blind = FrontWatch(None)
        self.assertFalse(blind.update(True, True, 0.0))
        self.assertFalse(blind.veiled)


class OptionTests(unittest.TestCase):
    def test_on_by_default_but_on_the_mac_until_seen_there(self):
        self.assertTrue(s.hide_behind_default('win32'))
        self.assertTrue(s.hide_behind_default('linux'))
        self.assertFalse(s.hide_behind_default('darwin'))

    def test_kept_in_the_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual(s.load_settings(path).hide_behind, s.hide_behind_default())
            s.save_settings(path, s.Settings(hide_behind=not s.hide_behind_default()))
            self.assertEqual(s.load_settings(path).hide_behind, not s.hide_behind_default())
            path.write_text(json.dumps({'hide_behind': 'yes'}))
            self.assertEqual(s.load_settings(path).hide_behind, s.hide_behind_default())


class MacTsuInFrontTests(unittest.TestCase):
    # Where Space goes on the Mac (Hide TSU's own HUD, asked for by the user on 2026-12-07): TSU in front only.
    def test_tsu_in_front(self):
        runs = {7: True, 8: False}.get
        self.assertTrue(front_is_tsu(7, 1, runs))
        self.assertFalse(front_is_tsu(8, 1, runs))  # another app

    def test_turbohud_in_front_is_not_tsu(self):
        self.assertFalse(front_is_tsu(1, 1, lambda pid: True))  # its own windows: Space would not reach TSU

    def test_unknown(self):
        self.assertIsNone(front_is_tsu(0, 1, lambda pid: True))  # no app in front
        self.assertIsNone(front_is_tsu(9, 1, lambda pid: None))  # ps did not say


@unittest.skipUnless(sys.platform == 'win32', 'Windows only')
class WindowsAnswerTests(unittest.TestCase):
    def test_tsu_turbohud_another_program_or_not_known(self):
        from turbohud.overlay.windows import front_answer, program_of

        self.assertTrue(front_answer(40, 10, r'C:\Games\Turbo Sliders Unlimited\TSU.exe'))
        self.assertTrue(front_answer(10, 10, None))  # TurboHUD's own window (its settings)
        self.assertFalse(front_answer(40, 10, r'C:\Program Files\Mozilla Firefox\firefox.exe'))
        self.assertIsNone(front_answer(0, 10, None))  # no window in front for a moment
        self.assertIsNone(front_answer(40, 10, None))  # its program not found
        self.assertTrue(program_of(os.getpid()).lower().endswith('.exe'))

    def test_this_process_in_front_counts_as_turbohud(self):
        from unittest import mock

        from turbohud.overlay import windows

        native = windows.Native()
        with (
            mock.patch.object(windows.user32, 'GetForegroundWindow', return_value=1234),
            mock.patch.object(
                windows.user32,
                'GetWindowThreadProcessId',
                side_effect=lambda hwnd, pid: setattr(pid._obj, 'value', os.getpid()) or 1,
            ),
        ):
            self.assertTrue(native.game_in_front())
        with mock.patch.object(windows.user32, 'GetForegroundWindow', return_value=None):
            self.assertIsNone(native.game_in_front())


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class LinuxAnswerTests(unittest.TestCase):
    def test_tsu_turbohud_another_program_none_or_not_known(self):
        from turbohud.overlay.linux import front_answer

        self.assertTrue(front_answer(40, 10, 'TSU.x64'))
        self.assertTrue(front_answer(40, 10, 'TSU.exe'))  # through Proton
        self.assertTrue(front_answer(10, 10, None))
        self.assertFalse(front_answer(40, 10, 'firefox'))
        self.assertFalse(front_answer(0, 10, None))  # an empty workspace: TSU is not shown
        self.assertIsNone(front_answer(None, 10, None))  # Hyprland did not answer

    def test_the_programs_name_from_proc(self):
        from turbohud.overlay.linux import program_name

        with tempfile.TemporaryDirectory() as root:
            (Path(root) / '40').mkdir()
            (Path(root) / '40' / 'comm').write_text('TSU.x64\n')
            self.assertEqual(program_name(40, root), 'TSU.x64')
            self.assertIsNone(program_name(41, root))

    def test_asked_again_only_when_the_focus_moves(self):
        from turbohud.overlay import linux

        class Hypr:
            pid = 0
            asked = 0

            def active_pid(self):
                Hypr.asked += 1
                return self.pid

        class Events:
            def __init__(self):
                self.text = b''

            def readAll(self):
                text, self.text = self.text, b''
                return text

        native = linux.Native(hypr=Hypr())
        native.front_events = Events()
        native.front_text = ''
        native._ask_front()
        self.assertFalse(native.game_in_front())  # an empty workspace
        native.front_events.text = b'workspace>>2\nopenlayer>>x\n'
        native._read_front_events()
        self.assertEqual(Hypr.asked, 1)  # no focus change: not asked
        Hypr.pid = os.getpid()
        native.front_events.text = b'activewindow>>TurboHUD,TurboHUD - Settings\nactivewindowv2>>'
        native._read_front_events()
        self.assertEqual(Hypr.asked, 2)
        self.assertTrue(native.game_in_front())
        native.front_events.text = b'5e1d0\n'  # the rest of a line split between two reads: asked once whole
        native._read_front_events()
        self.assertEqual(Hypr.asked, 3)
        native.front_events.text = b'5e1d0\n'  # no new event: not asked
        native._read_front_events()
        self.assertEqual(Hypr.asked, 3)

    def test_no_answer_without_hyprland(self):
        from turbohud.overlay import linux

        native = linux.Native(hypr=None)
        self.assertFalse(native.tells_front)
        self.assertIsNone(native.game_in_front())


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class VeilTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self):
        from turbohud.core.hud import RACE_SECTIONS, Row
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        section = next(s for s in RACE_SECTIONS if s.name == 'times')
        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.close)
        window.resize(300, 60)
        window.backdrop = True
        window.show_content([Row('Last 1:02.345', 'medium')])
        return window

    @staticmethod
    def drawn(window):
        image = window.grab().toImage()
        return any(
            image.pixelColor(x, y).alpha()
            for x in range(0, image.width(), 3)
            for y in range(0, image.height(), 3)
        )

    def test_a_veiled_section_draws_nothing_and_needs_no_redraw(self):
        from turbohud.core.hud import Row

        window = self.window()
        self.assertTrue(self.drawn(window))
        self.assertTrue(window.tints_itself())
        window.set_veiled(True)
        self.assertFalse(self.drawn(window))
        self.assertFalse(window.tints_itself())  # no group tint behind it either
        self.assertFalse(window.show_content([Row('Last 1:01.000', 'medium')]))  # kept, not drawn
        window.set_veiled(False)
        self.assertTrue(self.drawn(window))
        self.assertEqual(window.rows[0].text, 'Last 1:01.000')  # what came meanwhile


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class ResizeByHandTests(unittest.TestCase):
    setUpClass = VeilTests.setUpClass
    window = VeilTests.window

    # Reported for the Mac on 2026-12-07: a resized section went back at once. In a race the Standings and Nearby
    # cars are fitted to their rows on every frame, so the app leaves them alone while this says a resize goes on.
    def mouse(self, window, kind, x, y):
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        point = QPointF(x, y)
        return QMouseEvent(
            kind, point, window.mapToGlobal(point), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier
        )

    def test_a_resize_by_hand_is_known_while_it_lasts_and_logged(self):
        from PySide6.QtGui import QMouseEvent

        window = self.window()
        window.set_locked(False)
        window.activateWindow = lambda: None
        resized = []
        window.text_resized.connect(resized.append)
        corner = (window.width() - 2, window.height() - 2)
        self.assertFalse(window.resizing_by_hand)
        with self.assertLogs('turbohud.overlay.window', 'INFO') as logged:
            window.mousePressEvent(self.mouse(window, QMouseEvent.MouseButtonPress, *corner))
            self.assertTrue(window.resizing_by_hand)
            window.mouseReleaseEvent(self.mouse(window, QMouseEvent.MouseButtonRelease, *corner))
        self.assertFalse(window.resizing_by_hand)
        self.assertEqual(resized, ['times'])
        self.assertTrue(any('resized by hand at' in line for line in logged.output))
        self.assertTrue(any('resized by hand to' in line for line in logged.output))


class SteppedBackTests(unittest.TestCase):
    """Move mode behind a folder opened from it (reported by the user on 2026-12-31: all of TurboHUD was gone)."""

    def back_at(self, answers):
        """The first second TurboHUD's windows come on top again, `answers` {second: game_in_front from then on}."""
        from turbohud.core.front import SteppedBack

        now = [0.0]
        stepped = SteppedBack(lambda: answers[max(at for at in answers if at <= now[0])], 0.0)
        for second in range(40):
            now[0] = float(second)
            if stepped.update(now[0]):
                return second
        return None

    def test_back_once_the_player_is(self):
        self.assertEqual(self.back_at({0: True, 1: None, 2: False, 20: None, 21: True}), 21)

    def test_behind_as_long_as_the_folder_or_another_program_is_in_front(self):
        self.assertIsNone(self.back_at({0: True, 1: False}))

    def test_on_top_again_where_no_folder_comes(self):
        self.assertEqual(self.back_at({0: True}), 10)


if __name__ == '__main__':
    unittest.main()
