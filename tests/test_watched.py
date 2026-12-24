"""The watched driver's banner (turbohud.core.watched), the Race Director mode's second part (asked for
by the user on 2026-11-16)."""

import json
import unittest
from pathlib import Path

from turbohud.core import watched
from turbohud.core.watched import WatchedDriver


def run(driver, name_at, until, start=0.0, step=0.5):
    """Feed one read every `step` seconds from `start` to `until`; `name_at(clock)` gives the driver
    followed. [(clock, Watched or None)]."""
    seen = []
    clock = start
    while clock <= until + 1e-9:
        seen.append((clock, driver.update(name_at(clock), clock)))
        clock += step
    return seen


def shown(seen):
    """{clock: name} where the banner shows."""
    return {clock: banner.name for clock, banner in seen if banner is not None}


class SteadyWatchedTest(unittest.TestCase):
    """The user, 2026-12-24: as the camera went to another car, the ones between flashed through the sections."""

    def on(self, steady, names, step=0.05):
        """[(name shown, whether it went over)] for each of `names`, `step` seconds apart."""
        changes = [(steady.update(name, index * step), steady.name) for index, name in enumerate(names)]
        return [(name, went) for went, name in changes]

    def test_cars_passed_on_the_way_are_not_shown(self):
        steady = watched.SteadyWatched()
        seen = self.on(steady, ['Ann', 'Ann', 'Bob', 'Cid', 'Cid', 'Dan'] + ['Dan'] * 6)
        self.assertEqual({name for name, _went in seen}, {'Ann', 'Dan'})
        self.assertEqual([went for _name, went in seen].count(True), 1)
        self.assertFalse(steady.turning('Dan'))
        self.assertTrue(steady.turning('Bob'))

    def test_the_first_at_once_and_back_again_is_no_change(self):
        steady = watched.SteadyWatched()
        self.assertEqual(self.on(steady, ['Ann', 'Bob', 'Ann', 'Ann']), [('Ann', False)] * 4)

    def test_it_never_stays_long_behind_a_camera_turned_on_and_on(self):
        steady = watched.SteadyWatched()
        seen = self.on(
            steady, [('Bob', 'Cid', 'Dan')[index % 3] if index else 'Ann' for index in range(30)], 0.1
        )
        self.assertGreaterEqual([went for _name, went in seen].count(True), 2)

    def test_the_sections_stay_as_they_were(self):
        now = {'teams': 'new', 'arenawatched': 'new', 'pitchmap': 'new'}
        kept = watched.kept_while_turning(now, {'teams': 'old'}, ('teams', 'arenawatched'))
        self.assertEqual(kept, {'teams': 'old', 'pitchmap': 'new'})


