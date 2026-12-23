# TurboHUD — notes for AI agents

TurboHUD is a tool for Turbo Sliders Unlimited (TSU): a HUD overlay on top of the running game
(lap times, fuel and tires, standings, a track map and more). Stack: Python with Qt (PySide6),
shipped as a bundled app for Windows, macOS and Linux (`docs/HOW_IT_WORKS.md`). The app is in
`turbohud/` (start: `launch_turbohud.py`, or `run_turbohud.sh` / `run_turbohud.cmd`); builds come
from `tools/build_app.py`; releases on GitHub from `.github/workflows/build.yml`, started by a
release tag (ask the owner before pushing one). The licence is the GPL-3.0 (`LICENSE`), with the owner's
credit and the name kept by the additional terms in `NOTICE.md`; keep both, and the About box's credit.

`AGENTS.local.md`, if it is there, holds the owner's private notes about their own machines and
setup (not on GitHub): read it too, and follow it where it is more specific.

## Start here
1. Read `RESUME.md`: the current state, what to try next and working notes.
2. Read `docs/BACKLOG.md`: open items ordered by value, and ideas for later.
3. As needed: `docs/HOW_IT_WORKS.md` (how it works, the stack, the code layout),
   `docs/CHANGELOG.md` (every change, newest first; earlier months in `docs/changelog/`), `experiments/README.md` (probe results and
   race measurements).

## The documents
Each thing is written once, in one place; link to it instead of copying it.
- For players (ship in every download): `README.md`, `QUICK_START.md`, `USER_GUIDE.md`.
- `RESUME.md`: short (about a page): the current state and what to try next. No history.
- `docs/BACKLOG.md`: open work only, a few lines per item; a finished item leaves it, and ideas
  not planned go under "Nice to have".
- `docs/CHANGELOG.md`: the only history, the current month; when a month is over, its entries move
  to `docs/changelog/<year>-<month>.md`, linked from the top of `docs/CHANGELOG.md`.
- `docs/HOW_IT_WORKS.md`: how TurboHUD works, why it is built as it is, and where the code is.
- `experiments/README.md`: what the probes and measurements found.
Make no new document without asking the owner.

## GitHub
- The repository is `https://github.com/CyberPunkk42/TurboHUD.git` (public). Push only to the
  remote with that URL; only `main` after the owner merged into it, and branches the owner asks
  for. Never force-push, never change the repository's visibility or settings (the owner decides
  those), never use `gh`.
- Every commit's author and committer is `CyberPunkk42`
  `<203462244+CyberPunkk42@users.noreply.github.com>` (set in each clone's `user.name` and
  `user.email`).

## The system and the game
- Never change the operating system's or the desktop's configuration. Anything system-specific
  must affect only TurboHUD itself: settings inside its own process, or runtime requests aimed at
  TurboHUD's own windows. On Hyprland, TurboHUD adds its shortcuts to the live keymap while it runs
  (never its files) and removes exactly those at quit (`turbohud/overlay/hyprland.py`); don't widen
  the set of keys without asking.
- Read TSU's files only; never write to the game's folders. Test on copies.

## Personal data: never in commits
No Steam ID, user name, computer name, real name or personal email may appear in any commit (files,
messages, author or committer): the repository is public.
- TSU writes the player's Steam ID into every exported paint job as `exportId`, so never commit
  real liveries or other game data. `samples/` stays local (gitignored).
- In fixtures, use the placeholder ID `76561197960265728`. In docs and logs, write `<SteamID>` and
  `<user>`, also in file paths (Windows paths with `%USERPROFILE%`). Code reads the real ID at
  runtime.
- Other players' names (drivers seen in races, logs and recordings, testers' in-game names) never
  go into tracked files or commit messages either: in notes write "a car" or "a driver", in tests
  made-up names. The pre-push hook does not know them, so check by hand.
- A Git pre-push hook blocks any push containing the owner's personal terms, also inside `.zip` and
  `.z` files, in commit messages and in the author and committer. Its terms are worked out on the
  machine, never stored in the repository. Install it in every clone with
  `python3 -B tools/privacy_check.py --install` (Windows: `py -3`), and never bypass it
  (`--no-verify`).

## Branches and approval
The owner approves every change by merging it locally. There are no pull requests.
- Never commit to `main`. Never merge into `main` yourself unless the owner says so for that
  branch.
- Start each task from `main`: `git switch main`, then `git switch -c <type>/<short-name>`. Types:
  `feature/`, `fix/`, `docs/`, `chore/`. Keep one task (usually one backlog item) per branch.
- On the branch: make the change, run the checks below, commit. Then stop and tell the owner the
  branch name and:
  - what changed and why, naming the backlog item
  - how it was verified
  - anything not verified, or that the owner should try by hand
- Fixes requested in review go on the same branch as further commits.
- After the owner approves: `git switch main`, `git merge --no-ff <branch>`, `git branch -d <branch>`.
- Releases come from a tag `vYYYY.MM.DD[.N]` on `main` (the workflow builds all three systems and
  drafts the release, which the owner publishes); ask before pushing a tag. Local builds with
  `tools/build_app.py` (Linux: `tools/build_linux.sh`) are for trying a change.

## Working rules
- When something is finished, in the same branch as the work:
  - update the backlog (remove what is done, shorten what is left)
  - keep `RESUME.md`'s "Current state" and "To try next" true and short
  - add one dated entry at the top of `docs/CHANGELOG.md`, and nowhere else
- The players' guides, `QUICK_START.md` (one page) and `USER_GUIDE.md` (every section, menu item,
  button and option), ship in every download (`GUIDES` in `tools/build_app.py`). Any change a
  player can see or use (a section, option, menu item, button, shortcut, command, colour meaning,
  file) updates both, as far as each covers it, in the same branch, and `README.md` where it says
  the same. `tests/test_guides.py` fails when a name the app shows is missing from a guide; it
  cannot tell a wrong explanation, so reread the changed part.
- New or changed behavior gets tests in the same branch. Tests use temporary folders and never
  real liveries. The tests a change reaches must pass before committing; every test before a
  release tag.
- Run the tests with the environment with PySide6 that `run_turbohud.sh` / `run_turbohud.cmd` sets
  up: `.buildtools/venv/bin/python -B tools/run_tests.py` on macOS and Linux,
  `.buildtools\venv\Scripts\python.exe -B tools/run_tests.py` on Windows (a Python without PySide6
  fails the Qt tests). It runs only the tests the branch's changes reach (what it changed since
  `main`, committed or not), many at once; `--all` runs every test, `--list` says which it would run. Use `--all` only
  before a release tag, or when the runner itself changed. After a merge, run nothing again if `main` is then the very
  tree tested on the branch (`git diff --quiet <branch> main`); else what the merge brought together
  (`--base` the branch).
- Line endings: `.gitattributes` stores files byte for byte. Keep each file's endings when editing;
  a script that reads and writes text can silently convert a whole file (`git diff --stat` shows
  it).
- Formatting: Ruff, with settings in `pyproject.toml` (quotes are kept as written). Ruff lives only
  in a `.buildtools/` tools environment, never in the app.
- Project skill: `senior-engineer` (in `.claude/skills` and `.agents/skills`).
