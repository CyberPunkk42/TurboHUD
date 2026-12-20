"""Build TurboHUD as a ready-to-run app for this system with PyInstaller, and pack it.

    python tools/build_app.py [--version 2026.10.24[.2]] [--smoke]

Needs the packages in requirements-build.txt. PyInstaller builds only for the system it
runs on, so GitHub Actions runs this once per system (.github/workflows/build.yml). On the
Mac, build with the Python from tools/get_mac_python.sh: with Homebrew's, the app would
only start on this Mac's macOS or newer, and the build stops.

- Windows: releases/TurboHUD-<version>-windows-x64.zip, holding TurboHUD/TurboHUD.exe
- macOS:   releases/TurboHUD-<version>-macos-arm64.dmg, holding TurboHUD.app, a link to
           Applications to drag it onto, and a read-me (packaging/mac_read_me.txt)
- Linux:   releases/TurboHUD-<version>-linux-x64.tar.gz, holding TurboHUD/TurboHUD and a read-me
           (packaging/linux_read_me.txt) with the launch option for live race data; build it in
           Ubuntu 22.04 (tools/build_linux.sh) so it starts on older distros too

Each archive gets a .sha256 file next to it. --smoke then starts the built app for a few
seconds and fails if it does not quit cleanly.
"""

import argparse
import hashlib
import io
import os
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
RELEASES = ROOT / 'releases'
VERSION_FILE = ROOT / 'turbohud' / '_build.py'  # gitignored; written for the build only
NAME = 'TurboHUD'
PRESETS = ROOT / 'assets' / 'presets'  # the shipped layouts (turbohud.core.presets)
PREVIEW = ROOT / 'assets' / 'preview'  # move mode's preview race at Laguna Seca (turbohud.core.preview)
# The race winner's banner picture (the user's, 2026-11-17); only this file of assets/resources ships.
WINNER_PICTURE = ROOT / 'assets' / 'resources' / 'banner_winner.png'
# Free fonts (SIL Open Font License, Apache 2.0) with their licences, for every player (asked for by
# the user on 2026-11-29); never a font whose licence does not let it be passed on (assets/fonts/README.txt).
FONTS = ROOT / 'assets' / 'fonts'
ICON = ROOT / 'assets' / 'tsu_turbo_hud.png'  # PyInstaller turns it into .ico / .icns with Pillow
BUNDLE_ID = 'local.turbohud.TurboHUD'  # holds nothing personal: it goes out with the app
MAC_READ_ME = ROOT / 'packaging' / 'mac_read_me.txt'
LINUX_READ_ME = ROOT / 'packaging' / 'linux_read_me.txt'
READ_ME_NAME = 'Read Me First.txt'
# The players' guide, in every download next to the app (asked for by the user on 2026-11-12); a
# .txt opens with a double-click everywhere, and its Markdown reads as plain text.
QUICK_START = ROOT / 'QUICK_START.md'
QUICK_START_NAME = 'Quick Start.txt'
# The longer guide to every section, menu item, button and option (asked for by the user on 2026-11-15).
USER_GUIDE = ROOT / 'USER_GUIDE.md'
USER_GUIDE_NAME = 'User Guide.txt'
GUIDES = ((QUICK_START, QUICK_START_NAME), (USER_GUIDE, USER_GUIDE_NAME))  # in every download
# TurboHUD's licence (GPL-3.0 with the owner's credit in NOTICE.md, chosen by the user on 2026-12-05), the third-party
# notice and the licences it names, in every download: the licences of Qt and Python ask for their texts.
LICENSE = ROOT / 'LICENSE'
NOTICE = ROOT / 'NOTICE.md'
THIRD_PARTY = ROOT / 'THIRD_PARTY_NOTICES.md'
LICENSES = ROOT / 'licenses'
LEGAL = (
    (LICENSE, 'License.txt'),
    (NOTICE, 'Notice.txt'),
    (THIRD_PARTY, 'Third-Party Notices.txt'),
    *((path, f'licenses/{path.name}') for path in sorted(LICENSES.glob('*.txt'))),
)
DOWNLOAD_TEXTS = GUIDES + LEGAL  # beside the program: (file, name in the download)
# customization/display_presets with its read-me, in the zip and the tar beside the program (on the Mac
# the app's own folder is not written to: TurboHUD makes it in its settings folder).
CUSTOM_FOLDER = 'customization/display_presets'
CUSTOM_README_PATH = f'{CUSTOM_FOLDER}/README.txt'
MAC_NEWEST_MINIMUM = (15, 0)  # the build stops if the app would need a newer macOS than this
MACH_O_MAGIC = {
    b'\xcf\xfa\xed\xfe',  # 64-bit
    b'\xce\xfa\xed\xfe',  # 32-bit
    b'\xca\xfe\xba\xbe',  # universal
}
_MINOS = re.compile(r'^\s*minos\s+(\d+)\.(\d+)', re.MULTILINE)
_VERSION_MIN = re.compile(r'LC_VERSION_MIN_MACOSX\s*\n(?:\s*cmdsize.*\n)?\s*version\s+(\d+)\.(\d+)')
SMOKE_SECONDS = 3
SMOKE_TIMEOUT = 120
_VERSION = re.compile(r'dev|\d{4}\.\d{2}\.\d{2}(\.\d+)?')  # a second build of a day: .2
# The Rust reader: the Mac app starts it in TSU's CrossOver bottle, the Windows app beside TSU
# (turbohud/tsu/bottle.py). Since 2026-11-11 the Mac app ships no Windows Python for the older
# Python reader: the Rust one ran in online races on the tester's Mac.
RUST_READER = ROOT / '.buildtools' / 'reader' / 'turbohud-reader.exe'
GET_RUST = ROOT / 'tools' / 'get_rust.sh'


