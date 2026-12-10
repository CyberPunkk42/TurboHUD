# TurboHUD: where things stand

Kept short: the state now and what to do next. Every change, with how it was checked, is in
`docs/CHANGELOG.md`; open work in `docs/BACKLOG.md`; how it works in `docs/HOW_IT_WORKS.md`.

## Current state (2026-12-09)
- **The app** (`turbohud/`, Python with Qt): a see-through, click-through HUD over TSU with a locked
  mode and a move mode (Ctrl+Shift+L, or Ctrl+Shift+F12; quit Ctrl+Shift+Q), a tray icon, and one
  window in move mode with pages for the sections, the settings and the layouts. Start from the source with `run_turbohud.sh` / `run_turbohud.cmd`.
- **Live race data on all three systems**, offline, hotlapping, Custom races, hosting and as an online
  client or spectator, and replays:
  - Linux: through the memory probe that Steam starts with TSU (launch option, User Guide section 9).
  - macOS (TSU in CrossOver): the Rust reader (`reader/`) inside the bottle, with no setup; races
    confirmed by the user on 2026-11-08. Locked, every section is drawn in one window per screen.
  - Windows: the same Rust reader beside TSU (since 2026-11-11); a window per section; the overlay shows
    over TSU's Fullscreen without Exclusive (2026-11-16).
- **Sections**: lap and time left, running lap, delta and delta bar, last and best lap with sector
  bars, fuel, fuel to finish, tires, health, car status (those four in one box), slipstream, speed with
  pedals, Nearby cars, Standings, blue and yellow flags, penalties, the race leader banner, the battle
  warning (while watching), the watched driver (while watching), the fastest lap banner, radar, track map, clock (a compass is built, hidden for now: backlog
  item 13). In the lists DNF (retired), DSQ (disqualified), both TSU's own flags, and AFK (idle a minute);
  the time left counts from lights out.
- **Layout**: tight boxes, groups that move and size together (Ungroup all), Centre, Undo and Redo, text
  sizes per section, a grid, five named presets (Ctrl+Shift+1 to 5) and a preset per kind of event (one
  loaded by hand kept for the session), shipped layouts per screen size and five starting presets (all the
  user's own designs), Export and Import, the design screen, one's own fonts (a global one, and per section
  and per preset), four HUD styles (Classic, Broadcast, Cockpit, Minimal; per section too), each global style
  with its own layout (2026-12-09), move mode's one window (pages Sections, Look, Theme, Colours, Section
  options, Race, Layouts; since 2026-12-08, in one of 12 neon colour themes, kept; since 2026-12-09 as the
  chosen mockup, Rajdhani and Orbitron, Show switches, Lock HUD; its size and place kept, foldable to its two
  bars), the preset in use shown below its page list.
- **Colours**: colour-blind friendly colours (Okabe-Ito) for every section or those chosen, never the flags;
  TSU's Legacy colours for the car sections' bars; the settings are pages of move mode's window (Look, Colours,
  Section options, Race).
- **Latest (2026-11-20 and 21, Windows)**: Ungroup all; Car status; the car sections' text size kept with many
  laps; colour-blind friendly and Legacy colours; the settings window in tabs; the preset in use in the layouts
  window. All seen working in races by the user (2026-11-28).
- **Latest (2026-11-24, Mac)**: Add font... and Fonts folder... in the move-mode panel's Text tab too; with
  `TurboHUD.app` in Applications, `customization/` (layouts, fonts) is in the settings folder, no longer in
  `/Applications` (an old one moved at start). Both seen working (2026-11-28).
- **Latest (2026-11-25, Linux)**: race reads through the page cache, as on the Mac and Windows (one request for the
  pages instead of one a field); a window's placing commands in one `hyprctl --batch` call, so a preset load no
  longer freezes the HUD. The race reads seen working (2026-11-28); the preset load not yet (To try next).
- **Latest (2026-12-06)**: the install window stays on a last step that says where TurboHUD is installed, with
  Open folder and Close (it closed itself before, players missed where it went; nothing starts by itself after an
  install, as starting TurboHUD and TSU at once felt forced); on Windows a note explains
  the "Windows protected your PC" warning (not signed). Not yet tried from a real download.
