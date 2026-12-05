import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.overlay import hyprland

CLIENTS = [
    {
        'address': '0xaaa',
        'pid': 10,
        'title': 'TurboHUD',
        'mapped': True,
        'floating': True,
        'at': [40, 50],
        'size': [420, 194],
    },
    {
        'address': '0xddd',
        'pid': 10,
        'title': 'tiled',
        'mapped': True,
        'floating': False,
        'at': [0, 0],
        'size': [5096, 1390],
    },
    {'address': '0xbbb', 'pid': 99, 'title': 'TurboHUD', 'mapped': True, 'at': [0, 0], 'size': [10, 10]},
    {'address': '0xccc', 'pid': 10, 'title': 'other', 'mapped': True, 'at': [0, 0], 'size': [10, 10]},
]


# The user's layout: a second monitor above and to the right of the main one.
MONITORS = [
    {'x': 1280, 'y': -1440, 'width': 2560, 'height': 1440, 'scale': 1, 'activeWorkspace': {'id': 2}},
    {'x': 0, 'y': 0, 'width': 5120, 'height': 1440, 'scale': 1, 'activeWorkspace': {'id': 1}},
]


class FakeHyprctl:
    """Answers like hyprctl; `lua` says whether this Hyprland takes Lua commands, `refused` the
    commands it refuses (by a piece of their text), `batch_lines` what a batch's answers are
    joined with (None: it has no batches)."""

    def __init__(self, lua=True, refused=(), batch_lines='\n\n'):
        self.lua = lua
        self.refused = refused
        self.batch_lines = batch_lines
        self.calls = []

    def __call__(self, args):
        self.calls.append(args)
        if args[0] == '--batch':
            if self.batch_lines is None:
                return 'error: unknown request'
            parts = [part.strip().split(' ', 1) for part in args[1].split(';')]
            return self.batch_lines.join(self.answer(text) for _dispatch, text in parts)
        if args == ['-j', 'clients']:
            return json.dumps(CLIENTS)
        if args == ['-j', 'monitors']:
            return json.dumps(MONITORS)
        if args == ['-j', 'activewindow']:
            return json.dumps({'address': '0xgame'})
        if args[0] == 'dispatch':
            return self.answer(args[1])
        raise AssertionError(args)

    def answer(self, text):
        if any(piece in text for piece in self.refused):
            return 'error: no such window'
        return 'ok' if text.startswith('hl.') == self.lua else 'error: invalid dispatcher'

    def dispatched(self):
        """Every command sent, alone or in a batch."""
        sent = []
        for args in self.calls:
            if args[0] == 'dispatch':
                sent.append(args[1])
            elif args[0] == '--batch':
                sent += [part.strip().split(' ', 1)[1] for part in args[1].split(';')]
        return sent

    def hyprctl_calls(self):
        return [args for args in self.calls if args[0] in ('dispatch', '--batch')]


class AvailableTests(unittest.TestCase):
    def test_needs_hyprland_and_hyprctl(self):
        def found(_name):
            return '/usr/bin/hyprctl'

        self.assertTrue(hyprland.available({'HYPRLAND_INSTANCE_SIGNATURE': 'x'}, found))
        self.assertFalse(hyprland.available({}, found))
        self.assertFalse(hyprland.available({'HYPRLAND_INSTANCE_SIGNATURE': 'x'}, lambda _name: None))


