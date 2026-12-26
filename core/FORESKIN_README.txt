F.O.R.E.S.K.I.N. 1.4.5
Fallout Overlay Rendering Engine & Skin Kit, INI-Native
by ImBald
=====================================================================================================

WHAT IT IS
----------
A HUD framework for Fallout: New Vegas and Tale of Two Wastelands. The HUD is drawn from a skin: one
skin.ini file plus its pictures. Skins can be switched, and every part can be moved, resized and
recoloured in game with the built-in editor. Every change is saved to the skin at once.

Comes with the Vanilla skin: the game's own HUD, rebuilt from the game's menu files with the game's own
pictures, at the places the game puts them - but now every part can be moved and recoloured.

More skins are separate downloads (for example the EFT skin). A skin is a folder you drop in; making
your own needs nothing but a text editor or the in-game editor (see FORESKIN_Skin_Guide.txt).


REQUIREMENTS
------------
- Fallout: New Vegas 1.4.0.525 (Steam or GOG) with xNVSE 6.3.3 or newer
    https://www.nexusmods.com/newvegas/mods/67883
- JIP LN NVSE Plugin 56.85 or newer
    https://www.nexusmods.com/newvegas/mods/58277
- JohnnyGuitar NVSE (nothing of F.O.R.E.S.K.I.N. works without it: no health, no AP, no compass)
    https://www.nexusmods.com/newvegas/mods/66927
- UIO - User Interface Organizer
    https://www.nexusmods.com/newvegas/mods/57174
- ShowOff xNVSE (the marks on the compass and the map, and the notification cards)
    https://www.nexusmods.com/newvegas/mods/72541
- A heap replacer for large load orders: New Vegas Heap Replacer (NVHR) or Psycho Engine Fixes. Without one the
  game's own memory heap is fixed at 500 MB; a load order of 1000+ mods can fill it before FORESKIN is built, and
  the game then crashes while the HUD loads (Crash Logger: "Default Heap" near 500 MB). FORESKIN itself uses only
  a few MB of it.
Optional: Vanilla UI Plus (VUI+). FORESKIN works with it (its menus keep their settings, and Font=VUI in a skin is
your VUI+ HUD font) and without it (Font=VUI is a game font then). VUI+ is not on Nexus - ModDB:
    https://www.moddb.com/mods/vanilla-ui-plus


INSTALL
-------
Install with your mod manager (Mod Organizer 2 or Vortex). Load it after Vanilla UI Plus (if you use it) and after any
mod that ships menus\main\hud_main_menu.xml (FORESKIN replaces that file).
The installer asks one thing:
- Full F.O.R.E.S.K.I.N.: FORESKIN draws the whole HUD with a skin. This is what the rest of this file describes.
- Circumcised (addons only - keep your HUD): the HUD file is left out. Your HUD stays what it is (the game's,
  Vanilla UI Plus's, another HUD mod's) and FORESKIN only puts the addons you install on top of it, for example
  S.H.A.F.T. No skins, nothing to order, needs UIO. To change your mind, install again and pick the other one.

No plugin (.esp), nothing is stored in your saves. Start the game, load a save: the Vanilla skin is in use.


USING IT
--------
F11              Apply skin.ini to the HUD again (after you edited it by hand).
Shift + F11      Open the editor. F11 or Esc closes it.

In the editor:
- Drag any widget with the left mouse button. It snaps to the screen edges and centre and to other
  widgets; otherwise to a grid. Hold Ctrl to move it freely.
- "Show all widgets while editing" shows every widget, even those that are hidden right now (no weapon
  out, no enemy ...) with sample values, plus samples of the game's own HUD parts (prompt, messages,
  subtitles ...). Those samples can be dragged too.
- The panel: Settings, Palette (the skin's named colours), Stock HUD (the game's own HUD parts), Other
  mods' HUD (move or hide HUD parts other mods add, such as B42 Inspect's text), Skins (switch, or save a
  copy to start your own), and every widget with all of its keys.
- Undo, Revert (back to the skin as it was when the editor opened) and Re-read (load skin.ini again).
- While the editor is open the player is frozen and other mods' hotkeys are off. Esc, the console,
  quicksave and quickload keep working.

Some changes show at once; a few (a new widget, a different number of pips, the base size ...) need a
game restart. The editor says which, and its "Rebuild the HUD now" button shows them without a restart.

