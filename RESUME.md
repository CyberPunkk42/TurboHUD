# TurboHUD: where things stand

Kept short: the state now and what to do next. Every change, with how it was checked, is in
`docs/CHANGELOG.md`; open work in `docs/BACKLOG.md`; how it works in `docs/HOW_IT_WORKS.md`.

## Current state (2026-12-23)
- **The app** (`turbohud/`, Python with Qt): a see-through, click-through HUD over TSU, locked or in move mode
  (Ctrl+Shift+L), with a tray icon and one window in move mode (pages Racing, Teams & Arena, Look, Colours, General, Layouts,
  Screen, Theme).
- **Live race data on all three systems**: offline, hotlapping, Custom races, hosting, online as a client or spectator,
  and replays. Linux through the memory probe Steam starts with TSU; macOS (CrossOver) and Windows through the Rust
  reader (`reader/`).
- **Sections**: 31, listed in `docs/HOW_IT_WORKS.md`. Off at first: Vehicle status, Pit stop, Pedal graph, Lap line and
  Session points. A compass is built but hidden (backlog 13).
- **Looks**: six HUD styles (Classic, Broadcast, Cockpit, Minimal, Broadcast Pro, Turbo), for all or per section, each
  with its own layout and colours; Turbo has five speedometers, colour sets for each section, two Pit stop layouts and the car from above.
- **Layouts**: as many named ones as one likes, each with a key (Ctrl+Shift+0 to 9) or none; a Driving and a Watching one
  by itself for each kind of event (race, team race, rally, special event, hotlapping and each arena mode), else its
  group's; shipped layouts and starting presets for six screen
  sizes, layout files, a design screen.
- **While watching**: the Battle and Watched driver banners, the auto director, and a TSU camera each for
  spectating and recordings, Shift+5 at first (both Windows and the Mac), with the player's own keys in TSU.
- **Names above the cars** (Windows and the Mac, off at first): place, team colour and name, or the Standings'
  three-letter code; fading near the picture's edges, only the nearest 3 going up a line; a key (Windows) and a controller
  button switch them. On the Mac still some flicker to judge (backlog 23). Not on Linux.
- **Controllers**: smooth pedal and steering bars and buttons for the Standings' narrow view and to step through the
  layouts on all three systems; rumble on
  curbs and terrain, off at first, and when your car touches another (Windows and the Mac).
- **Releases**: the last is v2026.12.20. A `v...` tag builds all three systems
  on GitHub and drafts the release (ask the owner before pushing one); the app installs and updates itself.

