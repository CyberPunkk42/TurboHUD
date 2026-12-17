"""The Pit stop section (asked for by the user on 2026-12-16): race.pit_stop_rows and what the reader gives it."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_race import build

from turbohud.core import hud, preview, race


class PitStopRowsTests(unittest.TestCase):
    """The preview's stop: fuel 62% and full in 7.6 s, a 12 s tire change half done, health 78% at 5% a second."""

    def setUp(self):
        self.state = preview.preview_pit_stop(preview.preview_state()[0])

    def rows(self, car=None, state=None, **me):
        state = replace(
            self.state,
            car=replace(self.state.car, **(car or {})),
            players=tuple(replace(p, **me) if p.local else p for p in self.state.players),
            **(state or {}),
        )
        return race.pit_stop_rows(state)

    def tails(self, **options):
        return [(row.text, row.tail.strip()) for row in self.rows(**options)]

    def test_stopped_each_job_with_its_seconds_left(self):
        self.assertEqual(
            self.tails()[:5],
            [
                ('Pit stop 14.2s', 'ready in 7.6s'),  # the longest of them
                ('Fuel 62.0%', 'full in 7.6s'),
                ('Finish +4.8 laps', ''),
                ('Tires 81%', 'change 6.0s'),
                ('Health 78%', 'repaired in 4.4s'),
            ],
        )

    def test_in_the_pit_lane_what_the_stop_will_need(self):
        tails = self.tails(car={'tire_change': 0.0}, in_box=False, pit_stopped=0.0, pit_seconds=3.0)
        self.assertEqual(tails[0], ('Pit stop 3.0s', 'needs 12.0s'))
        self.assertIn(('Tires 62%', 'change 12.0s'), tails)

    def test_seconds_until_the_fuel_is_enough_to_finish(self):
        laps = self.state.laps_to_go
        car = self.state.car
        used = car.fuel_tank - (laps - 2) * car.fuel_per_lap  # two laps short
        row = self.rows(car={'fuel_used': used})[2]
        self.assertEqual((row.text, row.color), ('Finish −2.0 laps', 'behind'))
        self.assertEqual(row.tail.strip(), f'enough in {2 * car.fuel_per_lap / car.refuel_rate:.1f}s')
        # A full tank is not enough: no time to promise.
        row = self.rows(car={'fuel_used': car.fuel_tank // 2, 'fuel_per_lap': car.fuel_tank / 2.0})[2]
        self.assertEqual((row.color, row.tail), ('behind', ''))

    def test_all_done_is_ready(self):
        done = {'fuel_used': 0, 'tire_change': 1.0, 'health': 1.0}
        rows = self.rows(car=done)
        self.assertEqual((rows[0].tail.strip(), rows[0].tail_color), ('ready', 'ahead'))
        self.assertEqual(rows[3].tail.strip(), 'changed')

    def test_on_the_way_out_only_the_times(self):
        for me in ({'in_box': False}, {'in_pit': False, 'in_box': False}):
            rows = self.rows(car={'tire_change': 0.0}, pit_stopped=12.1, pit_seconds=23.4, **me)
            self.assertEqual((rows[0].text, rows[0].tail.strip()), ('Pit stop 23.4s', 'stopped 12.1s'))
            self.assertTrue(all(not row.tail for row in rows[1:]))
            self.assertFalse(any(row.tyre for row in rows))  # nothing left to pick

    def test_the_compounds_with_the_one_picked(self):
        rows = [row for row in self.rows() if row.tyre]
        self.assertEqual([(r.text, r.tyre) for r in rows], [('Soft', 'S'), ('Medium', 'M'), ('Hard', 'H')])
        self.assertEqual([r.tail.strip() for r in rows], ['', 'picked', ''])
        self.assertEqual([r.middle for r in rows], ['~9.8 laps', '~17.1 laps', '~24.4 laps'])
        rows = [row for row in self.rows(car={'compound': 2, 'wear_per_lap': None}) if row.tyre]
        self.assertEqual([r.tail.strip() for r in rows], ['', '', 'picked'])
        self.assertEqual({r.middle for r in rows}, {'-'})  # no whole lap driven yet

    def test_names_not_read_or_in_another_order(self):
        rows = race.compound_rows(replace(self.state.car, compounds=(('', 1), ('', 1))))
        self.assertEqual([(r.text, r.tyre) for r in rows], [('Tires 1', 'S'), ('Tires 2', 'H')])
        rows = race.compound_rows(replace(self.state.car, compounds=(('Hard', 1), ('Soft', 1))))
        self.assertEqual([r.tyre for r in rows], ['H', 'S'])

    def test_steering_told_only_to_who_drives_and_has_a_choice(self):
        def told(**options):
            return race.PICK_TIRES in [row.text for row in self.rows(**options)]

        self.assertTrue(told())
        self.assertFalse(told(state={'replay': True}))
        self.assertFalse(told(state={'spectating': True}))
        self.assertFalse(told(car={'compounds': (('Medium', 1),)}))
        self.assertFalse(told(car={'tires_on': False}))

    def test_only_the_jobs_the_event_has(self):
        self.assertEqual(
            [text for text, _tail in self.tails(car={'tires_on': False, 'health': None})],
            ['Pit stop 14.2s', 'Fuel 62.0%', 'Finish +4.8 laps'],
        )
        self.assertEqual(self.rows(car={'tires_on': False, 'health': None, 'fuel_on': False}), [])

    def test_rates_not_read_promise_nothing(self):
        tails = self.tails(car={'refuel_rate': None, 'repair_rate': 0.0, 'tire_change': 1.0})
        self.assertEqual([tail for _text, tail in tails[:5]], ['ready', '', '', 'changed', ''])

    def test_shown_in_the_pits_only(self):
        self.assertEqual(self.rows(pit_seconds=None), [])  # on the track, or left standing (PitStops)
        self.assertEqual(race.pit_stop_rows(replace(self.state, car=None)), [])

    def test_the_first_row_says_which_body(self):
        rows = self.rows()
        self.assertEqual([row.body for row in rows], [17] + [None] * (len(rows) - 1))
        self.assertIsNone(self.rows(car={'body': None})[0].body)

    def test_room_for_the_car_at_the_left(self):
        section = next(s for s in hud.RACE_SECTIONS if s.name == 'pitstop')
        without = replace(section, car=False)

        def measure(text, size):
            return len(text) * size / 2

        for scale in (0.7, 1.0, 2.0):
            wide, tall = hud.base_size(section, scale, measure)
            self.assertEqual(
                (wide - hud.car_room(section, scale), tall), hud.base_size(without, scale, measure)
            )
            width, height = hud.car_size(section, scale)
            self.assertGreater(hud.car_room(section, scale), width)
            self.assertLess(height, tall)
        self.assertEqual(hud.car_room(without, 1.0), 0)
        self.assertEqual([s.name for s in hud.RACE_SECTIONS if s.car], ['pitstop'])

    def test_off_at_first_in_the_car_category(self):
        self.assertIn('pitstop', hud.OFF_AT_FIRST)
        self.assertIn('pitstop', dict(hud.PANEL_CATEGORIES)['Car'])


class PitReaderTests(unittest.TestCase):
    def car(self, pit_area=True, **options):
        reader = build(
            [10_000],
            laps_completed=0,
            clock=20_000,
            limit=0,
            name='A',
            car=(1.0, 2.0),
            pit_area=pit_area,
            **options,
        )
        return reader.read().car

    def test_how_fast_the_pits_fill_and_repair(self):
        car = self.car(pit_rates=(168, 170, 2.5))
        self.assertAlmostEqual(car.refuel_rate, 169 * race.TICKS_PER_SECOND)
        self.assertAlmostEqual(car.repair_rate, 2.5 * race.TICKS_PER_SECOND / 500)
        outside = self.car(pit_area=False, pit_rates=(168, 170, 2.5))
        self.assertEqual((outside.refuel_rate, outside.repair_rate), (None, None))  # read in the pits only
        missing = self.car()
        self.assertEqual((missing.refuel_rate, missing.repair_rate), (None, None))

    def test_the_cars_body_for_its_picture(self):
        self.assertEqual(self.car(body=17).body, 17)
        self.assertEqual(self.car(body=0).body, 0)
        self.assertIsNone(self.car(body=18).body)  # one TSU does not have
        self.assertIsNone(self.car().body)  # not read
        self.assertEqual(self.car(pit_area=False, body=17).body, 17)  # on the track too, for Vehicle status

    def test_a_lap_in_the_pits_is_noted_and_the_names_reach_the_rings(self):
        def state(**options):
            return build(
                [10_000], laps_completed=0, clock=20_000, limit=0, name='A', car=(1.0, 2.0), **options
            ).read()

        self.assertEqual(state(pit_area=True).pit_laps, {0})
        self.assertEqual(state().pit_laps, frozenset())
        two = {'compounds': 2, 'endurances': (600, 900, 1500)}
        self.assertEqual(state(**two, compound_names=(0, 1, 2)).compounds, ('Soft', 'Medium'))
        self.assertEqual(state(**two).compounds, 2)  # names not read: how many

    def test_the_compounds_names_and_the_one_on_the_car(self):
        car = self.car(compounds=3, endurances=(600, 900, 1500), compound_names=(0, 2, 7), tire_ticks=1)
        self.assertEqual(car.compound, 1)
        self.assertEqual(car.compounds, (('Soft', 480_000), ('Hard', 720_000), ('', 1_200_000)))
        self.assertEqual(self.car().compounds, ())


if __name__ == '__main__':
    unittest.main()
