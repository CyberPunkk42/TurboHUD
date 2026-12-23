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
from turbohud.core.hud import RACE_SECTIONS
from turbohud.core.settings import SectionPlace, current_preset

STYLES = tuple(styles.STYLE_NAMES)
FIXED_SHAPE = {'teamscore'}  # a strip: a box only taller leaves room under it


class Native:
    name = 'test'

    def raise_window(self, _widget):
        return 'shown'


class ChangedTests(unittest.TestCase):
    def test_a_section_moved_or_resized_is_a_changed_layout(self):
        screens = [(0, 0, 1920, 1080)]
        kept = {
            'laptimes': {'columns': ('flag', 'lap')},
            'arenatimes': {'columns': ('flag', 'lap')},
            'carstatus': {'parts': ('fuel',)},
        }  # as the app keeps them
        saved = {s.name: SectionPlace(200, 200, 300, 200, **kept.get(s.name, {})) for s in RACE_SECTIONS}
        self.assertEqual(current_preset(saved, {1: saved}, screens, 1), (1, False))
        for section in RACE_SECTIONS:
            for change in ({'x': 240}, {'y': 240}, {'width': 340}, {'height': 240}, {'tint_strength': 0}):
                with self.subTest(section=section.name, change=change):
                    now = {**saved, section.name: replace(saved[section.name], **change)}
                    self.assertEqual(current_preset(now, {1: saved}, screens, 1), (1, True))


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class ResizedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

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
        from turbohud.hud import graphs, painter, turbo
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
                for module in (painter, graphs, turbo, overlay)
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
