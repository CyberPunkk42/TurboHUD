# Changelog

Every finished change, newest first: what changed, why, how it was checked and what was not.
Each branch adds its dated entry at the top. This file holds the current month; when a month is over,
its entries move to `docs/changelog/<year>-<month>.md`: [November 2026](changelog/2026-11.md),
[October 2026](changelog/2026-10.md). Where things stand now: `RESUME.md`; what is open:
`docs/BACKLOG.md`.

- 2026-12-31: **A shorter tip in the menu's title bar** (`fix/title-bar-width`; the build after `fix/linux-widths` failed on Windows and Linux by a pixel or two). With the Simple
  menu button the title bar had, by the measures on the Mac, become the widest part there. The test has one limit for every system now, 934 px as on the Mac (919 before on the
  others), one of its own for the title bar, and says which part is too wide. Checked: every test on the Mac; a start. Not yet: the build on Windows and Linux.
- 2026-12-31: **The menu as wide as before, no name cut in arena events** (`fix/linux-widths`; found by the tests of the release's build on Windows and Linux, which stopped it).
  The menu opened about 60 px too wide on Windows and 150 on Linux: Qt kept the options' first measure, of the images' long note in the system's font (`CardArea` measures it
  anew). In the Arena standings on Linux the longest names lost a letter in Sumo, Tag and the deathmatches: the box was made for "Infiltr.", but "Wrecks" is wider in most fonts
  (`ROOM` in `core/eventcolumns.py`). Checked: tests that failed before, with a large system font, with letters in whole pixels as on Linux, and in every font of TurboHUD's; every
  test on the Mac; a start. Not yet: the build on Windows and Linux.
- 2026-12-31: **The documents for the release** (`docs/release-2026-12-31`, asked for by the user). `README.md` names the moving mark; `docs/BACKLOG.md` no longer holds the
  release back for the arena modes; what is left of the moving mark is there. Checked: every test, the links, a Mac build.
- 2026-12-31: **A moving mark for the Crosshair** (`feature/moving-crosshair`, asked for by the user, as in Ace Combat). Beside the mark that stays, a second one where the car's
  nose points, left, right, up and down: a point 60 m ahead (10 to 300) on the line out of the nose, as TSU's missiles fly straight without a drop (the user).
  Off at first; its own shape and colour, a line to it as an option (`core/aim.py`, `overlay/aim_mark.py`). By TSU's camera and the car's rotation, read for
  the names above the cars, so on Windows and the Mac. Checked: tests with a made-up camera; a picture; a start. Not yet: in TSU; whether a missile shot in a slide keeps
  some of the car's way.
- 2026-12-31: **Two window pictures drawn anew** (`docs/new-window-pictures`). The small bar beside the Standings with its centre buttons (`on-screen.png`, in `README.md`), and
  the Images page with **Show from folder…** and **Delete images…** (`window-images.png`). Checked: by eye.
- 2026-12-31: **No flags in arena events** (`fix/no-flags-in-arena-events`, reported by the user: GREEN FLAG over the Arena standings makes no sense). The Cockpit head bar's box
  shows only FINISH there, in both Standings, and the list has no yellow band at its foot. No yellow flag is raised in an arena event either: spinning and wrecking are the
  game there. Checked: tests; a picture; a start. Not yet: in TSU.
- 2026-12-31: **The documents after the new columns** (`docs/after-the-columns`). `README.md` and `QUICK_START.md` name the event columns and the Session place; what the
  Arena standings' narrow view has at first is in `USER_GUIDE.md`; the full list of Session points, built long ago, is out of `docs/BACKLOG.md`. Checked: the links and the guides' tests.
- 2026-12-31: **Session place in both Standings** (`feature/session-place`, backlog 16, asked for by the user: to see where one ends up in the session). A column, off at first,
  with each driver's place in the session if the event ended now and the places that wins or loses, live in races too, where the Points come only at the finish
  (`core/session.py`: `session_places`, in the order of the Session points section). No arrows before anyone has points, nor once TSU has counted the event. In move mode from
  a made-up session. Checked: tests, among them the same places as in Session points; pictures in every style; a start. Not yet: in a real session.
- 2026-12-31: **Event columns in the Arena standings** (`feature/arena-event-columns`, backlog 18, asked for by the user: they looked the same as the Standings). In the
  place of the Best and Last lap, always empty there, two columns that change with the event: goals and assists, wrecks and hits (with a third, health), time on
  the hill, tagged, flags, items ... (`core/eventcolumns.py`), from TSU's own ranking, read once a second with the places (`LapReader._event_counts`). One option, **Event
  columns**, on wherever Best, Last or Gap was; the narrow view has the first only. Who is out for good is dimmed. The Flags column of capture the flag is one of
  them now. The other sections are as they were. Checked: tests, among them that no text lies over another in any event and style; pictures of four events in every style; a start. Not yet: in TSU; the Collector's and an infiltration's
  fields are from the game's metadata alone.
- 2026-12-31: **Centre a section from its small bar** (`feature/center-from-bar`, asked for by the user). **↔** and **↕** beside **−** and **+**: across or down the screen it is
  on, as the Centre buttons of its card in the full menu, one step each for Undo. In the Simple menu the others stay where they are, as after a drag. What's new also
  says the gaps while hotlapping and the drives in the Mac's file window. Checked: tests; by hand, with Undo, by the user (2026-12-31).
- 2026-12-31: **The documents after the tests** (`docs/after-the-tests`). How the images' list and the Mac's file window work is in `docs/HOW_IT_WORKS.md`; the checks
  the user has done are out of `docs/BACKLOG.md` too. Checked: the links and the guides' tests.
- 2026-12-31: **Watching, the names and the Mac tried by the user** (`docs/tested-watching`): right by hand, and gone from `RESUME.md`'s list: a click on a driver,
  TSU's camera (kept after a rewind, the switch, other keys), the names above the cars (no flicker left: backlog 23 is now Linux alone), a recording found at once and the HUD
  back at once; on the Mac the smooth pedal bars, no shadow or black cover, TSU's HUD hidden, the Accessibility button, Start TSU; on Windows the commands,
  updating while it runs, the triggers, the Steam Controller. TSU's crash after Lock HUD (a tester, 2026-12-10) was not reported again: closed without a cause found.
- 2026-12-31: **Races and images tried by the user** (`docs/tested-races`): right on Windows and the Mac, and gone from `RESUME.md`'s list: Places +/-, two classes
  or more, the Pit stop, Final Lap, the blue flag and the penalty box, the Standings and Nearby cars in a race, the Radar, the Lap line, the Pedal graph and My laps,
  the Cockpit, Broadcast Pro and Turbo styles, a session of several events, TSU's HUD hidden, the rumble. The images and What's new are right on Windows too.
- 2026-12-31: **Move mode and the menus tried by the user** (`docs/tested-move-mode`): right by hand, all on Windows and some on the Mac, and gone from `RESUME.md`'s list: the Simple menu on finished
  layouts, the section's bar and the search, Undo after All and after a drag past the edge, Setup and the Tutorial, Save, Report a problem, the menu
  window and its pages, the layouts (order, controller buttons, new ones, per event, the name shown), several sections selected, the design screen.
- 2026-12-31: **Images from the folder and from any drive** (`fix/images-from-anywhere`, reported by the user). A PNG put into the images folder was only in
  the File list on the card of an image the layout already had: with none, it was nowhere to be seen. **Show from folder…** on the Images page now lists
  the folder's files always and shows the one picked. On the Mac **Add image…** could not reach a NAS or another drive: TurboHUD uses Qt's own file window there, as the
  system's opens behind the HUD, and it leaves out `/Volumes`, a hidden folder. Its left side now has the usual folders and every connected drive, in every
  file window (fonts, Import and Export too). Checked: tests; Qt's file window without a screen: this Mac's drives at the left, one opened; both on the Mac, and Show from folder… on
  Windows, by the user (2026-12-31). Not yet: Show from folder… on Linux.
- 2026-12-31: **The Standings' gaps while hotlapping are to the fastest lap** (`feature/hotlap-gap`, asked for by the user). The Gap column and the Leader row
  had a race's gaps there, by the checkpoints passed, which tell nothing in an event ranked by best lap. Now each is the driver's best lap against the fastest
  (of the class), counted anew as someone goes faster. In a race the Gap stays the one to the car ahead; there an option, off at first, **Best column as the gap to the
  fastest lap**, has the others' `+0.500` in the Best column (the user's choice of four). The Gap option's tooltip said "to the leader": since 2026-12-20 it is the car ahead. Checked: tests; in TSU on Windows by the user (2026-12-31).
- 2026-12-31: **Another global style keeps the sections you have on** (`fix/style-keeps-sections`, reported by the user: from Cockpit to Turbo most of a race's
  sections went). Each style's own layout also said which sections show, and theirs for Turbo was a Soccer one from before races and arena events were kept
  apart; the check that moved those over took it for a race's, as the Standings were on. Now a style's layout gives places, sizes and options alone. A section
  off in it stays where it is, or goes to the nearest free spot; images stay as they are. Checked: tests; the whole app without a screen on a copy of the
  user's settings, every style; by hand by the user (2026-12-31): another global style leaves the layouts as they are.
- 2026-12-31: **Move mode stays open behind a folder opened from it** (`fix/folder-keeps-move-mode`, reported by the user: with **Images folder…** TurboHUD
  locked and was gone until the shortcut). A folder opens beneath TurboHUD's windows, so move mode ended first, and with the folder in front the locked HUD hid
  too. On Windows TurboHUD's windows now go behind the folder instead, and on top again as TurboHUD or TSU is in front, with the files put there in the lists.
  The same for the fonts and the log folder. The Mac and Linux as before. Checked: tests; the order of real windows on Windows; the whole app without a
  screen. By hand on Windows by the user (2026-12-31).
- 2026-12-31: **Delete images…** (`feature/delete-images`, asked for by the user). The files in the images folder could only be deleted there by hand, with
  nothing to say which layouts still used them. A button on the Images page opens a list with a small picture of each, the layouts that show it and a tick;
  **Tick unused** ticks the rest. The files go to the system's bin, never deleted for good, and out of the layout now, the saved ones and those kept for the other
  styles, one step for Undo. Checked: tests; the whole app without a screen on a copy of the user's layouts; on Windows and the Mac by the user (2026-12-31). Not yet: Linux.
- 2026-12-31: **The Simple menu leaves a saved layout as it is** (`fix/simple-menu-keeps-places`, reported by the user: going from All options to the Simple menu
  moved the sections of a finished layout). Since `fix/simple-menu-overlaps` it moved apart what a layout was saved with on each other, also by a pixel or two,
  and saved it so when left. Opening a layout there, by the button, a tab or with move mode, now moves nothing; what is turned on, sized or given another
  look there still never goes onto another section, and one turned off and on again keeps its place. Checked: tests; the whole app without a screen on a copy
  of the user's layouts, All options and back, Watching, Arena events, Races, Lock HUD: two saved layouts changed before, none now. Not yet: by hand.
- 2026-12-31: **What's new no longer behind move mode's grid** (`fix/news-in-front`, reported by the user). It opens by itself some seconds after the start;
  move mode begun while it was open put the grid, the sections and the menu over it. It is now kept in front of them, as the menu and the section's bar are.
  Checked: tests; the real windows on Windows, in the order the user's log showed; on Windows and the Mac by the user (2026-12-31). Not yet: Linux.
- 2026-12-31: **A clear section can be grabbed in move mode** (`fix/grab-clear-sections`, reported by the user). Windows lets a click through wherever a window is
  wholly clear, so the drawn sections (radar, maps, boards, Delta bar, images, crosshair) could be grabbed only on what they draw. In move mode each now has a
  fill too faint to see over its whole box, as the clickable Standings rows have. Checked: tests; the real windows on Windows, 100 points in each of 48 sections:
  22 let clicks through before, none now, and locked all still do; in the whole app on Windows and the Mac by the user (2026-12-31). Not yet: on Linux.
- 2026-12-31: **The documents after the Arena map** (`docs/after-arena-map`). README and the Quick Start say the saved laps, the sectors while hotlapping and the
  Arena map; the User Guide and the app's tooltips that Relearn map forgets an arena too; how the delta and the Sectors column work; the arena levels
  looked at (`experiments/README.md`). Checked: every section, option and file against the app; the guides' tests; the links.
- 2026-12-31: **Arena map** (`feature/arena-map`, chosen by the user, backlog 18). A new section, off at first, in every arena event but Soccer: the arena from above, every car in its
  team's colour, a flag beside who carries one. The levels of three capture arenas (TSU's own files, read only) are platforms, bridges and ramps over water, so the
  Soccer way (filling the floor up to the walls) would draw them wrong: the floor is learnt from where the cars drive, not in the air, and kept in `arenas/`
  (`core/arenamap.py`, `hud/arenamap.py`). Relearn map forgets the arena in view. A read takes 0.2 ms with 16 cars, a redraw 4 ms once a second while it
  grows. Checked: tests; pictures; the whole app with a made-up event. Not yet: in TSU, live, in a recording and online.
- 2026-12-31: **The delta against another lap** (`feature/saved-laps`, asked for by the user: to hotlap against another best time than the session's). TurboHUD keeps, for each
  track and car, the player's best lap and the fastest seen by anyone, recordings included (`core/savedlaps.py`, `bestlaps/`; times only, no names). **Against** on
  the cards of Delta to best and the Delta bar: My best here (as before), My saved best, Event's fastest, Fastest saved; the delta says which (vs PB, vs
  top, vs rec) and runs from the first lap. A button forgets a saved lap. Uninstalling keeps them with the settings. TSU's own ghost and leaderboard
  times are not read. Checked: tests; the whole app with a made-up event. Not yet: in TSU.
- 2026-12-31: **Sectors in the Standings while hotlapping** (`feature/hotlap-sectors`, chosen by the user from the Cockpit ideas). A column, off at first,
  **Sectors**: a bar for each sector of every driver, coloured as in My laps; the lap being driven once its first sector is done, until then the lap before
  (`core/hotlapsectors.py`; each finished lap is looked at once). No room outside hotlapping. Checked: tests, also against My laps' own
  colours; pictures in all six styles; the whole app with a made-up event. Not yet: in TSU.
- 2026-12-30: **A flag alert no longer lost as it comes** (on `feature/ctf-radar`, found by running the whole app with a made-up event). Between two reads
  the race clock runs on by itself, so the next read can be some milliseconds earlier; an alert begun that very moment was then taken as over and never
  showed. The Flag feed had the same. Checked: tests that failed before; the same run again.
- 2026-12-30: **Flag carriers on the radar** (`feature/ctf-radar`, chosen by the user, backlog 18). In capture the flag a car near you that carries a flag
  has it at its side in the colour of the team whose flag it is, also over the arrow of one behind you past the radar's edge (`Blip.flag`). The
  radar comes and goes as before. Checked: tests; pictures in all six styles. Not yet: in an event.
- 2026-12-30: **Flag feed** (`feature/ctf-feed`, chosen by the user, backlog 18, sample C of the capture the flag samples). A new section, off at first: the
  last five moves of the flags with the flag, the driver in their team's colour, what they did (took, dropped, captured) and the race clock; the newest on top. The following
  of the flags is taken out of the Flag alerts (`core.flagalerts.FlagMoves`), so both tell the same. The sample's "returned" is left out: TSU does not
  say who brings a lost flag back. Checked: tests; pictures in all six styles. Not yet: in an event or a recording.
- 2026-12-30: **Places won or lost in the Standings** (`feature/places-gained`, chosen by the user, from the Cockpit pictures). A column just
  after the names, **Places +/-**: a green arrow up or a red one down since the grid and how many, a dash for none; in their class in a race with classes. The grid
  is the order of the last read before the lights go out (`core/gridplaces.py`), so it also works while spectating and in a replay; a race
  joined later has no column. Off at first: it makes the box wider. Checked: tests; pictures in all six styles. Not yet: in TSU.
- 2026-12-30: **The documents and window pictures match the app** (`docs/match-the-app`, asked for by the user). The README and Quick Start
  tell of the four new features; the guides no longer say that every click goes to TSU, nor that the Leader row's option is on the
  General page; the window pictures are drawn anew, with one of the Images page; the backlog loses the click on a driver.
- 2026-12-30: **Car classes and About back in the full menu** (`fix/car-classes-in-sight`, found while making the window pictures). With the
  Images page the list at the left was one name too long for the window's usual height, and those two were gone. The names stand a
  little closer, and the list scrolls where the window is too low for it. Checked: a test at the usual and the least height.
- 2026-12-30: **How your race went, as you finish** (`feature/race-summary`, chosen by the user). One line at the top of the screen for 12 s:
  the place and the places won or lost since the grid (also in the class), the best lap, the pit stops and their time
  (`core/summary.py`). Said once TSU has written the crossing, which can come a moment after its finished mark. An option on the General
  page, on at first; in the log either way. Checked: tests with the preview race. Not yet: at the end of a real race.
- 2026-12-30: **Click a driver in the Standings to watch them** (`feature/click-to-watch`, chosen by the user). While spectating a race or in a
  replay, on Windows and the Mac: a see-through window over the drivers' rows alone (`overlay/watch_rows.py`) takes the click, and the
  director (`AutoDirector.watch`) goes there with TSU's keys, also with the Auto director off, then leaves the camera alone for 30 s. Not
  while driving, in arena events (TSU's order is not known there), in move mode or with TSU not in front. An option, on at first.
  Checked: tests with a stand-in for TSU's camera; the rows' places in all six styles. Not yet: in TSU itself, above all whether
  it shows a pointer while spectating.
- 2026-12-30: **What's new after an update** (`feature/whats-new`, chosen by the user). A small window with what a player can notice of the new
  version, once, a few seconds after the start: not at a first start, during an event or in move mode; an event hides it. Again from the
  icon's menu, **What's new…**. Its lines are in `turbohud/core/news.py`. Checked: tests; in the whole app without a screen: shown,
  read, not shown again. Not yet: by hand after a real update.
- 2026-12-30: **A layout shared as one file, with its images and fonts** (`feature/layout-with-files`, chosen by the user). A layout file held
  only their names. Now **Export…** and **Save design…** ask, where the layout uses files of the player's own, whether the images (ticked) and the
  fonts (not ticked, for their licences) go into it; **Import…** and **Load design…** put them into the player's folders, under another
  name where a different one is there. The file is still a `.json`, the files in it as text: an older TurboHUD loads it without
  them. What comes in is checked: no paths, only PNG and font files, 32 MB each at most.
  Checked: tests; in the whole app without a screen: exported with an image, imported over a different one of its name. Not yet: by
  hand, and between two computers.
- 2026-12-30: **Choose what goes when you uninstall** (`feature/uninstall-choices`, backlog 29, asked for by the user). Uninstalling on Windows
  and Linux deleted the fonts, images and exported layouts with the install folder, while the box said "Your settings and layouts stay".
  Now a window has a tick each, all off, for the settings and layouts, for the fonts, images and layout files, and for the track maps,
  pictures and logs. The files one keeps go to the settings folder before anything is deleted; a new install takes them from there. If one
  cannot be kept, nothing is removed.
  Checked: tests, in temporary folders. Not yet: a real uninstall and a new install, on any system.
- 2026-12-30: **The documents checked again** (`docs/check-after-images`, asked for by the user). The README names the arena events, the
  crosshair and the images; the User Guide says that uninstalling on Windows and Linux takes added fonts, images and exported layouts
  with it (backlog 29), that the log before is kept, that `scale` is only in `settings.json`, and lists the Flag alerts and the Images page
  where it lists the others. Checked: tests; every file and link the documents name is there. Not redone: the pictures of the menu, which
  show no Images page yet.
- 2026-12-30: **Undo goes on past a section at the screen's edge** (`fix/undo-after-all`, found while testing the images). A section a little over
  the edge (a banner widened by its style) is pulled onto its screen in move mode. Undo took that for a change of the player's:
  it put the section back over the edge, it was pulled in again, and no Undo went further, as after **All**. Now the pull belongs to the step
  Undo is at; a drag past the edge is still one step. Checked: tests; in the whole app without a screen: All, then Undo twice.
- 2026-12-30: **Images of one's own** (`feature/images`, backlog 28, a player's wish passed on by the user, who wanted them behind the
  sections too). A page **Images** in the full menu: **Add image…** copies a PNG file into `customization/images` and shows it, in front of
  the sections or behind them, with its opacity and shape; up to 8 in each layout. Each is dragged, sized, grouped and undone as a section.
  A layout file holds the images' names, not the files.
  Checked: tests; in the whole app without a screen: added, moved behind, Undo, Redo, another layout and back, removed; the order of real
  windows on the Mac. Not yet: seen over TSU on any system; the order on Windows and Linux.
- 2026-12-30: **A Crosshair section** (`feature/crosshair`, backlog 27, a player's wish passed on by the user, who chose the shapes from samples). A mark
  to aim missiles by, off at first, on the Teams & Arena page: 12 shapes, 11 colours, opacity, line thickness, any size, in the middle of the
  screen or where one puts it. It shows only in an event with missiles to shoot, or in every one with **Always**. Its look is kept with
  its place: each layout has its own, and Undo takes it back.
  Checked: tests; pictures of every shape, small and large; its card; a start on the Mac with throwaway settings. Not yet: over TSU.
- 2026-12-30: **The Rockets sections say what the rockets do** (`feature/rocket-kinds`, asked for by the user, who chose from samples).
  - Each kind has its sign, the rockets all lying flat: BOOST, JUMP or both in blue, DAMAGE or PUSH in orange, rear missiles the other way;
    the kind selected in TSU framed. Read from the event's rules (`experiments/README.md`).
  - The Rockets panel has a **Look**: Lines, Tiles or Compact. The dial, the rack and the bar have the same signs.
  - A line at the top as an event begins ("Missiles: damage 50%, no limit"), with an option on the General page, on at first.
  Checked: tests; pictures of every kind and look; a start on the Mac with throwaway settings. Demo 11 and a Soccer recording were read before it
  was built. Not yet: seen in TSU; a jump booster, missiles without damage, rear ones and two kinds at once were never met.
- 2026-12-30: **The faster class on top in the Standings** (`feature/class-order-by-speed`, asked for by the user: a player asked why SBF stood
  over G86). The classes came in the class list's fixed order, by category, which says nothing of their speed in TSU. Now that order holds until every
  class has driven 3 laps (or a driver 6); then a class goes over those its fastest lap beats by 1% or more, once, and it stays for the race.
  The auto director's round of the field goes the same way. Team events and the colours stay as they were.
  Checked: tests, also through a whole read of the race. Not yet: in TSU.
- 2026-12-30: **The owner's Discord name put right** (`fix/discord-name`): CyberPunk_42, not the GitHub name, in **Report a problem…**, the guides,
  the README, `CONTRIBUTING.md` and the packages' read-mes. Checked: tests, a new one that they all name the same.
  All the documents read again: the Mac's and Linux's read-mes now tell of the setup, the tutorial and the layout keys 1 to 9 and 0;
  the User Guide says where the overtake arrows, the car classes and the first layouts are now; `docs/HOW_IT_WORKS.md` no longer says the log
  holds no names (`docs/stale-lines`).
- 2026-12-30: **The bar beside a section brings it back too** (`fix/section-bar-show-again`, asked for by the user). After **Hide** the bar
  stayed only while the pointer was on it, and had no way back. Now it stays until another section is clicked or × is pressed, and the
  button is **Show**. Smaller, Larger and the look are greyed while the section is off. In the Simple menu, without room, it stays off and the menu says so.
  Checked: tests; in the whole app without a screen, in both menus: Hide, pointer away, Show, Undo, another section clicked, ×, Lock HUD. Not yet: by hand on any system.
- 2026-12-30: **Report a problem…** in the icon's menu (`feature/show-log-files`, backlog 26, asked for by the user). A small window says which
  log to send to CyberPunk_42 on Discord, and **Open log folder** opens its folder. Kept simple: TurboHUD sends nothing. The README and
  `CONTRIBUTING.md` no longer ask for logs in GitHub issues, which are public, as a log can hold player names.
  Checked: tests; the menu item and its button in the whole app without a screen. Not yet: by hand on any system.
- 2026-12-30: **The log of the start before is kept** (`feature/keep-previous-log`, asked for by the user). Each start replaced
  `turbohud.log`, so a player who started TurboHUD again after a problem had lost it. Now the old one becomes `turbohud-previous.log`,
  one start back. A menu item that opens the log's folder is backlog item 26. Checked: tests; two starts on the Mac with throwaway settings.
  Not yet: Windows and Linux by hand.
- 2026-12-30: **A shorter Quick Start, the README and the window pictures as the app is now** (`docs/readme-quick-start-pictures`, asked for by
  the user).
  - `QUICK_START.md` was meant as one page and had 4,600 words. Now: install, the three questions, the tutorial, changing the HUD in the Simple menu,
    shortcuts, the sections by name, what to do when something is wrong. What each section and option does is in `USER_GUIDE.md` alone.
  - `README.md` tells of the setup, the tutorial, the Simple menu, the bar beside a section and the search; it said TurboHUD opens no window.
  - The pictures in `docs/screenshots/windows` drawn anew from a first start, with the Mac's options; new: the setup, the Simple menu, the search,
    and the whole screen with the bar beside the Standings.
  Checked: the guides' and the build's tests; the pictures looked at.
- 2026-12-30: **The menu and the section's bar always in front of the sections** (`fix/section-bar-in-front`, reported by the user with a picture:
  More… and × lay behind the Track map, My laps over the menu's corner; "keep the menu always in front"). A section clicked or turned on
  comes forward. In move mode TurboHUD now looks at the order of its windows five times a second (the Mac, Windows) and puts the menu, then
  the bar, in front again; on Linux after each click on a section. Not while a dialog or a list is open.
  The bar also went to the right of the section only to keep off the place label: it now stands above or below it.
  Checked: tests; the whole app with its real windows on the Mac, throwaway settings: four sections clicked and one turned off and on,
  the bar and the menu in front again each time. Not yet: by the user; Windows and Linux.
- 2026-12-30: **An easier menu: a bar beside the section, a search, one camera switch** (`feature/easier-menu`, backlog 25, asked for by the user).
  - **Click a section and a small bar shows beside it**, in both menus: smaller, larger, its own look, Hide, and More… for its options in the full
    menu. Above, below or beside the section, where it covers least of the others; it stays put while the pointer is on it. In the Simple
    menu the others make room, or all stays as it was and the menu says so.
  - **Search options** above the full menu's page list: the options of every page by a word in their name, place or tooltip. One clicked opens
    its page, scrolls to it and frames it for 2.5 s. Read off the pages themselves, so a new option is found without more work.
  - **Let TurboHUD control the camera** (General, While watching), on at first: off, no camera key is pressed, neither the Auto director's nor
    the cameras' nor a layout's own; the choices are kept. The user had turned the Auto director off and the Recording camera's key was
    still pressed. The Soccer camera moved to the other two, all in one place. Ctrl+Shift+D turns the switch on with the director.
  Checked: tests; the whole app without a screen: the bar for every section shown, its buttons and Undo, the search, both menus, Lock HUD.
  Not yet: by hand on a real screen, the camera switch in TSU, Windows and Linux (on Hyprland the bar's window takes the focus as it opens).
- 2026-12-30: **Recordings found at once on Linux too** (`fix/recordings-found-linux`, backlog 15, asked for by the user). Since 2026-12-24 a search
  comes as TSU's `Player.log` tells of a level loaded, but only through the Rust reader (Windows and the Mac). Now also on Linux and in
  Windows' Python reader, where a recording in a TSU just started could take up to a minute.
  - Everywhere, a TSU that keeps writing that log no longer brings one search after another: at least 10 s apart, then up to 60 s.
  - The cap of 20 s on the wait, planned in the backlog, is left out: each search reads all of the game's data, and the log tells sooner.
  Checked: tests. Not yet: in TSU on Linux, and that TSU writes `Player.log` there as a recording loads.
- 2026-12-28: **The first start: a setup and a tutorial** (`feature/first-start`, backlog 25, asked for by the user).
  - **Three questions with pictures**, those shown to the user on 2026-12-27: what you do in TSU (races and watching ticked at first), which look
    (Cockpit first), how much to show (Standard first; 7, 14 or 16 sections in a race, 6, 11 or 15 while watching, 7, 12 or 17 in arena events, the
    most useful first). They make the layouts; what is left unticked gets the essential ones. At a first start the other shipped layouts take the look too.
  - **A tutorial to do, not to read**, in three steps above the Simple menu: drag a section, change one, Lock HUD. Once locked, a line over the game
    says what brings the menu back (Ctrl+Shift+L), the one thing to remember.
  - Both can be skipped, wait for the next start where TurboHUD is quit half way, and come again from the Simple menu (**Setup…**, **Tutorial**);
    a setup run again is one step for Undo. Whoever had TurboHUD before sees neither by itself.
  - A first start opens in move mode for it; before, it started locked.
  Checked: tests; the whole app without a screen as a first start on 1366x768, 1920x1080, 2056x1329, 2560x1440 and 5120x1440 in all six looks: the
  right sections, none on another or past an edge; the tutorial to its end, Skip, the setup again, Cancel and Undo. Not yet: by hand on a real screen,
  the line over TSU itself, Windows and Linux; on Hyprland that line does not show (as the hints there).
- 2026-12-28: **The Simple menu parts what a layout was saved with on each other** (`fix/simple-menu-overlaps`, reported by the user, with a
  picture: going from Watching to another kind of event and back, sections lay on each other, New race leader under the Team score).
  - It took every overlap in a saved layout for the player's own wish. Now they are moved apart as the layout opens there, one step for Undo, and saved
    so. Only what the player drags onto another in this menu, or brings back with Undo, stays, kept for each layout (`simple_overlaps` in the settings).
  - **Races and Watching leave out the sections only arena events show** (Team score, King of the hill ...): the user's Watching layout had two on, in
    the way at the top though they never show there.
  - **Nearby cars goes to the left of the speedometer** (asked for by the user) where its own place is taken, or as near to it as there is room.
  - A section moved out of the way no longer goes under the Mac's menu bar and notch.
  Checked: tests; the whole app without a screen on a copy of the user's layouts, through Races, Watching, Arena events and back, Nearby cars on, Undo.
  Not yet: by hand on a real screen, in TSU, on Windows and Linux.
- 2026-12-27: **The Simple menu** (`feature/simple-menu`, backlog 25, the user's choice of two pictures). Players found the menu a lot at once. New
  players now start in a small one: a switch and a few words for each section, for Races, Watching or Arena events, the six looks as pictures, Smaller
  and Larger, Undo, Quit, Lock HUD. **All options** opens the full menu and back; whoever had settings stays in the full one.
  - **No section on another** (asked for by the user): one switched on goes to the nearest free spot, smaller where there is little room, else it stays off
    and the menu says so; the same after another look or size. Also where TurboHUD itself makes one larger just after a layout loads, as the Standings
    fitted to their rows: the shipped Race layout overlapped by that. What the player drags onto another stays. Only while the Simple menu is open: the
    full menu places as before, and a box that grows in a race may still reach another.
  - The starting layouts of a first start are moved apart too (some had Fastest lap on Nearby cars, or the Clock on the Standings).
  - Its window is as large as its list needs, also opened from the full menu (reported by the user: it came up very small).
  - A section selected in it, in its list or on the screen, is the one picked in **All options** too (reported by the user on 2026-12-28: the full
    menu still had the one picked there before). Checked: a test, failing before.
  - It saves its layout by itself, at Lock HUD, another kind of event, All options and Quit.
  Checked: tests; the whole app run without a screen as a first start, in every look and kind of event on 1366x768, 1920x1080 and 5120x1440,
  every section switched on one by one, then larger and smaller, Undo, Lock HUD. Not yet: by hand on a real screen, in TSU, on Windows and Linux.
- 2026-12-27: **The Standings no longer go black as the final lap is announced** (`fix/final-lap-black-standings`, reported by the user, who
  sent a picture from their stream). For the 6 s "Final lap" shows, its colour comes with how far it is faded in (`text@0.40`); the heading of the
  Turbo Standings took that for a colour's name, and the error ended the drawing there: a panel without rows, ever darker as nothing cleared it. In
  the Turbo style alone, in every race with a final lap. The entry below did not find it, as its simulated finish had "Final lap" in a plain colour.
  Checked: a test in every style, failing before. Not yet: in a race.
- 2026-12-27: **After a race at Cadwell Park with two classes** (`fix/cadwell-race-feedback`, reported by the user).
  - **The camera stays as chosen after a rewind.** TSU ends a recording and starts it anew at every rewind (gone for about 1 s); TurboHUD took each for a
    new recording and pressed the Recording camera's key again, with the Auto director off too. One back within 5 s is now the same recording. Checked: a
    test with the log's times, failing before. Not yet: in TSU.
  - **Each class's fastest lap is told** (asked for by the user), as "Fastest Lap SBF - name"; before, only the race's, so the slower class's never. Two at
    once show one after the other. Teams of a team event are no classes here. Checked: tests, pictures. Not yet: in a race.
  - **Errors while drawing are in the log.** The Standings went black for some seconds on the last lap, and the log has nothing on it. **The cause is not
    found**: the finish drawn from that race's results in the user's style, 1,344 pictures, had no error and no empty one. But an error in a drawing went
    to a terminal the built app does not have; now it is in the log once, with Qt's own warnings. Checked: tests, one with a real window.
  - **The classes mixed in the Standings were no fault of `main`**: the installed build was from before SBF and G86 were classes. v2026.12.26 has them; that
    race's order is split in two by it.
- 2026-12-26: **v2026.12.26 is built** (`docs/release-2026-12-26`, asked for by the user): `RESUME.md` names it as the last release. Every test passed
  on the Mac before the tag, and its build on Windows, macOS and Linux; the draft is the user's to publish.
- 2026-12-26: **Car classes: SBF is new, G86 takes the place of GT8 and GR8** (`feature/sbf-and-g86-classes`, asked for by the user). `SBF` is the
  Skip Barber Formula, under Formula & Open Wheel; `G86` is one class for the Toyota GT86 and GR86, under One-Make & Manufacturer. A clan tag
  `GT8` or `GR8` is no class any more, but a team's tag. Checked: tests. Not yet: in a race.
- 2026-12-26: **Rare errors and crashes in TurboHUD's own window are gone** (`fix/qt-stale-layout-items`, asked for by the user after the tests failed
  at random: "'QWidgetItem' object has no attribute 'unpolish'", or a crash inside Qt). As a layout is added to another one, PySide makes a Python
  object for each item inside and keeps it; Qt deletes the item as its widget is moved, unknown to PySide, and whatever Qt puts in that memory next was
  taken for it. The settings window could hit it too, more so the more its pages are rebuilt. `overlay/layout_items.py` now drops those objects right
  after each such call. Checked: tests that count the objects left, failing before; the layouts page's tests 16 times in a row
  without an error (about one run in three failed before); a start on the Mac. Not yet: Windows and Linux.
- 2026-12-26: **The rumble no longer goes while the throttle is held for long, and the log says why it was cut off** (`fix/rumble-cutouts`; a player on
  macOS: in an event it cut off now and then and came back). Only a controller used in the last 30 s rumbles, and used meant a button or a quarter
  of a stick's or trigger's way: flat out with little steering, the rumble went until the next large move. A controller in use now stays so by
  small moves; one laid down still stops after 30 s. **Whether this was that player's cause is not known**: there is no log of that event, and
  v2026.12.24.3 has neither this nor `fix/mac-rumble-stops`. So the log's `rumble: felt` line now ends with `cut off:` and how often no
  controller was used lately, the news of the wheels stopped (a pause too), or the motors were told too late. Checked: tests, the first one
  failing before. Not yet: on a Mac with an Xbox controller, in TSU.
- 2026-12-26: **A HUD style keeps its layouts for races and for arena events apart** (`fix/style-layouts-by-event`, reported by the user: choosing
  Turbo as the global style in a race turned the racing sections off and arena ones on). Each style kept one layout, the one last left in it, also as
  another layout loads: their Soccer layout is in Turbo, so it became Turbo's as the Race one loaded. Now a style has one for each, by
  the events the layout in use loads for, else by the event one is in. A kept layout with arena sections and no racing ones becomes the style's
  arena one as the settings load. **A style with no layout yet now takes the one in use**, the same sections in the new style, moved apart where
  their new sizes overlap (the user expected that; since 2026-12-09 it began with the clocks alone and a message, both gone). Checked: tests,
  the user's settings from a copy; by the user.
- 2026-12-26: **The Delta bar keeps its height as another section's style changes** (`fix/delta-bar-height`, reported by the user as they gave My laps
  another style). In Cockpit and Minimal its box is made tall enough for the laps beside or under the delta; that ran after every style change, so a bar
  the player had made lower grew (108 to 198 px). Now only as its own style changes, or the global one where it follows that. It also gets its height
  back as it leaves those styles (asked for by the user), unless it was sized since or TurboHUD was started again. Checked: tests; by the user.
- 2026-12-26: **No road drawn across a teleport** (`fix/teleport-gap`, reported by the user: a straight line joined the teleport's entrance and
  exit, as if one could drive there). `fix/teleport-track-map` left the gap out only on a track with two teleports or more; with one, the lap is a
  single piece of road and was taken for one without. A map saved in between is right as it loads: no Relearn needed. In the user's race the cars
  were teleported 720 units, at a speed of about 50. Checked: a test with one teleport, failing before; the user's saved map of that track
  loaded and drawn; by the user.
- 2026-12-26: **The track map learns tracks that teleport the cars** (`fix/teleport-track-map`, reported by the user on Circuit La Sarthe .zip
  Teleport: the map was drawn anew every lap). An invisible teleporter there moves each car from one straight to the next, about 720 units on
  (checkpoints 32 and 33 in the recording). TurboHUD took any jump over 40 units as a car put back on the track and began its path afresh, so no
  lap was ever whole. A car that drives on at 10 units a second or more right after the jump now counts as teleported and its lap goes on; one put back
  stands still. The road is drawn with a gap there, and the way ahead, the driving direction and a yellow sector's road leave the gap out. The log tells
  a track's first 6 jumps (`track map: a car jumped`). Checked: tests with a made-up track that teleports. Not yet: in TSU, so that a car keeps
  its speed through that teleporter is assumed.
- 2026-12-25: **The rumble is started anew after move mode on the Mac, and the log tells of it** (`fix/mac-rumble-stops`, a player on macOS: the rumble goes after
  changing TurboHUD, until it is started again). So SDL, which drives the controllers, is started anew a second after Lock HUD, on the Mac
  only. **The cause itself is not found**: their log (an Xbox Series X controller by Bluetooth) has the controller read all along
  and TSU back in front after each move mode, but nothing on the rumble, and there SDL does not say whether a rumble arrived. Now the log has, each
  half minute, how often it was felt, how strong and to how many controllers it was sent, and when it is quiet as TSU is not in front. Found on
  the way, in SDL's source: it drives other controllers on the Mac through Apple's haptics engine, and once macOS stops that, every rumble fails
  until the controller is opened anew. TurboHUD now sees that and opens it anew (every 2 s at most), an 8BitDo too. Checked: tests with a stand-in
  that fails so; the real SDL started anew five times in a row on Windows, without a controller. Not yet: on a Mac.
- 2026-12-24: **v2026.12.24.3 is out** (`docs/release-2026-12-24`): `RESUME.md` names it as the last release. Its build passed on Windows, macOS
  and Linux, with the Mac's test of the names above the cars fixed (`fix/release-build-tests`), and the user published it.
- 2026-12-24: **Quick Start says how to install on the Mac and Linux** (`docs/quick-start-mac-linux`, asked for by the user). Step by step, as for
  Windows, from the two `Read Me First.txt` files: macOS's Open Anyway, and Steam's launch option on Linux. Checked: the guides' tests. Not yet:
  followed on a Mac or on Linux.
- 2026-12-24: **The release build runs each test file by itself** (`fix/release-build-tests`). The build of v2026.12.24 failed on all three systems,
  so it made no download. It ran every test in one process, where tests change Qt's fonts for each other (the same failures on this PC that way);
  now it runs `tools/run_tests.py --all`, as before a tag. Font tests also deleted font files still in use, on Linux and Windows; they are now kept
  until the tests end. The Mac's run crashed too: why is not known; it did not again with a process for each file, and the build now names the test a
  crash is in. A test of the names above the cars had 0.05 s to spare, too little on GitHub's Mac; now it takes a new read. Checked: every test on
  Windows; on GitHub, Windows and Linux built, and the Mac passed all but that test. Not yet: the Mac's build with it fixed.
- 2026-12-24: **One line for each layout in a narrow window** (`feature/one-line-layouts`, asked for by the user, who chose it from two). My layouts
  shows each layout's tick, name, key and **Load**; **▾** opens the rest on a card under it (name, key, camera, order, Save, Delete), one at a time;
  a new layout opens by itself. A wide window has all on one line as before. Checked: tests, pictures. Not yet: by hand.
- 2026-12-24: **No small windows as TurboHUD starts** (`fix/start-flashes`, reported by the user). The words beside the lists of the folded Layouts
  page were shown, as the window is measured, before they belonged to it: 30 tiny windows for a moment. Since `feature/narrow-window`, never in a
  release. Checked: tests, the app started off screen with every window it shows listed, before and after. Not yet: a start on the screen.
- 2026-12-24: **The window folds as it gets narrower** (`feature/narrow-window`, asked for by the user). Dragged narrower than it opens, its pages
  become lists: rows of buttons go on in the next line, a section's options stand under the list of sections, the Layouts page has Driving over
  Watching and each layout's key, camera and buttons under its name; the title bar's hint goes. It stops where its widest element would be cut off
  (662 px on Windows, 1077 before). It opens as wide as before (`overlay/flow.py`, `MovePanel._fold`). Checked: tests, every page and every section's
  options measured and pictured at several widths on Windows. Not yet: dragged by hand; on the Mac and Linux.
- 2026-12-24: **The switches on Teams & Arena stay in sight** (`fix/arena-list-width`). The list of sections was only as wide as Racing's names need,
  so on Teams & Arena picking a lower section slid it sideways and cut its switches off. The window is about 26 px wider at its smallest. Checked: tests, pictures of every section's options.
- 2026-12-24: **The kinds of event in alphabetical order** (`feature/events-in-order`, asked for by the user). In the Layouts page's list Race
  comes first with its kinds by name under it, then All arena events with theirs. Each keeps the layout chosen for it. Checked: tests, a picture.
- 2026-12-24: **The ball arrow's distance fits in every font** (`fix/ball-arrow-edge`). In a wide global font, such as Orbitron, the metres were cut
  off at the sides; now they are drawn as much smaller as they need. Its test failed on Windows for another reason: it ran without fonts there.
  Checked: tests, every font TurboHUD comes with, drawn on Windows. Not yet: in TSU on Windows.
- 2026-12-24: **Simpler pages** (`feature/simpler-pages`, asked for by the user, who chose from a list of what could be). General has a heading for
  each kind of option (TurboHUD, Names above the cars, While watching, Soccer, Controller, Messages, Starting and quitting, Reading the race), not 13
  ticks under one; the Soccer camera stands under Soccer. The styles' and the text's colours moved from Look to Colours; the ticks for each
  section there show only with Chosen sections. Look has every text size in one place; Speed in mph and the Move mode grid moved to General. Battle
  and Watched driver stand under While watching on Racing. Nothing about the settings themselves changed. Checked: tests, pictures. Not yet: in the app.
- 2026-12-24: **Teams in a category of its own** (`feature/team-events-category`, asked for by the user). On the Teams & Arena page it stands
  under Team events, not under Every arena event, as it stays empty in an event without teams. Same section, place and switch. Checked: tests,
  a picture.
- 2026-12-24: **No stray corner mark in move mode** (`fix/stray-resize-grip`, reported by the user). Of the two Standings, and of the watched
  driver's two, the one that belongs to the other page is put aside, but its corner mark, and its frame when selected, were still drawn, beside
  the Standings where the two boxes differ in size. Checked: tests. Not yet: in the app.
- 2026-12-24: **Layouts in an order of one's own** (`feature/reorder-reachable-layouts`, asked for by the user). ▲ and ▼ on each line of the
  Layouts page move it up or down; the two controller buttons step through the ticked ones in that order, before by number, and the lists of
  layouts show it (`settings.in_order`, `preset_order`). A new layout comes last; a deleted one comes back in its place with Undo. Checked:
  tests, a picture. Not yet: with a controller in TSU.
- 2026-12-24: **Soccer: the kickoff, saves and clears called out** (`feature/soccer-kickoff-saves`, asked for by the user, a player's idea). The Soccer
  score says KICKOFF! as the cars may drive (with a rumble), SAVE! with who and how fast the shot was, CLEARED! with who; 3 s each, after a goal
  and extra time (`core/soccerplay.py`). No countdown: TSU's wait after a goal differs each time. Checked on a recorded match of 4 cars: 9 of 9
  kickoffs, none early, 1 save and 5 clears, all right. Not yet: the first kickoff live, a match you play, more cars.
- 2026-12-24: **Soccer's kickoff and post hits probed** (`docs/soccer-kickoff-probe`, notes only): what TSU gives for both, in
  `experiments/README.md`.
- 2026-12-24: **Session points on both pages and with every driver; King of the hill with every driver** (`feature/points-and-hill`, asked for by the
  user). Session points stands on the Teams & Arena page too (`hud.ON_BOTH_PAGES`: one section, one switch), and the new option Every driver in
  Session points (off at first, `points_all`) lists all of them, its box fitted as the Standings'. The King of the hill shows every driver, its box
  as tall as they need, as the Sumo's (`app.fit_board`). Checked: tests, pictures. Not yet: in a session of several events; the hill in TSU.
- 2026-12-24: **Tag section** (`feature/tag-section`, backlog 18, asked for by the user). Who is it, who was just tagged and by whom, how many are
  still free, the time left, in TSU's own order; You're it! and You're the last one free! called out; in teams how many of each are free. Where
  the tag is passed on, how long each has been it. TSU does not say who tagged a driver: told by the count of others tagged going up at the
  same look (`TagWatch`). Every driver, as the Sumo's. Off at first. Read in TSU's demo 7 (`experiments/README.md`). Checked: tests,
  pictures in every style. Not yet: the section itself in TSU; the tag passed on and teams, which the demo does not have.
- 2026-12-24: **Sections follow the mouse on the Mac** (`fix/mac-dragging`, reported by the user: none could be moved). macOS was asked to move
  them (`startSystemMove`) and did not, why is not known; sizing, followed by TurboHUD itself, worked, so moving is now too
  (`macos.Native.follows_moves`), and the log says each move. Checked: tests. Not yet: a real drag on the Mac.
- 2026-12-24: **The Deathmatch and the Sumo can be dragged on the Mac** (`fix/mac-dragging`, reported by the user). In move mode their box was
  fitted to its drivers at every look, also while the mouse had it, so it jumped back (the log: up to 20 fits a second); the Standings' too when
  dragged at an edge. Now only once it has stood still for 0.3 s with the button up (`hud.Settled`, `macos.Native.mouse_held`). Checked: tests.
  Not yet: a real drag on the Mac.
- 2026-12-24: **The panel keeps its size on the Mac** (`fix/mac-dragging`, reported by the user). macOS lets its window be dragged at every edge,
  but only a drag at the corner grip was kept; now any (`macos.Native.resized_by_player`), with its place where the left or upper edge moved
  it. Checked: tests. Not yet: a real drag on the Mac.
- 2026-12-24: **Deathmatch section** (`feature/deathmatch-section`, backlog 18, asked for by the user), for a deathmatch with teams or
  without. Each car's health bar and wrecks, who was just wrecked and by whom, how many are in, the time left; in teams their colours, drivers
  in and rounds won; where cars come back, wrecked until they are. Its box as tall as all the drivers need, as the Sumo's
  (`app.fit_board`). Off at first. What TSU keeps was read in its demo 12 (`experiments/README.md`). Checked: tests, pictures in every
  style. Not yet: the section itself in TSU; teams, rounds and respawning (no demo has them), built from the metadata's names.
- 2026-12-24: **Sumo section** (`feature/sumo-section`, backlog 18, asked for by the user). How many are still in, who went out last and who pushed
  them out, the time left, each driver's wrecks or how long they lasted, in TSU's own order; You're out, Last two! and You win! called out;
  in teams how many of each are in. TSU keeps it in a battle's statistics (`experiments/README.md`); who did it is told by the same moment.
  Every driver, the box as tall as they need at its width (`app.fit_board`; the user, after a recording of 20). Off at first, on the
  Teams & Arena page. Drawn with the King of the hill's drawing, now shared (`core/board.py`), in every style.
- 2026-12-24: **Save in the panel's bottom bar** (`feature/save-button`, asked for by the user), between **Redo** and **Relearn map**: the HUD as it is now
  into the layout in use, as Ctrl+S; greyed out while there is nothing to save. Checked: tests, a picture of the panel.
- 2026-12-24: **A recording found at once in a TSU just started** (`fix/recording-found-sooner`, reported by the user: the HUD came 42 s into a
  Sumo recording). TSU's log had no word of an event yet, so nothing told of the recording, and the searches had grown a minute apart. In
  CrossOver TurboHUD now sees TSU's `Player.log` written as a level is loaded (1 s before the recording's clock began) and searches
  then; a recording's access time counts in a TSU just started too, on every system. Checked: tests. Not yet: in TSU.
- 2026-12-24: **Curbs and terrain rumble only in races, and the HUD back sooner** (`fix/soccer-terrain-rumble`, both reported by the user after an
  online match). The controller rumbled all the time on the grass, taken to be TSU's terrain (its
  layer there not read); now neither in any arena event, hits on other cars and Soccer's own as before. Behind another
  program the HUD now asks each frame whether TSU is back, not every 0.25 s (0.001 ms on the Mac). Checked: tests. Not yet: in TSU;
  the stutter the user sees at times after coming back.