## To try next
Built and tested, not yet seen by the user in TSU. What to look for is in each one's entry in `docs/CHANGELOG.md` (search
for the branch name).
1. **Newest**
   - **The menu with the arrow keys** (`fix/menu-focus-border`): Up and Down in the page list and the section list, no white frame.
   - **Teams** (`feature/arena-teams`): on in a Soccer and a Capture the flag recording: the right players in each team, their goals and flags,
     both layouts, undo.
   - **Looks of the Soccer score, Team score and King of the hill** (`feature/arena-styles`): each HUD style in a recording, a goal called out.
   - **Arena watched driver** (`feature/arena-watched`): an arena recording shows the name alone, a race the Watched driver; moving or
     restyling one leaves the other.
   - **Cards without dead options** (`fix/options-without-effect`): the Soccer score's card has no Border and no Turbo colours.
   - **The pitch's team colours** (`fix/pitch-team-colours`): a Soccer match of other teams than Blue and Red: goals, ends and cars in theirs, your
     goal at the bottom; send the log's `pitch: goal list` line.
   - **Pitch map and Pitch close-up** (`feature/pitch-map`): both on the Teams & Arena page, a Turbo Stadium v3 recording, then other stadiums and a
     match online: walls, lines and goals as in the game, your goal at the bottom, cars and ball moving smoothly, the ball larger in the air,
     also in a recording played slower or faster;
     the three looks and the direction on the map's card, Tint % on the grass. The log's `pitch:` line says what was read.
   - **Rockets sections** (`feature/rockets`): the four on the Teams & Arena page, a Turbo Stadium v3 recording and a match of your own: READY as you
     can boost, the seconds against TSU's own, the wait after a goal; TSU's demos 11 to 13 for rockets to shoot. The log's `rockets:` lines.
   - **Arena events smoother** (`fix/arena-stutter`): the capture the flag recording again, closed and started anew: the HUD there soon
     after it plays, no stutter; the log's `drawing by section` (arenatimes was 14 ms) and no `searching` while it loads.
   - **Capture the flag** (`feature/ctf-alerts`): in the Capture-Alcatraz or McCapture recording, **Flag alerts** and **Team score** on:
     each flag taken, dropped or captured told once, with the right driver and team; the time left against TSU's own clock,
     in a second round too; in the Standings the carriers' flags and the Flags column. The log's `battle clock:` lines.
   - **Arena events in the Standings** (`feature/event-points`): KOTH right in the McHill recording (the user, 2026-12-23);
     other arena recordings the same (SUMO, TAG ...). The points need a live session with other players (backlog 16).
   - **Arena standings** (`feature/arena-standings`): an arena recording (Soccer, McHill) shows them, a race the Standings; other
     columns, a style and a place for one, the other as it was; move mode's two pages show one each; Ctrl+Shift+S in both.
     No Lap, Gap and Leader row there, and the event with the time left as its heading (`feature/arena-standings-columns`).
     In a Soccer match also the clan tags beside the names, in each style, and the Soccer score at 0 - 0 (a bar, no panel under it).
   - **Soccer score** (`feature/soccer-scoreboard`): turn it on on the Teams & Arena page and play a Turbo Stadium v3 recording from
     the start: the score, the clock against TSU's own, each goal's scorer, minute and assist, GOAL! as it falls, an own goal; then
     move the replay back over a goal. Send the log: its `soccer:` lines say how TSU numbers the teams.
   - **(changed) after a drag** (`fix/hill-size`): about a second after a section is moved or resized, beside the layout's name.
   - **King of the hill's size** (`fix/hill-size`): in move mode drag its bottom edge (more drivers), its side, a corner; W and H typed too.
   - **The dropdowns' lists** (`overlay/dropdown.py`): right on the Mac (the user, 2026-12-23); left: Windows and Linux.
   - **King of the hill** (`feature/hill-section`): turn it on on the Teams & Arena page and play the McHill recording: who is on the
     hill, the countdown to its next move and the time left against TSU's own; the log's `hill:` lines. One with teams too.
   - **My laps in Cockpit** (`fix/my-laps-dashes`): times and dashes end in line, with a margin at the right.
   - **The layout's name as it changes** (`feature/layout-name-shown`): step through the layouts in an event and a recording:
     "Layout 2: ..." at the top middle for 2.5 s; the tick on the General page.
   - **Arena events watched** (`fix/arena-events`), after a restart of TurboHUD: McHill - HalfPipe with the Standings in Blue
     and Emerald; demo 12 loads the Deathmatch layout; the auto director in demo 9 goes to the next car every 20 s, one cut.
   - **The list selects on the screen** (`fix/list-selects-on-screen`): click a section's name: its frame, and the arrow keys.
   - **Controller buttons for the layouts** (`feature/layout-buttons`): tick some layouts **Reachable**, **Set…** Previous
     and Next layout (buttons TSU does not use, L4 and R4 on the Steam Controller say) and step through them in
     move mode (`feature/layout-buttons-move-mode`) and while driving.
   - **As many layouts as one likes** (`feature/layout-per-event`): the Layouts page: **Save as ...'s own layout** in an
     event, the table (Same as Race / Arena), **+ New layout**, the keys (does Ctrl+Shift+0 arrive on Windows? it can be
     the system's own for keyboard languages). A rally with rally class tags loads the Rally one; an A to B track Special
     Event: the log's `event type:` line should say `m_initializedLevelType = 1`.
   - **A Screen page, and General** (`feature/files-and-design-pages`): in the list at the left, **Screen** under Layouts
     with the monitor buttons, Export, Import and a design, working as before; **Race** is now **General**.
   - **A layout per kind of event** (`feature/event-mode-layouts`): old choices carried over;
     a layout chosen for Capture the flag loads in a CTF recording; TSU's demos 4 to 12 and a King of the hill
     were told right on 2026-12-23; infiltration and team deathmatch not yet seen. The Racing and Teams & Arena pages.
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
   - **The Standings drawn faster** (`fix/standings-drawing`; seen in an AI race on 2026-12-22, in Broadcast Pro, in half
     the time): on a slower PC, the log's `drawing by section` (`laptimes`) from before and after.
   - **Names' flicker** (`fix/names-stacking-test`, backlog 23): from camera 3 on the Mac and on Windows, names fading out
     near the picture's edges instead of popping, and fewer going up a line in a pack; a close battle of 2 or 3 still
     each with a name. If some is left, a trace (`TURBOHUD_TRACE_NAMES=~/names-trace.csv sh run_turbohud.sh`) for
     `experiments/names_trace_replay.py`. Since `fix/mac-names-smooth` also: gone after a race, smoother in groups.
   - **Three-letter names above the cars** (`feature/name-codes-above-cars`): with the names on, the option on the General page
     turns each into its Standings code, and back to the whole name when off.
   - **Names' key and controller button** (`feature/names-key`): Set… on the General page, then the key or button in TSU
     turns the names on and off; not while TurboHUD's own windows are in front.
   - **Rumble when cars touch** (`feature/contact-rumble`; the Mac too since `feature/mac-contact-rumble`): with the rumble
     on, a hit for a brush and a harder one for a crash; none while spectating or in ghost races; on the Mac, also whether
     TSU runs as smoothly with it on.
   - **Radar from TSU's frames** (`fix/radar-precise`, Windows): cars where TSU draws them, an orange outline on contact;
     a bump or side by side touching shows; the log's `names above the cars: read` line has your car near its race position.
   - **Leader row in the Standings** (`feature/leader-row-option`): off on the General page, the Leader row and its room go,
     in both views; on again, back.
   - **Names above the cars** (Windows; the user saw them smooth driving, from the cockpit and outside, and spectating on
     2026-12-20): none left over TSU's menu after a race, in a replay and online. The
     log's `names above the cars:` lines say how it went.
   - The Standings' **Leader** row with the **Gap** column off, in both views (`feature/leader-row-always`).
   - The controller's rumble (`feature/controller-rumble`; the Steam Controller on the Mac works, in an AI race):
     **Try it** with each other kind of controller (Xbox-style, PlayStation by
     cable and Bluetooth, Switch Pro), then curbs and terrain in a race; whether TSU runs as smoothly with it
     on, most of all on the Mac; that TSU still hears the controller as before.
   - No blue flag in a race with Ghost Mode or Equal Ghosts, and still one in a normal race (`fix/no-blue-flag-in-ghost-races`).
   - Hiding TSU's HUD and TSU's camera while watching, with other keys for them in TSU (`fix/camera-and-hud-player-keys`).
   - The auto director with accelerate and brake, or the menu's up and down, on other keys in TSU (`fix/director-player-keys`).
   - TSU's camera while watching: Shift+5 by itself with nothing chosen and the auto director off, a plain number and one
     with Shift, **Clear** for none, the auto director with another camera (`feature/watch-camera`, `fix/camera-key-tooltip`).
     On the Mac also its key tests (`tests/test_watch_camera.py`).
   - Turbo: the style in a race with the tint at 0, 25 and 100 (`feature/turbo-style`, `feature/turbo-edge-and-stop`), the
     dash and the four other speedometers, also at Tint % 0, and a section's Turbo colours through a preset and a
     restart (`feature/turbo-dash-dials`, `feature/turbo-speedometers-2`). On the Mac
     its letters are new: each section once more.
   - The Pit stop: a whole stop with damage and several compounds, in every layout (`feature/pit-stop-box`,
     `feature/pit-stop-layouts`); online with other cars (`feature/pit-stop-car`); a long refuelling
     (`fix/tire-change-done`); laps and compound letters after a stop (`fix/compounds-and-wear`).
   - The Lap line and the Pedal graph, also in a replay and spectating (`feature/lap-line`, `feature/pedal-graph`).
   - Short hints (`feature/hints`), a controller button for the narrow
     view and the Steam Controller on Windows (`feature/controller-button`).
   - Final Lap at the same moment as TSU's own message (`feature/final-lap`), the blue flag's card
     (`feature/blue-flag-card`), tire wear and fuel in Nearby cars (`feature/nearby-fuel`), Nearby cars in the lead
     (`fix/nearby-empty-top`), a widened banner's fade (`fix/banner-fade-widened`), the map's tint
     (`fix/map-tint-strength`).
2. **In a race**
   - Cockpit: the radar's bands and tint (`fix/radar-band`, `fix/radar-brighter`, `fix/radar-tint`), the pedals in the dial
     (`feature/cockpit-pedal-arcs`), the Standings' head bar, flags and rings (`feature/cockpit-head-two-rows`,
     `feature/cockpit-standings-rings-green-flag`, `fix/standings-yellow-flag-sector`, `fix/cockpit-yellow-one-car`).
   - Broadcast Pro: the Standings, the banners and the telemetry (`feature/broadcast-style-2`,
     `feature/broadcast2-banners`, `feature/broadcast2-telemetry`, `fix/class-rows-and-lines-box`).
   - The lists: overtake arrows in both (`feature/nearby-arrows`), team colours (`feature/team-tags`), checkered flags
     (`feature/checkered-flags-finished`), the class leader on top (`feature/nearby-class-leader`), fuel and tire wear in
     the Standings (`feature/standings-fuel`), the box's width (`fix/standings-box-width`).
   - The penalty box of each style (`feature/penalty-styles`); TSU's HUD hidden in every kind of event
     (`fix/hide-tsu-hud-in-races`); the HUD hidden after Alt+Tab (`feature/hide-when-tsu-not-in-front`).
   - A session of several events: points coming in and Session points (`feature/standings-points`,
     `feature/points-animation`, `feature/session-points`); a Soccer event without a map (`fix/soccer-map`).
   - My laps with its sector bars off and on again, also after loading a preset (`feature/my-laps-box-without-bars`).
   - The auto director in a live race: the Spectating preset by itself (Recording in a replay), and a car it cannot reach
     left after 3 presses (`fix/director-live-race`).
