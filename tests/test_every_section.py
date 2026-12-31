"""What every section must do, those added later too (asked for by the user on 2026-12-23, after King of the hill came
without some of it): change as it is resized, and be said (changed) once moved or resized."""

import importlib.util
import itertools
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import hud, race, styles
from turbohud.core.eventcolumns import COLUMNS, EVENT, EVENT_FIRST, HEALTH_KINDS, EventCounts
from turbohud.core.eventpoints import EventScore
from turbohud.core.hud import OFF_AT_FIRST, RACE_SECTIONS
from turbohud.core.session import SessionDriver, SessionStandings
from turbohud.core.settings import SectionPlace, current_preset

STYLES = tuple(styles.STYLE_NAMES)

# On at first, from when no layout could be older than them. A section added now goes in hud.OFF_AT_FIRST: a layout saved
# before it cannot say where it was, so only its being on tells a change (reported by the user on 2026-12-23).
# The Arena standings and the Arena watched driver are the exception: an older layout gets a copy of its own (settings.with_arena_standings).
ON_AT_FIRST = {
    'arenatimes',
    'arenawatched',
    *(
        'lap',
        'current',
        'delta',
        'times',
        'fuel',
        'fuelfinish',
        'tires',
        'health',
        'draft',
        'speed',
        'localtime',
    ),
    *('players', 'laptimes', 'yellowflag', 'shortcut', 'leader', 'fastest', 'battle', 'watched', 'blueflag'),
    *('deltabar', 'radar', 'trackmap', 'compass'),
}
KEPT = {
    'laptimes': {'columns': ('flag', 'lap')},
    'arenatimes': {'columns': ('flag', 'lap')},
    'carstatus': {'parts': ('fuel',)},
}  # as the app keeps them
FIXED_SHAPE = {'teamscore'}  # a strip: a box only taller leaves room under it


class Native:
    name = 'test'

    def raise_window(self, _widget):
        return 'shown'


