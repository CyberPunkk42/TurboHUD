# TurboHUD: where things stand

Kept short: the state now and what to do next. Every change, with how it was checked, is in
`docs/CHANGELOG.md`; open work in `docs/BACKLOG.md`; how it works in `docs/HOW_IT_WORKS.md`.

## Current state (2026-12-16)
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
  bars, fuel, fuel to finish, tires, health, vehicle status (those four in one box), slipstream, speed with
  pedals, Nearby cars, Session points (off at first), Standings, blue and yellow flags, penalties, the race leader banner, the battle
  warning (while watching), the watched driver (while watching), the fastest lap banner, radar, track map, clock (a compass is built, hidden for now: backlog
  item 13). In the lists DNF (retired), DSQ (disqualified), both TSU's own flags, and AFK (idle a minute);
  the time left counts from lights out.
- **Layout**: tight boxes, groups that move and size together (Ungroup all), Centre, Undo and Redo, text
  sizes per section, a grid, five named presets (Ctrl+Shift+1 to 5) and a preset per kind of event (one
  loaded by hand kept for the session), shipped layouts per screen size and five starting presets (all the
  user's own designs), Export and Import, the design screen, one's own fonts (a global one, and per section
  and per preset), six HUD styles (Classic, Broadcast, Cockpit, Minimal, Broadcast Pro, Turbo; per section too), each global style
  with its own layout (2026-12-09), move mode's one window (pages Sections, Look, Theme, Colours, Section
  options, Race, Layouts; since 2026-12-08, in one of 12 neon colour themes, kept; since 2026-12-09 as the
  chosen mockup, Rajdhani and Orbitron, Show switches, Lock HUD; its size and place kept, foldable to its two
  bars), the preset in use shown below its page list.
- **Colours**: colour-blind friendly colours (Okabe-Ito) for every section or those chosen, never the flags;
  TSU's Legacy colours for the car sections' bars; the settings are pages of move mode's window (Look, Colours,
  Section options, Race).
- **Latest (2026-12-12)**: the Cockpit dial's pedals as arcs inside its ring (BRAKE, THROTTLE), the Standings'
  points counting up with a green glow, team colours from shared clan tags in races without classes, Section borders
  (off by default), the Cockpit radar brighter with its face as Tint, the Cockpit list head always on two lines, My
  Laps' sector bars stretching with the box, more room at the lists' edges, the tire change following the event's
  change time with its seconds left. Released as v2026.12.12 (the first release since v2026.12.05.12); not yet
  seen by hand (To try next).
- **Latest (2026-11-20 and 21, Windows)**: Ungroup all; Vehicle status; the car sections' text size kept with many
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
  the "Windows protected your PC" warning (not signed). Installing seen working by the user on Windows and the Mac (2026-12-10).
- **Latest (2026-12-11)**: battle shots end once a driver is 0.5 s or more away for 5 s, after 30 s with no swap of
  places, or once a pass has held 5 s (45 s at most and 0.6 s until 2026-12-11); cars 0.1 s apart take the camera;
  Shift+5 held on the Mac. The new limits not yet seen in TSU.
- **Latest (2026-12-07)**: the auto director on the Mac too (Quartz keys and click, the Accessibility permission),
  and Down/Up as its only keys everywhere (no Right tried first). Seen working by the user (2026-12-10).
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
  Broadcast Standings, Cockpit delta card and Minimal Vehicle status and speed laid out as in the concepts, and the
  Cockpit Vehicle status as ring gauge cards, the Minimal speed side by side with the running lap, the Broadcast
  speed as the TV bottom bar (lap, delta block, gear and speed under segment lights, THR and BRK), the Cockpit
  speed as a dial (the gear in a ring of the revs), the Minimal delta with LAST and BEST under it, the
  Broadcast Vehicle status under CAR (name left, value right), the Minimal Standings in capitals with faint positions, the lap and
  time left on top of the styled Standings, Cockpit's square position badges (clear of the class lines), the Cockpit Vehicle status box
  as large as its panel, the
  Cockpit Standings' class-colour position badges, the
  race leader banner as in the concepts in Broadcast (P1 block) and Minimal, and a Fastest lap
  banner (the Broadcast TV pill in that style). Seen working by the user (2026-12-10).
