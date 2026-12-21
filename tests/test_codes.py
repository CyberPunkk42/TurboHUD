"""Three-letter driver codes for the Standings, as TurboMetrics makes them (asked for by the user on 2026-12-10). Made-up
names only."""

import dataclasses
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import codes, hud, race


class CandidatesTests(unittest.TestCase):
    """The same answers as TurboMetrics' own tests (src/codes.rs)."""

    def test_a_code_is_the_surname_or_the_name(self):
        self.assertEqual(codes.candidates('Mia Danvers')[0], 'DAN')
        self.assertEqual(codes.candidates('speedy_99')[0], 'SPE')
        self.assertEqual(codes.candidates('Zoë Ölander')[0], 'OLA')
        self.assertEqual(codes.candidates('Turb0B0y')[0], 'TUR')
        self.assertEqual(codes.candidates('Bo Li')[0], 'BOL')
        self.assertEqual(codes.candidates('Q')[0], 'QXX')
        self.assertTrue(all(len(c) == 3 for c in codes.candidates('Bo Li')))
        self.assertEqual(codes.candidates('Kim Racer (she/her)')[0], 'RAC')
        self.assertEqual(codes.candidates('fast.kim@mail.example')[0], 'KIM')
        self.assertEqual(codes.candidates('(TBA)')[0], 'TBA')
        self.assertEqual(codes.candidates('')[0], 'XXX')

    def test_other_codes_keep_the_first_letter(self):
        found = codes.candidates('Racerpunk')
        self.assertEqual(found[0], 'RAC')
        self.assertIn('RPK', found)
        self.assertTrue(all(c.startswith('R') for c in found))
        self.assertEqual(codes.candidates('Mia Fastlane')[1], 'MFA')


class AssignTests(unittest.TestCase):
    def test_codes_are_unique_and_do_not_hang_on_the_order(self):
        names = ['Anna Kovac', 'Ben Kovacs', 'Kova', 'Lea Sun']
        given = codes.assign(names)
        self.assertEqual(len(set(given.values())), 4)
        self.assertEqual(given['Lea Sun'], 'SUN')
        self.assertEqual(codes.assign(list(reversed(names))), given)

    def test_the_users_codes_come_first(self):
        names = ['Lea Sun', 'Sunny']
        fixed = [('LSN', 'lea sun'), ('SUN', 'Sunny')]
        self.assertEqual(codes.assign(names, fixed), {'Lea Sun': 'LSN', 'Sunny': 'SUN'})
        fixed = [('ABC', 'Lea Sun'), ('ABC', 'Sunny')]  # a code given twice goes to the first only
        self.assertEqual(codes.assign(names, fixed), {'Lea Sun': 'ABC', 'Sunny': 'SUN'})

    def test_the_list_is_read_as_turbometrics_writes_it(self):
        text = '# Driver codes\nKOV  Anna  Kovac\nSUN\tLea Sun\ntoolong Name\nAB\n# RAC x\nab1 Name\n'
        self.assertEqual(
            codes.parse_list(text), [('KOV', 'Anna  Kovac'), ('SUN', 'Lea Sun'), ('AB1', 'Name')]
        )


class DriverCodesTests(unittest.TestCase):
    def test_turbometrics_folder(self):
        with mock.patch.dict(os.environ, {'TURBOMETRICS_FOLDER': ''}):
            self.assertEqual(codes.turbometrics_folder('/docs'), Path('/docs') / 'TurboMetrics')
            self.assertIsNone(codes.turbometrics_folder(''))
        with mock.patch.dict(os.environ, {'TURBOMETRICS_FOLDER': '/elsewhere'}):
            self.assertEqual(codes.turbometrics_folder('/docs'), Path('/elsewhere'))

    def test_the_users_list_read_and_read_again_when_it_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / codes.FILE
            reader = codes.DriverCodes(path)
            self.assertEqual(
                reader.codes(['Lea Sun', 'Kova']), {'Kova': 'KOV', 'Lea Sun': 'SUN'}
            )  # no list yet
            path.write_text('LSN  Lea Sun\n', encoding='utf-8')
            os.utime(path, (1_000_000, 1_000_000))
            self.assertEqual(reader.codes(['Lea Sun', 'Kova'])['Lea Sun'], 'LSN')
            path.write_text('LEA  Lea Sun\n', encoding='utf-8')
            os.utime(path, (2_000_000, 2_000_000))
            self.assertEqual(reader.codes(['Kova', 'Lea Sun'])['Lea Sun'], 'LEA')
        self.assertEqual(codes.DriverCodes(None).codes(['Kova', '']), {'Kova': 'KOV'})


