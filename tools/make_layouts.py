"""Make the shipped layouts and starting presets from the user's own (asked for by the user on
2026-11-20): one layout file made in move mode (Export..., customization/display_presets) becomes
assets/presets' layout for its screen size and, fitted with presets.fit_layout, for every other size
TurboHUD ships (presets.SCREENS); the presets in a settings file become assets/presets/starting, one
file for each of those sizes (presets.starting_name), which a first start takes for the player's screen
or fits from the nearest. A layout designed by hand for another size (the design screen's Save
design...) is shipped as it is, instead of a fitted one.

The starting presets for the other sizes are fitted and then checked in TurboHUD itself (asked for by
the user on 2026-12-10): each runs in move mode on an off-screen screen of that size, as a new player
has it (the default options, the preset's HUD style and font), and where the boxes the app gives the
sections overlap and did not in the preset as made, the sections are moved apart (presets.spread_out)
and checked again. --pictures saves what each looked like.

    py -3 tools/make_layouts.py LAYOUT.json [--settings SETTINGS.json [--pictures FOLDER] [--starting-only]]
        [--designed SIZE.json ...]

(macOS, Linux: .buildtools/venv/bin/python.) The presets must have been saved on a screen of the
layout's size at the top left (0, 0), as the user's are. Only the places, sizes, options, names and
Load by itself choices are written: nothing personal. The files are written with CRLF, as the
shipped layouts always were.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
if sys.platform == 'win32':  # offscreen finds no fonts there without this
    os.environ.setdefault('QT_QPA_FONTDIR', os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts'))

SHIPPED = ROOT / 'assets' / 'presets'


def write(path, data, how=''):
    """`data` as JSON with CRLF line endings, whole or not at all."""
    text = json.dumps(data, indent=2, ensure_ascii=False) + '\n'
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_bytes(text.replace('\n', '\r\n').encode('utf-8'))
    temporary.replace(path)
    print(f'written: {path.relative_to(ROOT)}' + (f' ({how})' if how else ''))


MEASURE_FLAG = '--measure'  # the child run: TurboHUD started with a settings file, its boxes written out
MEASURE_WAIT = 5000  # ms in move mode before the boxes are read: the sections fitted to their content
MEASURE_ROUNDS = 3  # runs in the app and moves apart at most for each preset and size


def measure_main(argv):
    """In a child process (MEASURE_FLAG OUT [PICTURE]): TurboHUD in move mode with the settings file in the
    APPDATA (XDG_CONFIG_HOME) the parent made, on its off-screen screen; once its sections have their boxes,
    {name: [x, y, width, height]} of the shown ones written to OUT, and a picture of them to PICTURE."""
    from PySide6.QtCore import QTimer
    from PySide6.QtGui import QColor, QImage, QPainter
    from PySide6.QtWidgets import QApplication

    from turbohud import app as turbohud_app
    from turbohud.core import presets
    from turbohud.overlay import window as section_windows

    out, picture = argv[0], (argv[1] if len(argv) > 1 else '')
    presets.custom_for = lambda size, folder: None  # never a layout file of one's own beside the program
    windows = []
    made = section_windows.SectionWindow.__init__

    def noted(self, *args, **kwargs):
        made(self, *args, **kwargs)
        windows.append(self)

    section_windows.SectionWindow.__init__ = noted

    def read():
        boxes = {}
        screen = QApplication.primaryScreen().geometry()
        image = QImage(screen.width(), screen.height(), QImage.Format_ARGB32)
        image.fill(QColor('#3a4048'))
        painter = QPainter(image)
        for window in windows:
            if window.isVisible() and window.wanted:
                box = window.geometry()
                boxes[window.section.name] = [box.x(), box.y(), box.width(), box.height()]
                painter.drawImage(box.topLeft(), window.grab().toImage())
        painter.end()
        Path(out).write_text(json.dumps(boxes), encoding='utf-8')
        if picture:
            image.save(picture)

    QTimer.singleShot(0, lambda: QTimer.singleShot(MEASURE_WAIT, read))
    return turbohud_app.main(['--move', '--seconds', str(MEASURE_WAIT / 1000 + 2)])


def in_app(places, size, number, owner, picture=None):
    """{name: [x, y, width, height]} of the shown sections of `places` (a preset on a screen of `size`) as
    TurboHUD gives them boxes there: run in a child process (measure_main) as a new player has it, with
    preset `number`'s style and font from the `owner`'s settings; a picture of it to `picture`."""
    from turbohud.core import settings as settings_file

    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        style = owner.preset_styles.get(number) or owner.hud_style
        family = owner.preset_fonts.get(number, '')
        settings = replace(
            settings_file.Settings(),
            sections=places,
            hud_style=style,
            font_family=family,
            font_size=owner.font_size,
            presets={number: places},  # not the starting presets: this layout
            preset_styles={number: style},
            preset_fonts={number: family},
            layout_version=settings_file.LAYOUT_VERSION,
        )
        (folder / 'TurboHUD').mkdir()
        settings_file.save_settings(folder / 'TurboHUD' / settings_file.SETTINGS_FILE, settings)
        screen = {'name': 'measured', 'x': 0, 'y': 0, 'width': size[0], 'height': size[1]}
        (folder / 'screen.json').write_text(json.dumps({'screens': [{**screen, 'logicalDpi': 96, 'dpr': 1}]}))
        env = {
            **os.environ,
            # The file named from the folder it runs in: a drive's colon would end Qt's platform option.
            'QT_QPA_PLATFORM': 'offscreen:configfile=screen.json',
            'APPDATA': str(folder),
            'LOCALAPPDATA': str(folder),
            'XDG_CONFIG_HOME': str(folder),
            'XDG_RUNTIME_DIR': str(folder),
            'USERNAME': 'turbohud-layouts',  # its own control pipe, not a running TurboHUD's
            'USERDOMAIN': 'turbohud-layouts',
        }
        out = folder / 'boxes.json'
        command = [sys.executable, '-B', str(Path(__file__).resolve()), MEASURE_FLAG, str(out)]
        subprocess.run([*command, *([str(picture)] if picture else [])], cwd=folder, env=env, check=True)
        return json.loads(out.read_text(encoding='utf-8'))


def with_boxes(places, boxes):
    """`places` with the boxes in `boxes` {name: [x, y, width, height]}."""
    return {
        name: replace(place, x=boxes[name][0], y=boxes[name][1], width=boxes[name][2], height=boxes[name][3])
        if name in boxes
        else place
        for name, place in places.items()
    }


def checked_in_app(places, made, size, number, owner, picture=None):
    """`places` (preset `number` fitted to `size` from `made`, as the app has it at its own size) with the boxes
    TurboHUD gives them on that screen, moved apart where they overlap and did not in `made`, until none does or
    MEASURE_ROUNDS runs; (places, the overlaps left)."""
    from turbohud.core import presets

    shown = {n: (p.x, p.y, p.width, p.height) for n, p in made.items() if p.visible}
    allowed = presets._overlaps(shown)
    left = set()
    for _round in range(MEASURE_ROUNDS):
        places = with_boxes(places, in_app(places, size, number, owner, picture))
        left = presets._overlaps({n: (p.x, p.y, p.width, p.height) for n, p in places.items() if p.visible})
        left -= allowed
        if not left:
            break
        places = presets.spread_out(places, made, size)
    return places, left


def starting_presets(settings, size, sections, pictures=None):
    """{screen size: starting presets file's data} from `settings`' presets made on a screen of `size`: as
    they are for it, fitted and checked in the app (checked_in_app) for every other size TurboHUD ships."""
    from turbohud.core import presets
    from turbohud.hud.painter import text_ink, text_width

    made = {
        n: presets.on_screen(presets.kept_sections(kept, sections), size)
        for n, kept in settings.presets.items()
    }
    as_shown = {}  # each preset as the app shows it at its own size: what the others keep apart
    for number, places in made.items():
        picture = Path(pictures) / f'preset-{number}-{size[0]}x{size[1]}.png' if pictures else None
        as_shown[number] = with_boxes(places, in_app(places, size, number, settings, picture))
    files = {}
    for target in presets.SCREENS:
        kept = {}
        for number, places in made.items():
            if tuple(target) == tuple(size):
                kept[number] = places
                continue
            fitted = presets.fit_layout(places, size, target, sections, text_width, text_ink)
            name = f'preset-{number}-{target[0]}x{target[1]}.png'
            picture = Path(pictures) / name if pictures else None
            kept[number], left = checked_in_app(fitted, as_shown[number], target, number, settings, picture)
            note = (
                f', still overlapping: {", ".join("/".join(pair) for pair in sorted(left))}' if left else ''
            )
            print(f'preset {number} at {target[0]}x{target[1]}: checked in the app{note}')
        files[tuple(target)] = presets.starting_data(
            kept,
            target,
            settings.font_size,
            settings.preset_names,
            settings.auto_presets,
            settings.preset_styles,
            settings.preset_fonts,
        )
    return files


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.split('. ')[0])
    parser.add_argument('layout', help='the layout every size without a designed one is fitted from')
    parser.add_argument('--settings', help="the settings file whose presets become the starting presets")
    parser.add_argument(
        '--designed', nargs='*', default=[], help='layouts designed for other sizes, shipped as they are'
    )
    parser.add_argument(
        '--pictures', help='a folder for pictures of the starting presets as checked in the app'
    )
    parser.add_argument(
        '--starting-only',
        action='store_true',
        help="only the starting presets: the shipped layouts as they are (LAYOUT gives the presets' screen size)",
    )
    args = parser.parse_args(argv)
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])  # noqa: F841 (text is measured through Qt)
    from turbohud.core import presets
    from turbohud.core.hud import RACE_SECTIONS, common_font
    from turbohud.core.settings import load_settings
    from turbohud.hud.painter import text_ink, text_width

    sections = {section.name: section for section in RACE_SECTIONS}
    made = {}  # screen size -> places, as designed
    for path in [args.layout, *args.designed]:
        found = presets.load_file(path)
        if found is None:
            print(f'not a TurboHUD layout: {path}')
            return 1
        if tuple(found[0]) not in presets.SCREENS:
            print(f'{path}: {found[0][0]}x{found[0][1]} is not a size TurboHUD ships')
            return 1
        missing = set(sections) - set(found[1])
        if missing and not args.starting_only:  # then only its size is taken
            print(f'{path}: without {", ".join(sorted(missing))} (made before those sections?)')
            return 1
        made[tuple(found[0])] = presets.kept_sections(found[1], sections)
    size = tuple(presets.load_file(args.layout)[0])
    places = made[size]
    for target in () if args.starting_only else presets.SCREENS:
        laid = made.get(tuple(target))
        how = 'as designed'
        if laid is None:
            laid = presets.fit_layout(places, size, target, sections, text_width, text_ink)
            how = f'fitted from {size[0]}x{size[1]}'
        font = common_font([p.font for p in laid.values() if p.font is not None])  # only where one has none
        write(SHIPPED / presets.file_name(target), presets.preset_data(laid, target, font), how)
    if args.settings is None:
        return 0
    settings = load_settings(Path(args.settings))
    if not settings.presets:
        print(f'no presets in {args.settings}')
        return 1
    for number, kept in settings.presets.items():
        outside = [
            n
            for n, p in kept.items()
            if p.visible and (p.x < 0 or p.y < 0 or p.x + p.width > size[0] or p.y + p.height > size[1])
        ]  # a hidden one is put on the screen (presets.on_screen in starting_presets)
        if outside:
            print(f'preset {number}: {", ".join(outside)} not on a {size[0]}x{size[1]} screen at (0, 0)')
            return 1
    if args.pictures:
        Path(args.pictures).mkdir(parents=True, exist_ok=True)
    folder = SHIPPED / presets.STARTING_FOLDER
    folder.mkdir(exist_ok=True)
    for old in folder.glob('*.json'):
        old.unlink()  # a size no longer shipped, or the one file of before
    for target, data in starting_presets(settings, size, sections, args.pictures).items():
        write(folder / presets.starting_name(target), data, 'the starting presets')
    return 0


if __name__ == '__main__':
    if sys.argv[1:2] == [MEASURE_FLAG]:
        sys.exit(measure_main(sys.argv[2:]))
    sys.exit(main(sys.argv[1:]))
