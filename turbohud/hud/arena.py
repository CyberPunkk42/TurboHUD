"""Drawing the Team score, the Soccer score and the King of the hill in the looks of the HUD styles (asked for by the user on 2026-12-24,
who chose them from samples), always in the teams' own colours. Classic's are turbohud.hud.graphs'. Every measure here is in
units of the box at scale 1 (_Canvas), as wide and as high as the box is."""

from contextlib import nullcontext

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF

from turbohud.core import lineup
from turbohud.core.class_registry import TEAMS
from turbohud.core.hill import countdown_text
from turbohud.core.styles import BROADCAST2, CLASSIC, TURBO
from turbohud.hud import graphs
from turbohud.hud.painter import (
    CLEAR,
    cap_height,
    current_style,
    grounded,
    outlined_text,
    text_advance,
    using,
)

WHITE, QUIET, PALE, DARK = '#ffffff', '#aeb8c6', '#d5dbe2', '#0b101c'
GOLD = graphs.HILL_GOLD
PAPER = '#f4f6f9'  # the Broadcast scores' boxes
FAINT = (255, 255, 255, 34)  # a cell or line not filled
BAND = (255, 255, 255, 42)  # behind the player's own row
SHADOW = QColor(0, 0, 0, 120)  # round Minimal's letters (styles.SHADOW_OUTLINE)
GAP = 4  # between the bar and what follows it
CELLS_MOST = 15  # the Turbo style's cells to the target, no more than fit
BLACK_BELOW = 70  # a team's colour darker than this gets a light edge on a dark panel


def _colour(colour):
    return QColor(*colour) if isinstance(colour, tuple) else QColor(colour)


def _faded(colour, alpha):
    colour = QColor(colour)
    colour.setAlpha(alpha)
    return colour


def _team(number):
    return QColor(TEAMS[number - 1][2])


class _Canvas:
    """A painter in units of the box at scale 1, with the shapes of the styles."""

    def __init__(self, painter, scale):
        self.painter, self.scale, self.style = painter, scale, current_style()
        self.name = self.style.name
        self.slanted = self.name in (BROADCAST2, TURBO)
        self.small = self.name in ('cockpit', TURBO)  # their fonts are wide: smaller text
        self.ink = SHADOW if self.style.text == 'shadow' else CLEAR
        self.quiet = PALE if self.name == 'minimal' else QUIET
        painter.setPen(Qt.NoPen)

    def wide(self, text, size):
        return text_advance(text, self._size(size)) / self.scale

    def _size(self, size):
        return max(6, round(size * self.scale))

    def text(self, x, middle, text, size, colour=WHITE, side='left', room=None, digits=False):
        """`text` with its capitals' middle at `middle`, from, to or about `x` (`side`); wider than `room` it is drawn smaller,
        then cut. `digits`: in the style's own font for numbers. Returns its width."""
        if not text or (room is not None and room <= 0):
            return 0.0
        with using(self.style.numbers) if digits and self.style.numbers else nullcontext():
            pixels = self._size(size)
            if room is not None:
                least = max(6, round(pixels * 0.7))
                while pixels > least and text_advance(text, pixels) > room * self.scale:
                    pixels -= 1
                text = graphs._fitted(text, pixels, room * self.scale)
            width = text_advance(text, pixels)
            left = x * self.scale - {'left': 0, 'right': width, 'middle': width / 2}[side]
            foot = middle * self.scale + cap_height(pixels) / 2
            shade = _colour(colour)
            ink = self.ink if shade.value() > 90 else CLEAR  # dark letters on a light block need no shadow
            outlined_text(self.painter, left, foot, text, pixels, shade, ink)
        return width / self.scale

    def _brush(self, colour, edge=None):
        self.painter.setPen(QPen(_colour(edge), 1) if edge else Qt.NoPen)
        self.painter.setBrush(_colour(colour))

    def box(self, x, y, width, height, colour, radius=0.0, edge=None):
        k = self.scale
        self._brush(colour, edge)
        self.painter.drawRoundedRect(QRectF(x * k, y * k, width * k, height * k), radius * k, radius * k)
        self.painter.setPen(Qt.NoPen)

    def shape(self, points, colour, edge=None):
        self._brush(colour, edge)
        self.painter.drawPolygon(QPolygonF([QPointF(x * self.scale, y * self.scale) for x, y in points]))
        self.painter.setPen(Qt.NoPen)

    def slant(self, x, y, width, height, lean, colour, edge=None):
        """A block whose head stands `lean` further right than its foot."""
        points = ((x + lean, y), (x + width + lean, y), (x + width, y + height), (x, y + height))
        self.shape(points, colour, edge)

    def team_edge(self, number):
        """The line round a team's colour where it is too dark to show on a panel, else None."""
        return graphs.TEAM_SCORE_EDGE if _team(number).value() < BLACK_BELOW else None

    def panel(self, y, width, height, corner_at_head=False):
        """The style's own panel; Minimal has none."""
        style, colour = self.style, self.style.panel
        if self.name == CLASSIC:
            self.box(0, y, width, height, grounded(graphs.TEAM_SCORE_BACK), 6)
        if not colour:
            return
        if style.cut:
            c, foot = style.cut, y + height
            head = c if corner_at_head else 0
            points = [(head, y), (width, y), (width, foot - c), (width - c, foot), (c, foot), (0, foot - c)]
            self.shape([*points, (0, y + head)], colour)
        else:
            self.box(0, y, width, height, colour, style.radius, style.edge or None)

    def mark(self, x, middle, number):
        """A small sign in a team's colour before a name."""
        colour, edge = _team(number), self.team_edge(number)
        if self.slanted:
            self.slant(x, middle - 6, 4, 12, 3, colour, edge)
        elif self.name in (CLASSIC, 'broadcast'):
            self.box(x, middle - 6, 4, 12, colour, 0, edge)
        else:
            self.box(x, middle - 3.2, 6.4, 6.4, colour, 3.2, edge)

    def own_row(self, x, y, width, height, colour=BAND):
        """The band behind the player's own row."""
        if self.name == 'minimal':
            self.box(x, y + 3, 3, height - 6, WHITE, 1)
        elif self.name == 'cockpit':
            self.box(x + 7, y + 1, width - 14, height - 2, _faded(self.style.accent, 75), (height - 2) / 2)
        elif self.slanted:
            self.slant(x + 3, y + 1, width - 12, height - 2, 6, colour)
        else:
            self.box(x, y + 1, width, height - 2, colour)


