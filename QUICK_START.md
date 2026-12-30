# TurboHUD - Quick Start

TurboHUD is an overlay for Turbo Sliders Unlimited: lap times, standings, the cars around you,
fuel, tires, a track map, a radar, flags and more, on top of the running game. It only reads
the game; it never changes it (on Windows and the Mac it presses Space, or your own key for it in TSU, once a race to hide TSU's own HUD, once the key of TSU's camera
for watching as you begin to spectate or a replay begins (Shift+5 at first), and, with the Auto director on, the keys for the next car; all options). Every part is explained in detail in `User Guide.txt`; it is free
software under the GNU GPL version 3 (`License.txt`, `Notice.txt`): TurboHUD by CyberPunkk42.

## 1. Install

**Windows**
1. Right-click the downloaded ZIP and choose **Extract All** (starting it from inside the
   ZIP does not work).
2. Open the extracted `TurboHUD` folder and double-click `TurboHUD.exe`.
3. If "Windows protected your PC" appears: **More info**, then **Run anyway** (only the
   first time; TurboHUD is not signed with a paid certificate yet). If "Smart App Control
   blocked a file" appears instead, there is no Run anyway: see "When Windows warns or
   blocks" in `User Guide.txt`.

**macOS** (a Mac with Apple silicon, M1 or newer, and TSU in CrossOver)
1. Open the downloaded disk image (`.dmg`) and drag `TurboHUD.app` onto **Applications**.
2. Open Applications and double-click TurboHUD. The first time macOS says it "could not verify" it, as it is not signed
   with a paid Apple certificate: click **Done** (not Move to Trash).
3. Open **System Settings > Privacy & Security**, scroll down to Security, click **Open Anyway** next to the line about
   TurboHUD, enter your password and confirm. From then on a double-click is enough.
4. No **Open Anyway**? Type this in Terminal, press Return and start TurboHUD again:
   `xattr -dr com.apple.quarantine /Applications/TurboHUD.app`

Nothing is set up in CrossOver. If TSU stutters, set the graphics of its bottle to D3DMetal and restart TSU.

**Linux** (2022 or newer: Ubuntu 22.04, Linux Mint 21, Debian 12, Fedora 36, SteamOS 3.5, Arch or newer; TSU's native Linux
version, not the Windows one through Proton)
1. In a terminal in the download folder, unpack it: `tar -xzf TurboHUD-*-linux-x64.tar.gz -C ~`
2. Start it: `~/TurboHUD/TurboHUD` (a double-click does nothing in some file managers).
3. In the install window, **Copy** the line for Steam, then click **Install**.
4. In Steam, right-click Turbo Sliders Unlimited, **Properties** > **General** > **Launch Options**, and paste the line. It is
   like `"/home/you/.local/share/TurboHUD/TurboHUD" --probe %command%`; live race data needs it, as Linux lets a program read
   only a game it started. `TurboHUD --launch-option` prints it again.
5. Start TurboHUD from your app menu and TSU from Steam. No icon in GNOME? Its tray needs the extension "AppIndicator and
   KStatusNotifierItem Support" (Ubuntu has it).

Before you uninstall TurboHUD on Linux, clear that line in Steam: with it, Steam cannot start the game any more.

**Installing it (Windows, Linux, Mac):** the first start from the unpacked folder (or the disk
image) opens the install window. **Install** copies TurboHUD where programs go and adds it to the Start menu
(Windows) or your app menu (Linux); your settings stay. Two options there: **Start TSU with TurboHUD** (one click for
both, and TurboHUD quits when you close the game) and a start when you log in. Then the window says where TurboHUD is
installed (**Open folder**), and **Close** ends it: nothing starts by itself, so start TurboHUD from the Start menu or app
menu. **Run from here** (or closing the window) skips installing. Once installed, starting the download
again simply starts the installed TurboHUD (a newer download offers **Update**, first asking to quit a
running TurboHUD: **Quit it and update**). Later, the icon's menu has
**Install TurboHUD…**, and an installed TurboHUD has **Uninstall TurboHUD…** there (also `TurboHUD
--uninstall`, and Settings > Apps on Windows), which can remove your settings too.

## 2. First start

