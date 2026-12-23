"""Move mode's preview race at Laguna Seca (turbohud.core.preview)."""

import dataclasses
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import preview, race
from turbohud.core.hud import CLOCK_SECTIONS, RACE_SECTIONS
from turbohud.core.trackmap import path_length

DRAWN = {'blueflag': 'blue', 'deltabar': 'deltaview', 'radar': 'radar', 'trackmap': 'trackmap'}


def text(row):
    return ''.join(str(part or '') for part in (row.text, row.tail, row.middle, row.right))


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.sections = preview.preview_sections()

    def test_the_leader_row_follows_its_option(self):
        from turbohud.core.hud import LEADER_LABEL

        self.assertIn(LEADER_LABEL, [row.text for row in self.sections['laptimes']])
        without = preview.preview_sections(leader_row=False)['laptimes']
        self.assertNotIn(LEADER_LABEL, [row.text for row in without])

    def test_every_section_has_something_to_show(self):
        for section in RACE_SECTIONS:
            if section in CLOCK_SECTIONS:
                continue
            with self.subTest(section=section.name):
                key = DRAWN.get(section.name, section.name)
                self.assertTrue(self.sections.get(key), key)

    def test_lap_ten_of_fifteen_in_sixth_place(self):
        # 15 laps or 21 minutes, as the real race; the leader has just begun lap 11.
        title = self.sections['lap'][0]
        self.assertRegex(title.text, r'^Lap 10/15  -  7:\d\d left$')
        self.assertEqual(title.tail.strip(' ·'), 'Leader 11')
        rows = self.sections['laptimes']
        self.assertEqual(
            len(rows), 2 + len(preview.RESULTS)
        )  # a heading, the gap to the leader and 20 drivers
        self.assertIn('6. You', rows[2 + preview.LOCAL].text)

    def test_the_real_races_best_laps(self):
        rows = self.sections['laptimes'][2:]
        for index in range(3):
            best = race.format_time(round(preview.RESULTS[index][1] * race.UNITS_PER_SECOND))
            self.assertEqual(rows[index].middle, best)

    def test_only_made_up_names(self):
        names = set(preview.NAMES)
        for row in self.sections['laptimes'][2:] + self.sections['players']:
            shown = row.text.split('. ', 1)[1].removesuffix('…')  # cut short beside a pit time
            self.assertTrue(any(name.startswith(shown) for name in names), shown)
        self.assertEqual(len(names), len(preview.RESULTS))

    def test_every_kind_of_entry_the_standings_make_room_for(self):
        # So the columns' room is seen filled (asked for by the user on 2026-11-15).
        rows = {row.text.split('. ', 1)[1]: row for row in self.sections['laptimes'][2:]}
        pitted = rows[preview.NAMES[preview.PITTED]]
        self.assertEqual((pitted.lead, pitted.right), ('PIT 24.6', '(8.20s)'))  # the Gap's place: 2026-12-04
        self.assertEqual(rows[preview.NAMES[preview.IN_PIT]].lead, 'PIT')
        self.assertEqual(rows[preview.NAMES[preview.CUT]].right, 'CUT 2.4s')
        self.assertEqual(rows[preview.NAMES[preview.RETIRED]].right, race.DNF_TEXT)

    def test_a_car_close_by_shows_its_pit_times(self):
        tails = [row.tail for row in self.sections['players']]
        self.assertIn('  PIT 24.6s (8.20s)', tails)

    def test_with_classes_a_two_class_race(self):
        from turbohud.core.settings import Settings

        classed = preview.preview_sections(classes=True, class_tags=tuple(Settings().class_tags))
        rows = classed['laptimes'][1:]
        self.assertEqual([row.rule for row in rows if row.rule], ['GT3', 'GT4'])
        self.assertEqual(rows[-1].overall, 'P20')
        self.assertIn('GT3 P6', [row.tag for row in classed['players']])
        # Without GT3 and GT4 among the class tags: one class, as before.
        self.assertFalse(any(row.overall for row in preview.preview_sections(classes=True)['laptimes']))

    def test_cars_close_by(self):
        self.assertTrue(self.sections['radar'].blips)
        roles = {dot.role for dot in self.sections['trackmap'].dots}
        self.assertLessEqual({'me', 'leader', 'ahead', 'behind'}, roles)

    def test_without_best_the_fastest_laps_holder_is_purple(self):
        # The fastest lap's holder (its Best lap purple; the 19th, slowed in the pits): its name purple
        # without the Best column, as while watching (asked for by the user on 2026-11-20).
        with_best = self.sections['laptimes'][2:]
        fastest = [i for i, row in enumerate(with_best) if row.middle_color == race.SESSION_BEST_COLOR]
        self.assertEqual(len(fastest), 1)
        self.assertNotEqual(with_best[fastest[0]].color, race.SESSION_BEST_COLOR)  # Best shows it
        columns = tuple(c for c in race.LAP_COLUMNS if c != 'best')
        rows = preview.preview_sections(columns=columns)['laptimes'][2:]
        self.assertEqual([i for i, row in enumerate(rows) if row.color == race.SESSION_BEST_COLOR], fastest)
        self.assertEqual(rows[preview.LOCAL].color, 'accent')  # you, as ever

    def test_the_players_options(self):
        without = preview.preview_sections(gear=False, clan_tags=False, columns=('flag', 'best'))
        self.assertEqual(len(without['speed']), 1)  # no gear row
        self.assertEqual(len(self.sections['speed']), 2)
        self.assertNotIn('APX', ''.join(text(row) for row in without['laptimes']))
        self.assertIn('APX', ''.join(row.tag or '' for row in self.sections['laptimes']))
        self.assertIn('mph', text(preview.preview_sections(speed_unit='mph')['speed'][-1]))

    def test_nearby_cars_short_list(self):
        # Since 2026-11-15: the leader, the car ahead, you and the car behind.
        self.assertEqual(len(preview.preview_sections(nearby_short=True)['players']), 4)
        self.assertEqual(len(self.sections['players']), 8)

    def test_the_track_is_laguna_seca_as_learnt(self):
        points, start = preview.track()
        self.assertGreater(len(points), 500)
        self.assertAlmostEqual(path_length(points), 3551, delta=5)  # metres
        self.assertLess(
            abs(points[0][0] - start[0][0]) + abs(points[0][1] - start[0][1]), 10
        )  # from the start line


