"""No Python object is left of a layout's items, which Qt deletes unknown to PySide (overlay.layout_items)."""

import gc
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class LayoutItemsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def left(self):
        """The items' Python objects PySide still takes for good, but for those a folding layout keeps itself."""
        import shiboken6
        from PySide6.QtWidgets import QSpacerItem, QWidgetItem

        from turbohud.overlay.flow import FlowGrid, FlowRow

        gc.collect()
        there = gc.get_objects()
        kept = {id(item) for each in there if type(each) in (FlowRow, FlowGrid) for item in each._items}
        return [
            item
            for item in there
            if type(item) in (QWidgetItem, QSpacerItem) and shiboken6.isValid(item) and id(item) not in kept
        ]

    def test_none_after_a_filled_layout_is_added(self):
        from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

        from turbohud.overlay.flow import FlowRow

        before = len(self.left())
        host, other = QWidget(), QWidget()
        column, taken = QVBoxLayout(host), QVBoxLayout(other)
        inner = QWidget()
        column.addWidget(inner)
        grid = QGridLayout(inner)
        labels = []
        for number, kind in enumerate((QHBoxLayout, FlowRow, QHBoxLayout, FlowRow)):
            row = kind()
            labels += [QLabel('a'), QLabel('b')]
            row.addWidget(labels[-2])
            row.addWidget(labels[-1])
            row.addStretch()
            if number < 2:
                column.addLayout(row)
            else:
                grid.addLayout(row, number, 0)
        late = QHBoxLayout()
        labels += [QLabel('a'), QLabel('b')]
        late.addWidget(labels[-2])
        late.addWidget(labels[-1])
        column.insertLayout(0, late)
        self.assertEqual(len(self.left()), before)
        host.resize(300, 200)
        host.grab()  # laid out as ever
        self.assertTrue(all(label.width() > 0 and label.window() is host for label in labels))
        for label in labels[::2]:  # Qt deletes their items
            taken.addWidget(label)
        labels[1].deleteLater()
        self.app.sendPostedEvents(None, 52)  # DeferredDelete
        self.assertEqual(len(self.left()), before)
        host.resize(200, 300)
        host.grab()
        self.assertEqual([label.parent() is other for label in labels[::2]], [True] * 5)

    def test_none_in_the_layouts_page_as_it_folds(self):
        from tests.test_layouts_window import FakeNative
        from turbohud.overlay.layouts_window import LayoutsWindow
        from turbohud.overlay.window import window_flags

        before = len(self.left())
        window = LayoutsWindow(FakeNative(), window_flags(), True, (1, 2, 3), None, None, None)
        self.addCleanup(window.close)
        self.assertEqual(len(self.left()), before)
        for narrow in (True, False):
            window.set_narrow(narrow)
            self.assertEqual(len(self.left()), before)


if __name__ == '__main__':
    unittest.main()