- **Latest (2026-12-07)**: battle shots end at 45 s, once the gap is over 0.6 s for 5 s or a pass has held 5 s; cars
  0.1 s apart take the camera; Shift+5 held on the Mac. Build 2026.12.07.6, not yet seen in TSU.
- **Latest (2026-12-07)**: the auto director on the Mac too (Quartz keys and click, the Accessibility permission),
  and Down/Up as its only keys everywhere (no Right tried first). Not yet seen in TSU on the Mac.
- **Latest (2026-12-07)**: overtake arrows in the Standings (option, on by default): a driver whose place changes has
  their number turn over to a green arrow up or red arrow down for 3 s, then back to the new number. Not yet seen in a
  race.
- **Latest (2026-12-07)**: Hide TSU's own HUD on the Mac too (Quartz key events, the Accessibility permission asked
  for at start); the gear's colour glides with the revs, white to yellow to red and back, in every style; the
  Standings and Nearby cars resizable in a race (they were refitted to their rows on every frame, during the drag);
  every resize by hand logged, its start and its end. In replays TSU's control bar (read from its Unity game
  object) is clicked away before Space and the director's keys (Windows); the director stays with a battle until
  its car is out of the fight 5 s, then the highest battle anywhere, with no battle the field from the top class
  down, and presses Shift+5 for its camera as it begins; the fuel labels' minus is the true minus sign.
- **Latest (2026-12-06)**: the auto director (Settings > Race, Ctrl+Shift+D, off by default, Windows): while
  spectating or in a replay, TurboHUD turns TSU's camera with its own keys (Down/Up; never Right in a replay, where it
  fast-forwards) to the nearest battle, a group from its front car, else round the field from P1, 20 s each; moves of
  2+ cars behind a black fade; in a multi-class race the classes in turn; never the pace car. Tried in AI races and a
  multi-class replay (builds .96-.105). Also: Hide TSU's own HUD in replays too; Start TSU with TurboHUD leaves a
  running TSU alone; the Broadcast bar's gear white, red near the shift; Nearby cars' box as tall as its cars.
- **Latest (2026-12-06)**: HUD styles: Classic (as before) or the modern Broadcast, Cockpit and Minimal, in Settings >
  Look > Style and per section on move mode's Sections page (Style), so they mix; four free fonts added for them. The
  Broadcast Standings, Cockpit delta card and Minimal Car status and speed laid out as in the concepts, and the
  Cockpit Car status as ring gauge cards, the Minimal speed side by side with the running lap, the Broadcast
  speed as the TV bottom bar (lap, delta block, gear and speed under segment lights, THR and BRK), the Cockpit
  speed as a dial (the gear in a ring of the revs), the Minimal delta with LAST and BEST under it, the
  Broadcast Car status under CAR (name left, value right), the Minimal Standings in capitals with faint positions, the lap and
  time left on top of the styled Standings, Cockpit's square position badges (clear of the class lines), the Cockpit Car status box
  as large as its panel, the
  Cockpit Standings' class-colour position badges, the
  race leader banner as in the concepts in Broadcast (P1 block) and Minimal, and a Fastest lap
  banner (the Broadcast TV pill in that style). Not yet seen over TSU.
- **Latest (2026-12-06)**: Hide TSU's own HUD (Settings > Race, on by default, Windows): TurboHUD presses Space,
  TSU's own key, once a race while TSU's HUD shows and TSU is in front. Seen working by the user (build 2026.12.06.91,
  a race driven and one spectated): hidden at each event's start, Space by hand left alone.
- **Latest (2026-12-06)**: spectating, the car TSU's spectator camera follows is read as yours, as in a replay:
  every section shows for it (speed, slipstream, laps, delta, car status). Seen working by the user (same build).
- **Latest (2026-12-06)**: Show the watched driver at once, an option in Settings > Sections (off by default): the Watched
  driver banner names the driver as soon as the camera turns to them, no fade in. Not yet seen in a replay.
- **Latest (2026-12-06)**: the HUD hides while TSU is not in front (after Alt+Tab), an option in Settings > Race,
  on by default on Windows and Hyprland, off on the Mac. Windows' answer checked on the PC; not yet seen over TSU.
