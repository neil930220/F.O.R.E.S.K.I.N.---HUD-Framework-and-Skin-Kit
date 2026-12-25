F.O.R.E.S.K.I.N. - Escape From Tarkov Hud, 1.4.3
by ImBald
=====================================================================================================

An Escape from Tarkov style HUD for Fallout: New Vegas and Tale of Two Wastelands, as a skin for
F.O.R.E.S.K.I.N.: health as pips in the bottom left, a framed AP bar, a compass with markers and
distances, an ammo count (off at first, see below), a floating enemy health bar, hardcore needs, armour and
weapon condition, and the game's own prompts, messages and subtitles restyled to match.

REQUIREMENTS
------------
- F.O.R.E.S.K.I.N. 1.4.2 or newer, 1.4.3 recommended (and its requirements)
- A heap replacer for large load orders (NVHR or Psycho Engine Fixes) - see the FORESKIN readme
- Enhanced Movement (Nexus 85459), optional: the prone pose of the posture figure

INSTALL
-------
Install with your mod manager. In game: Shift + F11 opens the editor, Skins page, "Use" next to EFT.
(Or write Skin=EFT in Data\Config\FORESKIN\FORESKIN.ini and press F11 in game.) The HUD is built again at once, no restart.

Everything can be moved and recoloured in the editor; your changes are saved in the skin at once.
The ammo count is off at first: Shift + F11, Options page, "Ammo and weapon": Ammo or Full, then "Rebuild the HUD now".

FILES
-----
  Data\Config\FORESKIN\Skins\EFT\skin.ini
  Data\Textures\FORESKIN\Skins\EFT\  (compass markers, radiation icon, posture figure, clock drums ...)
  Data\Textures\Fonts\FORESKIN_Bender*  (the Bender font, Regular and Bold, as game fonts)
  Data\NVSE\plugins\xfonts\FORESKIN_EFT.txt  (loads them as fonts 27 and 28; needs xNVSE)
  Data\FORESKIN_EFT_Fonts_OFL.txt  (the font licence)

THE POSTURE FIGURE
------------------
The soldier figure (standing / crouching / prone, helmet and armour coloured by their condition) is part of this
skin. The prone pose needs Enhanced Movement (Nexus 85459); without it the figure stands and crouches.
Since 1.3.1 it is the smooth 24-frame drawing; for other skins the same figure is the addon S.H.A.F.T. Smooth.

