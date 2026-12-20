"""The lap times' tire compound column and the columns one can turn off (asked for by the user
on 2026-11-12)."""

import dataclasses
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import hud, race
from turbohud.core import settings as s
from turbohud.core.flags import FLAGS

GERMANY = [name for name, _code in FLAGS].index('Germany')


def driver(name, compound=None, start=0):
    laps = [tuple(start + i * 10_000 for i in range(4)), (start + 40_000,)]
    return dataclasses.replace(
        race.PlayerState(name, GERMANY, 1, tuple(laps), False, False, False), compound=compound
    )


class CompoundMarkTests(unittest.TestCase):
    def test_as_in_f1_softest_first(self):
        self.assertEqual(race.compound_mark(0, 1), ('M', '#d4a20f'))  # one compound: a darker yellow
        self.assertEqual([race.compound_mark(i, 2) for i in range(2)], [('S', race.SOFT), ('H', race.HARD)])
        self.assertEqual([race.compound_mark(i, 3)[0] for i in range(3)], ['S', 'M', 'H'])
        self.assertEqual(race.compound_mark(1, 3)[1], race.MEDIUM)
        self.assertEqual([race.compound_mark(i, 5)[0] for i in range(5)], ['X', 'U', 'S', 'M', 'H'])

    def test_a_count_not_known_is_the_fewest_that_hold_the_index(self):
        self.assertEqual(race.compound_mark(0, None)[0], 'M')
        self.assertEqual(race.compound_mark(1, None)[0], 'H')  # 2 at least
        self.assertEqual(race.compound_mark(2, 2)[0], 'H')  # 3 at least: the hardest of 3

    def test_the_events_own_names_tell(self):
        def letters(*names):
            return [race.compound_mark(i, names)[0] for i in range(len(names))]

        self.assertEqual(letters('Soft', 'Medium'), ['S', 'M'])  # showed S and H
        self.assertEqual(letters('Soft', 'Hard', 'Medium'), ['S', 'H', 'M'])  # in the event's own order
        self.assertEqual(race.compound_mark(1, ('Soft', 'Medium')), ('M', race.MEDIUM))
        self.assertEqual(letters('Hard'), ['M'])  # one compound: the darker yellow M, as ever
        self.assertEqual(letters('', ''), ['S', 'H'])  # not read: softest first
        self.assertEqual(race.compound_mark(2, ('Soft', 'Medium'))[0], 'H')  # more than it has names
        players = [driver('A', 0), driver('B', 1, 100)]
        rows = race.lap_times_rows(players, clock=50_000, compounds=('Soft', 'Medium'))
        self.assertEqual({r.tyre for r in rows if r.tyre}, {'S', 'M'})

    def test_nothing_without_a_compound(self):
        self.assertIsNone(race.compound_mark(None, 3))
        self.assertIsNone(race.compound_mark(-1, 3))
        self.assertIsNone(race.compound_mark(7, None))


class WetTests(unittest.TestCase):
    """A track whose name marks a wet race: every car on a blue W (asked for by the user on 2026-11-12)."""

    def test_a_wet_marker_in_brackets_in_any_case(self):
        for name in ('Spa (WET)', 'Monza (RW)', 'Imola (QW)', 'Suzuka (W)', 'Spa (wet)', 'Spa ( Rw )'):
            self.assertTrue(race.is_wet(name), name)
        for name in ('Spa WET', 'Wet Hills', 'Spa (Dry)', 'Spa (WETTER)', 'Spa (W2)', 'Spa', '', None):
            self.assertFalse(race.is_wet(name), name)

    def test_every_car_on_a_blue_w(self):
        players = [driver('A', 0), driver('B', 2, 100), driver('C', None, 200)]
        rows = race.lap_times_rows(players, clock=50_000, compounds=3, wet=True)
        self.assertEqual({(r.tyre, r.tyre_color) for r in rows[1:]}, {race.WET_MARK})
        self.assertEqual(race.WET_MARK[0], 'W')
        dry = race.lap_times_rows(players, clock=50_000, compounds=3)
        self.assertNotIn(race.WET_MARK, {(r.tyre, r.tyre_color) for r in dry})

    def test_the_player_list_too(self):
        me = dataclasses.replace(driver('Me', 0), local=True)
        rows = race.players_rows([me, driver('B', 1, 100)], compounds=2, wet=True)
        self.assertEqual({r.tyre for r in rows if r.text}, {'W'})


