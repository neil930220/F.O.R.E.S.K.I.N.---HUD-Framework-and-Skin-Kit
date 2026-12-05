S.H.A.F.T. Smooth, 1.1
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Your S.H.A.F.T. must be covered by F.O.R.E.S.K.I.N. - without it, it won't work.

The S.H.A.F.T. soldier figure (Stance, Helmet & Armor Field Tracker) in the style of Escape from Tarkov - white
outline, dark hatched body - with a new drawing in 24 frames (taken from an animation), so he moves much more
smoothly than the 9-frame S.H.A.F.T. (10 frames from standing to crouching, 13 from crouching to prone).
S.H.A.F.T. Smooth Clear is the same soldier drawn in full lines instead.
- he stands, crouches and goes prone with you, animated in between
- his helmet shows the condition of your headgear, his plate carrier the condition of your body armour:
  bone = good, amber = worn, red = about to break. A piece you do not wear is not drawn - you see the body under it.
It is an addon, not a skin: it shows on top of whatever FORESKIN skin you use (Vanilla or any other),
or on top of another HUD mod (overlay mode, see below).

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.2.0 or newer and its requirements
- Enhanced Movement (Nexus 85459) for the prone pose. Without it the figure only stands and crouches.
You do NOT need S.H.A.F.T. itself: this is a figure of its own.

INSTALL
-------
Install with your mod manager and start the game. Nothing to switch on.

ONE FIGURE AT A TIME
--------------------
Every installed figure is drawn. If you see two on top of each other, switch the other one off:
- another S.H.A.F.T. figure also installed: uninstall it, or in Data\Config\FORESKIN\FORESKIN.ini write
    [Addons]
    SHAFT=0
    SHAFT_OperatorSmooth=0
- the "Escape From Tarkov Hud" skin has its own figure built in: in that skin's skin.ini set Enabled=0 in
  [Posture] (or switch it off in the FORESKIN editor)

MOVE IT, RESIZE IT, SWITCH IT OFF
---------------------------------
Data\Config\FORESKIN\Addons\SHAFT_Smooth\addon.ini (restart the game after a change):
- place: Anchor, X and Y of [ShaftSm] (negative Y = up)
- size: BaseHeight in [Addon] (720 = twice as big, 2160 = two thirds)
- colours: [Palette] - a colour your skin also has (Bone, Danger, Amber) comes from the skin
Off without uninstalling: in Data\Config\FORESKIN\FORESKIN.ini write
  [Addons]
  SHAFT_Smooth=0
Or in game: the FORESKIN editor (Shift + F11) lists the figure under "Addon SHAFT_Smooth" - drag it where
you want it.

WITH ANOTHER HUD MOD (OVERLAY MODE)
-----------------------------------
You do not have to use a FORESKIN skin. In FORESKIN's installer pick "Circumcised (addons only - keep your HUD)":
your HUD stays what it is (the game's, Vanilla UI Plus's, another HUD mod's) and FORESKIN only adds the figure on top
of it. Nothing to order. This needs UIO - User Interface Organizer (most HUD mods need it anyway).
(Installed "Full": the same happens when another HUD mod's hud_main_menu.xml overwrites FORESKIN's.)

FILES
-----
  Data\Config\FORESKIN\Addons\SHAFT_Smooth\addon.ini
  Data\Textures\FORESKIN\Addons\SHAFT_Smooth\  (96 pictures: body, outline, helmet, plate carrier x 24 frames)

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
