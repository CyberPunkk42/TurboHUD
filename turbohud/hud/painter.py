import math
import sys
import time
from collections import OrderedDict
from dataclasses import replace
from functools import cache, lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
    QTextLayout,
)

from turbohud.core.arrows import DOWN, SETTLED, UP, points_shown, turn_at
from turbohud.core.hud import (
    BAR_BRAKE,
    BAR_DELTA_LABEL,
    BAR_LAP_LABEL,
    BAR_THROTTLE,
    CAP_SHARE,
    COLUMN_GAP,
    FLAG_WIDTH,
    FUEL_WIDTH,
    GAUGE_STROKE,
    LAP_LABEL,
    LEADER_BADGE,
    MARGIN,
    MOVED_ARROW,
    PENALTY_LABEL,
    TYRE_WIDTH,
    before_right,
    blend,
    first_column,
    fitted_name,
    forget_measures,
    fuel_room,
    gear_blend,
    lead_right,
    level_color,
    middle_right,
    moved_width,
    overall_right,
    penalty_parts,
    points_right,
    rule_height,
    sectors_width,
    shade,
    snug_width,
    speed_label,
    standing_change,
    standing_width,
    steady_text,
    tag_left,
    tyre_right,
    unused_dropped,
)
from turbohud.core.styles import (
    BROADCAST2,
    CARD_FULL_LEAST,
    CLASSIC,
    ITALIC,
    NO_LAP,
    PILL_TEXT,
    SEGMENTS,
    SHADOW_OUTLINE,
    STYLES,
    TINT_DEFAULT,
    TURBO,
    TURBO_INK,
    card_parts,
    dot_centres,
    line_band,
    lit_count,
    minimal_delta_layout,
    pill_parts,
    pills_layout,
    position_part,
    second_panel,
    segment_boxes,
    segment_shares,
    tinted,
)

# On Linux the desktop's default font may be a monospace or icon font; prefer a plain
# sans-serif one. Qt uses the first that is installed. Windows and macOS keep their
# system font, which draws well.
AHEAD_COLOR = '#5ee07a'  # the delta when faster than the best lap
BAR_OFF = (110, 110, 110, 170)  # a pedal bar with no input: grey
LIFT_COLOR = '#ffe14d'  # the speed while lifting (no throttle, no brake)
DRAFT_COLOR = '#5ec8ff'  # the slipstream (draft section)
BEHIND_COLOR = '#ff6b6b'  # and when slower
DELTA_BAR_TRACK = (0, 0, 0, 130)  # behind the delta bar's fill
DELTA_BAR_INSET = 2  # pixels between the delta bar and its box
DELTA_BAR_TEXT = 0.6  # the delta's text height, as a share of the bar's
LINUX_FAMILIES = ['Noto Sans', 'DejaVu Sans', 'Liberation Sans', 'Cantarell', 'Ubuntu', 'Arial']


# The player's own font (asked for by the user on 2026-11-16): a family from the font files in
# customization/fonts (load_font_files), or '' for the system's. set_family changes it. Since
# 2026-11-20 (asked for by the user) a section can have a font of its own: `using` draws and
# measures in it, and every kept text is kept by its font, so sections in different fonts share
# the caches without mixing (a text kept once per font in use).
_family = ''
_active = []  # the fonts `using` set, innermost last; none: the global one (_family)
_loaded = {}  # font file path -> the families it holds, once given to Qt


def load_font_files(paths):
    """Give Qt the font files at `paths` (each once): {family: file name} of those it could read,
    sorted by name. A file Qt cannot read is left out (and logged by the caller)."""
    families, new = {}, False
    for path in sorted(str(p) for p in paths):
        if path not in _loaded:
            loaded = QFontDatabase.addApplicationFont(path)
            _loaded[path] = tuple(QFontDatabase.applicationFontFamilies(loaded)) if loaded >= 0 else ()
            new = new or bool(_loaded[path])
        for family in _loaded[path]:
            families.setdefault(family, path.replace('\\', '/').rsplit('/', 1)[-1])
    if new:
        forget_fonts()
    return dict(sorted(families.items(), key=lambda item: item[0].lower()))


def files_of(families, folder):
    """The font files in `folder` that hold any of `families` (load_font_files): a family can be in several, one for each weight."""
    return sorted(
        Path(path)
        for path, held in _loaded.items()
        if Path(path).parent == Path(folder) and Path(path).is_file() and set(held) & set(families)
    )


# A shipped font the systems name differently: Windows leaves the width out of Saira Expanded's family, macOS keeps it.
# Asked for as Saira alone, the Mac drew the whole Turbo style in its own font (found on 2026-12-18).
OTHER_NAMES = {'Saira': 'Saira Expanded'}


def known_family(family):
    """`family` as this system names it, of the font files loaded (load_font_files)."""
    other = OTHER_NAMES.get(family)
    names = {name for found in _loaded.values() for name in found}
    return other if other in names and family not in names else family


def forget_fonts():
    """Forget every text measured and drawn, by font: a family asked for before its file was loaded was
    measured in Qt's stand-in font, wider or narrower (seen by the user on 2026-12-06: the Broadcast
    Standings' box sized in a stand-in for Barlow Condensed, its text then drawn narrower in it)."""
    global _pieces_size
    for cached in (
        _hud_font,
        _metrics,
        _advance,
        _steady_advance,
        _path,
        _cap,
        _ink,
        _width,
        _even_digits,
        _number_places,
    ):
        cached.cache_clear()
    _pieces.clear()
    _pieces_size = 0
    _forget_shapes()
    forget_measures()


def font_family():
    """The font family the HUD draws with now: a section's own while `using` it, else the global
    one; '' for the system's."""
    return _active[-1] if _active else _family


def global_family():
    """The global font family (set_family), whatever section is drawn: '' for the system's."""
    return _family


def set_family(family):
    """Draw the HUD with `family` ('' for the system's font) where a section has no font of its
    own; True if it changed. The kept texts are kept by font, so none is wrong; the box heights
    measured in the global font are forgotten, so the boxes can be fitted again."""
    global _family
    if family == _family:
        return False
    _family = family
    forget_measures()
    return True


class using:
    """`with using(family):` measures and draws in `family` ('' the system's font), a section's
    own; None: the global one. They nest: the innermost counts."""

    def __init__(self, family):
        self.family = family

    def __enter__(self):
        _active.append(_family if self.family is None else self.family)
        return self

    def __exit__(self, *_exc):
        _active.pop()
        return False


_shades = []  # the colour maps `colours` set, innermost last; none: TurboHUD's own colours


class colours:
    """`with colours(mapping):` draws a section's colours as `mapping` (hud.COLOUR_BLIND, or {} for
    TurboHUD's own) says: its colour-blind choice (asked for by the user on 2026-11-21). They nest."""

    def __init__(self, mapping):
        self.mapping = mapping or {}

    def __enter__(self):
        _shades.append(self.mapping)
        return self

    def __exit__(self, *_exc):
        _shades.pop()
        return False


def shaded(colour):
    """`colour` ('#rrggbb') as the section drawn now draws it (`colours`)."""
    if _shades and _shades[-1]:
        return shade(colour, _shades[-1])
    if _styles and _styles[-1].name == TURBO:
        return TURBO_SHADES.get(colour.lower(), colour)
    return colour


# The colours with a meaning as the Turbo style draws them: the same hues, stronger, as in its concepts. Colour-blind
# friendly colours go first (shaded).
TURBO_SHADES = {
    '#5ee07a': '#2ee06a',  # green: better, gaining
    '#3ecf7a': '#2ee06a',
    '#ffe14d': '#ffd000',  # yellow
    '#ffd65a': '#ffd000',  # the Highlight colour as it comes (Theme.accent_color); one of the player's own stays
    '#c9a227': '#ffd000',  # a sector slower than the driver's best
    '#ff6b6b': '#ff4d5e',  # red: losing
    '#c77dff': '#bb5cff',  # purple: the fastest of all
}


_styles = []  # the styles `styled` set, innermost last; none: Classic


PANEL_EDGE = (5, 7, 14)  # the dark edge round the Turbo style's text where its panel is see-through
DARK_INK = 90  # text darker than this (QColor.lightness) is on a coloured block: no dark edge
PANEL_CLEAR = 0.45  # it is whole once this much of the panel is clear, as in the concepts


def panel_edge(style, shown=True):
    """The dark edge (a QColor) of text on the Turbo style's panel: none on a solid one, stronger the clearer its tint,
    whole without a panel (`shown` False), so it stays readable on a bright track (the user, 2026-12-18, as in the
    concepts). CLEAR in the other styles."""
    if style.name != TURBO:
        return CLEAR
    solid = style.panel[3] / 255 if shown and style.panel else 0.0
    return QColor(*PANEL_EDGE, round(255 * min(1.0, (1 - solid) / PANEL_CLEAR)))


class styled:
    """`with styled(style):` draws bars, tire rings and the delta bar in a section's HUD style
    (turbohud.core.styles, asked for by the user on 2026-12-06). They nest."""

    def __init__(self, style):
        self.style = style

    def __enter__(self):
        _styles.append(self.style)
        return self

    def __exit__(self, *_exc):
        _styles.pop()
        return False


_grounds = [None]


class grounds:
    """`with grounds(strength):` draws the boxes of a flag, a banner or a drawing (hud.has_tint: no tint of their own) at
    the section's own tint strength, 0 to 100 (asked for by the user on 2026-12-23); None: as made. They nest."""

    def __init__(self, strength):
        self.strength = strength

    def __enter__(self):
        _grounds.append(self.strength)
        return self

    def __exit__(self, *_exc):
        _grounds.pop()
        return False


def grounded(colour):
    """A box's `colour` ('#rrggbb', a tuple or a QColor) as a QColor at the strength of `grounds`."""
    colour = QColor(*colour) if isinstance(colour, tuple) else QColor(colour)
    return colour if _grounds[-1] is None else QColor(*tinted(colour.getRgb(), _grounds[-1]))


def _ground_edge(color, outline):
    """The outline of light text over a box fading away (grounds): dark, stronger the clearer the box, as panel_edge."""
    strength = _grounds[-1]
    if strength is None or strength >= TINT_DEFAULT or color.lightness() < DARK_INK:
        return outline
    alpha = round(255 * min(1.0, (1 - strength / TINT_DEFAULT) / PANEL_CLEAR))
    return QColor(*PANEL_EDGE, alpha) if alpha > outline.alpha() else outline


def current_style():
    """The Style the section drawn now is in (`styled`); Classic outside one."""
    return _styles[-1] if _styles else STYLES[CLASSIC]


def angular_path(rect, cut):
    """Broadcast Pro's panel (Style.cut): `rect` (a QRectF) as a parallelogram leaning as a forward slash, as
    the concept's "Apex Slash" graphics: its top `cut` pixels right of its bottom at both ends (the top left and
    bottom right corners cut off), no more than half its height or width."""
    cut = max(0.0, min(cut, rect.height() / 2, rect.width() / 2))
    x, y, r, b = rect.left(), rect.top(), rect.right(), rect.bottom()
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(x + cut, y), QPointF(r, y), QPointF(r - cut, b), QPointF(x, b)]))
    path.closeSubpath()
    return path


def rail_path(rect, cut, width):
    """The rail down the left edge of angular_path(rect, cut), `width` pixels wide, leaning with that edge."""
    cut = max(0.0, min(cut, rect.height() / 2, rect.width() / 2))
    x, y, b = rect.left(), rect.top(), rect.bottom()
    path = QPainterPath()
    path.addPolygon(
        QPolygonF([QPointF(x + cut, y), QPointF(x + cut + width, y), QPointF(x + width, b), QPointF(x, b)])
    )
    path.closeSubpath()
    return path


def slanted_path(left, top, right, bottom, slant, lean_left=0.0):
    """A Broadcast Pro slab or block: from `left` to `right`, its right end leaning as a forward slash (its top
    right at `right`, its bottom right `slant` further left), its left end straight, or leaning the same way by
    `lean_left` (its top left that far right of its bottom left)."""
    path = QPainterPath()
    path.addPolygon(
        QPolygonF(
            [
                QPointF(left + lean_left, top),
                QPointF(right, top),
                QPointF(right - slant, bottom),
                QPointF(left, bottom),
            ]
        )
    )
    path.closeSubpath()
    return path


def banner_slant(height, margin):
    """How far a Broadcast Pro banner's right end leans: a share of its height, never more than the margin
    its text keeps from the end, so no letter is cut by the slant."""
    return max(2.0, min(height * 0.3, margin * 0.9))


SEGMENT_OFF = (255, 255, 255, 40)  # a Broadcast bar's unlit cell
PILL_TRACK = (255, 255, 255, 34)  # a Cockpit bar's track
CELL_OFF = (35, 40, 56, 235)  # a Turbo bar's unlit cell
CELL_SHAPE = 1.25  # a Turbo bar's cell and the gap after it, in the bar's thickness: square cells
CELL_GAP = 0.22  # that gap, as a share of a cell
LINE_TRACK = (255, 255, 255, 95)  # a Minimal line's, and its unlit rev lights
LINE_UNDER = (0, 0, 0, 90)  # under a Minimal line, so it reads on a light road or sky


def draw_cells(painter, rect, fill, colour, across=True, steps=False):
    """A Turbo bar: square cells, as many as fit, lit `fill` (0 to 1) in `colour` from the left, or from the bottom
    with `across` False; with `steps` each cell whole or not at all (rev lights)."""
    long, thick = (rect.width(), rect.height()) if across else (rect.height(), rect.width())
    count = max(4, round(long / max(1.0, thick * CELL_SHAPE)))
    lit = lit_count(fill, count)
    shares = [float(index < lit) for index in range(count)] if steps else segment_shares(fill, count)
    for (at, size), share in zip(segment_boxes(0, long, count, CELL_GAP), shares):
        if across:
            cell = QRectF(rect.x() + at, rect.y(), size, thick)
            part = QRectF(cell.x(), cell.y(), size * share, thick)
        else:
            cell = QRectF(rect.x(), rect.bottom() - at - size, thick, size)
            part = QRectF(cell.x(), cell.bottom() - size * share, thick, size * share)
        painter.fillRect(cell, QColor(*CELL_OFF))
        if share > 0:
            painter.fillRect(part, colour)


def _styled_bar(painter, rect, fill, colour, across=True, steps=False):
    """A bar in the current style (not Classic), lit `fill` (0 to 1) in `colour` from its left, or
    from its bottom with `across` False (the pedals). In cells (Broadcast) the last lit cell is lit in
    part, so the bar drains smoothly; with `steps` (rev lights) each cell is lit whole or not at all."""
    style = current_style()
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    if style.bars == 'cells':
        draw_cells(painter, rect, fill, colour, across, steps)
    elif style.bars == 'segments':
        count = SEGMENTS
        if steps:
            lit = lit_count(fill, count)
            shares = [1.0 if index < lit else 0.0 for index in range(count)]
        else:
            shares = segment_shares(fill, count)
        if across:
            boxes = [
                QRectF(x, rect.y(), w, rect.height()) for x, w in segment_boxes(rect.x(), rect.width(), count)
            ]
        else:  # lit from the bottom: the first box is the lowest
            boxes = [
                QRectF(rect.x(), rect.bottom() - (y - rect.y()) - h, rect.width(), h)
                for y, h in segment_boxes(rect.y(), rect.height(), count)
            ]
        # Broadcast Pro's cells lean as its panels do (Style.cut, asked for by the user on 2026-12-10: a TV look).
        lean = style.cut and across
        for box, share in zip(boxes, shares):
            cell = angular_path(box, min(box.height() * 0.7, box.width() * 0.35)) if lean else None
            if share < 1:
                painter.setBrush(QColor(*SEGMENT_OFF))
                if cell is not None:
                    painter.drawPath(cell)
                else:
                    painter.drawRoundedRect(box, 1, 1)
            if share > 0:
                if across:
                    part = QRectF(box.x(), box.y(), box.width() * share, box.height())
                else:  # from the cell's bottom
                    part = QRectF(
                        box.x(), box.bottom() - box.height() * share, box.width(), box.height() * share
                    )
                painter.setBrush(colour)
                if cell is not None:
                    painter.save()
                    painter.setClipRect(part)
                    painter.drawPath(cell)
                    painter.restore()
                else:
                    painter.drawRoundedRect(part, 1, 1)
    elif style.bars == 'pill':
        radius = (rect.height() if across else rect.width()) / 2
        painter.setBrush(QColor(*PILL_TRACK))
        painter.drawRoundedRect(rect, radius, radius)
        fill = min(max(fill, 0.0), 1.0)
        if fill > 0:
            if across:
                lit = QRectF(rect.x(), rect.y(), max(rect.width() * fill, 2 * radius), rect.height())
            else:
                height = max(rect.height() * fill, 2 * radius)
                lit = QRectF(rect.x(), rect.bottom() - height, rect.width(), height)
            painter.setBrush(colour)
            painter.drawRoundedRect(lit, radius, radius)
    else:  # 'line': thin, with a faint dark line under it
        if across:
            top, thick = line_band(rect.y(), rect.height())
            line = QRectF(rect.x(), top, rect.width(), thick)
        else:
            left, thick = line_band(rect.x(), rect.width())
            line = QRectF(left, rect.y(), thick, rect.height())
        painter.setBrush(QColor(*LINE_UNDER))
        painter.drawRect(line.adjusted(-1, -1, 1, 1))
        painter.setBrush(QColor(*LINE_TRACK))
        painter.drawRect(line)
        fill = min(max(fill, 0.0), 1.0)
        if fill > 0:
            painter.setBrush(colour)
            if across:
                painter.drawRect(QRectF(line.x(), line.y(), line.width() * fill, line.height()))
            else:
                painter.drawRect(
                    QRectF(line.x(), line.bottom() - line.height() * fill, line.width(), line.height() * fill)
                )
    painter.restore()