class CommandTests(unittest.TestCase):
    def test_every_command_names_only_turbohuds_window(self):
        for lua, classic in hyprland.place_commands('address:0xaaa', 1, 2, 3, 4) + [
            hyprland.focus_command('address:0xaaa')
        ]:
            with self.subTest(lua=lua):
                self.assertIn("window = 'address:0xaaa'", lua)
                if classic is not None:
                    self.assertIn('address:0xaaa', classic)

    def test_fullscreen_is_ended_for_this_window_only_and_never_with_classic_commands(self):
        commands = hyprland.place_commands('address:0xaaa', 1, 2, 3, 4)
        lua, classic = commands[0]
        self.assertIn("fullscreen({ action = 'unset', window = 'address:0xaaa' })", lua)
        self.assertIsNone(classic)  # classic fullscreen commands act on the active window
        fake = FakeHyprctl(lua=False)
        hyprland.Hyprland(fake).place('0xaaa', 1, 2, 3, 4)
        self.assertFalse(
            any('fullscreen' in text and not text.startswith('hl.') for text in fake.dispatched())
        )

    def test_place_floats_sizes_moves_pins_and_keeps_focus_away(self):
        lua = ' '.join(command for command, _ in hyprland.place_commands('address:0xaaa', 40, 50, 420, 194))
        for part in (
            'float(',
            'x = 420, y = 194',
            'x = 40, y = 50',
            'pin(',
            "prop = 'no_focus', value = '1'",
        ):
            self.assertIn(part, lua)


