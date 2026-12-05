"""The install window: offered when the built TurboHUD starts from elsewhere than its install folder
(asked for by the user on 2026-12-05), and by Install TurboHUD... in the tray menu or --install.

It only asks; turbohud.core.install does the work. On Linux it also shows the line for TSU's launch
options in Steam with a Copy button, as TurboHUD never writes Steam's files.
"""

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

TITLE = 'Install TurboHUD'
INSTALL = 'Install'
UPDATE = 'Update'
RUN_HERE = 'Run from here'
MENU_LABELS = {'linux': 'Add TurboHUD to the app menu', 'windows': 'Add TurboHUD to the Start menu'}
LOGIN_LABEL = 'Start TurboHUD when I log in'
ASK_LABEL = "Don't ask again"
STEAM_HEADING = "Live race data: TSU's launch option in Steam"
STEAM_TEXT = (
    'In Steam, right-click Turbo Sliders Unlimited > Properties > General > Launch Options, and paste '
    'this line there (in place of an older TurboHUD line):'
)
COPY = 'Copy'
COPIED = 'Copied'


@dataclass(frozen=True)
class InstallChoice:
    install: bool  # Install (or Update) pressed; False: Run from here, or the window closed
    launcher: bool  # add the app-menu entry or Start menu shortcut
    login: bool  # start at login
    ask_again: bool  # offer again at the next start


def intro(version, bundle, folder, installed=None):
    """What the window says first (rich text)."""
    if installed:
        return (
            f'<p>TurboHUD <b>{installed}</b> is installed in <code>{folder}</code>.</p>'
            f'<p>Update it to this TurboHUD, <b>{version}</b>? Your settings and layouts stay.</p>'
        )
    return (
        f'<p>This TurboHUD (<b>{version}</b>) runs from <code>{bundle}</code>.</p>'
        f'<p>Install it in <code>{folder}</code>, where it stays and starts from the menu. Your settings '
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
        parent=None,
        clipboard=None,
    ):
        super().__init__(parent)
        self.setWindowTitle(TITLE)
        self._clipboard = clipboard
        layout = QVBoxLayout(self)
        text = QLabel(intro(version, bundle, where.folder, installed))
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        layout.addWidget(text)

        self.menu_box = None
        if where.system in MENU_LABELS:
            self.menu_box = QCheckBox(MENU_LABELS[where.system])
            self.menu_box.setChecked(True)
            layout.addWidget(self.menu_box)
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
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.skip_button = QPushButton(RUN_HERE)
        self.skip_button.clicked.connect(self.reject)
        self.install_button = QPushButton(UPDATE if installed else INSTALL)
        self.install_button.setDefault(True)
        self.install_button.clicked.connect(self.accept)
        buttons.addWidget(self.skip_button)
        buttons.addWidget(self.install_button)
        layout.addLayout(buttons)

    def copy_option(self):
        clipboard = self._clipboard or QGuiApplication.clipboard()
        clipboard.setText(self.option_line.text())
        self.copy_button.setText(COPIED)

    def choice(self):
        """What the player chose, once the window has closed."""
        return InstallChoice(
            install=self.result() == QDialog.Accepted,
            launcher=self.menu_box is not None and self.menu_box.isChecked(),
            login=self.login_box.isChecked(),
            ask_again=not self.ask_box.isChecked(),
        )