3. **In a replay**
   - The auto director: shorter battle shots (`fix/director-battle-shots`), the finish (`feature/director-finish`), Shift+5 on
     Windows (`fix/shift-5-held`); live battles (`feature/battle-live`) and the place in class
     (`fix/battle-class-place`); the watched driver at once (`feature/watched-at-once`); fuel to finish after a camera change
     (`fix/fuel-finish-on-camera-change`); the Recording preset always taken (`fix/watch-presets-win`).
4. **In move mode**
   - Several sections selected (`feature/select-several-sections`), sizes kept through presets and restarts
     (`fix/kept-hand-size`, `feature/taller-sections`, `feature/wider-sections-centred`), sections kept on the screen
     (`fix/sections-stay-on-screen`, `fix/size-within-screen`), borders (`feature/border-option`, `fix/borders-off-once`),
     the style colours (`feature/style-palettes`), a layout per style (`feature/style-layouts`), the analogue clock
     (`feature/analogue-clock`).
   - The design screen (`feature/import-into-design`, `fix/design-grid-in-frame`, `fix/lock-after-design`), deleting a preset
     (`fix/delete-preset-clears-all`), a first start at 1920x1080 and 2560x1440 (`feature/starting-presets-per-size`).
5. **On the Mac**
   - The pedal and steering bars and the Pedal graph following the controller smoothly, TSU running as smoothly as before
     (`feature/mac-smooth-pedals`).
   - No shadow round the sections (`fix/mac-no-window-shadow`); resizing by hand, with a log (backlog 3); memory after move
     mode (`fix/hidden-window-surfaces`); the black cover (`fix/mac-director-cover`); Hide TSU's own HUD, the Accessibility
     notice and button (`fix/key-access-warning`, `feature/open-accessibility-settings`); Start TSU with TurboHUD.
   - TSU crashed after the HUD was locked (a tester, 2026-12-10): get TSU's `Player.log` and `Player-prev.log` from right
     after a crash, and whether locking alone does it. The replay search is gentler since (`fix/replay-search-lighter-macos`).
