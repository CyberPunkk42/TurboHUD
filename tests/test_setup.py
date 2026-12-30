"""The first start's setup and tutorial (asked for by the user on 2026-12-28): what each amount shows, the tutorial's steps,
the questions and the tutorial's line in move mode's window."""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import setup, simple
from turbohud.core.hints import LayoutName
from turbohud.core.hud import RACE_SECTIONS, LayoutHistory
from turbohud.core.settings import Settings, load_settings, save_settings
from turbohud.core.styles import STYLES


class AnswerTests(unittest.TestCase):
    def test_how_many_sections_each_amount_shows(self):
        # The numbers of the pictures the user was shown on 2026-12-27.
        shown = {
            amount: [len(setup.sections_for(kind, amount)) for kind in ('race', 'watch', 'arena')]
            for amount, _name, _words in setup.AMOUNTS
        }
        self.assertEqual(
            shown, {'essential': [7, 6, 7], 'standard': [14, 11, 12], 'everything': [16, 15, 17]}
        )

    def test_no_amount_puts_a_crosshair_in_the_picture(self):
        self.assertNotIn('crosshair', setup.sections_for('arena', setup.EVERYTHING))
        self.assertIn('crosshair', [name for name, _words in simple.SECTIONS['arena']])  # its switch is there

    def test_a_larger_amount_has_all_of_the_smaller_one(self):
        for kind, _name, _mode in simple.KINDS:
            few, more, all_ = (set(setup.sections_for(kind, key)) for key, _n, _w in setup.AMOUNTS)
            self.assertTrue(few < more < all_, kind)

    def test_every_kind_and_every_look_can_be_answered(self):
        self.assertEqual([key for key, *_ in setup.DOES], [key for key, *_ in simple.KINDS])
        self.assertEqual({name for name, _words in setup.LOOKS}, set(STYLES))