class WatchedDriverTest(unittest.TestCase):
    def test_the_first_driver_is_named_after_the_hold(self):
        seen = run(WatchedDriver(), lambda clock: 'Alpha', 3.0)
        self.assertNotIn(0.5, shown(seen))
        self.assertEqual(shown(seen)[1.0], 'Alpha')
        self.assertEqual(dict(seen)[1.0].opacity, 0.0)  # fading in from there

    def test_it_fades_in_and_out_over_six_seconds(self):
        seen = dict(run(WatchedDriver(), lambda clock: 'Alpha', 9.0))
        self.assertEqual(seen[1.5].opacity, 0.5)
        self.assertEqual(seen[4.0].opacity, 1.0)
        self.assertEqual(seen[6.5].opacity, 0.5)
        self.assertIsNone(seen[7.5])

    def test_the_same_driver_not_again_while_followed(self):
        seen = run(WatchedDriver(), lambda clock: 'Alpha', 60.0)
        self.assertEqual(max(shown(seen)), 7.0)

    def test_a_turn_to_another_driver_names_it(self):
        seen = run(WatchedDriver(), lambda clock: 'Alpha' if clock < 20 else 'Bravo', 30.0)
        self.assertEqual(shown(seen)[21.0], 'Bravo')
        self.assertNotIn(20.5, shown(seen))

    def test_flicking_through_names_only_the_one_stopped_at(self):
        names = ['Bravo', 'Charlie', 'Delta']

        def name_at(clock):
            if clock < 20:
                return 'Alpha'
            if clock < 21.5:
                return names[int((clock - 20) * 2) % 3]  # a new one each read
            return 'Echo'

        seen = run(WatchedDriver(), name_at, 30.0)
        self.assertEqual({name for name in shown(seen).values()}, {'Alpha', 'Echo'})

    def test_a_driver_turned_to_while_one_shows_takes_its_place_at_once(self):
        seen = dict(run(WatchedDriver(), lambda clock: 'Alpha' if clock < 3 else 'Bravo', 12.0))
        self.assertEqual(seen[3.5].name, 'Alpha')
        self.assertEqual((seen[4.0].name, seen[4.0].opacity), ('Bravo', 1.0))  # no fade in again
        self.assertIsNone(seen[10.0])

    def test_back_to_the_first_driver_names_it_again(self):
        def name_at(clock):
            return 'Bravo' if 20 <= clock < 30 else 'Alpha'

        seen = run(WatchedDriver(), name_at, 40.0)
        self.assertEqual(shown(seen)[31.0], 'Alpha')

    def test_no_driver_known_shows_nothing_and_keeps_the_last(self):
        seen = run(WatchedDriver(), lambda clock: None if 20 <= clock < 25 else 'Alpha', 40.0)
        self.assertEqual(max(shown(seen)), 7.0)

    def test_a_clock_going_back_names_the_driver_again(self):
        driver = WatchedDriver()
        run(driver, lambda clock: 'Alpha', 30.0)
        seen = run(driver, lambda clock: 'Alpha', 5.0, start=2.0)
        self.assertEqual(shown(seen)[3.0], 'Alpha')

    def test_a_paused_clock_holds_it(self):
        driver = WatchedDriver()
        run(driver, lambda clock: 'Alpha', 3.0)
        for _ in range(100):
            banner = driver.update('Alpha', 3.0)
        self.assertEqual((banner.name, banner.opacity), ('Alpha', 1.0))

    def test_the_numbers(self):
        self.assertEqual(watched.WATCH_HOLD, 1.0)
        self.assertEqual(watched.WATCHING, 'Watching')


class AtOnceTest(unittest.TestCase):
    """Show the watched driver at once (asked for by a player on 2026-12-06: "instantaneous, like TSU's
    replay")."""

    def test_named_at_the_first_read_at_full_strength(self):
        seen = dict(run(WatchedDriver(at_once=True), lambda clock: 'Alpha', 9.0, step=0.1))
        self.assertEqual(seen[0.0].name, 'Alpha')
        self.assertEqual(seen[0.0].opacity, 1.0)  # no fade in

    def test_it_still_fades_out_and_ends(self):
        seen = dict(run(WatchedDriver(at_once=True), lambda clock: 'Alpha', 9.0))
        self.assertEqual(seen[4.0].opacity, 1.0)
        self.assertEqual(seen[4.5].opacity, 0.5)  # fading out over the last second
        self.assertIsNone(seen[5.5])

    def test_each_driver_flicked_to_is_named_at_once(self):
        names = {0.0: 'Alpha', 0.5: 'Bravo', 1.0: 'Charlie', 1.5: 'Charlie'}
        seen = run(WatchedDriver(at_once=True), lambda clock: names[clock], 1.5)
        self.assertEqual(shown(seen), {0.0: 'Alpha', 0.5: 'Bravo', 1.0: 'Charlie', 1.5: 'Charlie'})
        self.assertTrue(all(banner.opacity == 1.0 for _clock, banner in seen))

    def test_turned_on_while_running_names_the_next_driver_at_once(self):
        driver = WatchedDriver()
        self.assertIsNone(driver.update('Alpha', 0.0))  # held a second, as before
        driver.at_once = True
        self.assertEqual(driver.update('Bravo', 0.1).name, 'Bravo')

    def test_kept_shown_while_the_camera_follows_the_driver(self):
        # Asked for by the user on 2026-12-06: with the Standings off, as when streaming, the name must stay.
        seen = dict(run(WatchedDriver(stays=True), lambda clock: 'Alpha', 60.0))
        self.assertIsNone(seen[0.5])  # still held a second first
        self.assertEqual(seen[1.5].opacity, 0.5)  # fading in as before
        self.assertEqual({seen[c].opacity for c in (2.0, 7.5, 30.0, 60.0)}, {1.0})  # then up for good

    def test_kept_shown_fades_out_once_the_camera_turns_away(self):
        def name_at(clock):
            return 'Alpha' if clock < 20 else None if clock < 30 else 'Bravo'

        seen = dict(run(WatchedDriver(stays=True), name_at, 40.0))
        self.assertEqual(seen[19.5].name, 'Alpha')
        self.assertEqual(seen[20.0].opacity, 1.0)  # fading out from here
        self.assertEqual(seen[20.5].opacity, 0.5)
        self.assertIsNone(seen[21.0])
        self.assertIsNone(seen[29.5])  # no driver followed: nothing
        self.assertEqual(seen[31.0].name, 'Bravo')  # the next named after the hold
        self.assertEqual(seen[40.0].opacity, 1.0)

    def test_kept_shown_with_at_once_switches_at_once(self):
        driver = WatchedDriver(stays=True, at_once=True)
        seen = dict(run(driver, lambda clock: 'Alpha' if clock < 10 else 'Bravo', 20.0))
        self.assertEqual((seen[0.0].name, seen[0.0].opacity), ('Alpha', 1.0))
        self.assertEqual((seen[10.0].name, seen[10.0].opacity), ('Bravo', 1.0))
        self.assertEqual(seen[20.0].name, 'Bravo')

    def test_kept_shown_comes_back_on_the_same_driver(self):
        driver = WatchedDriver(stays=True)
        seen = dict(run(driver, lambda clock: 'Alpha' if clock < 10 or clock >= 10.5 else 'Bravo', 15.0))
        self.assertEqual(seen[10.0].opacity, 1.0)  # Bravo for half a second: not held, Alpha fades
        self.assertEqual(seen[10.5].opacity, 0.5)  # back on Alpha: up again from there
        self.assertEqual(seen[11.0].opacity, 1.0)
        self.assertEqual(seen[15.0].name, 'Alpha')
        later = dict(run(driver, lambda clock: 'Alpha', 30.0, start=25.0))
        self.assertEqual(later[30.0].opacity, 1.0)

    def test_kept_shown_by_default_and_saved(self):
        import tempfile

        from turbohud.core import settings as s

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertTrue(s.load_settings(path).watched_stays)
            s.save_settings(path, s.Settings(watched_stays=False))
            self.assertFalse(s.load_settings(path).watched_stays)

    def test_off_by_default_and_kept_in_the_settings(self):
        import tempfile

        from turbohud.core import settings as s

        self.assertFalse(WatchedDriver().at_once)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertFalse(s.load_settings(path).watched_at_once)
            s.save_settings(path, s.Settings(watched_at_once=True))
            self.assertTrue(s.load_settings(path).watched_at_once)
            path.write_text(json.dumps({'watched_at_once': 1}))
            self.assertFalse(s.load_settings(path).watched_at_once)


