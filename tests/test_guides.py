"""The players' guides stay in step with the app (asked for by the user on 2026-11-15).

QUICK_START.md and USER_GUIDE.md ship in every download (tools/build_app.py, GUIDES). These tests
collect what the player sees from the app itself: the sections, the tray menu, the move-mode panel's
and the settings window's buttons and labels, the options and the shortcuts. A name the app shows that
a guide does not mention fails here, so a new or renamed part of the UI needs its guide line in the
same branch."""

import importlib.util
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from turbohud.core.hud import CLOCK_SECTIONS, PANEL_CATEGORIES, RACE_SECTIONS, help_lines
from turbohud.core.simple import SECTIONS

QUICK_START = ROOT / 'QUICK_START.md'
USER_GUIDE = ROOT / 'USER_GUIDE.md'
SHORTCUTS = ('Ctrl+Shift+L', 'Ctrl+Shift+F12', 'Ctrl+Shift+0', 'Ctrl+Shift+9', 'Ctrl+Shift+S', 'Ctrl+Shift+Q')
COMMANDS = (
    '--toggle',
    '--move',
    '--lock',
    '--settings',
    '--preset',
    '--standings',
    '--quit',
    '--launch-option',
    '--install',
    '--uninstall',
)
_TAG = re.compile(r'<[^>]+>')
_ACTION = re.compile(r"""(?:QAction\(|addMenu\()\s*'((?:[^'\\]|\\.)+)'""")


def plain(text):
    """Text as compared: no Markdown or HTML marks, one space for any run of them, any case, and
    '...' for the ellipsis character."""
    text = _TAG.sub('', text).replace('…', '...').replace('**', '').replace('`', '')
    return ' '.join(text.split()).lower()


def label(text):
    """A widget's text as a name to look for, or None for what is no name (a symbol, a number,
    a window title)."""
    text = plain(text).replace('&&', '&').rstrip(':').strip()  # a button's && is shown as &
    if len(text) <= 1 or text.isdigit() or text.startswith('turbohud - '):
        return None
    return text


def section_labels():
    return sorted({section.label for section in RACE_SECTIONS + CLOCK_SECTIONS})


def tray_labels():
    """Every item of the tray icon's menu, read from app.py (the menu is built inside run())."""
    source = (ROOT / 'turbohud' / 'app.py').read_text(encoding='utf-8')
    return sorted({found.replace("\\'", "'") for found in _ACTION.findall(source)})


class GuideTestCase(unittest.TestCase):
    def assertMentions(self, path, names):
        text = plain(path.read_text(encoding='utf-8'))
        missing = [name for name in names if plain(name) not in text]
        self.assertEqual(missing, [], f'{path.name} does not mention these; add them to it')


class BothGuidesTests(GuideTestCase):
    def test_every_section_is_in_both(self):
        for guide in (QUICK_START, USER_GUIDE):
            self.assertMentions(guide, section_labels())

    def test_every_shortcut_is_in_both(self):
        for guide in (QUICK_START, USER_GUIDE):
            self.assertMentions(guide, SHORTCUTS)


