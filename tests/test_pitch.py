"""The pitch of a Soccer match: made from a level's parts (made-up ones here), its cars and ball, and the two sections."""

import importlib.util
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from turbohud.core import pitch as p
from turbohud.core.race import PlayerState

GOALS = ((1, (-10, 5, 80), (10, 5, 80)), (2, (-10, 5, -80), (10, 5, -80)))  # the first team's at +z
AREA = (((-50, -90), (50, -90), (50, 90), (-50, 90)),)


def box(x, z, wide, tall, long, turn=0.0, y=5.0):
    """A solid standing on the floor at height 5."""
    return p.Part('box', (x, y + tall / 2, z, 0.0, turn, 0.0, wide, tall, long))


def size(polygon):
    us, vs = [u for u, _v in polygon], [v for _u, v in polygon]
    return max(us) - min(us), max(vs) - min(vs)


class MakePitchTests(unittest.TestCase):
    def test_without_goals_there_is_none_and_without_parts_the_area_with_the_usual_lines(self):
        self.assertIsNone(p.make_pitch((), ()))
        made = p.make_pitch((), GOALS, AREA)
        self.assertEqual(size(made.walls), (100, 180))
        self.assertGreater(len(made.lines), 30)  # the halfway line, the circle and two boxes
        self.assertEqual(p.make_pitch((), GOALS).goals[0].team, 1)  # without an area too

    def test_up_is_from_the_first_goal_to_the_second_however_the_level_lies(self):
        made = p.make_pitch((), GOALS, AREA)
        self.assertEqual([round(goal.ends[0][1]) for goal in made.goals], [-80, 80])
        sideways = [(team, (a[2], a[1], a[0]), (b[2], b[1], b[0])) for team, a, b in GOALS]
        made = p.make_pitch((), sideways, (tuple((z, x) for x, z in AREA[0]),))
        self.assertEqual([round(goal.ends[0][1]) for goal in made.goals], [-80, 80])
        self.assertEqual(tuple(round(side) for side in size(made.walls)), (100, 180))
        u, v = made.place(80, 0)
        self.assertEqual((round(u), round(v)), (0, -80))

    def test_right_stays_right(self):
        """Seen from above with z up, x is to the right: a map mirrored would send a driver the wrong way."""
        made = p.make_pitch((), GOALS[::-1], AREA)  # up is +z
        self.assertEqual(tuple(round(value) for value in made.place(30, 20)), (30, 20))
        made = p.make_pitch((), GOALS, AREA)  # up is -z: turned half round, not mirrored
        self.assertEqual(tuple(round(value) for value in made.place(30, 20)), (-30, -20))

    def test_walls_bound_it_and_what_is_overhead_or_flat_does_not(self):
        corner = box(40, 80, 60, 10, 2, turn=45)  # across the corner at +x, +z
        made = p.make_pitch((corner,), GOALS[::-1], AREA)
        self.assertFalse(p.inside(made.walls, 48, 88))
        self.assertTrue(p.inside(made.walls, -48, 88))
        self.assertTrue(p.inside(made.walls, 0, 0))
        roof = box(40, 80, 60, 2, 2, turn=45, y=20)
        floor = box(0, 0, 100, 10, 180, y=-5)
        made = p.make_pitch((roof, floor), GOALS[::-1], AREA)
        self.assertEqual(size(made.walls), (100, 180))
        self.assertEqual(made.blocks, ())

    def test_a_small_gap_in_a_wall_is_closed(self):
        halves = (box(-30, 60, 58, 10, 2), box(30, 60, 58, 10, 2))  # 2 wide between them, the goals inside
        near = tuple((team, (a[0], 5, a[2] / 2), (b[0], 5, b[2] / 2)) for team, a, b in GOALS[::-1])
        made = p.make_pitch(halves, near, AREA)
        self.assertTrue(p.inside(made.walls, 0, 50))
        self.assertFalse(p.inside(made.walls, 0, 75))

    def test_its_own_lines_and_blocks_are_drawn(self):
        line = p.Part('mark', (0, 5.05, 0, 0, 90, 0, 1, 1, 10), 210)
        thin = box(0, 30, 60, 0.1, 0.5)
        block = box(20, 20, 6, 4, 6)
        square = ((-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1))
        mesh = p.Part('mesh', (-20, 5.1, 0, 0, 0, 0, 1, 1, 1), 1101, square, (0, 1, 2, 0, 2, 3))
        made = p.make_pitch((line, thin, block, mesh), GOALS[::-1], AREA)
        self.assertEqual(len(made.lines), 4)  # not the usual ones
        self.assertEqual(tuple(round(side, 1) for side in size(made.lines[0])), (70, 0.5))
        self.assertEqual([tuple(round(side) for side in size(shape)) for shape in made.blocks], [(6, 6)])

    def test_a_middle_walled_in_leaves_the_whole_area(self):
        round_the_middle = [
            box(x, z, *wide)
            for x, z, wide in (
                (0, 8, (18, 5, 2)),
                (0, -8, (18, 5, 2)),
                (8, 0, (2, 5, 18)),
                (-8, 0, (2, 5, 18)),
            )
        ]
        made = p.make_pitch(round_the_middle, GOALS, AREA)
        self.assertEqual(size(made.walls), (100, 180))


