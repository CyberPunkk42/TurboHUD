# Backlog

Open work, most valuable first, a few lines each. The numbers stay as they are (the changelog
refers to them). What was done and found is in `docs/CHANGELOG.md`; the race measurements in
`experiments/README.md`; what to try next in `RESUME.md`. A finished item leaves this file.

## 1. Windows: Fullscreen Exclusive and whole races
Built and used since 2026-11-11: live data through the Rust reader beside TSU (Python where it is
missing), the overlay over TSU's Fullscreen without Exclusive (2026-11-16), shortcuts (Ctrl+Shift+F12
where AMD Software has Ctrl+Shift+L), Custom races, one tint per group (off by default). Still to see:
- The overlay over Fullscreen Exclusive, and windowed (the app, `experiments/run_qt_overlay_probe.cmd`).
  Exclusive may not work; an overlay that injects into the game is out of scope.
- A whole race offline and hosting; a Single Player event; stutter during the search at an online
  race's start (4 threads, about 6 s).
- The layout list there: presets, groups, Undo, the design screen, the Layouts page, Ctrl+Shift+0 to 9.
- One tint per group over TSU; if right, on by default there (`group_tint_default`).

## 1b. CrossOver: all of TurboHUD inside the bottle (a trial)
Asked for by the user (2026-11-09): the Windows build inside TSU's bottle instead of the Mac app with a
reader there. At best a second mode: a window from inside CrossOver never shows over TSU's Fullscreen
(tested 2026-10-23; it does windowed and with Fullscreen off).
- Would gain: one app for Windows and the Mac, no looking for CrossOver and the bottle, no pipe. Not faster reads (the Wine server either way).
- Would cost: no overlay over Fullscreen; frames (each Wine window is still a Mac window, so it needs the
  one-window canvas); more load on the Wine server TSU uses; soft text on Retina unless the player turns
  on CrossOver's High Resolution Mode (never TurboHUD's choice); Qt 6 under Wine unproven; installing into
  the bottle; harder to rule TurboHUD out when TSU freezes on quitting.
- Plan, cheapest first: (1) `experiments/qt_overlay_probe.py` in the bottle with PySide6 in a copy of
  `.buildtools/win-python`, TSU windowed: visible, click-through, shortcuts, crisp text, tray, FPS with the
  Metal HUD; stop if Qt fails. (2) TSU windowed: the native app against the probe, as many windows and as
  one. (3) Only then the real app in the bottle as an option. (4) Decide from the numbers.
- Rules: nothing in the bottle's settings, the game's folders or the system is changed; PySide6 and the
  probe stay in `.buildtools/` and `experiments/`.

## 1c. One window on Linux: measure first
Run `experiments/window_count_probe.py` over TSU in a race on Hyprland and note the FPS of each phase (and
the compositor's load if it can be had). If one window wins there, turn on the canvas on Linux (`one_window`
in the Native) and the Mac's group tint comes with it; else a window per group as on Windows (item 3b).
Windows was measured on 2026-11-16: a window per section stays there.

## 2. macOS: the one-window HUD, and what is left of live data
Live data works in CrossOver (the Rust reader in the bottle; races offline, online, Fullscreen and
spectating confirmed by the user on 2026-11-08). Left:
- The one-window HUD showed no FPS gain on 2026-11-10. To tell: one race with the Metal HUD, a minute
  each of TurboHUD closed, every section, the same with `TURBOHUD_ONE_WINDOW=0 sh run_turbohud.sh`, one
  section in each, and closed again. Then keep it, make it only as large as its sections, or go back.
- Race reads: 31 to 49 reads of the game, 16 to 22 ms a read; what is left is the price of a call, so
  fewer pages would be next.
- The search from the last race in another session and as a spectator; joining as a driver from
  spectating; stutter in an online event's first seconds while the reader searches (half of the time).
