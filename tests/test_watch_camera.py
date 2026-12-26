import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import watch_camera as w
from turbohud.core.settings import SectionPlace, Settings, load_settings, save_settings


def state(replay=False, spectating=False, paused=False, hud=False, controls=None):
    return SimpleNamespace(
        replay=replay, spectating=spectating, paused=paused, native_hud=hud, replay_controls=controls
    )


SPECTATING, REPLAY, DRIVING = state(spectating=True), state(replay=True), state()


class WatchCameraTest(unittest.TestCase):
    def setUp(self):
        self.pressed, self.front, self.allowed, self.now = [], True, True, 0.0
        self.camera = w.WatchCamera(self.press, lambda: self.front)

    def press(self, key):
        if self.allowed:
            self.pressed.append(key)
        return self.allowed

    def run_for(self, at, spectating='3', recording='shift+7', seconds=1.0):
        for _ in range(int(seconds * 10)):
            self.now += 0.1
            self.camera.update(at, spectating, recording, self.now)

    def test_each_kind_its_own_key_once(self):
        self.run_for(SPECTATING, seconds=60)
        self.assertEqual(self.pressed, ['3'])  # once: a camera chosen by hand after it stays
        self.run_for(None)
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, ['3', 'shift+7'])
        self.run_for(None, seconds=w.REWIND_GAP + 1)
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, ['3', 'shift+7', 'shift+7'])  # again in the next

    def test_a_rewind_leaves_the_camera_chosen_by_hand(self):
        # The user (2026-12-27): camera 3 by hand, then Shift+5 again after each rewind. TSU's recording is gone for 1 s
        # each time, then back with TSU's own HUD showing for 2 s.
        self.run_for(REPLAY)
        for _ in range(12):
            self.run_for(None)
            self.run_for(state(replay=True, hud=True), seconds=2)
            self.run_for(REPLAY, seconds=1)
        self.assertEqual(self.pressed, ['shift+7'])
        self.run_for(None)
        self.run_for(DRIVING)  # an event of one's own in between
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, ['shift+7', 'shift+7'])

    def test_a_soccer_match_has_a_camera_of_its_own(self):
        match = state(replay=True)
        match.arena = 'soccer'
        for soccer, pressed in (('0', ['0']), (w.NO_CAMERA, []), (None, ['shift+7'])):
            with self.subTest(soccer=soccer):
                self.setUp()
                for at in range(20):
                    self.camera.update(match, '3', 'shift+7', at / 10, soccer)
                self.assertEqual(self.pressed, pressed)
        self.camera.update(REPLAY, '3', 'shift+7', 5.0, '0')  # any other event: the usual one, there already
        self.assertEqual(self.pressed, ['shift+7'])

    def test_a_layouts_own_camera_comes_before_the_usual_ones(self):
        kept = Settings(preset_cameras={2: '3', 4: w.NO_CAMERA})
        self.assertEqual(w.watching_cameras(kept, 2), ('3', '3', '3'))
        self.assertEqual(w.watching_cameras(kept, 4), (w.NO_CAMERA,) * 3)
        for layout in (1, None):
            self.assertEqual(w.watching_cameras(kept, layout), ('shift+5', 'shift+5', '0'))

    def test_nothing_while_driving_or_with_no_key(self):
        self.run_for(DRIVING)
        self.run_for(SPECTATING, spectating=w.NO_CAMERA)
        self.run_for(REPLAY, recording=w.NO_CAMERA)
        self.assertEqual(self.pressed, [])

    def test_the_players_own_key_for_it(self):
        self.camera = w.WatchCamera(self.press, lambda: self.front, find_key={'3': 'f', 'shift+7': None}.get)
        self.run_for(SPECTATING)
        with self.assertLogs('turbohud.core.watch_camera', 'INFO') as said:
            self.run_for(REPLAY, seconds=20)  # on no key TurboHUD can press: said once, nothing pressed
        self.assertEqual((self.pressed, len(said.output)), (['f'], 1))

    def test_another_key_chosen_while_watching(self):
        self.run_for(SPECTATING)
        self.run_for(SPECTATING, spectating='4')
        self.assertEqual(self.pressed, ['3', '4'])

    def test_it_waits_until_the_key_would_reach_tsu(self):
        with self.assertLogs('turbohud.core.watch_camera', 'INFO') as said:
            self.run_for(state(replay=True, hud=True))
        self.assertEqual(len(said.output), 1)  # why, once
        self.run_for(state(replay=True, controls=True))
        self.run_for(state(replay=True, paused=True))
        self.front = False
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, [])
        self.front = True
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, ['shift+7'])

    def test_a_key_not_sent_is_tried_again(self):
        # The Mac without the Accessibility permission (the user's replay on build .4, 2026-12-07).
        self.allowed = False
        self.run_for(REPLAY)
        self.allowed = True
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, [])
        self.run_for(REPLAY, seconds=w.KEY_RETRY)
        self.assertEqual(self.pressed, ['shift+7'])

    def test_nothing_where_the_system_presses_no_keys(self):
        camera = w.WatchCamera(None, None)
        self.assertFalse(camera.available)
        self.assertIsNone(camera.update(SPECTATING, '3', '4', 1.0))


