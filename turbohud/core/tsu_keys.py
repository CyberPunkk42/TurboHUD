"""The player's own keys in TSU, for the auto director (core.director; asked for by the user on 2026-12-20).

TSU keeps them in `keys.json` in each Steam account's folder, as Unity's key codes, two for an action (`m_key1`,
`m_key2`, each maybe with Ctrl). It names no key for the next or previous car while watching. Down and Up, which do
it with TSU's own keys, are there twice: as the menu's keys (Navigation.MenuDown, MenuUp) and as Player 1's brake and
accelerate. Which of the two the camera goes by is not known, so both are offered and the director keeps the pair
that turns the camera. The file is only read, never written. No Qt here.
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


class CarKeys:
    """Called, gives the key pairs to try for the next and previous car, read afresh; `folder()` is TSU's data
    folder, or None while not known. Down and Up where the keys cannot be read."""

    def __init__(self, folder):
        self._folder = folder
        self._logged = None

    def __call__(self):
        pairs, why = (DEFAULT_PAIR,), None
        try:
            folder = self._folder()
            path = keys_file(folder) if folder is not None else None
            if path is None:
                why = 'not found'
            else:
                pairs = pairs_in(json.loads(path.read_text(encoding='utf-8-sig')))
        except (OSError, ValueError) as error:
            why = type(error).__name__  # not the error itself: its path has the Steam ID
        said = (pairs, why)
        if said != self._logged:
            self._logged = said
            names = ', '.join(f'{after}/{before}' for after, before in pairs)
            log.info(
                'keys for the next/previous car: %s%s', names, f" (TSU's {KEYS_FILE}: {why})" if why else ''
            )
        return pairs
