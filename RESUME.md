# TurboHUD: where things stand

Kept short: the state now and what to do next. Every change, with how it was checked, is in
`docs/CHANGELOG.md`; open work in `docs/BACKLOG.md`; how it works in `docs/HOW_IT_WORKS.md`.

## Current state (2026-12-31)
- **The app** (`turbohud/`, Python with Qt): a see-through, click-through HUD over TSU, locked or in move mode
  (Ctrl+Shift+L), with a tray icon and one window in move mode (pages Racing, Teams & Arena, Images, Look, Colours, General, Layouts,
  Screen, Theme), or the Simple menu, where new players start, after a setup of three questions and with a short tutorial.
  A small bar beside the section clicked; a search over the full menu's options.
- **Live race data on all three systems**: offline, hotlapping, Custom races, hosting, online as a client or spectator,
  and replays. Linux through the memory probe Steam starts with TSU; macOS (CrossOver) and Windows through the Rust
  reader (`reader/`).
- **Sections**: 47, listed in `docs/HOW_IT_WORKS.md`. Off at first: Vehicle status, Pit stop, Pedal graph, Lap line and
  Session points, and the arena sections but the Arena standings and watched driver. A compass is built but hidden (backlog 13).
  Beside them up to 8 images of the player's own in each layout.
- **Looks**: six HUD styles (Classic, Broadcast, Cockpit, Minimal, Broadcast Pro, Turbo), for all or per section, each
  with its own layout and colours; Turbo has five speedometers, colour sets for each section, two Pit stop layouts and the car from above.
