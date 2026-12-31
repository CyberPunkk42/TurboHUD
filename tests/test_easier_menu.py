"""An easier menu (asked for by the user on 2026-12-30): the small bar beside the section selected, the full menu's search, and
one switch over all that touches TSU's camera."""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import watch_camera
from turbohud.core.front import to_lift
from turbohud.core.hud import RACE_SECTIONS, bar_spot, has_style
from turbohud.core.menu_themes import menu_palette
from turbohud.core.settings import Settings, load_settings, save_settings

SCREEN = (0, 0, 1000, 600)
BAR = (300, 40)


class CameraSwitchTests(unittest.TestCase):
    def test_off_no_camera_key_is_left_not_even_a_layouts_own(self):
        # Reported by the user: the Auto director off, and the Recording camera's key was still pressed.
        off = Settings(camera_control=False, recording_camera='3', preset_cameras={2: '4'})
        for layout in (None, 1, 2):
            self.assertEqual(watch_camera.watching_cameras(off, layout), (watch_camera.NO_CAMERA,) * 3)

    def test_on_for_everyone_until_switched_off_and_the_cameras_are_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            path.write_text('{}', encoding='utf-8')
            self.assertTrue(load_settings(path).camera_control)
            save_settings(path, Settings(camera_control=False, recording_camera='3', auto_director=True))
            kept = load_settings(path)
            self.assertEqual(
                (kept.camera_control, kept.recording_camera, kept.auto_director), (False, '3', True)
            )


class InFrontTests(unittest.TestCase):
    def test_no_section_in_front_of_the_menu_or_the_bar(self):
        sections, tops = ['map', 'laps'], ['menu', 'bar']
        self.assertEqual(to_lift(['bar', 'menu', 'map', 'laps'], sections, tops), ())
        self.assertEqual(to_lift(['grid', 'bar', 'menu', 'map', 'laps'], sections, tops), ())  # not a section
        for order in (['laps', 'bar', 'menu', 'map'], ['bar', 'map', 'menu', 'laps'], ['menu', 'bar', 'map']):
            self.assertEqual(to_lift(order, sections, tops), ('menu', 'bar'), order)
        self.assertEqual(to_lift(['map', 'menu'], sections, ['menu']), ('menu',))  # no bar
        self.assertEqual(to_lift(['map'], sections, []), ())

    def test_whats_new_in_front_of_the_grid_and_the_menu(self):
        under, tops = ['map', 'grid'], ['menu', 'news']
        self.assertEqual(
            to_lift(['menu', 'map', 'grid', 'news'], under, tops), ('menu', 'news')
        )  # move mode began with it open
        self.assertEqual(to_lift(['menu', 'grid', 'news'], ['grid'], tops), ('menu', 'news'))  # no section on
        self.assertEqual(to_lift(['news', 'menu', 'map', 'grid'], under, tops), ())


class BarSpotTests(unittest.TestCase):
    def test_above_else_below_else_beside(self):
        self.assertEqual(bar_spot((100, 300, 200, 100), BAR, [SCREEN]), (100, 220))
        self.assertEqual(bar_spot((100, 0, 200, 100), BAR, [SCREEN]), (100, 140))
        self.assertEqual(bar_spot((100, 60, 200, 510), BAR, [SCREEN]), (100, 10))  # room for the bar alone
        self.assertEqual(bar_spot((0, 0, 200, 600), BAR, [SCREEN]), (210, 0))
        self.assertEqual(bar_spot((800, 0, 200, 600), BAR, [SCREEN]), (490, 0))

    def test_where_it_covers_least_of_the_others(self):
        self.assertEqual(bar_spot((100, 300, 200, 100), BAR, [SCREEN], [(0, 200, 1000, 95)]), (100, 440))

    def test_never_past_an_edge(self):
        for place in ((900, 560, 100, 40), (0, 0, 1000, 600), (950, 0, 50, 20), (-20, 300, 100, 50)):
            x, y = bar_spot(place, BAR, [SCREEN])
            self.assertTrue(0 <= x <= 700 and 0 <= y <= 560, (place, x, y))

    def test_above_a_wide_section_low_on_the_screen_not_over_the_map_beside_it(self):
        # The user's layout of 2026-12-30: it went to the right, over the Track map.
        others = [(1760, 1035, 296, 294), (480, 904, 468, 157)]
        self.assertEqual(
            bar_spot((677, 1135, 692, 193), (505, 42), [(0, 0, 2056, 1329)], others)[1], 1135 - 10 - 42
        )

    def test_on_the_sections_own_screen(self):
        x, _y = bar_spot((1100, 300, 100, 50), BAR, [SCREEN, (1000, 0, 800, 600)])
        self.assertEqual(x, 1100)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class QtTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    class Native:
        name = 'test'

        def raise_window(self, widget):
            return 'shown'

    def heard(self, signal):
        told = []
        signal.connect(lambda *what: told.append(what))
        return told