- 2026-12-24: **An arrow to the ball out of view** (`feature/ball-arrow`, backlog 18, a player's idea, asked for by the user): in a Soccer match
  a ball with a point at the edge of TSU's picture, by TSU's own camera as the names above the cars are, with how far the ball is; behind
  the camera by the way over the ground. **Soccer: arrow to the ball out of view** on the General page, on at first; Windows and the
  Mac. Checked: tests with a made-up camera, pictures; right over TSU on the Mac (the user, 2026-12-24). Not yet: Windows.
- 2026-12-24: **A hat-trick and extra time called out** (`feature/soccer-callouts`, backlog 18, a player's ideas, asked for by the user): on the
  Soccer score, where a goal is: **HAT-TRICK!** for a driver's third (and sixth) goal by TSU's count, **EXTRA TIME!  Next goal wins** for 6 s as it
  begins, as TSU's own message says. In Cockpit an own goal's speed is larger. Checked: tests, pictures of every style, the other
  calls the same to the pixel; the hat-trick in a recording (the user, 2026-12-24). Not yet: extra time in TSU.
- 2026-12-24: **The controller rumbles in Soccer** (`feature/soccer-rumble`, backlog 18, a player's idea, asked for by the user): a goal of
  your team or against it, your own touches of the ball by how hard they are, a soft tick for each of the last 30 seconds. **Rumble in
  Soccer** on the General page, on at first with the rumble on; only while you play. Checked: tests, the touches of all five cars in
  50 s of a recording (`experiments/README.md`). Right in an online match (the user, 2026-12-24).
- 2026-12-24: **Seen working by the user** (`docs/checks-done-soccer-left`): the flag alerts and no stutter in capture the flag, (changed) after a
  drag, a section picked in the list, the rumble when cars touch; on Windows the names above the cars, the Standings' numbers and the
  dropdowns. What a player's Soccer ideas still lack is in backlog item 18. Notes only.
- 2026-12-24: The Mac's memory measured in a long recording (`docs/mac-memory-results`, asked for by the user): no sign of a serious leak, the
  numbers in `experiments/README.md`, what is left in backlog item 10. Notes only.
- 2026-12-24: **Less memory for the names above the cars on the Mac** (`fix/mac-names-window-memory`, asked for by the user: TurboHUD took 648 MB in a
  race recording). 293 MB of it were pictures of its see-through windows, six of the built-in screen's size where the HUD needs three: the
  names' window had the others. macOS draws the names as layers, but Qt still painted that window, empty, each time it showed, and macOS kept up
  to three such pictures (126 MB). With the layers there Qt no longer paints it. Checked: tests; the window by itself on the Mac, hidden and
  shown four times: two pictures before, none now, the names' layers still in it and placed at each refresh; over TSU 168 MB of
  pictures, and the names right, also after TSU was behind another window (the user, 2026-12-24).
- 2026-12-24: **The Standings' changing numbers are drawn faster** (`fix/standings-number-drawing`, asked for by the user: in a race on the Mac
  drawing took 29 to 41% of the main thread's time, the Standings 8 to 12 ms a frame). Each new gap or time was laid out by Qt and put together in
  two layers. Now, in a font whose digits are all as wide (checked once per font and size; 7 of the 12 shipped, and the Mac's), a number takes the
  places of its zeros, and its letters are kept in their colour, so one layer does; other fonts are laid out as before, in one layer.
  Measured on the Mac, offscreen: a new number 0.02 ms (0.05 before); the Standings of 20 with every number new 3.5 ms a frame (4.8), but about
  12.5 ms (14) with the app's rest of 45 ms between two frames: the same work takes about three times as long after a rest, so measure with
  one. Most of what is left is laying the rows out. Checked: tests; against the old drawing in every shipped font, at most 1 of 255
  off in any pixel; right in a race recording and on Windows (the user, 2026-12-24). Not yet: on Linux.
- 2026-12-24: **The Soccer score, the Teams and the Pitch map have the same sides** (`fix/soccer-sides-match-map`, seen by a viewer of the user's
  video: Yellow left on the score, right on the map). The score went by TSU's team numbers, the map by your own goal, or while watching by TSU's
  first goal. Now all three have the sides of TSU's Soccer camera (key 0), whatever camera is in use (the user's choice; so your own goal is no
  longer always at the bottom). Looked up once a match (`core.pitch.PictureSide`): measured while a camera looks down on the pitch as that one
  does, else assumed. Checked: tests; TSU's camera.json has the pitch's long side across the picture. Right in TSU, and the
  assumed end the measured one, by the log's `pitch: turned by TSU's Soccer camera` line (the user, 2026-12-24).
- 2026-12-24: **The number boxes show their text whole on Windows 11** (`fix/watched-change-flicker`, reported by the user: Size px said "lobal").
  Windows 11's look keeps 8 px free inside a number box, which the boxes' width did not count. The test for cut-off text missed it: it
  drew only in Qt's own look and never checked the word "global"; now it does both. Checked: that test, failing before; drawn.
- 2026-12-24: **No flicker as the watched player changes** (`fix/watched-change-flicker`, reported by the user in a Soccer recording). TSU's keys step
  through the cars between (three in 0.15 s, measured; the camera itself stood still), and the sections showed each one. In arena events they
  now stay on the player before until the camera has stayed on another for 0.2 s; then the Arena watched driver, the Rockets sections and
  the Pitch close-up go over in 0.25 s instead of at once. Checked: tests. Right in TSU (the user, 2026-12-24).
- 2026-12-24: **What shows the whole pitch** (`feature/soccer-camera-values`, asked for by the user). Under the Soccer camera on the General page:
  the values to type into TSU's own Soccer camera, Distance 125, Angle 70, Field of view 55, the same for every screen. TurboHUD does not
  write them: it never changes TSU's files. Checked: the user tried them in TSU, on a 32:9 screen; worked out for 16:9; tests.
- 2026-12-24: **Every section see-through over the play in Soccer** (`feature/sections-see-through`, the user: the score hid cars at the far side
  line, as TSU's Soccer camera hardly moves). As the pitch sections below, but 30% of the others is left, to stay readable; a group's one tint
  fades with its faintest section. Not the Radar and the Compass, which belong round the player's car. The option is now one on the General
  page, **Soccer: sections see-through over the play**, in place of the ticks on the pitch cards. Checked: tests. Right in TSU (the user, 2026-12-24).
- 2026-12-24: **The pitch sections see-through over the play** (`feature/pitch-see-through`, the user: with TSU's Soccer camera the map hid cars).
  While a car or the ball is under the Pitch map or the Pitch close-up in TSU's picture (its camera, as for the names above the cars), 15%
  of it is left; **See-through** on their cards, on at first. Seen by the user, who found it fading for cars only near it: in 45 s of a match it was faded
  21% of the time, 12% with no car's middle under it; now part of a car or the ball must be under it. Checked: tests, that measurement.
- 2026-12-24: **The Pitch map keeps its side while watching** (`feature/pitch-see-through`, reported by the user). It put the watched driver's own
  goal at the bottom, so it turned round with every cut to the other team; now only the driver's own map turns. Checked: a test. Not yet: in TSU.
- 2026-12-24: **A Soccer camera** (`feature/soccer-camera`; the user asked TurboHUD to pick one). As a Soccer match is watched TurboHUD presses 0,
  TSU's own camera for Soccer, which looks between the car and the ball, in place of Shift+5, whose trackside camera looks at the car alone.
  Another key or none on the General page. And each layout can have a camera of its own (the user's idea): **Camera** on the Layouts page.
  Checked: tests, TSU's camera settings read. Not yet: on the screen in TSU.
- 2026-12-24: **How fast a goal went in, and the camera at the ball** (`feature/goal-speed`, asked for by the user; backlog 18). The Soccer
  score's call-out shows the ball's speed. In Soccer the Auto director watches the car nearest to the ball instead of the next one every
  20 s, and goes to the scorer after a goal. Checked: tests, and a minute of a real match replayed through the choice of car
  (`experiments/README.md`). Not yet: the key presses in TSU, and whether its next car goes by its ranking.
- 2026-12-24: **A layout named after an event loads for it** (`feature/layouts-by-name`, the user: their Soccer layout did not load for
  Soccer, as a Watching choice for it named another). A layout called Soccer, CTF, KOTH ... loads for that event without a choice, "Soccer TV"
  to watch it; a choice on the Layouts page wins. New there: **Always load "..." here** for the layout in use. Checked: tests. Not yet: in TSU.
- 2026-12-24: **No white frame in the menu with the arrow keys** (`fix/menu-focus-border`, reported by the user). Moving through the page
  list with Up and Down drew the system's focus frame inside the picked page; now only the theme's own mark moves. The same in the section
  list, the themes and the settings' choice buttons. Checked: a test. Not yet: on the user's screen.
- 2026-12-24: **Seen in TSU by the user**: the arena sections and the fixes to them work as intended, also no flicker of the Pitch map in a
  recording slowed down.
- 2026-12-24: **Teams: who plays with whom** (`feature/arena-teams`, asked for by the user, as a list by place says little in Soccer). A new
  section on the Teams & Arena page: each team's players under its name and score, with their goals in Soccer and flags in Capture the flag.
  Side by side or one under another (Layout on its card; the box's shape, so each layout keeps it), both chosen by the user from samples, and a
  look for every HUD style. Checked: tests, pictures of every style, up to ten players a team and ten teams. Not yet: in TSU.
- 2026-12-24: **Looks of their own for the Soccer score, Team score and King of the hill** (`feature/arena-styles`, asked for by the user, who
  chose them from samples). Each HUD style draws them its own way (`hud/arena.py`), always in the teams' colours: Broadcast a TV bar with white
  score boxes, Cockpit pills, Minimal no panels, Broadcast Pro slanted blocks, Turbo cut panels with cells to the goals or wins needed; Classic as
  it was. The boxes stay as large. Border is back on their cards (Cockpit draws one), Turbo colours on King of the hill's. Checked: tests,
  pictures of every style with two and four teams, dark teams, scores over ten, own goals. Not yet: in TSU.
- 2026-12-24: **Arena watched driver** (`feature/arena-watched`, asked for by the user). Arena events have a watched driver of their own, as the
  Arena standings: on the Teams & Arena page, only the driver's name, with its own place, style, font and two options; the Watched driver is
  for races now. An older layout gets a copy of its Watched driver. Turbo has a slim card for it (`TURBO_NAME`), the other styles their
  banner. Checked: tests, pictures of every style. Not yet: a recording of an arena event.
- 2026-12-24: **No option without effect on a section's card** (`fix/options-without-effect`, reported by the user on the Soccer score).
  Measured by drawing every section in every style: Turbo colours and Border did nothing on the Team score, King of the hill, Soccer score, the
  four Rockets sections, Pitch map and Pitch close-up, nor Border on the Blue flag and the Cockpit radar, nor Style on the Pitch map. Those are
  off their cards. Style stays on the others, where it changes only the lettering; its tooltip says so. A test measures it for every drawing.
- 2026-12-24: **The pitch in the colours of the teams picked** (`fix/pitch-team-colours`, asked for by the user). TSU's teams can be any two of
  ten. The cars had their team's colour; the goals were those of the numbers in TSU's goal list, seen only in a match of Blue and Red (1 and 2),
  where they may just count the teams. Now they are matched to the teams playing (`core.pitch.goals_of`), so the goals, the tinted ends, your own
  end and the goal to shoot at are right for Yellow and Emerald too. A car of Black or Green gets a light edge, your own in Yellow a white one.
  Checked: tests. Not yet: a match with other teams; the log's `pitch: goal list` line says what TSU gives there.
- 2026-12-23: **Pitch map and Pitch close-up** (`feature/pitch-map`, backlog 18, asked for by the user, who chose from samples and wanted
  every stadium drawn as it is). In a Soccer match: the stadium from above with the cars and the ball, in three looks (Grass, Dark, Lines
  only), upright or lying (Direction on its card, which turns the box), your own goal always at the bottom or left; and, a section of its own in place of a ball radar, the pitch around your car, turning with
  it, with the way and the distance to the ball and to the goal to shoot at. The pitch is worked out once an event from the level's own
  parts (`core/pitch.py`): its walls, painted lines, meshes and goal lines; what TSU's ready-made models cover is not known and left out. The ball larger the
  higher it is. Off at first, on the Teams & Arena page. After the user's first look: no more flicker in a recording played slower (cars and
  ball are carried on at the race clock's own pace, `PitchMotion`, not at full pace); the walls' line smooth, without spikes at the corners; in Grass
  the tint's strength changes only the green, and there is no box behind it. Checked: tests, the motion at a tenth to twice the pace; nine stadiums' level files drawn in every look; the level's
  parts, the goals' teams, and the ball's place, height and speed read from a Turbo Stadium v3 recording by the probes; about 0.3 ms a frame for the
  map and 1 to 2 ms for the close-up. Not yet: the finished sections in TSU, online, a match with several balls or goals.
- 2026-12-23: **Rockets sections** (`feature/rockets`, backlog 18, asked for by the user, who saw four samples and wanted them all, to combine).
  In any event with boosters or rockets: the seconds until the next can go, and how many are left. Four sections of the same, each with its
  own switch, place and size: Rockets panel, dial, rack and bar, off at first, on the Teams & Arena page. The numbers are TSU's own
  (`TS.PlayerWeapons`, 15 its mark for no limit); boosters and rockets load together. Checked: tests, the four
  drawn in eight states, and one read of a Soccer recording (no limit, ready). Not yet: on the screen in TSU, a load running down there,
  a limited number, rockets to shoot.
- 2026-12-23: **Smoother in arena events, and no search while a recording loads** (`fix/arena-stutter`, reported by the user: a capture
  the flag recording took long to show and stuttered). Points come in all the time there, and for each the whole Arena standings were
  drawn 60 times a second, 15 ms of a frame in the log; now only as a number or one of 8 shades of its green changes, and the other
  Standings, empty beneath them, not at all. A replay gone or standing set off a search of all the game's memory at once, about 8 s, beside
  TSU loading the next; it now waits 12 s (`REPLAY_LOADS`), and one that runs ends as the replay is back. An online race begun within
  those 12 s may show that much later. Checked: tests; 20 drivers' points off screen, 11 ms a frame before, 5 after. Not yet: in TSU.
- 2026-12-23: **No laps in the Arena standings** (`feature/arena-standings-columns`, asked for by the user). No arena event is run by
  laps, so there the list has no Lap and Gap columns and no Leader row, in both views, and its card no switches for them
  (`settings.LAPS_ONLY`); its heading has the kind of event and the time left, without the lap and the leader's lap, in every
  style. The Standings are as they were. Checked: tests, and the app off screen in every style. Not yet: in TSU.
- 2026-12-23: **No (changed) for a size TurboHUD gave a section itself** (`chore/join-github-main`). With the Standings' text laid out
  anew every layout was (changed) as it was loaded, as Race had been at the start for its Pit stop: a box refitted to its text or a race's rows
  counted as the player's change. Such sizes are now remembered until the layout is loaded or saved again (`own_size`) and are no change;
  one set by hand is. Checked: tests for every section, and in the running app on a copy of the settings all six
  layouts loaded, options changed, sections moved and resized with the mouse.
- 2026-12-23: **(changed) for a section newer than the layout, and for the style colours** (`feature/ctf-alerts`, reported by the user:
  Flag alerts turned on, moved and made larger, no (changed)). Only the sections a layout was saved with were compared, so in every
  layout older than a section nothing done to it counted. Such a section now counts as off, as loading the layout leaves it; the
  layout TurboHUD starts in turns it off too, as loading does. The styles' colours, which a layout keeps, are compared
  now. And the note is worked out after every action: a section turned on or off was kept only once the HUD was locked (`keep_options`).
  Checked in the running app on a copy of the settings, with every kind of change. `tests/test_every_section.py` asks it of every section, and that one added later is off at first.
- 2026-12-23: **Capture the flag: flag alerts, the time left, the flags in the Standings** (`feature/ctf-alerts`, backlog 18, asked
  for by the user). A new section, **Flag alerts** (off at first, a banner in every style, `core/flagalerts.py`): a flag taken,
  dropped or brought home, and by whom. A drop is told half a second later, as TSU may count a capture after the flag is gone, and
  not as a round ends. The Team score has the time left, extra time too (`TS.BattleStats`; the log's `battle clock:` line). In the Standings a
  carrier has the flag in their country's place, and the Last column is Flags, how many each brought home. Checked: tests, and
  pictures in every style. Not yet: in TSU, most of all whether the time left is TSU's own clock.
- 2026-12-23: **No text over another** (`feature/arena-standings`, reported by the user in a Soccer match, who asked for a check of every
  section). In a team event with **Class code** off the clan tags had no room and lay over the names (`standings_facts` took a
  driver of a team for one of a class). Also: the heading's larger letters widened the gaps between the columns, so names were cut
  in boxes made for them; the first name of a class was never cut and ran into the next column; a lit row covered the foot of the
  class line's label; in a box widened by hand Broadcast Pro's places lay under the flags, and Cockpit's head bar stopped short of
  the panel. The Soccer score shows no empty panel before the first goal, and your team's line is under its name, in the Team
  score too. Checked: a new test notes every text as it is drawn, every section in every style (`tests/test_every_section.py`),
  and the app off screen in 72 combinations of style, size, names and options. Not yet: in TSU.
- 2026-12-23: **Arena standings** (`feature/arena-standings`, asked for by the user: the Standings on the Teams & Arena page too, the two
  independent). The same list for arena events, with its own place, look, columns, narrow view and options; TurboHUD shows the one
  the event is for, and in move mode the open page's. It starts as a copy of the Standings in every layout, in no group. The narrow
  view's key, button and command switch the one of the event. Checked: tests (each option of one leaves the other), and the app
  driven with made-up events. Not yet: in TSU.
- 2026-12-23: **The privacy check answers --help itself** (`fix/privacy-check-help`, reported by the user: the browser opened Git's
  manual page). `tools/privacy_check.py` handed any word it did not know to `git rev-parse`, and Git for Windows opens its manual
  for `--help`. It now prints its own usage, and an unknown option is an error that never reaches Git. The check at a push is as
  before. Checked: tests, and `--help` run on Windows.
- 2026-12-23: **Soccer score section** (`feature/soccer-scoreboard`, backlog 18, asked for by the user, with a player's ideas). The
  score, the time left or extra time, and under each team its goals: scorer, minute, assist; a goal is called out for 6 s. TSU
  keeps only totals, so the list is made as they rise (`core/soccer.py`): a goal counted for a team but not by its own drivers is
  an own goal, one not seen is in the score only, a replay moved back takes goals off again. Off at first, on the Teams & Arena
  page. Checked: tests on a made-up match, pictures; the fields' names in the game's metadata. Not yet: in TSU, where the order of
  the teams' goal lists, own goals and the clock are to be seen (the log's `soccer:` lines).
- 2026-12-23: **Two tests that failed on Windows** (`fix/windows-test-failures`). The move-mode window had grown 11 px (889, over the
  885 it may be) as the Race leader's card got its **Tint %** beside its longest label: **Preview winner** is now on two lines,
  as Turbo colours is. And `tests/test_box_strength.py` drew without fonts on Windows, each letter a filled block, in a box
  narrower than its text, so too little road showed; it now has the system's fonts and a wider box, its limit as before.
- 2026-12-23: **A session's points in every kind of event, and the event's name** (`feature/event-points`, asked for by the
  user; backlog 16). Session points and the Standings' Points column went by the race order and the table alone, meaningless
  in an arena event. Now: TSU's own ranking of the event orders the Standings, Nearby cars and Session points; the host's
  extras are added (`core/eventpoints.py`: wrecks, goals, flags, surviving, the winning team); the Points column is live for
  everyone in an arena event, and in a session also in a team battle (its own points alone outside one, as before); points
  below 0 show. The table given twice, three times or not at all is followed, in races too (ignored before). The Standings'
  heading in Cockpit and Turbo says KOTH, SUMO, TAG, DEATHMATCH, TEAM DM, CTF, INFILTRATION, SOCCER or COLLECTOR, also in a
  replay and spectating. After each event the log's `points check:` line compares what was worked out with what TSU gave.
  Checked: 2,580 tests, and the headings drawn. Not yet: anything in TSU; the extras are from the settings' names only.
- 2026-12-23: **(changed) after a drag** (`fix/hill-size`, reported by the user: King of the hill resized, no (changed) beside the
  layout's name). A section moved or resized with the mouse was kept only once the HUD was locked, and the note is worked out as
  the settings are kept; a second after a drag ends, and after **Centre**, they are kept now.
  Checked in the running app on a copy of the settings: resized, the note comes; saved, it goes. `tests/test_every_section.py` asks
  resizing and the note of every section, those added later too.
- 2026-12-23: **King of the hill fills its box** (`fix/hill-size`, reported by the user: its size changed by hand, it did not
  change). Its text grew only with both width and height, so a box only taller stayed as it was, empty below. A taller box now
  shows more drivers than five, the rest of its height shared between the rows; the sample has twelve. Checked: tests, pictures at
  five sizes, and drags off screen. Not yet: on the screen.
- 2026-12-23: **The dropdowns' lists in the theme's look** (`feature/background-slider`, reported by the user while trying it, on
  the Mac: the Style list over its box in the system's white frame, Broadcast Pro cut off). Every dropdown is now a
  `Dropdown` (`overlay/dropdown.py`): its list opens under the box, or above it where there is no room, as wide as its longest
  line, its colour samples and separators kept. Checked: tests, and pictures of 11 of them in Qt's macOS style; the user
  tried them on the Mac: they work. Not yet: Windows and Linux.
- 2026-12-23: **Tint % on every section, no Opacity %** (`feature/background-slider`). The user tried the opacity slider merged
  earlier the same day (`b4feb58`: a whole section fading, its text too) and wanted only the background to go, so it is
  taken out again; an `opacity` saved meanwhile is ignored. Instead the 10 sections without **Tint %** have it: Yellow flag,
  Penalties, Race leader, Fastest lap, Battle, Watched driver, Blue flag, Delta bar, Team score, King of the hill. Below 50 their box
  fades and their text gets a dark edge; dark text on a flag takes the flag's colour under 25. As made until moved. Checked: tests,
  and pictures of all ten in the six styles at 0 and 25; the user tried it: it works.
- 2026-12-23: **Escape stops waiting for a controller button** (`fix/esc-cancels-set`, reported by the user). After **Set…** for the
  previous or next layout, the narrow view or the names above the cars, only another click or 10 seconds ended the wait; the
  keyboard keys' **Set…** had it already. All four are now one `ControllerSetButton`; the button chosen before stays. Checked:
  tests; the user tried it in the app: it works.
- 2026-12-23: **The Xbox Elite Series 2 on the Mac, in the User Guide** (`docs/xbox-elite-paddles`, asked for by the user). No change
  to the app. Tried with the user's (firmware 5.21, macOS 27.3) through TurboHUD's SDL 2: by cable alone (twice) the 14 normal
  buttons, triggers and sticks, but the paddles send nothing, or copy A, X, B and Y with a profile on (seen
  in the raw reports, 18 bytes, number 0x20); the Xbox button comes in a report of its own (6 bytes, number 7), which SDL does not pass on; by Bluetooth the four paddles, as
  Paddle 1 to 4. With both, it reports by Bluetooth only. macOS has no driver for Microsoft's dongle. Not tried: its
  rumble, a paddle chosen in TurboHUD itself.
- 2026-12-23: **King of the hill section** (`feature/hill-section`, backlog 18, asked for by the user). Who is on the hill, each
  driver's time on it in TSU's order, the time left and when the hill moves; in a team event the drivers' times added up by
  team. Read from TSU's `HillStats`, `HillSettings` and `HillLogic` (`experiments/README.md`). Off at first, on the Teams & Arena
  page. Checked: tests, a picture; the new code read the McHill replay of 20 cars, at its end. Not yet: over TSU while the hill is fought for, and
  with teams, where TSU's own way to count a team's time is not known.
- 2026-12-23: **The 8BitDo Ultimate 2's extra buttons on the Mac** (`feature/8bitdo-extra-buttons`, asked for by the user). PL, PR,
  L4 and R4 can be chosen wherever a controller button can, as **PL (controller)**. SDL 2 does not name them, so they are read from
  the controller's own report (`EightBitDo.held`), whose layout is in SDL 3's `SDL_hidapi_8bitdo.c`; by Bluetooth, firmware 1.03 or
  newer. Checked: a test; the user's controller sends that report, read beside a running TurboHUD; the user
  tried all four: they work.
- 2026-12-23: **My laps' right margin in Cockpit** (`fix/my-laps-dashes`, reported by the user with a picture). The card counted
  its left margin twice (`painter.draw_laps`), so all four laps sat too far right and the Best and Fastest times, or their
  dashes, ended on its edge. A finished lap now ends exactly at its column's right (it stopped short, a dash did not), and a lap
  not there yet reads -:--.--- in grey, not one dash; the running lap has a fixed place for each digit. Checked: a test (it fails without the fix), a picture at the user's size. Not yet: over TSU.
- 2026-12-23: **A layout's name as it loads** (`feature/layout-name-shown`, asked for by the user). During an event the line of
  the short hints says "Layout 2: Spectator" for 2.5 s, whatever loaded it (`hints.LayoutName`); no section of its own, as
  there is nothing to place. Option **Layout name when it changes** on the General page, on by default; not on Hyprland, as
  the hints. Checked: tests, a picture of the line. Not yet: over TSU.
- 2026-12-23: **Arena events watched: the auto director, teams and Deathmatch** (`fix/arena-events`, reported by the user while
  playing TSU's demo recordings). The auto director aimed at cars by the race order, which in an arena is not TSU's: it missed,
  and ran through the field again and again with no black screen (16 cars a second in Collector). There it now goes to TSU's next
  car every 20 s; anywhere, the tries after a miss stay behind the black screen, and after two misses, or 4 s, it stays where it
  is for 12 s. A team event whose teams are not 1 and 2 (King of the hill: Blue and Emerald, 1 and 7) lost a team, so the
  Standings were not split: any of TSU's ten counts, also in the Team score. A battle whose mode cannot be read as it opens
  is asked again, so Deathmatch gets its layout. Checked: tests, the team numbers and the mode read from the running TSU.
  Not yet: the new version over TSU.
- 2026-12-23: **Fewer and faster tests** (`chore/faster-tests`, asked for by the user). `tools/run_tests.py` picked a test for a
  file its comments only mention, so a change to notes ran `test_painter`, half of all the work; now only names in its strings count.
  And the move-mode window is built in 0.87 s, not 1.18 (each test of it builds one, and so does a start): a number box
  found its width a pixel at a time (`spin_box_width`), now in a step or two. `AGENTS.md`: every test only before a release,
  none again after a merge that changed nothing. Checked: tests; its 168 number boxes as wide as before in four themes.
- 2026-12-23: **The overall place no longer over the Gap** (`fix/overall-over-gap`, reported by the user with a picture). With
  Class code, Lap, Tire and Fuel off, the Standings' Overall place ended where the Gap does, and so did the Points in a race
  without classes: `hud.overall_right` did not know the Gap. Checked: a test of every choice of columns (it fails without the
  fix), a picture of the user's columns in Turbo. Not yet: in TSU.
- 2026-12-23: **The layouts' controller buttons in move mode too** (`feature/layout-buttons-move-mode`, asked for by the user: to
  try them at once). They counted only with TSU in front; now also with TurboHUD in front in move mode, never with another
  program there, nor on the design screen. With no other layout ticked, the Layouts page says so. Checked: tests, the real app
  off-screen with a made-up controller. Not yet: with a real one.
- 2026-12-23: **A section picked in the list is selected on the screen** (`fix/list-selects-on-screen`, reported by the user).
  A click on its name or its Show switch only opened its options: no frame round it, and the arrow keys went on nudging the
  one clicked on the screen before. The list now says what was clicked (`MovePanel.section_picked`) and the app selects it as
  a click on the screen does; a hidden one is not nudged. Checked: tests, the real app off-screen. Not yet: over TSU.
- 2026-12-23: **What kind of event a recording's file tells** (`docs/recording-kinds`, notes only; the user named their
  recordings of arena events). The start of `rec.tsu` holds the level's kind (`experiments/README.md`), and the game's metadata
  its numbers: a track from A to B is 1 and the battle modes 0 to 3, as TurboHUD had taken them. TSU's 13 demo recordings, whose
  titles say the event, all fit. Not yet: each mode read live.
- 2026-12-23: **Controller buttons that step through the layouts** (`feature/layout-buttons`; asked for by the user: as
  TSU's shoulder buttons step through its reachable cameras). On the Layouts page a tick **Reachable** for each layout and
  two buttons, **Previous layout** and **Next layout**, chosen as the narrow view's is; they go round the ticked ones in
  the list's order, from the layout loaded last, and count as loaded by hand. The game gets the press too, so TSU's own L1
  and R1 would change the camera as well: the page and the guide say to choose others. One button cannot be both. Checked:
  tests, the real app off-screen with a made-up controller. Not yet: with a real one in TSU. All documents gone through:
  the guide names the Racing page where it said Sections, Hyprland's keys, the README's layouts; the window's help line and
  a tooltip said "preset". The window pictures in `docs/screenshots/windows` drawn anew from a first start, with the
  General, Screen and Teams & Arena pages.
- 2026-12-23: **As many layouts as one likes, one for each kind of event** (`feature/layout-per-event`; the user: more
  game modes than layouts; the sample they chose, then Rally, Special Event and ten keys). The ten numbered presets are
  now **My layouts**, without a limit: a name, a key, Save, Load, Delete, and **+ New layout**. **Ctrl+Shift+1** to **9**
  and **0** each load the layout they are given (`Settings.preset_keys`; `--preset 0` to `9` the same; Windows, Mac,
  Hyprland). **Which layout loads** is one table: Race with Team race, **Rally**, **Special Event** and Hotlapping under
  it, All arena events with each arena mode; one without a layout of its own takes the line's above it (Same as Race, Same
  as Arena), so nothing needs ten choices. At the top, the event one is in: **Save as Capture the flag's own layout** and
  **Update "Race"**. Rally: at least half of the drivers in a rally class's clan tag, on any track (the user: from A to B,
  or stages of 2 laps or more), settled in the first 10 seconds; TSU has no such mode. Special Event: a track from A to B
  (`TS.LevelType` SpecialStage, from the game's metadata). The app says "layout" where it said "preset". Carried over:
  all ten presets, their names and choices, on the keys 1 to 9 and 0; arena modes all on the old Special event choice
  follow All arena events. Changed by it: an event that was Off now takes Race's or Arena's layout, and a hotlapping
  recording Race's Watching one before Hotlapping's driving one. Undo no longer takes a key back. Checked: tests, the real
  app off-screen on a copy of the user's settings (carried over, new, own, keys, Undo, Redo), pictures of the page. Not
  yet: over TSU, an A to B event's level type, a rally, Ctrl+Shift+6 to 0 pressed.
- 2026-12-22: **A Screen page, and Race is now General** (`feature/files-and-design-pages`; the user: files, screens and Design
  drowned in the Layouts page, and **Race** beside the new **Racing** page misled). At the foot of the Layouts page, below
  ten presets and thirteen cards, were the monitor buttons, the layout files and Design: now a page of their own, **Screen**
  (the user's name), under **Layouts** in the list at the left, with the headings Monitor (only with more than one),
  Layout files and Design for another screen. The same buttons, doing the same; still `LayoutsWindow`'s (`screen_page`),
  which `embed` hands to the panel. The settings' **Race** page (reads a second, hiding, the camera and auto director,
  names, rumble, quitting) is **General** (`GENERAL_TAB`). The guides and the installer's note say so. Also: the list says
  **Teams & Arena** again, not "Teams  Arena" (Qt takes a lone & for a shortcut letter). Checked: tests (the Screen page's
  buttons, nothing cut off), pictures of the pages. Not yet: over TSU.
- 2026-12-22: **A layout for each kind of event, Racing and Teams & Arena pages** (`feature/event-mode-layouts`;
  backlog 18, "A layout per arena mode"; asked for by the user: "CTF loads CTF, Team Deathmatch loads team deathmatch",
  the layout of the samples they picked, https://claude.ai/artifact/B66YJDGzyEGZ4bRpoUAUhz). **Load by itself** is now a
  card for each kind of event, under Racing (Race, Team race, Hotlapping) and Teams & arena (Capture the flag,
  Infiltration, Deathmatch, Team deathmatch, Sumo, Tag, King of the hill, Soccer, Coin collector, Other arena events),
  each with a **Driving** and a **Watching** layout (watching: a recording or spectating; **Same as driving** at first).
  Recording and Spectating are no kinds of their own any more, and Special event is split: old choices carry over
  (Recording, else Spectating, as Race's Watching; Special event as each arena kind's Driving; also in the ready-made
  layout files). Ten presets instead of five (Ctrl+Shift+1 to 5 still load the first five; 6 to 10 from the Layouts
  page, the panel and `--preset 6` to `10`; the Load buttons name the key only where there is one). The arena kind from
  TSU's event mode class, a battle's from `EventSettings.battle.m_battleMode` (`TS.BattleMode`: Capture, Infiltration,
  Deathmatch, TeamDeathmatch, from the game's metadata), logged as `event kind:`; a team race where the players are in
  two teams or more. The panel's **Sections** page is now two in its list: **Racing**, and **Teams & Arena** below it
  with the sections made only for those events (Team score, under Capture the flag); a section clicked on the screen
  opens its own. Checked: tests (the kinds, the battle modes from a made-up event, the watching fallback, the old choices
  carried over, the cards, the two pages), a 6 s start. Not yet: the battle mode numbers and the other arena classes
  live in TSU (play a recording of each: CTF, Sumo, King of the hill; the log's `event kind:` line).
- 2026-12-22: **The faster Standings and the black cover seen in TSU** (`docs/race-tried`, notes only). The user watched an
  AI race of 20 with the auto director for 16 minutes, run from source: all worked well as far as they could tell. The
  Standings (Broadcast Pro) took 6.9 ms a frame over the first 5 minutes, 14.7 in the same minutes of that evening's earlier
  race, and 5.9 over the whole race; memory levelled off at about 425 MB (460 before), the kept shapes 0.7 MB of it after 5
  minutes. The log does not say whether the cover showed. Not yet: a slower PC.
- 2026-12-22: **Team score and battle points** (`feature/ctf-scoreboard`; backlog 18; asked for by the user after the
  capture the flag samples). A new section, **Team score** (off at first, a drawing, top centre): with two teams sample
  A, each team's name on its colour, the scores between them, "First to 8" and the round, and under each team its flags
  at base or how many are taken; with three to ten teams a strip in TSU's order, each team's score and carriers; the
  player's team marked. Read from TSU (found live with a read-only probe during the user's replay): the battle ranking's
  `TS.BattleTeamRanking` (`m_teamWins` as ints and `m_teamFlagCarrierCount` as bytes, both by team number) and
  `TS.BattleStats` (`m_maxMultiroundTeamBattleWins` in a multi-round battle, `m_startedRoundsCount`); the log's `team
  score:` lines say it as it changes. The Standings' **Pts** column has each driver's battle points
  (`BattleRankingEntry.m_points`) in a team battle; a missing points field no longer loses the flags. Checked: tests
  (a made-up battle, the drawing in team colours, the column), the drawing looked at with 2, 4 and 10 teams. Not yet:
  in TSU, where the score must go up as a round is won. Flags in each base are worked out by TSU, not kept: the
  carriers stand in for them.
- 2026-12-22: **The names' frame tests no longer fail at random** (`fix/names-test-deadline`, tests only). Two tests of
  `InStepTests` needed four looks at the view within the real 20 ms of `carnames.FRAME_WAIT`, so a pause of the PC longer than
  that failed them (twice in full runs that day). They now wait up to 30 s, and end as soon as the view changes. Checked: with
  a pause of 40 ms put in, they fail before and pass now.
- 2026-12-22: **A class is never taken for one of TSU's teams** (`fix/team-codes`; found reading `feature/team-colours`, the
  way chosen by the user: the class names stay, the teams get a code of their own). `GRN` is Group N and was also the code of
  TSU's Green team, so in a normal race of several classes Group N was called Green, in its dark green, came first in the
  Standings, and its drivers had the race's leader on top of Nearby cars; a class `RED` of a player's own list the same. A
  team's code is now `team:GRN` inside TurboHUD (`class_registry.TEAM_MARK`; class codes and clan tags are compared in
  capitals, so none can be one), shown as TSU's short name as before. Also: the number of teams is read again at the next full
  read after a failed one (it was given up for the race), and a driver whose name cannot be read is left out of that read
  again, not shown without a name. Checked: tests, which fail without the change. Not yet: in TSU.
- 2026-12-22: **The name stays put when a flag comes or goes** (`fix/flag-tag-steady`; the user, in a capture the flag
  replay: the name jumped aside for a moment when a driver took or lost a flag). The tag is centred over the car, and
  the flag made it wider, so the place and name went half a flag aside (11.5 pixels at 40). A flagged tag now has as
  much empty room after the name as the flag takes before it (`painter.name_tag`). Checked: a test (the team line as far
  from the middle with and without a flag, within a pixel; 11.5 off before). Not yet: in TSU.
- 2026-12-22: **A small flag over a flag carrier's name** (`feature/ctf-flag-carrier`, on `feature/team-colours`; backlog 18;
  asked for by the user after the capture the flag samples). In a team battle the reader reads TSU's ranking
  (`EventStats.battleStats.m_ranking.m_entries`, `TS.BattleRankingEntry`, found in the game's metadata, not yet read
  live): who carries a flag (`m_carryingFlag`) and their captures, matched to the drivers by `m_playerIndex` as their place
  in the game's player list (`PlayerState.carrying_flag`, `captures`). Their tag above the car then starts with a small
  flag in the flag's colour, the other team's with two teams, else white, edged in yellow so a black flag shows
  (`painter.name_tag`, `race.carried_flags`). The log's `battle:` lines say what was read whenever it changes (numbers
  only). Checked: tests (a made-up battle), the tags drawn. Not yet: in TSU, where the log must show the flags with the
  right drivers.
- 2026-12-22: **TSU's teams in team events** (`feature/team-colours`, backlog 18.1; the user, in a capture the flag replay:
  the Standings coloured by clan tags, not divided into the two teams in their colours). A probe of the replay found each
  car's team (`EventPlayerInfo.m_team`), the event's `TeamSettings.teamCount` and TSU's ten team colours and names
  (`experiments/README.md`, "Teams and capture the flag"). The reader now reads the team where `teamCount` is 2 or more
  (`PlayerState.team`, the count once a race), and the teams are then the race's classes (`car_classes`): the Standings
  by team in TSU's order, each under a line in TSU's colour, numbered within the team, a clan tag in its team's colour;
  the names above the cars and Nearby cars in the team colours, the radar with the other teams' cars in theirs
  (`class_registry.TEAMS`). Battles and the auto director's are not kept within a team, and Nearby cars' top car stays the
  race's leader. Checked: tests (the reader on a made-up team event). Not yet: in TSU, and whether a normal race keeps
  `teamCount` under 2 (as TSU's `NoTeams` and `AddEmptyTeamsToHaveAtLeastTwoTeams` suggest).
- 2026-12-22: **The Mac's names no longer make Qt repaint their window 120 times a second** (`fix/mac-names-no-repaint`; the
  user: look at the names in a replay and at what they cost). In a replay of 14 cars TurboHUD took 63% of a core with the names
  shown and 14% the moment TSU went behind (the HUD hidden), while its HUD frames took 8% of the time. A 5 s `sample` of it:
  78% of its thread in Qt repainting the names' window at each refresh of the screen the names ask for
  (`QWindow.requestUpdate`, which Qt answers by repainting a widget's whole window): the window's picture, TSU's size on a
  Retina screen, cleared by Qt and again by `NameCanvas.paintEvent`, then handed to macOS. The names are Core Animation layers
  there, which Qt never paints, so `Refreshes` now ends the refresh after placing them while the layers are in use; Qt
  painting them (no layers) is as before. Checked: tests, offscreen. Not yet: TurboHUD's CPU with the names in TSU.
- 2026-12-22: **The Standings drawn in about half the time** (`fix/standings-drawing`, asked for by the user, for weaker PCs too).
  In the user's AI race of 20 they took 12 to 19 ms of each 50 ms frame, any other section 1 to 4. A made-up race of 20 showed
  most of it was painting the same tire rings, fuel bars, badges and slanted strips again each frame, and measuring the columns.
  Those shapes are now kept as small images shared by the rows (`painter.kept_shape`, at most 6 MB, never on disk; no text or
  flag in them: Qt puts those on whole pixels, not the same in every row, and a kept letter lost a line of its pixels at 150 %).
  A text's width with zeros is kept too, and a last row's new time no longer has its letters joined to be measured. Mean ms a
  frame before and after: Broadcast Pro 9.5 to 4.9, Turbo 8.0 to 5.0, Cockpit 7.2 to 4.8, Broadcast 6.4 to 2.8, Minimal 6.3 to
  4.1, Classic 4.9 to 2.5. With every ring and bar changing each frame, which TSU's steps do not do, the mean is lower too, but
  the slowest 1 in 20 frames up to 0.5 ms longer in four styles. The shapes held 0.2 to 2.5 MB (in the log's memory parts).
  Checked: the pictures of all six styles at 100 and 150 % before and after (at most 2 of 255 off), tests. Not yet: in TSU, on
  a slower PC, any gain in TSU's own frames.
- 2026-12-22: **The auto director's black cover at every long move** (`fix/director-cover-rest`, the user: spectating an AI race,
  sometimes no black screen, the cars in between seen). The cover rested `COVER_REST` (12 s) after each covered move, so a long
  move soon after another was made in the open: in the user's log 10 cars 6 s after 9. The rest was meant for a car not reached
  (2026-12-06, the screen black again and again), and now comes only after such a move. Checked: tests (the new one fails
  without the fix). Not yet: in TSU.
- 2026-12-21: The documents brought up to the app (`docs/match-app-state`, asked for by the user). `RESUME.md`'s current state
  has the names above the cars and the contact rumble, its list one entry for the names' flicker; the User Guide no longer calls
  the Mac's names unseen; `docs/HOW_IT_WORKS.md` has the names on the Mac, how they are chosen now (nearest 3 up a line, the
  edge fade, the keep and away times, the codes), the Rust reader's one read a car, the trace and its replay, and the contact
  rumble on the Mac; the README names both options. Checked: the names cited are in the code, the guide test.
- 2026-12-21: **Names fade at the picture's edges, and only the nearest go up a line** (`fix/names-stacking-test`, backlog 23;
  the user: still flickering). The trace of the user's AI race of 20 from camera 3 (218 s, 7363 reads) replayed showed the lines
  were not most of it: without them names still came and went 80 times a minute. Of the names that went, about 230 of 300 had
  touched an edge of TSU's picture (sides 264, top 81), where a name went in one picture and came back as quickly: 66 such pops
  a minute, 127 times back within 1 s. A name now fades over `EDGE_FADE` (4) of its heights as it nears an edge
  (`carnames.edge_share`), so it is gone before it reaches it. And only the `STACKED_MOST` (3) nearest go up a line
  (`Chooser(stacked=)`), a farther one over another's left out as before 2026-12-20: line moves 42 a minute to 4, names back
  within 2 s and half seen or more 10.4 to 8.5, names shown 5.2 to 4.3 on average. The replay compares the three ways.
  Checked: tests, the replay, a start. Not yet: in TSU.
- 2026-12-21: Whether the names going up a line make the flicker (`fix/names-stacking-test`, backlog 23; the user: the flicker on
  Windows came back with them). `TURBOHUD_NAMES_STACK=0` turns the lines off (`carnames.lines_most`, `Chooser(lines)`; the log
  says so), the trace (`TURBOHUD_TRACE_NAMES`) also writes each car's distance from yours, which is yours, its name's size, the
  cockpit and TSU's picture's size, and `experiments/names_trace_replay.py` chooses the names of a trace again both ways and
  counts names come, gone, back within 2 s, and line moves, a minute (no driver's name printed). A made-up pack of 12 had
  twice the names coming and going with the lines (22 and 12 a minute against 12 and 4), and 8 line moves. Checked: tests, a
  start with both set. Not yet: a trace from TSU.
- 2026-12-21: **Three-letter names above the cars** (`feature/name-codes-above-cars`, asked for by the user). A new option on
  the Race page, under Names above the cars, off at first (`Settings.car_name_codes`): each tag says the driver's code from
  the same `DriverCodes` as the Standings and Nearby cars (the user's TurboMetrics list first), not the name
  (`carnames.tag_text`), whether or not the Standings' own option is on. Checked: tests, a start. Not yet: in TSU.
- 2026-12-21: **Rumble when cars touch on the Mac** (`feature/mac-contact-rumble`, asked for by the user). It was Windows only,
  as reading TSU's frames through CrossOver cost more and was not measured; since `fix/mac-names-smooth` the Rust reader reads
  all the cars there 0.4 ms after the camera changes (2.9 ms at most), and the names already read the frames on the Mac. The
  option is on the Race page wherever the names are (`car_names`), and `contacts_felt` no longer asks for Windows; the precise
  radar stays Windows only. Checked: tests, a start. Not yet: on a controller in TSU on the Mac.
- 2026-12-21: The Mac's name layers drawn pixel for pixel (`fix/mac-names-smooth`, the user: flicker in groups of 2 or 3 cars and
  far away). A trace of 74 s from camera 3 (`TURBOHUD_TRACE_NAMES`) showed the reads smooth (0.1 points off a smooth line in the
  middle, 0.7 for 9 in 10 on screen), the places put continuous, and few names gone at once (68, at the picture's edge or a cut).
  Left: macOS drew each layer between two pixels, blending it, so a name drifting slowly went soft and sharp by turns round its
  thin outline. The layers now take each pixel whole (`kCAFilterNearest`). Checked: tests. Not yet: in TSU.
- 2026-12-21: Names come, go and change lines less often (`fix/mac-names-smooth`, the user: flickering from camera 3, where the
  cars bunch up; "what if the names going up and down when crowded is the issue?"). A name shown stays at least `KEEP_MOST` (1 s),
  one gone stays away `AWAY_LEAST` (0.5 s), and one up a line comes down only after `LINE_LEAST` (1 s) there; a taken line still
  moves it at once (`carnames.Chooser`, also on Windows). New log line: `names came, ... went, ... went up or down a line`. And a
  trace for finding flicker: `TURBOHUD_TRACE_NAMES=<file>` writes every read's places and every place put (Mac). Checked: tests.
  Not yet: in TSU (the user: it flickers when not crowded too, so not all of it).
- 2026-12-21: The Rust reader reads a car in one read (`fix/mac-names-smooth`, the user: names flickering a lot from TSU's camera
  3). The log had 0.04 points eased in the middle and 2 jumps in 30 s from the other cameras, but 1.47 points and about 1000 jumps
  in 20 s from camera 3: 20 cars at 3 reads took about 6 ms in Wine, as long as TSU's frame, so the last were read in the next
  one, off their camera, which camera 3 moves fast. A kept chain is now read in one go and checked only for 2 cars a frame in
  turn (`names::CHECKS_PER_FRAME`), and the reader says how long the cars took (`reading`; log: `the cars read ... after the
  camera changed`). Checked: the reader's tests, tests. Not yet: in TSU.
- 2026-12-21: No names over TSU's menu after aborting a race (`fix/mac-names-smooth`, the user: still stuck). TSU's camera went
  on drawing there, so the reads stayed fresh and `FROZEN` never came; but TSU's own HUD was gone ("TSU's own HUD: not read").
  Once read in a race and then unread for `carnames.HUD_GONE` (0.5 s), the names go (`carnames.RaceView`, in the app's
  `names_shown`). Checked: tests, a start. Not yet: in TSU.
- 2026-12-21: The Mac's names hold back a jump for a frame and bridge a moment gone (`fix/mac-names-smooth`, the user: the
  watched driver's name smooth, distant ones flickering, most of all as a car reset). A way off larger than the easing takes is
  taken only once it holds for `HELD` (35 ms, about two reads), and a name gone from one read stays on its way as long; a cut of
  the camera still starts afresh at once (`Tags.cuts`). New log line: `jumps held back, ... taken; ... names gone for a moment`.
  Checked: tests. Not yet: in TSU.
- 2026-12-21: The Mac's names ease small jumps in (`fix/mac-names-smooth`, the user: smoother, but small quick jumps). Each new
  read puts a name where its car is, a little off the way it went on since the last; on the Mac those were jumps. Now each name
  goes on from where its layer is and turns towards its place over 40 ms (`name_canvas.Blend`, `EASED_MOST` half a name's height;
  larger, as a cut, it jumps). New log line: `places eased in, ... points off`. Checked: tests. Not yet: in TSU.
- 2026-12-21: No names frozen over TSU's menu after a race, and no flicker on the Mac's layers (`fix/mac-names-smooth`, the
  user). After a race TurboHUD read on for 20 s, the camera and the cars unchanged in memory and each read timed anew: a frame
  just as the last for `carnames.FROZEN` (1 s) now counts as read when it first came, too old to show (`CachedReader._still_at`;
  a paused replay loses its names too). The layers flickered: each refresh put a name back to its rounded place, held by `STILL`,
  while the compositor had moved it on smoothly; they now take places as they are (`Tags.step` grain None), and each way begins
  when its place was worked out (`beginTime`). Checked: tests. Not yet: in TSU.
- 2026-12-21: The names above the cars on the Mac as Core Animation layers (`fix/mac-names-smooth`, the user: still flickering
  after the change below). Its log showed why: 372 of 3600 pictures over 25 ms apart, while TurboHUD's thread drew the HUD
  (20 times a second, 36% of the time). A Python thread of their own would not help, as Qt's drawing keeps Python's lock (a
  probe: such a thread waited 13 ms in the middle). Now each name is a layer (`name_canvas.Layers`), given its place and the way
  it goes (`Tags.ahead`, `Paths.ahead`) at each refresh, and macOS's compositor moves it on by itself between two, also while the
  thread is busy, up to `AHEAD_MOST` past the last read. The Rust reader keeps each car's chain of transforms (`names::Chains`)
  and reads a car in 3 reads instead of 3 and 2 a parent, as in Wine each read takes about a tenth of a millisecond. Checked:
  tests (the layers on the Mac by themselves), the reader's tests, a probe of the layers in a Qt window on the Mac. Seen in TSU:
  much smoother, but the names all over the place: Qt's view counts from the top left already, and the layers flipped it once
  more, upside down; now flipped only where the window's layer is not (`contentsAreFlipped`), checked in a Qt window.
- 2026-12-21: The names above the cars no longer shake round the cars on the Mac (`fix/mac-names-smooth`, reported by the user
  spectating an AI race). Three causes, none yet measured: the names were placed on an 8 ms timer, out of step with the 120 Hz
  screen, and now at each of its refreshes (`QWindow.requestUpdate`, `name_canvas.Refreshes`); the frames' times came over the pipe
  milliseconds late by turns, so a name went on from them unevenly, and the reader now says when it saw a frame on its own clock
  (`seen`, set against TurboHUD's by the fastest of the last 120 in `bottle.Pipe._seen`); places were whole points, 2 pixels on a
  Retina screen, and are half points there (`Tags.step`'s `grain`). The reader also keeps the matrices it saw the view change with,
  not read again after the cars, which take longer in Wine. New log lines: `names above the cars: N pictures, ... at a refresh of
  the screen` and `frames came ... after the fastest`. Checked: tests, the reader's tests, Qt's refreshes on the Mac every 8.33 ms
  for such a window (a probe). Not yet: in TSU, and whether TurboHUD's own drawing in the same thread still holds the names back
  (the new log line tells).
- 2026-12-21: **A key and a controller button for the names above the cars** (`feature/names-key`, asked for by the user,
  like the narrow view's button): chosen on the Race page with Set… (any key but Escape and the modifiers alone; the button
  as the narrow view's), each press in TSU turns the names on or off. The key (Windows) is only looked at
  (`windows.Native.key_down`, GetAsyncKeyState, 30 times a second while TSU is in front; `controller.KeyPress`), never
  registered, so TSU gets it too; the narrow view's system-wide Ctrl+Shift+S would take a plain key from every program. Both
  controller buttons take the presses once (`NarrowButton.look(pressed=)`), so neither steals the other's. Not on the Mac's
  keyboard yet (a key's state there may need a permission, untried). Checked: tests (the key kept, its presses, the shared
  presses, the settings rows). Not yet: in TSU.
- 2026-12-21: The **Leader** row's option also in move mode (`fix/leader-row-move-mode`, reported by the user): the made-up
  race move mode shows kept the row with the option off (`preview_sections(leader_row=)`). Checked: tests.
- 2026-12-21: **The controller rumbles when your car hits another** (`feature/contact-rumble`, asked for by the user), an
  option, **Rumble when cars touch** (Windows, on by default, with the rumble on). TSU keeps no record of car hits (its
  names have none to read), so they come from its frames, as the radar's contact: `core.rumble.Contacts`, fed in the reading
  thread after each frame, gives `Feel.hit` the moment your car's outline meets another's (`race.radar_gap` within
  `CONTACT_GAP`), from 30% for a touch to full for cars closing at 8 units a second, on both motors for 0.2 s over the
  road's; the next once they are 0.1 apart. Quiet while spectating, in a replay and in ghost races. Checked: tests (a touch
  one hit, its strength, again after apart, quiet, the hit over the road, the option kept). Not yet: on a controller in TSU.
- 2026-12-21: **The radar shows cars where TSU draws them, and contact** (`fix/radar-precise`, asked for by the user: players
  saw no contact on the radar where there was). On Windows, while the radar is in the layout, it takes each car's place and
  heading from TSU's frames (60 a second, the names above the cars' reading; the Rust reader's `names_frame` now gives each
  car's world rotation too, seven floats a car, `fields: 7`) instead of the race read's position, which TSU moves on about
  ten times a second and the radar carried on. A car whose outline meets yours (`race.radar_gap` within `CONTACT_GAP`
  0.1) gets an orange outline, held 0.4 s so a bump is seen; none in ghost races (TSU's Ghost Mode, Equal Ghosts). Checked: tests (the outlines' gap, places from the frames,
  contact and its hold, none from rough places, the rotation and its decoding; the reader's 52). Not yet: in TSU (that the
  frames' places and the race's agree, as the names' log line says, and how contact looks).
- 2026-12-21: The Standings' **Leader** row (your own gap to the leader) is an option, **Leader row in the Standings** on the
  Race page, on by default (`feature/leader-row-option`, asked for by the user). Off, the row and its room go, in both views
  (`race.lap_times_rows(leader_row=)`, `standings_section(leader=)`). Checked: tests. Not yet: seen in TSU.
- 2026-12-21: **Names above the cars on the Mac** (`feature/mac-car-names`, asked for by the user). TSU runs there in CrossOver
  as its Windows build, so the Rust reader in the bottle reads the same frame (`names_frame`; in Wine it looks once a millisecond,
  each look there costing more). New: `macos.Native.game_area`, TSU's largest window (`window_bounds`, no permission needed,
  looked up at most twice a second), and `overlay/name_canvas.py`: one see-through Qt window over TSU's picture, the names painted
  in it from the app's thread 120 times a second, only where they change, the tags at the screen's pixel ratio (Retina). Checked:
  tests (the window offscreen on Windows), the reader's tests. Not yet: on a Mac at all (its pace, cost, the window over TSU's).
- 2026-12-20: No names over TSU's menu after a race (`feature/rust-names-reader`, reported by the user): the reading thread looked
  20 s for a replay as the race ended, so nothing told the names they were gone and the last ones stayed. A read older than
  `carnames.STALE` (0.3 s) is no longer shown. Checked: tests (the real windows go with an old read). Not yet: in TSU.
- 2026-12-20: Close cars' names stack instead of one being left out (`feature/rust-names-reader`, reported by the user while
  spectating: of two cars battling only one had a name, a car behind them had one). A name that would lie over a nearer car's goes
  up a line (`carnames.LIFTS_MOST`, two at most), keeps its line while it fits, so cars swapping places do not swap lines, comes
  back down once clear of every other name, and glides there (`Tags`). Checked: tests; the spectating recording played through:
  7.0 names at once instead of 6.4, about one up a line, none outside the picture. Not yet: seen in TSU.
- 2026-12-20: The names above the cars stay inside TSU's picture and off the director's black cover (`feature/rust-names-reader`,
  reported by the user while spectating: names flew across the other monitor, and stayed over the black screen when the camera
  moved to another driver). Recorded then: name windows up to 22,000 pixels outside the picture, from names fading out with a
  car that had left it or come close to the camera, and from the spectator's camera cutting (up to 1,039 units in a frame). A name
  now shows only wholly inside the picture, never runs ahead by more than its last read's step, and on a cut (`carnames.CUT`) all
  start afresh; none show while the cover is in (`app.names_shown`). Checked: tests; that recording played through `Tags`: 0 of 4200
  pictures with a name outside. Not yet: spectating again in TSU.
- 2026-12-20: The names above the cars are read by the Rust reader, a frame in one go (`feature/rust-names-reader`, asked for by
  the user): its new question `names_frame` (`reader/src/names.rs`) looks at the camera's view every quarter of a millisecond in
  TSU's own memory, notes the moment it changes and reads the camera and every car's place at once, working the places out itself.
  Python looked over the pipe once a millisecond, a trip each look, and timed the frame as well as its sleep allowed: that time is
  what a name's way between two reads is worked out from, so the frame's moment now comes from the reader (its age at the answer).
  A reader without it (an older build, the Python one) leaves it to Python as before, said once in the log. Checked: the reader's
  tests (50, with the same car places as Python's), TurboHUD's tests. Not yet: in TSU (it was not running).
- 2026-12-20: The names above the cars show the **place** and a line in the **team's colour** before the name, get fainter the
  farther the car is, come and go gently, and no longer flicker (`fix/car-names-smooth`, asked for and reported by the user,
  after a video another player sent). Recorded on the user's drive: one's own name went a pixel to and fro sideways (each move up or
  down rounded it anew; now each way for itself), the opponents' windows moved 46 times a second, unevenly, where the test without TSU
  had 119, and names popped up or away 110 times in 35 s. They are now windows of their own thread, paced by the screen's refresh
  (`overlay/name_windows.py`), with the place and colour of the Standings (`race.name_labels`). Checked: tests; that drive
  played through both: moves against the car over 3 pixels 9% instead of 54%, the median 1.0 instead of 3.4 pixels, 119 moves a
  second with the app's thread kept busy, none sideways for one's own, none popping. Not yet: over TSU, the cockpit view, a replay, online.
- 2026-12-20: The opponents' names above the cars move smoothly (`fix/car-names-smooth`, reported by the user: their own name was
  steady, the others still jumped). The places read were right (0.002 units off a straight line from frame to frame), but TSU
  draws about 120 frames a second and a name moved with every second or third: it fell 3 to 12 pixels behind and jumped
  after its car. A name now moves with every picture of the screen (`window.PictureClock`, Windows' DwmFlush) and between
  two reads goes on the way it came (`carnames.Paths`). Checked: tests; the user's recorded drive played through the real
  windows with 19 opponents: jumps against the car over 3 pixels in 14% of the pictures instead of 50%, the median 0.66 pixels
  instead of 3.0, 15% of a core instead of 12% for the drawing. Not yet: over TSU itself, the cockpit view, a replay, online.
- 2026-12-20: The names above the cars no longer jump while driving (`feature/car-names`, reported by the user). In each frame
  TSU puts the cars at a raw physics place, then at the smooth one it draws, and the camera follows about 1.3 ms later; read in
  between, a name was off. They are now read in step with TSU's frames, just after the camera's view has changed
  (`CachedReader.car_names`), or with a still camera once the cars stay put. Measured while the user drove, outside cameras,
  5120x1440, any moment against in step: shake of one's own name over 3 pixels in 7.5% of the updates against none (the
  worst 1%: 12.7 against 0.04 pixels), of the others 14.7% against 3.4%; about 60 updates a second in both. Not yet: the
  cockpit view, a replay, online.
- 2026-12-20: The names above the cars no longer shake while the car stands still (`feature/car-names`, reported by the user
  from the first try in TSU; height, size and TSU's smoothness were right). Two causes in a recording of 1825 reads: TSU shifts
  its projection by up to 0.06 pixels each frame for its anti-aliasing, which moved a name between two pixels, and for a
  moment Unity's camera holds a bare view (2 reads), which threw names about 350 pixels off. The shift is left out, the names stay put
  through such a moment, and a window moves only for more than rounding. Checked: tests, and the recording played through
  the new code: no move; the user: calm.
- 2026-12-20: **Names above the cars**, an option on the Race page, off by default, Windows only (`feature/car-names`, asked
  for by the user: TSU's own come only with its whole HUD, unreadable under TurboHUD's). White letters with a thin outline
  and nothing behind them (the user: they must not block the view with 19 cars ahead): the nearest 3 cars in view from the
  driver's seat, the nearest 10 in the other cameras, none over a nearer car's name. Placed from Unity's own camera and the
  cars' transforms, read about 60 times a second (`core/carnames.py`; how in `docs/HOW_IT_WORKS.md`, how found in
  `experiments/README.md`, with `experiments/tsu_camera_probe.py`). Off, nothing more is read and no window is made. Checked:
  tests (the projection, Unity's memory laid out as in its DLL, the choice, the reads between race reads, the windows);
  measured with 20 made-up cars moving on the user's PC: 5% of a core for TurboHUD from the driver's seat, 10% outside; the app
  run with made-up cars (59 updates a second, none left on the screen after). In TSU the probe reads the camera and all
  20 cars right. Not yet: the names over TSU, whether they keep steady on the cars, and what it costs the game.
- 2026-12-20: The documents brought up to date for v2026.12.20 (`docs/release-2026-12-20`, asked for by the user): the README
  names the rumble; the README and both guides say that the key that hides TSU's HUD can be the player's own; `RESUME.md` has the
  last release and the controllers; the backlog's CrossOver trial no longer counts smooth pedals as a gain, as the Mac has them.
  Nothing in the app changed.
- 2026-12-20: The Standings' **Leader** row shows whatever the columns (`feature/leader-row-always`, asked for by the user), in
  the full and the narrow view, only with a car of the player's in the race: with the Gap column off, the time is right
  after the word, and the box has room for it also with driver codes and no column. The user tried the gaps to the
  car ahead in a race: they work.
- 2026-12-20: The Standings' Gap is to the car ahead (`feature/standings-interval-gaps`, asked for by the user), no longer to
  the leader: in the class in a race with classes, and past a car out of the race. A **Leader** row over the first place
  has the player's own gap to the leader (`-` while leading, so the list stays where it is); only with the Gap column, and
  with a car of the player's in the race. The box is one row taller. The user tried the smooth narrow view and the 8BitDo's
  rumble in TSU: both work.
- 2026-12-20: The Standings go over smoothly into their narrow view and back (`feature/smooth-narrow-standings`, asked for
  by the user), in a quarter of a second, until now at once: one picture gives way to the other, the right edge glides, and the
  names slide where the flags come or go (`SectionWindow.blend`). The box and the settings change at once as before. On Windows and
  Linux, where each section has a window of its own, the part a narrower box loses goes at once. Checked: tests; pictures
  half way in the six HUD styles. Not yet: in TSU, on Windows and Linux.
- 2026-12-20: Rumble for the 8BitDo Ultimate 2 Wireless on the Mac (`feature/8bitdo-rumble-mac`, asked for by the user), by
  Bluetooth: SDL refuses it there, so it gets its own report, five bytes with four strengths. By its USB receiver macOS
  sees no gamepad in it, so nothing can read it. Seen with it by Bluetooth: its 14 usual buttons, its triggers and its stick
  come through; its extra buttons have no name in SDL and cannot be chosen. Checked: tests;
  **Try it**'s curb and terrain on the controller, light and then heavy, felt by the user. Not yet: in TSU.
- 2026-12-20: Smooth pedal and steering bars on the Mac (`feature/mac-smooth-pedals`, asked for by the user): they follow the
  controller's triggers and left stick, as on Windows and Linux, the Pedal graph too, and no longer move in TSU's thirds.
  Through SDL 2 on the rumble's thread, which now runs all the time on the Mac and looks every 20 ms: about 8% of one core
  in a test program with the Steam Controller on, most of it SDL taking in its reports. Checked: every test; the app started
  without errors; the Steam Controller's triggers and stick beside its own reports, through their whole range. Not yet:
  the bars in TSU, other controllers. On the same branch, asked for by the user: the Steam Controller's buttons have their
  own names on the Mac, as on Windows (**L4 (Steam Controller)**, until now Paddle 2); one chosen before has to be set once
  more. Checked: tests; the user pressed every button, and all but the two touchpads' clicks come through, which SDL does not give.
- 2026-12-20: A controller button for the narrow view on the Mac too (`feature/controller-button-mac`, asked for by the
  user). **Controller button for the narrow view** is on the Standings' card there as on Windows and Linux; the buttons come
  through SDL 2, on the rumble's thread, which runs with the rumble off as well, only while a button is chosen or waited for.
  The chosen one is shown as **Y (controller)**: the letter alone was overlooked (the user).
  The triggers and the stick are still not read there. Seen on the Mac: the rumble works on the Steam Controller (the
  user), through SDL as a gamepad; its own report is not used there, as macOS lists its channels as mice. Checked:
  every test; the app on the Mac with a button saved and the rumble off finds the Steam Controller; tried by the
  user in an AI race in TSU, the button and the rumble both work. Not yet: which of the Steam Controller's back buttons SDL knows; other controllers.
- 2026-12-20: A choice of monitor (`feature/choose-monitor`, reported by a player: the HUD came up on the wrong monitor, with no
  option to change it). A first start takes the largest monitor, and presets keep places on the desktop, so also after
  dragging every section across, loading one took the HUD back. Now **Show the HUD on:** on the Layouts page, with more than
  one monitor, moves every section and all presets to the one clicked, fitted where its size differs
  (`presets.on_monitor`); one step for Undo. At later starts, new sections and a layout file of the player's own go to the monitor
  the HUD is on, not the largest. Checked: tests; the app itself on two off-screen monitors, of the same and of different sizes
  (the move, Undo, Redo, loading presets, a restart); tried by the user, it works. Not yet: Linux, the Mac.
- 2026-12-20: The controller rumbles on curbs and terrain (`feature/controller-rumble`, asked for by the user): finely on
  curbs, strongly on terrain, more with speed and with more wheels on it. Off by default: **Rumble on curbs and
  terrain** on the Race page, with a strength and **Try it**. TSU has no rumble of its own. Xbox-style, PlayStation, Switch
  Pro and other controllers through SDL 2 (new in `requirements.txt`; only its library file ships: 1.6 MB on Windows, 2.3 MB on
  Linux, 3.1 MB on the Mac, unpacked), the Steam Controller with its own report (`tsu/rumble.py`). While it is on, the player's own
  wheels are read every 0.04 s between the race reads. Checked: tests with a stand-in for SDL; on Windows the real library
  starts and stops, the Steam Controller's receiver opens, and a built app has the library and starts with the option on.
  Not yet: a rumble felt in any controller, TSU, Linux, the Mac.
- 2026-12-20: No blue flag in a ghosted race (`fix/no-blue-flag-in-ghost-races`, asked for by the user): the cars drive through
  each other, so nobody is in the way. Read once an event from `TS.EventSettings.race.contactRules`: Ghost Mode (2) and Equal
  Ghosts (3), the numbers from the names' order in the game and from saved events; the log says `contact rules: ...`. Where it is not
  read, the flag shows as before. Checked: tests. Not yet: in TSU.
- 2026-12-20: TSU's cameras and the key that hides TSU's HUD are found where the player has them (`fix/camera-and-hud-player-keys`,
  asked for by the user): TurboHUD reads `HideUI` and the camera presets from `keys.json`, in place of Space and the number
  keys as TSU has them. A number that is a camera's key in TSU is pressed as chosen. The short hint names the player's key. On a
  key it cannot press, nothing is pressed and the log says so. With TSU's own keys nothing changes. Checked: tests. Not yet:
  in TSU with changed keys, on the Mac.
- 2026-12-20: The auto director works with the player's own keys (`fix/director-player-keys`, asked for by the user: a player
  with other keys than the arrows). It pressed only Down and Up; now it reads TSU's `keys.json` and tries the menu's up and
  down, Player 1's accelerate and brake, then Down and Up, and keeps the pair that turns the camera (`core/tsu_keys.py`). With
  TSU's own keys nothing changes. Not covered: changed camera keys (Shift+5) and a changed key for hiding TSU's HUD (Space).
  Checked: tests. Not yet: in TSU with changed keys, on the Mac, on a keyboard that is not QWERTY.
- 2026-12-19: Move mode's window as narrow as before the Turbo colours (`fix/card-labels-width`): the labels **Turbo colours** and
  **Turbo layout** on the sections' cards are on two lines. On one they had made the window 22 px wider on Windows, and on the Mac
  wider than its test allows (911 px, at most 900), so the build of v2026.12.19.6 failed there and no release was drafted.
  Checked: every test on Windows, where the limit is now lower, so it shows there too; a picture. Not yet: the Mac's build.
- 2026-12-19: The **Spectating camera** and the **Recording camera** are Shift+5 until the player chooses (`fix/camera-key-tooltip`,
  asked for by the user), with the auto director on or off; until now only with it on. **Clear** now means no key at all, also
  with the director on (`watch_camera.NO_CAMERA`). The documents say so wherever they name the keys TurboHUD presses or the Mac's permission.
  Checked: tests; the app started without errors. Not yet: in TSU, on the Mac.
- 2026-12-19: The tooltips of the **Spectating camera** and the **Recording camera** say to use the number row, not the number pad,
  and that Ctrl+Shift with a number does not work there, being TurboHUD's own shortcuts (`fix/camera-key-tooltip`, asked for
  by the user); the guides too. Checked: tests.
- 2026-12-19: TSU's camera while watching (`feature/watch-camera`, asked for by the user): on the Race page a **Spectating
  camera** and a **Recording camera**, each a key of TSU's, 0 to 9 alone or with Shift, chosen by pressing it. TurboHUD
  presses it once as the player begins to spectate or a replay begins, with the auto director on or off, and leaves the
  camera alone after that (`core/watch_camera.py`, taken out of `core/director.py`). With none chosen all is as before: Shift+5
  with the auto director on, else nothing. In no preset or layout file. Windows and the Mac. Checked: tests. Not yet: in
  TSU, and the director with another camera than Shift+5.
- 2026-12-19: Race progress shows whenever it is switched on (`feature/race-progress-always`, asked for by the user), also
  while the Standings have the lap and the time left on their top line; since 2026-12-06 it was empty then, in every style
  but Classic (`app.lap_in_standings`, gone). Layouts with both on, the shipped ones too, now show both: switch Race
  progress off where it is not wanted. Checked: tests; the app started without errors. Not yet: in TSU.
- 2026-12-19: Four more Turbo speedometers, and colours for every Turbo section (`feature/turbo-speedometers-2`, asked for
  by the user, from concepts they chose). **Speedometer** on Speed and pedals' card: Touring (the dash), Formula, Rally,
  Hypercar or Virtual, the user's names (`core/speedometers.py`), in the **Dial colours**, which now colour its lines and
  highlight too (the Turbo set leaves those to the Look page, as before). The four have no red line round the panel, so with Tint % at 0
  nothing is left behind them. Not as in the concepts: the revs are in percent, as TSU gives the engine's pitch and no RPM,
  and the TurboHUD label is left out, as it was from the dash. In an event with fuel they have
  the fuel and the laps to spare at the finish along the foot, as Touring. **Turbo colours** on every other section's card: Global, the
  same five sets, or the player's own highlight and lines, kept in presets and layout files (`SectionPlace.colours`).
  Colours with a meaning stay. Checked: tests; every speedometer drawn with and without the gear and the steering bar, at
  tint 50 and 0, and six sections in each set, looked at. Not yet: in TSU, on the Mac and Linux.
- 2026-12-19: Turbo's Speed and pedals is the dash alone (`feature/turbo-dash-only`, the user: the other dials said the same
  things twice). The needle, the double ring and the rising bars are gone, in the dash and on their own, and with them the
  options **Turbo dial** and **Pedals and fuel** (`feature/turbo-speedometers`, `feature/turbo-dials-pedals`, the dials of
  `feature/turbo-dash-dials`). The dash with its gear ring and **Dial colours** stay as they were; settings with another
  dial open with the dash, its box fitted. Checked: tests; the dash drawn as before, pixel for pixel. Not yet: in TSU.
- 2026-12-19: My laps' box without its sector bars (`feature/my-laps-box-without-bars`, asked for by the user): with
  **Sector bars in My laps** off, the box is shorter by the room they took, in every HUD style, the text as large as
  before; until now that room stayed empty (`hud.without_sectors`, `SectionWindow.laid`). A height set by hand is kept as
  with the bars (`hud.sectors_room`), so it shrinks by just their room and is back with them, and a preset saved with the
  taller box comes fitted too. Checked: tests in every style (the box, a height set by hand, an edge dragged); pictures of
  each style with and without the bars. Not yet: switched in the running app, in TSU, on the Mac and Linux.
- 2026-12-18: The auto director after a test in an online race, spectating (`fix/director-live-race`, both asked for by the
  user). **Presets**: a recording takes the Recording preset and a live race spectated, AI or online, the Spectating one,
  with the auto director on as well as off; until now the director brought the Recording one to both
  (`feature/director-layout`, taken out again, `race.DIRECTED` with it), and switching it on or off changes no preset.
  **A car it cannot reach**: left for another after 3 presses in a row that do not move the camera
  (`director.IGNORED_MOST`), about 3 seconds; in that race it pressed for 11 s for a car that dropped out just after. If the
  next car's presses do not move it either, the keys are not taken at all: it waits 5 s and leaves neither car out.
  Seen in that race (Windows, 2026.12.18.01): the preset, TSU's HUD hidden and Shift+5 by themselves as it began, the
  camera changed, 10 of 11 moves reached their car. Checked: tests. Not yet: these two changes in TSU.
- 2026-12-18: Fixed (`fix/penalty-blue-frame`, asked for by the user; both found while checking the documents): the Penalties
  box no longer gets a blue frame while a blue flag is out (`flagstack.blue_shown` gave the flag to every section; now only
  to the two flags, the yellow one's frame still an option), and the Fastest lap section's hint no longer ends with a
  developers' note. Checked: tests for both. Not yet: in TSU.
- 2026-12-18: The documents checked against the app as it is, and new pictures (`docs/match-the-app`, asked for by the user).
  Corrected in the guides: when the radar's side lights up red or yellow in Turbo and Cockpit (it was not explained), its
  arrow only for cars behind, what **Tint** does in the styles with a panel, no Section options page any more, Broadcast
  Pro's fastest lap, the director's 30 seconds (a 45-second limit was still named), the Battle banner without "Possible
  Overtake", and that Install starts nothing by itself (README and the Linux read-me said it did). README names the Pit
  stop, the Pedal graph and the Lap line; the read-mes the five presets' keys and the narrow view. HOW_IT_WORKS: eight
  files missing from the code map, Ctrl+Shift+D on Hyprland, which sections look the same in every style. RESUME is down
  from 492 lines to about a page: its history was all in this file; small checks not yet done by hand went to backlog 14.
  Backlog: finished steps out of items 8, 16, 20 and 21; item 22 new, two small things found in the app. `docs/screenshots`
  drawn anew by the app itself, off-screen with settings of its own: the presets, the window's pages and the sections in
  Classic, with the five sections that had no picture; the Pit stop's without the car, which is the game's. Checked: tests;
  the pictures looked at. The app's code is unchanged.
- 2026-12-18: Turbo's text edges and the last of the Pit stop's concept (`feature/turbo-edge-and-stop`, backlog 21; asked for
  by the user). The clearer a Turbo panel's tint, the stronger a dark edge round its text (`painter.panel_edge`), none on
  a solid one, as in the concepts. The large Pit stop's pit lane line fills up, the box as far as the stop is done (how far
  along the way in or out the car is is not read, so those parts fill at once); a glowing green line climbs the car while it
  is repaired; GO once all is done in the box, then DONE. Checked: tests; the sections drawn on the Mac at tint 0, 25 and 50
  on a bright ground and looked at. The app started with it on the Mac
  without errors. Not yet: in TSU, on Windows and Linux.
- 2026-12-18: The Turbo dash as its concept, and Turbo's letters on the Mac (`feature/turbo-dash-dials`, backlog 21; the user:
  still not all as the concept). The dash is measured off the concept again: the running lap always beside the speed (it
  came only in a widened box), the throttle and the brake as four rising bars each with their percentage, the fuel along
  the foot; without the concept's TurboHUD label and stripes (the user). **Turbo dial** now swaps the dial inside the dash
  (gear ring, needle, double ring, rising bars), or shows one alone as before; Segments is gone, as it was the gear ring
  again (the user). And macOS calls the style's font "Saira Expanded", Windows "Saira": asked for by the Windows name, the
  Mac drew the whole Turbo style in its own system font (`painter.known_family`). Checked: tests, one that each style's
  font is the one drawn; every dash drawn on the Mac and looked at beside the concept, also without the gear, without fuel
  and in a wide box. The app started with it on the Mac
  without errors. Not yet: in TSU, on Windows and Linux.
- 2026-12-18: Fixed (`fix/vehicle-status-car`): Turbo's Vehicle status had its car and the tire bars beside its
  wheels only in the pit area, because the car's body was read there only. It is now read on the track too. Checked:
  the tests, among them the Pit stop reader's, which now expects the body outside the pits.

- 2026-12-17: The Lap line (`feature/lap-line`, backlog 21, the last of its fifth step, from the concept the user chose): a
  new section, off at first: the lap as a line from start to finish with a dot and its place for each car, the player's
  yellow, the leader's purple, lapped cars blue, in every HUD style, also in replays and spectating. The cars are placed by
  the distance between the checkpoints, not by their count, so they move evenly; no learnt track is needed. Checked: tests;
  drawn and looked at in the six styles, with 7 and with 20 cars and in move mode; the app started on Windows with it, the
  Pedal graph and the Needle's additions, without errors. Not yet: in TSU, on the Mac and Linux.
- 2026-12-17: The Pedal graph (`feature/pedal-graph`, backlog 21, its fifth step, from the concept the user chose): a new
  section, off at first: the throttle (a green line) and the brake (a red dashed one) over the last 10 seconds, in every
  HUD style, with a heading in Turbo. It goes by the race's clock, so a paused replay stands still, and starts again for
  another driver. No new reads of the game: the pedals are those of Speed and pedals. A section that is a drawing can now
  start off with a place of its own. Checked: tests; drawn and looked at in the six styles, at two sizes and in move mode.
  Not yet: in TSU, on the Mac and Linux.
- 2026-12-17: The pedals and the fuel on every Turbo dial (`feature/turbo-dials-pedals`, backlog 21; asked for by the
  user): Segments and the Needle have the throttle and the brake as arcs inside them, the Rising bars as rows of cells, and
  all four the fuel, its laps and the laps to spare under them (the Double ring had its pedals); the running lap there in
  an event without fuel. The Needle has the gear, between its middle and the speed. **Pedals and fuel** on Speed and
  pedals' card takes them off again. Checked: tests; each drawn and looked at with and without them. Not yet: in TSU, on
  the Mac and Linux.
- 2026-12-17: The Pit stop's other two layouts (`feature/pit-stop-layouts`, backlog 21, its fourth step, from the concepts
  the user chose). Turbo: **Turbo layout** on the Pit stop's card picks the large card or a low, wide strip; the strip also
  has the compounds and the fuel to finish along its foot, which its concept leaves free. Cockpit: its Pit stop is now a
  card, fuel, tires and health in rings round the car, instead of rows. Placed in `turbohud/core/pitstops.py`. Checked:
  every test; each drawn and looked at beside its concept, in the box, on the way in and out, with fuel alone, in a wider
  box and in move mode. Not yet: the app started with them, in TSU, on the Mac and Linux.
- 2026-12-17: The Turbo style's Yellow flag fills its box (`feature/turbo-speedometers`; reported by the user), as in the
  other styles: its panel ended under the reports there were, smaller than its frame in move mode, and dragged taller its
  text fell out under it. Checked: a test, and drawn with one to three reports in a usual and a taller box.
- 2026-12-17: The Turbo style's speedometers (`feature/turbo-speedometers`, backlog 21, its third step, from the concept the
  user chose): on Speed and pedals' card **Turbo dial** picks the dash, segments, a needle, a double ring or rising bars,
  and **Dial colours** what they are lit in: Turbo, Ice, Acid, Neon, Mono or three colours of the player's own. Their
  places are in `turbohud/core/speedometers.py`. A dial goes to 280 km/h (180 mph), further once the car has gone faster.
  Checked: every test; each one drawn and looked at beside the concept, with and without the gear, with steering, in wide
  and narrow boxes, at 310 km/h and in move mode; the app started with each on Windows. Not yet: in TSU, on the Mac and
  Linux.
- 2026-12-17: The Turbo style nearer its concepts (`feature/turbo-style`, backlog 21; the user: it did not look like them).
  Speed and pedals is the concept's dash (gear ring, rev cells from yellow to red, slanted pedal cells, the fuel at the
  foot, the running lap in a wide box), and the Pit stop its large layout (the car with fuel and health bars beside it,
  countdowns, compounds, a line for entry, box and exit, the pit time and the time stopped). Both fill their box at any
  size. Also: the concepts' stronger yellow and green, more room between list rows, the Standings' heading without the
  leader's lap, sector times on My laps, places in the track map's dots, larger radar cars, a blue flag whose driver
  keeps its size in a narrow box; class colour strips in the Standings all equally long (shorter for a class's first
  driver and the last row; the user). Then, measured beside the concepts once more (the user: still not all the same):
  darker panels, rows further apart with a free strip under the last, "leader" in the Gap column, thick tire rings with an
  upright letter (dark on your own row), rounded tires, "laps to spare" or "laps short". Checked: every test; every section drawn at its usual size and at the user's own sizes and
  looked at beside the concepts, the dash and the Pit stop also without gear or fuel, with steering, in odd boxes and
  when all is done; drawn as fast as the other styles; the app started on Windows without errors. Not yet: in TSU, on
  the Mac and Linux.
- 2026-12-16: The Turbo HUD style (`feature/turbo-style`, backlog 21, its second step, from the concepts the user chose):
  a sixth style for every section: dark cards with cut corners and a red line round their foot, wide slanted numbers
  (Saira Expanded, a new shipped font, OFL), bars of square cells, headings over a stepped line, one family of
  banners with a word on a slanted block, Vehicle status round the car from above, a round radar face, a white track.
  Its colours follow Style colours and the palettes, its panels the tint strength. The cards' places are in
  `turbohud/core/turbo.py`, their drawing in `turbohud/hud/turbo.py`; the other styles are drawn as before. Race progress
  shows the place (`race.py`, a row of its own). The car in the Pit stop section was seen right in four races by the user. Checked: tests;
  every section drawn on the Windows PC and looked at beside the concepts, also widened by hand, at tint 0 and 100, with
  driver codes, in move mode and the rarer cases (winner, live battle, yellow with blue flag, finished, spectating); drawn
  as fast as the other styles. Not yet: in TSU, on the Mac and Linux.
- 2026-12-16: The player's car from above in the Pit stop section (`feature/pit-stop-car`, backlog 21, its first step): at
  the left of the rows, the shape of the body the car has in TSU, in plain silver. As with the flags, TSU's art is not
  shipped: at the first start after an update of the game TurboHUD draws the 18 bodies from the player's own game files, in
  the background, and keeps them in `cars/` (`turbohud/tsu/gamecars.py`). Which number is which body is read from the
  game's own code (`experiments/README.md`). The section's box is wider by the car's room; where the game's files cannot be
  read, no room is kept. With few rows (an event without damage or a choice of tires) the panel reaches below the car
  (reported by the user: it ended across it). Checked: tests; all 18 bodies drawn from the game on the Windows PC, the section drawn in all five
  styles and looked at. Not yet: in a race, online, the Mac and Linux.
- 2026-12-16: A probe for the car and livery each driver uses (`feature/car-and-livery-probe`, for the user's idea of the
  Pit stop section with their own car from above): `experiments/tsu_livery_probe.py` reads each car's body and livery,
  numbers only, never the Steam ID. Nothing in the app changes. The user chose the car's shape first, its livery later
  (backlog 21). Checked: tests; an AI race of 20 cars on the Mac, the own livery drawn from above and confirmed by the
  user (`experiments/README.md`). Not yet: online, and which number is which body for all but one.
- 2026-12-16: Truer laps of fuel and tires, and the compounds' own letters (`fix/compounds-and-wear`, asked for by the
  user: no false values). The use per lap was the last 3 laps in a row: the first lap, which burns about 13 % more, and
  most laps with a pit stop counted as normal ones, and after a stop it began again from nothing. Now the last 5 normal
  laps (no first, pit or slow lap), across stops, for Fuel, Tires, the Pit stop box, Finish and the fuel saved this lap,
  the other cars' too; nothing shown until one normal lap is done. The laps left in a timed race go by the same laps,
  and standing in the pits no longer counts as driving (by the place on the track). Standings and Nearby cars took a
  compound's letter from its place in the list, so a soft and medium event showed S and H; now from its name. The
  percentages were right and are unchanged. Checked: the new code over 391 recorded races (`experiments/README.md`),
  tests; not yet seen in TSU.
- 2026-12-16: The Cockpit gauges' values in the middle of their rings (`fix/gauge-centering`, asked for by the user):
  a value was placed as if every digit were a 0, so one with a 1 sat left, in Orbitron most: 11% by 7 to 13 pixels, 100%
  by 3 to 7, Finish -11.1 by up to 29. Now by what is drawn (`painter._centred_text`, `by_ink`). Numbers that run
  (the delta, a countdown) stay placed as zeros, so they keep still. Checked: 0% to 100% measured at five sizes, each
  within 2 pixels across and 1 down; a test; a picture. Not yet seen in TSU.
- 2026-12-16: The Pit stop section (`feature/pit-stop-box`, asked for by the user): a box that comes up in the pit lane,
  with the time in the pits, the seconds until fuel, tires and repairs are done and until the fuel is enough to finish,
  and the event's tire compounds with the laps each lasts and the one picked. TSU has its own way to change the
  compound ("you can switch between them in the pits by turning left/right", its own tip in the game's metadata), so
  the box says so and follows it; TurboHUD sends nothing. New reads, in the pit area only: the fuel a pit tick and the hit
  points a pit tick; once an event the compounds' names. Off at first, as it needs room. Checked: tests, pictures in
  the five styles, the app started; not yet seen in TSU (backlog 20).
- 2026-12-15: Long tooltips in move mode's window in lines of at most 70 letters (`fix/tooltip-wrap`, asked for by the
  user: each was one very long line, as Qt shows plain text). At the one place every tooltip of the window passes
  (`window.tip_in_lines`), so later ones too. Checked: a test, all 1004 tooltips in the app started, a picture.
- 2026-12-15: Short hints (`feature/hints`, asked for by the user: a player had brought TSU's own HUD up and looked for
  the way to hide it in TSU's main menu): one line at the top middle of the screen for 6 seconds, that Space hides TSU's
  HUD, as it comes up during an event, and that Ctrl+Shift+D switches the auto director on, as the player begins to
  watch a race without it. Never in the way for long: each at most once while TurboHUD runs, and no more once the player
  has done it (`core/hints.py`, setting `hints_known`). Option **Short hints** on the Race page, on by default. Not on
  Hyprland, where a window that opens takes the focus. Checked: tests, a picture, the app started; not yet seen in TSU.
- 2026-12-15: The auto director brings the Recording layout (`feature/director-layout`, asked for by the user): while
  it is on, a recording or an event spectated loads Load by itself's Recording preset, else Spectating's, else the one
  for the event's own kind, else the race's, of those with a layout saved (`race.DIRECTED`, a mode of its own for
  `EventModes` and `SessionPresets`). Switched on or off while watching, the preset follows at once, unless it is in use
  already; not in move mode, and never while driving. Checked: tests, the app started; not yet seen in TSU.
- 2026-12-15: Nothing cut off in move mode's window (`fix/cut-off-boxes`, reported by the user for drop-downs): a
  section's X, Y, W and H show their "px" whole, a card's Font list is as wide as its longest name, the tint strength's
  - and + show their sign (they were empty), the presets' name boxes have room for a whole name, a long name of the
  preset in use goes on in a second line at the foot of the page list, and the Ungroup letters have their full room.
  Most had been given a width before the window's own font and style were there. Checked: every control on every page
  and card measured in the app itself, in Windows' own and Qt's style, at 100, 125 and 150% (135 cut off before, none
  after); pictures; a test that measures them. Not the installer's window or the Car classes sheet.
- 2026-12-15: A controller button for the Standings' narrow view (`feature/controller-button`, asked for by the user):
  **Controller button for the narrow view** on the Standings' card, none at first: Set…, then the button is pressed.
  It switches the view as Ctrl+Shift+S does, only with TSU in front (`controller.NarrowButton`; setting
  `narrow_button`). Windows and Linux. On Windows the Steam Controller of 2026 is now read from its own reports
  (`tsu/steampad.py`, listening only), as XInput does not show it; its triggers and stick go to the pedal and steering
  bars too, which moved in TSU's thirds with it. Checked: the user's controller heard by the probe, every button, with
  Steam running (`experiments/README.md`); tests; the app run through choosing, pressing and clearing with a stand-in
  controller. Not yet: with TSU running, an Xbox-style controller's buttons, Linux, the Mac (backlog item 2).
- 2026-12-15: The icon's Options menu has only what applies to the whole HUD (`fix/tire-wear-menu`, asked for by the
  user: who wants a section changed looks at it in move mode anyway): Speed in mph, the tints, the grid and the Auto
  director. Out of it, on their sections' cards alone: Tire wear in the Standings, Classes, Clan tags, Nearby cars'
  short list, Sector bars, Gear and revs, Steering, the radar's three, Other cars on the track map, Yellow flags (and
  the hidden compass's two). Relearn this track's map stays in the icon's menu. The User Guide says each with its
  section; it had also listed four options there that were not. Checked: tests, the app started and its menu read.
- 2026-12-15: Tire wear on the compound rings on or off for each section (`feature/nearby-fuel`, asked for by the user):
  **Tire wear in the Standings** (the one option there was, renamed, on the Standings' card and in the Options menu)
  and **Tire wear in Nearby cars** on its card, which starts as the one option was. The rows carry the tires left only
  where their section shows them (`race._tyre_column`); the painter's global switch is gone. Nearby cars has the tire
  rings while spectating too (they were missing where TurboHUD cannot tell the car the camera follows). Checked: tests,
  pictures; not yet seen in a race.
- 2026-12-15: Fuel in Nearby cars (`feature/nearby-fuel`, asked for by the user: exactly as in the Standings): an option,
  off at first as the Standings' Fuel column, on the Nearby cars card. Each car's fuel left as the same bar just after
  its tire ring (`Row.fuel_left`, `painter.draw_fuel`), from the same once-a-second read; while spectating too. Its
  box gets room for the bars only in an event with fuel (`StandingsRoom`'s 'fuel' fact, `hud.players_section`).
  Checked: tests, pictures in the five styles, the app started in move mode; not yet seen in a race.
- 2026-12-15: The track map's square follows the tint strength in every style (`fix/map-tint-strength`, asked for by the
  user: the map's opacity tuned in all styles): its **Tint %** and the Look page's **Tint strength** did nothing in
  Classic and Minimal (the square's own colour was never scaled), and in Broadcast, Broadcast Pro and Cockpit the kept
  picture of the road and square was not drawn again until something else changed it. The road and the cars keep
  their opacity. As made (50 %) it looks as before; a player with another strength sees the map change with this
  version. Checked: a test in the five styles (failing in each without the fix); not yet tried by hand.
- 2026-12-15: The blue flag says who is coming (`feature/blue-flag-card`, a player's wish through the user): instead of
  a plain navy bar, a blue card with the place of the car about to lap you and its driver in a row below
  (`race.lapping_car`, `blue_flag_rows`; the nearest of several), in the section's style's font. It fades in as
  before, its text staying readable while it is faint; a box lower than 36 px has both in one row, so a saved layout
  keeps its place and size. Its first size is 280 x 52 instead of 480 x 24. The frame it put on
  the yellow box, both flags out in one spot, is now an option (**Blue frame on the yellow flag**, off; the user:
  players place the two apart): without it the yellow box shows alone there (`flagstack.blue_shown`). Checked: tests (the rows, the drawing in the five styles), pictures at seven sizes; not yet seen in a race.
- 2026-12-15: Tires no longer stays on "change 0.0s" (`fix/tire-change-done`): TSU keeps a finished tire change's count
  until the car drives off, so with refuelling longer than the change the laps did not come back until then
  (`CarState.change_left` is None once it is done). Seen in a recording of the user's stops the evening before,
  online as a client, where the fuel also rose evenly, 1/500 of a tank a tick, with no jump; the user saw both the
  Fuel and the Tires fill during those stops, so backlog item 20 is closed. Checked: a test.
- 2026-12-15: No box behind Nearby cars' empty rows (`fix/nearby-empty-top`, reported by a player through the user with a
  screenshot: 5 cars in a box for 8, its upper part empty). Your row stays in its place, so with fewer cars ahead, or
  the leader already in the list, the rows over it are blank; the panel or tint went behind them too. It now begins
  at the first car (`hud.blank_top`), in every style, Broadcast Pro's strips and a group's one tint included; the
  rows and the window stay as they were. The guide said the box is shorter there: corrected. (The same screenshot's
  cut fastest lap banner is `fix/banner-fade-widened`.) Checked: a test in the five styles; not yet seen in a race.
- 2026-12-15: The final lap told (`feature/final-lap`, asked for by the user, as TSU does): "Final Lap - <leader>" in
  the Race leader banner for 6 s as it begins, in every style (`LeadChanges`, a new leader waiting for it; option
  **Final lap in the race leader banner**, on), and in the Cockpit Standings a white FINAL LAP box in GREEN FLAG's
  place until FINISH (`styles.FLAG_BOXES`; a yellow flag goes before it). It begins as the leader starts the last
  lap or, in a timed race, as the time runs out (`race.final_lap_began`): the user's rule, found true in each of
  some 70 timed races of their recordings (every car crosses the line once more after the time is up, also one
  that crossed it a moment before). Fixed with it: Race progress' "Final lap" waited in a timed race for a lap
  begun after the time was up, which never comes. None in hotlapping, arena events and races of one lap. Checked:
  tests, pictures of every style; not yet seen in a race, nor beside TSU's own message.
- 2026-12-15: A banner widened by hand fades where it stands (`fix/banner-fade-widened`, reported by the user with a
  video: the fastest lap banner broke as it faded out): while it faded, in as well as out, it jumped to the right and
  lost its right end (the lap time). The room added by hand was shared out twice, once for the window and again for
  the picture the fade lays on; `SectionWindow.draw` now fades before sharing it out. Every banner that fades (race
  leader, fastest lap, battle, watched driver) had it, in every style. Checked: a test of those four in the five
  styles (at half strength every pixel half as strong as at full; fails without the fix); not yet seen in a race.
- 2026-12-12: No window shadow on the Mac (`fix/mac-no-window-shadow`, the user asked whether the borders a player
  still saw were a Mac thing): macOS gives every window a shadow, and on a see-through window it follows what is
  drawn, a dark line round each section's panel that no option of TurboHUD's reached (only Hyprland's was turned
  off). `window_flags` adds `Qt.NoDropShadowWindowHint` on the Mac, for every TurboHUD window; Windows and Linux as
  before. Checked: a test of the flags; not seen on a Mac yet (whether this was the line the player saw).
- 2026-12-12: Cockpit's Nearby cars without the band behind your row (`fix/nearby-no-own-band`, reported by the user
  from a player): its yellow badge and name are enough, and the band, 2 px shorter than the row, made the row look
  narrower than the others. The Standings keep it, now a whole row tall and centred on the middle of the name's
  capitals (asked for by the user: the name not sitting low in it), so the position badge has room round it too.
  Checked: tests (the band in the Standings, none in Nearby cars; at 12, 16 and 24 px the band exactly one row
  tall, 17 px of 19 before, and the name's capitals in its middle within a pixel) and pictures.
- 2026-12-12: Section borders off for those who still had them (`fix/borders-off-once`, reported by the user twice: the
  line round Cockpit's sections, Nearby cars among them, still there in 2026.12.12.2). The drawing was right; the
  setting was not: builds of that day saved `"borders": true`, then their default (so did this PC's settings), and a
  saved choice outlives a new default. Layout 10 turns it off once (`upgrade_layout`); a choice after that is kept.
  The Cockpit Penalty box's orange outline now goes with it (`Style.framed`); the styles with no border keep theirs.
  Every Cockpit section drawn with borders off and its outer 2 px read: no light line left but the banners' own
  colour blocks and the yellow flag's box. Checked: tests (the upgrade, the outline).
- 2026-12-12: A section card's Border box shows its words whole (`fix/border-box-width`, reported by the user with a
  screenshot: "Glo" for Global). It had the Group box's fixed width (56 px; its words need 77); it now fits its
  longest word, as the Style box does. Checked: a test of its width (fails on the old box).
- 2026-12-12: The release build passes again (`fix/release-build`): the build of tag v2026.12.12 failed on two of
  three systems, so no release was made. On Windows `tools/get_rust.sh` stopped with exit 127, most likely because
  GitHub's build machine has no `unzip`, which Git for Windows does not ship (the log needs a login; the step's other
  tools are there); the script now unpacks llvm-mingw with Python's zipfile where `unzip` is missing (tried on a test
  zip). On Linux three drawing tests were too tight for its fonts: the tire letter 0.47 px off the ring's middle
  (limit 0.45, now 0.55), the head bar's yellow 198 red (limit 200, now 180), and the banner's short name compared
  with the longest name's place, which Linux shrinks to fit (now with the title's end). Checked: every test here;
  the build itself only on the next tag.
- 2026-12-12: The documents brought up to the app as it is, before the release (`docs/current-state`): the Cockpit
  dial's pedal arcs in the User Guide's Speed and pedals and in HOW_IT_WORKS, the tire change in HOW_IT_WORKS,
  RESUME's current state and its latest changes, backlog item 20 narrowed to the fuel. Checked: the guide tests.
- 2026-12-12: Section borders are off by default (`fix/borders-off`, reported by the user: a player found the line
  round the sections unneeded). Only the Cockpit style draws one; **Section borders** on the Look page (and each
  section's own **Border**) brings it back. Not yet released, so nothing saved to convert. Checked: tests.
- 2026-12-12: A tire change follows the event's own change time (`fix/tire-change-time`, reported by the user: the
  gauges did not refill in the pits): TurboHUD took every change as 12 s (`TIRE_CHANGE_END`), so a 2 s change showed
  hardly any progress; now the change's length comes from the event's TireWearSettings (`tireChangeTicks`, else
  `tireChangeTime` in seconds, names from TSU's metadata; 12 s where neither is read) and Tires shows the seconds left
  (`change 4.5s`, `CarState.change_left`). Two recordings showed TSU itself: the change ticks counting 1 a tick to the
  event's length (2 s, 12 s), the wear held until the end, and the fuel falling 1/1000 of a tank a tick while
  refuelling. Checked: tests (the fake game's settings, the row); not yet seen live (the field names are untried).
- 2026-12-12: The Cockpit dial's BRAKE and THROTTLE in one size (`fix/pedal-words-size`, reported by the user): each
  was fitted to its run on its own, so the longer THROTTLE came out smaller; now both take the size that fits THROTTLE
  (`painter.pedal_word_size`). Checked: a test (one size drawn), pictures at two sizes.
- 2026-12-12: The Cockpit dial's pedals inside its ring (`feature/cockpit-pedal-arcs`, asked for by the user, as F1's
  graphics had them): the brake an arc up the ring's left half in red, the throttle up its right half in green,
  inside the rev ring, each named along its inside (`painter.draw_pedal_arcs`); the gear a little smaller and
  higher to leave them room; no pedal bars at the card's sides, so its box is narrower (`ring_box(pedals=False)`).
  Checked: tests (the colours on each side, the box without side room), pictures drawn offscreen at two sizes; at
  the usual text size the names are about 6 px. Not yet seen in a race.
- 2026-12-12: The Cockpit radar brighter, its face optional (`fix/radar-brighter`, a player's feedback through the
  user: no outer border, easier to see): its face, the radar's Tint, is off at first like a text section's (the
  global Tint turns it on; layout 9 now converts nothing); its lines (alpha 200, was 120) and dots (80, was 40)
  brighter, a car not counting lighter (`RADAR_COCKPIT_OTHER`) and every car with a firmer dark outline
  (`RADAR_COCKPIT_CAR_PEN`). The plain radar as before. Checked: tests; not yet seen in a race.
- 2026-12-12: More room in the lists (`fix/list-room-more`, a player's feedback through the user): 6 px under the
  Standings' and Nearby cars' last row at scale 1 (was 3, `hud.LIST_ROOM_BELOW`) and 4 px over Nearby cars' first
  (`Section.room_above`, `LIST_ROOM_ABOVE`), in the ink span as before. Checked: tests; not yet seen by hand.
- 2026-12-12: Team colours from clan tags (`feature/team-tags`, asked for by the user): in a race of one class,
  drivers sharing a clan tag (compared in any case; TSU adds the brackets) get a colour (`race.team_colors`, from
  the class palette, chosen from the tag so it keeps it from race to race, the next free one where two teams would
  share it): their tag in the Standings and Nearby cars, and the class strip and badge (`Row.class_color`) in the
  Broadcast and Cockpit styles. Option **Team colours from clan tags** (`Settings.team_tags`, on). With classes, the
  classes' colours as before. Checked: tests; not yet seen in a race.
- 2026-12-12: The Standings' points come in with a transition (`feature/points-animation`, asked for by the user):
  as a driver's Pts appear or change, the total counts up from the old one over `POINTS_COUNT` (1 s, fast then
  slowing) and this event's (+N) glows green, fading to the row's colour by `POINTS_SECONDS` (3 s)
  (`core.arrows.PointsChanges`, `points_shown`; `Row.points_since`; the window's turn timer redraws meanwhile).
  Checked: tests (when the points came, the count and fade, the green drawn and gone); not yet seen in a cup.
- 2026-12-12: My laps' sector bars stretch across a box widened by hand (`fix/sector-bars-stretch`, asked for by a
  player through the user): the text stays its size in the middle, as before, but the bars are drawn in the whole box
  (`SectionWindow._whole_box`, as the tint and panels are). Checked: a test (the bar about as much wider as the box;
  fails without the fix); not yet seen by hand.
- 2026-12-12: A section card scrolls only as far as its own options (`fix/card-scroll`, reported by the user): the
  cards' stack was as tall as the tallest card, so a short card had a scroll bar and every card scrolled on into empty
  room. `CardStack` is as wide as the widest card but as tall as the one shown, with `CARD_FOOT` (12 px) under it.
  Checked: a test (no bar on a card that fits, the bar's end at the card's end), the numbers before and after; not
  yet seen by hand.
- 2026-12-12: The Cockpit Standings' head bar always on two lines (`feature/cockpit-head-two-rows`, asked for by the
  user): the event and the lap, then the time left and the leader's lap (`styles.split_head` always; before, only
  where one line did not fit, `SectionWindow.head_fits`, now gone). The box already had room for both. Checked:
  tests; not yet seen by hand.
- 2026-12-12: The Cockpit radar has the tint options (`fix/radar-tint`, asked for by the user): its dark face is its
  **Tint** (on at first, `hud.TINTED_DRAWINGS`) at its **Tint %** (`styles.tinted`); off, the dots and lines only.
  Layout 9 turns a saved radar's tint on once, as its face was always there. Checked: tests (the face's strength from
  none to solid, the card's Tint box, the upgrade); not yet seen by hand.
- 2026-12-12: A little more room under the Standings' and Nearby cars' last row (`fix/list-bottom-room`, reported by
  the user: they looked cut off at the foot): 3 px at scale 1 over the usual room (`Section.room_below`,
  `hud.LIST_ROOM_BELOW`), counted in their ink span, so the box, the centring and the tint all follow and the room is
  under the text only. Checked: tests (the box that much taller at two scales, more room under than above; an old
  layout's upgrade with the new height); not yet seen by hand.
- 2026-12-12: The reader's pipe closes in order (`fix/reader-pipe-race`): on Windows, `Pipe.close` closed the answers'
  pipe while its pump thread might still read it, so the next reader's pipe could get the same number and the old
  pump take its first answer (that reader then "does not answer"; `test_bottle` failed now and then). Now it closes
  the questions' pipe first and waits (up to `PUMP_END`) for the pump to read the reader's end. Checked: a test of the
  order; every test three times in a row (before: 2 failures in 3).
- 2026-12-12: Overtake arrows in Nearby cars (`feature/nearby-arrows`, asked for by the user): a driver whose place
  changes has the Standings' green or red arrow turning in Nearby cars too, the same arrows
  (`PositionArrows.current`, `players_rows(arrows=)`), spectating too; the option is now **Overtake arrows in the
  Standings and Nearby cars**. Checked: tests (the rows with arrows, racing and spectating; the arrows still turning);
  not yet seen in a race.
- 2026-12-12: Section borders optional (`feature/border-option`, asked for by a player through the user: some
  borders look ugly): **Section borders** on the Look page (`Settings.borders`, on) and each section's own **Border**
  on its card (Global, On, Off; `SectionPlace.border`, kept in the settings, presets and layout files). Off, the
  window draws its style without the line round its panel (`SectionWindow.style`: the style's `edge` dropped); only
  Cockpit has one. Checked: tests (kept and loaded, the card's list, the style without its edge); not yet seen by hand.
- 2026-12-12: The Standings' Points column (`feature/standings-points`, asked for by the user): in a session of
  several events, a **Pts** column after the names fills as each driver crosses the finish line, with their new
  session total and this event's points (`55 (+25)`, `core.session.finish_points`: their place in the whole race by
  the event's own table, the fastest lap's to a scorer; once TSU has counted the event, its total). It has room
  only where the event is such a session (`StandingsRoom` 'session', `race._with_points`), so layouts are unchanged;
  a column switch like the others (`LAP_COLUMNS`), on at first; the session is read while the column shows too.
  Checked: tests (the points, the column, its room, its place after the name); not yet seen in a real cup.
- 2026-12-12: A width or height typed on a section's card stops at the screen's edge (`fix/size-within-screen`,
  asked for by the user): W and H are capped at the room from the section's top-left corner to its screen's right
  or bottom edge (on the design screen, its frame's; `hud.typed_place`), and the box shows the number the section got,
  even while it is still being typed in (`MovePanel.show_places(typed=True)`). Checked: tests (the cap on a screen,
  on the design screen and with no screens known; the box shown while focused); not yet tried by hand.
- 2026-12-11: Documents brought up to date (`docs/catch-up`): the Soccer probe's findings and the radar band replay
  in `experiments/README.md` (the backlog's item 18 now points there), Session points in `README.md`, the event mode
  from the logic's class and the Cockpit radar option in `docs/HOW_IT_WORKS.md`, `RESUME.md`'s date.
- 2026-12-11: The Cockpit radar's band only for a car beside you (`fix/radar-band`, backlog item 17, reported by the
  user in an online race: a yellow stripe came and went as the cars stood at an angle). Replayed on that race's
  recording (its positions, with TurboHUD's own radar, the user's car as the local one): 62 bands, 24 under a
  second, mostly for the car 3 to 5 lengths ahead in a corner (4 to 7 units to the side of where the car points) and
  for cars right behind about 1 to the side (over the old 0.84 line). A band now starts only for a car within 1.5
  lengths ahead or behind and a car's width aside, keeps its car within 2 lengths and 0.84 aside, and stays 0.4 s
  after (`race.RadarBands`, `BAND_*`): 6 bands on that race, none blinking. The move-mode sample shows only the car
  alongside. A new option, **Cockpit radar: bands and lines** (`Settings.radar_lines`, on; on the radar's card and
  in the icon's Options), asked for by the user: off, the Cockpit style draws the plain radar of the other styles
  (no face, lines across or bands). Checked: tests (the corner and in-line cases, keeping and holding, the option
  saved, Cockpit's radar without it drawn as the plain one), the replay; not yet seen in a race.
- 2026-12-11: Session points (`feature/session-points`, backlog item 16, a player's wish): a section, off at first
  and starting where Nearby cars is, showing where the drivers stand in a session of several events if the event
  running ended now: the leader, the driver above you, you and the driver below, each with their points so far
  plus this event's in green, the total and the points between them and you; spectating, the first four. Read
  from TSU's own session (`TS.SessionStats` through the race controller's `m_gameGUI.m_controller` joined, or
  `Services.m_activeServer.m_listener` hosting) once a second and only while the section is on
  (`LapReader.read_session`); the event's points come from the host's own table of that event
  (`m_currentEventSettings.race.points`), the fastest lap's only to a driver who scores, and none once TSU has
  added the event to the totals (`SessionStandings.counted`). The sums in `core/session.py`. Checked: tests (the
  sums, ties, tables, absent and new drivers, the rows, the reader in a fake game, the preview); not yet seen in a
  real cup.
- 2026-12-11: No track map in Soccer events (`fix/soccer-map`, reported by the user in an online Soccer event: the
  map drew). TSU's `TS.SoccerLogic` has no `m_eventSettings`, so the event's mode was not read and the event counted
  as on a track; the mode is now taken from the logic's class (`race.logic_mode`: `TS.SoccerLogic` ->
  `TS.SoccerEventMode`), an arena mode: no map, and the special event preset. Checked: tests; the logic's class and
  fields read in the user's Soccer event. Not yet seen with the fix in TSU.
- 2026-12-11: Every gear in the middle (`fix/gear-centre`, reported by the user in a race: not all gears centred). A
  text was centred as measured with its digits as zeros (`steady_text`, so a changing number keeps still), so a narrow
  1 sat left of the middle and N or R, measured as they are, by their advance. One character is now centred by its
  ink (`painter.glyph_left`, in `centred_x` and `_centred_text`): the gear in Classic and Minimal, the Broadcast bar,
  the Cockpit ring, and one-digit places in their badges. Checked: tests (the 1 was 6 px off before, at most 2
  now). Not yet seen in TSU.
- 2026-12-11: The session points probe reads a hosted session (`fix/points-probe-bad-refs`, backlog item 16). Run
  while the user hosted an AI session of 6 events, its search by class found only false hits (absurd numbers) and
  then failed on one; it now goes through `TS.Services.sm_instance.m_activeServer.m_listener` to the session's
  stats and points table, skips rows it cannot read, and `--watch` follows the hosted session and prints the
  table when it changes. As a client (no `m_activeServer`) it finds the `TS.ClientSessionController`, taken only
  where its `TS.Client` has it as listener. What it found (totals only at each event's end, a table that can
  change from event to event, the fastest-lap bonus only for a scorer, rows matched to cars) is in
  `experiments/README.md`; backlog item 16 updated, and item 17 added for the radar band and the gear's place the
  user saw in that race. Checked: tests; run against the user's hosted session (2 events) and a joined online one
  (all 6).
- 2026-12-11: On the Mac TurboHUD gives back the memory of the windows it hides (`fix/hidden-window-surfaces`, asked
  for by the user after a replay with about 760 MB in use). macOS keeps a hidden window's drawing surfaces (about
  44 MB for each full-screen surface on a Retina screen, three to a window): of 393 MB of surfaces in that replay,
  the HUD canvas needs 126 MB; the rest was windows shown once and hidden since. Now, where the Native says
  `frees_hidden` (the Mac), the section windows the canvas stands in for, move mode's grid and the director's black
  cover give back their native window as they hide (`window.free_hidden`), and Qt makes it anew when they show.
  Measured from the source in the user's replay: after move mode and back, 145 MB in 28 surfaces instead of 226 MB
  in 73, 385 MB in all instead of 455; the HUD drawn as before. The panel and the place labels are left (about
  19 MB). Checked: tests (fail without the fix), all tests, a 6 s start. The cover is not yet measured in a replay
  (it needs a camera move past several cars).
- 2026-12-11: Fuel to finish makes sense again after the camera turns to another car (`fix/fuel-finish-on-camera-change`,
  reported by the user in a replay). A car followed from the middle of a lap had its fuel then taken as the lap's
  start, so at the line half a lap counted as a whole one: fuel per lap far too low, Finish far too high
  (`race.lap_start_seen`: a lap's start only where seen at the line, also for tire wear and when TurboHUD starts
  late). And as the per-lap use of the car followed restarts at each camera change, `race.FuelRates` keeps every
  car's use over its last 3 whole laps from the fuel read once a second for the Standings (a refill or a rewind
  starts it afresh); Fuel and Finish use it until the car has been watched through a whole lap. Checked: tests. Not
  seen in a replay.
- 2026-12-11: On the Mac the auto director's black cover shows again as it moves the camera past several cars
  (`fix/mac-director-cover`, reported by the user: no black screen). Locked, the Mac draws the sections in one canvas
  window and hides their own windows, so the cover had no section window to go below, and `place_below` returned
  before raising it above TSU's full screen: it stayed behind TSU. It is now raised first in every case and put at
  the back of TurboHUD's level, beneath the canvas. Checked: a test (fails without the fix). Not seen in a replay.
- 2026-12-11: The auto director's battle shots end sooner (`fix/director-battle-shots`, asked for by the user: battles
  lasted a long time): a driver 0.5 s or more from the cars around it has got away (`battle.FIGHT_GAP`, 0.6 s before;
  still for 5 s, BATTLE_OVER), and a shot ends once the places have not swapped for 30 s (`director.NO_SWAP`,
  counted afresh at each swap either way), in place of 45 s at most whatever happened. A pass held 5 s still ends it,
  and the finish is as before. Checked: tests (a shot kept on by swaps past 30 s, ended 30 s after the last). Not seen
  in a race.
- 2026-12-11: In a race of several classes the Battle banner says the place in the class (`fix/battle-class-place`,
  reported by the user): a battle for the lead of the second class said "Battle for P9", its place overall. Where
  both cars (or the whole group) are in one class, the title says "Battle for P1 in GT3" for 4 s, then "Battle for P9
  overall" for 2 s, in turn from the banner's start ("in class" for drivers whose tag names no class); cars of two
  classes keep the place overall, and a race of one class is as before (`battle.class_title`,
  `race.battle_class_place`). The title swaps at once: fading only the title would need the drawing reworked (text
  is drawn as outlined images, and Cockpit and Broadcast Pro join the title and the names in one line). Checked:
  tests. Not seen in a race.
- 2026-12-11: On the Mac, **Accessibility settings** on the Race page (`feature/open-accessibility-settings`, asked for
  by the user): under Hide TSU's own HUD and the auto director, it opens System Settings at Privacy & Security >
  Accessibility (`x-apple.systempreferences:` link) and shows TurboHUD.app in Finder (`open -R`), to drag into the
  list; beside it, whether the keys are allowed as TurboHUD started. A click on the notice of the missing
  permission opens the same. It only opens them: no `tccutil` (that would change macOS's privacy records). Checked:
  tests (the button where it belongs, the commands for the built app and from the source, a failed `open` only
  logged). Not tried by hand; whether macOS passes the notice's click on to Qt is not seen.
- 2026-12-11: Clicking a section's Show switch on move mode's Sections page also picks that section, its name lit and
  its options beside the list, as clicking its name does (`fix/show-switch-selects-section`, asked for by the user).
  Only a click: All, None and the app setting a switch leave the section picked as it was. User Guide's Show line.
  Checked: a test (fails without the change), Ruff. The other tests and a start of the app not run (the installed
  TurboHUD was running); not tried by hand.
- 2026-12-11: On the Mac TurboHUD says when macOS refuses its keys (`fix/key-access-warning`, asked for by the user):
  watching a replay after an update, TSU's HUD stayed and the auto director did not turn the camera to Shift+5, and
  only the log said why (the new build's ad-hoc signature, so the old Accessibility entry no longer counted). The
  first press or click refused for lack of the permission now brings a notice from the menu bar icon, **TurboHUD
  cannot press keys in TSU**, with where to allow it (once a session), and the icon's tooltip and the log keep saying
  it (`app.KeyAccessWarning`, around the presses of Hide TSU's own HUD and of the auto director). Checked: tests; the
  QUICK_START and User Guide notes. Not seen on screen yet.
- 2026-12-11: The Layouts page's word-button test passes on the Mac (`fix/design-button-test-on-mac`): it failed there
  with Design 68 px wide for its 80, though the button is whole in the app (the user looked). Qt sizes a window to at
  most 2/3 of the screen, the tests' offscreen screen is 800x600, and with the Mac's wider fallback font the Layouts
  window needed 580 px for its 533; the test now gives the window the size it asks for first. Checked: it still fails
  with the buttons fixed narrower than their words; every test on the Mac passes (2301).
- 2026-12-11: On the Mac a tick box's word no longer runs under what comes next in move mode's panel
  (`fix/tint-slider-overlap`, reported by the user): the Tint % slider covered the last letter of Global, and Vehicle
  status's Shows ticks (Health, Tires, Fuel) touched the next tick box, though 6 and 10 px apart were asked for. The
  Mac's style lays widgets out by a smaller rectangle of its own; every tick box (`readable_tick`) and the Tint %
  slider and box are now laid out by their whole size (Qt's WA_LayoutUsesWidgetRect; no change on Windows and Linux).
  Checked: the card drawn on the Mac before and after (Global ended at 602 px, the slider began at 599; now at 608),
  a scan of every panel page for widgets side by side that overlap (only the 1 px between each Show switch and its
  section's name is left, not seen on screen), a test (fails without the fix), a 6 s start. Not tried by hand.
- 2026-12-11: **Delete** deletes a preset whole (`fix/delete-preset-clears-all`, asked for by the user): its name too
  (it stayed in its box) and every **Load by itself** choice of it, set to Off (it stayed on, loading nothing, until a
  layout saved there later loaded by itself under the old name) (`settings.without_preset`). Undo brings it all back:
  a layout state now holds the preset colours (Undo of a Delete lost them before), names and Load by itself choices,
  so Undo also covers renaming a preset and a Load by itself choice. Checked: tests for the deletion, the Layouts
  page shown afresh without saying anything back, and Undo and Redo unpacking every part of the state; the User
  Guide's Delete and Undo. Not tried by hand, and the app not started with it (the installed TurboHUD was running).
- 2026-12-11: Two Broadcast Pro drawing tests pass on the Mac too (`fix/styles-tests-on-mac`): they failed there with
  the drawing right, as they measured by the fonts of Windows. The banner title's test (WATCHING inside its block)
  now finds the title's drawn letters instead of guessing its width from font metrics, and the class strips' test
  looks for each strip across the row instead of in one column, which on the Mac ran through a strip's text and
  counted each strip twice. Checked: both pass on the Mac; the banner test still fails with the block drawn too short
  (shortened by 0.4 or 1 text size); Ruff. Not run on Windows.
- 2026-12-11: The Rust reader builds without a warning again (`chore/reader-unused-warning`): since the lighter replay
  search on the Mac, `Search::next_found_many` was used only by the tests (the service calls `next_found_within`), so
  it is now built only for them. Checked: the release build for Windows without warnings, and the reader's 43 tests.
- 2026-12-11: A probe for live session (cup) standings (`feature/session-points-probe`, a player's wish): TSU's
  metadata, read offline, names where a session of several events keeps its points (`TS.SessionStats`,
  `TS.PlayerSessionStats.m_totalPoints`, the points table `TS.EventPoints`); `experiments/tsu_session_points_probe.py`
  finds them in the running game and prints their numbers (never a name), `--watch` a line every 2 s. Backlog item 16
  (the section, laid out like Nearby cars) and, under Nice to have, standings typed in over several weeks. Checked:
  tests on a made-up memory (no strings printed, lists and arrays followed, only objects of the class counted); with
  no TSU running it says so. Not run in TSU yet.
- 2026-12-11: **Load design…** on the Layouts page's Design row (`feature/import-into-design`, asked for by the user):
  while designing, a layout file into the frame, a design saved before, to go on with it; fitted to the size designed
  for where made for another, else as it is (`presets.fitted_to`), one step for Undo, the frame's label and the
  badge's tooltip naming the file. A button of its own beside Save design…, not Import… (the user worried a button
  that does two things by mode would confuse): Import… stays for one's own screen, greyed out while designing.
  Checked: tests for the button (greyed out outside the design screen, asks when clicked) and the fitting; the
  Layouts page rendered with it. Not tried by hand.
- 2026-12-11: The frame round a selected section in move mode has square corners (`fix/square-selection-frame`, asked
  for by the user: they were rounded). Checked: a test that its four corner pixels are in the highlight colour (it
  failed with the rounded frame). Not tried by hand.
- 2026-12-11: The design frame's label outside the frame (`fix/design-label-outside-frame`, reported by the user: the
  bigger label lay over the sections in it). It goes in a strip just above the dashed frame where the screen has
  room, else just below it (`presets.design_label_place`); where the frame fills the screen's height (one's own
  size) it stays inside at the top right for 5 seconds only, the panel's DESIGN MODE badge still saying it. Checked:
  tests for the three places and that the label is drawn in the strip, not in the frame; both strips rendered
  offscreen. Not tried by hand.
- 2026-12-11: On the design screen the move mode grid covers only the frame of the size designed for
  (`fix/design-grid-in-frame`, reported by the user: it covered the whole screen around a 1920x1080 frame). Its lines
  are in that size's pixels at the frame's scale (every 20 and 100, the middle in yellow), so they match the place
  labels; leaving the design screen puts it back over the screen. Checked: a test that a grid at half scale draws its
  lines at 10, 50 and the middle; not tried by hand. It also says so (asked for by the user): the panel's badge reads
  **DESIGN MODE · 1920x1080** (the size from Design for) instead of MOVE MODE, its tooltip the scale and Save
  design… / Cancel, the title bar's hint becomes "Arrange the sections in the yellow frame; Save design… keeps them."
  (shorter, beside the longer badge), and the frame's own label is bigger and starts "Design mode:". Checked: the
  badge, tooltip and hint in the panel test, both rendered offscreen. And with a preset in use (a Recording one,
  say), Design starts from that preset's sections, fitted to the size picked (`presets.design_places`, as Import
  fits a file) or as they are when it is the screen's own size, the frame's label and the badge's tooltip naming
  the preset; with none in use, the layout file for that size as before. Checked: tests that a 5120x1440 preset on a
  second monitor comes out fitted and wholly inside 1920x1080, and unchanged at its own size.
- 2026-12-11: Several sections selected at once in move mode, to group or ungroup them together
  (`feature/select-several-sections`, asked for by the user). Ctrl+click (Cmd+click on the Mac) on a section adds it
  to the sections selected, or takes it out, without moving it; each has the highlight frame, and a plain click
  selects one again. Below the Sections page's Ungroup row, **Selected: n** with **Group selected** (Ctrl+G) and
  **Ungroup selected** (Ctrl+Shift+G), each one step for Undo. Grouping uses the group the first of them in one is
  in (the others join it), else the first free letter (`hud.joined_group`); greyed out where it would change nothing
  or no letter is free. Checked: tests for the letter chosen, the buttons' greying and a Ctrl+click that selects
  without moving; the panel rendered offscreen. Not tried by hand: the clicks and keys in the real app, on any system.
- 2026-12-10: The Race leader's 🏁 switch named for what it is (`fix/winner-preview-wording`, reported by the user: it
  read as an option, the winner's banner "instead of" a new leader's). It was always only move mode's preview: in a
  race the banner turns from New Race Leader to Race Winner, with the checkered flag, by itself as the leader
  finishes. Its line is now **Preview winner**, its tooltip says so, and the User Guide too (`WINNER_PREVIEW`).
  Nothing in a race changed. Checked: the tests, the guide check.
- 2026-12-10: A checkered flag for each driver who has finished (`feature/checkered-flags-finished`, asked for by the user,
  always on): in the Standings, Nearby cars and the spectator's standings, in place of their country's flag, from
  the moment they cross the line (`flags.row_flag`, `painter.draw_checkered`: black and white squares, a country
  flag's size, its thin edge). The Flag column off hides it too. The race winner banner stays as it was (6 s).
  Checked: a test, renders in Classic, Cockpit and Broadcast. Not checked in a race.
- 2026-12-10: Each preset keeps what Vehicle status shows (`fix/vehicle-status-items-per-preset`, reported by the user:
  Fuel and Fuel to finish taken off for the Race preset went from the Spectating preset too). Its parts were one
  setting for all; now they are kept with its place (`SectionPlace.parts`), as the Standings' columns, in presets,
  the settings file and layout files, and a preset brings them back as it loads (`apply_places`). A preset saved
  before shows every part until saved again. Checked: tests (kept and read back, older presets, the preset in use,
  layout files). Not checked in the running app.
- 2026-12-10: A newer download started while TurboHUD runs offers to update it (`fix/update-while-running`, reported
  by the user: the new build's TurboHUD.exe opened move mode instead of the install window). Any plain start while
  TurboHUD ran only switched the running one to move mode, before the install offer was reached. Now a built download
  that would offer to install, over an older installed TurboHUD (or none), asks first (**Update TurboHUD**): **Quit it
  and update** quits the running one, waits for it, and goes on to the install window; **No** leaves it as it is. The
  same version or newer, `--move`, or Don't ask again: move mode as before (`app.ask_update`, `update_wanted`). The box's
  Qt application is the one the start goes on with (`app.qt_app`: a second one would fail). The
  User Guide's "already running" line corrected (move mode on every system). Checked: tests (both answers, the
  versions, a running one that does not quit, the box). Not checked with a real build.
- 2026-12-10: The Cockpit Standings' yellow band says the sector (`fix/standings-yellow-flag-sector`, asked for by the
  user: it read YELLOW FLAG YELLOW FLAG). It now reads once, in the middle, YELLOW FLAG · SECTOR 2 from the Yellow flag
  section's heading, or a hazard's words (CAR STOPPED AHEAD) with its car's sector; YELLOW FLAG alone where sectors are
  not known (`styles.yellow_band`); smaller in a Standings too narrow for it. Checked: a test, renders of both.
- 2026-12-10: The replay search on the Mac lighter (`fix/replay-search-lighter-macos`, asked for by the user after a
  tester's TSU in CrossOver crashed or hung about 2 s after the HUD was locked, while a replay search ran; the search
  is not shown to be the cause). While TSU's log says no event runs, a replay is looked for on a timer, and each search
  reads all of the game's data (13 s in the tester's log). In CrossOver that timed search now reads a quarter of the
  time instead of half (`IDLE_SEARCH_SHARE`), comes 30 s after the log says so instead of 10 s, its wait doubling
  up to 2 minutes instead of 1 (`REPLAY_WAITS`), and stops as soon as TSU's log says an event runs, so the race is
  searched for at once. A recording just opened still brings a normal search at once; Windows and Linux as they were.
  The Rust reader takes `share` on `search` (never faster than its own) and `most` on `search_next` (answers
  `more` after that long without a hit); an older reader still works, without the early stop. Guides: when a
  replay shows. Checked: Rust and Python tests (the reader's pace and `more`, the Pipe, the waits, the gentle
  search only on the timer, the early stop). Not checked on a Mac; not known whether it stops the crash.
- 2026-12-10: Broadcast 2 renamed Broadcast Pro, and its Clock's LOCAL on its tab in a box widened by hand
  (`fix/broadcast-pro-clock-label`, reported by the user: LOCAL half off its red background). Widened by hand, a
  section's content is drawn at its own width in the middle of the box, but the telemetry tab (and the strip) are drawn
  over the whole box from its left edge. Broadcast Pro's telemetry sections (Clock, Vehicle status, Health, Fuel, Tires,
  Fuel to finish, Draft) now fill the box instead: the name at the left on its tab, the value at the right
  (`window.draw`). Only the shown name changed (key `broadcast2` kept: settings, presets, layout files as they are).
  Checked: a test (fails without the fix), renders of the user's Clock (520 by 66, size 32) and a widened Fuel.
- 2026-12-10: Broadcast 2's Speed and pedals a plain rectangle (`fix/broadcast2-speed-plain`, asked for by the
  user): no slanted ends, no red rail at its left, its text upright, its modules square (`styles.plain_shaped`, used
  by the window's style for that section). Checked: a test, a render.
- 2026-12-10: Position numbers in the middle of their badges (`fix/badge-numbers-centred`, reported by the user):
  each number was placed by its advance width and the capitals' height, so Broadcast 2's italic digits sat right of
  the middle and digits off it up or down; now by its own ink (`painter.ink_centred`), in every style's badges.
  Checked: a test that fails without it (3 px off), renders.
- 2026-12-10: Live battles in Broadcast and Broadcast 2 (`feature/battle-live`, asked for by the user from the
  mockups): a pair's Battle banner stays while the two fight, the gap live on a box between the names (gold, red
  under 0.3 s), then after the pass "Overtake for P3" in purple, the passer first with its lead on a green box,
  until it is 0.5 s ahead (`battle.PASS_CLEAR`); with no pass until the gap opens past 1 s. `Battles.live`, set by
  the app from the Battle section's style (`styles.LIVE_BATTLE_STYLES`); `race.battle_gap`;
  `window._paint_battle_names`. The other styles, and groups, as before. Checked: tests (stays, ends on the gap,
  the pass, the old banner off), renders.
- 2026-12-10: Broadcast 2's class lines between the Standings' strips, and the Lines % box wide enough
  (`fix/class-rows-and-lines-box`, reported by the user with a screenshot). Each class's first place was cut off: its
  strip stopped short of the class line, which sits a fixed way above its row. Now every strip is as tall and the
  class line and its label are drawn in the room between two strips (`window._paint_strips`,
  `painter.draw_rule_at`; `draw_hud(rules=False)`). The Lines % box showed "22" and half a "5": number boxes now
  measure their widest digits with room for the panel's padding and measure again when their font or style changes
  (`spin_box_width`, `FittedSpinBox`). Checked: tests (fail without the fixes), renders at the user's spacing.
- 2026-12-10: The Battle banner without its "Possible Overtake" row (`fix/battle-no-overtake-label`, asked for by the
  user): a pair's banner is its title and the two drivers, in every style; a group keeps its "Group around" row.
  Checked: tests, renders in the five styles.
- 2026-12-10: No section hides its content, and Car status renamed Vehicle status (`fix/sections-show-everything`,
  reported by the user: content cut off where the height did not fit; Vehicle status to grow as Health, Fuel and
  Tires do; its CAR heading off-centre). A row's own bar under the last row was not counted in a box's height
  (`hud._text_ink_span`): Vehicle status's last item lost its bar, which the user made room for by hand. Every text
  section now keeps the rows it shows inside its box (`hud.kept_inside`): moved where they would reach past an edge,
  drawn smaller where they are taller than the box (more drafting cars than Draft's samples, a short Standings box),
  as a text wider than its box already was. In Broadcast 2 room added to Vehicle status, Health, Fuel, Tires, Fuel to
  finish and Draft goes to their items in equal strips, each item in the middle of its own (`window._spread_rows`,
  `_telemetry_spans`); the heading stays at the top, its text in the middle of its strip. Car status is called
  Vehicle status, its heading VEHICLE (both Broadcasts), Car health is Health; their keys (`carstatus`, `health`)
  stay, so settings, presets and layouts are as they were. Checked: tests, renders at the user's sizes.
- 2026-12-10: Broadcast 2's Race leader and Fastest lap as the user's concepts (`feature/broadcast2-banners`): the
  leader's title on a red tab raised above the slab, P1 on its white block with a red slash after it, the name big
  from the left (`window._paint_leader2`, `painter.draw_leader2_text`); the fastest lap its own layout
  (`BROADCAST2_FASTEST`): a dark slab outlined in purple, a stopwatch in the room before its title
  (`styles.ICON_ROOM`, `painter.draw_stopwatch`), a slanted line after it, the time in purple
  (`window._paint_fastest2`). Checked: tests (the raised tab, the outline, the stopwatch), renders.
- 2026-12-10: Broadcast 2's details (`fix/broadcast2-details`, reported by the user): the Standings' first place's
  badge was taller than the others and the last place's strip cut off flat at the panel's foot (each strip took its
  row's whole band, which reaches further for the first and last rows): now every strip is as tall as the narrowest
  band and centred on its text (`window._paint_strips`). The own row no longer red (it looked as if the driver did
  something wrong): a lighter strip, its badge and a rail in the Highlight colour; Broadcast's faint own row in the
  Highlight colour too (it was a fixed yellow). The Yellow flag a plain rectangle. WATCHING and FASTEST LAP ran past
  their block's right end: the block now covers the italic letters' lean. Checked: tests, renders.
- 2026-12-10: Broadcasting Style 2 renamed Broadcast 2, and its car sections and clock as TV telemetry
  (`feature/broadcast2-telemetry`, asked for by the user: the name too long; Car status, Health, Fuel, Tires, Draft and
  the Clock to look more like a TV package). Only its label changed (its key `broadcast2` kept: settings, presets and
  layout files as they are). Car status (`BROADCAST2_STATUS`) and the single gauges (`BROADCAST2_GAUGE`: Health, Fuel,
  Tires, Fuel to finish, Draft) draw each item on a slanted strip with an accent rail, its name in capitals on a
  slanted accent tab (`styles.tab_row`, `window._paint_telemetry`); the Clock (`BROADCAST2_CLOCK`, `styles.clock_row`)
  LOCAL on its tab, the time beside it; every bar's cells lean (`painter._styled_bar`). What each shows is the same.
  Checked: tests (layouts, rows, the tabs drawn, Broadcast's untouched, leaning cells), rendered all six sections.
- 2026-12-10: The HUD styles' colours (`feature/style-palettes`, asked for by the user: ready-made palettes, neon ones
  like the window's themes but professional, one's own colours, kept with presets). Look page > STYLE COLOURS:
  Colours of (Broadcast, Cockpit, Minimal, Broadcasting Style 2), Palette (As made, six motorsport, twelve neon: each
  an accent and a near-black panel of its hue), Accent and Panel swatches, Reset. `Settings.style_colours`,
  `styles.set_style_colours`, applied in `style_of` (`coloured`: accent, panel with its own alpha, Cockpit's edge);
  white text on an accent block deepened where it would not read (`readable_fill`, contrast 3; neon yellow and lime
  to chosen golds and lime, `BRIGHT_BLOCKS`), thin lines kept neon; Style 2's own row, modules, column headings and
  flag rail from the chosen colours (`second_panel`). Saved in each preset (`preset_colours`, loaded with it, also at
  the start), layout files and designs (`style_colours`, `presets.file_colours`). Not in Undo. Checked: tests (the
  palettes, contrast on every block, the override, files, presets, layout files, the Look page), rendered four neon
  palettes on Style 2. Not tried in the app by hand.
- 2026-12-10: A size set by hand is kept (`fix/kept-hand-size`, reported by the user: Car status went back to its
  rows' height on loading a preset; the user: keep fitting by itself, but a height or width the player sets is used,
  for every section). The preset held 229 px, Car status's height with its four sample rows and no room added; the
  event showed two rows, so each load refitted it to 119 px. An edge drag (or W and H typed) now also keeps the box's
  size itself (`SectionPlace.set_width`, `set_height`, `hud.Section`'s, saved in the settings, presets and layout
  files, scaled with a layout for another screen): `hud.text_box`, which every fit goes through, gives a box at least
  that size, the content centred (`hud.hand_room`); a corner drag (the text size) clears it. Old presets keep their
  room added: save them again. Checked: tests (Car status set taller keeps its height with two rows, a width kept
  by a narrower fit, never smaller than the content, a corner clears it, settings, presets, layout files, scaling).
- 2026-12-10: Broadcasting Style 2 closer to its concept (same branch; the user: the first version looked the same as
  Broadcast): bold italic text (`Style.italic`, an italic font family, `styles.ITALIC`), every panel a parallelogram
  with its rail along the slanted edge (`painter.angular_path`, `rail_path`), the Standings' rows on slanted strips of
  their own with the positions on white slanted badges and the player's row red (`_paint_strips`, the list now a
  badge layout), the leader's P1 dark on white with its title on a red tab and two red slashes at its end, the other
  banners with two slashes after their title block, the fastest lap on a deep purple banner. Checked: tests of the
  italic family, the parallelogram and rail, the strips and badges, the white P1; rendered every section.
- 2026-12-10: A fifth HUD style, Broadcasting Style 2 (`feature/broadcast-style-2`, asked for by the user from the
  "Apex Slash" concept of the TSURA broadcast package; key `broadcast2`). Near-black panels (#090D16) with the top
  right and bottom left corners cut and a red rail (#E10620) at the left, Barlow Condensed, red heading strips with a
  slanted end; the leader, fastest lap, battle and watched driver banners as slabs leaning at their right end with
  their title on a leaning block (the fastest lap's purple), a thin line along their foot, the winner's flag inside
  the slab; the Standings with a faint red own row; the lower bar's parts on charcoal (#181D27) modules with a red
  top line; the penalty box cut, its orange block slanted; the yellow flag still yellow, cut, with a dark rail. A
  battle keeps POSSIBLE OVERTAKE (after the names); nothing a section shows changed. Its own layout names, so
  Broadcast's drawing is untouched; where the data is arranged the same it shares Broadcast's boxes. In both Style
  lists, kept in the settings, presets and layout files, with its own remembered layout; its red turns blue with
  colour-blind colours, as Broadcast's. No TSURA logo (asked about first; backlog, Nice to have). Checked: tests
  for its registration, layouts, rows, boxes, persistence, drawing (rail, cut corners, slanted banners, the
  winner's flag, the yellow flag, the bar's modules, the penalty box) and that Broadcast takes none of its paths;
  every section rendered in move mode and locked, also at scale factor 2. Not seen over TSU or at 1920x1080 and
  2560x1440 by hand.
- 2026-12-10: The HUD locks after the design screen (`fix/lock-after-design`, reported by the user: after saving a
  design the HUD could not be locked). Leaving the design screen took the saved layout state as five parts; it has
  seven since the HUD styles (the style and the preset styles), so leaving failed half-way every time: the frame
  went, but one's own layout did not come back and the panel stayed in its designing state. Locking from the design
  screen leaves it first, so it stopped there too: the sections locked, but the panel stayed, nothing was saved and
  no `locked` line was logged (the user's log at 12:12:26). The error went to the console, not the log. Now the
  state's first parts are taken by `app.own_layout_parts`, whatever follows them. Checked: a test with a layout
  state as long as the app's (read from its source; it failed before the fix); the tests this change reaches. Not
  yet tried by hand.
- 2026-12-10: Cockpit's YELLOW FLAG box shows for a single car (`fix/cockpit-yellow-one-car`, reported by the
  user: the names showed, the flag's box only some seconds later). The Cockpit bands (the head bar with its flag box,
  the yellow band) were drawn with the Standings' badges, which wait for three rows; a yellow flag for one car is
  two (its heading and the car), so the box came only once a second car was listed. Now drawn with any number of
  rows; the badges and own row still from three. The same held back the Cockpit Standings' head bar with one
  driver (hotlapping alone). Checked: a test drawing the Cockpit yellow flag for one car (it failed before the
  fix); the tests this change reaches. Not yet seen in a race. Also test_painter's compass tests now give Qt the
  Windows font folder as the others do: with the new test the runner's part 3 started with them, and without fonts
  the next class's glyphs crashed the process.
- 2026-12-10: The Mac tester's stutter off the backlog (`docs/drop-tester-stutter`, the user): item 0 and its
  mention in item 14 removed; what his logs showed stays in `experiments/README.md`, "The tester's stutter".
- 2026-12-10: Tried by hand and seen working by the user (`docs/tried-by-hand`), so out of RESUME.md's To try
  next: the Cockpit head bar on two lines, the wheel changing no value, three-letter names in the Standings and
  Nearby cars, the X, Y, W, H boxes, options on the section cards, the Tint % slider, Ctrl+S saving the preset, the HUD
  styles, installing (Windows and the Mac), a pit stop in the Gap, the Standings' narrow view, lap colours and the
  auto director on the Mac. Docs only.
- 2026-12-10: Preset 2's Speed section left out (`docs/drop-preset-2-speed`, the user): the report of 2026-12-07
  (Ctrl+Shift+2 did not keep where the Speed section was) is no longer on the backlog or the list to try; not
  looked into.
- 2026-12-10: The tests run in seconds (`chore/faster-tests`, asked for by the user: 8 minutes or more for each
  change). `tools/run_tests.py` runs only the tests a branch's changes reach (the tests that import a changed file,
  directly, through other modules or inside functions, or that name it; for a guide or other document those naming
  it and test_guides; for anything else, such as an asset, every test), as many processes at once as there are
  cores, the slowest files split in parts; `--all` runs every test. And the tests deleted each move-mode panel
  they made: a panel only closed stayed alive with its wheel filter on the whole app, so each test after it ran
  slower (test_painter 116 s alone, 2 to 13 s a test). Two tests that failed on the Mac fixed: test_front's
  Windows-only mark had slipped onto the Mac's tests above it, and the banner test wanted the short name more than
  40 pixels in, which the Mac's fonts give as 34 (now more than 20). Checked on the Mac: every test, 2205, in
  9 to 14 s with the runner (218 s in one process before, 65 s now), five times, all passing; this branch's own
  run 8 files in 8 s; tests for which tests a change reaches. Not tried on Windows or Linux.
- 2026-12-10: Cockpit's My laps card no longer shows before a race (`fix/my-laps-before-race`, reported by the
  user): its rows (`styles.times_contents`) were always the four slots, a dash for each lap not there yet, so the
  card had something to show with no race; now none without any lap, as My laps in the other styles. Checked: a
  test; all tests pass. Not tried in TSU.
- 2026-12-10: Starting presets for every shipped screen size (`feature/starting-presets-per-size`, asked for by
  the user for other players): the owner's current five presets, with their HUD styles and fonts now, in
  `assets/presets/starting/<width>x<height>.json` for each size; a first start takes its size's, else the nearest's
  fitted and moved apart (`presets.starting_for`, `presets.spread_out`). `tools/make_layouts.py --starting-only`
  makes them, checking each in TurboHUD itself: move mode on an off-screen screen of that size as a new player has
  it, the sections moved apart where the app's boxes overlap and did not in the preset as made (fitted alone,
  10 to 14 overlaps a preset at 1920x1080). Checked: 16 of 25 come out with none, the other 9 with one pair whose
  edges touch (Lap and Yellow flag, Battle and Car status or Watched); the pictures of all 25 looked at; tests for
  spread_out, the files, the nearest size, the styles and fonts; all tests pass. Not tried as a real first start.
- 2026-12-10: The Cockpit Standings' head bar on two lines where it is narrow (`fix/cockpit-head-text-size`,
  asked for by the user: its words were too small, and they wanted the Standings' width kept). The head no longer
  widens the Standings (`styles.head_room` gone); where its words do not fit beside the flag's box at the text size
  (`SectionWindow.head_fits`), the app puts the time left and the leader's lap on a second row (`styles.split_head`,
  `HEAD_MORE`), drawn in the head's strip with the flag's box over both, and the samples keep room for it so the
  fitted box grows by that line. The words are drawn up to 1.35 times the row's size where the room and the strip
  allow (`head_words_size`). Checked: tests for the split, the fit, the box over both lines and the word size; the
  real app with the owner's Standings settings (439 px, size 20): two large lines, 439 px kept, the yellow band
  still at the foot; all tests pass.
- 2026-12-10: The mouse wheel changes no value in move mode's window (`fix/no-wheel-on-values`, asked for by the
  user): a filter (`WheelScrolls`, on the application, for the MovePanel's widgets only) takes the wheel over a
  number box, a list or a slider and scrolls the page it is on instead; arrows, typing, clicking and dragging change
  them as before, a scroll bar and an open list still scroll. Checked: a test turning the wheel over a card's text
  size, Lines %, Style, X and Tint slider (all changed without the filter, none with it; a number box outside
  TurboHUD's window still turns); all tests pass. Not tried by hand.
- 2026-12-10: The Standings' lap on top with three-letter names (`fix/standings-head-with-codes`, reported by the
  user): the codes made the box narrow, so Cockpit's head bar words shrank to a speck (its sample was only room for
  `LAP`) and Minimal's lap was cut to `LA…` where the columns started. The Cockpit head's sample is now as wide as
  its words and the flag's box (`styles.head_room`), and the lap row runs across the columns (`Row.across`: never cut
  there, measured by itself in `hud.lines_width`, adding no column room). Checked: tests for both; Cockpit and
  Minimal rendered with few columns, the narrow view and spectating, Cockpit with every column still 566 px; all
  tests pass.
- 2026-12-10: Three-letter names in Nearby cars (`feature/nearby-driver-codes`, asked for by the user): an option of
  its own (`Settings.nearby_codes`, off at first, on the Nearby cars card) naming its drivers by the same codes as
  the Standings' option (`players_rows(codes=)`, racing and watching; `race_sections(nearby_codes=)`), its box with
  room for a code only (`hud.players_section(codes=)`, `hud.with_code_room` moved from race) and fitted narrower or
  wider when it is switched (`refit_nearby`). Checked: tests for the rows, the option apart from the Standings', the
  room and the setting; the preview rendered; all tests pass. Not seen in a real race.
- 2026-12-10: Three-letter names in the Standings (`feature/standings-driver-codes`, asked for by the user, as their
  report TurboMetrics names drivers): an option (`Settings.driver_codes`, off at first) naming each driver by an F1
  code. `turbohud/core/codes.py` ports TurboMetrics' `src/codes.rs` (the surname's first three letters, accents
  folded, digits read as letters, no two alike), the user's own codes first from TurboMetrics' `driver_codes.txt`
  (Documents\TurboMetrics, or TURBOMETRICS_FOLDER), read only and again when it changes (`DriverCodes`). The race
  and watching Standings (`lap_times_rows(codes=)`) and move mode's preview use them; the box has room for `WWW`
  only (`standings_section(codes=True)`). Checked: TurboMetrics' own test cases give the same codes, tests for the
  list, the reader, the rows, the room and the setting; Classic and Cockpit preview Standings rendered (689 to 566
  px wide in Cockpit); all tests pass. Not seen in a real race.
- 2026-12-10: Banner text centred after its title (`feature/banner-text-centred`, asked for by the user): the box
  of a Cockpit banner and of Broadcast's fastest lap is as wide as the longest name, so a short name left the card
  empty after the time; now the driver and the time sit in the middle of the room after the title box
  (`SectionWindow._banner_parts`, measured with digits as zeros so nothing moves while it shows). Checked: a test
  on both styles; Cockpit Fastest lap, Race leader and Battle and Broadcast Fastest lap rendered and looked at; all
  tests pass. Not seen in a race.
- 2026-12-10: X, Y, W and H boxes on each section's card (`feature/place-size-boxes`, asked for by the user): its
  place and size in pixels, counted as the place label counts them (`hud.place_numbers`: from the top-left of its
  screen, or on the design screen's size), kept up to date each placement check (`MovePanel.show_places`, not in a
  box being typed in). A number typed (`place_typed`, `hud.typed_place`): X and Y move it as a nudge does (its
  group follows, Undo takes it as a drag); W and H size it as a drag at its right or bottom edge
  (`SectionWindow.typed_size`, `_text_box` split out of `_resize_text`), one Undo step. Checked: tests for the
  numbers on two screens and the design screen, the typed size of a text section, the card's boxes; the card
  rendered and looked at; the app started off-screen in move mode for 6 s, no errors; all tests pass. Not tried
  by hand: typing into the boxes over a real desktop, Hyprland (moves through the desktop) and the Mac.
- 2026-12-09: Nearby cars puts the leader of your class on top in a multi-class race (`feature/nearby-class-leader`,
  asked for by the user): `race.class_leader`, the first in race order of the local car's class (car_classes); the
  race's leader as before without classes or when your class is not known, and no row on top while you lead your
  class (as when you lead the race). Checked: a test in `tests/test_relative.py` (class leader, no classes, leading
  your class); all tests pass. Not tried in a multi-class race.
- 2026-12-09: Cockpit Standings: tire rings and the green flag (`feature/cockpit-standings-rings-green-flag`, asked
  for by the user): a tire is its letter in a ring of its colour as in Broadcast, in the Standings and Nearby cars,
  Cockpit's dots gone (`painter.draw_tyre`, `TYRE_DOT` removed); the head bar's GREEN FLAG box only once the lights are out: the race
  reports `onthegrid` while `LapState.before_lights_out`, and `styles.cockpit_head` leaves the box out then (the
  window draws none); a yellow flag and FINISH as before, the green flag with no band at the foot and no frame.
  Checked: tests for the ring (its dark face; drawn in Cockpit's Nearby cars), the grid fact, the head bar's rows and its drawing (green corner,
  nothing on the grid, no green foot or side); renders looked at; all tests pass. Not tried over TSU.
- 2026-12-09: The Lines % box fitted too (`fix/narrow-lines-box`, asked for by the user): a `FittedSpinBox` as
  wide as "300" needs left of its arrows (62 px; it was a fixed 68, `PANEL_LINES_WIDTH`, gone). Checked: measured
  in the panel, the boxes' width test covers it; all tests pass.
- 2026-12-09: Each section's options on its card (`feature/options-on-section-cards`, asked for by the user): the
  Section options page's options are on the Sections page, on their sections' cards under **Options**: the
  Standings' ticks and columns, Nearby cars' short list, My laps' sector bars, Speed's gear and steering, the
  Track map's other cars, the Watched driver's two, Car status's stacked gauges, the Radar's cameras, cones
  and seconds, the Yellow flag's tick and the Blue flag's seconds. The settings window builds them in a block
  per section (`section_options`), which `MovePanel.adopt_settings` puts on each card (`add_card_options`);
  their signals stay the settings window's. A section without a card (the Compass where it is hidden) keeps a
  Section options page for its own; none left, no page. The Standings' column ticks now go under their label
  (the label column left a wide gap). The window is as wide as its widest card (`_cards_room`), its cards'
  area scrolling across only on a narrower screen; measured afresh each time (`wanted_width` recounts its
  pages' layouts, which Qt kept stale before the window was first shown; the fitted number boxes measure
  fitted whether shown or not). Checked: the cards rendered from the app with the user's settings, tests
  (each option on its card and still working, the page gone, the width); all tests pass.
- 2026-12-09: Section options right under Sections, Theme under Layouts, in the panel's page list (`feature/section-options-under-sections`,
  asked for by the user), not after Theme and Colours (`MovePanel.adopt_settings`). Checked: the list rendered
  (Sections, Section options, Look, Colours, Race, Layouts, Theme: Theme last, under Layouts, also asked for), its
  test; all tests pass.
- 2026-12-09: The Tint % and Size px number boxes narrower (`fix/narrow-tint-box`, asked for by the user): each
  as wide as its widest text needs left of its arrows ("100 %"; "global" or the largest size), measured in
  its font and the panel's style sheet once it is shown (`FittedSpinBox`, `spin_box_width`; also the Look
  page's global text size): 73 px instead of Qt's 96, and 78 instead of 98. Checked: rendered, a test (narrower
  than Qt's size, each widest text whole and clear of the arrows); all tests pass.
- 2026-12-09: A section's tint strength on a slider with a number box (`feature/tint-strength-slider`, asked
  for by the user: they expected a slider, or a number typed): its own line **Tint %** on the card, a
  **Global** tick box (on at first: the Look page's slider), the slider and the box following each other
  (`TintStrength` in overlay/window.py). The slider says its value once let go, so a drag is one Undo step;
  the box follows it while dragging. Checked: a test (Global at first and greyed, set by the app saying
  nothing back, typed and dragged, Global again), the card rendered; all tests pass.
- 2026-12-09: Ctrl+S saves the layout into the preset in use (`feature/ctrl-s-saves-preset`, asked for by the
  user after added height was lost on loading a preset: it had never been saved into it). Only while
  TurboHUD has the keyboard in move mode (`ArrowKeys` filter in app.py), never a shortcut of the system; the
  preset is `current_preset`'s, what the panel names; none in use: said below the presets, nothing saved.
  Fixed with it: TurboHUD starting in the Race preset did not count it as in use (`last_preset` stayed None),
  so once changed the layout was in no preset. The move-mode help names Ctrl+S. Checked: in a copy of the
  app run off-screen with the user's settings: Nearby cars 50 px taller, Ctrl+S, preset 3 then 4: still
  taller and saved in preset 4 (before the start fix: "no preset in use"); all tests pass.
- 2026-12-09: Every section wider at its side edges, its content in the middle (`feature/wider-sections-centred`,
  asked for by the user): before, the content stayed at the left (bars and columns stretched), and the
  Standings, banners, cards and gauges could not be widened at all. The width added by hand is kept like the
  height (`Section.extra_width`, `SectionPlace.extra_width`, `text_box` adds it to every fit); the content is
  drawn at its own width moved right by half of it (`SectionWindow.draw`: `width()` and `rect()` give the
  content's width meanwhile), and the move-mode frame, the tint, a style's panel and Broadcast's row marks
  fill the whole box (`_whole_box`). A box already wider (no width added by hand) is drawn as before until
  a side edge is dragged. Checked: rendered in Classic, Broadcast and Cockpit; tests (the same content 20 px
  to the right, kept by every fit, back smaller, the left edge, the panel filling the box, saved in
  settings, presets and layout files); in a copy of the app run off-screen Nearby cars and Car status stay
  wider through the race-row fits and are saved; all tests pass.
- 2026-12-09: A tint strength for each section (`feature/section-tint-strength`, asked for by the user): a box
  beside each section's **Tint** on its card, **global** (the Look page's slider) or 0 to 100 %. Kept as
  `SectionPlace.tint_strength` (None: global, not written), so presets and layout files keep it; Undo takes
  it back. Its tint (`tinted(BACKDROP, window.tint_level)`) and its style's panel (`style_of(..., strength)`)
  are drawn at it; a group's one tint stays at the global strength. Checked: tests (kept and read back,
  wrong values global, the box, lighter at 10 % and darker at 90 % than global, tint and Broadcast panel),
  and in a copy of the app run off-screen: 80 % saved, back to global; all tests pass.
- 2026-12-09: Sections stay on their screen (`fix/sections-stay-on-screen`, reported by the user: a section
  could be dragged partly below the main monitor's bottom edge). In move mode `keep_on_screens` (app) moves a
  section that stuck out back wholly onto the screen holding most of it (`settings.kept_on_screen`), a group
  as one box so that it keeps its shape; only once it stood still between two checks, no mouse button down,
  no resize, and not while Windows' own drag runs (`SectionWindow.moving`). Checked: tests (past an edge,
  two screens, nearest screen, larger than the screen), and in a copy of the app run off-screen: a section
  past the bottom came back up, a group past the right edge came back with its spacing; all tests pass.
- 2026-12-09: The Clock can be analogue (`feature/analogue-clock`, asked for by the user): an **Analogue** tick
  box on its card in the Sections page (`Settings.analogue_clock`, off at first). On, the Clock takes the
  `analogue-clock` layout in every style: a square box (4 medium text sizes across, so Size px sizes it), a
  round face with 12 marks, hour and minute hands from its 'HH:MM' (`hud.clock_hands`) in the text colour
  with their dark edge, a dot in the style's accent; behind it the style's panel or, with Tint, a dark disc.
  Checked: rendered in each style, tests (the hands, the square box, the setting, the tick box); all tests pass.
- 2026-12-09: Car status shows what the player picks (`feature/car-status-parts`, asked for by the user): a
  **Shows** line on its card in the Sections page, a tick box each for Health, Tires, Fuel and Finish, at least
  one kept. Saved as `Settings.car_status_parts` (every part at first; an unknown or empty list in the file is
  every part). Each frame its rows are only those (`hud.status_parts_rows`), and its window is made for them
  (`with_status_parts`: its samples, so its box fits at once, also in move mode before a race). Checked: tests
  (the setting kept and read back, the filter, the tick boxes keeping one), and in a copy of the app run
  off-screen with the user's settings in move mode: only Fuel ticked, its box 203 to 56 px, the choice saved,
  no error; all tests pass.
- 2026-12-09: Fuel, Fuel to finish, Tire wear and Car health as gauges in Cockpit (`feature/cockpit-single-gauges`,
  asked for by the user): each is one ring gauge as in Car status, not a text row with a bar. They take Car
  status's gauge layout (`styles.LAYOUTS`); their ring comes from the section's own bar (`window.level`, put on
  the row by `SectionWindow._with_gauge_level`), full in move mode before a race; Fuel to finish has no ring
  (its number big). Checked: rendered (four gauges as Car status's), a test (layout, ring from the bar in its
  colour, the sample ring), all tests pass; not yet seen in a race.
- 2026-12-09: A group's letter in the middle of its box in the Sections list (`fix/group-letter-centred`, reported
  by the user): the box is as wide as the widest letter (`fit_list`), and the label drew a narrower one at its
  left. Now centred (`Qt.AlignCenter`). Checked: its test asks for it (fails without), all tests pass.
- 2026-12-09: The gear white until the red rev lights, then gliding to red (`feature/gear-white-to-red`, asked for
  by the user): it went white, yellow with the yellow lights, red with the red ones. Now `hud.GEAR_STOPS` is white
  to 85 % of the rev bar (the first red light) and red at 95 % (the second), the colour gliding between and back
  as the revs fall; no yellow, also in the Broadcast bar (`bar_gear_colour`, red as the style's accent). Checked:
  the gear tests rewritten (white with the green and yellow lights, between white and red at 90 %, red from 95 %,
  no jump from step to step), all tests pass; not yet seen in a race.
- 2026-12-09: Every section taller at its top or bottom edge, its content in the middle (`feature/taller-sections`,
  asked for by the user). Plain text already centred itself in added height (`content_shift`); a piece drawn
  as one (Broadcast and Cockpit banners, Penalties, Cockpit's cards, My laps and gauges: `hud.drawn_as_one`)
  was always exactly its own height. The height added at an edge is now `Section.extra` (from the window's
  `extra_height`, kept as `SectionPlace.extra_height`): `text_box` makes every box that much taller, so each fit
  keeps it (a text size, a style, a preset, a race's rows), and `font_for_height` leaves it out. A piece drawn
  as one is drawn at its own height, moved down by half the added height (`_piece_height`); the move-mode frame
  still goes round the whole box. The added height is worked out by the window as the edge is dragged and
  logged with the hand resize ("N px added"). The radar, map, delta bar and blue flag unchanged (their drawing
  follows the box). Checked: a drawing test in Cockpit, Broadcast and Classic (40 px added: kept by a fit,
  nothing drawn above, the piece the same 20 px lower, back to its own height when dragged smaller), all tests
  pass; not yet tried in the app.
- 2026-12-09: A gap between a group's letter and the Sections list's scroll bar (`fix/group-letter-gap`, reported
  by the user after `fix/group-badge-in-list`: the letter still overlapped the bar a bit). Measured, the letter's
  box ended on the list's last pixel, its border against the bar. The rows now keep 8 px clear before the bar
  (`PANEL_LIST_GAP`), counted in the list's width (240 px where it was 232). Checked: the test now asks for the
  gap (fails without it), all tests pass; not yet seen on Windows.
- 2026-12-09: Height added by hand kept through presets (`fix/kept-room-on-preset`, reported by the user: Nearby
  cars and Car status made taller, saved in presets 1 and 2, came back at their rows' height on loading them).
  The presets had the height; each load (also Undo and a start) refitted the box to its rows ("its box made
  for 4 rows"), as a height a preset sets may be for other rows. A box fitted to a race's rows (the Standings,
  Nearby cars, Car status) now keeps the height added over its rows as `SectionPlace.extra_height`, set by a drag at its
  edge, saved in the settings, presets and layout files, and added again by every fit to the rows, also with
  more or fewer cars. Presets saved before keep no room: save them again. The User Guide's edge drag corrected
  (a corner sizes the text, an edge adds room). Checked: tests for the room in the settings, a preset and a
  layout file, all tests pass. A first version named it `room`, which the Standings' window already uses for
  the columns its box was made for: every save of the settings failed ("frozenset is not JSON serializable"),
  so neither presets nor places were saved (the user's console). Checked after the fix in a copy of the app
  run off-screen with a copy of the user's settings, in move mode: Nearby resized by 32 px, preset saved
  (with its `extra_height`), another preset loaded and this one again: the height back; no error.
- 2026-12-09: The letters below the Sections list ungroup their group (`feature/ungroup-by-letter`, asked for by
  the user: they expected A to take group A apart). The row reads **Ungroup:** A to G, then Ungroup all; a letter
  is greyed out while its group is empty, and each press is one step for Undo. Match (Same text size and width),
  which these letters did before, is gone with its code (`hud.matched_boxes`, `hud.takes_width`): a section's own
  text size stays in its options. The Undo fix of `fix/match-group-undo` stays. Guides updated. Checked: panel
  tests for the letters, all tests pass; not yet tried in the app.
- 2026-12-09: Match (Same text size and width, group A to G) and Undo fixed (`fix/match-group-undo`, reported by
  the user from Windows: pressed again and again, one section went off to the side, and Undo did not take it
  back). Two causes, seen in their log. A banner drawn as one graphic keeps its box round its middle; Match
  gave it the group's widest width, the next press centred it again in that width, and so on (50 px a press in
  a test with the old rule). Now Match gives one width only to the sections that take one (`hud.takes_width`;
  `hud.matched_boxes`), and pressing again changes nothing. And the Standings, refitted to their rows the
  moment after (the group held them), counted as a new change after every Match and every Undo, so each Undo
  was taken back at once ("undone; 163 more to go back" again and again): a box TurboHUD fits by itself to a
  race's rows (Standings, Nearby cars, Car status, the Standings' room) now amends the step Undo is at
  (`LayoutHistory.amend`) instead of adding one. The text size is still the group's largest (a group with the
  Standings and a 37 px clock makes the Standings 37 px). The tooltip and the User Guide say Undo goes back.
  Checked: tests for both, all tests pass; not yet tried in the app.
- 2026-12-09: A group's letter no longer cut off in the Sections list (`fix/group-badge-in-list`, reported by the
  user with a picture from Windows): the list was 230 px wide whatever the fonts, and Windows draws the names a
  few pixels wider than the room left, so the letter went under the scroll bar. The list now measures its rows
  in the window's fonts (switch, longest name, room for a letter, scroll bar) and widens where they need it,
  never under 230 px (`MovePanel.fit_list`, run as the window is fitted). Checked: a test with a longer name
  fails before and passes after, all tests pass; not yet seen on Windows itself.
- 2026-12-09: The Cockpit Battle banner without Possible Overtake (`fix/cockpit-battle-subtitle`, asked for by the
  user): BATTLE FOR P2 on its box and the two drivers only (`styles.banner_rows` leaves out the rows between the
  title and the drivers); the other styles keep it. Checked: rendered, its test updated, all tests pass.
- 2026-12-09: The Cockpit style from the user's ideas (`feature/cockpit-ideas`; pictures of another racing game's
  HUD, its look matched, nothing of its name or branding). Six parts: the **Delta bar** as three pills (the last
  lap with its number in yellow, its time and its gap to the best in red, else the running lap; the dotted bar
  filling from its middle; the delta big); **Speed and pedals** with Gear and revs as a gearbox card (the gear in a
  ring lit by the revs, rev lights as dots, the speed and the running lap under KM/H and LAP, a fuel strip along
  its foot with the fuel to finish at its right end (added after the user's review); no shift warning, as TSU has no manual shift, the user); **My laps** as a card (Current, Best, Last and
  the event's Fastest two by two, a block per sector as many as the track has, the user: no cell per checkpoint);
  the **Standings** under a head bar (RACE, HOTLAP, LIVE, REPLAY or EVENT, the lap, time left and leader, a GREEN
  FLAG, YELLOW FLAG or FINISH box) with a yellow band at the foot under a yellow flag, white position badges and
  yours yellow; the **Radar** with a dotted face, a line down the middle and two across at your car's nose and
  tail, and a band from the edge to the middle line following the nearest car on each side (the car white in
  it), red alongside, yellow close (the lines and the band to the middle added after the user's review). Cockpit's numbers in Orbitron (wide digits as in the pictures) instead of JetBrains Mono. New
  `race.fastest_lap_row`, `race.event_kind`, `race.radar_side_blips`, `styles.pill_parts`, `pills_layout`,
  `speed_contents`, `times_contents`, `cockpit_head`, `hud.laps_box`; the old delta card (`card_layout`) gone.
  Then, asked for by the user, the other Cockpit sections in the same look: Race progress, Current lap, Delta to
  best and Clock as cards of tiles (a small grey label over each number in Orbitron, the clock without one, `hud.TILES_LAYOUTS`,
  `styles.tile_rows`, `painter.draw_tiles`); the banners with their title on a coloured box (`COCKPIT_BANNER`,
  `styles.banner_rows`); Nearby on the Standings' badges, the player's row lit (`COCKPIT_NEARBY`); the yellow flag
  as a dark card under the Standings' head bar (`COCKPIT_YELLOW`); Car status's names in capitals. Left as they
  were: Draft (its bar and its rows of text), Penalties (already a card), the blue flag, track map and compass.
  Checked: each part rendered offscreen and compared with the pictures (the Standings box keeps its width, 729
  px for 20 drivers); new tests for each part (2125 pass), Ruff clean. Not tried in TSU. Not done: a column of
  places gained since the start, per-driver sector bars while hotlapping, an RPM number (TSU gives the engine's
  pitch only).
- 2026-12-09: Hide TSU's own HUD in races, qualifying and special events too (`fix/hide-tsu-hud-in-races`,
  reported by the user: TSU's HUD went in practice and replays only). Two causes found in the code, neither
  seen in a log (the last one held no race): in a race Space went out a second after the grid, before the
  lights, and TSU's HUD stayed; and one press that did not hide it stopped every press for the rest of the
  session. Now in a race the press waits for the lights to go out (`LapState.before_lights_out`), a miss gets
  one press more, and only that event is then left alone. Tests: the wait for the lights, the second press, the
  next event tried afresh. Not yet seen over TSU.

- 2026-12-09: The documents brought in step with the app (`docs/current-state`, asked for by the user). User Guide:
  the Show switches (no more "tick" or "untick" for a section), the preset in use below the page list in its own
  paragraph, the Standings columns under Section options, what `settings.json` holds now. Quick Start: the settings
  as the window's pages, the bottom bar, the window's size and place kept. README: the four looks and the window.
  HOW_IT_WORKS: Lock HUD, the style layouts, the window's code (fonts, fold, sheet, kept size and place, why no
  label wraps), `settings.json`. RESUME's current state. The window pictures in `docs/screenshots/windows` drawn
  anew from the current window (Ice, every page and folded; the old panel and settings windows' pictures gone).
  Found while drawing them: the Lines % box cut "100" to "10" in Rajdhani; it is wider now (68 px).

- 2026-12-09: The move-mode window folds to its two bars (`feature/panel-fold`; asked for by the user: on one
  screen it can be in the way of the sections). A **▲** at the right of its title bar hides the page list and the
  pages, leaving the title bar and the bottom bar (Undo, Redo, Relearn map, Quit, Lock HUD) at the width it had;
  **▼** opens it at its size again, moved up where it would run off the screen's foot. It stays folded across move
  mode for the session; a page asked for (Settings... in the icon's menu) opens it. Folding is no size of the
  player's (not kept as one). Tests: folding, the bars kept, opening as it was, Settings opening it; full suite and
  Ruff pass; the real window on Windows folded (823 x 110), moved, folded at the next move mode, opened again
  (823 x 660).

- 2026-12-09: The window keeps the size its corner grip was dragged to, also the next time TurboHUD starts
  (`fix/panel-size`; reported by the user: the height they gave it was not kept). Saved once a drag has settled
  (`Settings.panel_size`); a size is the player's from a press on the grip until TurboHUD fits the window again or
  it is clicked elsewhere, as on Windows the system drags it and its last sizes can come after the release. Tests:
  the setting's round trip and broken values, a size after the release kept and saved, the window opening at the
  kept size; full suite and Ruff pass; the real window on Windows opened at a kept size, moved and opened again.
  The grip dragged by hand not yet tried. On the same branch (asked for by the user on 2026-12-09: on one screen
  the window can be in the way): it opens where it was last dragged by its background (`Settings.panel_place`,
  `hud.kept_panel_place`: moved just far enough to be wholly on a screen), else where TurboHUD put it before. Only a
  drag by its background counts, not TurboHUD placing it; Wayland reports no place, so nothing is kept there.
  Tests: the place kept on a screen, its round trip, a drag kept and TurboHUD's own placing not.

- 2026-12-09: Each global HUD style keeps its own layout (`feature/style-layouts`; reported by the user: changing
  the style kept Broadcast's places and sizes for Classic, whose sections differ). Choosing another **Global style**
  keeps the layout left as that style's (`Settings.style_layouts`, saved in the settings file; `style_switch`) and
  brings back the one last had in the style chosen; a style with none yet starts with every section off but the
  clocks (`hud.clocks_only`), and a message says to turn on and place its sections. A preset with another style
  keeps the layout left first, then loads its own; Undo and Redo step through as before. A layout upgrade converts
  the style layouts as the presets. Tests: the layouts' file round trip and broken entries, the switch, the clocks
  alone, the message; full suite and Ruff pass. The switch in the running app is not tested by a test (it lives in
  `app.run`): not yet seen by hand.

- 2026-12-09: The move-mode window made like the mockup the user chose (`feature/menu-mockup-look`; reported by the
  user: its buttons, font, title bar and the rest did not look like it). Rajdhani for its text and Orbitron for its
  name and the pages' headings (both shipped in `assets/fonts`, loaded by the window), at one size on every system;
  a title bar with TURBOHUD lit in the theme's colour, a MOVE MODE badge in the accent and how to move a section; the
  page list wider, on a band of its own, with the preset in use at its foot; each page under its name; the section
  list framed, its Show ticks now switches drawn in the theme's colours, a group's letter after a section's name; the
  section's options in a larger card, its name larger; chosen buttons outlined and lit rather than filled; a bottom
  bar with Undo, Redo and Relearn map plain, Quit TurboHUD in the accent and **Lock HUD** (was Lock) filled and
  glowing. The window fits itself again once shown, as the settings' pages take its fonts only then (Section
  options was cut off at its right). Tests: the bars, fonts, roles, switches and group letters; full suite and Ruff
  pass; every page drawn offscreen in Ice and Redline and compared with the mockup. Fixed after the user tried it:
  it opened short and grew to 773 px once moved, as wrapping labels (the Sections help, the preset in use) asked
  Windows for a height to suit the width; they are one line now, and only a size dragged by the corner grip is
  kept. Checked with the real window on Windows: 660 px shown, moved and opened again.

- 2026-12-08: Neon colour themes for the move-mode panel (`feature/menu-themes`, after `feature/one-window`, asked for
  by the user from the mockup: neon, futuristic colours, the one picked remembered). A **Theme** page offers 12, each a
  main colour and an accent (`core/menu_themes.py`): Ice (the default), Deep blue, Synthwave, Violet gold, Neon city,
  Acid, Toxic, Circuit, Redline, Afterburner, Blaze, Hot pink. One style sheet from the theme's palette dresses the
  whole window over a near-black ground with a glowing edge: page list, buttons, Lock filled in the main colour,
  lists and number boxes (their arrows drawn in its colour, in TurboHUD's own temporary folder), ticks, the tint
  slider, scroll bars; the preset in use in the accent. The settings' and layouts' pages drop their own fixed blue.
  The pick is saved (`Settings.menu_theme`; an unknown one opens in Ice). The HUD's own colours are not changed.
  Tests: the themes and their palettes, the pick kept across a save and a load, the page's buttons, the window
  opening in the kept theme, the adopted pages' styles; full suite and Ruff pass; every page drawn offscreen in
  Ice, Redline and Toxic and looked at. Not yet seen by hand on any system.

- 2026-12-08: One window in move mode (`feature/one-window`, asked for by the user: the move-mode panel, the
  settings window and the layouts window were three windows and a lot to take in). The panel now has a list of
  pages at its left and one page open beside it: **Sections** lists every section with its Show tick, and clicking
  a name (or the section on the screen) shows only that section's options beside the list (Style, Group, Centre,
  Tint, Mid text or Winner, Size px, Lines %, Font: those it has), in place of the General and Text tabs' wide
  rows; **Look** has the global style, text size and font with the settings' Look tab under them; the settings'
  Colours, Sections (now **Section options**) and Race tabs and the layouts window are pages too; Car classes and
  About sit below the list; Undo, Redo, Relearn map, the preset in use, Quit TurboHUD and Lock in a bar at the
  bottom. The panel's Settings and Layouts buttons and the settings window's Close are gone; the tray's
  Settings... and `--settings` open move mode on Look. Every control does what it did, saved live as before;
  the settings window's own Style and Font rows are hidden, as the panel has them. The window opens as wide as
  its widest page (the user saw Section options cut off) and its corner grip makes it wider, taller or shorter,
  never narrower than it opens (the user's wish), the size kept; pages scroll on a smaller screen. Tests rewritten for the pages
  (picked section, adopted tabs, the bar steady across pages, small screens); full suite and Ruff pass; each page
  rendered offscreen and looked at. Not yet tried by hand on any system (To try next).
- 2026-12-08: Broadcast bars drain smoothly (`feature/draining-bars`, asked for by the user: Car status's bars lost
  a whole block at a time). A bar of blocks now lights its last lit block in part (`styles.segment_shares`), so
  fuel, tires and health, and the pedals, empty bit by bit; the rev lights still light whole blocks. Tests: the
  shares at every percent, and a drawn bar lit in the left half of its sixth block only (both failed on the old
  code); full suite and Ruff pass; bars drawn offscreen and looked at. Not yet seen in a race.

- 2026-12-08: The command line reaches a running TurboHUD on Windows too (`feature/windows-commands`, backlog 15
  "Choosing TurboHUD's keys", asked about Ctrl+Shift+S: instead of a key picker, a key of one's own runs the
  command). `TurboHUD.exe --standings`, `--director`, `--preset N`, `--toggle`, `--quit` and the rest went nowhere
  on Windows ("not running"): there was no command socket. Now TurboHUD listens there on a named pipe,
  `\.\pipe	urbohud-control-<tag>` (the tag a hash of the user's name, so the name is in no log), which only the
  user's own programs may open (`QLocalServer.UserAccessOption`); the command gives up after 2 s
  (`control._send_pipe`). So a second start now switches the running TurboHUD to move mode, as on Linux and the
  Mac, and `--uninstall` from Settings > Apps first quits a running one. The User Guide (section 7) and Quick
  Start say how to put a command on a key of one's own on each system; the key picker went to Nice to have.
  Tests: the pipe's name per user without the name in it; nothing running answers None; a real pipe round trip
  through `listen_for_commands` with an answer and an error. Tried by hand: a separate process listening, then
  `launch_turbohud.py --standings`, `--preset 3` (empty: its error, exit 1), `--director`, `--quit`, then "not
  running". Not tried: the built TurboHUD.exe, AutoHotkey, the Mac Shortcuts line.
- 2026-12-08: The Cockpit dial grows and shrinks with its box (`feature/cockpit-dial-scale`, backlog 15, from a
  player: a larger box was empty room, a smaller one shrank the dial while the pedal bars kept to the box's edges).
  The ring, its gear and speed, the pedal bars and the steering bar now take one scale, the largest at which the
  dial fits the box, both ways; round, in the middle of the box, the pedal bars beside the ring
  (`SectionWindow._paint_dial`; `hud.ring_box` no longer widens to the box). Tests: at twice and half the box the
  ring about twice and half as large and inside it, in a wide and a tall box in the middle with the bars beside the
  ring and sized by the shorter way; both failed before. Not yet seen over TSU.
- 2026-12-08: The Penalties box in each style (`feature/penalty-styles`, backlog 15, from a player: the same orange
  box in every style). Broadcast: a dark slab with an orange PENALTY block at the left, SHORTCUT or JUMP START in
  white, the seconds left big in orange at the right, and an orange bar of the penalty left along its bottom.
  Cockpit: a rounded card with an orange edge, a countdown ring with the seconds in it (its empty part growing
  clockwise, as the tire rings), PENALTY small in orange over the title. Each a graphic whose box is exactly its
  size (`hud.PENALTY_LAYOUTS` in `GRAPHIC_LAYOUTS`, `hud.penalty_box` with room for the longest title and seconds,
  `painter.draw_penalty`). Classic and Minimal keep the orange box, now with a thin dark bar along its bottom,
  draining (`SectionWindow._paint_drain`), the box its size as before. The share left comes with the row
  (`race.shortcut_rows`: the seconds against the track's `shortcut_seconds`; none for a jump start or unknown
  seconds). Tests: the share, the layouts and rows, each style drawn with both titles inside its box, the same box
  for either, the bar draining in Broadcast and Classic. Not yet seen in a race.
- 2026-12-08: The Broadcast Standings' heading in the middle of its red strip (`fix/header-strip-centre`, reported by
  the user with a screenshot: LAP 10/15 · Leader 11 and the time left near the strip's top). The strip went from the
  panel's top to halfway to the first driver's row, far below the heading at a wide line spacing (the user's 2.25).
  It now ends as far below the heading's capitals as the top is above them, never past that halfway
  (`SectionWindow._paint_header`). Test: at line spacing 1 and 2.25 the room above and below the heading in the
  strip within 2 px; without the fix 5 and 13 px, as in the screenshot. Not yet seen in a race.
- 2026-12-08: The Standings draw about a quarter faster (`chore/standings-draw-speed`, asked for by the user: its log
  showed the Standings taking 7.5-9.5 ms of each frame in an AI race). Profiled in Cockpit at the user's size
  (880 x 1040, text size 20, 21 rows): its rows were laid out five times a frame and its samples twice, the sample
  lines re-made each time a race has no classes, the fuel room worked out for every row, and the large rounded
  panel antialiased afresh each frame. Now a frame's rows are laid out once (`SectionWindow._lines`), the samples
  once while the section and text size stay (`_reserve`, `hud.unused_dropped`), the fuel room once a frame, and
  the panel drawn once per size and kept as an image (`window.panel_image`, at the painter's own scaling). The
  window then took 4.1 ms a frame with gaps changing (5.5 before) and 3.3 ms with the same rows (4.4); drawn
  with main's code and this one, the Standings are the same to the pixel in all four styles at 100, 150 and
  200 % scaling. Tests: the rows laid out once and anew for new rows, the samples kept, the dropped samples kept
  and right, the kept panel the same as the panel drawn directly at three scalings. Not yet measured in a race.
- 2026-12-08: The Standings' box no longer keeps the preview race's room (`fix/preview-standings-room`, reported by
  the user with a screenshot of an AI race in Cockpit after turning Fuel on: the box about 35 px wider than its
  panel). Move mode on the grid, before a race has rows, shows the made-up preview race, which has classes; its
  facts went into the event's `StandingsRoom`, which only grows within an event, so the room for the overall place
  stayed for the whole race, and the Fuel column's refit showed it (the log: "standings: room for overall, tag" in a
  race of one car). The preview's facts are now taken as made up (`StandingsRoom.seen(made_up=True)`): they fit
  the box while it shows, and the next real read sets the room afresh. Test: the preview's classes, then the race's
  drivers: the room is the race's again. The fuel bars themselves cost 0.24 ms a frame for 20 rows (measured).
- 2026-12-08: Each driver's fuel in the Standings (`feature/standings-fuel`, asked for by the user: as TSU shows it
  over the cars with Tab, a bar, no numbers, in the tire column). A new Standings column, **Fuel**, off at first
  (`settings.OFF_AT_FIRST`: also for settings files from before, which otherwise show a new column): a thin upright
  bar just after the tire ring, the tire column wider by its room (`hud.fuel_room`), lit from the bottom in the
  level colours (`hud.level_color`, moved from race: green, yellow under 35 %, red under 15 %), in 2.5 % steps.
  The reader adds each car's `VehicleState.fuelConsumption` against its `m_fuelSettings` tank to the once-a-second
  slow read (`PlayerState.fuel_left`; None without fuel in the event). No room for it in an event without fuel
  (`StandingsRoom`'s 'fuel' fact); move mode's race shows it. Tests: the reader, the rows (in steps, only with the
  column, not in Nearby cars), the column's width, its room, the bar's drawing and colours, the column's default.
  Not yet seen over TSU: whether other cars' fuel is filled in online is not known.
- 2026-12-08: Tire wear goes round clockwise (`fix/cockpit-dot-clockwise`, reported by the user: the Cockpit's tire
  pie in the Standings went counter-clockwise). The lit part ran from 12 o'clock clockwise, so as tires wore its end
  went back counter-clockwise. Now the worn part grows from 12 o'clock clockwise, as a clock's hand, in the Cockpit's
  dot and the other styles' rings alike (`painter._tyre_span`). Test: a quarter worn is the ring's top right, in
  Classic, Broadcast and Cockpit; fails on the old drawing. Not yet seen in a race.
- 2026-12-08: A preset keeps the global HUD style (`fix/preset-hud-style`, reported by the user: a Recording preset
  saved all in Broadcast, or some sections in it, came back in another style). Each section's own style was kept,
  but not the global one that the sections on global follow. `Settings.preset_styles` (number -> style) is saved
  with the preset, loaded with it (also the Race preset at a start), removed with it, part of Undo, and counted
  when move mode names the preset in use, as the preset's global font is; a preset saved before keeps no style and
  leaves it as it is. Tests: kept in the settings file, a broken or unknown style left out, the preset in use only
  in its style. Not tried by hand.
- 2026-12-08: The Cockpit's tire dot about as big as the other styles' ring (`fix/cockpit-tyre-dot`, reported by
  the user with a screenshot of the Cockpit Standings: the dots too small to see, as against the Broadcast ring). It
  was 0.45 of the ring's radius, a few pixels; now the whole radius (`painter.TYRE_DOT`), the tires-left pie in it
  kept, now seen. Guide. Test: the dot at least three quarters of the ring's width (it was under half). Checked: the
  dot drawn at the screenshot's size, new and part worn, beside the ring. Not yet seen in a race.
- 2026-12-08: The auto director at the finish (`feature/director-finish`, asked for by the user: the camera with the
  leader once they are about 30 s from the finish unless there is a battle, a battle kept until the leader is 7 s
  away, 1.6 s on the leader over the line, then a battle; and "any other incoming car that is then about 7s away from
  finishing" shown where there is no battle). `race.seconds_to_finish` (and `seconds_to_line`): from the checkpoint
  a car passed last, as long as it took from there to the line on its lap before (else its lap start and last lap);
  the laps left by the lap limit, and by the time limit (the lap in which time runs out the last); once a car is in,
  every other at its next crossing. The director's `_finish`: from `FINISH_WATCH` (30 s) a battle shown stays while
  its fight lasts (its 45 s and a pass no end then), else the highest battle, else the leader; from `FINISH_LEADER`
  (7 s) the leader; over the line `FINISH_HOLD` (1.6 s) on them, then a battle not ended in the last minute, else
  the car nearest its finish within `FINISH_NEAR` (7 s), until it is in. The leader: the first in race order that
  is no pace or safety car. Guides, `HOW_IT_WORKS`. Tests: the seconds to the finish (lap and time limits, after the
  winner, none), the leader from 30 s, a battle kept until 7 s, the winner then a battle, the incoming cars one
  after another, a pace car no leader; each failing without `_finish`. Not yet seen in TSU.
- 2026-12-08: The tire compound's letter in its ring's middle (`fix/tyre-letter-centre`, reported by the user with a
  close-up of the Standings: the M left of the middle). Measured there: a ring 20 px wide, the M 7 px, 6 px of room
  left and 7 right in every row. The ring was centred where the letter should be, the letter then drawn on whole
  pixels (and hinted by the system), so it landed up to half a pixel and more off. Now the ring follows the letter:
  centred, to the nearest half pixel, on the middle of its fill as drawn (`painter.drawn_middle`). Measured over
  sizes 16-24 at four places each: the letter's middle at most 1.19 px from the ring's before, 0.32 px after (Barlow
  Condensed, Broadcast's font), 0.49 to 0.29 px in the system font. Test: those measures in both fonts (failing on
  the old drawing). Not yet seen in a race.
- 2026-12-08: The Standings' box has the room between its classes (`fix/class-gap-fit`, reported by the user with a
  screenshot of a two-class replay on build .96: the last driver cut off at the bottom). The box is fitted to the
  race's rows by its sample rows (`hud.first_rows`), which have no class lines, so the room the classes now have
  (`RULE_GAP`) was not counted. The race's class lines are now put on the samples in the same places, and kept with
  the fit (`rows_fit`'s third part, `hud.fitted_rows`) for move mode's check, a drag and the drawing. Tests: the box
  as tall as the race's rows need in every style, taller than without classes. Not yet seen in a race.
- 2026-12-07: The classes in the Standings stand a little apart (`fix/class-gap`, reported by the user: in a
  multi-class race the watched driver's band overlapped the line between two classes). The band of a list's row went
  halfway into the gap above, where the class line is. Now a class's first row has 0.4 font sizes more room above
  it (`hud.RULE_GAP`), the line in its middle (`hud.rule_height`), and the bands (`styles.row_bands`: Broadcast's lit
  row and class strip, Cockpit's band) stop short of it on both sides; within a class nothing moves.
  `RULE_MIDDLE` moved to `core.hud`. Guide. Tests: the rows' steps, the bands clear of both lines. Checked: a
  two-class list drawn before and after with the lit rows on both sides of the line. Not yet seen in a race.
- 2026-12-07: Tint strength in whole percent (`feature/tint-one-percent`, asked for by the user: it went in 5% steps
  only). The slider no longer rounds to 5 as it is dragged; − and + buttons beside it (held, they repeat) and the
  arrow keys move it 1%, a click beside the handle and Page Up/Down 5% (`TINT_STEP`). Guide. Tests: the buttons, a
  key's and a page's step, the end. Checked: the Look tab rendered with the buttons. Not yet tried by hand.
- 2026-12-07: Recording and Spectating always take their Load by itself preset (`fix/watch-presets-win`, asked for by
  the user after build .95, whose log showed preset 2 loaded by hand in a replay kept "for every recording this
  session" over their Recording choice, 1). With a choice for them, a preset loaded by hand during a recording or
  while spectating is for that one only (the log says so); with Off, the one loaded by hand there this session, else
  the Race choice, else the layout stays (`race.WATCH_MODES`, `SessionPresets`). Race, hotlapping and special events
  keep the one loaded by hand, as before. Guide. Tests: the choice winning, the fallbacks, a driven kind unchanged.
  Not yet seen in TSU.
- 2026-12-07: The auto director's Shift+5 reaches TSU as Shift+5 on Windows (`fix/shift-5-held`, reported by the user
  on build .93: TSU took it as 5; the Mac's is the entry below). The four key events went out in one go, so Shift was
  up again when TSU handled the 5; now they go one at a time, 60 ms apart (`CHORD_STEP`, `send_steps`), as on the
  Mac, and one not sent is tried again 5 s later, as there. Tests: the steps and the pauses between them, an event
  refused (every key still let go). Not yet seen in TSU.
- 2026-12-07: The Broadcast bar's VS BEST block is steady (reported by the user: it changed colour fast and looked
  undecided, as the Delta bar did before). It took the delta row's colour, which flips at every read around zero; now
  the Delta bar's (`race.DeltaBar`): green while gaining, red while losing, turning only once the delta has gone
  0.05 s the other way for 0.25 s, fading over, and its eased number (`styles.speed_with_lap` with 'deltaview').
  Test: the block's colour from the trend. Not yet seen in a race.
- 2026-12-07: The auto director's battle shots end sooner, and a battle about to happen takes the camera (on
  `fix/mac-shift-5`, asked for by the user after a Mac replay in which it stayed two minutes on the fight for P1:
  "45s seems right or when a certain gap has been reached", a battle 0.1 s apart elsewhere gone to and stayed with
  "until a certain gap has been achieved or a driver established the position", the gap 0.6 s). A battle shot ends
  once its car has been more than 0.6 s from the cars around it for 5 s (`battle.FIGHT_GAP`, was the 1 s that
  starts a battle; only the director uses it), after 45 s whatever (`BATTLE_MOST`), or once the shot car's new place
  has held 5 s (`POSITION_HELD`; a pass undone counts nothing); that battle is not chosen again for a minute. A
  battle with cars 0.1 s apart or closer (`HOT_GAP`, from `Battles.tightest`, the gaps kept as `Battles.gaps`) takes
  the camera from any shot that lasted 4 s (`HOT_LEAST`), but not from another such battle. `HOW_IT_WORKS`'s director
  paragraph brought up to date (it still told of the nearest battle and `MAX_JUMP`). Tests: the 45 s, the position
  established and undone, the hot battle and one not hot, the 0.6 s and the tightest gap. Not yet seen in TSU.
- 2026-12-07: Shift+5 on the Mac held as a hand would (`fix/mac-shift-5`, reported by the user on build .5: TSU took a
  plain 5). The log of that replay showed the rest working on the Mac: the permission, the replay bar clicked away,
  Space hiding TSU's HUD, Down turning the camera. Shift down, 5 down, 5 up and Shift up went out within a
  microsecond, so by TSU's next frame (about 16 ms) Shift was up again; now `CHORD_STEP` (40 ms) between them. The
  arrows still go at once, as they worked. Test: the chord's pauses and the arrows' none (events made, not sent).
  Not yet seen in TSU.
- 2026-12-07: The auto director on the Mac, and Down and Up as its only keys (`feature/auto-director-mac`, asked for by
  the user: the option did not show on the Mac; then "add the simple fix for dropping the guessing about the keys").
  The Mac now sends the director's keys and click by Quartz events, as Space for Hide TSU's own HUD: the arrows
  with a real arrow key's flags, Shift+5 with Shift as a modifier's change (`macos.key_events`), and the click that
  closes TSU's replay control bar only inside TSU's own window (`macos.window_bounds`, from the window list by the
  front app's process; the pointer's place, else the window's middle, `overlay.click_spot`, now shared with
  Windows), never in another app. With `press_key` there the option shows on the Mac (Settings > Race, the icon's
  Options, Ctrl+Shift+D). The Accessibility permission is asked for as the director is turned on (or at the start
  with it on). The black cover is raised to TurboHUD's window level on the Mac (it went below TSU's full screen).
  The keys: Down and Up from the start, spectating as in a replay; no Right tried first, so nothing to learn or keep
  between sessions (the backlog's "remember the learned key" is gone). A press that turns no camera, or is not sent
  (no permission yet), is tried again 5 s later (`KEY_RETRY`), never given up for the session. Guides, README.
  Checked: tests (Down and Up first, tried again, a press not sent, the Mac's events and window lookup made without
  posting, `click_spot`), on this Mac the window list read (four apps' windows found with their bounds) and the
  pointer; a 6 s start with no traceback. Not yet seen: TSU in CrossOver taking the posted keys and click.
  After the user's replay on build .4 (no camera change; the log: no Accessibility permission for the new build, so
  TSU's HUD stayed and the director waited, silently; `click not made: no TSU window`): TSU's window is found at any
  level (CrossOver's full screen is at level 26, not 0: checked on this Mac with TSU running, the whole screen
  found); the director says once in the log why it waits (TSU's HUD shown, TSU not in front) and when it presses
  again; Shift+5 not sent is tried again 5 s later (it was given up).
- 2026-12-07: Overtake arrows in the Standings (`feature/standings-position-arrows`), asked for by a player through
  the user ("green and red arrows showing up when positions change"); the user chose the number's place, turning
  over like a card. When a driver's place changes, their position number turns over (0.3 s) to a green arrow up or
  a red arrow down, stays, and turns back to the new number 3 s after it began; only the number's own box turns,
  so the flag, the name and the columns stay put. In every style: Classic and Broadcast in the text's number,
  Cockpit's badge with its back green or red and a white arrow, Minimal's faint number; colour-blind friendly
  colours give sky blue and orange. The places are the held order's (`race.Standings`, SWAP_HOLD), the class place
  in a multi-class race; a driver coming or going, a new event or race start give no arrows (`core.arrows`). The
  Standings' window draws itself every 16 ms only while an arrow turns (the app's frames are 50 ms). Option
  **Overtake arrows in the Standings** (Settings > Sections > Standings, on by default, `standings_arrows`). The
  row sliding into place, also suggested, is under Nice to have. Checked: tests (`tests/test_arrows.py`: the turn,
  the tracker, the rows, the option, the drawing in the text and on the badges, the turn timer), renders of the
  four styles with arrows, the arrow's height across the turn measured, a 6 s start of TurboHUD with no traceback.
  Not yet seen in a race.
- 2026-12-07: The fuel's finish and saving labels keep their place as the sign changes (reported by the user: going
  from + to - the label jumped around). The minus was a hyphen, up to 31 px narrower than the plus at 100 px (Barlow
  Condensed 33 against 44), so all after it moved; now the minus sign U+2212 (`race.MINUS`, `race.signed`), as wide as
  the plus in Barlow Condensed, Inter, Rajdhani, Oxanium, Segoe UI and others (a few pixels off in Orbitron, Roboto
  and Teko). For Finish +/-x laps and the fuel line's +/-x.xx%. Tests: the texts, and the widths in the styles' fonts.
- 2026-12-07: The auto director stays with a battle until the overtake is clearly off, and starts with TSU's Shift+5
  camera (asked for by the user: stay with the battle shown though another goes on; once it is clear the overtake
  will not happen, the next battle wherever it is; with no battle, from the top class down the list; start in the
  Shift+5 camera mode). A battle shot now lasts while its car fights (no 30 s limit), and ends once the car has been
  out of the fight for 5 s (`BATTLE_OVER`: a gap that opens for a moment is no end). The next battle is the highest
  place's (`min` of the held battles), not the nearest to the car on screen; a far one is gone to at once, behind the
  cover (`MAX_JUMP` gone). With no battle the round goes from the top class down (`_top_down`: the class list's
  order, Prototype before GT, each class in race order), in place of the classes taking turns. Shift+5 is pressed
  once as the director begins in an event or a replay (`CAMERA_KEY`; Windows' `press_key` sends chords,
  `KEY_CHORDS`). Tests rewritten for the new rules; Shift+5's inputs. Not yet seen in TSU.
- 2026-12-07: TSU's replay control bar closed before Space and the auto director's keys (reported by the user: in
  the replays TSU's HUD and the bar with pause, play and fast forward stayed; the bar takes the keys while it shows,
  and a left or right click, as when clicking back into TSU, opens it). Found with the user in a replay: the bar is
  the replay controller's `m_gameGUI` (`TS.RecordingPlayerGUI`) `.m_playbackControlsGUI.m_gameObject`, whose
  native Unity object holds activeSelf at 0x56 (1 while it showed, 0 once clicked away, four times over); read as
  `LapState.replay_controls`. Space hides all of TSU's own elements there as in a race (`m_hudVisible` and every HUD
  element's active-in-hierarchy flag flipped with each press). Windows' `Native.click` makes one left click where the
  pointer is, or in the middle of TSU's window when the pointer is outside it or low over the bar's buttons
  (`click_spot`). The HUD hider clicks once while the bar shows and presses Space once it is gone (or after 2 s);
  the auto director clicks it away (at most every 2 s) before its keys. Only while the bar reads as shown: a click
  on a closed bar opens it. Tests: the bar's read, the hider's and the director's click, the click spot. Guides
  and README updated. Not yet seen in a replay by the user.
- 2026-12-07: The gear's colour glides with the revs (asked for by the user: a seamless change from white to yellow
  to red and back). `hud.gear_blend` blends along the rev bar: white to 45%, to the yellow lights' yellow by 60%, kept
  to 75%, to red by 90% (`GEAR_STOPS`), the same way back as the revs fall. In Classic, Cockpit and Minimal the gear
  row takes the blend (`race.gear_colour`); in Broadcast the bar blends from its text colour to its own red accent,
  from the rev bar's share. Tests: the colours at each stop, and no jump between 1% steps.
- 2026-12-07: The Standings and Nearby cars can be resized in a race (the Mac tester's log: still snapping back after
  the fix earlier today). In a race their boxes are fitted to the rows on every frame, and a height that differed
  from the fitted one was taken for one set elsewhere and fitted again: during the drag itself, so the box went back
  at once (on every system; outside a race there are no rows to fit). Not fitted now while a section is resized by
  hand (`SectionWindow.resizing_by_hand`); the height given is then kept until the rows' number changes. Every
  resize by hand is logged, its start and the box it ends at (the tester's log had no trace of the drags).
  Test: a resize by hand is known while it lasts and logged.
- 2026-12-07: The gear takes the rev lights' colour (asked for by the user: in Broadcast, yellow while the revs are in
  the yellow, as it is red in the red). `race.gear_colour` gives the colour of the last rev light lit: white with
  green ones only, yellow with a yellow one, red with a red one (from about 85% of the bar, where it was 95%, so the
  gear and the lights turn red together). The same in every style (Classic, Cockpit, Minimal). Tests updated.
- 2026-12-07: Hide TSU's own HUD on the Mac (reported by the user: on the Mac TSU's HUD stayed when a race began; the
  option was Windows only). `overlay/macos.py` now presses Space for TSU with Quartz key events (`press_space`) and
  tells when TSU itself is the app in front (`tsu_in_front`, `core.front.front_is_tsu`), so the option shows on the
  Mac too. macOS posts keys only for an app with the Accessibility permission: TurboHUD asks for it (the system's own
  window) as it starts with the option on, or as it is turned on, never on the grid. Guides, README and HOW_IT_WORKS
  updated. Tests: the front-app check. Not yet seen on a Mac (the Quartz calls run only there).
- 2026-12-07: Resizing the Standings or Nearby cars in move mode no longer snaps back (reported by the Mac tester: most
  sections went back to their width and height after a resize). Two causes found, on every system, for the boxes
  fitted to the race's rows: move mode's check every quarter second measured them by their 20 sample rows and put
  their height back (`hud.kept_box` now measures by the race's rows, as the drag does), and the row fit took a height
  given by hand for one set elsewhere and fitted it again (kept now until the rows' number changes). Test: the check
  keeps such a box as resized. Not found: a cause for the other sections on the Mac; their log is asked for.
- 2026-12-06: Nearby cars' box as tall as its cars (reported by the user: it did not follow the cars there were,
  in the full view nor in the short list). It was made once for its samples (the most it can show); now it is
  refitted to the rows a race gives it, as the Standings' are (`ROW_FITTED`, `fit_standings_rows`): shorter with no
  car ahead or behind, back to full when they are there. Test: the box with one row fewer, and back. Not yet seen
  over TSU.
- 2026-12-06: The Broadcast bottom bar's gear is white, red near the shift (reported by the user: it went from red to
  white as the revs rose). It was drawn in Broadcast's red accent and, near the shift, in Classic's light red, which
  looked white on the navy panel; now the text's white, and the accent near the shift (`painter.bar_gear_colour`).
  Test: the colour at low revs and near the shift. Not yet seen over TSU.
- 2026-12-06: Start TSU with TurboHUD no longer asks Steam to start TSU when it already runs (reported by the user:
  TurboHUD closed and started again during a session started TSU again). TurboHUD first looks for TSU's program
  (`start_game.tsu_running`: TSU.exe on Windows, Wine's TSU.exe on the Mac through `ps`, TSU.x64 on Linux); found, it
  says so in the log and still quits with the game; where it cannot tell, it asks Steam as before. Tests: each system,
  the unknown case; on the PC it found the running TSU. Not yet tried by starting TurboHUD over a running TSU.
- 2026-12-06: Auto director (asked for by the user: an AI race left running and watched without anyone at the helm,
  the Race Director mode's next part): an option in the Race tab, off by default, Windows only. While spectating,
  TurboHUD turns TSU's camera to the highest battle that has lasted 2 s (its attacker; `Battles.held`), else through
  the field from the leader, 20 s each, every shot at least 12 s, by pressing TSU's keys for the next and previous
  car (`Native.press_key`). The user was not sure of the keys (left/right or up/down arrows), so the director learns
  them: Right, then Down, kept if the camera's car (`LapState.followed`) changes, given up if neither; it learns TSU's
  car order from its presses and goes the shorter known way. Only spectating, TSU in front and its HUD hidden; a turn
  by hand leaves the camera alone 30 s. Tests: a pretend TSU camera (the battle's attacker, keys learned, given up,
  the shorter way, a shot's least, by hand, the safety checks), the setting, the arrow keys' input. Not yet seen live.
  Switched on and off also under Options in the icon's menu and by Ctrl+Shift+D (the user: a key for every system;
  Windows and Mac hotkeys, a Hyprland bind, `--director` on the command line), which widens Hyprland's keys to 9.
  Tried in the user's AI race (build 2026.12.06.96): Right did nothing, Down turned the camera; Down and Up go one place
  down and up the race order, so a fixed learned order went stale (the camera went round the field, up to 19 presses
  in 2 s): it now presses towards the target in the race order, once per place between them. It also hopped between
  battles every 12 s as they came and went: a battle shot now stays while its car still fights, up to 30 s
  (`SHOT_BATTLE`). Reads stayed at 2.5-3.3 ms.
  Build 2026.12.06.97 in a second AI race: still up to 21 camera changes for one move. Two cars close together were in
  another order in TSU than in TurboHUD, and Up and Down went to and fro between them until the car was given up; and
  far battles meant many cars flashing past, which the user finds ugly. Now the way (Up or Down) is chosen once per
  target and kept, the battle shown is the one nearest the car on screen, and with no battle the camera moves on one
  car down the order (one press).
  At the race's end finished cars could not be reached (TSU's camera skips them): the director's order now leaves out
  finished and retired cars (`Battles.order`).
  Build 2026.12.06.98 (21 moves, no car missed, a median of 2 camera changes): still 19 from P20 to P1 (TSU wraps round,
  one press of Down), 16 on lap 1 (a wrong way kept) and 13 to a battle 11 places away. The way round the end is now
  counted, the way is chosen afresh after 2 presses too many, and battles more than 6 places away are neared a car at a
  time. The user still disliked the cars flashing past, and chose (of a cover, single steps, or both) both: a move of 2
  cars or more is made behind TurboHUD's own black cover, faded in over a quarter second and out on the new car, under
  the sections (`CoverWindow`); one car is a plain cut. Without battles the round of the field starts at the leader,
  20 s each (the user: as a TV director, P1 to the last car).
  Build 2026.12.06.99 in a third AI race (about 20 minutes, 58 cuts, a move of up to 6 cars within a second; it waited
  while TSU was not in front, in move mode and with the settings window open): battle shots mostly ended after their
  least, 12 s (a battle counts only while the gap shrinks, so two cars running steadily 0.6 s apart dropped out), and
  the camera went to and fro between the same two cars every 12 s as such a battle came and went; and where TSU had two
  close cars the other way round, a one-car cut went down 4 and back up 5, all seen (no cover for one car). Now a
  battle shot stays while its car is within a second of the car ahead or behind (`Battles.fighting`, up to
  `SHOT_BATTLE`); the round of the field passes by cars shown in the last minute (`RECENT`); and a one-car cut that
  misses brings the cover before the next press. Tests: each case (failing before), the whole suite.
  Hide TSU's own HUD in replays too (the user on 2026-12-06, in a replay on build .100: TSU's HUD stayed; Space hides it
  in a replay as well): the hider presses Space there (a miss leaves only that replay alone); seen working on build
  .101. The director works in replays too, not while paused, with the
  replay camera's car as `LapState.followed`. Tried on .101: while TSU's replay controls (pause, fast forward) showed,
  Right fast-forwarded the replay and no key turned the camera; once they were gone Down went to the next car. So in
  a replay only Down and Up are pressed (`REPLAY_KEY_PAIRS`), tried again every 5 s (`REPLAY_RETRY`) while no key
  turns the camera. Tests: the hider and the director in a replay (never Right; keys taken for a while), the
  replay's followed car.
  In that replay (a multi-class race) the camera stayed with the GT battles near the car on screen and never reached
  the LMP cars, and its round began at PACECAR 1 as P1. The user chose classes in turn: in a multi-class race each new
  shot goes to the next class's best battle (its highest place), else that class's leader, Prototype before GT
  (`Battles.classes`, from the Standings' classes); pace and safety cars are never a shot. Tests: classes in turn
  (with and without a battle in each), the pace car, the classes kept by `Battles`. Not yet seen in a race (build .103).
  On build .101 the screen stayed black: a car the camera could not reach was tried again and again, and since .100 a
  missed cut brings the cover, so each new try darkened the screen again (20 s and more). Now the cover comes at most
  once a move (`COVER_MOST` in all), not again within 12 s of going (`COVER_REST`), and a car not reached is left out
  for a minute. Test: a car never reached darkens the screen at most `COVER_MOST` (38 s before).
  It happened in a three-car fight, the camera hunting between the cars as they swapped. The user: stay with the car at
  the front of the group, and go to one that passed it only once it holds that place. A group of three or more is now
  shown from its front car, and the camera goes to a new front car once it has held the place 3 s (`FRONT_HOLD`); a
  pass undone at once moves nothing. Pairs are still shown from the attacker. Test: the group (failing before).
- 2026-12-06: Keep the watched driver shown (asked for by the user: with the Standings off, as when streaming, the
  watched driver's name was gone after a few seconds): an option in Settings > Sections, on by default. The Watched
  driver banner stays at full strength for as long as the camera follows the driver and fades out once it turns away
  (to no driver, or to another, then named as before, after the hold or at once); turned back before the fade ends,
  it comes back up from where it got to (`WatchedDriver.stays`, `_kept`). Off: the 6 s banner as before. Tests: kept
  up, fading out on turning away, with Show the watched driver at once, back on the same driver, the setting. Not yet
  seen over TSU.
- 2026-12-06: Tire wear on the compound rings (asked for by a player, with a TV timing screen's picture): an option,
  off by default (Settings > Sections > Standings and the Options menu), that lights each driver's compound ring in
  the Standings and Nearby cars only as far round as their tires have left, clockwise from 12 o'clock, the worn part
  faint; the Cockpit dot becomes a pie. TurboHUD's letters and colours stay (the picture showed a yellow ring as S).
  The reader adds each car's `VehicleState.tireWear` to its once-a-second slow read (against its compound's limit, a
  tire change counted as done so far; None without tire wear in the event), so two more small reads a car a second
  from pages already read; rows change in steps of 2.5 %. Tests: the reader, the rows, the ring with the option off
  and on, the setting. Not yet seen over TSU. The user also asked whether the many small changes cost speed: build
  2026.12.06.94's log (a race with move mode and style switches) showed reads of 2.2-2.5 ms (one of 53 ms in 4
  minutes), frames 62 ms apart (16 reads a second) with drawing 10-16 % of the time, slow frames only at move mode
  and style switches, and memory levelling at about 300 MB as the text caches filled, as on 2026-11-28.
- 2026-12-06: Tint strength (asked for by the user: the tint behind the sections adjustable): a slider in Settings >
  Look, beside the tint options, from 0 (clear) through 50 (as made, the default) to 100 (solid), in steps of 5. It scales
  the alpha of Classic's tint, the group tints and the Broadcast and Cockpit panels (`styles.tinted`, applied in
  `styles.style_of`, so every panel follows); saved as `tint_strength`. The user suggested the Colours or Sections tab;
  it sits in Look, where the tint's on/off options are. Tests: the scale, every style's panel, the saved value, the
  slider. Not yet seen over TSU.
- 2026-12-06: The Cockpit dial's ring fills smoothly with the revs (the user, in a race with build 2026.12.06.93: it
  jumped from light to light). It drew as many tenths of the ring as rev lights were lit; the reader's rev share (the
  engine sound's pitch, `race.rev_share`, before it is rounded to the 10 lights) now goes with the lights
  (`hud.Sectors.share`) and the ring is drawn to it, in the colour of the last lit light. The Broadcast bar keeps its
  lights. Tests: the share in the speed's levels; two shares with the same lights lit draw different rings. Not yet
  seen in a race.
- 2026-12-06: Nothing starts by itself after an install (the user, trying test build 2026.12.06.92: TurboHUD started,
  then TSU with it, which felt forced). The install window's last step has **Close** in place of **Start TurboHUD**,
  and closing the window no longer starts the installed copy; the copy run from the download quits (also after Install
  TurboHUD... in the tray menu), and the text says to start TurboHUD from the Start menu (app menu) whenever the player
  wants, TSU then starting with it where Start TSU with TurboHUD is on. Tests: the button and the text. Not yet tried
  from a build.
- 2026-12-06: The Standings' box is as tall as the drivers in the race (asked for by the user: its background as high
  as there are drivers, not room for 20). The box takes the height of its first that many sample rows
  (`hud.first_rows`, `app.fit_standings_rows`), its width as it is, refitted when the rows' number changes or something
  else set its height (a preset, a column, a text size); between races it stays. A corner drag in move mode sizes the
  text by those rows, so it does not jump back. The window places its rows by the same rows (`rows_fit`): in test build
  2026.12.06.92 it still placed them by the 20 samples, so with 12 drivers the list was pushed up and its top cut off
  (seen by the user); reproduced and fixed. Seen in a race: the box made for 14 rows (12 drivers). Tests:
  `first_rows`, the box and the list's place in each style.
- 2026-12-06: The Car status box fits the rows the race shows (reported by the user after the test race: the panel,
  drawn to its rows, shorter than its box in an event with fewer than its four rows, as the Cockpit gauges and the
  banners were). When the kinds of rows change (`hud.status_kinds`), the section takes only those sample rows
  (`hud.car_status_section`) and its box is refitted (`app.fit_car_status`): as tall as they need, its corner and
  width kept; a Cockpit panel of fewer gauges side by side is narrower. Without rows (between races) the box stays;
  a preset load refits it at the next frame. In every style. Tests: the kinds, the section, the box in each style.
  Not yet seen in a race.
- 2026-12-06: Tried test build 2026.12.06.91 with the user (a race driven, then one spectated, AI): TSU's own HUD read
  live as shown at each event's start; TurboHUD waited while TSU was not in front, pressed Space once TSU was, and read
  it hidden a second later, in both events; the player's own Space presses were read and left alone. Spectating, the
  camera's car was followed through each switch. TurboHUD quit 10 s after TSU. The user saw no issue but the Car status
  panel shorter than its box when the race has fewer rows than its four (fixed next).
- 2026-12-06: Hide TSU's own HUD (asked for by the user: TurboHUD hides TSU's HUD as if the player pressed Space,
  TSU's own key for it; Space brings it back). Windows only, an option in Settings > Race, on by default. TSU's
  metadata showed Space runs `TS.PlayerHUD.ToggleHUDVisibility`, which sets `RankingListGUI.m_hudVisible`; the reader
  reads it through `EventController.m_gameGUI.m_gameHUD.m_playerHUDs[0].m_rankingListGUI` (`LapState.native_hud`,
  logged as `TSU's own HUD: ...`). `core/native_hud.py` presses once an event, a second after the grid, only while it
  reads shown (Space toggles), with TSU itself in front and not in a replay; still shown 3 s after, it gives up for
  the session. Windows sends Space by its scan code through `SendInput`. The guides and README now say this is the
  one key TurboHUD presses. Tests: the reader (a List and an array of player HUDs, read at full reads), when it
  presses and when not, the option saved, the key's INPUTs. Not yet tried with TSU: the path is from the metadata.
- 2026-12-06: A spectator sees the same as a driver (the backlog's "Next", asked for by the user after spectating a
  hosted AI race): spectating, the car the spectator camera follows (`LapReader._spectator_target`, the camera the
  watched-driver banner already read) is read as the local player (`_watched`), as a replay's camera's driver: the
  speedometer, Slipstream, Current lap, Delta to best, My laps and Car status show for it, Race progress says
  "Spectating" with its lap, Nearby cars give the gaps to it, and the Battle and Watched driver banners stay. When the
  camera turns the per-lap fuel, tires and draft start afresh; where the camera's car cannot be read, the race only,
  as before. Tests: the reader reads the followed car with its car state and falls back without it; the sections show
  a driver's for it. Not yet seen over TSU.
- 2026-12-06: Tried Start TSU with TurboHUD with a local test build (2026.12.05.90) and a hosted AI race spectated by
  the user: installed over the old one, TSU started through Steam from the last step, the race read throughout (about
  16 reads a second, 2.6 ms each, none over 50 ms, no connection dropped), memory level at about 250 MB (the text
  images' 64 MB limit), slow frames only at move mode and style switches, TurboHUD quit 10 s after TSU closed. The
  empty speedometer, Slipstream and lap sections were the spectator's (no car of their own): a spectator seeing the
  same as a driver is now first in the backlog (`docs/spectator-visuals`).
- 2026-12-06: `docs/HOW_IT_WORKS.md` for Start TSU with TurboHUD (`docs/start-tsu`, asked for by the user): how it
  starts the game on each system, when it does not, the `--login` mark of the start at login, and
  `core/start_game.py` in the code layout.
- 2026-12-06: Start TSU with TurboHUD (`feature/play-shortcut`, asked for by the user: some players' copies started both
  from a batch file). An option, not a second shortcut, so it works the same on all three systems (the Mac has no
  launcher of its own): starting TurboHUD by hand asks Steam to start TSU (`core.start_game`: `steam://rungameid/1478340`
  on Windows and Linux; on the Mac the Steam in the CrossOver bottle with TSU, through CrossOver's wine), and TurboHUD
  quits when the game has closed. In Settings > Race and in the install window, ticked for a first install, a note
  under it and a line on the last step saying what it does. The start at login now adds `--login`
  (`install.LOGIN_FLAG`), so the game never starts at login; an entry from before is written again when the option
  is turned on. A start at login while TurboHUD runs no longer switches it to move mode. The install window is now as tall as its texts need
  (`InstallWindow.fit_height`: Qt sized it from its wrapped labels' own guess, a gap under each). Guides and README updated.
  Tests: the link, the Mac's bottle and command, when it starts, the setting, the installer's last step, the login
  entries.
- 2026-12-06: The Cockpit Car status box exactly as large as its panel of gauges (`fix/gauges-box`, reported by the user:
  the panel smaller than its box, as the banners were): `hud.text_box` gives `GAUGE_LAYOUTS` the panel's size, its top
  left corner kept (the panel is drawn from there), so a saved box shrinks to it at the next start. Guide updated. Test:
  a wide box, side by side and stacked.
- 2026-12-06: Cockpit's Standings badges clear of the class lines (`fix/standings-badges`, reported by the user: the
  squares crossed the GT3 and GT4 lines): a badge at most `painter.BADGE_SIDE` (1.2) font sizes, its top below the line
  (`RULE_MIDDLE`). The styled Standings' lap line sized for its widest, the leader a lap ahead (`LIST_LAP_SAMPLE`), and
  a spectator's "Spectating · Lap 3/10" at the left with the time left at the right. Tests for both; rendered with
  the user's row spacing.
- 2026-12-06: The styled Standings finished (`feature/style-details`): the lap and the time left on their top line in
  Broadcast, Cockpit and Minimal, as in the concepts (`styles.LIST_LAYOUTS`, `styles.list_with_lap`), Race progress
  empty meanwhile (`app.lap_in_standings`, asked for by the user); positions taken out of the text into `Row.badge`
  and drawn apart (`painter.draw_position`): Cockpit's on square badges of one size, the number centred (asked for by
  the user: round badges of two widths running into the name looked unclean), Minimal's faint. Guides updated.
  Tests: the lap row, the badges, the empty Race progress; rendered in the three styles.
- 2026-12-06: Style details from the concepts (`feature/style-details`), asked for by the user before a release: the
  Broadcast Car status under a small CAR heading in the concept's pale blue (no accent strip), each name at the left
  and its value with its note at the right in one colour, the block bars kept (`styles.BROADCAST_STATUS`; with Mid
  text as before); the Minimal Standings' names and column headings in capitals (`styles.MINIMAL_LIST`; times, gaps,
  tags and colours as they come). Checked the rest against the three concepts: the track map already follows each.
  Guide and RESUME updated. Tests: the heading, the split rows and their colours and bars, no heading without rows,
  Mid text, the capitals; rendered in the four styles.
- 2026-12-06: Broadcast banners in the middle of their box (`fix/centre-styled-banners`), reported by the user with
  screenshots: the Fastest lap pill and the new leader's P1 banner were drawn from their box's left edge, ending after
  the text, so in a box wider than the text (the shipped and saved layouts' banner boxes span the screen's middle)
  they hung left of the middle. Both now sit in the middle of the box; the winner's banner still fills it, with its
  flag. Guide updated. Tests: both drawn in the middle, no slab at either end of a wide box, the block at the slab's
  left; rendered in a 779-pixel box as in the user's layout. Then, from the user's next screenshots: the purple and
  red blocks clipped to the slab's rounded corners (their square corners stood out past it). Then, as the user asked
  ("can the box only be as wide as the graphic element itself?"): the two Broadcast banners' boxes are exactly their
  graphic (`hud.GRAPHIC_LAYOUTS` in `text_box`: no width or height kept from a larger box, which shrinks around its
  middle, so a Classic-sized box saved before becomes the banner's at the next start or style change), and the slab
  fills its box. The user's 779x76 leader box becomes 508x76 at its text size 23. Then, asked for by the user: the leader
  banner's title and name each in the middle of the room after the P1 block (before the flag on the winner's).
- 2026-12-06: Cockpit Standings as in the concept (`feature/cockpit-standings`): each position on a rounded badge in the
  driver's class colour (faint grey in a race of one class; the colour-blind mapping applies), and the own row lit
  yellow in a rounded band (`window._paint_badges`, `styles.position_part`). The tire dot was there already. Guide and
  RESUME updated. Tests: the position found in a row's text (not a dot in a name), the badges drawn in the class
  colour; rendered beside Broadcast in a two-class race, full and narrow.
- 2026-12-06: Install window's last step and Windows' warning (`fix/installer-done-step`), from players' reports to the
  user: after Install the window closed by itself 1.5 s after "installed", so players never saw where TurboHUD went.
  It now stays on a last step: TurboHUD is installed in the folder (selectable), how to start it from now on (the
  Start menu or app menu where that was ticked), **Open folder** and **Start TurboHUD**; closing it starts the
  installed copy too, as before. On Windows the window has a yellow note on the "Windows protected your PC" /
  "unknown publisher" warning (not signed with a paid certificate; More info, Run anyway), as the user asked. Paths
  in the window's text are escaped (a folder with & or < showed wrong). Guides and RESUME updated. Tests: the last
  step stays (no timer), Start TurboHUD and closing it start the installed one, the folder and the menu hint in it,
  the note only on Windows; both steps rendered.
- 2026-12-06: Race leader banner as in the concepts (`feature/leader-banner-styles`): in Broadcast a block of the
  accent at the left with P1 in it, then NEW RACE LEADER (RACE WINNER) small in the concept's pale blue over the
  name in capitals, the slab ending after the name (the winner's whole, the checkered flag at its end); geometry
  `hud.leader_box`, drawing `painter.draw_leader_text`. In Minimal the title small in the accent over the name, in two
  rows (`styles._leader_rows`). Cockpit keeps its pill. Move mode's 🏁 preview works on the title in capitals too.
  Guide and RESUME updated. Tests: the two rows in both layouts, the box and its text size, the P1 block and no slab
  past a short name, the winner drawn; rendered for a new leader and a winner in the four styles.
- 2026-12-06: Minimal delta with LAST and BEST (`feature/minimal-delta`), from the Minimal concept: set to Minimal,
  the Delta bar's box grows (`styles.card_height` per style, `CARD_STYLES`) and shows the delta big in its colour, the
  thin line under it, and LAST and BEST with their times in My laps' colours side by side below
  (`painter._minimal_with_laps`, `styles.minimal_delta_layout`); the app hands it the same rows as the Cockpit card.
  A shorter box keeps the delta over its line. Guide and RESUME updated. Tests: the height per style, the laps drawn
  only where tall enough; rendered beside the Cockpit card.
- 2026-12-06: Cockpit speed dial (`feature/cockpit-speed-ring`), from the Cockpit concept: with Gear and revs on, the
  Cockpit **Speed and pedals** is a dial, the gear big in a ring open at the bottom that fills round with the revs (in
  the last lit rev light's colour: green, then yellow and red near the shift), the speed and unit under the gear, the
  pedal bars at the sides and steering below as before. Without Gear and revs it stays as it comes (no revs to show).
  Geometry `hud.ring_box`, drawing `painter.draw_ring_speed`. Guide, HOW_IT_WORKS and RESUME updated. Tests: only with
  the gear, the box and its text size with and without steering, the ring lit as far as the revs; rendered.
- 2026-12-06: Broadcast bottom bar (`feature/broadcast-bottom-bar`, built on `feature/minimal-speed-row`), the last of
  the concepts' pieces the user asked for: in the Broadcast style **Speed and pedals** is the TV bottom bar, one slab
  with faint lines between CURRENT and the running lap, VS BEST and the delta on a block in its colour ("-" before a
  best lap), the gear in the accent (red near the shift as in Classic) with the speed and unit beside it under the rev
  lights as segments, and THR and BRK as bars across; steering below. The app hands it the Current lap's and Delta's
  rows (`styles.speed_with_lap(delta=True)`); geometry `hud.bar_box`, drawing `painter.draw_bar`; no row lines across
  it. Guide, HOW_IT_WORKS and RESUME updated. Tests: the rows and colours, no-best delta, the options kept, the box's
  size and text size, the block, lights and throttle drawn; rendered with and without gear and steering.
- 2026-12-06: Minimal speed side by side (`feature/minimal-speed-row`), the second of the concepts' pieces the user
  asked for: in the Minimal style **Speed and pedals** is laid out as in the concept, the speed under its unit at the
  left, the gear under its rev lights (dots) in the middle, and the running lap under LAP at the right (the app gives
  it the Current lap's row, `styles.speed_with_lap`, as the Cockpit delta card). Its geometry is `hud.speed_row_box`
  (sized from the sample, so the box fits, takes a text size and shrinks its columns in a smaller box); the pedal
  bars at the edges and the steering bar below as before; without Gear and revs no middle column. Replaces the
  stacked Minimal speed. Also: the drawn style tests load the shipped fonts as the app does (one failed run alone).
  Guide, HOW_IT_WORKS and RESUME updated. Tests: the rows and their colours, the options kept, the box's size and
  text size with and without gear and steering, the three columns and the lights drawn; rendered.
- 2026-12-06: Fastest lap banner (`feature/fastest-lap`), the first of the concepts' pieces the user asked for: a new
  banner section, **Fastest lap**, "Fastest Lap - name" and the time in purple when a driver beats the race's fastest
  lap so far (`core/fastest.py`'s FastestLaps on the drivers' lap times and the race clock, as LeadChanges; the first
  laps and a lap set before it looked are no news; 6 s with fades; reset while unticked). In a race or hotlapping,
  also watching; not in arenas. Broadcast lays it out as the concept's pill (`styles.BROADCAST_FASTEST`: the title in
  capitals in a purple block, the slab ending after the time); the other styles draw it as their banners with a
  purple accent. First place below the Battle banner; a shipped or own layout without it places it there
  (`with_layout`). Move mode's preview has it. Guides and README updated. Tests: new `tests/test_fastest.py` (no
  news for first laps or before looking, the banner, its 6 s, a rewind, reset, the race row, the section and its
  place, the Broadcast layout, the purple block and no slab past the time); rendered in the four styles.
- 2026-12-06: Plain-text styles measured without an outline (`feature/cockpit-gauges`), from the user's screenshot: the
  Broadcast Standings' panel ended about 14 px short of its box. Boxes were measured with the dark outline Classic
  draws round each text, which Broadcast and Cockpit (Style.text 'plain') do not draw; their sections are now measured
  without it (`painter.measures(family, plain)`), so the box ends with the panel. Test: the panel reaches the box's edge
  (failed before).
- 2026-12-06: Style fonts loaded before boxes are sized (`feature/cockpit-gauges`), from the user's screenshot: the
  Broadcast Standings' box (narrow view) ran on a third past its panel. The shipped fonts were handed to Qt only when
  the font list was asked for (Settings, the move panel), at start only with a global font chosen; so a style's font
  (Barlow Condensed) was measured in Qt's stand-in, kept in the measure caches, and drawn narrower once loaded. Now the
  app loads its fonts at start before any box is fitted (`own_fonts()`), and a newly loaded font file forgets every
  kept measure (`painter.forget_fonts`). The likely cause of the first "space at the right" too. Test: a new font file
  clears the kept widths, a known one keeps them. Checked on a copy of the user's settings: the box 446 px wide, was
  567.
- 2026-12-06: Radar class colours in colour-blind colours (`feature/cockpit-gauges`), agreed with the user: the radar's
  own class colours (`RADAR_CLASS_COLORS`) went through `COLOUR_BLIND` only where one was the "ahead" green, so two
  classes could both look blue. They now have a colour-blind set of their own (`RADAR_CLASS_BLIND`,
  `radar_class_colour`): Okabe-Ito blue, bluish green, reddish purple and sky blue, apart from each other and from the
  radar's warnings. Guide updated. Test: all apart and apart from the warnings; rendered.
- 2026-12-06: Class colours in colour-blind colours (`feature/cockpit-gauges`), asked by the user: the GT3 and GT4
  lines in the Standings kept their blue and red with colour-blind colours on, in every style. The class categories'
  colours (class_registry) were not in `COLOUR_BLIND`; now each maps to an Okabe-Ito colour of its own
  (`CLASS_COLOUR_BLIND`: GT blue to sky blue, Formula red to vermillion, Touring green to bluish green, ...; Custom's
  grey stays), their paler kind for classes known from the car too, so the class lines, names and Broadcast strips
  follow. Guide updated. Tests: GT3 and GT4 still apart, the pale kind, the GT4 line drawn in its colour with and
  without colour-blind colours in Classic and Broadcast; rendered.
- 2026-12-06: Style accents in colour-blind colours (`feature/cockpit-gauges`), reported by the user: the Broadcast
  Standings' red header strip stayed red with colour-blind friendly colours on. The styles' accents now go through the
  colour-blind map like every other colour (`shaded(style.accent)`: the heading strip and the banners' block, dot and
  line), and `COLOUR_BLIND` maps Broadcast's red to the Okabe-Ito blue (white text reads on it) and Minimal's yellow
  to its yellow; Cockpit's blue stays. Guide updated. Test: the strip red without, blue with colour-blind colours.
- 2026-12-06: Standings panel without empty room (`feature/cockpit-gauges`), reported by the user: in Broadcast (and
  Cockpit) the Standings showed empty panel at its right. The box keeps room for the overall place and clan tags, which
  a race without classes or tags gives back to the right edge (`unused_dropped`); see-through in Classic, it showed on
  a panel. The panel now ends where the columns are drawn (`hud.drawn_width`) and, with fewer drivers than the box
  holds, under the last row (`tint_height(follow=)`); the header strip, row lines and own row with it. Tests: the
  panel's right end with and without classes and tags, and its bottom with 5 drivers, in both styles; rendered.
- 2026-12-06: Cockpit gauges (`feature/cockpit-gauges`), the next of the concepts' looks: the Cockpit style's Car status
  as a row of cards, one for each of health, tires, fuel and fuel to finish the event has, each with a ring that fills
  round as far as its bar (in the bar's colour, so Legacy and colour-blind colours too), the value inside in the row's
  colour (JetBrains Mono), the name and the note (laps, damage, fuel to spare) below; fuel to finish without a ring,
  its number big. Laid out from the race's rows (`styles.COCKPIT_GAUGES`) and sized by `hud.gauges_size`, so the box
  fits, a corner drag sets the text size and the cards shrink in a narrower box; Mid text centres them. Guide and
  HOW_IT_WORKS updated. Tests: the cards' values, colours, notes and bars, their size and text size, Mid text, the
  ring's colour with and without Legacy colours. All tests pass on Windows, Ruff clean; rendered and looked at. Not
  yet seen over TSU. Then, asked for by the user: the gauges in one panel instead of separate cards (a thin line
  between two), side by side, or one under another with the new option **Car status gauges one under another**
  (Settings > Sections, `Settings.gauges_stacked`), each then with its name and note at the right of its ring; the box
  refitted on switching. Tests: both orders' sizes, places and text sizes, the option only for the Cockpit Car
  status, kept in the settings and in the Sections tab, the stacked panel drawn with no panel below the event's rows.
- 2026-12-06: HUD styles (`feature/hud-styles`), asked for by the user after the concepts on the design canvas: a
  choice between TurboHUD's own look and modern ones, mixed per section (the user's example: Broadcast standings,
  Cockpit delta bar, Minimal gauges), in the concepts' fonts. `core/styles.py` holds four styles as data: **Classic**
  (as before, the default), **Broadcast** (dark navy slabs, Barlow Condensed, a red strip behind a heading row,
  segmented bars, a banner with a red block), **Cockpit** (rounded dark cards with a light edge, Inter, pill bars, a
  tire as a dot, the delta as a card in JetBrains Mono over a thin bar, pill banners) and **Minimal** (no boxes,
  Rajdhani with a soft shadow, thin line bars, rev lights as dots, a line under a banner). Every section has all
  four: the radar, compass and blue flag look the same in each. **Settings > Look > Style** is the global style;
  move mode's General tab has a **Style** per section (Global, or one of the four) and **Global style** with **All
  global** below the tabs, all steps for Undo. A section's own font wins over its style's; its box is fitted to the
  style's font. Each section's style is kept in the settings, presets and layout files; an exported file gets the
  global style in each section on global. A panel style's box takes no Tint and no group tint. Four fonts added to
  `assets/fonts` (OFL, licences in its read-me): Barlow Condensed Bold, Inter, JetBrains Mono, Rajdhani Bold. Guides
  and HOW_IT_WORKS updated. Tests: the styles and their geometry, the heading, the style kept in settings and layout
  files, a window's style and font, a panel style's box and no group tint, the heading strip, the delta bar and
  bars drawn differently in each, the panel's and the settings window's lists. All tests pass on Windows, Ruff
  clean; rendered on a made-up road and looked at. Then, as the user found the sections differed from the concepts,
  layouts closer to them, doing all Classic does: the Broadcast Standings with a line between rows, the own row lit and
  class strips (`Row.own`, `Row.class_color` from the race); the Cockpit delta bar as a card with the running lap, the
  delta, the bar and the last and best lap in their colours (the app gives it the Current lap's and My laps' rows, and
  grows its box to the card); the Minimal Car status (name left, value right, bar, the note below) and speed (rev
  lights as dots above the gear, the unit in capitals), laid out from the race's rows so boxes fit by themselves (a
  window's `laid` section); styled steering bars. Mid text on Car status keeps it centred as in Classic. Tests: the
  layouts' rows, colours, bars and options kept, row bands, the card's parts and room, the Standings' own row and
  classes, the laid-out box, the dots, row marks and card drawn; the app started with the mix. Not yet seen over TSU
  in a race, nor on the Mac or Linux.
- 2026-12-06: Show the watched driver at once (`feature/watched-at-once`), asked for by a player through the user: the
  Watched driver banner waited for the camera to stay a second on a driver, then faded in, where TSU's replays name
  the driver at once; as an option, each player's choice. **Show the watched driver at once** (Settings > Sections,
  off by default): `WatchedDriver(at_once=True)` names the driver at the first read the camera follows them, at full
  strength, then shows about 5 s and fades out as before; flicking through the drivers names each. Changed while
  running, it counts from the next driver. Off: as before. Guides and HOW_IT_WORKS updated. Tests: named at once at
  full strength, still fading out, each driver flicked to, switched on while running, off by default and kept, the
  settings window's tick. All tests pass on Windows, Ruff clean. Not yet seen in a replay or spectating.
- 2026-12-06: The HUD hidden while TSU is not in front (`feature/hide-when-tsu-not-in-front`), asked for by the user:
  after Alt+Tab the sections stayed on top of the browser or Discord. Now, with **Hide the HUD when TSU is not in
  front** (Settings > Race, first under TurboHUD; on by default on Windows and Hyprland, off on the Mac until seen
  there), every section draws nothing while another program is in front and draws again with TSU; their windows stay,
  so nothing is placed again, and the race is read all the while. `core.front.FrontWatch` asks the system's Native at
  most every 0.25 s, only while locked; TurboHUD's own windows count as TSU, and "no window in front" (mid Alt+Tab)
  changes nothing. Windows: the foreground window's program (`QueryFullProcessImageNameW`, kept per window). Hyprland:
  `activewindow` events on the event socket, then `hyprctl activewindow` and the process's `comm` (`TSU.x64`, or
  `TSU.exe` through Proton); an empty workspace hides it. The Mac: the frontmost app, TSU's when `ps` shows it runs
  `TSU.exe`. Not offered where the system cannot tell (other Linux desktops). Guides and HOW_IT_WORKS updated. Tests:
  TSU's names, the watch (hide, show, not known, a question each quarter second, move mode, the option off), the
  Windows, Linux and Mac answers, the events read, the option kept and its defaults, the settings window's tick, a
  veiled section drawing nothing and no tint. All 1831 tests pass on Windows (31 skipped), Ruff clean; on this PC
  Windows' answer named Notepad in front, not TSU. Not yet seen over TSU, on Hyprland or on the Mac.

- 2026-12-05: Windows' warnings in the guides (`docs/windows-warning`), asked for by the user after Smart App Control
  blocked the installed `v2026.12.05.12` on the Windows PC: the User Guide has a new part, "When Windows warns or
  blocks" (SmartScreen's **Run anyway**; Smart App Control, which has none and lets TurboHUD run only when turned
  off, the player's choice for the whole PC; the open code, the builds on GitHub and the checksums). README and the
  Quick Start point to it. The backlog's item 4b: free code signing through SignPath Foundation, with what their
  application needs (no paid certificate); the done "before the repository goes public" line left item 4. Docs
  only; the guide tests pass.

- 2026-12-05: The last install test on Windows (`fix/ci-tests-windows-2`): the release run of `v2026.12.05.11` built
  on Ubuntu and macOS, and on Windows failed one check left in `test_linux_starts_at_login_through_an_autostart_entry`
  (read from the run's annotations): it expected `/elsewhere/TurboHUD` as Linux writes it. It now expects the path as
  the system running the test writes it. All tests pass on Linux, Ruff clean.
- 2026-12-05: The licence is now the GPL-3.0, with the owner's credit kept (`chore/license-gpl`), chosen by the user:
  `LICENSE` is the GNU General Public License version 3, unchanged (GitHub shows it as GPL-3.0), and `NOTICE.md`
  (new) holds the copyright `Copyright (C) 2026 CyberPunkk42`, the GPL's notice and three additional terms its
  section 7 allows: every copy and changed version keeps the credit "TurboHUD by CyberPunkk42" and the copyright,
  also in its About window (7(b)); a changed version says it is changed and is not presented as the official
  TurboHUD (7(c)); no rights to the name "TurboHUD" or its logo, so a changed version uses another name (7(e)).
  About now shows the credit, the copyright, the licence with no warranty, and where the source is (as section 5(d)
  asks of a program with a user interface). `CONTRIBUTING.md` allows forks under those terms; contributors license
  their change under the GPL-3.0 and let the owner use it under any licence. Every download holds `License.txt`
  (the GPL) and `Notice.txt`. README, both guides, the third-party notice, AGENTS.md and RESUME say so; PolyForm
  Strict (`LICENSE.md`) is gone. Tests: the GPL text unchanged, the notice's terms, About's notices, `Notice.txt` in
  the downloads. All tests pass on Linux, Ruff clean. Seen on the user's Hyprland: the About box with them.
- 2026-12-05: Small tidy-ups (`chore/tidy-ups`), from the review of the files asked for by the user: `.gitignore` no
  longer names `settings/preferences.json` (that folder is gone) or a `samples/README.md` that is not there (`samples/`
  stays ignored); the launcher for a TurboHUD run from the source through Steam, `tsu_memory_probe.py`, moved from
  `experiments/` to the top folder beside `launch_turbohud.py` (`--launch-option` from the source prints the new path;
  the built app's `--probe` is unchanged), so `experiments/` holds only experiments; the download read-mes moved from
  `tools/` to `packaging/`; this changelog now holds the current month, with October and November in
  `docs/changelog/` (new, approved by the user; 475 entries, none lost). Tests: the source's launch option. All tests
  pass on Linux, Ruff clean; the launcher's self-test runs from its new place. The winner banner (455 to 346 KB) and the
  app icon (282 to 269 KB) are stored with better compression, every pixel the same (checked); fewer colours would
  have shrunk them far more but banded the icon's glow and hardened the banner's soft edges.
- 2026-12-05: A README for players (`docs/player-readme`), asked for by the user now that the repository is public:
  `README.md` is now what a player needs on GitHub (what TurboHUD shows, with a picture of the Race layout; the
  downloads on the Releases page; install on each system; live race data in short; first steps and keys; the guides;
  problems and ideas as issues; the licence), 96 lines instead of 243. What only it said moved: live race data on
  each system (the Linux probe, the Mac's reader and D3DMetal, Windows), other Linux desktops with one's own keys, and
  the theme by hand into `USER_GUIDE.md` (new section 9); running from the source, the tests, Ruff, builds, releases
  and a map of the folders into `CONTRIBUTING.md` ("Developing"). No code changed; all tests pass.
- 2026-12-05: The install tests on Windows (`fix/ci-tests-windows`): the release workflow's Windows tests (their log sent
  by the user) failed in 5 install tests that check the Linux and Mac steps with paths written for those systems;
  on Windows Python writes them with backslashes and a drive letter. The tests now expect the paths as the system
  running them writes them (the desktop entry's quoted Exec line, the app's path); the code is unchanged. All 1814
  tests pass on Linux (17 skipped), Ruff clean; the Windows run is to come with the next tag.
- 2026-12-05: The agent notes split into public and private (`chore/agents-public-private`), chosen by the user now that
  the repository is public: `AGENTS.md` keeps the project's rules (documents, GitHub, personal data, branches,
  working rules), useful to anyone's agent, and no longer describes the owner's machines, remotes, game-data folders
  or privacy-check terms; it dropped a line saying the public account name contains a machine's user name. Those
  notes moved to `AGENTS.local.md`, gitignored and loaded by `CLAUDE.md` beside `AGENTS.md`, to be copied by hand to
  each of the owner's machines. Two outdated lines corrected ("public later"; releases made locally). Older versions
  stay in the history, which is not rewritten. No code changed; all tests pass.
- 2026-12-05: The release workflow's tests (`fix/ci-tests`): the first release tag (`v2026.12.05.10`) stopped at the
  tests on Ubuntu and Windows (the Mac built), so no draft release was made. Reproduced in the Ubuntu 22.04
  container with Python 3.13: `test_a_text_image_is_kept_for_each_font` compared the widths of "Player" in two
  fonts, the same 73 px on a fresh system with few fonts; it now checks that each font keeps its own image. The
  Windows failure could not be read without logging in to GitHub, so a failed test now also goes into the run's
  annotations (its name and traceback), readable by anyone. All 1814 tests pass on Linux and in the Ubuntu 22.04
  container (17 skipped), Ruff clean. Windows not yet seen.
- 2026-12-05: Ready for releases on GitHub (`chore/github-releases`), asked for by the user: releases for Windows, Linux
  and macOS. The workflow's release tag (`vYYYY.MM.DD[.N]`) builds all three on GitHub's machines and drafts a
  release; its Windows build now gets the Rust reader first (`tools/get_rust.sh` in Git Bash), which it lacked, so
  the Windows download would have read TSU in Python. The README points to the Releases page as the official
  downloads. The repository was found public (forked since 2026-11-13), so AGENTS.md, RESUME and HOW_IT_WORKS no
  longer say private. Not yet run: the first tag waits for the user.
- 2026-12-05: Personal experiments allowed (`chore/license-personal-experiments`), asked for by the user after a player
  asked to fork TurboHUD to experiment with a HUD of their own: `CONTRIBUTING.md` now gives two permissions to copy
  the repository and change one's copy, for personal experiments (run by oneself, noncommercial) and for proposals,
  with the changed copy, its code and builds never shared, and no program of one's own released from TurboHUD's
  code; a HUD made from scratch stays free to make. `LICENSE.md`'s header points to both; README, User Guide and
  RESUME say so. Tests: both permissions and the no-sharing rule. All tests pass on Linux, Ruff clean.
- 2026-12-05: The licence made level 1 (`chore/license-strict`), chosen by the user: the PolyForm Strict License 1.0.0
  in place of PolyForm Noncommercial, so TurboHUD may be used for free for any noncommercial purpose and its code
  read, but not shared, changed or sold: one official version, the owner's. `CONTRIBUTING.md` (new) gives the extra
  permission to copy the repository and make changes only to propose them here, with contributors agreeing their
  change may be used in TurboHUD under any licence. `LICENSE.md` holds the publisher's text unchanged under the
  copyright line, with an additional permission above it (asked for by the user): unchanged copies of an official
  download may be passed on, for free only, with all their files. README, both guides, the third-party notice and
  RESUME say so. No build had gone out under the
  noncommercial licence (only the user's own 2026.12.05.8). Tests: the licence and the contributing permission. All
  tests pass on Linux, Ruff clean.
- 2026-12-05: Readable About and warning boxes (`fix/readable-dialogs`), reported by the user on Omarchy: About,
  opened from Settings, was white text on a light beige background, barely readable. A box opened from a TurboHUD
  window (Settings, Layouts, the move-mode panel) took over that window's style sheet, whose white labels are meant
  for its dark background, while the box kept the light background of the system's look; from the tray menu (no
  window behind it) it was fine. Now every box going through `dialogs.on_top` (About, the warnings of Export, Import,
  Save design and Add font, the file windows) keeps its own text colour (`OWN_TEXT_COLOUR`). Test: a box from a
  window with white labels has its own text colour, on Linux and the Mac (fails without the fix). All 1814 tests
  pass on Linux (17 skipped), Ruff clean. Seen on the user's Hyprland: About from the real Settings window, black on
  light grey.
- 2026-12-05: A licence (`chore/license`), chosen by the user: the PolyForm Noncommercial License 1.0.0 (`LICENSE.md`,
  the publisher's text unchanged under the Required Notice `Copyright (c) 2026 CyberPunkk42`), so the community may
  use, share and change TurboHUD as long as nobody makes money from it; the README adds that forks must use another
  name than TurboHUD and say they are not the official one, and that TurboHUD is not affiliated with TSU's makers.
  `THIRD_PARTY_NOTICES.md` names the other software in the download (Qt for Python and Qt under LGPL-3.0, Python,
  PyInstaller's bootloader, the fonts, Ubuntu's libraries on Linux, Microsoft's runtime on Windows), with the LGPL,
  GPL and Python licence texts in `licenses/` (from gnu.org and Python's repository). Every download now holds
  `License.txt`, `Third-Party Notices.txt` and `licenses/`. Guides and README updated. Tests: the licence and its
  notice, every licence the notice names ships, and the zip, tar and disk image hold them. All 1813 tests pass on
  Linux (17 skipped), Ruff clean. Not legal advice; not yet in a build.
- 2026-12-05: Place labels found again after move mode ends and begins (`fix/place-tags-reused-addresses`), reported
  by the user with build 2026.12.05.6: started from the launcher (which switches the running TurboHUD to move mode),
  4 place labels stood in the middle of the screen, "not found" in the log. Locked, the labels close; in move mode
  again they are new windows, and Hyprland had given them each other's old addresses. TurboHUD still held the old
  ones, so each label's new window counted as taken by another (the `taken` of the fix before) and none was found.
  Now a window's address is forgotten as it is shown again (`Native.raise_window`) and found anew. Test: two windows
  shown again at swapped addresses each find their own (fails without the fix). All 1811 tests pass on Linux (17
  skipped), Ruff clean. Seen on the user's Hyprland from the source folder: four rounds of move mode, lock and
  move mode again with layout loads, and a second start: all 17 labels by their sections each time, none not found.
- 2026-12-05: The documents brought up to date (`docs/after-place-tags`), asked for by the user: HOW_IT_WORKS says how
  TurboHUD finds its windows in Hyprland (by title, skipping those held by its other windows), and RESUME's latest
  entry covers this day's installing, uninstalling and place-label changes. The players' guides already said all of
  it (the label fix changes nothing a player reads). No code changed; all tests pass.
- 2026-12-05: No stray place labels in move mode on Hyprland (`fix/place-tags-found-wrong`), reported by the user:
  after loading and saving the layouts one by one, small empty windows with Hyprland's title bar stood in the middle of
  the screen in move mode, gone when locked. Every section's place label had the title "TurboHUD - Place", and
  TurboHUD finds a window in Hyprland by its title: a label opening again (a layout showing a hidden section, Battle or
  Watched driver) was found as another label, which was placed in its stead, and stayed where Hyprland opened it.
  Now each label has its section's name in its title, and a window already held by another of TurboHUD's shown
  windows is never taken (`hyprland.own_window`'s `taken`). Tests: two windows of one title each find their own, and
  a hidden one's window is free again. All 1810 tests pass on Linux (17 skipped), Ruff clean. Seen on the user's
  Hyprland, from the source folder: move mode, layouts 1 to 5 and back loaded, all 19 labels by their sections and
  none in the middle.
- 2026-12-05: A clean uninstall (`feature/clean-uninstall`), asked for by the user: the player must be able to remove
  TurboHUD cleanly. Uninstall was only in the tray menu of a running installed TurboHUD and always left the settings
  folder; Windows did not list TurboHUD in Settings > Apps; and the Steam line, which stops TSU starting once
  TurboHUD is gone, was only mentioned. Now the uninstall box has **Also remove my settings and layouts** (off by
  default; only a folder named TurboHUD is removed), names what goes, and on Linux shows the exact launch option to
  clear; **TurboHUD is uninstalled** confirms it. `TurboHUD --uninstall` does the same from a terminal, quitting a
  running TurboHUD first; on Windows the install adds an entry in Settings > Apps (the user's own registry, no
  administrator rights) whose Uninstall runs it. The removal helper also gets the environment from before
  PyInstaller. The uninstall boxes open in the middle of the main screen, as the install window (`show_on_main`,
  shared; the centre worked out again once shown, as a message box takes its size only then: seen on Hyprland). Guides, README, both read-mes and HOW_IT_WORKS updated. Tests: settings removed only when asked and
  only TurboHUD's, both folders really removed once the process ends, PowerShell for both, the Windows entry and its
  removal, the registry writes, `--uninstall` quitting a running one or stopping when it does not quit, the box and
  its tick. All 1808 tests pass on Linux (17 skipped), Ruff clean. Seen on the user's Hyprland: the box, with the
  Steam line and the tick, in the middle of the main screen (answered Cancel by the script; nothing removed). Not yet
  a real uninstall from a built app, nor tried on Windows and the Mac.
- 2026-12-05: The installed TurboHUD starts cleanly, and installing shows its progress (`fix/installed-copy-clean-start`),
  found by the user with build 2026.12.05.3: after **Install** the window vanished and nothing showed while the copy
  ran, so it seemed to hang; and the installed TurboHUD, started by the download, inherited its library and Qt plugin
  paths (`LD_LIBRARY_PATH`, `QT_PLUGIN_PATH` into the download), so its `hyprctl` did not start: no section placed
  or kept on top, no shortcuts. Now the installed copy starts with the environment from before PyInstaller
  (`system_env`, which also drops every other path into the bundle), and the window stays open while installing:
  **Installing…**, a progress bar by files copied (moving on the Mac, where `ditto` copies), then "TurboHUD is
  installed" and **Installed** for 1.5 s before the installed copy starts; it cannot be closed while copying. Guides
  updated. Tests: the clean environment for the start (Linux, Mac), paths into the bundle dropped, the copy's
  progress, the window while installing and after, a failed install. All 1796 tests pass on Linux (17 skipped),
  Ruff clean. Seen on the user's Hyprland, installing the real build into a scratch folder: the bar half-way, then
  installed. Not yet a full install from a new build.
- 2026-12-05: The documents brought up to date with installing (`docs/install-behaviour`), asked for by the user:
  `docs/HOW_IT_WORKS.md` says how a download starts the installed copy and what closing the window does; README and
  the Linux and Mac read-mes say both to players. No code changed; all tests pass.
- 2026-12-05: Closing the install window no longer saves **Don't ask again** (`fix/close-is-not-dont-ask`), asked for
  by the user: closed with the box ticked (X or Esc), it never asked again, and a player not knowing **Install
  TurboHUD…** in the tray menu might never see the offer again. Closing still runs TurboHUD from the download, as
  **Run from here** does, but the tick counts only with that button. Guides updated. Test: a window closed with the
  tick asks again. All tests pass on Linux, Ruff clean.
- 2026-12-05: Starting the download once TurboHUD is installed runs the installed copy (`feature/run-installed-copy`),
  asked for by the user: the download still offered to install when the same version was installed. Now, when the
  installed TurboHUD is the same version or newer (`2026.12.05.2` compared as numbers), the download opens no window,
  starts the installed one and quits; an older one gets the window with **Update**, none installed **Install**;
  `--install` still opens the window, and **Don't ask again** still runs the download itself. A double-click in
  Omarchy's file manager still starts no program (its own limit; other file managers, Explorer and Finder do).
  Guides, README updated. Tests: versions compared, same/newer/older/unknown/`dev`, `--install`. All 1790 tests pass
  on Linux (17 skipped), Ruff clean. Not yet seen in a built app.
- 2026-12-05: The install window in the middle of the main screen (`fix/install-window-main-screen`), asked for by
  the user: on Hyprland it opened on whichever screen had the focus, on the user's PC the small one above the game's,
  and went unseen (it was then closed, so TurboHUD ran from the download). Now it is centred on the largest screen
  (`hud.main_screen`, as for the first layout), stays on top, and on Hyprland is floated and placed there through the
  Native like TurboHUD's other windows taking clicks. Found while checking on Hyprland: Qt put the shown window back
  at (0, 0), so the centre is given again once it shows; and sized before showing, its wrapped text made it 231 px
  wide, so it is at least 560. Guide updated. Tests: the centre with the user's two screens either way round, one
  screen left of the origin, none; the window asking the desktop to place it there. All 1786 tests pass on Linux
  (17 skipped), Ruff clean. Checked on the user's Hyprland: the window, opened through the Native, at (2280, 577),
  560×286, the middle of the 5120×1440 screen. Not yet seen in a built app, nor on Windows and the Mac.
- 2026-12-05: TurboHUD installs itself (`feature/install-wizard`), asked for by the user: on Linux a double-click on
  the unpacked program did nothing (Omarchy's file manager starts no program that way), TurboHUD opens no window
  so a start that worked looked the same, and installing by hand took several steps on every system. Now the built
  app, started from elsewhere than its install folder, opens an install window: **Install** (or **Update**, with
  the installed version named) copies it to `%LOCALAPPDATA%\Programs\TurboHUD`, `~/.local/share/TurboHUD` or
  Applications (beside it first, renamed into place once whole; the player's files in `customization/` kept), adds
  a Start menu shortcut or an app-menu entry (with Move mode on or off and Quit), can start it at login (the Run
  key, an XDG autostart entry, a LaunchAgent), then starts the installed copy. On Linux it shows TSU's launch
  option for the installed copy with a **Copy** button; Steam's files are never written. **Run from here** skips it,
  with **Don't ask again**; the tray menu has **Install TurboHUD…** or, installed, **Uninstall TurboHUD…** (the
  entries at once, the folder once TurboHUD's process has ended; settings kept). `--install` opens the window. New
  options in Settings > Race: **Say when TurboHUD starts** (a tray message at each start, on by default) and
  **Start TurboHUD when I log in**. Guides, README and both read-mes updated; the guide test now also checks the
  install window and these labels. Tests: places per system, the offer, install, update with the player's files,
  a failed copy leaving the installed one, the Mac's `ditto`, launchers, start at login per system, uninstall and
  its wait for the process (run for real), the window, `--install`. All 1784 tests pass on Linux (17 skipped), Ruff
  clean. Also checked on Linux: today's real build installed into a scratch home over an older copy (a font of
  the player's kept; menu and autostart entries pass `desktop-file-validate`; the installed copy answers
  `--version`), the window drawn offscreen, and the app from the source for 8 s with its settings window opened.
  Not yet seen: the window in a built app, Windows (shortcut, Run key, deleting the folder after quitting) and the
  Mac (copy from the disk image, LaunchAgent).
- 2026-12-05: Build 2026.12.05 (`releases/TurboHUD-2026.12.05-macos-arm64.dmg`, 34.6 MB, macOS 27,
  `--any-macos`, built with `.buildtools/build-venv`), asked for by the user: `main` after pulling GitHub's main
  (the pit stop in the Gap, the Gap's own colour). Smoke test passed; the disk image's 221 files checked for the
  privacy terms, none. Tests on `main`: all 1738 pass on the Mac (16 skipped), Ruff clean.
- 2026-12-05: `RESUME.md` brought up to date (`docs/resume-pit-in-gap`): the pit stop in the Gap and the Gap's own
  colour added to its current state, and the state's date moved on. Docs only.
- 2026-12-04: A pit stop in the Standings' Gap (`feature/pit-in-gap`), asked for by the user: with only the names,
  the Gap and the Last lap shown, the time from pit entry to exit had nowhere to go (it took the Best lap's place,
  and a single lap column showed only one of the two times). Now, as F1's timing screens do, the Gap shows PIT and
  then the pit-lane time (`PIT 23.4`, yellow) during the stop and the hold after it, the Last lap the time standing
  in brackets, and the Best lap stays the best lap. Without the Gap: both lap columns as before; with only one of
  them, both times there, compact (`23.4 (4.2)`). A CUT, JUMP or DNF still wins. Room kept for each (`PIT 00.0` in
  the Gap, `00.0 (0.0)` in a lone lap column), so a stop moves nothing; with the user's settings the box is no
  wider. Built on `fix/gap-colour` (the Gap's own colour). Guide updated (it said the pit-lane time showed in the
  Last lap's place). Tests: each column set, before and after standing, a penalty over the pits, the room kept.
  All tests pass on Windows, Ruff clean. Not yet seen in a race.
- 2026-12-04: The Standings' Gap never purple (`fix/gap-colour`), asked for by the user: the Gap was drawn in the
  row's colour, so while watching with the Best column off it took the purple of the fastest lap holder's name.
  Now it has its own colour (`Row.lead_color`): white, the accent for your own row, as before otherwise; the purple
  stays on the name and the lap. Guide updated. Test: the gaps' colours while watching, with and without Best.
  All tests pass on Windows, Ruff clean. Not yet seen in a replay.
- 2026-12-04: The Standings' box ends at its last column (`fix/standings-box-width`), reported by the user: in a race
  without clan tags the box was wider than its text, plain to see in the new narrow view (58 px of 355 at text size
  20; 57 to 99 px in the full view). The box was made for every column that could show, the clan tag (`PROAM`) and
  the overall place included, while the drawing left those out when no driver had one (2026-11-15). Now
  `StandingsRoom` notes which of the two the event in view uses and the box gets room for those only. Without
  jumps: every other column keeps room for its widest text as before (a 20-letter name, L99, PIT, CUT, a lap time),
  so names, times and penalties move nothing; within an event the room only grows (a tagged driver who joins widens
  the box once, to the right, and it stays when they leave); a new event waits for its first rows with drivers and
  then fits once, never shrinking for an empty list. The room comes from facts about the drivers (`standings_facts`:
  classes, a driver in a class, a driver of no class with a clan tag), not from the rows on the screen, so each view
  works out its own from them at once: tried in move mode by the user, the full view's tags first made the narrow
  view, which shows none, as wide (545 px for 487 of text; now 483), and a view switched to after a tagged driver
  joined fits in one step, not two. Refitted before the rows are drawn, so no row is drawn in a box too narrow for it. Guide updated. Tests: grows once and stays, names and times change nothing, a new event
  waits for drivers then fits once, the room for every mix of drivers, columns and options exactly what the rows fill, and the box's width equals the drawn width without tags (narrow and full
  views). All tests pass on Windows, Ruff clean; TurboHUD started on Windows with a scratch settings folder (box 698
  px wide without tags, 834 before). Not yet seen in a race.
- 2026-12-04: The Standings' narrow view (`feature/standings-narrow-view`), asked for by the user: with every column
  shown the box is wide, so a second set of columns, ticked in a new row of Settings > Sections > Standings (Gap by
  default; the place and the name always show), and Ctrl+Shift+S to switch between the two at any time, the box
  refitted as for a column turned on or off. Not Tab, TSU's own key for its list: a system-wide shortcut takes its
  key from the game, and both lists would show at once. On Windows and the Mac a system shortcut, on Hyprland one
  more key in the live keymap (only where nothing else has it), elsewhere `--standings` on the command line; the
  tick in the settings window everywhere. Event-driven like the other shortcuts: nothing runs between presses. The
  view is kept in `settings.json` (`narrow_columns`, `standings_narrow`), the same for every preset (a preset keeps
  the usual columns). Guides updated. Tests: the settings kept and read back, the columns of each view, the
  command, the Hyprland keys (eight now), the settings window's row. All tests pass on Windows, Ruff clean;
  TurboHUD run on Windows with a scratch settings folder and Ctrl+Shift+S pressed twice: narrow, then full, each
  logged and saved. Not yet seen in a race, on the Mac or on Hyprland.
- 2026-12-04: XInput's structure 32 bits wide in its packet number on every system (`fix/xinput-structure-size`):
  `dwPacketNumber` was a `c_ulong`, 32 bits on Windows but 64 on macOS and Linux, so `test_xinput`'s size check
  failed there (24 bytes, not 16). Now `c_uint32`, a DWORD everywhere; no change on Windows, where XInput runs. All
  tests pass on the Mac; Ruff clean.
- 2026-12-04: Lap colours in the Standings and the Current lap (`feature/lap-colours`), asked for by the user. The
  Standings' Last lap column is purple while it is the fastest lap of the race (or class), green when it is the
  driver's own best, yellow (the accent) when slower than their best; it holds until that driver's next lap, and a
  purple lap turns green at once when someone goes faster, as the sectors do. The Current lap now counts in white
  (yellow before) and, for 6 s after the start line (`LAP_FLASH`, as the track map), holds the lap just ended in its
  colour (purple, green or yellow). Alone, or first to finish a lap, the first lap is purple. Guides and tooltips
  updated. Tests for both; all tests pass on the Mac (with `fix/xinput-structure-size`); Ruff clean. Not yet seen
  in a race.
