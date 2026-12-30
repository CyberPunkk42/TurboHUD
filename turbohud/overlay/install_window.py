"""The install window, and the one that uninstalls (UninstallWindow). Install: offered when the built TurboHUD starts from elsewhere than its install folder
(asked for by the user on 2026-12-05), and by Install TurboHUD... in the tray menu or --install.

It only asks; turbohud.core.install does the work. On Linux it also shows the line for TSU's launch
options in Steam with a Copy button, as TurboHUD never writes Steam's files.
"""

from dataclasses import dataclass
from html import escape

from PySide6.QtCore import QCoreApplication, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from turbohud.core.hud import centred, main_screen
from turbohud.core.install import REMOVE_DATA, REMOVE_FILES, REMOVE_SETTINGS
from turbohud.overlay import layout_items  # noqa: F401 (it mends addLayout)

TITLE = 'Install TurboHUD'
INSTALL = 'Install'
UPDATE = 'Update'
INSTALLING = 'Installing…'
# Once installed: closes the window. Nothing starts by itself: the player starts TurboHUD (and with it TSU)
# when they want (asked for by the user on 2026-12-06: starting both at once felt forced).
CLOSE = 'Close'
OPEN_FOLDER = 'Open folder'


def installed_text(folder, launcher=False, system='', start_tsu=False):
    """What the window says once installed (rich text): where, and how to start it. It stays until the
    player closes it (asked for by the user on 2026-12-06: players did not see where it went, as the window
    closed by itself a moment after); nothing starts by itself."""
    later = {
        'windows': 'Start it from the Start menu (TurboHUD) whenever you want.',
        'linux': 'Start it from your app menu (TurboHUD) whenever you want.',
    }.get(system if launcher else '', 'Start it from that folder whenever you want.')
    both = (
        '<p><b>Starting TurboHUD also starts TSU</b> through Steam, and TurboHUD quits when you close the'
        ' game: one click for both. Settings &gt; Race &gt; Start TSU with TurboHUD turns it off.</p>'
        if start_tsu
        else ''
    )
    return (
        f'<p><b>TurboHUD is installed</b> in:</p><p><code>{escape(str(folder))}</code></p>'
        f'<p>{later} The download you started it from can be deleted.</p>{both}'
    )


UNSIGNED_TEXT = (
    '<b>About the Windows warning.</b> If Windows said "Windows protected your PC" or "unknown publisher" '
    'when you started TurboHUD: that is because TurboHUD is free and not signed with a paid code-signing '
    'certificate, not because something is wrong with it. Choose <b>More info</b>, then <b>Run anyway</b>; '
    "Windows asks once for each new version you download. TurboHUD's code is open on GitHub and every "
    'release is built there.'
)


RUN_HERE = 'Run from here'
MENU_LABELS = {'linux': 'Add TurboHUD to the app menu', 'windows': 'Add TurboHUD to the Start menu'}
LOGIN_LABEL = 'Start TurboHUD when I log in'
# One click for both (asked for by the user on 2026-12-06: visible to every player, its working said).
START_TSU_LABEL = 'Start TSU with TurboHUD'
START_TSU_TIP = (
    'Starting TurboHUD also starts Turbo Sliders Unlimited through Steam, and TurboHUD quits when you close '
    'the game. Not when TurboHUD starts at login. Change it later in Settings > General.'
)
ASK_LABEL = "Don't ask again"
STEAM_HEADING = "Live race data: TSU's launch option in Steam"
STEAM_TEXT = (
    'In Steam, right-click Turbo Sliders Unlimited > Properties > General > Launch Options, and paste '
    'this line there (in place of an older TurboHUD line):'
)
COPY = 'Copy'
MIN_WIDTH = 560  # pixels: the launch option's line and the buttons fit
COPIED = 'Copied'

UNINSTALL_TITLE = 'Uninstall TurboHUD'
UNINSTALL = 'Uninstall'
CANCEL = 'Cancel'
# The ticks of the uninstall window, all off at first: (what goes, its label, what that is).
REMOVE_CHOICES = (
    (
        REMOVE_SETTINGS,
        'My settings and layouts',
        'Every option, colour and layout, with their keys, and your saved best laps.',
    ),
    (
        REMOVE_FILES,
        'My fonts, images and layout files',
        'What you added with Add font and Add image, and the layouts you exported.',
    ),
    (
        REMOVE_DATA,
        'Track maps, pictures and logs',
        'What TurboHUD made itself. A new install makes them again; a track is learnt again as you drive it.',
    ),
)