class SectionBarTests(QtTestCase):
    def bar(self):
        from shiboken6 import delete

        from turbohud.overlay.section_bar import SectionBar

        bar = SectionBar(self.Native(), menu_palette('cyan'))
        self.addCleanup(delete, bar)
        return bar

    def test_every_button_says_its_section(self):
        bar = self.bar()
        sizes, styles = self.heard(bar.size_step), self.heard(bar.style_picked)
        hidden, more = self.heard(bar.wanted_picked), self.heard(bar.more_wanted)
        for section in RACE_SECTIONS:
            bar.show_for(section, None)
            for button in (*bar.sizes.values(), bar.hide_button, bar.more):
                button.click()
            self.assertEqual({said[-1][0] for said in (sizes, hidden, more)}, {section.name})
            self.assertEqual([step > 1 for _name, step in sizes[-2:]], [False, True])
        self.assertEqual(styles, [])  # shown, not picked

    def test_it_centres_its_section_across_and_down(self):
        bar = self.bar()
        told = self.heard(bar.centre_wanted)
        for section in RACE_SECTIONS:
            bar.show_for(section, None)
            for button in bar.centres:
                button.click()
            self.assertEqual(told[-2:], [(section.name, True, False), (section.name, False, True)])
        bar.show_for(section, None, False)
        self.assertFalse(any(button.isEnabled() for button in bar.centres))  # off: nothing to see it on

    def test_hide_becomes_show_and_back(self):
        bar = self.bar()
        told = self.heard(bar.wanted_picked)
        section = RACE_SECTIONS[0]
        bar.show_for(section, None)
        bar.step((10, 20, *bar.wanted_size()))
        size = bar.wanted_size()
        bar.hide_button.click()
        bar.show_for(section, None, False)
        self.assertEqual(bar.hide_button.text(), 'Show')
        self.assertEqual(bar.wanted_size(), size)  # no button slips away from under the pointer
        self.assertFalse(any(widget.isEnabled() for widget in (*bar.sizes.values(), bar.style_box)))
        self.assertTrue(bar.more.isEnabled() and bar.close_button.isEnabled())
        bar.hide_button.click()
        bar.show_for(section, None, True)
        self.assertEqual(bar.hide_button.text(), 'Hide')
        self.assertTrue(all(widget.isEnabled() for widget in (*bar.sizes.values(), bar.style_box)))
        self.assertEqual(told, [(section.name, False), (section.name, True)])

    def test_its_style_and_back_to_global(self):
        bar = self.bar()
        speed = next(section for section in RACE_SECTIONS if section.name == 'speed')
        told = self.heard(bar.style_picked)
        bar.show_for(speed, 'turbo')
        self.assertEqual(bar.style_box.currentData(), 'turbo')
        bar.style_box.activated.emit(bar.style_box.findData(''))
        bar.style_box.activated.emit(bar.style_box.findData('cockpit'))
        self.assertEqual(told, [('speed', None), ('speed', 'cockpit')])

    def test_no_style_for_a_section_without_one(self):
        bar = self.bar()
        bar.show_for(next(section for section in RACE_SECTIONS if not has_style(section)), None)
        self.assertTrue(bar.style_box.isHidden())

    def test_in_front_whenever_it_comes_or_moves(self):
        bar, front = self.bar(), []
        bar.native = self.Native()
        bar.native.to_front = front.append
        bar.show_for(RACE_SECTIONS[0], None)
        size = bar.wanted_size()
        bar.step((10, 20, *size))
        bar.step((10, 20, *size))
        self.assertEqual(front, [bar])
        bar.step((40, 20, *size))
        self.assertEqual(front, [bar, bar])

    def test_it_comes_and_goes(self):
        bar = self.bar()
        bar.show_for(RACE_SECTIONS[0], None)
        bar.step((10, 20, *bar.wanted_size()))
        self.assertTrue(bar.isVisible())
        self.assertEqual(bar.pos().toTuple(), (10, 20))
        bar.step(None)
        self.assertFalse(bar.isVisible())