- **Latest (2026-12-06)**: Hide TSU's own HUD (Settings > Race, on by default, Windows): TurboHUD presses Space,
  TSU's own key, once a race while TSU's HUD shows and TSU is in front. Seen working by the user (build 2026.12.06.91,
  a race driven and one spectated): hidden at each event's start, Space by hand left alone.
- **Latest (2026-12-06)**: spectating, the car TSU's spectator camera follows is read as yours, as in a replay:
  every section shows for it (speed, slipstream, laps, delta, vehicle status). Seen working by the user (same build).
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
  Gap, the time standing in brackets in the Last lap, Best unchanged; the Gap never purple. Seen working by the user (2026-12-10).
- **Latest (2026-12-04)**: the Standings' box ends at its last column: room for a clan tag or the overall place
  only when the race has one, only ever wider within a race. Not yet seen in a race.
- **Latest (2026-12-04)**: the Standings' narrow view: Ctrl+Shift+S (or `--standings`, or its tick in Settings >
  Sections) switches to the columns ticked for it and back. Seen working by the user (2026-12-10).
- **Latest (2026-12-04)**: lap colours: the Standings' Last lap purple, green or yellow; the Current lap white, and
  the lap just done in its colour for 6 s after the line. Seen working by the user (2026-12-10).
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
- **Text edges and the Pit stop's last details** (`feature/turbo-edge-and-stop`): Turbo with the tint at 0 and at 25 on a
  bright track: a dark edge round the letters. A stop with damage: the green line climbs the car, the pit lane's line
  fills up, **GO** when all is done in the box, **DONE** on the way out.
- **The Turbo dash as its concept** (`feature/turbo-dash-dials`): a race: the lap always beside the speed, the throttle and
  the brake as rising bars with their percentage; **Turbo dial** swaps the dial in it. On the Mac every Turbo section is
  now in its own wide letters: look at each once more, its box may need a drag. A dash sized before: drag a corner.
- **The Pit stop's other layouts** (`feature/pit-stop-layouts`): a whole stop with **Turbo layout** on **Strip**, and one in
  the Cockpit style, in an event with compounds and one without.
- **The Lap line** (`feature/lap-line`): turn it on on the Sections page, a race: each dot moves evenly and passes Start as
  the car crosses the line, the places right, a lapped car blue; its box dragged wider; a replay, spectating, hotlapping.
- **The Pedal graph** (`feature/pedal-graph`): turn it on on the Sections page, a race: both pedals move as you press them,
  the 10 seconds scroll without a hitch; a replay paused (it stands still) and the camera on another driver (it starts again).
- **Pedals and fuel on the Turbo dials** (`feature/turbo-dials-pedals`): each **Turbo dial** that is **alone** in a race: the
  pedals move, the fuel reads under it, the Needle has the gear; **Pedals and fuel** off: the plain dial. A dial in a box
  sized before is drawn smaller to fit the fuel: drag a corner.
- **The Turbo speedometers** (`feature/turbo-speedometers`): move mode, Speed and pedals' card: each **Turbo dial** on the
  track (the needle smooth, the numbers right for a fast car), **Dial colours** with a set and with your own three.
- **The Turbo style** (`feature/turbo-style`): Look page, HUD style Turbo, its sections placed (it starts with the clocks
  alone, as each style). A race: the running lap and the sectors on My laps, the car's light and tire bars on Vehicle
  status, the banners, the radar's sectors beside a car, the lists with your row lit; the dash (gear, revs, pedals, fuel) and
  the large Pit stop through a whole stop (its boxes made larger: it is a tall card). The concepts' dark cards need a Tint
  strength of about 50. Then a palette, the tint at 0 and 100, and the Mac and Linux (its font). After it: only the
  livery on the car is left of backlog 21.
