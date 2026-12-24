"""Drawing the sections that are the same in every HUD style: the pedal graph and the lap line (from the Turbo style's
concepts, backlog 21), the Team score, the King of the hill and the Soccer score. What they show is turbohud.core.pedalgraph's and lapline's; the box's panel is drawn by the section's window.
"""

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF

from turbohud.core.class_registry import TEAMS
from turbohud.core.hill import countdown_text
from turbohud.core.hud import CAP_SHARE, HILL_SIZE, SOCCER_SIZE, TEAM_SCORE_SIZE, level_color
from turbohud.core.pedalgraph import SPAN
from turbohud.core.teamscore import TeamScoreView
from turbohud.core.turbo import LABEL_COLOUR
from turbohud.hud.painter import (
    AHEAD_COLOR,
    BEHIND_COLOR,
    CLEAR,
    LIFT_COLOR,
    cap_height,
    current_style,
    grounded,
    outlined_text,
    panel_edge,
    pick_colour,
    shaded,
    text_advance,
)
from turbohud.hud.turbo import DOT_EDGE, draw_heading_line

PEDALS_WIDTH, PEDALS_HEIGHT = 300, 136  # its box at scale 1 (hud.EVERY_RACE_SECTION)
TEAM_SCORE_WIDTH, TEAM_SCORE_HEIGHT = TEAM_SCORE_SIZE
HEADING_ROOM = 36  # of it, for the heading where the style has one (Turbo)
SIDE = 15.5  # at its sides
GRID = (110, 120, 148, 90)


def draw_pedals(painter, width, height, view, theme, heading='', accent='', panel=True):
    """The pedal graph in a box `width` x `height`, the newest at the right: the throttle a line, the brake a dashed one,
    so they are told apart without their colours too. `heading`: over it, on the style's stepped line in `accent`. `panel`: there is one behind it."""
    edge = panel_edge(current_style(), panel)
    usual = PEDALS_HEIGHT if heading else PEDALS_HEIGHT - HEADING_ROOM
    scale = min(width / PEDALS_WIDTH, height / usual)
    left, right = SIDE * scale, width - SIDE * scale
    top = (12 + (HEADING_ROOM if heading else 0)) * scale
    size = max(6, round(11 * scale))
    words = height - 10 * scale  # the legend's baseline
    foot = words - size * CAP_SHARE - 7 * scale
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    if heading:
        tall = max(6, round(17 * scale))
        outlined_text(painter, left, 23 * scale, heading, tall, pick_colour(theme, 'text'), edge)
        end = left + text_advance(heading, tall)
        draw_heading_line(painter, left, end, right, 23 * scale, tall, accent)
    for share in (0, 0.5, 1):
        y = top + share * (foot - top)
        painter.fillRect(QRectF(left, y - 0.5, right - left, 1), QColor(*GRID))
    line = max(1.5, 2.2 * scale)
    for pedal, colour, dashed in ((2, 'behind', True), (1, 'ahead', False)):
        # From the newest, so the dashes stand still while the line moves.
        points = [
            QPointF(right - sample[0] / SPAN * (right - left), foot - sample[pedal] * (foot - top))
            for sample in reversed(view.samples)
        ]
        pen = QPen(pick_colour(theme, colour), line)
        pen.setJoinStyle(Qt.RoundJoin)
        pen.setCapStyle(Qt.FlatCap)
        if dashed:
            pen.setDashPattern([2.4, 1.2])
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPolyline(QPolygonF(points))
    outline = edge if heading else QColor(theme.outline_color[:7])
    x = left
    for text, colour in (('Throttle', 'ahead'), ('Brake', 'behind')):
        outlined_text(painter, x, words, text, size, pick_colour(theme, colour), outline)
        x += text_advance(text, size) + 18 * scale
    last = f'last {SPAN:.0f} s'
    outlined_text(painter, right - text_advance(last, size), words, last, size, QColor(LABEL_COLOUR), outline)
    painter.restore()


LINE_WIDTH, LINE_HEIGHT = 375, 64  # the lap line's box at scale 1
LINE_NARROW = 200  # it is drawn smaller in a box narrower than this (at scale 1)
LINE_COLOUR = '#5b6380'
DOT_COLOURS = {'leader': '#b04bff', 'lapped': '#6fb7ff', 'other': '#e4e8f0'}
DOT_INK = '#0b0f16'
PIT_OPACITY = 0.45  # a car in the pits, as on the track map


