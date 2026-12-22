"""The overlay window and the per-system parts Qt cannot do.

Each system module has a `Native` class with the same methods:
- prepare_app(): before the first window shows
- raise_window(widget): keep the window above the game; returns a line for the log
- take_focus() / give_focus_back(): around move mode, so the game gets its focus back
- activate(widget): move mode's panel in front, so the game shows no pointer of its own; returns a
  line for the log
- register_hotkeys(on_hotkey) -> bool, unregister_hotkeys()
"""

import os
import sys

HOTKEY_LOCK = 1
HOTKEY_QUIT = 2
# Hotkey number -> its key, Ctrl+Shift+0 to 9, which loads the layout the player gave it (Settings.preset_keys; all ten
# since 2026-12-23, asked for by the user); 6, 9 and 10 are the ones below.
HOTKEY_PRESETS = {3: 1, 4: 2, 5: 3, 7: 4, 8: 5, 11: 6, 12: 7, 13: 8, 14: 9, 15: 0}
# Move mode's second key, on Windows: AMD Software takes Ctrl+Shift+L (reported by the user on
# 2026-11-12, and seen on 2026-11-11 as error 1409). Not Ctrl+Alt+L: that is AltGr+L, which types
# a letter on some keyboards (Polish l with a stroke), and a game's chat would switch move mode.
HOTKEY_LOCK_BACKUP = 6
LOCK_KEY, LOCK_KEY_BACKUP = 'Ctrl+Shift+L', 'Ctrl+Shift+F12'
# The Standings' narrow view on or off (asked for by the user on 2026-12-04); S for Standings. Not
# Tab, TSU's own key for its list: a system-wide shortcut takes its key from the game.
HOTKEY_STANDINGS = 9
STANDINGS_KEY = 'Ctrl+Shift+S'
# The auto director on or off (core.director, asked for by the user on 2026-12-06); D for director.
HOTKEY_DIRECTOR = 10
DIRECTOR_KEY = 'Ctrl+Shift+D'

# Where a click to close TSU's replay control bar goes (click): the pointer's place, unless it is outside TSU's
# window or in this share of it at the bottom, where the bar's buttons are: then the window's middle.
CLICK_BOTTOM_SHARE = 0.3


def click_spot(pointer, window, bottom_share=CLICK_BOTTOM_SHARE):
    """Where to click in TSU's `window` (left, top, right, bottom) with the pointer at `pointer` (x, y): None to
    click where it is, else the window's middle (outside the window, or low in it, over the replay bar's buttons)."""
    x, y = pointer
    left, top, right, bottom = window
    inside = left <= x < right and top <= y < bottom
    if inside and y < bottom - (bottom - top) * bottom_share:
        return None
    return (left + right) // 2, (top + bottom) // 2


def choose_platform(environ=None, platform=sys.platform):
    """The Qt platform to use, or None for Qt's own choice. On Linux under Wayland
    without Hyprland (KDE, GNOME ...), Qt's stay-on-top hint is ignored, so TurboHUD
    runs through XWayland ('xcb'), where those desktops honour it. Not on Hyprland,
    where TurboHUD asks Hyprland itself; not when the player set QT_QPA_PLATFORM, or
    TURBOHUD_PLATFORM=wayland to keep Wayland."""
    environ = os.environ if environ is None else environ
    if not platform.startswith('linux') or 'QT_QPA_PLATFORM' in environ:
        return None
    if environ.get('TURBOHUD_PLATFORM') == 'wayland':
        return None
    wayland = environ.get('WAYLAND_DISPLAY') or environ.get('XDG_SESSION_TYPE') == 'wayland'
    if wayland and not environ.get('HYPRLAND_INSTANCE_SIGNATURE') and environ.get('DISPLAY'):
        return 'xcb'
    return None


def native_for(platform=sys.platform):
    """The Native class for a system (sys.platform value)."""
    if platform == 'darwin':
        from turbohud.overlay.macos import Native
    elif platform == 'win32':
        from turbohud.overlay.windows import Native
    else:
        from turbohud.overlay.linux import Native
    return Native
