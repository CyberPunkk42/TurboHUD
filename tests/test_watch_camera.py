import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import watch_camera as w
from turbohud.core.settings import Settings, load_settings, save_settings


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

    def run_for(self, at, spectating='3', recording='shift+7', directing=False, seconds=1.0):
        for _ in range(int(seconds * 10)):
            self.now += 0.1
            self.camera.update(at, spectating, recording, directing, self.now)

    def test_each_kind_its_own_key_once(self):
        self.run_for(SPECTATING, seconds=60)
        self.assertEqual(self.pressed, ['3'])  # once: a camera chosen by hand after it stays
        self.run_for(None)
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, ['3', 'shift+7'])
        self.run_for(None)
        self.run_for(REPLAY)
        self.assertEqual(self.pressed, ['3', 'shift+7', 'shift+7'])  # again in the next

    def test_nothing_while_driving_or_with_no_key(self):
        self.run_for(DRIVING)
        self.run_for(SPECTATING, spectating='')
        self.run_for(REPLAY, recording='')
        self.assertEqual(self.pressed, [])

    def test_the_director_begins_with_shift_5_where_no_key_is_chosen(self):
        self.run_for(SPECTATING, spectating='', directing=True)
        self.run_for(REPLAY, directing=True)
        self.assertEqual(self.pressed, ['shift+5', 'shift+7'])

    def test_the_director_switched_on_and_off_leaves_a_chosen_camera(self):
        for directing in (False, True, False, True):
            self.run_for(SPECTATING, directing=directing)
        self.assertEqual(self.pressed, ['3'])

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
        self.assertIsNone(camera.update(SPECTATING, '3', '', True, 1.0))


class CameraSettingsTest(unittest.TestCase):
    def test_kept_and_only_camera_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual((Settings().spectating_camera, Settings().recording_camera), ('', ''))
            save_settings(path, Settings(spectating_camera='0', recording_camera='shift+9'))
            kept = load_settings(path)
            self.assertEqual((kept.spectating_camera, kept.recording_camera), ('0', 'shift+9'))
            for wrong in ('10', 'shift+', 'up', 5, None, ['5']):
                path.write_text(json.dumps({'spectating_camera': wrong}), encoding='utf-8')
                self.assertEqual(load_settings(path).spectating_camera, '')


class CameraKeysTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'win32', 'Windows only')
    def test_every_key_on_windows(self):
        from turbohud.overlay import windows

        for key in w.CAMERA_KEYS:
            self.assertIn(key, windows.KEY_CHORDS if '+' in key else windows.DIGIT_KEYS)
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