- **Layouts**: as many named ones as one likes, each with a key (Ctrl+Shift+0 to 9) or none; a Driving and a Watching one
  by itself for each kind of event (race, team race, rally, special event, hotlapping and each arena mode), else its
  group's; shipped layouts and starting presets for six screen
  sizes, layout files (with the player's images and fonts in them if ticked), a design screen.
- **While watching**: the Battle and Watched driver banners, the auto director, a click on a driver in the Standings, and a TSU camera each for
  spectating and recordings, Shift+5 at first (both Windows and the Mac), with the player's own keys in TSU.
- **Names above the cars** (Windows and the Mac, off at first): place, team colour and name, or the Standings'
  three-letter code; fading near the picture's edges, only the nearest 3 going up a line; a key (Windows) and a controller
  button switch them. Not on Linux.
- **Controllers**: smooth pedal and steering bars and buttons for the Standings' narrow view and to step through the
  layouts on all three systems; rumble on
  curbs and terrain, off at first, and when your car touches another (Windows and the Mac).
- **Kept from event to event**: the learnt track maps and arenas, and the best lap on each track with each car (the player's and the fastest
  seen), which the delta can compare with.
- **Messages**: What's new once after an update (`core/news.py`: add to its top entry), how the race went as the player finishes, short
  hints, the layout's name, boosters and missiles.
- **Releases**: the last is v2026.12.26; v2026.12.31 is prepared (the user, 2026-12-31): its tag was pushed, but its build failed on Windows and Linux (fixed in `fix/linux-widths` and `fix/title-bar-width`), so a new tag is needed. A `v...` tag builds all three systems
  on GitHub and drafts the release (ask the owner before pushing one); the app installs and updates itself.

## To try next
Built and tested, not yet seen by the user in TSU. What to look for is in each one's entry in `docs/CHANGELOG.md` (search
for the branch name).
1. **Newest**
   - **The Crosshair's moving mark** (`feature/moving-crosshair`; Windows and the Mac): the Crosshair on, **Moving** ticked, a recording with missiles
     (demo 11): left and right in turns, up and down over a jump, from each camera; do the missiles go where it is, also in a slide? The
     **Distance** that fits, **Line to it**, no stutter.
   - **Session place** (`feature/session-place`): tick it on both Standings' cards; a session of several events with points, one of them an arena event: the places as
     in Session points, live during a race, the arrows from the second event on, and at the end the places TSU gives.
   - **Event columns in the Arena standings** (`feature/arena-event-columns`): any arena recording: goals and assists, wrecks, hits and health, time on the hill,
     tagged, flags, against TSU's own list and the event's own section. TSU's demo 9 (Collector) above all: are **Items** and **Time** right? Then the narrow
     view (Ctrl+Shift+S). In Cockpit no flag's box over the list, only FINISH at the end (`fix/no-flags-in-arena-events`). The log's `event columns:` lines say what is read. Infiltration and team deathmatch not yet seen.
   - **Your own images, on Linux** (`feature/images`, `fix/images-from-anywhere`, `feature/delete-images`; right on Windows and the Mac, the user,
     2026-12-31): **Behind the sections** stays behind, also after Lock HUD and a restart; **Show from folder…**; **Delete images…**, and Undo.
   - **What's new…, on Linux** (`feature/whats-new`; right on Windows and the Mac): once after an update, in front of move mode; closed, not again.
   - **Flag feed** (`feature/ctf-feed`): turn it on (Teams & Arena), a capture the flag event or its recording: each flag taken, dropped and captured
     is there once, with the right driver, flag and time.
   - **Flags on the radar** (`feature/ctf-radar`): there too, with the Radar on: a flag at the car of a carrier near you, gone as they lose it.
   - **Arena map** (`feature/arena-map`): turn it on, play a capture the flag event or its recording: the floor grows as the cars drive, nothing drawn
     where cars fall off (above all online), the flags at the right cars, the arena there at once the next time.
   - **Racing another time** (`feature/saved-laps`): hotlap a few laps, start a new hotlap event on the same track with the same car, **Against** on
     My saved best: the delta there from the first lap; Fastest saved after watching a recording there.
   - **Sectors while hotlapping** (`feature/hotlap-sectors`): tick **Sectors** in the Standings' options: the bars as in My laps, for every driver, live
     and while spectating; the column gone in a race.
   - **How your race went** (`feature/race-summary`): finish a race, once with a pit stop: is the line right, and is it in the way of anything?
   - **A layout with its files** (`feature/layout-with-files`): a layout with an image and an added font, **Export…** (Screen page) with both
     ticked, **Import…** on another computer: it looks the same.
   - **Uninstall** (`feature/uninstall-choices`), in a build, Windows first: add a font and an image, uninstall with nothing ticked; both are in
     the settings folder's `customization/`; install again: both back. Then with a tick: only that goes.
   - **The Crosshair** (`feature/crosshair`): turn it on (Teams & Arena page, under Rockets), demo 11: in the middle, over TSU; each shape, a colour,
     opacity and line; dragged to where the missiles go, and the same after Lock HUD and a restart. None in a Soccer recording, unless **Always**.
   - **What the rockets do** (`feature/rocket-kinds`): demo 11: "Missiles: damage 50%, no limit" at the top as it begins; the Rockets sections with
     the orange sign, the panel's three looks. A Soccer recording: blue, BOOST. Then a jump booster, missiles without damage, rear ones, two kinds
     at once (the frame goes with the one selected): the log's `rockets:` lines.
   - **Kickoff, saves and clears** (`feature/soccer-kickoff-saves`): the Soccer score in a match you play: KICKOFF! and its rumble just as the cars
     may drive, also the first one; SAVE! and CLEARED! at the right moments, neither too often. The log's `soccer: SAVE!` lines.
   - **King of the hill** (`feature/points-and-hill`): the hill with every driver in a recording.
   - **Tag** (`feature/tag-section`): turn it on (Teams & Arena page), play TSU's demo 7: who is it, who tagged whom, the time left against
     TSU's own clock. Then one where the tag is passed on, and one in teams: the log's `tag:` lines.
   - **Deathmatch** (`feature/deathmatch-section`): turn it on (Teams & Arena page), play TSU's demo 12: health bars, who was wrecked by
     whom, the time left against TSU's own clock. Then a team deathmatch, one in rounds, one where cars come back: the log's `deathmatch:` lines.
   - **Sumo** (`feature/sumo-section`): right in a recording (the user, 2026-12-24). Left: its box as tall as all the drivers need, wider and narrower;
     a team Sumo, and one you play (You're out, You win!). The log's `sumo:` lines.
   - **A recording found at once, on Linux** (`fix/recording-found-sooner`, `fix/recordings-found-linux`): TSU and TurboHUD started afresh, two
     minutes in the menu, then a recording: the HUD within a few seconds.
   - **Curbs and terrain rumble only in races** (the same branch): nothing on the ground in Soccer; in a race as before.
   - **The arrow to the ball** (`feature/ball-arrow`): right on the Mac (the user, 2026-12-24); left: Windows.
   - **Extra time called out** (`feature/soccer-callouts`): the Soccer score in a match or recording with extra time: EXTRA TIME! as it begins.
   - **A Soccer event without a map** (`fix/soccer-map`).
   - **The Soccer camera** (`feature/soccer-camera`): a Soccer recording begins with TSU's camera 0; does it show the play well with the Auto director?
     A layout's own **Camera** (Layouts page): pressed as the layout loads while watching, also after Undo and a restart.
   - **The camera at the ball** (`feature/goal-speed`): the Auto director on in a Soccer recording: it stays with the play and goes to the
     scorer; the log's `auto director: to ...` and `not reached` lines. The speed on the goal's call-out.
   - **The arena sections** (Soccer score, Teams, the pitch sections, Rockets, King of the hill, Arena standings and watched driver) work in TSU
     (the user, 2026-12-24). Left: a match online with others; a King of the hill with teams.
   - **Capture the flag** (`feature/ctf-alerts`): the flag alerts are right (the user, 2026-12-24). Left: the time left against TSU's own
     clock, in a second round too; in the Standings the carriers' flags and the **Flags** event column. The log's `battle clock:` lines.
   - **Arena events in the Standings** (`feature/event-points`): KOTH right in the McHill recording (the user, 2026-12-23);
     other arena recordings the same (SUMO, TAG ...). The points need a live session with other players (backlog 16).
   - **The dropdowns' lists** (`overlay/dropdown.py`): right on the Mac and Windows (the user, 2026-12-24); left: Linux.
   - **Arena events watched** (`fix/arena-events`), after a restart of TurboHUD: McHill - HalfPipe with the Standings in Blue
     and Emerald; demo 12 loads the Deathmatch layout; the auto director in demo 9 goes to the next car every 20 s, one cut.
   - **Rally and Special Event layouts** (`feature/layout-per-event`): a rally with rally class tags loads the Rally one; an A to B track Special
     Event: the log's `event type:` line should say `m_initializedLevelType = 1`.
   - **A layout per kind of event** (`feature/event-mode-layouts`): one chosen for Capture the flag loads in a CTF recording; infiltration and
     team deathmatch not yet seen.
   - **Team score** (`feature/ctf-scoreboard`): in the capture the flag replay, turn on **Team score** on the Teams & Arena
     page: Blue and Red with their round wins, "First to 8", the round, flags taken under each team; the Standings' Pts
     with each driver's points; the log's `team score:` lines as a round is won.
   - **Flag over a carrier's name** (`feature/ctf-flag-carrier`): in a capture the flag replay with the names on, a small
     flag before the name of each driver carrying one, on the right drivers; send the log, its `battle:` lines.
   - **Team colours** (`feature/team-colours`): in a team event (the capture the flag replay), the Standings by team in
     TSU's colours, the names above the cars and Nearby cars in them; the log's `teams: 2, in TSU's colours`; in a normal
     race `teams: none` and everything as before, a GRN class as Group N too (`fix/team-codes`).
   - **Names cheaper on the Mac** (`fix/mac-names-no-repaint`): TurboHUD's CPU in a replay with the names on, about 63% of a
     core before; the log's `names above the cars: ... pictures` lines still about 8.3 ms apart, names as smooth as before.
   - The auto director with accelerate and brake, or the menu's up and down, on other keys in TSU (`fix/director-player-keys`).
2. **Watching, or in a replay**
   - The auto director in a live race: the Spectating preset by itself (Recording in a replay), and a car it cannot reach
     left after 3 presses (`fix/director-live-race`).
   - The auto director: shorter battle shots (`fix/director-battle-shots`), the finish (`feature/director-finish`), Shift+5 on
     Windows (`fix/shift-5-held`); live battles (`feature/battle-live`) and the place in class
     (`fix/battle-class-place`); the watched driver at once (`feature/watched-at-once`); fuel to finish after a camera change
     (`fix/fuel-finish-on-camera-change`); the Recording preset always taken (`fix/watch-presets-win`).
3. **On the Mac**
   - Memory after move mode (`fix/hidden-window-surfaces`).
4. **On Linux, and long races**
   - Hyprland: sections whole at the start, a preset load without a freeze, Ctrl+click in move mode.
   - A long race with `TURBOHUD_TRACE_MEMORY=1` (backlog 10).

Older checks, and rare cases not yet seen: backlog item 14.

## Working notes
- Tests: `.buildtools/venv/bin/python -B tools/run_tests.py` (macOS, Linux; Windows:
  `.buildtools\venv\Scripts\python.exe -B tools/run_tests.py`; not `py -3`, which has no PySide6), best
  while TurboHUD is closed: the tests the branch's changes reach, many at once (about 30 s on the Mac;
  `--all`: every test; `--list`: which would run). The Rust reader's:
  `eval "$(sh tools/get_rust.sh --env)"`, then `cargo test --offline` in `reader/` (Windows:
  `cargo +1.99.1 test --offline --target x86_64-pc-windows-gnullvm`).
- Lint and format: `.buildtools/ruff-venv/bin/ruff check .` and `ruff format --check .`.
- After a change to `turbohud/app.py`: start TurboHUD for 6 s (`sh run_turbohud.sh --seconds 6`) and
  look for tracebacks; unit tests do not go through the app's own wiring.
- The log (`turbohud.log` in the settings folder) is new at each start; the one before is `turbohud-previous.log`.
  After two starts it is gone: ask the user to send it soon.
- `releases/` is local to each machine (gitignored).
- If the HUD lags: `experiments/README.md`, "How the slow reads were found".