def centred_on_main(size, screens):
    """(x, y) that centre a window of `size` on the main screen: the largest of `screens` (x, y,
    width, height), as for the first layout (hud.main_screen), where games usually run (asked for
    by the user on 2026-12-05: on Hyprland it opened on whichever screen had the focus, there the
    small one above the game's, and went unseen). None without screens."""
    screen = main_screen(screens)
    if screen is None:
        return None
    x, y, _width, _height = centred((0, 0, *size), screen, horizontal=True, vertical=True)
    return x, y


def show_on_main(window, native, screens=None):
    """Size `window` to its contents and put it in the middle of the main screen, in front (on
    Hyprland through the Native, which floats and places TurboHUD's own windows), before exec(). The
    install window and the uninstall boxes. Returns the spot, or None without screens."""
    window.setWindowFlag(Qt.WindowStaysOnTopHint, True)  # in front, also of a game already running
    window.focusable = True  # on Hyprland: placed as a window taking clicks (overlay.linux.place_rank)
    if screens is None:
        screens = [screen.availableGeometry().getRect() for screen in QGuiApplication.screens()]
    window.adjustSize()
    spot = centred_on_main((window.width(), window.height()), screens)
    QTimer.singleShot(0, lambda: _place(window, native, screens))  # once exec() has shown it
    if spot is not None:
        window.move(*spot)
    return spot


def _place(window, native, screens):
    # Again once shown: on Wayland, Qt put the window back at (0, 0) as it showed, and Hyprland was
    # then told that corner; and a message box takes its final size only as it shows (both seen on
    # 2026-12-05), so the centre is worked out again from the size it has now.
    spot = centred_on_main((window.width(), window.height()), screens)
    if spot is not None:
        window.move(*spot)
    native.raise_window(window)


@dataclass(frozen=True)
class InstallChoice:
    install: bool  # Install (or Update) pressed; False: Run from here, or the window closed
    launcher: bool  # add the app-menu entry or Start menu shortcut
    login: bool  # start at login
    ask_again: bool  # offer again at the next start (False only with Run from here pressed)
    start_tsu: bool = False  # Start TSU with TurboHUD (Settings.start_tsu)


def intro(version, bundle, folder, installed=None):
    """What the window says first (rich text)."""
    if installed:
        return (
            f'<p>TurboHUD <b>{installed}</b> is installed in <code>{escape(str(folder))}</code>.</p>'
            f'<p>Update it to this TurboHUD, <b>{version}</b>? Your settings and layouts stay.</p>'
        )
    return (
        f'<p>This TurboHUD (<b>{version}</b>) runs from <code>{escape(str(bundle))}</code>.</p>'
        f'<p>Install it in <code>{escape(str(folder))}</code>, where it stays and starts from the menu. Your settings '
        'and layouts stay where they are.</p>'
    )


