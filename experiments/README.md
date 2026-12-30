# Experiments

Throwaway probes that answer one question each before TurboHUD's design is fixed.
They are not part of the app. The memory probe's launcher, `tsu_memory_probe.py`, which the
Steam launch option runs for a TurboHUD from the source, is in the repository's top folder
since 2026-12-05 (see below).

## Overlay probe (`overlay_probe.py`)

Question: can a see-through, click-through, always-on-top window sit over TSU? On the
Mac this also decides whether one Windows app can serve both systems by running inside
CrossOver.

The probe shows a dark, semi-transparent box with a seconds counter. It uses plain Win32
calls and only Python's standard library.

### Run it
1. Start TSU in a window, or on the Mac with Fullscreen off (see Results), and drive
   onto a track.
2. Start the probe:
   - Mac: `sh experiments/run_overlay_probe_mac.sh`. The first run downloads a portable
     Windows Python (3.13, checked against its SHA256) into `.buildtools/win-python`.
     It runs in the `Steam` bottle; set `TURBOHUD_BOTTLE` for another one.
   - Windows: `py -3 -B experiments\overlay_probe.py`
3. The box starts in move mode (lighter blue, with **Lock** and **Close** buttons at the
   bottom left and a resize grip in the bottom-right corner). Drag the box to move it,
   drag the grip to make it bigger or smaller, then press **Lock**. Locked, the blue
   tint and buttons disappear and only the text shows (with a thin shadow). The box is
   then click-through, so the mouse can no longer reach it:
   - **Ctrl+Shift+L** unlocks it (and locks it again)
   - **Ctrl+Shift+Q** quits
   No Alt key is needed, so this works on a Mac keyboard.
4. If the shortcuts do not arrive, quit with Ctrl+C in the terminal, or wait (10 minutes
   by default).

Position and size are saved when you lock or quit, in `.buildtools/overlay_probe.json`
(gitignored), and the next run starts there. The first run is 640x240 at the top left.

Options: `--x`, `--y`, `--width`, `--height` (pixels, instead of the saved ones),
`--alpha` (opacity of the move-mode tint, 0-255), `--seconds`, and `--locked` to start
click-through.

### What to check
| Check | Pass when |
| --- | --- |
| Visible | The box shows over the game while you drive. |
| See-through | In move mode the game shows through the blue tint; locked, only the text shows. |
| Movable | In move mode the box follows the mouse while you drag it, and the grip resizes it. |
| Pointer | The mouse pointer shows over the box in move mode (the log says when the game hides it). |
| Stays on top | The box stays visible after clicking into the game and while driving. |
| Click-through | Locked, clicking on the box steers or clicks the game; "clicks received" stays at 0. |
| Shortcuts | Ctrl+Shift+L and Ctrl+Shift+Q work while the game has focus (the log shows them). |
| Live updates | The seconds counter keeps counting while the game runs. |
| Game unaffected | No stutter or lost keyboard input in the game. |

The terminal log is also saved to `.buildtools/overlay_probe.log` (gitignored, replaced
on each run). It shows the window styles Wine or Windows kept, the result of a hit test
at the box's centre, each change of the focused window (its size and whether it keeps
itself on top), whether the mouse pointer is shown, and each time the game came in front
of the overlay. The probe then puts the overlay back on top.

### Results

**macOS, CrossOver (2026-10-23).** Tested by hand over TSU in the `Steam` bottle.

| TSU display setting | Overlay |
| --- | --- |
| Windowed | Works |
| Fullscreen Exclusive, with Fullscreen off | Works |
| Fullscreen (with or without Exclusive) | Never visible |

Where it works: the box shows over the game, moves and resizes. Locked, its background
is fully hidden and clicks pass through to the game. Ctrl+Shift+L and Ctrl+Shift+Q arrive
while TSU has focus.

In Fullscreen, TSU makes its window always-on-top and covers the whole screen. The probe
puts itself back in front, and Windows' window order (as Wine reports it) then has the
overlay in front. Still, the Mac never shows it, not even when the overlay itself covers
the whole screen. So the macOS window level Wine gives a full-screen window is above
anything another Wine window can reach. **An overlay that works over TSU's Fullscreen
mode on the Mac cannot come from inside CrossOver.** It needs a native macOS window
outside the bottle.

Other findings:
- A box that takes the mouse (move mode) blocks the game's mouse input under it: with a
  near-screen-sized box, TSU's menu cursor seemed to freeze until the box was locked. Move
  mode should be a short, deliberate step.
- TSU hides the system pointer at times. The overlay must set its own pointer in move
  mode, or there is none.

Not tested yet: Windows; stutter or lost input over a long drive.

## Native Mac overlay probe (`mac_overlay_probe.py`)

Question: can a native macOS window, outside CrossOver, show over TSU when its
Fullscreen setting is on?

The probe is a plain Mac program: a transparent, click-through window with white text and
a seconds counter, at a window level above full-screen windows and allowed on every
Space. It calls macOS through ctypes and needs only Python's standard library.

### Run it
1. Set TSU to **Fullscreen** and drive onto a track.
2. In a terminal: `/opt/homebrew/bin/python3.13 -B experiments/mac_overlay_probe.py`
3. Look for the text at the top left of the screen.
4. **Ctrl+Shift+L** switches to move mode: the box gets a blue tint, the overlay becomes
   the active app (so the pointer shows), and you can drag the box. Ctrl+Shift+L again
   locks it, saves the position and hands the focus back to the game. Going back to the
   game in another way (clicking into it) locks the box too: the game's mouse handling
   gets out of step if it is played while the overlay is in move mode.
5. Quit with **Ctrl+Shift+Q**, with Ctrl+C in the terminal (when the terminal has
   focus), or wait (10 minutes by default).

Both shortcuts are system-wide hotkeys, which need no permission.

Options: `--x`, `--y` (points from the top left, instead of the saved position),
`--width`, `--height`, `--seconds`,
and `--level` (`floating`, `menu`, `status`, `popup`, `screensaver` (default) or
`shielding`, which is above even a captured display).

The log, also saved to `.buildtools/mac_overlay_probe.log` (gitignored), shows whether
macOS counts the overlay as visible, and the large windows on screen, front to back, with
their owner and window level (TSU's shows as `TSU.exe`). Window titles are not read.

### What to check
| Check | Pass when |
| --- | --- |
| Visible | The text shows over TSU in Fullscreen, also after clicking into the game and while driving. |
| Click-through | Locked, clicks on the text reach the game. |
| Shortcuts | Ctrl+Shift+L and Ctrl+Shift+Q work while the game has focus. |
| Move mode | The pointer shows, the box can be dragged, and locking gives the game its focus back. |

### Results

**macOS (2026-10-23).** Tested by hand over TSU with its **Fullscreen** setting on.

- The text is clearly visible over the game the whole time, also while driving and after
  clicking into the game. No stutter.
- Locked, clicks pass through to the game.
- Ctrl+Shift+L and Ctrl+Shift+Q work while TSU has focus.
- Move mode works: the pointer shows and the box can be dragged. Clicking back into the
  game locks it.

Why this works where the CrossOver probe did not: in Fullscreen, TSU's window is at macOS
window level 26 while it is the active app (0 when it is not). A window inside CrossOver
reaches only level 3 (floating). The native overlay sits at level 1000.

**The overlay for TSU's Fullscreen on the Mac must be a native macOS window.** It works
outside the bottle and needs no permission (no screen recording, no accessibility).

Other findings:
- Using the game while the overlay is in move mode (the overlay is then the active app)
  puts the game's mouse handling out of step. Locking, which activates the game again,
  repairs it, so move mode now ends as soon as the game becomes active.
- In TSU's in-game menu, the pointer jumps to the Camera button and disappears for good
  once the gamepad is used. This happens without any overlay too: it is TSU's own
  behaviour and has been reported to its developer.

## Qt overlay probe (`qt_overlay_probe.py`)

Question: can a Qt (PySide6) window, TurboHUD's chosen stack (`docs/HOW_IT_WORKS.md`), do what
the two native probes do, with HUD graphics drawn by Qt?

The probe shows a test HUD: outlined text, a lap-style clock, a bar that empties once a
minute, and a small map with a dot going round. Qt makes the window transparent,
click-through and always on top. On the Mac, a few ctypes calls (from the native Mac
probe) raise it to the screen-saver level on every Space and register the shortcuts; on
Windows, ctypes registers the shortcuts. Linux has no shortcuts yet.

### Run it
1. Set TSU to the mode to test (on the Mac: **Fullscreen**) and drive onto a track.
2. Start the probe. The first run creates `.buildtools/qt-venv` (gitignored) and
   installs the pinned PySide6 from `experiments/requirements-qt.txt` into it:
   - Mac or Linux: `sh experiments/run_qt_overlay_probe.sh`
   - Windows: `experiments\run_qt_overlay_probe.cmd` (needs Python 3.10+ with the `py`
     launcher)
3. The HUD starts locked at the top left. **Ctrl+Shift+L** switches to move mode: blue
   tint, the pointer shows, drag the box, resize it at the bottom-right corner, then
   **Lock** (or Ctrl+Shift+L). Clicking back into the game also locks it.
4. Quit with **Ctrl+Shift+Q**, **Close** in move mode, Ctrl+C in the terminal, or wait
   (10 minutes by default).

Placement is saved in `.buildtools/qt_overlay_probe.json` and the log in
`.buildtools/qt_overlay_probe.log` (both gitignored). Options: `--x`, `--y`, `--width`,
`--height`, `--seconds`, `--level` (macOS, as in the native Mac probe) and `--move` to
start in move mode (needed on Linux, which has no shortcuts yet).

### What to check
| Check | Pass when |
| --- | --- |
| Visible | The HUD shows over TSU (on the Mac in Fullscreen), also after clicking into the game and while driving. |
| Looks | Text, bar and map are smooth and readable over bright and dark parts of the track. |
| Click-through | Locked, clicks on the HUD reach the game. |
| Shortcuts | Ctrl+Shift+L and Ctrl+Shift+Q work while the game has focus. |
| Move mode | The pointer shows, the box can be dragged and resized, and locking gives the game its focus back. |
| Game unaffected | No stutter or lost input while the map dot moves 20 times a second. |

### Results

**macOS (2026-10-24, PySide6 6.11.2).** Tested by hand over TSU with **Fullscreen** on, both
with Fullscreen Exclusive off and on: everything works as planned.

- The HUD shows over the game, and the text is crisp.
- Locked, clicks pass through; the shortcuts and move mode work.
- The game runs fine, with no stutter while the map dot moves.

**Qt works for TurboHUD's overlay on the Mac,** with the small ctypes part for the window
level and the shortcuts. Not tested yet: Windows, Linux.
PySide6 takes about 335 MB in the development environment on the Mac; a bundled app
would include only the parts it uses.

## Memory probe (`tsu_memory_probe.py`, Linux)

Question: can TurboHUD read TSU's memory on Linux, and only TSU's, without changing the
system?

The probe is now part of the app (`turbohud/tsu/probe.py`); `tsu_memory_probe.py` in the
repository's top folder only starts it, for a TurboHUD run from the source (the built app has
`--probe`). Likewise the lap reader's
logic is in `turbohud/core/il2cpp.py` and `turbohud/core/race.py`, and
`tsu_lap_reader.py` is a terminal view of what the overlay shows.

Linux (Yama `ptrace_scope` 1) lets a program read another program's memory only if it
started it. So the probe starts TSU: Steam runs the probe, the probe runs the game. It
then may read TSU's memory and nothing else's. No sudo, no `setcap`, no system setting;
the right ends when the game quits. It only reads (`process_vm_readv`), never writes,
and never pauses the game. If the probe fails, the game still runs.

### Run it
1. Without the game: `python3 -B tsu_memory_probe.py --self-test`. It reads
   a program it started (should work) and the terminal (should be refused).
2. In Steam: Turbo Sliders Unlimited > Properties > General > Launch Options:
   `python3 /home/<user>/<folder>/TurboHUD/tsu_memory_probe.py %command%`
3. Start TSU from Steam and wait until the menu shows.
4. Read `~/.config/TurboHUD/memory_probe.log`. `OK: read 16 bytes of GameAssembly.so`
   means it works.
5. Clear the launch option again to start TSU without the probe.

