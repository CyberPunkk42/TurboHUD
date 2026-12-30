"""The laps kept from event to event for the delta (turbohud.core.savedlaps)."""

import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import install, race, savedlaps, settings
from turbohud.core.savedlaps import EVENT, RECORD, SAVED, SESSION, SavedLaps, whole_lap

GATES = tuple(((-10.0, z), (10.0, z)) for z in (0.0, 100.0, 200.0))
OTHER = tuple(((-10.0, z), (10.0, z)) for z in (0.0, 100.0, 300.0))


def car(name, *laps, local=False, car='GT3'):
    return race.PlayerState(
        name=name,
        flag=0,
        laps_completed=len(laps) - 1,
        finished=False,
        checkpoints=laps,
        local=local,
        car=car,
    )


def state(*players, clock=1_000_000, **more):
    me = next((player for player in players if player.local), None)
    laps = me.checkpoints if me else ()
    return race.LapState(
        clock,
        0,
        max(len(laps) - 1, 0),
        0,
        [lap[0] for lap in laps],
        checkpoints=laps,
        players=players,
        **{'gates': GATES, **more},
    )


ME = car('Me', (0, 100, 200), (330, 430, 520), (630,), local=True)  # 330, then 300
BO = car('Bo', (0, 90, 180), (280, 380))  # 280


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def laps(self, *states):
        saved = SavedLaps(self.folder)
        for one in states:
            saved.update(one)
        return saved


class KeptTests(Case):
    def test_only_whole_laps(self):
        self.assertEqual(whole_lap(((5, 105, 205), (305,)), 0, 3), (0, 100, 200, 300))
        self.assertIsNone(whole_lap(((5, 105, 205),), 0, 3))  # not at its end
        self.assertIsNone(whole_lap(((5, 105), (305,)), 0, 3))
        self.assertIsNone(whole_lap(((5, race.NO_CHECKPOINT, 205), (305,)), 0, 3))

    def test_each_choice_its_lap(self):
        saved = self.laps(state(ME, BO))
        self.assertIsNone(saved.lap(SESSION))
        self.assertEqual(saved.lap(SAVED), (0, 100, 190, 300))
        self.assertEqual(saved.lap(EVENT), (0, 90, 180, 280))
        self.assertEqual(saved.lap(RECORD), (0, 90, 180, 280))

    def test_kept_to_the_next_event(self):
        self.laps(state(ME, BO))
        fresh = car('Me', (0,), local=True)
        saved = self.laps(state(fresh, clock=10))
        self.assertEqual(saved.lap(SAVED)[-1], 300)
        self.assertEqual(saved.lap(RECORD)[-1], 280)
        self.assertIsNone(saved.lap(EVENT))
        slower = car('Me', (0, 200, 300), (400,), local=True)
        saved.update(state(slower, clock=500))
        self.assertEqual(saved.lap(SAVED)[-1], 300)
        faster = car('Me', (0, 200, 300), (400, 500, 600), (690,), local=True)
        saved.update(state(faster, clock=800))
        self.assertEqual(saved.lap(SAVED)[-1], 290)

    def test_another_track_and_another_car_have_their_own(self):
        saved = self.laps(state(ME, BO))
        saved.update(state(car('Me', (0,), local=True, car='Kart')))
        self.assertIsNone(saved.lap(SAVED))
        saved.update(state(car('Me', (0,), local=True), gates=OTHER))
        self.assertIsNone(saved.lap(SAVED))

    def test_a_lap_watched_is_not_the_players_own(self):
        for how in ('replay', 'spectating'):
            with self.subTest(how=how):
                saved = SavedLaps()
                saved.update(state(ME, **{how: True}))
                self.assertIsNone(saved.lap(SAVED))
                self.assertEqual(saved.lap(RECORD)[-1], 300)

    def test_a_lap_whose_end_comes_later(self):
        late = replace(car('Me', (0, 100, 200), (), local=True), checkpoints=((0, 100, 200),))
        one = replace(state(ME), players=(late,))
        saved = self.laps(one)
        self.assertIsNone(saved.lap(SAVED))
        saved.update(state(car('Me', (0, 100, 200), (330,), local=True)))
        self.assertEqual(saved.lap(SAVED)[-1], 330)

    def test_a_forgotten_one_does_not_come_back(self):
        saved = self.laps(state(ME, BO, clock=700))
        self.assertTrue(saved.forget(SAVED))
        self.assertFalse(saved.forget(SAVED))
        saved.update(state(ME, BO, clock=710))
        self.assertIsNone(saved.lap(SAVED))
        self.assertIsNone(self.laps(state(car('Me', (0,), local=True))).lap(SAVED))
        later = car('Me', *ME.checkpoints[:2], (630, 730, 830), (1030, 1130, 1230), (1530,), local=True)
        saved.update(state(later, clock=1600))
        self.assertEqual(saved.lap(SAVED)[-1], 500)  # the first begun since

    def test_not_in_an_arena(self):
        saved = self.laps(state(ME, on_a_track=False))
        self.assertIsNone(saved.lap(RECORD))

    def test_no_name_in_the_file_and_a_broken_one_is_none(self):
        self.laps(state(ME, BO))
        (path,) = (self.folder / savedlaps.FOLDER).iterdir()
        self.assertNotIn('Bo', path.read_text())
        for text in ('x', '[]', '{"cars": {"GT3": {"own": [0, 5]}}}', '{"cars": {"GT3": 1}}'):
            path.write_text(text)
            self.assertIsNone(self.laps(state(car('Me', (0,), local=True))).lap(SAVED), text)
        path.write_text(json.dumps({'cars': {'GT3': {'own': [0, 5, 3, 9]}}}))
        self.assertIsNone(self.laps(state(car('Me', (0,), local=True))).lap(SAVED))