class TyreColumnTests(unittest.TestCase):
    def rows(self, columns=s.LAP_COLUMNS, compounds=3):
        players = [driver('A', 0), driver('B', 2, 100), driver('C', None, 200)]
        return race.lap_times_rows(players, clock=50_000, columns=columns, compounds=compounds)

    def test_each_drivers_compound_in_its_colour(self):
        rows = self.rows()
        self.assertEqual(
            [(r.tyre, r.tyre_color) for r in rows], [('', ''), ('S', race.SOFT), ('H', race.HARD), ('', '')]
        )

    def test_each_drivers_tires_left_for_the_ring_in_steps(self):
        # Asked for by a player on 2026-12-06; in steps, so a row changes only every 2.5 %.
        worn = dataclasses.replace(driver('A', 0), tires_left=0.6371)  # 25.5 steps of 40: 25
        rows = race.lap_times_rows([worn, driver('B', 2, 100)], clock=50_000, compounds=3)
        self.assertEqual([r.tyre_left for r in rows[1:]], [0.625, None])  # B's not read
        players = race.players_rows([dataclasses.replace(worn, local=True)], compounds=3)
        self.assertEqual([r.tyre_left for r in players if r.tyre], [0.625])
        self.assertEqual(hud.hud_lines(rows)[1].tyre_left, 0.625)

    def test_the_tires_left_are_each_sections_own_option(self):
        # Asked for by the user on 2026-12-15: one option for the Standings and Nearby cars before.
        cars = [
            dataclasses.replace(driver('A', 0), tires_left=0.5, local=True),
            dataclasses.replace(driver('B', 2, 100), tires_left=0.25),
        ]
        for spectating in (False, True):
            players = tuple(dataclasses.replace(car, local=car.local and not spectating) for car in cars)
            state = race.LapState(
                clock=50_000,
                time_limit=0,
                laps_completed=0,
                laps_to_finish=5,
                lap_starts=[0],
                players=players,
                compounds=3,
                spectating=spectating,
            )
            snapshot = race.Snapshot(race.RACING, state, True, 100.0, moved_at=100.0)
            for standings, nearby in ((True, False), (False, True)):
                with self.subTest(spectating=spectating, standings=standings):
                    sections = race.race_sections(
                        snapshot, 100.0, tyre_wear=standings, nearby_tyre_wear=nearby
                    )
                    for name, on in (('laptimes', standings), ('players', nearby)):
                        rows = [row for row in sections[name] if row.tyre]
                        self.assertEqual({row.tyre for row in rows}, {'S', 'H'}, name)  # the ring always
                        self.assertEqual({row.tyre_left for row in rows}, {0.5, 0.25} if on else {None}, name)

    def test_one_compound_is_a_darker_medium(self):
        rows = race.lap_times_rows([driver('A', 0)], clock=50_000, compounds=1)
        self.assertEqual((rows[1].tyre, rows[1].tyre_color), ('M', '#d4a20f'))

    def test_the_column_lies_between_the_lap_number_and_the_best_lap(self):
        def measure(text, size):
            return len(text) * size / 2

        lines = hud.hud_lines(self.rows())
        middle_end = hud.middle_right(lines, 400, 14, measure)
        tyre_end = hud.tyre_right(lines, middle_end, measure)
        before_end = hud.before_right(lines, middle_end, measure)
        self.assertLess(tyre_end, middle_end)
        self.assertAlmostEqual(tyre_end - before_end, (hud.TYRE_WIDTH + hud.COLUMN_GAP) * lines[1].size)
        without = hud.hud_lines(self.rows(columns=('flag', 'lap', 'gap', 'best', 'current')))
        self.assertEqual(hud.before_right(without, middle_end, measure), tyre_end)  # no room kept
        self.assertGreater(hud.lines_width(lines, measure), hud.lines_width(without, measure))

    def test_the_lap_number_s_place_is_the_same_with_the_tire_column_s_end_given(self):
        # draw_hud works tyre_right out once and hands it on, so the middle column is
        # measured once a frame, not twice (2026-11-12).
        measured = []

        def measure(text, size):
            measured.append(text)
            return len(text) * size / 2

        lines = hud.hud_lines(self.rows())
        middle_end = hud.middle_right(lines, 400, 14, measure)
        tyre_end = hud.tyre_right(lines, middle_end, measure)
        measured.clear()
        given = hud.before_right(lines, middle_end, measure, tyre_end)
        self.assertEqual(measured, [])
        self.assertEqual(given, hud.before_right(lines, middle_end, measure))


