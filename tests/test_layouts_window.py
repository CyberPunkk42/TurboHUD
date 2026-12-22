"""The layouts window: five presets with names, a preset per kind of event, files and the design
screen (asked for by players and the user on 2026-11-15)."""

import importlib.util
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FakeNative:
    name = 'test'

    def __init__(self):
        self.raised = []

    def raise_window(self, widget):
        self.raised.append(widget)
        return 'shown'


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class LayoutsWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self, shortcuts=True, saved=(), names=None, auto=None):
        from turbohud.overlay.layouts_window import LayoutsWindow
        from turbohud.overlay.window import window_flags

        window = LayoutsWindow(FakeNative(), window_flags(), shortcuts, saved, names, auto)
        self.addCleanup(window.close)
        return window

    def test_ten_presets_each_with_its_name_box(self):
        window = self.window(names={2: 'Race'})
        self.assertEqual(list(window.name_boxes), list(range(1, 11)))
        self.assertEqual(window.name_boxes[2].text(), 'Race')
        self.assertEqual(window.name_boxes[1].placeholderText(), 'Name')

    def test_a_name_is_told_once_tidied(self):
        window = self.window()
        got = []
        window.preset_renamed.connect(lambda number, name: got.append((number, name)))
        box = window.name_boxes[4]
        box.setText('  Hot   laps ')
        box.editingFinished.emit()
        box.editingFinished.emit()  # the same name again: nothing new to tell
        self.assertEqual(got, [(4, 'Hot laps')])
        self.assertEqual(box.text(), 'Hot laps')
        self.assertIn('preset 4 Hot laps', window.preset_saves[4].toolTip())
        box.setText('')
        box.editingFinished.emit()
        self.assertEqual(got[-1], (4, ''))
        self.assertNotIn('Hot laps', window.preset_saves[4].toolTip())

    def test_enter_lets_go_of_the_keyboard(self):
        """After Enter the name box has no cursor (asked for by the user on 2026-11-17)."""
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        window = self.window()
        window.show()
        box = window.name_boxes[2]
        box.setFocus()
        self.app.processEvents()
        if not box.hasFocus():
            self.skipTest('no keyboard focus here')
        got = []
        window.preset_renamed.connect(lambda *change: got.append(change))
        QTest.keyClicks(box, 'Race')
        QTest.keyClick(box, Qt.Key_Return)
        self.assertFalse(box.hasFocus())
        self.assertEqual(got, [(2, 'Race')])

    def test_a_line_says_what_was_done_then_goes(self):
        from turbohud.overlay import layouts_window

        window = self.window()
        self.assertEqual(window.status.text(), '')
        box = window.name_boxes[3]
        box.setText('Qualifying')
        box.editingFinished.emit()
        self.assertEqual(window.status.text(), '\u2713 Preset 3 named Qualifying')
        self.assertEqual(window.status_timer.interval(), layouts_window.STATUS_SHOWN_MS)
        self.assertTrue(window.status_timer.isActive())
        box.setText('')
        box.editingFinished.emit()
        self.assertEqual(window.status.text(), '\u2713 Preset 3: name removed')
        window.show_status('Preset 1 saved')
        self.assertEqual(window.status.text(), '\u2713 Preset 1 saved')
        window.status_timer.timeout.emit()
        self.assertEqual(window.status.text(), '')
        self.assertGreater(window.status.minimumHeight(), 0)  # keeps its line while empty

    def test_the_panel_passes_a_status_on(self):
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(FakeNative(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        panel.show_preset_status('Preset 2 Race saved')
        self.assertEqual(panel.layouts.status.text(), '\u2713 Preset 2 Race saved')

    def test_the_panels_tick_boxes_are_dark_inside_so_their_white_tick_shows(self):
        # Reported by the user on 2026-11-28: with a light desktop theme the ticks looked faded.
        from PySide6.QtGui import QColor, QPalette
        from PySide6.QtWidgets import QApplication, QCheckBox

        app = QApplication.instance()
        self.addCleanup(app.setPalette, app.palette())
        light = QPalette(app.palette())  # a light desktop theme, as GTK's on the user's Linux
        light.setColor(QPalette.Base, QColor('#ffffff'))
        app.setPalette(light)

        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(FakeNative(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        boxes = panel.findChildren(QCheckBox)
        self.assertGreater(len(boxes), len(RACE_SECTIONS))  # Show in both tabs, Tint, Centre
        for box in boxes:
            self.assertLess(box.palette().color(QPalette.Base).lightness(), 60)

    def test_it_shows_the_preset_in_use_as_the_panel_does(self):
        # Asked for by the user on 2026-11-21: the layouts window says which preset is in use too.
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(FakeNative(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        self.assertEqual(panel.layouts.current.text(), 'Preset: none')
        panel.set_current_preset('Preset: 3 Race (changed)')
        self.assertEqual(panel.layouts.current.text(), panel.current_preset.text())
        self.assertEqual(panel.layouts.current.styleSheet(), panel.current_preset.styleSheet())
        self.assertEqual(panel.layouts.current.toolTip(), panel.current_preset.toolTip())

    def test_names_set_elsewhere_say_nothing_back(self):
        window = self.window()
        got = []
        window.preset_renamed.connect(lambda *change: got.append(change))
        window.set_preset_names({1: 'Practice'})
        self.assertEqual(window.name_boxes[1].text(), 'Practice')
        self.assertEqual(got, [])

    def test_only_a_saved_preset_loads_and_its_load_names_the_shortcut(self):
        window = self.window(saved=(5,))
        self.assertFalse(window.preset_loads[1].isEnabled())
        self.assertTrue(window.preset_loads[5].isEnabled())
        self.assertIn('Ctrl+Shift+5', window.preset_loads[5].toolTip())
        window.set_presets_saved((5, 6))
        self.assertNotIn('Ctrl+Shift', window.preset_loads[6].toolTip())  # keys for 1 to 5 only
        self.assertNotIn('Ctrl+Shift', self.window(shortcuts=False).preset_loads[5].toolTip())
        race = window.mode_boxes['race']
        self.assertIn('empty', race.itemText(race.findData(1)))  # nothing would load
        window.set_presets_saved((1,))
        self.assertNotIn('empty', race.itemText(race.findData(1)))

    def test_the_buttons_say_which_preset(self):
        window = self.window(saved=(1, 2, 3, 4, 5))
        got = []
        window.preset_save_requested.connect(lambda n: got.append(('save', n)))
        window.preset_load_requested.connect(lambda n: got.append(('load', n)))
        window.preset_delete_requested.connect(lambda n: got.append(('delete', n)))
        window.preset_saves[4].click()
        window.preset_loads[5].click()
        window.preset_deletes[1].click()
        self.assertEqual(got, [('save', 4), ('load', 5), ('delete', 1)])

    def pick(self, box, number):
        """Choose `number` in a list as a click would (`activated` is what the window listens to)."""
        index = box.findData(number)
        box.setCurrentIndex(index)
        box.activated.emit(index)

    def test_a_driving_and_a_watching_layout_for_each_kind_of_event(self):
        """A card per kind (the user's choice of the samples on 2026-12-22), Racing then Teams & arena: Driving Off
        or a preset, Watching the same as driving or a preset."""
        from turbohud.core.settings import EVENT_MODES

        window = self.window(auto={'race/watch': 4, 'ctf': 3})
        keys = [key for mode, _label in EVENT_MODES for key in (mode, mode + '/watch')]
        self.assertEqual(list(window.mode_boxes), keys)
        self.assertEqual(window.mode_boxes['race/watch'].currentData(), 4)
        self.assertEqual(window.mode_boxes['race'].currentData(), 0)  # Off by default
        self.assertEqual(window.mode_boxes['race'].currentText(), 'Off')
        self.assertEqual(window.mode_boxes['ctf/watch'].currentText(), 'Same as driving')
        self.assertEqual(window.mode_boxes['ctf'].currentData(), 3)
        self.assertEqual(window.mode_boxes['ctf'].count(), 11)  # Off and the ten presets
        got = []
        window.auto_preset_changed.connect(lambda mode, number: got.append((mode, number)))
        self.pick(window.mode_boxes['sumo'], 10)
        self.pick(window.mode_boxes['race/watch'], 0)
        self.assertEqual(got, [('sumo', 10), ('race/watch', 0)])
        window.set_auto_preset('race', 2)  # from elsewhere: nothing told
        self.assertEqual(window.mode_boxes['race'].currentData(), 2)
        self.assertEqual(len(got), 2)

    def test_names_and_choices_shown_afresh_say_nothing_back(self):
        # Delete and Undo (2026-12-11): the name boxes and Load by itself as the settings have them now.
        window = self.window(names={2: 'Race'}, auto={'race': 2, 'race/watch': 2, 'ctf': 4})
        self.assertEqual(window.mode_boxes['race'].currentText(), '2 Race (empty)')
        got = []
        window.auto_preset_changed.connect(lambda mode, number: got.append((mode, number)))
        window.set_preset_names({})
        window.set_auto_presets({'ctf': 4})
        self.assertEqual(window.name_boxes[2].text(), '')
        self.assertEqual(window.mode_boxes['race'].currentData(), 0)  # Off
        self.assertEqual(window.mode_boxes['race/watch'].currentData(), 0)  # Same as driving
        self.assertEqual(window.mode_boxes['ctf'].currentData(), 4)  # not the deleted one's: kept
        window.set_preset_names({2: 'Race'})  # Undo
        window.set_auto_presets({'race': 2, 'race/watch': 2, 'ctf': 4})
        self.assertEqual(window.name_boxes[2].text(), 'Race')
        self.assertEqual(window.mode_boxes['race'].currentData(), 2)
        self.assertEqual(got, [])

    def test_a_button_for_each_monitor_where_there_is_more_than_one(self):
        window = self.window()
        got = []
        window.screen_chosen.connect(got.append)
        window.set_screens([((0, 0, 2560, 1440), 'A')])
        self.assertTrue(window.screen_row.isHidden())
        window.set_screens([((-1920, 0, 1920, 1080), 'B'), ((0, 0, 2560, 1440), 'A')])
        self.assertFalse(window.screen_row.isHidden())
        self.assertEqual([b.text() for b in window.screen_buttons], ['1: 1920x1080', '2: 2560x1440'])
        self.assertIn('(B)', window.screen_buttons[0].toolTip())
        window.set_current_screen(1)
        self.assertTrue(window.screen_buttons[1].isChecked())
        self.assertEqual(got, [])
        window.screen_buttons[0].click()
        window.screen_buttons[0].click()  # the one it is on: brings what is elsewhere, presets too
        self.assertEqual(got, [0, 0])
        window.set_designing(True)
        self.assertFalse(window.screen_buttons[1].isEnabled())
        window.set_designing(False)
        self.assertTrue(window.screen_buttons[1].isEnabled())

    def test_every_word_button_is_wide_enough_for_its_word(self):
        # As in the panel (reported by the user on 2026-11-11: macOS cut "Delete" short).
        from PySide6.QtWidgets import QPushButton

        window = self.window(saved=(1,))
        window.show()
        # At the size it asks for: Qt sizes a window to at most 2/3 of the screen, and the tests' offscreen screen is
        # 800x600, so on the Mac, whose fallback font is wider, the window was 533 px for 580 and squeezed Design
        # (in the app the Layouts page is inside the wider panel, where it was never cut; 2026-12-11).
        window.resize(window.sizeHint())
        words = ('Save', 'Load', 'Delete', 'Load screen default', 'Export…', 'Import…', 'Design')
        buttons = [b for b in window.findChildren(QPushButton) if b.text() in words]
        self.assertEqual({b.text() for b in buttons}, set(words))
        for button in buttons:
            self.assertGreaterEqual(button.width(), button.sizeHint().width(), button.text())

    def test_nothing_is_cut_off_once_this_screens_size_is_in_the_list(self):
        # Reported by the user on 2026-11-15: at move mode's start the list shows "5120x1440 (this
        # screen)", wider than the window was made for, and Design, Save design and Cancel were cut off.
        from PySide6.QtWidgets import QPushButton

        window = self.window(saved=(1,))
        window.show()
        window.set_own_screen((5120, 1440))
        self.app.processEvents()
        for button in window.findChildren(QPushButton):
            self.assertGreaterEqual(button.width(), button.sizeHint().width(), button.text())
        combo = window.design_size
        self.assertGreaterEqual(combo.width(), combo.sizeHint().width())
        self.assertIn('(this screen)', combo.currentText())

    def test_the_panel_opens_it_and_passes_its_signals_on(self):
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        native = FakeNative()
        panel = MovePanel(
            native, RACE_SECTIONS, True, preset_names={3: 'Quali'}, auto_presets={'hotlapping': 3}
        )
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        self.addCleanup(panel.layouts.close)
        self.assertEqual(panel.layouts.name_boxes[3].text(), 'Quali')
        self.assertEqual(panel.layouts.mode_boxes['hotlapping'].currentData(), 3)
        got = []
        panel.preset_renamed.connect(lambda *change: got.append(change))
        panel.auto_preset_changed.connect(lambda *change: got.append(change))
        panel.preset_load_requested.connect(lambda n: got.append(('load', n)))
        panel.layouts.name_boxes[1].setText('Race')
        panel.layouts.name_boxes[1].editingFinished.emit()
        self.pick(panel.layouts.mode_boxes['race'], 1)
        panel.layouts.preset_loads[1].setEnabled(True)
        panel.layouts.preset_loads[1].click()
        self.assertEqual(got, [(1, 'Race'), ('race', 1), ('load', 1)])
        self.assertFalse(panel.layouts.isVisible())
        panel.show()
        panel.open_layouts()  # since 2026-12-08 a page of the panel, no window of its own
        self.assertTrue(panel.layouts.isVisible())
        self.assertTrue(panel.layouts.isHidden() is False and panel.layouts.isWindow() is False)
        self.assertEqual(panel.current_page(), 'layouts')

    def test_the_presets_are_a_page_of_their_own(self):
        # The user, 2026-11-15: apart from the sections, so the panel is not crowded; since 2026-12-08 on
        # their own page of the panel, with no title, Close or frame of their own.
        from PySide6.QtWidgets import QPushButton
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(FakeNative(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        self.assertEqual(panel.nav['layouts'].text(), 'Layouts')
        sections = {b.text() for b in panel.pages['sections'].findChildren(QPushButton)}
        self.assertFalse(sections & {'Save', 'Load', 'Delete', 'Design', 'Export...'})
        self.assertTrue(panel.layouts.embedded)
        for widget in (panel.layouts.title, panel.layouts.close_button):
            self.assertTrue(widget.isHidden())

    def test_the_screen_and_design_are_a_page_of_their_own(self):
        # The user, 2026-12-22: at the foot of the Layouts page they drowned below the presets and the cards.
        from PySide6.QtWidgets import QPushButton
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        panel = MovePanel(FakeNative(), RACE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.close)
        monitors = [((0, 0, 1920, 1080), 'Left'), ((1920, 0, 2560, 1440), 'Right')]
        panel.set_screens(monitors)
        panel.show()
        self.assertEqual(panel.nav['screen'].text(), 'Screen')
        screen = {'1: 1920x1080', '2: 2560x1440', 'Load screen default', 'Export…', 'Import…'}
        screen |= {'Design', 'Load design…', 'Save design…', 'Cancel'}
        shown = {}
        for key in ('layouts', 'screen'):
            panel.nav[key].click()
            self.assertEqual(panel.current_page(), key)
            shown[key] = {b.text() for b in panel.pages[key].findChildren(QPushButton) if b.isVisible()}
        self.assertEqual(shown['screen'], screen)
        self.assertFalse(shown['layouts'] & screen)
        self.assertTrue(panel.layouts.monitor_heading.isVisible())
        panel.set_screens(monitors[:1])  # one monitor: nothing to choose, so no heading either
        self.assertFalse(panel.layouts.monitor_heading.isVisible())


if __name__ == '__main__':
    unittest.main()


class DesignEndTests(unittest.TestCase):
    """Leaving the design screen brings one's own layout back (reported by the user on 2026-12-10: after
    designing, the HUD could not be locked; leaving took the layout state as five parts, it has seven)."""

    @staticmethod
    def state_size():
        """How many parts the app's layout_state returns, read from its source."""
        import ast

        tree = ast.parse(
            (Path(__file__).resolve().parents[1] / 'turbohud' / 'app.py').read_text(encoding='utf-8')
        )
        found = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name == 'layout_state'
        )
        returned = next(node for node in ast.walk(found) if isinstance(node, ast.Return))
        return len(returned.value.elts)

    def test_undo_and_redo_take_every_part_of_a_layout_state(self):
        # Their unpacking and layout_state must agree, else Undo fails (the state grew to ten parts on 2026-12-11:
        # the preset colours, names and Load by itself choices, so that Undo brings a deleted preset back whole).
        import ast

        tree = ast.parse(
            (Path(__file__).resolve().parents[1] / 'turbohud' / 'app.py').read_text(encoding='utf-8')
        )
        size = self.state_size()
        self.assertEqual(size, 10)
        for name, taken in (('undo', 'previous'), ('redo', 'state')):
            function = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name)
            unpacked = next(
                n
                for n in ast.walk(function)
                if isinstance(n, ast.Assign)
                and isinstance(n.targets[0], ast.Tuple)
                and isinstance(n.value, ast.Name)
                and n.value.id == taken
            )
            self.assertEqual(len(unpacked.targets[0].elts), size, name)

    def test_the_own_layout_comes_back_from_a_whole_layout_state(self):
        from turbohud import app

        size = self.state_size()
        self.assertGreaterEqual(size, 7)  # the sections, presets, font size and family, fonts, style, styles
        state = (
            {'speed': 'its place'},
            {'1': 'a preset'},
            14,
            'Rajdhani',
            *(f'part {n}' for n in range(size - 4)),
        )
        self.assertEqual(app.own_layout_parts(state), ({'speed': 'its place'}, 14, 'Rajdhani'))