def draw_lap_line(painter, width, height, view, theme, plain=False):
    """The lap line in a box `width` x `height`: a mark at the start, a dot with its place for each car, the player's
    larger in the Highlight colour. `plain`: on a panel, its words without an edge round them."""
    scale = min(width / LINE_NARROW, height / LINE_HEIGHT)
    left, right, y = 20 * scale, width - 20 * scale, height / 2 - 8 * scale
    size = max(6, round(11 * scale))
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    thick = max(1.5, 2 * scale)
    painter.fillRect(QRectF(left, y - thick / 2, right - left, thick), QColor(LINE_COLOUR))
    mark = 16 * scale
    painter.fillRect(QRectF(left - thick / 2, y - mark / 2, thick, mark), pick_colour(theme, 'text'))
    outline = panel_edge(current_style()) if plain else QColor(theme.outline_color[:7])
    words = y + 27 * scale
    outlined_text(painter, left, words, 'Start', size, QColor(LABEL_COLOUR), outline)
    finish = right - text_advance('Finish', size)
    outlined_text(painter, finish, words, 'Finish', size, QColor(LABEL_COLOUR), outline)
    for car in view.cars:
        radius = (11 if car.role == 'me' else 8.5) * scale
        at = QPointF(left + min(max(car.share, 0.0), 1.0) * (right - left), y)
        colour = QColor(shaded(theme.accent_color if car.role == 'me' else DOT_COLOURS[car.role]))
        painter.setOpacity(PIT_OPACITY if car.in_pit else 1.0)
        painter.setPen(QPen(QColor(*DOT_EDGE), max(1.0, 1.2 * scale)))
        painter.setBrush(colour)
        painter.drawEllipse(at, radius, radius)
        text = str(car.place)
        letters = max(6, round(radius * (1.3 if len(text) == 1 else 1.0)))
        ink = QColor('#ffffff' if car.role == 'leader' else DOT_INK)
        x = at.x() - text_advance(text, letters) / 2
        outlined_text(painter, x, y + cap_height(letters) / 2, text, letters, ink, CLEAR)
    painter.restore()


TEAM_SCORE_BACK = QColor(12, 14, 18, 210)  # the Team score's box, as in the samples (rgba(12, 14, 18, 0.82))
TEAM_SCORE_EDGE = '#6b7380'  # round a team's colour, so black shows on the dark box
TEAM_SCORE_LABEL = '#c9ced6'
LAST_SECONDS = 300_000  # 30 s (in 0.1 ms) from which a battle's time left is yellow
FLAGS_TAKEN = '#ffd000'  # a team's flags out of its base: the yellow of the flag over a carrier's name
TEAM_SCORE_INK = QColor(0, 0, 0, 200)  # round the words under the box, over the game


def _ink_on(colour):
    """Dark or white letters on a team's `colour`, by how light it is."""
    tint = QColor(colour)
    light = 0.299 * tint.red() + 0.587 * tint.green() + 0.114 * tint.blue()
    return QColor('#0c0e12' if light > 150 else '#ffffff')


def _small_flag(painter, x, y, size, colour, edge):
    """A flag on its pole, `size` high, its pole's foot at (x, y)."""
    unit = size / 14
    pole = QPolygonF(
        [QPointF(x, y), QPointF(x, y - size), QPointF(x + 1.4 * unit, y - size), QPointF(x + 1.4 * unit, y)]
    )
    cloth = QPolygonF(
        [
            QPointF(x + 1.4 * unit, y - size),
            QPointF(x + 10 * unit, y - size),
            QPointF(x + 8 * unit, y - size + 3 * unit),
            QPointF(x + 10 * unit, y - size + 6 * unit),
            QPointF(x + 1.4 * unit, y - size + 6 * unit),
        ]
    )
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor('#ffffff'))
    painter.drawPolygon(pole)
    painter.setPen(QPen(QColor(edge), max(1.0, 1.1 * unit)))
    painter.setBrush(QColor(colour))
    painter.drawPolygon(cloth)
    return 10 * unit  # its width


