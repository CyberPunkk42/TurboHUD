# Changelog

Every finished change, newest first: what changed, why, how it was checked and what was not.
Each branch adds its dated entry at the top. Where things stand now: `RESUME.md`; what is open:
`docs/BACKLOG.md`.

- 2026-12-05: The licence is now the GPL-3.0, with the owner's credit kept (`chore/license-gpl`), chosen by the user:
  `LICENSE` is the GNU General Public License version 3, unchanged (GitHub shows it as GPL-3.0), and `NOTICE.md`
  (new) holds the copyright `Copyright (C) 2026 CyberPunkk42`, the GPL's notice and three additional terms its
  section 7 allows: every copy and changed version keeps the credit "TurboHUD by CyberPunkk42" and the copyright,
  also in its About window (7(b)); a changed version says it is changed and is not presented as the official
  TurboHUD (7(c)); no rights to the name "TurboHUD" or its logo, so a changed version uses another name (7(e)).
  About now shows the credit, the copyright, the licence with no warranty, and where the source is (as section 5(d)
  asks of a program with a user interface). `CONTRIBUTING.md` allows forks under those terms; contributors license
  their change under the GPL-3.0 and let the owner use it under any licence. Every download holds `License.txt`
  (the GPL) and `Notice.txt`. README, both guides, the third-party notice, AGENTS.md and RESUME say so; PolyForm
  Strict (`LICENSE.md`) is gone. Tests: the GPL text unchanged, the notice's terms, About's notices, `Notice.txt` in
  the downloads. All tests pass on Linux, Ruff clean. Seen on the user's Hyprland: the About box with them.
- 2026-12-05: A README for players (`docs/player-readme`), asked for by the user now that the repository is public:
  `README.md` is now what a player needs on GitHub (what TurboHUD shows, with a picture of the Race layout; the
  downloads on the Releases page; install on each system; live race data in short; first steps and keys; the guides;
  problems and ideas as issues; the licence), 96 lines instead of 243. What only it said moved: live race data on
  each system (the Linux probe, the Mac's reader and D3DMetal, Windows), other Linux desktops with one's own keys, and
  the theme by hand into `USER_GUIDE.md` (new section 9); running from the source, the tests, Ruff, builds, releases
  and a map of the folders into `CONTRIBUTING.md` ("Developing"). No code changed; all tests pass.
- 2026-12-05: The install tests on Windows (`fix/ci-tests-windows`): the release workflow's Windows tests (their log sent
  by the user) failed in 5 install tests that check the Linux and Mac steps with paths written for those systems;
  on Windows Python writes them with backslashes and a drive letter. The tests now expect the paths as the system
  running them writes them (the desktop entry's quoted Exec line, the app's path); the code is unchanged. All 1814
  tests pass on Linux (17 skipped), Ruff clean; the Windows run is to come with the next tag.
- 2026-12-05: The agent notes split into public and private (`chore/agents-public-private`), chosen by the user now that
  the repository is public: `AGENTS.md` keeps the project's rules (documents, GitHub, personal data, branches,
  working rules), useful to anyone's agent, and no longer describes the owner's machines, remotes, game-data folders
  or privacy-check terms; it dropped a line saying the public account name contains a machine's user name. Those
  notes moved to `AGENTS.local.md`, gitignored and loaded by `CLAUDE.md` beside `AGENTS.md`, to be copied by hand to
  each of the owner's machines. Two outdated lines corrected ("public later"; releases made locally). Older versions
  stay in the history, which is not rewritten. No code changed; all tests pass.
- 2026-12-05: The release workflow's tests (`fix/ci-tests`): the first release tag (`v2026.12.05.10`) stopped at the
  tests on Ubuntu and Windows (the Mac built), so no draft release was made. Reproduced in the Ubuntu 22.04
  container with Python 3.13: `test_a_text_image_is_kept_for_each_font` compared the widths of "Player" in two
  fonts, the same 73 px on a fresh system with few fonts; it now checks that each font keeps its own image. The
  Windows failure could not be read without logging in to GitHub, so a failed test now also goes into the run's
  annotations (its name and traceback), readable by anyone. All 1814 tests pass on Linux and in the Ubuntu 22.04
  container (17 skipped), Ruff clean. Windows not yet seen.
- 2026-12-05: Ready for releases on GitHub (`chore/github-releases`), asked for by the user: releases for Windows, Linux
  and macOS. The workflow's release tag (`vYYYY.MM.DD[.N]`) builds all three on GitHub's machines and drafts a
  release; its Windows build now gets the Rust reader first (`tools/get_rust.sh` in Git Bash), which it lacked, so
  the Windows download would have read TSU in Python. The README points to the Releases page as the official
  downloads. The repository was found public (forked since 2026-11-13), so AGENTS.md, RESUME and HOW_IT_WORKS no
  longer say private. Not yet run: the first tag waits for the user.
- 2026-12-05: Personal experiments allowed (`chore/license-personal-experiments`), asked for by the user after a player
  asked to fork TurboHUD to experiment with a HUD of their own: `CONTRIBUTING.md` now gives two permissions to copy
  the repository and change one's copy, for personal experiments (run by oneself, noncommercial) and for proposals,
  with the changed copy, its code and builds never shared, and no program of one's own released from TurboHUD's
  code; a HUD made from scratch stays free to make. `LICENSE.md`'s header points to both; README, User Guide and
  RESUME say so. Tests: both permissions and the no-sharing rule. All tests pass on Linux, Ruff clean.
- 2026-12-05: The licence made level 1 (`chore/license-strict`), chosen by the user: the PolyForm Strict License 1.0.0
  in place of PolyForm Noncommercial, so TurboHUD may be used for free for any noncommercial purpose and its code
  read, but not shared, changed or sold: one official version, the owner's. `CONTRIBUTING.md` (new) gives the extra
  permission to copy the repository and make changes only to propose them here, with contributors agreeing their
  change may be used in TurboHUD under any licence. `LICENSE.md` holds the publisher's text unchanged under the
  copyright line, with an additional permission above it (asked for by the user): unchanged copies of an official
  download may be passed on, for free only, with all their files. README, both guides, the third-party notice and
  RESUME say so. No build had gone out under the
  noncommercial licence (only the user's own 2026.12.05.8). Tests: the licence and the contributing permission. All
  tests pass on Linux, Ruff clean.
- 2026-12-05: Readable About and warning boxes (`fix/readable-dialogs`), reported by the user on Omarchy: About,
  opened from Settings, was white text on a light beige background, barely readable. A box opened from a TurboHUD
  window (Settings, Layouts, the move-mode panel) took over that window's style sheet, whose white labels are meant
  for its dark background, while the box kept the light background of the system's look; from the tray menu (no
  window behind it) it was fine. Now every box going through `dialogs.on_top` (About, the warnings of Export, Import,
  Save design and Add font, the file windows) keeps its own text colour (`OWN_TEXT_COLOUR`). Test: a box from a
  window with white labels has its own text colour, on Linux and the Mac (fails without the fix). All 1814 tests
  pass on Linux (17 skipped), Ruff clean. Seen on the user's Hyprland: About from the real Settings window, black on
  light grey.