Settings: Data\Config\FORESKIN\FORESKIN.ini (the editor's Settings page changes the common ones):
  Skin          the skin in use (a folder name under Data\Config\FORESKIN\Skins)
  ReloadKey     the F11 key (DirectX scan code, 87 = F11, 0 = off)
  PeekKey       hold it to show widgets that ShowOn / ShowBelow / ShowAbove hide (0 = off)
  EditorFreeze  1 = freeze the player while the editor is open
  Snap / Grid   snapping distance (screen pixels) and grid size (skin pixels), 0 = off
  TextEvery     how often texts with a game string (ammo name, enemy name ...) refresh, in frames (default 6);
                number texts such as the ammo count follow every frame
  MarkerEvery   how often the compass markers are looked for, in frames (default 10; lower = smoother markers)


SKINS
-----
A skin is Data\Config\FORESKIN\Skins\<name>\skin.ini, its pictures are in
Data\Textures\FORESKIN\Skins\<name>\. Install a skin like any mod, then pick it on the editor's Skins page
(or write its name in FORESKIN.ini, Skin=, and press the FORESKIN key). The switch happens while you play: the
editor closes and the HUD is built again from the new skin (a few seconds; during a fight it waits until the fight
is over).

To make your own: open the editor, Skins page, "Save a copy" - then change the copy. Everything a skin can
do is in FORESKIN_Skin_Guide.txt.


COMPATIBILITY
-------------
- FORESKIN replaces menus\main\hud_main_menu.xml. Its skins can not be used together with other mods that
  replace the HUD file (other HUD frameworks and HUD skins, DarNified UI's HUD ...). Menu mods (inventory,
  Pip-Boy, dialogue ...) are not affected. With such a HUD mod, install FORESKIN "Circumcised" (see INSTALL):
  that mod keeps the HUD and FORESKIN's addons still work on top of it.
- HUD texture replacers that also change the layout of the game's HUD atlas (Interface\InterfaceShared.tai),
  like Clean Vanilla HUD (it makes the compass strip a third as wide): the Vanilla skin's compass shows huge
  letters with them. Switch such a mod off while you use a FORESKIN skin that draws the compass from the game's
  pictures - FORESKIN draws the HUD then, the replacer has nothing left to do there.
- The game's own HUD parts that a skin does not draw itself stay the game's: crosshair, activation prompt,
  messages, subtitles, quest updates, hotkeys, location name, hit indicator (and in the Vanilla skin the
  enemy health bar, the XP meter and the sneak meter). Mods that replace those parts keep working. A skin
  can restyle and move them ([Stock.*] sections).
- Smooth Notifications (and other mods that restyle the corner messages): with Notify.ini Takeover=Auto (the
  default) FORESKIN leaves the messages to it, also in a skin that draws them; Takeover=Force uses FORESKIN's cards
  instead (or switch Smooth Notifications off). The quest tracker and banner work either way.
- Tale of Two Wastelands: supported. Skin colours set to HUD follow the game's HUD colour setting - mods
  that switch the HUD colour between the Capital Wasteland and the Mojave recolour those parts too (the
  Vanilla skin uses it everywhere).
- Hardcore needs, armour, helmet and weapon condition, damage threshold, radiation and breath are read
  from the game. RAD - Radiation (is) Actually Dangerous: the AP lost to its needs is available to skins.
- Made and tested at 16:9 (2560 x 1440). Other resolutions should work: skins are placed from the screen
  edges and scaled by the screen height.


NON-ENGLISH TEXT / 中文
-----------------------
The skins draw the game's own words (item, place and quest names, messages) in the font the skin picks. Game
fonts 1 - 8 are the ones a language patch (Chinese, Japanese, Korean, Russian, Polish ...) replaces, so a skin that uses
them shows your language. A skin with its own font - the EFT skin's Bender (fonts 27 / 28), Western Latin letters only -
shows garbled or empty letters there. 中文 / 日本語 / 한국어 / Русский 亂碼: 改用遊戲字型 (7 / 8)。
- EFT skin: Shift + F11, Options page, Fonts: Text font 7 and Bold font 8 (or the fonts your patch replaced),
  then restart the game. The letters keep their size ([Fonts] Design=27 in the skin.ini: FORESKIN measures the capitals of the fonts
  the game loaded and draws the picked font at Bender's height; Fit<n>=factor sets one by hand).
  The player's choice is saved in Data\Config\FORESKIN\User\EFT.ini ([Options] FontText=7, FontBold=8).
- The words a skin writes itself (the Vanilla skin's HP, AP, H2O, FOD, SLP, RAD, CND, TOO HEAVY, NEEDS A KEY ...) are
  English in every language: change them in its skin.ini (Text=), or in the editor.
- S.A.C.K. (Font=0 in its addon.ini) follows those two options.
- The words the notification cards write themselves (TASKS, [ACTIVE], [ SUCCESS ], [ FAILED ]) are in
  Data\Config\FORESKIN\Notify.ini, [Labels] - translate them there.
- Another skin with its own font: in its skin.ini change the Font= of the texts to 7 (bold ones 8); the editor's
  Font list does the same per widget. A skin maker can offer the choice like the EFT skin does (Skin Guide: Options,
  Font=[Opt.FontText], [Fonts] Design=).
- The editor's Font list shows "follow option" entries: pick those to keep a widget on the player's choice;
  a number fixes the widget to that font.


UNINSTALL
---------
Untick or remove it in your mod manager; safe at any time, nothing is in your saves. Your settings and
skin edits are in Data\Config\FORESKIN (with MO2 partly in overwrite\config\FORESKIN).


TROUBLESHOOTING
---------------
- Data\Config\FORESKIN\FORESKIN.log (MO2: overwrite\config\FORESKIN\FORESKIN.log): what was loaded, and
  every widget that was skipped, with the reason. It is started new at every game start; the one before is kept
  as FORESKIN.prev.log. After a crash send FORESKIN.log - or FORESKIN.prev.log if you started the game again since.
  What happens while playing is only logged with [Debug] Verbose=1 in FORESKIN.ini (it costs frame time).
- nvse.log (game folder): a FORESKIN script that failed to compile.
- FORESKIN_editor.log (game folder): the editor (the one before: FORESKIN_editor.prev.log).
- The HUD looks like the plain game and the log says nothing: check that FORESKIN wins the conflict for
  menus\main\hud_main_menu.xml.
- A big load order crashes or hangs right after a save loads: raise StartDelay in FORESKIN.ini ([General], seconds,
  default 2) to 5 - 10. FORESKIN.log then shows "start: StartDelay ..." and, if the HUD was not ready yet,
  "start: the HUD is not ready ... try N of 10". Please send the CrashLogger log and FORESKIN.log with a report.


PERMISSIONS
-----------
- Skins: make them, change them, share them - free, no need to ask. A skin may build on the Vanilla skin.
- FORESKIN itself: you may modify it, include it or upload a changed version, as long as you credit ImBald
  and link back to the original page. Not on paid or monetised platforms.
- The editor uses Dear ImGui (MIT licence), see FORESKIN_imgui_LICENSE.txt.


CREDITS
-------
- Axonis - Vanilla UI Plus
- jazzisparis and LuthienAnarion - JIP LN NVSE Plugin
- The xNVSE team - xNVSE
- carxt, c6, lStewieAl and WallSoGB - JohnnyGuitar NVSE
- Omar Cornut and contributors - Dear ImGui
- Bethesda and Obsidian - Fallout: New Vegas, and the menu files the HUD skeleton is generated from;
  the weapon pictures (silhouettes and detailed pictures) are generated from the game's own weapon models

CHANGES
-------
1.4.5 (2026-12-26)
- Fixed: the compass showed no marks for people, places and quests (1.4.3 and 1.4.4), in every skin with a compass strip.

1.4.4 (2026-12-26)
- Fixed: in the editor (F11) a new text Size showed at once only on some texts. A text with no Size saved yet (about half
  of the Vanilla skin: HP, AP, Ammo, the survival needs, the target lines ...) kept its old size until the next skin
  switch or game start. Now every text changes at once.
- Fixed: Size 0 (or an empty Size) kept the last size until the next game start. Now the text goes back to the font's
  own size at once.

1.4.3 (2026-12-25)
- New widget: Widget=Map, a round map with you in the middle. Outside it is the picture of the game's world map (needs
  JohnnyGuitar NVSE), in buildings and in worlds without one a radar. Quest targets, people, doors, known places. Six
  lines of skin.ini are enough. Skin Guide section 6.
- New channels: the companion who is worst off (MateKind, MateHP, MateStamina, MateName, MateCount), your caps and what
  came or went (CapsNow, CapsDelta, CapsDir), where the last hit came from (HitAngle, HitBearing, HitAge), the picture of
  the ammo in your weapon by a table of the skin (Source=AmmoPic, ammo.ini). Skin Guide section 12.
- New channels at water: the rads and the water (or health) that the game's own prompt shows beside Drink (TgtRads, TgtH2O,
  TgtHeal), for skins that hide that prompt. Skin Guide section 12.
- New for skins: HideStock=EnemyShield hides the shield the game shows when an enemy's armour held your hit (EFT has it; in
  every other skin it stays). Skin Guide section 2.