if __name__ == '__main__':
    unittest.main()


class StandingsSectionTests(unittest.TestCase):
    """The standings' box follows the columns shown (asked for by the user on 2026-11-15)."""

    def setUp(self):
        from turbohud.core.hud import RACE_SECTIONS

        self.base = next(s for s in RACE_SECTIONS if s.name == 'laptimes')

    def width(self, section):
        from turbohud.core.hud import content_size

        return content_size(section.samples[0], 1.0, lambda text, size: len(text) * size * 0.6)[0]

    def test_every_column_left_out_makes_it_narrower(self):
        everything = race.standings_section(self.base)
        self.assertEqual(self.width(everything), self.width(self.base))
        fewer = race.standings_section(self.base, ('flag', 'best', 'current'))
        fewest = race.standings_section(self.base, ('flag', 'current'))
        self.assertLess(self.width(fewer), self.width(everything))
        self.assertLess(self.width(fewest), self.width(fewer))

    def test_the_sample_shows_the_fastest_lap(self):
        from turbohud.core.hud import SAMPLE_FASTEST_COLOR

        self.assertEqual(SAMPLE_FASTEST_COLOR, race.SESSION_BEST_COLOR)
        self.assertEqual(race.standings_section(self.base).samples[0][1].text, 'Leader')
        first, *others = race.standings_section(self.base).samples[0][2:]
        self.assertEqual(
            (first.middle, first.middle_color, first.color), ('0:00.000', race.SESSION_BEST_COLOR, 'text')
        )
        self.assertTrue(all(row.middle_color == 'text' for row in others))

    def test_without_best_the_samples_fastest_name_is_purple(self):
        first, *others = race.standings_section(self.base, ('flag', 'current')).samples[0][2:]
        self.assertEqual(first.color, race.SESSION_BEST_COLOR)
        self.assertNotEqual(first.middle_color, race.SESSION_BEST_COLOR)  # the last lap's place now
        self.assertTrue(all(row.color == 'text' for row in others))

    def test_tags_and_the_overall_place_go_with_their_options(self):
        rows = race.standings_section(self.base, classes=False).samples[0]
        self.assertTrue(all(not row.overall for row in rows))
        self.assertTrue(any(row.tag for row in rows))  # the clan tags still show
        rows = race.standings_section(self.base, clan_tags=False, classes=False).samples[0]
        self.assertTrue(all(not row.tag for row in rows))
        rows = race.standings_section(self.base, clan_tags=False, classes=True).samples[0]
        self.assertTrue(any(row.tag for row in rows))  # in a race with classes, the class goes there

    def test_room_for_a_pit_stop_wherever_it_shows(self):
        # Asked for by the user on 2026-12-04: so a pit stop moves no column.
        rows = race.standings_section(self.base).samples[0]
        self.assertIn('PIT 00.0', [row.lead for row in rows])  # in the Gap
        for columns in (('current',), ('best',)):
            rows = race.standings_section(self.base, columns).samples[0]
            self.assertIn(race.COMPACT_PIT_SAMPLE, [row.middle for row in rows])  # one lap column: both
        rows = race.standings_section(self.base, ('gap', 'current')).samples[0]
        self.assertNotIn(race.COMPACT_PIT_SAMPLE, [row.middle for row in rows])  # the Gap has it

    def test_columns_the_event_does_not_use_get_no_room(self):
        # Reported by the user on 2026-12-04: without clan tags the box was wider than its last column.
        from turbohud.core.hud import MARGIN, hud_lines, snug_width, unused_dropped

        def measure(text, size):
            return len(text) * size * 0.6

        for columns in (('gap',), ('flag', 'lap', 'tyre', 'gap', 'best', 'current', 'class', 'overall')):
            with self.subTest(columns=columns):
                every = race.standings_section(self.base, columns)
                fitted = race.standings_section(self.base, columns, used=frozenset())
                self.assertTrue(all(not row.tag and not row.overall for row in fitted.samples[0]))
                self.assertLess(self.width(fitted), self.width(every))
                # Drawn as a race without tags is (draw_hud): the text ends at the box's right edge.
                reserve = hud_lines(every.samples[0], 1.0)
                live = [dataclasses.replace(line, tag='', overall='') for line in reserve]
                drawn = snug_width(live, unused_dropped(live, reserve), 10_000, MARGIN, measure)
                self.assertAlmostEqual(drawn, self.width(fitted), delta=1)  # the box in whole pixels
        tagged = race.standings_section(self.base, used=frozenset({'tag'})).samples[0]
        self.assertTrue(any(row.tag for row in tagged))
        self.assertTrue(all(not row.overall for row in tagged))