def _round_or_clock(on, x, middle, text, size, room):
    """The bar's middle: a clock large, words (ROUND 6) smaller."""
    clock = text[:1].isdigit()
    if text:
        on.text(x, middle, text, size if clock else size * 0.75, WHITE, 'middle', room, digits=True)


def _underline(on, x, y, name, size, colour, side='middle', room=1000.0):
    """The player's own team: a line under its name."""
    width = min(on.wide(name, size), room)
    left = x - {'left': 0, 'right': width, 'middle': width / 2}[side]
    if on.slanted:
        on.slant(left, y, width, 2.5, 1, colour)
    else:
        on.box(left, y, width, 2.5, colour, 1)


def _bar(on, width, teams, top, under, target):
    """Two teams' names and scores, `top` over `under` between them. Returns its height."""
    return _BARS[on.name](on, width, teams, top, under, target)


def _broadcast_bar(on, width, teams, top, under, _target):
    on.panel(0, width, 44)
    middle, name_room = width / 2, width / 2 - 114
    for line, side, x in zip(teams, ('left', 'right'), (16, width - 16)):
        first, name = side == 'left', line.name.upper()
        on.box(0 if first else width - 8, 0, 8, 44, line.colour, 0, on.team_edge(line.team))
        on.text(x, 22, name, 21, WHITE, side, name_room)
        if line.mine:
            _underline(on, x, 37, name, 21, WHITE, side, name_room)
        box = middle - 94 if first else middle + 52
        on.box(box, 0, 42, 44, PAPER)
        on.text(box + 21, 22, str(line.score), 32, DARK, 'middle', 38)
    on.text(middle, 12, top, 11, on.quiet, 'middle', 100)
    _round_or_clock(on, middle, 29, under, 21, 98)
    return 44


