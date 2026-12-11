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
- The layout list there: presets, groups, Undo, the design screen, the Layouts window, Ctrl+Shift+1 to 5.
- One tint per group over TSU; if right, on by default there (`group_tint_default`).

## 1b. CrossOver: all of TurboHUD inside the bottle (a trial)
Asked for by the user (2026-11-09): the Windows build inside TSU's bottle instead of the Mac app with a
reader there. At best a second mode: a window from inside CrossOver never shows over TSU's Fullscreen
(tested 2026-10-23; it does windowed and with Fullscreen off).
- Would gain: one app for Windows and the Mac, no looking for CrossOver and the bottle, no pipe;
  perhaps the pad's real throttle and brake through XInput. Not faster reads (the Wine server either way).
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
- Throttle, brake and steering move in TSU's thirds on the Mac (the controller is read on Windows and Linux
  only); on Windows a controller only Steam Input makes Xbox-style is not seen either.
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
- Named presets and a preset per kind of event (2026-11-15): the panel's Layouts page, typing
  a name there (focus on Hyprland), Ctrl+Shift+4 and 5 on each system, and each kind in TSU (a recording,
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

## 8. Race Director mode (agreed 2026-11-16, next once the user says go)
Only while watching (a recording, or spectating live), never while driving; inside TurboHUD, kept light.
Built: (1) the battle warning (`turbohud/core/battle.py`), to see in a replay and spectating and tune
(`BATTLE_*`); (2) the watched driver's banner in a replay (`turbohud/core/watched.py`), to see; (3) the
banner while spectating, from the camera TSU's cockpit view is read from (`spectated_driver`): not yet seen
live, the log says whether it reads; (4) a Spectating kind of event for the presets (Layouts > Load by
itself), to see. All seen working by the user in replays and spectating (2026-11-28). (5) The auto director
(`turbohud/core/director.py`, 2026-12-06): the camera turned to the battles with TSU's keys, while
spectating or in a replay; tried in AI races and a multi-class replay (builds .96-.105); on the Mac too since
2026-12-07, seen working there (2026-12-10). What is left: tune the parts (`SHOT_*`, `BATTLE_OVER`, `BATTLE_MOST`, `POSITION_HELD`,
`HOT_GAP`, `HOT_LEAST`, `FIGHT_GAP`, `RECENT`, `FRONT_HOLD`, `HANDS_OFF`, the finish's `FINISH_*`) from what the user sees; the Tint strength slider logs every step.

## 10. TurboHUD's memory grows on Linux (found 2026-11-20)
189 to 542 MB in 18 min of racing. Found: the drawn-text images (capped at 64 MB, as meant) and the text
outlines, 512 kept at about 220 KB each (about 114 MB), no longer kept: a race now levels off near 300 MB. Left: Python's
blocks rise slowly (under 1 MB a minute): a session with `TURBOHUD_TRACE_MEMORY=1` says where. Windows levels off near
310 MB (2026-11-28, `experiments/README.md`); left: the Mac in a long race.


## 13. The compass, hidden for now (2026-11-20)
Built and confirmed (north from the sun on 5 tracks), but not offered to players for now (the user's call):
`hud.COMPASS_AVAILABLE = False` leaves it out of RACE_SECTIONS, so no window, panel row or options; places in
the settings and presets are kept. To offer it: set it True, and bring back its guide text (USER_GUIDE.md's
**Compass** section and its two options, QUICK_START.md's line, README.md's lists) from commit `89cacf1`.

## 14. Checks on the Mac and Windows, and rare cases not yet seen (from RESUME.md, 2026-11-20)
Each one's details are in its changelog entry.
- **The Mac and Windows**: the radar on the closest car; TurboHUD's memory in a long race; the Race preset at
  start; the panel's pages (Mac); the place label following a drag and staying above the
  sections (Mac); a replay found in about 5 s (Mac, reader rebuilt); one tint per group (Windows, then on by
  default there).
- **Linux**: the window count probe over TSU on Hyprland (item 1c); the log's slow-frame lines only for real
  hitches (150 ms and more).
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

## 16. Session points standings (a player's wish, 2026-12-11)
- **Where a driver stands in the session's points, live**: in a TSU session of several events (the Sunday cup), a
  section laid out like Nearby cars (the leader, the drivers just above and below you in points, you), each with
  their points and the gap to you, as if the event ended now (points so far plus what each place would earn);
  Broadcast first. TSU keeps it all (its metadata, 2026-12-11): `TS.SessionStats` (`m_totalEventCount`,
  `m_finishedEventsCount`, `m_playerStats`), `TS.PlayerSessionStats` (`m_totalPoints`, `m_rank`, `m_previousRank`,
  points per event) and the points table `TS.EventPoints` (`position1` to `position20`, `pointsForFastestLap`).
- Probed 2026-12-11 hosting and as a client (`experiments/README.md`): both have the session filled in, rows in
  standings order, each row matched to a car, totals that change only at each event's end (so the live points are
  counted from the running order). The points table is the host's own and can change from event to event (seen
  3-2-1 and a top-10 table in turn): read the current event's table every time, never assume one. The fastest-lap
  bonus went only to a driver who scored. Ranks of equal totals: TSU's own (its tie rule is not known).
- Next: build the section (Broadcast first), reading TSU's totals and ranks, plus the live points by the running
  order and the current table.

## 17. Radar band (the user, 2026-12-11, in an online race)
- **The Cockpit radar's yellow band comes and goes**: it showed a horizontal stripe and dropped it as the cars
  stood at an angle. Likely `race.radar_side_blips`: any car over 0.84 units aside (along your heading) within
  0.5 s gets a band, so a car slightly off behind or ahead does, and in corners it crosses that line or its gap
  stops counting. To check with a clip; a fix would band only a car overlapping your length, held a moment.

## 18. Team and arena events (the user, 2026-12-11, in an online Soccer event)
Sections for team events and arena modes, in this order (after item 16). TSU has (read live in a Soccer event):
`EventSettings.teams` (`teamCount`, `teamPoints`, `teamPaintStrength`), each car's `EventPlayerInfo.m_team` (1, 2),
`TS.TeamInfo` (`team`, `color`), `TS.SoccerLogic` (`m_balls`, `m_goalLines`, `m_goalTeams`) and per-mode stats in
`EventStats` (`soccerStats`, `battleStats`, `tagStats`, `collectorStats`, `hillStats`). Probe one event of each
kind first, as for item 16: so far only field names are known.
1. **Team colours**: Standings, Nearby cars, radar and track map in TSU's own team colours, only in team events.
2. **Team score**: a score bug, each team's name in its colour and its score ("RED 2 - 1 BLUE"), and the time left;
   in Soccer a scoreboard as on TV (the user, 2026-12-11): each goal's scorer and minute under their team (and the
   assist). TSU keeps only totals per player and the last goal's time, so TurboHUD makes the list: when
   `m_lastGoalTime` changes, the player whose `m_goals` rose scored (`m_assists`: the assist), at that time less
   `m_startTime`. Goals before TurboHUD saw the match are in the score only.
