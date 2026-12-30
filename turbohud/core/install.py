"""Installing the built TurboHUD where programs go on each system, with a launcher, a start at login,
and uninstalling it (asked for by the user on 2026-12-05: a double-click on the unpacked program did
nothing on Linux, and the steps by hand were many).

Everything here touches only TurboHUD's own files: its install folder, its launcher (Linux: an
app-menu entry; Windows: a Start menu shortcut), its start at login (Linux: an autostart entry;
Windows: a value under the user's Run key; the Mac: a LaunchAgent). Never Steam's or the game's
files: the Steam launch option stays a step by hand (it is shown with a Copy button).

    Linux    ~/.local/share/TurboHUD               launcher ~/.local/share/applications/TurboHUD.desktop
    Windows  %LOCALAPPDATA%\\Programs\\TurboHUD    launcher Start menu\\Programs\\TurboHUD.lnk
    macOS    /Applications/TurboHUD.app (else ~/Applications) and no launcher: Applications is one

Installing again keeps the player's settings, layouts and files. Uninstalling deletes of them only what the player
ticked (REMOVABLE); the files it keeps go from the install folder to the settings folder first.
"""

import os
import plistlib
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from turbohud.core.presets import keep_customization
from turbohud.core.system_env import system_env

APP_NAME = 'TurboHUD'
COMMENT = 'A HUD overlay for Turbo Sliders Unlimited'
DESKTOP_FILE = f'{APP_NAME}.desktop'  # the same name as a launcher made by hand, so it is replaced
MAC_AGENT = 'local.turbohud.TurboHUD.plist'  # tools/build_app.py's BUNDLE_ID
WINDOWS_RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
# Windows lists the user's own apps from here in Settings > Apps (no administrator rights needed).
WINDOWS_APPS_KEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\TurboHUD'
UNINSTALL_FLAG = '--uninstall'
# What the start at login adds to TurboHUD's command: Start TSU with TurboHUD (core.start_game) does not
# start the game at every login.
LOGIN_FLAG = '--login'
NEW_SUFFIX = '.new'  # the copy being made beside the install folder, renamed into place when whole
OLD_SUFFIX = '.old'  # the install folder it replaces, deleted once the new one is in place
CUSTOM = 'customization'  # the player's layouts and fonts beside the program (core.presets, core.fonts)
# What uninstalling can delete besides TurboHUD itself, each only if ticked (asked for by the user on 2026-12-30).
REMOVE_SETTINGS = 'settings'  # settings.json, with the layouts, and its earlier versions, and the best laps kept (core.savedlaps)
REMOVE_FILES = 'files'  # customization/: the fonts and images added, the layout files
REMOVE_DATA = 'data'  # what TurboHUD made itself: the tracks' maps, pictures from the game, the logs
REMOVABLE = (REMOVE_SETTINGS, REMOVE_FILES, REMOVE_DATA)
LAPS_FOLDER = 'bestlaps'  # savedlaps.FOLDER: a new install cannot make them again
DATA_FOLDERS = ('tracks', 'arenas', 'flags', 'cars')
_DETACHED = getattr(subprocess, 'DETACHED_PROCESS', 0)  # Windows only
ICON_IN_BUNDLE = Path('_internal') / 'assets' / 'tsu_turbo_hud.png'  # Linux: the icon PyInstaller ships


def system(platform=sys.platform):
    """'linux', 'windows' or 'mac'; None where TurboHUD has no build."""
    if platform.startswith('linux'):
        return 'linux'
    return {'win32': 'windows', 'darwin': 'mac'}.get(platform)


@dataclass(frozen=True)
class Places:
    """Where an installed TurboHUD and its launchers go on one system."""

    system: str
    folder: Path  # the install folder (the Mac: TurboHUD.app)
    program: Path  # what starts it
    launcher: Path | None  # app-menu entry (Linux) or Start menu shortcut (Windows)
    autostart: Path | None  # start at login: autostart entry (Linux) or LaunchAgent (Mac); Windows: Run key
    icon: Path | None  # Linux: the icon the launchers show