def _cockpit_bar(on, width, teams, top, under, _target):
    middle, edge = width / 2, on.style.edge or None
    pill = middle - 90
    for line, x in zip(teams, (0, width - pill)):
        ink, name = graphs._ink_on(line.colour), line.name.upper()
        on.box(x, 4, pill, 44, line.colour, 22, on.team_edge(line.team) or edge)
        on.text(x + pill / 2, 26, name, 17, ink, 'middle', pill - 24)
        if line.mine:
            on.box(x + pill / 2 - 12, 39, 24, 3, ink, 1.5)
    on.box(middle - 84, 0, 168, 52, on.style.panel, 16, edge)
    for line, x in zip(teams, (middle - 58, middle + 58)):
        on.text(x, 26, str(line.score), 29, WHITE, 'middle', 44, digits=True)
    on.text(middle, 15, top, 10, on.style.accent, 'middle', 70)
    _round_or_clock(on, middle, 33, under, 15, 68)
    return 54


def _minimal_bar(on, width, teams, top, under, _target):
    middle = width / 2
    room = middle - 100
    for line, side, x in zip(teams, ('left', 'right'), (4, width - 4)):
        first = side == 'left'
        on.text(x, 18, line.name.upper(), 22, WHITE, side, room)
        on.text(middle - 68 if first else middle + 68, 20, str(line.score), 42, WHITE, 'middle', 56)
        thick = 4 if line.mine else 2
        on.box(x if first else x - 100, 36, 100, thick, line.colour, 1, on.team_edge(line.team))
    on.text(middle, 10, top, 11, on.quiet, 'middle', 76)
    _round_or_clock(on, middle, 28, under, 21, 76)
    return 46


def _pro_bar(on, width, teams, top, under, _target):
    middle, lean = width / 2, 12
    block = middle - 86
    on.slant(4, 16, width - 16, 42, lean, on.style.panel)
    for line, x, score in zip(teams, (0, width - lean - block), (middle - 82, middle + 26)):
        ink, name, centre = graphs._ink_on(line.colour), line.name.upper(), x + (block + lean) / 2
        on.slant(x, 16, block, 42, lean, line.colour, on.team_edge(line.team))
        on.slant(score, 16, 44, 42, lean, (56, 66, 86, 170))
        on.text(centre, 36, name, 21, ink, 'middle', block - 26)
        if line.mine:
            _underline(on, centre - 2, 50, name, 21, ink, 'middle', block - 26)
        on.text(score + 28, 37, str(line.score), 32, WHITE, 'middle', 40)
    on.slant(middle - 58, 0, 112, 16, 4.5, on.style.accent)
    on.text(middle, 8, top, 11, graphs._ink_on(on.style.accent), 'middle', 100)
    _round_or_clock(on, middle, 37, under, 20, 58)
    return 58


def _turbo_bar(on, width, teams, top, under, target):
    middle, high = width / 2, 58
    on.panel(0, width, high, corner_at_head=True)
    block, cut = middle - 92, on.style.cut
    cells = target if 0 < target <= CELLS_MOST else 0
    for line, first in zip(teams, (True, False)):
        ink, name = graphs._ink_on(line.colour), line.name.upper()
        points = ((cut, 0), (block, 0), (block - 14, 38), (0, 38), (0, cut))
        if not first:
            points = ((width - block + 14, 0), (width, 0), (width, 38), (width - block, 38))
        on.shape(points, line.colour, on.team_edge(line.team))
        centre = (block - 6) / 2 if first else width - (block - 6) / 2
        on.text(centre, 18.5, name, 16, ink, 'middle', block - 30)
        if line.mine:
            _underline(on, centre, 30, name, 16, ink, 'middle', block - 30)
        on.text(middle - 62 if first else middle + 62, 20, str(line.score), 32, WHITE, 'middle', 50)
        across = min(18, (middle - 60) / cells - 3) if cells else 0
        for index in range(cells):  # one for each goal or win it takes, lit as they are scored
            x = 12 + index * (across + 3)
            colour = _colour(line.colour) if index < line.score else _colour(FAINT)
            edge = on.team_edge(line.team) if index < line.score else None
            on.slant(x if first else width - x - across, 44, across, 7, 2, colour, edge)
        on.box(cut if first else middle, high - 2, middle - cut, 2, line.colour)
    on.text(middle, 10, top, 9, on.quiet, 'middle', 76)
    _round_or_clock(on, middle, 26, under, 17, 72)
    return high


_BARS = {
    'broadcast': _broadcast_bar,
    'cockpit': _cockpit_bar,
    'minimal': _minimal_bar,
    BROADCAST2: _pro_bar,
    TURBO: _turbo_bar,
}
STRIP = 78  # the height of the strip of more than two teams, as Classic's