class StandingsRoomTests(unittest.TestCase):
    """The Standings' room for a clan tag and the overall place: only what the drivers need, the same
    for every view, and within an event only ever wider, so the box never goes back and forth
    (reported by the user on 2026-12-04)."""

    BASE = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
    FULL = race.LAP_COLUMNS
    NARROW = ('flag', 'gap', 'best', 'current')

    @staticmethod
    def driver(name, tag='', car='Car A', team=0):
        return race.PlayerState(name, 0, 0, ((0,),), tag=tag, car=car, team=team)

    def test_it_grows_once_and_stays_within_an_event(self):
        room = race.StandingsRoom()
        self.assertFalse(room.seen(frozenset()))  # no tags: no room for them
        self.assertEqual(room.used(self.FULL), frozenset())
        self.assertTrue(room.seen(frozenset({'tagged'})))  # a tagged driver joins: wider once
        self.assertFalse(room.seen(frozenset({'tagged'})))  # another one: nothing changes
        self.assertFalse(room.seen(frozenset()))  # they leave: it stays as wide
        self.assertEqual(room.used(self.FULL), {'tag'})

    def test_every_view_knows_at_once_so_a_switch_is_one_step(self):
        room = race.StandingsRoom()
        room.seen(frozenset({'tagged'}))  # joined while the full view showed
        self.assertEqual(room.used(self.FULL), {'tag'})
        self.assertEqual(room.used(self.NARROW), {'tag'})  # the narrow view has its room already
        self.assertEqual(room.used(self.NARROW, clan_tags=False), frozenset())

    def test_a_view_without_the_class_columns_gives_them_no_room(self):
        # Reported in move mode: the full view's classes made the narrow view, which shows none, as wide.
        room = race.StandingsRoom()
        room.seen(frozenset({'classes', 'classed'}))
        self.assertEqual(room.used(self.FULL), {'tag', 'overall'})
        self.assertEqual(room.used(self.NARROW), frozenset())

    def test_the_preview_races_facts_do_not_stay_for_the_race(self):
        # Reported by the user on 2026-12-08: move mode on the grid showed the preview race, whose classes left
        # room for the overall place in an AI race without classes, the box wider than its panel.
        room = race.StandingsRoom()
        room.seen(frozenset({'tagged'}))  # the race's drivers
        self.assertTrue(room.seen(frozenset({'tagged', 'classes', 'classed'}), made_up=True))  # move mode
        self.assertEqual(room.used(self.FULL), {'tag', 'overall'})  # the preview fits its box
        self.assertFalse(room.seen(frozenset({'tagged', 'classes', 'classed'}), made_up=True))  # each frame
        self.assertTrue(room.seen(frozenset({'tagged'})))  # the race again: its own room, narrower
        self.assertEqual(room.used(self.FULL), {'tag'})
        self.assertFalse(room.seen(frozenset()))  # and from now on, within the event, only wider

    def test_a_new_event_waits_for_its_drivers_then_fits_once(self):
        room = race.StandingsRoom()
        room.seen(frozenset({'tagged', 'classes'}))
        room.reset()
        self.assertFalse(room.seen(None))  # nothing read yet: the box keeps its width
        self.assertEqual(room.used(self.FULL), {'tag', 'overall'})
        self.assertTrue(room.seen(frozenset()))  # its drivers have no tags: narrower, once
        self.assertEqual(room.used(self.FULL), frozenset())
        self.assertTrue(room.seen(frozenset({'tagged'})))  # and from now on only wider again

    def test_a_new_event_like_the_last_changes_nothing(self):
        room = race.StandingsRoom()
        room.seen(frozenset({'tagged'}))
        room.reset()
        self.assertFalse(room.seen(frozenset({'tagged'})))

    def test_the_facts_of_the_drivers(self):
        plain = [self.driver('A'), self.driver('B')]
        self.assertEqual(race.standings_facts(plain, None), frozenset())
        tagged = [self.driver('A', 'ABC'), self.driver('B')]
        self.assertEqual(race.standings_facts(tagged, None), {'tagged'})
        self.assertEqual(race.standings_facts([self.driver('A', '  ')], None), frozenset())
        classes = ('GT3', 'GT4')
        multi = [self.driver('A', 'GT3', 'Car A'), self.driver('B', 'GT4', 'Car B')]
        self.assertEqual(race.standings_facts(multi, None, classes), {'classes', 'classed'})

    def test_the_room_is_exactly_what_the_rows_fill(self):
        """Whatever the drivers, columns and options: room for a column only where a row has it."""
        classes = ('GT3', 'GT4')
        fields = {
            'no tags': [self.driver('A'), self.driver('B')],
            'a tag': [self.driver('A', 'ABC'), self.driver('B')],
            'classes': [self.driver('A', 'GT3', 'Car A'), self.driver('B', 'GT4', 'Car B')],
            'classes and a team tag': [
                self.driver('A', 'GT3', 'Car A'),
                self.driver('B', 'GT4', 'Car B'),
                self.driver('C', 'FTR', 'Car C'),
            ],
            # The user, 2026-12-23: in a Soccer match the clan tags had no room and lay over the names.
            'two teams': [self.driver('A', 'FTR', team=1), self.driver('B', team=2)],
            'two teams without tags': [self.driver('A', team=1), self.driver('B', team=2)],
        }
        column_sets = (self.FULL, self.NARROW, ('gap', 'class'), ('overall',), ())
        for (label, players), columns, clan_tags, by_class in itertools.product(
            fields.items(), column_sets, (True, False), (True, False)
        ):
            with self.subTest(field=label, columns=columns, clan_tags=clan_tags, classes=by_class):
                tags = classes if by_class else ()
                rows = race.lap_times_rows(players, class_tags=tags, clan_tags=clan_tags, columns=columns)
                filled = {name for name in ('tag', 'overall') if any(getattr(row, name) for row in rows)}
                room = race.StandingsRoom()
                room.seen(race.standings_facts(players, None, tags))
                self.assertEqual(room.used(columns, clan_tags, by_class), filled)
                made = race.standings_section(
                    self.BASE, columns, clan_tags, by_class, room.used(columns, clan_tags, by_class)
                )
                kept = {
                    name for name in ('tag', 'overall') if any(getattr(row, name) for row in made.samples[0])
                }
                self.assertEqual(kept, filled)  # and the box is made with that room