def draw_team_score(painter, width, height, view):
    """The Team score (core.teamscore) in a box `width` x `height`: with two teams, each team's name on its colour at
    either end and the scores between them, under each how many of its flags are taken (sample A the user chose on
    2026-12-22); with more, a strip of the teams in TSU's order, each with its score and its carriers. The player's team
    has a white line under its name."""
    scale = min(width / TEAM_SCORE_WIDTH, height / TEAM_SCORE_HEIGHT)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    if len(view.teams) == 2:
        _two_teams(painter, width, scale, view)
    else:
        _team_strip(painter, width, scale, view)
    painter.restore()


def _team_block(painter, rect, line, size, scale):
    painter.setPen(QPen(QColor(TEAM_SCORE_EDGE), 1))
    painter.setBrush(QColor(line.colour))
    painter.drawRect(rect)
    name = line.name.upper()
    x = rect.center().x() - text_advance(name, size) / 2
    outlined_text(
        painter, x, rect.center().y() + cap_height(size) / 2, name, size, _ink_on(line.colour), CLEAR
    )
    if (
        line.mine
    ):  # under the name: along the block's foot it made the block look shorter than the other (2026-12-23)
        wide, foot = text_advance(name, size), rect.center().y() + cap_height(size) / 2
        painter.fillRect(
            QRectF(rect.center().x() - wide / 2, foot + 5 * scale, wide, 2.5 * scale), _ink_on(line.colour)
        )


def _two_teams(painter, width, scale, view):
    top = f'FIRST TO {view.target}' if view.target else 'TEAM SCORE'
    bar, block = _score_bar(
        painter, width, scale, view.teams, top, f'ROUND {view.round}' if view.round else ''
    )
    if view.left is not None:  # the time left, hanging under the bar's middle
        middle, small, white = width / 2, max(6, round(11 * scale)), QColor('#ffffff')
        text, size = countdown_text(view.left), max(6, round(18 * scale))
        extra = 'EXTRA ' if view.extra else ''
        whole = text_advance(extra, small) + text_advance(text, size)
        pill = QRectF(middle - whole / 2 - 12 * scale, bar + 3 * scale, whole + 24 * scale, 28 * scale)
        painter.setPen(Qt.NoPen)
        painter.setBrush(grounded(TEAM_SCORE_BACK))
        painter.drawRoundedRect(pill, 6 * scale, 6 * scale)
        x, foot = middle - whole / 2, pill.center().y() + cap_height(size) / 2
        yellow = QColor(FLAGS_TAKEN)
        outlined_text(painter, x, foot, extra, small, yellow, CLEAR)
        x += text_advance(extra, small)
        colour = yellow if view.extra or view.left <= LAST_SECONDS else white
        outlined_text(painter, x, foot, text, size, colour, CLEAR)
    # Under each team: its flags at its base, or how many others carry.
    left, right = view.teams
    note = max(6, round(13 * scale))
    foot = bar + 8 * scale + cap_height(note)
    for line, centre in ((left, block / 2), (right, width - block / 2)):
        taken = view.taken(line)
        text = 'at base' if not taken else f'{taken} taken'
        colour = QColor(FLAGS_TAKEN if taken else TEAM_SCORE_LABEL)
        flag = 14 * scale
        gap = 5 * scale
        whole = 10 * flag / 14 + gap + text_advance(text, note)
        x = centre - whole / 2
        _small_flag(painter, x, foot + 1 * scale, flag, line.colour, FLAGS_TAKEN if taken else '#ffffff')
        outlined_text(painter, x + 10 * flag / 14 + gap, foot, text, note, colour, TEAM_SCORE_INK)


def _rounded(box, radius, head=True, foot=True):
    """The path of `box` with round corners at its head, its foot or both."""
    path = QPainterPath()
    # The round corners not wanted lie outside the box, cut off there.
    path.addRoundedRect(
        box.adjusted(0, 0 if head else -2 * radius, 0, 0 if foot else 2 * radius), radius, radius
    )
    whole = QPainterPath()
    whole.addRect(box)
    return path.intersected(whole)


