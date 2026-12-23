"""The Rockets sections: when the next booster or rocket can go (turbohud.core.rockets) and their drawing."""

import importlib.util
import os
import sys
import unittest
from dataclasses import replace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from turbohud.core.hud import ROCKETS_PLACES, ROCKETS_SIZES
from turbohud.core.rockets import SECTIONS, UNLIMITED, Load, Rockets, RocketsView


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


VIEWS = {
    'ready': RocketsView(Load(UNLIMITED), None),
    'loading': RocketsView(Load(UNLIMITED), None, 1.8),
    'after a goal': RocketsView(Load(UNLIMITED), None, 11.0),
    'some left': RocketsView(Load(2, 5), None, 2.6),
    'both': RocketsView(Load(3, 5), Load(5, 5), 0.9),
    'most': RocketsView(Load(13, 14), Load(14, 14)),
    'to shoot': RocketsView(None, Load(4, 6)),
    'none left': RocketsView(Load(0, 5), None),
}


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

    def picture(self, name, view, scale=2, room=0):
        from PySide6.QtGui import QImage, QPainter

        from turbohud.hud.rockets import draw_rockets

        width, height = (side * scale for side in ROCKETS_SIZES[name])
        image = QImage(width + 2 * room, height + 2 * room, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        painter.translate(room, room)
        draw_rockets(painter, width, height, view, name)
        painter.end()
        return image

    def test_nothing_is_drawn_outside_the_box(self):
        room = 12
        for name in SECTIONS:
            for state, view in VIEWS.items():
                with self.subTest(name=name, state=state):
                    image = self.picture(name, view, room=room)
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

        for name in SECTIONS:
            for state, view in VIEWS.items():
                boxes = []

                def note(_painter, x, y, text, size, *_colours, boxes=boxes):
                    boxes.append((x, y - cap_height(size), x + text_advance(text, size), y, text))

                with self.subTest(name=name, state=state), mock.patch.object(rockets, 'outlined_text', note):
                    self.picture(name, view)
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


if __name__ == '__main__':
    unittest.main()
