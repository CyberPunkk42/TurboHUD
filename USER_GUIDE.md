# TurboHUD - User Guide

This guide explains every part of TurboHUD: what each section on the screen shows, what
every menu item, button and option does, and where TurboHUD keeps its files. For the short
version (install, first start, shortcuts), see `Quick Start.txt`.

TurboHUD is an overlay for Turbo Sliders Unlimited (TSU). It sits on top of the running
game, lets every click through to it (but on the Standings' drivers while you watch, below), and only reads the game: it never changes it, sends
nothing to other players or servers, and gives no control over the car. The keys it presses: on
Windows and the Mac, Space (or the key you gave that job in TSU), once a race, to hide TSU's own HUD (**Hide TSU's own HUD**, which you can turn
off); as you begin to spectate or a replay begins, once the key of TSU's camera you want for it (**While
watching**, Shift+5 at first; **Clear** for none); and, while you spectate or watch a replay with **Auto director: the
camera follows the battles** on (off by default), or as you click a driver in the Standings, TSU's keys for the next and previous car. In a replay on Windows and the Mac it may also click the left mouse
button once in TSU, to close TSU's replay control bar (pause, play, fast forward), which takes the keys while it
shows. To your controller it sends only the rumble, and only with **Rumble on curbs and terrain** on (off by default).


## 1. How TurboHUD works on screen

- **Sections.** The HUD is made of small boxes called sections: the lap, the fuel, the
  track map and so on. Each one can be shown or hidden, moved and sized on its own.
- **Locked and move mode.** Normally the HUD is **locked**: only the text and drawings
  show, and clicks go straight through to the game (but on the Standings' drivers while you watch a race: section 6, **While watching**). In **move mode** every section gets a
  blue tint and can be dragged and sized, and a panel with all the settings for the layout
  opens (see section 4). On Windows and the Mac, move mode brings TurboHUD in front, so the
  mouse pointer shows over the game even mid-race; locking hands the game its focus back.
- **When the race sections show.** While TurboHUD waits for TSU, nothing shows but its icon.
  Once TSU runs, the **Clock** shows, also in the menus and the lobby. The race sections
  appear when the cars stand on the grid, before the lights, stay after you finish until
  the race is over, and go away in the lobby and the menus. Online, finding the race takes a
  few seconds after the event starts.
- **When you switch away from TSU.** After Alt+Tab to another program, the HUD hides until TSU
  is in front again (**Hide the HUD when TSU is not in front**, Settings > General; section 6).
- **TSU's own HUD.** On Windows and the Mac, TurboHUD hides TSU's own HUD once a race, by pressing Space for you
  (TSU's own key for it). Press Space to bring it back for that race (**Hide TSU's own HUD**,
  Settings > General; section 6).
- **What TurboHUD is waiting for.** Rest the pointer on the TurboHUD icon: its tooltip says
  "TurboHUD - " and what it is doing ("waiting for game", "waiting for race", racing,
  replay ...), and warns when something is wrong (for example when another program has
  taken Ctrl+Shift+L, or on the Mac when the CrossOver bottle is not set to D3DMetal).
- **Where it works.** Offline races, hotlaps, Custom races, online races as a guest or a
  host, spectating online, and TSU's replays (in a replay and spectating, the HUD follows the
  car the camera follows, as if you were driving it). TSU's log says nothing of replays, so while
  TSU is in its menus TurboHUD looks for one as soon as TSU has loaded something, such as a recording you
  open: the HUD then shows within some seconds. Should it miss that, it also looks now and then, less and less often:
  the replay may then take up to about two minutes to show.


## 2. The TurboHUD icon and its menu

TurboHUD opens no window at a start (but for the setup at the very first one, section 4, and **What's new…** once after an update) and has no Dock or taskbar button. Its icon (a speedometer)
sits in the menu bar on the Mac, in the notification area of the taskbar on Windows (maybe
behind the **^** arrow), and in the tray of your desktop's panel on Linux. Its menu:

- **Move mode**: switches move mode on or off (the same as Ctrl+Shift+L).
- **Options**: the on/off options for the whole HUD, the same as on the settings pages (section 6):
  - **Speed in mph**: the speed in mph instead of km/h.
  - **Light tint behind all sections**: a faint dark box behind every section's text, for
    reading it on bright tracks. Each section also has its own **Tint** in move mode.
  - **One tint for each group** (Mac and Windows): sections in the same group with their tint
    on share one tint while locked, the room between them too, so the group reads as one box.
    On by default on the Mac; off by default on Windows for now, so tick it to try it there.
    Off, each section has its own tint, as before. On Linux each section keeps its own tint
    for now.
  - **Move mode grid**: the faint grid on the main screen in move mode. On by default; off,
    move mode shows no grid.
  - **Auto director**: only where TurboHUD can press TSU's keys (section 6, the same as Ctrl+Shift+D).

  A section's own options (the radar's, the Standings' and so on) are not here but on its card in move mode, under
  **Options** (section 6).
  The colour choices (**Colour-blind friendly colours** and **TSU Legacy colours**) are only on the panel's
  **Colours** page (section 6).
- **Relearn this track's map**: during a race, forgets the map of this track (the saved one
  too); the map is then learnt again from the next whole clean lap. In an arena event it forgets the **Arena map**'s floor there.
- **Settings…**: starts move mode with the panel on its **Look** page (section 6).
- **What's new…**: what you can notice of this version, in a few lines. After an update it opens by itself, once: not during an event
  or in move mode, and it goes away as an event begins, to come back after it until you close it. **Open the menu** starts move mode.
- **Report a problem…**: says which log to send to CyberPunk_42 on Discord; **Open log folder** opens the folder it is
  in (section 8). TurboHUD sends nothing by itself.
- **About TurboHUD…**: the name and the version you have, its credit and copyright (TurboHUD by
  CyberPunkk42), its licence and where its source code is.
- **Install TurboHUD…**: only when this TurboHUD runs from elsewhere than its install folder (the
  unpacked download, or the Mac's disk image): opens the install window (below).
- **Uninstall TurboHUD…**: only in an installed TurboHUD (also `TurboHUD --uninstall`, and on Windows
  **Uninstall** at TurboHUD in Settings > Apps): see "Uninstalling" below.
- **Quit TurboHUD**: quits it (the same as Ctrl+Shift+Q).

Only one TurboHUD runs at a time. Starting it again switches the running one to move mode. A newer
download started while an older TurboHUD runs asks instead, in **Update TurboHUD**: **Quit it and
update** quits the running one and opens the install window with **Update**; **No** leaves it running
as it is. At each start the icon shows a
short message, "TurboHUD is running", so you know it started (**Say when TurboHUD starts**).

### The install window

TurboHUD runs from wherever you unpacked it, but it can install itself where programs go:
- Windows: `%LOCALAPPDATA%\Programs\TurboHUD`, with a shortcut in the Start menu
- Linux: `~/.local/share/TurboHUD`, with an entry in your app menu (and the launcher)
- macOS: `TurboHUD.app` in Applications (in your own `~/Applications` when the main one cannot be
  written to)

The window opens when TurboHUD starts from elsewhere (the first start of a download), from
**Install TurboHUD…** in the icon's menu, or with `TurboHUD --install`, always in the middle of your
main screen (the largest, where the HUD first goes) and in front:
- **Add TurboHUD to the app menu** (Linux) or **Add TurboHUD to the Start menu** (Windows): on by
  default. The app menu entry also has **Move mode on or off** and **Quit TurboHUD**.
- **Start TSU with TurboHUD**: on by default for a first install (an update shows what you chose; also
  in Settings > General). One click for both: starting TurboHUD from its menu entry also starts the game
  through Steam, and TurboHUD quits when you close the game. The window says so under the box, and
  again once installed.
- **Start TurboHUD when I log in**: off by default (also in Settings > General).
- **Live race data: TSU's launch option in Steam** (Linux): the line for TSU's Launch Options, for the
  installed TurboHUD. **Copy** puts it on the clipboard; in Steam, right-click Turbo Sliders
  Unlimited > Properties > General > Launch Options and paste it there, in place of an older
  TurboHUD line. TurboHUD never changes Steam's settings itself.
- **About the Windows warning** (Windows): a yellow note on why Windows may have said "Windows
  protected your PC" or "unknown publisher" when you started TurboHUD (it is not signed with a paid
  certificate; **More info**, then **Run anyway**). See "When Windows warns or blocks" below.
- **Don't ask again**: with **Run from here** (not when the window is closed), the window no longer
  opens at a start;
  **Install TurboHUD…** and `--install` still open it.
- **Install** (or **Update**, when a TurboHUD is installed already: the window says which version):
  copies TurboHUD into its install folder, replacing the installed one. The button says
  **Installing…** and a bar shows how far the copy is (a few seconds; the window cannot be closed
  meanwhile); then the window says **TurboHUD is installed** and the folder it is in (which you can
  select and copy), and how to start it from now on. It stays until you are done with it:
  **Open folder** shows that folder, and **Close** (or closing the window) closes it and quits this
  TurboHUD. Nothing starts by itself: start TurboHUD from the Start menu (or your app menu) when you
  want, and with **Start TSU with TurboHUD** on, TSU starts with it then. Your settings, layouts, fonts and images stay, also those in its `customization/` folder.
  If the installed TurboHUD is running, quit it first. If something goes wrong, the installed one
  stays as it was and TurboHUD runs from here.
- **Run from here**: no install; TurboHUD starts from where it is.
- Closing the window (its X, or Esc) does the same as **Run from here**, but asks again at the next
  start even with **Don't ask again** ticked: that tick counts only with **Run from here**.

Once TurboHUD is installed, starting the download again opens no window when the installed TurboHUD is
the same version or newer: the installed one starts instead (unless you chose **Don't ask again**,
which runs the download itself). An older installed TurboHUD gets the window with **Update**; if it is
running, the download first asks to quit it (**Quit it and update**).

The unpacked download is not removed: delete it yourself once TurboHUD is installed.

### When Windows warns or blocks

TurboHUD is free and not signed with a code-signing certificate, so Windows does not know it yet:
- **"Windows protected your PC"** (SmartScreen): click **More info**, then **Run anyway**. It asks
  once for each new version.
- **"Smart App Control blocked a file that may be unsafe"**: Smart App Control, which is on in some
  Windows 11 PCs, lets only signed or well-known apps run and has no **Run anyway**. TurboHUD runs
  only with it off (Windows Security > App & browser control > Smart App Control settings). That
  setting is for the whole PC, so it is your choice; on older Windows 11 versions it cannot be turned
  on again without reinstalling Windows.

TurboHUD's code is open on GitHub, each release is built there from it, and each download has a
`.sha256` checksum to check the file against.

### Uninstalling

Three ways, all the same: **Uninstall TurboHUD…** in the icon's menu of the installed TurboHUD;
`TurboHUD --uninstall` in a terminal (the installed program or a download; it quits a running
TurboHUD first); on Windows, **Uninstall** at TurboHUD in Settings > Apps. A window asks first and says
what goes:
- now: the app menu entry (Linux) or Start menu shortcut and the entry in Settings > Apps (Windows),
  and the start at login; then TurboHUD quits, which also takes its shortcuts out of Hyprland;
- once it has quit: the install folder.

Your own things stay, unless you tick them under **Also remove:** (nothing is ticked at first):
- **My settings and layouts**: every option, colour and layout, with their keys, and your saved best laps.
- **My fonts, images and layout files**: what you added with **Add font...** and **Add image…**, and the layouts you exported. Not ticked,
  TurboHUD puts them in the settings folder first.
- **Track maps, pictures and logs**: what TurboHUD made itself. A new install makes them again; a track or an arena is learnt again as you drive it.

What you keep is in the settings folder (section 8), and a new install finds it there. With all three ticked that folder goes too.
**Cancel** changes nothing. Older versions than this one deleted the fonts, images and layout files on Windows and Linux without asking:
with one of those, copy the `customization/` folder somewhere else first.

On Linux, the window also shows TSU's launch option: clear it in Steam (right-click Turbo Sliders
Unlimited > Properties > General > Launch Options), as Steam cannot start the game while that line
points at a TurboHUD that is gone. TurboHUD never changes Steam's settings itself. Then **TurboHUD is
uninstalled** says it is done. The unpacked download, if you kept it, is yours to delete.


## 3. The sections

In move mode the panel's **Racing** page lists the sections under five headings (section 4):
**Timing**, **Car**, **Race**, **While watching** and **Other**; the **Teams & Arena** page below it lists the sections made only for team
events and arena modes (now **Arena standings**, **Arena watched driver**, and **Arena map**, under **Every arena event**, **Teams**, under **Team events**, the four **Rockets** sections and the **Crosshair**, **Team score**, **Flag alerts** and **Flag feed**, under **Capture the flag**, **King of the hill**, **Sumo**, **Deathmatch**, **Tag**, and **Soccer score**, **Pitch map** and **Pitch close-up**, under **Soccer**), and the **Images** page your own pictures (**Images of your own**, below). Hover over a section's name in the panel, or over the section itself in
move mode, for a line on what it shows. The colours below are the default ones; the text, highlight and
outline colours can be changed in the settings.

### Timing

**Race progress**
Your lap ("Lap 2/13") and, in a timed race, the time left. On the grid it stands at the race's
length (such as 10:00) and counts down only once the lights are out, so it never tells when they
will go out (with 5 lights TSU puts them out at random). For a few seconds after the
leader starts a new lap that you are not on yet, "Leader 4" fades in at its end, and
"Final lap" as the final lap begins (see **Race leader**). Before a race it may say what TurboHUD
is waiting for. Spectating, it says "Spectating" with the lap of the car the camera follows (the
leader's while TurboHUD cannot tell which car that is). In the Broadcast, Cockpit, Minimal,
Broadcast Pro and Turbo styles the **Standings** show this on their top line too ("LAP 10/15" at the left,
"7:14 LEFT" at the right); switch Race progress off on the **Racing** page if you don't want it twice.

**Current lap**
The time of the lap you are driving, counting up, in white. When you cross the line, it
shows the lap you just finished for 6 seconds, in its colour: purple for the fastest lap of
anyone in the race (alone, or first to finish a lap, that is your first lap), green for your
own best, yellow when slower than your best. Then it counts the new lap in white again.

**Delta to best**
How far ahead (minus, green) or behind (plus, red) your best lap of this race you are,
right now, in hundredths of a second. It is live between checkpoints, worked out from
where your car is.

**Racing another time.** The delta can compare with another lap than your best of this event. In the full menu (section 6), on the
card of **Delta to best** or the **Delta bar**, choose under **Against** (it counts for both):
- **My best here**: your best lap of this event, as at first (vs best);
- **My saved best**: your best lap ever on this track with this car (vs PB). TurboHUD saves it by itself, so the next time you
  hotlap there the delta runs from your first lap;
- **Event's fastest**: the fastest lap of anyone in this event (vs top);
- **Fastest saved**: the fastest lap TurboHUD has seen on this track with this car, by anyone (vs rec). To race a friend's lap, watch a
  recording of it once with TurboHUD running, then choose this.

As long as there is no such lap yet, the delta is to your best of this event. The button beside **Saved** (**Forget saved lap**)
shows the saved time and forgets it, if it was no real lap. Laps with a missed checkpoint are not saved.
The speed's bar in Broadcast and Broadcast Pro says VS BEST whichever lap you chose.

**Delta bar**
The same delta as a bar from the middle: to the right when you are ahead, to the left
when behind. It is green while you are gaining time and red while you are losing it; the
colour turns once the delta has moved 0.05 s the other way for a quarter of a second, so
a slow, steady loss turns it red too.

**My laps**
Your last and your best lap time. The best is purple when it is the fastest lap of anyone
in the race, green when it is your own best but someone has gone faster, and white for a
slower last lap. Below them, small **sector bars**, one per stretch of the track between
TSU's sector lines, are coloured the same way for each sector of your last lap (purple,
green, or dark yellow when slower than your best). Make the box wider by dragging its edge
and the bars stretch across it while the text keeps its size. After you set such a lap, the track
map's road shows purple or green for 6 seconds.

**Standings**
Every driver in race order (in qualifying, which TSU runs as hotlapping, by best lap); at the
start, before anyone reaches the first checkpoint, in grid order, by who is furthest ahead. The
place and the name always show; every other column can be turned off on its card (section 6). While you spectate a race or watch a
replay, a click on a driver turns TSU's camera to them (section 6, **While watching**):
- the place, the country flag, the name (up to 18 letters, as in Nearby cars; a longer one
  ends in "…") and, in a race without classes, the clan tag (`FTR` for `[FTR]`)
- the lap each driver is on (`L3`)
- the gap to the car ahead (`+1.231`, or `+1 L` a lap or more behind it; nothing for the leader
  and for a car out of the race). In a race with classes, to the car ahead in the same class.
  Above the first place, the **Leader** row shows your own gap to the leader (of your class);
  `-` while you lead. It shows in both views whenever you have a car in the race, also with the **Gap**
  column off: the time is then right after the word. **Leader row in the Standings** (on its card, on by default)
  turns it off, and its room goes with it.
  In white, yours in yellow; never purple, even beside the purple name of the fastest lap's holder.
  During a pit stop, and for 6 seconds after the exit, it shows the pit stop instead, in
  yellow, as F1's timing screens do: **PIT**, then the time from pit entry to pit exit (`PIT 23.4`)
- the tire compound as a letter in a coloured ring, as in F1: **S** red, **M** yellow,
  **H** white, by the names the event gives its compounds; on a wet track (one whose name has `(WET)`, `(RW)`, `(QW)` or `(W)`) every
  car shows a blue **W**. With **Tire wear in the Standings** on, the ring is lit only as far
  round as that car's tires have left
- with the **Fuel** column ticked (off at first), each driver's fuel left as a thin upright bar just
  after the tire ring, in the same column made a little wider: lit from the bottom, it empties as
  TSU's own bar over the cars does (Tab), green, then yellow and red when low. No numbers. Only in
  events with fuel; without fuel the bar and its room are gone
- the best lap, purple for the fastest in the race (or in the class). While you watch (a
  replay, or spectating) with the **Best** column off, the name of the driver holding the fastest
  lap is purple instead, so you still see who has it. Move mode's made-up race shows it the same
  way (there the 19th car, slowed in the pits, has the fastest lap)
- the last lap, coloured until that driver's next lap: purple for the fastest lap in the race
  (or in the class), green for the driver's own best, yellow when slower than their best. A
  purple lap turns green as soon as someone else goes faster, as the sector bars do. Instead
  of the last lap: in yellow, the time standing in the box in brackets (`(4.20s)`) once the car
  has stood; an orange **CUT** with the seconds
  left while TSU slows that driver for a shortcut; an orange **JUMP** for a false start; in
  orange too, **DNF** for a driver who retired (`/retire` in TSU's chat), **DSQ** for one TSU
  disqualified, and **AFK** for one slower than 10 km/h for over a minute, on the track or
  standing in the pits (gone as soon as they go faster than 10 km/h). DNF and DSQ are TSU's own marks on the car, not a guess.
Without the **Gap** column, a pit stop shows as before: **PIT** and the pit-lane time
(`PIT 23.4s`) in the best lap's place, the time standing in brackets in the last lap's. With only
one of **Best** and **Last** (and no **Gap**), that one column shows both times, as `23.4 (4.2)`
(or `PIT 23.4s` before the car has stood), so you never lose the stop whatever columns you show.
A heading row names the columns (**Driver**, **Ovr**, **Gap**, **Best**, **Last**). Your own
row is in the highlight colour. With more than 20 drivers it shows the leader and the
drivers around you. Every column keeps room for its widest entry, so a pit stop, a penalty
or a DNF never moves the others, and the box is only as wide as the columns you show. The
clan tag and overall place columns get room only when someone in the race has one: in a
race without clan tags the box ends right after its last column. If a driver with a tag
joins, the box widens once, to the right, and stays that wide until the next race, so it
never goes back and forth.
**Ctrl+Shift+S** switches it to its **narrow view**, with only the columns you ticked for that
(by default the place, the name and the gap), and back, at any time, also during a race: a
short list while you drive, the long one when you want to see more. One view goes over into the
other in a quarter of a second. It stays as you left it
the next time TurboHUD starts. A button of your controller can do the same
(**Controller button for the narrow view**, section 6).

**Overtake arrows.** When a driver's place changes, their position number turns over like a card
to a green arrow up (a place gained) or a red arrow down (a place lost), stays 3 seconds, then
turns back to the new number. Only the number's own box turns: the flag, the name and the
columns stay where they are. A pass shows once it has held a moment (the order the Standings
show), not while two cars are side by side; a driver joining or leaving gives no arrows. In the
Cockpit style the badge turns over, its back green or red with a white arrow. With colour-blind
friendly colours, sky blue up and orange down. **Nearby cars** turns the same arrows on the same drivers.
On by default: **Overtake arrows in the Standings and Nearby cars**, in the Standings' options in the full menu (section 4).

The **country flags** here and in **Nearby cars** are TSU's own pictures: at its start
TurboHUD reads them from your copy of the game (only reading) and keeps them, made small,
in its own folder. Where the game is not found, the system's emoji flags show (on Windows,
which has none, the country code). A driver who has crossed the finish line has a checkered flag in
place of their country's, in the Standings and Nearby cars alike (the **Flag** column turns both off).