class TourTests(unittest.TestCase):
    def test_only_what_a_step_asks_for_goes_on(self):
        self.assertEqual(setup.tour_after(setup.DRAG, setup.DRAG), setup.CHANGE)
        self.assertEqual(setup.tour_after(setup.DRAG, setup.LOCK), setup.DRAG)
        self.assertEqual(setup.tour_after(setup.LOCK, setup.LOCK), setup.DONE)
        self.assertEqual(setup.tour_after(setup.NO_TOUR, setup.NO_TOUR), setup.NO_TOUR)
        self.assertEqual(setup.tour_after(setup.DONE, setup.DRAG), setup.DONE)

    def test_it_says_what_opens_the_menu_here(self):
        self.assertIn('Ctrl+Shift+F12', setup.tour_text(setup.LOCK, setup.menu_key('Ctrl+Shift+F12', True)))
        self.assertIn('icon', setup.tour_text(setup.DONE, setup.menu_key('Ctrl+Shift+L', False)))

    def test_its_line_over_the_game_fades_in_and_goes(self):
        said = LayoutName()
        said.say('Ctrl+Shift+L brings the menu back', 100.0, 8.0)
        self.assertEqual((said.level(100.0), said.level(104.0), said.level(108.1)), (0.0, 1.0, 0.0))

    def test_kept_for_the_next_start(self):
        path = Path(tempfile.mkdtemp()) / 'settings.json'
        save_settings(path, Settings(setup_due=True, tour=setup.LOCK))
        loaded = load_settings(path)
        self.assertEqual((loaded.setup_due, loaded.tour), (True, setup.LOCK))
        for data in ('{"menu_theme": "cyan"}', '{"setup_due": 1, "tour": 9}', '{"tour": "x"}'):
            path.write_text(data, encoding='utf-8')
            loaded = load_settings(path)
            self.assertEqual((loaded.setup_due, loaded.tour), (False, setup.NO_TOUR), data)

    def test_layouts_made_together_are_one_step_for_undo(self):
        history = LayoutHistory('start')
        history.record('own change')
        steps = len(history.past)
        for state in ('one', 'two', 'three'):
            history.record(state)
        history.join(steps)
        self.assertEqual(history.undo('three'), 'own change')
        self.assertEqual(history.undo('own change'), 'start')
        self.assertEqual(history.redo('start'), 'own change')


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def panel(self, on=True):
        from shiboken6 import delete

        from turbohud.overlay.window import MovePanel

        class Native:
            name = 'test'

            def raise_window(self, _widget):
                return 'shown'

        panel = MovePanel(Native(), RACE_SECTIONS, True, simple=on)
        self.addCleanup(delete, panel)
        self.addCleanup(panel.layouts.close)
        return panel

    def test_the_answers_as_picked(self):
        page = self.panel().setup
        told = []
        page.finished.connect(lambda *answers: told.append(answers))
        page.begin()
        for _ in range(3):
            page.next.click()
        self.assertEqual(told.pop(), (('race', 'watch'), 'cockpit', 'standard'))
        page.begin()
        page.kinds['race'].click()
        page.kinds['arena'].click()
        page.next.click()
        page.looks['turbo'].click()
        page.next.click()
        page.amounts['essential'].click()
        page.back.click()
        page.next.click()
        self.assertEqual(told, [])
        page.next.click()
        self.assertEqual(told, [(('watch', 'arena'), 'turbo', 'essential')])

    def test_at_least_one_kind_of_event(self):
        page = self.panel().setup
        for key in setup.DOES_FIRST:
            page.kinds[key].click()
        self.assertFalse(page.next.isEnabled())
        page.kinds['arena'].click()
        self.assertTrue(page.next.isEnabled())

    def test_skipped_at_first_cancelled_later(self):
        page = self.panel().setup
        left = []
        page.left.connect(lambda: left.append(True))
        page.begin(first=True)
        self.assertEqual(page.back.text(), 'Skip the setup')
        page.begin('minimal', first=False)
        self.assertEqual(page.back.text(), 'Cancel')
        self.assertTrue(page.looks['minimal'].isChecked())
        page.back.click()
        self.assertEqual(left, [True])

    def test_a_picture_for_every_answer_and_each_as_wide(self):
        from PySide6.QtWidgets import QLabel

        page = self.panel().setup
        cards = [*page.kinds.values(), *page.looks.values(), *page.amounts.values()]
        for card in cards:
            self.assertFalse(card.findChildren(QLabel)[0].pixmap().isNull(), card.accessibleName())
        self.assertEqual(len({card.maximumWidth() for card in cards}), 1)

    def test_the_questions_stand_instead_of_either_menu(self):
        for on in (True, False):
            panel = self.panel(on)
            panel.show_tour(setup.DRAG)
            panel.set_setup(True)
            self.assertFalse(panel.setup.isHidden())
            for widget in (panel.body, panel.simple_menu, panel.tour, panel.foot, panel.view, panel.fold):
                self.assertTrue(widget.isHidden())
            panel.set_setup(False)
            self.assertTrue(panel.setup.isHidden())
            self.assertFalse(panel.foot.isHidden())
            self.assertEqual((panel.simple_menu.isHidden(), panel.body.isHidden()), (not on, on))
            self.assertEqual(panel.tour.isHidden(), not on)  # the tutorial is the Simple menu's

    def test_every_question_fits_a_small_laptop(self):
        panel = self.panel()
        panel.fit_height(768 - 40, 1366)
        panel.set_setup(True)
        panel.show()
        self.addCleanup(panel.hide)
        self.app.processEvents()
        width, height = panel.setup.wanted_size()
        self.assertGreaterEqual(panel.width(), width)
        self.assertGreaterEqual(panel.setup.height(), height)

    def test_settings_asked_for_meanwhile_shows_them(self):
        panel = self.panel()
        panel.set_setup(True)
        panel.show_page('look')
        self.assertTrue(panel.setup.isHidden())
        self.assertFalse(panel.body.isHidden())

    def test_the_tutorials_line(self):
        panel = self.panel()
        self.assertTrue(panel.tour.isHidden())
        panel.show_tour(setup.CHANGE)
        self.assertFalse(panel.tour.isHidden())
        self.assertEqual((panel.tour.count.text(), panel.tour.end.text()), ('2 of 3', 'Skip the tutorial'))
        panel.show_tour(setup.DONE)
        self.assertTrue(panel.tour.count.isHidden())
        self.assertEqual(panel.tour.end.text(), 'Done')
        panel.show_tour(setup.NO_TOUR)
        self.assertTrue(panel.tour.isHidden())


if __name__ == '__main__':
    unittest.main()
