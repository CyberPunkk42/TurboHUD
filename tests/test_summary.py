"""How the player's race went, in one line as they finish (turbohud.core.summary)."""

import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.preview import preview_state
from turbohud.core.race import player_lap_times, ranked
from turbohud.core.settings import Settings, load_settings, save_settings
from turbohud.core.summary import RaceSummary, summary_text

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


class TextTests(unittest.TestCase):
    def test_the_line(self):
        self.assertEqual(
            summary_text(4, 20, 6, 815690, [24.6, 24.2]),
            'Finished P4 of 20, 2 places won  ·  Best lap 1:21.569  ·  2 pit stops, 48.8 s',
        )
        self.assertEqual(summary_text(5, 8, 4, None, []), 'Finished P5 of 8, 1 place lost')
        self.assertEqual(summary_text(1, 2, 1, None, []), 'Finished P1 of 2, the place you started from')
        self.assertEqual(summary_text(3, 9, None, None, [20.0]), 'Finished P3 of 9  ·  1 pit stop, 20.0 s')
        self.assertEqual(
            summary_text(1, 1, 1, 600000, []), 'Finished  ·  Best lap 1:00.000'
        )  # alone on the track
        self.assertEqual(
            summary_text(5, 20, 7, None, [], (2, 'GT3')), 'Finished P5 of 20, P2 in GT3, 2 places won'
        )


class RaceTests(unittest.TestCase):
    """With the preview race: 20 cars, the player 6th on lap 10."""

    def setUp(self):
        self.state = preview_state(str(ASSETS))[0]
        self.me = next(p for p in self.state.players if p.local)

    def at(self, clock=None, grid=None, **mine):
        """The race with the player's fields `mine`; `grid`: on the grid, the player at that place."""
        me = replace(self.me, pit_seconds=None, pit_stopped=0.0)
        players = tuple(replace(me, **mine) if p.local else p for p in self.state.players)
        clock = self.state.clock if clock is None else clock
        return replace(self.state, players=players, clock=clock)

    def finish(self, summary, crossed=True, **more):
        clock = self.state.clock + 9999
        laps = self.me.checkpoints[: self.me.laps_completed + 1]
        mine = {
            'finished': True,
            'laps_completed': len(laps),
            'checkpoints': (*laps, (clock,) if crossed else ()),
        }
        if not crossed:
            mine['checkpoints'] = laps
        return summary.update(replace(self.at(clock=clock, **mine), **more))

    def test_said_once_as_the_player_finishes(self):
        summary = RaceSummary()
        self.assertEqual(summary.update(self.at()), '')
        self.assertEqual(self.finish(summary, crossed=False), '')  # the crossing is written a moment later
        said = self.finish(summary)
        self.assertTrue(said.startswith('Finished P'), said)
        self.assertIn(' of 20', said)
        self.assertNotIn('won', said)  # TurboHUD started after the grid: not known
        self.assertIn('Best lap', said)
        self.assertTrue(player_lap_times(self.me))
        self.assertEqual(self.finish(summary), '')

    def test_the_pit_stops_with_their_time(self):
        summary, clock = RaceSummary(), self.state.clock
        # In, standing, out (kept a while), in again, only driven through (no stop), and a second stop.
        for step, (seconds, stood) in enumerate(
            (
                (3.0, 0.0),
                (20.0, 5.0),
                (24.5, 8.0),
                (None, 0.0),
                (9.0, 0.0),
                (None, 0.0),
                (5.0, 1.0),
                (30.0, 6.0),
                (2.0, 0.0),
            )
        ):
            summary.update(self.at(clock + step, pit_seconds=seconds, pit_stopped=stood))
        self.assertIn('2 pit stops, 54.5 s', self.finish(summary))

    def test_places_from_the_grid(self):
        class OnGrid(type(self.state)):
            before_lights_out = True

        def place(players):
            return next(at for at, p in enumerate(ranked(players, False, self.state.gates), 1) if p.local)

        summary = RaceSummary()
        fields = {name: getattr(self.state, name) for name in self.state.__dataclass_fields__}
        # On the grid three of those ahead stand behind.
        order = list(ranked(self.state.players, False, self.state.gates))
        ahead = order[: order.index(self.me)][-3:]
        players = tuple(
            replace(p, checkpoints=(), laps_completed=0) if p in ahead else p for p in self.state.players
        )
        grid = place(players)
        summary.update(OnGrid(**{**fields, 'players': players}))
        summary.update(self.at())
        said = self.finish(summary)
        end = int(said.split(' of ')[0].removeprefix('Finished P'))
        self.assertNotEqual(end, grid)
        words = f'{abs(grid - end)} {"place" if abs(grid - end) == 1 else "places"} {"won" if grid > end else "lost"}'
        self.assertIn(words, said)
        summary.update(self.at(clock=5))  # the next race: the grid is forgotten
        self.assertNotIn('places', self.finish(summary))

    def test_only_a_race_the_player_drives(self):
        for no in (
            {'spectating': True},
            {'replay': True},
            {'hotlapping': True},
            {'arena': 'sumo'},
            {'on_a_track': False},
        ):
            summary = RaceSummary()
            summary.update(replace(self.at(), **no))
            self.assertEqual(self.finish(summary, **no), '', no)
        self.assertEqual(self.finish(RaceSummary()), '')  # started after the finish
        self.assertEqual(RaceSummary().update(None), '')

    def test_the_option_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertTrue(Settings().race_summary and Settings().click_to_watch)
            save_settings(path, Settings(race_summary=False, click_to_watch=False))
            kept = load_settings(path)
            self.assertFalse(kept.race_summary or kept.click_to_watch)


if __name__ == '__main__':
    unittest.main()