**Gaps while hotlapping.** In a hotlapping event (qualifying too) the **Gap** column shows how far each driver's best lap is from the fastest lap
(of the class, in a race with classes): `+0.123`, nothing for the fastest or without a lap yet. When someone sets a faster lap, every gap
counts from that one at once. The **Leader** row shows yours, also with the **Gap** column off.
In a race the **Gap** column stays the gap to the car ahead. To see how far each best lap is from the fastest there too, tick **Best column as
the gap to the fastest lap** on the Standings' card (off at first): the fastest lap shows as it is, the others as `+0.500`.

**Sectors while hotlapping.** In a hotlapping event the **Sectors** column shows each driver's sectors as small bars, coloured as
in My laps: purple the fastest of all, green the driver's own best, yellow slower, grey still to come. It is the lap they are on
once its first sector is done, until then their lap before. It is off at first: tick **Sectors** in the Standings' options in
the full menu (section 6). In a race the column takes no room.

**Places won or lost.** The **Places +/-** column, just after the names, shows how far each driver has come since the grid: a green
arrow up and the number of places won, a red arrow down and the places lost, a dash for none; in a race with classes, their places in the class.
It is off at first, as it makes the box wider: tick **Places +/-** in the Standings' options in the full menu (section 6). It also shows
while you spectate or watch a replay, as long as TurboHUD saw the cars on the grid: TSU does not say who started where, so in a
race you join later the column stays away until the next one. A driver who came later or is out has none, and places are also won
when a car ahead drops back or leaves.

