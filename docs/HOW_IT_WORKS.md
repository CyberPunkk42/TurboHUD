# How TurboHUD works

TurboHUD is an overlay for Turbo Sliders Unlimited (TSU): small see-through boxes on
top of the game that show race information the game does not show itself, or not as
clearly. This document explains what it shows, where the data comes from, and what it
does (and does not do) to the game, to your RAM and to your system; then, for developers, why it
is built with Python and Qt, how it is built and shipped, the rules for the overlay and where
everything is in the code.

Live race data works on Linux (the native TSU build), on macOS (TSU in
CrossOver; see "On macOS" below) and on Windows (see "On Windows" below). The rest of this
document describes Linux where they differ.

## What it shows

Each part of the HUD is its own box ("section"). In move mode you drag, resize, hide,
group and centre them; their places are saved. In move mode each section has a window of
its own. Locked, clicks go through all of them to TSU; only while a race is watched a
separate see-through window over the Standings' drivers takes them (`overlay/watch_rows.py`,
`step_watch_rows` in `app.py`: with TSU in front, never while driving), and the auto director turns the
camera (`AutoDirector.watch`). While locked, on the Mac, all of them are drawn in one see-through window per
screen instead: every window above the game costs it frames (17 windows took a Mac from
120 to 85 FPS, one window with the same boxes to 115). `TURBOHUD_ONE_WINDOW=0` turns this
off. On Linux and Windows each section keeps its own window for now.