- **Latest (2026-12-05)**: TurboHUD installs itself: the built app started from elsewhere offers Install (to where
  programs go, with a Start menu or app-menu entry, start at login, Linux's launch option with Copy), Update over an
  installed one, Uninstall in the tray menu; a "TurboHUD is running" message at each start. A download no newer
  than the installed copy starts that one, no window; a closed window asks again next time. Install shows a
  progress bar, the installed copy starts with a clean environment (placed, with shortcuts); a clean uninstall (with
  the settings if ticked, `--uninstall`, Settings > Apps on Windows). Move mode's place labels no longer stray to the
  middle of the screen after layout loads (fixed again in 2026.12.05.7). Licence: GPL-3.0
  (`LICENSE`) with the owner's credit, marked changes and the name kept (`NOTICE.md`, section 7), shown in About;
  third-party notices in every download.
- **Latest (2026-12-04)**: a pit stop in the Standings' Gap, as on F1's timing screens: `PIT 23.4` in yellow in the
  Gap, the time standing in brackets in the Last lap, Best unchanged; the Gap never purple. Not yet seen in a race.
- **Latest (2026-12-04)**: the Standings' box ends at its last column: room for a clan tag or the overall place
  only when the race has one, only ever wider within a race. Not yet seen in a race.
- **Latest (2026-12-04)**: the Standings' narrow view: Ctrl+Shift+S (or `--standings`, or its tick in Settings >
  Sections) switches to the columns ticked for it and back. Seen on Windows by simulated key presses only.
- **Latest (2026-12-04)**: lap colours: the Standings' Last lap purple, green or yellow; the Current lap white, and
  the lap just done in its colour for 6 s after the line. Not yet seen in a race.
- **Latest (2026-11-29)**: seven free fonts ship with every build (`assets/fonts`, OFL and Apache 2.0, with their
  licences), in every font list; not yet seen by hand in a built app. Before that, the steering bar (option) with an XInput controller's stick on Windows, smooth (seen by
  the user); the pedal bars swapped: brake left, throttle right.
- **Latest (2026-11-28)**: Quit TurboHUD when TSU quits, an option in Settings > Race (off by default); seen
  working by the user. Steering in the speed section (option, off by default): a bar below the speed whose marker
  swings with the wheels; not yet seen in a race (To try next).
- **Builds**: `tools/build_app.py` (PyInstaller) on each system: a Windows ZIP and a Mac disk image with
  the Rust reader, and a Linux `.tar.gz` built in Ubuntu 22.04 (`sh tools/build_linux.sh <version>`).
  The GitHub repository is public; releases come from a `v…` tag through the Actions workflow
  (draft release with all three, published by the user).

## To try next (most recent first)
- **My laps hidden before a race in Cockpit** (`fix/my-laps-before-race`): locked, TSU in a lobby or before the
  race: no My laps card; once a lap runs it shows.
- **Starting presets per screen size** (`feature/starting-presets-per-size`): a first start (no settings) at
  1920x1080 or 2560x1440: the five presets load with their styles, no sections on top of each other.
- **Cockpit head bar on two lines** (`fix/cockpit-head-text-size`): Cockpit Standings with three-letter names and few
  columns: RACE | LAP on the first line, the time left and the leader's lap on the second, large, the flag's box over
  both, the Standings no wider than its columns; with every column, one line as before.
- **The wheel changes no value** (`fix/no-wheel-on-values`): in move mode, turn the mouse wheel over a card's number
  boxes, lists and the Tint slider: the page scrolls, nothing changes; arrows and typing still do.
- **The lap on top with three-letter names** (`fix/standings-head-with-codes`): Standings with the codes on and few
  columns (or the narrow view): Cockpit's head bar words full size beside the flag box, Minimal's LAP 10/15 whole.
- **Three-letter names in Nearby cars** (`feature/nearby-driver-codes`): tick it on the Nearby cars card: codes in
  the preview and a race (also spectating), the box narrower, the same code as in the Standings; untick: wider again.