**Car classes (multi-class races).** Drivers name their class with their clan tag in TSU
(`[GT3]`, `[LMP]`, `[LMP2]` ...). With two or more classes in a race, the standings come by
class, a little apart, each below a thin line with its name in the class's colour (a lit row,
such as the driver you watch, stays clear of the line), numbered within the
class, with the class's fastest lap in purple, each driver's class after the name and the
overall place (`P7`) in an **Ovr** column. The **Class code** and **Overall place** columns can be
turned off under **Settings…**; the class lines still divide the list. A driver without a class tag
(or with a team's tag) gets the class most tagged drivers in the same car have; drivers in a
car no one tagged come last under **Other**. Classes need two different cars: when everyone
drives the same car, the tags name no classes.

**Which class is on top.** The race starts with the classes in a fixed order: prototypes, GT cars, formula cars, touring
cars, stock cars, rally cars, one-make cars, and in each the usual order, such as GT3 over GT4. That says little about how fast the
cars are in TSU, so once every class has driven 3 laps, a class whose fastest lap is clearly better (by 1% or more, about a
second on a 90-second lap) goes over the slower one. That happens once; then the order stays until the race is over. A class that sets no lap time is not
waited for beyond a driver's 6th lap, and goes below the others.

**Team events.** In an event with teams in TSU (a team battle such as capture the flag, a team race),
TSU's own teams take the place of classes, whatever the clan tags and options: the standings come by
team, each under a line with its name (Blue, Red, Yellow ...), in TSU's colour for it, the team's
first car on top, numbered within the team; a driver's clan tag shows in their team's colour. Nearby
cars and the names above the cars take the team colours too, the radar shows the other teams' cars
in theirs, and the leader on top of Nearby cars stays the race's. TSU has ten teams: Blue, Red, Yellow, Gray, Mauve,
White, Emerald, Black, Orange and Green. In a team battle the **Pts** column has each driver's points in the
battle, as TSU counts them (see **Team score** for the teams' own score); in a session of several events it has the
session's points instead, with the battle's in them.

In capture the flag a driver carrying a flag has it in place of their country's flag, in the colour of the team it was taken
from (needs the **Flag** column); the **Event columns** (section 3, Arena standings) say how many each driver has brought home.

**Arena events.** In King of the hill, Sumo, Tag, a deathmatch and the other arena events the drivers stand in TSU's own
order for that event, not by laps.

**Points (sessions of several events).** In a session with points (a cup), the standings get a **Pts**
column just after the names. As each driver crosses the finish line it shows their new session total and, in
brackets, what this event gave them: `55 (+25)`. As they come in, the total counts up from the old one in about
a second, and the `(+25)` lights up green, fading back to the row's colour over 3 seconds. The event's points come from the driver's place in the whole race
and the host's own points table for that event (a top 3, a top 10, or any other split); the fastest lap's bonus
counts only for a driver who scores. Once the event is over, TSU's own totals take over, which already hold its
points. The host can also give the table's points twice, three times or not at all; TurboHUD follows that.
In an arena event the column is live for everyone from the start, `47 (+19)`: what each driver would have if the event ended
now, from their place in it and what the host gives beside that: points for wrecks (in King of the hill also points
lost when wrecked), goals and assists, flags, surviving a Tag, and for the winning team. A driver can lose points: `18 (-2)`.
How TSU adds these up is not fully known yet, so they may be a little off while the event runs; at its end TSU's own totals take over.
The column only appears in such a session (or in a team battle, with the battle's points), and the **Points** column switch turns it off.

**Your place in the session.** With the **Session place** column ticked (off at first, as it makes the box wider) each driver also has a **Session** column in such a
session, live in races and arena events alike: the place in the session's points if this event ended now, and the places that wins (green arrow) or loses
(red arrow) them, `P3` with an arrow and `2`. The list stays in the order of the event itself. No arrows in the session's first event, nor once TSU has counted this one.
The places are the same as in the **Session points** section, equal points in TSU's own order.

**Car classes**, below the page list of the full menu, lists every class a tag can name, in its colour. The tags
that count are in `settings.json` as `class_tags` (change it while TurboHUD is closed).

### Car

**Vehicle status**
Health, tire wear, fuel and fuel to finish in one box, one row each in that order, at one text
size; health, tires and fuel each with its bar right under it. It shows only the rows the event has
(no Tires row without tire wear, no Health row without damage), from the top of the box, with no gap
for the others. Its box then shrinks to those rows (its top left corner and any width you added stay), so
in move mode the frame fits what is drawn; a section below it does not move up. Between races it keeps
its size; in move mode without a race the preview shows all four rows, and the box grows to them. Off at first: switch it on on the panel's **Racing** page and switch off the four separate sections it
stands for. It starts where the Fuel section is. A layout saved before Vehicle status came hides it.

**Fuel**
The fuel left in percent, how many laps it lasts at your recent use (`~6.2 laps`; from 100 laps on in
whole laps, `~123 laps`, here and in Tire wear and Fuel to finish), and how
much you saved (green) or burnt more (red) on this lap than usual. The bar below goes from
green through yellow to red, and turns red when the fuel does not last to the finish.
Your recent use, here and for the tires, is the average of your last five normal laps. The first lap, laps through the
pits and much slower laps (a spin) do not count, so the laps appear once you have driven one normal lap, and stay
after a pit stop.

**Fuel to finish**
Laps of fuel to spare (`Finish +1.4 laps`, green) or missing (`Finish -0.8 laps`, red) for
the end of the race: red means you have to pit for fuel. In a race against the clock the laps left come from your
lap times, counted in the same way, so it can be a lap out when time runs out close to the line. While you watch a
replay or spectate and the camera turns to another car, Fuel and Finish go by that car's own use over its last whole
laps (TurboHUD follows every car's fuel all race), and show `Finish -` until it has done one.

**Tire wear**
Tire life left in percent and the laps it lasts, with a bar. Only in events with tire wear.
The percent is TSU's own: it counts against how long the compound on your car lasts in this event.
During a tire change in the pits the percent and the bar fill up as the change goes, over the change time
the event is set to, and `change 4.5s` in place of the laps counts down the seconds left.

**Health**
Your car's health as the game counts it, with a bar. Yellow with "less downforce" when the
damage costs grip, red with "slowed" when it makes the car slower. Only in events with
damage.

**Pit stop**
Off at first: turn it on in move mode and drag it where there is room (it starts where the Fuel section is). It
comes up by itself as you enter the pit lane and goes 6 seconds after you leave it. At its left is your car from above:
the shape of the body it has in TSU, in plain silver, without your livery. Beside it, for what the event has:

- **Pit stop 14.2s**: your time in the pits, from entry to exit. Beside it, before your box, what a full stop **needs**;
  in the box, **ready in 7.6s**, until everything is done, then **ready** in green; on the way out, how long you
  **stopped**.
- **Fuel**: how full the tank is, with its bar, and the seconds until it is **full**.
- **Finish**: the laps of fuel to spare (green) or missing (red) at the finish. If some are missing, the seconds until
  the fuel is **enough**: you can leave then, without waiting for a full tank.
- **Tires**: the seconds left of the tire change, then **changed**.
- **Health**: the seconds until the car is **repaired**.
- In an event with two or three tire compounds, one line for each: its name and mark, and how many laps a new set
  lasts, until it is worn out, at the rate you wear your tires now (**-** until you have driven a normal lap). TSU
  wears every compound at the same rate; a harder one only lasts longer. Worn tires are slower well before that. The one you get is in colour, with
  **picked** beside it.

**To change the tire compound, steer left or right while you stand in your box.** That is TSU's own way, with your
normal steering; TurboHUD shows what you picked and changes nothing in the game. In a replay or while spectating
the box shows the stop of the car you watch. A car left standing in the pits for over a minute has no Pit stop box.

In the **Cockpit** and **Turbo** styles the Pit stop is a card round your car instead of rows (section 6, the HUD styles).

**Slipstream**
Driving close behind another car, you are in its slipstream (draft): less air resistance, so
more speed on the straights, but also less downforce, so less grip in the corners. The
section shows, with the bar below:

- **Draft 46%**: how strong the slipstream you are in is now, as a share of the most this
  event gives. It is strongest close behind a car and straight in line with it.
- **-12% downforce**: the grip that slipstream takes from you now (shown from 5%).
- **Nora Vest… drafts you 42%**, in the same big text: the car behind you in your
  slipstream (its name cut to 10 letters) and how strong your slipstream is for it; its colour
  goes from cyan to red the closer it gets. Nobody there, the line stays empty, so nothing
  in the section moves.
- Below, in small text: at the start of a race, the event's drafting settings, as the host
  set them, for example
  **Up to -10% drag, -80% downforce, 30 m, 20°**:
  - **-10% drag**: at its strongest, a slipstream takes up to 10% off your air resistance;
  - **-80% downforce**: and up to 80% off your downforce;
  - **30 m**: it reaches up to 30 m behind a car (in TSU's units, which are its metres);
  - **20°**: and up to 20° off the line straight behind that car: further to the side, you
    are out of it.
- Later in the race, instead: **Last lap 21% in a slipstream**, the share of your last lap
  you spent in one.

Only in events with drafting on.

**Speed and pedals**
Your speed in km/h or mph (yellow while you roll without throttle or brake), with throttle
and brake bars beside it: the brake on the left and the throttle on the right, as the pedals
are (in the Cockpit style, arcs inside the gear's ring instead). With **Gear and revs in the speed section**, the gear above it (R
only while reversing; white, gliding to red with the red rev lights) and rev lights below it. With **Steering in the
speed section**, a bar below all that shows your steering: its white marker sits in the middle
while you drive straight and swings left or right as far as you steer, to the end of the bar
at full lock, and goes back to the middle the moment you let go.

TSU itself moves throttle, brake and steering in steps of a third.
TurboHUD also reads your controller directly (on Windows an Xbox-style one or the Steam Controller
of 2026, on the Mac most controllers), so the bars follow its triggers and the marker its left stick smoothly; with the keyboard,
or a controller TurboHUD can't see, they move in TSU's steps.

### Race

**Pedal graph**
Your throttle and brake over the last 10 seconds, the newest at the right: the throttle a green line, the brake a red
dashed one, at the top when pressed all the way. It shows where you lift, how hard you brake and whether the two overlap.
Watching a replay or spectating, it is the driver's the camera follows, and starts again when the camera turns to another
one; in a paused replay it stands still. It is off at first: turn it on on the **Racing** page. **Tint** is the panel
behind it. The pedals are read as for **Speed and pedals**: from your controller
where TurboHUD sees it, else in TSU's steps of a third.

**Nearby cars**
The race leader on top (in a race of several classes, the leader of your class; none when that is you), then the car ahead of you and the car behind you on the track, with
you always in the same row, whatever lap each car is on. With **Nearby cars: only the leader
and the cars next to you** turned off (on its card in move mode), it
shows the 3 cars ahead and the 3 behind instead, and its box grows to their rows. Either way the box is
only as tall as the cars there are: with fewer cars behind it is shorter, and with fewer ahead (in the lead, say) the
rows over you stay empty, so yours does not move, with nothing drawn behind them. Each row has the place, the
flag, the name (up to 18 letters), **PIT** with its timers while in the pits (the name then
gives up letters to them and ends in "…"), the clan tag (in a race with classes: the class
and the place in it, `GT3 P7`, in the class's colour), the tire compound (with **Tire wear in
Nearby cars** on, its ring lit only as far round as the tires left; with **Fuel in Nearby cars** on, each car's
fuel left as a thin bar just after it, exactly as the Standings' **Fuel** column), and the live gap to
you (or `+1 L` for a lap). A name in orange is a lap or more ahead of you in the race (let it
by), in blue a lap or more behind. **DNF**, **DSQ** and **AFK** show in the gap's place, as in
the standings. Spectating, it shows the gaps to the car the camera follows (to the leader while
TurboHUD cannot tell which car that is). In the layouts TurboHUD comes with, its text is as large as the
standings' or a little smaller (never below 10 px); to make it larger in your own layout, set
its **Size px** in move mode, or drag a corner of it.

**Session points**
Off at first: turn it on on the **Racing** page or on **Teams & Arena** (the same section, on both pages; it starts where Nearby cars is). In a session of
several events with points (a cup, an event series the host set up), it shows where you stand if the event
running ended now: the points leader, the driver just above you, you, and the driver just below. Each row has the
place, the flag, the name, the points so far plus this event's in green (`+12`), the total, and the points between
that driver and you (`+10`: they have 10 more). This event's points come from your place in the race, or in an arena event
(King of the hill, Sumo ...) from TSU's own order for it and what else it gives (see **Points** under **Standings**), and the
host's own points table, which can give points to the top 3 only, the top 10, or any other way, and can change
from one event to the next; the fastest lap's bonus counts only for a driver who scores. Once an event is over,
TSU adds its points to the totals and the green part goes. Spectating, it shows the first four. With **Every driver in Session
points** on (off at first, on its card) it lists every driver, up to 20, and its box is as tall as they need. It stays empty
in a single race, a hotlap and a replay. TurboHUD only reads these standings while the section is on.

**Track map**
The track from above, with you as a white ring (always on top, ringed in yellow when you
caused a yellow flag), the race leader in gold, the next car ahead in red and the next car
behind in green; when you pass a car, the next one ahead takes the red dot. Small bluish
dots are backmarkers between you and the car ahead. **Other cars on the track map** adds
everyone else as faint grey dots. Cars in a yellow flag are ringed in yellow and their
sector's road turns yellow.
The map is learnt from where the cars drive: on a track new to TurboHUD it grows during the
first lap and is complete once a car has driven a whole clean lap (not through the grass
with all four wheels, not standing or going backwards). TurboHUD compares three clean laps
and keeps the one nearest the others, so a shortcut is not learnt unless most cars take it.
On a track that teleports the cars, the road has a gap between the two places.
The map is saved and shows at once the next time. If it was learnt wrong, use **Relearn
this track's map**. Only in races and special events, not in the arena modes. Its **Tint**
in move mode turns its dark square on (the default) or off, and its **Tint %** sets how
see-through that square is, in every HUD style; the road and the cars stay as they are. It is
square: size it at a corner.

**Lap line**
The lap as a straight line from **Start** to **Finish**, each car a dot with its place in the race where it is on the lap:
you larger in the **Highlight** colour (yellow at first), the leader purple, a car a lap or more behind you blue, the others
white. A car in the pits is faint; one that has finished or is out leaves the line. Before the start the cars stand at
**Start**. It needs no learnt track, so it is there from the first lap, also while you watch a replay or spectate; in the
arena modes, which have no lap, it stays empty. It is off at first: turn it on on the **Racing** page. Drag its right
edge to make it longer: the cars spread out and keep their size. **Tint** is the panel behind it.

**Team score**
(Its colours and places here are Classic's; each HUD style draws it its own way. In Turbo a row of cells fills up with the round wins it
takes.)
In capture the flag, each team's score in TSU's colour for it. With two teams, each team's name on its colour at either
end and the scores between them, with **First to 8** (the round wins that take the battle) and the round under way;
under each team its flags: **at base**, or in yellow how many of them the other team carries (**2 taken**). With three
teams or more, a strip of the teams in TSU's order (BLU, RED, YEL ...), each with its score and, in yellow, a flag and
how many of its drivers carry one. Your own team (in a replay the watched driver's) has a white line under its name,
or with more teams a lighter box. It shows only in a team battle and stays empty in every other event; it is off at
first: turn it on on the panel's **Teams & Arena** page. It always has its own dark box.

Under its middle is the time left in the battle, yellow in the last 30 seconds; **EXTRA** and yellow in extra time. With
three teams or more it is at the top of the strip.

**Flag alerts**
In capture the flag, a banner for 4 seconds with what happened to a flag and by whom: **Your flag is taken - name**, **Red flag is
taken**, **Red flag is dropped** (its carrier lost it), **Your team captures the flag** or **Red captures the flag**. While you watch (a
replay or spectating) no flag is yours: the teams are named. Two alerts close together come one after the other. With three
teams or more TSU does not say whose flag it is: **A flag is taken**. A flag already carried when TurboHUD looks first, or as a
replay jumps, is not told. It is off at first: turn it on on the panel's **Teams & Arena** page; it starts at the top in the
middle, under the Team score.

**Flag feed**
In capture the flag, the last five things that happened to a flag, the newest on top: the flag in its team's colour, the driver in theirs,
what they did and when (the race clock): `Sofia took your flag  4:12`, **dropped**, or **captured** (brought home). While you watch no flag is
yours: the teams are named. With three teams or more it says **a flag**, as TSU does not tell whose. It is empty until the first move, starts
afresh with each event, and goes back with a replay you wind back. TurboHUD cannot tell who brings a lost flag back to its base, as TSU does not say. It is
off at first: turn it on on the panel's **Teams & Arena** page.

**Teams**
In a team event (Soccer, Capture the flag ...): who plays with whom. Each team's players stand under its name, colour and score (where the
event keeps one), always in the same order (in Soccer as on the Soccer score), your own row lit. In Soccer a small ball marks each goal a player scored, in Capture the flag a
flag each one brought home (from four on one sign and the number). **Layout** on its card has the teams **Side by side** or **One under
another**; it changes the shape of the box, so each saved layout keeps its own, and a box you drag taller than wide has them one under another
too. More than two teams side by side stand in a grid. With many players make the box larger, or their names get small. Each HUD style
draws it its own way. Off at first.

**Arena watched driver**
The **Watched driver** of arena events (Soccer, Sumo, King of the hill ...), on the **Teams & Arena** page: while you watch, only the
name of the driver the camera follows, in the look of its HUD style. Its place, style, font and options (**Show the watched driver at
once**, **Keep the watched driver shown**) are its own. The first time it is a copy of your Watched driver, in every saved layout too.

**Arena standings**
The **Standings** of arena events (Soccer, Sumo, King of the hill, Capture the flag, a deathmatch ...): the same list with the
same columns and options, set up on its own. An arena event is not run by laps, so this one has no **Lap**, **Gap**, **Best** and **Last** columns and no **Leader
row** (nor their options), and its heading names the event and the time left (**SOCCER**, **7:14 LEFT**) without the lap. In an arena event TurboHUD shows this one, in every other event the **Standings**,
never both, so they may be at the same place. Its place, size, style, font, colours, columns, **Narrow view** and options are
its own: a change to one never changes the other. The first time, it is a copy of your Standings, in every saved layout too.
In place of the laps it has the **Event columns**, which change by themselves with the event:

| Event | Columns |
|---|---|
| Soccer | **Goals**, **Assists** |
| Deathmatch, also in teams | **Health** (with damage on; OUT once out for good), **Wrecks**, **Hits** |
| King of the hill | **On hill** (the time on it, green for who is on it now), **Wrecks** |
| Tag | **Tagged** (how many others), **State**: **IT** in orange, or free |
| Sumo | **Wrecks** (cars pushed out), **Out** (how long they lasted, or in) |
| Capture the flag | **Flags** (brought home), **Wrecks** |
| Infiltration | **Infiltr.** (infiltrations), **Wrecks** |
| Collector | **Items**, **Time** |

In a deathmatch and a Sumo the name of a driver out for good is dimmed. The **Narrow view** has only the first of them (in a
deathmatch the wrecks). They are about a second behind the event's own section at the most. One tick on the card, **Event columns**, turns them off.

In move mode the one of the open page shows: **Racing** the Standings, **Teams & Arena** this one; move mode opened during an
event begins on the page of that event. **Ctrl+Shift+S**, the controller button and `TurboHUD --standings` switch the narrow view
of the one for the event you are in. Where an option also reaches the names above the cars and Nearby cars (team colours,
overtake arrows, classes), an arena event takes it from here.

**King of the hill**
In a King of the hill event: at the top the time left; under it who is on the hill now (**+2**: two more cars are on it
too), or **Hill free**, and, on a track with several hills, how long until the hill moves. Below, every driver in
TSU's order with their time on the hill in seconds; those on it now are yellow with a yellow bar at the left. Your own row (in a replay
the watched driver's) has a lighter band. In an event with teams each driver has their team's colour, and the last line adds up the
times of each team's drivers. The box follows the number of drivers as the Sumo's does: its width sets the size of the text. It shows only in this event and
is off at first: turn it on on the panel's **Teams & Arena** page. It always has its own dark box.

**Sumo**
In a Sumo event: at the top how many are still in (**SUMO: 14 OF 20 LEFT**) and the time left. Under it who went out last and
who pushed them out, yellow for 4 seconds: **Max Power out**, **by Sunny Rider**; no name after it means they fell by themselves, or
TurboHUD cannot tell. It also calls out **You're out: 4th**, **Last two!**, **You win!** (or who wins) and **Time is up** with how many are still in.
Below, every driver in TSU's order: those still in with how many others they pushed out (**2 wrecks**), then in grey
those who are out, with how many seconds they lasted. Your own row (in a recording the watched driver's) has a lighter band.
With teams, the last line has how many of each are still in. The box is always as tall as all the drivers need: make it wider for
larger text, narrower for smaller; its height follows by itself. Where the screen ends first, the text gets smaller. It shows only in this event and is off at first: turn it on on the panel's **Teams & Arena** page.

**Deathmatch**
In a deathmatch, with teams or without: at the top how many are still in (**DEATHMATCH: 7 OF 19 LEFT**, with teams **TEAM DM**), the
round (**ROUND 2**) or **EXTRA TIME**, and the time left. Under it who was wrecked last and by whom, yellow for 4 seconds: **Max Power
wrecked**, **by Sunny Rider**; no name after it means nobody did it, or TurboHUD cannot tell. It also calls out **You're wrecked**,
**You're out: 4th**, **Last two!**, **You win!** (or who wins, with teams also the round) and **Time is up**.
Below, every driver in TSU's order, each with a health bar (green, then yellow and red when low) and how many others they
wrecked (**2 wrecks**). Those out are grey, with how many seconds they lasted; where the event lets wrecked cars come back, such a
car is grey and says **wrecked** until it is back. Your own row (in a recording the watched driver's) has a lighter band. With teams
each driver has their team's colour, and the last line has each team's drivers still in, its rounds won in a battle of several rounds
(**2 (3 in)**: two won, three in), or its wrecks where cars come back in a single round. The box follows the number of
drivers as the Sumo's does: its width sets the size of the text. It shows only in this event and is off at first: turn it on on the
panel's **Teams & Arena** page. The rockets have sections of their own (**Rockets**).

**Tag**
In a Tag event: at the top how many are still free (**TAG: 9 OF 20 FREE**), or, where the tag is passed on, how many are it
(**TAG: 5 IT**), and the time left. Under it who was tagged last and by whom, yellow for 4 seconds: **Max Power is it**, **by Penny
Pitstop**; no name after it means nobody did it (a wreck), or TurboHUD cannot tell. It also calls out **You're it!** (where the tag is
passed on, for as long as you are), **You're the last one free!**, **Everyone is it** and **Time is up** with how many are still free.
Below, every driver in TSU's order; those who are it are yellow. Where the tag spreads, they have how many others they
tagged (**it, tagged 2**), where it is passed on, for how long they have been it (**it 12 s**). Your own row (in a recording the watched
driver's) has a lighter band. With teams each driver has their team's colour, and the last line has how many of each team are
free. The box follows the number of drivers as the Sumo's does: its width sets the size of the text. It shows only in this event
and is off at first: turn it on on the panel's **Teams & Arena** page.

**Soccer score**
(Described as in Classic; each HUD style draws it its own way. In Turbo a row of cells fills up with the goals it takes to win.)
In a Soccer match: each team's name on its colour with its goals, and between them the time left and how many goals win the match
(**First to 5**), or **Extra time** while that runs. The teams stand on the same sides as on the **Pitch map** (at the left the one at its left or
bottom), as TSU's Soccer camera (key 0) shows them. Your own team (in a replay the watched driver's) has a white line under its
name. Below, under each team, its last three goals: the minute, who scored and, smaller in brackets, whose assist it was; **Own
goal** where the other team's driver put it in. For six seconds after a goal this part takes the colour of the team that scored
and says **GOAL!** with the scorer, how fast the ball went in (km/h, or mph with **Speed in mph**) and the assist, or **OWN GOAL!**. A driver's
third goal of the match (and the sixth) says **HAT-TRICK!** instead. As extra time begins it says **EXTRA TIME!  Next goal wins** in yellow, also for six seconds.
Three more calls stay for three seconds each: **KICKOFF!** in yellow the moment the cars may drive, at the start and after each goal (never
before it: TSU's wait differs each time); **SAVE!** in the team's colour, with the driver who stopped a shot of the other team that was
going in and how fast it was; and **CLEARED!** with the driver who got the ball far away from their own goal while the other team was near.
TurboHUD tells saves and clears from the ball and the cars, as TSU does not count them, so it can miss one; only with one ball. The speed is
left out where it could not be read. TSU keeps only how many goals each driver has, so goals
from before TurboHUD saw the match, and those skipped in a replay, are in the score but not in the list. Make its box taller to see more
goals, wider for longer names, or drag a corner to make all of it larger. It shows only in this event and is off at first:
turn it on on the panel's **Teams & Arena** page. It always has its own dark box.

**Arena map**
In an arena event but Soccer (which has the **Pitch map**): the arena from above, with every car as an arrow in its team's colour, yours (in a
replay the watched driver's) with a yellow edge. In capture the flag, whoever carries a flag has it beside them, in the colour of the team whose
flag it is. TurboHUD learns the floor from where the cars drive, so in a new arena the map grows during the first minutes; it is kept for
the next event there. Where no car has been is not on it, and floors over each other show as one. **Relearn map** in the full menu
forgets the arena you are in. It is off at first: turn it on on the panel's **Teams & Arena** page.

**Pitch map**
In a Soccer match: the whole stadium from above, with every car and the ball. Each stadium is drawn from its own walls, lines and
goals, so a custom one looks as it is; one without lines gets the usual ones of a football pitch. The cars are arrows in their team's
colour that point where they drive, yours (in a replay the watched driver's) with a yellow edge (a white one in the Yellow team). The goals have the colours of the teams picked for the match too. The goals are on the sides TSU's
Soccer camera (key 0) shows them, whichever team you are in and whichever camera you use: the goal at its left is at the left of a lying map and at the bottom of an upright one. The map keeps
that side all match. The ball is drawn larger the higher it is, with its shadow on the ground below it. **Look**, on its card, has three:
- **Grass**: like a real pitch, without a box behind it. **Tint %** changes only the green: at 0 the lines, the goals, the cars and the ball are left.
- **Dark**: a dark box, the ends in the teams' colours.
- **Lines only**: just the lines, the cars and the ball over the game, without a box.

**Direction**, below it, turns the map: **Upright**, or **Lying**, in any look. It turns the section's box, so each layout keeps
its own; dragging the box wider than it is tall does the same. Walls and ramps made from TSU's ready-made models are not drawn: how large they are is not in the level.
While a car or the ball is under the map in the game it turns nearly transparent, so it hides no play (**Soccer: sections see-through
over the play**, section 6).
It shows only in this event and is off at first: turn it on on the panel's **Teams & Arena** page.

**Pitch close-up**
In a Soccer match: the pitch around your car, turning with it, so ahead is always up. While the ball is off it, a small ball at its edge
shows where it is and how far; a bar in the other team's colour does the same for the goal you shoot at. It can be on together with the
Pitch map, and is off at first too: turn it on on the panel's **Teams & Arena** page. While spectating it shows the driver you watch.

**Rockets panel**, **Rockets dial**, **Rockets rack**, **Rockets bar**
In any event with boosters or missiles, a race too: what they do, when you can boost or shoot next, and how many you have left. All
four show the same in another look; each has its own switch, place and size, so turn on the one you like or combine them:
- **Rockets panel**: each kind with its sign, its name and how many are left, and a wide bar that fills as the next one loads, with the
  seconds left or **READY** in it. **Look**, on its card, has three: **Lines** (a line for each kind), **Tiles** (a tile for each, side
  by side) and **Compact** (the kind you have selected large, the others small beside it).
- **Rockets dial**: a ring that fills, with the sign of what goes next and the seconds left in it; small enough to stand beside the speed.
- **Rockets rack**: a rocket for each one left, the next one filling up; the faint ones are used.
- **Rockets bar**: a thin bar without a box, to stand close to your car, the sign at its left.

The signs, the same in all four:
- Blue is for your own car: a rocket with a flame behind it is **BOOST** (it pushes you on), one with an arrow up **JUMP** (it lifts you);
  with both it does both.
- Orange is to shoot: a rocket with a red burst is **DAMAGE** (a hit costs health), one with waves **PUSH** (a hit only pushes). A
  missile that flies backwards points the other way, and its name says **REAR**. **MISSILE** alone: TurboHUD could not read what it does.
- Where the event has more than one kind, the one you have selected in TSU has a frame round it.

Green is ready, yellow loading, red with **EMPTY** none left; the infinity sign means the event sets no limit. TSU loads boosters and
missiles together, so there is one time for all. Front and rear missiles are one supply. After a goal in Soccer the wait is longer than a
usual load: the bar stays empty at first while the seconds count down. In a replay and while spectating they show the watched driver's.
They are off at first: turn them on on the panel's **Teams & Arena** page. With them off too, a line at the top of the screen says what
an event has as it begins (**Boosters and missiles as an event begins**, on the **General** page).

**Crosshair**
In an event with missiles to shoot: a mark to aim by, in the middle of the screen at first. Drag it to where your missiles go, or set it
on its card with **Centre** (↔ across, ↕ down) and **X** and **Y**. A second, moving mark can show where your car points (below). Its size is that
of its box (**W** and **H**). On its card too:
- **Shape**: Gap and dot, Dot, Cross, Cross with a gap, T shape, Circle, Circle and dot, Circle and cross, Corner brackets, Chevron,
  Diamond or Four dots.
- **Colour**: white or one of ten others. A thin dark edge round it makes it show on snow and sand too.
- **Opacity**: from 10 % (hardly there) to 100 % (solid).
- **Line**: how thick its lines are, 1 to 12 px.
- **Always**: ticked, it shows in every event; else only in one with missiles.
- **Moving**: off by default, on Windows and the Mac. A second mark, as in a fighter jet, that shows where your car's nose points: it goes
  left and right as you turn, up and down over a jump or a slope. Where that is outside TSU's picture it waits at the edge; it is gone while
  the camera looks at your car's front. It shows once the HUD is locked and TSU is in front, not in move mode. While you watch, it is the watched
  driver's. From the driver's seat it hardly moves, as the camera turns with the car. It says where the nose points, not whether you will hit.
- **Its shape** and **Its colour**: the moving mark's own; the size, the opacity and the thickness are those of the mark that stays.
- **Distance**: how far ahead of your car the moving mark aims, 10 to 300 m (60 at first): about as far as the cars you shoot at. The camera is above
  the car, so a nearer one is lower in the picture.
- **Line to it**: a thin line from the one mark to the other. Off by default.

Each layout keeps its own. It may lie over other sections: the Simple menu does not move them apart. It is off at first: turn it on on the
panel's **Teams & Arena** page, under Rockets, or in the Simple menu under Arena events.

**Images of your own**
Up to 8 PNG pictures in each layout, for example a background for a part of the HUD or a logo. They show in every event. On the panel's
**Images** page:
- **Add image…** copies the PNG file you choose into the images folder and shows it in the middle of the screen, at most half the
  screen wide and high. Drag it, size it at an edge or a corner, group it or undo it as any section. See-through parts of the file stay see-through.
  On the Mac the file window lists your usual folders and every connected drive at its left, also a network drive (a NAS): connect
  that in the Finder first.
- **Show from folder…** lists the PNG files that are in the images folder already: pick one and it shows in this layout. Greyed out while
  the folder has none.
- **Images folder…** opens that folder, `customization/images`. On Windows move mode stays open behind the folder and comes back on top when you
  click TurboHUD or the game, or close the folder; on the Mac and Linux move mode ends. A PNG file you put there yourself is in
  **Show from folder…** when you come back to move mode; it does not show by itself.

Your images are listed there by their files' names. Click one for its card:
- **File**: which file of the images folder it shows. "(missing)" after a name: the file is no longer there. In move mode the
  image says so too; locked, nothing shows.
- **Where**: **In front** of the sections, or **Behind the sections**, as a background. A section's own dark box covers what is behind it:
  lower **Tint strength** (the **Look** page) or that section's **Tint %** to see more of the image.
- **Opacity**: from 5 % (hardly there) to 100 % (as the file is).
- **Keep shape**: ticked, the image is as large as its box allows, in its own shape; not ticked, it is stretched to the whole box.
- **Remove**: takes it out of this layout. The file stays in the folder; **Undo** brings the image back.

**Delete images…** deletes files you no longer need: tick them in the list, which says for each which layouts use it. **Tick unused** ticks
those no layout uses. They go to the Recycle Bin (the Mac and Linux: the Trash) and are taken out of the layouts that show them. **Undo** puts them
back into the layouts, but not the files: restore those from the bin.

Each layout keeps its own images. The Simple menu does not move the sections off them. On Linux an image behind the sections depends
on the desktop: with some it may come in front.

**Radar**
The cars around you, seen from above, so you know where they are without looking round:
your car in the middle (white, in Turbo yellow), heading up; what is above the middle line is ahead of you, below it
behind. The cars are drawn at their real size, so cars that touch on the radar touch in the
game. On Windows each car is shown exactly where TSU draws it, read 60 times a second, and pointing the way its nose
points; a car touching yours gets an **orange outline**, which stays for a moment so a short bump is seen. It shows up to five or six car lengths ahead and behind, and zooms in on the car closest to you
(down to about three and a half car lengths), so the room between you and it is easy to see. It
stays there as long as that car is the closest, whatever comes and goes further away: a car
further behind shows as an arrow at the bottom edge. It zooms out quickly and in slowly, never
in one jump.

It appears only when a car is close: faintly once one is within half a second behind or
ahead of you, fully once it is alongside or within a tenth of a second, and it fades away
again shortly after the last one has gone. Standing (on the grid) it stays away. How soon it
appears is set under **Settings…** (**Shows a car within:**, 0.5 s by default).

What you see on it:

| On the radar | Means |
|---|---|
| White car in the middle (yellow in Turbo) | You |
| **Red** car | Right beside you, or less than 0.1 s behind: no room there |
| **Yellow** car | Closing in, within the time set (0.5 s by default) |
| **Grey** car | Near but no danger: far to the side (another part of the track) or further off |
| Car filled in a **class colour** (blue, green, purple or pink) | In a race with classes, a car of another class than yours; red or yellow round it when it is close, as above |
| **Cyan cone** behind a car ahead | Its slipstream, as far and as wide as the event has it; brighter while you are in it |
| **Cyan outline** round a car ahead | The car whose slipstream you are in now |
| **Orange outline** round a car | It touches your car now, or did a moment ago (Windows) |
| **Small flag** at a car, or over an arrow | In capture the flag: that driver carries a flag, in the colour of the team whose flag it is (white with three teams or more, as TSU does not say whose) |
| **Arrow** at the bottom edge | A car behind you that is further away than the radar shows: coloured as a car would be, fainter the further off it is. A car ahead beyond the radar is not shown |
| **Lit sector** (Turbo) or **band** (Cockpit) to your left or right | The nearest car on that side: **red** while it is alongside, **yellow** while it is just ahead or behind (below) |

**When a side lights up (Turbo and Cockpit).** Turbo lights the sector of its round face on the side the car is on;
Cockpit draws a band across to the middle line. Both follow the same rules, on each side for the nearest car there:
- **Red**: the car is alongside, some part of it level with some part of yours. Turning in now means contact.
- **Yellow**: it is just ahead or just behind, with less than about half a car length between its one end and your
  other. A moment more and it is alongside.
- **Nothing**: the car is in line with you (ahead or right behind, less than about a car's width to the side), further
  ahead or behind than that, or more than 8 m to the side. It still shows as a car on the radar.

Once lit, a side stays lit until the car is about a car length clear of yours, and 0.4 seconds more, so it does not
blink. The car it is lit for is drawn white, as the colour is on the side now (a car of another class keeps its class
colour).

The cones can be turned off with **Slipstream cones on the radar**, and Cockpit's face, lines and bands with
**Cockpit radar: bands and lines**. By default the radar
shows only in the cockpit cameras; **Every camera** on its
card shows it in the views from outside the car too. In move
mode the preview shows each of these at once.

**Blue flag**
A blue card that fades in when a car about to lap you is within 2 seconds behind (faint at
2 s, fully visible from 0.5 s), and goes once it has passed. It shows who is coming: the car's
place in the race (**P1**) and the driver's name below it. With more than one car coming, it names
the nearest. In a box too low for two rows both stand in one. It never shows in an event where
the cars cannot touch (TSU's contact rules **Ghost Mode** and **Equal Ghosts**). How soon it shows is set under
**Settings…**.

**Yellow flag**
A yellow box when a car (yours too) has an incident in your sector or the next one, as
marshals show it: all four wheels off the tarmac, slow, stopped, spun (going backwards),
driving the wrong way (once the map has learnt the track), wrecked, or put back on the
track. It says **YELLOW - Sector 3** and lists each car with its sector and what happened.
It goes 3 seconds after the car is back on the track and up to speed; not for cars in the
pits. When a car stopped on the tarmac, or one going the wrong way, is up to 5 seconds
ahead of you on the road, it says **CAR STOPPED AHEAD** or **WRONG WAY AHEAD** instead.
Placed where the blue flag is, only the yellow box shows while both are out; with **Blue frame on
the yellow flag** (on the Yellow flag's card, off by default) it gets a thick blue frame then.
Placed apart, each shows in its own spot. Only your own HUD warns: nothing changes for anyone else.
Arena events have no yellow flags.

**Penalties**
An orange box: **SHORTCUT** with the seconds left while TSU slows you for taking a
shortcut (on tracks whose maker defined shortcuts), and **JUMP START** while TSU holds you
for a false start (throttle on the red lights) and 1.5 s more. Along its bottom a thin dark bar
shows how much of the shortcut penalty is left, draining as it runs out. Broadcast, Cockpit and
Broadcast Pro draw it their own way (see **HUD style** in the settings).

**Race leader**
One section, three banners, never a choice between them: it turns from one to the other by itself.
A grey banner, as on F1's TV graphics: **New Race Leader - name** when
another driver takes the lead and keeps it for 5 seconds (so a lead that changes hands and
back, or a moment's shuffle in the order, shows nothing; none when you take the lead yourself
while driving), **Final Lap - name** with the leader's name as the final lap begins, and **Race Winner - name**, your own win too, on a black
banner with a waving checkered flag at its right end as soon as the winner crosses the line. The
text is always in the middle of the banner (of the room before the flag on the winner's). In move
mode, **Preview winner** (the **🏁** button in the Race leader's options on the panel's **Racing** page) switches the banner
shown between a new leader's and the winner's, to see both while placing it; it changes nothing in a race. Each fades in, stays and fades out, 6
seconds in all, each fade taking two thirds of a second. Not at the start (the leader off the grid is no change), nor in hotlapping or
the arena modes; spectating, it shows too. Between banners nothing of it is drawn. Switch it off
on the panel's **Racing** page if you do not want it; switched on again, it starts from the leader at that moment.

The final lap begins as the leader starts the last of the race's laps or, in a timed race, the moment the time runs
out: every car finishes the lap it is on, and that was its last. **Final lap in the race leader banner** (on the Race
leader's card, on by default) turns that banner off by itself. A race of one lap has none.

**Fastest lap**
A banner when a driver beats the fastest lap of the race so far: **Fastest Lap - name** and the
time in the fastest lap's purple. It fades in, stays and fades out, 6 seconds in all. The first
laps of the race are no news (every first lap is the fastest so far), nor is a fastest lap set
before TurboHUD was looking (started or switched on mid-race): only a lap that beats one already known
shows. In a multi-class race each class has its own, with the class in the title (**Fastest Lap SBF - name**); two at the same
moment show one after the other. In a race or a hotlapping session, also while watching or spectating; not in the arena
modes. In the **Broadcast** style it is the TV pill: **FASTEST LAP** in a purple block, then the
driver and the time in the middle of the rest of the pill (as in every Cockpit banner after its title box), its box
exactly as large as the pill; in **Broadcast Pro** FASTEST LAP is on a dark slab outlined in purple; the
other styles draw it as their other banners, with a purple accent. It starts in the middle, below the
Battle banner. Switch it off on the panel's **Racing** page if you do not want it.

### While watching

**Battle**
The first part of a Race Director mode: only while you watch, in a replay or spectating, never
while you drive. On a banner shaded from grey to black, in two rows: **Battle for P3**, and the two
drivers, **name vs name**, the car ahead first. In a race of several classes, where both cars (or the whole
group) are in the same class, the title gives the place in that class and then the place overall, in turn: **Battle
for P1 in GT3** for 4 seconds, **Battle for P9 overall** for 2, and so on (**in class** for drivers whose tag
names no class); cars of two classes fighting keep the place overall. It shows when a car
is within 1 second of the car ahead and has gained at least 0.1 s on it over the last 3 seconds, or
sits within 0.4 s of it, and stays so for 2 seconds (a gap that flickers for a moment shows nothing).
Three cars or more in a row, each within 1 second of the car ahead, are a group instead: **Battle
for P5**, **Group around name** (the group's first driver) and the drivers behind it (three names,
then "+2" for more). One battle at a time, the one for the highest place; each fades in, stays and
fades out, 6 seconds in all (each fade a second), and the same two cars (or a group with the same first driver) not again
for a minute. Nothing in the opening lap, while the cars are still close from the start, nor for
cars in the pits, finished or out of the race, nor in hotlapping or the arena modes. Where it
starts depends on the layout for your screen; in move mode, place it like any section.

In the **Broadcast** and **Broadcast Pro** styles a battle of two cars is live: the banner stays for as long as
they fight, with the gap between them on a box between the names (gold, red under 0.3 s). When the car behind
passes, it says **Overtake for P3** (in purple), the passer first and its lead on a green box, and fades away once
the passer is 0.5 s ahead. With no pass it fades away when the gap opens past 1 second. A group is told as above.

**Watched driver**
The Race Director mode's second part: only while you watch, in a replay or spectating an online
race, never while you drive. Each time the camera turns to another driver, the Battle's grey-to-black banner names them in two rows:
**Watching** in gold, and the driver with their place, **P3 name**. In arena events the **Arena watched driver** shows instead.
The camera must stay on a driver for 1 second first, so flicking through the drivers names only
the one you stop at. It fades in, stays and fades out, 6 seconds in all; a driver you turn to while
it shows takes its place at once. With **Show the watched driver at once** (the Watched driver's card) it
names the driver at once instead, without the second's wait or the fade in, then shows 5 seconds and
fades out. With **Keep the watched driver shown** (the Watched driver's card, on by default) the banner stays
for as long as the camera follows that driver, so their name is always on screen even with the
Standings off (when streaming, say), and fades out only when the camera turns away; turned back to
them before the fade ends, it comes back up. The same driver is not named again until the camera has turned
away from them; rewound, the replay names the driver again. Spectating, it shows only where
TurboHUD can tell which car TSU's spectator camera follows. Where it starts depends on the
layout for your screen; in move mode, place it like any section.

### Other

**Clock**
Your computer's clock.

**Time since start**
"TurboHUD - time since start": how long TurboHUD has been running. It shows, instead of the
race sections, only on a system TurboHUD cannot read TSU on; on Windows, the Mac and Linux
you do not see it.


## 4. Move mode and the panel

Press **Ctrl+Shift+L** (Windows, Mac, Hyprland), choose **Move mode** in the icon's menu, or
on other Linux desktops run `TurboHUD --toggle`. Every section gets a blue tint, a faint **grid** on the
screen most of them are on helps line them up (a line every 20 px, a stronger one every 100 px, the screen's
middle in yellow; **Move mode grid** in the settings or the icon's Options turns it off), and the panel opens.
On the design screen (section 4, **Design**) the grid covers only the frame of the size you design for, its
lines counted in that size's pixels and drawn to the frame's scale, its yellow line through the frame's middle.

Outside a race, every section shows a **preview**: one moment of a made-up race at Laguna
Seca, 15 laps or 21 minutes, lap 10 with 20 drivers and you in 6th, just as the leader begins
lap 11. You see each section as it looks in a race while you place it, with everything it can
show, so the room it keeps is filled: pit times, a car in the pits, a shortcut penalty (CUT), a
car out of the race (DNF), a yellow flag. With **Classes in the standings** on it is a race of
two classes (GT3 and GT4), with the overall places. Its lap times and gaps come from a real
race there; the names are made up. It follows your options (columns, clan tags, classes,
sector bars, gear, km/h or mph). In a race, the sections show the race instead.

A name too long for its room ends in "…": in **Nearby cars** a car's pit times take their room
from its name while they show, and no name ever runs into the next column.

### The first start: setup and tutorial
The first start opens with three questions, each answered by its picture:
1. **What do you do in TSU?** **Race**, **Watch** (recordings and spectating), **Arena events**: tick all that apply. Each gets a layout,
   which loads by itself; one you leave unticked gets a small one.
2. **Which look do you like?** One of the six HUD styles, for everything.
3. **How much do you want to see?** **Essential**, **Standard** or **Everything**: 7, 14 or 16 sections in a race.

**Show my HUD** makes the layouts; **Back** goes to the question before; **Skip the setup** keeps the layouts TurboHUD comes with. If you
quit or lock before you have answered, the questions come again the next time.

Then a short **tutorial**: a line above the Simple menu says what to do, and goes on once you have done it.
1. Drag a section on the screen (or nudge it with the arrow keys).
2. Switch a section on or off, or pick another look.
3. Press **Lock HUD**. Over the game a line then says how the menu comes back: **Ctrl+Shift+L**. Press it, and **Done** ends the tutorial.

**Skip the tutorial** ends it at any time. **Setup…** and **Tutorial** in the Simple menu bring them back. **Setup…** makes the layouts for
races, watching and arena events anew, so your own changes to those three are gone; **Undo** right after it brings them back, and **Cancel**
leaves all as it was. Your other layouts stay as they are.

### The Simple menu
New players start with the **Simple menu**: only the sections, the look and the size. **All options** in its title bar opens
the full menu described below, and **Simple menu** there goes back; TurboHUD remembers which one you use. Whoever had
TurboHUD before it stays in the full menu. Both set the same HUD. **Settings…** in the icon's menu always opens the full one.
- **Show in**: **Races**, **Watching** (recordings and spectating) or **Arena events**. Each has its own layout, the one that
  loads by itself for a race, for watching a race and for all arena events, and the switches, look and size below are that layout's.
- **The switches** turn a section on or off, each with a few words on what it shows. A section you turn on goes to the nearest free
  spot (**Nearby cars** to the left of the speedometer), a little smaller if there is hardly any room; with no room at all it stays off and the menu says so. Click a section's
  name to mark it on the screen; **All options** then opens with its options. Anything else that is on in the layout is listed too.
- **Look in races** (or while watching, in arena events): one of the six HUD styles, by its picture. Your sections stay as they are and only move apart, or get a little
  smaller, where the new look needs more room.
- **Size in races** (the same): **Smaller** and **Larger** make every section a step smaller or larger, as far as they all have room.
- Opening a layout here **moves nothing**: every section stays where you saved it, also where some lie on each other. What you then
  turn on, size or give another look here never goes onto another section. **Drag a section on the screen to move it.**
  Where you drag one onto another yourself, it stays there too.
- **Races** and **Watching** leave out the sections that only show in arena events, also where the layout has them on.
- The sections made for one kind of arena event (Soccer score, Sumo, Tag ...) may share a place, as they never show together. The menu
  shows one event at a time: click a section's name, or turn it on, to see its event.
- **Undo** and **Redo** work as in the full menu, and begin afresh when you pick another kind of event. There is no Save: the
  layout is saved when you press **Lock HUD**, pick another kind of event, open **All options** or quit.

### On the screen, and the full menu
**On the screen**
- **Drag** a section to move it anywhere, also to another screen (the whole HUD at once:
  **Show the HUD on:** on the **Screen** page, section 4).
  A section left partly past a screen's edge goes back wholly onto that screen once you let go (a
  group as one, keeping its shape); **Undo** then takes back your drag, all in one step.
- **Click** a section to select it (a frame in the highlight colour), then **nudge** it with
  the arrow keys: 1 px, with Shift 10 px.
- **The small bar** beside the section you clicked (in the Simple menu too) changes that section alone: **−** and **+** make it a
  little smaller or larger, **↔** centres it across the screen it is on and **↕** down it, the list gives it a look of its own (**Global**: as all the others), **Hide** turns it off, and **More…**
  opens the full menu at its options. After **Hide** the bar stays, and the button is **Show**: it turns the section on again. **×** closes the bar; click a section to have it back. Each is one step for **Undo**. In the
  Simple menu the other sections make room, except when you centre one: it may then lie on another, as after a drag. Without any room it stays as it was, and the menu says so. The bar goes while you drag, and with
  several sections selected.
- **Drag a corner** to make its text bigger or smaller; **drag an edge** to give it more room
  (the top or bottom edge height, a side width). A box is never smaller than its text needs at its
  size: an edge dragged further in springs back. Every section can be made taller at its top or
  bottom edge, its content in the middle of it: also the banners, Cockpit's cards and its gauges,
  which keep their own size, drawn in the middle of the taller box. In the same way every section
  can be made wider at its left or right edge, its content kept at its own width in the middle: also
  the standings, the banners, the cards and the gauges. The tint and a style's panel fill the whole
  box. A height or width you set this way (or type in its card's **W** and **H**) is the box's size from
  then on: when a section fits itself again (a race's rows in the standings, Nearby cars and Vehicle
  status, an event with fewer Vehicle status rows, a column switched on) it keeps exactly that size, growing
  only where its content needs more. No section ever hides any of its content: a row's bar always has its
  room, and where a box is shorter than what it shows (more drafting cars than Draft was made for, a
  short Standings box) its text is drawn smaller to fit. In Broadcast Pro, Vehicle status shares the room
  you add among its items, each on an equally taller strip with its text in the middle, as Health, Fuel,
  Tires and Fuel to finish fill theirs; its VEHICLE heading stays as it is. Widened, these sections and the Clock fill the box: the name on its red tab at the left edge, the value at the right. It is saved with your layouts and layout files. Dragging a corner (the text
  size) lets the box follow its text again. Layouts saved before keep the old behaviour (the room
  added over the rows): drag the edge once and save them again.

  A box made wider before this showed its content at the left; drag one of its side edges once and
  its content goes to the middle. Rest the pointer on a section to see its name and what it shows.
- **Where it is**: while you move, size or nudge a section, and when you click it, a small
  label just above it shows its place and size, for example **X 1580  Y 1110  506×270**:
  X and Y count in pixels from the top-left corner of the screen it is on, then its width ×
  height. It sits outside the section, so you still see the section's content as you size it;
  at the very top of the screen it goes below the section instead (only a section as tall as
  the screen has it over its top-left corner). It goes 2 seconds after the last move, and never
  shows while locked. On the design
  screen it gives the place and size on the screen size you design for, as **Save design**
  writes them. Sections TurboHUD moves itself (a layout loaded, **Undo**, **Redo**, the design
  screen opening or closing) show no label.

**The panel.** One window holds everything: a bar along the top with TurboHUD's name, **MOVE MODE** and
how to move a section; a list of **pages** at its left (**Racing**, **Teams & Arena**, **Images**, **Look**, **Colours**,
**General**, **Layouts**, **Screen** and **Theme**), the open one beside it under its name; and a bar at the
bottom that is always there. Click a page's name to open it. The window stays in front of the sections. Below the list, **Car classes** shows
every car class a clan tag can name, in its colour, and **About** shows TurboHUD's name and version;
under them, in the theme's accent colour, the layout in use (see **The layout in use** below).

**Search options**, above the page list: type a word, such as camera or fuel, and every page's options with it are listed, each with
where it is. Click one, or press Enter for the first: its page opens and a frame shows it for a moment. Escape or the cross clears it.

**Racing** lists the sections under the headings Timing, Car, Race, While watching, Other, and **Teams & Arena** the sections made
only for team events and arena modes (**Arena standings**, **Arena watched driver** and **Arena map**, under Every arena event, **Teams**, under Team events, the four **Rockets** sections and the **Crosshair**, under Rockets, **Team score**, **Flag alerts** and **Flag feed**, under Capture the flag, **King of the hill**, **Sumo**, **Deathmatch**, **Tag**, and **Soccer score**, **Pitch map** and **Pitch close-up**, under **Soccer**); both work alike, and a section clicked
on the screen opens the page it is on. **Images** lists your own pictures in the same way, once you have added one (section 3, **Images of your own**). Where it matters not which, this guide calls them the **Sections** page:
- **Show**: the switch before a section's name shows it (lit: shown); clicking it also picks that
  section, its options beside the list, as clicking its name does. A section in a group has
  the group's letter after its name. **All** and **None** show or hide every
  section at once.
- **Click a section's name** to see its options beside the list and select it on the screen:
  it gets the highlight frame, and the arrow keys nudge it (clicking a section on the screen picks it in the list too).
  A hidden section shows no frame and is not nudged. Each section has only the options it uses. The mouse wheel scrolls the page and
  never changes a value under it (on any page of the window): a number changes with its arrows or by typing it, a
  list by clicking it, a slider by dragging it.
  - **Border**: the thin line round this section's panel (the Cockpit style draws one): **Global** (the default:
    **Section borders** on the Look page), **On** or **Off**, whatever the others do. Only on the cards of sections
    that some style draws a line round.
  - **Style**: this section's own HUD style, or **Global** (the default) to follow the **Global
    style** (the Look page). Mix them as you like: for example the Standings in **Broadcast**, the
    delta bar in **Cockpit** and Vehicle status and the speed in **Minimal**. The styles are described in
    section 6. A style with a font of its own draws the section in it, unless the section has its
    own **Font**, and its box is fitted to it at once. The Soccer score, the Team score and King of
    the hill have a look of their own in every style, always in the teams' colours. In the Rockets sections and the Pitch close-up a
    style changes only the lettering; the Pitch map has a **Look** instead, and the Rockets panel one too, and the Arena map has one look. The Crosshair and your
    images have options of their own, and neither a Style nor a Tint %.
  - **Group**: put sections in the same group (A to G) to move them together; resizing one
    resizes the others by the same amount.
  - **Centre**: **↔** centres the section across the screen it is on, **↕** down it.
  - **X**, **Y**, **W** and **H**: where the section is and how big, in pixels, as the label beside it shows
    while it moves: **X** and **Y** its top-left corner from the top-left of the screen it is on, **W** its width
    and **H** its height. Type a number (Enter, or click away) or use the arrows: X and Y move it (its group goes
    with it), W and H size it from its top-left corner as dragging its right or bottom edge does, so a text
    section is never smaller than its text (its text size: a corner, or **Size px**). A width or height that
    would take it past the screen's right or bottom edge stops at that edge, and the box shows the number it got.
    Undo takes each back. On the design screen the numbers are on the screen size being designed for (and stop
    at its frame).
  - **Tint**: a light tint behind this section's text while locked; for the track map, its
    dark square; for the radar, a dark face behind it in the Cockpit and Turbo styles (off at first: only its
    lines, and Cockpit's dots, over the road). A section that has its style's own panel keeps it, whatever its Tint
    (section 6, the HUD styles).
  - **Tint %**: how strong the background behind this section is, its tint or its style's panel; on every section. With **Global**
    ticked (the default) it follows the **Tint strength** slider on the **Look** page; untick it and
    drag its own slider, or type a number in the box beside it (0 clear, 50 as made, 100 solid): each
    follows the other. Kept with its place, in every saved layout. Sections in a group under one tint share
    the global strength. On the flags, the Penalties, the banners, the Delta bar, the Team score, the King of the hill, the Sumo, the Deathmatch, the Tag, the Soccer score, the Rockets sections (the bar has no box), the Pitch map (in Grass only the green, in Lines only none), the Pitch close-up and the Arena map it is
    the box behind them: at 0 it is gone and their text, coloured labels and lines stay, the text with a dark edge; the yellow
    flag's and the Penalties' dark text then takes the flag's colour. With **Global** ticked, the boxes there that have a strength of
    their own stay as made, whatever the slider on the **Look** page.
  - **Mid text**: puts the text in the middle of its box instead of at the left. The Race leader,
    Battle and Watched driver banners' text is always in the middle; the Race leader has
    **Preview winner** **🏁** instead: in move mode only, it shows the Race Winner banner so you can
    place it (pressed again, New Race Leader). It is not an option: in a race the banner always becomes
    **Race Winner** with the checkered flag by itself when the leader finishes.
  - **Shows** (Vehicle status only): tick **Health**, **Tires**, **Fuel** and **Finish** (fuel to finish) to
    choose what Vehicle status shows, of what the race has; its box fits them at once. At least one stays
    ticked. Each saved layout keeps its own choice (save the layout after changing it); a layout saved before
    2026-12-10 shows all four until saved again.
  - **Analogue** (Clock only): the clock as a round face with an hour and a minute hand instead of
    digits, in every style; its box becomes square at once (**Size px** or a corner drag sizes it).
    With **Tint** on, a dark disc behind it.
  - **Turbo colours** (not on Speed and pedals, which has **Dial colours**, nor on the Soccer score, the Team score and the Teams, which have the teams'
    colours, nor on the Rockets sections and the two pitch sections, which have colours of their own): this section's colours in the
    Turbo style. **Global** (the default) follows the Colours page; **Turbo**, **Ice**, **Acid**, **Neon** and **Mono** are
    the same sets as the speedometer's; with **Your own** you pick the **Highlight** (your own row, your place) and the
    **Lines** (the line round the panel, under a heading, a banner's block) below it. Colours with a meaning (gaining
    green, losing red, purple for the fastest, the flags) stay. Saved layouts and layout files keep it.
  - **Speedometer** (Speed and pedals only): which one the Turbo style shows; its box is fitted to it at once. Set
    **Tint %** to 0 and the last four have no background at all, only the drawing over the game.
    - **Touring** (the default): the dash, with the gear in a ring of the revs, the speed, your running lap, the pedals and the fuel.
    - **Formula**: the gear in the middle under a row of lights, the revs at its left, the speed at its right.
    - **Rally**: the gear over the speed, and the revs as bars that rise.
    - **Hypercar**: the gear under an arc of the revs, the speed at its left and the pedals at its right.
    - **Virtual**: a round dial for the speed (full at 300 km/h or 190 mph) and one for the revs, the gear between them.

    In an event with fuel, all five have the fuel left, the laps it lasts and the laps to spare at the finish along the
    foot. In the last four the revs are in percent: TSU has no RPM to read. With **Gear and revs** off they show the speed and the pedals alone.
  - **Turbo layout** (Pit stop only): its card in the Turbo style; its box is fitted to the one picked at once.
    - **Large**: a tall card round your car, with the pit lane's line.
    - **Strip**: low and wide, your car on its side with the bars beside it.
  - **Dial colours** (Speed and pedals only): what the Turbo style's speedometer lights the revs in, from the
    first cell to the last; its lines and highlight go with them (with **Turbo** they follow the Colours page): **Turbo** (yellow to red), **Ice**, **Acid**, **Neon**, **Mono**, or **Your own**: pick the
    **First**, the **Middle** and the **Last** colour below it. The throttle stays green and the brake red.
  - **Size px**: this section's text size in pixels, or **global** to follow the global size.
    Flags, tire rings and bars grow with it.
  - **Lines %**: the room between its rows, in percent of the usual.
  - **Font**: this section's own font, or **global** (the default) to follow the **Global font**
    (the Look page). The list has **System font**, the fonts TurboHUD comes with and your own fonts
    (section 6); a font whose file is gone shows as "(missing)", and the section is drawn in the
    system font until it comes back. Its box is fitted to the font at once.
- **Ungroup:** **A** to **G** takes the sections of that group out of it (one step for **Undo**);
  a letter is greyed out while no section is in its group. **Ungroup all** at the end of the row
  takes every section out of its group at once (one step for **Undo**); it is greyed out while no
  section is in a group.
- **Several sections at once:** **Ctrl+click** sections on the screen (Cmd+click on a Mac) to select
  them: each has the highlight frame, and Ctrl+click again takes one out. A plain click selects only
  that one again. The arrow keys nudge the one selected last. **Selected:** says how many there are (**Selected: 0**
  with none), and:
  - **Group selected** (also **Ctrl+G**) puts them in one group: the group one of them is in already
    (the others join it, the first one picked that is in a group decides), or else the first letter no
    section is in. It is greyed out with fewer than two selected, when they are all in that group already,
    or when every letter A to G is taken and none of them is in a group.
  - **Ungroup selected** (also **Ctrl+Shift+G**) takes them out of their groups; greyed out while none
    of them is in one.
  Each is one step for **Undo**. The keys work while a TurboHUD window has the keyboard in move mode
  (in no other program).

**Look** holds what goes for every section, then the tint and borders of section 6's Look:
- **Global style**: the HUD style of every section whose **Style** is global. **All global** beside
  it sets every section back to the global style. Both are a step for **Undo**.
  Each global style has **its own layout**, as the styles' boxes differ in size: choosing another
  one keeps the layout you leave for its style and brings back the places, sizes and options you last had in the style
  you choose. **The sections you have on stay on**, and no others come. A style you have not used yet
  takes the layout you are in: the same sections in the new style, moved apart where their new sizes would overlap.
  Races and arena events have one each in every style, so your Soccer layout does not come up in a race: which of
  the two TurboHUD takes goes by the events the layout in use loads for (**Layouts** page), else by the event you are in.
  A layout you load brings its own style with its own places, as always.
- **Global text size (px)**: the text size of every section set to global. **All global**
  sets every text section back to the global size.
- **Global font**: the font of every section whose **Font** is global: change it here to change
  them all at once. **All global** beside it sets every text section back to the global font. Both
  are a step for **Undo**. **Add font...** copies a font file you choose into the fonts folder and
  uses it at once; **Fonts folder...** opens that folder, so you can paste font files in
  (on the Mac and Linux move mode ends so its window can be seen). Fonts pasted there are in the font lists when you
  come back to move mode (section 6).

**Theme** dresses the panel in a neon colour theme: a main colour (the open page, the switches and ticks, **Lock HUD**, the
edge of the window) and an accent (the layout in use), over a near-black ground. Click one to use it at once;
TurboHUD keeps it and opens in it the next time. **Ice** (the first) is the default. The HUD's own colours
stay as they are (the Colours page). The themes:
- **Ice** Cyan · magenta
- **Deep blue** Blue · purple
- **Synthwave** Purple · pink
- **Violet gold** Purple · yellow
- **Neon city** Yellow · cyan
- **Acid** Yellow · green
- **Toxic** Green · yellow
- **Circuit** Green · cyan
- **Redline** Red · yellow
- **Afterburner** Yellow · red
- **Blaze** Orange · pink
- **Hot pink** Pink · cyan

**Colours** and **General** are the settings (section 6); each section's own options are on its card on
**Racing**, **Teams & Arena** or **Images**. **Layouts** has your
layouts, their keys and controller buttons, and which one loads for each kind of event, and **Screen** the monitor the HUD
is on, layout files and the design screen (see below).

**The layout in use**, below the page list in the theme's accent colour, such as **Layout: Race**:
the one whose sections are all where they are now (loaded, saved, or put back by Undo).
**(changed)** after it: you have moved on from the layout loaded or saved last (save it again to
keep the change). **Layout: none**: the HUD is in none of them.

**The bar at the bottom**
- **Undo** goes back one change to the layout at a time (moving, sizing, showing, groups,
  centring, fonts, styles, your layouts, their names and which one loads for each kind of event; the key of a
  deleted layout comes back with it); a drag or a run of
  nudges is one change. **Redo** goes forward again. Colours and options are not in it, and it starts
  afresh at each start.
- **Save** keeps the HUD as it is now in the layout in use, as **Ctrl+S** (Cmd+S on a Mac) does. It is greyed out while that
  layout has no changes to save, or while none is in use. **Undo** takes a save back too.
- **Relearn map**: the same as **Relearn this track's map** in the icon's menu.
- **Quit TurboHUD** quits. **Lock HUD** ends move mode.
- The grip in its bottom-right corner sizes the panel (see below).

Move mode ends with Ctrl+Shift+L, **Lock HUD**, or when a race begins; a click on the game does
not end it. Your layout is saved as you change it. Drag the panel by its background to move it, and
by the grip in its bottom-right corner (on a Mac also by any edge) to make it wider, narrower, taller or shorter. Made
narrower than it first opens, its pages turn into lists: what stood side by side goes under each other (a section's options under
the list of sections, **Watching** under **Driving** on the Layouts page), and it stops where something would be cut off. It keeps that size and opens where you last dragged it, also the next time TurboHUD starts (moved
back onto the screen where that is gone or smaller). Until you first drag it, TurboHUD puts it in the middle
of the screen, clear of the sections shown where there is room. A page larger than the panel scrolls.
The **▲** at the right of its title bar folds the panel to its two bars (the title bar, and the bottom bar with
**Undo**, **Redo**, **Save**, **Quit TurboHUD** and **Lock HUD**), to see and drag the sections under it, which helps on
a single screen; **▼** opens it again at its size. It stays folded when move mode starts again, until you
open it or TurboHUD starts anew; opening the settings from the icon's menu opens it.

**The Layouts page**:
- **The event you are in** is at the top, such as **You are in: Capture the flag, watching** (**You are not in an
  event** in TSU's menu), with the layout in use beside it. Two buttons keep the HUD as it is now:
  - **Save as Capture the flag's own layout** (named after your event) makes a new layout of it, which loads by itself
    for this kind of event from now on. It shows only while the event has no layout of its own. With **for watching**
    at its end the new one is for watching only: the one for driving stays.
  - **Always load "Soccer" here** (named after the layout in use) makes that layout load by itself for this kind of event
    from now on. It shows only while another one would load.
  - **Update "Race"** (named after the layout in use) keeps it in that layout, as **Ctrl+S** does.
- **Which layout loads**: "As an event begins, by itself. An event without a layout of its own uses the one above it."
  A table with a line for each kind of **Event** and two lists on it:
  - **Driving**: the layout that loads as you drive such an event. **Same as Race** or **Same as Arena**: it has none of
    its own and takes that one's. **Off** (Race and All arena events only): none loads, the HUD stays as it is.
  - **Watching**: the layout that loads as you watch one: a recording (replay) TSU plays, or an online event you
    spectate with no car of your own. **Same as Race** or **Same as Arena** takes that line's **Watching** layout;
    **Same as driving**, where there is none, the one for driving. Spectating, every section shows as if you drove the
    car TSU's spectator camera follows: its speed, slipstream, laps, delta and vehicle status; joining as a driver
    then loads the **Driving** layout.

  **A layout named after an event loads for it**, with nothing to choose: one called **Soccer**, **CTF**, **KOTH** or
  **Rally** as you drive that event; with **TV**, **Watching**, **Recording** or **Spectator** after it (**Soccer TV**) as
  you watch it. The list then says **Soccer (by its name)**. A layout you choose in the list wins. This is not so for
  **Race** and **All arena events**: choose theirs in the list.

  The racing events:
  - **Race**: laps of a circuit, and every racing event below without a layout of its own.
  - **Hotlapping**: a hotlapping event, which is how qualifying is run.
  - **Rally**: TSU has no rally mode, so TurboHUD goes by the class tags: a race in which at least half of the drivers
    wear the clan tag of a **Rally & Off-Road** class (WRX, R1 to R5, RX1 to RX3 and the others under **Car classes**).
    The track does not matter: from A to B, or a stage of 2 laps or more. This is settled in the race's first 10
    seconds, so drivers who come and go later change nothing. Without the tags, load your rally layout yourself (its
    key): it then stays for the races of that session.
  - **Special Event**: a race from A to B that is no rally.
  - **Team race**: a race with teams set in TSU (as its own teams, whatever clan tags the drivers wear).

  **All arena events** is for every one of these without a layout of its own, and for an arena event TurboHUD cannot
  tell apart: **Capture the flag**, **Coin collector**, **Deathmatch**, **Infiltration**, **King of the hill**,
  **Soccer**, **Sumo**, **Tag** and **Team deathmatch**.

  The layout loads once, as an event of another kind than the last one begins (also one
  already running when TurboHUD starts). So a section you move during a race stays where you
  put it through the next races, until an event of another kind comes. Nothing loads in move
  mode. TurboHUD cannot tell practice from a race, so a practice layout is one you load yourself.

  A layout you load yourself during an event you drive (its key, the panel or the command line) takes
  the place of the one chosen here for that kind of event, for the rest of the session: load
  another during a race, and every race of the session starts in it, while hotlapping keeps its
  own until you load another during a hotlapping event too. The session is over once TSU has
  been back in its menu for a few seconds; the next one starts with the choices here, and its
  first event loads its layout even when it is of the same kind as the last one. Loaded in
  TSU's menu, a layout is only loaded.

  Watching works differently: where a **Watching** layout is chosen, for the kind or the line it follows, watching
  always takes that one. A layout you load yourself while watching is then for that event only. Where watching is the
  same as driving, it keeps the layout you loaded yourself while watching that kind this session. The
  **Auto director** (section 6) changes nothing in this.

  The **Race** layout is also the default one: TurboHUD starts in it, whatever layout it had
  when it was last quit. With Race on **Off**, it starts as it was left.
- **My layouts**: as many as you like, a line for each (**None yet: + New layout keeps the HUD as it is now** without
  one). **+ New layout** keeps the HUD as it is now as one more; type its name straight away. In a narrow window a line has only
  the tick, the name, the key and **Load**: **▾** at its end opens the rest of the list below under it, **▴** closes it; one is open at a time.
  - The name box: call it what it is for, such as Race, Hotlapping, Practice or Recordings (up to 24 letters).
    **Enter** (or clicking elsewhere) keeps the name; without one it is **Layout 3**, say.
  - The key: **Ctrl+Shift+1** to **9** and **0**, or **No key**. It loads the layout at any time, also during a race.
    A key another layout has (its name is behind it in the list) moves here. A new layout gets the first free one.
    On a Linux desktop without shortcuts the list names the command instead (**--preset 1**, see section 7).
  - **Camera**: TSU's camera while you watch with this layout, a race you spectate or a recording: **0** to **9** or
    **Shift+0** to **Shift+9**, TSU's own cameras. TurboHUD presses its key once as the layout loads or you begin to watch. **As usual** (at first): the
    camera chosen on the General page (section 6); **None**: no key is pressed. So a Soccer layout can bring its camera and a
    race layout another. It only calls a camera TSU has: to change how one looks, use TSU's camera settings. Nothing is
    pressed while you drive. Layout files do not hold it. (Windows and the Mac.)
  - **Reachable**, the tick before the **Name**: the two **Controller buttons** below step to this layout. None is
    ticked at first. (Shown where TurboHUD reads a controller.)
  - **▲** and **▼**, before the **Name**: the layout one line up or down in the list. The **Controller buttons** step
    in this order, and the lists of layouts above show it too. Keys and names stay with their layout; a new layout
    comes last. **Undo** does not take a move back: the other arrow does.
  - **Save** keeps the HUD as it is now in that layout (replacing what was there); **Ctrl+S** (Cmd+S on a Mac) does
    the same for the layout in use, while a TurboHUD window has the keyboard in move mode (in no other program).
    Loading another layout puts back what was last saved in it, so save the changes you want to keep first.
  - **Load** puts the sections back as it has them.
  - **Delete** deletes all of it: its sections, fonts, styles and colours, its name, its key and its camera; an event it was
    chosen for has no layout of its own then. **Undo** brings it all back.

  A line in the accent colour below them confirms each for a few seconds, such as "✓ Layout 2 named Race" or
  "✓ Race saved". A layout holds where
  each section sits, its size, whether it shows and its group, which **Standings** columns
  show (the Standings' card, **Columns**), what
  **Vehicle status** shows (its **Shows** line), and the
  fonts: the global font and each section's own **Font**, and the styles: the **Global style**
  and each section's own **Style**, so each layout can have its own look (all Broadcast, say, or a
  mix); other colours and options stay as they are. One saved before 2026-11-20 keeps no
  columns and no fonts: loading it shows every column and leaves the global font as it is, and one
  saved before 2026-12-08 leaves the **Global style** as it is, until you save it again.

  Your ten layouts from before 2026-12-23 stay, with their names and choices: 1 to 9 on their own number's key, 10 on
  0. An event that was **Off** now follows **Race** or **All arena events**.

- **Controller buttons**: "They step through the layouts ticked Reachable, from the last on to the first again.", as
  TSU's own shoulder buttons do through its reachable cameras. **Previous layout** loads the ticked one above the layout
  in use in the list, **Next layout** the one below it. Click **Set…**, then press the button you want within 10
  seconds (Escape, or **Set…** again, leaves it as it was); **Clear** takes it away again (**None** at first). One button cannot be both. They work while TSU is in front
  and, to try them at once, in move mode with TurboHUD's window in front (on Linux desktops other than Hyprland, always);
  not on the design screen. As **Load** does, a step puts back what was last saved in that layout, so save your changes
  first (**Undo** brings them back). TurboHUD only listens: the game gets the press too, so with TSU's
  own L1 and R1 the camera would change as well; choose buttons that do nothing in TSU. Which controllers and buttons
  work: see **Controller button for the narrow view** in section 6. A layout reached this way counts as one you load
  yourself (above): it stays for this kind of event for the session.

**The Screen page**:
- **Monitor**, **Show the HUD on:** (only with more than one monitor) has a button for each monitor,
  numbered from left to right; the lit one is where the HUD is. Click the one you play on: every section and all
  your layouts move there, fitted to its size where it differs; one step for **Undo**. If you dragged the
  sections there yourself, click the lit one once, so the layouts follow. A monitor connected while
  TurboHUD runs is listed after a restart.
- **Layout files**: **Load screen default** is TurboHUD's layout for this screen's size
  (your own for that size first, see section 5).
  **Export…** saves the layout to a file, to share or keep. **Import…** loads one, fitted to this screen if it was
  made for another.
  Where the layout shows images or fonts you added, **Export…** (and **Save design…**) first asks what goes into the file: **Put my images in
  the file** (ticked at first) and **Put my fonts in the file** (not ticked: many fonts may not be passed on, so look at
  their licence). **Import…** (and **Load design…**) puts such files into the images and fonts folders. It never replaces one of yours: a
  different file of the same name comes in as "logo (2).png".
- **Design for another screen**: **Design for:** picks a screen size, this screen's first, marked "(this
  screen)". **Design** shows that size as a frame on your screen, to scale, with a layout
  inside to arrange: with a layout in use (the one named below the page list, a Recording one say), its
  sections, fitted to that size where it is not your screen's (as they are where it is); with none,
  your own layout file for that size, else TurboHUD's. **Load design…** (only while designing) loads a layout
  file into the frame instead, a design you saved before say, to go on with it: fitted to the size you design
  for where the file was made for another, as it is where it was made for that size; one step for **Undo**.
  (**Import…** stays for your own screen and is greyed out meanwhile.) **Save design…** saves it at full size as a file for that size, and
  **Cancel** brings your own layout back. The sections stay in the frame: one dragged or sized
  out of it goes back in as soon as you let go (a group as a whole, keeping its shape), the
  arrow keys stop at its edge, and **Centre** centres in the frame. The move mode grid is only inside the frame
  then, in that size's pixels (every 20 and 100 of them, its middle in yellow). While designing, the panel's
  title bar says **DESIGN MODE · 1920x1080** (the size picked in **Design for**) instead of **MOVE MODE**, its
  tooltip the scale it is shown at and what it started from, and the frame's label **Design mode: 1920 x 1080,
  shown at 75%** (with ", from Recording" when it started from a layout of yours, or the file's name after
  **Load design…**). The label sits just above the
  frame's top right corner, or below the frame where there is no room above, so it is never over the sections;
  where the frame fills the screen's height (designing for your own screen size) it is inside the frame at the top
  right for 5 seconds only, and the panel's badge keeps saying it. The panel and TurboHUD's
  other windows can go anywhere.


## 5. Layouts for every screen size

TurboHUD comes with layouts for 1920x1080, 2294x1490 (a Mac's), 2560x1440, 2560x1600, 3840x2160 and
5120x1440, each designed for its size on the design screen. For any other size TurboHUD fits the
nearest one to your screen, and then the **Nearby cars** text is never smaller than the
**Standings**' text.
They are in the **`customization/display_presets`** folder beside TurboHUD: beside
`TurboHUD.exe` on Windows, beside the `TurboHUD` program on Linux, beside `TurboHUD.app` on
the Mac. With `TurboHUD.app` in **Applications**, and wherever that folder cannot be written to,
they are in TurboHUD's settings folder instead (section 8). A `customization` folder an older
TurboHUD made in Applications is moved there at the next start. They are named
like `2560x1440 (TurboHUD default).json`.

- **First start.** The setup (section 4) gives the five layouts below the look you pick, and those for racing, watching and arena
  events the sections you asked for; **Skip the setup** keeps them as they come. When your main screen has one of those sizes, TurboHUD lays out the HUD as
  that layout has it; for another size it takes the nearest one, fitted to your screen. It also
  makes your first five layouts, on Ctrl+Shift+1 to 5: **Recording**, **Spectator/RD**,
  **Practice/Hotlapping**, **Race** and **Special Event**, each with its own Standings
  columns, HUD style and font. They are made for each of the sizes above, with no sections on top of
  each other; for another size the nearest are fitted to your screen, sections that would overlap
  moved apart. TurboHUD chooses them under **Which layout loads** (Recording to watch a race, Practice/Hotlapping for
  hotlapping, Race to drive one, Special Event for all arena events; Race also being the layout TurboHUD starts in). Save over any of them, rename them, delete them or choose
  others: layouts and choices of your own are never replaced.
- **Your own layout always wins.** Once you have placed sections, TurboHUD's layouts never
  move them again, also not after an update. A layout file of your own for your screen's
  size in that folder (any name without "(TurboHUD default)") is taken instead of
  TurboHUD's: at a start it is taken once, and again each time the file changes, so moving
  sections afterwards sticks.
- **TurboHUD's own files** are written again by every new version (and come back when
  deleted). To change one, arrange the HUD and save it under another name: **Export…** does.

**Export…**, **Import…** and **Save design…** open that folder. A layout file holds only
places, sizes, text sizes, colours, options and the names of your fonts and images: nothing personal, so it can be shared. The
fonts and images you added are in it only if you ticked them (section 4, **Layout files**), just as they are on your disk. Without them the
other player needs the same files in their own folders, else those sections show the system font, the images nothing, and the lists say
"(missing)". They come in with **Import…**; a file only put in this folder brings its layout, not its images and fonts. TurboHUDs
from before 2026-12-30 load the layout without the files. Imported, the sections that followed the global font of the file's maker get
that font as their own, so the layout looks as it was made, and your global font stays as it is.


## 6. The settings

The settings are pages of the move-mode panel (section 4): **Look**, **Colours** and **General**, each with its
options under headings; each section's own options are on its card on the **Sections** page. **Settings…** in the icon's menu (or
`TurboHUD --settings`) starts move mode with the panel on its **Look** page. "Settings > General" in this
guide means the panel's General page. **Options** in the icon's menu (section 2) has a few of these too, those for the whole HUD:
the mph, the tints, the grid and the Auto director.

### Look

**HUD style**
- **Global style:** how every section looks, where its own **Style** (the Sections page) is
  **Global** (all of them, until you give one its own). Each global style keeps its own layout (section 4,
  the Look page). It changes how sections are drawn, never what they show:
  - **Classic**: TurboHUD's own look, outlined text right over the game (the default).
  - **Broadcast**: like a TV race graphic. Dark navy boxes with square corners, the condensed
    Barlow Condensed font, a red strip behind a heading row (the Standings' Driver, Gap, Best),
    bars of separate blocks that drain smoothly (the last lit block empties bit by bit; the rev lights
    light whole blocks). The **Race leader** banner as on TV: a red block at its left with
    P1 in it, then NEW RACE LEADER (or RACE WINNER) small over the driver's name in capitals, both
    in the middle of the room after the block, the
    banner's box exactly as large as the banner (room for a long name, and for the winner's
    checkered flag at its end). A box made larger for another style shrinks to it around its
    middle. In the
    **Standings** a faint line between the rows, your own row lit yellow, and in a race of
    several classes each driver's class colour as a strip at the left. **Vehicle status** has a small
    VEHICLE heading, each name at the left and its value with what follows it (laps, damage) at the
    right in its colour, its bar of blocks under them (with **Mid text** on, as in Classic).
    **Penalties** is a dark slab with an orange PENALTY block at its left, SHORTCUT (or JUMP START)
    in white, the seconds left big in orange at the right, and along its bottom an orange bar of
    the penalty left, draining.
    **Speed and pedals** is the
    TV bottom bar, one dark slab with a faint line between its parts: your running lap under
    CURRENT (as the **Current lap** section shows it), the delta to your best lap under VS BEST
    on a block coloured as the **Delta bar**: green while you gain, red while you lose, turning only once
    you truly do and fading over, so it does not flicker ("-" before you have a best lap), the gear in white, gliding to red with the red rev lights, with the speed and its unit beside it under the rev lights as blocks
    (with **Gear and revs** on; the speed alone without), and THR and BRK as bars across, filling
    from the left; the steering bar below it with **Steering** on. Switch off **Current lap** and
    **Delta to best** if you do not want them twice.
  - **Cockpit**: like a car's dashboard. Rounded dark cards with a thin light edge, the Inter
    font with wide square digits (Orbitron) for the numbers, rounded pill bars, a tire's letter in a ring of its colour in the Standings and Nearby cars (as in Broadcast), and
    banners as rounded pills. The **Standings** sit under a head bar: the kind of event (RACE, HOTLAP for practice
    and qualifying, LIVE while spectating, REPLAY; an arena event by its name, also in a replay and spectating: KOTH for King
    of the hill, SUMO, TAG, DEATHMATCH, TEAM DM, CTF, INFILTRATION, SOCCER, COLLECTOR, or EVENT for one not told apart), your lap, the time left and the leader's lap at the left,
    and at the right a box with the flag: GREEN FLAG (green, once the lights are out; on the grid no box), YELLOW
    FLAG (yellow), FINAL LAP (white, for the whole of it) or FINISH; under a yellow flag a yellow band along the foot of the list says YELLOW FLAG and the sector (or the hazard, such as CAR STOPPED AHEAD, and its sector)
    (a green flag has only its box). An arena event has no flags: only FINISH once it is over. The head bar has two lines: the kind of event and the lap on the first, the
    time left and the leader's lap on a second line under it, the flag's box covering both, so the words stay large
    however narrow the Standings are. Each position is on a square badge, white (yours
    yellow), or in the driver's class colour in a race of several classes, every badge the same size, and your own row is lit yellow in a rounded band as tall as the row, your name in its middle (in Nearby cars only your badge and name are yellow). The **Pit stop** is a card round your car:
    fuel, tires and health in rings, with the seconds left under each, the fuel to spare at the finish, the compounds with
    the one picked framed, **PIT TIME** from entry to exit and **STOPPED** while standing in the box. **Vehicle status** is one panel of ring gauges side by side, one for each of Health, Tires,
    Fuel and fuel to finish that the event has: a ring that fills round as far as the bar would (in
    the bar's colour), the value inside it, the name and what follows the value (laps, damage, fuel
    to spare) below; fuel to finish has no ring, its number big and "laps" below. With **Vehicle status
    gauges one under another** (Vehicle status's card) they stack instead, each with its name and note
    at the right of its ring. Its box is exactly as large as the panel, so no empty room is left around it. **Fuel**,
    **Fuel to finish**, **Tire wear** and **Health** on their own are each one such gauge, not a bar. The **Delta bar** is three pills one under another:
    your last lap on top (its number in yellow, its time in the colour **My laps** gives it and, when it was not
    your best, how far it was off your best in red; your running lap before you have done one), the bar in the
    middle, filling from its centre (green while you gain, red while you lose), and the delta big below. Set to
    Cockpit, the delta bar's box grows tall enough for the three (a box shorter than about a third of its width
    shows only the bar and the delta). **My laps** is a card: Current, Best, Last and Fastest (the
    fastest lap of anyone in the event, purple) two by two (-:--.--- in grey: not there yet), and under them a block for each sector (S1, S2 ...),
    as many as **Sector bars in My laps** shows, in the sector's colour once you have driven it (purple fastest of all,
    green your best, yellow slower); with **Sector bars in My laps** off, the laps only. With **Gear and revs** on,
    **Speed and pedals** is a gearbox card: the gear big in white in a ring at its left that lights round with
    the revs, green and then yellow and red near the top (TSU has no manual shift, so nothing more happens
    there); in the card the rev lights as dots over the speed (under KM/H or MPH) and your running lap (under LAP, as **Current lap**
    shows it), and along its foot a strip with your fuel, a dot in the **Fuel** bar's colour and the laps it
    lasts (with **Fuel** in the event), and at its right end FINISH with the laps of fuel to spare at the finish (green)
    or short of it (red), as **Fuel to finish** shows them. The pedals are inside the gear's ring, under the rev ring, as
    F1's graphics had them: the brake an arc up its left half in red, the throttle one up its right half in green, each
    lit as far as you press and named along its inside (BRAKE, THROTTLE); the steering bar below. The card grows
    and shrinks with its box. Without **Gear and revs** the speed shows as in Classic. The **Radar** has a dark
    face with a grid of dots, a line down the middle and two across, level with your car's nose and tail. The
    nearest car beside you on each side (alongside, or within about half a car length of it, and at least a car's
    width to the side) gets a band across from that edge to the middle line, at the car's height, so it follows the
    car (the car white in it): yellow while it is close ahead or behind, red while it is alongside you. A car further
    ahead or behind, or one in line with you, shows on the radar without a band; a band stays a moment after its car
    drops back, so it does not blink. **Cockpit radar: bands and lines** off draws the plain radar instead. The
    face is the radar's **Tint** (off at first), as strong as its **Tint %** says: off, the road shows through between
    the dots, with no box round the radar. Its lines and cars are bright, the cars with a firm dark outline, so they
    show on any road.
    **Penalties** is a rounded card with an orange edge: a countdown ring at its left with the
    seconds left in it, emptying clockwise as the penalty runs out (whole for a jump start), and
    PENALTY small in orange over SHORTCUT (or JUMP START). **Race progress**, **Current lap**, **Delta to best**
    and **Clock** are cards with a small grey label in capitals over each number in the wide digits: LAP, LEFT and
    LEADER over your lap, the time left and the leader's lap; LAP TIME over your running lap; VS BEST over the delta
    in its colour; the clock alone, with no label. The banners (**Race leader**, **Fastest lap**, **Battle** and **Watched
    driver**) are cards with their title on a coloured box at the left (blue NEW RACE LEADER, purple FASTEST LAP,
    red BATTLE FOR P2, orange WATCHING) and the driver after it (the Battle's two drivers). **Nearby** has each position on a white badge as the
    Standings do, yours yellow with your row lit. The **Yellow flag** is a dark card under a head bar: the sector at
    the left and YELLOW FLAG on a yellow box at the right, the drivers under it in white. Vehicle status's names are in
    grey capitals.
  - **Minimal**: no boxes. The Rajdhani font with a soft shadow, thin line bars, the delta in its
    colour over a thin line, and a short yellow line under a banner's text. In the **Standings**
    the drivers' names and the column headings are in capitals, the positions fainter. The **Race leader**
    banner has NEW RACE LEADER (or RACE WINNER) small in yellow over the driver's name in
    capitals. Set to Minimal, the
    **Delta bar**'s box grows tall enough for your last and best lap: LAST and BEST with their
    times, in the colours **My laps** gives them, side by side under the delta (a box made
    shorter again shows only the delta over its line). **Vehicle status** has
    each name at the left and its value at the right in its colour, the thin bar under them and
    what follows the value (laps, damage, fuel to spare) below at the right. **Speed and pedals**
    is laid out side by side: the speed under its unit (KM/H or MPH) at the left, the gear in the
    middle under its rev lights as round dots (with **Gear and revs** on), and your running lap
    under LAP at the right, as the **Current lap** section shows it (switch that section off if you do
    not want it twice); the pedal bars stay at its edges and the steering bar below, both thin.
    Its sections keep their **Tint** option.
  - **Broadcast Pro**: a motorsport TV package in the racing association's red, separate from
    **Broadcast** (which stays as it is). Bold italic Barlow Condensed throughout, and every shape a parallelogram
    leaning forward: near-black boxes with a thin red rail down their slanted left edge, and a red strip behind a
    heading row (the Standings' lap and time left, Vehicle status's VEHICLE). Bars of separate blocks, as in Broadcast. In
    the **Standings** each row is a slanted strip of its own with a thin gap between them, each position dark on a
    white slanted badge, every strip the same height, your own row on a lighter strip with its position on a badge
    in the **Highlight** colour (yellow at first) and a rail of it at the left, and in a race of several classes the
    class colour as a slanted strip at the left. The banners lean at their right end and have a thin line along their foot: the **Race leader** has P1
    dark on a white block and a red slash after it, NEW RACE LEADER (or RACE WINNER) in white on a red tab standing
    above the dark slab, the driver's name big in capitals, a thin red line along the slab's top and foot, and two
    red slashes at its right end (for the winner the checkered flag there instead); the **Fastest lap** is a dark
    slab outlined in purple (the fastest lap's colour in every style) with a stopwatch, FASTEST LAP, a slanted line,
    then the driver and the time in purple; the **Battle** has BATTLE FOR P2 (the place
    being fought for) on a red block and two slashes, then both drivers; the **Watched driver** has WATCHING on a red block, then the place
    and the name. **Vehicle status** is TV telemetry: VEHICLE on the red strip on top,
    then each item (HEALTH, TIRES, FUEL, FINISH) on a slanted strip of its own with a red rail at its left edge, its
    name in capitals on a slanted red tab, its value and what follows at the right, and its bar of slanted cells
    under them. **Health**, **Fuel**, **Tires**, **Fuel to finish** and **Draft** on their own look the same: the name
    on its tab (Draft's first row; the drafting cars' lines under it on strips of their own). The **Clock** has LOCAL
    on its red tab with the time beside it (the analogue face stays a face). Every bar's cells lean, as the panels (not the rev lights). **Speed and pedals** is the TV lower
    bar with the same parts as Broadcast's (CURRENT, VS BEST on a block in the delta's colour, the gear and speed
    under the rev lights, THR and BRK), each part on a charcoal module of its own with a thin red line along its
    top; it is a plain rectangle, without the red line at its left, its text upright. **Penalties** is Broadcast's, slanted, with the orange PENALTY block's end slanted. The **Yellow flag**
    stays a plain yellow rectangle, with a dark rail at its left. The other sections sit in the slanted near-black box
    with the red rail, and the **Delta bar** is Broadcast's in that box.

  - **Turbo**: dark cards with cut corners, a red line round their foot, and wide slanted capitals and numbers (the
    Saira Expanded font). **Current lap**, **Delta to best**, **Fuel**, **Fuel to finish**, **Tires**, **Health** and
    **Draft** are small cards: the name, the value large, a note under it and a bar of square cells. **Race progress**
    has the lap, your place and the time left side by side. **My laps** has your running lap large, your best and last
    lap beside it and the sectors as slanted bars, each driven one's time under it. **Vehicle status** has your car from above in the middle (once
    TurboHUD has drawn the cars from your game), fuel and fuel to finish at its left, tires and health at its right, a
    bar beside each wheel for the tires' wear, and a light round the car in the colour of its health. The
    **Standings**, **Nearby cars** and **Session points** have a heading over a stepped red line (the Standings' with
    the lap and the time left), a thin line under each driver, **leader** in the Gap column for the first, and your own row on a solid band in the **Highlight**
    colour. The banners, the **Yellow flag**, **Penalties** and the **Blue flag** are one family: a word on a slanted
    block (red LEADER, purple FASTEST, red BATTLE, yellow WATCHING or the place, yellow YELLOW, orange PENALTY, blue
    BLUE), then the driver large and what happened under it. The **Delta bar** has the delta large at its left and
    slanted cells at its right, lit to the right in green while you gain and to the left in red while you lose. The
    **Radar** is a round face with a red ring, your car in yellow, and a sector lit toward a car beside you: yellow
    while it is close ahead or behind, red while it is alongside (section 3, **Radar**, has the exact rules); the dark face
    is its **Tint**, off at first. The **Track map** is a
    white road, with its **Tint** on under the heading TRACK, each car's place in its dot. **Speed and pedals** is a
    dash: the speed large under KM/H or MPH, your running lap beside it, the throttle and the brake as four rising bars
    each with their percentage, and at the foot the fuel left, the laps it lasts and the laps to spare at the finish. With
    **Gear and revs** on it also has the gear in a ring and a row of cells over the speed, both filling from yellow to red
    with the revs, or in the **Dial colours** chosen on its card. **Speedometer** on its card has four others. Each is as large as its box allows: drag a corner, or
    change **Size px**. The **Pit stop** has your
    car large in the middle, a bar for the fuel at its left and for the health at its right, the tires beside its wheels,
    and each value with its seconds left; while your car is repaired, a green line glows across it, as far up as its
    health; the compounds, the one picked framed; a line for the pit lane that fills up as you go (pit entry, in the box,
    pit exit), the box in yellow as far as the stop is done; and the two times, **PIT TIME** from entry to exit and **STOPPED** while standing in the box. At
    the top right, what is left to wait for, then **GO** while you are still in the box, and **DONE** once you are out of it. With **Turbo layout** on its card set to **Strip** it is low
    and wide instead: the car on its side, fuel, tires and health one under another beside it, the two times at the
    right, and along the foot the compounds (their letter and the laps a new set lasts) and the fuel to spare at the
    finish; it has no line for the pit lane. Both are as large as their box allows: drag a corner of
    the box, or change **Size px**, which fits the box to them.

  In a style with a panel (Broadcast, Cockpit, Broadcast Pro, Turbo) the **Standings**' panel ends after its last
  column and under its last driver: room kept in the box for columns the race doesn't have
  (classes, clan tags) stays see-through, as in Classic. In every style the **Standings**' box is as
  tall as the drivers in the race (10 drivers, not room for 20), so in move mode its frame and
  background end under the last driver too; between races it keeps its size, and the preview in move
  mode fills it with 20.

  A style only changes how a section looks: every section shows what it shows in Classic, with
  the same options, colours (lap colours, colour-blind friendly and Legacy colours), columns, text
  sizes, line spacing, groups and saved layouts. **Mid text** on Vehicle status keeps its rows centred as in
  Classic in the Minimal look, and centres the cards in Cockpit.

  Broadcast, Cockpit, Broadcast Pro and Turbo draw a section's panel always, in move mode too, so there its **Tint**
  switch does nothing and the section is never under a group's tint; **Tint %** still sets how strong the panel is. The
  switch works in every style for the **Track map** (its square), the **Pedal graph** and the **Lap line** (their panel), and
  for the **Radar**'s face in Cockpit and Turbo. The blue flag looks the same in every style except Turbo, and the radar in
  every style except Cockpit and Turbo. A section's own **Font** wins over its style's.
  A layout file you export keeps each section's style (sections on global get the global one), and
  each saved layout keeps its sections' styles and the global one.

**Text**
- **All sections:** **Smaller** and **Bigger** make every section 10% smaller or bigger.
- **Global font:** the font of every section whose own **Font** (the Sections page) is global (all
  of them, until you give one its own): **System font** (the usual one), one of the fonts
  TurboHUD comes with (**Barlow Condensed**, **BBH Bogle**, **Bebas Neue**, **Bungee**, **Inter**,
  **JetBrains Mono**, **Orbitron**, **Oxanium**, **Rajdhani**, **Roboto**, **Saira**, **Teko**: free fonts, always in the list, never in your fonts folder), or a font of
  your own. **Add font...** opens a file window: choose a font file (`.ttf` or `.otf`) and it is copied
  into the **`customization/fonts`** folder (beside `customization/display_presets`, section 5)
  and used at once; your own file stays where it was. **Fonts folder...** opens that folder, to
  add files by hand or delete one to remove its font. On Windows move mode stays open behind the
  folder, and is on top again when you click TurboHUD or the game, or close the folder; on the Mac and Linux it ends first. Fonts put
  in the folder by hand show when you come back. Every section's box is fitted to
  the new font at once. TurboHUD draws its text bold, so a font with a bold style looks best;
  letters a font lacks come from the system font. A chosen font whose file is gone shows as
  "(missing)", and the system font is drawn until it comes back.

**Sections**
- **Light tint behind all sections** and **One tint for each group** (Mac and Windows; see section 2).
- **Section borders**: the thin line round each section's panel, off by default. Only the Cockpit style draws one
  (round its dark cards, and the orange outline of its **Penalty** box); Turbo's red line is part of its look and
  stays. Turn it off for every section here, or for one section with its own **Border** in move mode. Updating from a build of 12 December 2026 turns it off once, as
  those builds saved it on; turned on again after that, it stays on.
- **Tint strength**: a slider for how strong the tint behind the sections is, and the panels of the
  Broadcast, Cockpit, Broadcast Pro and Turbo styles too (also the group tints). In the middle ("as made") everything looks
  as it was designed; to the left lighter, clear at the end; to the right darker, solid at the end. It
  goes in whole percent: drag it, or use the **−** and **+** buttons beside it or the arrow keys for
  1% at a time (hold a button to keep going); a click beside the handle, or Page Up and Page Down,
  moves it 5%. It changes at once and is kept; the **Tint** of each section still turns it on or off,
  and a section given its own strength (its **Tint %**, **Global** unticked) keeps that one.

### Colours

**Style colours**
- **Colours of:** the HUD style whose colours you choose (Broadcast, Cockpit, Minimal, Broadcast Pro or Turbo;
  Classic's colours are **Text**, **Highlight** and **Outline** below). It shows the global style's at first.
  Every section drawn in that style, global or its own, takes them.
- **Palette:** ready-made colours for the style: **As made** (its own), the motorsport ones (**Scarlet**,
  **Racing blue**, **Racing green**, **Papaya**, **Champagne**, **Graphite**), then after a line the neon ones,
  as the window's themes (**Ice**, **Deep blue**, **Ultraviolet**, **Synthwave**, **Hot pink**, **Redline**,
  **Blaze**, **Afterburner**, **Neon city**, **Acid**, **Toxic**, **Circuit**). Each is an accent and a near-black
  panel of the accent's hue, so the neon glows without looking loud. The dots beside each name show its panel
  and its accent.
- **Accent:** and **Panel:** swatches mix your own: the accent colours the heading strips, the banners' blocks, the
  rails, slashes and thin lines (Turbo: the red lines and the LEADER and BATTLE blocks; Cockpit: the cards' thin edge and the clock's dot; Minimal: its lines), the panel
  the dark boxes behind the sections (Broadcast Pro's lower bar modules and column headings a little
  lighter). Minimal has no panel: its **Panel** swatches are greyed out. A mix that is no palette shows as **Your
  own mix**. **Reset** puts the style's own colours back.
- A block with white text on it (a heading strip, the P1 block, a banner's title) takes a deeper tone of a bright
  accent, so the text always reads: neon yellow turns gold there, while the thin lines keep the neon. The colours
  that mean something stay in every palette: the fastest lap's purple, green for gaining, red for losing, the
  yellow and blue flags, and the penalty's orange. **Colour-blind friendly colours** change those as before; an
  accent you choose stays as chosen.
- Each saved layout keeps the styles' colours it was saved with and brings them back when loaded (a layout saved before
  leaves the colours as they are), and so does a layout file you export or a design you save. Undo does not take
  back a colour change: pick the palette again.

**Text colours**
- **Text**, **Highlight** and **Outline**: the colours of the text, of the highlighted
  parts (your own row, headings) and of the thin outline that keeps text readable over
  the game. **Reset colours** puts the defaults back.

**Colour-blind friendly colours**
- **Off** (the default: TurboHUD's own colours), **All sections** or **Chosen sections**. In
  colour-blind friendly colours, green turns sky blue, red orange, the fastest lap's purple reddish purple, and
  yellow and dark yellow change a little, so the colours that tell gaining from losing, full from low or
  the fastest from your own best stay apart with the common kinds of colour blindness. The bars, the
  delta, the sector bars, the radar and the track map's dots all follow, and so do the car classes'
  colours in a multi-class race (the class lines such as GT3 and GT4 in the **Standings**, the class
  names and the class strips: each category gets a colour of the palette of its own, so the classes
  stay apart; on the **Radar** the other classes' cars too), and the HUD styles'
  details: the red strips, lines and banner blocks of **Broadcast**, **Broadcast Pro** and **Turbo** turn blue, the **Minimal** style's
  yellow line the palette's yellow. The **Blue flag** and the
  **Yellow flag** keep their colours whatever you choose.
- With **Chosen sections**, tick the sections to draw in colour-blind friendly colours (a tick for each section
  but the two flags). The ticks show only then, and are kept for next time.

**TSU Legacy colours**
- **TSU Legacy colours**: the bars of **Vehicle status**, **Fuel**, **Tire wear** and **Health** in the
  colours of TSU's own HUD, each value in its own colour whatever is left: **Health** red, **Tires** teal,
  **Fuel** olive yellow (shown below the tick). Off: TurboHUD's green, yellow and red. Where a section
  is also in colour-blind friendly colours, those win.

### Each section's options

Each section's own options are on its card on the **Sections** page of move mode's panel, under
**Options**, below its style, place, tint and text: click the section's name in the list, or the
section itself on the screen. They are there whether the section is shown or not. (Where a section
has no card, such as the Compass where TurboHUD cannot read the car's heading, its options are on a
**Section options** page instead.)

**Standings**
The **Arena standings**' card on the **Teams & Arena** page has the same options for arena events, but for **Lap**, **Gap**, **Best**, **Last** and the **Leader row**, each apart from these (only the
controller button is one for both). In the laps' place it has **Event columns** (section 3), on by default, also in its narrow view.
- **Classes in the standings:** in a race with car classes, the standings grouped by class.
- **Clan tags in the standings:** in a race without classes, each driver's clan tag in a column of its own.
- **Team colours from clan tags:** on by default. In a race without classes, drivers who share a
  clan tag (in any case: `abc` and `ABC` are one team) get a colour of their own: their tag in the
  Standings and Nearby cars, and in the Broadcast styles a strip at the left of their row, in Cockpit
  their position badge. A tag nobody else has stays as it was; a tag keeps its colour from race to race.
  With classes, the classes' colours instead; in a team event TSU's teams and their colours (**Team events**).
- **Tire wear in the Standings:** off by default. On, each driver's tire ring in the Standings is lit only as far
  round as their tires have left (the worn part faint, growing clockwise from the top as a clock's hand), as on TV
  timing screens. No numbers. Only in events with tire wear. Nearby cars has its own (below).
- **Overtake arrows in the Standings and Nearby cars:** on by default. When a driver's place changes, their
  position number turns over to a green arrow up or a red arrow down for 3 seconds, then back to
  the new number (section 3, Standings), in the Standings and in Nearby cars alike. Off, the number simply changes.
- **Three-letter names in the Standings (F1 style):** off by default. Each driver by a code of three
  capitals, as F1 shows them (VER, HAM): the first three letters of the surname (the last word of three
  letters or more) or of a one-word name, accents dropped and digits read as letters (R0cket: ROC); where two
  drivers would get the same code, one gets another (the first name's initial and two of the surname, or the first
  letter and two later ones), so no two are alike. The Standings' box narrows to the codes. Your own codes come
  first: TurboHUD reads (never writes) the list your post-race report TurboMetrics keeps,
  `Documents\TurboMetrics\driver_codes.txt` (or in the folder `TURBOMETRICS_FOLDER` names), one driver a line,
  the code first (`SUN  Lea Sun`); a change there shows at once.
- **Columns:** **Flag**, **Places +/-** (the places won or lost since the grid; off at first), **Sectors** (each driver's sectors while hotlapping; off at first), **Lap** (the lap each driver is on), **Tire**, **Fuel** (each driver's fuel
  as a bar beside the tire; off at first), **Gap** (to the
  car ahead; while hotlapping, to the fastest lap), **Best**, **Last** (the last lap), **Class code** and **Overall place** (in a race with
  classes), **Points** (in a session of several events, from each driver's finish; in a team battle, each driver's battle points), **Session place** (in such a session, the place in it if the event ended now; off at first): which columns the standings show. The place and the name always show. Each
  column left out makes the box narrower. **Class code** and **Overall place** are greyed out
  while **Classes in the standings** is off, as they show only in a race grouped by class; they
  keep their tick for when it is on again. **Classes in the standings** is what groups the race
  by class; **Class code** only shows each driver's class after the name, the class lines
  dividing the list either way. A saved layout keeps the columns shown when it was saved and
  loads them again (see the Layouts page, section 4), as do layout files (**Export…**, **Import…** on the Screen page).
- **Narrow view (Ctrl+Shift+S)** and the columns in its row: the Standings with only these
  columns (the place and the name always show), the box as narrow as they need. Tick it, or press
  **Ctrl+Shift+S** at any time, to switch to it; again to go back to the columns above. By default
  only **Gap** is ticked in its row (on the Arena standings' card, **Event columns**). It is the same for every saved layout; a saved layout keeps the columns
  above, not these.
- **Controller button for the narrow view** (none at first): a button of your controller
  that does the same as **Ctrl+Shift+S**. Click **Set…**, then press the button you want within 10 seconds
  (Escape, or **Set…** again, leaves it as it was); **Clear** takes it away again. It works while TSU is in front (on Linux desktops other than Hyprland,
  always). TurboHUD only listens: the game gets the press too, so choose a button that does nothing in TSU.
  On Windows it can be an Xbox-style controller or the Steam Controller of 2026 (its back buttons L4, L5,
  R4 and R5 too), on Linux any gamepad, its buttons shown by number. The triggers and the Steam button
  cannot be chosen. On the Mac it can be most controllers, their buttons named as on an Xbox-style one
  (A is a PlayStation controller's Cross) and shown as **Y (controller)**, and the Steam Controller with its own names,
  as **L4 (Steam Controller)**, but not its touchpads. An 8BitDo Ultimate 2 Wireless by Bluetooth has its extra buttons
  too: **PL** and **PR** on the back, **L4** and **R4** beside the shoulder buttons (its firmware 1.03 or newer).
  An Xbox Elite Series 2 has its four back paddles as **Paddle 1** to **Paddle 4**, by Bluetooth only: by cable alone the
  paddles are no buttons of their own: they send nothing, or with one of the controller's profiles on (its Profile button and
  lights) they copy A, B, X and Y. The cable may stay in to charge it. If a paddle is not named so by Bluetooth, press the
  Profile button until none of the lights is on. Microsoft's Xbox Wireless Adapter (the USB
  dongle) does not work on a Mac.

**Nearby cars**
- **Nearby cars: only the leader and the cars next to you:** on by default: the leader, the car ahead, you and the car
  behind (4 rows). Off, the 3 cars ahead and the 3 behind.
- **Three-letter names in Nearby cars**: the drivers by their codes, as **Three-letter names in the Standings (F1
  style)** makes them (your own from TurboMetrics' list first); either can be on without the other.
- **Tire wear in Nearby cars:** off by default. On, each car's tire ring is lit only as far round as its tires have
  left, as **Tire wear in the Standings** does there. Either can be on without the other. Updated from a
  version with one option for both, it starts as that one was.
- **Fuel in Nearby cars:** off by default. On, each car's fuel left as the same bar as the Standings' **Fuel** column:
  green, then yellow and red when low. Only in events with fuel. Either can be on without the other.

**My laps**
- **Sector bars in My laps:** the small coloured bars, one per sector. Switched off, the box gets shorter by the room
  they took, in every HUD style, with the text as large as before; switched on, it is as tall again.

**Speed and pedals**
- **Gear and revs in the speed section:** the gear above the speed and rev lights below it.
- **Steering in the speed section:** off by default. On, a steering bar below the speed.

**Track map**
- **Other cars on the track map:** every other car as a faint grey dot.

**Race leader**
- **Final lap in the race leader banner:** on by default. The **Race leader** banner also says Final Lap, with the
  leader's name, as the final lap begins. Off, it tells new leaders and the winner only.

**Watched driver**
- **Show the watched driver at once:** off by default. On, the **Watched driver** banner names the
  driver as soon as the camera turns to them, at full strength, like TSU's replays, instead of after
  a second on them and fading in. Flicking through the drivers then names each one.
- **Keep the watched driver shown:** on by default. The **Watched driver** banner stays for as long
  as the camera follows that driver, instead of a few seconds each time, and fades out once the
  camera turns away. Handy with the Standings off, so viewers of a stream always see who is shown.

**Arena watched driver**
- The same two options for arena events, apart from the Watched driver's.

**Vehicle status**
- **Vehicle status gauges one under another:** off by default. In the **Cockpit** style, **Vehicle status**
  shows Health, Tires and Fuel as ring gauges in one panel side by side; on, one under another, its
  box refitted. It changes nothing in the other styles.

**Radar**
- **Show in:** **Cockpit cameras** (the default: only while TSU's camera sits at the driver,
  first person or "CAM 5") or **Every camera** (also the views from behind and outside the
  car, third person).
- **Slipstream cones on the radar:** the slipstream behind each car ahead.
- **Cockpit radar: bands and lines:** on by default: in the Cockpit style, the radar's dark face, the lines across at
  your car's nose and tail and the bands to cars beside you. Off, Cockpit draws the plain radar of the other styles
  (one line down and one across through your car, no bands).
- **Shows a car within:** 0.2 to 3 seconds (0.5 by default); a longer time zooms the radar
  out.

**Yellow flag**
- **Yellow flags:** the **Yellow flag** section and the yellow rings on the track map.
- **Blue frame on the yellow flag:** off by default. On, the yellow box gets a blue frame while both flags are out
  and placed in the same spot. Off, only the yellow box shows there. Flags placed apart are not affected.

**Blue flag**
- **Shows for a car within:** how far behind you a car about to lap you shows the blue
  flag, 1 to 10 seconds (2 by default).

### General

**TurboHUD**
- **Hide the HUD when TSU is not in front:** on by default on Windows and Hyprland, off by default on the
  Mac (not yet tried there). On, the sections draw nothing while another program is in front, as after
  Alt+Tab to a browser or Discord, or on Hyprland on a workspace without TSU, and come back as soon as
  TSU is in front again. TurboHUD's own windows (the settings) count as TSU; move mode never hides
  anything. TurboHUD keeps reading the race meanwhile, so everything is up to date when it shows. Only
  on Windows, the Mac and Hyprland: other Linux desktops do not say which program is in front, and
  the option is not there.
- **Hide TSU's own HUD:** on by default, on Windows and the Mac (not on Linux yet). Once each event (races,
  practice, qualifying, arena events, hotlapping and spectating), about a second after the cars are on the
  grid, or in a race as the lights go out (TSU lets the key go by before), TurboHUD presses Space, TSU's own key for
  hiding its HUD, as you would (or the key you gave that job in TSU's settings, which it finds by itself). It presses only while TSU's HUD shows (Space shows a hidden one again),
  only while TSU itself is the program in front; in a replay too, as Space hides TSU's HUD there as well.
  In a replay on Windows and the Mac, if TSU's replay control bar (pause, play, fast forward) is open, TurboHUD first
  closes it with one left click in TSU, as you would (in the middle of the picture if the pointer is near the
  bar), then presses Space. A click on a closed bar would open it, so it clicks only while the bar is open.
  Press Space to bring TSU's HUD back: TurboHUD leaves it for the rest of that race and hides it again
  in the next. If TSU's HUD still shows after the press, TurboHUD
  presses once more, then leaves that event alone and tries again in the next. Nothing of TSU's settings is changed. On the Mac, macOS lets
  TurboHUD press a key or click only with the Accessibility permission: with this option, the **Auto
  director** or one of TSU's cameras under **While watching** or **Soccer** on, TurboHUD asks for it as it starts (macOS shows its own window). Allow TurboHUD in System Settings > Privacy & Security >
  Accessibility, then quit TurboHUD and start it again. Without it TSU's HUD stays, TurboHUD
  cannot choose or turn TSU's camera, and the first time a key is refused TurboHUD says so in a notice from its menu bar
  icon (**TurboHUD cannot press keys in TSU**, once a session; its tooltip keeps saying it; click the notice to
  open Accessibility), and in the log (`Space not pressed: TurboHUD has no Accessibility permission`). After an
  update macOS may ask again, and an entry already there may no longer count for the new TurboHUD: remove
  **TurboHUD** from the list with **–**, add it again with **+** (from Applications), switch it on, then start
  TurboHUD again. Under these options the General page has **Accessibility settings** (the Mac only), and beside
  it whether TurboHUD's keys are allowed (**Keys for TSU: allowed** or **not allowed yet**, as TurboHUD started):
  it opens System Settings at Privacy & Security > Accessibility and shows TurboHUD in Finder, to drag into the
  list. It only opens them: you allow TurboHUD there, TurboHUD changes nothing.
- **Move mode grid:** the faint grid on the main screen in move mode, to line the sections up; on by default.
- **Speed in mph:** the speed in mph instead of km/h.

**Names above the cars**
- **Names above the cars:** off by default, on Windows and the Mac. On, each driver's place and name stand above their car, with a
  line between them in the team's colour, as in the Standings (the class's colour in a multi-class race, white without a team):
  letters with a thin dark outline and nothing behind them, so they do not block the view. In capture the flag a driver
  carrying a flag has a small flag before their place, in the flag's colour (the other team's with two teams, white
  with more), edged in yellow. The farther a car is from yours, the
  fainter its name, and far away it is gone. From the driver's seat the
  nearest 3 cars in view have one, in the other cameras the nearest 10, your own among them. A name of one of the
  3 nearest cars that would lie over a nearer car's name goes up a line, so two or three cars battling each have theirs; it
  comes back down once there is room. Farther away, a name that would lie over another is left out. Near an edge of TSU's
  picture a name fades out, and in again as its car comes back into view. A name also shows for a car hidden behind a hill or a building.
  The names show only while TSU is in front, not in move mode, and they are the same in every layout. TSU's own names
  come only with its whole HUD, so these work with that hidden. While it is on, TurboHUD reads the game more often; if
  TSU stutters, switch it off. If no names show at all after an update of TSU, TurboHUD needs an update too.
  - **Key for the names above the cars** (Windows, none at first) and **Controller button for the names above the
    cars** (where TurboHUD reads a controller, none at first): pressed in TSU, each turns the names on or off, as the
    tick does. Click **Set…**, then press the key (or, within 10 seconds, the button) you want; Escape stops
    waiting, **Clear** takes it away again. They work while TSU is in front. TurboHUD only listens: TSU gets the key
    or the press too, so choose one that does nothing in TSU, and a key you do not type in its chat.
  - **Three-letter names above the cars:** off by default. Each name above a car is the driver's three-letter code,
    the same one as in the Standings (**Three-letter names in the Standings (F1 style)**, your own codes from
    TurboMetrics first), not the whole name. It works whether the Standings' option is on or off.

**While watching**
- **Let TurboHUD control the camera:** on by default, on Windows and the Mac. One switch over all that touches TSU's camera: the
  Auto director, a click on a driver in the Standings, the three cameras below and a layout's own **Camera** (the Layouts page). Off, TurboHUD never presses a camera
  key; what you chose is kept, greyed out, for when you switch it on again. Turning the Auto director on with **Ctrl+Shift+D** or in the
  icon's menu switches this on too.
- **Click a driver in the Standings to watch them:** on by default, on Windows and the Mac (on the Mac with the Accessibility
  permission, asked for at your first click). While you spectate a race or watch a replay, the driver under the pointer is framed
  in the Standings; a click turns TSU's camera to them, past several cars behind a short black cut. The Auto director then leaves the
  camera there for 30 seconds. It needs TSU in front, its own HUD hidden (**Hide TSU's own HUD**) and a pointer to click with; a driver
  who has finished or is out cannot be picked. Clicks elsewhere go to TSU, and so does every click while you drive, while a replay
  stands paused and in arena events. Off, all of them always do.
- **Auto director: the camera follows the battles:** off by default, on Windows and the Mac (on the Mac with the
  Accessibility permission, as for **Hide TSU's own HUD** above; until it is given, nothing is pressed). While
  you spectate a race or watch a replay, TurboHUD works the camera for you, like a TV director. As it begins it
  presses Shift+5 once, for TSU's camera it works best with, or the camera key you chose instead as **Spectating camera** or **Recording
  camera** below (a camera you choose after that is kept). It turns to
  the battle of the highest place, wherever it is on the track (shown from the car attacking; a group of three or
  more from the car at its front, and from a car that passes it once it has held that place a few seconds), and
  stays with that battle, whatever other battles there are, until it is clear the overtake will not come (its car
  0.5 seconds or more from the cars around it for 5 seconds: the driver got away), until a driver has made a pass
  stick (the new place held for 5 seconds), or once the two have not swapped places for 30 seconds. Then it goes to the next battle, wherever it is, and comes back to
  that one only after a minute. If two cars elsewhere get within 0.1 seconds of each other (an overtake about to
  happen), it goes there at once (after at least 4 seconds on the shot shown) and stays by the same rules. With no battle
  it goes through the field from the top class down (with **Car classes**, in the order of the Standings: the first class from its leader to
  its last car, then the next; in one class, from the leader to the last car), 20 seconds on each, and round
  again, passing by a car shown in the last minute. A pace or safety car is never shown.

  At the finish: from about 30 seconds before the leader crosses the line, a battle on screen stays for as
  long as its fight lasts (also with no swap of places in 30 seconds), else it goes to the battle of the highest place, and
  with no battle at all to the leader. From about 7 seconds out it goes to the leader, whatever else is
  happening. Once the leader is over the line it stays on them about 1.6 seconds, then goes to a battle,
  wherever it is; with none, to a car that is about 7 seconds or less from its own finish (the nearest),
  until it is in, then the next. The seconds come from each car's last lap; in a timed race, the lap in which
  the time runs out is the last. TSU can only go
  to the next or previous car, so a longer move passes the cars in between: TurboHUD fades its own
  black screen in over the game for a moment, makes the move behind it and fades out on the new
  car, like a cut on TV (the HUD stays on top). One car on is a plain switch (if it lands on the
  wrong car, the rest of the move is made behind the black screen). If it still does not get to the car, the black
  screen goes and it stays on the car it is on for about 12 seconds. In Soccer it watches the
  car nearest to the ball instead (another only once that one is clearly closer, and not before about 4 seconds, or 1.5 where
  the play is far away), and after a goal the driver who scored it, while the goal is called out. It chooses only the car;
  the camera is the **Soccer camera** below. In the other arena events (sumo, tag, capture the flag
  and the others) there are no such battles for places: it goes to TSU's next car every 20 seconds. Each shot lasts at least 12 seconds, so the
  camera does not flick about. It turns the camera with TSU's own keys
  for the next and previous car, as you would: Down and Up (one place down or up the race order), pressing
  only as often as there are places between the two cars. If you have other keys in TSU's settings, it finds
  them by itself: it reads TSU's menu up and down keys and Player 1's accelerate and brake keys, tries them
  and Down and Up one after another, and keeps the pair that turns the camera. It can use letters, digits, Up, Down, Home, End,
  Page Up, Page Down and the number pad's digits, without Ctrl, unless the key does something else in TSU while you
  watch (a camera key, for example). On a keyboard that is not QWERTY a letter may not be found. While TSU's own HUD shows it waits, and its log
  says so once (`auto director: waiting: ...`). If a press does not move the camera (TSU's own HUD
  or its replay controls may have taken it), it tries again a few seconds later. TSU's replay controls take the
  keys while they are on screen (clicking into TSU, for example after switching back to it, opens them), so it
  first closes them with a left click in TSU, as you would (in the middle of the picture if the pointer is near
  them or outside TSU), and then presses its keys. It presses only while
  you spectate or watch a replay (never while you drive, nor while the replay is paused), only
  while TSU is the
  program in front and only while TSU's own HUD is hidden (**Hide TSU's own HUD** does that). Turn
  the camera yourself and it leaves it alone for 30 seconds. Switch it on and off quickly with
  **Ctrl+Shift+D** or under **Options** in the icon's menu. With **Keep the watched driver shown**
  the Watched driver banner names each car it turns to. Handy for leaving an AI race running on a
  stream or a second screen.
- **Spectating camera**, **Recording camera** and **Soccer camera** (Windows and the Mac): the camera TSU shows as you begin to watch, so you need not
  choose it each time. **Spectating camera** is for races you spectate, **Recording camera** for recordings (replays),
  and **Soccer camera** for a Soccer match, spectated or in a recording, in place of those two: **0** at first, TSU's own camera for
  Soccer, which looks between the car it follows and the ball. How it looks down and how much it follows the ball you set in TSU's
  camera settings. The line below it says what to type there once:
  **To see the whole pitch, set TSU's own Soccer camera to: Distance 125, Angle 70, Field of view 55** (at first they are 80, 75, 55 in TSU). They suit every screen, 1920x1080 as well as very wide ones, as the picture's
  height is what limits it. Where an edge is still cut off, or on a larger pitch, raise the distance. TurboHUD does not change TSU's settings itself.
  Click **Set…** and press the key TSU has that camera on, **0** to **9**, alone or with Shift, in the number row above
  the letters, not on the number pad. Ctrl+Shift with a number does not work here: those are TurboHUD's own shortcuts
  (Ctrl+Shift+0 to 9 load your layouts). Escape, or **Set…** again, leaves it as it was. TurboHUD presses that
  key once as you begin to spectate or the recording begins, with the Auto director on or off, and leaves the camera
  to you after that, until the next one: rewinding a recording does not press it again. The first two are **Shift+5** until you choose another; **Clear** sets **None**, and
  then nothing is pressed. It never presses while you drive, and it waits while a replay is paused, until TSU is the
  program in front and until TSU's own HUD and replay controls are gone (**Hide TSU's own HUD** does that). If a number
  is no camera's key in TSU's settings, TurboHUD presses the key you gave that camera instead (5: TSU's camera preset 5),
  and for Shift the key you hold for the spectator cameras. With a key it cannot press (Alt, Escape, a mouse button, or
  Ctrl and Shift together) it presses nothing, and its log says so. The three
  hold for every layout without a **Camera** of its own (the Layouts page). On the Mac they need the Accessibility
  permission, as **Hide TSU's own HUD** does.

**Soccer**
- **Soccer: arrow to the ball out of view:** on by default, on Windows and the Mac. In a Soccer match, driving or watching, a ball
  with a point shows at the edge of TSU's picture while the ball is outside it. It points to the ball, straight down where the ball is behind
  you, and says how far it is from your car, or from the one you watch. It goes as the ball comes into view, and shows only while TSU is in
  front, not in move mode. It is the same in every layout, and needs no section to be on.
- **Soccer: sections see-through over the play:** on by default, on Windows and the Mac. In a Soccer match, driving or watching, any
  section turns see-through while a car or the ball is under it, and comes back a moment after they have gone: the Pitch map and
  the Pitch close-up nearly whole, the others, such as the Soccer score, so that they can still be read. One tint behind a group
  goes with them. The Radar and the Compass stay as they are, as they belong round your own car.

**Controller**
- **Rumble on curbs and terrain:** off by default. On, your controller rumbles finely while a wheel is on a
  curb and strongly on terrain, more the faster you drive and the more wheels are on it; only in races, not in arena events such as Soccer. **Rumble strength** sets how
  strongly, 10 to 100% (60% at first). **Try it** (while the option is on) lets every controller feel a curb for a second,
  then terrain, so you can check yours. **Rumble when cars touch** (Windows and the Mac, on by default, with the rumble on) adds a
  short hit on both motors when your car touches another: light for a brush, strong for a hard hit; the next once the two
  have come apart. Not in ghost races, where cars drive through each other.
  **Rumble in Soccer** (on by default, with the rumble on) adds four things in a Soccer match you play: a short beat at the kickoff, as the cars may drive; a strong double beat and a long one
  for a goal of your team, one dull thud for a goal against you; a short knock when you touch the ball, stronger the harder the
  shot; and a soft tick for each of the last 30 seconds of the match or its extra time. It is for Xbox-style, PlayStation, Switch Pro and most other controllers that
  can rumble, and the Steam Controller of 2026. Only the controller you drive with rumbles, only while you drive and
  while TSU is in front: not while spectating, in a replay or paused. A PlayStation controller connected by
  Bluetooth may need Steam Input on for it in Steam; by cable it does not. On the Mac,
  connect an 8BitDo Ultimate 2 Wireless by Bluetooth. On Linux your user must be allowed to use the
  controller, which Steam's own setup usually sees to. It belongs to no layout. While it is on, TurboHUD reads the game
  more often; if TSU stutters, switch it off.

**Messages**
- **Short hints:** on by default (not on Hyprland, where a window that opens would take the keyboard from TSU).
  A line at the top middle of the screen for 6 seconds, only when it helps:
  - **TSU's own HUD is on. Press Space to hide it.** when TSU's HUD was hidden during an event and is brought up.
    (If you gave that job another key in TSU's settings, the hint names that key.)
  - **Auto director is off. Ctrl+Shift+D: the camera follows the battles.** a few seconds after you begin to
    watch a race, spectating or in a replay (Windows and the Mac, where the Auto director works).

  Each shows at most once while TurboHUD runs, and never again once you have hidden TSU's HUD yourself, or used
  the Auto director. To see them again, switch the option off and on.
- **Layout name when it changes:** on by default (not on Hyprland, as above). When a layout loads during an event, by
  its key, your controller's buttons or by itself, its number and name (**Layout 2: Spectator**) show for about 2.5
  seconds at the top middle of the screen. Stepping through several, the line stays and changes with each.
- **How your race went as you finish:** on by default (not on Hyprland, as above). As you cross the finish line, a line at the top of the
  screen for 12 seconds: your place and the places won or lost since the grid, your best lap, and your pit stops with their time
  from the pit's entry to its exit, such as *Finished P4 of 20, 2 places won · Best lap 1:21.569 · 2 pit stops, 48.8 s*. In a race of
  several classes also your place in yours. Only in a race you drive to the finish; the places only when TurboHUD saw the grid.
- **Boosters and missiles as an event begins:** on by default (not on Hyprland, as above). In an event with them, a line at the
  top middle of the screen says for 6 seconds what they do and how many each driver has: **Missiles: damage 50%, no limit** or
  **Boosters: jump, 5 each**. It comes once an event, also in a replay and while spectating.
- **Say when TurboHUD starts:** on by default. At each start the icon shows "TurboHUD is running", with
  the move mode key, as TurboHUD opens no window of its own.

**Starting and quitting**
- **Start TSU with TurboHUD:** off by default (the install window ticks it for a first install). On,
  starting TurboHUD also starts Turbo Sliders Unlimited, as Steam's Play button does, and TurboHUD
  quits about 10 seconds after you close the game, whatever **Quit TurboHUD when TSU quits** says.
  Not when TurboHUD starts at login: only a start by hand starts the game too. With the game already
  running (you closed TurboHUD and started it again), Steam is not asked at all; TurboHUD still quits
  with the game. On the Mac, TurboHUD asks the Steam in the CrossOver bottle that
  has TSU. Nothing of Steam's or the game's settings is changed. TurboHUD has to read TSU live for
  this (on Linux: the launch option), so it shows only then.
- **Quit TurboHUD when TSU quits:** off by default. On, TurboHUD quits by itself once TSU has been
  closed for about 10 seconds, so you need not quit it by hand. Started before TSU, it waits for the
  game as usual; a moment's lost connection while TSU still runs does not count. It goes by TurboHUD
  reading TSU live, so on Linux TSU must be started with the launch option.
- **Start TurboHUD when I log in:** off by default; only in the downloaded app (not run from the source).
  On, the TurboHUD you are using starts when you log in to your computer (Linux: an entry in
  `~/.config/autostart`; Windows: TurboHUD in the user's startup programs; Mac: a login item in
  `~/Library/LaunchAgents`). Off removes that entry.

**Reading the race**
- **Race reads a second:** 20, 10 (the default) or 5. Fewer ask less of the game, but the delta and the
  track map move less smoothly, and a track first learnt at 5 gets a coarser line.

**More**: a new option not placed under a heading yet, when there is one.

Below the list of pages:
- **Car classes**: every car class a clan tag can name, by category in its colour.
- **About**: the name and the version.


## 7. Keyboard shortcuts and commands

| Keys | Does | Where |
|---|---|---|
| **Ctrl+Shift+L** | Move mode on / off | Windows, Mac, Hyprland |
| **Ctrl+Shift+F12** | The same, when another program has Ctrl+Shift+L | Windows, Hyprland |
| **Ctrl+Shift+1** to **Ctrl+Shift+9**, **Ctrl+Shift+0** | Load the layout you gave that key on the Layouts page | Windows, Mac, Hyprland |
| **Ctrl+Shift+S** | The narrow view of the Standings (in an arena event: the Arena standings) on / off | Windows, Mac, Hyprland |
| **Ctrl+Shift+D** | The **Auto director** on / off (it works the camera on Windows and the Mac) | Windows, Mac, Hyprland |
| **Ctrl+Shift+Q** | Quit TurboHUD | Windows, Mac, Hyprland |
| **Arrow keys** (Shift: 10 px) | Nudge the selected section | move mode |

They work while you play. If Ctrl+Shift+L does nothing on Windows, another program has it
(AMD Software: Adrenalin Edition does by default): see `Quick Start.txt`.

**A key of your own.** TurboHUD's keys are fixed. If another program has one of them, or you
want a different key, put the command for it (the table below) on a key of your choice:
- Windows: in AutoHotkey, or your keyboard's or mouse's own software, run
  `"%LOCALAPPDATA%\Programs\TurboHUD\TurboHUD.exe" --standings` (the installed TurboHUD; else
  `TurboHUD.exe` where you unpacked it).
- Mac: in the Shortcuts app, a shortcut with **Run Shell Script**:
  `/Applications/TurboHUD.app/Contents/MacOS/TurboHUD --standings`, then give it a key.
- Linux: in your desktop's own keyboard settings, `TurboHUD --standings`.

On Hyprland (for example Omarchy), TurboHUD adds these keys to Hyprland while it runs and
takes them away when it quits. Only keys nothing else uses: where your own setup already has
Ctrl+Shift+L, TurboHUD takes Ctrl+Shift+F12 for move mode, and a key you use for something
else stays yours (TurboHUD's log names it). Your Hyprland files are not changed; after a
reload of Hyprland's settings (Omarchy does one when you change the theme) TurboHUD adds
the keys again within a moment.

Other Linux desktops (KDE, GNOME ...) have no shortcuts in TurboHUD. Use the icon's menu, or
these commands, which you can put on keys in your desktop's own keyboard settings. They work
on every system and tell the TurboHUD that is running what to do:

| Command | Does |
|---|---|
| `TurboHUD --toggle` | move mode on or off |
| `TurboHUD --move` / `--lock` | move mode on / off |
| `TurboHUD --settings` | move mode, with the panel's Look page open |
| `TurboHUD --preset 1` | load the layout with that key (0 to 9) |
| `TurboHUD --standings` | the narrow view of the Standings (in an arena event: the Arena standings) on or off |
| `TurboHUD --director` | the Auto director on or off |
| `TurboHUD --quit` | quit TurboHUD |
| `TurboHUD --install` | start with the install window, also after **Don't ask again** (quit a running one first) |
| `TurboHUD --uninstall` | uninstall the installed TurboHUD after asking, optionally with your settings (quits a running one first) |

On Linux, live race data needs TSU started through TurboHUD: `TurboHUD --launch-option`
prints the line for TSU's Launch Options in Steam (see `Read Me First.txt`).


## 8. Files, and reporting a problem

TurboHUD writes only its own files, in its settings folder:
- Windows: `%APPDATA%\TurboHUD`
- macOS: `~/Library/Application Support/TurboHUD`
- Linux: `~/.config/TurboHUD`

There you find `settings.json` (your layout, each HUD style's own layout, saved layouts, colours and options,
and the panel's theme, size and place), `tracks/` (the
learnt track maps), `arenas/` (the learnt arenas), `bestlaps/` (your saved best laps and the fastest seen, only their times), `flags/` (TSU's flag pictures, read from your copy of the game and made
small), `cars/` (TSU's cars from above, drawn from your copy of the game), and the logs: `turbohud.log`, `turbohud-previous.log` (the start before), plus `bottle_reader.log` on the Mac and
`memory_probe.log` on Linux. Beside TurboHUD (or in that folder, as section 5 says: so on the Mac
with `TurboHUD.app` in Applications) it makes
`customization/`, with your layouts in `display_presets`, your fonts in `fonts` and your images in `images`. It writes
nothing into the game's folders.

To report a problem, choose **Report a problem…** in the icon's menu: **Open log folder** opens the folder above. Send `turbohud.log`
to CyberPunk_42 on Discord as a direct message, right after it happened, with what you did and what you saw. Do not post it in public, such as in a
GitHub issue. Each start makes a new one and keeps the one before as `turbohud-previous.log`: if you have started
TurboHUD again once since, send that one; after two starts it is gone. The logs can hold player names and
folder names: look through them first if you like. An error inside TurboHUD is in it too, once. Every 30 seconds in a race the log says
how much memory TurboHUD uses and where (`memory:` and `memory parts:`). If it keeps growing,
start TurboHUD with `TURBOHUD_TRACE_MEMORY=1` set (on Linux and the Mac
`TURBOHUD_TRACE_MEMORY=1 sh run_turbohud.sh`): the log then also names the places in TurboHUD
whose memory grew (`memory grew:`). TurboHUD runs a little slower with it.

**Licence.** TurboHUD by CyberPunkk42, Copyright (C) 2026 CyberPunkk42, is free software under the GNU
General Public License version 3 (`License.txt` beside the program), with the additional terms in
`Notice.txt`: you may use, share and change it; a changed version stays open source under the same
licence, keeps the credit "TurboHUD by CyberPunkk42", says that it is changed, and uses another name
than TurboHUD. It comes with no warranty. Ideas and improvements are welcome in its repository
(CONTRIBUTING.md there). `Third-Party Notices.txt` and the `licenses` folder name the
other software in the download (Qt, Python, the fonts) and their licences.


## 9. Live race data on each system

TurboHUD only reads the game, and each system allows that in its own way. It never pauses the game
or changes it. How it works, and what it does to RAM and the game, is in `docs/HOW_IT_WORKS.md` in
TurboHUD's repository.

**Linux.** Linux lets a program read another program's memory only if it started that program. So
TurboHUD's small memory probe starts TSU: then it may read TSU's memory, and nothing else's, with no
sudo and no change to the system.
1. In Steam, right-click Turbo Sliders Unlimited > **Properties** > **General** > **Launch
   Options**, and enter the line for your TurboHUD. The install window shows it with a **Copy**
   button, and `TurboHUD --launch-option` prints it, for example
   `"/home/<user>/.local/share/TurboHUD/TurboHUD" --probe %command%` (enter it again if TurboHUD
   moves).
2. Start TSU from Steam, and start TurboHUD (before or after; it finds the game).
3. The race sections appear when the cars stand on the grid, before the lights; in the menus, the
   lobby and while a race loads only the clock shows (hover over the TurboHUD icon to see what it
   waits for). They stay after you finish until the race is over.

Clear the launch option to start TSU without the probe, and before you uninstall TurboHUD: while it
names a TurboHUD that is gone, Steam cannot start the game. The probe writes what it did to
`~/.config/TurboHUD/memory_probe.log`.

**macOS.** TSU runs in a CrossOver bottle, and macOS lets no Mac program read its memory. A Windows
program in the same bottle may, so TurboHUD runs a small read-only reader there (a Windows program
written in Rust, inside the app); nothing is installed into the bottle, and there is no launch
option. Start TSU in CrossOver and TurboHUD, in either order; online, finding the race takes about
5 s after the event starts.
- If TSU stutters, set the graphics of its bottle to D3DMetal in CrossOver and restart TSU. On the
  one Mac where this was tried, TSU stuttered on the default and ran well on D3DMetal. TurboHUD only
  reads this setting: while it is anything else, `turbohud.log` and the icon's text say so.
- If TSU's bottle cannot be told apart from others, set `TURBOHUD_BOTTLE` to its name.
- The reader's errors are in `bottle_reader.log`, next to `turbohud.log`.

**Windows.** Windows lets a program read another of the same user, so there is no launch option:
TurboHUD starts its small read-only reader (`turbohud-reader.exe`, in the download) beside TSU.
Start TSU and TurboHUD in either order; online, finding the race takes a few seconds after the
event starts (about 6 s at most).

If the HUD lags or TSU stutters, `turbohud.log` shows how long the race reads took, TurboHUD's own
memory, and when each search ran. The next start makes a new one and keeps this one as
`turbohud-previous.log`.

**Linux desktops.** On Hyprland (for example Omarchy) TurboHUD asks Hyprland to float and pin its
own windows above the game, without a frame and without taking the keyboard focus, and adds its
shortcuts while it runs (section 7); your Hyprland files are not changed. On X11 Qt keeps it on top.
On other Wayland desktops (KDE, GNOME ...) TurboHUD runs through XWayland, where those desktops keep
a window on top (not yet tried there; `TURBOHUD_PLATFORM=wayland` keeps Wayland). Where the desktop
has no tray, TurboHUD starts in move mode, so **Quit TurboHUD** on its panel quits it.

To have a key of your own for a command (section 7), bind it in your desktop's key settings
yourself, on a combination that is still free (on Hyprland `hyprctl binds` lists the taken ones).
On Omarchy, whose bindings are in Lua, a line in `~/.config/hypr/bindings.lua`:
`o.bind("SUPER + SHIFT + H", "TurboHUD move mode", "/home/<user>/.local/share/TurboHUD/TurboHUD --toggle")`.
With a classic `hyprland.conf`:
`bind = SUPER SHIFT, H, exec, /home/<user>/.local/share/TurboHUD/TurboHUD --toggle`.

**The look by hand.** In `settings.json`, `theme` sets the text colour, accent colour, outline colour
(`#rrggbb` or `#rrggbbaa`) and `scale` (0.5 to 3). The colours are also on the **Colours** page; `scale` is only here. Change it while TurboHUD
is closed.