6. **On Windows and Linux**
   - Windows: commands to a running TurboHUD (`feature/windows-commands`), updating while it runs
     (`fix/update-while-running`), the controller's triggers on the pedal bars (`feature/stick-steering`).
   - Hyprland: sections whole at the start, a preset load without a freeze, Ctrl+click in move mode.
   - A long race with `TURBOHUD_TRACE_MEMORY=1` (backlog 10).

Older checks, and rare cases not yet seen: backlog item 14.

## Working notes
- Tests: `.buildtools/venv/bin/python -B tools/run_tests.py` (macOS, Linux; Windows:
  `.buildtools\venv\Scripts\python.exe -B tools/run_tests.py`; not `py -3`, which has no PySide6), best
  while TurboHUD is closed: the tests the branch's changes reach, many at once (`--all`: every test, about 10 s
  on the Mac; `--list`: which would run). The Rust reader's:
  `eval "$(sh tools/get_rust.sh --env)"`, then `cargo test --offline` in `reader/` (Windows:
  `cargo +1.99.1 test --offline --target x86_64-pc-windows-gnullvm`).
- Lint and format: `.buildtools/ruff-venv/bin/ruff check .` and `ruff format --check .`.
- After a change to `turbohud/app.py`: start TurboHUD for 6 s (`sh run_turbohud.sh --seconds 6`) and
  look for tracebacks; unit tests do not go through the app's own wiring.
- The log (`turbohud.log` in the settings folder) is replaced at each start: ask the user to send it
  before TurboHUD is started again.
- `releases/` is local to each machine (gitignored).
- If the HUD lags: `experiments/README.md`, "How the slow reads were found".