- New in formulas: Lines.<Widget>, how many lines a text takes. Skin Guide section 8.
- All of these run only while the skin or an addon uses them: a skin without them costs nothing more. The same now for the
  active effects (Fx channels).
- New: a message at the game start when a plugin FORESKIN cannot run without is missing or too old (xNVSE 6.3.3, JIP LN NVSE,
  JohnnyGuitar NVSE, UIO). Before there was just no HUD.
- New for skins: [Foreign.<name>] Anchor=Right / Center, for screens that are not 16:9 (editor: "Keeps to").
- Fixed: a % in a name (your ammo, the thing you look at, an effect, the area) could freeze or crash the game. It was shown
  twice as well: "50%% ...".
- Fixed: after a second save load in one session, or one press of the F.O.R.E.S.K.I.N. key, the limb hit flashes, the
  "new task" card and the quest completed / failed banner did not come any more.
- Faster: once very many texts were in use at the same time (a fight, a skin change), xNVSE needed up to 30 times as long for
  every new text of every script, for the rest of the session. FORESKIN.dll changes that one step of xNVSE 6.4.9 in memory;
  an xNVSE it does not know is left as it is. FORESKIN.ini, [Debug] NoIdFix=1 switches it off.
- New in skins: a list whose rows move down when a long text above takes a second line (Grow= with Stretch=W, WrapFrom=Top,
  GrowTall=0). Skin Guide sections 5 and 6.