def _score_bar(painter, width, scale, teams, top, under, under_size=15, square=False):
    """Two teams' names on their colours at either end, their scores and, in the middle, `top` over `under`. Returns its
    height and a team block's width. `square`: no round corners at its foot, as something follows right under it."""
    bar, block = 56 * scale, 112 * scale
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(TEAM_SCORE_BACK))
    box = QRectF(0, 0, width, bar)
    rounded = _rounded(box, 6 * scale, foot=not square)
    painter.drawPath(rounded)
    painter.save()
    painter.setClipPath(rounded)  # the team blocks inside its round corners
    left, right = teams
    name_size, big, small = max(6, round(17 * scale)), max(8, round(34 * scale)), max(6, round(11 * scale))
    _team_block(painter, QRectF(0, 0, block, bar), left, name_size, scale)
    _team_block(painter, QRectF(width - block, 0, block, bar), right, name_size, scale)
    painter.restore()
    white = QColor('#ffffff')
    middle = width / 2
    scores = bar / 2 + cap_height(big) / 2
    for line, centre in (
        (left, (block + middle) / 2 - 14 * scale),
        (right, (middle + width - block) / 2 + 14 * scale),
    ):
        text = str(line.score)
        outlined_text(painter, centre - text_advance(text, big) / 2, scores, text, big, white, CLEAR)
    outlined_text(
        painter,
        middle - text_advance(top, small) / 2,
        bar / 2 - 4 * scale,
        top,
        small,
        QColor(TEAM_SCORE_LABEL),
        CLEAR,
    )
    if under:
        size = max(6, round(under_size * scale))
        outlined_text(
            painter,
            middle - text_advance(under, size) / 2,
            bar / 2 + 4 * scale + cap_height(size),
            under,
            size,
            white,
            CLEAR,
        )
    return bar, block


def _team_strip(painter, width, scale, view):
    head, cells = 22 * scale, 56 * scale
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(TEAM_SCORE_BACK))
    painter.drawRoundedRect(QRectF(0, 0, width, head + cells), 6 * scale, 6 * scale)
    small = max(6, round(11 * scale))
    top = f'FIRST TO {view.target}' if view.target else 'TEAM SCORE'
    label = QColor(TEAM_SCORE_LABEL)
    outlined_text(painter, 10 * scale, head / 2 + cap_height(small) / 2, top, small, label, CLEAR)
    if view.round:
        text = f'ROUND {view.round}'
        outlined_text(
            painter,
            width - 10 * scale - text_advance(text, small),
            head / 2 + cap_height(small) / 2,
            text,
            small,
            label,
            CLEAR,
        )
    if view.left is not None:
        text = ('EXTRA ' if view.extra else '') + countdown_text(view.left)
        colour = QColor(FLAGS_TAKEN) if view.extra or view.left <= LAST_SECONDS else QColor('#ffffff')
        x = (width - text_advance(text, small)) / 2
        outlined_text(painter, x, head / 2 + cap_height(small) / 2, text, small, colour, CLEAR)
    across = width / max(len(view.teams), 1)
    name_size, big = max(6, round(13 * scale)), max(8, round(24 * scale))
    white = QColor('#ffffff')
    for index, line in enumerate(view.teams):
        x = index * across
        if line.mine:
            painter.fillRect(QRectF(x, head, across, cells), QColor(255, 255, 255, 28))
        painter.fillRect(QRectF(x + 3 * scale, head, across - 6 * scale, 5 * scale), QColor(line.colour))
        if line.colour.upper() == '#000000':
            painter.setPen(QPen(QColor(TEAM_SCORE_EDGE), 1))
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(QRectF(x + 3 * scale, head, across - 6 * scale, 5 * scale))
            painter.setPen(Qt.NoPen)
        middle = x + across / 2
        name = line.short
        mark = 0.0
        flag, count = 11 * scale, str(line.carriers)
        if line.carriers:  # its carriers beside its name, so ten teams still fit
            mark = 3 * scale + 10 * flag / 14 + 1.5 * scale + text_advance(count, small)
        left = middle - (text_advance(name, name_size) + mark) / 2
        name_foot = head + 12 * scale + cap_height(name_size)
        outlined_text(painter, left, name_foot, name, name_size, label, CLEAR)
        if line.carriers:
            fx = left + text_advance(name, name_size) + 3 * scale
            _small_flag(painter, fx, name_foot, flag, FLAGS_TAKEN, FLAGS_TAKEN)
            outlined_text(
                painter,
                fx + 10 * flag / 14 + 1.5 * scale,
                name_foot,
                count,
                small,
                QColor(FLAGS_TAKEN),
                CLEAR,
            )
        score = str(line.score)
        outlined_text(
            painter, middle - text_advance(score, big) / 2, head + cells - 7 * scale, score, big, white, CLEAR
        )


