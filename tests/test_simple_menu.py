"""The Simple menu (asked for by the user on 2026-12-27): what it lists, that no section it shows lies on another, and its page
in move mode's window."""

import importlib.util
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import simple
from turbohud.core.hud import RACE_SECTIONS
from turbohud.core.settings import SectionPlace, Settings, load_settings, save_settings, without_preset
from turbohud.core.styles import STYLES

SCREEN = (0, 0, 1000, 600)
KNOWN = tuple(section.name for section in RACE_SECTIONS)


def places(**boxes):
    return {name: SectionPlace(*box) for name, box in boxes.items()}


def box(place):
    return place.x, place.y, place.width, place.height


class ListTests(unittest.TestCase):
    def test_every_listed_section_exists_once_with_a_few_words(self):
        for kind, rows in simple.SECTIONS.items():
            names = [name for name, _words in rows]
            self.assertEqual(len(names), len(set(names)), kind)
            self.assertLessEqual(set(names), set(KNOWN), kind)
            self.assertTrue(all(words for _name, words in rows), kind)

    def test_any_other_section_on_has_a_switch_too(self):
        # What is on the screen can always be turned off there; what shows only in other events is not in its list.
        for kind in simple.SECTIONS:
            names = {name for name, _words in simple.listed(kind, set(KNOWN), KNOWN)}
            self.assertEqual(names, {name for name in KNOWN if simple.counts(name, kind)}, kind)
        for kind in ('race', 'watch'):
            for name in ('teamscore', 'hill', 'arenatimes', 'arenawatched'):
                self.assertFalse(simple.counts(name, kind), f'{kind}: {name}')
        self.assertFalse(simple.counts('laptimes', 'arena'))
        self.assertTrue(simple.counts('teamscore', 'arena'))

    def test_sections_never_on_at_once_may_share_a_place(self):
        self.assertFalse(simple.together('laptimes', 'arenatimes'))
        self.assertFalse(simple.together('soccer', 'sumo'))
        self.assertTrue(simple.together('teamscore', 'flagalert'))  # both in capture the flag
        self.assertTrue(simple.together('soccer', 'laptimes'))


