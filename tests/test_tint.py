"""The tint strength (asked for by the user on 2026-12-06: the tint behind the sections adjustable)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import styles
from turbohud.core.settings import Settings, load_settings, save_settings


class TintTest(unittest.TestCase):
    def tearDown(self):
        styles.set_tint_strength(styles.TINT_DEFAULT)

    def test_the_middle_as_made_the_ends_clear_and_solid(self):
        backdrop = (0, 0, 0, 40)
        self.assertEqual(styles.tinted(backdrop, styles.TINT_DEFAULT), backdrop)
        self.assertEqual(styles.tinted(backdrop, 0), (0, 0, 0, 0))
        self.assertEqual(styles.tinted(backdrop, 100), (0, 0, 0, 255))
        self.assertEqual(styles.tinted(backdrop, 25), (0, 0, 0, 20))
        self.assertLess(styles.tinted(backdrop, 60)[3], styles.tinted(backdrop, 80)[3])
        self.assertEqual(styles.tinted((), 80), ())  # no panel stays none

    def test_every_styles_panel_follows_it(self):
        made = styles.style_of('broadcast').panel
        styles.set_tint_strength(0)
        self.assertEqual(styles.style_of('broadcast').panel[3], 0)
        self.assertEqual(styles.style_of('cockpit').panel[3], 0)
        self.assertEqual(styles.style_of('minimal').panel, ())  # Minimal has none
        self.assertEqual(styles.tinted((0, 0, 0, 40))[3], 0)  # Classic's tint too
        styles.set_tint_strength(styles.TINT_DEFAULT)
        self.assertEqual(styles.style_of('broadcast').panel, made)

    def test_saved_and_as_made_by_default(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual(load_settings(path).tint_strength, styles.TINT_DEFAULT)
            save_settings(path, Settings(tint_strength=80))
            self.assertEqual(load_settings(path).tint_strength, 80)
            for wrong in (150, -5, 'dark', True, 2.5):
                path.write_text(json.dumps({'tint_strength': wrong}))
                self.assertEqual(load_settings(path).tint_strength, styles.TINT_DEFAULT)


if __name__ == '__main__':
    unittest.main()
