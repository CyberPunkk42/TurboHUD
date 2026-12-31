"""HUD styles (asked for by the user on 2026-12-06): Classic and three modern looks, Broadcast,
Cockpit and Minimal, any section in any of them (turbohud.core.styles)."""

import importlib.util
import itertools
import json
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from turbohud.core import presets, styles
from turbohud.core.settings import SectionPlace, Settings, load_settings, save_settings


class StyleTests(unittest.TestCase):
    def test_classic_first_then_the_modern_ones(self):
        self.assertEqual(
            styles.STYLE_NAMES, ('classic', 'broadcast', 'cockpit', 'minimal', 'broadcast2', 'turbo')
        )
        self.assertEqual(set(styles.STYLE_TIPS), set(styles.STYLES))
        for style in styles.STYLES.values():
            self.assertIn(style.bars, ('classic', 'segments', 'pill', 'line', 'cells'))
            self.assertIn(style.text, ('outline', 'plain', 'shadow'))
            self.assertEqual(style.text == 'plain', bool(style.panel), style.name)  # plain text needs a box

    def test_each_modern_style_has_its_own_shipped_font(self):
        self.assertEqual(styles.STYLES['classic'].family, '')  # the global font, as before
        fonts = {name: style.family for name, style in styles.STYLES.items() if name != 'classic'}
        self.assertEqual(
            fonts,
            {
                'broadcast': 'Barlow Condensed',
                'cockpit': 'Inter',
                'minimal': 'Rajdhani',
                'broadcast2': 'Barlow Condensed',
                'turbo': 'Saira',
            },
        )
        self.assertEqual(styles.STYLES['cockpit'].numbers, 'Orbitron')  # wide digits, as in the user's ideas
        read_me = (Path(__file__).resolve().parents[1] / 'assets' / 'fonts' / 'README.txt').read_text('utf-8')
        for family in ('Barlow Condensed', 'Inter', 'Orbitron', 'Rajdhani', 'Saira'):
            self.assertIn(family, read_me)

    def test_a_style_from_a_file(self):
        self.assertEqual(styles.style_value('cockpit'), 'cockpit')
        for value in (None, '', 'Cockpit', 'neon', 3, ['minimal']):
            self.assertIsNone(styles.style_value(value))

    def test_a_sections_own_style_wins_over_the_global_one(self):
        self.assertEqual(styles.style_of(None, 'minimal').name, 'minimal')
        self.assertEqual(styles.style_of('broadcast', 'minimal').name, 'broadcast')
        self.assertEqual(styles.style_of(None).name, 'classic')
        self.assertEqual(styles.style_of('gone', 'also gone').name, 'classic')

    def test_the_font_its_own_then_its_styles_then_the_global_one(self):
        broadcast, classic = styles.STYLES['broadcast'], styles.STYLES['classic']
        self.assertEqual(styles.section_family('Teko', broadcast), 'Teko')
        self.assertEqual(styles.section_family('', broadcast), '')  # the system font, chosen
        self.assertEqual(styles.section_family(None, broadcast), 'Barlow Condensed')
        self.assertIsNone(styles.section_family(None, classic))

    def test_a_heading_for_the_broadcast_strip(self):
        from turbohud.core.hud import Row

        driver = Row('Driver', 'small', 'accent', middle='Best', right='Last', lead='Gap')
        lap = Row('Lap 3/10', 'title')
        row = Row('1. A driver', 'medium')
        self.assertTrue(styles.has_heading([driver, row]))  # the Standings' column names
        self.assertTrue(styles.has_heading([lap, row]))
        self.assertFalse(styles.has_heading([lap]))  # nothing under it: a banner, not a heading
        self.assertFalse(styles.has_heading([row, row]))
        self.assertFalse(styles.has_heading([Row('Fuel', 'small'), row]))

    def test_lit_cells(self):
        self.assertEqual(
            [styles.lit_count(f) for f in (-1, 0, 0.01, 0.5, 0.94, 1, 2)], [0, 0, 1, 5, 9, 10, 10]
        )

    def test_a_cell_bar_drains_smoothly(self):
        # Asked for by the user on 2026-12-08: Vehicle status's bars drained a whole cell at a time.
        self.assertEqual(styles.segment_shares(0.55, 10), [1.0] * 5 + [0.5] + [0.0] * 4)
        self.assertEqual(styles.segment_shares(1.2, 4), [1.0] * 4)
        self.assertEqual(styles.segment_shares(-1, 4), [0.0] * 4)
        lit = [sum(styles.segment_shares(fill / 100)) for fill in range(101)]
        self.assertEqual(lit, sorted(lit))  # never a step back as it fills
        self.assertEqual(len(set(lit)), 101)  # a new width at every percent, not 11 steps

    def test_cells_fill_the_width_with_even_gaps(self):
        boxes = styles.segment_boxes(10, 120, 10)
        self.assertEqual(len(boxes), 10)
        self.assertAlmostEqual(boxes[0][0], 10)
        self.assertAlmostEqual(boxes[-1][0] + boxes[-1][1], 130)
        gaps = {round(b[0] - (a[0] + a[1]), 6) for a, b in itertools.pairwise(boxes)}
        self.assertEqual(len(gaps), 1)
        self.assertGreater(gaps.pop(), 0)

    def test_rev_dots_in_a_row_and_never_overlapping(self):
        centres, radius = styles.dot_centres(0, 100, 30)
        self.assertEqual(len(centres), 10)
        self.assertAlmostEqual(centres[0], 5)
        self.assertLess(2 * radius, centres[1] - centres[0])

    def test_a_thin_line_in_the_middle_of_its_bar(self):
        self.assertEqual(styles.line_band(10, 10), (13.0, 4.0))
        self.assertEqual(styles.line_band(0, 3), (0.5, 2.0))  # at least 2 px
        self.assertEqual(styles.line_band(0, 1), (0.0, 1))  # never past its bar


