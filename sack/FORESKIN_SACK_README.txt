S.A.C.K. - Search & Asset Container Kit, 0.10
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Your S.A.C.K. needs F.O.R.E.S.K.I.N. - without it, it won't work.

A loot grid in the style of Escape from Tarkov. Look at a container or a body and its items show in a grid
next to the crosshair - no menu, the game keeps running:
- searching: every cell starts unknown (a black shape on grey stripes, "???") and the items are found one at a
  time while you look - a blue ring in the cell being searched, "SEARCHING m:ss" in the title. Heavy things are
  found faster, valuable things slower; Perception and Lockpick (containers) / Survival (bodies) speed it up.
  A rummaging sound plays while you search. What you found is remembered until the game is closed.
- take what you found: the Activate key takes the selected stack, Shift + it one, Ctrl + it half, R everything
  found, F opens the game's own container menu. Arrow keys or the mouse wheel move the selection
  (left / right / wheel: the item before / after, up / down: the item above / below).
- every item of the game and its DLC has a full-colour picture made from its own model, and takes as many cells as
  it is big (a stimpak 1x2, a rifle 5x1, armour 3x2 ...). The biggest are placed first; what does not fit goes to
  the next page. Items of other mods show their Pip-Boy picture in one cell.
- one entry per stack: the same weapon or armour in another condition is its own item with a condition bar.
- taking from an owned container is stealing, as in the game (the title turns red).
It is an addon, not a skin: it shows with whatever FORESKIN skin you use, or with another HUD mod (overlay mode).

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.3.0 or newer (S.A.C.K. uses its script library) and its requirements (xNVSE, JIP LN NVSE, JohnnyGuitar NVSE, UIO)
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
- colours: [Palette] (Sack...), R,G,B or R,G,B,A. Restart the game after changing them.
- keys, searching, sounds: [SACK] (each key explained in the file)
Off without uninstalling: in Data\Config\FORESKIN\FORESKIN.ini write
  [Addons]
  SACK=0
or Enabled=0 in [SACK] of addon.ini.

FILES
-----
  Data\Config\FORESKIN\Addons\SACK\addon.ini
  Data\NVSE\plugins\scripts\ln_FORESKIN_SACK.txt  (starts it)
  Data\NVSE\user_defined_functions\SACK\  (the scripts)
  Data\Config\FORESKIN\Addons\SACK\items.ini  (each item's picture and size)
  Data\Textures\FORESKIN\Addons\SACK\  (stripes, rings; Items\ = the item pictures)
  Data\Sound\fx\foreskin\sack\  (rummaging sound)

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