HILL_WIDTH = HILL_SIZE[0]
HILL_HEAD, HILL_STATUS, HILL_ROW = (
    30,
    36,
    22,
)  # the heights at scale 1: the heading, who is on the hill, a driver
HILL_GOLD = '#ffd000'  # what matters now, as who is on the hill and the flags taken


def _fitted(text, size, room):
    """`text`, cut with an ellipsis where it is wider than `room`."""
    if text_advance(text, size) <= room:
        return text
    while text and text_advance(text.rstrip() + '…', size) > room:
        text = text[:-1]
    return text.rstrip() + '…'


BOARD_TOP = HILL_HEAD + HILL_STATUS + 8  # all of a board but its rows


def board_rows(width, height, least):
    """(scale, rows, a row's height) of a board (core.board) in a box `width` x `height`: everything as large as both
    allow, and in a box taller than the usual shape more rows (reported by the user on 2026-12-23: made taller, it did
    not change), what is left over shared out between them. `least`: the rows it has room for at the least."""
    scale = min(width / HILL_WIDTH, height / (BOARD_TOP + least * HILL_ROW))
    room = height - BOARD_TOP * scale
    rows = max(least, int(room / (HILL_ROW * scale) + 0.01))
    return scale, rows, room / rows


def board_height(width, rows):
    """The height of a board `width` wide with just `rows` rows, its text as large as the width allows."""
    return math.ceil(width / HILL_WIDTH * (BOARD_TOP + rows * HILL_ROW))


HEALTH_COLOURS = {'ahead': AHEAD_COLOR, 'lift': LIFT_COLOR, 'behind': BEHIND_COLOR}
HEALTH_WIDE, HEALTH_ROOM = 40, 68  # a health bar in a board, and the room kept for the value after it


def health_colour(health):
    """The QColor of a car's health bar, 0 to 1, as the Vehicle status' (hud.level_color)."""
    return QColor(HEALTH_COLOURS[level_color(health)])


