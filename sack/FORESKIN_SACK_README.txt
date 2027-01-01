S.A.C.K. - Search & Asset Container Kit, 1.1.4
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Your S.A.C.K. needs F.O.R.E.S.K.I.N. - without it, it won't work.

A loot grid in the style of Escape from Tarkov. Look at a container or a body and its items show in a grid
next to the crosshair - no menu, the game keeps running:
- searching, as in EFT: a container or body you have not searched shows UNSEARCHED. Press the Activate key: the
  search starts and the mouse cursor comes up (you stand still, the world goes on). First the search turns up
  what is in it - SEARCHING and a countdown in the title bar, the red X stops it, SEARCH goes on - then every
  item shows as a black shape on grey stripes ("???"); click one to search it: a blue ring turns on it until you
  know what it is. Heavy things are found faster, valuable things slower; Perception and Lockpick (containers) /
  Survival (bodies) speed it up. A rummaging sound plays while you search. What you found is kept in your save.
- take: double click a found item takes the stack; R takes everything found; F opens the game's own menu.
  Keyboard: arrow keys / mouse wheel move the selection, Enter searches or takes it (Shift + Enter one, Ctrl +
  Enter half). The Activate key again ends mouse mode, a right click stops the search.
- right click a found item: TAKE (the stack), TAKE AMOUNT... (a split dialog: slider, - / +, HALF, ALL, typed
  digits, Enter) and INSPECT. INSPECT (also the I key, in mouse and keyboard mode) opens a window you can drag by its
  title: the item's 3D model (left drag turns it, the wheel zooms, middle drag moves it, double click resets), its
  stats and description. The 3D model needs JohnnyGuitar NVSE; without it the picture shows.
