"""File and message windows that open above TurboHUD's own windows.

On the Mac TurboHUD keeps its windows at a window level above TSU's Fullscreen (macos.WINDOW_LEVEL),
and the system's own save and open windows open at the normal level: Export, Import and Save design
opened behind the move-mode panel, the layouts window and the sections (reported by the user on
2026-11-15). Where the Native asks for it (`dialogs_on_top`, the Mac), these use Qt's own file
window, which TurboHUD can put on its level like its other windows; elsewhere the system's own, as
before.

Every one of them also keeps the text colour of its own look: one opened from a TurboHUD window
(Settings, Layouts, the move-mode panel) took over that window's white text, meant for its dark
background, on the light background of the system's look (the About box, reported by the user on
2026-12-05: white on beige, barely readable).
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

# The text in the dialog's own colour (its palette's), not the white a TurboHUD window gives its labels:
# a widget's own style sheet wins over its parent's.
OWN_TEXT_COLOUR = 'QLabel, QCheckBox, QRadioButton { color: palette(window-text); }'


def on_top(dialog, native):
    """`dialog` made to open above TurboHUD's windows where the system needs it (the Mac): on top,
    raised to TurboHUD's level as it opens, and taking the keyboard (a name is typed in it). On every
    system its text keeps its own colour (OWN_TEXT_COLOUR)."""
    dialog.setStyleSheet(OWN_TEXT_COLOUR)
    if not getattr(native, 'dialogs_on_top', False):
        return dialog
    if isinstance(dialog, QFileDialog):
        dialog.setOption(QFileDialog.DontUseNativeDialog, True)  # the system's own cannot be raised
    dialog.setWindowFlag(Qt.WindowStaysOnTopHint, True)
    dialog.focusable = True
    QTimer.singleShot(0, lambda: _raise(dialog, native))  # once exec() has shown it
    return dialog


def _raise(dialog, native):
    """On TurboHUD's level, then in front of its windows there: raised alone, it went behind them
    (the settings window, 2026-11-17)."""
    native.raise_window(dialog)
    activate = getattr(native, 'activate', None)
    if activate is not None:
        activate(dialog)


def save_path(parent, native, title, suggested, filter_):
    """A path to save to, chosen by the player, or '' where they cancelled."""
    dialog = QFileDialog(parent, title, str(suggested), filter_)
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.selectFile(str(suggested))
    return _chosen(on_top(dialog, native))


def open_path(parent, native, title, folder, filter_):
    """A file to open, chosen by the player, or '' where they cancelled."""
    dialog = QFileDialog(parent, title, str(folder), filter_)
    dialog.setAcceptMode(QFileDialog.AcceptOpen)
    dialog.setFileMode(QFileDialog.ExistingFile)
    return _chosen(on_top(dialog, native))


def _chosen(dialog):
    if dialog.exec() != QFileDialog.Accepted:
        return ''
    files = dialog.selectedFiles()
    return files[0] if files else ''


def warn(parent, native, text):
    """A warning with an OK button, above TurboHUD's windows."""
    box = QMessageBox(QMessageBox.Warning, 'TurboHUD', text, QMessageBox.Ok, parent)
    on_top(box, native).exec()


PACK_IMAGES = 'Put my images in the file'
PACK_FONTS = 'Put my fonts in the file'
PACK_FONTS_NOTE = (
    'Tick this only if the licence of the font lets you pass it on: many bought fonts do not. Without it the other player sees'
    ' the system font there until they add the same font.'
)


class PackWindow(QDialog):
    """Asked before a layout with the player's own images or fonts is saved to a file: which of them go into it. `images` and
    `fonts`: what each has, in words ('' : none, no tick). The images are ticked at first, the fonts never (their licences)."""

    def __init__(self, images, fonts, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Files of your own')
        self.setMinimumWidth(460)
        layout = QVBoxLayout(self)
        layout.addWidget(
            self._words(
                'This layout uses files of your own. For another player it looks the same only with them.'
            )
        )
        self.images = self.fonts = None
        if images:
            self.images = QCheckBox(PACK_IMAGES)
            self.images.setChecked(True)
            layout.addWidget(self.images)
            layout.addWidget(self._words(images, 26))
        if fonts:
            self.fonts = QCheckBox(PACK_FONTS)
            layout.addWidget(self.fonts)
            layout.addWidget(self._words(fonts, 26))
            layout.addWidget(self._words(PACK_FONTS_NOTE, 26))
        layout.addStretch(1)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel_button, self.go_button = QPushButton('Cancel'), QPushButton('Continue…')
        self.cancel_button.clicked.connect(self.reject)
        self.go_button.clicked.connect(self.accept)
        self.go_button.setDefault(True)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.go_button)
        layout.addLayout(buttons)

    @staticmethod
    def _words(text, indent=0):
        label = QLabel(text)
        label.setTextFormat(Qt.PlainText)  # file names, as they are
        label.setWordWrap(True)
        label.setIndent(indent)
        return label

    def chosen(self):
        """(whether the images go in, whether the fonts do)."""
        return tuple(box is not None and box.isChecked() for box in (self.images, self.fonts))


def ask_packed(parent, native, images, fonts):
    """PackWindow's answer; None where the player cancelled."""
    window = PackWindow(images, fonts, parent)
    return window.chosen() if on_top(window, native).exec() == QDialog.Accepted else None


__all__ = ['PackWindow', 'ask_packed', 'on_top', 'open_path', 'save_path', 'warn']