| Section | What it shows |
|---|---|
| Race progress | Lap 2/3, and the time left in a timed race |
| Current lap | the current lap time, counting |
| Delta to best | ahead (green) or behind (red) your best lap, live between checkpoints; or another lap (`Settings.delta_against`, `core/savedlaps.py`: the saved best, the event's fastest, the fastest seen there; `LapState.delta_to`), from the first lap on. Only what is shown changes: the fuel and the laps to go still work from `delta_to_best` |
| Delta bar | the same, against the same lap, as a bar, right when ahead, green while gaining and red while losing time |
| My laps | your last and best lap times (purple the race's fastest, green your own best), with a bar per sector below |
| Fuel | fuel left, laps it lasts at your recent use (`race.per_lap`: the last 5 laps without the first, pit and slow ones, as for tires and `LapState.laps_to_go`; why: `experiments/README.md`), fuel saved or burnt this lap; a level bar |
| Fuel to finish | laps of fuel to spare (green) or missing (red) for the finish |
| Tire wear | tire life left and the laps it lasts; a level bar. During a tire change in the pits it fills over the event's change time (`TireWearSettings.tireChangeTicks`, read in `LapReader._read_compounds`; 12 s where not read) and shows the seconds left (`CarState.change_left`) |
| Health | car health as the game counts it; yellow with less downforce, red when slowed; a level bar |
| Vehicle status | health, tires, fuel and fuel to finish in one box, a level bar under each of the first three (`Row.level`, `hud.row_bars`); only the rows the event has (`race.car_status_rows`), its tint ending below the last (`hud.tint_height`) and its box refitted to them (`app.fit_car_status`, `hud.car_status_section`: the samples of the kinds shown, the width kept); likewise the Standings' box is as tall as the rows shown (`app.fit_standings_rows`, `hud.first_rows`: the first that many sample rows, the width as it is; a corner drag in move mode sizes the text by them); off at first (`hud.OFF_AT_FIRST`), at Fuel's place |
| Pit stop | off at first; from the pit lane's entry until the pit times go (`race.pit_stop_rows`): the time in the pits, the seconds until fuel (and enough of it to finish), tires and repairs are done, from TSU's own rates (`LapReader._pit_rates`: `FuelSettings.fuelPerEvenPitTick` and `fuelPerOddPitTick`, `CarStateUpdater.m_pitHitPointRegenerationPerTick`), and the compounds (`TireWearSettings.compound1Name` on) with the laps a new set lasts. TSU picks the compound by steering in the box; TurboHUD only shows `tireCompoundAndChangeTicks`. At its left the car from above (`Section.car`), by its body (`VehicleModel.m_vehicleModelType`, `LapReader._body`): never shipped, drawn once from the player's own game files (`tsu/gamecars.py`) |
| Slipstream | how strong the slipstream is (of the event's most), with a bar; the downforce it costs; the event's drafting at the start ("Up to -10% drag, -80% downforce, 30 m, 20°": the most it takes off the air resistance and the downforce, how far behind a car it reaches and how far off its line), then the last lap's time in a slipstream; who drafts you |
| Speed and pedals | km/h or mph, yellow while coasting; brake and throttle bars beside it (brake left, throttle right; in the Cockpit dial, arcs inside the gear's ring, `painter.draw_pedal_arcs`); as options the gear and rev lights, and a steering bar below; in Turbo a dash (HUD styles, below) |
| Pedal graph | off at first; the throttle and the brake over the last 10 s of the race's clock (`core/pedalgraph.py`), so a paused replay stands still; a drawing (`hud/graphs.py`) in every style |
| Nearby cars | the leader, then the car ahead of and the car behind you on the track (3 of each with its short list off): position, flag, name, PIT with its timers, clan tag (or class and place in it), tire, and the live gap to you (or +1 L for laps), DNF, DSQ or AFK in the gap's place |
| Session points | in a session of several events, where the drivers stand in its points if the event running ended now (`core/session.py`: TSU's totals plus each place's points by the event's own table, the fastest lap's to a scorer; ties by TSU's rank): the leader, the drivers just above and below you and you, with points, this event's in green and the gap to you (`race.session_rows`). Read from `TS.SessionStats` on full reads while shown (`LapReader._session_standings`: the controller from the race controller's `m_gameGUI.m_controller`, else hosting `Services.m_activeServer.m_listener`); off at first, at Nearby cars' place (`hud.OFF_AT_FIRST_AT`) |
| Standings | (the Points column: in a session of several events, a finished driver's session total and this event's points, `core.session.finish_points`, and the Session column, off at first: the place in the session if the event ended now, `core.session.session_places`, placed after the name by `hud.points_right`; room only where the event is such a session, `StandingsRoom` and `race._with_points`) every driver in race order (by class, under class lines, in a multi-class race, the faster class on top once each has driven 3 laps, `core/classorder.py`; by TSU's team in a team event, the teams then the race's classes in TSU's colours: `PlayerState.team` from EventPlayerInfo.m_team where TeamSettings.teamCount is 2 or more, `car_classes`, `class_registry.TEAMS`) with place and name, and as chosen: flag, clan tag or class, overall place, lap, gap to the car ahead (in the class; over the first place a Leader row with the player's own gap to the leader, whatever the columns: `race._leader_row`), tire (with the option Tire wear on the compound rings, its ring lit as far round as the car's tires left: `PlayerState.tires_left`, VehicleState.tireWear against the compound's limit, read once a second with the slow state, drawn by `painter.draw_tyre`), fuel (the Fuel column, off at first: `PlayerState.fuel_left`, VehicleState.fuelConsumption against the event's tank, read with the slow state; an upright bar at the tire column's end, the column wider by `hud.fuel_room`, drawn by `painter.draw_fuel`; no room in an event without fuel, `race.StandingsRoom`), places won or lost since the grid (off at first: `core.gridplaces.GridPlaces` keeps the order of the last read before the lights go out, `Row.moved`, drawn just after the name by `painter._draw_moved`; no column and no room where the grid was not seen), each driver's sectors while hotlapping (off at first: `core.hotlapsectors.HotlapSectors`, coloured as My laps' bars, `Row.sectors`, drawn by `painter._draw_row_sectors`; no room in a race), best lap (the race's fastest in purple) and last lap, or CUT, JUMP, DNF (TSU's Retired flag on the car, `VehicleState.disabled`), DSQ (its Disqualified flag) or AFK (under 10 km/h for over a minute). A pit stop: PIT and the pit-lane time in the Gap, the time standing in the Last lap (`race._pit_columns`). A narrow view with its own columns, switched by Ctrl+Shift+S. Each column keeps room for its widest text; the clan tag and overall place only where the drivers need them (`race.StandingsRoom`, only wider within an event), so nothing jumps. Overtake arrows (an option, on by default): a driver whose place in the held order (`race.Standings`) changed has `Row.arrow`, from `core.arrows.PositionArrows` (no arrows when a driver comes or goes); the painter turns the number over to the arrow and back in the number's own box (`painter.turned_position`, `draw_arrow`; the Cockpit badge in `draw_position`), and the window draws itself every 16 ms only while one turns (`SectionWindow._turn`), the app's frames being 50 ms |
| Teams | off at first, in any event with teams; each team's players under its name and score with their goals (`SoccerView.scorers`) or flags (`PlayerState.captures`), `core/lineup.py`, drawn by `hud/arena.py`; the box's shape says whether side by side or one under another (`lineup.stacked`) |
| Arena watched driver | the Watched driver in an arena event, a section of its own (`arenawatched`) showing only the name (`race.watched_banner`), with its own options (`Settings.arena_watched_at_once`, `arena_watched_stays`); an older layout gets a copy of its Watched driver (`settings.with_arena_standings`) |
| Arena standings | the Standings in an arena event (`RaceState.arena`), a section of its own (`arenatimes`, a copy of `laptimes` in `hud.EVERY_RACE_SECTION`) with its own options (`settings.StandingsOptions`: `Settings.arena_standings`; the Standings' are the fields of the same names in `Settings`). `race_sections` is made with the options of the one the event is for (`app.standings_now`) and its rows go to that one; in move mode the other page's stands aside (`SectionWindow.set_aside`). A layout from before 2026-12-23 gets it as a copy of the Standings (`settings.with_arena_standings`). In the laps' place it has the event's columns (`core/eventcolumns.py`: goals, wrecks, time on the hill ...; `LapReader._event_counts`, on `PlayerState.event_score`; `race._event_columns`; which columns: `settings.arena_columns`) |
| Blue flag | a blue card that fades in when a car about to lap you is within 2 s, with that car's place and driver; none where the contact rules make the cars ghosts (`LapState.ghosted`) |
| Yellow flag | a car off the track, slow, stopped, spun, the wrong way or put back in your sector or the next, by sector and driver; CAR STOPPED AHEAD or WRONG WAY AHEAD for one up to 5 s ahead on the road |
| Penalties | SHORTCUT with the seconds TSU slows you for a shortcut, and the share left as the row's level (`race.shortcut_rows`: the seconds against `RaceState.shortcut_seconds`), drawn as a bar along the orange box's bottom (`SectionWindow._paint_drain`); JUMP START for a false start. In every style but Classic and Minimal a graphic of its own (`hud.PENALTY_LAYOUTS`, sized by `hud.penalty_box`, drawn by `painter.draw_penalty`): Broadcast's slab with a PENALTY block and a draining bar, Cockpit's card with a countdown ring |
| Race leader | a grey banner (`LEADER_GREY`) for 6 s, fading in and out over 0.67 s (`LEADER_FADE`): "New Race Leader - name" once a new driver has led for 5 s (not the player's own car while driving: `leader_banner`), "Final Lap - name" with the leader's as the final lap begins (`race.final_lap_began`: the leader on the last lap, or the time up, as every car then finishes the lap it is on; an option), "Race Winner - name" on a black banner with a waving checkered flag (the user's picture, `assets/resources/banner_winner.png`) as the winner finishes; from the standings' order, with no read of its own |
| Battle | only while watching (a replay, or spectating): "Battle for P<n>" and "name vs name" on the same banner, when a car within 1 s of the one ahead has gained 0.1 s over 3 s or sits within 0.4 s, for 2 s, or "Group around name" and the drivers behind for 3 cars or more each within 1 s of the one ahead; not in the opening lap; one at a time, the highest place, 6 s (in Broadcast and Broadcast Pro a pair live while it fights, with its gap, then the overtake until the passer is 0.5 s ahead), the same two not again for a minute; from the standings' order and live gaps, with no read of its own |
| Watched driver | only while watching: "Watching" and "P<n>  name" on the same banner each time the camera turns to another driver and stays on them for 1 s, or at once with no fade in with **Show the watched driver at once**; with **Keep the watched driver shown** (on by default, `WatchedDriver.stays`) up for as long as the camera follows the driver, fading out once it turns away (in a replay the replay camera's driver, `_followed`; spectating the one the spectator camera follows, `spectated_driver`: the cockpit view's camera, `m_targetChooser.m_target`); 6 s, at once in place of one showing, the same driver not again until the camera turned away; no place in an arena event |
| Compass (built, not offered yet: `hud.COMPASS_AVAILABLE`) | your car's heading (`compass_view`: its `forward`, else its velocity) in whole degrees clockwise from north: by default from the track's sun (`sun_north`: TSU's `LocationProperties.sunDirection`, read once an event with the track's name, is where the sun sets, so north is it + 90°), with a small sun by the readout; with **Compass north from the sun** off, up on the track map (+z; the map never turns a track): a dial that turns under a fixed red needle and line, and "047° NE"; the needle and N sky blue with the colour-blind option |
| Lap line | off at first; each car's place on the lap (`race.lap_line`: `track_progress` in checkpoints, made a share of the lap by the distance between them, `core/lapline.py`); a drawing (`hud/graphs.py`) in every style |
| Flag alerts | off at first, only in capture the flag; a banner for 4 s as a flag is taken, dropped or brought home (`core/flagalerts.py`, from who carries a flag and each driver's captures) |
| Flag feed | off at first, only in capture the flag; the last five moves of the flags, who and when, the newest on top (`core.flagalerts.FlagFeed`; it and the alerts follow the flags with the same `FlagMoves`, each its own) |
| King of the hill | off at first, only in that event; who is on the hill, each driver's time on it in TSU's order, the time left and when the hill moves (`LapReader._hill_view`: `TS.HillStats`, `core/hill.py`); a drawing (`hud/graphs.py`) in every style |
| Sumo | off at first, only in that event; who is still in, who pushed whom out, the time left (`LapReader._sumo_view`: a battle's `TS.BattleStats`; `core/sumo.py`: `PushedOut` tells who did it by the same moment, as TSU does not say); drawn as the King of the hill, both as a `Board` (`core/board.py`, `draw_board`) |
| Deathmatch | off at first, only in a deathmatch, with teams or without; each car's health (read at every read), who was wrecked by whom, the time left, rounds and teams (`LapReader._deathmatch_view`: `TS.BattleStats` as in a Sumo; `core/deathmatch.py`); a `Board` too |
| Tag | off at first, only in that event; who is it, who tagged whom, how many are free, the time left (`LapReader._tag_view`: `TS.TagStats`; `core/tagevent.py`: `TagWatch` tells who did it by the count of others tagged going up, as TSU does not say); a `Board` too |
| Soccer score | off at first, only in a Soccer match; the score, the time left, each goal's scorer, minute and assist, a goal called out for 6 s with the ball's speed as last read before it (`BallSpeeds`) (`LapReader._soccer_view`: `TS.SoccerStats`; `core/soccer.py`: `GoalList` makes the list, as TSU keeps only totals); a drawing (`hud/graphs.py`) in every style |
| Arena map | off at first, in arena events but Soccer; the floor learnt from where the cars drive (`core/arenamap.py`: squares of 2 units, not while a car is in the air, kept by the level's name), as arenas are platforms and ramps partly of ready-made models whose size the level does not say; the cars as on the Pitch map (`PitchMotion`), the carried flags in capture the flag |
| Pitch map, Pitch close-up | off at first, only in a Soccer match; the stadium from above in three looks (`Settings.pitch_look`), or the pitch round the player's car (`LapReader._soccer_pitch`, once an event: the level's parts, goal lines and playable area; `_balls`; `core/pitch.py`: `make_pitch` fills the floor from the middle until it meets the walls, `PitchMotion` carries cars and ball on between TSU's updates; `PictureSide`: the sides of TSU's Soccer camera, for the Soccer score and the Teams too); drawings (`hud/pitch.py`), the pitch kept as an image |
| Rockets panel, dial, rack, bar | off at first, only in an event with boosters or rockets; the seconds until the next can go and how many are left, of the player's car or the watched driver's (`LapReader._rockets`: `TS.PlayerWeapons`, one loading time for all kinds; `core/rockets.py`) and what each kind does (`_facts_of`: `TS.WeaponsSettings`: boost, jump, damage or push, front or rear, the one selected), also said in a line as the event begins (`RocketsNews`); the panel in three looks (`Settings.rockets_look`); four drawings of the same (`hud/rockets.py`) in every style, each a section of its own so they combine |
| Crosshair | off at first, only in an event with missiles to shoot (`Rockets.shots`) or, with its option, in every one; one of 12 shapes (`core/crosshair.py`, drawn by `hud/crosshair.py`), its look kept with its place (`SectionPlace.crosshair`), so Undo and the layouts have it; it lies over the others: `simple.together` never parts it from them, nor does it fade in Soccer. Its moving mark (`core/aim.py`, Windows and the Mac, off at first) is a window of its own (`overlay/aim_mark.py`): the point so many metres out of the car's nose (`NamedCar.nose`), by TSU's camera as the names above the cars |
| Images | the player's own PNG files, up to 8 in each layout, in every event: 8 sections `image1` to `image8` beside `RACE_SECTIONS` (`hud.IMAGE_SECTIONS`), each free, in no list, until it has a file; file, opacity, shape and in front or behind kept with the place (`SectionPlace.picture`, `core/pictures.py`, drawn by `hud/pictures.py`). A file already in the folder is shown from the page's own list (Show from folder…, `MovePanel.from_folder`). Behind the sections: on the Mac's canvas drawn first, before the groups' tints; where each section is a window (`keep_behind` in `app.py`), with the system's `place_below`, and on Linux by bringing the others forward |
| Radar | your car and the cars around you, when one is within 0.5 s behind, beside or ahead: red beside, yellow closing in, grey not counting, a class colour for another class, arrows for cars behind past its edge; in Cockpit and Turbo the side of the nearest car beside you lit, red alongside and yellow just ahead or behind (`race.RadarBands`); the slipstream behind cars ahead and the car you draft outlined; cars at their real size, zoomed in on the closest car, to 3.5 car lengths at the closest (cars further behind arrows at its edge), out quickly and in gently; every car's position read in one request at the end of a read, so all are of the same moment; by default only in cockpit cameras; in capture the flag a carrier's car has the flag (`Blip.flag`, from `race.carried_flags`) |
| Track map | the track from above, with you, the race leader (gold), the next car ahead (red), the next car behind (green), backmarkers between you and the car ahead (small, bluish), and as an option the other cars (faint grey) |
| Clock | your computer's clock, once TSU runs |
| Time since start | how long TurboHUD has run; only on a system TurboHUD cannot read TSU on, instead of the race sections |

Spectating an online race, the car TSU's spectator camera follows is read as yours, as in a
replay: every section shows for it, with "Spectating" in Race progress and the Battle and
Watched driver banners. Only while that car cannot be read (the camera's target, read at an
event's first moment, can fail once), Race progress (with the leader's lap), Nearby cars (gaps
to the leader), Standings, the track map (every car), the Race leader, Battle and Watched driver
banners and the Clock show.

The race sections appear once the cars are on the grid and go away in the lobby. In
the menus only the Clock shows; while TurboHUD waits for TSU, nothing does.

## The three parts

```
 Steam ──starts──▶ probe (python3) ──starts──▶ TSU.x64 (the game)
                     │   reads the game's memory, read-only
                     │   answers questions over a private socket
                     ▼
                 TurboHUD (the overlay app, Qt) ──draws──▶ the HUD windows
```

1. **The game, TSU.** Unchanged. Nothing is installed into it, injected into it or
   patched in it. TurboHUD never writes to the game's memory or to its folders.
2. **The probe** (`turbohud/tsu/probe.py`; the downloaded app is the probe itself with
   `--probe`, a start from the source uses `tsu_memory_probe.py` in the repository's top folder).
   A small Python program that Steam runs through the launch option. It starts TSU as
   its own child process, and then answers read-only questions about the game's memory
   from TurboHUD. That is all it does.
3. **TurboHUD** (`turbohud/`). The overlay app you start with `run_turbohud.sh`. It
   asks the probe for the race data about 10 times a second (20 or 5 if set so in the
   settings), works out what to show and draws the sections. A section that is
   unticked is not drawn; on the Mac its window also leaves the screen.

You can start and quit TurboHUD at any time; the game does not notice. The probe lives
as long as the game: it starts with it and ends with it.

## Why there is a probe: the permission

Linux (with the Yama setting most systems use, `ptrace_scope = 1`) lets a program read
another program's memory only if it started that program. TurboHUD itself did not start
TSU, so it may not read it. The probe did: Steam starts the probe, the probe starts TSU.
So the probe may read TSU's memory, and only TSU's.

This needs no `sudo`, no `setcap`, no root, and no change to the system's security
settings. Nothing else on the PC gains any permission.

The probe talks to TurboHUD over a private socket in your user's runtime folder
(`/run/user/<uid>/turbohud/tsu-memory.sock`, only your user can open it, and the probe
also checks the connecting program belongs to you). There is no network connection:
nothing leaves your PC.

The probe understands five questions, all read-only:

| Question | What it does |
|---|---|
| `maps` | lists the game's memory areas (like `/proc/<pid>/maps`) |
| `read` | copies some bytes from one address |
| `read_many` | copies the same number of bytes from many addresses at once |
| `read_pages` | copies whole 4 KiB pages, many at once |
| `search` | finds where a value is stored (used to find an online race, see below) |

Reading uses the Linux call `process_vm_readv`: it copies bytes out of the game's
memory into the probe's. It cannot change anything in the game.

Each question is a trip over the socket, and a race read asks for hundreds of small
fields (a dozen or more for each car). So TurboHUD reads through the same page cache as on
the Mac and Windows (below): each race read starts with one `read_pages` for all the pages
the read before used, and the fields are then taken from those pages. Before this (until
2026-11-25) a race of 20 cars took 29 to 41 ms a read, against 3.4 ms hotlapping alone.
A probe started before TurboHUD had `read_pages` (TSU not restarted since the update)
gets the pages through `read_many` instead, which works but is slower.

## On macOS: a reader in the bottle

TSU runs in a CrossOver bottle. macOS refuses a Mac program access to its memory
(CrossOver's Wine loader is signed with the hardened runtime), and TurboHUD does not ask
anyone to turn that protection off. Inside the bottle, a Windows program may read another
with `ReadProcessMemory`. So:

```
 CrossOver ──runs──▶ TSU.exe (the game)
                       ▲ read-only
 turbohud-reader.exe ──┘  (a Windows program in Rust, in the same bottle)
       ▲ questions and answers over its standard input and output
 TurboHUD (the native Mac overlay app, outside the bottle)
```

TurboHUD looks for `TSU.exe` among the running programs, finds CrossOver and the bottle,
and starts the reader there: `turbohud-reader.exe`, a Windows program in Rust (`reader/`; in
the app, or for a start from the source in `.buildtools/reader`, built by `tools/get_rust.sh`).
The older reader in Python (`turbohud/tsu/bottle_reader.py`, with a Windows Python set up by
hand) is only for a start from the source with `TURBOHUD_PY_READER=1`; the app has shipped
without it since 2026-11-11. Nothing is installed into the
bottle. Only TurboHUD holds the pipe, so there is no port, no socket and no secret. The
reader ends when the pipe closes or TSU quits.

It answers the same kind of read-only questions as the Linux probe. A read of the game
costs about 250 µs there (a round trip through the Wine server, which also serves the
game), so TurboHUD reads each 4 KiB page once per race read: about 20 ms. As the game keeps
its objects in place during a race, each race read starts with one question for all the
pages the read before used, and the reader reads pages close together in one call. A search reads
in 1 MiB pieces, half of the time, and takes about 15 s if it has to cover all the data; it
stops at the first good hit, so a race is expected within about 4 to 6 s (worked out from a
search at a quarter of the time; not yet seen in a race).

## On Windows: a reader beside the game

Windows lets a program read another of the same user (`OpenProcess` with `PROCESS_VM_READ`,
then `ReadProcessMemory`), so there is no probe and no launch option. TurboHUD starts the same
Rust reader as on the Mac (`turbohud-reader.exe`, in the download), as an ordinary program
beside TSU, and asks it over a pipe; where it is missing, TurboHUD reads in Python itself
(`turbohud/tsu/winmemory.py`). A search reads with 4 threads: about 6 s for all of TSU's data.

Also on Windows: shortcuts through `RegisterHotKey` (`turbohud/overlay/windows.py`); AMD Software
takes Ctrl+Shift+L on some PCs, so Ctrl+Shift+F12 is the spare. Move mode brings its panel to the
front, so TSU lets go of the pointer it hides in a race, and locking gives TSU the focus back. Each
section keeps its own window (one window per screen cost the compositor about three times the GPU,
2026-11-16), and one tint per group is a small window behind each group. One TurboHUD runs at a time
(`turbohud.lock`); a second start switches the running one to move mode through the command pipe.

## How it finds the race in the game's memory

TSU is made with Unity using IL2CPP: its code is compiled, but it keeps a description of
all its classes and fields (`global-metadata.dat`), which is loaded into memory. Every
class the game uses has a record pointing to its name and to its fields, each with its
name and position. So TurboHUD needs no fixed addresses (those change with every start
and every game update): it looks everything up by name each time the game starts.

The race data is found along this path of objects:

```
TS.Services.sm_instance          (a static field: always findable)
  .m_activeServer.m_eventListener  the race controller (offline, hotlap, hosted online;
                                   in a Custom race see "Online races" below)
  .m_eventState                    the race
      .times                       race clock and time limit
      .players[i]                  every player (the local one is marked)
          .m_stats                 laps, checkpoint times, finished
          .m_playerInfo.m_profile  name and flag
          .m_vehicle               the car: position, fuel, tire wear, health,
                                   speed, throttle and brake, pit flags,
                                   velocity and direction
```

A lap has 120 checkpoints on the tracks seen. Each player's list of checkpoint times is
the backbone: lap times, the delta to your best lap, the player order and the gaps
between players all come from it, made live between checkpoints by the cars'
positions.

TurboHUD reads the game's memory while the game runs, so a list can be read halfway through
TSU adding to it: the newest checkpoint time may still be 0. A lap's times therefore stop
before a time not yet written (`race.written_times`; a real time is 0 only at the very start
of a race), and a finished lap read so is read again instead of kept. Without that, a gap to
the leader showed about minus the race clock for a frame or two.

What does not change during a race (field positions, finished laps, the track's
checkpoint lines) is read once and kept. A normal update then needs about twenty small
reads and takes about 10 ms.

### The track map

The track map's shape is learnt from where the cars drive, not from the checkpoint
lines: on some tracks those are long and set off to one side, far from the road.
TurboHUD records each car's path, and once any car has driven a whole clean lap (not
through the pits, never with all four wheels off the tarmac, standing or going
backwards: each of those starts its path afresh), that lap is the track. Until then the map shows the longest stretch driven so
far; with AI or other players on track it is learnt within about a lap. The learnt
track is saved (see the files below), so the next race on that track has its map at
once. No track file of the game is read, so it works on every track, online too.
A jump of more than 40 units ends a path when the car then stands (put back on the track);
when it drives on at speed the track teleported it, and the road gets a gap there
(`TrackOutline.gaps`).

### Online races

When you join an online race, or host one that only has AI drivers, your game runs as
a client: the race is then in a `TS.ClientEventController` that no static field leads
to. TurboHUD finds it by its class, with one `search` of the game's memory, then keeps
using the object it found until the race ends.

As a client the game keeps no car positions where the offline race has them. TSU
records every race for its replays, though, and its recorder
(`TS.EventRecorder.m_lastQuantizedVehicleStates`) holds each car's last recorded
position, which TurboHUD reads instead. If recording is off, it works the positions
out from the checkpoints and each car's velocity (see the limits below).

A search reads all of the game's data once (on Linux about 1.5 to 2 seconds, one CPU
core busy; on Windows about 6 s with 4 threads; on the Mac, through Wine, longer). So TurboHUD searches only when it has to: when there is no offline or hosted
race, and TSU's own log file says an event is running (TSU writes "Event started." and
"Event ended." into `log.txt` as it happens, with dated copies in `Logs/`; TurboHUD only
reads them, and goes by the newest). In
menus and lobbies it does not search at all. A log counts only when TSU wrote it since it
started and it names an event: some players' TSU stops writing it, and then TurboHUD
searches anyway, as it does with no log at all, on the waits below. A recording leaves no line in it; there Unity's own
log, `Player.log`, growing says that TSU has loaded a level (`gamelog.LevelWatch`, every system), and a search comes a second later, but
never one right after another where TSU keeps writing it. Then, between
searches, it also takes a quick look every 2 seconds where the last race was (256 MiB
from just below it, a few percent of the data), as TSU tends to put the next race there. While an event runs without a race found
yet, it waits 10 seconds after each search before the next; after a minute of searches that
find nothing, the wait doubles up to 60 s, and ends at once when TSU's log newly says an
event runs.

When you spectate, the race is there but has no local player. A search then finds no
race of yours to stop at, so it reads all the data once and takes the race it found to
watch. TurboHUD keeps reading that race as long as its clock runs, with no more searches,
and each read would see you join it. Once its clock has stood for 5 s the race counts as
over, and TurboHUD searches again every 30 s while TSU's log says an event runs. In that race
the spectator camera's target (`LapReader._spectator_target`: the race controller's
`m_audio.m_raceCameras.m_cameras[0].m_targetChooser.m_target`) is read at each read and taken as
the local player (`_watched`), as a replay's camera's driver (`_followed`); when the camera turns
to another car the per-lap fuel, tires and draft start afresh. Without a target the HUD shows the
race without a car: the leader's lap, the gaps to the leader, the lap times and every car on the
map.

When you host an online race with other players, TSU runs the server inside your game,
and the race is found the normal way, with no search.

A Custom race (and, expected the same, a Single Player event) has no active server: its race
is in a `TS.HostEventController` with the same fields as the client's, and the same search
finds it. A search looks for an online race's, a hosted race's and a replay player's class in one pass
through the game's memory (since 2026-11-18 also with the Rust reader, on the Mac and Windows; it took
three passes there, 12 to 15 s in CrossOver). A reader built before then is asked one class a pass, as
before (`Pipe.find_pointers_any`).

## Other inputs

- **Gamepad, for the throttle, brake and steering bars and the buttons one chooses.** TSU rounds throttle, brake
  and steering to thirds, so the bars would move in steps. TurboHUD therefore also reads
  your gamepad's triggers and left stick: on Linux through the joystick interface
  (`/dev/input/js*`), which your user may read anyway, opening only devices that name
  themselves a gamepad or controller, never a keyboard; on Windows through XInput
  (`turbohud/tsu/xinput.py`), which shows Xbox-style controllers only, and from the Steam
  Controller's own reports (`turbohud/tsu/steampad.py`: opened for reading and shared, nothing sent by it;
  Steam gives its Xbox-style copy only to the games it starts). The button chosen for the
  Standings' narrow view (`controller.NarrowButton`) is looked for every 20 ms, only where one is
  chosen, and counts only with TSU in front; so are the names' and, in move mode also with TurboHUD in front
  (`controller.for_layouts`), the two that step through the reachable layouts
  (`settings.next_reachable`, in the Layouts page's order, `settings.in_order`), all from one look at the presses. The steering bar shows the
  stick while it is off the middle, else TSU's own value (a keyboard). On the Mac all of it comes
  through SDL 2, every 20 ms on the rumble's thread (`tsu/rumble.py`, `SdlPad`), which runs there with the rumble off too.
- **Rumble in the controller** (`core/rumble.py`, `tsu/rumble.py`, off by default): the only thing TurboHUD sends to a
  controller. The surfaces under the player's own wheels (the layers Curb and Plastic, or Terrain) give two motors'
  strengths. Between the race reads the reading thread reads those wheels alone every 0.04 s (`LiveRace._rest`), as
  10 reads a second are too late for a curb. One thread drives the controllers: SDL 2 for all but the Steam
  Controller, which SDL 2 does not know and which gets its own report through SDL's HID calls, every 40 ms, as it stops
  by itself after 50. An 8BitDo Ultimate 2 Wireless by Bluetooth on the Mac, where SDL has no rumble for it, gets its own
  report too (`EightBitDo`), and its extra buttons PL, PR, L4 and R4, which SDL 2 does not name, are read from its own. Only a controller used in the last 30 s rumbles; one in use stays so by small moves too (`Use`). Without news of the wheels for 0.3 s (a pause, the
  race over), watching, in a replay, or with another program in front, the motors stop. A PlayStation controller by
  Bluetooth rumbles only where Steam has already switched it to its full reports: TurboHUD does not, as games that read
  the old ones would lose it. In Soccer (`core.rumble.SoccerFeel`, after each race read) it also has beats of its own for a goal, the last
  30 seconds and your touches of the ball. Those are worked out, as TSU tells only the match's host who touched it: the ball's
  velocity over the ground jumps, away from your car or to a higher speed, and no other car is closer to it (`experiments/README.md`).
- **TSU's log file**, read-only, as above.

## The windows (Hyprland)

On Hyprland (Wayland), Qt alone cannot keep a window on top of a fullscreen game. So
TurboHUD asks Hyprland, at runtime, to float, place, pin and raise its own windows and
to keep the keyboard focus away from them (`hyprctl dispatch`, aimed only at
TurboHUD's own windows by their address). It does not change any Hyprland or Omarchy
configuration file or setting, and nothing it asks for outlives TurboHUD. In move mode
it lets its windows take the mouse so they can be dragged; when locked they let every
click through to the game. Placing a window takes about a dozen such commands; they go in
one `hyprctl --batch` call, as each call starts a process (a preset load, 23 windows, froze
the HUD 1.2 to 1.4 s with one call a command). Where a batch is not taken in full, the
commands go one by one, and on a Hyprland that takes them one by one but not in a batch
(an older one, without the Lua commands) no batch is tried again. The monitor list each
placing needs is kept for a second. A window is found in Hyprland's list by TurboHUD's
process and the window's title, skipping the windows already held by TurboHUD's other shown
windows: move mode's place labels are one window each, titled with their section's name, and
when they shared one title a label opening again was taken for another (2026-12-05).

Shortcuts: Wayland lets no program catch keys meant for another window, so while TurboHUD
runs it adds Ctrl+Shift+L, Q, S, D and 0 to 9 to Hyprland's live keys (`hyprctl eval` with
`hl.bind`, on older Hyprland `hyprctl keyword bindd`), each running the command below. It
first looks at `hyprctl binds` and leaves every key something else has (Ctrl+Shift+F12 for
move mode where Ctrl+Shift+L is taken). Its binds are labelled "TurboHUD shortcut", and it
removes only those at quit. They live in Hyprland's memory only: a reload of Hyprland's
settings drops them, and TurboHUD, listening on Hyprland's event socket, adds them again; a
restart of Hyprland ends them, also after TurboHUD crashed. A TurboHUD that did not quit
leaves them until then (pressing them does nothing), and the next start
takes them over.

## Hidden while TSU is not in front

With **Hide the HUD when TSU is not in front** on (`core/front.py`), the sections draw nothing
while another program is in front, as after Alt+Tab. Their windows stay where they are,
see-through and click-through (the one that takes the clicks on the Standings while watching is put away), so nothing opens again for a desktop to misplace when TSU comes
back; the race is read all the while. Each system's Native says what is in front
(`game_in_front`): Windows by the foreground window's program (`TSU.exe`, asked every quarter
second, the program's path kept for each window); Hyprland by its focus events on the event
socket, asking `hyprctl activewindow` only when the focus moves, and the process's name in
`/proc` (`TSU.x64`, or `TSU.exe` through Proton); the Mac by the frontmost app, TSU's when its
command line runs `TSU.exe` in CrossOver (off by default there until seen working). TurboHUD's
own windows count as TSU, a moment with no window in front changes nothing, and move mode never
hides the HUD. Other Linux desktops cannot tell, and the option is not offered there.

## HUD styles

A section is drawn in one of six styles (`core/styles.py`): **Classic**, TurboHUD's own look, or
the modern **Broadcast**, **Cockpit** and **Minimal**, from the concepts the user chose on
2026-12-06, **Broadcast Pro** (`broadcast2`, 2026-12-10, the "Apex Slash" concept), and **Turbo** (`turbo`,
2026-12-16). A style
changes how a section is drawn, never what it shows or how the race is read, so
every section has all six with no code of its own. A `Style` is data: its font (shipped in
`assets/fonts`), the panel behind the section (colour, corners, edge), how text stands out (the
outline, none on a panel, or a faint one as a shadow), its bars (`classic`, `segments`, `pill`,
`line`), Broadcast's heading strip and its accent. `Settings.hud_style` is the global one and
`SectionPlace.style` a section's own, kept in presets and layout files like its font; an
exported layout file gets the global style written into each section on global, so it looks as
made elsewhere. Each global style keeps its own layout (`Settings.style_layouts`, 2026-12-09: the
styles' boxes differ in size, so one style's places did not fit another's): choosing another global
style keeps the layout left as that style's and brings back the chosen one's (`settings.style_switch`), its places and options, while the
sections on stay those on now (`presets.in_style`, 2026-12-31);
a style with none yet takes the one in use, its sections refitted and moved apart where that made them overlap
(`presets.spread_on_screens`; the clocks alone until 2026-12-26). Races and arena events have one each (`settings.style_layout_key`, `layout_group`: by the events the
preset in use loads for, else the event one is in). A preset with another style keeps the layout left first; Undo and Redo do not touch them. The window resolves its style (`SectionWindow.style`) and font (`family`: its own,
else its style's, else the global one), measures in that font so the box fits, and draws inside
`painter.styled(style)`, which the bar, tire, delta bar functions read. Drawings with a look of
their own: the delta bar (three layouts), the banners (`_paint_styled_banner`) and the track map's
square and road; the compass is the same in every style, the blue flag in all but Turbo, and the radar in all but Cockpit and
Turbo. A panel style's box is its own: such a section takes no Tint and no group tint (but the track map, the
Pedal graph, the Lap line and the radar's face, `hud.has_tint`, keep theirs in every style). A section without a tint of its own (a flag, a banner, a drawing) has its box drawn through `painter.grounded`, at the section's Tint % (`painter.grounds`). The tint strength (Settings >
Look > Tint strength, `Settings.tint_strength`, since 2026-12-06) scales every tint's alpha (`styles.tinted`):
Classic's `BACKDROP` and the group tints where they are painted, the styles' panels in `styles.style_of`
(so every use of `Style.panel` follows); 50 is as made, 0 clear, 100 solid. Each style's colours (2026-12-10,
`Settings.style_colours`, `styles.set_style_colours`) are applied there too (`styles.coloured`: accent and panel,
Cockpit's edge), from `styles.PALETTES` or the player's mix; a block carrying white text uses
`styles.readable_fill` of the accent, a second panel colour `styles.second_panel`. Presets keep them
(`Settings.preset_colours`) and layout files (`style_colours`, `presets.file_colours`).

Turbo's cards are placed by `core/turbo.py` (`card`: every text, bar and block for a box of a given width, so the box
is sized by the same numbers it is drawn by) and drawn by `hud/turbo.py`. `styles.turbo_contents` gives each section
the rows its card needs from the others (the lap and place, the Standings' heading), and the window draws them in
`_paint_turbo_card`, and the lists' bands and lines in `_paint_turbo_marks`. A `Row.heading` takes `hud.HEADING_ROOM`
more below it for the stepped line. The dash (`TURBO_DASH`) and the Pit stop (`TURBO_STOP`) are drawings: placed at the
largest scale their box allows, whatever the text size (`turbo.FITTED`), with `Card.shapes` for the rev ring, slanted cells
and compound marks. `Settings.speedometer` picks the dash
or one of `core/speedometers.py` (`hud.TURBO_SPEEDS`), placed from the dash's rows; their `Card.face` `('bare',)` leaves
the red line out, so tint 0 is clear. The colour sets are in `core/rev_colours.py`: the speedometer's (`Settings.rev_palette`,
`rev_own`) and each other section's own (`SectionPlace.colours`, `SectionWindow.own_colours`: its `theme`'s highlight and its
`style`'s accent, in Turbo alone).
The Pit stop's strip (`TURBO_STRIP`, `Settings.pit_layout`) and the Cockpit style's card (`COCKPIT_STOP`) are placed the same
way in `core/pitstops.py`, from the rows `styles.turbo_contents` makes; the Cockpit one is drawn in that style's panel
(`Card.face` `('style',)`) with its numbers in `Style.numbers`.

Some sections have a layout of their own in a style (`styles.LAYOUTS`): the Minimal Vehicle status
and speed, and the Cockpit Vehicle status as one panel of ring gauges, side by side or one under
another (`Settings.gauges_stacked`, the window's `gauges_stacked`, styles.layout_of), and the
Minimal speed side by side with the running lap (`styles.speed_with_lap`), and the Broadcast speed
as the bottom bar with the lap and the delta too: the layouts not made of rows, sized by
`hud.gauges_size`, `hud.speed_row_box`, `hud.bar_box`, `hud.ring_box` (the Cockpit speed's gearbox card, with
the running lap and the fuel: `styles.speed_contents`) and `hud.laps_box` (the Cockpit My laps card: four laps two by
two and the sectors, `styles.times_contents`, the event's fastest lap from `race.fastest_lap_row`)
(base_size and tight_height ask them). A layout only rearranges the rows the race makes (`laid_out_rows`), keeping their
colours, bars and slots, and the section's samples are laid out the same way (`laid_out`), so its
box is sized, fitted and dragged by the layout with no code of its own: the window's `laid` is
what it is sized and drawn by, while `section` stays the app's (gear, steering, columns, spacing
change it as before). Broadcast Pro has layouts of its own names (`BROADCAST2_*`, `hud.LEADER2_LAYOUT`,
`BANNER2_LAYOUT`, `BAR2_LAYOUT`, `BROADCAST2_PENALTY`) so none of Broadcast's drawing is taken by mistake; where its
data is arranged as Broadcast's (Vehicle status, the Standings, the leader, the bar, the penalty) it shares the row
arrangement and the box (`hud.LEADER_LAYOUTS`, `BAR_LAYOUTS`, `PENALTY_LAYOUTS`), and the window draws it its own way:
its slanted panels come from `Style.cut` and `Style.rail` (0 in the other styles, so their panels are drawn as before:
`panel_image`, `painter.angular_path`, `rail_path`), its italic from `Style.italic` (`styles.section_family` gives the
family with `styles.ITALIC`, which `painter._hud_font` makes italic, so the caches keep it apart), its Standings' row
strips and white badges from `_paint_strips`, its banners from `painter.slanted_path` (`_paint_leader2`, `_paint_banner2`,
`styles.broadcast2_banner_rows`, which keeps a battle's middle row as a tail), its lower bar's modules from
`painter.draw_bar(modules=True)`; its leader banner with a raised title tab (`_paint_leader2`), its fastest lap
outlined with a stopwatch (`BROADCAST2_FASTEST`, `_paint_fastest2`); its Vehicle status, single gauges and Clock as TV telemetry (`TELEMETRY_LAYOUTS`,
`styles.tab_row`, `styles.clock_row`, `_paint_telemetry`: each item on a slanted strip, its name on a tab). Other looks are painted from the rows: the Broadcast list's row lines, own
row and class strips (`Row.own`, `Row.class_color`, set by the race), and the Cockpit delta bar's three pills,
which the app gives the Current lap's, My laps' and the lap's rows (`styles.card_rows`, `styles.pill_parts`). The
Cockpit Standings' head bar and yellow band (from the user's ideas, 2026-12-09) are rows too (`styles.cockpit_head`,
`YELLOW_BAND`, with `Row.band`): their text is only a short room text in a clear colour, so they keep a line's height
without widening the name column, and the window draws their words over the strip (`_paint_bands`). In an arena event the head bar has only FINISH and there
is no band (`noflags` from `race.race_sections`, where no yellow flag is raised then either). The Cockpit
radar draws a band to the nearest car beside you on each side, started, kept and held a moment by `race.RadarBands`; with **Cockpit radar: bands and lines** off
(`Settings.radar_lines`) the window draws the plain radar instead. The Cockpit yellow flag uses the same
head bar (`styles.yellow_rows`, `COCKPIT_YELLOW`, its yellow background dropped by `laid_out`); Nearby the Standings'
badges (`COCKPIT_NEARBY`, the row in the accent lit as the player's); the banners a title box
(`COCKPIT_BANNER`, `styles.banner_rows`, one row with the title first, as Broadcast's fastest lap). Race progress,
Current lap, Delta to best and the clock are cards of tiles (`hud.TILES_LAYOUTS`, `hud.tiles_box`): `styles.tile_rows`
splits each row into a label and a number, the card sized from the section's sample without measuring text (each
character's width a share of its size), each tile at least as wide as the sample's.

## Commands from the command line

`run_turbohud.sh --toggle` (the app: `TurboHUD --toggle`), `--move`, `--lock`, `--settings`, `--preset 1` (the layout with that key, 0 to 9),
`--standings`, `--director` and `--quit` tell the running TurboHUD what to do. It listens on a socket in your user's private runtime
folder (`/run/user/<uid>/turbohud/control.sock`, only your user can open it); on Windows (since 2026-12-08, so that a
player can put a command on a key of their own where another program has TurboHUD's) on a named pipe,
`\\.\pipe\turbohud-control-<tag>`, the tag a hash of the user's name, opened only by that user's programs
(`QLocalServer.UserAccessOption`). The command connects, sends one word, gets "ok" and ends (Windows: given up
after 2 s, so a TurboHUD that hangs does not hang it). A second start of TurboHUD uses
the same way to switch the running one to move mode instead of opening a second copy.

## What it does to RAM, CPU and the game

**Your RAM and hardware.** Reading another program's memory is an ordinary memory
copy, the same kind of work any program does all the time. It does not wear out RAM or
any other hardware, and it does not touch the disk. TurboHUD writes only its own small
files (below).

**The game.** The game is never paused, stopped, hooked or changed. Its memory is only
copied from. If TurboHUD or the probe hits an error, the game keeps running: the probe
answers errors with an error message and never ends the game, and TurboHUD keeps its
windows up and tries again. Tested: if the probe itself is killed or crashes while
you play, the game keeps running (TurboHUD then shows "waiting" until the next start).
When Steam stops the game, the probe passes the stop on and ends with it.

**Measured on the development PC** (Linux, 5120 x 1440, in an online race):

| Program | RAM | CPU |
|---|---|---|
| TSU (for comparison) | about 2 GB | about 46 % of one core |
| TurboHUD | about 180 MB at the start; 300-360 MB in a race of 20 cars once its text caches are full (2026-11-20) | about 4 % of one core |
| Probe, between questions | small (a Python program) | 0 % |
| Probe, during an online-race search | + 16 MB, kept for the next search | one core for about 1.5 to 2 s |

Drawing a section keeps what does not change from frame to frame: each text as an image (`painter.text_image`),
a HUD style's panel as an image per size (`window.panel_image`), the lists' tire rings, fuel bars, badges and slanted strips as small
images shared by the rows (`painter.kept_shape`, at most `SHAPES_LIMIT`, 6 MB, in memory only; no text or flag in them, as those go on whole pixels), a section's sample lines (`SectionWindow._reserve`,
`hud.unused_dropped`) and, within a frame, the lines of its rows (`SectionWindow._lines`). The Standings of 20
drivers in Cockpit, measured on 2026-12-08 with its gaps changing each frame: about 4 ms a frame (5.5 before). In Broadcast Pro with 20 cars and
running times (2026-12-22, Windows): about 5 ms (9.5 before `kept_shape`).

A known problem, fixed on 2026-11-01: before that fix, the probe searched every 10
seconds in menus and lobbies too, and kept a new 16 MB block per searched piece of
memory, so it could grow to several GB of RAM. Now it searches only during events and
reuses one buffer (checked: RAM stays flat over repeated searches). The fix takes
effect for the probe the next time TSU is started.

**Files TurboHUD writes**, all its own, in its settings folder (Linux `~/.config/TurboHUD/`,
macOS `~/Library/Application Support/TurboHUD`, Windows `%APPDATA%\TurboHUD`):

- `settings.json`: section places, sizes, text sizes, groups, shown or hidden, presets, each
  global HUD style's own layout, the colours and the options, and the move-mode window's theme,
  size and place
- `flags/`: TSU's flag images, read from your copy of the game and made small
- `cars/`: TSU's 18 car bodies from above, drawn from your copy of the game (under 1 MB)
- `turbohud.lock`: held while TurboHUD runs, so only one runs at a time
- `tracks/`: the track map's learnt tracks, one small file per track (the line it
  draws, and the start line), named from the track's checkpoint lines
- `arenas/`: the Arena map's learnt floors, one small file per arena, named from the level's name
- `bestlaps/`: the laps the delta can compare with, one small file per track (named as in `tracks/`): for each car the player's own
  best and the fastest seen by anyone, as times at each checkpoint, without names (`core/savedlaps.py`)
- `turbohud.log`: what TurboHUD did in this run (new at each start; the one before is kept as
  `turbohud-previous.log`, `app.setup_log`), with numbers to
  go by if the HUD lags: every 30 s in a race how long its reads took, TurboHUD's memory and where it
  is (`memory parts:`; with `TURBOHUD_TRACE_MEMORY=1` also where Python's grew), and when each
  search for an online race ran and what it found. It can hold player names and folder names, so players send it to the
  owner directly, never in public (**Report a problem…**, `app.report_text`).
- `memory_probe.log` (Linux): written by the probe: the game it found, errors
- `bottle_reader.log` (macOS): the reader's errors

Your own layouts go in `customization/display_presets` beside TurboHUD (in the settings folder
where that one cannot be written to, or is a Mac's Applications folder: an admin account can write
to `/Applications`, which is no place for a player's files; `presets.move_old_customization` moves
what an older TurboHUD put there): layout files with places, sizes and options only. The player's fonts and images are
beside it, in `customization/fonts` and `customization/images`; an update keeps all three (`install._keep_customization`).
Uninstalling (`install.uninstall`) asks what of the player's goes too (`REMOVABLE`: settings, files, data; nothing ticked at first); files
that stay are copied to the settings folder before anything is deleted (`presets.keep_customization`), and the first start of a
new install moves them back beside the app (`bring_back_customization`). TurboHUD's own
layouts per screen size are there too, as `<width>x<height> (TurboHUD default).json`: in the
Windows and Linux downloads, and written again from the ones inside the app at each start where
missing or older. A first start takes the one for the main screen; they never replace sections
already placed, nor a layout file of the player's own. A first start also takes the starting presets
(`assets/presets/starting/<width>x<height>.json`, one for each shipped size: the user's five, with
names, Load by itself choices, HUD styles and fonts) for the screen, else the nearest size's fitted to
it and moved apart where fitting made sections overlap (`presets.spread_out`;
`app.with_starting_presets`), where the player has none. Both are made with
`tools/make_layouts.py LAYOUT.json --settings SETTINGS.json --designed SIZE.json ... [--pictures DIR]`
from a layout the user exported, their settings and the layouts they designed for other sizes (shipped
as they are); a size without one is fitted, keeping Nearby cars' text at least the Standings'
(`presets.readable_nearby`). The starting presets for the other sizes are also checked in TurboHUD
itself: the tool runs it in move mode on an off-screen screen of each size, as a new player has it,
reads the boxes it gives the sections (in a HUD style, with the default options, they are not those a
fit works out) and moves apart those that overlap, until none does.

The player's layouts ("presets" in the code and the settings file, "My layouts" on the page) have a number each, without
a limit since 2026-12-23, and `Settings.preset_keys` says which one each of Ctrl+Shift+0 to 9 loads (`--preset N` too,
as Hyprland's keys run it); a file from before gives presets 1 to 10 the keys 1 to 9 and 0 (`settings.usual_keys`).

As an event begins, the preset for its kind loads (`race.event_mode`, the kinds in `settings.EVENT_MODES`: race,
teamrace (two teams or more set in TSU), rally, specialevent (from A to B: the level type beside the event's mode,
`race.SPECIAL_STAGE`), hotlapping, and the arena modes: ctf, infiltration, deathmatch,
teamdeathmatch, sumo, tag, hill, soccer, collector, else arena; the mode from the logic's
`m_eventSettings.m_eventMode` class, or from the logic's class where it has none, as `TS.SoccerLogic`:
`race.logic_mode`; TSU's Battle modes told apart by `m_eventSettings.battle.m_battleMode`, `race.BATTLE_KINDS`, whose
numbers are not yet all seen live: `race._arena_kind` logs `event kind:`). Watching it (a recording, spectating)
adds `/watch` (`ctf/watch`): the same kind, its watching layout. It loads once a kind changes (`race.EventModes`): the
player's Load by itself choice, or the one they loaded by hand during an event of that kind this session
(`race.SessionPresets`). A kind without a choice takes its group's, race's or arena's (`settings.auto_preset_key`):
driving, the kind's, then the group's; watching, the kind's watching one, the group's watching one, then as driving. A
watching choice always wins, one loaded by hand there being for that event only; without one, the one loaded by hand
there this session comes first. TSU has no rally mode: `race.is_rally` counts the drivers in a rally class's clan tag
(half of them or more), on any track, and `EventModes` settles it in an event's first 10 seconds, so nobody joining or
leaving moves the layout mid-race. Choices from before 2026-12-22 (recording, spectating, special) carry over in
`settings._auto_presets`. The auto director
changes nothing in this (the user, 2026-12-18). A session is
over once TSU has had none for 5 s (its menu); the next starts with the Load by itself choices again.

It writes nothing into the game's folders and changes nothing in the system.

## Fairness online

Everything TurboHUD shows comes from your own game's memory: what your game already
knows to run the race (where the cars are, their checkpoint times, your car's state).
It does not change the game, does not send anything to other players or servers, and
gives no control over the car.

## Limits and what is not checked yet

- In online races where your game is a client (joining someone else's server, or
  hosting with only AI drivers), the game keeps no car positions where the offline
  race has them. TurboHUD takes them from the game's replay recorder instead (TSU
  records every race and keeps each car's last recorded position). If recording is
  off, it works them out from the last checkpoint and the velocity, for a live delta
  and gaps, and the radar does not show. Each car goes on from where its worked-out
  place meets each new checkpoint line, so it settles onto the road within about a lap
  even where the lines are long and off to one side (checked live: about 2 units from
  the real place, against about 7 from the lines' middles).
- The car size on the radar (4.0 x 1.4 units, drawn at that size since 2026-11-16) was measured
  with one car model (Tatuus FA01); other models may differ a little. Online, the other cars'
  positions come about 10 times a second and are carried on between, so a car may sit a little
  ahead of or behind where it is. So on Windows (since 2026-12-21) the radar takes each car's place and heading from
  TSU's frames, as the names above the cars read them (the Rust reader's `names_frame`, with each car transform's world
  rotation since then; `race.poses_of`), read while the radar is in the layout; the race read's positions only where a
  frame is missing or older than `carnames.STALE`. Two cars' outlines no more than `race.CONTACT_GAP` apart
  (`race.radar_gap`, the widest gap along the four sides' directions) touch, shown for at least `CONTACT_HOLD`, and
  only from frames: the carried-on positions are too rough for it. Not on the Mac, where each read costs more.
  The rumble's hits on other cars (`core.rumble.Contacts`) come from the same frames and the same outlines, felt in the
  reading thread as each frame arrives (`LiveRace.on_names`); on the Mac too since 2026-12-21, where the frames are read
  for the names anyway (the option is offered wherever the names are).
- A game update can rename classes or fields. TurboHUD then shows "waiting" instead of
  wrong numbers, and the names need updating.

## Rules for the overlay

- Move mode is a short, deliberate step: while the overlay takes the mouse, the game gets
  no mouse input under it. Since 2026-11-13 (asked for by the user) a click on the game no
  longer ends it; it ends by its shortcut, the panel's Lock HUD, or a race beginning.
- Set the pointer explicitly in move mode; TSU hides the system pointer at times.
- Locked: hide the background completely and show only the content, with a shadow for
  readability.
- Keyboard shortcuts must work on Mac keyboards (no Alt). On the Mac, Carbon's system-wide
  hotkeys work while TSU has focus and need no permission.
- On the Mac, put the overlay at a window level above 26 (TSU's in Fullscreen) and allow
  it on every Space; the probe uses the screen-saver level (1000).

## Why Python and Qt (decided 2026-10-23)

The stack had to draw a good-looking HUD the player can style (colours, fonts, size, layout), install
on Windows, macOS and Linux with nothing else to install first, and stay light while racing. The
overlay window differs per system (a native Mac window above TSU's Fullscreen, outside CrossOver;
always-on-top and click-through on Windows; Hyprland asked at runtime on Linux), while everything
else is shared. Chosen: **B, Python with Qt (PySide6)**, shipped as a bundled app for each system.

| | A. Python, standard library + ctypes | B. Python + Qt (PySide6) | C. Web UI (Electron or Tauri) | D. Native per system (C# + Swift) |
| --- | --- | --- | --- | --- |
| Overlay on Windows | Proven by the probe (inside CrossOver) | Qt flags for on-top, click-through and a transparent background | Built in | Native |
| Overlay over Mac Fullscreen | Proven by the probe | A few lines of ctypes on top of Qt (level above 3) | Built in (Electron's `screen-saver` level) | Native |
| Overlay on Linux | A third platform file (X11 through ctypes); untested | Qt on X11 and XWayland | Electron on X11 and XWayland; Tauri depends on WebKitGTK, whose transparency is less reliable | A third native app, or C# with Avalonia for Windows and Linux |
| Drawing the HUD | Each system's own drawing calls, written three times | Qt painting, smooth and the same everywhere | HTML and canvas, easiest | Native, written per system |
| Global shortcuts | ctypes per system | ctypes per system (Qt has none) | Built in | Native |
| Shared code | One codebase | One codebase | One codebase (JavaScript/TypeScript) | Two or three languages |
| Install for players | Python needed on Mac and Linux | Bundled app, nothing to install | Bundled app, nothing to install | Bundled app per system |
| Size | Small | About 60-150 MB per bundle | 100-200 MB (Electron) | Small |
| Main risk | Much hand-written drawing and window code | Bundle size; Qt on the Mac needs native help | A browser engine running beside the game | Every feature built two or three times |

- **Best looks for the effort.** Qt draws smooth text, shadows, lines, shapes and images
  with transparency on all three systems, from one implementation. Themes the player can
  change (colours, fonts, size, opacity, which widgets show where) are ordinary settings.
  Qt Quick (QML) is there if the HUD later wants animations.
- **One language and one codebase,** the same as LiveryStudio: Python, unittest, Ruff.
- **Small native part.** Only what Qt lacks stays per system: the Mac window level above
  Fullscreen (from the Mac probe) and the global shortcuts (from both probes, plus X11 on
  Linux).
- **Lighter than C** while the game runs: no browser engine.
- **Far less work than D,** which would build every feature two or three times.

Costs accepted:
- Each download is larger, roughly 60-150 MB instead of a few MB.
- Releases need a build on each system (see below), instead of a plain source ZIP.
- TurboHUD no longer uses only the standard library. LiveryStudio keeps its own rule.

## How it is built and shipped

Each release is a ready-to-run app with Python and Qt inside, built by PyInstaller:
- **Windows:** a ZIP with `TurboHUD.exe`. Unpack and run.
- **macOS:** `TurboHUD.app` in a ZIP or disk image. Drag to Applications.
- **Linux:** a `.tar.gz` for now (an AppImage is planned, backlog item 4), built in an
  Ubuntu 22.04 container (`tools/build_linux.sh`) so it starts on glibc 2.35 and newer.
  Unpack and run. The bundled app is also the memory probe: Steam's launch option is
  `"…/TurboHUD" --probe %command%` (`TurboHUD --launch-option` prints it).

**Installing** (since 2026-12-05): the built app, started from elsewhere than its install folder, offers
to install itself (`turbohud/core/install.py`, the window in `overlay/install_window.py`): it copies its
own folder (the Mac: `TurboHUD.app`, with `ditto`) to `%LOCALAPPDATA%\Programs\TurboHUD`,
`~/.local/share/TurboHUD` or Applications, beside it first and renamed into place once whole, keeping the
player's files in the old `customization/`; adds a Start menu shortcut (through PowerShell) or an app-menu
entry; and, if asked, a start at login (the user's Run key, an XDG autostart entry, a LaunchAgent), whose
command carries `--login` (`install.LOGIN_FLAG`). Then the window says where it is installed, and
Close (or closing it) quits the copy run from the download; nothing starts by itself (since 2026-12-06:
starting TurboHUD, and TSU with it, right after an install felt forced). A download no newer than the
installed copy still starts that one, once its single-instance lock is let go (with the environment from
before PyInstaller, `system_env`). On Windows it is also listed in Settings > Apps (the user's own
`Uninstall\TurboHUD` key, no administrator rights), whose Uninstall runs `TurboHUD.exe --uninstall`.
Uninstall (the tray item or `--uninstall`, which first quits a running TurboHUD through the command socket)
removes those entries at once and the folder, with the settings folder when the player ticks it, from a
small helper that waits for TurboHUD's process to end. All of it touches only TurboHUD's own files: never
Steam's (the launch option is shown with a Copy button, and again at uninstall to be cleared), and the
settings folder only when asked, and only a folder named TurboHUD. Not offered from the source folder, nor with `--seconds` (the build's smoke test).
When the installed TurboHUD (asked with `--version`) is the same version or newer, compared as numbers
(`install.runs_installed_instead`), the download offers nothing and starts that one instead; `--install`
still opens the window. Closing the window counts as Run from here, but **Don't ask again** is saved only
with that button, so a closed window asks again at the next start.

**Start TSU with TurboHUD** (since 2026-12-06, `core/start_game.py`): one click for both, as some players'
copies did with a batch file. An option (`Settings.start_tsu`), not a second shortcut, so the launcher
players already use does it on every system (the Mac has no launcher of its own). On a start by hand, with
TSU read live (`app.wants_tsu_started`: not with `--login`, the start at login, nor `--seconds`), TurboHUD
asks Steam to start the game as its Play button does: Windows and Linux open `steam://rungameid/1478340`;
the Mac runs CrossOver's `wine --bottle <bottle> steam.exe steam://rungameid/1478340`, the bottle being the
one whose Steam has TSU (its `appmanifest_1478340.acf` or library folders). TurboHUD then quits when the
game has gone (`GameWatch`, as Quit with TSU). Nothing of Steam's or the game's settings is touched; a
game already running is only brought forward by Steam.

**Names above the cars** (since 2026-12-20, `core/carnames.py`, Windows and the Mac, off by default): TSU shows
names only with its whole HUD, so TurboHUD draws its own. Where a name goes comes from what the game draws with:
Unity's camera (`TS.RaceCamera.m_camera`) keeps its world-to-camera and projection matrices, and each car's
`TS.VehicleState.transform` the place it is drawn at, also online, where TSU's race positions are empty. Both are in
Unity's native objects (`m_CachedPtr`), which have no field names: the offsets were read from TSU's `UnityPlayer.dll`
(Unity 2021.3.27; `experiments/README.md`). Should a TSU update move them, `sound_camera` finds no camera there, the log
says so and no names show. The pointers are looked up with the full race reads, once a second
(`LapReader._find_names`); between the race reads the reading thread reads only the camera and the cars, about 60 times
a second (`LiveRace._rest_with_names`), in step with TSU's frames: within a frame the cars move first, twice, and the camera's
view about 1.3 ms after them, so `CachedReader.car_names` reads just after the view has changed, when all stands still
until the next frame (with a still camera: once the cars stay put). With the Rust reader that is one question,
`names_frame` (`reader/src/names.rs`): the reader looks every quarter of a millisecond, notes the moment, and reads the camera
and every car's place at once; with another reader Python does the same over the pipe, a millisecond at a time. `Chooser` picks the nearest
cars (3 from the cockpit, else 10); a name of one of the nearest `STACKED_MOST` (3) over a nearer one's goes up a line (two at
most), a farther one is left out, as one lifted pushed the next up in turn. A name shown stays at least `KEEP_MOST`, one gone
stays away `AWAY_LEAST`, and one up a line comes down after `LINE_LEAST`, so names do not come, go and bob in a pack. Near an
edge of TSU's picture a name fades out (`edge_share`, over `EDGE_FADE` of its heights): taken away in a single picture there,
names popped as the camera swung (most of the flicker in a trace from camera 3, 2026-12-21). With **Three-letter names above
the cars** (`Settings.car_name_codes`) a tag says the driver's code from the Standings' `codes.DriverCodes`
(`carnames.tag_text`). Each name is a small
layered window of its own (`overlay/name_windows.py`), moved with every refresh of the screen in a thread that touches no Qt: as Qt
windows moved by the app's thread on DwmFlush they moved 46 times a second beside TSU, unevenly (measured 2026-12-20). Between two reads
a name goes on the way it came over the last three (`Paths`), as TSU draws its cars more often than they are read; `Tags` lets it come and
go gently and fainter with the distance. The app's thread draws the tags (`painter.name_tag`) with the Standings' place and colour
(`race.name_labels`). The Mac (since 2026-12-21, seen there that day, shaking round the cars at first) runs the same UnityPlayer.dll in
CrossOver, and the Rust reader in the bottle reads the frame the same way (in Wine looking once a millisecond). The reader keeps the
camera's matrices of the moment the view changed, as the cars take longer to read in Wine, and says when that was on its own clock
(`seen`): `bottle.Pipe` sets that clock against TurboHUD's by the fastest of the last 120 frames, as the frames come over the pipe
and through the GIL milliseconds late by turns. `macos.Native.game_area` is TSU's largest window (`window_bounds`), and the names are
painted in one see-through Qt window over it in the app's thread, only where they change (`overlay/name_canvas.py`): AppKit's windows
are moved in the main thread only. They are placed at each refresh of the screen (`QWindow.requestUpdate`, macOS's display link;
8.33 ms apart on a 120 Hz screen), to half a point on a Retina screen; a timer stands in while the screen gives none. The same
thread draws the HUD, about 20 times a second for 15 to 20 ms, and Qt's drawing keeps Python's lock, so no Python thread could move
the names meanwhile: each name is a Core Animation layer in the window's view (`name_canvas.Layers`), given its place and its
speed (`Tags.ahead`) with a short animation, which macOS's compositor plays on by itself until the next place comes. The log's
`names above the cars: N pictures` line says how evenly they came, and `frames came ... after the fastest` how late the reads came.
The Rust reader keeps each car's chain of transforms (`names::Chains`) and reads a car in one read, checking the chains of 2
cars a frame in turn (`names::CHECKS_PER_FRAME`), as each read in Wine costs about a tenth of a millisecond: 20 cars at three
reads each took as long as TSU's frame, so the last were read off their camera. Small jumps of a new read are eased in
(`name_canvas.Blend`), a larger one held back a moment (`HELD`), and the layers take whole pixels (`kCAFilterNearest`).
To find flicker: `TURBOHUD_TRACE_NAMES=<file>` writes every read's places and every place put (the Mac), and
`experiments/names_trace_replay.py` chooses a trace's names again, comparing ways of choosing by counts;
`TURBOHUD_NAMES_STACK=0` keeps every name on its own line.
Linux has another build of Unity, so the option is not offered there.

**Hide TSU's own HUD** (since 2026-12-06, `core/native_hud.py`, Windows; the Mac since 2026-12-07): TurboHUD presses Space, TSU's
own "hide UI" key (or the player's own, see **The player's own keys** below), once an event, as the player would; TSU's memory and files stay untouched. Space runs
`TS.PlayerHUD.ToggleHUDVisibility`, which sets `m_hudVisible` on the ranking list; the reader reads it
(`LapReader.native_hud`, at the full reads) through the race controller's `m_gameGUI.m_gameHUD
.m_playerHUDs[0].m_rankingListGUI.m_hudVisible` (found in the game's metadata on 2026-12-06) into
`LapState.native_hud`. Space toggles, so `NativeHudHider` presses only while that reads shown, a second
after the cars are on the grid (`race.on_grid`); in a race the player drives only once its lights are out
(`LapState.before_lights_out`: on the grid TSU let the key go by, so its HUD stayed in races, qualifying and
special events while practice and replays had it hidden, the user, 2026-12-09); in a replay too (Space hides TSU's HUD there as well, the
user, 2026-12-06; a miss there leaves only that replay alone), and
only with TSU itself in front (`Native.tsu_in_front`: not TurboHUD's own windows, which `game_in_front`
counts as TSU), since the key goes to the window in front. Windows' `SendInput` sends Space by its scan code
(`Native.press_space`), which games read as a real key. After one press it waits: hidden, done for the
event; shown again later is the player's choice, left so; still shown after 3 s means one press more (`PRESS_TRIES`, 2 in all), then that event is
left alone and the next tried afresh (until 2026-12-09 one miss ended it for the session, so one race whose
press came too early left every later event with TSU's HUD). On the Mac (2026-12-07, not yet seen there) `overlay/macos.py` posts
Space as the keyboard's with Quartz (`CGEventCreateKeyboardEvent`, `kVK_Space`, `CGEventPost` at the HID tap)
to the app in front, TSU in CrossOver; `tsu_in_front` is the frontmost app when its command line runs TSU.exe
(`core.front.front_is_tsu`). macOS posts it only for an app with the Accessibility permission:
`CGPreflightPostEventAccess` checks it, and `ask_key_access` (`CGRequestPostEventAccess`) has the system ask
the player once TurboHUD starts with the option, the auto director or a camera for watching on, or as one is turned on, never on the grid; without it a press
fails and the hider gives up for the session. Linux has no `press_space` yet, and no option.

**In a Soccer match** the director watches the car nearest to the ball (`soccer.BallFollower`: clearly closer, for a moment, and a least
time on each) and the scorer while a goal is called out. TSU's next and previous car are taken to go by its own ranking (`SoccerView.order`,
read afresh, as goals change it). TSU's camera has a second target of its own there (`RaceCamera.m_secondaryTargets`, the `SoccerLogic`), which the
trackside camera (Shift+5) was not seen to use (2026-12-24). So `Settings.soccer_camera` presses 0 there: TSU's special preset, in Soccer made
from its `SoccerCameraSettings` (within the pitch, `followBallAmount` 50).

**Auto director** (since 2026-12-06, `core/director.py`, Windows and the Mac, off by default): while spectating
or in a replay, the camera is turned to the battles with TSU's keys for the next and previous car
(`Native.press_key`). The target: `Battles.held()` (every battle that has lasted `BATTLE_HOLD`, banner or not; the
director keeps `Battles` updated while on, even with the Battle section off), the highest place's, wherever it is;
with none, the round of the field from the top class down (the Standings' order), 20 s each. A battle shot stays while its car fights
(`Battles.fighting`: less than `FIGHT_GAP`, 0.5 s, from the car ahead or behind) and ends once it has been out of the
fight `BATTLE_OVER` seconds, after `NO_SWAP` (30 s) with no swap of places, or once the shot car's new place has held
`POSITION_HELD` seconds (`_battle_end`); a battle whose shot ended is not chosen again for `RECENT` seconds. A hot
battle (`Battles.tightest` at most `HOT_GAP`, 0.1 s) takes the camera from any other shot that lasted `HOT_LEAST`
(`_hot_battles`), not from another hot one (the user, 2026-12-07). At the finish (`_finish`, the user,
2026-12-08), by the leader's seconds to the line (`race.seconds_to_finish`: from the checkpoint passed last, as long
as it took from it to the line on the lap before, `seconds_to_line`; the laps left by the lap or time limit; once a
car is in, every other at its next crossing): from `FINISH_WATCH` (30 s) a battle shown stays while it fights, else
the highest battle, else the leader; from `FINISH_LEADER` (7 s) the leader; over the line `FINISH_HOLD` (1.6 s) on
them, then a battle, else the car nearest its finish within `FINISH_NEAR` (7 s) until it is in. The leader is the
first car in `race.ranked` order that is no pace or safety car. A move of `COVER_FROM` cars or more is made behind a black cover (`AutoDirector.cover`, drawn by
`overlay.window.CoverWindow` below the sections, faded in over `FADE` before the presses and out once the car
is reached, at most `COVER_MOST`), as TSU shows every car it passes. A miss and the next try are one move behind one cover; after
`MISSES_MOST` misses in a row, or `COVER_MOST`, the cover goes and the camera stays where it is for `STAY` seconds (`_stay`).
In an arena event the race order (by checkpoints) is not TSU's, so there it goes to TSU's next car every `SHOT_QUIET`
seconds, one plain cut each (`_arena_round`). Down and Up go one place down and up
the race order in TSU, so it presses towards the target by the race order, the way chosen once per target and
kept (TSU's order and TurboHUD's can differ for two close cars, and turning back went to and fro). The keys are Down and Up (`KEY_PAIRS`, the user, 2026-12-07: no more trying Right first), each press checked
against the camera's car (`LapState.followed`); a press that turns nothing, or is not sent (the Mac without the
Accessibility permission), means trying again `KEY_RETRY` seconds later, never giving up for the session. One press at a time, each checked; a turn of the camera without a press of its own is the
player's (left alone 30 s). Safe as the HUD hider: spectating or a replay (not paused), TSU in front, TSU's HUD
not shown. In a replay (`LapState.followed` is then the replay camera's car) the same Down and Up: while TSU's replay
controls (pause, fast forward) show they take the keys (and Right would fast-forward), so the bar is clicked away
first (`Native.click`, in TSU's window: `overlay.click_spot`). In a
multi-class race (`Battles.classes`, from `car_classes` as the Standings have them) the classes take turns: each new
shot the next class's highest battle, else its leader (`_classes_in_turn`); pace and safety cars (class PC or SC,
or named so) are never a shot. A pair is shown from its attacker, a group of three or more from its front car
(`_shot_car`); another car at the group's front for `FRONT_HOLD` seconds takes the shot (`_group_front`).
On and off also by Ctrl+Shift+D (`HOTKEY_DIRECTOR` on Windows and the Mac, a Hyprland bind running
`--director`, the control socket's `director`) and the tray's Options menu. Windows sends the keys and click by
`SendInput`; the Mac (since 2026-12-07) by Quartz events (`overlay.macos`: the arrows with a real arrow's flags,
Shift as a modifier's change around a camera key's number, the click only inside TSU's own window, found in
`CGWindowListCopyWindowInfo` by the front app's process, so it never lands in another app), with the
Accessibility permission, asked for as the option is on; the black cover is raised to TurboHUD's window level
there (`place_below`). TSU's window is the front process's largest at any level (CrossOver's full screen is at
level 26). While it holds its presses the director says why once in the log (`_waiting`). On Linux the key turns the option but nothing presses keys (no `press_key`).

**The player's own keys** (since 2026-12-20, `core/tsu_keys.py`): as watching begins, and before each new try after the keys
turned nothing, the director reads `keys.json` (Unity's key codes; only read) of the account whose folder has the newest file
(`LiveRace.tsu_data`, in the bottle on the Mac). TSU names no key there for the next or previous car; Down and Up are both
the menu's keys (`Navigation.MenuDown`, `MenuUp`) and Player 1's `brake` and `accelerate`, and which of them the camera
goes by is not known. So it tries the menu's pair, Player 1's, then Down and Up (each once), and keeps the one that turns
the camera. With TSU's own keys that is Down and Up alone. Never pressed: keys with Ctrl, keys with another use under
`General`, `Playback` or `Camera`, and any not in `KEY_NAMES` (Left and Right, Space, Enter ...). Letters go by their place
on a US keyboard.
The same file gives the other keys TurboHUD presses (`PlayerKeys`): `General.HideUI` in place of Space, and for a camera key
`Camera.presets` (`Preset1` to `9`, `PresetSpecial` on 0) with `SpectatorPreset` for Shift. A number that is some camera's
key stays as the player chose it; one that is none stands for its preset (`camera_key_in`). These have the very job, so any
key but Escape, Alt and the mouse will do (`ALL_NAMES`), alone or with Ctrl; Ctrl+Shift is TurboHUD's own. Where the file
is not read: Space, and the camera key as chosen.

**TSU's camera while watching** (since 2026-12-19, `core/watch_camera.py`, Windows and the Mac): the key chosen for spectating or
for recordings (`Settings.spectating_camera`, `recording_camera`; `CAMERA_KEYS`, 0 to 9 alone or with Shift) is pressed once as
each begins, with the director on or off; `DEFAULT_CAMERA` (Shift+5) until the player chooses, nothing once cleared (`NO_CAMERA`). It waits as the director
does (TSU in front, its HUD and replay controls gone, the replay not paused) and goes before the director's keys. General
settings, never in a layout file; a layout's own camera (`Settings.preset_cameras`, `watching_cameras`) comes before them while it is in use. The settings window takes the key by its place on the keyboard
(`settings_window.camera_key`), as it is pressed. Whether TSU changed its camera is not read. `Settings.camera_control` (since
2026-12-30) is over these and the director: off, `watching_cameras` gives no key and `app.directing` is False.

PyInstaller builds only for the system it runs on. Releases on GitHub (since 2026-12-05) come
from the GitHub Actions workflow (`.github/workflows/build.yml`): a tag `vYYYY.MM.DD[.N]` on `main`,
pushed only once the user agrees, builds and smoke-tests TurboHUD on GitHub's Windows, macOS and
Ubuntu 22.04 machines, after the tests on each, and makes a draft release with the three archives and
their checksums, which the user publishes. The Windows and Mac builds carry the Rust reader
(`tools/get_rust.sh` builds it first: a workflow step on Windows, `tools/build_app.py` on the Mac).
Local builds with `tools/build_app.py` (Linux: `tools/build_linux.sh`) are for trying a change.

Without paid code signing, each system warns once on first start:
- Windows SmartScreen: **More info**, then **Run anyway**.
- macOS: the app is blocked first; allow it under **System Settings > Privacy &
  Security > Open Anyway**. An Apple Developer account (paid yearly) removes this.
- Linux: no warning.

## Building TurboHUD, by example

Each system builds its own app, from `main`, in the repository folder; everything the tools fetch stays in
`.buildtools/` (gitignored). The version is `dev` or the release date, `YYYY.MM.DD`, with `.2` for a second
build that day. `--smoke` starts the built app for a few seconds and fails if it does not quit cleanly (close
TurboHUD first). Each archive lands in `releases/` with a `.sha256` file beside it. The checks first: the tests
and Ruff (RESUME.md, "Working notes").

**Windows** (Git Bash for the `.sh` scripts; PowerShell or a command prompt for the rest):
1. The Rust reader, once and after a change in `reader/`: `sh tools/get_rust.sh` (fetches pinned Rust and
   llvm-mingw into `.buildtools`, builds `.buildtools/reader/turbohud-reader.exe`). Without it the app reads TSU
   in Python, slower, and the build warns.
2. The build environment, once: `py -3 -m venv .buildtools\win-build-venv`, then
   `.buildtools\win-build-venv\Scripts\python.exe -m pip install -r requirements-build.txt` (PySide6,
   PyInstaller, Pillow, pinned).
3. Build: `.buildtools\win-build-venv\Scripts\python.exe tools\build_app.py --version 2026.11.20 --smoke`
   gives `releases\TurboHUD-2026.11.20-windows-x64.zip` (`TurboHUD\TurboHUD.exe`, the reader, the guides).

**macOS** (Apple silicon, Terminal):
1. A Python for the build, once: `sh tools/get_mac_python.sh` (a pinned python-build-standalone 3.13 into
   `.buildtools/mac-build-venv`, with requirements-build.txt), so the app starts on older macOS too. Not yet tried
   (backlog item 4); with Homebrew's Python the build stops, as the app would need this Mac's macOS, unless
   `--any-macos` is given.
2. Build: `.buildtools/mac-build-venv/bin/python tools/build_app.py --version 2026.11.20 --smoke`. It runs
   `tools/get_rust.sh` itself for the reader, checks the oldest macOS the app starts on, and gives
   `releases/TurboHUD-2026.11.20-macos-arm64.dmg` (the app, a link to Applications, `Read Me First.txt`).

**Linux** (any distro with Podman, or Docker):
1. Build: `sh tools/build_linux.sh 2026.11.20` (Docker without its group: `sudo sh tools/build_linux.sh ...`).
   It builds in an Ubuntu 22.04 container from the committed files only (`git archive HEAD`: commit first), runs
   `build_app.py --smoke` there and gives `releases/TurboHUD-2026.11.20-linux-x64.tar.gz`, which starts on glibc
   2.35 and newer. Nothing is installed on the PC; the container image is kept for the next build.

## The code

```
launch_turbohud.py      start file; the bundles run the same code
QUICK_START.md, USER_GUIDE.md  the players' guides, in every download (Quick Start.txt, User Guide.txt)
run_turbohud.sh/.cmd    start from the source, setting up PySide6 in .buildtools/venv;
                        also --toggle, --move, --lock, --settings, --preset N, --standings, --director, --quit (Linux, macOS);
                        --install opens the install window (the built app only)
requirements.txt        PySide6, pinned; requirements-build.txt adds PyInstaller
turbohud/
  app.py                start-up: settings, log, section windows, tray menu, shortcuts,
                        commands, the live race
  control.py            the command socket (run_turbohud.sh --toggle and the rest)
  core/                 shared, no Qt
    settings.py         settings and theme, where they live on each system
    hud.py              the sections, their sizes, places, nudges and the grid's screen
    presets.py          layout files per screen size, fitting one to another size, the
                        starting presets, the design screen's frame, and where customization/
                        is (beside the app, or the settings folder; Applications on the Mac)
    simple.py           the Simple menu: the sections it lists for each kind of event, and where they go so that
                        none lies on another (parted)
    setup.py            the setup of a first start (its questions, how many sections each amount shows) and the
                        tutorial's steps; the app makes the layouts (finish_setup, make_layouts)
    fonts.py            the player's own fonts: the customization/fonts folder and its files,
                        after the shipped ones (assets/fonts)
    styles.py           the HUD styles (Classic, Broadcast, Cockpit, Minimal, Broadcast Pro, Turbo): each a font, panel,
                        text edge and bar look, and the geometry of their bars
    turbo.py            where everything goes on a card of the Turbo style
    pitstops.py         the Pit stop's strip (Turbo) and its Cockpit card
    board.py            what the boxes of an arena event's drivers show (King of the hill, Sumo, Deathmatch, Tag)
    lineup.py           the Teams section: each team's players and what each has brought
    teamscore.py        the Team score: each team's rounds won and the flags it carries
    hill.py             the King of the hill's times
    sumo.py             the Sumo: who is in, who pushed whom out
    deathmatch.py       the Deathmatch, with teams or without: health, who was wrecked by whom, rounds
    tagevent.py         the Tag: who is it, who tagged whom
    soccer.py           the Soccer score: its clock, and its list of goals made from TSU's totals
    soccerplay.py       and the kickoff, saves and clears it calls out, told from the ball and the cars
    arenamap.py         the Arena map: the learnt floor, and the cars on it
    pitch.py            the pitch of a Soccer match from the level's parts, and its cars and ball
    ballarrow.py        in Soccer, where the ball is while it is out of TSU's picture
    rockets.py          the Rockets sections: when the next booster or rocket can go, and what each kind does
    crosshair.py        the Crosshair's shapes and its look
    aim.py              its moving mark: where the car's nose points in TSU's picture
    pictures.py         the player's own images: the customization/images folder and what is kept of each
    summary.py          the line on how the player's race went, as they finish
    news.py             What's new: a few lines for players on each release, shown once after an update
    packed.py           the player's images and fonts inside a layout file: packed as it is exported, checked and
                        put in the folders as it is imported, never over a file there
    lapline.py          how far round the lap each checkpoint is, for the Lap line
    pedalgraph.py       the pedals' last seconds, for the Pedal graph
    rev_colours.py      the Turbo style's colour sets: its speedometer's, and any section's
    speedometers.py     the Turbo style's speedometers beside its dash
    il2cpp.py           finds the game's classes and fields by name
    menu_themes.py      the 12 colour themes of the move-mode panel (its Theme page), each a main
                        colour and an accent, the palette worked out from them; Settings.menu_theme
                        keeps the one picked
    race.py             reads the race and works out what each section shows
    preview.py          move mode's preview: a made-up race at Laguna Seca, through race.py
    trackmap.py         the track map: the learnt track and which cars show
    flags.py            TSU's flags as country codes
    flagstack.py        the yellow flag alone where both are in one spot (a blue frame: option)
    leader.py           the race leader banner: when a new leader, the final lap or the winner shows, and its fade
    flagalerts.py       capture the flag's alerts: a flag taken, dropped or brought home
    fastest.py          the fastest lap banner: when a lap beats the race's fastest, and its fade
    gridplaces.py       the places on the grid, for the Standings' places won or lost
    savedlaps.py        the best laps kept from event to event, for the delta
    hotlapsectors.py    each driver's sectors while hotlapping, for the Standings' Sectors column
    arrows.py           the overtake arrows: which drivers' places changed, and the turn's timing
    codes.py            three-letter driver codes, the player's own from TurboMetrics' list first
    eventcolumns.py     the Arena standings' columns for each kind of arena event
    eventpoints.py      what each kind of arena event gives beside the places' points
    session.py          a session's points standings if the event running ended now
    battle.py           the battle warning while watching (Race Director mode): which two cars, when
    watched.py          the watched driver's banner while watching (Race Director mode): who, and when
    director.py         the auto director (Race Director mode): which car TSU's camera is turned to, and the keys
    rumble.py           how strongly the controller rumbles on curbs and terrain
    tsu_keys.py         the player's own keys in TSU for the keys TurboHUD presses, from its keys.json
    watch_camera.py     TSU's camera key pressed once as spectating or a replay begins
    front.py            whether the HUD shows: hidden while another program than TSU is in front
    game_watch.py       whether TSU has quit, for Quit TurboHUD when TSU quits
    classorder.py       which class is on top in the Standings: by the race's fastest laps, settled once
    class_registry.py   the car classes a clan tag can name, TSU's ten teams, and their colours
    stalls.py           short freezes of the whole HUD and slow garbage collections, for the log
    memory.py           TurboHUD's own memory for the log: the total, its parts (Python, the C heap,
                        the drawn texts) and, with TURBOHUD_TRACE_MEMORY=1, where Python's grew
    system_env.py       the environment for system programs TurboHUD starts (TSU, hyprctl)
    install.py          installing the built app, its launcher and start at login, uninstalling
    start_game.py       Start TSU with TurboHUD: asks Steam to start the game (the Mac: the bottle's Steam)
    errorlog.py         errors nobody caught, and Qt's warnings, in the log, each once
    hints.py            the short hints over the game: which, when, and when no longer
    carnames.py         the names above the cars: Unity's camera and transforms, where a name goes, which show
    native_hud.py       Hide TSU's own HUD: when to press Space, TSU's own key for it (Windows, the Mac)
  tsu/                  the game
    probe.py            Linux: the memory probe (started with TSU by the launch option)
    client.py           the race in a background thread; Linux: talks to the probe
    gamelog.py          TSU's log: whether an event runs
    gameflags.py        TSU's own flag images, read from the player's copy of the game
    gamecars.py         TSU's cars from above, drawn from the meshes in the player's copy of the game
    controller.py       Linux: the gamepad's triggers, stick and buttons; the buttons one chooses
    xinput.py           Windows: the same of an Xbox-style controller
    steampad.py         Windows: the same of the Steam Controller, from its own reports
    rumble.py           the controllers' motors, and on the Mac what the player does with them, through SDL 2
    winmemory.py        Windows and CrossOver: reading TSU as a Windows program
    bottle.py           macOS: finds TSU's bottle and starts the reader there; Windows:
                        starts the reader beside TSU (LocalReader); asks it over a pipe
    bottle_reader.py    the reader in Python (with a Windows Python in the bottle):
                        the fallback, TURBOHUD_PY_READER=1
  hud/painter.py        Qt drawing of text, bars and flags; the texts kept per font, each
                        section drawn in its own font or the global one (`using`), its
                        colour map (`colours`, `shaded`: hud.COLOUR_BLIND) and its HUD style
                        (`styled`: bars, tire rings, the delta bar)
  hud/graphs.py         the Pedal graph, the Lap line, the Team score, the King of the hill, the Sumo, the Deathmatch, the Tag and the Soccer score
  hud/arena.py          the Team score, the King of the hill, the Sumo, the Deathmatch, the Tag and the Soccer score in the other HUD styles' looks (Classic's in graphs.py)
  hud/arenamap.py       the Arena map
  hud/pitch.py          the Pitch map and the Pitch close-up
  hud/rockets.py        the four Rockets sections
  hud/crosshair.py      the Crosshair
  hud/pictures.py       the player's own images, read once and scaled once
  hud/turbo.py          the Turbo style's panel, cards, headings, delta bar and radar face
  overlay/
    window.py           the section windows (drawings: blue flag, delta bar, radar, track
                        map), the one-window canvas (Mac), the grid and the move-mode panel:
                        TurboHUD's one window (since 2026-12-08), as the mockup the user chose:
                        Rajdhani and Orbitron (assets/fonts), a title bar with a fold button,
                        pages in a list at its left (Racing, Teams & Arena and Images: one sections page,
                        each its side of hud.PANEL_CATEGORIES (ARENA_CATEGORIES, IMAGE_SECTIONS), each section's
                        Show switch, the picked one's options beside the list; Look: global style, size and
                        font), a bar at the bottom; it takes in the settings' tabs and the
                        layouts as pages. Styled by one sheet from its theme (menu_sheet),
                        widgets by their menu_role. Its size and place dragged by hand are kept
                        (Settings.panel_size, panel_place); no label or row outside
                        its pages' scroll areas wraps or folds (flow.py), as Windows
                        gives a top-level window whose layout has a height for its width that
                        height whenever TurboHUD resizes it
    flow.py             rows and columns that fold as TurboHUD's window gets narrower
    layout_items.py     mends PySide's addLayout, which keeps objects of items Qt has deleted
    settings_window.py  tabs Look, Colours, Sections and General (sizes, text colours, options,
                        warning times, reads a second), taken in as pages of the panel, each
                        section's options on its card there, Look and Colours below the
                        panel's own of these (MovePanel.adopt_settings; embed
                        hides what the panel has itself)
    simple_menu.py      the Simple menu, a page the panel shows instead of its own (MovePanel.set_simple); its
                        pictures are assets/preview/look-*.png; the app does what is clicked (set_simple_...)
    section_bar.py      the small bar beside the section selected, a window of its own; after Hide it stays, with Show (app.step_bar: hud.bar_spot finds
                        its place; it stays while the pointer is on it)
    search.py           the full menu's search: reads the options off the pages (MovePanel.entries), so new ones are found
    setup_page.py       the setup's three questions, shown by the panel instead of either menu (MovePanel.set_setup;
                        pictures: assets/preview/setup-*.png), and the tutorial's line above the Simple menu
    layouts_window.py   the event one is in and its layout, which layout loads (a line per kind of event,
                        Driving and Watching), the player's layouts (name, key), layout files and the
                        design screen: the panel's Layouts and Screen pages (embed)
    dialogs.py          file and message windows that open above TurboHUD's own; on the Mac Qt's file window, with
                        the connected drives at its left (side_places), as it does not show /Volumes
    class_sheet.py      the list of car classes, opened from the settings
    news_window.py      the What's new window
    watch_rows.py       the clicks on the Standings' drivers while watching
    dropdown.py         the dropdowns' open lists in the theme's look
    install_window.py   the install window: menu entry, Start TSU with TurboHUD, start at login, the Steam
                        launch option
    windows.py          Win32: RegisterHotKey, focus hand-back
    name_windows.py     the names above the cars on Windows: their windows and thread
    ball_arrow.py       the arrow to a ball out of view in Soccer: a small window at the edge of TSU's picture
    aim_mark.py         the Crosshair's moving mark: a small window over TSU's picture, with a line to the fixed one if asked for
    name_canvas.py      the names above the cars on the Mac: one window over TSU's picture
    macos.py            Cocoa: window level above Fullscreen, all Spaces; Carbon hotkeys
    linux.py            Linux: Hyprland or XWayland; shortcuts on Hyprland only
    hyprland.py         asks Hyprland to float, place and pin TurboHUD's own windows, binds its keys
assets/                 the icon; presets/ (the shipped layouts per screen size, and in
                        starting/ the five starting presets per size); preview/ (move mode's made-up
                        race); resources/ (the winner banner's picture); fonts/ (free fonts
                        for every player, OFL or Apache 2.0, with their licences and read-me)
experiments/            the probes and measurements that settled the design
tsu_memory_probe.py     what the Steam launch option runs for a TurboHUD from the source
packaging/              the read-me texts that go into the downloads
reader/                 the reader in Rust (a Windows program, no dependencies): in the
                        bottle on macOS, beside TSU on Windows; answers as bottle_reader.py does
tools/build_app.py      PyInstaller build, archive and smoke test for this system
tools/make_layouts.py   the shipped layouts and starting presets from the user's own designs
tools/build_linux.sh    the Linux build in an Ubuntu 22.04 container
tools/get_rust.sh       Rust and llvm-mingw into .buildtools (pinned), then builds the Rust reader
tools/get_mac_python.sh a pinned Python for the Mac build, for older macOS versions too
tools/get_windows_python.sh  a pinned Windows Python, by hand, for the Python reader
tools/privacy_check.py  the pre-push hook that keeps personal data out of commits
tools/run_tests.py      runs the tests a change reaches (by what imports the changed files),
                        many processes at once, the slowest files split
tests/                  unit tests on any system
```

A tray icon (the menu bar on the Mac) offers Move mode, Options (the on/off options),
Relearn this track's map, Settings…, About, Install TurboHUD… or Uninstall TurboHUD…, and Quit;
on Linux desktops other than Hyprland, which have no shortcuts in TurboHUD, the commands
above can be bound to a key in the desktop's own settings. First build sizes: Windows 40 MB ZIP, Mac 28 MB ZIP (75 MB
unpacked), Linux 74 MB `.tar.gz` (with Qt's X11 libraries packed in).

