S.H.A.F.T. Vault Boy Smooth Classic, 1.0
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

The S.H.A.F.T. stance figure (Stance, Helmet & Armor Field Tracker) in Vault Boy style: a
trooper with a helmet, a plate carrier, a pack and a rifle, in the classic look (dark body, outline and inner
lines) and 12 frames, so he moves more smoothly than the 9-frame S.H.A.F.T. Vault Boy (3 frames from standing to
crouching, 8 from crouching to prone). S.H.A.F.T. Vault Boy Smooth is the same drawing in the clear style.
- he stands, crouches and goes prone with you, animated in between
- his helmet shows the condition of your headgear, his armour the condition of your body armour:
  bone = good, amber = worn, red = about to break. For a piece you do not wear only the outline is drawn.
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
- S.H.A.F.T. or S.H.A.F.T. Operator also installed: uninstall it, or in Data\Config\FORESKIN\FORESKIN.ini write
    [Addons]
    SHAFT=0
    SHAFT_Operator=0
- the "Escape From Tarkov Hud" skin has its own figure built in: in that skin's skin.ini set Enabled=0 in
  [Posture] (or switch it off in the FORESKIN editor)

MOVE IT, RESIZE IT, SWITCH IT OFF
---------------------------------
Data\Config\FORESKIN\Addons\SHAFT_VaultBoySmoothClassic\addon.ini (restart the game after a change):
- place: Anchor, X and Y of [ShaftVc] (negative Y = up)
- size: BaseHeight in [Addon] (720 = twice as big, 2160 = two thirds)
- colours: [Palette] - a colour your skin also has (Bone, Danger, Amber) comes from the skin
Off without uninstalling: in Data\Config\FORESKIN\FORESKIN.ini write
  [Addons]
  SHAFT_VaultBoySmoothClassic=0
Or in game: the FORESKIN editor (Shift + F11) lists the figure under "Addon SHAFT_VaultBoySmoothClassic" - drag it where
you want it.

WITH ANOTHER HUD MOD (OVERLAY MODE)
-----------------------------------
You do not have to use a FORESKIN skin. In FORESKIN's installer pick "Circumcised (addons only - keep your HUD)":
your HUD stays what it is (the game's, Vanilla UI Plus's, another HUD mod's) and FORESKIN only adds the figure on top
of it. Nothing to order. This needs UIO - User Interface Organizer (most HUD mods need it anyway).
(Installed "Full": the same happens when another HUD mod's hud_main_menu.xml overwrites FORESKIN's.)

FILES
-----
  Data\Config\FORESKIN\Addons\SHAFT_VaultBoySmoothClassic\addon.ini
  Data\Textures\FORESKIN\Addons\SHAFT_VaultBoySmoothClassic\  (48 pictures: body, outline, helmet, plate carrier x 12 frames)

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
