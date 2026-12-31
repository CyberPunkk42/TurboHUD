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
  button switch them. On the Mac still some flicker to judge (backlog 23). Not on Linux.
- **Controllers**: smooth pedal and steering bars and buttons for the Standings' narrow view and to step through the
  layouts on all three systems; rumble on
  curbs and terrain, off at first, and when your car touches another (Windows and the Mac).
- **Kept from event to event**: the learnt track maps and arenas, and the best lap on each track with each car (the player's and the fastest
  seen), which the delta can compare with.
- **Messages**: What's new once after an update (`core/news.py`: add to its top entry), how the race went as the player finishes, short
  hints, the layout's name, boosters and missiles.
- **Releases**: the last is v2026.12.26. A `v...` tag builds all three systems
  on GitHub and drafts the release (ask the owner before pushing one); the app installs and updates itself.

## To try next
Built and tested, not yet seen by the user in TSU. What to look for is in each one's entry in `docs/CHANGELOG.md` (search
for the branch name).
1. **Newest**
   - **Gaps while hotlapping** (`feature/hotlap-gap`): a hotlap with others or ghosts, the Gap column on: from each best lap to the fastest, new as it falls.
   - **Delete images…** (`feature/delete-images`): Images page: an unused and a used image ticked: gone from the folder, in the bin, out of the layouts; Undo.
   - **Images of your own** (`feature/images`): Images page, **Add image…**, a PNG: dragged under some sections, **Behind the sections**: they stay
     on it, in move mode, after clicking the image, after Lock HUD and a restart; **In front**: on top, but under the menu. Windows and
     Linux too: "behind" was only tried on the Mac.
   - **Flag feed** (`feature/ctf-feed`): turn it on (Teams & Arena), a capture the flag event or its recording: each flag taken, dropped and captured
     is there once, with the right driver, flag and time.
   - **Flags on the radar** (`feature/ctf-radar`): there too, with the Radar on: a flag at the car of a carrier near you, gone as they lose it.
   - **Arena map** (`feature/arena-map`): turn it on, play a capture the flag event or its recording: the floor grows as the cars drive, nothing drawn
     where cars fall off (above all online), the flags at the right cars, the arena there at once the next time.
   - **Racing another time** (`feature/saved-laps`): hotlap a few laps, start a new hotlap event on the same track with the same car, **Against** on
     My saved best: the delta there from the first lap; Fastest saved after watching a recording there.
   - **Sectors while hotlapping** (`feature/hotlap-sectors`): tick **Sectors** in the Standings' options: the bars as in My laps, for every driver, live
     and while spectating; the column gone in a race.
   - **Places won or lost** (`feature/places-gained`): tick **Places +/-** in the Standings' options: a dash for everyone on the grid, right in the
     race, also while spectating and in a replay from its start; no column in a race joined late.
   - **Car classes and About** (`fix/car-classes-in-sight`): both at the foot of the full menu's page list, also in a low window, where it scrolls.
   - **How your race went** (`feature/race-summary`): finish a race, once with a pit stop: is the line right, and is it in the way of anything?
   - **Click a driver to watch them** (`feature/click-to-watch`): jumping from driver to driver works (the user, 2026-12-31). Left, if not
     tried yet: both spectating and in a replay, with the Auto director on and off; clicks beside the Standings still reach TSU.
   - **What's new…** (`feature/whats-new`): opens by itself once at the next start, in front, also if move mode is begun with it open; closed, not again; in the icon's menu.
   - **A layout with its files** (`feature/layout-with-files`): a layout with an image and an added font, **Export…** (Screen page) with both
     ticked, **Import…** on another computer: it looks the same.
   - **Uninstall** (`feature/uninstall-choices`), in a build, Windows first: add a font and an image, uninstall with nothing ticked; both are in
     the settings folder's `customization/`; install again: both back. Then with a tick: only that goes.
   - **Undo after All** (`fix/undo-after-all`): in move mode **All**, wait a second, **Undo** once: the sections as before. A section dragged
     past the screen's edge: pulled back, and one Undo puts it where the drag began.
   - **The Crosshair** (`feature/crosshair`): turn it on (Teams & Arena page, under Rockets), demo 11: in the middle, over TSU; each shape, a colour,
     opacity and line; dragged to where the missiles go, and the same after Lock HUD and a restart. None in a Soccer recording, unless **Always**.
   - **What the rockets do** (`feature/rocket-kinds`): demo 11: "Missiles: damage 50%, no limit" at the top as it begins; the Rockets sections with
     the orange sign, the panel's three looks. A Soccer recording: blue, BOOST. Then a jump booster, missiles without damage, rear ones, two kinds
     at once (the frame goes with the one selected): the log's `rockets:` lines.
   - **The faster class on top** (`feature/class-order-by-speed`): a race with two classes or more: after 3 laps of each the faster is on top, and it
     stays so. The log's `classes by speed:` line.
   - **Show again from the bar** (`fix/section-bar-show-again`): **Hide** on a section's bar, move the pointer away: the bar stays, with **Show**.
   - **Report a problem…** (`feature/show-log-files`): in the icon's menu; the window in front, **Open log folder** ends move mode and opens the folder.
   - **An easier menu** (`feature/easier-menu`): in move mode click a section: a small bar beside it; −, +, a look, **Hide**, **More…**, in both
     menus; Undo takes each back in one step. In the full menu type camera in **Search options** and click a line: its page, a frame round it. On
     the General page **Let TurboHUD control the camera** off: open a recording, the camera stays; on again: Shift+5 is pressed.
   - **The first start** (`feature/first-start`): in the Simple menu **Setup…**, three questions, **Show my HUD**: the layouts for races, watching and
     arena events as answered, none on another (Undo brings the old ones back). Then **Tutorial**: each step goes on once done; after Lock HUD the line with
     Ctrl+Shift+L shows over TSU. A real first start: with the settings folder moved away.
   - **The Simple menu** (`feature/simple-menu`): in move mode, **Simple menu** in the title bar: switch sections on and off, pick looks, Smaller
     and Larger in Races, Watching and Arena events: none lies on another; drag one onto another: it stays. Lock HUD in a race: its layout loads.
     Since `fix/simple-menu-keeps-places` opening a layout there moves nothing, also where some lie on each other: from **All options** and back, from tab to
     tab and back; Nearby cars left of the speedometer.
   - **After the Cadwell Park race** (`fix/cadwell-race-feedback`): in a recording choose camera 3, rewind a few times: it stays. In a race with two
     classes: "Fastest Lap SBF" and "Fastest Lap G86", each as its class's best falls. The Standings in Turbo stay whole as the final lap is announced
     (`fix/final-lap-black-standings`).
   - **The rumble after changing the HUD** (`fix/mac-rumble-stops`, the Mac): in a race with the rumble on, Ctrl+Shift+L, change something, Lock
     HUD: it still rumbles. A player lost it until TurboHUD was started again (an Xbox Series X controller by Bluetooth);
     SDL is now started anew a second after Lock HUD (`rumble: SDL started anew`). Buttons and pedal bars must work on after it. Still gone: in their log the `rumble:`
     lines say how often it was felt and to how many controllers it was sent, whether it failed and was opened anew, or was quiet.
   - **The rumble cutting off now and then** (`fix/rumble-cutouts`, a player on the Mac): a whole event with it on. If it still goes, their log from right
     after: the `rumble: felt` lines end with `cut off:` and why; without that, TurboHUD sent it and the controller or Bluetooth lost it.
   - **The window folds** (`feature/narrow-window`): in move mode drag its corner grip to the left: every page a list, nothing cut off, smooth
     while dragged; the width kept after a restart; wide again, all as before. My layouts there: a line each, **▾** opens one's options
     (`feature/one-line-layouts`).
   - **The Layouts page's event list by name** (`feature/events-in-order`) and **the switches on Teams & Arena** (`fix/arena-list-width`): each
     event with its layout as before; no switch slides out of view as you pick the lower sections.
   - **Simpler pages** (`feature/simpler-pages`): General's new headings, every colour on Colours, its section ticks only with Chosen sections, a
     **While watching** heading on Racing; each option as it was set before.
   - **No stray corner mark** (`fix/stray-resize-grip`): in move mode, no two short blue lines beside the Standings, on the Racing and on the
     Teams & Arena page.
   - **The layouts' order** (`feature/reorder-reachable-layouts`): **▲** **▼** on the Layouts page, then the two controller buttons step
     through the ticked ones in that order; the same after a restart.
   - **Kickoff, saves and clears** (`feature/soccer-kickoff-saves`): the Soccer score in a match you play: KICKOFF! and its rumble just as the cars
     may drive, also the first one; SAVE! and CLEARED! at the right moments, neither too often. The log's `soccer: SAVE!` lines.
   - **Session points and King of the hill** (`feature/points-and-hill`): the hill with every driver in a recording; Session points on the Teams &
     Arena page, its option Every driver, in a session of several events.
   - **Tag** (`feature/tag-section`): turn it on (Teams & Arena page), play TSU's demo 7: who is it, who tagged whom, the time left against
     TSU's own clock. Then one where the tag is passed on, and one in teams: the log's `tag:` lines.
   - **The panel's size** (`fix/mac-dragging`, the Mac): dragged at any edge, kept after Lock HUD and after a restart.
   - **Moving any section with the mouse** (the same branch, the Mac): the log's `moved by hand to`.
   - **Dragging the Deathmatch and the Sumo** (the same branch): moved, also low on the screen, and sized at each edge, without jumping back.
   - **Deathmatch** (`feature/deathmatch-section`): turn it on (Teams & Arena page), play TSU's demo 12: health bars, who was wrecked by
     whom, the time left against TSU's own clock. Then a team deathmatch, one in rounds, one where cars come back: the log's `deathmatch:` lines.
   - **Sumo** (`feature/sumo-section`): right in a recording (the user, 2026-12-24). Left: its box as tall as all the drivers need, wider and narrower;
     a team Sumo, and one you play (You're out, You win!). The log's `sumo:` lines.
   - **Save** (`feature/save-button`) in move mode's bottom bar: change something, Save: (changed) goes and the button greys out; Undo.
   - **A recording found at once** (`fix/recording-found-sooner`): TSU and TurboHUD started afresh, two minutes in the menu, then a recording: the
     HUD within a few seconds; the log's `TSU has loaded a level: searching soon`. Online events as fast as before.
     On Linux since `fix/recordings-found-linux`: the same there.
   - **Back in TSU** (`fix/soccer-terrain-rumble`): the HUD there at once. The user saw stutter at times after coming back: does it also come
     with TurboHUD closed (TSU or CrossOver then)? Five times away and back in a recording, with and without, then the log.
   - **Curbs and terrain rumble only in races** (the same branch): nothing on the ground in Soccer; in a race as before.
   - **The arrow to the ball** (`feature/ball-arrow`): right on the Mac (the user, 2026-12-24); left: Windows.
   - **Extra time called out** (`feature/soccer-callouts`): the Soccer score in a match or recording with extra time: EXTRA TIME! as it begins.
   - **The Soccer camera** (`feature/soccer-camera`): a Soccer recording begins with TSU's camera 0; does it show the play well with the Auto director?
     A layout's own **Camera** (Layouts page): pressed as the layout loads while watching, also after Undo and a restart.
   - **The camera at the ball** (`feature/goal-speed`): the Auto director on in a Soccer recording: it stays with the play and goes to the
     scorer; the log's `auto director: to ...` and `not reached` lines. The speed on the goal's call-out.
   - **Layouts by their names** (`feature/layouts-by-name`): an event loads the layout named after it; **Always load "..." here** on the
     Layouts page, then the recording again: the log's `began: preset` line.
   - **The arena sections** (Soccer score, Teams, the pitch sections, Rockets, King of the hill, Arena standings and watched driver) work in TSU
     (the user, 2026-12-24). Left: a match online with others; a King of the hill with teams.
   - **Capture the flag** (`feature/ctf-alerts`): the flag alerts are right (the user, 2026-12-24). Left: the time left against TSU's own
     clock, in a second round too; in the Standings the carriers' flags and the Flags column. The log's `battle clock:` lines.
   - **Arena events in the Standings** (`feature/event-points`): KOTH right in the McHill recording (the user, 2026-12-23);
     other arena recordings the same (SUMO, TAG ...). The points need a live session with other players (backlog 16).
   - **The dropdowns' lists** (`overlay/dropdown.py`): right on the Mac and Windows (the user, 2026-12-24); left: Linux.
   - **My laps in Cockpit** (`fix/my-laps-dashes`): times and dashes end in line, with a margin at the right.
   - **The layout's name as it changes** (`feature/layout-name-shown`): step through the layouts in an event and a recording:
     "Layout 2: ..." at the top middle for 2.5 s; the tick on the General page.
   - **Arena events watched** (`fix/arena-events`), after a restart of TurboHUD: McHill - HalfPipe with the Standings in Blue
     and Emerald; demo 12 loads the Deathmatch layout; the auto director in demo 9 goes to the next car every 20 s, one cut.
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