class HyprlandTests(unittest.TestCase):
    def test_finds_its_own_window_by_pid_and_title(self):
        self.assertEqual(hyprland.Hyprland(FakeHyprctl()).own_window(10, 'TurboHUD'), '0xaaa')
        self.assertIsNone(hyprland.Hyprland(FakeHyprctl()).own_window(11, 'TurboHUD'))

    def test_a_window_taken_by_another_is_not_found_again(self):
        # Reported by the user on 2026-12-05: place labels share a title, and one opening again was
        # found as another one.
        hypr = hyprland.Hyprland(FakeHyprctl())
        self.assertIsNone(hypr.own_window(10, 'TurboHUD', taken={'0xaaa'}))
        self.assertEqual(hypr.own_window(10, 'TurboHUD', taken={'0xother'}), '0xaaa')

    def test_geometry_and_active_window(self):
        hypr = hyprland.Hyprland(FakeHyprctl())
        self.assertEqual(hypr.geometry('0xaaa'), (40, 50, 420, 194))
        self.assertIsNone(hypr.geometry('0xdead'))
        self.assertIsNone(hypr.geometry('0xddd'))  # tiled: the layout's size, not TurboHUD's
        self.assertEqual(hypr.active_window(), '0xgame')

    def test_the_window_goes_to_the_monitor_of_its_place_first(self):
        # It opens where the focus is (here the upper monitor); a pinned window shows only
        # on its own monitor, so it must move to the main one before it is placed there.
        fake = FakeHyprctl()
        hyprland.Hyprland(fake).place('0xaaa', 40, 40, 420, 194)
        sent = fake.dispatched()
        to_workspace = next(i for i, text in enumerate(sent) if 'workspace = 1, follow = false' in text)
        self.assertLess(to_workspace, next(i for i, text in enumerate(sent) if 'x = 40, y = 40' in text))

    def test_workspace_at(self):
        hypr = hyprland.Hyprland(FakeHyprctl())
        self.assertEqual(hypr.workspace_at(40, 40), 1)
        self.assertEqual(hypr.workspace_at(2000, -500), 2)
        self.assertIsNone(hypr.workspace_at(-100, 5000))

    def test_lua_commands_on_new_hyprland(self):
        fake = FakeHyprctl(lua=True)
        self.assertTrue(hyprland.Hyprland(fake).place('0xaaa', 40, 50, 420, 194))
        self.assertTrue(all(text.startswith('hl.') for text in fake.dispatched()))

    def test_classic_commands_on_older_hyprland(self):
        fake = FakeHyprctl(lua=False)
        hypr = hyprland.Hyprland(fake)
        self.assertTrue(hypr.place('0xaaa', 40, 50, 420, 194))
        self.assertTrue(hypr.focus('0xgame'))
        self.assertIn('pin address:0xaaa', fake.dispatched())
        self.assertIn('focuswindow address:0xgame', fake.dispatched())

    def test_move_mode_lets_the_mouse_in(self):
        fake = FakeHyprctl()
        hypr = hyprland.Hyprland(fake)
        hypr.set_focusable('0xaaa', True)
        hypr.set_focusable('0xaaa', False)
        self.assertIn("prop = 'no_focus', value = '0', window = 'address:0xaaa'", fake.dispatched()[0])
        self.assertIn("value = '1'", fake.dispatched()[1])

    def test_placing_a_window_is_one_hyprctl_call(self):
        # A preset load froze the HUD 1.2-1.4 s: 23 sections, a dozen calls each (2026-11-20).
        fake = FakeHyprctl()
        hypr = hyprland.Hyprland(fake)
        self.assertTrue(hypr.place('0xaaa', 40, 50, 420, 194))
        self.assertEqual([args[0] for args in fake.hyprctl_calls()], ['--batch'])
        self.assertEqual(
            fake.dispatched(),
            [lua for lua, _ in hyprland.place_commands('address:0xaaa', 40, 50, 420, 194, 1)],
        )

    def test_a_batch_answered_without_lines_between_counts_too(self):
        fake = FakeHyprctl(batch_lines='')
        self.assertTrue(hyprland.Hyprland(fake).place('0xaaa', 40, 50, 420, 194))
        self.assertEqual(len(fake.hyprctl_calls()), 1)

    def test_the_monitors_are_asked_once_for_many_windows_at_once(self):
        now = [0.0]
        fake = FakeHyprctl()
        hypr = hyprland.Hyprland(fake, clock=lambda: now[0])
        for _ in range(23):
            hypr.place('0xaaa', 40, 50, 420, 194)
        self.assertEqual(fake.calls.count(['-j', 'monitors']), 1)
        now[0] += hyprland.MONITORS_KEPT
        hypr.place('0xaaa', 40, 50, 420, 194)
        self.assertEqual(fake.calls.count(['-j', 'monitors']), 2)  # a monitor added since is seen

    def test_older_hyprland_without_lua_falls_back_once_and_then_goes_one_by_one(self):
        fake = FakeHyprctl(lua=False)
        hypr = hyprland.Hyprland(fake)
        self.assertTrue(hypr.place('0xaaa', 40, 50, 420, 194))
        self.assertIn('pin address:0xaaa', fake.dispatched())
        fake.calls.clear()
        self.assertTrue(hypr.place('0xaaa', 40, 50, 420, 194))
        self.assertNotIn('--batch', [args[0] for args in fake.calls])  # not tried again

    def test_hyprland_without_batches_places_one_by_one(self):
        fake = FakeHyprctl(batch_lines=None)
        hypr = hyprland.Hyprland(fake)
        self.assertTrue(hypr.place('0xaaa', 40, 50, 420, 194))
        self.assertTrue(all(text.startswith('hl.') for text in fake.dispatched()))
        fake.calls.clear()
        hypr.place('0xaaa', 40, 50, 420, 194)
        self.assertNotIn('--batch', [args[0] for args in fake.calls])

    def test_a_refusal_in_the_batch_is_tried_one_by_one_and_batches_go_on(self):
        # The window refused a step (it was closing, say): as before, False, and the caller tries again.
        fake = FakeHyprctl(refused=('pin(', 'pin address'))
        hypr = hyprland.Hyprland(fake)
        self.assertFalse(hypr.place('0xaaa', 40, 50, 420, 194))
        fake.refused = ()
        fake.calls.clear()
        self.assertTrue(hypr.place('0xaaa', 40, 50, 420, 194))
        self.assertEqual([args[0] for args in fake.hyprctl_calls()], ['--batch'])

    def test_a_missing_hyprctl_is_not_an_error(self):
        def broken(_args):
            raise subprocess.TimeoutExpired('hyprctl', 2)

        hypr = hyprland.Hyprland(broken)
        self.assertFalse(hypr.place('0xaaa', 0, 0, 1, 1))
        self.assertIsNone(hypr.own_window(1, 'TurboHUD'))
        self.assertIsNone(hypr.active_window())