def places(platform=sys.platform, environ=None, home=None, writable=os.access):
    """The Places for this system, or None where TurboHUD is not built for it."""
    environ = os.environ if environ is None else environ
    home = Path.home() if home is None else Path(home)
    which = system(platform)
    if which == 'linux':
        data = Path(environ.get('XDG_DATA_HOME') or home / '.local' / 'share')
        config = Path(environ.get('XDG_CONFIG_HOME') or home / '.config')
        folder = data / APP_NAME
        return Places(
            which,
            folder,
            folder / APP_NAME,
            data / 'applications' / DESKTOP_FILE,
            config / 'autostart' / DESKTOP_FILE,
            folder / ICON_IN_BUNDLE,
        )
    if which == 'windows':
        local = Path(environ.get('LOCALAPPDATA') or home / 'AppData' / 'Local')
        roaming = Path(environ.get('APPDATA') or home / 'AppData' / 'Roaming')
        folder = local / 'Programs' / APP_NAME
        menu = roaming / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs'
        return Places(which, folder, folder / f'{APP_NAME}.exe', menu / f'{APP_NAME}.lnk', None, None)
    if which == 'mac':
        applications = Path('/Applications')
        if not writable(applications, os.W_OK):
            applications = home / 'Applications'
        folder = applications / f'{APP_NAME}.app'
        agent = home / 'Library' / 'LaunchAgents' / MAC_AGENT
        return Places(which, folder, folder / 'Contents' / 'MacOS' / APP_NAME, None, agent, None)
    return None


def bundle_of(frozen=None, executable=None, platform=sys.platform):
    """The folder of the built TurboHUD this runs from (the Mac: its TurboHUD.app), or None when it
    runs from the source folder, which is never installed."""
    frozen = getattr(sys, 'frozen', False) if frozen is None else frozen
    if not frozen:
        return None
    program = Path(executable or sys.executable).resolve()
    if system(platform) == 'mac':
        return next((parent for parent in program.parents if parent.suffix == '.app'), None)
    return program.parent


def same_folder(one, other):
    """Whether two paths name the same folder (case aside on Windows and the Mac)."""
    try:
        return Path(one).resolve() == Path(other).resolve() or os.path.samefile(one, other)
    except OSError:
        return False


def is_installed(bundle, where):
    """Whether TurboHUD runs from its install folder."""
    return bundle is not None and where is not None and same_folder(bundle, where.folder)


def offer_wanted(bundle, where, ask, asked_by_hand=False):
    """Whether to offer installing at this start: the built app, run from elsewhere than its install
    folder, unless the player said not to ask again (`ask` False), which --install overrides."""
    if bundle is None or where is None or is_installed(bundle, where):
        return False
    return ask or asked_by_hand


def version_key(version):
    """A version ('2026.12.05', '2026.12.05.2') as numbers to compare, or None for one that is no
    such version ('dev', None)."""
    try:
        return tuple(int(part) for part in str(version).split('.'))
    except ValueError:
        return None


def runs_installed_instead(installed, version):
    """Whether a TurboHUD started from elsewhere starts the installed one in place of offering to
    install (asked for by the user on 2026-12-05): the installed one is the same version or newer. An
    older one, or either version unknown, gets the offer (Update)."""
    old, new = version_key(installed), version_key(version)
    return old is not None and new is not None and old >= new


# Launchers -------------------------------------------------------------------------------------


def exec_quoted(argument):
    """One argument of a desktop entry's Exec line, quoted as the Desktop Entry specification says."""
    text = str(argument).replace('%', '%%')
    if not any(c in text for c in ' \t\n"\'\\><~|&;$*?#()`'):
        return text
    for c in '\\"`$':
        text = text.replace(c, '\\' + c)
    return f'"{text}"'


