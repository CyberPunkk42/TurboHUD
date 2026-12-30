"""The full menu's search (asked for by the user on 2026-12-30: players did not know on which page an option is): type a word
and it lists the options with it, from every page; one clicked opens its page and is framed there for a moment. Read from the pages
themselves, so an option added later is found too."""

import re
from dataclasses import dataclass

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

SEARCH_HINT = 'Search options'
SEARCH_TIP = 'Type a word, such as camera or fuel: every option with it, from all the pages. Enter opens the first, Escape clears'
NOTHING = 'Nothing found. Try another word, or a shorter one.'
MOST = 40  # found entries shown
LONGEST = 60  # letters: a longer label is a note, no option
OFTEN = 3  # a button this many times on a page (Set…, Clear) says nothing alone
MARK_MS = 2500  # how long the option opened is framed
_TAG = re.compile(r'<[^>]+>')


@dataclass(frozen=True)
class Entry:
    text: str
    page: str  # its page's key (MovePanel.pages)
    where: str  # the page, and the heading or the section it is under
    tip: str = ''
    section: str = ''  # the section whose card it is on, '' for none
    widget: object = None  # what to frame; None: only the page is opened


def plain(text):
    """A widget's text without marks: 'Recording camera:' is 'Recording camera'."""
    return ' '.join(_TAG.sub('', text).replace('&&', '&').split()).rstrip(':').strip()


def shown_in(widget, root):
    """Whether `widget` is not hidden on its page `root`, open or not."""
    while widget is not None and widget is not root:
        if widget.isHidden():
            return False
        widget = widget.parentWidget()
    return True


def options_in(root):
    """[(text, tooltip, heading it is under, widget)] of what a page or a card holds, in its order."""
    found, heading = [], ''
    for widget in root.findChildren(QWidget):
        if not isinstance(widget, (QCheckBox, QPushButton, QLabel)) or not shown_in(widget, root):
            continue
        text = plain(widget.text())
        role = widget.property('menu_role')
        if role == 'heading':
            heading = text
        elif len(text) > 1 and len(text) <= LONGEST and role not in ('page_title', 'detail_title', 'status'):
            found.append((text, plain(widget.toolTip()), heading, widget))
    buttons = [text for text, _tip, _heading, widget in found if isinstance(widget, QPushButton)]
    seen, kept = set(), []
    for entry in found:
        if entry[0] not in seen and buttons.count(entry[0]) < OFTEN and any(c.isalpha() for c in entry[0]):
            seen.add(entry[0])
            kept.append(entry)
    return kept


def matching(entries, query):
    """The `entries` with every word of `query`, those that have them in their name first."""
    words = query.lower().split()
    if not words:
        return []
    ranked = []
    for entry in entries:
        name, where, tip = entry.text.lower(), entry.where.lower(), entry.tip.lower()
        if all(word in name for word in words):
            rank = 0 if name.startswith(words[0]) else 1
        elif all(word in f'{name} {where}' for word in words):
            rank = 2
        elif all(word in f'{name} {where} {tip}' for word in words):
            rank = 3
        else:
            continue
        ranked.append((rank, entry))
    return [entry for _rank, entry in sorted(ranked, key=lambda pair: pair[0])][:MOST]


class FoundPage(QWidget):
    """The page with what a search found."""

    chosen = Signal(object)  # the Entry clicked

    def __init__(self):
        super().__init__()
        self.setObjectName('page')
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        self.area = QScrollArea()
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QFrame.NoFrame)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.area.setStyleSheet('QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }')
        self.area.viewport().setAutoFillBackground(False)
        column.addWidget(self.area)
        self.entries = []

    def show_found(self, entries):
        self.entries = list(entries)
        rows = QWidget()
        column = QVBoxLayout(rows)
        column.setContentsMargins(0, 0, 8, 0)
        column.setSpacing(0)
        for entry in self.entries:
            button = QPushButton(entry.text.replace('&', '&&'))
            button.setProperty('menu_role', 'simple_row')
            button.setToolTip(entry.tip)
            button.clicked.connect(lambda _checked=False, e=entry: self.chosen.emit(e))
            about = QLabel(entry.where)
            about.setProperty('menu_role', 'muted')
            about.setContentsMargins(0, 0, 0, 8)
            column.addWidget(button)
            column.addWidget(about)
        if not self.entries:
            nothing = QLabel(NOTHING)
            nothing.setWordWrap(True)
            column.addWidget(nothing)
        column.addStretch()
        self.area.setWidget(rows)  # the one before goes


def reveal(widget, colour):
    """Scroll to `widget` on its open page, and frame it in `colour` (r, g, b) for MARK_MS. The frame."""
    parent = widget.parentWidget()
    if parent is None:
        return None
    area = parent
    while area is not None:
        if isinstance(area, QScrollArea):
            area.ensureWidgetVisible(widget)
        area = area.parentWidget()
    frame = QFrame(parent)
    frame.setObjectName('found_mark')
    frame.setAttribute(Qt.WA_TransparentForMouseEvents)
    frame.setStyleSheet(
        f'QFrame#found_mark {{ border: 2px solid rgb{tuple(colour)}; border-radius: 6px; background: transparent; }}'
    )
    frame.setGeometry(widget.geometry().adjusted(-4, -3, 4, 3).intersected(parent.rect()))
    frame.show()
    frame.raise_()
    QTimer.singleShot(MARK_MS, frame, frame.deleteLater)
    return frame