- **Three-letter names** (`feature/standings-driver-codes`): settings, Standings, tick **Three-letter names in the
  Standings (F1 style)**: codes in move mode's preview and in a race (also watching), the box narrower; add a line
  `ABC  <a driver's name>` to TurboMetrics' driver_codes.txt during a race: that driver shows ABC.
- **Banner text centred after its title** (`feature/banner-text-centred`): in Cockpit (every banner) and Broadcast
  (Fastest lap), a short driver name sits with its time in the middle of the card after the title box; no jitter.
- **X, Y, W, H on each card** (`feature/place-size-boxes`): on the Sections page, pick a section: the four boxes follow
  it as it is dragged; type X and Y (on a second screen too, and a grouped section: its group follows), W and H (a
  text section never under its text, the Standings in a race keep it), then Undo; also on the design screen.
- **Nearby cars: my class's leader on top** (`feature/nearby-class-leader`): in a race of several classes, the
  top row is the leader of your class (its overall place and its class tag P1), none while you lead it.
- **Cockpit Standings: rings and GREEN FLAG** (`feature/cockpit-standings-rings-green-flag`): in Cockpit with the
  Standings and Nearby cars, a race: the tires in both as Broadcast's ring with the letter (Tire wear on: lit round as far as they last);
  on the grid no flag box in the head bar, GREEN FLAG at its right as the lights go out, no green band or frame.
- **Options on the cards** (`feature/options-on-section-cards`): Sections page, click Standings, Nearby cars,
  Speed, Radar, Blue flag: each has its options under Options, and each still works; no Section options page.
- **Tint % slider** (`feature/tint-strength-slider`): a section's card, untick Global, drag the slider and type
  in the box: the section's tint follows; tick Global again: the Look page's strength.
- **Ctrl+S** (`feature/ctrl-s-saves-preset`): in move mode make a section taller, Ctrl+S, load another preset
  and back: still taller; Ctrl+S in another program untouched; the panel names the Race preset after a start.
- **Wider sections** (`feature/wider-sections-centred`): drag the left or right edge of a banner, a Cockpit
  card, Car status, the Standings and a plain text section: content in the middle; restart, load a preset.
- **Tint strength per section** (`feature/section-tint-strength`): Sections page, a section's card, the box
  beside Tint: 10 % and 90 % against global, in Classic (tint) and Broadcast/Cockpit (panel); save a preset.
- **Sections stay on screen** (`fix/sections-stay-on-screen`): drag a section, and a group, partly past the
  bottom (and a side) of the monitor and let go: it slides back wholly onto it; no jump while still dragging.
- **Analogue clock** (`feature/analogue-clock`): Sections page, Clock's card, tick Analogue: a round face,
  its box square at once; check it in each style, with Tint, resized, and after a restart.
- **Car status: Shows** (`feature/car-status-parts`): in the Sections page, Car status's card, untick some of
  Health, Tires, Fuel and Finish: Car status shows only the rest, its box fitted, in a race too; quit and start again.
- **Cockpit gauges** (`feature/cockpit-single-gauges`): in Cockpit, show Fuel, Fuel to finish, Tire wear and Car
  health: each a ring gauge as in Car status, filling as their bar did; also in move mode and one under another.
- **Gear white to red** (`feature/gear-white-to-red`): drive with Gear and revs on (Classic, Broadcast, Cockpit):
  the gear stays white through the green and yellow rev lights and glides to red as the red ones light.
- **Taller sections** (`feature/taller-sections`): in Cockpit and Broadcast, drag the bottom (and top) edge of a
  banner, a card (Race progress, My laps), Car status and Nearby: each grows, its content in the middle; save a
  preset, load another and back, restart: the height stays. A corner still sizes the text.
- **Added height kept** (`fix/kept-room-on-preset`): make Nearby cars and Car status taller at their bottom edge,
  save presets 1 and 2, load 3, then 1 and 2 again: the height stays; also after a restart and in a race.
- **Ungroup by letter, and Undo** (`feature/ungroup-by-letter`, on `fix/match-group-undo`): put sections in groups A
  and B; below the list, Ungroup B takes only B's out (A stays), Undo puts them back. In a race with the Standings,
  Undo goes back step by step (the count in the log falls) and is not taken back by the Standings' refit.