def driver(name, local=False):
    return race.PlayerState(name, 0, 1, ((0,), (60_000,)), False, False, local)


class StandingsCodesTests(unittest.TestCase):
    def test_each_driver_by_their_code_with_the_option(self):
        players = [driver('Lea Sun', local=True), driver('Anna Kovac')]
        plain = race.lap_times_rows(players, players, 70_000)
        self.assertIn('Lea Sun', plain[2].text)
        named = race.lap_times_rows(players, players, 70_000, codes={'Lea Sun': 'SUN', 'Anna Kovac': 'KOV'})
        self.assertEqual([row.text.split('. ', 1)[1] for row in named[2:]], ['SUN', 'KOV'])
        self.assertEqual(named[2].color, plain[2].color)  # yours still in the highlight

    def test_race_sections_name_them_through_the_reader(self):
        state = race.LapState(
            clock=70_000,
            time_limit=0,
            laps_completed=1,
            laps_to_finish=5,
            lap_starts=[0, 60_000],
            players=(driver('Lea Sun', local=True), driver('Anna Kovac')),
        )
        snapshot = race.Snapshot(race.RACING, state, True, 100.0, moved_at=100.0)
        rows = race.race_sections(snapshot, 100.0, driver_codes=codes.DriverCodes())['laptimes']
        self.assertEqual({row.text.split('. ', 1)[1] for row in rows[2:]}, {'SUN', 'KOV'})

    def test_the_box_has_room_for_a_code_not_a_whole_name(self):
        from turbohud.core.hud import RACE_SECTIONS

        base = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        made = race.standings_section(base, codes=True)
        driver_rows = [row for row in made.samples[0] if '. ' in row.text]
        self.assertTrue(driver_rows)
        self.assertTrue(all(row.text.endswith('. ' + hud.CODE_ROOM) for row in driver_rows))
        self.assertEqual(made.samples[0][0], dataclasses.replace(race.standings_section(base).samples[0][0]))


class HeadWithCodesTests(unittest.TestCase):
    """The Standings' lap on top with three-letter names (reported by the user on 2026-12-10): Cockpit's head bar
    words shrank to a speck in the narrow box, Minimal's lap was cut to 'LA…'."""

    def section(self, layout, columns):
        from turbohud.core import styles

        base = next(s for s in hud.RACE_SECTIONS if s.name == 'laptimes')
        return styles.laid_out(race.standings_section(base, columns, codes=True), layout)

    def test_the_lap_on_top_is_never_cut_at_the_columns(self):
        from turbohud.core import styles
        from turbohud.core.hud import Row

        head = styles.laid_out_rows(
            [Row('Lap 10/15  -  7:14 left', 'title', tail=' · Leader 11')], styles.MINIMAL_LIST
        )
        self.assertTrue(head[0].across)

    def test_the_box_is_as_wide_as_the_lap_on_top_needs(self):
        from turbohud.core import styles

        def measure(text, size):
            return len(text) * size * 0.6

        section = self.section(styles.MINIMAL_LIST, ('gap',))
        lines = hud._content(section.samples[0], hud.Sizes.for_scale(1.0))[0]
        head = next(line for line in lines if line.across)
        self.assertGreaterEqual(hud.lines_width(lines, measure), hud.line_width(head, measure))

    def test_the_cockpit_head_bar_never_widens_the_standings(self):
        # Asked for by the user on 2026-12-10: its words go on two lines instead (styles.split_head).
        from turbohud.core import styles

        sample = self.section(styles.COCKPIT_LIST, ('gap',)).samples[0]
        self.assertEqual(sample[0].text, styles.BAND_ROOM)  # only room for a line's height
        self.assertEqual(sample[1], styles.HEAD_MORE_ROOM)  # and for its second line, in the box's height

    def test_a_line_across_adds_no_column_room(self):
        def measure(text, size):
            return len(text) * 10.0

        rows = [
            hud.Line('NAME', 10, 'text', 10, middle='1:00', right='2:00'),
            hud.Line('A' * 30, 10, 'text', 20, across=True),
        ]
        self.assertEqual(hud.lines_width(rows, measure), 300)  # the long line itself, not it and the columns
        self.assertEqual(hud.lines_width(rows[:1], measure), hud.lines_width([rows[0]], measure))