class NameFieldTests(unittest.TestCase):
    """The standings' names as long as the nearby cars' (asked for by the user on 2026-11-15)."""

    def test_eighteen_letters_in_both(self):
        from turbohud.core.hud import RACE_SECTIONS

        self.assertEqual(race.LAP_NAME_SHOWN, race.MAX_NAME_SHOWN)
        self.assertEqual(race.LAP_NAME_SHOWN, 18)
        sample = next(s for s in RACE_SECTIONS if s.name == 'laptimes').samples[0][1]
        self.assertEqual(len(sample.text.split('. ', 1)[1]), race.LAP_NAME_SHOWN)

    def test_the_standings_box_is_never_wider_than_its_columns(self):
        from turbohud.core.hud import RACE_SECTIONS, text_box

        laptimes = next(s for s in RACE_SECTIONS if s.name == 'laptimes')
        players = next(s for s in RACE_SECTIONS if s.name == 'players')

        def measure(text, size):
            return len(text) * size * 0.6

        def ink(_text, size):
            return size * 0.7, 0

        exact = text_box(laptimes, (0, 0, 10, 10), 13, measure, ink, False)[2]
        self.assertEqual(text_box(laptimes, (0, 0, 2000, 10), 13, measure, ink)[2], exact)
        self.assertEqual(text_box(players, (0, 0, 2000, 10), 13, measure, ink)[2], 2000)  # room kept there