def _strip(on, width, view, top, at_right, clock, urgent=False):
    """More than two teams beside each other, each with its score and its carriers, the words and the time left over them."""
    on.panel(0, width, STRIP, corner_at_head=True)
    size = 9 if on.small else 11
    on.text(12, 12, top, size, on.quiet, 'left', width / 2 - 50)
    on.text(width / 2, 12, clock, 13 if on.small else 16, GOLD if urgent else WHITE, 'middle', digits=True)
    on.text(width - 12, 12, at_right, size, on.quiet, 'right', width / 2 - 50)
    across = (width - 8) / len(view.teams)
    for index, line in enumerate(view.teams):
        x, middle = 4 + index * across, 4 + (index + 0.5) * across
        edge = on.team_edge(line.team)
        if on.slanted:
            on.slant(x + 2, 23, across - 7, 19, 4, line.colour, edge)
        else:
            on.box(x + 2, 23, across - 4, 19, line.colour, {'cockpit': 9.5}.get(on.name, 2), edge)
        ink = graphs._ink_on(line.colour)
        on.text(middle, 32.5, line.short, 11 if on.small else 14, ink, 'middle', across - 12)
        if line.mine:
            on.box(middle - 8, 72, 16, 2.5, WHITE, 1)
        shown = across > 40 and line.carriers
        on.text(middle - (10 if shown else 0), 57, str(line.score), 24, WHITE, 'middle', across - 6)
        if shown:
            k = on.scale
            graphs._small_flag(on.painter, (middle + 4) * k, 63 * k, 11 * k, GOLD, GOLD)
            on.painter.setPen(Qt.NoPen)
            on.text(middle + 14, 57, str(line.carriers), 11, GOLD)
    return STRIP


def _begin(painter, scale):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    return _Canvas(painter, scale)


def draw_team_score(painter, width, height, view):
    """The Team score (core.teamscore) in the HUD style's look."""
    if current_style().name == CLASSIC:
        return graphs.draw_team_score(painter, width, height, view)
    scale = min(width / graphs.TEAM_SCORE_WIDTH, height / graphs.TEAM_SCORE_HEIGHT)
    on, across = _begin(painter, scale), width / scale
    top = f'FIRST TO {view.target}' if view.target else 'TEAM SCORE'
    played = f'ROUND {view.round}' if view.round else ''
    clock = '' if view.left is None else ('EXTRA ' if view.extra else '') + countdown_text(view.left)
    urgent = view.left is not None and (view.extra or view.left <= graphs.LAST_SECONDS)
    if len(view.teams) == 2:
        y = _bar(on, across, view.teams, top, played, view.target) + GAP
        block = min(across / 2 - 60, 130)
        for line, x in zip(view.teams, (block / 2, across - block / 2)):
            _flags_out(on, x, y, block - 6, view.taken(line), line)
        if clock:
            _time_left(on, across / 2, y, clock, urgent, view.teams)
    else:
        _strip(on, across, view, top, played, clock, urgent)
    painter.restore()


def _tab(on, x, y, width, height, colour, edge=None):
    """A small panel about `x`, in the style's shape."""
    if not colour:
        return
    left = x - width / 2
    if on.slanted:
        on.slant(left - 3, y, width, height, 6, colour)
    else:
        on.box(left, y, width, height, colour, {'cockpit': height / 2}.get(on.name, 3), edge)


def _flags_out(on, x, y, width, taken, line):
    """Under a team: its flags at its base, or how many others carry."""
    text, size = f'{taken} taken' if taken else 'at base', 12 if on.small else 15
    _tab(on, x, y, width, 25, on.style.panel, on.style.edge or None)
    whole, k = on.wide(text, size) + 18, on.scale
    edge = GOLD if taken else WHITE
    graphs._small_flag(on.painter, (x - whole / 2) * k, (y + 19) * k, 14 * k, line.colour, edge)
    on.painter.setPen(Qt.NoPen)
    on.text(x - whole / 2 + 18, y + 12.5, text, size, GOLD if taken else WHITE)


