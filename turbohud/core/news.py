"""What's new (chosen by the user on 2026-12-30): what a player can notice of a new version, in a small window once after an
update and from the icon's menu. One entry for each release, the newest first: add to the top one until it is released (its key the
day it was last added to), then begin another. Only what a player sees or can use, in a line or two; the rest is in
docs/CHANGELOG.md. No Qt here."""

from dataclasses import dataclass
from html import escape

LENGTH = 40  # letters of a kept key at the most


@dataclass(frozen=True)
class News:
    key: str  # sorts by age: '2026-12-30', or '2026-12-30.2'
    items: tuple  # ((what, a line or two on it), ...)


NEWS = (
    News(
        '2026-12-31',
        (
            (
                'Arena standings: what counts in the event',
                (
                    'Goals and assists in Soccer, wrecks, hits and health in a deathmatch, time on the hill, who is it, flags ... for every'
                    ' driver, by itself in each kind of event.'
                ),
            ),
            (
                'Your place in the session',
                'Where each driver would stand in the session if the event ended now: tick "Session place" in the options of the Standings.',
            ),
            (
                'Arena map',
                'The arena from above with every car, and who carries a flag. Turn it on on the Teams & Arena page.',
            ),
            (
                'Race another time',
                (
                    'Your best lap on each track is saved. Under "Against" on the Delta bar\'s card, the delta compares with it, or with the'
                    ' fastest lap of anyone.'
                ),
            ),
            (
                'Sectors while hotlapping',
                'Each driver\'s sectors in purple, green and yellow: tick "Sectors" in the options of the Standings.',
            ),
            (
                'Gaps while hotlapping',
                'The Gap column in the Standings shows how far each best lap is from the fastest.',
            ),
            (
                'A simple menu',
                (
                    'Ctrl+Shift+L, then "Simple menu" in the title bar: switches, six looks as pictures, Smaller and Larger.'
                    ' "Setup…" there makes your layouts from three questions.'
                ),
            ),
            (
                'A small bar beside each section',
                'Click a section in move mode: make it smaller or larger, centre it, give it a look of its own, or hide it.',
            ),
            (
                'A moving mark for the crosshair',
                "Tick Moving in the Crosshair's options: a second mark shows where your car points, as in a fighter jet (Windows and Mac).",
            ),
            (
                'A crosshair to aim missiles by',
                '12 shapes in 11 colours, for arena events. On the page Teams & Arena.',
            ),
            (
                'Places won or lost in the Standings',
                'How far each driver has come since the grid: tick "Places +/-" in the options of the Standings.',
            ),
            (
                'A flag feed for capture the flag',
                'The last flags taken, dropped and captured. On the page Teams & Arena. The radar shows who near you carries a flag.',
            ),
            (
                'Images of your own',
                'Up to 8 PNG pictures in each layout, in front of the sections or behind them. On the page Images.',
            ),
            (
                'Files from any drive on the Mac',
                'Add image…, Add font... and Import… list the connected drives at the left, also a network drive.',
            ),
            (
                'What your rockets do',
                'The Rockets sections show whether they boost, jump, damage or push, and a line says so as an event begins.',
            ),
            (
                'Layouts to share, with everything in them',
                'Export… on the page Screen can put your images and fonts into the file.',
            ),
            (
                'The faster class on top',
                'With several classes in a race, the Standings go by their real speed after 3 laps.',
            ),
            (
                'How your race went',
                'As you finish: your place, the places won or lost, your best lap and your pit stops.',
            ),
            (
                'Click a driver to watch them',
                'While you spectate a race or watch a replay, click a driver in the Standings (Windows and the Mac).',
            ),
            (
                'Find an option',
                'Type a word above the list of pages in the full menu, such as camera or fuel.',
            ),
            (
                'Something wrong?',
                '"Report a problem…" in the icon\'s menu says which log to send, and opens its folder.',
            ),
        ),
    ),
)
NEWEST = NEWS[0].key


def seen_value(value):
    """The key kept of the last news seen; '' for anything else."""
    return value if isinstance(value, str) and len(value) <= LENGTH else ''


def unseen(seen, news=NEWS):
    """The entries newer than `seen`; for a player from before there were any ('') only the newest."""
    if not seen:
        return news[:1]
    return tuple(entry for entry in news if entry.key > seen)


def news_text(entries):
    """`entries` as rich text."""
    return ''.join(
        f'<p><b>{escape(what)}</b><br>{escape(words)}</p>' for entry in entries for what, words in entry.items
    )