class StandingsColumnsTests(unittest.TestCase):
    """Every column but the place and the name can be turned off; the gap to the car ahead; the class
    lines without the class column (asked for by the user on 2026-11-15)."""

    def sections(self, columns=race.LAP_COLUMNS, classes=False):
        from turbohud.core.settings import Settings

        return preview.preview_sections(
            columns=columns, classes=classes, class_tags=tuple(Settings().class_tags)
        )

    def test_the_gap_to_the_car_ahead(self):
        rows = self.sections()['laptimes']
        self.assertEqual(rows[0].lead, 'Gap')
        self.assertEqual(rows[1].text, 'Leader')  # the player's own gap to the leader
        self.assertRegex(rows[1].lead, r'^\+\d+\.\d{3}$')
        self.assertEqual(rows[2].lead, '')  # the leader
        self.assertRegex(rows[3].lead, r'^\+\d+\.\d{3}$')
        self.assertEqual(rows[-1].lead, '')  # out of the race
        self.assertFalse(any(row.lead for row in self.sections(columns=('best',))['laptimes']))

    def test_with_classes_the_class_leaders_have_no_gap(self):
        rows = self.sections(classes=True)['laptimes'][1:]
        firsts = [row for row in rows if row.rule]
        self.assertEqual([row.lead for row in firsts], ['', ''])  # each class's leader

    def test_the_class_lines_stay_without_the_class_and_overall_columns(self):
        columns = tuple(c for c in race.LAP_COLUMNS if c not in ('class', 'overall'))
        rows = self.sections(columns, classes=True)['laptimes']
        self.assertEqual([row.rule for row in rows if row.rule], ['GT3', 'GT4'])
        self.assertFalse(any(row.tag or row.overall for row in rows))

    def test_with_every_column_off_the_place_and_the_name_stay(self):
        rows = self.sections(columns=())['laptimes'][2:]
        self.assertTrue(all(row.text.strip()[0].isdigit() and '. ' in row.text for row in rows))
        self.assertFalse(
            any(row.middle or row.right or row.before or row.lead or row.tyre or row.flag for row in rows)
        )


class DraftPreviewTests(unittest.TestCase):
    def test_someone_drafts_you_in_the_big_row(self):
        rows = preview.preview_sections()['draft']
        self.assertEqual(len(rows), 3)
        self.assertIn(' drafts you ', rows[1].text)
        self.assertEqual(rows[1].style, 'medium')


class RadarPreviewTests(unittest.TestCase):
    """Every kind of thing the radar shows, in move mode (asked for by the user on 2026-11-15)."""

    def test_every_kind_on_it(self):
        view = preview.preview_radar(classes=True, cone=True)
        seconds = [blip.seconds for blip in view.blips]
        self.assertIn(0.0, seconds)  # beside: red
        self.assertTrue(any(s is not None and race.RADAR_FULL < s <= view.within for s in seconds))  # yellow
        self.assertTrue(any(s is None for s in seconds))  # not counting: grey
        self.assertTrue(any(blip.in_cone for blip in view.blips))  # its slipstream, the player in it
        self.assertTrue(any(abs(blip.ahead) > view.view for blip in view.blips))  # an arrow at the edge
        self.assertTrue(any(blip.class_color for blip in view.blips))  # another class
        self.assertEqual(view.cone, (30.0, 20.0))

    def test_it_follows_the_options(self):
        view = preview.preview_radar(classes=False, cone=False)
        self.assertIsNone(view.cone)
        self.assertFalse(any(blip.in_cone is not None or blip.class_color for blip in view.blips))
        self.assertIs(preview.preview_sections()['radar'], preview.preview_sections()['radar'])