class LayoutTests(unittest.TestCase):
    """The layouts as in the concepts (asked for by the user on 2026-12-06), doing all Classic does:
    the same rows, colours, bars and options, only placed otherwise."""

    @staticmethod
    def section(name, **changes):
        from turbohud.core.hud import RACE_SECTIONS

        return replace(next(s for s in RACE_SECTIONS if s.name == name), **changes)

    def test_styled_standings_get_the_lap_on_top_and_their_positions_apart(self):
        from turbohud.core.hud import Row

        lap = Row('Lap 10/15  -  7:14 left', 'title', tail=' · Leader 11', tail_color='text@1.00')
        heading = Row('Driver', 'small', 'accent', right='Last', right_color='accent')
        driver = Row(' 12. Ada Example', 'small', right='1:22.157', class_color='#2f7bff')
        # The Arena standings: no lap, the kind of event in its place (the user, 2026-12-23).
        lap_row = Row('Lap 1/5  -  7:14 left', 'title', tail=' · Leader 2')
        arena = {'lap': [lap_row], 'arenatimes': [heading, driver], 'eventkind': [Row('SOCCER', 'small')]}
        title = styles.list_with_lap(arena, styles.BROADCAST_LIST, 'arenatimes')[0]
        self.assertEqual((title.text, title.tail), ('SOCCER  -  7:14 left', ''))
        head = styles.list_with_lap(arena, styles.COCKPIT_LIST, 'arenatimes')[0]
        self.assertEqual(head.band_text, 'SOCCER  ·  7:14 LEFT')
        # No flags in an arena event (the user, 2026-12-31), whichever Standings shows it: only FINISH.
        flags = {
            **arena,
            'laptimes': [heading, driver],
            'yellowflag': [Row('YELLOW', 'title')],
            'noflags': [Row('ARENA', 'small')],
        }
        for name in ('arenatimes', 'laptimes'):
            rows = styles.list_with_lap(flags, styles.COCKPIT_LIST, name)
            self.assertEqual((rows[0].band_label, rows[1:]), ('', [heading, driver]), name)
            over = {**flags, 'lap': [Row('Finished - 0 laps', 'title')]}
            self.assertEqual(styles.list_with_lap(over, styles.COCKPIT_LIST, name)[0].band_label, 'FINISH')
        words = str(styles.turbo_contents(arena, 'arenatimes', styles.TURBO_LIST)[0])
        self.assertIn('7:14 LEFT', words)
        self.assertNotIn('LAP', words)
        for text, left in (
            ('Lap 3', ''),
            ('Spectating  -  Lap 1/5  -  time is up', 'time is up'),
            ('Finished - 0 laps', 'Finished'),
        ):
            self.assertEqual(styles.without_lap(Row(text, 'title')).text, left)
        rows = styles.list_with_lap({'lap': [lap], 'laptimes': [heading, driver]})
        self.assertEqual(rows, [lap, heading, driver])
        self.assertEqual(
            styles.list_with_lap({'lap': [lap], 'laptimes': []}), []
        )  # no Standings: no lap either
        for name in ('broadcast', 'cockpit', 'minimal'):
            self.assertIn(styles.layout_of(name, 'laptimes'), styles.LIST_LAYOUTS)
            top, _heading, laid = styles.laid_out_rows(rows, styles.layout_of(name, 'laptimes'))
            # (Cockpit gets its head bar from list_with_lap with its layout: CockpitStandingsTests.)
            self.assertEqual(
                (top.text, top.right, top.style, top.tail),
                ('LAP 10/15', '7:14 LEFT', 'small', ' · Leader 11'),
            )
            self.assertTrue(styles.has_heading([top, laid]))  # Broadcast's strip behind it
            if name == 'broadcast':
                self.assertEqual((laid.text, laid.badge), (driver.text, ''))  # its own position as it was
            else:
                self.assertEqual(laid.badge, '12')
                self.assertTrue(laid.text.startswith(styles.BADGE_ROOM))
        section = styles.laid_out(self.section('laptimes'), styles.MINIMAL_LIST)
        top = section.samples[0][0]  # its box has room for the widest lap: the leader a lap ahead
        self.assertEqual((top.text, top.tail, top.right), ('LAP 13/13', ' · Leader 13', '21:00 LEFT'))
        layout = styles.COCKPIT_LIST
        (spectating,) = styles.laid_out_rows([Row('Spectating  -  Lap 3/10  -  7:14 left', 'title')], layout)
        self.assertEqual((spectating.text, spectating.right), ('SPECTATING · LAP 3/10', '7:14 LEFT'))
        (untimed,) = styles.laid_out_rows([Row('Spectating  -  Lap 3', 'title')], layout)
        self.assertEqual((untimed.text, untimed.right), ('SPECTATING · LAP 3', ''))
        from turbohud.core.hud import RULE_MIDDLE
        from turbohud.hud import painter

        # A badge's top (its middle 0.36 font sizes up) within its row's own room, below the class line above it.
        self.assertLess(0.36 + painter.BADGE_SIDE / 2, RULE_MIDDLE)
        self.assertEqual(styles.layout_of('classic', 'laptimes'), '')

    def test_a_cockpit_car_status_box_is_its_panel_of_gauges_its_corner_kept(self):
        from turbohud.core.hud import GAUGES_STACKED, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        for stacked in (False, True):
            layout = styles.layout_of('cockpit', 'carstatus', stacked=stacked)
            section = styles.laid_out(self.section('carstatus'), layout)
            self.assertEqual(section.layout == GAUGES_STACKED, stacked)
            fitted = text_box(section, (0, 0, 0, 0), 15, measure, ink)
            wide = text_box(section, (3441, 239, 2000, 600), 15, measure, ink, True, True)
            self.assertEqual(wide, (3441, 239, *fitted[2:]))  # no room left over, nothing moved

    def test_a_car_status_box_is_as_tall_as_the_rows_the_race_shows(self):
        # Reported by the user on 2026-12-06: the panel, drawn to its rows, shorter than its box.
        from turbohud.core.hud import Row, car_status_section, status_kinds, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        rows = [
            Row('Tires 62%  ~15.1 laps', 'medium'),
            Row('Fuel 62.0%', 'medium'),
            Row('Finish +4.8 laps', 'medium'),
        ]
        self.assertEqual(status_kinds(rows), ('Tires', 'Fuel', 'Finish'))
        self.assertEqual(status_kinds([]), ())
        base = self.section('carstatus')
        fewer = car_status_section(base, ('Tires',))
        self.assertEqual([row.text.split()[0] for row in fewer.samples[0]], ['Tires'])
        self.assertIs(car_status_section(base, ('Draft',)), base)  # none of its kinds: as it is
        for style in ('classic', 'broadcast', 'cockpit', 'minimal'):
            layout = styles.layout_of(style, 'carstatus')
            full = text_box(styles.laid_out(base, layout), (0, 0, 0, 0), 15, measure, ink)
            one = styles.laid_out(fewer, layout)
            box = text_box(one, (5, 7, full[2] + 100, full[3]), 15, measure, ink, True, False)
            if layout == styles.COCKPIT_GAUGES:
                # Its gauges side by side, the box exactly its panel: one gauge, as tall and narrower.
                self.assertEqual(box[3], full[3])
                self.assertLess(box[2], full[2])
            else:
                self.assertLess(box[3], full[3], style)  # shorter: fitted to the one row
                self.assertEqual(box[:3], (5, 7, full[2] + 100), style)  # its corner and added width kept

    def test_move_modes_check_keeps_a_rows_fitted_box_as_resized(self):
        # Reported for the Mac on 2026-12-07: a section resized in move mode went back to its size a moment later.
        # The check measured a box fitted to the race's rows by its 20 samples and put it back to their height.
        from turbohud.core.hud import first_rows, kept_box, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        for name in ('laptimes', 'players'):
            laid = self.section(name)
            rows = max(len(laid.samples[0]) - 3, 1)
            fitted = text_box(first_rows(laid, rows), (0, 0, 0, 0), 20, measure, ink)
            wider = (fitted[0], fitted[1], fitted[2] + 60, fitted[3])  # room added at its edge
            kept = kept_box(laid, (rows, fitted[3]), wider, 20, measure, ink)
            self.assertEqual(kept[3], fitted[3], name)  # the height the race's rows give it
            if not laid.snug:  # the Standings end at their last column, whatever room is added
                self.assertEqual(kept, wider, name)
            self.assertGreater(kept_box(laid, None, wider, 20, measure, ink)[3], wider[3], name)  # as it was

    def test_a_nearby_cars_box_is_as_tall_as_its_cars(self):
        # Reported by the user on 2026-12-06: the box stayed as it was with fewer cars ahead or behind, and with
        # the short list (the leader, the car ahead, you, the car behind).
        from turbohud.app import ROW_FITTED
        from turbohud.core.hud import first_rows, players_section, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        self.assertIn('players', ROW_FITTED)  # refitted to its rows at each frame, as the Standings
        base = self.section('players')
        for short in (False, True):
            laid = players_section(base, short)
            held = len(laid.samples[0])
            full = text_box(laid, (0, 0, 0, 0), 20, measure, ink)
            fewer = text_box(
                first_rows(laid, held - 1), (0, 0, full[2], full[3]), 20, measure, ink, True, False
            )
            self.assertLess(fewer[3], full[3], short)  # P1, say: no car ahead
            again = text_box(first_rows(laid, held), (0, 0, full[2], fewer[3]), 20, measure, ink, True, False)
            self.assertEqual(again[3], full[3], short)  # all its cars again: as tall as before

    def test_a_session_points_box_of_every_driver_is_as_tall_as_its_drivers(self):
        # Asked for by the user on 2026-12-24: fitted to the drivers there are, in Turbo under its heading.
        from turbohud.app import ROW_FITTED
        from turbohud.core.hud import first_rows, points_section, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        self.assertIn('points', ROW_FITTED)
        made = points_section(self.section('points'), True)
        for style in styles.STYLE_NAMES:
            laid = styles.laid_out(made, styles.layout_of(style, 'points'))
            heading = len(laid.samples[0]) - len(made.samples[0])
            self.assertEqual(heading, int(style == styles.TURBO), style)
            tall = [
                text_box(first_rows(laid, heading + n), (0, 0, 0, 0), 20, measure, ink)[3]
                for n in (4, 12, 20)
            ]
            self.assertLess(tall[0], tall[1], style)
            self.assertLess(tall[1], tall[2], style)
            short = styles.laid_out(self.section('points'), styles.layout_of(style, 'points'))
            self.assertEqual(tall[0], text_box(short, (0, 0, 0, 0), 20, measure, ink)[3], style)

    def test_a_standings_box_is_as_tall_as_its_drivers(self):
        # Asked for by the user on 2026-12-06: its background as high as there are drivers, not 20.
        from turbohud.core.hud import content_shift, first_rows, font_scale, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        base = self.section('laptimes')
        held = len(base.samples[0])
        self.assertIs(first_rows(base, held), base)
        self.assertIs(first_rows(base, held + 5), base)
        self.assertIs(first_rows(base, 0), base)
        self.assertEqual(len(first_rows(base, 5).samples[0]), 5)
        for style in ('classic', 'broadcast', 'cockpit', 'minimal'):
            laid = styles.laid_out(base, styles.layout_of(style, 'laptimes'))
            full = text_box(laid, (0, 0, 0, 0), 20, measure, ink)
            twelve = text_box(first_rows(laid, 12), (0, 0, full[2], full[3]), 20, measure, ink, True, False)
            self.assertLess(twelve[3], full[3], style)
            self.assertEqual(twelve[2], full[2], style)  # its width as it is
            # Placed by its fitted rows it sits as the full list does in its full box; placed by its 20 samples it
            # went up, its top cut off (reported by the user on 2026-12-06 with 12 drivers).
            scale = font_scale(20)
            at_top = content_shift(laid, full[3], scale, ink)
            self.assertEqual(content_shift(first_rows(laid, 12), twelve[3], scale, ink), at_top, style)
            self.assertLess(content_shift(laid, twelve[3], scale, ink), at_top, style)

    def test_a_standings_box_with_classes_has_their_room(self):
        # Reported by the user on 2026-12-07: with room between the classes (RULE_GAP) the box, fitted by its
        # samples without class lines, cut off the last driver.
        from dataclasses import replace

        from turbohud.core.hud import first_rows, fitted_rows, kept_box, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        base = self.section('laptimes')
        for style in ('classic', 'broadcast', 'cockpit', 'minimal'):
            laid = styles.laid_out(base, styles.layout_of(style, 'laptimes'))
            count = 12
            rules = (
                ('',) * 2 + ('GT3',) + ('',) * 5 + ('GT4',) + ('',) * 3
            )  # a header row first, as the race's
            race_rows = tuple(
                replace(row, rule=rule) for row, rule in zip(laid.samples[0][:count], rules, strict=True)
            )
            needed = text_box(replace(laid, samples=(race_rows,)), (0, 0, 0, 0), 20, measure, ink)
            fitted = text_box(first_rows(laid, count, rules), (0, 0, 0, 0), 20, measure, ink)
            plain = text_box(first_rows(laid, count), (0, 0, 0, 0), 20, measure, ink)
            self.assertEqual(fitted[3], needed[3], style)  # every row in, the last driver too
            self.assertGreater(fitted[3], plain[3], style)
            self.assertIs(fitted_rows(laid, None), laid)
            self.assertEqual(fitted_rows(laid, (count, fitted[3], rules)), first_rows(laid, count, rules))
            self.assertEqual(
                kept_box(laid, (count, fitted[3], rules), fitted, 20, measure, ink)[3], fitted[3], style
            )
        full = len(base.samples[0])
        self.assertIsNot(
            first_rows(base, full, ('', 'GT3')), base
        )  # all its rows, the class lines still put on

    def test_which_sections_a_style_lays_out(self):
        self.assertEqual(styles.layout_of('minimal', 'carstatus'), styles.MINIMAL_STATUS)
        self.assertEqual(styles.layout_of('minimal', 'speed'), styles.MINIMAL_SPEED)
        for style, name in (('classic', 'carstatus'), ('broadcast', 'times'), ('minimal', 'times')):
            self.assertEqual(styles.layout_of(style, name), '')
        # With Mid text, Vehicle status centred as before; the speed is centred in any layout.
        self.assertEqual(styles.layout_of('minimal', 'carstatus', centred=True), '')
        self.assertEqual(styles.layout_of('minimal', 'speed', centred=True), styles.MINIMAL_SPEED)
        self.assertEqual(styles.layout_of('broadcast', 'speed', centred=True), styles.BROADCAST_BAR)

    def test_broadcast_car_status_under_a_car_heading_name_left_value_right(self):
        from turbohud.core.hud import Row

        self.assertEqual(styles.layout_of('broadcast', 'carstatus'), styles.BROADCAST_STATUS)
        self.assertEqual(styles.layout_of('broadcast', 'carstatus', centred=True), '')  # Mid text: as before
        health = Row(
            'Health 78%', 'medium', 'lift', tail='  less downforce', tail_color='lift', level=(0.78, 'lift')
        )
        fuel = Row('Fuel 62.0%', 'medium', tail='  ~9.9 laps', tail_color='ahead', level=(0.62, 'ahead'))
        finish = Row('Finish +4.8 laps', 'medium', 'ahead')
        laid = styles.laid_out_rows([health, fuel, finish], styles.BROADCAST_STATUS)
        self.assertEqual(laid[0], styles.CAR_HEADING)
        self.assertFalse(styles.has_heading(laid))  # a quiet label, no accent strip
        self.assertEqual(
            (laid[1].text, laid[1].right, laid[1].right_color), ('Health', '78%  less downforce', 'lift')
        )
        self.assertEqual(laid[1].level, (0.78, 'lift'))  # its bar kept
        self.assertEqual((laid[2].right, laid[2].right_color), ('62.0%  ~9.9 laps', 'ahead'))
        self.assertEqual((laid[3].text, laid[3].right, laid[3].right_color), ('Finish', '+4.8 laps', 'ahead'))
        self.assertEqual(styles.laid_out_rows([], styles.BROADCAST_STATUS), [])  # nothing shown: no heading

    def test_minimal_standings_names_and_headings_in_capitals(self):
        from turbohud.core.hud import Row

        self.assertEqual(styles.layout_of('minimal', 'laptimes'), styles.MINIMAL_LIST)
        heading = Row('Driver', 'small', 'accent', right='Last', middle='Best', lead='Gap', overall='Ovr')
        driver = Row(' 1. Ada Example', 'small', right='1:22.157', tag='abc', own=True)
        laid_heading, laid_driver = styles.laid_out_rows([heading, driver], styles.MINIMAL_LIST)
        self.assertEqual(
            (
                laid_heading.text,
                laid_heading.right,
                laid_heading.middle,
                laid_heading.lead,
                laid_heading.overall,
            ),
            ('DRIVER', 'LAST', 'BEST', 'GAP', 'OVR'),
        )
        self.assertEqual((laid_driver.text, laid_driver.badge), (styles.BADGE_ROOM + 'ADA EXAMPLE', '1'))
        self.assertEqual((laid_driver.right, laid_driver.tag, laid_driver.own), ('1:22.157', 'abc', True))

    def test_the_apps_section_is_left_as_it_is(self):
        section = self.section('carstatus')
        laid = styles.laid_out(section, styles.MINIMAL_STATUS)
        self.assertEqual(section.layout, '')
        self.assertEqual(laid.layout, styles.MINIMAL_STATUS)
        self.assertNotEqual(laid.samples, section.samples)
        self.assertEqual(styles.laid_out(section, ''), section)
        self.assertEqual((laid.spacing, laid.tint_to_rows), (section.spacing, section.tint_to_rows))

    def test_minimal_car_status_keeps_each_rows_value_colour_note_and_bar(self):
        from turbohud.core.hud import Row

        rows = [
            Row(
                'Health 78%',
                'medium',
                'lift',
                tail='  less downforce',
                tail_color='lift',
                level=(0.78, 'lift', 'health'),
            ),
            Row('Tires 62%  ~15.1 laps', 'medium', level=(0.62, 'ahead', 'tires')),
            Row(
                'Fuel 62.0%',
                'medium',
                tail='  ~9.9 laps  +0.07%',
                tail_color='ahead',
                level=(0.62, 'ahead', 'fuel'),
            ),
            Row('Finish +4.8 laps', 'medium', 'ahead'),
            Row('Health 100%', 'medium'),
        ]
        laid = styles.laid_out_rows(rows, styles.MINIMAL_STATUS)
        shown = [(r.text, r.right, r.right_color, r.style, r.level) for r in laid]
        self.assertEqual(
            shown,
            [
                ('HEALTH', '78%', 'lift', 'medium', (0.78, 'lift', 'health')),
                ('', 'less downforce', 'lift', 'small', ()),
                ('TIRES', '62%', 'text', 'medium', (0.62, 'ahead', 'tires')),
                ('', '~15.1 laps', 'text', 'small', ()),
                ('FUEL', '62.0%', 'text', 'medium', (0.62, 'ahead', 'fuel')),
                ('', '~9.9 laps  +0.07%', 'ahead', 'small', ()),  # the saving colour, as Classic's
                ('FINISH', '+4.8 laps', 'ahead', 'medium', ()),
                ('HEALTH', '100%', 'text', 'medium', ()),  # no damage: no note
            ],
        )

    def test_the_bar_gear_white_and_red_near_the_shift(self):
        # The user (2026-12-06): in Broadcast the gear went from red to white as the revs rose.
        from turbohud.hud.painter import bar_gear_colour

        self.assertEqual(bar_gear_colour('text', '#ffffff', '#e10600'), '#ffffff')  # low revs: white
        self.assertEqual(bar_gear_colour('', '#ffffff', '#e10600'), '#ffffff')
        self.assertEqual(bar_gear_colour('behind', '#ffffff', '#e10600'), '#e10600')  # near the shift: red
        self.assertEqual(bar_gear_colour('lift', '#ffffff', '#e10600'), '#ffffff')  # no yellow (2026-12-09)
        # With the rev bar's share (the user, 2026-12-07: seamless; 2026-12-09: white until the red lights).
        self.assertEqual(bar_gear_colour('text', '#ffffff', '#e10600', 0.3), '#ffffff')
        self.assertEqual(bar_gear_colour('lift', '#ffffff', '#e10600', 0.7), '#ffffff')
        self.assertEqual(bar_gear_colour('behind', '#ffffff', '#e10600', 1.0), '#e10600')

    def test_the_gear_is_white_until_the_red_rev_lights(self):
        # The user (2026-12-09): white the whole time, gliding from white to red in the red (no yellow).
        from turbohud.core.race import REV_LIGHTS, gear_colour, rev_lights

        for share in (0.0, 0.45, 0.65, 0.75, 0.85):
            self.assertEqual(gear_colour(share), 'text', share)  # green and yellow lights: white
            self.assertNotIn(REV_LIGHTS[-1], rev_lights(share))  # no red light lit yet
        self.assertIn(REV_LIGHTS[-1], rev_lights(0.86))  # the first red light: the glide begins
        between = gear_colour(0.9)
        self.assertNotIn(between, ('text', '#ffffff', REV_LIGHTS[-1]))  # on its way from white to red
        self.assertEqual(gear_colour(0.95), REV_LIGHTS[-1])  # both red lights: red
        self.assertEqual(gear_colour(1.0), REV_LIGHTS[-1])

    def test_the_gear_colour_glides(self):
        from itertools import pairwise

        from turbohud.core.hud import gear_blend

        def rgb(colour):
            return [int(colour[i : i + 2], 16) for i in (1, 3, 5)]

        shares = [0.8 + step / 200 for step in range(41)]
        colours = [rgb(gear_blend(share, '#ffffff', '#ff6b6b')) for share in shares]
        for before, after in pairwise(colours):
            self.assertLessEqual(
                max(abs(a - b) for a, b in zip(before, after)), 40
            )  # no jump from step to step
        middle = rgb(gear_blend(0.9, '#ffffff', '#ff6b6b'))
        self.assertTrue(rgb('#ff6b6b')[1] < middle[1] < 255)  # halfway from white to red

    def test_minimal_speed_side_by_side_keeps_each_rows_colour_and_the_options(self):
        from turbohud.core.hud import LAP_SLOT, Row, speed_parts, speed_section

        gear = Row('5', 'big', 'behind')  # red near the shift, as in Classic
        speed = Row('154', 'medium', 'lift', tail=' km/h', tail_color='lift', slot='000')
        lap = Row('1:18.4', 'big', 'accent')
        rows = styles.speed_with_lap({'speed': [gear, speed], 'current': [lap]})
        laid = styles.laid_out_rows(rows, styles.MINIMAL_SPEED)
        parts = speed_parts(laid)
        self.assertEqual(parts['gear'], gear)
        self.assertEqual(
            (parts['speed'].text, parts['speed'].tail, parts['speed'].color), ('154', ' KM/H', 'lift')
        )
        self.assertEqual(
            (parts['lap'].text, parts['lap'].color, parts['lap'].slot), ('1:18.4', 'accent', LAP_SLOT)
        )
        self.assertEqual(
            set(speed_parts(styles.laid_out_rows([speed], styles.MINIMAL_SPEED))), {'speed'}
        )  # no gear
        self.assertEqual(styles.speed_with_lap({'current': [lap]}), [])  # no speed (menus): nothing
        section = speed_section(self.section('speed'), True, True)
        laid_section = styles.laid_out(section, styles.MINIMAL_SPEED)
        self.assertTrue(laid_section.pedals and laid_section.steer)  # pedal bars and steering stay
        self.assertFalse(laid_section.level)  # its lights above the gear, no room for them below
        self.assertEqual(set(speed_parts(laid_section.samples[0])), {'gear', 'speed', 'lap'})

    def test_broadcast_bar_takes_the_lap_and_the_delta_and_keeps_each_colour(self):
        from turbohud.core.hud import BAR_DELTA_SLOT, Row, speed_parts, speed_section

        self.assertEqual(styles.layout_of('broadcast', 'speed'), styles.BROADCAST_BAR)
        gear = Row('5', 'big', 'behind')
        speed = Row('154', 'medium', 'lift', tail=' km/h', tail_color='lift', slot='000')
        lap = Row('1:18.4', 'big', 'accent')
        delta = Row('−0.42', 'medium', 'ahead', tail=' vs best', tail_color='ahead', slot='+00.00')
        contents = {'speed': [gear, speed], 'current': [lap], 'delta': [delta]}
        parts = speed_parts(
            styles.laid_out_rows(styles.speed_with_lap(contents, delta=True), styles.BROADCAST_BAR)
        )
        self.assertEqual(parts['gear'], gear)
        self.assertEqual((parts['speed'].text, parts['speed'].tail), ('154', ' KM/H'))
        self.assertEqual((parts['lap'].text, parts['lap'].color), ('1:18.4', 'accent'))
        self.assertEqual(
            (parts['delta'].text, parts['delta'].color, parts['delta'].tail), ('−0.42', 'ahead', '')
        )
        none_yet = styles.speed_with_lap({**contents, 'delta': [Row('vs best  -', 'medium')]}, delta=True)
        self.assertEqual(
            speed_parts(none_yet)['delta'], Row('-', 'big', slot=BAR_DELTA_SLOT)
        )  # no best lap yet
        self.assertNotIn('delta', speed_parts(styles.speed_with_lap(contents)))  # Minimal: no delta

        # With the delta bar's view, its steady colour and eased number (the user, 2026-12-07: the block changed
        # colour fast, undecided): its trend, green -1 to red 1, fading over in between.
        from turbohud.core.race import DeltaBarView

        def bar_delta(trend):
            view = DeltaBarView(0.2, trend, '−0.40')
            return speed_parts(styles.speed_with_lap({**contents, 'deltaview': view}, delta=True))['delta']

        self.assertEqual((bar_delta(-1.0).text, bar_delta(-1.0).color), ('−0.40', styles.BAR_DELTA_GREEN))
        self.assertEqual(bar_delta(1.0).color, styles.BAR_DELTA_RED)  # losing, though the number reads ahead
        self.assertNotIn(bar_delta(0.0).color, (styles.BAR_DELTA_GREEN, styles.BAR_DELTA_RED))  # fading over
        laid = styles.laid_out(speed_section(self.section('speed'), True, True), styles.BROADCAST_BAR)
        self.assertTrue(laid.pedals and laid.steer)
        self.assertFalse(laid.level)
        self.assertEqual(set(speed_parts(laid.samples[0])), {'gear', 'speed', 'lap', 'delta'})

    def test_cockpit_dial_only_with_the_gear_and_takes_a_text_size(self):
        from turbohud.core.hud import font_for_height, speed_section, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        self.assertEqual(styles.layout_of('cockpit', 'speed'), styles.COCKPIT_RING)
        plain = speed_section(self.section('speed'), False)
        self.assertEqual(styles.laid_out(plain, styles.COCKPIT_RING).layout, '')  # no gear: as it comes
        for steer in (True, False):
            section = styles.laid_out(speed_section(self.section('speed'), True, steer), styles.COCKPIT_RING)
            self.assertEqual(section.layout, styles.COCKPIT_RING)
            self.assertTrue(section.pedals and not section.level)
            small = text_box(section, (0, 0, 0, 0), 14, measure, ink)
            big = text_box(section, (0, 0, 0, 0), 28, measure, ink)
            self.assertGreater(big[2], small[2])
            self.assertEqual(font_for_height(section, big[3], ink), 28, steer)

    def test_leader_banner_in_two_rows_in_broadcast_and_minimal(self):
        from turbohud.core.hud import Row, font_for_height, text_box

        row = Row('New Race Leader  -  Ada Example', 'title', '#ffffff', centred=True)
        for layout in (styles.BROADCAST_LEADER, styles.MINIMAL_LEADER):
            title, name = styles.laid_out_rows([row], layout)
            self.assertEqual((title.text, title.style, title.color), ('NEW RACE LEADER', 'small', 'accent'))
            self.assertEqual((name.text, name.style, name.color), ('ADA EXAMPLE', 'title', '#ffffff'))
        self.assertEqual(styles.layout_of('broadcast', 'leader'), styles.BROADCAST_LEADER)
        self.assertEqual(styles.layout_of('minimal', 'leader'), styles.MINIMAL_LEADER)
        self.assertEqual(styles.layout_of('cockpit', 'leader'), styles.COCKPIT_BANNER)  # its title on a box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        section = styles.laid_out(self.section('leader'), styles.BROADCAST_LEADER)
        small = text_box(section, (0, 0, 0, 0), 14, measure, ink)
        big = text_box(section, (0, 0, 0, 0), 28, measure, ink)
        self.assertGreater(big[2], small[2])
        self.assertEqual(font_for_height(section, big[3], ink), 28)

    def test_broadcast_bar_box_is_wide_and_takes_a_text_size(self):
        from turbohud.core.hud import font_for_height, speed_section, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        for gear, steer in ((True, True), (True, False), (False, False)):
            section = styles.laid_out(speed_section(self.section('speed'), gear, steer), styles.BROADCAST_BAR)
            small = text_box(section, (0, 0, 0, 0), 14, measure, ink)
            big = text_box(section, (0, 0, 0, 0), 28, measure, ink)
            self.assertGreater(small[2], 4 * small[3])
            self.assertGreater(big[2], small[2])
            self.assertEqual(font_for_height(section, big[3], ink), 28, (gear, steer))

    def test_minimal_speed_box_is_wide_not_tall_and_takes_a_text_size(self):
        from turbohud.core.hud import font_for_height, speed_section, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        for gear, steer in ((True, True), (True, False), (False, False)):
            section = styles.laid_out(speed_section(self.section('speed'), gear, steer), styles.MINIMAL_SPEED)
            small = text_box(section, (0, 0, 0, 0), 14, measure, ink)
            big = text_box(section, (0, 0, 0, 0), 28, measure, ink)
            self.assertGreater(small[2], small[3])
            self.assertGreater(big[2], small[2])
            self.assertEqual(
                font_for_height(section, big[3], ink), 28, (gear, steer)
            )  # a drag to that height
        with_steer = styles.laid_out(speed_section(self.section('speed'), True, True), styles.MINIMAL_SPEED)
        without = styles.laid_out(speed_section(self.section('speed'), True, False), styles.MINIMAL_SPEED)
        self.assertGreater(
            text_box(with_steer, (0, 0, 0, 0), 18, measure, ink)[3],
            text_box(without, (0, 0, 0, 0), 18, measure, ink)[3],
        )

    def test_row_bands_follow_each_other(self):
        from turbohud.core.hud import Row, hud_lines

        lines = hud_lines(
            [Row('Driver', 'small', 'accent')] + [Row(f'{i}. A driver', 'small') for i in range(1, 5)]
        )
        bands = styles.row_bands(lines, lambda size: size * 0.7)
        self.assertEqual(len(bands), 5)
        for (top, bottom), line in zip(bands, lines):
            self.assertLess(top, line.baseline - line.size * 0.7)
            self.assertGreater(bottom, line.baseline)
        for (_top, bottom), (top, _bottom) in itertools.pairwise(bands):
            self.assertAlmostEqual(bottom, top)  # no gap, no overlap

    def test_the_classes_stand_apart_with_their_line_clear_of_the_bands(self):
        # The user (2026-12-07): the watched driver's band overlapped the line between two classes.
        from turbohud.core.hud import RULE_GAP, Row, hud_lines, rule_height

        rows = [Row('1. A driver', 'small', rule='GT3'), Row('2. A driver', 'small')]
        rows += [Row('3. A driver', 'small', rule='GT4'), Row('4. A driver', 'small')]
        lines = hud_lines(rows)
        plain = hud_lines([Row(f'{i}. A driver', 'small') for i in range(1, 5)])
        steps = [b.baseline - a.baseline for a, b in itertools.pairwise(lines)]
        plain_steps = [b.baseline - a.baseline for a, b in itertools.pairwise(plain)]
        self.assertEqual(steps[0], plain_steps[0])  # within a class as before
        self.assertEqual(steps[1] - plain_steps[1], round(RULE_GAP * lines[2].size))  # a little apart
        bands = styles.row_bands(lines, lambda size: size * 0.7)
        line_y = rule_height(lines[2])
        self.assertLess(bands[1][1], line_y)  # the band above ends before the line
        self.assertGreater(bands[2][0], line_y)  # the class's first row's begins after it
        self.assertAlmostEqual(bands[2][0] - bands[1][1], RULE_GAP * lines[2].size)
        self.assertGreater(bands[0][0], rule_height(lines[0]))  # the first class's line clear too

    def test_the_cockpit_card_takes_the_lap_sections_rows_in_their_colours(self):
        from turbohud.core.hud import Row

        current = Row('1:18.4', 'big', 'text')
        times = Row('Last 1:22.935   ', 'medium', '#c77dff', tail='Best 1:21.569', tail_color='#5ee07a')
        rows = styles.card_rows({'current': [current], 'times': [times], 'speed': [Row('1', 'big')]})
        self.assertEqual(rows, [current, times])
        lap, pairs = styles.card_parts(rows)
        self.assertEqual(lap, ('1:18.4', 'text'))
        self.assertEqual(pairs, [('Last', '1:22.935', '#c77dff'), ('Best', '1:21.569', '#5ee07a')])
        self.assertEqual(styles.card_parts([]), (None, []))
        finished = Row('Best lap   ', 'medium', tail='Last 1:22.935', tail_color='accent')
        self.assertEqual(
            styles.card_parts([finished])[1], [('Best', 'lap', 'text'), ('Last', '1:22.935', 'accent')]
        )

    def test_only_the_delta_bars_own_style_change_makes_it_taller(self):
        # Reported by the user on 2026-12-26: their lower delta bar grew as My laps got another style.
        self.assertFalse(styles.needs_card_room('times', None))
        self.assertFalse(styles.needs_card_room('times', 'minimal'))
        self.assertTrue(styles.needs_card_room('deltabar', 'minimal'))
        self.assertTrue(styles.needs_card_room(None, None))  # the global style, which it follows
        self.assertFalse(styles.needs_card_room(None, 'minimal'))  # it does not

    def test_the_delta_bar_gets_its_height_back_as_it_leaves_a_card_style(self):
        # Asked for by the user on 2026-12-26: trying styles on it left it taller.
        minimal = round(800 * styles.MINIMAL_DELTA_SHARE)
        cockpit = styles.card_height(800, 100)
        height, grown = 100, None
        for style, expected in (
            ('minimal', minimal),
            ('cockpit', cockpit),
            ('minimal', minimal),  # less room than Cockpit's
            ('broadcast', 100),
            ('cockpit', cockpit),
            ('turbo', 100),
            ('classic', 100),
        ):
            height, grown = styles.card_room_height(800, height, style, grown)
            self.assertEqual(height, expected, style)
        _height, grown = styles.card_room_height(800, 100, 'cockpit')
        self.assertEqual(
            styles.card_room_height(800, 150, 'classic', grown), (150, None)
        )  # sized by hand since
        self.assertEqual(styles.card_room_height(700, cockpit, 'classic', grown), (cockpit, None))
        self.assertEqual(styles.card_room_height(800, 400, 'cockpit'), (400, None))  # tall enough already

    def test_the_cockpit_card_room_and_parts(self):
        self.assertEqual(styles.card_height(360, 36), 108)
        self.assertEqual(styles.card_height(360, 140), 140)  # a taller box stays

    def test_the_standings_rows_say_which_is_yours_and_each_class(self):
        from turbohud.core.class_registry import CLASS_TAGS
        from turbohud.core.preview import preview_sections

        assets = str(Path(__file__).resolve().parents[1] / 'assets')
        rows = preview_sections(assets, classes=True, class_tags=tuple(CLASS_TAGS))['laptimes'][2:]
        self.assertEqual(sum(row.own for row in rows), 1)
        self.assertEqual(next(row for row in rows if row.own).color, 'accent')  # as before
        self.assertEqual(len({row.class_color for row in rows}), 2)  # GT3 and GT4
        single = preview_sections(assets)['laptimes'][2:]
        self.assertEqual({row.class_color for row in single}, {''})

    def test_cockpit_car_status_as_gauge_cards_keeps_each_rows_value_colour_note_and_bar(self):
        from turbohud.core.hud import Row

        self.assertEqual(styles.layout_of('cockpit', 'carstatus'), styles.COCKPIT_GAUGES)
        rows = [
            Row(
                'Health 78%',
                'medium',
                'lift',
                tail='  less downforce',
                tail_color='lift',
                level=(0.78, 'lift', 'health'),
            ),
            Row(
                'Fuel 62.0%',
                'medium',
                tail='  ~9.9 laps  +0.07%',
                tail_color='ahead',
                level=(0.62, 'ahead', 'fuel'),
            ),
            Row('Finish +4.8 laps', 'medium', 'ahead'),
        ]
        cards = [
            (r.text, r.right, r.right_color, r.tail, r.tail_color, r.level)
            for r in styles.laid_out_rows(rows, styles.COCKPIT_GAUGES)
        ]
        self.assertEqual(
            cards,
            [
                ('Health', '78%', 'lift', 'less downforce', 'lift', (0.78, 'lift', 'health')),
                ('Fuel', '62.0%', 'text', '~9.9 laps  +0.07%', 'ahead', (0.62, 'ahead', 'fuel')),
                ('Finish', '+4.8', 'ahead', 'laps', 'ahead', ()),  # no ring: the number big, its unit below
            ],
        )

    def test_gauges_size_their_panel_side_by_side_or_one_under_another_and_take_a_text_size(self):
        from turbohud.core.hud import font_for_height, gauge_box, gauge_places, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        across = styles.laid_out(self.section('carstatus'), styles.COCKPIT_GAUGES)
        stacked = styles.laid_out(self.section('carstatus'), styles.COCKPIT_GAUGES_STACKED)
        for section in (across, stacked):
            small = text_box(section, (0, 0, 0, 0), 14, measure, ink)
            big = text_box(section, (0, 0, 0, 0), 28, measure, ink)
            self.assertGreater(big[2], small[2])
            self.assertGreater(big[3], small[3])
            self.assertEqual(font_for_height(section, big[3], ink), 28)  # a drag to that height: that size
        wide = text_box(across, (0, 0, 0, 0), 18, measure, ink)
        tall = text_box(stacked, (0, 0, 0, 0), 18, measure, ink)
        self.assertGreater(wide[2], 2 * wide[3])  # four gauges side by side: wide, not tall
        self.assertGreater(tall[3], tall[2])  # one under another: tall
        box = gauge_box(across.samples[0], 1.0, measure)
        self.assertEqual(gauge_places(2, box), [(0.0, 0.0), (box.width, 0.0)])
        middle = (500 - 2 * box.width) / 2
        self.assertEqual(gauge_places(2, box, 500, centred=True), [(middle, 0.0), (middle + box.width, 0.0)])
        box = gauge_box(stacked.samples[0], 1.0, measure, stacked=True)
        self.assertEqual(gauge_places(3, box), [(0.0, 0.0), (0.0, box.height), (0.0, 2 * box.height)])

    def test_one_under_another_only_for_the_cockpit_car_status(self):
        from turbohud.core.hud import Row

        self.assertEqual(
            styles.layout_of('cockpit', 'carstatus', stacked=True), styles.COCKPIT_GAUGES_STACKED
        )
        self.assertEqual(styles.layout_of('minimal', 'carstatus', stacked=True), styles.MINIMAL_STATUS)
        self.assertEqual(styles.layout_of('classic', 'carstatus', stacked=True), '')
        rows = styles.laid_out_rows(
            [Row('Tires 62%', 'medium', level=(0.62, 'ahead', 'tires'))], styles.COCKPIT_GAUGES_STACKED
        )
        self.assertEqual(
            (rows[0].text, rows[0].right, rows[0].level), ('Tires', '62%', (0.62, 'ahead', 'tires'))
        )

    def test_the_option_is_off_by_default_and_kept_in_the_settings(self):
        import json
        import tempfile
        from pathlib import Path

        from turbohud.core import settings as s

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(s.load_settings(path).gauges_stacked)
            s.save_settings(path, s.Settings(gauges_stacked=True))
            self.assertTrue(s.load_settings(path).gauges_stacked)
            path.write_text(json.dumps({'gauges_stacked': 1}))
            self.assertFalse(s.load_settings(path).gauges_stacked)


class SavedStyleTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.folder, ignore_errors=True))

    def test_the_global_style_and_each_sections_own_are_kept(self):
        path = self.folder / 'settings.json'
        places = {
            'laptimes': SectionPlace(0, 0, 200, 300, style='broadcast'),
            'speed': SectionPlace(0, 400, 200, 80),
        }
        save_settings(path, replace(Settings(), hud_style='minimal', sections=places))
        data = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(data['hud_style'], 'minimal')
        self.assertEqual(data['sections']['laptimes']['style'], 'broadcast')
        self.assertNotIn('style', data['sections']['speed'])  # the global one
        loaded = load_settings(path)
        self.assertEqual(loaded.hud_style, 'minimal')
        self.assertEqual(loaded.sections['laptimes'].style, 'broadcast')
        self.assertIsNone(loaded.sections['speed'].style)

    def test_classic_where_the_file_has_no_style_or_an_unknown_one(self):
        path = self.folder / 'settings.json'
        save_settings(path, Settings(sections={'speed': SectionPlace(0, 0, 200, 80)}))
        data = json.loads(path.read_text(encoding='utf-8'))
        del data['hud_style']
        data['sections']['speed']['style'] = 'neon'
        path.write_text(json.dumps(data), encoding='utf-8')
        loaded = load_settings(path)
        self.assertEqual(loaded.hud_style, 'classic')
        self.assertIsNone(loaded.sections['speed'].style)

    def test_a_layout_file_keeps_each_sections_style_and_the_global_one_it_was_made_in(self):
        places = {
            'laptimes': SectionPlace(0, 0, 200, 300, style='broadcast'),
            'speed': SectionPlace(0, 400, 200, 80),
        }
        made = presets.with_style(places, 'cockpit')
        self.assertEqual((made['laptimes'].style, made['speed'].style), ('broadcast', 'cockpit'))
        self.assertEqual(presets.with_style(places, 'classic'), places)  # nothing to write
        path = self.folder / 'layout.json'
        presets.save_file(path, made, (1920, 1080), 16)
        _size, read = presets.load_file(path)
        self.assertEqual((read['laptimes'].style, read['speed'].style), ('broadcast', 'cockpit'))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawnStyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])
        from turbohud.hud.painter import load_font_files

        # The styles' fonts, as the app loads them at start: else a style's font is measured in a stand-in.
        load_font_files(sorted((Path(__file__).resolve().parents[1] / 'assets' / 'fonts').glob('*.ttf')))

    def window(self, name, own=None, hud='classic', size=(300, 120)):
        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == name))
        self.addCleanup(window.close)
        window.own_style, window.hud_style = own, hud
        window.resize(*size)
        window.font = 16
        return window

    @staticmethod
    def image(window):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        window.draw(painter)
        painter.end()
        return image

    def test_the_heading_sits_in_the_middle_of_its_strip(self):
        # Reported by the user on 2026-12-08 with a screenshot: at line spacing 2.25 the Broadcast Standings'
        # strip went on far below its heading, the heading near its top.
        from PySide6.QtGui import QColor

        from turbohud.core.hud import Row, text_box
        from turbohud.hud.painter import shaded

        accent = QColor(shaded(styles.STYLES['broadcast'].accent))
        rows = [
            Row('Lap 10/15  -  7:14 left', 'title'),
            *(Row(f' {n}. Driver {n}', 'small', middle='1:08.380') for n in range(1, 6)),
        ]
        for spacing in (1.0, 2.25):
            window = self.window('laptimes', own='broadcast')
            window.section = replace(window.section, spacing=spacing)
            window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
            window.show_content(rows)
            image = self.image(window)

            def share(y, test, image=image):
                return sum(test(image.pixelColor(x, y)) for x in range(image.width())) / image.width()

            strip = [y for y in range(image.height()) if share(y, lambda c: c.rgb() == accent.rgb()) > 0.3]
            letters = [y for y in strip if share(y, lambda c: min(c.red(), c.green(), c.blue()) > 200) > 0]
            above, below = letters[0] - strip[0], strip[-1] - letters[-1]
            self.assertLessEqual(abs(above - below), 2, (spacing, above, below))

    def test_a_frames_rows_are_laid_out_once(self):
        # Asked for by the user on 2026-12-08: the Standings took most of the drawing time, its rows laid out
        # five times a frame. The same list of rows: the same lines; new rows: laid out anew.
        window = self.window('laptimes', hud='cockpit', size=(600, 500))
        from turbohud.core import hud

        rows = [hud.Row(' 1. Ann', 'small'), hud.Row(' 2. Bea', 'small')]
        first = window._lines(rows, 1.0)
        self.assertIs(window._lines(rows, 1.0), first)
        self.assertIsNot(window._lines(list(rows), 1.0), first)
        self.assertEqual(window._lines(list(rows), 1.0), first)
        self.assertNotEqual(window._lines(rows, 2.0), first)  # another text size
        section = window.laid
        self.assertIs(window._reserve(section, 1.0), window._reserve(section, 1.0))
        self.assertEqual(
            list(window._reserve(section, 1.0)), hud.hud_lines(hud.steady_rows(section.samples[0]), 1.0)
        )

    def test_the_kept_panel_looks_as_the_panel_drawn_directly(self):
        # The panel drawn once and kept (window.panel_image), on screens at any scaling.
        from PySide6.QtCore import QPointF, QRectF, Qt
        from PySide6.QtGui import QColor, QImage, QPainter, QPen

        from turbohud.core.styles import STYLES
        from turbohud.overlay.window import panel_image

        panel = STYLES['broadcast'].panel
        for edge, ratio in itertools.product(((), (255, 255, 255, 40)), (1.0, 1.5, 2.0)):
            size = (round(300 * ratio), round(200 * ratio))
            direct = QImage(*size, QImage.Format_ARGB32_Premultiplied)
            kept = QImage(*size, QImage.Format_ARGB32_Premultiplied)
            for image in (direct, kept):
                image.setDevicePixelRatio(ratio)
                image.fill(Qt.transparent)
            painter = QPainter(direct)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(QPen(QColor(*edge), 1) if edge else Qt.NoPen)
            painter.setBrush(QColor(*panel))
            painter.drawRoundedRect(QRectF(0, 0, 250.4, 200).adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
            painter.end()
            painter = QPainter(kept)
            painter.drawImage(QPointF(0, 0), panel_image(250.4, 200, 8, panel, edge, ratio))
            painter.end()
            self.assertEqual(direct, kept, (edge, ratio))
        self.assertIs(panel_image(10, 10, 4, panel, ()), panel_image(10, 10, 4, panel, ()))

    def test_a_window_takes_its_style_and_its_font(self):
        window = self.window('times', hud='cockpit')
        self.assertEqual((window.style.name, window.family), ('cockpit', 'Inter'))
        window.own_style = 'minimal'
        self.assertEqual((window.style.name, window.family), ('minimal', 'Rajdhani'))
        window.own_family = 'Teko'
        self.assertEqual(window.family, 'Teko')  # its own font still wins

    def test_a_sections_own_tint_strength_draws_its_tint_and_panel(self):
        # Asked for by the user on 2026-12-09: the tint's strength for each section, not only for all.
        from turbohud.core.hud import Row, text_box

        def alpha(hud, level, tint):
            window = self.window('players', hud=hud)
            window.backdrop = tint
            window.tint_level = level
            window.locked = True
            window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
            window.show_content([Row('P1  A driver', 'medium')], None, None, None, None, None)
            image = self.image(window)
            return image.pixelColor(2, image.height() // 2).alpha()

        for hud, tint in (('classic', True), ('broadcast', False)):  # its tint, a style's panel
            with self.subTest(hud=hud):
                weak, strong, global_ = alpha(hud, 10, tint), alpha(hud, 90, tint), alpha(hud, None, tint)
                self.assertLess(weak, global_)
                self.assertLess(global_, strong)

    def test_a_panel_style_draws_its_box_and_takes_no_group_tint(self):
        from turbohud.core.hud import Row

        window = self.window('times', size=(300, 60))
        window.show_content([Row('Last 1:02.345', 'medium')])
        window.backdrop = True
        self.assertTrue(window.tints_itself())
        self.assertEqual(self.image(window).pixelColor(150, 55).alpha(), 40)  # Classic's light tint
        window.own_style = 'broadcast'
        self.assertFalse(window.tints_itself())  # its panel is its own
        self.assertGreater(self.image(window).pixelColor(150, 55).alpha(), 200)
        window.own_style = 'minimal'
        window.backdrop = False
        self.assertEqual(self.image(window).pixelColor(150, 55).alpha(), 0)  # no box at all

    def test_the_broadcast_heading_strip(self):
        from turbohud.core.hud import Row

        window = self.window('times', own='broadcast', size=(300, 90))
        window.show_content([Row('Lap 3/10', 'title'), Row('Last 1:02.345', 'medium')])
        top = self.image(window).pixelColor(295, 4)
        self.assertGreater(top.red(), 150)  # its accent, red
        self.assertLess(top.green(), 60)

    def test_each_style_draws_the_delta_bar_its_own_way(self):
        from turbohud.core.race import DeltaBarView

        drawn = {}
        for name in styles.STYLE_NAMES:
            window = self.window('deltabar', own=name, size=(240, 50))
            window.delta_view = DeltaBarView(0.5, 1.0, '+0.42')
            image = self.image(window)
            self.assertTrue(
                any(image.pixelColor(x, y).alpha() for x in range(0, 240, 4) for y in range(0, 50, 4)), name
            )
            drawn[name] = bytes(image.constBits())
        self.assertEqual(len(set(drawn.values())), len(styles.STYLE_NAMES))

    def test_each_style_draws_the_level_bars_and_rev_lights(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud import painter
        from turbohud.overlay.window import window_flags  # noqa: F401  (Qt is set up)

        class Bar:
            x, y, width, height, fill, color = 0, 0, 100, 10, 0.5, 'ahead'

        looks = set()
        for name in styles.STYLE_NAMES:
            for revs in (False, True):
                image = QImage(100, 10, QImage.Format_ARGB32_Premultiplied)
                image.fill(Qt.transparent)
                with painter.styled(styles.STYLES[name]):
                    drawing = QPainter(image)
                    painter.draw_level(drawing, Bar(), revs)
                    drawing.end()
                looks.add(bytes(image.constBits()))
        # Rev lights differ only in the Minimal style (its dots); Broadcast Pro's cells lean (2026-12-10).
        self.assertEqual(len(looks), 7)
        self.assertEqual(painter.current_style().name, 'classic')  # outside `styled`

    def test_a_broadcast_bar_drains_inside_its_last_cell(self):
        # Asked for by the user on 2026-12-08: Vehicle status's bars lost a whole cell at a time. The rev lights
        # still light whole cells.
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud import painter
        from turbohud.overlay.window import window_flags  # noqa: F401  (Qt is set up)

        class Bar:
            x, y, width, height, fill, color = 0, 0, 200, 10, 0.55, 'ahead'

        def lit_row(revs):
            image = QImage(200, 10, QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            with painter.styled(styles.STYLES['broadcast']):
                drawing = QPainter(image)
                painter.draw_level(drawing, Bar(), revs)
                drawing.end()
            return [image.pixelColor(x, 5).alpha() > 150 for x in range(200)]

        (left, cell), *_ = [box for box in styles.segment_boxes(0, 200, styles.SEGMENTS)][5:6]
        smooth, stepped = lit_row(False), lit_row(True)
        self.assertTrue(smooth[int(left + cell * 0.25)])  # the sixth cell lit in its left half
        self.assertFalse(smooth[int(left + cell * 0.75)])  # and not in its right
        self.assertEqual(stepped[int(left + cell * 0.25)], stepped[int(left + cell * 0.75)])  # whole

    def test_a_layout_sizes_the_box_and_the_section_stays_the_apps(self):
        from turbohud.core.hud import text_box

        window = self.window('carstatus')
        classic = text_box(window.laid, (0, 0, 0, 0), 18, window.measure, window.ink)
        window.own_style = 'minimal'
        self.assertEqual(window.section.layout, '')
        self.assertEqual(window.laid.layout, styles.MINIMAL_STATUS)
        minimal = text_box(window.laid, (0, 0, 0, 0), 18, window.measure, window.ink)
        self.assertGreater(minimal[3], classic[3])  # a note row under each bar

    def test_the_minimal_speed_draws_speed_gear_under_its_lights_and_lap_side_by_side(self):
        from turbohud.core.hud import Row, Sectors, speed_section, text_box

        window = self.window('speed', own='minimal')
        window.section = speed_section(window.section, True)
        window.font = 20
        window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 20, window.measure, window.ink))
        window.set_locked(True)
        rows = styles.speed_with_lap(
            {
                'speed': [Row('5', 'big'), Row('154', 'medium', tail=' km/h', slot='000')],
                'current': [Row('1:18.4', 'big')],
            }
        )
        window.show_content(rows, (1.0, 0.0), level=Sectors(('#5ee07a',) * 4 + (None,) * 6))
        image = self.image(window)
        self.assertGreater(window.width(), 2 * window.height())  # side by side

        def ink(left, right, top, bottom, test):
            return [
                (x, y)
                for x in range(int(left), int(right))
                for y in range(int(top), int(bottom))
                if test(image.pixelColor(x, y))
            ]

        third = image.width() / 3
        lights = ink(third, 2 * third, 0, image.height() / 3, lambda c: c.green() > 180 and c.red() < 140)
        self.assertTrue(lights)  # green lights at the top, in the middle, above the gear
        white = lambda c: c.red() > 200 and c.green() > 200 and c.blue() > 200 and c.alpha() > 200
        bottom = (image.height() / 2, image.height())
        self.assertTrue(ink(image.width() * 0.1, third, *bottom, white))  # the speed at the left
        self.assertTrue(ink(third, 2 * third, *bottom, white))  # the gear in the middle
        self.assertTrue(ink(2 * third, image.width() * 0.95, *bottom, white))  # the lap at the right

    def test_the_broadcast_bar_draws_the_delta_block_the_lights_and_the_pedals(self):
        from turbohud.core.hud import Row, Sectors, speed_section, text_box

        window = self.window('speed', own='broadcast')
        window.section = speed_section(window.section, True)
        window.font = 20
        window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 20, window.measure, window.ink))
        window.set_locked(True)
        contents = {
            'speed': [Row('5', 'big'), Row('154', 'medium', tail=' km/h', slot='000')],
            'current': [Row('1:18.4', 'big')],
            'delta': [Row('+1.54', 'medium', 'behind', tail=' vs best', tail_color='behind', slot='+00.00')],
        }
        window.show_content(
            styles.speed_with_lap(contents, delta=True),
            (1.0, 0.0),
            level=Sectors(('#5ee07a',) * 4 + (None,) * 6),
        )
        image = self.image(window)
        self.assertGreater(window.width(), 4 * window.height())

        def found(left, right, test):
            return any(
                test(image.pixelColor(x, y))
                for x in range(int(left * image.width()), int(right * image.width()))
                for y in range(image.height())
            )

        red = lambda c: c.red() > 220 and c.green() < 130 and c.blue() < 130
        green = lambda c: c.green() > 180 and c.red() < 140 and c.blue() < 160
        self.assertTrue(found(0.2, 0.55, red))  # the delta's block, red when behind
        self.assertTrue(found(0.5, 0.8, green))  # the rev lights beside the gear
        self.assertTrue(found(0.75, 1.0, green))  # full throttle

    def test_the_cockpit_dial_lights_its_ring_as_far_as_the_revs(self):
        from turbohud.core.hud import Row, Sectors, speed_section, text_box

        window = self.window('speed', own='cockpit')
        window.section = speed_section(window.section, True)
        window.font = 20
        window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 20, window.measure, window.ink))
        window.set_locked(True)
        rows = [Row('5', 'big'), Row('154', 'medium', tail=' km/h', slot='000')]

        def green_at_right(level):
            window.show_content(rows, (0.0, 0.0), level=level)
            image = self.image(window)
            return any(
                image.pixelColor(x, y).green() > 180 and image.pixelColor(x, y).red() < 140
                for x in range(int(image.width() * 0.62), int(image.width() * 0.85))
                for y in range(int(image.height() * 0.15), int(image.height() * 0.6))
            )

        self.assertFalse(green_at_right(Sectors(('#5ee07a',) * 3 + (None,) * 7)))  # low revs: the left only
        self.assertTrue(green_at_right(Sectors(('#5ee07a',) * 9 + (None,))))  # high: round to the right

        # Smooth (asked for by the user on 2026-12-06: it jumped from light to light): two shares lighting the
        # same lights draw rings of different lengths.
        lights = ('#5ee07a',) * 5 + (None,) * 5
        window.show_content(rows, (0.0, 0.0), level=Sectors(lights, 0.46))
        less = self.image(window)
        window.show_content(rows, (0.0, 0.0), level=Sectors(lights, 0.54))
        self.assertNotEqual(less, self.image(window))

    def test_the_minimal_delta_shows_last_and_best_under_it_where_tall_enough(self):
        from turbohud.core.hud import Row
        from turbohud.overlay.window import DELTA_BAR_SAMPLE

        self.assertEqual(styles.card_height(360, 36, 'minimal'), round(360 * styles.MINIMAL_DELTA_SHARE))
        self.assertEqual(styles.card_height(360, 200, 'minimal'), 200)  # a taller box stays
        contents = {
            'current': [Row('1:18.4', 'big')],
            'times': [Row('Last 1:22.935', 'medium', 'accent', tail='   Best 1:21.569', tail_color='ahead')],
        }

        def yellow_low(height):
            window = self.window('deltabar', own='minimal', size=(360, height))
            window.show_content(styles.card_rows(contents))
            window.set_locked(True)
            window.delta_view = DELTA_BAR_SAMPLE
            image = self.image(window)
            return any(
                image.pixelColor(x, y).red() > 200
                and image.pixelColor(x, y).green() > 170
                and image.pixelColor(x, y).blue() < 120
                for x in range(image.width())
                for y in range(image.height() * 2 // 3, image.height())
            )

        self.assertTrue(
            yellow_low(styles.card_height(360, 36, 'minimal'))
        )  # Last in its yellow, at the bottom
        self.assertFalse(yellow_low(36))  # short: the delta over its line, as before

    def test_the_broadcast_leader_banner_has_its_p1_block_and_fills_its_box(self):
        from turbohud.core.hud import Row

        window = self.window('leader', own='broadcast', size=(600, 60))
        window.set_locked(True)
        window.show_content([Row('New Race Leader  -  Ada', 'title', '#ffffff', centred=True)])
        image = self.image(window)
        middle = image.height() // 2
        first = image.pixelColor(4, 4)
        self.assertTrue(
            first.red() > 200 and first.green() < 60, first.name()
        )  # the accent block at the left
        self.assertGreater(
            image.pixelColor(image.width() - 3, middle).alpha(), 0
        )  # the slab to the box's end
        white = [
            x
            for x in range(image.width())
            for y in range(image.height())
            if min(image.pixelColor(x, y).getRgb()[:3]) > 220 and x > image.width() * 0.25
        ]
        block = next(x for x in range(image.width()) if image.pixelColor(x, 4).red() < 150)  # the block's end
        self.assertAlmostEqual(
            (min(white) + max(white)) / 2, (block + image.width()) / 2, delta=6
        )  # the name centred
        window.preview_winner = True
        window.set_locked(False)
        rows = styles.laid_out_rows(window.rows, window.laid.layout)
        self.assertEqual(rows[0].text, 'NEW RACE LEADER')  # the winner's title comes in move mode, below
        self.image(window)  # draws the winner's (RACE WINNER and the flag) without an error

    def test_the_penalties_box_in_each_style(self):
        # Asked for by the user on 2026-12-08, from a player: the same orange box in every style.
        from turbohud.core import hud
        from turbohud.core.hud import Row, text_box

        self.assertEqual(styles.layout_of('broadcast', 'shortcut'), hud.BROADCAST_PENALTY)
        self.assertEqual(styles.layout_of('cockpit', 'shortcut'), hud.COCKPIT_PENALTY)
        self.assertEqual(styles.layout_of('classic', 'shortcut'), '')  # the orange box as before
        self.assertEqual(styles.layout_of('minimal', 'shortcut'), '')
        laid = styles.laid_out_rows(
            [Row('SHORTCUT  2.3 s', 'title', level=(0.5, '#111111'))], hud.BROADCAST_PENALTY
        )
        self.assertEqual((laid[0].text, laid[0].right, laid[0].level[0]), ('SHORTCUT', '2.3 s', 0.5))
        self.assertEqual(hud.penalty_parts(laid), ('SHORTCUT', '2.3 s', 0.5))
        shortcut = [Row('SHORTCUT  12.3 s', 'title', '#111111', centred=True, level=(0.25, '#111111'))]
        jump = [Row('JUMP START', 'title', '#111111', centred=True)]
        for style in ('classic', 'broadcast', 'cockpit', 'minimal'):
            for rows in (shortcut, jump):
                window = self.window('shortcut', own=style)
                window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 20, window.measure, window.ink))
                window.show_content(rows)
                image = self.image(window)
                # The text fits its box: nothing white or dark cut at the right edge.
                edge = [image.pixelColor(image.width() - 1, y) for y in range(image.height())]
                self.assertFalse(any(min(c.getRgb()[:3]) > 230 for c in edge), (style, rows[0].text))
        box, wide = (
            hud.penalty_box(
                styles.laid_out_rows(rows, hud.BROADCAST_PENALTY),
                1.0,
                lambda text, size: len(text) * size / 2,
                hud.BROADCAST_PENALTY,
            )
            for rows in (jump, shortcut)
        )
        self.assertEqual(box.width, wide.width)  # room for either title and the seconds: nothing moves

    def test_the_penalty_bar_drains(self):
        # Broadcast's bar along its slab's bottom, Classic's along its box's: as long as the share left.
        from turbohud.core.hud import Row, text_box

        def lit(style, share):
            window = self.window('shortcut', own=style)
            window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 20, window.measure, window.ink))
            window.show_content(
                [Row('SHORTCUT  2.0 s', 'title', '#111111', centred=True, level=(share, '#111111'))]
            )
            image = self.image(window)
            y = image.height() - 2
            if style == 'broadcast':
                return sum(
                    image.pixelColor(x, y).red() > 200 and image.pixelColor(x, y).blue() < 80
                    for x in range(image.width())
                )
            return sum(image.pixelColor(x, y).red() < 60 for x in range(image.width()))

        for style in ('broadcast', 'classic'):
            full, half = lit(style, 1.0), lit(style, 0.5)
            self.assertGreater(full, 0, style)
            self.assertAlmostEqual(half / full, 0.5, delta=0.1, msg=style)

    def test_the_cockpit_standings_put_each_position_on_a_badge_in_its_class_colour(self):
        from turbohud.core.hud import Row

        self.assertEqual(styles.position_part(' 1. Ada'), ' 1.')  # what goes on the badge
        self.assertEqual(styles.position_part('12. Ada'), '12.')
        self.assertEqual(styles.position_part('Driver'), '')
        self.assertEqual(styles.position_part('Mr. Ada'), '')  # a dot in a name is no position
        from turbohud.core.hud import text_box

        window = self.window('laptimes', own='cockpit')
        window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
        rows = [Row('Driver', 'small', 'accent', right='Last', right_color='accent')] + [
            Row(f' {i}. A driver', 'small', right='1:22.157', class_color='#2f7bff', own=i == 2)
            for i in (1, 2, 3)
        ]
        window.show_content(rows)
        image = self.image(window)
        blue = any(
            image.pixelColor(x, y).blue() > 150 and image.pixelColor(x, y).red() < 120
            for x in range(image.width() // 5)
            for y in range(image.height())
        )
        self.assertTrue(blue)  # the badges, at the left
        broadcast = self.window('laptimes', own='broadcast')
        broadcast.setGeometry(*window.geometry().getRect())
        broadcast.show_content([replace(row, class_color='') for row in rows])
        self.image(broadcast)  # its own marks, no badges: draws without an error

    def test_a_panel_ends_where_the_standings_columns_end_without_classes_or_tags(self):
        from dataclasses import replace

        from turbohud.core.hud import text_box

        for style in ('broadcast', 'cockpit'):
            window = self.window('laptimes', own=style)
            sample = window.laid.samples[0]
            self.assertTrue(any(row.overall for row in sample))  # made room for the overall place
            window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
            middle = window.height() // 2

            def panel_end(rows, window=window, middle=middle):
                window.show_content(rows)
                image = self.image(window)
                return max(x for x in range(image.width()) if image.pixelColor(x, middle).alpha() > 0)

            full = panel_end(list(sample))  # with classes and tags: to about the box's right edge
            self.assertGreaterEqual(full, window.width() - 3, style)  # plain text: no outline's room past it
            bare = panel_end([replace(row, overall='', tag='') for row in sample])  # a race without them
            self.assertLess(bare, full - 40, style)  # their room not left empty at the right
            window.show_content(list(sample)[:5])  # fewer drivers than the box holds: no panel below them
            image = self.image(window)
            self.assertGreater(image.pixelColor(20, 5).alpha(), 0, style)
            self.assertEqual(image.pixelColor(20, image.height() - 5).alpha(), 0, style)

    def test_colour_blind_colours_turn_the_broadcast_red_blue(self):
        from turbohud.core.hud import COLOUR_BLIND, Row

        rows = [Row('Driver', 'small', 'accent')] + [Row(f'{i}. A driver', 'small') for i in (1, 2, 3)]
        red, blue = (225, 6, 0), tuple(int(COLOUR_BLIND['#e10600'][i : i + 2], 16) for i in (1, 3, 5))
        for colour_blind, shown, gone in ((False, red, blue), (True, blue, red)):
            window = self.window('times', own='broadcast', size=(300, 130))
            window.colour_blind = colour_blind
            window.show_content(rows)
            image = self.image(window)
            strip = {image.pixelColor(x, 3).getRgb()[:3] for x in range(image.width())}
            self.assertIn(shown, strip)
            self.assertNotIn(gone, strip)
        self.assertEqual(COLOUR_BLIND['#ffd23f'], '#f0e442')  # Minimal's line: the palette's yellow

    def test_colour_blind_colours_turn_the_class_lines_and_strips(self):
        from turbohud.core import class_registry
        from turbohud.core.hud import COLOUR_BLIND, Row, shade

        gt3, gt4 = class_registry.class_colors({'GT3', 'GT4'}).values()
        blind = {shade(gt3, COLOUR_BLIND), shade(gt4, COLOUR_BLIND)}
        self.assertEqual(len(blind), 2)  # still apart
        self.assertNotIn(gt3.lower(), blind)
        self.assertEqual(
            shade(class_registry.paler(gt4), COLOUR_BLIND), class_registry.paler(shade(gt4, COLOUR_BLIND))
        )
        rows = [Row('Driver', 'small', 'accent')]
        rows += [Row('1. A driver', 'small', class_color=gt3)]
        rows += [Row('2. A driver', 'small', class_color=gt4, rule='GT4', rule_color=gt4)]
        rows += [Row('3. A driver', 'small', class_color=gt4)]

        def rgb(colour):
            return tuple(int(colour[i : i + 2], 16) for i in (1, 3, 5))

        for style in ('classic', 'broadcast'):
            for colour_blind in (False, True):
                window = self.window('times', own=style, size=(300, 130))
                window.colour_blind = colour_blind
                window.show_content(rows)
                image = self.image(window)
                seen = {
                    image.pixelColor(x, y).getRgb()[:3]
                    for x in range(image.width())
                    for y in range(image.height())
                }
                wanted = shade(gt4, COLOUR_BLIND) if colour_blind else gt4
                other = gt4 if colour_blind else shade(gt4, COLOUR_BLIND)

                def near(colour, seen=seen):
                    return any(max(abs(a - b) for a, b in zip(rgb(colour), pixel)) <= 3 for pixel in seen)

                self.assertTrue(near(wanted), (style, colour_blind))  # the GT4 line (and strip) in it
                self.assertFalse(near(other), (style, colour_blind))

    def test_the_radars_class_colours_turn_apart_in_colour_blind_colours(self):
        from turbohud.core import race
        from turbohud.core.hud import COLOUR_BLIND, shade

        blind = [race.radar_class_colour(c, True) for c in race.RADAR_CLASS_COLORS]
        self.assertEqual(len(set(blind)), len(blind))  # all apart
        warnings = {shade(c, COLOUR_BLIND) for c in ('#ff6b6b', '#ffe14d')}
        self.assertFalse(set(blind) & warnings)  # and apart from the warnings
        self.assertEqual(race.radar_class_colour('#4c8dff', False), '#4c8dff')
        self.assertIsNone(race.radar_class_colour(None, True))

    def test_the_broadcast_list_lights_your_row_and_marks_each_class(self):
        from turbohud.core.hud import Row

        window = self.window('times', own='broadcast', size=(300, 130))
        rows = [Row('Driver', 'small', 'accent')]
        rows += [Row(f'{i}. A driver', 'small', class_color='#2f7bff') for i in (1, 2)]
        rows += [Row('3. You', 'small', 'accent', own=True, class_color='#e5484d')]
        window.show_content(rows)
        image = self.image(window)
        right = [image.pixelColor(280, y) for y in range(image.height())]  # right of the text
        strip = [image.pixelColor(1, y).getRgb()[:3] for y in range(image.height())]
        lit = [c for c in right if c.red() > 40 and c.green() > 40 and c.blue() < c.red()]
        self.assertTrue(lit)  # your row, lit yellow
        self.assertLess(len(lit), image.height() / 3)  # only yours
        self.assertIn((47, 123, 255), strip)  # the others' class, blue
        self.assertIn((229, 72, 77), strip)  # yours, red

    def test_the_cockpit_band_lights_your_row_in_the_standings_not_in_nearby_cars(self):
        # Reported by the user on 2026-12-12: in Nearby cars the yellow name and badge are enough.
        from turbohud.core.hud import Row

        def band(name):
            window = self.window(name, own='cockpit', size=(300, 130))
            rows = [Row('Driver', 'small', 'accent')]
            rows += [Row(f' {i}. A driver', 'small', badge=str(i)) for i in (1, 2)]
            rows += [Row(' 3. You', 'small', 'accent', own=True, badge='3')]
            window.show_content(rows)
            image = self.image(window)
            # Right of the text, where only the band can be: yellowish, not the dark panel.
            return [
                y
                for y in range(image.height())
                if image.pixelColor(280, y).red() > 35
                and image.pixelColor(280, y).blue() < image.pixelColor(280, y).red() - 10
            ]

        self.assertTrue(band('laptimes'))
        self.assertEqual(band('players'), [])

    def test_the_cockpit_band_is_a_whole_row_tall_with_the_name_in_its_middle(self):
        # Asked for by the user on 2026-12-12: the band as tall as the row (it was 2 px shorter), the name not sitting
        # low in it. Measured on the preview race's Standings, boxed as the app boxes them.
        from turbohud.core.hud import first_rows, text_box
        from turbohud.core.preview import preview_sections
        from turbohud.core.settings import LAP_COLUMNS, SESSION_PLACE

        # Without the Session column, which stands in the empty strip the band is measured in.
        columns = tuple(column for column in LAP_COLUMNS if column != SESSION_PLACE)
        rows = preview_sections(columns=columns)['laptimes']
        for size in (12, 16, 24):
            window = self.window('laptimes', own='cockpit')
            window.font = size
            window.show_content(rows)
            box = text_box(
                first_rows(window.laid, len(window.rows)),
                (0, 0, 30 * size, 0),
                size,
                window.measure,
                window.ink,
            )
            window.resize(box[2], box[3])
            image = self.image(window)

            def faint(x, y, image=image):  # the band: the Highlight yellow, faint
                c = image.pixelColor(x, y)
                return 20 < c.alpha() < 230 and c.red() > c.blue() + 25 and c.green() > c.blue() + 15

            def bright(x, y, image=image):  # yellow text and badge
                c = image.pixelColor(x, y)
                return c.alpha() > 150 and c.red() > 200 and c.green() > 160 and c.blue() < 120

            gap = range(window.width() * 2 // 5, window.width() // 2)  # between the name and the next column
            band = [y for y in range(image.height()) if sum(faint(x, y) for x in gap) > len(gap) * 0.6]
            top, bottom = band[0], band[-1]
            columns = [
                x for x in range(window.width() // 2) if any(bright(x, y) for y in range(top, bottom + 1))
            ]
            runs = [[columns[0]]]
            for x in columns[1:]:
                runs[-1].append(x) if x == runs[-1][-1] + 1 else runs.append([x])
            letter = runs[1]  # the badge, then the Y of You (a capital: no part below its line)
            ys = [y for x in letter for y in range(top, bottom + 1) if bright(x, y)]
            above, below = min(ys) - top, bottom - max(ys)
            self.assertGreaterEqual(min(above, below), 3, size)  # room round the name
            self.assertLessEqual(abs(above - below), 1, size)  # in the middle
            # As tall as a row: the step from one white badge's top to the next one's (the drivers above yours).
            x = runs[0][len(runs[0]) // 5]  # through the badges, left of their digits

            def white(y, x=x, image=image):
                c = image.pixelColor(x, y)
                return c.alpha() > 150 and min(c.red(), c.green(), c.blue()) > 200

            tops = [y for y in range(1, top) if white(y) and not white(y - 1)]
            self.assertGreaterEqual(bottom - top + 1, tops[-1] - tops[-2], size)

    def test_one_under_another_the_window_draws_one_panel_with_a_gauge_per_row(self):
        from turbohud.core.hud import Row, text_box

        window = self.window('carstatus', own='cockpit')
        window.font = 18
        window.gauges_stacked = True
        window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 18, window.measure, window.ink))
        self.assertGreater(window.height(), window.width())
        rows = [Row('Health 100%', 'medium', level=(1.0, 'ahead', 'health'))]
        rows += [Row('Tires 100%', 'medium', level=(1.0, 'behind', 'tires'))]
        window.show_content(rows)
        image = self.image(window)
        quarter = image.width() // 4

        def colours(top, bottom):
            return {image.pixelColor(x, y).getRgb()[:3] for x in range(quarter) for y in range(top, bottom)}

        band = window.height() // 4  # the sample has four gauges: each a quarter
        self.assertIn((94, 224, 122), colours(0, band))  # health's ring at the top
        self.assertNotIn((94, 224, 122), colours(band, 2 * band))
        self.assertEqual(
            image.pixelColor(quarter, window.height() - 3).alpha(), 0
        )  # no panel below the event's rows

    def test_the_cockpit_gauges_draw_each_ring_in_its_bars_colour(self):
        from turbohud.core.hud import Row, text_box

        window = self.window('carstatus', own='cockpit')
        window.font = 18
        window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 18, window.measure, window.ink))
        window.show_content([Row('Health 100%', 'medium', level=(1.0, 'ahead', 'health'))])

        def ring_colours():
            image = self.image(window)
            return {
                image.pixelColor(x, y).getRgb()[:3]
                for x in range(image.width() // 4)
                for y in range(image.height() // 2)
            }

        self.assertIn((94, 224, 122), ring_colours())  # full: TurboHUD's green all round
        window.legacy = True  # TSU's Legacy colours: the ring takes health's
        self.assertNotIn((94, 224, 122), ring_colours())

    def test_the_cockpit_pills_show_the_last_lap_on_top(self):
        # The user's ideas (2026-12-09): the last lap's pill over the bar, the delta's pill under it.
        from turbohud.core.hud import Row
        from turbohud.core.race import DeltaBarView

        def lit(image, top, bottom):  # bright and solid: text, not the panel's faint edge
            return sum(
                image.pixelColor(x, y).lightness() > 200 and image.pixelColor(x, y).alpha() > 150
                for x in range(image.width())
                for y in range(top, bottom)
            )

        def yellow(image):  # the lap's number (painter.PILL_NUMBER)
            colours = (image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height()))
            return sum(c.red() > 200 and c.green() > 170 and c.blue() < 120 for c in colours)

        drawn = []
        laps = [
            Row('1:18.4', 'big'),
            Row('Last 1:22.935   ', 'medium', tail='Best 1:21.569'),
            Row('Lap 10/15', 'title'),
        ]
        for rows in ([], laps):
            window = self.window('deltabar', own='cockpit', size=(360, 108))
            window.show_content(rows, delta_view=DeltaBarView(0.4, 1.0, '+1.54'))
            drawn.append(self.image(window))
        place = styles.pills_layout(360, 108)
        top, tall = place.top
        self.assertEqual(yellow(drawn[0]), 0)  # no laps: no pill on top, the bar and the delta only
        self.assertGreater(yellow(drawn[1]), 5)  # the last lap's number, 9
        self.assertGreater(lit(drawn[1], round(top), round(top + tall)), 20)  # and its time
        bar, _bar_tall = place.bar
        inked = sum(  # the delta under the bar, in its colour (red here: slower), on the dark panel
            drawn[1].pixelColor(x, y).alpha() > 150 and drawn[1].pixelColor(x, y).lightness() > 100
            for x in range(360)
            for y in range(round(place.delta[0]), 108)
        )
        self.assertGreater(inked, 20)
        self.assertLess(top + tall, bar)

    def test_every_section_grows_at_its_bottom_edge_its_content_in_the_middle(self):
        # Asked for by the user on 2026-12-09: every section taller at its top or bottom edge, its content
        # centred in it; a piece drawn as one (a banner, a Cockpit card or its gauges) was always its own height.
        from turbohud.core.hud import drawn_as_one, text_box

        for name, style in (
            ('lap', 'cockpit'),
            ('carstatus', 'cockpit'),
            ('fastest', 'broadcast'),
            ('lap', 'classic'),
        ):
            with self.subTest(section=name, style=style):
                window = self.window(name, own=style)
                base = text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink)
                window.setGeometry(*base)
                window.show_content(list(window.laid.samples[0]))
                plain = self.image(window)
                window._resize_text(('bottom',), base, 0, 40)  # its bottom edge dragged 40 px down
                self.assertEqual(window.extra_height, 40)
                self.assertEqual(window.geometry().getRect(), (*base[:3], base[3] + 40))
                # Every later fit of its box keeps the height (a preset, a text size, a race's rows).
                self.assertEqual(
                    text_box(window.laid, base, 16, window.measure, window.ink, True, False)[3], base[3] + 40
                )
                taller = self.image(window)
                top = [taller.pixelColor(x, y).alpha() for y in range(15) for x in range(taller.width())]
                self.assertEqual(max(top), 0, 'nothing drawn in the room above it')
                if drawn_as_one(window.laid):  # the same piece, 20 px lower
                    moved = [
                        (plain.pixel(x, y), taller.pixel(x, y + 20))
                        for y in range(0, plain.height(), 3)
                        for x in range(0, plain.width(), 3)
                    ]
                    self.assertTrue(all(a == b for a, b in moved))
                window._resize_text(('bottom',), (*base[:3], base[3] + 40), 0, -60)  # and back, smaller
                self.assertEqual((window.extra_height, window.height()), (0, base[3]))

    def test_every_section_grows_at_its_side_edges_its_content_in_the_middle(self):
        # Asked for by the user on 2026-12-09: every section wider at its left or right edge, its content in the
        # middle; it stayed at the left (a piece could not be made wider at all).
        from turbohud.core.hud import text_box

        for name, style in (
            ('lap', 'cockpit'),
            ('carstatus', 'cockpit'),
            ('fastest', 'broadcast'),
            ('lap', 'classic'),
            ('times', 'classic'),
            ('players', 'classic'),
        ):
            with self.subTest(section=name, style=style):
                window = self.window(name, own=style)
                base = text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink)
                window.setGeometry(*base)
                window.show_content(list(window.laid.samples[0]))
                plain = self.image(window)
                window._resize_text(('right',), base, 40, 0)  # its right edge dragged 40 px out
                self.assertEqual(window.extra_width, 40)
                self.assertEqual(window.geometry().getRect(), (base[0], base[1], base[2] + 40, base[3]))
                # Every later fit of its box keeps the width (a preset, a text size, a race's rows).
                self.assertEqual(text_box(window.laid, base, 16, window.measure, window.ink)[2], base[2] + 40)
                wider = self.image(window)
                left = [wider.pixelColor(x, y).alpha() for x in range(15) for y in range(wider.height())]
                self.assertEqual(max(left), 0, 'nothing drawn in the room at its left')
                moved = [  # the same content, 20 px to the right
                    (plain.pixel(x, y), wider.pixel(x + 20, y))
                    for y in range(0, plain.height(), 3)
                    for x in range(0, plain.width(), 3)
                ]
                self.assertTrue(all(a == b for a, b in moved))
                window._resize_text(
                    ('right',), (*base[:2], base[2] + 40, base[3]), -60, 0
                )  # and back, smaller
                self.assertEqual((window.extra_width, window.width()), (0, base[2]))

    def test_nearby_cars_has_no_box_behind_its_blank_rows(self):
        # Reported by a player on 2026-12-12 with a screenshot: 5 cars in a box for 8, its upper part empty. Your own
        # row stays where it is, so the rows of no car are still there; nothing is drawn behind them.
        from turbohud.core.hud import Row, blank_top, font_scale, text_box

        cars = [Row(f'{n}. Driver {n}', 'small', middle='+0.100', flag='DE') for n in range(1, 6)]
        blank = [Row('', 'small')] * 3
        top = blank_top([*blank, *cars], font_scale(16))
        self.assertGreater(top, 40)
        self.assertEqual((blank_top(cars, 1.0), blank_top(blank, 1.0)), (0, 0))
        for style in styles.STYLE_NAMES:
            with self.subTest(style=style):
                window = self.window('players', own=style)
                top = blank_top([*blank, *cars], font_scale(16), window.laid.spacing)
                window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
                window.set_locked(True)
                window.backdrop = True
                window.show_content([*blank, *cars])
                image = self.image(window)
                shown = [
                    y
                    for y in range(image.height())
                    if any(image.pixelColor(x, y).alpha() for x in range(0, image.width(), 3))
                ]
                self.assertGreaterEqual(shown[0], top - 1)  # see-through over the first car
                self.assertLess(shown[0], top + 12)
                self.assertGreater(shown[-1], image.height() - 12)  # and down to the box's foot, as before
                # With every car there the whole box, as before.
                window.show_content([*cars, *cars[:3]])
                full = self.image(window)
                self.assertTrue(any(full.pixelColor(x, 8).alpha() for x in range(full.width())))
        window = self.window('players', own='classic')
        window.rows = [*blank, *cars]
        top = blank_top(window.rows, font_scale(16))
        self.assertEqual(
            window.tint_box((10, 20, 300, 200)), (10, 20 + top, 300, 200 - top)
        )  # a group's tint

    def test_the_maps_square_follows_the_tint_strength(self):
        # Asked for by the user on 2026-12-15 (the map's opacity in every style): Classic's and Minimal's square
        # ignored it, the others' kept picture was not drawn again.
        from turbohud.core import styles
        from turbohud.overlay.window import _sample_map

        self.addCleanup(styles.set_tint_strength, styles.tint_strength())
        for style in styles.STYLE_NAMES:
            with self.subTest(style=style):
                window = self.window('trackmap', own=style)
                window.setGeometry(0, 0, 240, 240)
                window.set_locked(True)
                window.backdrop = True
                window.show_content([], trackmap=_sample_map())

                def square(window=window):
                    image = self.image(window)
                    return image.pixelColor(image.width() // 2, image.height() // 20).alpha()

                alphas = []
                for level in (0, 25, 50, 100):
                    window.tint_level = level
                    alphas.append(square())
                self.assertEqual((alphas[0], alphas[-1]), (0, 255))
                self.assertEqual(alphas, sorted(set(alphas)))
                window.tint_level = None  # the Look page's
                for level, alpha in ((25, alphas[1]), (100, 255)):
                    styles.set_tint_strength(level)
                    self.assertEqual(square(), alpha)

    def test_the_blue_flag_names_the_car_coming(self):
        from turbohud.core.hud import Row

        # A player's wish, 2026-12-15: its place and, in a row below, its driver; in a low box both in one row.
        rows = [Row('P1', 'title', centred=True), Row('Fast Driver', 'small', centred=True)]

        def white_lines(image):
            lit = [
                any(image.pixelColor(x, y).lightness() > 230 for x in range(image.width()))
                for y in range(image.height())
            ]
            return sum(1 for before, now in itertools.pairwise([False, *lit]) if now and not before)

        for style in styles.STYLE_NAMES:
            for size, lines in (((280, 52), 2), ((480, 24), 1)):
                with self.subTest(style=style, size=size):
                    window = self.window('blueflag', own=style)
                    window.setGeometry(0, 0, *size)
                    window.set_locked(True)
                    window.show_content(rows, None, 1.0)
                    image = self.image(window)
                    if style == 'turbo' and lines == 1:  # a banner: its small line stays under the driver
                        self.assertGreater(white_lines(image), 0)
                    else:
                        self.assertEqual(white_lines(image), lines)
                    window.show_content([], None, None)  # no car coming: nothing drawn
                    image = self.image(window)
                    self.assertEqual(image.pixelColor(image.width() // 2, image.height() // 2).alpha(), 0)

    def test_a_widened_banner_fades_where_it_stands(self):
        # Reported by the user on 2026-12-15 with a video: a fastest lap banner widened by hand jumped to the right
        # while it faded in and out, its end cut off.
        from turbohud.core.fastest import FastestBanner
        from turbohud.core.hud import text_box

        for name in ('fastest', 'leader', 'battle', 'watched'):
            for style in styles.STYLE_NAMES:
                with self.subTest(section=name, style=style):
                    window = self.window(name, own=style)
                    base = text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink)
                    window.extra_width = 60
                    window.setGeometry(*base[:2], base[2] + 60, base[3])
                    window.set_locked(True)
                    images = []
                    for opacity in (1.0, 0.5):
                        window.show_content(
                            list(window.laid.samples[0]), banner=FastestBanner('a', 1, opacity)
                        )
                        images.append(self.image(window))
                    whole, half = images
                    alphas = [
                        (whole.pixelColor(x, y).alpha(), half.pixelColor(x, y).alpha())
                        for y in range(0, whole.height(), 2)
                        for x in range(whole.width())
                    ]
                    self.assertGreater(max(a for a, _b in alphas), 200)
                    self.assertLessEqual(max(abs(a / 2 - b) for a, b in alphas), 3)

    def test_a_wider_box_keeps_its_right_edge_and_its_panel_fills_it(self):
        from turbohud.core.hud import text_box

        window = self.window('carstatus', own='broadcast')
        base = text_box(window.laid, (100, 0, 0, 0), 16, window.measure, window.ink)
        window.setGeometry(*base)
        window.show_content(list(window.laid.samples[0]))
        window._resize_text(('left',), base, -50, 0)  # its left edge 50 px out
        self.assertEqual(window.extra_width, 50)
        self.assertEqual(window.geometry().getRect(), (base[0] - 50, base[1], base[2] + 50, base[3]))
        image = self.image(window)
        self.assertGreater(image.pixelColor(2, image.height() // 2).alpha(), 0)  # the panel at its left edge
        self.assertGreater(
            image.pixelColor(image.width() - 3, image.height() // 2).alpha(), 0
        )  # and its right

    def test_fuel_tires_and_health_are_gauges_in_cockpit(self):
        # Asked for by the user on 2026-12-09: Fuel, Fuel to finish, Tire wear and Health as gauges in
        # Cockpit, as in Vehicle status, not bars; the ring from the section's own bar.
        from PySide6.QtGui import QColor

        from turbohud.core.hud import GAUGES_LAYOUT, Row, text_box
        from turbohud.hud.painter import shaded

        for name in ('fuel', 'fuelfinish', 'tires', 'health'):
            self.assertEqual(styles.layout_of('cockpit', name), GAUGES_LAYOUT)
            self.assertEqual(styles.layout_of('classic', name), '')  # a bar in the other styles
        green = QColor(shaded('ahead')) if shaded('ahead').startswith('#') else None
        for name, text, level in (
            ('fuel', 'Fuel 42.0%', (0.42, 'ahead')),
            ('tires', 'Tires 63%  ~9.0 laps', (0.63, 'ahead')),
            ('health', 'Health 78%', (0.78, 'ahead')),
        ):
            with self.subTest(section=name):
                window = self.window(name, hud='cockpit')
                window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
                window.show_content([Row(text, 'medium')], None, None, None, None, level)
                rows = window._with_gauge_level(styles.laid_out_rows(window.rows, GAUGES_LAYOUT))
                self.assertEqual(rows[0].level, (*level, name))  # its ring from its bar
                image = self.image(window)
                lit = sum(
                    image.pixelColor(x, y).alpha() > 0
                    for x in range(image.width())
                    for y in range(image.height())
                )
                self.assertGreater(lit, 0)
                if green is not None:  # the ring drawn in the bar's colour
                    ring = sum(
                        image.pixelColor(x, y).rgb() == green.rgb()
                        for x in range(image.width())
                        for y in range(image.height())
                    )
                    self.assertGreater(ring, 0)
        placing = self.window('fuel', hud='cockpit')
        placing.locked = False  # move mode before a race: a full sample ring
        rows = placing._with_gauge_level(list(placing.laid.samples[0]))
        self.assertEqual(rows[0].level, (1.0, 'ahead', 'fuel'))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class StyleListTests(unittest.TestCase):
    """The style lists: Settings > Look > Style, and the move-mode panel's Style per section and
    Global style."""

    @classmethod
    def setUpClass(cls):
        DrawnStyleTests.setUpClass()

    def panel(self):
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        class Native:
            def raise_window(self, window):
                return 'test'

        panel = MovePanel(Native(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        return panel

    def test_every_section_has_a_style_list_with_global_first(self):
        from turbohud.core.hud import RACE_SECTIONS

        panel = self.panel()
        self.assertEqual(
            set(panel.styles), {s.name for s in RACE_SECTIONS} - {'pitchmap', 'arenamap', 'crosshair'}
        )  # their looks instead
        self.assertIn('lettering', panel.styles['rocketpanel'].toolTip())
        box = panel.styles['laptimes']
        self.assertEqual(
            [box.itemText(i) for i in range(box.count())],
            ['Global', 'Classic', 'Broadcast', 'Cockpit', 'Minimal', 'Broadcast Pro', 'Turbo'],
        )

    def test_picking_a_style_says_so_and_showing_one_does_not(self):
        panel = self.panel()
        said, global_said = [], []
        panel.style_changed.connect(lambda name, style: said.append((name, style)))
        panel.global_style_changed.connect(global_said.append)
        panel.set_style('laptimes', 'broadcast')
        panel.set_global_style('minimal')
        self.assertEqual((said, global_said), ([], []))
        self.assertEqual(panel.styles['laptimes'].currentText(), 'Broadcast')
        self.assertEqual(panel.global_style.currentText(), 'Minimal')
        panel.styles['laptimes'].setCurrentIndex(0)
        panel.styles['deltabar'].setCurrentIndex(3)
        panel.global_style.setCurrentIndex(0)
        self.assertEqual(said, [('laptimes', None), ('deltabar', 'cockpit')])
        self.assertEqual(global_said, ['classic'])

    def test_the_settings_windows_style(self):
        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SettingsWindow(Native(), window_flags(), Theme(), hud_style='cockpit')
        self.addCleanup(window.close)
        self.assertEqual(window.style_choice.currentText(), 'Cockpit')
        chosen = []
        window.style_chosen.connect(chosen.append)
        window.set_hud_style('minimal')  # shown, not said
        window.style_choice.setCurrentIndex(1)
        self.assertEqual(chosen, ['broadcast'])


class CockpitIdeasTests(unittest.TestCase):
    """The Cockpit style as the user's ideas have it (2026-12-09): what each new part shows and where it goes."""

    def test_a_lap_time_in_seconds(self):
        self.assertEqual(styles.lap_seconds('1:22.935'), 82.935)
        self.assertEqual(styles.lap_seconds('58.120'), 58.12)
        for text in ('-:--.---', '', 'lap'):
            self.assertIsNone(styles.lap_seconds(text))

    def test_the_top_pill_is_the_last_lap_with_its_number_and_gap(self):
        from turbohud.core.hud import Row

        lap = Row('Lap 10/15  -  7:14 left', 'title')
        times = Row('Last 1:22.935   ', 'medium', tail='Best 1:21.569', tail_color='ahead')
        running = Row('1:18.4', 'big')
        self.assertEqual(
            styles.pill_parts([running, times, lap]), styles.PillParts(9, '1:22.935', 'text', '+1.37')
        )
        best = Row('Last 1:21.569   ', 'medium', '#c77dff', tail='Best 1:21.569', tail_color='#c77dff')
        self.assertEqual(styles.pill_parts([running, best, lap]).gap, '')  # the best itself: no gap
        no_last = Row('Last -:--.---   ', 'medium', tail='Best -:--.---')
        self.assertEqual(
            styles.pill_parts([running, no_last, lap]), styles.PillParts(10, '1:18.4', 'text', '')
        )
        self.assertIsNone(styles.pill_parts([]))
        self.assertEqual(styles.lap_number([Row('Spectating  -  Lap 3/10', 'title')]), 3)
        self.assertIsNone(styles.lap_number([Row('Finished - 15 laps', 'title')]))

    def test_three_pills_one_under_another_or_two(self):
        full = styles.pills_layout(400, 120)
        self.assertLess(full.top[0] + full.top[1], full.bar[0])
        self.assertLess(full.bar[0] + full.bar[1], full.delta[0])
        self.assertLessEqual(full.delta[0] + full.delta[1], 120)
        short = styles.pills_layout(400, 40, full=False)
        self.assertIsNone(short.top)
        self.assertLessEqual(short.delta[0] + short.delta[1], 40)

    def test_the_speed_card_gets_the_running_lap_and_the_fuel(self):
        from turbohud.core.hud import FINISH_SLOT, FUEL_SLOT, LAP_SLOT, Row, speed_parts

        contents = {
            'speed': [Row('5', 'big'), Row('154', 'big', tail=' km/h')],
            'current': [Row('1:18.4', 'big')],
            'fuel': [Row('Fuel 62.0%', 'medium', tail='  ~9.9 laps  +0.07%', tail_color='ahead')],
            'levels': {'fuel': (0.62, 'lift')},
        }
        rows = styles.speed_contents(contents, styles.COCKPIT_RING)
        parts = speed_parts(rows)
        self.assertEqual(parts['lap'].slot, LAP_SLOT)
        self.assertEqual(
            (parts['fuel'].slot, parts['fuel'].color), (FUEL_SLOT, 'lift')
        )  # the Fuel bar's colour
        self.assertEqual((parts['gear'].text, parts['speed'].text), ('5', '154'))
        self.assertNotIn('finish', parts)  # no fuel to finish (a hotlap): the fuel alone
        finish = Row('Finish +4.8 laps', 'medium', 'ahead')
        parts = speed_parts(styles.speed_contents({**contents, 'fuelfinish': [finish]}, styles.COCKPIT_RING))
        self.assertEqual(
            (parts['finish'].slot, parts['finish'].text, parts['finish'].color),
            (FINISH_SLOT, finish.text, 'ahead'),
        )
        self.assertEqual(styles.speed_contents(contents, ''), contents['speed'])

    def test_the_speed_card_fits_its_box(self):
        from turbohud.core.hud import ring_box

        for scale in (0.6, 1.0, 2.0):
            box = ring_box(scale, pedals=True, steer=True)
            x, _y, width, _height = box.card
            self.assertGreater(x, box.ring_left)  # the ring at the card's left end, over it
            self.assertLess(x, box.ring_left + box.ring)
            self.assertLessEqual(x + width, box.width)
            self.assertLess(box.ring_left + box.ring, box.content_left)
            self.assertLess(box.content_left, box.lap_left)
            self.assertLess(box.content_right, x + width)
            strip_x, strip_y, strip_width, strip_height = box.strip
            self.assertLessEqual(strip_y + strip_height, box.steer_top)
            self.assertLessEqual(strip_x + strip_width, x + width)

    def test_my_laps_card_two_by_two(self):
        from turbohud.core.hud import Row, laps_box

        contents = {
            'current': [Row('1:18.4', 'big')],
            'times': [Row('Last 1:22.935   ', 'medium', tail='Best 1:21.569', tail_color='ahead')],
            'fastestlap': [Row('Fastest 1:21.058', 'medium', '#c77dff')],
        }
        rows = styles.times_contents(contents, styles.COCKPIT_LAPS)
        self.assertEqual(
            [(row.text, row.right, row.right_color) for row in rows],
            [
                ('Current', '1:18.4', 'text'),
                ('Best', '1:21.569', 'ahead'),
                ('Last', '1:22.935', 'text'),
                ('Fastest', '1:21.058', '#c77dff'),
            ],
        )
        empty = styles.times_contents({'current': [Row('0:03.1', 'big')]}, styles.COCKPIT_LAPS)
        self.assertEqual([row.right for row in empty], ['0:03.1', *[styles.NO_LAP] * 3])
        # No lap at all (before a race, reported by the user on 2026-12-10): no rows, so the card is not shown.
        self.assertEqual(styles.times_contents({}, styles.COCKPIT_LAPS), [])
        self.assertEqual(styles.times_contents({'times': [], 'current': []}, styles.COCKPIT_LAPS), [])
        self.assertEqual(styles.layout_of('cockpit', 'times'), styles.COCKPIT_LAPS)
        small, big = laps_box(1.0), laps_box(2.0)
        self.assertAlmostEqual(big.width / small.width, 2.0, delta=0.05)
        self.assertLess(small.baselines[1], small.sectors[0])
        self.assertLessEqual(small.sectors[0] + small.sectors[1], small.height)

    def test_the_yellow_band_says_where(self):
        from turbohud.core.hud import Row

        def band(*texts):
            return styles.yellow_band([Row(text, 'small') for text in texts]).band_label

        # Once, with its sector (asked for by the user on 2026-12-10: not YELLOW FLAG over and over).
        self.assertEqual(band('YELLOW  -  Sector 2', 'S2  Ada  stopped'), 'YELLOW FLAG  ·  SECTOR 2')
        self.assertEqual(band('CAR STOPPED AHEAD', 'S3  Ada  stopped'), 'CAR STOPPED AHEAD  ·  SECTOR 3')
        self.assertEqual(band('YELLOW', 'Ada  stopped'), 'YELLOW FLAG')  # sectors not known
        self.assertEqual(styles.yellow_band([]), styles.YELLOW_BAND)
        contents = {
            'lap': [Row('Lap 2/5', 'title')],
            'laptimes': [Row(' 1. Ada', 'small')],
            'yellowflag': [Row('YELLOW  -  Sector 1', 'title'), Row('S1  Ada  spun', 'small')],
        }
        foot = styles.list_with_lap(contents, styles.COCKPIT_LIST)[-1]
        self.assertEqual((foot.band_label, foot.band), ('YELLOW FLAG  ·  SECTOR 1', styles.YELLOW_BAND.band))

    def test_the_standings_head_bar_and_yellow_band(self):
        from turbohud.core.hud import Row

        lap = Row('Lap 10/15  -  7:14 left', 'title', tail=' · Leader 11')
        drivers = [Row('Driver', 'small'), Row(' 1. Ada Example', 'small')]
        contents = {'lap': [lap], 'laptimes': drivers, 'eventkind': [Row('RACE', 'small')]}
        head, *rest = styles.list_with_lap(contents, styles.COCKPIT_LIST)
        self.assertEqual(rest, drivers)
        self.assertEqual(head.band_text, 'RACE  |  LAP 10/15  ·  7:14 LEFT · LEADER 11')
        self.assertEqual((head.band_label, head.band), ('GREEN FLAG', styles.FLAG_BOXES['green'][1]))
        self.assertEqual(head.text, styles.BAND_ROOM)  # its words drawn by the window, not widening the names
        yellow = styles.list_with_lap(
            {**contents, 'yellowflag': [Row('YELLOW', 'title')]}, styles.COCKPIT_LIST
        )
        self.assertEqual(yellow[0].band_label, 'YELLOW FLAG')
        self.assertEqual(yellow[-1], styles.YELLOW_BAND)  # the band at the foot, no sector known
        over = styles.cockpit_head(Row('Finished - 15 laps', 'title'), 'RACE')
        self.assertEqual(over.band_label, 'FINISH')
        # On the grid no flag's box (the user, 2026-12-09: GREEN FLAG once the lights are out), no band at the foot.
        grid = styles.list_with_lap({**contents, 'onthegrid': [Row('GRID', 'small')]}, styles.COCKPIT_LIST)
        self.assertEqual((grid[0].band_label, grid[0].band_text), ('', head.band_text))
        self.assertEqual(grid[1:], drivers)
        held = styles.list_with_lap(
            {**contents, 'onthegrid': [Row('GRID', 'small')], 'yellowflag': [Row('YELLOW', 'title')]},
            styles.COCKPIT_LIST,
        )
        self.assertEqual(held[0].band_label, 'YELLOW FLAG')  # a yellow flag still shows
        # FINAL LAP in GREEN FLAG's place on the final lap (the user, 2026-12-15), the lap title's own label not
        # beside it; a yellow flag and FINISH go before it.
        final = {
            **contents,
            'lap': [Row('Lap 15/15', 'title', tail=' · Final lap')],
            'finallap': [Row('FINAL LAP', 'small')],
        }
        last = styles.list_with_lap(final, styles.COCKPIT_LIST)
        self.assertEqual((last[0].band_label, last[0].band_text), ('FINAL LAP', 'RACE  |  LAP 15/15'))
        last = styles.list_with_lap({**final, 'yellowflag': [Row('YELLOW', 'title')]}, styles.COCKPIT_LIST)
        self.assertEqual(last[0].band_label, 'YELLOW FLAG')
        last = styles.list_with_lap(
            {**final, 'lap': [Row('Finished - 15 laps', 'title')]}, styles.COCKPIT_LIST
        )
        self.assertEqual(last[0].band_label, 'FINISH')
        live = styles.cockpit_head(Row('Spectating  -  Lap 3/10', 'title'), 'LIVE')
        self.assertEqual(live.band_text, 'LIVE  |  LAP 3/10')
        self.assertEqual(styles.list_with_lap(contents), [lap, *drivers])  # the other styles as before
        laid = styles.laid_out_rows(yellow, styles.COCKPIT_LIST)
        self.assertEqual((laid[0], laid[-1]), (yellow[0], yellow[-1]))  # kept as made


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawnCockpitIdeasTests(unittest.TestCase):
    """The new Cockpit parts as drawn."""

    @classmethod
    def setUpClass(cls):
        DrawnStyleTests.setUpClass()

    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def test_my_laps_card_shows_each_sector_in_its_colour(self):
        from turbohud.core.hud import Row, Sectors, laps_box
        from turbohud.overlay.window import SectionWindow

        card = laps_box(1.0)
        window = self.window('times', hud='cockpit', size=(round(card.width), round(card.height)))
        self.assertEqual(window.laid.layout, styles.COCKPIT_LAPS)
        rows = [Row(name, 'medium', right='1:21.000') for name in styles.LAPS_NAMES]
        window.show_content(rows, level=Sectors(('#c77dff', '#5ee07a', None)))
        image = self.image(window)
        bottom = image.height() - 6
        purple = image.pixelColor(image.width() // 6, bottom)
        green = image.pixelColor(image.width() // 2, bottom)
        self.assertGreater(purple.blue(), purple.green())
        self.assertGreater(green.green(), green.red())
        self.assertIsInstance(window, SectionWindow)

    def test_my_laps_card_keeps_its_margin_at_the_right(self):
        # The user's picture (2026-12-23): the right half's dashes on the card's edge; the margin counted twice.
        from turbohud.core.hud import Row, laps_box

        card = laps_box(1.0)
        for wider in (0, 80):
            window = self.window('times', hud='cockpit', size=(round(card.width) + wider, round(card.height)))
            window.show_content([Row(name, 'medium', right='1:21.000') for name in styles.LAPS_NAMES])
            image = self.image(window)
            lit = [
                x
                for x in range(image.width())
                if any(image.pixelColor(x, y).lightness() > 120 for y in range(10, round(card.baselines[1])))
            ]
            left, right = min(lit), image.width() - 1 - max(lit)
            self.assertGreater(right, card.pad * 0.7)
            self.assertAlmostEqual(left, right, delta=5)

    def test_a_lap_time_ends_at_the_right_and_a_running_one_keeps_still(self):
        # The user's picture (2026-12-23): Current's 1:13.763 stopped short of the same time under Last.
        from turbohud.hud.painter import text_advance, time_pieces

        for text in ('1:13.763', '1:11.111', '1:13.7', '0:07.1', styles.NO_LAP):
            x, piece = time_pieces(text, 20, 300)[-1]
            self.assertAlmostEqual(x + text_advance(piece, 20), 300, msg=text)
        colons = {round(time_pieces(text, 20, 300)[1][0], 3) for text in ('0:11.1', '0:48.0', '1:27.4')}
        self.assertEqual(len(colons), 1)

    def standings(self, **more):
        """The Cockpit Standings drawn as the app fits them, with `more` in the app's contents: (image, its right)."""
        from turbohud.core.hud import Row, first_rows, text_box

        lap = Row('Lap 10/15  -  7:14 left', 'title')
        drivers = [Row('Driver', 'small', 'accent', right='Last')]
        drivers += [Row(f' {n}. Driver {n}', 'small', right='1:22.157') for n in range(1, 6)]
        rows = styles.list_with_lap(
            {'lap': [lap], 'laptimes': drivers, 'eventkind': [Row('RACE', 'small')], **more},
            styles.COCKPIT_LIST,
        )

        window = self.window('laptimes', hud='cockpit', size=(520, 260))
        # As the app fits it (app.fit_standings_rows): as tall as these rows.
        box = text_box(first_rows(window.laid, len(rows)), (0, 0, 0, 0), 16, window.measure, window.ink)
        window.setGeometry(*box)
        window.rows_fit = (len(rows), box[3], tuple(row.rule for row in rows))
        window.show_content(rows)
        image = self.image(window)
        return image, max(x for x in range(image.width()) if image.pixelColor(x, 8).alpha() > 0)

    def test_the_standings_head_bar_has_the_flag_box_at_the_right(self):
        from turbohud.core.hud import Row

        image, right = self.standings(yellowflag=[Row('YELLOW', 'title')])
        # The panel ends with its columns (hud.drawn_width): the flag box just inside its right end, yellow.
        corner = image.pixelColor(right - 40, 2)  # above its name's letters
        self.assertGreater(corner.red(), 200)
        self.assertGreater(corner.green(), 170)
        self.assertLess(corner.blue(), 120)
        foot = image.pixelColor(image.width() // 2, image.height() - 4)  # the yellow band
        self.assertGreater(foot.red(), 200)

    def test_the_head_bar_splits_after_the_lap(self):
        from turbohud.core.hud import Row

        head = styles.cockpit_head(Row('Lap 10/15  -  7:14 left', 'title', tail=' · Leader 11'), 'RACE', True)
        rows = styles.split_head([head, Row('Driver', 'small')])
        self.assertEqual(rows[0].band_text, 'RACE  |  LAP 10/15')
        self.assertEqual(rows[0].band_label, 'YELLOW FLAG')  # the box with the first line, drawn over both
        self.assertEqual((rows[1].band, rows[1].band_text), (styles.HEAD_MORE, '7:14 LEFT · LEADER 11'))
        self.assertEqual(rows[2].text, 'Driver')
        self.assertEqual(styles.split_head(rows), rows)  # once only
        alone = styles.cockpit_head(Row('Lap 10/15', 'title'), 'RACE')  # nothing after the lap
        self.assertEqual(styles.split_head([alone]), [alone])
        self.assertEqual(styles.split_head([Row('Driver', 'small')]), [Row('Driver', 'small')])

    def test_the_head_bar_goes_on_two_lines(self):
        # Asked for by the user on 2026-12-10 for a narrow Standings, on 2026-12-12 for every one: large words, the
        # Standings' width kept.
        from turbohud.core.hud import Row, first_rows, text_box

        head = styles.cockpit_head(Row('Lap 10/15  -  7:14 left', 'title', tail=' · Leader 11'), 'RACE', True)
        window = self.window('laptimes', hud='cockpit', size=(300, 260))
        drivers = [Row('Driver', 'small', 'accent', right='Last')]
        drivers += [Row(f' {n}. Driver {n}', 'small', right='1:22.157') for n in range(1, 4)]
        rows = styles.split_head([head, *drivers])
        box = text_box(first_rows(window.laid, len(rows)), (0, 0, 300, 0), 16, window.measure, window.ink)
        window.setGeometry(*box)
        window.rows_fit = (len(rows), box[3], tuple(row.rule for row in rows))
        window.show_content(rows)
        image = self.image(window)
        right = max(x for x in range(image.width()) if image.pixelColor(x, 8).alpha() > 0)
        # The flag's box over both lines: yellow at its right edge high and low, the words' strip dark at the left.
        for y in (3, 45):
            colour = image.pixelColor(right - 4, y)
            self.assertGreater(colour.red(), 180, y)  # 198 on Linux's build (its edge smoothed a little more)
            self.assertLess(colour.blue(), 120, y)
        self.assertLess(image.pixelColor(2, 45).red(), 120)

    def test_nearby_cars_tires_are_rings_with_their_letter(self):
        # Asked for by the user on 2026-12-09: the Cockpit's tire dots gave way to rings in Nearby cars too.
        from turbohud.core.hud import Row, first_rows, text_box

        window = self.window('players', hud='cockpit', size=(360, 80))
        self.assertEqual(window.laid.layout, styles.COCKPIT_NEARBY)
        rows = [Row(' 3. Driver 3', 'small', right='+1.2', tyre='S', tyre_color='#ff3b30')]
        box = text_box(first_rows(window.laid, len(rows)), (0, 0, 0, 0), 16, window.measure, window.ink)
        window.setGeometry(*box)
        window.rows_fit = (len(rows), box[3], tuple(row.rule for row in rows))
        window.show_content(rows)
        image = self.image(window)
        red = [
            (x, y)
            for x in range(image.width())
            for y in range(image.height())
            if image.pixelColor(x, y).red() > 200 and image.pixelColor(x, y).green() < 120
        ]
        self.assertTrue(red)  # the ring
        left, right = min(x for x, _ in red), max(x for x, _ in red)
        top, bottom = min(y for _, y in red), max(y for _, y in red)
        square = (right - left + 1) * (bottom - top + 1)
        self.assertLess(len(red), square / 2)  # a ring and its letter on a dark face; a dot filled most of it

    def test_a_short_name_on_a_banner_sits_in_the_middle_after_its_title(self):
        # Asked for by the user on 2026-12-10: a short name left the Cockpit card empty after the time.
        from turbohud.core import race
        from turbohud.core.hud import font_scale, text_box
        from turbohud.hud import painter

        for style in ('cockpit', 'broadcast'):
            window = self.window('fastest', hud=style)
            window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
            laid = styles.laid_out_rows(race.fastest_rows('Ada', 812_340), window.laid.layout)
            # Measured in the section's own font, as when it is drawn: outside a paint the painter's font is the
            # system's, much wider on Linux's build machine, which left the name no room to move (2026-12-12).
            with painter.using(window.family), painter.styled(window.style):
                (head, _), (rest, at) = window._banner_parts(laid, font_scale(16), 0, 0)
                size = window._lines(laid, font_scale(16))[0].size
                title_end = painter.text_advance(head[0].text, size)
            self.assertEqual(head[0].text, 'FASTEST LAP' + styles.TITLE_GAP)
            self.assertEqual((rest[0].text, rest[0].tail), ('Ada', '  1:21.234'))
            self.assertGreater(
                at, title_end + 20, style
            )  # moved into the middle of the room left after the title

    def test_green_flag_only_in_the_corner_once_the_lights_are_out(self):
        # Asked for by the user on 2026-12-09: GREEN FLAG at the head bar's right, no band at the foot and no frame;
        # on the grid no flag's box.
        from turbohud.core.hud import Row

        image, right = self.standings()
        corner = image.pixelColor(right - 40, 2)
        self.assertGreater(corner.green(), corner.red() + 80)
        foot = image.pixelColor(image.width() // 2, image.height() - 4)
        self.assertLess(foot.green(), 150)  # the panel, not a green band
        edge = image.pixelColor(1, image.height() // 2)  # the panel's left side: no green frame
        self.assertLess(edge.green(), 150)
        image, right = self.standings(onthegrid=[Row('GRID', 'small')])
        corner = image.pixelColor(right - 40, 2)
        self.assertLess(corner.green(), 100)  # the head bar's dark strip

    def test_the_radar_band_reaches_the_middle_and_lines_mark_the_cars_ends(self):
        # The user's review (2026-12-09): two lines across at the local car's nose and tail, and a car's band from
        # the edge to the middle line, at its height.
        from turbohud.core.race import Blip, RadarView, radar_car_size
        from turbohud.overlay.window import RADAR_CAR_AT

        window = self.window('radar', hud='cockpit', size=(240, 240))
        window.show_content([], radar=RadarView(1.0, (Blip(0.0, -2.6, 0.0, 0.0),), view=20.0, within=0.5))
        image = self.image(window)
        box = 238  # the radar's square, 1 px in from each side
        middle_x, middle_y = 1 + box / 2, 1 + box * RADAR_CAR_AT
        width, length = radar_car_size(box * (1 - RADAR_CAR_AT) / 20.0, box)
        # Between the car beside and the local car (in the middle): still the band.
        near_middle = image.pixelColor(round(middle_x - width * 1.1), round(middle_y + length * 0.25))
        self.assertGreater(near_middle.red(), near_middle.green() + 60)  # red right up to the middle line
        right = image.pixelColor(round(middle_x) + 40, round(middle_y - length / 2))
        self.assertGreater(
            right.lightness(), image.pixelColor(round(middle_x) + 40, round(middle_y)).lightness() + 30
        )


class CockpitRestTests(unittest.TestCase):
    """The other Cockpit sections in the look of those made from the user's ideas (asked for on 2026-12-09)."""

    def test_tiles_a_label_over_each_number(self):
        from turbohud.core.hud import Row

        def tiles(rows, layout):
            return [(row.text, row.right, row.color) for row in styles.laid_out_rows(rows, layout)]

        lap = Row('Lap 10/15  -  7:14 left', 'title', tail=' · Leader 11', tail_color='text@0.50')
        self.assertEqual(
            tiles([lap], styles.COCKPIT_PROGRESS),
            [
                ('LAP', '10/15', 'text'),
                ('LEFT', '7:14', 'text'),
                ('LEADER', '11', 'text'),
            ],  # the leader whole
        )
        spectating = Row('Spectating  -  Lap 3/10', 'title')
        self.assertEqual(tiles([spectating], styles.COCKPIT_PROGRESS), [('SPECTATING · LAP', '3/10', 'text')])
        self.assertEqual(tiles([Row('Finished - 15 laps', 'title')], styles.COCKPIT_PROGRESS)[0][1], '15')
        self.assertEqual(
            tiles([Row('1:18.4', 'big')], styles.COCKPIT_CURRENT), [('LAP TIME', '1:18.4', 'text')]
        )
        delta = Row('+1.54', 'medium', 'behind', tail=' vs best')
        self.assertEqual(tiles([delta], styles.COCKPIT_DELTA), [('VS BEST', '+1.54', 'behind')])
        no_best = Row('-', 'medium', tail=' vs best')
        self.assertEqual(tiles([no_best], styles.COCKPIT_DELTA), [('VS BEST', '-', 'text')])
        self.assertEqual(
            tiles([Row('21:14', 'medium')], styles.COCKPIT_CLOCK), [('', '21:14', 'text')]
        )  # no label
        for section in ('lap', 'current', 'delta', 'localtime'):
            self.assertIn(styles.layout_of('cockpit', section), styles.TILES_LAYOUTS)
            self.assertNotIn(styles.layout_of('broadcast', section), styles.TILES_LAYOUTS)

    def test_a_card_of_tiles_fits_its_tiles(self):
        from turbohud.core.hud import Row, tiles_box

        tiles = [Row('LAP', 'title', right='10/15'), Row('LEFT', 'title', right='7:14')]
        small, big = tiles_box(tiles, 1.0), tiles_box(tiles, 2.0)
        self.assertAlmostEqual(big.width / small.width, 2.0, delta=0.1)
        self.assertLess(small.lefts[0] + small.widths[0], small.lefts[1])  # side by side, apart
        self.assertLessEqual(small.lefts[1] + small.widths[1], small.width)
        self.assertLess(small.label_baseline, small.value_baseline)
        self.assertLessEqual(small.value_baseline, small.height)
        clock = tiles_box([Row('', 'medium', right='21:14')], 1.0)  # no label: no room for one
        self.assertLess(clock.height, tiles_box([Row('TIME', 'medium', right='21:14')], 1.0).height)
        wider = tiles_box([Row('LAP', 'title', right='9/9'), tiles[1]], 1.0, least=tiles)
        self.assertEqual(wider.widths, small.widths)  # a shorter number keeps the sample's room

    def test_banners_with_their_title_first(self):
        from turbohud.core.hud import Row

        (leader,) = styles.banner_rows([Row('New Race Leader  -  Ada Example', 'title', centred=True)])
        self.assertEqual(
            (leader.text, styles.title_of(leader), leader.centred),
            ('NEW RACE LEADER    Ada Example', 'NEW RACE LEADER', False),
        )
        (fastest,) = styles.banner_rows([Row('Fastest Lap  -  Ada Example', 'title', tail='  1:21.058')])
        self.assertEqual(fastest.tail, '  1:21.058')
        battle = [
            Row('Battle for P2', 'title'),
            Row('Possible Overtake', 'title', '#ffc61a'),
            Row('Ada Example  vs  Bo Sample', 'title'),
        ]
        (one,) = styles.banner_rows(battle)
        self.assertEqual(
            (one.text, one.tail), ('BATTLE FOR P2    Ada Example  vs  Bo Sample', '')
        )  # no Possible Overtake (the user, 2026-12-09)
        (watched,) = styles.banner_rows(
            [Row('Watching', 'title', '#ffc61a'), Row('P6  Ada Example', 'title')]
        )
        self.assertEqual(styles.title_of(watched), 'WATCHING')
        for section in ('leader', 'fastest', 'battle', 'watched'):
            self.assertEqual(styles.layout_of('cockpit', section), styles.COCKPIT_BANNER)

    def test_nearby_on_badges_the_players_own_lit(self):
        from turbohud.core.hud import Row

        rows = [Row(' 1. Ada Example', 'small', right='-1.2'), Row(' 2. You', 'small', 'accent')]
        first, mine = styles.laid_out_rows(rows, styles.layout_of('cockpit', 'players'))
        self.assertEqual((first.badge, first.own, mine.badge, mine.own), ('1', False, '2', True))
        self.assertTrue(first.text.startswith(styles.BADGE_ROOM))

    def test_the_yellow_flag_under_a_head_bar(self):
        from turbohud.core.hud import RACE_SECTIONS, Row

        rows = [
            Row('YELLOW  -  Sector 2', 'title', '#111111', centred=True),
            Row('S2  Ada Example  off track', 'small', '#111111'),
        ]
        head, report = styles.laid_out_rows(rows, styles.COCKPIT_YELLOW)
        self.assertEqual(
            (head.band_text, head.band_label, head.band),
            ('SECTOR 2', 'YELLOW FLAG', styles.FLAG_BOXES['yellow'][1]),
        )
        self.assertEqual((report.text, report.color), (rows[1].text, 'text'))
        section = next(s for s in RACE_SECTIONS if s.name == 'yellowflag')
        self.assertTrue(section.background)
        self.assertEqual(
            styles.laid_out(section, styles.COCKPIT_YELLOW).background, ''
        )  # the dark card, no yellow box


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawnCockpitRestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        DrawnStyleTests.setUpClass()

    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def test_a_card_of_tiles_draws_its_label_and_number(self):
        from turbohud.core.hud import Row

        window = self.window('delta', hud='cockpit', size=(160, 70))
        self.assertEqual(window.laid.layout, styles.COCKPIT_DELTA)
        window.show_content([Row('+1.54', 'medium', 'behind', tail=' vs best')])
        image = self.image(window)
        colours = (image.pixelColor(x, y) for x in range(image.width()) for y in range(image.height()))
        red = sum(c.red() > 200 and c.green() < 140 for c in colours)
        self.assertGreater(red, 20)  # the delta in its colour

    def test_a_banners_title_on_its_box(self):
        from turbohud.core.hud import Row
        from turbohud.overlay.window import COCKPIT_BANNER_BOXES

        window = self.window('fastest', hud='cockpit', size=(420, 40))
        window.show_content(
            [Row('Fastest Lap  -  Ada Example', 'title', '#ffffff', tail='  1:21.058', centred=True)]
        )
        image = self.image(window)
        box = image.pixelColor(
            6, image.height() // 2 + 8
        )  # the box's foot at its left, under the title's letters
        want = COCKPIT_BANNER_BOXES['fastest']
        self.assertLess(abs(box.red() - int(want[1:3], 16)), 40)
        self.assertGreater(box.blue(), box.green())


class BroadcastStyle2Tests(unittest.TestCase):
    """Broadcast Pro (asked for by the user on 2026-12-10, the Apex Slash concept): a fifth style with its own
    layouts, Broadcast left as it was."""

    @staticmethod
    def measure(text, size):
        return len(text) * size * 0.5

    def test_it_is_registered_with_its_label_palette_and_angular_look(self):
        style = styles.STYLES['broadcast2']
        self.assertEqual(style.label, 'Broadcast Pro')
        self.assertEqual(style.accent, '#e10620')  # TSURA's racing red
        self.assertEqual(style.panel[:3], (9, 13, 22))  # #090D16
        self.assertEqual(styles.CHARCOAL[:3], (24, 29, 39))  # #181D27
        self.assertEqual(style.family, 'Barlow Condensed')
        self.assertGreater(style.cut, 0)
        self.assertGreater(style.rail, 0)
        self.assertEqual(styles.style_value('broadcast2'), 'broadcast2')
        from turbohud.core.hud import COLOUR_BLIND

        self.assertEqual(COLOUR_BLIND[style.accent], COLOUR_BLIND['#e10600'])  # blue, as Broadcast's red
        for name in ('classic', 'broadcast', 'cockpit', 'minimal'):  # the others keep their rounded panels
            self.assertEqual((styles.STYLES[name].cut, styles.STYLES[name].rail), (0.0, 0.0), name)

    def test_its_own_layouts_and_broadcasts_unchanged(self):
        own = {
            'carstatus': 'broadcast2-status',
            'laptimes': 'broadcast2-list',
            'leader': 'broadcast2-leader',
            'fastest': 'broadcast2-fastest',
            'battle': 'broadcast2-banner',
            'watched': 'broadcast2-banner',
            'speed': 'broadcast2-bar',
            'shortcut': 'broadcast2-penalty',
        }
        broadcast = {
            'carstatus': 'broadcast-status',
            'laptimes': 'broadcast-list',
            'leader': 'broadcast-leader',
            'fastest': 'broadcast-fastest',
            'battle': '',
            'watched': '',
            'speed': 'broadcast-bar',
            'shortcut': 'broadcast-penalty',
        }
        for name, layout in own.items():
            self.assertEqual(styles.layout_of('broadcast2', name), layout, name)
            self.assertEqual(styles.layout_of('broadcast', name), broadcast[name], name)
        self.assertEqual(styles.layout_of('broadcast2', 'players'), '')  # the generic panel
        self.assertEqual(
            styles.layout_of('broadcast2', 'carstatus', centred=True), ''
        )  # Mid text, as Broadcast

    def test_the_banners_keep_everything_they_show(self):
        from turbohud.core.hud import Row

        fastest = styles.laid_out_rows(
            [Row('Fastest Lap  -  Ada Example', 'title', tail='  1:02.345', tail_color='#c77dff')],
            styles.BROADCAST2_BANNER,
        )
        self.assertEqual([(r.text, r.tail) for r in fastest], [('FASTEST LAP    Ada Example', '  1:02.345')])
        battle = styles.laid_out_rows(
            [
                Row('Battle for P2', 'title'),
                Row('Possible Overtake', 'title', '#ffd23f'),
                Row('A  vs  B', 'title'),
            ],
            styles.BROADCAST2_BANNER,
        )
        self.assertEqual(
            [(r.text, r.tail, r.tail_color) for r in battle],
            [('BATTLE FOR P2    A  vs  B', '  POSSIBLE OVERTAKE', '#ffd23f')],
        )
        self.assertEqual(styles.title_of(battle[0]), 'BATTLE FOR P2')
        watched = styles.laid_out_rows(
            [Row('Watching', 'title'), Row('P3  Ada', 'title')], styles.BROADCAST2_BANNER
        )
        self.assertEqual([r.text for r in watched], ['WATCHING    P3  Ada'])
        self.assertEqual(styles.laid_out_rows([], styles.BROADCAST2_BANNER), [])

    def test_its_boxes_are_broadcasts_where_the_data_is_arranged_the_same(self):
        from turbohud.core.hud import RACE_SECTIONS, base_size

        for name in ('leader', 'speed', 'shortcut', 'carstatus', 'laptimes'):
            section = next(s for s in RACE_SECTIONS if s.name == name)
            mine = styles.laid_out(section, styles.layout_of('broadcast2', name))
            theirs = styles.laid_out(section, styles.layout_of('broadcast', name))
            self.assertEqual(base_size(mine, 1.0, self.measure), base_size(theirs, 1.0, self.measure), name)

    def test_the_lower_bar_gets_the_running_lap_and_the_delta(self):
        from turbohud.core.hud import BAR_DELTA_SLOT, LAP_SLOT, Row

        contents = {
            'speed': [Row('123', 'big', tail=' km/h')],
            'current': [Row('1:02.3', 'big')],
            'delta': [Row('+0.42', 'big', 'behind', tail=' vs best')],
        }
        rows = styles.speed_contents(contents, styles.BROADCAST2_BAR)
        self.assertEqual([r.slot for r in rows][1:], [LAP_SLOT, BAR_DELTA_SLOT])
        self.assertEqual(rows, styles.speed_contents(contents, styles.BROADCAST_BAR))

    def test_the_standings_get_the_lap_on_top(self):
        from turbohud.core.hud import Row

        contents = {'laptimes': [Row(' 1. Ada', 'medium')], 'lap': [Row('Lap 3/10  -  4:00 left', 'title')]}
        rows = styles.list_with_lap(contents, styles.BROADCAST2_LIST)
        laid = styles.laid_out_rows(rows, styles.BROADCAST2_LIST)
        self.assertEqual((laid[0].text, laid[0].right), ('LAP 3/10', '4:00 LEFT'))
        self.assertTrue(styles.has_heading(laid))  # on the red strip

    def test_kept_in_the_settings_presets_and_its_own_layout(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(folder, ignore_errors=True))
        path = folder / 'settings.json'
        places = {
            'laptimes': SectionPlace(0, 0, 200, 300, style='broadcast2'),
            'speed': SectionPlace(0, 400, 200, 80),
        }
        kept = {'broadcast2': {'speed': SectionPlace(10, 20, 300, 90)}}
        save_settings(path, replace(Settings(), hud_style='broadcast2', sections=places, style_layouts=kept))
        loaded = load_settings(path)
        self.assertEqual(loaded.hud_style, 'broadcast2')
        self.assertEqual(loaded.sections['laptimes'].style, 'broadcast2')
        self.assertEqual(loaded.style_layouts['broadcast2']['speed'], kept['broadcast2']['speed'])
        made = presets.with_style(places, 'broadcast2')
        layout = folder / 'layout.json'
        presets.save_file(layout, made, (2560, 1440), 16)
        _size, read = presets.load_file(layout)
        self.assertEqual((read['laptimes'].style, read['speed'].style), ('broadcast2', 'broadcast2'))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawnBroadcastStyle2Tests(unittest.TestCase):
    """Broadcast Pro as drawn: its angular panels and banners, and Broadcast still on its own paths."""

    setUpClass = classmethod(DrawnStyleTests.setUpClass.__func__)
    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def drawn(self, name, rows=None, size=(300, 60), hud='broadcast2', banner=None):
        from turbohud.core.hud import RACE_SECTIONS

        window = self.window(name, hud=hud, size=size)
        window.set_locked(True)
        section = next(s for s in RACE_SECTIONS if s.name == name)
        window.show_content(list(section.samples[0]) if rows is None else rows, banner=banner)
        return window, self.image(window)

    @staticmethod
    def red(colour):
        return colour.alpha() > 200 and colour.red() > 180 and colour.green() < 60 and colour.blue() < 80

    def test_a_panel_has_its_red_rail_and_cut_corners(self):
        _window, image = self.drawn('lap')
        middle = image.height() // 2
        self.assertTrue(self.red(image.pixelColor(4, middle)))  # the rail, leaning with the left edge
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)  # a parallelogram: its top left corner cut
        self.assertEqual(
            image.pixelColor(image.width() - 1, image.height() - 1).alpha(), 0
        )  # and its bottom right
        self.assertGreater(image.pixelColor(image.width() - 2, 1).alpha(), 100)  # its top right there
        _window, plain = self.drawn('lap', hud='broadcast')
        self.assertFalse(self.red(plain.pixelColor(4, middle)))  # Broadcast: no rail

    def test_text_in_italic(self):
        from turbohud.core.styles import ITALIC, STYLES, section_family

        window, _image = self.drawn('lap')
        self.assertEqual(window.family, 'Barlow Condensed' + ITALIC)
        self.assertEqual(
            section_family('My Font', STYLES['broadcast2']), 'My Font' + ITALIC
        )  # a section's own too
        self.assertEqual(section_family(None, STYLES['broadcast']), 'Barlow Condensed')  # Broadcast upright

    def test_the_standings_rows_on_strips_with_white_badges(self):
        from turbohud.core.styles import BROADCAST2_LIST, laid_out_rows

        window, image = self.drawn('laptimes', size=(500, 300))
        rows = laid_out_rows(window.section.samples[0], BROADCAST2_LIST)
        self.assertTrue(any(row.badge for row in rows))  # the positions apart from the names
        whites = [
            image.pixelColor(x, y)
            for x in range(120)
            for y in range(40, 120)
            if min(
                image.pixelColor(x, y).red(), image.pixelColor(x, y).green(), image.pixelColor(x, y).blue()
            )
            > 230
        ]
        self.assertGreater(len(whites), 50)  # white badges
        plain, _image = self.drawn('laptimes', size=(500, 300), hud='broadcast')
        self.assertFalse(any(row.badge for row in laid_out_rows(plain.section.samples[0], 'broadcast-list')))

    def test_the_banners_lean_with_their_title_on_a_block(self):
        _window, battle = self.drawn('battle', size=(500, 40))
        self.assertTrue(self.red(battle.pixelColor(4, 20)))  # BATTLE FOR P20 on red
        self.assertGreater(battle.pixelColor(498, 1).alpha(), 100)  # the slab's top right
        self.assertEqual(battle.pixelColor(498, 38).alpha(), 0)  # its bottom right leans away
        _window, fastest = self.drawn('fastest', size=(400, 40))
        purple = fastest.pixelColor(4, 20)
        self.assertGreater(purple.blue(), 180)  # the fastest lap's purple, not the red
        self.assertGreater(purple.red(), 150)
        self.assertLess(purple.green(), 160)

    def test_the_leader_as_the_concept_its_title_on_a_raised_tab(self):
        # The user's concept (2026-12-10): NEW RACE LEADER on a red tab above the slab, P1 on white below it.
        _window, image = self.drawn('leader', size=(400, 50))
        self.assertEqual(image.pixelColor(6, 2).alpha(), 0)  # above the P1 block: nothing
        self.assertTrue(any(self.red(image.pixelColor(x, 3)) for x in range(40, 200)))  # the tab, up top
        p1 = image.pixelColor(4, 40)
        self.assertGreater(min(p1.red(), p1.green(), p1.blue()), 220)  # P1's white block

    def test_the_fastest_lap_outlined_with_a_stopwatch(self):
        from turbohud.core.hud import Row

        laid = styles.laid_out_rows([Row('Fastest Lap  -  Ada', 'title')], styles.BROADCAST2_FASTEST)
        self.assertTrue(laid[0].text.startswith(styles.ICON_ROOM + 'FASTEST LAP'))
        self.assertEqual(styles.title_of(laid[0]), styles.ICON_ROOM + 'FASTEST LAP')
        _window, image = self.drawn('fastest', size=(400, 40))
        top = image.pixelColor(200, 1)
        self.assertGreater(top.blue(), 180)  # the outline in the fastest lap's purple
        self.assertGreater(top.red(), 150)
        inside = image.pixelColor(200, 5)  # above the text
        self.assertLess(inside.blue(), 120)  # a dark slab, not a purple one
        room = [image.pixelColor(x, y) for x in range(6, 30) for y in range(8, 32)]
        self.assertTrue(any(min(c.red(), c.green(), c.blue()) > 220 for c in room))  # the stopwatch, white

    def test_the_winner_keeps_the_checkered_flag(self):
        from types import SimpleNamespace

        _window, image = self.drawn(
            'leader', size=(400, 50), banner=SimpleNamespace(winner=True, opacity=1.0)
        )
        right = [image.pixelColor(x, y) for x in range(330, 390, 2) for y in range(4, 44, 2)]
        self.assertTrue(any(c.alpha() > 200 and min(c.red(), c.green(), c.blue()) > 200 for c in right))
        self.assertTrue(any(c.alpha() > 200 and max(c.red(), c.green(), c.blue()) < 60 for c in right))
        p1 = image.pixelColor(4, 25)  # P1's block: white, as the concept
        self.assertGreater(min(p1.red(), p1.green(), p1.blue()), 220)

    def test_the_yellow_flag_stays_yellow_with_a_dark_rail(self):
        _window, image = self.drawn('yellowflag', size=(240, 80))
        inside = image.pixelColor(120, 40)
        self.assertGreater(min(inside.red(), inside.green()), 200)  # still the yellow box
        self.assertLess(inside.blue(), 80)
        rail = image.pixelColor(1, 40)
        self.assertLess(max(rail.red(), rail.green(), rail.blue()), 40)
        # A plain rectangle, not slanted (the user, 2026-12-10): its corners drawn too.
        for x, y in ((238, 1), (1, 78), (238, 78)):
            self.assertGreater(image.pixelColor(x, y).alpha(), 200, (x, y))

    def test_standings_strips_even_and_inside_the_box_the_own_row_not_red(self):
        # Reported by the user on 2026-12-10: the first place's badge and the last place's strip cut off; the own
        # row's red looked as if the driver did something wrong: now the Highlight colour, on a lighter strip.
        from dataclasses import replace

        from turbohud.core.hud import RACE_SECTIONS

        section = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        rows = list(section.samples[0])
        rows[-4] = replace(rows[-4], own=True)  # among the rows the box shows: its last ones
        window, image = self.drawn('laptimes', rows=rows, size=(500, 300))
        column = [image.pixelColor(30, y) for y in range(image.height())]
        runs, start = [], None
        for y, colour in enumerate([*column, None]):
            on = colour is not None and colour.alpha() > 100
            if on and start is None:
                start = y
            elif not on and start is not None:
                runs.append(y - start)
                start = None
        strips = runs[1:]  # the column headings' strip first
        self.assertGreaterEqual(len(strips), 4, runs)
        self.assertLessEqual(max(strips) - min(strips), 2, strips)  # every strip as tall
        self.assertLessEqual(max(strips), 2 * window.font)  # never taller than its row
        self.assertEqual(window.theme.accent_color, '#ffd65a')  # the Highlight colour, yellow at first
        yellow = [
            (x, y)
            for x in range(20, 80)
            for y in range(image.height())
            if (c := image.pixelColor(x, y)).red() > 230 and c.green() > 190 and c.blue() < 130
        ]
        self.assertGreater(len(yellow), 10)  # the own badge in it
        row = sorted(y for _x, y in yellow)[len(yellow) // 2]  # the own row's middle
        strip = [image.pixelColor(x, row) for x in range(90, 400, 5)]
        self.assertFalse(any(self.red(c) and c.green() < 30 for c in strip))  # its strip not the red accent

    def test_a_banners_title_inside_its_block(self):
        # Reported by the user on 2026-12-10: WATCHING and FASTEST LAP ran past their block's right end.
        # Measured on the pixels drawn, not with font metrics: those differ by system (the Mac's fonts are narrower).
        for name in ('watched', 'battle'):
            _window, image = self.drawn(name, size=(500, 40))
            foot = image.height() - 4
            block = image.pixelColor(2, foot)
            end = next(x for x in range(2, 400) if image.pixelColor(x, foot) != block)
            # The title's white letters: in each row, those before the dark slab begins (the driver comes later).
            title_right = 0
            for y in range(1, foot):
                for x in range(2, 400):
                    c = image.pixelColor(x, y)
                    if c.alpha() > 150 and max(c.red(), c.green(), c.blue()) < 90:
                        break  # the dark slab: past the block
                    if min(c.red(), c.green(), c.blue()) > 200:
                        title_right = max(title_right, x)
            self.assertGreater(title_right, 40, name)  # the title found
            # The block's foot past the title's last letter, its italic lean too (the block leans away at its top).
            self.assertGreater(end, title_right, name)

    def test_broadcast_keeps_its_own_paths(self):
        from types import SimpleNamespace
        from unittest import mock

        from turbohud.overlay import window as module

        for hud, expected in (('broadcast', False), ('broadcast2', True)):
            with (
                mock.patch.object(module.SectionWindow, '_paint_leader2') as leader2,
                mock.patch.object(module.SectionWindow, '_paint_banner2') as banner2,
                mock.patch.object(module.SectionWindow, '_paint_leader_banner') as leader,
                mock.patch.object(module, 'draw_bar') as bar,
            ):
                self.drawn(
                    'leader', size=(400, 50), hud=hud, banner=SimpleNamespace(winner=False, opacity=1.0)
                )
                self.drawn('battle', size=(500, 40), hud=hud)
                speed = self.window('speed', hud=hud, size=(600, 80))
                speed.set_locked(False)
                self.image(speed)
            self.assertEqual(
                (leader2.called, banner2.called, leader.called), (expected, expected, not expected), hud
            )
            self.assertEqual(bar.call_args.kwargs.get('modules'), expected, hud)


if __name__ == '__main__':
    unittest.main()


class StyleColourTests(unittest.TestCase):
    """The HUD styles' colours (asked for by the user on 2026-12-10): an accent and a panel colour for each style, from
    ready-made palettes (motorsport and neon ones) or one's own mix, kept in the settings, presets and layout files."""

    def tearDown(self):
        styles.set_style_colours({})

    def test_the_palettes(self):
        self.assertEqual(styles.PALETTES[0].key, styles.AS_MADE)
        self.assertEqual((styles.PALETTES[0].accent, styles.PALETTES[0].panel), ('', ''))
        self.assertEqual(len(styles.PALETTE_KEYS), len(styles.PALETTES))  # keys unique
        self.assertGreaterEqual(
            sum(palette.neon for palette in styles.PALETTES), 10
        )  # the neon ones, as the themes
        for palette in styles.PALETTES[1:]:
            self.assertEqual(styles.hex_colour(palette.accent), palette.accent, palette.key)
            self.assertEqual(styles.hex_colour(palette.panel), palette.panel, palette.key)
            self.assertLess(styles._luminance(palette.panel), 0.02, palette.key)  # panels stay near-black

    def test_white_text_reads_on_every_block(self):
        for colour in (*styles.ACCENT_SWATCHES, '#ffffff', '#00ff00'):
            block = styles.readable_fill(colour)
            self.assertGreaterEqual(1.05 / (styles._luminance(block) + 0.05), styles.WHITE_CONTRAST, colour)
        self.assertEqual(styles.readable_fill('#e10600'), '#e10600')  # a red as it is
        self.assertEqual(styles.readable_fill('#fcee0a'), '#b88a00')  # neon yellow's block gold, not olive

    def test_a_style_in_its_colours(self):
        styles.set_style_colours({'broadcast2': ('#00d8ff', '#05121a'), 'minimal': ('#39ff6a', '')})
        style = styles.style_of('broadcast2')
        self.assertEqual(style.accent, '#00d8ff')
        self.assertEqual(style.panel[:3], (5, 18, 26))
        self.assertEqual(style.panel[3], styles.STYLES['broadcast2'].panel[3])  # its own alpha, for the tint
        self.assertEqual(styles.style_of(None, 'minimal').accent, '#39ff6a')
        self.assertEqual(styles.style_of('broadcast'), styles.style_of('broadcast'))  # untouched: as made
        self.assertEqual(styles.style_of('broadcast').accent, '#e10600')
        self.assertNotEqual(styles.second_panel(style), styles.CHARCOAL)  # the modules from the chosen panel
        styles.set_style_colours({'cockpit': ('#ff3ea5', '')})
        self.assertEqual(styles.style_of('cockpit').edge[:3], (255, 62, 165))  # Cockpit's edge glows in it
        styles.set_style_colours({})
        self.assertEqual(styles.style_of('broadcast2').accent, '#e10620')
        self.assertEqual(styles.second_panel(styles.style_of('broadcast2')), styles.CHARCOAL)

    def test_from_and_to_a_file(self):
        data = {
            'broadcast2': {'accent': '#00D8FF', 'panel': '#05121a'},
            'minimal': {'accent': '#39ff6a', 'panel': '#05121a'},  # no panel to colour
            'classic': {'accent': '#ff0000'},  # Classic's colours are Text, Highlight, Outline
            'cockpit': {'accent': 'red', 'panel': 5},
            'nonsense': {'accent': '#ff0000'},
        }
        colours = styles.style_colours_value(data)
        self.assertEqual(colours, {'broadcast2': ('#00d8ff', '#05121a'), 'minimal': ('#39ff6a', '')})
        self.assertEqual(styles.style_colours_value(styles.style_colours_data(colours)), colours)
        self.assertEqual(styles.style_colours_value('broken'), {})

    def test_which_palette(self):
        self.assertEqual(styles.palette_of('broadcast', {}), styles.AS_MADE)
        self.assertEqual(styles.palette_of('broadcast', {'broadcast': ('#00d8ff', '#05121a')}), 'ice')
        self.assertEqual(
            styles.palette_of('broadcast', {'broadcast': ('#00d8ff', '#000000')}), ''
        )  # one's own mix
        self.assertEqual(
            styles.palette_of('minimal', {'minimal': ('#00d8ff', '')}), 'ice'
        )  # its accent alone


class DrawnStyleColourTests(unittest.TestCase):
    """The colours chosen drawn: Broadcast Pro's rail and heading strip in the accent."""

    setUpClass = classmethod(DrawnStyleTests.setUpClass.__func__)
    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def tearDown(self):
        styles.set_style_colours({})

    def drawn(self, name):
        from turbohud.core.hud import RACE_SECTIONS

        window = self.window(name, hud='broadcast2', size=(300, 230))
        window.set_locked(True)
        section = next(s for s in RACE_SECTIONS if s.name == name)
        window.show_content(list(section.samples[0]))
        return self.image(window)

    def test_the_rail_and_the_strip_in_the_accent(self):
        styles.set_style_colours({'broadcast2': ('#00d8ff', '#05121a')})
        image = self.drawn('carstatus')
        middle = image.height() // 2
        left = [image.pixelColor(x, middle) for x in range(12)]
        self.assertIn((0, 216, 255), [(c.red(), c.green(), c.blue()) for c in left])  # an item's rail neon
        strip = image.pixelColor(image.width() // 2, 3)
        self.assertEqual(
            (strip.red(), strip.green(), strip.blue()), (0, 155, 183)
        )  # the strip deepened for white
        panel = image.pixelColor(image.width() // 2, middle + 4)
        self.assertLess(panel.red(), 20)


class Broadcast2TelemetryTests(unittest.TestCase):
    """Broadcast Pro's car sections and clock as TV telemetry (asked for by the user on 2026-12-10): each item on a slanted
    strip, its name on a slanted tab, the value at the right; the Clock with LOCAL on its tab."""

    def test_their_layouts_and_broadcasts_untouched(self):
        for name in ('health', 'fuel', 'fuelfinish', 'tires', 'draft'):
            self.assertEqual(styles.layout_of('broadcast2', name), styles.BROADCAST2_GAUGE, name)
            self.assertEqual(styles.layout_of('broadcast', name), '', name)
        self.assertEqual(styles.layout_of('broadcast2', 'localtime'), styles.BROADCAST2_CLOCK)
        self.assertEqual(styles.layout_of('broadcast', 'localtime'), '')
        self.assertEqual(styles.STYLES['broadcast2'].label, 'Broadcast Pro')  # renamed, its key kept

    def test_the_rows(self):
        from turbohud.core.hud import Row

        fuel = Row('Fuel 62.0%', 'medium', tail='  ~9.9 laps', level=(0.6, 'ahead'))
        tabbed = styles.tab_row(fuel)
        self.assertEqual(
            (tabbed.text, tabbed.right, tabbed.level), ('FUEL', '62.0%  ~9.9 laps', (0.6, 'ahead'))
        )
        lone = Row('Waiting', 'medium')
        self.assertEqual(styles.tab_row(lone), lone)  # no value after it: as it is
        draft = [Row('Draft 100%  -80% downforce', 'medium'), Row('A driver drafts you 100%', 'medium')]
        laid = styles.laid_out_rows(draft, styles.BROADCAST2_GAUGE)
        self.assertEqual([row.text for row in laid], ['DRAFT', 'A driver drafts you 100%'])  # only the first
        clock = styles.laid_out_rows([Row('21:07', 'big', 'accent')], styles.BROADCAST2_CLOCK)[0]
        self.assertEqual((clock.text, clock.right, clock.right_color), ('LOCAL', '21:07', 'accent'))
        self.assertEqual(styles.laid_out_rows([Row('', 'big')], styles.BROADCAST2_CLOCK)[0].text, '')


class DrawnBroadcast2TelemetryTests(unittest.TestCase):
    setUpClass = classmethod(DrawnStyleTests.setUpClass.__func__)
    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def drawn(self, name, hud='broadcast2'):
        from turbohud.core.hud import RACE_SECTIONS, text_box

        window = self.window(name, hud=hud, size=(10, 10))
        window.font = 16
        window.setGeometry(*text_box(window.laid, (0, 0, 10, 10), 16, window.measure, window.ink, False))
        window.set_locked(True)
        section = next(s for s in RACE_SECTIONS if s.name == name)
        window.show_content(list(section.samples[0]))
        return window, self.image(window)

    @staticmethod
    def red(colour):
        return colour.alpha() > 200 and colour.red() > 180 and colour.green() < 60 and colour.blue() < 80

    def test_a_name_on_its_red_tab_and_the_clock_too(self):
        for name in ('fuel', 'localtime'):
            _window, image = self.drawn(name)
            middle = image.height() // 2
            self.assertTrue(any(self.red(image.pixelColor(x, middle)) for x in range(6, 40)), name)
            _plain, broadcast = self.drawn(name, 'broadcast')
            self.assertFalse(any(self.red(broadcast.pixelColor(x, middle)) for x in range(6, 40)), name)

    def test_a_clock_widened_by_hand_keeps_local_on_its_tab(self):
        # Reported by the user on 2026-12-10: widened by hand, LOCAL went to the middle, half off its red tab.
        from turbohud.core.hud import Row

        window = self.window('localtime', hud='broadcast2', size=(10, 10))
        window.font = 32
        window.setGeometry(0, 0, 520, 66)
        window.extra_width = 194
        window.set_locked(True)
        window.show_content([Row('21:07', 'medium')])
        image = self.image(window)
        middle = image.height() // 2

        def white(x):
            colour = image.pixelColor(x, middle)
            return colour.alpha() > 200 and min(colour.red(), colour.green(), colour.blue()) > 200

        letters = [x for x in range(image.width() // 2) if white(x)]  # LOCAL, in the left half
        self.assertTrue(letters)
        tab = [x for x in range(image.width()) if self.red(image.pixelColor(x, middle))]
        self.assertLess(tab[0], letters[0])
        self.assertGreater(tab[-1], letters[-1])  # every letter of LOCAL on the red tab
        time = range(image.width() * 3 // 4, image.width())  # the time at the right
        self.assertTrue(any(white(x) for x in time))

    def test_the_bars_cells_lean(self):
        from PySide6.QtCore import QRectF, Qt
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud import painter

        image = QImage(100, 10, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        with painter.styled(styles.STYLES['broadcast2']):
            drawing = QPainter(image)
            painter._styled_bar(drawing, QRectF(0, 0, 100, 10), 1.0, QColor('#00ff00'))
            drawing.end()
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)  # the first cell's top left cut
        self.assertGreater(image.pixelColor(0, 9).alpha(), 0)  # its bottom left there


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class EverythingShownTests(unittest.TestCase):
    """Asked for by the user on 2026-12-10: no section hides any of its content because of its height; Vehicle status
    grows as Health, Fuel and Tires do; its heading VEHICLE."""

    setUpClass = classmethod(DrawnStyleTests.setUpClass.__func__)
    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def test_the_names(self):
        from turbohud.core.hud import RACE_SECTIONS

        names = {s.name: s.label for s in RACE_SECTIONS}
        self.assertEqual((names['carstatus'], names['health']), ('Vehicle status', 'Health'))
        self.assertEqual(styles.CAR2_HEADING.text, 'VEHICLE')

    def test_a_bar_under_the_last_row_counted_in_the_height(self):
        from turbohud.core.hud import Row, Section, tight_height

        ink = lambda text, size: (size * 0.7, size * 0.2)
        plain = Section('x', 'X', ((Row('Health 100%', 'medium'),),))
        barred = Section('x', 'X', ((Row('Health 100%', 'medium', level=(1.0, 'ahead')),),))
        self.assertGreater(tight_height(barred, 1.0, ink), tight_height(plain, 1.0, ink) + 5)

    def test_more_rows_than_the_box_was_made_for_drawn_smaller_inside_it(self):
        from turbohud.core.hud import Row, Section, ink_span, kept_inside

        ink = lambda text, size: (size * 0.7, size * 0.2)
        section = Section('x', 'X', ((Row('A driver', 'medium'),),))
        rows = [Row(f'Driver {i}', 'medium') for i in range(6)]
        scale, down = kept_inside(section, rows, 1.0, 0, 80, ink)
        self.assertLess(scale, 1.0)
        top, bottom = ink_span(Section('x', 'X', (tuple(rows),)), scale, ink)
        self.assertGreaterEqual(top + down, 0)
        self.assertLessEqual(bottom + down, 80)
        self.assertEqual(kept_inside(section, rows[:1], 1.0, 3, 80, ink), (1.0, 3))  # fitting: as it was

    def strips(self, extra):
        from dataclasses import replace

        from turbohud.core.hud import RACE_SECTIONS, text_box

        base = next(s for s in RACE_SECTIONS if s.name == 'carstatus')
        rows = list(base.samples[0][:2])
        window = self.window('carstatus', hud='broadcast2', size=(10, 10))
        window.section = replace(window.section, samples=(tuple(rows),))  # as the app shows two items
        window.font = 18
        box = text_box(window.laid, (0, 0, 10, 10), 18, window.measure, window.ink, False)
        window.setGeometry(box[0], box[1], box[2], box[3] + extra)
        window.set_locked(True)
        window.show_content(rows)
        image = self.image(window)
        runs, start = [], None
        for y in range(image.height() + 1):
            on = y < image.height() and image.pixelColor(box[2] // 2, y).alpha() > 150
            if on and start is None:
                start = y
            elif not on and start is not None:
                runs.append((start, y))
                start = None
        return image, runs

    def test_vehicle_status_shares_room_added_among_its_items(self):
        image, runs = self.strips(0)
        self.assertEqual(len(runs), 3, runs)  # VEHICLE, then two items
        self.assertGreaterEqual(image.height() - runs[-1][1], 0)
        _image, taller = self.strips(40)
        self.assertEqual(len(taller), 3, taller)
        heading, grown = taller[0][1] - taller[0][0], [b - a for a, b in taller[1:]]
        self.assertLessEqual(abs(heading - (runs[0][1] - runs[0][0])), 1)  # the heading as it was
        natural = [b - a for a, b in runs[1:]]
        self.assertLessEqual(abs(grown[0] - grown[1]), 3)  # the room shared out evenly
        self.assertGreater(sum(grown), sum(natural) + 30)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class ClassLineStripTests(unittest.TestCase):
    """Reported by the user on 2026-12-10: in Broadcast Pro's multi-class Standings each class's first place was cut
    off, its strip stopping short of the class line above it. Every strip as tall, the line between strips."""

    setUpClass = classmethod(DrawnStyleTests.setUpClass.__func__)
    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def test_a_class_s_first_row_as_tall_as_the_others(self):
        from dataclasses import replace

        from turbohud.core.hud import RACE_SECTIONS, Row

        section = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        drivers = [
            r for r in section.samples[0] if r.text[:1].strip().isdigit() or r.text[:2].strip().isdigit()
        ][:6]
        rows = [Row('Driver', 'small', 'accent')] + [
            replace(
                r,
                rule='GT3' if i == 0 else 'GT4' if i == 3 else '',
                class_color='#3b82f6' if i < 3 else '#ef4444',
            )
            for i, r in enumerate(drivers)
        ]
        for spacing in (1.0, 2.25):
            window = self.window('laptimes', hud='broadcast2', size=(560, 400))
            window.section = replace(window.section, spacing=spacing, samples=(tuple(rows),))
            window.set_locked(True)
            window.show_content(rows)
            image = self.image(window)

            # A strip's row: dark somewhere across it (one column may run through text).
            def dark(y, image=image):
                return any(
                    (c := image.pixelColor(x, y)).alpha() > 150 and max(c.red(), c.green(), c.blue()) < 90
                    for x in range(200, 500, 4)
                )

            runs, start = [], None
            for y in range(image.height() + 1):
                on = y < image.height() and dark(y)
                if on and start is None:
                    start = y
                elif not on and start is not None:
                    if y - start > 4:
                        runs.append(y - start)
                    start = None
            self.assertEqual(
                len(runs), len(rows) - 1, (spacing, runs)
            )  # one per driver (the headings on red)
            self.assertLessEqual(max(runs) - min(runs), 2, (spacing, runs))  # a class's first one too


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class BadgeNumberTests(unittest.TestCase):
    """Reported by the user on 2026-12-10: the Standings' numbers sat off their badges' middle."""

    setUpClass = classmethod(DrawnStyleTests.setUpClass.__func__)

    def test_each_number_in_its_badge_s_middle(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud import painter
        from turbohud.hud.painter import cap_height
        from turbohud.overlay.window import window_flags  # noqa: F401  (Qt is set up)

        for style, slant in (('broadcast2', 6.0), ('cockpit', 0.0)):
            for number in ('1', '7', '20'):
                image = QImage(80, 60, QImage.Format_ARGB32_Premultiplied)
                image.fill(Qt.transparent)
                size, baseline = 24, 40
                with painter.styled(styles.STYLES[style]):
                    drawing = QPainter(image)
                    painter.draw_position(
                        drawing,
                        10,
                        50,
                        baseline,
                        size,
                        number,
                        QColor('#ffffff'),
                        34,
                        ink=QColor('#000000'),
                        slant=slant,
                    )
                    drawing.end()
                dark = [
                    (x, y)
                    for x in range(80)
                    for y in range(60)
                    if (c := image.pixelColor(x, y)).alpha() > 200 and max(c.red(), c.green(), c.blue()) < 80
                ]
                xs, ys = [x for x, _y in dark], [y for _x, y in dark]
                middle_x, middle_y = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
                self.assertLessEqual(abs(middle_x - (10 + 25)), 1.5, (style, number, middle_x))
                self.assertLessEqual(
                    abs(middle_y - (baseline - cap_height(size) / 2)), 1.5, (style, number, middle_y)
                )


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class Broadcast2SpeedTests(unittest.TestCase):
    """Asked for by the user on 2026-12-10: Broadcast Pro's Speed and pedals a plain rectangle, no red line at its
    left, its text upright."""

    setUpClass = classmethod(DrawnStyleTests.setUpClass.__func__)
    window = DrawnStyleTests.window
    image = staticmethod(DrawnStyleTests.image)

    def test_plain_and_upright(self):
        from turbohud.core.hud import RACE_SECTIONS

        window = self.window('speed', hud='broadcast2', size=(600, 90))
        self.assertEqual((window.style.cut, window.style.rail, window.style.italic), (0.0, 0.0, False))
        self.assertFalse(window.family.endswith(styles.ITALIC))
        self.assertTrue(self.window('fuel', hud='broadcast2').style.italic)  # the others as they were
        window.set_locked(True)
        window.show_content(list(next(s for s in RACE_SECTIONS if s.name == 'speed').samples[0]))
        image = self.image(window)
        self.assertGreater(image.pixelColor(1, 1).alpha(), 100)  # its top left corner there: not cut
        left = image.pixelColor(2, image.height() // 2)
        self.assertFalse(left.red() > 180 and left.green() < 60)  # no red line down its left
