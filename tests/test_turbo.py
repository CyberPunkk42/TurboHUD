"""The Turbo HUD style (asked for by the user on 2026-12-16, from concepts they chose): its cards' places
(turbohud.core.turbo), what they show (turbohud.core.styles) and their drawing (turbohud.hud.turbo)."""

import importlib.util
import itertools
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path

from turbohud.core import hud, pitstops, rev_colours, speedometers, styles, turbo
from turbohud.core.hud import EVERY_RACE_SECTION, Row
from turbohud.core.preview import preview_sections

TURBO_NAMES = [one.name for one in EVERY_RACE_SECTION if styles.layout_of('turbo', one.name)]


def wide(text, size):
    return len(text) * size * 0.6


def section(name):
    return next(one for one in EVERY_RACE_SECTION if one.name == name)


def contents(name, given=None):
    """The section's rows in Turbo, as its window lays them out from what the app gives it."""
    layout = styles.layout_of('turbo', name)
    rows = styles.turbo_contents(preview_sections() if given is None else given, name, layout)
    return styles.laid_out_rows(rows, layout)


class TurboRowTests(unittest.TestCase):
    def test_the_standings_start_with_the_race_and_the_lap(self):
        rows = contents('laptimes')
        self.assertTrue(rows[0].heading)
        self.assertIn('RACE', rows[0].text)
        self.assertIn('LAP 10/15', rows[0].right)
        self.assertEqual(len(rows), len(preview_sections()['laptimes']) + 1)
        self.assertEqual([row.heading for row in rows[1:]].count(True), 0)

    def test_the_players_row_is_dark_on_its_band_and_the_positions_are_badges(self):
        for name in ('laptimes', 'players', 'points'):
            with self.subTest(section=name):
                rows = contents(name)
                own = [row for row in rows if row.own]
                self.assertEqual(len(own), 1)
                self.assertEqual(own[0].color, styles.TURBO_INK)
                self.assertEqual(own[0].badge, '6')

    def test_nearby_keeps_the_rows_of_no_car_over_its_heading(self):
        cars = preview_sections()['players'][3:]
        rows = contents('players', {'players': [Row('', 'small'), Row('', 'small'), *cars]})
        self.assertEqual([row.heading for row in rows[:4]], [False, False, True, False])

    def test_a_section_with_nothing_to_show_stays_empty(self):
        for name in TURBO_NAMES:
            with self.subTest(section=name):
                self.assertFalse(contents(name, {'other': []}))

    def test_race_progress_has_the_place(self):
        card = turbo.card_for_box(section_laid('lap'), contents('lap'), 400, 90, 16, wide)
        self.assertEqual(
            [text.text for text in card.texts],
            ['LAP', '10/15', 'PLACE', '6/20', 'TIME LEFT', '7:14', 'Leader 11'],
        )

    def test_the_delta_before_a_best_lap(self):
        row = contents('delta', {'delta': [Row('vs best  -', 'medium')]})[0]
        self.assertEqual((row.text, row.right, row.tail), ('DELTA', '-', 'vs best'))

    def test_my_laps_once_finished_show_the_best_lap_not_a_running_one(self):
        given = {
            'current': [Row('1:18.377', 'big', 'accent')],
            'times': [Row('Best lap   ', 'medium', tail='Last 1:19.100')],
        }
        card = turbo.card_for_box(section_laid('times'), contents('times', given), 430, 200, 16, wide)
        texts = [text.text for text in card.texts]
        self.assertEqual(texts[texts.index('BEST') + 1], '1:18.377')
        self.assertEqual(texts[texts.index('LAST') + 1], '1:19.100')

    def test_the_standings_heading_leaves_the_leaders_lap_out_but_says_the_final_lap(self):
        self.assertNotIn('Leader', contents('laptimes')[0].text + contents('laptimes')[0].tail)
        given = {**preview_sections(), 'lap': [Row('Lap 15/15', 'title', tail='  Final lap')]}
        self.assertIn('Final lap', contents('laptimes', given)[0].tail)

    def test_the_first_of_the_standings_is_the_leader_where_the_gaps_show(self):
        rows = [row for row in contents('laptimes') if row.badge]
        self.assertEqual((rows[0].lead, rows[1].lead[0]), ('leader', '+'))
        bare = {
            **preview_sections(),
            'laptimes': [replace(r, lead='') for r in preview_sections()['laptimes']],
        }
        self.assertEqual({row.lead for row in contents('laptimes', bare)}, {''})  # no Gap column

    def test_the_fuel_to_finish_says_to_spare_or_short(self):
        for text, note in (('Finish +4.8 laps', 'laps to spare'), ('Finish -1.2 laps', 'laps short')):
            self.assertEqual(contents('fuelfinish', {'fuelfinish': [Row(text, 'medium')]})[0].tail, note)

    def test_the_dash_has_the_gear_the_speed_the_lap_and_the_fuel(self):
        rows = {row.text: row.right for row in contents('speed')}
        self.assertEqual(list(rows), ['GEAR', 'KM/H', 'LAP', 'FUEL', 'FINISH'])
        self.assertEqual((rows['KM/H'], rows['FUEL'], rows['FINISH']), ('154', '62.0%', '+4.8'))
        alone = contents('speed', {'speed': [Row('96', 'medium', tail=' mph', slot='000')]})
        self.assertEqual([(row.text, row.right) for row in alone], [('MPH', '96')])

    def test_the_pit_stops_times_and_countdowns(self):
        rows = {row.text: row for row in contents('pitstop')}
        self.assertEqual((rows['PIT STOP'].right, rows['PIT STOP'].tail), ('14.2', 'READY IN 7.6s'))
        self.assertEqual((rows['STOPPED'].right, rows['LANE'].right), ('6.0', 'box'))
        self.assertEqual(rows['FUEL'].tail, 'full in 7.6s')
        self.assertEqual((rows['TO FINISH'].right, rows['TO FINISH'].tail), ('+4.8 laps', 'enough fuel'))
        self.assertEqual([name for name, row in rows.items() if row.own], ['Medium'])  # the one picked
        self.assertEqual(rows['Medium'].right, '17 laps')

    def test_the_pit_stop_once_all_is_done(self):
        given = {
            'pitstop': [
                Row('Pit stop 18.6s', 'title', tail='  ready', tail_color='ahead'),
                Row('Fuel 100.0%', 'medium', level=(1.0, 'ahead', 'fuel')),
                Row(
                    'Tires 100%',
                    'medium',
                    tail='  changed',
                    tail_color='ahead',
                    level=(1.0, 'ahead', 'tires'),
                ),
            ],
            'pitlane': [Row('exit', 'small', right='10.0')],
        }
        rows = {row.text: row for row in contents('pitstop', given)}
        self.assertEqual(rows['PIT STOP'].tail, 'DONE')
        self.assertEqual((rows['FUEL'].tail, rows['TIRES'].tail), ('full', 'changed'))
        given['pitlane'] = [
            Row('box', 'small', right='10.0')
        ]  # all done, still in the box: as in the concept
        self.assertEqual(contents('pitstop', given)[0].tail, 'GO')
        given['pitlane'] = [Row('entry', 'small', right='0.0')]  # nothing to wait for, not stopped yet
        self.assertEqual(contents('pitstop', given)[0].tail, 'READY')