def draw_rev_dots(painter, rect, colours):
    """The Minimal speed's rev lights (hud.Sectors' `colours`, None for an unlit one) as round lights
    in a row across `rect` (a QRectF), each lit one in its colour."""
    centres, radius = dot_centres(rect.x(), rect.width(), rect.height(), len(colours))
    middle = rect.center().y()
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(*LINE_UNDER), 1))
    for x, colour in zip(centres, colours):
        painter.setBrush(QColor(shaded(colour)) if colour else QColor(*LINE_TRACK))
        painter.drawEllipse(QPointF(x, middle), radius, radius)
    painter.restore()


def _rev_dots(painter, rect, fill, colour):
    """The Minimal style's rev lights: a row of round lights, lit from the left."""
    centres, radius = dot_centres(rect.x(), rect.width(), rect.height())
    lit = lit_count(fill, len(centres))
    middle = rect.center().y()
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(*LINE_UNDER), 1))
    for index, x in enumerate(centres):
        painter.setBrush(colour if index < lit else QColor(*LINE_TRACK))
        painter.drawEllipse(QPointF(x, middle), radius, radius)
    painter.restore()


@cache
def measures(family, plain=False):
    """(text_width, text_ink) for a section in `family` (None: the global font), to hand to
    turbohud.core.hud as `measure` and `ink`. The same two each time for a family: core keeps
    box heights by `ink`, so each font gets its own. `plain`: its text drawn with no outline (a HUD
    style's, Style.text 'plain'), so measured without one, or its box would end that much past its
    panel (seen by the user on 2026-12-06)."""
    if plain:
        outlined, ink = measures(family)

        def bare(text, size):
            return outlined(text, size) - outline_width(size)

        return bare, ink
    if family is None:
        return text_width, text_ink

    def width(text, size):
        with using(family):
            return text_width(text, size)

    def ink(text, size):
        with using(family):
            return text_ink(text, size)

    return width, ink


def ink_centred(text, size, centre):
    """(x, baseline) that put `text`'s ink, at `size` in the HUD font, with its middle at `centre` (a QPointF):
    its letters' own outline, not their advance and the capitals' height, so a slanted or short glyph sits in the
    middle of what holds it (a position badge)."""
    ink = QFontMetricsF(hud_font(size)).tightBoundingRect(text)
    if ink.isEmpty():
        return centre.x() - text_advance(text, size) / 2, centre.y() + cap_height(size) / 2
    return centre.x() - ink.center().x(), centre.y() - ink.center().y()


def hud_font(size):
    return _hud_font(size, font_family())


@lru_cache(maxsize=256)
def _hud_font(size, family):
    italic = family.endswith(ITALIC)
    if italic:
        family = family[: -len(ITALIC)]
    family = known_family(family)
    font = QFont()
    font.setItalic(italic)

    fallback = LINUX_FAMILIES if sys.platform.startswith('linux') else []
    if family:
        font.setFamilies([family, *fallback])  # letters the player's font lacks: the usual ones
    elif fallback:
        font.setFamilies(fallback)
    font.setPixelSize(size)
    font.setBold(True)
    # Digits all as wide, where the font can: a running number then does not push what
    # follows it, or shake when it is centred or at the right.
    font.setFeature(QFont.Tag('tnum'), 1)
    return font


@lru_cache(maxsize=256)
def _metrics(size, family):
    return QFontMetricsF(_hud_font(size, family))


def text_advance(text, size):
    """How far the pen moves for `text`, spaces included (where the next text starts).
    Kept: the lap times and the player list measure each column's texts every frame, and
    the same texts come back (with digits as zeros, the steady ones are a handful); asking
    Qt each time was the largest part of drawing them (2026-11-12)."""
    return _advance(text, size, font_family())


@lru_cache(maxsize=4096)
def _advance(text, size, family):
    return _metrics(size, family).horizontalAdvance(text)


@lru_cache(maxsize=8192)
def _steady_advance(text, size, family):
    """text_advance of `text` with its digits as zeros (steady_text), kept by the text as it is: the lists ask for
    every column of every row several times a frame."""
    return _advance(steady_text(text), size, family)


def text_path(text, size):
    """The outline of a line of text, with its baseline at y 0.

    Some fonts build a letter from overlapping parts (the two bars of a plus, the strokes
    of a 4). Qt fills text paths odd-even, which turns the overlaps into holes, and the
    outline traces their inner edges, so letters look broken. Filling by winding and
    simplified() merge the parts into one clean outline.
    """
    return _path(text, size, font_family())


@lru_cache(maxsize=512)
def _path(text, size, family):
    path = QPainterPath()
    path.addText(0, 0, _hud_font(size, family), text)
    path.setFillRule(Qt.WindingFill)
    return path.simplified()


def outline_width(size):
    """The width of the stroke round a letter, half of it outside: enough to read light text
    on the game's light road and sky, also without the tint behind it, and in step with the
    font, as a thick one fills in small letters (seen in the lists and the draft section)."""
    return max(1.2, size / 7)


def outline_path(text, size):
    """The dark outline round a line of text, as a shape to fill. Not kept: it is filled once
    into the text's image (text_image), which is kept, and a stroked outline with round joins is
    large, about 220 KB of curve pieces for a name: 512 kept held about 114 MB, the most of the
    memory TurboHUD grew by in a race on Linux (measured with the user on 2026-11-20)."""
    return _outline(text, size, font_family())


def _outline(text, size, family):
    stroker = QPainterPathStroker()
    stroker.setWidth(outline_width(size))
    stroker.setCapStyle(Qt.RoundCap)
    stroker.setJoinStyle(Qt.RoundJoin)
    return stroker.createStroke(_path(text, size, family))


IMAGES_LIMIT = 64 * 1024 * 1024  # bytes of text images kept: large fonts take far more than small
# (text, size, color, outline, ratio, font family) -> (image, left, top), oldest first
_images = OrderedDict()
_images_size = 0


def cached_images():
    """How much the text and glyph images hold, for the log's memory parts (core.memory)."""
    return (
        f'{_images_size / (1 << 20):.0f} MB in {len(_images)} texts, glyphs {_pieces_size / (1 << 20):.1f} MB '
        f'in {len(_pieces)}, paths {_path.cache_info().currsize}, shapes {_shapes_size / (1 << 20):.1f} MB '
        f'in {len(_shapes)}'
    )


# The lists' shapes that stay as they are from frame to frame (a tire ring, a fuel bar, a badge, a slanted
# strip), each drawn once into a small image and copied after that: painting them again took most of the Standings'
# time (2026-12-22). One image serves every row it looks the same in; in memory only, the oldest dropped at the limit.
SHAPES_LIMIT = 6 * 1024 * 1024  # bytes of shape images kept
SHAPE_PHASES = 64  # places kept for a shape within a device pixel, as GLYPH_PHASES
_shapes = OrderedDict()  # (what it is, its size, where in a device pixel, ratio) -> image, oldest first
_shapes_size = 0


def _forget_shapes():
    global _shapes_size
    _shapes.clear()
    _shapes_size = 0


def kept_shape(painter, key, box, draw):
    """`draw(painter)`, which draws inside `box` (a QRectF), from an image kept under `key`: all that its look depends
    on but where it is. No text or image in it: Qt puts those on whole pixels, not the same in every row (outlined_text), and
    they are kept as images already. Drawn directly where the painter turns, squeezes or stretches (an overtake arrow turning over,
    a window drawn into another device)."""
    global _shapes_size
    device, at = painter.device(), painter.deviceTransform()
    ratio = device.devicePixelRatioF() if device is not None else 1.0
    if at.isRotating() or abs(at.m11() - ratio) > 1e-6 or abs(at.m22() - ratio) > 1e-6:
        draw(painter)
        return
    x, y = box.x() * ratio + at.dx(), box.y() * ratio + at.dy()
    left, top = math.floor(x), math.floor(y)
    phases = (round((x - left) * SHAPE_PHASES), round((y - top) * SHAPE_PHASES))
    key = (key, phases, box.width(), box.height(), ratio)
    image = _shapes.get(key)
    if image is None:
        width = max(1, math.ceil(x + box.width() * ratio) - left)
        height = max(1, math.ceil(y + box.height() * ratio) - top)
        image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(0)
        inside = QPainter(image)
        inside.translate((at.dx() - left) / ratio, (at.dy() - top) / ratio)
        draw(inside)
        inside.end()
        _shapes[key] = image
        _shapes_size += image.sizeInBytes()
        while _shapes_size > SHAPES_LIMIT and len(_shapes) > 1:
            _shapes_size -= _shapes.popitem(last=False)[1].sizeInBytes()
    else:
        _shapes.move_to_end(key)
    painter.drawImage(QPointF((left - at.dx()) / ratio, (top - at.dy()) / ratio), image)


def text_image(text, size, color, outline, ratio):
    """(image, left, top) of a line of outlined text, for `ratio` device pixels to a pixel;
    `left` and `top` are from the text's start on its baseline to the image's corner.
    `color` and `outline` are QColor.rgba() values.

    Filling the shapes of a letter holds Python's lock and takes long on a real window: at
    20 frames a second with many sections it left the thread reading the race a second
    behind (found with a profile of a race on the Mac). The texts come back, as a lap
    runs through the same times, so each is filled once and then only copied."""
    global _images_size
    key = (text, size, color, outline, ratio, font_family())
    found = _images.get(key)
    if found is not None:
        _images.move_to_end(key)
        return found
    found = composed_image(text, size, color, outline, ratio) if composable(text) and have_fonts() else None
    found = found or _filled_image(text, size, color, outline, ratio)
    _images[key] = found
    _images_size += found[0].sizeInBytes()
    while _images_size > IMAGES_LIMIT and len(_images) > 1:
        _images_size -= _images.popitem(last=False)[1][0].sizeInBytes()
    return found


