import dataclasses
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from typing import ClassVar
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import settings as s


class SettingsDirTests(unittest.TestCase):
    home = Path('/home/racer')

    def test_windows_uses_appdata(self):
        folder = s.settings_dir('win32', {'APPDATA': r'C:\Users\x\AppData\Roaming'}, self.home)
        self.assertEqual(folder, Path(r'C:\Users\x\AppData\Roaming') / 'TurboHUD')

    def test_windows_without_appdata(self):
        self.assertEqual(
            s.settings_dir('win32', {}, self.home), self.home / 'AppData' / 'Roaming' / 'TurboHUD'
        )

    def test_mac(self):
        folder = s.settings_dir('darwin', {}, self.home)
        self.assertEqual(folder, self.home / 'Library' / 'Application Support' / 'TurboHUD')

    def test_linux_follows_xdg(self):
        self.assertEqual(s.settings_dir('linux', {}, self.home), self.home / '.config' / 'TurboHUD')
        folder = s.settings_dir('linux', {'XDG_CONFIG_HOME': '/cfg'}, self.home)
        self.assertEqual(folder, Path('/cfg') / 'TurboHUD')


class LoadSaveTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / 'sub' / 'settings.json'

    def tearDown(self):
        self.folder.cleanup()

    def test_round_trip(self):
        theme = s.Theme(text_color='#eeeeee', accent_color='#00ff00', outline_color='#10203040', scale=1.5)
        settings = s.Settings(placement=(300, 12, 700, 250), theme=theme)
        s.save_settings(self.path, settings)
        self.assertEqual(s.load_settings(self.path), settings)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])  # no temporary file left

    def test_colour_choices_kept(self):
        # Asked for by the user on 2026-11-21: colour-blind colours for all or chosen sections, Legacy colours.
        settings = s.Settings(
            colour_blind='chosen', colour_blind_sections=('fuel', 'radar'), legacy_colours=True
        )
        s.save_settings(self.path, settings)
        self.assertEqual(s.load_settings(self.path), settings)
        self.assertEqual((s.Settings().colour_blind, s.Settings().legacy_colours), ('off', False))
        self.path.write_text(
            '{"colour_blind": "sometimes", "colour_blind_sections": ["fuel", 3, "fuel", ""]}',
            encoding='utf-8',
        )
        loaded = s.load_settings(self.path)
        self.assertEqual((loaded.colour_blind, loaded.colour_blind_sections), ('off', ('fuel',)))

    def test_the_controller_button_for_the_narrow_view_kept(self):
        self.assertEqual(s.Settings().narrow_button, '')  # off at first
        s.save_settings(self.path, s.Settings(narrow_button='xbox:D-pad up'))
        self.assertEqual(s.load_settings(self.path).narrow_button, 'xbox:D-pad up')
        s.save_settings(self.path, s.Settings(narrow_button='pad:Paddle 1'))  # the Mac's
        self.assertEqual(s.load_settings(self.path).narrow_button, 'pad:Paddle 1')
        for wrong in ('"L4"', '7', '"steam:"', 'null'):
            self.path.write_text(f'{{"narrow_button": {wrong}}}', encoding='utf-8')
            self.assertEqual(s.load_settings(self.path).narrow_button, '')

    def test_the_standings_narrow_view_kept(self):
        # Asked for by the user on 2026-12-04: a narrow view of the Standings, switched by a key.
        self.assertEqual((s.Settings().narrow_columns, s.Settings().standings_narrow), (('gap',), False))
        settings = s.Settings(narrow_columns=('flag', 'gap'), standings_narrow=True)
        s.save_settings(self.path, settings)
        self.assertEqual(s.load_settings(self.path), settings)
        self.path.write_text(
            '{"narrow_columns": ["best", "nonsense", 3], "standings_narrow": "yes"}', encoding='utf-8'
        )
        loaded = s.load_settings(self.path)
        self.assertEqual((loaded.narrow_columns, loaded.standings_narrow), (('best',), False))
        self.path.write_text('{"narrow_columns": []}', encoding='utf-8')
        self.assertEqual(s.load_settings(self.path).narrow_columns, ())  # every column off: place and name

    def test_the_standings_show_the_columns_of_their_view(self):
        full = s.Settings(lap_columns=('flag', 'lap', 'gap', 'best'), narrow_columns=('gap',))
        self.assertEqual(s.standings_columns(full), ('flag', 'lap', 'gap', 'best'))
        self.assertEqual(s.standings_columns(replace(full, standings_narrow=True)), ('gap',))

    def test_missing_or_broken_file_gives_defaults(self):
        self.assertEqual(s.load_settings(self.path), s.Settings())
        self.path.parent.mkdir(parents=True)
        for content in ('not json', '[1, 2]', '{}', '{"placement": 5, "theme": "red"}'):
            with self.subTest(content=content):
                self.path.write_text(content, encoding='utf-8')
                self.assertEqual(s.load_settings(self.path), s.Settings())

    def test_wrong_values_fall_back_one_by_one(self):
        self.path.parent.mkdir(parents=True)
        data = {
            'placement': {'x': 5, 'y': 6, 'width': 10, 'height': 10},
            'theme': {'text_color': 'red', 'accent_color': '#123456', 'scale': 99, 'outline_color': None},
        }
        self.path.write_text(json.dumps(data), encoding='utf-8')
        settings = s.load_settings(self.path)
        self.assertEqual(settings.placement, (5, 6, s.MIN_WIDTH, s.MIN_HEIGHT))
        self.assertEqual(settings.theme.text_color, s.Theme().text_color)
        self.assertEqual(settings.theme.accent_color, '#123456')
        self.assertEqual(settings.theme.outline_color, s.Theme().outline_color)
        self.assertEqual(settings.theme.scale, s.MAX_SCALE)

    def test_scale_must_be_a_number(self):
        self.path.parent.mkdir(parents=True)
        for scale in (True, '2', None):
            with self.subTest(scale=scale):
                self.path.write_text(json.dumps({'theme': {'scale': scale}}), encoding='utf-8')
                self.assertEqual(s.load_settings(self.path).theme.scale, 1.0)