def _time_left(on, x, y, clock, urgent, teams):
    """The time left, hanging under the bar's middle."""
    size = {'cockpit': 15, TURBO: 17}.get(on.name, 21)
    width = max(80, on.wide(clock, size) + (44 if on.name == 'cockpit' else 28))
    accent = on.name in ('broadcast', BROADCAST2)
    _tab(on, x, y, width, 26, on.style.accent if accent else on.style.panel, on.style.edge or None)
    if on.name == TURBO:  # as the bar: no colour here but the teams'
        for line, left in zip(teams, (x - width / 2 - 3, x - 3)):
            on.box(left, y + 24, width / 2, 2, line.colour)
    ink = graphs._ink_on(on.style.accent) if accent else GOLD if urgent else WHITE
    on.text(x, y + 13, clock, size, ink, 'middle', digits=True)


def draw_soccer(painter, width, height, view):
    """The Soccer score (core.soccer) in the HUD style's look: a taller box shows more goals, as Classic's."""
    if current_style().name == CLASSIC:
        return graphs.draw_soccer(painter, width, height, view)
    scale, rows, _tall = graphs.soccer_rows(width, height)
    on, across, high = _begin(painter, scale), width / scale, height / scale
    clock = '' if view.left is None else countdown_text(view.left)
    top = 'EXTRA TIME' if view.extra else f'FIRST TO {view.target}' if view.target else 'SOCCER'
    two = len(view.teams) == 2
    if two:
        y = _bar(on, across, view.teams, top, clock, view.target) + GAP
        columns = [view.of(line.team) for line in view.teams]
    else:
        y = _strip(on, across, view, top, '', clock) + GAP
        columns, rows = [view.goals], max(1, int((high - STRIP - GAP - 8) / graphs.SOCCER_ROW))
    if view.calling:
        called = view.fresh or (None if view.extra_fresh else view.play)
        edge = on.team_edge(called.team) if called is not None and called.team else None
        _call_out(on, y, across, min(high - y, 58), edge, *graphs.called_out(view))
    else:
        shown = min(rows, max(len(goals) for goals in columns))
        tall = (high - y - 8) / rows
        if shown:
            on.panel(y, across, shown * tall + 8)
        for index, goals in enumerate(columns):
            left, room = index * across / len(columns), across / len(columns)
            for row, goal in enumerate(goals[-rows:]):
                _goal_row(on, left + 14, y + 4 + (row + 0.5) * tall, room - 24, goal)
    painter.restore()


def _goal_row(on, x, middle, room, goal):
    size = 11 if on.small else 14
    on.mark(x, middle, goal.team)
    on.text(x + 12, middle, goal.minute, size, on.quiet)
    name = on.text(x + 40, middle, goal.name, size, WHITE if goal.scorer else on.quiet, room=room - 40)
    if goal.assist and on.wide(f'({goal.assist})', size - 2) <= room - 46 - name:  # whole, or not at all
        on.text(x + 46 + name, middle, f'({goal.assist})', size - 2, on.quiet, room=room - 46 - name)


def _call_out(on, y, width, height, edge, colour, call, who, small):
    """A goal just scored: who scored it, how fast and the assist, in the colour of the team it counts for; or extra time."""
    colour = QColor(colour)
    ink = graphs._ink_on(colour)
    middle = y + height / 2
    upper, lower = (y + height * 0.36, y + height * 0.76) if small else (middle, middle)
    if on.name in ('broadcast', BROADCAST2):
        scorer = bool(who)
        if not who and small:  # an own goal: its speed where the scorer would be; and extra time
            who, small, upper = small, '', middle
        if who:  # the call's own width, with the same room for the usual ones
            least = (120 if scorer else 190) + (16 if on.slanted and scorer else 0)
            block = max(least, on.wide(call, 30) + (42 if on.slanted else 28))
        else:
            block = width - 14 if on.slanted else width
        if on.slanted:
            on.slant(0, y, width - 14, height, 14, on.style.panel)
            on.slant(0, y, block, height, 14, colour, edge)
        else:
            on.panel(y, width, height)
            on.box(0, y, block, height, colour, 0, edge)
        lean = 7 if on.slanted else 0
        on.text(block / 2 + lean, middle, call, 30, ink, 'middle', block - 14)
        x = block + (28 if on.slanted else 14)
        on.text(x, upper, who.upper() if on.slanted and scorer else who, 24, WHITE, room=width - x - 12)
        on.text(x, lower, small, 14, on.quiet, room=width - x - 12)
    elif on.name == 'cockpit':
        if not who:
            who, small, upper = small, '', middle
        on.box(0, y, width, height, on.style.panel, 16, edge or colour)
        # A dark team's colour would not read on the dark card.
        word = on.text(24, middle, call, 27, WHITE if edge else colour.lighter(125), room=width / 2)
        room = width - 60 - word
        on.text(width - 24, upper, who, 19, WHITE, 'right', room)
        on.text(width - 24, lower, small, 12, on.quiet, 'right', room)
    elif on.name == 'minimal':
        on.text(width / 2, y + height * 0.32, f'{call}  {who}'.strip(), 30, WHITE, 'middle', width - 16)
        on.box(width / 2 - 80, y + height * 0.62, 160, 3, colour, 1, edge)
        on.text(width / 2, y + height * 0.86, small, 14, on.quiet, 'middle', width - 16)
    else:
        cut = on.style.cut
        foot = y + height
        points = ((0, y), (width, y), (width, foot - cut), (width - cut, foot), (cut, foot), (0, foot - cut))
        on.shape(points, colour, edge)
        for index in range(7):  # stripes coming in from both sides
            for x in (8 + index * 9, width - 22 - index * 9):
                on.slant(x, y + 8, 4, height - 16, 9, _faded(ink, 25 + index * 22))
        on.text(width / 2, upper, f'{call} {who.upper()}'.strip(), 22, ink, 'middle', width - 170)
        on.text(width / 2, lower, small, 12, ink, 'middle', width - 170)