def _filled_image(text, size, color, outline, ratio):
    """text_image's (image, left, top), filled from the text's shapes: the names and labels."""
    shape, edge = text_path(text, size), outline_path(text, size)
    box = shape.boundingRect().united(edge.boundingRect())
    left, top = math.floor(box.left() * ratio) / ratio, math.floor(box.top() * ratio) / ratio
    width = max(1, math.ceil((box.right() - left) * ratio))
    height = max(1, math.ceil((box.bottom() - top) * ratio))
    image = QImage(width, height, QImage.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(ratio)
    image.fill(0)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate(-left, -top)
    painter.fillPath(edge, QColor.fromRgba(outline))
    painter.fillPath(shape, QColor.fromRgba(color))
    painter.end()
    return image, left, top


NAME_TAG_LINE = 'white'  # the line of a driver without a team
FLAG_RIM = (
    '#FFD000'  # the edge of a carried flag on a name tag: a black or dark green flag shows on any picture
)


def name_tag(place, color, name, size, family, flag=''):
    """A driver's tag above their car (core.carnames) as an image, at `size` pixels: the place, a line as high as the
    letters in the team's `color` ('' without one), and the name. Each has a thin dark outline and nothing behind it, so
    it blocks no view (the user, 2026-12-20). `place` None: the name alone. `flag`: the colour of a flag they carry in
    capture the flag ('' for none), a small flag first, edged in yellow so a dark one shows too (the user, 2026-12-22)."""
    white, dark = QColor('white'), QColor(0, 0, 0, 220)
    metrics, edge = _metrics(size, family), outline_width(size)
    high = metrics.capHeight() or 0.7 * size
    parts, x, flag_parts = [], 0.0, 0  # (shape, its outline, colour); the flag's are the first `flag_parts`
    gap, line = 0.3 * size, max(2.0, round(0.16 * size))

    def letters(text):
        nonlocal x
        shape, around = _path(text, size, family), _outline(text, size, family)
        parts.append((shape.translated(x, 0), around.translated(x, 0), white))
        x += _advance(text, size, family)

    if flag:
        tall, stick = 1.15 * high, max(1.5, round(0.1 * size))
        wide = 0.8 * tall
        pole = QPainterPath()
        pole.addRect(QRectF(x, -tall, stick, tall))
        cloth = QPainterPath()
        cloth.moveTo(x + stick, -tall)
        cloth.lineTo(x + stick + wide, -tall)
        cloth.lineTo(x + stick + 0.7 * wide, -tall + 0.28 * tall)
        cloth.lineTo(x + stick + wide, -tall + 0.56 * tall)
        cloth.lineTo(x + stick, -tall + 0.56 * tall)
        cloth.closeSubpath()
        stroker = QPainterPathStroker()
        stroker.setWidth(edge)
        rim = stroker.createStroke(cloth).united(cloth)
        stroker.setWidth(2 * edge)
        for shape, shape_color in ((pole, white), (rim, QColor(FLAG_RIM)), (cloth, QColor(flag))):
            parts.append((shape, stroker.createStroke(shape).united(shape), shape_color))
        x += stick + wide + gap
    flag_parts = len(parts)
    if place is not None:
        letters(str(place))
        x += gap
        bar, around = QPainterPath(), QPainterPath()
        bar.addRect(QRectF(x, -high, line, high))
        around.addRect(QRectF(x, -high, line, high).adjusted(-edge / 2, -edge / 2, edge / 2, edge / 2))
        parts.append((bar, around, QColor(color or NAME_TAG_LINE)))
        x += line + gap
    letters(name)
    box, text = QRectF(), QRectF()
    for index, (_shape, around, _color) in enumerate(parts):
        box = box.united(around.boundingRect())
        if index >= flag_parts:
            text = text.united(around.boundingRect())
    # As much room after the name as the flag takes before it: the tag is centred over the car, and the place and name
    # stay where they were when the flag comes or goes (they jumped aside by half a flag, the user, 2026-12-22).
    right = max(box.right(), text.left() + text.right() - box.left()) if flag_parts else box.right()
    left, top = math.floor(box.left()), math.floor(-metrics.ascent())
    image = QImage(
        max(1, math.ceil(right) - left),
        max(1, math.ceil(metrics.descent()) - top),
        QImage.Format_ARGB32_Premultiplied,
    )
    image.fill(0)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.translate(-left, -top)
    for _shape, around, _color in parts:
        painter.fillPath(around, dark)
    for shape, _around, shape_color in parts:
        painter.fillPath(shape, shape_color)
    painter.end()
    return image


# Running times and gaps change every frame, and each new one took about 0.9 ms to fill at 2x
# (0.6 ms of it the outline): 17 a frame in the lap times and the player list, about 12 ms a
# frame in the tester's log (2026-11-12). Such texts are put together from images of their
# glyphs, each filled once: about 0.05 ms. Qt still shapes the text (its spacing, even digits,
# the colon raised between digits), and a glyph is placed to 1/GLYPH_PHASES of a device pixel,
# so only a few edge pixels differ, by a little (at most 28 of 255 in a check of 45 texts).
COMPOSED_CHARACTERS = frozenset('0123456789:.,+-−()%/ sLPITCUJMFinkmh')  # times, gaps, timers, speeds
GLYPH_PHASES = 64  # places kept for a glyph within a device pixel
PIECES_LIMIT = 16 * 1024 * 1024  # bytes of glyph images kept
# (font, glyph, size, ratio, phase, the letter's colour or None: its outline) -> (image, left, top) or None
_pieces = OrderedDict()
_pieces_size = 0


@lru_cache(maxsize=1)
def have_fonts():
    """Whether Qt found any font. Without one (Qt's offscreen platform on Windows, as the
    tests run it) the fallback font's glyphs crash Python when asked their font's name
    (seen 2026-11-12), so texts are then filled whole as before composed_image."""
    return bool(QFontDatabase.families())


def composable(text):
    """Whether `text` is drawn from glyph images (composed_image): a changing number."""
    return bool(text) and COMPOSED_CHARACTERS.issuperset(text)


def _font_key(raw):
    return raw.familyName(), raw.styleName(), raw.weight(), raw.pixelSize()


_glyph_shapes = {}  # (_font_key, glyph, size) -> (shape, outline)


def _glyph_paths(font, raw_font, glyph, size):
    """(shape, outline) of one glyph, as text_path and outline_path make them for text.
    `font` is _font_key(raw_font). Kept: a few hundred at most (digits and signs per size)."""
    found = _glyph_shapes.get((font, glyph, size))
    if found is not None:
        return found
    path = raw_font.pathForGlyph(glyph)
    path.setFillRule(Qt.WindingFill)
    shape = path.simplified()
    stroker = QPainterPathStroker()
    stroker.setWidth(outline_width(size))
    stroker.setCapStyle(Qt.RoundCap)
    stroker.setJoinStyle(Qt.RoundJoin)
    found = _glyph_shapes[(font, glyph, size)] = (shape, stroker.createStroke(shape))
    return found


def _glyph_piece(raw_font, font, glyph, size, ratio, phase, ink):
    """(image, left, top) of a glyph, `phase` of GLYPH_PHASES right of a whole device pixel: its letter in the colour
    `ink` (a QColor.rgba() value), or its outline in white (`ink` None); left and top in device pixels. None for an empty
    glyph (a space). `font` is _font_key(raw_font)."""
    global _pieces_size
    key = (font, glyph, size, ratio, phase, ink)
    if key in _pieces:
        _pieces.move_to_end(key)
        return _pieces[key]
    shape, outline = _glyph_paths(font, raw_font, glyph, size)
    path = outline if ink is None else shape
    shift = phase / GLYPH_PHASES / ratio
    box = path.boundingRect().translated(shift, 0)
    found = None
    if not box.isEmpty():
        left, top = math.floor(box.left() * ratio), math.floor(box.top() * ratio)
        image = QImage(
            max(1, math.ceil(box.right() * ratio - left)),
            max(1, math.ceil(box.bottom() * ratio - top)),
            QImage.Format_ARGB32_Premultiplied,
        )
        image.fill(0)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(ratio, ratio)
        painter.translate(shift - left / ratio, -top / ratio)
        painter.fillPath(path, QColor(Qt.white) if ink is None else QColor.fromRgba(ink))
        painter.end()
        found = (image, left, top)
        _pieces_size += image.sizeInBytes()
    _pieces[key] = found
    while _pieces_size > PIECES_LIMIT and len(_pieces) > 1:
        dropped = _pieces.popitem(last=False)[1]
        if dropped is not None:
            _pieces_size -= dropped[0].sizeInBytes()
    return found


def _shaped(text, font):
    """[(raw font, its _font_key, glyph, x, y)] of `text` as Qt lays it out, from its start on the baseline."""
    layout = QTextLayout(text, font)
    layout.beginLayout()
    line = layout.createLine()
    layout.endLayout()
    ascent = line.ascent()
    glyphs = []
    for run in layout.glyphRuns():
        raw_font = run.rawFont()
        key = _font_key(raw_font)
        for glyph, at in zip(run.glyphIndexes(), run.positions()):
            glyphs.append((raw_font, key, glyph, at.x(), at.y() - ascent))
    return glyphs


ZEROS = str.maketrans('123456789', '000000000')  # not steady_text's, which makes a minus a plus too
# What _even_digits checks: every digit beside every other, and each other sign and letter of these texts between each two alike.
DIGIT_PAIRS = ''.join(a + b for a in '0123456789' for b in '0123456789')
DIGIT_SIGNS = ''.join(
    d + sign + d for sign in sorted(COMPOSED_CHARACTERS - set('0123456789')) for d in '0123456789'
)


@lru_cache(maxsize=256)
def _even_digits(size, family):
    """{digit: its glyph} where the font sets every number as the same one in zeros, whatever its digits (as wide each, no
    pair closer together), so _number_places need not ask Qt for each new number; None for a font that does not."""
    font, digits = _hud_font(size, family), {}
    for text in (DIGIT_PAIRS, DIGIT_SIGNS):
        found, zeros = _shaped(text, font), _shaped(text.translate(ZEROS), font)
        if not len(found) == len(zeros) == len(text):
            return None
        for character, (_raw, key, glyph, x, y), (_raw0, key0, glyph0, x0, y0) in zip(text, found, zeros):
            if key != key0 or abs(x - x0) > 0.01 or abs(y - y0) > 0.01:
                return None
            if character.isdigit():
                if digits.setdefault(character, glyph) != glyph:
                    return None
            elif glyph != glyph0:
                return None
    return digits


@lru_cache(maxsize=1024)
def _number_places(zeros, size, family, ratio):
    """[(raw font, its key, glyph, whole device pixels right, phase, device pixels down)] of a number with its digits as
    zeros (ZEROS), kept: a lap runs through thousands of numbers of a few such shapes."""
    places = []
    for raw_font, key, glyph, x, y in _shaped(zeros, _hud_font(size, family)):
        whole = math.floor(x * ratio)
        phase = min(round((x * ratio - whole) * GLYPH_PHASES), GLYPH_PHASES - 1)
        places.append((raw_font, key, glyph, whole, phase, round(y * ratio)))
    return places


def composed_image(text, size, color, outline, ratio):
    """text_image's (image, left, top), put together from glyph images: the outlines first,
    as one shape given the outline's colour (overlapping outlines do not darken), then the
    letters. None where Qt gives no glyphs."""
    family = font_family()
    digits = _even_digits(size, family)
    places = _number_places(text if digits is None else text.translate(ZEROS), size, family, ratio)
    if digits is not None and len(places) != len(text):
        digits, places = None, _number_places(text, size, family, ratio)
    outlines, letters = [], []
    for index, (raw_font, font, glyph, x, phase, y) in enumerate(places):
        if digits is not None:
            glyph = digits.get(text[index], glyph)
        for ink, parts in ((None, outlines), (color, letters)):
            found = _glyph_piece(raw_font, font, glyph, size, ratio, phase, ink)
            if found is not None:
                image, left, top = found
                parts.append((x + left, y + top, image))
    every = outlines + letters
    if not every:
        return None
    left, top = min(part[0] for part in every), min(part[1] for part in every)
    right = max(x + image.width() for x, _y, image in every)
    bottom = max(y + image.height() for _x, y, image in every)
    whole = QImage(right - left, bottom - top, QImage.Format_ARGB32_Premultiplied)
    whole.fill(0)
    painter = QPainter(whole)
    for x, y, image in outlines:
        painter.drawImage(x - left, y - top, image)
    painter.setCompositionMode(QPainter.CompositionMode_SourceIn)  # the white takes the outline's colour
    painter.fillRect(whole.rect(), QColor.fromRgba(outline))
    painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
    for x, y, image in letters:
        painter.drawImage(x - left, y - top, image)
    painter.end()
    whole.setDevicePixelRatio(ratio)
    return whole, left / ratio, top / ratio


def outlined_text(painter, x, y, text, size, color, outline):
    """Text with a dark outline, readable over any part of the game, on whole device
    pixels: the same text then looks the same wherever it is."""
    outline = _ground_edge(color, outline)
    ratio = painter.device().devicePixelRatioF()
    image, left, top = text_image(text, size, color.rgba(), outline.rgba(), ratio)
    painter.drawImage(QPointF(round((x + left) * ratio) / ratio, round((y + top) * ratio) / ratio), image)


def drawn_middle(painter, x, y, text, size, color, outline):
    """QPointF: the middle of the ink outlined_text puts down for `text` at (x, y), as it is drawn: on whole
    device pixels, and as the system draws its letters (hinted, a little off their shapes). What is drawn round
    it centres on this (the tire compound's ring, reported by the user on 2026-12-08: the M sat half a pixel
    left of its ring's middle, the ring centred by the letter's measures, not by where it was drawn)."""
    ratio = painter.device().devicePixelRatioF()
    image, left, top = text_image(text, size, color.rgba(), outline.rgba(), ratio)
    middle_x, middle_y = _image_middle(image)

    def half(value):  # to the nearest half device pixel: a ring centred there is lit alike either side
        return round(value * ratio * 2) / ratio / 2

    return QPointF(
        half(round((x + left) * ratio) / ratio + middle_x), half(round((y + top) * ratio) / ratio + middle_y)
    )


_middles = {}  # a text image's cache key -> its letters' middle (the images are kept: text_image)


def _image_middle(image):
    """(x, y) of the middle of `image`'s letters, in pixels from its corner: weighted by how bright each pixel
    is, so their fill counts, not their dark outline, which the eye does not centre by."""
    key = image.cacheKey()
    found = _middles.get(key)
    if found is not None:
        return found
    ratio = image.devicePixelRatioF()
    total = across = down = 0.0
    for y in range(image.height()):
        for x in range(image.width()):
            colour = QColor.fromRgba(image.pixel(x, y))
            light = colour.alphaF() * max(colour.redF(), colour.greenF(), colour.blueF())
            total += light
            across += light * (x + 0.5)
            down += light * (y + 0.5)
    found = (across / total / ratio, down / total / ratio) if total else (image.width() / 2 / ratio, 0.0)
    if len(_middles) > 512:
        _middles.clear()
    _middles[key] = found
    return found


def cap_height(size):
    """How tall a capital letter or digit of the HUD's font is, in pixels."""
    return _cap(size, font_family())


@lru_cache(maxsize=256)
def _cap(size, family):
    return _metrics(size, family).capHeight()


def text_ink(text, size):
    """How far a line of HUD text reaches (above, below) its baseline, with its outline."""
    return _ink(text, size, font_family())


@lru_cache(maxsize=4096)
def _ink(text, size, family):
    if len(text) > 1 and text.isascii():
        # As far as its characters reach: a list's last row has a new time each frame, and joining all its letters'
        # shapes for that took about 0.4 ms (2026-12-22).
        reaches = [_ink(character, size, family) for character in set(text) if character != ' ']
        if reaches:
            return max(above for above, _below in reaches), max(below for _above, below in reaches)
    box = _path(text, size, family).boundingRect()
    outline = outline_width(size) / 2
    return -box.top() + outline, box.bottom() + outline


def text_width(text, size):
    """How wide a line of HUD text is, in pixels, with its outline."""
    return _width(text, size, font_family())


@lru_cache(maxsize=4096)
def _width(text, size, family):
    return _path(text, size, family).boundingRect().right() + outline_width(size)


def draw_bars(painter, bars):
    """Pedal bars from turbohud.core.hud.pedal_bars: grey, lit from the bottom."""
    colors = {'ahead': QColor(shaded(AHEAD_COLOR)), 'behind': QColor(shaded(BEHIND_COLOR))}
    if current_style().bars != 'classic':
        for bar in bars:
            _styled_bar(
                painter, QRectF(bar.x, bar.y, bar.width, bar.height), bar.fill, colors[bar.color], False
            )
        return
    painter.setPen(QPen(QColor(0, 0, 0, 160), 1))
    for bar in bars:
        rect = QRectF(bar.x, bar.y, bar.width, bar.height)
        painter.setBrush(QColor(*BAR_OFF))
        painter.drawRoundedRect(rect, 3, 3)
        if bar.fill > 0:
            lit = bar.height * bar.fill
            painter.setBrush(colors[bar.color])
            painter.drawRoundedRect(QRectF(bar.x, bar.y + bar.height - lit, bar.width, lit), 3, 3)


def draw_level(painter, bar, revs=False):
    """A level bar from turbohud.core.hud.level_bar: grey, lit from the left. In a style its own
    look (_styled_bar); `revs`, the speed's rev lights, as round lights in the Minimal style."""
    colors = {
        'ahead': QColor(shaded(AHEAD_COLOR)),
        'behind': QColor(shaded(BEHIND_COLOR)),
        'lift': QColor(shaded(LIFT_COLOR)),
        'draft': QColor(shaded(DRAFT_COLOR)),
    }
    style = current_style()
    if style.bars != 'classic':
        colour = colors[bar.color] if bar.color in colors else QColor(shaded(bar.color))
        rect = QRectF(bar.x, bar.y, bar.width, bar.height)
        if revs and style.bars == 'line':
            _rev_dots(painter, rect, bar.fill, colour)
        else:
            _styled_bar(painter, rect, bar.fill, colour, steps=revs)
        return
    radius = min(bar.height / 2, 3)
    painter.setPen(QPen(QColor(0, 0, 0, 160), 1))
    painter.setBrush(QColor(*BAR_OFF))
    painter.drawRoundedRect(QRectF(bar.x, bar.y, bar.width, bar.height), radius, radius)
    if bar.fill > 0:
        # A theme name, or a colour of its own (TSU's, hud.LEGACY_BARS).
        painter.setBrush(colors[bar.color] if bar.color in colors else QColor(shaded(bar.color)))
        painter.drawRoundedRect(QRectF(bar.x, bar.y, bar.width * bar.fill, bar.height), radius, radius)


STEER_MARK = (240, 240, 240, 255)  # the steering bar's marker
STEER_LIT = (240, 240, 240, 90)  # its track from the middle to the marker
STEER_MIDDLE = (0, 0, 0, 170)  # the line at its middle: straight ahead


def draw_steer(painter, bar):
    """The steering bar from turbohud.core.hud.steer_bar: a grey track, a line at its middle, lit
    faintly from the middle to the marker, which swings left and right with the steering."""
    style = current_style()
    if style.bars != 'classic':
        _styled_steer(painter, bar, style)
        return
    radius = min(bar.height / 2, 3)
    painter.setPen(QPen(QColor(0, 0, 0, 160), 1))
    painter.setBrush(QColor(*BAR_OFF))
    painter.drawRoundedRect(QRectF(bar.x, bar.y, bar.width, bar.height), radius, radius)
    if bar.marker is not None:
        left, right = sorted((bar.middle, bar.marker))
        if right - left >= 1:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(*STEER_LIT))
            painter.drawRect(QRectF(left, bar.y + 1, right - left, max(bar.height - 2, 1)))
    painter.setPen(QPen(QColor(*STEER_MIDDLE), max(1.0, bar.height / 5)))
    painter.drawLine(QPointF(bar.middle, bar.y + 1), QPointF(bar.middle, bar.y + bar.height - 1))
    if bar.marker is not None:
        painter.setPen(QPen(QColor(0, 0, 0, 200), 1))
        painter.setBrush(QColor(*STEER_MARK))
        rect = QRectF(bar.marker - bar.marker_width / 2, bar.y - 1, bar.marker_width, bar.height + 2)
        painter.drawRoundedRect(rect, radius, radius)