- Fixed: a text that goes on in the next line (MaxWidth=) could run up to 6 % past its width, out of its card.
- Fixed: the quest banner, a card or the quest tracker could fade in with the text of the one before for a few frames.
- Fixed: withdrawal, hunger, thirst, sleep and radiation sickness were missing in the effect list.
- Fixed: ammo names that begin with a letter that is not English (Russian, Polish, Chinese ...) lost their first word.
- Fixed: the notification card of several equal things picked up at once ("5 Stimpak(s) added") shows the name and the
  count (Stimpak x5) now.
- Fixed: the plates of the notification cards and the quest tracker did not grow with their text, and a card above
  another one that grew was drawn over it.
- Fixed: a skin that is missing (Skin= misspelled, its mod switched off) left no HUD at all. The Vanilla skin is used
  and a box says so; switching to such a skin in game leaves the HUD as it is.
- Fixed (editor): moving, undo, redo and revert put a growing card, its texts and a widget with a formula in X / Y at
  the wrong place until the next rebuild.
- Fixed (editor): undo, redo and revert no longer stop the game for seconds; Esc closes the editor again.
- Fixed (editor): Esc that only ended typing in a text field closed the whole editor.
- Fixed (editor): skin.ini keeps its comments, blank lines and letters that are not English when it is saved; what you change
  shows the same as after a rebuild; letters typed with AltGr; the mouse wheel scrolls the panel.
- Fixed: the prompt's value (VAL) was always 0; open water has its line again; ammo weighs nothing outside hardcore mode;
  a load door's key shows from both sides.
- Fixed: after loading an older save no false "caps", quest or place cards and no kill mark for an enemy of the other game.
- Fixed: loading a save counted as putting on or taking off the power armour (its ages StPAAge / StPAOffAge started anew).
- Fixed: several new quests or objectives at once came as one card; a card is no longer pushed off before you could read it.
- Fixed: state sections ([<Widget>@<State>]) of a widget inside another one, and after a skin switch.
- Fixed: in a house whose north is not the world's (half of them) the compass and the round map point where the game's own map
  of the house does (needs JIP LN NVSE 56.85 or newer).
- Fixed: a chem that ends, armour and clothes put on or taken off no longer flash like a hit or glow like a heal.
- Fixed: a value written as A if COND else B was read by some keys only (the clock of the EFT skin had no second hour digit).
- Fixed: the XP bar stood at 0 after a load until XP came in, the enemy bar hung too low over some creatures, and a magazine
  made bigger by a weapon mod was not noticed.