def desktop_entry(program, icon=None, autostart=False):
    """The text of TurboHUD's app-menu entry, or of its autostart entry (Linux)."""
    run = exec_quoted(program)
    lines = [
        '[Desktop Entry]',
        'Type=Application',
        f'Name={APP_NAME}',
        f'Comment={COMMENT}',
        f'Exec={run} {LOGIN_FLAG}' if autostart else f'Exec={run}',
        f'Path={Path(program).parent}',
    ]
    if icon is not None:
        lines.append(f'Icon={icon}')
    lines += ['Terminal=false', 'Categories=Game;', 'StartupNotify=false']
    if autostart:
        lines += ['X-GNOME-Autostart-enabled=true', 'NoDisplay=true']
    else:
        lines += [
            'Actions=MoveMode;Quit;',
            '',
            '[Desktop Action MoveMode]',
            'Name=Move mode on or off',
            f'Exec={run} --toggle',
            '',
            '[Desktop Action Quit]',
            f'Name=Quit {APP_NAME}',
            f'Exec={run} --quit',
        ]
    return '\n'.join(lines) + '\n'


def powershell_quoted(text):
    return "'" + str(text).replace("'", "''") + "'"


def shortcut_script(link, program):
    """The PowerShell lines that make a Windows shortcut (.lnk) to `program` at `link`."""
    return '; '.join(
        [
            f'$s = (New-Object -ComObject WScript.Shell).CreateShortcut({powershell_quoted(link)})',
            f'$s.TargetPath = {powershell_quoted(program)}',
            f'$s.WorkingDirectory = {powershell_quoted(Path(program).parent)}',
            f'$s.IconLocation = {powershell_quoted(str(program) + ",0")}',
            f'$s.Description = {powershell_quoted(COMMENT)}',
            '$s.Save()',
        ]
    )


def _run_quietly(args):
    """Run a helper program with no console window; True if it worked."""
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    try:
        answer = subprocess.run(args, check=False, capture_output=True, timeout=60, creationflags=flags)
        return answer.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def add_launcher(where, run=_run_quietly):
    """Put TurboHUD in the app menu (Linux) or the Start menu (Windows); True if it is there. The Mac
    has none to add: TurboHUD.app in Applications shows in Launchpad and Spotlight."""
    if where.launcher is None:
        return True
    try:
        where.launcher.parent.mkdir(parents=True, exist_ok=True)
        if where.system == 'linux':
            _write(where.launcher, desktop_entry(where.program, where.icon))
            return True
        script = shortcut_script(where.launcher, where.program)
        return run(['powershell', '-NoProfile', '-NonInteractive', '-Command', script])
    except OSError:
        return False


def remove_launcher(where):
    if where.launcher is not None:
        _remove(where.launcher)


# Start at login --------------------------------------------------------------------------------


class WindowsRun:
    """The user's Run key in the registry: programs Windows starts at login."""

    def __init__(self, winreg=None):
        if winreg is None:
            import winreg
        self.winreg = winreg

    def get(self, name):
        reg = self.winreg
        try:
            with reg.OpenKey(reg.HKEY_CURRENT_USER, WINDOWS_RUN_KEY) as key:
                return reg.QueryValueEx(key, name)[0]
        except OSError:
            return None

    def set(self, name, value):
        reg = self.winreg
        with reg.CreateKey(reg.HKEY_CURRENT_USER, WINDOWS_RUN_KEY) as key:
            reg.SetValueEx(key, name, 0, reg.REG_SZ, value)

    def delete(self, name):
        reg = self.winreg
        try:
            with reg.OpenKey(reg.HKEY_CURRENT_USER, WINDOWS_RUN_KEY, 0, reg.KEY_SET_VALUE) as key:
                reg.DeleteValue(key, name)
        except OSError:
            pass  # not there


class WindowsApps:
    """TurboHUD's entry in Windows' list of apps (Settings > Apps), whose Uninstall runs
    `TurboHUD.exe --uninstall` (asked for by the user on 2026-12-05)."""

    def __init__(self, winreg=None):
        if winreg is None:
            import winreg
        self.winreg = winreg

    def set(self, values):
        reg = self.winreg
        with reg.CreateKey(reg.HKEY_CURRENT_USER, WINDOWS_APPS_KEY) as key:
            for name, value in values.items():
                if isinstance(value, int):
                    reg.SetValueEx(key, name, 0, reg.REG_DWORD, value)
                else:
                    reg.SetValueEx(key, name, 0, reg.REG_SZ, value)

    def delete(self):
        reg = self.winreg
        try:
            reg.DeleteKey(reg.HKEY_CURRENT_USER, WINDOWS_APPS_KEY)
        except OSError:
            pass  # not there


