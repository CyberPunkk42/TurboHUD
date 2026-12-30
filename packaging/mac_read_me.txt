TurboHUD: a test version for Turbo Sliders Unlimited on the Mac
==================================================================

TurboHUD draws lap times, fuel, tires, a track map, a radar and more on top of TSU. It only
reads what the game shows; it changes nothing in the game or in its CrossOver bottle.

WHAT YOU NEED
- A Mac with Apple silicon (M1 or newer) and macOS {minimum} or newer
- TSU running in CrossOver (TurboHUD itself needs no setup in CrossOver)


INSTALL
1. Drag TurboHUD onto the Applications folder in this window.
2. Open Applications and double-click TurboHUD.
3. macOS says it "could not verify" TurboHUD, as this test version is not signed with a paid
   Apple certificate. Click Done (not Move to Trash).
4. Open System Settings > Privacy & Security and scroll down to Security. Next to "TurboHUD
   was blocked", click Open Anyway, enter your password, and click Open Anyway once more.

From then on, a double-click is enough. Only open it this way if you trust the person who
gave it to you.

Started from this window instead of Applications, TurboHUD offers to install itself there
(Install), and can start when you log in. Later versions update it the same way. Once it
is installed, starting it from this window again simply starts the installed TurboHUD.

If there is no Open Anyway button, type this in Terminal and press Return, then try again:
    xattr -dr com.apple.quarantine /Applications/TurboHUD.app


WHAT TO EXPECT
The first start asks three questions (what you do in TSU, which look, how much to see), makes
your layouts from the answers and shows a short tutorial. After that TurboHUD opens no window:
you see its icon in the menu bar (a speedometer; none in the Dock) and, once TSU runs, a small
clock on the screen.

Start TSU, in either order. The race sections appear when the cars stand on the grid. Online,
finding the race can take a few seconds after the start. Hover over the menu bar icon to see
what TurboHUD is waiting for.


USE
- Ctrl+Shift+L, or the menu bar icon: move mode. Drag and resize the sections, and switch off
  the ones you do not want in the menu. Click a section for a small bar beside it that changes
  that one alone. Press it again to go back to the game.
- Ctrl+Shift+1 to 9, and 0: load the layout with that key.
- Ctrl+Shift+S: the standings' narrow view.
- Ctrl+Shift+D: the auto director: while you spectate or watch a replay, the camera follows the battles.
- While you spectate a race or watch a replay, click a driver in the Standings: the camera goes to them.
- Ctrl+Shift+Q, or the menu bar icon: quit.


IF TSU STUTTERS
In CrossOver, set the graphics of TSU's bottle to D3DMetal and restart TSU. On the Mac this was
developed on, that cured it. TurboHUD warns on its menu bar icon when the setting is different.
An unsteady Wi-Fi connection may also play a part when you join a server.


IF THERE IS MORE THAN ONE BOTTLE
If TurboHUD cannot tell which bottle holds TSU, quit it and start it from Terminal, with your
bottle's name in place of Steam:
    TURBOHUD_BOTTLE=Steam /Applications/TurboHUD.app/Contents/MacOS/TurboHUD


WHAT IS NOT FINISHED
- Spectating, and races with many real players, have had little testing.


REPORTING A PROBLEM
Choose Report a problem... in the icon's menu: Open log folder opens
~/Library/Application Support/TurboHUD. Send these two files to CyberPunk_42 on Discord as a
direct message, with what you did and what you saw:
    turbohud.log
    bottle_reader.log (if it is there)
turbohud.log is new at each start; the one before is kept as turbohud-previous.log. Started
TurboHUD again since the problem? Then send that one too. The logs can
hold player names and the folders on your Mac: do not post them in public.


REMOVING IT
Uninstall TurboHUD... in the icon's menu: it asks first, removes TurboHUD from Applications and its
start at login, and of your own things in the folder above only what you tick. Or quit
TurboHUD and move it from Applications to the Bin; its settings then stay in the folder above.
