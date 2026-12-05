# Contributing to TurboHUD

Ideas, bug reports and improvements are welcome. TurboHUD is one official version, made for the Turbo
Sliders Unlimited community by CyberPunkk42, who decides what goes into it.

## Reporting a bug or an idea

Open an issue in this repository: say what you did, what you saw, and add `turbohud.log` (see "Reporting
a problem" in `USER_GUIDE.md`). The log can hold player names and the folders on your computer: look
through it first.

## Changing your own copy

TurboHUD's licence (`LICENSE.md`, PolyForm Strict 1.0.0) lets you use it, read its code and pass on
unchanged copies of an official download, but not change it. On top of that, CyberPunkk42 gives you
these two permissions. Under both, you may copy this repository (a fork or a clone) and change your
copy:

- **Personal experiments:** to learn, try ideas and run your changed TurboHUD yourself, on your own
  computers, for noncommercial purposes.
- **Proposals:** to propose your changes for TurboHUD, as a pull request or a patch sent to this
  repository.

Either way, your changed copy, its code and its builds stay with you: you may not publish, share or hand
them out in any other way, and you may not release a HUD or other program of your own made from
TurboHUD's code. Making your own HUD from scratch is of course yours to do, and you are welcome to learn
from how TurboHUD works; just do not copy its code into it.

## Proposing a change

By proposing a change you confirm that it is your own work (or that you may give it under these terms),
and you agree that CyberPunkk42 may use, change and publish it as part of TurboHUD under any licence,
now or later. Whether it goes in is CyberPunkk42's decision.

## The name

"TurboHUD" is the name of the official version in this repository only.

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
- tests: `.buildtools/venv/bin/python -B -m unittest discover -s tests` (Windows:
  `.buildtools\venv\Scripts\python.exe -B -m unittest discover -s tests`); on Linux without a screen
  add `QT_QPA_PLATFORM=offscreen` in front;
- Ruff, in its own environment: `.buildtools/ruff-venv/bin/ruff check .` and `ruff format --check .`
  (settings in `pyproject.toml`).

Every change comes with tests, and all of them pass before it is proposed. `tests/test_guides.py`
fails when something the app shows is missing from `QUICK_START.md` or `USER_GUIDE.md`: a change a
player can see updates the guides in the same change.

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
