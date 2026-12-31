# TurboHUD - Quick Start

TurboHUD is an overlay for Turbo Sliders Unlimited (TSU): lap times, standings, the cars around you, fuel, tires, a track
map and more, on top of the running game. It only reads the game and never changes it. The few keys it presses in TSU (to hide
TSU's own HUD, and for the camera while you watch) are options.

This page gets you going. `User Guide.txt` explains every section, button and option.

## 1. Install

**Windows**
1. Right-click the downloaded ZIP and choose **Extract All** (it does not start from inside the ZIP).
2. Open the extracted `TurboHUD` folder and double-click `TurboHUD.exe`.
3. "Windows protected your PC"? Click **More info**, then **Run anyway**. "Smart App Control blocked a file"? See "When Windows
   warns or blocks" in `User Guide.txt`.

**macOS** (a Mac with Apple silicon, and TSU in CrossOver)
1. Open the downloaded disk image (`.dmg`) and drag `TurboHUD.app` onto **Applications**.
2. Double-click TurboHUD there. macOS says it "could not verify" it: click **Done** (not Move to Trash).
3. Open **System Settings > Privacy & Security**, scroll down to Security and click **Open Anyway**. You do this only once.
4. No **Open Anyway**? Type this in Terminal, press Return and start TurboHUD again:
   `xattr -dr com.apple.quarantine /Applications/TurboHUD.app`

If TSU stutters, set the graphics of its bottle in CrossOver to D3DMetal and restart TSU.

**Linux** (2022 or newer, such as Ubuntu 22.04, Debian 12, Fedora 36, SteamOS 3.5 or Arch; TSU's native Linux version, not
Proton)
1. In a terminal in the download folder: `tar -xzf TurboHUD-*-linux-x64.tar.gz -C ~`, then `~/TurboHUD/TurboHUD`
2. In the install window, **Copy** the line for Steam, then click **Install**.
3. In Steam, right-click Turbo Sliders Unlimited, **Properties** > **General** > **Launch Options**, and paste the line. Without
   it there is no live race data. `TurboHUD --launch-option` prints it again.
4. Start TurboHUD from your app menu and TSU from Steam. No icon in GNOME? Its tray needs the extension "AppIndicator and
   KStatusNotifierItem Support".

Before you uninstall TurboHUD on Linux, clear that line in Steam: with it, Steam can no longer start the game.

**The install window** opens at the first start of a download. **Install** puts TurboHUD where programs go; after that, start it
from the Start menu, app menu or Applications. **Run from here** skips installing. Later the icon's menu has
**Install TurboHUD…** or **Uninstall TurboHUD…**. To update, start a newer download and click **Update**; TurboHUD then shows once
what is new (again with **What's new…** in the icon's menu).

## 2. First start

1. **Answer three questions**: what you do in TSU, which look you like, how much you want to see. TurboHUD makes your layouts
   from the answers. (**Skip the setup** keeps the ones it comes with.)
2. **Follow the short tutorial**: drag a section, change one, then click **Lock HUD**.
3. **Remember one shortcut: Ctrl+Shift+L.** It brings the menu back, and locks the HUD again.

Then start TSU and drive. The race sections appear when the cars stand on the grid; online that can take about 10 seconds.
Outside a race you see only a small clock.

From then on TurboHUD opens no window at a start: look for its icon (a speedometer) in the taskbar's notification area
(Windows; maybe behind the **^** arrow), the menu bar (Mac) or your panel's tray (Linux).

## 3. Change your HUD

Press **Ctrl+Shift+L** (or **Move mode** in the icon's menu). Outside a race the sections show a made-up race, so you see them
filled.

- **Move** a section: drag it. **Size** it: drag a corner for its text, an edge for its box.
- **Click** a section for a small bar beside it: smaller, larger, centred across (**↔**) or down (**↕**) the screen, a look of its own, **Hide** (then **Show** brings it back), and **More…** for all its options.
- **The Simple menu**: pick **Races**, **Watching** or **Arena events**, then switch sections on or off, pick one of the six
  looks, or make everything **Smaller** or **Larger**. **Undo** takes a step back. **Setup…** and **Tutorial** start those again.
- **All options** opens the full menu, and **Simple menu** goes back. Looking for something there? Type a word in **Search
  options**.
- **HUD on the wrong monitor?** In the full menu, on the **Screen** page: **Show the HUD on:**.
- **Pass a layout on**: **Export…** on the **Screen** page makes one file of it, with your own images and fonts in it if you tick
  them. The other player opens it with **Import…** there.
- **Layouts load by themselves** for each kind of event, to drive it or to watch it. The full menu's **Layouts** page changes
  which, makes new ones and gives them keys.

**Lock HUD** (or Ctrl+Shift+L) finishes. In the Simple menu your changes are saved by themselves; in the full menu, **Save** puts
them into the layout in use.

## 4. Shortcuts

| Keys | Does |
|---|---|
| **Ctrl+Shift+L** | The menu (move mode) on / off |
| **Ctrl+Shift+F12** | The same, if another program has Ctrl+Shift+L (Windows, Hyprland) |
| **Ctrl+Shift+1** to **Ctrl+Shift+9**, **Ctrl+Shift+0** | Load the layout with that key |
| **Ctrl+Shift+S** | The Standings' narrow view on / off |
| **Ctrl+Shift+D** | The Auto director on / off: while you watch, the camera follows the battles (Windows, Mac) |
| **Ctrl+Shift+Q** | Quit TurboHUD |

**While you watch** a race or a replay (Windows, Mac), click a driver in the Standings: the camera goes to them.

The keys work while you play, on Windows, the Mac and Hyprland. On other Linux desktops use the icon's menu, or put commands such as
`TurboHUD --toggle` on keys of your own (User Guide, section 7).

## 5. The sections

Rest the pointer on a section's name in the full menu to see what it shows. All of them, by where they are listed there:

- **Timing**: Race progress, Current lap, Delta to best, Delta bar (against your best here, your saved best or the fastest lap), My laps, Standings (its options choose the columns, such as
  **Places +/-**: the places won or lost since the grid; **Sectors**: each driver's sectors while hotlapping; **Session place**: where each driver would
  stand in a session of several events if this one ended now).
- **Car**: Fuel, Fuel to finish, Tire wear, Health, Vehicle status (those four in one box), Pit stop, Slipstream, Speed and
  pedals, Pedal graph.
- **Race**: Nearby cars, Lap line, Track map, Radar, Blue flag, Yellow flag, Penalties, Race leader, Fastest lap, Session points.
- **While watching**: Battle, Watched driver.
- **Team and arena events**: Arena standings (with what counts in the event: goals, wrecks, time on the hill ...), Arena watched driver, Teams, Team score, Flag alerts, Flag feed, King of the hill, Sumo,
  Deathmatch, Tag, Soccer score, Arena map, Pitch map, Pitch close-up, Rockets panel, Rockets dial, Rockets rack, Rockets bar,
  Crosshair (with a moving mark where your car points, if you like).
- **Other**: Clock, and Time since start where TurboHUD cannot read TSU.
- **Images**, a page of its own: up to 8 PNG pictures of yours in each layout. **Add image…**, or **Show from folder…** for
  one already in the images folder, then choose in front of the sections or behind them, as a background.
  **Delete images…** clears out those you no longer need.

As you finish a race, a line at the top of the screen says how it went: your place, the places won or lost, your best lap and pit stops.

Lap times: purple is the fastest of all, green your own best, yellow slower. Your best lap on each track is saved: to race it in a
later event, choose **My saved best** under **Against** in the options of the Delta bar or Delta to best. **Car classes**: put a class code in your clan tag in
TSU, such as `[GT3]`; with two or more classes in a race the Standings come by class.

## 6. Something wrong?

- **Nothing shows**: rest the pointer on TurboHUD's icon: it says what TurboHUD is waiting for. A replay can take up to about
  two minutes to show.
- **TSU's own HUD is gone**: TurboHUD hides it once a race. Press Space to bring it back, or turn off **Hide TSU's own HUD** on
  the **General** page. On the Mac this needs your permission under Accessibility; **Accessibility settings** there opens the place.
- **TurboHUD changes TSU's camera while you watch**: turn off **Let TurboHUD control the camera** on the **General** page.
- **Ctrl+Shift+L does nothing (AMD graphics cards)**: AMD Software: Adrenalin Edition uses it too. Open it, then the gear icon
  (**Settings**), **Hotkeys**, remove the entry set to **Ctrl+Shift+L**, and start TurboHUD again. Until then use
  **Ctrl+Shift+F12**.
- **Something else**: choose **Report a problem…** in the icon's menu. **Open log folder** shows the log: send it to CyberPunk_42 on
  Discord as a direct message, with what you did and what you saw. It can hold player names, so do not post it in public.

TurboHUD by CyberPunkk42 is free software under the GNU GPL version 3 (`License.txt`, `Notice.txt`).