- **A group's letter in the Sections list** (`fix/group-badge-in-list`, `fix/group-letter-gap`): on Windows, put a
  section in a group (A to G): its letter shows whole at the right of its name, with a gap before the scroll bar.
- **Cockpit from the user's ideas** (`feature/cockpit-ideas`): set the Global style to Cockpit and drive a race, a
  hotlap and watch a replay: the delta bar as three pills (last lap with its number and gap, the bar, the delta);
  Speed and pedals (Gear and revs on) as the gearbox card with rev dots, KM/H, LAP and the fuel strip (with FINISH and the laps to spare at its right); My laps as
  the card with Current, Best, Last, Fastest and S1 to S3; the Standings' head bar (RACE, HOTLAP, LIVE, REPLAY with
  GREEN FLAG, YELLOW FLAG, FINISH) and the yellow band under a yellow flag; white badges, yours yellow; the radar's
  dotted face, its lines at your car's nose and tail, and the side bands reaching the middle line. Also the other
  sections: Race progress, Current lap, Delta to best and Clock as label-over-number cards, the banners with their
  title on a coloured box, Nearby on badges, the yellow flag under a head bar. Each box larger and smaller.
- **TSU's HUD hidden in every event** (`fix/hide-tsu-hud-in-races`): with Hide TSU's own HUD on, a race,
  qualifying, practice and a special event, one after another in one session: TSU's HUD goes as the lights go
  out (or a second after the grid where there are none). If it stays, send the log (lines "TSU's own HUD").
- **Fold the window** (`feature/panel-fold`): ▲ in its title bar folds it to its two bars; drag sections where it
  was, lock and open move mode again (still folded), ▼ opens it; tray Settings... while folded opens it.
- **The window's size and place kept** (`fix/panel-size`): drag its corner grip taller and the window aside, lock,
  open move mode again, then quit and start again: the same size and place each time.
- **A layout per HUD style** (`feature/style-layouts`): in move mode, Look > Global style from Broadcast to Classic:
  only the clocks stay on and a message says to place the sections; place a few, go back to Broadcast (its layout
  comes back), then Classic again (yours comes back). Quit and start again in between; Undo across a switch.
- **The window like the mockup** (`feature/menu-mockup-look`): Rajdhani and Orbitron, the title bar, switches, Lock
  HUD glowing. On each system: every page readable and nothing cut off at its right on first opening; the ↔ ↕ and
  🏁 buttons show their symbols; the switches sharp on a high-DPI screen.
- **Menu themes** (`feature/menu-themes`): the panel's Theme page; pick a few (Redline, Acid, Hot pink), quit and start
  again: it opens in the one picked. Every page readable in each (lists, number boxes' arrows, ticks, the tint
  slider); the Mac and Linux draw the style sheet their own way, so look there too.
- **One window** (`feature/one-window`): move mode's panel has the settings and the layouts as pages. Click
  through every page on each system (Hyprland: typing a preset name, focus); pick sections on the screen and in
  the list; tray Settings... opens move mode on Look; Fonts folder... ends move mode; a small laptop screen (the
  list scrolls, the bar stays).
- **Broadcast bars drain smoothly** (`feature/draining-bars`): in Broadcast, Car status's fuel, tire and health bars
  (and the pedals) empty inside their last lit block as the value falls, not a block at a time; rev lights unchanged.
- **Commands on Windows** (`feature/windows-commands`): with TurboHUD running from a build, `TurboHUD.exe --standings`
  (and `--director`, `--preset 1`, `--quit`) in a terminal or from AutoHotkey; a second start of TurboHUD switches the
  running one to move mode (before: a box saying it runs). How quickly the built exe answers a key.
- **The Cockpit dial with its box** (`feature/cockpit-dial-scale`): in Cockpit with Gear and revs on, make Speed and
  pedals' box larger and smaller (corner, edges, a preset from another screen): the dial, its text and the pedal bars
  grow and shrink with it, round, in the middle, the bars beside the ring.
- **The Penalties box in each style** (`feature/penalty-styles`): cut a shortcut in Broadcast and in Cockpit (and
  a jump start): their own look, the bar or ring draining; Classic's orange box with a thin bar along its bottom.
