"""The setup's three questions, in move mode's window instead of its pages (overlay.window.MovePanel.set_setup), and the
tutorial's line above the Simple menu. What they ask: turbohud.core.setup."""

from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from turbohud.core.setup import (
    AMOUNT_FIRST,
    AMOUNTS,
    DOES,
    DOES_FIRST,
    DONE,
    LOOK_FIRST,
    LOOKS,
    TOUR_STEPS,
    sections_for,
    tour_text,
)
from turbohud.core.styles import STYLES

PICTURES = Path(__file__).resolve().parents[2] / 'assets' / 'preview'  # setup-<name>.png
PICTURE_SIZE = 252, 142
WORDS_HEIGHT = 40  # two lines under a card's name
SKIP, CANCEL, BACK, NEXT, FINISH = 'Skip the setup', 'Cancel', 'Back', 'Next', 'Show my HUD'
SKIP_TOUR, END_TOUR = 'Skip the tutorial', 'Done'


class Card(QPushButton):
    """One answer: a picture, its name and a few words. `ticks`: one of several that go together, with a tick box."""

    def __init__(self, picture, name, words, ticks=False):
        super().__init__()
        self.setCheckable(True)
        self.setProperty('menu_role', 'card')
        self.setAccessibleName(name)
        self.setAccessibleDescription(words)
        column = QVBoxLayout(self)
        column.setContentsMargins(3, 3, 3, 8)
        column.setSpacing(4)
        shown = QLabel()
        shown.setFixedSize(*PICTURE_SIZE)
        shown.setScaledContents(True)
        shown.setPixmap(QPixmap(str(PICTURES / f'setup-{picture}.png')))
        self.setFixedWidth(PICTURE_SIZE[0] + 6)  # all alike, as wide as the picture
        column.addWidget(shown)
        line = QHBoxLayout()
        line.setContentsMargins(8, 2, 8, 0)
        line.setSpacing(8)
        if ticks:
            tick = QCheckBox()
            tick.setFocusPolicy(Qt.NoFocus)
            self.toggled.connect(tick.setChecked)
            line.addWidget(tick)
        title = QLabel(name)
        title.setProperty('menu_role', 'card_title')
        line.addWidget(title, 1)
        column.addLayout(line)
        about = QLabel(words)
        about.setWordWrap(True)
        about.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        about.setContentsMargins(8, 0, 8, 0)
        about.setFixedHeight(WORDS_HEIGHT)
        column.addWidget(about)
        for label in self.findChildren(QWidget):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)  # a click anywhere is the card's

    def sizeHint(self):
        return self.layout().sizeHint()  # a button's own is that of its text, and it has none

    def minimumSizeHint(self):
        return self.layout().minimumSize()