def parse_args(argv):
    parser = argparse.ArgumentParser(description='Build the TurboHUD app for this system.')
    parser.add_argument(
        '--version',
        default='dev',
        help='dev, or a release date like 2026.10.24, with .2 for a second build that day',
    )
    parser.add_argument('--smoke', action='store_true', help='start the built app briefly to check it')
    parser.add_argument(
        '--any-macos',
        action='store_true',
        help='Mac: build even if the app would only start on a new macOS (the build says which)',
    )
    args = parser.parse_args(argv)
    args.version = args.version.removeprefix('v')
    if not _VERSION.fullmatch(args.version):
        parser.error(f'version must be dev or YYYY.MM.DD[.N]: {args.version}')
    return args


def platform_tag(system=sys.platform, machine=None):
    """'windows-x64', 'macos-arm64', 'linux-x64' and so on."""
    machine = (machine or platform.machine()).lower()
    cpu = {'amd64': 'x64', 'x86_64': 'x64', 'arm64': 'arm64', 'aarch64': 'arm64'}.get(machine, machine)
    name = {'win32': 'windows', 'darwin': 'macos'}.get(
        system, 'linux' if system.startswith('linux') else system
    )
    return f'{name}-{cpu}'


def archive_name(version, tag):
    extension = '.tar.gz' if tag.startswith('linux') else '.dmg' if tag.startswith('macos') else '.zip'
    return f'{NAME}-{version}-{tag}{extension}'


def sdl_library():
    """SDL's library file in the installed pysdl2-dll, as turbohud/tsu/rumble.py finds it."""
    sys.path.insert(0, str(ROOT))
    try:
        from turbohud.tsu.rumble import library_path
    finally:
        sys.path.remove(str(ROOT))
    return library_path()