- On Windows the Steam Controller's View and Menu have each other's names (`tsu/steampad.py`, bits 6 and 14; seen on the
  Mac beside SDL's, 2026-12-20). Swapping them changes which button a saved one means. To check on Windows first.
- On Windows a controller only Steam Input makes Xbox-style is not seen, but for Valve's.
- TSU froze on quitting twice with TurboHUD quit first; no cause known (`experiments/README.md`). The
  user notes at each quit whether it froze and whether TurboHUD ran.

## 3. Layout: what is left to check
Checked by hand on the Mac (2026-11-05 and later). Still to try:
- Linux: `--preset`, moving and resizing through Hyprland (followers sized when a resize ends), Undo; the
  move-mode panel's 13 px text over TSU.
- Windows: see item 1.
- The Mac: the move-mode panel on a small laptop screen (it scrolls); the grid letting clicks through
  (beneath the sections since `fix/grid-beneath-sections`; on Windows still to see); the Options submenu in the menu bar (and Windows' tray); the
  save and open windows above TurboHUD. Resizing by hand (the tester, 2026-12-07: most sections snapped back; the
  Standings and Nearby cars fixed for races on every system): a Mac log of resizes, now logged, to find the rest.
- Named layouts and one per kind of event: the panel's Layouts page, typing
  a name there (focus on Hyprland), Ctrl+Shift+6 to 0 on each system, the two controller buttons on the Mac and Linux, and each kind in TSU (a recording,
  hotlapping, a race, an arena event; the log says `event type:` and `a ... began`).
- The place label in move mode (2026-11-16): by hand on the Mac and Hyprland; on the design screen it
  gives the designed size's numbers; none after a preset, Undo or Redo.
- The design screen opening on this screen's size at 100%; the Move mode grid switch off.

## 3b. One tint per group on Linux
Done on the Mac (2026-11-15) and Windows (2026-11-16, off by default there, item 1). Linux waits on item
1c: with one window the Mac's drawing serves; else a Native with `group_tint_windows` and `place_below`.

## 4. Builds and release
- The Mac build for older macOS: `sh tools/get_mac_python.sh`, then
  `.buildtools/mac-build-venv/bin/python tools/build_app.py --version YYYY.MM.DD --smoke` (not yet tried;
  with Homebrew's Python the app needs macOS 27, `--any-macos`). A Developer ID and notarisation would
  remove the Open Anyway step.
- Linux: the `.tar.gz` tried by players on other distros and desktops; an AppImage instead.

## 4b. Free code signing through SignPath Foundation (Windows)
Smart App Control blocks the unsigned TurboHUD with no Run anyway (seen on the Windows PC with
`v2026.12.05.12`), and SmartScreen warns at each new version. No paid certificate (TurboHUD earns
nothing); SignPath Foundation signs open-source projects for free with its own certificate (the
publisher then reads "SignPath Foundation"). Their application needs, as their terms say (check
signpath.org before applying):
- An OSI-approved licence with no commercial restriction: the GPL-3.0; ask whether `NOTICE.md`'s
  section 7 terms (the credit, the name) are fine with them.
- A public, maintained project with releases already out, and no malware or unwanted software.
- Every signed file built in CI from the public source: the release workflow, with their GitHub
  connector, sends the Windows build for signing; never a local build.
- A "Code signing policy" in the README: who commits, reviews and approves releases, and that
  TurboHUD sends no data anywhere (a short privacy note).
- Two-factor sign-in on GitHub and SignPath for everyone in those roles; each signing request
  approved by hand.
Avast's CyberCapture held `turbohud-reader.exe` of v2026.12.26 on a player's PC and ran it by itself in a console (2026-12-26).
Then: the workflow's Windows job signs `TurboHUD.exe` and the reader before zipping; the guides' part
"When Windows warns or blocks" shortened. The Mac (Apple's $99 a year) stays as it is.

## 5. Linux: other desktops
On Hyprland the shortcuts are in its live keymap (still to press them in a race). KDE and GNOME: on top
over the game and clicks going through under XWayland; shortcuts there through the GlobalShortcuts portal.
If XWayland is not enough, the layer-shell extension (KDE, Sway; not GNOME) needs a library outside PySide6.

## 6. Track map: the modes, and checks in races
The map shows only in `TS.RaceEventMode` (regular races; special events expected the same); the arena
modes have none. Still to see in the log's `event type:` line: a special event (if another mode, add it
to `TRACK_MODES` in `turbohud/core/race.py`), King of the Hill or Sumo. `experiments/tsu_race_recorder.py`
records each event's mode: record Sumo, King of the Hill, Soccer, Tag and a special event, for what an
arena HUD could show.
In races: tight hairpins, tracks that cross themselves, point-to-point tracks, the road's width, dots at an
overtake, backmarkers, online as a client; Relearn map; a track with a shortcut on tarmac, and whether
SHORT_LAP (0.985) leaves out a good lap. Later perhaps: an arrow for the direction, the pit lane.

## 7. Replays: check in TSU, then the Mac
Built 2026-11-12: the race under TSU's replay player, the followed driver as "you". Still to see: every
section in a replay, switching drivers, pausing, the end; a recording watched after a race in the same
session, opened from the list and again. On the Mac: whether CrossOver's files get an access time when TSU
opens a recording, and teaching the Rust reader several values a search pass (a replay costs a second pass).

## 8. Race Director mode: tuning
Only while watching (a recording, or spectating live), never while driving; kept light. All parts are built and seen
working by the user: the Battle and Watched driver banners, the Watching layouts, the auto director (Windows and the
Mac). Left: tune them from what the user sees (`BATTLE_*` in `turbohud/core/battle.py`; in `turbohud/core/director.py`
`SHOT_*`, `BATTLE_OVER`, `NO_SWAP`, `POSITION_HELD`, `HOT_GAP`, `HOT_LEAST`, `RECENT`, `FRONT_HOLD`, `HANDS_OFF` and the
finish's `FINISH_*`). The battle limits of 2026-12-11 are not yet seen in TSU, nor the camera keys for spectating and
recordings (`turbohud/core/watch_camera.py`, 2026-12-19). On Linux nothing presses TSU's keys yet.

## 10. TurboHUD's memory grows on Linux and the Mac (found 2026-11-20)
189 to 542 MB in 18 min of racing. Found: the drawn-text images (capped at 64 MB, as meant) and the text
outlines, 512 kept at about 220 KB each (about 114 MB), no longer kept: a race now levels off near 300 MB. Left: Python's
blocks rise slowly (under 1 MB a minute): a session with `TURBOHUD_TRACE_MEMORY=1` says where. Windows levels off near
310 MB (2026-11-28, `experiments/README.md`). The Mac (2026-12-24, there too): 655 MB after 18 minutes of a recording, still
about 2 MB a minute, not in Python's data; low priority unless it passes 1 GB. Left there: an hour or more, and the 620 MB at the start.


## 13. The compass, hidden for now (2026-11-20)
Built and confirmed (north from the sun on 5 tracks), but not offered to players for now (the user's call):
`hud.COMPASS_AVAILABLE = False` leaves it out of RACE_SECTIONS, so no window, panel row or options; places in
the settings and presets are kept. To offer it: set it True, and bring back its guide text (USER_GUIDE.md's
**Compass** section and its two options, QUICK_START.md's line, README.md's lists) from commit `89cacf1`.

## 14. Checks on the Mac and Windows, and rare cases not yet seen (from RESUME.md, 2026-11-20)
Each one's details are in its changelog entry.
- **The Mac and Windows**: the radar on the closest car; TurboHUD's memory in a long race; the Race layout at
  start; the panel's pages (Mac); the place label following a drag and staying above the
  sections (Mac); a replay found in about 5 s (Mac, reader rebuilt); one tint per group (Windows, then on by
  default there).
- **Linux**: the window count probe over TSU on Hyprland (item 1c); the log's slow-frame lines only for real
  hitches (150 ms and more).
- **Small changes to look and window, not confirmed by hand** (from RESUME.md, 2026-12-18; one glance each, the branch
  name finds its changelog entry): `chore/standings-draw-speed`, `feature/banner-text-centred`,
  `feature/car-status-parts`, `feature/cockpit-dial-scale`, `feature/cockpit-ideas`, `feature/cockpit-single-gauges`,
  `feature/draining-bars`, `feature/gear-white-to-red`, `feature/menu-mockup-look`, `feature/menu-themes`,
  `feature/one-window`, `feature/panel-fold`, `feature/section-tint-strength`, `feature/standings-position-arrows`,
  `feature/tint-one-percent`, `feature/ungroup-by-letter`, `fix/borders-off`, `fix/broadcast-pro-clock-label`,
  `fix/broadcast2-details`, `fix/card-scroll`, `fix/class-gap`, `fix/class-gap-fit`, `fix/cockpit-dot-clockwise`,
  `fix/cockpit-tyre-dot`, `fix/design-label-outside-frame`, `fix/gear-centre`, `fix/group-badge-in-list`,
  `fix/group-letter-gap`, `fix/header-strip-centre`, `fix/kept-room-on-preset`, `fix/list-bottom-room`,
  `fix/list-room-more`, `fix/match-group-undo`, `fix/my-laps-before-race`, `fix/nearby-no-own-band`, `fix/panel-size`,
  `fix/preset-hud-style`, `fix/preview-standings-room`, `fix/sections-show-everything`, `fix/sector-bars-stretch`,
  `fix/show-switch-selects-section`, `fix/square-selection-frame`, `fix/standings-head-with-codes`,
  `fix/tint-slider-overlap`, `fix/tyre-letter-centre`, `fix/vehicle-status-items-per-preset`,
  `fix/winner-preview-wording`.
- **Not yet seen**: a Single Player event and Custom races on the Mac and Linux; a replay after a race in the
  same session; the delta bar red on a slow loss; the HUD at once when TSU's log says an event runs; yellow
  flags (`YELLOW_*` in `race.py`); a broken track map mending after a clean lap; a purple sector turning green;
  King of the Hill or Sumo; a track without sector lines (3 even bars); joining as a driver after spectating;
  a race leader banner for a pass undone or at the start (none).

## 15. Later, agreed 2026-12-08 (the user: "we can do later")
- **Replays found late after a fresh TSU start**: with no event in TSU's log yet ("not known"), searches slow to one
  a minute, and an opened recording (`recording_opened`) only brings a search on while the log says no event runs.
  Planned: the replay search's waits and the opened-recording check in the "not known" state too, the wait capped
  at about 20 s (else: only the cap; or a search-now shortcut).

## 16. Session points standings: to see in a real cup
The Session points section and the Standings' Points column are built. To see in a session of several events, online and
hosting: the rows, the green points of the event running, and that the green part goes as the event ends. The tie rule
TSU uses is not known (TurboHUD keeps TSU's rank for equal points).
Arena events are in too (`feature/event-points`), but how TSU adds up their points is only read from its settings' names
(`core/eventpoints.py`): needed is a session of several events with a King of the hill and other arena events, other players in
it, and Session points on (the user, 2026-12-23: much later). Then the log's `points check:` lines say who got other points than worked
out, and its `event ranking:` lines the host's rules; correct the rules by them. Most doubtful: Sumo's ranking (taken as the
battle's), the leading team in a King of the hill, places in Soccer, the points of a team race's winners (not counted at all).
Later perhaps a full list (every driver) as an
option, and Broadcast and Cockpit looks of their own.

## 18. Team and arena events (the user, 2026-12-11, in an online Soccer event)
Sections for team events and arena modes, in this order (after item 16). TSU has (read live in a Soccer event):
`EventSettings.teams` (`teamCount`, `teamPoints`, `teamPaintStrength`), each car's `EventPlayerInfo.m_team` (1, 2),
`TS.TeamInfo` (`team`, `color`), `TS.SoccerLogic` (`m_balls`, `m_goalLines`, `m_goalTeams`) and per-mode stats in
`EventStats` (`soccerStats`, `battleStats`, `tagStats`, `collectorStats`, `hillStats`). Probe one event of each
kind first, as for item 16 (Soccer is done).
1. **Team colours**: done for the Standings, Nearby cars, radar and the names (`feature/team-colours`); the track map
   still has no colour per car.
   Capture the flag: the reader reads who carries a flag and the captures (`feature/ctf-flag-carrier`, a small flag
   over the carrier's name) and the Team score (`feature/ctf-scoreboard`, with the battle points in the Standings);
   the flag alerts, the time left and the Standings' carrier mark are built (`feature/ctf-alerts`). Next, of the samples
   (https://claude.ai/artifact/CK29KZQ61C4WsGCev3uzSV): the feed; then the carriers on the radar, and on a map of the arena.
2. **Team score**: capture the flag done (`feature/ctf-scoreboard`), Soccer too (`feature/soccer-scoreboard`).
   A layout per kind of event is done (`feature/event-mode-layouts`, `feature/layout-per-event`); the Rockets sections too
   (`feature/rockets`), left there: see a limited number fall and rockets to shoot (TSU's demos 11 to 13), front and rear apart; infiltration and
   team deathmatch checked live (the log's `event kind:` line; the other modes were on 2026-12-23: `experiments/README.md`).
3. **Pitch map and Pitch close-up** (Soccer, the ball radar in it): done (`feature/pitch-map`), to be seen online too. Left: the size of
   TSU's ready-made models (ramps, pillars), which are not drawn; a map of the other arenas from the same parts (`core/pitch.py`).
4. **Event status**, one section by mode: Sumo, Deathmatch and Tag are built (`feature/sumo-section`,
   `feature/deathmatch-section`, `feature/tag-section`; teams, rounds, respawning and a Tag passed on not seen live yet); left: items collected (Collector). King of the hill is done (`feature/hill-section`), but for how TSU
   itself counts a team's time (`TS.HillRanking.m_teamRanking`, seen only as null): to compare in one with teams.
- Later: a feed of knock-outs, a warning for a car heading at you
  fast (Sumo, Battle).
- **Soccer, probed 2026-12-11** (`experiments/README.md`, "A Soccer event"): the score, goals and assists per
  player, the goal lines, each car's team and the ball's position (also its height) are all read live.
- **Soccer, a player's ideas** (2026-12-23), after the score, in this order (the map and the ball's speed at a goal
  are built, so is the rumble, `feature/soccer-rumble`, and the calls for
  a hat-trick and extra time on the Soccer score, `feature/soccer-callouts`, and the arrow to a ball out of view, `feature/ball-arrow`): the kickoff, saves and clears are called out too, `feature/soccer-kickoff-saves`; left, off at first: a commentator's lines on the same events.
  No 3-2-1 before the kickoff: TSU's wait differs each time, so it would tell what TSU hides. A hit on the post or crossbar: where the ball
  hits is read (`experiments/README.md`), but no sure one has been seen yet to learn the frame's place. No quick chat: TurboHUD sends nothing.
- No release before the arena modes (Sumo, Tag, Deathmatch ...) have what they need (the user, 2026-12-24).

## 19. Chat (the user, 2026-12-11)
- **A section that shows TSU's chat**, reading only (nothing sent). TSU's metadata names `ChatController`,
  `AddToChatOutput` and `TMP_ChatOutput`, so the messages are in its memory: find where with a probe while someone
  writes. Names in chat are other players': shown on screen only, never logged or written to a file.

## 20. Pit stop: to see in TSU
Built from the game's names; not yet seen in a race with several compounds: does **picked** follow the steering at once;
the names' order (the log's `tires: named`); the countdowns against TSU's own gauges.

## 21. The Turbo style: to see in TSU
Everything from the concepts is built (the pictures are on the owner's Mac, in `samples/turbo-style/`). Left:
- The user compares it with the concepts in TSU, on each system (`RESUME.md`, To try next).

## 23. Names above the cars: what is left
Built on 2026-12-20 for Windows (`core/carnames.py`), seen working there that day. The Mac built on 2026-12-21
(`overlay/name_canvas.py`). With `fix/mac-names-smooth` (merged 2026-12-21 as it stood) much smoother (Core Animation layers, the reader
a read a car), and gone after a race; but the user still sees flicker, in groups of 2 or 3 cars and far away, also uncrowded.
A trace (`TURBOHUD_TRACE_NAMES`) showed the reads smooth and the places put continuous, so what is left is how it looks
against TSU's picture. A trace from camera 3 (2026-12-21,
replayed with `experiments/names_trace_replay.py`) found most of it at the picture's edges (names popping in and out there) and
some in the lines; since `fix/names-stacking-test` names fade near the edges and only the nearest 3 go up. To see in TSU, on
the Mac and Windows; if some is left: a new trace and the replay (8.5 names a minute still come back soon, half seen or more).
Else: read the last trace (the scratchpad of that session is gone: take a new one); compare with TSU's
own frames (read 15 to 32 ms apart, so the cars may stutter while the names glide: try names stepping with the reads, no
going on between them); and ask what the flicker looks like in a group. Then Linux (another build of Unity, its own offsets).

## 24. The Standings black for some seconds (2026-12-27)
Seen once by the user on the last lap of a race on Windows, the Standings in Turbo; cause not known (`docs/CHANGELOG.md`). If it comes again: the log
from right after, for `an error nobody caught` or `Qt:` lines.

## 25. Easier for first-time users (2026-12-27, to go on with later)
Players told the user that the menu is a lot at once and hard to learn: 41 sections and 8 pages from the first start. Proposed, in this
order; nothing is built or decided. First step: pictures of 1 and 2 for the user to choose from.
1. **First-start setup**: three questions with pictures: what you mostly do (race, watch, arena), which look, how much to show
   (Essential, Standard, Everything). It makes the layouts from the answers; can be run again later.
2. **Simple and Advanced menu**: Simple has only the sections' switches, the look, the size and Lock HUD. New users start in it;
   those with settings already stay in Advanced.
3. **Click a section to change it**: in move mode a small bar beside it: hide, size, style, and More for its card.
4. **Search**: type "camera" or "fuel" to come to the option.
5. **Camera options in one place**: the Auto director and the camera keys under one switch, "Let TurboHUD control the camera". The user
   turned the Auto director off and the Recording camera's key was still pressed.

## Nice to have (ideas, not planned)
Ideas talked over and left for later; none is being worked on. Take one up only when the user asks.
- **Championship standings typed in, over several weeks** (a player, 2026-12-11, beside item 16): a file of each
  driver's points so far and a points table, shown with item 16's section and added to live. Left for later (the
  user): the drivers and kinds of event change week to week, names change, every league counts its own way, and
  someone must keep the file. First see whether TSU's own saved session standings do it (`standings.json`,
  `HostSessionController.m_loadedSessionStats`, its session screen's load button): then item 16 covers it.
- **The TSURA logo in Broadcast Pro** (2026-12-10): the style shipped with no logo (none of its sections
  has a place for one). Adding the supplied picture as an asset needs the owner's word that it may go in the
  public repository and its downloads, and where it would show (a banner's block, a header).
- **More of the Cockpit ideas** (the user's pictures, 2026-12-09, left out of `feature/cockpit-ideas`): a
  column of places gained or lost since the start in the Standings, each driver's sector bars while hotlapping,
  and an RPM number on the gearbox card (TSU gives only the engine's pitch, no RPM).
- **A key picker for TurboHUD's shortcuts** (asked about Ctrl+Shift+S): left out on 2026-12-08 as too much for
  what it gives (a key table per system, re-registering, the key names shown everywhere, Hyprland's keymap). A
  key of one's own runs the command line instead (User Guide section 7), on Windows too since then.
- **The overtaking row sliding into place** (a player, 2026-12-07, beside the arrows built then): the row
  scaling up briefly and sliding to its new place. Left for later: every pass would move two rows, against the
  steady Standings, and each HUD style draws its rows, badges and class strips its own way.
- **Click a name in the Standings to watch that driver** (the user, 2026-12-06): while spectating, a click on a
  driver turns TSU's camera to them with the auto director's presses (`core.director`: Down/Up go one place
  down/up the race order). Needs the Standings to take clicks while spectating (locked sections let the mouse
  through to TSU today) and the row under the pointer (`hud.first_rows` and the window's row bands).
- **The `sun:` log line without the location** (`location not read (Bad address)` at every event): the compass
  does not use it.
- **Offered earlier, not taken up:** the Mac's one-window canvas only as large as its sections; the
  one-window canvas on Linux (item 1c decides); sector times as numbers; a blue flag for the leader only;
  the settings window remembering where it was dragged; fixed slots for other numbers (fuel and tires move
  by a digit going from 100 to 99%).
- **The delta against TSU's ghost:** the bar compares with the best lap of the race, not the ghost, so it
  seemed late against the tester's ghost. To follow the ghost: record a race against one with
  `experiments/tsu_race_recorder.py`, then read `EventPlayer.m_comparedTimes` /
  `m_ghostRecordingPlayerToCompareWith`.

