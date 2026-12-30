"""The player's own images and fonts inside a layout file (the user, 2026-12-30), so that a layout given to someone looks there as
it was made. The file stays a layout file (.json): they are beside its sections under 'files', as base64 text, which a TurboHUD from
before leaves aside. What comes in is not trusted: only names without a path, only PNG and font files by their first bytes,
and none ever replaces a file of the player's. No Qt here."""

import base64
import json
from dataclasses import replace
from pathlib import Path

from turbohud.core.fonts import FONT_FILES
from turbohud.core.pictures import file_name

KEY = 'files'
IMAGES, FONTS = 'images', 'fonts'
LARGEST = 32 * 1024 * 1024  # bytes of one file
MOST = 64  # files of each kind
PNG_START = b'\x89PNG\r\n\x1a\n'
FONT_STARTS = (b'\x00\x01\x00\x00', b'OTTO', b'ttcf', b'true')


def images_of(places):
    """The image files the layout `places` {name: SectionPlace} shows, by name."""
    return sorted({place.picture.file for place in places.values() if place.picture and place.picture.file})


def families_of(places, family=''):
    """The font families `places` name, with the global font `family` for the sections without one of their own."""
    named = {family if place.family is None else place.family for place in places.values()}
    return sorted(named - {''})


def packed(images, fonts):
    """What a layout file keeps under KEY, of the files at the paths `images` and `fonts`; OSError where one cannot be read."""
    found = {}
    for kind, paths in ((IMAGES, images), (FONTS, fonts)):
        if paths:
            found[kind] = {
                Path(path).name: base64.b64encode(Path(path).read_bytes()).decode('ascii') for path in paths
            }
    return found


def _font_name(value):
    """A font file's name as taken in: never a path; '' for anything else."""
    if not isinstance(value, str) or len(value) > 200 or Path(value).suffix.lower() not in FONT_FILES:
        return ''
    return '' if any(sign in value for sign in '/\\:\0') else value


def unpacked(path):
    """({image's name: its bytes}, {font file's name: its bytes}) in the layout file at `path`; what is no such file is left out."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}, {}
    files = data.get(KEY) if isinstance(data, dict) else None
    if not isinstance(files, dict):
        return {}, {}
    result = []
    for kind, named, starts in ((IMAGES, file_name, (PNG_START,)), (FONTS, _font_name, FONT_STARTS)):
        entries = files.get(kind)
        good = {}
        for name, text in list(entries.items())[:MOST] if isinstance(entries, dict) else ():
            if not named(name) or not isinstance(text, str) or len(text) > LARGEST * 4 // 3 + 4:
                continue
            try:
                content = base64.b64decode(text, validate=True)
            except ValueError:
                continue
            if content.startswith(starts):
                good[name] = content
        result.append(good)
    return tuple(result)


def put_in(files, folder):
    """Write `files` {name: bytes} into `folder`: ({name: the name it has there}, [names that could not be written]). One that
    is there already, the same, is not written again; a different one of that name stays, the new one is "name (2)"."""
    names, failed = {}, []
    for name, content in files.items():
        try:
            target = Path(folder) / name
            number = 2
            while target.exists() and target.read_bytes() != content:
                target = Path(folder) / f'{Path(name).stem} ({number}){Path(name).suffix}'
                number += 1
            if not target.exists():
                target.write_bytes(content)
            names[name] = target.name
        except (OSError, TypeError, ValueError):  # TypeError: no folder
            failed.append(name)
    return names, failed


def with_images(places, names):
    """`places` with their images under the `names` {name in the file: name in the folder} they were put in."""
    return {
        section: replace(place, picture=replace(place.picture, file=names[place.picture.file]))
        if place.picture and place.picture.file in names
        else place
        for section, place in places.items()
    }


def in_words(size):
    """A size in bytes, as shown: '340 KB', '2.4 MB'."""
    return f'{max(round(size / 1024), 1)} KB' if size < 1024 * 1024 else f'{size / 1024 / 1024:.1f} MB'