class PartedTests(unittest.TestCase):
    def test_the_section_switched_on_moves_to_the_nearest_free_spot(self):
        before = places(speed=(0, 0, 200, 100), radar=(180, 50, 100, 100))
        after, left = simple.parted(before, (), [SCREEN], first='radar')
        self.assertEqual((left, simple.overlapping(after)), (set(), set()))
        self.assertEqual(after['speed'], before['speed'])
        self.assertEqual(after['radar'], replace(before['radar'], x=200 + simple.GAP))

    def test_every_pair_is_parted_on_a_full_screen_and_sizes_stay(self):
        crowd = {name: SectionPlace(400 + i, 250 + i, 150, 60) for i, name in enumerate(KNOWN[:20])}
        after, left = simple.parted(crowd, (), [SCREEN])
        self.assertEqual((left, simple.overlapping(after)), (set(), set()))
        for name, place in after.items():
            self.assertEqual((place.width, place.height), (150, 60))
            self.assertTrue(0 <= place.x <= 850 and 0 <= place.y <= 540, name)

    def test_what_the_player_put_on_each_other_stays(self):
        before = places(speed=(0, 0, 200, 100), radar=(150, 50, 100, 100))
        self.assertEqual(simple.parted(before, {('radar', 'speed')}, [SCREEN]), (before, set()))

    def test_opening_a_layout_moves_nothing_and_only_what_comes_after_is_parted(self):
        saved = places(speed=(0, 0, 200, 100), radar=(150, 50, 100, 100))
        allowed = simple.opened_with(saved, {('lap', 'times')})
        self.assertEqual(allowed, {('lap', 'times'), ('radar', 'speed')})
        self.assertEqual(simple.parted(saved, allowed, [SCREEN]), (saved, set()))
        more = {**saved, **places(lap=(10, 10, 50, 20))}  # then switched on
        after, left = simple.parted(more, allowed, [SCREEN], first='lap')
        self.assertEqual((left, {n: after[n] for n in saved}), (set(), saved))
        self.assertEqual(simple.overlapping(after), {('radar', 'speed')})

    def test_no_room_is_said(self):
        before = places(speed=(0, 0, 1000, 600), radar=(150, 50, 100, 100))
        self.assertEqual(simple.parted(before, (), [SCREEN]), (before, {('radar', 'speed')}))

    def test_nearby_cars_goes_to_the_left_of_the_speedometer(self):
        before = places(
            speed=(400, 500, 200, 100), players=(700, 500, 150, 60), trackmap=(690, 400, 310, 200)
        )
        wished = {**before, 'players': simple.beside(before, 'players')}
        self.assertEqual(box(wished['players']), (400 - simple.GAP - 150, 540, 150, 60))
        self.assertEqual(simple.parted(wished, (), [SCREEN], first='players'), (wished, set()))
        # Taken there too: as near to it as there is room. No speedometer: its own place.
        after, left = simple.parted(
            {**wished, **places(laptimes=(0, 0, 300, 560))}, (), [SCREEN], first='players'
        )
        self.assertEqual((left, box(after['players'])), (set(), (308, 432, 150, 60)))
        before['speed'] = replace(before['speed'], visible=False)
        self.assertEqual(simple.beside(before, 'players'), before['players'])

    def test_none_is_moved_under_the_menu_bar(self):
        screens = simple.below_bars([SCREEN, (1000, 0, 500, 400)], [(0, 40, 1000, 520), (1000, 0, 500, 400)])
        self.assertEqual(screens, [(0, 40, 1000, 560), (1000, 0, 500, 400)])  # the Dock hides in a race
        before = places(lap=(300, 50, 200, 40), watched=(300, 70, 200, 30))
        after, left = simple.parted(before, (), screens)
        self.assertEqual((left, box(after['watched'])), (set(), (300, 98, 200, 30)))

    def test_within_brings_what_is_past_an_edge_back_onto_the_screen(self):
        before = places(speed=(900, 550, 200, 100), lap=(-20, 10, 100, 40), radar=(400, 300, 50, 50))
        after = simple.within(before, [SCREEN])
        self.assertEqual(box(after['speed']), (800, 500, 200, 100))
        self.assertEqual(box(after['lap']), (0, 10, 100, 40))
        self.assertEqual(after['radar'], before['radar'])

    def test_a_group_moves_as_one(self):
        before = places(speed=(0, 0, 300, 100), radar=(250, 50, 50, 50), lap=(250, 110, 50, 50))
        for name in ('radar', 'lap'):
            before[name] = replace(before[name], group='A')
        after, left = simple.parted(before, (), [SCREEN])
        self.assertEqual((left, simple.overlapping(after)), (set(), set()))
        self.assertEqual((after['lap'].x - after['radar'].x, after['lap'].y - after['radar'].y), (0, 60))

    def test_a_section_off_takes_no_room(self):
        before = places(speed=(0, 0, 200, 100), radar=(150, 50, 100, 100))
        before['radar'] = replace(before['radar'], visible=False)
        self.assertEqual(simple.parted(before, (), [SCREEN]), (before, set()))

    def test_sized_sections_stay_at_their_edge_or_in_the_middle(self):
        before = places(speed=(800, 500, 200, 100), lap=(400, 0, 200, 40))
        after = simple.resized(before, {'speed': (220, 110), 'lap': (100, 20)}, [SCREEN])
        self.assertEqual(box(after['speed']), (780, 490, 220, 110))
        self.assertEqual(box(after['lap']), (450, 0, 100, 20))


