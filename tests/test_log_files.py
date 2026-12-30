"""turbohud.log, and the log of the start before kept beside it (app.setup_log)."""

import logging
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud import app
from turbohud.core.settings import LOG_FILE, PREVIOUS_LOG_FILE


class LogFilesTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name) / 'TurboHUD'

    def start(self, said):
        """One start of TurboHUD that logs `said`, on a logger of its own, not the tests'."""
        root = logging.getLogger('test_log_files')
        root.propagate = False
        root.handlers.clear()

        def configure(level, format, datefmt, handlers):
            root.setLevel(level)
            for handler in handlers:
                root.addHandler(handler)

        with (
            mock.patch.object(app.logging, 'basicConfig', configure),
            mock.patch.object(app.sys, 'stderr', None),
        ):
            app.setup_log(self.folder)
        root.info(said)
        for handler in root.handlers:
            handler.close()

    def read(self, name):
        return (self.folder / name).read_text(encoding='utf-8').strip()

    def test_a_first_start_has_no_previous_log(self):
        self.start('first')
        self.assertEqual(self.read(LOG_FILE), 'first')
        self.assertFalse((self.folder / PREVIOUS_LOG_FILE).exists())

    def test_the_start_before_is_kept_and_only_that_one(self):
        for said in ('first', 'second', 'third'):
            self.start(said)
        self.assertEqual(self.read(LOG_FILE), 'third')
        self.assertEqual(self.read(PREVIOUS_LOG_FILE), 'second')

    def test_a_log_that_cannot_be_moved_stops_nothing(self):
        self.start('first')
        with mock.patch.object(app.os, 'replace', side_effect=PermissionError):
            self.start('second')
        self.assertEqual(self.read(LOG_FILE), 'second')


class ReportTest(unittest.TestCase):
    def test_it_names_the_logs_and_where_they_go(self):
        text = app.report_text()
        for said in (LOG_FILE, PREVIOUS_LOG_FILE, 'Discord', 'do not post it in public'):
            self.assertIn(said, text)
        self.assertNotIn('add <b>', text)

    def test_the_owners_discord_name_everywhere(self):
        """Not the GitHub name: a log could go to a stranger (2026-12-30)."""
        self.assertIn(f'to {app.DISCORD_NAME} on Discord', app.report_text())
        root = Path(__file__).resolve().parents[1]
        guides = ('README.md', 'QUICK_START.md', 'USER_GUIDE.md', 'CONTRIBUTING.md')
        for name in (*guides, 'packaging/mac_read_me.txt', 'packaging/linux_read_me.txt'):
            words = ' '.join((root / name).read_text(encoding='utf-8').split())
            self.assertIn(f'to {app.DISCORD_NAME} on Discord', words, name)
            self.assertNotIn('CyberPunkk42 on Discord', words, name)

    def test_the_readers_log_only_where_it_is(self):
        text = app.report_text(['bottle_reader.log'])
        self.assertIn('bottle_reader.log', text)
        self.assertNotIn('memory_probe.log', text)


if __name__ == '__main__':
    unittest.main()