class SectionPlaceTests(unittest.TestCase):
    def test_section_places_and_visibility_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            places = {
                'delta': s.SectionPlace(2000, 600, 300, 60),
                'times': s.SectionPlace(10, 20, 250, 40, visible=False),
            }
            s.save_settings(path, s.Settings(sections=places))
            self.assertEqual(s.load_settings(path).sections, places)

    def test_an_old_file_without_sections_still_loads(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            path.write_text(json.dumps({'placement': {'x': 40, 'y': 40, 'width': 626, 'height': 688}}))
            loaded = s.load_settings(path)
            self.assertEqual(loaded.sections, {})
            self.assertEqual(loaded.placement, (40, 40, 626, 688))

    def test_broken_section_entries_are_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            path.write_text(
                json.dumps(
                    {
                        'sections': {
                            'lap': {'x': 1, 'y': 2, 'width': 100, 'height': 30},
                            'delta': {'x': 'left'},
                            'times': 'nonsense',
                            'current': {'x': 1, 'y': 2, 'width': 0, 'height': 0},
                        }
                    }
                )
            )
            self.assertEqual(list(s.load_settings(path).sections), ['lap'])


class SpeedUnitSettingTests(unittest.TestCase):
    def test_kept_and_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            s.save_settings(path, s.Settings(speed_unit='mph'))
            self.assertEqual(s.load_settings(path).speed_unit, 'mph')
            path.write_text(json.dumps({'speed_unit': 'knots'}))
            self.assertEqual(s.load_settings(path).speed_unit, 'kmh')

    def test_backdrop_option_round_trips_and_is_off_by_default(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(s.load_settings(path).backdrop)
            s.save_settings(path, s.Settings(backdrop=True))
            self.assertTrue(s.load_settings(path).backdrop)
            path.write_text(json.dumps({'backdrop': 'yes'}))
            self.assertFalse(s.load_settings(path).backdrop)

    def test_quit_with_tsu_round_trips_and_is_off_by_default(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(s.load_settings(path).quit_with_tsu)
            s.save_settings(path, s.Settings(quit_with_tsu=True))
            self.assertTrue(s.load_settings(path).quit_with_tsu)
            path.write_text(json.dumps({'quit_with_tsu': 'yes'}))
            self.assertFalse(s.load_settings(path).quit_with_tsu)

    def test_other_cars_on_the_track_map_round_trip_and_are_off_by_default(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(s.load_settings(path).map_others)
            s.save_settings(path, s.Settings(map_others=True))
            self.assertTrue(s.load_settings(path).map_others)
            path.write_text(json.dumps({'map_others': 1}))
            self.assertFalse(s.load_settings(path).map_others)
            path.write_text(json.dumps({}))
            self.assertTrue(s.load_settings(path).radar_cone)  # as it was before the option
            s.save_settings(path, s.Settings(radar_cone=False))
            self.assertFalse(s.load_settings(path).radar_cone)
            path.write_text(json.dumps({}))
            self.assertTrue(s.load_settings(path).radar_lines)  # Cockpit's radar as it was before the option
            s.save_settings(path, s.Settings(radar_lines=False))
            self.assertFalse(s.load_settings(path).radar_lines)
            path.write_text(json.dumps({}))
            self.assertTrue(s.load_settings(path).sector_bars)  # on, as before the option
            s.save_settings(path, s.Settings(sector_bars=False))
            self.assertFalse(s.load_settings(path).sector_bars)
            path.write_text(json.dumps({}))
            self.assertTrue(s.load_settings(path).yellow_flags)  # on, as when they came
            s.save_settings(path, s.Settings(yellow_flags=False))
            self.assertFalse(s.load_settings(path).yellow_flags)
            self.assertFalse(s.load_settings(path).blue_frame)  # off at first (the user, 2026-12-15)
            s.save_settings(path, s.Settings(blue_frame=True))
            self.assertTrue(s.load_settings(path).blue_frame)
            path.write_text(json.dumps({}))
            self.assertTrue(s.load_settings(path).classes)
            self.assertTrue(s.load_settings(path).clan_tags)  # on, as when they came
            s.save_settings(path, s.Settings(clan_tags=False))
            self.assertFalse(s.load_settings(path).clan_tags)
            path.write_text(json.dumps({}))
            self.assertEqual(s.load_settings(path).class_tags, s.CLASS_TAGS)
            s.save_settings(path, s.Settings(classes=False, class_tags=('GT3', 'LMP')))
            self.assertFalse(s.load_settings(path).classes)
            self.assertEqual(s.load_settings(path).class_tags, ('GT3', 'LMP'))
            path.write_text(json.dumps({'class_tags': [' [gt3] ', 'lmp', 'GT3', 'MUCHTOOLONG', 7]}))
            self.assertEqual(s.load_settings(path).class_tags, ('GT3', 'LMP'))
            path.write_text(json.dumps({'class_tags': []}))
            self.assertEqual(s.load_settings(path).class_tags, s.CLASS_TAGS)


class FitOnScreensTests(unittest.TestCase):
    screens = ((0, 0, 1920, 1080), (1920, 0, 1280, 1024))

    def test_kept_when_on_a_screen(self):
        for placement in ((40, 40, 420, 150), (2000, 900, 420, 150), (-100, 10, 420, 150)):
            with self.subTest(placement=placement):
                self.assertEqual(s.fit_on_screens(placement, self.screens), placement)

    def test_moved_back_when_off_every_screen(self):
        self.assertEqual(s.fit_on_screens((4000, 40, 420, 150), self.screens), (40, 40, 420, 150))
        self.assertEqual(s.fit_on_screens((40, 1500, 420, 150), self.screens), (40, 40, 420, 150))

    def test_kept_when_no_screens_are_known(self):
        self.assertEqual(s.fit_on_screens((4000, 40, 420, 150), []), (4000, 40, 420, 150))


class SectionTintTests(unittest.TestCase):
    def path(self):
        return Path(tempfile.mkdtemp()) / 'settings.json'

    def test_it_round_trips_also_in_a_preset_and_is_off_by_default(self):
        path = self.path()
        place = s.SectionPlace(1, 2, 300, 40, tint=True)
        s.save_settings(path, s.Settings(sections={'lap': place}, presets={1: {'lap': place}}))
        loaded = s.load_settings(path)
        self.assertTrue(loaded.sections['lap'].tint)
        self.assertTrue(loaded.presets[1]['lap'].tint)
        self.assertFalse(s.SectionPlace(1, 2, 300, 40).tint)

    def test_a_file_from_before_takes_the_tint_it_had_for_all(self):
        path = self.path()
        entry = {'x': 1, 'y': 2, 'width': 30, 'height': 40}
        path.write_text(
            json.dumps({'backdrop': True, 'sections': {'lap': entry}, 'presets': {'1': {'lap': entry}}})
        )
        loaded = s.load_settings(path)
        self.assertTrue(loaded.sections['lap'].tint)
        self.assertTrue(loaded.presets[1]['lap'].tint)
        path.write_text(json.dumps({'backdrop': False, 'sections': {'lap': entry}}))
        self.assertFalse(s.load_settings(path).sections['lap'].tint)

    def test_a_section_s_own_choice_counts_over_all(self):
        path = self.path()
        entry = {'x': 1, 'y': 2, 'width': 30, 'height': 40, 'tint': False}
        path.write_text(json.dumps({'backdrop': True, 'sections': {'lap': entry}}))
        self.assertFalse(s.load_settings(path).sections['lap'].tint)


class WarningTimeTests(unittest.TestCase):
    def path(self):
        return Path(tempfile.mkdtemp()) / 'settings.json'

    def test_they_round_trip_and_have_their_old_values_by_default(self):
        path = self.path()
        self.assertEqual((s.Settings().blue_seconds, s.Settings().radar_seconds), (2.0, 0.5))
        s.save_settings(path, s.Settings(blue_seconds=3.0, radar_seconds=0.8))
        loaded = s.load_settings(path)
        self.assertEqual((loaded.blue_seconds, loaded.radar_seconds), (3.0, 0.8))

    def test_wrong_values_give_the_default_or_the_limit(self):
        path = self.path()
        path.write_text(json.dumps({'blue_seconds': 'soon', 'radar_seconds': True}))
        loaded = s.load_settings(path)
        self.assertEqual((loaded.blue_seconds, loaded.radar_seconds), (2.0, 0.5))
        path.write_text(json.dumps({'blue_seconds': 500, 'radar_seconds': 0}))
        loaded = s.load_settings(path)
        self.assertEqual((loaded.blue_seconds, loaded.radar_seconds), (s.BLUE_SECONDS[1], s.RADAR_SECONDS[0]))


class ReadsPerSecondTests(unittest.TestCase):
    def path(self):
        return Path(tempfile.mkdtemp()) / 'settings.json'

    def test_it_round_trips_and_is_10_by_default(self):
        path = self.path()
        self.assertEqual(s.Settings().reads_per_second, 10)  # since 2026-11-15, asked for by the user
        s.save_settings(path, s.Settings(reads_per_second=5))
        self.assertEqual(s.load_settings(path).reads_per_second, 5)

    def test_a_file_from_before_or_a_wrong_value_gives_the_default(self):
        path = self.path()
        for data in ({}, {'reads_per_second': 7}, {'reads_per_second': 'often'}, {'reads_per_second': [5]}):
            path.write_text(json.dumps(data))
            self.assertEqual(s.load_settings(path).reads_per_second, 10)


class TextCentredTests(unittest.TestCase):
    def test_it_round_trips_also_in_a_preset_and_is_off_by_default(self):
        path = Path(tempfile.mkdtemp()) / 'settings.json'
        place = s.SectionPlace(1, 2, 300, 40, text_centred=True)
        s.save_settings(path, s.Settings(sections={'lap': place}, presets={1: {'lap': place}}))
        loaded = s.load_settings(path)
        self.assertTrue(loaded.sections['lap'].text_centred)
        self.assertTrue(loaded.presets[1]['lap'].text_centred)
        self.assertFalse(s.SectionPlace(1, 2, 300, 40).text_centred)

    def test_a_file_from_before_has_it_off(self):
        path = Path(tempfile.mkdtemp()) / 'settings.json'
        path.write_text(json.dumps({'sections': {'lap': {'x': 1, 'y': 2, 'width': 30, 'height': 40}}}))
        self.assertFalse(s.load_settings(path).sections['lap'].text_centred)

    def test_only_true_counts(self):
        path = Path(tempfile.mkdtemp()) / 'settings.json'
        entry = {'x': 1, 'y': 2, 'width': 30, 'height': 40, 'text_centred': 'yes'}
        path.write_text(json.dumps({'sections': {'lap': entry}}))
        self.assertFalse(s.load_settings(path).sections['lap'].text_centred)


class PresetTests(unittest.TestCase):
    def test_the_kinds_of_event_stand_by_name_under_their_group(self):
        # Asked for by the user on 2026-12-24, for the Layouts page's list.
        for modes, own in ((s.RACING_MODES, 'race'), (s.ARENA_MODES, 'arena')):
            self.assertEqual(modes[0][0], own)
            labels = [label.casefold() for _mode, label in modes[1:]]
            self.assertEqual(labels, sorted(labels))

    PLACE = s.SectionPlace(10, 20, 300, 40, visible=False, group='B')

    def path(self):
        return Path(tempfile.mkdtemp()) / 's.json'

    def test_presets_round_trip_and_start_empty(self):
        path = self.path()
        kept = s.Settings(presets={2: {'lap': self.PLACE}})
        s.save_settings(path, kept)
        self.assertEqual(s.load_settings(path).presets, {2: {'lap': self.PLACE}})
        self.assertEqual(s.Settings().presets, {})

    def test_a_file_from_before_presets_has_none(self):
        path = self.path()
        path.write_text('{"sections": {}}')
        self.assertEqual(s.load_settings(path).presets, {})

    def test_broken_presets_are_left_out(self):
        path = self.path()
        good = {'x': 1, 'y': 2, 'width': 30, 'height': 40}
        path.write_text(
            json.dumps(
                {
                    'presets': {
                        '1': 'broken',
                        '2': {},
                        '3': {'lap': good},
                        'x': {'lap': good},
                        '0': {'lap': good},
                    }
                }
            )
        )
        self.assertEqual(list(s.load_settings(path).presets), [3])
        path.write_text('{"presets": []}')
        self.assertEqual(s.load_settings(path).presets, {})

    def test_one_tint_for_each_group_is_on_unless_turned_off(self):
        path = self.path()
        path.write_text('{}')
        with mock.patch.object(s.sys, 'platform', 'darwin'):
            self.assertTrue(s.load_settings(path).group_tint)
            self.assertTrue(s.Settings().group_tint)
        s.save_settings(path, s.Settings(group_tint=False))
        self.assertFalse(s.load_settings(path).group_tint)

    def test_on_windows_one_tint_for_each_group_is_off_until_turned_on(self):
        # A window behind each group there, off until the user has seen it over TSU (2026-11-16).
        path = self.path()
        path.write_text('{}')
        with mock.patch.object(s.sys, 'platform', 'win32'):
            self.assertFalse(s.load_settings(path).group_tint)
            self.assertFalse(s.Settings().group_tint)
            self.assertFalse(s.load_settings(path.with_name('missing.json')).group_tint)
            s.save_settings(path, s.Settings(group_tint=True))
            self.assertTrue(s.load_settings(path).group_tint)  # the player's choice is kept
        self.assertFalse(s.group_tint_default('win32'))
        self.assertTrue(s.group_tint_default('linux'))

    def test_the_move_mode_grid_is_on_unless_turned_off(self):
        # A switch since 2026-11-16 (asked for by the user).
        path = self.path()
        path.write_text('{}')
        self.assertTrue(s.load_settings(path).grid)
        s.save_settings(path, s.Settings(grid=False))
        self.assertFalse(s.load_settings(path).grid)

    def test_nearby_cars_short_list_is_on_unless_turned_off(self):
        path = self.path()
        path.write_text('{}')
        self.assertTrue(s.load_settings(path).nearby_short)
        s.save_settings(path, s.Settings(nearby_short=False))
        self.assertFalse(s.load_settings(path).nearby_short)
        self.assertFalse(s.load_settings(path).points_all)
        s.save_settings(path, s.Settings(points_all=True))
        self.assertTrue(s.load_settings(path).points_all)

    def test_as_many_presets_as_one_likes_since_2026_12_23(self):
        # Asked for by the user: more kinds of event than layouts (five from 2026-11-15, ten from 2026-12-22).
        path = self.path()
        kept = s.Settings(presets={n: {'lap': self.PLACE} for n in range(1, 41)}, preset_names={40: 'Rally'})
        s.save_settings(path, kept)
        loaded = s.load_settings(path)
        self.assertEqual((list(loaded.presets), loaded.preset_names), (list(range(1, 41)), {40: 'Rally'}))

    def test_the_keys_round_trip_and_one_of_before_gives_the_usual_ones(self):
        path = self.path()
        kept = s.Settings(presets={n: {'lap': self.PLACE} for n in (1, 4, 10, 11)}, preset_keys={7: 11, 0: 4})
        s.save_settings(path, kept)
        self.assertEqual(s.load_settings(path).preset_keys, {7: 11, 0: 4})
        data = json.loads(path.read_text())
        del data['preset_keys']  # a file from before 2026-12-23: 1 to 5 loaded their own number
        path.write_text(json.dumps(data))
        self.assertEqual(s.load_settings(path).preset_keys, {1: 1, 4: 4, 0: 10})
        data['preset_keys'] = {'1': 99, '2': True, '3': 4, '5': 4, 'x': 1}
        path.write_text(json.dumps(data))
        self.assertEqual(
            s.load_settings(path).preset_keys, {3: 4}
        )  # one key a layout, none for a missing one

    def test_a_key_moves_to_the_layout_it_is_given_to(self):
        keys = {1: 1, 2: 2, 3: 3}
        self.assertEqual(s.with_key(keys, 3, 1), {2: 2, 1: 3})
        self.assertEqual(s.with_key(keys, 2, None), {1: 1, 3: 3})
        self.assertEqual(s.free_key(keys), 4)
        self.assertEqual(s.free_key({key: 1 for key in range(1, 10)}), 0)
        self.assertIsNone(s.free_key(dict.fromkeys(range(10), 1)))

    def test_the_controller_buttons_step_round_the_reachable_layouts(self):
        # Asked for by the user on 2026-12-23: as TSU's shoulder buttons step through its reachable cameras.
        listed, reach = range(1, 10), (2, 5, 9)
        for current, step, found in (
            (2, 1, 5),
            (9, 1, 2),  # round
            (2, -1, 9),
            (9, -1, 5),
            (6, 1, 9),  # not reachable itself: the nearest that way
            (6, -1, 5),
            (None, 1, 2),
            (None, -1, 9),
        ):
            with self.subTest(current=current, step=step):
                self.assertEqual(s.next_reachable(listed, reach, current, step), found)
        self.assertIsNone(s.next_reachable(listed, (), 3, 1))
        self.assertIsNone(s.next_reachable(listed, (3,), 3, 1))  # the only one, in use: its changes stay
        self.assertEqual(s.next_reachable(listed, (3,), 1, -1), 3)
        # In the player's order, not the numbers'.
        self.assertEqual(s.next_reachable((9, 1, 5, 2), reach, 9, 1), 5)
        self.assertEqual(s.next_reachable((9, 1, 5, 2), reach, 1, -1), 9)

    def test_the_layouts_in_the_players_order(self):
        # Asked for by the user on 2026-12-24: the reachable layouts swapped around.
        self.assertEqual(s.in_order({1, 2, 3, 4}, ()), [1, 2, 3, 4])
        self.assertEqual(s.in_order({1, 2, 3, 4}, (3, 7, 1)), [3, 1, 2, 4])  # 7 deleted, 2 and 4 new
        self.assertEqual(s.moved_in_order({1, 2, 3}, (), 3, -1), (1, 3, 2))
        self.assertEqual(s.moved_in_order({1, 2, 3}, (1, 3, 2), 1, 1), (3, 1, 2))
        for number, step in ((1, -1), (3, 1), (8, 1)):  # at an end, or not there
            self.assertEqual(s.moved_in_order({1, 2, 3}, (1, 2, 3), number, step), (1, 2, 3))
        moved = s.moved_in_order({1, 3}, (1, 2, 3), 3, -1)  # over a deleted one, which Undo may bring back
        self.assertEqual((moved, s.in_order({1, 3}, moved)), ((3, 2, 1), [3, 1]))

    def test_the_layouts_order_round_trips(self):
        path = self.path()
        kept = s.Settings(presets={n: {'lap': self.PLACE} for n in (1, 2, 3)}, preset_order=(3, 7, 1, 2))
        s.save_settings(path, kept)
        self.assertEqual(s.load_settings(path).preset_order, (3, 1, 2))
        data = json.loads(path.read_text())
        for found, order in (([2, 2, True, 'x', [1], 0, 1], (2, 1)), ('x', ()), (None, ())):
            path.write_text(json.dumps({**data, 'preset_order': found}))
            self.assertEqual(s.load_settings(path).preset_order, order)

    def test_the_reachable_ones_and_their_buttons_round_trip(self):
        path = self.path()
        self.assertEqual((s.Settings().reachable, s.Settings().layout_next_button), ((), ''))
        kept = s.Settings(
            presets={n: {'lap': self.PLACE} for n in (1, 2, 3)},
            reachable=(1, 3, 7),  # 7: deleted, kept only for Undo
            layout_back_button='steam:L4',
            layout_next_button='xbox:RB',
        )
        s.save_settings(path, kept)
        loaded = s.load_settings(path)
        self.assertEqual(loaded.reachable, (1, 3))
        self.assertEqual((loaded.layout_back_button, loaded.layout_next_button), ('steam:L4', 'xbox:RB'))
        data = json.loads(path.read_text())
        path.write_text(json.dumps({**data, 'reachable': [2, 2, True, 'x', [1], 0], 'layout_next_button': 7}))
        loaded = s.load_settings(path)
        self.assertEqual((loaded.reachable, loaded.layout_next_button), ((2,), ''))

    def test_undo_brings_a_deleted_layouts_key_back_and_moves_no_other(self):
        then, now = {1: 1, 2: 2}, {1: 3}  # 2 deleted, then the key 1 given to 3
        self.assertEqual(s.keys_back(then, now, {1, 3}, {1, 2, 3}), {1: 3, 2: 2})
        self.assertEqual(s.keys_back(then, {2: 3}, {1, 3}, {1, 2, 3}), {2: 3})  # taken since: not back
        self.assertEqual(s.keys_back(then, {1: 1, 4: 4}, {1, 4}, {1}), {1: 1})  # a new layout undone

    def test_a_kind_without_its_own_layout_takes_its_groups(self):
        """The user's choice of the samples (2026-12-23): Watching follows the group's Watching one, else driving."""
        chosen = {'race': 1, 'race/watch': 2, 'hotlapping': 3, 'arena': 4, 'soccer': 5, 'ctf/watch': 6}
        for mode, key in (
            ('race', 'race'),
            ('rally', 'race'),
            ('specialevent/watch', 'race/watch'),
            ('hotlapping', 'hotlapping'),
            ('hotlapping/watch', 'race/watch'),
            ('sumo', 'arena'),
            ('sumo/watch', 'arena'),
            ('soccer/watch', 'soccer'),
            ('ctf/watch', 'ctf/watch'),
            ('ctf', 'arena'),
        ):
            with self.subTest(mode=mode):
                self.assertEqual(s.auto_preset_key(mode, chosen), key)
        self.assertIsNone(s.auto_preset_key('sumo/watch', {'race': 1}))

    def test_a_layout_named_after_an_event_loads_for_it(self):
        # The user, 2026-12-24: their Soccer layout was there, but Soccer loaded another.
        names = {
            1: 'Recording',
            4: 'Race',
            5: 'Team Race',
            7: 'Team Deathmatch',
            8: 'CTF',
            9: 'TAG',
            11: 'KOTH',
        }
        names |= {12: 'Soccer', 13: 'Soccer TV', 14: 'King of the hill', 15: 'Arena', 16: 'My soccer'}
        found = s.named_choices(names)
        self.assertEqual(
            found,
            {
                'teamrace': 5,
                'teamdeathmatch': 7,
                'ctf': 8,
                'tag': 9,
                'hill': 11,
                'soccer': 12,
                'soccer/watch': 13,
            },
        )
        self.assertEqual(s.named_choices(names, {'soccer': 3, 'arena': 5})['soccer'], 3)  # chosen: it wins
        del names[13]
        self.assertEqual(s.auto_preset_key('soccer/watch', s.named_choices(names, {'arena': 5})), 'soccer')

    def test_always_load_here_is_what_the_event_then_loads(self):
        for mode, chosen in (
            ('soccer/watch', {'soccer/watch': 1}),
            ('soccer/watch', {}),
            ('soccer/watch', {'arena/watch': 2}),
            ('soccer', {'soccer': 1, 'soccer/watch': 2}),
            ('race', {'race': 4}),
            ('sumo', {'arena': 5}),
        ):
            with self.subTest(mode=mode, chosen=chosen):
                now = {**chosen, s.set_layout_key(mode, chosen): 9}
                self.assertEqual(now[s.auto_preset_key(mode, now)], 9)

    def test_saving_a_layout_of_its_own_for_the_event_one_is_in(self):
        for mode, chosen, key in (
            ('ctf', {'arena': 4}, 'ctf'),
            ('ctf/watch', {'arena': 4}, 'ctf'),  # CTF loads CTF, driven and watched
            ('ctf/watch', {'ctf': 6}, 'ctf/watch'),  # the driving one stays
            ('rally/watch', {'race/watch': 2}, 'rally/watch'),  # else the group's Watching one would win
            ('arena/watch', {}, 'arena'),
        ):
            with self.subTest(mode=mode, chosen=chosen):
                self.assertEqual(s.own_layout_key(mode, chosen), key)
                self.assertEqual(
                    s.auto_preset_key(mode, {**chosen, key: 9}), key
                )  # it loads there from now on
        self.assertEqual(s.own_layout_name('ctf', {}), 'Capture the flag')
        self.assertEqual(s.own_layout_name('ctf', {1: 'capture the flag'}), 'Capture the flag 2')
        for mode, _label in s.EVENT_MODES:
            name = s.own_layout_name(mode + s.WATCHING, {})
            self.assertEqual(s.preset_name(name), name)  # never too long

    def test_names_and_presets_by_mode_round_trip_and_start_empty(self):
        path = self.path()
        kept = s.Settings(
            presets={n: {'lap': self.PLACE} for n in (1, 4, 7, 10)},
            preset_names={1: 'Race', 4: 'Recordings'},
            auto_presets={'race/watch': 4, 'race': 1, 'ctf': 7, 'ctf/watch': 10},
        )
        s.save_settings(path, kept)
        loaded = s.load_settings(path)
        self.assertEqual(loaded.preset_names, {1: 'Race', 4: 'Recordings'})
        self.assertEqual(loaded.auto_presets, {'race/watch': 4, 'race': 1, 'ctf': 7, 'ctf/watch': 10})
        self.assertEqual((s.Settings().preset_names, s.Settings().auto_presets), ({}, {}))

    def test_a_file_from_before_names_has_none_and_loads_nothing_by_itself(self):
        path = self.path()
        path.write_text('{"presets": {"1": {"lap": {"x": 1, "y": 2, "width": 30, "height": 40}}}}')
        loaded = s.load_settings(path)
        self.assertEqual((loaded.preset_names, loaded.auto_presets), ({}, {}))

    def test_broken_names_and_choices_are_left_out(self):
        path = self.path()
        good = {'x': 1, 'y': 2, 'width': 30, 'height': 40}
        path.write_text(
            json.dumps(
                {
                    'presets': {str(n): {'lap': good} for n in (1, 2, 3, 5)},
                    'preset_names': {
                        '1': 7,
                        '2': '   ',
                        '3': '  Quali  \n run ',
                        '11': 'Eleven',
                        '5': 'x' * 40,
                    },
                    'auto_presets': {
                        'race': 11,
                        'special': True,
                        'recording': '2',
                        'bowling': 1,
                        'hotlapping': 3,
                        'sumo/watch': 0,
                    },
                }
            )
        )
        loaded = s.load_settings(path)
        self.assertEqual(loaded.preset_names, {3: 'Quali run', 5: 'x' * s.PRESET_NAME_MOST})
        self.assertEqual(loaded.auto_presets, {'hotlapping': 3})
        path.write_text('{"preset_names": [], "auto_presets": "race"}')
        loaded = s.load_settings(path)
        self.assertEqual((loaded.preset_names, loaded.auto_presets), ({}, {}))

    def test_the_choices_of_before_2026_12_22_carry_over(self):
        """A recording's choice (else spectating's) becomes the race's watching one; Special event's (any arena then)
        All arena events'; new choices in the file win."""
        path = self.path()
        good = {'x': 1, 'y': 2, 'width': 30, 'height': 40}
        presets = {str(n): {'lap': good} for n in range(1, 11)}
        path.write_text(
            json.dumps(
                {
                    'presets': presets,
                    'auto_presets': {'recording': 1, 'spectating': 5, 'special': 3, 'race': 2},
                }
            )
        )
        loaded = s.load_settings(path).auto_presets
        self.assertEqual(loaded['race/watch'], 1)
        self.assertEqual(loaded['race'], 2)
        self.assertEqual(loaded, {'race': 2, 'race/watch': 1, 'arena': 3})
        path.write_text(
            json.dumps({'presets': presets, 'auto_presets': {'spectating': 5, 'special': 3, 'ctf': 8}})
        )
        self.assertEqual(s.load_settings(path).auto_presets, {'race/watch': 5, 'arena': 3, 'ctf': 8})

    def test_a_days_choices_for_every_arena_mode_become_the_groups(self):
        """2026-12-22 wrote the old Special event choice on each arena mode: those now follow All arena events, with the
        same layout; a file written since keeps what the player chose."""
        path = self.path()
        good = {'x': 1, 'y': 2, 'width': 30, 'height': 40}
        data = {
            'presets': {str(n): {'lap': good} for n in range(1, 11)},
            'auto_presets': {**dict.fromkeys(dict(s.ARENA_MODES), 5), 'ctf': 8, 'race': 5},
        }
        path.write_text(json.dumps(data))
        self.assertEqual(s.load_settings(path).auto_presets, {'race': 5, 'arena': 5, 'ctf': 8})
        path.write_text(json.dumps({**data, 'preset_keys': {}}))
        self.assertEqual(s.load_settings(path).auto_presets['sumo'], 5)

    def test_a_deleted_preset_goes_whole_its_name_and_load_by_itself_choices_too(self):
        # Asked for by the user on 2026-12-11: the name stayed in its box, Load by itself kept choosing it.
        kept = s.Settings(
            presets={2: {'lap': self.PLACE}, 3: {'lap': self.PLACE}},
            preset_names={2: 'Race', 3: 'Replay'},
            preset_fonts={2: 'Rajdhani', 3: 'Orbitron'},
            preset_styles={2: 'broadcast', 3: 'classic'},
            preset_colours={2: {'broadcast': ('#ff0000', '')}, 3: {}},
            auto_presets={'race': 2, 'practice': 2, 'recording': 3},
            preset_keys={2: 2, 0: 3},
            preset_cameras={2: '0', 3: '3'},
        )
        gone = s.without_preset(kept, 2)
        self.assertEqual(gone.presets, {3: {'lap': self.PLACE}})
        self.assertEqual(gone.preset_names, {3: 'Replay'})
        self.assertEqual(gone.preset_fonts, {3: 'Orbitron'})
        self.assertEqual(gone.preset_styles, {3: 'classic'})
        self.assertEqual(gone.preset_colours, {3: {}})
        self.assertEqual(gone.preset_cameras, {3: '3'})
        self.assertEqual(gone.auto_presets, {'recording': 3})  # race and practice: off
        self.assertEqual(gone.preset_keys, {0: 3})
        self.assertIsNone(s.start_preset(gone))  # nothing loads at start for a race either
        self.assertEqual(kept.preset_names[2], 'Race')  # the settings given stay as they were (for Undo)
        self.assertEqual(s.without_preset(kept, 5), kept)  # an empty preset: nothing to delete

    def test_a_preset_is_named_by_its_name(self):
        self.assertEqual(s.preset_label(3, {3: 'Race'}), 'Race')
        self.assertEqual(s.preset_label(2, {3: 'Race'}), 'Layout 2')
        self.assertEqual(s.preset_name('  Hot   laps '), 'Hot laps')
        self.assertEqual(s.preset_name(None), '')

    def test_a_preset_keeps_what_shows_and_the_group(self):
        places = s.preset_places({'lap': self.PLACE}, ['lap'], [(0, 0, 1920, 1080)])
        self.assertEqual(places['lap'], self.PLACE)

    def test_a_section_the_preset_does_not_have_stays_out_of_it(self):
        preset = {'lap': self.PLACE, 'clock': self.PLACE}
        self.assertEqual(list(s.preset_places(preset, ['lap', 'speed'], [])), ['lap'])

    def test_a_section_off_every_screen_comes_back_at_its_size(self):
        off = s.SectionPlace(5000, 20, 300, 40)
        place = s.preset_places({'lap': off}, ['lap'], [(0, 0, 1920, 1080)])['lap']
        self.assertEqual((place.x, place.y), s.DEFAULT_PLACEMENT[:2])
        self.assertEqual((place.width, place.height), (300, 40))


class CurrentPresetTests(unittest.TestCase):
    """Which preset the layout is in now, as move mode's panel shows it (asked for 2026-11-19)."""

    SCREENS = ((0, 0, 1920, 1080),)

    def layout(self, x=100, visible=True):
        return {'lap': s.SectionPlace(x, 50, 200, 40, visible), 'fuel': s.SectionPlace(400, 50, 200, 40)}

    def test_the_preset_the_sections_are_in(self):
        presets = {1: self.layout(x=10), 3: self.layout()}
        self.assertEqual(s.current_preset(self.layout(), presets, self.SCREENS), (3, False))

    def test_a_pixel_or_two_off_still_counts(self):
        presets = {3: self.layout()}
        self.assertEqual(s.current_preset(self.layout(x=102), presets, self.SCREENS), (3, False))
        self.assertIsNone(s.current_preset(self.layout(x=103), presets, self.SCREENS))

    def test_an_option_changed_is_another_layout(self):
        presets = {3: self.layout()}
        self.assertIsNone(s.current_preset(self.layout(visible=False), presets, self.SCREENS))

    def test_the_last_loaded_first_where_two_are_the_same(self):
        presets = {2: self.layout(), 4: self.layout()}
        self.assertEqual(s.current_preset(self.layout(), presets, self.SCREENS), (2, False))
        self.assertEqual(s.current_preset(self.layout(), presets, self.SCREENS, last=4), (4, False))

    def test_moved_on_from_the_last_it_is_changed(self):
        presets = {3: self.layout()}
        self.assertEqual(s.current_preset(self.layout(x=500), presets, self.SCREENS, last=3), (3, True))

    def test_a_last_one_deleted_is_none(self):
        self.assertIsNone(s.current_preset(self.layout(), {}, self.SCREENS, last=3))

    def test_a_preset_off_the_screen_counts_where_loading_puts_it(self):
        off = {'lap': s.SectionPlace(5000, 50, 200, 40), 'fuel': s.SectionPlace(400, 50, 200, 40)}
        fitted = s.preset_places(off, off, self.SCREENS)
        self.assertEqual(s.current_preset(fitted, {1: off}, self.SCREENS), (1, False))

    def test_a_section_the_preset_lacks_is_left_alone(self):
        presets = {3: {'lap': self.layout()['lap']}}
        self.assertEqual(s.current_preset(self.layout(), presets, self.SCREENS), (3, False))

    def test_how_the_panel_names_it(self):
        self.assertEqual(s.preset_shown(None, {}), 'Layout: none')
        self.assertEqual(s.preset_shown((3, False), {3: 'Race'}), 'Layout: Race')
        self.assertEqual(s.preset_shown((2, True), {}), 'Layout: Layout 2 (changed)')


class PanelSizeTests(unittest.TestCase):
    # Asked for by the user on 2026-12-09: the window's size dragged by hand kept for the next start.
    def test_it_round_trips_and_starts_unset(self):
        path = Path(tempfile.mkdtemp()) / 's.json'
        s.save_settings(path, s.Settings(panel_size=(900, 540)))
        self.assertEqual(s.load_settings(path).panel_size, (900, 540))
        self.assertIsNone(s.Settings().panel_size)
        s.save_settings(path, s.Settings())
        self.assertIsNone(s.load_settings(path).panel_size)

    def test_a_broken_size_is_left_out(self):
        path = Path(tempfile.mkdtemp()) / 's.json'
        for broken in ([900], [900, 'tall'], [0, 500], [900, True], 'big', [900, 99999]):
            with self.subTest(broken=broken):
                path.write_text(json.dumps({'panel_size': broken}))
                self.assertIsNone(s.load_settings(path).panel_size)


class PanelPlaceTests(unittest.TestCase):
    def test_it_round_trips_and_starts_unset(self):
        path = Path(tempfile.mkdtemp()) / 's.json'
        s.save_settings(path, s.Settings(panel_place=(-1500, 40)))  # a screen left of the main one
        self.assertEqual(s.load_settings(path).panel_place, (-1500, 40))
        self.assertIsNone(s.Settings().panel_place)
        for broken in ([10], [10, 'top'], [10, None], 'there', [10, 99999]):
            with self.subTest(broken=broken):
                path.write_text(json.dumps({'panel_place': broken}))
                self.assertIsNone(s.load_settings(path).panel_place)


class StyleLayoutTests(unittest.TestCase):
    # Asked for by the user on 2026-12-09: each HUD style keeps its own layout.
    BROADCAST: ClassVar[dict] = {
        'lap': s.SectionPlace(10, 20, 300, 60),
        'clock': s.SectionPlace(5, 5, 80, 30),
    }
    CLASSIC: ClassVar[dict] = {'lap': s.SectionPlace(40, 50, 200, 30, visible=False)}

    def test_they_round_trip_and_start_empty(self):
        path = Path(tempfile.mkdtemp()) / 's.json'
        s.save_settings(path, s.Settings(style_layouts={'broadcast': self.BROADCAST}))
        self.assertEqual(s.load_settings(path).style_layouts, {'broadcast': self.BROADCAST})
        self.assertEqual(s.Settings().style_layouts, {})

    def test_an_unknown_style_or_a_broken_layout_is_left_out(self):
        path = Path(tempfile.mkdtemp()) / 's.json'
        good = {'x': 1, 'y': 2, 'width': 30, 'height': 40}
        path.write_text(
            json.dumps(
                {'style_layouts': {'neon': {'lap': good}, 'cockpit': 'broken', 'minimal': {'lap': good}}}
            )
        )
        self.assertEqual(
            s.load_settings(path).style_layouts, {'minimal': {'lap': s.SectionPlace(1, 2, 30, 40)}}
        )

    def test_a_switch_keeps_the_layout_left_and_brings_back_the_one_chosen(self):
        layouts, kept = s.style_switch({'classic': self.CLASSIC}, 'broadcast', self.BROADCAST, 'classic')
        self.assertEqual(layouts, {'classic': self.CLASSIC, 'broadcast': self.BROADCAST})
        self.assertEqual(kept, self.CLASSIC)

    def test_a_style_without_a_layout_has_none_to_bring_back(self):
        layouts, kept = s.style_switch({}, 'broadcast', self.BROADCAST, 'cockpit')
        self.assertEqual(layouts, {'broadcast': self.BROADCAST})
        self.assertIsNone(kept)
        self.assertIsNone(s.style_switch(layouts, 'broadcast', self.BROADCAST, 'broadcast')[1])  # no switch

    # Reported by the user on 2026-12-26: Turbo chosen in a race brought back their Soccer layout, in Turbo too.
    SOCCER: ClassVar[dict] = {
        'soccer': s.SectionPlace(1, 2, 30, 40),
        'lap': s.SectionPlace(1, 2, 30, 40, visible=False),
        'localtime': s.SectionPlace(5, 5, 80, 30),
    }

    def test_a_style_keeps_its_arena_layout_apart_from_its_racing_one(self):
        # The Soccer layout is left as the Race one loads: Turbo's, but for arena events.
        layouts, _none = s.style_switch({}, 'turbo', self.SOCCER, 'turbo', 'arena')
        layouts, kept = s.style_switch(layouts, 'cockpit', self.CLASSIC, 'turbo', 'race')
        self.assertIsNone(kept)
        layouts, kept = s.style_switch(layouts, 'turbo', self.BROADCAST, 'cockpit', 'race')
        self.assertEqual(kept, self.CLASSIC)
        self.assertEqual(s.style_switch(layouts, 'cockpit', self.CLASSIC, 'turbo', 'race')[1], self.BROADCAST)
        self.assertEqual(s.style_switch(layouts, 'cockpit', self.CLASSIC, 'turbo', 'arena')[1], self.SOCCER)
        path = Path(tempfile.mkdtemp()) / 's.json'
        s.save_settings(path, s.Settings(style_layouts=layouts))
        self.assertEqual(s.load_settings(path).style_layouts, layouts)

    def test_an_arena_layout_kept_as_a_styles_only_one_becomes_its_arena_one(self):
        path = Path(tempfile.mkdtemp()) / 's.json'
        s.save_settings(path, s.Settings(style_layouts={'turbo': self.SOCCER, 'broadcast': self.BROADCAST}))
        self.assertEqual(
            s.load_settings(path).style_layouts, {'turbo/arena': self.SOCCER, 'broadcast': self.BROADCAST}
        )

    def test_a_layout_is_for_the_events_it_loads_for(self):
        choices = {
            'race': 4,
            'hotlapping/watch': 4,
            'arena': 5,
            'teamrace': 5,
            'soccer': 12,
            'sumo/watch': 10,
        }
        for number, mode, group in (
            (4, None, 'race'),
            (4, 'soccer', 'race'),  # loaded by hand there
            (12, 'race', 'arena'),
            (10, None, 'arena'),
            (5, None, 'race'),  # for both: the event one is in tells
            (5, 'ctf/watch', 'arena'),
            (1, 'soccer', 'arena'),  # for none
            (1, 'rally', 'race'),
            (None, None, 'race'),
        ):
            with self.subTest(number=number, mode=mode):
                self.assertEqual(s.layout_group(number, choices, mode), group)


class StartPresetTests(unittest.TestCase):
    """The Race preset is the layout TurboHUD starts with (asked for by the user on 2026-11-19)."""

    def settings(self, auto, saved):
        place = {'lap': s.SectionPlace(1, 2, 30, 40)}
        return s.Settings(auto_presets=auto, presets={number: place for number in saved})

    def test_the_preset_chosen_for_a_race(self):
        self.assertEqual(s.start_preset(self.settings({'race': 4, 'recording': 1}, (1, 4))), 4)

    def test_none_without_one_chosen_for_a_race(self):
        self.assertIsNone(s.start_preset(self.settings({'recording': 1}, (1, 4))))

    def test_none_where_it_is_not_saved(self):
        self.assertIsNone(s.start_preset(self.settings({'race': 4}, (1,))))


class StandingsColumnsTests(unittest.TestCase):
    """The Standings' columns kept with its place, so each preset has its own (2026-11-20)."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'settings.json'

    def test_a_preset_keeps_its_columns(self):
        standings = s.SectionPlace(10, 20, 400, 300, columns=('flag', 'gap'))
        none_off = s.SectionPlace(10, 20, 400, 300, columns=())
        settings = s.Settings(
            sections={'laptimes': standings},
            presets={1: {'laptimes': standings}, 2: {'laptimes': none_off}},
        )
        s.save_settings(self.path, settings)
        loaded = s.load_settings(self.path)
        self.assertEqual(loaded.presets[1]['laptimes'].columns, ('flag', 'gap'))
        self.assertEqual(loaded.presets[2]['laptimes'].columns, ())  # every column off
        self.assertEqual(loaded.sections['laptimes'].columns, ('flag', 'gap'))

    def test_an_older_preset_has_none_and_unknown_columns_are_left_out(self):
        self.path.write_text(
            json.dumps(
                {
                    'presets': {
                        '1': {'laptimes': {'x': 1, 'y': 2, 'width': 300, 'height': 200}},
                        '2': {
                            'laptimes': {
                                'x': 1,
                                'y': 2,
                                'width': 300,
                                'height': 200,
                                'columns': ['gap', 'x', 'flag'],
                            }
                        },
                    }
                }
            )
        )
        loaded = s.load_settings(self.path)
        self.assertIsNone(loaded.presets[1]['laptimes'].columns)
        self.assertEqual(loaded.presets[2]['laptimes'].columns, ('flag', 'gap'))  # in LAP_COLUMNS' order

    def test_the_preset_in_use_counts_its_columns(self):
        screens = ((0, 0, 1920, 1080),)
        now = {'laptimes': s.SectionPlace(10, 20, 400, 300, columns=('flag', 'gap'))}
        same = {'laptimes': s.SectionPlace(10, 20, 400, 300, columns=('flag', 'gap'))}
        other = {'laptimes': s.SectionPlace(10, 20, 400, 300, columns=('flag',))}
        older = {'laptimes': s.SectionPlace(10, 20, 400, 300)}
        self.assertEqual(s.current_preset(now, {1: same}, screens), (1, False))
        self.assertIsNone(s.current_preset(now, {1: other}, screens))
        self.assertIsNone(s.current_preset(now, {1: older}, screens))  # kept without columns: the usual ones
        every = {'laptimes': s.SectionPlace(10, 20, 400, 300, columns=s.LAP_COLUMNS_AT_FIRST)}
        self.assertEqual(s.current_preset(every, {1: older}, screens), (1, False))

    def test_each_preset_keeps_its_vehicle_status_parts(self):
        # Asked for by the user on 2026-12-10: Fuel and Fuel to finish taken off in the Race preset went from the
        # Spectating one too, as the parts were one setting for all.
        race = s.SectionPlace(10, 20, 300, 80, parts=('health', 'tires'))
        spectating = s.SectionPlace(10, 20, 300, 80, parts=s.STATUS_PARTS)
        settings = s.Settings(
            sections={'carstatus': race},
            presets={1: {'carstatus': race}, 2: {'carstatus': spectating}},
        )
        s.save_settings(self.path, settings)
        loaded = s.load_settings(self.path)
        self.assertEqual(loaded.presets[1]['carstatus'].parts, ('health', 'tires'))
        self.assertEqual(loaded.presets[2]['carstatus'].parts, s.STATUS_PARTS)
        self.assertEqual(loaded.sections['carstatus'].parts, ('health', 'tires'))

    def test_vehicle_status_parts_from_the_file(self):
        entry = {'x': 1, 'y': 2, 'width': 300, 'height': 80}
        self.path.write_text(
            json.dumps(
                {
                    'presets': {
                        '1': {'carstatus': entry},
                        '2': {'carstatus': {**entry, 'parts': ['fuel', 'x', 'health']}},
                        '3': {'carstatus': {**entry, 'parts': ['x']}},
                    }
                }
            )
        )
        loaded = s.load_settings(self.path)
        self.assertIsNone(loaded.presets[1]['carstatus'].parts)  # an older preset
        self.assertEqual(loaded.presets[2]['carstatus'].parts, ('health', 'fuel'))  # in STATUS_PARTS' order
        self.assertIsNone(loaded.presets[3]['carstatus'].parts)  # none known: as an older one

    def test_a_preset_kept_without_parts_loads_every_part(self):
        screens = ((0, 0, 1920, 1080),)
        older = {'carstatus': s.SectionPlace(10, 20, 300, 80), 'lap': s.SectionPlace(10, 400, 300, 40)}
        places = s.preset_places(older, older, screens)
        self.assertEqual(places['carstatus'].parts, s.STATUS_PARTS)  # not those another preset left
        self.assertIsNone(places['lap'].parts)
        kept = {'carstatus': s.SectionPlace(10, 20, 300, 80, parts=('tires',))}
        self.assertEqual(s.preset_places(kept, kept, screens)['carstatus'].parts, ('tires',))

    def test_the_preset_in_use_counts_its_parts(self):
        screens = ((0, 0, 1920, 1080),)
        now = {'carstatus': s.SectionPlace(10, 20, 300, 80, parts=('health', 'tires'))}
        other = {'carstatus': s.SectionPlace(10, 20, 300, 80, parts=s.STATUS_PARTS)}
        older = {'carstatus': s.SectionPlace(10, 20, 300, 80)}
        self.assertEqual(s.current_preset(now, {1: now}, screens), (1, False))
        self.assertIsNone(s.current_preset(now, {1: other}, screens))
        self.assertIsNone(s.current_preset(now, {1: older}, screens))  # kept without parts: every part
        self.assertEqual(s.current_preset(other, {1: older}, screens), (1, False))

    def test_a_preset_kept_without_columns_loads_every_column(self):
        older = {'laptimes': s.SectionPlace(10, 20, 400, 300), 'lap': s.SectionPlace(10, 400, 300, 40)}
        places = s.preset_places(older, older, ((0, 0, 1920, 1080),))
        self.assertEqual(places['laptimes'].columns, s.LAP_COLUMNS_AT_FIRST)  # all but Fuel
        self.assertIsNone(places['lap'].columns)  # only the Standings has columns
        kept = {'laptimes': s.SectionPlace(10, 20, 400, 300, columns=('flag',))}
        self.assertEqual(s.preset_places(kept, kept, ((0, 0, 1920, 1080),))['laptimes'].columns, ('flag',))


STANDINGS_PLACE = {
    'x': 1,
    'y': 2,
    'width': 300,
    'height': 200,
    'group': 'A',
    'columns': ['gap'],
    'style': 'cockpit',
}


class ArenaStandingsTests(unittest.TestCase):
    """The Arena standings, set up apart from the Standings (asked for by the user on 2026-12-23)."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'settings.json'

    def load(self, data):
        self.path.write_text(json.dumps(data))
        return s.load_settings(self.path)

    def test_an_option_of_one_never_changes_the_other(self):
        start = s.Settings()
        changes = {
            'classes': False,
            'clan_tags': False,
            'team_tags': False,
            'tyre_wear': True,
            'standings_arrows': False,
            'leader_row': False,
            'best_gap': True,
            'driver_codes': True,
            'lap_columns': ('tyre',),
            'narrow_columns': ('flag',),
            'standings_narrow': True,
        }
        self.assertEqual(set(changes), {field.name for field in dataclasses.fields(s.StandingsOptions)})
        for key, value in changes.items():
            for name, other in (s.STANDINGS, s.STANDINGS[::-1]):
                if name == 'arenatimes' and key in ('leader_row', 'best_gap'):
                    continue  # never there (LAPS_ONLY)
                with self.subTest(option=key, of=name):
                    self.assertNotEqual(getattr(s.standings_options(start, name), key), value)
                    changed = s.with_standings_options(start, name, **{key: value})
                    s.save_settings(self.path, changed)
                    kept = s.load_settings(self.path)
                    self.assertEqual(getattr(s.standings_options(kept, name), key), value)
                    self.assertEqual(s.standings_options(kept, other), s.standings_options(start, other))

    def test_a_file_from_before_them_starts_them_as_the_standings(self):
        layout = {'laptimes': STANDINGS_PLACE}
        kept = self.load(
            {
                'sections': layout,
                'presets': {'1': layout},
                'style_layouts': {'cockpit': layout},
                'tyre_wear': True,
                'leader_row': False,
                'lap_columns': ['gap', 'best'],
                'standings_narrow': True,
                'colour_blind_sections': ['laptimes'],
            }
        )
        self.assertEqual(kept.arena_standings, s.standings_options(kept, 'laptimes'))
        arena = s.standings_options(kept, 'arenatimes')  # an arena event has no laps
        self.assertFalse(arena.leader_row)
        self.assertFalse({'lap', 'gap'} & {*arena.lap_columns, *arena.narrow_columns})
        self.assertTrue(kept.arena_standings.tyre_wear)
        for places in (kept.sections, kept.presets[1], kept.style_layouts['cockpit']):
            # In no group: moving the Standings' group would move them too.
            race = places['laptimes']
            columns = race.columns and s.arena_columns(race.columns)
            self.assertEqual(places['arenatimes'], dataclasses.replace(race, group='', columns=columns))
        self.assertEqual(set(kept.colour_blind_sections), {'laptimes', 'arenatimes'})

    def test_later_each_keeps_its_own(self):
        kept = self.load(
            {
                'sections': {
                    'laptimes': STANDINGS_PLACE,
                    'arenatimes': {**STANDINGS_PLACE, 'x': 900, 'columns': ['best']},
                },
                'tyre_wear': True,
                'arena_standings': {'classes': False},
                'colour_blind_sections': ['laptimes'],
            }
        )
        self.assertEqual((kept.sections['laptimes'].x, kept.sections['arenatimes'].x), (1, 900))
        self.assertEqual(kept.sections['arenatimes'].columns, ('event',))  # in the Best lap's place
        self.assertEqual((kept.tyre_wear, kept.arena_standings.tyre_wear), (True, False))
        self.assertEqual((kept.classes, kept.arena_standings.classes), (True, False))
        self.assertEqual(tuple(kept.colour_blind_sections), ('laptimes',))
        self.assertEqual(self.load({'arena_standings': 'x'}).arena_standings, s.StandingsOptions())


class RoomTests(unittest.TestCase):
    """SectionPlace.extra_height: height added by hand over a box's rows (reported by the user on 2026-12-09: a preset
    brought back the rows' height of Nearby cars and Vehicle status, not theirs)."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))

    def test_the_room_is_kept_in_the_settings_and_in_each_preset(self):
        path = self.folder / 'settings.json'
        nearby = s.SectionPlace(0, 0, 500, 195, extra_height=32)
        status = s.SectionPlace(0, 300, 450, 203)  # none added
        s.save_settings(
            path,
            s.Settings(sections={'players': nearby, 'carstatus': status}, presets={1: {'players': nearby}}),
        )
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data['sections']['players']['extra_height'], 32)
        self.assertNotIn('extra_height', data['sections']['carstatus'])  # 0 is not written
        loaded = s.load_settings(path)
        self.assertEqual(loaded.sections['players'].extra_height, 32)
        self.assertEqual(loaded.sections['carstatus'].extra_height, 0)
        self.assertEqual(loaded.presets[1]['players'].extra_height, 32)

    def test_the_width_added_is_kept_too(self):
        from turbohud.core import presets

        path = self.folder / 'settings.json'
        wide = s.SectionPlace(0, 0, 500, 195, extra_width=60)
        s.save_settings(path, s.Settings(sections={'players': wide}, presets={1: {'players': wide}}))
        loaded = s.load_settings(path)
        self.assertEqual(loaded.sections['players'].extra_width, 60)
        self.assertEqual(loaded.presets[1]['players'].extra_width, 60)
        layout = self.folder / 'layout.json'
        presets.save_file(layout, {'players': wide}, (1920, 1080), 16)
        self.assertEqual(presets.load_file(layout)[1]['players'].extra_width, 60)
        s.save_settings(path, s.Settings(sections={'players': s.SectionPlace(0, 0, 500, 195)}))
        self.assertNotIn('extra_width', json.loads(path.read_text(encoding='utf-8'))['sections']['players'])

    def test_a_layout_file_keeps_the_extra_height(self):
        from turbohud.core import presets

        path = self.folder / 'layout.json'
        presets.save_file(
            path, {'players': s.SectionPlace(0, 0, 500, 195, extra_height=32)}, (1920, 1080), 16
        )
        _size, read = presets.load_file(path)
        self.assertEqual(read['players'].extra_height, 32)

    def test_the_size_set_by_hand_is_kept_in_settings_presets_and_layout_files(self):
        # Asked for by the user on 2026-12-10: a height or width set by hand kept as it is.
        from turbohud.core import presets

        path = self.folder / 'settings.json'
        status = s.SectionPlace(0, 0, 520, 229, set_height=229, set_width=520)
        s.save_settings(path, s.Settings(sections={'carstatus': status}, presets={1: {'carstatus': status}}))
        loaded = s.load_settings(path)
        self.assertEqual(
            (loaded.sections['carstatus'].set_width, loaded.sections['carstatus'].set_height), (520, 229)
        )
        self.assertEqual(loaded.presets[1]['carstatus'].set_height, 229)
        layout = self.folder / 'layout.json'
        presets.save_file(layout, {'carstatus': status}, (1920, 1080), 16)
        self.assertEqual(presets.load_file(layout)[1]['carstatus'].set_height, 229)
        s.save_settings(path, s.Settings(sections={'carstatus': s.SectionPlace(0, 0, 520, 229)}))
        data = json.loads(path.read_text(encoding='utf-8'))['sections']['carstatus']
        self.assertNotIn('set_height', data)  # none is not written
        self.assertNotIn('set_width', data)

    def test_a_layout_for_another_screen_scales_the_size_set_by_hand(self):
        from turbohud.core import presets

        places = {
            'radar': s.SectionPlace(100, 100, 200, 200, set_width=200, set_height=200),
            'compass': s.SectionPlace(400, 100, 200, 200),
        }
        fitted = presets.fit_layout(places, (1920, 1080), (3840, 2160), {}, lambda t, z: 0, lambda t, z: None)
        self.assertEqual((fitted['radar'].set_width, fitted['radar'].set_height), (400, 400))
        self.assertEqual((fitted['compass'].set_width, fitted['compass'].set_height), (0, 0))

    def test_a_broken_room_is_none(self):

        path = self.folder / 'settings.json'
        s.save_settings(path, s.Settings(sections={'players': s.SectionPlace(0, 0, 500, 195)}))
        data = json.loads(path.read_text(encoding='utf-8'))
        for value, kept in (('32', 0), (True, 0), (-5, 0), (10**6, s.EXTRA_HEIGHT_MOST), (12, 12)):
            data['sections']['players']['extra_height'] = value
            path.write_text(json.dumps(data), encoding='utf-8')
            self.assertEqual(s.load_settings(path).sections['players'].extra_height, kept, value)


class CarStatusPartsTests(unittest.TestCase):
    """What Vehicle status shows (asked for by the user on 2026-12-09)."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))

    def test_every_part_at_first_and_the_choice_kept(self):
        path = self.folder / 'settings.json'
        self.assertEqual(s.Settings().car_status_parts, s.STATUS_PARTS)
        s.save_settings(path, s.Settings(car_status_parts=('fuel', 'health')))
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data['car_status_parts'], ['fuel', 'health'])
        self.assertEqual(
            s.load_settings(path).car_status_parts, ('health', 'fuel')
        )  # in Vehicle status's order

    def test_an_unknown_or_empty_list_is_every_part(self):
        path = self.folder / 'settings.json'
        for value in ([], ['wings'], 'fuel', None):
            path.write_text(json.dumps({'car_status_parts': value}), encoding='utf-8')
            self.assertEqual(s.load_settings(path).car_status_parts, s.STATUS_PARTS, value)


class AnalogueClockSettingTests(unittest.TestCase):
    def test_the_speedometer_and_each_sections_turbo_colours_are_kept(self):
        # Asked for by the user on 2026-12-19; a layout file keeps a section's colours too.
        from turbohud.core import presets

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            places = {
                'fuel': s.SectionPlace(0, 0, 200, 80, colours='ice'),
                'times': s.SectionPlace(0, 90, 300, 150, colours=('#ff3ea5', '#2ee06a')),
                'lap': s.SectionPlace(0, 300, 300, 80),
            }
            s.save_settings(path, s.Settings(speedometer='rally', sections=places))
            kept = s.load_settings(path)
            self.assertEqual(kept.speedometer, 'rally')
            layout = Path(folder) / 'layout.json'
            presets.save_file(layout, places, (1920, 1080), 16)
            for found in (kept.sections, presets.load_file(layout)[1]):
                self.assertEqual(
                    [found[name].colours for name in places], ['ice', ('#ff3ea5', '#2ee06a'), None]
                )
            path.write_text(json.dumps({'speedometer': 'dash-rings'}), encoding='utf-8')
            self.assertEqual(s.load_settings(path).speedometer, 'touring')  # one that is gone: the dash

    def test_the_pitch_maps_look_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual(s.Settings().pitch_look, 'grass')
            s.save_settings(path, s.Settings(pitch_look='dark'))
            self.assertEqual(s.load_settings(path).pitch_look, 'dark')
            self.assertTrue(s.load_settings(path).pitch_see_through)
            s.save_settings(path, s.Settings(pitch_see_through=False))
            self.assertFalse(s.load_settings(path).pitch_see_through)
            self.assertTrue(s.load_settings(path).ball_arrow)
            s.save_settings(path, s.Settings(ball_arrow=False))
            self.assertFalse(s.load_settings(path).ball_arrow)
            path.write_text(json.dumps({'pitch_look': 3}))
            self.assertEqual(s.load_settings(path).pitch_look, 'grass')

    def test_the_rockets_look_and_line_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual((s.Settings().rockets_look, s.Settings().rockets_said), ('lines', True))
            s.save_settings(path, s.Settings(rockets_look='tiles', rockets_said=False))
            found = s.load_settings(path)
            self.assertEqual((found.rockets_look, found.rockets_said), ('tiles', False))
            path.write_text(json.dumps({'rockets_look': 3}))
            self.assertEqual(s.load_settings(path).rockets_look, 'lines')

    def test_the_turbo_pit_stop_layout_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual(s.Settings().pit_layout, 'large')
            s.save_settings(path, s.Settings(pit_layout='strip'))
            self.assertEqual(s.load_settings(path).pit_layout, 'strip')
            for wrong in ('x', 3, ['strip']):
                path.write_text(json.dumps({'pit_layout': wrong}))
                self.assertEqual(s.load_settings(path).pit_layout, 'large')

    def test_the_turbo_dashs_colours_are_kept_and_the_dials_gone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            mine = ('#ffffff', '#35b6ff', '#ff1f2d')
            s.save_settings(path, s.Settings(rev_palette='own', rev_own=mine))
            kept = s.load_settings(path)
            self.assertEqual((kept.rev_palette, kept.rev_own), ('own', mine))
            # A file from before 2026-12-19, with a dial of its own: read without it, and saved without it.
            old = {**json.loads(path.read_text()), 'speedometer': 'needle', 'dial_extras': False}
            path.write_text(json.dumps(old))
            kept = s.load_settings(path)
            self.assertEqual((kept.rev_palette, kept.rev_own), ('own', mine))
            s.save_settings(path, kept)
            self.assertNotIn('dial_extras', json.loads(path.read_text()))
            path.write_text(json.dumps({'rev_palette': 3, 'rev_own': ['#ffffff', 'red', 1]}))
            kept = s.load_settings(path)
            self.assertEqual(kept.rev_palette, 'turbo')
            self.assertEqual(kept.rev_own, ('#ffffff', '#ff7a00', '#ff1f2d'))

    def test_off_at_first_and_kept(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(folder, ignore_errors=True))
        path = folder / 'settings.json'
        self.assertFalse(s.Settings().analogue_clock)
        s.save_settings(path, s.Settings(analogue_clock=True))
        self.assertTrue(s.load_settings(path).analogue_clock)


class KeptOnScreenTests(unittest.TestCase):
    """A section dragged partly off its screen goes back wholly onto it (reported by the user on 2026-12-09)."""

    MAIN = (0, 0, 1920, 1080)
    RIGHT = (1920, 0, 2560, 1440)

    def test_past_the_bottom_edge_it_comes_back_up(self):
        self.assertEqual(s.kept_on_screen((100, 1050, 300, 80), [self.MAIN]), (100, 1000, 300, 80))
        self.assertEqual(s.kept_on_screen((-40, -10, 300, 80), [self.MAIN]), (0, 0, 300, 80))

    def test_on_its_screen_it_stays(self):
        self.assertEqual(s.kept_on_screen((100, 100, 300, 80), [self.MAIN, self.RIGHT]), (100, 100, 300, 80))
        self.assertEqual(
            s.kept_on_screen((2000, 1300, 300, 80), [self.MAIN, self.RIGHT]), (2000, 1300, 300, 80)
        )

    def test_onto_the_screen_holding_most_of_it(self):
        # Mostly on the right screen, past the main one's bottom: onto the right one, below 1080.
        self.assertEqual(
            s.kept_on_screen((1800, 1060, 400, 80), [self.MAIN, self.RIGHT]), (1920, 1060, 400, 80)
        )
        # Wholly off every screen: onto the nearest.
        self.assertEqual(
            s.kept_on_screen((100, 1200, 300, 80), [self.MAIN, self.RIGHT]), (100, 1000, 300, 80)
        )

    def test_larger_than_the_screen_its_corner_on_it(self):
        self.assertEqual(s.kept_on_screen((50, 50, 2000, 1200), [self.MAIN]), (0, 0, 2000, 1200))
        self.assertEqual(s.kept_on_screen((5, 5, 10, 10), []), (5, 5, 10, 10))


class SectionTintStrengthTests(unittest.TestCase):
    """SectionPlace.tint_strength: a section's own tint strength (asked for by the user on 2026-12-09)."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))

    def test_kept_in_the_settings_each_preset_and_a_layout_file(self):
        from turbohud.core import presets

        path = self.folder / 'settings.json'
        own = s.SectionPlace(0, 0, 500, 195, tint_strength=80)
        plain = s.SectionPlace(0, 300, 450, 203)
        s.save_settings(
            path, s.Settings(sections={'players': own, 'carstatus': plain}, presets={1: {'players': own}})
        )
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data['sections']['players']['tint_strength'], 80)
        self.assertNotIn('tint_strength', data['sections']['carstatus'])  # global: not written
        loaded = s.load_settings(path)
        self.assertEqual(loaded.sections['players'].tint_strength, 80)
        self.assertIsNone(loaded.sections['carstatus'].tint_strength)
        self.assertEqual(loaded.presets[1]['players'].tint_strength, 80)
        layout = self.folder / 'layout.json'
        presets.save_file(layout, {'players': own}, (1920, 1080), 16)
        self.assertEqual(
            json.loads(layout.read_text(encoding='utf-8'))['sections']['players']['tint_strength'], 80
        )

    def test_a_wrong_value_is_global(self):
        from turbohud.core.styles import own_tint_value

        for value in (None, -5, 101, True, '50', 2.5):
            self.assertIsNone(own_tint_value(value), value)
        self.assertEqual(own_tint_value(0), 0)
        self.assertEqual(own_tint_value(100), 100)


class TeamTagsSettingTests(unittest.TestCase):
    """Team colours from clan tags (asked for by the user on 2026-12-12): on at first, kept."""

    def test_on_at_first_and_kept(self):
        import tempfile

        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(folder, ignore_errors=True))
        path = folder / 'settings.json'
        path.write_text(json.dumps({}))
        self.assertTrue(s.load_settings(path).team_tags)
        self.assertTrue(s.load_settings(path).final_lap)
        s.save_settings(path, s.Settings(team_tags=False, final_lap=False))
        self.assertFalse(s.load_settings(path).team_tags)
        self.assertFalse(s.load_settings(path).final_lap)


class BorderTests(unittest.TestCase):
    """The line round each section's panel (asked for by the user on 2026-12-12): global, and each section's own."""

    def setUp(self):
        import tempfile

        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))

    def test_off_at_first_and_kept(self):
        # Off at first (reported by the user on 2026-12-12: players found the line unneeded).
        path = self.folder / 'settings.json'
        path.write_text(json.dumps({}))
        self.assertFalse(s.load_settings(path).borders)
        s.save_settings(path, s.Settings(borders=True))
        self.assertTrue(s.load_settings(path).borders)

    def test_a_sections_own_kept_in_the_settings_each_preset_and_a_layout_file(self):
        from turbohud.core import presets

        path = self.folder / 'settings.json'
        off = s.SectionPlace(0, 0, 500, 195, border=False)
        plain = s.SectionPlace(0, 300, 450, 203)
        s.save_settings(
            path, s.Settings(sections={'players': off, 'fuel': plain}, presets={1: {'players': off}})
        )
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertIs(data['sections']['players']['border'], False)
        self.assertNotIn('border', data['sections']['fuel'])  # global: not written
        loaded = s.load_settings(path)
        self.assertIs(loaded.sections['players'].border, False)
        self.assertIsNone(loaded.sections['fuel'].border)
        self.assertIs(loaded.presets[1]['players'].border, False)
        layout = self.folder / 'layout.json'
        presets.save_file(layout, {'players': off}, (1920, 1080), 16)
        self.assertIs(json.loads(layout.read_text(encoding='utf-8'))['sections']['players']['border'], False)
        data['sections']['players']['border'] = 'no'  # not true or false: global
        path.write_text(json.dumps(data))
        self.assertIsNone(s.load_settings(path).sections['players'].border)


if __name__ == '__main__':
    unittest.main()


class GroupSettingTests(unittest.TestCase):
    def test_groups_round_trip_and_unknown_ones_are_dropped(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            places = {'lap': s.SectionPlace(1, 2, 300, 40, True, 'A'), 'fuel': s.SectionPlace(1, 50, 300, 40)}
            s.save_settings(path, s.Settings(sections=places))
            loaded = s.load_settings(path).sections
            self.assertEqual(loaded['lap'].group, 'A')
            self.assertEqual(loaded['fuel'].group, '')
            data = json.loads(path.read_text())
            data['sections']['lap']['group'] = 'Z'
            path.write_text(json.dumps(data))
            self.assertEqual(s.load_settings(path).sections['lap'].group, '')
            # Seven groups since 2026-11-15 (asked for by players): G kept, H dropped.
            for group, kept in (('G', 'G'), ('H', '')):
                data['sections']['lap']['group'] = group
                path.write_text(json.dumps(data))
                self.assertEqual(s.load_settings(path).sections['lap'].group, kept)


class LineSpacingTests(unittest.TestCase):
    def test_kept_in_the_file_only_where_it_is_not_the_usual(self):
        path = Path(tempfile.mkdtemp()) / s.SETTINGS_FILE
        places = {
            'players': s.SectionPlace(1, 2, 300, 100, spacing=1.5),
            'lap': s.SectionPlace(1, 2, 300, 40),
        }
        s.save_settings(path, s.Settings(sections=places))
        self.assertEqual(s.load_settings(path).sections, places)
        text = path.read_text(encoding='utf-8')
        self.assertEqual(text.count('"spacing"'), 1)

    def test_a_wrong_value_is_the_usual_or_held_within_limits(self):
        self.assertEqual(s._spacing('wide'), 1.0)
        self.assertEqual(s._spacing(9), 3.0)
        self.assertEqual(s._spacing(-1), 0.0)


class RadarCockpitSettingTests(unittest.TestCase):
    def test_on_unless_turned_off(self):
        path = Path(tempfile.mkdtemp()) / s.SETTINGS_FILE
        self.assertTrue(s.Settings().radar_cockpit_only)
        s.save_settings(path, s.Settings(radar_cockpit_only=False))
        self.assertFalse(s.load_settings(path).radar_cockpit_only)
        path.write_text('{}', encoding='utf-8')
        self.assertTrue(s.load_settings(path).radar_cockpit_only)


class GearSettingTests(unittest.TestCase):
    def test_on_unless_turned_off(self):
        path = Path(tempfile.mkdtemp()) / s.SETTINGS_FILE
        self.assertTrue(s.Settings().gear)
        s.save_settings(path, s.Settings(gear=False))
        self.assertFalse(s.load_settings(path).gear)


class SteeringSettingTests(unittest.TestCase):
    def test_off_unless_turned_on(self):
        path = Path(tempfile.mkdtemp()) / s.SETTINGS_FILE
        self.assertFalse(s.Settings().steering)
        s.save_settings(path, s.Settings(steering=True))
        self.assertTrue(s.load_settings(path).steering)
        path.write_text('{}', encoding='utf-8')
        self.assertFalse(s.load_settings(path).steering)


class StyleColoursSavedTests(unittest.TestCase):
    """The HUD styles' colours (asked for by the user on 2026-12-10) kept in the settings, each preset and layout files."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))

    def test_in_the_settings_and_each_preset(self):
        path = self.folder / 'settings.json'
        colours = {'broadcast2': ('#00d8ff', '#05121a'), 'minimal': ('#39ff6a', '')}
        saved = {n: {'lap': s.SectionPlace(1, 2, 30, 40)} for n in (1, 2)}
        s.save_settings(
            path, s.Settings(presets=saved, style_colours=colours, preset_colours={1: colours, 2: {}})
        )
        loaded = s.load_settings(path)
        self.assertEqual(loaded.style_colours, colours)
        self.assertEqual(loaded.preset_colours, {1: colours, 2: {}})  # 2 kept as made, not left out
        s.save_settings(path, s.Settings())
        self.assertEqual(s.load_settings(path).style_colours, {})
        self.assertEqual(s.load_settings(path).preset_colours, {})  # a preset with none leaves the colours

    def test_in_a_layout_file(self):
        from turbohud.core import presets

        layout = self.folder / 'layout.json'
        places = {'players': s.SectionPlace(0, 0, 500, 195)}
        presets.save_file(layout, places, (1920, 1080), 16, '', {'cockpit': ('#ff3ea5', '#14070f')})
        self.assertEqual(presets.file_colours(layout), {'cockpit': ('#ff3ea5', '#14070f')})
        self.assertIsNotNone(presets.load_file(layout))  # still a layout
        presets.save_file(layout, places, (1920, 1080), 16)
        self.assertIsNone(presets.file_colours(layout))  # none kept: loading it leaves the colours
        self.assertIsNone(presets.file_colours(self.folder / 'missing.json'))