- 2026-12-05: A licence (`chore/license`), chosen by the user: the PolyForm Noncommercial License 1.0.0 (`LICENSE.md`,
  the publisher's text unchanged under the Required Notice `Copyright (c) 2026 CyberPunkk42`), so the community may
  use, share and change TurboHUD as long as nobody makes money from it; the README adds that forks must use another
  name than TurboHUD and say they are not the official one, and that TurboHUD is not affiliated with TSU's makers.
  `THIRD_PARTY_NOTICES.md` names the other software in the download (Qt for Python and Qt under LGPL-3.0, Python,
  PyInstaller's bootloader, the fonts, Ubuntu's libraries on Linux, Microsoft's runtime on Windows), with the LGPL,
  GPL and Python licence texts in `licenses/` (from gnu.org and Python's repository). Every download now holds
  `License.txt`, `Third-Party Notices.txt` and `licenses/`. Guides and README updated. Tests: the licence and its
  notice, every licence the notice names ships, and the zip, tar and disk image hold them. All 1813 tests pass on
  Linux (17 skipped), Ruff clean. Not legal advice; not yet in a build.
- 2026-12-05: Place labels found again after move mode ends and begins (`fix/place-tags-reused-addresses`), reported
  by the user with build 2026.12.05.6: started from the launcher (which switches the running TurboHUD to move mode),
  4 place labels stood in the middle of the screen, "not found" in the log. Locked, the labels close; in move mode
  again they are new windows, and Hyprland had given them each other's old addresses. TurboHUD still held the old
  ones, so each label's new window counted as taken by another (the `taken` of the fix before) and none was found.
  Now a window's address is forgotten as it is shown again (`Native.raise_window`) and found anew. Test: two windows
  shown again at swapped addresses each find their own (fails without the fix). All 1811 tests pass on Linux (17
  skipped), Ruff clean. Seen on the user's Hyprland from the source folder: four rounds of move mode, lock and
  move mode again with layout loads, and a second start: all 17 labels by their sections each time, none not found.
- 2026-12-05: The documents brought up to date (`docs/after-place-tags`), asked for by the user: HOW_IT_WORKS says how
  TurboHUD finds its windows in Hyprland (by title, skipping those held by its other windows), and RESUME's latest
  entry covers this day's installing, uninstalling and place-label changes. The players' guides already said all of
  it (the label fix changes nothing a player reads). No code changed; all tests pass.
- 2026-12-05: No stray place labels in move mode on Hyprland (`fix/place-tags-found-wrong`), reported by the user:
  after loading and saving the layouts one by one, small empty windows with Hyprland's title bar stood in the middle of
  the screen in move mode, gone when locked. Every section's place label had the title "TurboHUD - Place", and
  TurboHUD finds a window in Hyprland by its title: a label opening again (a layout showing a hidden section, Battle or
  Watched driver) was found as another label, which was placed in its stead, and stayed where Hyprland opened it.
  Now each label has its section's name in its title, and a window already held by another of TurboHUD's shown
  windows is never taken (`hyprland.own_window`'s `taken`). Tests: two windows of one title each find their own, and
  a hidden one's window is free again. All 1810 tests pass on Linux (17 skipped), Ruff clean. Seen on the user's
  Hyprland, from the source folder: move mode, layouts 1 to 5 and back loaded, all 19 labels by their sections and
  none in the middle.
- 2026-12-05: A clean uninstall (`feature/clean-uninstall`), asked for by the user: the player must be able to remove
  TurboHUD cleanly. Uninstall was only in the tray menu of a running installed TurboHUD and always left the settings
  folder; Windows did not list TurboHUD in Settings > Apps; and the Steam line, which stops TSU starting once
  TurboHUD is gone, was only mentioned. Now the uninstall box has **Also remove my settings and layouts** (off by
  default; only a folder named TurboHUD is removed), names what goes, and on Linux shows the exact launch option to
  clear; **TurboHUD is uninstalled** confirms it. `TurboHUD --uninstall` does the same from a terminal, quitting a
  running TurboHUD first; on Windows the install adds an entry in Settings > Apps (the user's own registry, no
  administrator rights) whose Uninstall runs it. The removal helper also gets the environment from before
  PyInstaller. The uninstall boxes open in the middle of the main screen, as the install window (`show_on_main`,
  shared; the centre worked out again once shown, as a message box takes its size only then: seen on Hyprland). Guides, README, both read-mes and HOW_IT_WORKS updated. Tests: settings removed only when asked and
  only TurboHUD's, both folders really removed once the process ends, PowerShell for both, the Windows entry and its
  removal, the registry writes, `--uninstall` quitting a running one or stopping when it does not quit, the box and
  its tick. All 1808 tests pass on Linux (17 skipped), Ruff clean. Seen on the user's Hyprland: the box, with the
  Steam line and the tick, in the middle of the main screen (answered Cancel by the script; nothing removed). Not yet
  a real uninstall from a built app, nor tried on Windows and the Mac.
- 2026-12-05: The installed TurboHUD starts cleanly, and installing shows its progress (`fix/installed-copy-clean-start`),
  found by the user with build 2026.12.05.3: after **Install** the window vanished and nothing showed while the copy
  ran, so it seemed to hang; and the installed TurboHUD, started by the download, inherited its library and Qt plugin
  paths (`LD_LIBRARY_PATH`, `QT_PLUGIN_PATH` into the download), so its `hyprctl` did not start: no section placed
  or kept on top, no shortcuts. Now the installed copy starts with the environment from before PyInstaller
  (`system_env`, which also drops every other path into the bundle), and the window stays open while installing:
  **Installing…**, a progress bar by files copied (moving on the Mac, where `ditto` copies), then "TurboHUD is
  installed" and **Installed** for 1.5 s before the installed copy starts; it cannot be closed while copying. Guides
  updated. Tests: the clean environment for the start (Linux, Mac), paths into the bundle dropped, the copy's
  progress, the window while installing and after, a failed install. All 1796 tests pass on Linux (17 skipped),
  Ruff clean. Seen on the user's Hyprland, installing the real build into a scratch folder: the bar half-way, then
  installed. Not yet a full install from a new build.
- 2026-12-05: The documents brought up to date with installing (`docs/install-behaviour`), asked for by the user:
  `docs/HOW_IT_WORKS.md` says how a download starts the installed copy and what closing the window does; README and
  the Linux and Mac read-mes say both to players. No code changed; all tests pass.
- 2026-12-05: Closing the install window no longer saves **Don't ask again** (`fix/close-is-not-dont-ask`), asked for
  by the user: closed with the box ticked (X or Esc), it never asked again, and a player not knowing **Install
  TurboHUD…** in the tray menu might never see the offer again. Closing still runs TurboHUD from the download, as
  **Run from here** does, but the tick counts only with that button. Guides updated. Test: a window closed with the
  tick asks again. All tests pass on Linux, Ruff clean.
- 2026-12-05: Starting the download once TurboHUD is installed runs the installed copy (`feature/run-installed-copy`),
  asked for by the user: the download still offered to install when the same version was installed. Now, when the
  installed TurboHUD is the same version or newer (`2026.12.05.2` compared as numbers), the download opens no window,
  starts the installed one and quits; an older one gets the window with **Update**, none installed **Install**;
  `--install` still opens the window, and **Don't ask again** still runs the download itself. A double-click in
  Omarchy's file manager still starts no program (its own limit; other file managers, Explorer and Finder do).
  Guides, README updated. Tests: versions compared, same/newer/older/unknown/`dev`, `--install`. All 1790 tests pass
  on Linux (17 skipped), Ruff clean. Not yet seen in a built app.
- 2026-12-05: The install window in the middle of the main screen (`fix/install-window-main-screen`), asked for by
  the user: on Hyprland it opened on whichever screen had the focus, on the user's PC the small one above the game's,
  and went unseen (it was then closed, so TurboHUD ran from the download). Now it is centred on the largest screen
  (`hud.main_screen`, as for the first layout), stays on top, and on Hyprland is floated and placed there through the
  Native like TurboHUD's other windows taking clicks. Found while checking on Hyprland: Qt put the shown window back
  at (0, 0), so the centre is given again once it shows; and sized before showing, its wrapped text made it 231 px
  wide, so it is at least 560. Guide updated. Tests: the centre with the user's two screens either way round, one
  screen left of the origin, none; the window asking the desktop to place it there. All 1786 tests pass on Linux
  (17 skipped), Ruff clean. Checked on the user's Hyprland: the window, opened through the Native, at (2280, 577),
  560×286, the middle of the 5120×1440 screen. Not yet seen in a built app, nor on Windows and the Mac.
- 2026-12-05: TurboHUD installs itself (`feature/install-wizard`), asked for by the user: on Linux a double-click on
  the unpacked program did nothing (Omarchy's file manager starts no program that way), TurboHUD opens no window
  so a start that worked looked the same, and installing by hand took several steps on every system. Now the built
  app, started from elsewhere than its install folder, opens an install window: **Install** (or **Update**, with
  the installed version named) copies it to `%LOCALAPPDATA%\Programs\TurboHUD`, `~/.local/share/TurboHUD` or
  Applications (beside it first, renamed into place once whole; the player's files in `customization/` kept), adds
  a Start menu shortcut or an app-menu entry (with Move mode on or off and Quit), can start it at login (the Run
  key, an XDG autostart entry, a LaunchAgent), then starts the installed copy. On Linux it shows TSU's launch
  option for the installed copy with a **Copy** button; Steam's files are never written. **Run from here** skips it,
  with **Don't ask again**; the tray menu has **Install TurboHUD…** or, installed, **Uninstall TurboHUD…** (the
  entries at once, the folder once TurboHUD's process has ended; settings kept). `--install` opens the window. New
  options in Settings > Race: **Say when TurboHUD starts** (a tray message at each start, on by default) and
  **Start TurboHUD when I log in**. Guides, README and both read-mes updated; the guide test now also checks the
  install window and these labels. Tests: places per system, the offer, install, update with the player's files,
  a failed copy leaving the installed one, the Mac's `ditto`, launchers, start at login per system, uninstall and
  its wait for the process (run for real), the window, `--install`. All 1784 tests pass on Linux (17 skipped), Ruff
  clean. Also checked on Linux: today's real build installed into a scratch home over an older copy (a font of
  the player's kept; menu and autostart entries pass `desktop-file-validate`; the installed copy answers
  `--version`), the window drawn offscreen, and the app from the source for 8 s with its settings window opened.
  Not yet seen: the window in a built app, Windows (shortcut, Run key, deleting the folder after quitting) and the
  Mac (copy from the disk image, LaunchAgent).
- 2026-12-05: Build 2026.12.05 (`releases/TurboHUD-2026.12.05-macos-arm64.dmg`, 34.6 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` after pulling GitHub's main
  (the pit stop in the Gap, the Gap's own colour). Smoke test passed; the disk image's 221 files checked for the
  privacy terms, none. Tests on `main`: all 1738 pass on the Mac (16 skipped), Ruff clean.
- 2026-12-05: `RESUME.md` brought up to date (`docs/resume-pit-in-gap`): the pit stop in the Gap and the Gap's own
  colour added to its current state, and the state's date moved on. Docs only.
- 2026-12-04: A pit stop in the Standings' Gap (`feature/pit-in-gap`), asked for by the user: with only the names,
  the Gap and the Last lap shown, the time from pit entry to exit had nowhere to go (it took the Best lap's place,
  and a single lap column showed only one of the two times). Now, as F1's timing screens do, the Gap shows PIT and
  then the pit-lane time (`PIT 23.4`, yellow) during the stop and the hold after it, the Last lap the time standing
  in brackets, and the Best lap stays the best lap. Without the Gap: both lap columns as before; with only one of
  them, both times there, compact (`23.4 (4.2)`). A CUT, JUMP or DNF still wins. Room kept for each (`PIT 00.0` in
  the Gap, `00.0 (0.0)` in a lone lap column), so a stop moves nothing; with the user's settings the box is no
  wider. Built on `fix/gap-colour` (the Gap's own colour). Guide updated (it said the pit-lane time showed in the
  Last lap's place). Tests: each column set, before and after standing, a penalty over the pits, the room kept.
  All tests pass on Windows, Ruff clean. Not yet seen in a race.
- 2026-12-04: The Standings' Gap never purple (`fix/gap-colour`), asked for by the user: the Gap was drawn in the
  row's colour, so while watching with the Best column off it took the purple of the fastest lap holder's name.
  Now it has its own colour (`Row.lead_color`): white, the accent for your own row, as before otherwise; the purple
  stays on the name and the lap. Guide updated. Test: the gaps' colours while watching, with and without Best.
  All tests pass on Windows, Ruff clean. Not yet seen in a replay.
- 2026-12-04: The Standings' box ends at its last column (`fix/standings-box-width`), reported by the user: in a race
  without clan tags the box was wider than its text, plain to see in the new narrow view (58 px of 355 at text size
  20; 57 to 99 px in the full view). The box was made for every column that could show, the clan tag (`PROAM`) and
  the overall place included, while the drawing left those out when no driver had one (2026-11-15). Now
  `StandingsRoom` notes which of the two the event in view uses and the box gets room for those only. Without
  jumps: every other column keeps room for its widest text as before (a 20-letter name, L99, PIT, CUT, a lap time),
  so names, times and penalties move nothing; within an event the room only grows (a tagged driver who joins widens
  the box once, to the right, and it stays when they leave); a new event waits for its first rows with drivers and
  then fits once, never shrinking for an empty list. The room comes from facts about the drivers (`standings_facts`:
  classes, a driver in a class, a driver of no class with a clan tag), not from the rows on the screen, so each view
  works out its own from them at once: tried in move mode by the user, the full view's tags first made the narrow
  view, which shows none, as wide (545 px for 487 of text; now 483), and a view switched to after a tagged driver
  joined fits in one step, not two. Refitted before the rows are drawn, so no row is drawn in a box too narrow for it. Guide updated. Tests: grows once and stays, names and times change nothing, a new event
  waits for drivers then fits once, the room for every mix of drivers, columns and options exactly what the rows fill, and the box's width equals the drawn width without tags (narrow and full
  views). All tests pass on Windows, Ruff clean; TurboHUD started on Windows with a scratch settings folder (box 698
  px wide without tags, 834 before). Not yet seen in a race.
- 2026-12-04: The Standings' narrow view (`feature/standings-narrow-view`), asked for by the user: with every column
  shown the box is wide, so a second set of columns, ticked in a new row of Settings > Sections > Standings (Gap by
  default; the place and the name always show), and Ctrl+Shift+S to switch between the two at any time, the box
  refitted as for a column turned on or off. Not Tab, TSU's own key for its list: a system-wide shortcut takes its
  key from the game, and both lists would show at once. On Windows and the Mac a system shortcut, on Hyprland one
  more key in the live keymap (only where nothing else has it), elsewhere `--standings` on the command line; the
  tick in the settings window everywhere. Event-driven like the other shortcuts: nothing runs between presses. The
  view is kept in `settings.json` (`narrow_columns`, `standings_narrow`), the same for every preset (a preset keeps
  the usual columns). Guides updated. Tests: the settings kept and read back, the columns of each view, the
  command, the Hyprland keys (eight now), the settings window's row. All tests pass on Windows, Ruff clean;
  TurboHUD run on Windows with a scratch settings folder and Ctrl+Shift+S pressed twice: narrow, then full, each
  logged and saved. Not yet seen in a race, on the Mac or on Hyprland.
- 2026-12-04: XInput's structure 32 bits wide in its packet number on every system (`fix/xinput-structure-size`):
  `dwPacketNumber` was a `c_ulong`, 32 bits on Windows but 64 on macOS and Linux, so `test_xinput`'s size check
  failed there (24 bytes, not 16). Now `c_uint32`, a DWORD everywhere; no change on Windows, where XInput runs. All
  tests pass on the Mac; Ruff clean.
- 2026-12-04: Lap colours in the Standings and the Current lap (`feature/lap-colours`), asked for by the user. The
  Standings' Last lap column is purple while it is the fastest lap of the race (or class), green when it is the
  driver's own best, yellow (the accent) when slower than their best; it holds until that driver's next lap, and a
  purple lap turns green at once when someone goes faster, as the sectors do. The Current lap now counts in white
  (yellow before) and, for 6 s after the start line (`LAP_FLASH`, as the track map), holds the lap just ended in its
  colour (purple, green or yellow). Alone, or first to finish a lap, the first lap is purple. Guides and tooltips
  updated. Tests for both; all tests pass on the Mac (with `fix/xinput-structure-size`); Ruff clean. Not yet seen
  in a race.
- 2026-11-29: Fonts shipped with TurboHUD (`feature/shipped-fonts`), asked for by the user: seven free fonts in
  `assets/fonts` (BBH Bogle, Bebas Neue, Bungee, Orbitron, Oxanium and Teko under the SIL Open Font License, Roboto
  Black and Bold under Apache 2.0), with both licence texts and a read-me naming each font's copyright, go into every
  build and are in every font list beside the player's own (loaded from the app, never copied into
  `customization/fonts`, so they cannot be deleted by mistake). The other fonts the user had collected are commercial,
  personal-use only or of no stated licence, so they are not shipped: a public repository and the downloads would pass
  them on. Tests: the shipped fonts are listed before one's own, Qt loads them all, each one's own licence field says
  OFL or Apache and it is named in the read-me (so a non-free font added later fails), and the build takes the
  folder. All tests pass on Windows, Ruff clean; a Windows build holds them in `_internal/assets/fonts` and its smoke
  test passed. Not yet seen by hand in the font lists of a built app.
- 2026-11-29: The pedal bars swapped (`feature/brake-left`), asked for by the user: the brake bar on the left and
  the throttle bar on the right of the speed, in the order of the pedals under the feet, as sim racing HUDs have
  them (the other way round before). For everyone, no option; players see the bars change sides after updating.
  Guides updated; the bars' test now checks the new sides; all tests pass on Windows, Ruff clean; drawn off screen
  and looked at.
- 2026-11-29: The controller read directly on Windows too, and its stick for the steering bar
  (`feature/stick-steering`, on top of `feature/steering-bar`), asked for by the user: TSU gives steering in thirds
  (measured in a race), so the marker jumped. TurboHUD now reads the controller's left stick across (Linux: axis 0 of
  the joystick device, read already for the triggers; Windows: XInput, `turbohud/tsu/xinput.py`, the first connected
  of its four slots, looked for again every 3 s while none is, through ctypes with no install) and shows it while it
  is off the middle (a dead zone of a tenth); while it rests, TSU's own value, so a keyboard still shows. That also
  tells the devices apart for the log's `steering values seen:` lines. On Windows the throttle and brake bars now
  follow the triggers too (the greater of the trigger and TSU's value, as on Linux). Not on the Mac (CrossOver). Tests
  for the stick, the dead zone, the choice between stick and game, and XInput with a stand-in library; the Linux
  pad's tests now run on Windows too. Seen by the user on 2026-11-29: an XInput controller plugged in during a session
  was found (`controller: reading the triggers and stick of XInput controller 1`) and the marker went smooth. A Steam Controller is not seen by XInput (Steam gives it to the games it starts only),
  and TSU keeps no finer copy of the stick than its thirds (`experiments/tsu_controls_probe.py`, in a race): with it the
  bar stays in thirds. Which device the player uses now comes from TSU itself,
  `EventPlayer.m_localControls.m_joystickActive` (1 with the Steam Controller in use; `m_controlsSettings`, read before,
  was the wrong object), on every system, for the log's `steering values seen:` lines; with the keyboard active, a
  controller's stick is not shown.
- 2026-11-28: Steering in the speed section (`feature/steering-bar`), asked for by the user: an option (Settings >
  Sections and the tray's Options menu, off by default) that adds a bar below the speed, and below the rev lights where
  they are on, between the pedal bars. Its white marker sits in the middle going straight and swings left or right, to
  the bar's end at full lock. It shows the player's input, `TS.CarControls.steer`. First it showed how far the wheels
  are turned (`TS.RotationUpdater.m_steering`), for smoothness; in a race the user found it lagging (still turned after
  letting go: TSU eases the wheels towards the input and back), so the input comes first now, the wheels (over the
  car's `maxSteering`, which that race did not find: `full lock 1.0`) only where the input is no fraction. Read only
  while the option is on and the speed is shown. The log says which it reads (`steering: from the input`; a race on
  2026-11-29: the input, a float, and the user found it much more responsive). To learn how fine it is before reading
  the controller's stick itself (asked for by the user), the log lists the different values seen, a controller's apart
  from the keyboard's (`steering values seen: controller: N values, smallest step ...`), a minute into the steering and
  then every 5 minutes while new ones turn up, kept to see a game update change it. A race on 2026-11-29: 7 values,
  TSU's thirds (`-1, -0.6667, ..., 1`); TSU's own device flag (`PlayerControlsSettings.m_joystickActive`) read
  nothing there and was taken out again (the controller's stick itself is to tell the devices apart). Tests for the reading, the bar,
  the section's size and the setting; all pass on Windows, Ruff clean; the bar drawn off screen and looked at.
- 2026-11-28: Build 2026.11.28 (`releases/TurboHUD-2026.11.28-macos-arm64.dmg`, 34.1 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` after pulling GitHub's main
  (the Windows memory figure, the customization test fix). Smoke test passed; the app's 207 files checked for the
  privacy terms, none. Tests on `main`: all 1682 pass on the Mac (15 skipped), Ruff clean.
- 2026-11-28: A test passing on Windows again (`fix/windows-customization-test`). The names of the files moved from
  an old customization folder in the Mac's Applications (`move_old_customization`, for the log) had the system's own
  separator, so its test, written on the Mac, failed on Windows (`display_presets\2560x1440.json`). They now have /
  on every system. All tests pass on Windows; nothing a player sees changes (the move is the Mac's only).
- 2026-11-28: TurboHUD's memory on Windows, as Task Manager shows it (`fix/windows-memory-figure`, backlog item 10).
  The log's `memory:` line on Windows was the whole working set, with the pages shared with Windows and Qt's
  libraries, though its code said Task Manager's figure: 310 MB where Task Manager had 260 MB. It is now the private
  working set (`PrivateWorkingSetSize`, Windows 10 2004 and later; an older Windows still gets the whole working
  set). Also measured, on TSU's game update of that day (its class and field names, flags and tire constants checked
  against the new metadata, all unchanged): a race against AI and 18 minutes spectating AI read with no errors, and
  the memory levels off near 310 MB (`experiments/README.md`). Test: on Windows the figure is the private working set
  and below the whole. Not yet seen in a race with the new figure; online, Custom races and replays not yet tried on
  the game update.
- 2026-11-28: Seen working in races (`docs/confirmed-in-races`, the user's own tries): the font buttons in the Text
  tab, the radar zoom, steady standings, the preset in use in the layouts window, the colour-blind friendly and
  Legacy colours, Car status, Ungroup all, a preset loaded by hand kept for the session, Race Director mode (the
  battle warning and the watched driver's banner), the Recording and Spectating presets loading by themselves, a
  font per section and per preset, the banners, and TurboHUD's tire wear matching TSU's. Taken off `RESUME.md`'s
  To try next; Race Director mode marked seen in the backlog (item 8). Then five more: the tick boxes on Linux, Quit
  TurboHUD when TSU quits, the settings window's buttons on Linux, race reads on Linux with many cars (the page
  cache), and the customization folder in the built Mac app (taken off backlog item 14 too). Left to try: sections
  whole on Hyprland, a preset load on Hyprland, TurboHUD's memory. Docs only: nothing to test.
- 2026-11-28: Tick boxes readable on Linux (`fix/tick-boxes-readable`, reported by the user: the ticks looked faded). In
  move mode's panel and the settings window a tick is drawn in its label's colour, white there, inside a box of the
  desktop's own colour; with GTK's light colours (`QT_QPA_PLATFORMTHEME=gtk3` on the user's Omarchy) that was a
  white tick in a light box. Each tick box is now dark inside (`readable_tick`, the windows' navy), whatever the
  desktop's colours. Tests: with a light desktop palette every tick box of both windows is dark inside (fail without
  the fix). Checked by pictures of both windows with a light palette; not yet seen on the user's desktop.
- 2026-11-28: Sections whole again on Hyprland (`fix/hyprland-sections-clipped`, reported by the user: "only 10% of
  each section is visible"). Started over a workspace of tiled windows (no fullscreen TSU on it), each section's
  window was first tiled in among them, small (Qt warned of a "maximized or fullscreen" configure of size 0), then
  floated and sized by TurboHUD's requests; Hyprland and Qt both had the full size, but Hyprland kept showing only
  the first tile's corner of it (Nearby cars 215x108 of 524x275), for good. Over a fullscreen TSU, as in the races
  of 2026-11-27, it did not happen. Not caused by the builds of 2026-11-27 or 28: their code showed the same, as did
  placing without batches and with the window properties first; resizing each window 1 px and back healed it, and
  so does opening it floated. Sections now open with their size fixed for 0.5 s, as the windows taking clicks have
  since 2026-11-20, so Hyprland floats them at once (`FloatAtOpen` in `overlay/linux.py`). They had been left out
  as TurboHUD may size a section just after it opens; a size asked meanwhile is now kept by the section
  (`SectionWindow.asked_size`) and given to it as the moment ends, and a size from before it opened never counts,
  so a section resized by a drag is not sent back. Tests: a section held to its size as it opens and given the size
  asked meanwhile (fails without the fix); one resized by the desktop keeps it at its next opening. Checked on the
  user's Hyprland with a copy of their settings in move mode: every section whole, no configure warnings, no place
  changed. Not yet seen in a race, nor locked over TSU.
- 2026-11-28: Quit TurboHUD when TSU quits (`feature/quit-with-tsu`, asked for by drivers through the user). A new
  option in the settings window's Race tab, under a TurboHUD heading, off by default (`quit_with_tsu`). Once TSU has been
  read this session (any status but waiting for the game), TurboHUD quits after the game has been gone 10 s without a
  break (`turbohud/core/game_watch.py`, `GONE_FOR`), so a connection dropped and made again at once while TSU runs
  does not end it; started before TSU, it waits for it as before. Shown wherever TurboHUD reads TSU live. Tests: the
  watch (started before TSU, gone long enough, a quick reconnect, each status), the setting saved and loaded, the
  option in the Race tab under its heading. Checked on Linux with an isolated TurboHUD (own settings and runtime
  folders, offscreen, no Hyprland) and a stand-in probe: TSU seen, the probe ended, TurboHUD quit 10 s later with
  `TSU has quit: TurboHUD quits with it` in the log; with the option off, and with no TSU at all, it ran on. Not
  yet seen with the real TSU, nor on the Mac and Windows, where TSU's quitting comes through the reader.
- 2026-11-28: The settings window's buttons readable on Linux (`fix/settings-tab-buttons`, reported by the user).
  In the Look and Sections tabs, Reset colours, Smaller, Bigger, Add font..., Fonts folder..., the font list and the
  seconds boxes had no face, their dark text on the window's navy, while Close beneath the tabs had its own. Each
  tab's page was made see-through with a style rule without a selector, which Qt applies to everything inside it;
  the rule now names the page alone (`TAB_PAGE`). Tests: in the Look and Sections tabs the plain buttons, Close and
  the seconds boxes show a face, not the navy (fails without the fix). Checked by a picture of each tab with a light
  desktop palette, before and after; not yet seen on the user's desktop.
- 2026-11-27: Two tests that failed on Linux pass there (`fix/linux-flaky-tests`, asked for by the user). The dialog
  tests ran Qt's events once and expected the 0 ms timer that raises a dialog to have fired; on Linux it had not yet, so
  `test_a_warning_on_top_too` failed (the Mac test beside it had the same race). They now run the events until it has
  fired, for 2 s at most. The font test compared 'Playername' in a system monospace font and in the usual font,
  expecting more than 1 px between them; Liberation Mono came within 0.97 px, so it now compares narrow letters
  (`iiiiiiiiii`, 61 px apart there). Tests only, no change to the app. Checked: the full suite passes on Linux
  (1670 tests, 15 skipped), both modules three times in a row. Not run on Windows or the Mac.
- 2026-11-25: Presets load without the freeze on Hyprland (`fix/hyprland-batch-placing`, backlog item 11, asked for
  by the user). Each preset load froze the HUD 1.2-1.4 s (2026-11-20 log): each of 23 sections was placed with about
  14 hyprctl calls, each a process of its own (the monitors, then each command; on older Hyprland two a command). Now a
  window's commands go in one `hyprctl --batch` call (`Hyprland.dispatch_all`, an answer of one `ok` each, with or
  without lines between); where it is not taken in full, one by one as before, and where that works but the batch did
  not (an older Hyprland, or no batches) no batch again (`Hyprland: no batches` in the log). The monitor list is kept
  for a second (`MONITORS_KEPT`): one question for a whole preset. Tests: one call to place a window, both answer
  forms, the monitors asked once for 23 windows and again after a second, the fallback on older Hyprland and on one
  without batches, a refusal in a batch still reported. Not yet seen on Hyprland: whether its `--batch` takes the Lua
  commands, and how it words its answers, were not checked against a real one; if it does not, the log says so and
  placing works as before. A batch refused once while the same commands one by one work also ends the batches for
  the session (the old speed, never worse).
- 2026-11-25: Race reads on Linux through the page cache (`fix/batch-car-reads`, backlog item 12, asked for by the
  user). With about 20 cars a race read took 29-41 ms on Linux (3.4 ms hotlapping alone): every field of every car was
  its own trip to the memory probe, several hundred a read. The Mac and Windows have long read through
  `winmemory.PageCache`, each 4 KiB page once a read and the pages the read before used fetched in one request; Linux
  now does the same (`client.connect` returns a `CachedReader`). The probe has a new `read_pages` question (pages next
  to each other in one `process_vm_readv`, a read cut short counted as failed, `probe.read_whole`); a probe started
  before the update gets the pages through `read_many` in hex, and the log says so once. The cars' positions read
  together (`read_many`) still go straight to the probe, so they stay of the same moment. Tests: the probe's answer
  (order, neighbours in one read, a short read), the connection's pages and its fallback, `connect` through the cache,
  and 20 cars' fields costing one request from the second read on; against a real child process on Linux only. Not
  yet seen in a race on Linux (RESUME.md, To try next).
- 2026-11-24: The customization folder no longer goes into the Mac's Applications (`fix/mac-applications-customization-folder`,
  found while answering where the fonts folder is). With `TurboHUD.app` in Applications, `customization/` (layouts and
  fonts) was to be in the settings folder, but TurboHUD made it beside the app wherever it could write there, and an
  admin account can write to `/Applications`: the user's Mac had `/Applications/customization`. Now an app in
  `/Applications` or `~/Applications` (or a folder in them) keeps it in `~/Library/Application Support/TurboHUD`
  (`presets.custom_folder`), and at start `presets.move_old_customization` moves the player's files from the old one
  (a file of the same name in the new one kept), deletes TurboHUD's own there (read-mes, default layouts, .DS_Store)
  and the folder once empty. USER_GUIDE says where the folder is on the Mac. Tests: a folder in or inside
  Applications, the Applications folders only on the Mac, the move (a same-named file kept), only TurboHUD's own
  files, a folder beside the app elsewhere left alone. Not yet tried in a built app. The documents brought up to date
  (2026-11-25, asked for by the user): README and QUICK_START say where `customization/` is, README the font buttons
  in move mode's Text tab, HOW_IT_WORKS's code layout both changes, RESUME the state and both to try.
- 2026-11-24: Add font... and Fonts folder... in the move-mode panel's Text tab too (`feature/text-tab-font-buttons`,
  asked for by the user), after Global font's All global: the same buttons as in Settings > Look > Font, so a font is
  added from where the fonts are chosen. Add font... now works without the settings window open (its file window
  and warning above the panel), and starting move mode reads the fonts folder again, so files pasted there by hand
  are in the panel's font lists. USER_GUIDE and QUICK_START say so. Test: the two buttons in the panel ask for
  their action. Not yet tried by hand.
- 2026-11-21: The documents after the radar and standings changes (`docs/after-radar-and-standings`, asked for by
  the user). HOW_IT_WORKS: why a checkpoint time of 0 is taken as not yet written, and the radar's closest zoom
  (3.5 car lengths) in the sections table. experiments/README: the finding itself (a list read while TSU adds to
  it). The players' guides and README were already up to date.
- 2026-11-21: The radar zooms in less close (`feature/radar-zoom-least`, asked for by the user): at most to 3.5 car
  lengths behind and ahead (`race.RADAR_ZOOM_LEAST` 14 game units, was 10: 2.5 car lengths). USER_GUIDE says so.
  Test: the limit is 3.5 car lengths, and a car beside zooms to it. Not yet seen in a race.
- 2026-11-21: The standings no longer widen for a moment (`fix/unwritten-checkpoint-time`, reported by a tester with a
  video). The video, frame by frame: twice in lap 4, about 1.3 s apart, one car's gap to the leader showed -254.942
  (then -256.269) for two or three frames, and the wider text moved the Gap and Best columns out. The car's newest
  checkpoint time had been read as 0: read while TSU adds a time, its slot can still hold 0, and the gap was then
  0 minus the leader's time there (about the race clock). Now a lap's times stop before a time not yet written
  (`race.written_times`: 0 is a real time only at the very start of a race), the laps after it wait for the next
  read, and a finished lap read so is not kept but read again (`LapReader._checkpoint_times`, now one reader for the
  local and the other cars). Tests: a 0 at the end of the current lap, a whole lap not yet written, a finished lap
  read so and then written, a race starting at 0; the three reads fail without the fix. Not yet seen in a race.
- 2026-11-21: Screenshots of the user's presets (`docs/preset-screenshots`, asked for by the user):
  `docs/screenshots/presets/`, each of the five (Recording, Spectator/RD, Practice/Hotlapping, Race, Special Event)
  drawn as the whole 5120x1440 screen, at half size, with move mode's preview race: each section in the preset's
  place, size, text size, font and tint, the banners as they show when they come up. The Race preset also in
  colour-blind friendly and in Legacy colours. Drawn by TurboHUD's own code over a plain track-coloured
  background; each section with its own tint (One tint for each group not drawn). README links them.
- 2026-11-21: The documents checked against the app as it is, and screenshots (`docs/current-state`, asked for by
  the user). RESUME: the current state of 2026-11-21 (Car status, the colours, the settings tabs, the preset in
  use in the layouts window). HOW_IT_WORKS: the code map's settings window, painter and `layouts_window.py`.
  USER_GUIDE: the colour choices only in the settings window. experiments/README: where TSU's HUD colours came
  from (not in its files; read from a screenshot). New: `docs/screenshots/`, 33 pictures drawn by TurboHUD's own
  code: every section with move mode's preview race (its made-up drivers; the banners with no preview content as
  move mode's sample), Car status in colour-blind friendly and Legacy colours, each settings tab, both tabs of move
  mode's panel and the layouts window. README links them. Made on Windows in the system font; country flags show as
  codes without TSU's flag pictures.
- 2026-11-21: The layouts window says which preset is in use (`feature/layouts-current-preset`, asked for by the
  user: as move mode's panel does). The panel's line (`Preset: 3 Race`, `(changed)`, `Preset: none`) under the
  Presets heading too, in the same electric blue, bold, with the same tooltip: `MovePanel.set_current_preset`
  passes it on to `LayoutsWindow.set_current_preset`. USER_GUIDE says so. Test: the same text, style and tooltip
  as the panel's. Not yet seen in the app.
- 2026-11-21: Colour-blind and TSU Legacy colours, and the settings window in tabs (`feature/colour-options`,
  asked for by the user). Colour-blind friendly colours (the user's name for them): Off, All sections or Chosen sections (a tick for each), never
  the blue and yellow flags (`hud.colour_blind_for`). Each section draws in its colour map (`hud.COLOUR_BLIND`,
  the Okabe-Ito palette: green to sky blue, red to orange, purple to reddish purple, the two yellows) through
  `painter.colours` and `shaded`: text, level and pedal bars, the delta bar, sector bars, the radar, the track
  map's dots and the compass's needle. TSU Legacy colours: the bars of Car status, Fuel, Fuel to finish, Tire
  wear and Car health in TSU's own HUD colours, each value in its colour whatever is left (`hud.LEGACY_BARS`:
  health #783c37, tires #3a7878, fuel #807927, read from the user's screenshot of TSU's HUD; not in TSU's
  files, an IL2CPP build that names no HUD colour); colour-blind colours win where both are on
  (`hud.legacy_for`). Car status's rows say which value their bar shows. Settings: `colour_blind`,
  `colour_blind_sections`, `legacy_colours`. The settings window in tabs Look (text colours, size and font,
  the look options), Colours, Sections (standings, sections, radar, flags) and Race (reads a second, More),
  styled as move mode's panel; Reset colours moved to the text colours. Also: a comment `ruff` had stuck to
  `off_where_left_out`'s return put back. Guides and README say so. Tests: which sections get which colours,
  the maps, the settings kept, the Colours tab's choices, a bar drawn green, sky blue and teal. Not yet seen
  over TSU.
- 2026-11-20: Car status (`feature/car-status`, asked for by the user: the four car sections in one box, as they
  usually sit together and could not be made the same size). A new text section with Health, Tires, Fuel and
  Fuel to finish (the user's order), one row each at one text size, a level bar right under each of the first
  three (`Row.level`: `_content` leaves room for it, `hud.row_bars` places it where a section's own bar goes,
  `SectionWindow` draws it). Only the rows the event has, from the top (`race.car_status_rows`), the tint ending
  just below the last row shown so the empty room is see-through (`Section.tint_to_rows`, `hud.tint_height`; the
  box keeps its size, the user's choice). The four separate sections stay; Car status is off where no layout says (`hud.OFF_AT_FIRST`), placed at the Fuel
  section's spot (`app.in_fuels_place`, first start and existing layouts), and a preset saved without it hides
  it (`hud.off_where_left_out`), so it is not shown beside the four. Built on `fix/wide-laps-same-size`. Guides,
  README and HOW_IT_WORKS say so. Tests: the order and bars, only the rows there, the room and place of a bar,
  bars drawn green and red under their rows, one text size with many laps, off at first at Fuel's place, an
  older preset hiding it. Not yet seen in the app.
- 2026-11-20: Fuel, Tire wear and Fuel to finish keep their text size with many laps (`fix/wide-laps-same-size`,
  reported by the user: the four car sections could not be made to look the same size). A live text wider than
  the section's sample is drawn smaller to fit its box, and the samples had room for `~10.0 laps`, so tires
  lasting `~100.0 laps` (or a big fuel margin) drew smaller than the rest. The samples now have room for `100.0`
  (`hud.WIDE_LAPS`) and from 100 laps on the count is whole (`race.laps_number`), so up to 9999 laps the text
  keeps its size; boxes are a digit wider. USER_GUIDE says so. Tests: the widest texts fit at three text sizes,
  the lap formats. Not yet seen in the app.
- 2026-11-20: How to build TurboHUD, by example (`docs/building`, asked for by the user): a section in
  `docs/HOW_IT_WORKS.md` with the steps and commands for Windows, macOS and Linux, from `tools/build_app.py`,
  `get_rust.sh`, `get_mac_python.sh` and `build_linux.sh` (the Mac pinned-Python route marked not yet tried).
- 2026-11-20: RESUME.md's list shortened (`docs/resume-shorter`, asked for by the user): 22 items to 8 short ones,
  what to try next on Linux; the checks on the Mac and Windows and the rare cases not yet seen went to backlog item
  14, each one's details staying in its changelog entry.
- 2026-11-20: The documents checked against today's changes (`docs/up-to-date`, asked for by the user). README.md:
  a preset loaded by hand kept for the session, and the log's memory lines; USER_GUIDE.md: the memory lines and
  TURBOHUD_TRACE_MEMORY=1 where it says how to report a problem; HOW_IT_WORKS: `memory.py` in the code map.
- 2026-11-20: The compass hidden for now (`feature/compass-hidden`, asked for by the user: not for players yet, the
  implementation kept). `hud.COMPASS_AVAILABLE = False` leaves it out of RACE_SECTIONS (all of them are
  EVERY_RACE_SECTION), so it gets no window, no row in move mode's panel and none of its two options in the
  settings window or the icon's menu. Its places stay: `save` and `save_preset` keep the places of sections not
  offered now, so preset 5's compass comes back with it. Its tooltip now says north is from the sun. Taken out of
  README.md, QUICK_START.md and USER_GUIDE.md (their text is in commit 89cacf1, backlog item 13); HOW_IT_WORKS
  marks it hidden. Tests: built but not offered, the drawing tests on the section itself, the lists of sections
  without it. All tests pass but the two that fail on this Linux PC before too. Not yet seen in the app.
- 2026-11-20: Ungroup all (`feature/ungroup-all`, asked for by the user): a button at the end of move mode's group
  row ("Same text size and width, group:") takes every section out of its group at once, one step for Undo
  (`ungroup_all` in `app.py`, `MovePanel.ungroup_all`); greyed out while no section is in a group. The guides say
  so. Tests: greyed out without a group, asks when clicked, greyed out again once ungrouped. Not yet seen in the app.
- 2026-11-20: The documents brought up to date (`docs/sweep-2026-11-20`, asked for by the user). RESUME.md: today's
  state, the to-try list numbered again with what was merged today on top (the Race preset at start seen on Linux),
  the two tests that fail on the Linux PC before any change. The backlog: a preset loading slowly on Hyprland (item
  11) and reads ten times slower with many cars (item 12), both from today's log; the `sun:` line's location under
  Nice to have. HOW_IT_WORKS: TurboHUD's memory in a race and the log's memory lines.
- 2026-11-20: A preset loaded by hand remembered for the session (`feature/session-presets`, asked for by the user,
  who loaded preset 5 by hand at every event, as only it had the compass). Load by itself's preset for each kind of
  event (race, hotlapping, recording, spectating, special) loads as before; a preset loaded by hand during an event
  (its key, the panel, the command line) now takes its place for that kind for the rest of the session
  (`SessionPresets` in `race.py`, `load_preset_by_hand` in `app.py`; per kind and until TSU's menu, the user's
  choices). The session is over once TSU has had no session (its menu, or no TSU) for 5 s (SESSION_GAP); between
  its events TSU sets the next race up, which does not count. The next session starts with Load by itself's
  choices, and its first event loads its preset even of the same kind as the last (`EventModes.reset`). Loaded in
  the menu, a preset is only loaded. The guides say so. Tests: Load by itself's until one by hand, each kind its
  own, recordings and spectating, none outside a session, over after 5 s in the menu but not between events, TSU
  closed, the next session's first event told. Not yet seen in a session.
- 2026-11-20: The radar steady in a pack (`fix/radar-positions-together`, reported by the user: in the opening
  laps it zoomed in and out, as if it could not keep up). It zoomed to fit every car that counts, out at once and
  back in within about half a second: with the cars around changing all the time, it pumped. Two tries followed
  (held 2 s before coming in; the most room needed in the last 5 s): it still snapped out again and again with
  cars spread around. As the user asked, it now zooms in on the nearest car that counts and stays there while that
  car is the closest (`radar_zoom`); cars further behind show as arrows at the edge, as before. Towards that, a
  share of the way a read: out quickly (about 0.15 s), in gently (about 1.5 s), never a snap. The user guide says
  so. Tests: the nearest car sets the zoom; in step by step, out over a few reads; a car further back counting for
  a second then not for three, over and over: no change of zoom, an arrow while it counts. Seen by the user in a
  race of about 20 cars on Linux: "it runs smooth".
- 2026-11-20: Every car's position read together (`fix/radar-positions-together`, reported by the user: on Linux
  the proximity radar's cars jumped forward and back). Each car was read in turn, its position near the end of its
  turn, so in a race of 20 cars (reads of 33-41 ms) one car's position came up to a read's length after another's,
  by a varying amount; the radar places cars by the gap to one's own, and 35 ms is about 1.75 m at 180 km/h. Now
  every position is read again at the end of a read, all in one request (`_positions_together`), so they are of
  the same moment; where that request cannot be read, the positions read in turn stay. Tests: the positions from
  the one request, and those read in turn where it fails; the race tests pass. Seen by the user in races of about
  20 cars on Linux: the radar's cars no longer jump (reads 29-35 ms, as before).
- 2026-11-20: Text outlines no longer kept (`fix/memory-growth`, backlog item 10). In a race with the new
  `memory parts:` line (Linux, about 20 cars) glibc's heap in use grew 133 to 363 MB, with nothing freed but held;
  the biggest step came as the outline cache filled. A text's stroked outline with round joins is 4,600-7,400
  curve pieces, about 220 KB, and 512 were kept (about 114 MB) only to fill text images, which are kept themselves.
  `outline_path` no longer keeps them (512 names: 8 MB, not 114); an outline is stroked again only when its image
  has left the image cache (about 0.6 ms). Tests: outlines the same each time but not kept; all tests pass but the
  two that fail on this Linux PC before too. Seen in a race on Linux (Giza, about 20 cars): 191, 232, 255, 270,
  286, 295, 303 MB, levelling off once the text images reached their 64 MB, where the race before without it
  levelled off at 465 MB.
- 2026-11-20: Where TurboHUD's memory goes, in the log (`fix/memory-growth`, backlog item 10, asked for by the
  user after a session on Linux: 189 to 542 MB in 18 min). The 30 s summary's `memory:` line is followed by
  `memory parts:` (Python's blocks in use, glibc's heap in use and freed but held on Linux, `c_heap`; the drawn
  text and glyph caches, `cached_images`). Started with `TURBOHUD_TRACE_MEMORY=1`, it also lists where Python's
  memory grew most since the last summary (`memory grew:`, tracemalloc; slower; file paths from their package
  on, so no folder names). Measured offscreen: the drawn-text caches account for about 100 MB, flat once full;
  the rest is to find with a traced session (`experiments/README.md`). Tests: the parts line, a part that cannot
  be read, tracing naming the place that grew, only when asked, the short paths, the heap on Linux; all tests
  pass but the two that fail on this Linux PC before too; a 6 s start traced logged the lines.
- 2026-11-20: Confirmed by the user in races on Linux: the compass's north from the track's sun
  (`feature/compass-north-from-sun`). In 5 races (Road Atlanta, Coco Jambo, Giza, Abu Dhabi, Sebring; mornings
  and afternoons, the default sun and suns turned by a track's maker) the sun or the car's shadow was where the
  compass said, to about ±20°; no error in the log. Written up in `experiments/README.md` ("TSU's sun"); taken
  off RESUME.md's list. The option turned off in a race is still to see.
- 2026-11-20: The compass's north from the track's sun (`feature/compass-north-from-sun`, backlog item 9, the
  recommendation the user chose). TSU's sun sets at `LocationProperties.sunDirection` (found in a session of 4
  races: `experiments/README.md`, "TSU's sun"), so north is it + 90° (`sun_north` in `race.py`). The reader keeps
  the sun it reads once an event with the track's name (`_read_sun`, which still logs the `sun:` line) in the race's
  state (`sun_direction`), and the compass turns its headings by it (`compass_view(players, north)`). A new
  option, **Compass north from the sun** (settings window, Sections, and the icon's menu; on by default,
  `compass_sun`): off, north is up on the track map as before. While north comes from the sun a small yellow sun,
  drawn (no font needed), shows after the degrees (`_paint_sun`), also on move mode's sample; a track whose sun is
  not read keeps north up on the map, without it. The guides and HOW_IT_WORKS say so; backlog item 9 is
  done. Tests: north from the sun, Coco Jumbo's reading (98° on the map: 008° N), the sun in the race's
  state and None unread, the option on by default and kept, the small sun drawn only from the sun, the sample
  following the option. Looked at in an image. Not yet seen in a race.
- 2026-11-20: Confirmed by the user in the running app on Hyprland: the design screen (`fix/design-screen-hyprland`),
  its frame at its size and the sections inside it. Taken off RESUME.md's list.
- 2026-11-20: The design screen on Hyprland (`fix/design-screen-hyprland`, reported by the user): its yellow frame
  opened at Qt's 640×480 in the screen's corner, and its sections went back to where they had been, then were
  pulled into the frame one by one (`back in the frame` in the log). TurboHUD's moves on Hyprland went through
  Hyprland only, so Qt kept the old place: a window not yet known to Hyprland (the frame, opened the first time)
  was not moved at all, and a window brought in front again was placed where Qt had it. `Native.move_window` now
  tells Qt the place too. Tests: a move before Hyprland knows the window, then brought in front: placed at the new
  place; a move through Hyprland keeps Qt's place in step. Not yet seen by hand.
- 2026-11-20: Move mode and TurboHUD's windows on Hyprland (`fix/place-label-hyprland-drag`, reported by the user
  on Omarchy). (1) A section could not be dragged: at the press its place label opened as a new window, at Qt's
  default 640×480 in the screen's corner (the log), and a window opening there takes the focus, which ended the
  drag. On Hyprland each label's window now opens, empty and see-through, as move mode begins (and as a section is
  shown in it), stays open between drags and closes as move mode ends (`keeps_labels_open`, `_open_label`); the
  label moves only after the drag has begun. Everywhere a label opens at its own place and size. (2) The mouse
  went to another screen as the settings or layouts window opened: once placed, a window taking clicks gave the
  focus back to the game, and Hyprland moves the mouse onto the window it focuses. Now only a window taking no
  clicks that took the focus as it opened gives it back (`give_focus_back(only_from=...)`). (3) Those windows showed
  large, tiled, then shrank to their size: Hyprland floats a window of a fixed size as it opens (probed on the
  user's desktop: 300×200 floating, a plain one tiled at 1261×688), so the windows taking clicks, dialogs and the
  labels keep their size fixed for their first 0.5 s (`FloatAtOpen` in `overlay/linux.py`, an event filter on
  TurboHUD's own app; no Hyprland rule). Sections are left out, as TurboHUD may size them just after they open.
  (4) Move mode's panel came late, and the mouse jumped to another screen as it came (both reported by the
  user): each window was placed with a dozen hyprctl requests, the grid and every section before the panel (2 s
  in the log), and the panel then gave the focus to the game (fixed by (2)). Now the waiting windows are placed
  in order (`place_rank`): those taking clicks first, then the sections, then the labels, one per turn of Qt's
  loop, and a window placed twice while waiting only once; the panel goes in front again once all are placed
  (`to_front`). (5) A label above its section hid behind a section above it that was clicked before (Hyprland
  brings a clicked window to the front; reported by the user): on Hyprland a label comes in front each time it
  shows (`Native.to_front`).
  Tests: the label in front each time it shows, not at each move; the order and the panel in front again, one
  placement for a window raised twice; the label open all through move mode and closed with its section or as it
  locks, placed as it opens, none elsewhere until moved; the focus given back only by the window that took it,
  kept by one taking clicks; the fixed size and its release, a section left alone. Not yet seen by hand on Hyprland.
- 2026-11-20: TSU's sun understood (`chore/log-sun`): in a session of 4 races the user reported where the sun
  and shadows were at known headings, against the log's `sun:` lines. TSU's sun rises opposite
  `LocationProperties.sunDirection`, passes nearly overhead around midday and sets at it, so `sunDirection` is west
  and north is it + 90° on every track (Abu Dhabi, Laguna Seca, Sebring and Coco Jumbo, the last predicted before
  looking). Written up in `experiments/README.md` ("TSU's sun"); the compass's north from it is backlog item 9,
  the choice left to the user (recommended: from the sun by default, or up on the map).
- 2026-11-20: The track's sun in the log (`chore/log-sun`, asked for by the user: could the compass take north
  from the game's sun?). Found in the game's metadata: `TS.LocationProperties.sunDirection` (one number, 0 by
  default) and `time` (10.0 by default, the time of day?), reached as `EventState.m_level.m_nature
  .m_locationProperties`. Logged once an event with the level's base location (`LevelProperties.location`):
  `sun: track '...', location N, sunDirection X, time Y` (`_log_sun`); nothing shown changes. Its unit and which
  way it turns are not known yet: with where the sun is in the game on a few tracks, the log says. Found on the
  way: the once-an-event reads of the track's name, hotlapping and the shortcut penalty time compared the event's
  address with `is not`, a new int at every read, so they were read at every read; now by value. Tests: the line
  once an event, a level without its nature; all tests pass, a 6 s start logged no error.
- 2026-11-20: Confirmed by the user in the running app on Windows: the compass (`feature/compass`); DNF after
  /retire, DSQ and AFK, in the pits too (`fix/dnf-only-retired`, `fix/afk-in-pits`); the time left standing on
  the grid and counting from the lights going out (`fix/time-left-from-lights-out`: lap 1 begins at lights out,
  as the code read TSU); the race leader banner in one grey with 0.67 s fades (`fix/leader-banner-plain-grey`)
  and the panel's General and Text tabs (`feature/panel-text-tab`). Taken off RESUME.md's list; the tabs on the
  Mac and Linux and the rest of the banner's list stay there.
- 2026-11-20: A compass (`feature/compass`, asked for by the user, the turning dial and "047° NE" chosen by them):
  a new drawing section under Race. TSU has no north, so north is up on the track map (+z), which never turns a
  track (`map_transform`); the heading is the local car's `forward` (else its velocity) in whole degrees clockwise
  from it (`heading_degrees`, `compass_view`, `CompassView` in `race.py`), so no new read of the game. The dial
  with N, E, S and W and a mark every 10° turns under a fixed red needle and a thin white line, the degrees and
  the nearest of eight points above it (`compass_layout`, `_paint_compass`); N red as the needle. A new option,
  **Compass in colour-blind colours** (settings window and icon menu, `compass_colourblind`), makes both the
  Okabe-Ito sky blue (asked for by the user). Its Tint is its dark disc (on by default), its text the global
  font (the user: the same for everyone). First place at the screen's right edge, 12% down; a first start's
  shipped layout, made before it, gets each drawing it lacks at its first place (`with_layout`), the shipped
  files unchanged. Not shown spectating. Tests: headings, the readout, which car, whole degrees, the layout,
  the option kept, the needle red and blue and staying up as the dial turns, nothing without a heading and a
  sample in move mode; the section lists. Looked at in images. Not yet seen in a race.
- 2026-11-20: AFK in the pits too (`fix/afk-in-pits`, asked for by the user: drivers stop in the pits and leave
  the computer): `Retirements` no longer skips the pit area, so a car under 10 km/h for over a minute there is
  AFK, shown in place of PIT, and goes as it drives off faster than 10 km/h. A pit stop is shorter than a minute.
  Tests: AFK after a minute in the pits, not after 30 s, gone driving off, shown over PIT; all tests pass.
- 2026-11-20: DNF only for a retired driver, DSQ and AFK (`fix/dnf-only-retired`, asked for by the user): DNF
  was any car idle for a minute, as TSU's own mark was not known. Found in the game's metadata
  (`global-metadata.dat`, read only): `TS.DisabledFlags` (Permanent 1, Disqualified 2, Wrecked 4, Drowned 8,
  Finished 16, Retired 32) on each car's `VehicleState.disabled`, Retired set by `RaceLogic.RetirePlayer`
  (`/retire`), and `TS.DisableReason` (Unknown, Finished, OutOfTime, ProRules, Collision, Disconnected,
  DisabledBetweenRounds, Weapon, Retired). The reader reads `disabled` with the slow state (once a second for
  other cars; `PlayerState.disabled`), and `Retirements` gives each marked car a label: DSQ for Disqualified,
  DNF for Retired, AFK for a car slower than 10 km/h for over a minute outside the pits, gone as soon as it is
  faster (`AFK_KMH`, asked for by the user; the old idle rule's 29 km/h both ways before), shown where DNF was
  (`out_text`). A kick or a ban is a network disconnect reason, not a car flag, in the
  metadata: whether TSU marks a kicked or banned car Disqualified is not known; each change of a car's flags is
  logged (`player <name>: disabled flags N (were M)`) to see it. Tests: DNF and DSQ from the flags (in the pits,
  finished, both), AFK, the log, the labels in both lists. Not yet seen in a race: the field's byte, /retire,
  a kick.
- 2026-11-20: The time left counts from the lights going out (`fix/time-left-from-lights-out`, reported by the
  user): TSU's race clock runs from the grid and its time limit counts the lights, so Race progress counted down
  through them (10:07 ... 10:00) and reached the race's length just as they went out, telling when they would,
  also with 5 lights, which TSU puts out at random. Now, in a race the player drives, until lap 1 has begun on the
  race clock (`LapState.before_lights_out`; TSU starts the first lap at lights out) the time left stands at the
  race's length in whole minutes (10:00; none for a race under a minute), and counts down from there as before.
  Hotlapping, arena events, replays and spectating unchanged. The log says `race: on the grid, ...` and `race:
  lights out, race clock ..., lap 1 began at ...` (`lights_out_seen`), to check in a race that lap 1's start is
  the lights going out. Not yet seen in a race: that lap 1 begins at lights out (and not at the grid) is from the
  code's reading of TSU, and a race length in whole minutes is assumed (an older test's grid read, 21:06 for a
  21-minute race, fits both). Tests: the grid, lights out, a lap 1 not yet begun, under a minute, the events left
  as they were, the log; the grid test made from that read shows 21:00 now.
- 2026-11-20: The race leader banner in one grey, fading in 0.67 s (`fix/leader-banner-plain-grey`, asked for by the
  user: shaded grey to black, it looked broken as it faded in and out). The "New Race Leader" banner's box is one
  grey (`LEADER_GREY` #4a4a4a, `_paint_shade`), and it fades in and out over 0.67 s (`LEADER_FADE`), still 6 s in
  all. The winner's banner (the user's black picture) is unchanged but fades the same, being the same section;
  the Battle and Watched driver banners keep their shading and their 1 s fades (`BANNER_FADE`). The fade still
  steps with the race reads (10 a second by default): about 7 steps now, 10 before. Tests: one grey end to end,
  the Battle banner still shaded, the fade's times, Battle and Watched unchanged; all tests pass.
- 2026-11-20: Confirmed by the user in the running app on Windows: move mode's place label beside the section
  (`feature/place-label-outside`). Hyprland and the Mac are still to see (RESUME.md).
- 2026-11-20: Move mode's place label beside the section, not over it (`feature/place-label-outside`, asked for
  by the user: on a small screen it covered a small section, hiding what it showed as it was sized). The label
  is now a small window of its own (`PlaceLabel` in `overlay/window.py`, see-through and click-through), just
  above the section, left-aligned with it; below it where there is no room above on its screen (at the very
  top); over its top-left corner only for a section as tall as its screen; kept on the screen at its edges
  (`label_spot` in `core/hud.py`). Moved through the desktop where it must be (Hyprland's `move_window`,
  without settling at each move). It goes as before (2 s after the last move, locking, TurboHUD's own moves)
  and also when the section is hidden. Tests: above, below at the top of either monitor, over the corner,
  kept on the screen, the window's place, hidden or locked, moved through the desktop; all tests pass, a 6 s
  start logged no error. Not yet seen by hand on any system (on Hyprland: a new small window per section).
- 2026-11-20: The class columns clearer, and buttons without three dots (`fix/class-columns-clearer`, reported by
  the user: Settings > Standings' "Class" read as the same switch as "Classes in the standings"). The columns are
  named for what they show, **Class code** and **Overall place**, and are greyed out (their tick kept, the
  tooltip saying they need classes) while **Classes in the standings** is off, also when it is turned off from
  the icon's menu (`NEEDS` in `settings_window.py`). Asked for by the user at the same time: the buttons **Car
  classes**, **About** (settings window), **Layouts** and **Settings** (move-mode panel) without "..."; the icon's
  menu keeps its "…" (menu items that open a window). The guides say both. Tests: greyed out and back with their
  ticks and tooltips, turned off from elsewhere, the new names; the guide tests with the new button names. Looked
  at in an image of the settings window.
- 2026-11-20: Move mode's panel in two tabs (`feature/panel-text-tab`, asked for by the user): **General** (Show,
  Group, Centre, Tint) and **Text** (Show, Mid text with the Race leader's 🏁, Size px, Lines %, Font), each with
  every section in the same rows and order, so all of them stay in view; the Show ticks are the same in both
  (one request, whichever is ticked), and All and None are in both. Below the tabs (the group buttons, the global
  text size and font, the preset in use, the buttons) nothing changed. Both tabs are as tall and as wide as the
  larger, so switching moves nothing, and scroll together on a short screen; the tab widget is sized by hand, as
  it does not follow its pages. The panel is 606 px wide offscreen (639 before), 20 px taller for the tab bar.
  Tests: the columns in each tab, the same rows, Show in step and asked once, All in the Text tab, switching
  tabs moving nothing; the tests of the scrolling rows pass unchanged. Not yet seen on the Mac and Linux.
  Then (reported by the user: as plain words under the help text, the tabs were easy to miss) the tabs made to
  stand out: bold names in boxes with the panel's light blue border, the open one filled light blue with dark
  text, a 2 px line in that blue under them joining it to its rows, and 8 px of room above them; the tabs' height
  counts that line and its room, so the last row is not cut off. Looked at in images of both tabs.
- 2026-11-20: A font for each section and each preset (`feature/fonts-per-preset-and-section`, asked for by the
  user; the backlog's "A font per section" idea, taken off Nice to have): move mode's panel has a **Font** list
  per text section (**global** by default, System font, one's own fonts, "(missing)" for a gone one) and, below
  the rows, **Global font** (the same as Settings > Look > Font: it changes every section on global at once)
  with an **All global** that puts every section back on it. A section's font is kept on its place
  (`SectionPlace.family`: None global, '' the system font), so presets, Undo and layout files keep it; each
  preset also keeps the global font it was saved with (`Settings.preset_fonts`), loaded with it, also at the
  start in the Race preset; a preset saved before keeps the font as it is. A preset counts as the one in use
  only in its global font. Layout files write each section's own font and the maker's global font, which
  Import gives to the sections without their own, so the player's global font is left alone. The painter keeps
  every text by its font (`_advance`, `_path`, `_outline`, `_ink`, `_width`, `_cap`, the text images), and a
  section is measured and drawn in its own (`using`, `measures`: one pair of measures per font, as core keeps box
  heights by them). The panel's Font column is 96 px, its list opening 220 px wide, so the panel stays under
  650 px. Global font changes are a step for Undo now, from either window. Tests: the settings file, presets'
  fonts, broken values, layout files both ways, the preset in use, the painter in two fonts (measures, nesting,
  text images per font), the panel's lists and buttons; all tests pass, and a 6 s start logged no error. Not
  yet tried by hand: move mode with fonts per section, presets in different fonts, a race's drawing share.
- 2026-11-20: The documents brought up to the app as it is (`docs/up-to-date`, asked for by the user): the
  guides, README and HOW_IT_WORKS checked against every change since the last refresh (2026-11-15). Corrected:
  the Battle and Watched driver banners no longer said to start below the leader banner and the radar (the
  shipped layouts, the user's own designs, place them otherwise); Nearby cars' text in those layouts as large as
  the Standings' or a little smaller, never below 10 px (fitted sizes still raise it); README's Hyprland keys 1 to
  5 (not 1 to 3), Ctrl+Shift+F12 on Hyprland too and the Windows test command; HOW_IT_WORKS's spectating list
  (the Watched driver banner), `--preset`, `presets.py`, `assets/` and Linux shortcuts on Hyprland; RESUME.md's
  date and a question about the banner's place that no longer applies. Checked against the code and the
  shipped files; `tests/test_guides.py` and all tests pass.
- 2026-11-20: The Windows test command corrected (`docs/windows-test-python`): `RESUME.md` and `AGENTS.md` said
  `py -3`, which has no PySide6, so 15 Qt tests failed with it; now `.buildtools\venv\Scripts\python.exe`, the
  environment `run_turbohud.cmd` sets up (all 1522 tests pass with it). Also noted in `RESUME.md`: the Rust
  reader is rebuilt on the Windows PC (42 tests pass), so a replay is found sooner there too.
- 2026-11-20: Every shipped layout now the user's own design (`chore/ship-all-designs`, asked for by the user): their
  new 3840x2160 design (saved on the design screen at 02:28) replaces the one fitted from 5120x1440; the five
  other sizes and the starting presets were theirs already (no change). Made with `tools/make_layouts.py`
  (`--designed` for all five other sizes). In it the Watched driver banner, off-centre, overlaps the delta;
  kept as designed. Tests pass unchanged.
- 2026-11-20: The user's own designs shipped for four sizes (`chore/ship-new-presets`, asked for by the user): the
  layouts they made on the design screen for 1920x1080, 2294x1490, 2560x1440 and 2560x1600 are now the shipped
  ones for those sizes, as designed; 3840x2160 stays fitted from their 5120x1440 (their own file for it is from
  2026-11-13, without the newer sections), and 5120x1440 and the starting presets were already theirs (no
  change). `tools/make_layouts.py` takes `--settings` and `--designed` (each checked: a size TurboHUD ships,
  every section there). Their designs put the Battle warning over the shortcut penalty's box (never shown
  together) and the Watched driver banner off-centre, at 1920x1080 over the track map and at 2294x1490 and
  2560x1600 over the running lap and delta (both shown in a replay; the banner 6 s at a time): kept as designed,
  told to the user. Nearby cars is a little smaller than the Standings in them (12 against 14 to 16), never
  below 10 px. Tests changed to that: the banners on the screen, Nearby cars at least 10 px.
- 2026-11-20: Confirmed by the user in the running app: sections staying in the design screen's frame
  (`fix/design-sections-in-frame`), the shipped layouts and starting presets (`feature/ship-user-layouts`), the
  fastest lap's holder in purple without the Best column (`feature/fastest-lap-name`, `fix/preview-fastest-name`)
  and the Standings' columns in each preset (`feature/columns-per-preset`, `fix/old-preset-all-columns`); taken
  off RESUME.md's list. The rest of that list is not yet tried.
- 2026-11-20: Sections stay in the design screen's frame (`fix/design-sections-in-frame`, asked for by the user):
  a section dragged or sized out of the frame goes back in once it stands still (two looks of move mode, 0.2 s
  apart, the same: the desktop moves a dragged window, so the drag itself is never fought), a group as one by the
  same amount so it keeps its shape (`hud.back_in_frame`, `hud.inside`; not while one of the group is dragged or
  was just moved by TurboHUD); the arrow keys stop at the frame's edge; Centre centres in the frame, not on the
  screen. The move-mode panel, the Layouts and Settings windows are not sections and go anywhere. Logged
  `design screen: back in the frame: ...`. Tests: a box moved the least, a group as one, a section alone, not
  while one of its group is dragged. Not yet tried on the design screen by hand.
- 2026-11-20: The user's layout and presets shipped (`feature/ship-user-layouts`, asked for by the user): the
  shipped layouts (`assets/presets`) are made again from the user's updated 5120x1440 layout
  (`customization/display_presets/5120x1440.json`, with its Standings columns), fitted to the five other sizes;
  their five presets (names, places, Standings columns, Load by itself choices: recording 1, spectating 2,
  hotlapping 3, race 4, special 5) are shipped as starting presets (`assets/presets/starting/presets.json`,
  `presets.starting_data` / `read_starting`), which a first start fits to the player's screen
  (`app.with_starting_presets`; never over a player's own presets or choices). Both come from a new tool,
  `tools/make_layouts.py`, so they can be made again (CRLF, as before). Fitted down, the user's Nearby cars
  (15 against the Standings' 20) gave 8 px at 1920x1080, which a player found too small on 2026-11-15: on the
  user's choice, a fitted layout raises Nearby cars to the Standings' size (`presets.readable_nearby`), growing
  it upwards between the sections stacked above it (moved up as much) and the lap times right below it. The
  user's Battle and Watched driver banners are hidden and off-centre: the tests of their place now check only
  shown banners, and the shipped files may carry `columns`. Overlaps left: 1 to 2 px where sections touch in the
  user's layout. Tests: the starting file, fitted on three screens, columns kept, a player's own kept, without
  the file, the round trip, Nearby raised between its neighbours; the 1920x1080 layout drawn as boxes. Not yet
  seen: a first start on another screen size (try with a fresh settings folder).
- 2026-11-20: The purple name in move mode's preview (`fix/preview-fastest-name`, reported by the user: still not
  purple after `feature/sample-fastest-lap`). Move mode shows the made-up Laguna Seca race (`core/preview.py`), a
  race the player drives, not the plain samples that change touched (those show only before the preview is
  made), and the purple name was only while watching. `race_sections` takes `fastest_name`, which the preview
  passes, so without the Best column the fastest lap's holder (the 19th, slowed in the pits) is purple there too.
  Tests: one row purple, the one whose Best lap is purple; drawn off-screen with the user's preset 2 columns.
- 2026-11-20: Move mode's standings sample shows the fastest lap (`feature/sample-fastest-lap`, asked for by the
  user: without TSU running, the sample marked no one, so the purple name could not be seen while placing). The
  sample's first driver has a purple Best lap (`0:00.000`, `hud.SAMPLE_FASTEST_COLOR`, the same as
  `race.SESSION_BEST_COLOR`), and with the Best column off a purple name (`race._sample_fastest` in
  `standings_section`), as while watching; the other rows keep the widest texts the box is sized for. Tests:
  the colour, the purple Best, the purple name without Best; drawn off-screen with and without Best.
- 2026-11-20: The fastest lap's holder in purple without the Best column (`feature/fastest-lap-name`, asked for by
  the user): while watching (a replay, or spectating) with the Standings' Best column off, the driver holding the
  race's fastest lap (of their class, in a race with classes) has their name in its purple (`SESSION_BEST_COLOR`),
  over the accent of the driver the replay follows, and in the pits too. Not while driving, nor with Best shown,
  where the lap time is purple already. `lap_times_rows` takes `watching`. Tests: the name purple while watching
  without Best, not while driving nor with Best, in the pits. Not yet seen in a replay.
- 2026-11-20: A preset kept without Standings columns loads every column (`fix/old-preset-all-columns`,
  reported by the user: their preset 2, saved before presets kept columns, showed preset 3's columns after 3 and
  all of them after 1, as it left the columns as they were). `preset_places` now gives such a preset's Standings
  every column, TurboHUD's default (the user's choice of the ways offered), so a preset never takes another's;
  layout files and the shipped screen defaults still leave the columns as they are. Such a preset counts as in
  use only with every column shown. Tests: every column for one kept without, its own for one kept with, only
  the Standings; checked on a copy of the user's settings. The user had meanwhile saved preset 2 with preset 3's
  columns showing: it keeps those until saved again.
- 2026-11-20: The Standings' columns in each preset (`feature/columns-per-preset`, reported by the user: the
  columns ticked in Settings > Standings were not saved with a preset, so every preset had the same standings).
  The columns shown are now kept with the Standings' place (`SectionPlace.columns`, `columns` in the settings
  file and in layout files), so Save keeps them, Load, Undo, Redo, Import and the start-up preset put them back
  (`apply_places`: the standings refitted, the settings window's switches set, logged `standings columns: ...`),
  and the panel's preset in use says "(changed)" after a column is switched. A preset saved before keeps none:
  loading it leaves the columns as they are, and it still counts as in use. Tests: the settings file and a layout
  file keep them, an older preset has none, unknown columns left out, every column off kept, the preset in use
  with and without columns. Started for 6 s on Windows (no traceback). Not yet tried by hand: save two presets
  with different columns and switch between them.
- 2026-11-19: The Race preset at start (`fix/race-preset-at-start`, reported by the user: their saved Race preset
  did not show): a preset loaded only as an event of its kind began, so TurboHUD started in the layout left at
  the last quit (in the user's settings, preset 5's, the last one loaded) until a race began. The preset chosen
  for a race (Layouts > Load by itself) is now the default layout: TurboHUD starts in it where it is saved
  (`settings.start_preset`), before the Undo history, and logs `started in preset N, the one for a race`.
  With Race on Off it starts as it was left. Tests: the preset chosen, none chosen, one not saved; started
  for 6 s on Windows (preset 4 loaded, no traceback). Not yet tried with a race: the user's case in a race
  could not be read, the log having been replaced since.
- 2026-11-19: The preset in use, in move mode's panel (`feature/current-preset-shown`, asked for by the user):
  a line above the panel's buttons, bold in the presets' electric blue (`STATUS_COLOUR`), says "Preset: 3 Race", "Preset: 3 Race (changed)" or "Preset: none".
  `settings.current_preset` finds the preset whose every section is where the layout has it now, as loading
  it would put them (`preset_places`, so one fitted to the screen counts), each box within 2 px
  (`PRESET_MATCH_PIXELS`: a desktop may report a moved window a pixel off), the one loaded or saved last
  first; where none is, the last one, "(changed)". It is worked out again at each change of the settings
  (`write_settings`), so drags, nudges, Undo, Redo, a rename and a deletion all show. A line of its own: in the
  buttons' row it made the panel too wide. Tests: the match, the 2 px, an option changed, the last first,
  changed, deleted, fitted to the screen, a section the preset lacks, the text, the panel's line. Not yet
  seen in the running app.
- 2026-11-19: A preset for spectating (`feature/watching-presets`, backlog item 8's fourth part, asked for by the
  user: one layout to watch a replay, another to spectate): Layouts > Load by itself has a **Spectating** row
  after Recording (`EVENT_MODES`). `event_mode` now says 'spectating' for an online event the player only
  watches, of any kind (before, it counted as a race, a hotlapping or a special event and loaded that preset);
  joining it as a driver then loads the preset for its kind. Off at first, as the others: a player who had a
  Race preset and spectates now keeps the layout there until they pick one. Tests: the modes, joining as a
  driver, the row and its buttons, the choice saved and read back. Not yet tried by hand.
- 2026-11-19: No "New Race Leader" for one's own car (`fix/no-leader-banner-for-self`, asked for by the user):
  while driving, the race leader banner no longer tells the player they took the lead; another driver taking
  it still shows, as does "Race Winner" for the player's own win. In a replay the camera's driver is named as
  any, and spectating there is no own car. `leader_banner` leaves out a lead banner whose name is the local
  player's; `LeadChanges` follows the lead as before, so a pass back by another driver shows. Tests: none for
  one's own lead, the replay's driver named, the own win shown. Not yet tried in a race.
- 2026-11-19: The watched driver's banner while spectating, the Race Director mode's third part
  (`feature/spectator-camera-driver`, backlog item 8): the reader now reads which car TSU's spectator camera
  follows (`LapReader.spectated_driver`, `LapState.followed`) and the Watched driver banner names it while
  spectating an online race, as in a replay. The camera is the one the cockpit view is already read from
  (`EventController.m_audio.m_raceCameras.m_cameras[0]`, `cockpit_camera`); its `m_targetChooser.m_target`
  is the player it follows, the same field as a replay's camera (`_followed_driver`). Not seen live: the
  log says `spectating: the camera follows player N` at each change, or `not read (...)` with the reason.
  `watched_banner` now takes the followed driver's name (the replay's local player, or `followed`). Tests:
  the driver read through the camera and none without one, with the log lines; the banner while spectating
  and none without the camera's driver. Not yet tried spectating.
- 2026-11-19: The watched driver's banner, the Race Director mode's second part (`feature/watched-driver-banner`,
  backlog item 8, asked for by the user on 2026-11-16): a new section, **Watched driver** (under Race in the
  panel), only in a replay. Each time the replay's camera turns to another driver, the race leader banner's
  grey-to-black box names them in two rows: "Watching" in gold and "P<n>  <name>" (no place in an arena
  event; names cut as in the lists). The driver is the one the camera follows (`_followed`, the snapshot's
  local player), so it reads nothing of its own. The camera must stay on a driver for 1 s (`WATCH_HOLD`), so
  flicking through names only the one stopped at; 6 s with the same fade; a driver turned to while one shows
  takes its place at once at full strength; the same driver not again until the camera turned away; a replay
  rewound names it again. Not while spectating: which car the spectator camera follows is not known yet
  (part 3). First placed in the middle below the radar (`WATCHED_DOWN`), and in the shipped layouts in the
  free room below the radar (on 5120x1440 near the bottom, below Nearby cars, where the room under the radar is too low). Tests: when it shows,
  the hold, flicking, the turn while one shows, back to a driver, the clock going back or standing, the rows
  and place, never driving or spectating, the section, its place in every shipped layout. Not yet seen in a
  replay.
- 2026-11-18: A replay found sooner: one pass through the game's memory for every class searched
  (`fix/replay-found-sooner`, reported by the user: the HUD took a while to come in a replay on the Mac). TSU's
  log there gave no word of the replay, so TurboHUD searched every 10 s, and each search read all of the game's
  memory three times through the Rust reader (an online race's class, a hosted race's, then a replay player's):
  12 to 15 s each, so up to about 25 s from opening a replay to the HUD. Windows' Python reader already looked
  for all three in one pass. The Rust reader's `search` now takes `values` (any of several in one pass, each hit
  with the value found: `Search::new_any`, `next_found_many`), as does the Python reader in the bottle, and
  `Pipe.find_pointers_any` asks for them, so the search is one pass on the Mac and with the Rust reader on
  Windows too. A reader built before refuses `values`: then one pass per class as before, logged once (`the
  reader searches for one value at a time`). Tests (Rust: a pass for several values, the service's answer, no
  values; Python: the reader's answer, the pipe in one pass, an older reader); the reader rebuilt on the Mac;
  TurboHUD started for 6 s, no error. Not yet measured with TSU: the search's time in a replay.
- 2026-11-18: The battle warning, the Race Director mode's first part (`feature/battle-warning`, backlog item 8,
  asked for by the user on 2026-11-16): a new section, **Battle** (under Race in the panel), only while watching
  (a replay, or spectating), never while driving. On the race leader banner's grey-to-black box, three rows of
  its size: "Battle for P<n>", "Possible Overtake" in gold and "<car ahead>  vs  <car behind>" (names cut as in
  the lists). A pair of neighbours in the standings' order is a battle when the one behind is within 1 s and has
  gained 0.1 s over the last 3 s, or sits within 0.4 s, and it must stay one for 2 s; one battle shows at a time
  (the highest place), 6 s with the same fade, and the same two cars not again for a minute. Three cars or more
  in a row each within 1 s of the one ahead are a group instead (asked for by the user after a first try):
  "Battle for P<n>", "Group around <its first driver>" and the drivers behind it (three, then "+N"; a longer
  row is drawn smaller to fit); it takes the place of the pairs in it, which then wait their minute too. None
  in the opening lap (the user saw too many there: only cars past their first lap count), nor for a car in the
  pits, finished, out of the race or before its first checkpoint, nor in hotlapping or the arena modes.
  `turbohud/core/battle.py` works on the standings' order and the live gaps (`race.gap`), with no read of its
  own, on the race clock (a paused replay holds it; a clock going back starts afresh); it runs only while the
  section is ticked. Placed below the Race leader banner (`BATTLE_DOWN`; in the six shipped layouts, sized for
  its text, clear of every other section); the banners are no longer in the first start's column, as
  `drawing_place` places them anyway. The panel's 🏁 stays on the Race leader row only. In move mode's preview
  too. The guides, README and `docs/HOW_IT_WORKS.md` say so. Tests (closing, steady, falling back, right
  behind, a moment close, the highest place, the fade, the minute, one after another, pits, finished, out, the
  grid, unknown gaps, a clock going back and standing; the opening lap; groups, where they end, the pairs in
  them, a long one and its rows; spectating and in a replay, never while driving; its
  place in every shipped layout; drawn, faded as one, gold middle row); looked at against the race leader
  banner; TurboHUD started for 6 s, no error. Seen in a replay by the user (too many in lap 1, placed well); not
  yet spectating, nor the groups.
- 2026-11-18: The race leader banner fades as one picture (`fix/banner-fade-as-one`, reported by the user: its
  colour looked broken as it faded in and out). Each part was faded on its own (the box, the flags, the letters),
  so the game showed through the box and the box through the letters: at half, the letters were at 75 % against
  the box's 50 %. The banner is now drawn whole at full strength and laid on at its opacity (`_paint_faded`), on
  its own window and on the one-window canvas. A test that at half no pixel is above half (it was 191 of 255),
  for a new leader's and the winner's; both drawn at full and half over green and looked at; TurboHUD started,
  no error. Also confirmed by the user: move mode's pointer (Windows and Hyprland), one's own fonts and the
  radar's zoom and size. Not yet seen over TSU.
- 2026-11-17: Tire wear against the compound's endurance (`fix/tire-wear-per-compound`, reported by a tester on
  Windows with a picture: TSU's Tires 95 % where TurboHUD said 97 % and ~66.2 laps, hotlapping on Road America).
  TurboHUD counted every tire as worn out at `TireWearSettings.MaxTireWear` (5,760,000), which the game's
  metadata shows is only the wear at the most endurance allowed: a tire wears at least
  `StandardTireWearPerSecond` (800, 16 a tick) and is worn out at its compound's endurance (`compound1Endurance`
  to `compound3Endurance`, seconds, 30 to 7200; defaults 600, 900, 1500) times that. The reader now reads the
  three endurances with the compound count, once an event, and uses the car's compound
  (`tireCompoundAndChangeTicks`) for `CarState.tire_max`: the percent and the laps left (never fewer than none)
  count against it; 5,760,000 where it is not read or out of range. The log says `tires: N compounds, endurance
  ... s, worn out at ...` once an event. Constants decoded by hand from `global-metadata.dat`'s default values.
  Tests (the limits, the reader per compound, in a tire change, without settings, the log line); all tests pass
  but one dialog test that fails on `main` too while TurboHUD runs. Not yet seen in a race: that TSU's and
  TurboHUD's percent now agree, on each compound.
- 2026-11-17: The race winner's banner from the user's picture, and a switch to see it in move mode
  (`feature/winner-banner-picture`, asked for by the user): `assets/resources/banner_winner.png` (2128 x 252, black
  with a waving checkered flag at the right) replaces the drawn squares: its black is stretched to the banner's
  width and its flag part (from x 1500) keeps its shape at the banner's height at the right end (`winner_banner`,
  made once per size; the room kept for the flag, `Section.end`, is now that part's shape, 2.5 times the height,
  was 1.5). Where the picture cannot be read, the drawn squares as before. In the panel's Race leader row, where
  the Mid text box never was (the banner's text is always in the middle), a **🏁** button switches move mode's
  banner between a new leader's and the winner's. The build ships the picture (`tools/build_app.py`); the user's
  other picture there (`checkered_flag.png`) is not to be published and is gitignored. Also a fade test reading a
  rounded corner's pixel (254 at 2x) now reads clear of it. The guides say so. Tests for the picture (black, the
  flag's white), the squares without it, the switch in move mode and in the panel, and the build; both banners
  drawn at 780 x 36 and looked at; TurboHUD started with move mode, no error. Not yet seen over TSU.
- 2026-11-17: The race leader banner's text in the middle (`fix/banner-text-centred`, reported by the user): the
  banner kept room at its right end for the winner's checkered flag (`Section.end`, 1.5 times its height) on every
  banner, so "New Race Leader - name", which has no flag, was centred in what was left: about 37 px left of the
  middle on a 828 px banner. The room is now kept only with the flag: a new leader's text sits in the middle of
  the box (within 1% in a test, was about 9% off), the winner's in the middle of the room before the flag. Also in
  move mode's preview. Tests for both, measured on the drawn letters. Not yet seen in a race.
- 2026-11-17: Move mode's grid beneath the sections on the Mac and Windows (`fix/grid-beneath-sections`, reported
  by the user: every section lay behind the grid, the panel and the other windows in front). The grid opens after
  the sections already show, and raised to TurboHUD's level it lay in front of them; raising them again did not
  bring windows already shown forward (the same as the file windows, 2026-11-17). Now the grid goes beneath them:
  on the Mac to the back of TurboHUD's level (`Native.place_below`, `orderWindow:relativeTo:`), on Windows just
  below the lowest shown section (its `place_below`, as the group tints use). Seen in the real app on the Mac: in
  move mode the grid is the backmost of TurboHUD's 22 windows by macOS's window order (log: `grid: beneath
  TurboHUD's windows`), no error. A test for the Mac's call. Not yet seen on Windows; Hyprland, where it was
  right, is unchanged.
- 2026-11-17: Preset names kept with Enter, and a line that confirms (`feature/preset-name-saved`, asked for by
  the user): in the layouts window, Enter in a preset's name box now lets go of the keyboard, so its cursor goes
  (the name was kept already, the cursor stayed). Below the presets a neon electric blue line (the user's choice) says for 3 s what was just done:
  "✓ Preset 3 named Qualifying", "...: name removed", "✓ Preset 2 Race saved", "... loaded", "... deleted"
  (`LayoutsWindow.show_status`, `STATUS_SHOWN_MS`; the line keeps its height while empty, so the window keeps its
  size). The User Guide says so. Tests for Enter (a real key press: the box loses the focus, the name is told
  once), the line and its timer, and the panel passing it on. Not yet tried by hand; the 6 s start of TurboHUD
  was not run, as TurboHUD was open.
- 2026-11-17: Add font...'s file window in front on the Mac (`fix/font-windows-in-front`, reported by the user:
  it opened behind TurboHUD). The file window was put on TurboHUD's level only once shown, and macOS then kept
  it behind the windows already on that level: by the order macOS draws (CoreGraphics' window list, in a
  script), the settings window lay in front of it. Now it is also brought in front (`Native.activate` on the
  Mac: `makeKeyAndOrderFront:` and `orderFrontRegardless`; `dialogs._raise`), which puts it first in that list;
  Export, Import, Save design and the warnings take the same path. Move mode's panel is brought in front the
  same way (log: `move mode: panel in front`). Fonts folder... was looked at too: the Finder came in front of
  other apps, and with move mode ended the sections are see-through and let clicks through; macOS draws no
  other app's window above TurboHUD's, so only a part lying under a section stays covered. Tests for the order
  of the calls; TurboHUD started with move mode and the settings, no error. Not yet tried by hand.
- 2026-11-17: Add font..., and the fonts folder no longer hidden (`feature/add-font`, reported by the user):
  in move mode, Settings > Fonts folder... opened the system's file manager beneath TurboHUD's windows, which
  stay on top of everything, so it could hardly be seen. Now **Add font...** beside it opens a file window
  above TurboHUD's (the one Export and Import use, `dialogs.open_path`), copies the chosen .ttf or .otf into
  `customization/fonts` (`fonts.add_font_file`: the same file is not copied twice, another of the same name is
  kept as "name (2)", never replaced; the player's own file stays) and draws the HUD with it at once; a file Qt
  cannot read gets a warning. **Fonts folder...** stays, to add by hand or delete, but first closes the settings
  window and ends move mode, so the folder shows. The guides and the folder's read-me say so. Tests for the
  copy (new, the same again, a name taken, a file already there, no font file) and the button; TurboHUD started
  with move mode and the settings window opened, no error. Not yet tried by hand: the file window over the
  sections on each system, and the folder showing after Fonts folder....
- 2026-11-17: The documents tidied (`docs/tidy-documents`, asked for by the user: too many, and growing):
  each thing written once. `RESUME.md` is now about a page (state and what to try next), without its copy
  of the history; `docs/PROGRESS.md` became this changelog, newest first, the only history;
  `docs/IMPROVEMENT_BACKLOG.md` became `docs/BACKLOG.md`, open work only, with the Race Director mode and
  the ideas offered before under "Nice to have"; `docs/STACK.md` (the stack choice, the build and the code
  layout), `docs/WINDOWS_AND_CROSSOVER.md` (Windows notes; the bottle trial to backlog item 1b) and the
  overlay's design notes went into `docs/HOW_IT_WORKS.md`; `docs/CONTINUE_HERE.md`'s to-try list into
  `RESUME.md` and its measurements, with the tester's logs from backlog item 0, into
  `experiments/README.md`. The old tester sheet (`TurboHUD-test-instructions.md`, build 2026.11.14) is
  gone. `AGENTS.md` says which document holds what, and that a change gets one changelog entry. 13
  documents are now 8; the players' guides are unchanged.
- 2026-11-17: A font per section noted as an idea (`docs/idea-font-per-section`, asked for by the user): a new
  "Nice to have" list at the end of the backlog, for ideas talked over and left for later,
  with how a font per section would work and what it would cost. Not planned; the HUD keeps one font.
- 2026-11-16: No mouse pointer in move mode until TSU's menu was opened, reported by players
  (`fix/move-mode-pointer-windows`): in a race TSU hides the pointer and holds it while it is the
  foreground window, and on Windows move mode only noted that window, never took the focus, so the pointer
  came back only once ESC opened TSU's menu. Now move mode brings its panel in front (`Native.activate`,
  `SetForegroundWindow`; if Windows refuses, once more with TurboHUD's input joined to the game's), and
  locking gives TSU its focus back as before; the log says `move mode: panel in front`. The Mac already made
  TurboHUD the active app; on Linux nothing changes yet (focusing the panel on Hyprland would move the mouse
  onto it). The User Guide says so. Tests for the panel in front, a refusal and the retry, the game given
  back; on the Mac move mode switched on in a running TurboHUD with no error. Not yet tried on Windows.
- 2026-11-16: One's own fonts (`feature/own-fonts`, asked for by the user): font files (.ttf, .otf) put in
  `customization/fonts` (beside `display_presets`, made with a read-me; `core/fonts.py`) are offered in the
  settings window's Look > **Font**, with **System font** and **Fonts folder...**. The choice is saved
  (`font_family`) and set before anything is measured at a start; chosen, `painter.set_family` forgets every
  text measured or drawn (sizes, paths, glyph and text images, the box heights) and every text section is
  fitted to the new font. Letters a font lacks come from the system's; a chosen font whose file is gone shows
  "(missing)" and the system font is drawn. The guides and README say so. Tests for the folder, its files, the
  setting, a font file loaded and drawn with (a monospace font the system has, copied; skipped where none),
  and the choice in the settings window; the app started for 6 s with no error. Not yet tried by hand.
- 2026-11-16: The radar at the cars' real size, zoomed in when they are close (`fix/radar-true-size`, reported
  by the user: two cars looked as if they touched when they were not that close). Cars were drawn 1.4 times as
  large as they are (`RADAR_CAR_SCALE`), with their places at true scale, so cars side by side still about half a
  unit apart, or nose to tail with about 1.6 between them, overlapped on the radar. Now at their real size, and
  the radar comes in on the cars that count (`radar_zoom`): as far as the farthest needs with half as much room
  again, never closer than 10 units (2.5 car lengths), in gently (a quarter of the way a read), out at once when
  a car comes up from further back. The User Guide says so; `docs/HOW_IT_WORKS.md` notes that online positions
  are carried on between updates. Tests for the size, cars with room between them, the zoom and its easing.
  Not yet seen in a race.
- 2026-11-16: The docs brought up to date for the race leader banner (`docs/lead-change-docs`, asked for by
  the user): `docs/STACK.md`'s module list and `docs/HOW_IT_WORKS.md`'s tables of sections and files name it,
  and `RESUME.md`'s "Next steps" says what to try.
- 2026-11-16: The race leader banner (`feature/lead-change`, asked for by the user): a new section,
  **Race leader** (under Race in the panel, ticked like the others), as on F1's TV graphics. "New Race Leader -
  name" once a new driver has kept the lead for 5 s (`core/leader.py`, `LEAD_HOLD`; no change counts until the
  leader has passed a checkpoint, so the grid's order settling is none), and "Race Winner - name" as soon as TSU
  has the winner finished (not when the finish is more than 6 s old), after which no lead change shows. Each
  shows 6 s in all, fading in and out over 1 s, on a box shaded grey to black (`BANNER_SHADE`); the winner's has a
  checkered flag drawn at its right end (the user may give a picture for it later). Not in hotlapping nor the
  arena modes; spectating too. It works on the order the standings already make (no extra read of the game),
  and runs only while ticked (ticked again, it starts from the leader then). Between banners it draws nothing,
  but keeps its window, as every section: showing a window again would on Hyprland mean placing it afresh and
  handing the focus back, mid-race. Placed top centre below the blue flag (`BANNER_DOWN`), also in the shipped
  layouts; in move mode's preview with the preview's leader. The guides and README say so. Tests for the hold,
  a lead lost again, a third car, the grid, the winner (at once, late, ending lead changes), a new race, the
  row, the modes, the box, its place and its drawing (shade, flag, fade, no blue frame); the app started for 6 s
  with no error. Not yet seen in a race.
- 2026-11-16: The standings at a race's start confirmed by the user (`docs/standings-confirmed`): in the right
  order from the start (`fix/standings-at-start`). The point is gone from `docs/CONTINUE_HERE.md`, its list
  renumbered.
- 2026-11-16: `docs/CONTINUE_HERE.md` brought up to date (`docs/continue-here-2026-11-16`, asked for by the user):
  what is left to test after the day's work on Windows first (the standings at the start, the slow-frame lines,
  one tint for each group on Windows, the place label, the memory line, the window count probe on Hyprland),
  then what was there, with the tester's latest state and the Windows layout list added.
- 2026-11-16: The standings in the wrong order at a race's start, reported by the user (`fix/standings-at-start`):
  the order goes by checkpoints passed, then by who passed the last first, and at the start every car is level,
  so Python's sort kept TSU's own list order until the first checkpoint. Cars level are now ordered by how near
  they are to the next checkpoint line (their position and the lines TurboHUD already reads), so the grid's order
  shows from the start; a car whose position is not known comes after. The standings, Nearby cars and the track
  map all take it. Tests for the grid with and without the start counted as passed, a car through the first
  checkpoint, no position, no lines. Not yet seen at a race's start.
- 2026-11-16: Two problems with the place label in move mode (`fix/place-label-design`, found the same day): on the
  design screen it gave the section's place on this screen, not on the size being designed for; now it gives the
  place and size Save design writes (the same sums as `presets.out_of_frame`). And a preset, Undo, Redo or the
  design screen moving many sections at once put a label on each; now sections TurboHUD moves itself show none
  for the second it treats such moves as its own (`apply_places`, as Wayland reports them late). Tests, one
  checking the label against Save design's sums; with a real window on Windows, where moves are reported a
  moment later, too. Not yet tried by hand in move mode.
- 2026-11-16: The log's "slow frame" lines at 10 reads a second (`fix/slow-frame-log`, found on the user's PC): a
  frame was logged as slow from 100 ms after the last, made for 20 reads a second (frames 50 ms apart); with
  10 a second the default since 2026-11-15, one frame a read comes 100 to 115 ms after the last, so nearly every
  race frame was logged, about 9 lines a second, and real stalls were lost among them. Now slow from 1.5 read
  intervals and never under 100 ms (`hud.slow_frame_after`): 150 ms at 10 a second, unchanged at 20. Tests with
  the gaps from the user's log (104 to 144 ms not logged, 200 ms logged). Not yet seen in a race log.