def folder_size_kb(folder):
    return sum(path.stat().st_size for path in Path(folder).rglob('*') if path.is_file()) // 1024


def apps_entry(where, version, size_kb):
    """The values of TurboHUD's entry in Windows' list of apps."""
    program = str(where.program)
    return {
        'DisplayName': APP_NAME,
        'DisplayVersion': str(version),
        'DisplayIcon': program,
        'InstallLocation': str(where.folder),
        'UninstallString': f'"{program}" {UNINSTALL_FLAG}',
        'QuietUninstallString': f'"{program}" {UNINSTALL_FLAG}',
        'EstimatedSize': int(size_kb),
        'NoModify': 1,
        'NoRepair': 1,
    }


def add_apps_entry(where, version, apps=None):
    """List the installed TurboHUD in Windows' Settings > Apps (Windows only; elsewhere nothing).
    Whether it is listed."""
    if where.system != 'windows':
        return False
    try:
        (apps or WindowsApps()).set(apps_entry(where, version, folder_size_kb(where.folder)))
    except OSError:
        return False
    return True


def launch_agent(app):
    """The Mac's LaunchAgent that opens TurboHUD.app at login."""
    return plistlib.dumps(
        {
            'Label': MAC_AGENT.removesuffix('.plist'),
            'ProgramArguments': ['/usr/bin/open', '-a', str(app), '--args', LOGIN_FLAG],
            'RunAtLoad': True,
        }
    )


def starts_at_login(where, registry=None):
    """Whether TurboHUD starts at login now (whichever copy that is)."""
    if where.system == 'windows':
        return (registry or WindowsRun()).get(APP_NAME) is not None
    return where.autostart is not None and where.autostart.exists()


def set_start_at_login(where, on, program=None, registry=None):
    """Start `program` (else the installed one) at login, or no longer; True if it worked. Only
    TurboHUD's own entry is written or removed."""
    program = Path(program or where.program)
    try:
        if where.system == 'windows':
            registry = registry or WindowsRun()
            if on:
                registry.set(APP_NAME, f'"{program}" {LOGIN_FLAG}')
            else:
                registry.delete(APP_NAME)
            return True
        if not on:
            _remove(where.autostart)
            return True
        where.autostart.parent.mkdir(parents=True, exist_ok=True)
        if where.system == 'mac':
            app = next((p for p in program.parents if p.suffix == '.app'), where.folder)
            where.autostart.write_bytes(launch_agent(app))
        else:
            icon = program.parent / ICON_IN_BUNDLE
            _write(where.autostart, desktop_entry(program, icon, autostart=True))
        return True
    except OSError:
        return False


# Installing ------------------------------------------------------------------------------------


class InstallError(Exception):
    """Installing could not be done; the text says why, for the player."""


def _copy_bundle(bundle, staging, mac, run, progress=None):
    """Copy the bundle; `progress(done, total)` after each file (files; total 0 where unknown, the Mac)."""
    if mac:  # ditto keeps the app's links, extended attributes and signature (tools/build_app.py)
        if progress is not None:
            progress(0, 0)
        if not run(['ditto', str(bundle), str(staging)]):
            raise InstallError(f'could not copy {bundle.name}')
        return
    if progress is None:
        shutil.copytree(bundle, staging, symlinks=True)
        return
    total = sum(1 for path in bundle.rglob('*') if not path.is_dir() or path.is_symlink())
    done = 0

    def copy(source, target):
        nonlocal done
        shutil.copy2(source, target)
        done += 1
        progress(done, total)

    progress(0, total)
    shutil.copytree(bundle, staging, symlinks=True, copy_function=copy)