if __name__ == '__main__':
    unittest.main()


class GroupMoveTests(unittest.TestCase):
    def test_all_places_in_one_request_floating_only(self):
        fake = FakeHyprctl()
        found = hyprland.Hyprland(fake).geometries({'0xaaa', '0xddd'})
        self.assertEqual(found, {'0xaaa': (40, 50, 420, 194)})  # 0xddd is tiled
        self.assertEqual(fake.calls, [['-j', 'clients']])

    def test_move_is_a_single_request_for_that_window(self):
        fake = FakeHyprctl(lua=False)
        self.assertTrue(hyprland.Hyprland(fake).move('0xaaa', 70, 80))
        self.assertEqual(fake.dispatched()[-1], 'movewindowpixel exact 70 80,address:0xaaa')

    def test_to_front_only_for_that_window(self):
        for lua, expected in (
            (True, "hl.dsp.window.alter_zorder({ mode = 'top', window = 'address:0xaaa' })"),
            (False, 'alterzorder top,address:0xaaa'),
        ):
            fake = FakeHyprctl(lua=lua)
            self.assertTrue(hyprland.Hyprland(fake).to_front('0xaaa'))
            self.assertEqual(fake.dispatched()[-1], expected)


class FakeKeymap:
    """Hyprland's live keymap behind hyprctl: binds, eval of hl.bind / hl.unbind (Lua) or
    keyword bindd / unbind (older Hyprland). `binds` start as the desktop's own."""

    BIND = re.compile(
        r'hl\.bind\("([^"]+)", hl\.dsp\.exec_cmd\("((?:[^"\\]|\\.)*)"\), \{ description = "([^"]+)" \}\)'
    )
    UNBIND = re.compile(r'hl\.unbind\("([^"]+)"\)')

    def __init__(self, binds=(), lua=True):
        self.binds = [dict(bind) for bind in binds]
        self.lua = lua
        self.calls = []

    def entry(self, keys, description, arg=''):
        mods, key = hyprland.key_of(keys)
        return {'modmask': mods, 'key': key, 'submap': '', 'description': description, 'arg': arg}

    def remove(self, keys):
        mods, key = hyprland.key_of(keys)
        self.binds = [b for b in self.binds if (b['modmask'], b['key'].upper()) != (mods, key)]

    def __call__(self, args):
        self.calls.append(args)
        if args == ['-j', 'binds']:
            return json.dumps(self.binds)
        if args[0] == 'eval' and self.lua:
            if match := self.BIND.fullmatch(args[1]):
                self.binds.append(self.entry(match[1], match[3], match[2]))
                return 'ok'
            if match := self.UNBIND.fullmatch(args[1]):
                self.remove(match[1])
                return 'ok'
            return 'error: bad lua'
        if args[0] == 'eval':
            return 'error: unknown request'
        if args[0] == 'keyword' and not self.lua:
            mods, key, *rest = [part.strip() for part in args[2].split(',', 4)]
            keys = ' + '.join([*mods.split(), key])
            if args[1] == 'bindd':
                self.binds.append(self.entry(keys, rest[0], rest[2]))
            else:
                self.remove(keys)
            return 'ok'
        return 'error: invalid'

    def ours(self):
        return [b for b in self.binds if b['description'].startswith(hyprland.BIND_LABEL)]