def _styled_steer(painter, bar, style):
    """The steering bar in a HUD style: its track as the style's bars are (a thin line in Minimal, a
    pill in Cockpit, a flat slab in Broadcast), a tick at its middle and the marker, which swings as
    in Classic."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    if style.bars == 'line':
        top, thick = line_band(bar.y, bar.height)
        track = QRectF(bar.x, top, bar.width, thick)
        painter.setBrush(QColor(*LINE_UNDER))
        painter.drawRect(track.adjusted(-1, -1, 1, 1))
        painter.setBrush(QColor(*LINE_TRACK))
        painter.drawRect(track)
    else:
        track = QRectF(bar.x, bar.y, bar.width, bar.height)
        radius = bar.height / 2 if style.bars == 'pill' else 1
        painter.setBrush(QColor(*(PILL_TRACK if style.bars == 'pill' else SEGMENT_OFF)))
        painter.drawRoundedRect(track, radius, radius)
    painter.fillRect(QRectF(bar.middle - 0.75, bar.y, 1.5, bar.height), QColor(255, 255, 255, 150))
    if bar.marker is not None:
        width = max(bar.marker_width, 3)
        painter.setBrush(QColor(*STEER_MARK))
        painter.setPen(QPen(QColor(*LINE_UNDER), 1))
        painter.drawRoundedRect(QRectF(bar.marker - width / 2, bar.y - 1, width, bar.height + 2), 2, 2)
    painter.restore()


def draw_sectors(painter, bars, colours):
    """The sector bars from turbohud.core.hud.sector_bars, each in its colour from
    `colours` ('#rrggbb'), grey while its sector is still to come (None)."""
    if current_style().bars != 'classic':
        for bar, colour in zip(bars, colours):
            rect = QRectF(bar.x, bar.y, bar.width, bar.height)
            if current_style().bars == 'segments':  # a sector is one cell: one solid block
                painter.save()
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(shaded(colour)) if colour else QColor(*SEGMENT_OFF))
                painter.drawRect(rect)
                painter.restore()
            else:
                _styled_bar(painter, rect, 1.0 if colour else 0.0, QColor(shaded(colour or '#ffffff')))
        return
    painter.setPen(QPen(QColor(0, 0, 0, 160), 1))
    for bar, colour in zip(bars, colours):
        radius = min(bar.height / 2, 3)
        painter.setBrush(QColor(shaded(colour)) if colour else QColor(*BAR_OFF))
        painter.drawRoundedRect(QRectF(bar.x, bar.y, bar.width, bar.height), radius, radius)


EMOJI_FAMILIES = ['Noto Color Emoji', 'Apple Color Emoji', 'Segoe UI Emoji', 'Twemoji']


@lru_cache(maxsize=1)
def emoji_family():
    """An installed colour emoji font for flags, or None (flags then show as codes)."""
    from PySide6.QtGui import QFontDatabase

    installed = set(QFontDatabase.families())
    return next((family for family in EMOJI_FAMILIES if family in installed), None)


FLAG_HEIGHT = 0.7  # a game flag's box: this many font sizes high ...
FLAG_BOX_WIDTH = 1.2  # ... and at most this wide; FLAG_WIDTH leaves the rest before the text
FLAG_MIDDLE = 0.36  # its middle this many font sizes above the baseline, level with the letters
_flag_folder = None  # TSU's flags read by turbohud.tsu.gameflags, once they are there


def use_game_flags(folder):
    """Draw flags from the PNGs in `folder` (turbohud.tsu.gameflags); None: emoji again."""
    global _flag_folder
    _flag_folder = folder
    _flag_file.cache_clear()
    _flag_image.cache_clear()


@lru_cache(maxsize=256)
def _flag_file(code):
    if _flag_folder is None:
        return None
    image = QImage(str(_flag_folder / f'{code}.png'))
    return None if image.isNull() else image


@lru_cache(maxsize=512)
def _flag_image(code, height, most_width):
    """The game's flag for `code` fitted, keeping its shape, into `most_width` x `height`
    device pixels, or None without one."""
    image = _flag_file(code)
    if image is None:
        return None
    width = image.width() * height / image.height()
    if width > most_width:
        width, height = most_width, image.height() * most_width / image.width()
    return image.scaled(
        max(1, round(width)), max(1, round(height)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation
    )


_car_folder = None  # TSU's cars from above, drawn by turbohud.tsu.gamecars, once they are there


def use_game_cars(folder):
    """Draw the cars kept in `folder` (a PNG a body, by its number); None: none."""
    global _car_folder
    _car_folder = folder
    _car_file.cache_clear()
    _car_image.cache_clear()
    _glow_image.cache_clear()


@lru_cache(maxsize=4)
def _car_file(body):
    if _car_folder is None:
        return None
    image = QImage(str(_car_folder / f'{body}.png'))
    return None if image.isNull() else image


@lru_cache(maxsize=8)
def _car_image(body, width, height):
    """The car as large as fits in `width` x `height` device pixels, made once a size."""
    image = _car_file(body)
    if image is None or width < 1 or height < 1:
        return None
    return image.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def draw_car(painter, box, body):
    """The car with `body` from above, its nose up, as large as fits in the middle of `box` (a QRectF)."""
    ratio = painter.device().devicePixelRatioF()
    image = _car_image(body, round(box.width() * ratio), round(box.height() * ratio))
    if image is None:
        return
    width, height = image.width() / ratio, image.height() / ratio
    left, top = box.center().x() - width / 2, box.center().y() - height / 2
    painter.drawImage(QRectF(left, top, width, height), image)


GLOW_SPREAD = 0.028  # how far the light round the car reaches, as a share of its length


@lru_cache(maxsize=8)
def _glow_image(body, width, height, rgba):
    """The light round the car (car_glow): its shape in one colour, laid faintly on itself in rings, (image, margin)."""
    car = _car_image(body, width, height)
    if car is None:
        return None
    shape = QImage(car.size(), QImage.Format_ARGB32_Premultiplied)
    shape.fill(Qt.transparent)
    painter = QPainter(shape)
    painter.drawImage(0, 0, car)
    painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
    painter.fillRect(shape.rect(), QColor.fromRgba(rgba))
    painter.end()
    reach = max(2, round(car.height() * GLOW_SPREAD))
    made = QImage(car.width() + 2 * reach, car.height() + 2 * reach, QImage.Format_ARGB32_Premultiplied)
    made.fill(Qt.transparent)
    painter = QPainter(made)
    painter.setOpacity(0.07)
    for ring in range(1, 5):
        for step in range(12):
            turn = math.tau * step / 12
            x, y = (reach + reach * ring / 4 * part for part in (math.cos(turn), math.sin(turn)))
            painter.drawImage(QPointF(x, y), shape)
    painter.end()
    return made, reach


def car_glow(painter, box, body, colour):
    """A soft light in `colour` round the car draw_car puts in `box` (the Turbo style's Vehicle status)."""
    ratio = painter.device().devicePixelRatioF()
    made = _glow_image(body, round(box.width() * ratio), round(box.height() * ratio), colour.rgba())
    if made is None:
        return
    image, _reach = made
    width, height = image.width() / ratio, image.height() / ratio
    left, top = box.center().x() - width / 2, box.center().y() - height / 2
    painter.drawImage(QRectF(left, top, width, height), image)


def flag_box(x, baseline, size, image_width, image_height):
    """Where a game flag `image_width` x `image_height` (logical pixels) goes: in the
    middle of its box (FLAG_BOX_WIDTH x FLAG_HEIGHT font sizes), level with the text."""
    left = x + (FLAG_BOX_WIDTH * size - image_width) / 2
    top = baseline - FLAG_MIDDLE * size - image_height / 2
    return QRectF(left, top, image_width, image_height)


FLAG_CHECKER_COLUMNS, FLAG_CHECKER_ROWS = 6, 4  # the checkered flag's squares, as wide as a 3:2 flag


def checkered_box(x, baseline, size):
    """Where the checkered flag goes: FLAG_HEIGHT high and 3:2, in the middle of a flag's box (flag_box)."""
    height = FLAG_HEIGHT * size
    return flag_box(x, baseline, size, height * FLAG_CHECKER_COLUMNS / FLAG_CHECKER_ROWS, height)


def draw_checkered(painter, x, baseline, size, outline):
    """The checkered flag in a flag's place (flags.CHECKERED: a driver who has finished), black and white squares
    with the game flags' thin edge."""
    box = checkered_box(x, baseline, size)
    side = box.height() / FLAG_CHECKER_ROWS
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.fillRect(box, QColor('white'))
    for row in range(FLAG_CHECKER_ROWS):
        for column in range(row % 2, FLAG_CHECKER_COLUMNS, 2):
            painter.fillRect(
                QRectF(box.x() + column * side, box.y() + row * side, side, side), QColor('#111111')
            )
    edge = QColor(outline)
    edge.setAlpha(min(edge.alpha(), 140))
    painter.setPen(QPen(edge, 1))
    painter.setBrush(Qt.NoBrush)
    painter.drawRect(box)
    painter.restore()


CARRIED_EDGE = '#ffd000'  # round a carried flag, as over a carrier's name above the cars


def draw_carried(painter, x, baseline, size, colour, outline):
    """A flag on its pole in a country flag's place (flags.carried_mark): this driver carries it."""
    height = 0.95 * size
    unit = height / 14
    box = flag_box(x, baseline, size, 10 * unit, height)
    left, top, foot = box.left(), box.top(), box.bottom()
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(outline, max(1.0, unit)))
    painter.setBrush(QColor('white'))
    painter.drawRect(QRectF(left, top, 1.6 * unit, foot - top))
    cloth = QPolygonF(
        [
            QPointF(left + 1.6 * unit, top),
            QPointF(left + 11 * unit, top),
            QPointF(left + 8.6 * unit, top + 3.8 * unit),
            QPointF(left + 11 * unit, top + 7.6 * unit),
            QPointF(left + 1.6 * unit, top + 7.6 * unit),
        ]
    )
    painter.setPen(QPen(QColor(CARRIED_EDGE), max(1.0, 1.1 * unit)))
    painter.setBrush(QColor(colour))
    painter.drawPolygon(cloth)
    painter.restore()


def draw_carried_at(painter, x, y, size, colour):
    """The same flag with its middle at `x`, `y` (the radar)."""
    draw_carried(
        painter, x - FLAG_BOX_WIDTH * size / 2, y + FLAG_MIDDLE * size, size, colour, QColor(0, 0, 0, 200)
    )


def draw_flag(painter, x, baseline, code, size, outline):
    """A country flag from its code: TSU's own image where it was read from the game
    (all of the same height, and none wider than its box), else an emoji where a colour
    emoji font is installed, else the code as text."""
    from turbohud.core.flags import CARRIED, CHECKERED

    if code == CHECKERED:
        draw_checkered(painter, x, baseline, size, outline)
        return
    if code.startswith(CARRIED):
        draw_carried(painter, x, baseline, size, code.removeprefix(CARRIED), outline)
        return
    ratio = painter.device().devicePixelRatioF() if painter.device() is not None else 1.0
    image = _flag_image(code, round(FLAG_HEIGHT * size * ratio), round(FLAG_BOX_WIDTH * size * ratio))
    if image is not None:
        box = flag_box(x, baseline, size, image.width() / ratio, image.height() / ratio)
        _game_flag(painter, box, image, outline)
        return
    family = emoji_family()
    if family and len(code) == 2 and code.isalpha():
        room = QRectF(x - size, baseline - 2 * size, 4 * size, 3 * size)
        kept_shape(
            painter, ('emoji', family, code, size), room, lambda to: _emoji_flag(to, x, baseline, code, size)
        )
    else:
        outlined_text(painter, x, baseline, code, max(1, round(size * 0.55)), QColor('white'), outline)


def _game_flag(painter, box, image, outline):
    """draw_flag's image from TSU, in `box`."""
    painter.save()
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
    painter.drawImage(box, image)
    edge = QColor(outline)
    edge.setAlpha(min(edge.alpha(), 140))
    painter.setPen(QPen(edge, 1))
    painter.setBrush(Qt.NoBrush)
    painter.drawRect(box)  # a thin edge: white flags stay apart from a light game behind
    painter.restore()


def _emoji_flag(painter, x, baseline, code, size):
    """draw_flag's emoji, where TSU's image was not read."""
    from turbohud.core.flags import flag_emoji

    font = QFont(emoji_family())
    font.setPixelSize(max(1, round(size * 1.1)))
    painter.setFont(font)
    painter.setPen(QColor('white'))
    painter.drawText(QPointF(x, baseline), flag_emoji(code))


RULE_LABEL = 0.62  # a class line's label, in font sizes of the row below it


def draw_rule(painter, x, right, line, color, outline):
    """The line above a row that starts a class in the lap times: its label, then a thin
    line to `right` (the box's right margin), in the room left between the classes (hud.rule_height)."""
    draw_rule_at(painter, x, right, rule_height(line), line, round(line.size * RULE_LABEL), color, outline)


def draw_rule_at(painter, x, right, middle, line, size, color, outline):
    """draw_rule's class line with its middle at `middle` and its label `size` pixels (at least 6): Broadcast Pro's
    Standings put it in the room between two strips (window._paint_strips)."""
    size = max(6, size)
    outlined_text(painter, x, middle + 0.36 * size, line.rule, size, color, outline)
    start = x + text_advance(line.rule, size) + 0.3 * line.size
    end = right if right is not None else start + 6 * line.size
    if end <= start:
        return
    pen_color = QColor(color)
    pen_color.setAlpha(190)
    painter.save()
    painter.setPen(QPen(pen_color, max(1.0, line.size / 13)))
    painter.drawLine(QPointF(start, middle), QPointF(end, middle))
    painter.restore()


TYRE_RING = 0.13  # a tire compound ring's line, in font sizes
TYRE_LETTER = 0.78  # its letter's size, as a share of the line's
TYRE_INSIDE = (0, 0, 0, 150)  # behind the letter, so it reads on any background
TURBO_TYRE_LETTER = (
    'Roboto Black'  # its letter upright and heavy, as in the concepts, the text round it slanted
)
TYRE_WORN = (255, 255, 255, 45)  # the worn part of a ring showing the tires left


def _tyre_left(line):
    """The share of its ring a line's compound lights, 0 to 1 (asked for by a player on 2026-12-06, as on TV timing
    screens); None for the whole ring: not read, or the section's Tire wear option off (race._tyre_column)."""
    left = getattr(line, 'tyre_left', None)
    if left is None or left >= 1:
        return None  # new tires: the whole ring
    return max(left, 0.0)


def _tyre_span(left):
    """(start, span) in Qt's sixteenths of a degree of the lit part of a ring or dot with `left` of its tires: from
    12 o'clock back round the other way, so the worn part grows clockwise from 12 o'clock (Qt counts angles
    counter-clockwise)."""
    return 90 * 16, round(left * 5760)


def draw_tyre(painter, right, line, outline):
    """A tire compound as in F1: its letter in a ring of its colour, the column ending at
    `right`, centred on the line's text; with the tires left shown (Line.tyre_left), the ring lit
    only that far round. The same in every style: Cockpit's plain dots gave way to the ring and its letter (asked
    for by the user on 2026-12-09)."""
    if current_style().name == TURBO:
        _turbo_tyre(painter, right, line, outline)
        return
    size = line.size
    radius = (TYRE_WIDTH * size - TYRE_RING * size) / 2
    centre = QPointF(right - TYRE_WIDTH * size / 2, line.baseline - cap_height(size) / 2)
    color = QColor(line.tyre_color or '#ffffff')
    left = _tyre_left(line)
    # The letter lands on whole pixels, drawn as the system draws it: the ring (smooth, at any fraction of a
    # pixel) is centred on where its ink is, to the nearest half pixel, so the letter sits in its middle.
    letter = max(6, round(size * TYRE_LETTER))
    x, y = centre.x() - text_advance(line.tyre, letter) / 2, centre.y() + cap_height(letter) / 2
    centre = drawn_middle(painter, x, y, line.tyre, letter, color, outline)
    _kept_ring(painter, centre, radius, max(1.5, TYRE_RING * size), left, color, TYRE_INSIDE, TYRE_WORN)
    outlined_text(painter, x, y, line.tyre, letter, color, outline)


def _kept_ring(painter, centre, radius, width, left, color, inside, worn):
    """A tire compound's ring from its kept image (kept_shape); its letter goes over it as any text."""
    reach = radius + width / 2 + 1
    box = QRectF(centre.x() - reach, centre.y() - reach, 2 * reach, 2 * reach)
    inside, worn = QColor(*inside) if inside else None, QColor(*worn)
    key = ('ring', width, left, color.rgba(), inside.rgba() if inside else None, worn.rgba())
    kept_shape(painter, key, box, lambda to: _ring(to, centre, radius, width, left, color, inside, worn))


def _ring(painter, centre, radius, width, left, color, inside, worn):
    """A ring `width` wide in `color`, `inside` (None: nothing) behind its letter; with `left` (0 to 1) of its tires,
    lit only that far round, the rest `worn`."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(inside if inside is not None else Qt.NoBrush)
    painter.setPen(QPen(color if left is None else worn, width))
    painter.drawEllipse(centre, radius, radius)
    if left:
        pen = QPen(color, width)
        pen.setCapStyle(Qt.FlatCap)
        painter.setPen(pen)
        box = QRectF(centre.x() - radius, centre.y() - radius, radius * 2, radius * 2)
        painter.drawArc(box, *_tyre_span(left))
    painter.restore()


def _turbo_tyre(painter, right, line, outline):
    """The Turbo style's compound, as in its concepts: a thick ring of the compound's colour and an upright white
    letter; on the player's yellow row (styles.TURBO_INK) both dark, the ring half clear."""
    size = line.size
    width = max(1.5, TYRE_RING * 1.25 * size)
    radius = (TYRE_WIDTH * 1.08 * size - width) / 2
    ring, ink = QColor(line.tyre_color or '#ffffff'), QColor('#ffffff')
    worn = QColor(*TYRE_WORN)
    if line.tyre_color == TURBO_INK:
        ring, ink, worn = QColor(TURBO_INK), QColor(TURBO_INK), QColor(TURBO_INK)
        ring.setAlphaF(0.6)
        worn.setAlphaF(0.2)
    letter = max(6, round(size * 0.62))
    with using(TURBO_TYRE_LETTER):
        x = right - TYRE_WIDTH * size / 2 - text_advance(line.tyre, letter) / 2
        y = line.baseline - cap_height(size) / 2 + cap_height(letter) / 2
        centre = drawn_middle(painter, x, y, line.tyre, letter, ink, outline)
        outlined_text(painter, x, y, line.tyre, letter, ink, outline)
    _kept_ring(painter, centre, radius, width, _tyre_left(line), ring, None, worn.getRgb())


FUEL_EDGE = (0, 0, 0, 150)  # round a fuel bar, so it reads on any background


def draw_fuel(painter, right, line, colors):
    """A car's fuel left (Line.fuel_left) as a thin bar standing at the tire column's end `right`, as tall as
    the ring and centred on it, lit from the bottom as far as the fuel goes, as TSU's own bar over the cars
    empties; green, then yellow and red when low (hud.level_color), the empty part faint."""
    size = line.size
    width = max(2.0, FUEL_WIDTH * size)
    height = (TYRE_WIDTH - TYRE_RING / 2) * size
    middle = line.baseline - cap_height(size) / 2
    box = QRectF(right - width, middle - height / 2, width, height)
    left = min(max(line.fuel_left, 0.0), 1.0)
    colour = colors[level_color(left)]
    kept_shape(
        painter,
        ('fuel', left, colour.rgba()),
        box.adjusted(-2, -2, 2, 2),
        lambda to: _fuel_bar(to, box, left, colour),
    )


def _fuel_bar(painter, box, left, colour):
    """draw_fuel's bar in `box`, lit in `colour` as far as `left` (0 to 1)."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(*FUEL_EDGE), 1))
    painter.setBrush(QColor(*TYRE_WORN))
    painter.drawRect(box)
    if left > 0:
        painter.setPen(Qt.NoPen)
        painter.setBrush(colour)
        lit = box.height() * left
        painter.drawRect(QRectF(box.x(), box.bottom() - lit, box.width(), lit))
    painter.restore()


def _line_text(painter, x, line, colour, outline):
    """A line's text from `x`; a Standings row with an arrow (Line.arrow) has its position number turning
    over to the arrow and back in the number's own room (turned_position), the rest of the text as it is."""
    turn = turn_at(time.monotonic() - line.arrow_since) if line.arrow else SETTLED
    head = position_part(line.text) if turn != SETTLED else ''
    if not head:
        outlined_text(painter, x, line.baseline, line.text, line.size, colour, outline)
        return
    room = text_advance(head, line.size)
    painter.save()
    painter.setClipRect(
        QRectF(x + room, line.baseline - 3 * line.size, 1e6, 6 * line.size)
    )  # all but the number
    outlined_text(painter, x, line.baseline, line.text, line.size, colour, outline)
    painter.restore()
    with turned_position(painter, line.baseline, line.size, turn.height):
        if turn.face == 'number':
            outlined_text(painter, x, line.baseline, head, line.size, colour, outline)
        else:
            draw_arrow(
                painter, x, room, line.baseline - cap_height(line.size) / 2, line.size, line.arrow, outline
            )


class turned_position:
    """While in it, what is drawn is squeezed upright to `height` (0 to 1) of itself about the middle of the
    line at `baseline` in text `size`: a position number or its arrow turning over like a card (core.arrows)."""

    def __init__(self, painter, baseline, size, height):
        self.painter, self.middle, self.height = painter, baseline - cap_height(size) / 2, height

    def __enter__(self):
        self.painter.save()
        self.painter.translate(0, self.middle)
        self.painter.scale(1, max(self.height, 0.02))  # never 0: a flat transform draws nothing at all
        self.painter.translate(0, -self.middle)
        return self.painter

    def __exit__(self, *_exc):
        self.painter.restore()


