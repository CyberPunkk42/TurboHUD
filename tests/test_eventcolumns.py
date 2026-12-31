"""The Arena standings' event columns (core.eventcolumns): what each kind of event shows, in the full and the narrow view."""

import unittest
from pathlib import Path

from turbohud.core import eventcolumns as ec
from turbohud.core import hud, race
from turbohud.core import settings as s
from turbohud.core.eventpoints import RANKINGS, EventScore
from turbohud.core.preview import preview_sections

FULL = ('flag', 'points', ec.EVENT)
NARROW = (ec.EVENT_FIRST,)


def car(name, place, counts, local=False):
    return race.PlayerState(
        name, 0, 0, (), local=local, event_score=EventScore(place, counts=counts) if place else None
    )


def rows_of(*counts, columns=FULL, **more):
    cars = [car(f'Driver{i}', i, one) for i, one in enumerate(counts, 1)]
    return race.lap_times_rows(cars, columns=columns, **more)


class CellTests(unittest.TestCase):
    def test_what_each_kind_of_event_shows(self):
        count = ec.EventCounts
        for counts, heads, texts in (
            (count('soccer', 3, 1), ('Goals', 'Assists'), ('3', '1')),
            (count('hill', 625_400, 2), ('On hill', 'Wrecks'), ('1:02', '2')),
            (count('tag', 4, 1), ('Tagged', 'State'), ('4', 'IT')),
            (count('tag', 0, 0), ('Tagged', 'State'), ('0', 'free')),
            (count('sumo', 2, 0), ('Wrecks', 'Out'), ('2', 'in')),
            (count('sumo', 1, 450_000, out=True), ('Wrecks', 'Out'), ('1', '0:45')),
            (count('deathmatch', 5, 9), ('Wrecks', 'Hits'), ('5', '9')),
            (count('teamdeathmatch', 5, 9), ('Wrecks', 'Hits'), ('5', '9')),
            (count('ctf', 2, 1), ('Flags', 'Wrecks'), ('2', '1')),
            (count('infiltration', 2, 1), ('Infiltr.', 'Wrecks'), ('2', '1')),
            (count('collector', 7, 0), ('Items', 'Time'), ('7', '-')),
            (count('collector', 7, 610_000), ('Items', 'Time'), ('7', '1:01')),
        ):
            with self.subTest(kind=counts.kind, texts=texts):
                rows = rows_of(counts)
                self.assertEqual((rows[0].middle, rows[0].right), heads)
                self.assertEqual((rows[1].middle, rows[1].right), texts)

    def test_every_kind_with_a_ranking_has_columns(self):
        self.assertEqual(set(ec.COLUMNS), set(RANKINGS))

    def test_a_number_not_read_is_a_dash(self):
        for kind in ec.COLUMNS:
            with self.subTest(kind=kind):
                one, two = ec.cells(ec.EventCounts(kind))
                self.assertEqual((one[0], two[0]), ('-', 'in' if kind == 'sumo' else '-'))


class RowTests(unittest.TestCase):
    def test_a_deathmatch_has_the_health_too_and_who_is_out_is_dimmed(self):
        full = ec.EventCounts('deathmatch', 2, 4, health=0.5)
        gone = ec.EventCounts('deathmatch', 1, 2, health=0.0, out=True)
        rows = rows_of(full, gone)
        self.assertEqual([row.lead for row in rows], ['Health', '50%', 'OUT'])
        self.assertEqual([row.color for row in rows[1:]], ['text', ec.OUT_COLOUR])
        mine = race.lap_times_rows([car('Me', 1, gone, local=True)], columns=FULL, leader_row=False)
        self.assertEqual(mine[1].color, 'accent')  # your own row stays yours
        self.assertEqual([row.lead for row in rows_of(ec.EventCounts('deathmatch', 2, 4))], ['', ''])

    def test_the_narrow_view_has_only_the_first(self):
        rows = rows_of(ec.EventCounts('deathmatch', 2, 4, health=0.5), columns=NARROW)
        self.assertEqual(
            [(row.lead, row.middle, row.right) for row in rows], [('', 'Wrecks', ''), ('', '2', '')]
        )

    def test_on_the_hill_and_it_stand_out(self):
        self.assertEqual(rows_of(ec.EventCounts('hill', 5, 0, lit=True))[1].middle_color, 'ahead')
        self.assertEqual(rows_of(ec.EventCounts('tag', 5, 1))[1].right_color, ec.IT_COLOUR)

    def test_a_driver_who_left_says_so_in_the_last_column(self):
        for columns, place in ((FULL, 'right'), (NARROW, 'middle')):
            with self.subTest(columns=columns):
                row = rows_of(ec.EventCounts('soccer', 1, 1), columns=columns, retired={'Driver1': 'DNF'})[1]
                self.assertEqual(getattr(row, place), 'DNF')

    def test_a_driver_not_in_the_ranking_has_dashes(self):
        rows = race.lap_times_rows(
            [car('Ada', 1, ec.EventCounts('soccer', 1, 0)), car('Bo', 0, None)], columns=FULL
        )
        self.assertEqual((rows[2].middle, rows[2].right), ('-', '-'))

    def test_a_race_keeps_its_own_columns(self):
        rows = race.lap_times_rows([car('Ada', 0, None)])
        self.assertEqual((rows[0].middle, rows[0].right, rows[0].lead), ('Best', 'Last', 'Gap'))