- Fixed: ShowBelow= / Opacity= / Tint= in some combinations, Fill= of turned pictures, 12-hour clocks, compass and round map
  without ShowOff NVSE, the names of colours for map markers.
- Scripts: no Return out of a While / ForEach any more. xNVSE leaves such a loop open, and the script that called goes on
  with it. For your own scripts: Break, then Return after the loop.
- The F7 test key of the notification cards is off (Notify.ini, TestKey=65 brings it back).
- Fixed: the 3D INSPECT window of S.A.C.K. could crash the game when a save was loaded while it was open.

1.4.2 (2026-12-19)
- New: long texts keep to a width. Text MaxWidth= with Fit=Wrap (the default: on in the next line), Shrink (smaller
  letters, down to MinFit=) or Both - quest names, notification cards, the tracker. Skin Guide section 6.
- New: boxes that fit their texts. Grow= makes a frame, plate or card as wide / tall as the texts in it (MaxGrow=
  caps it), Stretch= lets its children grow with it, StackOn= moves a widget by how much another one has grown (a
  column of cards). The Vanilla skin's notification cards, quest tracker and banner use them. Skin Guide section 5.
- New: Rotate= turns any widget (Icon, Fill, Bar, Pips, Rect, Text) in degrees, also live from a formula (a needle:
  Rotate=HPRatio * 180); children turn with their parent.
- New: the editor's "Rebuild the HUD now" button builds the HUD again from the skin (as a skin switch does), so
  changes that waited for a game restart - new widgets, options that build widgets - show at once.
- New: other mods' HUD parts can be placed at a fixed screen position ([Foreign.<name>] Fixed=1, the editor's
  "Fixed place" box), for mods that move their part themselves (B42 Inspect is added fixed).
- Fixed: random crashes after switching skins in game (Skins page) or rebuilding the HUD, mostly with Psycho Engine
  Fixes: every HUD piece FORESKIN adds now leaves room for the game's end-of-text byte, which was written one byte
  past its memory block.
- Fixed: mouse clicks no longer fire the weapon while the F11 editor or S.A.C.K.'s mouse mode is open (the DLL
  keeps the mouse buttons from the game there, also when another mod had switched attacking back on).
- Fixed: FORESKIN.log no longer reports an Addons folder without addon.ini (B.A.N.K.'s settings) as a broken addon.
- For bug reports: FORESKIN.ini [Debug] ValueCheck=1 makes the editor check the HUD's values for damage and log
  the first broken one (FORESKIN_editor.log). Off by default; the check always runs before a skin switch.
- Faster HUD numbers: number texts such as the ammo count now follow every frame (a fast gun no longer skips
  numbers). FORESKIN.ini [General] TextEvery= (texts with a game string, default 6 frames) and MarkerEvery= (how
  soon compass markers appear and follow, default 10). [Debug] NoFastText=1 = the old way.
- Fixed: the number after the ammo slash (AmmoReserve) counted the rounds in the weapon too; it is now what is
  left in your pack, like the game's HUD. New channel AmmoTotal = every round you carry.
- Fixed: the ammo count no longer flickers at the start of a reload (the game reports a full magazine for one
  frame there).
- Fixed: a white game HUD colour (R, G and B sliders at the maximum) made the colour HUD magenta in skins and addons
  (B.O.N.E.R. figure). Every HUD colour now comes through exactly.

1.4.1
- New: other languages. Skins can offer their fonts as options (Font=[Opt.FontText]); with [Fonts] Design= in
  skin.ini a text in another font (the game's font 7 / 8, which Chinese, Japanese, Korean, Russian ... patches
  replace) is drawn at the same letter size as the font the skin was made for - FORESKIN measures the fonts the
  game loaded. Fit<n>= sets a size by hand. Notify.ini [Labels] for the TASKS / ACTIVE / SUCCESS / FAILED words;
  the notification rules no longer depend on English words. See NON-ENGLISH TEXT above.
- New: headings on the editor's Options page (OptionN=- | Title), up to 128 option lines, (restart) shown on the
  options that need it. [Skin] Opacity= fades the whole skin; @Opt.X colours work in gradients; @Name,alpha keeps
  its alpha. Skin Guide section 15.
- Faster first load: fewer ini reads, the skin's tick scripts compiled one a frame after the load, and the addons
  built right after the load instead of in it ([Debug] NoAddonDefer=1 in FORESKIN.ini = the old way).
- Less memory: animated pictures are on sprite sheets - one picture per animation instead of one per frame.
- Editor: waits until the skin is built before it reads the HUD (with addons built after the load it could read a
  half-built HUD); live text sizes follow [Fonts]; the font lists name the option fonts.
- For addons: IfSetting can test options and other ini files ([Opt.] / [Ini:]) - S.H.A.F.T. 2.0's figures use it;
  the DLL keeps an INSPECT window's 3D model inside its frame (S.A.C.K., B.A.N.K.) and gives B.A.N.K. the trade
  menu's prices.
- Docs: a heap replacer (NVHR or Psycho Engine Fixes) is recommended for large load orders.

1.4.0
- New: skin options, like MCM. A skin or addon lists its choices in [Options] (toggle, choice, slider, colour,
  folder); you pick them on the editor's Options page and they are kept in Config\FORESKIN\User\ (a skin update
  does not reset them). "Options only" in the editor shows just that page. The EFT skin has Plates on / off and
  the plate colour. For skin makers: Opt.Name in formulas, @Opt.Name colours, IfSetting=Options:Name=A,
  [Opt.Name] and [Ini:file:Section:Key|default] in key values. Skin Guide section 15.
