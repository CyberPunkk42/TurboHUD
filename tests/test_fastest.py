"""The fastest lap banner (turbohud.core.fastest, asked for by the user on 2026-12-06)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.fastest import FastestLaps


class FastestLapsTest(unittest.TestCase):
    def test_the_first_laps_and_a_lap_set_before_it_looked_are_no_news(self):
        laps = FastestLaps()
        self.assertIsNone(laps.update([('Alpha', []), ('Bravo', [])], 1.0))  # the start: no laps yet
        self.assertIsNone(laps.update([('Alpha', [900000]), ('Bravo', [])], 90.0))  # the first lap
        self.assertIsNone(laps.update([('Alpha', [900000]), ('Bravo', [910000])], 91.0))  # slower
        late = FastestLaps()  # TurboHUD started mid-race
        self.assertIsNone(late.update([('Alpha', [850000])], 400.0))

    def test_a_lap_beating_the_fastest_shows_its_driver_and_time(self):
        laps = FastestLaps()
        laps.update([('Alpha', [900000]), ('Bravo', [])], 90.0)
        shown = laps.update([('Alpha', [900000]), ('Bravo', [905000, 880000])], 180.0)
        self.assertEqual((shown.name, shown.time, shown.winner), ('Bravo', 880000, False))
        self.assertEqual(shown.opacity, 0.0)  # fading in from its first read
        self.assertEqual(laps.update([('Alpha', [900000]), ('Bravo', [905000, 880000])], 183.0).opacity, 1.0)

    def test_it_shows_six_seconds_and_a_replay_rewound_starts_afresh(self):
        laps = FastestLaps()
        laps.update([('Alpha', [900000])], 90.0)
        both = [('Alpha', [900000, 870000])]
        self.assertIsNotNone(laps.update(both, 180.0))
        self.assertIsNotNone(laps.update(both, 185.5))
        self.assertIsNone(laps.update(both, 186.5))  # over
        self.assertIsNone(laps.update(both, 187.0))  # and not again for the same lap
        self.assertIsNone(laps.update(both, 20.0))  # rewound: the fastest there is known, no news

    def test_reset_forgets_the_race(self):
        laps = FastestLaps()
        laps.update([('Alpha', [900000])], 90.0)
        laps.reset()
        self.assertIsNone(laps.update([('Alpha', [900000, 870000])], 180.0))  # known from this look on


class RaceBannerTest(unittest.TestCase):
    """The banner through race.fastest_banner, as the race sections get it."""

    def state(self, players, clock, **kwargs):
        from turbohud.core import race

        return race.LapState(clock, 0, 1, 5, [0, 0], players=tuple(players), **kwargs)

    def player(self, name, *starts):
        from turbohud.core import race

        return race.PlayerState(name, 0, len(starts) - 1, tuple((start,) for start in starts))

    def test_the_row_and_the_banner(self):
        from turbohud.core import race

        laps = FastestLaps()
        units = race.UNITS_PER_SECOND
        first = [self.player('Speedy Driver', 0, 900000), self.player('Other Driver', 0)]
        self.assertEqual(race.fastest_banner(self.state(first, 90 * units), 90 * units, laps), {})
        then = [self.player('Speedy Driver', 0, 900000), self.player('Other Driver', 0, 880000)]
        shown = race.fastest_banner(self.state(then, 92 * units), 92 * units, laps)
        self.assertEqual(shown['fastestbanner'].name, 'Other Driver')
        (row,) = shown['fastest']
        self.assertEqual((row.text, row.tail.strip()), ('Fastest Lap  -  Other Driver', '1:28.000'))
        self.assertEqual(row.tail_color, race.SESSION_BEST_COLOR)

    def test_none_without_its_follower(self):
        from turbohud.core import race

        players = [self.player('Speedy Driver', 0, 900000)]
        self.assertEqual(race.fastest_banner(self.state(players, 10), 10, None), {})


class SectionTest(unittest.TestCase):
    def section(self):
        from turbohud.core.hud import RACE_SECTIONS

        return next(s for s in RACE_SECTIONS if s.name == 'fastest')

    def test_a_banner_under_race_placed_below_the_battle_warning(self):
        from turbohud.core import hud

        self.assertTrue(self.section().banner)
        self.assertIn('fastest', dict(hud.PANEL_CATEGORIES)['Race'])
        screen = (0, 0, 1920, 1080)
        x, y, width, _height = hud.drawing_place(self.section(), (600, 40), screen)
        self.assertEqual(x + width // 2, 960)
        battle = next(s for s in hud.RACE_SECTIONS if s.name == 'battle')
        self.assertGreater(y, hud.drawing_place(battle, (600, 40), screen)[1])

    def test_broadcast_puts_the_title_in_capitals_in_its_block(self):
        from turbohud.core import race, styles

        self.assertEqual(styles.layout_of('broadcast', 'fastest'), styles.BROADCAST_FASTEST)
        self.assertEqual(
            styles.layout_of('cockpit', 'fastest'), styles.COCKPIT_BANNER
        )  # its title on a box too
        (row,) = styles.laid_out_rows(race.fastest_rows('Some Driver', 810580), styles.BROADCAST_FASTEST)
        self.assertEqual(row.text, 'FASTEST LAP    Some Driver')
        self.assertFalse(row.centred)
        self.assertEqual(row.tail.strip(), '1:21.058')
        self.assertEqual(styles.title_of(row), 'FASTEST LAP')

    def test_the_preview_has_it(self):
        from turbohud.core.preview import preview_sections

        (row,) = preview_sections()['fastest']
        self.assertTrue(row.text.startswith('Fastest Lap  -  '))


class DrawingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def image(self, style):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core import race
        from turbohud.core.hud import RACE_SECTIONS, text_box
        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        class Native:
            def raise_window(self, window):
                return 'test'

        window = SectionWindow(Native(), Theme(), next(s for s in RACE_SECTIONS if s.name == 'fastest'))
        self.addCleanup(window.close)
        window.own_style, window.hud_style = style, 'classic'
        window.font = 20
        window.setGeometry(*text_box(window.laid, (0, 0, 0, 0), 20, window.measure, window.ink))
        window.set_locked(True)
        window.show_content(race.fastest_rows('A Driver', 810580))
        image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        window.draw(painter)
        painter.end()
        return image

    def test_broadcast_paints_a_purple_block_at_the_left_of_a_slab_filling_its_box(self):
        image = self.image('broadcast')
        middle = image.height() // 2
        self.assertEqual(image.pixelColor(3, middle).getRgb()[:3], (199, 125, 255))  # the purple block
        self.assertGreater(image.pixelColor(image.width() - 3, middle).alpha(), 0)  # the slab to the end

    def test_a_broadcast_banner_box_is_its_graphic_around_the_same_middle(self):
        from turbohud.core import styles
        from turbohud.core.hud import RACE_SECTIONS, text_box

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(text, size):
            return size * 0.75, size * 0.2

        for name, layout in (('fastest', styles.BROADCAST_FASTEST), ('leader', styles.BROADCAST_LEADER)):
            section = styles.laid_out(next(s for s in RACE_SECTIONS if s.name == name), layout)
            fitted = text_box(section, (0, 0, 0, 0), 20, measure, ink)
            wide = text_box(section, (100, 50, 2000, 300), 20, measure, ink, True, True)  # a Classic box
            self.assertEqual(wide[2:], fitted[2:], name)  # no wider nor taller than the graphic
            self.assertAlmostEqual(wide[0] + wide[2] / 2, 100 + 1000, delta=1)  # the same middle
            self.assertAlmostEqual(wide[1] + wide[3] / 2, 50 + 150, delta=1)
        classic = next(s for s in RACE_SECTIONS if s.name == 'leader')
        self.assertEqual(
            text_box(classic, (100, 50, 2000, 300), 20, measure, ink, True, True)[:3], (100, 50, 2000)
        )

    def test_classic_keeps_its_banner(self):
        image = self.image('classic')
        self.assertNotEqual(image.pixelColor(2, image.height() // 2).getRgb()[:3], (199, 125, 255))


if __name__ == '__main__':
    unittest.main()