- killed enemies: the weapon they dropped when they died is in the grid too.
- every item has a full-colour picture made from its own model, and takes as many cells as it is big (a stimpak
  1x2, a rifle 5x1, armour 3x2 ...). The biggest are placed first; what does not fit goes to the next page.
  The pictures come from S.P.E.R.M. (a separate download, see the S.A.C.K. page): run it once on your own load
  order and it draws a picture for every item of every mod you have, into a mod of its own ("S.P.E.R.M. Item
  Pictures"). Without it every item shows its Pip-Boy picture in one cell.
- one entry per stack: the same weapon or armour in another condition is its own item with a condition bar.
- taking from an owned container is stealing, as in the game (the title turns red).
It is an addon, not a skin: it shows with whatever FORESKIN skin you use, or with another HUD mod (overlay mode).

WHAT IT LEAVES TO THE GAME
--------------------------
The game's own prompt and menu stay for:
- locked containers (unlock them first)
- containers and bodies whose script only works through the game's own menu: one that shows a message when it
  is opened, one that does something else instead of opening (vending machines ...), one that checks who opened
  it, destructible ones. The rules are the ones of Just Assorted Mods' loot menu.
  Every other scripted container uses the grid: when you start searching it (or search or take an item) S.A.C.K.
  opens it the way the game would - its OnActivate script runs (quest stages, traps ...) without the game's menu
  coming up, and OnOpen / OnClose scripts run when you open and leave it.
- living people, and everything while a menu is open.
NOT WORKING? Open the console (~) after loading a save: S.A.C.K. says there why it is off, and so does
Data\Config\FORESKIN\FORESKIN.log (Mod Organizer: overwrite\config\FORESKIN\). The usual reason: F.O.R.E.S.K.I.N.
older than 1.3.0.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.3.0 or newer, 1.4.3 recommended (S.A.C.K. uses its script library; 1.4.1 keeps the INSPECT model in
  its window and has the font options, 1.4.3 no longer crashes when a save is loaded with INSPECT open) and its
  requirements (xNVSE, JIP LN NVSE 56.85 or newer, JohnnyGuitar NVSE, UIO)
- S.P.E.R.M. for the item pictures (run it once; without it: Pip-Boy pictures in one cell)
- Just Assorted Mods users: switch off JAM's Just Loot Menu, else S.A.C.K. steps aside for it.

INSTALL
-------
Install with your mod manager and start the game. Nothing to switch on.

MOVE IT, RESIZE IT, SWITCH IT OFF
---------------------------------
In game: the FORESKIN editor (Shift + F11) shows an empty grid and lists its frame under "Addon S.A.C.K." -
grab the grid and drag it where you want it. It follows at once.
Data\Config\FORESKIN\Addons\SACK\addon.ini:
- place: Anchor, X and Y of [SackFrame] (negative Y = up)
- size: the width of [SackFrame] (Size=WIDTHxHEIGHT) sets the cell size - width / Cols. Restart the game after
  changing it, or Cols / Rows / Font.
- colours: [Palette] (Sack...), R,G,B or R,G,B,A - the grid lines and border, the stripes, the header, the
  selection, and how see-through the panel is (the alphas; raise them for a solid panel). Restart the game after
  changing them.
- keys, searching, sounds: [SACK] (each key explained in the file)
Off without uninstalling: in Data\Config\FORESKIN\FORESKIN.ini write
  [Addons]
  SACK=0
or Enabled=0 in [SACK] of addon.ini.

NON-ENGLISH TEXT / 中文
-----------------------
Font=0 (the default) uses the skin's Text font / Bold font options: in the EFT skin pick 7 / 8 on the editor's
Options page (Fonts) for Chinese, Japanese, Korean, Russian ... item names, and S.A.C.K. follows after a restart.
With another skin, or to fix it yourself: Font=7 in [SACK] of addon.ini (7 = the game's font, which language
patches replace). 中文亂碼: addon.ini 的 Font=7。

GAME CRASHES A SECOND AFTER LOADING?
------------------------------------
On a few PCs the game crashes about a second after a save loads (CrashLogger: EXCEPTION_PRIV_INSTRUCTION, a "SACK"
node in the list) when S.A.C.K. draws its texts in the EFT skin's Bender font. Set Font=3 in [SACK] of
Data\Config\FORESKIN\Addons\SACK\addon.ini (or 7 with the EFT skin) and restart the game. Your HUD keeps its fonts.

FILES
-----
  Data\Config\FORESKIN\Addons\SACK\addon.ini
  Data\NVSE\plugins\scripts\ln_FORESKIN_SACK.txt  (starts it)
  Data\NVSE\user_defined_functions\SACK\  (the scripts)
  Data\Config\FORESKIN\Addons\SACK\shortnames.ini  (your own short names)
  Data\Textures\FORESKIN\Addons\SACK\  (stripes, rings)
  The item pictures are S.P.E.R.M.'s: Data\Config\FORESKIN\SPERM\items.ini, Data\Textures\FORESKIN\SPERM\
  (older S.P.E.R.M. output and older S.A.C.K. pictures under Addons\SACK are still read after those).
  Data\Sound\fx\foreskin\sack\  (rummaging sound)

CHANGES
-------
1.1.4 - A weapon with weapon mods shows a small mark in the bottom left of its cell (a wrench and one pip per
        mod), also when its name is too long to show.
1.1.3 - Fix: a % in a name (an item, the container) could freeze or crash the game. It was shown twice as well: "50%% ...".
      - Fix: some of the game's keys still worked under the open grid (only the first 20 of 23 were switched off), and
        all of them came back after mouse mode.
      - Font=0 follows the skin the HUD is really built from. The right-click menu, TAKE AMOUNT and INSPECT use the
        font you picked too (Font=, or the skin's Text font option).
      - Two guns of one kind with different weapon mods are told apart: the one you pick is the one you get, a modded one
        has a + behind its name, and INSPECT shows the mods of that gun.
      - TAKE AMOUNT from one of two stacks of the same thing takes from the stack you clicked. 0 = nothing is taken.
      - Taking a found item while another one is being searched no longer moves the search to a wrong item.
      - Mouse mode: the wheel turns the page when there is more than one. A gamepad has no cursor: S.A.C.K. says so once
        and stays with the keys.
      - INSPECT: the descriptions made for B42 Inspect (config\B42Descriptions) show now; the gun of a dead one shows its
        base damage (it was calculated with the dead one's skill, not yours); INSPECT works without ShowOff xNVSE too
        (the value is then the plain one, without condition).
      - Things without a name (a mod's hidden items) are left out, as in the game's own container menu.
      - SACK=0 in FORESKIN.ini's [Addons] takes effect after a load too, an open grid closes.
      - Cells of weapon mods are blue, casino chips and money green, Caravan cards grey also without S.P.E.R.M.'s list.
      - Faster: large containers, and the time while no grid is open.
1.1.2 - Fix: S.A.C.K. could damage the game's memory a little every time it built its grid, menus and INSPECT
        window (one byte past each piece it added), which could crash the game later, mostly with Psycho Engine Fixes.
        Every piece now leaves room for it. Works with F.O.R.E.S.K.I.N. 1.3.0 or newer; with 1.4.2 F.O.R.E.S.K.I.N.'s
        own HUD has the same fix. Includes the 1.1.1 font fix.
1.1.1 - Fix: a crash a second after S.A.C.K. started when the EFT skin's font file was there but another skin
        was in use. Font=0 now takes the Bender font only with the EFT skin, else game font 3.
1.1.0 - Right-click menu on found items (TAKE / TAKE AMOUNT... / INSPECT) and the INSPECT window: the item's 3D
        model, its stats and its description (S.A.C.K. does not need B.A.N.K. for it). New setting InspectKey
        (23 = I). With F.O.R.E.S.K.I.N. 1.4.1 the 3D model stays inside the window's frame.
      - New look: a tall header with the container's name (red while stealing), a SEARCHED button, a framed info bar
        with weight and value, a glass grid; small animations while searching. [SACK] TitleSize for the name.
      - Sounds: the rummaging is louder, and each item you find plays its own pick-up sound (RevealSound=1).
      - Font=0 follows the skin's Text font / Bold font options (other languages, see NON-ENGLISH TEXT).
      - No premade item pictures in the download any more: S.P.E.R.M. draws them for your own load order, into its
        own folder (FORESKIN\SPERM), which B.A.N.K. reads too. Pictures from older S.P.E.R.M. / S.A.C.K. keep working.
      - Less memory: the grid is built the first time it shows, and two big pictures are compressed.
      - Fixed: the Bobby Pin and caps find their pictures (looked up by form id); texts no longer use the locale's
        decimal comma; no stale weight / value on an empty container.
      - Log=0 by default (1.0.x shipped with Log=1: every log line costs a little time).
1.0.3 - Mouse mode takes back controls and mouse buttons that another mod switches on in the middle of it (for
        example Realtime Pip-Boy Map does when its arm animation ends): a click on an item could still fire the gun.
1.0.2 - In mouse mode the mouse buttons are hidden from the game too, not only its attack control: on some
        setups a click on an item still fired the weapon (a mod switching the controls back on every frame).
1.0.1 - Scripted containers and bodies: S.A.C.K. now opens them the way the game does (OnActivate runs without the
        menu, OnOpen / OnClose are sent), after Just Assorted Mods' loot menu - before, every scripted container
        went to the game's menu, and a body's OnActivate script did not run at all. Only scripts that need the
        game's menu (message boxes, no Activate, activator checks, destruction) still get it.
      - Taking one of two stacks of the same weapon or armour (other condition) from an owned container keeps the
        owner on it - it came out clean before - and it is moved at once.
      - On screen (not only in the console) when S.A.C.K. is off: FORESKIN missing or older than 1.3.0, a script
        that does not compile.
1.0   - First release.

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