### Finding the lap time (`tsu_memory_scan.py`)
While TSU runs through the probe, the probe answers read-only requests (memory map,
read, search) on `$XDG_RUNTIME_DIR/turbohud/tsu-memory.sock`, which only this user can
open; it goes away when the game quits. TSU keeps lap times as whole numbers in steps of
0.1 ms (`lapTimeIn100us` in its code), so a lap of 1:35.421 is one of 954210-954219.
1. Drive a lap alone (hotlap) and note the lap time the game shows.
2. `python3 -B experiments/tsu_memory_scan.py find 1:35.421`
3. Drive another lap, then `python3 -B experiments/tsu_memory_scan.py refine <new time>`.
4. Repeat until a few places remain; `show` lists them.

### Results
- 2026-11-01, Omarchy Linux: self-test passes (own child readable, terminal refused).
- 2026-11-01, Omarchy Linux, over TSU started from Steam: the probe found `TSU.x64`
  and read the start of `GameAssembly.so` (OK).
- 2026-11-01, Omarchy Linux, hotlap alone, laps 1:39.647 and 2:40.032: the lap data was
  found in memory (heap addresses, different on every start). All times are int32 in
  steps of 0.1 ms.
  - **Lap list:** an array of 12-byte entries `{flags, lap number, lap time}`, one per
    lap of the event's lap limit (the length, 13, sits 12 bytes before the first lap
    time's entry ends).
  - **Player lap state:** `{?, time the last lap finished on the race clock, best lap,
    laps completed}`, e.g. `1, 267.2984 s, 99.6479 s, 2`.
  - **Race clock:** 32 bytes after a copy of the best lap; follows real time but changes
    in irregular steps (about every 0.7-1.7 s).
  - Current lap time = race clock - time the last lap finished. Checked live.
  - Also found: a list of times 0.1025 s apart, probably the replay recording.
  - Still open: a stable way to find these places at each start (through the game's
    type information), and a smoother clock.

