"""What's new: which entries a player has not read, and its window."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.news import NEWEST, NEWS, News, news_text, unseen
from turbohud.core.settings import Settings, load_settings, save_settings

OLD, NEW = News('2026-12-01', (('Old', 'thing'),)), News('2026-12-30', (('New <b>', 'a & b'),))


class NewsTests(unittest.TestCase):
    def test_what_is_not_read_yet(self):
        news = (NEW, OLD)
        self.assertEqual(unseen('', news), (NEW,))  # from before there were news: not all of them
        self.assertEqual(unseen('2026-11-01', news), news)
        self.assertEqual(unseen('2026-12-01', news), (NEW,))
        self.assertEqual(unseen('2026-12-30', news), ())
        self.assertEqual(unseen(NEWEST), ())

    def test_the_entries_are_in_order_and_short(self):
        keys = [entry.key for entry in NEWS]
        self.assertEqual(keys, sorted(set(keys), reverse=True))
        for entry in NEWS:
            for what, words in entry.items:
                self.assertLessEqual(len(what), 50, what)
                self.assertLessEqual(len(words), 200, what)

    def test_as_rich_text(self):
        self.assertEqual(news_text((NEW,)), '<p><b>New &lt;b&gt;</b><br>a &amp; b</p>')

    def test_what_was_read_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            save_settings(path, Settings(news_seen=NEWEST))
            self.assertEqual(load_settings(path).news_seen, NEWEST)
            for bad in (3, None, 'x' * 99):
                path.write_text(json.dumps({'news_seen': bad}))
                self.assertEqual(load_settings(path).news_seen, '')

    @unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
    def test_the_window_is_read_when_closed_not_when_hidden(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        from turbohud.overlay.news_window import NewsWindow

        app = QApplication.instance() or QApplication([])
        self.assertIsNotNone(app)
        window, said = NewsWindow((NEW,)), []
        self.addCleanup(window.deleteLater)
        window.read.connect(lambda: said.append('read'))
        window.menu_wanted.connect(lambda: said.append('menu'))
        window.show()
        self.assertIn('a & b', window.words.toPlainText())
        window.hide()  # an event begins
        self.assertEqual(said, [])
        window.show()
        window.menu_button.click()
        self.assertEqual(said, ['read', 'menu'])
        window.show()
        window.close()
        self.assertEqual(said, ['read', 'menu', 'read'])


if __name__ == '__main__':
    unittest.main()
