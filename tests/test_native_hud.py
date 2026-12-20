"""Hiding TSU's own HUD with its Space key (turbohud.core.native_hud, asked for by the user on 2026-12-06)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.native_hud import BAR_WAIT, CHECK_AFTER, PRESS_AFTER, PRESS_TRIES, NativeHudHider
from turbohud.core.settings import Settings, load_settings, save_settings


def race(shown, replay=False, controls=None, lights=False):
    return SimpleNamespace(
        native_hud=shown, replay=replay, replay_controls=controls, before_lights_out=lights
    )


class HiderTest(unittest.TestCase):
    def setUp(self):
        self.pressed = []
        self.front = True
        self.hider = NativeHudHider(lambda: self.pressed.append(1) or True, lambda: self.front)

    def run_for(self, shown, start, seconds, wanted=True, step=0.25, **state):
        for i in range(int(seconds / step) + 1):
            self.hider.update(wanted, race(shown, **state), True, start + i * step)

    def test_once_an_event_while_its_hud_shows_after_a_moment_on_the_grid(self):
        self.hider.update(True, race(True), True, 10.0)
        self.assertEqual(self.pressed, [])  # just on the grid: TSU's HUD settles first
        self.assertTrue(self.hider.update(True, race(True), True, 10.0 + PRESS_AFTER))
        self.run_for(True, 11.5, 1.0)  # not read hidden yet: not pressed again
        self.run_for(False, 12.5, 2.0)
        self.run_for(True, 15.0, 10.0)  # the player brings it back with Space: left so
        self.assertEqual(len(self.pressed), 1)
        self.hider.update(True, None, False, 30.0)  # the lobby: the next event afresh
        self.run_for(True, 31.0, 2.0)
        self.assertEqual(len(self.pressed), 2)

    def test_the_players_own_key_in_place_of_space(self):
        own, key = [], ['ctrl+h']
        self.hider = NativeHudHider(
            lambda: self.pressed.append(1) or True,
            lambda: True,
            press_key=lambda name: own.append(name) or True,
            find_key=lambda: key[0],
        )
        self.run_for(True, 0.0, 2.0)
        self.assertEqual((own, self.pressed), (['ctrl+h'], []))
        for at, found in ((10.0, None), (20.0, 'space')):  # none TurboHUD can press: only that event is left
            key[0] = found
            self.hider.update(True, None, False, at)
            self.run_for(True, at + 1, 2.0)
        self.assertEqual((own, self.pressed), (['ctrl+h'], [1]))

    def test_never_on_a_hidden_hud_or_unread(self):
        self.run_for(False, 0.0, 3.0)  # hidden already: a press would show it
        self.run_for(True, 3.0, 3.0)  # and the player then shows it: theirs
        self.hider.update(True, None, False, 10.0)
        self.run_for(None, 11.0, 3.0)  # not read
        self.assertEqual(self.pressed, [])

    def test_in_a_replay_too_and_a_miss_there_leaves_only_that_replay(self):
        # The user (2026-12-06): Space hides TSU's HUD in a replay as well; it had stayed up.
        with self.assertLogs('turbohud.core.native_hud', 'INFO') as logged:
            self.run_for(True, 0.0, PRESS_AFTER + CHECK_AFTER + 1, replay=True)
        self.assertEqual(len(self.pressed), 1)
        self.assertIn('in the replay', ' '.join(logged.output))
        self.hider.update(True, None, False, 20.0)
        self.run_for(True, 21.0, 2.0)  # the next event: pressed again
        self.assertEqual(len(self.pressed), 2)

    def test_only_with_tsu_itself_in_front_and_the_option_on(self):
        self.front = False  # TurboHUD's settings window, or another program, in front
        self.run_for(True, 0.0, 3.0)
        self.run_for(True, 3.0, 3.0, wanted=False)
        self.assertEqual(self.pressed, [])
        self.front = True
        self.run_for(True, 6.0, 1.0)
        self.assertEqual(len(self.pressed), 1)

    def test_pressed_again_once_then_only_that_event_is_left_alone(self):
        # The user (2026-12-09): after one miss TSU's HUD stayed in every later race of the session.
        with self.assertLogs('turbohud.core.native_hud', 'INFO') as logged:
            self.run_for(True, 0.0, PRESS_AFTER + PRESS_TRIES * CHECK_AFTER + 2)
        self.assertEqual(len(self.pressed), PRESS_TRIES)
        self.assertIn('not pressed again in this event', ' '.join(logged.output))
        self.hider.update(True, None, False, 30.0)  # the next event: tried afresh
        self.run_for(True, 31.0, 2.0)
        self.assertEqual(len(self.pressed), PRESS_TRIES + 1)

    def test_a_second_press_that_hides_it_ends_the_event(self):
        self.run_for(True, 0.0, PRESS_AFTER + CHECK_AFTER + 0.5)
        self.run_for(False, 10.0, 5.0)
        self.run_for(True, 15.0, 10.0)  # the player shows it again: theirs
        self.assertEqual(len(self.pressed), 2)

    def test_a_race_on_the_grid_waits_for_the_lights(self):
        # The user (2026-12-09): TSU's HUD stayed in races, qualifying and special events, hidden only in
        # practice and replays, which have no lights.
        self.run_for(True, 0.0, 10.0, lights=True)
        self.assertEqual(self.pressed, [])
        self.assertTrue(self.hider.update(True, race(True), True, 10.5))  # lights out: pressed at once
        self.assertEqual(len(self.pressed), 1)

    def test_nothing_where_the_system_cannot_press(self):
        hider = NativeHudHider(None, None)
        self.assertFalse(hider.available)
        self.assertFalse(hider.update(True, race(True), True, 5.0))


class ReplayBarTest(unittest.TestCase):
    # The user (2026-12-07): in the replays TSU's HUD and its replay control bar stayed. The bar takes the keys
    # while it shows, and a left click closes it (on a closed bar a click opens it).
    def setUp(self):
        self.events = []
        self.hider = NativeHudHider(
            lambda: self.events.append('space') or True,
            lambda: True,
            lambda: self.events.append('click') or True,
        )

    def test_the_bar_is_clicked_away_before_space(self):
        self.hider.update(True, race(True, replay=True, controls=True), True, 10.0)
        self.hider.update(True, race(True, replay=True, controls=True), True, 10.0 + PRESS_AFTER)
        self.assertEqual(self.events, ['click'])
        self.hider.update(True, race(True, replay=True, controls=True), True, 10.5 + PRESS_AFTER)
        self.assertEqual(self.events, ['click'])  # once, then waited on
        self.hider.update(True, race(True, replay=True, controls=False), True, 11.0 + PRESS_AFTER)
        self.assertEqual(self.events, ['click', 'space'])  # gone: Space

    def test_space_anyway_if_the_bar_stays(self):
        self.hider.update(True, race(True, replay=True, controls=True), True, 10.0)
        self.hider.update(True, race(True, replay=True, controls=True), True, 10.0 + PRESS_AFTER)
        self.hider.update(True, race(True, replay=True, controls=True), True, 10.0 + PRESS_AFTER + BAR_WAIT)
        self.assertEqual(self.events, ['click', 'space'])

    def test_no_click_on_a_closed_bar_or_outside_replays(self):
        for state in (
            race(True, replay=True, controls=False),
            race(True, controls=True),
            race(True, replay=True),
        ):
            self.events.clear()
            hider = NativeHudHider(
                lambda: self.events.append('space') or True,
                lambda: True,
                lambda: self.events.append('click') or True,
            )
            hider.update(True, state, True, 10.0)
            hider.update(True, state, True, 10.0 + PRESS_AFTER)
            self.assertEqual(self.events, ['space'], state)


class OptionTest(unittest.TestCase):
    def test_on_by_default_and_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertTrue(load_settings(path).hide_tsu_hud)
            save_settings(path, Settings(hide_tsu_hud=False))
            self.assertFalse(load_settings(path).hide_tsu_hud)
            path.write_text(json.dumps({'hide_tsu_hud': 'no'}))
            self.assertTrue(load_settings(path).hide_tsu_hud)


@unittest.skipUnless(sys.platform == 'win32', 'Windows only')
class WindowsTest(unittest.TestCase):
    def test_space_by_its_scan_code_down_and_up(self):
        import ctypes

        from turbohud.overlay import windows

        self.assertEqual(ctypes.sizeof(windows.INPUT), 40)  # Windows' INPUT on 64 bits
        inputs = windows.space_inputs()
        self.assertEqual([i.u.ki.wScan for i in inputs], [0x39, 0x39])
        self.assertEqual(
            [i.u.ki.dwFlags for i in inputs],
            [windows.KEYEVENTF_SCANCODE, windows.KEYEVENTF_SCANCODE | windows.KEYEVENTF_KEYUP],
        )


class KeyAccessWarningTest(unittest.TestCase):
    """The Mac: a press or click macOS refuses for lack of the Accessibility permission says so once a session
    (turbohud.app.KeyAccessWarning, asked for by the user on 2026-12-11)."""

    def setUp(self):
        from turbohud import app

        self.app = app
        self.warnings = []

    def warning(self, allowed):
        return self.app.KeyAccessWarning(allowed, lambda: self.warnings.append(1))

    def test_refused_presses_and_clicks_warn_once(self):
        keys = self.warning(lambda: False)
        space = keys.wrap(lambda: False)
        key = keys.wrap(lambda name: False)
        self.assertFalse(space())
        self.assertFalse(key('shift+5'))
        self.assertFalse(space())
        self.assertEqual(self.warnings, [1])

    def test_a_press_that_goes_out_says_nothing(self):
        keys = self.warning(lambda: False)  # say the check is wrong: the press went out all the same
        self.assertTrue(keys.wrap(lambda: True)())
        self.assertEqual(self.warnings, [])

    def test_a_press_missed_with_the_permission_given_says_nothing(self):
        keys = self.warning(lambda: True)  # no key event, say: not the permission
        self.assertFalse(keys.wrap(lambda: False)())
        self.assertEqual(self.warnings, [])

    def test_no_check_or_no_press_leaves_the_action_as_it_is(self):
        def press():
            return False

        self.assertIs(self.warning(None).wrap(press), press)  # Windows: no permission to check
        self.assertIsNone(
            self.warning(lambda: False).wrap(None)
        )  # nothing to press: the hider stays unavailable

    def test_the_hider_and_the_director_get_the_wrapped_presses(self):
        source = Path(self.app.__file__).read_text(encoding='utf-8')
        for name in ('press_space', 'press_key', 'click'):
            self.assertIn(f"key_access.wrap(getattr(native, '{name}', None))", source)
        self.assertIn('live.warning() or key_note or shortcut_note', source)

    def test_the_button_and_a_click_on_the_notice_open_accessibility(self):
        source = Path(self.app.__file__).read_text(encoding='utf-8')
        self.assertIn('settings_window.key_access_requested.connect(show_key_access)', source)
        self.assertIn("show_key_access() if message_shown[0] == 'key access'", source)
        self.assertIn("message_shown[0] = 'key access'", source)

    def test_the_note_names_where_to_allow_it(self):
        self.assertIn('Privacy & Security > Accessibility', self.app.KEY_ACCESS_NOTE)


@unittest.skipUnless(sys.platform == 'darwin', 'the Mac')
class AccessibilitySettingsTest(unittest.TestCase):
    """The Mac's Accessibility settings: System Settings at Accessibility and TurboHUD in Finder (asked for by the
    user on 2026-12-11), only opened."""

    def test_the_built_app_opens_the_pane_and_shows_itself_in_finder(self):
        from turbohud.overlay.macos import ACCESSIBILITY_PANE, app_bundle, key_access_commands

        executable = '/Applications/TurboHUD.app/Contents/MacOS/TurboHUD'
        self.assertEqual(app_bundle(executable), '/Applications/TurboHUD.app')
        self.assertEqual(
            key_access_commands(executable),
            [['open', ACCESSIBILITY_PANE], ['open', '-R', '/Applications/TurboHUD.app']],
        )
        self.assertIn('Privacy_Accessibility', ACCESSIBILITY_PANE)

    def test_from_the_source_only_the_pane(self):
        from turbohud.overlay.macos import app_bundle, key_access_commands

        python = '/Users/<user>/TurboHUD/.buildtools/venv/bin/python'
        self.assertIsNone(app_bundle(python))
        self.assertEqual(len(key_access_commands(python)), 1)
        self.assertIsNone(app_bundle('/Applications/Other.app/Contents/Resources/x'))

    def test_show_key_access_runs_them_and_a_failure_is_only_logged(self):
        from turbohud.overlay.macos import Native

        ran = []

        def run(command):
            ran.append(command)
            raise OSError('no open')

        Native.show_key_access(None, '/Applications/TurboHUD.app/Contents/MacOS/TurboHUD', run)
        self.assertEqual(len(ran), 2)


if __name__ == '__main__':
    unittest.main()