- **The car in the Pit stop section** (`feature/pit-stop-car`): seen right in four races by the user (2026-12-16); an online
  race with other cars is what is left.
- **Fuel and tire laps** (`fix/compounds-and-wear`): the laps on Fuel, Tires and the Pit stop box come after the second
  lap and stay after a stop; in an event with soft and medium tires the Standings' rings say S and M.
- **Pit stop** (`feature/pit-stop-box`): its Show on, a race with fuel, tire wear and 2 or 3 compounds: the box comes up in
  the pit lane; in the box steer left and right: **picked** moves to the compound TSU shows; the seconds reach 0 as TSU's
  gauges fill; the box goes 6 s after the exit. The log's `tires: named` line gives the compounds' names.
- **Short hints** (`feature/hints`): during a race press Space: at the top, for 6 seconds, that Space hides TSU's HUD;
  press it again: the hint never comes back. A replay with the Auto director off: after 3 seconds the one on
  Ctrl+Shift+D. Neither takes the keyboard from TSU.
- **The auto director's layout** (`feature/director-layout`): a replay or a spectated race, Ctrl+Shift+D: the Recording
  preset comes; off again: the one for the event (nothing moves where it is the same preset).
- **Tire wear for each section** (`feature/nearby-fuel`): Tire wear in the Standings and Tire wear in Nearby cars each on
  their card: one on and the other off in a race with tire wear; spectating, Nearby cars has its tire rings.
- **Fuel in Nearby cars** (`feature/nearby-fuel`): its card's option on, a race with fuel: a bar beside each tire ring,
  the same as in the Standings; in an event without fuel no bar and no room for it.
- **The track map's tint** (`fix/map-tint-strength`): move mode, the Track map's **Tint %** (and the Look page's Tint
  strength): its dark square gets lighter and darker at once, in every style.
- **The blue flag names the car** (`feature/blue-flag-card`): being lapped: a blue card with the car's place and its
  driver below it, readable from the moment it fades in, gone once the car is past.
- **A long refuelling** (`fix/tire-change-done`): a stop where refuelling outlasts the tire change: once the tires are
  done, Tires shows its laps again, not "change 0.0s".
- **Nearby cars with few cars ahead** (`fix/nearby-empty-top`): in the lead, its box begins at the first car shown, with
  nothing behind the empty rows over it; your row stays in its place as cars come and go.
- **Final lap** (`feature/final-lap`): a race by laps and a timed one: "Final Lap - leader" in the Race leader banner
  for 6 s as the leader starts the last lap, or as the time runs out; Cockpit: the Standings' green box turns to a
  white FINAL LAP until FINISH, yellow under a yellow flag; whether it comes at the same moment as TSU's own message.