- New: the prompt, redone. The hidden game prompt is a fixed anchor now (its place, or the floating box), so what
  you drag in the editor lands where the game shows it. [Prompt] Rows= / Gap= stack the rows under the prompt:
  a row that is not shown leaves no gap. The editor has a Prompt page (anchor, row stack, a table of the prompt
  types). Things without a name (a scope's Hold Breath line) no longer show "<no name>". Skin Guide section 10.
- New: notifications. A skin with Messages in HideStock draws the game's corner messages as cards (Saving... with a
  spinner then "Game saved", items added merged into "Stimpak x5", places, karma, challenges), plus a quest tracker
  and a TASK COMPLETED / TASK FAILED banner. Config\FORESKIN\Notify.ini: which card a message becomes, colours,
  times, and Takeover (Auto steps back when Smooth Notifications is installed, Force takes over). The EFT skin has
  them; the Vanilla skin has them switched off. Skin Guide section 18.
- New: the quest messages too. A skin with Quest in HideStock shows them as cards (NEW TASK for a quest added to
  your log, objectives, quest done / failed) and hides the game's quest popups (Notify.ini QuestTakeover, works
  with or without Smooth Notifications). The EFT skin does it.
- New: active effects as channels (Fx0..Fx11: picture, time left, name; Config\FORESKIN\Effects.ini picks the
  picture), limb hit / heal pulses (LimbHit / LimbHeal, LimbMin, HealOn) and the game hours to the next hardcore
  stage (HcWaterNext ...). An Icon can show any picture channel (Source=Fx0Icon). First user: B.O.N.E.R., the body
  health panel (its own download). Skin Guide sections 6 / 12.
- New: state sections. [<Widget>@<State>] moves or hides a widget while you are in power armour, aiming, in combat,
  sneaking or have a weapon out - an addon can move or hide a skin's widgets this way. Skin Guide section 9.
