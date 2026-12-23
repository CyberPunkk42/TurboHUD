"""The short hints over the game (turbohud.core.hints, asked for by the user on 2026-12-15)."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from turbohud.core.hints import FADE_SECONDS, LAYOUT_SECONDS, SETTLE_SECONDS, SHOW_SECONDS, Hints, LayoutName
from turbohud.core.settings import Settings, load_settings, save_settings


def race(hud=None, **state):
    plain = {'replay': False, 'spectating': False, 'hotlapping': False, 'on_a_track': True}
    return SimpleNamespace(native_hud=hud, **{**plain, **state})


class HintTests(unittest.TestCase):
    def setUp(self):
        self.hints = Hints()
        self.now = 0.0

    def run_for(self, seconds, state, grid=True, **options):
        """The hints shown over `seconds`, in order; True in `self.grew` when one was learnt."""
        shown, self.grew = [], False
        for _step in range(int(seconds / 0.25)):
            self.now += 0.25
            self.grew |= self.hints.update(state, grid, self.now, **options)
            if self.hints.name and (not shown or shown[-1] != self.hints.name):
                shown.append(self.hints.name)
        return shown

    def test_tsus_hud_brought_up_in_a_race_shows_it_once_for_a_few_seconds(self):
        self.assertEqual(self.run_for(SETTLE_SECONDS + 1, race(False)), [])
        self.assertEqual(self.run_for(2, race(True)), ['tsu_hud'])
        self.assertEqual(self.run_for(SHOW_SECONDS, race(True)), ['tsu_hud'])
        self.assertIsNone(self.hints.name)  # gone by itself, TSU's HUD still up
        self.run_for(1, None, grid=False)
        self.run_for(SETTLE_SECONDS + 1, race(False))
        self.assertEqual(self.run_for(2, race(True)), [])  # not again while TurboHUD runs

    def test_not_for_a_hud_up_from_the_start_or_as_an_event_settles(self):
        self.assertEqual(self.run_for(10, race(True)), [])
        self.run_for(1, None, grid=False)
        self.run_for(1, race(False))
        self.run_for(1, race(None))
        self.assertEqual(self.run_for(5, race(True)), [])

    def test_hidden_by_the_player_it_goes_at_once_and_never_comes_again(self):
        self.run_for(SETTLE_SECONDS + 1, race(False))
        self.run_for(1, race(True))
        self.assertEqual(self.run_for(1, race(False)), [])
        self.assertTrue(self.grew)
        self.assertEqual(self.hints.known, {'tsu_hud'})
        self.hints = Hints(self.hints.known)  # the next start
        self.run_for(SETTLE_SECONDS + 1, race(False))
        self.assertEqual(self.run_for(2, race(True)), [])
        self.hints.forget()  # the option ticked again
        self.run_for(1, None, grid=False)  # the next event
        self.run_for(SETTLE_SECONDS + 1, race(False))
        self.assertEqual(self.run_for(2, race(True)), ['tsu_hud'])

    def test_hidden_by_turbohud_teaches_the_player_nothing(self):
        self.run_for(2, race(True))
        self.run_for(1, race(False), own_press=self.now)
        self.assertEqual(self.hints.known, set())

    def test_the_auto_director_off_while_watching_a_race(self):
        for state in ({'replay': True}, {'spectating': True}):
            with self.subTest(state=state):
                self.hints = Hints()
                self.assertEqual(self.run_for(SETTLE_SECONDS, race(**state), director=False), [])
                self.assertEqual(self.run_for(1, race(**state), director=False), ['director'])
                self.assertEqual(self.run_for(1, race(**state), director=True), [])  # switched on: gone
                self.assertEqual(self.hints.known, {'director'})

    def test_no_director_hint_where_it_is_of_no_use(self):
        for state, director in (
            (race(), False),  # driving
            (race(replay=True), None),  # no auto director on this system
            (race(replay=True), True),
            (race(spectating=True, hotlapping=True), False),
            (race(spectating=True, on_a_track=False), False),
        ):
            self.hints = Hints()
            self.assertEqual(self.run_for(10, state, director=director), [])

    def test_nothing_while_it_may_not_show_and_one_at_a_time(self):
        watched = {'replay': True}
        self.assertEqual(self.run_for(10, race(False, **watched), director=False, clear=False), [])
        self.assertEqual(self.run_for(1, race(False, **watched), director=False), ['director'])
        self.assertEqual(self.run_for(1, race(True, **watched), director=False), ['director'])
        self.assertEqual(self.run_for(1, race(True, **watched), director=False, clear=False), [])

    def test_it_fades_in_and_out(self):
        self.run_for(SETTLE_SECONDS + 1, race(False))
        self.assertEqual(self.hints.level(self.now), 0.0)
        self.run_for(0.25, race(True))
        self.assertEqual(self.hints.level(self.now), 0.0)
        self.assertAlmostEqual(self.hints.level(self.now + FADE_SECONDS / 2), 0.5)
        self.assertEqual(self.hints.level(self.now + SHOW_SECONDS / 2), 1.0)
        self.assertAlmostEqual(self.hints.level(self.now + SHOW_SECONDS - FADE_SECONDS / 2), 0.5)

    def test_kept_in_the_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual((Settings().hints, Settings().hints_known), (True, ()))
            save_settings(path, Settings(hints=False, hints_known=('director',)))
            loaded = load_settings(path)
            self.assertEqual((loaded.hints, loaded.hints_known), (False, ('director',)))
            path.write_text(json.dumps({'hints': 'no', 'hints_known': ['nonsense', 'tsu_hud', 3]}))
            loaded = load_settings(path)
            self.assertEqual((loaded.hints, loaded.hints_known), (True, ('tsu_hud',)))


class LayoutNameTests(unittest.TestCase):
    def test_a_loaded_layouts_number_and_name_for_a_moment(self):
        said = LayoutName()
        self.assertEqual(said.level(10.0), 0.0)
        said.loaded(2, 'Spectator', 10.0)
        self.assertEqual((said.text, said.level(10.0)), ('Layout 2: Spectator', 0.0))
        self.assertEqual(said.level(10.0 + FADE_SECONDS), 1.0)
        self.assertEqual(said.level(10.0 + LAYOUT_SECONDS), 0.0)

    def test_stepping_on_changes_the_text_without_a_flicker(self):
        said = LayoutName()
        said.loaded(2, 'Spectator', 10.0)
        said.loaded(3, '', 11.0)
        self.assertEqual((said.text, said.level(11.0)), ('Layout 3', 1.0))
        self.assertEqual(said.level(10.0 + LAYOUT_SECONDS), 1.0)  # its own time from the last step
        said.clear()
        self.assertEqual(said.level(11.0), 0.0)

    def test_the_option_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertTrue(Settings().layout_name)
            save_settings(path, Settings(layout_name=False))
            self.assertFalse(load_settings(path).layout_name)


class HintWindowTests(unittest.TestCase):
    def test_at_the_top_middle_of_the_screen_and_gone_after(self):
        from PySide6.QtWidgets import QApplication

        from turbohud.overlay.window import HintWindow

        app = QApplication.instance() or QApplication([])
        window = HintWindow(SimpleNamespace(raise_window=lambda widget: 'test'))
        self.addCleanup(window.close)
        screen = (100, 50, 1920, 1080)
        window.step("TSU's own HUD is on. Space hides it.", 1.0, screen)
        app.processEvents()
        self.assertTrue(window.isVisible())
        self.assertAlmostEqual(window.geometry().center().x(), 100 + 960, delta=2)
        self.assertTrue(50 < window.y() < 50 + 1080 // 5)
        self.assertLess(window.width(), 1920)
        window.step('A long hint ' * 40, 1.0, screen)
        self.assertLessEqual(window.width(), 1920)  # never wider than the screen
        window.step('', 0.0, screen)
        self.assertFalse(window.isVisible())


if __name__ == '__main__':
    unittest.main()
