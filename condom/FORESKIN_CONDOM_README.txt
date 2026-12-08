C.O.N.D.O.M. - Complete Optic Navigation & Defense Overlay Module, 1.0
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Always wear protection: C.O.N.D.O.M. needs F.O.R.E.S.K.I.N. 1.4.0 or newer - without it, it won't work.

The view from inside a power armour helmet. While you wear power armour, the HUD becomes the suit's own display:
- boot sequence when the armour goes on: the latch, a CRT flicker, your armour's emblem (Brotherhood, Enclave, NCR,
  U.S. Army ...) scrolling in, a typed power-on self test, servo whine, READY - and a shutdown collapse when it
  comes off. Sounds for each step.
- colours by the armour you wear: Brotherhood green, Enclave / Remnants cold blue, NCR amber, Outcasts red; any
  other armour uses your HUD colour.
- compass along the top with a header line, HP and AP as long chevron bars along the bottom edge.
- INTEGRITY panel: body and helmet condition, damage threshold, and a figure of the suit whose six parts fill up
  with their condition - a crippled part blinks.
- ORDNANCE panel: the ammo in the weapon and its kind (5.56 NATO / MATCH), the clip big and the reserve small, the
  clip as a bar, the weapon's condition.
- a box round every enemy on the screen with its distance and health; it stays on a corpse for a while (KIA).
- the visor cracks in three stages as the helmet wears down; scan lines inside the panels; warnings for low
  ammo, reload, low integrity and servo overload (carrying too much).
- the whole HUD trails a little behind a turn of the view, like a display inside a helmet.
While you wear power armour your skin's own parts that C.O.N.D.O.M. replaces are hidden; out of the armour your
FORESKIN skin is back as it was.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.0 or newer and its requirements (xNVSE, JIP LN NVSE, JohnnyGuitar NVSE, UIO)
Works with (optional):
- Helmet Overlay: in power armour C.O.N.D.O.M. cracks the visor itself and switches Helmet Overlay's visor damage
  off, back to your setting when the armour comes off (VisorCracks= in addon.ini picks whose cracks you see).
- Player Limb HUD: its figure hides in power armour (the INTEGRITY panel has the suit's) and comes back after.

INSTALL
-------
Install with your mod manager after F.O.R.E.S.K.I.N. and start the game. Nothing to switch on: get in a suit.

SETTINGS
--------
Data\Config\FORESKIN\Addons\CONDOM\addon.ini, section [Condom] (each key explained in the file):
- Sounds=1 / 0, and the sound of each boot step
- Theme=Faction (colours by the armour) or Hud (everything in your HUD colour); the colours in [Palette]
- VisorCracks=Condom or HelmetOverlay
- Frame=Open (corner brackets) or Closed (a full line round the panels), Glow=1 / 0
- HideLimbHud=1 / 0, HideModHud=1 / 0 (other mods' HUD parts your skin knows, such as B42 Inspect's text)
Move or resize anything with the FORESKIN editor (Shift + F11): its parts are listed under "Addon C.O.N.D.O.M.".
Off without uninstalling: in Data\Config\FORESKIN\FORESKIN.ini write
  [Addons]
  CONDOM=0

FILES
-----
  Data\Config\FORESKIN\Addons\CONDOM\addon.ini
  Data\NVSE\plugins\scripts\ln_FORESKIN_CONDOM.txt  (starts it)
  Data\NVSE\user_defined_functions\CONDOM\  (the scripts)
  Data\Textures\FORESKIN\Addons\CONDOM\  (frames, emblems, cracks, the suit figure)
  Data\Sound\fx\CONDOM\  (boot, shutdown and warning sounds)

PERMISSIONS
-----------
You may modify it, include it or upload a changed version, as long as you credit ImBald and link back to the
original page. Not on paid or monetised platforms.

CREDITS
-------
- Bethesda and Obsidian - Fallout: New Vegas; the Department of the Army seal design is from the Fallout series
- emblems, crack layers and the suit figure drawn by ImBald

CHANGES
-------
1.0 - First release.