class SetupPage(QWidget):
    """The questions one after another. It only asks: the app makes the layouts (finished)."""

    finished = Signal(tuple, str, str)  # the kinds of event ticked, the look, the amount
    left = Signal()  # skipped, or cancelled

    def __init__(self):
        super().__init__()
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        self.steps = QStackedWidget()
        self.kinds, self.looks, self.amounts = {}, {}, {}
        self.groups = []
        self.steps.addWidget(
            self._question(
                'What do you do in TSU?',
                'Tick all that apply. TurboHUD makes a layout for each, and loads the right one by itself.',
                [(key, key, name, words) for key, name, words in DOES],
                self.kinds,
                'What you leave unticked still gets a small layout, so the screen is never empty.',
                several=True,
            )
        )
        self.steps.addWidget(
            self._question(
                'Which look do you like?',
                'One look for everything. You can change it at any time, also for one section only.',
                [(name, name, STYLES[name].label, words) for name, words in LOOKS],
                self.looks,
            )
        )
        self.steps.addWidget(
            self._question(
                'How much do you want to see?',
                'Shown here for a race, with the flags and banners that come and go all at once.',
                [
                    (key, key, name, f'{len(sections_for("race", key))} sections: {words}')
                    for key, name, words in AMOUNTS
                ],
                self.amounts,
                'Every section can be switched on or off later.',
            )
        )
        column.addWidget(self.steps, 1)
        column.addWidget(self._foot())
        for card in self.kinds.values():
            card.toggled.connect(lambda _on: self._show_step())
        self.begin(first=True)

    def _question(self, title, words, answers, cards, foot='', several=False):
        page = QWidget()
        column = QVBoxLayout(page)
        column.setContentsMargins(24, 16, 24, 12)
        column.setSpacing(8)
        heading = QLabel(title)
        heading.setProperty('menu_role', 'setup_title')
        column.addWidget(heading)
        about = QLabel(words)
        column.addWidget(about)
        grid = QGridLayout()
        grid.setSpacing(12)
        group = QButtonGroup(page)
        group.setExclusive(not several)
        self.groups.append(group)
        for at, (key, picture, name, said) in enumerate(answers):
            card = Card(picture, name, said, ticks=several)
            cards[key] = card
            group.addButton(card)
            grid.addWidget(card, at // 3, at % 3)
        column.addLayout(grid)
        if foot:
            note = QLabel(foot)
            note.setProperty('menu_role', 'muted')
            column.addWidget(note)
        column.addStretch()
        return page

    def _foot(self):
        bar = QFrame()
        bar.setObjectName('bottom_bar')
        bar.setFixedHeight(56)
        row = QHBoxLayout(bar)
        row.setContentsMargins(20, 0, 20, 0)
        self.back = QPushButton()
        self.back.setProperty('menu_role', 'ghost')
        self.back.clicked.connect(self._go_back)
        row.addWidget(self.back)
        row.addStretch()
        self.count = QLabel()
        self.count.setProperty('menu_role', 'muted')
        row.addWidget(self.count)
        row.addStretch()
        self.next = QPushButton()
        self.next.setProperty('menu_role', 'primary')
        self.next.clicked.connect(self._go_on)
        row.addWidget(self.next)
        return bar

    def begin(self, look=LOOK_FIRST, first=False):
        """From the first question. `first`: at a first start, else run again by the player, who has `look` now."""
        self.first = first
        for key, card in self.kinds.items():
            card.setChecked(key in DOES_FIRST)
        self.looks[look if look in self.looks else LOOK_FIRST].setChecked(True)
        self.amounts[AMOUNT_FIRST].setChecked(True)
        self.steps.setCurrentIndex(0)
        self._show_step()

    def _show_step(self):
        at, last = self.steps.currentIndex(), self.steps.count() - 1
        self.back.setText(BACK if at else (SKIP if self.first else CANCEL))
        self.next.setText(NEXT if at < last else FINISH)
        self.next.setEnabled(any(card.isChecked() for card in self.kinds.values()))
        self.count.setText(f'Step {at + 1} of {last + 1}')

    def _go_back(self):
        at = self.steps.currentIndex()
        if at == 0:
            self.left.emit()
            return
        self.steps.setCurrentIndex(at - 1)
        self._show_step()

    def _go_on(self):
        at = self.steps.currentIndex()
        if at < self.steps.count() - 1:
            self.steps.setCurrentIndex(at + 1)
            self._show_step()
            return
        kinds = tuple(key for key, card in self.kinds.items() if card.isChecked())
        self.finished.emit(kinds, self._picked(self.looks), self._picked(self.amounts))

    @staticmethod
    def _picked(cards):
        return next(key for key, card in cards.items() if card.isChecked())

    def wanted_size(self):
        """(width, height) that shows each question whole."""
        return self.sizeHint().width(), self.sizeHint().height()


class TourLine(QFrame):
    """The tutorial's step now, above the Simple menu: what to do, and the button to leave it."""

    ended = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName('tour_line')
        self.key = ''  # what opens the menu (core.setup.menu_key)
        row = QHBoxLayout(self)
        row.setContentsMargins(24, 10, 24, 10)
        row.setSpacing(14)
        self.count = QLabel()
        self.count.setProperty('menu_role', 'badge')
        row.addWidget(self.count, 0, Qt.AlignVCenter)
        self.words = QLabel()
        self.words.setProperty('menu_role', 'tour')
        row.addWidget(self.words, 1)
        self.end = QPushButton()
        self.end.setProperty('menu_role', 'ghost')
        self.end.clicked.connect(self.ended)
        row.addWidget(self.end)

    def show_step(self, step):
        self.count.setText(f'{step} of {TOUR_STEPS}')
        self.count.setVisible(step < DONE)
        self.words.setText(tour_text(step, self.key))
        self.end.setText(SKIP_TOUR if step < DONE else END_TOUR)

    def minimumSizeHint(self):
        return QSize(self.layout().minimumSize().width(), super().minimumSizeHint().height())