- 2026-11-16: The memory test for Linux skipped on Windows (`fix/memory-test-windows`): it asked for the page size,
  which Windows' Python does not have; TurboHUD itself reads its memory there another way. All tests pass on
  Windows again (1344).
- 2026-11-16: Where a section is, while it moves (`feature/move-coordinates`, asked for by the user): in move
  mode a small label at a section's top left shows its place and size, `X 1580  Y 1110  506×270`, X and Y in
  pixels from the top-left of the screen it is on (`hud.place_text`), while it is dragged, sized or nudged and
  when clicked, gone 2 s after the last move and never while locked. On Windows and the Mac it follows each
  move; on Wayland the app shows what Hyprland says at its look 5 times a second. Entering move mode alone
  shows none. The User Guide and Quick Start say so. Tests for the text, the label, lock and Wayland; seen with
  a real window on Windows. Not yet tried by hand on the Mac or Hyprland.
- 2026-11-16: One tint for each group on Windows (`feature/group-tint-windows`, asked for by the user; backlog
  item 3b): Windows keeps a window per section, so each group with tinted sections gets one small see-through,
  click-through window behind them while locked, the box round them and the room between them as on the Mac,
  and those sections no tint of their own. It goes just below every shown section (`Native.place_below`,
  without taking the focus) and is moved only when its box changes. "One tint for each group" now shows in
  the settings window's Look and the tray's Options on Windows, off by default there until the user has seen
  it over TSU (on by default on the Mac as before); the User Guide says so. Tests offscreen for the box, the
  switch, move mode, moved and emptied sections and the default per system; with real windows on the user's
  PC the tint sat right below the sections, on top and click-through. Not yet seen over TSU in a race.
- 2026-11-16: The window count probe on Windows (`docs/window-count-windows`; backlog items 1, 1c and 3b): run
  by the user over TSU in Fullscreen (without Exclusive) on a 5120x1440 screen, with 19 boxes. Every phase
  showed over the game, so the overlay works over Fullscreen on Windows; 120 FPS in each (TSU's cap there).
  Measured too: one window per screen costs DWM about three times the GPU of a window per section (3.9%
  against 1.3%), no less CPU. Decided with the user: Windows keeps a window per section (players' PCs may be
  weaker), and one tint per group there will be a small window behind each group, off by default at first.
  Results in `experiments/README.md`; Linux still to measure.
- 2026-11-16: TurboHUD's own memory in the log (`feature/log-own-memory`, asked for by the user, as long as it costs
  nothing; the tester's Mac had 2.9 GB of 18 GB left with TSU and the whole HUD): "memory: TurboHUD N MB (most so
  far N MB)" once at the start and with each 30 s summary of reads and frames in a race (`turbohud/core/memory.py`).
  What Activity Monitor shows on the Mac (the physical footprint; the same as macOS's `footprint` tool, checked),
  the working set on Windows, the resident size on Linux. One system call of about 8 microseconds every 30 s.
  Measured on the user's Mac in move mode with every section's preview: 243 MB (peak 245), flat over 20 s. Tests;
  not yet run on Windows or Linux.
- 2026-11-16: The tester's log with build 2026.11.16 in backlog item 0 (`docs/tester-log-2026-11-16`): TurboHUD ran
  smoothly (frames steady, drawing 8 to 21%, no error), and the new presets, options and layout 8 worked; the stall
  on the 30 s beat is back (150 to 225 ms reads at :04 and :34); he reads 20 a second by his own setting. Asked:
  stutter times, and 10 reads a second. The log stays local.
- 2026-11-16: The last 3 tests that failed on Windows pass (`fix/windows-test-failures`; backlog item 1): all
  three were Linux-only code with Linux assumptions. `system_env` splits LD_LIBRARY_PATH with ':' (was
  os.pathsep, ';' on Windows), the probe's `run_game` passes on SIGHUP only where there is one, and the Steam
  launch option's path uses '/' everywhere. Nothing changes on Linux. Full run on Windows: 1323 tests, OK.
- 2026-11-16: The full test run on Windows stopped with an access violation (`fix/dialog-tests-fonts-windows`):
  `tests/test_dialogs.py`, the first Qt tests in a run, started Qt without the Windows fonts folder that the
  other Qt tests give it, so the font tests after them crashed. It now sets it too; the app was not affected.
- 2026-11-16: A switch for move mode's grid, asked for by the user (`feature/grid-switch`): "Move mode grid", in the
  settings window's Look and the tray's Options, on by default; turned off in move mode the grid goes at once, and
  comes back when turned on. The User Guide says so. A settings test; a 6 s start in move mode clean (grid shown).
  Not tried with the grid off by hand.
- 2026-11-16: The save window opened behind TurboHUD on the Mac, reported by the user (`fix/save-window-on-top`):
  TurboHUD's windows sit at window level 1000 (above TSU's Fullscreen), and the system's own save and open windows
  at the normal level, so Export, Import and Save design opened behind the panel, the layouts window and the
  sections. On the Mac (Native.dialogs_on_top) they and the warnings and About now use Qt's own window, raised to
  TurboHUD's level as it opens (`turbohud/overlay/dialogs.py`); checked on the Mac: the export window at level 1000,
  as the layouts window. Windows and Linux keep the system's own, as before. Tests for the helpers.
- 2026-11-15: The Layouts window's buttons cut off, and window titles in capitals, reported by the user
  (`fix/layouts-buttons-and-titles`): at move mode's start Design for shows "5120x1440 (this screen)", wider than
  the window was made for, so the list, Design, Save design and Cancel were cut off. The list now sizes to its
  longest entry and the window grows with it. Titles: TurboHUD - Layouts, Move Mode, Settings, Car Classes, Design
  Screen, Grid. A test makes the list as the app does and checks every button's width; seen in a render with the
  Mac's own style.
- 2026-11-15: One tint for each group on the Mac (`feature/group-tint-mac`, asked for by the user): while locked,
  the Mac's one window draws one tint round each group's sections with their tint on, the room between them too,
  and those sections no tint of their own. A switch, "One tint for each group" (tray Options and the settings
  window's Look; only where the one window is, the Mac), on by default. The group's whole tint is drawn again only
  when it changes (a section moved, emptied, its tint switched), not at each new text. Windows and Linux keep a tint
  per section until the window count probe is run there (backlog items 1c and 3b). Tests offscreen for the tint
  between sections, no double tint, a moved section, the switch; a 6 s start clean. Not yet seen over TSU.
- 2026-11-15: Seven section groups, A to G (`feature/groups-a-to-g`, asked for by players; A to D before): in the
  move-mode panel's Group lists and its "Same text size and width" buttons; the User Guide says A to G. Tests for
  the settings and the panel; the panel stays within its width.
- 2026-11-15: Nearby cars' short list, on by default (`feature/nearby-cars-short-list`, asked for by players; the
  user chose to keep their own row and to ship it on): the leader, the car ahead, you and the car behind, 4 rows;
  off ("Nearby cars: only the leader and the cars next to you", in the tray's Options and the settings window's
  Sections), the 3 ahead and 3 behind as before. Spectating, 4 rows too. Layout 8 shrinks a saved Nearby cars box
  (and in presets) to its 4 rows once; the shipped layouts' boxes are 4 rows tall. Built on
  `feature/nearby-cars-bigger-default`. Tests for the rows, the setting, the upgrade, the preview and the shipped
  boxes; a 6 s start converted the Mac's settings to layout 8 (the old file kept beside it). Not yet seen in a race.
- 2026-11-15: Nearby cars' text as large as the Standings' in the shipped layouts (`feature/nearby-cars-bigger-default`,
  a player found it too small; the user chose a bigger default): 10 px at 1920x1080 (was 8), 14 at 2560x1440 (was
  10), 20 at 5120x1440 (was 15) and so on, its line spacing lowered (225% to 100 or 125%) so its box is no taller
  and touches no other section. Layouts players placed stay as they are: the User Guide points to Size px. A test
  keeps it at least the Standings' size. Not yet seen on screen.
- 2026-11-15: The window count probe runs on Windows and Linux too (`feature/window-probe-everywhere`), to tell
  whether one window per screen (as the Mac draws locked) would help there: it reads TurboHUD's settings in
  each system's folder, keeps its windows on top through each system's Native (on Hyprland floated and pinned,
  each with its own title), and has a third phase, one window per screen, as TurboHUD's HudCanvas. Fixed:
  closing the windows for the last phase quit it, so "nothing again" was cut short. Run on the Mac (all five
  phases); not yet on Windows or Linux (backlog item 1c). The day's other requests are backlog item 3b.