def _keep_customization(old, new):
    """The player's own files in the old install's customization/ (layouts, fonts) copied into the new
    one where the new one has no file of that name: TurboHUD's own default files come new."""
    old_custom, new_custom = Path(old) / CUSTOM, Path(new) / CUSTOM
    if not old_custom.is_dir():
        return []
    kept = []
    for path in sorted(old_custom.rglob('*')):
        target = new_custom / path.relative_to(old_custom)
        if path.is_file() and not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            kept.append(path.relative_to(old_custom).as_posix())
    return kept


def install(bundle, where, run=_run_quietly, progress=None):
    """Copy the TurboHUD in `bundle` into its install folder, replacing an installed one and keeping the
    player's files in its customization/ folder. The copy is made beside the install folder first and
    renamed into place once whole, so a failed copy leaves the installed TurboHUD as it was. Returns the
    names of the player's files kept. `progress(done, total)`: files copied so far. Raises InstallError."""
    bundle, folder = Path(bundle), where.folder
    if same_folder(bundle, folder):
        raise InstallError('this TurboHUD is the installed one')
    staging = folder.with_name(folder.name + NEW_SUFFIX)
    old = folder.with_name(folder.name + OLD_SUFFIX)
    try:
        folder.parent.mkdir(parents=True, exist_ok=True)
        for leftover in (staging, old):  # from an install that was stopped halfway
            if leftover.exists():
                shutil.rmtree(leftover)
        _copy_bundle(bundle, staging, where.system == 'mac', run, progress)
        if not (staging / where.program.relative_to(folder)).exists():
            raise InstallError(f'no {where.program.name} in {bundle}')
        kept = _keep_customization(folder, staging) if folder.exists() else []
        if folder.exists():
            try:
                folder.rename(old)
            except OSError as error:
                raise InstallError(
                    f'the installed TurboHUD in {folder} is in use: quit it first ({error.strerror})'
                ) from error
        staging.rename(folder)
    except InstallError:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    except OSError as error:
        shutil.rmtree(staging, ignore_errors=True)
        if old.exists() and not folder.exists():
            old.rename(folder)  # the installed one back
        raise InstallError(f'{error.strerror or error} ({error.filename or folder})') from error
    shutil.rmtree(old, ignore_errors=True)
    return kept


def installed_version(where, run=subprocess.run):
    """The version of the installed TurboHUD ('2026.12.05'), or None where there is none or it does
    not say."""
    if not where.program.exists():
        return None
    try:
        answer = run(
            [str(where.program), '--version'],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    words = (answer.stdout or '').split()
    return words[-1] if len(words) == 2 and words[0] == APP_NAME else None


def start_detached(program, platform=sys.platform, popen=subprocess.Popen, environ=None):
    """Start `program` on its own, to keep running when this TurboHUD quits: with the environment from
    before this bundled TurboHUD changed it (system_env), as the installed one is another bundle. With
    this one's library and Qt plugin paths, the installed TurboHUD loaded the download's, and on
    Hyprland its hyprctl did not start: no placing, no shortcuts (seen by the user on 2026-12-05)."""
    devnull = subprocess.DEVNULL
    env = system_env(environ)
    if system(platform) == 'mac':
        app = next((p for p in Path(program).parents if p.suffix == '.app'), None)
        if app is not None:
            return popen(
                ['/usr/bin/open', '-n', str(app)], stdin=devnull, stdout=devnull, stderr=devnull, env=env
            )
    options = {
        'stdin': devnull,
        'stdout': devnull,
        'stderr': devnull,
        'cwd': str(Path(program).parent),
        'env': env,
    }
    if system(platform) == 'windows':
        options['creationflags'] = _DETACHED | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0)
    else:
        options['start_new_session'] = True
    return popen([str(program)], **options)


def is_installed_somewhere(where):
    """Whether an installed TurboHUD is in `where` (its folder named so, holding the program)."""
    return where.folder.name in (APP_NAME, f'{APP_NAME}.app') and where.program.exists()


def part_of(name):
    """Which of REMOVABLE the file or folder `name` in the settings folder belongs to; None for one TurboHUD does not know."""
    if name == CUSTOM:
        return REMOVE_FILES
    if name in DATA_FOLDERS or name.endswith('.log'):
        return REMOVE_DATA
    if name.startswith('settings.') or name == LAPS_FOLDER:
        return REMOVE_SETTINGS
    return None