class SearchTests(QtTestCase):
    def panel(self, sections=RACE_SECTIONS):
        from shiboken6 import delete

        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import MovePanel, window_flags

        panel = MovePanel(self.Native(), sections, True)
        self.addCleanup(delete, panel)
        window = SettingsWindow(
            self.Native(),
            window_flags(),
            Theme(),
            options=[
                ('camera_control', 'Let TurboHUD control the camera', True, 'tip'),
                ('auto_director', 'Auto director', False, 'tip'),
                ('sector_bars', 'Sector bars', True, 'tip'),
            ],
            cameras=('shift+5', '3', '0'),
        )
        self.addCleanup(delete, window)
        panel.adopt_settings(window)
        self.settings = window
        return panel

    def found(self, panel, words):
        panel.search.setText(words)
        return [(entry.text, entry.page, entry.section) for entry in panel.found.entries]

    def test_options_of_every_page_by_their_name(self):
        panel = self.panel()
        self.assertIn(('Recording camera', 'general', ''), self.found(panel, 'camera'))
        self.assertEqual(self.found(panel, 'recording cam')[0], ('Recording camera', 'general', ''))
        self.assertEqual(self.found(panel, 'CAMERA Rec')[0][0], 'Recording camera')
        self.assertIn(('Sector bars', 'sections', 'times'), self.found(panel, 'sector'))
        self.assertIn(('Fuel', 'sections', 'fuel'), self.found(panel, 'fuel'))
        self.assertIn(('Global style', 'look', ''), self.found(panel, 'style'))
        self.assertEqual(self.found(panel, 'xyzzy'), [])

    def test_every_section_and_every_page_is_found(self):
        panel = self.panel()
        for section in RACE_SECTIONS:
            found = self.found(panel, section.label)
            self.assertIn(section.name, [name for _text, _page, name in found], section.label)
        for button in panel.nav.values():
            name = button.text().replace('&&', '&')
            self.assertIn(name, [text for text, *_rest in self.found(panel, name)])

    def test_every_name_in_the_page_list_is_in_sight(self):
        # Car classes and About were gone at the window's usual height once the Images page was in the list (2026-12-30).
        from PySide6.QtCore import QPoint, QRect
        from PySide6.QtWidgets import QPushButton

        from turbohud.core.hud import IMAGE_SECTIONS
        from turbohud.overlay.window import PANEL_HEIGHT, PANEL_LEAST_HEIGHT

        panel = self.panel(RACE_SECTIONS + IMAGE_SECTIONS)
        panel.fit_height(None)
        panel.show()
        names = [b for b in panel.nav_area.widget().findChildren(QPushButton)]
        self.assertTrue({'Images', 'Car classes', 'About'} <= {b.text() for b in names})

        def shown(button):
            box = QRect(button.mapTo(panel.nav_area, QPoint(0, 0)), button.size())
            return button.isVisible() and panel.nav_area.rect().contains(box)

        self.assertEqual(panel.height(), PANEL_HEIGHT)
        self.app.processEvents()
        self.assertEqual([b.text() for b in names if not shown(b)], [])
        panel.resize(panel.width(), PANEL_LEAST_HEIGHT)
        self.app.processEvents()
        for button in names:  # low: they scroll, each as tall as ever
            panel.nav_area.ensureWidgetVisible(button)
            self.assertTrue(shown(button), button.text())

    def test_what_every_card_has_is_found_once(self):
        panel = self.panel()
        panel.show_section('radar')
        cards = [name for text, _page, name in self.found(panel, 'border') if text == 'Border' and name]
        self.assertLessEqual(len(cards), 1)

    def test_one_opened_shows_its_page_and_clears_the_search(self):
        panel = self.panel()
        self.found(panel, 'recording camera')
        self.assertIs(panel.stack.currentWidget(), panel.found)
        panel.search.returnPressed.emit()
        self.assertEqual((panel.current_page(), panel.search.text()), ('general', ''))
        self.assertIs(panel.stack.currentWidget(), panel.pages['general'])
        self.app.processEvents()
        marks = [w for w in self.settings_marks(panel) if not w.isHidden()]
        self.assertEqual(len(marks), 1)
        picked = self.heard(panel.section_picked)
        self.found(panel, 'sector bars')
        panel.search.returnPressed.emit()
        self.assertEqual((panel.current_page(), panel.picked_section()), ('sections', 'times'))
        self.assertEqual(picked, [('times',)])  # framed on the screen too

    @staticmethod
    def settings_marks(panel):
        from PySide6.QtWidgets import QFrame

        return panel.findChildren(QFrame, 'found_mark')

    def test_cleared_or_another_page_or_menu_it_is_over(self):
        panel = self.panel()
        panel.show_page('theme')
        self.found(panel, 'fuel')
        self.assertEqual(panel.current_page(), 'theme')
        panel.search.clear()
        self.assertIs(panel.stack.currentWidget(), panel.pages['theme'])
        self.found(panel, 'fuel')
        panel.nav['look'].click()
        self.assertEqual((panel.current_page(), panel.search.text()), ('look', ''))
        self.found(panel, 'fuel')
        panel.view.click()
        self.assertTrue(panel.simple)
        panel.view.click()
        self.assertIsNot(panel.stack.currentWidget(), panel.found)

    def test_the_camera_switch_greys_out_all_it_is_over_and_keeps_it(self):
        self.panel()
        window = self.settings
        window.options['camera_control'].setChecked(False)
        self.assertFalse(window.options['auto_director'].isEnabled())
        for chosen, choose, clear in window.camera_keys.values():
            self.assertFalse(choose.isEnabled() or clear.isEnabled())
        self.assertEqual(window.camera_keys['recording'][0].text(), '3')
        window.set_option('camera_control', True)  # from elsewhere: the Auto director's key
        self.assertTrue(window.options['auto_director'].isEnabled())
        self.assertTrue(all(choose.isEnabled() for _chosen, choose, _clear in window.camera_keys.values()))


if __name__ == '__main__':
    unittest.main()
