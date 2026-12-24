"""Drawing the Pitch map and the Pitch close-up (core.pitch), the same in every HUD style, from the samples the user chose from on
2026-12-23. The pitch itself stands still, so the map keeps it as an image (painter.kept_shape); only the cars and the ball
are drawn anew."""

import functools
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QTransform

from turbohud.core.class_registry import TEAMS
from turbohud.core.hud import PITCH_SIZES
from turbohud.core.pitch import BALL_HIGH, middle_between
from turbohud.hud.graphs import TEAM_SCORE_BACK, TEAM_SCORE_INK
from turbohud.hud.painter import cap_height, grounded, kept_shape, outlined_text, text_advance

GRASS, STRIPE = '#2f7a3b', (255, 255, 255, 18)
STRIPES = 10
CLOSE_GRASS = (40, 74, 52, 170)
LINE = {'grass': '#dbe8dc', 'dark': '#7d858e', 'lines': '#f2f5f2', 'close': '#8fa396'}
WALL = {'grass': '#f4f8f4', 'dark': '#a4acb5', 'lines': '#f2f5f2', 'close': '#b9c7bd'}
BLOCK = {'grass': '#1d4d27', 'dark': '#565e68', 'lines': '#8b938c', 'close': '#54665a'}
INK = '#05070e'
MINE = '#ffd000'
MINE_YELLOW = '#ffffff'  # on a yellow car of the player's own
YELLOW = 3  # its team's number
DARK_TEAM, DARK_EDGE = 70, '#d5dbe2'  # a team's colour darker than this (Black, Green) gets a light edge
END_TINT = 0.45  # the lying pitch's ends are tinted over this share of a half
CLOSE_REACH = 36.0  # units from the middle of the close-up to its nearer sides
AROUND = 2.0  # units kept round the close-up's image
GROUND_MOST = 2048  # and its longest side, in pixels
CLOSE_DOWN = 0.62  # the player's car stands this far down it: more room ahead


def team_colour(team):
    return QColor(TEAMS[team - 1][2]) if 1 <= team <= len(TEAMS) else QColor('#b8bec6')


@functools.lru_cache(maxsize=8)
def _paths(pitch):
    """(walls, lines, blocks) of a pitch as paths in its own units, up being up (Qt's y runs down)."""

    def path(shapes):
        made = QPainterPath()
        made.setFillRule(Qt.WindingFill)
        for shape in shapes:
            made.addPolygon(QPolygonF([QPointF(u, -v) for u, v in shape]))
            made.closeSubpath()
        return made

    return path([pitch.walls]), path(pitch.lines), path(pitch.blocks)


def _paint_pitch(painter, pitch, to, look, scale):
    """The pitch itself, `to` a QTransform from its units (v down) to the box."""
    walls, lines, blocks = (to.map(path) for path in _paths(pitch))
    left, foot, right, head = pitch.bounds
    painter.save()
    painter.setPen(Qt.NoPen)
    painter.save()
    painter.setClipPath(walls, Qt.IntersectClip)
    grass = grounded(GRASS)
    if look in ('grass', 'close'):
        painter.fillPath(walls, grass if look == 'grass' else grounded(CLOSE_GRASS))
        long = (head - foot) / STRIPES
        for at in range(0, STRIPES, 2):
            stripe = QRectF(left, -(foot + (at + 1) * long), right - left, long)
            painter.fillPath(to.map(_rect_path(stripe)), grounded(STRIPE))
    if look in ('dark', 'close'):
        for goal in pitch.goals:
            u, v = middle_between(*goal.ends)
            strong, clear = team_colour(goal.team), team_colour(goal.team)
            strong.setAlpha(95 if look == 'dark' else 70)
            clear.setAlpha(0)
            shade = QLinearGradient(
                to.map(QPointF(u, -v)), to.map(QPointF(u * (1 - END_TINT), -v * (1 - END_TINT)))
            )
            shade.setColorAt(0, strong)
            shade.setColorAt(1, clear)
            painter.fillPath(walls, shade)
    line, wall = QColor(LINE[look]), QColor(WALL[look])
    thin = max(0.7, 0.8 * scale)
    # Over the game itself the lines are on a dark edge: the less grass, the more of it.
    edge = QColor(0, 0, 0, {'lines': 120, 'grass': round(120 * (1 - grass.alphaF()))}.get(look, 0))
    if edge.alpha():
        painter.setPen(_round_pen(edge, thin + 2.4 * scale))
        painter.drawPath(lines)
    painter.setPen(_round_pen(line, thin))
    painter.setBrush(line)
    painter.drawPath(lines)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(BLOCK[look]))
    painter.drawPath(blocks)
    painter.restore()
    painter.setBrush(Qt.NoBrush)
    if edge.alpha():
        painter.setPen(_round_pen(edge, 4 * scale))
        painter.drawPath(walls)
    painter.setPen(_round_pen(wall, 1.6 * scale))
    painter.drawPath(walls)
    for goal in pitch.goals:
        net = to.map(QPolygonF([QPointF(u, -v) for u, v in goal.net]))
        colour = team_colour(goal.team)
        dark = colour.value() < DARK_TEAM
        painter.setPen(QPen(QColor(DARK_EDGE) if dark else colour.lighter(125), 1.8 * scale))
        colour.setAlpha(190)
        painter.setBrush(colour)
        painter.drawPolygon(net)
    painter.restore()