- **Broadcast Standings' heading strip** (`fix/header-strip-centre`): the lap, leader lap and time left in the
  middle of the red strip, also at a wide line spacing.
- **Standings drawing time** (`chore/standings-draw-speed`): in a race of 20, the log's "drawing by section"
  should show laptimes about a quarter lower than the 7.5-9.5 ms of 2026-12-08, the Standings looking the same.
- **Standings box after move mode on the grid** (`fix/preview-standings-room`): open move mode before a race of one
  car starts, close it; in the race the Standings' box ends with its panel (no room for an overall place).
- **Fuel in the Standings** (`feature/standings-fuel`): tick Settings > Standings > Columns > Fuel; in a race with
  fuel, a bar beside each tire ring that empties as TSU's own (Tab ×4). Online: are other cars' bars filled in?
- **Tire wear clockwise** (`fix/cockpit-dot-clockwise`): with Tire wear on, the worn part of the Cockpit's dots and
  the rings grows clockwise from the top as the race goes on.
- **A preset keeps its style** (`fix/preset-hud-style`): save a preset with the Global style on Broadcast (and a
  section on Cockpit), switch the Global style, load the preset: Broadcast back, the Cockpit section too. A preset
  saved before this leaves the style as it is until saved again.
- **Cockpit tire dots** (`fix/cockpit-tyre-dot`): the Cockpit Standings' compound dots about the Broadcast ring's
  size, the tires-left pie visible in them.