MOVED_GAP = 0.1  # between the +/- column's arrow and its number, in font sizes
ARROW_WIDTH = 0.9  # an overtake arrow's width, in font sizes, at most (the number's room limits it too)
ARROW_HEIGHT = 1.1  # and its height, in capital letters' heights: as tall as the text beside it


def arrow_colour(arrow):
    """An overtake arrow's colour: green up, red down, as the section draws them (colour-blind ones too)."""
    return QColor(shaded(AHEAD_COLOR if arrow == UP else BEHIND_COLOR))


def draw_arrow(painter, left, room, middle, size, arrow, outline=None, colour=None):
    """An overtake arrow (core.arrows), a triangle pointing up or down, in the middle of the `room` pixels
    from `left`, its middle at `middle`; in `colour`, else arrow_colour, with a thin `outline` (a QColor)."""
    width = min(room, size * ARROW_WIDTH)
    height = min(cap_height(size) * ARROW_HEIGHT, width)
    centre = left + room / 2
    top, bottom = middle - height / 2, middle + height / 2
    if arrow == UP:
        points = (
            QPointF(centre, top),
            QPointF(centre + width / 2, bottom),
            QPointF(centre - width / 2, bottom),
        )
    else:
        points = (QPointF(centre, bottom), QPointF(centre + width / 2, top), QPointF(centre - width / 2, top))
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    if outline is not None and outline.alpha():
        painter.setPen(QPen(outline, max(1.0, size / 14)))
    else:
        painter.setPen(Qt.NoPen)
    painter.setBrush(colour or arrow_colour(arrow))
    painter.drawPolygon(QPolygonF(points))
    painter.restore()


def centred_x(line, width, margin):
    """Where a line starts in the middle of a box `width` wide, between its margins. A line of one character
    (the gear) by its own ink, not as a zero (glyph_left)."""
    if len(line.text) == 1 and not line.tail and not line.slot:
        return max(round(glyph_left(line.text, line.size, 0, width)), margin)
    steady = text_advance(steady_text((line.slot or line.text) + line.tail), line.size)
    return max(round((width - steady) / 2), margin)


def glyph_left(text, size, left, width):
    """Where `text` starts so its ink sits in the middle of `width` from `left`, for one character (and a gauge's
    value, _centred_text): measured as a zero (steady_text)
    a narrow 1 sat left of the middle and N or R right of it (the gear, reported by the user on 2026-12-11). Steady
    widths keep a changing number still; one character has nothing beside it to shake."""
    middle = _ink_middle(text, size, font_family())
    if middle is None:
        return left + (width - text_advance(text, size)) / 2
    return left + width / 2 - middle


@lru_cache(maxsize=512)
def _ink_middle(text, size, family):
    """The middle of `text`'s ink across, from where it starts; None for no ink (a space)."""
    ink = _metrics(size, family).tightBoundingRect(text)
    return None if ink.isEmpty() else ink.center().x()


NAME_GAP_LEAST = 0.18  # what is left of COLUMN_GAP after a long name before it is cut, in font sizes


def draw_hud(
    painter, lines, theme, scale=None, left=0, width=None, centre=False, reserve=(), snug=False, rules=True
):
    """Draw the lines from turbohud.core.hud.hud_lines with the theme's colours, at
    `scale` (the theme's own by default). `centre`: each line in the middle of a box
    `width` wide, for lines without columns. `reserve`: lines (the section's usual content)
    whose columns are made room for too, so the columns stay put as the content changes
    (a longer gap or tag moved the player list's columns: reported by the user on 2026-11-12).
    `snug`: the columns right after the longest text, not at the box's right edge (snug_width)."""
    colors = {
        'text': QColor(theme.text_color),
        'accent': QColor(shaded(theme.accent_color) if current_style().name == TURBO else theme.accent_color),
        'ahead': QColor(shaded(AHEAD_COLOR)),
        'behind': QColor(shaded(BEHIND_COLOR)),
        'lift': QColor(shaded(LIFT_COLOR)),
        'draft': QColor(shaded(DRAFT_COLOR)),
    }
    outline = _rgba(theme.outline_color)
    margin = round(MARGIN * (theme.scale if scale is None else scale))
    x = left + margin
    middle_end = before_end = tag_start = tyre_end = overall_end = lead_end = ring_end = points_end = None
    if width is not None:
        # With digits as zeros, so that the columns stay put as a timer runs.
        family = font_family()

        def steady_advance(text, size):
            return _steady_advance(text, size, family)

        if snug and not centre:
            reserve = unused_dropped(lines, reserve)
        # Not a line across the columns (a heading in larger letters): its size widened the gaps between them, more than
        # the box has room for (lines_width), and the names were cut (2026-12-23).
        placed = [line for line in (*lines, *reserve) if not line.across]
        if snug and not centre:
            width = snug_width(lines, reserve, width, margin, steady_advance)
        middle_end = middle_right(placed, width, margin, steady_advance)
        lead_end = lead_right(placed, middle_end, steady_advance)
        tyre_end = tyre_right(placed, middle_end, steady_advance)
        before_end = before_right(placed, middle_end, steady_advance, tyre_end)
        tag_start = tag_left(placed, before_end, steady_advance)
        overall_end = overall_right(placed, middle_end, tyre_end, before_end, tag_start, steady_advance)
        points_end = points_right(
            placed, overall_end, steady_advance, middle_end, tyre_end, before_end, tag_start
        )
        columns_start = first_column(
            placed, steady_advance, middle_end, tyre_end, before_end, tag_start, overall_end, points_end
        )
        gap = max((COLUMN_GAP * line.size for line in placed), default=0)
        standing_end = None  # the Session column: just before the points
        standing = standing_width(placed, steady_advance)
        if standing and columns_start is not None:
            standing_end = columns_start - gap
            columns_start = standing_end - standing
        sectors_end = None  # the Sectors column: before all the others but the next
        sectors = sectors_width(placed, steady_advance)
        if sectors and columns_start is not None:
            sectors_end = columns_start - gap
            columns_start = sectors_end - sectors
        moved_end = None  # the +/- column: just after the names
        moved = moved_width(placed, steady_advance)
        if moved and columns_start is not None:
            moved_end = columns_start - gap
            columns_start = moved_end - moved
        ring_end = tyre_end - fuel_room(placed) if tyre_end is not None else None  # the fuel bars after it
    else:
        columns_start = moved_end = sectors_end = standing_end = None
    usual_outline = outline
    for line in lines:
        # Dark letters on the player's own band (Turbo): no dark edge there.
        outline = CLEAR if line.color == TURBO_INK else usual_outline
        text_x = centred_x(line, width, margin) if (centre or line.centred) and width is not None else x
        if (
            line.rule and rules
        ):  # rules False: drawn by the section (Broadcast Pro's Standings, between its strips)
            right = left + width - margin if width is not None else None
            draw_rule(painter, x, right, line, _pick(colors, line.rule_color or 'accent'), outline)
        if line.flag:
            draw_flag(painter, x, line.baseline, line.flag, line.size, outline)
            text_x = x + FLAG_WIDTH * line.size
        # In a slot, the text ends where the slot does, whatever its length, and the tail
        # stays put: only the number changes.
        slot = text_advance(steady_text(line.slot), line.size) if line.slot else None
        number_x = text_x + slot - text_advance(line.text, line.size) if line.slot else text_x
        if columns_start is not None and not line.slot and not line.across and not (centre or line.centred):
            # Never into the first column: a name of wide letters is cut there, also in the first row of a class. It may
            # use some of the gap before it: the box is made by its letters' ink, a little less than their advance, and
            # the longest name it is made for was cut (2026-12-23).
            # A three-letter code (core.codes) may use all of it: cut, it would say nothing.
            name = line.text.removeprefix(position_part(line.text)).strip()
            gap = NAME_GAP_LEAST * line.size if len(name) > 3 else 0
            fitted = fitted_name(
                line.text, line.tail, columns_start - gap - text_x, line.size, steady_advance
            )
            if fitted != line.text:
                line = replace(line, text=fitted)
        _line_text(painter, number_x, line, _pick(colors, line.color), outline)
        if line.right and width is not None:
            right_x = width - margin - text_advance(line.right, line.size)
            outlined_text(
                painter,
                right_x,
                line.baseline,
                line.right,
                line.size,
                _pick(colors, line.right_color),
                outline,
            )
        if line.middle and middle_end is not None:
            outlined_text(
                painter,
                middle_end - text_advance(line.middle, line.size),
                line.baseline,
                line.middle,
                line.size,
                _pick(colors, line.middle_color),
                outline,
            )
        if line.moved and moved_end is not None:
            _draw_moved(painter, line, moved_end, colors, outline)
        if line.standing and standing_end is not None:
            change = standing_change(placed, steady_advance)
            _draw_standing(painter, line, standing_end, change, colors, outline)
        if line.sectors and sectors_end is not None:
            _draw_row_sectors(painter, line, sectors_end, sectors, _pick(colors, line.color), outline)
        if line.tyre and ring_end is not None:
            draw_tyre(painter, ring_end, line, outline)
        if line.fuel_left is not None and tyre_end is not None:
            draw_fuel(painter, tyre_end, line, colors)
        if line.lead and lead_end is not None:  # the gap to the leader, in its own colour or the row's
            outlined_text(
                painter,
                lead_end - text_advance(line.lead, line.size),
                line.baseline,
                line.lead,
                line.size,
                _pick(colors, line.lead_color or line.color),
                outline,
            )
        if line.tag and tag_start is not None:
            tag_color = _pick(colors, line.tag_color or line.color)
            outlined_text(painter, tag_start, line.baseline, line.tag, line.size, tag_color, outline)
        if line.points and points_end is not None:  # the Standings' Points, in the row's colour
            _draw_points(
                painter, line, points_end, _pick(colors, line.color), _pick(colors, 'ahead'), outline
            )
        if line.overall and overall_end is not None:
            outlined_text(
                painter,
                overall_end - text_advance(line.overall, line.size),
                line.baseline,
                line.overall,
                line.size,
                _pick(colors, line.color),
                outline,
            )
        if line.before and before_end is not None:
            outlined_text(
                painter,
                before_end - text_advance(line.before, line.size),
                line.baseline,
                line.before,
                line.size,
                _pick(colors, line.color),
                outline,
            )
        if line.tail:
            # From the width with digits as zeros, so that the tail stays as a number runs.
            tail_x = text_x + (slot if line.slot else text_advance(steady_text(line.text), line.size))
            # 'name@share': the tail faded in that far, outline and all (the leader's lap in the lap title).
            name, _at, share = line.tail_color.partition('@')
            painter.save()
            painter.setOpacity(painter.opacity() * (float(share) if share else 1.0))
            outlined_text(painter, tail_x, line.baseline, line.tail, line.size, _pick(colors, name), outline)
            painter.restore()


def delta_bar_parts(width, height, fill):
    """(the bar's rectangle, where it fills, the x of its middle) in a box of that size, as
    (x, y, width, height). `fill`: -1 to 1, left to right from the middle."""
    inset = DELTA_BAR_INSET
    inner = width - 2 * inset
    middle = width / 2
    reach = abs(fill) * inner / 2
    left = middle - reach if fill < 0 else middle
    return (inset, inset, inner, height - 2 * inset), (left, inset, reach, height - 2 * inset), middle


DELTA_BAR_DARKER = 130  # the fill a little darker than the text colours, so the white delta reads on it


def delta_bar_color(trend):
    """'#rrggbb' for a delta bar's `trend`: green at -1 (gaining), red at 1 (losing), and
    in between, through yellow, only while it fades from one to the other."""
    return blend(shaded(AHEAD_COLOR), shaded(BEHIND_COLOR), (trend + 1) / 2)


def draw_delta_bar(painter, width, height, fill, trend, text, theme, rows=()):
    """The delta bar: a dark track with round ends, filled from the middle (right when
    ahead), green while gaining and red while losing, with the delta over it. In a HUD style its
    own look (_styled_delta_bar)."""
    if current_style().name != CLASSIC:
        _styled_delta_bar(painter, width, height, fill, trend, text, theme, rows)
        return
    track, filled, middle = delta_bar_parts(width, height, fill)
    radius = track[3] / 2
    outline = QPainterPath()
    outline.addRoundedRect(QRectF(*track), radius, radius)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(grounded(DELTA_BAR_TRACK))
    painter.drawPath(outline)
    painter.setClipPath(outline)  # the fill's outer end follows the round end; the middle stays straight
    painter.fillRect(QRectF(*filled), QColor(delta_bar_color(trend)).darker(DELTA_BAR_DARKER))
    painter.fillRect(QRectF(middle - 1, track[1], 2, track[3]), QColor(255, 255, 255, 170))
    painter.restore()
    size = max(round(height * DELTA_BAR_TEXT), 8)
    x = (width - text_advance(steady_text(text), size)) / 2
    baseline = (height + cap_height(size)) / 2
    outlined_text(painter, x, baseline, text, size, QColor(theme.text_color), _rgba(theme.outline_color))


CLEAR = QColor(0, 0, 0, 0)  # no outline: text on a style's panel


def _centred_text(painter, text, size, left, width, baseline, colour, outline, by_ink=False):
    """`text` in the middle of `width` from `left`: with its digits as zeros, so a running number keeps still, or
    `by_ink` by what is drawn, for one that changes seldom inside a ring, where a narrow 1 shows."""
    if by_ink or len(text) == 1:  # one character: the gear, a one-digit place (glyph_left)
        x = glyph_left(text, size, left, width)
    else:
        x = left + (width - text_advance(steady_text(text), size)) / 2
    outlined_text(painter, x, baseline, text, size, colour, outline)


def _styled_delta_bar(painter, width, height, fill, trend, text, theme, rows=()):
    """The delta bar in a HUD style. Broadcast: a dark slab, the gain or loss a solid block from the
    middle, the delta in white over it. Cockpit: a rounded card, the delta in its colour above a thin
    track with a marker at its middle. Minimal: no box, the delta in its colour over a thin line."""
    style = current_style()
    colour = QColor(delta_bar_color(trend))
    fill = min(max(fill, -1.0), 1.0)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    if style.name in ('broadcast', BROADCAST2):
        painter.setBrush(QColor(*style.panel))
        if style.cut:  # Broadcast Pro: its corners cut, the red rail at its left
            painter.drawPath(angular_path(QRectF(0, 0, width, height), style.cut))
        else:
            painter.drawRoundedRect(QRectF(0, 0, width, height), style.radius, style.radius)
        _track, filled, middle = delta_bar_parts(width, height, fill)
        painter.fillRect(QRectF(*filled), colour.darker(115))
        painter.fillRect(QRectF(middle - 1, filled[1], 2, filled[3]), QColor(255, 255, 255, 200))
        if style.rail:
            painter.fillRect(QRectF(0, 0, style.rail, height - style.cut), QColor(shaded(style.accent)))
        painter.restore()
        size = max(round(height * DELTA_BAR_TEXT), 8)
        _centred_text(painter, text, size, 0, width, (height + cap_height(size)) / 2, QColor('white'), CLEAR)
        return
    if style.name == 'cockpit':
        painter.restore()
        full = bool(rows) and height >= CARD_FULL_LEAST and pill_parts(rows) is not None
        _cockpit_pills(painter, width, height, fill, colour, text, theme, rows if full else ())
        return
    if rows and height >= CARD_FULL_LEAST and card_parts(rows)[1]:
        painter.restore()
        _minimal_with_laps(painter, width, height, fill, colour, text, theme, rows)
        return
    # Minimal
    top, thick = line_band(height * 0.78, height * 0.16)
    line = QRectF(width * 0.05, top, width * 0.9, thick)
    painter.setBrush(QColor(*LINE_UNDER))
    painter.drawRect(line.adjusted(-1, -1, 1, 1))
    painter.setBrush(QColor(*LINE_TRACK))
    painter.drawRect(line)
    reach = abs(fill) * line.width() / 2
    middle = line.center().x()
    painter.setBrush(colour)
    painter.drawRect(QRectF(middle - reach if fill < 0 else middle, line.y(), reach, line.height()))
    painter.fillRect(QRectF(middle - 1, line.y() - thick, 2, thick * 3), QColor('white'))
    painter.restore()
    size = max(round(height * 0.62), 8)
    baseline = top - height * 0.1
    _centred_text(painter, text, size, 0, width, baseline, colour, _rgba(SHADOW_OUTLINE))


MINIMAL_LABEL = (255, 255, 255, 180)  # the Minimal delta's labels (LAST, BEST): white, a little faint