class PitchMotionTests(unittest.TestCase):
    PITCH = p.make_pitch((), GOALS, AREA)

    def player(self, name, position, team, **more):
        return PlayerState(name, 0, 0, (), position=position, team=team, **more)

    def test_your_own_goal_is_at_the_bottom_and_the_other_the_target(self):
        for team, turned in ((1, False), (2, True)):
            with self.subTest(team=team):
                me = self.player('Me', (0, 0), team, local=True, forward=(0, 1))
                view = p.PitchMotion().view(self.PITCH, (me,), ())
                self.assertEqual((view.team, view.turned, view.target.team), (team, turned, 3 - team))
        watched = self.player('Sunny Rider', (0, 0), 2)
        self.assertTrue(p.PitchMotion().view(self.PITCH, (watched,), (), 'Sunny Rider').me.mine)
        view = p.PitchMotion().view(self.PITCH, (watched,), ())
        self.assertEqual((view.me, view.target, view.turned), (None, None, False))

    def test_cars_and_ball_are_carried_on_but_not_while_paused_nor_for_long(self):
        motion = p.PitchMotion()
        car = self.player('Me', (0, 0), 2, local=True, velocity=(0, -20), forward=(0, -1))
        ball = (10, 5 + p.BALL_RADIUS, 0, 40, 0)

        def at(now, running=True):
            view = motion.view(self.PITCH, (car,), (ball,), None, now, running)
            return view.cars[0].place[1], view.balls[0].place[0]

        self.assertEqual(at(1.0), (0, -10))
        self.assertEqual(at(1.05), (1, -12))
        self.assertEqual(at(1.05, running=False), (0, -10))
        self.assertEqual(at(9.0), (20 * p.MOST_CARRY, -10 - 40 * p.MOST_CARRY))

    def test_a_car_known_by_its_places_only_points_where_it_drives(self):
        """As online, where a client gets no speeds; and keeps pointing there once it stands."""
        motion = p.PitchMotion()
        for now, x in ((1.0, 0), (1.1, 2), (1.5, 2)):
            view = motion.view(self.PITCH, (self.player('A', (x, 0), 1),), (), None, now)
        self.assertEqual([round(value) for value in view.cars[0].way], [-1, 0])

    def test_the_balls_height_is_over_the_floor(self):
        for y, height in ((5 + p.BALL_RADIUS, 0), (16.5, 10), (0, 0)):
            view = p.PitchMotion().view(self.PITCH, (), ((0, y, 0, 0, 0),))
            self.assertEqual(view.balls[0].height, height)

    def test_nothing_without_a_pitch(self):
        self.assertIsNone(p.PitchMotion().view(None, (), ()))

    def test_the_box_lies_for_the_lying_look(self):
        lying = p.turned_box((100, 100, 180, 300), 'dark')
        self.assertEqual(lying, (40, 160, 300, 180))
        self.assertEqual(p.turned_box(lying, 'dark'), lying)
        self.assertEqual(p.turned_box(lying, 'lines'), (100, 100, 180, 300))
        self.assertEqual(p.look_value('x'), 'grass')


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 is not installed')
class DrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':
            fonts = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            os.environ.setdefault('QT_QPA_FONTDIR', fonts)
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def drawn(self, draw, size, *args):
        from PySide6.QtGui import QImage, QPainter

        image = QImage(size[0] + 40, size[1] + 40, QImage.Format_ARGB32_Premultiplied)
        image.fill(0)
        painter = QPainter(image)
        painter.translate(20, 20)
        draw(painter, *size, *args)
        painter.end()
        return image

    def outside(self, image):
        return [
            (x, y)
            for x in range(image.width())
            for y in range(image.height())
            if not (19 <= x <= image.width() - 20 and 19 <= y <= image.height() - 20)
            and image.pixelColor(x, y).alpha()
        ]

    def near(self, image, x, y, colour):
        """Whether `colour` is within 6 pixels of (x, y) in the box."""
        from PySide6.QtGui import QColor

        want = QColor(colour)
        return any(
            abs(got.red() - want.red()) + abs(got.green() - want.green()) + abs(got.blue() - want.blue()) < 90
            for dx in range(-6, 7)
            for dy in range(-6, 7)
            for got in [image.pixelColor(20 + round(x) + dx, 20 + round(y) + dy)]
        )

    def test_every_look_stays_in_its_box_with_your_goal_at_the_bottom_or_left(self):
        from dataclasses import replace

        from turbohud.hud.pitch import draw_pitch

        blue, red = '#007FFF', '#FF3716'
        empty = replace(p.PITCH_SAMPLE, cars=(), balls=())
        for look in p.LOOKS:
            for team, mine, theirs in ((1, blue, red), (2, red, blue)):
                with self.subTest(look=look, team=team):
                    view = replace(empty, team=team)
                    image = self.drawn(draw_pitch, (182, 298), view, look)
                    self.assertEqual(self.outside(image), [])
                    self.assertTrue(self.near(image, 91, 276, mine))
                    self.assertTrue(self.near(image, 91, 22, theirs))
                    image = self.drawn(draw_pitch, (298, 182), view, look)
                    self.assertTrue(self.near(image, 22, 91, mine))
                    self.assertTrue(self.near(image, 276, 91, theirs))

    def test_the_close_up_marks_a_ball_and_goal_off_it_and_needs_a_car(self):
        from dataclasses import replace

        from turbohud.hud.pitch import draw_close

        me = p.Dot((0, -40), (0.0, 1.0), 1, True)
        view = replace(p.PITCH_SAMPLE, cars=(me,), balls=(p.Ball((0, -90)),))
        for way, goal_y, ball_y in (((0.0, 1.0), 11, 201), ((0.0, -1.0), 201, 11)):
            with self.subTest(way=way):
                image = self.drawn(draw_close, (212, 212), replace(view, cars=(replace(me, way=way),)))
                self.assertEqual(self.outside(image), [])
                self.assertTrue(self.near(image, 106, goal_y, '#FF3716'))
                self.assertTrue(self.near(image, 106, ball_y, '#ffffff'))
        image = self.drawn(draw_close, (212, 212), replace(view, cars=()))
        self.assertEqual(max(bytes(image.constBits())), 0)

    def test_the_close_up_keeps_its_pitch_as_an_image(self):
        """Drawn anew at every frame, a stadium of a thousand lines took up to 70 ms."""
        from turbohud.hud import pitch as drawing

        drawing._ground_image.cache_clear()
        for _ in range(3):
            self.drawn(drawing.draw_close, (212, 212), p.PITCH_SAMPLE)
        self.assertEqual(drawing._ground_image.cache_info().misses, 1)


if __name__ == '__main__':
    unittest.main()