class ColumnTests(unittest.TestCase):
    def rows(self, columns):
        players = [driver('A', 0), driver('B', 1, 100)]
        return race.lap_times_rows(players, clock=50_000, columns=columns, compounds=2)

    def test_all_shown_by_default(self):
        row = self.rows(s.LAP_COLUMNS)[1]
        self.assertTrue(row.flag and row.before and row.tyre and row.middle and row.right)

    def test_each_can_be_turned_off(self):
        row = self.rows(('lap', 'tyre', 'best', 'current'))[1]
        self.assertEqual(row.flag, '')
        self.assertEqual(self.rows(('flag', 'tyre', 'best', 'current'))[1].before, '')
        self.assertEqual(self.rows(('flag', 'lap', 'best', 'current'))[1].tyre, '')
        self.assertEqual(self.rows(('flag', 'lap', 'tyre', 'best'))[1].right, '')

    def test_without_the_best_lap_the_current_one_takes_its_place(self):
        full = self.rows(s.LAP_COLUMNS)
        rows = self.rows(('flag', 'lap', 'tyre', 'current'))
        self.assertEqual([(r.middle, r.right) for r in rows], [(r.right, '') for r in full])
        self.assertEqual(rows[0].middle, 'Last')  # the heading too
        bare = self.rows(('flag',))
        self.assertEqual({(r.middle, r.right, r.before, r.tyre) for r in bare}, {('', '', '', '')})


