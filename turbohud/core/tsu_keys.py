"""The player's own keys in TSU, for every key TurboHUD presses there (asked for by the user on 2026-12-20): the
auto director's (core.director), TSU's camera while watching (core.watch_camera) and the one that hides TSU's HUD
(core.native_hud).

TSU keeps them in `keys.json` in each Steam account's folder, as Unity's key codes, two for an action (`m_key1`,
`m_key2`, each maybe with Ctrl). It names no key for the next or previous car while watching. Down and Up, which do
it with TSU's own keys, are there twice: as the menu's keys (Navigation.MenuDown, MenuUp) and as Player 1's brake and
accelerate. Which of the two the camera goes by is not known, so both are offered and the director keeps the pair
that turns the camera.

The key that hides TSU's HUD is General.HideUI. The cameras are Camera.presets: Preset1 to 9, and PresetSpecial on 0,
with Camera.SpectatorPreset (Shift) held for the spectator cameras.

The file is only read, never written. No Qt here.
"""

import json
import logging
from pathlib import Path

log = logging.getLogger(__name__)

KEYS_FILE = 'keys.json'
DEFAULT_PAIR = ('down', 'up')  # (next car, previous car) with TSU's own keys
# Unity's key codes -> the names the systems' Native.press_key takes. Only keys that are safe to press while watching:
# no Left and Right (in a replay they change its speed), Space, Enter, Escape, Tab, Backspace, F keys or modifiers.
KEY_NAMES = {
    **{ord(letter): letter for letter in 'abcdefghijklmnopqrstuvwxyz'},
    **{ord(digit): digit for digit in '0123456789'},
    **{256 + digit: f'keypad{digit}' for digit in range(10)},
    273: 'up',
    274: 'down',
    278: 'home',
    279: 'end',
    280: 'pageup',
    281: 'pagedown',
}
# Every key TurboHUD can press where the player gave it the very job: the above and these. No Escape (TSU's menu), no Alt
# (Alt+Enter, Alt+F4), no mouse button.
ALL_NAMES = {
    **KEY_NAMES,
    **{281 + number: f'f{number}' for number in range(1, 13)},
    8: 'backspace',
    9: 'tab',
    13: 'enter',
    32: 'space',
    39: 'quote',
    44: 'comma',
    45: 'minus',
    46: 'period',
    47: 'slash',
    59: 'semicolon',
    61: 'equals',
    91: 'leftbracket',
    92: 'backslash',
    93: 'rightbracket',
    96: 'backquote',
    127: 'delete',
    266: 'keypadperiod',
    267: 'keypaddivide',
    268: 'keypadmultiply',
    269: 'keypadminus',
    270: 'keypadplus',
    271: 'keypadenter',
    275: 'right',
    276: 'left',
    277: 'insert',
}
MODIFIER_NAMES = {304: 'shift', 303: 'rightshift', 306: 'ctrl', 305: 'rightctrl'}
DEFAULT_HUD_KEY = 'space'
SHIFTED = 'shift+'  # a camera key of TurboHUD's settings with Shift (core.watch_camera.CAMERA_KEYS)
# (section, next car, previous car) in keys.json, in the order they are tried.
PAIRS = (('Navigation', 'MenuDown', 'MenuUp'), ('Player1', 'brake', 'accelerate'))
TAKEN_SECTIONS = (
    'General',
    'Playback',
    'Camera',
)  # a key that does something here while watching is not pressed


def _codes(binding):
    """The key codes of an action, those with Ctrl left out."""
    if not isinstance(binding, dict):
        return []
    codes = [binding.get(f'm_key{n}') for n in (1, 2) if binding.get(f'm_ctrl{n}') is not True]
    return [code for code in codes if isinstance(code, int)]


def _taken(keys):
    """The names of the keys that do something else while watching."""
    found = set()
    for section in TAKEN_SECTIONS:
        bindings = keys.get(section)
        if not isinstance(bindings, dict):
            continue
        presets = bindings.get('presets')  # the cameras, a level deeper
        for binding in [*bindings.values(), *(presets.values() if isinstance(presets, dict) else ())]:
            found.update(KEY_NAMES[code] for code in _codes(binding) if code in KEY_NAMES)
    return found


def pairs_in(keys):
    """The (next car, previous car) key names to try, from the contents of keys.json: the menu's, Player 1's, then
    TSU's own Down and Up, each pair once."""
    if not isinstance(keys, dict):
        return (DEFAULT_PAIR,)
    taken, pairs = _taken(keys), []
    for section, *actions in PAIRS:
        bindings = keys.get(section)
        if not isinstance(bindings, dict):
            continue
        pair = []
        for action in actions:
            names = [KEY_NAMES[code] for code in _codes(bindings.get(action)) if code in KEY_NAMES]
            pair.append(next((name for name in names if name not in taken), None))
        if None not in pair and pair[0] != pair[1]:
            pairs.append(tuple(pair))
    return tuple(dict.fromkeys([*pairs, DEFAULT_PAIR]))


