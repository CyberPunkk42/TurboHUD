"""The layouts window: the layouts with names and keys, one per kind of event, files and the design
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

    def window(self, shortcuts=True, saved=(1, 2, 3, 4, 5), names=None, auto=None, keys=None, **more):
        from turbohud.overlay.layouts_window import LayoutsWindow
        from turbohud.overlay.window import window_flags

        window = LayoutsWindow(FakeNative(), window_flags(), shortcuts, saved, names, auto, keys, **more)
        self.addCleanup(window.close)
        return window

    def test_a_line_for_each_layout_however_many(self):
        # Asked for by the user on 2026-12-23: more kinds of event than layouts.
        window = self.window(saved=range(1, 31), names={2: 'Race'})
        self.assertEqual(list(window.name_boxes), list(range(1, 31)))
        self.assertEqual(window.name_boxes[2].text(), 'Race')
        self.assertEqual(window.name_boxes[1].placeholderText(), 'Layout 1')
        self.assertTrue(window.no_layouts.isHidden())
        self.assertFalse(self.window(saved=()).no_layouts.isHidden())

    def test_a_new_layout_gets_a_line_and_a_deleted_one_loses_it(self):
        window = self.window(saved=(1, 3))
        got = []
        window.preset_new_requested.connect(lambda: got.append('new'))
        window.new_layout.click()
        self.assertEqual(got, ['new'])
        first = window.name_boxes[1]
        window.set_presets_saved(
            {1: {}, 2: {}, 3: {}, 4: {}}
        )  # as the app does; Undo may bring one back between
        self.assertEqual(list(window.name_boxes), [1, 2, 3, 4])
        lines = [
            window.rows.getItemPosition(window.rows.indexOf(window.name_boxes[n]))[0] for n in (1, 2, 3, 4)
        ]
        self.assertEqual(lines, [1, 2, 3, 4])  # below the headings
        self.assertIs(window.name_boxes[1], first)  # what is typed in the others stays
        window.preset_delete_requested.connect(lambda n: window.set_presets_saved({1, 3, 4}))
        window.preset_deletes[2].click()  # goes while its own button is being clicked
        self.assertEqual(list(window.preset_deletes), [1, 3, 4])
        self.assertEqual(window.mode_boxes['race'].count(), 4)  # Off and the three

    def test_a_key_is_given_to_a_layout_and_leaves_the_one_that_had_it(self):
        # Asked for by the user on 2026-12-23: Ctrl+Shift+0 to 9, each for the layout one likes.
        window = self.window(saved=(1, 2, 3), names={1: 'Race'}, keys={1: 1, 2: 2})
        texts = [window.key_boxes[3].itemText(i) for i in range(window.key_boxes[3].count())]
        self.assertEqual(texts[:3], ['No key', 'Ctrl+Shift+1 (now Race)', 'Ctrl+Shift+2 (now Layout 2)'])
        self.assertEqual((len(texts), texts[-1]), (11, 'Ctrl+Shift+0'))
        self.assertEqual(window.key_boxes[1].currentText(), 'Ctrl+Shift+1')
        got = []
        window.preset_key_changed.connect(lambda number, key: got.append((number, key)))
        self.pick(window.key_boxes[3], 1)
        self.assertEqual(window.key_boxes[1].currentText(), 'No key')
        self.assertEqual(window.key_boxes[3].currentText(), 'Ctrl+Shift+1')
        self.assertIn('Ctrl+Shift+1', window.preset_loads[3].toolTip())
        self.pick(window.key_boxes[3], 0)  # the key 0, not "none"
        self.assertEqual(window.key_boxes[3].currentText(), 'Ctrl+Shift+0')
        self.pick(window.key_boxes[3], -1)
        self.assertEqual(got, [(3, 1), (3, 0), (3, -1)])
        window.set_preset_keys({5: 2})
        self.assertEqual(window.key_boxes[2].currentText(), 'Ctrl+Shift+5')
        self.assertEqual(len(got), 3)
        self.assertEqual(self.window(shortcuts=False, keys={4: 4}).key_boxes[4].currentText(), '--preset 4')

    def test_the_arrows_move_a_layout_in_the_list(self):
        # Asked for by the user on 2026-12-24: the controller buttons step in the list's order.
        window = self.window(saved=(1, 2, 3), preset_order=(2, 1, 3), layout_buttons={'back': '', 'next': ''})

        def lines():
            rows = window.rows
            return [rows.itemAtPosition(line, 3).widget().placeholderText()[-1] for line in (1, 2, 3)]

        got = []
        window.preset_moved.connect(lambda *move: got.append(move))
        self.assertEqual((list(window.name_boxes), lines()), ([2, 1, 3], ['2', '1', '3']))
        self.assertFalse(window.preset_ups[2].isEnabled() or window.preset_downs[3].isEnabled())
        typed = window.name_boxes[3]
        window.preset_ups[3].click()
        window.preset_ups[3].click()
        self.assertEqual((list(window.name_boxes), lines()), ([3, 2, 1], ['3', '2', '1']))
        self.assertIs(window.name_boxes[3], typed)  # the line itself moved
        self.assertFalse(window.preset_ups[3].isEnabled() or window.preset_downs[1].isEnabled())
        self.assertIs(window.focusWidget(), window.preset_downs[3])  # not in a name box
        window.preset_downs[3].click()
        self.assertEqual(got, [(3, -1), (3, -1), (3, 1)])
        race = window.mode_boxes['race']
        self.assertEqual([race.itemData(i) for i in range(race.count())], [0, 2, 3, 1])  # the lists too
        window.set_presets_saved((1, 3))
        window.set_presets_saved((1, 2, 3))  # deleted, then Undo: its old line
        self.assertEqual(list(window.name_boxes), [2, 3, 1])

    def test_the_reachable_ticks_and_the_two_controller_buttons(self):
        # Asked for by the user on 2026-12-23: as TSU's shoulder buttons step through its reachable cameras.
        from turbohud.overlay.settings_window import BUTTON_SET, BUTTON_WAITING

        window = self.window(saved=(1, 2), reachable=(2,), layout_buttons={'back': 'LB', 'next': ''})
        self.assertEqual([b.isChecked() for b in window.reach_boxes.values()], [False, True])
        got = []
        window.reachable_changed.connect(lambda *change: got.append(change))
        window.layout_button_wanted.connect(lambda *change: got.append(change))
        window.layout_button_cleared.connect(got.append)
        window.reach_boxes[1].click()
        self.assertEqual(window.reachable, {1, 2})
        window.set_reachable((2,))
        self.assertFalse(window.reach_boxes[1].isChecked())
        self.assertEqual(got, [(1, True)])
        (back, back_set, back_clear), (after, after_set, after_clear) = window.step_buttons.values()
        self.assertEqual((back.text(), after.text(), after_clear.isEnabled()), ('LB', 'None', False))
        back_set.click()
        after_set.click()  # one at a time: the first no longer waits
        self.assertEqual(got[1:], [('back', True), ('back', False), ('next', True)])
        self.assertEqual((back_set.text(), after_set.text()), (BUTTON_SET, BUTTON_WAITING))
        window.show_layout_button('next', 'RB')
        self.assertEqual((after.text(), after_set.text(), after_set.isChecked()), ('RB', BUTTON_SET, False))
        back_clear.click()
        self.assertEqual(got[-1], 'back')

    def test_escape_stops_waiting_for_a_controller_button(self):
        # Reported by the user on 2026-12-23: only another click did.
        from PySide6.QtCore import QEvent, Qt
        from PySide6.QtGui import QKeyEvent

        from turbohud.overlay.settings_window import BUTTON_SET, BUTTON_WAITING

        window = self.window(saved=(1, 2), layout_buttons={'back': 'LB', 'next': ''})
        got = []
        window.layout_button_wanted.connect(lambda *change: got.append(change))
        for which, (shown, choose, _clear) in window.step_buttons.items():
            before = shown.text()
            choose.click()
            self.assertEqual(choose.text(), BUTTON_WAITING)
            self.assertIs(choose.window().focusWidget(), choose)  # the keys come to it
            for key in (
                Qt.Key_N,
                Qt.Key_Escape,
                Qt.Key_Escape,
            ):  # another key changes nothing, nor a second Escape
                self.app.sendEvent(choose, QKeyEvent(QEvent.KeyPress, key, Qt.NoModifier))
            self.assertEqual(got, [(which, True), (which, False)])
            self.assertEqual((choose.text(), choose.isChecked(), shown.text()), (BUTTON_SET, False, before))
            got.clear()

    def test_a_message_has_a_tick_only_for_something_done(self):
        window = self.window(saved=(1,))
        window.show_status('Race loaded')
        self.assertEqual(window.status.text(), '\u2713 Race loaded')
        window.show_status('No other layout is ticked Reachable', done=False)
        self.assertEqual(window.status.text(), 'No other layout is ticked Reachable')

    def test_without_a_controller_read_no_ticks_and_no_buttons(self):
        window = self.window(saved=(1,))
        self.assertTrue(window.reach_boxes[1].isHidden() and window.row_heads[0].isHidden())
        self.assertEqual(window.step_buttons, {})

    def test_a_layouts_own_camera(self):
        window = self.window(saved=(1, 2), layout_cameras={2: '0'})
        got = []
        window.preset_camera_changed.connect(lambda *change: got.append(change))
        self.assertFalse(window.camera_boxes[1].isHidden() or window.row_heads[3].isHidden())
        self.assertEqual([window.camera_boxes[n].currentText() for n in (1, 2)], ['As usual', '0'])
        self.pick(window.camera_boxes[1], 'shift+5')
        self.pick(window.camera_boxes[2], '')
        self.assertEqual(got, [(1, 'shift+5'), (2, '')])
        self.assertEqual(window.cameras, {1: 'shift+5'})
        window.set_preset_cameras({2: 'none'})  # from elsewhere: nothing told
        self.assertEqual([window.camera_boxes[n].currentText() for n in (1, 2)], ['As usual', 'None'])
        self.assertEqual(len(got), 2)
        without = self.window(saved=(1,))  # no key can be pressed
        self.assertTrue(without.camera_boxes[1].isHidden() and without.row_heads[3].isHidden())

    def test_the_event_one_is_in_gets_a_layout_of_its_own_at_one_click(self):
        window = self.window(names={5: 'Arena & all'}, auto={'arena': 5})
        self.assertEqual(window.event_line.text(), 'You are not in an event')
        self.assertTrue(window.own_layout.isHidden() and window.update_layout.isHidden())
        window.set_event('ctf/watch')
        window.set_current_preset('Layout: Arena & all (changed)', 5)
        self.assertEqual(window.event_line.text(), 'You are in: Capture the flag, watching')
        self.assertEqual(window.own_layout.text(), "Save as Capture the flag's own layout")
        self.assertEqual(window.update_layout.text(), 'Update "Arena && all"')  # shown as one &
        got = []
        window.own_layout_requested.connect(lambda: got.append('own'))
        window.preset_save_requested.connect(got.append)
        window.own_layout.click()
        window.update_layout.click()
        self.assertEqual(got, ['own', 5])
        window.set_auto_presets({'arena': 5, 'ctf': 4})  # it has one: another only to watch it
        self.assertEqual(window.own_layout.text(), "Save as Capture the flag's own layout for watching")
        window.set_event('ctf')
        self.assertTrue(window.own_layout.isHidden())
        window.set_event(None)
        self.assertEqual(window.event_line.text(), 'You are not in an event')

    def test_the_layout_in_use_can_always_load_for_the_event(self):
        window = self.window(names={1: 'Recording', 5: 'Soccer'}, auto={'soccer/watch': 1})
        window.set_event('soccer/watch')
        window.set_current_preset('Layout: Recording', 1)
        self.assertTrue(window.use_layout.isHidden())  # it loads already
        window.set_current_preset('Layout: Soccer', 5)
        self.assertFalse(window.use_layout.isHidden())
        self.assertEqual(window.use_layout.text(), 'Always load "Soccer" here')
        got = []
        window.auto_preset_changed.connect(lambda *change: got.append(change))
        window.use_layout.click()
        self.assertEqual(got, [('soccer/watch', 5)])
        self.assertTrue(window.use_layout.isHidden())

    def test_a_layout_named_after_an_event_shows_in_its_list(self):
        window = self.window(names={5: 'Soccer'}, auto={'arena': 4})
        self.assertEqual(window.mode_boxes['soccer'].currentText(), 'Soccer (by its name)')
        self.assertEqual(window.mode_boxes['soccer/watch'].currentText(), 'Same as driving')
        window.name_boxes[5].setText('Sumo')
        window.name_boxes[5].editingFinished.emit()
        self.assertEqual(window.mode_boxes['soccer'].currentText(), 'Same as Arena')
        self.assertEqual(window.mode_boxes['sumo'].currentText(), 'Sumo (by its name)')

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
        self.assertIn('in Hot laps', window.preset_saves[4].toolTip())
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
        self.assertEqual(window.status.text(), '\u2713 Layout 3 named Qualifying')
        self.assertEqual(window.status_timer.interval(), layouts_window.STATUS_SHOWN_MS)
        self.assertTrue(window.status_timer.isActive())
        box.setText('')
        box.editingFinished.emit()
        self.assertEqual(window.status.text(), '\u2713 Layout 3: name removed')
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
        self.assertEqual(panel.layouts.current.text(), 'Layout: none')
        panel.set_current_preset('Layout: Race (changed)')
        self.assertEqual(panel.layouts.current.text(), panel.current_preset.text())
        self.assertEqual(panel.layouts.current.styleSheet(), panel.current_preset.styleSheet())
        self.assertEqual(panel.layouts.current.toolTip(), panel.current_preset.toolTip())
        self.assertFalse(panel.layouts.current.isHidden())  # beside the event one is in (2026-12-23)

    def test_names_set_elsewhere_say_nothing_back(self):
        window = self.window()
        got = []
        window.preset_renamed.connect(lambda *change: got.append(change))
        window.set_preset_names({1: 'Practice'})
        self.assertEqual(window.name_boxes[1].text(), 'Practice')
        self.assertEqual(got, [])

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
        """One table (the user's choice of the samples on 2026-12-23), Race with its kinds, then All arena events with
        theirs. A list without a choice says what loads instead."""
        from turbohud.core.settings import EVENT_MODES

        window = self.window(auto={'race/watch': 4, 'ctf': 3, 'hotlapping': 2})
        keys = [key for mode, _label in EVENT_MODES for key in (mode, mode + '/watch')]
        self.assertEqual(list(window.mode_boxes), keys)
        shown = {key: box.currentText() for key, box in window.mode_boxes.items()}
        self.assertEqual((shown['race'], shown['race/watch']), ('Off', 'Layout 4'))
        self.assertEqual((shown['rally'], shown['rally/watch']), ('Same as Race', 'Same as Race'))
        self.assertEqual((shown['hotlapping'], shown['hotlapping/watch']), ('Layout 2', 'Same as Race'))
        self.assertEqual((shown['arena'], shown['arena/watch']), ('Off', 'Same as driving'))
        self.assertEqual((shown['ctf'], shown['ctf/watch']), ('Layout 3', 'Same as driving'))
        self.assertEqual((shown['sumo'], shown['sumo/watch']), ('Same as Arena', 'Same as Arena'))
        self.assertTrue(window.mode_boxes['sumo'].property('inherits'))
        self.assertFalse(window.mode_boxes['ctf'].property('inherits'))
        self.assertEqual(window.mode_boxes['ctf'].count(), 6)  # its own none, and the five layouts
        got = []
        window.auto_preset_changed.connect(lambda mode, number: got.append((mode, number)))
        self.pick(window.mode_boxes['arena/watch'], 5)
        self.assertEqual(window.mode_boxes['ctf/watch'].currentText(), 'Same as Arena')  # what loads now
        self.pick(window.mode_boxes['race/watch'], 0)
        self.assertEqual(window.mode_boxes['hotlapping/watch'].currentText(), 'Same as driving')
        self.assertEqual(got, [('arena/watch', 5), ('race/watch', 0)])
        window.set_auto_presets({'race': 2})  # from elsewhere: nothing told
        self.assertEqual(window.mode_boxes['race'].currentData(), 2)
        self.assertEqual(len(got), 2)

    def test_names_and_choices_shown_afresh_say_nothing_back(self):
        # Delete and Undo (2026-12-11): the name boxes and Load by itself as the settings have them now.
        window = self.window(names={2: 'Race'}, auto={'race': 2, 'race/watch': 2, 'ctf': 4})
        self.assertEqual(window.mode_boxes['race'].currentText(), 'Race')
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
            wanted = button.sizeHint().width()
            if button.property('menu_role') == 'symbol':  # narrow on purpose: its sign has to fit
                wanted = button.fontMetrics().horizontalAdvance(button.text()) + 4
            self.assertGreaterEqual(button.width(), wanted, button.text())
        combo = window.design_size
        self.assertGreaterEqual(combo.width(), combo.sizeHint().width())
        self.assertIn('(this screen)', combo.currentText())

    def test_the_panel_opens_it_and_passes_its_signals_on(self):
        from shiboken6 import delete

        from turbohud.core.hud import RACE_SECTIONS
        from turbohud.overlay.window import MovePanel

        native = FakeNative()
        panel = MovePanel(
            native,
            RACE_SECTIONS,
            True,
            saved_presets=(1, 3),
            preset_names={3: 'Quali'},
            auto_presets={'hotlapping': 3},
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
        self.assertEqual(size, 12)  # and the keys since 2026-12-23, the cameras since 2026-12-24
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