- **A widened banner fading** (`fix/banner-fade-widened`): the fastest lap banner (or the race leader's), its box made
  wider by hand: it fades in and out in its place, whole, with no jump to the right.
- **No window shadow on the Mac** (`fix/mac-no-window-shadow`): with Section borders off, no dark line round the
  sections on the Mac, locked and in move mode; only the Mac tester can see it.
- **Cockpit Nearby cars without the band** (`fix/nearby-no-own-band`): your row marked by its yellow badge and name only,
  every row the same height; the Standings' band a whole row tall with the name in its middle.
- **Section borders really off** (`fix/borders-off-once`): after updating, no line round the Cockpit sections (Nearby
  cars, the Standings) and no orange outline round the Cockpit Penalty box; ticking **Section borders** brings both
  back and stays.
- **Section borders off by default** (`fix/borders-off`): a fresh start shows Cockpit's cards with no line round
  them; **Section borders** on the Look page brings it back.
- **Pedals in the Cockpit dial** (`feature/cockpit-pedal-arcs`): Cockpit, Speed and pedals with Gear and revs: the
  brake (red, left) and throttle (green, right) as arcs inside the gear's ring, BRAKE and THROTTLE readable.
- **Brighter Cockpit radar** (`fix/radar-brighter`): in a race, Cockpit: no dark face at first (its Tint brings it
  back), the lines, dots and cars brighter, the cars outlined firmly; on light and dark roads.
- **More room in the lists** (`fix/list-room-more`): the Standings with more room under the last row, Nearby cars
  under its last and over its first.
- **Team colours from clan tags** (`feature/team-tags`): a race of one class with two or more drivers sharing a tag:
  their tag in a colour (Standings, Nearby cars), the strip (Broadcast) or badge (Cockpit); the option off: none.
- **Points coming in** (`feature/points-animation`): a session of several events, the Standings' Pts column as drivers
  finish: the total counts up in about a second, the (+N) green then fading over 3 s.
- **Sector bars stretch** (`fix/sector-bars-stretch`): Classic style, move mode: drag My laps' right edge out: the
  sector bars reach across the wider box, the text stays its size in the middle.
- **Card scroll bar** (`fix/card-scroll`): move mode, Sections page: a short card (Radar) has no scroll bar; a long
  one scrolls only to its last option, with a little room under it.
- **Cockpit head bar on two lines** (`feature/cockpit-head-two-rows`): the Cockpit Standings, wide or narrow: the
  event and lap on top, the time left and the leader's lap under them, always.
- **Radar tint** (`fix/radar-tint`): the Cockpit radar's card in move mode: **Tint** off, no dark face (dots and lines
  only); **Tint %** makes the face lighter or darker; an older settings file keeps the face on.
- **Room under the lists** (`fix/list-bottom-room`): the Standings and Nearby cars, in a panel style: a little more
  room under the last row, so it no longer looks cut off.
- **Arrows in Nearby cars** (`feature/nearby-arrows`): a pass in a race: the green and red arrows turn in Nearby cars
  as in the Standings, for the same drivers; **Overtake arrows in the Standings and Nearby cars** off: neither.
- **Borders optional** (`feature/border-option`): the Look page's **Section borders** off: no line round the Cockpit
  cards; a section's own **Border** (On, Off, Global) on its card beats it; a preset keeps each section's.
- **Points in the Standings** (`feature/standings-points`): in a session of several events, the Standings' **Pts**
  column fills as each driver crosses the line: the new total and this event's points, `55 (+25)`.
- **Size within the screen** (`fix/size-within-screen`): move mode, a section's card: type a W or H larger than the
  room to the screen's edge: the section stops at the edge and the box shows the number it got.
