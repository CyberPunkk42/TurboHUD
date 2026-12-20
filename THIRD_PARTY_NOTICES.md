# Third-party software in TurboHUD

TurboHUD itself is under the GNU General Public License version 3 (`LICENSE`), with the additional
terms in `NOTICE.md`. The download also
holds other people's software, each under its own licence, which TurboHUD's licence does not change.
Their licence texts are in the `licenses` folder beside this file (in the source: `licenses/`).

## Qt for Python (PySide6, Shiboken6) and Qt 6

TurboHUD's windows are made with Qt for Python and Qt, by The Qt Company Ltd. and other contributors,
used under the GNU Lesser General Public License version 3 (`licenses/LGPL-3.0.txt`, which adds to the
GNU General Public License version 3, `licenses/GPL-3.0.txt`). They are not changed. They are separate
library files in the download (in `_internal`, on the Mac inside `TurboHUD.app`), so they can be
replaced with other builds of the same version. Their source code: https://code.qt.io and
https://download.qt.io (Qt), https://pypi.org/project/PySide6/ (Qt for Python).

## Python

TurboHUD runs on Python, Copyright (c) 2001 Python Software Foundation; All Rights Reserved. Used under
the Python Software Foundation License (`licenses/Python-LICENSE.txt`). Source: https://www.python.org

## SDL

The controller's rumble uses SDL (Simple DirectMedia Layer) 2, Copyright (C) 1997-2025 Sam Lantinga, under the
zlib licence (`licenses/SDL-LICENSE.txt`), not changed: the one library file from the package pysdl2-dll
(https://pypi.org/project/pysdl2-dll/). Source: https://www.libsdl.org

## PyInstaller

The download is built with PyInstaller (https://pyinstaller.org). Its bootloader, which starts
TurboHUD, is under the GNU General Public License version 2 with an exception that lets programs built
with it be passed on under their own terms.

## Fonts

The fonts TurboHUD ships are under the SIL Open Font License 1.1 or the Apache License 2.0; each font,
its authors and its licence text are listed in `assets/fonts` (`README.txt`, `OFL.txt`,
`Apache-2.0.txt`), which is in the download too.

## System libraries (Linux)

The Linux download also holds libraries from Ubuntu 22.04 that Qt needs (such as GLib, FreeType,
fontconfig, libxcb, ICU, OpenSSL and the C++ runtime), each under its own open-source licence (LGPL,
MIT, BSD-style and others), not changed. Their licences and source: https://packages.ubuntu.com
(jammy).

## Microsoft Visual C++ runtime (Windows)

The Windows download holds Microsoft's Visual C++ runtime library that Python needs, passed on as
Microsoft allows for it.

## Turbo Sliders Unlimited

TurboHUD is made by a player and is not affiliated with or endorsed by the makers of Turbo Sliders
Unlimited. It holds no part of the game; "Turbo Sliders Unlimited" is named only to say what TurboHUD
works with.
