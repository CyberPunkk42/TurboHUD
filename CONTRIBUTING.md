# Contributing to TurboHUD

Ideas, bug reports and improvements are welcome. TurboHUD is one official version, made for the Turbo
Sliders Unlimited community by CyberPunkk42, who decides what goes into it.

## Reporting a bug or an idea

Open an issue in this repository: say what you did, what you saw. Do not attach `turbohud.log`:
issues are public, and the log can hold player names and the folders on your computer. Send it to CyberPunk_42 on Discord as a
direct message instead (**Report a problem…** in the icon's menu opens its folder).

## Forks and changed versions

TurboHUD is free software under the GNU General Public License version 3 (`LICENSE`), with the
additional terms in `NOTICE.md`. You may fork it, change it, and share your changed version, as long
as:

- it stays under the GPL-3.0 with the same additional terms, with its source code available;
- it keeps the credit "TurboHUD by CyberPunkk42" and the copyright notice, also in its About window;
- it says clearly that it is changed, by whom and when, and is not presented as the official TurboHUD;
- it has another name and logo than TurboHUD's (it may say "based on TurboHUD by CyberPunkk42").

Improvements are most welcome back here, so every player gets them in the official TurboHUD.

## Proposing a change

Send it as a pull request or a patch to this repository. By proposing a change you confirm that it is
your own work (or that you may give it under these terms), you license it under the GPL-3.0 with
TurboHUD's additional terms, and you agree that CyberPunkk42 may also use, change and publish it as
part of TurboHUD under any other licence, now or later. Whether it goes in is CyberPunkk42's decision.

## The name

"TurboHUD" is the name of the official version in this repository only (`NOTICE.md`).

## Developing

### Run from the source
Needs Python 3.10 or later and a copy of this repository. The start script sets up Qt (PySide6, from
`requirements.txt`) in `.buildtools/venv` on the first run, which takes a minute; later starts are
quick. It takes the same options as the built app (`--toggle`, `--quit` and so on, see the User
Guide's section 7).
- macOS, Linux: in a terminal, in the repository folder: `sh run_turbohud.sh`
- Windows: in a command prompt, in the repository folder: `run_turbohud.cmd`

The terminal shows TurboHUD's log while it runs; Ctrl+C there quits it. On Linux, live race data from
the source needs TSU's Launch Options in Steam set to
`python3 /home/<user>/<folder>/TurboHUD/tsu_memory_probe.py %command%` (with the path
to your copy; `sh run_turbohud.sh --launch-option` prints it).

### Tests and formatting
Once the start script has set up `.buildtools/venv`:
- tests: `.buildtools/venv/bin/python -B tools/run_tests.py` (Windows:
  `.buildtools\venv\Scripts\python.exe -B tools/run_tests.py`): the tests your changes since `main`
  reach, many at once; `--all` for every test, `--list` to see which would run. Not in one process
  (`unittest discover`): there the tests change Qt's fonts for each other and some fail. On Linux without a screen add `QT_QPA_PLATFORM=offscreen` in front;
- Ruff, in its own environment: `.buildtools/ruff-venv/bin/ruff check .` and `ruff format --check .`
  (settings in `pyproject.toml`).

Every change comes with tests, and all of them pass before it is proposed. `tests/test_guides.py`
fails when something the app shows is missing from `QUICK_START.md` or `USER_GUIDE.md`: a change a
player can see updates the guides in the same change.

What a player can notice also gets a line in `turbohud/core/news.py`, the **What's new…** window: in its top entry, or a new one after a release.

### Builds and releases
- A build for trying a change: `python tools/build_app.py --smoke` with `requirements-build.txt`
  installed, on the system the build is for (the Rust reader for Windows and the Mac first with
  `sh tools/get_rust.sh`). The Linux build is made in an Ubuntu 22.04 container with
  `sh tools/build_linux.sh <version>`, so it starts on glibc 2.35 and newer.
- Releases are made only by the owner: a tag `vYYYY.MM.DD` (or `.N` for a further one that day) on
  `main` starts `.github/workflows/build.yml`, which runs the tests and builds and smoke-tests
  TurboHUD on GitHub's Windows, macOS and Ubuntu machines, and drafts a release with the three
  downloads; the owner publishes it.

### Where things are
| Folder | What is in it |
|---|---|
| `turbohud/` | the app: `core/` (the race, layouts, settings, install), `tsu/` (reading the game), `hud/` (drawing), `overlay/` (windows per system) |
| `tests/` | the tests, one file per module or topic |
| `reader/` | the Rust reader that reads TSU beside it on Windows and in the Mac's CrossOver bottle |
| `assets/` | the icon, fonts, shipped layouts and the preview race |
| `tools/` | build, release and maintenance scripts |
| `packaging/` | the read-me texts that go into the downloads |
| `experiments/` | probes and measurements of the game (findings in `experiments/README.md`) |
| `docs/` | `HOW_IT_WORKS.md` (how and why), `BACKLOG.md` (open work), `CHANGELOG.md` (every change; earlier months in `changelog/`), screenshots |

`AGENTS.md` holds the project's rules for AI agents, which are the same as for anyone working on it.