- **Radar band** (`fix/radar-band`): the Cockpit radar in a race: a band only for a car beside you (red alongside,
  yellow half a length off), none for the car ahead in a corner or one right behind, and no blinking; with
  **Cockpit radar: bands and lines** off (the radar's card), the plain radar in Cockpit.
- **Session points** (`feature/session-points`): in a session of several events, turn on Session points in move
  mode's Sections: the leader, the drivers around you with points so far and this event's in green, the gaps; the
  log's `session: event N of M, ... points (...)`; the green part gone once the event is over.
- **No map in Soccer** (`fix/soccer-map`): a Soccer event (the maps with balls): no track map, the log's
  `event type: ... TS.SoccerEventMode from its logic TS.SoccerLogic`.
- **Gears in the middle** (`fix/gear-centre`): with Gear and revs on, shift through 1 to 6, N and R in each style:
  each gear in the middle of its place (the 1 sat left of it).
- **Memory on the Mac** (`fix/hidden-window-surfaces`): a replay with the auto director, move mode once and back:
  TurboHUD's memory in the log (`memory: TurboHUD`) about 400 MB rather than 750; the black cover and move mode's
  grid and sections show as before each time.
- **Fuel to finish in a replay** (`fix/fuel-finish-on-camera-change`): a replay with fuel, the auto director on: after
  each camera change Finish fits the race (or shows `Finish -` for a car not yet a lap in), not jumps to large numbers.
- **Black cover on the Mac** (`fix/mac-director-cover`): a replay with the auto director: a move past two cars or more
  goes black for a moment, the HUD staying above it.
- **Shorter battle shots** (`fix/director-battle-shots`): a replay with the auto director: a battle shot ends once a
  driver is 0.5 s away (for 5 s) or after 30 s with no swap of places; the log says `no swap of places in 30 s`.
- **Battle in class** (`fix/battle-class-place`): a multi-class replay, a battle in the second class: "Battle for P1
  in <class>", then "Battle for P9 overall", in turn; the longer title fits in Cockpit and Broadcast Pro.
- **Accessibility settings** (`feature/open-accessibility-settings`, the Mac): Race page, the button: System Settings
  at Accessibility and TurboHUD selected in Finder; with the permission off, a click on the notice does the same.
- **Show switch picks** (`fix/show-switch-selects-section`): in move mode's Sections page click Radar's switch: Radar's
  name lit and its options shown; None and All leave the section picked as it was.
- **No Accessibility notice** (`fix/key-access-warning`, the Mac): with TurboHUD switched off under Privacy &
  Security > Accessibility, watch a replay: a notice from the menu bar icon, "TurboHUD cannot press keys in TSU",
  once; its tooltip says the same.
- **Tick boxes on the Mac** (`fix/tint-slider-overlap`): in move mode, Sections, Nearby cars: Tint % with Global and
  the slider apart; Vehicle status: Shows' Health, Tires, Fuel and Finish with gaps between them.
- **Delete a preset** (`fix/delete-preset-clears-all`): name preset 3, pick it under Load by itself for Race, Delete
  it: its name box empty, Race on Off; Undo: name and choice back, and its colours.
- **Load design…** (`feature/import-into-design`): Design for 1920x1080, Save design…, Design again, Load design… the
  saved file: its sections in the frame, the label naming it; Undo takes it back.
- **Square selection frame** (`fix/square-selection-frame`): click a section in move mode: its yellow frame has
  square corners.
- **Design label** (`fix/design-label-outside-frame`): Design for 3840x2160 on a smaller screen: the label above the
  yellow frame, not over the sections; Design for this screen's own size: inside for 5 seconds, then gone.
- **Design grid** (`fix/design-grid-in-frame`): on the Layouts page, Design for 1920x1080 on a bigger screen: the grid
  only inside the yellow frame, its middle line on the frame's middle; Cancel brings it back over the whole screen.
  The panel's badge says DESIGN MODE · 1920x1080 meanwhile, and the frame's label is readable. Load the Recording
  preset first: Design starts from its sections, fitted to the size, the label saying "from preset … Recording".
- **Select several sections** (`feature/select-several-sections`): in move mode, Ctrl+click (Cmd+click on the Mac)
  three sections, then Group selected or Ctrl+G; Ctrl+click one away and Ungroup selected or Ctrl+Shift+G; Undo each.
  On Hyprland too: a Ctrl+click must not start a drag there.
- **Preview winner** (`fix/winner-preview-wording`): the Race leader's 🏁 line in move mode's panel says it is only a
  preview; its tooltip that the banner turns to Race Winner by itself.
- **Checkered flags** (`feature/checkered-flags-finished`): at a race's end, each driver who crosses the line gets a checkered
  flag in place of their country's, in the Standings and Nearby cars (any style).
- **Vehicle status per preset** (`fix/vehicle-status-items-per-preset`): set the Race preset's Vehicle status to Health
  and Tires and save it; the Spectating preset (saved again with all four) keeps all four; loading each brings its own.
- **Update while running** (`fix/update-while-running`): with the installed TurboHUD running, start a newer download's
  TurboHUD.exe: Update TurboHUD asks; Quit it and update quits it and shows the install window with Update; No changes
  nothing. The same version started again still switches the running one to move mode.
- **The yellow band says where** (`fix/standings-yellow-flag-sector`): Cockpit Standings under a yellow flag: the band at
  the foot reads YELLOW FLAG · SECTOR n once (or CAR STOPPED AHEAD · SECTOR n).
- **Mac: TSU crashed after the HUD was locked** (a tester, 2026-12-10, CrossOver): the replay search made gentler
  (`fix/replay-search-lighter-macos`, needs the reader rebuilt). Not shown to be the cause: get TSU's
  `Player.log` / `Player-prev.log` (bottle, `AppData/LocalLow/Turbo Sliders/Unlimited`) from right after a crash,
  the time, and whether locking alone does it (locking hands the focus back to CrossOver's TSU).
- **Broadcast Pro** (`fix/broadcast-pro-clock-label`): the style renamed from Broadcast 2; widen the Clock by hand: LOCAL stays on its red tab at the left, the time at the right.
- **Live battles** (`feature/battle-live`): watch a replay in Broadcast or Broadcast Pro: the Battle banner with the
  live gap, the overtake, and it fading once the passer is 0.5 s ahead.
- **Class rows and the Lines % box** (`fix/class-rows-and-lines-box`): a multi-class race's Standings in Broadcast Pro
  (each class's P1 whole, its line between the strips); the Lines % box at 225.
- **Everything shown** (`fix/sections-show-everything`): Vehicle status (was Car status) at the size you set, with
  two and four items, its last bar there; Draft with two cars drafting; the Standings in a short box.
- **Broadcast Pro banners** (`feature/broadcast2-banners`, on top of `fix/broadcast2-details`): the Race leader with
  its raised red tab, the Fastest lap outlined with a stopwatch; in a race, and the winner's flag.
- **Broadcast Pro details** (`fix/broadcast2-details`): the Standings' first and last place whole, the own row yellow,
  the Yellow flag a rectangle, WATCHING and FASTEST LAP inside their blocks; in a race at your text size.
- **Broadcast Pro telemetry** (`feature/broadcast2-telemetry`): the style now named Broadcast Pro; Vehicle status, Health,
  Fuel, Tires, Fuel to finish and Draft with their names on slanted tabs, the Clock with LOCAL; in a race (bars
  draining, Draft with drafting cars), in a palette, and with a size set by hand.
- **Style colours** (`feature/style-palettes`): Look > STYLE COLOURS: pick palettes for Broadcast Pro,
  Broadcast and Cockpit (neon ones too: Neon city's blocks gold), mix Accent and Panel swatches, Reset; save a preset
  with colours, load another and back; export a layout and import it; restart: the colours kept.
- **Sizes set by hand kept** (`fix/kept-hand-size`): drag Vehicle status's bottom edge to the height you want, save
  preset 1, load preset 2 and 1 again, also in an event without fuel: the height stays. The same for a side edge and
  for the Standings and Nearby cars with fewer cars; a corner drag lets the box follow its text again.
- **Broadcast Pro** (`feature/broadcast-style-2`): Look > Global style > Broadcast Pro (it starts
  with the clocks alone: place its sections), and per section on the Sections page. Over a bright and a dark
  track: the angular panels with the red rail; the leader banner (and RACE WINNER with the checkered flag), the
  fastest lap (purple block), a battle (POSSIBLE OVERTAKE after the names) and the watched driver while spectating;
  long and short names; the Standings (own row faint red), Vehicle status, the lower bar's modules, the penalty box,
  the yellow flag; Tint strength and a section's Tint %; a preset saved and loaded, Export and Import, Undo; at
  1920x1080 and 2560x1440, and Broadcast looking as before.
- **Lock after designing** (`fix/lock-after-design`): Layouts page, pick another size and Design, then Save design… (and once
  Cancel, once Lock HUD straight from the design screen): your own layout comes back, and Lock HUD (or
  Ctrl+Shift+L) locks, the panel gone; the log says `layout: own layout back after designing`, then `locked`.
- **Cockpit's YELLOW FLAG box for one car** (`fix/cockpit-yellow-one-car`): in Cockpit, a yellow flag for a single
  car: the YELLOW FLAG box shows at once with the name (before, only once a second car joined); hotlapping alone,
  the Cockpit Standings' head bar shows too.
- **My laps hidden before a race in Cockpit** (`fix/my-laps-before-race`): locked, TSU in a lobby or before the
  race: no My laps card; once a lap runs it shows.
- **Starting presets per screen size** (`feature/starting-presets-per-size`): a first start (no settings) at
  1920x1080 or 2560x1440: the five presets load with their styles, no sections on top of each other.
- **The lap on top with three-letter names** (`fix/standings-head-with-codes`): Standings with the codes on and few
  columns (or the narrow view): Cockpit's head bar words full size beside the flag box, Minimal's LAP 10/15 whole.
- **Banner text centred after its title** (`feature/banner-text-centred`): in Cockpit (every banner) and Broadcast
  (Fastest lap), a short driver name sits with its time in the middle of the card after the title box; no jitter.
- **Nearby cars: my class's leader on top** (`feature/nearby-class-leader`): in a race of several classes, the
  top row is the leader of your class (its overall place and its class tag P1), none while you lead it.
- **Cockpit Standings: rings and GREEN FLAG** (`feature/cockpit-standings-rings-green-flag`): in Cockpit with the
  Standings and Nearby cars, a race: the tires in both as Broadcast's ring with the letter (Tire wear on: lit round as far as they last);
  on the grid no flag box in the head bar, GREEN FLAG at its right as the lights go out, no green band or frame.
- **Wider sections** (`feature/wider-sections-centred`): drag the left or right edge of a banner, a Cockpit
  card, Vehicle status, the Standings and a plain text section: content in the middle; restart, load a preset.
- **Tint strength per section** (`feature/section-tint-strength`): Sections page, a section's card, the box
  beside Tint: 10 % and 90 % against global, in Classic (tint) and Broadcast/Cockpit (panel); save a preset.
- **Sections stay on screen** (`fix/sections-stay-on-screen`): drag a section, and a group, partly past the
  bottom (and a side) of the monitor and let go: it slides back wholly onto it; no jump while still dragging.
- **Analogue clock** (`feature/analogue-clock`): Sections page, Clock's card, tick Analogue: a round face,
  its box square at once; check it in each style, with Tint, resized, and after a restart.
- **Vehicle status: Shows** (`feature/car-status-parts`): in the Sections page, Vehicle status's card, untick some of
  Health, Tires, Fuel and Finish: Vehicle status shows only the rest, its box fitted, in a race too; quit and start again.
- **Cockpit gauges** (`feature/cockpit-single-gauges`): in Cockpit, show Fuel, Fuel to finish, Tire wear and Health
  : each a ring gauge as in Vehicle status, filling as their bar did; also in move mode and one under another.
- **Gear white to red** (`feature/gear-white-to-red`): drive with Gear and revs on (Classic, Broadcast, Cockpit):
  the gear stays white through the green and yellow rev lights and glides to red as the red ones light.
- **Taller sections** (`feature/taller-sections`): in Cockpit and Broadcast, drag the bottom (and top) edge of a
  banner, a card (Race progress, My laps), Vehicle status and Nearby: each grows, its content in the middle; save a
  preset, load another and back, restart: the height stays. A corner still sizes the text.
- **Added height kept** (`fix/kept-room-on-preset`): make Nearby cars and Vehicle status taller at their bottom edge,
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
- **Broadcast bars drain smoothly** (`feature/draining-bars`): in Broadcast, Vehicle status's fuel, tire and health bars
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
- **Overtake arrows** (`feature/standings-position-arrows`): in a race or a replay, each pass in the Standings turns
  the two drivers' numbers over to ▲ green and ▼ red and back after 3 s, smoothly, with the names not moving; in
  Classic, Broadcast, Cockpit (the badge turns) and Minimal; none at the start or when a driver joins.
- **Build 2026.12.07.93** (`main`, all merged 2026-12-07): in a replay with Hide TSU's own HUD on, the control bar
  clicked away and TSU's HUD hidden (`TSU's replay controls: clicked to close them`); with the auto director on,
  Shift+5 pressed once, a battle kept until it is over, then the highest one, with none the top class first; the
  bar clicked away after clicking back into TSU; the fuel Finish label steady from + to -.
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
- **Tire wear in the Standings** (2026-12-06, asked for by a player): an option, off by default; check in a race
  with tire wear that each car's ring empties as its tires wear and fills after a stop.
- Build 2026.12.06.94 (boxes fitted to the race's rows, the smooth Cockpit dial, Tint strength): the user found no
  issue; its log showed the same speed and memory as before (`docs/CHANGELOG.md`, 2026-12-06).
- **Start TSU with TurboHUD** (2026-12-06): works on Windows (test build 2026.12.05.90): the install window,
  TSU started through Steam from its last step and from the Start menu, TurboHUD quit 10 s after TSU
  closed. Left: the Mac (CrossOver bottle's Steam): ask the Mac tester.
Details of each: its entry in `docs/CHANGELOG.md` (earlier months in `docs/changelog/`). Checks on the Mac and Windows, and rare cases not yet seen:
backlog item 14.
1. **The watched driver at once** (`feature/watched-at-once`): in a replay, tick Show the watched driver at once and
   switch cars: the banner names each at once at full strength, then fades out; off, a second's wait and the fade in.
2. **Hidden while TSU is not in front** (`feature/hide-when-tsu-not-in-front`): in a race, Alt+Tab to a browser:
   the HUD goes within a quarter second and comes back with TSU; the settings window opened from the tray keeps it;
   move mode always shows it; on Hyprland the same on another workspace. On the Mac, turn it on and check TSU in
   CrossOver counts as TSU (then it can be on by default there).
3. **Standings' box width** (`fix/standings-box-width`): in a race without clan tags the box ends right after its
   last column, in the full and the narrow view; with a tagged driver joining, it widens once and stays. Names,
   lap times and pit stops move nothing.
4. **The controller on Windows** (`feature/stick-steering`): an XInput controller's stick seen smooth (2026-11-29).
   Still to see: the pedal bars following its triggers, and the log's `steering values seen:` with `controller:` and
   `keyboard:` from TSU's own flag (a session started after that change). Since 2026-12-15 the Steam Controller
   too (`feature/controller-button`): with TSU running, its pedals and steering smooth, and **Controller button
   for the narrow view** (the Standings' card): Set…, press, then in a race the button switches the view.
5. **Sections whole on Hyprland**: start TurboHUD with ordinary windows on the screen (no game), and again over TSU;
   every section shows whole, in move mode and locked (was only a corner of each).
6. **A preset load on Hyprland**: Ctrl+Shift+1 to 5 in a race, the HUD should no longer freeze (was 1.2-1.4 s, the
   log's `slow frame` lines after `preset N loaded`); `Hyprland: no batches` in the log means it went one by one.
7. **TurboHUD's memory** (backlog item 10): a session started as `TURBOHUD_TRACE_MEMORY=1 sh run_turbohud.sh`;
   the `memory grew:` lines say where Python's slow rise is. Windows levels off (2026-11-28); the Mac in a long race.

Seen working in races by the user (2026-11-28): font buttons, radar zoom, steady standings, the preset in use
in the layouts window, the colours, Vehicle status, Ungroup all, a preset kept for the session, Race Director mode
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
