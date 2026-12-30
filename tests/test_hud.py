import itertools
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from typing import ClassVar

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from turbohud.core import hud, race


class ClockTests(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(hud.clock(0), '0:00')
        self.assertEqual(hud.clock(83.9), '1:23')
        self.assertEqual(hud.clock(600), '10:00')


def measure(text, size):
    """A stand-in for Qt's text width: every letter 0.6 of the font size wide."""
    return len(text) * size * 0.6


class CentredTextTests(unittest.TestCase):
    ROW: ClassVar = [hud.Row('123 km/h', 'medium')]  # 20 px at scale 1, baseline at 34

    def place(self, size, rows=None, least_left=0, scale=1.0):
        return hud.centred_text(size, rows or self.ROW, scale, measure, lambda font: font * 0.7, least_left)

    def test_the_text_is_centred_both_ways(self):
        # 96 wide and 28 of margins: 124; from 20 (the cap height's top) to 34 (the baseline).
        self.assertEqual(self.place((324, 100)), (100, 23))

    def test_it_stays_centred_when_shrunk(self):
        left, down = self.place((324, 30), scale=0.5)  # 10 px, margins of 7
        self.assertEqual(left, (324 - (48 + 14)) // 2)
        self.assertEqual(down, 15 - 13)  # from 10 to 17: its middle is 13.5, rounded evenly

    def test_digits_do_not_move_it(self):
        def proportional(text, size):
            return sum(0.2 if letter == '1' else 0.6 for letter in text) * size

        places = {
            hud.centred_text((300, 60), [hud.Row(text, 'medium')], 1.0, proportional, lambda _size: 14, 0)
            for text in ('111 km/h', '123 km/h', '888 km/h')
        }
        self.assertEqual(len(places), 1)

    def test_it_stays_clear_of_what_is_at_the_side(self):
        self.assertEqual(self.place((100, 60), least_left=28)[0], 28)


def ink(_text, size):
    """A stand-in for Qt's letters: as tall as 0.7 of the font size, nothing below."""
    return size * 0.7, 0


class SteadySizeTests(unittest.TestCase):
    SECTIONS: ClassVar = {section.name: section for section in hud.RACE_SECTIONS}

    @staticmethod
    def proportional(text, size):
        return sum(0.3 if letter == '1' else 0.6 for letter in text) * size

    def scale_of(self, name, text, box, style='medium'):
        section = self.SECTIONS[name]
        normal = hud.tight_height(section, 1.0, ink)
        return hud.drawn_scale(section, box, [hud.Row(text, style)], normal, 1.0, ink, self.proportional)

    def test_digits_do_not_change_the_text_size(self):
        for name, style, first, second in (
            ('current', 'big', '1:11.1', '8:88.8'),
            ('delta', 'medium', '+1.111 vs best', '+8.888 vs best'),
        ):
            normal = hud.tight_height(self.SECTIONS[name], 1.0, ink)
            for box in ((120, 200), (200, 60), (300, normal * 3)):
                with self.subTest(section=name, box=box):
                    self.assertEqual(
                        self.scale_of(name, first, box, style), self.scale_of(name, second, box, style)
                    )

    def test_short_text_is_not_larger_than_the_usual_text(self):
        box = (300, 90)
        self.assertEqual(
            self.scale_of('times', 'Last -   Best -', box),
            self.scale_of('times', 'Last 1:23.456   Best 1:22.000', box),
        )

    def test_longer_text_than_usual_still_fits(self):
        section = self.SECTIONS['delta']
        row = hud.Row('Something much longer than the usual text of this section', 'medium')
        scale = self.scale_of('delta', row.text, (200, 90))
        self.assertLessEqual(hud.content_size([row], scale, self.proportional)[0], 200)
        self.assertIs(section, self.SECTIONS['delta'])

    def test_no_rows_measure_nothing(self):
        self.assertEqual(hud.widest_rows(self.SECTIONS['delta'], [], 1.0, self.proportional), [])

    def test_every_column_counts_as_steady(self):
        row = hud.Row('1', 'small', tail='2', middle='3', right='4', before='5', tag='T6')
        steady = hud.steady_rows([row])[0]
        self.assertEqual((steady.before, steady.tag), ('0', 'T0'))
        self.assertEqual((steady.text, steady.tail, steady.middle, steady.right), ('0', '0', '0', '0'))


class TagColumnTests(unittest.TestCase):
    """The clan tag column in the lap times (asked for by the user on 2026-11-11)."""

    @staticmethod
    def measure(text, size):
        return len(text) * size

    def lines(self, *rows):
        return hud._content(list(rows), hud.Sizes.for_scale(1.0))[0]

    def test_it_starts_a_gap_before_the_widest_lap_column_and_lines_up_on_the_left(self):
        lines = self.lines(
            hud.Row('A', 'small', middle='1:23', right='0:12', before='L12', tag='FTR'),
            hud.Row('B', 'small', middle='1:23', right='0:12', before='L3', tag='ABCDE'),
            hud.Row('C', 'small', middle='1:23', right='0:12', before='L3'),
        )
        size = lines[0].size
        gap = hud.COLUMN_GAP * size
        self.assertEqual(hud.tag_left(lines, 400, self.measure), 400 - 3 * size - gap - 5 * size)
        self.assertIsNone(hud.tag_left(self.lines(hud.Row('A', 'small', before='L1')), 400, self.measure))

    def test_the_dropped_reserve_is_made_once_and_stays_right(self):
        # Made once for the same reserve (asked for by the user on 2026-12-08: drawing time), never handed out
        # to be changed, and made anew where the columns dropped change.
        reserve = self.lines(hud.Row('Name', 'small', middle='PIT 00.0s', tag='PROAM', overall='P20'))
        plain = self.lines(hud.Row('Ann', 'small', middle='1:23.456'))
        first = hud.unused_dropped(plain, reserve)
        first.clear()  # a caller's list: the kept one is not touched
        again = hud.unused_dropped(plain, reserve)
        self.assertEqual((again[0].tag, again[0].overall), ('', ''))
        tagged = self.lines(hud.Row('Ann', 'small', middle='1:23.456', tag='FTR'))
        self.assertEqual((hud.unused_dropped(tagged, reserve)[0].tag, again[0].overall), ('PROAM', ''))
        self.assertEqual(hud.unused_dropped(plain, list(reserve))[0].tag, '')  # another reserve: made for it

    def test_room_for_columns_the_race_does_not_have_goes(self):
        # No classes and no tags in this race: their room goes to the box's right edge, not
        # between the names and the laps (asked for by the user on 2026-11-15).
        reserve = self.lines(
            hud.Row('Name', 'small', middle='PIT 00.0s', before='L99', tag='PROAM', overall='P20')
        )
        plain = self.lines(hud.Row('Ann', 'small', middle='1:23.456', before='L3'))
        kept = hud.unused_dropped(plain, reserve)[0]
        self.assertEqual((kept.tag, kept.overall), ('', ''))
        self.assertEqual((kept.before, kept.middle), ('L99', 'PIT 00.0s'))  # a pit stop moves nothing
        tagged = self.lines(hud.Row('Ann', 'small', middle='1:23.456', before='L3', tag='FTR'))
        self.assertEqual(hud.unused_dropped(tagged, reserve)[0].tag, 'PROAM')
        self.assertLess(
            hud.lines_width(plain + hud.unused_dropped(plain, reserve), self.measure),
            hud.lines_width(plain + reserve, self.measure),
        )

    def test_it_counts_towards_the_width(self):
        plain = self.lines(hud.Row('A', 'small', middle='1:23', right='0:12', before='L12'))
        tagged = self.lines(hud.Row('A', 'small', middle='1:23', right='0:12', before='L12', tag='FTR'))
        size = plain[0].size
        self.assertAlmostEqual(
            hud.lines_width(tagged, self.measure) - hud.lines_width(plain, self.measure),
            3 * size + hud.COLUMN_GAP * size,
        )


class BeforeColumnTests(unittest.TestCase):
    @staticmethod
    def measure(text, size):
        return len(text) * size

    def lines(self, *rows):
        return hud._content(list(rows), hud.Sizes.for_scale(1.0))[0]

    def test_it_ends_a_gap_before_the_widest_middle_column(self):
        lines = self.lines(
            hud.Row('A', 'small', middle='1:23.456', before='L3'),
            hud.Row('B', 'small', middle='-', before='L12'),
        )
        size = lines[0].size
        self.assertEqual(hud.before_right(lines, 500, self.measure), 500 - 8 * size - hud.COLUMN_GAP * size)

    def test_it_counts_towards_the_width(self):
        plain = self.lines(hud.Row('A', 'small', middle='1:23', right='0:12'))
        lap = self.lines(hud.Row('A', 'small', middle='1:23', right='0:12', before='L12'))
        size = plain[0].size
        extra = 3 * size + hud.COLUMN_GAP * size
        self.assertAlmostEqual(
            hud.lines_width(lap, self.measure), hud.lines_width(plain, self.measure) + extra
        )
        self.assertAlmostEqual(
            hud.line_width(lap[0], self.measure), hud.line_width(plain[0], self.measure) + extra
        )


class DeltaBarPlaceTests(unittest.TestCase):
    def test_it_goes_below_the_blue_flag(self):
        sections = {section.name: section for section in hud.RACE_SECTIONS}
        screen = (0, 0, 1000, 1000)
        flag = hud.drawing_place(sections['blueflag'], sections['blueflag'].bar, screen)
        bar = hud.drawing_place(sections['deltabar'], (360, 36), screen)
        self.assertGreater(bar[1], flag[1] + flag[3])


class SectorBarTests(unittest.TestCase):
    def test_equal_bars_side_by_side_across_the_level_bars_room(self):
        whole = hud.level_bar(300, 40, 1.0, 0.0, '')
        for count in (1, 2, 3, 10, 63):
            with self.subTest(count=count):
                bars = hud.sector_bars(300, 40, 1.0, count)
                self.assertEqual(len(bars), count)
                self.assertEqual(bars[0].x, whole.x)
                self.assertLessEqual(bars[-1].x + bars[-1].width, whole.x + whole.width)
                self.assertGreaterEqual(bars[-1].x + bars[-1].width, whole.x + whole.width - 1)
                self.assertLessEqual(max(b.width for b in bars) - min(b.width for b in bars), 1)
                self.assertTrue(all(a.x + a.width < b.x for a, b in itertools.pairwise(bars)))

    def test_a_section_saved_before_the_bars_keeps_its_text_size(self):
        times = next(section for section in hud.RACE_SECTIONS if section.name == 'times')
        ink = lambda _text, size: (size * 0.7, 0)
        old = hud.tight_height(hud.replace(times, level=False, sectors=False), 1.0, ink)
        x, y, width, height = hud.sector_bar_place(times, (5, 6, 300, old * 2), 1.0, ink)
        self.assertEqual((x, y, width), (5, 6, 300))
        self.assertEqual(height, 2 * hud.tight_height(times, 1.0, ink))
        fuel = next(section for section in hud.RACE_SECTIONS if section.name == 'fuel')
        self.assertEqual(hud.sector_bar_place(fuel, (5, 6, 300, 40), 1.0, ink), (5, 6, 300, 40))


class TintTests(unittest.TestCase):
    def test_text_sections_and_the_track_map_have_a_tint(self):
        tinted = {section.name for section in hud.RACE_SECTIONS if hud.has_tint(section)}
        self.assertIn('trackmap', tinted)
        self.assertIn('fuel', tinted)
        self.assertIn('radar', tinted)  # its Cockpit face, since 2026-12-12
        self.assertTrue({'blueflag', 'deltabar'}.isdisjoint(tinted))
        radar = next(s for s in hud.RACE_SECTIONS if s.name == 'radar')
        self.assertFalse(hud.default_tint(radar))  # its face off at first (a player, 2026-12-12)
        self.assertTrue(hud.default_tint(radar, backdrop=True))  # the global Tint turns it on

    def test_the_map_starts_with_its_square_and_text_follows_the_option(self):
        sections = {section.name: section for section in hud.RACE_SECTIONS}
        self.assertTrue(hud.default_tint(sections['trackmap']))
        self.assertTrue(hud.default_tint(sections['trackmap'], backdrop=False))
        self.assertFalse(hud.default_tint(sections['fuel']))
        self.assertTrue(hud.default_tint(sections['fuel'], backdrop=True))


class DesignFrameTests(unittest.TestCase):
    """On the design screen the sections stay in its frame (asked for by the user on 2026-11-20)."""

    FRAME = (100, 50, 800, 450)

    def test_a_box_moved_the_least_into_the_frame(self):
        self.assertEqual(hud.inside((50, 60, 100, 40), self.FRAME), (100, 60, 100, 40))  # out at the left
        self.assertEqual(hud.inside((850, 480, 100, 40), self.FRAME), (800, 460, 100, 40))  # bottom right
        self.assertEqual(hud.inside((300, 200, 100, 40), self.FRAME), (300, 200, 100, 40))  # in: stays
        self.assertEqual(
            hud.inside((300, 200, 900, 40), self.FRAME), (100, 200, 900, 40)
        )  # wider: at the left

    def test_a_group_goes_back_as_one(self):
        boxes = {'lap': (850, 100, 100, 40), 'fuel': (950, 100, 100, 40), 'radar': (300, 300, 50, 50)}
        groups = {'lap': 'A', 'fuel': 'A', 'radar': ''}
        moves = hud.back_in_frame(boxes, groups, self.FRAME)
        self.assertEqual(moves, {'lap': (700, 100, 100, 40), 'fuel': (800, 100, 100, 40)})  # its shape kept

    def test_a_section_on_its_own_alone(self):
        boxes = {'lap': (20, 100, 100, 40), 'fuel': (950, 100, 100, 40)}
        moves = hud.back_in_frame(boxes, {}, self.FRAME)
        self.assertEqual(moves, {'lap': (100, 100, 100, 40), 'fuel': (800, 100, 100, 40)})

    def test_not_while_one_of_its_group_is_dragged(self):
        boxes = {'lap': (850, 100, 100, 40), 'fuel': (950, 100, 100, 40), 'speed': (20, 100, 100, 40)}
        groups = {'lap': 'A', 'fuel': 'A'}
        moves = hud.back_in_frame(boxes, groups, self.FRAME, movable=lambda name: name != 'fuel')
        self.assertEqual(moves, {'speed': (100, 100, 100, 40)})


class JoinedGroupTests(unittest.TestCase):
    """Group selected (asked for by the user on 2026-12-11): which group the sections selected go in."""

    LETTERS = ('A', 'B', 'C')

    def test_a_free_letter_when_none_is_in_a_group(self):
        groups = {'lap': 'A', 'fuel': '', 'speed': '', 'tires': ''}
        self.assertEqual(hud.joined_group(['fuel', 'speed'], groups, self.LETTERS), 'B')

    def test_the_others_join_the_group_of_the_first_in_one(self):
        groups = {'lap': '', 'fuel': 'C', 'speed': 'B'}
        self.assertEqual(hud.joined_group(['lap', 'speed', 'fuel'], groups, self.LETTERS), 'B')

    def test_none_when_every_letter_is_taken(self):
        groups = {'lap': 'A', 'fuel': 'B', 'speed': 'C', 'tires': '', 'clock': ''}
        self.assertIsNone(hud.joined_group(['tires', 'clock'], groups, self.LETTERS))


class GridScreenTests(unittest.TestCase):
    WIDE, ABOVE = (0, 0, 5120, 1440), (1280, -1440, 2560, 1440)

    def test_without_sections_the_main_screen(self):
        wide, above = self.WIDE, self.ABOVE
        self.assertEqual(hud.grid_screen([wide, above], primary=above), above)  # the system's main one
        self.assertEqual(hud.grid_screen([above, wide]), wide)  # none known: the largest
        self.assertEqual(hud.grid_screen([above, wide], primary=(9, 9, 9, 9)), wide)  # not a screen
        self.assertIsNone(hud.grid_screen([]))

    def test_the_screen_the_sections_are_on(self):
        # Wayland: Qt calls the monitor above the main one, as Hyprland named it first.
        wide, above = self.WIDE, self.ABOVE
        sections = [(2165, 0, 799, 68), (3557, 5, 434, 49), (1580, 1110, 523, 275)]
        self.assertEqual(hud.grid_screen([above, wide], sections, primary=above), wide)
        self.assertEqual(hud.grid_screen([above, wide], [(1300, -1400, 200, 50)], primary=wide), above)

    def test_a_tie_goes_to_the_main_screen_then_the_larger(self):
        wide, above = self.WIDE, self.ABOVE
        sections = [(10, 10, 100, 50), (1300, -1400, 100, 50)]
        self.assertEqual(hud.grid_screen([wide, above], sections, primary=above), above)
        self.assertEqual(hud.grid_screen([above, wide], sections), wide)

    def test_sections_off_every_screen_do_not_count(self):
        wide, above = self.WIDE, self.ABOVE
        self.assertEqual(hud.grid_screen([wide, above], [(9000, 9000, 10, 10)], primary=above), above)


class SettledTests(unittest.TestCase):
    def test_a_box_dragged_is_left_alone_until_let_go(self):
        settled = hud.Settled(0.3)
        box = (10, 20, 300, 250)
        self.assertFalse(settled.still('deathmatch', box, False, 1.0))  # just seen
        self.assertTrue(settled.still('deathmatch', box, False, 1.3))
        self.assertFalse(settled.still('deathmatch', box, True, 1.4))  # taken with the mouse
        moved = (60, 20, 300, 250)
        self.assertFalse(settled.still('deathmatch', moved, False, 1.5))
        self.assertFalse(settled.still('deathmatch', moved, False, 1.7))
        self.assertTrue(settled.still('deathmatch', moved, False, 1.81))
        self.assertFalse(settled.still('sumo', moved, False, 1.81))  # each on its own


class PanelCategoryTests(unittest.TestCase):
    def test_every_race_section_comes_under_one_heading_in_order(self):
        found = hud.panel_categories(hud.RACE_SECTIONS)
        self.assertEqual(
            [heading for heading, _sections in found],
            [
                'Timing',
                'Car',
                'Race',
                'While watching',
                'Every arena event',
                'Team events',
                'Rockets',
                'Capture the flag',
                'King of the hill',
                'Sumo',
                'Deathmatch',
                'Tag',
                'Soccer',
                'Other',
            ],
        )
        names = [section.name for _heading, sections in found for section in sections]
        self.assertEqual(sorted(names), sorted(section.name for section in hud.RACE_SECTIONS))
        self.assertEqual([s.name for s in dict(found)['Team events']], ['teams'])
        self.assertEqual(
            [s.name for s in found[0][1]], ['lap', 'current', 'delta', 'deltabar', 'times', 'laptimes']
        )

    def test_one_heading_alone_is_no_heading(self):
        self.assertEqual([heading for heading, _s in hud.panel_categories(hud.CLOCK_SECTIONS)], [''])

    def test_a_section_not_named_comes_last(self):
        new = hud.Section('newthing', 'New thing', ())
        self.assertEqual(hud.panel_categories([*hud.RACE_SECTIONS, new])[-1][1][-1], new)


class TextCanCentreTests(unittest.TestCase):
    def test_sections_with_plain_text_can(self):
        can = {section.name for section in hud.RACE_SECTIONS if hud.text_can_centre(section)}
        self.assertEqual(
            can,
            {
                'lap',
                'current',
                'delta',
                'times',
                'fuel',
                'fuelfinish',
                'tires',
                'health',
                'carstatus',
                'draft',
                'localtime',
                'yellowflag',
                'shortcut',
            },
        )

    def test_digits_do_not_change_what_is_measured(self):
        self.assertEqual(hud.steady_text('Fuel 81.9%'), hud.steady_text('Fuel 00.0%'))

    def test_signs_do_not_change_what_is_measured(self):
        self.assertEqual(hud.steady_text('-1.5'), hud.steady_text('+1.5'))
        self.assertEqual(hud.steady_text('\u22121.5'), hud.steady_text('+1.5'))


class SlotTests(unittest.TestCase):
    def test_a_slot_counts_for_the_width_whatever_the_text(self):
        one = hud.content_size([hud.Row('+1.111', 'medium', tail=' vs best', slot='+00.000')], 1.0, measure)
        two = hud.content_size([hud.Row('+10.250', 'medium', tail=' vs best', slot='+00.000')], 1.0, measure)
        self.assertEqual(one, two)

    def test_the_slot_reaches_the_lines(self):
        line = hud.hud_lines([hud.Row('1', 'medium', slot='00')])[0]
        self.assertEqual(line.slot, '00')


class TightBoxTests(unittest.TestCase):
    TIME: ClassVar = next(section for section in hud.RACE_SECTIONS if section.name == 'localtime')
    FUEL: ClassVar = next(section for section in hud.RACE_SECTIONS if section.name == 'fuel')
    SPEED: ClassVar = next(section for section in hud.RACE_SECTIONS if section.name == 'speed')
    LAP: ClassVar = next(section for section in hud.RACE_SECTIONS if section.name == 'lap')

    def test_the_box_fits_closely_round_the_text(self):
        # A 20 px font: from 20 to 34, and 3 px of room at each edge.
        self.assertEqual(hud.ink_span(self.TIME, 1.0, ink), (20.0, 34))
        self.assertEqual(hud.tight_height(self.TIME, 1.0, ink), 20)

    def test_the_box_includes_the_level_bar(self):
        self.assertEqual(hud.ink_span(self.FUEL, 1.0, ink), (20.0, 49))

    def test_room_is_kept_for_letters_below_the_line_where_there_are_letters(self):
        def hanging(text, size):
            return size * 0.7, size * 0.2 if 'g' in text else 0

        self.assertEqual(hud.ink_span(self.TIME, 1.0, hanging)[1], 34)  # digits only
        self.assertEqual(hud.ink_span(self.LAP, 1.0, hanging)[1], 30 + 16 * 0.2)

    def test_rounding_cannot_make_a_long_list_stick_out(self):
        times = next(section for section in hud.RACE_SECTIONS if section.name == 'laptimes')
        normal = hud.tight_height(times, 1.0, ink)
        for share in (0.45, 0.6, 0.77, 1.3, 2.2):
            with self.subTest(share=share):
                height = round(normal * share)
                top, bottom = hud.ink_span(times, hud.fitted_scale(times, height, share, ink), ink)
                self.assertLessEqual(bottom - top + hud.FIT_ROOM, height)

    def test_text_wider_than_in_proportion_shrinks_to_its_box(self):
        def wide_when_small(text, size):
            return len(text) * size * (0.6 if size >= 20 else 0.9)

        times = next(section for section in hud.RACE_SECTIONS if section.name == 'times')
        rows = [hud.Row('Last 0:48.442   Best 0:48.442', 'medium')]
        scale = hud.fitted_scale(times, 100, 0.8, ink, 300, rows, wide_when_small)
        self.assertLess(scale, 0.8)
        self.assertLessEqual(hud.content_size(rows, scale, wide_when_small)[0], 300)

    def test_text_that_fits_its_width_keeps_its_scale(self):
        times = next(section for section in hud.RACE_SECTIONS if section.name == 'times')
        rows = [hud.Row('Last', 'medium')]
        self.assertEqual(hud.fitted_scale(times, 100, 1.0, ink, 900, rows, measure), 1.0)

    def test_the_pedal_bars_count_across(self):
        speed = next(section for section in hud.RACE_SECTIONS if section.name == 'speed')
        rows = [hud.Row('000 km/h', 'medium')]
        scale = hud.fitted_scale(speed, 100, 1.0, ink, 150, rows, measure)
        self.assertLessEqual(hud.content_size(rows, scale, measure)[0] + hud.pedal_space(scale), 150)

    def test_content_that_fits_keeps_its_scale(self):
        self.assertEqual(hud.fitted_scale(self.TIME, 100, 1.0, ink), 1.0)

    def test_the_content_is_centred_in_its_box(self):
        self.assertEqual(hud.content_shift(self.TIME, 20, 1.0, ink), -17)  # 3 px left above
        self.assertEqual(hud.content_shift(self.TIME, 54, 1.0, ink), 0)
        self.assertEqual(hud.content_shift(self.TIME, 10, 0.5, ink), -8)

    def test_a_saved_box_becomes_tight_with_the_text_as_it_was(self):
        # Local time at 2.5 times its old normal height of 62: a 50 px font, from 50 to 85.
        x, y, width, height = hud.tight_place(self.TIME, (100, 200, 300, 155), 1.0, ink)
        self.assertEqual((x, width, height), (100, 300, 50))
        self.assertEqual(height / hud.tight_height(self.TIME, 1.0, ink), 2.5)
        # It is drawn with 8 px left above the digits now: they stay where they were.
        drawn = 2.5
        top = hud.ink_span(self.TIME, drawn, ink)[0]
        self.assertEqual(top, 50.0)
        self.assertEqual(y + top + hud.content_shift(self.TIME, height, drawn, ink), 200 + top)

    def test_a_saved_speed_box_keeps_its_middle(self):
        x, y, width, height = hud.tight_place(self.SPEED, (100, 200, 300, 155), 1.0, ink)
        self.assertAlmostEqual(y + height / 2, 200 + 155 / 2, delta=1)
        self.assertEqual((x, width), (100, 300))

    def test_a_drawing_keeps_its_place(self):
        radar = next(section for section in hud.RACE_SECTIONS if section.name == 'radar')
        self.assertEqual(hud.tight_place(radar, (1, 2, 316, 316), 1.0, ink), (1, 2, 316, 316))


class NewSectionPlaceTests(unittest.TestCase):
    def test_new_sections_go_below_the_placed_ones(self):
        placed = {'lap': (2000, 100, 200, 40), 'delta': (2500, 900, 300, 60)}
        sizes = {'fuel': (220, 30), 'tires': (230, 30)}
        new = [s for s in hud.RACE_SECTIONS if s.name in sizes]
        places = hud.below(new, placed, sizes, gap=8)
        self.assertEqual(places['fuel'], (2000, 968, 220, 30))
        self.assertEqual(places['tires'], (2000, 1006, 230, 30))


class NewSectionsAtTheBottomTests(unittest.TestCase):
    def test_a_new_column_when_there_is_no_room_below(self):
        # As on the player's screen: the lowest section ends at y 1436 of a 1440 high screen.
        placed = {'lap': (1093, 5, 583, 120), 'fuel': (1445, 1357, 309, 79)}
        sizes = {'tires': (242, 63), 'speed': (121, 63)}
        new = [s for s in hud.RACE_SECTIONS if s.name in sizes]
        places = hud.below(new, placed, sizes, screens=[(0, 0, 5120, 1440)], gap=8)
        self.assertEqual(places['tires'], (1762, 5, 242, 63))
        self.assertEqual(places['speed'], (1762, 76, 121, 63))


class NewSectionsWithOthersOnAnotherMonitorTests(unittest.TestCase):
    def test_sections_on_another_monitor_do_not_count(self):
        # As the player had it: tires and speed on the upper monitor (y -1400).
        placed = {
            'lap': (1093, 5, 583, 120),
            'fuel': (1445, 1357, 309, 79),
            'tires': (1320, -1400, 242, 63),
            'speed': (1320, -1400, 121, 63),
        }
        screens = [(1280, -1440, 2560, 1440), (0, 0, 5120, 1440)]
        clock = [s for s in hud.RACE_SECTIONS if s.name == 'localtime']
        place = hud.below(clock, placed, {'localtime': (81, 62)}, screens=screens)['localtime']
        self.assertEqual(place, (1762, 5, 81, 62))  # main monitor, right of the others


class FirstLaunchTests(unittest.TestCase):
    SIZES: ClassVar[dict] = {s.name: (300, 50) for s in hud.RACE_SECTIONS}  # all in one column of 1000 px

    def test_one_column_at_the_left_centred_in_1080_without_overlap(self):
        places = hud.first_launch(hud.RACE_SECTIONS, self.SIZES)
        # Pit stop (2026-12-16), a tall box off at first, stands beside the column, last: the others stay put.
        self.assertGreater(places.pop('pitstop')[0], 40)
        # The Arena standings, shown in place of the Standings: at the same spot (2026-12-23).
        self.assertEqual(places.pop('arenatimes'), places['laptimes'])
        self.assertEqual(places.pop('flagfeed'), places['players'])  # off at first (2026-12-30)
        boxes = [places[s.name] for s in hud.RACE_SECTIONS if s.name in places]
        self.assertNotIn('blueflag', places)  # a bar: top centre instead
        self.assertNotIn('battle', places)  # a banner: below the race leader banner instead
        self.assertTrue(all(x == 40 for x, *_ in boxes))
        for (_, y1, _, h1), (_, y2, _, _) in itertools.pairwise(boxes):
            self.assertGreaterEqual(y2, y1 + h1)  # below, not overlapping
        top, bottom = boxes[0][1], boxes[-1][1] + boxes[-1][3]
        self.assertAlmostEqual(top - 40, 1040 - bottom, delta=1)  # centred
        self.assertLessEqual(bottom, 1080 - 40)

    def test_the_blue_flag_bar_goes_top_centre(self):
        blue = next(s for s in hud.RACE_SECTIONS if s.name == 'blueflag')
        size = hud.base_size(blue, 1.0, lambda text, size: len(text) * size)
        self.assertEqual(size, (280, 52))  # room for two rows (2026-12-15)
        self.assertEqual(hud.top_centre(size, (0, 0, 1920, 1080)), (820, 40, 280, 52))
        self.assertEqual(hud.top_centre(size, (100, -1440, 2560, 1440)), (1240, -1400, 280, 52))

    def test_the_radar_starts_centred_below_the_middle(self):
        radar = next(s for s in hud.RACE_SECTIONS if s.name == 'radar')
        self.assertNotIn('radar', hud.first_launch(hud.RACE_SECTIONS, self.SIZES))
        self.assertEqual(hud.drawing_place(radar, (160, 160), (0, 0, 1920, 1080)), (880, 648, 160, 160))

    def test_the_track_map_starts_at_the_right_half_way_down(self):
        track_map = next(s for s in hud.RACE_SECTIONS if s.name == 'trackmap')
        self.assertEqual(hud.base_size(track_map, 1.0, lambda text, size: 0), (240, 240))
        self.assertNotIn('trackmap', hud.first_launch(hud.RACE_SECTIONS, self.SIZES))
        place = hud.drawing_place(track_map, (240, 240), (0, 0, 1920, 1080))
        self.assertEqual(place, (1640, 420, 240, 240))

    def test_on_the_main_screen_from_its_corner(self):
        screens = [(1280, -1440, 2560, 1440), (0, 0, 5120, 1440)]  # the player's two monitors
        self.assertEqual(hud.main_screen(screens), (0, 0, 5120, 1440))
        moved = hud.first_launch(hud.RACE_SECTIONS, self.SIZES, origin=(1000, 200))
        plain = hud.first_launch(hud.RACE_SECTIONS, self.SIZES)
        self.assertEqual(moved['lap'][:2], (plain['lap'][0] + 1000, plain['lap'][1] + 200))

    def test_too_tall_for_one_column_starts_another(self):
        tall = {s.name: (300, 200) for s in hud.RACE_SECTIONS}
        places = hud.first_launch(hud.RACE_SECTIONS, tall)
        xs = sorted({x for x, *_ in places.values()})
        self.assertEqual(xs[:2], [40, 40 + 300 + 8])
        self.assertTrue(all(y + h <= 1040 for _x, y, _w, h in places.values()))


class HelpLinesTests(unittest.TestCase):
    def test_move_mode_says_how_to_finish(self):
        self.assertIn('Ctrl+Shift+L', hud.help_lines(shortcuts=True)[-1])
        without = ' '.join(hud.help_lines(shortcuts=False))
        self.assertIn('Lock', without)
        self.assertNotIn('Ctrl+Shift', without)  # no shortcut of the whole system

    def test_move_mode_names_ctrl_s(self):
        # Asked for by the user on 2026-12-09: a key inside TurboHUD, so with or without the system's shortcuts.
        for shortcuts in (True, False):
            self.assertIn('Ctrl+S', ' '.join(hud.help_lines(shortcuts=shortcuts)))


class HudLinesTests(unittest.TestCase):
    def test_session_rows(self):
        lines = hud.hud_lines(hud.session_rows(65))
        self.assertEqual([line.color for line in lines], ['text', 'accent'])
        self.assertEqual(lines[1].text, '1:05')

    def test_rows_use_their_style_and_colour(self):
        lines = hud.hud_lines([hud.Row('a', 'title'), hud.Row('b', 'medium', 'accent')])
        sizes = hud.Sizes.for_scale(1)
        self.assertEqual(
            [(line.size, line.color) for line in lines], [(sizes.title, 'text'), (sizes.medium, 'accent')]
        )

    def test_lines_go_down_and_grow_with_the_scale(self):
        normal = hud.hud_lines(hud.session_rows(0))
        double = hud.hud_lines(hud.session_rows(0), scale=2)
        self.assertLess(normal[0].baseline, normal[1].baseline)
        for one, two in zip(normal, double, strict=True):
            self.assertAlmostEqual(two.size, 2 * one.size, delta=1)
            self.assertAlmostEqual(two.baseline, 2 * one.baseline, delta=2)


class LocalTimeTests(unittest.TestCase):
    def test_hours_and_minutes_in_24_hours(self):
        import time

        self.assertEqual(
            hud.local_time_rows(time.struct_time((2026, 11, 1, 17, 5, 59, 6, 305, 0)))[0].text, '17:05'
        )
        self.assertEqual(
            hud.local_time_rows(time.struct_time((2026, 11, 1, 0, 0, 0, 6, 305, 0)))[0].text, '00:00'
        )

    def test_on_every_system(self):
        for layout in (hud.RACE_SECTIONS, hud.CLOCK_SECTIONS):
            self.assertIn('localtime', [section.name for section in layout])


class PedalBarTests(unittest.TestCase):
    def test_bars_are_as_tall_as_the_section_left_red_right_green(self):
        # The brake left and the throttle right, as the pedals are (asked for by the user on 2026-11-29).
        throttle, brake = hud.pedal_bars(200, 60, 1, throttle=1.0, brake=0.0)
        self.assertEqual((brake.x, brake.color, brake.fill), (4, 'behind', 0.0))
        self.assertEqual((throttle.x + throttle.width, throttle.color, throttle.fill), (196, 'ahead', 1.0))
        self.assertEqual(throttle.height, 60 - 8)

    def test_unknown_or_out_of_range_input_is_clamped(self):
        throttle, brake = hud.pedal_bars(200, 60, 1, throttle=None, brake=1.7)
        self.assertEqual((throttle.fill, brake.fill), (0.0, 1.0))

    def test_the_speed_section_makes_room_for_its_bars(self):
        speed = next(s for s in hud.RACE_SECTIONS if s.name == 'speed')
        self.assertTrue(speed.pedals)
        text_width = hud.content_size(speed.samples[0], 1, measure)[0]
        self.assertEqual(hud.base_size(speed, 1, measure)[0], text_width + hud.pedal_space(1))


class SectionTests(unittest.TestCase):
    def test_race_sections_have_distinct_names(self):
        names = [section.name for section in hud.EVERY_RACE_SECTION]
        self.assertEqual(
            names,
            [
                'lap',
                'current',
                'delta',
                'times',
                'fuel',
                'fuelfinish',
                'tires',
                'health',
                'carstatus',
                'draft',
                'speed',
                'localtime',
                'players',
                'points',
                'laptimes',
                'yellowflag',
                'shortcut',
                'pitstop',
                'leader',
                'fastest',
                'battle',
                'watched',
                'blueflag',
                'deltabar',
                'radar',
                'trackmap',
                'pedalgraph',
                'flagalert',
                'flagfeed',
                'teamscore',
                'hill',
                'sumo',
                'deathmatch',
                'tagevent',
                'soccer',
                'teams',
                'rocketpanel',
                'rocketdial',
                'rocketrack',
                'rocketbar',
                'crosshair',
                'pitchmap',
                'pitchclose',
                'arenamap',
                'lapline',
                'compass',
                'arenatimes',
                'arenawatched',
            ],
        )
        self.assertEqual(len(set(names)), len(names))

    def test_the_compass_is_built_but_not_offered_yet(self):
        # Asked for by the user on 2026-11-20: not for players for now.
        self.assertFalse(hud.COMPASS_AVAILABLE)
        self.assertIn('compass', {s.name for s in hud.EVERY_RACE_SECTION})
        self.assertNotIn('compass', {s.name for s in hud.RACE_SECTIONS})
        self.assertEqual(len(hud.RACE_SECTIONS), len(hud.EVERY_RACE_SECTION) - len(hud.HIDDEN_SECTIONS))

    def test_a_middle_column_lines_up_before_the_right_one(self):
        rows = [
            hud.Row('Driver', 'small', middle='Best', right='Lap'),
            hud.Row('1. Somebody', 'small', middle='1:23.456', right='0:12.3'),
        ]
        lines = hud.hud_lines(rows)
        size = lines[0].size
        gap = hud.COLUMN_GAP * size
        expected = (
            measure('1. Somebody', size) + gap + measure('1:23.456', size) + gap + measure('0:12.3', size)
        )
        self.assertEqual(hud.lines_width(lines, measure), expected)
        # The middle column ends one gap before the widest right column.
        self.assertEqual(hud.middle_right(lines, 500, 14, measure), 500 - 14 - measure('0:12.3', size) - gap)

    def test_content_size_fits_the_text(self):
        width, height = hud.content_size([hud.Row('0:00.0', 'big')], 1, measure)
        sizes = hud.Sizes.for_scale(1)
        self.assertEqual(width, round(6 * 40 * 0.6 + 2 * sizes.margin))
        self.assertGreater(height, sizes.big)

    def test_base_size_is_as_wide_as_the_usual_content_and_as_tall_as_the_tallest(self):
        lap = hud.RACE_SECTIONS[0]
        width, height = hud.base_size(lap, 1, measure)
        self.assertEqual(width, hud.content_size(lap.samples[0], 1, measure)[0])
        self.assertEqual(height, max(hud.content_size(rows, 1, measure)[1] for rows in lap.samples))

    def test_the_height_sets_the_text_size(self):
        self.assertEqual(hud.section_scale((500, 50), 50), 1.0)
        self.assertEqual(hud.section_scale((500, 150), 50), 3.0)
        # Wider alone changes nothing.
        self.assertEqual(hud.section_scale((900, 50), 50), 1.0)

    def test_text_shrinks_only_when_the_box_is_too_narrow_for_it(self):
        self.assertEqual(hud.section_scale((300, 100), 50, needed_width=100), 2.0)  # fits
        self.assertEqual(hud.section_scale((150, 100), 50, needed_width=100), 1.5)  # too narrow
        self.assertEqual(hud.section_scale((10, 5), 50), 0.3)  # never below 0.3

    def test_first_start_stacks_the_sections_where_the_hud_was(self):
        sizes = {'lap': (200, 40), 'current': (150, 60), 'delta': (180, 30), 'times': (300, 30)}
        places = hud.stacked(hud.RACE_SECTIONS[:4], 40, 40, sizes, gap=8)
        self.assertEqual(places['lap'], (40, 40, 200, 40))
        self.assertEqual(places['current'], (40, 88, 150, 60))
        self.assertEqual(places['times'][1], 40 + 40 + 8 + 60 + 8 + 30 + 8)


class CoreIsQtFreeTests(unittest.TestCase):
    def test_core_does_not_use_qt(self):
        for path in (ROOT / 'turbohud' / 'core').glob('*.py'):
            with self.subTest(path=path.name):
                self.assertNotIn('PySide6', path.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()


class GroupTintBoxTests(unittest.TestCase):
    """One box round each group's tinted sections (2026-11-15)."""

    def test_one_box_round_each_group(self):
        members = [('A', (100, 100, 200, 40)), ('A', (120, 200, 300, 40)), ('B', (600, 10, 50, 50))]
        self.assertEqual(hud.group_tint_boxes(members), {'A': (100, 100, 320, 140), 'B': (600, 10, 50, 50)})

    def test_a_section_in_no_group_keeps_its_own(self):
        self.assertEqual(hud.group_tint_boxes([('', (1, 2, 3, 4))]), {})


MOVER_GROUPS = {'lap': 'A', 'delta': 'A', 'speed': 'A', 'fuel': 'B', 'tires': ''}


class GroupMoverTests(unittest.TestCase):
    def look(self, mover, seen, now):
        return mover.follow(dict(seen), MOVER_GROUPS, now)

    def start(self):
        mover = hud.GroupMover()
        seen = {
            'lap': (10, 10, 100, 40),
            'delta': (10, 60, 100, 30),
            'speed': (10, 100, 100, 30),
            'fuel': (300, 10, 100, 30),
            'tires': (300, 60, 100, 30),
        }
        self.assertEqual(self.look(mover, seen, 0.0), {})  # first look: nothing to compare
        return mover, seen

    def test_dragging_one_moves_its_group_only(self):
        mover, seen = self.start()
        seen['delta'] = (60, 80, 100, 30)  # dragged 50 right, 20 down
        moves = self.look(mover, seen, 0.2)
        self.assertEqual(moves, {'lap': (60, 30, 100, 40), 'speed': (60, 120, 100, 30)})

    def test_the_followers_arriving_is_not_taken_for_a_drag(self):
        mover, seen = self.start()
        seen['delta'] = (60, 80, 100, 30)
        self.look(mover, seen, 0.2)
        seen.update(lap=(60, 30, 100, 40), speed=(61, 120, 100, 30))  # arrived (within a pixel)
        self.assertEqual(self.look(mover, seen, 0.4), {})
        self.assertEqual(mover.pending, {})

    def test_a_follower_on_its_way_is_not_a_drag_and_the_drag_goes_on(self):
        mover, seen = self.start()
        seen['delta'] = (60, 80, 100, 30)
        self.look(mover, seen, 0.2)
        seen['delta'] = (70, 80, 100, 30)  # still dragging; the others have not arrived yet
        moves = self.look(mover, seen, 0.4)
        self.assertEqual(moves, {'lap': (70, 30, 100, 40), 'speed': (70, 120, 100, 30)})

    def test_a_follower_that_never_arrives_is_taken_where_it_is(self):
        mover, seen = self.start()
        seen['delta'] = (60, 80, 100, 30)
        self.look(mover, seen, 0.2)
        self.assertEqual(self.look(mover, seen, 2.0), {})  # lap and speed stayed: no pull back
        self.assertEqual(mover.known['lap'], (10, 10, 100, 40))

    def test_an_ungrouped_section_moves_nobody(self):
        mover, seen = self.start()
        seen['tires'] = (400, 400, 100, 30)  # no group
        self.assertEqual(self.look(mover, seen, 0.2), {})

    def test_resizing_one_resizes_its_group_by_the_same_factors(self):
        mover, seen = self.start()
        seen['lap'] = (10, 10, 200, 80)  # twice as wide and as tall, at its corner
        self.assertEqual(
            self.look(mover, seen, 0.2), {'delta': (10, 60, 200, 60), 'speed': (10, 100, 200, 60)}
        )

    def test_the_followers_arriving_at_their_size_is_not_taken_for_a_resize(self):
        mover, seen = self.start()
        seen['lap'] = (10, 10, 200, 80)
        moves = self.look(mover, seen, 0.2)
        seen.update(moves)
        self.assertEqual(self.look(mover, seen, 0.4), {})
        self.assertEqual(mover.pending, {})
        self.assertEqual(mover.known['delta'], (10, 60, 200, 60))

    def test_a_follower_not_at_its_size_yet_is_still_on_its_way(self):
        mover, seen = self.start()
        seen['lap'] = (10, 10, 200, 80)
        self.look(mover, seen, 0.2)
        seen['delta'] = (10, 60, 110, 35)  # moved a little, not there: not a resize of its own
        self.assertEqual(self.look(mover, seen, 0.4), {})
        self.assertIn('delta', mover.pending)

    def test_sizes_come_from_the_start_of_a_resize_so_rounding_does_not_add_up(self):
        mover = hud.GroupMover()
        groups = {'a': 'A', 'b': 'A'}
        seen = {'a': (0, 0, 100, 100), 'b': (0, 200, 33, 33)}
        mover.follow(dict(seen), groups, 0.0)
        now = 0.0
        for height in range(101, 301):
            now += 0.2
            seen['a'] = (0, 0, 100, height)
            seen.update(mover.follow(dict(seen), groups, now))
        self.assertEqual(seen['b'][3], 99)
        self.assertEqual(seen['b'][2], 33)

    def test_a_new_resize_starts_from_the_sizes_at_that_time(self):
        mover, seen = self.start()
        seen['lap'] = (10, 10, 200, 80)
        seen.update(self.look(mover, seen, 0.2))
        self.look(mover, seen, 0.4)  # it stopped
        self.assertEqual(mover.resizing, {})
        seen['delta'] = (10, 60, 400, 60)  # now another one, twice as wide
        self.assertEqual(self.look(mover, seen, 0.6)['lap'], (10, 10, 400, 80))

    def test_two_sections_changing_at_once_move_nobody(self):
        mover, seen = self.start()
        seen['lap'] = (10, 10, 200, 80)
        seen['delta'] = (10, 60, 200, 60)
        self.assertEqual(self.look(mover, seen, 0.2), {})

    def test_dragging_keeps_the_sizes(self):
        mover, seen = self.start()
        seen['lap'] = (20, 20, 100, 40)
        self.assertEqual(self.look(mover, seen, 0.2)['delta'], (20, 70, 100, 30))


def size_measure(text, size):
    return len(text) * size * 0.6


class MatchSizesTests(unittest.TestCase):
    SECTIONS: ClassVar = {section.name: section for section in hud.RACE_SECTIONS}

    def match(self, **boxes):
        places = {self.SECTIONS[name]: box for name, box in boxes.items()}
        return hud.match_sizes(places, 1.0, size_measure, ink)

    def normal(self, name, share=1.0):
        section = self.SECTIONS[name]
        return (
            0,
            0,
            hud.base_size(section, 1.0, size_measure)[0],
            round(hud.tight_height(section, 1.0, ink) * share),
        )

    def font(self, name, box):
        section = self.SECTIONS[name]
        rows = list(section.samples[0])
        normal = hud.tight_height(section, 1.0, ink)
        return hud._first_font(
            section, hud.drawn_scale(section, box[2:], rows, normal, 1.0, ink, size_measure)
        )

    def test_every_section_gets_the_largest_font_and_one_width(self):
        boxes = {
            'localtime': self.normal('localtime', 3.0),
            'delta': self.normal('delta'),
            'fuel': self.normal('fuel'),
        }
        largest = self.font('localtime', boxes['localtime'])
        matched = self.match(**boxes)
        self.assertEqual({box[2] for box in matched.values()}, {max(box[2] for box in matched.values())})
        for name, box in matched.items():
            with self.subTest(section=name):
                self.assertEqual(self.font(name, box), largest)

    def test_rows_of_different_styles_get_the_same_font_size(self):
        matched = self.match(current=self.normal('current'), players=self.normal('players'))
        self.assertEqual(self.font('current', matched['current']), self.font('players', matched['players']))
        self.assertEqual(self.font('players', matched['players']), 40)

    def test_they_stay_where_they_are(self):
        matched = self.match(localtime=(5, 6, 100, 30), delta=(70, 80, 300, 30))
        self.assertEqual(matched['localtime'][:2], (5, 6))
        self.assertEqual(matched['delta'][:2], (70, 80))

    def test_matching_again_changes_nothing(self):
        once = self.match(localtime=self.normal('localtime', 2.0), speed=self.normal('speed'))
        again = self.match(**once)
        self.assertEqual(again, once)


class FrameTimesTests(unittest.TestCase):
    def setUp(self):
        self.now, self.lines = 0.0, []
        self.frames = hud.FrameTimes(lambda: self.now, lambda text, *args: self.lines.append(text % args))

    def run_frames(self, gap, count, worked=0.005, drawn=0.01):
        for _ in range(count):
            self.frames.frame(worked, drawn)
            self.now += gap

    def test_it_says_how_the_frames_came_every_so_often(self):
        self.run_frames(0.05, 601)
        self.assertEqual(len(self.lines), 1)
        self.assertIn('50 ms apart', self.lines[0])
        self.assertIn('content 10% and drawing 20%', self.lines[0])

    def test_it_counts_the_frames_with_no_new_read(self):
        for fresh in (True, False, True, False, False):
            self.frames.frame(0.0, 0.0, fresh)
            self.now += 0.05
        self.frames.flush()
        self.assertIn('3 with no new read', self.lines[0])

    def test_a_late_frame_shows_as_the_slowest(self):
        self.run_frames(0.05, 10)
        self.now += 0.2
        self.run_frames(0.05, 3)
        self.frames.flush()
        self.assertIn('slow frame: 250 ms after the last', self.lines[0])  # logged at once too
        self.assertIn('slowest 250 ms', self.lines[-1])

    def test_no_line_without_frames_and_after_the_race_it_starts_afresh(self):
        self.frames.flush()
        self.assertEqual(self.lines, [])
        self.run_frames(0.05, 3)
        self.frames.flush()
        self.frames.flush()
        self.assertEqual(len(self.lines), 1)


class FramePacerTests(unittest.TestCase):
    def setUp(self):
        self.pacer = hud.FramePacer()

    def test_a_race_draws_once_for_each_read(self):
        self.assertEqual(self.pacer.due(1.0, True, 1.00), (True, True))
        self.assertEqual(self.pacer.due(1.0, True, 1.05), (False, False))
        self.assertEqual(self.pacer.due(1.052, True, 1.053), (True, True))
        self.assertEqual(self.pacer.due(1.052, True, 1.054), (False, False))

    def test_a_read_slower_than_the_frames_gives_no_frame_without_it(self):
        drawn = 0
        reads = [i * 0.052 for i in range(100)]
        for read_at in reads:
            for now in (read_at, read_at + 0.02, read_at + 0.04):  # the timer goes off between reads
                drawn += self.pacer.due(read_at, True, now)[0]
        self.assertEqual(drawn, len(reads))

    def test_a_late_read_still_gets_a_frame_for_the_running_times(self):
        self.pacer.due(1.0, True, 1.0)
        self.assertEqual(self.pacer.due(1.0, True, 1.09), (False, False))
        self.assertEqual(self.pacer.due(1.0, True, 1.1), (True, False))
        self.assertEqual(self.pacer.due(1.0, True, 1.15), (False, False))

    def test_at_a_lower_read_rate_the_timer_adds_no_frames_between_reads(self):
        self.pacer.most = 2 / 5
        drawn = 0
        for read in range(50):
            read_at = read * 0.2
            for tick in range(4):  # the 50 ms timer between two reads
                drawn += self.pacer.due(read_at, True, read_at + tick * 0.05)[0]
        self.assertEqual(drawn, 50)

    def test_outside_a_race_it_draws_at_every_call(self):
        self.pacer.due(1.0, False, 1.0)
        self.assertEqual(self.pacer.due(1.0, False, 1.05), (True, False))
        self.assertEqual(self.pacer.due(1.0, False, 1.1), (True, False))


class CarStatusPartsTests(unittest.TestCase):
    def test_only_the_parts_picked(self):
        rows = [
            hud.Row('Health 78%', 'medium'),
            hud.Row('Tires 63%', 'medium'),
            hud.Row('Fuel 42.0%', 'medium'),
            hud.Row('Finish +1.4 laps', 'medium'),
        ]
        shown = hud.status_parts_rows(rows, ('fuel', 'fuelfinish'))
        self.assertEqual([row.text for row in shown], ['Fuel 42.0%', 'Finish +1.4 laps'])
        self.assertEqual(hud.status_parts_rows(rows, ('health', 'tires', 'fuel', 'fuelfinish')), rows)


class AnalogueClockTests(unittest.TestCase):
    def test_the_hands_from_the_time(self):
        self.assertEqual(hud.clock_hands('00:00'), (0.0, 0.0))
        self.assertEqual(hud.clock_hands('15:00'), (90.0, 0.0))
        self.assertEqual(hud.clock_hands('18:30'), (195.0, 180.0))  # the hour hand halfway to 7
        self.assertEqual(hud.clock_hands('--'), (0.0, 0.0))

    def test_its_box_is_square_and_grows_with_the_text_size(self):
        clock = next(section for section in hud.RACE_SECTIONS if section.name == 'localtime')
        face = replace(clock, layout=hud.ANALOGUE_CLOCK)
        small = hud.base_size(face, 1.0, lambda text, size: len(text) * size)
        big = hud.base_size(face, 2.0, lambda text, size: len(text) * size)
        self.assertEqual(small[0], small[1])
        self.assertGreater(big[0], small[0])
        self.assertTrue(hud.drawn_as_one(face))


class LayoutHistoryTests(unittest.TestCase):
    def test_a_look_says_once_that_a_drag_has_ended(self):
        # The app keeps the layout then, so the panel says (changed) (reported by the user on 2026-12-23).
        history = hud.LayoutHistory('a')
        looks = [('a', 0.0), ('b', 0.2), ('c', 0.4), ('c', 0.6), ('c', 1.5), ('c', 1.7), ('c', 5.0)]
        self.assertEqual(
            [history.look(*seen) for seen in looks], [False, False, False, False, True, False, False]
        )
        history.record('d')  # a button: kept by itself
        self.assertFalse(history.look('d', 9.0))

    def test_undo_goes_back_one_change_at_a_time_until_none_is_left(self):
        history = hud.LayoutHistory('a')
        history.record('b')
        history.record('c')
        self.assertEqual(history.undo('c'), 'b')
        self.assertEqual(history.undo('b'), 'a')
        self.assertFalse(history.can_undo('a'))
        self.assertIsNone(history.undo('a'))
        self.assertEqual(history.current, 'a')

    def test_nothing_changed_is_no_step(self):
        history = hud.LayoutHistory('a')
        history.record('a')
        self.assertFalse(history.can_undo('a'))

    def test_a_drag_is_one_step_when_it_has_stood_still(self):
        history = hud.LayoutHistory('start')
        for now, state in ((0.2, 'x1'), (0.4, 'x2'), (0.6, 'x3'), (0.8, 'x3'), (1.5, 'x3')):
            history.look(state, now)
        self.assertEqual(history.past, [])  # not still for long enough yet
        history.look('x3', 1.6)
        self.assertEqual((history.past, history.current), (['start'], 'x3'))

    def test_undo_during_a_drag_goes_back_to_before_it(self):
        history = hud.LayoutHistory('start')
        history.look('moving', 0.2)
        self.assertTrue(history.can_undo('moving'))
        self.assertEqual(history.undo('moving'), 'start')
        self.assertFalse(history.can_undo('start'))

    def test_a_box_fitted_by_turbohud_after_undo_does_not_bring_it_back(self):
        # Reported by the user on 2026-12-09: after Match, each Undo was taken back at once by the Standings'
        # box fitted again to its rows, which counted as a new change, and Undo went no further.
        history = hud.LayoutHistory('start')
        history.record('matched')
        self.assertEqual(history.undo('matched'), 'start')
        history.amend(str.upper)  # its box fitted to its rows again, by TurboHUD
        for now in (0.2, 0.4, 2.0):  # and seen there, standing still
            history.look('START', now)
        self.assertEqual(history.past, [])  # no new step
        self.assertFalse(history.can_undo('START'))
        self.assertEqual(history.redo('START'), 'matched')  # Redo still there

    def test_a_section_pulled_onto_its_screen_is_no_step(self):
        from turbohud.core.settings import SectionPlace

        def state(x, shown=True):
            return {'watched': SectionPlace(x, 126, 438, 31, visible=shown)}, 'presets'

        def pull(history):
            history.amend(
                lambda step: hud.pulled_along(
                    step, {'watched': (-6, 126, 438, 31)}, {'watched': (0, 126, 438, 31)}
                )
            )

        history = hud.LayoutHistory(state(-6, False))
        history.record(state(-6, True))  # All
        history.record(({**state(-6)[0], 'lap': SectionPlace(1, 2, 3, 4)}, 'presets'))
        self.assertEqual(history.undo(history.current), state(-6))
        pull(history)
        self.assertEqual(history.undo(state(0)), state(-6, False))  # the step before, not the pull
        # A drag past the edge, pulled in before it was a step: one step, back to where it began.
        history = hud.LayoutHistory(state(300))
        history.look(state(-6), 0.0)
        pull(history)
        history.look(state(0), 0.2)
        history.look(state(0), 5.0)
        self.assertEqual((history.current, history.past), (state(0), [state(300)]))

    def test_a_button_right_after_a_drag_is_a_step_of_its_own(self):
        history = hud.LayoutHistory('start')
        history.look('dragged', 0.2)
        history.record('dragged')  # undoable: before the button acts
        history.record('hidden')
        self.assertEqual(history.past, ['start', 'dragged'])

    def test_arriving_after_an_undo_is_no_new_step(self):
        history = hud.LayoutHistory('a')
        history.record('b')
        history.undo('b')
        for now in (0.2, 0.4, 3.0):
            history.look('a', now)
        self.assertFalse(history.can_undo('a'))

    def test_move_mode_starts_where_the_desktop_says_while_nothing_can_be_undone(self):
        history = hud.LayoutHistory('asked')
        history.resume('reported')
        self.assertFalse(history.can_undo('reported'))
        history.record('moved')
        history.resume('from a shortcut')
        self.assertEqual(history.past, ['reported', 'moved'])


class FreeSpotTests(unittest.TestCase):
    SCREEN = (0, 0, 5120, 1440)  # the player's main monitor

    def test_the_wanted_spot_when_it_is_free(self):
        self.assertEqual(
            hud.free_spot((400, 600), self.SCREEN, [(40, 300, 380, 60)], (2360, 480)), (2360, 480)
        )

    def test_moves_off_a_section_such_as_the_radar(self):
        radar = (2480, 864, 160, 160)
        x, y = hud.free_spot((400, 600), self.SCREEN, [radar], (2360, 480))
        self.assertEqual(hud._overlap((x, y, 400, 600), radar), 0)
        self.assertLess(abs(x - 2360) + abs(y - 480), 400)  # still near the middle

    def test_stays_on_the_screen_and_covers_least_when_nothing_is_free(self):
        everything = [(0, 0, 5120, 1440)]
        x, y = hud.free_spot((400, 600), (0, 0, 1920, 1080), everything, (760, 360))
        self.assertTrue(40 <= x <= 1920 - 40 - 400 and 40 <= y <= 1080 - 40 - 600)


class CentreTests(unittest.TestCase):
    SCREENS: ClassVar[list] = [(1280, -1440, 2560, 1440), (0, 0, 5120, 1440)]  # the player's two monitors

    def test_centre_across_down_or_both_on_its_own_screen(self):
        radar = (300, 900, 160, 160)
        screen = hud.screen_of(radar, self.SCREENS)
        self.assertEqual(screen, (0, 0, 5120, 1440))
        self.assertEqual(hud.centred(radar, screen, horizontal=True), (2480, 900, 160, 160))
        self.assertEqual(hud.centred(radar, screen, vertical=True), (300, 640, 160, 160))
        self.assertEqual(hud.centred(radar, screen, True, True), (2480, 640, 160, 160))

    def test_on_the_upper_monitor(self):
        flag = (1500, -1300, 480, 24)
        screen = hud.screen_of(flag, self.SCREENS)
        self.assertEqual(hud.centred(flag, screen, horizontal=True), (2320, -1300, 480, 24))

    def test_the_place_label_counts_from_the_screen_the_section_is_on(self):
        # Move mode shows where a section is while it moves (asked for by the user on 2026-11-16).
        self.assertEqual(hud.place_text((1580, 1110, 506, 270), self.SCREENS), 'X 1580  Y 1110  506×270')
        self.assertEqual(hud.place_text((1500, -1300, 480, 24), self.SCREENS), 'X 220  Y 140  480×24')
        self.assertEqual(hud.place_text((10.4, 20.6, 100, 50), []), 'X 10  Y 21  100×50')  # no screens

    def test_the_cards_numbers_count_as_the_place_label(self):
        # Asked for by the user on 2026-12-09: X, Y, W and H boxes on each section's card.
        self.assertEqual(hud.place_numbers((1500, -1300, 480, 24), self.SCREENS), (220, 140, 480, 24))
        frame, scale = (1000, 200, 960, 540), 0.5
        self.assertEqual(
            hud.place_numbers((1100, 300, 200, 51), self.SCREENS, (frame, scale)), (200, 200, 400, 102)
        )

    def test_a_typed_number_moves_or_sizes_the_section_on_its_screen(self):
        flag = (1500, -1300, 480, 24)  # on the upper monitor, at X 220 Y 140
        self.assertEqual(hud.typed_place(flag, self.SCREENS, 'x', 300), (1580, -1300, 480, 24))
        self.assertEqual(hud.typed_place(flag, self.SCREENS, 'y', 0), (1500, -1440, 480, 24))
        self.assertEqual(hud.typed_place(flag, self.SCREENS, 'w', 600), (1500, -1300, 600, 24))
        self.assertEqual(
            hud.typed_place(flag, self.SCREENS, 'h', 0), (1500, -1300, 480, 1)
        )  # never under a pixel
        for which, value in (('x', 220), ('y', 140), ('w', 480), ('h', 24)):  # its own numbers: it stays
            self.assertEqual(hud.typed_place(flag, self.SCREENS, which, value), flag)
        frame, scale = (1000, 200, 960, 540), 0.5  # the design screen: numbers on the size designed for
        box = (1100, 300, 200, 51)
        self.assertEqual(hud.typed_place(box, self.SCREENS, 'x', 400, (frame, scale)), (1200, 300, 200, 51))
        self.assertEqual(hud.typed_place(box, self.SCREENS, 'w', 800, (frame, scale)), (1100, 300, 400, 51))

    def test_a_typed_size_stops_at_the_screens_edge(self):
        # The user, 2026-12-12: a width or height typed never takes the section past its screen's edge.
        flag = (
            1500,
            -1300,
            480,
            24,
        )  # on the upper monitor (1280, -1440, 2560, 1440): 2340 to its right edge
        self.assertEqual(hud.typed_place(flag, self.SCREENS, 'w', 9000), (1500, -1300, 2340, 24))
        self.assertEqual(hud.typed_place(flag, self.SCREENS, 'h', 9000), (1500, -1300, 480, 1300))
        self.assertEqual(hud.typed_place(flag, self.SCREENS, 'w', 2340), (1500, -1300, 2340, 24))  # just fits
        self.assertEqual(hud.typed_place(flag, [], 'w', 9000), (1500, -1300, 9000, 24))  # no screens known
        frame, scale = (1000, 200, 960, 540), 0.5  # the design screen: within its frame
        box = (1100, 300, 200, 51)
        self.assertEqual(hud.typed_place(box, self.SCREENS, 'w', 5000, (frame, scale)), (1100, 300, 860, 51))
        self.assertEqual(hud.typed_place(box, self.SCREENS, 'h', 5000, (frame, scale)), (1100, 300, 200, 440))

    def test_the_place_label_sits_above_the_section(self):
        # Asked for by the user on 2026-11-20: not over the section, whose content it hid.
        gap = hud.PLACE_LABEL_GAP
        self.assertEqual(
            hud.label_spot((1580, 1110, 506, 270), (150, 20), self.SCREENS), (1580, 1110 - 20 - gap)
        )

    def test_at_the_top_of_its_screen_the_place_label_goes_below(self):
        gap = hud.PLACE_LABEL_GAP
        self.assertEqual(hud.label_spot((300, 10, 200, 40), (150, 20), self.SCREENS), (300, 10 + 40 + gap))
        # The upper monitor's top (y -1440): below there too.
        self.assertEqual(
            hud.label_spot((1500, -1440, 480, 24), (150, 20), self.SCREENS), (1500, -1440 + 24 + gap)
        )

    def test_a_section_as_tall_as_its_screen_has_the_label_over_its_corner(self):
        screen = self.SCREENS[0]
        place = (screen[0] + 40, screen[1], 300, screen[3])
        self.assertEqual(hud.label_spot(place, (150, 20), self.SCREENS), (place[0], place[1]))

    def test_the_place_label_stays_on_the_screen_at_its_right_edge(self):
        left, top, width, _height = self.SCREENS[0]
        place = (left + width - 60, top + 500, 60, 40)  # a narrow section at the right edge
        self.assertEqual(hud.label_spot(place, (150, 20), self.SCREENS)[0], left + width - 150)

    def test_on_the_design_screen_the_place_label_is_on_the_designed_size(self):
        # The design screen shows another size in a frame, to scale: the label tells where the section
        # goes on that size, as Save design writes it, not on this screen (found on 2026-11-16).
        from turbohud.core import presets
        from turbohud.core.settings import SectionPlace

        frame, scale = (1000, 200, 960, 540), 0.5  # 1920x1080 shown at 50%
        box = (1100, 300, 200, 51)
        self.assertEqual(hud.place_text(box, self.SCREENS, (frame, scale)), 'X 200  Y 200  400×102')
        saved = presets.out_of_frame({'fuel': SectionPlace(*box)}, frame, scale, (1920, 1080))['fuel']
        self.assertEqual((saved.x, saved.y, saved.width, saved.height), (200, 200, 400, 102))

    def test_only_the_drawings_have_centre_buttons(self):
        self.assertEqual(
            {s.name for s in hud.RACE_SECTIONS if s.drawing},
            {
                'blueflag',
                'deltabar',
                'radar',
                'trackmap',
                'pedalgraph',
                'lapline',
                'compass',
                'teamscore',
                'hill',
                'sumo',
                'deathmatch',
                'tagevent',
                'soccer',
                'teams',
                'rocketpanel',
                'rocketdial',
                'rocketrack',
                'rocketbar',
                'crosshair',
                'pitchmap',
                'pitchclose',
                'arenamap',
            }
            - hud.HIDDEN_SECTIONS,
        )


class BesideTests(unittest.TestCase):
    """The settings window next to the move-mode panel, wholly on the screen."""

    SCREEN = (0, 0, 1728, 1117)  # a MacBook's built-in screen, in points

    def test_to_the_right_of_the_panel_where_it_fits(self):
        self.assertEqual(hud.beside((400, 500), (100, 300, 600, 400), self.SCREEN), (720, 300))

    def test_to_the_left_when_the_right_has_no_room(self):
        # The panel in the middle of the screen, as it starts (seen: the window ran off the right).
        x, y = hud.beside((520, 500), (564, 372, 700, 400), self.SCREEN)
        self.assertEqual((x, y), (564 - 20 - 520, 372))

    def test_on_the_screen_when_neither_side_has_room(self):
        x, _y = hud.beside((900, 500), (400, 300, 900, 400), self.SCREEN)
        self.assertLessEqual(x + 900, 1728)
        self.assertGreaterEqual(x, 0)

    def test_moved_up_rather_than_off_the_bottom(self):
        _x, y = hud.beside((400, 700), (100, 800, 300, 200), self.SCREEN)
        self.assertEqual(y, 1117 - hud.SCREEN_EDGE - 700)

    def test_on_a_second_screen_it_stays_on_that_one(self):
        screen = (1728, 0, 1920, 1080)
        x, _y = hud.beside((400, 500), (3000, 100, 600, 400), screen)
        self.assertGreaterEqual(x, 1728)
        self.assertLessEqual(x + 400, 1728 + 1920)

    def test_a_window_larger_than_the_screen_keeps_its_top_left_on_it(self):
        self.assertEqual(hud.beside((2000, 1500), (100, 100, 300, 300), self.SCREEN), (8, 8))


class PanelPlaceTests(unittest.TestCase):
    """Where the move-mode panel goes (reported by the user on 2026-11-09: in the bottom
    left corner, mostly off the screen)."""

    # The MacBook's screen as Qt gives it at "more space": its usable area under the menu
    # bar and above the Dock.
    USABLE = (0, 40, 2056, 1215)
    PANEL = (675, 921)

    def on_screen(self, spot):
        x, y = spot
        sx, sy, sw, sh = self.USABLE
        return sx <= x and x + self.PANEL[0] <= sx + sw and sy <= y and y + self.PANEL[1] <= sy + sh

    def test_a_section_just_past_the_left_edge_keeps_the_panel_on_the_screen(self):
        running_lap = (-1, 1123, 286, 46)  # seen: the only section shown, its corner at x = -1
        spot = hud.panel_place(self.PANEL, [running_lap], [self.USABLE])
        self.assertTrue(self.on_screen(spot), spot)

    def test_a_section_off_every_screen_puts_it_on_the_main_one(self):
        spot = hud.panel_place(self.PANEL, [(5000, 5000, 200, 50)], [self.USABLE])
        self.assertTrue(self.on_screen(spot), spot)

    def test_where_the_player_dragged_it_is_kept_wholly_on_a_screen(self):
        # Asked for by the user on 2026-12-09: on one screen it can be in the way, so where it was put is kept.
        self.assertEqual(hud.kept_panel_place((100, 200), self.PANEL, [self.USABLE]), (100, 200))
        self.assertEqual(hud.kept_panel_place((1900, 0), self.PANEL, [self.USABLE]), (2056 - 675, 40))
        self.assertTrue(
            self.on_screen(hud.kept_panel_place((-4000, 3000), self.PANEL, [self.USABLE]))
        )  # gone
        self.assertIsNone(hud.kept_panel_place((100, 200), self.PANEL, []))

    def test_it_stays_out_of_the_menu_bar_and_the_dock(self):
        spot = hud.panel_place(self.PANEL, [(10, 10, 200, 50)], [self.USABLE])
        self.assertGreaterEqual(spot[1], 40)
        self.assertLessEqual(spot[1] + self.PANEL[1], 40 + 1215)

    def test_near_the_middle_a_third_down_and_not_over_the_section(self):
        lap = (857, 40, 342, 47)
        x, y = hud.panel_place(self.PANEL, [lap], [self.USABLE])
        self.assertTrue(self.on_screen((x, y)))
        self.assertLess(abs(x - (2056 - 675) // 2), 200)
        self.assertGreater(y, lap[1] + lap[3])  # below the lap section, not over it

    def test_on_a_second_screen_with_the_section(self):
        screens = [self.USABLE, (2056, 0, 1920, 1080)]
        x, _y = hud.panel_place(self.PANEL, [(2500, 300, 200, 50)], screens)
        self.assertGreaterEqual(x, 2056)


class SnugColumnsTests(unittest.TestCase):
    """The lap times' columns right after a 20-letter name field (asked for by the user on
    2026-11-13), not at the box's right edge, and the same whoever is in the race."""

    SAMPLE = '10. Playername1234567890'

    def line(self, text, **columns):
        return hud.Line(text, 1, 'text', 10, **columns)

    @staticmethod
    def measure(text, size):
        return len(text) * size

    def width(self, *names):
        lines = [self.line(name, middle='1:00.000', right='1:01.000') for name in names]
        sample = [self.line(self.SAMPLE, middle='PIT 00.0s', right='CUT 00.0s')]
        return hud.snug_width(lines, sample, 400, 5, self.measure)

    def test_the_columns_come_after_the_name_field(self):
        gap = hud.COLUMN_GAP
        # The field, then the sample's widest columns (it keeps them steady), and the margins.
        expected = len(self.SAMPLE) + gap + len('PIT 00.0s') + gap + len('CUT 00.0s') + 10
        self.assertEqual(self.width('1. Racer_ten', '2. Bo'), expected)

    def test_the_same_width_whoever_joins(self):
        self.assertEqual(self.width('1. Bo'), self.width('1. Bo', '2. ' + 'x' * race.LAP_NAME_SHOWN))

    def test_the_sample_holds_a_full_name(self):
        section = next(s for s in hud.RACE_SECTIONS if s.name == 'laptimes')
        name = section.samples[0][1].text.split('. ', 1)[1]
        self.assertEqual(len(name), race.LAP_NAME_SHOWN)

    def test_a_name_is_cut_at_the_field(self):
        long = race.PlayerState('A' * 25, 0, 0, ((0,),), False, False, False)
        rows = race.lap_times_rows([long], clock=1000)
        self.assertEqual(rows[1].text, '1. ' + 'A' * (race.LAP_NAME_SHOWN - 1) + '…')

    def test_never_wider_than_the_box(self):
        lines = [self.line('1. ' + 'x' * 60, middle='1:00.000', right='1:01.000')]
        self.assertEqual(hud.snug_width(lines, [], 50, 5, self.measure), 50)

    def test_the_lists_have_a_little_room_under_their_last_row(self):
        # Asked for by the user on 2026-12-12: the Standings and Nearby cars looked cut off at their foot.
        def ink(text, size):
            return (-0.7 * size, 0.2 * size)  # cap height up, descenders down

        for name in ('laptimes', 'players'):
            section = next(s for s in hud.RACE_SECTIONS if s.name == name)
            self.assertEqual(section.room_below, hud.LIST_ROOM_BELOW)
            plain = hud.replace(section, room_below=0)
            for scale in (1.0, 2.0):
                grown = hud.tight_height(section, scale, ink) - hud.tight_height(plain, scale, ink)
                self.assertAlmostEqual(grown, hud.LIST_ROOM_BELOW * scale, delta=1)  # whole pixels
                height = hud.tight_height(section, scale, ink)
                top, bottom = hud.ink_span(plain, scale, ink)
                down = hud.content_shift(section, height, scale, ink)
                self.assertGreater(height - (down + bottom), down + top)  # more room under it than above
        self.assertEqual(next(s for s in hud.RACE_SECTIONS if s.name == 'fuel').room_below, 0)

    def test_nearby_cars_has_room_over_its_first_row_too(self):
        # A player, 2026-12-12: Nearby cars looked cut off at its top as well.
        def ink(text, size):
            return (-0.7 * size, 0.2 * size)

        sections = {s.name: s for s in hud.RACE_SECTIONS}
        nearby = sections['players']
        self.assertEqual((nearby.room_above, sections['laptimes'].room_above), (hud.LIST_ROOM_ABOVE, 0))
        plain = hud.replace(nearby, room_above=0)
        height = hud.tight_height(nearby, 1.0, ink)
        self.assertAlmostEqual(height - hud.tight_height(plain, 1.0, ink), hud.LIST_ROOM_ABOVE, delta=1)
        top, _bottom = hud.ink_span(plain, 1.0, ink)
        down = hud.content_shift(nearby, height, 1.0, ink)
        self.assertGreaterEqual(down + top, hud.LIST_ROOM_ABOVE)  # its first row that far down

    def test_only_the_lap_times_are_snug(self):
        self.assertEqual([s.name for s in hud.RACE_SECTIONS if s.snug], ['laptimes', 'arenatimes'])


class OverallColumnTests(unittest.TestCase):
    """The overall place's column: right after the text, before the other columns."""

    @staticmethod
    def measure(text, size):
        return len(text) * size

    def test_it_ends_a_gap_before_the_tag_or_the_next_column(self):
        line = hud.Line('1. Name', 1, 'text', 10, overall='P12', tag='GT3', before='L4', middle='1:00.0')
        self.assertEqual(hud.overall_right([line], 100, 100, 90, 80, self.measure), 80 - hud.COLUMN_GAP)
        no_tag = hud.replace(line, tag='')
        self.assertEqual(
            hud.overall_right([no_tag], 100, 100, 90, None, self.measure), 90 - 2 - hud.COLUMN_GAP
        )
        self.assertIsNone(hud.overall_right([hud.replace(line, overall='')], 100, 100, 90, 80, self.measure))

    def test_the_points_column_comes_before_the_overall_place(self):
        # The Standings' Points (asked for by the user on 2026-12-12): right after the name, then Ovr.
        line = hud.Line(
            '1. Name', 1, 'text', 10, overall='P12', points='55 (+25)', tag='GT3', middle='1:00.0'
        )
        overall_end = hud.overall_right([line], 100, 100, 90, 80, self.measure)
        points_end = hud.points_right([line], overall_end, self.measure, 100, 100, 90, 80)
        self.assertEqual(points_end, overall_end - len('P12') - hud.COLUMN_GAP)
        alone = hud.replace(line, overall='')  # no classes: where the overall place would end
        self.assertEqual(hud.points_right([alone], None, self.measure, 100, 100, 90, 80), 80 - hud.COLUMN_GAP)
        self.assertIsNone(
            hud.points_right([hud.replace(line, points='')], overall_end, self.measure, 100, 100, 90, 80)
        )
        start = hud.first_column([line], self.measure, 100, 100, 90, 80, overall_end, points_end)
        self.assertEqual(start, points_end - len('55 (+25)'))  # a name ends before it
        self.assertAlmostEqual(  # it counts in the width: its text and a gap
            hud.line_width(line, self.measure),
            hud.line_width(hud.replace(line, points=''), self.measure) + len('55 (+25)') + hud.COLUMN_GAP,
        )

    def test_no_column_lies_over_another_whichever_are_shown(self):
        # Reported by the user on 2026-12-23: the overall place drawn over the Gap, with no tag, Lap or Tire shown.
        import itertools

        from turbohud.core.race import standings_section
        from turbohud.core.settings import LAP_COLUMNS

        standings = next(s for s in hud.RACE_SECTIONS if s.name == 'laptimes')

        def spans(lines):
            measure, end = self.measure, hud.middle_right(lines, 1000, 0, self.measure)
            tyre = hud.tyre_right(lines, end, measure)
            before = hud.before_right(lines, end, measure, tyre)
            tag = hud.tag_left(lines, before, measure)
            overall = hud.overall_right(lines, end, tyre, before, tag, measure)
            ends = {
                'points': hud.points_right(lines, overall, measure, end, tyre, before, tag),
                'overall': overall,
                'before': before,
                'lead': hud.lead_right(lines, end, measure),
                'middle': end,
            }
            for name, right in ends.items():
                wide = max((measure(getattr(r, name), r.size) for r in lines if getattr(r, name)), default=0)
                if wide:
                    yield right - wide, right, name
            if tag is not None:
                yield tag, tag + max(measure(r.tag, r.size) for r in lines), 'tag'
            if hud.tyre_width(lines) is not None:
                yield tyre - hud.tyre_width(lines), tyre, 'tyre'

        shown = [
            [name for name, on in zip(LAP_COLUMNS, ticks, strict=True) if on]
            for ticks in itertools.product((True, False), repeat=len(LAP_COLUMNS))
            if ticks[0]  # the flag is before the name: no column of these
        ]
        for used in ({'overall', 'points'}, {'points'}, {'overall', 'tag', 'fuel', 'points'}):
            for columns in shown:
                lines = hud.hud_lines(standings_section(standings, columns, used=used).samples[0])
                placed = sorted(spans(lines))
                for (_, right, one), (left, _, other) in itertools.pairwise(placed):
                    self.assertGreater(left, right, f'{one} and {other} with {columns}, {used}')

    def test_it_counts_in_the_width(self):
        line = hud.Line('1. Name', 1, 'text', 10, overall='P12', middle='1:00.0')
        without = hud.replace(line, overall='')
        widths = hud.lines_width([line], self.measure), hud.lines_width([without], self.measure)
        self.assertAlmostEqual(widths[0] - widths[1], len('P12') + hud.COLUMN_GAP)


class TextSizeTests(unittest.TestCase):
    """A text section's size is its normal text in pixels, and its box follows it (asked for
    by the user on 2026-11-13)."""

    SECTIONS: ClassVar = {section.name: section for section in hud.RACE_SECTIONS}

    def test_the_normal_text_is_drawn_at_the_size(self):
        for font in (8, 13, 20, 31):
            with self.subTest(font=font):
                sizes = hud.Sizes.for_scale(hud.font_scale(font))
                self.assertEqual(sizes.small, font)
                self.assertAlmostEqual(sizes.big / sizes.small, 40 / 13, delta=0.15)  # in proportion
        self.assertEqual(hud.font_scale(hud.DEFAULT_FONT), 1.0)
        self.assertEqual(hud.font_scale(1000), hud.FONT_SIZES[1] / hud.DEFAULT_FONT)

    def test_the_box_follows_the_text(self):
        section = self.SECTIONS['laptimes']
        small = hud.text_box(section, (5, 6, 0, 0), 10, size_measure, ink)
        large = hud.text_box(section, (5, 6, 0, 0), 20, size_measure, ink)
        self.assertEqual(small[:2], (5, 6))
        self.assertGreater(large[3], small[3] * 1.8)
        self.assertGreater(large[2], small[2] * 1.8)
        self.assertEqual(small[3], hud.tight_height(section, hud.font_scale(10), ink))

    def test_a_wider_box_is_kept_only_where_asked(self):
        section = self.SECTIONS['players']
        needed = hud.text_box(section, (0, 0, 0, 0), 13, size_measure, ink)[2]
        self.assertEqual(hud.text_box(section, (0, 0, needed + 50, 9), 13, size_measure, ink)[2], needed + 50)
        self.assertEqual(
            hud.text_box(section, (0, 0, needed + 50, 9), 13, size_measure, ink, keep_width=False)[2], needed
        )
        self.assertEqual(hud.text_box(section, (0, 0, 10, 9), 13, size_measure, ink)[2], needed)

    def test_a_box_from_before_gives_back_its_text_size(self):
        for name in ('lap', 'players', 'laptimes', 'speed', 'localtime', 'fuel'):
            for font in (10, 13, 22):
                with self.subTest(section=name, font=font):
                    box = hud.text_box(self.SECTIONS[name], (0, 0, 0, 0), font, size_measure, ink)
                    # Within a pixel: the old drawing shrank a small text a little to fit its box.
                    found = hud.font_of_box(self.SECTIONS[name], box, 1.0, size_measure, ink)
                    self.assertLessEqual(abs(found - font), 1)

    def test_the_common_size(self):
        self.assertEqual(hud.common_font([16, 16, 20, 13]), 16)
        self.assertEqual(hud.common_font([12, 20, 14]), 14)  # all once: the middle one
        self.assertEqual(hud.common_font([]), hud.DEFAULT_FONT)

    def test_only_text_sections_have_a_text_size(self):
        drawn = {s.name for s in hud.RACE_SECTIONS if not hud.is_text_section(s)}
        self.assertEqual(
            drawn,
            {
                'deltabar',
                'trackmap',
                'radar',
                'blueflag',
                'pedalgraph',
                'lapline',
                'compass',
                'teamscore',
                'hill',
                'sumo',
                'deathmatch',
                'tagevent',
                'soccer',
                'teams',
                'rocketpanel',
                'rocketdial',
                'rocketrack',
                'rocketbar',
                'crosshair',
                'pitchmap',
                'pitchclose',
                'arenamap',
            }
            - hud.HIDDEN_SECTIONS,
        )


class ResizeEdgeTests(unittest.TestCase):
    """Resizing the radar, the map and the flags at any edge or corner (reported by the user on
    2026-11-13: only a corner grip, which pointed and pulled the wrong way at times)."""

    def test_the_edge_under_the_pointer(self):
        self.assertEqual(hud.resize_edges(100, 50, 200, 100), ())
        self.assertEqual(hud.resize_edges(2, 50, 200, 100), ('left',))
        self.assertEqual(hud.resize_edges(197, 50, 200, 100), ('right',))
        self.assertEqual(hud.resize_edges(100, 1, 200, 100), ('top',))
        self.assertEqual(hud.resize_edges(100, 99, 200, 100), ('bottom',))
        self.assertEqual(hud.resize_edges(199, 99, 200, 100), ('right', 'bottom'))
        self.assertEqual(hud.resize_edges(0, 0, 200, 100), ('left', 'top'))
        self.assertEqual(hud.resize_edges(195, 3, 200, 100), ('right', 'top'))

    def test_a_small_box_keeps_a_middle_to_move_it_by(self):
        self.assertEqual(hud.resize_edges(10, 10, 21, 21), ())
        self.assertEqual(hud.resize_edges(0, 10, 21, 21), ('left',))

    def test_the_opposite_edges_stay_put(self):
        box = (100, 200, 300, 150)
        self.assertEqual(hud.resized(box, ('right', 'bottom'), 20, 10), (100, 200, 320, 160))
        self.assertEqual(hud.resized(box, ('left',), 30, 99), (130, 200, 270, 150))
        self.assertEqual(hud.resized(box, ('top',), 0, -20), (100, 180, 300, 170))

    def test_never_smaller_than_the_least(self):
        box = (100, 200, 300, 150)
        self.assertEqual(hud.resized(box, ('right',), -500, 0, (40, 10)), (100, 200, 40, 150))
        self.assertEqual(hud.resized(box, ('left',), 500, 0, (40, 10)), (360, 200, 40, 150))


class HeightAndSpacingTests(unittest.TestCase):
    """Height sets the text size, and line spacing per section (asked for by the user on 2026-11-13)."""

    SECTIONS: ClassVar = {section.name: section for section in hud.RACE_SECTIONS}

    def test_a_height_gives_the_largest_size_that_fits(self):
        for name in ('players', 'speed', 'lap'):
            section = self.SECTIONS[name]
            for font in (9, 16, 30):
                with self.subTest(section=name, font=font):
                    height = hud.text_box(section, (0, 0, 0, 0), font, size_measure, ink)[3]
                    found = hud.font_for_height(section, height, ink)
                    self.assertGreaterEqual(found, font)  # a bigger one may have the same height

                    def tall(size, section=section):
                        return hud.text_box(section, (0, 0, 0, 0), size, size_measure, ink)[3]

                    self.assertLessEqual(tall(found), height)
                    self.assertTrue(all(tall(size) > height for size in range(found + 1, found + 4)))
        self.assertEqual(hud.font_for_height(self.SECTIONS['players'], 1, ink), hud.FONT_SIZES[0])

    def test_line_spacing_changes_the_room_between_rows_only(self):
        players = self.SECTIONS['players']
        normal = hud.text_box(players, (0, 0, 0, 0), 13, size_measure, ink)
        roomy = hud.text_box(hud.replace(players, spacing=2.0), (0, 0, 0, 0), 13, size_measure, ink)
        none = hud.text_box(hud.replace(players, spacing=0.0), (0, 0, 0, 0), 13, size_measure, ink)
        rows = len(players.samples[0])
        gap = hud.Sizes.for_scale(1.0).gap
        self.assertEqual(roomy[3] - normal[3], (rows - 1) * gap)
        self.assertEqual(normal[3] - none[3], (rows - 1) * gap)
        self.assertEqual(roomy[2], normal[2])  # as wide
        lines = hud.hud_lines(list(players.samples[0]), 1.0, 2.0)
        self.assertEqual(lines[1].baseline - lines[0].baseline - lines[1].size, 2 * gap)


class RoomTests(unittest.TestCase):
    """Room an edge added stays, as tall as wide, until the text size changes (asked for by
    the user on 2026-11-13)."""

    SECTIONS: ClassVar = {section.name: section for section in hud.RACE_SECTIONS}

    def test_a_taller_box_is_kept_never_a_shorter_one(self):
        speed = self.SECTIONS['speed']
        tight = hud.text_box(speed, (0, 0, 0, 0), 13, size_measure, ink)
        roomy = hud.text_box(speed, (0, 0, tight[2], tight[3] + 50), 13, size_measure, ink)
        self.assertEqual(roomy[3], tight[3] + 50)
        self.assertEqual(hud.text_box(speed, (0, 0, tight[2], 5), 13, size_measure, ink)[3], tight[3])
        refit = hud.text_box(
            speed, (0, 0, tight[2] + 30, tight[3] + 50), 13, size_measure, ink, keep_width=False
        )
        self.assertEqual(refit[2:], tight[2:])  # a new text size: tight again, both ways
        only_wide = hud.text_box(
            speed, (0, 0, tight[2] + 30, tight[3] + 50), 13, size_measure, ink, keep_height=False
        )
        self.assertEqual(only_wide[2:], (tight[2] + 30, tight[3]))

    def test_the_pedal_bars_run_the_whole_height(self):
        short = hud.pedal_bars(300, 80, 1.0, 0.5, 0.0)
        tall = hud.pedal_bars(300, 160, 1.0, 0.5, 0.0)
        self.assertGreater(
            tall[0].height, short[0].height + 70
        )  # the throttle bar: longer, the scale the same
        self.assertEqual(tall[0].width, short[0].width)


class SpeedWithGearTests(unittest.TestCase):
    """The gear and rev lights in the speed section (asked for by the user on 2026-11-13)."""

    def test_with_the_option_on(self):
        speed = next(s for s in hud.RACE_SECTIONS if s.name == 'speed')
        self.assertIs(hud.speed_section(speed, False), speed)  # off: as it was
        with_gear = hud.speed_section(speed, True)
        self.assertEqual([row.style for row in with_gear.samples[0]], ['big', 'medium'])
        self.assertTrue(with_gear.level and with_gear.pedals)
        self.assertGreater(hud.tight_height(with_gear, 1.0, ink), hud.tight_height(speed, 1.0, ink))

    def test_with_steering(self):
        speed = next(s for s in hud.RACE_SECTIONS if s.name == 'speed')
        self.assertFalse(hud.speed_section(speed, True).steer)  # off by default
        steering = hud.speed_section(speed, False, True)
        both = hud.speed_section(speed, True, True)
        self.assertTrue(steering.steer and both.steer and both.level)
        self.assertEqual(
            hud.tight_height(steering, 1.0, ink), hud.tight_height(speed, 1.0, ink) + hud.steer_space(1.0)
        )
        # Below the speed, and below the rev lights where they are.
        self.assertGreater(hud.steer_top(both, 1.0, ink), hud.steer_top(steering, 1.0, ink))
        _top, bottom = hud.ink_span(both, 1.0, ink)
        self.assertEqual(hud.steer_top(both, 1.0, ink) + round(hud.STEER_HEIGHT), bottom)

    def test_no_separate_gear_section(self):
        self.assertNotIn('gear', [s.name for s in hud.RACE_SECTIONS])


class SteerBarTests(unittest.TestCase):
    """The steering bar's marker: in the middle going straight, at an end at full lock."""

    def test_the_marker(self):
        straight = hud.steer_bar(200, 50, 1.0, 0.0)
        self.assertEqual(straight.marker, straight.middle)
        self.assertEqual(straight.middle, straight.x + straight.width / 2)
        right = hud.steer_bar(200, 50, 1.0, 1.0)
        left = hud.steer_bar(200, 50, 1.0, -1.0)
        self.assertAlmostEqual(right.marker + right.marker_width / 2, right.x + right.width)  # wholly on it
        self.assertAlmostEqual(left.marker - left.marker_width / 2, left.x)
        half = hud.steer_bar(200, 50, 1.0, 0.5)
        self.assertAlmostEqual(half.marker - half.middle, (right.marker - right.middle) / 2)
        self.assertEqual(hud.steer_bar(200, 50, 1.0, 3.0), right)  # kept to the bar

    def test_no_marker_where_not_known(self):
        bar = hud.steer_bar(200, 50, 1.0, None)
        self.assertIsNone(bar.marker)
        self.assertEqual(bar.y, 50)


class WideTextTests(unittest.TestCase):
    """No text cut off at its box's edge (reported by the user on 2026-11-13: the lap title with the
    leader's lap was cut after the time's colon)."""

    def test_the_lap_box_fits_the_title_with_the_leader(self):
        lap = next(s for s in hud.RACE_SECTIONS if s.name == 'lap')
        for font in (13, 22, 41):
            with self.subTest(font=font):
                box = hud.text_box(lap, (0, 0, 0, 0), font, size_measure, ink)
                title = [hud.Row('Lap 3/13  -  16:23 left', 'title', tail=' · Leader 4')]
                needed = hud.content_size(title, hud.font_scale(font), size_measure)[0]
                self.assertLessEqual(needed, box[2])

    def test_a_wider_text_is_drawn_to_fit(self):
        rows = [hud.Row('A rather long title that does not fit', 'title')]
        wide = hud.content_size(rows, 1.0, size_measure)[0]
        self.assertEqual(hud.fitting_scale(rows, 1.0, wide + 10, size_measure), 1.0)  # fits: its size
        smaller = hud.fitting_scale(rows, 1.0, wide // 2, size_measure)
        self.assertLess(smaller, 1.0)
        self.assertLessEqual(hud.content_size(rows, smaller, size_measure)[0], wide // 2 + 2)

    def test_many_laps_of_fuel_or_tires_keep_the_text_size(self):
        # Reported by the user on 2026-11-20: tires lasting ~100.0 laps drew smaller than the others.
        sections = {s.name: s for s in hud.RACE_SECTIONS}
        widest = {
            'fuel': [hud.Row('Fuel 100.0%', 'medium', tail=race._laps_text(99.96) + '  +9.99%')],
            'tires': [hud.Row('Tires 100%' + race._laps_text(9999.4), 'medium')],
            'fuelfinish': [hud.Row(f'Finish {race.laps_number(-9999.4, sign=True)} laps', 'medium')],
        }
        for name, rows in widest.items():
            for font in (13, 22, 41):
                with self.subTest(name=name, font=font):
                    width = hud.text_box(sections[name], (0, 0, 0, 0), font, size_measure, ink)[2]
                    scale = hud.font_scale(font)
                    self.assertEqual(hud.fitting_scale(rows, scale, width, size_measure), scale)

    def test_laps_with_one_decimal_then_whole(self):
        self.assertEqual(race.laps_number(12.34), '12.3')
        self.assertEqual(race.laps_number(99.96), '100.0')
        self.assertEqual(race.laps_number(123.4), '123')
        self.assertEqual(race.laps_number(2.5, sign=True), '+2.5')
        self.assertEqual(race.laps_number(-150.2, sign=True), '−150')
        self.assertEqual(race.laps_number(-1.5), '-1.5')  # without its sign shown, as before

    def test_room_for_the_pedal_bars_too(self):
        rows = [hud.Row('000 km/h', 'medium')]
        wide = hud.content_size(rows, 1.0, size_measure)[0]
        self.assertLess(hud.fitting_scale(rows, 1.0, wide + 5, size_measure, pedals=True), 1.0)


class RedoTests(unittest.TestCase):
    """Redo after Undo (asked for by the user on 2026-11-13)."""

    def test_redo_goes_forward_again(self):
        history = hud.LayoutHistory('a')
        history.record('b')
        history.record('c')
        self.assertEqual(history.undo('c'), 'b')
        self.assertEqual(history.undo('b'), 'a')
        self.assertTrue(history.can_redo('a'))
        self.assertEqual(history.redo('a'), 'b')
        self.assertEqual(history.redo('b'), 'c')
        self.assertIsNone(history.redo('c'))
        self.assertEqual(history.undo('c'), 'b')  # and back again

    def test_a_change_after_undo_ends_redo(self):
        history = hud.LayoutHistory('a')
        history.record('b')
        history.undo('b')
        history.record('x')  # a new change
        self.assertFalse(history.can_redo('x'))
        self.assertIsNone(history.redo('x'))

    def test_a_drag_after_undo_ends_redo(self):
        history = hud.LayoutHistory('a')
        history.record('b')
        history.undo('b')
        self.assertFalse(history.can_redo('dragged'))  # the layout moved since
        self.assertIsNone(history.redo('dragged'))


class NudgeTests(unittest.TestCase):
    """The arrow keys nudge the section clicked last (asked for by the user on 2026-11-13)."""

    def test_one_pixel_and_ten_with_shift(self):
        self.assertEqual(hud.nudge('right', False), (1, 0))
        self.assertEqual(hud.nudge('left', False), (-1, 0))
        self.assertEqual(hud.nudge('up', True), (0, -10))
        self.assertEqual(hud.nudge('down', True), (0, 10))
        self.assertIsNone(hud.nudge('a', False))


class FittedNameTests(unittest.TestCase):
    """A name never reaches the first column, whatever its letters (2026-11-15)."""

    @staticmethod
    def measure(text, size):
        return sum(2 * size if c in 'MW' else size for c in text)  # capitals twice as wide

    def test_a_name_that_fits_stays(self):
        self.assertEqual(hud.fitted_name('Ann Lee', '  PIT', 100, 1, self.measure), 'Ann Lee')

    def test_wide_letters_are_cut_before_the_column_with_the_pit_time_kept_room(self):
        name = hud.fitted_name('MMMMWWWW', '  PIT 24.6s', 20, 1, self.measure)
        self.assertTrue(name.endswith('…'))
        self.assertLessEqual(self.measure(name + '  PIT 24.6s', 1), 20)
        self.assertEqual(hud.fitted_name('Nora Vest…', '', 6, 1, self.measure), 'Nora…')  # no '……'

    def test_the_first_column_is_the_leftmost(self):
        lines = hud._content(
            [hud.Row('A', 'small', middle='1:23', before='L3', tag='FTR', tyre='M')], hud.Sizes.for_scale(1.0)
        )[0]
        size = lines[0].size
        measure = lambda text, s: len(text) * s
        self.assertEqual(hud.first_column(lines, measure, 400, 350, 300, 200, None), 200)  # the tag
        self.assertEqual(hud.first_column(lines, measure, 400, None, None, None, None), 400 - 4 * size)
        self.assertIsNone(hud.first_column(lines, measure, None, None, None, None, None))


class CarStatusTests(unittest.TestCase):
    """Vehicle status: Health, Tires, Fuel and Fuel to finish in one box, a bar under each of the first
    three, only the rows the event has (asked for by the user on 2026-11-20)."""

    SECTION = next(s for s in hud.RACE_SECTIONS if s.name == 'carstatus')

    def test_rows_in_the_users_order_with_their_bars(self):
        sections = {
            'fuel': [hud.Row('Fuel 50.0%', 'medium')],
            'fuelfinish': [hud.Row('Finish +1.0 laps', 'medium')],
            'tires': [hud.Row('Tires 80%', 'medium')],
            'health': [hud.Row('Health 90%', 'medium')],
        }
        levels = {'fuel': (0.5, 'lift'), 'tires': (0.8, 'ahead'), 'health': (0.9, 'ahead')}
        rows = race.car_status_rows(sections, levels)
        self.assertEqual(
            [r.text for r in rows], ['Health 90%', 'Tires 80%', 'Fuel 50.0%', 'Finish +1.0 laps']
        )
        self.assertEqual(
            [r.level for r in rows],
            [(0.9, 'ahead', 'health'), (0.8, 'ahead', 'tires'), (0.5, 'lift', 'fuel'), ()],
        )

    def test_only_what_the_event_has(self):
        car = race.CarState(False, 0, 0, False, 0, 30.0, health=0.6, downforce_from=0.9, slowed_from=0.75)
        rows = race.car_sections(car)['carstatus']
        self.assertEqual([(r.text, r.level) for r in rows], [('Health 60%', (0.6, 'behind', 'health'))])
        no_car_data = race.CarState(False, 0, 0, False, 0, 30.0)
        self.assertNotIn('carstatus', race.car_sections(no_car_data))

    def test_a_row_with_a_bar_leaves_room_for_it(self):
        plain = [hud.Row('Health 90%', 'medium'), hud.Row('Fuel 50.0%', 'medium')]
        barred = [hud.Row('Health 90%', 'medium', level=(0.9, 'ahead')), hud.Row('Fuel 50.0%', 'medium')]
        under = hud.Sizes.for_scale(1.0).under
        self.assertEqual(
            hud.content_size(barred, 1.0, size_measure)[1],
            hud.content_size(plain, 1.0, size_measure)[1] + under,
        )
        first, second = hud.hud_lines(barred)
        (bar,) = hud.row_bars([first, second], 300, 1.0)
        self.assertGreater(bar.y, first.baseline)  # below the first row's text
        self.assertLess(bar.y + bar.height, second.baseline - second.size // 2)  # above the next one
        self.assertEqual(
            (bar.x, bar.width, bar.fill, bar.color), (hud.MARGIN, 300 - 2 * hud.MARGIN, 0.9, 'ahead')
        )

    def test_the_bar_sits_where_a_sections_own_level_bar_does(self):
        line = hud.hud_lines([hud.Row('Fuel 50.0%', 'medium', level=(0.5, 'lift'))])[0]
        content = hud.content_size([hud.Row('Fuel 50.0%', 'medium')], 1.0, size_measure)[1]
        self.assertEqual(hud.row_bars([line], 300, 1.0)[0], hud.level_bar(300, content, 1.0, 0.5, 'lift'))

    def test_off_at_first_and_in_the_car_category(self):
        self.assertIn('carstatus', hud.OFF_AT_FIRST)
        car = dict(hud.PANEL_CATEGORIES)['Car']
        self.assertEqual(car[0], 'carstatus')
        self.assertTrue(hud.is_text_section(self.SECTION))

    def test_the_four_rows_keep_one_text_size_with_many_laps(self):
        rows = [
            hud.Row('Health 100%', 'medium', tail='  less downforce', level=(1.0, 'ahead')),
            hud.Row('Tires 100%' + race._laps_text(9999.4), 'medium', level=(1.0, 'ahead')),
            hud.Row('Fuel 100.0%', 'medium', tail=race._laps_text(99.96) + '  +9.99%', level=(1.0, 'ahead')),
            hud.Row(f'Finish {race.laps_number(-9999.4, sign=True)} laps', 'medium'),
        ]
        for font in (13, 22):
            with self.subTest(font=font):
                width = hud.text_box(self.SECTION, (0, 0, 0, 0), font, size_measure, ink)[2]
                scale = hud.font_scale(font)
                self.assertEqual(hud.fitting_scale(rows, scale, width, size_measure), scale)

    def test_a_preset_from_before_hides_it(self):
        from turbohud.core.settings import SectionPlace

        shown = SectionPlace(10, 20, 200, 90, visible=True)
        fuel = SectionPlace(10, 20, 200, 40)
        loaded = hud.off_where_left_out({'fuel': fuel}, {'carstatus': shown, 'fuel': fuel})
        self.assertEqual(loaded, {'fuel': fuel, 'carstatus': SectionPlace(10, 20, 200, 90, visible=False)})
        kept = hud.off_where_left_out({'fuel': fuel, 'carstatus': shown}, {'carstatus': shown})
        self.assertEqual(kept['carstatus'], shown)  # a preset that has it keeps it as it is
        self.assertEqual(
            hud.off_where_left_out({}, {'carstatus': shown}), {}
        )  # an empty preset loads nothing

    def test_the_tint_ends_below_the_last_row_shown(self):
        font = 16
        scale = hud.font_scale(font)
        height = hud.text_box(self.SECTION, (0, 0, 0, 0), font, size_measure, ink)[3]
        full = list(self.SECTION.samples[0])
        self.assertEqual(hud.tint_height(self.SECTION, full, height, scale, ink), height)
        health = [hud.Row('Health 60%', 'medium', level=(0.6, 'behind'))]
        one = hud.tint_height(self.SECTION, health, height, scale, ink)
        two = hud.tint_height(
            self.SECTION, [*health, hud.Row('Tires 80%', 'medium', level=(0.8, 'ahead'))], height, scale, ink
        )
        self.assertLess(one, two)
        self.assertLess(two, height)
        bar = hud.row_bars(hud.hud_lines(health, scale), 300, scale)[0]
        shift = hud.content_shift(self.SECTION, height, scale, ink)
        self.assertGreater(one, shift + bar.y + bar.height)  # its bar is inside the tint
        fuel = next(s for s in hud.RACE_SECTIONS if s.name == 'fuel')
        self.assertEqual(hud.tint_height(fuel, [], 50, scale, ink), 50)  # other sections: the whole box


class ColourChoiceTests(unittest.TestCase):
    """Colour-blind colours for all or chosen sections, and TSU's Legacy colours for the car sections
    (asked for by the user on 2026-11-21)."""

    def test_colour_blind_for_all_or_the_chosen_never_the_flags(self):
        self.assertFalse(hud.colour_blind_for('fuel'))
        self.assertTrue(hud.colour_blind_for('fuel', 'all'))
        self.assertTrue(hud.colour_blind_for('fuel', 'chosen', ('fuel',)))
        self.assertFalse(hud.colour_blind_for('radar', 'chosen', ('fuel',)))
        for flag in ('blueflag', 'yellowflag'):
            self.assertFalse(hud.colour_blind_for(flag, 'all'))
            self.assertFalse(hud.colour_blind_for(flag, 'chosen', (flag,)))

    def test_legacy_only_for_the_car_sections_and_colour_blind_wins(self):
        for name in ('carstatus', 'fuel', 'fuelfinish', 'tires', 'health'):
            self.assertTrue(hud.legacy_for(name, legacy=True), name)
            self.assertFalse(hud.legacy_for(name), name)
        self.assertFalse(hud.legacy_for('times', legacy=True))
        self.assertFalse(hud.legacy_for('fuel', 'all', legacy=True))
        self.assertFalse(hud.legacy_for('fuel', 'chosen', ('fuel',), legacy=True))
        self.assertTrue(hud.legacy_for('fuel', 'chosen', ('tires',), legacy=True))

    def test_colour_blind_colours_replace_green_red_and_purple(self):
        blind = hud.COLOUR_BLIND
        self.assertEqual(hud.shade('#5EE07A', blind), '#56b4e9')  # green: sky blue
        self.assertEqual(hud.shade('#ff6b6b', blind), '#e69f00')  # red: orange
        self.assertEqual(hud.shade('#c77dff', blind), '#cc79a7')  # purple: reddish purple
        self.assertEqual(hud.shade('#ffffff', blind), '#ffffff')  # the others stay
        self.assertEqual(hud.shade('#5ee07a', {}), '#5ee07a')
        self.assertEqual(len(set(blind.values()) & set(blind)), 0)  # none mapped twice

    def test_legacy_bars_in_tsus_colour_for_each_value(self):
        self.assertEqual(hud.legacy_bar((0.4, 'behind'), 'health'), (0.4, hud.LEGACY_BARS['health']))
        self.assertEqual(hud.legacy_bar((0.4, 'ahead'), 'tires'), (0.4, hud.LEGACY_BARS['tires']))
        self.assertEqual(hud.legacy_bar((0.4, 'lift'), 'fuel'), (0.4, hud.LEGACY_BARS['fuel']))
        self.assertEqual(hud.legacy_bar((0.4, 'draft'), 'draft'), (0.4, 'draft'))  # TSU has none there
        self.assertEqual(hud.legacy_bar((), 'fuel'), ())