def _minimal_with_laps(painter, width, height, fill, colour, text, theme, rows):
    """The Minimal delta bar with room for it (CARD_FULL_LEAST), as in the concept: the delta big in its
    colour, the thin line under it filled from the middle, and LAST and BEST with their times (My laps'
    row, in its colours) side by side under that, in the middle."""
    size, baseline, top, thick, small, laps_baseline = minimal_delta_layout(height)
    shadow = _rgba(SHADOW_OUTLINE)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    line = QRectF(width * 0.15, top, width * 0.7, thick)
    painter.setBrush(QColor(*LINE_UNDER))
    painter.drawRect(line.adjusted(-1, -1, 1, 1))
    painter.setBrush(QColor(*LINE_TRACK))
    painter.drawRect(line)
    reach = abs(min(max(fill, -1.0), 1.0)) * line.width() / 2
    middle = line.center().x()
    painter.setBrush(colour)
    painter.drawRect(QRectF(middle - reach if fill < 0 else middle, line.y(), reach, line.height()))
    painter.fillRect(QRectF(middle - 1, line.y() - thick, 2, thick * 3), QColor('white'))
    painter.restore()
    _centred_text(painter, text, size, 0, width, baseline, colour, shadow)
    colors = _theme_colours(theme)
    pieces = []
    for label, value, shade_name in card_parts(rows)[1]:
        pieces.append((label.upper() + ' ', QColor(*MINIMAL_LABEL)))
        pieces.append((value, _pick(colors, shade_name)))
    gap = text_advance('    ', small)
    whole = sum(text_advance(piece, small) for piece, _colour in pieces) + gap * (len(pieces) // 2 - 1)
    x = (width - whole) / 2
    for index, (piece, piece_colour) in enumerate(pieces):
        outlined_text(painter, x, laps_baseline, piece, small, piece_colour, shadow)
        x += text_advance(piece, small) + (gap if index % 2 else 0)


PILL_DOTS = (255, 255, 255, 30)  # the Cockpit delta bar's dotted track
PILL_NUMBER = '#ffd23f'  # the lap's number in the top pill: yellow, as in the user's ideas
PILL_MARK = (255, 255, 255, 150)  # the bar's middle


def _pill(painter, x, y, width, height, style):
    """A Cockpit pill: the style's panel with round ends and its thin light edge."""
    painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
    painter.setBrush(QColor(*style.panel))
    painter.drawRoundedRect(QRectF(x + 0.5, y + 0.5, width - 1, height - 1), height / 2, height / 2)
    painter.setPen(Qt.NoPen)


def _cockpit_pills(painter, width, height, fill, colour, text, theme, rows):
    """The Cockpit delta bar as the user's ideas have it (2026-12-09): three pills one under another in the
    middle of the box. On top the last lap: its number in yellow, its time in its colour (purple fastest, green
    own best) and how far it was off the best in red; with no last lap yet, the running lap. Then the bar, a
    dotted dark track that fills from its middle, green to the left while gaining and red to the right while
    losing; then the delta large in the bar's colour. Without `rows` (a short box, or nothing to show) only
    the bar and the delta. All digits in the style's (Style.numbers)."""
    style = current_style()
    parts = pill_parts(rows) if rows else None
    place = pills_layout(width, height, parts is not None)
    numbers = using(style.numbers) if style.numbers else _same_font()
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    # The bar: a pill with dots, the gain or loss a block from its middle.
    top, tall = place.bar
    left, across = place.side, width - 2 * place.side
    _pill(painter, left, top, across, tall, style)
    step = max(4.0, tall * 0.3)
    painter.setBrush(QColor(*PILL_DOTS))
    dot = max(1.0, step * 0.18)
    y = top + tall / 2 - step
    while y <= top + tall / 2 + step + 0.1:
        x = left + tall / 2
        while x <= left + across - tall / 2:
            painter.drawEllipse(QPointF(x, y), dot, dot)
            x += step
        y += step
    middle = width / 2
    block = tall * 0.62
    reach = abs(min(max(fill, -1.0), 1.0)) * (across / 2 - tall / 2)
    if reach >= 1:
        painter.setBrush(colour)
        x = middle - reach if fill < 0 else middle
        painter.drawRoundedRect(QRectF(x, top + (tall - block) / 2, reach, block), 2, 2)
    painter.fillRect(QRectF(middle - 1, top + (tall - block) / 2 - 1, 2, block + 2), QColor(*PILL_MARK))
    # The delta, large, in its own pill.
    top, tall = place.delta
    size = max(8, round(tall * PILL_TEXT))
    with numbers:
        wide = text_advance(steady_text(text), size) + tall
        _pill(painter, (width - wide) / 2, top, wide, tall, style)
        painter.restore()
        _centred_text(painter, text, size, 0, width, top + (tall + cap_height(size)) / 2, colour, CLEAR)
        if parts is None:
            return
        # The last lap's pill.
        top, tall = place.top
        size = max(7, round(tall * PILL_TEXT))
        colors = _theme_colours(theme)
        pieces = []
        if parts.number is not None:
            pieces.append((f'{parts.number}:', QColor(shaded(PILL_NUMBER))))
        pieces.append((parts.time, _pick(colors, parts.colour)))
        if parts.gap:
            pieces.append((parts.gap, QColor(shaded(BEHIND_COLOR))))
        space = size * 0.55
        whole = sum(text_advance(steady_text(piece), size) for piece, _c in pieces) + space * (
            len(pieces) - 1
        )
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        _pill(painter, (width - whole - tall) / 2, top, whole + tall, tall, style)
        painter.restore()
        x = (width - whole) / 2
        baseline = top + (tall + cap_height(size)) / 2
        for piece, piece_colour in pieces:
            outlined_text(painter, x, baseline, piece, size, piece_colour, CLEAR)
            x += text_advance(steady_text(piece), size) + space


GAUGE_LABEL = (201, 209, 221)  # a Cockpit gauge's name
GAUGE_LINE_COLOUR = (255, 255, 255, 28)  # the thin line between two gauges in their panel


def draw_gauge(painter, x, y, box, row, theme):
    """A Cockpit gauge (hud.GaugeBox `box`) at (x, y) in its panel: a ring lit round from the top as far
    as the row's bar is full (its colour; Legacy and colour-blind colours as the bar's), the value inside
    it in the row's colour, the name and note below it, or at its right one under another. A row without
    a bar (fuel to finish) has its value there, bigger, with no ring."""
    style = current_style()
    colors = _theme_colours(theme)
    ring_left = (box.width - box.ring) / 2 if box.ring_left is None else box.ring_left
    ring = QRectF(x + ring_left, y + box.ring_top, box.ring, box.ring)
    stroke = max(2.0, box.ring * GAUGE_STROKE)
    inner = ring.adjusted(stroke / 2, stroke / 2, -stroke / 2, -stroke / 2)
    if row.level:
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        fill, colour = min(max(row.level[0], 0.0), 1.0), row.level[1]
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(*PILL_TRACK), stroke, Qt.SolidLine, Qt.FlatCap))
        painter.drawEllipse(inner)
        if fill > 0:
            painter.setPen(QPen(_pick(colors, colour), stroke, Qt.SolidLine, Qt.RoundCap))
            painter.drawArc(inner, 90 * 16, -round(fill * 360 * 16))
        painter.restore()
    value = row.right
    if value:
        size = box.value_size if row.level else round(box.value_size * (1.3 if box.stacked else 1.6))
        room = inner.width() - 2 * stroke if row.level or box.stacked else box.width - 2 * box.ring_top
        with using(style.numbers) if style.numbers else _same_font():
            while size > 6 and text_advance(value, size) > room:
                size -= 1
            baseline = ring.center().y() + cap_height(size) / 2
            # By its ink: as zeros, 11% sat 7 pixels left of the ring's middle (reported by the user on 2026-12-16).
            colour = _pick(colors, row.right_color)
            _centred_text(painter, value, size, ring.x(), ring.width(), baseline, colour, CLEAR, by_ink=True)
    note = row.tail.strip()
    label_baseline = box.label_baseline
    if box.stacked and note:  # the name and note together level with the ring's middle
        label_baseline -= box.line / 2
    for text, baseline, colour in (
        (
            row.text.upper(),
            label_baseline,
            QColor(*GAUGE_LABEL),
        ),  # in capitals, as the cards' labels (2026-12-09)
        (note, box.note_baseline, _pick(colors, row.tail_color)),
    ):
        if not text:
            continue
        size = box.label_size
        if box.text_left is None:
            while size > 6 and text_advance(text, size) > box.width - 2:
                size -= 1
            _centred_text(painter, text, size, x, box.width, y + baseline, colour, CLEAR)
        else:
            room = box.width - box.text_left - box.ring_top
            while size > 6 and text_advance(text, size) > room:
                size -= 1
            outlined_text(painter, x + box.text_left, y + baseline, text, size, colour, CLEAR)


SPEED_LABEL_ALPHA = 190  # the Minimal speed's labels (KM/H, LAP): a little fainter than the numbers


def draw_speed_row(painter, box, parts, theme, revs=None):
    """The Minimal speed side by side (hud.SpeedRowBox `box`): the speed right-aligned under its unit,
    the gear in the middle under the rev lights (`revs`: hud.Sectors' colours, None for an unlit one;
    None: none), the running lap left-aligned under LAP. `parts`: hud.speed_parts of the rows shown, each
    in its own colour; a column whose row is missing stays empty."""
    colors = _theme_colours(theme)
    outline = _rgba(theme.outline_color)
    label_colour = QColor(theme.text_color)
    label_colour.setAlpha(SPEED_LABEL_ALPHA)
    for column in box.columns:
        row = parts.get(column.kind)
        if row is None:
            continue
        colour = _pick(colors, row.color)
        right = column.left + column.width
        if column.kind == 'speed':
            label = speed_label(row)
            outlined_text(
                painter,
                right - text_advance(label, box.label_size),
                box.label_baseline,
                label,
                box.label_size,
                label_colour,
                outline,
            )
            outlined_text(
                painter,
                right - text_advance(row.text, box.number_size),
                box.baseline,
                row.text,
                box.number_size,
                colour,
                outline,
            )
        elif column.kind == 'gear':
            if revs:
                draw_rev_dots(painter, QRectF(column.left, box.dots_top, column.width, box.dots_height), revs)
            _centred_text(
                painter, row.text, box.gear_size, column.left, column.width, box.baseline, colour, outline
            )
        else:
            outlined_text(
                painter, column.left, box.label_baseline, LAP_LABEL, box.label_size, label_colour, outline
            )
            outlined_text(painter, column.left, box.baseline, row.text, box.number_size, colour, outline)


BAR_LINE = (255, 255, 255, 34)  # the faint line between the Broadcast bar's columns
BAR_BLOCK_EVEN = (255, 255, 255, 46)  # the delta's block with no gain or loss (white text)


def bar_gear_colour(name, text, accent, share=None):
    """The Broadcast bar's gear colour: the text's (white), the style's red accent near the shift (the row's
    'behind', red in Classic). It was the other way round, the accent at low revs and Classic's light red near
    the shift, which looked white on the navy panel (reported by the user, 2026-12-06). With the rev bar's
    `share` the colour stays white until the red rev lights and glides to the accent across them (hud.gear_blend;
    no yellow since 2026-12-09, asked for by the user)."""
    if share is not None:
        return gear_blend(share, text, accent)
    if name == 'behind':
        return accent
    return name if name.startswith('#') else text  # 'lift' (yellow) too: white


def draw_bar(painter, box, parts, theme, accent, revs=None, pedals=(None, None), modules=False):
    """The Broadcast bottom bar (hud.BarBox `box`) on its panel: the running lap under CURRENT, the delta
    on a block in its colour under VS BEST, the gear white, yellow and in `accent` near the shift (bar_gear_colour) with
    the speed and its unit beside it under the rev lights as segments (`revs`: hud.Sectors' colours), and
    THR and BRK as bars across (`pedals`: throttle, brake, 0 to 1 or None), a faint line between them.
    `parts`: hud.speed_parts of the rows shown; a column whose row is missing stays empty. With `modules`
    (Broadcast Pro's lower bar), each column on a charcoal module of its own with a cut corner and a thin
    line of `accent` along its top, in place of the lines between them."""
    colors = _theme_colours(theme)
    outline = _rgba(theme.outline_color)
    label_colour = QColor(theme.text_color)
    label_colour.setAlpha(SPEED_LABEL_ALPHA)
    white = QColor(theme.text_color)
    cap = box.label_size * CAP_SHARE
    top = box.label_baseline - cap
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    if modules:
        _bar_modules(painter, box, top, accent)
    for index, column in enumerate(box.columns):
        if index and not modules:  # the line between it and the column before
            gap = column.left - (box.columns[index - 1].left + box.columns[index - 1].width)
            x = column.left - gap / 2
            painter.fillRect(QRectF(x, top, 1, box.baseline - top), QColor(*BAR_LINE))
        row = parts.get('speed' if column.kind == 'pedals' else column.kind)
        if row is None:
            continue
        if column.kind == 'lap':
            outlined_text(
                painter, column.left, box.label_baseline, BAR_LAP_LABEL, box.label_size, label_colour, outline
            )
            outlined_text(
                painter,
                column.left,
                box.baseline,
                row.text,
                box.number_size,
                _pick(colors, row.color),
                outline,
            )
        elif column.kind == 'delta':
            outlined_text(
                painter,
                column.left,
                box.label_baseline,
                BAR_DELTA_LABEL,
                box.label_size,
                label_colour,
                outline,
            )
            tall = box.number_size * CAP_SHARE
            block = QRectF(
                column.left, box.baseline - tall - box.block_pad, column.width, tall + 2 * box.block_pad
            )
            even = row.color in ('', 'text')
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(*BAR_BLOCK_EVEN) if even else _pick(colors, row.color))
            painter.drawRoundedRect(block, 2, 2)
            _centred_text(
                painter, row.text, box.number_size, column.left, column.width, box.baseline, white, outline
            )
        elif column.kind == 'speed':
            gear = parts.get('gear')
            left = column.left
            if gear is not None and box.gear_width:
                share = getattr(revs, 'share', None)
                colour = QColor(shaded(bar_gear_colour(gear.color, theme.text_color, accent, share)))
                _centred_text(
                    painter, gear.text, box.gear_size, left, box.gear_width, box.baseline, colour, outline
                )
                left += box.gear_width + 2 * box.unit_gap
            unit = speed_label(row)
            number_width = (
                column.left + column.width - left - box.unit_gap - text_advance(unit, box.label_size)
            )
            right = left + number_width
            outlined_text(
                painter,
                right - text_advance(row.text, box.number_size),
                box.baseline,
                row.text,
                box.number_size,
                _pick(colors, row.color),
                outline,
            )
            outlined_text(
                painter, right + box.unit_gap, box.baseline, unit, box.label_size, label_colour, outline
            )
            if revs:
                draw_rev_segments(painter, QRectF(left, top, column.left + column.width - left, cap), revs)
        else:  # the pedals: THR on the labels' line, BRK on the numbers'
            width = column.width - text_advance(BAR_BRAKE, box.label_size) - 2 * box.unit_gap
            throttle, brake = pedals
            for name, fill, colour, baseline in (
                (BAR_THROTTLE, throttle, AHEAD_COLOR, box.label_baseline),
                (BAR_BRAKE, brake, BEHIND_COLOR, box.baseline),
            ):
                outlined_text(painter, column.left, baseline, name, box.label_size, label_colour, outline)
                rect = QRectF(column.left + column.width - width, baseline - cap, width, cap)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(*SEGMENT_OFF))
                painter.drawRoundedRect(rect, 2, 2)
                if fill:
                    painter.setBrush(QColor(shaded(colour)))
                    painter.drawRoundedRect(
                        QRectF(rect.x(), rect.y(), rect.width() * min(max(fill, 0.0), 1.0), rect.height()),
                        2,
                        2,
                    )
    painter.restore()


MODULE_EDGE = 2.0  # the accent line along the top of a Broadcast Pro bar's module, in pixels


def _bar_modules(painter, box, top, accent):
    """Broadcast Pro's lower bar modules (draw_bar, `modules`): one per column, from halfway into the gap before
    it to halfway into the gap after (less a slit between two), from above its label to below its number, each
    charcoal with its top right corner cut and a thin line of `accent` along its top."""
    columns = box.columns
    inset = box.block_pad
    upper, lower = top - inset, box.baseline + inset
    painter.save()
    painter.setPen(Qt.NoPen)
    for index, column in enumerate(columns):
        before = column.left - (columns[index - 1].left + columns[index - 1].width) if index else 0.0
        after = columns[index + 1].left - (column.left + column.width) if index + 1 < len(columns) else 0.0
        slit = max(1.0, inset / 2)
        left = column.left - (before / 2 - slit / 2 if index else inset)
        right = column.left + column.width + (after / 2 - slit / 2 if after else inset)
        rect = QRectF(left, upper, right - left, lower - upper)
        cut = (
            min(inset, rect.height() / 4) if current_style().cut else 0.0
        )  # plain where its bar is (plain_shaped)
        painter.fillPath(angular_path(rect, cut), QColor(*second_panel(current_style())))
        painter.fillRect(QRectF(left, upper, rect.width() - cut, MODULE_EDGE), QColor(shaded(accent)))
    painter.restore()


BADGE_RADIUS = 0.18  # a Cockpit position badge's corners, as a share of its side: a square, softened
# A Cockpit badge's side, in font sizes: its top (its middle 0.36 above the baseline) stays clear of a
# class line (RULE_MIDDLE above it; reported by the user on 2026-12-06: the squares crossed it).
BADGE_SIDE = 1.2
BADGE_FAINT = 150  # a Minimal position's alpha: fainter than the name, as in the concept


