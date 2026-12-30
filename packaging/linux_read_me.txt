TurboHUD: a test version for Turbo Sliders Unlimited on Linux
================================================================

TurboHUD draws lap times, fuel, tires, a track map, a radar and more on top of TSU. It only
reads what the game shows; it changes nothing in the game, in Steam or in your system.

WHAT YOU NEED
- A 64-bit PC with a Linux from 2022 or newer: Ubuntu 22.04, Linux Mint 21, Debian 12,
  Fedora 36, SteamOS 3.5, Arch or newer (glibc 2.35 or newer)
- TSU's native Linux version in Steam (not the Windows version through Proton)


INSTALL
1. Unpack the download, for example into your home folder:
       tar -xzf TurboHUD-*-linux-x64.tar.gz -C ~
   Everything TurboHUD needs is inside the folder.
2. Start ~/TurboHUD/TurboHUD: a double-click in your file manager, or from a terminal (some file
   managers start no program with a double-click):
       ~/TurboHUD/TurboHUD
3. The install window opens. Install copies TurboHUD to ~/.local/share/TurboHUD, adds it to
   your app menu and can start it when you log in; then start TurboHUD from your app menu. It
   also shows the line for Steam below, with a Copy button. You can then delete the unpacked folder.
   Run from here (or closing the window) skips installing; TurboHUD then runs from the
   unpacked folder, and asks again next time unless you ticked Don't ask again.
   Started again once installed, the download simply starts the installed TurboHUD.
   A newer download installs over the old one the same way; your settings stay.


LIVE RACE DATA: ONE STEP IN STEAM
Linux lets a program read another program's memory only if it started that program. So TSU
has to be started through TurboHUD: then TurboHUD may read TSU's memory, and nothing else's.
No sudo, and no change to your system.

1. Copy the line from the install window, or print it in a terminal:
       ~/.local/share/TurboHUD/TurboHUD --launch-option
   (or ~/TurboHUD/TurboHUD --launch-option when you run it from the unpacked folder). It is
   like this one:
       "/home/you/.local/share/TurboHUD/TurboHUD" --probe %command%
2. In Steam, right-click Turbo Sliders Unlimited > Properties > General > Launch Options,
   and paste that line (with the quotes).
3. Start TSU from Steam as usual, and start TurboHUD (before or after; it finds the game).

If you move the TurboHUD folder, do step 1 and 2 again. To start TSU without TurboHUD, clear
the Launch Options field. What the probe did goes to ~/.config/TurboHUD/memory_probe.log; if
anything goes wrong there, the game still starts as usual.


WHAT TO EXPECT
The first start asks three questions (what you do in TSU, which look, how much to see), makes
your layouts from the answers and shows a short tutorial. After that TurboHUD opens no window:
you see its icon in the tray of your desktop's panel (a speedometer) and, once TSU runs, a
small clock on the screen. On GNOME the tray needs the "AppIndicator and KStatusNotifierItem
Support" extension (Ubuntu has it already).

The race sections appear when the cars stand on the grid. Online, finding the race can take
a few seconds after the start. Hover over the tray icon to see what TurboHUD is waiting for.


USE
On Hyprland (Omarchy and others), while TurboHUD runs:
    Ctrl+Shift+L       move mode on or off: drag and resize the sections, switch off
                       the ones you do not want (Ctrl+Shift+F12 if your setup has Ctrl+Shift+L)
    Ctrl+Shift+1 to 9  load the layout with that key (0 too)
    Ctrl+Shift+S       the standings' narrow view
    Ctrl+Shift+Q       quit
TurboHUD adds these keys to Hyprland only where nothing else uses them, takes them away when
it quits, and changes none of your Hyprland files.

Other desktops have no shortcuts in TurboHUD. Use the tray icon's menu, or these commands
(you can put them on keys in your desktop's keyboard settings):
    TurboHUD --toggle       move mode on or off: drag and resize the sections,
                            switch off the ones you do not want
    TurboHUD --preset 1     load the layout with that key (0 to 9)
    TurboHUD --quit         quit
with TurboHUD as ~/.local/share/TurboHUD/TurboHUD once installed (or ~/TurboHUD/TurboHUD in
the unpacked folder). The app menu entry has Move mode on or off and Quit TurboHUD too.
More in "Quick Start.txt".


WHAT IS NOT FINISHED
- Developed on Hyprland (Wayland). On KDE, GNOME and other desktops TurboHUD runs through
  XWayland or X11: staying on top of the game and letting clicks through have had little
  testing there. If the HUD hides behind the game, try TSU in a window or borderless.
- Spectating, and races with many real players, have had little testing.


REPORTING A PROBLEM
Choose Report a problem... in the icon's menu: Open log folder opens ~/.config/TurboHUD. Send
these files to CyberPunk_42 on Discord as a direct message, with what you did, what you saw, your
Linux and desktop (for example "Fedora 41, KDE"):
    turbohud.log
    memory_probe.log
turbohud.log is new at each start; the one before is kept as turbohud-previous.log. Started
TurboHUD again since the problem? Then send that one too. The logs
can hold player names and the folders on your PC: do not post them in public.


REMOVING IT
Uninstall TurboHUD... in the icon's menu, or in a terminal:
    ~/.local/share/TurboHUD/TurboHUD --uninstall
It asks first. Your settings, layouts, fonts and images stay in ~/.config/TurboHUD unless you
tick them there.
Then clear TSU's Launch Options in Steam: with the TurboHUD line there, Steam cannot start the
game. Not installed? Quit it and delete the unpacked folder (and ~/.config/TurboHUD if you like).