class RaceWatchedTest(unittest.TestCase):
    """The banner through the race sections: only while watching (a replay, or spectating), with
    the driver's place."""

    def players(self, followed=1):
        from turbohud.core import race

        ahead = race.PlayerState('Speedy Driver', 0, 1, ((0, 10_000, 20_000),), local=followed == 0)
        behind = race.PlayerState('A' * 30, 0, 1, ((0, 11_000, 21_000),), local=followed == 1)
        return ahead, behind

    def watch(self, local=1, **state):
        from turbohud.core import race

        driver = WatchedDriver()
        units = race.UNITS_PER_SECOND
        found = {}
        for tenth in range(25, 60, 5):  # 2.5 s to 5.5 s of race clock
            lap = race.LapState(tenth * units // 10, 0, 0, 5, [0], players=self.players(local), **state)
            snapshot = race.Snapshot(race.RACING, lap, True, 0.0, moved_at=0.0)
            found = race.race_sections(snapshot, 0.0, watched=driver)
        return found

    def test_in_a_replay_it_names_the_followed_driver_and_place(self):
        from turbohud.core.hud import BANNER_TEXT, OVERTAKE_COLOUR

        found = self.watch(replay=True)
        title, name = found['watched']
        self.assertEqual((title.text, title.color), ('Watching', OVERTAKE_COLOUR))
        self.assertEqual((name.text, name.color), (f'P2  {"A" * 17}…', BANNER_TEXT))  # cut as in the lists
        self.assertTrue(title.centred and name.centred)
        self.assertEqual(found['watchedbanner'].name, 'A' * 30)

    def test_the_leader_is_p1(self):
        self.assertEqual(self.watch(0, replay=True)['watched'][1].text, 'P1  Speedy Driver')

    def test_no_place_in_an_arena_event(self):
        self.assertEqual(self.watch(0, replay=True, on_a_track=False)['watched'][1].text, 'Speedy Driver')

    def test_in_an_arena_event_only_the_name_in_its_own_section(self):
        # Asked for by the user on 2026-12-24, as the Arena standings: the two are set up apart.
        found = self.watch(0, replay=True, on_a_track=False, arena=True)
        self.assertEqual([row.text for row in found['arenawatched']], ['Speedy Driver'])
        self.assertEqual(found['arenawatchedbanner'].name, 'Speedy Driver')
        self.assertNotIn('watched', found)
        self.assertNotIn('arenawatched', self.watch(0, replay=True))

    def test_the_arena_one_is_a_banner_on_its_page_and_only_a_name_in_every_style(self):
        from turbohud.core import hud, styles

        section = next(s for s in hud.RACE_SECTIONS if s.name == 'arenawatched')
        self.assertTrue(section.banner)
        self.assertIn('arenawatched', dict(hud.PANEL_CATEGORIES)['Every arena event'])
        rows = [hud.Row('Speedy Driver', 'title', hud.BANNER_TEXT, centred=True)]
        for style in styles.STYLE_NAMES:
            with self.subTest(style=style):
                laid = styles.laid_out_rows(rows, styles.LAYOUTS.get((style, 'arenawatched'), ''))
                self.assertEqual([(row.text, row.band_label) for row in laid], [('Speedy Driver', '')])

    def test_the_arena_one_starts_as_a_copy_with_options_of_its_own(self):
        from turbohud.core import settings as s

        place = s.SectionPlace(10, 20, 300, 80, True, 'A')
        places = s.with_arena_standings({'watched': place})
        self.assertEqual((places['arenawatched'].x, places['arenawatched'].group), (10, ''))
        moved = {'watched': place, 'arenawatched': s.SectionPlace(1, 2, 3, 4)}
        self.assertEqual(s.with_arena_standings(moved)['arenawatched'], moved['arenawatched'])

    def test_never_while_driving(self):
        self.assertNotIn('watched', self.watch())

    def test_spectating_it_names_the_driver_the_camera_follows(self):
        found = self.watch(None, spectating=True, followed='Speedy Driver')
        self.assertEqual(found['watched'][1].text, 'P1  Speedy Driver')

    def test_spectating_without_the_cameras_driver_it_names_nobody(self):
        self.assertNotIn('watched', self.watch(None, spectating=True))

    def test_none_without_a_follower(self):
        from turbohud.core import race

        state = race.LapState(50_000, 0, 0, 5, [0], players=self.players(), replay=True)
        self.assertEqual(race.watched_banner(state, None, 50_000, None, 'Speedy Driver'), {})


class WatchedSectionTest(unittest.TestCase):
    """The Watched driver section: under Race in the panel, a banner without a flag, first placed in
    the middle below the radar."""

    def section(self):
        from turbohud.core.hud import RACE_SECTIONS

        return next(s for s in RACE_SECTIONS if s.name == 'watched')

    def test_it_is_under_while_watching_in_the_panel(self):
        from turbohud.core.hud import PANEL_CATEGORIES

        self.assertIn('watched', dict(PANEL_CATEGORIES)['While watching'])

    def test_a_banner_without_a_flag(self):
        section = self.section()
        self.assertTrue(section.banner)
        self.assertEqual(section.end, 0.0)
        self.assertEqual(len(section.samples[0]), 2)

    def test_it_starts_in_the_middle_below_the_radar(self):
        from turbohud.core import hud

        screen = (0, 0, 1920, 1080)
        radar = next(s for s in hud.RACE_SECTIONS if s.name == 'radar')
        below = hud.drawing_place(radar, radar.bar, screen)
        x, y, width, _height = hud.drawing_place(self.section(), (480, 60), screen)
        self.assertEqual(x + width // 2, 960)
        self.assertGreaterEqual(y, below[1] + below[3])

    def test_on_the_screen_in_every_shipped_layout(self):
        # Where it goes is the user's: their designs (2026-11-20) put it off-centre, hidden in some.
        folder = Path(__file__).resolve().parent.parent / 'assets' / 'presets'
        for path in sorted(folder.glob('*.json')):
            with self.subTest(path.name):
                layout = json.loads(path.read_text(encoding='utf-8'))
                mine, (width, height) = layout['sections']['watched'], layout['screen']
                self.assertTrue(0 <= mine['x'] and mine['x'] + mine['width'] <= width)
                self.assertTrue(0 <= mine['y'] and mine['y'] + mine['height'] <= height)


if __name__ == '__main__':
    unittest.main()
