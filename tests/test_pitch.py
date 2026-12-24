"""The pitch of a Soccer match: made from a level's parts (made-up ones here), its cars and ball, and the two sections."""

import importlib.util
import math
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import itertools
from unittest import mock

from turbohud.core import pitch as p
from turbohud.core import race
from turbohud.core.race import PlayerState
from turbohud.core.soccer import SoccerView
from turbohud.core.teamscore import TeamLine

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

    def test_a_thin_wall_by_the_edge_of_the_area_bounds_it(self):
        made = p.make_pitch((box(46, 0, 1, 10, 180),), GOALS[::-1], AREA)
        self.assertLess(max(u for u, _v in made.walls), 47)
        self.assertGreater(max(u for u, _v in made.walls), 44)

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

    def test_a_round_corner_is_a_smooth_line(self):
        """No steps or spikes of the cells it is found by (the user, 2026-12-23): it only ever turns one way, gently."""
        wall = [
            box(20 + 30 * math.sin(math.radians(at)), 60 + 30 * math.cos(math.radians(at)), 6, 10, 2, turn=at)
            for at in range(0, 91, 9)
        ]
        spike = box(-30, 88, 1, 10, 5)  # sticks out of the straight side: filled
        made = p.make_pitch((*wall, spike), GOALS[::-1], AREA)
        walls = made.walls if p._area(list(made.walls)) > 0 else made.walls[::-1]
        turns = []
        for a, b, c in zip(walls, walls[1:] + walls[:1], walls[2:] + walls[:2]):
            before, after = (math.atan2(f[1] - e[1], f[0] - e[0]) for e, f in ((a, b), (b, c)))
            turns.append((math.degrees(after - before) + 180) % 360 - 180)
        self.assertGreater(min(turns), -12)
        self.assertLess(max(turns), 50)
        self.assertFalse(p.inside(made.walls, 47, 87))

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


