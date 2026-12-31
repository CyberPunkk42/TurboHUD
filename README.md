# TurboHUD

A HUD overlay for Turbo Sliders Unlimited (TSU): it sits on top of the running game, lets your clicks
through, and shows what matters while you race. It works with TSU's Fullscreen mode too.

![TurboHUD's Race layout on a 5120x1440 screen](docs/screenshots/presets/preset-4-race.png)

**What it shows:** lap times and the delta to your best lap (of this event or your saved best on the track, or to the fastest of anyone), fuel, tires, car health, your pit stop with
the seconds left and your car from above, the slipstream, speed with pedal bars, a graph of your
pedals, the cars near you with their gaps, the standings (with the places won or lost, and each driver's sectors while hotlapping; in arena events goals, wrecks, time on the hill and the like), the points of a cup and each driver's place in it as they stand live, yellow
and blue flags, a radar, a track map, every car on a line from start to finish, and banners for a new race
leader, the final lap, the winner, a new fastest lap and, while watching, a battle and the driver shown.
In team and arena events also the score, the pitch and the arrow to the ball in Soccer, King of the hill, Sumo, Deathmatch, Tag and
capture the flag, a map of the arena with who carries a flag, your boosters and missiles, and a crosshair in 12 shapes, with a second mark that shows where your car points if you like (Windows and the Mac). PNG images of your own can go in front of all that or behind it.
As options, each driver's name (or three-letter code) above their car on Windows and the Mac, with TSU's own HUD
hidden; and your controller rumbling on curbs, on terrain and when you touch another car, which TSU itself does not do.
As you finish a race, a line says how it went: your place, the places won or lost, your best lap and your pit stops. While you watch
one, a click on a driver in the Standings turns the camera to them (Windows and the Mac).
All of it comes in six looks to mix as you like: Classic, Broadcast, Cockpit, Minimal, Broadcast Pro and
Turbo, the last five in ready-made motorsport or neon palettes or colours of your own. Keep as many layouts as you
like: one loads by itself for each kind of event (race, rally, hotlapping, capture the flag, soccer and more), to drive it
or to watch it. A layout goes to a friend as one file, with your images and fonts in it if you like.

It works offline, in hotlaps and Custom races, online (as a guest, a host or a spectator)
and in TSU's replays, on **Windows**, **macOS** (TSU in CrossOver, Apple silicon) and **Linux** (TSU's
native version). It only reads the game: it never changes it, sends nothing to other players or
servers, and gives no control over the car. The few keys it presses in TSU are options, on Windows and the
Mac only: Space (or your own key for it in TSU), once a race or replay, to hide TSU's own HUD; as you begin to spectate or a replay begins,
once the key of the TSU camera you want for it (Shift+5 at first); and, while you spectate or watch a replay, with the Auto
director on or as you click a driver in the Standings, the keys for the next and previous car. In a replay it may also click once to
close TSU's replay control bar, which takes those keys.

## Download

The [Releases page](https://github.com/CyberPunkk42/TurboHUD/releases) has the newest TurboHUD:

| System | Download |
|---|---|
| Windows | `TurboHUD-<version>-windows-x64.zip` |
| macOS (Apple silicon) | `TurboHUD-<version>-macos-arm64.dmg` |
| Linux (glibc 2.35 or newer: Ubuntu 22.04, Debian 12, Fedora 36, SteamOS 3.5, Arch or newer) | `TurboHUD-<version>-linux-x64.tar.gz` |

Each comes with a `.sha256` checksum. These are the official downloads; nothing else needs to be
installed, as Python and Qt are inside.

## Install

- **Windows:** extract the ZIP (right-click > **Extract All**; it does not start from inside the
  ZIP) and double-click `TurboHUD.exe`. If "Windows protected your PC" appears, click **More info**,
  then **Run anyway**. If "Smart App Control blocked a file" appears instead, Windows allows no
  exception: TurboHUD runs only with Smart App Control off, your choice for the whole PC (see "When
  Windows warns or blocks" in the [User Guide](USER_GUIDE.md)).
- **macOS:** open the disk image and drag `TurboHUD.app` onto **Applications**. At the first start
  macOS "could not verify" it: click **Done**, then **System Settings > Privacy & Security > Open
  Anyway**.
- **Linux:** unpack it (`tar -xzf TurboHUD-<version>-linux-x64.tar.gz -C ~`) and start
  `~/TurboHUD/TurboHUD` (from a terminal if your file manager starts no programs with a
  double-click).

The first start opens the **install window**: **Install** puts TurboHUD where programs go, adds it
to the Start menu or app menu, and can start TSU with it (one click for both, and TurboHUD quits with the
game) or start it when you log in. Nothing starts by itself after that: start TurboHUD from its menu
entry (on the Mac, from Applications). **Run from here** skips
installing. A newer download updates it the same way (asking first to quit a running TurboHUD) and shows once what is new, and **Uninstall TurboHUD…** in its menu removes it.
TurboHUD is not signed with a paid certificate yet, which is why Windows and macOS ask once.

**Live race data:** on Windows and macOS there is nothing to set up. On Linux, TSU has to be started
through TurboHUD: the install window shows the line for TSU's **Launch Options** in Steam, with a
**Copy** button.

## First steps

The first start asks three questions with pictures (what you do in TSU, which look, how much to see), makes your layouts from
the answers and shows the menu in a tutorial of three short steps. You start in the **Simple menu**: a switch for each section, the six looks as pictures, Smaller
and Larger. Click a section on the screen for a small bar beside it that changes that one alone.

![The Simple menu over the HUD, with the small bar beside the Standings](docs/screenshots/windows/on-screen.png)

After that TurboHUD opens no window at a start: you see its icon (a speedometer) in the tray or menu bar, a small clock
once TSU runs, and the race sections when a race starts. **Ctrl+Shift+L** brings the menu back.

| Keys | Does |
|---|---|
| **Ctrl+Shift+L** | Move mode: drag, size and arrange the sections, show or hide them |
| **Ctrl+Shift+1** to **9**, **0** | Load the layout you gave that key (two controller buttons can step through them too) |
| **Ctrl+Shift+S** | The standings' narrow view |
| **Ctrl+Shift+D** | The auto director: while spectating or in a replay, the camera follows the battles (Windows and the Mac) |
| **Ctrl+Shift+Q** | Quit |

The keys work on Windows, macOS and Hyprland (for example Omarchy); on other Linux desktops use
the icon's menu or the `TurboHUD --toggle` style commands in the User Guide. **All options** in the Simple menu opens the full
menu ([pictures](docs/screenshots/windows)): every section's options, looks, colours, settings and layouts on pages, with a search
over all of them. The icon's menu has **Settings…**, **Options** and **Move mode**.

## Guides

- [QUICK_START.md](QUICK_START.md): the short version: install, first start, changing the HUD, shortcuts,
  and what to do when something is wrong.
- [USER_GUIDE.md](USER_GUIDE.md): every section, menu item, button and option, live race data on
  each system, and where TurboHUD keeps its files.
- Pictures of the sections, TurboHUD's window and the five starting layouts: [docs/screenshots](docs/screenshots).

Both guides are in every download too (`Quick Start.txt`, `User Guide.txt`).

## Problems and ideas

**A problem:** in the icon's menu choose **Report a problem…**. Its button opens the folder with TurboHUD's log: send the log to CyberPunk_42 on
Discord as a direct message, with what you did and what you saw. TurboHUD sends nothing by itself.

**An idea**, or a problem you can describe without a log: open an [issue](https://github.com/CyberPunkk42/TurboHUD/issues). Do not
attach logs there: issues are public, and a log can hold player names and folder names.

## License

**TurboHUD by CyberPunkk42.** Copyright (C) 2026 CyberPunkk42. TurboHUD is free software under the
[GNU General Public License version 3](LICENSE), with the additional terms in [NOTICE.md](NOTICE.md):
you may use, share and change it; a changed version stays open source under the same licence, keeps
the credit "TurboHUD by CyberPunkk42", says that it is changed, and uses another name than TurboHUD,
which is the name of the official version in this repository only.

**Contributing and developing:** [CONTRIBUTING.md](CONTRIBUTING.md): forks, proposing changes, running
TurboHUD from the source, the tests, builds and releases.

TurboHUD is made by a player and is not affiliated with or endorsed by the makers of Turbo Sliders
Unlimited. The download also holds other software under its own licences (Qt, Python, fonts):
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
