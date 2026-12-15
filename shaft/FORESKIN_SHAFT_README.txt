S.H.A.F.T. - Stance, Helmet & Armor Field Tracker, 2.0
An addon for F.O.R.E.S.K.I.N., by ImBald
=====================================================================================================

Your S.H.A.F.T. must be covered by F.O.R.E.S.K.I.N. - without it, it won't work.

A small figure on the HUD, in the style of Escape from Tarkov:
- it stands, crouches and goes prone with you, animated in between
- its helmet and body armour show the condition of what you wear: bone = good, amber = worn, red = about
  to break. A piece you do not wear is left out (or drawn faint - the Clear figures).
2.0: six figures in one download - pick one on the FORESKIN editor's Options page (Shift + F11, Options):
  SHAFT          the soldier                      SHAFTClear      the soldier, clear style
  Operator       the anime-style operator         OperatorClear   the operator, clear style
  VaultBoy       Vault Boy                        VaultBoyClear   Vault Boy, clear style
(the clear style: the drawing itself on a soft dark shadow, so it reads on a bright sky too).
Only the figure you pick is built, so only its pictures load.
It is an addon, not a skin: it shows on top of whatever FORESKIN skin you use (Vanilla or any other).
The "Escape From Tarkov Hud" skin already has S.H.A.F.T. built in, with the same figures and options: with that
skin you do not need this download (installed anyway, it is simply not loaded there - nothing shows twice).

UPDATING FROM 1.x
-----------------
The figures used to be separate downloads (S.H.A.F.T., Operator, Vault Boy, Smooth, Smooth Clear, Operator Smooth,
Operator Smooth Classic, Vault Boy Smooth, Vault Boy Smooth Classic). Uninstall those: each one still installed
draws its own figure on top of this one.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.1 or newer (the figure picked by an option needs it) and its requirements
- Enhanced Movement (Nexus 85459) for the prone pose. Without it the figure only stands and crouches.

INSTALL
-------
Install with your mod manager and start the game. Nothing to switch on.

OPTIONS
-------
On the FORESKIN editor's Options page (Shift + F11, Options), kept in Data\Config\FORESKIN\User\Addon-SHAFT.ini:
- Figure: one of the six (restart the game after a change)
- Show the figure: Always / Combat (only in combat) / Weapon (only while your weapon is out)
- Colours: Skin (the skin's Bone colour) / Hud (follows the game's HUD colour) (restart)
- Faint armour and helmet when not worn: for the Clear figures (restart)
- Figure size (%): 50 to 200 (restart)

MOVE IT, SWITCH IT OFF
----------------------
Move it: drag it in the editor (it is listed under "Addon SHAFT"), or Anchor, X and Y of [Shaft] in
Data\Config\FORESKIN\Addons\SHAFT\addon.ini (negative Y = up; restart the game after a change).
Colours: [Palette] there - a colour your skin also has (Bone, Danger, Amber) comes from the skin.
Off without uninstalling: in Data\Config\FORESKIN\FORESKIN.ini write
  [Addons]
  SHAFT=0

YOUR OWN FIGURE
---------------
A figure is a folder: Data\Config\FORESKIN\Addons\SHAFT\figure\<Name>\figure.ini and its pictures in
Data\Textures\FORESKIN\Addons\SHAFT\figure\<Name>\ (the name without spaces). It is on the Figure list as soon
as the folder is there. figure.ini (copy one of the six) says:
  Size=270x152   the size on the HUD (pixels at 1440 high; the pictures can be bigger - 1.5x is plenty)
  Frames=24      pictures per layer; frame 0 = standing
  Crouch=10      the crouching frame;  Down=13  frames from crouching to prone (prone = Crouch + Down)
  Back=body      the dark see-through layer's pictures (body_0.dds ...);  Line=line  the drawing (line_0.dds ...)
  Tone=0         1: a faint tone_ layer between them;  Off=0  1: armour and helmet drawn faint when not worn
Every layer also needs armor_<n>.dds and helmet_<n>.dds (white, the shape of the piece; see-through elsewhere).

WITH ANOTHER HUD MOD (OVERLAY MODE)
-----------------------------------
You do not have to use a FORESKIN skin. If another HUD mod's hud_main_menu.xml overwrites FORESKIN's (install /
order it after FORESKIN), FORESKIN leaves the HUD to that mod and only adds S.H.A.F.T. on top of it.
This needs UIO - User Interface Organizer (most HUD mods need it anyway).

FILES
-----
  Data\Config\FORESKIN\Addons\SHAFT\addon.ini
  Data\Config\FORESKIN\Addons\SHAFT\figure\<6 figures>\figure.ini
  Data\Textures\FORESKIN\Addons\SHAFT\figure\<6 figures>\  (396 pictures)

CHANGES
-------
2.0   - Six figures in one download (S.H.A.F.T., Operator, Vault Boy, each also in the clear style), picked on the
        Options page; options Show (always / combat / weapon out), Colours (skin / HUD), Faint armour, Size.
        Only the picked figure is built. Smaller pictures (35 MB for all six; the old downloads were ~128 MB).
        Replaces the separate S.H.A.F.T. downloads - uninstall them (see UPDATING FROM 1.x). Needs FORESKIN 1.4.1.
1.x   - One figure a download.

PERMISSIONS
-----------
The same as F.O.R.E.S.K.I.N. (see FORESKIN_README.txt).