def draw_board(painter, width, height, view):
    """An arena event's drivers (core.board: the King of the hill, the Sumo, the Deathmatch, the Tag) in a box `width` x `height`: the heading with the
    time left, the line on what matters now, then the drivers in TSU's order, the bright ones in yellow with a bar at the left,
    those out grey, the player always among them on a lighter band. In a team event a line of the teams takes the last row. A
    taller box shows more of them (board_rows)."""
    scale, rows, tall = board_rows(width, height, view.least_rows)
    board = view.board(rows)
    side, right = 12 * scale, width - 12 * scale
    small, normal = max(6, round(11 * scale)), max(6, round(14 * scale))
    label, white, gold = QColor(TEAM_SCORE_LABEL), QColor('#ffffff'), QColor(HILL_GOLD)

    def words(x, middle, text, size, colour):
        outlined_text(painter, x, middle + cap_height(size) / 2, text, size, colour, CLEAR)

    def at_right(middle, text, size, colour, end=right):
        words(end - text_advance(text, size), middle, text, size, colour)
        return end - text_advance(text, size)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(TEAM_SCORE_BACK))
    painter.drawRoundedRect(QRectF(0, 0, width, height), 6 * scale, 6 * scale)
    middle = HILL_HEAD / 2 * scale
    end = right
    if board.clock:
        end = at_right(middle, board.clock, max(6, round(17 * scale)), white) - 8 * scale
    words(side, middle, _fitted(board.title, small, end - side), small, label)

    top = HILL_HEAD * scale
    painter.fillRect(
        QRectF(0, top, width, HILL_STATUS * scale),
        grounded((255, 208, 0, 46) if board.bright else (255, 255, 255, 18)),
    )
    middle, end = top + HILL_STATUS / 2 * scale, right
    if board.note:
        note = _fitted(board.note, small, (end - side) / 2)
        end = at_right(middle, note, small, label) - 10 * scale
    size = max(6, round(17 * scale))
    status = _fitted(board.status, size, end - side - text_advance(board.more, size))
    words(side, middle, status + board.more, size, gold if board.bright else label)

    teams = board.teams
    top += (HILL_STATUS + 4) * scale
    for driver in board.rows:
        middle = top + tall / 2
        colour = gold if driver.bright else label if driver.faint else white
        if driver.mine:
            painter.fillRect(QRectF(0, top, width, tall), QColor(255, 255, 255, 36))
        if driver.bright:
            painter.fillRect(QRectF(0, top + 2 * scale, 4 * scale, tall - 4 * scale), gold)
        at_right(middle, str(driver.place), normal, label, side + 18 * scale)
        x = side + 26 * scale
        if driver.team:
            painter.setPen(QPen(QColor(TEAM_SCORE_EDGE), 1))
            painter.setBrush(QColor(TEAMS[driver.team - 1][2]))
            painter.drawRect(QRectF(x, middle - 6 * scale, 5 * scale, 12 * scale))
            x += 11 * scale
        end = at_right(middle, driver.value, normal, colour)
        if driver.health is not None:
            end = min(end - 6 * scale, right - HEALTH_ROOM * scale) - HEALTH_WIDE * scale
            bar = QRectF(end, middle - 3 * scale, HEALTH_WIDE * scale, 6 * scale)
            painter.fillRect(bar, QColor(255, 255, 255, 50))
            bar.setWidth(bar.width() * driver.health)
            painter.fillRect(bar, health_colour(driver.health))
        words(x, middle, _fitted(driver.name, normal, end - x - 10 * scale), normal, colour)
        top += tall
    if teams:
        top = height - HILL_ROW * scale
        across = width / len(teams)
        size = small if len(teams) < 4 else max(6, round(9 * scale))
        for index, (team, value) in enumerate(teams):
            short, _name, colour = TEAMS[team - 1][:3]
            cell = QRectF(index * across, top, across, HILL_ROW * scale)
            painter.fillRect(cell.adjusted(2 * scale, 0, -2 * scale, -18 * scale), QColor(colour))
            text = f'{short} {value}' if len(teams) < 6 or len(value) < 3 else short
            words(cell.center().x() - text_advance(text, size) / 2, top + 13 * scale, text, size, white)
    painter.restore()


SOCCER_WIDTH, SOCCER_HEIGHT = SOCCER_SIZE
SOCCER_BAR, SOCCER_ROW = 56, 20  # the heights at scale 1: the score, a goal
SOCCER_ROWS = 3  # goals of each team in a box of the usual shape, more in a taller one


def soccer_rows(width, height):
    """(scale, rows, a row's height) of the Soccer score, as board_rows: a taller box shows more goals."""
    scale = min(width / SOCCER_WIDTH, height / SOCCER_HEIGHT)
    room = height - (SOCCER_HEIGHT - SOCCER_ROWS * SOCCER_ROW) * scale
    rows = max(SOCCER_ROWS, int(room / (SOCCER_ROW * scale) + 0.01))
    return scale, rows, room / rows