class ShortcutCommandTests(unittest.TestCase):
    def test_keys_as_hyprctl_lists_them(self):
        self.assertEqual(hyprland.key_of('CTRL + SHIFT + L'), (5, 'L'))
        self.assertEqual(hyprland.key_of('ctrl + shift + f12'), (5, 'F12'))
        self.assertEqual(hyprland.key_of('SUPER + SHIFT + H'), (65, 'H'))

    def test_bind_runs_the_command_with_turbohuds_label(self):
        lua, classic = hyprland.bind_commands(
            'CTRL + SHIFT + L', ['/opt/Turbo HUD/TurboHUD', '--toggle'], 'move mode'
        )
        self.assertEqual(
            lua,
            'hl.bind("CTRL + SHIFT + L", hl.dsp.exec_cmd("\'/opt/Turbo HUD/TurboHUD\' --toggle"), '
            '{ description = "TurboHUD shortcut: move mode" })',
        )
        self.assertEqual(
            classic, "CTRL SHIFT, L, TurboHUD shortcut: move mode, exec, '/opt/Turbo HUD/TurboHUD' --toggle"
        )
        self.assertEqual(
            hyprland.unbind_commands('CTRL + SHIFT + 1'), ('hl.unbind("CTRL + SHIFT + 1")', 'CTRL SHIFT, 1')
        )

    def test_lua_strings_are_escaped_and_single_line(self):
        self.assertEqual(hyprland.lua_string('a "b" \\c'), '"a \\"b\\" \\\\c"')
        with self.assertRaises(ValueError):
            hyprland.lua_string('a\nb')

    def test_the_event_socket(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {'HYPRLAND_INSTANCE_SIGNATURE': 'sig', 'XDG_RUNTIME_DIR': folder}
            self.assertIsNone(hyprland.event_socket(env))
            path = Path(folder) / 'hypr' / 'sig' / '.socket2.sock'
            path.parent.mkdir(parents=True)
            path.touch()
            self.assertEqual(hyprland.event_socket(env), str(path))
        self.assertIsNone(hyprland.event_socket({}))


class ShortcutTests(unittest.TestCase):
    def test_who_has_a_key(self):
        keymap = FakeKeymap()
        own = keymap.entry('CTRL + SHIFT + L', 'TurboHUD shortcut: move mode')
        other = keymap.entry('CTRL + SHIFT + Q', 'Close window')
        in_submap = {**keymap.entry('CTRL + SHIFT + 1', 'Resize'), 'submap': 'resize'}
        hypr = hyprland.Hyprland(run=keymap)
        binds = [own, other, in_submap]
        self.assertEqual(hypr.bind_owner('CTRL + SHIFT + L', binds), 'turbohud')
        self.assertEqual(hypr.bind_owner('CTRL + SHIFT + Q', binds), 'other')
        self.assertIsNone(hypr.bind_owner('CTRL + SHIFT + 1', binds))  # only inside its submap
        self.assertIsNone(hypr.bind_owner('SUPER + SHIFT + L', binds))
        self.assertEqual(hypr.bind_owner('CTRL + SHIFT + L', [own, {**other, 'key': 'L'}]), 'other')

    def test_bind_and_unbind_in_lua(self):
        keymap = FakeKeymap()
        hypr = hyprland.Hyprland(run=keymap)
        self.assertTrue(hypr.bind('CTRL + SHIFT + L', ['TurboHUD', '--toggle'], 'move mode'))
        self.assertEqual(len(keymap.ours()), 1)
        self.assertTrue(hypr.unbind('CTRL + SHIFT + L'))
        self.assertEqual(keymap.ours(), [])
        self.assertNotIn('keyword', [call[0] for call in keymap.calls])

    def test_older_hyprland_takes_keywords(self):
        keymap = FakeKeymap(lua=False)
        hypr = hyprland.Hyprland(run=keymap)
        self.assertTrue(hypr.bind('CTRL + SHIFT + 2', ['TurboHUD', '--preset', '2'], 'layout 2'))
        self.assertEqual(keymap.ours()[0]['arg'], 'TurboHUD --preset 2')
        self.assertTrue(hypr.unbind('CTRL + SHIFT + 2'))
        self.assertEqual(keymap.ours(), [])

    def test_a_missing_hyprctl_binds_nothing(self):
        def broken(args):
            raise FileNotFoundError('hyprctl')

        hypr = hyprland.Hyprland(run=broken)
        self.assertFalse(hypr.bind('CTRL + SHIFT + L', ['TurboHUD'], 'move mode'))
        self.assertEqual(hypr.binds(), [])
