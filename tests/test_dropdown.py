"""The dropdowns' open lists (reported by the user on 2026-12-23: Broadcast Pro cut off, the Mac's own look)."""

import importlib.util
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class Native:
    name = 'test'

    def raise_window(self, _widget):
        return 'shown'


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DropdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def opened(self, lines, style, width=60, at=100):
        """(the box, its open list) in a themed window, drawn in Qt's `style`."""
        from PySide6.QtWidgets import QStyleFactory, QWidget

        from turbohud.core.menu_themes import menu_palette
        from turbohud.overlay.dropdown import Dropdown
        from turbohud.overlay.window import menu_sheet

        window = QWidget()
        self.addCleanup(window.deleteLater)
        window.setStyleSheet(menu_sheet(menu_palette('')))
        box = Dropdown(window)
        made = QStyleFactory.create(style)
        if made is not None:
            made.setParent(window)
            box.setStyle(made)
        for line in lines:
            box.addItem(line) if line else box.insertSeparator(box.count())
        box.setGeometry(20, at, width, 28)
        window.resize(300, 780)
        window.show()
        box.showPopup()
        self.addCleanup(box.hidePopup)
        self.app.processEvents()
        return box, box.view().window()

    def test_the_list_is_as_wide_as_its_longest_line_and_beside_its_box(self):
        from PySide6.QtCore import QPoint

        for style in ('macOS', 'Windows', 'Fusion'):  # those there are; else the system's
            for at in (100, 700):  # room under it, and only above it
                with self.subTest(style=style, at=at):
                    box, shown = self.opened(
                        ['Global', 'Broadcast Pro of a long name', 'Turbo'], style, at=at
                    )
                    self.assertGreaterEqual(box.view().viewport().width(), box.view().sizeHintForColumn(0))
                    self.assertGreaterEqual(shown.width(), box.width())
                    top = box.mapToGlobal(QPoint(0, 0)).y()
                    under, above = shown.y() >= top + box.height() - 2, shown.y() + shown.height() <= top + 2
                    self.assertTrue(under or above)

    def test_a_separator_is_a_thin_line(self):
        box, _shown = self.opened(['As made', '', 'Ice'], 'Fusion')
        self.assertLess(box.view().sizeHintForRow(1), box.view().sizeHintForRow(0) / 2)

    def test_every_dropdown_of_the_window_is_one(self):
        for path in (ROOT / 'turbohud').rglob('*.py'):
            self.assertIsNone(
                re.search(r'\bQComboBox\(\w*\)(?!:)', path.read_text(encoding='utf-8')), path.name
            )


if __name__ == '__main__':
    unittest.main()