def section_laid(name):
    return styles.laid_out(section(name), styles.layout_of('turbo', name))


class TurboCardTests(unittest.TestCase):
    def test_the_dash_has_the_lap_the_pedals_and_the_fuel_at_any_width(self):
        # Reported by the user on 2026-12-18: the lap showed only in a widened box, the pedals were not the concept's.
        rows = contents('speed')
        for gear, share in itertools.product((True, False), (1, 2)):
            with self.subTest(gear=gear, share=share):
                made = styles.laid_out(hud.speed_section(section('speed'), gear=gear), hud.TURBO_DASH)
                given = [row for row in rows if gear or row.text != 'GEAR']
                usual = turbo.card_size(made, 1.0, wide)
                card = turbo.card_for_box(made, given, usual[0] * share, usual[1], 16, wide)
                shown = [text.text for text in card.texts]
                lap = next(row.right for row in rows if row.text == 'LAP')
                for words in ('LAP', lap, 'THROTTLE', 'BRAKE', 'FUEL', 'FINISH'):
                    self.assertIn(words, shown)
                self.assertEqual(shown.count('154'), 1)  # the speed once
                self.assertEqual(any(isinstance(shape, turbo.Dial) for shape in card.shapes), gear)
                pedals = [shape.value for shape in card.shapes if isinstance(shape, turbo.Pedal)]
                self.assertEqual(pedals, ['throttle', 'brake'])
                for text in card.texts:
                    self.assertTrue(0 <= text.x <= card.width and 0 < text.baseline < card.height, text)

    def test_the_dash_without_fuel_has_no_empty_foot_line(self):
        rows = [row for row in contents('speed') if row.text not in ('FUEL', 'FINISH')]
        full, less = (turbo.card(hud.TURBO_DASH, r, 1.0, wide) for r in (contents('speed'), rows))
        self.assertEqual(full.height, less.height)
        lines = [[s for s in card.shapes if isinstance(s, turbo.Box)] for card in (full, less)]
        self.assertEqual(len(lines[0]), len(lines[1]) + 1)

    def test_the_dash_and_the_pit_stop_fit_any_box(self):
        for name in ('speed', 'pitstop'):
            for size in ((260, 200), (900, 200), (500, 900)):
                with self.subTest(section=name, size=size):
                    card = turbo.card_for_box(section_laid(name), contents(name), *size, 30, wide)
                    self.assertLessEqual(card.width, size[0] + 1)
                    self.assertLessEqual(card.height, size[1] + 1)

    def test_every_pit_stop_fits_any_box_and_says_what_the_stop_needs(self):
        rows = contents('pitstop')
        said = {row.text: row.right for row in rows}
        for layout in hud.PIT_STOPS:
            made = styles.laid_out(section('pitstop'), layout)
            for size in ((200, 300), (900, 200), (500, 900)):
                with self.subTest(layout=layout, size=size):
                    card = turbo.card_for_box(made, rows, *size, 30, wide)
                    self.assertLessEqual(card.width, size[0] + 1)
                    self.assertLessEqual(card.height, size[1] + 1)
                    shown = [text.text for text in card.texts]
                    for name in ('PIT STOP', 'STOPPED', 'FUEL', 'TIRES', 'HEALTH'):
                        self.assertIn(said[name], shown)
                    self.assertTrue(any(text.startswith(said['TO FINISH'].split(' ')[0]) for text in shown))
                    marks = [shape for shape in card.shapes if isinstance(shape, turbo.Mark)]
                    self.assertEqual([mark.letter for mark in marks], [row.tyre for row in rows if row.tyre])
                    self.assertTrue(card.car.body)

    def test_the_pit_lanes_line_fills_up_and_a_repair_shows_on_the_car(self):
        # Asked for by the user on 2026-12-18: the last of the Pit stop's concept.
        def placed(where, stood, status, health='  repaired in 4.0s'):
            given = {
                'pitstop': [
                    Row('Pit stop 9.1s', 'title', tail=status),
                    Row('Health 60%', 'medium', tail=health, level=(0.6, 'lift', 'health')),
                ],
                'pitlane': [Row(where, 'small', right=stood)],
            }
            return turbo.card(hud.TURBO_STOP, contents('pitstop', given), 1.0, wide)

        def filled(card, colour):
            return [shape.width for shape in card.shapes if getattr(shape, 'color', '') == colour]

        box = placed('box', '2.0', '  ready in 6.0s')
        whole = filled(box, turbo.LANE_BOX)[0]
        self.assertAlmostEqual(filled(box, turbo.TURBO_PICKED)[0], whole / 4)  # 2 of 8 seconds
        self.assertEqual(len(filled(box, '#ffffff')), 1)  # the way in is behind it, the way out not
        self.assertEqual(box.car.repair, 0.6)
        entry = placed('entry', '0.0', '  needs 6.0s')
        self.assertEqual((filled(entry, turbo.TURBO_PICKED), entry.car.repair), ([], None))
        leaving = placed('exit', '8.0', '  stopped 8.0s', '')
        self.assertEqual(len(filled(leaving, '#ffffff')), 2)
        self.assertAlmostEqual(filled(leaving, turbo.TURBO_PICKED)[0], whole)
        self.assertIsNone(leaving.car.repair)

    def test_the_strip_stays_as_it_is_when_the_compounds_go(self):
        rows = contents('pitstop')
        leaving = [row for row in rows if not row.tyre]
        self.assertEqual(
            pitstops.place(hud.TURBO_STRIP, rows, 1.0, None).height,
            pitstops.place(hud.TURBO_STRIP, leaving, 1.0, None).height,
        )

    def test_the_cockpit_pit_stop_has_the_seconds_alone_under_its_rings(self):
        rows = [
            Row('PIT STOP', 'medium', right='9.1', tail='READY IN 5.1s'),
            Row('FUEL', 'medium', right='100.0%', tail='full', level=(1.0, 'ahead', 'fuel')),
            Row('TO FINISH', 'medium', right='-1.9 laps', tail='enough in 1.3s'),
            Row('HEALTH', 'medium', right='86%', tail='repaired in 2.7s', level=(0.86, 'ahead', 'health')),
        ]
        card = pitstops.place(hud.COCKPIT_STOP, rows, 1.0, None)
        shown = [text.text for text in card.texts]
        for words in ('ready in 5.1s', '100%', 'full', '-1.9', 'enough in', '1.3 s', '2.7 s'):
            self.assertIn(words, shown)
        self.assertEqual([shape.fill for shape in card.shapes if isinstance(shape, turbo.Gauge)], [1.0, 0.86])

    def test_the_dash_fits_any_box_with_and_without_the_gear(self):
        for gear in (True, False):
            made = styles.laid_out(
                hud.speed_section(section('speed'), gear=gear, steering=True), hud.TURBO_DASH
            )
            rows = [row for row in contents('speed') if gear or row.text != 'GEAR']
            for size in ((260, 200), (900, 200), (300, 700)):
                with self.subTest(gear=gear, size=size):
                    card = turbo.card_for_box(made, rows, *size, 30, wide)
                    self.assertLessEqual(card.width, size[0] + 1)
                    self.assertLessEqual(card.height, size[1] + 1)
                    self.assertIn('154', [text.text for text in card.texts])
                    self.assertEqual('5' in [text.text for text in card.texts], gear)
                    self.assertGreater(card.steer_top, 0)

    def test_every_speedometer_fits_any_box_with_and_without_the_gear(self):
        # Asked for by the user on 2026-12-19, from four concepts.
        for (key, (_name, layout, _tip)), gear in itertools.product(
            speedometers.SPEEDOMETERS.items(), (True, False)
        ):
            made = styles.laid_out(hud.speed_section(section('speed'), gear=gear, steering=True), layout)
            rows = made.samples[0]
            for size in ((300, 90), (600, 160), (1200, 160), (400, 600)):
                with self.subTest(speedometer=key, gear=gear, size=size):
                    card = turbo.card_for_box(made, rows, *size, 16, wide)
                    self.assertLessEqual(card.width, size[0] + 1)
                    self.assertLessEqual(card.height, size[1] + 1)
                    self.assertLess(card.steer_top, card.height)
                    words = [text.text for text in card.texts]
                    self.assertIn('154', words)
                    self.assertEqual('4' in words, gear)
                    for text in card.texts:
                        self.assertTrue(0 <= text.x <= card.width and 0 < text.baseline <= card.height)

    def test_the_new_speedometers_have_the_pedals_and_the_revs_in_percent(self):
        for key in ('formula', 'rally', 'hypercar', 'virtual'):
            for gear in (True, False):
                with self.subTest(speedometer=key, gear=gear):
                    made = styles.laid_out(
                        hud.speed_section(section('speed'), gear=gear), speedometers.SPEEDOMETERS[key][1]
                    )
                    card = turbo.card(made.layout, made.samples[0], 1.0, wide, made.samples[0])
                    told = {shape.value for shape in card.shapes if isinstance(shape, turbo.Reading)}
                    self.assertEqual(told, {'throttle', 'brake', *(('revs',) if gear else ())})

    def test_every_speedometer_has_the_fuel_along_its_foot_where_there_is_fuel(self):
        # Asked for by the user on 2026-12-19, as Touring has it.
        less = [row for row in contents('speed') if row.text not in ('FUEL', 'FINISH')]
        for key, (_name, layout, _tip) in speedometers.SPEEDOMETERS.items():
            with self.subTest(speedometer=key):
                full, without = (turbo.card(layout, rows, 1.0, wide) for rows in (contents('speed'), less))
                words = [text.text for text in full.texts]
                self.assertTrue({'FUEL', '62.0%', 'FINISH'} <= set(words))
                self.assertNotIn('FUEL', [text.text for text in without.texts])
                if key != 'touring':
                    self.assertLess(without.height, full.height)

    def test_virtuals_speed_dial_fills_up_to_its_top(self):
        def lit(unit, speed):
            rows = [Row(unit, 'medium', right=speed)]
            card = turbo.card(hud.TURBO_VIRTUAL, rows, 1.0, wide)
            return next(shape.share for shape in card.shapes if isinstance(shape, turbo.Dial))

        self.assertEqual([lit('KM/H', '150'), lit('MPH', '95'), lit('KM/H', '-')], [0.5, 0.5, 0.0])

    def test_a_sections_colours_from_a_file(self):
        value = rev_colours.section_colours_value
        self.assertEqual(value('ice'), 'ice')
        self.assertEqual(value(['#FF3EA5', '#2ee06a']), ('#ff3ea5', '#2ee06a'))
        for wrong in (None, 'own', '', 3, ['#ff3ea5'], ['red', '#2ee06a'], [['a'], 1], {}):
            self.assertIsNone(value(wrong))
        self.assertEqual(set(rev_colours.SET_LINES), set(rev_colours.REV_PALETTES))
        self.assertIsNone(rev_colours.section_scheme(None))
        self.assertEqual(rev_colours.section_scheme('ice'), ('#b8f3ff', '#35b6ff'))
        self.assertIsNone(rev_colours.speed_colours('turbo', ()))  # the style's, as before
        self.assertEqual(rev_colours.speed_colours('own', ('#1', '#2', '#3')), ('#1', '#2'))

    def test_the_rev_colours_go_from_yellow_to_red(self):
        self.assertEqual([turbo.rev_colour(x) for x in (0, 0.5, 1)], ['#ffd000', '#ff7a00', '#ff1f2d'])
        for _name, colours in rev_colours.REV_PALETTES.values():
            self.assertEqual(tuple(turbo.rev_colour(x, colours) for x in (0, 0.5, 1)), colours)
        self.assertEqual(rev_colours.DEFAULT_REV_COLOURS, turbo.REV_COLOURS)

    def test_a_narrow_banners_name_is_never_smaller_than_the_line_under_it(self):
        row = styles.turbo_blue_row(['P1', 'A Driver With A Long Name'])
        card = turbo.card(hud.TURBO_BANNER, (row,), 2.0, wide, width=360)
        name, under = card.texts[:2]
        self.assertGreater(name.size, under.size)

    def test_vehicle_status_keeps_its_parts_places(self):
        # The fuel at the car's left, the tires and the health at its right, in whatever order the rows come.
        card = turbo.card_for_box(section_laid('carstatus'), contents('carstatus'), 440, 240, 16, wide)
        at = {text.text: text.x for text in card.texts}
        self.assertLess(at['FUEL'], card.car.box[0])
        self.assertLess(at['TO FINISH'], card.car.box[0])
        self.assertGreater(at['TIRES'], card.car.box[0])
        self.assertGreater(at['HEALTH'], card.car.box[0])

    def test_a_card_is_as_wide_as_its_box(self):
        for name in TURBO_NAMES:
            if styles.layout_of('turbo', name) not in hud.TURBO_CARDS:
                continue
            with self.subTest(section=name):
                made = section_laid(name)
                width, height = turbo.card_size(made, hud.font_scale(16), wide)
                card = turbo.card_for_box(
                    made, contents(name) or made.samples[0], width + 80, height, 16, wide
                )
                self.assertAlmostEqual(card.width, width + 80)
                for text in card.texts:
                    self.assertLessEqual(text.baseline, height)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawnTurboTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        from turbohud.hud.painter import load_font_files

        cls.app = QApplication.instance() or QApplication([])
        load_font_files(sorted((Path(__file__).resolve().parents[1] / 'assets' / 'fonts').glob('*.ttf')))

    def window(self, name, font=16, extra=0, tint=None):
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        made = {**preview_sections(), 'localtime': [Row('21:47', 'medium')]}
        one = section(name)
        if name == 'speed':
            one = hud.speed_section(one, gear=True)
        window = SectionWindow(Native(), Theme(), one)
        self.addCleanup(window.close)
        window.hud_style, window.backdrop, window.tint_level = 'turbo', True, tint
        window.set_locked(True)
        window.show_content(
            styles.turbo_contents(made, name, window.laid.layout)
            if window.laid.layout in styles.TURBO_LAID
            else made.get(name, []),
            made.get('pedals'),
            1.0 if name == 'blueflag' else None,
            made.get('radar'),
            made.get('trackmap'),
            made.get('levels', {}).get(name),
            made.get('deltaview'),
        )
        if one.bar:
            window.setGeometry(0, 0, *map(round, one.bar[:2]))
        else:
            window.font = font
            x, y, width, height = hud.text_box(window.laid, (0, 0, 0, 0), font, window.measure, window.ink)
            window.extra_width = extra
            window.setGeometry(x, y, width + extra, height)
        return window

    def test_every_pit_stop_is_drawn_and_the_strip_only_in_turbo(self):
        window = self.window('pitstop')
        self.assertEqual(window.laid.layout, hud.TURBO_STOP)
        rows = window.rows
        for style, layout, expected in (
            ('turbo', 'strip', hud.TURBO_STRIP),
            ('cockpit', 'strip', hud.COCKPIT_STOP),
        ):
            with self.subTest(style=style):
                window.hud_style, window.pit_layout = style, layout
                self.assertEqual(window.laid.layout, expected)
                self.assertFalse(window.laid.car)  # it is in the card, not beside rows
                window.show_content(rows)
                _x, _y, width, height = hud.text_box(
                    window.laid, (0, 0, 0, 0), 16, window.measure, window.ink
                )
                self.assertEqual(width > height, expected == hud.TURBO_STRIP)
                window.setGeometry(0, 0, width, height)
                image = self.image(window)
                self.assertGreater(image.pixelColor(width // 2, height - 4).alpha(), 100)
        window.hud_style = 'broadcast'
        self.assertNotIn(window.laid.layout, hud.PIT_STOPS)

    def test_the_pedal_graph_and_the_lap_line_are_drawn_in_every_style_and_empty_without_a_race(self):
        from turbohud.core.lapline import LAP_LINE_SAMPLE
        from turbohud.core.pedalgraph import PEDALS_SAMPLE

        styles_ = ('turbo', 'classic', 'broadcast', 'cockpit', 'minimal', 'broadcast2')
        samples = {'pedalgraph': PEDALS_SAMPLE, 'lapline': LAP_LINE_SAMPLE}
        for name, style in itertools.product(samples, styles_):
            with self.subTest(section=name, style=style):
                window = self.window(name)
                window.hud_style = style
                window.show_content([])
                image = self.image(window)
                self.assertEqual(image.pixelColor(150, 45).alpha(), 0)  # locked, nothing to show
                window.show_content(samples[name])
                self.assertGreater(self.image(window).pixelColor(150, 45).alpha(), 0)
                window.backdrop = False
                self.assertEqual(self.image(window).pixelColor(150, 2).alpha(), 0)  # the lines alone

    def test_the_dash_is_drawn_in_the_chosen_colours(self):
        from PySide6.QtGui import QColor

        window = self.window('speed')
        window.rev_colours = ('#12fe34', '#12fe34', '#12fe34')
        window.setGeometry(*hud.text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
        image = self.image(window)
        wanted = QColor('#12fe34').rgb()
        lit = sum(
            image.pixelColor(x, y).rgb() == wanted
            for x in range(0, image.width(), 2)
            for y in range(0, image.height(), 2)
        )
        self.assertGreater(lit, 40)

    def speedometer(self, key, tint=None):
        window = self.window('speed', tint=tint)
        window.speedometer = key
        window.setGeometry(*hud.text_box(window.laid, (0, 0, 0, 0), 16, window.measure, window.ink))
        return window

    def test_the_new_speedometers_have_no_background_at_tint_0(self):
        # Asked for by the user on 2026-12-19: completely see-through, so not even the panel's red line.
        for key in ('formula', 'rally', 'hypercar', 'virtual'):
            with self.subTest(speedometer=key):
                window = self.speedometer(key, tint=0)
                image = self.image(window)
                across, foot = range(0, window.width(), 3), range(window.height() - 4, window.height())
                self.assertEqual({image.pixelColor(x, y).alpha() for x in across for y in foot}, {0})
                window.tint_level = 100
                middle = self.image(window).pixelColor(window.width() // 2, window.height() - 3)
                self.assertEqual(middle.alpha(), 255)

    def test_the_speedometer_is_the_turbo_styles_alone(self):
        window = self.speedometer('hypercar')
        self.assertEqual(window.laid.layout, hud.TURBO_HYPERCAR)
        window.hud_style = 'cockpit'
        self.assertEqual(window.laid.layout, styles.COCKPIT_RING)

    def test_every_section_has_its_own_colours_in_turbo_alone(self):
        # Asked for by the user on 2026-12-19: the dash's colour sets for every section.
        window = self.window('players')
        usual = window.theme.accent_color, window.style.accent
        window.own_colours = 'ice'
        self.assertEqual((window.theme.accent_color, window.style.accent), ('#b8f3ff', '#35b6ff'))
        image = self.image(window)
        seen = {
            image.pixelColor(x, y).name() for x in range(0, image.width(), 5) for y in range(image.height())
        }
        self.assertIn('#b8f3ff', seen)  # the player's own row
        self.assertIn('#35b6ff', seen)  # the lines
        self.assertNotIn('#ff1f2d', seen)
        window.hud_style = 'cockpit'
        self.assertEqual(window.theme.accent_color, usual[0])
        self.assertNotEqual(window.style.accent, '#35b6ff')
        window.hud_style, window.own_colours = 'turbo', None
        self.assertEqual((window.theme.accent_color, window.style.accent), usual)

    def test_the_yellow_flag_fills_its_box_with_its_text_in_the_middle(self):
        # Reported by the user on 2026-12-17: dragged taller, its text fell out of its panel; and the panel ended above
        # its box's foot with fewer reports than the box has room for.
        window = self.window('yellowflag')
        usual = window.height()
        rows = preview_sections()['yellowflag']
        for reports in (1, 2):
            for added in (0, 160):
                with self.subTest(reports=reports, added=added):
                    window.show_content(
                        styles.turbo_contents(
                            {'yellowflag': rows[: reports + 1]}, 'yellowflag', window.laid.layout
                        )
                    )
                    window.extra_height = added
                    window.setGeometry(0, 0, window.width(), usual + added)
                    image = self.image(window)
                    self.assertGreater(image.pixelColor(image.width() // 2, image.height() - 2).alpha(), 200)
                    word = [
                        y
                        for y in range(image.height())
                        for x in range(20, 70)
                        if image.pixelColor(x, y).getRgb()[:3] == (16, 19, 28)
                    ]
                    self.assertAlmostEqual((min(word) + max(word)) / 2, image.height() / 2, delta=3)

    def test_the_final_lap_fading_in_leaves_the_standings_whole(self):
        # The user's stream (2026-12-27): as the final lap was announced the Standings were a black box for 6 seconds. Its
        # colour comes with how far it is faded in ('text@0.40'), which the heading took for a colour's name.
        for name, style in itertools.product(('laptimes', 'arenatimes', 'lap'), styles.STYLE_NAMES):
            for share in ('0.00', '0.40', '1.00'):
                with self.subTest(section=name, style=style, share=share):
                    window = self.window(name)
                    window.hud_style = style
                    title = Row(
                        'Lap 27/28  -  4:26 left', 'title', tail=' · Final lap', tail_color=f'text@{share}'
                    )
                    given = {**preview_sections(), 'lap': [title]}
                    given['arenatimes'] = given['laptimes']
                    layout = window.laid.layout
                    if layout in styles.TURBO_LAID:
                        rows = styles.turbo_contents(given, name, layout)
                    elif name != 'lap' and layout in styles.LIST_LAYOUTS:
                        rows = styles.list_with_lap(given, layout, name)
                    else:
                        rows = given[name]
                    window.show_content(rows)
                    self.image(window)  # an error in it fails here

    def test_the_final_lap_in_the_heading_fades_in(self):
        window, seen = self.window('laptimes'), []
        for share in ('0.00', '0.50', '1.00'):
            title = Row('Lap 27/28  -  4:26 left', 'title', tail=' · Final lap', tail_color=f'text@{share}')
            window.show_content(
                styles.turbo_contents({**preview_sections(), 'lap': [title]}, 'laptimes', window.laid.layout)
            )
            image = self.image(window)  # kept: its bytes go with it
            seen.append(sum(bytes(image.constBits())))
        self.assertLess(seen[0], seen[1])
        self.assertLess(seen[1], seen[2])

    def test_every_class_strip_is_as_long_as_the_others(self):
        # Those of a class's first driver and of the last row were shorter (the user, 2026-12-17).
        window = self.window('laptimes')
        window.backdrop = False  # nothing under the strips
        colour = '#2f7bff'
        window.show_content(
            [
                Row('Driver', 'small', 'accent', right='Last', right_color='accent'),
                *(
                    Row(f' {place}. A driver', 'small', right='1:22.157', class_color=colour, rule=first)
                    for place, first in ((1, 'GT3'), (2, ''), (3, ''), (1, 'GT4'), (2, ''))
                ),
            ]
        )
        image = self.image(window)
        x = round(hud.MARGIN * hud.font_scale(16) * 0.45) + 2
        lit = [image.pixelColor(x, y).getRgb()[:3] == (0x2F, 0x7B, 0xFF) for y in range(image.height())]
        runs = [len(run) for run in ''.join('x' if on else ' ' for on in lit).split()]
        self.assertEqual(len(runs), 5)
        self.assertLessEqual(max(runs) - min(runs), 1)  # a pixel of rounding
        self.assertGreater(min(runs), 10)

    def image(self, window, room=0):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        image = QImage(
            window.width() + 2 * room, window.height() + 2 * room, QImage.Format_ARGB32_Premultiplied
        )
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.translate(room, room)
        window.draw(painter)
        painter.end()
        return image

    def test_every_section_draws_and_stays_in_its_box(self):
        for one in EVERY_RACE_SECTION:
            for font in (12, 16, 24):
                with self.subTest(section=one.name, font=font):
                    window = self.window(one.name, font)
                    image = self.image(window, room=12)
                    size = (image.width(), image.height())
                    drawn = [
                        (x, y)
                        for x in range(0, size[0], 2)
                        for y in range(0, size[1], 2)
                        if image.pixelColor(x, y).alpha() > 8
                    ]
                    self.assertTrue(drawn)
                    outside = [
                        (x, y) for x, y in drawn if not (10 <= x <= size[0] - 11 and 10 <= y <= size[1] - 11)
                    ]
                    self.assertEqual(outside, [])

    def test_the_panel_has_its_corners_cut_and_the_red_line_round_its_foot(self):
        image = self.image(self.window('fuel'))
        right, foot = image.width() - 1, image.height() - 1
        for corner in ((0, 0), (0, foot), (right, foot)):
            self.assertEqual(image.pixelColor(*corner).alpha(), 0, corner)
        self.assertGreater(image.pixelColor(right, 0).alpha(), 150)
        line = image.pixelColor(image.width() // 2, foot)
        self.assertGreater(line.red(), 200)
        self.assertLess(line.green(), 80)

    def test_the_style_colours_reach_the_red_line(self):
        self.addCleanup(styles.set_style_colours, {})
        styles.set_style_colours({'turbo': ('#00d8ff', '#05121a')})
        line = self.image(self.window('fuel'))
        colour = line.pixelColor(line.width() // 2, line.height() - 1)
        self.assertGreater(colour.blue(), 200)
        self.assertLess(colour.red(), 60)

    def test_the_cars_on_the_map_have_their_places(self):
        self.assertEqual({dot.role: dot.place for dot in preview_sections()['trackmap'].dots}['me'], 6)

    def test_the_red_and_the_purple_change_in_colour_blind_friendly_colours(self):
        self.assertEqual(hud.shade(styles.STYLES['turbo'].accent, hud.COLOUR_BLIND), '#0072b2')
        self.assertEqual(hud.shade(styles.TURBO_PURPLE, hud.COLOUR_BLIND), '#cc79a7')

    def test_text_has_a_dark_edge_where_the_panel_is_see_through(self):
        # Asked for by the user on 2026-12-18, as in the concepts: readable on a bright track at a low tint.
        from turbohud.hud.painter import CLEAR, panel_edge

        alphas = [panel_edge(styles.style_of(None, 'turbo', tint)).alpha() for tint in (0, 25, 50, 100)]
        self.assertEqual((alphas[0], alphas[-1]), (255, 0))
        self.assertEqual(alphas, sorted(alphas, reverse=True))
        self.assertEqual(panel_edge(styles.style_of(None, 'turbo', 100), False).alpha(), 255)  # no panel
        self.assertEqual(panel_edge(styles.style_of(None, 'cockpit', 0)), CLEAR)
        for name in ('fuel', 'laptimes', 'carstatus', 'speed'):
            with self.subTest(section=name):
                image = self.image(self.window(name, tint=0))
                dark = sum(
                    1
                    for x in range(image.width())
                    for y in range(image.height())
                    if image.pixelColor(x, y).alpha() > 200 and image.pixelColor(x, y).lightness() < 20
                )
                self.assertGreater(dark, 50)

    def test_the_tint_strength_goes_from_clear_to_solid(self):
        for name in ('fuel', 'laptimes', 'deltabar', 'trackmap', 'radar'):
            with self.subTest(section=name):
                alphas = []
                for tint in (0, 50, 100):
                    image = self.image(self.window(name, tint=tint))
                    at = (image.width() // 2, 3) if name != 'radar' else (image.width() // 2 - 30, 12)
                    alphas.append(image.pixelColor(*at).alpha())
                self.assertEqual((alphas[0], alphas[2]), (0, 255))
                self.assertTrue(0 < alphas[1] < 255)

    def test_a_widened_card_fills_its_box(self):
        window = self.window('tires', extra=90)
        image = self.image(window)
        self.assertGreater(image.pixelColor(image.width() - 4, image.height() // 3).alpha(), 150)

    def test_the_bars_cells_are_square_and_lit_as_far_as_the_level(self):
        from PySide6.QtCore import QRectF, Qt
        from PySide6.QtGui import QColor, QImage, QPainter

        from turbohud.hud.painter import draw_cells

        image = QImage(125, 10, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        draw_cells(painter, QRectF(0, 0, 125, 10), 0.5, QColor('#00ff00'))
        painter.end()
        green = [x for x in range(125) if image.pixelColor(x, 5).green() > 200]
        self.assertLess(max(green), 64)
        self.assertGreater(max(green), 55)
        gaps = [x for x in range(125) if image.pixelColor(x, 5).alpha() == 0]
        self.assertGreater(len(gaps), 9)


if __name__ == '__main__':
    unittest.main()