def draw_position(
    painter,
    left,
    room,
    baseline,
    size,
    number,
    fill=None,
    side=0.0,
    outline=None,
    arrow='',
    since=0.0,
    ink=None,
    slant=0.0,
):
    """A list's position (Row.badge) in the `room` pixels from `left` its row keeps for it (styles.BADGE_ROOM),
    on the line at `baseline` in text `size`. With `fill` (a QColor), the Cockpit's: a square `side` wide in
    the middle of that room, the number white in its middle, every badge the same size whatever the digits
    (asked for by the user on 2026-12-06: round badges of two widths looked unclean). Without, the
    Minimal's: the number and a dot, faint, ending where the room does, so the digits line up.

    With an overtake `arrow` begun at monotonic time `since` (core.arrows), the position turns over like a
    card to the arrow and back: on Cockpit the badge, its back in the arrow's colour with a white arrow; on
    Minimal the faint number to the arrow in its colour. `ink` (a QColor): the badge's number in it, not white (the
    Cockpit's white and yellow badges, from the user's ideas of 2026-12-09). `slant`: Broadcast Pro's, the
    badge as wide as the room, `side` tall, leaning as a parallelogram that far (angular_path). With `ink` and no
    `fill`, Turbo's: the number alone, in it."""
    turn = turn_at(time.monotonic() - since) if arrow else SETTLED
    if turn != SETTLED:
        with turned_position(painter, baseline, size, turn.height):
            if turn.face == 'number':
                draw_position(
                    painter, left, room, baseline, size, number, fill, side, outline, ink=ink, slant=slant
                )
            elif fill is not None:
                draw_position(
                    painter, left, room, baseline, size, '', arrow_colour(arrow), side, outline, slant=slant
                )
                middle = baseline - cap_height(size) / 2
                inner = side * 0.7  # the white arrow clear of the badge's edges
                white = QColor(255, 255, 255)
                draw_arrow(painter, left + (room - inner) / 2, inner, middle, size, arrow, None, white)
            else:
                clear = _rgba(outline) if outline is not None else None
                shown = text_advance(f'{number}.', size)  # over the number, which ends where the room does
                draw_arrow(
                    painter, left + room - shown, shown, baseline - cap_height(size) / 2, size, arrow, clear
                )
        return
    white = QColor(255, 255, 255)
    clear = _rgba(outline) if outline is not None else CLEAR  # outline: '#rrggbbaa', or None for none
    if fill is not None:
        middle = baseline - cap_height(size) / 2
        wide = room if slant else side
        square = QRectF(left + (room - wide) / 2, middle - side / 2, wide, side)
        kept_shape(
            painter,
            ('badge', fill.rgba(), slant),
            square.adjusted(-1, -1, 1, 1),
            lambda to: _badge(to, square, fill, slant),
        )
        if not number:  # the badge's back, for an overtake arrow
            return
        number_size = size if text_advance(number, size) <= wide * 0.86 else max(6, round(size * 0.82))
        # Its ink in the badge's middle, both ways (reported by the user on 2026-12-10: the numbers sat off the
        # middle, Broadcast Pro's italic digits leaning right of their advance, and digits not as tall as capitals).
        x, baseline = ink_centred(number, number_size, square.center())
        outlined_text(
            painter, x, baseline, number, number_size, ink or white, CLEAR if ink is not None else clear
        )
        return
    if ink is not None:  # Turbo's: plain, its digits ending where the room does
        wide = text_advance(number, size)
        outlined_text(painter, left + room - wide, baseline, number, size, ink, clear)
        return
    white.setAlpha(BADGE_FAINT)
    text = f'{number}.'
    outlined_text(painter, left + room - text_advance(text, size), baseline, text, size, white, clear)


def _badge(painter, square, fill, slant):
    """draw_position's badge without its number."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(fill)
    if slant:
        painter.drawPath(angular_path(square, slant))
    else:
        painter.drawRoundedRect(square, square.height() * BADGE_RADIUS, square.height() * BADGE_RADIUS)
    painter.restore()


def draw_strip(painter, box, slant, colour, rail=0.0, rail_colour=None):
    """A row's slanted strip in Broadcast Pro's Standings (window._paint_strips), in `colour`, with a `rail` that wide
    down its left edge in `rail_colour` (None: no rail)."""

    def draw(to):
        to.setRenderHint(QPainter.Antialiasing)
        to.fillPath(angular_path(box, slant), colour)
        if rail_colour is not None:
            to.fillPath(rail_path(box, slant, rail), rail_colour)

    key = ('strip', slant, colour.rgba(), rail, rail_colour.rgba() if rail_colour is not None else None)
    kept_shape(painter, key, box.adjusted(-1, -1, 1, 1), draw)


LEADER_TITLE = (159, 184, 216)  # the Broadcast leader banner's title: the concept's pale blue


def draw_leader_text(painter, box, rows, height, theme, right, badge_ink=None, title_ink=None):
    """The Broadcast leader banner's texts (hud.LeaderBox `box`) in a box `height` tall: P1 in the middle of
    its block, then the title (rows[0]) small and the name (rows[1]) under it, in capitals, each in the
    middle of the room from the block to `right` (the box's end, or the winner's flag; asked for by the user
    on 2026-12-06), the pair in the middle of the height. `badge_ink` and `title_ink` (QColors): P1 and the title in
    those, not white and the pale blue (Broadcast Pro's dark P1 on white, its white title on red)."""
    down = (height - box.height) / 2
    white = QColor(theme.text_color)
    badge_baseline = height / 2 + cap_height(box.badge_size) / 2
    _centred_text(
        painter, LEADER_BADGE, box.badge_size, 0, box.block, badge_baseline, badge_ink or white, CLEAR
    )
    title, name = (rows[0].text, rows[1].text) if len(rows) > 1 else ('', rows[0].text if rows else '')
    room = max(0.0, right - box.block)
    if title:
        _centred_text(
            painter,
            title.upper(),
            box.title_size,
            box.block,
            room,
            down + box.title_baseline,
            title_ink or QColor(*LEADER_TITLE),
            CLEAR,
        )
    _centred_text(
        painter, name.upper(), box.name_size, box.block, room, down + box.name_baseline, white, CLEAR
    )


def draw_leader2_text(painter, box, rows, theme, slab, tab, name_left, badge_ink, title_ink):
    """Broadcast Pro's leader banner texts, as the user's concept (2026-12-10): P1 in the middle of its block on the
    slab (`slab`: (top, bottom)), the title in the middle of its raised tab (`tab`: QRectF), the driver's name in
    capitals from `name_left`, in the middle of the slab's height. P1 no taller than the slab leaves room for."""
    white = QColor(theme.text_color)
    top, bottom = slab
    middle = (top + bottom) / 2
    badge = min(box.badge_size, max(6, round((bottom - top) * 0.82)))
    _centred_text(
        painter, LEADER_BADGE, badge, 0, box.block, middle + cap_height(badge) / 2, badge_ink, CLEAR
    )
    title, name = (rows[0].text, rows[1].text) if len(rows) > 1 else ('', rows[0].text if rows else '')
    if title:
        baseline = tab.center().y() + cap_height(box.title_size) / 2
        _centred_text(
            painter, title.upper(), box.title_size, tab.left(), tab.width(), baseline, title_ink, CLEAR
        )
    size = min(box.name_size, max(6, round((bottom - top) * 0.78)))
    outlined_text(painter, name_left, middle + cap_height(size) / 2, name.upper(), size, white, CLEAR)


def draw_stopwatch(painter, centre, diameter, colour):
    """A stopwatch outline `diameter` across round `centre` (a QPointF) in `colour`: a ring, the crown on top, a
    hand at one o'clock (Broadcast Pro's fastest lap, from the user's concept of 2026-12-10)."""
    pen = QPen(colour, max(1.2, diameter * 0.11))
    pen.setCapStyle(Qt.RoundCap)
    ring = diameter * 0.82
    centre = QPointF(centre.x(), centre.y() + diameter * 0.08)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(pen)
    painter.setBrush(Qt.NoBrush)
    painter.drawEllipse(centre, ring / 2, ring / 2)
    top = centre.y() - ring / 2
    painter.drawLine(QPointF(centre.x(), top), QPointF(centre.x(), top - diameter * 0.1))
    painter.drawLine(
        QPointF(centre.x() - diameter * 0.12, top - diameter * 0.14),
        QPointF(centre.x() + diameter * 0.12, top - diameter * 0.14),
    )
    painter.drawLine(centre, QPointF(centre.x() + ring * 0.2, centre.y() - ring * 0.28))
    painter.restore()


PENALTY_DARK = '#111111'  # the PENALTY label on Broadcast's orange block


def draw_penalty(painter, box, rows, width, height, theme, orange, broadcast, angular=False):
    """A penalty box in Broadcast or Cockpit (hud.PenaltyBox `box`, hud.PENALTY_LAYOUTS) `width` x `height`, its
    parts in the middle of the height (asked for by the user on 2026-12-08, from a player: the same orange box in
    every style). Broadcast (`broadcast`): a dark slab, an `orange` block at the left with PENALTY, the title in
    white, the seconds left big at the right in orange, and along the bottom a bar of the penalty left, draining.
    Cockpit: a rounded panel with an orange edge, a countdown ring at the left with the seconds in it (its empty
    part growing clockwise, as the tire rings), PENALTY small in orange over the title. Without seconds (a jump
    start, or not known) no bar and a whole ring. With `angular` (Broadcast Pro, in Broadcast's box) the slab's
    corners cut and the orange block's right end slanted."""
    style = current_style()
    title, seconds, share = penalty_parts(rows)
    white, accent = QColor(theme.text_color), QColor(shaded(orange))
    down = (height - box.height) / 2
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    slab = QPainterPath()
    if angular:
        slab = angular_path(QRectF(0.5, 0.5, width - 1, height - 1), style.cut)
    else:
        slab.addRoundedRect(QRectF(0.5, 0.5, width - 1, height - 1), style.radius, style.radius)
    if broadcast:
        painter.fillPath(slab, grounded((*style.panel[:3], 235)))
        painter.setClipPath(slab)  # the block's and the bar's corners as round as the slab's
        if angular:  # the block's right end leaning into the gap after PENALTY
            lean = min(box.pad, height * 0.3)
            painter.fillPath(slanted_path(0, 0, box.lead + lean / 2, height, lean), accent)
        else:
            painter.fillRect(QRectF(0, 0, box.lead, height), accent)

        if share is not None:
            bar = QRectF(0, height - box.bar, width, box.bar)
            painter.fillRect(bar, QColor(*PILL_TRACK))
            painter.fillRect(QRectF(0, bar.y(), width * share, box.bar), accent)
        painter.setClipping(False)
        middle = (height - box.bar) / 2 + cap_height(box.label_size) / 2
        _centred_text(
            painter, PENALTY_LABEL, box.label_size, 0, box.lead, middle, QColor(PENALTY_DARK), CLEAR
        )
        outlined_text(painter, box.text_left, down + box.title_baseline, title, box.title_size, white, CLEAR)
        if seconds:
            right = width - box.pad - text_advance(seconds, box.title_size)
            outlined_text(painter, right, down + box.title_baseline, seconds, box.title_size, accent, CLEAR)
    else:
        painter.setPen(
            QPen(accent, 1.5) if style.framed else Qt.NoPen
        )  # its outline, a border (Style.framed)
        painter.setBrush(QColor(*style.panel))
        painter.drawPath(slab)
        ring = box.lead - box.pad / 2
        stroke = max(2.0, ring * 0.12)
        circle = QRectF(box.pad / 2, (height - ring) / 2, ring, ring).adjusted(
            stroke / 2, stroke / 2, -stroke / 2, -stroke / 2
        )
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor(*PILL_TRACK), stroke))
        painter.drawEllipse(circle)
        pen = QPen(accent, stroke)
        pen.setCapStyle(Qt.FlatCap)
        painter.setPen(pen)
        painter.drawArc(circle, 90 * 16, round((1.0 if share is None else share) * 5760))
        if seconds:
            number = seconds.removesuffix(' s')
            size = max(6, round(box.label_size * 0.95))
            baseline = height / 2 + cap_height(size) / 2
            _centred_text(painter, number, size, circle.x(), circle.width(), baseline, white, CLEAR)
        outlined_text(
            painter, box.text_left, down + box.label_baseline, PENALTY_LABEL, box.label_size, accent, CLEAR
        )
        outlined_text(painter, box.text_left, down + box.title_baseline, title, box.title_size, white, CLEAR)
    painter.restore()


RING_SWEEP = 270  # the Cockpit dial's ring, in degrees: open at the bottom


RING_FACE = (12, 14, 19, 235)  # inside the Cockpit gear's ring: nearly solid, so the gear reads on any road
RING_LABEL = (201, 209, 221)  # KM/H and LAP over their numbers
STRIP_FACE = (8, 9, 12, 230)  # the fuel strip along the card's foot
STRIP_EDGE = (255, 255, 255, 60)
RING_LIGHT_OFF = (255, 255, 255, 38)  # an unlit rev light


PEDAL_ARC_GAP = 12  # degrees left open at the top and the bottom between the brake's arc and the throttle's
PEDAL_ARC_STROKE = 0.7  # an arc's thickness, in the rev ring's
PEDAL_ARC_SPACE = 0.5  # between it and the rev ring, in the rev ring's thickness
PEDAL_WORDS = (('BRAKE', 225.0), ('THROTTLE', 315.0))  # each name and the middle of its run, degrees round
PEDAL_WORD_SWEEP = 80.0  # a name's run at most, degrees: it is drawn smaller where longer
PEDAL_WORD_SIZE = 1.5  # the names' text size, in the rev ring's thickness
PEDAL_GEAR_SHARE = 0.8  # the gear's size with the pedals in the ring
PEDAL_GEAR_LIFT = 0.06  # and how far it moves up, in the ring's width


def pedal_word_size(size, baseline):
    """The text size of both pedals' names along a circle of radius `baseline`: at most `size`, and small enough that
    the longer name runs no more than PEDAL_WORD_SWEEP degrees round; both the same size."""
    longest = max((word for word, _middle in PEDAL_WORDS), key=lambda word: text_advance(word, size))
    while size > 5 and math.degrees(text_advance(longest, size) / baseline) > PEDAL_WORD_SWEEP:
        size -= 1
    return size


def draw_pedal_arcs(painter, ring, stroke, pedals, colors, label_colour):
    """The brake and the throttle inside the Cockpit dial's rev ring (`ring` a QRectF, `stroke` the rev ring's
    thickness): an arc up each half from the bottom, a faint track lit as far as the pedal is pressed, the brake red
    at the left, the throttle green at the right; under each, its name along the circle, low in the dial, clear of
    the gear in the middle (asked for by the user on 2026-12-12, as F1's graphics had them)."""
    throttle, brake = pedals
    width = max(2.0, stroke * PEDAL_ARC_STROKE)
    radius = ring.width() / 2 - stroke - stroke * PEDAL_ARC_SPACE - width / 2
    centre = ring.center()
    arc = QRectF(centre.x() - radius, centre.y() - radius, 2 * radius, 2 * radius)
    sweep = 180 - 2 * PEDAL_ARC_GAP
    for pressed, start, way, colour in (
        (brake, 270 - PEDAL_ARC_GAP, -1, colors['behind']),
        (throttle, 270 + PEDAL_ARC_GAP, 1, colors['ahead']),
    ):
        painter.setPen(QPen(QColor(*PILL_TRACK), width, Qt.SolidLine, Qt.FlatCap))
        painter.drawArc(arc, round(start * 16), round(way * sweep * 16))
        if pressed:
            painter.setPen(QPen(colour, width, Qt.SolidLine, Qt.FlatCap))
            painter.drawArc(arc, round(start * 16), round(way * sweep * min(max(pressed, 0.0), 1.0) * 16))
    # The names: along the circle inside the arcs, read from left to right, the letters' tops towards the middle.
    size = max(6, round(stroke * PEDAL_WORD_SIZE))
    baseline = radius - width / 2 - max(1.0, width * 0.35)
    shown = pedal_word_size(
        size, baseline
    )  # one size for both, the longer name's (asked for by the user on 2026-12-12)
    for word, middle in PEDAL_WORDS:
        whole = text_advance(word, shown)
        at = math.radians(middle) - whole / baseline / 2
        for letter in word:
            advance = text_advance(letter, shown)
            angle = at + advance / 2 / baseline
            painter.save()
            painter.translate(
                centre.x() + baseline * math.cos(angle), centre.y() - baseline * math.sin(angle)
            )
            painter.rotate(270 - math.degrees(angle))
            outlined_text(painter, -advance / 2, 0, letter, shown, label_colour, CLEAR)
            painter.restore()
            at += advance / baseline


