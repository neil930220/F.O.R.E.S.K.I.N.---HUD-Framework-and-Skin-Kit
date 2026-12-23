B.A.N.K. - Barter And Negotiation Kit, 1.1.1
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
- filters (ALL, weapons, ammo, gear, aid, misc) and a SEARCH box on both sides. SEARCH types with your keyboard
  layout (Russian, French ...); Chinese, Japanese and Korean names cannot be typed.
- INSPECT: a window with the item's 3D model (drag to turn it, wheel to zoom), its stats and its description.
  The 3D model needs JohnnyGuitar NVSE; without it the picture shows.
- LEAVE (top right) closes the trade and goes back to the conversation.
- the trader's goods are what the game's own trade menu offers: the trader's merchant container, the containers
  the trader owns in its shop (vending machine mods such as Ammo Vending Machines keep their stock there), the
  things lying in the shop that belong to the trader or to a faction the trader sells for, and what the trader
  carries. Buying a thing from a shelf takes it off the shelf.
The game's own trade menu stays open underneath (B.A.N.K. covers it), so whatever the game and other mods do when
you trade - the trader's caps, stolen goods, what a trader buys - still works the game's way.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.1 or newer and its requirements (xNVSE, JIP LN NVSE, JohnnyGuitar NVSE, UIO)
- ShowOff xNVSE (item values after condition)
- A mouse and a keyboard: there are no gamepad controls. On a gamepad set Enabled=0 (below) and trade the game's way.
- A 16:10 screen or wider. On 4:3 and 5:4 the game's own trade menu opens.
Without ShowOff xNVSE or with an older F.O.R.E.S.K.I.N. the game's own trade menu stays, and a message says so.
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
- VendorFilter=0 1 = your side shows only what this trader buys (for Stewie's Tweaks' option that does the same in
                the game's trade menu); 0 = everything you can sell, as the game does
- Enabled=1     0 = off: the game's own trade menu opens
- Debug=0       1 = write every open / click / close and the trader stock search to Data\Config\FORESKIN\FORESKIN.log
                and BANK_dll.log in the game folder (for bug reports)
Off without uninstalling: Enabled=0, or untick it in your mod manager - nothing is kept in your save.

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
  Data\NVSE\plugins\BANK.dll  (B.A.N.K.'s small helper plugin: asks the game which shop things belong to the trader,
                               the same test as the game's trade menu. It changes nothing in the game. Log: BANK_dll.log)
  Data\NVSE\user_defined_functions\BANK\  (the scripts)
  Data\Textures\FORESKIN\Addons\BANK\  (icons and art)
  The item pictures are S.P.E.R.M.'s: Data\Config\FORESKIN\SPERM\items.ini, Data\Textures\FORESKIN\SPERM\

CHANGES
-------
1.1.1 - Fix: a trader's caps were counted twice. A sale the trader could not pay went through and you lost the goods
        without the caps. The caps are right now, and such a deal is refused.
      - Fix: selling one of two equal things took off the one you wear.
      - Fix: your side left out things the game lets you sell to this trader (VendorFilter=1 keeps the old way), the
        trader's side showed things the game does not offer.
      - Fix: SEARCH typed English letters with every keyboard and could not find Russian, Greek ... names.
      - Fix: the item menu and a drag took another item when the list changed under them (a SEARCH still running).
      - Fix: CHANGE AMOUNT could not go above the amount in the deal while a filter or SEARCH hid the item; the picker
        showed a sale one cap too low; 0 in the picker took one item (now none).
      - Fix: an item set to more than 40 cells was left out and another one listed twice.
      - Fix: INSPECT shows the descriptions made for B42 Inspect; the damage of a gun the trader carries is the gun's own
        (it was calculated with the trader's skill); things without a name are left out; lamps in the shop are listed.
      - Without ShowOff xNVSE, with an old F.O.R.E.S.K.I.N. or on a 4:3 screen the game's own trade menu opens (it was
        covered by an empty or cut one). New setting Enabled.
      - Cells of weapon mods are blue, casino chips and money green, Caravan cards grey also without S.P.E.R.M.'s list.
      - Fix: some keys still worked under the trade screen, and the keys were not given back after the SEARCH box.
1.1   - The trader's goods now match the game's own trade menu: also the containers the trader owns in its shop
        (fixes the empty stock with Ammo Vending Machines and other vending machine mods), the things lying in the
        shop that belong to the trader or to a faction the trader sells for (Moira Brown, Gloria Van Graff ...).
        A bought shelf item is taken off the shelf.
      - New BANK.dll (helper plugin, part of B.A.N.K.).
      - Every screen part added to a menu ends with a space (the fix of a rare crash, as in F.O.R.E.S.K.I.N. 1.4.2).
1.0   - First release (style: EFT Classic).

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
