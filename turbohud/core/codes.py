"""Three-letter driver codes, as Formula 1 shows them ("VER", "HAM"), for the Standings (asked for by the user on
2026-12-10, as their post-race report TurboMetrics makes them: its src/codes.rs, the same rules). Worked out from
each driver's name, unique among the drivers of the race, the user's own codes first: TurboMetrics' list
`driver_codes.txt` (one driver a line, the code first), read only, never written. Not in the repository: it names
the drivers."""

import logging
import os
import unicodedata
from pathlib import Path

log = logging.getLogger(__name__)

FILE = 'driver_codes.txt'  # TurboMetrics' list, in its folder (turbometrics_folder)
TURBOMETRICS = 'TurboMetrics'  # its folder's name in Documents
UNKNOWN = '???'

_PLAIN = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
_SPECIAL = {'Æ': 'AE', 'Œ': 'OE', 'ß': 'SS', 'ẞ': 'SS', 'Ø': 'O', 'Đ': 'D', 'Ð': 'D', 'Ł': 'L'}
_DIGITS = {'0': 'O', '1': 'I', '3': 'E', '4': 'A', '5': 'S', '7': 'T', '8': 'B'}  # as in "R0cket88"
_VOWELS = frozenset('AEIOUY')


def _fold(char):
    """A letter in capitals without its accent ('é' gives 'E', 'ß' 'SS'); a digit inside a word as the letter it
    stands for; anything else nothing."""
    if char in _SPECIAL:
        return _SPECIAL[char]
    upper = char.upper()
    if upper in _SPECIAL:
        return _SPECIAL[upper]
    if char in _DIGITS:
        return _DIGITS[char]
    base = unicodedata.normalize('NFD', upper[:1])[:1]
    return base if base in _PLAIN else ''


def _core(name):
    """The name without what is not the name: text in brackets ('(she/her)') and an email's domain, unless nothing
    would be left."""
    out, depth = [], 0
    for char in name:
        if char in '([{':
            depth += 1
        elif char in ')]}':
            depth = max(depth - 1, 0)
        elif depth == 0:
            out.append(char)
    kept = ''.join(out).partition('@')[0]
    return kept if any(c.isalpha() for c in kept) else name


def _words(name):
    """The name's words in plain capitals, split at anything not a letter or digit; words of digits only left out."""
    found, word = [], []
    for char in _core(name) + ' ':
        if char.isalnum():
            word.append(char)
            continue
        if word and any(c.isalpha() for c in word):
            folded = ''.join(_fold(c) for c in word)
            if folded:
                found.append(folded)
        word = []
    return found


def candidates(name):
    """The codes a name may have, the best first: F1's way, the first three letters of the surname (the last word of
    three letters or more) or of a one-word name; then the first name's initial with the surname's first two; then
    the first letter with two later ones, consonants first; then the letters there are, padded and numbered."""
    words = _words(name or '')
    surname = next((i for i in range(len(words) - 1, -1, -1) if len(words[i]) >= 3), None)
    base = words[surname] if surname is not None else ''.join(words)
    out = []

    def push(code):
        if len(code) == 3 and code not in out:
            out.append(code)

    if len(base) >= 3:
        push(base[:3])
    if surname:  # a first name before it
        push(words[0][0] + words[surname][:2])
    if base:
        first, rest = base[0], base[1:]
        for wanted in (2, 1, 0):  # two later letters in order: both consonants first, then one, then any
            for i, a in enumerate(rest):
                for b in rest[i + 1 :]:
                    if (a not in _VOWELS) + (b not in _VOWELS) >= wanted:
                        push(first + a + b)
    stem = (base + 'XXX')[:2]
    push(stem + (base[2] if len(base) > 2 else 'X'))
    for n in range(1, 10):
        push(f'{stem}{n}')
    return out


def parse_list(text):
    """The user's own codes from a driver_codes.txt: [(code, name)], one driver a line, the code first; '#' starts a
    comment; a code is three letters or digits, kept in capitals."""
    found = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split(None, 1)  # at the first space or tab
        if len(parts) < 2:
            continue
        code, name = parts[0], parts[1].strip()
        if len(code) == 3 and code.isalnum() and name:
            found.append((code.upper(), name))
    return found


def assign(names, fixed=()):
    """{name: code} for `names`, no two codes the same: the user's own first (`fixed` [(code, name)], the name as
    written, case aside), then each other name's best candidate not taken; names whose best code is theirs alone
    choose first, the others in alphabetical order, so the result does not hang on the order."""

    def key(name):
        return name.strip().lower()

    own = {
        key(name): code for code, name in fixed
    }  # a name listed twice: its last code, as TurboMetrics reads it
    code_of, taken, unique, original = {}, set(), [], {}
    for name in names:
        k = key(name)
        original.setdefault(k, name)
        if k in code_of or k in unique:
            continue
        code = own.get(k)
        if code is not None and code not in taken:
            taken.add(code)
            code_of[k] = code
        else:
            unique.append(k)
    wants = {k: candidates(original[k]) for k in unique}
    firsts = {}
    for k in unique:
        firsts[wants[k][0]] = firsts.get(wants[k][0], 0) + 1
    alone = sorted(k for k in unique if firsts[wants[k][0]] == 1)
    others = sorted(k for k in unique if firsts[wants[k][0]] > 1)
    for k in alone + others:
        code = next((c for c in wants[k] if c not in taken), UNKNOWN)
        taken.add(code)
        code_of[k] = code
    return {name: code_of.get(key(name), UNKNOWN) for name in names}


def turbometrics_folder(documents):
    """TurboMetrics' own folder, as it finds it: TURBOMETRICS_FOLDER where set, else TurboMetrics in `documents`
    (the user's Documents folder); None without either."""
    set_to = os.environ.get('TURBOMETRICS_FOLDER')
    if set_to:
        return Path(set_to)
    return Path(documents) / TURBOMETRICS if documents else None


class DriverCodes:
    """Each driver's code in the race in view (codes), from their names and the user's list at `path` (TurboMetrics'
    driver_codes.txt; None or missing: none of their own). The list is read again when it changes; the codes are
    worked out again only when the drivers do."""

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self._stamp = None  # the list's modification time when last read
        self._fixed = []
        self._names = None
        self._codes = {}

    def _read(self):
        try:
            stamp = self.path.stat().st_mtime if self.path else None
        except OSError:
            stamp = None
        if stamp == self._stamp:
            return False
        self._stamp = stamp
        try:
            self._fixed = parse_list(self.path.read_text(encoding='utf-8')) if stamp is not None else []
        except (OSError, UnicodeDecodeError) as error:
            log.info('driver codes: %s not read (%s)', self.path, error)
            self._fixed = []
        log.info('driver codes: %d of the user\'s own from %s', len(self._fixed), self.path)
        return True

    def codes(self, names):
        """{name: code} for every driver in `names`."""
        names = tuple(sorted({name for name in names if name}))
        if self._read() or names != self._names:
            self._names = names
            self._codes = assign(names, self._fixed)
        return self._codes