- TurboHUD has no window of its own: look for its icon (a speedometer) in the taskbar's
  notification area (Windows; maybe behind the **^** arrow), the menu bar (Mac) or your panel's
  tray (Linux). Once TSU runs, a small **Clock** shows. At each start the icon says "TurboHUD is
  running" (off with **Say when TurboHUD starts** in Settings > General).
- Start TSU, before or after TurboHUD. The race sections appear when the cars stand on the
  grid; online, finding the race takes up to about 10 seconds; a replay started from TSU's menu
  usually some seconds too, at times up to about two minutes.
- Nothing showing? Rest the pointer on the icon: it says what TurboHUD is waiting for.
- The first start asks three questions (**Skip the setup** if you like), lays out the HUD for your screen and makes five layouts (Recording,
  Spectator/RD, Practice/Hotlapping, Race, Special Event; Ctrl+Shift+1 to 5), each loading by itself for its kind
  of event: see the **Layouts** page in move mode to change them.

## 3. Place your HUD (move mode)

1. Press **Ctrl+Shift+L** (or **Move mode** in the icon's menu). A grid helps line things up,
   and outside a race every section shows a made-up race at Laguna Seca, so you see it filled.
2. HUD on the wrong monitor? On the **Screen** page, **Show the HUD on:** moves it and all your layouts to another.
   Drag a section (it stays wholly on its screen), or click it and nudge it with the arrow keys (Shift: 10 px). A corner sizes
   its text, an edge sets the box's height or width, kept as set, the content in the middle. The small bar beside the
   section you clicked makes it smaller or larger, gives it another look, hides it, or opens its options (**More…**).
   While it moves, a label shows its X and Y on its screen and its size; its card's **X**, **Y**, **W** and **H** boxes
   show them too, and you can type them.
3. New here? The first start asks three questions with pictures (what you do in TSU, which look, how much to show), makes your layouts from them
   and shows the menu in three short steps. **Setup…** and **Tutorial** in the Simple menu bring them back. The menu starts as the **Simple menu**: pick **Races**, **Watching** or **Arena events**, switch sections on or off, choose
   a look by its picture and **Smaller** or **Larger**; sections never land on each other. **All options** opens the full menu below,
   **Simple menu** goes back.
4. Looking for an option? Type a word in **Search options**, above the page list: it finds it on every page.
   The full menu is one window with pages in a list at its left (its colours: the **Theme** page, 12 neon
   themes, the one picked kept); drag it aside by its background or size it by its corner grip (on a Mac by any edge), and it
   opens there and at that size next time. On **Racing** (and **Teams & Arena** for team and arena events), switch a section on to
   show it, and click its name to see its options beside the list: its group (**Ungroup** **A** to
   **G** and **Ungroup all** below; **Ctrl+click** several sections on the screen, then **Group selected** or
   **Ctrl+G** groups them, **Ungroup selected** or **Ctrl+Shift+G** ungroups them), centring, tint, text in the middle, what Vehicle status **Shows**, the Clock as **Analogue**, in Turbo each section's **Turbo colours** and the speed's **Speedometer** (Touring, Formula, Rally, Hypercar, Virtual) and **Dial colours**, the Pit stop's **Turbo layout** (large, strip), text size, line spacing and **Font** (its own, or
   **global**: the **Global font** on the **Look** page changes every such section at once; **Add
   font...** and **Fonts folder...** beside it add your own fonts). Its **Style** gives a section
   its own HUD style (Classic, Broadcast, Cockpit, Minimal, Broadcast Pro or Turbo), so you can mix them (in Cockpit, Vehicle
   status, Fuel, Tire wear and Health are ring gauges; Vehicle status's go one under another with **Vehicle status gauges one under another** in
   Vehicle status's card; the Pit stop is a card with its values in rings round your car, the delta bar is three pills, My laps a card with its sectors, the speed
   a gearbox card, the Standings and the yellow flag sit under a head bar with the flag, the banners have their
   title on a coloured box and the lap, delta and clock are cards with a label over each number); **Global style**
   sets every section on global at once, and each global style keeps its own layout (a style not
   used yet takes the one you are in). Its bottom bar has
   **Undo**, **Redo** and **Save** (into the layout in use); below the page list it says which layout is in use (**Layout: Race**). Its **Layouts** page
   keeps as many named layouts as you like, each with its own fonts and styles and a key of your choice (**+ New layout**,
   **Save**, **Load**; **Ctrl+S** saves the one in use). Two controller buttons of your choice (**Previous layout**, **Next
   layout**) step through those ticked **Reachable**, in the list's order (**▲** **▼** move a layout), as TSU's do through its cameras; the layout's name shows for a moment. One loads by itself as each kind of
   event begins, for **Driving** it and for **Watching** it (a recording or spectating): race, team race, rally (by the
   drivers' rally class tags), special event, hotlapping, and capture the flag, sumo, soccer and the other arena events.
   One without its own takes Race's or All arena events'; one named after an event (**Soccer**) loads for it; in an event, **Always load "..." here** keeps the one in use for it and **Save as ...'s own layout** at the top gives it
   one. It starts in the Race one; one you load yourself while driving then stays for that kind of event for the
   session. The **Screen** page has
   **Load screen default**, **Export…**, **Import…** and **Design for** for layout files per screen
   size (in `customization/display_presets`; TurboHUD's own never replace yours; while designing, **Load design…**
   brings a saved design back into the frame).
5. Press **Ctrl+Shift+L** again (or **Lock HUD**) to finish (the **▲** in the panel's title bar folds it out of
   the way while you place sections); a race starting also locks it. Your
   layout is saved.

## 4. Settings

Icon menu, **Settings...** opens move mode on the panel's **Look** page; the settings are its pages **Look**,
**Colours** and **General** (each section's own options are on its card): colours, **Colour-blind friendly colours**
(**Off**, **All sections** or **Chosen sections**; never the blue and yellow flags) and **TSU Legacy colours** for
the car sections' bars, the HUD **Style** (Classic, TurboHUD's own look, or the modern Broadcast,
Cockpit, Minimal, Broadcast Pro, a TV package with angular red and black graphics, or Turbo, dark cards with a red line and wide slanted numbers), each style's colours
(**Style colours**: a **Palette**, motorsport or neon, or your own **Accent** and **Panel**, kept with saved layouts),
all sections bigger or smaller, the **Font** of every section
on global (one of the free fonts TurboHUD comes with, such as Bebas Neue or Orbitron, or your own:
**Add font...** picks a `.ttf` or `.otf` file and uses it at once; **Fonts folder...** opens `customization/fonts`), km/h or mph, a tint behind
the sections (how strong on the **Tint strength** slider, or for one section, any of them, with its **Tint %** slider), the line round each
section's panel (**Section borders**, or one section's own **Border**), which standings columns show, the radar (cockpit cameras or every camera, its
slipstream cones, Cockpit's bands and lines or the plain radar, how soon it shows), the yellow and blue flags, how often the race is read,
**Hide the HUD when TSU is not in front** (after Alt+Tab; on by default, but off on the Mac),
**Hide TSU's own HUD** (Windows and the Mac, where macOS asks you to allow TurboHUD under Accessibility, a notice from the menu bar icon says when it is missing, and **Accessibility settings** on the General page opens the place: TurboHUD presses Space, or your own key for it in TSU, once a race; the same key brings it back; on by default), **Names above the cars** (Windows and the Mac, off by default: the nearest 3 cars from the driver's seat, 10 in the other cameras; with the place and the team's colour, fainter the farther away, nothing behind them; a small flag before a flag carrier's name in capture the flag; a **Key for the names above the cars** and a **Controller button for the names above the cars** switch them on and off in TSU; **Three-letter names above the cars** shows the Standings' codes, such as SUN, instead of the whole names), **Short hints** (a line for a few seconds on how to hide TSU's own HUD again, or to switch the Auto director on),
**Let TurboHUD control the camera** (on by default; off, TurboHUD leaves TSU's camera alone: no Auto director and none of the cameras below),
**Auto director: the camera follows the battles** (Windows and the Mac, where macOS asks you to allow TurboHUD under Accessibility; while spectating or in a replay: TurboHUD turns TSU's camera to the
highest-placed battle and stays with it until a driver gets 0.5 s away, a pass sticks or 30 s pass with no swap, and goes at once to cars 0.1 s apart, else through the field from the top class down;
at the finish a battle or the leader from 30 s out, the leader from 7 s, then a battle or the cars about to finish; in Soccer the car nearest to the ball, and the scorer after a goal; in other arena events the next car every 20 s;
starts with TSU's Shift+5 camera, or the one you chose below; finds your own menu or accelerate and brake keys in TSU by itself; off by default; also **Ctrl+Shift+D** and the icon's menu),
TSU's camera while watching (Windows and the Mac: a **Spectating camera**, a **Recording camera** and, for Soccer matches, a **Soccer camera**, 0 to 9 or Shift+0 to 9 in the number row, not the number pad, pressed once as you begin to spectate or a replay begins, also without the Auto director; Shift+5 until you choose, in Soccer 0, TSU's camera that also follows the ball; to see the whole pitch set it in TSU to Distance 125, Angle 70, Field of view 55; **Clear** for none; a camera on another key in TSU is found by itself; a layout can have its own **Camera**, on the Layouts page),
**Rumble on curbs and terrain** (off by default: in races your controller rumbles finely on curbs, strongly on terrain; **Rumble strength**, and **Try it** to check yours; **Rumble when cars touch** adds a hit when your car touches another, Windows and the Mac; **Rumble in Soccer** goals, your touches of the ball and the last 30 seconds),
**Quit TurboHUD when TSU quits** (off by default), and the options for the whole HUD also under **Options** in the icon's menu (a section's own are on its card). **Car classes** lists the
class codes you can put in your clan tag; **About** shows your version.

