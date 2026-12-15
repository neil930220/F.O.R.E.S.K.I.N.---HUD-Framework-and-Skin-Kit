B.A.N.K. - Barter And Negotiation Kit, 1.0
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Your B.A.N.K. needs F.O.R.E.S.K.I.N. - without it, it won't open.

A trader screen in the style of Escape from Tarkov, in place of the game's trade menu:
- the trader's goods on the left, your stash on the right, the deal in the middle. Every item has a picture and
  takes as many cells as it is big (a rifle 5x1, armour 3x2 ...). Scroll a grid with the mouse wheel.
- BUY / SELL tabs. Drag items into the deal (or right click: ADD TO DEAL, ADD AMOUNT..., INSPECT); a right click on
  a deal item or dragging it back takes it out. DEAL! (or Space) trades. The caps both sides have after the deal
  are shown before you press it, and a deal you cannot pay is refused.
- prices are exactly the game's: your Barter skill, speech-check discounts and buy-price perks
  (FORESKIN.dll reads them from the trade menu). Rounding as the game does. A stock of 20 or more shows "A LOT".
- filters (ALL, weapons, ammo, gear, aid, misc) on both sides, and a SEARCH box over your stash.
- INSPECT: a window with the item's 3D model (drag to turn it, wheel to zoom), its stats and its description.
  The 3D model needs JohnnyGuitar NVSE; without it the picture shows.
- LEAVE (top right) closes the trade and goes back to the conversation.
The game's own trade menu stays open underneath (B.A.N.K. covers it), so whatever the game and other mods do when
you trade - the trader's caps, stolen goods, what a trader buys - still works the game's way.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.1 or newer and its requirements (xNVSE, JIP LN NVSE, JohnnyGuitar NVSE, UIO)
- ShowOff xNVSE (item values after condition)
- Item pictures: S.P.E.R.M. (the free picture tool, see the S.A.C.K. page). Run it once on your load order and
  B.A.N.K. uses its pictures ("S.P.E.R.M. Item Pictures"). Without it every item shows its Pip-Boy picture in one
  cell.
- S.A.C.K. is NOT needed. If it is installed, B.A.N.K.'s item colours follow S.A.C.K.'s colour settings.

INSTALL
-------
Install with your mod manager and start the game. Talk to a trader and pick Trade.

SETTINGS
--------
Data\Config\FORESKIN\Addons\BANK\bank.ini:
- Sounds=1      the game's menu, caps and pick-up / put-down sounds (0 = none)
- HoverSounds=1 the soft ticks when you hover items and buttons or scroll (0 = off)
- Debug=0       1 = write every open / click / close to Data\Config\FORESKIN\FORESKIN.log (for bug reports)
Off without uninstalling: untick it in your mod manager - nothing is kept in your save.

OTHER MODS
----------
- Other trade menu mods (Vanilla UI Plus, Pip-Boy UI Tweaks, other barter_menu.xml): B.A.N.K. hides whatever trade
  menu is loaded and covers it, so they can stay installed; their trade screen is simply not seen.
- ITR NVSE: B.A.N.K. moves items itself, so ITR's trade-menu changes do not apply to B.A.N.K. deals.
- Stewie's Tweaks' barter menu search is hidden under B.A.N.K. (B.A.N.K. has its own SEARCH).

FILES
-----
  Data\Config\FORESKIN\Addons\BANK\  (bank.ini, style.ini)
  Data\menus\prefabs\BANK\Frame.xml  (the screen, added to the trade menu by UIO: Data\uio\public\BANK.txt)
  Data\NVSE\plugins\scripts\ln_FORESKIN_BANK.txt  (starts it)
  Data\NVSE\user_defined_functions\BANK\  (the scripts)
  Data\Textures\FORESKIN\Addons\BANK\  (icons and art)
  The item pictures are S.P.E.R.M.'s: Data\Config\FORESKIN\SPERM\items.ini, Data\Textures\FORESKIN\SPERM\

CHANGES
-------
1.0   - First release (style: EFT Classic).

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