- **The director at the finish** (`feature/director-finish`): a replay's last lap with the Auto director on: from about
  30 s before the leader's finish a battle (kept) or the leader, from 7 s the leader, 1.6 s on the winner, then a
  battle or the cars about to finish (the log's `auto director: to ... (the finish: ...)`); a timed race too.
- **Tire letter centred** (`fix/tyre-letter-centre`): the Standings' compound letters (M and the others) in the
  middle of their rings, the same room either side.
- **Classes apart in the Standings** (`fix/class-gap`, the box's height `fix/class-gap-fit`): in a multi-class replay
  or spectating, Broadcast and Cockpit: a small gap at each class line, the watched driver's band clear of it, the
  last driver not cut off (on build .96 it was).
- **Tint strength by 1%** (`feature/tint-one-percent`): Settings > Look, the − and + buttons and the arrow keys move
  it 1% (the label says e.g. 67%), the sections' tint following.
- **Recording and Spectating presets** (`fix/watch-presets-win`): with a Recording choice under Load by itself, load
  another preset by hand during a replay; the next replay starts in the Recording one again (the log: `for this
  recording only`).
- **Shift+5 on Windows** (`fix/shift-5-held`): with the auto director on, spectate or play a replay: TSU should switch
  to the Shift+5 camera, not the 5 one (on build .93 it took 5).
- **Battle shots** (build 2026.12.07.6, `main`): at most 45 s on a battle, ended once the gap is over 0.6 s for 5 s or a pass
  has held 5 s; cars 0.1 s apart elsewhere take the camera at once (the log: `0.08 s apart`, `established`,
  `the longest`).
- **Shift+5 on the Mac** (build 2026.12.07.6, `main`): the director's start should switch TSU to the Shift+5 camera, not
  the 5 one. On build .5 the rest worked (replay bar, Space, Down turning the camera).
- **Auto director on the Mac** (build 2026.12.07.5; on .4 nothing turned: no Accessibility permission for the new
  build, and TSU's window not found, fixed): turn it on (Settings > Race or Ctrl+Shift+D); in System Settings >
  Privacy & Security > Accessibility remove TurboHUD and add it again, switched on; start TurboHUD again; spectate or play a replay: Shift+5 once, the camera turned
  with Down/Up (the log's `auto director:` lines), the replay bar clicked away inside TSU, the black cover over TSU
  on long moves. On Windows: no Right pressed first any more.
- **Overtake arrows** (`feature/standings-position-arrows`): in a race or a replay, each pass in the Standings turns
  the two drivers' numbers over to ▲ green and ▼ red and back after 3 s, smoothly, with the names not moving; in
  Classic, Broadcast, Cockpit (the badge turns) and Minimal; none at the start or when a driver joins.
- **Build 2026.12.07.93** (`main`, all merged 2026-12-07): in a replay with Hide TSU's own HUD on, the control bar
  clicked away and TSU's HUD hidden (`TSU's replay controls: clicked to close them`); with the auto director on,
  Shift+5 pressed once, a battle kept until it is over, then the highest one, with none the top class first; the
  bar clicked away after clicking back into TSU; the fuel Finish label steady from + to -.
- **Preset 2's Speed section** (the user, 2026-12-07: Ctrl+Shift+2 does not keep where the Speed section is): not
  looked into yet.
- **Build 2026.12.07.91**: in a race, in move mode, resize the Standings and Nearby
  cars: the size should stay (the log's `section ...: resized by hand to ...`); the gear gliding from white to yellow
  to red with the rev lights and back, in Broadcast and Classic.
- **Resizing on the Mac** (the Mac tester, 2026-12-07: most sections snapped back; their log had no trace of the
  drags): with a Mac build from `main`, a log of a few resizes: each should log `resized by hand at` and `to`; a
  section that still goes back shows where.
- **Hide TSU's own HUD on the Mac** (2026-12-07, needs a Mac build from `main`): with the option on, macOS
  should ask to allow TurboHUD under Accessibility at its start; once allowed (and TurboHUD started again), TSU's
  HUD should go about a second after the grid, and the log say `TSU's own HUD: hidden by TurboHUD`.
- **Build 2026.12.06.106** (`main`, all merged 2026-12-06): in the multi-class replay, lap 11's three-car fight shown
  from its front car with no black screen left on, the LMP cars in turn with the GT battles, the pace car never shown,
  nothing fast-forwarded; in an AI race no to and fro every 12 s and battle shots past 12 s (the log's `auto director:`
  lines); Nearby cars' box shorter in the lead and with the short list;
  TurboHUD quit and started again over a running TSU: `start TSU: TSU is already running`, Steam not asked.
- **Keep the watched driver shown** (2026-12-06): spectating or in a replay, the Watched driver banner should stay
  while the camera follows a driver and fade out when it turns away.
- **Tire wear on the compound rings** (2026-12-06, asked for by a player): an option, off by default; check in a race
  with tire wear that each car's ring empties as its tires wear and fills after a stop.
- Build 2026.12.06.94 (boxes fitted to the race's rows, the smooth Cockpit dial, Tint strength): the user found no
  issue; its log showed the same speed and memory as before (`docs/CHANGELOG.md`, 2026-12-06).
- **Start TSU with TurboHUD** (2026-12-06): works on Windows (test build 2026.12.05.90): the install window,
  TSU started through Steam from its last step and from the Start menu, TurboHUD quit 10 s after TSU
  closed. Left: the Mac (CrossOver bottle's Steam): ask the Mac tester.
Details of each: its entry in `docs/CHANGELOG.md` (earlier months in `docs/changelog/`). Checks on the Mac and Windows, and rare cases not yet seen:
backlog item 14.
1. **HUD styles** (`feature/hud-styles`): set Settings > Look > Style to each of Broadcast, Cockpit and Minimal and
   race: text readable over bright and dark tracks, boxes fitted to the new fonts, the bars, delta bar, banners and
   track map in each look. Then mix them per section in move mode (Style) and save a preset: it comes back as made.
   The user's mix: Standings Broadcast (own row lit, class strips in a multi-class race), Delta bar Cockpit (the card
   with lap, Last and Best; its box grows), Car status and speed Minimal (side by side: speed, gear under its dots, the running lap); Mid text, text sizes,
   columns, gear and steering options as in Classic. Car status in Cockpit: Health, Tires and Fuel as ring gauges in one
   panel, the rings in the bars' colours, Mid text centring them; Settings > Sections > Car status gauges one under
   another stacks them. The Fastest lap banner when a driver beats the race's fastest lap (not the first laps); in
   Broadcast the purple FASTEST LAP block. Race leader in Broadcast and
   Minimal: the title over the name, the winner's flag. Delta bar in Minimal: LAST
   and BEST under the delta. Speed in Cockpit: the
   dial's ring following the revs, red near the shift. Speed in Broadcast: the
   bottom bar, the delta block's colour, the pedal bars filling, the gear red near the shift.
2. **The watched driver at once** (`feature/watched-at-once`): in a replay, tick Show the watched driver at once and
   switch cars: the banner names each at once at full strength, then fades out; off, a second's wait and the fade in.
3. **Hidden while TSU is not in front** (`feature/hide-when-tsu-not-in-front`): in a race, Alt+Tab to a browser:
   the HUD goes within a quarter second and comes back with TSU; the settings window opened from the tray keeps it;
   move mode always shows it; on Hyprland the same on another workspace. On the Mac, turn it on and check TSU in
   CrossOver counts as TSU (then it can be on by default there).
4. **Installing** (`feature/install-wizard`, `fix/install-window-main-screen`, `feature/run-installed-copy`): a
   build started from the unpacked folder opens the install window in the middle of the main screen, and once
   installed, the same download started again starts the installed copy with no window; Install shows a progress
   bar, then "TurboHUD is installed", and the installed copy is placed on Hyprland and has its shortcuts;
   Install puts it in `~/.local/share/TurboHUD` (Windows `%LOCALAPPDATA%\Programs\TurboHUD`, Mac Applications),
   in the app menu or Start menu, and starts it; the tray says "TurboHUD is running". Then Uninstall TurboHUD… in
   the tray menu or `--uninstall` (with and without the settings tick): entries gone, the folder gone once it
   has quit; Windows' Settings > Apps lists it and uninstalls. On Linux, the copied launch option works in Steam.
   On Windows and the Mac not yet tried at all.
5. **A pit stop in the Gap** (`feature/pit-in-gap`, with `fix/gap-colour`): in a race, a car in the pits shows
   `PIT 23.4` in yellow in the Gap and `(4.20s)` in the Last lap, Best unchanged; with only Name, Gap and Last both
   show; nothing moves. While watching with Best off, the fastest driver's Gap stays white.
6. **Standings' box width** (`fix/standings-box-width`): in a race without clan tags the box ends right after its
   last column, in the full and the narrow view; with a tagged driver joining, it widens once and stays. Names,
   lap times and pit stops move nothing.
7. **Standings' narrow view** (`feature/standings-narrow-view`): in a race, Ctrl+Shift+S: the Standings shrink to the
   narrow view's columns (Gap by default) and back; on the Mac and on Hyprland too (on Hyprland, `hyprctl binds`
   lists CTRL+SHIFT+S as TurboHUD's while it runs).
8. **Lap colours** (`feature/lap-colours`): in a race, the Standings' Last lap purple, green or yellow until the
   driver's next lap; the Current lap white, then the lap just done in its colour for 6 s after the line.
9. **The controller on Windows** (`feature/stick-steering`): an XInput controller's stick seen smooth (2026-11-29).
   Still to see: the pedal bars following its triggers, and the log's `steering values seen:` with `controller:` and
   `keyboard:` from TSU's own flag (a session started after that change). A Steam Controller stays in thirds.
10. **Sections whole on Hyprland**: start TurboHUD with ordinary windows on the screen (no game), and again over TSU;
   every section shows whole, in move mode and locked (was only a corner of each).
11. **A preset load on Hyprland**: Ctrl+Shift+1 to 5 in a race, the HUD should no longer freeze (was 1.2-1.4 s, the
   log's `slow frame` lines after `preset N loaded`); `Hyprland: no batches` in the log means it went one by one.
12. **TurboHUD's memory** (backlog item 10): a session started as `TURBOHUD_TRACE_MEMORY=1 sh run_turbohud.sh`;
   the `memory grew:` lines say where Python's slow rise is. Windows levels off (2026-11-28); the Mac in a long race.

Seen working in races by the user (2026-11-28): font buttons, radar zoom, steady standings, the preset in use
in the layouts window, the colours, Car status, Ungroup all, a preset kept for the session, Race Director mode
(battle warning, watched driver), presets loading by themselves, a font per section and preset, banners, tire wear;
then tick boxes on Linux, Quit TurboHUD when TSU quits, the settings window's buttons on Linux, race reads on
Linux with many cars, the customization folder in the built Mac app.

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