class DeltaTests(unittest.TestCase):
    LAPS = ((0, 100_000, 200_000), (300_000, 400_000, 500_000), (600_000, 700_000))

    def state(self, laps=LAPS, clock=750_000):
        me = car('Me', *laps, local=True)
        return state(me, clock=clock, position=(0.0, 150.0))

    def test_the_same_against_the_same_lap(self):
        now = self.state()
        self.assertIsNotNone(now.delta_to_best)
        self.assertEqual(now.delta_to((0, 100_000, 200_000, 300_000)), now.delta_to_best)

    def test_against_another_lap_from_the_first_on(self):
        now = self.state(((0, 100_000),), clock=150_000)
        self.assertIsNone(now.delta_to_best)
        self.assertEqual(now.delta_to((0, 90_000, 170_000, 280_000)), 20_000)  # there at 13.0 s, now 15.0
        self.assertIsNone(now.delta_to(()))

    def test_the_sections_say_what_it_is_against(self):
        snapshot = race.Snapshot(race.RACING, self.state(), True, 0.0, moved_at=0.0)
        shown = race.race_sections(
            snapshot, 0.0, delta_bar=race.DeltaBar(), delta_lap=((0, 90_000, 170_000, 280_000), 'PB')
        )
        self.assertEqual(shown['delta'][0].text + shown['delta'][0].tail, '+2.00 vs PB')
        self.assertEqual(shown['deltaview'].text, '+2.00')
        usual = race.race_sections(snapshot, 0.0, delta_bar=race.DeltaBar())
        self.assertEqual(usual['delta'][0].tail, ' vs best')

    def test_the_bar_starts_afresh_against_another_lap(self):
        bar, now = race.DeltaBar(), self.state()
        self.assertEqual(bar.update(now).text, '0.00')
        self.assertEqual(bar.update(now, (0, 90_000, 170_000, 280_000)).text, '+2.00')


class SettingTests(Case):
    def test_kept_and_this_events_best_at_first(self):
        path = self.folder / 'settings.json'
        self.assertEqual(settings.Settings().delta_against, SESSION)
        settings.save_settings(path, settings.Settings(delta_against=RECORD))
        self.assertEqual(settings.load_settings(path).delta_against, RECORD)
        path.write_text(json.dumps({'delta_against': 'x'}))
        self.assertEqual(settings.load_settings(path).delta_against, SESSION)

    def test_uninstalling_keeps_them_with_the_settings(self):
        self.assertEqual(install.part_of(savedlaps.FOLDER), install.REMOVE_SETTINGS)


if __name__ == '__main__':
    unittest.main()
