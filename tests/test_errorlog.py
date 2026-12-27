"""Errors nobody caught in the log (turbohud.core.errorlog)."""

import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import errorlog


class ErrorHookTest(unittest.TestCase):
    def fail(self, hook, error):
        try:
            raise error
        except type(error):
            hook(*sys.exc_info())

    def test_each_error_once_with_where_it_came_from(self):
        hook = errorlog.error_hook(errorlog.Told())
        with self.assertLogs('turbohud.core.errorlog', 'ERROR') as said:
            for _ in range(20):
                self.fail(hook, ValueError('no colour'))
            self.fail(hook, KeyError('row'))
        self.assertEqual(len(said.output), 2)
        self.assertIn('test_errorlog.py', said.output[0])
        self.assertIn('no colour', said.output[0])

    def test_no_more_than_the_most(self):
        told = errorlog.Told(most=2)
        self.assertEqual([told.first(key) for key in 'aabc'], [True, False, True, False])

    def test_a_qt_message_once(self):
        hook = errorlog.qt_message_hook(errorlog.Told())
        with self.assertLogs('turbohud.core.errorlog', 'INFO') as said:
            for _ in range(3):
                hook(None, None, 'QPainter::begin: Paint device returned engine == 0')
        self.assertEqual(len(said.output), 1)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class PaintErrorTest(unittest.TestCase):
    def test_an_error_while_drawing_reaches_the_log(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication, QWidget

        app = QApplication.instance() or QApplication([])

        class Broken(QWidget):
            def paintEvent(self, _event):
                raise ValueError('while drawing')

        widget = Broken()
        self.addCleanup(widget.deleteLater)
        with (
            mock.patch.object(sys, 'excepthook', errorlog.error_hook(errorlog.Told())),
            self.assertLogs('turbohud.core.errorlog', 'ERROR') as said,
        ):
            widget.show()
            QTimer.singleShot(200, app.quit)
            app.exec()  # as TurboHUD runs: called from Python (grab), the error comes back there instead
        self.assertIn('while drawing', said.output[0])


if __name__ == '__main__':
    unittest.main()