def to_remove(settings_folder, remove):
    """What goes from the settings folder with the parts `remove` ticked: the whole folder with all of them."""
    folder = Path(settings_folder)
    if set(remove) == set(REMOVABLE):
        return [folder]
    if not remove or not folder.is_dir():
        return []
    return sorted(path for path in folder.iterdir() if part_of(path.name) in remove)


def uninstall(
    where,
    pid=None,
    platform=sys.platform,
    registry=None,
    popen=subprocess.Popen,
    settings_folder=None,
    apps=None,
    remove=(),
):
    """Remove the installed TurboHUD: its launcher, its start at login and (Windows) its entry in the
    list of apps now, its install folder once the TurboHUD with process id `pid` (this one) has quit, so
    a running TurboHUD never loses its own files. Of the player's own only the parts `remove` (REMOVABLE) go;
    their fonts, images and layout files in the install folder are else copied to `settings_folder` first. Returns the names of
    those. Raises InstallError, with nothing deleted, where the folder does not hold TurboHUD, the settings folder is
    not TurboHUD's, or a file could not be kept."""
    folder = where.folder
    if not is_installed_somewhere(where):
        raise InstallError(f'{folder} does not hold an installed TurboHUD')
    folders = [folder]
    if settings_folder is not None and Path(settings_folder).name != APP_NAME:
        raise InstallError(f'{settings_folder} is not a TurboHUD settings folder')
    kept = []
    if REMOVE_FILES not in remove and where.system != 'mac' and (folder / CUSTOM).is_dir():
        if settings_folder is None:
            raise InstallError('no settings folder to keep your files in')
        try:
            kept = keep_customization(folder / CUSTOM, settings_folder)
        except OSError as error:
            raise InstallError(
                f'your fonts, images and layout files could not be kept ({error.strerror or error}), so nothing was removed'
            ) from error
    if settings_folder is not None:
        folders += to_remove(settings_folder, remove)
    remove_launcher(where)
    if starts_at_login(where, registry):
        set_start_at_login(where, False, registry=registry)
    if where.system == 'windows':
        (apps or WindowsApps()).delete()
    remove_after_exit(folders, os.getpid() if pid is None else pid, platform, popen)
    return kept


def removal_command(folders, pid, platform=sys.platform):
    """The command that waits for process `pid` to end, then deletes `folders` (one or a list)."""
    if isinstance(folders, (str, os.PathLike)):
        folders = [folders]
    if system(platform) == 'windows':
        paths = ','.join(powershell_quoted(folder) for folder in folders)
        script = (
            f'Wait-Process -Id {int(pid)} -ErrorAction SilentlyContinue; '
            f'Start-Sleep -Seconds 1; Remove-Item -LiteralPath {paths} -Recurse -Force'
        )
        return ['powershell', '-NoProfile', '-NonInteractive', '-Command', script]
    script = 'while kill -0 "$1" 2>/dev/null; do sleep 0.5; done; shift; rm -rf -- "$@"'
    return ['/bin/sh', '-c', script, 'sh', str(int(pid)), *(str(folder) for folder in folders)]


def remove_after_exit(folders, pid, platform=sys.platform, popen=subprocess.Popen):
    if isinstance(folders, (str, os.PathLike)):
        folders = [folders]
    devnull = subprocess.DEVNULL
    options = {
        'stdin': devnull,
        'stdout': devnull,
        'stderr': devnull,
        'cwd': str(Path(folders[0]).parent),
        'env': system_env(),
    }
    if system(platform) == 'windows':
        options['creationflags'] = _DETACHED | getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    else:
        options['start_new_session'] = True
    return popen(removal_command(folders, pid, platform), **options)


def _write(path, text):
    path = Path(path)
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(text, encoding='utf-8')
    os.replace(temporary, path)


def _remove(path):
    try:
        Path(path).unlink()
    except FileNotFoundError:
        pass