### Live lap data by name (`tsu_lap_reader.py`)
The addresses above change on every start. The game's IL2CPP type information is mapped
into its memory (`global-metadata.dat`), and every loaded class has a runtime record
pointing to its name, its fields (name and position) and its static fields. So the
reader finds everything by name, in about 0.1 s, with no stored addresses:
`TS.Services.sm_instance.m_activeServer.m_eventListener.m_eventState`, then
`times` (race clock, 50 ticks a second, and the event's time limit) and the local
`players[i]` (`m_localHumanIndex >= 0`) `.m_stats` (`TS.PlayerRaceStats`:
`m_lapsCompleted`, `m_lapsToFinish`, and per lap `m_checkpointTimesForLaps[lap].m_times`,
120 checkpoint times whose first is the lap's start).
Read while TSU adds a time, the list can already count the new slot while it still holds 0
(seen 2026-11-21 in a tester's video of an online race: one car's gap to the leader was
-254.942 for two or three frames, twice, at two checkpoints in a row). A time of 0 is
therefore taken as not yet written, except at the very start of a race.

`python3 -B experiments/tsu_lap_reader.py` prints lap, current, last and best lap and the
time left twice a second.

- 2026-11-01, Omarchy Linux, hosting a session alone: works live, e.g.
  `lap 3/13  current 0:36.545  last 1:24.095  best 1:24.095  time left 17:25.900`.
  Compared with the game's own lap times by the user: they match exactly. Not yet
  tried as a client on someone else's server (the event controller is then another
  class).

### Fuel, tire wear and speed: where to look (`tsu_vehicle_dump.py`)
From the class and field tables in `global-metadata.dat` (version 29, read offline;
field positions are only known at runtime):
- The local `TS.EventPlayer` has `m_vehicle` (`TS.Vehicle`). Its `m_state`
  (`TS.VehicleState`) has `fuelConsumption`, `tireWear`, `hitPoints`, `inPitArea` and
  `tireCompoundAndChangeTicks`; its `m_stateUpdater` (`TS.CarStateUpdater`) has
  `m_forwardSpeed`, `m_speedOnFrontSurface`, `m_oldSpeed3d` and `inPit`.
- `TS.AIPittingEstimator` (the AI's pit planning) keeps `m_fuelPerLap`,
  `m_tireWearPerLap`, `m_fuelConsumptionAtStartOfLap`: TurboHUD can work out the same
  per lap from the lap starts it already reads.
- Methods named `GetEstimatedLapsWithFuel`, `GetSpeedInMetersPerSecond` and the HUD texts
  "Moving: {0} / {1}Mph" hint at the units, still to be confirmed.

`python3 -B experiments/tsu_vehicle_dump.py` lists every simple field of these objects
with its value once; `--watch` prints the likely ones twice a second while driving.
Not yet run in a race.

### Live delta: car position and checkpoint lines
Found live on 2026-11-01: the local player's `m_statsUpdater` (`TS.PlayerRaceStatsUpdater`)
has `m_checkpoints` (`TS.Checkpoints`), whose `m_checkpoints` list holds the 120
`TS.Checkpoint` objects; each has `m_properties` (`TS.CheckpointProperties`) with the two
ends of its line, `position1` and `position2` (Vector3; x and z are the ground plane).
The car's position is `TS.Vehicle.m_statsNewPosition` (Vector3), updated every tick.
Checked by geometry: with 35 checkpoint times in the current lap, the car sat between
lines 34 and 35, so time i belongs to line i. Lines 1 and 119 record the same time as
their neighbours 0 and 118 (they are close to them); that does no harm.

### Fuel, tires and speed: confirmed in a drive (2026-11-01)
With fuel and tire wear on, `TS.VehicleState.fuelConsumption` and `.tireWear` count what
is used up, from 0. Per lap (about 1:22) they grew by about 10,100 and 151,000; the
player saw about 6 % fuel and 2.5 % tires per lap. Constants from the metadata's default
values: `TireWearSettings.MaxTireWear` = 5,760,000 (so 2.6 % a lap; on 2026-11-17 found to be only the most
endurance, 7200 s x `StandardTireWearPerSecond` 800: a tire is worn out at its compound's endurance x 800),
`FuelSettings.MaxFuelConsumptionPerSecond` = 150 (3 a tick at full throttle); the tank is
the event's `FuelSettings.maxFuelConsumptionInEvent` (reached through
`CarStateUpdater.m_fuelSettings`), not yet read live. `CarStateUpdater.m_forwardSpeed`
peaked at about 57, taken as metres a second (205 km/h), not yet compared in game.
Some checkpoints are two lines at the same spot (6/7, 12/13, 23/24, 28/29 on the track
driven) or one line in two pieces (109/110, 111/112), with the same time.

### Throttle and brake (2026-11-01)
`TS.CarControls` (`CarStateUpdater.m_controls`): `gas` and `brake` are floats but only
take 0, 1/3, 2/3 and 1 (also kept as `gasInThirds`/`brakeInThirds`, int 0-3): TSU rounds
input to thirds. Sampled together with the Steam Input virtual pad (`/dev/input/js1`,
"Microsoft X-Box 360 pad"): game throttle follows axis 5 (right trigger, correlation
0.97), brake axis 2 (left trigger, 0.8); triggers run from -32767 to 32767.
While a race is set up the reader reports `m_eventListener is null`; in the menu
`m_activeServer is null`.

### Steering: where to look (2026-11-28, from the metadata, offline)
`TS.CarControls` has `steer` beside `gas` and `brake` (the input; `TS.VehicleControls` packs it with
`SteerMask`, `SteerAmountMask` and `sm_steeringAmounts`, so likely in steps). `TS.RotationUpdater`
(`CarStateUpdater.m_rotationUpdater`) has `m_steering`, the wheels' turn that TSU eases towards the input
(`TS.SteeringProperties`: `maxSteering`, `changeSpeed`, `changeReturnSpeed`, `neutralReturn`). TurboHUD's
steering bar first read `m_steering`: in a race (2026-11-29) it lagged the input, still turned after letting go,
and `maxSteering` was not found through `RotationUpdater.m_properties`. It now reads `steer` (a float). In a
race on Windows (2026-11-29, Brands Hatch, about 5 minutes) it took only 7 values: -1, -2/3, -1/3, 0, 1/3,
2/3, 1, so TSU rounds steering to thirds like throttle and brake; a finer bar needs the controller itself.
The device flag below read as nothing there (`device not read`), so TurboHUD no longer reads it. The device: `TS.PlayerControlsSettings.m_joystickActive` (`EventPlayer.m_controlsSettings`); TSU's
`TS.Joysticks` and `TS.JoystickProfile` (`deadZone1`, `deadZone2`) handle the controllers themselves.

### Steering: no finer copy of the stick in TSU (`tsu_controls_probe.py`, 2026-11-29, Windows)
A Steam Controller (Valve's receiver, vendor `28DE`) is seen only by what Steam starts: XInput in
TurboHUD sees no controller, so TSU's own copy of the stick was looked for. The probe walked
`TS.Joysticks.sm_instance`, the local player's controls and the car's `CarControls` (87 objects,
5546 numbers) and sampled them for 30 s while the stick went slowly from full left to full right.
Nothing followed the steering finer than TSU's thirds: only `CarControls.steer` (7 values) and packed
copies of it (`CarControls.m_controls`, the controls queue's events). TSU asks Unity for the axis each
tick and keeps only the rounded value; `JoystickInputReader.m_value` is not in use while driving.
`TS.Joysticks` counted one connected controller (`m_connectedJoystickCount` 1).
The device: `EventPlayer.m_localControls` is the `TS.PlayerControlsSettings` (its `left` and `right` are
key codes, 276 and 275, Unity's arrow keys); its `m_joystickActive` was 1 with the controller in use.
`EventPlayer.m_controlsSettings`, read before, is the whole `TS.ControlsSettings`: why it read nothing.

### The Steam Controller's own reports (`steam_controller_probe.py`, 2026-12-15, Windows)
Yes, TurboHUD can read the Steam Controller of 2026 itself while Steam runs. Its receiver (`28DE:1304`) has five
channels of the maker's own kind (usage page `FF00` up), all opened for reading and shared; the one controller came
on the first: report `0x42`, 54 bytes, about 260 a second, beside a few `0x43` (battery), `0x44` and `0x7b`. In it, as
SDL's driver has it (`SDL_hidapi_steam_triton.c`), the buttons as 32 bits, then the triggers (0 to 32767) and the
stick (-32767 to 32767) in full. Every button was seen, the back ones too; nothing has to be sent. Not tried: by cable
(`1302`), by Bluetooth (`1303`, report `0x45`), with TSU running.

## Memory inside the CrossOver bottle (`bottle_memory_probe.py`, macOS)

Question: can TurboHUD read TSU's memory on the Mac, where TSU runs as a Windows game
in a CrossOver bottle, without weakening the system?

From outside the bottle, no. TSU's Mac process is CrossOver's `wineloader`, signed by
CodeWeavers with the hardened runtime and without `get-task-allow`, so macOS refuses
`task_for_pid` on it (checked: KERN_FAILURE, 5) unless System Integrity Protection is
turned off or CrossOver is signed again. Neither is acceptable.

From inside the bottle, yes. There every program is a Windows program under the same
Wine server, which already holds each bottle process's task port, so `OpenProcess`
(PROCESS_VM_READ) and `ReadProcessMemory` work as on Windows, for programs of the same
bottle only. TSU's own `UnityCrashHandler64.exe` and Steam's overlay already do this.

The probe runs in the bottle with the portable Windows Python of the overlay probe. It
only reads: finds TSU.exe, lists its memory (VirtualQueryEx), finds the mapped
`global-metadata.dat`, times reads, then runs TurboHUD's own lookup by name
(`turbohud/core/il2cpp.py`, `race.py`) and, if a race is on, reads it as the HUD would.
It prints no player names or IDs.

### Run it
1. Start TSU in CrossOver (any screen; for the race reads, drive onto a track).
2. `sh experiments/run_bottle_memory_probe_mac.sh` (`--reads N` for the number of race
   reads, 40 by default). Bottle `Steam` unless `TURBOHUD_BOTTLE` names another.

### Results
**macOS 27.2, CrossOver 26.3, TSU in its main menu (2026-11-04):**
- TSU.exe found and opened for reading; 1040 readable regions, 0.93 GiB, listed in
  0.12 s.
- `global-metadata.dat`: Wine gives no mapped file name, so it is found by its first
  bytes; its first 4 KiB match the file in the game's folder.
- Reads: about 225 µs each whatever the size up to 4 KiB (a round trip through the Wine
  server), 0.7 to 0.9 GiB/s for large ones. A race read (about twenty small reads) so
  comes to about 5 ms, fine at 20 a second; the online search reads 1 GiB in about
  1.5 s.
- TurboHUD's lookup unchanged: `TS.Services` found in 1.7 s (the class records are in
  Windows' private heap memory, used where Linux has `[heap]`), its 17 fields and
  `sm_instance` read. The IL2CPP layouts match the Linux build.
- No race was on (`m_activeServer is null`). A race the game runs as a client (online,
  or hosted with only AI) is found by a search, which the probe first left out.

**The same, in a race alone (2026-11-04, 1 player, lap 2 of 3):** memory 2.01 GiB,
`TS.Services` found in 4.6 s. 40 race reads at 20 a second through `LapReader`,
unchanged: median 17.2 ms, the first (with the lookups it keeps) 559 ms. Laps, race
clock, the car's position and its state (fuel, tires, speed) all read. A read costs the
same up to 4 KiB, and a race read makes about 70 small ones, so reading larger blocks
(and serving small reads from them) should make it several times quicker.

**Online, hosting with 13 AI (the game a client; 2026-11-04):** the search found the
race (`TS.ClientEventController`) in 4.1 s over 1.78 GiB; all 14 players, the race
clock, laps, positions (from the replay recorder) and the car read. The first read took
9 s (the search and the lookups it keeps). After that a race read took 113 ms
(median): too slow for 20 a second. It made 451 small reads, but on only 72 pages of
4 KiB, so reading each page once per race read would bring it to about 72 reads, some
18 ms. That page cache is needed before the Mac HUD reads online races. The searches
(about 4 s each, reading all the game's data at once) made TSU stutter.

**With TurboHUD's Windows reader (`turbohud/tsu/winmemory.py`, same online event type,
2026-11-04):** the probe now connects as the app will.
- Page cache (each 4 KiB page read once per race read): 74 to 77 reads of the game
  per race read instead of 451, 19.7 ms (median, slowest 26 ms) instead of 113 ms.
- Paced search (1 MiB pieces, reading a quarter of the time, so the Wine server is
  never held long): no stutter noticed for sure, but searching all 1.61 GiB took
  about 35 s, three times over, so the race showed only after about 110 s.
- Where the hits are, in address order: the TS.Services class record within the first
  0.04 GiB of the searched memory, TS.ClientEventController's within 0.11 GiB, the
  online race controller within 0.31 GiB. So the search now goes from the lowest
  address up and stops at the first good hit: connected in 1.0 s, the online race read
  after 14 s, and 60 reads at 19.7 ms.

A native Mac program can talk to one in the bottle over TCP on 127.0.0.1 (Wine uses the
Mac's own sockets): 78 µs per round trip, measured with a small echo server.

**So live data on the Mac can work like on Linux:** a small reader inside the bottle (in
place of the Linux probe) answers the same read-only questions over a local socket, and
the native TurboHUD asks them and draws, with no system change. The same Windows reading
code serves TurboHUD on Windows itself, there without a socket.

Settled and built (2026-11-04, `turbohud/tsu/bottle.py`, `bottle_reader.py`): TurboHUD
starts the reader with CrossOver's `wine --bottle` and asks it over its standard input and
output, so there is no socket, port or secret.

## Window count probe (`window_count_probe.py`, macOS, Windows and Linux)
Do 17 small overlay windows cost the game more frames than one large window holding the same 17
boxes, or one window the size of the screen? On the user's Mac (2026-11-09, Metal HUD) TSU ran at
120 FPS with TurboHUD closed or one section shown, and at 80 to 110 with all 17; this probe then gave
17 windows 85 FPS and one window 115, so locked the Mac draws every section in one window per screen.
On Windows and Linux each section still has a window of its own: since 2026-11-15 the probe runs there
too, to tell whether one window would help there (and make a tint across a group of sections easy).

1. Quit TurboHUD. Turn on an FPS counter: on the Mac the Metal HUD ("FPS on the
   user's Mac with the Metal HUD" below); on Windows and Linux Steam's own (Steam > Settings > In Game >
   In-game FPS counter), or MangoHud on Linux. Start TSU as you play it (Fullscreen or windowed) and
   start a race, best offline with AI so the race does not end during the run.
2. From the repository folder (`cd` into it first):
   - macOS, Linux: `.buildtools/venv/bin/python -B experiments/window_count_probe.py`
   - Windows (PowerShell): `.\.buildtools\venv\Scripts\python.exe -B experiments\window_count_probe.py`

   (`.buildtools/venv` is the environment the start script `run_turbohud.sh` / `run_turbohud.cmd`
   sets up on its first run.)
3. It runs by itself for about 3 minutes and quits: nothing (30 s), 17 small windows (45 s), one
   large window with all 17 boxes (45 s), one window per screen (45 s), nothing again (30 s). The
   windows are see-through, so the three middle phases look alike: the same boxes in the same
   places, only the name in them changes. The boxes show the phase's name; the terminal prints each phase's start. Note the FPS in each (the
   lowest and highest it shows). `--rest` and `--each` change the times; Ctrl+C quits early.

The boxes have the places and sizes of TurboHUD's sections, read (only read) from its settings file
in its usual folder on each system, and change 20 times a second. The windows let clicks through and
stay on top as TurboHUD's do: on Hyprland each is floated and pinned through requests for the probe's
own windows only (each has its own title, `TurboHUD probe 1` and on); on other Wayland desktops it
runs through XWayland, as TurboHUD does. Checked 2026-11-15 on the Mac (all five phases, quits by
itself; the last phase was cut short before, as closing the windows quit the program). Not yet run
on Linux.

Windows (2026-11-16, the user's PC, TSU in Fullscreen without Exclusive, a 5120x1440 screen, 19 boxes,
one window 5116x1440): every phase showed over TSU's Fullscreen (screenshots in each phase: the boxes over
the race, the probe's windows visible and topmost), and Steam's counter read 120 FPS in each, TSU's cap on
that PC, with one dip to 80 as the one large window appeared. With the FPS capped, the cost was measured as
well, twice, per phase (Windows' performance counters, the first 3 s after each switch left out):

| Phase | DWM's GPU | DWM's CPU (of one core) | the probe's CPU |
| --- | --- | --- | --- |
| nothing | 0.1% | 1 to 5% | - |
| 19 windows | 1.3% | 8 to 13% | 5% |
| one window | 3.9% | 7 to 8% | 7% |
| one per screen | 3.9 to 4.0% | 8 to 9% | 5% |

So on Windows one window costs the compositor about three times the GPU of a window per section (it
blends the whole large window over the game), and no less CPU: the opposite of the Mac. Small on that PC,
but the ratio holds on weaker GPUs, so Windows keeps a window per section (decided with the user on
2026-11-16), and one tint per group there is a small window of its own behind each group.

## Every car of a race, for yellow flags (`tsu_race_recorder.py`, macOS and Windows)

Asked for by the user (2026-11-11): yellow flags as in F1, DTM or GT racing need the state of the
other cars (off the track, slow or stopped, spun, wrecked). TSU has no flags of its own (its only
"Yellow" names are colours). The recorder reads, through the reader in the bottle and only reading:
10 times a second every car as TurboHUD sees it (position, velocity, heading, pits, checkpoints) and
the checkpoint lines; twice a second every field of each car's `TS.EventPlayer`, `TS.Vehicle`,
`TS.VehicleState` and `TS.CarStateUpdater`, and of the objects two steps on whose field names sound
useful (wreck, stuck, respawn, wrong way, surface, wheel, shortcut, damage), only what changed. It
writes `~/Library/Application Support/TurboHUD/recordings/race-<date>-<time>.jsonl.gz` (player names:
never in the repository). Close TurboHUD first; Ctrl+C ends it.

    .buildtools/venv/bin/python -B experiments/tsu_race_recorder.py [--minutes 15]

On Windows (2026-11-11) it reads TSU straight, as TurboHUD's Python reader does, and writes to
`%APPDATA%\TurboHUD\recordings`:

    .buildtools\venv\Scripts\python.exe -B experiments\tsu_race_recorder.py [--minutes 15]

It also records each event's mode, for the arena modes (Sumo, King of the Hill, Capture the flag,
Battle, Soccer, Tag): a `kind: event` line with the mode, the level type and the classes of the event's
state, controller, logic and settings, then twice a second the fields of those objects (and of the
ones they point to with a mode's name: score, team, flag, hill, zone, ball, goal, round) that changed,
as `player: -1`. While the race cannot be read (an arena mode may have no laps), the event is still
recorded.
The file is brought up to date every 5 s (`SAVE_EVERY`), so a recorder stopped from outside keeps all
but its last seconds (on 2026-11-11 a killed one left an empty file); `read_records` reads such a file.

### First look at an arena event (2026-11-11, Windows, online, 1.4 min)
- A Battle event: `TS.BattleEventMode`, level type 6, logic `TS.BattleLogic` (as seen on the Mac for a
  capture event). The race reads worked in it (617).
- `TS.EventSettings` holds every mode's settings side by side: `battle`, `sumo`, `tag`, `collector`,
  `hill`, `teams`. The logic keeps `m_battleStats` (`m_captureTime`, `m_capturePlayerIndex`,
  `m_captureTeamId`, `m_lastRoundWonTime`, `m_startedRoundsCount`, `m_ranking` with `m_aliveCount`),
  `m_collectorStats` (ranking, team ranking), `m_baseTeams` and `m_tagObjectProperties`.
- Still to record: Sumo, King of the Hill, Tag and a special event (Soccer: "A Soccer event", below).

### First look (2026-11-11, a race on the user's Mac with one other car, 6 s)
- Each car's wheels: `TS.CarStateUpdater.wheels` is a `TS.WheelUpdater` with
  `m_surfaceMaterialFront1/2` and `m_surfaceMaterialBack1/2`, the four wheels' surfaces, each a
  `TS.TSMaterialProperties` (`grip`, `braking`, `acceleration`, `steering`, `viscosity`,
  `extraTireWear`, `dust`, `leaveSkidmark`, `leaveTrail`, `pit`, `damage`, `m_layer`). One car was on
  grip 1.0 with skid marks (tarmac), the other on all four wheels with grip 0.5, braking 0.5, extra
  tire wear 1.0, dust and a trail (grass or dirt). Filled in for both cars, not only the local one.
  Also `allWheelsG`, `frontWheelsG`, `backWheelsG` (about 0.5 to 1.3, meaning not known yet).
- `TS.VehicleState`: `hitPoints`, `disabled`, `reversing`, `inPitArea`, `spawnTick`, `spawnCount`
  (a respawn?).
- The checkpoint line at the start was 100 game units across: whether the lines reach the track's
  edges or beyond is still to see.
- Still to record: a race against AI with the local car off the track, stopped and spun; then online
  as a client, where the other cars' fields may never be filled in (only the server runs them).

### Online as a client (2026-11-11, the user's Mac, 3 min, one other driver)
A session hosted by someone else, the other car a human on their own computer (the user's word); both
cars' positions came the client way (TSU's recorder, on its 1/1024 grid). For that other car the
client had, live: the four wheel surfaces (1,331 wheel readings on tarmac, layer 13, grip 1.0; 38 on
layer 18, grip 0.5 with dust and extra tire wear; 38 on layer 17, grip 0.93, likely kerbs; a few on
layers 0 with grip 0, likely a wheel in the air, and 22 and 24 with grip 1.0), `m_forwardSpeed` (19.7
to 61.3), `m_sliding` (0 to 0.96), and `allWheelsG`, `frontWheelsG`, `backWheelsG` (0.04 to 1.7; 0
for the local car when in the air, it seems). The local car (one respawn, some reversing) had
`VehicleState.spawnCount` 0 to 1, `spawnTick` set and `reversing` going on and off; the other car did
neither, so whether those come through online for others is not known yet. `hitPoints` stayed 500 for
both (no damage in the event?). So a yellow flag can go by each car's wheel surfaces (all four off
the tarmac), speed (slow, stopped, backwards) and sliding (spun), online too.

## Measurements in races (macOS, the tester's stutter)
Numbers taken in real races, kept for the next time the HUD lags or TSU stutters. The changes they
led to are in `docs/CHANGELOG.md`; what is still open is backlog item 0 and 2 (`docs/BACKLOG.md`).

### The tester's Mac
The tester's Mac: MacBook Pro 14" (M3 Pro), built-in screen 3024x1964 at 120 Hz, no second screen,
Fullscreen, D3DMetal, FPS read with the in-game / CrossOver HUD.

#### FPS (2026-11-08, build 2026.11.08.2)
| # | TurboHUD | Old build (11-07) | 2026.11.08.2 |
| --- | --- | --- | --- |
| 1 | closed | 110 | 115 |
| 2 | every section unticked, 20 reads | 78 | 107 |
| 3 | every section unticked, 5 reads | - | ~100 (90-115) |
| 4 | lap and delta, 5 reads | - | ~90 (85-107) |
| 5 | lap and delta, 20 reads | 62 | ~95 (82-110) |
| 6 | all sections, 20 reads | 58 | ~63, steady near 60 |

- Unticked windows leaving the screen gave back most of the loss with nothing shown (78 to 107).
- The reads are not the cost: 5 a second was no better than 20. TurboHUD with nothing shown costs about 8
  FPS (the reader next to the game in the Wine server, or run-to-run noise).
- Windows above the game are: the more sections, the more frames miss the screen's 8.3 ms refresh, until
  nearly all do and the game holds near 60 (120 / 2) with all sections. Likely macOS compositing the game
  with the windows in step with the refresh, instead of showing it directly. Not known yet: whether the
  number of windows or their area matters more.
- In #5 a big stutter, then about 25 FPS less for 10 s; one read that run took 177 ms. Cause not known.
- The tester's log (19:54 to 20:01, measurements 5 and 6): 20 to 21 trips a read all along (the user's race
  with AI: about 88), so few or no other cars. With lap and delta a read took 17 to 19 ms (0.80 to 0.95 ms a
  trip); with all sections, the game near 60, 8 ms (0.40 ms a trip). The game leaves the Wine server more
  room when it waits for the refresh: the busy game slows the reads, not the reads the game. Once or twice
  in 30 s a read took 150 to 210 ms; whether those are the stutters felt (a game hitch also holds a read up)
  is not known, and #6 had such reads but no stutter. The reader's log was empty, as on the user's Mac.
- Still to get from the tester (nice to have): measurement 7 (closed again at the end), and whether
  `pgrep -fl bottle_reader` printed nothing.

#### CPU per section on the user's Mac (2026-11-09)
Recorded with `top` every 2 s during a race against AI, matched with the log's tick changes; one
section shown at a time (the screen at "more space": 2056 x 1329 for Qt). Averages, 100 = one core:

| Shown | WindowServer | TurboHUD |
| --- | --- | --- |
| TurboHUD closed (perhaps not racing yet) | 41 | - |
| nothing | 42 | 7 |
| local time (changes once a minute) | 48 | 9 |
| running lap (20 times a second) | 48 | 10 |
| track map | 49 | 23 |
| any other single section | 48 to 49 | 9 to 17 |

Each window adds about the same to WindowServer, whatever it shows and however often it changes: a
window's being there costs, not its redraws. So drawing some sections less often would not help; all
sections in one window might. CPU is not FPS: the Metal HUD below is to confirm it in frames. TSU's
own CPU was 243 before TurboHUD started and about 360 after, but the user was probably not racing yet.

#### FPS on the user's Mac with the Metal HUD (2026-11-09)
Apple's Metal Performance HUD (`MTL_HUD_ENABLED=1`, which D3DMetal honours) shows FPS inside the game's
own picture, adding no window above it; nothing in the bottle or the system changes. How to start it:
quit TurboHUD, TSU and Steam in the bottle (`pgrep -fl 'steam.exe|TSU.exe|bottle_reader'` must print
nothing, or the running Steam takes the start without the variable), then, leaving that Terminal open:
`MTL_HUD_ENABLED=1 ~/Applications/CrossOver.app/Contents/SharedSupport/CrossOver/bin/wine --bottle Steam "C:\\Program Files (x86)\\Steam\\steam.exe"`,
and start TSU from that Steam. If no HUD shows, the user may add `"MTL_HUD_ENABLED" = "1"` under
`[EnvironmentVariables]` in the bottle's `cxbottle.conf` themselves, and remove it after.

In a race against AI on the 120 Hz built-in screen:

| TurboHUD | FPS |
| --- | --- |
| closed | 120 (the screen's most) |
| running, only the local time shown | 120 |
| running, every section shown | 80 to 110, unsteady |

One window costs nothing that shows here; all 17 cost 10 to 40 FPS. With the CPU recording above, the
number of windows is what costs, not what they show. TSU has room to spare on this Mac, so the cost shows
only with many windows; on the tester's it shows sooner. Not measured: every section hidden, and closed
again at the end (TSU froze then, see below).

The probe (`experiments/window_count_probe.py`, 2026-11-09, the user's layout, one large window
nearly the whole screen): nothing 120 FPS, 17 windows 85, one window 115, nothing again 120. So the
number of windows costs, not their area.

Built the same day (backlog item 2): locked, on the Mac, every section is drawn in one window per screen
(`HudCanvas` in `turbohud/overlay/window.py`); move mode keeps a window per section. Not yet seen over
TSU. To check: the Metal HUD with every section shown (expected near 115 to 120, from 80 to 110); move
mode as before (drag, resize, groups, Undo); while locked, a preset shortcut and "bigger"/"smaller" in
the settings moving the sections with nothing left behind; the tint and the theme; the map and the
radar. If anything is wrong, `TURBOHUD_ONE_WINDOW=0 sh run_turbohud.sh` goes back to a window each.

#### One-window HUD and reads on the user's Mac (2026-11-10)
A race against AI with the Metal HUD, read by eye by the user; `main` with the one-window HUD:

| TurboHUD | FPS |
| --- | --- |
| closed | 85 to 120 |
| every section unticked | 100 and more, all the time |
| one section shown, each in turn | about 80, from below 70 to 120 |
| every section shown | about 85 (70 to 100) |

- Closed was 120 all the time on 2026-11-09 and 85 to 120 now, so this race was heavier for TSU and the
  numbers do not compare with that day's. Within this race: showing anything costs about 15 to 20 FPS, one
  section as much as all, and nothing shown costs little or nothing. On 2026-11-09 one section cost
  nothing. Not known: whether the canvas was on (the log's `canvas:` line was not copied), and whether a
  canvas the size of the screen costs when one small part of it changes 20 times a second (the probe's one
  large window lost 5 FPS). The comparison in `RESUME.md`, "To try", is to tell.
- A second race the same evening, the canvas on by the log: only the local time shown gave about 85 FPS
  (70 to 120), as much as every section. The local time changes once a minute, so the canvas costs by
  being there, not by what is drawn in it; with a window each, on 2026-11-09, the local time alone cost
  nothing (in a race with more room to spare). Closed was not noted in this race.
- It looked as before, and move mode, the preset shortcuts and "bigger"/"smaller" worked.
- The track map's kept road: TurboHUD's CPU with only the map shown was 8.2 to 8.8% of a core (about 23%
  before).
- The log (20:13 to 20:17): 1 trip a read, as meant, but a median read of 26.5 to 29.3 ms, 25 to 28 ms of
  it on the game's memory in 84 to 88 reads of it, so about 0.3 ms each: the number of reads of the game is
  the whole cost, and the reader spends about half of its time in them (a read every 54 ms). One to three
  reads in 30 s took over 50 ms (95 to 141 ms). So merging pages further apart ("Offered next") is the
  next step for the reads. HUD frames: content 2% and drawing 16 to 19% of the time.
- TSU quit normally, with TurboHUD quit first and Steam started from Terminal with the Metal HUD.
- No online race could be driven, so the search from the last race is not seen yet.

#### Other points
- Custom races are read since 2026-11-13 (`TS.HostEventController`, found by the search); a Single
  Player event is still to see.
- TSU freezing when it is quit. Seen twice, each time with TurboHUD quit first:

  | When | TurboHUD | Steam started | TSU |
  | --- | --- | --- | --- |
  | tester, 2026-11-06 | quit first | normally | froze on a black screen (Steam's Stop) |
  | user, 2026-11-08, twice | quit first, and TSU first | normally | quit normally |
  | tester, 2026-11-08 | quit first | normally | quit cleanly, no reader left |
  | user, 2026-11-09, 01:10 | quit first (reader ended at once) | from Terminal, Metal HUD | froze, between the race and quitting |
  | user, 2026-11-10 | quit first | from Terminal, Metal HUD | quit normally |
  | user, 2026-11-10, 22:11, Rust reader | quit first | normally | quit normally |

  When frozen: TSU at about 1% CPU (about 300% while running), steam.exe at about 100%, no reader left.
  The reader opens TSU only to read memory and ask for its layout (`PROCESS_VM_READ`,
  `PROCESS_QUERY_LIMITED_INFORMATION`), pausing, attaching to or changing nothing; it ends within a
  second. So no way in the code for it to freeze TSU is known. To tell: the user notes, at each quit of
  TSU, whether it froze and whether TurboHUD ran; and one session with TurboHUD never started.
- The tester's Mac had two CrossOver copies; TurboHUD takes the one in `~/Applications` first, whichever
  TSU runs from (not fixed, did not stop the reader there).

### The tester's stutter, his logs (2026-11-12 to 2026-11-16)
Reported 2026-11-12, after the day's features (class colours, tire column, the player list around the player).
His log (four online races): reads of 4 ms, frames 53 ms apart, content 2 to 4% and drawing 20 to 24% of the
time (16 to 19% on 2026-11-10), about the same with the lap times hidden; no CrossOver graphics warning.
Done (`fix/lap-list-frame-cost`): the lap times and the player list measure less, the Mac's one window draws
again only the sections that changed, and running times and gaps come from kept glyph images (0.06 ms a new text,
from about 0.9 ms at 2x; a few edge pixels differ a little). In build 2026.11.12.6 for the tester. Left:
his log's drawing share (was 20 to 24%), and ask whether the stutter is while
driving or between races (the search from the last race reads for 8 to 11 s).
His log with 2026.11.12.6 (evening of 2026-11-12, stutter mostly while racing): drawing 11 to 19%, frames steady
at 10 a second; but each race read grew from 23 to about 82 reads of TSU's memory (3 to 13 ms), ten a second
through Wine, and one read about every 30 s took 100 to 230 ms. Done (`fix/lighter-race-reads`): other cars'
slow state once a second, with a page plan per kind of read; in build 2026.11.12.7 for him (and 2026.11.13). Left: measure the reads before and after in a race;
what the slow read every 30 s is; TSU's log not found in his bottle ("not known"), so between races it searches
every 10 s for 10 s (Spanish Windows in the bottle?); the search every 10 s after a race could rely on quick looks.
Stutter again with 2026.11.13.3 (2026-11-13): reads cheap, but about once a minute a read and a frame stop
together for 0.15 to 0.35 s (already in the .6 log); drawing 19 to 21% locked. Build 2026.11.13.4 logs each such
freeze with its time and the garbage collection in it, slow collections, and the costliest sections to draw. Next:
his log and stutter times from it; if the freezes are collections, `gc.freeze()` after start (and fewer kept objects);
if the reader's side, CrossOver; whether the stutter stays with TurboHUD closed.
His log with 2026.11.13.4: not garbage collection; one read stalls 140 to 190 ms on an exact 30 s beat from the
reader's start (mostly in reading TSU's memory through Wine), none for 10 minutes in the second race. Next: his
stutter times against :07 and :37; the same track with TurboHUD closed; if only with TurboHUD, fewer reads a second;
why the fuel section costs the most to draw (1.5 to 1.9 ms a frame).
With 2026.11.13.5 (2026-11-13): an evening of huge stutters (two online races, 15 minutes) whose log has no slow
read (slowest 26 ms), no slow frame and collections of 0 to 10 ms, so TSU stuttered while TurboHUD ran smoothly;
5 reads a second stuttered the same as 20. Later the same night, one online race with the user (22 minutes, the
user's log as clean, reads 4 ms): at most one stutter, the same build and settings. His race reads cost about twice
the user's (33 to 54 reads of the game, 7 to 8 ms, against 25 to 28 and 4 ms), and on the bad evening his race data
spread at times over 3,090 MiB (the user's: 375 to 435). His Mac: M3 Pro, 18 GB of memory, about 3 GB left with TSU,
CrossOver and TurboHUD running, and only 2 to 3 GB of disk free: macOS then has no room for swap when memory runs
out, which fits stutters on some evenings and not others. Asked of him: free at least 20 to 30 GB, restart, race
again. On hold until he reports. If the huge stutters come back with that free: TurboHUD closed (does it stay?),
Activity Monitor's Memory Pressure, Swap Used and the largest processes (TurboHUD's own memory, not yet measured
in a race), and the clock times with the log; if only with TurboHUD, its windows over the game (the old FPS cost),
not the reads.
His log with 2026.11.14 (received 2026-11-15, one online race of about 11 minutes, after he freed his disk to
about 244 GB): TurboHUD ran clean. Drawing 9 to 16% of the time (10% once the track map was learnt; was 19 to 24%),
frames steady 53 to 54 ms apart, collections of at most 6 ms, and no stall on the 30 s beat (slowest read 18 to
64 ms, 3 over 50 ms). Left to look at:
- TSU's race data spread from 350 to 417 MiB to 3,086 to 3,110 MiB at one moment (20:51:55 in his log) and stayed
  there, as on his evening of huge stutters (the user's: 375 to 435). TSU's own memory likely grows during his
  sessions. The slowest frames went from 60 to 75 ms to 90 to 95 ms just after. Ask whether his stutter began then.
- One frame 103 ms late (20:57:26 in his log) with 6.3 ms of TurboHUD's own work and no collection: the system did
  not run TurboHUD for about 0.1 s, a hitch of the whole Mac (memory pressure or swap), not TurboHUD's.
- His race reads cost about twice those with 2026.11.13.5: 57 to 69 reads of the game and about 15 ms a read (were
  33 to 54 and 7 to 8 ms), from just after the track map was learnt (107 to 128 pages). At 20 a second the reader
  reads TSU's memory about 30% of the time: the first thing to cut if the stutter comes only with TurboHUD (fewer
  reads a second, fewer pages).
- Searches are long: 13 to 16 s each while on a server with no race (were 8 to 10 s), 10 to 60 s apart, and 38.5 s
  for the search from the last race after it ended. The suspect if his stutter is in the lobby or between races.
Asked of him: whether this session stuttered, at what clock times, while driving or between races; Activity
Monitor's Memory Pressure, Swap Used and TSU's (wine) and TurboHUD's memory in a race; if it stutters, the same
race with TurboHUD closed. With the disk free, swap no longer runs short; the next suspect is memory (18 GB, about
3 GB left) and TSU's growth.
His log with 2026.11.16 (received 2026-11-16, about 11 minutes from 00:54 by his clock: two online races, with
move mode, presets and the new options tried): no error or warning. TurboHUD ran smoothly: frames 53 to 54 ms
apart (about 19 a second), collections of at most 2 ms, drawing 8 to 21% of the time locked (the standings 2 to
3 ms a frame, then Nearby cars and the track map). The new parts worked: layout 8, the race recognised for the
presets by mode ("no preset chosen for it"), presets saved, loaded and named, the short Nearby cars switch, the
standings columns. Left to look at:
- The stall on the 30 s beat is back: one read of 150 to 225 ms (1 trip, nearly all of it in TSU's memory through
  Wine) at :04 and :34 past the minute, eight times (00:55:34 to 01:01:34); none in his log with 2026.11.14. Other
  reads 5 to 11 ms (median), 36 to 57 reads of the game, 71 to 100 pages.
- He reads the race 20 times a second: his own saved setting (the default is 10 since 2026-11-15). Ten halves the
  reader's work and is the first thing to try if TSU stutters.
- TSU's race data within 342 to 345 MiB, 428 MiB near the end (01:05:42): far from the 3,090 MiB of his bad
  evenings.
- Move mode had slow frames of 106 to 215 ms (a window per section there), as expected.
Asked of him: whether this session stuttered, at what clock times (on :04 and :34 would point at the 30 s read),
and the same races with Race reads a second at 10.

### How the slow reads were found (2026-11-04)
Worth keeping for the next time the HUD lags. What fooled the first attempts: offscreen drawing
is far cheaper than real Mac windows, so benchmarks without real windows looked fine.
- Compare with a second connection: `Bottle().connect()` from a script reads the same race
  without the overlay. 28 ms there against 1030 ms in the app showed the app was the cause.
- Profile the real app in a real race: quit TurboHUD, run
  `.buildtools/venv/bin/python -B -m cProfile -o app.prof launch_turbohud.py`, race, then
  `run_turbohud.sh --quit` and read `app.prof`. It showed 122 of 207 s in `QPainter.fillPath`.
- The log's `race reads` line gives trips a read, ms a trip and how much of that is on the
  game's memory; `HUD frames` gives the overlay's side.

## TurboHUD's own memory on Linux (2026-11-20, the user in a session of 5 races)

The log's `memory:` line rose from 189 MB at the start to 542 MB after 18 minutes and never went down:
205 to 469 MB in about 4 minutes of hotlapping on a first track, to 513 MB in a race with about 20 cars, flat
at 513-514 MB on the next two tracks, then to 542 MB on the last. Garbage collections were few and quick (no
generation 2). Fast at first, then slower and flat: more like caches filling than an endless leak.
- The drawn text images (`hud/painter.py`, capped at 64 MB of pixels) and glyph images (16 MB): drawing
  180,000 different lap times and gaps in three sizes offscreen raised the resident size by 97-99 MB, flat
  after the first 30,000. So about 100 MB of the growth is these caches, as meant. About 250 MB is not
  explained yet.
- To find the rest, the 30 s summary has a second line, `memory parts:` (Python's blocks in use, glibc's heap
  in use and freed but held, the drawn-text caches). With `TURBOHUD_TRACE_MEMORY=1` set before starting, it
  also lists the places in the code where Python's memory grew most since the last summary (`memory grew:`,
  tracemalloc; slower). Which of the three grows says where to look: Python's blocks (objects kept), the heap
  in use (Qt's or Python's data), or freed but held (memory freed in pieces glibc keeps, more with threads).
- A race with that line (Coco Jambo, about 20 cars, 3 minutes): 234, 381, 420, 448, 453, 463 MB; glibc's heap in
  use grew with it (133 to 363 MB), freed but held stayed 3-8 MB (no fragmentation). The biggest step (+147 MB in
  30 s) came as the text outline cache filled from 182 to 512. Measured: a text's stroked outline with round
  joins is 4,600-7,400 curve pieces, about 220 KB, and 512 of them held about 114 MB, to fill text images that
  are kept anyway. Outlines are no longer kept (`outline_path`): 512 names now take about 8 MB. Once every cache
  was full the total levelled off (453, 463 MB). Python's blocks still rise slowly (6,000-8,000 every 30 s,
  under 1 MB a minute): to trace.

## TurboHUD's own memory on Windows (2026-11-28, the user: a race, then spectating AI)

On TSU's game update of 2026-11-28 (Steam build 26981767), Coco Jambo against AI. The log's `memory:` line was
then the whole working set (with the pages shared with Windows and Qt's libraries; since `fix/windows-memory-figure`
the private working set, Task Manager's Memory: 260 MB where the whole was 310 MB).
- Driving, 6 minutes: 163 MB at the start, 321 MB as the text images reached their 64 MB cap (4 minutes in), 344 MB
  at the end; Python's blocks 219,000 to 334,000, nearly flat after the cap.
- Spectating, 18 minutes in a fresh session: 214, 294, 305 MB (cap reached), then 309, 309, 310, 310, 310 MB for
  the last 10 minutes; Python's blocks flat near 320,000-330,000. It levels off: the rise while driving was the end
  of the caches filling, not a leak. Windows has no `C heap` part (glibc only).

## TurboHUD's own memory on the Mac (2026-12-24, the user: a race recording with the auto director)

M4 Pro, the built-in Retina screen (2056 x 1329 for Qt) and a 2560 x 1440 one, 17 cars, the names above the cars on. The log's
`memory:` line is the footprint, which macOS's `footprint` and `vmmap` split up (read only).
- **The windows' pictures**: 42 MB each on the built-in screen, 14 MB on the other, three of each for the HUD's window (168 MB). The
  names' window kept three more (293 MB in all) until `fix/mac-names-window-memory`.
- **A session of 25 minutes, 18 of them played**: 430 MB a minute into it, 555 MB with the text images at their 64 MB, 636 MB at 14 minutes of the
  log, 655 MB at its end. With TSU in the background, the HUD hidden, nearly flat (555 to 562 MB in 5 minutes).
- **With `TURBOHUD_TRACE_MEMORY=1`**, 19 minutes: 655 MB again, 7 MB a minute at first and about 2 at the end. Python's own data was 16.6 MB of it and
  grew 2.5 MB in the last 8 minutes, with no place in the code that piles up. So the growth is outside Python: of the C heap's
  420 MB, about 340 were in use and 80 freed but held in gaps (`vmmap -summary`). Not known: what the last 2 MB a minute are, and whether they end.
- About 620 MB for a moment at each start, then less: not looked into.
- **The trace makes the HUD choppy**: content and drawing took 82% of the time (about 30% without), the names were placed 18 times a second instead
  of 120, and each 30 s summary stopped them for 0.7 to 1.3 s. Never judge smoothness with it on; `vmmap` and `heap` also stop
  TurboHUD while they look (4.6 s once).

## Touches of the ball in Soccer (2026-12-24, the Mac, 50 s of a recording with 5 cars)

For the rumble (`core.rumble.BallTouches`), 19 reads a second; TSU's own note of the last touch (`SoccerBall`) is the host's only.
- At a hit the ball's velocity over the ground jumps by 7 to 81 game units a second (27 in the middle), nearly straight away from the car
  (cosine mostly over 0.9), whose middle is then 2 to 4.4 units from the ball's. Rolling, it changes by about 0.6 between two states.
- About 0.1 s after a hit it often jumps again, back towards the car, and slows down: no second hit. Off a wall it slows down too.
- Two hits went aside of the car's way to the ball, but the ball came out 14 and 25 faster.

## TSU's sun, for a compass with north from it (2026-11-20, Windows, the user in a session of 4 races)

Asked for by the user: could the compass take north from the game's sun? TSU's metadata (read only) has
`TS.LocationProperties.sunDirection` (one number, 0 by default) and `time` (10.0 by default), reached as
`EventState.m_level.m_nature.m_locationProperties`; TurboHUD logs them once an event (`sun: track ...`,
`chore/log-sun`). `LevelProperties.location` is no plain number or string (not read; not needed). The user drove
and reported the compass's heading (degrees clockwise from up on the track map) and where the sun or the car's
shadow was, read against the log:

| Track | `time` | `sunDirection` | Sun seen at (heading, what was seen) |
|---|---|---|---|
| Abu Dhabi GP v1.03 | 16.95 | 107.7 | ~110-130° (141°: ahead, slightly left; low, seen from the cockpit) |
| WT Raceway Laguna Seca v1.0 | 15 | 300 | ~300° (181°: right; 308°: dead ahead; high) |
| Sebring International Raceway | 10 | 75 | ~235-270° (0°: shadow to the south-east; 260° and 270°: shadow straight behind; 165°: shadow left, a little back; high, shadow nearly under the car) |
| Coco Jambo Club Layout v1.2 | 15.8 | 0 | ~0° (98°: sun left, slightly back, shadow right and long), predicted before looking |

What it means: TSU's sun crosses the sky in a straight line, rising opposite `sunDirection`, passing nearly
overhead around midday and setting at `sunDirection`. In the afternoon (15, 15.8, 16.95) it stands on the
`sunDirection` side, lower the later; in the morning (Sebring at 10) on the opposite side, already high. So
`sunDirection` is west, in the compass's own degrees (clockwise from up on the map, +z), on every track, and
**north is `sunDirection` + 90°**. Its height follows `time` (not modelled; a compass needs only the side).
Sebring alone looked wrong until the model took the morning into account; Coco Jumbo was predicted before the
user looked and matched. A track left at the default 0 has its sun all the same (Coco Jumbo).

Checked with the compass taking north from the sun (`feature/compass-north-from-sun`; 2026-11-20, Linux, the
user in a session of 5 races of 2 laps). Headings are now the compass's own, from north; the sun's bearing is
worked out from what was seen, to about ±20°:

| Track | `time` | `sunDirection` | Heading, what was seen | Sun at | Expected |
|---|---|---|---|---|---|
| MR Road Atlanta (PLM '26) R v3 | 10 | 0 | 109° E: shadow straight behind (337° NW also read) | ~109° | east (morning) |
| Coco Jambo Club Layout v1.2 | 15.8 | 0 | 157° SE: shadow to the left | ~247° | west (afternoon) |
| Giza International Circuit V1.01 | 16.6 | 352 | 263°: sun ahead, slightly right | ~270-280° | west |
| Abu Dhabi GP v1.03 | 16.95 | 107.7 | 303°: sun ahead, slightly left | ~280-290° | west |
| Sebring International Raceway | 10 | 75 | 285°: sun behind | ~105° | east (morning) |

All five match: the afternoon sun in the west, the morning sun in the east, on tracks with the default sun and
with one turned by the track's maker (Giza, Abu Dhabi). Around midday the sun stands a little to the south
(~247° and ~109° at 15.8 and 10), as on a real track in the northern hemisphere.

## TSU's HUD colours, for TurboHUD's Legacy colours (2026-11-21, Windows)
Asked for by the user: the car sections' bars in the colours of TSU's own HUD. Not in TSU's files:
- The player's data folder (`%USERPROFILE%\AppData\LocalLow\Turbo Sliders\Unlimited\<SteamID>`) holds race
  settings, liveries, logs and stats, no HUD colours. Its only "legacy" keys are rules
  (`legacySlowdownSystem`, `oldLegacyCollisions`).
- The game is an IL2CPP build (`GameAssembly.dll`, `il2cpp_data/Metadata/global-metadata.dat`). Its names hold
  no HUD colour field and no "legacy colours" option; the only "health colour" names are the terrain's grass
  (`m_healthyColour`, `DefaultHealthColor`). The colours are in compiled code or unnamed Unity assets.
- So they were read from a screenshot of TSU's HUD (Health, Tires and Fuel at 100%): each value has a header in
  its own colour, the median of its pixels: Health `#783c37` (red), Tires `#3a7878` (teal, the left and right
  ends `#367677` and `#427b7a`), Fuel `#807927` (olive yellow). The headers are see-through over the track, so
  these are the colours as seen over a brown and green track, darker than the headers' own. The `%` signs are
  a beige `#aca25b` in all three. TurboHUD's `hud.LEGACY_BARS` uses the three header colours.

## Session points, for live cup standings (`tsu_session_points_probe.py`, 2026-12-11, Windows and Linux)

A player asked for the standings of a session of several events (the Sunday cup), live. TSU's metadata (read
offline from `global-metadata.dat`, its type and field names) names the places:
- `TS.SessionController.m_sessionStats` is a `TS.SessionStats`: `m_totalEventCount`, `m_finishedEventsCount`,
  `m_rememberedEventsCount`, `m_maxPlayerCount`, `m_playerStats`, `m_teamStats`.
- Each `TS.PlayerSessionStats`: `m_player`, `m_statsPlayer`, `m_eventStats`, `m_totalPoints`, `m_rank`,
  `m_previousRank`, `m_lastPointsForgot` (points dropped, a "worst results forgotten" rule?).
- Each event's `TS.PlayerEventStats`: `m_rank`, `m_lapRank`, `m_individualPoints`, `m_team`, `m_teamPoints`.
- The points table `TS.EventPoints` (`RaceSettings.points`): `eventScoring`, `position1` to `position20`,
  `pointsForFastestLap`; `TS.HostSessionController` has `m_eventIndex`, `m_pointsForAbortedEvent` and
  `m_loadedSessionStats`, and TSU's session screen a button to load session stats (`standings.json`).

The probe prints their numbers and class names, never a name. Run it in a session of 3 or more events, once during an event and once
between them, and with `--watch` (a line every 2 s) across a finish:

    .buildtools\venv\Scripts\python.exe -B experiments\tsu_session_points_probe.py > points.txt
    .buildtools\venv\Scripts\python.exe -B experiments\tsu_session_points_probe.py --watch > watch.txt

### Found while hosting (2026-12-11, Windows, an AI session of 6 events and 20 drivers)
- **The way in**: `TS.Services.sm_instance.m_activeServer.m_listener` is the `TS.HostSessionController`; its
  `m_sessionStats` is the session's `TS.SessionStats`, and `m_currentEventSettings.race.points` the points table.
  A search by class finds mostly false hits (memory that holds the class's address and is no object: absurd
  numbers), so the probe takes this path first.
- **The points table is the host's own**: read as 50, 40, 32, 26, 22, 20, 18, 16, 14, 12, 10, 8, 6, 4, then 2 for
  places 15 to 20, and `pointsForFastestLap` 2. Hosts set their own (top 3 only, top 10, other numbers): never
  assume a table, read it.
- **Totals change only at the event's end**, all twenty at once with `m_finishedEventsCount` (0 to 1 to 2), not as
  each car finishes. Live "if it ended now" points must therefore be counted from the running order and the table.
- **The fastest lap is in the total**: the 4th car had 28 after event 1 (26 + 2).
- **`m_playerStats` is in standings order** (`m_rank` 1 to 20), re-sorted after each event; `m_previousRank` is the
  rank before it. Equal totals mostly share a rank (two at 68 both 2nd), but three at 16 were 13th, 14th and 15th:
  the tie rule is not known yet.
- **Row to car**: `PlayerSessionStats.m_player` is the same `TS.PlayerProfile` object as the race's
  `EventPlayer.m_playerInfo.m_profile` (all 20 matched); `m_statsPlayer` was null.

### Found as a client (2026-12-11, Windows, joined an online session of 6 events, 7 to 9 drivers)
- **The way in**: `Services.m_activeServer` is null. The session is a `TS.ClientSessionController` (the same
  `m_sessionStats` and `m_currentEventSettings` fields), found by class and taken only where its `m_client` (a
  `TS.Client`) has it as `m_listener`. No static field leads to it.
- **Filled in as on the host**: totals, ranks and per-event points, updated all at once at each event's end; a
  driver joining mid-session gets a new row; one who does not race an event keeps their total (their last
  `m_eventStats` entry is then an earlier event's).
- **The table changes from event to event**: this host alternated 3, 2, 1 (odd events) and 20, 16, 13, 10, 8, 6,
  4, 3, 2, 1 (even), each with `pointsForFastestLap` 1, and each event was scored by its own table.
- **The fastest-lap bonus only for a driver who scored**: given in both top-10 events seen (a winner's 21, a 5th
  place's 9), never in the three 3-2-1 events (inferred: the fastest lap set outside the top 3).
- **`m_lapRank` equalled `m_rank`** for every driver: not the fastest-lap rank.
- Ties: two at 68 shared 2nd (hosting), but 16, 12 and 22 had distinct ranks: TSU's tie rule is not known.
- Still open: an aborted event (`m_pointsForAbortedEvent`), `m_lastPointsForgot`, team points.
- **Points in every kind of event** (from the game's metadata, 2026-12-23; nothing seen live yet): one `TS.EventPoints`, in
  `EventSettings.race`, for all of them; its `eventScoring` is a `TS.EventScoringType` (None, Standard, Double, Triple:
  0 to 3), for the places and the fastest lap. Beside it, with TSU's defaults: `hill` (`hillWreckPoints` 2,
  `hillPointsLostWhenWrecked` 2, `hillTeamWinPoints` 10, `giveTeamHillPositionPoints` off, `hillTeamRules`), `sumo`
  (`sumoWreckPoints`), `battle` (`battleWreckPoints`, `battleWeaponHitPoints`, `battleFlagCapturePoints`,
  `teamBattleSurvivalPoints`, `battleTeamWinPoints`, `giveTeamBattlePositionPoints`), `soccer` (`soccerGoalPoints`,
  `soccerAssistPoints`), `tag` (`spreadTagSurvivalPoints`, `spreadTagPointsForTagging`; `tagRules` Spread 0, Transfer 1),
  `teams` (`teamWinPlayerPoints`); none for the collector. `TS.EventStats` has statistics for every mode but Sumo, which
  uses the battle's (below).
- **Tag** (2026-12-24, the Mac, TSU's demo 7: 20 cars, no teams; numbers only): mode `TS.TagEventMode`, logic `TS.TagLogic`,
  `EventSettings.tag`: `tagRules` 0 (Spread), `maxTagMinutes` 2.0, `initialSpreadTagCount` 2, `transferImmunityTime` 2.0,
  `spreadTagSurvivalPoints` 5. `EventStats.tagStats`: `m_startTime` 60000, `m_maxTimeWithoutStartTime` 1200000; its ranking has
  `m_untaggedCount` and the entries, those free first, then the others by `m_rankingPoints` (minus how many were free as they were tagged,
  plus one for each they tagged). `m_lastTaggedTime` is 0 for one it from the start; who tagged a driver is nowhere, but that one's
  `m_taggedOthersCount` goes up at the same read; a wreck makes one it too (`m_wreckedAsUntaggedCount`).
- **Deathmatch** (2026-12-24, the Mac, TSU's demo 12: 19 cars, no teams; numbers only): mode `TS.BattleEventMode`, logic `TS.BattleLogic`.
  `EventStats.battleStats` as in a Sumo: `m_startTime` 60000, `m_maxRegularTimeWithoutStartTime` 1800000 (`EventSettings.battle.maxBattleMinutes`
  3.0), `m_maxExtraTime` 0, `m_respawningAllowed` false, `m_singleRoundWithPermanentDeath` true, `m_multiRoundTeamBattle` false,
  `m_startedRoundsCount` 1. Its ranking's entries: those in first; `m_points` the same as `m_kills`, `m_weaponHits`, `m_deaths`, and
  `m_currentRoundDeathTime` and `m_permanentDeathTime` the same moment, which the one who did it has as `m_lastKillTime`.
  `TS.VehicleState`: `maxHitPoints` 10000, a rocket takes 5000; at 0 the car's `disabled` is 5 (once 9).
- **Sumo** (2026-12-24, the Mac, a recording of 20 cars; numbers only): logic `TS.SumoLogic`, `EventSettings.sumo` (`maxSumoMinutes` 2.0,
  `sumoWreckPoints` 3). `EventStats.battleStats` is filled in: `m_startTime` 60000, `m_maxRegularTimeWithoutStartTime` 1200000,
  `m_ranking.m_aliveCount`, and `m_entries` in TSU's order: those in by `m_kills`, then those out, the last first (`m_deaths` 1,
  `m_permanentDeathTime`, the start's time in it). The driver who did it has the same moment as `m_lastKillTime` (three of three seen as they
  happened). A car out has `VehicleState.disabled` 9 and `hitPoints` 0; at the end by time, with 12 in, theirs is 17. Not seen: teams.

## Teams and capture the flag (2026-12-22, the Mac, a capture the flag replay of 16 cars; scratch probes, numbers only)
- **Each car's team**: `EventPlayerInfo.m_team`, a byte at 0x21: 1 or 2 here, 8 cars each. The event's
  `EventSettings.teams` (`TS.TeamSettings`): `teamCount` 2, `teamPaintStrength` 47, `teamWinPlayerPoints` 10.
- **TSU's teams** (static in `TS.TeamSettings`, the names from the game's string literals): `sm_teamColorStrings`
  #007FFF, #FF3716, #F3EB11, #808080, #ECA9F1, #FFFFFF, #57DAA1, #000000, #F9A950, #113E06; `sm_teamNames` Blue, Red,
  Yellow, Gray, Mauve, White, Emerald, Black, Orange, Green; `sm_shortTeamNames` BLU, RED, YEL, GRY, MAU, WHI, EME, BLK,
  ORA, GRN; `MaxTeamCount` 10. A search by class for `TS.TeamInfo` found only false hits.
- **Capture the flag** (from the game's metadata, not yet read live): `TS.BattleRankingEntry` per driver (`m_team`,
  `m_carryingFlag`, `m_multiRoundCapturesOrInfiltrations`, `m_kills`, `m_weaponHits`, `m_deaths`, `m_points`);
  `TS.BattleTeamRanking` (`m_teams`, `m_teamFlagCarrierCount`, `m_teamWins`, `m_teamAliveCount`); `TS.BattleStats`
  (`m_teamBattle`, `m_captureTime`, `m_capturePlayerIndex`, `m_captureTeamId`, `m_startTime`, `m_extraTimeStarted`);
  `TS.BattleLogic` (`m_baseTeams`, `m_hasBaseCollectibles`, `m_battleStats`); `TS.BattleSettings`
  (`battleFlagCapturePoints`, `flagLostByEnemyTouch`, `flagLostByWeaponHit`, `maxBattleMinutes`).
- **Which battle** (from the game's metadata, 2026-12-22): `EventSettings.battle` is `TS.BattleSettings`, whose
  `m_battleMode` is a `TS.BattleMode`: Capture, Infiltration, Deathmatch, TeamDeathmatch (0 to 3 in the metadata; 0 and
  2 seen live on 2026-12-23, not always readable as a replay opens; `race._arena_kind` logs `event kind:` with the number). The other arena modes are classes of their own:
  `TS.SumoEventMode`, `TagEventMode`, `HillEventMode`, `SoccerEventMode`, `CollectorEventMode`.
- Recordings (`.tsz`) are zips; their `properties.bin` holds the level's properties only, the event's mode is in
  `rec.tsu`, whose start tells the kind of level (2026-12-23, 2348 of 2393 recordings; of the other 45, 39 are the demos' pointers and 6 no
  readable zips): the level's
  name (its length as an int at byte 14, then UTF-8), 20 bytes, the settings' version (19 or 20 seen), a byte, and where
  that byte is 3 an int, the `TS.LevelType`; where it is 1, a circuit. The numbers, from the metadata's default values:
  Circuit 0, SpecialStage 1, Sumo 2, Soccer 3, Tag 4, Collector 5, CaptureBattle 6, WeaponBattle 7, Hill 8. It fits the
  soccer matches seen live and the levels' names (13 sumo, 7 from A to B, 20 soccer, 2 tag, 9 capture, 1 weapon battle, 1 hill, no
  collector). It is the level's kind, not the event's: capture or infiltration, deathmatch or team deathmatch, and a tag
  event forced on another level (`TagSettings.forceTagEvent`) still show only by playing it.
- **TSU's demo recordings** (`Recordings/Demo`, 13): each `.tsz` there is 4 bytes, `TS` and its number (0 to 12, two bytes, high
  first), pointing to `demo0` to `demo12` in the game's `resources.assets`, zips like the others with an older header (the
  name's length at byte 10). Their titles say what they are, and each level's kind fits: 1 to 3 and 13 races on a circuit,
  4 Special Stage, 5 and 6 Sumo (6 in teams), 7 Tag, 8 Soccer, 9 Collector, 10 CaptureBattle, 11 and 12 WeaponBattle (capture;
  deathmatch); 11 to 13 with weapons. So playing them shows every mode but King of the hill, infiltration and team deathmatch.
  Played on 2026-12-23, 4 to 12 and a King of the hill: each mode's class and `m_initializedLevelType` as above. The hill's
  two teams (`teamCount` 2) were numbers 1 and 7: TSU's teams can be any of the ten. TSU's Down and Up follow its own
  ranking there, not the checkpoints passed.
- **King of the hill** (2026-12-23, a replay of 20 cars without teams, at its end; a scratch probe): `EventStats.hillStats` is
  `TS.HillStats` (`m_startTime` 60000, `m_finishedTime` 1260000: 0.1 ms); its `m_ranking` (`TS.HillRanking`) has `m_entries`
  in ranking order (`TS.HillRankingEntry`: `m_playerIndex`, `m_team`, `m_currentlyOnHill`, `m_totalOnHillTime`, `m_kills`,
  `m_deaths`), `m_rankIndexes` (by player index, the place in it), `m_onHillCount` and `m_teamRanking` (null without teams).
  `EventSettings.hill`: `maxHillMinutes` 2, `secondsPerHill` 30, `hillWreckPoints`. `TS.HillLogic`: `m_hillTops` (3 there),
  `m_hillLastChangedTime`.
- **Soccer's fields** (2026-12-23, from the metadata, not read live): `TS.SoccerStats` also has `m_maxRegularTimeWithoutStartTime`,
  `m_maxExtraTime`, `m_extraTimeStarted`, `m_extraTimeGoalScored`, `m_minGoalDifference`; `TS.SoccerRankingEntry` `m_playerIndex`,
  `m_eventTeamIndex`, `m_lastPointTime`; `TS.SoccerTeamRanking` `m_teamGoalsScoredSelf`, `m_teamGoalsScoredTotal`,
  `m_teamGoalsAgainst` (the first two should differ by the own goals). `TS.SoccerLogic`: `m_lastCrossedGoalLineSinceReset`.
- **Boosters and rockets** (2026-12-23, a Soccer replay of 7 cars with boosters; a scratch probe): `EventState.weapons` (`TS.Weapons`) has
  `m_settings` (`TS.WeaponsSettings`: `boostersOn`, `m_boostersCount`, `m_missilesCount`, `minMissileReloadTime` 4) and `m_playerWeapons`, a
  `TS.PlayerWeapons` a car in the players' order: `m_canHaveBoosters`, `m_canHaveWeapons`, `m_boosterAmountLeft`, `m_weaponAmountLeft`,
  `m_nextLaunchTick`, `m_launchIntervalInTicks` (200). 50 ticks a second of the race clock; a boost sets the next launch 4 s on. 15 is
  no limit (`UnlimitedAmount` in the metadata; a limit is 14 at the most). After a goal every car's next launch is 11.0 s after it (seen
  twice), perhaps the kickoff at 7 s and a load of 4: a lead for the kickoff's 3-2-1. `TS.MissileType`: Front 0, Rear 1, Boost 2. Not
  seen: a limited number falling.
  - What they do (2026-12-30, read only: TSU's demo 11, a Weapon Battle of 20 cars, and a Soccer recording). `TS.WeaponsSettings`, demo 11
    then Soccer: `boostersOn` False, True; `m_weaponsOn` True, False; `missileDamage` 50, 33 (percent: a hit takes 5000 of 10000);
    `boosterAcceleration` 20, 30; `boosterJump` 0, 0; `boosterTime` 10, 10. Demo 11 also: `m_missilesCount` 15 (no limit),
    `minMissileReloadTime` 2, `friendlyFire` 100, `missileHitImpulse` 25, `missileBlastRadius` 0.
  - `TS.PlayerWeapons.m_availableMissileTypes`, a `TS.MissileType[]`: [0] (front) and [2] (boost). `m_selectedMissileTypeIndex` is an index
    into it, 0 in both. Not seen: a jump booster, missiles without damage, rear ones, more than one type (so whether the array holds
    4 bytes or 1 each; the reader takes both), the selected one changing. The log's `rockets:` lines say all of it.
- **Soccer's kickoff and what the ball hits** (2026-12-24, a replay of 4 cars and 9 goals, read 25 times a second; a scratch probe):
  - After a goal the cars and the ball are put back 4.1 s later, each time. The kickoff then comes after a wait that differs: 6.06 to 7.56 s
    after the goal in the 9. It is known at the reset: every car's `m_nextLaunchTick` (200 a tick) less the load (`m_launchIntervalInTicks`)
    is the kickoff; the first car moved 0.06 to 0.56 s after it, never before. Only with boosters on. The first kickoff is
    `SoccerStats.m_startTime` (8.28 s there), readable during the match; not seen before the start.
  - `VehicleState.startPenaltyOn` came on for a car at some kickoffs, before the kickoff: it looks like a false start's penalty.
  - `SoccerBall.m_biggestCollisionPosition` and `m_biggestCollisionAudioImpact` say where the ball touched anything (car, wall, floor, net) and how
    hard: 684 touches. On that stadium the wall beside the goal is touched at z 79.6, the net's back at 86.7 and its sides at x 12.2. No sure
    touch of a post or the crossbar in it: beside the goal the nearest were the wall at x 13.5 to 15.1; above it one 7.3 over the floor at x 6
    (clock 766400), but the wall goes on there in the same plane (touches up to 17 over it). The force is back at 0 within some reads. In a replay `TS.SoccerLogic`'s times stay 0.
  - Saves and clears (`core/soccerplay.py`) told from it: 1 save and 5 clears in 7 minutes, each looked at in the ball's path and right.
- Offline, TSU's `global-metadata.dat` (v29) says which class declares a field: its fields table (12 bytes each: name,
  type, token) and type definitions (88 bytes; the field start at the 9th int, the count at the 19th 16-bit value).

## A Soccer event (2026-12-11, Windows, spectating and then playing online; a scratch probe, numbers only)
- **Which event**: the live event is the `TS.ClientEventController` whose `TS.SoccerLogic` has its ball; an old
  event's controller lingers. `TS.SoccerLogic` has no `m_eventSettings` (so TurboHUD takes the mode from the logic's
  class, `race.logic_mode`); it has `m_soccerSettings`, `m_balls` (`TS.SoccerBall`), `m_ballTransforms`,
  `m_ballRigidbodies`, `m_goalLines` and `m_goalTeams`.
- **The rules** (`SoccerSettings`): 10 min, 5 extra, first to 5, 3 points a goal, 1 an assist, `ballCount`.
- **The score**: the session's `m_eventStats.soccerStats` (`TS.SoccerStats`: `m_maxGoals`, `m_startTime`,
  `m_lastGoalTime`, regular and extra time; `m_ranking.m_entries` per player: `m_team`, `m_goals`, `m_assists`,
  `m_points`; `m_teamRanking`: `m_totalGoalsScored` and goals for and against per team). Only totals and the last
  goal's time: no list of goals.
- **Teams**: `EventSettings.teams` (`teamCount`, `teamPoints`, `teamPaintStrength`), each car's
  `EventPlayerInfo.m_team` (1 or 2), `TS.TeamInfo` (`team`, `color`).
- **The goals**: `m_goalLines`, two `TS.Checkpoint` lines, x -10 to 10 at z +82.32 and -82.32 (y about 90.8).
- **The pitch**: the level's `EventState.m_level.m_objects.m_playableAreas`, one `TS.PlayableAreaProperties` with
  four corners, x -55 to 55 and z -95 to 95 on that stadium: the space within its walls. Its white lines are meshes
  placed as level objects (`m_objects.m_objects`, 12 `TS.LevelObject` with `m_prefabId`).
- **The ball**: `SoccerBall.m_lastPosition` stays 0 as a client; `m_biggestCollisionPosition` is where a car last
  hit it. Its position is the recorder's `m_lastQuantizedObjectStates[0]` (`TS.QuantizedDynamicObjectState`:
  `m_positionX/Y/Z` from 0x10, as cars' `(v - 2**20) / 1024`, then rotation and velocity): it followed the ball all
  the time and matched the collision point within a few units at each touch. Y is its height.
- **A goal** (23:08:08): `m_lastGoalTime` changed (to 131.8 s) and the goal count rose (2 to 3) together, the ball
  at z 85.3, past the goal line at 82.3.

## The Cockpit radar's bands replayed on a recording (2026-12-11, Windows, an online race of 7 cars)
The user saw the band come and go as cars stood at an angle. The race's recording was copied, its positions taken
with TurboMetrics (`turbometrics positions`, 8 a second), and fed through TurboHUD's own `race.Radar` with the
user's car as the local one (a scratch script). With the band for any car the radar counted (0.5 s) more than 0.84
to the side: 62 bands, 24 under a second, mostly for the car 3 to 5 lengths ahead in a corner (4 to 7 units to the
side of where the car points, at 15 to 30 degrees) and for cars right behind about 1 to the side. With the rule
built (`race.RadarBands`: start within 1.5 lengths and a car's width aside, keep within 2 lengths and 0.84, hold
0.4 s): 6 bands, each a car alongside, none blinking.

## Fuel and tires per lap, checked on recorded races (2026-12-16, 391 recordings of over 1 MB)
Each car's fuel and tire wear per lap taken with TurboMetrics (`turbometrics report`), and TurboHUD's `race.per_lap` run
at every lap of every car against what its next 4 to 10 normal laps used (scratch scripts). "Typical" is the middle error.

| | before: last 3 laps in a row | now: last 5 normal laps |
|---|---|---|
| Fuel, every lap | 1.95 %, 9 in 10 within 15.6 % | 1.31 %, 9 in 10 within 10.2 % |
| Fuel, the two laps after a stop | 4.2 %, nothing shown at half of them | 1.7 %, nothing at 1 % |
| Tires, every lap | 3.8 %, 9 in 10 within 25.9 % | 3.2 %, 9 in 10 within 22.4 % |
| Tires, the two laps after a stop | 6.1 %, nothing shown at half of them | 3.1 %, nothing at 1 % |

- A normal lap: not the race's first (12.8 % more fuel than the next ones), not one through the pits (7 in 10 laps with
  a stop looked like a whole lap, the refuelling hidden in it), not over 1.07 times the middle lap time. 5 and 7 laps did
  about as well; 5 follows a change of driving sooner.
- What is left is the driving itself: tire wear differs from lap to lap more than fuel.
- **Compounds**: the same driver in the same race wore medium and hard tires by 0.998 of the soft ones' amount a lap (203
  comparisons), so one rate serves all, each against its own limit. The laps said for a new set at 634 stops in 40 races,
  by the 3 laps before: typically 1.8 % off, 9 in 10 within 5.9 %, another compound no worse than the same one.
- **Laps to go in timed races** (28 that ended by time, 3632 laps): right at 84 % of the laps, one too few at 5 % (with the
  last 3 laps as they came: 74 % and 18 %). Counting from the race's leader instead was right less often (70 %).

## A car's body and livery (`tsu_livery_probe.py`, 2026-12-16, the Mac, an AI race of 20 cars)
For the Pit stop section with the player's own car from above. From `global-metadata.dat` and TSU's saved files, read only:
- **Body**: `TS.VehicleModel.m_vehicleModelType`, one of 18 (`VehicleModelType`: Sport1 to Hypercar). A downloaded car
  has no shape of its own: its `.veh` names one of these bodies (LiveryStudio's finding).
- **Livery**: `TS.EventPlayerInfo.m_vehicleSetup` (`TS.VehicleSetup`) `.m_paintJob` (`TS.PaintJob`): `color`,
  `metallicness`, `smoothness`, `exportId` (the Steam ID: never shown or saved) and `commands`, each a `PaintCommand`
  (`position`, `rotation`, `brush`), the same fields as a livery TSU exports to `SavedPaintJobs`.
- **Read in the race**: all 20 cars gave a body and a livery (2 to 24 commands; the own one 13). The body number was 17,
  Hypercar, for an LMP car: the number counts in the metadata's order, checked for this one only. The own 13 commands'
  places are all in TSU's own `paintjobs.pjs` (the liveries in use), in none of the 642 exported files looked at.
- **Colours and decals are scrambled per player in memory too**, as in the exports: LiveryStudio's `DecalCatalog` with the
  player's own Steam ID gave the right violet, with another account's or none it gave other colours and decals.
- **Drawn from above** with LiveryStudio's painter on its Hypercar mesh: about 20 s in plain Python at 400 x 880 (twice that
  sampled each way), so too slow as it is. The paint alone comes out nearly black where the metallic paint (82 %) looks silver
  in TSU: a drawing needs a sheen by `metallicness`.
- LiveryStudio's decal pictures take 66 MB and its meshes 14 MB: too much to ship with TurboHUD as they are.
- Not seen: online, other bodies, the other cars' decoding (whose ID scrambles them), and a side-by-side with TSU.
- **Which number is which body**, settled on 2026-12-16 from the installed Windows game, read only: the constructor of
  `VehicleModelFactory` in `GameAssembly.dll` adds each number with its prefab, 0 to 17 in order: SportCar20, RMCar19,
  CivilianVehicle05, RMCarDemo, RMCar12DemoDrift, RMCar20, RMCar12, SportCar02, RMCar38-F1, RMCar22, RMCar36, RMCar02,
  RMCar16, RMCar25, RMCar41, RMCar34, FormulaRacingCar03c, ModernHypercar (`turbohud/tsu/gamecars.py`, `BODIES`). 17 is
  what the race gave; the others not yet seen live.
- **The shapes** are in the player's own `resources.assets` (Unity 2021.3, not compressed): the prefab, found through the
  ResourceManager in `globalgamemanagers`, leads to its meshes (paint, windows, wheels, lights). All 18 drawn from above
  in plain Python and Qt at 440 pixels in 1.9 s on the Windows PC, 640 KB together, so nothing of TSU's needs shipping.

## TSU's camera in a Soccer match (2026-12-24, Windows, a recording of 6 cars, read only)
- `TS.RaceCamera`: `m_targetChooser` (`TS.CameraTargetChooser`: `m_target`, `m_ranking`, there the `TS.SoccerRanking`, `m_lastTargetRankIndex`),
  `m_secondaryTargets` (the `TS.SoccerLogic`), `m_wantedPosition`; `TS.RaceCameraProperties`: `followSecondaryTargetAmount` (a byte, 50).
- `cameraPosition`: FixedAngle 0, BehindVelocity, BehindForward, AlignTarget 3, Free, PlayableArea 5, FullPlayableArea, Trackside 7. The special
  preset (key 0) in Soccer: PlayableArea, distance 80, angle 75, field of view 55, as `soccerCamera` in TSU's `camera.json` (there also
  `followBallAmount` 50, `fitAreaToScreen`, `verticalLongSide`).
- The user's camera (Shift+5, Trackside: distance 50 at an angle of 40) stood still at the halfway line, 38 from the middle and 32 over the floor (the side line is at 55),
  and looked at the car followed, not between it and the ball. In 55 s that car was 22 units from the ball (median) and over 40 for 27% of the time;
  the nearest car 9, and over 40 for 15%. With `BallFollower` on the same minute: 13 and 15%, 9 cuts.
- The whole pitch (110 x 190) in view with that camera aimed at its middle, worked out: at angle 75 and field of view 55 a distance of 120 uses
  96% of the height on any screen, 97% of the width on 16:9 and 49% on 32:9; TSU's 80 cuts off a third. The user set
  125, 70, 55 in TSU (read there): it fits, and that camera then stands still, also as the car followed changes (5 changes seen).
- A goal: the ball's speed was 62.7 units a second at the last state before it, 23 in the net 0.12 s after it.

## Unity's camera, for names above the cars (`tsu_camera_probe.py`, 2026-12-20, Windows, offline)
Question: can TurboHUD tell where each car is in TSU's picture? TSU's script objects keep the camera's settings but not its
place; Unity has that in its native objects. TSU was not running, so the places were read from its files:
`UnityPlayer.dll` (2021.3.27) holds a table of script function names (`UnityEngine.Camera::get_worldToCameraMatrix_Injected`)
and one of their code in the same order, and the disassembled code says what each reads:

| What | Where |
| --- | --- |
| a script object's native one | `+0x10` (`m_CachedPtr`) |
| Camera: world to camera, projection | `+0x5c`, `+0x9c` (4x4 floats, column by column) |
| Camera: field of view, aspect | `+0x15c`, `+0x4c8` |
| Transform: its hierarchy, its index in it | `+0x38`, `+0x40` |
| hierarchy: local places, parents' indices | `+0x18`, `+0x20` (48 bytes a place: translation, rotation, scale) |

Run beside TSU on 2026-12-20 (`.buildtools\venv\Scripts\python.exe -B experiments\tsu_camera_probe.py`, 20 cars): the places
are right. One's own car was 50% across the picture in every camera, 75% down from outside and below the picture or
behind the camera from the driver's seat, and 0.0 to 0.7 from its race position. A read took 3.1 to 3.6 ms (median),
mostly 4 to 5 ms at most, twice 13 to 20 ms; that is the Python reader, not the Rust one the app uses. If a TSU update
moves the matrices, the probe says where they are.

How to draw 20 names moving 60 times a second, measured on the user's PC (5120x1440): a window per name 3.2% of the GPU for
the compositor and 26% of a core for the probe, one window over the screen 8.4% and 11%. Fewer names cost less only with a
window each, so each name has its own and at most 10 show.

## The names' lines replayed on a trace (`names_trace_replay.py`, 2026-12-21, the Mac)
Question: do the names going up a line (2026-12-20) make the flicker the user still sees? The script chooses the names of a
`TURBOHUD_TRACE_NAMES` trace again, with the lines and without, and prints, a minute, names come, gone, back within 2 s and
line moves (counts only; the trace itself names the drivers, so it stays local). Usage is in its docstring. A made-up pack of
12 cars over a minute: with the lines 22 came, 12 went and 8 changed lines; without, 12 and 4. Far cars: 9 and 5 against 5
and 2.

The user's AI race of 20 from camera 3 on the Mac (218 s, 7363 reads), per minute:

| | came | went | back within 2 s | of them half seen or more | line moves | edge pops | names shown |
|---|---|---|---|---|---|---|---|
| every name up a line (2026-12-20) | 88.0 | 86.3 | 17.0 | 10.4 | 41.8 | 66.5 | 5.2 |
| nearest 3 up a line (now) | 81.1 | 79.7 | 13.5 | 8.5 | 4.1 | 49.8 | 4.3 |
| none goes up | 80.3 | 78.9 | 12.4 | 7.4 | 0.0 | 49.5 | 4.3 |

Most names went at an edge of the picture (about 230 of 300; sides 264 times, top 81), where TurboHUD took a name away in a
single picture: the edge pops, seen as flicker. Since then a name fades out near an edge (`carnames.EDGE_FADE`), so these are no
longer seen; and only the nearest 3 go up a line (`carnames.STACKED_MOST`). Cars missing from a read and back: 11 in all.

## A Soccer stadium from its own parts (2026-12-23, the user's PC)
Question: can any stadium be drawn, not only a standard pitch? Read live in a Turbo Stadium v3 recording, and from the level files of nine
Soccer levels (copies, read only):
- `EventState.m_level.m_objects` (`TS.LevelObjects`): `m_objects`, a list of `TS.LevelObject` (`m_prefabId`, `m_properties` with `position`,
  `rotation`, `scale`, `dynamicMesh`); `m_playableAreas` (`m_corner1` to `m_corner4`, x and z); `m_levelMeshes.m_customMeshes.m_datas` (`m_vertices`,
  `m_triangles`, `m_triangles2`), which a `TS.CustomMesh` part names by `customMesh`, counted from 1. 202 parts take 11 ms to read, 60 meshes 36 ms.
- A solid (`TS.CuboidMesh`, `SlabMesh` ...) is a cube of side 1 round its position, times its scale, turned round z, then x, then y. A ready-made
  model's size is not in the level: its scale says nothing alone.
- Level makers paint the lines with prefab 210 (StartLine: 0.5 wide, 7 long at scale 1), 220 (StartGridLine, turned round one point: a spot) and
  604, 605 and 610; Turbo Stadium v3 has them as meshes of its own. The lengths are from lines that have to meet.
- `TS.SoccerLogic.m_goalLines` and `m_goalTeams`: the team is the one that defends the goal (its cars start on that side). Goals can lie along x.
- The ball: `m_lastQuantizedObjectStates` of the recorder or the recording, new about 12 times a second. x and z as the cars'
  ((value - 2**20) / 1024), the height with a zero of its own ((value - 2**18) / 1024), the velocity (value - 2**17) / 512 a second. It lies 1.5 over
  the floor and rose to 20 over it. Read with the cars' zero its height came out at -675, taken at first for a ball fallen out of the level.

## What arenas are made of (2026-12-31, the Mac, TSU's own files, read only)
Question: can the other arenas be drawn as the Soccer pitch is, from the level's parts?
- A level is a `.lvl` file, a zip with `properties.bin`, `objects.bin`, `roads.bin`, `nature.bin`, `meshes.bin` and two pictures of it, `thumb1.jpg` and
  `thumb2.jpg` (1129 `.lvl` files in the workshop's folder). A recording holds the same `.bin` files. The settings' version in `rec.tsu`, after the level's name and
  20 bytes, is one byte.
- By their pictures three capture the flag levels and a King of the hill one are platforms, bridges, ramps and round islands over water, some on top of
  each other: nothing walls them in, so filling the floor up to the walls (`core/pitch.py`) finds no edge, and their ready-made parts have no size there.
- So the Arena map learns the floor from where the cars drive (`core/arenamap.py`). `objects.bin` was not decoded.
- TSU keeps `Ghosts/*.gho` and `Leaderboards/*.lbd` per level in the account's folder; not looked into.
