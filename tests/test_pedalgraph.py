"""The pedal graph (backlog 21): what it keeps of the pedals (turbohud.core.pedalgraph) and the section it is drawn in."""

import unittest

from turbohud import app
from turbohud.core import hud
from turbohud.core.pedalgraph import PEDALS_SAMPLE, SPAN, PedalTrace
from turbohud.core.settings import SectionPlace


class PedalTraceTests(unittest.TestCase):
    def setUp(self):
        self.trace = PedalTrace()

    def test_it_keeps_the_last_seconds_the_newest_at_nought(self):
        for tenth in range(301):
            view = self.trace.view(5 + tenth / 10, 'me', (tenth % 2, 0.5))
        self.assertEqual(view.samples[-1], (0, 0, 0.5))
        self.assertAlmostEqual(view.samples[0][0], SPAN, delta=0.11)
        self.assertLessEqual(len(view.samples), 101)

    def test_a_paused_replay_stands_still(self):
        self.trace.view(5.0, 'me', (1.0, 0.0))
        view = self.trace.view(5.1, 'me', (0.5, 0.0))
        self.assertEqual(self.trace.view(5.1, 'me', (0.5, 0.0)), view)  # nothing to draw again

    def test_another_driver_a_replay_wound_back_or_a_gap_starts_afresh(self):
        for name, seconds, who in (('driver', 5.2, 'a car'), ('back', 2.0, 'me'), ('gap', 30.0, 'me')):
            with self.subTest(name):
                trace = PedalTrace()
                trace.view(5.0, 'me', (1.0, 0.0))
                trace.view(5.1, 'me', (1.0, 0.0))
                self.assertEqual(trace.view(seconds, who, (0.0, 1.0)).samples, ((0, 0.0, 1.0),))

    def test_nothing_without_the_pedals(self):
        self.trace.view(5.0, 'me', (1.0, 0.0))
        self.assertIsNone(self.trace.view(5.1, 'me', (None, None)))
        self.assertEqual(len(self.trace.view(5.2, 'me', (1.0, 0.0)).samples), 1)


class PedalGraphSectionTests(unittest.TestCase):
    section = next(one for one in hud.RACE_SECTIONS if one.name == 'pedalgraph')

    def test_it_starts_off_with_a_place_of_its_own_on_the_screen(self):
        self.assertIn('pedalgraph', hud.OFF_AT_FIRST)
        here = SectionPlace(1, 2, 3, 4)
        self.assertNotIn('pedalgraph', app.in_fuels_place({'fuel': here}))  # not squeezed into Fuel's box
        for screen in ((0, 0, 1920, 1080), (100, 50, 1280, 720)):
            x, y, width, height = hud.drawing_place(self.section, self.section.bar, screen)
            self.assertGreaterEqual(x, screen[0])
            self.assertLessEqual(x + width, screen[0] + screen[2])
            self.assertLessEqual(y + height, screen[1] + screen[3])

    def test_a_layout_made_without_it_has_it_off(self):
        from turbohud.core.settings import Settings

        sections = {one.name: one for one in hud.RACE_SECTIONS}
        laid = app.with_layout(
            Settings(), {'fuel': SectionPlace(1, 2, 3, 4, font=16)}, (0, 0, 1920, 1080), sections
        )
        self.assertFalse(laid.sections['pedalgraph'].visible)
        self.assertTrue(laid.sections['trackmap'].visible)

    def test_its_panel_is_on_at_first(self):
        self.assertTrue(hud.has_tint(self.section) and hud.default_tint(self.section))

    def test_the_sample_shows_both_pedals(self):
        self.assertTrue(all(0 <= at <= SPAN for at, _throttle, _brake in PEDALS_SAMPLE.samples))
        self.assertGreater(max(brake for _at, _throttle, brake in PEDALS_SAMPLE.samples), 0.5)


if __name__ == '__main__':
    unittest.main()