HILL_TOP = 62  # where the drivers begin


def draw_board(painter, width, height, view):
    """An arena event's drivers (core.board) in the HUD style's look: a taller box shows more of them, as Classic's."""
    if current_style().name == CLASSIC:
        return graphs.draw_board(painter, width, height, view)
    scale, rows, _tall = graphs.board_rows(width, height, view.least_rows)
    on, across, high = _begin(painter, scale), width / scale, height / scale
    board = view.board(rows)
    _board_head(on, across, high, board)
    teams = board.teams
    tall = (high - HILL_TOP - 4) / rows
    size = 12 if on.small else 15
    for row, driver in enumerate(board.rows):
        y = HILL_TOP + row * tall
        middle = y + tall / 2 - (1.5 if on.name == 'minimal' else 0)
        colour = GOLD if driver.bright else on.quiet if driver.faint else WHITE
        if driver.mine:
            on.own_row(0, y, across, tall, _faded(on.style.accent, 95) if on.name == TURBO else BAND)
        on.text(28, middle, str(driver.place), size, on.quiet, 'right')
        x, end = 38, across - 16
        if driver.team:
            on.mark(x - 2, middle, driver.team)
            x += 10
        end -= on.text(end, middle, driver.value, size, colour, 'right') + 8
        if driver.health is not None:
            end = min(end, across - 16 - graphs.HEALTH_ROOM) - graphs.HEALTH_WIDE
            fill, wide = graphs.health_colour(driver.health), graphs.HEALTH_WIDE
            if on.slanted:
                on.slant(end, middle - 4, wide, 8, 2, FAINT)
                if driver.health > 0:
                    on.slant(end, middle - 4, max(wide * driver.health, 4), 8, 2, fill)
            else:
                on.box(end, middle - 3, wide, 6, FAINT, 3)
                on.box(end, middle - 3, wide * driver.health, 6, fill, 3)
            end -= 8
        share = driver.share
        if share is None:
            pass
        elif on.name == TURBO:
            end = across - 132
            for index in range(10):
                lit = index < round(share * 10)
                on.slant(end + index * 6.5, middle - 4, 4.5, 8, 2, colour if lit else FAINT)
            end -= 6
        elif on.name == 'minimal':
            line = across - 16 - 38
            on.box(38, y + tall - 3.5, line, 1.5, (255, 255, 255, 50))
            on.box(38, y + tall - 3.5, line * share, 1.5, colour)
        on.text(x, middle, driver.name, size, colour, room=end - x)
    if teams:
        cell = (across - 16) / len(teams)
        for index, (team, value) in enumerate(teams):
            x, colour, short = 8 + index * cell, _team(team), TEAMS[team - 1][0]
            y, tab = high - tall - 2, tall - 4
            if on.slanted:
                on.slant(x, y, cell - 7, tab, 5, colour, on.team_edge(team))
            else:
                on.box(
                    x + 1, y, cell - 3, tab, colour, {'cockpit': tab / 2}.get(on.name, 2), on.team_edge(team)
                )
            text = f'{short} {value}' if len(teams) < 6 or len(value) < 3 else short
            middle = x + cell / 2 - (1 if on.slanted else 0)
            on.text(
                middle, y + tab / 2, text, 11 if on.small else 13, graphs._ink_on(colour), 'middle', cell - 12
            )
    painter.restore()