def pyinstaller_args(system=sys.platform):
    library = sdl_library()
    args = [
        str(ROOT / 'launch_turbohud.py'),
        '--name', NAME,
        '--windowed',
        '--noconfirm',
        '--clean',
        '--distpath', str(BUILD / 'dist'),
        '--workpath', str(BUILD / 'work'),
        '--specpath', str(BUILD),
        '--paths', str(ROOT),
        '--exclude-module', 'tkinter',
        '--icon', str(ICON),
        '--add-data', f'{ICON}:assets',  # for the tray and window icon at runtime
        '--add-data', f'{PRESETS}:assets/presets',  # the shipped layouts, one per screen size
        '--add-data', f'{PREVIEW}:assets/preview',  # move mode's preview race
        '--add-data', f'{WINNER_PICTURE}:assets/resources',  # the race winner's banner
        '--add-data', f'{FONTS}:assets/fonts',  # the shipped fonts and their licences
    ]  # fmt: skip
    if library is not None:  # the controller's rumble; nothing else of its package
        args += ['--add-binary', f'{library}:sdl']
    if system == 'win32':
        if RUST_READER.exists():
            args += ['--add-data', f'{RUST_READER}:reader']  # read beside TSU (turbohud/tsu/bottle.py)
        else:
            print(f'warning: no Rust reader at {RUST_READER}: the app reads TSU in Python (slower)')
    if system == 'darwin':
        args += ['--osx-bundle-identifier', BUNDLE_ID]
        args += ['--add-data', f'{RUST_READER}:reader']
    return args


def minimum_in(build_text):
    """The newest macOS a program asks for in `vtool -show-build` text, as (major, minor),
    or None. A universal program lists each of its parts."""
    # Not any line called version: the tools that made the program list theirs too.
    found = _MINOS.findall(build_text) + _VERSION_MIN.findall(build_text)
    return max(((int(major), int(minor)) for major, minor in found), default=None)


def mac_programs(app):
    """The programs and libraries inside `app`: everything in Mach-O format."""
    for path in sorted(app.rglob('*')):
        if path.is_file() and not path.is_symlink():
            with path.open('rb') as file:
                if file.read(4) in MACH_O_MAGIC:
                    yield path


def mac_minimum(app):
    """(the oldest macOS on which all of `app` can start, as (major, minor), the program
    that asks for it)."""
    newest, program = (0, 0), None
    for path in mac_programs(app):
        text = subprocess.run(
            ['vtool', '-show-build', str(path)], capture_output=True, text=True, check=False
        ).stdout
        minimum = minimum_in(text)
        if minimum is not None and minimum > newest:
            newest, program = minimum, path
    return newest, program


def check_mac_minimum(minimum, program, most=MAC_NEWEST_MINIMUM):
    """Stop the build if the app would not start on the macOS versions it is meant for."""
    if minimum > most:
        raise SystemExit(
            f'{program} needs macOS {minimum[0]}.{minimum[1]}, newer than the '
            f'{most[0]}.{most[1]} allowed: build with the Python from tools/get_mac_python.sh'
        )


def mark_mac_app(app, version, minimum=None):
    """An accessory app (no Dock icon, LSUIElement) with its version and the macOS it needs,
    signed again ad hoc because changing Info.plist breaks PyInstaller's signature."""
    info_path = app / 'Contents' / 'Info.plist'
    with info_path.open('rb') as file:
        info = plistlib.load(file)
    info['LSUIElement'] = True
    if minimum is not None:
        info['LSMinimumSystemVersion'] = f'{minimum[0]}.{minimum[1]}'
    if version != 'dev':
        info['CFBundleShortVersionString'] = version
        info['CFBundleVersion'] = version
    with info_path.open('wb') as file:
        plistlib.dump(info, file)
    subprocess.run(['codesign', '--force', '--deep', '--sign', '-', str(app)], check=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], check=True)


