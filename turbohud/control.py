"""Telling a running TurboHUD what to do, from a command line (every system; Windows: TurboHUD.exe).

    run_turbohud.sh --toggle     move mode on or off
    run_turbohud.sh --move       move mode on (a plain second start does the same)
    run_turbohud.sh --lock       move mode off
    run_turbohud.sh --settings   open the settings window
    run_turbohud.sh --preset 1   load layout preset 1 (or 2 to 5)
    run_turbohud.sh --standings  the Standings' narrow view on or off
    run_turbohud.sh --director   the auto director on or off
    run_turbohud.sh --quit       quit TurboHUD

Where the system has no shortcuts for TurboHUD (Linux), or another program has one of its keys,
these can be bound to keys in the desktop's own settings or a key tool by the player; TurboHUD
changes no desktop configuration. The running TurboHUD listens on a socket in the user's private
runtime folder, which only that user can open; on Windows on a named pipe that only that user can
open (asked for by the user on 2026-12-08: a key of one's own for a shortcut another program has).
No Qt here: a command answers in a fraction of a second.
"""

import hashlib
import os
import socket
import sys
import threading
from pathlib import Path

COMMANDS = (
    'toggle',
    'move',
    'lock',
    'settings',
    'quit',
    'ping',
    'preset1',
    'preset2',
    'preset3',
    'preset4',
    'preset5',
    'preset6',
    'preset7',
    'preset8',
    'preset9',
    'preset10',
    'standings',
    'director',
)
TIMEOUT = 2.0  # seconds for the running TurboHUD to answer
PIPES = '\\\\.\\pipe\\'  # Windows: where named pipes are
PIPE_PREFIX = PIPES + 'turbohud-control-'  # the control pipe's name, then the user's tag


def control_path(environ=None, platform=sys.platform, uid=None):
    """The control socket's path; on Windows the named pipe's, one per user (a tag made from the user's
    name, so the name shows in no log)."""
    environ = os.environ if environ is None else environ
    if platform == 'win32':
        user = '\\'.join((environ.get('USERDOMAIN', ''), environ.get('USERNAME', ''))).lower()
        return PIPE_PREFIX + hashlib.sha256(user.encode('utf-8')).hexdigest()[:16]
    uid = os.getuid() if uid is None else uid
    base = environ.get('XDG_RUNTIME_DIR') or f'/tmp/turbohud-{uid}'
    return Path(base) / 'turbohud' / 'control.sock'


def prepare_folder(path):
    """Make the socket's folder, private to the user."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(path.parent, 0o700)


def send(command, path=None):
    """Send `command` to the running TurboHUD; its answer ('ok', or an error text), or
    None when none is running."""
    if command not in COMMANDS:
        raise ValueError(f'unknown command {command!r}')
    path = path or control_path()
    if str(path).startswith(PIPES):
        return _send_pipe(command, str(path))
    if path is None or not Path(path).exists():
        return None
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(TIMEOUT)
            conn.connect(str(path))
            conn.sendall(command.encode() + b'\n')
            answer = b''
            while not answer.endswith(b'\n'):
                chunk = conn.recv(256)
                if not chunk:
                    break
                answer += chunk
    except OSError:
        return None  # a socket left behind by a TurboHUD that is gone
    return answer.decode('utf-8', 'replace').strip() or None


def _send_pipe(command, name, timeout=TIMEOUT):
    """send() on Windows: through the running TurboHUD's named pipe `name`; None when none answers in
    `timeout` seconds (none running: the pipe is not there)."""
    answers = []

    def talk():
        answer = b''
        try:
            with open(name, 'r+b', buffering=0) as pipe:
                pipe.write(command.encode() + b'\n')
                while not answer.endswith(b'\n'):
                    chunk = pipe.read(256)
                    if not chunk:
                        break
                    answer += chunk
        except OSError:
            pass  # none running, or it closed the pipe once it had answered
        answers.append(answer)

    worker = threading.Thread(target=talk, daemon=True)  # a TurboHUD that hangs must not hang this
    worker.start()
    worker.join(timeout)
    answer = answers[0] if answers else b''
    return answer.decode('utf-8', 'replace').strip() or None