class GoalTeamsTests(unittest.TestCase):
    def test_the_goals_are_those_of_the_teams_playing(self):
        for numbers, teams, whose in (
            ((1, 2), (1, 2), (1, 2)),
            ((1, 2), (3, 7), (3, 7)),  # Yellow and Emerald, the list only counting them
            ((3, 7), (3, 7), (3, 7)),  # or naming them
            ((7, 3), (3, 7), (7, 3)),
            ((2, 1), (3, 7), (7, 3)),
            ((0, 1), (3, 7), (3, 7)),
            ((1, 2), (2, 3), (2, 3)),
            ((1, 2), (1, 7), (1, 7)),
            ((1, 2), (), (1, 2)),  # nobody there yet
            ((1, 2), (7,), (1, 2)),
        ):
            with self.subTest(numbers=numbers, teams=teams):
                self.assertEqual(p.goals_of(numbers, teams), whose)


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

    def test_cars_and_ball_move_evenly_at_any_pace_of_the_recording(self):
        """TSU's places come every 0.08 s of the race; the HUD draws 60 times a second. At full pace beside a recording played
        slower they shot ahead and jumped back (the user, 2026-12-23)."""
        for pace in (0.1, 0.25, 1.0, 2.0):
            with self.subTest(pace=pace):
                motion, places = p.PitchMotion(), []
                for frame in range(240):
                    now = frame / 60
                    step = int(now * pace / 0.08) * 0.08
                    car = self.player('Me', (0, 60 - 20 * step), 2, local=True, velocity=(0, -20))
                    ball = (-40 + 20 * step, 5, 0, 20, 0)
                    view = motion.view(self.PITCH, (car,), (ball,), None, now, round(step * p.SECOND))
                    places.append((view.cars[0].place[1], -view.balls[0].place[0]))
                even = 20 * pace / 60
                late = places[round(len(places) * 0.4) :]
                for one, after in itertools.pairwise(late):
                    for moved in (after[0] - one[0], after[1] - one[1]):
                        self.assertGreater(moved, -0.051)  # never back, but for the rounding
                        self.assertLess(moved, even * 2 + 0.11)

    def test_a_bounce_is_no_jump_and_a_pause_stands_still(self):
        motion, places = p.PitchMotion(), []
        for frame in range(200):
            now = frame / 60
            clock = min(int(now / 0.08), 25) * 800  # paused from 2 s on
            at = clock / p.SECOND
            x, speed = (30 * at, 30) if at < 1.04 else (30 * (2.08 - at), -30)
            view = motion.view(self.PITCH, (), ((x, 5, 0, speed, 0),), None, now, clock)
            places.append(view.balls[0].place[0])
        self.assertLess(max(abs(b - a) for a, b in itertools.pairwise(places)), 1.6)
        self.assertEqual(len(set(places[140:])), 1)

    def test_a_car_put_elsewhere_or_a_replay_moved_is_there_at_once(self):
        motion = p.PitchMotion()
        for clock, x in ((10_000, 0), (10_800, 1), (11_600, 45), (90_000, -40), (5_000, 30)):
            view = motion.view(self.PITCH, (self.player('A', (x, 0), 1),), (), None, clock / p.SECOND, clock)
        self.assertEqual(view.cars[0].place[0], -30)

    def test_a_car_known_by_its_places_only_points_where_it_drives(self):
        """As online, where a client gets no speeds; and keeps pointing there once it stands."""
        motion = p.PitchMotion()
        for now, x in ((1.0, 0), (1.1, 2), (1.5, 2)):
            view = motion.view(
                self.PITCH, (self.player('A', (x, 0), 1),), (), None, now, round(now * p.SECOND)
            )
        self.assertEqual([round(value) for value in view.cars[0].way], [-1, 0])

    def test_the_balls_height_is_over_the_floor(self):
        for y, height in ((5 + p.BALL_RADIUS, 0), (16.5, 10), (0, 0)):
            view = p.PitchMotion().view(self.PITCH, (), ((0, y, 0, 0, 0),))
            self.assertEqual(view.balls[0].height, height)

    def test_nothing_without_a_pitch(self):
        self.assertIsNone(p.PitchMotion().view(None, (), ()))

    def test_the_marked_car_can_be_another_than_the_cameras(self):
        players = (self.player('Tina', (0, 10), 1, local=True), self.player('Max', (0, -10), 2))
        motion = p.PitchMotion()
        motion.marked = 'Max'
        view = motion.view(self.PITCH, players, (), watching=True)
        self.assertEqual((view.team, [car.team for car in view.cars if car.mine]), (2, [2]))

    def test_while_watching_the_map_keeps_one_side(self):
        # The user, 2026-12-24: it turned round each time the camera went to a driver of the other team.
        players = (self.player('Tina', (0, 10), 1), self.player('Max', (0, -10), 2))
        views = [
            p.PitchMotion().view(self.PITCH, players, (), name, watching=True) for name in ('Tina', 'Max')
        ]
        self.assertEqual([view.turned for view in views], [False, False])
        self.assertEqual(
            [view.target.team for view in views], [2, 1]
        )  # the close-up still shows where they shoot

    def test_the_score_and_the_teams_have_the_maps_sides(self):
        # A viewer of the user's video, 2026-12-24: Yellow left on the score, right on the map.
        def goals(first, second):
            return ((first, *GOALS[0][1:]), (second, *GOALS[1][1:]))

        soccer = SoccerView((TeamLine(3, 1), TeamLine(7, 2)))
        for first, second, own, replay, order in (
            (3, 7, 3, False, (3, 7)),
            (3, 7, 7, False, (7, 3)),  # your own goal is at the bottom or left, so your team is left too
            (7, 3, 3, False, (3, 7)),
            (3, 7, 7, True, (3, 7)),  # watching: whichever team's driver the camera is on
            (7, 3, 3, True, (7, 3)),
            (7, 3, 7, True, (7, 3)),
            (3, 7, 0, False, (3, 7)),
            (1, 2, 7, False, (3, 7)),  # goals of other teams: as TSU has them
        ):
            with self.subTest(first=first, own=own, replay=replay):
                players = (self.player('Me', (0, 0), own, local=True), self.player('Max', (0, 9), 10 - own))
                pitch = p.make_pitch((), goals(first, second), AREA)
                state = mock.Mock(
                    soccer=soccer,
                    pitch=pitch,
                    players=players,
                    replay=replay,
                    spectating=False,
                    team_score=None,
                )
                shown = race.soccer_shown(state)
                self.assertEqual(tuple(line.team for line in shown.teams), order)
                if own:
                    sides = race.teams_shown(state)['teams'].sides
                    self.assertEqual(
                        tuple((side.team, side.score) for side in sides),
                        tuple((line.team, line.score) for line in shown.teams),
                    )
                if {first, second} == {3, 7}:
                    view = p.PitchMotion().view(pitch, players, (), watching=replay)
                    foot = next(
                        goal.team for goal in pitch.goals if pitch.upside_down(goal.team) == view.turned
                    )
                    self.assertEqual(foot, order[0])
        self.assertEqual(p.as_on_map(soccer.teams, None, 7), soccer.teams)

    def test_the_box_is_turned_round_its_middle(self):
        lying = p.turned_box((100, 100, 180, 300), True)
        self.assertEqual(lying, (40, 160, 300, 180))
        self.assertEqual(p.turned_box(lying, True), lying)
        self.assertEqual(p.turned_box(lying, False), (100, 100, 180, 300))
        self.assertEqual(p.turned_box((100, 100, 200, 200), True), (50, 100, 300, 200))
        self.assertEqual(p.look_value('x'), 'grass')