class ColumnChoiceTests(unittest.TestCase):
    def test_on_where_a_laps_number_was_and_off_stays_off(self):
        self.assertEqual(s.arena_columns(('flag', 'best')), ('flag', ec.EVENT))
        self.assertEqual(s.arena_columns(('gap',)), (ec.EVENT,))
        self.assertEqual(s.arena_columns(('flag', 'tyre')), ('flag', 'tyre'))
        self.assertEqual(s.arena_columns(('flag', ec.EVENT)), ('flag', ec.EVENT))
        start = s.Settings()
        arena = s.standings_options(start, s.ARENA_STANDINGS)
        self.assertIn(ec.EVENT, arena.lap_columns)
        off = tuple(column for column in arena.lap_columns if column != ec.EVENT)
        off = s.with_standings_options(start, s.ARENA_STANDINGS, lap_columns=off)
        self.assertNotIn(ec.EVENT, s.standings_options(off, s.ARENA_STANDINGS).lap_columns)
        self.assertNotIn(ec.EVENT, s.standings_options(start, s.RACE_STANDINGS).lap_columns)

    def test_the_narrow_view_asks_for_the_first_only(self):
        narrow = s.with_standings_options(s.Settings(), s.ARENA_STANDINGS, standings_narrow=True)
        self.assertEqual(
            s.standings_columns(s.standings_options(narrow, s.ARENA_STANDINGS)), (ec.EVENT_FIRST,)
        )

    def test_a_layout_without_columns_gets_them_too(self):
        place = s.SectionPlace(1, 2, 300, 400)
        got = s.preset_places({name: place for name in s.STANDINGS}, s.STANDINGS, [(0, 0, 1920, 1080)])
        self.assertIn(ec.EVENT, got[s.ARENA_STANDINGS].columns)
        self.assertNotIn(ec.EVENT, got[s.RACE_STANDINGS].columns)


class RoomTests(unittest.TestCase):
    base = next(section for section in hud.RACE_SECTIONS if section.name == 'arenatimes')

    def test_the_health_gets_room_only_in_a_deathmatch(self):
        room = race.StandingsRoom()
        cars = [car('Ada', 1, ec.EventCounts('deathmatch', 1, 1, health=1.0))]
        self.assertIn('health', race.standings_facts(cars, cars))
        room.seen(race.standings_facts(cars, cars))
        self.assertIn('health', room.used(FULL))
        self.assertEqual(room.used(NARROW), {'event'})  # a box of names alone, from before, is fitted to it
        self.assertEqual(room.used(('flag', 'best')) & {'event', 'health'}, set())  # a race's list
        for used, lead in ((frozenset(), ''), (frozenset({'health'}), 'Health')):
            made = race.standings_section(self.base, FULL, used=used, leader=False)
            self.assertEqual(made.samples[0][0].lead, lead)

    def test_the_box_has_room_for_every_event_in_every_font(self):
        """Which heading is the widest differs by font: a name was cut in Sumo on Linux (2026-12-31)."""
        from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF
        from PySide6.QtWidgets import QApplication

        self.app = QApplication.instance() or QApplication([])
        made = race.standings_section(self.base, FULL, used=frozenset(), leader=False)
        room = made.samples[0][:3]  # what sets the width, also in a list of two drivers
        files = sorted((Path(__file__).parents[1] / 'assets' / 'fonts').rglob('*.ttf'))
        self.assertTrue(files)
        for file in files:
            for family in QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(file))):
                font = QFont(family)
                font.setPixelSize(40)
                font.setBold(True)
                measure = QFontMetricsF(font).horizontalAdvance
                for at, field in enumerate(('middle', 'right')):
                    widest = max(measure(getattr(row, field)) for row in room)
                    for text in ('00:00', *(heads[at] for heads, _fields in ec.COLUMNS.values())):
                        with self.subTest(family=family, text=text):
                            self.assertLessEqual(measure(text), widest)

    def test_the_narrow_view_is_narrower(self):
        def width(columns):
            made = race.standings_section(self.base, columns, used=frozenset(), leader=False)
            return sum(len(getattr(made.samples[0][0], part)) for part in ('lead', 'middle', 'right'))

        self.assertLess(width(NARROW), width(FULL))


class PreviewTests(unittest.TestCase):
    def test_move_mode_shows_them_filled_in(self):
        rows = preview_sections(columns=FULL)['laptimes']
        self.assertEqual((rows[0].middle, rows[0].right), ('Goals', 'Assists'))
        self.assertEqual(rows[-1].lead, '')
        self.assertIn('3', [row.middle for row in rows])

    def test_the_races_preview_has_its_laps(self):
        rows = preview_sections(columns=s.Settings().lap_columns)['laptimes']
        self.assertEqual((rows[0].middle, rows[0].right), ('Best', 'Last'))


if __name__ == '__main__':
    unittest.main()