class ChangedTests(unittest.TestCase):
    def test_a_section_moved_or_resized_is_a_changed_layout(self):
        screens = [(0, 0, 1920, 1080)]
        saved = {s.name: SectionPlace(200, 200, 300, 200, **KEPT.get(s.name, {})) for s in RACE_SECTIONS}
        self.assertEqual(current_preset(saved, {1: saved}, screens, 1), (1, False))
        for section in RACE_SECTIONS:
            for change in ({'x': 240}, {'y': 240}, {'width': 340}, {'height': 240}, {'tint_strength': 0}):
                with self.subTest(section=section.name, change=change):
                    now = {**saved, section.name: replace(saved[section.name], **change)}
                    self.assertEqual(current_preset(now, {1: saved}, screens, 1), (1, True))

    def test_a_section_newer_than_the_layout_turned_on_is_a_change(self):
        self.assertEqual({s.name for s in RACE_SECTIONS} - OFF_AT_FIRST - ON_AT_FIRST, set())
        screens = [(0, 0, 1920, 1080)]
        off = {
            s.name: SectionPlace(200, 200, 300, 200, s.name not in OFF_AT_FIRST, **KEPT.get(s.name, {}))
            for s in RACE_SECTIONS
        }
        for name in OFF_AT_FIRST:
            with self.subTest(section=name):
                older = {other: place for other, place in off.items() if other != name}
                self.assertEqual(current_preset(off, {1: older}, screens, 1), (1, False))
                now = {**off, name: replace(off[name], visible=True)}
                self.assertEqual(current_preset(now, {1: older}, screens, 1), (1, True))

    def test_a_size_turbohud_gave_itself_is_no_change_but_the_players_is(self):
        screens = [(0, 0, 1920, 1080)]
        saved = {s.name: SectionPlace(200, 200, 300, 200, **KEPT.get(s.name, {})) for s in RACE_SECTIONS}
        for section in RACE_SECTIONS:
            with self.subTest(section=section.name):
                own = {section.name: {(320, 260)}}

                def found(last=1, section=section, own=own, **change):
                    now = {**saved, section.name: replace(saved[section.name], **change)}
                    return current_preset(now, {1: saved}, screens, last, own_sizes=own)

                self.assertEqual(found(width=320, height=260), (1, False))
                self.assertEqual(found(width=360, height=260), (1, True))
                self.assertEqual(found(width=320, height=260, x=260), (1, True))
                self.assertEqual(found(width=320, height=260, visible=False), (1, True))
                self.assertIsNone(found(last=None, width=320, height=260))  # only the layout it was fitted in

    def test_every_action_keeps_what_it_changed_but_the_box(self):
        from turbohud.app import with_options

        kept = {'lap': SectionPlace(1, 2, 3, 4)}
        now = {'lap': SectionPlace(9, 9, 9, 9, visible=False, font=17), 'hill': SectionPlace(5, 5, 5, 5)}
        self.assertEqual(
            with_options(kept, now),
            {'lap': SectionPlace(1, 2, 3, 4, visible=False, font=17), 'hill': now['hill']},
        )
        self.assertEqual(with_options(kept, kept), kept)

    def test_the_styles_colours_changed_are_a_change(self):
        screens = [(0, 0, 1920, 1080)]
        kept = {'lap': SectionPlace(200, 200, 300, 200)}
        for saved, now, changed in (({}, {}, False), ({}, {'turbo': ('#ff0000', '')}, True)):
            found = current_preset(kept, {1: kept}, screens, 1, colours={1: saved}, style_colours=now)
            self.assertEqual(found, (1, changed))
        self.assertEqual(  # a layout from before they were kept: any
            current_preset(kept, {1: kept}, screens, 1, style_colours={'turbo': ('#ff0000', '')}), (1, False)
        )


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class ResizedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def test_every_option_of_a_card_does_something(self):
        """The user, 2026-12-24: the Soccer score's Turbo colours and Border did nothing. Measured: a drawing has Style, Border
        and Turbo colours where they change its picture, in move mode or locked, and only there."""
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.preview import preview_sections
        from turbohud.core.settings import Theme
        from turbohud.hud.painter import load_font_files
        from turbohud.overlay.window import SectionWindow

        # A style's font is all it changes in some: without the files every font here is the same one.
        load_font_files(sorted((Path(__file__).resolve().parents[1] / 'assets' / 'fonts').glob('*.ttf')))
        sample = preview_sections()

        def picture(window, **options):
            for name, value in options.items():
                setattr(window, name, value)
            image = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
            image.fill(0)
            painter = QPainter(image)
            window.draw(painter)
            painter.end()
            return bytes(image.constBits())

        for section in (section for section in RACE_SECTIONS if section.drawing):
            window = SectionWindow(Native(), Theme(), section)
            self.addCleanup(window.deleteLater)
            window.resize(*(section.bar or (420, 260)))
            window.wanted = window.backdrop = True
            looks, border, colours = set(), False, False
            for locked in (True, False):
                window.locked = locked
                window.show_content(
                    sample.get(section.name) or [],
                    sample.get('pedals'),
                    1.0 if section.name == 'blueflag' else None,
                    sample.get('radar'),
                    sample.get('trackmap'),
                    sample.get('levels', {}).get(section.name),
                    sample.get('deltaview'),
                )
                for style in STYLES:
                    plain = picture(window, hud_style=style, own_border=True, own_colours=None)
                    looks.add((locked, plain))
                    border |= picture(window, own_border=False) != plain
                    if style == styles.TURBO:
                        colours = colours or picture(window, own_border=True, own_colours='neon') != plain
            with self.subTest(section=section.name):
                self.assertTrue(any(looks_of.strip(b'\0') for _locked, looks_of in looks))
                self.assertEqual(
                    hud.has_style(section), len(looks) > 2
                )  # one picture locked and one not: no style
                self.assertEqual(hud.has_border(section), border)
                self.assertEqual(hud.has_turbo_colours(section), colours)

    def drawn(self, section, width, height):
        """Its sample in move mode without the frame round the box, always on a picture of the same size."""
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.settings import Theme
        from turbohud.overlay.window import SectionWindow

        window = SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.deleteLater)
        window.resize(width, height)
        window.set_locked(False)
        window._paint_drawing_border = lambda _painter: None
        picture = QImage(700, 500, QImage.Format_ARGB32_Premultiplied)
        picture.fill(0)
        painter = QPainter(picture)
        window.draw(painter)
        painter.end()
        return bytes(picture.constBits())

    def test_every_drawing_answers_a_taller_a_wider_and_a_larger_box(self):
        for section in (s for s in RACE_SECTIONS if s.bar):
            width, height = section.bar
            usual = self.drawn(section, width, height)
            for wider, taller in ((0, 80), (80, 0), (80, 80)):
                if section.name in FIXED_SHAPE and not wider:
                    continue
                with self.subTest(section=section.name, wider=wider, taller=taller):
                    self.assertNotEqual(self.drawn(section, width + wider, height + taller), usual)


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class NoTextOverAnotherTests(unittest.TestCase):
    """No text of a section lies over another, in any style, nor is a name cut that its box is made for (asked for by the user
    on 2026-12-23, after the clan tags lay over the names in a Soccer match). Each text is noted as it is drawn."""

    # Meant so: cars close to each other on the lap line, and the pedals' letters round the Cockpit dial.
    MEANT = ('lapline', 'speed')

    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # Qt's offscreen platform has no fonts there: every letter a filled block
            fonts = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            os.environ.setdefault('QT_QPA_FONTDIR', fonts)
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def faults(self, section, style, font, content=None, wider=0):
        """The faults in `section` drawn in `style` with `content`, or else move mode's sample; its box `wider`
        by hand by that many pixels."""
        from unittest import mock

        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QImage, QPainter

        from turbohud.core.settings import Theme
        from turbohud.hud import arena, graphs, painter, turbo
        from turbohud.overlay import window as overlay

        window = overlay.SectionWindow(Native(), Theme(), section)
        self.addCleanup(window.deleteLater)
        window.hud_style, window.font = style, font
        if content is not None:
            window.show_content(content)
        else:
            window.set_locked(False)
        if section.bar:
            window.resize(*map(round, section.bar[:2]))
        else:
            with painter.using(window.family), painter.styled(window.style):
                scale = hud.font_scale(font)
                width = hud.base_size(window.laid, scale, painter.text_width)[0]
                window.extra_width = wider
                window.resize(width + wider, hud.tight_height(window.laid, scale, painter.text_ink))
        drawn, cut = [], []
        outlined, fitted = painter.outlined_text, painter.fitted_name

        def note(on, x, y, text, size, colour, outline):
            if text.strip() and colour.alpha():
                box = painter.text_path(text, size).boundingRect().translated(x, y)
                drawn.append((text.strip(), on.combinedTransform().mapRect(box)))
            outlined(on, x, y, text, size, colour, outline)

        flag, position = painter.draw_flag, painter.draw_position

        def note_flag(on, x, baseline, code, size, outline):
            box = QRectF(x, baseline - 0.7 * size, size, 0.7 * size)
            drawn.append(('its flag', on.combinedTransform().mapRect(box)))
            flag(on, x, baseline, code, size, outline)

        def note_position(on, left, room, baseline, size, number, *rest, **more):
            before = len(drawn)
            position(on, left, room, baseline, size, number, *rest, **more)
            del drawn[before:]  # its own number
            box = QRectF(left, baseline - 0.7 * size, room, 0.7 * size)
            drawn.append((f'place {number}', on.combinedTransform().mapRect(box)))

        def fit(text, *rest):
            shown = fitted(text, *rest)
            if shown != text:
                cut.append(text)
            return shown

        picture = QImage(window.width(), window.height(), QImage.Format_ARGB32_Premultiplied)
        picture.fill(0)
        with mock.patch.object(painter, 'fitted_name', fit):
            patches = [
                mock.patch.object(module, name, noted)
                for module in (painter, graphs, arena, turbo, overlay)
                for name, noted in (
                    ('outlined_text', note),
                    ('draw_flag', note_flag),
                    ('draw_position', note_position),
                )
                if hasattr(module, name)
            ]
            for patch in patches:
                patch.start()
            try:
                on = QPainter(picture)
                window.draw(on, faded=False, blended=False)
                on.end()
            finally:
                for patch in patches:
                    patch.stop()
        over = []
        for index, (text, box) in enumerate(drawn):
            for other, beside in drawn[index + 1 :]:
                both = box.intersected(beside)
                if both.width() > 1.5 and both.height() > 1.5:
                    over.append((text, other))
        return over, cut

    def test_every_section_in_every_style(self):
        for style, section, font in itertools.product(STYLES, RACE_SECTIONS, (11, 20)):
            if section.name not in self.MEANT:
                with self.subTest(style=style, section=section.name, font=font):
                    self.assertEqual(self.faults(section, style, font), ([], []))

    def standings(self, names, codes):
        """(the Standings' section, its rows) in a match of two teams with clan tags, as the app makes them."""
        players = [
            race.PlayerState(
                name, 56, 0, ((0,),), tag='PROAM', car='Car A', team=1 + index % 2, local=not index
            )
            for index, name in enumerate(names)
        ]
        columns = ('flag', 'tyre', 'fuel', 'gap', 'current', 'points')  # no Class code, as the user's
        room = race.StandingsRoom()
        room.seen(race.standings_facts(players, None))
        section = next(s for s in RACE_SECTIONS if s.name == 'arenatimes')
        made = race.standings_section(section, columns, True, True, room.used(columns), codes)
        rows = race.lap_times_rows(players, clan_tags=True, columns=columns)
        return made, rows

    def test_the_standings_of_two_teams(self):
        for style, codes, font, wider in itertools.product(STYLES, (True, False), (11, 20), (0, 90)):
            names = (
                ('WWW', 'MOM', 'ILI', 'WMW') if codes else ('Playername12345678', 'Quick Fox', 'Max', 'Tina')
            )
            section, rows = self.standings(names, codes)
            with self.subTest(style=style, codes=codes, font=font, wider=wider):
                self.assertEqual(self.faults(section, style, font, rows, wider), ([], []))

    def event_standings(self, kind, narrow, teams=0):
        """(the Arena standings' section, its rows) in an event of `kind` with its event columns, as the app makes them."""
        health = 1.0 if kind in HEALTH_KINDS else None
        long, timed = 5_990_000, kind in ('sumo', 'collector')  # 9:59, and whose second column is a time
        counts = (
            EventCounts(kind, long if kind == 'hill' else 12, long if timed else 10, health, lit=True),
            EventCounts(kind, 3, 1, 0.5 if health else None),
            EventCounts(kind, 0, 0, 0.0 if health else None, out=True),
        )
        players = [
            race.PlayerState(
                name,
                56,
                0,
                ((0,),),
                tag='PROAM',
                team=1 + index % 2 if teams else 0,
                local=index == 1,
                event_score=EventScore(index + 1, counts=counts[index]),
            )
            for index, name in enumerate(('Playername12345678', 'Quick Fox', 'Max'))
        ]
        columns = ('flag', 'class', EVENT_FIRST if narrow else EVENT)
        room = race.StandingsRoom()
        room.seen(race.standings_facts(players, None))
        section = next(s for s in RACE_SECTIONS if s.name == 'arenatimes')
        made = race.standings_section(section, columns, True, True, room.used(columns), False, False)
        return made, race.lap_times_rows(players, clan_tags=True, columns=columns, leader_row=False)

    def test_the_event_columns_of_every_kind_of_event(self):
        for style, kind, narrow in itertools.product(STYLES, COLUMNS, (False, True)):
            section, rows = self.event_standings(kind, narrow, teams=kind in ('soccer', 'ctf'))
            with self.subTest(style=style, kind=kind, narrow=narrow):
                self.assertEqual(self.faults(section, style, 20, rows), ([], []))

    def test_the_event_columns_with_letters_in_whole_pixels(self):
        """As Linux's fonts step from letter to letter: a name was cut in Sumo there (2026-12-31)."""
        from unittest import mock

        from turbohud.hud import painter

        def advance(text, size, family):
            metrics = painter._metrics(size, family)
            return float(sum(round(metrics.horizontalAdvance(letter)) for letter in text))

        self.addCleanup(painter._steady_advance.cache_clear)
        painter._steady_advance.cache_clear()
        with mock.patch.object(painter, '_advance', advance):
            for kind, narrow in itertools.product(COLUMNS, (False, True)):
                section, rows = self.event_standings(kind, narrow, teams=kind in ('soccer', 'ctf'))
                with self.subTest(kind=kind, narrow=narrow):
                    self.assertEqual(self.faults(section, 'cockpit', 20, rows), ([], []))

    def session_standings(self, name):
        """(the Standings `name`'s section, its rows) in a session, with the Points and the Session column."""
        players = [
            race.PlayerState(
                who, 56, 0, ((0,),), tag='PROAM', local=index == 1, profile=index + 1, finished=True
            )
            for index, who in enumerate(('Playername12345678', 'Quick Fox', *(f'Car {n}' for n in range(12))))
        ]
        drivers = tuple(SessionDriver(n, 100 + n, 15 - n) for n in range(1, 15))
        session = SessionStandings(5, 2, drivers, (50, 40) + (0,) * 18, 1)
        columns = ('flag', 'points', 'session_place', 'gap', 'best')
        room = race.StandingsRoom()
        room.seen(race.standings_facts(players, None, session=session))
        section = next(s for s in RACE_SECTIONS if s.name == name)
        made = race.standings_section(section, columns, True, True, room.used(columns), False, False)
        return made, race.lap_times_rows(
            players, players, clan_tags=True, columns=columns, leader_row=False, session=session
        )

    def test_the_place_in_the_session(self):
        for style, name, font in itertools.product(STYLES, ('laptimes', 'arenatimes'), (11, 20)):
            section, rows = self.session_standings(name)
            with self.subTest(style=style, section=name, font=font):
                self.assertEqual(self.faults(section, style, font, rows), ([], []))

    def test_a_name_too_wide_is_cut_in_a_classs_first_row_too(self):
        section, rows = self.standings(('W' * 18,) * 4, codes=False)
        for style in STYLES:
            with self.subTest(style=style):
                over, cut = self.faults(section, style, 20, rows)
                self.assertEqual((over, len(cut)), ([], 4))

    def test_a_class_lines_label_is_clear_of_the_row_below_and_above(self):
        # The user's own row, lit, covered the foot of BLU (2026-12-23).
        from turbohud.hud.painter import RULE_LABEL

        label = 0.36 * RULE_LABEL  # half of it, in font sizes
        self.assertGreater(hud.RULE_GAP / 2, label + 0.03)


if __name__ == '__main__':
    unittest.main()