class HeadWordsSizeTests(unittest.TestCase):
    """The Cockpit head bar's words larger (reported by the user on 2026-12-10: too small), the box's width kept."""

    @staticmethod
    def measure(text, size):
        return len(text) * size * 0.6

    @staticmethod
    def cap(size):
        return size * 0.72

    def test_larger_where_there_is_room(self):
        from turbohud.overlay.window import HEAD_WORDS, head_words_size

        words = 'RACE  |  LAP 10/15'
        self.assertEqual(head_words_size(words, 16, 1000, 40, self.measure, self.cap), round(16 * HEAD_WORDS))

    def test_never_wider_than_the_room_nor_taller_than_the_strip(self):
        from turbohud.overlay.window import HEAD_WORDS_FILL, head_words_size

        words = 'RACE  |  LAP 10/15  ·  7:14 LEFT'
        fitted = head_words_size(words, 16, 250, 40, self.measure, self.cap)
        self.assertLessEqual(self.measure(words, fitted), 250)
        low = head_words_size(words, 16, 1000, 24, self.measure, self.cap)
        self.assertLessEqual(self.cap(low), 24 * HEAD_WORDS_FILL)
        self.assertEqual(low, 16 + 4)  # 20: its capitals 14.4, as many as the strip takes
        self.assertEqual(head_words_size(words, 16, 10, 40, self.measure, self.cap), 6)  # at least 6


class NearbyCodesTests(unittest.TestCase):
    """Nearby cars with the same codes (asked for by the user on 2026-12-10)."""

    CODES = types.MappingProxyType({'Lea Sun': 'SUN', 'Anna Kovac': 'KOV'})

    def test_racing_and_watching_each_by_their_code(self):
        players = [driver('Lea Sun', local=True), driver('Anna Kovac')]
        racing = race.players_rows(players, players, 70_000, codes=self.CODES)
        self.assertEqual({row.text.split('. ', 1)[1] for row in racing if row.text}, {'SUN', 'KOV'})
        others = [driver('Lea Sun'), driver('Anna Kovac')]
        watching = race.players_rows(others, others, 70_000, watching=True, codes=self.CODES)
        self.assertEqual([row.text.split('. ', 1)[1] for row in watching], ['SUN', 'KOV'])
        plain = race.players_rows(players, players, 70_000)
        self.assertIn('Lea Sun', {row.text.split('. ', 1)[1] for row in plain if row.text})

    def test_race_sections_name_them_only_with_the_option(self):
        state = race.LapState(
            clock=70_000,
            time_limit=0,
            laps_completed=1,
            laps_to_finish=5,
            lap_starts=[0, 60_000],
            players=(driver('Lea Sun', local=True), driver('Anna Kovac')),
        )
        snapshot = race.Snapshot(race.RACING, state, True, 100.0, moved_at=100.0)
        coded = race.race_sections(snapshot, 100.0, nearby_codes=codes.DriverCodes())
        self.assertEqual({row.text.split('. ', 1)[1] for row in coded['players'] if row.text}, {'SUN', 'KOV'})
        self.assertIn('Lea Sun', coded['laptimes'][2].text)  # the Standings keep their own option

    def test_the_box_has_room_for_a_code(self):
        base = next(s for s in hud.RACE_SECTIONS if s.name == 'players')
        for short in (False, True):
            made = hud.players_section(base, short, codes=True)
            self.assertTrue(all(row.text.endswith('. ' + hud.CODE_ROOM) for row in made.samples[0]))
            self.assertTrue(
                all(row.tail == hud.CODE_PIT_ROOM for row in made.samples[0])
            )  # PIT with both timers
            self.assertEqual(len(made.samples[0]), len(hud.players_section(base, short).samples[0]))
        self.assertIs(hud.players_section(base, False), base)