def _board_head(on, width, height, board):
    """The heading with the time left, and the line on what matters now with its note."""
    accent, bright, end = on.style.accent, board.bright, width - 12
    fill = QColor(GOLD) if bright else QColor(255, 255, 255, 30)
    ink, note = (DARK, DARK) if bright else (on.quiet, on.quiet)
    clock_ink, title_ink = WHITE, on.quiet
    head, status, sizes = 13, 43, (10 if on.small else 13, 15 if on.small else 20, 21, 13)
    if on.name == 'broadcast':
        on.panel(0, width, height)
        on.box(0, 0, width, 26, accent, on.style.radius)
        on.box(0, 26, width, 34, fill)
        title_ink = clock_ink = graphs._ink_on(accent)
        sizes = (15, 19, 22, 13)
    elif on.name == BROADCAST2:
        on.panel(12, width, height - 12)
        on.slant(0, 0, min(168, width * 0.6), 24, 7, accent)
        on.slant(4, 30, width - 16, 28, 8, fill)
        title_ink, status, sizes = graphs._ink_on(accent), 44, (15, 20, 20, 13)
    elif on.name == TURBO:
        on.panel(0, width, height, corner_at_head=True)
        on.box(on.style.cut, height - 2, width - 2 * on.style.cut, 2, accent)
        on.slant(6, 27, width - 20, 30, 8, fill)
        status, sizes = 42, (10, 16, 14, 9)
    elif on.name == 'cockpit':
        on.panel(0, width, height)
        on.box(8, 28, width - 16, 30, _faded(GOLD, 40) if bright else fill, 15, GOLD if bright else None)
        title_ink, ink, note = accent, GOLD if bright else on.quiet, on.quiet
        head, sizes = 15, (10, 14, 15, 10)
    else:
        on.box(4, 55, width - 8, 2, GOLD if bright else (255, 255, 255, 90), 1)
        ink, note, status, sizes = GOLD if bright else on.quiet, on.quiet, 38, (13, 20, 25, 13)
    left = 4 if on.name == 'minimal' else 14
    on.text(left, head, board.title, sizes[0], title_ink, room=width - 80)
    on.text(
        end,
        head + (3 if on.name == BROADCAST2 else 0),
        board.clock,
        sizes[1],
        clock_ink,
        'right',
        digits=True,
    )
    inset = 0 if on.name in ('minimal', 'broadcast') else 7
    if board.note:
        room = (end - left - inset) / 2
        end -= inset + on.text(end - inset, status, board.note, sizes[3], note, 'right', room) + 10
    words = board.status.upper() if on.slanted or on.name == 'broadcast' else board.status
    on.text(left + inset, status, words + board.more, sizes[2], ink, room=end - left - inset)


HEAD, ROW, ROW_LEAST, ROW_MOST = 32, 22, 16, 28  # a team's name, a player: usual, the least and the most
MARKS_MOST = 3  # goals or flags as so many signs; more as one and a number


def _grid(view, stack):
    """The teams in rows across the box: [[Side]]."""
    count = len(view.sides)
    across = 1 if stack else 2 if count <= 4 else 3 if count <= 9 else 4
    return [view.sides[at : at + across] for at in range(0, count, across)]


def draw_lineup(painter, width, height, view):
    """The Teams section (core.lineup) in every HUD style's look, from the samples the user chose: side by side, or one under
    another in a box taller than wide. As large as its width allows; with more players than fit, all of it smaller."""
    stack = lineup.stacked(width, height)
    usual = (lineup.LINEUP_STACK if stack else lineup.LINEUP_SIDE)[0]
    bands = _grid(view, stack)
    wide = usual * max(1.0, len(bands[0]) / (1 if stack else 2))
    counts = [max(1, *(len(side.members) for side in band)) for band in bands]
    fixed = len(bands) * (HEAD + 4) + 2
    scale = min(width / wide, height / (fixed + sum(counts) * ROW_LEAST))
    on, across, high = _begin(painter, scale), width / scale, height / scale
    tall = min(ROW_MOST, (high - fixed) / sum(counts))
    whole = fixed + sum(counts) * tall
    lifted = 4 if on.name == BROADCAST2 else 0  # its names stand out over the panel's head
    on.panel(lifted, across, whole - lifted, corner_at_head=True)
    if on.name == TURBO:  # no colour but the teams': the line at its foot in theirs
        cut = on.style.cut
        part = (across - 2 * cut) / len(view.sides)
        for index, side in enumerate(view.sides):
            on.box(cut + index * part, whole - 2, part, 2, _team(side.team))
    y = 0
    for band, count in zip(bands, counts):
        room = across / len(bands[0])
        for index, side in enumerate(band):
            mirrored = not stack and len(view.sides) == 2 and index == 1
            _side(on, index * room, y, room, tall, side, view.mark, mirrored)
        y += HEAD + 4 + count * tall
    painter.restore()