## 5. What each section shows

Hover over a section's name in the move-mode panel for a short explanation.

**Timing**
- **Race progress**: your lap, the time left in a timed race, the leader's lap (in the Broadcast,
  Cockpit, Minimal, Broadcast Pro and Turbo styles the Standings have it on top too).
- **Current lap**: the time of the lap you are driving (white); for 6 s after the line, the lap
  just done: purple fastest, green your best, yellow slower.
- **Delta to best** and **Delta bar**: ahead (green) or behind (red) your best lap, live.
- **My laps**: your last and best lap, with coloured sector bars (purple fastest, green yours).
- **Standings**: every driver in race order, with flag, lap, gap to the car ahead (yours to the leader on top), tire (its ring can
  show how much tire each car has left: **Tire wear in the Standings**; the **Fuel** column, off
  at first, adds a bar of each car's fuel beside it), best and
  last lap, PIT, CUT (shortcut penalty), JUMP (false start), DNF (retired), DSQ (disqualified),
  AFK (under 10 km/h for over a minute, in the pits too); in a session of several events, each driver's points
  as they finish (**Points** column: the total and this event's, `55 (+25)`); grouped by class in a
  multi-class race. The last lap is purple (fastest), green (the driver's best) or yellow
  (slower). Every column but place and name can be turned off; watching without Best, the
  fastest lap's holder has a purple name. Above the first place your own gap to the leader (**Leader row in the Standings**, on at first). When a driver's place changes, their number turns
  over to a green or red arrow for 3 seconds, in Nearby cars too (**Overtake arrows in the Standings and Nearby cars**). **Three-letter names in
  the Standings (F1 style)** names each driver by a code such as SUN, your own codes from TurboMetrics first.

**Car**
- **Fuel** and **Fuel to finish**: fuel left, laps it lasts, and whether it reaches the end.
- **Tire wear** and **Health**: where the event has wear and damage.
- **Vehicle status** (off at first): those four in one box, a row each, only the rows the event has.
- **Pit stop** (off at first): comes up in the pit lane: the seconds until fuel, tires and repairs are done, when the
  fuel is enough to finish, and the tire compounds, beside your car from above. To pick one, steer left or right while stopped in your box.
- **Slipstream**: how much you are in someone's slipstream, who is in yours, and the event's
  drafting limits at the start.
- **Speed and pedals**: speed, throttle and brake, and as options gear and rev lights, and a
  steering bar below the speed (in the Turbo style a dash, with the fuel too, or one of four other speedometers).
- **Pedal graph** (off at first): your throttle (green) and brake (red, dashed) over the last 10 seconds.

**Race**
- **Nearby cars**: the leader (your class's in a multi-class race), then the car ahead and the car behind you on the track (3 of
  each with **Nearby cars: only the leader and the cars next to you** off), with the gap to each; orange a lap or more ahead (let them by), blue a lap or more behind.
  **Three-letter names in Nearby cars** names them by codes such as SUN, as the Standings' option does.
  **Tire wear in Nearby cars** (off at first) shows how much tire each car has left on its ring;
  **Fuel in Nearby cars** (off at first) adds a bar of each car's fuel beside its tire, as the Standings' Fuel column.
- **Lap line** (off at first): the lap as a line from start to finish, each car a dot with its place where it is on it:
  you yellow, the leader purple, cars you have lapped blue.
- **Teams** (on the panel's **Teams & Arena** page, under **Team events**): in a team event who plays with whom, with each player's goals or flags.
- **Arena standings** (on the panel's **Teams & Arena** page): the Standings of arena events (Soccer, Sumo ...), shown there in
  their place, with a place, look, columns and options of their own; at first a copy of your Standings.
- **Team score** (off at first, on the same page): in capture the flag, each team's score in TSU's colours, the wins that take the
  battle, the round and the time left, and how many of each team's flags are taken. In a team battle the Standings' **Pts** column
  has each driver's points; in capture the flag they also show who carries a flag and how many each brought home.
- **Flag alerts** (off at first, on the same page): in capture the flag, a banner as a flag is taken, dropped or brought home.
- **King of the hill** (off at first, on the same page): in that event, who is on the hill, when it moves, the time left and
  each driver's time on it.
- **Sumo** (off at first, on the same page): in that event, how many are still in, who was just pushed out and by whom, the time left
  and how many others each driver pushed out.
- **Deathmatch** (off at first, on the same page): in a deathmatch, with teams or without, each car's health and wrecks, who was
  just wrecked and by whom, the time left, and each team's drivers still in and rounds won.
- **Tag** (off at first, on the same page): in that event, who is it, who was just tagged and by whom, how many are free and the time left.
- **Soccer score** (off at first, on the same page): in a Soccer match, the score, the time left, who scored in which minute
  and with whose assist, the teams on the same sides as on the Pitch map; a goal is called out for some seconds, with how fast the ball went in, and so are a hat-trick, extra time, the kickoff, saves and clears.
- **Arrow to the ball** (Soccer, Windows and the Mac; on at first, on the General page): while the ball is out of TSU's picture, an arrow at the picture's edge points to it and says how far it is.
- **Pitch map** and **Pitch close-up** (off at first, on the same page): in a Soccer match, the stadium from above with every car and the
  ball, the goals on the sides TSU's Soccer camera (0) shows them, upright or lying (**Direction** on its card); and the pitch around your car, turning with it, showing the way to the ball and to the goal to shoot at. In a Soccer match every section but the Radar and the Compass turns see-through while a car or the ball is under it (Windows and the Mac; **Soccer: sections see-through over the play** on the General page).
- **Rockets panel**, **Rockets dial**, **Rockets rack** and **Rockets bar** (off at first, on the same page): in any event with
  boosters or rockets, when you can boost or shoot next and how many are left. Four looks of the same: turn on any you like.
- **Session points** (off at first, on the panel's **Racing** and **Teams & Arena** pages; an option shows every driver): in a session of several events, where you stand in its points if this
  event ended now, by the host's own points table, in races and arena events: the leader, the drivers just above and below
  you, the points between you.
- **Track map**: the track learnt from where the cars drive, with you and the cars near you.
- **Radar**: cars close to you, seen from above: red beside you, yellow closing in, an orange outline on one touching
  yours (Windows). In Turbo and Cockpit the side a car
  is on lights up: red while it is alongside, yellow while it is just ahead or behind.
- **Blue flag**: a faster car about to lap you, with its place and driver; not in ghost races.
- **Yellow flag**: an incident in your sector or the next, who and what.
- **Penalties**: SHORTCUT with the seconds left and a bar draining as it runs out, or JUMP START
  (Broadcast, Cockpit, Broadcast Pro and Turbo with a look of their own).
- **Race leader**: a banner for 6 s, "New Race Leader - name" once another driver has kept the
  lead for 5 s (none for your own car), "Final Lap" as it begins (in a timed race as the time runs out), and "Race Winner - name" with a waving checkered flag as the winner finishes
  (the **🏁** in the Race leader's options in move mode shows the winner's).
- **Fastest lap**: a banner for 6 s, "Fastest Lap - name" and the time in purple, when a driver
  beats the race's fastest lap so far (not the first laps); in a multi-class race each class has its own.
- **Battle**: only while watching a replay or spectating, a banner "Battle for P3 / name vs
  name" when a car closes in on the one ahead or sits right behind it, or
  "Group around name" for three cars or more within a second of each other; not in the opening lap. In a race of
  several classes "Battle for P1 in GT3" and "Battle for P9 overall" in turn.
- **Watched driver**: in a replay and spectating, a banner "Watching / P3 name" each time the camera turns
  to another driver (after a second on them, or at once with **Show the watched driver at once** in
  the Watched driver's card); it stays while the camera follows them (**Keep the watched driver shown**, on
  by default). In arena events the **Arena watched driver** shows the name alone, set up on its own.

**Other**
- **Clock**: your computer's clock. **Time since start** shows instead of the race sections
  only on a system TurboHUD cannot read TSU on.

## Keyboard shortcuts

| Keys | Does | Where |
|---|---|---|
| **Ctrl+Shift+L** | Move mode on / off | Windows, Mac, Hyprland |
| **Ctrl+Shift+F12** | The same, if another program has Ctrl+Shift+L (see below) | Windows, Hyprland |
| **Ctrl+Shift+1** to **Ctrl+Shift+9**, **Ctrl+Shift+0** | Load the layout you gave that key (the Layouts page), also during a race | Windows, Mac, Hyprland |
| **Ctrl+Shift+S** | The Standings' narrow view on / off (its columns, and a controller button for it: the Standings' card) | Windows, Mac, Hyprland |
| **Ctrl+Shift+D** | The Auto director on / off: while spectating, the camera follows the battles (Windows and the Mac) | Windows, Mac, Hyprland |
| **Ctrl+Shift+Q** | Quit TurboHUD | Windows, Mac, Hyprland |

They work while you play. On Hyprland (Omarchy, for example) TurboHUD adds them while it runs,
on keys nothing else uses. Other Linux desktops: use the icon's menu, or `TurboHUD --toggle`,
`--preset 1`, `--standings`, `--director` and `--quit` (a key on your desktop can run them).
Another program has one of these keys? Those commands work on every system: put one on a key
of your own (Windows: `TurboHUD.exe --standings`, with AutoHotkey or your keyboard's software;
User Guide section 7).

## Ctrl+Shift+L does nothing? (AMD graphics cards)

AMD Software: Adrenalin Edition takes **Ctrl+Shift+L** for a shortcut of its own. To give it
back: open **AMD Software: Adrenalin Edition**, the gear icon (**Settings**), **Hotkeys**, remove
the entry set to **Ctrl+Shift+L**, then quit TurboHUD and start it again. Until then
**Ctrl+Shift+F12** does the same, and **Move mode** in the icon's menu always works.

## Good to know

- **Car classes**: put a class code in your clan tag in TSU, such as `[GT3]`; with two or more
  classes in a race, the standings come by class. Without classes, drivers sharing a clan tag show
  in a team colour of their own (**Team colours from clan tags**). In a team event TSU's own teams
  and colours instead: the standings by team, every section in the team colours.
- **Wet races**: on a track whose name has `(WET)`, `(RW)`, `(QW)` or `(W)`, every car shows a
  blue **W** tire.
- **Replays and Custom races** work too; in a replay the HUD follows the car the camera follows.
- **Settings and the log** (`settings.json`, `turbohud.log`): Windows `%APPDATA%\TurboHUD`,
  macOS `~/Library/Application Support/TurboHUD`, Linux `~/.config/TurboHUD`; there too your
  `customization/` folder (layouts, fonts) with `TurboHUD.app` in the Mac's Applications. When reporting a
  problem, send `turbohud.log` right after it happened: it is replaced at the next start.