- 2026-11-15: Five named presets, loaded by the kind of event, in a Layouts window (asked for by players,
  `feature/named-presets-by-mode`): presets 1 to 5 (Ctrl+Shift+4 and 5 on Windows, the Mac and Hyprland, and
  `--preset 4`/`5`; AGENTS.md's Hyprland exception says so, approved by the user), each with a name of up to
  24 letters. Per kind of event (Recording, Hotlapping, Race, Special event: an arena's Battle, Sumo, King of
  the Hill, Tag ...) a preset or Off, all Off at first: it loads once as an event of another kind than the
  last begins (race.EventModes, from the replay and hotlapping flags and the event mode's class), not in move
  mode, not when empty; practice cannot be told from a race. At the user's wish the presets, files and Design
  moved from the panel into a Layouts window (**Layouts…**). Tests for the settings, the modes and the window;
  the guides, README and read-me updated. Not yet tried by hand nor in TSU (backlog item 3).
- 2026-11-15: The test command in RESUME.md runs in `.buildtools/venv` (`docs/resume-test-command`):
  with Homebrew's `python3.13` alone the Qt tests failed for want of PySide6; in the venv all pass.
  README and AGENTS.md say the same for macOS and Linux; Ruff's line names the Mac too. Windows unchanged.
- 2026-11-15: The guides checked against the app, the User Guide in full and the Quick Start short, asked for by
  the user (same branch, `feature/radar-explained`): the Quick Start rewritten to about 110 lines (was 150),
  one short line per section and feature, pointing to the User Guide. Corrected where the app had moved on: on
  Windows, the Mac and Linux nothing shows while TurboHUD waits for TSU, then the Clock; "Time since start"
  only on a system TurboHUD cannot read TSU on (the guides, README and both Read Me First files had promised
  it, or a clock, at the first start); the standings' heading row, steady columns and width; classes need two
  cars; Nearby cars' tag or class and place and the name giving up letters to pit times; which edge sets the
  text size and why a side springs back; HOW_IT_WORKS' table and its old section names. AGENTS.md's rule
  stands; the memory notes the short Quick Start.
- 2026-11-15: The radar explained in the guides, and its preview with everything on it, asked for by the user
  (`feature/radar-explained`): the User Guide's Radar section says what it shows and when (half a second
  faint, alongside full, not standing) and has a table of every object: you, red, yellow, grey, a class colour
  with its warning round it, the cyan slipstream cone, the cyan outline of the car you draft, the arrow at the
  edge; the Quick Start names them. In move mode the radar showed only the one car behind that the preview
  race had; `preview.preview_radar` now shows a car beside, one closing in, one ahead with its cone and the
  player in it, one far to the side, one past the edge (an arrow) and, with classes, one of the other class;
  it follows the cones option. Tests: every kind there, the options. Not yet: seen on the screen.
- 2026-11-15: Who drafts you, bigger in the Slipstream section, and nothing in it moving, asked for by the user
  (players missed it) (`feature/draft-who-bigger`): "… drafts you 42%" is in the meter's medium text, right
  below it, the name cut to 10 letters (`DRAFTER_NAME_SHOWN`) so the row fits the box (+6 px wide, once: 314 px
  at scale 1); the settings line or last lap's share small below. `draft_rows` always gives both rows, an
  empty one keeping its place, so neither the text nor the bar below it moves as they come and go (the bar
  sits under the text, and before it jumped whenever the "drafts you" row came or went). The box is sized by
  its sample for both, fixed. The preview has a car 12 m behind the player in its slipstream. Guide says so.
  Tests: always two rows, the bigger style, the name cut, the preview's drafter. Not yet: seen in a race.
- 2026-11-15: The slipstream settings line clearer, and explained in the guides, asked for by the user
  (`feature/clearer-draft-settings`): at a race's start the Slipstream section said "Max -10% drag -80%
  downforce reach 30 20°"; now "Up to -10% drag, -80% downforce, 30 m, 20°" (reach in TSU's units, its metres),
  as wide as before (279 px against 294 at scale 1): a two-line or longer wording would have made the box
  bigger, into the user's track map and speed section. The User Guide explains every part of the section
  (the draft share, the downforce it costs, each setting, the last lap's share, who drafts you); the Quick
  Start and HOW_IT_WORKS name the settings. Test: the new line. Not yet: seen at a race's start.
- 2026-11-15: Every standings column optional, a gap to the leader, and class lines without the class column,
  asked for by the user and a player (`feature/standings-columns-gap`): `LAP_COLUMNS` adds `gap`, `class` and
  `overall` (the place and the name always show). Gap: a new column (`Row.lead`, between the tire and Best;
  `lead_right`, `tyre_right` before it), "+7.231" or "+1 L", at the last checkpoint both passed so it holds
  still, to the class's leader in a race with classes, nothing for the leader and a car out of the race; its
  room for "+00.000" (25 px). Class off: no class in the tag column (a driver of no class keeps a clan tag),
  the class lines stay; Overall off: no Ovr column. The settings file also keeps the columns it knew of
  (`lap_columns_known`), so a column added later shows (the class and overall columns as before) until turned
  off. The settings window's columns in two rows of four. Guides say so. Tests: the gap (leader, a car out,
  turned off, per class), the class lines without class and overall, every column off, a column added later.
  Not yet: seen in a race.
- 2026-11-15: The standings' names 18 letters, as the nearby cars', asked for by the user
  (`feature/name-field-18`): `LAP_NAME_SHOWN` is `MAX_NAME_SHOWN` (18, was 20), a longer name cut with '…'; the
  standings box at the default size 484 px (was 499); the shipped layouts' standings widths to match (only
  those numbers, CRLF kept). A snug section's box (the standings) is never wider than its columns need, also
  when a layout or preset is loaded (`text_box`). A tooltip with the whole name on a cut one was built and taken
  out again at the user's word: move mode, the only time one can hover, shows the preview's made-up names.
  Tests: 18 in both, the sample as long, the snug box. Not yet: seen on the screen.
- 2026-11-15: The preview fills every section's room, and names never run into a column, asked for by the
  user (`feature/preview-standings-markers`): the preview race is timed as the real one was (15 laps or 21
  minutes: "Lap 10/15 - 7:14 left · Leader 11", the leader just over the line), a car close by has just pitted
  (its times in Nearby cars), the yellow flag lists a respawn, and with the classes option on it is a two-class
  race (GT3 and GT4, each in a car of its own, as `car_classes` needs), with the overall places. Asked whether
  pit times overlap a name in Nearby cars: names are cut by letters for them (`_short_name`), but a name of wide
  letters (MMWW) could still reach the tag column by 8 px; `draw_hud` now cuts any name with '…' where the
  first column begins (`fitted_name`, `first_column`), the pit time kept whole. Space at the right of the
  standings in earlier images was the drawing script's (no text size set); drawn as the app draws, the last
  column ends at the margin. Tests: the timed title and leader, the pit times close by, the class race and
  its fallback without GT3 and GT4, the fitted name and first column. Not yet: seen on the screen.
- 2026-11-15: The preview's standings show every kind of entry, asked for by the user
  (`feature/preview-standings-markers`): a car just out of the pits (PIT 24.6s, (8.20s) standing), the car in the
  pits (PIT), a shortcut penalty (CUT 2.4s) and a car out of the race (DNF), through race_sections with stand-ins
  for the shortcut penalties and retirements, so the room the columns keep for them is seen filled while
  placing the section. Tests: each entry where it belongs. Not yet: seen on the screen.
- 2026-11-15: The standings follow their columns, and the shipped layouts made again, asked for by the user (same
  branch): unticking a standings column in Settings (or classes and clan tags both off) makes its box narrower
  (`race.standings_section`, as `speed_section` does for the gear; at the default size every column 499 px,
  Flag, Best and Last only 358). A snug section's box is always as wide as its columns need, also at a start.
  The shipped layouts (`assets/presets`) come from the user's current 5120x1440 layout (after layout 7), fitted
  with `fit_layout` to 1920x1080, 2560x1440, 2560x1600, 3840x2160 and, new, 2294x1490 for a Mac
  (`presets.SCREENS`); every section on its screen; the overlaps are the sections touching as in the user's own
  layout. Written with CRLF, as those files were. A first start still takes the screen's layout only where the
  player placed nothing (`first_start_layout`). The standings' side edge: a side adds room but cannot make the
  box narrower than its text needs at its size (by design: the top and bottom edge and the corners set the text
  size), so the user's box, at that least width, snapped back; it is narrower now. Tests: narrower per column
  left out, tags and the overall place with their options, the new size in the downloads and default files.
  Checked: the app started and quit on a copy of the user's settings (layout 7: standings 818 to 769 px). Not
  yet: seen on the screen.
- 2026-11-15: Narrower standings with steady columns, and race reads 10 times a second by default, asked for by
  the user (`fix/standings-tag-gap-reads-default`): `reads_per_second` defaults to 10 (was 20); a saved setting
  stays. Names keep their 20-letter field; every column keeps a fixed room for its widest text (L99, PIT 00.0s,
  CUT 00.0s, JUMP, DNF), so a pit stop, a penalty or a DNF moves nothing. The gap between columns is 0.6 of a
  letter (COLUMN_GAP, was 1.0), for every section with columns. A race without classes or without clan tags
  leaves out their reserved room (`unused_dropped`): the slack goes to the box's right edge, not between the
  tags and the laps. Layout 7 makes saved Standings and Nearby cars boxes, presets included, no wider than
  their text now needs; the shipped layouts too (only those widths: the files keep their CRLF). The standings
  box at the default size: 499 px, was 530. Tests: the reserve without unused columns, the new widths in
  layout 7 (also presets, nothing else, a narrow box stays), the new default. Not yet: seen in a race.
- 2026-11-15: A tidier settings window, and the radar in third person, asked for by the user
  (`feature/settings-tidy-radar-cameras`): the window has two columns under headings (Look, Standings, Sections;
  Radar, Flags, Reading the race; More for an option not placed), the standings' columns in one row (Flag, Lap,
  Tire, Best, Last), and is 514 px tall instead of 736. The radar's cameras are a choice, **Show in: Cockpit
  cameras | Every camera**; Every camera shows it in the views from behind and outside the car too (the
  setting `radar_cockpit_only`, as before; default the cockpit). The icon's menu says **Radar in every camera**
  (ticked: third person too). Guides say so. Tests: the two buttons, shown and said, set from the menu; the
  headings and More; compact with every option (rows 6 px apart: a layout inside another took the columns' 24
  px). Not yet: seen on the screen.
- 2026-11-15: A preview race in move mode, asked for by the user (`feature/move-mode-preview`): outside a race,
  every section shows one moment of a made-up race at WT Raceway Laguna Seca v1.0 instead of its sizing sample:
  lap 10 of 15, 20 drivers, the player 6th, one car in the pits, two lapped, gaps, a car on the radar, fuel,
  tire wear, car health, slipstream, a yellow flag, a shortcut penalty and the real track on the map.
  `turbohud/core/preview.py` builds it as the reader would (LapState, PlayerState, CarState) and runs it
  through `race_sections`, so it looks exactly as in a race and follows the player's options (columns, clan
  tags, sector bars, gear, unit, radar cones). The numbers are the real race's of 2026-11-14 (each driver's
  race time and best lap, from TSU's own results, without names); the track is the map TurboHUD learnt from
  three clean laps there (`assets/preview/laguna_seca.json`, 3551 m), matched to the recording by its
  checkpoint lines. Names, clan tags and flags are made up. Shipped in builds (`PREVIEW` in
  `tools/build_app.py`). Guides say so. Tests: every section has something, lap 10/15 and 6th, the real best
  laps, only made-up names, the pits, radar and map roles, the options, the track's length, the asset in
  the build. Not yet: seen in move mode on the screen, and in a build.
- 2026-11-15: Clearer section names, each with a tooltip, asked for by the user after feedback that "Lap times"
  and "Players" were not clear (`feature/clearer-section-names`): Lap times is now Standings, Players Nearby
  cars, Last and best lap My laps, Lap and time left Race progress, Running lap Current lap, Tires Tire wear,
  Health Car health, Draft Slipstream, Speed Speed and pedals, Proximity radar Radar, Local time Clock, Session
  time Time since start (also its title on the screen). Every section has a one-line `tip`: on its name in the
  panel and, with its name, on its box in move mode. The options that name a section follow (Standings: flag,
  Clan tags in the standings, Sector bars in My laps, Slipstream cones on the radar ...). Saved layouts and
  presets keep working: they use the sections' inner names, which stay. Both guides, README and HOW_IT_WORKS
  use the new names. Tests: every section has a short tip, the panel and the boxes show it, the new names. Not
  yet: seen on the screen.
- 2026-11-15: The grid on the wrong monitor and the mouse jumping on Hyprland, reported by the user
  (`fix/hyprland-grid-and-focus`): the grid went on Qt's main screen, which on Wayland is only the first monitor
  Hyprland names (here the small one above); it now goes on the screen holding most shown sections, else the
  main screen, else the largest (`grid_screen`). And after placing each window TurboHUD focused the window from
  its own start (the terminal), which Hyprland does by moving the mouse onto it: now it gives the focus back
  only where its own window (the panel) has it, to the window focused when move mode began. Tests: the grid's
  screen with the user's two monitors, ties, sections off-screen; no focus where it never left, the window from
  move mode's start, never its own. Checked with this PC's monitors and the logged places: DP-2. Not yet: seen in
  move mode on Hyprland.
- 2026-11-15: Shortcuts on Hyprland, asked for by the user (`feature/hyprland-shortcuts`, backlog item 5):
  Ctrl+Shift+L, Q, 1, 2 and 3 now work on Omarchy as on Windows and the Mac. While TurboHUD runs it adds them to
  Hyprland's live keymap (`hyprctl eval` with `hl.bind`, older Hyprland `keyword bindd`), each running its own
  command line (`--toggle`, `--quit`, `--preset N`), only on keys `hyprctl binds` shows free (Ctrl+Shift+F12 for
  move mode where Ctrl+Shift+L is taken), labelled "TurboHUD shortcut"; at quit it removes exactly those. A
  config reload drops them, so it listens on Hyprland's event socket and adds them again; keys left by a
  TurboHUD that crashed are taken over at the next start. No Hyprland file changes; AGENTS.md has the
  exception the user approved. Both guides, README, the Linux read-me, HOW_IT_WORKS and STACK say so. Tests: key
  names, the Lua and classic commands, escaping, who owns a key, the five keys bound and removed, taken keys
  left alone, the second key, leftovers taken over, rebind after a reload event, no command socket means
  none. Checked on this PC's Hyprland 0.56.2: all five bound, back after `hyprctl reload`, gone after quit. Not
  yet: the keys pressed in a race, and a Linux build with it.
- 2026-11-15: TurboHUD's own layouts in `customization/display_presets`, asked for by the user
  (`feature/default-layouts-in-folder`, on `feature/user-guide-in-builds`): the five shipped layouts are in the
  Windows zip and the Linux tar as `<width>x<height> (TurboHUD default).json`, and at each start the app writes
  them there from `assets/presets` where missing or older (`presets.default_files`; on the Mac, whose folder is
  in the settings folder, that is how they get there). Their own names keep unpacking a new version from
  replacing a player's `1920x1080.json`, and `custom_for` passes them over, so they never put a layout over
  sections already placed (a plain new file there would have, at the next start); a first start takes the one
  for the screen (the same as before, from `assets/presets`), a player's own file still wins. The pack leaves a
  `customization` folder left in `dist` out. Read-me, User Guide, Quick Start and HOW_IT_WORKS say so. Tests:
  the files written, again only when missing or older, the player's untouched, no folder; not counted as one's
  own, an own file of any name wins; at a start placed sections kept, a first start takes the screen's, own
  wins; the zip and tar hold them, nothing twice. All 1218 tests pass. Not yet: a real build opened.
- 2026-11-15: A user guide in every build, asked for by the user (`feature/user-guide-in-builds`):
  `USER_GUIDE.md` explains every section (what it shows, its colours, when it shows), the tray menu and its
  Options, move mode and every column and button of its panel, layouts per screen size, the settings window,
  the shortcuts and Linux commands, and the files. `tools/build_app.py` ships it as `User Guide.txt` beside
  `Quick Start.txt` in the Windows zip, the Linux tar and the Mac disk image (`GUIDES`). The README's long Use
  part is now a summary that points to it. New `tests/test_guides.py`: both guides name every section and
  shortcut; the user guide every panel heading, tray menu item, lap times column and Linux command, and every
  button and label of the move-mode panel and the settings window as the app makes them (offscreen); checked
  to fail with "Redo" and "Penalties" taken out. AGENTS.md: a change a player sees updates both guides in the
  same branch. HOW_IT_WORKS no longer names "Fin" in the lap times (the app has none). All tests pass.