class UserGuideTests(GuideTestCase):
    def test_every_panel_heading(self):
        self.assertMentions(USER_GUIDE, [heading for heading, _names in PANEL_CATEGORIES])

    def test_the_monitor_choice(self):
        from turbohud.overlay.layouts_window import SCREEN_LABEL

        self.assertMentions(USER_GUIDE, [SCREEN_LABEL])
        self.assertMentions(QUICK_START, [SCREEN_LABEL])

    def test_the_controller_button(self):
        from turbohud.overlay.settings_window import BUTTON_CLEAR, BUTTON_LABEL, BUTTON_SET

        self.assertMentions(USER_GUIDE, [BUTTON_LABEL, BUTTON_SET, BUTTON_CLEAR])

    def test_every_tray_menu_item(self):
        labels = tray_labels()
        self.assertIn('Quit TurboHUD', labels)  # the reading of app.py still finds the menu
        self.assertMentions(USER_GUIDE, labels)

    def test_installing_and_the_start_options(self):
        from turbohud.app import (
            INSTALL_LABEL,
            REPORT_LABEL,
            REPORT_OPEN,
            START_AT_LOGIN_LABEL,
            START_MESSAGE_LABEL,
            UNINSTALL_LABEL,
        )
        from turbohud.overlay.install_window import REMOVE_CHOICES

        self.assertMentions(
            USER_GUIDE,
            [
                INSTALL_LABEL,
                UNINSTALL_LABEL,
                *(label for _part, label, _about in REMOVE_CHOICES),
                START_AT_LOGIN_LABEL,
                START_MESSAGE_LABEL,
            ],
        )
        self.assertMentions(QUICK_START, [INSTALL_LABEL])
        for guide in (QUICK_START, USER_GUIDE):
            self.assertMentions(guide, [REPORT_LABEL, REPORT_OPEN])

    def test_the_files_in_a_layout_file(self):
        from turbohud.overlay.dialogs import PACK_FONTS, PACK_IMAGES

        self.assertMentions(USER_GUIDE, [PACK_IMAGES, PACK_FONTS])

    def test_every_lap_times_column(self):
        from turbohud.app import LAP_COLUMN_OPTIONS

        self.assertMentions(USER_GUIDE, [text for _column, text, _tip in LAP_COLUMN_OPTIONS])

    def test_every_linux_command(self):
        self.assertMentions(USER_GUIDE, COMMANDS)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class UserGuideWindowTests(GuideTestCase):
    """The move-mode panel and the settings window as the app makes them, offscreen."""

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    class Native:
        name = 'test'

        def raise_window(self, widget):
            return 'shown'

    def names(self, window, leave_out=()):
        from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton

        self.addCleanup(window.close)
        texts = [w.text() for kind in (QPushButton, QLabel, QCheckBox) for w in window.findChildren(kind)]
        left_out = {plain(text) for text in leave_out}
        found = {label(text) for text in texts if plain(text) not in left_out}
        return sorted(found - {None})

    def test_every_move_panel_button_and_column(self):
        from PySide6.QtWidgets import QLabel
        from shiboken6 import delete

        from turbohud.core.hud import IMAGE_SECTIONS
        from turbohud.overlay.window import NO_IMAGES, THEME_NOTE, MovePanel

        panel = MovePanel(self.Native(), RACE_SECTIONS + IMAGE_SECTIONS, True)
        self.addCleanup(delete, panel)  # not only closed: its wheel filter on the app slowed each later test
        self.addCleanup(panel.layouts.close)
        # Left out: the help, each section's line on what it shows beside its options, the Theme and Images pages' notes, the free
        # images' names (in no list), and what the
        # setup's questions and the tutorial explain in their own words (not the questions and the answers' names).
        said = [
            text
            for text in panel.setup.findChildren(QLabel)
            if text.property('menu_role') not in ('setup_title', 'card_title')
        ]
        names = self.names(
            panel,
            [
                *help_lines(True),
                *(section.tip for section in RACE_SECTIONS + IMAGE_SECTIONS),
                *(section.label for section in IMAGE_SECTIONS),
                *(
                    words for rows in SECTIONS.values() for _name, words in rows
                ),  # the Simple menu's few words on each
                THEME_NOTE,
                NO_IMAGES,
                *(text.text() for text in (*said, panel.tour.words, panel.tour.count)),
            ],
        )
        for expected in ('layouts', 'redo', 'size px', 'lines %', 'keep shape'):
            self.assertIn(expected, names)  # the panel is read as meant
        self.assertMentions(USER_GUIDE, names)

    def test_every_layouts_window_control(self):
        from turbohud.core.settings import EVENT_MODES
        from turbohud.overlay.layouts_window import LayoutsWindow
        from turbohud.overlay.window import window_flags

        window = LayoutsWindow(self.Native(), window_flags(), True, layout_buttons={'back': '', 'next': ''})
        names = self.names(window)
        for expected in (
            'load screen default',
            'design for',
            'which layout loads',
            'driving',
            'watching',
            'next layout',
            'reachable',
        ):
            self.assertIn(expected, names)  # the window is read as meant
        for _mode, text in EVENT_MODES:
            self.assertIn(label(text), names)  # every kind of event is read from the window
        self.assertMentions(USER_GUIDE, names)

    def test_every_install_window_control(self):
        from turbohud.core import install
        from turbohud.overlay.install_window import START_TSU_TIP, STEAM_HEADING, STEAM_TEXT, InstallWindow

        where = install.places('linux', environ={}, home='/home/u')
        window = InstallWindow(
            '2026.12.05', '/home/u/Downloads/TurboHUD', where, launch_option='"x" --probe %command%'
        )
        # Left out: the steps in Steam and the note under Start TSU with TurboHUD, which the guide says in its
        # own words, and the intro with its folders.
        names = self.names(window, leave_out=[STEAM_TEXT, START_TSU_TIP])
        names = [name for name in names if not name.startswith('this turbohud')]
        for expected in ('install', 'run from here', 'copy', "don't ask again"):
            self.assertIn(expected, names)  # the window is read as meant
        self.assertMentions(USER_GUIDE, [*names, STEAM_HEADING])

    def test_every_settings_window_control(self):
        from turbohud.core.settings import Theme
        from turbohud.overlay.settings_window import SettingsWindow
        from turbohud.overlay.window import window_flags

        window = SettingsWindow(
            self.Native(), window_flags(), Theme(), reads_per_second=20, cameras=('none', 'shift+5', '0')
        )
        names = self.names(window)
        self.assertIn('car classes', names)
        self.assertIn('recording camera', names)
        self.assertIn('soccer camera', names)
        self.assertMentions(USER_GUIDE, names)


class PlainTests(unittest.TestCase):
    def test_marks_and_line_breaks_do_not_count(self):
        self.assertEqual(plain('**Lap times: tire\n  compound**'), 'lap times: tire compound')
        self.assertEqual(plain('<small><b>TIMING</b></small>'), 'timing')
        self.assertEqual(plain('Export…'), 'export...')

    def test_symbols_numbers_and_titles_are_no_names(self):
        for text in ('↔', 'A', '20', '<b>1</b>', '<b>TurboHUD - Settings</b>', ''):
            self.assertIsNone(label(text))
        self.assertEqual(label('Presets:'), 'presets')


if __name__ == '__main__':
    unittest.main()