def pack_dmg(app, archive, minimum):
    """A disk image that opens on the app, a link to Applications and the read-me."""
    read_me = MAC_READ_ME.read_text(encoding='utf-8').replace('{minimum}', f'{minimum[0]}.{minimum[1]}')
    with tempfile.TemporaryDirectory() as folder:
        stage = Path(folder)
        subprocess.run(['ditto', str(app), str(stage / app.name)], check=True)  # keeps links and signature
        (stage / 'Applications').symlink_to('/Applications')
        (stage / READ_ME_NAME).write_text(read_me, encoding='utf-8')
        for text, name in DOWNLOAD_TEXTS:
            (stage / name).parent.mkdir(parents=True, exist_ok=True)
            (stage / name).write_bytes(text.read_bytes())
        subprocess.run(
            ['hdiutil', 'create', '-quiet', '-volname', NAME, '-srcfolder', str(stage), '-ov']
            + ['-format', 'UDZO', str(archive)],
            check=True,
        )


def custom_readme():
    """The read-me of customization/display_presets, as TurboHUD itself writes it (UTF-8)."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from turbohud.core.presets import CUSTOM_README_TEXT

    return CUSTOM_README_TEXT.encode('utf-8')


def default_layouts():
    """[(file, its name in customization/display_presets)] for TurboHUD's own layouts
    (assets/presets), in the zip and the tar beside the program (asked for by the user on
    2026-11-15). The Mac app writes them into its settings folder at its start (presets.default_files)."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from turbohud.core.presets import default_name, load_file

    found = []
    for path in sorted(PRESETS.glob('*.json')):
        preset = load_file(path)
        if preset is None:
            raise SystemExit(f'not a layout file: {path}')
        found.append((path, default_name(preset[0])))
    return found


def _not_customization(info):
    """tarfile's filter: leaves out a customization folder left in dist (pack writes its own)."""
    return None if info.name.startswith(f'{NAME}/customization/') else info


def pack(dist, archive, system=sys.platform, minimum=(0, 0)):
    archive.parent.mkdir(parents=True, exist_ok=True)
    archive.unlink(missing_ok=True)
    if system == 'darwin':
        pack_dmg(dist / f'{NAME}.app', archive, minimum)
    elif archive.name.endswith('.tar.gz'):
        with tarfile.open(archive, 'w:gz') as tar:
            tar.add(dist / NAME, arcname=NAME, filter=_not_customization)
            for text, name in DOWNLOAD_TEXTS:
                tar.add(text, arcname=f'{NAME}/{name}')
            tar.add(LINUX_READ_ME, arcname=f'{NAME}/{READ_ME_NAME}')
            readme = tarfile.TarInfo(f'{NAME}/{CUSTOM_README_PATH}')
            text = custom_readme()
            readme.size = len(text)
            readme.mode = 0o644
            tar.addfile(readme, io.BytesIO(text))
            for layout, name in default_layouts():
                tar.add(layout, arcname=f'{NAME}/{CUSTOM_FOLDER}/{name}')
    else:
        folder = dist / NAME
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for path in sorted(folder.rglob('*')):
                if path.relative_to(folder).parts[0] == 'customization':
                    continue  # pack writes its own (a smoke run of an older build may have left one)
                zip_file.write(path, Path(NAME) / path.relative_to(folder))
            for text, name in DOWNLOAD_TEXTS:
                zip_file.write(text, Path(NAME) / name)
            # The folder for one's own layouts, beside the program (turbohud.core.presets).
            zip_file.writestr(f'{NAME}/{CUSTOM_README_PATH}', custom_readme())
            for layout, name in default_layouts():
                zip_file.write(layout, f'{NAME}/{CUSTOM_FOLDER}/{name}')
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_name(archive.name + '.sha256').write_text(f'{digest}  {archive.name}\n', encoding='utf-8')
    return digest


def executable(dist, system=sys.platform):
    if system == 'darwin':
        return dist / f'{NAME}.app' / 'Contents' / 'MacOS' / NAME
    return dist / NAME / (f'{NAME}.exe' if system == 'win32' else NAME)