@functools.lru_cache(maxsize=2)
def _ground_image(pitch, fit, scale, ratio, _grass):
    """The close-up's pitch, upright, `fit` pixels to a unit: turned as an image, as drawing hundreds of lines anew at every
    frame took up to 70 ms."""
    left, foot, right, head = pitch.bounds
    wide, tall = (right - left + 2 * AROUND) * fit, (head - foot + 2 * AROUND) * fit
    ratio *= min(1.0, GROUND_MOST / (max(wide, tall) * ratio))
    image = QImage(math.ceil(wide * ratio), math.ceil(tall * ratio), QImage.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(ratio)
    image.fill(0)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    to = QTransform()
    to.scale(fit, fit)
    to.translate(AROUND - left, AROUND + head)
    _paint_pitch(painter, pitch, to, 'close', scale)
    painter.end()
    return image


def _round_pen(colour, width):
    return QPen(colour, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _rect_path(rect):
    path = QPainterPath()
    path.addRect(rect)
    return path


def _paint_car(painter, at, degrees, size, car, scale):
    painter.save()
    painter.translate(at)
    painter.rotate(degrees)
    size *= 1.2 if car.mine else 1
    shape = [(0, -size), (size * 0.72, size * 0.8), (0, size * 0.42), (-size * 0.72, size * 0.8)]
    colour = team_colour(car.team)
    if car.mine:
        edge = MINE_YELLOW if car.team == YELLOW else MINE
    else:
        edge = DARK_EDGE if colour.value() < DARK_TEAM else INK
    painter.setPen(QPen(QColor(edge), (2.2 if car.mine else 1.1) * scale))
    painter.setBrush(colour)
    painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in shape]))
    painter.restore()


def _paint_ball(painter, at, height, radius, scale):
    """The ball: the higher the larger, away from its shadow on the ground, a dotted line between."""
    high = min(height / BALL_HIGH, 1.0)
    up = high * radius * 3.4
    middle = at + QPointF(up * 0.35, -up)
    if high > 0.03:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 150))
        painter.drawEllipse(at, radius, radius * 0.62)
        painter.setPen(QPen(QColor(255, 255, 255, 150), scale, Qt.DotLine))
        painter.drawLine(at, middle)
    radius *= 1 + high * 0.8
    painter.setPen(QPen(QColor(INK), 1.3 * scale))
    painter.setBrush(QColor('#ffffff'))
    painter.drawEllipse(middle, radius, radius)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(INK))
    for turn in range(5):
        angle = math.radians(turn * 72 - 90)
        spot = QPointF(0.68 * radius * math.cos(angle), 0.68 * radius * math.sin(angle))
        painter.drawEllipse(middle + spot, 0.17 * radius, 0.17 * radius)
    painter.drawEllipse(middle, 0.27 * radius, 0.27 * radius)


def _panel(painter, width, height, scale):
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(TEAM_SCORE_BACK))
    painter.drawRoundedRect(QRectF(0, 0, width, height), 6 * scale, 6 * scale)


def draw_pitch(painter, width, height, view, look):
    """The Pitch map in a box `width` x `height`: upright, or lying in a box wider than tall. Its sides are those of
    TSU's Soccer camera (PitchView.turned), its left at the bottom of an upright one."""
    scale = min(width, height) / min(PITCH_SIZES['pitchmap'])
    lying = width > height
    left, foot, right, head = view.pitch.bounds
    wide, tall = (head - foot, right - left) if lying else (right - left, head - foot)
    margin = 6 * scale
    fit = max(min((width - 2 * margin) / max(wide, 1), (height - 2 * margin) / max(tall, 1)), 0.01)
    turn = (90 if lying else 0) + (180 if view.turned else 0)
    to = QTransform()
    to.translate(width / 2, height / 2)
    to.rotate(turn)
    to.scale(fit, fit)
    to.translate(-(left + right) / 2, (foot + head) / 2)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)

    def still(inside):
        inside.setRenderHint(QPainter.Antialiasing)
        if (
            look == 'dark'
        ):  # the grass is its own ground: the box's strength is the grass's alone (the user, 2026-12-23)
            _panel(inside, width, height, scale)
        _paint_pitch(inside, view.pitch, to, look, scale)

    key = ('pitch', view.pitch, look, turn, grounded(TEAM_SCORE_BACK).rgba())
    kept_shape(painter, key, QRectF(0, 0, width, height), still)
    painter.setClipRect(QRectF(0, 0, width, height), Qt.IntersectClip)
    for car in view.cars:
        heading = math.degrees(math.atan2(*car.way)) + turn
        _paint_car(painter, to.map(_point(car.place)), heading, 7 * scale, car, scale)
    for ball in view.balls:
        _paint_ball(painter, to.map(_point(ball.place)), ball.height, 5.5 * scale, scale)
    painter.restore()


