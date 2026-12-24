"""Move mode's grid beneath the sections on the Mac (reported by the user on 2026-11-17: every section
lay behind it). Seen with real windows in macOS's own window order; here the call it rests on."""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@unittest.skipUnless(sys.platform == 'darwin' and importlib.util.find_spec('PySide6'), 'the Mac, with Qt')
class MacGridTests(unittest.TestCase):
    def test_to_the_back_of_turbohuds_level(self):
        from turbohud.overlay import macos

        native = macos.Native.__new__(macos.Native)
        grid = mock.Mock(winId=mock.Mock(return_value=7))
        calls = []

        def send(receiver, selector, *args, **_kinds):
            calls.append((selector, args))
            return 'window' if selector == 'window' else None

        with mock.patch.object(macos, 'send', side_effect=send):
            self.assertEqual(native.place_below(grid, [object()]), "beneath TurboHUD's windows")
        self.assertEqual(calls[-1], ('orderWindow:relativeTo:', (macos.NS_WINDOW_BELOW, 0)))
        # On TurboHUD's level first, above TSU's full screen (the auto director's black cover was never raised there).
        self.assertIn(('setLevel:', (macos.WINDOW_LEVEL,)), calls)
        self.assertLess(calls.index(('setLevel:', (macos.WINDOW_LEVEL,))), len(calls) - 1)

    def test_the_mouse_button_held(self):
        from turbohud.overlay import macos

        native = macos.Native.__new__(macos.Native)
        for buttons, held in ((0, False), (1, True), (2, False), (3, True)):  # 2: the right one
            with mock.patch.object(macos, 'send', return_value=buttons), mock.patch.object(macos, 'cls'):
                self.assertIs(native.mouse_held(), held)
        self.assertIsInstance(native.mouse_held(), bool)  # macOS itself asked

    def test_a_window_dragged_at_its_edge(self):
        from turbohud.overlay import macos

        native = macos.Native.__new__(macos.Native)
        panel = mock.Mock(winId=mock.Mock(return_value=7))
        for dragged in (True, False):
            answers = {'window': 9, 'inLiveResize': dragged}
            with mock.patch.object(
                macos, 'send', side_effect=lambda _to, name, answers=answers, **_kinds: answers[name]
            ):
                self.assertIs(native.resized_by_player(panel), dragged)

    def test_with_no_section_window_shown_still_above_tsu(self):
        # The user (2026-12-11): no black screen on the Mac as the auto director moved the camera. Locked, the
        # sections are drawn in the canvas and their own windows are hidden: the cover had nothing to go below and
        # was never raised above TSU's full screen.
        from turbohud.overlay import macos

        native = macos.Native.__new__(macos.Native)
        cover = mock.Mock(winId=mock.Mock(return_value=7))
        calls = []

        def send(receiver, selector, *args, **_kinds):
            calls.append((selector, args))
            return 'window' if selector == 'window' else None

        with mock.patch.object(macos, 'send', side_effect=send):
            self.assertEqual(native.place_below(cover, []), "at the back of TurboHUD's level")
        self.assertIn(('setLevel:', (macos.WINDOW_LEVEL,)), calls)
        self.assertEqual(calls[-1], ('orderWindow:relativeTo:', (macos.NS_WINDOW_BELOW, 0)))


if __name__ == '__main__':
    unittest.main()