def smoke_env(environ, folder, system=sys.platform):
    """The environment for the smoke test: TurboHUD's settings and command socket in `folder`, so
    the built app neither touches the player's settings nor finds a TurboHUD that is running (it
    would only tell that one and quit, a pass without having started: one TurboHUD at a time since
    2026-11-13)."""
    env = dict(environ)
    folder = str(folder)
    if system == 'win32':
        env['APPDATA'] = folder
    elif system == 'darwin':
        env['HOME'] = folder
    else:
        env['XDG_CONFIG_HOME'] = folder
    env['XDG_RUNTIME_DIR'] = folder  # macOS and Linux: the command socket's folder
    if system.startswith('linux') and not env.get('DISPLAY') and not env.get('WAYLAND_DISPLAY'):
        env['QT_QPA_PLATFORM'] = 'offscreen'
    return env


def smoke_log(folder, system=sys.platform):
    """turbohud.log as the smoke test's run writes it (smoke_env)."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from turbohud.core.settings import settings_dir

    env = smoke_env({}, folder, system)
    return settings_dir(system, env, home=env.get('HOME', folder)) / 'turbohud.log'


def smoke(program):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        result = subprocess.run(
            [str(program), '--seconds', str(SMOKE_SECONDS)],
            env=smoke_env(os.environ, folder),
            timeout=SMOKE_TIMEOUT,
            check=False,
        )
        if result.returncode != 0:
            raise SystemExit(f'smoke test failed: the app quit with {result.returncode}')
        log = smoke_log(folder)
        text = log.read_text(encoding='utf-8', errors='replace') if log.is_file() else ''
        if 'done' not in text.split():
            raise SystemExit(f'smoke test failed: the app quit without running (no "done" in {log.name})')
    print('smoke test passed')


def missing_requirements(requirements=ROOT / 'requirements.txt'):
    """The packages in `requirements` this Python cannot import: a build would leave them out
    without a word (seen 2026-11-11: an app without texture2ddecoder, so without the game's flags)."""
    import importlib.util

    missing = []
    for line in requirements.read_text(encoding='utf-8').splitlines():
        name = line.split('#')[0].split('==')[0].strip()
        if not name or name.startswith('-'):
            continue
        module = IMPORT_NAMES.get(name, name.replace('-', '_'))
        if importlib.util.find_spec(module) is None:
            missing.append(name)
    return missing


IMPORT_NAMES = {
    'PySide6-Essentials': 'PySide6',
    'pysdl2-dll': 'sdl2dll',
}  # a package whose module has another name


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    missing = missing_requirements()
    if missing:
        sys.exit(f'not installed: {", ".join(missing)} (pip install -r requirements-build.txt)')
    import PyInstaller.__main__

    if sys.platform == 'darwin':
        subprocess.run(['sh', str(GET_RUST)], check=True)  # sets up Rust if needed, builds the reader
    VERSION_FILE.write_text(f'VERSION = {args.version!r}\n', encoding='utf-8')
    try:
        PyInstaller.__main__.run(pyinstaller_args())
    finally:
        VERSION_FILE.unlink(missing_ok=True)
    dist = BUILD / 'dist'
    minimum = (0, 0)
    if sys.platform == 'darwin':
        minimum, program = mac_minimum(dist / f'{NAME}.app')
        if not args.any_macos:
            check_mac_minimum(minimum, program)
        print(f'the app needs macOS {minimum[0]}.{minimum[1]}, because of {program.name}')
        mark_mac_app(dist / f'{NAME}.app', args.version, minimum)
    archive = RELEASES / archive_name(args.version, platform_tag())
    digest = pack(dist, archive, minimum=minimum)
    size = archive.stat().st_size / 1e6
    print(f'{archive.relative_to(ROOT)}: {size:.1f} MB, sha256 {digest}')
    if args.smoke:
        smoke(executable(dist))
    shutil.rmtree(BUILD / 'work', ignore_errors=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