def keys_file(folder):
    """The keys.json of the account that played last (the newest file in its folder), or None."""

    def last_used(path):
        return max(entry.stat().st_mtime for entry in path.parent.iterdir() if entry.is_file())

    return max(Path(folder).glob(f'*/{KEYS_FILE}'), key=last_used, default=None)


def _names(binding):
    """The keys that do an action, as press_key takes them ('h', 'ctrl+h'), its first key first."""
    if not isinstance(binding, dict):
        return []
    found = []
    for n in (1, 2):
        code = binding.get(f'm_key{n}')
        if isinstance(code, int) and code in ALL_NAMES:
            found.append(('ctrl+' if binding.get(f'm_ctrl{n}') is True else '') + ALL_NAMES[code])
    return found


def hud_key_in(keys):
    """The key that hides and shows TSU's HUD, from the contents of keys.json; None where the player has it on a key
    TurboHUD cannot press, or on none."""
    general = keys.get('General') if isinstance(keys, dict) else None
    if not isinstance(general, dict) or not isinstance(general.get('HideUI'), dict):
        return DEFAULT_HUD_KEY
    return next(iter(_names(general['HideUI'])), None)


def camera_key_in(keys, key):
    """What to press for camera key `key` of TurboHUD's settings ('5', 'shift+5'), from the contents of keys.json. A
    number that is a camera's key in TSU stays, as the player chose it by pressing it; one that is none stands for the
    camera it has with TSU's own keys (5: Preset5). Shift likewise: TSU's key for the spectator cameras. None where
    the player has these on keys TurboHUD cannot press, or on none."""
    camera = keys.get('Camera') if isinstance(keys, dict) else None
    presets = camera.get('presets') if isinstance(camera, dict) else None
    if not isinstance(presets, dict):
        return key
    digit = key.removeprefix(SHIFTED)
    cameras = {name: _names(binding) for name, binding in presets.items() if not name.startswith('SaveAs')}
    if not any(digit in names for names in cameras.values()):
        digit = next(iter(cameras.get('PresetSpecial' if digit == '0' else f'Preset{digit}', ())), None)
    if digit is None or not key.startswith(SHIFTED):
        return digit
    held = camera.get('SpectatorPreset')
    if not isinstance(held, dict):
        return SHIFTED + digit
    known = {**ALL_NAMES, **MODIFIER_NAMES}
    hold = next((known[code] for code in _codes(held) if code in known), None)
    if hold is None or hold == digit or ('shift' in hold and 'ctrl+' in digit):
        return None  # Ctrl+Shift with a key: TurboHUD's own shortcuts
    return f'{hold}+{digit}'


def label(key):
    """A key as the player reads it: 'Space', 'Ctrl+H'."""
    return '+'.join(part.capitalize() for part in key.split('+'))


class PlayerKeys:
    """The player's keys in TSU, read afresh at each question; `folder()` is TSU's data folder, or None while not
    known. TSU's own keys where they cannot be read."""

    def __init__(self, folder):
        self._folder = folder
        self._logged = {}  # what was last said of each kind of key

    def _read(self):
        """(the contents of keys.json or None, why not)."""
        try:
            folder = self._folder()
            path = keys_file(folder) if folder is not None else None
            if path is None:
                return None, 'not found'
            return json.loads(path.read_text(encoding='utf-8-sig')), None
        except (OSError, ValueError) as error:
            return None, type(error).__name__  # not the error itself: its path has the Steam ID

    def _say(self, kind, found, why):
        if self._logged.get(kind) != (found, why):
            self._logged[kind] = (found, why)
            log.info('%s: %s%s', kind, found, f" (TSU's {KEYS_FILE}: {why})" if why else '')

    def car_pairs(self):
        """The key pairs to try for the next and previous car."""
        keys, why = self._read()
        pairs = pairs_in(keys)
        self._say('keys for the next/previous car', ', '.join('/'.join(pair) for pair in pairs), why)
        return pairs

    def hud_key(self):
        """The key that hides TSU's HUD, or None (hud_key_in)."""
        keys, why = self._read()
        key = hud_key_in(keys)
        self._say("key that hides TSU's HUD", key or 'none TurboHUD can press', why)
        return key

    def camera_key(self, chosen):
        """The key to press for the camera key chosen in TurboHUD, or None (camera_key_in)."""
        keys, why = self._read()
        key = camera_key_in(keys, chosen)
        self._say(f'key for the camera on {label(chosen)}', key or 'none TurboHUD can press', why)
        return key