class SeeThroughTests(unittest.TestCase):
    """A pitch section over the play (the user, 2026-12-24, with TSU's Soccer camera): see-through while something is under it."""

    # A camera 100 over the ground looking straight down, x to the right and z up the picture; at 45 degrees it sees 100 up and down.
    VIEW = (1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, -100, 1)
    PROJECTION = (0.5, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, -1, 0, 0, -0.2, 0)
    AREA = (1000, 0, 2000, 1000)  # TSU's picture: 5 pixels to a unit, the middle at (2000, 500)

    def under(self, *places, box=(2600, 300, 200, 300)):
        return p.is_under(box, self.AREA, self.VIEW, self.PROJECTION, places)

    def test_a_car_or_the_ball_under_the_box(self):
        self.assertTrue(self.under((0, 0, 0), (140, 0, 0)))  # at (2700, 500)
        self.assertTrue(self.under((119.5, 0, 0)))  # its middle just beside it, half the car under it
        self.assertFalse(self.under((117, 0, 0)))  # beside it (the user, 2026-12-24: it faded for these)
        self.assertFalse(self.under((0, 0, -100.5), box=(1900, 700, 200, 300)))  # outside the picture
        self.assertFalse(self.under((140, 0, 60)))  # above it: up the pitch
        self.assertFalse(self.under())
        self.assertFalse(self.under((140, 200, 0)))  # behind the camera

    def test_it_goes_quickly_and_comes_back_gently_once_they_have_left(self):
        fade = p.SeeThrough()
        self.assertEqual(fade.update(False, 0.0), 1.0)
        halfway = fade.update(True, p.UNDER_GO / 2)
        self.assertTrue(p.UNDER_LEVEL < halfway < 1.0)
        self.assertEqual(fade.update(True, 1.0), p.UNDER_LEVEL)
        self.assertEqual(
            fade.update(False, 1.0 + p.UNDER_HOLD / 2), p.UNDER_LEVEL
        )  # it may come back at once
        self.assertLess(fade.update(False, 1.0 + p.UNDER_HOLD + 0.1), 1.0)
        self.assertEqual(fade.update(False, 1.0 + p.UNDER_HOLD + 1.0), 1.0)

    def test_a_section_with_text_stays_readable(self):
        fade = p.SeeThrough(p.UNDER_LEVEL_TEXT)
        fade.update(True, 0.0)
        self.assertEqual(fade.update(True, 1.0), p.UNDER_LEVEL_TEXT)
        self.assertGreater(p.UNDER_LEVEL_TEXT, p.UNDER_LEVEL)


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

    def test_only_the_grass_gets_clearer_with_its_strength(self):
        from dataclasses import replace

        from turbohud.hud.painter import grounds
        from turbohud.hud.pitch import draw_pitch

        view, seen = replace(p.PITCH_SAMPLE, cars=(), balls=()), {}
        for strength in (None, 25, 0):
            with grounds(strength):
                image = self.drawn(draw_pitch, (182, 298), view, 'grass')
            grass, line = image.pixelColor(20 + 45, 20 + 125), image.pixelColor(20 + 45, 20 + 149)
            seen[strength] = (grass.alpha(), line.alpha() > 200, line.lightness() > 180)
        self.assertEqual(seen[None], (255, True, True))
        self.assertTrue(100 < seen[25][0] < 160 and seen[25][1:] == (True, True), seen)
        self.assertEqual(seen[0], (0, True, True))

    def test_cars_and_goals_are_in_their_teams_colours(self):
        """Any two of TSU's ten teams (asked for by the user on 2026-12-24)."""
        from dataclasses import replace

        from turbohud.core.class_registry import TEAMS
        from turbohud.hud.pitch import draw_pitch

        goals = tuple(replace(goal, team=team) for goal, team in zip(p.PITCH_SAMPLE.pitch.goals, (3, 7)))
        pitch = replace(p.PITCH_SAMPLE.pitch, goals=goals)
        cars = (p.Dot((-30, 40), (0.0, 1.0), 7), p.Dot((30, -40), (0.0, 1.0), 3, True))
        for team, foot, head in ((3, 3, 7), (7, 7, 3)):
            image = self.drawn(draw_pitch, (182, 298), p.PitchView(pitch, cars, (), team), 'grass')
            with self.subTest(team=team):
                self.assertTrue(self.near(image, 91, 276, TEAMS[foot - 1][2]))
                self.assertTrue(self.near(image, 91, 22, TEAMS[head - 1][2]))
                x, y = (47, 91) if team == 3 else (135, 207)
                self.assertTrue(self.near(image, x, y, TEAMS[6][2]))
                self.assertTrue(self.near(image, 182 - x, 298 - y, TEAMS[2][2]))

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