class InstallWindow(QDialog):
    def __init__(
        self,
        version,
        bundle,
        where,
        installed=None,
        launch_option=None,
        login=False,
        start_tsu=True,
        parent=None,
        clipboard=None,
        installer=None,
    ):
        super().__init__(parent)
        self.setWindowTitle(TITLE)
        self.setMinimumWidth(MIN_WIDTH)  # else, sized before it shows, its wrapped text made it narrow
        self._clipboard = clipboard
        self._run_here = False  # Run from here pressed, not the window closed
        self._install = False  # Install (Update) pressed
        self._busy = False  # installing: the window does not close
        self._installer = installer  # installs, given the choice: the program to start, or None
        self.program = None  # what the installer gave
        self._done = False  # installed: the button closes the window
        layout = QVBoxLayout(self)
        self._folder = where.folder
        self._system = where.system
        self.text = text = QLabel(intro(version, bundle, where.folder, installed))
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        layout.addWidget(text)

        self.notice = None
        if where.system == 'windows':  # the unsigned app's warning, explained where the player sees it
            self.notice = QLabel(UNSIGNED_TEXT)
            self.notice.setTextFormat(Qt.RichText)
            self.notice.setWordWrap(True)
            self.notice.setStyleSheet(
                'QLabel { background: rgba(255, 210, 63, 40); border: 1px solid rgba(255, 210, 63, 160);'
                ' border-radius: 4px; padding: 8px; }'
            )
            layout.addWidget(self.notice)

        self.menu_box = None
        if where.system in MENU_LABELS:
            self.menu_box = QCheckBox(MENU_LABELS[where.system])
            self.menu_box.setChecked(True)
            layout.addWidget(self.menu_box)
        self.start_tsu_box = QCheckBox(START_TSU_LABEL)
        self.start_tsu_box.setChecked(start_tsu)
        self.start_tsu_box.setToolTip(START_TSU_TIP)
        layout.addWidget(self.start_tsu_box)
        self.start_tsu_note = QLabel(START_TSU_TIP)  # said under it, not only in a tip: every player sees it
        self.start_tsu_note.setTextFormat(Qt.RichText)  # as the notice: plain text wrapped too tall
        self.start_tsu_note.setWordWrap(True)
        # Lighter than the text, still readable on the dark window; indented under the box's text. An indent,
        # not a style sheet margin: that made the wrapped label count itself far too tall.
        self.start_tsu_note.setStyleSheet('QLabel { color: #aab4c3; }')
        self.start_tsu_note.setIndent(26)
        layout.addWidget(self.start_tsu_note)
        self.login_box = QCheckBox(LOGIN_LABEL)
        self.login_box.setChecked(login)
        layout.addWidget(self.login_box)

        self.option_line = self.copy_button = None
        if launch_option:
            steam = QGroupBox(STEAM_HEADING)
            box = QVBoxLayout(steam)
            steps = QLabel(STEAM_TEXT)
            steps.setWordWrap(True)
            box.addWidget(steps)
            row = QHBoxLayout()
            self.option_line = QLineEdit(launch_option)
            self.option_line.setReadOnly(True)
            self.option_line.setCursorPosition(0)
            self.option_line.setMinimumWidth(420)
            self.copy_button = QPushButton(COPY)
            self.copy_button.clicked.connect(self.copy_option)
            row.addWidget(self.option_line, 1)
            row.addWidget(self.copy_button)
            box.addLayout(row)
            layout.addWidget(steam)

        self.ask_box = QCheckBox(ASK_LABEL)
        self.ask_box.setToolTip(
            'Run from here at every start; Install TurboHUD... in the tray menu still installs'
        )
        layout.addWidget(self.ask_box)
        self.progress_bar = QProgressBar()  # shown once Install is pressed
        policy = self.progress_bar.sizePolicy()
        policy.setRetainSizeWhenHidden(True)  # its room kept: Hyprland does not grow a placed window
        self.progress_bar.setSizePolicy(policy)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        buttons = QHBoxLayout()
        self.open_button = QPushButton(OPEN_FOLDER)  # shown once installed
        self.open_button.clicked.connect(self.open_folder)
        self.open_button.setVisible(False)
        buttons.addWidget(self.open_button)
        buttons.addStretch(1)
        self.skip_button = QPushButton(RUN_HERE)
        self.skip_button.clicked.connect(self.run_here)
        self.install_button = QPushButton(UPDATE if installed else INSTALL)
        self.install_button.setDefault(True)
        self.install_button.clicked.connect(self.pressed)
        buttons.addWidget(self.skip_button)
        buttons.addWidget(self.install_button)
        layout.addLayout(buttons)

    def fit_height(self):
        """As tall as its texts wrapped at its width need: Qt sizes a window from its wrapped labels' own
        guess, which left a gap under each (seen on 2026-12-06 with the Start TSU with TurboHUD note)."""
        self.adjustSize()
        self.resize(self.width(), self.layout().totalHeightForWidth(self.width()))

    def show_centred(self, native, screens=None):
        """In the middle of the main screen and in front (show_on_main), before exec()."""
        self.fit_height()
        return show_on_main(self, native, screens)

    def pressed(self):
        """Install (Update), or once installed Close."""
        if self._done:
            self.accept()
        else:
            self.install()

    def install(self):
        """Install with the window still open, a progress bar and then where it is installed: the copy
        takes a few seconds, and with the window gone at once nothing showed meanwhile (the user
        thought it hung, 2026-12-05). The window then stays until the player closes it (2026-12-06)."""
        self._install = True
        self.install_button.setText(INSTALLING)
        for button in (self.install_button, self.skip_button):
            button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.show_progress(0, 0)
        if self._installer is None:
            self.accept()
            return
        self._busy = True
        try:
            self.program = self._installer(self.choice(), self, self.show_progress)
        finally:
            self._busy = False
        if self.program is None:  # it said why; TurboHUD runs from here
            self.accept()
            return
        self.show_progress(1, 1)
        self._done = True
        launcher = self.menu_box is not None and self.menu_box.isChecked()
        self.text.setText(
            installed_text(self._folder, launcher, self._system, self.start_tsu_box.isChecked())
        )
        self.text.setTextInteractionFlags(Qt.TextSelectableByMouse)  # the folder can be copied
        for box in (
            self.menu_box,
            self.start_tsu_box,
            self.start_tsu_note,
            self.login_box,
            self.ask_box,
            self.notice,
            self.progress_bar,
        ):
            if box is not None:
                box.setVisible(False)
        if self.option_line is not None:
            self.option_line.parentWidget().setVisible(True)  # the launch option still to paste (Linux)
        self.skip_button.setVisible(False)
        self.open_button.setVisible(True)
        self.install_button.setText(CLOSE)
        self.install_button.setEnabled(True)
        self.install_button.setFocus()
        self.fit_height()  # no empty room where the options were

    def open_folder(self):
        """The install folder in the system's file manager."""
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._folder)))

    def show_progress(self, done, total):
        """Files copied of `total` (0: not known, a moving bar)."""
        self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(done)
        QCoreApplication.processEvents()

    def reject(self):
        if self._done:  # installed: closed, as with Close
            self.accept()
        elif not self._busy:  # Esc or the X while copying: it goes on
            super().reject()

    def closeEvent(self, event):
        if self._busy:
            event.ignore()
        else:
            super().closeEvent(event)

    def run_here(self):
        self._run_here = True
        self.reject()

    def copy_option(self):
        clipboard = self._clipboard or QGuiApplication.clipboard()
        clipboard.setText(self.option_line.text())
        self.copy_button.setText(COPIED)

    def choice(self):
        """What the player chose, once the window has closed."""
        return InstallChoice(
            install=self._install,
            launcher=self.menu_box is not None and self.menu_box.isChecked(),
            login=self.login_box.isChecked(),
            start_tsu=self.start_tsu_box.isChecked(),
            # Don't ask again counts only with Run from here: a window closed (X, Esc) asks again next
            # time, as the player may have changed their mind (asked for by the user on 2026-12-05).
            ask_again=not (self._run_here and self.ask_box.isChecked()),
        )