- New: IfMod= / UnlessMod= (built only with or without a plugin), IfSetting= (built only when a key of the same file
  has a value), Preview=0 (left out of the editor's "show every widget"). Skin Guide section 5.
- New: Widget=Brackets - a box round every enemy on the screen (up to 8), with its distance, a health bar and a
  box that stays on a corpse for a while. Mark channels Mk0..Mk7. Skin Guide section 6.
- New: Icon Fill= - the picture fills up live with a formula (a limb figure, a battery), FillBox / FillDim /
  FillFrom. Scale= (a widget's size in percent, also from a slider option) for skins and addons. Skin Guide
  sections 5 / 6.
- New: the colour word Tint (TintR / TintG / TintB, written by an addon) and many channels: power armour (StPAAge,
  StPAOffAge, PATrained, PAModel, PAFaction, DtValue), load, limbs, hit pulse, rad rate, kill confirm, clip size,
  view sway, Flicker / Blink, SkinScale, Var0..Var7, AmmoNameUp / AmmoBaseUp / AmmoVarUp. Skin Guide section 12.
- Editor: Ctrl+Z undo and Ctrl+Y / Ctrl+Shift+Z redo, arrow keys move the selected widget (Shift = 10 pixels),
  Ctrl+F find, the window keeps its place and size, a Size setting, folding rows in the widget list, and group
  boxes: a name tag on every widget that holds others - drag it to move the whole group. The widget list is grouped
  by skin and addon; "show" picks everything, the skin, one addon or the selected widget.
- Fixed: the editor stuttered every half second while it was open. With a widget that is not built (IfMod /
  IfSetting) the editor moved and saved the wrong widgets. No more dark plate behind an empty text.
- No fixed widget limit with the FORESKIN DLL: widget slots and Text {Channel} slots are made as they are needed
  (512 widgets and 128 channel texts without it). Skin Guide section 13.
- Faster first load (about half): skin.ini is read a section at a time, flip-book frames are built in the frames
  after the load, the generated scripts are written a file at a time. F11 pushes only what changed.
- Faster while playing: the compass markers, the Recent channels and the enemy marks cost much less frame time (a
  fight went from about 2.5 to about 1 ms a frame).
- StartDelay= in FORESKIN.ini (default 2 seconds) and retries while the HUD is not ready, for big load orders.
- FORESKIN.log starts new at every game start (the last one kept as FORESKIN.prev.log, the editor's too); what
  happens while playing is only logged with [Debug] Verbose=1 in FORESKIN.ini.

1.3.1
- New: Text widget key PlateY= moves a Plate up or down, so the letters sit in its middle (a font's letters
  do not always sit in the middle of its line). Skin Guide section 6 (Text).

1.3.0
- New: detailed weapon pictures - an Icon widget with Source=WpnIconDetail shows the equipped weapon as a grey,
  lit picture with ink lines, rendered from the weapon's own model and texture (every Fallout: New Vegas and DLC
  weapon; WpnIconDetailFlip shows its real other side). Grey, so Color= tints it. Weapons without one fall back
  to a detailed picture of their type, then to the silhouette. Skin Guide section 6 (Icon). The TTW Weapon Icons
  file has them for the TTW weapons too.
- New: a script library for addons that draw themselves (Data\NVSE\user_defined_functions\FORESKIN\Lib*.gek):
  item pictures and condition, pick-up sounds, playing a .wav, taking keys from the game, following a widget the
  editor moves, palette colours as XML. Skin Guide section 17. First user: S.A.C.K., the Escape from Tarkov style
  loot grid (its own download).

1.2.0
- New: addons. An addon is an addon.ini plus its pictures (Data\Config\FORESKIN\Addons\<name>\) that FORESKIN
  puts on top of any skin. Every installed addon loads by itself; [Addons] <name>=0 in FORESKIN.ini switches one
  off. The editor lists an addon's widgets under "Addon <name>" and saves them in the addon's own file. A skin that
  has an addon built in names it in [Skin] Includes=, so nothing shows twice. First addon: S.H.A.F.T. (its own
  download). Skin Guide section 15.
- New: overlay mode. Installed "Circumcised" (see INSTALL), or when another HUD mod's hud_main_menu.xml wins,
  FORESKIN leaves the HUD to that mod and only draws the addons on top of it (needs UIO). Skin=None: FORESKIN's
  own HUD file with no skin, only the addons. Skin Guide section 16.
- New: the installer asks one thing: "Full F.O.R.E.S.K.I.N." or "Circumcised (addons only - keep your HUD)".
- Changed: Vanilla UI Plus is not needed any more. With it, its menus keep their settings and Font=VUI is its HUD
  font; without it, Font=VUI is game font 3. UIO is a requirement now.
- New: the game's prompt can float over the thing you look at: [Stock.Prompt] Float=1, with FloatX / FloatY,
  FloatEdge, FloatMax and FloatSmooth, also per prompt type. Skin Guide section 10.
- New: Plate= for text widgets - a block behind the text, exactly as wide as the text (PlatePadX / PlatePadY /
  PlateFit). For labels like the ones in the Escape From Tarkov Hud skin.
- New: move or hide HUD parts that other mods add: [Foreign.<name>] and the editor page "Other mods' HUD" - for
  example B42 Inspect's text, which has no position option of its own. Skin Guide section 11.
- New: clock and place channels for skins. The game time (ClkHour, ClkMin, ClkDate ...), rolling-digit drums
  for a mechanical clock (ClkRoll*, flip-books of 30 frames), the place you are in (LocName, LocArea, in
  capitals LocNameUp / LocAreaUp) and LocAge, the seconds since you arrived somewhere (a load, a building,
  another worldspace, a named place of the map, fast travel, waiting or sleeping). Skin Guide sections 6 / 12.
- New: posture channels (Posture, PostureAnim: standing, crouching, prone - prone comes from Enhanced Movement),
  flip-book icons (Frames= / Frame=) and colour blends along a value (@Danger > @Amber > @Bone by HelmetCndRatio).
- New: TgtPickpocket. OWNED shows only on things that can be stolen and not while pickpocketing; the stealing /
  pickpocketing picture takes the place of the type picture (TgtIcon); TgtBadge is only the lock / box state.
- Faster: at load FORESKIN writes tick scripts made for the skin in use (Data\Config\FORESKIN\Generated), and the
  parts that read the crosshair target, the prompt and the weapon picture only work when something changed. A
  skin can have up to 96 widgets and 64 text channels. [Debug] Bench=1 measures what each part costs.
- Fixed: a white box as the weapon picture with no weapon out - nothing is shown now.
- Fixed: below 1440p the mouse cursor was hidden behind the editor window.
- Fixed: the ammo name (AmmoName) stayed empty with a weapon's normal ammo; only the editor showed it.
- Vanilla skin: OWNED only on things that can be stolen; the type picture turns red while stealing.

1.1.0
- New: prompt types. FORESKIN tells what the crosshair is on (item, container, door, load door, terminal,
  person, merchant, corpse, creature, water, book, bed, workbenches, radio, casino ...) and a skin can lay
  the game's prompt out per type ([Stock.Prompt.<Type>]) and place the Tgt rows per type (MoveX.<Type> /
  MoveY.<Type>). In the editor: pick the type in the drop-down next to the prompt sample, then drag.
- New: prompt icons - a picture per prompt type (pickpocketing / stealing replace it) and badges for the
  lock or box (locked, key, lock pick, hack, empty) as picture channels TgtIcon / TgtBadge. Both skins show them.
- New: the [Locked - ...] line of the prompt can be moved (LockX / LockY, also per type).
- New: the editor's prompt sample sits on the real prompt and can show a state (stealing, too heavy,
  empty, locked / key); widgets placed by a formula (X=TgtPromptX + 1 ...) can be dragged.