class SettingTests(unittest.TestCase):
    def test_kept_and_off_for_settings_from_before_it(self):
        path = Path(tempfile.mkdtemp()) / 'settings.json'
        save_settings(path, Settings(simple_menu=True))
        self.assertTrue(load_settings(path).simple_menu)
        path.write_text('{"menu_theme": "cyan"}', encoding='utf-8')
        self.assertFalse(load_settings(path).simple_menu)

    def test_what_the_player_put_on_each_other_is_kept_for_each_layout(self):
        path = Path(tempfile.mkdtemp()) / 'settings.json'
        layouts = {n: places(speed=(0, 0, 200, 100), radar=(150, 50, 100, 100)) for n in (1, 2)}
        pairs = {1: (('radar', 'speed'),), 2: (('lap', 'speed'), ('radar', 'speed'))}
        save_settings(path, Settings(presets=layouts, simple_overlaps=pairs))
        loaded = load_settings(path)
        self.assertEqual(loaded.simple_overlaps, pairs)
        self.assertEqual(without_preset(loaded, 1).simple_overlaps, {2: pairs[2]})
        path.write_text(
            path.read_text(encoding='utf-8').replace(
                '"simple_overlaps": {', '"simple_overlaps": {"3": 5, "x": [],'
            ),
            encoding='utf-8',
        )
        self.assertEqual(load_settings(path).simple_overlaps, pairs)  # nonsense left out


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs Qt')
class PageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        if sys.platform == 'win32':  # offscreen finds no fonts there without this
            os.environ.setdefault(
                'QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
            )
        from PySide6.QtWidgets import QApplication

        cls.app = QApplication.instance() or QApplication([])

    def panel(self, on=True):
        from shiboken6 import delete

        from turbohud.overlay.window import MovePanel

        class Native:
            name = 'test'

            def raise_window(self, _widget):
                return 'shown'

        panel = MovePanel(Native(), RACE_SECTIONS, True, simple=on)
        self.addCleanup(delete, panel)  # its wheel filter on the app slowed each later test
        self.addCleanup(panel.layouts.close)
        return panel

    def heard(self, signal):
        got = []
        signal.connect(lambda *values: got.append(values))
        return got

    def test_the_button_goes_from_the_one_menu_to_the_other(self):
        panel = self.panel()
        told = self.heard(panel.simple_changed)
        self.assertFalse(panel.simple_menu.isHidden())
        self.assertTrue(panel.body.isHidden())
        self.assertTrue(panel.save.isHidden())  # the Simple menu saves by itself
        panel.view.click()
        self.assertTrue(panel.simple_menu.isHidden())
        self.assertFalse(panel.body.isHidden())
        self.assertFalse(panel.save.isHidden())
        panel.view.click()
        self.assertEqual(told, [(False,), (True,)])

    def test_folded_neither_shows_and_the_simple_one_comes_back(self):
        panel = self.panel()
        panel.set_folded(True)
        self.assertTrue(panel.simple_menu.isHidden() and panel.body.isHidden())
        panel.set_folded(False)
        self.assertFalse(panel.simple_menu.isHidden())
        self.assertTrue(panel.body.isHidden())

    def test_the_open_window_is_as_large_as_each_list_needs(self):
        # Reported by the user on 2026-12-27: opened from the full menu, the window was very small.
        panel = self.panel(on=False)
        panel.simple_changed.connect(lambda on: on and panel.show_simple('race'))  # as the app does
        panel.fit_height(1000, 1700)
        panel.show()
        self.addCleanup(panel.hide)
        self.app.processEvents()
        panel.view.click()
        for kind in ('race', 'arena', 'watch', 'race'):
            panel.show_simple(kind)
            at_once = panel.width(), panel.height()
            for _ in range(3):
                self.app.processEvents()
            width, height = panel.simple_menu.wanted_size()
            for size in (at_once, (panel.width(), panel.height())):
                self.assertGreaterEqual(size[0], width, kind)
                self.assertGreater(size[1], height, kind)  # its two bars too
            self.assertEqual(panel.simple_menu.area.verticalScrollBar().maximum(), 0, kind)  # the whole list
            self.assertGreater(width, 900)

    def test_the_section_selected_in_it_is_picked_in_the_full_menu(self):
        # Reported by the user on 2026-12-28: the full menu still had the section picked there before.
        panel = self.panel()
        panel.simple_menu.picked.connect(lambda name: panel.set_selected([name]))  # as the app does
        panel.fit_height(1000, 1700)
        panel.show()
        self.addCleanup(panel.hide)
        for kind, name in (('race', 'radar'), ('arena', 'sumo'), ('race', 'speed')):
            panel.show_simple(kind)
            panel.simple_menu.names[name].click()
            panel.view.click()
            self.app.processEvents()
            self.assertEqual(panel.picked_section(), name)
            self.assertTrue(panel.names[name].isChecked(), name)
            self.assertFalse(panel.names[name].isHidden(), name)  # its side of the list
            self.assertFalse(panel.names[name].visibleRegion().isEmpty(), name)  # scrolled to
            panel.view.click()
            panel.view.click()
            self.assertEqual(panel.picked_section(), name)  # there and back, still picked
            panel.view.click()

    def test_with_none_selected_the_full_menu_picks_one_of_its_list(self):
        panel = self.panel()
        panel.set_side('arena')
        panel.view.click()
        self.assertTrue(panel._on_page(panel.picked_section(), 'arena'))

    def test_a_page_asked_for_opens_the_full_menu(self):
        panel = self.panel()
        told = self.heard(panel.simple_changed)
        panel.show_page('look')
        self.assertFalse(panel.simple)
        self.assertEqual(told, [])  # not the player's choice of a menu

    def test_a_switch_for_every_section_of_every_kind(self):
        menu = self.panel().simple_menu
        for kind, rows in simple.SECTIONS.items():
            menu.shown = set()
            menu.show_layout(kind)
            self.assertEqual(list(menu.switches), [name for name, _words in rows])
            told = self.heard(menu.wanted_changed)
            for name, switch in menu.switches.items():
                switch.click()
                self.assertEqual(told[-1], (name, True))
            self.assertEqual(len(told), len(rows))

    def test_what_is_on_shows_without_saying_so_back(self):
        panel = self.panel()
        told = self.heard(panel.simple_menu.wanted_changed)
        panel.set_wanted('radar', True)
        self.assertTrue(panel.simple_menu.switches['radar'].isChecked())
        panel.set_wanted(
            'compass' if 'compass' in KNOWN else 'pedalgraph', True
        )  # one not in its list joins it
        self.assertIn('compass' if 'compass' in KNOWN else 'pedalgraph', panel.simple_menu.switches)
        self.assertEqual(told, [])

    def test_a_section_of_one_arena_event_brings_that_event(self):
        menu = self.panel().simple_menu
        menu.show_layout('arena')
        menu.names['sumo'].click()
        self.assertEqual(menu.event_shown, 'Sumo')
        menu.switches['hill'].click()
        self.assertEqual(menu.event_shown, 'King of the hill')

    def test_a_picture_for_every_look(self):
        panel = self.panel()
        told = self.heard(panel.simple_menu.look_picked)
        for name in STYLES:
            self.assertFalse(panel.simple_menu.looks[name].icon().isNull(), name)
            self.assertTrue(panel.simple_menu.looks[name].icon().availableSizes(), name)
            panel.simple_menu.looks[name].click()
            self.assertEqual(told[-1], (name,))
            panel.set_global_style(name)
            self.assertTrue(panel.simple_menu.looks[name].isChecked())

    def test_no_name_of_its_own_hides_one_of_qts(self):
        # `event` did while it was built: no window could open any more.
        from PySide6.QtCore import SignalInstance
        from PySide6.QtWidgets import QWidget

        own = {
            n for n, value in vars(self.panel().simple_menu).items() if not isinstance(value, SignalInstance)
        }
        self.assertEqual({name for name in own if hasattr(QWidget, name)}, set())


if __name__ == '__main__':
    unittest.main()