def draw_ring_speed(painter, box, parts, theme, revs=None, share=None, pedals=None):
    """The Cockpit gearbox card (hud.RingBox `box`, asked for by the user on 2026-12-09 from their ideas): a card
    with round ends in the style's panel; at its left the gear big in white in a ring lit round from its bottom
    left as far as the revs go (`share`, 0 to 1, smooth; without it as far as the rev lights `revs` are lit:
    hud.Sectors' colours, None for an unlit one), in the colour of the last lit light (green, then yellow and red
    near the top of the revs). In the card the rev lights as dots over the speed and the running lap, each under
    a small label (its unit, LAP); along its foot a strip with the fuel, a dot in the Fuel bar's colour. TSU has
    no manual shift, so nothing more happens at the top of the revs (the user). `parts`: hud.speed_parts. `pedals`
    (throttle, brake), each 0 to 1 or None: two arcs inside the ring as F1's graphics had them (asked for by the user
    on 2026-12-12), the brake up its left half, the throttle up its right, each named along its inside (draw_pedal_arcs)."""
    style = current_style()
    colors = _theme_colours(theme)
    white = QColor(theme.text_color)
    label_colour = QColor(*RING_LABEL)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    x, y, width, height = box.card
    painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
    painter.setBrush(QColor(*style.panel) if style.panel else QColor(*RING_FACE))
    painter.drawRoundedRect(QRectF(x, y, width, height), height / 2, height / 2)
    # The rev lights.
    colours = list(revs or ())
    if colours:
        centres, radius = dot_centres(
            box.content_left, box.content_right - box.content_left, height * 0.11, len(colours)
        )
        painter.setPen(Qt.NoPen)
        for centre, colour in zip(centres, colours):
            painter.setBrush(QColor(shaded(colour)) if colour else QColor(*RING_LIGHT_OFF))
            painter.drawEllipse(QPointF(centre, box.lights_middle), radius, radius)
    # The fuel strip.
    fuel = parts.get('fuel')
    if fuel is not None:
        sx, sy, sw, sh = box.strip
        painter.setPen(QPen(QColor(*STRIP_EDGE), 1))
        painter.setBrush(QColor(*STRIP_FACE))
        painter.drawRoundedRect(QRectF(sx, sy, sw, sh), sh / 2, sh / 2)
    # The ring.
    ring = QRectF(box.ring_left, box.ring_top, box.ring, box.ring)
    stroke = max(3.0, box.ring * 0.075)
    inner = ring.adjusted(stroke / 2, stroke / 2, -stroke / 2, -stroke / 2)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(*RING_FACE))
    painter.drawEllipse(ring)
    painter.setBrush(Qt.NoBrush)
    start = 225 * 16  # the bottom left, counter-clockwise from three o'clock
    painter.setPen(QPen(QColor(*PILL_TRACK), stroke, Qt.SolidLine, Qt.RoundCap))
    painter.drawArc(inner, start, -RING_SWEEP * 16)
    lit = [colour for colour in colours if colour]
    if share is None and lit:
        share = len(lit) / len(colours)
    colour = lit[-1] if lit else next((c for c in colours if c), None)  # the first light's, before it lights
    if share and colour:
        share = min(max(share, 0.0), 1.0)
        painter.setPen(QPen(QColor(shaded(colour)), stroke, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(inner, start, -round(share * RING_SWEEP * 16))
    if pedals is not None:
        draw_pedal_arcs(painter, ring, stroke, pedals, colors, label_colour)
    painter.restore()
    numbers = using(style.numbers) if style.numbers else _same_font()
    gear = parts.get('gear')
    if gear is not None:
        with numbers:
            size, lift = box.gear_size, 0.0
            if pedals is not None:  # smaller and a little higher: the pedals' names clear below it
                size, lift = round(size * PEDAL_GEAR_SHARE), ring.height() * PEDAL_GEAR_LIFT
            baseline = ring.center().y() + cap_height(size) / 2 - lift
            _centred_text(painter, gear.text, size, ring.x(), ring.width(), baseline, white, CLEAR)
    speed = parts.get('speed')
    if speed is not None:
        outlined_text(
            painter,
            box.content_left,
            box.label_baseline,
            speed_label(speed),
            box.label_size,
            label_colour,
            CLEAR,
        )
        with numbers:
            _fitted_text(
                painter,
                speed.text,
                box.speed_size,
                box.content_left,
                box.lap_left - box.content_left,
                box.number_baseline,
                white,
            )
    lap = parts.get('lap')
    if lap is not None:
        outlined_text(
            painter, box.lap_left, box.label_baseline, LAP_LABEL, box.label_size, label_colour, CLEAR
        )
        with numbers:
            _fitted_text(
                painter,
                lap.text,
                box.speed_size,
                box.lap_left,
                box.content_right - box.lap_left,
                box.number_baseline,
                _pick(colors, lap.color),
            )
    if fuel is not None:
        sx, sy, sw, sh = box.strip
        size = max(6, round(sh * 0.48))
        baseline = sy + (sh + cap_height(size)) / 2
        dot = sh * 0.18
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(_pick(colors, fuel.color))
        painter.drawEllipse(QPointF(sx + sh * 0.55, sy + sh / 2), dot, dot)
        painter.restore()
        # The fuel to finish at the right end: FINISH and the laps to spare (or short) in its colour.
        right = sx + sw - sh * 0.55
        finish = parts.get('finish')
        if finish is not None:
            label, _space, rest = finish.text.partition(' ')
            number, _space, unit = rest.partition(' ')
            pieces = [
                (label.upper(), label_colour),
                (number, _pick(colors, finish.color)),
                (unit.upper(), label_colour),
            ]
            pieces = [(piece, colour) for piece, colour in pieces if piece]
            gap = size * 0.6
            at = right - sum(text_advance(piece, size) for piece, _colour in pieces) - gap * (len(pieces) - 1)
            right = at - size * 1.2  # the fuel's text keeps clear of it
            for piece, colour in pieces:
                outlined_text(painter, at, baseline, piece, size, colour, CLEAR)
                at += text_advance(piece, size) + gap
        name, _space, value = fuel.text.partition(' ')
        laps = fuel.tail.strip().split('  ')[0] if fuel.tail.strip() else ''
        left = sx + sh * 0.55 + dot + sh * 0.35
        for piece, colour in ((name.upper(), label_colour), (value, white), (laps.upper(), label_colour)):
            if not piece or left + text_advance(piece, size) > right:
                break
            outlined_text(painter, left, baseline, piece, size, colour, CLEAR)
            left += text_advance(piece, size) + size * 0.6


def draw_tiles(painter, box, rows, theme):
    """A Cockpit card of tiles (hud.TilesBox `box`, asked for by the user on 2026-12-09: the other sections in the
    look of those made from their ideas): the style's panel as wide as the tiles; in each tile (`rows`: styles.
    tile_rows) its label small and grey in capitals over its value in the style's wide digits, in its colour; a
    thin line between two tiles."""
    style = current_style()
    colors = _theme_colours(theme)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    card = QPainterPath()
    card.addRoundedRect(QRectF(0.5, 0.5, box.width - 1, box.height - 1), style.radius, style.radius)
    painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
    painter.setBrush(QColor(*style.panel))
    painter.drawPath(card)
    painter.setPen(QPen(QColor(*SECTOR_LINE), 1))
    for left in box.lefts[1:]:
        x = left - (box.size * 0.45)
        painter.drawLine(QPointF(x, box.pad * 0.8), QPointF(x, box.height - box.pad * 0.8))
    painter.restore()
    label_colour = QColor(*RING_LABEL)
    numbers = using(style.numbers) if style.numbers else _same_font()
    for row, left, width in zip(rows, box.lefts, box.widths):
        if row.text:
            _fitted_text(painter, row.text, box.label_size, left, width, box.label_baseline, label_colour)
        if row.right:
            with numbers:
                _fitted_text(
                    painter, row.right, box.size, left, width, box.value_baseline, _pick(colors, row.color)
                )


LAPS_NAME_COLOUR = (169, 179, 193)  # the Cockpit My laps card's names: a quiet grey
SECTOR_EMPTY = (255, 255, 255, 18)  # a sector block still to come
SECTOR_LINE = (255, 255, 255, 30)  # between the laps and the sectors, and between two sectors


def time_pieces(text, size, right):
    """[(x, piece)] to draw a lap time ending at `right`: a finished one (thousandths) whole; a running one (tenths) a
    character at a time, each digit in the middle of a zero's room and the last at its right, so it neither shakes as
    it counts nor stops short of the times under it (the user, 2026-12-23)."""
    if len(text.rpartition('.')[2]) != 1:
        return [(right - text_advance(text, size), text)]
    pieces, end = [], right
    for index in range(len(text) - 1, -1, -1):
        own = text_advance(text[index], size)
        room = text_advance(steady_text(text[index]), size)
        pieces.append((end - own if index == len(text) - 1 else end - (room + own) / 2, text[index]))
        end -= room
    return pieces[::-1]


def draw_laps(painter, box, rows, sectors, theme, width):
    """The Cockpit My laps card (hud.LapsBox `box`, asked for by the user on 2026-12-09 from their ideas) in a box
    `width` wide: the style's panel; the laps two by two (`rows`: styles.times_contents, a name as the text, its
    time at the right in its colour), names grey, times in the style's digits; under them a block per sector
    (`sectors`: hud.Sectors' colours, None for one still to come) with its name (S1, S2 ...) over a bar, the block
    faintly in the sector's colour and the bar fully (purple fastest of all, green own best, dark yellow slower)."""
    style = current_style()
    colors = _theme_colours(theme)
    height = box.height
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    card = QPainterPath()
    card.addRoundedRect(QRectF(0.5, 0.5, width - 1, height - 1), style.radius, style.radius)
    painter.setPen(QPen(QColor(*style.edge), 1) if style.edge else Qt.NoPen)
    painter.setBrush(QColor(*style.panel))
    painter.drawPath(card)
    painter.setPen(Qt.NoPen)
    colours = list(sectors or ()) if box.sectors else []
    if box.sectors:
        top, tall = box.sectors
        painter.fillRect(QRectF(0, top, width, 1), QColor(*SECTOR_LINE))
    if colours:
        painter.setClipPath(card)  # the blocks' outer corners as round as the card's
        each = width / len(colours)
        bar = max(2.0, tall * 0.16)
        for index, colour in enumerate(colours):
            left = index * each
            if colour:
                faint = QColor(shaded(colour))
                faint.setAlpha(60)
                painter.fillRect(QRectF(left, top + 1, each, tall - 1), faint)
                painter.fillRect(
                    QRectF(left + 4, top + tall - bar - 4, each - 8, bar), QColor(shaded(colour))
                )
            else:
                painter.fillRect(QRectF(left + 4, top + tall - bar - 4, each - 8, bar), QColor(*SECTOR_EMPTY))
            if index:
                painter.fillRect(QRectF(left, top + 1, 1, tall - 1), QColor(*SECTOR_LINE))
    painter.restore()
    size = box.size
    numbers = using(style.numbers) if style.numbers else _same_font()
    side = (width - box.half * 2 - box.gap) / 2  # as much at both sides: box.pad, more in a wider box
    for index, row in enumerate(rows[:4]):
        left = side + (index % 2) * (box.half + box.gap)
        baseline = box.baselines[index // 2]
        outlined_text(painter, left, baseline, row.text, size, QColor(*LAPS_NAME_COLOUR), CLEAR)
        with numbers:
            colour = QColor(*LAPS_NAME_COLOUR) if row.right == NO_LAP else _pick(colors, row.right_color)
            for x, piece in time_pieces(row.right, size, left + box.half):
                outlined_text(painter, x, baseline, piece, size, colour, CLEAR)
    if colours:
        each = width / len(colours)
        baseline = top + (tall - max(2.0, tall * 0.16) - 4 + cap_height(size)) / 2
        for index in range(len(colours)):
            _centred_text(
                painter, f'S{index + 1}', size, index * each, each, baseline, QColor(theme.text_color), CLEAR
            )


def _fitted_text(painter, text, size, left, room, baseline, colour):
    """`text` from `left`, smaller where it would run past `room` pixels (a font wider than the box counted on)."""
    wide = text_advance(steady_text(text), size)
    if wide > room > 0:
        size = max(6, int(size * room / wide))
    outlined_text(painter, left, baseline, text, size, colour, CLEAR)


def draw_rev_segments(painter, rect, colours):
    """The Broadcast bar's rev lights (hud.Sectors' `colours`, None for an unlit one) as cells in a row
    across `rect`, each lit one in its colour."""
    count = len(colours)
    if not count or rect.width() <= 0:
        return
    painter.save()
    painter.setPen(Qt.NoPen)
    for (x, w), colour in zip(segment_boxes(rect.x(), rect.width(), count), colours):
        painter.setBrush(QColor(shaded(colour)) if colour else QColor(*SEGMENT_OFF))
        painter.drawRect(QRectF(x, rect.y(), w, rect.height()))
    painter.restore()


def _theme_colours(theme):
    """{name: QColor} of the theme's colours and TurboHUD's own, for _pick."""
    return {
        'text': QColor(theme.text_color),
        'accent': QColor(shaded(theme.accent_color) if current_style().name == TURBO else theme.accent_color),
        'ahead': QColor(shaded(AHEAD_COLOR)),
        'behind': QColor(shaded(BEHIND_COLOR)),
        'lift': QColor(shaded(LIFT_COLOR)),
        'draft': QColor(shaded(DRAFT_COLOR)),
    }


class _same_font:
    """`with` nothing: the font as it is."""

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False


def _draw_moved(painter, line, end, colors, outline):
    """The Standings' places won or lost since the grid (Line.moved), ending at `end`: a green arrow up or a red one down and
    how many; a dash for none; the heading as it is. On the Turbo style's band for the player in its dark ink."""
    _draw_change(painter, line, '-' if line.moved == '0' else line.moved, end, colors, outline)


def _draw_standing(painter, line, end, change, colors, outline):
    """The Standings' place in the session if the event ended now (Line.standing), in a column ending at `end`: the place, and in
    the last `change` pixels the places that wins or loses, as the +/- column has them; the heading as it is."""
    place, _space, moved = line.standing.partition(' ')
    if place[1:].isdigit():
        if moved:
            _draw_change(painter, line, moved, end, colors, outline)
        end -= change
    colour = _pick(colors, line.color)
    outlined_text(
        painter, end - text_advance(place, line.size), line.baseline, place, line.size, colour, outline
    )


def _draw_change(painter, line, text, end, colors, outline):
    """Places won ('+2') or lost ('-1') ending at `end`: an arrow and the number; any other `text` as it is."""
    colour = _pick(colors, line.color)
    if text[1:].isdigit():
        up, text = text[0] == '+', text[1:]
        if line.color != TURBO_INK:
            colour = _pick(colors, 'ahead' if up else 'behind')
        width = text_advance('0' * max(len(text), 2), line.size)
        room = (MOVED_ARROW - MOVED_GAP) * line.size
        left = end - width - MOVED_ARROW * line.size
        middle = line.baseline - cap_height(line.size) / 2
        draw_arrow(painter, left, room, middle, line.size, UP if up else DOWN, outline, colour)
    outlined_text(
        painter, end - text_advance(text, line.size), line.baseline, text, line.size, colour, outline
    )


ROW_SECTOR_HIGH, ROW_SECTOR_GAP = 0.34, 0.14  # a row's sector bar and the gap between two, in font sizes
ROW_SECTOR_EMPTY = (128, 128, 128, 110)


def _draw_row_sectors(painter, line, end, width, colour, outline):
    """The Standings' sectors of a driver while hotlapping (Line.sectors) in the `width` before `end`: a bar each in its colour,
    faint while still to come; the heading as it is."""
    if isinstance(line.sectors, str):
        left = end - (width + text_advance(line.sectors, line.size)) / 2
        outlined_text(painter, left, line.baseline, line.sectors, line.size, colour, outline)
        return
    gap, high = ROW_SECTOR_GAP * line.size, ROW_SECTOR_HIGH * line.size
    across = (width + gap) / len(line.sectors)
    top = line.baseline - cap_height(line.size) / 2 - high / 2
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    if (
        line.color == TURBO_INK
    ):  # on the player's own yellow band: on dark, as a yellow bar would not show there
        edge = gap * 0.8
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(TURBO_INK))
        painter.drawRoundedRect(
            QRectF(end - width - edge, top - edge, width + 2 * edge, high + 2 * edge), edge, edge
        )
    for index, sector in enumerate(line.sectors):
        painter.setPen(QPen(QColor(*FUEL_EDGE), 1) if sector else Qt.NoPen)
        painter.setBrush(QColor(shaded(sector)) if sector else QColor(*ROW_SECTOR_EMPTY))
        box = QRectF(end - width + index * across, top, max(across - gap, 1.0), high)
        painter.drawRoundedRect(box, high / 4, high / 4)
    painter.restore()


def _draw_points(painter, line, end, color, green, outline):
    """The Standings' Points of `line` ending at `end`, in `color`. Just come (Line.points_since; asked for by the
    user on 2026-12-12): the total counting up to its new value and this event's points in `green` fading to
    `color` (core.arrows.points_shown)."""
    total, gain, glow = (
        points_shown(line.points, time.monotonic() - line.points_since)
        if line.points_since
        else (line.points, '', 0)
    )
    if gain:
        shade = QColor(color)
        green = QColor(green)
        shade.setRgbF(
            *(a + (b - a) * glow for a, b in zip(shade.getRgbF()[:3], green.getRgbF()[:3])), shade.alphaF()
        )
        right = end - text_advance(gain, line.size)
        outlined_text(painter, right, line.baseline, gain, line.size, shade, outline)
        end = right
    outlined_text(
        painter, end - text_advance(total, line.size), line.baseline, total, line.size, color, outline
    )


def pick_colour(theme, name):
    """The QColor of a row's colour `name` (_pick) in `theme`."""
    return _pick(_theme_colours(theme), name)


def _pick(colors, name):
    """The QColor for a row's colour: a theme name ('text', 'ahead' ...) or a colour of
    its own, '#rrggbb' (such as a blend from turbohud.core.hud.blend)."""
    if name.startswith('#'):
        return QColor(shaded(name))
    return colors[name]


def _rgba(text):
    """A QColor from '#rrggbb' or '#rrggbbaa' (Qt reads 8 digits as #aarrggbb)."""
    color = QColor(text[:7])
    if len(text) == 9:
        color.setAlpha(int(text[7:], 16))
    return color