- 2026-11-15: Documentation brought up to the app as it is, asked for by the user (`docs/refresh-docs-2026-11-15`):
  README (Windows live data and its reader, Custom races, the first start's layout per screen size, the Options
  submenu, one copy at a time, About, move mode's grid, nudges, corner and edge resizing, Size px and Lines %,
  Redo, layouts per screen size and the design screen, the newer options, the Linux build), Quick Start (the
  same in short; Single Player marked not yet tried), the Mac and Linux read-mes (the new icon), STACK (the
  modules since 2026-11-03, the reader on Windows, the Linux build, the workflow), HOW_IT_WORKS (Windows, the
  Custom race, the search waits, every section, the files), WINDOWS_AND_CROSSOVER (what is built and left),
  CONTINUE_HERE (today's next steps, stale lines) and backlog items 1, 1b and 3. No code changed. All tests pass.
- 2026-11-15: The tester's log with build 2026.11.14 in backlog item 0 (`docs/tester-log-2026-11-14`), after he
  freed his disk to about 244 GB: TurboHUD ran clean (drawing 9 to 16%, steady frames, no stall every 30 s). Left:
  TSU's race data spread to about 3,090 MiB mid-race as on his bad evening, one hitch of the whole Mac, race reads
  twice as dear as with 2026.11.13.5, and long searches between races; what to ask him. The log stays local.
- 2026-11-15: A test run printed "TurboHUD is already running: switched it to move mode", which looked as if the
  tests had reached the player's TurboHUD (`fix/tests-leave-running-app-alone`). They had not: the line came from a
  test that gives the start a fake TurboHUD answering "ok" (no command in the app's log, and none was running). The
  test now catches the message and checks it, so a test run prints nothing of the kind. All 1199 tests pass.
- 2026-11-15: Design for starts on this screen's size, asked for by the user (`feature/design-own-size-first`):
  each time move mode opens, the list has the size of the screen the sections are on chosen and marked "(this
  screen)", so Design shows one's own layout straight away; a size the list lacks (a scaled screen, say 1707x960)
  is put in it, in order, and gone again on another screen. A test for the panel. All 1198 tests pass. Not yet:
  seen in move mode. Goes with `fix/design-own-size-full` (one's own size shown at 100%, not 88%).
- 2026-11-15: The design screen showed one's own screen size at 88%, asked about by users (`fix/design-own-size-full`):
  the frame for a chosen size could take at most 94% of the screen's width and 88% of its height, even for a size
  that fits as it is. Now a size that fits on the screen (one's own, or smaller) is shown at 100%, the frame covering
  exactly that much of the screen (all of it for one's own size); only a larger size is shrunk, within that margin as
  before. A test (fails on the old code). All 1198 tests pass. Not yet: seen in move mode.
- 2026-11-14: "Quit TurboHUD" was missing from the tray menu on Linux, reported by the user
  (`fix/tray-quit-in-sight`): TurboHUD offered it (seen in the menu it gives the desktop over D-Bus), but omarchy's bar
  shows a tray menu up to 420 px, about 13 rows, and scrolls the rest; with every option the menu had 15 rows and a
  separator, so Quit was out of sight. The ten on/off options, all in Settings too, are now in an Options submenu: the
  menu is Move mode, Options, Relearn this track's map, Settings, About and Quit. All tests pass. Not yet: seen in
  omarchy's bar, the Mac's menu bar and Windows' tray.
- 2026-11-14: Move mode's grid reached across all the monitors, reported by the user (`fix/grid-main-screen`): it
  had a window on every screen. Now it is one window on the main screen only: the one Qt reports as the system's
  primary, else the largest (`hud.grid_screen`). A test for the choice. All 1197 tests pass. Not yet: seen on the
  user's two monitors.
- 2026-11-14: The tint filled only part of some sections, reported by the user (`fix/tint-fills-section`): it
  followed the text, half a margin inside it, so the player list's stopped below its last driver and others fell short
  of their box's edges. The tint now fills the section's whole box, as a section's own colour does (the yellow flag).
  Also asked for: a grid in move mode to line the sections up (`GridWindow`, one see-through, click-through window per
  screen beneath the sections, shown only in move mode): a faint line every 20 px, a stronger one every 100 px and the
  screen's middle in yellow. Tests: the tint reaches the box's edges in the player list, the running lap and the fuel
  (they fail on the old code), none without the option, the grid's lines and its window. All 1196 tests pass. Not
  yet: seen on the screen, and the grid beneath the sections on Hyprland, the Mac and Windows.
- 2026-11-14: The delta bar stayed green while losing time slowly, reported by the user with build 2026.11.14.3
  (`fix/delta-bar-slow-loss`): the delta kept rising by hundredths and turned red only when it jumped from +0.3 to
  +0.7. The colour turned only on a rate of 0.05 s a second held 0.25 s (from 2026-11-11), so a slow loss never
  counted. Now it turns once the delta is DELTA_SWITCH (0.05 s) the other way from the best it reached in its colour
  (the lowest while green, the highest while red), held DELTA_SWITCH_HOLD (0.25 s), however slowly it got there; a
  new lap starts afresh as before. The per-read history is gone. Tests: a slow loss turns it red, a slow gain green,
  the turn counts from the best reached, a jumpy delta keeps its colour; three of them fail on the old rule. All
  tests pass. Not yet: seen in a race.
- 2026-11-14: The HUD came late into an online race, reported by the user with build 2026.11.14.3
  (`fix/search-when-event-begins`): on a server from about 15:09 with no race, the searches found nothing, so after a
  minute the wait between them grew to 20, 40 and 60 s. TSU's log said "an event runs" at 15:11:49 with the next
  search 60 s away; the race was found at 15:12:50. A long wait ended only when the log said the event was over. Now
  it also ends when the log newly says an event runs (from not known or no event): the search comes with the next
  read. A log that keeps saying so keeps the wait. Two tests in `tests/test_race.py` (the first fails without the
  change: the search stayed 59 s away). All tests pass. Not yet: tried online.
- 2026-11-14: Linux build 2026.11.14.2 pinned no section on Hyprland, found by the user running it
  (`fix/linux-bundle-child-env`): its 19 sections came up tiled as normal windows, hard to close, with "TurboHUD window
  not found" for each. hyprctl, started by TurboHUD, got PyInstaller's LD_LIBRARY_PATH and loaded the app's libstdc++
  and libgcc_s from Ubuntu 22.04, too old for it (`GLIBCXX_3.4.32 not found`), so every call failed. The reset the
  probe did for TSU is now `turbohud/core/system_env.py`, used for hyprctl and the game. Checked with the build's own
  `_internal`: hyprctl fails with its LD_LIBRARY_PATH and answers with `system_env`'s. `tools/build_linux.sh` also
  gives `releases/` back to the user (under sudo it was root's). Not yet: a new container build tried on Hyprland.
  All 1189 tests pass.
- 2026-11-14: A Linux build to share with other Linux players, asked for by the user (backlog item 4,
  `feature/linux-bundle-probe`, on `fix/linux-flags-combined`). Built so far, the `.tar.gz` gave live data to no one:
  the launch option named the probe script in a source folder. Now the bundled app is the probe:
  `TurboHUD --probe %command%` hands the game's command to turbohud.tsu.probe before argparse and Qt, and the game gets
  the environment Steam gave (`probe.game_env`: PyInstaller puts its `_internal` folder first in LD_LIBRARY_PATH,
  seen in the built app's own environment, and adds `_PYI_*` variables). `TurboHUD --launch-option` prints the line
  for Steam (the app's own path, quoted), and the self-test reads a `sleep` child (sys.executable is TurboHUD in the
  app). The `.tar.gz` holds `tools/linux_read_me.txt` as `Read Me First.txt`: needs, install, the Steam step, use,
  reporting. `tools/build_linux.sh` builds in an Ubuntu 22.04 container from `git archive HEAD` (PySide6 6.11 needs
  glibc 2.34; this PC has 2.44). Checked with a build on this PC: smoke test passed; `--probe` with a stand-in game
  got Steam's LD_LIBRARY_PATH back, no PyInstaller variables, all its arguments, and its exit code passed on;
  `--probe --self-test` read its child and was refused the terminal. All tests pass.
- 2026-11-14: Linux HUD frames failed since 2026-11-11 (`fix/linux-flags-combined`), found while building for
  Linux players: in `run()` the Linux pedals' `from turbohud.tsu.controller import Pad, combined` replaced the
  flags' `combined` (turbohud.core.flagstack, from `23ae315`), so with the yellow and blue flag sections there every
  tick raised a TypeError after reading the race, before any section or the tray text was updated (about 200 a
  second in the built app's log; its smoke test never quit). The pedals' one is imported as `with_pad` now. New
  `tests/test_import_names.py`: no function in `turbohud/` imports one name from two places (one per branch of an
  if is fine); it finds this clash in the old `app.py`. All 1179 tests pass.
- 2026-11-14: Build 2026.11.14 for the tester, asked for by the user: 2026.11.13.5 with Custom race and Single
  Player (`fix/custom-and-single-player`, from the Windows PC). All 1175 tests pass; smoke test of the built app
  passed. Build `releases/TurboHUD-2026.11.14-macos-arm64.dmg` (33.7 MB, sha256 b0f12642...). The test sheet names
  it, asks for one Custom race and one Single Player event, and first for 20 to 30 GB of disk freed (backlog item 0).
- 2026-11-13: The tester's stutter, most likely his Mac, asked for by the user (backlog item 0, on hold). With
  2026.11.13.5 his log through an evening of huge stutters has no slow read, no slow frame and collections of 0 to
  10 ms; 5 reads a second stuttered as 20; in a later online race with the user (both logs clean) at most one
  stutter. His Mac has 2 to 3 GB of disk free and about 3 GB of memory left while racing, so no room for swap:
  he frees 20 to 30 GB, restarts and races again. No code change.
- 2026-11-13: Build 2026.11.13.5 for the tester, asked for by the user: as .4, with slow frames logged only when
  they bring a new read (no end-of-race noise). Smoke test of the built app passed. Build
  `releases/TurboHUD-2026.11.13.5-macos-arm64.dmg` (33.7 MB, sha256 97cd15c2...); the test sheet names it.
- 2026-11-13: The tester's log with 2026.11.13.4, and no end-of-race noise, asked for by the user. The log (two
  races, 18:44 to 18:58): garbage collections 0 to 2 ms, none in a freeze, so not the cause; the HUD's slow frames
  follow slow reads (a race frame waits for a read up to 100 ms). One read stalled 143 to 192 ms at 18:46:07.8,
  18:46:37.8, 18:47:07.8, 18:48:07.8 and 18:58:07.8: on an exact 30 s beat from the reader's start, none from 18:48
  to 18:58; three of them in reading TSU's memory (191, 142, 190 ms, usually 1.5), two on the way to and from the
  reader in the bottle. The Rust reader has no 30 s timer (it only answers), so something in the bottle or the Mac
  on a 30 s cycle (Steam in the bottle, Wine, TSU). Drawing 12 to 19%; costliest fuel 1.5 to 1.9 ms a frame, lap
  times 1.4, players 1.0 to 1.2, speed 0.9. Now a slow frame is logged only when it brings a new read: one without
  waited for the reader (whose slow read is logged), and at a race's end such frames every 100 to 150 ms had
  filled the log. Tests: that case; all 1170 pass.
- 2026-11-13: Freezes in the log, and build 2026.11.13.4 to find them, asked for by the user: the tester's log with
  2026.11.13.3 (one race, 7 minutes, stutter again) had reads of 3 ms in one trip and frames 53 ms apart, but about
  once a minute a read and a frame stopped together for 0.15 to 0.35 s (in every 30 s with a slow read, a slow
  frame), so something held all of TurboHUD; his log with 2026.11.12.6 already had them, before the day's changes.
  Drawing was 7 to 8% early on, in move mode, then 19 to 21% locked, as with .4. Now (`turbohud.core.stalls`):
  each read or frame of 100 ms or more is logged at once with its time to the millisecond and how much of it was
  Python's garbage collection (`GcWatch`, through `gc.callbacks`), and for a read how much was the game's memory (the
  reader in the bottle), to tell a pause in TurboHUD from one in the bottle or the system; each collection of
  20 ms or more is logged, with a summary every 30 s in a race; and the costliest sections to draw, in ms a frame
  (`SectionWindow.drawing_by`, on the canvas and in the sections' own windows). Nothing else changed. Tests: the
  collections (slow, summary, overlap, Python's own), the slow frame and read lines, the sections' line; all 1169
  pass. Smoke runs (source and built) clean. Build `releases/TurboHUD-2026.11.13.4-macos-arm64.dmg` (33.7 MB, from
  the branch); the image's 205 files and the 176 packed modules checked for the privacy terms, none. The test sheet
  starts with a stutter part: one race of 10 minutes with the clock times of each stutter, then the same track
  with TurboHUD closed; Part 7's command also prints the new lines.
- 2026-11-13: TurboHUD in a Custom race and in Single Player, asked for by the user (both main-menu entries): TSU
  has no active server there (`Services.m_activeServer` null), so the HUD found nothing and showed only the clock.
  Read on the user's PC during a Custom race (20 players, 19 AI): the race is in a `TS.HostEventController` whose
  `m_server` is null, with the same fields at the same places as the online `TS.ClientEventController`. The race
  search now looks for both classes (one pass on Windows, a second pass after the online one elsewhere), and the
  quick look near the last race too; a host controller with a server (a race hosted for others) is passed over, as
  the game reads that through its client controller. Checked live with the branch's reader: the race found in one
  search (23.2 s), then each read at once, 20 players, lap 4 of 61, the player driving. Tests: 5 new (found and read,
  kept without a search, one pass with several values, a controller with a server, a game without the class); the
  fake game counts a search's passes as one search. Not seen yet: a Single Player event (expected to be the same).
- 2026-11-13: A 3840x2160 layout from the user's own design, asked for by the user: `assets/presets/3840x2160.json`
  is the user's 2560x1440 design (the same 16:9 shape) at 1.5 times, every position, size and text size, so the
  arrangement is exactly theirs; a copy is in the user's `customization/display_presets` to adjust on the design
  screen. The design screen now starts from one's own layout for that size there, else the shipped one (it took
  the shipped one only). Checked in the app offscreen on a 5120x1440 screen: Design 3840x2160 (at 59%), then Save
  design, gave the layout back within 5 px and 1 text size (the frame's rounding); the blue flag, delta bar, radar
  and track map, whose boxes set their size, carry no text size of their own.
- 2026-11-13: Build 2026.11.13.3 for the tester (`releases/TurboHUD-2026.11.13.3-macos-arm64.dmg`, 33.7 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` with the move-mode panel that
  fits small screens, merged and pushed with GitHub's main (the smoke test with settings of its own, the Rust
  reader's Windows note). Smoke test passed (now with its own settings); the image's 205 files and the 175 Python
  modules packed in the app checked for the privacy terms, none. The test sheet names it and adds check 28 (the
  whole panel on the screen). It replaces 2026.11.13.2, still in `releases/`, to be removed by hand. Tests on
  `main`: all 1158 pass on the Mac.
- 2026-11-13: The move-mode panel fits small screens, reported by the user: on the Mac it had grown to 991 px
  tall (the Size px and Lines % columns, the layout rows), more than a small Mac laptop's usable screen, so Lock,
  Settings and Quit could be off it. The rows of sections are now in a scroll area (`MovePanel.rows_area`), and
  before the panel shows, the app fits it to the screen it opens on (`MovePanel.fit_height`, called in
  `panel_spot`): 16 px of room above and below, the rows scrolling where they do not all fit (at least 160 px of
  them), the help, presets, layouts and the buttons always shown. On a tall screen nothing changes (991 x 542 px on
  the Mac, the same as before). The scroll bar's room is the style's width, as the Mac's overlay bar reports none
  and covered the Lines % column. Tests: a new one for the fitting (none, just enough, 600 px, too short, back);
  the three panel height tests fit to an 800 px screen first, as the app does; all 1156 pass on the Mac (the four
  offscreen-only failures are gone). Checked on the Mac (cocoa): 868 px on a 900 px screen, 768 on 800, 668 on 700,
  the scroll bar beside the last column. Smoke run: move mode showed the panel, no traceback. Not yet tried by hand
  on a small screen.
- 2026-11-13: Next steps corrected, asked for by the user: the Rust reader on Windows was still listed as not yet
  run there; it has read the user's races on the Windows PC since 2026-11-11. Left on Windows: the overlay over
  TSU in Fullscreen and Fullscreen Exclusive.
- 2026-11-13: Build 2026.11.13.2 for the tester (`releases/TurboHUD-2026.11.13.2-macos-arm64.dmg`, 33.7 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` after merging GitHub's main
  and `docs/tester-build-2026-11-13`, with what came since 2026.11.13: the new icon and About, one TurboHUD at a
  time, arrow keys in move mode, layouts per screen size (the five shipped ones bundled in `assets/presets`, Load
  screen default, Export, Import, Redo, the design screen) and the lap title fixes. Smoke test passed with TurboHUD
  closed; the image's 205 files and the 175 Python modules packed in the app checked for the privacy terms, none.
  The test sheet names it, lists what is new and adds checks 25 to 27 (About and one copy, arrow keys, lap title).
  It replaces 2026.11.13, still in `releases/`, to be removed by hand. Tests on `main` (build-venv): 1151 of 1155
  pass; the four `MovePanelPresetTests` failures are only under the offscreen platform on the Mac (the panel 844 px
  there); drawn with cocoa the panel is 991 px tall, more than some Mac laptops' screens (about 900 px), to look at.
- 2026-11-13: Windows build 2026.11.13.2 (`releases/`, not tagged): the shipped layouts, design screen, display
  presets folder, one TurboHUD at a time, About and the new icon. Checked: the zip holds the exe (new icon), the
  Quick Start, `customization/display_presets/README.txt` and the five layouts (the repository's), and the smoke
  test passed. The smoke test now runs the built app with settings and command socket in a folder of its own
  (`build_app.smoke_env`) and passes only when its log ends with "done": before, it used the player's settings, and
  with a TurboHUD running a built app that only told that one and quit would have passed. Tests: the environment
  per system and where the log is.
- 2026-11-13: The user's own layouts shipped, asked for by the user: `assets/presets` 1920x1080, 2560x1440 and
  2560x1600 are now the ones the user arranged on the design screen (exported, then repaired from the frame back to
  full size), and 5120x1440 the user's newest own layout (bigger blue flag, shortcut warning and local time; lap,
  flags and draft moved). 3840x2160 stays the one fitted from the earlier 5120x1440 layout (none made yet). Each
  has all 19 sections on its screen and holds positions, sizes and text sizes only. Tests pass with them.
- 2026-11-13: Review fixes after the push. Export... on the design screen saved the shrunken layout in the frame
  as a layout for the screen one is on (found in the user's exported files: three named for other sizes all said
  5120x1440); now it saves the design, as Save design does, and Load screen default and Import... are off while
  designing (they would put a full-size layout over it). The arrow keys no longer nudge a section while a dialog is
  open or a file list has the keyboard (Linux's Qt file dialog). `customization/display_presets/README.txt` had been
  committed by mistake (on a branch made before the ignore rule): no longer tracked. Tests: the panel's buttons
  while designing. Checked offscreen in the app: Design 1920x1080, then Export..., wrote a file for 1920x1080.
- 2026-11-13: About, and the new app icon, asked for by the user: "About TurboHUD..." in the icon's menu and an
  "About..." button in Settings open a small window with the icon, the name and the version ("development (run
  from source)" when not built; `app.about_text`). The icon is now `assets/tsu_turbo_hud.png` (the user's new one,
  a neon speedometer with the name), for the tray, the windows and the built app's icon; the old
  `tsu_turbo_hud_00.png` is gone. The Quick Start mentions About. Tests: the text, the icon file and the build's
  icon path, the Settings button. Checked offscreen in the app: About from the menu showed icon, name and version.
  Not tried yet: a build with the new icon (PyInstaller makes the .ico / .icns from it).
- 2026-11-13: Only one TurboHUD at a time, reported by the user (two or more could run): on Windows nothing
  stopped a second copy (the command socket that finds a running one is for macOS and Linux only), and on the Mac
  and Linux two started together could both get past it. Now TurboHUD holds a lock file (`turbohud.lock`, Qt's
  QLockFile) in its settings folder while it runs; a second copy says "TurboHUD is already running" (terminal and a
  message window) and quits before anything else, so it no longer empties the running one's log either. A lock
  left by a TurboHUD that crashed is taken over (its process is gone). On macOS and Linux a plain second start
  still switches the running one to move mode first, as before. Tests: a second lock refused, another process
  holding it until killed, then taken over; main() stops while another runs. Checked offscreen: a second copy
  started while one ran quit at once with code 0, the first ran on with its log whole, the lock went at its end.
  Not seen yet: the message window itself.
- 2026-11-13: The six test errors on Windows fixed, asked for by the user: all were tests of macOS and Linux
  parts run where those cannot work (a file link, which Windows makes only with developer mode; `os.getuid`;
  `fcntl` for the Linux controller reader; Unix sockets for the control and probe sockets). The link is made where
  allowed, the control path test passes its user ID, and the socket and controller tests are skipped where the
  system lacks them (they still run on the Mac and Linux). The app is unchanged. Windows: 1110 tests, all pass
  (27 skipped).
- 2026-11-13: Layouts of one's own in `customization/display_presets`, asked for by the user (easy to find and
  share): the folder sits beside the program (the one holding TurboHUD.exe, TurboHUD, or on the Mac TurboHUD.app;
  from source the repository, gitignored), in the settings folder where that one cannot be written to. Export...,
  Import... and Save design... open it (made with a read-me where missing). At every start a layout there made for
  the screen's exact size is taken, once each time the file is new or has changed (its digest is kept as
  `applied_preset` in the settings), so moving sections afterwards sticks; otherwise a first start takes the
  nearest shipped layout, fitted. Load screen default takes the one there first, then the shipped one. The Windows
  zip and the Linux tar hold the empty folder with its read-me. To ship a layout with the app, it still goes into
  `assets/presets`. Tests: app folder (exe, .app, source), the folder's fallback, the read-me, the exact-size pick,
  taken once and again when changed, the archives' read-me. Checked in the app offscreen on a copy of the settings:
  Export offered `<repo>/customization/display_presets/800x800.json`; an 800x800 file there was taken on the first
  start and not again on the second.
- 2026-11-13: "Load screen default", and Export offers the shipped folder, asked for by the user: the button that
  loads the shipped layout for the screen is named so (it read as if it saved). Export, run from the source folder,
  now offers `assets/presets/<width>x<height>.json`, as Save design does: saved there, the layout is the shipped
  one for that size with the next build (once committed to `main`); the packaged app offers the home folder.
  Checked in the app offscreen: Export offered assets/presets, nothing written.
- 2026-11-13: Arrow keys nudge a section in move mode, asked for by the user (fine adjustments): clicking a section
  selects it (a frame in the highlight colour) and gives TurboHUD the keyboard; the arrow keys then move it 1 px,
  with Shift 10 px (`hud.nudge`), as a drag, so its group follows and a run of nudges is one step for Undo. Not
  while a number, list or text box has the keyboard (there the arrows change its value); locking clears the
  selection. Move-mode help text says so. Tests: the steps; driven in the app offscreen (move mode, the radar
  clicked, right and Shift+down: moved 1 and 10 px, no error).
- 2026-11-13: Layout presets per screen size, asked for by the user: shipped defaults for 1920x1080, 2560x1440,
  2560x1600, 3840x2160 and 5120x1440 (`assets/presets`, bundled), the 5120x1440 one the user's own layout, the
  others fitted from it; presets of one's own to make and share. A preset file (`turbohud.core.presets`) holds the
  layout from the screen's top left (positions, sizes, text sizes written out, options) and the screen size,
  nothing personal. Fitting (`fit_layout`) keeps the order: the sections scale by the heights' ratio (less where
  they would not fit side by side), the room between them is shared out on each axis, and spare room by where each
  section is, so sections keep to their edges and none come to overlap. A first start takes the shipped layout for
  the main screen (the nearest shape fitted where none is made for it; `app.first_start_layout`). Move-mode panel:
  Screen default, Export... and Import... (a file for another size is fitted) beside the presets, Redo beside Undo
  (`LayoutHistory.redo`, ended by a new change), and a design screen: "Design for" a size shows a frame on the
  screen standing for it, to scale (3840x2160 at about 59% on 1440 high), that size's layout inside to arrange
  with the usual tools; "Save design..." writes it at full size (offering assets/presets from the source folder),
  Cancel or Lock bring the own layout back. Tests: files, fitting (inside, order, edges, sizes, no new overlaps),
  nearest size, defaults, the first start, Redo, the design frame and its round trip, the panel. Run offscreen:
  first start and with the user's settings, no error. The panel's buttons and the design screen not yet tried by
  hand. The shipped 1920x1080 layout's smallest text is 8 px: the user's layout is wide, to be redone in the design
  screen.
- 2026-11-13: The leader label shows for 6 s as the leader crosses the line, and says "Final lap", reported and
  asked for by the user (it flickered while shown): the moment it began was taken from whichever car on the
  leader's lap came first in the list, so it jumped as others crossed; now it is the first car to begin that lap
  (`_leader_crossed`). The label shows for `LEADER_SHOWN` (6 s) from that crossing, fading in and out over half a
  second each: the leader's lap where it is ahead of the player's, or "Final lap" as the leader begins the last
  (the last of the laps set, or in a timed race the lap begun once the time is up), whether or not the leader is
  the player; none once a car has finished. Tests: the window and fades, final lap (laps and time), the winner in,
  a second car crossing.
- 2026-11-13: The leader's lap fades in at the end of the lap title, asked for by the user (it jumped in): it moved
  from the middle to the end ("Lap 3/13  -  16:23 left · Leader 4"), so nothing before it moves when it appears,
  and it fades in over half a second (`LEADER_FADE`) from the moment the leader began that lap, by the race clock
  (`race.lap_title_row`; no state kept). The painter draws a tail whose colour is 'name@share' at that opacity,
  outline and all, so no dark outline shows before the text. Tests: the order, the fade at its start, middle and
  end; checked in an offscreen render.
- 2026-11-13: The lap title no longer cut off, reported by the user: with the leader a lap ahead the title
  ("Lap 3/13 · Leader 4  -  16:..") was cut after the time's colon. Its box is sized from the section's sample,
  which had no leader part, and since text sizes a text keeps its size. The sample now has it ("Lap 13/13 · Leader
  13  -  21:00 left"), so the box is wide enough (a saved box widens by itself: never narrower than its text), and
  in every text section a live text still wider than its box is drawn just small enough to fit, not cut
  (`hud.fitting_scale`; the text size is kept otherwise). Tests: the lap box at three sizes, the fit, the pedal bars.
- 2026-11-13: Windows build 2026.11.13, asked for by the user: `releases/TurboHUD-2026.11.13-windows-x64.zip`
  (42.2 MB, sha256 in the .sha256 beside it), from `main` (ddc0031) with what came since 2026.11.12.7: text sizes
  (global and per section, corners size the text, edges add room, line spacing), DNF, the stop time only in a pit
  box and a minute standing ending a visit's timers, replays after a race and back within a read after a rewind,
  the radar's edge arrows only behind and only in cockpit cameras (an option), one class when every car is the
  same, the 20-letter lap times name field and the overall place, qualifying by best lap, move mode staying on a
  click elsewhere and ending as a race starts, no false wrong-way after a jump, and the gear with rev lights in
  the speed section (an option). The zip's reader is the one built from `main` (unchanged since .2, checked byte
  for byte). Smoke test passed (a TurboHUD from the source folder was running); the zip and every file in it
  checked for the privacy terms, none; no other players' names in the code. Not yet tried by hand.
- 2026-11-13: Build 2026.11.13 for the tester (`releases/TurboHUD-2026.11.13-macos-arm64.dmg`, 32.7 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` after merging GitHub's main
  (fast-forward, no conflicts, nothing to push), with what came since .7: text sizes in pixels with edge and corner
  resizing and line spacing, resizing at every edge, move mode staying on a click and ending when a race begins,
  the gear and rev lights, the radar only in cockpit cameras and arrows only behind, DNF, pit stops timed only in
  the box, the lap times' name field and Ovr column, one class for one car, qualifying by best lap, and the replay
  fixes. The Rust reader is unchanged since .7. Smoke test passed with TurboHUD closed; the image's 200 files and
  the 174 Python modules packed in the app checked for the privacy terms, none. The test sheet names it, lists what
  is new, updates check 13 (radar) and 20 (replay rewind) and adds checks 21 to 24 (text sizes, move mode, gear and
  revs, pit box). Tests on `main` (build-venv): 1110 of 1113 pass; the three `MovePanelPresetTests` failures are
  only under the offscreen platform on the Mac (its buttons get an 80 px minimum, the panel 816 px): drawn with
  cocoa, every button fits and the panel is 950 px tall (915 before the merge, for the Size px and Lines % columns).
- 2026-11-13: R only while reversing, 1st while standing, asked for by the user: the gear shows R only while TSU's
  reversing flag is on and the car goes backwards (faster than 0.5 units a second, `GEAR_REVERSING`), and 1 while
  the car stands (slower than 0.5 either way, `GEAR_STANDING`), whatever the engine sound's gear and the flag;
  a car sliding backwards after a spin, not in reverse, keeps its gear (`race.shown_gear`). Tests: each case.
- 2026-11-13: Reverse shows R, and the speed section's lines stay put, reported and asked for by the user: the
  engine sound has no reverse gear (reversing showed its gear 2), so the reader also reads
  `TS.VehicleState.reversing` (`CarState.reversing`) and the gear shows R. The speed is a number right-aligned in a
  three-digit slot with the unit after it (`SPEED_SLOT`), and in a section with pedal bars every line is in the
  middle of the box, measured with its digits as zeros: the gear centred above the speed, neither moving as the
  numbers change (also without the gear). Tests: R from the reader, the speed's slot and unit; checked in an
  offscreen render (8, 98 and 171 km/h end at the same place, the gear in the middle).
- 2026-11-13: The gear and rev lights in the speed section, asked for by the user (like a race car's dash), the
  separate Gear section dropped: with the option ("Gear and revs in the speed section") the speed section shows the
  gear in large digits above the speed and the rev lights below it, between the pedal bars (`hud.speed_section`;
  a level bar in a section with pedal bars keeps between them, and the text and lights are centred together).
  Off, the section is as it was and nothing of it is read. Drawing: inside the speed section, redrawn anyway as the
  speed changes, the lights cost next to nothing more. Tests: the section with and without, the rows and lights;
  checked in an offscreen render.
- 2026-11-13: Gear and revs, asked for by the user: TSU's cars have no gearbox of their own, but the engine sound
  has one (`TS.EngineAudio`, through `VehicleModel.m_engineAudio`): `m_gear`, counted from 0 (it picks the gear's
  ratio from `m_gearRatios`: a replay matched the ratios that way), and `m_enginePitch`, which rose from about 0.55
  to 0.9 in each gear and dropped at each upshift. A new Gear section (car group) shows the gear (`CarState.gear`,
  1 the lowest) and below it rev lights in 10 segments, green, yellow and red as in a GT or F1 car, lit one by one
  (`race.rev_lights`, `rev_share`); the gear turns red near the shift. An option, "Gear and revs" (settings window
  and tray, on by default): off, or with the section hidden, nothing of it is read (`LapReader.read_gear`), for a
  slower PC. Tests: the reader (counted from 1, none, a wrong gear, turned off), the lights, the section, the
  setting; checked in an offscreen render.
- 2026-11-13: No other players' names in the repository, asked for by the user (a check for private data): the
  privacy check over all 567 commits found none of the user's own terms; two real drivers' names, from replays
  read today, were in a note and in tests, and are replaced ("a car", made-up names). They stay in the history
  of the commits that added them. AGENTS.md now says other players' names never go into tracked files or commit
  messages (the pre-push hook does not know them).
- 2026-11-13: No false "wrong way" after a jump, reported by the user: after a recording was started again, drivers
  driving normally were flagged as driving the wrong way. Each car's place on the learnt track is kept and looked
  up next time only near it; after the cars jumped, the search near the old place could take a part of the track
  running close by the other way. A read of the same replay from fresh (no kept places) showed no flag at all.
  Now the yellow flags forget every car when the race clock goes back (a replay started again or rewound, a new
  race), and a car further from where it was than any car drives (`YELLOW_JUMP_LEAST` 30 units, or 150 a second:
  put back on the track, a replay jump) is looked up on the whole track again, its wrong way count started anew.
  Tests: driving on, a jump, a wrong way building up then a jump, the clock going back.
- 2026-11-13: Corners size the text, edges add room, asked for by the user (the speed section's pedal bars could
  not be longer without bigger text): in move mode a text section's corner sets its text size, and every edge adds
  room: the top or bottom edge height (the text centred and its size kept; the pedal bars run the box's height),
  the left or right edge width. `hud.text_box` keeps a taller saved box as it kept a wider one; a new text size
  (Size, global, Match) fits the box tight again. Move-mode help text updated. Tests: a corner, the bottom and top
  edges (never shorter than the text), a taller box kept, the bars' length.
- 2026-11-13: A replay shows again within a read after a rewind or a stand, reported by the user (the HUD took long
  to show in a recording). The log: a rewind makes the replay's race go for a moment (m_eventRunner null), and
  TurboHUD let it go and searched, about 10 s a search with 10 s between, so the HUD came back after about 30 s;
  a replay standing 10 s without a pause was taken as closed, and found again only by a search. Now the replay
  player last lost is looked at again at every read for a minute (`LapReader._replay_back`, `REPLAY_BACK_FOR`):
  a few small reads, taken back as soon as its race is rebuilt or its clock moves from where it stood ("the replay
  plays again" in the log); after a minute, or once TSU freed it, only a search finds a replay, as before. Tests:
  a rewind and a stand taken back without a search, after a minute by a search.
- 2026-11-13: The proximity radar only in cockpit cameras, asked for by the user (a setting, on by default): TSU's
  camera keys 1 to 9 and 0 give TS.CameraPropertiesUpdater.m_selectedPreset 1 to 10, but a player can make any of
  them first person, so the reader goes by the camera itself: the race controller's m_audio.m_raceCameras
  .m_cameras[0] .m_cameraPropertiesUpdater .m_properties, a TS.RaceCameraProperties whose cameraPosition
  (TS.CameraPositionMode) is AlignTarget (3, a camera that turns with the car) and whose distance is within a car
  length (`LapState.cockpit`, `LapReader.cockpit_camera`). Read in a replay on the user's PC: their first-person
  keys 4 to 7 AlignTarget at 1.5 to 2.2, the others FixedAngle, BehindVelocity or FullPlayableArea at 12 to 80;
  the reader's check followed every switch. The radar hides only with the setting on and the camera known to be
  outside the car (where it is not read it shows, as before), and follows the cars meanwhile. Setting "Proximity
  radar only in cockpit cameras" in the settings window and the tray menu. Tests: the camera's view (cockpit,
  behind, far, not read), the radar shown or not, the setting saved. Not yet seen in a live race (same path, through
  the host or client controller).
- 2026-11-13: Move mode ends when a race begins, asked for by the user (option 1 of two): with a click elsewhere
  no longer ending it, a forgotten move mode would last into the race. `race.RaceStarts` tells once when a race
  the player drives begins (the grid is set and its clock starts: `on_grid` turns on), not in a replay nor while
  spectating; the app then locks ("a race began: locking" in the log). A race already running when TurboHUD
  starts or when move mode begins is no start, so move mode can be used mid-race. Tests: once at the start, a race
  already running, the next race, replays and spectating. Run once offscreen: no error.
- 2026-11-13: Move mode stays on a click elsewhere, asked for by the user: it ends only by its shortcut or the
  panel's Lock (or the tray menu). Before, when another app became active (a click on the game or the desktop)
  TurboHUD locked itself, on Windows, the Mac and Linux without Hyprland (`on_state`, `Native.auto_lock`, both
  gone). The reason it was there: on the Mac the game's mouse handling got out of step if it was played while the
  overlay was in move mode (experiments/README.md); to watch for. Tests: the Linux native's test of the old rule
  removed.
- 2026-11-13: A minute standing in the pits stops the timers, asked for by the user: the driver is taken as away
  (AFK) or out of the race. A car standing still anywhere in the pit area, in a box or not, for over a minute
  (`PIT_IDLE_AFTER`, was 45 s of stop time in `PIT_STOP_MOST`) shows plain PIT without timers for the rest of that
  visit, and nothing is kept after its exit; moving in between starts the minute again, and its next visit is timed
  afresh. Standing outside a box counts for this too, else a car left in the pit lane (whose stop is no longer
  timed) would show its entry timer running on. Tests: in a box, outside a box, the rest of the visit, moving in
  between.
- 2026-11-13: The pit stop time only in a pit box, reported by the user: a car stopped in the pit lane outside a
  box (a surface where TSU services nothing) had its stop timed. Read in a replay on the user's PC: TSU's
  `CarStateUpdater.inPit` was on while a car stood in its box (health 342 to 500, then fresh tires) and off
  the moment it moved, and off when it stood in the lane after it; `VehicleState.inPitArea` stayed on throughout.
  The reader keeps it as `PlayerState.in_box`, and `PitStops` counts standing only while it is on (where it is
  not read, standing anywhere in the area counts, as before). The time from pit entry to exit is unchanged.
  Tests: the reader's flag (on, off, not read), a stop in the box then standing in the lane, a stop outside a box.
- 2026-11-13: DNF in the lists, asked for by the user: a car out of the race shows DNF, in the shortcut colour, in
  the lap times where the Last lap is (as CUT does; the rest of the row stays) and in the player list in the gap's
  place (also a spectator's list). TSU keeps no retired mark for a car (only methods and messages by that name), so
  `race.Retirements` goes by what the yellow flags call idle: not finished, outside the pit area, and slower than
  about 29 km/h for 60 s of race time; driving faster again ends it. Tests: the minute, a speed not read, driving
  on, pits/finished/grid not out, the label in both lists. Not yet seen in a race or replay.
- 2026-11-13: Text sections resize by hand again, and line spacing, asked for by the user: in move mode a text
  section's top or bottom edge (or a corner) sets its text size, live and in whole pixels, its box staying tight
  round the text (`hud.font_for_height`, from a table of each size's height: a big number rounds on its own, so
  sizes do not always grow by one); its left or right edge adds room, never narrower than its text. The opposite
  edges stay put. A size dragged back to the global one follows it again. The move-mode panel has a Lines column
  (percent of the usual room between rows, 0 to 300, for sections of several rows; `Section.spacing`,
  `SectionPlace.spacing`, saved only where not 100). The unit moved from the boxes to the headings (Size px,
  Lines %) to keep the panel within two thirds of a small screen. Tests: the height to size, the spacing, saving
  it, the edges (bottom, top, sides, never narrower), the Lines boxes. Run once offscreen on a copy of the user's
  settings: starts and quits cleanly. Not yet tried by hand.
- 2026-11-13: Resizing at every edge and corner, reported by the user: Qt's corner grip pointed and pulled the
  wrong way at times, and no edge could be grabbed. The sections that still resize by their box (radar, track map,
  delta bar, blue flag) now resize at any edge or corner in move mode (`hud.resize_edges`, 8 px), the cursor
  showing which way; the desktop resizes them (`startSystemResize`), and where it cannot (macOS) TurboHUD follows
  the pointer itself (`hud.resized`, the opposite edges kept). A small mark in their bottom right corner in move
  mode. Text sections have no corner: their text size sets their box. Tests: the edges, the fallback resize, the
  cursors. Also run once offscreen on a copy of the user's settings: layout 6 converted, global 22 px, boxes as
  before but for three whose text had been shrunk to their width (fuel, speed, players: now as tall as the text).
- 2026-11-13: Text sizes, asked for by the user (the box no longer sets the text's size): a text section's size is
  its normal text in whole pixels (the lap times' names; 13 px is the HUD as it was), its headings, big numbers,
  flags, tire rings and bars in proportion (`hud.font_scale`). One global size (`Settings.font_size`); a section
  follows it unless it has its own (`SectionPlace.font`). The box follows the text (`hud.text_box`): as tall as it
  needs and at least as wide; text sections have no resize corner any more, and a box the desktop resized goes
  back. Move-mode panel: a Size column ("global", or pixels), "Global text size" applied at once, and "All
  global". Match gives a group the largest text size and one width; Bigger/Smaller in the settings steps the text
  sizes; presets and Undo keep them (Undo also the global size). Layout 6: each section's size worked out once from
  its saved box (`hud.font_of_box`), the most common one global (`hud.common_font`), the file kept beside it.
  Tests: sizes in proportion, the box, the upgrade (also presets), the panel, a section drawn at its size whatever
  its box. Not yet tried in the running app.
- 2026-11-13: Qualifying ranked by best lap, reported by the user: in qualifying (run as hotlapping) the player list
  and lap times kept race order. TSU says so in `EventState.m_eventStats.raceStats.m_hotlappingOnCircuit` (1 in a
  hotlapping replay on the user's PC; TSU has no "qualifying" of its own). The reader reads it once an event
  (`LapState.hotlapping`), and `ranked`/`Standings.order` then go by best lap, drivers without a lap after them.
  Tests: the flag read (on, off, missing), the order by best lap. Checked on the live replay (read only): True. Not
  changed: the player list's gaps are still race gaps (by best lap would suit qualifying); not yet seen in a race
  that the flag is 0 there (missing reads as a race, as before).
- 2026-11-13: The overall place in the lap times, asked for by the user: in a multi-class race, where the number in
  front of a name is the place in the class, a column right after the name field shows the overall place (P5),
  headed "Ovr". None in a one-class race (the number is the overall place there). A new `overall` column in
  `Row`/`Line`, right-aligned a gap before the other columns (`hud.overall_right`), counted in the width; no switch
  in the settings window yet. Tests: the places with classes grouped, none in one class, the column's place and
  width; checked in an offscreen render. On top of `feature/lap-times-name-width`.
- 2026-11-13: The lap times' columns right after a 20-letter name field, asked for by the user: before, they sat
  at the window's right edge. A snug section (`Section.snug`, only the lap times) puts its columns after the field
  its sample makes room for (`hud.snug_width`), now a 20-letter name (`race.LAP_NAME_SHOWN`; longer names cut with
  an ellipsis), so the list keeps its width whoever joins. The window keeps its size; the text may be a little
  smaller in it for the longer sample, and the room to the right of the columns stays empty. Tests: the field,
  the same width whoever joins, the sample's length, the cut; checked in an offscreen render.
- 2026-11-13: One class when every car is the same, reported by the user: drivers tagged LMP and GT4, all in one
  car, were split into two classes in the lap times (and coloured as two on the radar). `race.car_classes` now gives
  no classes when every driver is in the same car (car names read); different cars split by the tags as before,
  and a car not read keeps the tags' classes. Tests: the user's case, two cars, a car not read; the "most tagged
  drivers in a car" tests got a second car.
- 2026-11-13: The radar's arrows only to cars behind, asked for by the user: a car ahead beyond the radar's reach
  no longer gets an arrow at the top edge; a car behind beyond it keeps its arrow at the bottom
  (`race.radar_edge_blips`). Tests: which cars get an arrow, and the painter test now checks the bottom arrow and
  no top one.
- 2026-11-13: Replays after a race, reported by the user: a recording watched after a race in the same TSU session
  showed only the local time. TSU writes nothing to its log for a replay, so the log still ended with "Event
  ended." and TurboHUD, taking it that no event ran, never searched. Now, while the log says no event runs,
  TurboHUD looks for a replay (replay players only): at once when a recording was opened (`gamelog.RecordingWatch`:
  a .tsz in `Recordings/` or its subfolders read after it was written, from the folder listing; 9 ms for 1924
  recordings), else 10 s after the log first says so, then at waits doubling up to 60 s. Wired for Windows, the Mac
  (the bottle's `drive_c/users/*/AppData/LocalLow`) and Linux. Tests: the watch on placeholder files, and the
  replay found after a race with and without an access time, the growing waits, replays only, a game without
  replays. 1027 of 1033 pass on Windows; the 6 that fail need macOS/Linux or the symlink privilege, as on `main`.
  Checked on the real folder (read only): it finds the recording opened at 01:29. Not yet seen in TSU itself.
- 2026-11-13: Ruff clean again, asked for by the user: the 8 lint errors fixed (`ClassVar` on the yellow-flag
  tests' surface dicts, two `noqa` comments that did nothing removed, the recorder test's gzip file opened in a
  `with`, the "still no race" log check in `tsu/client.py` made one condition) and the 5 unformatted files
  formatted; long lines with trailing comments got their comment on a line of its own instead. No behavior
  change. `ruff check` and `ruff format --check` pass. Tests on Windows (`.buildtools\venv`): 1017 of 1023 pass;
  the 6 that fail need macOS/Linux (`os.getuid`, `fcntl`, `AF_UNIX`) or the symlink privilege, and fail on `main`
  too.
- 2026-11-12: Build 2026.11.12.7 for the tester (`releases/TurboHUD-2026.11.12.7-macos-arm64.dmg`, 31.7 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` with what came since .6: the
  lighter race reads (other cars' slow state once a second), the player list in track order with the leader on
  top, the lap times' Last column, the steady lists, full tint and gliding delta number, SC and PC classes,
  replays, and `Quick Start.txt` in the image. Smoke test passed with TurboHUD closed; the image, its 200 files
  and the 174 Python modules packed in the app checked for the privacy terms, none. The test sheet names it, lists
  what is new and has checks 18 to 20 (the Last column, steady lists, a replay). Tests on `main`: 1028 of 1029
  pass; `test_the_panel_stays_compact_with_linux_sized_text` fails on the Mac, as before.
- 2026-11-12: Windows build 2026.11.12.7 to share, asked for by the user: `releases/TurboHUD-2026.11.12.7-windows-x64.zip`
  (42.2 MB), from `main` with what came since .6: the player list in track order with the leader on top and 3 cars
  each side, the lap times' last lap, Ctrl+Shift+F12 for move mode, the quick start (in the zip as
  `Quick Start.txt`), and the lighter race reads. The zip's reader is the one built from `main` (unchanged since
  .2, checked byte for byte). Smoke test passed with TurboHUD closed; the zip and the Python modules packed in
  `TurboHUD.exe` checked for the privacy terms, none. It replaces 2026.11.12.6, still in `releases/`, to be
  removed by hand.
- 2026-11-12: Lighter race reads, from a tester's log (macOS, build 2026.11.12.6, stutter mostly while racing):
  his HUD drew steadily, but each race read grew during the evening from 23 to about 82 reads of TSU's memory
  (3 to 13 ms), ten a second through CrossOver's Wine, which TSU needs too. Now other cars' slowly changing state
  (pit area, hit points, respawns, tire compound, the surfaces under their wheels) is read once a second
  (`FULL_READ_EVERY`, `LapReader.plan_read`); positions, speeds, laps and the player's own car every read, and a
  car keeps its last slow state in between. The page cache keeps a page plan per kind of read (`clear(kind)`),
  so the full read fetches its extra pages in one go and the quick reads do not fetch them. A PIT, wreck or
  respawn of another car shows up to a second later. Tests. Not yet measured in a race (TSU was not running);
  backlog item 0.
- 2026-11-12: `user_logs/` is ignored, asked for by the user: testers' logs put there to look at stay on the PC
  (they hold player names and paths), never on GitHub.
- 2026-11-12: The quick start, after the user's review: a short "What it shows" part, every section in a line or
  two under the move-mode panel's headings (Timing, Car, Race, Other); and the AMD part says it plainly: AMD Software
  occupies Ctrl+Shift+L, so remove that binding in AMD Software (Settings, Hotkeys), restart TurboHUD, then use
  Ctrl+Shift+L; until then Ctrl+Shift+F12 or the icon's Move mode.
- 2026-11-12: A quick start guide and a second move-mode key, asked for by the user (AMD Software takes
  Ctrl+Shift+L, and Windows then refuses it to TurboHUD: error 1409). `QUICK_START.md`, one page for players: install,
  first start, placing the HUD, settings, every keyboard shortcut, the AMD clash and what to do, and what is good to
  know; every download carries it as `Quick Start.txt` (Windows zip and Linux archive next to the app, Mac image next
  to the read-me), and the README points to it. On Windows **Ctrl+Shift+F12** now also switches move mode (not
  Ctrl+Alt+L, as first suggested: that is AltGr+L, which types a letter on Polish keyboards, so chatting in the game
  would switch move mode); where Ctrl+Shift+L is taken, the log, the icon's tooltip and the move-mode panel's hint
  name Ctrl+Shift+F12. Tests (registration with Ctrl+Shift+L taken, the note, the guide in each archive). Both keys
  were free on the Windows PC; not yet tried with AMD Software holding Ctrl+Shift+L.
- 2026-11-12: The lap times show each driver's last lap instead of the running one, asked for by the user: the
  column is headed Last, a finished driver shows its last lap too (before, Fin), and a driver with no lap done '-';
  CUT, JUMP and PIT still take its place. The column's option reads "Lap times: last lap" (its key stays
  `current`, so saved settings keep it). Tests.
- 2026-11-12: The player list's order, reported by the user from an online event (a tester saw the wrong car
  ahead of him): the cars around the player were sorted by gaps from checkpoint times, and a car that stopped (the
  user standing in the pits) or one far slower put others minutes away (+-300 s) and out of order. Now each car is
  placed on the track (`track_progress`: checkpoints passed and the share to the next, by its position, else by time
  at its pace), the whole laps between cars taken out, and the list ordered by that (`track_offset`); the gap is how
  long the car behind takes to where the other is at its own best lap's pace (`lap_splits`, kept until its next lap;
  else the race's best lap), so a stopped car keeps a sensible gap. Also asked for by the user: the race's leader on
  top with the race gap (empty where it is the player or shown below), then 3 cars ahead and 3 behind (4 and 3
  before; the player stays in the 5th row, `ME_ROW`). Tests. Not yet seen in a race.
- 2026-11-12: Windows build 2026.11.12.6 to share, asked for by the user: `releases/TurboHUD-2026.11.12.6-windows-x64.zip`
  (42.2 MB), from `main` with what came since .5: TurboHUD in TSU's replays, and the fixes from the user's first
  replay test (steady lap times and player list, the player list's full tint, SC and PC classes, the delta's number
  eased). The zip's reader is the one built from `main` (unchanged since .2, checked byte for byte). The zip and the
  Python modules packed in `TurboHUD.exe` checked for the privacy terms, none; the app starts and says its version.
  Built without the smoke test, as the user's TurboHUD from source was running: to be run with TurboHUD closed.
  It replaces 2026.11.12.5, still in `releases/`, to be removed by hand.
- 2026-11-12: Feedback from the user's first replay test, fixed: (1) the lap times and the player list no longer change
  width or shift their columns as the content changes (a CUT, JUMP or PIT timer, a longer gap or tag): their text
  size is worked out from their usual content and the rows together, each column as wide as the wider of the two
  (`widest_rows`, before the wider of the two whole lists), and the columns are placed with room for the usual
  content too (`draw_hud(reserve=...)`); the lap times' usual content now has CUT 00.0s and a 5-letter tag, the
  player list's PROAM P20. (2) The player list's tint covers the whole section (with its gaps in the middle column
  it stopped short of the right edge). (3) SC (Safety Car) and PC (Pace Car) are classes (custom category); such
  cars stay in the lists, as the user chose. (4) The delta bar's number glides like its fill (DELTA_TEXT_EASE, most
  of the way in about 0.3 s): it jumped at each read, more so in replays; the colour stays the trend, as the user
  wanted. Tests.
- 2026-11-12: TurboHUD in TSU's replays, asked for by the user. Found in a replay on the Windows PC: a replay has no
  active server; its race is under `TS.EventRecordingPlayer` (`m_eventRunner`, a `TS.EventRunner`, with `m_state`, the
  usual event state with every driver's laps, `m_eventController`, a `TS.EventRecordingController`, and
  `m_raceCameras`), its cars' positions in `m_recording.m_lastQuantizedVehicleStates` as an online client's, every
  car's fuel, tire wear, health, compound and wheels as in a race, and the driver its camera follows in
  `m_raceCameras.m_cameras[0].m_targetChooser.m_target` (it changed as the user switched drivers). The search for an
  online race now also looks for replay players, on Windows in the same pass (`winmemory.search` takes several
  values: as many reads as for one); elsewhere a second pass when no race is found. A replay found is read on without
  a search; the followed driver is "you", so every section works around them (per-lap fuel and tires start afresh
  when another driver is followed); with none, the spectator's view. The HUD stays while the replay is paused
  (`m_paused`); a replay standing unpaused for 10 s counts as closed, and is not taken again while it stands. The
  tooltip says "replay". Tests (a replay in the fake game). Not yet seen in a replay; backlog item 7.
- 2026-11-12: Windows build 2026.11.12.5 to share, asked for by the user: `releases/TurboHUD-2026.11.12.5-windows-x64.zip`
  (42.2 MB), from `main` with what came since .4: the stutter fixes (the lap times and player list at their old
  cost, running times from kept glyph images), the yellow flag fix for a car left standing, and the font fix for
  the tests. The zip's reader is the one built from `main` (unchanged since .2, checked byte for byte). The zip and
  the Python modules packed in `TurboHUD.exe` checked for the privacy terms, none; the app starts and says its
  version. Built without the smoke test, as the user's TurboHUD 2026.11.12.4 was running (the test would have
  spoken to it); run afterwards with TurboHUD closed: passed. It replaces 2026.11.12.4; the older builds are still in
  `releases/`, to be removed by hand.
- 2026-11-12: The tests crashed Python on Windows after the glyph images came in (fix/lap-list-frame-cost): Qt's
  offscreen platform there has no fonts, and asking its fallback font's glyphs their font's name crashed (segmentation
  fault, also with the layout alive). The real Windows platform drew the running times fine every time. Now texts
  are composed from glyph images only where Qt has fonts (`painter.have_fonts`), else filled whole as before; and on
  Windows the Qt tests give offscreen the system's fonts (`QT_QPA_FONTDIR`). With that, the three painter and
  settings window tests that always failed on Windows (fonts) pass: 6 fail there now, all Unix-only (sockets, the
  controller, a build name). A test for the fallback.
- 2026-11-12: Build 2026.11.12.6 for the tester (`releases/TurboHUD-2026.11.12.6-macos-arm64.dmg`, 32.5 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` with the stutter fixes of .5 and
  the yellow flag for a car left standing (no flag after a minute under 29 km/h). It replaces .5.
  Smoke test passed with TurboHUD closed; the image, its 199 files and the 174 Python modules packed in the app
  checked for the privacy terms, none, and the packed race module checked to hold the yellow flag fix. The test
  sheet names it, lists the yellow flag change and asks about it online. Tests: 999 of 1000 pass on `main`;
  `test_the_panel_stays_compact_with_linux_sized_text` fails on the Mac, as before.
- 2026-11-12: A car left standing gets no yellow flag after a minute, asked for by the user: in an online race
  a driver stopped on the track and left, and the flag stayed out for the rest of the race. A car slower than
  29 km/h (`YELLOW_SLOW`, either way) for `YELLOW_IDLE_AFTER` (60 s) is idle: no incident, so no flag, no ring on
  the map and no CAR STOPPED AHEAD. Only going faster than 29 km/h again starts the count anew (rolling or being
  pushed does not); the pits and the grid do not count. The log says when a car becomes idle and races again.
  Tests.
- 2026-11-12: Build 2026.11.12.5 for the tester (`releases/TurboHUD-2026.11.12.5-macos-arm64.dmg`, 32.5 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` with the fixes for his stutter
  with .4 (less measuring in the lap times and the player list, the Mac's one window drawing only what changed,
  running times and gaps from kept glyph images). Smoke test passed with TurboHUD closed; the image, its 199 files
  and the 174 Python modules packed in the app (32 of TurboHUD's) checked for the privacy terms, none. The test
  sheet names it, says what is new, asks when TSU stutters (driving, or between races) and copies the log's
  `HUD frames` lines. Tests: 994 of 995 pass; `test_the_panel_stays_compact_with_linux_sized_text` fails on the
  Mac, as on `main` before. The .4 image is still in `releases/`.
- 2026-11-12: Running times and gaps are drawn from kept glyph images, asked for by the user after the tester's log
  showed drawing at 20 to 24% of the time: each new one was filled anew, about 0.9 ms at 2x (0.6 ms the outline),
  17 a frame in the lap times and the player list. Now Qt still shapes the text (spacing, even digits, the colon
  raised between digits) and each glyph's outline and letter is filled once, placed to 1/64 of a device pixel
  (`composed_image`, for texts of `COMPOSED_CHARACTERS`; names and labels as before): 0.06 ms a new text, and in a
  benchmark at 2x with the race clock running the player list took 0.7 ms a frame (5.7 before) and the lap times
  1.2 ms (6.1). Not the same pixels: in 18 texts at five sizes, 1x and 2x, 0.32% of them differ by more than 8 of
  255, at most 50 (the smallest size at 1x); looked the same at real size and zoomed, shown to the user. Glyph
  images are kept up to 16 MiB. Applies on every system. Tests.
- 2026-11-12: On the Mac, the one window over the screen draws again only the sections that changed, asked for by
  the user after the tester's log (his build 2026.11.12.4, four online races): it drew the rectangle round all of
  them (`event.rect()`), which with his lap times on the left and player list on the right was most of the screen,
  every section in it drawn again each frame; now `event.region()`. 0.3 ms a frame less in a benchmark of his
  layout at 2x. His log: reads of 4 ms, frames 53 ms apart, content 2 to 4% and drawing 20 to 24% of the time,
  about the same with the lap times hidden. Most of that drawing is new texts: each running time or gap that
  changes is filled anew, about 0.9 ms at 2x (0.6 ms of it the outline), 7 a frame in the player list and 10 in
  the lap times, about 12 ms a frame. Next: numbers from kept characters (backlog item 0). Tests.
- 2026-11-12: The lap times and the player list cost less to draw, asked for by the user after the tester's stutter
  with build 2026.11.12.4 on macOS; they look the same. A benchmark (20 cars with classes and tires, both sections
  built and painted) took 1.5 to 1.8 ms a frame on `main`, twice the 0.8 to 0.9 ms of the day before, and now 0.8
  to 1.2 ms: text widths are kept (`text_advance`, with `cap_height`, `text_ink` and `text_width`, were asked of Qt
  each time), the middle column is measured once a frame (`before_right` takes `tyre_right`'s answer), and a car a
  lap or more away keeps its passes cut, not rebuilt (`_without_laps`). The rows and the pictures of both sections,
  at 1x and 2x, dry and wet, in 36 races, are the same as before, pixel for pixel. Not yet known whether this was the
  tester's stutter (backlog item 0). Tests.
- 2026-11-12: Build 2026.11.12.4 for the tester (`releases/TurboHUD-2026.11.12.4-macos-arm64.dmg`, 32.5 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` with today's features from
  GitHub (the player list around the player, tire compounds and the wet W, car classes in colour and the class
  sheet, the lap times' columns as options, the bigger radar arrows). Numbered .4 after today's three Windows builds.
  Smoke test passed with TurboHUD closed; every file in the image and the 174 Python modules packed in the app
  checked for the privacy terms, none. The test sheet names it and its Part 4 has points 14 to 17 for the new
  features. Tests: 986 of 987 pass; `test_the_panel_stays_compact_with_linux_sized_text` fails on the Mac (817 px,
  under 800 wanted), as on `main` before today's pull, so not from this build. The 2026.11.11.8 and .9 images are
  still in `releases/`.
- 2026-11-12: Windows build 2026.11.12.4 to share, asked for by the user: `releases/TurboHUD-2026.11.12.4-windows-x64.zip`
  (42.2 MB), from `main` with everything since .3: the class colours and the class sheet, the bigger radar arrows,
  the tire column and the lap times' column options, the shorter class codes, the player list around the player on
  the track, and the wet tires. The zip's reader is the one built from `main` (unchanged since .2, checked byte for
  byte). Smoke test passed with TurboHUD closed; the zip and the Python modules packed in `TurboHUD.exe` checked for
  the privacy terms, none. It replaces 2026.11.12.3; the older builds are still in `releases/`, to be removed by hand.
- 2026-11-12: A wet race is marked in the track's name, as the user said: (WET), (RW), (QW) or (W), in round
  brackets and in any case (`WET_MARKERS`); a bare WET no longer counts (a track called Wet Hills stays dry). A wet
  race has one compound, so every car on a blue W stays right. Tests.
- 2026-11-12: Wet tires, asked for by the user: on a track whose name has the word WET (any case, as a word:
  `Spa WET`, `Monza_wet`, `Wet-Ring`, not `Wetlands`) every car's tire ring is a blue W, whatever its compound, in
  the lap times and the player list. The track's name is read once an event from `EventState.m_level`
  (`TS.Level`) `.m_properties` (`TS.LevelProperties`) `.name`, found in the game's metadata (`LapState.track`).
  Tests. Seen offscreen; the name's path not yet read in the game.
- 2026-11-12: The player list shows the cars around the player on the track, asked for by the user: 4 in front and 3
  behind, the player always in the middle row (blank rows above where fewer are in front), whatever lap each is on,
  with the gap on the track (`track_gap`: the whole laps between two cars taken out, then the live gap as before),
  so a leader sees the backmarkers ahead. Before any gap (on the grid) the race order fills in; finished cars drop
  out. Each row: the race position (lined up with a figure space, also in the lap times), flag, name (orange a lap
  or more up in the race, blue a lap or more down), PIT, the class and place in it in the class colour (`GT3 P2`;
  else the clan tag), the tire ring and the gap. A spectator keeps the race order with gaps to the leader. The lap
  times' classes now come in the class list's order from the start (LMP above GT3 above GT4, Other last), not by
  whose leader is ahead. The tire ring is a font size wide (it reached below the box at 1.25). Tests. Seen offscreen;
  not yet in a race.
- 2026-11-12: Class codes shortened, asked for by the user: LMDH is now LDH, LMP1 to LMP3 are LM1 to LM3, GTLM is
  GLM, and HYPER is gone (HYP stays the Hypercar). A driver tagged with an old long form is no longer of a class.
  The class sheet lists the new codes on its own. 125 codes. Tests.
- 2026-11-12: Tire compounds in the lap times, asked for by the user, and the lap times' columns as options. From
  TSU's metadata (read offline on the Windows PC): an event has 1 to 3 compounds (`TireWearSettings`
  `MinTireCompoundCount` 1, `MaxTireCompoundCount` 3, `BitsForTireCompound` 2), the count is
  `EventSettings.tireWear.tireCompoundCount` (reached from a car's `CarStateUpdater.m_eventSettings`, read once an
  event), and each car's compound is taken as the lowest 2 bits of `VehicleState.tireCompoundAndChangeTicks`,
  the tire change's ticks above them (2400 at the end of the 12 s change seen is 600 ticks x 4). The tire change bar
  reads it so too: the same for compound 0, and no longer 0 for others. Each driver's compound is a letter in a
  ring of its colour, as in F1 (`compound_mark`): one compound a darker yellow M; two S red and H white; three S,
  M yellow, H; 4 and 5 as the user chose them, should TSU allow more. The ring is a column between the lap number
  and the best lap. The settings window turns the flag, lap number, tire, best lap and current lap columns on and
  off (`lap_columns`, all on by default); without the best lap the current one takes its place. Tests. Seen
  offscreen; not yet in the game: whether index 0 is the softest (`SOFTEST_FIRST`), the bits, and whether other
  cars' compounds come through online.
- 2026-11-12: The proximity radar's arrows, for a car past its edge, are bigger and clearer, asked for by the
  user: 2 car widths each side and as long (from 1.2), at least 12 px (from 7) and at most a quarter of the radar;
  fading only to 75 % (from 40 %) the further off the car is; a 2 px dark outline (from 1 px); and a car not yet
  counting has a light grey arrow (`#d3d9e2`, from the darker grey of its car). The shape is worked out in
  `race.radar_arrow`, so it is tested. Seen offscreen side by side with the old; not yet in a race.
- 2026-11-12: Car classes in colour, asked for by the user: a registry of the classes a clan tag can name
  (`turbohud/core/class_registry.py`): the 115 codes the user listed in 8 categories, each with its colour (Prototype
  purple, GT blue, Formula red ...), and the 11 codes from before that list lacks, in the closest category; matched
  without brackets and in any case (`[GrT]`, `grt`). In a multi-class race the lap times keep their grouping, and
  each class's line and the tag column (empty there before) show the class in its colour: the driver's own tag, or
  paler the class their car gives them; a driver of no class keeps their clan tag, plain. Two classes of one
  category (GT3 and GT4): the one first in the registry keeps the colour, the other takes the next category's free
  colour (`class_colors`, the user's choice). The radar keeps its own class colours. A settings file saved with the
  old 28-code list reads the registry; the list is saved only when it is the user's own. Also, asked for by the
  user: a class sheet (`turbohud/overlay/class_sheet.py`), opened by Car classes... in the settings window, lists
  every code and name in its category's colour. Tests (the user's cases A to I). Seen offscreen with Windows'
  fonts; not yet in a race.
- 2026-11-12: AGENTS.md names the GitHub remote by its address, asked for by the user: the Windows PC's clone came
  from GitHub, so its GitHub remote is `origin`, where AGENTS.md said `github` and that `origin` is the old bundle
  (true only on the Mac). Agents now check `git remote -v` and push only to the GitHub address.
- 2026-11-12: `releases/` is ignored as a whole, asked for by the user: the built archives and their checksums
  were ignored by name, but an unpacked build there showed up as untracked. Nothing in it was tracked.
- 2026-11-12: Windows build 2026.11.12.3 to share, asked for by the user: `releases/TurboHUD-2026.11.12.3-windows-x64.zip`
  (42.1 MB), as 2026.11.12.2 with this morning's fixes from GitHub, chiefly the flags found where Steam is installed
  outside Program Files. The zip's reader is the one built from `main` (unchanged since .2, checked byte for byte).
  Smoke test passed with TurboHUD closed; the zip and the Python modules packed in `TurboHUD.exe` checked for the
  privacy terms, none. It replaces 2026.11.12.2; both older builds are still in `releases/`, to be removed by hand.
- 2026-11-12: Windows finds TSU's flags where Steam is installed outside Program Files. A tester
  on Windows 10 saw the country codes (DE) instead of flags: TurboHUD looked for Steam only under
  Program Files. It now reads Steam's folder from the registry first (`SteamPath`, then the
  installer's `InstallPath`), then Program Files, each listed once. Where TSU is still not found,
  the log's `flags:` line names the Steam libraries searched. Tests; not yet run on Windows.
- 2026-11-12: Fixed: running the tests while TurboHUD runs switched it to move mode
  (it happened mid-race on 2026-11-03). One test, run only without Qt, calls the app's
  start, which first asks a running TurboHUD over the real command socket and then
  sends it "move". The test now answers that question itself (none running). The fix
  was made on Linux on 2026-11-04 and lost in the move to GitHub; brought back.
- 2026-11-12: The move-mode panel is the same size on Linux as on the Mac: its text is held at
  13 px (`PANEL_FONT_PX`) where the system's is larger. Linux desktops use about 15 px (Adwaita
  Sans 11 pt) and give buttons and lists that font on their own, so the panel was 866 px tall
  and failed its under-800 test; now 771 px. Set in the panel's style sheet, which reaches those
  widgets; Windows' smaller text is unchanged. A test copies Linux's fonts on every system.
- 2026-11-12: Windows build 2026.11.12.2 to share, asked for by the user: `releases/TurboHUD-2026.11.12.2-windows-x64.zip`
  (42.1 MB), as 2026.11.12 with the race search reading with 4 threads (the zip's reader is the one built from
  `main` by `tools/get_rust.sh`, checked byte for byte). Smoke test passed with TurboHUD closed (started as
  2026.11.12.2, quit cleanly); the zip checked for the privacy terms, none. It replaces 2026.11.12, still in
  `releases/`, to be removed by hand.
- 2026-11-12: A faster race search on Windows, asked for by the user (could Rust do better?): measured on the user's
  PC, a whole search of TSU's 4.3 GB took 18.8 s through the Rust reader, and as long in Python, as the time is
  Windows copying another program's memory (`ReadProcessMemory`), not the scan (comparing words as numbers changed
  nothing). That copying runs in parallel: 1 thread 19.9 s, 2 10.4 s, 4 5.7 s, 8 3.4 s. So outside Wine the reader
  reads 16 pieces in a step with 4 threads (`SEARCH_BATCH`, `SEARCH_THREADS` in `reader/src/memory.rs`;
  `Process::read_many`, threaded in `WindowsProcess`), in the same order, stopping at the first good hit as before.
  Seen against the user's TSU: 5.75 s a whole search, from 18.86 s, the same 42 hits. In Wine (the Mac) nothing
  changes: one piece at a time, paced. `tools/get_rust.sh` now also sets up Rust and llvm-mingw on Windows (Git
  Bash; llvm-mingw's Windows zip pinned by GitHub's SHA256), the same Rust 1.99.1 and target as on the Mac. Rust
  tests (40, one reading the test's own memory with 4 threads). Not yet seen: whether TSU stutters during the 6 s.
- 2026-11-12: The first Windows build to share, asked for by the user: `releases/TurboHUD-2026.11.12-windows-x64.zip`
  (42.1 MB, with the Rust reader and texture2ddecoder; built on the Windows PC with PyInstaller 6.22.2 in
  `.buildtools/win-build-venv`), from `main` with the Windows race search fix, the race recorder and the surface
  rule. Smoke test passed with TurboHUD closed (the app started as 2026.11.12 and quit cleanly); every file in the
  zip, the packed Python modules too, checked for the privacy terms: none. Not signed: Windows SmartScreen asks once
  (More info, Run anyway).
- 2026-11-11: Off the track by the surface's layer, reported by the user: the wide plastic kerbs of a circuit raised
  yellow flags. Their grip is 0.9 (stored as 0.8999), just under the 0.9 limit, and TurboHUD took all four wheels
  under it as off the track. Read with the user driving over every surface (TSU's Unity layers from its
  globalgamemanagers: 13 Asphalt, 15 Dirt, 16 Pit, 17 Curb, 18 Terrain, 22 Concrete, 24 Plastic ...): the grass was
  Terrain (0.5), the plastic kerbs and concrete run-off are driven as track. Each surface's layer is now read with its
  grip (`PlayerState.wheel_layers`), and only Terrain counts as off (`OFF_TRACK_LAYERS`, asked for by the user:
  concrete may be a track's own surface;
  `trackmap.off_the_track`), for the yellow flags, the hazard warning (a car stopped on plastic stands on the road)
  and the track map's clean laps; Dirt counts as track (rallycross). Where a layer is not read, the grip rule as
  before. Also a new incident, asked for by the user: wrecked, a car that lost all its hit points (damage on;
  `PlayerState.wrecked`), at once and first. Slow, spun, stopped (on or off the track), wrong way and respawned
  stay as they were. Tests. Not yet seen in a race.
- 2026-11-11: The race recorder on Windows, and each event's mode, asked for by the user to gather data from the
  special events (Sumo, King of the Hill, Capture the flag ...): `experiments/tsu_race_recorder.py` reads TSU straight
  on Windows (`%APPDATA%\TurboHUD\recordings`), writes each event's type, and twice a second the changed fields of
  the event's state, controller, logic and settings and of the mode objects they lead to, also while the race cannot
  be read. Tried on the user's PC in an online Battle event (`TS.BattleEventMode`, level 6): capture time, capturing
  player and team, players alive and rounds are there (`experiments/README.md`). The file is saved every 5 s, as a
  recorder stopped from outside left an empty file (a race event, 22:34 to 22:35). Tests. Built on
  `fix/windows-race-search`, which it needs on Windows.
- 2026-11-11: The online race search never ended on Windows, found on the user's first Windows run (TSU's own build
  on Windows, the Rust reader beside it): with a race running, the search stopped at a stale pointer to the
  controller's class, and its event state led to memory whose "parents" went round in a circle, so reading its fields
  never ended. TurboHUD hung in that search (4 minutes and on) and showed only the clock. A class's fields and parents
  are now bounded (`FIELDS_MOST`, `PARENTS_MOST` in `turbohud/core/il2cpp.py`): memory past them is not a class, and
  the search goes on to the next hit. Checked against the user's race: the search then found the race (9 players,
  the user driving) after about 24 s. Without a race, the 6 hits were such stale pointers too ("no race"). Tests (they
  hang without the fix). Also seen: Ctrl+Shift+L was taken by AMD Adrenalin (error 1409) until the user unbound it
  there; TSU's Windows log names sessions, not events, so TurboHUD searches without it. 9 tests fail on Windows on
  `main` already (Unix sockets, symlinks, fonts), none touched here.
- 2026-11-11: Build 2026.11.11.9 for the tester (`releases/`, macOS 27, `--any-macos`, smoke test passed with
  TurboHUD closed; 32.4 MB), asked for by the user: the same app as 2026.11.11.8 (only docs changed since), under a
  new number. The test sheet names it. The 2026.11.11.8 image is still in `releases/`.
- 2026-11-11: A private GitHub repository for the Mac and the Windows PC, asked for by the user (remote `github`,
  `https://github.com/CyberPunkk42/TurboHUD.git`). Before the first push every file, path and commit of the history was
  checked for personal data: the files had only placeholders, but 299 commits had the user's real name as author
  (Git took it from the Mac account, as no Git name was set) and 115 a personal email. The history was rewritten so
  every author and committer is CyberPunkk42 with the GitHub noreply email (files, messages and dates the same,
  checked commit by commit; a backup of the old history outside the project). This clone's `user.name` is now set,
  the hook's local terms list the real name, the email and the Mac's computer names, and AGENTS.md says what may be
  pushed where.
- 2026-11-11: Build 2026.11.11.8 for the tester (`releases/`, macOS 27, `--any-macos`, smoke test passed with
  TurboHUD closed; 32.4 MB), as 2026.11.11.7 with the own yellow flag and ring, the smaller own dot, the yellow sector
  following a car backwards, the radar's zoom cap with edge arrows, classes on the radar and clan tags in the lap
  times. The test sheet names it, says what's new and checks them (Part 4 points 10 to 13, Part 6). The 2026.11.11.4
  to .7 images are still in `releases/`, to be removed by hand.
- 2026-11-11: Clan tags in the lap times, asked for by the user: outside a multi-class race (where the tags name the
  classes), each driver's clan tag shows in a column of its own after the name, lined up on the left, cut to 5
  characters (`MAX_TAG_SHOWN`); a driver without one shows nothing there. A new column in the layout (`Row.tag`,
  `tag_left`), and an option, Clan tags in the lap times, in the menu and Settings (on by default, `clan_tags`). The
  box keeps its size: with tags the text gets a little smaller where it would not fit. Tests; drawn off screen;
  TurboHUD started from source for 6 s, no error. Not yet seen in a race.
- 2026-11-11: Classes on the proximity radar, asked for by the user: in a multi-class race (classes from the clan
  tags, as in the lap times; off with them), a car of another class than the player's is filled in its class's colour
  (`RADAR_CLASS_COLORS`: blue, green, purple, pink, given out by the class's name so each keeps it all race; none the
  radar already uses), with the red (beside) or yellow (closing in) as a thick outline. The player's own class and
  Other look as before. Merged with the radar's zoom cap: a car of another class past the edge is an arrow in its
  class's colour. Tests; drawn off screen; TurboHUD started from source for 6 s, no error. Not yet seen in a race.
- 2026-11-11: The proximity radar no longer zooms out to fit a far car, reported by the user (players found the
  cars too small): it zoomed out with speed and the warning time (at 3 s, about 190 units each way, cars a few pixels).
  It now shows at most `RADAR_VIEW_MAX` (24 units, six car lengths; 38 before at racing speed with the default 0.5 s),
  so on a 200 px radar a car is about 8 by 23 px, a third larger. A car that counts beyond that is an arrow at the top
  or bottom edge in its usual colour, fainter the further off it is (`radar_reach` for what counts). Tests; drawn off
  screen. Not yet seen in a race.
- 2026-11-11: A yellow flag's sector follows the car on the road, reported by the user: a car driving backwards kept
  the yellow sector it turned round in, on the map and in the box, as the sector came from the last checkpoint it
  crossed, and a car going backwards crosses none. Once the track is learnt, the sector now comes from where the car
  is on the learnt road (`TrackMap.gate_at`, from the point the wrong-way check already follows each car to, read by
  read, so a track that crosses itself keeps it on its own stretch); before that, as before. Tests; TurboHUD started
  from source for 6 s, no error. Not yet seen in a race.
- 2026-11-11: Your own dot on the track map, asked for by the user: ringed in yellow when you caused a yellow
  flag (an outline, so a car under you still shows; the entry before this one said the map ringed it, which it did
  not until now), and a little smaller than the other cars (0.9 of them, from 1.15), so over one, your white ring
  shows inside that car's dot. It was already drawn last, on top. Tests; drawn off screen. Not yet seen in a race.
- 2026-11-11: The yellow flag also shows for the driver who caused it, asked for by the user: the local car's
  incidents (off track, slow, stopped, spun, wrong way, respawned) count like everyone else's, so its own HUD shows
  the box with its name, the map rings it and turns its sector yellow. Not in the pits, as for every car. The
  hazard warning (CAR STOPPED AHEAD, WRONG WAY AHEAD) leaves the local car out. Tests. Not yet seen in a race.
- 2026-11-11: The blue and yellow flags in one spot are combined, not stacked, reported by the user: stacked,
  they covered twice as much of the track. While both are out and their boxes overlap, the yellow box, where
  and as large as it is, gets a blue frame (the blue flag's colour and fade; wide at the sides, in the margin, thin at the
  top and bottom so it never covers the text; `_paint_blue_frame`) and the blue bar is not drawn (`flagstack.combined`). Nothing is moved any more: the
  stacking (`FlagStack`) is gone. Placed apart, each shows in its own spot. Tests; drawn off screen.
- 2026-11-11: Build 2026.11.11.7 for the tester (`releases/`, macOS 27, `--any-macos`, 32.4 MB), as 2026.11.11.6
  with JUMP START shown while TSU flags it, then 1.5 s. Built without `--smoke`, as the user's TurboHUD was running
  (the smoke test would only have switched that one to move mode): to start once with TurboHUD closed. The test
  sheet names it. The 2026.11.11.4 to .6 images are still in `releases/`, to be removed by hand.
- 2026-11-11: JUMP START shows while TSU's false-start flag is on, then 1.5 s (`JUMP_START_SHOWN`, from 5 s), asked
  for by the user: the flag is on while the throttle is held on the red lights, and as they go out (TSU holds the
  car). The test sheet (build 2026.11.11.6 has the 5 s) and README say so. Test.
- 2026-11-11: Build 2026.11.11.6 for the tester (`releases/`, macOS 27, `--any-macos`, smoke test passed with
  TurboHUD closed: the Rust reader read the user's race, no error; 32.4 MB), as 2026.11.11.5 with JUMP START. The
  test sheet names it, the box is Penalties in move mode, and Part 4 asks for a false start. The 2026.11.11.4
  and .5 images are still in `releases/`, to be removed by hand.
- 2026-11-11: JUMP START, asked for by the user: TSU's false-start penalty (`VehicleState.startPenaltyOn`, seen
  for half a second on the user's car at a start in a recording) shows in the orange penalty box, renamed
  Penalties, for 5 s from when it was last seen (`JUMP_START_SHOWN`), and as an orange JUMP in the lap times
  for any driver TSU flags. A shortcut countdown goes first, though none comes at a start. Tests; the per-frame
  code run against the user's live race (the flag read for 20 cars, no error). Not yet seen with a false start.
- 2026-11-11: Build 2026.11.11.5 for the tester (`releases/`, macOS 27, `--any-macos`, smoke test passed: the Rust
  reader read the user's race, no error; the app holds the reader and texture2ddecoder, no Windows Python;
  32.4 MB). Everything since 2026.11.11.4. `TurboHUD-test-instructions.md` for it: what's new, Part 4 looks at
  TSU's flags, the yellow sector on the map and the steady box, CAR STOPPED AHEAD and the Shortcut penalty box,
  Part 6 at classes (if the host asks), Part 3 may be skipped if done with 2026.11.11.4; the help for the old
  Python reader is gone (the app has none). The 2026.11.11.4 image is still in `releases/`, to be removed by hand.
- 2026-11-11: TurboHUD failed at every frame with the shortcut penalty merged, reported by the user (an
  AttributeError, hundreds of times in the terminal): the app called its ShortcutPenalties `shortcuts`, a name
  the same function gives later to whether the hotkeys are registered (True), which replaced it. Renamed
  `shortcut_penalties`. Checked by starting TurboHUD from the source with a race running: no error, and it
  quit at `--seconds` as it should (it could not before, as every frame failed). The tests had not caught it:
  none goes through the app's own call of race_sections.
- 2026-11-11: Shortcut penalties, asked for by the user: TSU slows a car that takes a shortcut its track
  defines ("Shortcut detected!"). Found in a race recorded with cuts (only reading): a car is slowed while
  `CarStateUpdater.m_shortuctMaxSpeedWithoutLimitedGas` (TSU's spelling) is a speed cap (about 28) instead
  of no limit, for every car (the AI's too); the length is `EventState.shortcutSlowdownUpdater.m_slowdownTicks`
  (150 there) at 50 ticks a second (measured). A new section, Shortcut penalty (orange box, dark text:
  SHORTCUT 2.4 s, counting down from when it began; `ShortcutPenalties`, `shortcut_rows`), and CUT 2.4s in
  orange in the lap times in place of the lap. The move-mode panel's spacing is a little tighter to keep it
  under 800 px with the new row (788 off screen). Also seen: `VehicleState.startPenaltyOn` for a false start.
  Tests; read from the user's race (3.0 s, a slowed AI car seen). Not yet seen in the HUD; online as a client
  not yet checked.
- 2026-11-11: Hazard ahead, asked for by the user in place of an automatic full course yellow (which a car
  left by a player who quit, lost the connection or a gamepad would set off for everyone): the yellow box's
  heading becomes CAR STOPPED AHEAD or WRONG WAY AHEAD, with that car first, while a stopped car on the
  tarmac (a wheel on tarmac or kerb grip; parked on the grass it is ignored) or one going the wrong way is
  up to 5 s ahead on the road at the player's speed (`YellowFlags.hazard`, `HAZARD_*`; the distance along the
  learnt road, `TrackMap.road_ahead`). It stays at least 2 s, so it never blinks. Only the player's own HUD;
  off with Yellow flags. No new reads of the game. Tests; not yet seen in a race.
- 2026-11-11: The blue and yellow flags stack when both are out in the same spot, asked for by the user:
  `turbohud/core/flagstack.py` keeps the flag that came first at its own place and puts the second right
  next to it (blue below the yellow box, yellow above the blue flag; the other side at a screen edge). A
  flag on the screen never moves; one moved away goes back once it has gone, unseen. Only while locked;
  move mode and saving use each flag's own place. The yellow flag system itself was confirmed in a race by
  the user the same day (heading centred, steady box, the sector yellow on the map). Tests for the rules;
  not yet seen in a race with both flags out.
- 2026-11-11: The screenshot shortcut removed, asked for by the user: it saved nothing on the user's Mac
  (macOS's tool, started from TurboHUD, gave no file). Ctrl+Shift+S, the menu's two items, `--screenshot`,
  `screenshot_folder` and `turbohud/screenshot.py` are gone; Ctrl+Shift+S is TSU's again. A settings file
  that still names `screenshot_folder` loads as before (the key is ignored, and gone at the next save). For screenshots: macOS's
  Cmd+Shift+3 or 4.
- 2026-11-11: The yellow flag's heading (YELLOW - Sector N) in the middle of its box, asked for by the user;
  the drivers' lines stay on the left. A row can be centred on its own (`Row.centred`), whatever the rest of
  the section does. Test; drawn off screen.
- 2026-11-11: A sector under a yellow flag turns yellow on the track map, asked for by the user: each
  sector with an incident (any kind) has its stretch of the learnt road drawn yellow over the usual road, all
  round the track (`yellow_sector_spans` in race.py, `TrackMap.yellow_stretches`). The sectors are the
  track's sector lines as for the sector bars; where the road crosses each checkpoint line is worked out once
  per track (`gate_marks`: nearest to the line, not its middle, which can lie far off the road). Only once a
  whole lap is learnt; off with Yellow flags. Tests; drawn off screen. Not yet seen in a race.
- 2026-11-11: The yellow flag's box keeps its size, reported by the user: it was drawn only as large as its
  text, so it grew and shrank with each incident listed. A section with a background of its own now fills
  its whole window with it (`_paint_backdrop`), the size given in move mode; the text keeps its size in it,
  as it is worked out from the section's sample rows. Test (one incident and three: the same box and text size).
- 2026-11-11: Screenshots that were not saved, reported by the user: Ctrl+Shift+S started macOS's
  `screencapture` twice, but no file came, and the tool's errors were thrown away. Most likely the Screen
  Recording permission: now TurboHUD asks macOS first (`CGPreflightScreenCaptureAccess`; when not allowed,
  `CGRequestScreenCaptureAccess` and a tray message saying where to allow it), and waits for the tool aside,
  logging `screenshot saved: <path>` or `screenshot not saved (<the tool's words>)`. Started from the source,
  the permission belongs to the terminal app. Tests.
- 2026-11-11: A screenshot shortcut, Ctrl+Shift+S, asked for by the user: Steam's F12 did nothing, as Steam's
  overlay never shows in TSU's bottle with D3DMetal (its log: no frame from Steam's UI; screenshots last
  worked on 20 October). Ctrl+Shift+S is free: TSU's bindings know only Ctrl as a modifier (its editor saves
  with Ctrl+S; S is player 2's brake and Backwards in menus, without modifiers), and macOS and Windows use
  it for nothing. `turbohud/screenshot.py` saves the screen most shown sections are on to Pictures/TurboHUD
  (`screenshot_folder` in the settings), named by the time: macOS's `screencapture -D`, with its camera sound
  (Screen Recording asked for once); Linux `grim`, else Qt; Windows Qt. Also in the icon's menu (Take a
  screenshot, Open the screenshots folder) and `run_turbohud.sh --screenshot`. Tests. Not yet tried by hand.
- 2026-11-11: The Mac app without the Windows Python, asked for by the user: the Rust reader ran in online races
  on the tester's Mac (builds from 2026.11.11 use it only: had it failed, no HUD would have shown). The app ships
  only `turbohud-reader.exe`; with it missing the start says so, with no Python in its place. The Python reader
  stays for a start from the source with `TURBOHUD_PY_READER=1` and a Windows Python set up by hand, and as
  Windows' fallback. `run_turbohud.sh` builds the reader on the Mac where it is missing. Also: a build stops
  when a package of requirements.txt is not installed (`missing_requirements`): the build environment lacked
  texture2ddecoder, so the app would have had no game flags; without it they stay emoji. The disk image: 32.5 MB
  from 44.7 MB. Tests; built (not started) and its contents checked.
- 2026-11-11: Live race data on Windows, asked for by the user, with the Rust reader: on Windows the reader
  (`reader/`, already a Windows program that finds TSU.exe and knows when it runs under Wine) is started
  straight beside TSU by `LocalReader` (`turbohud/tsu/bottle.py`), no CrossOver or bottle, with no console
  window; while TSU does not run it is tried again every 2 s. Windows cannot wait on a pipe with select, so
  there a thread takes the reader's answers (`Pipe(threaded=...)`); starting a reader moved to
  `spawn_reader`. Where the reader is missing, TurboHUD reads TSU itself in Python (`winmemory.connect`). The
  Windows build ships the reader where it is built. Tests; the threaded way checked against the user's race
  on the Mac through the bottle (20 players, 9 ms a read). Not yet run on Windows.
- 2026-11-11: Clan tags and car names are read again every 5 s (`LABEL_REFRESH`), reported by the user: with
  the AI's clan tag forced and their own changed in a race against AI, the lap times did not split, as
  TurboHUD had read every tag once, before the change, and kept it for good (a fresh reader saw LMP and
  GT3). A car's object may also come back as another car in a later race. Kept 5 s, a race read still
  seldom asks the game for them. Test.
- 2026-11-11: In a multi-class race, a driver without a class tag takes the class of their car, asked for by
  the user: each car's name is read once per car (`TS.Vehicle.m_vehicleModel.m_properties.name`, found in a
  race against AI the same day: 'Ligier JS320 P3 v2'; every car has a model object of its own, so the name
  is what tells cars apart). `car_classes` gives an untagged driver (or one with a tag that is no class) the
  class most tagged drivers in the same car have in this race, the first seen on a tie; the tag always goes
  first; a car no tagged driver drives stays Other; no tags, no classes. No list of TSU's cars needed. Tests;
  read through the real reader in the user's race (20 cars, the names and the tag; 13 ms a race read).
- 2026-11-11: Multi-class lap times, asked for by the user (as in real multi-class racing): each driver's
  clan tag is read (`TS.PlayerProfile.teamTag`, found in a race the same day: 'FTR' for [FTR]; read once per
  profile, so a race read asks no more of the game). With two or more classes among the tags in
  `class_tags` (settings; a default list of LMP, GT3, GT4 ...), the lap times come by class (`car_classes`,
  `by_class`): the class whose leader is furthest ahead first, untagged drivers last as Other, numbered and
  with the fastest lap purple within each class, and each class below a thin line labelled with its name,
  drawn in the gap above its first row (`Row.rule`, `draw_rule`), so the box keeps its size and all 20
  drivers. **Classes in the lap times** in the menu and Settings (on by default). The Settings window takes
  no typing (an overlay without focus), so other tags go in the settings file. Tests; drawn off screen. Not
  yet seen in a race with class tags.
- 2026-11-11: TSU's own flags in the player list and lap times, asked for by the user (the emoji flags
  depend on the system, and Windows shows none): `turbohud/tsu/gameflags.py` finds TSU's `_Data` folder
  (Steam's libraries; on the Mac inside the CrossOver bottles), reads the 221 flag textures by TS.Flag's
  names from `resources.assets` and `sharedassets0.assets` (only reading; a reader of its own for Unity
  2021.3's files without type trees, another version is left alone) and unpacks the crunched DXT with
  `texture2ddecoder` (MIT, new in `requirements.txt`, 0.2 MB; UnityPy would have added about 27 MB). They are
  kept 48 px high as PNGs in TurboHUD's folder (`flags/`, 0.9 MB) with the game files' sizes and times, and
  read again only after they change; at start in a background thread, 0.6 s on the user's Mac. Drawn in a
  box 0.7 x 1.2 font sizes, centred and level with the text, with a thin edge; emoji or code where none.
  The game's flags are never part of TurboHUD. Also found in a race (only reading): the clan tag is
  `TS.PlayerProfile.teamTag` ('FTR', without brackets). Tests with a fake game file; read from the real
  game on the Mac and drawn off screen. Not yet seen in the app, on Linux or on Windows.
- 2026-11-11: A track is learnt from three clean laps, asked for by the user: a shortcut on the tarmac or kerbs
  is a clean lap, so a first lap through one was learnt. The first clean lap still shows at once; once
  `LEARN_LAPS` (3) are in, laps under `SHORT_LAP` (98.5 %) of the longest are left out (a shortcut saves
  distance), and of the rest the one whose line runs nearest the others is kept (`choose_lap`, `lap_gap`, at
  about 100 points a lap) and saved with `laps`. One lap a car while there are three or more cars, so one
  driver who cuts every lap is outvoted; alone or with one other car, more laps of the same car count. A track
  saved from a single lap still shows and is learnt again this way. Tests. Not yet seen in a race.
- 2026-11-11: The yellow flag says **wrong way** for a car driving against the race, asked for by the user (a
  "ghost driver"): moving faster than 8 units a second with at least half its speed against the way the race
  goes there, for 1.5 s (`YELLOW_WRONG_WAY`, `_FOR`). Its velocity counts, not where it points, so a car that
  faces back but slides on is not; a short spin still shows as spun first. The way the race goes is the
  learnt track map's line, which runs in the driving direction (`TrackMap.heading`, searching near the car's
  last point): the checkpoint lines would be wrong in hairpins. So it needs the track learnt; until then no
  car is shown going the wrong way. Ranked after stopped, before spun. Tests. Not yet seen in a race.
- 2026-11-11: A track map learnt wrong can be relearnt, asked for by the user: **Relearn this track's map** in
  the TurboHUD icon's menu and **Relearn map** in the move-mode panel (beside Undo; both only with a track map,
  and enabled only while a track is known) forget the current track's map and its saved file
  (`TrackMap.relearn`); the map then grows again and the next whole clean lap any car drives is learnt and
  saved. Other tracks' maps stay. The panel is 47 px wider for the button (490 x 792 px off screen), no taller.
  Tests. Not yet seen in the app or a race.
- 2026-11-11: Build 2026.11.11.4 for the tester (`releases/`, macOS 27, `--any-macos`, smoke test passed: the
  Rust reader read the user's race), as 2026.11.11.3 with the yellow flag as a yellow box with dark text. The
  test sheet names the build and describes the yellow box. It replaces 2026.11.11.3 in `releases/`.
- 2026-11-11: The yellow flag is a yellow box with dark text, asked for by the user: sections can have a solid
  background of their own (`hud.Section.background`, drawn where the Tint would be, also in move mode, and
  taking the Tint's place in the panel); the yellow flag's is `race.YELLOW_COLOR` with `YELLOW_TEXT`
  (#111111) text, drawn without the dark outline, which smudged the letters on the yellow. Tests, and a look
  at it drawn off the screen.
- 2026-11-11: Build 2026.11.11.3 for the tester (`releases/`, macOS 27, built with `--any-macos`, smoke test
  passed with TSU closed), with everything since 2026.11.11.2: yellow flags (and their option), the gliding
  delta bar, purple sectors turning green, the track map from clean laps, the tidier move-mode panel with All
  and None. `TurboHUD-test-instructions.md` for it: the power adapter, Low Power Mode and refresh rate noted
  in Part 1; All and None in the measurements; Part 4 looks at the panel, the delta bar and a yellow flag
  against AI; Part 6 asks about yellow flags online. It replaces 2026.11.11.2 in `releases/`.
- 2026-11-11: The move-mode panel's word buttons fit their words, reported by the user: with fixed widths
  macOS cut "None" to "lon" and "Delete" to "elete" (the off-screen render, with Qt's own style, had not
  shown it). All, None, Save, Load and Delete are now at least 54 px and as wide as the system needs
  (`PANEL_WORD_BUTTON`), with 3 px between the preset rows, whose buttons touched. Checked with the macOS
  style drawn off the screen: 400 x 914 points. A test that each word button is as wide as it needs (it
  fails with the old widths).
- 2026-11-11: The yellow flag is always a plain YELLOW, asked for by the user: no DOUBLE YELLOW for a stopped
  car (its line still says "stopped"). Tests.
- 2026-11-11: The move-mode panel tidied, asked for by the user: **All** and **None** beside the Show heading
  show or hide every section at once, one step for Undo (`MovePanel.all_wanted`, the app's `set_all_wanted`);
  the sections come under Timing, Car, Race and Other (`hud.panel_categories`); the column headings sit over
  their boxes, and a faint dot marks an option a section does not have; the presets are a small table with
  Save, Load and Delete (a word, where a bin icon was). 393 x 786 px, from 568 x 667 (still under the 800 px
  the panel is held to). Tests; the panel rendered off screen, not yet seen on the Mac's screen.
- 2026-11-11: Yellow flags can be turned off, asked for by the user: **Yellow flags** in the TurboHUD icon's
  menu and under Settings… (on by default, kept in the settings as `yellow_flags`). Off, there is no Yellow
  flag section and no yellow ring on the track map, and the cars are not followed (turned on again, it starts
  afresh). Tests for the setting and the fresh start. Not seen in the app yet: an off-screen start of the
  app crashes on the Mac with or without the change (its native window code), so a check by hand is left.
- 2026-11-11: The track map is learnt only from a clean lap, reported by the user: a first lap with a trip
  over the grass was learnt as the track and saved, so the map kept the detour in every later race there. A
  car's path now starts afresh while it has all four wheels off the tarmac (grip under 0.9; kerbs and a wheel
  in the air still count), nearly stands or goes backwards (`trackmap.driving_clean`), as after a respawn. A
  learnt track is saved with `clean`; one saved before still shows, and is learnt again and replaced from the
  next clean lap, so the tracks already saved mend themselves. Tests.
- 2026-11-11: The delta bar's fill glides, asked for by the user: it eases towards the delta in about 0.2 s
  instead of jumping to each read's value (`DELTA_FILL_EASE`, 0.08 s); the number stays exact, and a steady
  change is followed under 0.1 s behind. A new lap puts the fill where the delta is at once. It still moves
  20 times a second, as the HUD is drawn: smoother would take more redraws, which cost frames. Tests.
- 2026-11-11: Yellow flags, asked for by the user (as in F1, DTM or GT racing): a new section, Yellow flag,
  and a yellow ring on the track map. For every other car TurboHUD now reads its speed along the car
  (`m_forwardSpeed`), the grip of the surface under each wheel (`TS.WheelUpdater.m_surfaceMaterial*`, each
  material's grip read once) and its respawn count (`VehicleState.spawnCount`): all there online too
  (`experiments/README.md`). `YellowFlags` makes incidents of them once they hold: stopped (under 1 unit a
  second for 2 s, a double yellow), spun (backwards), respawned (3 s), off the track (all four wheels on
  grip under 0.9 for 0.5 s; kerbs are 0.93, a wheel in the air 0) and slow (under 8 for 1 s); not in the
  pits, finished, or before the first checkpoint. Each lasts 3 s past the car being back to normal. The
  section lists those in the player's sector and the next (`yellow_rows`), up to three, with the sector.
  Tests; not seen in a race yet, and the thresholds are first guesses to tune from races.
- 2026-11-11: Recorded online as a client with `experiments/tsu_race_recorder.py` (a session hosted by
  someone else, one other human driver): the client has the other car's four wheel surfaces, its speed
  and how much it slides, live. So yellow flags can tell off the track (all four wheels off the tarmac),
  slow or stopped, and spun for every car online too (`experiments/README.md`).
- 2026-11-11: `experiments/tsu_race_recorder.py`, for yellow flags, asked for by the user: records every car
  of a race through the reader in the bottle (only reading) to a file outside the repository. A first look:
  each car's four wheel surfaces (`TS.WheelUpdater.m_surfaceMaterial*`, each a `TS.TSMaterialProperties`
  with grip, braking, dust ...) are there for the other car too, offline, so all four wheels off the tarmac
  can be told for every car there. Online as a client is still to record (`experiments/README.md`).
- 2026-11-11: A purple sector turns green once someone else in the race goes faster in it, asked for by the
  user: it kept the colour it had when set, so the user and another driver both showed a purple first sector.
  Now only the fastest has it, as with the best lap (a time as fast counts for whoever set it first); green
  stays for a personal best, dark yellow for slower. Tests.
- 2026-11-11: Build 2026.11.11.2 for the tester (`releases/`, macOS 27, built with `--any-macos`, smoke test
  passed with TSU closed), with the three fixes of the night for races joined online: no race log to go by,
  a race found where the last one was, and the quick look near the last race. `TurboHUD-test-instructions.md`
  for it: Part 6 now asks for at least three races in one session and how many seconds each took to show,
  and the log to copy includes `quick look`. It replaces 2026.11.11 in `releases/`.
- 2026-11-11: A quick look for the next online race where the last one was, asked for by the user: on the
  tester's Mac, whose TSU writes no race log, a race showed about 10 s after its start (up to about 20 s: a
  search with no race takes 8 to 10 s there, then 10 s wait; up to a minute after a long lobby). Now, between
  searches, while there is no race and TSU's log does not say none runs, TurboHUD searches only 256 MiB
  from just below the last race (`winmemory.NEAR_SPAN`, `near`; one race lay 209.5 MiB above the last),
  every 2 s from the end of the last look (`QUICK_LOOK_EVERY`), and logs `quick look: race found ...`. Not
  before a first race was found, nor while a race is watched. The readers are unchanged: the Mac side hands
  them the shorter list of regions. Tests. Not seen in a race yet: it only comes into play where TSU's log
  says nothing, so on the tester's Mac (a new build).
- 2026-11-11: A race TSU puts where the last one was is read afresh. In a session the user hosted, the
  tester's HUD showed in the first two events with build 2026.11.11 but not in the third: the search found
  the race (`race found (-0.0 MiB from the last one)`), yet no `event type` or `TSU: racing` followed until
  the event was restarted two minutes later. The new race's event state was at the last one's address, so
  the reader took it for the same race and read it with what it kept of the last one (the local player,
  laps), and every read failed. Now a search that finds a race, or a race that is gone, forgets all that.
  The live race also logs when the reason there is no race changes (`TSU: still ...`, at most every 10 s):
  a race found but not read looked like waiting all along. Tests (both new reader tests fail without the
  fix). Not yet seen on the tester's Mac (needs a new build).
- 2026-11-11: Build 2026.11.11 for the tester (`releases/`, macOS 27, built with `--any-macos`, smoke test
  passed: the Rust reader read the user's race), with the fix for online races where TSU writes no race log
  and the new delta bar. `TurboHUD-test-instructions.md` for it: install into Applications (he ran the last
  build from the disk image), the same five FPS measurements, a quick look with the delta bar, a race joined
  online (the fix), the log (now with `TSU's log` and where TurboHUD runs from), and the quit check. It
  replaces 2026.11.10 in `releases/`.
- 2026-11-11: Online races on Macs whose TSU writes no race log, found with the tester in a session the user
  hosted: the tester saw only the clock in every race joined as a client (the user's sessions and the event
  server), in every build since 2026.11.09, and the log showed `TSU: waiting for race (m_activeServer is null)`
  with no search. His TSU had stopped writing its log on 8 Nov: the newest log held only "Log started." and
  "Log ended.", so TurboHUD took it that no event ran and never searched. Now a TSU log says something only
  when it was written since TSU started (the reader asks Windows for TSU's start, `GetProcessTimes`, with the
  read-only access it has) and names an event; else it is not known and the search goes ahead, in the Rust
  reader and the Python one. TurboHUD's log says what TSU's log says when that changes (`TSU's log: ...`).
  Checked in the bottle on the user's Mac: TSU's start matches macOS's to the second, the live log still
  counts, a log older than TSU's start does not. Not yet seen on the tester's Mac (needs a new build).
- 2026-11-11: The delta bar, asked for by the user: round ends (a pill; the fill rounds only at its outer
  end), and no white. White while steady showed more than the colours and hid the white delta on it. Now it
  is green while gaining and red while losing, keeps its colour while steady, and turns only once the delta
  has moved the other way by 0.05 s a second for 0.25 s, then fades over through yellow in about 0.4 s. A
  lap starts green when ahead and red when behind. The fill is a little darker than the text colours, so the
  delta reads on it. Checked off screen (a rendered preview); not yet seen in a race.
- 2026-11-10: Build 2026.11.10 for the tester (`releases/`, macOS 27, built with `--any-macos`, smoke test
  passed), with everything since 2026.11.09.2: the Rust reader (checked inside the built app: the same
  program, picked by the app, and started from there in the bottle), the merged race reads, the search from
  the last race, the kept map road and the sector bars by the track's sector lines; the Windows Python as
  fallback. `TurboHUD-test-instructions.md` rewritten for it: five FPS measurements in one race against AI
  (closed; one window with every section, then only the local time; a window each with the same two), a
  quick look, the log, and the quit check. It replaces 2026.11.09.2 in `releases/`.
- 2026-11-10: The Rust reader seen in a race against AI by the user (the log): a median race read of 8.7
  to 10.5 ms, where the Python reader took 16 to 22 ms, with as many reads of the game (48 to 56 a read).
  The time on the game's memory fell to 6.3 to 7 ms from 15 to 21 ms, so the Python reader, not Wine, made
  most of that cost.
- 2026-11-10: The reader in the CrossOver bottle in Rust, asked for by the user: `reader/`, a Windows
  program with no dependencies (its own small JSON, the Windows calls declared by hand), answering the
  same questions as `turbohud/tsu/bottle_reader.py` in the same way: the memory list, reads, pages read in
  few calls with the gaps that failed kept, the metadata, TSU's log, and the paced search from an address.
  `tools/get_rust.sh` puts pinned Rust 1.99.1 and llvm-mingw 20261020 into `.buildtools` (nothing in the
  shell profile, Homebrew or the system) and builds `turbohud-reader.exe`, 418 KB with only Windows' own
  DLLs, against 22 MB for the Windows Python. The Mac side starts it where it is there, the Python reader
  where it is not or with `TURBOHUD_PY_READER=1`; the log names which (`(the Rust reader)`). The Mac app
  ships both for now. Checked: 34 Rust tests and the Python ones, and both readers started in the bottle
  without TSU (the same answer, 1.1 to 1.2 s each, nearly all of it Wine's). Not yet run with TSU.
- 2026-11-10: The search for the next race begins 4 MiB below the last one, where it was 32 MiB, agreed
  with the user after the log of that day: three races in a row lay within 0.5 MiB of the one before, and
  the 0.4 s each search took was the 32 MiB read on the way (`SEARCH_BEFORE` in
  `turbohud/tsu/winmemory.py`). Expected: about 0.05 s. Not yet seen in a race.
- 2026-11-10: The search from the last race seen online by the user, as a driver in a public session (the
  log): three races in a row found after 0.4 s at the first hit, within 0.5 MiB of the last one (1.4 s
  before). A regular online race is `TS.RaceEventMode` (level type 0), as expected for the map. Online a
  read took a median of 11 to 15.5 ms in 27 to 38 reads of the game.
- 2026-11-10: The merged race reads seen in a race against AI by the user (the log): 69 to 89 pages a read,
  across 305 to 406 MiB, in 31 to 49 reads of the game (84 to 88 before), a median read of 16 to 22 ms (26
  to 29 before). The pages lie in groups far apart, so a larger gap would gain little
  (`docs/CONTINUE_HERE.md`, "Not yet seen in a race"). The one-window canvas was on (`canvas:` in the log).
- 2026-11-10: Race reads merge pages further apart, asked for by the user after the log of that day (1 trip
  a read, but 84 to 88 reads of the game in it, 26 to 29 ms): the reader now reads wanted pages up to 48
  pages (192 KiB) apart in one call of up to 2 MiB, where it was 16 pages and 256 KiB (`MERGE_GAP`,
  `SPAN_MOST` in `turbohud/tsu/winmemory.py`). By the costs measured before (about 250 µs a call, about
  0.8 GiB/s), reading up to about 200 KiB of unwanted memory is cheaper than a second call. A call that
  reaches memory that is not there fails as a whole: it is then cut in two at its widest gap, and so on,
  and a gap whose two sides could be read is kept by the reader and not read across again, so such a
  failure costs once, not at every read. Every 30 s the log has a `race pages` line (the pages of a read,
  the MiB they lie across, the reads of the game), to set the two values by. How many reads are left is not
  known: it depends on how TSU's objects lie. Not yet seen in a race.
- 2026-11-10: The user's check of `main` on the Mac, in a race against AI with the Metal HUD
  (`docs/CONTINUE_HERE.md`, "One-window HUD and reads on the user's Mac"). The one-window HUD looks and
  works as before (move mode, presets, "bigger"/"smaller"), but no gain showed: about 85 FPS with every
  section, in a race that ran 85 to 120 without TurboHUD, and one section cost as much as all (about 15 to
  20 FPS); to be compared with a window each in the same race. The map's kept road: 8.2 to 8.8% of a core
  with only the map shown (about 23%). Race reads: 1 trip a read, but still 26 to 29 ms, all of it in 84 to
  88 reads of the game. TSU quit normally. No online race, so the search from the last race is not seen yet.
- 2026-11-10: A search for the online race begins where the last race was, asked for by the user (Mac with
  CrossOver, and TurboHUD's own Windows reading): the search went through the game's data from the lowest
  address each time, with the race at 18% of it, 6 s in, in one search measured. It now begins 32 MiB below
  the place of the last race read or watched (`SEARCH_BEFORE` in `turbohud/tsu/winmemory.py`), goes up from
  there and comes round to it, so nothing is left out (`winmemory.search`'s `first`, `starting_at`; the
  reader's `search` takes `first`). The first search after TurboHUD or TSU starts is as before, and so is
  Linux, where the probe answers a whole search in about 1.5 s. The log says `searching for the online
  race, from where the last one was`, and at a race found how far it was from the last one (`+0.0 MiB from
  the last one`). That TSU puts a new race near the last one is expected, not measured: if it does not, a
  search takes as long as one of all the data up to that race. Not yet seen in a race.
- 2026-11-10: The sector bars show the track's sectors, reported by the user: they showed a bar for every
  checkpoint (68 on the track driven, up to about 120), where TSU tracks can have sector lines set by their
  maker. TSU keeps each checkpoint's kind in `TS.CheckpointProperties.type` (TS.CheckpointType, one byte:
  Sector 0, Normal 1, Minor 2, from the game's metadata), read with the checkpoint lines, once a race. A
  bar now starts at the start line and at each sector line: the track driven has sector lines at
  checkpoints 15, 28 and 38 (read live), so 4 sectors. A track without any is split into 3 even sectors, as
  in F1, asked for by the user. Seen by the user in an AI race: 4 bars there, fine as it is.
- 2026-11-09: The track map draws its road once and keeps it, asked for by the user: the square (with its
  tint), the road and the start line are drawn into an image, drawn again only when the track, the
  section's size, the tint or the road's colour changes; each frame then only copies it and draws the
  cars. Measured offscreen at Retina scale with the user's most detailed learnt track (1427 points):
  3.30 ms a frame before, 0.35 ms after. The map was the costliest section in TurboHUD's own CPU (23% of a
  core against 9 to 17); not yet measured in a race.
- 2026-11-09: Race reads on the Mac ask the reader in the bottle for all the pages the read before used in
  one question, asked for by the user: the game keeps its objects in place during a race, so a read needs
  nearly the same pages each time. Only pages new to a read still go one at a time. The reader reads pages
  at most 16 apart (64 KiB) in one call of up to 256 KiB, as a large read costs little more than a small
  one; where such a call fails, it reads those pages one by one (`winmemory.read_pages`, `PageCache.prefetch`,
  the reader's `read_pages`). Expected: 20 to 88 trips through the pipe become 1 to 3, and fewer calls to the
  Wine server, which TSU also uses; worked out, not measured. The log's `race reads` line now also says the
  reads of the game a read makes. A binary header in place of JSON (idea 5) was left out: with one or two
  trips a read it would save microseconds. The same fetch is used by TurboHUD's own Windows reading. Not yet
  seen in a race.
- 2026-11-09: `docs/WINDOWS_AND_CROSSOVER.md`, asked for by the user: what Windows still needs (live data
  is built in `winmemory.py` but not wired into the app there), and an analysis of running all of TurboHUD
  as a Windows app inside TSU's CrossOver bottle: what it gains (one app, fewer parts), what it costs (no
  overlay over TSU's Fullscreen, tested; the window count, the Wine server, soft text on Retina) and a plan
  to try it, cheapest first (backlog item 2b).
- 2026-11-09: Build 2026.11.09.2 for the tester, with the smaller move-mode panel; it replaces 2026.11.09
  (never sent), and the test instructions name it and the panel's "Show" column.
- 2026-11-09: The move-mode panel is smaller, asked for by the user: 568 x 642 px instead of 675 x 978. The
  five options for the whole HUD (mph, tint behind all sections, radar cones, other cars on the map,
  sector bars) moved to the settings window (they stay in the TurboHUD icon's menu); each section's row
  has a tick box with its name, a narrow group list, small ↔ and ↕ buttons and unlabelled tick boxes under
  "Mid text" and "Tint" headings; the presets are on one row, and the group-match buttons are A to D. Every
  control keeps its tooltip. Drawn offscreen; not yet seen on the Mac or Hyprland.
- 2026-11-09: Build 2026.11.09 for the tester (`releases/`, macOS 27, built with `--any-macos`), with the
  one-window HUD, the map's tint, the lap colours and the sector bars. `TurboHUD-test-instructions.md`
  rewritten, shorter: FPS without TurboHUD and with every section shown, a quick look (as before, sector
  bars, a section moved), the log, and the quit check (reader left, TSU freezing).
- 2026-11-09: The sector bars can be turned off, asked for by the user: "Sector bars below the last and best
  lap" in the TurboHUD icon's menu and the move-mode panel, on by default, saved as `sector_bars`. Off, the
  room below the times stays, so their text keeps its size (make the box shorter in move mode to taste).
- 2026-11-09: Sector bars below the last and best lap, asked for by the user: one bar per stretch between
  two checkpoints (TSU has no sectors of its own), all of equal width across the section, so a track with
  10 checkpoints has 10. As on F1's timing screens, a sector is purple when faster than anyone else had
  driven it by then and than the driver's own earlier laps, green when only faster than their own, dark
  yellow when slower than their best, and grey while still to come. They show the lap being driven, and
  for 6 s after the start line the lap just ended (until a sector of the new lap is done). The gaps get
  thinner with many sectors. The section's box grows by the bars' room once (`settings.json` goes to
  layout 5, `settings.before-layout-5.json` keeps the old file), so its text keeps its size. No more reads
  of the game (`race.sector_colours`). Not yet seen in a race.
- 2026-11-09: Purple for the race's fastest lap in the lap times list (it was green), and the track map's road
  takes a fast lap's colour, both asked for by the user: for 6 s of race clock after the driver ends a lap,
  purple for the race's fastest lap, green for a best of their own, then white again; a slower lap leaves
  it white (`race.lap_flash`). Not yet seen in a race.
- 2026-11-09: The last and best lap have colours, asked for by the user, as on F1's timing screens. The best
  lap is purple while nobody else in the race has gone faster (a time as fast belongs to whoever set it
  first), else green; alone it is always purple. The last lap takes the best's colour when it is the
  driver's best lap, else white (no better than the best before, also when as fast). At the finish the last
  lap keeps its colour. The other drivers' best laps come from their start-line passes, as in the lap
  times list (`race.lap_colours`). No more reads of the game. Not yet seen in a race.
- 2026-11-09: The track map has a Tint tick box in the move-mode panel, asked for by the user, like the text
  sections: it turns the map's dark square on or off (off leaves the road and the dots). It is on by default
  and for maps saved before (`settings.json` goes to layout 4 once, `settings.before-layout-4.json` keeps the
  file as it was), kept with the section and in presets, with Undo, and "Light tint behind all sections"
  includes it. Move mode shows the choice too. Not yet seen over TSU.
- 2026-11-09: While locked, on the Mac, every section is drawn in one see-through window per screen, asked
  for by the user: a probe with their layout gave 85 FPS with 17 windows and 115 with one window (120 with
  none). Move mode keeps a window per section, so dragging, groups and Undo are as before. A section asks the
  canvas to draw it again where it is and where it was; moves and resizes while locked do too.
  `TURBOHUD_ONE_WINDOW=0` turns it off; Linux and Windows keep a window each for now. Not yet seen over TSU.
- 2026-11-09: A probe for the overlay's FPS cost, `experiments/window_count_probe.py`: 17 small windows
  against one large window holding the same 17 boxes, in TurboHUD's own layout, phase by phase on its own.
  It tells whether rebuilding the overlay as one window would help. Seen running with real windows on the
  Mac; not yet measured over TSU.
- 2026-11-09: The Metal HUD on the user's Mac, in a race against AI: 120 FPS with TurboHUD closed and with
  only the local time shown, 80 to 110 with every section. So the number of windows costs frames. TSU then
  froze around being quit, with TurboHUD quit first and its reader ended at once (TSU at 1% CPU, Steam at
  100%): the second time such a freeze was seen; no way for the reader to cause it is known yet.
- 2026-11-09: Confirmed by the user: the move-mode panel and the settings window open wholly on the screen.
  A CPU recording per section (`docs/CONTINUE_HERE.md`, "Tester's Mac"): each window adds about the same to
  WindowServer, whatever it shows and however often it changes, so a window's being there costs, not its
  redraws. Next: the Metal HUD in frames, then perhaps all sections in one window.
- 2026-11-09: The move-mode panel stays on the screen, reported by the user: it went to the bottom left
  corner, mostly off the screen. It was put on the screen holding the first shown section's top-left
  corner; the running lap's was at x = -1, on no screen, so the panel went 40 px from it, below the screen.
  The screen is now the one holding the section's middle (else the main one), and the panel and the
  settings window keep to its usable area, clear of the menu bar and the Dock (`hud.panel_place`).
- 2026-11-08: Confirmed by the user in a race: the delta bar (right when ahead, hundredths, white fading to
  green or red) is better and smooth enough for now, and the settings window opens on the screen, near the
  upper middle.
- 2026-11-08: The delta is smoother, asked for by the user: shown in hundredths in the delta bar and the
  delta section (a third digit changed at every read; the player list's gaps keep thousandths), its colour
  looks at the last second rather than half, and eases towards a new colour over about half a second
  instead of jumping. The bar's length still follows the delta at once. Not yet seen in a race.
- 2026-11-08: The delta bar goes right when ahead of the best lap, as in sim racing, and its colour is
  gradual, asked for by the user: white while neither gaining nor losing, then more and more green or red
  as time is gained or lost, full at 0.15 s a second. It switched between green and red at 0.02 s a
  second, which flickered. Not yet seen in a race.
- 2026-11-08: The settings window opens wholly on the screen, reported by the user: it went 20 px to the right
  of where the move-mode panel was meant to be (near the middle), so a wide panel put it past the right edge,
  and it did not follow a panel that was dragged. It now opens beside the panel where it is, on the right
  if it fits, else on the left, kept on that screen (`hud.beside`). Not yet seen on the Mac.
- 2026-11-08: Confirmed by the user on the Mac: the bin button, an offline race with 19 AI (every section,
  20 drivers in the lists, preset shortcuts mid-race), the same race in Fullscreen, and hosting about 13 AI
  online as a driver. The race reads stayed at about 30 ms in these races.
- 2026-11-08: The track map shows only on a track, asked for by the user: in races and special events
  (TS.RaceEventMode), not in arena modes (Battle, Collector, Hill, Soccer, Sumo, Tag), where no track is
  learnt either. TSU keeps the mode in `TS.EventSettings.m_eventMode`, an object whose class names it
  (seen in a capture event: `TS.BattleEventMode`, level type 6, logic `TS.BattleLogic`). Where the mode
  cannot be read the map stays as before. The spectator's search that stops early was seen: 2.9 to 4.7 s,
  where it took 15 to 21 s.
- 2026-11-08: The log says each event's type (`event type: settings.m_eventType = N`), the first step to
  a track map only where it helps, asked for by the user: in races and special events (A to B, across
  the finish once), not in King of the Hill, Capture the Flag or Sumo. TSU's EventType names (from its
  metadata) include Race, Points, Battle, Sumo, Tag, Soccer, Collector, Ball and Hill, but not which number
  is which; where the field is not found, the log lists the fields there are. Nothing on the HUD changes yet.
- 2026-11-08: A spectator's search stops at the first race to watch, as a driver's does at the player's
  race. In a public session the watched race was the only one, at hit 42 of 43 (21:36 and 21:39): a full
  search took 15 to 20 s, and in an earlier one the race was at 18% of the data, so about 4 s are expected.
  If the race picked never runs its clock (an old one, with the race to read, maybe the player's own,
  further on), the search goes past it at once, only once, rather than after 30 s. The other races a
  search found are no longer kept (it now stops at the first), so that fallback is gone. Not yet seen in a
  session.
- 2026-11-08: Joining a race in progress is found sooner. Seen as a spectator in a public session: two
  searches found nothing while TSU set the race up, then the wait after empty searches had grown to 50 s,
  so the HUD showed after about 2 minutes. The wait now stays 10 s for the first minute of empty searches
  and only grows after it (custom sessions are still searched less and less). The log also says where the
  watched race was among the hits (`watching the race at hit N of M`), to tell whether a spectator's search
  could stop at the first race to watch. The same session showed the new `the watched race is gone` line at
  a race's end: `no players`, the race over, not an old race lingering.
- 2026-11-08: A spectator's HUD no longer searches all of TSU's memory again when the race it watches
  goes. Seen in a public session joined mid-race, after leaving another: the search (20.5 s) found 43
  controllers, the race watched went at once, and a second search took 18 s. Likely an old race from the
  session left. The other races a search finds are now kept and tried first (a few reads), and the log
  says why a watched race was dropped (`the watched race is gone (...)`). Not yet seen in a session.
- 2026-11-08: The tester's whole log: reads stayed small (20 trips) and took half as long once the game
  was near 60 FPS with all sections, so the busy game slows the reads, not the other way round.
- 2026-11-08: The tester's results with build 2026.11.08.2 (`docs/CONTINUE_HERE.md`, "Tester's Mac"): 115 FPS
  without TurboHUD, 107 with every section unticked (78 before), about 95 with lap and delta (62), about 63
  with all (58). Fewer reads did not help; the windows above the game cost the frames, until the game holds
  near 60 on the 120 Hz screen. The exit hang did not come back. Next: the Metal HUD on the user's Mac.
- 2026-11-08: The tester's instructions rewritten as a plain step-by-step checklist, asked for by the user:
  one action a line, a place to write each answer, a summary table, and the log copied before quitting.
- 2026-11-08: `releases/` keeps only the latest build (2026.11.08.2); the older builds were deleted, asked for by the user.
- 2026-11-08: Build 2026.11.08.2 for the tester, with the reader fixes of the day; the test instructions
  name it and ask whether a second display is connected, with steps 1 and 6 again without it. The fix for the
  reader restarting when TSU starts after TurboHUD was seen working on the user's Mac.
- 2026-11-08: The reader in the bottle no longer restarts when TSU starts after TurboHUD. The new log line
  told why: `KeyError: 'sm_instance'`, as TSU had not yet set up `TS.Services`, and a missing static field
  counted as the game being gone (reader closed, started again 3 s later). It now counts as the game still
  loading, like a missing field of an object, and the same reader tries again.
- 2026-11-08: Checked on the user's Mac with build 2026.11.08 and from source: unticked sections leave the
  screen and come back in place, and the race reads switch at once (about 19 a second at 20, 5 at 5; at 5 a
  read takes about 47 ms instead of 30). Quitting TurboHUD first or TSU first, no reader was left and TSU
  quit normally, so the tester's hang did not come back here. At each start the reader was closed about a
  second after it started and started again 3 s later, with no reason in the log: a connection that worked
  and is dropped now logs why (`TSU: connection dropped (...)`).
- 2026-11-08: New test instructions for the tester's Mac (`TurboHUD-test-instructions.md`), asked for by
  the user, with build 2026.11.08 (`releases/`, macOS 27, built with `--any-macos`). Seven steps tell the
  windows from the reads: closed, every section unticked at 20 and 5 race reads a second, lap and delta at 5
  and 20, all at 20, closed again; and a test of TSU hanging on exit with TurboHUD quit first.
- 2026-11-07: Two steps towards a tester's FPS loss (Mac, about 110 FPS without TurboHUD, 78 with every
  section unticked, 62 with lap and delta, 58 with all). An unticked section was still redrawn, empty,
  whenever its content changed, and on the Mac its window stayed above the game: it is now not redrawn,
  and on the Mac its window leaves the screen. And the settings window sets the race reads a second (20,
  10 or 5, at once; 20 by default), with fewer HUD frames to match, to compare. Seen with real Mac windows
  but not over TSU: whether either gives FPS back is not measured. At 5 a second a track learnt then gets
  a coarser line.
- 2026-11-06: A second build of a day can be told apart: `tools/build_app.py --version 2026.11.06.2`.
  The tester's new version carries it, with the search fix; `RESUME.md` and the log say which they run.
- 2026-11-06: TurboHUD leaves a session alone when it holds no race to read. A tester in a custom session
  (only the clock showed) had a search of all of TSU's memory running about two thirds of the time: over
  20 s each with 10 s between, without end, as TSU's log says an event runs. The wait now doubles up to
  60 s, and goes back to 10 s when a race is found or the event ends. Whether this caused the tester's
  FPS drops is not known yet.
- 2026-11-06: The Mac app can go to a tester, asked for by the user: `tools/build_app.py` now makes a
  `.dmg` with the app, a link to Applications and `Read Me First.txt` (`tools/mac_read_me.txt`). It works
  out which macOS the bundle needs from all its programs, writes that into the app and the read-me, and
  stops if that is newer than macOS 15, as Homebrew's Python needs the macOS it was built on (27 here).
  `tools/get_mac_python.sh` fetches a pinned standalone Python that should fix that; it has not run yet, as
  running a downloaded program needs the user's approval. `--any-macos` builds anyway. PySide6 6.11 itself
  needs macOS 15. The bundle ID no longer holds the user's handle. Not signed with a paid certificate: a
  tester goes through Open Anyway once. Not tried on another Mac.
- 2026-11-05: The lap section shows the leader's lap when the driver is on an earlier lap
  (`Lap 9/20 · Leader 12`), asked for by the user: lapped many times, the driver's own count says little
  about the race. Left out on the leader's lap or in the lead. No more reads of the game.
- 2026-11-05: In the lap times list, each driver's lap (`L12`) is now a right-aligned column before
  Best, asked for by the user, so the numbers line up. The columns are placed with digits as zeros,
  so they stay put while a pit timer runs.
- 2026-11-05: The track map's dots should no longer stand still and jump, seen by the user from time
  to time. Race reads (about 19 a second) and HUD frames (20 a second) ran on separate timers, so
  about once a second a frame had nothing new. A race frame now comes with each new read, and after
  0.1 s without one for the times that run on; the log's `HUD frames` line counts frames with no new
  read. The cause was worked out from the log's rates and the code, not measured before the fix.
- 2026-11-05: Two things asked for by the user. A delta bar (a new section, on by default, top centre
  below the blue flag; `race.DeltaBar`): it fills from the middle, left when ahead of the best lap and
  right when behind, with the delta over it. It is green or red and changes at once, never in between:
  gaining over the last half second is green and losing is red, also against the sign of the delta;
  when steady (within 0.02 s a second), the delta's sign decides. These are starting values, not yet
  tuned in a race. It is full at 1 s. And an option
  to turn off the slipstream cones on the radar, in the menu and in move mode, which also takes away
  the cyan outline of a car being drafted. No more reads of the game; the bar keeps about 10 values.
- 2026-11-05: Pit stops, asked for by the user. Both lists show two live timers: `PIT 24.5s`, from
  pit entry to pit exit, and `(12.03s)`, how long the car stood still in all, kept for 6 s after the
  exit; standing over 45 s shows plain PIT, as the driver may have retired (`PitStops`: pit area and
  velocity with the race clock). In the lap times list they take the Best and running-lap columns
  meanwhile. That list shows each driver's lap (`L12`). The
  tires bar now fills during a change: three recorded stops showed the game holds `tireWear` until
  `tireCompoundAndChangeTicks` reaches 2400 (12 s) and only then sets it to 0. Fuel needed no fix:
  the game refills 5% of the tank a second (18000 of 360000 units), so stops that used 2.5% were
  full in half a second. Not seen: health (the event had no damage), AI or online cars in the pits
  (the bracket relies on their velocity), other tire compounds (the bar then behaves as before).
- 2026-11-05: TurboHUD warns when TSU's bottle is not on D3DMetal, asked for by the user: in
  `turbohud.log` and the text on the menu bar icon, read from the bottle's `cxbottle.conf` when the
  reader starts, never written. The stutter came from that setting: without TurboHUD, alone on a
  server, with the keyboard and with Sidecar off TSU still stuttered, and it ran well on D3DMetal
  (the default before; why, is not known). The README tells players; tried on the user's Mac only.
- 2026-11-05: The proximity radar has no outline in a race, as it can get in the way of the view,
  asked for by the user. It stays in move mode, to show where the radar's box is; the cross lines
  and the cars are as they were.
- 2026-11-05: Online, the HUD stayed away for a whole TurboHUD session (only the local time), seen
  by the user in the first races with the faster search: every search ended in `no race`, while
  a separate connection found the race at once (2.1 s, the user the driver among 14). The cause:
  field lists were kept for good, and a search just after TSU started read
  `TS.ClientEventController` while it and its parents were not yet set up (seen: their fields are
  empty until about a second before the event shows in TSU's log). The empty list then made every
  controller look like no race. That search ran as TSU's log still said an event was running, from
  before TSU started, so the faster search was not the cause. Field lists are now kept only once
  the class and its parents are set up. Seen with TurboHUD started first, as in the failed
  session: the same early search, then the race found in 1.5 s.
- 2026-11-05: The online race search is faster, asked for by the user as the HUD showed 7 to 12 s
  after an online race started. In CrossOver a search now reads half of the time instead of a
  quarter (expected: about 4 to 6 s; a little stutter in the first seconds is the risk, not yet
  seen in a race). The look at the last race's place is gone: the new race was elsewhere in all
  three races logged, as the equal hit counts were a coincidence.
- 2026-11-05: `docs/CONTINUE_HERE.md` notes where the work stopped, asked for by the user: the
  decision on the online race search, what has not been seen in a race, and the test list.
- 2026-11-05: The settings window can be dragged by its background, like the move-mode panel,
  reported by the user.
- 2026-11-05: The proximity radar has no fill behind it, its cars are drawn larger (1.4 times,
  and never under 3% of the radar's width), and the settings window sets when the blue flag
  (1 to 10 s, 2 s by default) and the radar (0.2 to 3 s, 0.5 s by default) show; all asked for
  by the user. A longer radar time zooms the radar out so that such a car still fits.
- 2026-11-05: A Tint tick box for each text section in the move-mode panel, asked for by the
  user: kept with the section and in presets, with Undo. The option for all sections now turns
  it on or off for every one at once; a file from before takes what it had for all.
- 2026-11-05: The outline's least width is now 1.2 px (a seventh of the font size above that),
  as 2 px still filled in the small lines of the draft section (about 10 px), said the user.
- 2026-11-05: The outline is in step with the font again at small sizes: a width of 2 px or a
  seventh of the font size. Its 3 px least made the player and lap time lists harder to read,
  said the user.
- 2026-11-05: A stronger outline round the text, as it was hard to read without the tint (the
  user): 3 px or a seventh of the font size instead of 2 px or a tenth, half of it outside the
  letter. Drawing it through the text images looked the same as filling the shapes before, so
  the images were not the cause.
- 2026-11-05: The delta's number has a slot as wide as its widest form, so " vs best" also stays
  when the number gets another digit. The log says when a race was found by search and not
  where the last one was.
- 2026-11-05: Only the number changes in the delta, reported by the user: " vs best" moved with
  the digits. The number and the label are drawn apart, the label from the width with digits
  as zeros, and the delta has a true minus, as wide as a plus. The HUD's font now asks for
  digits all of one width (`tnum`, in the Mac's system font: `1111` and `8888` alike, also for
  the fuel's and the other sections' numbers), where a font has them.
- 2026-11-05: The HUD shows sooner at the start of an online race after the first, reported by
  the user. A search took about 9 s (6 s measured apart, the race being the 42nd of 42 hits at
  18% of the data, the others left by earlier races), and every search after the first gave
  that same number of hits. So the place of the last race is looked at first, at every retry,
  with the search as before if it is not there. The log says `race found at the last one's
  place` when that works; not yet seen in a race.
- 2026-11-05: Text keeps its size as numbers run, reported by the user on the delta and the
  running lap, whose size changed with the digits while the tint behind them flickered. The
  size is now worked out from the section's usual text or the live text, whichever is wider,
  with digits as zeros, and the tint from the live text with digits as zeros. Short texts such
  as `-` no longer make the text larger.
- 2026-11-05: Text no longer runs past the side of a narrow box, reported by the user on the
  last and best lap section. Text is not as wide as its font size says (in the Mac's system
  font, a quarter wider at 8 px and 4% at 40 px than in proportion to 20 px), so scaling a
  measurement at one size could leave it wider than the box. Sections now measure it at the
  size they draw it, and so does a group's matching.
- 2026-11-05: Follow-up after a race with the fix: reads stayed at about 30 ms, down from about
  1030 ms, and the user felt it was better but not there yet. Reads now come 20 times a second
  from start to start (they waited 50 ms after each, so about 12); the text images are limited
  to 64 MB (they reached 1.3 GB at peak, as large fonts take far more than the 2048 images
  allowed for); the log has a `HUD frames` line on how the overlay draws.
- 2026-11-05: Race reads no longer fall a second behind while driving, reported by the user as
  slow sections and timings. The reads were fine (28 ms from a separate connection, 0.37 ms a
  trip on the game's memory); the thread doing them waited for Python's lock, 5 ms at a time,
  while the overlay filled the shapes of its text (122 of 207 s in a profile of a real race).
  Each text is now filled once and copied as an image (47% of the time down to 21% on real
  windows with 13 sections), the lock is handed over within 1 ms, and a trip waits once.
  With the main thread busy all the time: about 590 ms a read before, about 108 ms now. Not
  yet seen in a race. The log's `race reads` line now also says trips a read and ms a trip.
- 2026-11-05: A bin button next to each preset deletes it, asked for by the user. It is greyed
  out while the preset is empty; Undo brings a deleted preset back, so it asks nothing first.
- 2026-11-05: The user checked the layout work by hand on the Mac and it worked: tight boxes,
  presets, groups, centring and Undo. Backlog item 4 now holds only what is left: in races,
  on Linux and on Windows.
- 2026-11-05: The lap times list shows up to 20 drivers instead of 16, asked for by the user
  (events can have 20 players). With fewer, it looks the same: the box is invisible and only
  the drivers there are drawn. Saved sizes and presets are converted once, with the text the
  same size and the box growing downwards; `settings.before-layout-3.json` keeps the file as
  it was. The players list stays at 8 rows. Not yet seen with 20 cars in a race.
- 2026-11-05: Undo in the move-mode panel, asked for by the user: back one change to the
  layout at a time until none is left, also through a Save that replaced a preset. A drag
  counts as one step once it has stood still for a second; each button is a step of its own.
  It lasts as long as TurboHUD runs, and colours and options are not in it. Move mode now
  looks at the sections five times a second, also without groups. Tested through the real
  app code with a fake window layer; real dragging and Hyprland are still to be seen.
- 2026-11-05: A section's text can go in the middle of its box: a Centre text tick box per
  section in the move-mode panel, off by default, kept with the section and in presets, asked
  for by the user. Each line is centred on its own, measured with digits as zeros so that
  numbers do not make it shake. Not for the speed (always centred), the drawings, or the
  lists with columns.
- 2026-11-05: Every section can be centred across or down its screen from the move-mode
  panel, asked for by the user; only the blue flag, the radar and the track map could. Its
  group stays where it is, as with the others before.
- 2026-11-05: Sections in a group can match, asked for by the user. A button per group in
  the move-mode panel gives its text sections the largest text size among them and one
  width; they stay where they are, and heights stay as different as the content is. Resizing
  a section at its corner now resizes the rest of its group by the same factors. Tested
  through the real app code with a fake window layer; on Hyprland the followers only take
  their new size when the resize ends (written for that, not run there).
- 2026-11-05: Three layout presets, asked for by the user. The move-mode panel has Save and
  Load for each: where each section sits, its size, whether it shows and its group, kept in
  `settings.json`. Ctrl+Shift+1, 2 and 3 load one at any time (Mac, Windows); elsewhere
  `run_turbohud.sh --preset 1`. Colours and options stay global. A preset's Load is greyed
  out until it is saved; a section off every screen comes back to the default spot. Tested
  through the real app code with a fake window layer; the shortcuts were registered on the
  Mac but not pressed, and Windows has not run this.
- 2026-11-05: A text section's box now fits closely round its text at every size, and its
  height sets the text's size, so the edges are never far from the text (asked for by the
  user, replacing the closing-in box from earlier today, which did not help enlarged
  sections). Saved sizes are converted once, with the text the same size and in the same
  spot; `settings.before-layout-2.json` keeps the file as it was. The speed's pedal bars
  get shorter with the box. In a text box the name no longer fits: it shows when the
  pointer rests on the box in move mode.
- 2026-11-05: Shortening a text section below its normal height first closes the box in
  on the text, which keeps its size; only a box that fits it tightly makes it smaller
  (asked for by the user: local time shrank with the edges still far from it). Above the
  normal height, the height still sets the text's size, so an enlarged section still
  shrinks at once down to normal size. A section's name shows in move mode only where it
  fits. The shortest text box is now 10 px, as a shorter one could not be grabbed.
- 2026-11-05: The speed stays centred between its pedal bars, across and down, when the
  section is resized (it kept to the left and the top while the bars stayed at the edges).
  Digits count as zeros for this, so the text does not shake as the speed changes. Reported
  by the user. The other sections were drawn at several sizes: none has anything on both
  sides to centre between, so their text stays at the left, where stacked sections line up.
- 2026-11-04: A running game's log is read. TSU's live log is `log.txt`; only the dated
  copies in `Logs/` were read, so during a run with no new copy yet a running event looked
  ended and no search for the online race started (found live while spectating). The newest
  of both counts now. Checked on the real log: it now says an event runs.
- 2026-11-04: Spectator HUD, asked for by the user. A race without a local player (found
  while spectating an online session with 12 players) used to keep the HUD hidden. Now it
  is read without a car: "Spectating" with the leader's lap and the time left, the player
  list with the gaps to the leader, the lap times, and every car on the track map with the
  leader in gold; the sections about a car of your own stay away. While the watched race's
  clock runs there are no more searches, as one would hold the reads up for about 30 s on
  the Mac; once it has stood for 5 s TurboHUD searches every 30 s while an event runs, and
  prefers another race to the one that stood still. Joining the race needs no search.
  Tested with a fake game and drawn offscreen with 12 made-up drivers; not yet seen with a
  real race (TSU had quit). To check: whether a spectator's replay recorder gives real
  positions, and what fun-mode events show.
- 2026-11-04: Numbers in `turbohud.log` for test drives (asked for by the user before the
  first Mac race; every system). Every 30 s in a race, and when it ends: how many race
  reads, their median and slowest time, and how many took over 50 ms. Each search for an
  online race: when it started, how long it took, how many hits and what it found. The
  reader in the bottle: how long it took to start, why it was given up, when it closes.
  No names or IDs.
- 2026-11-04: macOS live race data. TurboHUD on the Mac now finds TSU in CrossOver and
  starts a read-only reader in its bottle with a portable Windows Python
  (`turbohud/tsu/bottle.py`, `bottle_reader.py`), asked over a pipe; no setup, nothing
  installed in the bottle. The Mac app carries both (`tools/build_app.py`), and a start
  from the source fetches the pinned Python (`tools/get_windows_python.sh`). A reader that
  fails to start is tried again after 10 s, and the tray icon says why. Fixed, found
  spectating an online fun-mode session: a spectator's race has no local player, so a
  search never stopped early, and as the 10 s wait counted from a search's start, while
  one takes about 30 s in the bottle, searches ran back to back. The wait now counts from
  a search's end, and a race the player only watches is remembered: looked at each read
  (which sees the player join) and searched again once a minute. Measured live: one search
  and then 18 looks of about 6 ms in 75 s. The built app ran 60 s against that session and
  quit cleanly. Not yet seen in a race on the Mac.
- 2026-11-04: Windows memory reader (`turbohud/tsu/winmemory.py`), for Windows and for
  TSU inside CrossOver: it opens TSU for reading, lists its memory in the form the
  lookup by name takes, and `connect()` gives `LiveRace` a race reader as the Linux
  probe does. Inside the bottle each read costs about 250 µs, so it reads each 4 KiB
  page once per race read (an online race read with 13 AI: 77 reads instead of 451,
  20 ms instead of 113). Its search pauses after every 1 MiB, so it reads a quarter of
  the time (a search of all the data at once made TSU stutter), and stops at the first
  good hit, from the lowest address up: the race showed after 15 s instead of 110.
  TSU's log is read in the bottle too, so it does not search in menus. Checked live
  in online events with 13 AI; unit tests with fake memory. Not yet used by the app.
- 2026-11-04: macOS live data: the way found. From outside, macOS refuses
  `task_for_pid` on TSU (CrossOver's Wine loader is signed with the hardened runtime);
  only turning off System Integrity Protection or signing CrossOver again would allow
  it. Inside the bottle a Windows program may read TSU (`ReadProcessMemory`), and
  `experiments/bottle_memory_probe.py` (run with
  `sh experiments/run_bottle_memory_probe_mac.sh`) shows it: TSU's memory listed and
  read, about 225 µs a read, TurboHUD's lookup by name unchanged (TS.Services found in
  1.7 s), and a native Mac program reaches one in the bottle over 127.0.0.1 in 78 µs.
  In a race alone the HUD's own race reader works there unchanged: laps, clock,
  position and car read, 17 ms a read (median), so 20 reads a second fit. Not yet
  checked: an online race as a client. Online, hosting with 13 AI, the search found
  the race in 4.1 s and all 14 players read, but a read took 113 ms: 451 small reads
  on only 72 pages of 4 KiB, so a cache of the pages each read touches is needed
  (about 18 ms expected).
- 2026-11-03: Long races (asked by the user: an hour or more). Each frame rebuilt
  every driver's whole list of passed checkpoints about 70 times (for the order, the
  gaps and the blue flag), and that list grows by a lap's checkpoints every lap: with
  17 drivers it took 7 ms a frame after an hour and 15 ms after two, still growing.
  Now it is worked out once per read and kept: 0.8 ms a frame after an hour, 1.7 ms
  after two, measured with made-up races. The rest does not grow with the race: the
  game's finished laps are read once, the track map keeps at most a lap of each car's
  path, the radar only its last moments.
- 2026-11-03: Fixed: every section stuttered once the lap times list was on
  (seen by the user in an online race; TurboHUD averaged 96 % of a core). Every
  section was drawn again 20 times a second, changed or not, and each text's dark
  outline was stroked anew each time: the list's 50 texts took 17 ms a frame. Now a
  section is drawn again only when its content changed, and each text's outline is
  kept as a shape to fill (about five times quicker): 8 ms in the worst frame, when
  all 17 running laps change at once. Measured offscreen; not yet in a race.
- 2026-11-03: Fixed: the player list put a lapped car that finished right after
  the winner second (seen by the user in an online race with 17 drivers: last, shown
  second). Finished drivers were ordered by finish time alone; once the winner is in,
  a lapped car finishes at its next crossing, before the cars on the lead lap come in.
  Now everyone is ordered by how far they got (a finish counts as the next lap's start
  line), then by who got there first. The track map's leader and the cars ahead and
  behind use the same order.
- 2026-11-03: Lap times list (Linux), asked for by the user. A new "Lap times"
  section beside the player list: a heading, then every driver in race order (up to
  16; with more, the leader and those around you) with flag and name, their best lap
  and the running time of their current lap ("Fin" once finished). The race's fastest
  lap is green, your name in the highlight colour. Lap times come from each driver's
  start-line passes, as for your own laps. Rows can now have a middle column, lined up
  just before the right one. Tested with unit tests and offscreen drawing; not yet
  seen in a race.
- 2026-11-03: Code layout notes brought up to date: docs/STACK.md lists the modules
  as they are now (it showed the first skeleton of 2026-10-24), docs/HOW_IT_WORKS.md
  names the command socket (turbohud/control.py), and experiments/README.md says the
  Steam launch option runs `tsu_memory_probe.py` from there.
- 2026-11-03: Outdated notes fixed. README: the intro lists what the Linux HUD shows
  now (it still called fuel, speed and a minimap planned), and "Live lap times on
  Linux" points to the sections under Use. docs/STACK.md: TSU's native Linux build
  (not Proton), how the Linux overlay was built, local builds instead of GitHub
  Actions, the `.tar.gz` until an AppImage. docs/HOW_IT_WORKS.md: dated 2026-11-03,
  and its online section explains the replay recorder's positions.
- 2026-11-03: The user confirmed in a race that the learnt track map and the
  settled worked-out positions seem to work.
- 2026-11-03: Worked-out positions (online, race not recorded) settle onto the road.
  They started each car at the middle of the checkpoint line it passed, which on some
  tracks lies far off the road. Now a car followed from line to line goes on from where
  its worked-out place meets the new line (keeping where across the road it is): the
  error shrinks at every line and in every bend, so it settles within about a lap. Cars
  followed for a whole lap teach each line an anchor (where cars cross it), where a car
  seen for the first time starts. Checked live by hiding the real positions in the AI
  event: median 1.8 units from the real place after about 45 s (90 % within 3.4),
  against 7 (and 15) the old way. The delta and gaps use these when recording is off.
- 2026-11-03: Track map learnt from where the cars drive. In an AI event the map's
  track did not match where the dots went (seen by the user): on that track the
  checkpoint lines are long (up to 300 units) and set off to one side, so a line through
  their middles lay up to 67 units from the road. Now TurboHUD records each car's path
  (real positions only, not in the pits, starting afresh after a jump) and, once any car
  has driven a whole lap, that lap is the track; before that the longest stretch driven
  so far shows. The start mark is where that lap crosses line 0. A learnt track is saved
  in `~/.config/TurboHUD/tracks/` (named from its checkpoint lines), so the next race
  there has its map at once. Checked live on a 63-checkpoint track in the AI event:
  learnt within about a lap, cars 2.3 units from the line on average, 12 at most
  (about the road's width). Dots outside the learnt track (a road from the grid) stay
  inside the map's square.
- 2026-11-03: Track map: your own marker covered cars at the same spot (seen by the
  user in a race, where the map otherwise works). It is now a white ring, open in the
  middle and drawn on top, so a car under it still shows; all dots are a little smaller
  (2.6 % of the map instead of 3.4 %).
- 2026-11-03: Track map (Linux). A new "Track map" section (240 x 240 at first, at
  the right edge of the main screen half way down; square, resizable in move mode, with
  the Centre buttons): the track seen from above, drawn from the checkpoint lines
  TurboHUD already reads (their middles, smoothed; lines at the same spot or in two
  pieces count as one; a loop is closed, a point-to-point track is not), with a white
  start line. No track file or editor export is needed, so it works on every track,
  online too. Dots: you (a white ring), the race leader (gold), the next car ahead
  (red) and the next car behind (green) in the player list's steady order, so the dots
  change over cleanly when you pass; a leader right ahead gets a red ring. Smaller
  bluish dots for backmarkers (more than half a lap behind in the race but ahead on the
  road) between you and the next car ahead, or within half a lap when you lead; a
  backmarker is never the "next car behind". Cars in the pits are dimmed. "Other cars
  on the track map" (tray menu and move-mode panel, saved as map_others, off by
  default) adds the rest as faint grey dots. Logic in turbohud/core/trackmap.py.
  Tested with unit tests and offscreen drawing; not yet seen in a race.
- 2026-11-02: The user confirmed in a race that the "drafts you" colour works.
- 2026-11-02: "<name> drafts you" changes colour with the strength of that car's
  slipstream from the local player (the closer behind, the stronger): from the draft's
  cyan through blue, violet and magenta to red (hud.blend goes round the colour wheel,
  as a straight mix turns grey halfway). Rows can now have a colour of their own
  ('#rrggbb') besides the theme's names.
- 2026-11-02: Linux commands and other desktops. `run_turbohud.sh --toggle` / `--move` /
  `--lock` / `--settings` / `--quit` tell the running TurboHUD what to do through a
  socket in the user's private runtime folder (turbohud/control.py, no Qt: answers in
  34 to 75 ms, tested end to end); a second start opens no second copy but switches the
  running one to move mode. The player can bind a command to a key in the desktop's own
  settings (README shows a Hyprland line); TurboHUD changes none. The move-mode panel
  mentions --toggle where there are no shortcuts. On Wayland desktops other than
  Hyprland (KDE, GNOME) TurboHUD now runs through XWayland, where staying on top works
  (not yet tried there; TURBOHUD_PLATFORM=wayland keeps Wayland). Hyprland unchanged.
- 2026-11-02: Open questions answered. Car size measured in an online race with 13 AI
  cars (Tatuus FA01, 630 reads of real positions): cars in line no closer than about
  4.0 centre to centre, side by side about 1.3 to 1.4; the radar now uses 4.0 x 1.4
  (was a guess of 4.5 x 2.0; `size` in CarPhysicsProperties is 4 bytes, not the size).
  Probe tested with a stand-in game: killed hard (SIGKILL, like a crash) the game keeps
  running (it goes to the system's process manager), TurboHUD then shows "waiting";
  stopped politely (SIGTERM, like Steam's Stop) it passes the stop on and the game ends.
  Fixed: stopped before the game was found, the probe looked on for up to 3 minutes;
  now it quits as soon as the program it started has ended.
- 2026-11-02: The user tested the draft extras (cones, event line, lap share, who
  drafts you) and the settings window (colours, Smaller/Bigger, saved): all seems to
  work.
- 2026-11-02: Settings window (tray menu "Settings…", or the move-mode panel's
  button): swatches for the text, highlight and outline colours, applied at once and
  saved; "Smaller" / "Bigger" resize every section by 10 % from its top-left corner;
  "Reset colours". Swatches instead of a colour dialog, which would be one more window
  for Hyprland to place. Tested offscreen; not yet on the desktop.
- 2026-11-02: Draft extras. The radar draws the slipstream behind each car ahead (the
  event's reach and angle: maxDraftingDistance, maxDraftingAngle), brighter with a cyan
  outline on the car when the local car is in it. The draft section shows, below the
  meter, the event's drafting for the first 20 s of the race clock ("Max -10% drag
  -80% downforce reach 30 20°"), then "Last lap 23% in a slipstream" (race time with a
  draft of 5 % or more), and in yellow who drafts the local player ("<name> drafts you
  45%": a car behind within the reach and angle, from its own drag multiplier). Checked
  live as a client: all 14 cars' drag multipliers read (several drafting), settings
  read; not yet seen in the HUD.
- 2026-11-02: Code formatted with Ruff throughout (16 files) and the remaining lint
  findings fixed: f-strings in the privacy check, pairwise and ClassVar in tests, the
  probe's two catch-all handlers marked as intended. No change in behaviour; all tests
  pass, the privacy check runs as before. `ruff check .` and `ruff format --check .`
  now pass.
- 2026-11-02: Notes brought up to date: RESUME's current state and next steps, and the
  backlog (Windows overlay and live data, macOS, builds and release, Linux shortcuts,
  more features); fuel, speed, guest races and the rest are done.
- 2026-11-02: The user believes the radar works as an online client too (not checked
  in detail: car places, cars ahead).
- 2026-11-02: Confirmed by the user in races: PIT over the whole pit area, health
  (number, colours, bar), the HUD staying after the finish until the race is over, and
  move mode (groups, centring, saved after a restart). Still to see: the radar as an
  online client (car places, cars ahead).
- 2026-11-02: The user confirmed the draft section works in an online race (meter and
  downforce warning).
- 2026-11-02: Draft section (slipstream). "Draft 73%" with a cyan level bar: how strong
  the slipstream is, of the most this event allows, from the car's own multipliers
  (CarStateUpdater.m_draftingViscosityFactor = 1 - speed effect x draft) and the event's
  settings read from memory (EventController.m_eventLogic.m_eventSettings.drafting; that
  server: 10 % speed effect, 80 % downforce reduction, unlike the local
  eventsettings.json of the last hosted event). A yellow "-58% downforce" while the
  slipstream takes 5 % or more (m_draftingDownforceFactor). Checked live: settings read,
  0 % out of the draft; the 73 % / 58 % match values measured while drafting earlier.
  Shown only in events with drafting on.
- 2026-11-02: The radar also reacts to cars ahead. It reacted only to cars behind or
  beside (as first asked), so closing in on a car ahead showed nothing until it was
  level. Now a car ahead counts the same way (nose to tail over the local speed: faint
  at 0.5 s, full from 0.1 s), and the local car sits in the middle of the radar so a
  car 0.5 s ahead at full speed is in view. Before that, checked as an online client:
  real positions in every read, delta steps at most 0.18 s, radar shown once, no
  blinking.
- 2026-11-02: Real car positions as an online client, from the replay recorder. TSU
  records every race; the client's TS.EventRecorder.m_lastQuantizedVehicleStates holds
  each car's last recorded state in player-list order, position as (value - 2**20) /
  1024 (found live with 13 AI: cars crossing checkpoint lines were 0.82 from them on
  average, max 2.8, against 2.1 for the next best scale). All 14 positions read; the
  radar, the delta and the gaps use them (not estimated). Not used when the recorder's
  tick stands still for 1 s (recording off): then the estimate (no radar). Left: the
  delta still jumped up to 0.76 s once in 12 s (median step 0.015 s); maybe the recorder
  stores a car's state only every few ticks. The radar has not been seen as a client.
- 2026-11-02: Checked as an online client (someone else's server, 13 AI): with the
  worked-out positions the delta ran live (138 values in 144 reads over 12 s, lap 2)
  and the gaps changed every read. Added: a live gap while both cars are between the
  same two checkpoints (the one ahead's share of the stretch since its time at the first
  line), which had held still and then jumped about 1 s. Left: jumps of 0.3 to 0.5 s
  right at some checkpoints, maybe because a client's checkpoint times come from the
  server a little late against the local race clock.
- 2026-11-02: Live delta and gaps as an online client. Joining someone else's server
  (or hosting online with only AI) the game keeps no car positions (they stay at (0, 0)),
  so the delta went in checkpoint steps. It does keep each car's velocity, so
  race.DeadReckoning starts a car at the middle of the checkpoint line it passed last, at
  its checkpoint time, and moves it on by its velocity until the next line (about a
  second). The delta, the fuel trend and the player gaps use it; the radar does not
  (where across the track a car is stays unknown). Not yet seen in a race.
- 2026-11-01: docs/HOW_IT_WORKS.md: what TurboHUD shows, its three parts (game,
  probe, overlay), the permission, how the race is found by name, online races, inputs,
  the Hyprland windows, what it does to RAM, CPU and the game (with measurements), the
  files it writes, and its limits.
- 2026-11-01: Online search made light. Measured: in menus and lobbies (no active
  server) TurboHUD searched the game's memory every 10 s for an online race, the probe
  peaking at 58 % of a core and holding 4.4 GB of RAM (peak 5.4 GB) from a new 16 MB
  buffer per chunk that the allocator kept. Now it searches only while TSU's own log
  says an event runs (turbohud/tsu/gamelog.py: last "Event started." after the last
  "Event ended."; the log is only read), and the probe reuses one buffer per connection
  (checked: 16 MB once, flat over repeated searches). The probe change needs TSU to be
  restarted (the probe starts with the game).
- 2026-11-01: Level bars below fuel, tires and health: lit from the left to what is
  left. Fuel red when it will not last to the finish, else (like tires) green, yellow
  under 35 %, red under 15 %; health green, yellow with less downforce, red when slowed.
  Saved section sizes stay, so their text gets a little smaller to make room (resize in
  move mode to taste).
- 2026-11-01: Health is rounded up as in the game: 126 of 500 hit points showed 25 %
  where TSU says 26 % (checked live). The colours keep the exact value.
- 2026-11-01: Live gaps in the player list, like the delta to the best lap. Where the
  cars' positions are known (offline, hotlap, hosted online races with other players),
  the car behind's place between two checkpoints gives the moment the car ahead was
  there (race.live_gap, with the delta's handling of lines written together), and the
  gap is the race clock since then. Without positions (online races with only AI: the
  game is a client) it stays at the last checkpoint both passed. Not yet seen in a race.
- 2026-11-01: The HUD stays after the local player finishes. It used to switch to the
  three finish sections only (laps, best lap, last lap), so the player list and the rest
  went away while others still raced. Now the lap sections show the finish and the rest
  stays until the race is over (the clock stops: lobby); the delta goes, with no lap to
  compare.
- 2026-11-01: Health section and PIT for the whole pit area (Linux). The last online
  event (3 laps, Laguna Seca, 3 players) had fuel, tire wear and collision damage on.
  New "Health" section: TS.VehicleState.hitPoints of maxHitPoints (read live: 497 of
  500), shown in events with damage (CarStateUpdater.m_gradualDamageEnabled); yellow
  "less downforce" and red "slowed" below the game's own limits (1 / the updater's hit
  points to relative health multipliers: 90 % and 75 % in that event, as in its settings).
  The player list's PIT now also shows while a car is anywhere in the pit area
  (VehicleState.inPitArea), not only in the pit box (inPit); not yet seen in the pits.
- 2026-11-01: Blue flag no longer blinks behind a lapper. Seen online: the leader, a
  lap ahead, drove just in front; each time the local player reached the checkpoint it
  had just passed, both were exactly a lap apart in count, which was taken as "behind,
  about to pass" (flag at full) until it passed the next one (17 switches in 15 s). At
  the same count the one who got to the checkpoint first is now ahead; checked live
  afterwards: no flag, no switches.
- 2026-11-01: Radar flicker fixed. On a hosted online race (TSU runs the server: the
  offline path, TS.HostEventController) car positions are read, but the game moves them
  on only about every 0.1 s while TurboHUD reads every 0.05 s; with direction and speed
  taken from the movement, every other read had none and the radar blinked. Now each
  car's velocity and nose direction come from the game (CarStateUpdater.m_oldVelocity3d,
  m_oldForwardDirection; checked online: matches the speedometer), positions are carried
  on along the velocity between updates, and the radar shows at once but stays 0.4 s and
  fades when no car counts any more. Online races with only AI drivers (the game is a
  client there) still have no positions.
- 2026-11-01: Online races (Linux), including ones the player hosts. Checked in a
  self-hosted online race with 13 AI drivers: there TS.Services.m_activeServer is null
  and the game is a client; the race is in a TS.ClientEventController, which no static
  field leads to. The reader now finds it by its class (one probe search, about 1.7 s,
  at most every 10 s while there is no race), keeps it while it lasts and reads on as
  before: lap times, delta, players (names, flags, order), speed, pedals, blue flag all
  read. The car positions stay (0, 0) online, so they count as unknown: the delta falls
  back to checkpoint steps and the radar does not show online yet (positions are only
  in Unity's own transform, still to find). Fuel and tires were empty in that event
  (maybe off there).
- 2026-11-01: Light tint fixes. The speed section's tint now reaches from the throttle
  bar to the brake bar however wide the section is (the brake bar sat outside it), and
  the tint is lighter (black at 16 % instead of 25 %).
- 2026-11-01: Centre buttons for the blue flag and the radar. In the move-mode panel,
  "Centre ↔" centres the section across the screen it is on and "Centre ↕" down it
  (hud.centred); its size stays and its group stays where it is.
- 2026-11-01: The move-mode panel no longer covers sections. It goes near the middle
  of the screen a third down as before, but moves to the nearest spot that covers no
  shown section (hud.free_spot); it had hidden the proximity radar. It can also be
  dragged by its background.
- 2026-11-01: Proximity radar (Linux). A new "Proximity radar" section (160 x 160,
  centred a little below the middle of the main screen at first, shown by default): your
  car in the middle heading up, the other cars around it in their directions. It appears
  when a car is 0.5 s behind (faint, 20 %) and is fully visible from 0.1 s or alongside;
  a car is red when beside or within 0.1 s, yellow when closing in behind, grey ahead.
  Every car's position is read (TS.Vehicle.m_statsNewPosition); direction and speed come
  from the last 0.15 s of positions, and the time gap is the distance from its nose to
  your tail over your speed. Cars more than 8 to the side (another part of the track) or
  in the pits do not count; standing still there is no radar. The car size (4.5 x 2) is
  a guess, and whether the game updates the other cars' positions is not checked yet.
- 2026-11-01: Section groups. In the move-mode panel each section can join group A, B,
  C or D (saved per section); dragging one section of a group moves the others by the
  same amount. TurboHUD looks where the sections are five times a second in move mode
  while groups exist (one hyprctl request for all of them on Hyprland), moves the rest
  with a single move request each, and once the drag stops places them fully again
  (workspace and pin, for a move to another monitor). Logic in hud.GroupMover. Ruff
  installed for the checks in its own tools environment, `.buildtools/ruff-venv`
  (ruff 0.17.3); new findings in the changed files fixed, older ones left.
- 2026-11-01: Light tint option, blue flag outline, steady player list (Linux). "Light
  tint behind the sections" (tray menu and move-mode panel, saved as backdrop, off by
  default): a faint dark box behind each section's text, only as large as the text (the
  pedal bars and the player list's right column included); in move mode the blue move
  tint replaces it. The blue flag now has a darker blue outline. The player list takes
  a new order only once it has lasted 0.3 s (race.Standings), so cars passing each
  other or a checkpoint written late do not make names jump back and forth; the gaps
  stay live.
- 2026-11-01: Blue flag (Linux). A new "Blue flag" section: a navy bar, at the top
  centre of the main screen at first, shown by default and resizable in move mode. It
  appears when a car that is about to lap you (any car, not only the leader) is within
  2 s behind on the track: faint (20 %) at 2 s, fully visible from 0.5 s, gone once the
  car passes. The gap is how much later the car passed the checkpoint it last passed,
  and grows while it does not reach your next one (turbohud/core/race.py blue_flag).
  Not yet checked in a race with other players.
- 2026-11-01: Player list and mph (Linux). New "Players" section: position, flag (as a
  colour emoji where such a font is installed, else the country code), name, PIT, and the
  gap to the local player at the last checkpoint both passed (red ahead, green behind,
  "+1 L" a lap or more apart); with more than 8 players the leader and those around the
  local one. Read per player: m_playerInfo.m_profile (m_name, flag: TS.Flag, mapped to
  ISO codes in turbohud/core/flags.py), m_stats, m_vehicle.m_stateUpdater.inPit. Speed
  in km/h or mph (tray menu and move-mode panel, saved as speed_unit). Not yet checked
  with other players in a race.
- 2026-11-01: The race sections show from the grid on: once the race exists and its
  clock runs (it starts when the grid is set, before the lights). Not while TSU starts,
  in the menus, the lobby or while a race loads (no placeholders, no waiting texts), and
  not while the clock stands (a finished race lingering in the lobby, or a pause). What
  TurboHUD waits for is in the tray icon's tooltip. The local time shows while TSU runs.
- 2026-11-01: First-launch layout: all sections one below the other at the left of the
  largest screen, laid out as on a 1920x1080 screen (40 px from the edge, vertically
  centred, a second column only if they do not fit), none overlapping. Saved places are
  kept as before; a section whose screen is gone moves to the largest screen.
- 2026-11-01: The speed section's pedal bars only show with a speed (not in the menus
  or before TSU runs; in move mode as a sample). On Linux the local time shows once TSU
  is running, from its main menu on.
- 2026-11-01: Fuel balance without blips: the recent laps' fuel use is taken at the
  car's place between two checkpoints, with the live delta's handling of lines passed
  together, same-spot and split lines (shared in LapState.stretch). Replayed over a
  recorded drive: largest jump 0.008 % of the tank (was 0.144 %). New section "Fuel to
  finish": laps of fuel to spare (green, +0.8 laps) or short (red), against the laps
  still to drive by the lap limit or, at the recent lap times, the time limit.
- 2026-11-01: While a session sets up its race (loading, grid), every section shows
  with placeholders ("Race starting..."), so the HUD is in place before the lights go
  out; in the menu only the lap section speaks. Pedal bars follow the controller's
  triggers finely: TSU rounds throttle and brake to thirds (checked in a drive: only 0,
  1/3, 2/3, 1), so TurboHUD also reads the gamepad itself through the Linux joystick
  interface (`turbohud/tsu/controller.py`; with Steam Input the virtual X-Box 360 pad,
  right trigger throttle, left brake; only gamepads, never a keyboard). A bar shows the
  greater of pad and game value, so a keyboard still works.
- 2026-11-01: The speed turns yellow while lifting: no throttle and no brake, above
  5 km/h (coasting).
- 2026-11-01: Pedal bars in the speed section: a throttle bar on its left (lights up
  green) and a brake bar on its right (red), as tall as the section, grey without input,
  filled in part for part pressure. Read from TS.CarControls (CarStateUpdater.m_controls,
  `gas` and `brake`, or the thirds TSU keeps); not yet checked in a drive.
- 2026-11-01: Hiding a section no longer closes its window: it draws nothing and lets
  clicks through, so showing it again needs no new window (Hyprland had opened the new
  one as fullscreen over the fullscreen game, where it could not be placed or pinned).
  As a safety net TurboHUD ends fullscreen for its own windows before placing them.
  New sections are placed only by the sections on the same monitor.
- 2026-11-01: The fuel line also shows how much fuel this lap has saved (+0.18%, green)
  or burnt (-0.12%, red) so far against the recent laps, in % of the tank.
- 2026-11-01: Fuel with one decimal (76.6%), and the laps it lasts in green when the
  current lap uses less fuel than the recent laps did up to the same checkpoint (lifting,
  saving fuel), red when more, white when within 1 % of a lap's use. HUD lines can now
  end in a second colour.
- 2026-11-01: Local time section ('HH:MM', 24 hours), on every system and outside races
  too. Sections new to a player go below the placed ones, or in a new column to their
  right when there is no room below (before, they could fall off the screen and end up
  on another monitor).
- 2026-11-01: Smoother live delta and fuel, tires and speed (Linux). A recorded drive
  showed where the delta jumped (up to 1.5 s): some checkpoints are two lines at the
  same spot or one line split in two pieces with the same time, and TSU writes the second
  one's time only at the next line; some lines are very long. Same-time lines now count
  as one checkpoint, and how far the car is between checkpoints comes from its distance
  to the actual line pieces. Replayed over the drive: largest jump 0.11 s (was 1.46 s),
  95 % of readings within 6 ms of the smooth curve (was 59 ms). New sections: fuel and
  tires left in % with the laps they last (average of the last 3 laps, restarting after
  a pit stop), and speed in km/h. New sections go below the ones already placed.
- 2026-11-01: Section boxes fit their content: a box's height sets the text size, and
  text only shrinks when the box is too narrow for it, so the edge shows the real size.
  Live delta: lines that TSU counts passed together (1 with 0 at the start, 119 with 118)
  now form one stretch, which removes the wrong positive deltas just after the line and
  before the finish; the car is projected onto the path between the lines' middles,
  which also holds in tight bends.
- 2026-11-01: HUD sections. The HUD is now four separate boxes (lap and time left,
  running lap, delta to best, last and best lap), each in its own window, so they can sit
  anywhere on a wide screen. Move mode unlocks them all: drag to place, resize at the
  corner to scale the text; a panel shows or hides each section and locks or quits.
  Each section's place, size and visibility are saved (`sections` in `settings.json`);
  on the first start they stack where the old HUD was. On Hyprland every section and the
  panel are floated and pinned on their own (the panel takes clicks).
- 2026-11-01: Live delta to the best lap. Between checkpoints the delta now moves with
  the car: from its position (`TS.Vehicle.m_statsNewPosition`) and the track's checkpoint
  lines (local player `m_statsUpdater.m_checkpoints`, each line's two ends), TurboHUD
  works out how far the car is from one line to the next and when the best lap was at
  the same place. Reads are much faster: the reader keeps what does not change during a
  race, field lists and checkpoint lines come in batched reads, and the probe no longer
  loads the C library for every read (4 µs instead of about 1.6 ms; takes effect when
  TSU is next started). The race is read and the HUD drawn 20 times a second.
- 2026-11-01: Delta to the best lap (Linux). Under the running lap time the HUD shows how
  far ahead (green, `-0.412 vs best`) or behind (red, `+0.230`) the current lap is
  against the best lap, at the last checkpoint passed (TSU keeps every checkpoint time,
  about 120 a lap, so it updates every second or less). Nothing on the first lap.
- 2026-11-01: TurboHUD stays on top of TSU on Hyprland (Omarchy). On Wayland Qt cannot
  keep a window on top, and Hyprland tiled TurboHUD like any window. Now TurboHUD asks
  Hyprland at runtime, for its own window only, to float, place and pin it, give it no
  keyboard focus, frame, shadow or blur, and hands the focus back
  (`turbohud/overlay/hyprland.py`; Lua commands on Hyprland 0.55+, classic ones before).
  No Hyprland or Omarchy configuration is read or changed. Switching move mode no longer
  re-creates the window, move mode no longer ends when the mouse moves, and the moved
  position is saved (only Hyprland knows it on Wayland). Checked on Hyprland 0.56 over a
  fullscreen test window; not yet over TSU itself.
- 2026-11-01: Live lap times in the overlay (Linux). With TSU started from Steam through
  the memory probe, the HUD shows the lap (3/13) and time left, the running lap time,
  and the last and best lap; at the finish, the best lap. Before that it says what it is
  waiting for. Reading runs in a background thread (`turbohud/tsu/client.py`), so the
  overlay never waits for the game; the logic is in `turbohud/core/il2cpp.py` and
  `turbohud/core/race.py`. The probe moved into the app (`turbohud/tsu/probe.py`);
  `experiments/tsu_memory_probe.py` only starts it, so the Steam launch option is
  unchanged. Windows and macOS keep the session clock.
- 2026-11-01: Live lap data from TSU's memory, found by name at every start
  (`experiments/tsu_lap_reader.py`): race clock, time left, lap count, current, last and
  best lap, through the game's own type information, with no stored addresses. Works
  live on Omarchy Linux while hosting alone; the lap times match the game's exactly.
- 2026-11-01: Memory probe for Linux (`experiments/tsu_memory_probe.py`). Steam starts
  TSU through it, so it may read TSU's memory and nothing else's, with no sudo, setcap or
  system change. It checks one read of the game's code and logs the result to
  `~/.config/TurboHUD/memory_probe.log`. Self-test passes on Omarchy; not yet tried with
  TSU.
- 2026-11-01: Renamed TurboKit to TurboHUD (package `turbohud/`, `launch_turbohud.py`,
  `run_turbohud.sh` / `.cmd`, settings folder `TurboHUD`). The project is now local only:
  nothing is pushed to GitHub (the remote's push URL is disabled), changes are approved by
  a local merge, and the folder will be shared over the local network later. The icon
  image still reads "TurboKit" and needs a new version.
- 2026-10-24: HUD text and app icon. The move-mode hint now sits on its own two lines
  above the Lock and Close buttons, and the box's minimum size grows with the theme's
  scale so nothing overlaps. Text outlines are filled by winding and merged, which fixes
  letters built from overlapping parts (a hole in "+", the broken-looking "4" on Linux);
  Linux prefers a plain sans-serif font. The TSU TurboHUD image is the app, window and
  tray icon (Pillow converts it for Windows and macOS builds). Checked by hand on the Mac
  and on Omarchy Linux.
- 2026-10-24: App skeleton and bundled builds. `turbohud/` holds the overlay (locked and
  move mode, shortcuts, tray icon, saved placement and theme) with a session clock as the
  first HUD. `tools/build_app.py` builds a ready-to-run app with PyInstaller (Mac: 27 MB
  ZIP); GitHub Actions builds and smoke-tests Windows, macOS and Linux. `README.md`
  explains install, first start (step by step per system) and use. Tested by hand on the
  Mac. On Omarchy Linux it runs but does not stay on top of TSU (backlog).
- 2026-10-24: Qt overlay probe tested over TSU on the Mac, in Fullscreen with and
  without Fullscreen Exclusive: the HUD shows, text is crisp, clicks pass through,
  shortcuts and move mode work, and the game does not stutter. Qt is confirmed for the
  Mac overlay; Windows is next.
- 2026-10-23: Qt overlay probe (`experiments/qt_overlay_probe.py`) on the chosen stack:
  a test HUD (outlined text, clock, bar, small map) in a transparent, click-through Qt
  window with move mode and the shortcuts, raised above Fullscreen on the Mac through
  ctypes. Runners set up the pinned PySide6 in `.buildtools/qt-venv`. Starts on the Mac;
  not yet tested over TSU.
- 2026-10-23: Stack chosen (`docs/STACK.md`): Python with Qt (PySide6), shipped as a
  ready-to-run app for Windows, macOS and Linux, so players install nothing else. Chosen
  for good-looking, customisable HUD graphics drawn once for all systems. Linux limits
  (Wayland, Steam Deck) noted.
- 2026-10-23: Native Mac overlay probe (`experiments/mac_overlay_probe.py`). A plain Mac
  program outside CrossOver, at a window level above full-screen windows. It shows over
  TSU in Fullscreen, lets clicks through, and has the same shortcuts and move mode, with
  no permission needed. The Mac overlay for Fullscreen must therefore be native.
- 2026-10-23: Overlay probe. A test overlay for TSU, with a launcher that runs it in the
  CrossOver bottle using a portable Windows Python. On the Mac it works over TSU except in
  TSU's Fullscreen mode, where no window from inside CrossOver can show.