def _point(place):
    return QPointF(place[0], -place[1])


def draw_close(painter, width, height, view):
    """The Pitch close-up in a box `width` x `height`: the pitch round the player's car, turning with it, and at the edge
    where the ball and the goal to shoot at are, with how far, while they are off it. Nothing without a car."""
    me = view.me
    if me is None:
        return
    scale = min(width, height) / min(PITCH_SIZES['pitchclose'])
    turn = -math.degrees(math.atan2(*me.way))
    fit = min(width, height) / 2 / CLOSE_REACH
    centre = QPointF(width / 2, height * CLOSE_DOWN)
    to = QTransform()
    to.translate(centre.x(), centre.y())
    to.rotate(turn)
    to.scale(fit, fit)
    to.translate(-me.place[0], me.place[1])
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    _panel(painter, width, height, scale)
    inner = QRectF(0, 0, width, height).adjusted(4 * scale, 4 * scale, -4 * scale, -4 * scale)
    clip = QPainterPath()
    clip.addRoundedRect(inner, 5 * scale, 5 * scale)
    painter.save()
    painter.setClipPath(clip, Qt.IntersectClip)
    device = painter.device()
    ratio = device.devicePixelRatioF() if device is not None else 1.0
    ground = _ground_image(view.pitch, fit, scale, ratio, grounded(CLOSE_GRASS).rgba())
    left, _foot, _right, head = view.pitch.bounds
    painter.save()
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.setTransform(to, True)
    painter.scale(1 / fit, 1 / fit)
    painter.drawImage(QPointF((left - AROUND) * fit, (-head - AROUND) * fit), ground)
    painter.restore()
    for car in view.cars:
        heading = math.degrees(math.atan2(*car.way)) + turn
        _paint_car(painter, to.map(_point(car.place)), heading, 10 * scale, car, scale)
    off = []
    for ball in view.balls:
        at = to.map(_point(ball.place))
        if inner.adjusted(4, 4, -4, -4).contains(at):
            _paint_ball(painter, at, ball.height, 8 * scale, scale)
        else:
            off.append((at, ball.place, None))
    painter.restore()
    goal = view.target
    if goal is not None:
        middle = middle_between(*goal.ends)
        at = to.map(_point(middle))
        if not inner.contains(at):
            off.append((at, middle, goal))
    taken = []
    for at, place, goal in off:
        _paint_edge_mark(painter, inner, centre, at, math.dist(me.place, place), goal, scale, taken)
    painter.restore()


def _paint_edge_mark(painter, inner, centre, at, far, goal, scale, taken):
    """A mark where the line to something off the close-up leaves it: a goal's bar in its team's colour or a ball, its
    distance beside it, not over one already there (`taken`)."""
    room = 11 * scale
    inside = inner.adjusted(room, room, -room, -room)
    dx, dy = at.x() - centre.x(), at.y() - centre.y()
    reach = []
    if abs(dx) > 1e-6:
        reach.append(((inside.right() if dx > 0 else inside.left()) - centre.x()) / dx)
    if abs(dy) > 1e-6:
        reach.append(((inside.bottom() if dy > 0 else inside.top()) - centre.y()) / dy)
    share = min(reach, default=0.0)
    x, y = centre.x() + dx * share, centre.y() + dy * share
    painter.save()
    painter.translate(x, y)
    painter.rotate(math.degrees(math.atan2(dx, -dy)))
    painter.setBrush(QColor('#ffffff'))
    painter.setPen(QPen(QColor(INK), scale))
    tip = QPolygonF([QPointF(a * scale, b * scale) for a, b in ((0, -11), (6, -4), (-6, -4))])
    painter.drawPolygon(tip)
    if goal is not None:
        painter.setPen(QPen(QColor('#ffffff'), 1.5 * scale))
        painter.setBrush(team_colour(goal.team))
        painter.drawRect(QRectF(-13 * scale, -3 * scale, 26 * scale, 8 * scale))
    painter.restore()
    if goal is None:
        _paint_ball(painter, QPointF(x, y), 0.0, 6 * scale, scale)
    text, size = f'{far:.0f} m', max(6, round(11 * scale))
    wide, tall = text_advance(text, size), cap_height(size)
    left = min(max(x - wide / 2, inner.left() + 3 * scale), inner.right() - 3 * scale - wide)
    below = y < inner.center().y()
    step = (tall + 5 * scale) * (1 if below else -1)
    foot = y + 10 * scale + tall if below else y - 10 * scale
    while any(
        abs(foot - other) < tall + 3 and left < right and start < left + wide for other, start, right in taken
    ):
        foot += step
    taken.append((foot, left, left + wide))
    outlined_text(painter, left, foot, text, size, QColor('#ffffff'), TEAM_SCORE_INK)