class NearbyFuelTests(unittest.TestCase):
    """Each car's fuel in Nearby cars (asked for by the user on 2026-12-15): as the Standings' Fuel column."""

    def sections(self, **options):
        players = (
            dataclasses.replace(driver('Lea Sun', local=True), fuel_left=0.81),
            dataclasses.replace(driver('Anna Kovac'), fuel_left=0.12),
        )
        state = race.LapState(
            clock=100_000,
            time_limit=0,
            laps_completed=1,
            laps_to_finish=5,
            lap_starts=[0, 60_000],
            players=players,
            **options.pop('state', {}),
        )
        snapshot = race.Snapshot(race.RACING, state, True, 100.0, moved_at=100.0)
        return race.race_sections(snapshot, 100.0, **options)

    def test_the_same_bar_as_in_the_standings(self):
        def fuel(rows):
            return {row.text.split('. ', 1)[1]: row.fuel_left for row in rows if '. ' in row.text}

        sections = self.sections(nearby_fuel=True)
        standings = fuel(sections['laptimes'])
        self.assertEqual(len(standings), 2)
        self.assertNotIn(None, standings.values())
        self.assertEqual(fuel(sections['players']), standings)
        self.assertEqual(set(fuel(self.sections()['players']).values()), {None})  # off at first

    def test_spectating_too(self):
        players = [dataclasses.replace(driver(name), fuel_left=0.5) for name in ('Lea Sun', 'Anna Kovac')]
        for fuel, expected in ((True, 0.5), (False, None)):
            rows = race.players_rows(players, watching=True, fuel=fuel)
            self.assertEqual({row.fuel_left for row in rows}, {expected})

    def test_the_box_has_room_for_it(self):
        base = next(s for s in hud.RACE_SECTIONS if s.name == 'players')

        def width(**options):
            return hud.base_size(
                hud.players_section(base, True, **options), 1.0, lambda text, size: len(text) * size
            )[0]

        self.assertGreater(width(fuel=True), width())
        self.assertLess(width(codes=True, fuel=True), width())

    def test_off_at_first_and_saved(self):
        from turbohud.core import settings

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(settings.load_settings(path).nearby_fuel)
            settings.save_settings(path, dataclasses.replace(settings.Settings(), nearby_fuel=True))
            self.assertTrue(settings.load_settings(path).nearby_fuel)


class SettingTests(unittest.TestCase):
    def test_off_at_first_and_saved(self):
        from turbohud.core import settings

        self.assertFalse(settings.Settings().driver_codes)
        self.assertFalse(settings.Settings().nearby_codes)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            settings.save_settings(path, dataclasses.replace(settings.Settings(), driver_codes=True))
            self.assertTrue(settings.load_settings(path).driver_codes)
            self.assertFalse(settings.load_settings(path).nearby_codes)
            settings.save_settings(path, dataclasses.replace(settings.Settings(), nearby_codes=True))
            self.assertTrue(settings.load_settings(path).nearby_codes)

    def test_codes_above_the_cars_off_at_first_and_saved(self):
        from turbohud.core import settings

        self.assertFalse(settings.Settings().car_name_codes)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(settings.load_settings(path).car_name_codes)
            settings.save_settings(path, dataclasses.replace(settings.Settings(), car_name_codes=True))
            self.assertTrue(settings.load_settings(path).car_name_codes)


if __name__ == '__main__':
    unittest.main()
