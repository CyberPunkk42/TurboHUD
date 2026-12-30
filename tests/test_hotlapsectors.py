"""The Standings' Sectors column while hotlapping (turbohud.core.hotlapsectors)."""

import random
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import race
from turbohud.core.hotlapsectors import HotlapSectors
from turbohud.core.hud import RACE_SECTIONS, hud_lines, lines_width, sectors_width
from turbohud.core.race import lap_times_rows, standings_facts, standings_section
from turbohud.core.settings import Settings, standings_columns

PURPLE, GREEN, YELLOW = race.SESSION_BEST_COLOR, race.PERSONAL_BEST_COLOR, race.SECTOR_SLOW_COLOR
COLUMNS = ('flag', 'sectors', 'best', 'current')
GATES = (((0, 0), (1, 0)),) * 3


def car(name, *laps, local=False):
    """A driver whose `laps` are the race clocks of their checkpoints, the last one being driven."""
    return race.PlayerState(
        name=name, flag=0, laps_completed=len(laps) - 1, finished=False, checkpoints=laps, local=local
    )


def state(*players, clock=1_000_000, **more):
    more = {'hotlapping': True, 'gates': GATES, **more}
    return race.LapState(clock, 0, 0, 0, [], players=players, **more)


class ColourTests(unittest.TestCase):
    def setUp(self):
        self.sectors = HotlapSectors()

    def test_purple_green_yellow_and_still_to_come(self):
        ada = car('Ada', (0, 100, 200), (300, 390, 500))  # 100 100 100, now 90 110
        bo = car('Bo', (0, 120, 240), (360, 470))  # 120 120 120, now 110
        self.assertEqual(
            self.sectors.update(state(ada, bo)), {'Ada': (PURPLE, YELLOW, None), 'Bo': (GREEN, None, None)}
        )

    def test_the_lap_before_until_the_first_sector_is_done(self):
        ada = car('Ada', (0, 100, 200), (300, 390, 500), (600,))
        self.assertEqual(self.sectors.update(state(ada)), {'Ada': (PURPLE, YELLOW, YELLOW)})

    def test_purple_turns_green_once_someone_is_faster(self):
        ada, bo = car('Ada', (0, 100)), car('Bo', (0,))
        self.assertEqual(self.sectors.update(state(ada, bo))['Ada'][0], PURPLE)
        self.assertEqual(self.sectors.update(state(ada, car('Bo', (0, 90))))['Ada'][0], GREEN)

    def test_a_driver_without_a_sector_yet(self):
        self.assertEqual(self.sectors.update(state(car('Ada', (0,)))), {'Ada': (None, None, None)})

    def test_none_in_a_race_nor_without_checkpoints(self):
        ada = car('Ada', (0, 100, 200))
        self.sectors.update(state(ada))
        self.assertEqual(self.sectors.update(state(ada, hotlapping=False)), {})
        self.assertEqual(self.sectors.update(state(ada, gates=())), {})

    def test_another_session_starts_afresh(self):
        self.sectors.update(state(car('Ada', (0, 50, 100), (150, 200))))
        self.assertEqual(self.sectors.update(state(car('Ada', (7, 107))))['Ada'], (PURPLE, None, None))

    def test_the_same_as_my_laps_own_bars(self):
        """Followed read by read through made-up laps, the player's row is what race.lap_sectors says while a sector is done."""
        pick, compared = random.Random(1), 0
        for _event in range(20):
            sectors, passes = HotlapSectors(), {'Me': [[0]], 'Bo': [[5]], 'Cy': [[9]]}
            for _step in range(60):
                name = pick.choice(list(passes))
                laps = passes[name]
                at = laps[-1][-1] + pick.randint(90, 110)
                laps.append([at]) if len(laps[-1]) == 3 else laps[-1].append(at)
                players = tuple(
                    car(who, *(tuple(lap) for lap in laps), local=who == 'Me') for who, laps in passes.items()
                )
                mine = passes['Me']
                now = replace(
                    state(*players, clock=10**9),
                    laps_completed=len(mine) - 1,
                    checkpoints=tuple(tuple(lap) for lap in mine),
                )
                shown = sectors.update(now)['Me']
                if len(mine[-1]) > 1:
                    self.assertEqual(shown, race.lap_sectors(now).colours)
                    compared += 1
        self.assertGreater(compared, 300)


class ColumnTests(unittest.TestCase):
    def setUp(self):
        self.players = (car('Ada', (0, 100, 200), (300, 390)), car('Bo', (0, 120)))
        self.sectors = HotlapSectors()
        self.sectors.update(state(*self.players))

    def rows(self, columns=COLUMNS, sectors=None):
        return lap_times_rows(
            self.players, self.players, columns=columns, hotlap_sectors=sectors or self.sectors
        )

    def test_a_heading_and_a_bar_a_sector(self):
        rows = self.rows()
        self.assertIn('Sectors', [row.sectors for row in rows])
        self.assertIn((PURPLE, None, None), [row.sectors for row in rows])

    def test_nothing_unticked_or_in_a_race(self):
        self.assertFalse(any(row.sectors for row in self.rows(('flag', 'best', 'current'))))
        self.assertFalse(any(row.sectors for row in self.rows(sectors=HotlapSectors())))

    def test_room_only_while_hotlapping(self):
        self.assertIn('hotlap', standings_facts(self.players, self.players, hotlap_sectors=self.sectors))
        self.assertNotIn(
            'hotlap', standings_facts(self.players, self.players, hotlap_sectors=HotlapSectors())
        )

        def measure(text, size):
            return len(text) * size * 0.5

        def wide(used):
            section = next(section for section in RACE_SECTIONS if section.name == 'laptimes')
            rows = standings_section(section, COLUMNS, used=frozenset(used)).samples[0]
            return lines_width(hud_lines(rows), measure)

        self.assertGreater(wide({'sectors'}), wide(()))

    def test_the_width_does_not_hang_on_how_many_sectors(self):
        def measure(text, size):
            return len(text) * size * 0.1

        rows = [row for row in self.rows() if isinstance(row.sectors, tuple) and row.sectors]
        few = hud_lines(rows)
        many = hud_lines([replace(row, sectors=(PURPLE,) * 9) for row in rows])
        self.assertEqual(sectors_width(few, measure), sectors_width(many, measure))

    def test_off_at_first(self):
        self.assertNotIn('sectors', standings_columns(Settings()))


if __name__ == '__main__':
    unittest.main()
