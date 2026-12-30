"""The Rockets sections: when the next booster or rocket can go (turbohud.core.rockets) and their drawing."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core.hud import ROCKETS_PLACES, ROCKETS_SIZES
from turbohud.core.rockets import (
    BOOST,
    FRONT,
    LOOKS,
    REAR,
    SECTIONS,
    UNLIMITED,
    Facts,
    Load,
    Rockets,
    RocketsNews,
    RocketsView,
)


class LoadingTests(unittest.TestCase):
    def test_from_loading_to_ready(self):
        rockets = Rockets(Load(UNLIMITED), None, 500_000, 40_000)
        found = [rockets.at(clock) for clock in (460_000, 480_000, 499_990, 500_000, 700_000)]
        self.assertEqual([view.word for view in found], ['4.0', '2.0', '0.1', 'READY', 'READY'])
        self.assertEqual([view.share for view in found[:2] + found[3:]], [0.0, 0.5, 1.0, 1.0])

    def test_after_a_goal_the_wait_is_longer_than_a_load(self):
        view = Rockets(Load(UNLIMITED), None, 610_000, 40_000).at(500_000)
        self.assertEqual((view.word, view.share), ('11.0', 0.0))

    def test_none_left(self):
        view = Rockets(Load(0, 3), None, 0, 40_000).at(500_000)
        self.assertEqual((view.word, view.share, view.ready), ('EMPTY', 0.0, False))
        self.assertTrue(replace(view, shots=Load(2, 5)).ready)  # rockets to shoot are left

    def test_it_changes_no_more_often_than_seen(self):
        rockets = Rockets(Load(3, 5), None, 500_000, 40_000)
        views = {rockets.at(clock) for clock in range(490_000, 500_000, 10)}
        self.assertEqual(len(views), 20)  # in a second

    def test_the_rack_has_a_place_for_each_the_event_gives(self):
        self.assertEqual(
            [Load(2, 5).slots, Load(3).slots, Load(0).slots, Load(UNLIMITED, UNLIMITED).slots], [5, 3, 1, 1]
        )
        self.assertEqual(Load(3, UNLIMITED).slots, 3)

    def test_the_four_have_a_size_and_places_clear_of_each_other(self):
        from turbohud.core.hud import RACE_SECTIONS, drawing_place

        self.assertEqual(set(SECTIONS), set(ROCKETS_SIZES))
        self.assertEqual(set(SECTIONS), set(ROCKETS_PLACES))
        for screen in ((0, 0, 1280, 720), (0, 0, 2560, 1440)):
            places = [drawing_place(s, s.bar, screen) for s in RACE_SECTIONS if s.name in SECTIONS]
            for index, (x, y, w, h) in enumerate(places):
                self.assertTrue(0 <= x and x + w <= screen[2] and 0 <= y and y + h <= screen[3])
                for a, b, c, d in places[index + 1 :]:
                    self.assertFalse(x < a + c and a < x + w and y < b + d and b < y + h)


class KindTests(unittest.TestCase):
    """The user, 2026-12-30: "make it also clear what is being used in an event"."""

    def test_each_kind_has_its_word(self):
        for facts, words in (
            (Facts(50, types=(FRONT, BOOST)), ['BOOST', 'DAMAGE']),
            (Facts(0, jump=True, types=(FRONT, BOOST)), ['BOOST + JUMP', 'PUSH']),
            (Facts(0, jump=True, pushes=False, types=(REAR, BOOST)), ['JUMP', 'PUSH REAR']),
            (Facts(), ['BOOST', 'MISSILE']),  # what they do is not read
        ):
            view = RocketsView(Load(3, 5), Load(4, 5), facts=facts)
            self.assertEqual([kind.word for kind in view.kinds], words)

    def test_one_kind_is_the_next(self):
        for selected, word in ((0, 'DAMAGE'), (1, 'DAMAGE REAR'), (2, 'BOOST'), (7, 'BOOST')):
            view = RocketsView(
                Load(3), Load(4), facts=Facts(50, types=(FRONT, REAR, BOOST), selected=selected)
            )
            self.assertEqual([k.word for k in view.kinds if k.selected], [word])
            self.assertEqual(view.main.word, word)

    def test_front_and_rear_missiles_are_one_supply(self):
        for selected, words in (
            (0, ['BOOST', 'DAMAGE']),
            (1, ['BOOST', 'DAMAGE REAR']),
            (2, ['BOOST', 'DAMAGE']),
        ):
            view = RocketsView(
                Load(3), Load(4), facts=Facts(50, types=(FRONT, REAR, BOOST), selected=selected)
            )
            self.assertEqual([kind.word for kind in view.supplies], words)

    def test_the_line_as_an_event_begins(self):
        def text(boosters, shots, facts):
            return Rockets(boosters, shots, 0, 1, facts).text

        self.assertEqual(
            text(None, Load(15, 15), Facts(50, types=(FRONT,))), 'Missiles: damage 50%, no limit'
        )
        self.assertEqual(
            text(Load(4, 5), Load(3, 3), Facts(0, True, False, (FRONT, REAR, BOOST))),
            'Boosters: jump, 5 each  ·  Front and rear missiles: push only, 3 each',
        )
        self.assertEqual(text(None, Load(3, 3), Facts()), 'Missiles: 3 each')

    def test_it_is_said_once_an_event(self):
        news, rockets = RocketsNews(), Rockets(Load(5, 5), None, 0, 1)
        self.assertEqual(news.due(rockets, 0.0, clear=False), '')  # waits
        self.assertEqual(news.due(rockets, 1.0), 'Boosters: boost, 5 each')
        self.assertEqual(news.due(rockets, 2.0), '')
        news.due(None, 3.0)  # a moment without: the same event
        self.assertEqual(news.due(rockets, 4.0), '')
        news.due(None, 5.0)
        news.due(None, 9.0)
        self.assertEqual(news.due(rockets, 9.1), 'Boosters: boost, 5 each')


ALL = (FRONT, REAR, BOOST)
VIEWS = {
    'ready': RocketsView(Load(UNLIMITED), None),
    'loading': RocketsView(Load(UNLIMITED), None, 1.8),
    'after a goal': RocketsView(Load(UNLIMITED), None, 11.0),
    'some left': RocketsView(Load(2, 5), None, 2.6),
    'both': RocketsView(Load(3, 5), Load(5, 5), 0.9),
    'most': RocketsView(Load(13, 14), Load(14, 14)),
    'to shoot': RocketsView(None, Load(4, 6)),
    'none left': RocketsView(Load(0, 5), None),
    'both selected': RocketsView(
        Load(3, 5), Load(5, 5), facts=Facts(50, True, types=(FRONT, BOOST), selected=1)
    ),
    'three': RocketsView(Load(14, 14), Load(13, 14), 0.5, facts=Facts(0, True, types=ALL, selected=1)),
    'three, 11 s': RocketsView(
        Load(14, 14), Load(13, 14), 11.0, facts=Facts(50, True, types=ALL, selected=2)
    ),
}


DRAWN = [('rocketpanel', look) for look in LOOKS] + [(name, 'lines') for name in SECTIONS[1:]]


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # Qt's offscreen platform has no fonts there
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def picture(self, name, view, scale=2, room=0, look='lines'):
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud.rockets import draw_rockets

        width, height = (side * scale for side in ROCKETS_SIZES[name])
        image = QImage(width + 2 * room, height + 2 * room, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        painter.translate(room, room)
        draw_rockets(painter, width, height, view, name, look)
        painter.end()
        return image

    def test_nothing_is_drawn_outside_the_box(self):
        room = 12
        for name, look in DRAWN:
            for state, view in VIEWS.items():
                with self.subTest(name=name, look=look, state=state):
                    image = self.picture(name, view, room=room, look=look)
                    width, height = image.width(), image.height()
                    outside = [
                        (x, y)
                        for x in range(width)
                        for y in range(height)
                        if not (room <= x < width - room and room <= y < height - room)
                        and image.pixelColor(x, y).alpha() > 8
                    ]
                    self.assertEqual(outside, [])

    def test_texts_lie_clear_of_each_other(self):
        """Each text's place is noted as it is drawn, in every state."""
        from unittest import mock

        from turbohud.hud import rockets
        from turbohud.hud.painter import cap_height, text_advance

        for name, look in DRAWN:
            for state, view in VIEWS.items():
                boxes = []

                def note(_painter, x, y, text, size, *_colours, boxes=boxes):
                    boxes.append((x, y - cap_height(size), x + text_advance(text, size), y, text))

                with (
                    self.subTest(name=name, look=look, state=state),
                    mock.patch.object(rockets, 'outlined_text', note),
                ):
                    self.picture(name, view, look=look)
                    width = ROCKETS_SIZES[name][0] * 2
                    for index, (left, top, right, foot, text) in enumerate(boxes):
                        self.assertTrue(left >= 0 and right <= width, text)
                        for a, b, c, d, other in boxes[index + 1 :]:
                            self.assertFalse(left < c and a < right and top < d and b < foot, (text, other))

    def test_ready_is_green_and_loading_yellow(self):
        for name, at in (('rocketpanel', (40, 90)), ('rocketbar', (70, 48)), ('rocketdial', (112, 16))):
            with self.subTest(name=name):
                self.assertEqual(self.picture(name, VIEWS['ready']).pixelColor(*at).name(), '#5ee07a')
                self.assertEqual(self.picture(name, VIEWS['loading']).pixelColor(*at).name(), '#ffe14d')

    def test_every_kind_and_look_is_drawn_its_own_way(self):
        signs = [
            RocketsView(None, Load(3, 5), facts=Facts(damage, types=(way,)))
            for damage in (None, 0, 50)
            for way in (FRONT, REAR)
        ] + [
            RocketsView(Load(3, 5), None, facts=Facts(jump=j, pushes=p)) for j, p in ((0, 1), (1, 0), (1, 1))
        ]
        for name in ('rocketdial', 'rocketrack', 'rocketbar'):  # without a word for the kind
            pictures = [self.picture(name, view) for view in signs]
            for index, one in enumerate(pictures):
                self.assertFalse(any(one == other for other in pictures[index + 1 :]), (name, index))
        looks = [self.picture('rocketpanel', VIEWS['both'], look=look) for look in LOOKS]
        self.assertFalse(looks[0] == looks[1] or looks[1] == looks[2] or looks[0] == looks[2])


if __name__ == '__main__':
    unittest.main()
