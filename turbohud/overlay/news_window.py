"""The What's new window (turbohud.core.news). It never waits for an answer: the HUD goes on behind it, and the app hides it as a
race begins."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QTextBrowser, QVBoxLayout

from turbohud.core.news import news_text
from turbohud.overlay import layout_items  # noqa: F401 (it mends addLayout)

TITLE = "What's new in TurboHUD"
OPEN_MENU = 'Open the menu'
CLOSE = 'Close'
SIZE = 520, 520


class NewsWindow(QDialog):
    read = Signal()  # closed by the player, by either button, Esc or its X
    menu_wanted = Signal()

    def __init__(self, entries, parent=None):
        super().__init__(parent)
        self.setWindowTitle(TITLE)
        layout = QVBoxLayout(self)
        title = QLabel(f'<h3>{TITLE}</h3>')
        title.setTextFormat(Qt.RichText)
        layout.addWidget(title)
        self.words = QTextBrowser()
        self.words.setHtml(news_text(entries))
        layout.addWidget(self.words, 1)
        again = QLabel("You find this again in the icon's menu.")
        layout.addWidget(again)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.menu_button, self.close_button = QPushButton(OPEN_MENU), QPushButton(CLOSE)
        self.menu_button.clicked.connect(self._to_menu)
        self.menu_button.setAutoDefault(False)
        self.close_button.clicked.connect(self.accept)
        self.close_button.setDefault(True)
        buttons.addWidget(self.menu_button)
        buttons.addWidget(self.close_button)
        layout.addLayout(buttons)
        self.setMinimumSize(*SIZE)
        self.finished.connect(lambda _result: self.read.emit())  # not when only hidden for a race

    def _to_menu(self):
        self.accept()
        self.menu_wanted.emit()
