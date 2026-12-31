"""The player's own images (a player's wish, passed on by the user on 2026-12-30): PNG files in customization/images, shown at a
place of the screen in an event, in front of the sections or behind them. Each is a section of its own ('image1' to 'image8',
hud.IMAGE_SECTIONS), so that it is dragged, sized, grouped and undone as any other; which file it shows, and how, is kept with its
place (SectionPlace.picture), so each layout has its own. A section without a file is free: nowhere to be seen. No Qt here."""

from dataclasses import dataclass, replace
from pathlib import Path

from turbohud.core.fonts import copied_in

IMAGES_FOLDER = 'images'
IMAGE_FILES = ('.png',)
README = 'README.txt'
README_TEXT = """TurboHUD images

The PNG files here can be shown over TSU: a background for a part of the HUD, a logo, a mark of
your own. Open TurboHUD's full menu (Ctrl+Shift+L) and its page Images: "Add image..." copies a
file here and shows it. A file you put here by hand is in the list "Show from folder..." there.
Delete a file here to be rid of it.

Export... asks whether the images go into the layout file; Import... puts those of a file here.
"""
NAME_MOST = 200  # letters of a file's name that are kept
OPACITIES = (5, 100)  # percent
SHOWN_AT_MOST = 0.5  # of the screen's width and height: how large an image is at first


@dataclass(frozen=True)
class Picture:
    """What an image section shows."""

    file: str = ''  # its name in customization/images; '': none, the section is free
    behind: bool = False  # behind the other sections, else in front of them
    opacity: int = 100
    keep_shape: bool = True  # as large as its box allows; else stretched to all of it


NONE = Picture()


def file_name(value):
    """A file's name as kept: never a path, which could lead out of the folder; '' for anything else."""
    if not isinstance(value, str) or len(value) > NAME_MOST or Path(value).suffix.lower() not in IMAGE_FILES:
        return ''
    return '' if any(sign in value for sign in '/\\:\0') else value


def picture_data(picture):
    """`picture` for a file."""
    return {
        'file': picture.file,
        'behind': picture.behind,
        'opacity': picture.opacity,
        'keep_shape': picture.keep_shape,
    }


def picture_value(data):
    """A Picture from a file; None where there is none, or it has no good file name."""
    if not isinstance(data, dict) or not file_name(data.get('file')):
        return None
    opacity = data.get('opacity')
    whole = isinstance(opacity, int) and not isinstance(opacity, bool)
    return Picture(
        data['file'],
        data.get('behind') is True,
        min(max(opacity, OPACITIES[0]), OPACITIES[1]) if whole else 100,
        data.get('keep_shape') is not False,
    )


def title_of(picture, label):
    """What the menus call an image section: its file's name without .png, or `label` while it has none."""
    return Path(picture.file).stem if picture.file else label


def images_folder(presets_folder):
    """customization/images: beside `presets_folder` (presets.custom_folder)."""
    return Path(presets_folder).parent / IMAGES_FOLDER


def ready_images_folder(folder):
    """Make `folder` with its read-me where missing; the folder, or None where it cannot be made."""
    try:
        Path(folder).mkdir(parents=True, exist_ok=True)
        readme = Path(folder) / README
        if not readme.exists():
            readme.write_text(README_TEXT, encoding='utf-8')
    except OSError:
        return None
    return Path(folder)


def image_names(folder):
    """The names of the images in `folder`, in order; none where it is missing or cannot be read."""
    try:
        found = [p.name for p in Path(folder).iterdir() if p.is_file() and file_name(p.name)]
    except (OSError, TypeError):
        return []
    return sorted(found, key=str.lower)


def add_image_file(source, folder):
    """Copy the image `source` into `folder` (fonts.copied_in): the copy's path, or None."""
    return copied_in(source, folder, IMAGE_FILES)


def used_in(layouts):
    """{image file: the names of the layouts that show it}, from `layouts` ((name, {name: SectionPlace}), ...), each name once."""
    found = {}
    for label, places in layouts:
        for place in places.values():
            if place.picture and place.picture.file and label not in found.setdefault(place.picture.file, []):
                found[place.picture.file].append(label)
    return found


def without_images(places, files):
    """The layout `places` {name: SectionPlace} with the image `files` taken out: their sections are free again."""
    return {
        name: replace(place, picture=None, visible=False, group='')
        if place.picture and place.picture.file in files
        else place
        for name, place in places.items()
    }


def first_box(size, screen):
    """Where an image of `size` (width, height) goes first: in the middle of `screen`, as large as it is, but no larger than
    SHOWN_AT_MOST of the screen."""
    x, y, across, down = screen
    width, height = max(size[0], 1), max(size[1], 1)
    scale = min(across * SHOWN_AT_MOST / width, down * SHOWN_AT_MOST / height, 1.0)
    width, height = max(round(width * scale), 20), max(round(height * scale), 20)
    return x + (across - width) // 2, y + (down - height) // 2, width, height


def back_in_place(order, behind):
    """Whether of the windows `order` (the foremost first) those of `behind` lie behind all the others."""
    return not behind or set(order[-len(behind) :]) == set(behind)
