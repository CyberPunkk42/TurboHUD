"""The player's own keys in TSU for the auto director (turbohud.core.tsu_keys, 2026-12-20): made-up keys.json files."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import tsu_keys as k

ARROWS = ('down', 'up')


def key(first, second=0, ctrl=False):
    return {'m_key1': first, 'm_ctrl1': ctrl, 'm_key2': second, 'm_ctrl2': False}


def keys(brake=None, accelerate=None, menu_down=None, menu_up=None, **sections):
    return {
        'Player1': {'brake': brake or key(274, 305), 'accelerate': accelerate or key(273)},
        'Navigation': {'MenuDown': menu_down or key(274), 'MenuUp': menu_up or key(273)},
        **sections,
    }


class PairsTest(unittest.TestCase):
    def test_tsus_own_keys_are_down_and_up_alone(self):
        self.assertEqual(k.pairs_in(keys()), (ARROWS,))

    def test_other_driving_keys_after_the_menus(self):
        self.assertEqual(k.pairs_in(keys(key(ord('s')), key(ord('w')))), (ARROWS, ('s', 'w')))

    def test_other_menu_keys_first_and_down_and_up_still_tried(self):
        found = k.pairs_in(keys(menu_down=key(ord('k')), menu_up=key(ord('i'))))
        self.assertEqual(found, (('k', 'i'), ARROWS))

    def test_the_second_key_where_the_first_cannot_be_pressed(self):
        found = k.pairs_in(keys(key(306, ord('s')), key(ord('x'), ord('w'), ctrl=True)))
        self.assertEqual(found, (ARROWS, ('s', 'w')))

    def test_never_left_right_space_or_a_key_with_another_use(self):
        self.assertEqual(k.pairs_in(keys(key(276), key(275))), (ARROWS,))
        self.assertEqual(k.pairs_in(keys(key(32), key(ord('w')))), (ARROWS,))
        camera = {'NextPreset': key(ord('c')), 'presets': {'Preset1': key(ord('1'))}}
        for code in (ord('c'), ord('1')):
            self.assertEqual(k.pairs_in(keys(key(code), key(ord('w')), Camera=camera)), (ARROWS,))

    def test_a_file_unlike_any_seen(self):
        for odd in (None, [], {}, {'Player1': 3}, {'Player1': {'brake': 's', 'accelerate': {'m_key1': []}}}):
            with self.subTest(odd=odd):
                self.assertEqual(k.pairs_in(odd), (ARROWS,))


class CarKeysTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write(self, account, text, when):
        path = self.folder / account / k.KEYS_FILE
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding='utf-8-sig')  # as TSU writes it
        os.utime(path, (when, when))
        return path

    def test_the_account_that_played_last(self):
        self.write('one', json.dumps(keys(key(ord('s')), key(ord('w')))), 1000)
        self.write('two', json.dumps(keys(key(ord('k')), key(ord('i')))), 2000)
        find = k.CarKeys(lambda: self.folder)
        self.assertEqual(find(), (ARROWS, ('k', 'i')))
        log = self.folder / 'one' / 'log.txt'
        log.write_text('')
        os.utime(log, (3000, 3000))
        self.assertEqual(find(), (ARROWS, ('s', 'w')))

    def test_down_and_up_where_it_cannot_be_read_and_no_path_in_the_log(self):
        for folder in (None, self.folder, self.folder / 'missing'):
            self.assertEqual(k.CarKeys(lambda folder=folder: folder)(), (ARROWS,))
        self.write('account', '{half', 1000)
        with self.assertLogs('turbohud.core.tsu_keys', 'INFO') as said:
            self.assertEqual(k.CarKeys(lambda: self.folder)(), (ARROWS,))
        self.assertNotIn('account', ' '.join(said.output))


class NativeKeysTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'win32', 'Windows only')
    def test_every_key_on_windows(self):
        from turbohud.overlay import windows

        self.assertLessEqual(set(k.KEY_NAMES.values()), set(windows.SINGLE_KEYS))
        self.assertEqual(len(set(windows.SINGLE_KEYS.values())), len(windows.SINGLE_KEYS))
        # Windows' own scan codes for the letters, where the keyboard is a US one.
        self.assertEqual([windows.SINGLE_KEYS[key][0] for key in 'wasd'], [0x11, 0x1E, 0x1F, 0x20])

    @unittest.skipUnless(sys.platform == 'darwin', 'Mac only')
    def test_every_key_on_the_mac(self):
        from turbohud.overlay import macos

        codes = [macos.key_events(name)[0][0] for name in k.KEY_NAMES.values()]
        self.assertEqual(len(set(codes)), len(codes))
        self.assertEqual([macos.key_events(key)[0][0] for key in 'wasd'], [0x0D, 0x00, 0x01, 0x02])


if __name__ == '__main__':
    unittest.main()
