F.O.R.E.S.K.I.N. - Outlaw, 0.2 (not released)
by ImBald
=====================================================================================================

A skin for F.O.R.E.S.K.I.N., the HUD framework for Fallout: New Vegas and Tale of Two Wastelands. A western: worn
black boxes, round cores with their bars, a round map, black paint and wooden type.

WHERE IS WHAT
-------------
Top left        The round map. Outside it is the picture of the world map you see in the Pip-Boy, moving under you, with
                your direction, the quest target (on the rim when it is far), people your Perception notices (red =
                enemy), doors and the places you have found. In buildings, and in worlds without a map picture, it is a
                plain disc with rings for the distance. The rim turns red in a fight.
Left            The game's messages, the newest on top, each with its picture.
Bottom left     Weapon box  Your weapon, magazine (big) and pack (small). The ring of the target is the condition of the
                            weapon; a word over it is the kind of round (AP, HP, ...).
                Lightning   Hardcore mode: the lowest of water, food and sleep, the ring shows the three. Else rads. While
                            you take rads always those, and under water your breath.
                Heart       Health. The ring: head, body, arms, legs; a crippled one blinks red.
                Eye         Action points. The ring: how far it is to the next level.
                Discs       At the right of the bars: effects with the time they have left, worn armour, too much weight.
                Over it     Your companion with health and strength; money earned and spent; experience.
Top right       When you come to a place: time, date, area and the name, written by hand outside and printed for
                buildings and names like Vault 22. WANTED DEAD OR ALIVE while somebody is after you.
Right           The active quest and what there is to do.
Bottom right    What you look at: the key and what it does, the name, worth and weight, lock, whose it is; at water what a
                drink does: rads and H2O (without hardcore mode: health).
Bottom middle   An eye while you sneak. The more it opens, the closer they are.
Middle          A stroke of paint when a quest ends or you reach a new level; a red cross for a kill; red edges when you
                are nearly dead, and DEAD.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.3 or newer (it draws the round map and knows the companion and the caps) and its requirements
- JohnnyGuitar NVSE (the picture of the world map). Without it the round map stays a plain disc
- A heap replacer for large load orders (NVHR or Psycho Engine Fixes) - see the FORESKIN readme

INSTALL
-------
Install with your mod manager. In game: Shift + F11 opens the editor, Skins page, "Use" next to Outlaw.
(Or write Skin=Outlaw in Data\Config\FORESKIN\FORESKIN.ini and press F11 in game.) The HUD is built again at once, no restart.

Everything can be moved and recoloured in the editor, and about 50 things can be chosen on its Options page: size and
zoom of the map, whether it turns with you, what is on it, a lighter picture, bars always or only when needed, numbers,
the companion, $ or caps, clock, handwriting or type, the prompt in the corner or at the thing itself, colours, fonts.

TOGETHER WITH ADDONS
--------------------
- S.H.A.F.T.: left out, the ring of the heart is in its place. To have it back take the names out of Includes= in skin.ini -
  not together with B.O.N.E.R.: a skin and its addons have 64 options, this skin has 50, B.O.N.E.R. 14.
- B.O.N.E.R. shows body parts and effects once more: use one of them, or set "Effects and warnings" to 0.
  Its usual place is on the map: drag it away in the editor (one drag moves the whole panel).
- Smooth Notifications: FORESKIN leaves the corner messages to it (Notify.ini, Takeover).
- C.O.N.D.O.M. (the power armour HUD): left out too, it draws a HUD of its own over this one.

NON-ENGLISH TEXT
----------------
The skin's fonts have Western letters only (the written and the printed one just A-Z): Chinese, Japanese, Korean, Russian
... names come out garbled. Options page, Fonts: set the five to 7 (the game's font that your language patch replaces) and
restart the game. WANTED DEAD OR ALIVE, LEVEL, DEAD and the lines of the prompt stay English.
中文 / 日本語 / 한국어 / Русский 亂碼: Options 的 Fonts 五項都選 7，重開遊戲。

FILES
-----
  Data\Config\FORESKIN\Skins\Outlaw\skin.ini, Data\Config\FORESKIN\Sheets\...\Outlaw\
  Data\Textures\FORESKIN\Skins\Outlaw\
  Data\Textures\Fonts\FORESKIN_Outlaw*  and  Data\NVSE\plugins\xfonts\FORESKIN_Outlaw.txt  (fonts 16 to 20)
  Data\NVSE\plugins\scripts\ln_FORESKIN_Outlaw.txt  and  Data\NVSE\user_defined_functions\FORESKIN_Outlaw\
  Data\uio\public\FORESKIN_Outlaw.txt  and  Data\menus\prefabs\FORESKIN_Outlaw\Channels.xml
  Data\FORESKIN_Outlaw_Fonts_LICENSES.txt

FONTS
-----
Ysabeau, Libre Baskerville, Monsieur La Doulaise, Rokkitt (all SIL Open Font License 1.1), converted for this skin - see
FORESKIN_Outlaw_Fonts_LICENSES.txt. The converted files stay under that licence.

PERMISSIONS
-----------
Change it, build your own skin on it, share it - free. Credit ImBald if you upload it.
All pictures were drawn for this skin; nothing comes from another game.