- New: sneak data for skins: SneakLevel (hidden, caution, detected, danger), SneakMeter (with how close the
  next level is, for a sliding marker), SneakValue.
- New: hardcore needs as "what is left" (HcWaterLeft ...) and their change per game hour (HcWaterRate ...).
- Fixed: a long item name could push the prompt rows into each other; a name drawn on one line no longer
  sits a line too high.
- Fixed: the Tgt rows stay hidden while another mod hides the prompt (Just Loot Menu).
- Stock.Hotkeys Hide / Alpha also fade the slot boxes and the ammo-swap icon.
- Vanilla skin: per-type prompt layouts.

1.0.1
- New: weapon pictures. An Icon widget with Source=WpnIcon shows the equipped weapon: white silhouettes
  generated from the game's own models for every Fallout: New Vegas and DLC weapon, a picture per weapon
  type for the rest. The Vanilla skin shows it left of the weapon box, the EFT skin above the ammo count.
  Pictures for the Tale of Two Wastelands weapons are an optional file.
- New: what is under the crosshair as data for skins (Tgt... channels): value, weight, value per weight,
  how many you carry, over-encumbered if taken, stealing, lock level against your Lockpick / Science, key
  needed, empty container, an actor's health, and the name / action / key / lock texts. Both skins use
  them for extra rows under the game's prompt.
- New: the prompt's info row is split into a left and a right part, and the WG / VAL separator line can be
  moved, hidden or retextured (SepHide, SepAlpha, SepX, SepY, SepTexture). The editor's prompt sample is
  laid out like the real prompt.
- New: compass keys StripTexture (scroll the game's own compass strip), CenterX and the size / height of
  the people markers. The Vanilla skin now uses the game's strip.
- New: Pips can show an overlay as blocks (OverlayBlocks). The Vanilla skin shows the AP locked by the
  needs of RAD as red ticks at the left end of the AP bar.
- Fixed: the game's own compass could show as a second compass; the compass could be built several times.
- Fixed: errors in the log when the crosshair pointed at something that is not a reference.
- Vanilla skin: armour condition bar and weapon picture on, prompt / messages / quest / subtitles placed
  anew, small position fixes.
- EFT skin: XP bar, sneak text, weapon condition, ammo type and radiation rate moved; the game's prompt,
  messages, quest updates and subtitles placed anew; the hotkey bar hidden.

1.0
- First release.