def _side(on, x, y, width, tall, side, mark, mirrored):
    """One team: its name and score on its colour, its players under it; `mirrored` from the right."""
    team = TEAMS[side.team - 1]
    colour, edge = team[2], on.team_edge(side.team)
    ink, name = graphs._ink_on(colour), team[1].upper()
    score = '' if side.score is None else str(side.score)
    near, far = ('right', 'left') if mirrored else ('left', 'right')
    inset = 17 if on.name == 'cockpit' else 12
    at, end = (x + width - inset, x + inset) if mirrored else (x + inset, x + width - inset)
    middle, size, score_ink = 14, 13 if on.small else 19, ink
    if on.name == CLASSIC:
        on.box(x, 0 + y, width, 26, colour, 0, edge)
        middle, size = 13, 17
    elif on.name == 'broadcast':
        on.box(x, y, width, 28, (0, 0, 0, 70))
        on.box(x + width - 6 if mirrored else x, y, 6, 28, colour, 0, edge)
        if score:
            on.box(x if mirrored else x + width - 30, y, 30, 28, PAPER)
            end = x + 15 if mirrored else x + width - 15
            far = 'middle'
        ink, score_ink, size = WHITE, DARK, 20
    elif on.name == 'cockpit':
        on.box(x + 5, y + 5, width - 10, 25, colour, 12.5, edge or on.style.edge or None)
        middle = 17.5
    elif on.name == 'minimal':
        on.box(x + 4, y + 24, width - 8, 3, colour, 1, edge)
        ink = score_ink = WHITE
        middle, size = 11, 20
    elif on.name == BROADCAST2:
        on.slant(x, y, width - 10, 28, 8, colour, edge)
        end -= 0 if mirrored else 2
    else:
        on.slant(x + 2, y + 3, width - 12, 25, 7, colour, edge)
        middle = 15.5
    taken = on.text(end, y + middle, score, size, score_ink, far, 26, digits=on.name == 'cockpit')
    on.text(at, y + middle, name, size, ink, near, width - 2 * inset - taken - 8)
    small = 11 if on.small else 14
    at, end = (x + width - 12, x + 12) if mirrored else (x + 12, x + width - 12)
    for row, member in enumerate(side.members):
        top = y + HEAD + row * tall
        centre = top + tall / 2
        if member.mine:
            on.own_row(
                x, top, width, tall, _faded(QColor(colour), 110) if on.name == TURBO and not edge else BAND
            )
        used = _marks(on, end, centre, member.count, mark, mirrored)
        on.text(at, centre, member.name, small, WHITE, near, width - 30 - used)


def _marks(on, x, middle, count, mark, mirrored):
    """A player's goals as small balls or flags as flags, from the row's end inwards; returns the room they take."""
    if not count or not mark:
        return 0
    step, way = 12, 1 if mirrored else -1
    signs = count if count <= MARKS_MOST else 1
    k = on.scale
    for index in range(signs):
        centre = x + way * (4 + index * step)
        if mark == 'ball':
            on.box(centre - 4.6, middle - 4.6, 9.2, 9.2, WHITE, 4.6, DARK)
            on.box(centre - 1.7, middle - 1.7, 3.4, 3.4, DARK, 1.7)
        else:
            graphs._small_flag(on.painter, (centre - 4) * k, (middle + 5) * k, 11 * k, GOLD, GOLD)
            on.painter.setPen(Qt.NoPen)
    used = signs * step
    if signs != count:
        used += 2 + on.text(
            x + way * (used + 1), middle, str(count), 12, WHITE, 'left' if mirrored else 'right'
        )
    return used
