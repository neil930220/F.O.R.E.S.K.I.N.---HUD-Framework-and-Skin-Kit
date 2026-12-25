F.O.R.E.S.K.I.N. - CRT, 0.1.3 (not released)
by ImBald
=====================================================================================================

A skin for F.O.R.E.S.K.I.N., the HUD framework for Fallout: New Vegas and Tale of Two Wastelands. What lives is on
old amber tubes, what is written down is on paper.

WHERE IS WHAT
-------------
Bottom left, the Medi-Scope 6
  Small tube    Your face. It looks around, blinks, turns to the side a hit comes from, is shocked by a big one, grins
                at a kill or a new level, shouts while you hold the trigger down, narrows its eyes when you aim or sneak,
                swells up from radiation, looks worn out without sleep or breath, and gets bloodier in four steps. With
                no health left the picture is gone. While you take rads: the count and the rate below the face.
  Big tube      A chest X-ray: the heart is your health, the lungs are your action points, both run empty from the top.
                The pulse below gets quicker and rougher the worse you are. A small figure when a body part is hurt.
  LED bar       Radiation, 50 rads a lamp. The lamp above it blinks while you take rads and stays on from 200.
  Strip         Damage threshold, condition of armour and helmet.
  Glass tubes   Water, food, sleep (hardcore mode).
  Labels        Chems and other effects as pharmacy labels with the time left; poison, addiction and withdrawal in red.
Bottom right, the ammo box
  Window        One cartridge for every round in the magazine, drawn after the calibre and the load. More than 30: the
                row empties in proportion. Energy weapons have glowing cells (they turn red when low), flamers a tube.
  Below it      The digits (magazine, pack), a word for the load (AP, HP, SLUG ...), the name on a paper label, the weapon
                on a small screen, its condition on a meter. A weapon without ammo gets a small box.
Top right       The clock with weekday lamps and a tear-off calendar, the place on label tape when you arrive, and a
                clipboard with the active quest: as long as it needs to be, done objectives crossed out in pencil.
Top left        The game's messages on a strip of printer paper.
Top middle      A paper compass with ink marks, punched tape for experience, a telegram with a stamp when a quest ends.
Bottom middle   A polygraph while you sneak: the calmer the pen, the better.
What you look at: key and action on label tape, a small tube with its picture, the name and the lock on paper; at water
                what a drink does: rads and H2O (without hardcore mode: health).

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.3 or newer (it finds the picture for the ammo and where a hit came from) and its requirements
- A heap replacer for large load orders (NVHR or Psycho Engine Fixes) - see the FORESKIN readme

INSTALL
-------
Install with your mod manager. In game: Shift + F11 opens the editor, Skins page, "Use" next to CRT.
(Or write Skin=CRT in Data\Config\FORESKIN\FORESKIN.ini and press F11 in game.) The HUD is built again at once, no restart.

Everything can be moved and recoloured in the editor, and 39 things can be chosen on its Options page: sizes, what the
LED bar and the small tube show, which face, the clock, how many messages and labels, the colour of the tubes (green:
90,255,120), of the paper and the tape, how see-through it all is, the fonts.

TOGETHER WITH ADDONS
--------------------
- S.H.A.F.T.: left out, the body figure in the Medi-Scope is in its place. To have it back take the names out of
  Includes= in skin.ini.
- C.O.N.D.O.M.: left out too. In power armour it would draw its HUD over this one, so the tubes stay on as they are; its
  start-up and warning sounds still play.
- B.O.N.E.R. shows the same things once more (body parts, effects): use one of them, or set Labels to 0 and the little
  figure to Off. Its usual place is on the event printer: drag it away in the editor (one drag moves the whole panel).
- Smooth Notifications: FORESKIN leaves the corner messages to it (Notify.ini, Takeover).

MAKE IT YOURS
-------------
A new face
  A folder with a face.ini in Data\Config\FORESKIN\Skins\CRT\face (copy one) and one of the same name in
  Data\Textures\FORESKIN\Skins\CRT\face with a_0.dds .. a_31.dds and b_0.dds .. b_31.dds: 108 x 132, DXT5, white, the
  brightness in the alpha. Eight pictures for each of four states of health; face.ini says which is which. It is then on
  the Options page.
New cartridges
  Data\Config\FORESKIN\Skins\CRT\ammo.ini names the picture for every ammo, by EditorID or by words in the name. A row is
  two pictures in Data\Textures\FORESKIN\Skins\CRT\ammo\row: <name>_a.dds (15 rounds, 26 pixels each) and <name>_b.dds
  (30 rounds, 13 pixels each), both 392 x 72. The file is read at every change of ammo: no restart. An ammo without a
  picture gets plain rounds and a line in Data\Config\FORESKIN\FORESKIN.log with its EditorID.
The scripts
  Data\NVSE\user_defined_functions\FORESKIN_CRT: Tick.gek (face, heart beat), Ammo.gek and
  Label.gek (which cartridges, what is on the label). Without them the skin still works: the face only follows your
  health and every magazine shows plain rounds.

NON-ENGLISH TEXT
----------------
The skin's fonts have Western letters only: Chinese, Japanese, Korean, Russian ... names come out garbled.
Options page, Fonts: set the four to 7 (the game's font that your language patch replaces) and restart the game.
SUCCESS and FAILED on the telegram, the weekdays and the months are pictures and stay English.
中文 / 日本語 / 한국어 / Русский 亂碼: Options 的 Fonts 四項都選 7，重開遊戲。

FILES
-----
  Data\Config\FORESKIN\Skins\CRT\  (skin.ini, ammo.ini, the faces), Data\Config\FORESKIN\Sheets\...\CRT\
  Data\Textures\FORESKIN\Skins\CRT\
  Data\Textures\Fonts\FORESKIN_CRT*  and  Data\NVSE\plugins\xfonts\FORESKIN_CRT.txt  (fonts 23 to 26)
  Data\uio\public\FORESKIN_CRT.txt  and  Data\menus\prefabs\FORESKIN_CRT\  (four numbers of its own on the HUD)
  Data\NVSE\plugins\scripts\ln_FORESKIN_CRT.txt  and  Data\NVSE\user_defined_functions\FORESKIN_CRT\
  Data\FORESKIN_CRT_Fonts_LICENSES.txt

FONTS
-----
VT323, Overpass Mono (SIL Open Font License 1.1), Special Elite, Permanent Marker (Apache License 2.0), converted for this
skin - see FORESKIN_CRT_Fonts_LICENSES.txt. The converted files stay under those licences.

PERMISSIONS
-----------
Change it, build your own skin on it, share it - free. Credit ImBald if you upload it.