def draw_soccer(painter, width, height, view):
    """The Soccer score (core.soccer) in a box `width` x `height`: the Team score's bar with the match clock in its middle, and
    under each team its last goals, the scorer and the minute; for some seconds after a goal who scored it instead, on
    the team's colour. With more than two teams their strip, and the last goals in one list."""
    scale, rows, tall = soccer_rows(width, height)
    small, normal = max(6, round(11 * scale)), max(6, round(13 * scale))
    label, white = QColor(TEAM_SCORE_LABEL), QColor('#ffffff')
    clock = '' if view.left is None else countdown_text(view.left)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(TEAM_SCORE_BACK))
    two = len(view.teams) == 2
    bar = (SOCCER_BAR if two else 78) * scale
    # Under the bar only as much as the goals shown need: nothing before the first (the user, 2026-12-23: an empty panel
    # hung under a score of 0 - 0, as if broken). The box stays as it is.
    columns = [view.of(line.team) for line in view.teams] if two else [view.goals]
    if not two:  # only what is left under the taller strip
        rows = max(1, int((height - bar) / tall))
    shown = min(rows, max(len(goals) for goals in columns))
    follows = view.calling or shown > 0
    if shown and not view.calling:
        panel = QRectF(0, bar, width, min(height - bar, shown * tall + 8 * scale))
        painter.drawPath(_rounded(panel, 6 * scale, head=not two))
    if two:
        top = 'EXTRA TIME' if view.extra else f'FIRST TO {view.target}' if view.target else 'SOCCER'
        _score_bar(painter, width, scale, view.teams, top, clock, 19, square=follows)
    else:
        _team_strip(painter, width, scale, TeamScoreView(view.teams, view.target))
        size = max(6, round(15 * scale))
        x, foot = width - 10 * scale - text_advance(clock, size), 11 * scale + cap_height(size) / 2
        outlined_text(painter, x, foot, clock, size, white, CLEAR)
    if view.calling:
        _call_out(painter, QRectF(0, bar, width, height - bar), scale, *called_out(view))
        painter.restore()
        return
    across = width / len(columns)
    for column, goals in enumerate(columns):
        left, right = column * across + 12 * scale, (column + 1) * across - 12 * scale
        for row, goal in enumerate(goals[-rows:]):
            middle = bar + 4 * scale + (row + 0.5) * tall
            painter.fillRect(
                QRectF(left, middle - 6 * scale, 3 * scale, 12 * scale), QColor(TEAMS[goal.team - 1][2])
            )
            x, foot = left + 9 * scale, middle + cap_height(normal) / 2
            outlined_text(painter, x, foot, goal.minute, normal, label, CLEAR)
            x += 26 * scale
            name = _fitted(goal.name, normal, right - x)
            outlined_text(painter, x, foot, name, normal, label if not goal.scorer else white, CLEAR)
            x += text_advance(name, normal) + 6 * scale
            if goal.assist and right - x > 40 * scale:
                outlined_text(
                    painter, x, foot, _fitted(f'({goal.assist})', small, right - x), small, label, CLEAR
                )
    painter.restore()


def goal_details(goal, mph):
    """The line under a goal called out: how fast the ball went in, and the assist."""
    assist = f'Assist: {goal.assist}' if goal.assist else ''
    return '  ·  '.join(part for part in (goal.speed(mph), assist) if part)


EXTRA_TIME = 'EXTRA TIME!', 'Next goal wins'  # as TSU's own message has it
EXTRA_TIME_COLOUR = '#ffd21e'


def called_out(view):
    """What the Soccer score calls out: (colour, the call, who, the line under it): a goal, extra time as it begins,
    or the kickoff, a save or a clear."""
    goal, play = view.fresh, view.play
    if goal is None and play is not None and not view.extra_fresh:
        colour = TEAMS[play.team - 1][2] if play.team else EXTRA_TIME_COLOUR
        return colour, play.kind, play.name, play.speed(view.mph)
    if goal is None:
        return EXTRA_TIME_COLOUR, EXTRA_TIME[0], '', EXTRA_TIME[1]
    return TEAMS[goal.team - 1][2], goal.call, goal.scorer, goal_details(goal, view.mph)


def _call_out(painter, box, scale, colour, call, who, under):
    """A goal just scored: GOAL! and who scored it, its speed and the assist under it, on the colour of the team it counts
    for; or extra time."""
    colour = QColor(colour)
    painter.setPen(QPen(QColor(TEAM_SCORE_EDGE), 1))
    painter.setBrush(colour)
    painter.drawRoundedRect(box, 6 * scale, 6 * scale)
    ink, room = _ink_on(colour), box.width() - 24 * scale
    big, small = max(8, round(24 * scale)), max(6, round(14 * scale))
    call = f'{call}  {who}'.rstrip()
    lines = [(_fitted(call, big, room), big)] + ([(_fitted(under, small, room), small)] if under else [])
    gap = 9 * scale
    foot = box.center().y() - (sum(cap_height(size) for _text, size in lines) + gap * (len(lines) - 1)) / 2
    for text, size in lines:
        foot += cap_height(size)
        outlined_text(painter, box.center().x() - text_advance(text, size) / 2, foot, text, size, ink, CLEAR)
        foot += gap