class SettingsTests(unittest.TestCase):
    def test_the_shown_columns_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            path.write_text(json.dumps({}))
            self.assertEqual(s.load_settings(path).lap_columns, s.LAP_COLUMNS_AT_FIRST)  # all but Fuel
            self.assertNotIn('fuel', s.Settings().lap_columns)  # off at first, also for a new player
            s.save_settings(path, s.Settings(lap_columns=('tyre', 'best')))
            self.assertEqual(s.load_settings(path).lap_columns, ('tyre', 'best'))
            s.save_settings(path, s.Settings(lap_columns=()))
            self.assertEqual(s.load_settings(path).lap_columns, ())  # all off stays off
            path.write_text(json.dumps({'lap_columns': ['best', 'nonsense', 'flag', 7]}))
            # In order, known only; a file from before the gap, class and overall columns shows those.
            self.assertEqual(
                s.load_settings(path).lap_columns, ('flag', 'gap', 'best', 'class', 'overall', 'points')
            )

    def test_a_column_added_later_shows_one_turned_off_stays_off(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            path.write_text(json.dumps({'lap_columns': ['flag', 'lap', 'tyre', 'best', 'current']}))
            # Class and overall show, as they came after it; Fuel, added later, starts off.
            self.assertEqual(s.load_settings(path).lap_columns, s.LAP_COLUMNS_AT_FIRST)
            s.save_settings(path, s.Settings(lap_columns=('flag', 'best')))
            self.assertEqual(s.load_settings(path).lap_columns, ('flag', 'best'))  # gap off stays off
            s.save_settings(path, s.Settings(lap_columns=('tyre', 'fuel')))
            self.assertEqual(s.load_settings(path).lap_columns, ('tyre', 'fuel'))  # turned on, it stays on


class FuelColumnTests(unittest.TestCase):
    """Each car's fuel as a bar beside its tire ring, the Standings' Fuel column (asked for by the user on
    2026-12-08)."""

    def rows(self, columns=s.LAP_COLUMNS, players=None):
        players = players or [
            dataclasses.replace(driver('A', 0), fuel_left=0.6371),  # 25.5 steps of 40: 25
            driver('B', 2, 100),  # not read, or no fuel in the event
        ]
        return race.lap_times_rows(players, clock=50_000, columns=columns, compounds=3)

    def test_each_drivers_fuel_in_steps_only_with_the_column(self):
        self.assertEqual([r.fuel_left for r in self.rows()[1:]], [0.625, None])
        self.assertEqual([r.fuel_left for r in self.rows(s.LAP_COLUMNS_AT_FIRST)[1:]], [None, None])
        self.assertEqual(hud.hud_lines(self.rows())[1].fuel_left, 0.625)
        me = dataclasses.replace(driver('Me', 0), local=True, fuel_left=0.5)
        self.assertEqual(
            {r.fuel_left for r in race.players_rows([me], compounds=3)}, {None}
        )  # Standings only

    def test_the_bar_sits_in_the_tire_column_made_a_little_wider(self):
        def measure(text, size):
            return len(text) * size / 2

        with_fuel = hud.hud_lines(self.rows())
        without = hud.hud_lines(self.rows(s.LAP_COLUMNS_AT_FIRST))
        size = with_fuel[1].size
        room = (hud.FUEL_WIDTH + hud.FUEL_GAP) * size
        self.assertAlmostEqual(hud.tyre_width(with_fuel), hud.tyre_width(without) + room)
        self.assertAlmostEqual(hud.fuel_room(with_fuel), room)
        self.assertEqual(hud.fuel_room(without), 0)
        self.assertAlmostEqual(hud.lines_width(with_fuel, measure), hud.lines_width(without, measure) + room)
        no_tyres = [hud.Line('1. A', size, 'text', 20, fuel_left=0.5)]
        self.assertAlmostEqual(
            hud.tyre_width(no_tyres), hud.FUEL_WIDTH * size
        )  # the Tire column off: the bar

    def test_room_only_where_the_column_is_on_and_the_event_has_fuel(self):
        section = next(x for x in hud.RACE_SECTIONS if x.name == 'laptimes')

        def sample_fuel(columns, used=None):
            made = race.standings_section(section, columns, used=used)
            return {row.fuel_left for row in made.samples[0] if '. ' in row.text}

        self.assertEqual(sample_fuel(s.LAP_COLUMNS), {0.5})
        self.assertEqual(sample_fuel(s.LAP_COLUMNS_AT_FIRST), {None})
        self.assertEqual(sample_fuel(s.LAP_COLUMNS, used=frozenset()), {None})  # an event without fuel
        self.assertEqual(sample_fuel(s.LAP_COLUMNS, used=frozenset({'fuel'})), {0.5})
        with_fuel = race.standings_facts([dataclasses.replace(driver('A', 0), fuel_left=0.9)], None)
        self.assertIn('fuel', with_fuel)
        self.assertNotIn('fuel', race.standings_facts([driver('A', 0)], None))
        room = race.StandingsRoom()
        room.seen(with_fuel)
        self.assertIn('fuel', room.used(s.LAP_COLUMNS))
        self.assertNotIn('fuel', room.used(s.LAP_COLUMNS_AT_FIRST))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class FuelBarDrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def drawn(self, left):
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud import painter

        row = hud.Row('1 A', 'small', 'text', tyre='S', tyre_color=race.SOFT, fuel_left=left)
        line = hud.hud_lines([row], 2.0)[0]
        image = QImage(80, 60, QImage.Format_ARGB32)
        image.fill(0)
        p = QPainter(image)
        colors = {
            name: QColor(colour)
            for name, colour in (('ahead', '#00ff00'), ('lift', '#ffff00'), ('behind', '#ff0000'))
        }
        painter.draw_fuel(p, 70, line, colors)
        p.end()
        return image

    def lit_rows(self, image, colour):
        return [
            y
            for y in range(image.height())
            if any(
                image.pixelColor(x, y).name() == colour and image.pixelColor(x, y).alpha() == 255
                for x in range(60, 70)
            )
        ]

    def test_lit_from_the_bottom_as_far_as_the_fuel_goes(self):
        full, half = self.lit_rows(self.drawn(1.0), '#00ff00'), self.lit_rows(self.drawn(0.5), '#00ff00')
        self.assertEqual(max(half), max(full))  # both from the bottom
        self.assertAlmostEqual(len(half), len(full) / 2, delta=2)
        self.assertEqual(self.lit_rows(self.drawn(0.0), '#00ff00'), [])

    def test_yellow_then_red_when_low(self):
        self.assertTrue(self.lit_rows(self.drawn(0.3), '#ffff00'))
        self.assertTrue(self.lit_rows(self.drawn(0.1), '#ff0000'))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class WearRingTests(unittest.TestCase):
    """The compound ring lit as far round as the tires left, with the section's option on (asked for by a player on
    2026-12-06)."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def drawn(self, left, style='classic'):
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.core.styles import STYLES
        from turbohud.hud import painter

        row = hud.Row('1 A', 'small', 'text', tyre='S', tyre_color=race.SOFT, tyre_left=left)
        line = hud.hud_lines([row], 2.0)[0]
        image = QImage(80, 60, QImage.Format_ARGB32)
        image.fill(0)
        with painter.styled(STYLES[style]):
            p = QPainter(image)
            painter.draw_tyre(p, 70, line, QColor(0, 0, 0, 200))
            p.end()
        return image

    def test_the_ring_shows_the_tires_left(self):
        whole = self.drawn(None)  # not read, or the section's option off
        self.assertEqual(self.drawn(1.0), whole)  # new tires: the whole ring lit
        self.assertNotEqual(self.drawn(0.3), whole)
        self.assertNotEqual(self.drawn(0.3), self.drawn(0.7))
        self.assertNotEqual(self.drawn(0.3, 'cockpit'), self.drawn(0.7, 'cockpit'))  # its dot a pie

    def test_the_worn_part_grows_clockwise_from_the_top(self):
        # Reported by the user on 2026-12-08: the Cockpit's pie went counter-clockwise.
        def lit(image, x, y):
            colour = image.pixelColor(x, y)
            return colour.alpha() > 128 and colour.red() > 150

        for style in ('classic', 'broadcast', 'cockpit'):
            whole = self.drawn(1.0, style)
            spots = [(x, y) for x in range(whole.width()) for y in range(whole.height()) if lit(whole, x, y)]
            left, right = min(x for x, _ in spots), max(x for x, _ in spots)
            top = min(y for _, y in spots)
            middle = (left + right) // 2
            image = self.drawn(0.75, style)  # a quarter worn: from 12 to 3 o'clock faint, the rest lit
            upper = range(top, top + 4)
            upper_left = sum(lit(image, x, y) for x in range(left, middle - 1) for y in upper)
            upper_right = sum(lit(image, x, y) for x in range(middle + 2, right + 1) for y in upper)
            self.assertGreater(upper_left, 0, style)
            self.assertEqual(upper_right, 0, style)

    def test_cockpit_draws_the_ring_with_its_letter_as_broadcast(self):
        # Asked for by the user on 2026-12-09: the Cockpit Standings' plain dots gave way to Broadcast's rings.
        def dark(image):  # the dark face behind the letter, inside the ring: a dot was all its colour
            return sum(
                image.pixelColor(x, y).alpha() > 100 and image.pixelColor(x, y).red() < 40
                for x in range(image.width())
                for y in range(image.height())
            )

        self.assertGreater(dark(self.drawn(None, 'cockpit')), dark(self.drawn(None, 'broadcast')) * 0.75)
        self.assertGreater(dark(self.drawn(None, 'cockpit')), 0)

    def test_the_letter_sits_in_the_rings_middle(self):
        # Reported by the user on 2026-12-08: the M half a pixel left of its ring's middle (an even ring's middle
        # between two pixels, the letter on whole pixels), measured as in their screenshot.
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.core.styles import STYLES
        from turbohud.hud import painter

        back = (40, 48, 30)  # over the game, as in the screenshot

        def middles(image):
            """The ring's and the letter's middles across, each weighted by how lit its pixels are."""
            cover = {}
            for x in range(image.width()):
                for y in range(image.height()):
                    lit = (image.pixelColor(x, y).red() - back[0]) / (255 - back[0])
                    if lit > 0.05:
                        cover[x, y] = lit
            weight = sum(cover.values())
            cx = sum(x * v for (x, _), v in cover.items()) / weight
            cy = sum(y * v for (_, y), v in cover.items()) / weight
            far = max(((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 for x, y in cover)

            def middle(near):
                part = {k: v for k, v in cover.items() if near(((k[0] - cx) ** 2 + (k[1] - cy) ** 2) ** 0.5)}
                return sum(x * v for (x, _), v in part.items()) / sum(part.values())

            return middle(lambda d: d > far * 0.75), middle(lambda d: d < far * 0.55)

        fonts = Path(__file__).resolve().parents[1] / 'assets' / 'fonts'
        painter.load_font_files(fonts.rglob('*.[ot]tf'))
        off = []
        for family in ('', STYLES['broadcast'].family):
            for size in range(16, 25):
                for start in (40.0, 40.25, 40.5, 40.75):  # wherever the icon falls on the pixels
                    line = hud.Line('1 A', size, 'text', 30.0, tyre='M', tyre_color='#ffd23f')
                    image = QImage(80, 44, QImage.Format_ARGB32)
                    image.fill(QColor(*back))
                    with painter.styled(STYLES['broadcast']), painter.using(family):
                        p = QPainter(image)
                        painter.draw_tyre(p, start + size, line, QColor(0, 0, 0, 0))
                        p.end()
                    ring, letter = middles(image)
                    # Was up to 1.2 px (the M half a pixel and more to one side); now about half a pixel at most: the
                    # ring on a half pixel (lit alike either side) and the letter's hinted edges uneven by a little
                    # (0.47 with Linux's font hinting, 2026-12-12).
                    if abs(letter - ring) > 0.55:
                        off.append((family, size, start, round(letter - ring, 2)))
        self.assertEqual(off, [])

    def test_off_at_first_and_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(s.load_settings(path).tyre_wear)
            s.save_settings(path, s.Settings(tyre_wear=True))
            self.assertTrue(s.load_settings(path).tyre_wear)
            self.assertFalse(s.load_settings(path).nearby_tyre_wear)  # each its own
            path.write_text(json.dumps({'tyre_wear': True}))  # from before Nearby cars had its own: as it was
            self.assertTrue(s.load_settings(path).nearby_tyre_wear)
            path.write_text(json.dumps({'tyre_wear': 'yes'}))
            self.assertFalse(s.load_settings(path).tyre_wear)


if __name__ == '__main__':
    unittest.main()
