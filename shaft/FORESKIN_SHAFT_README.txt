S.H.A.F.T. - Stance, Helmet & Armor Field Tracker, 1.0
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Your S.H.A.F.T. must be covered by F.O.R.E.S.K.I.N. - without it, it won't work.

A small soldier figure on the HUD, in the style of Escape from Tarkov:
- it stands, crouches and goes prone with you, animated in between
- its helmet and body armour show the condition of what you wear: bone = good, amber = worn, red = about
  to break. A piece you do not wear is not drawn - you see the body under it.
It is an addon, not a skin: it shows on top of whatever FORESKIN skin you use (Vanilla or any other).
The "Escape From Tarkov Hud" skin already has this figure built in: with that skin you do not need
S.H.A.F.T. (installed anyway, it is simply not loaded there - nothing shows twice).

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. with addon support (the version after 1.1.0) and its requirements
- Enhanced Movement (Nexus 85459) for the prone pose. Without it the figure only stands and crouches.

INSTALL
-------
Install with your mod manager and start the game. Nothing to switch on.

MOVE IT, RESIZE IT, SWITCH IT OFF
---------------------------------
Data\Config\FORESKIN\Addons\SHAFT\addon.ini (restart the game after a change):
- place: Anchor, X and Y of [Shaft] (negative Y = up)
- size: BaseHeight in [Addon] (720 = twice as big, 2160 = two thirds)
- colours: [Palette] - a colour your skin also has (Bone, Danger, Amber) comes from the skin
Off without uninstalling: in Data\Config\FORESKIN\FORESKIN.ini write
  [Addons]
  SHAFT=0
Or in game: the FORESKIN editor (Shift + F11) lists the figure under "Addon SHAFT" - drag it where you want it.

WITH ANOTHER HUD MOD (OVERLAY MODE)
-----------------------------------
You do not have to use a FORESKIN skin. In FORESKIN's installer pick "Circumcised (addons only - keep your HUD)":
your HUD stays what it is (the game's, Vanilla UI Plus's, another HUD mod's) and FORESKIN only adds S.H.A.F.T. on top
of it. Nothing to order. This needs UIO - User Interface Organizer (most HUD mods need it anyway).
(Installed "Full": the same happens when another HUD mod's hud_main_menu.xml overwrites FORESKIN's.)

FILES
-----
  Data\Config\FORESKIN\Addons\SHAFT\addon.ini
  Data\Textures\FORESKIN\Addons\SHAFT\  (36 pictures: body, outline, helmet, armour x 9 frames)

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
