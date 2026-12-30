import importlib.util
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.settings import Theme


class FakeNative:
    name = 'test'

    def raise_window(self, widget):
        return 'shown'


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class SettingsWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def window(self, theme=None, **options):
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        return SettingsWindow(FakeNative(), window_flags(), theme or Theme(), **options)

    def test_the_tint_strength_slider_says_its_value_in_steps(self):
        # Asked for by the user on 2026-12-06: the tint behind the sections adjustable.
        from turbohud.core.styles import TINT_DEFAULT
        from turbohud.overlay.settings_window import tint_text

        self.assertEqual(tint_text(TINT_DEFAULT), 'as made')
        self.assertEqual(tint_text(80), '80%')
        window = self.window(tint_strength=70)
        seen = []
        window.tint_changed.connect(seen.append)
        self.assertEqual(window.tint_slider.value(), 70)
        window.tint_slider.setValue(33)
        self.assertEqual(seen, [33])  # whole percent (the user, 2026-12-07: 5% steps were too coarse)
        self.assertEqual(window.tint_label.text(), '33%')

    def test_the_tint_strength_goes_by_1_percent_with_its_buttons_and_keys(self):
        from PySide6.QtWidgets import QAbstractSlider

        from turbohud.core.styles import TINT_STEP

        window = self.window(tint_strength=70)
        seen = []
        window.tint_changed.connect(seen.append)
        window.tint_buttons[1].click()
        window.tint_buttons[-1].click()
        window.tint_buttons[-1].click()
        self.assertEqual(seen, [71, 70, 69])
        self.assertEqual(window.tint_label.text(), '69%')
        window.tint_slider.triggerAction(QAbstractSlider.SliderSingleStepAdd)  # an arrow key
        window.tint_slider.triggerAction(
            QAbstractSlider.SliderPageStepAdd
        )  # Page Up, a click beside the handle
        self.assertEqual(seen[-2:], [70, 70 + TINT_STEP])
        window.tint_slider.setValue(100)
        window.tint_buttons[1].click()  # at the end: nothing more
        self.assertEqual(window.tint_slider.value(), 100)

    OPTIONS = (
        ('mph', 'Speed in mph', False, 'tip'),
        ('sector_bars', 'Sector bars in My laps', True, 'tip'),
    )

    def test_the_options_show_and_say_which_changed(self):
        window = self.window(options=self.OPTIONS)
        self.assertEqual(
            {key: box.isChecked() for key, box in window.options.items()}, {'mph': False, 'sector_bars': True}
        )
        got = []
        window.option_changed.connect(lambda *change: got.append(change))
        window.options['mph'].click()
        self.assertEqual(got, [('mph', True)])
        window.set_option('sector_bars', False)  # changed in the menu: nothing to say back
        self.assertEqual(got, [('mph', True)])
        self.assertFalse(window.options['sector_bars'].isChecked())
        window.set_option('radar_cone', True)  # not listed: nothing happens

    # Reported by the user on 2026-11-20: "Class" read as the same switch as "Classes in the standings".
    CLASS_OPTIONS = (
        ('classes', 'Classes in the standings', False, 'tip'),
        ('column_flag', 'Flag', True, 'flag tip'),
        ('column_class', 'Class code', True, 'class tip'),
        ('column_overall', 'Overall place', False, 'overall tip'),
    )

    def test_the_class_columns_are_greyed_out_without_classes_keeping_their_ticks(self):
        from turbohud.overlay.settings_window import NEEDS_TIP

        window = self.window(options=self.CLASS_OPTIONS)
        for key in ('column_class', 'column_overall'):
            self.assertFalse(window.options[key].isEnabled())
            self.assertEqual(window.options[key].toolTip(), NEEDS_TIP)
        self.assertTrue(window.options['column_class'].isChecked())  # kept for when classes come on
        self.assertTrue(window.options['column_flag'].isEnabled())  # needs nothing
        window.options['classes'].click()
        self.assertTrue(window.options['column_class'].isEnabled())
        self.assertEqual(window.options['column_class'].toolTip(), 'class tip')
        self.assertTrue(window.options['column_class'].isChecked())

    def test_classes_turned_off_elsewhere_greys_them_out_too(self):
        options = (('classes', 'Classes in the standings', True, 'tip'), *self.CLASS_OPTIONS[1:])
        window = self.window(options=options)
        self.assertTrue(window.options['column_overall'].isEnabled())
        got = []
        window.option_changed.connect(lambda *change: got.append(change))
        window.set_option('classes', False)  # from the icon's menu
        self.assertFalse(window.options['column_overall'].isEnabled())
        self.assertEqual(got, [])

    # Asked for by the user on 2026-12-04: the Standings' narrow view and its own columns.
    NARROW_OPTIONS = (
        *CLASS_OPTIONS,
        ('standings_narrow', 'Narrow view (Ctrl+Shift+S)', False, 'narrow tip'),
        ('narrow_flag', 'Flag', False, 'tip'),
        ('narrow_gap', 'Gap', True, 'tip'),
        ('narrow_class', 'Class code', True, 'tip'),
    )

    def test_the_narrow_view_has_a_row_of_columns_below_the_usual_ones(self):
        from PySide6.QtWidgets import QApplication

        from turbohud.overlay.settings_window import NEEDS_TIP

        window = self.window(options=self.NARROW_OPTIONS)
        sections = window.tabs.widget(
            [window.tabs.tabText(i) for i in range(window.tabs.count())].index('Sections')
        )
        window.tabs.setCurrentWidget(sections)
        window.show()
        QApplication.processEvents()

        def place(key):
            spot = window.options[key].mapTo(window, window.options[key].rect().topLeft())
            return spot.x(), spot.y()

        # Each row of ticks under its label (2026-12-09: a column of its own for the labels left a wide gap).
        self.assertLess(place('column_flag')[1], place('standings_narrow')[1])
        self.assertLess(place('standings_narrow')[1], place('narrow_flag')[1])  # its tick over its row
        self.assertEqual(place('standings_narrow')[0], place('narrow_flag')[0])
        self.assertEqual(place('narrow_flag')[1], place('narrow_gap')[1])
        self.assertLess(place('narrow_flag')[0], place('narrow_gap')[0])
        self.assertTrue(window.options['narrow_gap'].isChecked())
        self.assertFalse(window.options['narrow_class'].isEnabled())  # needs classes, as Class code does
        self.assertEqual(window.options['narrow_class'].toolTip(), NEEDS_TIP)
        got = []
        window.option_changed.connect(lambda *change: got.append(change))
        window.options['standings_narrow'].click()
        window.options['narrow_flag'].click()
        self.assertEqual(got, [('standings_narrow', True), ('narrow_flag', True)])
        window.set_option('standings_narrow', False)  # from the key: shown, nothing said back
        self.assertFalse(window.options['standings_narrow'].isChecked())
        self.assertEqual(len(got), 2)

    def test_a_controller_button_for_the_narrow_view(self):
        from PySide6.QtCore import Qt

        from turbohud.overlay.settings_window import BUTTON_SET, BUTTON_WAITING

        self.assertFalse(hasattr(self.window(options=self.NARROW_OPTIONS), 'narrow_button'))  # none is read
        window = self.window(options=self.NARROW_OPTIONS, narrow_button='')
        wanted, cleared = [], []
        window.narrow_button_wanted.connect(wanted.append)
        window.narrow_button_cleared.connect(lambda: cleared.append(True))
        self.assertEqual(window.narrow_button.text(), 'None')
        self.assertFalse(window.narrow_button_clear.isEnabled())
        window.narrow_button_set.click()
        self.assertEqual((wanted, window.narrow_button_set.text()), ([True], BUTTON_WAITING))
        window.show_narrow_button('LB')  # pressed on the controller
        self.assertEqual((window.narrow_button.text(), window.narrow_button_set.text()), ('LB', BUTTON_SET))
        self.assertEqual(wanted, [True])  # nothing said back
        window.narrow_button_set.click()
        window.narrow_button_set.click()  # clicked again: no longer
        self.assertEqual((wanted, window.narrow_button_set.text()), ([True, True, False], BUTTON_SET))
        window.narrow_button_set.click()
        self.press_key(window.narrow_button_set, Qt.Key_Escape)  # so does Escape
        self.assertEqual((wanted[3:], window.narrow_button_set.text()), ([True, False], BUTTON_SET))
        window.narrow_button_clear.click()
        self.assertEqual(cleared, [True])

    def test_a_key_and_a_controller_button_for_the_names(self):
        from PySide6.QtCore import Qt

        options = (('car_names', 'Names above the cars', False, 'tip'),)
        self.assertIsNone(getattr(self.window(options=options), 'names_key', None))  # none offered
        window = self.window(options=options, names_key='', names_button='LB')
        keys, cleared, wanted = [], [], []
        window.names_key_caught.connect(keys.append)
        window.names_key_cleared.connect(lambda: cleared.append(True))
        window.names_button_wanted.connect(wanted.append)
        shown, choose, clear = window.names_key
        self.assertEqual((shown.text(), clear.isEnabled()), ('None', False))
        choose.click()
        self.press_key(choose, Qt.Key_Escape, code=27)  # Escape: no choice
        self.assertEqual(keys, [])
        choose.click()
        self.press_key(choose, Qt.Key_Shift, code=16)  # a modifier alone: no choice
        self.press_key(choose, Qt.Key_N, code=78)
        self.assertEqual(keys, ['vk:78:N'])
        window.show_names_key('N')
        self.assertEqual((shown.text(), clear.isEnabled()), ('N', True))
        clear.click()
        self.assertEqual(cleared, [True])
        button_shown, button_choose, _button_clear = window.names_button
        self.assertEqual(button_shown.text(), 'LB')
        button_choose.click()
        self.assertEqual(wanted, [True])
        self.press_key(button_choose, Qt.Key_Escape)
        self.assertEqual((wanted, button_shown.text()), ([True, False], 'LB'))

    def press_key(self, button, key, scan=0, code=0, shift=False):
        from PySide6.QtCore import QEvent, Qt
        from PySide6.QtGui import QKeyEvent

        modifiers = Qt.ShiftModifier if shift else Qt.NoModifier
        self.app.sendEvent(button, QKeyEvent(QEvent.KeyPress, key, modifiers, scan, code, 0, ''))

    def test_tsus_camera_for_spectating_and_for_recordings(self):
        # Asked for by the user on 2026-12-19: 0 to 9 or Shift+0 to 9, chosen by pressing it.
        from PySide6.QtCore import Qt

        from turbohud.overlay.settings_window import BUTTON_SET, CAMERA_WAITING

        self.assertFalse(hasattr(self.window(reads_per_second=10), 'camera_keys'))  # no key can be pressed
        self.assertFalse(hasattr(self.window(), 'whole_pitch'))
        window = self.window(cameras=('none', 'shift+5', '0'))
        # The user, 2026-12-24: what to set in TSU to see the whole pitch, said under the Soccer camera.
        for value in ('Distance 125', 'Angle 70', 'Field of view 55'):
            self.assertIn(value, window.whole_pitch.text())
        got = []
        window.camera_chosen.connect(lambda *choice: got.append(choice))
        chosen, choose, clear = window.camera_keys['spectating']
        self.assertEqual((chosen.text(), clear.isEnabled()), ('None', False))
        self.assertEqual(window.camera_keys['recording'][0].text(), 'Shift+5')
        for said in ('number row', 'not the number pad', 'Ctrl+Shift'):  # asked for by the user on 2026-12-19
            self.assertIn(said, choose.toolTip())
        self.press_key(choose, Qt.Key_7)  # not waiting: nothing
        choose.click()
        self.assertEqual(choose.text(), CAMERA_WAITING)
        self.press_key(choose, Qt.Key_A)  # no camera key: still waiting
        self.assertEqual((got, choose.isChecked()), ([], True))
        self.press_key(choose, Qt.Key_7, shift=True)
        self.assertEqual((got, chosen.text()), ([('spectating', 'shift+7')], 'Shift+7'))
        self.assertEqual(choose.text(), BUTTON_SET)
        choose.click()
        self.press_key(choose, Qt.Key_Escape)  # kept as it was
        self.assertEqual((len(got), choose.isChecked(), chosen.text()), (1, False, 'Shift+7'))
        clear.click()
        self.assertEqual((got[-1], chosen.text()), (('spectating', 'none'), 'None'))

    def test_the_controllers_rumble(self):
        # Asked for by the user on 2026-12-20.
        self.assertFalse(hasattr(self.window(reads_per_second=10), 'rumble_slider'))  # no library for it
        window = self.window(options=[('rumble', 'Rumble', False, '')], rumble_strength=60)
        got = []
        window.rumble_changed.connect(got.append)
        window.rumble_tried.connect(lambda: got.append('try'))
        self.assertFalse(window.rumble_try.isEnabled())  # off: nothing to try
        window.set_option('rumble', True)
        self.assertTrue(window.options['rumble'].isChecked())
        window.rumble_try.click()
        window.rumble_slider.setValue(80)
        self.assertEqual((got, window.rumble_label.text()), (['try', 80], '80%'))

    def test_a_camera_key_goes_by_its_place_on_the_keyboard(self):
        # Shift+5 is % to Qt on a US keyboard; plain 5 is ( on a French one.
        from PySide6.QtCore import QEvent, Qt
        from PySide6.QtGui import QKeyEvent

        from turbohud.overlay.settings_window import camera_key

        def event(key, modifiers, scan=0, code=0):
            return QKeyEvent(QEvent.KeyPress, key, modifiers, scan, code, 0, '')

        self.assertEqual(camera_key(event(Qt.Key_Percent, Qt.ShiftModifier, scan=0x06), 'win32'), 'shift+5')
        self.assertEqual(camera_key(event(Qt.Key_ParenLeft, Qt.NoModifier, scan=0x06), 'win32'), '5')
        self.assertEqual(camera_key(event(Qt.Key_0, Qt.NoModifier, scan=0x0B), 'win32'), '0')
        self.assertEqual(camera_key(event(Qt.Key_Percent, Qt.ShiftModifier, code=0x17), 'darwin'), 'shift+5')
        self.assertIsNone(camera_key(event(Qt.Key_5, Qt.ControlModifier, scan=0x06), 'win32'))
        both = Qt.ControlModifier | Qt.ShiftModifier  # TurboHUD's own: the layout presets
        self.assertIsNone(camera_key(event(Qt.Key_Percent, both, scan=0x06), 'win32'))
        self.assertIsNone(camera_key(event(Qt.Key_5, Qt.KeypadModifier, scan=0x4C), 'win32'))

    def test_the_class_columns_say_what_they_show(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from turbohud.app import LAP_COLUMN_OPTIONS

        labels = {column: label for column, label, _tip in LAP_COLUMN_OPTIONS}
        self.assertEqual((labels['class'], labels['overall']), ('Class code', 'Overall place'))

    def test_the_radar_cameras_are_a_choice_of_two(self):
        # Asked for by the user on 2026-11-15: the radar in third person too, not only "CAM 5".
        options = (('radar_cockpit_only', 'Radar in every camera', True, 'tip'),)
        window = self.window(options=options)
        buttons = window.camera_buttons
        self.assertEqual((buttons[True].text(), buttons[False].text()), ('Cockpit cameras', 'Every camera'))
        self.assertTrue(buttons[True].isChecked())
        self.assertNotIn('radar_cockpit_only', window.options)  # buttons, not a tick box
        got = []
        window.option_changed.connect(lambda *change: got.append(change))
        buttons[False].click()
        self.assertEqual(got, [('radar_cockpit_only', False)])
        self.assertEqual((buttons[True].isChecked(), buttons[False].isChecked()), (False, True))
        window.set_option('radar_cockpit_only', True)  # changed in the menu: shown, nothing said back
        self.assertTrue(buttons[True].isChecked())
        self.assertEqual(len(got), 1)

    def test_the_options_come_under_headings(self):
        from PySide6.QtWidgets import QLabel

        options = (
            ('mph', 'Speed in mph', False, 'tip'),
            ('clan_tags', 'Clan tags in the standings', True, 'tip'),
            ('column_flag', 'Flag', True, 'tip'),
            ('yellow_flags', 'Yellow flags', True, 'tip'),
            ('something_new', 'Something new', True, 'tip'),  # not placed: under More
        )
        window = self.window(options=options, reads_per_second=10)
        headings = [label.text() for label in window.findChildren(QLabel) if '<small>' in label.text()]
        # Each section's options under its name (2026-12-09: a block for its card in move mode).
        for heading in (
            'TEXT COLOURS',
            'STANDINGS',
            'RADAR',
            'YELLOW FLAG',
            'BLUE FLAG',
            'READING THE RACE',
            'MORE',
        ):
            self.assertTrue(any(heading in text for text in headings), heading)
        tabs = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        self.assertEqual(tabs, ['Look', 'Colours', 'Sections', 'General'])
        self.assertEqual(set(window.options), {key for key, *_rest in options})

    # Asked for by drivers on 2026-11-28: TurboHUD closed once TSU closes.
    def test_quit_with_tsu_is_in_the_general_tab_under_its_heading(self):
        from PySide6.QtWidgets import QLabel

        window = self.window(options=(('quit_with_tsu', 'Quit TurboHUD when TSU quits', False, 'tip'),))
        tabs = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        general = window.tabs.widget(tabs.index('General'))
        self.assertIs(window.options['quit_with_tsu'].parent(), general)
        headings = [label.text() for label in general.findChildren(QLabel) if '<small>' in label.text()]
        self.assertTrue(any('STARTING AND QUITTING' in text for text in headings), headings)
        self.assertFalse(any('MORE' in text for text in headings))  # not one of the rest
        got = []
        window.option_changed.connect(lambda key, on: got.append((key, on)))
        window.options['quit_with_tsu'].click()
        self.assertEqual(got, [('quit_with_tsu', True)])

    # Asked for by the user on 2026-12-11: on the Mac, a way to the Accessibility permission the keys need.
    def test_the_mac_has_accessibility_settings_under_the_options_that_press_keys(self):
        from turbohud.overlay.settings_window import KEY_ACCESS_BUTTON, SettingsWindow
        from turbohud.overlay.window import window_flags

        class MacNative(FakeNative):
            def __init__(self, given):
                self.given = given

            def key_access(self):
                return self.given

            def show_key_access(self):
                pass

        options = (('hide_tsu_hud', "Hide TSU's own HUD", True, 'tip'),)
        window = SettingsWindow(MacNative(False), window_flags(), Theme(), options=options)
        self.assertEqual(window.key_access_button.text(), KEY_ACCESS_BUTTON)
        self.assertEqual(window.key_access_state.text(), 'Keys for TSU: not allowed yet')
        tabs = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        general = window.tabs.widget(tabs.index('General'))
        self.assertTrue(general.isAncestorOf(window.key_access_button))
        asked = []
        window.key_access_requested.connect(lambda: asked.append(1))
        window.key_access_button.click()
        self.assertEqual(asked, [1])
        given = SettingsWindow(MacNative(True), window_flags(), Theme(), options=options)
        self.assertEqual(given.key_access_state.text(), 'Keys for TSU: allowed')
        # Not without an option that presses keys, nor on a system that cannot open the settings.
        quit_only = (('quit_with_tsu', 'Quit TurboHUD when TSU quits', False, 'tip'),)
        self.assertFalse(
            hasattr(
                SettingsWindow(MacNative(False), window_flags(), Theme(), options=quit_only),
                'key_access_button',
            )
        )
        self.assertFalse(hasattr(self.window(options=options), 'key_access_button'))

    # Asked for by the user on 2026-12-06: the HUD hidden after Alt+Tab, first of TurboHUD's own options.
    def test_hide_behind_is_first_under_turbohud_in_the_race_tab(self):
        options = (
            ('quit_with_tsu', 'Quit TurboHUD when TSU quits', False, 'tip'),
            ('hide_behind', 'Hide the HUD when TSU is not in front', True, 'tip'),
        )
        window = self.window(options=options)
        tabs = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        general = window.tabs.widget(tabs.index('General'))
        self.assertIs(window.options['hide_behind'].parent(), general)
        layout = general.layout()
        places = {key: layout.indexOf(box) for key, box in window.options.items()}
        self.assertLess(places['hide_behind'], places['quit_with_tsu'])
        got = []
        window.option_changed.connect(lambda key, on: got.append((key, on)))
        window.options['hide_behind'].click()
        self.assertEqual(got, [('hide_behind', False)])

    # Asked for by a player on 2026-12-06: the Watched driver banner at once, like TSU's replays.
    def test_watched_at_once_is_in_the_sections_tab(self):
        window = self.window(options=(('watched_at_once', 'Show the watched driver at once', False, 'tip'),))
        tabs = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        self.assertTrue(
            window.tabs.widget(tabs.index('Sections')).isAncestorOf(window.options['watched_at_once'])
        )
        self.assertTrue(window.section_options['watched'][1].isAncestorOf(window.options['watched_at_once']))
        got = []
        window.option_changed.connect(lambda key, on: got.append((key, on)))
        window.options['watched_at_once'].click()
        self.assertEqual(got, [('watched_at_once', True)])

    # Asked for by the user on 2026-12-06: the Cockpit Vehicle status's gauges one under another.
    def test_gauges_stacked_is_in_the_sections_tab(self):
        window = self.window(
            options=(('gauges_stacked', 'Vehicle status gauges one under another', False, 'tip'),)
        )
        tabs = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        self.assertTrue(
            window.tabs.widget(tabs.index('Sections')).isAncestorOf(window.options['gauges_stacked'])
        )
        # In Vehicle status's block, which move mode's panel puts on that section's card.
        self.assertTrue(window.section_options['carstatus'][1].isAncestorOf(window.options['gauges_stacked']))

    def test_colour_blind_off_all_or_chosen_sections(self):
        # Asked for by the user on 2026-11-21: for every section or the ones chosen.
        sections = [('fuel', 'Fuel'), ('radar', 'Radar'), ('times', 'My laps')]
        window = self.window(colours=('off', ('fuel',), sections))
        got = []
        window.colour_blind_changed.connect(lambda mode, chosen: got.append((mode, chosen)))
        self.assertIn('Colours', [window.tabs.tabText(i) for i in range(window.tabs.count())])
        self.assertNotIn('blueflag', window.colour_boxes)  # the app leaves the flags out
        self.assertTrue(window.colour_ticks.isHidden())  # there only with Chosen sections
        window.colour_buttons['all'].click()
        self.assertTrue(window.colour_ticks.isHidden())
        self.assertEqual(got[-1], ('all', ('fuel',)))
        window.colour_buttons['chosen'].click()
        self.assertFalse(window.colour_ticks.isHidden())
        window.colour_boxes['radar'].setChecked(True)
        self.assertEqual(got[-1], ('chosen', ('fuel', 'radar')))
        window.colour_buttons['off'].click()
        self.assertEqual(got[-1], ('off', ('fuel', 'radar')))  # the ticks kept for next time
        self.assertTrue(window.colour_ticks.isHidden())

    def test_the_general_tab_has_a_heading_for_each_kind_of_option(self):
        # The user, 2026-12-24: 13 ticks of every kind stood under one heading.
        from PySide6.QtWidgets import QLabel

        from turbohud.overlay.settings_window import GENERAL_HEADINGS, GROUPS

        keys = [key for group in GENERAL_HEADINGS for key in GROUPS[group]]
        window = self.window(
            options=[(key, key, False, 'tip') for key in reversed(keys)],
            reads_per_second=10,
            names_key='',
            names_button='',
            cameras=('shift+5', 'shift+5', '0'),
            rumble_strength=50,
        )
        tabs = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        column = window.tabs.widget(tabs.index('General')).layout()
        found, heading = {}, None
        for index in range(column.count()):
            item = column.itemAt(index)
            widget = item.widget()
            if isinstance(widget, QLabel) and '<small>' in widget.text():
                heading = widget.text().removeprefix('<small><b>').removesuffix('</b></small>')
                found[heading] = []
            elif widget is not None:
                grid = widget.layout()  # the camera keys, in one widget
                found[heading].append(widget.text() if grid is None else grid.itemAt(0).widget().text())
            elif item.layout() is not None:
                grid = item.layout()
                found[heading].append(grid.itemAt(0).widget().text())
        self.assertEqual(
            list(found),
            [
                'TURBOHUD',
                'NAMES ABOVE THE CARS',
                'WHILE WATCHING',
                'SOCCER',
                'CONTROLLER',
                'MESSAGES',
                'STARTING AND QUITTING',
                'READING THE RACE',
            ],
        )
        self.assertEqual(
            found['WHILE WATCHING'][:4],
            ['camera_control', 'auto_director', 'click_to_watch', 'Spectating camera:'],
        )
        self.assertEqual(found['SOCCER'], ['ball_arrow', 'pitch_see_through'])
        self.assertEqual(found['TURBOHUD'], ['hide_behind', 'hide_tsu_hud', 'grid', 'mph'])
        self.assertEqual(set(window.camera_keys), {'spectating', 'recording', 'soccer'})
        # The cameras alone still have their headings.
        self.assertEqual(self.window(cameras=('0', '1', '2')).camera_keys['soccer'][0].text(), '2')

    def test_legacy_colours_in_the_colours_tab(self):
        from PySide6.QtWidgets import QLabel

        options = (('legacy_colours', 'TSU Legacy colours', False, 'tip'),)
        window = self.window(options=options)
        got = []
        window.option_changed.connect(lambda key, on: got.append((key, on)))
        window.options['legacy_colours'].setChecked(True)
        self.assertEqual(got, [('legacy_colours', True)])
        colours = window.tabs.widget(
            [window.tabs.tabText(i) for i in range(window.tabs.count())].index('Colours')
        )
        names = [label.text() for label in colours.findChildren(QLabel)]
        self.assertTrue({'Health', 'Tires', 'Fuel'} <= set(names))  # TSU's colours shown

    def test_it_stays_compact_with_every_option(self):
        options = [(f'k{n}', f'Option {n}', True, 'tip') for n in range(4)]
        options += [(f'column_{c}', c, True, 'tip') for c in ('flag', 'lap', 'tyre', 'best', 'current')]
        options += [('standings_narrow', 'Narrow view', False, 'tip')]
        options += [(f'narrow_{c}', c, True, 'tip') for c in ('flag', 'lap', 'tyre', 'best', 'current')]
        window = self.window(options=options, reads_per_second=10)
        # Rows 6 px apart, not the columns' 24 (a layout inside another takes on its spacing).
        self.assertLess(window.sizeHint().height(), 480)

    def test_the_class_sheet_opens_beside_it_and_lists_every_class(self):
        from PySide6.QtWidgets import QLabel, QPushButton

        from turbohud.core.class_registry import CLASSES

        window = self.window()
        button = next(b for b in window.findChildren(QPushButton) if b.text() == 'Car classes')
        button.click()
        sheet = window.class_sheet
        self.assertTrue(sheet.isVisible())
        text = ''.join(label.text() for label in sheet.findChildren(QLabel))
        self.assertTrue(all(f'<b>{c.code}</b>' in text for c in CLASSES))
        self.assertIn('#2586CC', text)  # GT's colour
        button.click()
        self.assertIs(window.class_sheet, sheet)  # the same one again
        sheet.close_window()
        self.assertFalse(sheet.isVisible())

    def test_about_asks_for_the_about_window(self):
        from PySide6.QtWidgets import QPushButton

        window = self.window()
        got = []
        window.about_requested.connect(lambda: got.append(True))
        next(b for b in window.findChildren(QPushButton) if b.text() == 'About').click()
        self.assertEqual(got, [True])

    def test_without_options_there_are_none(self):
        self.assertEqual(self.window().options, {})

    def test_the_warning_times_show_and_say_when_they_change(self):
        window = self.window(blue_seconds=3.0, radar_seconds=0.8)
        self.assertEqual((window.blue_seconds.value(), window.radar_seconds.value()), (3.0, 0.8))
        blue, radar = [], []
        window.blue_seconds_changed.connect(blue.append)
        window.radar_seconds_changed.connect(radar.append)
        window.blue_seconds.stepUp()
        window.radar_seconds.stepUp()
        self.assertEqual(blue, [3.5])
        self.assertAlmostEqual(radar[0], 0.9)
        window.blue_seconds.setValue(99)
        self.assertEqual(blue[-1], 10.0)

    def test_the_reads_show_the_chosen_rate_and_say_when_it_changes(self):
        window = self.window(reads_per_second=10)
        self.assertEqual([reads for reads, b in window.read_buttons.items() if b.isChecked()], [10])
        chosen = []
        window.reads_changed.connect(chosen.append)
        window.read_buttons[5].click()
        self.assertEqual(chosen, [5])
        self.assertEqual([reads for reads, b in window.read_buttons.items() if b.isChecked()], [5])

    def test_the_chosen_rate_can_be_seen(self):
        from PySide6.QtGui import QColor

        from turbohud.overlay.settings_window import CHOSEN_RING

        window = self.window(reads_per_second=10)
        window.show()
        self.addCleanup(window.close)

        def fill(button):
            return button.grab().toImage().pixelColor(button.width() // 2, 4)

        self.assertEqual(fill(window.read_buttons[10]), QColor(*CHOSEN_RING))
        self.assertNotEqual(fill(window.read_buttons[20]), QColor(*CHOSEN_RING))

    def test_without_a_live_race_there_is_no_choice_of_reads(self):
        self.assertEqual(self.window().read_buttons, {})

    def press(self, window, button):
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent

        event = QMouseEvent(
            QMouseEvent.MouseButtonPress, QPointF(5, 5), QPointF(5, 5), button, button, Qt.NoModifier
        )
        window.mousePressEvent(event)

    def test_it_moves_when_dragged_by_its_background(self):
        from unittest import mock

        from PySide6.QtCore import Qt

        window = self.window()
        handle = mock.Mock()
        with mock.patch.object(window, 'windowHandle', return_value=handle):
            self.press(window, Qt.RightButton)
            handle.startSystemMove.assert_not_called()
            self.press(window, Qt.LeftButton)
        handle.startSystemMove.assert_called_once()

    def test_a_swatch_changes_that_colour_only(self):
        window = self.window()
        got = []
        window.theme_changed.connect(got.append)
        cyan = next(b for b in window.swatches['text_color'] if b.color == '#5ec8ff')
        cyan.click()
        self.assertEqual(got[-1].text_color, '#5ec8ff')
        self.assertEqual(got[-1].accent_color, Theme().accent_color)
        self.assertTrue(cyan.chosen)

    def test_reset_brings_the_default_colours_back(self):
        window = self.window(Theme(text_color='#ff8fd0', outline_color='#00000000', scale=1.2))
        got = []
        window.theme_changed.connect(got.append)
        window.reset()
        self.assertEqual(
            (got[-1].text_color, got[-1].outline_color), (Theme().text_color, Theme().outline_color)
        )
        self.assertEqual(got[-1].scale, 1.2)  # the scale is not a colour

    # Reported by the user on 2026-11-28: with a light desktop theme the white tick sat on a light box.
    def test_every_tick_box_is_dark_inside_so_its_white_tick_shows(self):
        from PySide6.QtGui import QColor, QPalette
        from PySide6.QtWidgets import QApplication, QCheckBox

        app = QApplication.instance()
        self.addCleanup(app.setPalette, app.palette())
        light = QPalette(app.palette())  # a light desktop theme, as GTK's on the user's Linux
        light.setColor(QPalette.Base, QColor('#ffffff'))
        app.setPalette(light)

        window = self.window(options=self.OPTIONS, colours=('chosen', (), [('fuel', 'Fuel')]))
        boxes = window.findChildren(QCheckBox)
        self.assertGreaterEqual(len(boxes), 3)
        for box in boxes:
            self.assertLess(box.palette().color(QPalette.Base).lightness(), 60, box.text())

    def test_bigger_and_smaller_ask_for_a_factor(self):
        from PySide6.QtWidgets import QPushButton

        window = self.window()
        got = []
        window.resize_requested.connect(got.append)
        for button in window.findChildren(QPushButton):
            if button.text() in ('Bigger', 'Smaller'):
                button.click()
        self.assertEqual(sorted(round(f, 3) for f in got), [0.909, 1.1])

    # Reported by the user on 2026-11-28: on Linux the Look and Sections tabs' buttons and number
    # boxes were see-through, their dark text on the window's navy, unlike Close beneath the tabs.
    def test_the_tabs_buttons_and_boxes_have_a_face_as_close_does(self):
        from PySide6.QtWidgets import QDoubleSpinBox, QPushButton

        from turbohud.overlay.settings_window import Swatch

        window = self.window(options=(('radar_cockpit_only', 'Radar', True, 'tip'),))
        window.show()
        self.addCleanup(window.close)
        plain = [
            widget
            for widget in [*window.findChildren(QPushButton), *window.findChildren(QDoubleSpinBox)]
            if not isinstance(widget, Swatch) and widget.styleSheet() == ''  # the system's own look
        ]
        seen = set()
        for tab in (0, 1, 2):  # Look, Colours, Sections
            window.tabs.setCurrentIndex(tab)
            self.app.processEvents()
            image = window.grab().toImage()
            for widget in (widget for widget in plain if widget.isVisible()):
                # Inside the face beside the text: never the window's own navy (paintEvent).
                spot = widget.mapTo(window, widget.rect().center())
                spot.setX(widget.mapTo(window, widget.rect().topLeft()).x() + 4)
                colour = image.pixelColor(spot)
                self.assertNotEqual((colour.red(), colour.green(), colour.blue()), (15, 30, 55), widget)
                seen.add(widget.text() if isinstance(widget, QPushButton) else 'seconds')
        self.assertLessEqual({'Reset colours', 'Smaller', 'Bigger', 'Close', 'seconds'}, seen)


class ColumnTests(unittest.TestCase):
    def test_the_sheet_has_every_category_once_and_in_order(self):
        from turbohud.core.class_registry import CATEGORIES, sheet_columns

        columns = sheet_columns()
        self.assertLessEqual(len(columns), 5)
        self.assertEqual([category for groups in columns for category, _classes in groups], list(CATEGORIES))
