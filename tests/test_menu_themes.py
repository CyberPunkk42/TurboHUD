"""The colour themes of TurboHUD's window (turbohud.core.menu_themes), asked for by the user on 2026-12-08."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from turbohud.core import menu_themes, settings
from turbohud.core.menu_themes import DEFAULT_MENU_THEME, MENU_THEMES, menu_palette, menu_theme_key


class MenuThemeTests(unittest.TestCase):
    def test_twelve_themes_each_its_own(self):
        self.assertEqual(len(MENU_THEMES), 12)
        self.assertEqual(len({key for key, *_ in MENU_THEMES}), 12)
        self.assertEqual(len({(main, accent) for *_, main, accent in MENU_THEMES}), 12)
        self.assertEqual(DEFAULT_MENU_THEME, 'ice')

    def test_a_palette_from_its_two_colours(self):
        theme = menu_palette('redline')
        self.assertEqual((theme.main, theme.accent), ((255, 42, 74), (252, 238, 10)))
        self.assertLess(sum(theme.ground), 60)  # a near-black ground
        self.assertGreater(theme.ground[0], theme.ground[2])  # with a little of its red in it
        self.assertGreater(sum(theme.text), 600)  # light text on it

    def test_an_unknown_theme_is_the_default(self):
        for value in (None, '', 'gone', 3, ['ice']):
            self.assertEqual(menu_theme_key(value), DEFAULT_MENU_THEME)
        self.assertEqual(menu_palette('gone').key, DEFAULT_MENU_THEME)
        self.assertEqual(menu_theme_key('toxic'), 'toxic')

    def test_mix_as_css_color_mix(self):
        self.assertEqual(menu_themes.mix((255, 0, 0), (0, 0, 255), 0.25), (64, 0, 191))


class KeptThemeTests(unittest.TestCase):
    def test_the_theme_is_kept_for_the_next_start(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            settings.save_settings(path, replace(settings.Settings(), menu_theme='synth'))
            self.assertEqual(json.loads(path.read_text(encoding='utf-8'))['menu_theme'], 'synth')
            self.assertEqual(settings.load_settings(path).menu_theme, 'synth')
            data = json.loads(path.read_text(encoding='utf-8'))
            data['menu_theme'] = 'gone'  # a theme no longer made
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(settings.load_settings(path).menu_theme, DEFAULT_MENU_THEME)

    def test_an_old_settings_file_opens_in_the_default(self):
        self.assertEqual(settings.Settings().menu_theme, DEFAULT_MENU_THEME)


if __name__ == '__main__':
    unittest.main()