class CameraSettingsTest(unittest.TestCase):
    def test_kept_and_only_camera_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            # The user (2026-12-19): Shift+5 until the player chooses; cleared, none.
            self.assertEqual((Settings().spectating_camera, Settings().recording_camera), ('shift+5',) * 2)
            path.write_text(json.dumps({'soccer_camera': 'x'}), encoding='utf-8')
            self.assertEqual((Settings().soccer_camera, load_settings(path).soccer_camera), ('0', '0'))
            places = {number: {'lap': SectionPlace(10, 20, 300, 40)} for number in (1, 2)}
            cameras = {1: 'shift+3', 2: 'none', 9: '4'}  # 9: no such layout
            save_settings(path, Settings(presets=places, preset_cameras=cameras))
            self.assertEqual(load_settings(path).preset_cameras, {1: 'shift+3', 2: 'none'})
            save_settings(path, Settings(soccer_camera='shift+2'))
            self.assertEqual(load_settings(path).soccer_camera, 'shift+2')
            save_settings(path, Settings(spectating_camera=w.NO_CAMERA))
            self.assertEqual(load_settings(path).spectating_camera, w.NO_CAMERA)
            save_settings(path, Settings(spectating_camera='0', recording_camera='shift+9'))
            kept = load_settings(path)
            self.assertEqual((kept.spectating_camera, kept.recording_camera), ('0', 'shift+9'))
            for wrong in ('', '10', 'shift+', 'up', 5, None, ['5']):
                path.write_text(json.dumps({'spectating_camera': wrong}), encoding='utf-8')
                self.assertEqual(load_settings(path).spectating_camera, 'shift+5')


class CameraKeysTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'win32', 'Windows only')
    def test_every_key_on_windows(self):
        from turbohud.overlay import windows

        for key in w.CAMERA_KEYS:
            self.assertEqual(len(windows.chord_keys(key)), 2 if '+' in key else 1)
        scans = [windows.DIGIT_KEYS[digit][0] for digit in '1234567890']
        self.assertEqual(scans, list(range(0x02, 0x0C)))

    @unittest.skipUnless(sys.platform == 'darwin', 'Mac only')
    def test_every_key_on_the_mac(self):
        from turbohud.overlay import macos

        for key in w.CAMERA_KEYS:
            self.assertEqual(len(macos.key_events(key)), 4 if '+' in key else 2)
        self.assertEqual(macos.key_events('5'), [(0x17, True, 0, False), (0x17, False, 0, False)])


if __name__ == '__main__':
    unittest.main()
