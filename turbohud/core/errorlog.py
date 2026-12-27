"""Errors nobody caught, and Qt's own warnings, in turbohud.log. An error while a section is drawn (a paintEvent) reaches no
`except` of TurboHUD's: PySide hands it to sys.excepthook, which prints it to a terminal the built app does not have. The
Standings went black for some seconds in a race with nothing in the log to say why (the user, 2026-12-27).

Each is told once, however often it comes: a section is drawn 20 times a second. No Qt here."""

import logging
import sys
import threading
import traceback

log = logging.getLogger(__name__)

MOST = 50  # different ones told in a run


class Told:
    """What was told already."""

    def __init__(self, most=MOST):
        self.most = most
        self._keys = set()

    def first(self, key):
        if key in self._keys or len(self._keys) >= self.most:
            return False
        self._keys.add(key)
        return True


def error_hook(told):
    """A sys.excepthook that logs an error the first time it comes from its place."""

    def hook(kind, error, trace):
        if issubclass(kind, KeyboardInterrupt):
            sys.__excepthook__(kind, error, trace)
            return
        places = traceback.extract_tb(trace)
        where = (places[-1].filename, places[-1].lineno) if places else None
        if told.first((kind, where)):
            log.error('an error nobody caught (told once):', exc_info=(kind, error, trace))

    return hook


def qt_message_hook(told):
    """A handler for qInstallMessageHandler: each different message of Qt's once."""

    def hook(_kind, _context, message):
        if told.first(message):
            log.info('Qt: %s', message)

    return hook


def log_errors():
    """From now on errors nobody caught are logged, in every thread."""
    hook = error_hook(Told())
    sys.excepthook = hook
    threading.excepthook = lambda args: hook(args.exc_type, args.exc_value, args.exc_traceback)