3. **Ball radar** (Soccer): where the ball is from you, an arrow at the edge when off it, and its distance.
4. **Event status**, one section by mode: lives or hits left and who is still in (Battle, Sumo), who is "it" and
   your time as it (Tag), who holds the hill and for how long (King of the Hill), items collected (Collector).
- Later: a team roster (players under their team, with goals, hits or points), a goal banner ("GOAL! name", the
  new score), an arena map with the goals and the ball, a feed of knock-outs, a warning for a car heading at you
  fast (Sumo, Battle).
- **Soccer, probed 2026-12-11** (spectating online; a scratch probe, numbers only): the live event is the
  `TS.ClientEventController` whose `TS.SoccerLogic` has its ball (an old event's controller lingers). The score is in
  the session's `m_eventStats.soccerStats` (`TS.SoccerStats`: `m_maxGoals`, `m_startTime`, `m_lastGoalTime`, regular
  and extra time; `m_ranking.m_entries` per player: `m_team`, `m_goals`, `m_assists`, `m_points`; `m_teamRanking`:
  `m_totalGoalsScored` and goals for and against per team). The rules in `SoccerSettings` (10 min, 5 extra, first to
  5, 3 points a goal, 1 an assist, `ballCount`). The goals are `m_goalLines` (two `TS.Checkpoint` lines, 20 units at
  z +82 and -82) with `m_goalTeams`. Each car's team: `EventPlayerInfo.m_team`. The ball (`TS.SoccerBall`): its
  `m_lastPosition` stays 0 as a client; `m_biggestCollisionPosition` is where a car last hit it. **Its position**
  (confirmed 2026-12-11, playing online): the recorder's `m_lastQuantizedObjectStates[0]`
  (`TS.QuantizedDynamicObjectState`: `m_positionX/Y/Z` at 0x10, as cars' `(v - 2**20) / 1024`, and velocity),
  following the ball all the time and matching its collision point within a few units at each touch; at the goal
  (23:08:08) it stood at z 85.3, past the goal line at 82.3, as `m_lastGoalTime` changed and the goal count rose
  (2 to 3). Car positions are read already (radar, map).
- **The Soccer map** (the user asked for the goals on it, and the pitch as its walls bound it): the level's
  `EventState.m_level.m_objects.m_playableAreas` holds a `TS.PlayableAreaProperties` with four corners (on the
  stadium seen: x -55 to 55, z -95 to 95, the space within its walls); with the goal lines, the pitch is drawn
  from TSU's own data. Its white lines are meshes placed as level objects (`m_objects.m_objects`, `TS.LevelObject`
  with `m_prefabId`, 12 on that stadium): first draw the usual markings scaled to the pitch (halfway line, centre
  circle, boxes); later perhaps each line object's place, rotation and size, for custom stadiums. The ball's height
  is its Y (the recorder has it): drawn with a shadow on the ground under it and the ball a little larger the higher
  it is (the user first thought smaller; to settle when built).

## 19. Chat (the user, 2026-12-11)
- **A section that shows TSU's chat**, reading only (nothing sent). TSU's metadata names `ChatController`,
  `AddToChatOutput` and `TMP_ChatOutput`, so the messages are in its memory: find where with a probe while someone
  writes. Names in chat are other players': shown on screen only, never logged or written to a file.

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
- **An opacity slider for each section** (the user, 2026-12-09: "add it as idea and resume later"): how see-through
  a whole section is, text and all, in the move-mode panel beside its other options. Tint strength (Look page) only
  sets the boxes and panels behind the text (for all, or one section's own beside its Tint). To weigh: a faint text is hard to read at
  speed, so perhaps a floor (about 30%); the radar and the blue flag already fade on their own; presets and the
  layouts per style would keep it.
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

