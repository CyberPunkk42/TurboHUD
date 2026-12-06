"""Starting TSU with TurboHUD, for Start TSU with TurboHUD (asked for by the user on 2026-12-06: one
click starts both, as some players' own copies of TurboHUD did with a batch file). TurboHUD asks
Steam to start the game, as the Play button does: it changes nothing of Steam's or the game's.

    Windows, Linux  the link steam://rungameid/1478340, which the system hands to Steam
    macOS           TSU runs in a CrossOver bottle: that bottle's Steam, through CrossOver's wine

TSU already running (TurboHUD closed and started again during a session) is not started again: the user,
2026-12-06, saw Steam asked a second time (`tsu_running`).

No Qt here: the app passes how to open a link.
"""

import logging
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)

STEAM_APP_ID = 1478340  # Turbo Sliders Unlimited on Steam
STEAM_LINK = f'steam://rungameid/{STEAM_APP_ID}'
BOTTLE_STEAM = Path('drive_c') / 'Program Files (x86)' / 'Steam'
MANIFEST = f'appmanifest_{STEAM_APP_ID}.acf'  # Steam's note of an installed game


def tsu_bottle(home):
    """The CrossOver bottle (its name) whose Steam has TSU installed, or None. With several, the
    first by name: a player rarely has TSU in two."""
    from turbohud.tsu.bottle import BOTTLES

    try:
        bottles = sorted(path for path in (Path(home) / BOTTLES).iterdir() if path.is_dir())
    except OSError:
        return None
    for bottle in bottles:
        steam = bottle / BOTTLE_STEAM
        if (steam / 'steamapps' / MANIFEST).exists() or _in_a_library(steam):
            return bottle.name
    return None


def _in_a_library(steam):
    """Whether one of the Steam's other library folders inside the bottle has TSU."""
    try:
        text = (steam / 'steamapps' / 'libraryfolders.vdf').read_text(encoding='utf-8', errors='replace')
    except OSError:
        return False
    return f'"{STEAM_APP_ID}"' in text


def mac_command(home, wine=None):
    """The command that starts TSU through the Steam in its CrossOver bottle, or None where CrossOver
    or a bottle with TSU is not found."""
    if wine is None:
        from turbohud.tsu.bottle import find_crossover

        wine = find_crossover(home)
    bottle = tsu_bottle(home)
    if wine is None or bottle is None:
        return None
    steam = 'C:\\Program Files (x86)\\Steam\\steam.exe'
    return [str(wine), '--bottle', bottle, steam, STEAM_LINK]


def tsu_running(system, proc_root='/proc', ps=None, find_windows=None):
    """Whether TSU runs now: True or False, None where it cannot be told (then it is started as before).
    Windows: a program called TSU.exe; the Mac: TSU.exe run by CrossOver's Wine (`ps`); Linux: TSU.x64."""
    from turbohud.core.front import is_game

    try:
        if system == 'windows':
            if find_windows is None:
                from turbohud.tsu.winmemory import find_process as find_windows
            return find_windows('TSU.exe') is not None
        if system == 'mac':
            from turbohud.tsu.bottle import tsu_pid

            if ps is None:
                ps = lambda: (
                    subprocess.run(
                        ['ps', '-axww', '-o', 'pid=,args='],
                        capture_output=True,
                        text=True,
                        timeout=5,
                        check=False,
                    ).stdout
                )
            return tsu_pid(ps()) is not None
        for comm in Path(proc_root).glob('[0-9]*/comm'):
            try:
                if is_game(comm.read_text()):
                    return True
            except OSError:
                continue  # a process that just ended
        return False
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def start_tsu(system, open_link, home=None, popen=subprocess.Popen, wine=None):
    """Ask Steam to start TSU; True if the request went out (Steam then starts the game, or brings
    it forward where it already runs). `open_link(text)`: opens a link with the system, True if it
    could."""
    if system == 'mac':
        command = mac_command(home or Path.home(), wine)
        if command is None:
            log.warning('start TSU: CrossOver or a bottle with TSU in its Steam was not found')
            return False
        try:
            popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as error:
            log.warning('start TSU: %s', error)
            return False
        log.info('start TSU: asked the Steam in bottle %s', command[2])
        return True
    if open_link(STEAM_LINK):
        log.info('start TSU: asked Steam (%s)', STEAM_LINK)
        return True
    log.warning('start TSU: nothing opened %s (is Steam installed?)', STEAM_LINK)
    return False