class UninstallWindow(QDialog):
    """Asks before uninstalling, with a tick for each thing of the player's that can go too (asked for by the user on
    2026-12-30: one tick had to do for all, and the fonts and images went without a word). `chosen()` says which."""

    def __init__(self, text, settings_folder, parent=None):
        super().__init__(parent)
        self.setWindowTitle(UNINSTALL_TITLE)
        self.setMinimumWidth(MIN_WIDTH)
        layout = QVBoxLayout(self)
        self.text = self._words(text)
        layout.addWidget(self.text)
        also = QGroupBox('Also remove:')
        ticks = QVBoxLayout(also)
        self.ticks = {}
        for part, label, about in REMOVE_CHOICES:
            tick = QCheckBox(label)
            ticks.addWidget(tick)
            note = self._words(escape(about))
            note.setIndent(26)
            ticks.addWidget(note)
            self.ticks[part] = tick
        layout.addWidget(also)
        layout.addWidget(
            self._words(
                f'What you do not tick stays in <code>{escape(str(settings_folder))}</code>, and a new install finds it there.'
            )
        )
        layout.addStretch(1)  # room left over goes here, not between the texts
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_button = QPushButton(CANCEL)
        self.cancel_button.setDefault(True)  # Enter never uninstalls
        self.cancel_button.clicked.connect(self.reject)
        self.uninstall_button = QPushButton(UNINSTALL)
        self.uninstall_button.setAutoDefault(False)
        self.uninstall_button.clicked.connect(self.accept)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.uninstall_button)
        layout.addLayout(buttons)
        self.resize(self.width(), layout.totalHeightForWidth(max(self.width(), MIN_WIDTH)))

    @staticmethod
    def _words(text):
        label = QLabel(text)
        label.setTextFormat(Qt.RichText)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)  # the Steam line and the folder can be copied
        return label

    def chosen(self):
        """The parts ticked (install.REMOVABLE)."""
        return frozenset(part for part, tick in self.ticks.items() if tick.isChecked())