THE LIMB FIGURE IN THE SCREENSHOTS
----------------------------------
Not included in this mod. It is Player Limb HUD, with the body figure taken from a BodypartsUI.swf file
shared on a Korean forum (https://arca.live/b/tullius/66153856). The SWF is not ready to use: the figure
has to be extracted from it and converted into textures for Player Limb HUD.

NON-ENGLISH TEXT / 中文
-----------------------
Bender has Western Latin letters only: Chinese, Japanese, Korean, Russian, Polish, Czech, Hungarian ... item, place and quest names come out garbled.
中文 / 日本語 / 한국어 / Русский 亂碼: Options 裡 Text font 選 7、Bold font 選 8,重開遊戲。
- Shift + F11, Options page, Fonts: Text font 7 and Bold font 8 (the game's fonts, which your language patch
  replaces; another number if your patch replaced others). Restart the game. The letters keep Bender's size:
  FORESKIN measures the capitals of the fonts the game loaded. To set a size by hand: [Fonts] Fit<n> in skin.ini.
- Spanish: Bender has no upside-down question / exclamation marks; they are left out unless you pick another font.
- The compass letters N / E / S / W stay in Bender.
- S.A.C.K. follows the same choice. TASKS / [ACTIVE] / [ SUCCESS ] / [ FAILED ] of the notification cards:
  Data\Config\FORESKIN\Notify.ini, [Labels].
- By hand: Data\Config\FORESKIN\User\EFT.ini, [Options] FontText=7 and FontBold=8.

FONT
----
Bender by Oleg Zhuravlev and Ivan Gladkikh (Jovanny Lemonad), SIL Open Font License 1.1 - see
FORESKIN_EFT_Fonts_OFL.txt. The converted font files fall under that licence, not under the permissions below.

PERMISSIONS
-----------
Change it, build your own skin on it, share it - free. Credit ImBald if you upload it.

CHANGES
-------
1.4.3
- New: at water the prompt shows what a drink does, as the game's own prompt has it: RADS 14 / H2O -25 (H2O in hardcore mode
  with Stewie's Tweaks, else health). (Needs F.O.R.E.S.K.I.N. 1.4.3.)
- Changed: the game's own shield beside the enemy's bar (the enemy's armour held your hit) is hidden, it does not belong to
  this look. (Needs F.O.R.E.S.K.I.N. 1.4.3.) To have it back, take EnemyShield out of the line HideStock= in skin.ini.
- Fixed: the second digit of the hour on the clock was missing since 1.4.1 (1 :47 instead of 15:47). (Needs F.O.R.E.S.K.I.N.
  1.4.3.)
- Long quest names are drawn smaller instead of running off the right edge of the screen.
- Fixed: the third and fourth notification card's plate and the B.O.N.E.R. figure's parts were a little out of place, one
  switched-off tile (water, with the frame Tile) is back.
- 35 MB less on your disk: the posture figures' sheets, which the game never used, are gone.
- Fixed: a long task in the quest tracker ran out of the box and off the screen. It goes on in the next line now, and the
  tasks below it move down. (Needs F.O.R.E.S.K.I.N. 1.4.3.)
- Fixed: the sneak gauge was off the screen at 16:10 and 4:3 and in the middle of the view at 21:9.

1.4.2
- New: the notification cards and the banner grow with long texts: a long message goes on in the next line and its
  card grows taller and wider (up to a limit), and the cards above move up to make room.
- B42 Inspect's ammo / condition text stays at one place on the screen (it jumped between two before).
- Layout touch-ups: HP, the ammo counts (a smaller ammo name), hardcore needs, location, the cards and the quest
  tracker moved a little.
- Needs F.O.R.E.S.K.I.N. 1.4.2 (the growing cards use its new keys).

1.4.1
- New: many more options on the editor's Options page, grouped under headings: ammo count style, hardcore needs,
  location and a 12-hour clock, compass, sneak, the enemy bar and name, AP bar, low HP warning, notification cards
  (how many, how long, the task list), text colour, accent colour, HUD opacity, and the fonts.
- New: other languages - pick the game's fonts 7 / 8 as Text font / Bold font for Chinese, Japanese, Korean,
  Russian ... (your language patch's font); they are drawn at the Bender letter size by themselves.
- New: S.H.A.F.T. 2.0 built in: six figures (S.H.A.F.T., Operator, Vault Boy, each also clear style) picked on the
  Options page, with Show (always / combat / weapon out), Colours, Faint armour and Size. Old S.H.A.F.T. downloads
  are no longer needed with this skin.
- Less memory: the clock drums and notification pictures use sprite sheets.
- Needs F.O.R.E.S.K.I.N. 1.4.1.

1.4.0
- New: the game's corner messages as cards in the Escape From Tarkov look (lime pictures, a framed task list, a
  TASK COMPLETED / TASK FAILED banner) - FORESKIN 1.4.0's notifications. Notify.ini Takeover=Force if Smooth
  Notifications is installed and you want these instead.
- New: B.O.N.E.R. built in (like S.H.A.F.T.): the Escape From Tarkov style body panel - six parts that fill with
  their condition, the hit part flashes, healing pulses green, and a column of your active effects with their time
  left. Figures EFT, UMP45 and VaultBoy; all its options are on the editor's Options page. You do not need the
  separate B.O.N.E.R. download with this skin (if it is installed, this skin skips it).
- New: the quest messages as cards too (NEW TASK, objectives, quest done / failed); the game's quest popups are
  hidden.
- New: options on the editor's Options page: Plates (the dark plates behind the texts on / off) and the plate colour.
- Changed: the rows under the prompt (VAL/WG, CARRYING, TOO HEAVY, locks ...) stack and close up when one is not
  shown; the prompt widgets were laid out again on the new prompt anchor.
- Changed: the ammo count, the weapon condition bar and the weapon picture are switched off by default (since
  1.4.1: the editor's Options page, "Ammo and weapon", Ammo or Full, then Rebuild the HUD now).
- Fixed: no "<no name>" over nameless things (a scope's Hold Breath line).
- Needs F.O.R.E.S.K.I.N. 1.4.0.

1.3.1
- The posture figure is the new smooth drawing in 24 frames (the one of S.H.A.F.T. Smooth): it moves much
  more smoothly between standing, crouching and prone. The figure is a bit wider - drag it in the editor if it
  touches something.
- The prompt texts (the action, the name, VAL/WG, CARRYING ...) now sit in the middle of their plates instead
  of at the top (FORESKIN 1.3.1's PlateY=).
- Needs F.O.R.E.S.K.I.N. 1.3.1.

1.3.0
- The weapon picture above the ammo count is the new detailed black and white picture (FORESKIN 1.3.0's
  Source=WpnIconDetail) instead of the silhouette, tinted bone like the rest of the skin.
- New companion: S.A.C.K., an Escape from Tarkov style loot grid (its own download, an addon for any skin).
- Needs F.O.R.E.S.K.I.N. 1.3.0.

1.2.0
- New: the posture figure, EFT's soldier in the bottom left: it stands, crouches and goes prone with you (prone
  needs Enhanced Movement), animated in between; helmet and armour coloured by their condition.
- New: the prompt in the EFT look and floating: the game's prompt text is hidden and drawn as labels over the
  thing you look at - the action on a light plate (red while stealing), the name on a dark one, with the icon
  for what it is. Arrange it per type in the editor.
- New: compass markers of its own - 19 icons (one per map marker type, doors, undiscovered places, quest
  targets, people) with a dark outline, so they read on a bright sky.
- New: the Bender font (the one Tarkov uses) for every text of the skin, as game fonts 27 (Bender) and
  28 (Bender Bold: ammo count, level-up), at twice the resolution so big texts stay sharp. A mod that uses
  font slots 27 / 28 itself would clash.
- New: location and clock panel in the top right, for a few seconds after you arrive somewhere (a load,
  going into or out of a building, walking into a named place, fast travel, waiting or sleeping): the game
  time as a mechanical clock whose digit drums spin up and roll each minute, the date, the area and the
  place's name on a dark brush stroke. The game's own location text is hidden.
- New: health on a dark strip, empty pips in grey, and a small pointer over the last lit pip.
- Fixed: the ammo count, the weapon condition bar and the weapon picture (a white box) showed with no weapon.
  Now the ammo count shows while a weapon that uses ammo is equipped, the condition bar and the picture while
  any weapon is.
- OWNED only on things that can be stolen; the type picture turns red while stealing or pickpocketing.
- Needs F.O.R.E.S.K.I.N. 1.2.0.

1.1.0
- New: sneak gauge in the EFT look - a vertical scale with a sliding marker that shows how close the next
  detection level is (hidden, caution, detected, danger). The [HIDDEN] word is off (Enabled=1 brings it
  back).
- New: hardcore needs in the EFT look - icon, what is left out of 100 and the change per game hour.
  Armour and helmet condition moved to the right of the needs.
- New: per-type prompt layouts and the prompt icons.
- Needs F.O.R.E.S.K.I.N. 1.1.0.

1.0.1
- New: a picture of the equipped weapon above the ammo count.
- New: extra rows under the game's prompt (value per weight, count carried, lock level, key needed,
  empty, owned).
- XP bar, level-up notice, sneak text, weapon condition, ammo type and radiation rate moved; the game's
  prompt, messages, quest updates and subtitles placed anew; the hotkey bar hidden (untick Hide on the
  editor's Stock HUD page to bring it back).

1.0
- First release.
