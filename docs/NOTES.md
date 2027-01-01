# HSF step 1 notes (2026-11-29)

Run 1 (skeleton 0.1, before the UI base bridge): game started, save loaded, no crash, 12 samples.
- VUI+ showed "installation error" on the main menu: VUI+ keeps its settings on the HUD menu root
  (loaded by its own prefabs\hudtemplates.xml: VUI+\settings.xml, VUI+\paperdoll.xml, <_VUI+>)
  and every VUI+ menu copies them with sibling(HUDMainMenu). Fix: HSF\UIBase.xml (deployed, untested).
- Engine keeps writing into hidden rect nodes: HitPoints/meter width 296 of 300, AP meter 240->232.
- Container `visible` holds the flag bit, not 0/1: HitPoints 2, Radiation 4, Sneak 128, Messages 256,
  Info 512 (or 1 when the prompt code sets it), Enemy 1 or 8, ActionPoints 1.
- SUP GetHUDVisibilityFlags (no args) = 131007 = 0x1FFBF (reticle bit 0x40 off in this setup).
- name:index paths work in GetUIFloat and GetUIString; index order = creation order for GetUIFloat, the other way round for
  GetUIString (2026-12-25, "name:index counts from two ends")
  (ActionPoints/meter:0 has _TotalWidth 300 = AP, meter:1 has 60 = CND).
- ActionPoints right texts read ARMOR / WEAPN / AMMO: labels come from Stewie's Tweaks (its ini
  contains WEAPN) - the engine side of this install is patched, so engine nodes are setup-dependent.
- Info/justify_right_text:0 follows the item under the crosshair ("--", "5", "16", "1").
- CallAfterSeconds with mode 1 compiled; no sample was taken with a menu open (menu code 0 in all 12).
- All six .gek files precompiled, including the SUP and GetActiveMenuMode ones.
- vats_menu.xml includes the standard HUDTemplates.xml, so that file must never be replaced.

Run 2 (with HSF\UIBase.xml), 2026-11-29 03:20:
- In-game screenshot: no HP, AP, compass or ammo; activation prompt (red "Steal"), location name and
  Player Limb HUD (other mod) drawn normally. Pip-Boy inventory: VUI+ layout correct, no warning.
- Sample taken with InventoryMenu open (menu code 1002): container visible = 0 for HP/AP/Enemy/Info/
  Radiation/Sneak, Messages stays 256; SUP flags unchanged (131007); meter values persist.
- CallAfterSeconds mode 1 does run while a menu is open.
- Not seen yet: radiation meter, limb figure, hardcore needs (should be hidden); enemy bar, messages,
  subtitles (should be stock). The skeleton marker also shows on the main menu and in the Pip-Boy.
- Design doc updated to rev 60: Appendix C added, section 9 node-name prefix, A.4 same-name paragraph,
  section 12 checklist (1 ticked, 2 added).

# Step 2 (deployed 2026-11-29 03:35, not yet run)
- Engine formula (decomp UpdateActorValueMeter): ratio = max(0, current) / permanent, capped at 1,
  for Health (AV 16) and ActionPoints (AV 12). Data.gek uses GetAV / GetPermAV the same way.
- Channels live on the HUD menu root (_HSF+...), declared in HSF\Channels.xml; scripts cannot create
  a trait that does not exist, so every channel must be declared.
- JIP SetGameMainLoopCallback script 1 delay modeFlag: flag 1 game mode, 2 menu mode, 8 removed on load;
  re-registering the same script is idempotent.
- Open questions this run answers: child() on the menu root (experimental _HSF+SysShowHP), texture path
  with a backslash inside an injected string (filewidth in the log), cost of 1000 data updates.

# Step 2 result (2026-11-29 03:35 run)
- All 10 .gek files precompiled. api 0.2, widgets injected, data layer started.
- bench: 1000 data updates = 11 ms (4 AV reads + 6 channel writes each) -> ~0.011 ms per frame.
- HP 327/327 ratio 1, engine meter 296/300 (37 ticks of 8) - consistent.
- AP 103.26/135 ratio 0.7649, engine meter 224 = floor(300*0.7649/8)*8 - exact match.
- child() on the menu root works (_HSF+SysShowHP = 1). Root-level show signals are usable via io().
- Backslash texture path inside an injected string works (bars drawn). filewidth reads -999 on an
  injected image, so it cannot be used to detect a missing texture.
- Screenshots: bars drawn; second screenshot after damage shows HP ~85%, AP ~66%.
- Not sampled: menu open (hide), HP below max in the log. AP sat at ~76% and drifted down slowly
  while idle - some mod caps or drains AP in this setup; engine meter agrees, so not our bug.
- Design doc rev 61: Appendix D added, perf checklist item annotated.

# Step 3 (deployed 2026-11-29 03:50, not yet run)
- Loader.gek: single file, Bar only. Reads HSF/HSF.ini [General] Skin, then HSF/Skins/<name>/skin.ini.
  px -> UI units with 960 / BaseHeight (Proportional only; PixelSnap not done).
  Position: x = screen().width * anchorX + (X*scale - W*pivotX), same for y. Pivot defaults to Anchor.
  One nested XML string per widget, injected into HUDMainMenu/HSF_Root/HSF_Skin (unloaded + re-created
  on every load). JIP InjectUIComponent hands the text to the engine's own XML reader (or UIO), so
  nested tiles are fine.
- HSF_Root.visible = HitPoints.visible > 0 (decision: framework widgets follow the engine HP group).
  _HSF+SysShowHUD is the same value as a channel.
- First use (by me) of: string + in Let, paren-expression args, Sv_Split, ToNumber, Sv_Find, Sv_Length,
  Sv_Construct with = and +=, GetUIFloatAlt. All are idioms seen in other mods' .gek files in this install.
- Probes (compile only) in HSF\Probes: p01 params, p02 call with args, p03 slicing, p04 string ==,
  p05 Sv_ToLower, p06 arrays/stringmap, p07 break/continue, p08 GetNumericINISetting, p09 SetUIStringEx,
  p10 dynamic paths in GetUIFloat/SetUIFloat/InjectUIComponent.
- Expected in step3_diag.txt: HP x=40 y=886 size 300 by 10; AP x=40 y=902 size 300 by 6.

# Step 3 result (2026-11-29 ~03:52, three loads in one game session)
- All 21 .gek files precompiled, including the 10 probes (params, call with args, slicing, string ==,
  Sv_ToLower, arrays/stringmap, break/continue, GetNumericINISetting, SetUIStringEx, dynamic paths).
- Load 1: Default skin, 2 widgets, 35 ms. HP x=40 y=886 300x10, AP x=40 y=902 300x6 - as predicted.
- Load 2: user pasted the EFT example from the design doc: 6 sections rejected with clear messages
  (Pips/Text unsupported, ShowWhen=RadIsActive not a channel), 0 widgets, no crash, 23 ms.
- Load 3: X=300 + red Fill edited without restarting: HP x=200, 2 widgets, 14 ms. Hot reload works.
- Menu open (code 1013): HSF_Root visible=0, SysShowHUD=0, widget reads return -999 while hidden?
  (GetUIFloat on the skin widgets returned -999 in menu samples and in load 2 where none existed.)
- Design doc NOT yet updated with step 3.

# Step 4 result (2026-11-29 04:07 run, read 11:05)
- 26 .gek files precompiled, none failed. Self-test: 22 of 23 correct on the first run.
- Only failure: round(2.6) gave 2.6 - the engine's <round>0</round> does nothing. Changed to
  <add>0.5</add><floor>0</floor> (deployed, NOT yet re-run; wrong for negative halves, fine for HUD use).
- Loader with expressions: 2 widgets, 17 ms. AP x=43.70 = (60 + (1-0.9445)*100) * 0.6667 - correct.
- HP was at 0.358 in every sample, so the "< 0.3 turns red" colour switch is not confirmed by the log.
- Design doc still lacks steps 3 and 4.

# Step 5a (deployed 2026-11-29 11:15, not yet run): Pips + palette
- Frame.gek(file, name, scale, W, H): shared position/visibility opening tag (Bar still has its own copy).
- Pips.gek: Count, PipSize, Gap, Value, Color, LowColor, LowAt, Shadow. Container holds _v (= value * count)
  and _r/_g/_b/_a; each pip is its own injection into a dynamic path (first runtime use of
  InjectUIComponent with an expression path; p10 only proved it compiles). Pip i shows while _v > i.
- Color.gek takes the skin file and resolves @Name through [Palette].
- round() retest case added. API 0.5, log step5_diag.txt.
- Design doc still lacks steps 3, 4, 5a.

# Step 5a result (2026-11-29 11:12 run)
- 28 .gek precompiled. round(2.6)=3 and round(2.4)+round(0.5)=3 correct. Self-test 24/24.
- Pips: HP 0.288 -> _v 5.76 -> 6 pips, red (screenshot shows 6 red pips with shadow above the teal AP bar).
  Dynamic-path InjectUIComponent works at runtime. Loader 22 ms with 20 pips + 20 shadows.
- Design doc rev 62: Appendix E covers steps 3 to 5a.

# Step 5b (deployed 2026-11-29 11:40, not yet run): Text, Rect, Parent, ammo channels
- Loader.gek is now a dispatcher: one script per widget type (Bar.gek, Pips.gek, Rect.gek, Text.gek).
- Frame.gek handles Parent: all widgets stay siblings under HSF_Skin; a child positions itself from
  sibling(HSF_<parent>) x/y/width/height and copies the parent's visible. Parent must be defined above.
- Text: up to two {Channel} parts. Segments and channel names are stored as string traits on the widget
  (_sa _sb _sc _ca _cb, _n = number of holes); HSF_Skin holds the registry (_tn, _t0.._t15).
  TextTick.gek (main-loop callback every 6 frames, game mode) rebuilds the strings with %.0f.
  Size key is NOT implemented (Font number only). Align uses justify 1/2/4 (assumed left/center/right).
- Data.gek adds AmmoClip (GetPlayerCurrentAmmoRounds), AmmoReserve (GetItemCount of GetPlayerCurrentAmmo),
  AmmoUsesAmmo, WpnIsOut (IsWeaponOut). API 0.6, log step6_diag.txt.
- First runtime use of: SetUIString with expression path/value, $int in string concatenation,
  UDF with five parameters.

# Step 5b run 1 (2026-11-29 11:25)
- 32 .gek precompiled. Rect + Parent work (plate behind HP/AP in the screenshot, AP follows HP).
  Ammo channels work: clip 20 / reserve 282, clip 0 turns uses=0 when nothing is equipped; ShowWhen works.
- Text numbers did NOT appear: Ammo=[] AmmoReserve=[/ ]. Only the first static segment was shown.
  Likely cause (not proven): a custom trait declared empty in XML is not a string trait, so
  SetUIString/GetUIString on _sa/_ca/_t0 did nothing. Fix deployed, NOT yet run: declare them as ".",
  store every piece with a leading "|" and strip it when reading. DiagText now logs the registry.

# Step 5b run 2 (2026-11-29 11:30): screenshot shows "20 / 281", white clip count right-aligned, grey reserve,
shadows present. The empty-trait diagnosis was right. Design doc rev 63 has a 5b paragraph under E.2.
Remaining for the EFT look: Icon, Bar outline/frame/recess/gradient, radiation channels + rad plate
(FitTo), Text Size, overlay on Pips, PixelSnap, [Slot.*].

# Step 5c (deployed 2026-11-29 11:50, not yet run): framed Bar + gradient, Icon
- Layer.gek(colour, file, name, texture, x, y, w, h, depth, clips): one image with a colour expression.
- Bar.gek: Size is the OUTER box. Layers back to front: Shadow, Outline, Frame (FrameLowColor/LowAt),
  Recess, Empty, then FillBox = rect with clipwindow whose width follows Value; inside it the Fill image
  and, for "A > B", a second image with lib gradient.dds (alpha ramp) in colour B, both full inner width
  with clips=1. clipwindow/clips on images is unproven (stock uses them in lists).
- Icon.gek: Texture relative to textures\HSF\Skins\<skin>\, "lib:" prefix -> textures\HSF\lib\.
- New textures: lib\gradient.dds (64x4), lib\white.dds, Skins\Default\ring.dds (test icon). API 0.7.

# Step 5c run 1 (2026-11-29 11:43): look is right, fill does not follow AP
- Screenshot colours exact (frame, recess, gradient 16,44,112 -> 21,101,105, empty). Icon shows.
- User: AP bar does not move. Diag says FillBox width does change (152.478 -> 152.012).
- Decomp Tile::FinalPostParse: a tile with clips gets its clip flag (0x80) only when ITS OWN x / y / depth
  (or image width/height) change. A clipwindow changing size does not re-clip its children.
- Fix tried: clipped layers get x = parent().width * 0.0001 + x, so the child's x changes whenever the
  window width changes (shift under 0.1 px). Layer.gek only. Unproven.

# Step 5c run 2 (11:50): x-nudge did not help (nudge XML was in skin.xml, fill still frozen)
- Conclusion: a clipwindow whose size changes at run time does not re-clip. Do not use it for animated fills.
- Bar.gek now: FillBox is a plain rect (width = value x inner width). Solid fill = 1 image, gradient = 24
  white.dds slices G0..G23, slice i at x = i/24 of inner width, width = parent width - x (max 0), depth 1+i,
  colour = A*(1-t) + B*t built from nested operators. Later slices overlap earlier ones, so no seams.
  lib/gradient.dds is no longer used by Bar. Deployed 11:5x, not run.

# Step 5c run 3 (11:56): game froze while loading the skin
- HSF.log stops after "loading skin Default"; skin.xml has only the HP widget. Bar.gek compiled fine.
- Bar XML with 24 slices in one string was about 19 KB and went through InjectUIComponent "%z" in one go.
  Earlier bars were under 5 KB. Suspect: format buffer overflow (not proven; could also be the loop).
- Rule from now: keep any one injected string small (a few KB); inject repeated pieces one by one like Pips.
- Bar.gek now injects the bar with an empty FillBox, then each slice into .../HSF_<name>/FillBox.

# Step 5c run 4 (12:00): no freeze (one-by-one injection fixed it), fill still frozen on screen
- Diag: FillBox width follows AP (146.277 -> 146.067; 124.021 earlier). Slices used parent() width.
- Guess: children reading parent().width are not re-evaluated when the parent's width changes at run time
  (io() sources do update - step 2 bar). Slices now compute width from the value expression directly.
- DiagTick now also logs G0/G12/G23 widths.

# Step 5c run 5 (12:04): AP fill moves. User confirmed; diag slices follow AP
  (ratio 0.666 -> G0 109.16, G12 27.16, G23 0). CONFIRMED RULE: a child expression reading parent()/sibling()
  width that changes at run time is NOT re-evaluated. Live values must come from io() (channels) directly.
  Clipwindow is not usable for live fills either. Still unverified: FrameLowColor below 30%, gradient banding.

# Step 5d (deployed 2026-11-29 12:2x, NOT RUN): radiation, overlay, FitTo, text zoom. API 0.8, log step8_diag.txt
- Channels: RadValue (GetAV RadiationRads), RadRatio (/1000), RadStageId (per 200), RadAlpha / RadIsActive
  (engine HUDMainMenu/RadiationMeter/radiation_bracket/alpha > 0; unproven under the skeleton).
- String "channels" RadRateText / RadRateLabel are not io() traits: Text.gek maps the names to the engine
  nodes radiation_text_value/string and radiation_text/string (stored in _pa/_pb), TextTick reads them.
- Pips.gek: every pip now carries its own visible/colour expressions (no parent() traits).
  Overlay: OverlayValue, OverlayColor, OverlayBlocks (1..12), OverlayMin (px, default pip width),
  OverlayTexture. Block k from the right: raw = v*W - k*pitch, width = clamp(raw, min, blockW),
  x = W - k*pitch - width, visible = raw > 0. Nodes O<k>, shadows OS<k>. Numbers match MUX Pips20.xml.
- Frame.gek: visible = own ShowWhen AND every ancestor's ShowWhen, compiled at load time by walking Parent
  in the INI (max 8 levels). No more sibling().visible.
- Text.gek: Zoom key (percent, stopgap until Size exists), _j (justify), _sh (has shadow); the shadow string
  is set by TextTick, not by sibling(T).
- Rect.gek: FitTo=A,B,C + Padding. Registered in HSF_Skin/HSFReg (_fn, _f0.._f7, max 8). TextTick computes
  the bounding box by script every 6 frames (Text widgets: T/width, T/height, justify) and sets x/y/size.
- Tex.gek {text, file}: texture path helper (same rules as Icon). Textures rad.dds + shade.dds copied from
  the user's MUX EFT skin into textures/HSF/Skins/Default (device only).
- DiagRad.gek; diag now 40 samples, 5 s apart. Unknowns: text zoom, T/width & T/height meaning, RadAlpha.

# Step 5d run 1 (12:21): Pips.gek and Text.gek failed to precompile: "More args provided than expected"
  on the Sv_Destruct line. RULE: Sv_Destruct takes at most 10 variables (9 worked, 11 failed) - keep to 6 per line.
  Good news from the same run: RadAlpha 91.76 / RadIsActive 1 while taking rads, engine strings "+1.4" and "RAD/SEC".

# Step 5d run 2 (12:25): screenshot OK for pips, 4 px amber overlay at 4.3 % rads, rad icon, both strings, plate
  (x=204 y=900 77.3 by 30.3 units = fits icon + unzoomed text). Loader 79 ms, 8 widgets.
- Text zoom had NO effect: <zoom>60</zoom> was in the node, text still 52 units wide (font 3 native).
  Text zoom is a UIO feature (UI Font Scaling), not engine. Why it skips our injected text: unknown.
  Try 2: <zoom> written last in the node + SetUIFloat T/zoom after injection. Diag logs T/zoom.
- User: "AP reduce of the hardcore need" missing. Source found: MUX _Script+APRV = GetVariable "fAPEffect"
  (GetFormFromMod "RAD.esp" "ADD"). In RAD.esp fAPEffect = share of max AP locked by sleep + hunger + thirst.
  New channel APLossRatio (0 when RAD.esp is absent). Bar.gek: OverlayValue / OverlayColor / OverlayTexture /
  OverlayEdge (px, black) -> node Ov (+ OvEdge), right-aligned inside the bar, depth 6/7, all read io() directly.
  EFT values: 96,76,18 + shade.dds + 1 px edge. Deployed 12:4x, not run.

# Step 5d run 3 (12:34): AP loss works. APLossRatio 0.122, Ov width 20.0 units at x 145.98, screenshot shows
  96,76,18 trough exactly where the fill ends (AP ratio 0.8796 = 1 - 0.122). Matches the MUX look.
- Text zoom try 2 failed too: T/zoom reads 60, width still 52. Facts: text zoom is UIO "UI Font Scaling";
  JIP InjectUIComponent jumps to UIO's own UIOInjectComponent when UIO is present; InjectUIXML calls
  Tile::ReadXML (the engine file reader, the path static menu files take, where zoom is known to work).
  Fonts 1-8 are stock here (font 3 = Glow_Monofonto_Medium is the smallest), so font choice cannot give 12 px.
- Try 3: Text widgets with Zoom are written to Data/Config/HSF/Generated/text_<slot>.xml and loaded with
  InjectUIXML "HUDMainMenu/HSF_Root/HSF_Skin" "Data\Config\HSF\Generated\text_<slot>.xml"; falls back to
  InjectUIComponent if the node does not appear. Deployed 12:4x, not run.

# Step 5d run 4 (12:41): zoom try 3 failed. text_0.xml / text_1.xml written, InjectUIXML loaded them (no fallback
  line in HSF.log), node exists, T/zoom = 60, text still 52 units wide and the screenshot shows full-size text.
  So the injection path is NOT the cause. Remaining differences from the working MUX text: MUX text sits in the
  menu file loaded at menu creation; uses font from globals; has VUI+ outline include. Stopped here to ask the user.
- User chose the zoom experiment (12:4x). ZoomTest.gek (HSF.ini [General] ZoomTest=1) injects HSF_Root/HSF_ZoomTest
  at x 380 y 260 with texts A..G: A zoom 100 reference, B zoom 60 last, C zoom first, D font from globals
  (_VUI+HudMainFont), E wrapwidth 400, F zoom 150, G string set by script. Control H = text written in
  Channels.xml (menu file), x 380 y 470, shown when _HSF+SysZoomTest = 1. ZoomDiag logs widths ("zoom widths:").
  Deployed, not run. Remove ZoomTest + the Channels.xml control afterwards.

# Zoom experiment result (12:47): ALL injected variants zoom correctly (A 100 big, B-E,G small, F 150 bigger).
  Widths: A=275 B=121 C=128 D=151 E=135 F=237 G=208 static=130 -> the width trait IS the zoomed width.
  So zoom on the rad text worked from try 1: "RAD/SEC" 52 units = font 3 at 60 %. My earlier reading was wrong.
  The real mismatch: MUX uses zoom 42 (and the VUI+ HudMainFont), so 60 % lines are too tall for the 13 px pitch.
  Fix: Default skin Zoom=42. Text.gek back to plain InjectUIComponent (file path removed). Experiment removed
  (ZoomTest/ZoomDiag deleted, Channels.xml control removed, HSF.ini key removed).
  ZoomTest.gek / ZoomDiag.gek on the DEVICE cannot be deleted: overwritten with an empty function.

# Step 5d run 5 (12:52): rad plate correct - two lines at zoom 42 no longer overlap, plate fits icon + text.
  Step 5d DONE. Open: FrameLowColor below 30 % unseen, Font "follow VUI+" option not done, doc Appendix E
  still lacks 5c/5d, Rule list: Sv_Destruct <= ~10 vars; parent()/sibling() widths not live; width trait of
  text is the zoomed width; keep injected strings small.

# M1 wrap-up (13:1x): doc Appendix F written (rev 64). Text: Size (px) -> zoom = Size*scale/0.19048
  (calibrated so Size 12 = MUX zoom 42 at 1440p, VUI font); Font=VUI -> <font> copied from globals
  _VUI+HudMainFont; string source AmmoName = HUDMainMenu/AmmoTypeLabel/string (engine, may be altered by
  Stewie). Default skin v1.0: rad text Font=VUI Size=12; ammo from MUX: clip X=-164 Y=-197 Size 34 (zoom 120),
  reserve +3,+22 Size 20 grey, name +46,+45 Size 16 right. Deployed, not run.

# M1 run (12:59): screenshots OK. Rad plate unchanged with Font=VUI Size=12. Ammo corner: "20 / 281" with
  "5.56 NATO Match" under it (engine AmmoTypeLabel string works despite Stewie). M1 look reached.
  Not done for M1: hide in power armor (no channel), Text Outline (Shadow used instead), FrameLowColor unseen.

# M2a (13:1x, deployed, NOT RUN): CompassStrip. API 0.9, log step9_diag.txt.
- Channel PlayerHeading = Player.GetAngle Z (0..360), written every frame by Data.gek.
- Compass.gek: rect with clipwindow (static size), Line + caps (+ shadows) via Layer.gek, then per letter
  (Letters= list, default 8, bearing i*360/n) inject KS<i>, K<i> (ticks) and LS<i>, L<i> (text) one by one.
  Each node: _d = bearing - heading, _w = _d wrapped to -180..180 with lt/gt*360, x = _w*W/fov + W/2 (- half width).
  All from io() + me(), nothing from parent() size. clips=1 on every moving node.
- Keys: Width, Height, Fov, LineY, LineWidth, LineColor, CapHeight, TickSize, TickColor, LetterY, LetterSize
  (px, same zoom formula as Text Size), LetterFont (VUI), LetterColor, Shadow.
- EFT values from MUX (units*1.5): strip under AP Y=1 px, W 252, line y 22 h 2 teal 30,118,104, caps 6 px,
  ticks 2x6 yellow 255,214,0 at line bottom, letters y 32 Size 14 VUI yellow.
- MUX facts for M2b: markers = ShowOff GetCompassTargets (actors, <10000, heading +-45, icon 19, hostile via
  IsCompassHostile) + doors GetRefsInCell 28 within 2100 (icon 16, IsCrimeOrEnemy) + map markers type 32 within
  20000 (GetMapMarkerType or 17). Distance unit = /70. Icons textures EFT\Compass\1..19.dds. Quest markers source: unknown.
- M2a run 1 (13:08): strip, line, caps, ticks and letter motion correct (heading channel and wrap work).
  Bug: two-letter labels show only the first letter ("NW" -> "N"); edge letters not cut cleanly.
  Guess: clips on a CENTER-justified text uses a clip box that does not match the drawn text.
  Fix try: letters left-justified, x = centre - me().width / 2. Deployed, not run.
- M2a run 2 (13:13): CONFIRMED. "NW" whole in the centre, edge letters cut in half by the window.
  RULE: with clips=1 use left-justified text and centre by me().width/2 - centre-justified text is clipped wrongly.

# M2b (13:2x, deployed, NOT RUN): compass markers.
- Compass.gek: MarkerCount (<=48) slots M0..Mn, image each, own traits _b (world bearing), _c hostile, _q quest,
  _v visible; x from me() _b and io() heading (same wrap as letters); colour = base + q*(Q-base) + c*(H-base);
  filename set by script. Keys MarkerCount, MarkerSize, MarkerY, MarkerTextures (folder in the skin's textures),
  MarkerColor, MarkerHostileColor, MarkerQuestColor (MUX values). Compass rect holds _mn, _mt (texture prefix);
  HSFReg holds _mk (compass name), _mu (slots used).
- MarkerTick.gek every 10 frames (game mode): ShowOff GetCompassTargets (<=10000, +-90 deg, icon 19, IsCompassHostile),
  doors GetRefsInCell 28 depth 2 within 2100 +-90 (16, IsCrimeOrEnemy), map markers 32 depth 5 within 20000 +-90
  (GetMapMarkerType if GetMapMarkerVisible == 2 else 17). Bearing = heading + GetHeadingAngle. Unused slots _v 0.
- Textures: EFT Compass 1..19.dds copied to textures/HSF/Skins/Default/compass (device only).
- M2b run 1 (13:20): WORKS. Screenshot: door icons, a red door (crime/enemy), a red actor icon; used=7.
  ShowOff GetCompassTargets returns actors under the skeleton; runtime filename change works; me() traits set
  by script update live. Loader now 130 ms (24 marker slots + compass letters). Open: distance text, quest
  markers (source unknown), slot count / load time.

# M2c (13:3x, deployed, NOT RUN): quest markers + distance.
- Quest: xNVSE GetCurrentQuestObjectiveTeleportLinks -> array per target [door..., target]; point at element 0
  (first door on the path, or the target). Icon 18, _q=1 (gold), placed first so slots never drop them.
- MarkerSlot.gek {path, slot, bearing, host, quest, file, dist}: writes M<slot> traits/filename and D<slot>
  text (string "%.0f" of dist/70, "???" over 10000, hidden when dist < 0 = actors). Text nodes D<i> have their
  own _b/_c/_q/_v and position (no parent()), left-justified, clips=1. Keys DistanceSize (10), DistanceX (27 px
  from icon left), DistanceY (16 px from MarkerY) - MUX Units text values. Diag: quest markers count, D0 text.
- M2c run 1 (13:28): distance numbers OK (white, by icons). NO quest marker: quest markers=0 every sample.
  xNVSE GetCurrentQuestObjectiveTeleportLinks gave nothing (player->GetCurrentQuestObjectiveTargets null?).
  Try 2: JIP GetActiveQuest + GetActiveObjectives + GetObjectiveTeleportLinks quest id -> [[doors..., target]]
  (target always appended). Pick the first element in the player's cell (interior) or worldspace (exterior).
  Diag logs active objectives and path ref counts. Deployed, not run.
- M2c run 2 (13:34): still no quest marker. Diag: active objectives 0, path refs 0 -> GetActiveQuest invalid or
  no objective with status&3 == 1. Next: diag prints active quest name/id and open/done objective counts
  (GetQuestObjectives q 0 / 1). Asked the user whether a quest is set active in the Pip-Boy.
- M2c run 3 (13:39): WORKS once a quest is set active in the Pip-Boy ("Following in His Footsteps", path of 5
  refs -> 1 quest marker, gold, distance 11). Earlier runs simply had no active quest. Unknown whether the xNVSE
  command would also have worked with an active quest - JIP path kept.
  Cosmetic: when two markers share a bearing their distance numbers overlap ("26" over "497").

# 13:4x (deployed, NOT RUN): distance overlap + power armor.
- Distance rows: each D<i> has _r; y = MarkerY + DistanceY + _r * DistanceSize*1.15. MarkerTick keeps an array
  of relative angles of markers that show a distance; MarkerSlot counts earlier ones within _dg degrees
  (DistanceSpacing px / px-per-degree, default 28 px) and sets _r = that count. Done at tick time from the
  relative angle, so it does not change while turning between ticks (angles between markers stay the same).
- Channel StIsInPowerArmor = IsPowerArmor (Player.GetEquippedObject 2) (same test as MUX _MUX+PA, inverted).
  Default skin: [HP] ShowWhen=!StIsInPowerArmor -> hides HP, AP, compass and rad plate (Parent chain).
  MUX instead moves the compass to the bottom centre in power armor - not done (single layout per widget).
- 13:47 / 13:49: distance rows CONFIRMED ("30" above, red "8" one row lower). Power armor CONFIRMED: channel 1,
  HSF_HP visible 0, whole bottom-left gone, ammo stays. Seen in the PA screenshot: two tiny arrows near the
  bottom right (x ~2160 px of 2560) - not ours as far as known; unidentified.

# 13:5x: enemy HP bar broken under the skeleton (user: the two tiny arrows are the enemy bar).
  Cause (same rule as the AP fill): template_meter was a rect + child image HSF_Draw copying parent().width;
  the engine resizes the meter every frame, the child never follows. Fix in build_skeleton.py: template_meter
  is the stock image again, plus <visible> parent()._HSFHide == 0 (static, so it is fine). Regenerated
  HUDTemplates.xml (only that template changed). Risk: if the engine writes the meter's visible itself, the
  vanilla HP/AP ticks would come back. MeterBackground / brackets are still rects (not drawn).
- 13:52 CORRECTION: I misread the user. They wanted an EFT-style enemy HP bar, not a fix. Template change
  REVERTED (HUDTemplates.xml back to the tested rect + HSF_Draw version, redeployed). The parent().width concern
  for the engine enemy meter remains a theory, unverified. MUX EFT has no custom enemy bar (EnemyHealth is stock).
  Data source available: JIP GetEnemyHealthTarget -> ref; GetAV Health / GetBaseAV for the ratio.

# 14:xx (deployed, NOT RUN): floating enemy bar, first version (user chose floating).
- Enemy.gek (every frame, registered in Loader): target = JIP GetEnemyHealthTarget; active = stock
  HUDMainMenu/EnemyHealth/meter/visible (engine sets trait visible on bracket/meter/text tiles 21-23) and not dead and
  on screen. Head point = GetNifBlockTranslation "Bip01 Head" 1 (+20 z), else GetPos + GetRadius clamped 40..160
  (HSFReg/_eh = 1 bone, 2 radius). JG WorldToScreen sx sy sz x y z 2 -> 0..1, y from top; returns 0 off screen.
  px = sx * HSF_Skin/_sw / HSF_Skin/_sc (new traits: screen() width, scale), y = sy*960/_sc.
- Channels: EnemyIsActive, EnemyHPRatio, EnemyHPCur, EnemyHPMax, EnemyScreenX, EnemyScreenY, EnemyDistance.
  Text source {EnemyName} -> HUDMainMenu/EnemyHealth/justify_center_text/string (stock tile is a real text).
- [Skin] HideStock=EnemyHealth: Loader sets _HSFHide=1, HSF_Draw visible 0, bracket + text alpha 0 and x -9999 (once).
- Skin 1.3: [EnemyBar] Bar TopLeft, Pivot BottomCenter, X=EnemyScreenX, Y=EnemyScreenY - 6, 110x6; [EnemyName] Text
  Align=Center at EnemyScreenY - 30. No Parent (sibling reads are not live). Deployed by running the same python patch on
  the device (python3 exists there); sha256 of all 6 files equal to the mirror.
- Unknowns: Let array := 0 result when the bone is missing; centre-aligned Text with width 0; alpha/x hide surviving
  engine writes; one frame of lag; Expr "Channel - 6".
- 14:13 run 1: NO DISPLAY. HSF.log "Enemy.gek did not compile" (nvse.log gives no reason). Rest worked: stock meter
  visible toggles 1/0 with the target, name string read ([Jericho], [Megaton Settler]), _sw 1706.67, _sc 0.6667, stock
  bracket x stayed -9999. Suspect: WorldToScreen has kParamType_ScriptVariable params; NVSE patches the default parser
  for that type only in the editor (Hooks_Editor.cpp PatchDefaultCommandParser), so "Set x to WorldToScreen ..." cannot
  compile at run time. Fix try: EnemyA = same call inside Let (NVSE expression parser handles ScriptVariable),
  EnemyB = JGLegacyWorldToScreen "var" names; Loader takes A, else B, logs which. Enemy.gek is now an empty stub.
  Probes/e1..e6 isolate each suspect line (precompile result in nvse.log). tools/patch_enemy2.py. Deployed, NOT RUN.
- 14:18 run 2: WORKS (screenshot: "Jericho" centred above a red bar). Loader took EnemyB. RULE: at run time
  WorldToScreen (ScriptVariable params) cannot compile in Set NOR in Let (probes e4, e5 failed); JGLegacyWorldToScreen
  with quoted variable names compiles and writes UDF locals (e6 ok). e1-e3 fine. Diag: ratio 0.9275, head mode 1,
  bar x/y follow the channel. Centre-aligned Text with width 0 is centred on X. Stock bar stays hidden.
  Not yet checked by the user: smoothness, non-humanoid offset, bar draining. EnemyA + probes e4/e5 can be dropped.
- 14:19 user: enemy bar "pretty smooth, ok". Next: XP bar. User chose: top centre, only while XP is gained.

# 14:2x (deployed, NOT RUN): XP bar.
- Engine (UpdateXPMeter 0x0077c4e0): tiles 44 XPBracket .. 49 XPNextLevel fade alpha 0 -> xpAlpha in 2 s on gain,
  XPAmount string "+N", XPLastLevel/XPNextLevel "%i", XPPointer x animated between _x_min and _x_max (progress),
  then all fade out; tile 50 XPLevelUp = level-up notice (alpha 0.5 s in/out, string sLevelUp label).
- Channels (Data.gek): XPIsActive (bracket visible && alpha > 0), XPAlpha (alpha/255), XPRatio ((pointer x - min) /
  (max - min), so it animates like the stock pointer), XPLevelUpActive. Text sources XPGain, XPLevel, XPNextLevel, XPLevelUp.
- HideStock=EnemyHealth,XPMeter: Loader moves HUDMainMenu/XPMeter x to -9999 once.
- Skin 1.4: [XPBar] TopCenter Y=110 300x7 gold, [XPLevel] left, [XPNext] right, [XPGain] "{XPGain} XP" above right end,
  [XPLevelUp] own line at Y=126, ShowWhen=XPLevelUpActive. No fade (pop on/off): alpha does not cascade to children
  in bethXML as far as known (MUX copies alpha into each node), fade would need per-node alpha - later.
- tools/patch_xp.py applied on both sides, sha256 equal.
- 14:26 XP bar seen working at top (diag: gain +111, level 11, bar visible). User: move to bottom centre -> skin 1.5: [XPBar] BottomCenter Y=-60, [XPLevelUp] BottomCenter Y=-100 (above the bar). patch_xp_pos.py both sides, sha 799911101e11e03e. NOT RUN.
- 14:27 user: restyle sneak too.
# 14:3x (deployed, NOT RUN): sneak indicator.
- Engine UpdateSneak 0x007732d0: tile 24 sneak_nif text; string = state word (hidden / caution / danger settings),
  systemcolor (0xFF4) 2 when in combat, combat-search or detected, else 1; alpha fades; user0 = in-combat flag.
- Channels StIsSneaking (Player.IsSneaking), SneakAlert (sneak_nif systemcolor == 2). Text source SneakText.
  Caution vs hidden cannot be told apart by number (same systemcolor 1) -> only two colours; nested if not supported.
- HideStock adds SneakMeter (x -9999). Skin 1.6: [Sneak] Text BottomCenter Y=-96 centred Size 14, red if SneakAlert
  else bone, ShowWhen=StIsSneaking; [SneakPlate] Rect FitTo=Sneak Padding 4 Fill 0,0,0,90; [XPLevelUp] moved to Y=-124.
  tools/patch_sneak.py both sides, sha equal.
- 14:32 screenshot: sneak plate + text work ('[Detected by: Harden Simms.]' - another mod writes that string, shown white, so systemcolor stayed 1 there), XP bar works at bottom but '+11 XP' overlapped the sneak plate. User: XP bar 150%, centred, above sneak. Skin 1.7: XPBar Y=-100 450x10, XPLevel/XPNext X=-+12 Y=-7 Size 18, XPGain Y=-30 Size 18, XPLevelUp Y=-170 Size 24, Sneak Y=-70. patch_xp150.py both sides, sha e770afa525bc3a46. NOT RUN.
- 14:37 user asked what is left (listed: reticle, Info prompt, messages, subtitles, quest reminder, location, CND,
  hardcore text, limbs, DT icons, grenade, breath, hotkey wheel; framework: hot reload, fades, outline). Chose hot reload.
# 14:4x (deployed, NOT RUN): hot reload key.
- Hotkey.gek (every frame, game mode): IsKeyPressed (channel SysReloadKey), edge via channel SysKeyHeld -> Call Loader,
  MessageEx "HSF: skin reloaded". Boot reads [General] ReloadKey from HSF.ini (68 = F10, 0 off) and registers it.
  Loader already ran on every save load (unload + rebuild) and JIP SetGameMainLoopCallback reuses the entry for the same
  script+ref, so repeated loads do not stack ticks. Reloads skin.ini/HSF.ini only (scripts are precompiled at start).
  Known gap: a HideStock entry removed from the skin is not un-hidden until restart. tools/patch_reload.py, sha equal.
  Also still unverified from before: XP 150% layout (skin 1.7).
- 14:57 user: F10 taken; wants an in-game drag editor (show all widgets, drag, reload on save). 14:59: key = F11.
# 15:xx (deployed, NOT RUN): F11 + layout edit mode v1.
- JIP ToggleHUDCursor 1 = cursor in game mode (camera look off, LMB firing off); GetCursorPos X/Y in UI units (top-left
  origin, by reading SetCursorPos). Main-loop callbacks test the real interface mode, so they keep running.
- HSF.ini ReloadKey=87. Hotkey.gek: F11 = reload; Shift+F11 = EditStart; F11 while editing = EditEnd 1 (save).
  EditTick.gek (own callback, returns unless channel SysIsEditing): cursor mode lost (Esc/menu) -> EditEnd 0 (cancel).
  Hover = smallest registered widget under the cursor -> HSF_EditBox (amber) + HSF_EditName; press (LMB raw/default or
  Left Alt) selects if INI X and Y hold no letters; drag sets tile x/y directly and accumulates _edx/_edy (units) on the
  widget. EditEnd 1 writes X/Y = old + delta/scale ("%.0f") with SetINIString into skin.ini, then Loader.
- Frame.gek: visible = max(chain, io(SysIsEditing)); traits _edx/_edy. Loader: node HSFEd (_wn, _w0.._w39 names of
  non-Rect widgets, _es, _eg, _eo*, _eb*, _ep*, _ek*, _ec, _sf skin file), EditBox/EditName/EditHint nodes.
- Unknown: cursor units vs tile units; LMB state readable while JIP disables it; children with Parent do not follow a
  dragged parent until save (sibling reads not live) - maybe; the game now writes skin.ini -> RE-READ skin.ini FROM THE
  DEVICE before patching it again. HSF.log gets an "edit:" line every 90 frames.
- Transfer: SendUserFile tgz -> device_commit_files to /mnt/win-extra2/fallout_nuclear_sunset/game/mods/HSF Framework (dev)/
  HSF_dev/hsf_update.tgz (real device path, not the /sessions mount) -> tar x to hsfin/up1 -> cat > dst. sha equal.
- 15:09 run: NO HUD AT ALL. Loader.gek failed to precompile at line 58: Sv_Construct with a string LITERAL as a format argument cannot be parsed (RULE: format args must be variables or numbers). Fixed: Let sHSFName := "HSF\white.dds" then pass the variable. Loader sha 6ba2b074a64d3a7f both sides. All other new scripts (Hotkey, EditStart, EditEnd, EditTick, Frame, Boot) precompiled fine. NOT RUN.
- 15:13 run: HUD back, edit mode starts (cursor state 1), grab detected (grab 1), Esc cancel works, but hover -1 always: GetCursorPos is in SCREEN PIXELS (seen up to 2368 x 1387 at 2560x1440), tiles are in UI units. Fix: cursor * 960 / GetNumericIniSetting "iSize H:Display" (prefs say 1440). EditTick sha df1cd9f235363cb2 both sides. NOT RUN.
- 15:22 user: drag WORKS. Wants a full settings UI (same Shift+F11 entry) + MUX-style immersive options.
  Agreed order (15:28): 1 panel skeleton (list, position/size, shown toggle) -> 2 immersive conditions -> 3 looks -> 4 fades.
  Reload flash question unanswered -> went with "every change saved + reloaded at once".
# 15:4x (deployed, NOT RUN): editor panel v1 (step 1).
- Panel HSF_EditPanel (EditUI.gek, called by Loader): right side, x = screen w - 440, y 70, 420 x 440 units. List rows
  L0..L23 (x 12, y 30 + 16i), highlight Hi, values V0..V8 (x 180), buttons B0..B7 (-/+ for X, Y, W, H at x 320/362,
  y 72 + 20r), B8 shown on/off (y 156), B10 revert (x 180 y 380). Helpers EditText.gek, EditBtn.gek.
- Selection = channel SysEditSel (survives reloads, index into HSFEd/_w list). Loader now lists EVERY section with a
  Widget key: prefix | normal, ~ Rect (not hoverable), ! Enabled=0 (not built, not counted as skipped).
- EditClick.gek (panel hit test, own coordinates), EditApply.gek {btn, step, dx, dy}: 0-7 X/Y/W/H -/+ (Text: Size;
  Compass: Width/Height; Pips: PipSize; else Size WxH), 8 Enabled toggle, 9 drag drop, 10 revert from skin.backup.ini;
  writes with SetINIString then calls Loader. Shift = step 10. HasAlpha.gek = formula check.
- Drag now writes on mouse release (no more save-on-F11). EditStart copies skin.ini -> skin.backup.ini with
  ReadStringFromFile/WriteStringToFile (limit 15000 chars). EditEnd only closes. EditPanel refreshes when PN/_pr == 1.
- RULES learned this session: Sv_Construct format args must be variables (string literal -> compile failure);
  GetCursorPos is in screen pixels.
- RISK: Wine WritePrivateProfileString rewrites skin.ini (comments/blank lines may change) - check the file after the
  first save. RE-SYNC skin.ini from the device before any future skin patch.
- 15:48 user: "its crash" (+ asked me to keep replying in Traditional Chinese; my previous reply slipped into English).
  Two crashes 15:46 / 15:48, each ~1 s after loading a save in Megaton, BEFORE entering the editor. CrashLogger: AI Linear
  Task Thread 1, eip = 0x41200000 (= 10.0f), ActorMover of a Megaton Settler -> corrupted pointer / heap. Same signature
  family as crashes earlier today (13:50 eip 0x42000000 in My Megaton House via Stewie EnumReferencesCloseToPoint;
  13:20 and 12:19 other float-like eips) that the user never reported. Cause NOT identified.
- 15:5x (deployed, NOT RUN): panel built lazily (EditStart / Loader only while editing) -> load is back to the pre-panel
  tile set; EnemyA attempt removed (it failed to compile on every load); HSF.ini [Debug] NoEnemy / NoMarkers switches.
  Loader 9949f0f2897b3b10, EditStart 57a477c4c66698bf, HSF.ini 081f6d09f6fa3add both sides.
- 15:53 user: "crash again, seem like diff reason". It is the SAME signature (3rd time): AI Linear Task Thread 1,
  eip 0x41200000, ActorMover of MegatonSettler10REF, identical call addresses 0x008B336A/0x0088AFDE/0x008D3587.
  This session the user used the editor (Shown toggled on HP and RadLabel many times -> 12 rebuilds in 15 s) and the
  crash came 1 s after the last rebuild. Crash eips before today look like code addresses; today's are floats
  (0x3F7FFF58 12:19, 0x42000000 13:50, 0x41200000 x3) -> float written into freed memory is the leading theory, and
  HSF is the main suspect: tiles destroyed by UnloadUIComponent (Loader on every reload; ExprTest/ExprCase at every
  boot unloads HSF_T) while something keeps a pointer. Not proven. Asked for a clean A/B: same save with HSF disabled.
- EditApply now turns the HUD cursor off around the reload (JIP clears activeTile) - EditApply sha 8179f682da7e1f17.
- Wine WritePrivateProfileString rewrote skin.ini: CRLF, blank lines dropped, new keys appended after the comment
  lines that belong to the NEXT section. Still valid, ugly. TODO: write skin.ini ourselves. Mirror re-synced from device
  (RadLabel Enabled=0 set by the user).
- 16:07 user showed Psycho Engine Fixes dashboard + Vegas Shaders UI (both Dear ImGui in their own NVSE DLLs; Psycho's
  key is F10 - that is the "other F10 hotkey"). Game ran 16:02-16:05+ with the editor, no crash after the cursor guard.
- 16:24 DECISION (user): HUD stays bethXML, the editor becomes an ImGui DLL. Hotkey stays Shift+F11 (scripts).
# 16:3x (deployed, NOT RUN): HSFEditor.dll round 1.
- Source /home/claude/hsf/editor/{src,imgui (v1.91.9),llvm-mingw-20241217-ucrt (i686 clang)}, build.sh -> build/HSFEditor.dll
  (exports NVSEPlugin_Query/Load; imports user32, kernel32, ucrt api-ms-win-crt-*). Deployed to mod NVSE/plugins/.
- No D3D hooking for drawing: xNVSE 6.4.9 sends kMessage_OnFramePresent (24) right before the game's DisplayFrame
  (0xB6B730); data = int loadingScreen. DLL draws there: own BeginScene/EndScene, RT0 = backbuffer, restores RT.
  Device = *(NiDX9Renderer@0x11F4748 + 0x288). Reset hooked via device vtable[16] (releases ImGui objects).
  ImGui objects released whenever the editor is closed.
- Bridge to scripts via NVSE script interface (kInterface_Script 6): CompileExpression("GetUIFloat
  \"HUDMainMenu/_HSF+SysIsEditing\"") polled each MainGameLoop (20); CompileScript snippets set channel SysEdCapture
  (= io.WantCaptureMouse) and run the reload (ToggleHUDCursor 0, Call Loader, ToggleHUDCursor 1). Compiled at
  DeferredInit (18).
- Input: mouse = InterfaceManager(0x11D8A80) cursorX +0x38 / cursorY +0x40 (pixels, JIP HUD cursor already on);
  buttons = GetAsyncKeyState. io.MouseDrawCursor on. Font Cousine 17px * (backbuffer h / 1440). Amber/dark style.
- UI: top-left window "HSF editor": header (skin, widget count, Reload skin), left widget tree (Parent indent, (off)),
  right page: Position / Size / Visibility / All keys - READ-ONLY. skin.ini parsed by the DLL itself (SkinFile keeps raw
  lines for later write-back; handles CRLF/LF/BOM). Log: <game root>\HSFEditor.log.
- Scripts: XML panel no longer built (EditStart/Loader), EditTick ignores HUD hover/press while SysEdCapture == 1.
  EditTick deb5054a9add79f8, EditStart 7bcddf477945916f, Loader 6fae6275b8798131, Channels 67e6800128132726, DLL 28098d2f3b6fdce0.
- 16:40 round 1 WORKS ("seem good enough"). Log: backbuffer 2560x1440, scale 1.00, BeginScene fails at OnFramePresent
  (already inside a scene) but drawing works; capture channel works (EditTick "in panel 2"); "script call failed" =
  CallFunction returns false for functions without a return value (harmless). Unexplained crash 16:35 (main thread,
  unresolved module addresses, NPC "wolfram") in the session before - log was overwritten, so unknown if DLL involved.
- 16:41 user OK for round 2. skin.ini on the device had user drags (RadIcon/RadLabel/RadValue/Ammo) via the old
  SetINIString path; mirror re-synced.
# 16:4x (deployed, NOT RUN): HSFEditor.dll 0.2 (round 2).
- Editable: X/Y (drag number, text when formula), Anchor/Pivot combos (9 places + default), size per type (Text Size,
  Compass Width/Height, Pips PipSize w/h + Count + Gap, else Size w/h), Shown checkbox (Enabled), ShowWhen text, Text +
  Align radios for Text, every key editable in "All keys", add-key row. Commit on deactivate-after-edit -> SkinFile::Set
  (replace the value in the existing line / insert after the section's last key) -> save whole file (keeps line breaks,
  comments) -> reload via bridge. Undo stack (line snapshots, 100), Revert = file as read at editor open. Hover help.
- HUD drag release: EditTick sets SysDragDX/DY (px) / SysDragWho (index) / SysDragReq=1 when SysHasDLL==1 (DLL sets it
  every 120 loops); DLL applies X/Y += d, clears SysDragReq, saves, reloads. Without the DLL the old EditApply path runs.
- Selection sync: DLL follows channel SysEditSel (set by EditTick on a HUD press).
- Keyboard: game window subclassed (GetCreationParameters hFocusWindow), WM_CHAR / key messages -> ImGui. While ImGui
  wants text, bridge snippet DisableKey(user mask) every key 1..220 not already disabled, list kept in string channel
  SysKeysOff, given back afterwards (also on close). Reload waits until keys are given back.
- Log now appends with a "game start" separator. Snippets end with SetFunctionValue 1.
- Channels added: SysHasDLL, SysDragReq, SysDragDX, SysDragDY, SysDragWho(-1), SysKeysOff("|").
  DLL f568ef049ec7310c, EditTick 6825c7439aa5a518, Channels 5f6e5ef0e523ff59.
- 16:48 user named the framework F.O.R.E.S.K.I.N. (Fallout Overlay Rendering Engine & Skin Kit, INI-Native). Proposed:
  display names now, internal prefixes (HSF) renamed once before the first public release.
- 16:54 round 2 test: saving WORKS (Enabled toggles, HUD drag "XPBar moved by -8,-3" written by the DLL, file format
  kept). Typing does NOT work: key messages 0 - the game window gets no WM_KEYDOWN/WM_CHAR (DirectInput keyboard under
  Proton). Key blocking snippets work ("game keys blocked/given back ok").
- 0.3 (deployed, NOT RUN): keyboard polled with GetAsyncKeyState each frame (state reset on editor open), ToUnicode
  for characters (shift, numlock), window hook removed. DLL 14d5e26da4fc3652.
- State on the device after the test: [Ammo] Enabled=0 (user toggled it last) -> ammo counter + its children hidden.
- 16:58 typing WORKS (0.3). Saves seen: AP X=0, Compass Y=-2/1. Keys blocked/given back each edit.
- Crash 16:51:51 (round-2 session, not reported by the user): main thread, eip 0x49445F45 (ASCII "E_DI"), psycho_engine_fixes
  frames in the stack, NPC "Enclave Captain"; came 2 s after "saved: XPBar moved by -8,-3" (= an HSF reload). Second time a
  crash follows an HSF rebuild within 1-2 s (15:53 too). Decomp check: Tile::Value::~Value (0xA09330) and ClearActions
  (0xA09200) DO unlink both directions through the global reaction map 0x11F3358 -> engine-side dangling links from
  destroyed tiles are unlikely. Cause still unknown; psycho_engine_fixes also in the 12:19 / 13:20 stacks.
  Idea for later: rebuild only the edited widget instead of the whole HSF_Skin.
- 17:00 user OK for step 2 (immersive) + display rename.
# 17:0x (deployed, NOT RUN): immersive HUD (step 2) + editor 0.4.
- New skin keys per widget: ShowOn=Weapon,Combat,Sneak,Aim,NotFull,HPChanged,APChanged,AmmoChanged,RadChanged (OR'ed,
  plus SysPeek automatically), ChangedFor (s, default 3), HideDelay (s). ShowWhen stays the hard AND condition.
- CondXml.gek {file, name}: XML piece = ShowWhen piece + ShowOn piece (built as an expression string and compiled by
  ExprTop; NotFull = "(<Value>) < 0.999", XChanged = "XRecent < ChangedFor"). Frame.gek uses it for self + ancestors.
- HideDelay on self or any ancestor -> "script path": traits _vc (own condition, live), _hd (ms), _ht, _ve, _hp ("|parent");
  visible = me()._ve max editing; name registered in HSFReg _hn/_h0.._h15. HoldTick.gek (every frame): _vc -> _ht = now+_hd;
  _ve = (_vc or now < _ht) and parent visible. Time = GetTimePlayed 0 (JG, real ms).
- Data.gek: StInCombat (Player.IsInCombat), StIsAiming (JIP GetPCUsingIronSights), HP/AP/Ammo/Rad Recent (s since change,
  via XPrev / XAt channels, GetTimePlayed 1). Hotkey.gek: SysPeek = IsKeyPressed SysPeekKey (Loader sets SysPeekKey from
  HSF.ini General:PeekKey, default 0 = off).
- Editor 0.4: title F.O.R.E.S.K.I.N.; Visibility: Shown, "Only if" (ShowWhen), ShowOn checkboxes, "changed: keep" and
  "Hide after" numbers; "Settings" page at the top of the list: peek key Set/Clear (VK -> DIK via MAPVK_VK_TO_VSC_EX,
  E0 prefix -> |0x80) written to HSF.ini by the DLL, editor key shown.
- DLL 6d7d346f51bff107, CondXml a0b9d8bf4aa59727, HoldTick 8536908f2fdef126, Frame cb87251eda09e9c6, Loader 4024de32a88ddbd2,
  Hotkey d7aa26964d0ef510, Data 968ca2f83b547f12, Channels 09f09895d5c751d4, HSF.ini 32b5260e1aa6aa53.
- 17:35 user: "not working, hp bar". Log 17:28-17:35: HP ShowOn=Weapon,Aim,NotFull, HideDelay=4 set via the editor, then many
  Enabled toggles, ShowWhen cleared (lost !StIsInPowerArmor) and once "wpnsisout" (not a channel). End state: HP Enabled=0,
  ShowWhen= (empty), Ammo Enabled=0 -> whole bottom-left + ammo gone. No script compile errors (CondXml, HoldTick ok).
  Most likely cause of "not working": while the editor is open every widget is forced visible (max SysIsEditing), so ShowOn
  / HideDelay can never be seen while editing.
- 0.5 (deployed, NOT RUN): forced visibility now uses channel SysShowAll (EditStart 1 / EditEnd 0); editor checkbox "Show all
  widgets while editing" (default on) toggles it; Visibility shows "On screen now" (GetUIFloat <widget>/visible compiled per
  selection; -999 = not built). DLL 19dbabee5b4638b7, Frame 695755772ee98717, EditStart c728fb60cfbb580b,
  EditEnd 603c6853b8cc5f09, Channels bc37a857490feeaa.
- 17:45 user (screenshot): visibility section "confusing to set". 17:47: wants only two modes: always show, or immersion
  (immersion = all the conditions).
# 17:4x (deployed, NOT RUN): editor 0.6 + CondXml HideOn.
- Visibility: Show = always / immersion (radio). Immersion = Immersive=1 key or any of ShowOn/HideOn/ShowWhen/HideDelay>0.
  Switching to always clears ShowOn, HideOn, ShowWhen, HideDelay, Immersive in one undo step (SetKeys).
  Immersion shows: "Show when any of these is true" (ShowOn grid), "'changed' lasts", "Hide after", "Always hide when"
  (new key HideOn=PowerArmor,Aim,Sneak,Combat -> CondXml adds "(A | B) == 0"), Advanced tree node = ShowWhen formula.
- On/off (Enabled) moved to a checkbox in front of each name in the left list.
- "Now" status line in words: switched off / parent hidden / always / hidden - <hide reason> / shown - <true conditions> /
  peek / counting down Hide after / hidden - waiting for <ticked>. DLL reads 10 channels each loop while editing plus the
  selected widget's visible, parent's visible and plain Value channel (compiled per selection, recompiled after reload).
- DLL 1fc8706af0a04419, CondXml fb3335d7b14de74c.
- 17:52 crash (0.6 session): main thread, eip 0x62554445 (ASCII-like), stack 0x0087DF01 <- 0x008D468E <- 0x008D44DF <-
  0x0096F1F3 <- main loop (same family as 13:20), Megaton. 2 s after an editor rebuild (17:52:33 "ShowOn = Weapon").
  Third time a crash comes 1-2 s after an HSF rebuild (15:53, 16:51, 17:52). Theory: something keeps pointers to destroyed
  HSF tiles (candidate: UIO text zoom / font scaling list - every HSF text has <zoom>) - unproven.
  Asked the user for an F11 stress test (30 reloads away from Megaton, then in Megaton, then with Text widgets off).
  Planned mitigation regardless: editor previews live (tile traits) and rebuilds once when the editor closes.
- 18:14 user: REPRODUCIBLE - clicking always then immersion (2nd rebuild) crashes. Crash 18:13:54: ui_organizer ->
  Tile::ReadFile (0xA01B00) -> BuildStorage::~ -> TileTemplate::Clear -> MemoryManager::Deallocate -> AbstractHeap
  BaseFree/TryAndDefragment = heap already corrupted when the 2nd injection frees its parse storage.
  Crashes 18:00:59 and 18:08:58 (identical): script command SetBroadcastState (0x5D8220) -> FalloutRadio -> ExtraDataList
  0x7AF430 - a radio mod script; possibly another victim of the same corruption, possibly unrelated.
  Float/ASCII EIPs only appear from 2026-11-29 (HSF work day); earlier crash logs have code-like EIPs.
- THEORY: InterfaceManager keeps raw tile pointers draggedTile +0x4C, activeTileAlt +0xBC, activeTile +0xCC. With JIP's HUD
  cursor (editor) HSF tiles become active/hovered; a rebuild destroys them; JIP ToggleHUDCursor 0 clears only activeTile;
  the engine later writes mouseover etc. into the freed tile -> heap corruption.
- 0.7 (deployed, NOT RUN): DLL nulls those three pointers (logs when non-null) right before each reload. DLL 5d2f3a12d2c4e152.
  If this holds, the fix also belongs in the script-side reload paths (Hotkey F11 / Loader) for safety.
- 18:21 user: no crash with 0.7 (13 rebuilds incl. always/immersion x5). BUT the log has no "dropping UI tile pointers"
  line = all three pointers were already null every time -> the 0.7 change did nothing; the crash is intermittent and still
  unexplained. Told the user honestly.
- 18:21 user: AP bar twitches (regen up, drop, regen). Cause: RAD.esp RADMainScript (quest, gamemode) caps current AP at
  Max*(1 - fAPEffect) with DamageAV every time it runs (same for HP at Max*(1 - rads/1000), rads >980 -> 980, >999 -> 1000);
  the game regenerates in between -> saw-tooth. Fix (deployed, NOT RUN): Data.gek clamps HPCur/HPRatio and APCur/APRatio to
  RAD's cap when RAD.esp is loaded. Data ca69858dcccf3655 (tools/patch_radcap.py).
- 18:26 user: make HP, AP, rad, compass individual. Done in skin.ini (no restart needed, F11): AP / Compass / RadIcon lose
  Parent, Anchor BottomLeft + Pivot TopLeft at the same screen spot (px @1440: HP top 1356, H 7, W 252; AP X=42 Y=-72;
  Compass X=42 Y=-62; RadIcon X=299 Y=-86). RadLabel/RadValue/RadPlate stay inside RadIcon (the rad group is one unit).
  skin.ini sha 53c67de4a61cd3fd both sides (tools/patch_unparent.py). Data.gek RAD cap still needs a restart.
- 18:32 user relayed another chat's crash analysis (screenshot): 18:13 crash happened with Psycho heap OFF (vanilla heap) ->
  Psycho only changes where corruption shows; 18:29 crash (Psycho mode 2) eip "bufv"-like garbage; running script at 18:13
  = nvseRuntimeScript221Compass (Compass.gek injecting). Timeline: crash-free play before HSF files existed (11/29 03:09);
  since 12:19 crashes 1-2 min after loads. That chat asked the user to run the A/B test (HSF unticked in MO2, same save).
  Agreed - consistent with my rebuild/tile-destroy theory.
- Deployed (NOT RUN): Boot skips ExprTest (injects + UnloadUIComponent HSF_T at EVERY boot) and DiagStart (40 samples over
  ~200 s after load = exactly the crash window) unless [Debug] RunTests=1 / RunDiag=1 (default 0). New switches NoText,
  NoHold (with existing NoEnemy, NoMarkers). Boot 3bdf95d6fc45f162, Loader d72173c825f8436a, HSF.ini 60bd70359a7669b8.
  Bisect plan if HSF is guilty: all four No* = 1 -> then switch back one at a time; then Compass Enabled=0 in the editor.
- 18:38 A/B: without HSF the same save 'seems ok' -> HSF confirmed as the trigger. Next: HSF on with RunTests/RunDiag off (default now).
- 18:42 HSF on, RunTests=0 RunDiag=0: no crash (~4 min). Suspects: ExprTest (20x inject HSF_T + UnloadUIComponent at every boot, values reading io() channels written just before) or DiagStart (40 CallAfterSeconds samples). Asked for one confirmation run with RunTests=1 only: if it crashes, inject+destroy itself is the mechanism -> the editor/F11 reload (UnloadUIComponent of HSF_Skin) shares it and must be redesigned (no destroy during a session).
- 18:47 test run: HSF.ini RunTests=1 RunDiag=0 (sha e5ee73b5418a6601). Revert to 0 after.
- 18:52 RunTests=1 alone -> CRASH ~3 min (load save, fire 40mm grenade). EIP 0x62554445 (ASCII garbage), same signature as 13:20 and 17:52 crashes; edx = deleted 40mm grenade projectile (victim, not cause). Reverted RunTests=0 (sha 60bd70359a7669b8).
  Conclusion (strong, not proven): inject tile + UnloadUIComponent corrupts the heap. Same path: Loader line 35 (unload HSF_Skin when already loaded) -> runs on F11, every editor change, and every save load after the first in one session (ln_HSF.txt runs Boot on every load).
  Plan proposed: (1) cleanup dev leftovers + Loader builds once per session (skip unload on later loads) + editor stops auto-reload (save only) as stopgap; (2) live preview: generators emit user traits (_ux/_uy/_uw/_uh/flags) and DLL sets them via SetUIFloat snippets, no rebuild.
- 19:18 LIVE ROUND 1 deployed (editor 0.8, sha da875873c9b10f16). No UnloadUIComponent at runtime any more:
  Loader keeps HSF_Skin on later loads (log "skin already built ... kept"); builds Enabled=0 widgets too (_xe0=0);
  HSFReg 40 slots (loop); HSF_Skin/_sv screen height. Frame.gek 3fe2a20fa6050d2a: traits _ax/_ay/_px/_py/_ux/_uy/_lx/_ly,
  _hb/_bx/_by/_bw/_bh (parent box read with GetUIFloat at build), x = base + bw*ax + ux - me.width*px; visibility per level
  from VisXml.gek f686c5f22b116f88 (_xeL _xoL _xfL _xwL _xqL _xsL_k _xhL_k), _vc own, _va own*ancestors, _en enabled chain,
  visible = _va*(1-_xc) max _ve*_xc max ShowAll*_en; _xc/_ri hold-script switch. HoldTick 81ea13481fd72f25 skips _xc=0.
  Hotkey 420ba40aeea589fc: F11 -> _HSF+SysReread (new channel, Channels 12078e983dd89111); EditTick c9eab8360cd9e7fb no
  EditApply fallback. DLL: LiveBatch (SetUIFloat lines, 60/part, negatives via let), CalcPos mirrors Frame maths and sets
  x/y directly too, PushVis all chain levels, restart list = diff vs snapshot taken when HSFReg first exists, placement
  check logged once ("placement check: N of M differ"). Size/colours/text/Value/Parent/Widget -> restart.
  Offline sim tools/sim/vis_sim.py: 23 visibility cases ok. Backups of replaced files: hsfin/bak_live1.
- 19:31 removed [RadPlate] and [SneakPlate] (and the plate comment) from skin.ini on request (sha 086ddeccc832eb80, before: hsfin/skin_before_plate_removal.ini). Tiles stay until restart (F11 skips sections that no longer exist). Idea: F11 could hide built widgets whose section was removed.
- 19:40 CLEANUP ROUND deployed: editor 0.8.1 (15863fc8a113a1a5): FitTo rects left to TextTick (no position push, no
  placement check), F11/Re-read switches off widgets removed from skin.ini (and those inside them) via _xeL=0, restart list
  ignores removed widgets and lists a new widget once. Scripts: Boot b9184dbfc47326be (no ExprTest/DiagStart, logs to HSF.log),
  DataStart 847fc777b193bdc6, EditStart 6a09dc8dea1d96f3, EditTick b3e4b3e536758c81 (no XML panel, formula check via _lx/_ly),
  HSF.ini 2ce766d9ab83c75b (no RunTests/RunDiag). skin.ini tidied by tools/tidy_skin.py (9b164ad721a4603b, keys verified equal,
  empty keys dropped, comments back above their sections). Retired to fallout_nuclear_sunset/HSF_dev_attic/2026-11-29/:
  20 dev .gek + Probes/ + ZoomDiag/ZoomTest stubs, overwrite diag txt files, HSF_dev transfer archives. New transfer path:
  /mnt/win-extra2/fallout_nuclear_sunset/HSF_dev_attic/incoming/. Backups: hsfin/bak_c1.
- 19:52 COLOUR ROUND (3a) deployed: editor 0.9 (0163d811b7dfe6a2). Color.gek 878d733352ae9cb7 takes a slot and returns
  4 component exprs reading me() _<slot>1r.._<slot>2a + element 4 = the trait XML (cond*(c1-c2)+c2). Slots: c (layers,
  pips, text, icon, rect, compass), a/b (bar fill slices), o (overlay). ColReg.gek writes Generated/colours.txt lines
  widget|tile(# = index)|count|slot|which(12/1/2)|key|part(all/A/B)|default(-). Loader resets the file on build.
  Not live: compass marker colours (MarkerColor...), shadows keep constant black (alpha follows the colour).
  DLL: registry loaded at snapshot; PushColour mirrors Color.gek parsing (@Palette, r,g,b[,a], A > B, A if C else B);
  shape rules (same condition text, gradient not added to a solid fill, empty/non-empty same) else restart list;
  picker popup (ColorPicker4 + palette swatches) edits in memory, pushes every 4 frames, saves on close (one undo step);
  Palette page (nav), Colours section per widget. Offline: tools/sim/col_sim.py ok. Backups hsfin/bak_col1.
- 20:03 FONTS/TEXTURES ROUND (3b) deployed: editor 0.9.1 (006f0e81ef3ceb32), Compass 686df9b955a3eee0 (LetterFont accepts
  1-30 like Text), Loader ac1a7c226107d010 (HSF_Skin/HSFVui/_vf copies globals _VUI+HudMainFont). DLL PushLook (with every
  widget push): Text T/S font, zoom (Size*scale/0.19048 or Zoom), justify + frame _j, S x/y/visible from Shadow;
  compass L#/LS# font+zoom; Icon Image/filename, Bar Ov / Pips O# filename (TexPath = Tex.gek rules). LookKeyLive for the
  restart list. Font names via GetStringIniSetting sFontFile_N:Fonts (fallback: vanilla names). Gradient swatches only
  for a bar's Fill (warning elsewhere). UNTESTED in game: runtime font switch, runtime texture switch.
- 20:15 FADE EXPERIMENT (step 4) deployed: editor 0.9.2 (bc55be87c99fc15c). Channels.xml c5af941fd77ee156: _HSF+Fade0..39 = 1.
  Loader 2ed90b833feb0262: per widget HSF_Skin/_fk = index, _fx = "|_HSF+Fade<i>,<parent chain>"; HSFReg _dn/_dt/_d0.._d39;
  FadeTick callback ([Debug] NoFade). Color 938b500ef8fb978f: alpha *= every channel in _fx. Frame 6d169de3903299fd:
  old visible formula -> _vw; visible = _vw max (Fade>0)*_fz; traits _fc _fz _fi _fo (ms) _di _fx. FadeTick 627544b50dd124e7
  moves the channel by dt/_fi or dt/_fo (dt capped 100 ms). DLL: FadeIn/FadeOut fields (immersion), PushFade live + slot
  registration. Known limits: compass markers and the compass tick/letter shadows (KS/LS, constant alpha) do not fade; a
  child without its own FadeOut vanishes at once while its parent fades out (its _va uses the parent's condition).
  Idea for that: FadeTick drives every widget's channel (0/1 at once when no fade), children gate on parents' channels.
- 20:25 GROUP FADE deployed: Frame 4d73117b39ca200c - a widget with a Parent that has a channel gates _va on
  (io(_HSF+Fade<parent _fc>) > 0) instead of copying the ancestors' conditions, and registers the parent in FadeTick.
  FadeTick 1d2f5e23418bac34: _fz=0 widgets in the list follow _vw at once (0/1). Compass e0e9c770c2a2f1be: KS/LS shadows,
  markers and distance text alphas multiply the fade channels. Sim: vis_sim.py all cases ok (children follow the channel).
- 20:26 BUG: user switched XPBar always -> immersion; "always" cleared ShowWhen=XPIsActive (also how HP lost !StIsInPowerArmor
  and RadIcon lost RadIsActive earlier). Restored XPBar ShowWhen=XPIsActive in skin.ini (live via F11, piece was built).
  FIX deployed: editor 0.9.3 (272b0e22cc335861) "always" = Immersive=0 only, "immersion" = Immersive=1, nothing deleted;
  Advanced custom formula opens by itself when a formula is set. VisXml 0a496a8a040273d1 / Frame cc1dc11aa43c91d7:
  Immersive=0 switches ShowOn/HideOn/ShowWhen/HideDelay off but keeps them (ShowWhen piece still compiled -> live back).
- 20:40 VALUE RULES (user idea: most widgets are value/max; "changes", "full", threshold) deployed: editor 0.9.4
  (197abffe23671451). VisXml dcf01726017ff424: ShowOn token "Changes" (_xg, term me()._vr*_xg0, level 0 only),
  ShowBelow / ShowAbove = percent of the widget's Value (_xb/_xt, _xu/_xv; 100 -> 0.999), counted in _xo.
  Frame 5a962e21963f8cd3: _vh/_vv (Value expr)/_vp/_vr/_vt, widgets with a Value or a "{...}" Text registered in
  HSFReg _g list. ChangeTick 7fb58769b1faa74b (new, [Debug] NoChange): _vv compare -> _vt/_vr, expiry by _xf0 (ChangedFor).
  TextTick 077d22d2e22af7ce: sets the string only when it changed, marks _vt/_vr. Loader 67dbe22d55b2f096: _gn/_g0..39,
  ChangeTick callback. Editor: "it changes for N s", "its value is anything / below / at least N %", situations
  (weapon/combat/sneak/aim), older per-stat options shown only while used; Value field under Advanced (restart).
  TokenGrid now keeps tokens it does not show. Sim: vis_sim.py all ok incl. Half/Full/Chg/always mode.
- 20:46 FREEZE WHILE EDITING deployed: editor 0.9.5 (3eee8656703564a0, Settings > Editor checkbox), EditStart 22ee1abda57d7968
  (DisablePlayerControls 1 1 1 1 1 1 1 unless [General] EditorFreeze=0, HSFEd/_pc=1), EditEnd 708998952324f717
  (EnablePlayerControls when _pc=1), Loader d826ea245328884e (HSFEd _pc), HSF.ini beb38c207ed1ab2e (EditorFreeze=1).
  UNTESTED: whether DisablePlayerControls hides any HUD part; EnablePlayerControls re-enables controls a quest had disabled.
- 20:58 LIVE SIZES deployed: editor 0.9.6 (d70cb9027f614a3b). Layout.gek 910b9c4832611c78 (new) sets all geometry of Bar,
  Icon, Rect (not FitTo), Pips, CompassStrip from skin.ini; every generator calls it after building (one source of truth).
  Formulas now read traits: Bar FillBox/G# _iw/_of, Ov/OvEdge _iw/_ix; Pips O#/OS# _ow/_of/_om/_ob/_or; Compass K/KS/L/LS/M/D
  _pd/_ox (+ D _rh/_oy), frame _dg. Bar efe33eb50143a09b, Pips e9366945bf48c72f, Compass 32173be609591405,
  Icon d94f20a90682bce0, Rect 3c477d59bd00277d. DLL: kSizeKeys per type, SizeKeyLive (thickness 0 <-> >0 vs built = restart,
  FitTo rects = restart), RunLayouts snippet (20 calls/part) before position pushes; F11/undo/revert lay out all.
  Size section got Outline/Frame/Recess/Shadow (bar), Shadow (pips), compass Fov/LineY/LineWidth/CapHeight/TickSize/
  LetterY/MarkerSize/MarkerY. Pips Count, OverlayBlocks, compass Letters/MarkerCount stay restart-only.
- 21:10 FREEZE FIX deployed (user: "now at edit mode, no hud display" - DisablePlayerControls hides the whole HUD).
  EditStart cba81c39e1c94f1b: DisableControl for codes 0..27 except 25/26 (quicksave/quickload), only those not already
  disabled; list in HSFEd/_pl ("|0,1,..."), _pc=2; reads _pl back and undoes at once if the HUD has no _pl.
  EditEnd 45f30fdee98878ff: _pc=1 -> EnablePlayerControls (old), _pc=2 -> EnableControl each listed code.
  EditTick 10214b296746c885: while a game menu is open (MenuMode) gives control 4 (attack = LMB) back (_pm=1), takes it
  again in game mode (menu clicks need LMB, OBSE note). Loader 3d9a51eb318d854c (HSFEd _pl, _pm), HSF.ini bdaa0b374a94d8b4,
  editor 0.9.7 61ac1f326709b3c8 (help text only). Backup: HSF_dev_attic/incoming/bak_freeze_r2/before.tar.
  Deploy note: device_bash cannot overwrite files (tar fails "File exists") - commit each file with device_commit_files.
  UNTESTED: HUD stays visible; IsKeyPressed 256 2 (raw) still sees LMB with control 4 disabled; MenuMode false under HUD cursor.
- 21:20 FREEZE r3 (user: "some hotkey still work" = other mods' hotkeys) deployed: EditStart 26a028f532f8c172 also
  DisableKey 1..263 except Esc(1), console(41), PrtSc(183), LMB(256), 238..255, SysReloadKey, SysPeekKey, GetControl 25/26,
  and keys already disabled; list HSFEd/_pk, _pa=1 if it disabled control 4. EditKeys b79fdac9abd63e02 (new): 1 = give
  _pk keys (and control 4 if _pa) back, 0 = take them again. EditTick e093793e58ca92f0: MenuMode edge -> _pm, EditKeys,
  log "edit: game menu N"; Alt grab reads raw (56 2). EditEnd 7f5b21b19c892a3b: controls list, EditKeys 1, resets
  _pl/_pk/_pa/_pm/_pc. Loader 536a69569310e18b (_pk, _pa). HSF.ini b3e83141feacb2dd. DLL unchanged (0.9.7).
  UNTESTED: mods reading raw input can't be stopped; whether IsKeyPressed default flag sees disabled keys.
- 21:25 FREEZE r4 (user: "a action break the edit, now it cant be open again"). Cause in nvse.log: EditKeys.gek failed to
  precompile (param iHSFOn not declared) -> EditEnd never gave the keys back -> Shift disabled -> Shift+F11 = reload only.
  Edit had ended via EditTick (HUD cursor off, "edit mode ended (0)"), no "game menu" line. Fix: EditKeys 9feec05569883da2
  (Int iHSFOn), EditEnd d6242b4131d3ecfd gives _pk keys back itself, EditStart f2fb6c8a697352ca freezes keys only if
  EditKeys compiles, Hotkey 1f5bfc7784005827 reads Shift raw (42 2/54 2) and undoes a freeze left on outside edit mode
  (_pc>0 while SysIsEditing != 1 -> EditEnd 0, log line). Lesson: a UDF's {param} must be declared as a variable.
  Still unknown: which action turned the HUD cursor off.
- 21:30 MENUS DURING EDITING (user: the action was "U, backpack mod" - its hotkey works through DisableKey, so it reads
  raw input; it ended editing by switching the HUD cursor off). Deployed: editor 0.9.8 cb0fbcbe80f66e70 (HSFEd/_pm=1 ->
  panel hidden, no capture/typing block; log "game menu open - panel hidden"), EditTick bd6e044094232502 (MenuMode 1013 =
  pause menu -> EditEnd as before (Esc closes); any other MenuMode -> _pm=1, EditKeys 1, Return; menu closed -> _pm=0,
  EditKeys 0; HUD cursor off in game mode -> ToggleHUDCursor 1, EditEnd only if it stays off; log lines),
  EditStart 88f33e8fd18b8387 / EditEnd fed26687b6511129 (_pm reset always). Backup of 0.9.7 source: tools/main_0.9.7.cpp.
  UNTESTED: whether the backpack opens a menu (MenuMode) or only kills the cursor; ToggleHUDCursor 1 right after a menu.
- 21:27 user: menus during editing "it work, well, could improve that later, not now". Freeze r4 + menu pause confirmed in game.
  Later: improve the menu-over-editor behaviour (user did not say what yet).
- 21:40 SNAP + SKINS deployed (user: "多套 skin 切換 and 拖曳對齊", plus grid). editor 0.9.9 98c0247f8ee698fc, EditTick
  2fb38a2f2492fd3e, EditStart de470e9c9a7f1480, EditEnd 68ee286750827da6, Loader 468ce9c4c3c32666 (HSFEd _sn _sg _sgx _sgy),
  HSF.ini 3dba2e69faa31135 ([General] Snap=6 screen px, Grid=10 skin px, 0 = off).
  Snapping (EditTick, drag branch): dragged box = HSF_EditBox (x + _ekx, w/h); targets = screen (0.._sw x 0..960) and every
  other visible widget not inside it (_hp != dragged); per axis L/R to l/r and C to c (5 pairs), nearest within
  Snap*960/iSizeH wins; guide lines HSFEd/_sgx/_sgy (HUD units, < -99998 none) drawn by the DLL (foreground, light blue);
  an axis with no snap goes to the grid: offset (_ux + _edx)/_sc rounded to Grid. Ctrl (29/157 raw) = free. DLL rounds
  drag results to 2 decimals. Settings page: Snap checkbox + distance 1..30, Grid checkbox + step 1..100 (live push).
  Skins page (nav "Skins"): lists Data\Config\HSF\Skins\*\skin.ini (Name/Author/Version), "Use" = SwitchSkin (HSF.ini
  Skin=, LoadSkin, g_original/backup, HSFEd/_sf, RunLayouts + ApplyLive all, restart list; [Skin] Name/Author/Version/Api
  never restart), "Save copy" = copy config folder (no skin.backup.ini) + textures folder, Name=new, then switch.
  Backup of 0.9.8 source: tools/main_0.9.8.cpp; EditTick before: tools/EditTick_before_snap.gek.
  UNTESTED: script cost of snapping per frame (~18 boxes x 10 compares), Floor/Abs in Let, guide position vs HUD,
  FindFirstFile/CopyFile through MO2 (new skins land in overwrite), switching to a skin with other widgets.
- 21:42 user: snap + grid + skins "ok, it work" (confirmed in game).
- 21:55 STOCK GAPS (user: "先補第二類"). Correction told to the user: breath meter (nif, engine sets alpha), explosive
  indicator (template_explosive_indicator images inside Explosive_positioning_rect; only MUX's text label is commented
  out) and the enemy DT icon (image) are probably still drawn by the game; truly hidden without HSF widget: weapon CND
  (in ActionPoints, _HSFHide 1), hardcore needs (HardcoreMode children are rects), the player's DT icon (DDTIcon rect).
  Deployed: DataExtra.gek cb371c9716a482a2 (new, own callback from DataStart 130f35f0782874ee, so Data.gek is safe):
  WpnHasCnd/WpnCnd/WpnCndRatio (GetHealth + GetEquippedCurrentHealth 5), HcIsActive (IsHardcore or needs > 0)/HcWater/
  HcFood/HcSleep (floored)/..Ratio (/1000), DtPlayerActive (DDTIcon or DDTIconAP visible & alpha), DtEnemyActive
  (DDTIconEnemy), BreathIsActive (BreathMeter alpha > 0)/BreathSec (JIP GetActorDiveBreath)/BreathMax (most seen)/
  BreathRatio, ExplIsActive/ExplScreenX/Y (first explosive_indicator alpha & visible; (rect + picture x + w/2) / _sc -
  a guess, logged). Transitions logged ("data: ..."). Channels.xml e1587f84073ee6c1 (+19). Tex.gek 961cfe81ce1eff26 and
  editor 0.9.10 06cbf6942f85bae4: Texture=game:path (game's own textures). Default skin.ini 23ae106c3fcff6d4 (device
  version + Version 1.8 + [WeaponCnd] bar, [HcWater]/[HcFood]/[HcSleep] texts, [PlayerDT] icon). Device before:
  stage/skin_device_before_cat2.ini. The user's copy skin "test" (in overwrite) does not get the new widgets.
  UNTESTED: everything in DataExtra (compile: GetHealth, GetEquippedCurrentHealth, IsHardcore, GetActorDiveBreath, Floor),
  DT/breath/explosive engine traits, game: texture through BSA.
- 22:05 user: "no weapon condition, Hardcore need is 0, all 0". nvse.log: "Failed to precompile ... DataExtra.gek" with no
  error text; HSF.log "DataExtra did not compile". Bisect deployed: DataExtra fadda5cf4cc7dac4 is now an empty stub;
  one file per source with its own callback from DataStart 2b2a7eae60f85ff1 (Ar_List loop, CompileScript (expr),
  <name>Alt.gek when the first does not compile; HSF.log "data part X started / did not compile"):
  DxWeapon 8560fc31e83b95b8 (GetHealth + GetEquippedCurrentHealth) / DxWeaponAlt e062607d77f89a71 (GetWeaponHealthPerc),
  DxNeeds 509b8c97576ec336 (IsHardcore) / DxNeedsAlt 76f8603f2c720a23 (needs > 0 only), DxDT 6b84796a7e7f7877,
  DxBreath 558d1435528b88b7 (GetActorDiveBreath) / DxBreathAlt ef37830a081f26ae (no seconds), DxExplosive f85a3ede02cd1e26.
  Floor is fine (EditTick grid uses it). Next: read nvse.log "Failed to precompile" lines for Dx* to see the culprit.
- 22:12 user: "still 0". nvse.log: DxNeeds AND DxNeedsAlt failed (all others compiled; DxWeapon started). Cause: the
  actor value is spelled SleepDeprevation (sic) in the game (GECK wiki Stats List), not SleepDeprivation. Fixed:
  DxNeeds 5ba5556b250d9fd4, DxNeedsAlt c4f44ff878331ce4. DxWeapon a8f1608f08fd5068: ratio from GetWeaponHealthPerc / 100
  when present (GetHealth > 0 still decides "has condition"), logs "data: weapon condition ..." when it changes.
  If the bar still shows 0: read that log line (base health / current / game percent).
- 22:20 user: "Hardcore is fixed, cnd still not display, and add armor cnd". Log: weapon data fine ("74 percent, base
  400, current 297.2, game 74.3"); the bar was skipped at build: "[WeaponCnd] Outline + Frame + Recess leave no room
  inside Size" (96x4 with Outline 1 + Recess 1). Deployed: skin.ini c3a480d4deec4284 (device version kept: the user set
  Immersive=0 on WeaponCnd and HcWater, disabled PlayerDT, moved RadIcon/XPGain/XPLevelUp/PlayerDT; WeaponCnd Size 96x7;
  new [ArmorCnd] "ARM {ArmorCnd}" X=266 and [HelmetCnd] "HLM {HelmetCnd}" X=340 on the hardcore row Y=-118).
  DxArmor 3aee602e4a5b9b15 (slot 2 body; helmet slot 0 else 10; GetHealth + GetEquippedCurrentHealth; logs on change),
  DataStart 24ba7c8be8b677f9 (+DxArmor), Channels 1ee8563ebfea1a8e (+Armor*/Helmet*). Text widgets 16 -> 32:
  Loader aba1f093bc52a264 builds HSF_Skin _t0.._t31 in a loop (was one 482-char literal), Text.gek 86fe77f5220a5ef8.
  Before: stage/skin_device_before_armor.ini.
- 22:21 user: weapon CND bar + ARM/HLM "ok, looks good, improve can wait". Category 2 done.
- 22:35 CATEGORY 3 (user: restyle the 8 stock-drawn parts, EFT look for the Default skin, all at once). Findings: the
  game positions these containers in code (vanilla XML has no x/y either); MUX restyles Subtitles and the Info prompt by
  turning template_justify_*_text into rects and including a prefab whose text children copy parent() string and
  position themselves (sub grandparent() x) - reference only, nothing copied. Step 1 = probe, deployed:
  StockProbe.gek f5b9d59174215fd2 (TEMPORARY, from DataStart fd45f1770cc88ee2, every 30 frames while SysShowHUD):
  per container (ReticleCenter, Info, Messages, QuestStages, QuestAdded, Subtitles, Hokeys, Region_Location, root,
  Info/justify_center_hotrect, QuestReminder) lists name:index children (x, y, w x h, visible, alpha, font, zoom,
  systemcolor, string) and logs "probe ..." when it changes (60 lines per container at most); tick 40/41 moves each
  container's x by 1 and logs whether the game puts it back ("probe move ..."). Remove the probe afterwards.
- 22:50 probe results: containers are placed by the game but not reset every frame (moving x by 1 stays; QuestStages/
  QuestAdded have no x trait). ReticleCenter is hidden by moving it to -5000. Info sits at -5000 (Dynamic Interaction
  Prompts moved it). Quest titles are one justify_left_text per letter (x from the widths before). Messages =
  justify_left_text + message_icon + message_bracket. Region = justify_left_text. No hit_direction_indicator seen under
  ReticleCenter or the root. The user's list replaces: prompt (Dynamic Interaction Prompts), subtitles (Floating
  Subtitles NVSE), messages (Smooth Notifications?), hotkeys (Quick Select / Keybind Quick Display, number keys off),
  grenade indicator (Remove Vanilla Grenade Indicator + 3D Grenade Indicator), crosshair (Real Reticles). User chose
  to do all 8 anyway (framework feature).
- 22:55 STOCK HUD r1 deployed (backup HSF_dev_attic/incoming/bak_stock_r1/before.tar; local tools/bak_stock):
  HUDTemplates 796e4ed67aec4394: justify_left/center/right_text -> rects (locus, width/height = child(HSF_T)) including
  StockText.xml 7f6fa87b3849545e (HSF_T copies string/justify/wrapwidth/alpha, font/zoom/colour/alpha from the
  grandparent container's _sk _sfo _sf _sz _sco _sr _sg _sb _sa, alert colour 2 stays; HSF_TS shadow _ssh);
  message_icon/bracket -> rects with _ik 1 + StockImage.xml ed25dc8166eda5b6 (HSF_I, Icons off via _sio);
  reticle_center -> rect with HSF_R (game picture) / HSF_RC (Texture) scaled around the centre, io() channels;
  hit_direction_indicator -> rect with HSF_H (io() colour/alpha). hud_main_menu 22985ec51eb1496e: style traits on Info,
  Messages, Subtitles, Region_Location, QuestStages, QuestAdded; quest checkboxes -> rects + StockImage.
  text_box 5192322e81baa75a (button_text / PCShortcutLabel styled from grandparent Info), HotKey c78523d7e370b306
  (HK_Number / HK_Icon from io() Hk channels). Channels 899ff29099595342 (+85 _HSF+Stk*). StockStyle c896e30861df9bff
  ([Stock.Crosshair|Prompt|Messages|Quest|Subtitles|Hotkeys|Location|HitIndicator] -> channels; Size like Text,
  Zoom %, Color r,g,b/@Palette, Alpha, Hide, Shadow, Icons, X/Y, Texture via Tex.gek), run by Loader 0153a0edffc9e2dc
  and by the editor after [Stock.*] changes. StockTick cccd251c104fed54 (every frame, base/offset per container) from
  DataStart 4f0fd98226b78bb7 (probe no longer registered; StockProbe 972b892119ee2166 is a stub). Editor 0.9.11
  221b03b01b168f8d: "Stock HUD" page, [Stock.*] never on the restart list. Default skin c83a5fffbc665b4a v1.9 (EFT look:
  VUI, bone, shadow 1; messages without icons; crosshair bone 210 zoom 90; hit indicator Danger 220).
  UNTESTED: everything in-game; risks: engine casting reticle_center / hit indicator to an image tile (now rects),
  rect width from child text for the per-letter quest title, nested operators in text_box font (rewritten as add blocks).
- 23:04 user: stock HUD r1 "seems ok"; asked: "make all hud display in editor, give a default value". Deployed 23:20
  (before: tools/bak_preview): editor preview = SysIsEditing 1 and SysShowAll 1.
  Sample numbers written by the scripts that own the channels, only when the real source is inactive: Data
  5dc020d22db1f5f0 (AmmoClip 30 / Reserve 120 when AmmoUsesAmmo 0; XPRatio 0.6 when XPIsActive 0), DxWeapon
  ca46a86bae768d51 / Alt 2a352c62ef837905 (0.75), DxArmor cdbacf6a93ad121d (armour and helmet 0.75), DxNeeds
  1b730ca6ff4ec65d / Alt 91573c54eb9bd7be (250 / 120 / 400), DxBreath 1d8a88b2f0b2948a / Alt e67d0bc7e87b812f (0.6, 12 s),
  EnemyB 6795c3a717c5faa7 (0.65, 65/100, top middle: x = _sw/2/_sc, y = 270/_sc). TextTick c4420273b6cbce58: empty game
  strings get samples (5.56mm, +12, RADS, Raider, 25, 12, 13, LEVEL UP, [HIDDEN]).
  Stock samples: StockPreview.xml fc0d536e94f71484 inside HSF_Root (hud_main_menu 5e92d6805f4d2b18): HSF_PvPrm/Msg/Qst/
  Sub/Loc (style traits like the containers + StockText lines, message icon, quest checkbox), HSF_PvHk (numbers 1-4 from
  Hk channels), HSF_PvRet (crosshair from Ret channels), HSF_PvHit (HitGradientLeft from Hit channels); visible =
  SysShowAll and SysIsEditing. Preview.gek 5fdc90a992466e01 (from DataStart b07bab7fe14eee18, every frame while
  previewing) puts each at its container (on screen) or the usual place + [Stock.*] X/Y: crosshair W/2-34.5,439.5;
  prompt W/2,520; messages 25,40; quest 45,200; subtitles W/2-400,610; hotkeys W-371,483; location 45,728; hit W/2-230,390.
  UNTESTED in game.
- 23:25 user: "make a skin from the vanilla UI xml". The vanilla XML has no positions (the game places HP / AP / compass /
  enemy health in code from templates), so layout probe 2 first: StockProbe.gek 0fe41890c9be92db (TEMPORARY, from
  DataStart 6bc24434bde9bf12 every 30 frames): children (x, y, w x h, visible, alpha, font, zoom, string, filename) of
  HitPoints, ActionPoints, EnemyHealth, SneakMeter, XPMeter, RadiationMeter, root (AmmoTypeLabel, CNDArrows, DDTIcon,
  HardcoreMode, BreathMeter), HitPoints/compass_window, HardcoreMode; "probe2 ..." lines, 40 per container.

## Round vanilla_r1 (2026-11-29) - Vanilla skin + draggable stock samples (deployed, untested)
- Skins/Vanilla/skin.ini 9f782da8d543cf8b: BaseHeight 960 (= game HUD units), no HideStock (game draws EnemyHealth/XPMeter/SneakMeter),
  HSF widgets at probe-2 positions: HP/AP brackets (Icon + Atlas), 37 tick pips (PipTexture hud_tick_mark, AP Reverse=1), labels font 7,
  CompassStrip amber (approximation), H2O/FOD/SLP/RAD, DT icon, WEAPN/ARMOR 60x20 bars, ammo + ammo type (zoom 75), radiation group (ShowWhen RadAlpha > 8).
  Palette Hud 255,182,66 (fixed - does not follow the game's HUD colour setting), Alt 255,67,42 (guess).
  textures/HSF/Skins/Vanilla/compass/1..19.dds copied from Default on device.
- Framework: Icon uses Tex.gek (game:) + Atlas= key; Pips PipTexture= / Reverse= (Pips + Layout); HUDTemplates meter HSF_Draw copies
  filename + systemcolor (parent else grandparent) - needed for the native enemy meter.
- Stock sample drag: EditPv.gek (new) hover/grab/drop with fixed boxes; HSF_PvEd state node in StockPreview.xml; Preview adds _dx/_dy;
  channels _HSF+SysStkDrag{Req,Who,DX,DY}; DLL 0.9.12 ApplyStockDrag -> SetKeys [Stock.*] X/Y, clears _dx/_dy after StockStyle runs.
  EditTick 82398fc3d6a5e2d3 calls EditPv when no widget hit / while a sample is dragged. EditEnd resets HSF_PvEd.
- Probe removed from DataStart (b07bab7fe14eee18); StockProbe.gek stubbed.
- Device backups: HSF_dev_attic/incoming/bak_vanilla_r1. Local: tools/bak_*_r*, tools/main_0.9.11.cpp.
- device_commit_files needs the real path /mnt/win-extra2/fallout_nuclear_sunset/... (not the /sessions mount).
## Round vanilla_r2: user's first look (brackets/atlas OK, ticks OK, AP reverse OK). Changes: WEAPN->CND, Armor rows Enabled=0,
  LetterSize 13 / LetterY 40, MarkerTextures=vanilla (new: Compass sets _mt "@" + texatlas on markers; MarkerTick uses
  glow_hud_compass_objective_marker / glow_hud_tick_mark / glow_hud_compass_landmark, no doors), marker colours accept @Palette.
  User had moved HP/AP Y=-110, needs row Y=-149 X 150/207/260/319 in the editor - kept. Backups HSF_dev_attic/incoming/bak_vanilla_r2.
## Round hudcolor_r1: colour word HUD / HUD,alpha = the game's HUD colour, live (follows uHUDColor, e.g. TTW wasteland switch).
  DxHud.gek (new, every 15 frames) reads GetNumericINISetting "uHUDColor:Interface" (0xRRGGBBAA) -> _HSF+HudR/G/B (Channels.xml defaults 255,182,66).
  Color.gek: a side "HUD" makes its _<slot>1r/g/b traits <copy src=io() trait=_HSF+Hud*>. Compass markers: new formula
  base*(1-q-c)+Q*q+H*c with io() terms for HUD. DLL 0.9.13: ParseRGBA knows HUD (swatch uses channels), PushColour pushes only
  alpha for HUD sides, ColShapeSame needs the same HUD-ness, picker button "The game's HUD colour".
  Vanilla skin v1.2: Hud=HUD, Dim=HUD,46, needs HUD / HUD,130. User's Stock.* drags (Prompt/Subtitles/Messages/Quest) worked and are kept.
  hudcolor_r2: HUD colour lines applied on the user's final layout (game closed), skin v1.2.
  hudcolor_r3: Color.gek did not compile - Sv_Destruct with 11 names ('More args provided than expected'): split (26d0d62cc46ba5b0). Keep Sv_Destruct <= 9 names. DxHud OK: log 'game HUD colour 130,232,112'.

## Round rename_r1 (2026-11-30): FORESKIN naming + package split (dev build, untested)
- Build: /home/claude/fsk/rename.py makes /home/claude/fsk/core (FORESKIN) and /home/claude/fsk/eft (EFT skin) from hsf/mod + device copies.
  Rules: paths HSF\ / HSF/ -> FORESKIN, HSF.ini/.log -> FORESKIN.ini/.log, "HSF/HSF" -> "FORESKIN/FORESKIN", sHSFFile[10: -> [15:,
  messages [HSF] / HSF: -> FORESKIN, default skin Vanilla. Internal _HSF+ traits, HSF_* tiles, sHSF vars kept.
  Not shipped: StockProbe.gek, DataExtra.gek, HSF_dev tools, Vanilla/compass copies, test skin.
- DLL renamed FORESKIN.dll 1.0.0 (plugin name FORESKIN, log FORESKIN_editor.log in game root, default skin Vanilla).
  editor src now has FORESKIN paths; old source tools/main_0.9.13_hsfnames.cpp.
- EFT: Default skin (device copy) -> Skins/EFT, Name=EFT, Author=Bald; textures FORESKIN/Skins/EFT (rad, shade, ring, compass 1-19).
- Device: new MO2 mods "FORESKIN (dev)" (64 files) and "FORESKIN - EFT (dev)" (23 files); old "HSF Framework (dev)" to be disabled by the user.
## Round release_r1 (2026-11-30): renamed build tested OK by user (Vanilla 22/0 skipped, EFT 24/0, FORESKIN.dll loaded).
- SOURCE OF TRUTH NOW: /home/claude/fsk/core (FORESKIN) and /home/claude/fsk/eft; editor src in hsf/editor (FORESKIN paths, 1.0.0).
- Docs: core/FORESKIN_README.txt, core/FORESKIN_Skin_Guide.txt, core/FORESKIN_imgui_LICENSE.txt, eft/FORESKIN_EFT_README.txt,
  nexus/FORESKIN_nexus_page.txt (summary, requirements, permission settings, BBCode description).
- Decisions: VUI+ required (not bundled; ModDB copyleft licence - never ship VUI+ files); signature ImBald; permissions:
  skins free, FORESKIN modify/reupload with credit + link, no paid. Skin authors ImBald. Boot log says FORESKIN 1.0.
- Release zips: fsk/release/FORESKIN-1.0.zip (f6b190fcc274b5f7), FORESKIN-EFT-1.0.zip (5d74383e76853ef6), copies in HSF_dev_attic/release.
  Package Vanilla skin = user's tested layout (Stock.Quest X=-32 Y=-48). Device FORESKIN.ini keeps the user's Skin=EFT.
- Open: EFT Nexus page text; screenshots; the EFT page link in the FORESKIN description (LINK-TO-THE-EFT-PAGE).
- EFT assets: compass 1-18 were derived from MUX icons (EFT_HUD/tools/build_skin.py) -> NOT shippable. EFT now MarkerTextures=vanilla;
  package has only rad.dds + shade.dds (drawn by the user's script; DDS header bytes from VUIE solid.dds = format header only).
  ring.dds (old test icon) dropped. FORESKIN-EFT-1.0.zip 1d1811907942bfbe. Dev EFT folder still holds the old compass/ring files (unused,
  device_bash cannot delete) - never build a release from the dev folder.
- FORESKIN assets used: Dear ImGui (MIT, licence shipped) + game menu XML (Bethesda/Obsidian). Credits text given to the user.
- EFT Nexus page: fsk/nexus/EFT_nexus_page.txt ("EFT HUD - a F.O.R.E.S.K.I.N. Skin"; credits: inspired by Escape from Tarkov / Battlestate
  Games, not affiliated, no game assets). FORESKIN description link text matched.
- OPEN QUESTION: EFT skin has Immersive=0 on Ammo, WeaponCnd, HcWater (+FOD/SLP children), PlayerDT, AP -> their ShowWhen / ShowBelow
  are switched off (VisXml: factor = max(1 - _xw, cond)), so they are always shown. Asked the user if intended.
- Limb figure (Player Limb HUD + Condition Boy figure from arca.live/b/tullius/66153856) is NOT shipped; EFT page + README point to it. EFT zip 8565ece78430909d.
## 2026-11-30 preview_r2: quest sample = 4 objectives (1 filled box) stacked by height + QUEST COMPLETED line; EditPv Qst box 620x190. Dev only, release zip not rebuilt (1.0.1 later). Backup fsk/bak_StockPreview_r1.xml

## Prompt WG / VAL separator (2026-11-30)
- The green T line under the item prompt is the game's own `template_info_seperator`
  (`Interface\HUD\glow_hud_bottom_info_seperator_divider.dds`, 500 x 136), not Dynamic Interaction Prompts (DIP was
  off; DIP's Vanilla `Info_Frame.dds` only looks like it). The bottle icon on the name line is ySI - Contextual Prompts.
- It is an image, so StockText.xml never moved it: with InfoY -100.5 the WG/VAL text went up and the line stayed.
- Now a rect + child images (same trick as reticle_center); offsets/alpha/colour from io() channels
  (_HSF+StkPrm*, _HSF+StkPrmSep*) so it works even if the tile is not a direct child of Info. Untested in game.
- Info row split (2026-11-30, chat/info-separator): from the old probe the Info tiles are
  (2026-12-25: the words of this probe count from the last tile, its numbers from the first, so they belong together
  crosswise: "name:index counts from two ends", 2026-12-25)
  justify_center_text:0 [EMPTY] / :1 lock (y 65) / :2 name (y 2), justify_right_text:0 VAL value / :1 WG value,
  justify_left_text:0 VAL / :1 WG (y 60), info_seperator:0 (no x trait, y 32, 500x136, zoom -1). Their x were all
  -5000 (DIP), so the real x is unknown - StockTick now logs it ("prompt layout: ..."). The editor sample had the name
  at y -23 (real: 2) and the info row as one centred string, which is why the user's dragged offsets looked
  different in game.

## Vanilla compass (2026-11-30, chat/vanilla-compass)
- Game files (Fallout - Misc.bsa hudtemplates.xml, Textures2.bsa, copies in HSF_dev_attic/incoming/vcompass):
  template_compass_window = image glow_hud_comp_direction_strip (atlas InterfaceShared, u 0..0.999 v 0..0.0615 =
  1023x63 px), 345x64 at HitPoints (20,65). The strip is 1024 px = 360 deg, N centred at x 0, 128 px per 45 deg:
  letter, thin double line, thick line from the 1/4 to the 3/4 tick, thin double line; line centre at row ~31.
  Probe 2: compass_window has children compass_icon_group:0..2 (y 10, 30, 30). Icons 40x50 / npc tick 32x32,
  pictures drawn in the top left of 64x64 / 32x32 textures (objective x 6-31 y 7-45, landmark x 9-28 y 7-22,
  tick x 4-13 y 4-28). The bracket glow_hud_left_seperatorglow (256x128 in the atlas) has the notch at x ~82.
- User screenshot of the game (1:1 strip scale): hostile tick red under the notch, touching the line from above;
  quest arrow ~13x22 px, ~20 px under the line, at the left edge.

## Prompt separator: sample vs real (2026-11-30, chat/prompt-target)
- Probe (SepProbe, dev only, removed): one separator tile only (info_seperator:0, y 32, h 136; :1 / :2 do not exist).
  Real HSF_IS y 0, sample S y 32, WG rows y 60 / text -22.5 in both - every number equal, yet in game the real line
  is drawn ~35 HUD units higher than the sample's (screenshot with both on screen, 2560x1440, 1.5 px per unit).
  Name -> WG distance matched exactly, so only the picture differs. Cause unknown (rect + child image with zoom
  &scale? the game positioning the tile itself?). The pure vanilla image tile (before the rect change) drew the
  line BELOW the WG / VAL row - so the rect change moved the real line up too. Sample now adds
  _HSF+PrmLaySyFix (-35) to match the real one; check at other resolutions.
- Editor "Show all" shows every Tgt* example row at once (ShowWhen ignored) - they overlap there, not in play.

# 2026-11-30 chat/rad-ap: RAD AP loss on the Vanilla skin
- Vanilla [AP] (37 reversed tick pips) got the overlay: OverlayValue=APLossRatio, @Alt, OverlayBlocks=37, OverlayMin=8,
  OverlayTexture=hud_tick_mark -> one red tick per locked tick (any fraction of a tick lights it), at the LEFT end.
- Pips.gek / Layout.gek: with Reverse=1 the overlay block k sits at x = k*pitch (no width subtraction), i.e. it grows
  from the left (the empty end). OverlayBlocks cap 12 -> 60 (Pips and Layout). APRatio is already capped by the loss,
  so at the boundary one tick can be both lit and locked; the overlay (depth 4) wins and shows it red.
- Deployed only those files + 5 keys merged into the dev skin.ini. NOT yet run in game.
- Run 1 (22:36): red ticks at the right, in 3-tick blocks = an older Pips.gek (main's deploy at 22:32 had put it back).
  Run 2 (22:54): left end OK, but the boundary tick was lit AND locked (both drawn, mixed). Fix: when OverlayBlocks ==
  Count, pip i's visible also needs NOT (ov*Count > Count-1-i) (same test for both directions), so the pip under a
  shown overlay block is hidden.

# Weapon icons (branch chat/weapon-icons, 2026-11-30; deployed, tested in game - TTW icons not yet)
- Request from a Nexus user (Ashcrow22): weapon icons like MUX Weapon Icons (Nexus 78102).
- How MUX does it (read for reference only, nothing copied): textures\MUX\Weapon\{Right,Left}\<EditorID>.dds,
  252x96, white, alpha 80%, BC2; Right = muzzle left, Left = mirrored; a picture per weapon type when missing.
  78102's permissions: asset use free, but generative-AI modification and forks need asking - so we only READ
  that path at run time (compat), never ship or convert their files.
- Our icons: tools/weapon_icons/ makes them from the game's own meshes, no NifSkope: bsa.py (BSA v104 reader),
  nif.py (NIF 20.2.0.7 geometry: NiTriShapeData/NiTriStripsData + node transforms; NiAVObject flags are u32 at
  bsver 34), esm.py (WEAP: EDID, MODL, DNAM anim type, flag 0x80 non-playable). 267 playable weapons of FNV + DLC
  (12 test/effect forms excluded), 14 type pictures, 14 MB. ~8 s for all.
- Mesh conventions found: guns barrel +X, up +Y (drop Z). Launchers (anim 9) barrel along Y -> axes (1,0); several
  launchers still needed flip_x / flip_y (overrides.json). Shapes to skip: direct children of the root named after
  it with <= 14 triangles (marker sticks, e.g. "Weapon:0" 2x66x2), nodes c_* (proxy boxes), Backpack* (flamer tank).
  Melee: side view of the flat face (drop the thinnest axis), grip = mesh origin -> lower right, tip upper left,
  22 degrees. QA: shape IoU against MUX's icons of the same EditorID (local check only): median 0.92 for guns.
- Run time: DxWpnIcon.gek (own data part) -> channels WpnIcon / WpnIconFlip (string, path under Textures),
  WpnHasIcon, WpnIconId (change detection "|EditorID|type"). Order: FORESKIN\Weapon\Right\<EditorID>, MUX layout,
  FORESKIN\Weapon\Placeholder_Right\<GetWeaponType name>. DxWpnIconAlt.gek = type pictures only (if GetEditorID
  does not compile). Editor preview with no weapon: Placeholder Pistol.
- Icon widget: Source=WpnIcon|WpnIconFlip -> <filename><copy src="io()" trait="_HSF+WpnIcon"/></filename>,
  Texture not needed, Atlas ignored. The editor DLL only pushes Texture live when Texture is set, so no DLL change.
- Unknowns for the first run: does GetEditorID return the EditorID in a normal setup (log line "weapon icon (by
  EditorID) for [|WeapNV9mmPistol|3]" - an empty name means it does not); is FileExists relative to Data (MUX's
  script uses "textures\..." the same way); does the image reload when the io() filename trait changes.
- First run (2026-11-30 22:5x, user: "look good"): all three CONFIRMED - log shows "weapon icon (by EditorID) for
  [|WeapNVServiceRifle|6] -> [FORESKIN\Weapon\Right\WeapNVServiceRifle.dds]", TTW weapons fall back to type pictures.
- TTW: `batch.py --ttw` reads Fallout3/Anchorage/ThePitt/BrokenSteel/PointLookout/Zeta/TaleOfTwoWastelands/YUPTTW.esm
  and TTW's BSAs from the installed TTW mod folder, writes only EditorIDs FNV + DLC do not have -> ttw/ (145, test*
  and TeslaChainEffect forms excluded). Backpack rule fixed: only NODES named Backpack* are skipped (the Cryolator's
  main shape is called Backpack:0). Shipped as a separate optional file because the source is Fallout 3 (TTW users
  own it) - TTW's own asset rules not checked yet.

## 2026-12-01 chat/hotkeys-hide
- User: [Stock.Hotkeys] Hide (editor Stock HUD page) did not make the hotkey sample go away in the preview.
  Cause: Hide=1 only sets _HSF+StkHkAlpha 0, and HotKey.xml applied it to HK_Icon / HK_Number only. The slot boxes
  (HK_Border, HK_SelectionBox from box.xml: _line_alpha / _fill_alpha) and the real wheel's IM_AmmoSwap (HotKeys.xml)
  ignored it, so the 7 empty boxes + the selection fill stayed - in the preview AND on the real wheel.
  Fix: both boxes' _line_alpha (255) and the selection _fill_alpha (80) are multiplied by StkHkAlpha; the real
  IM_AmmoSwap gets alpha 255 * StkHkAlpha. Side effect: Alpha= < 255 now fades the boxes as well (whole part).

## Prompt types: how Dynamic Interaction Prompts classifies (read 2026-11-30, reference only)
- DIP `DIP_InteractFilterUDF.gek`: one if/else chain on `GetObjectType` of the ref: 28 door (locked + PlayerHasKey ->
  key, locked -> bobby pin, IsLoadDoor -> load door, else door); 39 furniture (key text has "Sleep" -> bed, else
  chair); 27 container (locked -> key / pin, GetAllItemRefs not empty -> loot, else no icon); 23 terminal ("keycard"
  icon); 21 / 51 activator: name substrings Reloading, Workbench, Chemistry, Radio / Jukebox, Blackjack, Slot,
  Roulette, Oven / Campfire / Stove, then GetActivatorWaterType -> water, else pointer finger; 42 / 43 actor: key
  text "Pickpocket", dead + Cannibal perk + sneaking + not HasBeenEaten -> mouth, dead -> loot if items,
  GetMerchantContainer -> trade, GetCreatureType < 0 or base flag bit 5 -> chat; 35 -> water; GetIsItem -> open hand;
  22 -> chat. Key text "Read" (checked first) -> book. Icons hidden while IsBlockingOrAiming.
- Ground water: `GetCrossHairWater && GetIsActivationPromptShown` (DIP_ProcessUDF) - no reference needed.
- Weak spots: key-line and name matching is English only and breaks on renamed objects.
- Plan: TODO.md, Prompt roadmap step 2 "Prompt types". Never DIP's textures; write our own code.

## Prompt types, step A (2026-12-01, chat/prompt-types)
- DxPrompt.gek: own Dx part (DataStart list, after DxTarget) so a missing plugin function only loses this channel.
  Uses IsLoadDoor (NVSE), GetMerchantContainer / GetActivatorWaterType (JIP), GetCrossHairWater (plugin not checked -
  DIP uses it; DxPromptAlt.gek falls back to the English "Drink" key line). Form types as DxTarget / DIP; 22 (talking
  activator) -> Person.
- StockStyle: GetINISectionNames finds [Stock.Prompt.<Type>]; resolved sets (16 values: X Y KX KY NX NY IX IY LX LY RX
  RY SepX SepY Alpha SepAlpha, positions * scale, alphas 0..1) in HSF_Root/HSFPrmT/_v<t>_<k>, _dirty=1.
- StockTick (runs after the Dx parts each frame): on a type change or _dirty, copies _v<t>_* into _HSF+StkPrm*;
  type 0 keeps the last set. Probe: 10 frames after a type first shows, logs Info x/y and every Info tile
  (hotrect, center_text:0..2, left/right_text:0/1, info_seperator: x,y, visible, string) - "prompt probe <Type>".
- 2026-12-01 first test: DxPrompt (not Alt) compiled, GetCrossHairWater works. Types right for Person (Megaton
  Settler), Water, LoadDoor, Item, Terminal, Container, Furniture (Chair), Activator (Undetonated Atomic Bomb).
  BUG found: **Ar_List takes 20 values at most** - the 22-type lists came out size 20, StockStyle stopped with
  "Array does not contain key", HSFPrmT stayed 0 and StockTick copied zeros (prompt Alpha 0). Fixed: Sv_Split for the
  names, Ar_Append for the rest, and HSFPrmT/_ok (StockTick does nothing until StockStyle wrote all 352 values).
- Probe results (Info at 693,804; tile x,y inside Info): key line (hotrect) y -50, but -88 on the load door and the
  bomb (key + name move up 38 - long name on two lines?); justify_center_text:0 at y -23 (-61 with the -88 case)
  reads '[EMPTY]'; center_text:1 at y 65 = lock text ('[Locked - Very Easy]' on terminal / box, stale 'Locked' on
  others); center_text:2 at y 65 = the name. Water uses the WG/VAL tile pairs for Rads / H2O (14 / -25) with the
  separator visible, so InfoLeft/Right and Sep apply to water too. Terminal: no info row, lock line only.

## Prompt types, step B (2026-12-01, chat/prompt-types) - tested OK
- Editor: kPrmTypes / kPrmParent / kPrmSamples in main.cpp (keep in step with DxPrompt.gek / StockStyle.gek).
  g_prmType picks the section; ApplyStockDrag starts from the value the type inherits (PrmValue) and writes it into
  the type's own section. PushPrmSample sets _HSF+SysPvPrm and the sample strings / _row with one LiveBatch.
- DxPrompt writes _HSF+TgtPrmSet (-1 none, 0 = [Stock.Prompt] for the editor's Default preview); StockTick uses it.
- The prompt sample had WG left / VAL right; the game has VAL left (justify_left_text:0 x 10), WG right (x 165).
  (2026-12-25: most likely wrong, x and word of one index are two different tiles: "name:index counts from two ends".)
  Swapped in StockPreview.xml, Skin Guide and editor help. After that the sample values show (user).
- 2026-12-01: SetUIString / SetUIFloat do NOT create a trait that the XML did not declare (the HSFTyW widget list
  stayed empty, per-type moves did nothing). Declare every slot up front (HSFTyW _w0.._w39, like HSFReg _d0.._d39).
- 2026-12-01: SetUIFloat on a tile's x / y that has an XML formula kills the formula for good (the value no longer
  follows its sources). EditTick set x / y directly while dragging, so a formula widget (Tgt rows, TgtIcon) stayed
  where it was dropped and ignored later prompt-type switches (user: "change one type, switch, the other moved").
  Now formula X / Y add _edx / _edy and EditTick only sets x / y of plain-number widgets (_lx / _ly 1).

## Editor prompt sample jumped with the last prompt looked at (2026-12-01, found from the logs)
- User: per-type positions "keep getting messed up". FORESKIN.log: `prompt layout: name 160,<y>` flipped between -23
  (usual), -61 (name on two lines: key line -88) and 0 / 2 (before the first prompt). StockTick copied that into
  _HSF+PrmLayNy, which places the editor sample's name line - so the sample name sat 38 units (57 px at BaseHeight
  1440) too high whenever the last thing looked at had a long name (the user stands beside the Megaton bomb). He
  dragged each type's name down by ~57 px to make the sample look right; in game it was then 57 px too low.
- Fix: StockTick takes the name line only while the prompt shows with its key line at y -50; Channels default -23.
- Repair of the dev EFT skin: every "edit: stock sample N dropped" (FORESKIN.log) pairs 1:1 with a "saved:
  Stock.Prompt[.Type]: moved by" (editor log) - 563 of 563. For each type, the Ny in effect at its last name drag
  (sample 8): NameY += (Ny + 23) * 1.5. 15 sections corrected by -57 (Default 28 -> -29, back to what it was before
  the user "fixed" it); backup HSF_dev_attic/incoming/skin-bak-1426. Loading a save runs DataStart again but keeps
  the HUD and its channels (no reset of PrmLayNy).
- Still true in game: a name long enough for two lines moves that prompt's key and name lines up by 38 units.
- 22:36 user screenshot: load door "Door to The Brass Lantern" - key line a line too high, name on ONE line (EFT: VUI
  font size 16) sitting where the icon is. The game reserved two lines (key -88, name -61), the skin's font needs
  one. StockTick now sets _HSF+PrmFixK / PrmFixN = the game's shift minus the extra height the drawn name needs
  (HSF_T/height against _HSF+PrmLayNh, the one-line height seen on a usual prompt; fallback the editor sample's
  name); hud_main_menu.xml adds them to _pky / _pny. Logs "prompt lines: ..." when it changes. NOT tested; unknown:
  whether HSF_T/height is right on the first frames (fix needs height > 0) and for tiles never shown.

## Just Assorted Mods - Just Loot Menu (JLM) (2026-12-01)
- JAM's loot menu (HUDMainMenu/JLM, JLM.xml) draws its own box for containers; with JLMHidePrompt=1 (user's INI) its
  script raises PlayerRef aux var _JAMInfoDisable and sets HUDMainMenu/Info/visible 0 (InfoWrap/Info too for HUD
  mods that wrap Info). The hotrect stays visible, so TgtOn stayed 1 and the prompt icon / badge / Tgt rows showed
  at a stale Info x / y (user screenshot: bottom left). DxTarget now needs Info/visible > 0 for TgtOn - any mod that
  hides the whole prompt hides our prompt widgets with it.
- 2026-12-02 00:05 user (Vanilla skin, bomb): the name really takes two lines there, key line up 38, prompt icon stayed
  and sat on "Activate". General fix: StockTick gives every Tgt widget whose centre is above the name line's usual
  top (Info/y - 23 + StkPrmNY) _tz = -(game shift - PrmFixK); Frame.gek adds _tz to y. HSFTyW _rise / _rt remember
  the rise and type it was last worked out for (_rt -1 after per-type moves were applied). NOT tested. The editor
  has no long-name sample yet (idea: a "Long name" box in the sample state).
# 2026-12-01 (chat/sneak-gauge): EFT sneak gauge, channel SneakLevel
- User asked for the sneak HUD to look like EFT's posture scale (screenshots: faint vertical line, 8 bright ticks
  15 px apart with slot 7 empty, a dim '>' left of it, a speaker under it whose sound arcs change). Chose: marker =
  detection level (not stance), the [HIDDEN] word off.
- FalloutNV.exe holds the sneak words as game settings: sSneakHidden, sSneakCaution, sSneakDetected, sSneakDanger
  (defaults [HIDDEN] [CAUTION] [DETECTED] [DANGER]). systemcolor alone cannot tell hidden from caution (both 1).
- New channel SneakLevel (Data.gek, only computed while Player.IsSneaking, else 0): sneak_nif string compared with
  GetStringGameSetting of the four settings -> 0 1 2 3. Unknown word (another mod, e.g. "[Detected by: X.]"):
  contains "detect" -> 2, else 3 if SneakAlert, else 0. UNTESTED: GetStringGameSetting returning a string_var.
- EFT skin: [Sneak] Enabled=0; [SneakGauge] Rect (transparent, ShowWhen=StIsSneaking) with SneakScale / SneakArrow
  (Y formula slot 8,6,3,0) / SneakSpeaker / SneakWaves (ShowWhen=SneakLevel >= 2, red at 3). Pictures
  eft/textures/FORESKIN/Skins/EFT/sneak/*.dds from tools/sneak_gauge/make_tex.py (white BC2).
- tools/sneak_gauge/patch_dev.py adds this to the dev mods without replacing another branch's deploy (idempotent).
- 23:09 user: the marker should slide and show how close the next level is. Moved the sneak data out of Data.gek
  (a failure there would stop the whole data layer) into its own part DxSneak.gek (+ DxSneakAlt.gek, the string
  version without in-between). DxSneak (JIP): SneakLevel = GetPCDetectionState (-1 N/A, 0 hidden, 1 caution,
  2 detected, 3 danger per the GECK wiki); SneakValue = max GetDetectionValue of living non-teammate actors from
  GetActorsByProcessingLevel 0 (sampled every 100 ms; >0 = detected per the wiki); SneakMeter = level + fraction of
  the band between fSneakUnseenMin / NoticedMin / SeenMin (detected band: SeenMin + one Noticed-Seen width), capped
  0.95, eased (k = 8/s). Logs the three settings once ("sneak meter: ..." in FORESKIN.log) - UNKNOWN whether they are
  in the same units as GetDetectionValue; tune from that line. EFT [SneakArrow] Y uses SneakMeter.
- The user dragged [SneakGauge] in game to X=-2530 Y=-75, Immersive=0 (taken into the repo). patch_dev.py now keeps
  in-game edits of the gauge (only the arrow Y formula is brought over).
- Sandbox: git merge fails in the worktree (index.lock unlink) - main (a9c0002) not merged into this branch; merge
  in the user's terminal.
- 23:20 first log line in game: fSneakUnseenMin 0, fSneakNoticedMin -20, fSneakSeenMin 0, value 137 at level 2.
  UnseenMin above NoticedMin, so the hidden band was empty. Bands now: -100 .. NoticedMin .. SeenMin .. SeenMin+100,
  fallback -20 / 0. Level changes (first 30 per session) are logged with the value for calibration.
# 2026-12-01 (chat/eft-needs, on top of chat/sneak-gauge): EFT-style hardcore needs
- User wants the needs row like EFT's hydration / energy (icon, big number, /100, small rate with arrow). Chose: left =
  100 - need / 10, rate = change of left per game hour, FOD = lightning (EFT energy), SLP = zzz.
- DxNeeds (+Alt): HcWaterLeft/FoodLeft/SleepLeft, ..Rate (per game hour, GameDaysPassed * 24, window 1 h, only from
  windows where the need rose by itself; reset after > 6 h or time going back), ..RateAbs. Editor preview rates.
- EFT skin: [HcNeeds] Rect root (old HcWater place, Y - 6), per need Icon / Text number (Align Right) / Down / Up icons /
  Rate text / Max text. 30 Text widgets in the skin now (limit 32). ARM / HLM moved right (390 / 464).
- Pictures tools/eft_needs/make_tex.py -> eft/textures/FORESKIN/Skins/EFT/needs. tools/eft_needs/patch_dev.py.
- 23:36 user: the rate shows 0. Likely causes: the windows compared the floored HcWater (needs move < 1 per game hour?
  - water 158 -> 164 across sessions), or GameDaysPassed reads 0 in the UDF (then every frame resets the window).
  Now: base rate = game settings fHCDehydrationRate / fHCStarvationRate / fHCSleepDeprivationRate (need per game hour,
  shown / 10 as left per hour) at once; a measured window (raw GetAV values, rose by itself) replaces it per need.
  Log: "needs rate: game hour .. - game rates .." once, then the first 12 windows "needs rate: window .. h - ..".
# 2026-12-02 chat/perf: limits and Bench
- TODO's performance notes were partly out of date: TextTick is a main-loop callback every 6 frames (Loader
  `SetGameMainLoopCallback .. 1 6 1`), it skips texts with _n 0 (only reads the slot name and _n), and it already
  writes T/string only when the built string differs. Moving plain texts out of the slots saves slots, not CPU.
- Text= is not a live key in the editor (DLL IsLiveKey / LookKeyLive / SizeKeyLive have no Text): a changed Text= is
  in the restart list. So a text that gains a {Channel} gets its slot at the next start - safe to skip plain texts.
  Skin Guide section 12 said texts change at once - fixed.
- Found: the per-widget registries were 40 (HSFEd _w = EditTick / PvSnap hit list and the fade channel index _fk ->
  _HSF+Fade<n>; HSFReg _h hide delay, _d fade list, _g show-when-changes; HSFTyW per-type moves). Loader gave _w only
  to the first 40 widgets in file order and said nothing. EFT skin = 56 widgets (30 Text, 18 Icon, 4 Bar, 2 Rect,
  1 Pips, 1 Compass); the 16 past 40 (HcSleepUp, HcSleepRate, HcSleepMax, PlayerDT, ArmorCnd, HelmetCnd, TgtWorth ..
  TgtOwned, TgtIcon, TgtBadge) had no drag box and no fade channel. FORESKIN.log edit lines said "hover -1 of 40".
  All raised to 96; the DLL's three 40s (hide-delay slot, fade slot, _w push) are kMaxWidgets.
- Per-frame callbacks (game mode): every frame Data, DxWeapon, DxArmor, DxNeeds, DxDT, DxBreath, DxExplosive, DxTarget,
  DxPrompt, DxSneak, DxWpnIcon, StockTick, Preview, Hotkey, EditTick, HoldTick, FadeTick, ChangeTick, EnemyB; every
  6 TextTick, every 10 MarkerTick, every 15 DxHud. EditTick / Preview return at once outside the editor; Hold / Fade /
  ChangeTick at once when their list is empty. DxSneak's actor walk runs 10 times a second (SysSnkT).
- Bench.gek: one part per frame, called in a loop for 100 ms (GetTimePlayed 0, real ms), ms a call = time / calls;
  an empty UDF (BenchNop.gek) first. Calling a part many times in one frame measures the quiet path (nothing new after
  the first call; fade / sneak easing are time-based so they do not run ahead). DxSneak also timed with SysSnkT 0 before
  each call (the actor sample) and its share added (sample - quiet) * frame / 100. Parts switched off by a Debug key
  are logged but not counted. Cap 20000 calls - a part at 20000 calls with 0 ms means the timer did not move.
- Editor DLL rebuilt in the cloud (llvm-mingw 20241217, no warnings): 7fecec106ad404a7.
- 2026-12-02 19:59 first bench (user, EFT skin, 56 widgets, 22 channel texts, ~47-54 fps): all compiled; TgtOwned
  (index 53) dragged in the editor ("dragging 53 ... of 56") - the 96 limit works. FORESKIN a frame: quiet 0.747 ms
  (4.1 percent), prompt 0.754, sneaking + prompt 0.726, COMBAT with enemy bar 1.644 ms (7.8 percent). Empty call
  0.0056 ms. Quiet top: StockTick 0.11-0.13, Data 0.09, ChangeTick 0.08, DxTarget 0.06-0.08, HoldTick 0.055,
  FadeTick 0.047, TextTick 0.27 a call (/6 = 0.045), MarkerTick 0.2-0.64 a call (/10). DxSneak actor sample 0.03 ms.
  Combat: TextTick 2.24 ms a call (8x), ChangeTick 0.45, FadeTick 0.18 - a bench loop in one frame should write
  nothing after the first call, so some text is probably written on every call (its T/string never equals the built
  string?) and sets _vr each time. bf151bc: TextTick counts writes per text (_bw) while Bench is on; Bench logs
  "TextTick wrote [name] N times in M calls".
- 2026-12-02 20:13 bench with BenchPath (9 runs, Brass Lantern / Megaton, 33-38 fps): GetUIFloat costs the same at
  every depth (0.70-0.78 us: root trait, Info/x, HSF_Skin/_tn, first / last widget) in and out of combat - path depth
  is NOT it. Out of combat FORESKIN = 0.71-0.78 ms a frame (TextTick 0.26 a call). In combat (StInCombat 1) every
  run: 1.68-1.93 ms - TextTick 1.43-1.59, ChangeTick 0.31-0.35, HoldTick 0.18-0.20, FadeTick 0.14, DxTarget 0.15,
  DxPrompt 0.10, DxWpnIcon 0.07-0.08 a call (all string-heavy: paths built with +, GetUIString), while Data / DxNeeds /
  DxDT (literal paths, floats) stay the same. GetUIString of a text tile 1.7 us -> 9-13 us in 3 of 4 combat runs;
  building a string with Let stays 1.0 us. Suspect: making new strings (temporary / new string vars) gets slow while
  in combat - many string vars alive (a leak, ours or another mod's?). Next probe (BenchIds / more BenchPath cases):
  path built in the call, GetUIString of a root string trait, Sv_Construct, Ar_List, and the id a new string var /
  array gets.
- 2026-12-02 20:18 bench (BenchIds): before combat a new string var got id 6940 (twice, a minute apart - no steady
  leak out of combat); IN combat id 53502 (~46000 more string vars alive); 10 s AFTER combat id 9349 but making a
  string costs 38-40 us (GetUIString, Sv_Construct; 1.5-2 us before) and FORESKIN took 4.4 ms a frame (21 percent;
  TextTick 5.6 ms a call, ChangeTick 1.09, DxTarget 0.38) - worse than during the fight. GetUIFloat with a literal
  path stays 0.8 us. So: something makes tens of thousands of string vars in combat and string work then gets slow for
  every script (cost grows with live strings?). Ar_List 1.9 -> 12.8 us already out of combat in one run.
  Next: BenchIds reads the text of live string ids 11000 .. 80000 (read only) to see whose strings they are.
- 2026-12-02 20:26 bench with BenchNewId (next string id before / after each part's loop of calls, in one frame):
  OUT of combat every part leaves the id where it was (all string vars a part makes are freed at once). IN combat
  (in combat 1, enemy bar 1) the id climbs inside the loop: TextTick +2245 in 19 calls (~118 a call), ChangeTick +2495
  in 94 (~26), HoldTick +2146 in 181 (~12), FadeTick +1828 in 263 (~7), MarkerTick +644 in 163 (~4); Data, Dx*,
  StockTick, EnemyB +0. And at the start of each part the id is back at ~7035 (freed by the next frame), while at
  step 2 a new string got 51921. So: in combat the string vars our UDFs make (GetUIString results, Sv_Construct,
  slices, $number) are NOT freed when the call ends but later (end of frame?) - tens of thousands pile up within a
  frame, the 45000 empty strings BenchIds saw. Why combat changes that is unknown (xNVSE temporary-string cleanup
  tied to some outer script context?). Not a leak that grows over time, but every new string id is slow while / after
  that (37-40 us vs 1.5). GetUIFloat with a literal path, and Let into an existing string var, stay fast.
  => Fix on our side: make fewer new strings per frame: TextTick (by far the most), ChangeTick, HoldTick, FadeTick.
- 2026-12-02 20:30 user chose the big fix: generated tick scripts. Gen.gek (end of Loader, every load) writes, once per
  game session, zGenText / zGenHold / zGenFade / zGenChange (+ parts zGen<Kind>0.. with 6 texts / 8 widgets each, to
  keep each compiled script small) with every tile path written out (GenTxt.gek, GenReg.gek), then swaps the main-loop
  callback from the generic script to the generated driver. Texts: a {Channel} number is compared with _la / _lb (new
  traits on Text widgets, start -99999) and the string is built only when it changed; game strings are read every time.
  Generic scripts got start indexes (HSFReg _hs / _ds / _gs; FadeTick takes _dd as frame time then) for slots the
  editor adds while the game runs, and _ts 1 makes TextTick do only FitTo. Place: Config\FORESKIN\Generated via
  CompileScript "..\..\Config\FORESKIN\Generated\x.gek", else the FORESKIN UDF folder - zGenCheck.gek with this
  session's number checks that CompileScript reads the new file (not a cached / precompiled old one).
  UNTESTED: whether CompileScript accepts ..\ paths, %r newlines in Sv_Construct, compiled size limits.
- 20:44 first try: Gen / GenReg / GenTxt "Failed to precompile ... Could not parse user function parameter list"
  (line 1) - the parameters were declared inside Begin Function. Moved every declaration above it (as Text.gek).
  The generic scripts ran meanwhile (log "Gen.gek did not compile"), so the HUD was fine; the bench was as before.
- 20:47 second try: same error at the Begin line - the parameters themselves were never declared (only the other locals). Added Int iHSFKeep / Int iHSFKind / String_Var sHSFPre, sHSFDir above Begin Function.
- 20:52 third try: Gen ran. Place 1 works: CompileScript "..\..\Config\FORESKIN\Generated\zGenCheck.gek" read the new
  file (token matched); %r gives newlines; written in 208 ms. zGenHold (7) and zGenChange (27, 4 parts) compiled and
  run: HoldTick 0.055 -> 0.024 ms, ChangeTick 0.08 -> 0.038 ms out of combat, and IN combat 0.6 / 1.1 -> 0.023 / 0.038
  with the string id not moving at all. zGenText0..3 and zGenFade0 did NOT compile (no error text: JIP CompileScript
  errors are not in nvse.log). The files look right; suspect: generated local names that are also console command
  names (fW = ForceWeather alias "fw", maybe sA / sO / sT / fA ...). All generated locals renamed to an HG prefix
  (fHGF, sHGO, rHGC ...).
- 20:58 fourth try: all four generated drivers compile and run ("gen: zGen<Kind> runs instead of <Kind>Tick") - the
  short local names were the problem (do not name generated / UDF locals like console command aliases: fW = fw).
  Bench (EFT, ~36 fps): out of combat FORESKIN 0.686 ms a frame (was ~0.8); TextTick 0.27 -> 0.075 ms a call, Fade
  0.047 -> 0.023, Hold 0.055 -> 0.023, Change 0.08 -> 0.039. IN combat 1.97 ms a frame (was 4.3-4.8): Hold / Fade /
  Change stay at 0.023 / 0.023 / 0.039 (no new strings), zGenText 0.98 a call (was 5.5; still ~19 new strings a call
  from the game-string texts: Rad label / value, AmmoName, EnemyName, XP, Sneak). Right after combat (in combat 0) it
  stays 1.92 - the slow-string state lasts. Left in combat: DxTarget 0.51, DxPrompt 0.37, StockTick 0.29-0.31,
  DxWpnIcon 0.20, MarkerTick 0.07 a frame - all make (and free at once) strings every frame, each costs ~37 us then.
  NOT checked yet: that the HUD looks and behaves the same (texts, fades, hide delays, show-when-changes).
- 20:59 user screenshots: generated texts showed the word "sHGO" - SetUIString "path" sHGO takes a bare string_var as literal text. Now SetUIString "path" (sHGO). Texts whose string did not change since the generic TextTick (the rates 1.00 / 1.25 / 0.65) still looked right. Rule added to CLAUDE.md.
- 21:05 next round (user ok): the data parts that make strings every frame. A new string var (a local's first
  assignment in a call, GetUIString / Sv_Construct results, Ar_List) costs ~37 us in and after combat; a path built
  inside a command's argument (GetUIFloat ("a" + b)) and Let into a var that already holds a string stay cheap.
  - DxTarget: name / action / key / lock text only when the crosshair ref (JIP AuxVar *HSFTgtRef on PlayerRef,
    PlayerRef = none), the state (_HSF+SysTgtSig: prompt shown, sneaking, GetLocked, key line colour) changed, or
    every 15 frames (SysTgtN); the "Steal" word is kept in SysTgtStl. Numbers every frame as before. Old version kept
    as DxTargetAlt.gek (DataStart picks it when DxTarget does not compile).
  - DxPrompt: returns at once unless the ref (*HSFPrmRef), the state (SysPrmSig: shown, sneaking, TgtLocked / Steal /
    HasKey / Empty, key-only lock) changed, every 15 frames (SysPrmN), or the editor previews.
  - DxWpnIcon: returns at once while the equipped weapon (*HSFWpnRef) and the preview flag (SysWpnPv) stay the same.
  - StockTick: the 7 container moves and the info-row tagging unrolled with fixed paths (no Ar_List, no path strings);
    PrmLay capture every 10th frame (SysStkN); the long-name check only when hotrect / name tile y or height changed
    (SysStkSig) or every 10th frame; PrmT / TyW reads with fixed paths. Old version = StockTickAlt.gek (DataStart
    falls back to it when StockTick does not compile).
  - New channels: SysTgtSig, SysTgtN, SysTgtStl, SysPrmSig, SysPrmN, SysWpnPv, SysStkSig, SysStkN.
  UNTESTED: AuxVarGetRef / AuxVarSetRef syntax (PlayerRef.AuxVarSetRef "*name" ref), StockTick size after unrolling.
- 21:13 result (EFT, all compiled, no FORESKIN errors in nvse.log, AuxVar syntax works): FORESKIN a frame out of
  combat 0.50 ms (start of the day 0.75-0.85), with a prompt 0.51, IN combat 0.73 ms (start 4.3-4.8, after Gen 1.97).
  In combat a call: DxTarget 0.5 -> 0.085, DxPrompt 0.37 -> 0.036, StockTick 0.3 -> 0.047, DxWpnIcon 0.2 -> 0.012.
  Left in combat: zGenText 0.94 a call / 0.157 a frame (the game-string texts, ~19 strings a call), MarkerTick 0.06,
  Data 0.09 (floats only, no change in combat).

# 2026-12-02 (chat/posture-figure): EFT posture figure - feasibility only, nothing built yet
- User wants an EFT-style posture silhouette (stand / crouch / prone from Enhanced Movement) that animates when the
  posture changes, with helmet and body armour on it showing their condition (colour and more).
- Enhanced Movement 1.43 (Nexus 85459, "Enhanced Movement.esp"), read from its script text: EnhancedMovementProneUDF
  sets PlayerRef.AuxiliaryVariableSetFloat "*_EMProne" 1 / 0 in every branch (stand->prone, sneak->prone,
  prone->sneak, prone->stand, jump->stand) together with EMSneak.iProne. Stand->prone calls TogglePlayerSneaking 1,
  so prone is always also sneaking. After a load EM re-enters prone (iProneSave -> EnhancedMovementProneKeyDown
  3 frames later), which sets the auxvar again. Forms: EMSneak QUST 05B3D9 (var iProne), EMProneAbility SPEL 045C36,
  EMLean QUST 061AF5.
- Plan, data: Posture = 0 if !IsSneaking, else 2 if AuxVar "*_EMProne" (JIP: a name with _ is public) else 1.
  Fallback: GetVariable "iProne" (GetFormFromMod "Enhanced Movement.esp" "5B3D9"). Without EM never 2.
  PostureAnim = float 0 / 1 / 2 moving at a constant speed toward Posture; set only when it changes.
  UNTESTED: reading another mod's public "*_" auxvar from our script.
- Plan, widget: flip-book in XML - N image tiles, tile i visible when round(Frame) == i - so the animation makes no
  strings per frame (chat/perf). Helmet / armour = two more flip-books with the same Frame, Color from
  HelmetCndRatio / ArmorCndRatio, ShowWhen=HelmetHasCnd / ArmorHasCnd.
- Colour: only "A if COND else B" today (Color.gek: cond <neq>0 * (c1 - c2) + c2). A blend by value is the same XML
  with the value clamped to 0..1 instead of <neq>0; three stops = two clamped segments.
- A fill level (armour part drains) cannot be clipped to a shape in bethXML: not planned.
- Art: Gemini 3x3 sheet (9 frames: 0 stand, 4 crouch, 8 prone), flat colour code (white body, red helmet, green
  armour) on black. A tool cuts the figures by blobs, puts the feet on one ground line at one scale, writes white BC3
  masks and draws the EFT look (outline + hatching) itself.
- 22:20 user: figure always shown, EFT skin only, body under the armour in the EFT look (reference: white outline,
  dark see-through fill, faint "/" hatching). Gemini sheet came back usable: 3x3, white body, red helmet (+ headset /
  NVG mount), green vest, plus a blue backpack (counted as body), black inner detail lines. Frames 3 and 4 are both
  kneeling, frame 5 has the rifle pointing down; good enough. Frame 8 (prone) is drawn ~10 percent smaller.
- tools/posture_figure/make_tex.py (numpy + PIL only, runs in the sandbox): 3x3 cells; masks by colour (shape = max
  channel > 90, red, green); closing 5 px + small holes filled (Gemini's black inner lines); per-frame scale from the
  helmet's area (clamped 0.9..1.12, so frame 8 is brought up); feet on one ground line, the back foot (leftmost point
  in the bottom 22 percent) on one x. 4 white BC2 pictures per frame, 352x288 = 176x144 skin px at 1440 (2x, so the
  game's bilinear sampling at 1440 averages 2x2): body_ (filled shape), line_ (1.5 px outline + hatching period 5 px,
  width 2, alpha 0.24), helmet_ / armor_ (fill alpha 0.5 + 1 px edge). tools/posture_figure/sheet.png = the user's JPG
  with every pixel set to its flat colour (22 KB, gives the same masks).
- Framework: DxPosture.gek (own data part): Posture, PostureAnim (3 units/s toward Posture, snaps after a gap of more
  than 0.5 s - menu, load), SysPosT. Icon Frames= / Frame= (Icon.gek): tiles F0..F<n-1>, each <visible> =
  Frame clamped 0..n-1, rounded, == i; the rect is injected first, then each frame image on its own (a blend colour x 9
  frames would be ~19 KB in one string). Layout.gek sizes F0..F31. ColReg registers "F#" x n, so plain colours stay
  live in the editor. Colour "A > B > C by VALUE" (ColorBy.gek, called from Color.gek, 2..4 colours, traits
  _c1r.._c4a): per component c1 + sum (c[s+1] - c[s]) * clamp(VALUE * (n-1) - s, 0, 1), alpha times the fade
  channels. The editor DLL cannot parse it (no swatches, no live push - PushColour returns false, safe); restart.
- EFT skin: [Posture] Rect BottomLeft X=34 Y=-128 176x144 Immersive=0 (always), children PostureBody (0,0,0,140),
  PostureLine (@Bone), PostureArmor / PostureHelmet (@Danger > @Amber > @Bone by ArmorCndRatio / HelmetCndRatio,
  ShowWhen=ArmorHasCnd / HelmetHasCnd). tools/posture_figure/patch_dev.py adds all of it to the dev mods.
  UNTESTED (all of it): compile of DxPosture / ColorBy / Icon / Layout, the *_EMProne read, <visible> per frame,
  the blend colour, the place (above the needs row, right of the sneak gauge).
- 22:43 user: figure not shown. Log: DxPosture started, skin EFT 61 widgets 0 skipped, the 5 rects in skin.xml but no
  "frame 0 of" line: the flip-book frames were never built - Icon.gek's Atlas= check reuses sHSFText, so the frame
  loop passed an empty Color to Layer.gek. Fixed (Color re-read before the loop, a frame that fails is logged).
  Seen in the same log, not ours: "[TgtOwned] ShowWhen ... TgtPickpocket is not a channel" (the dev skin has
  chat/prompt-owned's TgtPickpocket, the dev Channels.xml does not).
- 22:52 user: after the Icon.gek fix the posture figure works in game (TESTED OK).
## 2026-12-02 chat/prompt-owned (OWNED only where something can be stolen)
- User: "what is the tag icon for? why does every type have OWNED". "Tag" = Tgt: [TgtIcon] = the type's picture
  (prompt_<type>.dds), [TgtBadge] = the state badge (key > hack > lockpick/locked > pickpocket > steal > empty).
- OWNED (ShowWhen=TgtOn & TgtSteal) only shows when the game says stealing ("Steal" or key line colour 2), but
  [TgtOwned] had MoveX/MoveY.<Type> for all 21 types: 82d3946 (tools/skin_prompt_types.py) filled the 9 untuned types
  from Person / Bed with every Tgt widget's moves (EFT: 1.5 / 91.5 on all 8 benches etc.), Vanilla converted from EFT.
- Never stolen (Claude's list, user to confirm; NOT from game tests): Creature, Water, Furniture, Workbench, Reloading,
  Chemistry, Cooking, Activator, Radio, Casino. Kept: Item, Book, Container, Corpse, Door, LoadDoor, Terminal, Person,
  Merchant (pickpocket), Bed, Other (catch-all: chips, caravan cards ...). Corpse kept to be safe.
- tools/skin_owned_types.py <dir> [--dev] [--dry]: drops those moves from sections whose ShowWhen names TgtSteal
  (only [TgtOwned] now) - 20 lines a skin, repo + dev copies (dev backups HSF_dev_attic/incoming/owned-20261202-133030-*).
  Re-runnable: if the game's editor saves its in-memory skin over the dev copy, run it again with --dev.
- Editor DLL 2f763af8f2e39762 (cloud build, no warnings): kPrmCanSteal (keep in step with the script's NO_STEAL);
  Stealing box grey + off and SysPvSteal 0 on never-stolen types (the box keeps its state for the others); widget page
  shows no Move X/Y (<Type>) for a TgtSteal widget there; a drag of it there is refused (only possible with a real
  owned thing under the crosshair while such a type is picked).
- UNTESTED in game: all of the above. Open: does TgtSteal go 1 on a person while sneaking (pickpocket)? Then OWNED
  shows on the person - the wrong word there (the badge already says pickpocket).
- 21:49 user (screenshot, Merchant sample + Stealing): "why 2 icons for stealing - just one, replace the bubble".
  DxPrompt / DxPromptAlt: pickpocketing / stealing now set TgtIcon (state_pickpocket / state_steal in the type
  picture's place, at the type's TgtIcon position); TgtBadge is only the lock / box state (key, hack, lockpick,
  locked, empty) - an owned locked door = hand + lockpick badge, an owned empty box = hand + empty badge. OWNED text
  unchanged. Skin Guide, README 1.1.0 line, Nexus page text, skin comments updated. UNTESTED in game.
- 21:59 user screenshot (sneaking at Leo Stahl): "E) Pickpocket", the pickpocket picture in the person picture's
  place (works), but OWNED showed too - so TgtSteal IS 1 while pickpocketing (key line red). Fix:
  - new channel TgtPickpocket (Channels.xml; DxPrompt / Alt): 1 when the key line says Pickpocket, or TgtSteal on a
    Person / Merchant (also covers the editor sample, where the real key line is empty).
  - [TgtOwned] ShowWhen=TgtOn & TgtSteal & !TgtPickpocket (both skins, repo + dev; skin_owned_types.py adds it and then
    drops OWNED's Person / Merchant moves too - dev backups owned-20261202-140129-*).
  - DxTarget / Alt preview: Person / Merchant sample + Stealing -> TgtAction "Pickpocket".
  - Editor DLL 38fcd13044aeba1e: sample key line "Pickpocket" on Person / Merchant + Stealing, its tooltip says so;
    StealWidgetNeverFor(): no per-type move rows / drags for OWNED on Person / Merchant either.
  UNTESTED in game.
- 22:22 user: the type picture did not turn red with the prompt while stealing / pickpocketing. [TgtIcon]
  Color=@Danger if TgtSteal else @Bone (EFT), @Alt if TgtSteal else @Hud (Vanilla) - same reds as OWNED; repo + dev
  (dev backups iconred-20261202-142330-*). UNTESTED in game.
- 22:24 DLL 38fcd13044aeba1e deployed (game closed). 22:36 user: OK - chat/prompt-owned tested in game.

# Bender font for the EFT skin (chat/bender-font, 2026-12-02)
- Licence: the 1001 Fonts copy of Bender (Jovanny Lemonad / Ivan Gladkikh) ships SIL OFL 1.1 ("FREE FONT LICENSE.txt",
  kept with the OTFs in fallout_nuclear_sunset/Bender). The Font Squirrel copy is MyFonts-licensed - do not use it.
  Shipped as eft/FORESKIN_EFT_Fonts_OFL.txt (copyright line + OFL text). No Reserved Font Name; files still renamed FORESKIN_Bender*.
- Extra fonts without Fallout.ini: xNVSE reads Data\NVSE\plugins\xfonts\*.txt, lines `<id>=textures\fonts\x.fnt`
  (MAPMO uses 21/22; B42 Recoil sets 67 by script with SetFontFile). EFT ships xfonts/FORESKIN_EFT.txt: 27 Bender, 28 Bender Bold.
  Our scripts accept Font 1..30 (Text.gek, Compass.gek LetterFont, StockStyle any > 0); editor FontOf 1..30.
- .fnt format (all stock / VUI+ / MAPMO / B42 files are 14632 bytes): float lineHeight, uint32 1, uint32 1,
  char name[0x104], 24 zero bytes (-> 0x128), then 256 x 14 floats: texIdx, UV TL, TR, BL, BR, width, height (box px),
  kernLeft, kernRight, baseline (box top to baseline). Advance = kl + w + kr. .tex = uint32 w, h + RGBA (white, alpha).
  Texture name = the .fnt's name field, file next to the .fnt.
- Font 3 (Glow_Monofonto_Medium, VUI HUD font): line 23, caps ~18 px ink, A base 22 with ~4 px glow on top.
  tools/fonts/make_font.py renders cap height 18 (Bender at 25 px), line 23, so Size keeps its meaning. 1:1 pixels,
  so big sizes (Ammo Size 34 = ~1.8x at 1440p) are upscaled and may look soft.
- 1st in-game try CRASHED (ui_organizer -> FalloutNV 0xA14D20, eax 0, while a widget was injected; falloutnv_error.log
  "Font file not found:" x2). Guess: the game looks for the .tex in textures\fonts\<name>.tex, not next to the .fnt
  (all working mod fonts sit directly in textures\fonts). Moved the files there.
- 2nd try works: font files must sit directly in textures\fonts (the .tex is looked up there by name). xfonts 27/28 load.

# 2026-12-02 chat/foreign-hud: other mods' HUD parts ([Foreign.<name>])
- Why: the user asked what places B42 Inspect's text (B42 Inspect, Nexus 71624). Its prefab menus\prefabs\B42Inspect\B42Inspect.xml
  is injected by its quest script (InjectUIXML "HUDMainMenu" ... on GetGameRestarted). B42InsText x = 300 (+1060 when
  font != 2), y = 500 (+273); the script sets font 2 (normal) or 7 (MCM "Minimalistic") with SetUIFloatAlt at every
  inspect, so x / y are formulas that re-run then. Its frame (B42InsR, a sibling) copies B42InsText x / y; the title
  B42InsTTL is font 6 in the XML. No MCM position option. In profile M the mod's own XML wins (Assorted UI Textures has one
  too, lower; MUX's is off there). User chose the GENERIC version (any mod's HUD part), not a B42-only patch.
- Skin: [Foreign.<name>] Path= (tile under HUDMainMenu, "HUDMainMenu/" added when missing; Parent/Child, name:n), X / Y
  (pixels at BaseHeight -> * _sc), Hide=1 (x -9999, like HideStock). Up to 8. Sections in file order = slots.
- Foreign.gek (Loader, after Gen; and the editor after a [Foreign.*] change): injects HUDMainMenu/HSF_Root/HSFFgn once per
  session (_n, _gn, _tk, _pl; per slot _s name, _p path ("|" + text), _ox _oy _hd, tick state _on _ok _bx _by _lx _ly). A slot
  whose path changed gives its old tile back (x / y = _bx / _by when x / y still are what FORESKIN wrote). When the list of
  paths changed (_pl) it writes zGenForeign<n>.gek (n = _gn + 1: CompileScript caches by file name for the session) at
  Gen's place (HSFReg/_gp; Debug NoGen -> generic), every path written out, and swaps the main-loop callback (1 1 1); else
  ForeignTick.gek (paths built every frame - slow in combat, fallback only). No parts -> tick off.
- Tick per slot (like StockTick's containers): tile there? base = x / y when _on 0 or x / y != _lx / _ly (the mod moved it,
  or a formula re-ran); target = base + offset (Hide: x -9999); write x / y only when different; keep _bx.._ly; tile gone
  -> _on / _ok 0 (base taken again when it comes back).
- Editor DLL ec37e499d6d542d7 (from main 1.1.0 source + this): page "Other mods' HUD" (g_sel -6): per section status
  (on the HUD / not / not read), Path (normalised: \ -> /, no " ; % |), Move X / Y, Hide, Reset place, Remove (new
  RemoveSection, undo works); Add (name + path, "found" check); known parts offered when on the HUD and not added
  (kKnownFgn: B42Inspect = B42InsText). Boxes on the HUD at _bx + _ox (min 80 x 24 units, text justify 2 / 4 handled,
  parents with locus added - NOT verified that only locus parents offset children) while Show all or the page is open;
  draggable only with the page open (invisible ImGui window per box: io.WantCaptureMouse keeps EditTick off). Drag: live
  _ox / _oy through LiveBatch in ProcessLive, X / Y saved on release (whole pixels). [Foreign.*] changes are live
  (ComputeRestart), F11 / undo / revert re-run Foreign.gek. Build check: main's source rebuilt here gave the deployed
  38fcd13044aeba1e except 2 bytes (PE time stamp).
- UNTESTED in game: everything. Open points: SetUIFloat on B42InsText/x with its formula (expect the tick to re-apply after
  each inspect, at most one frame at the mod's place, hidden by B42's own fade-in); does B42InsR follow; zGenForeign
  compile; the editor box place for nested paths.
- 2026-12-03 00:09 user: "it work" - chat/foreign-hud tested OK in game (B42 Inspect added on the page, moved).

# 2026-12-03 (chat/shaft): addons + the posture figure as the addon S.H.A.F.T.
- User: the posture figure should be an addon with its own Nexus page that needs FORESKIN, named S.H.A.F.T. (Stance,
  Helmet & Armor Field Tracker; "your S.H.A.F.T. must be covered by F.O.R.E.S.K.I.N."). Decided 18:56: an addon has
  its OWN ini (not per-skin overrides), and FORESKIN loads all installed addons, not one at a time.
- Layout: Data/Config/FORESKIN/Addons/<Name>/addon.ini ([Addon] BaseHeight, [Palette], widget sections) +
  Data/Textures/FORESKIN/Addons/<Name>/. Repo: shaft/ (ships as its own mod), dev mod "FORESKIN - SHAFT (dev)".
- Scripts: Loader.gek calls Addons.gek after the skin's widgets (inside the build-once block). Addons.gek lists the
  folders (AddonList.gek = JIP GetFoldersInFolder "Config/FORESKIN/Addons", path from Data per geckwiki;
  AddonListAlt.gek with filter "*"; if nothing is found the names in FORESKIN.ini [General] Addons=A,B - an
  undocumented fallback for the first test, drop it once the listing is proven), skips FORESKIN.ini [Addons] <Name>=0,
  calls Addon.gek per addon. Addon.gek = the Loader's widget loop with: the addon's own scale (HSF_Skin/_sc is set to
  it during the build because Layout.gek reads it, then set back), a section whose tile already exists is skipped,
  no CompassStrip, fade slot counted down from 95 (HSFEd/_an) and NOT entered in HSFEd/_w* - the editor DLL maps
  _w<i> to its own widget list, so addon widgets stay invisible to it (no drag, no crash). HSFEd/_al = "|,A,B".
- Palette: Pal.gek (called by Color.gek / ColorBy.gek instead of GetINIString "Palette:"): while addons are built
  HSF_Skin/_pf = "|" + skin file and the skin's palette is asked first, the addon's own second. Compass.gek and
  StockStyle.gek still read the palette directly (skin only). Tex.gek: FORESKIN/Addons/<n>/addon ->
  textures/FORESKIN/Addons/<n>.
- EFT skin: [Posture*] and its posture/ pictures moved out (git mv) to shaft/ as [Shaft], [ShaftBody], [ShaftLine],
  [ShaftArmor], [ShaftHelmet] (Y=-135 as the user had dragged it in the dev skin). tools/posture_figure -> tools/shaft
  (make_tex.py, patch_dev.py). package.py: + FORESKIN-SHAFT-<addon version>.zip, empty folders left out.
- Seen while reading the DLL: SwitchSkin writes HSFEd/_sf = "|HSF/Skins/<folder>/skin" (main.cpp ~1777) - the old
  HSF path, should be FORESKIN/Skins: after a skin switch in the editor EditStart's backup reads a wrong file.
- Editor plan (next, needs a DLL build): SkinFile as a composite - IniLine gets a file index, addon files are appended
  to g_skin.lines in HSFEd/_al order, Save writes each file, a new section goes to file 0; TexPath and the skin-px
  scale per widget's file; then Addon.gek enters its widgets in HSFEd/_w* after the skin's (slot = fade channel).
  Build the DLL from a source that holds every chat's editor changes (chat/ashcrow-fixes has a cursor fix).
  UNTESTED (all of it): GetFoldersInFolder (optional filter? path?), compile of Pal / Addons / Addon / Loader /
  Color / ColorBy / Tex, palette skin-first, the addon scale.
- 19:07 user: the EFT skin should still include the figure; S.H.A.F.T. is for people who only want that part on
  another skin. So the EFT skin keeps [Posture*] + its posture/ pictures (a copy of the addon's), and gets
  [Skin] Includes=SHAFT: Addons.gek does not load an addon the skin names there (comma separated, no spaces) - one
  log line, nothing shows twice. (The same-name rule would not catch it: Posture* vs Shaft*.) patch_dev.py no longer
  takes [Posture*] out of the dev skin; it adds Includes=SHAFT (game closed). To see the addon itself: Skin=Vanilla.
- 19:37 user (after the first run - FORESKIN.log: EFT "addon SHAFT is not loaded: the skin has it built in";
  Vanilla "addons: 1 folders", "addon SHAFT loaded - 5 widgets, 0 skipped" - so GetFoldersInFolder "Config/..."
  without a filter works, Pal / Addon / Addons compile): "it seems ok, but I can't move it; also want a no-skin
  option to test it, and with other HUD mods".
- Editor DLL 4d9bc97e7d9e8472 ("1.2.0-dev", built in the cloud from this branch; holds chat/ashcrow-fixes' cursor fix):
  - SkinFile is a composite (skin.h): IniLine.file / WidgetInfo.file, AddFile (an addon.ini behind the skin.ini),
    GetIn / FileOf, Set finds the section in any file (a new section goes to file 0), Save writes only files whose
    text changed. LoadSkin adds the addons of HSFEd/_al in the Loader's order, so g_widgets[i] = slot HSFEd/_w<i>.
  - per widget: scale (ScaleOf: 960 / the addon's BaseHeight; drag distance converted from skin px), texture
    folder (TexPath file), palette (skin first, then the file's own - PaletteGet), Layout.gek call with the addon's
    file and _sc. List: "Addon <name>" header. Revert restores the addon files too.
  - fixed on the way: Layout.gek was called with "HSF/Skins/<skin>/skin" (pre-rename path: live resizing read
    nothing since the rename) and SwitchSkin wrote HSFEd/_sf = "|HSF/Skins/.." (EditStart: "skin.ini is 0 characters").
  - overlay: skin "None" when HUDMainMenu/_HSFOverlay = 1, the Stock / Foreign / Skins pages hidden, no StockStyle push.
- Addon.gek: addon widgets take the next HSFEd/_w* slot after the skin's (fade channel = slot), _an dropped.
- Overlay mode: Boot.gek - when _HSFDiagCount is missing (another hud_main_menu.xml is active) it runs
  InjectUIXML "HUDMainMenu" "data\menus\prefabs\FORESKIN\Channels.xml" and ...\Overlay.xml (new: _HSFDiagCount,
  _HSFOverlay 1, _HSF+SysShowHUD, HSF_Root + HSF_PvEd), logs "overlay: ... injected (check, api minor, root)", takes
  the StockTick / StockTickAlt / Preview callbacks off again; Loader.gek loads the skin "None" (new, empty) and skips
  StockStyle and Foreign. UNTESTED and the open question: do top-level traits of an InjectUIXML'd file land on the
  menu root (B42 Inspect injects a tile this way; traits unknown)? If "api minor" logs -999 they do not - plan B is
  UIO (uio/public) or a second HUD-file-free package.
  UNTESTED: all of the DLL changes, overlay mode, Skin=None with FORESKIN's own HUD file.
- 19:54 user tried Skin=None first (FORESKIN's own HUD file: empty HUD + the figure; the editor lists "Addon SHAFT",
  Shaft Y = -500 was saved into addon.ini, a drag of ShaftBody + undo worked - editor DLL addon support OK).
- 19:59 CRASH in the first real overlay run (MUX enabled, its hud_main_menu.xml active). CrashLogger: access violation
  in Tile::GetValue (Stewie inline TileGetValue_, null tile, trait id 0x3204) <- psycho_engine_fixes <- falloutnv
  0xA0367F <- 0xA01C63 <- JIP Cmd_InjectUIXML_Execute <- Boot; newest tile on the stack HUDMainMenu/HSF_Root/HSF_PvEd.
  So: the 1st InjectUIXML (Channels.xml, only root traits) went through, the 2nd (Overlay.xml) built HSF_Root and
  died inside the nested HSF_PvEd (its _gx is probably the first NEW custom trait inside a tile; MUX has HitPoints,
  so the sibling() / child() sources were there). Whether root traits land was not seen (crash before the log line).
- Fix: Overlay.xml holds root traits only. Boot.gek injects HSF_Root and HSF_PvEd as text (InjectUIComponent, the
  way every widget is built), HSF_Root visible = io() _HSF+SysShowHUD, which OverlayTick.gek (new, game + menu mode)
  copies from HUDMainMenu/HitPoints/visible > 0 - no sibling() / child() source anywhere. A log line before every
  step ("overlay: step N"). Rule: never put a tile into a file meant for InjectUIXML.
- 20:06 second overlay run (MUX): no crash, log "overlay: traits on the HUD root - check -999, api minor -999": root
  traits in a file given to InjectUIXML do NOT land on the menu root. So InjectUIXML is out for both jobs.
- Plan B = UIO (in the user's setup: [DB] - UIO; format seen in other mods' uio/public/*.txt: "<prefab path under
  menus\prefabs>::<MenuName>[::<tile>]", next line a condition - true, ?Plugin.esp, #file / !#file, && ). Precedent
  for root traits: Condition Meter Icons injects a traits-only file into HUDMainMenu and reads them with src="io".
  core/uio/public/FORESKIN.txt puts FORESKIN\Channels.xml and FORESKIN\Overlay.xml (_HSFOverlay 0, _HSFOvShow 0) into
  every HUD file - with FORESKIN's own file the channels are simply declared twice (all plain values, no formulas).
  Boot.gek: no HSF_Root = another HUD file; channels there (api minor 9) -> inject HSF_Root as text (visible =
  io() _HSFOvShow), set _HSFOverlay 1; OverlayTick.gek writes _HSFOvShow; channels missing -> "overlay mode needs UIO".
  UNTESTED.
- 20:12 user: overlay mode WORKS on MUX (TESTED OK). Log: "overlay: another HUD file is active - on its root: api
  minor 9, overlay trait 0", "root tile 1", "overlay: injected", "overlay mode: ... no skin, addons only",
  "addon SHAFT loaded - 5 widgets". UIO was already a requirement (README: "VUI+ and its own requirements (UIO ...)";
  VUI+ because its menus read their settings from the HUD menu root - UIBase.xml - and for its HUD font).
- 20:25 user screenshot: Vanilla skin compass with a huge "NE". Not from today's changes (skin.xml: S0..S2 width
  1023.99 height 64 as designed): the profile has Clean Vanilla HUD + its FO3 Style patch enabled - textures/interface/
  interfaceshared0.dds 4096x4096 and an interfaceshared.tai whose comment says "Modified
  glow_hud_comp_direction_strip.dds width value from 0.999023 to 0.356097 to fix compass scaling". User: option 1,
  switch those mods off. README Compatibility + TODO Known problems.

# 2026-12-03 (chat/shaft): second figure addon, S.H.A.F.T. Operator
- User connected two folders of his own Gemini sheets, each already cleaned by his clean_stance_sheet.py (flat colour
  masks on black, frames aligned, 3 x 3 cells; stance_sheet.png + stance_sheet_lines.png) and asked for mods like
  S.H.A.F.T. stance_out1 (768x512 cells, head-anchored): an anime-style operator -> built. stance_out (512x512 cells):
  Vault Boy -> not built by the assistant (its own limit, not a project rule - user 20:44: the Condition Boy rule is
  because that figure is another author's mod, Vault Boy art itself can be uploaded), not copied into the repo.
- tools/shaft/make_tex_clean.py (numpy + PIL only; make_tex.py is for a raw colour-coded sheet): shape = max channel
  > 90, red -> helmet_<i>, green -> armor_<i>, all -> body_<i>, outline (1.4 skin px) + inner lines (alpha 0.6) + glow
  -> line_<i>. Masks worked at 2x, written 2 texture px per skin px: 456x304 BC2 for CELL_H=152 (228x152 skin px at
  BaseHeight 1440). Optional 4th / 5th argument: a preview png / gif. Sources: tools/shaft/operator/.
  Run: python3 tools/shaft/make_tex_clean.py tools/shaft/operator/stance_sheet.png
  tools/shaft/operator/stance_sheet_lines.png shaft_operator/textures/FORESKIN/Addons/SHAFT_Operator
- shaft_operator/ = the mod (addon folder SHAFT_Operator, sections [ShaftOp], [ShaftOpBody], [ShaftOpLine],
  [ShaftOpArmor], [ShaftOpHelmet] - names must differ from every other addon's and the skin's: one tile per name).
  The addon.ini is SHAFT's with the names and Size changed. No core script or DLL change.
- patch_dev.py: ADDONS list (shaft, shaft_operator), --addons-only (does not look at FORESKIN (dev) or the EFT skin:
  the dev mod holds chat/no-vui's version of uio/public/FORESKIN.txt, which a full run would put back to this
  branch's). package.py: one zip per addon folder (FORESKIN-SHAFT-Operator-<version>.zip). deploy.sh: + the dev mod.

# 2026-12-03 (chat/shaft): FOMOD installer, "Circumcised" = addons only
- User 21:00: overlay works with another HUD, how can players trigger it more easily -> FOMOD choice (user's name for
  the addons-only option: "circumcision ver"). The only file of core/ at a standard game path is
  menus/main/hud_main_menu.xml, so leaving it out is all it takes: Boot.gek finds no HSF_Root and goes overlay.
- package.py: pack_fomod(core) -> fomod/info.xml, fomod/ModuleConfig.xml (ModConfig5.0, requiredInstallFiles "00 Core",
  one SelectExactlyOne group: Full = folder "01 HUD", Circumcised = only a condition flag, no files), CRLF, UTF-8.
  Optional 2nd argument = output folder. The other zips are plain as before.
- README INSTALL / COMPATIBILITY, Skin Guide 16, the three figure READMEs and the Nexus texts name the choice.
  chat/no-vui edits neighbouring README lines (VUI+ wording): expect small conflicts when it is merged after this.
- S.H.A.F.T. Vault Boy pictures: made and copied into shaft_vaultboy/textures by the user (his sheet, his run of
  make_tex_clean.py), committed here at his request.

# 2026-12-03 (chat/no-vui, on top of chat/shaft): Vanilla UI Plus optional
- User asked what VUI+ is used for and whether the requirement can go. Two uses only: (1) UIBase.xml, included at the
  top of FORESKIN's hud_main_menu.xml - it includes VUI+\settings.xml and VUI+\paperdoll.xml (VUI+'s menus read their
  settings from the HUD menu root; without the bridge VUI+ shows "installation error"); (2) Font=VUI =
  globals/_VUI+HudMainFont (Text.gek, Compass.gek, Loader.gek: HSFVui/_vf and the editor's two texts).
- Change: (1) the include is gone from the HUD file; uio/public/FORESKIN.txt has "FORESKIN\UIBase.xml::HUDMainMenu"
  with the condition "#VUI+\settings.xml" (UIO: # = that file exists under menus\prefabs, as other mods' lists use
  it, e.g. RAD "!#darn\duiUtilFunc.xml"). The VUI+ files hold root traits only (settings.xml also includes
  VUI+\fonts.xml, no tiles), so with another HUD file (overlay) declaring them a second time changes nothing.
  (2) the font XML is now value + (value < 1) * 3: game font 3 when the trait is 0 (the fallback StockStyle.gek and
  the DLL already used). No DLL change.
- Requirements now: xNVSE, JIP LN, JohnnyGuitar, UIO (Nexus 57174) - VUI+ optional. READMEs / Nexus texts changed.
- tools/no_vui/patch_dev.py: text patches on the dev files (Text.gek there is chat/ashcrow-fixes' version).
  UNTESTED: with VUI+ - no "installation error" on the main menu, Pip-Boy / inventory normal, Font=VUI unchanged;
  without VUI+ - FORESKIN starts, Font=VUI texts show in font 3. Does UIO accept "+" in a condition path?
- 20:24 user: "look normal" - run after the patches (game start 20:2x), FORESKIN's own HUD file active again (MUX off,
  file unhidden), VUI+ installed, Skin=None + SHAFT. So the bridge through UIO with the "#VUI+\settings.xml" condition
  works (no VUI+ complaint) and the channels declared twice do no harm. NOT seen yet: a Font=VUI text (the None skin
  has none - Vanilla skin), and everything without VUI+.

# 2026-12-03 21:1x: chat/shaft merged into main by the user (ff, 0393edb); main merged into chat/no-vui (ef05fef)
- "git merge" does not work in the sandbox (git 2.34: it takes index.lock twice and cannot unlink the first one).
  Done with plumbing instead: GIT_INDEX_FILE=/tmp/x git read-tree -m --aggressive <base> HEAD main; for each file of
  "git ls-files -u": git merge-file -p ours base theirs, resolve, git hash-object -w, git update-index --cacheinfo;
  git write-tree; git commit-tree <tree> -p HEAD -p main; write every changed file from the new commit over the
  work tree (git cat-file blob - no deletions were needed); git read-tree <commit>; git update-ref
  refs/heads/<branch> <commit> <old>.
- 21:17 user: "it work" WITHOUT VUI+ (MO2 profile M: [ALT] - Vanilla UI Plus, VUIE and the two VUI+ patches disabled;
  FORESKIN.log of that run: skin Vanilla loaded - 33 widgets, 0 skipped; addon SHAFT_VaultBoy - 5 widgets; not overlay).
  So UIO's "#VUI+\settings.xml" condition keeps UIBase.xml out when VUI+ is missing and Font=VUI falls back.

## 2026-12-03 chat/ashcrow-fixes (Ashcrow22's three bugs)
- White weapon-icon box: Channels.xml start value of WpnIcon / WpnIconFlip was FORESKIN\white.dds; an Icon widget with
  Immersive=0 ignores ShowWhen (WpnHasIcon), so it showed that picture until a weapon was equipped, and the last weapon
  after unequipping. Now FORESKIN\Prompt\none.dds for both.
- Editor cursor: ImGuiStyle::ScaleAllSizes truncates MouseCursorScale (ImTrunc) - any scale below 1 gives 0 and no
  software cursor. Set it after ScaleAllSizes. The game's own cursor is always under the ImGui window (drawn earlier in
  the frame), so the editor depends on ImGui's cursor.
- Engine AmmoTypeLabel string: filled only while a non-first ammo type is loaded (it is how the vanilla HUD shows "special
  ammo"); FORESKIN now names the ammo itself (DxAmmo.gek, full name via %n).
- Build check: main's editor source rebuilt in the cloud gave the deployed ec37e499d6d542d7 except the 2-byte PE time stamp.

## 2026-12-03 chat/float-prompt: the game's prompt floats over the thing ([Stock.Prompt] Float=1) - NOT RUN in game
Prompt roadmap step 3. Chosen way: move the game's own Info box (not a second prompt out of widgets), so everything the
game and other mods put on the prompt (WG / VAL, lock line, Stewie's rows, ySI's icons) and the per-type part moves
come along. Data flow, one frame:
1. DxTarget.gek: TgtScreenX / Y as before + new channel `_HSF+TgtScreenOn` (1 = real thing, JG says on screen).
2. DxPrompt.gek: `_HSF+TgtPrmSet` (type on screen).
3. **DxFloat.gek** (new, in DataStart's list after DxPrompt): reads the settings holder `HSF_Root/HSFFlt`; on a type
   change copies that type's `_f<t> / _x<t> / _y<t>` to `_on / _ox / _oy` (path strings only then - perf rule). When
   `_on`, TgtOn, TgtScreenOn and Info/x > -1000 (DIP keeps Info at -5000: we stay out): `_gx / _gy` = Info's top left
   in HUD units = point - (160, 80) + FloatX / Y, FloatMax as a box around the screen middle (no Sqrt used), FloatEdge
   clamp (x: edge .. sw - 320 - edge, y: edge + 50 .. 880 - edge), FloatSmooth k = dt / (tau + dt) with the last
   frame's time in AuxVar `*HSFFltT` (a UI trait is a 32-bit float: milliseconds lose precision after ~4.6 h). `_go` 1.
   Then TgtPromptX / Y += (new place - Info/x,y now) / sc, so the Tgt rows are on the prompt in the same frame.
4. StockTick.gek, Info block: `_go == 1` and the game's place (`_bx1`) > -1000 -> Info goes to `_gx / _gy` instead of
   place + X / Y; `_on1` stays 1 while floating so the game's place is still tracked and restored when `_go` drops.
   It sets `_ack` 1 the first time: DxFloat only corrects TgtPromptX / Y once StockTick has shown it floats
   (StockTickAlt does not know floating - then the prompt just stays put and the rows stay right).
- **FloatStyle.gek** (new; StockStyle.gek calls it at its end, so the editor's live push covers it): [Stock.Prompt]
  Float / FloatX / FloatY / FloatEdge (20) / FloatMax (0) / FloatSmooth (0), [Stock.Prompt.<Type>] Float / FloatX /
  FloatY (own key or Default's) -> HSFFlt (injected once: `_any _cur _dirty _on _ox _oy _e _m _s _go _gx _gy _ack`,
  `_f0.._f21 _x0.._x21 _y0.._y21`). The 18-value per-type set (HSFPrmT, 396) is untouched.
- Why separate files: a script that does not compile then costs only the floating (DxFloat has no Alt: "its channels
  stay 0" in the log is all), and StockStyle / DxTarget / StockTick got a few lines each.
- Editor DLL 80c910d3d211ac44 ("1.2.0-dev"): Stock HUD > Prompt, Default: Float over the thing, Float X / Y / edge /
  max / smooth; a picked type: Float (PrmCheck, grey = from Default), Float X / Y. No preview: the sample has no thing.
- `tools/lint/gek_lint.py` (new): undeclared / twice declared HSF variables, unclosed If / While / ForEach, lines >= 500,
  a ; in a string, brackets. All 76 .gek files pass. Not a compiler.
- Open questions for the first run: does JG give a sensible point for small things (GetPos + radius 8..80) - the prompt's
  place over items on tables; doors (pos + 80); people (head bone + 20: does the prompt bob with the idle animation ->
  FloatSmooth); one frame of rows at the old place when the first prompt of a session floats (_ack).
- 2026-12-03 21:38 first run (user, EFT skin): DxFloat started, "floating prompt on (Default 1 ...)", the prompt floats
  over a seated NPC - about 200 px too high at 1440p from close by. Info's box (80 high) is not what a skin draws: EFT
  moves every part up, so "box bottom on the point" put the name ~85 units over the point; the point itself (head bone
  + 20) adds a lot from close by. Head point now + 12; EFT dev FloatY=110. FloatY is a per-skin number.
  The prompt probe for Person (FORESKIN.log) lists tile y inside Info without the skin's part moves (hotrect -50).

## 2026-12-03 chat/location-clock (EFT skin: location + clock panel, framework clock / place channels)
- User asked (with two reference pictures: a top-right "time | temperature / line / region / town" panel on a dark brush
  stroke, and a big "21 JUNE PM 6 04" date-time): the location HUD of the EFT skin as time + location, background,
  white line, the time animated like a mechanical number clock. Chose (AskUserQuestion): shown for a few seconds on
  ARRIVAL; 24 h for the EFT skin (framework offers 12 h too); drum (odometer) digits; layout "21:34 | 19 OCT 2281 /
  line / MOJAVE WASTELAND / GOODSPRINGS", right-aligned, top right. FNV has no temperature: the date took its place.
- Vanilla Region_Location only shows the worldspace name ("Mojave Wasteland") after leaving an interior (Nexus forum
  topic 7602554, and Nexus mod 92143 "regional UI" says the same) - useless as a trigger, so FORESKIN finds arrivals
  itself and the EFT skin hides the stock text ([Stock.Location] Hide=1).
- JohnnyGuitar GetLocationName (source fn_gameplay.cpp): caller's cell is interior -> the cell's full name; else
  TESWorldSpace::GetMapNameForLocation(ref position) = the region map name the Pip-Boy shows (falls back to the
  worldspace). Call it on PlayerRef. %n of a form without a name gives "<no name>", of null "<NULL>" (xNVSE
  GetFullName) - DxClock treats a leading "<" as empty. sv_ToUpper returns a new string. GetGameLoaded is per
  calling script refID (works for the CompileScript'ed part). JIP AuxVar index arg: idx == size appends, so the
  wheel arrays are built 0..5 in order; '*' = temporary.
- DxClock.gek (new data part, every frame): clock channels, drum frames, place texts, LocAge. Arrivals: 1 load
  (GetGameLoaded), 2 into an interior, 3 out of one / another worldspace, 4 a named map place in the same worldspace
  (GetLocationName changed on an exterior cell change and is not the worldspace name; the same name again only after
  60 s - stops border flicker), 5 GameDaysPassed jumping > 0.0104 days (15 game min: fast travel, wait, sleep). Each
  arrival logs "data: arrival N (...): [name] in [area]" to FORESKIN.log. LocArea inside = the last exterior map name
  (the place you came in from), else the last worldspace name.
- Drums: six wheels (H1 3 digits, H2 10, M1 6, M2 10, 12H1 2 = blank/1, 12H2 10) as temp AuxVar arrays on the player
  (*HSFClkP pos, R steps left, D delay, N size). New minute: R += forward steps to the new digit (23:59 -> 00:00:
  H1 2->0 is one step on a 3-wheel, H2 3->0 is 7 steps). Arrival / peek key down / editor preview every 6 s: P=0,
  R = digit + N (spin up from 00:00), delay (w % 4) * 0.09 s. Speed = max(5, 4.5 * R) steps/s; frame = floor(P*30/N).
  Only runs the wheel loop while SysClkAct is 1.
- Pictures: tools/location_clock/make_tex.py (numpy + PIL + fontTools, runs in the sandbox; finds ../Bender upwards):
  clock/d10_#, d6_#, d3_# (30 frames each, 44 x 96, Bender Bold cap 48 px on a cylinder - window fades at top/bottom),
  --d2 for the 12 h tens; loc/brush.dds (1024 x 256 dry-brush stroke, frayed left), loc/line.dds (1024 x 4, fades in
  from the left). --preview / --gif draw a rough panel (the cloud preview looked right: spin GIF checked).
- EFT skin: 11 widgets (LocPanel rect TopRight -48,44 ShowWhen LocAge < 7 FadeIn 0.6 FadeOut 1.5; LocBrush, LocDate
  "| {ClkDate}" font 27 size 20, LocH1/H2/M1/M2 drums 22x48 at X -242/-222/-190/-170 Y -13, LocColon, LocLine 470x2,
  LocSub {LocAreaUp} font 28 size 15, LocTitle {LocNameUp} font 28 size 40, Y = 20 * LocHasArea + 42). 64 -> 75 widgets.
  The date width is an estimate (Bender at Size 20 about 155-165 px): the gap clock-date may need a drag.
- Deploy: tools/location_clock/patch_dev.py patches the dev files in place (dev holds chat/float-prompt's DataStart,
  Text.gek, Channels.xml), copies DxClock.gek and the EFT textures; --skin adds the block to the dev EFT skin.ini
  (game closed only).
- UNTESTED in game: everything. Risks: GameDaysPassed float precision in a UI trait (float32: ~1 s game time at day
  ~150 - fine for 15 min), GetGameLoaded inside a main-loop callback UDF, the Text "|" in "| {ClkDate}", flip-books of
  30 frames x 4 (120 image tiles), JG GetLocationName in exteriors without a map region.
- 22:5x first runs (the user tested another chat's work with the dev mods; DxClock was deployed, the dev skin.ini not
  yet): "data part DxClock started", arrivals logged right - "1: [Megaton] in [ ]" (load), "2: [The Brass Lantern] in
  [Megaton]", "3: [Megaton] in [ ]" (out again). Megaton is a worldspace of its own, so name == worldspace and the area
  was empty: now the area is the parent worldspace (JIP GetWorldspaceParentWorldspace) when the name is the worldspace's.
- 22:57 dev EFT skin.ini patched (game closed): the user had moved the stock location text to the top right
  (X=2083.5 Y=-1117.5) - now Hide=1 there, the panel takes its place. patch_dev.py fix: the block's comment also names
  [Stock.Location], so the section is looked up as a header line.
- 23:01 user screenshot (dark interior-looking scene, Megaton): "18:18 | 31 AUG 2277", line, "CAPITAL WASTELAND", "MEGATON"
  - layout as planned, clock-date gap fine. Log: "skin EFT loaded - 78 widgets, 0 skipped", "arrival 1: [Megaton] in
  [Capital Wasteland]". The brush hardly shows on a dark background (expected). Spin not confirmed from a still.

- 2x resolution (chat/bender-2x, 2026-12-03): make_font.py --ss 2 renders the atlas at twice the pixels (1024x512) and
  writes the .fnt metrics divided by 2, assuming the game sizes a glyph quad from the .fnt width/height and only samples
  the texture by UV. If text comes out twice as big in game, that guess is wrong (then: a separate large font instead).
  User 2026-12-03: looked at the 2x fonts in game - fine; they ship in 1.2.0.

# 2026-12-04 (chat/shaft-smooth): S.H.A.F.T. Operator Smooth - 12-frame figure
- User's new mask sheet (~/stance_fill/stance_sheet.png, 4 x 3 cells of 656 x 384, frames picked from a video) and a
  coloured copy that lines up with it (stance_sheet_nv.png). Copied to tools/shaft/operator_smooth/.
- tools/shaft/lines_from_art.py: inner lines from the coloured copy = closing (max then min filter, r 3) minus the
  drawing > 0.25, inside the mask minus a 4 px edge. A plain "darker than the brightest around" test (r 7) caught the
  edges of dark areas as thick bands - the closing only keeps thin ink.
- make_tex_clean.py: --grid CxR (3x3 default); preview / GIF follow the grid and the frame count.
- Frames: 0 stand, 3 crouch, 11 prone (3 steps stand -> crouch, 8 crouch -> prone), so not PostureAnim * k:
  Frame=min(PostureAnim,1) * 3 + max(PostureAnim - 1,0) * 8. Pictures 520 x 304 (260 x 152 skin px).
- Addon SHAFT_OperatorSmooth, sections ShaftOs*; dev mod "FORESKIN - SHAFT Operator Smooth (dev)" (new, user enables it).
  UNTESTED: min()/max() in Frame=, 12 frames per layer in game.
- 20:30 user: higher resolution, keep the line look; then (new sheets in ~/stance_fill, same 4 x 3 cells) "use the new
  one, the style does not have to be the old one - a clear style". New tools/shaft/make_tex_art.py: from the mask sheet
  + stance_sheet_hud_alpha.png (white RGBA, the drawing in the alpha, ink lines see-through): shadow_ (shape grown
  2 skin px, blurred - tinted 0,0,0,150 so the see-through ink reads on bright ground), art_ (drawing minus headset /
  jacket, @Bone), helmet_ / armor_ (drawing inside the red / green area, at least 0.3 opaque, condition colour; the
  ...Off widgets show them 208,214,220,90 when not worn, ShowWhen=!HelmetHasCnd). Textures at the sheet's own cell
  size 656 x 384 (no resampling), BC3/DXT5 (8-bit alpha steps, DXT3 banded the soft shading) with 3 mipmaps (the
  figure shows at 260 x 152 on 1440p - 2.5x smaller than the texture, mips keep thin lines from aliasing).
  body_/line_ were git mv'd to shadow_/art_ (no deletes in the sandbox), same in the dev mod.
  UNTESTED: DXT5 + partial mip chain (3 levels, not down to 1x1) in a HUD tile, ShowWhen with !, the Frame formula.
  make_tex_clean.py also got --tex / --inner and soft lines sheets; lines_from_art.py --up (old style, not used now).
- 20:55 user: a second 12-frame sheet (~/stance_final: Vault Boy style trooper, helmet red, plate carrier green,
  4 x 3 cells of 592 x 384) - same clear style with make_tex_art.py -> addon SHAFT_VaultBoySmooth (ShaftVs*,
  234 x 152, same Frame formula: 0 stand, 3 crouch, 11 prone). Dev mod "FORESKIN - SHAFT Vault Boy Smooth (dev)" (new).
  Release zips (not in git): release/FORESKIN-SHAFT-OperatorSmooth-1.0.zip, FORESKIN-SHAFT-VaultBoySmooth-1.0.zip.

# 2026-12-04 (chat/shaft-eft-smooth): S.H.A.F.T. Smooth + Smooth Clear - the EFT soldier in 12 frames, both styles
- User's third 12-frame sheet (~/stance_final again, replaced: an EFT-style soldier, helmet red, plate carrier green,
  4 x 3 cells of 640 x 384), "do both: the old style and the clear style". Copied to tools/shaft/eft_smooth/.
- Old style: make_tex_clean.py --style eft (new): outline + "/" hatching (HATCH_* as make_tex.py) instead of the
  drawing's lines, no lines sheet ("-"); --tex 3 -> 760 x 456 DXT3. tw now rounds to a multiple of 4 (DXT blocks;
  --tex 3 gave 762). Addon SHAFT_Smooth (ShaftSm*: body 0,0,0,140 / line @Bone / armor / helmet, hidden when not
  worn - the same widgets as S.H.A.F.T.).
- Clear style: make_tex_art.py -> addon SHAFT_SmoothClear (ShaftSc*, 640 x 384 DXT5, 5 mipmaps).
- Both 253 x 152, the 12-frame Frame formula. New dev mods "FORESKIN - SHAFT Smooth (dev)" / "... Smooth Clear (dev)".
  Zips in release/ (not in git). The EFT skin's Includes=SHAFT does not cover these: with the EFT skin they draw a
  second figure (README "ONE FIGURE AT A TIME"). UNTESTED in game.

# Detail weapon icons (chat/detail-icons, 2026-12-05; user: works in game on the EFT skin, 00:07)
- The user asked for more detailed icons (reference: an RDR2-style grey revolver with texture). Prototypes of shade /
  tex / color, then black-and-white variants bw / bw_ink / bw_rough / bw_stencil; the user picked bw_ink.
- NIF: BSShaderPPLightingProperty after NiObjectNET: flags u16, shader type, flags1, flags2 (u32 each), env scale f32,
  clamp mode u32, texture set ref -> BSShaderTextureSet (i32 count, SizedStrings; [0] = diffuse). NiAVObject property
  list at +12+36+4 after flags. Normals follow vertices; UVs after vertex colours when BS vector flags & 1.
- FNV WEAP WNAM (1st-person STAT) points at the same .nif as MODL for every weapon checked - no better mesh there.
- Textures sampled without mips alias into salt-and-pepper noise at icon size: each shape picks a mip level from
  its UV area x texture size / screen area (box-filtered), like the GPU would.
- bw_ink: grey = luminance(texture) x (0.25 + 0.75 diffuse + 0.15 fill) + 0.35 spec; exposure to the 96th
  percentile; S curve (4.5) around the median; ink where depth jumps > 4 % of the depth range or normals turn
  > 60 deg, plus the outline; grain sigma 0.035 at icon size, seeded by crc32(EditorID). Light from upper left front.
- Left icons are rendered from the other side (h = -h), so text and parts are not mirrored.
- BC3 encoder (render.bc3_grey): grey max/min per 4x4 block as RGB565, 8-step alpha; grey bled into the clear
  pixels first. Round trip: grey error ~8/255 (texture grain), alpha ~0.1.
- device_bash: a job started in the background (setsid nohup ... &) is killed when the call returns - run in chunks.
# 2026-12-04 (chat/sack): S.A.C.K. loot menu - feasibility check (nothing built, nothing run in game)
S.A.C.K. = Search & Asset Container Kit, the EFT-style loot menu from the TODO list. User: "time to make it, check
feasibility first". Verdict: feasible; no new engine hook is needed for a first version.
- Script commands, checked by name in the DLLs the user's list installs (`strings`, not run):
  JIP LN: GetAllItemRefs, GetAllItems, RemoveItemTarget, GetItemRefCurrentHealth, GetWeaponRefModFlags, HasScriptBlock,
  GetPickupSound / GetPutdownSound, InjectUIXML, SetOnMenuClickEventHandler, ClickMenuButton, RefreshItemsList,
  ShowQuantityMenu. JohnnyGuitar: SendStealingAlarm, IsCrimeOrEnemy, WorldToScreen. ShowOff: GetCalculatedItemValue.
- geckwiki RemoveItemTarget: `ref.RemoveItemTarget item/list target quantity clearOwnership` - moves the items (health,
  script, mods, ownership kept), OnUnequip does not run for an equipped item. The page does NOT say whether OnAdd runs
  on the receiver or what happens with quest items -> probe in game. The SendStealingAlarm page could not be fetched.
- JAM's Just Loot Menu is script-only (JustAssortedMods.esp + JLM.xml through UIO, no DLL). Its script text names
  GetAllItemRefs, RemoveItemTarget, SendStealingAlarm, IsCrimeOrEnemy, GetBipedIconPath, DisableControl, DisableKey,
  SetOnKeyDownEventHandler, TapControl, Activate - so a HUD-layer loot menu with keys, taking and theft is proven with
  script commands alone. Only the function names were read; never copy JAM code (CLAUDE.md rule).
- Item counts (record headers of FalloutNV.esm + 9 DLC esm): WEAP 431, ARMO 489, MISC 604, ALCH 234, AMMO 142,
  IMOD 106, BOOK 27, KEYM 311, NOTE 1093, CCRD 271, CHIP 5, CMNY 6 = 3719 item records (CONT 3425 container bases).
  Notes / keys / caravan cards can share one picture each -> about 1600 pictures beyond the 267 weapon icons; TTW not
  counted. tools/weapon_icons (bsa / nif / esm readers) did 267 weapons in ~8 s, so it is batch work, not a risk.
  Items of other mods: fall back to the Pip-Boy picture (GetIconPath) or a picture per type.
- In the user's active profile (M): JAM with its loot menu on (+ "Loot Menu Hidden Patch"), Loot Animations - B42,
  Corpse Looting Restrictions, Better Locked Loot, Item Inspect Menu, Lootable Safehouse Keys. How each of them hooks
  looting is NOT checked yet.
- Addons today = addon.ini with the framework's widget types only (Addon.gek / Addons.gek). S.A.C.K. needs its own
  scripts (data part + a grid widget) -> either into core, or the "Loader looks for FORESKIN\Widgets\<Type>.gek" idea.
  Either way it needs a new FORESKIN version.
- Mouse on the HUD in real time is already done by the editor DLL (own cursor, hit test, controls off through
  scripts) - an EFT-like cursor / drag mode is DLL work on known ground, not new research.
- Seen in a web search, page NOT read (GitHub rate limit): github.com/adeesababa/FNV-SpawnMenu - an xNVSE + ImGui
  plugin that seems to draw item pictures from models at run time. Read it before deciding how mod items get pictures.
Open risks, in order: (1) taking things right in every case - scripted containers, scripted / quest items (OnAdd),
gear a body wears (the body has to change), karma for theft, pickpocket, companions; plan: handle plain containers
and bodies, send everything else to the game's own menu; (2) the number of pictures; (3) input (keys / wheel = easy,
cursor = DLL); (4) item sizes + packing in script on big containers (pages or a list as fallback); (5) JLM and the
other loot mods above.

# 2026-12-04 (chat/sack): S.A.C.K. prototype 0.1 - built and deployed, NOT RUN in game
User chose: keys + mouse wheel first (no cursor), every cell 1x1, a prototype first.
- Lives in `sack/` (repo) -> dev mod `FORESKIN - SACK (dev)` (new; the user enables it in MO2). Not an addon.ini addon:
  its own scripts in `NVSE/user_defined_functions/SACK/`, started by `NVSE/plugins/scripts/ln_FORESKIN_SACK.txt` 5 s
  after a load (retries until HSF_Root is there). Nothing in core/ or the shared dev mods was changed. Settings:
  `config/FORESKIN/SACK.ini` (grid 6 x 4, cell 84 px at 1440, place from the screen centre, keys, HidePrompt, Log).
- Tiles: `HUDMainMenu/HSF_Root/SACK` (built once per session by Build.gek; state in its traits, listed there), cells
  `C0..Cn` (B dark square, I picture, N count), `Sel` frame, texts Ttl / Pg / Nm / Inf / Hint. The item list is the
  temporary AuxVar array `*SACKIt` on the player (base forms), the container `*SACKRef`.
- Tick.gek (every frame, game + menu mode): shows the grid for a container (type 27, not locked, base not scripted)
  or a dead actor (42 / 43) under the crosshair while `Info/justify_center_hotrect/visible` > 0. Closes in menu mode,
  in FORESKIN's editor, while Just Loot Menu shows (`HUDMainMenu/JLM/_JLMVisible` > 0; with JAM installed it waits 3
  frames before opening so JLM shows first). Keys while open: take = Activate key, take all = R (19), open the game's
  menu = F (33), selection = arrow keys and the wheel. Those three keys + wheel (264 / 265) are DisableKey'd while
  the grid shows and read with `IsKeyPressed key 2` (2 = what the user pressed, also for a disabled key - FORESKIN's
  Hotkey.gek uses the same). One cell per base form (GetAllItems), count = the whole stack, take = the whole stack.
- Taking: `cont.RemoveItemTarget item PlayerRef count clearOwnership` (JIP); from an owned container
  (`cont.IsCrimeOrEnemy`, JohnnyGuitar) ownership is kept and `PlayerRef.SendStealingAlarm cont 1` follows (geckwiki:
  thief.SendStealingAlarm stolenItemOrContainer scanInventory - 1 = look through the thief's things for that owner's
  items; the thief loses karma when not seen). Pick-up sound: JIP GetPickupSound + PlaySound (Snd.gek).
- Pictures (Pic.gek): weapons = FORESKIN weapon icon by EditorID (252 x 96, centred in the cell), else the item's
  Pip-Boy picture - GetIconPath, armour GetBipedIconPath 0 (the vanilla Pip-Boy pictures are all 256 x 256, checked in
  Fallout - Textures2.bsa: items 293, apparel 165, weapons 137) - else Prompt\prompt_item.dds. PicAlt.gek = no Pip-Boy
  pictures, used when Pic.gek does not compile.
- Risky lines are in their own small files so one that does not compile leaves the rest working: Steal.gek
  (SendStealingAlarm), Snd.gek (GetPickupSound / PlaySound with a ref variable), Pic.gek (GetIconPath, GetBipedIconPath
  argument order is from memory of the OBSE form "whichPath item"), Hint.gek (%k key names). Boot.gek logs each part
  that does not compile. NOT isolated, in Tick / Fill / Take themselves: IsScripted, IsCrimeOrEnemy, `IsKeyPressed k 2`,
  `GetAllItems 0 1 0 0`, RemoveItemTarget - all seen in this form in scripts of mods the user runs.
- tools/sack/check_xml.py fills Build.gek's format strings with sample values and parses every injected payload
  (11 payloads, all well formed). tools/lint/gek_lint.py: 13 files, 0 problems. deploy.sh knows `sack/` now.
- The user's JAM has its loot menu ON (JustMods.ini JLMEnabled=1): for the test it has to be switched off in JAM's
  settings, else S.A.C.K. steps aside (one line in the console / log says so).
Open after the first run: does the wheel still zoom the camera with 264 / 265 disabled; Pip-Boy pictures in the cells
(tint, missing ones); the count's place; armour taken off a body (does the body change); OnAdd scripts / quest items
through RemoveItemTarget; a theft seen / not seen; containers with more than 24 kinds (pages); FORESKIN's overlay mode.

# 2026-12-04 19:47 (chat/sack): S.A.C.K. prototype 0.1 - FIRST RUN OK (user: "work pretty well", screenshot)
From the user's screenshot (a dead Megaton Settler, EFT skin, Bender) and FORESKIN.log / nvse.log:
- All 13 SACK scripts precompile (nvse.log), so every command form guessed or taken from other mods is right:
  `GetAllItems 0 1 0 0`, `IsKeyPressed k 2`, IsScripted, IsCrimeOrEnemy, RemoveItemTarget, SendStealingAlarm,
  GetPickupSound + PlaySound with a ref variable, GetIconPath, `GetBipedIconPath 0 item`, `%k`.
- `%k` gives the key letters ("E TAKE  R TAKE ALL  F OPEN"). Title, grid, frame, count bottom right, name with the
  count and WG / VAL under the grid all draw as planned.
- Pictures: 151 cells logged, every one got a Pip-Boy picture, none fell back to prompt_item.dds - armour through
  GetBipedIconPath 0 (41), misc (72), ammo (28), keys (9), food (1). Also for items of other mods (paths like
  armor\1nivfnvsl\...\Icon\... and interface\MiscItemIcons\...). They look right white-tinted in the cells. No weapon
  seen yet (a dead actor's weapon lies on the ground), so the wide weapon icons are NOT checked.
- Taking works: "took 13 x 5mm (FMJ) - the player had 4, has 17 now" and 20 more, the counts always arrive at once.
  Worn things were taken off bodies too (Leather Jacket, Roving Trader Outfit, Stormchaser Hat).
- Every body keeps one kind the grid does not show ("7 kinds in it, 6 shown" ... "1 kinds in it, 0 shown"): a thing
  with no name or a non-playable one - as intended, not looked up which.
- Just Loot Menu: the step-aside line was logged once at the start, then the grid opened on lockers and boxes (the
  user had switched JLM off).
NOT done in this run (log has no such line): a theft (no "stealing 1"), the open key, a container with more than
24 kinds, a weapon in a container. Not said by the user: does the wheel still zoom the camera, did the bodies change
when their clothes were taken.
- 19:52 user: with the grid open the wheel does NOT zoom the camera (DisableKey 264 / 265 is enough), and a body
  whose clothes are taken through RemoveItemTarget DOES change (it is naked) - no extra unequip / 3D update needed.

# 2026-12-04 19:53 (chat/sack): prototype checks done by the user; searching built (0.2), NOT RUN
- User: theft, the open key, pages and weapons in a container are tested. The log agrees: 12 opens with "stealing 1",
  6 "open key" / "theft reported" lines, 17 fills with more than one page, 315 cells with a FORESKIN weapon icon.
- Searching (user chose it as the next step): [SACK] Search=1, SearchTime=0.8 (seconds an item). A container opens
  with every cell a "?"; the items of the list are found one at a time in list order while the grid shows (Tick.gek:
  GetTimePlayed 0 difference, at most 100 ms a frame, last time in the player's AuxVar *SACKTl - a trait is a 32-bit
  float, too coarse for a long save's milliseconds). `_rv` = how many of the list are found, kept on the container as
  the temporary AuxVar *SACKSr (until the game is closed), 9999 with Search=0. The cell being searched has a light
  veil and a bar that fills (tile Srch, `_sp`). Only found items can be taken; take all = the found ones; taking
  lowers `_rv` by the kinds taken. Selected but not found: "SEARCHING ..." / "NOT SEARCHED" instead of the name.
  New: Mark.gek (the mark's place), Rev.gek (one more found: its cell, mark, name), cell trait `_rv` + text Q.
  New tiles and root traits -> needs a game restart (the grid is built once per session).
- Not built: time by size / value / skill, a search sound, bodies you killed counting as searched, forgetting when
  a container respawns (now: forgotten when the game closes), a spinner (tried nothing with rotation yet).
- 20:01 user: searching (0.2) works in game ("ok, it work").

# 2026-12-04 20:1x (chat/sack): S.A.C.K. 0.3 - stacks, condition, part of a stack. Built, deployed, NOT RUN
- Fill.gek lists inventory references now ([SACK] Stacks=1: `cont.GetAllItemRefs 0 1 0 0`, one per stack as the game
  keeps them; Stacks=0 = GetAllItems as before). Inventory references live one frame, so per entry the base form
  (*SACKIt), count (*SACKCn, GetRefCount), condition (*SACKHp: GetCurrentHealth of the reference / GetHealth of the
  base, Cnd.gek; -1 for things without) and "base form is in the list twice" (*SACKDp, weapons / armour only) are kept.
- Take.gek modes: 0 stack, 1 all found, 2 one (Shift + take key), 3 half rounded up (Ctrl). Normal path still
  RemoveItemTarget by base form. Only a WHOLE stack with *SACKDp = 1 is moved by its own inventory reference:
  TakeIR.gek finds it again (base, count, condition within 0.005) and calls `ref.RemoveMeIR PlayerRef`. Known about
  RemoveMeIR from forum posts (not checked): no OnAdd block runs, quest / playable flags are ignored; ownership is
  not cleared on this path. One / half of such a stack falls back to RemoveItemTarget (may come off the twin stack).
- `_rv` (found count) only drops for stacks that went whole. Cells: trait `_hp`, bar H (red when <= 0.3).
- Avoided on purpose: a negative literal in a condition (`> -0.005` -> squared difference) and `%%` in a format string.
- 20:22 user: 0.3 "seem ok". Log of that run: nothing failed to compile, 60 takes (34 whole stacks, 26 with Shift =
  one; none with Ctrl, no take all, no theft), ONE take "by its own stack 1" (RemoveMeIR path ran once), two 9mm
  Pistols listed as two cells (condition 0.4 and 0.97). OPEN: many armour pieces off bodies log condition 0 exactly
  (Ballcap with Glasses, Bandana, Leather Jacket, Brahmin-Skin Outfit ...) - probably GetCurrentHealth giving 0 for a
  stack with no health data (= full in the game), not really broken things. Asked the user what the Pip-Boy shows.
- 20:34 user's Pip-Boy screenshot: Ballcap with Glasses really is CND 0 (greyed out like the Leather Jacket, Merc
  Cruiser Outfit, Recluse Vest ... taken off bodies) - so condition 0 in the log is TRUE, Cnd.gek is right, nothing to
  change. Why clothes off bodies are broken in this setup was not looked up (a mod of the list, e.g. Corpse Looting
  Restrictions, is a guess).

# 2026-12-04 20:4x (chat/sack): S.A.C.K. 0.4 - EFT search look. Built, deployed, NOT RUN
User sent three EFT screenshots ("the style"): unknown items are black shapes on diagonal hatching with "???" top
right and "?/?" bottom right; the header says "SEARCHING" with a turning ring and a m:ss timer; a found item has
its short name top right; before anything is found the area says "UNSEARCHED".
- Cells: X = textures\FORESKIN\SACK\hatch.dds over a cell not found yet; the picture I always shows, black (rgb *
  _rv) until found; U "?/?" bottom right; K top right = "???" or the first 10 letters of the name (Fill.gek / Rev.gek);
  the big "?" is gone. Depths: hatch 32, picture 33, texts / condition 34, frame 35, search bar 36.
- Header right: St "SEARCHING   m:ss" (Tick.gek, a new string once a second; `_se` ms searched since it opened) and
  Sp = SACK\spinner.dds turned with `rotateangle` (radians - JAM's JDC.xml uses the trait this way; rotateaxisx / y
  7 = the middle of the 14-unit picture; `_sa` = ms * 0.006 mod 2 pi). Both go when all is found. The page moved
  under the grid, right.
- tools/sack/make_tex.py makes hatch.dds (64 x 64) and spinner.dds (32 x 32).
- Not built: the "UNSEARCHED" plate before the search starts (ours starts at once), real short names, a red "?/?".
- Unknown: does rotateangle turn an image injected into the HUD, and around which point.

# 2026-12-04 20:5x (chat/sack): S.A.C.K. 0.5 - search time by item and character, found sound. Built, deployed, NOT RUN
(0.4, the EFT look, has no report from the user yet - both are tested with the same game start.)
- ItemTime.gek: SearchTime x size (SearchBySize: 1.3 - weight * 0.06, weight capped at 10 -> 1.3 .. 0.7) x value
  (SearchByValue: 1 + value * 0.0014, capped at 500 -> 1 .. 1.7) x the player's factor, at least 150 ms. Worked out
  once per item (`_it`, `_ii`), logged "sack: searching item n - t ms".
- Skill.gek (SearchSkill), once per opening -> `_sf`: (1.3 - Perception * 0.06) x (1 - skill * 0.004), skill = Lockpick
  for containers, Survival for bodies, kept in 0.35 .. 1.5. Logged in the "sack: open" line as "search factor".
- Found.gek (SearchSound): `PlaySound UIMenuFocus` per item found. EditorIDs of the game's UI sounds read from
  FalloutNV.esm's SOUN group (123 start with UI; UIItemTakeAll, UIItemGenericUp, UIMenuOK ... exist).
- Numbers are first guesses - the user tunes them by feel; the formulas' constants are in the two small files.

# 2026-12-04 20:54 (chat/sack): S.A.C.K. 0.6 - the user's rummaging sound. Built, deployed, NOT RUN
- User gave an mp3 ("Hands_rummaging_thro_1", 3.0 s, 48 kHz stereo, very quiet: peak -18 dB) as the loot sound.
  Cut into three 1 s pieces, mono 44.1 kHz 16 bit, +15 dB, 20 / 30 ms fades: sack/sound/fx/foreskin/sack/rummage_0..2.wav
  (made with ffmpeg in the cloud shell; the mp3 itself is not in the repo).
- Rum.gek: no plugin file = no SOUN record, so `TempCloneForm UIItemGenericUp` three times, each pointed at a piece
  with JIP `SetSoundSourceFile sound "fx\foreskin\sack\rummage_n.wav"` (geck.uesp: SetSoundSourceFile sound filePath;
  the example path starts at fx\, so under Data\Sound\ - not stated), kept in the player's AuxVar array *SACKSnd,
  played with PlaySound. Tick.gek plays piece (second mod 3) at every new second of searching -> at most 1 s of sound
  after the search ends (PlaySound cannot be stopped). [SACK] SearchRummage=1; SearchSound (the tick) now ships 0.
- JohnnyGuitar has PlaySoundFile / StopSoundFile / StopSoundLooping (changelog) - their syntax could not be read
  (geckwiki page fails to load, no mod of the list uses them), so they are not used. Worth another look for a real loop.
- Unknown until run: does a cloned sound with a new file play at all, is the path base right, loudness in game.
- 21:00 user: 0.4 - 0.6 run in game: "ok, it work", the rummaging sound plays (cloned sound + SetSoundSourceFile works, path base Data\Sound\ is right). He did not hear the found tick: SearchSound ships 0 since 0.6 (not a fault).
- 2026-12-04 21:2x user: "a whole black instead of the black silhouette". 0.6.1: Build.gek - the cell picture `I` is now
  visible only when the cell has an item AND it is found (`_has` x `_rv`), so unsearched cells are the plain dark cell
  with the hatching, "???" and "?/?" and no shape. The picture is still filled in the background, so nothing else
  changed. Not run in game yet. Build.gek runs once per session: if the old silhouettes still show after loading
  a save, restart the game.
- 21:34 user: that was a misunderstanding - he wants the shape kept, only restyled: lighter light-grey hatching,
  "???" bold white with a black outline, the shape pure solid black with slightly soft edges. 0.6.2 (undoes 0.6.1):
  Build.gek - unfound cells get a grey underlay XB (62,66,70) and lighter stripes (150,155,160 at 150); picture I
  alpha 255 always (black while not found, depth 34); soft edge = S1..S4, four copies of the picture one unit off
  left/right/up/down in black at alpha 85 under it (Fill.gek sets their filename with I's); K shows only the found
  name; "???" is now Q, font 28 (FORESKIN_Bender_Bold, else the grid font) white at depth 36 over eight black copies
  Q0..Q8 (not Q4) one unit around it. A cell is now 22 tiles, payload about 6 kB (was 15 / 2.9 kB). Not run yet.
  Build runs once per game session: a save load keeps the old cells, restart the game to see it.
- 21:43 user screenshot of 0.6.2: bold outlined "???" and solid black shapes with the soft edge show as planned, but
  only some cells had the hatching - XB (grey underlay) and X (hatch) were both depth 32 and the game drew them in
  either order per cell. 0.6.3: B depth 30, XB 31, X 32 (S 33, I 34 unchanged). Same depth = no guaranteed order:
  give stacked layers their own depth. He also sent an EFT HOLSTER slot for comparison (wider dark stripes on light
  grey, a ring with a number in the middle of the slot being searched) - not acted on, asked first.
- 21:50 user: "make it like EFT" (both points). 0.7:
  * hatch.dds remade: lines 4 px of every 8 (was 2.2) - stripes and gaps about equal, like EFT. Coloured dark now:
    grey underlay XB 80,82,84 + stripes 20,21,22 at alpha 170 (about 40 on 80, EFT measured 35-40 on ~75).
  * Srch (the cell being searched) gets R, spinner.dds 30x30 in blue (70,165,225) turning with the header ring
    (_a copies the root _sa), and Pc, a blue bold number in its middle: this item's progress in percent 0-99
    (Tick.gek writes it only when it changes, root trait _spn). EFT's number may mean something else (seconds?) -
    percent is my choice. The bottom bar stays. Not run yet; needs a game restart (Build runs once per session).
- 21:58 user screenshot of 0.7: stripes and the blue ring show. Two faults: (1) empty cells were the grey of the BG
  plate - 0.6.3 had put the cell base B at depth 30, the same as BG/Hd/Ft, so the plate drew over it in some cells;
  (2) the black picture covered the middle of the ring, so the percent number could not be read (only bits of it
  showed above the shape - the Srch rect's depths did not put it over the cell's picture).
  0.7.1: cell depths B 31, XB 32, X 33, S 34, I 35, texts/bar 36, ??? outline 37, ??? 38; Sel 39; Srch V 36, G 39,
  F 40, R 39, Pc 40. Mark.gek sets _sq=1 on the cell being searched (root _qk remembers which, cleared next time);
  that cell's picture and soft edge are hidden (cell trait _nq = 1 - _sq), like EFT's HOLSTER while searching.
  Lesson again: never share a depth with a layer you must be above - the BG plate counts.
- 22:23 user: centre the number in the blue ring; the header ring is off (his crop: letters at 42-54 px, ring at
  49-63 px, so the ring sat ~8 px low and was bigger than the letters). 0.7.2: Pc left-justified, x / y = ring middle
  - me().width / height * 0.5 (the zoomed size, see the zoom experiment notes). Header Sp 10 x 10 units (was 14),
  y -25.5 (was -20), x Gw - 17 so its right edge stays, rotate axis 5 / 5. Not run yet; needs a game restart.
- 22:35 user (0.7.2 screenshot: number centred, OK): bigger ring, not solid but a trail - EFT: glowing light-blue
  number in the middle, a semi-transparent full ring around it, a bright arc (about a quarter) on it. 0.7.3:
  make_tex.py writes ring_trail.dds 64x64 (band r 24-30 of 32): full track alpha 0.22, arc head at 0 deg (right),
  tail fading linearly over 150 deg counter-clockwise behind it - right if the HUD turns rotateangle clockwise
  (screen y down, assumed, NOT KNOWN); if the tail leads, rebuild with `make_tex.py --ccw`. Preview checked as a png.
  Srch R = ring_trail.dds 52 x 52 units (was spinner 30), colour 100,190,245, axis 26/26. Pc zoom 56 (was 42),
  colour 165,222,255, depth 41; glow = Pg0..Pg8 (not Pg4), the same number 1.5 units around in 70,165,235 alpha 70,
  depth 40; Tick.gek writes all nine strings. Not run; needs a game restart.
- 22:53 user (0.7.3 shot): ring too big and still not centred. Measured on his crop (about 1 px per unit): ring
  centre about 10 units above and 2.5 left of the cell centre, number about 5.5 above and 2.5 right.
  The ring offset fits a rotateangle pivot that is not in tile units (axis 26 behaving like ~17 = 26 / 1.5, i.e.
  screen pixels at 1440p?) - not proven. 0.7.4 stops guessing: no rotateangle at all. make_tex.py writes 24 frames,
  ring_00..23 (64x64) and spin_00..23 (32x32), each 15 deg further clockwise (checked as a preview sheet);
  Tick.gek turns _sa into frame 0..23 (root _ak) and swaps Sp/filename and Srch/R/filename only on a new frame.
  Cell ring 40 units (was 52, 30 before). Number zoom 46 (was 56), Pc and glow nudged x -1.5 / y +3.7 (his offsets
  scaled to the smaller zoom: me().height seems to include space under the digits). Header ring keeps y -25.5 /
  10 units - that move was measured with the old rotating picture, may need redoing. Not run; restart needed.

# 2026-12-04 23:0x (chat/sack): S.A.C.K. 0.8 - a FORESKIN addon (packaging + palette + editor drag). Deployed, NOT RUN
- User: S.A.C.K. ships bound to FORESKIN ("綁在一起"), and chose the fullest option: package + colours + editor drag.
- Found that no core or DLL change is needed: Addon.gek builds every section of an addon.ini that has Widget= (others
  are skipped), a Rect widget is the tile HSF_Root/HSF_Skin/HSF_<Section> with live x / y / width, and the editor
  already drags addon Rects (S.H.A.F.T., 2026-12-03 19:54).
- Layout now like S.H.A.F.T.: sack/config/FORESKIN/Addons/SACK/addon.ini ([Addon] Version=0.8 BaseHeight=1440,
  [Palette] Sack*, [SackFrame] Widget=Rect Anchor=Center Pivot=TopLeft X=225 Y=-294 Size=506x408 Fill=0,0,0,0 - the
  old default place, [SACK] the settings - no Widget, so not built). Section names: [SACK] and [SackFrame] differ
  (ini sections ignore case). Textures moved to textures/FORESKIN/Addons/SACK (script paths changed). Old SACK.ini
  gone (its keys are in [SACK]; X / Y / Cell replaced by the frame). README sack/FORESKIN_SACK_README.txt.
  package.py packs sack/ -> FORESKIN-SACK-0.8.zip (test pack checked: scripts, addon.ini, textures, sound, README).
- Boot.gek: FORESKIN.ini [Addons] SACK=0 switches it off (string "0", like the other addons); waits (5 x 3 s, the same
  counter as for HSF_Root) for HSF_SackFrame before building. Build.gek: frame found -> cell = Floor((width-1)/Cols),
  root x / y copy its own _px / _py (= frame x, frame y + 26: the title strip), _rf 1; no frame -> the old fixed
  place (logged). Tick.gek: every frame _px / _py follow the frame (written only on change) - a drag shows at once;
  a width change needs a restart (the grid is built once). In FORESKIN's editor (_HSF+SysIsEditing) the open grid
  closes and Preview.gek shows it empty ("Drag the S.A.C.K. frame to move the grid"); after the editor _pv 0,
  _on 0, _sig -1 (the next container fills again).
- Col.gek: "<red>..<alpha>" from [Palette] name, default R,G,B,A; 16 constant colours of Build.gek now come from
  it (plate, strips, texts, cells, unsearched, hatching, selection, ring, glow, number). Left fixed: the title's
  steal red formula, the picture (black until found), the ??? outline / white, the soft edge. Not skin-first.
- Dev mod: old textures/FORESKIN/SACK and config/FORESKIN/SACK.ini moved to the attic, the rest synced.
- Unknown until run: the frame is built and found (log "addon SACK loaded - 1 widgets"), the grid in the same place
  as before, editor drag moves the grid, the preview shows and goes, Col.gek compiles (else colours are empty).
  Unused now: spinner.dds, ring_trail.dds (frames replaced them) - still shipped.
- 23:27 user idea (agreed, NOT started - "for now all good"): move the generic S.A.C.K. functions into FORESKIN core so
  other skins / addons can use them and S.A.C.K. really calls FORESKIN: Pic / PicAlt (item -> icon path), Cnd (item
  condition 0..1), Rum / Snd (custom wav without an esp), Keys (take keys over and give them back), Col -> core
  Pal.gek (skin-first colours), the "panel follows a Rect" part. Stays in S.A.C.K.: Build, Fill, search timing, Take,
  Steal. Cost: new core files, S.A.C.K. then needs the next FORESKIN version. Order agreed: run 0.7.4 / 0.8 in game
  first, then move (same code, new place and names).

# 2026-12-04 23:3x (chat/sack): FORESKIN script library 1.3.0 + S.A.C.K. 0.9 uses it. Deployed, NOT RUN
- User 23:27/23:28: move S.A.C.K.'s general functions into FORESKIN so other skins / addons can use them (and
  S.A.C.K. truly needs FORESKIN) - "move it now" (before 0.7.4 / 0.8 were run).
- core/NVSE/user_defined_functions/FORESKIN/ - 8 NEW files, no existing core file changed:
  LibItemIcon / LibItemIconAlt (were SACK Pic / PicAlt), LibItemCnd (Cnd), LibPickupSound (Snd), LibPlayWav
  (Rum made general: any .wav path, the clone kept in the player's AuxVar "*HSFWav:<file>" - an AuxVar name built
  from a string, untested), LibKeyGrab (Keys' loop: tile path + key array + on/off; the tile holds _d<i> / _kd),
  LibFollow (Tick's follow-the-frame block: tile, section name, y offset), LibPalXml (Col + skin first through
  Pal.gek: sets HSF_Skin/_pf = HSFEd/_sf like Addons.gek, back to "." after). Skin Guide section 17 documents them.
- S.A.C.K. 0.9: Fill / Take / Tick / Keys / Build call FORESKIN\Lib*.gek; SACK Pic PicAlt Cnd Snd Rum Col moved
  to the attic (repo and dev mod). Boot.gek: if any library script does not compile -> "needs FORESKIN 1.3.0" and off.
  Palette names Sack* can now be set by a skin. README / addon.ini: 0.9, needs FORESKIN 1.3.0.
- FORESKIN's own version strings still say 1.2.0 (Boot.gek, README): bump at release. The Lib files exist only on
  chat/sack - main / a FORESKIN release needs them before S.A.C.K. can ship.
- Dev: the 8 Lib files were ADDED to "FORESKIN (dev)" (nothing replaced there).
- 23:33 user: "still work" (0.9 in game). FORESKIN.log: "addon SACK loaded - 1 widgets", grid 6 x 4 of 56 units
  (= from the [SackFrame] width, same as before), no "needs FORESKIN" / "did not compile", LibItemIcon pictures and
  LibItemCnd conditions in the fill lines, "lib: sound made for ...rummage_0/1.wav" (LibPlayWav and the AuxVar name
  built from a string work), a take went through. Not reported yet: editor drag + preview, ring / number centring
  (0.7.4 frames), header ring, palette colours look the same.
- 23:41 user: cannot drag S.A.C.K. Cause: the editor's mouse pick (EditTick.gek) only looks at list entries with "|";
  Addon.gek / Loader.gek give Rects "~" (plates behind other widgets: never picked). S.H.A.F.T.'s drag was of
  ShaftBody, an Icon - my reading "addon Rects drag" was wrong. Fix, no core change: [SackFrame] Widget=Icon,
  Texture=hatch.dds (any picture of the addon), Color=0,0,0,0 (not seen, still picked by its box), Size as before.
  LibFollow.gek comment + Skin Guide 17 say Icon. Needs a game restart (widgets are built once). Not run yet.
- 23:48 user: "Ok, it work" - the grid drags in FORESKIN's editor (invisible Icon [SackFrame] + LibFollow). The editor
  saved X=173.5 Y=-180 into the dev mod's addon.ini (the repo keeps the shipped 225 / -294).

# 2026-12-05 00:1x (chat/sack): S.A.C.K. item icons + multi-cell sizes, step 1 - sample sheet (full colour)
- User: render the models, full colour (not the weapons' bw_ink). Uses chat/detail-icons' tools/weapon_icons (bsa,
  esm.records, nif.shapes3d, render3d.rasterise + shade 'color') - found via ../../../detail-icons until it is merged.
- tools/item_icons/count.py: named items FNV + DLC 3761 (971 different models); + TTW 4902 (1153 models). NOTE 1564
  items / 16 models, CCRD 324 / 6, KEYM 337 / 7: most items share a model -> icons keyed by model path, not EditorID.
- tools/item_icons/sample.py -> _work/sample.png: views - 'item' (Z up, 28 deg turned, 14 deg from above; flat
  things from above at 35 deg), 'front' (worn outfit, biped MODL, turned 18 deg). Shapes with textures\gore\ or named
  meat* (dismember caps) left out; worn outfits also drop textures\characters\ (exposed skin); a model whose only
  shape is a small box (10mm ammo, 12 tris) keeps it (render.keep_shape would drop it). WEAP: MODL only (MOD2 is the
  shell casing). Cells = round(size / 12 units), 1..6 x 1..4: 10mm 1x1, .308 box 2x1, stimpak / Nuka 1x2, RadAway 2x1,
  scrap metal 2x2, pistol 2x1, hunting rifle 6x1 (needs a cap), worn outfits 4-6 x 4 (T-pose arms), ground models
  3x2 - 4x1. Waiting for the user: worn vs ground for armour, the size rules.
- 00:21 user: armour as it lies on the ground (world model MOD2). Step 2 done: tools/item_icons/batch.py --index ->
  sack/config/FORESKIN/Addons/SACK/items.ini ([Icon] EditorID=<crc32 of the mesh path>,<w>,<h>; 2941 items, 970
  pictures, 1 model failed: an effect), then --part 0/2 + 1/2 together (both cores) -> 971 DXT5 pictures (Pillow 12
  saves DXT5), 84 px a cell, 29 MB, in about 80 s. Cells: 12 units, 1..5 x 1..4, upper-body armour (BMDT 0x4) at
  least 2x2. Fixes on the way: an all-gore model keeps its gore, a cleaver whose nodes are all skipped names keeps
  them, alpha-tested shapes (NiAlphaProperty) drop pixels with texture alpha < 0.5 (cut_alpha; 276 redone with
  --alpha). Overview: tools/item_icons/overview.py. Odd: ARMO Skeleton has no ground model (T-pose), some glass is
  cut by its alpha. TTW items: not made yet. The scripts do not read items.ini yet (step 3).

# 2026-12-05 00:3x (chat/sack): S.A.C.K. 0.10 - multi-cell grid with the made pictures. Deployed, NOT RUN
- User 00:27: ok to 8x5 and biggest first. items.ini fix first: a model with two sizes has <id>_<w>x<h> for the
  second picture - the index now names the file (all 2941 lines checked against the files).
- Build.gek: grid cells G<n> (B dark, XB + X hatching while _uf) and item tiles C<k> (k = place on the page, x / y /
  _w / _h set by Fill; IB plain block when found; S1..S4 soft edge + I picture in the box _ix _iy _iw _ih; N / U / K /
  Q* / H placed from _w / _h with <copy src="parent()" trait="_w"/><add>-4</add>). Sel and Srch sized from root
  _sw _sh / _qw _qh (Srch _cx _cy = middle; ring, number and glow use <add src="parent()" trait="_cx"/>). Depths: G 31-33,
  IB 34, soft edge 35, picture 36 (tint 255 now: true colours), texts / bar 37, ??? 38 / 39, Sel 40, Srch 37-42.
  A root traits line went over 500 characters: split.
- Fill.gek: entries collected into local arrays with GetEditorID -> items.ini [Icon] (picture, w, h; clamped to the
  grid) else the Pip-Boy picture 1x1; sorted by area 20..1 (stable: the game's order within a size, so the found count
  *SACKSr stays right); laid out first-fit (rows top down, cells left to right) on the current page, a new page when
  it does not fit; AuxVars *SACKPg *SACKX *SACKY *SACKW *SACKH *SACKK (tile) per list place. The page shown = the
  selected item's page; G cells reset, hatching set under items not found; unused tiles hidden. K text: 4 + 6 x w
  letters of the name.
- Sel / Mark / Rev: by item (its box); Rev clears the found item's cells' hatching. Preview clears G _uf.
- Tick: left / right / wheel = item before / after; up / down = the nearest item of the page above / below the
  middle column, else the last item of the page before / first of the next. Page change -> Fill, else Sel.
- addon.ini 0.10: Cols 8, Rows 5, [SackFrame] Size 674x540 (cell stays 56 units). Dev ini: X / Y kept.
- Unknown until run: compile of Fill (array reads in While conditions, Sv_Split of the index value), the layout,
  operator attributes <add src= trait=/> / <mul src= trait=/> in injected XML, speed of Fill on a big container.

# 2026-12-05 00:4x-01:2x (chat/sack): item pictures for the player's own load order (tools/item_icons/local.py)
- User: generate from his load order; think about a tool players run themselves. His game has 7906 named items
  (NS, STARS, Caliber, TTW ...), the shipped index covers vanilla only (e.g. Jeans Outfit, .45 Colt (240gr JHC) fell
  back to Pip-Boy pictures in the 00:41 shot - otherwise 0.10 ran fine: no compile errors, Roving Trader Outfit 3x2).
- tools/item_icons/loadorder.py: Source = files as the game sees them. MO2(game, profile): enabled mods of modlist.txt
  (top wins) loose meshes / textures over BSAs; BSAs from the profile's archives.txt (MO2's list, 113 here - NS packs
  "NS C NSALVO M 00.bsa" etc. that no plugin name matches) + plugin-named ones; a BSA with "<name>.override" beside it
  (81 here, an xNVSE feature) wins over loose files; stock Data last. Its own BSA reader takes version 103 too
  (CaliberX.bsa is Oblivion format; only 104 has "embedded names" in flag 0x100). Data(folder, plugins.txt) = the
  player's version (a real Data folder, or the tool started from MO2's executables list). items(): every active
  plugin's item records, later wins. Profile M: 3 s for 1697 mods / 484k archive files, 1 s for 249 plugins.
- tools/item_icons/local.py: measure all models (sizes.json in _work/local, resumable), write items_local.ini, render
  in --part 0/2 + 1/2 runs (resumable). MipTextures decodes only the DDS mip level needed (no real speed gain - the
  rasteriser was the cost). batch.rasterise_fast: triangles batched by bounding box size (2..64 samples) with numpy,
  z-test by lexsort per pixel; checked equal to render3d.rasterise (same coverage, same shape per pixel, dz < 4e-6);
  1.6 x on mod meshes. Result: 2052 models, 14 failed, 6391 items in the index, 2040 pictures, ~12 calls of 2 parts.
- Output goes into the dev mod (generated, NOT in the repo - other mods' files): config/FORESKIN/Addons/SACK/
  items_local.ini + textures/FORESKIN/Addons/SACK/Local/. Fill.gek: items_local.ini first (Local\), then items.ini.
- Odd: ToyDollDMT tiny in a big box (something invisible in its model), armour without a ground model is a T-pose.
- Player version (not built): run from MO2's executables (sees the merged Data) or on a Vortex Data folder; needs a
  Windows build (PyInstaller, numpy + Pillow, ~30-50 MB) made on Windows; minutes for a big list.

# 2026-12-05 11:5x (chat/sack): weapons dropped by killed enemies
- User: weapons are not in the loot grid of killed enemies. Cause: an actor drops its weapon on death (a world
  reference on the ground, seen next to the body in the 00:41 shot); GetAllItemRefs cannot see it (geck wiki: it
  still shows in the inventory, but inventory functions cannot reach it). Also corrected my reading: GetAllItemRefs
  args are typeCode noNonPlayable noQuestItems noEquipped - our "0 1 0 0" only leaves out non-playable items.
- Fill.gek: candidates first (inventory, then for a body, base type 42 / 43, JIP GetDroppedRefs: valid, not
  disabled, within 500 units of the body), then names / pictures / sizes as before. AuxVar *SACKWr = the world
  reference (the player = in the inventory). Take.gek: such an entry -> rHSFW.Activate PlayerRef 1 (the game's own
  pick-up: condition, mods, ownership / crime as usual), counts as the whole stack gone.
- Not run yet. Unknown: Activate from a script picks it up without a menu; GetCurrentHealth on a world ref via
  LibItemCnd; the found order (dropped weapons sort by size with the rest).
- 12:06 user: "ok, it work". Log: 10mm Pistol (2x1, condition 0.65, Local picture) listed from the body, taken "by its
  own stack 2" (= Activate) - player 1 -> 2; Winchester Model 1892 5x1, Mauser C99 2x1 with their conditions.

# 2026-12-05 12:1x (chat/sack): S.A.C.K. 0.11 - EFT search: UNSEARCHED, mouse mode, click to search, double click take
- User (EFT screenshot of an UNSEARCHED loot panel): mouse cursor + drag; E starts the search, all items show as
  unknown, click them one by one to search. Chosen: freeze the player (world goes on), clicking costs time (blue
  ring), double click takes.
- No DLL needed: JIP ToggleHUDCursor / GetCursorPos X Y (screen px; * 960 / iSize H = HUD units) / IsKeyPressed 256 2,
  the freeze of FORESKIN's editor (DisableControl 0..27 but 25 / 26, those not already off).
- Found per item now (the "first _rv found" prefix is gone): the container keeps temporary AuxVars *SACKSt (search
  started), *SACKFb / *SACKFh (found base forms + condition); Fill sets *SACKFd per list place (search off = all).
  Not started: _us 1 - every cell hatched, no items, "UNSEARCHED" text (Build: Us, bold zoom 70, centred by me()).
- Mouse.gek (cursor + freeze, controls kept in *SACKCtl; AuxVarSize as DxClock uses it), Act.gek (found -> Take
  mode, else _qi = it, timer reset), Hint.gek by state (0 unsearched / 1 looking / 2 mouse). Close leaves mouse mode.
- Tick: in mouse mode the open container stays even without a crosshair ref (_kn = kind); hover selects; left button
  edge on an item: not found -> search it, found + second click within 400 ms on the same item -> take. Searching
  counts only _qi (ItemTime per item); found -> *SACKFd 1, container list, Rev, _qi -1, Mark, Sel. Keys: take key =
  mouse mode on (starts the search when _us) / off; R all found; F game menu; arrows / wheel (now acts 8 / 9); Enter
  (28, act 7) = Act on the selection (Shift one, Ctrl half). _pm starts at 255 (8 keys).
- Take: only *SACKFd items (mode 1 = every found one); the _rv / *SACKSr bookkeeping is gone.
- FOUND: tools/lint/gek_lint.py never looked at sack/ by default ("0 problems" before this were core only); sack/
  added to its list. All S.A.C.K. scripts lint clean now (one undeclared fHSFY in the new Tick code caught).
- Not run yet. Unknowns: GetCursorPos units, SACK/x / y read back as numbers, the cursor over the HUD, the freeze.

# 2026-12-05 12:2x (chat/sack): S.A.C.K. 0.12 - timed turning up, stop button, EFT look
- User (EFT shots: POCKETS tab, [ring SEARCHING] [red X] 0:00, a hatched UNSEARCHED plate; an EFT grid): showing
  what is in it must take time too, a button to cancel; improve the UI - EFT's grid has a clear, thicker outer line
  and darker, thinner lines inside.
- Turning up: after the take key the search turns up the items one by one in list order (half an item's
  ItemTime each), kept on the container (*SACKRv, prefix of the sorted list; Take lowers it by the stacks taken
  whole). Until all are there every cell stays hatched and the rest of the list is hidden (Fill: _rn, iHSFInc);
  Sel / hover ignore items not turned up. A click on a turned-up item searches it first (_qi), the turning up waits.
- Tick search block rewritten: mode 1 = searching _qi, 2 = turning up (_rp on, _rn < _cnt); _ii = item (+100000
  turning up) for its time; _qs = searching now (sets "SEARCHING" / "SEARCH" on the button); _sbv = button shown
  (not all turned up, or searching). St now only "m:ss" ("0:00" on opening).
- Stop: a click on the red X (Cx, shown while _qs) or a right click (257) -> _qi -1, _rp 0. The SEARCH button (Sb,
  _bx = its x, hover _hs / _hc white veils) goes on turning up. Take key: mouse mode on also switches _rp on.
- Look: SackPlate (the lines between cells) 40,43,46 (was the light 74,78,82); new SackBorder 150,156,162 = a 2-unit
  outer frame Bo (depth 38); title tab Tab (_tw = 7.2 x name length + 18) with a border-coloured right edge; header
  right [spinner + SEARCHING] [X] 0:00; UNSEARCHED = one grey plate + hatch_wide.dds (1024x640, stripe every 16 px:
  the cells' spacing at 8x5) over the whole grid, the word + a small ring. New palette SackTab / SackButton /
  SackCancel. Every injected payload holds one element (check_xml flagged pairs; split).
- Not run yet.

## S.A.C.K. 0.12.1 - freeze fix (2026-12-05)
- 0.12 hung the game while loading: FORESKIN.log had "sack: building the grid" 118-347 times in a row per session and
  never "grid built". That line is written once, outside every loop, and only Boot calls Build (once), so the script
  must have jumped back above it over and over. No script error in nvse.log and the crash logger was empty.
- What changed from 0.11 was only straight-line code before the loops (header buttons, border, tab, UNSEARCHED
  plate), about 6 KB more of script: the loops sat that much further into it. The cause in xNVSE is not proven.
- Fix: Build.gek is split. Build.gek keeps settings, palette, root, plates, texts, header and the UNSEARCHED plate;
  the new BuildGrid.gek {cols, rows, cell, font, bold} does cells, items, Sel and Srch and reads its own 8 colours.
  Both are smaller than the 0.11 Build that worked.
- Guards: each script stops (and logs which step it was on) if it comes back to its start (*SACKBld / *SACKBldG,
  reset by Boot), and every While in BuildGrid stops after 5000 turns in all. "sack: build step N - ..." lines show
  how far it got.

## S.A.C.K. 0.13 - EFT header and unsearched plate (2026-12-05)
- Header: the search block sits right after the title tab (x from _tw, Tick sets _bx = _tw + 3 for clicks): btn.dds
  (dark, rounded, lighter top) with the ring spinner (ring_XX frames instead of the thin spin_XX), SEARCH /
  SEARCHING / SEARCHED, the red rounded X (xbtn.dds, while searching), then the time in bold with a dark shadow copy
  (Sts). Shown whenever searching is on (_so). The tab is tab.dds (light top line, gradient, darker sides) and ends in
  slant.dds instead of the bright 1-unit line.
- Before the search: unsearched.dds (768x480, uncompressed - DXT5 banded the dark gradient and tinted it green)
  covers the whole grid: near black, very dark "\" stripes, darker in the middle, thin dark edge with an inner
  shadow. The bright outer border is hidden while _us. UNSEARCHED in the regular Bender, the ring_05 frame beside it.
- No footer strip by default (SackFooter alpha 0); the texts under the grid stay.
- hatch.dds / hatch_wide.dds stripes flipped to "\" too. Cell colours (SackUnsearched / SackHatch) unchanged.
- New palette keys SackFooter, SackUnsearchedPlate; SackTab / SackButton / SackCancel defaults changed (they tint
  grey pictures now).

## S.A.C.K. 0.13.1 - second freeze, same pattern (2026-12-05)
- 0.13 hung right after opening a body (log ends at "fill ..."). 0.12.1 opened fine; the 0.13 Tick changes are small
  and loop-free, but they pushed Tick.gek from 21.9 to 22.7 KB (without comments and indents) - and the key loop
  (While iHSFI < 8) runs every frame near its end. Same picture as Build.gek in 0.12 (froze at 26 KB, ran when split).
- Working theory (not proven): xNVSE mis-jumps a loop in a script past some compiled size. Not a plain offset limit -
  Build 0.11 ran a loop at 18.7 KB - so the rule is kept simple: gek_lint now fails any script over 21000 bytes
  without comments and indents (Compass.gek exempt at 22.9 KB: it runs).
- Tick.gek's mouse block is TickMouse.gek {log}: Tick 18.6 KB, TickMouse 4.6 KB. Tick logs "sack: first frame of the
  grid ran through" once per opening (_fd).

## S.A.C.K. 0.13.2 (2026-12-05)
- 0.13.1 runs (the split fixed the hang after opening). User: header, slant, ring, red X and the black silhouettes match.
- While items are turned up, only the cells of the one being turned up now (*SACK... of index _rn, this page) are
  hatched; the others stay plain. Search start / stop / resume set _dirty so the mark moves or goes at once.
- Sel.gek: no "NOT SEARCHED" / "SEARCHING ..." under the grid (it showed half cut off outside the grid bottom-left now
  that there is no footer strip). "EMPTY" stays.
- Darker grid lines and border: SackPlate 26,28,30,245, SackBorder 78,82,86.

## S.A.C.K. 0.14 - softer, flatter (2026-12-05)
- Stripes: hatch.dds (cells of unknown items) and unsearched.dds redrawn wide and Gaussian-blurred (carbon-fibre
  like), lower contrast; unsearched.dds has no dark edge or inner shadow any more.
- Header 20 units high (-21..-1) with a 1-unit light line along its bottom (Hl, SackHeaderLine 150,156,162,80).
  tab.dds has no frame lines: brighter left, fading right to 0.55; slant.dds is that end colour, cut "/" over 8
  units; btn.dds's left edge is cut at the same slope, the block sits at _tw + 2 so the gap is even. X 20x20.
  Texts centred on -11. Tick sets _bx = _tw + 2; TickMouse hit test -21..-1.
- No outer border: SackBorder alpha 0 (Bo still built - an alpha brings it back).
- UNSEARCHED zoom 82, SackUnsearchedText 200,204,208,215 (also its ring); ring 12x12 right of the word, placed from
  _usw (Tick measures Us/width on opening).
- Items not found: no "?/?" (U text gone); "???" keeps its 8 black copies as outline.

## S.A.C.K. 0.14.1 (2026-12-05)
- The header cut goes "\\" (user): the tab is a trapezoid whose bottom reaches further right; the search block's left edge
  is cut the same way (slant.dds, btn.dds). Gap still 2 units all the way down.

## S.A.C.K. 0.14.2 (2026-12-05)
- Stripes: 8 dark + 8 light a cell (user) - hatch.dds period 8 of 64 px, unsearched.dds period 12 px (a cell =
  96 px of it), both only lightly blurred.
- Header texts: ring + SEARCHING centred as one group in the block (Sbt x = its centre, + 8.5 while _qs for the ring
  at _tw + 13); SEARCH / SEARCHED alone centred. Title one unit lower (its letters sat high).

## S.A.C.K. 0.14.3 (2026-12-05)
- Header texts vertically centred by eye from the 13:49 shot: title centre -8 (zoom 55 sat about 2 units high),
  SEARCH / X / time -10.5, time shadow -9.5. A text box is taller than its letters, so -0.5 x height sits high.

## S.A.C.K. 0.14.4 (2026-12-05)
- SEARCH / X / time one more unit down (-9.5, shadow -8.5). The time shows only while searching (_qs), not after.

## S.A.C.K. 0.14.5 (2026-12-05)
- The header time counts down (user): what is left of the item being searched / turned up, whole seconds rounded up
  (_rs). The rummaging sound still steps on the seconds searched (_ss).

## S.A.C.K. 0.14.6 (2026-12-05)
- 0.14.5 always showed 0:01: an item takes 0.3-0.6 s, rounded up to a second. Now: turning up = this item left +
  the ones to come at this item's time (estimate); searching one = its rest. Under 10 s tenths (4.3), else m:ss.

## S.A.C.K. 0.14.7 (2026-12-05)
- Selection: no white frame (SackSelect alpha 0); a faint light veil over the item instead (Sel/V, SackSelectVeil
  255,255,255,20).
- "Fog" under the texts of found items: fog_t.dds (top, under the short name, darker to the right) and fog_b.dds
  (bottom, under the count, only with _cv), 16 units high, depth 36.5 (over the picture, under the texts).

## S.A.C.K. 0.14.8 (2026-12-05)
- Outer border back, round the whole panel (header + grid, y -22 .. Gh+1), 1 unit, SackBorder 67,84,83 (#435453, user).
- halo.dds: soft dark fog shadow 14 units round the panel (Halo, depth 29, SackHalo tints / fades it).

## S.A.C.K. 0.14.9 (2026-12-05)
- Border round the grid only again (user), 1 unit, SackBorder 72,72,70 (#484846, user).

## S.A.C.K. 0.14.10 (2026-12-05)
- Stripes: dark and light equally wide. PIL draws a line's width across it, but the period was set along a row
  (sqrt 2 wider), so the dark stripes covered ~70%. soft_stripes now draws 4x and takes width = period/sqrt2/2.

## S.A.C.K. 0.14.11 (2026-12-05)
- Stripe colours from the user: light #312f2e, dark #272725 - cells (SackUnsearched 49,47,46, SackHatch
  39,39,37,255) and unsearched.dds (drawn in them, no middle darkening). Same 8 + 8 stripes a cell.

## S.A.C.K. 0.14.12 (2026-12-05)
- Stripes 4 dark + 4 light a cell: the user picked A of four drawn densities (4/8/12/16). "8 dark and 8 light" meant
  the bands counted together. hatch.dds period 16 of 64, unsearched.dds period 24 px.

## S.A.C.K. 0.14.13 (2026-12-05)
- unsearched.dds in the user's greys: light band 30, dark groove 14, blur 1.8 px (bands reach ~15 and ~29, midtone ~20 between), 2 px edge 6.
  Cells unchanged (#312f2e / #272725).

## S.A.C.K. 0.14.14 (2026-12-05)
- Three stripe looks from the user: UNSEARCHED plate (12..16 / 26..34, done in 0.14.13); the cell being turned up -
  _uf 2, SB + SX layers, SackScan 50,50,47 / SackScanHatch 33,33,31, hatch.dds (blur 1.0); cells of an item not
  examined yet - _uf 1, SackUnsearched 84,84,78 / SackHatch 55,55,51, hatch_soft.dds (blur 1.6, frosted).

## S.A.C.K. 0.14.15 - frosted glass, fake (2026-12-05)
- No real backdrop blur in the HUD; the game now shows dimly through instead. SackPlate alpha 150, SackCell 180, stripe
  bases SackUnsearched 99,99,91,180 (brighter to make up for the see-through) and SackScan 50,50,47,180; stripes stay
  solid, so the grooves read solid and the light bands frosted. A cell's dark square B shows only under plain cells
  (_uf 0), so layers do not stack opaque. Before the search Fill sets _uf 3 (no cell layer) under the plate, and
  unsearched.dds has alpha 165 (light) .. 215 (grooves), edge 255.

## S.A.C.K. 0.14.16 - S.P.E.R.M. style 2 (2026-12-05)
- Item pictures darker (user: "add some shadow, dark a bit"): batch.shade_sperm - ambient 0.16, no albedo boost, AO
  from the depth buffer (up to -50% in crevices), exposure to 0.8 only when off, blacks lifted 0.04; soft drop
  shadow (2,3 px, blur 3, 55%). STYLE 1 = old. style_preview.py draws old | new.
- Re-made: Items (971) and Local (2040). A picture older than _work/style2_since (_work/local/style2_since for
  local.py) is made again; touch the file to re-make all after a style change.

## S.A.C.K. 0.14.17 (2026-12-05)
- Border 2 units (x/y -2, Gw+4 x Gh+4). The header strip and its light line start at -2 and are Gw+4 wide, the tab
  starts at -2 (width _tw+2), so the title part ends where the border does (user: it was a little short). Header
  parts 18 high (-21..-3, line at -3, border from -2): tab, slant, block, X 18x18 at _tw+104, time at _tw+128;
  texts one unit up. TickMouse hit test -21..-3, X +102..+120.

## S.A.C.K. 0.14.18 (2026-12-05)
- The UNSEARCHED plate stays while the search turns things up (Fill: _us also while *SACKRv < count); the items not
  examined yet show all at once when it is done. Its ring shows only while searching (_us x _qs) and turns with the
  others (Tick sets Ui/filename). "Started" (*SACKSt) now decides E restarting and the SEARCH button (_sbv), not
  _us - so E or SEARCH after X goes on instead of starting over.

## S.A.C.K. 0.14.19 (2026-12-05)
- UNSEARCHED ring 6.5 units up (y = Gh/2 - 12.5): on the 15:15 shot its middle sat ~10 px below the letters'.

## S.P.E.R.M. 1.0 - the player tool (2026-12-05)
- Static Prop & Equipment Render Module: local.py for players. Not a PyInstaller exe (antivirus false positives on
  Nexus, user): tools/sperm/build.py packs the official embeddable Python 3.12.8 (signed python.exe) + numpy 2.5.5 +
  Pillow 13.0.0 (win_amd64 wheels in tools/sperm/_dl, git-ignored) + app\ (the renderer's modules copied from
  tools/item_icons and detail-icons/tools/weapon_icons, imports patched) + SPERM.bat + README.txt ->
  tools/sperm/dist/SPERM-1.0.zip (30.9 MB). Plan (user): zip on GitHub Releases, Nexus page links to it.
- sperm.py: finds MO2 (ModOrganizer.ini in its folder or above, %LOCALAPPDATA%\ModOrganizer\* instances; reads
  gamePath, selected_profile, mod/profiles directories; Z:\ -> / under Wine) or the game (registry Installed Path +
  %LOCALAPPDATA%\FalloutNV\plugins.txt), asks when more than one. Output: MO2 mods\"S.A.C.K. Local Icons", else
  Data. All cores but one (multiprocessing), resumable, _sperm_cache.json keeps sizes + where each model came
  from (a changed model is drawn again), --redo, _sperm_failed.txt.
- Tested on Linux with the system Python against the user's MO2: 20 pictures identical to local.py's. NOT tested on
  Windows / with the embeddable Python yet.

## S.A.C.K. in-game check: OnAdd (2026-12-05)
- Item OnAdd blocks DO run when S.A.C.K. takes an item (JIP RemoveItemTarget): "Case Box, 10mm" taken from a
  container turned into Case, 10mm in the player's inventory (user's shot 16:17). 195 FalloutNV.esm items have an
  OnAdd block (key cards setting quest variables, faction armour warnings, Lucky 38 upgrades ...) - no change needed.

## S.A.C.K. 0.15 - EFT cell colours (2026-12-05)
- A found item's cell is tinted by what it is, after EFT's colours (user's table of 4673 EFT items): itemcat.py
  works the category out from the record - 0 default (food, drink, armour), 1 blue (weapon mods, keys, misc), 2 yellow
  (ammo, notes, books, quest items - header flag 0x400), 3 black (guns), 4 grey (melee / unarmed / grenades / mines /
  thrown - DNAM anim 0,1,2,10..13; caravan cards), 5 orange (ALCH with ETYP 10 chems / 11 stimpak; ETYP 12 food /
  13 alcohol or ENIT flag 0x2 = default), 6 violet (MISC worth 150+), 7 green (Caps001, CMNY, CHIP).
- The index gets a 4th field: EditorID=<picture>,<across>,<down>,<category> (batch --index, local.py, sperm.py;
  addcat.py added it to the existing items.ini and the dev items_local.ini). Fill reads 3 or 4 fields; without a
  4th it asks ItemCat.gek (GetType, GetWeaponType, GetValue, GetEquipType, GetFlagsLow & 1024 - IsQuestItem is false
  through a ref variable, geckwiki).
- Each C<k> has IB (SackCell, _kc 0) and IB1..IB8 (SackCat* palette keys), visible by _kc x _rv; Fill sets _kc.
- items.ini: 633 default, 661 blue, 873 yellow, 186 black, 492 grey, 54 orange, 29 violet, 13 green.
- NOT tested in game: GetEquipType / GetFlagsLow in ItemCat.gek (only for items without an index entry).

## S.A.C.K. 0.15.1 (2026-12-05)
- Found items of the default category: their own colour SackCatDefault 60,62,61,200 (#3c3e3d, user); empty cells
  keep SackCell.

## S.A.C.K. 0.15.2 (2026-12-05)
- Selection: the veil (Sel/V) moved under the picture (depth 34.5, over the cell colour, under shadows 35 / picture
  36) and brighter (SackSelectVeil 255,255,255,60) - it was hard to see (user).
- Footer strip back: SackFooter 20,21,22,205; the halo reaches down over it (Gh+101) - the texts sat bare on the
  game (user: unreadable over bright ground).
- Condition bar, one rule: under 30% red, 30-60% yellow, over 60% white (blue channel now steps at 0.6).

## S.A.C.K. 1.0, FORESKIN 1.3.0 (2026-12-05)
- User: S.A.C.K. is good for 1.0. addon.ini Version=1.0, README 1.0. FORESKIN core 1.3.0 (Boot.gek log / console
  lines, README with a 1.3.0 change entry: the Lib*.gek library). S.A.C.K. checks the library, not the version text.
- Not checked in game before 1.0: a theft (title red, owner reacts), Shift / Ctrl + Enter, R take all.

## S.A.C.K. 1.0 fix before upload: putting things in reset the search (2026-12-05)
- User: every item put in brought UNSEARCHED back and everything had to be searched again. Cause: the plate shows
  while *SACKRv (items turned up, a count in list order) < the item count - one more item = not all turned up.
- *SACKDn on the container: turning up finished (Tick when the last one turns up; Fill also sets it when *SACKRv >=
  count, for searches from before). With it Fill counts everything as turned up. Cleared when a search starts.
- What the player put in is known: Fill keeps a snapshot of the container (*SACKSn base forms, *SACKSc condition,
  *SACKSd GameDaysPassed) after every fill of a started search; an item not in it at the next fill, within 0.042 days
  (1 game hour), is added to the found list ("sack: X was put in - known"). Older snapshot (a container that refilled
  itself after days): the new things have to be searched. Not tested in game yet.

## S.A.C.K. 1.0 fix before upload: loading a save forgot every search (2026-12-05)
- (Corrected 2026-12-23 from JIP's source, serialization.h:217: "*" AuxVars are NOT cleared when a save loads, only
  when the game ends. They keep the values of the save played before; reset them by hand after a load.)
- The container's search state was JIP temporary AuxVars (*SACKSt / *SACKRv / *SACKDn / *SACKFb / *SACKFh): not saved,
  gone after a game restart. Now SACKSt / SACKRv / SACKDn / SACKFb / SACKFh, saved in the co-save. The
  put-in snapshot (*SACKSn / Sc / Sd) and the per-list values on the player stay temporary. Searches made before
  this change are not carried over. Not tested in game yet.

## S.A.C.K. 1.0 fix before upload: controls after loading a save in mouse mode (2026-12-05)
- Found while answering "is it save safe": Mouse.gek kept the controls it froze in the temporary AuxVar *SACKCtl.
  Loading a save in mouse mode (Esc is not a control, the pause menu works) runs Boot -> Close -> Mouse 0 with the list
  gone - the controls would stay off if they outlive the load. Now the bits are in the SACK tile's traits _ca
  (controls 0..13) / _cb (14..27): tiles outlive a load. Whether DisableControl itself survives a load was not checked.
- Save safety, for the record: the search state is JIP AuxVars in the co-save (.nvse), no plugin, nothing in the .fos.

## S.A.C.K. 1.0: short names inside their own cells (2026-12-05)
- User: the name in a tile's top right ran into the next cells. FNV has no ShortName like EFT, so: shortname.py makes
  one per item and the index gets a [Short] section (EditorID=text, "-" = nothing). Fit is measured: Bender's glyph
  advances (FORESKIN_Bender.fnt, 256 cp1252 bytes, the same table as the user's font 3), zoom 38, budget
  (56 x cells - 10) / 0.38 font units (calibrated on the 13:49 shot: ~0.96 HUD units per font unit at zoom 100 - 1.0
  used). Rules: shortnames.ini override (EditorID, or by name when the index is made), drop "(...)", ammo
  ".308 Round, JSP" -> ".308 JSP", "12 Gauge ... Magnum" -> "12ga Mag.", a word table (Microfusion Cell -> MFC,
  Purified -> Pur. ...), long words to 4 letters + ".", words dropped from the end, then cut with an ellipsis
  (cp1252 0x85); a 1-cell item gets nothing rather than a stub. addshort.py wrote it into items.ini (2941) and the
  dev items_local.ini (6384, 2 empty); local.py and sperm.py write it too.
- ShortName.gek {base, cells}: shortnames.ini [Short] EditorID (in game, the player's own), else items_local /
  items [Short], else the full name cut by letters (15 font units a letter). With a font other than Bender (root
  _fnt from Build) or cells under 56 units an index name is cut by letters too.
- Kd0..Kd3: four black copies (alpha 150) one unit around the short name, under it (depth 36.8).
- Not tested in game yet.

## S.A.C.K. 1.0: short names with smaller cells (2026-12-05 17:35 shot)
- The user had resized [SackFrame] to 500 wide: 41-unit cells. ShortName.gek then cut index names by letters (8 at
  56 units -> 5 at 41) and most 1-cell names vanished. Now the name's zoom follows the cells (38 x cs / 56, K and
  Kd0..3 in BuildGrid), so the offline fit holds for any cell size; the letter rule is only for fonts other than
  Bender and for names not in the index (at the 56-unit geometry).
- shortname.py: the first word stays whole while later ones are shortened; words dropped from the end before the
  first word is shortened; a connector left at the end goes ("Rum & Nuka" -> "Rum"); a lone abbreviated adjective
  gives way to the noun ("Pur." -> "Water"). Cherry Bomb -> Cherry, Mole Rat Steak -> Mole Rat, Coffee Mug -> Coffee.
  shortnames.ini: Rum&Nuka, Victory, Mug. items.ini / items_local.ini [Short] written again.

## S.A.C.K. 1.0: empty containers take a moment too (2026-12-05)
- User: an empty container was done at once. Now, with the search started and SACKDn not set, an empty one keeps
  the UNSEARCHED plate (Fill) and Tick runs one turning-up step on no item: ItemTime's plain time x 0.5 x 3 (1.2 s at
  SearchTime 0.8, then the player's factor), then SACKDn - "EMPTY". The SEARCH button shows for it; the countdown
  no longer goes negative. Fill only sets SACKDn by itself for a container with items. Not tested in game.
- 2026-12-05 user: the same soldier as a 30-frame animation (anim4.gif, 640 x 360, 100 ms a frame) - "2 versions, EFT
  style and clear". New tools/shaft/sheet_from_gif.py: frames -> mask sheet (shape = not background with the ink
  filled in: closing r2 + flood fill from the border - Image.fromarray can be read-only, floodfill then silently does
  nothing, so .copy() first) + hud_alpha sheet (luma; coloured parts 0.5 x brightness). Used frames 6..29 (0..5 stand
  almost still) = 24 frames, 6 x 4: 0 stand, 10 crouch (orig 16, last still kneel), 23 prone ->
  Frame=min(PostureAnim,1) * 10 + max(PostureAnim - 1,0) * 13. SHAFT_Smooth / SHAFT_SmoothClear replaced by these
  (Version 1.1, 270 x 152, 96 pictures each); the 12-frame zips stay as 1.0 in release/. preview_addon.py GIFs in
  release/previews/*_24.gif. UNTESTED in game (24 tiles per layer, the formula).
- 19:30 user: the anime girl and the Vault Boy also in the old style. "Classic" addons from the same 12-frame sheets
  (tools/shaft/operator_smooth, vaultboy_smooth): lines_from_art.py --up 2 on their *_nv.png, make_tex_clean.py
  --grid 4x3 --tex 3 --inner 0.8 (the Operator / Vault Boy 1.0 look: dark body, outline + inner lines + glow).
  SHAFT_OperatorSmoothClassic (ShaftOc*, 780 x 456 = 260 x 152) and SHAFT_VaultBoySmoothClassic (ShaftVc*, 704 x 456
  = 235 x 152), addon.ini from the 9-frame ones with the 12-frame Frame formula. New dev mods "... Smooth Classic (dev)".
  Zips + preview_addon.py GIFs in release/. UNTESTED in game.
- 19:44 user asked why the Operator Classic shows less detail than the Vault Boy one (measured: same height, 65 % of
  the area, 42 % of her figure is dark shading - jacket, stockings, hair - which the line pass drops, and only 6.7 %
  strong ink vs 11.1 %). Tried tone / sensitive lines / both (tools/shaft/operator_smooth/_try/compare.png); user chose
  both: lines_from_art.py --lo 0.05 --hi 0.20 (new options) -> stance_sheet_lines_sens.png, make_tex_clean.py --inner 1.0
  --tone stance_sheet_nv.png (new: tone_<i>.dds = the drawing's brightness inside the figure, 99th pct = 1).
  Addon 1.1: + [ShaftOcTone] Depth 2, Color=208,214,220,56 (between the dark body and the lines; line 3, parts 4).
  Vault Boy Classic unchanged. UNTESTED in game.

## S.A.C.K. 1.0.1 (2026-12-05) - built and deployed, NOT RUN in game
- From the sources (JIP-LN-NVSE, xNVSE on GitHub): xNVSE RemoveMeIR <dest> = a deferred RemoveItem(type, xData, count,
  keepOwner 0, 0, dest, 0, 0, 1, 0) - the same game call as JIP RemoveItemTarget, so OnAdd runs (as tested for
  RemoveItemTarget), but the owner is ALWAYS cleared and the move happens after the script. JIP RemoveMeIRAlt
  <count> <clrOwner> <dest> does it at once with keepOwner = !clrOwner -> TakeIR uses it (bug: a stolen stack taken
  by inventory reference came out clean).
- JIP HasScriptBlock <type> <form>. Block numbers read from compiled scripts of the load order
  (tools/sack/script_blocks.py): GameMode 0, MenuMode 1, OnActivate 2, OnAdd 3, ... OnOpen 31 (0x1F), OnClose 32 (0x20).
- Load order (TTW + NS): 5169 containers, 242 scripted; 115 OnActivate, 5 OnOpen, 2 OnClose, 3 MenuMode; 120 have none
  of them (95 VendorMerchantContainerScript, GameMode only). Tick.gek now leaves only OnActivate / MenuMode / OnOpen /
  OnClose containers to the game.
- Boot.gek: MessageEx when S.A.C.K. is off (no HSF_Root, FORESKIN < 1.3.0, Tick does not compile) - a player saw
  only the vanilla menu with FORESKIN 1.2 and no message.
- To check in game: a vendor-script container uses the grid; a grave (GraveContScript) / Nuka machine still gets the
  game's menu; steal one of two stacks of the same weapon (other condition) -> owned (red in Pip-Boy?) and gone from
  the container at once; FORESKIN 1.2 -> the message shows.
- (later the same evening) Replaced the "OnActivate/MenuMode/OnOpen/OnClose -> game" filter with Just Assorted Mods'
  way (read from JustAssortedMods.esp SCTX: JLMCrosshairEventHandler, JLMOnKeyEventHandler, JLMCloseContainerUDF):
  Scripted.gek = JLM's rules (OnDestructionStageChange 35; ShowMessage 0x1059 / MessageBox / MessageBoxEx /
  MessageBoxExAlt 0x2826 in OnActivate or GameMode; OnActivate without Activate 0x100D; GameMode + OnActivate with
  Activate and IsActionRef 0x1069 / GetActionRef 0x10CD -> the game's menu), opcodes by GetCommandOpcode, answer
  cached per ref (*SACKGm), now for bodies too. JLM also checks 0x14DC (not identified; MessageBoxEx by name here)
  and lets graves through with a shovel (not done: graves show a message -> game).
  Open.gek: DisableScriptedActivate 1 / Activate PlayerRef 1 / DisableScriptedActivate 0 (JIP swaps the Activate
  opcode in OnActivate for an empty one), FakeScriptEvent "OnOpen" - once per opening (*SACKOp), at search start,
  item search (Act) and take (Take). Shut.gek: FakeScriptEvent "OnClose" on Close and on switching containers.
  Known: F (game menu) after an S.A.C.K. opening runs OnActivate a second time. Tick.gek 20140 / 21000 bytes.
- To check in game: a grave / Nuka machine -> game menu; a quest box with OnActivate (MS18TheosAmmoBoxScript,
  vMojaveExpressBox ...) -> grid, and its quest stage moves on the search; no menu pops up; console/log clean.
- 2026-12-05 21:22 IN GAME (user): Scripted.gek compiles after the literal-name fix (the $stringvar version gave
  "Error line 46" every frame and let everything through); mantis ootheca (destructible) -> game's menu OK;
  Super-Duper Mart medicine kit (MS03MedicineKitScript, OnActivate with "activate player") -> grid, E starts the
  search, NO game menu, the quest's raider line plays = Open.gek's DisableScriptedActivate + Activate PlayerRef 1
  works. Still open: Nuka machine (message box -> game), console free of errors, OnOpen / OnClose containers, theft
  by RemoveMeIRAlt, the MessageEx when FORESKIN is too old.
- 21:24 IN GAME (user): console clean after a restart ("[S.A.C.K.] 1.0.1 active (enabled 1)", no compile errors);
  Shalebridge compost heap (ShowMessage in OnActivate) -> the game's container menu + its message box. Scripted
  containers done. Not tested: OnOpen / OnClose containers, theft through RemoveMeIRAlt, the too-old MessageEx.
- 21:29 IN GAME (user), bodies (placeatme + kill): Van Graff thug (OnActivate) -> grid, no menu; crucified slave
  (message box) -> game; Primm resident and brahmin (GameMode + IsActionRef/GetActionRef) -> game - all as
  Scripted.gek predicts. Open question: drop the activator-check rule for dead bodies (CRBrahminScript /
  PrimmResidentScript only call Activate when dead - safe with Activate PlayerRef 1; 277 actor bases).
- 21:30 user DECIDED: keep JAM's rules as they are for bodies too (brahmin, Primm residents ... -> the game's menu).
- 21:45 IN GAME (user): Goodsprings schoolhouse safe (OnOpen only, locked -> console unlock): FakeScriptEvent alone
  did NOT run it (DoOnce 0 on a fresh save); with ExecuteScript after it DoOnce = 1. Lonesome Road eyebot (OnClose
  only) had worked without ExecuteScript (sparks gone) - why the two differ is not known; Open / Shut now both run
  ExecuteScript after FakeScriptEvent (the two scripts are safe to run twice).
- 21:47 correction: the first "still 0" was the quest's Current stage, not OpenedSafe - so FakeScriptEvent alone may
  well have run OnOpen (as it did OnClose on the eyebot); ExecuteScript may make such scripts run twice. User chose
  to ship 1.0.1 with ExecuteScript as tested (OpenedSafe = 1, DoOnce = 1). Check later: drop ExecuteScript?
- 21:50 A/B TEST (user, fresh save, game restarted): WITHOUT ExecuteScript the safe's OnOpen runs too (OpenedSafe = 1).
  The 21:39 "still 0" was the quest's Current stage, not OpenedSafe - FakeScriptEvent alone was fine all along.
  ExecuteScript taken out again (it would run such scripts twice).

# 2026-12-05 C.O.N.D.O.M. step 1 (chat/condom): core channels for the power armour addon
- Power Armor Training = PERK FalloutNV.esm 058FDF (EDID PowerArmorTraining), read from the esm with a small parser.
- Times in the new Dx parts: GetTimePlayed 0 with the last value in temp AuxVars (*HSFSuitT, *HSFBodyT, *HSFViewT),
  dt at most 0.1 s; a raw gap > 0.5 s (load, long menu) = resync (no hit pulse from loading a save with less HP,
  sway reset). Ages (StPAAge, StPAOffAge) are accumulated dt, so float32 traits are fine for them.
- WpnClipSize = max(GetWeaponClipRounds, most rounds seen since that weapon form was drawn) - covers magazine mods
  after a reload. Remembered per form in *HSFClipWpn / *HSFClipMax.
- 2026-12-05 23:01 FIRST RUN (TTW, Megaton, EFT skin, CDMPROBE): all three parts compiled and started, no runtime
  errors. Log: "Power Armor Training 1" after player.addperk 58FDF (so TTW uses the FalloutNV.esm perk), "power armour
  on 1" on wearing T-51b. Screenshot: PAAGE counting (19.8), OFF 999, TRAIN 1, LOAD 1.13 (467 / 413 -
  InventoryWeight / CarryWeight work), limbs 1.00, SWAY 0.68 mid-turn with the box moved, CLIP 12 RATIO 1.00.
  Not seen yet: OFF counting after taking the armour off, HitPulse, a crippled limb, RadRate above 0.
- NCR Salvaged Power Armor (FalloutNV.esm 13316A) has no power-armour flag: StIsInPowerArmor stays 0 in it.

# 2026-12-05 C.O.N.D.O.M. step 2 (chat/condom): state layouts [<Widget>@<State>] (FORESKIN 1.4.0)
- Positions are live traits on each widget's frame tile (Frame.gek): _ax/_ay anchor, _px/_py pivot, _ux/_uy plain X/Y
  (or formula + _edx/_edy), _lx/_ly = X/Y plain. New: _sx/_sy on EVERY widget, added to x/y (0 = normal place).
- StateReg.gek (Loader after the skin loop with the skin file; Addon.gek after each addon's widgets with the addon file
  and scale): GetINISectionNames, sections with "@" -> one tile per moved widget HSF_Root/HSFSt/S<i> (_w "|name",
  _k, base anchor/pivot _bax.._bpy, per state 1..5 _hj _ajx _ajy _pjx _pjy (-1 keep) _hxj _xj _hyj _yj in HUD units).
  Tiles, not temp AuxVars (those may be gone after a load; the HUD is built once per session). An addon may move a
  skin widget (same HSF_Skin namespace); first file to set a widget+state keeps it.
- StateTick.gek every frame: mask of PA/Aim/Combat/Sneak/Weapon (all 0 while SysIsEditing so drags save the normal
  X/Y); on change, per widget k = first state on that it has; leaving 0 saves _ax.._py; state: its anchor/pivot or
  the saved ones, _sx = state X - _ux (plain X) or = state X (formula X, added). Back to 0 restores.
- v1 keys: Anchor, Pivot, X, Y (plain numbers). Not yet: Size, Enabled, HideOn, editor state drop-down (DLL).
  State sections are read at the build only: changing them needs a restart (F11 does not re-read them).
- The editor DLL keeps unknown sections (line-preserving SkinFile), so [X@State] survive an editor save.
- 2026-12-05 23:10 TESTED OK by the user ("3 all got it"): [Compass@Aim] (addon moves a skin widget), [CdmP1@Weapon]
  (plain X replaced), [CdmSway@Sneak] (added to a formula X).

# 2026-12-05 C.O.N.D.O.M. step 3 (chat/condom): addon skeleton + IfMod= / UnlessMod=
- New widget keys (skin and addon, read at the build in Loader.gek / Addon.gek right after Widget=): UnlessMod=<plugin>
  (not built when it is loaded), IfMod=<plugin> (only when loaded). Log "[name] not built - UnlessMod=... is loaded".
- Addon CONDOM (repo condom/, dev mod 'FORESKIN - CONDOM (dev)', needs enabling in MO2): scan lines (Icon 3840x1440
  centre, Color=HUD,22), visor corners (dark + HUD line, 512 px, UnlessMod=Helmet Overlay.esm - the user HAS Helmet
  Overlay, so he sees no corners), name plate, [Compass@PowerArmor] bottom centre. ShowWhen=StIsInPowerArmor |
  StPAOffAge < 0.4. Pictures: tools/condom/make_tex.py (PIL, DXT5).
- 2026-12-05 23:18 WORKS in game (user: "ok, it work"). First try failed only because the new MO2 mod was not in the
  profile (log: "addons: 2 folders") - the addon files are now ALSO in 'FORESKIN (dev)'. Log: 8 corners "not built -
  UnlessMod=Helmet Overlay.esm is loaded", [Compass] in PowerArmor registered.
- RISK found reading the editor (main.cpp PushPos): for a plain X / Y widget the DLL writes the tile's x / y directly,
  which kills the XML formula (so _sx / _sy no longer move it) until a restart. TEST: open the editor (Shift+F11),
  close it, then aim / wear power armour - does the compass still move? If not: StateTick should also write x / y
  directly for plain-X widgets without _tw (x = parent box or screen * anchor + _ux + _sx - width * pivot).
  2026-12-05 23:58 user: after the editor was open the compass STILL goes to the bottom centre - fine as long as the
  compass itself is not dragged (PushPos writes x / y only for widgets it moves). Untested: a widget dragged in the
  editor, then its state.
- Children (Parent=) keep the parent box _bx/_by read at the build (the editor pushes new ones when it drags the
  parent); StateTick does not, so a moved parent leaves its children behind - do not give state sections to parents yet.

# 2026-12-05 C.O.N.D.O.M. step 4a (chat/condom): defense panel (left), DtValue
- New channel DtValue (DxSuit: Player.GetAV DamageThreshold - to check that it includes the armour's DT).
- Panel (addon.ini): CdmPanel plate (Anchor Left), integrity bars body / helmet, DT + RAD, RAD/S, stand-in limb figure
  (first 6 lib:white blocks; now the drawn figure, see below), LIMB CRIPPLED, LOAD bar + SERVO OVERLOAD, HP / AP,
  "PA TRAINING NOT FOUND" under it. The drawn limb figure: the user makes it with Gemini (one picture, flat colour
  per part on black - prompt given in chat 2026-12-05), I cut it into 6 masks + an outline.
- LIMIT HIT: 96 widget slots (editor list HSFEd/_w*, fade channels _HSF+Fade0..95 in Channels.xml, HSFReg _h/_d/_g,
  DLL kMaxWidgets = 96). EFT skin 78 + S.A.C.K. 1 + CONDOM ~25 built > 96: widgets past 96 still show but cannot be
  dragged in the editor or fade. Dev: CDMPROBE switched off ([Addons] CDMPROBE=0 in the dev FORESKIN.ini). For the
  1.4.0 release: raise to 160 (Channels.xml Fade slots, Loader / Addon / Frame registries, DLL kMaxWidgets + rebuild).
- UNTESTED in game.
- Limb figure: the user's Gemini picture (tools/condom/pa_limbs_gemini.jpg, 1792x2400, flat colours by hue: red head,
  green torso, yellow right arm = viewer's left, blue left arm, cyan right leg = viewer's left, magenta left leg;
  shaded parts darker but same hue). tools/condom/cut_limbs.py: hue classes (sat > 0.45, value > 0.22), opening /
  closing, drop specks < 400 px, crop, fit 256x512; fills eroded a little and baked at 45 % alpha, outline 6 px at
  512. In game: 6 Icons Size=100x200 (Color=@Danger > @Amber > HUD by Limb*) + limb_line (Color=HUD), panel X=100 Y=150.
- 2026-12-05 23:29 first in-game look of the panel (screenshot): WORKS - limb figure (left leg red = viewer's right,
  correct), LIMB CRIPPLED, DT 56 in T-51b (so GetAV DamageThreshold includes the armour), HP / AP, LOAD bar red over,
  compass bottom centre, title. Font 1 Size 20 is wider than guessed: BODY / HELM labels ran into the bars, the %
  into the bar end, LOAD text and SERVO OVERLOAD overlapped. Fixed: labels 18, bars X=90 118 wide, figure 120x240,
  LOAD row red when over, SERVO OVERLOAD centred on its own row, panel 300x510. (The white limb man + "You can't
  sprint..." top left in that screenshot are other mods.)
- 23:39 second look (screenshot): layout fixed, only the load bar ran through SERVO OVERLOAD -> SERVO Y=462, HP/AP Y=488,
  panel 300x522. Next before step 5 (fades for boot / shutdown): raise the 96 widget slots, CONDOM's widgets are past 96.

# 2026-12-05 widget slots 96 -> 160 (chat/condom, for FORESKIN 1.4.0)
- Loader.gek (HSFEd/_w*, HSFReg/_h* _d* _g* declared 0..159, skin limit), Addon.gek, Frame.gek (HideDelay / Changes /
  fade registries), Channels.xml _HSF+Fade96..159, DLL kMaxWidgets 160 (HSF_EDITOR_VERSION "1.4.0-dev"), built in a cloud
  shell with editor/setup_toolchain.sh + build.sh -> sha256 08480810daf4c9fa. HSFTyW (per-prompt-type moves) stays 96.
- DLL deployed by copy to .new + mv (rename), so a running game keeps the old mapped file.
- 2026-12-05 23:49 user: "look normal". Log: HSFEditor 1.4.0-dev loading, snapshot 112 widgets, no "more than" lines,
  CONDOM 25 widgets. (Not reported: state layouts after closing the editor.) Was: look for "HSFEditor 1.4.0-dev loading" in FORESKIN_editor.log, no "more than ... widgets" lines,
  CONDOM's widgets draggable in the editor (listed under "Addon C.O.N.D.O.M.").

# 2026-12-05 C.O.N.D.O.M. step 5 (chat/condom): boot, shutdown, hit noise, cracks, warnings (CONDOM 0.2)
- Core channels (DxBody): Flicker 0..3 (60 ms steps), Blink 0/1 (0.4 s), from GetTimePlayed 0 as Int % n.
- Boot (StPAAge): CdmBlack full-screen black until 0.35 s, FadeOut 0.5; title from 0.4 s; 5 check lines at 0.5 / 0.8 /
  1.1 / 1.4 / 1.7 s (DEFENSE OK or red WARN by PATrained), FadeIn 0.12, gone at 5 s with FadeOut 0.8; panel and the
  no-training line from 1.9 s with FadeIn 0.5; scan lines FadeIn 0.6.
- Shutdown: CdmCollapse flip-book collapse_0..7 (Frame = StPAOffAge * 20) while !StIsInPowerArmor & StPAOffAge < 0.4.
- CdmNoise: noise_0..11 (4 frames x 3 strengths), Frame = Flicker + 4 * floor(min(HitPulse, 0.99) * 3), Color HUD,170.
- CdmCrack: crack_0..2 (cumulative glass cracks), stage by HelmetCndRatio < 0.6 / 0.35 / 0.15, white 140.
- CdmLowHP: edge.dds red blinking below 25 % HP; CdmCrit "ARMOR INTEGRITY CRITICAL" (armour < 25 %, Blink);
  CdmRadEdge / 2: edge in HUD colour on Flicker 0 (RadRate > 0.5) and Flicker 2 (> 3). SERVO OVERLOAD blinks.
- Pictures: tools/condom/make_tex2.py. CONDOM now ~41 widgets (EFT 78 + SACK 1 = ~120 of 160).
- 2026-12-06 00:13 user: boot and shutdown animations WORK; he will improve them later (polish pass, not now).
  Not reported yet: hit noise, cracks, low HP edge, ARMOR INTEGRITY CRITICAL, radiation edge.

# 2026-12-06 C.O.N.D.O.M. step 6 (chat/condom): target bracket, kill confirm, ammo (CONDOM 0.3)
- Core: EnemyB.gek kill confirm - the tracked actor in temp AuxVar *HSFEnmRef (+ *HSFEnmX/Y/D, its last screen place
  and distance); when it is no longer tracked and GetDead: *HSFKillT = now, EnemyKillX/Y/Dist set, log "enemy: the
  tracked enemy died". EnemyKillAge = seconds since (999). Loader.gek: SkinScale channel = the skin's 960/BaseHeight.
- FOUND: pixel channels (EnemyScreenX/Y, TgtScreenX/Y ...) are the SKIN's pixels; an addon formula is multiplied by the
  ADDON's scale - wrong when the BaseHeights differ (Vanilla 960 vs CONDOM 1440). Addons write
  X=EnemyScreenX * SkinScale * <addon BaseHeight>/960 (CONDOM: * SkinScale * 1.5). Skin Guide section 15 at release.
- Bracket: 4 corner Icons (bracket_*.dds 28 px), half width max(20, min(130, 510/d)), height max(60, min(560, 2975/d))
  (d = EnemyDistance, metres; person 1.75 m, ~1700 px per metre at 1 m on 1440p), top at the point above the head;
  HP bar under it, "{EnemyDistance} M" beside it. Kill: red corners flashing (Flicker < 2) + TARGET NEUTRALIZED 1.2 s.
- Ammo: {AmmoClip} right of the crosshair, red at <= 25 % of WpnClipSize, LOW AMMO / RELOAD blink.
- 2026-12-06 00:22 WORKS in game (user: "it work, and cool"). CONDOM ~55 widgets (EFT 78 + SACK 1 -> ~134 of 160).

# 2026-12-06 state sections: Hide=1 (chat/condom)
- Frame.gek: every widget has _so (1), multiplied at the end of _vw - so a hidden widget fades like any hide and its
  children (following its fade channel) hide with it; the editor's show-all is inside _vw before it, but StateTick
  puts every widget in its normal state while editing, so _so is 1 then.
- StateReg reads Hide= (1 or not) into _o<j>; StateTick sets _so = 1 - _o<k> (1 in no state).
- CONDOM: [HP|AP|RadIcon|EnemyBar (EFT), HPBracket|HPLabel|APBracket|APLabel|RadBracket (Vanilla)]@PowerArmor Hide=1.
  Names a skin lacks log "there is no widget [..] (yet) - skipped". 2026-12-06 00:29 screenshot in power armour:
  the EFT HP / AP bars gone (Hide works), the red low-HP edge showing (CdmLowHP works).

# 2026-12-06 C.O.N.D.O.M. 0.4: HUD inertia
- X=ViewSwayX * 24 + <place>, Y=ViewSwayY * 16 + <place> on the panel, every part of it (children keep the parent box
  read at the build, so each carries the sway itself), the title, the boot lines, the no-training line, CdmCrit.
  The place is the LAST number so an editor drag changes the place, not the factor. Write "- 40", not "+ -40".
  Not on: full-screen effects, the bracket (world-anchored), the ammo by the crosshair. 2026-12-06 00:45 WORKS (user).
- Dev-check for the editor overwriting addon.ini: use `git -C <wt> show HEAD:<path>` (sgit has no -C: the earlier
  check read an empty file and cried wolf).
- 2026-12-06 11:46 user: hit noise, visor cracks (SetEquippedCurrentHealth 50/30/10 0 on the T-51b helmet, base 100),
  ARMOR INTEGRITY CRITICAL (400 of 2000 on the body) and the radiation edge ALL WORK. Helmet Overlay draws along with
  them (both show together).
- 11:50 user saw two sets of cracks: Helmet Overlay has Visor Damage (bVisorDamage=1, damaged 60 / cracked 40 %). CdmCrack
  now UnlessMod=Helmet Overlay.esm, like the corners.

# 2026-12-06 C.O.N.D.O.M. 0.5: own scripts - sounds + Helmet Overlay visor damage hand-over (no plugin file)
- condom/NVSE/plugins/scripts/ln_FORESKIN_CONDOM.txt -> CONDOM\Boot.gek after 5 s (retries like S.A.C.K.), needs
  FORESKIN 1.4.0 (checks FORESKIN\StateTick.gek compiles), reads addon.ini [Condom] Sounds=1/0,
  VisorCracks=Condom/HelmetOverlay, starts CONDOM\Tick.gek every frame (no menu).
- Sounds (tools/condom/make_snd.py, synthesised): boot.wav (StPAAge 0.2..2, once per wearing), shutdown.wav (right
  after the armour comes off, StPAOffAge < 0.5), beep.wav (armour < 25 %, every 1.5 s), kill.wav (EnemyKillAge < 0.3,
  once per kill). Played with FORESKIN's LibPlayWav (sound\fx\CONDOM\*.wav).
- Helmet Overlay: its Visor Damage switch is the global HOGlobVisorDamage (Helmet Overlay.esm 000824; its MCM sets it,
  its ln_ script sets it from "Helmet Overlay MCM.ini" at every load). Every 30 frames: in power armour remember the
  value once (*CDMHOv) and keep it at 0 (JIP GetGlobalVariable / SetGlobalVariable on GetFormFromMod); out of it,
  put the remembered value back. VisorCracks=HelmetOverlay: no hand-over, CdmCrack's _so set to 0 at boot.
  Helmet Overlay has its own breathing sounds only (sound\fx\Helmet Overlay\breath) - no clash.
- The user's 10:56 editor drag of CdmBoot1 (+810, +28) was overwritten by a deploy on 11:50; user: it was a mis-drag.
- 2026-12-06 12:10 WORKS in game (user: "that work").

# 2026-12-06 C.O.N.D.O.M. 0.6: power armour model + faction theme, model-specific boot
- Core DxSuit: PAModel (0 other, 1 T-45, 2 T-51, 3 Enclave/Remnants, 4 NCR) and PAFaction (0, 1 Brotherhood, 2 Enclave/
  Remnants, 3 NCR) from GetEditorID of the body armour (substrings T45, T51, Enclave, Remnants, NCR, Brotherhood),
  worked out only when the armour form changes (temp AuxVar *HSFPAForm), logged "data: body armour [..] - model faction".
  Other mods' power armour -> 0 / 0. Channels.xml: Var0..Var7 = free channels FORESKIN never writes (for addon
  scripts; CONDOM uses Var0).
- CONDOM [Condom] Theme=Faction|Hud (repo default for now: Faction, the user to decide); Tick writes Var0 =
  PAFaction / 3 (Hud: 0). Every plain Color=HUD became "HUD > @PaBos > @PaEnclave > @PaNcr by Var0" (palette PaBos
  70,255,140 / PaEnclave 235,50,40 / PaNcr 255,182,66). Bars (Fill has no blend), HUD,<alpha> colours and the limb
  blends stay in the HUD colour.
- Boot by model: CdmFlickT45 (black drops at 0.45-0.55 s and 0.70-0.76 s, PAModel 1); Remnants (3): every boot time
  * 0.5. Log 12:4x: T-51b model 2, T-45d model 1, Remnants model 3 faction 2 (channel works; looks not reported).
- Camera shake: FNV scripts have none (FO4 camerashake / rampRumble missing, only SetRumble) - the HUD shakes instead (next).

# 2026-12-06 C.O.N.D.O.M. 0.7: boot check rewrite, hydraulic shake, shutdown dip + dim
- Boot lines (times * (1 - 0.5 * (PAModel == 3))): firmware by model at 0.5 s (T-45d BIOS v1.3 / T-51b BIOS v2.1 /
  ENCLAVE APA FIRMWARE v4.2 / C.O.N.D.O.M. BIOS for others), SEAL 0.8, HYDRAULICS PRESSURIZING blinking 1.0-1.4 then OK,
  RAD-SCRUBBER 1.65, OPTICS / NAV 1.85, DEFENSE OK / WARN 2.05; panel + no-training line from 2.3 s.
- Shake "when the hydraulics lock": title + boot lines get ((StPAAge > 1.4r) & (StPAAge < 1.75r)) * (Flicker - 1.5) * 8 in
  X and * ((Flicker == 1) - (Flicker == 3)) * 6 in Y (before the place number, so drags still move the place).
- Shutdown: CdmCollapse Y = StPAOffAge * 120 (the picture sinks while it collapses); CdmDim black 150 from 0.3-0.45 s,
  FadeOut 0.7. UNTESTED in game.

# 2026-12-06 C.O.N.D.O.M. 0.8: boot splash with the suit's emblem + POST log typed by the script
- User brought ideas (another chat): emblem + lots of POST text + per-faction text. Built: splash 0.12-0.75 s (r):
  CdmLogoBig<k> (Var1 == k) 320 px centre + CdmSplashSub (title, written by the script); then CdmLogoSmall<k> 96 px top
  right until 5 s; CdmLine1..8 top left typed out (the old CdmBoot* lines are gone).
- Emblems: 0 logo_condom.dds (our own design, tools/condom/make_logo.py), 1 Brotherhood and 3 NCR = the GAME's
  reputation pictures by game: path (Interface/Icons/PipboyImages/Reputations/reputations_brotherhood_of_steel / _ncr -
  nothing shipped). FNV has no Enclave picture (checked the texture BSAs): [BootEnclave] Logo=0 until the user's picture.
- Script: Post.gek once per wearing (Tick: StPAAge < 3.5 and *CDMPost 0) picks [BootBoS|BootEnclave|BootNCR|BootWestTek
  (other T-45/T-51)|BootOther] by PAFaction / PAModel, sets Var1 = Logo=, writes Title into CdmSplashSub's T/S strings,
  fills tokens {TRAIN} {CND} {HP} (Rep.gek: slice replace, start / end handled apart), keeps lines in temp AuxVar string
  array *CDMLn, empties the line tiles. Type.gek every frame until 3.5 s: line k starts (0.75 + 0.16k) * r s, 70
  letters/s, "_" cursor while typing, writes HSF_CdmLine<n>/T/string and /S/string only when the count changes.
  = the typewriter for the boot log, done in the addon (TextTick unchanged).
- 13:07 user: no log shown. nvse.log: "Failed to precompile ... CONDOM\\Post.gek" (then "Call failed! Script is NULL" every
  frame from Tick). Cause (most likely): { } braces inside string literals / comments - the xNVSE precompiler reads
  them. Tokens are now _TRAIN_ _CND_ _HP_ (no { } % in a .gek string). Add to the .gek rules.
- 13:21 the user's emblems (his Gemini pictures, ~/FNV/img, white on black 2048 px) -> tools/condom/make_logos.py ->
  logo_<n>.dds 512 px (alpha = brightness - 40, JPEG noise cut): 0 ours, 1 Brotherhood, 2 Enclave, 3 NCR salvaged
  (no power - the joke one), 4 West-Tek, 5 U.S. Army, 6 gear and sword, 7 NCR heavy division. The 6 per-emblem widgets
  became two flip-books CdmLogoBig / CdmLogoSmall (Texture=logo_#.dds, Frames=8, Frame=Var1) - 4 widget slots back.
  Game reputation pictures no longer used. Blocks: Enclave 2, BoS 1, NCR 3, WestTek 4 (other T-51), new BootArmy 5
  (other T-45, "REMEMBER ANCHORAGE."), Other 0. UNTESTED in game.

# 2026-12-06 NCR salvaged gag + Scorched Sierra
- Checked the esms: NCR Salvaged Power Armor (FalloutNV 13316A) has no power-armour flag (so CONDOM's HUD never
  boots in it); Scorched Sierra Power Armor (LonesomeRoad 00C717, NVDLC04ArmorPowerNCRScorched) has it. DxSuit: NCR +
  IsPowerArmor -> PAModel 5 (faction 3), NCR without -> 4.
- User brought two ideas for the salvaged suit (lore: servos stripped, no power): sound only, or a short dying flicker.
  Built the flicker: CONDOM Tick writes Var2 = seconds since PAModel became 4 (999 when not worn), plays
  no_power.wav (crackling buzz + clunk, make_snd.py) once; CdmNoPowerDim (black 200, Flicker < 3), CdmNoPowerLogo
  (logo_3 NCR salvaged, Flicker 0), CdmNoPowerText "NO POWER / SERVOS STRIPPED" (red) for 0.55 s - not gated by
  StIsInPowerArmor. Scorched Sierra boots with [BootNCRSierra] (Logo 7 NCR heavy division). UNTESTED in game.
- 13:44 the user renamed his emblem pictures (~/FNV/img: common, Bos, E, Ncrs, West-Tek, Us, Outcast, Ncr) and made new
  common (Powered Armor System - Standard OS), West-Tek (Defense Systems) and Outcasts (Directive: Recovery) badges -
  all eight now his, round badges. make_logos.py maps them by name. PAFaction 4 = Outcasts -> [BootOutcast] Logo 6,
  red theme like the Enclave (Tick maps 4 -> 2 for Var0).
- Read every power armour EditorID in the TTW esms: TTW's T-45s without T45 in the name (ArmorPowerOutcast,
  MS10LindensOutcastPowerArmor, ArmorPowerLyons, ArmorPowerArmy, DLCPittArmorPowerAshur, DLC01UniqueArmorPowerTribal),
  FollowersOutfitCross = Brotherhood T-51b, Tesla suits = Enclave Tesla. DxSuit's rules cover them now (Lyons / Cross =
  Brotherhood). UNTESTED in game.
- 13:50 still "Failed to precompile CONDOM\\Post.gek" after the brace fix (nvse.log newer than the deploy), so braces
  were not (or not the only) cause. Changed: `If iHSFAt > -1` -> `>= 0` (negative literal in a plain If - the
  no-negative-literal rule), `SetUIString path ""` -> a string_var, Ref rHSFRep -> rHSFRepFn (next to sHSFRep).
  The real compile message is not in nvse.log; if it still fails, find it in the console (CompileScript there).
- 14:01 Post.gek precompiles now (the negative literal in `If x > -1` was the cause - add to the rules). Log:
  "condom: boot log [BootWestTek] / [BootArmy]".
- 14:03 user: POST text typed in the MIDDLE first, then the emblem with a quote; gave the generic template
  (GENERIC POWERED ARMOR // UNIFIED INTERFACE ...) -> BootOther. Now: CdmLine1..10 centre block (Align Left, X -290,
  rows of 30 px from -160), typed (0.45 + 0.17k) * r s at 80/s, shown to 2.9 s; CdmLogoBig + CdmSplashSub (Quote=)
  3.0-4.3 s; small emblem top right 4.4-9 s; panel / no-training line from 4.2 s. Every block: Logo, Quote,
  Line1-2 header, Line3 a rule, Line4-8 five checks, Line9 notice, Line10 sign-off. UNTESTED in game.
- 14:07 the user's POST texts (from another chat) for BoS (Mojave chapter, SCRIBE-OS), Outcasts (Outpost Independence,
  CITADEL LINK SEVERED), T-45d (MIL-SPEC BIOS, 64KB RAM, NOISY fan), T-51b (AEGIS-OS, TX-28 60,000W), Scorched Sierra
  (OSI firmware, SCORCHED / heat sensors), Enclave (POSEIDON-OS) - all in the 12-line block format (rule, 2 headers,
  rule, 6 checks, 2 closing lines). & became / (an & in a HUD string is read as an XML entity). 12 line widgets
  (rows of 30 px from -210, X -300), typing (0.4 + 0.12k) * r s at 90/s, T-45 at 80/s holding still on Flicker 1 and 2
  (stalls). Lines to 3.2 s, emblem + quote 3.3-4.6 s, small emblem 4.7-9, panel 4.5. UNTESTED in game.
- User's colour ideas per suit (BoS cold white / amber / steel blue, T-45 amber, T-51 terminal green, Sierra burnt
  orange) - the theme is by faction only (Var0, 4 stops); per-model colours would need more stops - not done.
- 14:16 user: make the log scroll. Type.gek eases Var3 (0.25 a frame) towards the line being typed; CdmLine<i> Y =
  shake - Var3 * 30 + (i-1) * 30, so the typed line stays in the middle and the earlier ones move up. Post.gek resets
  Var3. CONDOM uses Var0 (theme), Var1 (emblem), Var2 (salvaged timer), Var3 (scroll). UNTESTED in game.
- 14:20 user: the emblem and quote must scroll up WITH the log (shared Var3), no fade-and-switch. CdmLogoBig Y =
  0 - Var3 * 30 + 530, CdmSplashSub + 720 (shown from Var3 > 11.2, FadeIn 0.2); 0.35 s after the last line is typed
  (*CDMDoneT) Type.gek eases Var3 (0.15 a frame) to 19.67 = emblem centre at -60, quote at 130; CdmLine<i> hides once
  (i-1)*30 - Var3*30 < -420. All out at 4.6 s (r), HUD 4.5. UNTESTED in game.

- 2026-12-06 06:30 user: "slower, the icon just bump in" -> emblem base +1240 / quote +1430 (off-screen), shown from 0.3 s without FadeIn, steady 15 rows/s (450 px/s) scroll to Var3 43.33 with the last 2 rows eased; boot lines/emblem to 6 r, small emblem 6.1 r, HUD 5.8 r.
- 2026-12-06 06:36 user: "Enclave one disappear before reach the mid" - the 6 r gates were halved for Remnants but the typing/scroll speed is not. Fix: Var4 = seconds since the emblem settled (Type.gek, *CDMSetT), reset by Post / on leaving PA; emblem+lines hide at Var4 1.2 r, HUD at Var4 1 r (fallback StPAAge 15), small emblem Var4 1.3 r..4.3; Tick runs Type until Var4 5 or age 15.
- 2026-12-06 06:51 user: "target sys ... apply on all enemy, and when kill it the frame stay with their dead body" -> core Widget=Brackets (one widget, up to 8 boxes: 4 corners, HP bar, distance, dead word; # in colours = box number; DeadColor second corner set) fed by data part DxMarks.gek (Mk<i>On/X/Y/W/H/HP/Dist/Age/Aim + Mk<i>Ds, MkCount): compass-hostile actors + crosshair enemy, box from head/feet bones projected, corpse kept 60 s / 150 m. CONDOM [CdmTargets] replaces CdmBrTL..Dist (6 widgets -> 1), corpses red KIA 30 s. Untested.
- 2026-12-06 06:59 user: "not working" - widget built (CONDOM 62 widgets), DxMarks started, no script errors. Fix 1: the box rects T<i> had no <locus>1</locus>, so the corners sat at -hw/-hh of the frame (off screen). Mk<i>Ds default "-" (a 0 made it a number trait). Test log "marks: ..." every 3 s while something is marked.
- 2026-12-06 07:05 user: Brackets "ok, it work" (after the locus fix).
- 2026-12-06 07:17 user: Brackets + corpse boxes work (screenshots). "all" of: distance only for aim + nearest (TextFor=Focus, MkNear), beyond 30 m dimmed to 40% without distance (FarDist/FarAlpha, alpha x box trait _fa), corpse boxes fade over the last 3 s (DeadFade), aimed box corners x1.4 + 8 px (AimScale/AimPad). Test log removed. Untested.
- 2026-12-06 07:34 user sent a sound table (latch, CRT on, text blip, servo pressurize, ready/warn, power down, vent hiss). Done as [Condom] Snd* keys (paths under sound\, vanilla BSA files referenced, not shipped): latch ui_pipboy_clampon, CRT our boot.wav (beeps taken out, whine added), blip ui_hacking_charscroll per log line (Type.gek), servo npc_robot_sentrybot_getup when the emblem settles (Var4 > 0), ready.wav / warn.wav (armour < 25% or limb crippled) at Var4 1 r, off npc_robot_robobrain_shutdown, vent npc_mrhouse_vent_01 0.7 s later. NCR salvaged: latch only. Untested - vanilla picks chosen by file name, not heard.
- 2026-12-06 07:37 user: "mod stop working" - nvse.log: Failed to precompile CONDOM\Tick.gek. Suspect the bit operators ((iHSFB & 1) == 0, iHSFB | 1): replaced by a step counter (*CDMBoot = last step 1..4).
- 2026-12-06 07:49 Tick fix works (log: condom boot log lines again). User sent 4 own sfx (~/FNV/sound: sci-fi on, CRT monitor, exoskeleton hydraulic, system off; 48 kHz stereo) -> tools/condom/prep_snd.py trims / fades / levels them to latch.wav (2.5 s, main hit at 1.3 s), crt.wav (4.6 s hum, peak 0.45), servo.wav (3.35 s), off.wav (3.6 s, own tail - SndVent emptied). Untested.
- 2026-12-06 07:59 user: latch too late, off.wav fine -> latch.wav now starts at the main hit (1.21 s of the source, 1.3 s long).
- 2026-12-06 08:02 user: latch not heard after the trim (no new "sound made" line - the clone of latch.wav was made before the file was swapped; the game may keep the old file loaded). Latch now at 0.1 s (not on the menu-close frame) + log line "condom: boot sounds start (latch)". Asked for a game restart.
- 2026-12-06 08:08 user: latch still not heard after a restart although the log shows it played (new file loaded) - drowned near the start (the old file with its hit at 1.3 s was heard). [Condom] LatchAt=0.6 (latch time), CRT waits for the latch.
- 2026-12-06 08:14 user: still nothing at 0.6 s - "turn it up, so loud I cannot miss it": latch.wav soft-clipped to rms 0.38 (test: is it played at all).
- 2026-12-06 08:23 user: loud latch "ok, good enough" - heard. Keep LatchAt=0.6 + soft-clipped latch.wav.
- 2026-12-06 08:35 user: all three layout ideas as options (and: he did NOT choose the bottom-centre compass himself - it was in the v1 list). Core: IfSetting=<Section>:<Key>=<v1>,<v2> on widgets and state sections (IfSet.gek; not built / not used otherwise), state section names may end in #<word>. CONDOM [Condom] Layout=Panels (default: left panel bottom-left - figure, BODY/HELM, DT/RAD, HP row - and a new right panel bottom-right - ammo big, AP, LOAD, servo -, both 210 up over the skin bottom row; thin corner brackets with Helmet Overlay), Wings (same panels at the compass, state #Wings), Visor (compass top, header OS tag + RAD with lines, long HP/AP bars at the bottom, big ammo, figure box bottom-left; skin Posture/WeaponIcon/WeaponCnd hidden, HcNeeds to top-left). Title = OS= tag per boot block (Post.gek). Crosshair ammo count removed; skin PlayerDT/ArmorCnd/HelmetCnd/Ammo hidden in PA. Untested; Skin Guide for IfSetting / #word still to write.
- 2026-12-06 09:06 user (Visor screenshot): wants an own compass instead of moving the skin one, and the other HUD off. Seen: panel children did not follow the moved panel (state for parents - known gap) and a state X ADDS to a formula X (x doubled). Core: Frame gives every top widget _sdx/_sdy (the move a state makes against its build anchor/pivot) and a child adds its parent tile _sdx/_sdy by name (src="HSF_<parent>"); Compass registers several compasses (_mk |A|B), MarkerTick fills the first shown; CompassStrip allowed in addons. CONDOM: own CompassStrip (bottom centre / top for Visor, vanilla markers), skin Compass/Posture/HcNeeds/SneakGauge/Sneak/WeaponIcon/WeaponCnd/EnemyName hidden in PA, needs row (H2O FOOD SLEEP) in the left panel, Player Limb HUD _enabled 0 in PA (HideLimbHud, Var6), panel state numbers corrected for add-to-formula. User had Layout=Visor in the dev copy - kept there. Untested.
- 2026-12-06 09:17 user: editor needs QoL (Show all piles up CONDOM full-screen layers). Picked: group the list, show per group, skip full-screen layers. Editor (main.cpp, DLL f9bac659fc4178ea, built in the cloud with setup_toolchain.sh): widget list folds per file (skin / each addon) with counts + a find box; "Show all of: everything / the skin / addon X / the selected widget (with parents and children)" pushes every widget _pv. Frame.gek: _pv trait (Preview=0 bakes 0) multiplied into Show all. CONDOM: Preview=0 on 32 full-screen / boot / flash widgets. Skin Guide: IfMod/UnlessMod, IfSetting, Preview. Untested.
- 2026-12-06 09:53 user: "need to display only one addon or the hud" - the scope only limited Show all, widgets shown by their own conditions stayed. Now _pv gates the whole widget while the editor is open (x (1 - SysIsEditing x (1 - _pv))); the scope drop-down works with Show all off too (then Preview=0 widgets follow their own conditions). DLL f5ecb9432123d3aa.
- 2026-12-06 10:01 user: hidden widgets could still be hovered / grabbed on the HUD (old issue). EditTick: the hover pick skips tiles with visible 0.
- 2026-12-06 10:14 user: "unmovable after first move, and the save did not get saved". Cause: the editor listed every ini section with Widget=, the HUD gives slots only to built ones - IfMod / UnlessMod / IfSetting skips shifted every later index (CONDOM: 8 visor corners skipped with Helmet Overlay, now the layout sections too). A drag picked slot n, the editor saved section n of its own list (another widget) and the live push rewrote HSFEd/_w names. Fix: editor BuildList orders the list by HSFEd/_w slots and leaves unbuilt sections out (DLL 11d38dc0e62ba2aa). The misdirected saves in the CONDOM dev ini reverted (copy in the bak). Likely also the cause of the old CdmBoot1 "mis-drag".
- 2026-12-06 10:24 user: boxes with no enemy around (Visor screenshot, one at 1 m). GetEnemyHealthTarget keeps the last target long after; it was taken as "the one under the crosshair" and so never dropped as non-hostile. Now only while HUDMainMenu/EnemyHealth/meter/visible (as EnemyB.gek).
- 2026-12-06 10:26 user: Helmet Overlay cracks still on in PA. Its plugin works the visor out when headgear goes on - the global switch does not clear cracks already drawn. Tick: in PA (VisorCracks=Condom) HelmetOverlay/Helmet|Glasses|Other/_Visor kept 0.
- 2026-12-06 10:30 user picked bar style 3 (slanted chevrons) + style 5 (hazard hatch) for LOAD overload. HP/AP bars (panels 12 pips 8x10, Visor 38 pips 18x12, Visor AP reversed + mirrored) = Pips with chev_r/chev_l.dds over a dim track Pips (Value=1, HUD,40); HP low red. CdmLoadHatch / CdmVLoadHatch: marching red stripes (hatch_#.dds 4 frames, Frame=Flicker) while LoadRatio > 1. tools/condom/make_tex4.py. The user editor moves (panel labels, Visor tag/rad/labels/ammo) merged into the repo ini. Untested.
- 2026-12-06 10:41 user forwarded a Pip-Boy-style frame idea (thin 1-2 px lines 40-60% alpha in the theme colour, title breaking the top line, a line under the numbers, open corners or closed; 1 px red box + [ ] round the overload stripes). Done with pictures (1 widget per panel): frame_l/frame_r open/closed.dds over the panels ([Condom] Frame=Open default), CdmHead / CdmRHead centred at 150 in the gap; loadbox(v).dds round the stripes. IfSetting takes several conditions with & (IfSet.gek). Glow left out. User moves (CdmDt, CdmVTag) merged. Untested.
- 2026-12-06 10:54 user cracks: getcrack/1..3.jpeg (white on black, 2752x1536, top-right / bottom-left / top-left + bottom-right). tools/condom/make_cracks.py -> crack_l1..3.dds (brightness = alpha, 2048x1144 DXT5); CdmCrack / CdmCrack2 / CdmCrack3 stacked at HelmetCndRatio < 0.75 / 0.5 / 0.25 (Boot hides all three for VisorCracks=HelmetOverlay). Count check: Panels layout without Helmet Overlay = 89 CONDOM + 78 EFT + 1 SACK = 168 > 160 -> widget slots raised to 256 (Loader/Addon/Frame, Fade160..255, editor kMaxWidgets). Untested.
- 2026-12-06 11:04 user: add the glow. *_glow.dds (blurred frame / box masks, 16 px / 12 px padding) under the lines: CdmGlowOpen/Closed, CdmGlowROpen/Closed (theme colour, alpha 60), CdmLoadGlow / CdmVLoadGlow (red, alpha 80). [Condom] Glow=1. User CdmVServo Y -105.25 merged. Untested.
- 2026-12-06 11:15 user: glow looks good, do it for the rest (picked bars, Visor header lines, target boxes, corner brackets); in PA hide B42 Inspect text too - only limb figure and helmet cracks overlays. Glow: Pips glow under HP/AP (chev_*_glow.dds, pip/0.57, negative Gap keeps the pitch, tracks to depth 3), line_glow under CdmVLine L/R, bracket_*_glow under the corner L brackets, Brackets widget GlowTL..BR + GlowScale + GlowColor (a glow image under each living corner, centred, aim-scaled). HideModHud=1: every HSFFgn slot _hd=1 in PA (Var7 held), back to the skin [Foreign.*] Hide= after. tools/condom/make_tex6.py. Untested.
- 2026-12-06 11:25 user: "faction color should affect all pa hud?" - many widgets were plain HUD (bars, conditional colours "A if COND else HUD" cannot take a "by" blend, compass). Core: colour word Tint / Tint,alpha = channels TintR/G/B (Color.gek, live like HUD, also inside if/else). CONDOM: Tick writes Tint = palette PaBos / PaEnclave / PaNcr by faction (Outcast red) or the HUD colour; every colour key HUD / the Var0 blend -> Tint (99 lines; warnings stay @Danger). User moves (Body/Helm bars, HelmN) merged. Untested.
- 2026-12-06 11:39 user: with the faction colour, show limb HP by fill, not colour. tools/condom/make_limb_fill.py: limb_<part>_0..10.dds - each part fills from the bottom of its own box to n/10, the rest at 28% alpha; CdmLimb* Frames=11 Frame=Limb<part> * 10, Color=@Danger if Limb<part> < 0.01 else Tint. Untested.
- 2026-12-06 Icon Fill= : live fill by UI clipping (dim Base + FC clip box with the full picture). CONDOM limbs use it, FillBox per part from the alpha bbox. Untested.
- 2026-12-06 Fill fix: FC needs <clipwindow>1</clipwindow> (clips alone did nothing - user: box height 103.6 right, picture unclipped). Crippled limb blinks (Enclave Tint is red).
- 2026-12-06 logo_5: real US Army mark replaced by Fallout's fictional Department of the Army seal (user's black line art on white, inverted to white alpha). Nexus: no real military insignia left in the boot emblems; credit Bethesda (FO4/FO76 design).
- 2026-12-06 Palette: Enclave cold blue, Outcasts red in their own slot 4 (PaOutcast, default 235,50,40 when missing). Default Theme=Faction (user).
- 2026-12-08 Right panel ammo block -> 'Plaintext' ORDNANCE box (user's design): text-mode frame, Fixedsys (font 5), clip right-aligned / reserve, weapon CND blocks over a dither. AP keeps chevrons (user). New text channel AmmoNameUp. Untested.
- 2026-12-08 Visor: CdmVAmmo -> ORDNANCE box (CdmVOrd rect, same pieces).
- 2026-12-08 Visor ORDNANCE box widened to 340 (user: header touched the frame).
- 2026-12-08 ORDNANCE header overflow fix: name split at the bracket, base max 16 (header size 14, panel says ORD //), variant as a [TAB] on the frame top line. Untested.
- 2026-12-08 User: the Plaintext picture was only a text demo - ordnance now in the panels' own style (font 1, title in the frame gap, CND chevrons + {WpnCnd}%). ordbox*/dither* textures + make_tex7.py now unused (remove before packaging).
- 2026-12-08 Text Rule=/RuleWidth/RuleFrom/RuleGap/RuleSize/RuleY/RuleTexture: frame title line whose gap follows the text width (sibling(T) width + SysStkN nudge as Plate). CONDOM ordnance titles use it; frames *_nt have no top line. Untested.
- 2026-12-08 Font 1 size 16 is ~14 px a letter: ORDNANCE // + 16 letters filled the 340 box (rule 0 wide), counts overlapped the title. Now ORD // size 14, counts lower, Visor box 116 high.
- 2026-12-08 User review of the ordnance block -> redesign (see DEPLOYED). Text Rule= did not cut the line in game (T width read as 0?) - code stays in Text.gek, taken out of the Guide until checked; _nt frames unused.
- 2026-12-08 tools/condom/preview_panel.py: offline render of a CONDOM panel (font 1 from the preview bake, addon textures) - checked the ordnance layout with it before deploying.
- 2026-12-08 preview_panel.py: use the MO2 selected profile's fonts (bake without --profile); calibrated vs an in-game shot: the game draws a text 5 + 0.4 x Size px higher than the font's line box. Bars matched exactly.
- 2026-12-08 A child widget does not take its parent's formula X / Y (only state moves via _sdx): CdmVOrd children now carry ViewSway themselves (user: text and frame did not move with the box).
- 2026-12-08 Scan lines inside the panels only (user). Visor: DT row without RAD (RAD under the compass).
- 2026-12-08 Measured in game (tile units): CdmPanel y 564 h 326.67 (bottom 104 px over the screen bottom), CdmVOrd y 794.67 h 112 (80). Left panel moved to 80.
- 2026-12-08 Limb figure: block style like the FO4 power armour readout (user), drawn by tools/condom/make_limb_blocks.py; the Gemini figure is in the bak. preview_panel.py draws Icon Fill= too.
- 2026-12-08 Reverted the block limb figure: the user wanted a Gemini prompt, not a drawn figure. make_limb_blocks.py stays as a tool only.
- 2026-12-08 Block limb figure re-applied on the user's go (Gemini results were too detailed, then too bare).
- 2026-12-08 Block limb figure reverted again: change the figure only when the user says so.
- 2026-12-08 Release prep: block limb figure from the user's picture (source HSF_dev_attic/limb_pa_blocks_src.png); addon.ini = Visor only (user: pack only the look in use), Version=1.0. Visor build set checked identical before / after (16 setting combos).
- 2026-12-08 Packaged FORESKIN 1.4.0 + C.O.N.D.O.M. 1.0 into HSF_dev_attic/release/1.4.0 (package.py: condom added, EXCLUDE list for unused work pictures). Not uploaded.
- 22:46 user: S.A.C.K. 1.0.1 uploaded to Nexus. Dev mods FORESKIN + EFT synced to the 1.3.1 release files (22:43), game runs fine.
- 2026-12-06 20:17 IN GAME (user): S.A.C.K. 1.0.2 mouse buttons hidden in mouse mode (DisableKey 256/257) - clicks on items work, no shot, left / right buttons back after mouse mode.


# 2026-12-07 chat/perf2: WP0 Bench v2 (built, untested)
- Plan: docs/PERF_PLAN.md (planning chat). Base main fe3fa2d. Nothing deployed yet.
- DataStart.gek writes `_HSF+SysParts` = "|" + every data part it really started (<name> or <name>Alt; "-" when none).
  Channels.xml declares it after SysReread (string trait, starts "-": a trait empty in the XML is a number). Bench.gek
  builds its list as Data + SysParts (fallback: main's 14 names) + its literal ticks (StockTick .. DxHud), then adds
  StateTick when HSF_Root/HSFSt exists (chat/condom), the foreign tick named in HSFFgn/_tk when HSFFgn/_n > 0, OverlayTick
  in overlay mode, SACK\Tick.gek when HSF_Root/SACK exists, CONDOM\Tick.gek when HSFEd/_al lists CONDOM. A name
  "@<script>" is compiled as it is. Groups: e every frame, i with an interval (TextTick / MarkerTick / DxHud), a add-on.
- Bench state of its own: tile HSF_Root/HSFBench, injected by Bench.gek when missing (no Loader change): _se _si _sa sums,
  _ab _at _af _al _a0.._a3 _hid (A/B), _fz (fan-out, nobody reads it).
- Steps: 0 wait 3 s, 1 average frame, 2 empty call + BenchPath, 3.. one part a frame, 80 BenchMarkers + BenchLog,
  81 BenchFan, 82 BenchDraw (several frames), 83 totals ("bench: sums a frame - every-frame parts / with an interval /
  add-ons" + the old total line and message), 99 done.
- BenchMarkers: 30 ms loops (us a call, loop included) of: active objectives + teleport links, GetCompassTargets, doors
  (28 2 0 2100 90), statics (32 5 0 20000 90) with how many are IsMapMarker, the same with base form MapMarker (count
  should equal), the worldspace persistent cell (32 0 1 0 0 MapMarker, exterior only), CompileScript MarkerSlot.gek,
  and one MarkerSlot call on slot 0 with slot 0's own values (fresh Ar_Construct per call, timed alone too), slot 0 and
  D0 put back after.
- BenchLog: 20 lines to Config/FORESKIN/bench_scratch.txt in mode 0, and 20 appended to FORESKIN.log (marked "ignore").
- BenchFan: SetUIFloat for 30 ms with two values in turn vs one value, on HSFBench/_fz (nobody reads), PlayerHeading,
  HPRatio, AmmoClip; "the readers cost" = (changing - unchanged) - the same for _fz. Value put back after.
- BenchDraw: A B A B, 3 s each after 10 warm-up frames, B = HSF_Skin/visible 0 (a plain 1 in the XML, nothing else writes
  it). Stops (and shows HSF_Skin) on a frame over 250 ms (menu / load); Bench.gek shows it again when the step is left any
  other way (load, Ctrl + key) or the editor opens. Under 0.3 ms difference = "not measurable".
- One-off timings, logged "bench: one-off ..." only when over 2 ms and HSFReg/_bon is 1: DxWpnIcon weapon change, DxTarget /
  DxPrompt new target (from the change to the end of the call), Gen in all (Loader), Loader in all on later loads (the
  first build already logs its ms), S.A.C.K. open -> "first frame of the grid ran through" (AuxVar *SACKBt; if the
  open and that line fall in different frames, the frames between are included).
- Deploy note: the dev mods run chat/condom's DataStart / Loader / Channels.xml; the WP0 change applies there apart from
  one DataStart hunk whose context is condom's Ar_List line (applied by hand in the stage, checked line by line).

## 2026-12-07 20:2x WP0 bench results (user, EFT skin 78 widgets + CONDOM addon 80 + SACK, ~50-55 fps; all Bench*.gek compiled)
ms a frame (the bench's quiet path; runs 1-5 outside / Megaton, 6-7 interior "Vacant House" with S.A.C.K.):

| | 1 Megaton | 2 wasteland | 3 combat | 4 after combat | 5 sneaking | 6 SACK | 7 SACK opens |
|---|---|---|---|---|---|---|---|
| average frame | 18.25 | 20.13 | 23.50 | 19.60 | 18.89 | 18.38 | 18.40 |
| **FORESKIN in all** | **1.244 (6.8%)** | **1.484 (7.4%)** | **2.473 (10.5%)** | **2.212 (11.3%)** | **1.495 (7.9%)** | 1.468 | 1.476 |
| every-frame / interval / add-ons | .991/.150/.103 | 1.077/.353/.053 | 2.149/.271/.053 | 1.841/.318/.053 | 1.220/.223/.052 | 1.184/.092/.193 | 1.187/.093/.196 |
| Data | 0.366 | 0.373 | 0.470 | 0.334 | 0.457 | 0.461 | 0.405 |
| DxMarks (condom) | 0.056 | 0.109 | **0.990** | **0.901** | 0.112 | 0.099 | 0.122 |
| MarkerTick (a call /10) | 0.103 (1.03) | 0.306 (3.06) | 0.222 | 0.270 | 0.175 | 0.043 | 0.044 |
| FadeTick / ChangeTick | .082/.064 | .082/.064 | .085/.064 | .085/.064 | .086/.070 | .081/.065 | .089/.068 |
| StockTick / DxTarget | .050/.052 | .055/.052 | .069/.054 | .056/.054 | .058/.053 | .070/.054 | .077/.054 |
| SACK\Tick (string id +5400 in the loop) | 0.036 | 0.037 | 0.037 | 0.037 | 0.036 | 0.176 | 0.180 |
| condom DxSuit/DxBody/DxView/CONDOM Tick | ~.11-.13 together | | | | | | |
| drawing A/B (shown - hidden) | 0.36 | 0.57 | -1.10 (noise) | 0.17 n.m. | 0.00 n.m. | -0.13 n.m. | 1.58 (containers opened during it) |

Other parts small and stable: DxWeapon .023, DxArmor .027, DxNeeds .029, DxClock .015-.025, DxPrompt .015-.020, DxSneak .009
(.046 sneaking), HoldTick .023, TextTick (zGen) .047, EnemyB .014 (.072 combat), StateTick .008, zGenForeign .009,
DxFloat / DxPosture / DxAmmo / DxDT / DxBreath / DxExplosive / Preview / Hotkey / EditTick .006-.011, DxHud .0005.

MarkerTick by section (us a call): statics scan 115 (Megaton, 345 refs) / **425-470 (wasteland, 900-1700 refs)**; the same with
base form `MapMarker` **52-62 with exactly the same marker count every run (7/7, 6/6, 4/4, 1/1, 0/0)** - WP2 step A filter
confirmed. Worldspace persistent cell (32 0 1 0 0 MapMarker) returned **0 refs** outdoors (TTW Capital Wasteland) - that
form does not work here (2026-12-25: it was the angle 0, see there; with 180 it gives all places). GetCompassTargets 6 -> 29-53, doors 7 -> 49-63. CompileScript MarkerSlot 1.6.
**One MarkerSlot call 224 (run 1) - 287 us** (same values every call: SetUIString filename / distance string each time).
Empty Ar_Construct **0.9 us in run 1, 46-50 us in every later run, also out of combat and indoors**: the slow
string/array state of NOTES 2026-12-02 is now there most of the time (cause still unknown; SACK\Tick leaves ~2 string
vars a call to the end of the frame, +5400 ids in a 100 ms loop - one candidate).

One log line: **0.35-0.80 ms** (scratch file in mode 0 costs the same as appending to the 3.7 MB FORESKIN.log: it is
the open / close, not the size). Fan-out a change: PlayerHeading 65-79 us, HPRatio 94-129 us, AmmoClip 4.4-5.2 us,
unread trait 0.05 us (writes of an unchanged value 1.5 us). One-offs: Gen 400 ms (first load), S.A.C.K. open -> first
grid frame 3-8 ms (6 opens), Loader later loads / DxWpnIcon / DxTarget / DxPrompt never over 2 ms.

**Why Data went 0.086 -> 0.37-0.47 (Data.gek unchanged since 12-02):** it writes HPRecent / APRecent / AmmoRecent /
RadRecent (time since the value changed) on every frame, and VisXml.gek puts all four into the visibility expression
of EVERY widget: Generated/skin.xml has 159 readers of each (78 EFT + 80 CONDOM + 1). Each term is
`Recent < _xf` (ShowFor seconds: 221 widgets have 3, 3 have 1). Once Recent is past the largest _xf, a new value
changes nothing, but the game recomputes 4 x 159 expressions every frame. Fix (new WP, cheapest and biggest): stop
writing a Recent channel once it is past the largest ShowFor (cap it, write the cap once).

What is expensive, in order: (1) the four Recent channels (~0.3 ms every frame, grows with every widget); (2) DxMarks
in and after combat (~0.9-1.0 ms, condom); (3) MarkerTick outdoors 2-3 ms a call (statics scan + MarkerSlot);
(4) log lines while playing (0.35-0.8 ms each - S.A.C.K. writes ~10 a container open); (5) the slow string/array
state (x50 on every new string / array); (6) Fade / Change ticks doubled with the widget count (0.08 / 0.065).
Drawing is at most ~0.5 ms and mostly not measurable. Targets in PERF_PLAN section 3 need revising: T1 0.54 ms is out
of reach with 158 widgets; proposed T1 quiet <= 0.9 ms, T2 no call over 0.5 ms (MarkerTick 3 ms now), T3 combat <= 1.3 ms.

## 2026-12-07 20:3x Recent cap (36900d1) - TESTED by the user
- "Show when changed" widgets still come and go (user: "seems it still work").
- Bench, Vacant House (same place as WP0 runs 6 / 7, 1.47 ms in all): 3 s after a load Data 0.27 ms, in all 1.11 (the first
  frame after a load counts every value as changed - Prev starts at 0 - so all four Recent still count then); after a
  quiet minute **Data 0.10 ms (was 0.37-0.47), FORESKIN in all 0.96 ms = 5.4 percent (was 1.47)**.

## 2026-12-07 20:5x WP2 A MarkerTick (0207210) - bench after (user; no "MarkerTickAlt runs instead" in the log = compiled)
| place | MarkerTick a call before (WP0) | after | FORESKIN in all |
|---|---|---|---|
| Vacant House (interior) | 0.43 | **0.11** | 2.24 (3 s after a load: Data 1.40 - all Recent counting) |
| Megaton | 1.03 | **0.53** | 1.08 (was 1.24) |
| Capital Wasteland | 2.2-3.1 | **0.38 / 0.41** | 1.03 / 0.98 (was 1.48) |
- T2 (no call over 0.5 ms) now met outdoors. The statics scan without the filter (BenchMarkers, for comparison) is still
  440-470 us with 1600 refs; the filtered one 68-70 us with the same marker count.
- BenchMarkers' old MarkerSlot.gek call (what MarkerTickAlt does a marker) 115-125 us now that the path is right
  (71 us indoors) - half of it the new-array cost of the slow state (Ar_Construct 54-56 us).
- Slow string/array state: Ar_Construct 1.0 us right after a load (Vacant House), 54-56 us in every run after it.

## 2026-12-07 21:1x WP1 (9bbfa51 + 9216a84) - TESTED by the user (one game start)
- Rotation works under MO2: overwrite\config\FORESKIN\FORESKIN.prev.log = the old 3.87 MB file, new FORESKIN.log 8 KB;
  game folder FORESKIN_editor.prev.log = the old 851 KB; editor log line 4 "logs kept as *.prev.log: FORESKIN.log 1,
  FORESKIN_editor.log 1".
- A whole play session with Verbose=0 (weapon swaps, damage, S.A.C.K. containers, in / out of buildings, editor):
  FORESKIN.log 138 lines - start-up only (S.A.C.K.'s build steps at the start stay, by design), not one data: / sack:
  open / prompt / edit cursor line. (WP0: the dev log was 49,099 lines, 15,381 of them "sack:".)
- Not seen yet: a second game start replacing FORESKIN.prev.log (MOVEFILE_REPLACE_EXISTING through MO2's VFS).

## 2026-12-07 21:3x review of the round so far (Claude Fable 5.2, nothing built)
Checked: merge 455e1e9 (differs from chat/condom only by perf2's and main's files; nothing of condom lost), dev mods =
branch HEAD (S.A.C.K. Boot / TickMouse are 1.0.3 there, as meant), new MarkerTick / Data / Verbose code read again - no
fault found. Three findings from FORESKIN.prev.log (22 bench runs, sessions 82-85 of 12-02 and 301-304 of today):
- **DxMarks works for nobody outside power armour.** The only reader of the Mk channels is CONDOM's [CdmTargets]
  (`ShowWhen=StIsInPowerArmor & MkCount > 0`). The log has "power armour on 0" before the two combat runs: the 0.99 /
  0.90 ms were spent on boxes that no widget showed. A FORESKIN 1.4.0 user without C.O.N.D.O.M. would pay the same.
  So first: return at once when no widget uses Mk; read bones only while a Brackets widget is visible (slot keeping and
  MkCount from GetPos + one projection, no arrays). Then, in power armour: cache the bone OFFSETS from the actor's
  position (GetPos is three floats, no array) and add the live position every frame. Caching absolute bone positions
  for 3 frames (the first proposal) would make the box of an enemy running sideways step by about 70 px at 5 m
  (370 units/s, 2 frames = 15 units, 1668 px per radian at 2560 wide) on a box 275 px wide. Corpses: absolute, every
  frame for the first seconds (ragdoll), then every 10th frame.
- **The Recent cap only pays after a quiet minute.** In a fight HP / AP / ammo change all the time, the counters start
  again and Data is back at 0.25-0.3 ms (the two runs 3 s after a load show it: 0.27, 0.25; each counting channel is
  about 0.07 ms a frame). Next step: write a counting Recent in steps of 0.1 s (10 writes a second instead of 50); the
  moment a widget hides (Recent >= ChangedFor) stays the same for thresholds in tenths.
- **Slow arrays follow the id a new array gets, in every run:** new array id 6500-18000 -> Ar_List / Ar_Construct
  1.8-5.8 us; id 3300-3600 -> 13-14 us; id 1400-1700 -> 46-64 us. High ids only in the first seconds after a load.
  String ids stayed at 6940-6970 all day and Sv_Construct at 1.4-1.9 us, so it is not strings and not a leak of ours.
  The S.A.C.K. suspicion in "WP0 bench results" does not hold: run 1 timed arrays (0.9 us) after SACK\Tick's loop.
  It is inside xNVSE (id reuse); the rule stays: no new array on a per-frame path (GetNifBlockTranslation,
  GetCompassTargets, GetRefsInCell, Ar_Construct, Ar_List, Sv_Split all make one).
- Not explained: one run (session 304, 5 s after a load) has Data 1.40 ms a call, 72 calls in 100 ms, every other part
  normal. One data point; watch for it.
- Verbose=0 also hides S.A.C.K.'s "first frame of the grid ran through" (its hang trace): ask for Verbose=1 in bug reports.

## 2026-12-07 21:5x DxMarks / Recent steps (8d9109a) - bench after (user, combat in the Capital Wasteland, 28-39 actors)
| run | DxMarks (WP0 combat 0.99 / 0.90) | Data (WP0 combat 0.47) | FORESKIN in all (WP0 combat 2.47 / after 2.21) |
|---|---|---|---|
| 1 combat, no box showing | **0.068** | 0.075 | **0.92** |
| 2 combat, boxes showing (power armour), enemy bar | **0.29** | 0.080 | **1.25** |
| 3 combat, boxes showing | **0.45** | 0.070 | **1.32** |
- Compiled (no "DxMarksAlt runs instead"). In runs 2 / 3 the next string id climbs ~1 a DxMarks call inside the bench
  loop (6985 -> 7338): one string a call with boxes showing is left to the end of the frame (the Ds text or the
  SysMkW GetUIString) - harmless at one a frame, note only.
- Combat is now led by DxMarks with boxes (0.3-0.45, 8 slots of projections), then TextTick 0.09, FadeTick 0.087,
  Data 0.07-0.08, ChangeTick 0.068. Targets: T1 quiet <= 0.9 (0.96 / 0.98-1.08 now - near), T2 met, T3 combat <= 1.3
  met without boxes, at the edge with them.
- 2026-12-08 Merged chat/perf2 into chat/condom for 1.4.0 (user 2026-12-07: perf round 2 ships with 1.4.0). DxAmmo: both (split names + Verbose gate). FORESKIN.dll built again from the merged main.cpp. README 1.4.0: perf + log lines.

# 2026-12-09 chat/load-perf: first load and F11 (from chat/condom b13e914, NOT run in game yet)
- Measured before (user's logs, EFT + CONDOM + SACK = 179 widgets): "skin EFT loaded ... 6268 ms" (5136 the run before),
  Gen 421-446 ms. Loader runs inside Boot, 2 s after the first save load of a session: one frozen frame of 5-6 s.
  Later loads keep the skin (< 2 ms). Then the DLL's placement check (TakeBuiltSnapshot): 0.55 s more (every ReadUi path
  is compiled into an expression the first time, ~0.3 ms each). Earlier: Vanilla 22 widgets 300-430 ms, EFT 56 = 1.4 s.
- Offline: JIP GetINIString = GetPrivateProfileStringA (dll imports); under Wine 11 without MO2 22-29 us a call, about
  the same for any file size / missing keys (tools/load_perf/ini_bench.c). Estimate ~12000 calls a first load = 0.3 s+.
  Expr.gek parses char by char in script: CONDOM 268 formulas / 12776 chars (EFT 2014), many repeats (one ShowWhen 17x),
  and every child re-parsed its ancestors' ShowWhen (Frame.gek ancestor walk). File appends cost 0.35-0.8 ms each
  (perf2 bench): ~219 skin.xml (1.14 MB, nothing reads it) + 303 colours.txt + ~90 log lines a first load.
  ComputeRestart (every editor save, F11): 45 ms natively (O(K^2) dedup + linear Get over 3910 lines), ~70 ms in game.
  F11 pushed everything: ~3000 values for 17 widgets in 0.9.7 (360 ms); with 179 widgets estimated 2-3 s (not timed).
- Built (chat/load-perf): (0) timings - FORESKIN.log after "skin X loaded": "load times (ms): ..." per phase, "load
  times by widget type", "load times inside them: formulas ... from the cache ... colours.txt"; editor log "F11 re-read:
  N ms", "live pass: N ms". (1) skin.xml only with [Debug] Verbose=1. (2) placement check only with Verbose=1.
  (7) ComputeRestart with IniIndex (hashed): 45 -> 2 ms, same output (tools/load_perf/restart_eq.cpp, 40 random runs).
  (3) load cache XcGet/XcPut.gek on tile HSFXc (LoadXc.gek): Expr results by unit + formula, Frame's ancestor VisXml
  pieces by file / ancestor / level; on only during the first build; [Debug] NoExprCache=1 switches it off. Index
  strings _ci0.._ci3 kept under 15000 chars each (tile string length limit not known - BSString may be 16-bit).
  Loader.gek hit the 21000-byte limit of gek_lint: the HSFXc tile went to LoadXc.gek.
  (6) F11 pushes only keys that differ from g_pushed (what the HUD shows); full push as before for: nothing pushed yet,
  another skin, a widget added / removed, a key outside widget / Palette / Stock / Foreign sections (Skin Name /
  Author / Version / Api ignored). tools/load_perf/f11_diff.cpp: no change 0 keys, one X 1 widget, new widget -> full.
- NOT verified offline (needs the game): that the cache gives the same XML (A/B: Verbose=1, load, copy
  Generated/skin.xml, NoExprCache=1, restart, load, diff), that string traits keep 15000-char values, the new timing
  numbers, F11 partial pushes looking right (a moved widget, a colour, a palette colour, a [Stock.*] key).

## 2026-12-09 23:21 / 23:27 load-perf round 1 in game, then round 2
- Cache on 5856 ms (skin widgets 2304, addons 2878, StockStyle 196, Gen 455), NoExprCache=1 5069 ms (1936 / 2546 / 150 /
  408). Expr.gek 47 ms in 525 calls (278 cache answers) vs 28 ms in 601: the 0.5-1.5 s estimate for formulas was wrong.
  By type: Text 1409-1596 ms / 79, Icon 1924-2181 / 69, Pips 339-362 / 13. colours.txt 170-201 ms for 303 lines.
  F11 no change: 19.2 ms. The uploaded "A/B" skin.xml files were old Default-skin copies (HSF era), not EFT.
- Ammo name: Caliber.esm names its ammo with five BEL (0x07) characters in front (Pip-Boy sort); %n keeps them, so
  _HSF+AmmoName had them (log showed [\a\a\a\a\a5.56 NATO (Match)]). DxAmmo now drops leading characters < 32 (sv_GetChar,
  first use in this project - UNTESTED). Other names (EnemyName, prompts, items) may carry the same - not changed.
- Round 2: per-call timings inside Text / Icon / Pips (XcQ.gek, HSFXc _q*) and Frame.gek (_z*); colours.txt lines
  gathered in HSFXc/_fb (%r between lines) and written at about 6000 characters + the rest by LoadXc 0. UNTESTED: that
  a UI string trait keeps the newlines; GetUIString of 6000 characters.


## 2026-12-10 00:12-00:20 micro-bench and ini check (in game, through MO2)
- bench: GetINIString 0.41 / 0.33 ms a call (key set / not set; 0.46 / 0.41 the second time) - 15x the bare Wine number
  (ini_bench 22-29 us): MO2's VFS. Sv_Construct of 300 chars and InjectUIComponent of small or 2.7 KB hidden tiles:
  about 0 ms. JIP GetINISection works (StringMap, values String, keys case-blind): 0.3-0.55 ms for a whole section.
  => Frame's "rest" 7.4 ms a call = its ~20 key reads; InjectUIComponent of real widgets (~9 ms each) is NOT parsing
  (probably textures / fonts of real image and text tiles) - left alone.
- ini check (IniCheck.gek, every key both ways): EFT 1452 keys, CONDOM 1693, SACK 66 - 0 differ. GetINISection leaves
  out keys with an empty value and keys whose value starts with "=" (CONDOM Boot* Line1= / Line4= "=====", 16 keys;
  read by CONDOM Boot.gek with GetINIString, not affected). IniGet.gek reads a missing Text= again with GetINIString.
- Then: Frame, VisXml, Text, Icon, Layout, Pips read their section once (IniGet.gek); [Debug] NoIniSection=1 = old way.
  LoadBench no longer called (LoadXc mode 0 comment says how to call it again).
- 2026-12-10 18:28-18:52 in game: one GetINISection per widget script -> 3160 / 3234 ms (Text 4.6 ms, Frame 2.6 ms a
  call); then Loader / Addon pre-reads, StockStyle and Frame ancestors too -> 2809 / 2980 ms, StockStyle 41-60 ms (was
  155-183, ~400 single reads for the 21 [Stock.Prompt.<Type>]). Same widget counts and warnings as before. User: HUD ok.

## 2026-12-10 chat/shaft-lag: flip-book pictures load on first show (S.H.A.F.T. lag on the first stance changes)
- User: "the S.H.A.F.T. is bit lag, 姿勢切換時慢半拍, do bit more up and down and it gone". Lag only on the first few
  changes, then fine = something cached on first use. Running figure: the EFT dev skin's [Posture*] (Frames=24, 4
  layers = 96 DXT3 812 x 456 no-mip pictures, 35 MB in textures\FORESKIN\Skins\EFT\posture); all SHAFT addons off.
- DxPosture.gek's own timing cannot do it: PostureAnim moves 3 units/s from GetTimePlayed deltas, every frame, no
  state that warms up. Icon.gek builds a flip-book as n image tiles, only the picked one <visible>. Hypothesis (not
  proven by a probe yet): the game reads / uploads a HUD picture the first time its tile is drawn (a hidden tile is
  culled, never drawn), so each new frame of the first stand -> crouch -> prone stalled on a file load; once every
  frame had shown, nothing to load. The Skin Guide's "all the pictures load with the HUD" was an assumption.
- Fix: warm-up. Channels SysWarm (0) / SysWarmA (1). DxPosture.gek sets SysWarm 1, SysWarmA 0.008 for the first 6
  game frames after the game starts (SysWarmN). Icon.gek: frame tile <visible> = picked OR SysWarm, and its alpha is
  times max(picked, SysWarmA) - the shown frame stays full, the others ~1/255. Covers every flip-book (clock drums,
  CONDOM logos too). Widgets hidden by ShowWhen then (no armour / helmet) do not warm - their parent rect is hidden.
- Log (FORESKIN.log): "flip-book warm-up done - longest game frame meanwhile N ms" (a big N = the loads happened
  there) and, for the first 8 posture changes, "posture -> p: figure there T ms after the game changed stance (333 a
  step planned), longest game frame G ms". T near 333 / 666 with small G after the fix = HUD fine; if it still feels
  late then, the delay is the game's (IsSneaking / Enhanced Movement's *_EMProne come late, e.g. prone is scripted).
  UNTESTED in game: all of it (<add>/<min> on visible, the <mul> in alpha, whether alpha ~0 tiles still load).
- 2026-12-10 11:28 user after the deploy (deploy-20261210-191935-shaft-lag): "ok, no lag" - TESTED OK. Log: 8 changes all
  312-333 ms (planned 333), longest frame 20-47 ms. The warm-up line said "longest game frame 7629 ms", but that is the
  skin build (same log: "skin EFT loaded ... 7596 ms"): DxPosture's warm-up starts before the Loader has built the
  widgets, so that gap is not the picture loads, and only the last ~4 warm frames had frame tiles. Enough in practice;
  if a skin ever builds later, start the warm-up from the Loader's end instead of the first DxPosture call.
- 2026-12-07 19:11 IN GAME (user): with Realtime Pip-Boy Map 1.4.1 (E -> F -> E while the arm map is still up -> click) 1.0.2 still fired; the map mod DC 4/6/7 when its arm animation starts and EC 4/6/7 when it ends, so controls that were off when mouse mode began came back. Mouse.gek mode 2 (every frame, TickMouse) takes them back: no shot. Log "taken back (controls 16095 10239, buttons 2)" - controls 4 and 7 retaken; the left button was already off when mouse mode began (not by S.A.C.K.; by whom not known).

# 2026-12-10 chat/limb: B.O.N.E.R. Fx core (built, untested)
- JIP LN source (functions_jip/jip_fn_effect.h, read via GitHub): `actor.GetTempEffects` -> array (sorted by time left) of
  [source magic item, base effect, magnitude, seconds left, caster, duration]; only effects with a duration and archetype
  value modifier / script (flag 0x2000) / 11-13 / 24 / >33. `actor.GetActiveEffects <filter>` -> unique source items, filter
  1 ench, 2 spell, 4 ingestible (default all); needs magnitude > 0 or effect flag 0x100. `GetBaseEffectFlag mgef n` = bit n
  (0 Hostile, 2 Detrimental). xNVSE 6.4.9 has no GetNthActiveEffect*. geckwiki.com refuses automated fetches (403).
- Icon `Source=` now takes any text channel whose value has ".dds" (Fx0Icon..Fx11Icon, Pic0..Pic7 declared in Channels.xml
  with FORESKIN\Prompt\none.dds); the XML copies the trait, so no per-frame cost. DxEffects writes texts only on change.
- Effects.ini [Icons] (173 EditorIDs from the 249-plugin load order, tools/limb/effects_scan.py); per source the result is
  cached in AuxVar *HSFFx:<formid> for the session and logged once to FORESKIN.log ("data: effect source").
- 2026-12-10 21:46 / 21:57 IN GAME: the game crashed right after LMBPROBE's first Tick (no CrashLogger stack); without
  LMBPROBE no crash (DxEffects ran fine, fallback icons picked). Suspect: Well Rested's base effect is named "+10% XP" and
  the Tick wrote it into a Text tile with SetUIString - a % in a tile string is read as a format code. New core
  StrSafe.gek (% -> pct), used by LMBPROBE's screen lines and DxEffects' Fx<i>Name. LMBPROBE [LmbRing] Enabled=0 did NOT
  stop the ring from being built (log: ring widgets built 1) - Enabled=0 on a parent only hides; disable each widget.
- 2026-12-10 22:18 IN GAME: LMBPROBE v0.3 (no Tick script, 9 Text widgets on {FxCount} {Fx<i>Name} {Fx<i>Time}) - NO crash.
  So the crash was LMBPROBE's own Tick.gek (not the core, not the % - StrSafe alone did not stop it, not the ring). Not
  pinned down further; differences from DxEffects: GetActiveEffects 4, a ~400-character AuxVar string compared every
  tick, WriteStringToFile of long lines, SetUIString on plain Text tiles. Tick stays off (Tick=0). Never trust
  Enabled=0 to remove an addon widget: it is still built (only switched off for the editor).

# 2026-12-10 chat/limb: B.O.N.E.R. addon + limb events (built, untested)
- LMBPROBE ring rounds 1 and 2 (icons, then time bars + {Fx<i>Time} texts) ran in game without a crash. The 22:30 exit
  after round 2 was a normal quit: nvse.log ends with two autosaves.
- **JohnnyGuitar `SetOnActorValueChangeEventHandler`** (read in the JG source, JG/functions/fn_event.h and
  JG/events/JohnnyEvents.cpp):
  - Arguments: `add(1)/remove(0) script flags avCode`.
  - The handler is `{int avCode, float prev, float new}`.
  - It fires for the player only. It fires only when floor(new) != floor(prev).
  - Flag bit 1 passes the full values instead of the floored ones.
  - Player Limb HUD registers flag 1 on 25+limb; Radiation Visuals registers 0 on 54.
  - Our DxLimbReg removes and then re-adds the handler on every load, so it is never registered twice.
- **Colour limits found while writing the addon:**
  - A blend colour (`A > B by V`, ColorBy.gek) takes only fixed colours, HUD (with alpha) and palette names. It does
    not take `@Opt.X`: Pal.gek returns the raw text, and the widget would be skipped.
  - `A if COND else B` takes only two colours.
  - So the addon handles the colour mode with IfSetting variants. HurtStyle is read live in the blend value:
    `LimbX + (Opt.BnrHurtStyle == 1) * ((LimbX >= 0.01) - LimbX)`.
- **Untested risks:**
  - Does a save load (AV restore) fire the event, giving a false flash?
  - Hits taken in VATS: the event still fires. DxBody runs in game mode only, so the pulses stay up until VATS ends.
  - Does a blend colour work on a lib:white Icon used as a frame line?


# 2026-12-11 widget slots 512 tried and reverted (7acafac -> d9768aa)
- With 512 slots the game hung twice (21:29, 21:31) right after "---- loading skin EFT ----" (FORESKIN.log last line;
  nothing in nvse.log; process left as a zombie). Same build otherwise worked at 256.
- Suspect: Loader.gek builds the HSFReg rect (_h/_d/_g per slot, ~48 chars each) as ONE Sv string for
  InjectUIComponent: 256 = ~12 KB worked, 512 = ~24 KB hung. A ~16 KB limit on the string / format buffer is likely
  (compare the 15000-char limits in NOTES 417 / 2811). Not proven.
- For a new try (own chat, owner 13:28 "for the widget limit and performance, open another chat"): keep every injected
  string under ~12 KB - e.g. inject HSFReg's traits in parts, or _h / _d / _g in three rects - and test one start.

# 2026-12-11 widget slots 512 again, each slot list in its own inject (chat/widget-limit, NOT RUN)
- Cause of the 7acafac hang, from the xNVSE source (GameAPI.cpp, master): ExtractFormattedString copies every "%z"
  argument into `char fmtBuffer[0x4000]` on the stack with StrCopy - no length check (kMaxMessageLength = 0x4000 in
  GameAPI.h). InjectUIComponent "%z" sHSFType at 512 slots = 24,408 bytes -> stack overflow -> hang (no crash log).
  At 256 it was 12,120 bytes and worked; the 0.x Bar hang was a 19 KB string through the same path. The source is
  current master, not checked against the exact build the game runs (nvse.log: 6.4.0.9). JIP's side not read.
- New Slots.gek (called by Loader once per session) builds HSFReg (counters, _cap, Gen / Bench traits, no lists),
  HSFRegH/_h*, HSFRegD/_d*, HSFRegG/_g*, HSFEd (editor traits + _w*), one InjectUIComponent each, one log line each
  ("slots: HSFRegD 512 x _d, 8020 bytes in one inject"). A list over 15000 bytes is not injected and logged.
  Sizes at 512: HSFRegH/D/G 8020 each, HSFEd 8325, HSFReg ~0.8 KB. 768 would be 12.1 / 12.4 KB, 1024 is over 16 KB.
- THE cap: `Let iHSFCap := 512` in Slots.gek, published as HSFReg/_cap; Loader / Frame / Addon read it. Still separate:
  Channels.xml _HSF+Fade0..511 (static) and kMaxWidgets in editor/src/main.cpp.
- Paths moved: HSFReg/_h -> HSFRegH/_h, _d -> HSFRegD/_d, _g -> HSFRegG/_g (Frame, Hold/Fade/ChangeTick, GenReg, DLL
  live-add). Counters _hn _dn _gn _hs _ds _gs stay on HSFReg. Loader.gek shrank (20991 -> lint OK); putting the split
  into Loader itself took it to 22252 bytes, over gek_lint's 21000 hang limit - hence Slots.gek.
- Real use 2026-12-11 (EFT + BONER + CONDOM + SACK): 246 widgets, but only 38 faders, 7 hide delays, 76 ShowOn Changes.
  What limits is HSFEd/_w (every built widget, and its index is the fade channel), not the _h / _d / _g lists.

# 2026-12-11 StartDelay (chat/start-delay, NOT RUN)
- Nexus report (ACNEWVEGAS +1): "add a load delay for heavily modified games so it doesn't crash on grabbing a ui
  element that doesn't [exist]". No log from them yet; none of the local CrashLogger logs has FORESKIN on the stack.
- ln_FORESKIN.txt: CallAfterSeconds <[General] StartDelay> (default 2 = as before, clamped 0 - 60) instead of 2.
- Boot.gek: when there is neither HSF_Root nor the channels on the HUD root, it tries again every 1 s, up to 10 times
  (AuxVar *HSFBootTry, reset by ln_FORESKIN), before the old "overlay mode needs UIO" error. Log: "start: StartDelay N s,
  HUD found after N retries". Cost: a HUD without UIO waits 10 s more before that error.
- Guess, not proof: the crash is timing (Loader's ~8 s build starting while a big load order is still settling).
# 2026-12-11 22:28 SlotProbe in game: all PASS (chat/dll-slots 58dee64, DLL 8205afa3c03b0053, no crash)
- probe1: an undeclared root trait reads -999 (missing). After an injected formula reads it via io() it exists with 0
  (engine GetOrCreateTraitValue from the reference); SetUIFloat writes it (1 / 0.5) and the formula follows at once and
  1 s later. => fade channels do NOT need Channels.xml: a widget's formula makes its channel (starts at 0 - set it to 1).
- probe2: DispatchEventAlt "FORESKIN:Probe" (plugin event, no opcode) ran the DLL handler synchronously (returned 1).
  Tile_AddUserTrait gave ids 17046-17048; Tile::Set made HSFReg/_probe999 (string), _probe998 = 42 and root
  _HSF+DllProbe = 7. Scripts read them, SetUIString round-trips. An io() formula reads the DLL's root trait (7) and
  follows a script SetUIFloat (9, 1 s later).
- So both halves of "no fixed cap" work: the DLL can make slot lists of any size on an existing tile, and fade channels
  appear on first reference. Next: design the change (Slots.gek -> count + dispatch; channels set to 1 when made).

# 2026-12-11 widget slots made by the DLL, no fixed cap (chat/dll-slots 38e4703 dc93edd 17519be, NOT RUN)
- Event FORESKIN:MakeSlots (xNVSE event interface, kFlag_AllowScriptDispatch), registered only when
  nvse->runtimeVersion == 0x040020D0 (1.4.0.525; the ng build 0x040020D1 is not accepted). Handler = MakeSlots() in
  editor/src/main.cpp: Tile_AddUserTrait 0x00A00940 for the name -> id, Tile::FindTraitValue 0x00A00E90 to skip
  traits that exist, Tile::Set str 0x00A01350 / float 0x00A012D0 to make them. Lists HSFRegH _h, HSFRegD _d,
  HSFRegG _g, HSFEd _w get "."; root _HSF+Fade<n> gets 1 when missing (Channels.xml still has 0..511 for the script
  path). Trait names are malloc'd once and never freed (the engine's name table may keep the pointer - not checked).
- Protocol on HSFReg: _cap (wanted / current cap), _capok (made), _capms (ms of the last make), _dll (1 = the DLL can).
  Slots.gek: HSFReg header -> SlotGrow (0 - 1) (DLL sets _dll and returns: no lists yet) -> with _dll: empty rects
  HSFRegH/D/G + HSFEd header, _cap 512, SlotGrow again -> 512 made. Without: the chunked 512 inject path as before.
- Growth: SlotGrow.gek { need } returns the cap; when need >= cap and _dll is 1 it dispatches; the DLL takes the
  largest counter (_hn _dn _gn, HSFEd/_wn) and makes max(used+1, 2*have), at most 8192. Loader (_w), Addon (_w),
  Frame (_d parent, _h, _g, _d) call it before taking a slot. Only SlotGrow.gek has DispatchEventAlt (xNVSE 6.3+);
  callers fall back to SlotCap.gek (cap only) when it does not compile. Editor live-add: SlotCap() calls MakeSlots
  directly (main thread).
- [Debug] SlotStress=N: N more slots at load, "slots: SlotStress N - ... took X ms". SlotProbe and Probe*.gek removed.
- SafeInject.gek { path, xml }: 44 InjectUIComponent "%z" sites (all widget / load scripts) skip and log a piece of
  15000 bytes or more instead of hanging. Compiled at each site (Compass: once at the top - its 23.5 KB allowance).
- skin.backup.ini: the DLL copies skin.ini (CopyFileA) when the editor opens; the script copy stays for < 15000 chars.
- To test: normal load (EFT 246 widgets, "slots: made by the DLL - 512 per list"), editor drag / fade / HideDelay /
  ShowOn Changes, live-add a fader in the editor, SlotStress=2000 timing, editor open -> skin backup line.
- 2026-12-11 22:4x / 22:52 in game: works. "slots (script): 0 -> 512 ... 5.35 ms"; SlotStress=2000: 512 -> 2512,
  8000 list traits + 2000 fade channels in 60 ms (~30 ms per 1000 slots). 246 widgets, skin backup copied 3x.
  BUT skin load 7972 -> 9712 / 9256 ms (InjectUIComponent 5106 -> 5913 / 5779, Frame 763 -> 993 / 884): SafeInject at
  every inject = a CompileScript (file lookup) + a UDF call that copies the multi-KB string into its parameter, 44
  sites x every widget. Now inline `If Eval (Sv_Length sX) < 15000` then the plain inject; SafeInject.gek only in the
  Else (logs) - and Compass keeps its 8 calls (2 widgets; inline checks take it past its 23.5 KB allowance).
- A/B 2026-12-11 23:14-23:28 (same evening, back to back): A = chat/limb e51aaab (chunked 512) 8452 / 8527 ms
  (InjectUIComponent 5292 / 5441, Frame 841 / 820, addons 2482 / 2466); B = chat/dll-slots 75013f4 8058 / 8056 ms
  (5123 / 5052, Frame 777 / 747, addons 2413 / 2420). B is not slower: the earlier "~1 s regression" (7972 vs
  9712 / 9256 / 8878 / 9208) was mostly run-to-run spread (the same build has ranged 7768 - 9000 before). Measure
  load time only as back-to-back A/B runs. The SafeInject-everywhere and SlotGrow-in-Frame versions were real
  costs too, but smaller than the spread; both are gone in 75013f4.

## 2026-12-11/12 chat/notify: corner messages, quests (NTFPROBE rounds 1-3)
- Smooth Notifications (user's profile) owns the corner messages: ShowOff:OnShowCornerMessage handler from
  nvse/plugins/scripts/ln_NotifySmoothly.txt + SmoothNotifications/NSM_<Magnify|Motion|Expansion|Extension>StyleUDF.txt,
  own tiles HudMainMenu\NSM_B1..7, SetDefaultMessageTime to empty the game's queue fast, Messages y=-2000.
- OnShowCornerMessage args: (string text, string icon path, string sound, float seconds); comes when the game SHOWS the
  message (its queue: one at a time), not when it is queued. Two lines: text has a line break.
- Seen texts: "Stimpak added", "5 Stimpak(s) added", "X removed" (neutral vault boy icon, sound UIItemGenericDown /
  ITMBottlecapsDown), pickups sound PickUp* / ITM*Up, "Saving..." / Quicksaving / Autosaving (no message when done -
  sSaveSuccessful exists but is not shown), "You cannot save right now.", challenge "Questin' Mark   6\10" + line 2
  "Complete Quests.", karma icon path "PipboyImages_small\Karma icons\", map discovered icon glow_message_map, infamy
  "Megaton" + "Infamy Gained!".
- Quests: JIP GetActiveQuest / GetActiveObjectives (ids) / GetQuestObjectives q 0 open, 1 done / GetObjectiveText q id
  work; $quest = its name. JohnnyGuitar complete / fail events work (also for hidden helper quests - filter by name and
  objectives); its quest START event fires every few seconds for "BS" (useless). No objective event: poll.
- GetStringGameSetting does not compile here (Gmst.gek line 32); TapKey 63 (F5) did not quicksave; the HUD quest tiles
  (QuestReminder ...) could not be read by name:index.
- Design (chat/notify): FORESKIN hooks the event only when Notify.ini Takeover allows it (Auto: not with SN) and the skin
  has HideStock=Messages; DxNotify hides the game tile with StkMsgAlpha 0 and sets SetDefaultMessageTime once a load.

- 2026-12-12 first game run: DxNotify.gek and NotifyQuest.gek "Failed to precompile" (all other Notify*.gek fine). The only construct both had and no compiled file has: an empty "" literal as a command argument (PlayerRef.AuxVarSetStr "*X" ""). Replaced by an empty string var (8e7472c). If it compiles now, add the rule to CLAUDE.md.
- 2026-12-12 EFT banner: Icon Frame=11 if NtfBKind == 2 else 10 -> FORESKIN.log "Frame=[...] cannot be read (Frames= needs a Frame= formula)": a Frame= formula with if ... else is not read (Icon.gek), though the guide says formulas take it. Worked round with two Icons + ShowWhen. Fix Icon.gek Frame parsing some day.

# 2026-12-12 chat/notify: where a Text widget's letters land (Bender, fonts 27 / 28)
- Measured on a 1440p shot of the EFT task list (icons land exactly at their Y; a Text draws its letters ABOVE Y):
  capital top = Y - 1 - 0.13 * Size, capital height = 0.86 * Size, so the capitals' middle = Y + 0.3 * Size - 1.
  To centre a line on height C: Y = C - 0.3 * Size + 1. Lowercase x-height middle = Y + 6 at Size 18 (strike-through).
  Held for Size 15 / 18 / 22 (Bender) and 27 (Bold) within 1 px. Used for the tracker, cards and banner (tools/notify/skin_blocks.py).

# 2026-12-12 chat/notify: the game's quest popups taken over, new-task cards
- HideStock=Quest (skin) + Notify.ini [Quest] QuestTakeover=On -> SysNtfQst 1 (DxNotify every frame): StkQstAlpha 0 hides
  QuestReminder (QuestStages / QuestAdded, texts and boxes through _sa), quest cards / banner shown whether or not
  Smooth Notifications owns the corner messages (it does not touch the quest popups). Not tested yet.
- New quests: NotifyQNew.gek (from NotifyQuest, every 30 frames) - JIP GetQuests as ",id," list (*NtfQAll), baseline after
  a load, a named quest not in the last list = "New task" card (QuestNewText); the "Active quest" card is skipped for it.
  GetQuests' exact list (current only? with done ones?) is unchecked: if it does not compile, NotifyQuest goes on without.
- Objective changes of quests that are not the active one: no card (it would mean GetQuestObjectives for every quest).
- JIP also has SuppressQuestMessages (not used: alpha 0 is the tested way, as for Messages).
# 2026-12-12 chat/lazy-flip: first-load hitch - lazy flip-book frames, Gen writes a file at a time (NOT RUN)
- Read-only look first (FORESKIN.prev.log, session before 11:05, EFT 147 + BONER/CONDOM/SACK 168 widgets): "skin EFT
  loaded ... 8680 ms", skin widgets 5707, addons 2247, Gen 626; Icon 6214 ms / 153; InjectUIComponent 5164 of 6806 ms
  inside Text / Icon / Pips; "longest game frame 8739 ms" = one frozen frame. The EFT skin has 21 flip-books with 327
  frame pictures (Posture 4 x 24, clock drums 4 x 30, notify glyph / spin 8 x 12, boxes 5 x 3), CONDOM 5 / 40, and
  Icon.gek injected every frame picture on its own. Estimate (addons ~13 ms a widget, the skin's rest / 327): ~11.6 ms
  a frame picture, ~3.8 s of the 8.7 s. Not measured per picture: whether that is the texture file read (MO2 VFS) or
  the tile itself is still open (a 30-image-tile bench, same vs different DDS, visible 0 / 1, would tell).
- Lazy flip-book frames: with HSFLz/_on (LoadXc.gek; Debug NoLazyFlip=1 = off, also off when FlipDrain / FlipJoin
  do not compile) Icon.gek builds the frame tile once as a template with @@ for the frame number (Layer once instead
  of n times), injects frame 0 (FlipJoin.gek) and queues the flip-book on HSF_Skin/HSFLz (_p path, _x template,
  _c count; 64 flip-books, template < 8000 chars, else all frames now). FlipDrain.gek (registered by Boot.gek after the
  Loader at every load, game mode, every frame) injects LazyFlipPerFrame (default 3) pictures a frame, copies F0's
  width / height to each (F11 may have resized it), lets each template go when done, logs "flip-books: N frame
  pictures built after the load in G game frames, T ms (B ms of it building them), longest game frame meanwhile M ms"
  and sets _HSF+SysWarmN 0 so DxPosture's warm-up runs again for the new pictures, then switches itself off.
  LoadXc mode 0 logs "flip-books: N frame pictures built at load, M left for later (...)".
  Until the drain reaches a flip-book, it shows nothing if its Frame= picks another frame than 0 (posture figure,
  clock drums: a second or two after the first load). The editor's colour push to F<k> tiles that do not exist yet
  does nothing (SetUIFloat on a missing tile) - only in that window.
- Gen: GenTxt / GenReg built each zGen file in memory and wrote it once (one write per widget block before - ~150
  writes at 0.35 - 0.8 ms through MO2); same bytes (WriteStringToFile ends each write with a line break, the joins add
  %r). Debug NoGenBatch=1 = block by block. "gen: written in N ms - K file writes W ms (...), compiles C ms, the rest
  (building the text) R ms". A real cache (skip building) needs a trustworthy input key: the zGen text comes from the
  registries the build fills (names, parents, fade channels, text segments), not just the ini files; comparing with
  the old file (JIP ReadStringFromFile exists) would still build the text and cost a read per file, and every session
  must CompileScript the files anyway. So: batch + split timing first, decide on a cache from the numbers.
- To test in game (back to back A/B as in the 12-11 note): default, then NoLazyFlip=1 + NoGenBatch=1. Look at
  "skin EFT loaded ... ms", the two "flip-books:" lines, "gen: written", that the posture figure / clock / notify
  spinner animate after a couple of seconds, S.H.A.F.T. no lag on the first stance changes (warm-up again).
- 2026-12-12 11:28 deployed (0096f5b), user loaded once (FORESKIN.log 11:30): "skin EFT loaded - 147 widgets, 0 skipped,
  4080 ms" (was 8680): skin widgets 1033 (5707), addons 2444 (2247), Gen 501 (626); Icon 1666 / 153 (6214),
  InjectUIComponent 901 (5164), Frame 881, Layer 122 (439). "flip-books: 26 frame pictures built at load, 341 left for
  later"; drain "341 ... in 114 game frames, 4034 ms (816 ms of it building them), longest game frame meanwhile 168 ms"
  = 2.4 ms a picture to build; then the warm-up again: "longest game frame meanwhile 3676 ms" = ~10.8 ms a picture.
  "gen: written in 490 ms - 33 file writes 28 ms (a file at a time), compiles 457 ms, the rest 5 ms". No precompile errors.
- => PROVEN: the ~11 ms of a flip-book picture is the game reading its texture when the tile is first DRAWN, not the
  tile. The old build paid it inside InjectUIComponent because SysWarm was already 1 then (DataStart calls DxPosture
  once in the same Boot call, before the Loader), so every frame tile was visible when injected. The lazy drain made
  hidden tiles (cheap), and the one warm-up at its end loaded all 341 pictures in one frame (3.7 s).
- Round 2 (built, NOT RUN): each frame tile has its own warm traits _wm (0) / _wa (1) (Icon.gek template; visible adds
  me() _wm, the alpha factor is max(picked, min(SysWarmA, me() _wa))). FlipDrain sets _wm 1 / _wa 0.008 on the tiles it
  just built (HSFLz/_w0.. list, _wn), sets them back at the next call, so a picture loads in the game frame after it is
  built - LazyFlipPerFrame pictures a frame (~3 x 11 ms). No warm-up again at the end; done when the queue is empty and
  the last ones are back (_fin 1, Boot's later registrations then switch it off at once). Log: "flip-books: N frame
  pictures built and warmed up after the load in G game frames, T ms (S ms of it in this script), longest game frame
  meanwhile (building + picture loads) M ms". Frame 0 tiles still warm with the load's global warm-up (26 pictures).
- zGen compile deferred: NOT done. 457 ms of Gen is CompileScript of ~29 new files. Deferring means GenTxt / GenReg
  split into write and compile phases, the _gt/_gh/_gf/_gc + _ts/_hs/_ds/_gs flags (the generic ticks skip what zGen
  covers) set only at the swap, the swap done from a tick one file a frame, and Gen's every-load part and the editor's
  live slot adds (_hs / _ds) coping with a half-swapped state after a save load. Not cleanly safe for ~0.45 s; design
  it on its own if the remaining hitch needs it.
- 2026-12-12 11:39 round 2 in game (f5d6b78): "skin EFT loaded ... 4169 ms" (skin widgets 1124, addons 2456, Gen 474);
  load warm-up "longest game frame meanwhile 4248 ms" (= the build); drain "341 frame pictures built and warmed up after
  the load in 115 game frames, 8093 ms (3430 ms of it in this script), longest game frame meanwhile 242 ms". The 3.7 s
  second freeze is gone; the drain is ~30 ms of script a call (10 ms a picture now - the texture seems to load at the
  _wm / _wa set or the next draw) and ~70 ms game frames for 8 s. User: "bit better, tho, why all hud display in load up?"
- Why everything showed after the load: every fade channel _HSF+Fade<n> starts at 1 (Channels.xml 0..511 = 1, the DLL
  makes missing ones 1), so each widget with FadeIn / FadeOut (EFT run: 44) was shown at full alpha after the build
  and only then faded out (Frame.gek visible = _vw * max(Fade > 0, not _fz)); in the slow drain frames that lingered.
  Older than today (the channels have always started at 1). Fix (NOT RUN): LoadXc mode 0 (end of the first build) sets
  the channel of every registered fader (HSFRegD _d list -> HSF_<name>/_fc) to 0, so they fade in only when their
  ShowWhen holds. Debug NoFadeStart0=1 = as before. (Frame.gek is at 20948 of gek_lint's 21000 bytes - no room there.)
  Not covered: hide-delay widgets start with _ve 1 (shown one frame until HoldTick).

# 2026-12-12 Text {Channel} slots grow too (chat/text-slots, NOT RUN)
- HSF_Skin/_t<n> (Text widgets with a {Channel}, counter HSF_Skin/_tn): Loader still injects _t0.._t127 (2.3 KB);
  Slots.gek sets HSFReg/_tcap = _tcapok = 128. Text.gek: slot >= _tcap -> TextGrow.gek { need } (DispatchEventAlt,
  only with HSFReg/_dll 1) -> the DLL's MakeTextSlots makes max(used+1, 2*have) on HSF_Skin. FORESKIN:MakeSlots now
  runs MakeSlots and MakeTextSlots (each does nothing unless its list is full). Without the DLL: fixed 128 as before.

# 2026-12-12 chat/notify-l10n (for 1.4.1): other languages (a Chinese player, Nexus)
- EFT skin: every Font=27 / 28 is now Font=[Opt.FontText] / [Opt.FontBold] (choice options of font numbers, default
  27 / 28 = Bender, Latin only; 7 / 8 = the game's fonts that language patches replace). [Opt.] works in any key read
  through IniGet (Text widgets, [Stock.*]); not in Compass LetterFont / Brackets TextFont (GetINIString direct) - left 27.
- TASKS / [ACTIVE] / [ SUCCESS ] / [ FAILED ]: text channels NtfLbl* (Channels.xml English default), Notify.ini [Labels].
- Rules in any language: warn | icon | vaultboy_sad, removed | sound | Down; new rule kind noicon (commented save example).
  Pickup / removal without the English "added" / "removed" word: the card shows the game's text as it is (no prefix).
- Ini encoding unknown: GetINIString is GetPrivateProfileStringA (bytes as they are, ANSI). Whether a UTF-8 or GBK
  Notify.ini matches the Chinese game's text encoding is untested - ask the player to try.
- Font size when a game font replaces Bender (Bald 2026-12-12: 7 / 8 came out ~1.6x / 2.3x). FORESKIN's Size -> zoom is
  calibrated for 18 px capitals (font 3 / Bender 27, 28). Game .fnt (BSA, base = box top to baseline, glow ~4 px on
  top): 1 Glow_Monofonto_Large line 31 base 25; 2 Monofonto_Large 31 / 24; 3 Glow_Monofonto_Medium 26 / 22;
  4 Monofonto_VeryLarge02_Dialogs2 36 / 28; 5 Fixedsys 25 / 18; 6 Glow_Monofonto_VL_dialogs 34 / 27;
  7 Baked-in_Monofonto_Large 36 / 30; 8 Glow_Futura_Caps_Large 52 / 47. Bender 27 / 28: 23 / 19.
  Fix: skin.ini [Fonts] Fit<n> (FontFit.gek, from Text.gek and StockStyle.gek, only fonts 1..8, only a skin that lists
  them - Vanilla unchanged). EFT: 0.86 0.82 1 0.69 1.2 0.78 0.69 0.42.
- Chinese in FNV needs a text plugin (multibyte text through fonts 1..8); our xfonts 27 / 28 are not hooked - so Chinese
  players must pick 1..8. Bald's profile has Bender Game Fonts (personal) over 1-4, 6-8: no CJK glyphs there, he cannot
  see Chinese without such a plugin + font pack. Per-text font fallback (non-ASCII -> other font) not done: a Text
  tile's font is fixed when built (would need a font channel per text); in a Chinese game nearly every text is Chinese
  anyway, so the font option is the switch.

## 2026-12-12 chat/eft-options: EFT options by widget (1.4.1)
- Options page grouping: there was only one header per file (Skin / Addon), so built-in B.O.N.E.R. sat with the rest.
  New kind heading (OptionN=- | Title | heading): editor draws a sub-header with a line, Options.gek skips it before
  the 5-part check, so it costs no slot / channel. Lines are scanned up to Option128 (editor and Options.gek).
- Enabled= is only a literal "0" check (Loader / VisXml) - options cannot switch it; use IfSetting (restart) or
  ShowWhen & Opt.X (live, but Immersive=0 turns ShowWhen off and the peek key shows it). ShowBelow / ShowAbove are
  ToNumber only. Pips LowAt is pasted into the colour condition, so LowAt=Opt.HpLow / 100 works live.
- ColorBy (gradients) took a palette colour by its numbers only: a palette entry @Opt.X failed ("cannot be read").
  PalCol.gek resolves @Name / @Name,alpha for Color and ColorBy (alpha used to be dropped), ColorBy links @Opt stops
  to _HSF+OptC<c> like the HUD word. That is why B.O.N.E.R. had IfSetting pairs for Hud / Custom colours.
- Opacity: every alpha already multiplies the fade channels of the widget and its parents (Color / ColorBy / Compass
  sHSFFm); OpaMul.gek appends <mul>(Expr of [Skin] Opacity)</mul> there, compiled once per formula (AuxVars
  *HSFOpaK / *HSFOpaX). No per-frame script; the tiles recompute only when the option channel changes. Compass.gek
  is at 23500 of its 23500 SIZE_OK (one log line shortened).
- Ntf<i>Age was "since it came"; a merge / repeat refreshes Left and Ratio only. Age now restarts there too (NotifyMsg),
  so a skin's shorter card time (ShowWhen Ntf<i>Age < Opt.NtfSeconds) holds merged cards. No skin used Age before.
- d2 drum (blank / 1, ClkRoll12H1): make_tex.py --d2, only d2_* copied (d3 / d6 regenerate within 1/15 alpha of the
  shipped ones - PIL rounding).
- skin.ini is CRLF: an edit script that splits on \n and writes bare \n leaves mixed endings (fixed in 413a7c3).

# 2026-12-12 Image-load bench result (chat/img-bench fe5d629, run twice 22:33 / 22:44, test BSA active)
- 30 tiles each, timed at the inject (a visible tile's picture is read inside InjectUIComponent):
  (a) one 4 KB picture 30x ~0 a tile; (b) 30 different 4 KB loose ~1.9-2.4 ms; (c) 30 different 812x456 DXT3 370 KB
  loose ~43 ms (~8.5 MB/s); (d) 30 different 4 KB from a BSA ~0.9 ms. The cost follows the file size; a loose file via
  MO2 adds ~1.5 ms over a BSA; sprite sheets would only save the per-file part.
- The first-load hitch (skin EFT ~4.3 s) is mostly script (Frame ~1 s, Gen compile 0.43 s, widget building); only
  4 posture pictures load in it. Shrinking pictures mainly helps the flip-book drain after the load.

# 2026-12-12 S.H.A.F.T. 2.0: six figures in one addon / in the EFT skin (chat/shaft-figures from chat/eft-options b336645)
- Figures (folder = option value, no spaces): SHAFT (was Smooth, 24 fr), Operator (Operator Smooth Classic, 12 fr,
  tone layer), VaultBoy (Vault Boy Smooth Classic, 12), SHAFTClear (Smooth Clear, 24), OperatorClear (Operator Smooth,
  12), VaultBoyClear (Vault Boy Smooth, 12). Old 9-frame SHAFT / Operator / VaultBoy dropped (user 2026-12-12 22:54).
- Folder option like B.O.N.E.R.: ShaftFigure | folder | config/FORESKIN/Addons/SHAFT/figure, figure.ini (EFT:
  config/FORESKIN/Skins/EFT/shaft/figure). figure.ini [Figure] Size, Frames, Crouch, Down, Back, Line, Tone, Off;
  the widgets read them with [Ini:...] (IniGet -> IniSub: Size, Frames, Frame, Texture). NOT in Color (Icon registers
  the Color key for live colour and may read it again raw) and not in a Rect's Size (Rect.gek reads GetINIString) -
  so the root Rect is a fixed 270x152 and the layers anchor BottomLeft (they grow up/right with Scale).
- Layers a figure lacks are not built: IfSet.gek (2026-12-12) fills [Opt.] / [Ini:] in IfSetting first and compares a
  key without a colon as it is: IfSetting=[Ini:...:Figure:Tone|0]=1. Enabled=0 would still build the widget (hidden,
  the editor can switch it on), so it does not save the build.
- Options: ShaftFigure (SHAFT), ShaftShow Always/Combat/Weapon (root ShowWhen with Opt.ShaftShow, FadeIn/Out),
  ShaftColors Skin/Hud (Line/Armor/Helmet and their ...H twins by IfSetting), ShaftOff (faint pieces, Clear figures),
  ShaftSize 50-200 (Scale=Opt.ShaftSize on each layer). Back layer alpha 140 for all (the Clear shadows were 150).
- Pictures: tools/img_shrink/shaft_figures.py, 1.5x the shown size at 1440p, DXT5, Lanczos (ImageMagick):
  396 pictures, 35 MB per copy (the six old addons: ~128 MB). Widget block: tools/img_shrink/shaft_block.py addon|eft.
- EFT [Skin] Includes lists every old S.H.A.F.T. folder name too, so an old figure addon still installed is not drawn.

# 2026-12-12 chat/load-trim (from chat/bank c1e992d): first-load trim A + B (BUILT, NOT RUN)
- Second-opinion study (same day, read-only): of the 4317 ms single-frame build (EFT + CONDOM + SACK), ~780 ms is
  loop overhead outside the widget scripts and much of Frame's "rest" 552 ms is repeated ini reads (~0.4 ms each
  through MO2): IfSet.gek read IfSetting= with GetINIString for every section (~500 sections, Loader already had the
  section array) and read the file for Options: conditions only to throw the value away; Frame.gek read [Prompt] Rows
  on every call (306); Bar.gek (~15 keys) and Rect.gek still read key by key; Pal.gek 2 reads per palette colour while
  addons build. Gen: ~170 KB of zGen source compiled in 427 ms (~2.5 ms / KB, so fewer bigger chunks would not help; a
  cache across sessions saves only the ~35 ms of writes, CompileScript must compile again every game session).
- A (read trim): IfSetA.gek (Loader / Addon; IfSet.gek stays for StateReg) takes IfSetting= from the array and skips the
  Options: read; IniOnce.gek = GetINIString through the load cache (XcGet / XcPut, key "ini|file|Section:Key", value
  "|" + text so an empty one is cached) for Frame's Prompt:Rows and Pal.gek; Bar / Rect read their section once and
  their keys through IniGet.gek (no Bar / Rect key in any repo skin / addon or CONDOM dev uses [Opt. / [Ini:, so
  IniGet's IniSub does not change anything there). [Debug] NoReadTrim=1 (HSFXc/_rt) = all of it as before.
  NOT done: passing the section array into Text / Icon / Pips / Frame / VisXml / Layout (5 reads a widget -> 1, est.
  250-350 ms): Frame.gek is at 20977 of gek_lint's 21000 bytes and Loader at 20943, and the DLL calls Layout with 2 args.
- B (Gen deferred): Gen.gek still writes every zGen file at the load (and zGenCheck / _gp there - Foreign needs it),
  but with HSF_Skin/HSFGq/_on 1 GenTxt / GenReg skip their compiles and leave chunk counts in HSFGq/_c<Kind>, Gen leaves
  slot counts in _n<Kind> instead of the HSFReg flags; GenDrain.gek (main loop, game mode, every frame, registered by
  Gen at every load while _fin is 0) compiles one file a frame, Text, Hold, Fade, Change, parts then driver, and
  swaps a kind (HSFReg _g? flag + _ts / _hs / _ds / _gs + callbacks) in one call only when all its files compiled -
  the generic ticks (Loader registers them before Gen) run until then. A save loaded mid-way: Loader re-registers the
  generic ticks, Gen swaps the done kinds again and starts GenDrain again, which goes on from _k / _i. Log:
  "gen: zGen<K> runs instead of <K>Tick (compiled after the load ...)" and "gen: deferred compiles done - N files in
  F game frames, T ms after the load (S ms of it in this script), longest game frame meanwhile M ms".
  [Debug] NoGenDefer=1 = compiled in the load frame as before.
- Expected (estimate): 4.3 s -> about 2.9-3.4 s for the load frame; ~32 later frames +10-15 ms each (overlapping the
  flip-book drain).
- 2026-12-13 00:06 IN GAME (deployed from chat/load-trim-dev 098ed05, owner "feel bit faster"): 206 widgets, 1 skipped,
  the 150 warning lines identical to the load before; total 3917 -> 3309 ms (skin widgets 1881 -> 1740, addons 1419 ->
  1403, Gen 466 -> 34); load frame 3370 ms; "deferred compiles done - 32 files in 32 game frames, 2469 ms after the load
  (488 ms of it in this script), longest game frame meanwhile 177 ms" (overlaps the flip-book drain, its longest frame
  143 -> 217 ms). A saved only ~140 ms (Bar 279 -> 224, Rect 109 -> 99, Layer 127 -> 84, Color 58 -> 30): the repeated
  ini reads were not the big cost - InjectUIComponent (~890 ms), Frame, VisXml and the CONDOM addon (1.4 s) are.

## 2026-12-13 chat/addon-defer: first-load trim C - addons built after the load frame (built, untested)
- Why: after A + B the first load was 3309 ms in one frame; the addons (S.H.A.F.T., B.O.N.E.R., C.O.N.D.O.M. ...) are
  ~1.1-1.4 s of it. The skin's widgets, its state layouts, the ticks, StockStyle and HideStock stay in the load frame.
- Addon.gek split (same behaviour, still the NoAddonDefer path): AddonBeg.gek (BaseHeight, log, Options.gek, _sc = the
  addon's scale; returns it, 0 = no addon), AddonOne.gek (one section, the old ForEach body; returns made + 2 * skipped),
  AddonEnd.gek (StateReg at the addon's scale, the skin's _sc / _fx back, log).
- Addons.gek (deferred, the default): same list and filters ([Addons] X=0, [Skin] Includes); an addon without
  BaseHeight is left out at once, so HSFEd/_al ("|,A,B", the editor DLL's snapshot reads it) is written in the load frame
  and right. Queue tile HSF_Skin/HSFAq: _a0.._a63 "|" + name, _n, position _i (addon) / _s (0 = not begun, else next
  section + 1), _asc / _ssc addon / skin scale, _mk / _bd this addon's counts, _tm / _cnt / _ls totals, _bm budget ms,
  _pf the skin file for Pal.gek, timings _t0 _tl _gf _mx _ms _sx, LoadEnd's arguments _skn _lw _lb _lm _ov, _on, _pend.
  More than 64 addons: the rest are not loaded (logged; NoAddonDefer=1 loads them all). Returns 1 when queued.
- AddonDrain.gek: per game frame AddonBeg / AddonOne / AddonEnd steps until AddonBudgetMs is spent (at least one widget);
  GetINISectionNames once per addon per slice; skin _sc / _pf / _fx / _fk put back at the end of every slice (the
  per-frame scripts read _sc). After each AddonOne LoadXc.gek 2 zeroes the faders registered since HSFXc/_fz0 (the
  skin's are zeroed by Addons.gek's LoadXc 2 in the load frame; LoadXc 0 now starts at _fz0). When done: the "addons: N
  loaded" line, HSFXc/_pa += the time in AddonDrain, LoadEnd.gek 0, BootEnd.gek 1, _pend 0, the timings line.
- Loader.gek: Gen / Foreign / the "skin loaded" and load-times lines / LoadXc 0 moved to LoadEnd.gek (phase times via
  HSFXc _pw _ps _pa _pk _py); with the queue it stores LoadEnd's arguments on HSFAq and logs "load frame done in". A load
  with the skin kept and HSFAq/_pend 1 registers AddonDrain again and skips LoadEnd. Boot.gek: BootEnd.gek (ready
  channel, FlipDrain, ReloadKey / Hotkey, EditTick) unless _pend - then AddonDrain calls it.
- C.O.N.D.O.M. Boot.gek (5 s after a load) set the crack widgets' _so only if they existed: now waits (1 s, 30 tries)
  for _HSF+SysIsSkinReady 1 (branch chat/condom-ready).
- Not verified: the editor DLL's snapshot (TakeBuiltSnapshot, once HSFReg exists, checked every 120 loops) may read
  Generated/colours.txt before LoadXc 0 flushed the addons' lines (editor colour names of addon widgets); the
  "state layouts: N widget(s)" line is logged in the load frame (without the addons'); StateTick picking up addon
  layouts registered later (HSFSt/_dirty); timings.
- In game 2026-12-13 00:55 (EFT, CONDOM + SACK): load frame 1723 ms (was 3309), longest game frame 1798 (3370), addons in
  101 game frames, done 4784 ms after the load frame (2470 ms in AddonDrain, longest slice 172 ms = one CONDOM widget,
  longest game frame meanwhile 115 ms); same widget / warning counts. Found: (1) the profile runs CONDOM from the copy
  inside FORESKIN (dev) (the CONDOM dev mod is off) - the ready wait went there 00:59; (2) the editor DLL's snapshot came
  ~3 s after the load, mid-build (251 widgets, 280 colour slots; 308 at editor open) - the skin's colours.txt lines are
  now written in the load frame (LoadXc 3) and chat/editor-snapready makes the DLL wait for _HSF+SysIsSkinReady;
  (3) the "queued" log line printed the last addon's BaseHeight as the budget (fixed).

- 2026-12-13 TileImage crop maths (decomp Tile_UpdateTile): ids cropx 4032, cropy 4031 (aliases of cropoffsetx/y), zoom
  4024. With zoom >= 0 the texture is px*zoom/100 tile units, u0 = cropx / that, visible = width / that; crop/width/height
  changes only set flag 0x10 (cheap UV update). FlipSheet.gek uses it: zoom = width*100/frameW, cropx/cropy from the frame
  index with mod/div/floor. Vanilla Default Heap is fixed 500 MiB + 132 MiB pools; the owner's own 2026-11-25 crash log
  without FORESKIN already showed 441/500, FORESKIN uses ~6 MiB heap (textures are outside it).
# 2026-12-12 (chat/bank): B.A.N.K. feasibility + BANKPROBE round 1 (in game, Chet, Goodsprings)
- Engine price (decomp bartermenu.cpp BarterMenu_GetSortValue 0x0072ED00): value = GetStackRecordValue (= ShowOff
  GetCalculatedItemValue: condition + weapon mods); buy = value x buyMult x (1 - disc/100) x perk EP17, rounded,
  max(.., value); sell = value x sellMult x (1 + disc/100), no perk, min(.., value). disc = ShowBarterMenu N (+0x88).
- IN GAME: JIP GetBarterPriceMult 0 / 1 = the open menu's buy / sell mult (2.5 / 0.15 at Barter 0 = GMST formula).
  GMSTs at menu open were 2.5 / -1.0 / 0.15 / 0.45, NOT the esm values (1.55 / -0.45 / 0.45 / 0.45) - something sets
  them at run time (NS / EDGE guess). So read the mult from the open menu.
- GetMenuTargetRef 1053 = the merchant. GetBarterGoldAlt = merchant caps + its container's (48 + 500); GetBarterGold 0.
  GetMerchantContainer works. GetCalculatedItemValue on an inventory ref: -1 for a quest item (Chet's Journal).
- InjectUIComponent "BarterMenu" works (IsComponentLoaded 1). Its rect's mouseover trait read -999 (missing);
  GetCursorPos works in the menu -> own hit test like S.A.C.K. HUDMainMenu visible 1, FORESKIN root visible 0.

# 2026-12-13 22:44 (chat/bank): B.A.N.K. sounds silent in BarterMenu
- Snd.gek called `PlaySound rHSFS` (no 2nd argument): nothing heard while the trade menu was open. Fix: `PlaySound rHSFS 1`
  (2D / UI sound), the way menu mods do it (Dialogue History OnButtonDown.gek, Character Build Presets: `PlaySound UIMenuOk 1`).
  22:56 Bald: sounds work in game with `PlaySound x 1`. Debug=1 logs "bank: sound <kind> - played <formid>" per sound.
- 2026-12-13 B.A.N.K. smooth scroll (Bald: "can it be a smooth real scroll?"): grid traits _sc (view, rows, fractional),
  _tg (target), _pg = Floor _sc, _fo = (_sc - _pg) x cell. Scroll.gek (every frame from Tick) eases _sc 35 % a frame
  towards _tg, re-packs (Page.gek) only when _pg changes, writes _fo. Page fills 14 rows and gives each slot _cy / _ch;
  the frame's formulas move and cut cells, slot lights, inner row lines and the hover frame (_hy / _hh) by _fo, hide a
  slot wholly outside (_on x (_h > 0)) and show a picture only while it is wholly inside (no image crop used).
  Wheel = 2 rows a notch (as before), thumb drag sets _sc directly. UNTESTED in game: FNV formula recompute cost per
  frame (~1500 traits per grid while moving) and me() / lt / gte support in our tiles.
- 2026-12-13 smooth scroll, pictures cropped at the view edges (Bald: "cover by mask?"): image tiles DO crop. Evidence:
  VUI+ Menus/Prefabs/VUI+/cropratio.xml (read only): at a fixed zoom an image shows its texture at filewidth x zoom/100
  units, cut to its width / height, cropx / cropy (units) move the texture; filewidth / fileheight are read from a
  child image with the same filename; operators may hold operators. Our picture I: zoom = min(_iw/fw, _ih/fh) x 100
  (keeps the shape, centred), y = max(0, _py), cropy = y - _py, height cut to the cell's _h. No masks needed.
  preview.py now renders zoom / cropx / cropy, filewidth / fileheight and nested operators. UNTESTED in game.
- 2026-12-14 B.A.N.K. sounds (Bald: "a bit of interaction still lack of sfx"), all vanilla, PlaySound x 1 (Snd.gek):
  | interaction | sound |
  |---|---|
  | BUY / SELL tab click (also the active one) | UIMenuOK (was UIMenuTab: silent, see below) |
  | filter click | UIMenuPrevNext |
  | search box / its X click | UIMenuOK (was UIMenuFocus = the hover tick) |
  | scroll thumb grabbed (press on its strip) | UIMenuOK |
  | clear-deal click, LEAVE click | UIMenuCancel |
  | refused (deal empty / caps short / weight) | UIActivateNothing |
  | DEAL! done (click or Space), player gets / pays caps | ITMBottlecapsUp / ITMBottlecapsDown |
  | drag start | the item's pick-up sound, else UIItemGenericUp |
  | drop into the deal / back out / right-click remove | the item's put-down sound, else UIItemGenericDown |
  | drop where nothing happens | UIItemGenericDown |
  | hover a new item (not while dragging) | UIMenuFocus (HoverSounds) |
  | cursor reaches BUY SELL DEAL! LEAVE clear, or a filter | UIMenuFocus (HoverSounds) |
  | wheel notch that moves a grid | UIPipBoyScroll (HoverSounds) |
  | search: a key typed / Backspace | UIHackingCharSingle |
  | search: Enter | UIHackingCharEnter |
  Sounds=0 turns all off, HoverSounds=0 only the hover / scroll ticks. Opening the menu keeps the game's own sound.
  The new sound forms were found by EditorID in FalloutNV.esm; not heard in game yet.
- 2026-12-14 click sounds (Bald: "click btn need to got sound too"): FalloutNV.esm SOUN FNAM (read with a small
  parser): UIMenuTab = fx\xxx_placeholder_silence.wav (silent - the BUY / SELL clicks), UIMenuFocus and UIPipBoyScroll
  = ui_menu_focus.wav (the hover tick), UIMenuOK = ui_menu_ok.wav, UIMenuPrevNext = ui_menu_prevnext.wav, UIMenuCancel
  and UIActivateNothing = ui_menu_cancel.wav. Clicks now: tabs / search boxes / X / thumb UIMenuOK, filters PrevNext,
  clear and LEAVE Cancel, DEAL! and Space with an empty deal UIActivateNothing (was silent), deal done the caps sound.
- 2026-12-14 trader SEARCH box (Bald: "add search to trader too"): tiles TrQ / TrQt / TrQx (+ TrQueryRim / Line) copy
  the stash's, layout TSearchX/Y/W/H (*BkLy 52 - 55; W 0 = none, style C). Search.gek takes { op, side } (0 = the
  focused one); query *BkQ stash / *BkQT trader, focused side *BkSS; focusing the other box lets the first go.
- 2026-12-14 equipped items left out of the stash (Bald: "dont display the equiped item"): a worn / held entry is its
  own inventory reference (GetAllItemRefs gives one per extra-data list); xNVSE IsEquipped on it ("returns 1 if the
  calling object is currently being worn", nvse_1_4.dll; Pip-Boy UI Tweaks GetModStats.gek uses rWeap.IsEquipped).
  Pack.gek skips such refs on the stash side, Move.gek never moves one - a sale never unequips. Untested in game.
- 2026-12-14 M9 right-click menu (Bald picked from the coordinator's list: whole stack, amount, inspect, the same on
  SELL, change amount in the deal, REMOVE): static tiles Ctx (3 rows) / Amt (name, amount, OF max, 1 HALF ALL OK) /
  InfPin, depth 80; Ctx.gek (state BANK/_cx 0 / 1 menu / 2 picker, data *BkCx, enabled rows *BkCxE). Tick.gek owns
  the right press now (_rq; Drag.gek's right-click-removes moved into the deal menu's REMOVE), calls Ctx op 1 first
  each frame while open and drops the click / wheel when it took them. Partial add: Tray op 1 reads *BkAq (the
  source cell is still dimmed whole and shows its full count); Tray op 5 sets a deal row's count. INSPECT pins the
  info panel (BANK/_pin, Info.gek side + 10); any click, right press, Space or tab switch un-pins. The picker takes
  1-9 0 / numpad digits / Backspace / Enter with DisableKey while open (only keys not already disabled). Untested.
  Owner fixes 21:4x-21:5x: an AuxVar array only grows by appending (*BkCx index 8 written before 6 / 7 was dropped:
  the menu read 0 rows, "cant click"); a sub-rect without <depth> puts its depth-1 images level with the parent's
  depth-1 backing (the picker's button bars were hidden): sub-rects at depth 2; a purely numeric XML <string> ("1")
  shows nothing - write it from script. The picker is now Bald's Tarkov split dialog (300 x 124: title + X, slider
  with click / drag, - amount + "/ max", cap + price, HALF / ALL / OK); gen_frame.py AMT_* and Ctx.gek's hit tables
  must agree.
- 2026-12-14 INSPECT window (Bald's Tarkov inspect crop; he chose the big-picture version, 3D later / maybe never):
  static BANK/Isp (depth 70, under the Ctx popups at 80) - title (glass glyph, name, dark red X), path + weight, the
  S.A.C.K. picture centred on istripe.dds (make_hatch.py --inspect, 1 texel a unit so the stripes stay at 45 deg),
  16 rows K0-K15 in two columns (Info.gek side + 10 -> InfRow.gek panel 1; Info returns the row count), a
  description when JIP GetFormDescription gives one (IspDsc.gek: markup taken out, ~330 chars). Isp.gek op 1 each
  frame (X, title drag kept inside the frame; returns 1 over the window and Tick then drops click / wheel / right
  press and sets zone 0, so no hover under it), op 2 open, op 3 close. The slot mask is NVSE GetEquipmentSlotsMask
  (there is no GetBipedSlotMask: Isp.gek failed to precompile, "no window out"). Tile paths ignore case: a child
  named "X" made "Isp/x" name that child (GetUIFloat -999, SetUIFloat did nothing) - the window could not move.
  Never name a child x / y / width / height or after a trait a script reads. Closed by X, Esc / pause, a tab switch,
  DEAL! (Deal.gek, also Space via Ctx op 4). The pinned info panel (_pin, InfPin) is gone. Untested in game.
  3D feasibility (read only): TileImage holds an NiTexture* at +0x3C (fnv_decomp bsmenu/tileimage.cpp) and
  UpdateTileImage pulls from a BSRenderedTexture, so a DLL could render a NiNode into a texture and set it on Isp/I;
  XML / script alone cannot. No item-inspect mod is installed (the "* Inspect" mods are weapon animations).

### INSPECT 3D model (2026-12-14, Isp3d.gek)
- Owner request 14:44 ("換成可以轉的 3D 模型"). Same engine pieces as Item Inspect Menu (Nexus 97721), own code, not
  required: JohnnyGuitar's camera overlay reference `JG_CameraOverlayRef_<mode>` (johnnyguitar.dll builds the name
  with "%s_%s%s": modes PreUI / PostUI / PreIS / PostIS, "_O" suffix = the ortho camera). IIM uses PreUI and hides
  the menus; B.A.N.K. uses **PostUI** (drawn after the menus) so the trade menu stays and the model sits over the
  window's picture area - no see-through hole, no blur. It also draws over tooltips / popups that overlap it.
- Nodes on the overlay ref: BankIspR > BankIsp (place + pitch, SetNifRot method 0) > BankIspYaw (yaw) > BankIspOff (minus the
  GetNiBound centre) > AttachModel of the world model (apparel: GetBipedModelPath 2 = male ground model). Two single-
  axis nodes instead of IIM's quaternions (its Q*Ex commands come from a plugin we do not require).
- JG source (carxt/JohnnyGuitarNVSE, JG/internal/JG/Features/CameraOverlay.cpp): the overlay camera is a fixed
  85 degree frustum - half-height tangent 0.75 x tan 42.5 (0.687) at any aspect, half-width that x aspect, near
  0.001, far 10000, looking +Y with +Z up. (First try used fDefaultWorldFOV as the half width: model 25 % small,
  pulled towards the screen middle.)
- Lighting: iJG_Overlay_OverrideLighting is a bit per overlay: 1 PreIS, 2 PostIS, 4 PreUI, 8 PostUI (IIM's 5 =
  PreIS + PreUI - with it our PostUI model was near black). iJG_OverrideLightingValues bits: 1 sun diffuse colour,
  2 ambient, 4 sun direction (column 0 of the sun's rotation, unitized, world space). The overlay root renders
  with its parent's world rotation (= the game camera), so a camera-relative light needs the world direction:
  BankIspL (a child of BankIspR set to the camera-space direction) world place minus BankIspR's, every frame
  (GetNifTrans mode 1 - assumed world; the 4th frame logs it). Both switches back to 0 on remove.
- Removed (Isp3d op 4) on: X / Esc-pause / tab / DEAL / another inspect (all Isp op 3 or op 2), LEAVE (Tick), the
  tick stopping, the BarterMenu close event (Close.gek) and Boot (load). Isp op 1 shows the flat picture again when
  the node is gone.
- Owner fix 15:10 ("keep it in window"): the overlay camera draws to the whole screen, so a zoomed model spilled over
  the grids. FORESKIN.dll FORESKIN:BankIspPort (branch chat/bank-ispclip, from chat/editor-snapready e4c41e4) finds
  NiCamera "JG_OverlayCamera" (scene graph 0x011DEB7C > child 0 = camera root > "JG_CameraOverlaySceneRoot" >
  camera) and sets m_kPort (+0x100) and the frustum (+0xDC) to the picture area's part of JG's own values; restored
  by FORESKIN:BankIspPortOff (Isp3d op 4, every close path). Isp traits _vp _vl _vr _vt _vb _vok. Without the event
  (_vok 0) the zoom stops at 1.15 and there is no pan. NOTE: while cut, other users of that camera (Item Inspect
  Menu) would also be cropped - they never run at the same time as our window.
- RELEASE DEPENDENCY: B.A.N.K.'s INSPECT clipping needs FORESKIN.dll with FORESKIN:BankIspPort / BankIspPortOff
  (branch chat/bank-ispclip b56058e, DLL 01a8a6212af596c2, on top of chat/editor-snapready e4c41e4). The next
  FORESKIN release must ship a DLL built from source that includes it; with an older DLL the model only zooms to 1.15x.

## 2026-12-15 B.A.N.K. item pictures without S.A.C.K. (S.P.E.R.M. output in its own folder)
- Owner's choice: S.P.E.R.M. writes to its own folder - config\FORESKIN\SPERM\items.ini and textures\FORESKIN\SPERM\*.dds,
  MO2 mod "S.P.E.R.M. Item Pictures" (was "S.A.C.K. Local Icons" at Addons\SACK\items_local.ini + Local\) - and no
  mod upload ships premade pictures anymore (S.A.C.K. drops items.ini + Items\; branch chat/sperm-pack).
- Pack.gek lookup (EditorID, then Fid<form id>): FORESKIN/SPERM/items -> Addons/SACK/items_local (older S.P.E.R.M.
  output) -> Addons/SACK/items (older S.A.C.K. installs) -> Pip-Boy picture. sHSFDir now holds the whole folder.
  Same order in S.A.C.K. Fill.gek / ShortName.gek (chat/sperm-pack).
- ItemCat.gek copied into BANK\ (Pack compiled SACK\ItemCat): B.A.N.K. no longer needs S.A.C.K. at all; S.A.C.K.'s
  addon.ini [Palette] is still read when present (SackCol.gek), else built-in cell colours.
- Release: B.A.N.K. requires FORESKIN (next version, the BankIspPort DLL) + S.P.E.R.M. for pictures; S.A.C.K. optional.

## B.A.N.K. hover over the grid lines (2026-12-15 13:17Z)
- Bald said "要" to making the #605B5C hover cover the grid lines like S.A.C.K. Hv (trader, stash, deal drop mark) depth 5.1 -> 5.45: over the slot light (5.3) and lines (5.4), under the item outline (5.6) and picture / price / count (6+). Style C unchanged.
- 2026-12-15, owner "need description to inspect, both bank and sack": IspDsc.gek is now the S.A.C.K. file
  (same but for its header line): Config/FORESKIN/Descriptions/items_local.ini then items.ini ([Desc]
  EditorID=text, not shipped) -> B42 Descriptions (Config/B42Descriptions/<plugin>/<0..4>.ini [All], as Item
  Inspect Menu reads it) -> GetFormDescription -> an auto line from the item's kind. Never empty, so the block
  under the stat rows always shows; Isp.gek sizes it from D/height (estimate 17 per 75 characters when < 10).
# S.P.E.R.M. 1.1 - weapon icons for the player's load order (chat/sperm-weapons, 2026-12-05)
- tools/sperm/weapons.py: WEAP of every active plugin (esm.weapons: anim type, non-playable flag), minus the batch
  EXCLUDE lists; draws Weapon\{Right,Left} (BC2 silhouette) + WeaponDetail\{Right,Left} (bw_ink, BC3) per EditorID
  into the MO2 mod "FORESKIN Local Weapon Icons" (or Data). Cache _sperm_weapons.json: VERSION | model source + mtime
  | overrides. --what all|items|weapons. The game's own weapons are drawn too (a replacer's model shows).
- The user's profile: 781 weapons, all drawn (2 cores: ~0.5 s a weapon, three renders each).
- Fixes found on mod weapons: uint16 triangle indices overflowed when shapes were joined (numpy 2) -> int64; NaN UVs;
  laser beam shapes (Laser / LaserBeam / Beam, e.g. Another Millenia's 1911 / Glock: 40 units in front of the gun)
  shrank the picture -> skipped; a weapon standing upright with the usual axes (height > 1.6 x width; not fists,
  grenades, mines) is laid on its two longest axes (Another Millenia RPG-7 is modelled along X, not Y like the
  game's launchers). The game's own pictures do not change (checked: 0 files differ); NVCamera / NVWeapMS22Camera
  pinned with axes in overrides.json.
- Known odd one: arcWeapTokarevUnique2 (a long bar). The test output is in HSF_dev_attic/incoming/sperm_weapons_test.
- build.py: WEAP now prefers the repo's own tools/weapon_icons (it took the old detail-icons worktree first).
  _dl (embeddable Python 3.12.8, numpy 2.5.5, Pillow 13 wheels) copied from FORESKIN-wt/sack. SPERM-1.1.zip 30.9 MB
  -> HSF_dev_attic/release/sperm-1.1/. NOT run on Windows.

# S.P.E.R.M. 1.2 - sizes from anchor items, one cartridge per ammo (chat/sperm-sizes, 2026-12-12)
- Owner 2026-12-12: Nuka-Cola 1x2, 10mm pistol 2x1, hunting rifle 6x1, anti-materiel rifle 7x2 (at least 2 rows);
  ammo = our own cartridge models ("C").
- tools/item_icons/sizes.py + sack/config/FORESKIN/Addons/SACK/sizes.ini: cells = round(a * size^p), a / p fitted by
  least squares in log space to each [Anchor]'s LONGER side (the AMR's 2 rows are pinned, not fitted - with its
  15.6-unit height in the fit p drops to 0.75 and stimpak / 9mm / books grow to 2 cells). Vanilla fit: a 0.1210,
  p 0.875; the owner's load order (Nuclear Sunset) 0.1283 / 0.865. Cap 7x4. [Anchor] / [Size] / [SizeByName] exact;
  upper-body armour still at least 2x2 (else body armour is 3x1). Ammo always 1x1. S.P.E.R.M. reads app\sizes.ini then
  sizes_local.ini next to SPERM.bat (never written) or --sizes.
- tools/item_icons/cartridge.py: lathe meshes (rim / extractor groove, straight or bottleneck case, tangent-ogive or
  round / flat nose, HP dimple, AP black / incendiary blue / explosive red tip, junk = dull brass + lead, surplus =
  steel case; shotgun shells: brass head + hull - 12ga red, 20ga yellow, slug green, magnum black, dragon orange...;
  25 / 40 mm grenades: alu case + olive body + band). Flat colours via shape['color'] / ['spec'] in shade_sperm
  (other items unchanged). Poses tried: upright, diagonal, lying - diagonal used (fills a square cell, reads as a
  round). Mapping: boxes / packs / caseless keep their model; "AxB mm" names -> ours when close (9x19, 5.56x45,
  7.62x51, 12.7x99, 10x25) else made from the numbers; then name rules; then inch calibres (".338 Lapua", ".40 S&W",
  ".30-06", ".50-70") made from the diameter + a word. Owner's load order: 217 single-round AMMO as cartridges, 55
  calibres; the rest (energy, missiles, darts, boxes, caseless, 2mm EC) keep their model.
- The game has NO single-round model (only boxes, piles of empty cases = the hand-load case MISC items via AMMO DAT2,
  and ejected empty cases). AMMO DAT2's projectile is empty for every bullet calibre.
- sperm.py: picture keys 'cartridge:<cal>:<var>:<pose>' next to mesh keys; the cache keeps each picture's drawn size
  ('drawn', PICVER p2) - a picture drawn at another size is drawn again; measurements are kept. Second run on the
  owner's profile: 79 new measured, 81 drawn, 8 s. FIX: the 1.1 merge lost `import shortname` in run_items (NameError
  on any items run) - put back.
- Fill.gek: the sort starts at the biggest area there is (was 20); an item cut down to Cols / Rows keeps its picture's
  shape (letterboxed in its cells) instead of stretching. NOT RUN in game.
- tools/item_icons/sizes_preview.py -> _work/sizes_grid.png (old vs new, 33 items in an 8x5 grid) and
  _work/sizes_diff.txt (132 weapons, 83 armour pieces change). Armour without a ground model (T-pose, ~85 x 113 units,
  e.g. 1st Recon armour) goes 5x4 -> 6x4.

## S.P.E.R.M. 1.2 round 2 - weapons face left, cartridges.ini, casing hint, armour cap (chat/sperm-sizes, 2026-12-12)
- Owner: "i want weapon to face left side". Every WEAP picture (S.A.C.K. item pictures only; the F.O.R.E.S.K.I.N.
  weapon HUD icons are not touched) is turned 180 deg about Z when its front points right - no mirroring, so text /
  scopes stay right-handed. Picture key 'wl:<mesh>' (left) or 'wr:<mesh>' ([Flip] EditorID=1 in sizes.ini /
  sizes_local.ini); batch.model_key() strips the prefix.
- Front of a weapon: the ProjectileNode's side along the long level axis when it is off-centre (> 10 % of the extent)
  and negative; else + along that axis (game convention: guns +X, melee / thrown +Y). Vanilla+DLC 366 weapons, 187 with
  an off-centre ProjectileNode: X+ 167, X- 1, Y- 16 (launchers: Fat Man, missile launcher, Tesla cannon, Red Glare),
  Y+ 3. The first rule (side the origin is nearer to) was wrong for launchers, bullpups and throwing spears.
  Checked by eye: 79 vanilla weapons (_work/weapons_left.png) + 48 random Nuclear Sunset load-order weapons - all face
  left. NVDLC01WeapKnifeSpearCleanHeated (NS) draws as a bare white bar (its model, not the turn).
- cartridges.ini (app, shipped) + cartridges_local.ini next to SPERM.bat (never written): [Map] EditorID=calibre|none,
  [MapByName] name=calibre|none, [Calibre] id=field=value ... (new calibres start from the base of their kind).
  The calibre spec is in the picture key (crc16), so an edit draws those pictures again.
- Casing hint: AMMO DAT2 offset 12 = the casing MISC item; its name is tried when the ammo's own name gives nothing
  (energy 'drained cell/tank' skipped). Owner's load order: 398 ammo, 285 with a casing, 0 extra cartridges - every
  round with a bullet casing already matched by name. Kept as a fallback for mods with odd names.
- [Max] TYPE=WxH in sizes.ini: ARMO=4x3 (T-pose armour was 6x4). Coordinator's suggestion - revertible.
- Full scratch run on the owner's profile (not MO2): 772 measured again, 825 drawn, 45 s, 2155 pictures.
- NOT done: shipped Items regenerated, zip, anything in game.

## S.P.E.R.M. 1.2 round 3 - cartridge pictures: metal, small parts, variants (chat/sperm-sizes, 2026-12-12)
- Owner asked "what is the very limit" of the bullets: the hard limit is the 84 px cell (= the screen pixels of one cell
  at 1440p); he chose metal look + wear + small parts ("1 2 3 first").
- batch.shade_sperm: shapes with 'metal' (cartridge.py only; every other item has 0 and shades exactly as before)
  reflect a made-up studio (_studio: soft box above, strip light left, darker floor) tinted by their colour; exposure
  is taken from the plain shading only (taking it after the metal made the shotgun hulls dark, taking it for the
  metal too blew the brass out). +-0.5/255 dither where metal is. Lathe uv = (around 0..1, height mm) feeds
  'look': wear (value-noise tarnish spots + dulling + per-vertex normal jitter = dents, seeded per calibre:variant -
  pictures are shared per calibre, so not per EditorID), ribs (shotgun hull), folds (star crimp - NOT visible in the
  diagonal pose, which shows the base end; kept for other poses).
- cartridge.py k3: primer cup + dark pocket ring (in the base, seen as a small dot at most), mouth crimp, cannelure
  on rifle bullets (on pistol noses it looked like stripes - rifles only), rim / groove bevels; soft point = copper
  jacket with a lead tip; tracer (new variant 'tracer') = green tip; surplus = green-lacquered steel; junk = dull brass
  with tarnish spots and dents; 12ga Coin Shot = bronze hull (was the slug's green).
- sperm.py: the 'drawn' stamp holds cartridge.VERSION only for cartridge pictures, so a new cartridge VERSION draws
  only the ~150 cartridge pictures again (it drew all 2155 before). Changing the stamp drew everything once (110 s).
- Previews: _work/cartridge_compare.png (16 rounds before / after, 1x and 3x), cartridges.png, ammo_all_1..4.png.

## S.P.E.R.M. 1.2 shipped set regenerated + SPERM-1.2.zip (chat/sperm-sizes, 2026-12-12 20:35, owner's "現在重畫並打包")
- Cartridge metal tone: owner picked "between B and C" of cartridge_dark_steps.png -> batch.METAL_TONE = (0.46, 0.84)
  (reflection strength, saturation), ~30 % darker than the first metal version. Cartridge VERSION k5.
- PITFALL: a one-number edit (0.80 -> 0.62, same file size) in the same second as the last run made Python use the
  stale __pycache__ .pyc - the before/after preview columns came out identical. Clear tools/item_icons/__pycache__
  (or wait a second) before comparing renders made by importing batch.py.
- batch.py --index: 2941 items, 1035 pictures (1 failed: fxnullexplosionart.nif, an effect), vanilla fit a 0.1210 p 0.875.
  Then touch _work/style2_since + 30 --part runs (all pictures drawn again, ~25 s each in parallel).
- sack/textures/FORESKIN/Addons/SACK/Items: 1037 files now (was 971 + 309 new = 1280 before cleanup); 309 added
  (weapons 'wl:' keys + cartridges), 92 changed, 243 no longer named in items.ini removed with git rm (git shows 218 D + 25 R).
- Spot check: hunting rifle 6x1, AMR 7x2, 10mm pistol 2x1, fire axe 5x2, missile launcher 6x2, throwing spear 7x1
  (all facing left), combat armour 3x2, T-51b 3x2, Nuka-Cola 1x2, stimpak 1x2, ammo 1x1 cartridges.
- tools/sperm/dist/SPERM-1.2.zip 30.9 MB (sha256 2cd5031fda9047d3), _dl copied from the sperm-weapons worktree.
- NOT RUN in game: Fill.gek, the new items.ini sizes, the pictures. Not deployed, not pushed, not uploaded.

## S.P.E.R.M. 1.2 fix - weapons were upside down (owner's in-game screenshot 2026-12-12 20:55)
- Cause: the "face left" turn rotated the camera 180 deg about world Z (h, u = Rz h, Rz u). sample.view(..., 'item')
  does not have world Z as the picture's up, so for guns that turn also flipped up/down: muzzle left but grips and
  scopes on top. I missed it on the preview sheets (looked only at which end the muzzle was).
- Fix: h = -h only (the camera goes half round the picture's up axis): left/right swap, up stays, the other side of
  the weapon shows, nothing mirrored. PICVER p3 so every picture is drawn again (the keys did not change).
- Checked upright + left: 79 vanilla/DLC (_work/weapons_left.png) and 60 random Nuclear Sunset load-order weapons
  (pistols grip down, scoped rifles scope up, launchers, heavy weapons, melee, thrown).
- Side finding: 1503 named items have no picture (Pip-Boy icon in S.A.C.K.): 1121 notes, 55 caravan cards, 32 keys,
  86 MISC quest items and 133 weapons without any model (creature / turret weapons, tokens) - nothing to draw. But 42
  WEAP have only MOD4 (unarmed: Brass Knuckles, Spiked Knuckles, Deathclaw Gauntlet ...WorldObject.NIF) and 15 ARMO
  only MOD3 (companion outfits) - batch.model_of does not use those; could be added.

## S.P.E.R.M. 1.2 - pictures from the other model fields (chat/sperm-sizes, 2026-12-12 21:15)
- batch.MODEL_FIELDS / model_field(): ARMO MOD2 (male ground) -> MOD4 (female ground) -> MODL (male worn) -> MOD3
  (female worn); WEAP MODL -> MOD4 (world model: unarmed weapons have only that). Never WEAP MOD2 (shell casing) /
  MOD3 (scope).
- An ARMO drawn from a worn model gets key 'wo:<mesh>': seen from the front (sample.view 'front') with the body's
  skin (textures\characters\...) left out - before, T-pose armour was drawn from behind with skin.
- Owner's load order: 39 items get a picture they did not have (27 unarmed WEAP from MOD4, 12 companion / mod outfits
  from MOD3), +26 pictures; 62 MODL-only armours (1st Recon, DamWar, hats, backpacks...) drawn again from the front.
  NSBOSFatigues (NSNPCs.esp, RedMenace\Clothing\BOS\FatiguesM.nif) still has none (model not found / not drawable).
  Odd data: WeapKnifeCombatCass has only a MOD4 = the brass knuckles world model, so it shows brass knuckles.
- Previews: _work/fallback_models.png (the 39 new), _work/worn_armour_front.png (the 62 redrawn). NOT deployed.

## S.P.E.R.M. 1.2 - borrowed ground models + [Model] (owner asked about Ulysses' Mask, 2026-12-12 21:32)
- NVDLC04HelmetUlysessNPC "Ulysses' Mask" (STAR TTW 2.esp) has only MODL Ulysses_maskface.NIF = his head + hair + mask;
  its face/hair textures are not under characters\, so the skin filter keeps them. The playable
  NVDLC04HelmetBreathingMaskUnique has MOD2 Ulysses_mask_GO.NIF. Other meshes in the load order: ulysses_mask.nif,
  NS 'Faces and Bodies' ulysses\ulyssesmask(go|npc).nif (_work/ulysses_mask_options.png).
- batch.borrow_models(items): ARMO with only a worn model takes the ground model (MOD2/MOD4) of an ARMO with the same
  name, same plugin first. Called by sperm.run_items, local.py and batch.jobs. Owner's load order: 5 items
  (Confederate Hat, Fedora, Joshua's Combat Vest NPC, Tesla Power Armor FX, Ulysses' Mask NPC) - _work/borrowed_models.png.
  Fedora borrows another "Fedora"'s SuitHat_Go (different hat colour) - a same-name match is not always the same item.
  -> borrow only from the same folder as the worn model (Fedora keeps its own Armor\\MysteriousStranger hat). Tesla
  Power Armor FX (Armor\\TeslaPowerArmor\\FXTesla.NIF = only the glow) then falls out: shipped sizes.ini [Model]
  ArmorTeslaPowerFX=armor\\enclavepowerarmor\\go.nif. Now: 3 borrowed (Confederate Hat, Joshua's vest NPC, Ulysses' Mask NPC) + 1 [Model].
- sizes.ini [Model] EditorID=<mesh path> (a leading meshes\ is taken off): any item's picture from that model; wins
  over the borrow.

### Made-up pictures for keys / notes / holotapes / caravan cards without a model (chat/sperm-sizes, 2026-12-12)
- tools/item_icons/generic.py (VERSION g1): flat meshes like cartridge.py, shaded by batch.shade_sperm; a face can carry a
  PIL-drawn image (shape['image'], looked up by uv - paper text, card faces, labels; new in shade_sperm). Picture key
  'generic:<kind>:<look>[:<card face>]', always 1x1 (r['generic'] set by picture_key; [Size] lines still win).
- Only when there is no model after every fallback (fields, borrow, [Model]). KEYM -> key (keycard when name/EditorID says
  key card / access card / pass / id card), NOTE -> paper (DATA 1 text, 2 image) or holotape (DATA 0 sound, 3 voice;
  loadorder/count now keep NOTE DATA as r['note']), CCRD -> card face, rank + suit read from the name (suits drawn as
  shapes, rank in Arial bold on Windows / DejaVu / Pillow's own font). Quest MISC, creature weapons, tokens: no picture.
- sizes.ini [Generic] Key=brass|steel|tag Keycard=white|blue Note=plain|old|clip Holotape=grey|olive|orange Card=face|red|blue
  (none = no picture); [Model] EditorID=none = no picture for one item.
- Owner's load order (MO2): 1208 items get one - 1095 notes, 26 holotapes, 55 caravan cards (all "... - Black Chip";
  the other caravan cards have models), 27 keys, 5 keycards. Test S.P.E.R.M. run on a copy of the last output: 7636 items,
  2234 pictures (was 6428 / 2177). Preview: tools/item_icons/_work/generic_items.png. Shipped items.ini NOT made again yet.
- Do notes show in S.A.C.K.'s grid at all? Untested (the game keeps notes in the Pip-Boy's Data tab).
- Deployed 2026-12-12 22:12 (owner's card 22:07), backup HSF_dev_attic/incoming/deploy-20261212-221201-sperm-generic.
  Pitfall: sizes.default_paths also reads sizes_local.ini in the folder ABOVE the app (= the SPERM folder for players).
  A test run with the app copied into the scratchpad picked up an old test sizes_local.ini there (NukaCola=1x3 anchor):
  1044 Local pictures came out at bigger sizes. Mirrored again from a clean run 22:14 (+57 pictures, nothing else changed).
  Run test copies of the app from a folder with no sizes_local.ini above it.

### Bobby Pin without a picture in game (owner, 2026-12-12 22:50)
- Lockpick (falloutnv.esm 0000000A, winning override Sweet Consumables.esp, MODL Clutter\BobbyPin\BobbyPinBox.NIF) HAS
  an index line and a picture (items.ini, items_local.ini Lockpick=b5cbd09b, the DDS is fine). So Fill.gek's lookup
  by GetEditorID fails for it in game. Likely cause (NOT confirmed by a log): the engine makes forms < 0x800 itself
  (hard-coded: Lockpick 0A, Caps001 0F, Fists 1F4, GasTrapDummy 1F6), and GetEditorID does not give their EditorID.
- Fix (untested in game): the index writers (batch --index, local.py, sperm.py) also write Fid<8 hex form id> for
  falloutnv.esm items with form index < 0x800 (batch.hard_id); Fill.gek tries "Icon:Fid" + Sv_Construct "%i" when the
  EditorID lookup finds nothing, ShortName.gek when GetEditorID is empty. Assumes %i gives 8 upper-case hex digits.
  Only Lockpick and Caps001 are named items of that kind in the owner's load order.
- In game (owner 2026-12-12 23:55, "it works", Verbose log): GetEditorID of Lockpick 0000000A returns "BobbyPin" (the
  engine's own name, not the plugin's EDID "Lockpick"); the Fid0000000A key matched (b5cbd09b). Caps did not log (found
  or not in the inventory). B.A.N.K.'s Pack.gek has its own EditorID-only lookup (lines ~305-320): needs the same Fid
  fallback (or the index could carry a BobbyPin= alias). Temporary log line removed again.

### Cartridge primer not seen (owner 2026-12-13)
- Not the shading alone: in POSE 'diagonal' (case tipped only 16 deg to the camera) the case head is nearly edge-on, and
  where it shows it faces down-left = the studio's dark floor in the metal reflection, so it comes out black.
- batch.STUDIO_CARD (a white bounce card low left in _studio; 0 = off) lights a head turned down-left to the camera;
  batch.EXPO_MAX caps the auto exposure for made meshes (a hull turned from the light was blown out red). Shotgun shell
  and 40mm grenade had no visible primer: now a nickel / brass cup with a dark pocket ring. Preview of poses (now,
  head 26 / 35 deg, mirrored, EFT-like Ry55 Rx-40) with the card: tools/item_icons/_work/cartridge_poses_v2.png.
  Defaults unchanged until the owner picks (then POSE + STUDIO_CARD 0.8 + EXPO_MAX 1.25, cartridge VERSION bump).

### Ammo easier to tell apart (owner 2026-12-13: "1,2")
- Short names (shortname.py): an ammo name's load - in "(...)", after a comma, or a load word at the end (".380 ACP
  JHP"); grain weights, FMJ and "Obsolete" left out - is kept when calibre + load do not fit one cell: "10mm AP" fits,
  ".308 Winchester (AP)" -> "AP", "5.56 NATO (SS109, AP)" -> "SS109 AP". Ammo boxes as their rounds. Control characters
  are taken out of every short name: many names in the owner's order start with \x07 x5 (a sorting mod) - 216 [Short]
  lines in the deployed items_local.ini carry them (shown as boxes?). Table: tools/item_icons/_work/ammo_short_names.txt.
- Cartridges k7: painted tips on 3/4 of a rifle nose (was 1/2), brighter tracer / incendiary / explosive paint; a pistol
  bullet painted / lead all over (only its side shows in pose 'head'); every pistol HP in a nickel case; a coloured
  primer ring by load (AP violet, HP red, tracer green, incendiary blue, explosive yellow); junk shotgun hull tarnished.
  Preview: _work/ammo_variants_compare.png (old k6 / new k7), _work/ammo_all_1..2.png (with the short names).

### Cartridge k8: calibre differences exaggerated (2026-12-13)
- Owner kept the k7 'head' pose (primer clearest) and wants loads told apart by colour, calibres by shape.
- cartridge.spec() now returns _exag(_spec(cal)): for pistol and rifle, case length/D, bullet-out/D and rifle neck/D
  are pushed away from a per-kind mean by power EXAG=1.6, clamped to x0.75..x1.3; rim width x1.6. Shells/grenades true.
  Key sig changes with it, VERSION k8.
- Every picture fills its tile, so absolute size (9mm vs .45) never shows; only proportions do. Still alike at 84 px:
  9mm/.45 ACP, 10mm/12.7mm, .38/.44 Spl/.45 LC, .357/.44 Mag, 25mm/40mm, 5.56/.308 (close).
- Previews: _work/calibre_compare.png (1x), calibre_compare_3x.png, ammo_all_1/2.png.

### Cartridge k9 inventory art (2026-12-13)
- tools/item_icons/cartridge.py sets fill, width and a metal tint per calibre. Mod profiles use a compressed scale
  and a stable tint. Loads keep the same proportions. The head pose and 1 x 1 slot are unchanged.
- batch.picture applies icon_fill to the padded tile before rasterising. Cartridge metal gets a strip reflection,
  a faint edge light and grain. Style and cache signatures for other items stay the same.
- Replayed 398 saved EditorID/name pairs from _work/ammo_short_names.txt without plugins or casing hints. 217 records
  selected the procedural renderer (55 calibres, 152 distinct DXT5 pictures). Upgrading a temporary k8 cache redrew
  those 152 only, leaving the 3 generic control images untouched. A second k9 pass redrew nothing.
- Local previews in tools/item_icons/_work/k9_compare.png, k9_variants.png and k9_inventory.png. Separate test build
  in tools/sperm/dist/SPERM-1.2-k9.zip. No live deployment or shipped Items refresh.

### Cartridge k10 (2026-12-13)
- Adjusted only the .50 MG inventory silhouette and tint after visual review. The k9 vs k10 cache replay changed
  the five .50 MG DDS outputs in the sample. The other 147 cartridge images and three controls matched byte for byte.
  The shared VERSION bump causes a one-time redraw of all procedural cartridges. A second pass drew nothing.
- Preview tools/item_icons/_work/k10_50mg.png. Verified tools/sperm/dist/SPERM-1.2-k10.zip against the tested app.

### Cartridge k11 - CaliberX and CaliberZL (2026-12-13)
- MOD_ART in tools/item_icons/cartridge.py adds 41 inventory styles based on existing silhouettes. Same-name items
  share an icon across mods. Matching uses display names and EditorID stems after local overrides and exclusions.
  The installed CaliberX has .32 ACP. The requested .32 S&W has its own style too.
- Tested both ESMs with stock/DLC and mod assets in a temporary output folder. Caliber.esm had 237 named AMMO
  records, zl_caliber.esm 81. Of 318 records, 274 used generated shapes and 44 retained game models. Three repeated
  EditorIDs in CaliberX resolve to the same pictures. Checked 315 index entries and 204 distinct 84 px DDS files.
  Reversing the plugins reused every picture. All 20 k10 base renders were byte-identical.
- Run python3 tools/item_icons/test_cartridge.py for alias, profile, variant and fallback tests without a game install.
  See _work/k11_calibers.png and _work/k11_compare.png for previews. No deployment or in-game test.

### Cartridge k12 (2026-12-13)
- Changed the 127x55 inventory template and visual weight, retaining the pale finish. The mod model is a box.
  The new single-item silhouette is an art choice. Preview in tools/item_icons/_work/k12_127x55.png.
- Compared k11 and k12 across 318 CaliberX and CaliberZL records. Only the three 127x55 DDS images changed.
  All 201 others were byte-identical. Five regression tests and reversed plugin order / warm cache checks passed.
  SPERM-1.2-k12.zip is a separate test build. No in-game test or deployment.
- k12 shipped (2026-12-13): batch --index changed 89 Ammo lines (new key sig = new picture id), so --part drew the 71
  new ids and the 71 old ones became orphans (git rm). No style2_since touch needed when a sig changes.
  Local Icons clean run: +153 -152 dds, 216 [Short] lines lost their \x07 sort chars.

## 2026-12-15 chat/sperm-pack: S.P.E.R.M. output in its own folder, no premade pictures in the uploads
- Owner: "put sperm output in its own folder, and mod upload no longer pack premade". S.P.E.R.M. writes
  config\FORESKIN\SPERM\items.ini + textures\FORESKIN\SPERM\*.dds into the MO2 mod "S.P.E.R.M. Item Pictures"
  (was "S.A.C.K. Local Icons": Addons\SACK\items_local.ini + Local\). First run takes over the 1.2 output once
  (take_over_old: cache + pictures copied, nothing drawn again); the old mod is skipped as a source like the new one.
- Lookup in S.A.C.K. Fill.gek (and B.A.N.K. Pack.gek, chat/bank 65aa684), EditorID then Fid<form id>:
  FORESKIN/SPERM/items -> Addons/SACK/items_local -> Addons/SACK/items -> Pip-Boy picture; sHSFDir holds the whole
  folder. ShortName.gek: shortnames -> SPERM/items -> SACK/items_local -> SACK/items.
- tools/package.py leaves sack/'s items.ini, Items\, sizes.ini, cartridges.ini out of the S.A.C.K. zip (286 KB now);
  the repo keeps them for the tools. Folders whose files are all left out are not written into the zip.
- 15 items of the old premade set had no picture in the owner's S.P.E.R.M. output. 9 are not in his load order at all
  (Nuclear Sunset / TTW: ammoFatMan instead of AmmoFatMans, ...; NVDLC02ArmorJGrahamHeadwrap is an NPC copy with no
  model) - never looked up in game. The rest were 2 models S.P.E.R.M. could not read, cached as FAIL and never tried again:
  - meshes\clutter\chems\jet01.nif (Nuclear Sunset BSA; Jet, Ultrajet, Dixon's Jet, Rocket, Spiked Ultrajet): the
    header's size of NiTriStripsData block 10 is 5992 bytes short, so block 11 was read inside the strips. nif.py
    checks that the header sizes end at the footer; if not, _fix_offsets() measures each geometry data block itself
    and moves the later blocks (kept only when the sizes then add up). 1 of 2232 models in his load order needs it.
  - meshes\nvdlc02\armor\daniel\nvdlc01danielhatgo.nif (STARS TTW; Daniel's Hat, Rustler hat): block 0 is BSXFlags,
    the scene root is block 1. Nif.root = the first node / shape; walk / shapes3d / projectile_node start there.
  Regression: 2019 already-measured models give the same sizes as before (only with the repo's tools/weapon_icons -
  with chat/detail-icons' render modules first on the path 14 anothermil guns differ, which is the harness, not this).
- sperm.py tries FAIL models again every run, and _sperm_failed.txt now lists models that could not be read too
  (with the EditorIDs left without a picture). Left: meshes\effects\fxnullexplosionart.nif (no geometry:
  AlienDisintegrationToken, AmmoNVArchimedesII) - Pip-Boy picture, correct.
- See-through shapes (owner: "sperm seems to ignore some texture", the Blood Draw Kit). NiAlphaProperty with blend on
  (flag bit 0), test off (bit 9) and a normal destination factor was cut at texture alpha 0.5 like an alpha-tested
  shape: the bag (alpha 0.35-0.5 around a 1.0 label) got holes, poster glass hid the poster (frame empty), Nuka bottles
  and the Space Suit helmet fell apart. Now (batch.see_through): drawn a second time without those shapes, same framing;
  where something is behind a see-through surface it shows through by (1 - alpha), where nothing is (the dark grid) the
  surface is solid at alpha >= 0.25 and gone below. Fully see-through drawn on the grid looked like dark ghosts (bulbs,
  glasses, holograms); additive ones (destination ONE: glows, energy fields) stay cut - drawn they became grey slabs.
  His load order: 301 models / 481 items have such shapes, 48 pictures change visibly (mean pixel diff > 2).
  Before / after: HSF_dev_attic/incoming/sperm_seethrough_before_after.png. PICVER p4: every picture drawn again once.
- EditorID aliases (B.A.N.K. log "216 S.P.E.R.M. 0 old-local 4 old-sack"): in game GetEditorID returns the first
  plugin's EditorID even when a later override renames the record (Caliber.esm: AmmoFatMans -> ammoFatMan; STARS:
  OutfitWastelandHat01 -> HelmetMotorcycle; also BoxCase9mm, NVDLC02Ammo45Auto/Case45Auto, NVDLC05Ammo556mm...).
  loadorder.py keeps the older EditorIDs as 'aliases'; sperm.py writes an extra items.ini line per alias unless
  that name is some record's current EditorID. 36 lines added, none removed.

## S.A.C.K. in B.A.N.K.'s look (owner 2026-12-15, "Align the style, using B.A.N.K. to fix S.A.C.K.")
- Visual only (Fill / Tick / keys / search untouched). Taken from B.A.N.K. style A (tools/bank/gen_frame.py, chat/bank):
  glass under the grid (SackPlate 10,12,13,150), empty cells #141415 at alpha 70 (SackCell) with a light at each
  cell's top (slot_down.dds copied from B.A.N.K., SackSlotLight white alpha 11, on cells with _uf 0), solid grid lines
  #232323 1.34 units over the item colours and under the pictures (Build: rect Gl, depth 34.4), a 2 px item outline
  #4C5354 on the lines round each item, shared with its neighbours (C<k>/Rt Rb Rl Rr, 34.45), header and footer as
  boxed plates (outline 8,10,10, fill 40,44,47, light top 60,64,67, dark foot 18,23,23), a soft 3-layer shadow
  (black 34 / 22 / 12 at 3 / 6 / 10 units) instead of halo.dds (SackHalo alpha 0), border #383C40, selection = B.A.N.K.
  hover (veil 248,249,242,29 above the picture, 1-unit frame 228,228,220,235), short name outline 4-direction black
  (was 4 diagonal at 150), no fog under the short name / count (Ft / Fb gone), count #B8BCBA (SackCount), texts
  PAPER / DIM, title tab off (SackTab alpha 0; the plate carries the title), button / cancel B.A.N.K. greys / red.
- SackCat* kept as they were (B.A.N.K. reads them, SackCol.gek); SackCell 16,18,20,180 -> 20,20,21,70 moves B.A.N.K.'s
  mixed cell colours by about one level.
- Build.gek reached 22750 bytes without comments (gek_lint limit 21000, the 0.12.1 hang): the plates, lines and shadow
  are their own UDF, SACK\BuildBox.gek.
- Tiles: about +3.5 per cell (light + 4 outline - 2 fog) and ~25 fixed: 8 x 5 grid 1610 -> 1754. Largest inject
  13515 bytes (an item cell, BuildGrid), under the 15000 check.
- tools/sack/preview.py: offline render - runs Build / BuildBox / BuildGrid through a small .gek interpreter, places
  sample loot like Fill.gek, draws with chat/bank's tools/bank/preview.py. --gek / --ini / --textures for an older copy.
- In game (2026-12-15 first open): "sack: BuildGrid.gek came back to its start ... (last step 4)" and no "grid built"
  line - the 0.12.1 jump again, after the item loop grew (rims). BuildGrid 18598 bytes (no comments) - under
  gek_lint's 21000, so that limit is not the whole story. Fix: step 4 (Sel + Srch) moved to SACK\BuildMark.gek
  {bold, verbose}; BuildGrid now 13422 bytes. The preview renders the same.
- Owner 2026-12-15 12:20Z after seeing it: "change back", but keep (1) no fog on items + the short name's 4-direction
  black outline, (2) solid #232323 grid lines + #4C5354 item outline, (3) glass grid + per-cell top light. Back to
  the 1.1 look: header / footer strips, tab + slant, halo, border 72,72,70, selection (veil 255,255,255,60 under the
  picture, no frame), texts / button / cancel / count colours. BuildBox.gek now only draws the grid lines. Palette:
  SackPlate 10,12,13,150, SackCell 20,20,21,70, new SackSlotLight / SackGridLine / SackItemRim; the rest as 1.1.
- Owner 2026-12-15 12:30Z, both addons: hover / selection in S.A.C.K.'s style with a fixed opaque #605B5C. S.A.C.K.:
  SackSelectVeil 96,91,92,255 at depth 34.2 (over the item colour, under the cell light, lines, outline, picture),
  frame still off. B.A.N.K. (chat/bank c33293c): Hv = HOVER_FILL #605B5C alpha 255 at 5.1 in the grid rect (over B,
  under Sl 5.3 / lines 5.4 / rim 5.6 / picture 6), hover_rim off in style A; the deal grid's drop mark too.
- Owner 2026-12-15 12:38Z: "make the search sfx louder, and play sfx for item after it's reveal".
  - rummage_0..2.wav were -36 / -34 / -30 dBFS RMS (peaks 6218 / 8994 / 17319): now each to about -22.5 dBFS RMS
    (+14.0 / +11.8 / +7.3 dB, soft limit above 0.6 full scale on ~0.3 % of samples, peaks <= 29196), so the three
    pieces are also even. Still played as before (LibPlayWav, PlaySound without the 2D flag - S.A.C.K. is on the HUD,
    not in a menu, and Bald heard it that way since 0.6; B.A.N.K.'s "PlaySound x 1" lesson was for BarterMenu).
  - Found.gek {base form}: when an item is found (examined, Tick mode 1) the item's own pick-up sound (GetPickupSound),
    else UIItemGenericUp - [SACK] RevealSound=1 (*SACKRvS); RevealSound=0 falls back to the old SearchSound tick. At
    most one every 90 ms (*SACKRvT). Log=1 writes "sack: found sound for <name>: <form>". The turning-up phase
    (UNSEARCHED plate) plays nothing per item - items are only counted there, not revealed.
- Owner asked 12:41Z "does take stuff got sound?": yes since 0.x (Take.gek: the item's pick-up sound, once per take). 1.2 (coordinator relay): items without a pick-up sound now play UIItemGenericUp, as Found.gek does; inline in Take.gek (LibPickupSound no longer used there).

## S.A.C.K. 1.2: right-click menu and INSPECT window (2026-12-15, Bald: "add right click to sack as well, and inspect, note, sack and bank can work without other")
- S.A.C.K. got its own copies of B.A.N.K.'s item menu / amount picker / INSPECT window. Nothing of B.A.N.K. is read at run
  time, and B.A.N.K. was not touched. Each needs only FORESKIN, plus S.P.E.R.M. for pictures. B.A.N.K. only *optionally*
  reads S.A.C.K.'s palette ini and old picture folders (SackCol.gek, Pack.gek), as before.
- Tiles: tools/sack/gen_pop.py takes Ctx / Amt / Isp from B.A.N.K.'s generated Frame_A.xml (chat/bank) and writes
  SACK\PopCtx.gek, PopAmt.gek and PopIsp.gek: plain inject strings, icons pointing at S.A.C.K.'s own copies
  (textures/FORESKIN/Addons/SACK/icons).
  - The INSPECT window shell is one inject; its 16 stat rows go one per inject (one tile per string, as everywhere).
  - Built the first time a menu / window opens, never at load. B.A.N.K. restyled: run gen_pop.py again.
- Scripts:
  - Pop.gek: the item menu and the picker, B.A.N.K.'s Ctx.gek for one kind of item. Rows: TAKE, TAKE AMOUNT..., INSPECT.
  - Isp.gek: the window; it stays open in keyboard mode, without input.
  - Isp3d.gek: the 3D model; nodes SackIsp*, state *SkI3.
  - Info.gek / InfRow.gek / InfAdd.gek / IspDsc.gek: the stats. The stack's reference is found in the container by base +
    count + condition, as TakeIR.gek does; a weapon the body dropped (*SACKWr) is itself the reference.
  - PopTick.gek: per frame; it returns at once when nothing is open.
  - PopSnd.gek: the sounds.
- Input:
  - Tick.gek calls PopTick before TickMouse. *SkPk 1 = a popup took the input: TickMouse keeps only _mp / _mr, and Tick
    acts on no key but the take key.
  - A right press on a found item opens the menu, except while searching: then it still stops the search.
  - Mouse mode off closes the menu / picker (Mouse.gek). Close.gek closes everything (Pop op 5), Boot.gek too, through Close.
- Unlike B.A.N.K., the picker does not DisableKey the digit keys: mouse mode already holds the hotkey controls. With the
  state in temporary AuxVars, a save loaded while it was open would have left keys switched off.
- Take.gek mode 4 = *SkAq of the selected stack (the picker's OK).
- [SACK] InspectKey (23 = I, 0 = none): the selected found item's window in either mode, or closes it.
- FORESKIN.dll chat/sack-ispport 7cff2b6: the camera cut event finds B.A.N.K.'s window (_vp 1), else S.A.C.K.'s
  (HUDMainMenu/HSF_Root/SACK/Isp), and is also registered as FORESKIN:IspPort / IspPortOff, which S.A.C.K. dispatches.
  With an older DLL: zoom capped at 1.15, no pan.

## S.A.C.K. black header bar + outline (2026-12-15)
- Bald: "change the top to this black block / line around the whole box / remove the top black / also take off, the hover should cover the grid line".
- Halo (dark fog round the box) and the Tab/TabS header gone. New header Hd in BuildBox: SackHead 22,24,24 bar + slot_down gradient SackHeadLight, grip SackHeadGrip, name upper case (Tick). SEARCH button now a flat white.dds block, SackHeadButton 40,43,44.
- Outline Ol round header+grid+footer, SackOutline 76,83,84 (#4C5354), depth 38.
- Hatch XB/SB/X/SX now cover the whole cell (x/y -1, size cs) at 34.401/34.402, so grid lines (34.4) under hatched cells are hidden. Veil V 34.41 and slot light L 34.43 sit over the lines.
- New ini key names (LibPalXml: ini value wins, so old SackButton/SackTab values in Bald's ini are no longer read for these).

## S.A.C.K. offline preview like B.A.N.K.'s (2026-12-15)
- tools/sack/preview.py rewritten: full 2560x1440 screen on B.A.N.K.'s blurred backdrop, Bald's dev addon.ini, PopCtx/PopAmt/PopIsp built too (injects nested by path), states --state/--hover/--menu ctx|amount/--inspect/--mode/--stolen, --crop/--zoom/--bright/--watch/--show, render_sack_all.png (9 states). --export DIR makes a hand-off folder (bank_render.py = B.A.N.K.'s preview.py, gek/, addon.ini, textures/, preview_assets/ with fonts.txt + sperm_items.ini so it runs without the game - checked: same pixels with the game paths hidden). Hand-off: HSF_dev_attic/incoming/sack-preview/.
- Calibrated on Bald's shot of an empty Metal Box (hyprshot 21:22): box / grid / lines 0-1 px, flat colours equal, texts were 2-3 px high -> TEXT_DY 2 px, now 0-2 px; text widths within 1 % (mouse key line 604 vs 609 px). Page label "1 / 2" only with 2+ pages (Fill.gek).

## S.A.C.K. mockup look (2026-12-15 13:38Z, Bald "Ok, try this" + 3 crops of his mockup)
- Header 32 units (was 19): SackHead / SackHeadLight bar, 3.4-unit accent at the left (SackAccent/SackAccentLight grey, SackAccentSteal/SackAccentStealLight red #A42923-#D43E3A while _st), name in bold zoom 95 (Ttl SackText, TtlS SackTitleSteal #D1393A while stealing; Tick writes both).
- SEARCH button = rounded pill (pill.dds + pill_rim.dds, tools/sack/make_pill.py) 86 x 17 at Gw - 90 (root _bx, set in Build now, not Tick), check.dds when all found (_sbv, _qs, _us all 0), ring while searching, red X + time left of it. TickMouse hit boxes moved (y -28, 18 high).
- Info bar under the grid (BuildBox): SackInfoLine / SackInfo / SackInfoLineLow, name left, right-aligned value (cur.dds), weight (st_wg.dds), condition % (st_cnd.dds, only with condition) - Sel.gek writes Wv / Vl / Cn, _iv / _cn; the old Inf text is gone. Weight and value are of ONE item (as before). Key line + page under it.
- Grid now starts 40 units under the [SackFrame] top (was 26) so the box top stays where Bald put it. Outline -36.34 .. Gh + 61.
- Multi-root injects split (one root tile per inject; check_xml found 6).

## S.A.C.K. small animations (2026-12-15, Bald "hm,can we do bit anim?")
- Spinner: 24 pre-rotated refresh glyphs `rfr_00..23.dds` (make_pill.py, 15 deg each); Tick already steps `_ak` 0..23
  and swaps the Sp filename only when the frame changes (one SetUIString per frame change).
- Searching layout: the pill moves 56 left while `_qs`; "1.5s" (`%.1fs`) and the red X sit at the bar's right end.
  TickMouse tests the X box [_bx+68, _bx+86) while searching, the pill [_bx, _bx+86) otherwise.
- Breathing rim: `SbG` (pill_rim.dds, light grey) alpha = 90 - 7.5*|_ak-12|, a pure XML formula, no script cost.
- SEARCHED flash: `SbF` (white pill, depth 33.5). PopTick notes the rise of `Ck/visible` (`_ckl`), stores the time in
  `_fl`, and fades SbF alpha 110 -> 0 over 300 ms. Untested in game: GetUIFloat of a computed `visible`, the nested
  max formula.
- Preview: `render_sack_anim.png` strip (spin frames, rim, flash 110/55/0).
- 14:01Z, Bald "more smooth? bit sliding?": `_sl` (0..1) follows `_qs` over 250 ms, eased out (1-(1-t)^3), in
  PopTick.gek (work only on a `_qs` change and while sliding). The button, its glyph, check, text and flash slide 56
  units with `_sl`. The X and the time show while `_sl > 0.8`; PopTick fades them in over that last fifth, so they do
  not cross the moving button. The glyph frame moved from Tick to PopTick and is taken from `_sa` every frame: 24
  pictures 7.5 degrees apart are half a turn (the glyph looks the same turned 180 degrees). The rim breathing now uses
  `_sa` (smooth) instead of `_ak` (stepped). PopTick sets the X/time alpha to 255 (170 for the shadow), overriding a
  palette alpha for SackCancel / SackText on those.
- 14:05Z, Bald "the hover is bit weird" (Moira Brown, a 3x2 ??? item hovered: some of its cells showed the veil, some
  the hatching on top). Cause: 3cf849f put the hatch at 34.401 / 34.402 and the veil at 34.41 - the game drew them in
  either order per cell (the same as the 0.6.3 same-depth lesson: 0.008 apart is not apart). Layers now 0.1 apart:
  grid lines 34.1 (BuildBox), hatch XB/SB 34.2, X/SX 34.3, veil 34.4 (BuildMark), cell light 34.5, outline 34.6,
  shadows 35, picture 36. Lesson: keep stacked depths at least 0.1 apart (B.A.N.K. uses 0.1 - 0.2 and is fine).
  SEARCHED with every item ??? is by design: SEARCHED = everything turned up; a click examines one item.
  preview.py: --state turnedup (all ???, SEARCHED; --hover puts the veil on a ??? item).
- 14:15Z, Bald "center the text" / "these too" / "and these" (3 crops), measured in px on them: bold capitals sit
  about 0.086 x zoom units above their text box's middle. Sbt -18 -> -15, St/Sts -18/-17 -> -15/-14, Cxt -17.5 ->
  -16.5, Ck -24.5 -> -24; info bar texts (Nm, Vl, Wv, Cn) Gh+25 -> Gh+27.7; Hint / Pg (top-anchored y) Gh+43 ->
  Gh+46.3. The preview draws these ~2 px lower than the game (within its calibration), so trust the in-game crops.
- "0,1s" / "0,2": Sv_Construct "%.1f" follows Bald's Windows locale (comma). Time (Tick) and weight (Sel) are now
  written as two integers "%g.%g". Info.gek still uses "%.1f" (not shown in these crops).
- EMPTY left the last item's weight and value on screen, the weight even outside the box (its x follows the hidden
  value icon). Vl / Wv now visible with _iv, Cn with _iv * _cn.
- 14:19Z, Bald "after reveal the stuff, the shadow of ??? stay, no shadow of item name" (Ashtray, .22 Long): Rev.gek
  (an item examined while its page shows) set only K/string, with the full name cut to a length - the black outline
  copies Kd0..Kd3 kept "???". Now Rev uses ShortName.gek like Fill.gek and sets K and Kd0..Kd3. Fill.gek (page change,
  re-open, take) already set all five.
- 14:36Z, Bald "these still here tho" (weight glyph + 0.0 left of the box with an item selected): Wv read
  sibling(VlI) and Cn sibling(WgI) before those tiles were injected. In game a `sibling(X)` src must already exist
  when the tile is parsed (it reads 0 otherwise); the preview resolves any order, so it hid this. Order now Vl, VlI,
  Wv, WgI, Cn, CnI. Lesson: inject a tile after every sibling it copies from (Sbt after Ck already was).
- Same message, "right click dont work": no S.A.C.K. log has ever had a line from the item menu (Pop.gek), so it may
  never have opened in game. TickMouse.gek now logs every right press (item under the cursor, found, searching) and
  Pop.gek op 2 logs the ask, each early return and the menu place - unconditional lines, to find where it stops.
- Right-click cause (log 14:40Z: "item menu asked - Ctx/_w -999"): Pop.gek built the menu only when
  GetUIFloat "Ctx/_w" == 0, but a tile that does not exist reads -999 - so PopCtx/PopAmt never ran and the menu
  "opened" with nothing to draw. Isp.gek had the same check for the INSPECT window. Now `< 1`. Lesson: test a missing
  tile with `< 1` (or `== -999`), never `== 0`.
- 14:41Z, Bald "and this" (mouse-mode key line past the right border): "DOUBLE CLICK" -> "DBL CLICK", "RIGHT CLICK" -> "RMB" (81 -> 69 characters). Preview at 8 columns: line end 2271 -> 2185 px, border ~2243. A grid with fewer columns can still overflow - no auto-fit.
- 2026-12-15, Bald "need description to inspect, both bank and sack": INSPECT now has a full-width description
  block under the stat rows (IspDsc.gek). Source order: Config/FORESKIN/Descriptions/items_local.ini then items.ini
  ([Desc] EditorID=text, not shipped) -> B42 Descriptions (Config/B42Descriptions/<plugin>/<0..4>.ini, [All],
  same lookup as Item Inspect Menu; 0 weap, 1 armo, 2 alch/book, 3 misc, 4 ammo) -> GetFormDescription (markup
  stripped) -> auto line from type (weapon type + ammo, apparel slot, chem/food/drink, key, note...). Cut at 600.
  Row height from the D tile's height (font 2, wrap 462), estimate 17 per 75 characters if it reads < 10.
  Measured on the 252-plugin profile: ~5232 named items (no notes/cards); B42 covers ~2748; IMOD DESC 168 real;
  ~2300 still only get the auto line (578 keys). B42 text median 78, p99 307, max 578 characters.
- 2026-12-15 15:44Z, owner "Descriptions got a small issue" (B.A.N.K. L96: B42 text on 3 lines, window only 2 lines
  tall, the 3rd line over the grid under it): D/height read right after SetUIString gives the old layout (a frame
  late). Isp.gek now opens with a wide guess (17 per 60 characters) and op 1 (every frame) sets _h to
  DR/y + D/height + 16 once the text is laid out. Same change in S.A.C.K. Isp.gek. Untested in game.

# 2026-12-17 [Foreign.*] Fixed=1 (B42 Inspect text "keeps moving to a spot")
- Report: the user's B42 Inspect text (dev EFT skin [Foreign.B42Inspect] X=1372 Y=293) kept jumping to one place.
- Cause (read on the user's PC, winning copy mods/B42 Inspect/menus/prefabs/B42Inspect/B42Inspect.xml 2023-07-28):
  B42InsText x = 300 + (1060 when its font != 2), y = 500 + (273 when font != 2). B42Inspect.esp writes
  HudMainmenu\B42InsText\font (twice) - so the formula runs again and the MOD'S OWN place flips between 300, 500 and
  1360, 773. The tick takes the new place as the base (as designed) and adds the offset: two different screen places
  (the user had dragged it once with X=-18 Y=-133 against the 1360 base, then X=1372 Y=293 against the 300 base - the
  same spot both times). B42InsR (the frame) shows only when font == 2; its lines follow B42InsText x / y.
  [OP] Item Cards B42Callback.gek only sets B42InsText visible; Assorted UI Textures UITweaks\B42Inspect.gek only moves
  B42InsR\CleanBackground. No B42 position option (config has Blacklist.ini / opr.ini only).
- Fix: Fixed=1 in a [Foreign.*] section: X / Y are the place itself (pixels at BaseHeight), the tick writes _ox / _oy
  without the base (slot trait _fx; zGenForeign and ForeignTick read it every frame, so it switches live). _bx / _by
  are still tracked (give-back on Remove). Editor: "Fixed place" checkbox converts X / Y by the mod's place so the part
  stays put; Move X/Y labels become Place X/Y; boxes drawn at _ox when fixed; Reset place also clears Fixed; the known
  B42Inspect part is added with Fixed=1 at its current place. Drag math is the same in both modes (X * _sc = _ox), so
  an older DLL can still drag a fixed part (its box is drawn in the wrong place).
- Expected: after each font write the text sits one frame at the mod's place, then the tick puts it back (same as
  before). UNTESTED in game.
- 2026-12-19 deploy: 12:09 scripts + skin only -> BROKE: the old DLL (no Fixed) reset X/Y to 0 and saved a drag offset
  (-166, -102) as a fixed place (text off the screen). Lesson: Fixed needs the matching editor DLL. 12:29 DLL deployed
  (dev source c9e16e7 + rot.patch + the Fixed patch, 2bf2b3b08fc17648; patches in HSF_dev_attic/incoming/
  deploy-20261219-120948-foreign-fixed/dll-not-deployed/), start X=2022 Y=1027 Fixed=1.
  1822 / 1043 was the WRONG spot the text kept snapping to (300 base + offset), not the user's target.
- 2026-12-19 12:37 IN GAME (user): "ok, it work" - fixed place holds through inspects.
- 2026-12-16 SAFE TILE TEARDOWN (read-only research for live skin switching; fnv_decomp + JIP + xNVSE source):
  JIP UnloadUIComponent = component->Destroy(true) (vtable 0, deleting dtor) - the same call the engine uses for
  ListBox RemoveAll 0x730950 / RemoveItemNode 0x7D9AC0 and Menu::~Menu 0xA1C520. Tile_Release 0x9FF690: SetParent(0,0)
  (unlink + parent trait 0xFB6 -1), ~Value 0xA09330 (reactions in 0x11F3358 cleared both ways, src= of other tiles ->
  null), RemoveFadeItemsForTile (0x11F3348), NiNode RemoveObject from its parent + NiObjectGarbage (flushed in Main_Swap,
  time-limited), children destroyed recursively. Tile::~Tile 0x9FF340: ClearInterfaceRefs 0x706C20 (IM +0xBC +0xCC +0xD0
  +0xD4 +0xD8), dirty list 0x11F3318, hibernate list 0x11F3324. xNVSE's GetUIFloat/SetUIFloat Value* cache
  (s_memoizedTileValues) is cleared by its hooks at 0x9FF5FB (= ~Tile epilogue) and 0x709910 (= Tile::Tile end) -> not
  a dangling source. TileText has no global list. Destroy then ReadFile in the same frame is fine.
  NOT cleared by Destroy: IM +0x4C (drag tile; engine writes traits 0xFEA.. through it every frame while LMB is held,
  only tiles with trait 0xFE9, only in menu mode block of UpdateInterface 0x70C4A0). IM +0xB4/+0xB8 unused.
  Rules: tear down from the main loop / a script frame, never inside a menu event of that tile, never during a drag.
  So the 2026-11-29 "inject + unload corrupts the heap" conclusion is not supported by the engine code; the crash
  cause then stays unknown (HUD cursor era, Psycho heap). NotifyStart.gek already unloads NSM_B1..7 at runtime.
  Remaining risk for a live skin switch is FORESKIN's own state (HSFReg / slots / ticks / addons / DLL snapshot), not
  the engine. Next step proposed: in-game stress test (unload + rebuild HSF_Skin N times, then play) before building it.
- 2026-12-16 StressTick.gek (Debug StressRebuild=N / StressGap): the in-game test for the teardown above. Unload +
  full Loader + BootEnd from a game-mode main-loop callback. NOT RUN yet. Every HSF_Root sibling inject (HSFSt, HSFFgn,
  HSFFlt, HSFStk, HSFPrmT, HSFTyW, HSFPRow, HSFBench) is guarded by IsComponentLoaded, so a rebuild adds none twice.
- 2026-12-16 StressRebuild results (EFT 208 + CONDOM/SACK 100 widgets, dev): run 1 rebuilds 1-6 clean, crash at 19:56
  while rebuild 6's addons were built as combat with Brock (Rivet City) started: AI Linear Task Thread 1, stewie
  Actor::GetCombatController, no FORESKIN/tile in stack. StressRebuild=0 + same fight: no crash. 20 rebuilds then fight:
  no crash, every rebuild 3.3-3.6 s, unload always clean, counts identical (259 per type sum), longest addon frame
  40-64 ms. Fight during rebuilds again: no crash in 5 rebuilds, but each took ~11 s (heavy combat frames), first one
  had a 1966 ms frame. Verdict: teardown + rebuild leaves no broken state; the single crash is unproven (combat start
  during a multi-second hitch, or stewie's own). For the real switch: refuse in combat / spread the build.
  Log bug: after a rebuild the LoadEnd summary says "skin  loaded - 0 widgets" (name and count lost).
- 2026-12-16 LIVE SKIN SWITCH built (not run): Rebuild.gek, HSFRb, Hotkey queue (editor closes, waits out combat),
  DLL SwitchSkin -> _r, CheckRebuilt snapshot, StockHide.gek (HideStock undo via HSFStkO). Loader.gek was 20804 of the
  21000-byte lint limit: the HideStock block moved to StockHide.gek (Loader now ~20.2 KB). Details: docs/TODO.md.
- 2026-12-16 live switch test 1 (EFT -> Vanilla -> EFT, b1b8fad): rebuilds OK (77 / 208 widgets, snapshots 310/183/310),
  but EFT notification cards dead after switching back. Cause: xNVSE CompileScript keeps one script per path for the
  session ("gen: ... CompileScript reads no new file in either place") and Rebuild left the first build's zGen drivers
  registered, so old zGenHold/Fade/Change (old paths) ran beside the generic ticks on the same widgets. Fix: Rebuild
  stops the zGen drivers (CompileScript returns the running form) + GenDrain / AddonDrain / FlipDrain before the unload;
  Gen/GenDrain/GenTxt/GenReg compile zGen files with CompileScript <path> 1 (forceRecompile, xNVSE 6.3.3+, 2023).
  Also reset on rebuild: HSFTyW/_n (grew by every build, cap 96) and HSFPRow names.
  Open: a small dark box with a down and an up triangle appeared on Vanilla and stayed on EFT - not identified yet.

## 2026-12-18 Unknown HUD triangles after a skin switch; TileDump debug
- Bald: two ~8 px black triangles (down above up, in a small dark box) bottom right, x~2163 y~1378/1400 at 2560x1440,
  near the stock AP meter area. A texture scan of every enabled mod's menus XML (391 small textures) found no match
  except HeightIndicator.dds (Modern Minimap, Another Millenia Heartbeat), whose places do not fit.
- StockHide.gek wrote `EnemyHealth/meter/HSF_Draw/visible` with SetUIFloat, which replaces its `_HSFHide` formula with
  a fixed number for the session (a switch back to a skin without HideStock=EnemyHealth then forced it to 1). Removed
  (572a498): the formula already follows EnemyHealth/_HSFHide.
- New FORESKIN.ini [Debug] TileDump=1: the DLL writes every tile under HUDMainMenu (path, NiNode world translate +0x8C,
  node flags +0x30, all trait values by id incl. filename strings) to FORESKIN_tiles.txt, 20 s after skin ready and
  after each rebuild. Tile layout used: children DList +0x04, values BSSimpleArray data +0x14 / size +0x18 (Value id +0,
  num +8, str +0xC), name +0x20, NiNode +0x2C. Pointers checked with IsBadReadPtr. DLL cc16fda629bd496a. Untested.
- 2026-12-18 22:58 crash on a live switch from the editor Skins page (EFT -> Vanilla): EXCEPTION_ACCESS_VIOLATION inside
  Rebuild.gek's UnloadUIComponent ("unloaded" line never written), eip/ecx = float data (call through a freed tile),
  nvse_stewie_tweaks.dll +0x3362E on top of the stack, HSF_CdmTargets (C.O.N.D.O.M. Brackets, last child of HSF_Skin)
  being torn down. The unload ran in the same frame as EditEnd ("rebuild: closing the editor first", "edit mode ended",
  then unload): the HUD cursor had just been on, and something (engine mouse-over / Stewie's Tweaks) still pointed at
  an HSF tile. The 20+ StressRebuild runs never had the editor open. Fix: Hotkey.gek waits 1.5 s of game mode after
  EditEnd (AuxVar *HSFRbAt) and never rebuilds in MenuMode. Untested.
- 2026-12-18 empty notification cards after a live switch (Vanilla -> EFT): the card text WAS written (NtfLine0/T string
  set, visible 1) but alpha 0. The root fade channels _HSF+Fade0..511 outlive HSF_Skin; Vanilla's faders had left theirs
  at 0, EFT numbers its widgets anew, and EFT's NtfLine0 (fc 79, not a fader) sat on Vanilla's hidden CdmLine2 channel.
  32 such stray zeros after the switch (NtfPlate/Item/Spin/Line, NtfQ rows, Loc colon, ...). LoadXc only ever sets
  channels to 0 (it assumes the 1 of Channels.xml / the DLL = a game start). Fix: Rebuild.gek sets every channel up to
  HSFReg/_cap (at least 512) back to 1 before the unload. Found with the TileDump card dumps.
- 2026-12-18 23:26 second crash, same place (editor Skins page switch, even with the 1.5 s wait): CrashLogger now names
  nvse_stewie_tweaks Inlines::UI::Tile__Value__RemoveFromReactionMap+0x14 (UI.cpp:58), HSF_CdmTargets on the stack.
  A switch with the plain FORESKIN key and the editor never opened did not crash. Widgets point at widgets built
  before them (Frame.gek: Parent= adds HSF_<parent>/_sdx, stacks read HSF_<prev>/_sk + visible). Rebuild.gek now
  unloads the widgets one by one, last built first (HSFEd/_w list), then HSF_Skin; each name goes to
  Generated/rebuild_last.txt before its unload. Untested.
- 2026-12-18 23:39 third crash, same flow (Shift+F11, Skins page, picked None): Tile__Value__RemoveFromReactionMap+0x19
  (eax 0, edi 0 = a lookup that found nothing), rebuild_last.txt "299 .../HSF_CdmTargets" = the FIRST widget unloaded.
  So the order of the widgets is not it; CdmTargets itself is. What sets it apart: Brackets.gek is the only builder
  whose children read their parent's values (T<i> x/y read parent() x/y, every corner/bar/text reads parent() _hw _hh
  _fa: 18 parent() formulas; elsewhere Icon/Layer 1 each), and with the editor open DxMarks shows two sample boxes
  (Mk0On 1, Mk1On 2, Ds "24m"/"31m"), the only time T0/T1 and their texts are ever shown when no enemy is marked.
  Stewie's Tweaks source is not public, so the map's rules are unknown. Next build: UnloadBox.gek takes a Brackets
  widget (any widget with a T0 child) down leaf first (box pictures and texts, the box, then the widget), each path
  to rebuild_last.txt first - fixes it if the parent-before-child order was the problem, else names the exact tile.
  Also Rebuild.gek resets _HSF+SysMkWn to 0 (Brackets.gek appends to that list, it grew by one per rebuild). Untested.
- 2026-12-18 23:53 TESTED OK in game (164f575 deployed 23:47): editor Skins page EFT -> Vanilla, no crash; the
  notification cards show their text after the switch (a33dd69 fade reset). Leaf-first unload of the Brackets widget
  fixed the Stewie's Tweaks crash.
- 2026-12-19 01:01 crash again (editor Skins page, Vanilla built at load -> EFT, 5 s of edit mode): UnloadBox took
  the 136 Brackets tiles down fine, then HSF_CdmTargets itself crashed (NiNode had no children left). So 164f575 is
  not the fix; 23:52 was luck.
- Stewie's Tweaks (nvse_stewie_tweaks.dll 10.00, sha c19007b47f39df2c, pdb next to it; read on Bald's PC):
  Inlines::UI::InitHooks (0x10033D30) runs when [Inlines] bMenus=1 (g_bInlineUI) and bInlineVanillaFunctions=1.
  Tile__Value__RemoveFromReactionMap (0x10033610) replaces engine Value::RemoveFromReactions 0x00A09200 (also the call
  at 0xA09343 in ~Value 0x00A09330) and is the same algorithm. It crashed on its first read, this->actions
  (Value +0x10): the "Value" held 0xFA2 (23:26) / 0xFB3 (01:01) there = a trait id. So the Value in HSF_CdmTargets'
  values array was already freed and reused (or overwritten) before the rebuild; the reaction map is only where it shows.
- Engine facts (fnv_decomp): Tile::Value = +0 id, +4 tile, +8 float, +0xC string, +0x10 action list (action: vtable
  slot 1 GetRef = source Value*, +8 next). One global reaction map at 0x11F3358 (key = source Value*, list {item,next} of
  dependents); Stewie resizes it to 5701 buckets. AddRefValueAction 0x00A09130 creates the source value if missing
  (GetOrCreateTraitValue) and adds the reaction (Tile_AddReaction 0x00A0A130; Stewie's Append dedups every node).
  ~Value: RemoveFromReactions, then nulls dependents' actions that point at it, map.Remove. Tile_Release 0x009FF690
  deletes the tile's values BEFORE its children. No engine path frees a Value outside ~Value.
- Stewie also replaces Tile_ValueSortFunc 0xA01160 (unsigned id compare) and makes GetOrCreateTraitValue (0xA0101B) use
  a binary search over the values array (TileGetValue_ 0x10033A30). If anything puts values in that array out of
  order, the search misses and a duplicate value is made. Suspect, unproven.
- A/B set up: Stewie [Inlines] bMenus=0 (all UI inlines off), same editor switch flow twice.

## 2026-12-18 SAVING card spinner showed the stock compass strip (late sheet pictures)
- EFT notify card while saving: the NtfSpin# tile (sprite sheet lib/notify/spin_sheet.dds, one F0 tile, FlipSheet.gek)
  drew a piece of the game's compass strip (ticks + "SW"), tinted lime. With Debug SheetLateTex=1 (default) the tile is
  injected with an empty <filename> and FlipLate.gek sets it later; the log shows the set happened, but the picture
  never showed: the cards are hidden at that time, so the guess is the game does not read a filename set on a hidden
  tile, and the tile draws the texture bound last (the stock HUD compass). Not proven by decomp.
- Fix: only sheets of at least HSFXc _sp pixels (default 500000, Debug SheetLateMinPixels) wait for FlipLate. The
  spinner / glyph / box / clock sheets (<= 0.21 MP) are read at the build again (they cost ~6 ms all together before
  the late set); every figure sheet stays late (Vault Boy 0.99 MP, Operator 1.1 MP, S.H.A.F.T. 2.3 MP).
  The rows come from the SheetMaxSide check (iHSFE): iHSFN is the
  <zoom> find position by then, not the frame count. Tested OK in game 2026-12-19 00:08 Taipei.
- 2026-12-19 01:24 A/B with Stewie [Inlines] bMenus=0: 4 editor switches (2x EFT -> Vanilla, 2x Vanilla -> EFT), no
  crash. With bMenus=1 the editor path crashed 4 of 5 sessions; without the editor (20+ StressRebuild, plain F11) never.
  Bald picked "keep digging". Value check in the editor DLL (28bb31c06fa4d881): FORESKIN:ValueCheck (Rebuild.gek, at
  its start and again right before the unload) checks every tile value under HSF_Skin (readable, Value +4 = its tile,
  action list +0x10 only game-image vtables) and every reaction-map entry (key and dependents live, i.e. listed in their
  tile's values); also counts values out of id order (Stewie's binary search needs sorted arrays). A broken one under
  HSF_Skin sets HSF_Root/HSFRb/_bad 1 and Rebuild.gek does not destroy the HUD ("restart the game to finish the skin
  switch"). [Debug] ValueCheck=1 also checks the Brackets widgets every 10 frames and logs the first broken value with
  the HUD state (editing, show all, Mk0On / Mk1On / Mk0Ds), plus full checks at editor open / close. Untested.
- 2026-12-19 01:50 value check run (bMenus=1): no crash - every rebuild refused. Broken already at "skin ready" (fresh
  EFT start, editor never open): HSF_LocPanel values slot 0 = 0xC1A7FC00, not a Value (+0 = the tile's own address,
  +4 = 0, +0x10 = 0x40B2), while LocPanel's real x value (formula on screen() width and me() _ax/width/_px...) lives at
  0xC1A7FC24 and is missing from the array (6 reaction-map dependents point at it). 0 values out of order. So a slot of
  a values array is overwritten, at or soon after the build, and not only on Brackets widgets.
- Engine (fnv_decomp): GetOrCreateTraitValue 0x00A01000 takes critical section 0x011F3330, BinarySearch with a static
  key value (0x011F338C), creates with Allocate(0x14) and BSSimpleArray::InsertInSortedOrder -> Insert 0x00A0CD50
  (grows to cap+8 / cap*2 into a NEW buffer and FREES the old one; no bounds check). Stewie's 27 bytes at 0xA0101B call
  its TileGetValue_ (no lock) and jump to the create (0xA010B9) / found (0xA0113D) paths. FalloutNV.exe on disk is
  SteamStub-encrypted, so the original bytes come from the live game: ValueCheck>=1 now hex-dumps 0xA01000-0xA01160,
  0xA0CD50 (Insert) and 0xA09200 once at the start.
- Value check v2: [Debug] ValueCheck=1 checks all of HSF_Skin every 10 frames (also during the build), =2 also after
  every widget (FORESKIN:ValueStep from Loader.gek / AddonOne.gek) and logs the first broken value with the widget just
  built, the values array header (buffer, size, capacity), its first slots and 0xA0 bytes round the bad pointer.
  Rebuild.gek's refusal is a MessageBoxEx now (Bald did not see the MessageEx line).

## 2026-12-19 rotateangle on injected HUD pictures (Debug RotProbe=1, tested in game 11:07 Taipei)
- Works on pictures injected under HUDMainMenu (FORESKIN\white.dds, 120 x 40 units, 1440p screenshot).
- `<rotateangle>` is in **radians**, positive = **counter-clockwise** on screen. 45 gave ~58 deg
  (45 rad mod 2 pi = 1.018 rad = 58.3 deg); 0.7854 gave 45 deg.
- `<rotateaxisx>` / `<rotateaxisy>` = the pivot in **HUD units from the picture's top-left** (same units as
  x / y / width / height; the engine scales them like everything else). Axis 0/0 turns about the top-left corner;
  60/20 (half of 120 x 40) turned the bar about its middle exactly. 90/30 and 40/13.3 were off-centre.
- So a skin key Rotate=<deg> needs: rotateangle = deg * pi / 180 (negate for clockwise), axis = width/2, height/2.
- Rotate= built on this (chat/widget-rotate, 2026-12-19): the widget rect is NOT turned (a parent rect passing its
  rotation to children is unproven); each picture turns, with rotateaxisx = <copy src=parent() trait=_cx/><sub
  src=me() trait=x/>, so all layers share the widget's middle and a formula x (bar overlay) or a shrinking fill width
  still turns about the same point. A box in between (Bar FillBox, Icon FC) passes _ra / _cx - own x down.
  Frame.gek is at 21 KB without comments (gek_lint limit), so Rotate= is read in RotRead.gek by the widget scripts.
- 2026-12-19 test of 9849b20 (Bald's screenshot): rotateangle works on text tiles too (HcFood "67" tilted), Pips and
  Bar turn with all layers. "Rotate =30" (space before =) is read.
- Full Rotate= (a61ec5f): Icon Fill= turned = the picture cut by its own width / height at a fixed zoom (FillRot.gek)
  instead of a clipwindow box (scissor, square to the screen). Compass.gek is at its 23.5 KB cap, so its Rotate lives
  in CompInj.gek (its SafeInject): the rect drops clipwindow, pieces get the axis + alpha x inside-the-box.
  Children: RotRead gives a child of a turned rect (_rt 1) _ra = own + parent's and the parent's point
  (HSF_P x + HSF_P _cx - own x; widget rects are siblings in HSF_Skin).
- Turned Icon Fill= first drew nothing (a61ec5f): decomp Tile update (tile_ob1_variant.cpp ~4680): filewidth (0xfcd) /
  fileheight (0xfce) are set ONCE when the picture is read (flag 0x20, filename set), = texture px x zoom/100 / texture
  scale, only if zoom >= 0 (0 = 100). Before that they are 0, so zoom = W x 100 / filewidth was infinite when the picture
  was read -> UV width 0 -> one texel. A zoom (0xfb8) change sets no change flag (only width 0xfb1, height 0xfb0,
  cropx 0xfc0, cropy 0xfbf redraw the UVs). Fix 620bf30: zoom = (filewidth > 0) x W x 100 / max(filewidth, 1), and
  + zoom x 0.00001 in the fill size formula so the picture redraws once zoom is set. Works in game (11:55).
  Also seen there: rotateangle (0xfae) set on an image / text is copied to its children; rects do not pass it on.
# 2026-12-18 (chat/update-rate): faster ammo counter and compass markers (Nexus request)
- Request (Nexus user): "ammo counter can't keep up with fast shooting weapons, compass should be smoother".
- Findings: the channels are already every frame (Data.gek: AmmoClip = GetPlayerCurrentAmmoRounds, PlayerHeading =
  GetAngle Z). The lag is in the display: Text strings were rebuilt every 6 frames (TextTick / zGenText driver
  `1 6 1`), so at 60 fps a gun faster than 10 rounds/s skipped numbers. Compass letters / strip / markers move in XML
  from the live PlayerHeading (smooth turning); only MarkerTick (scan, bearing _b, visibility, distance text) runs
  every 10 frames - markers pop in late on fast turns and step when the player or a target moves.
- Change: zGenText driver runs every frame and counts frames itself (HSFReg _tcn up to _tev = TextEvery, _tsl 1 on
  the slow frame). Number-only texts run every frame (two literal GetUIFloat a text when nothing changed - no new
  strings); texts with a game string (_pa/_pb source) are wrapped in `If fHGS == 1` and run on slow frames only, as
  does TextTick's FitTo part. FORESKIN.ini [General] TextEvery=6 / MarkerEvery=10 (1 - 30); Debug NoFastText=1 =
  the old behaviour (driver every TextEvery frames, _tcb). HSFReg new traits _tev _tcn _tsl _tcb _mev (Slots.gek);
  Bench reads the intervals from them. The generic TextTick (NoGen) runs every TextEvery frames, no fast path.
- A text that mixes a number and a game string ({AmmoClip} {AmmoName}) stays on the slow rate.
- UNTESTED in game: compile of the new GenTxt / driver, the per-frame cost of zGenText (Bench), the ammo count
  keeping up, MarkerEvery 3-5 cost in the wasteland (MarkerTick 0.43 ms a call there, NOTES perf2).

# 2026-12-18 (chat/update-rate): AmmoReserve without the loaded rounds, new AmmoTotal
- Owner report: the ammo text showed mag / total instead of mag / (total - mag) like the game's HUD. Player.GetItemCount
  of GetPlayerCurrentAmmo counts the rounds in the weapon too.
- Data.gek / DataAlt.gek: AmmoTotal = item count (the old AmmoReserve value), AmmoReserve = item count - AmmoClip,
  never below 0. Editor preview sample 30 / 120 (total 150). Channels.xml declares _HSF+AmmoTotal.
- UNTESTED in game: the number after the slash with a gun out; the reload moment (count and clip are read in the same
  frame, so no wrong number is expected).
- Owner test of eaf707d: reserve flickers 116 > 120 > 116 during a reload. No "is reloading" query exists (JIP has only
  SetOnReloadWeaponEventHandler), so Data.gek / DataAlt.gek hold the last AmmoClip / AmmoTotal / AmmoReserve for up to
  1 s while the weapon (GetEquippedObject 5) and ammo are unchanged and either the clip drops with the count unchanged
  or the reserve rises. Last values in aux vars *HSFAmW/A/C/N/R, hold start *HSFAmH (GetTimePlayed 0, ms).
  UNTESTED: whether the flicker is a low clip read or a high count read (both are covered), and that it lasts < 1 s.
- AmmoProbe result (CZ57 Avenger, owner 2026-12-18): reload start = raw clip 120 for ONE frame (27 ms), then the old
  clip (16) for the whole reload (~6 s), then 120 at the end; the count never changes (886). The 1 s hold of 7e76a70
  kept the one-frame 120 on screen. Replaced: with the same weapon / ammo / count a rising clip is shown only after it
  has lasted 100 ms (aux *HSFAmQ pending value, *HSFAmH first seen). The probe was removed after the owner tested the fix OK in game (2026-12-19).
- FINAL (owner tested OK in game 2026-12-19): cause = one fake full-clip frame at the start of a reload (the game's
  GetPlayerCurrentAmmoRounds), fix = a rising clip with the same weapon / ammo / count is shown only after 100 ms.
- 2026-12-18, owner "need some next line or auto width" (screenshots: EFT card "FORESKIN editor: changes are saved at"
  cut off; tracker quest name "WAS THERE A CALL FOR ME?" over [ACTIVE]; objective past the frame). New Text keys
  MaxWidth= / Fit=Shrink|Wrap|Both / MinFit= (TextFit.gek builds T's zoom; Text.gek over 21000 bytes otherwise).
  How: tile M (alpha 0, no wrap) copies T's string at the full zoom, so M/width = the width the text needs; T zoom =
  M zoom * clamp(MaxWidth / M width, MinFit, 1) (+ SysStkN*0, text widths change silently); wrapwidth = MaxWidth in
  x units (B.A.N.K. Inspect D wrap 462 in a 480 window at zoom 46 worked, so wrapwidth is NOT in unzoomed units);
  T y = (M height - T height) / 2 keeps the line's middle; S copies T zoom / wrapwidth, y = T y + S x; Plate y adds
  T y. Editor PushLook writes M/zoom (not T/S zoom, not S/y) when M exists - needs a DLL rebuild, until then an F11
  Size change on such a text replaces the formula until restart. Set in EFT (cards Both 465/70, quest name 330,
  rows 400, banner 560) and Vanilla (cards 296, tracker 310/292, banner 400). UNTESTED in game: <min>/<max> and a
  nested <div> in a text zoom, M width updating when its copied string changes, the wrap look.
  Merge with main (update-rate, 2026-12-19) put Text.gek at 21236 bytes (gek_lint limit 21000): T's y formula,
  </text> and tile M moved into TextFit.gek (it now also takes font xml, colour extra xml and justify, and returns the
  whole end of T + M). Text.gek ~20780 bytes after that.
- 2026-12-19, owner picked "Auto width, then next line" (no smaller letters ever): Grow= / MaxGrow= / Stretch= /
  StackOn= (Grow.gek, called by Frame.gek for every widget; GrowTick.gek; GrowImg.gek). Box traits _grw / _grh (growth,
  HUD units), _grk (grows: children follow), _grx / _gry (added to every widget's x / y: parent _grw * own _ax, parent
  _grh * own _ay, -+ _grs), _grs (StackOn: prev _grs + prev _grh * prev visible). Width / height = Size + _grw / _grh.
  WHY a tick and not a formula: the box is built before its texts, and Rebuild.gek says widgets may only point at
  widgets built before them (forward refs = no value at parse, and the 2026-12-18 crash on destroy). So GrowTick
  (main loop, every frame) reads HSF_<text>/T/width, M/height, T/height, visible and sets the box's _grw / _grh when
  they change. List: HSF_Skin/HSFGrw (_n, tile G<i>: _w |box, _b Size width, _m MaxGrow - width or -1, _c, _e<j>
  |text, _p<j> pad). Fit= default is now Wrap (TextFit.gek). Rect fill / Icon picture (single texture) copy the
  parent's width / height when _grk is 1; Bar not done. Frame.gek load timings moved to FrameQ.gek (byte limit).
  EFT: cards BottomRight (X=0, Y = old Y + 50 - 1440), Grow=NtfLine<n>+75 MaxGrow=1100, StackOn the card below,
  plate WH / sep W, line Anchor=Left Y-25 MaxWidth=1025 Wrap; tracker Grow name+131 rows+60 MaxGrow 1100 (rows one line,
  cannot push each other yet); banner Grow +200 MaxGrow 1600. Vanilla: cards Grow +57 (one line), tracker name+0 rows+18,
  banner +20. UNTESTED in game: T width of a wrapped text = its widest line?, the box formula width read live by x,
  StackOn chain, editor (old DLL) Size / drag on a Grow box writes width and kills the formula until restart.
- 2026-12-19 14:05 owner screenshot: the EFT tracker did not widen at all (header, bars, plates at 460, rows past the
  right edge). Cause: Layout.gek (called by Icon / Rect / Bar right after the build, and by the editor on a size key)
  sets width / height of the widget and its Image / Fill with SetUIFloat - that replaces the Size + _grw formula for
  good. Fix: Layout.gek returns for an Icon / Rect with _grk 1. GrowTick logs 'grow: GrowTick runs' once and one line
  per change (box, growth, width now) while this is new. EFT NtfQStrike0..4: Bar 400x2 Value=QstNLen*0.024 -> Rect
  Size=1x2 Grow=NtfQRow<n>+0 MaxGrow=1040: the strike is as long as its row text.
- 2026-12-19 14:13: cards only 90 wider: T/width of a text with wrapwidth is not its line length - GrowTick reads M/width
  (the one full-size line) when M is there. Traits are float32: an exact compare wrote and logged every frame (4000+
  lines) - now only a change over 0.5. Log after the fix: card widest text 523 -> card 573 wide, back to 360 for a short
  one. Owner 14:24: "all work" - merged to main; the per-change log line removed (the once 'GrowTick runs' line stays).

## 2026-12-19 ROOT CAUSE of the live-switch crashes: the engine's LoadCompressedXML writes 1 byte past a compact inject
- Value check v3 (debug DLL ab064681, chat/live-switch c2eae6d, local) caught it at 15:38:09 (editor just opened,
  Show all): HSF_CdmNoPowerLogo's values array (buffer B83BDC40, size 79, capacity 80) had slot 0 = 9F12E500 while its
  x value (id FA1, always slot 0) lived at 9F12E518 - only the LOW BYTE was zeroed, the same as 01:50 (HSF_LocPanel,
  C1A7FC24 -> C1A7FC00). The 0x100 bytes before the buffer ended in NUL-separated XML text:
  ` trait="_sl` `<gt` `0.8` `gt` `<` `visible` `<` `image` - the tail of S.A.C.K.'s Cx button inject (SACK Build.gek)
  - with its last NUL at the block's last byte, and the zeroed byte right after it = buffer[0].
- The writer, from fnv_decomp (src/bsmenu/menu.cpp) LoadCompressedXML 0xA1CE70(apFilename, apFileData): with data,
  ifileSize = strlen; `pbuf = new char[ifileSize]` (no +1); copies while dropping \t \n \r, a space after a space or
  '>', a space before '<' / '>', " />" -> "/>", comments; then `pbuf[ipos] = 0`. A compact one-line XML loses nothing,
  so ipos == strlen and the 0 lands one byte past the block. (The '\n' after closing tags is only added past 100000
  chars on a line.) Not byte-checked: the exe on disk is SteamStub encrypted.
- UIO v230 export ordinal 10 UIOInjectComponent = LoadCompressedXML("jip_temp.xml", xml) + Tile_InsertIncludedFiles
  0xA02D40 + Tile_ReadFile 0xA01B00 - it copies nothing itself (its own string copy at 0x14A6 is len+1, correct).
  Without UIO, JIP writes jip_temp.xml and the engine reads it through the same function (file branch, same missing +1),
  so removing UIO would not help. Real XML files have whitespace, so the file loads are safe in practice.
- Why it bites here: Psycho Engine Fixes allocator=2 (gheap) packs size-class blocks with no header or padding, so the
  stray 0 hits the neighbour; a padded heap usually absorbs it. Thousands of injects per skin switch make a hit on a
  live pointer likely (crashes 22:58 .. 15:45, text-like eip / "E_DI" / corrupt stacks).
- Fix: every InjectUIComponent XML string ends with a space ("%z ", or a space before the closing quote of a literal):
  the copy drops a space after '>', so ipos <= strlen-1. tools/inject_pad.py pads files; gek_lint flags a missing one.
- Cleared on the way: Stewie's Tweaks UI::Inlines (GetOrCreate 0xA0101B lookup, sort 0xA01160, reaction map,
  SetString 0xA0A353 skip, HashKey blob 0xA0D1B0 = read-only hash, trait-name caches - no string writer), Psycho's
  tile_get_or_create_null_slot_guard (0xA01000; compacts NULL slots under CS 0x11F3330, never fired), ITR NVSE
  OnTileValueChangeHandler hooks (stack copy only), xNVSE / JIP caches.
- Live hook owners (v3 startup dump): 0xA01000 -> psycho_engine_fixes.dll+A2C30 (guard), inside it +021 call ->
  nvse_stewie_tweaks.dll+33A30 (TileGetValue_); 0xA09200 -> stewie+33610 (RemoveFromReactionMap); 0xA0A300 SetString
  -> itr-nvse.dll+33749 Hook_SetString; 0xA0A270 SetFloat -> itr+33698 Hook_SetFloat (+085 call -> stewie+33B10
  OnSetTileValueFloat); 0xA09330 ~Value -> itr+338C9 Hook_ValueTeardown (+013 -> stewie+33610); 0xA09410
  UpdateReactions -> itr+3383F Hook_UpdateReactions; Insert 0xA0CD50, TraitNameToID 0xA00940, Tile_Release 0x9FF690:
  no hooks.

## 2026-12-19 - B.O.N.E.R. figure magenta on a white HUD (Nexus bug, chat/boner-white)
- Report: HUD colour set to full white with the R G B sliders at max -> the B.O.N.E.R. body figure turns purple; amber,
  green etc. fine. The reporter's screenshot (imgur Y3ujxS8, UMP45 figure) samples ~ (205,31,208) on the full parts, the
  effect frame (Color=HUD) and the outline (HUD,190) are magenta too - so every FORESKIN colour `HUD` was wrong, not
  the gradient. (S.H.A.F.T. beside it was white = its @Bone custom colour.)
- The sliders are Stewie's Tweaks bAddRGBSliders (nvse_stewie_tweaks.dll 0x100398a0 / 0x10039a40 / 0x10039bd0): each
  writes cvttss2si(pos / (count - 1) * 255.0) into byte 3 / 2 / 1 of the HUDMain system colour value (= uHUDColor,
  0xRRGGBBAA) and keeps the alpha byte, so white = 0xFFFFFFFF (alpha FF from the game's presets).
- GetNumericINISetting returns it exactly (xNVSE GameSettings.cpp Setting::Get: data.uint as double), but DxHud split it
  with `Floor (fHSFV / 16777216)` and **Floor takes a 32-bit float** (xNVSE Commands_Math.cpp Cmd_Floor_Execute:
  `float arg; ExtractArgs(..., &arg); *result = ifloor(arg)`, kParams_OneFloat). 4294967295 / 16777216 =
  255.99999994 rounds to 256.0f -> R = 256, the rest = -1 -> G = Floor(-0.000015) = -1, B = 255. HUD = 256,-1,255 =
  magenta (G clamps to 0 in the shader, R 256/255 just reads as full red).
- Which colours break: R rounds up when the low 24 bits are >= 0xFFFF80, i.e. G = 255, B = 255 and alpha >= 0x80
  (white, and 0xFE.. / 0x80.. reds with full G and B). Amber 0xFFB642FF, green, blue, the user's 0xBFBEBEFF: fine.
  G and B cannot round up (their quotients stay exact in a float); checked by a float32 simulation over 200 000 values.
- Engine side cleared: a tile's red/green/blue go to the shader as floats / 255 (tile_ob1_variant.cpp Tile_UpdateTile
  flags & 8, no byte wrap); the figure textures are pure white (all BONER / EFT figure dds checked).
- Fix (DxHud.gek): after each Floor, step back by one when channel * divisor > value (the products are exact in the
  script's doubles), then clamp each channel 0..255. Tested in game 2026-12-19
  (uHUDColor 0xFFFFFFFF: figure white / hurt parts amber, no magenta pixel; merged to main).
- Rule: Floor / Ceil / every kParamType_Float argument is a 32-bit float - an argument above 2^24 (or a quotient just
  under an integer) loses precision. Check the result back in the script's doubles.

# 2026-12-19 menu clicks fired the weapon (QQ report, branch claude/project-thread-cofs78)
- Report: FORESKIN 1.4.1 + S.A.C.K. 1.1.1, huge B42 / kNVSE load order; video shows real shots on clicks in the S.A.C.K.
  grid (mouse mode) and in F11. Which mod does it is NOT known (most of the player's mods are not on the owner's PC).
- xNVSE (Commands_Input.cpp, Hooks_DirectInput8Create.cpp): DisableKey / DisableControl = one user+script flag pair per
  key, not counted; EnableControl 4 clears key 256 too. TapControl / HoldControl inject only when not script-disabled.
  Buffered GetDeviceData is not filtered (the game uses it only for keyboard typing, fnv_decomp).
- fnv_decomp: attack = PlayerCharacter_Update 0x93E860 -> CheckUserInputAttacks 0x948310 -> Controls_GetUserAction
  0xA24660 on the mouse state read by GetDeviceState in Controls_UpdateValues 0xA23010 (+0x1B30 now, +0x1B44 last frame).
  With an XInput pad connected only the pad is read. VATS uses ForceUserAction(4) 0xA24280 (sets +0x1B30 itself).
  Whole attack skipped when PlayerCharacter+0x680 & 8 (DisablePlayerControls 'fighting'; bit 1 = movement hides the
  HUD, bit 8 does not; setting bit 8 via 0x95F590 holsters the weapon; saved in the save; plain EnablePlayerControls
  clears all 7 bits). Not used.
- Psycho Engine Fixes' dashboard (github acidpointer/psycho, psycho-engine-fixes-helper/src/input.rs) blocks input by a
  vtable hook on the game's DI devices (0x011F35CC +0x2C / +0x30) GetDeviceState / GetDeviceData, zeroing after the
  original call. FORESKIN.dll 1.4.2 does the same for the mouse buttons only (UpdateMouseBlock / HookDIGetState) while
  F11 edits without a game menu or S.A.C.K. _mm = 1; buttons stay cleared after the block until all are up.
  Log lines "mouse block: ...". DLL sha256 11f2f1d6c73fe8a6. UNTESTED in game.
- Editor .gek: EditStart now also DisableKey 256; EditTick takes control 4 / key 256 back (0607967). UNTESTED.
- Owner tested the mouse block in game 2026-12-19: "ok,work". Merged to main; main's DLL rebuilt from merged source.

## 2026-12-19 - FORESKIN 1.4.2 release prep (release/1.4.2)
- Addons.gek / AddonBeg.gek: a folder under Config\FORESKIN\Addons without addon.ini is skipped silently (JIP
  FileExists "Config\FORESKIN\Addons\<name>\addon.ini", path from Data, as DxWpnIcon's texture checks). B.A.N.K. keeps
  bank.ini / style.ini in Addons\BANK and logged "addon BANK: addon.ini not found ..." every load. The warning stays
  (reworded "BaseHeight is missing in [Addon] of its addon.ini") when addon.ini exists. Untested in game: whether
  FileExists sees a Config file through MO2's VFS (if not, only that warning is lost).
- Skin Guide "(1.5.0)" tags were the dev name of what shipped: [Opt.] / [Ini:] -> (1.4.1), Rotate / Grow / Stretch /
  StackOn / MaxWidth -> (1.4.2). Script comments still say 1.5.0.
- Zip FORESKIN-1.4.2.zip sha256 95cfea5dacb2829b, DLL 61d137356a0f1a79.
# 2026-12-16 Nexus crash on 1.4.1: S.A.C.K. with the EFT font on the Vanilla skin
- Windows player, Vanilla skin, EFT files present: crash ~1 s after "==== S.A.C.K. 1.0.3 active" (CrashLogger
  EXCEPTION_PRIV_INSTRUCTION, eip in the stack, ecx = a text tile's NiNode under HSF_Root/SACK whose child was freed,
  render pass). FORESKIN.log: "sack: fonts 27 / 28". addon.ini [SACK] Font=3 stopped it; NoAddonDefer=1 did not.
- Fonts.gek chose 27 from FileExists of the .fnt only. Now also needs xfonts\FORESKIN_EFT.txt and skin [Fonts]
  Design=27. Why 27 crashed on his game (txt missing? left-over .fnt?) was not confirmed.
- Text tiles show as "(null)" NiNodes in CrashLogger's child lists.
- WriteStringToFile log: the reporter first sent FORESKIN_editor.log; the script log is Data\Config\FORESKIN\FORESKIN.log.
- 2026-12-17 same reporter on the EFT skin with S.A.C.K. 1.1.1 (FontText 27 / FontBold 28 default -> SACK 27/28): crash log
  IDENTICAL (eip 0x001AF7DC, ret 0x00A59C76, ecx = text node under SACK with a freed child, TileText SACK/Nm on the stack,
  ~1:30 played, grid not built) -> deterministic on his PC. His Bender files parse (FontFit: Bold caps 18) and the EFT
  skin's own 27/28 texts work; only SACK's texts in 27/28 crash. Changing SACK Font fixed it again. Not reproducible on
  the owner's Proton (EFT + Font=27, Vanilla + Font=0, grid opened). JIP LN loads xfonts (patches_game.h
  InitFontManagerHook): ids 10-89 with no / failed file point at font 3, so "font not loaded" cannot be it on current JIP.
  Owner's pick: keep Bender, document Font=3 (README, addon.ini, Nexus). Revisit if a second report comes.
- 17:36:25 crash in the first dev test of the candidate (CrashLogger.2026-12-19-17-36-25.log): eip 0x4D524F46 = "FORM",
  xNVSE ScriptUtils.cpp:4786 <- Cmd_SetFunctionValue <- ExecuteSingleLineLambda <- HandleCallWhenScripts (a CallWhen /
  CallWhile condition lambda - none in FORESKIN / its addons; B42 Optics / FireMode, HIPControl, ALD use them), ecx = a
  DELETED TESForm FF006CF3. 3 s after the skin was ready, no action; value check 4 s before: 0 broken. First text-eip
  crash after the inject padding (15:57). Not tied to a 1.4.2 change. The next session (17:36:58, same candidate) did not crash; owner
  decided no A/B test. Watch for more text-eip crashes after the padding.
- Uploaded 2026-12-19 by the owner (FORESKIN 1.4.2). The editor's Fit help still said Shrink is the default (fixed after
  the release, next DLL).
- 17:45 FORESKIN-1.4.2.zip re-packed for a re-upload with DLL d27eaad930a7a865 (Fit help text): sha256 e2b9331be7ed3b8e;
  only FORESKIN.dll differs from the first upload (5f53c1e78dc96a89).

## 2026-12-19 - stock barter sources: what the trader side of the stock BarterMenu holds (chat/bank-owned-stock)
Nexus report: with Ammo Vending Machines 2.05 (newvegas/mods/72896) the B.A.N.K. trader side was empty
(log "merchant AVM Vendor (FC000AEC), caps 0, no merchant container"). AVM's activator script empties the hidden
AVMVendorNPCREF (ACHR in AVMCell, no XMRC, base NPC with no factions) and AVMContainerREF (CONT ref in the same cell,
XOWN = the base NPC AVMVendorNPC), AddItems 100 magazines of the weapon's ammo list to the container, then
`AVMVendorNPCREF.ShowBarterMenu -100` and puts the barter GMSTs back in the same frame (fBarterBuyMult 0,
fBarterBuyBase AVMfPrice*0.5 only while the menu inits - B.A.N.K. reads the menu's own mults through FORESKIN.dll /
JIP GetBarterPriceMult, log "buy x1.5000 (JIP 1.5000)", so its prices are right).
Engine (fnv_decomp, ~/fnv_src):
- InitInventoryMenu 0x0072d250 -> RebuildInventoryLists(0) 0x0072dc30 -> TESDataHandler::UpdateInventoryForReference
  0x0046f310 builds one merged copy (pBarterContainer): (a) the merchant's own inventory, (b) the ExtraMerchantContainer
  (0x3c, FUN_00421400 = what JIP GetMerchantContainer reads), (c) TESObjectCELL::FillBarterContainer 0x0054b260 on the
  merchant's parent cell; then drops the merchant's current-weapon ammo stack. IsFilteredFromBarter is applied after.
- FillBarterContainer: every ref of the cell (its ref list, persistent too) with !GetDisabled && !IsDeleted &&
  GetOwner && IsAnOwner(merchant, 0) && ref != XMRC container. Form type 0x1B (CONT): its whole inventory copied
  (entries keep the container as OriginalReference). Loose items (0x18 0x19 0x1A 0x1D 0x1E 0x1F 0x28 0x29 0x2E 0x2F
  0x32 0x67 0x6C 0x73 0x74): an entry with OriginalReference = the world ref, ownership removed.
- TESObjectREFR::GetOwner 0x00567790: own XOWN, else a linked ref's owner, else the encounter zone owner, else the
  parent cell's owner. IsAnOwner 0x005785e0: owner == the actor's base (+0x148 first, else GetBaseObject) -> yes; a
  faction owner only with bUseFaction or the faction's allow-sell flag (TESFaction_GetAllowSell) and the actor in it.
- A buy (CompleteBarterTransaction 0x0072fd10 -> ProcessInventoryRecords 0x0046f640) takes each entry from its
  OriginalReference (container: vtable+0x17c to the player; world ref: picked up). Caps the player pays and items the
  player sells go to pTarget3 = the XMRC container, else the merchant - never to the cell containers. The trader caps
  shown (UpdateCapsLabels 0x0072db60, m_i90) count the merged copy, so caps in owned cell containers count.
B.A.N.K. now (Srcs.gek, called by Make.gek before Pack.gek): *BkSrc = XMRC container, the containers in the merchant's
parent cell (GetFirstRefInCell cell 27 0 0 / GetNextRef) that are not disabled and whose owner (GetOwner, else JIP
GetOwnerOfCell of the cell) is the merchant's GetBaseObject or JIP GetLeveledActorBase, then the merchant. Pack / Info /
Deal read *BkSrc; the trader caps total adds the caps in the owned cell containers and a sale the trader pays draws
from them after the merchant (stock pays from the merged copy; exact source ref not worked out). Not copied: owned loose
items in the cell (a buy would need a pick-up path) and faction owners (no command reads the allow-sell flag), the
encounter-zone owner step, the merchant's current-weapon ammo filter. Whether xNVSE GetOwner already falls back to the
cell owner is not checked (harmless: the explicit fallback gives the same owner).
- Tested in game 2026-12-19 21:05 (owner "販賣機 work"): FORESKIN.log shows 14 opens of AVM machines, each
  "stock source - owned container AVM Container (FC000AEA)" + "no merchant container, 2 stock sources", side 1 4-12
  items. No DEAL line in that log (no buy logged). No normal trader was opened in that session.

## 2026-12-19 - B.A.N.K. loose owned items + load-order scan (chat/bank-loose-stock)
- Scan of the owner's 254 plugins (profile "M - Vegas Shaders Test", scratch script lo_scan.py, not in the repo):
  612 actors with vendor service flags or XMRC. A) owned loose items in their cell, after the stock merchant filter:
  54 traders, 2613 refs (Mick 168 ~18k caps incl. Functional Post Game Ending uniques, Gloria Van Graff 95 (Van Graff
  Overhaul: 39 weapons 56 ammo), Contreras 51, Cliff Briscoe 102, Miguel 97, Chet 83, TTW Pronto 37 / Haley 106 / Karl
  106); Gun Runners none. B) faction owner with allow-sell (FACT DATA dword flag 0x200 = TESFaction_GetAllowSell
  0x00578770, +0x34) and the merchant in it: 10 real traders (Gloria Van Graff: VanGraffFaction 66 weapons 109 ammo 50
  mods; TTW Moira, Shakes, Anthony Ling, Lydia Montenegro, Murphy; 3DNPC Volt / Johnson; TLD Harry Van Graff), plus 13
  generic scavenger entries. C) merchant-owned containers: 68 traders, 379 containers.
- Merchant list filter in the stock menu: RebuildInventoryLists fills the merchant side with IsFilteredFromBarter
  0x0072e6c0 (service flags: 40/41 flag 1, 24 flag 2, 31/50/103 flag 0x400, 46 keys never, 49 value>0 and 0x400, 25
  flag 8, 47 by equip type 10/11/12/13 -> 0x20/0x40/0x10/0x4; plus playable / name / gold) and the player side with
  BarterMenu_PlayerFirstPassFilterFunc 0x0072e570 (playable, quest, gold, name, keys). B.A.N.K. Pack.gek uses its
  service block for the SELL side and now for the loose items; the trader's own / container items
  go through it too since 1.1.1.
- Loose buy: stock removes ownership and adds the world ref to the player (vtable+0x3d0). Loose.gek: SetOwnership
  (no owner = player) + Activate PlayerRef (default activation, no OnActivate), logs if the player count did not rise.
- BANK.dll 0.1 (2026-12-19): B.A.N.K.'s own helper plugin like OVUM.dll. BANK:FactionSell reads traits _fsh/_fsl
  (form id halves) on BarterMenu/BANK, LookupFormByID 0x004839C0, form type byte +4 == 8, flags dword +0x34 & 0x200
  (TESFaction_GetAllowSell 0x00578770) -> _fsok 1/0/-1. FacSell.gek splits the id from Sv_Construct "%i" (ToNumber
  hex of the two 4-char halves). IsAnOwner checks no faction rank for this (only membership + allow-sell). Built in the
  sandbox with the main checkout's llvm-mingw (editor/llvm-mingw-20241217): sha256 be815003aceb7f88.

## 2026-12-19 - B.A.N.K. owner chain: GetOwnerOfCell NULL at Moira by day, BANK.dll 0.3/0.4 BANK:StockRef
- Moira (TTW Craterside Supply 06003A2A) by day: JIP GetOwnerOfCell -> NULL, 85 of 97 refs without XOWN, xNVSE GetOwner has
  no cell fallback. BANK.dll 0.3 BANK:StockRef (traits _skrh _skrl _skmh _skml -> _skok) calls TESObjectREFR::GetOwner
  0x00567790 (thiscall: own ExtraOwnership, linked ref, encounter zone owner unless furniture / base type 0x1C/0x15, then
  the parent cell's DoorCell::GetOwner 0x00546A40 = cell ExtraOwnership, else the cell's zone owner) and IsAnOwner
  0x005785E0 (ref, actor, false) - FillBarterContainer's exact test. Result: owner 00000000 for every shop ref too, so
  the cell really has no owner at runtime (the plugins all give it XOWN MegatonCratersideSupplyFaction). TTW's
  TTWMegatonDoor01Script: at 20-08 h SetCellPublicFlag 0 + SetCellOwnership ... MegatonCratersideSupplyFaction; by day
  public flag 1 and the SetCellOwnership-clear is commented out - something else clears it (not found in a script scan).
  At night (22:08) GetOwnerOfCell gave the faction: FactionSell 0001FEFD flags 00000200 -> 64 loose items. So the stock
  menu sells her shelves only while the cell has the owner; B.A.N.K. does the same.
- BANK.dll 0.4: per-answer lines only with [BANK] Debug=1 in Data\Config\FORESKIN\Addons\BANK\bank.ini (read once at
  load with GetPrivateProfileIntA through the MO2 VFS); load / event / error lines always.


# 2026-12-22 (chat/crt-skin): the CRT skin and tools/hudsim
- tools/hudsim runs the real Loader / widget / per-frame scripts in Python on a made-up HUD and draws the tiles. It found, without a
  game start: wrong Frames= counts, missing pictures, formulas that cannot be read, texts too long for their place.
- Found with it in the EFT skin (not changed): [LocH2] has `Frame=ClkRoll12H2 if Opt.Clock == 1 else ClkRollH2` -> log "[LocH2] Frame=[...]
  cannot be read (Frames= needs a Frame= formula)": the clock has no second hour digit. Not checked in game.
- The CRT skin's channels: CrtFace (face + pulse), CrtRow / CrtRounds (ammo row, kind, letters, load), CrtPic (the row's picture). How they
  are packed: tools/crt/README.md. Font slots 23 - 26 (EFT / S.A.C.K. 27 / 28).
- Own channels for a skin (0.1.2; 0.1 used Var5 - Var7 and Pic7): uio/public/<Name>.txt with "<Name>\Channels.xml::HUDMainMenu" / "true" and
  menus/prefabs/<Name>/Channels.xml with root traits <_HSF+Xyz> 0 </_HSF+Xyz>. Expr.gek and Icon.gek (Source=) take any _HSF+ trait that is on
  the root, so skin.ini reads them like FORESKIN's. The same way FORESKIN's own channels get onto another mod's HUD (overlay mode, seen
  working 2026-12-03) - for a skin NOT SEEN in game yet.
- Why: Var0 .. Var7 are not free in practice. C.O.N.D.O.M.'s Tick.gek runs every frame with any skin and without asking whether the addon was
  loaded: Var0 and TintR/G/B always, Var4 back to 0 whenever no power armour is on, Var2 / Var3 / Var6 / Var7 / Var1 around power armour.
- Frames= takes 2 - 32. A text's own T/string may be set by a skin's script when the text is static (the label on the ammo box); it is
  blank again after a rebuild (F11, live switch): Tick.gek looks for the first text "- - -" and does the label once more.

# 2026-12-22 (chat/third-skin): the Outlaw skin
- Pictures of the world maps (read from the owner's game): the WRLD form's ICON, e.g. WastelandNV interface\\worldmap\\wasteland_nv_1024_no_map.dds,
  Capital Interface\\Worldmap\\Wasteland_2048_no_map.dds; Strip, Freeside, Megaton ... have none and use the parent world's. GetWorldSpaceMapTexture
  (JohnnyGuitar) gives the path. The land fills 0.1016 - 0.8984 of the picture. Any size of picture works (filewidth).
- GetWorldMapPosMults x y: 0..1 of the whole picture, y down, child worlds already turned into the parent's; does nothing in interiors.
- A round picture without a mask: HUD tiles cannot be clipped to a circle, so the map is about 50 strips of the same picture (cropx / cropy), each as
  wide as the circle there, their stepped ends under the dark rim (MapBuild.gek). Only the strips' shared parent traits change per frame.
- Choices of an Option are ONE word each: Options.gek splits the list at spaces too ("Turns with you" was never found, silently the default).
- Text that wraps: its lines = T/height over M/height (or font line * zoom). Lines.gek packs them to the base of 4 into OutLines for the formulas.
- Own channels (0.1.1; 0.1 used Var1 - Var7, which C.O.N.D.O.M. overwrites): OutPaid, OutPay, OutMate, OutMateHP, OutMateStr, OutKind, OutLines. Fonts 16 - 20 (MAPMO 21 / 22, CRT 23 - 26, EFT 27 / 28).


# 2026-12-23 (chat/skin-scripts-core): the skins' scripts moved into FORESKIN (1.4.3)
- What Outlaw and CRT had written for themselves is the framework's now: Widget=Map (Map.gek builds the tile `Map` in the widget, MapBuild.gek the
  strips and marks at MapTick's first run, MapScan.gek the marks, MapWorld.gek the picture's path - the only file that needs JohnnyGuitar), companion
  (DxMate), caps (DxCaps), hits (HitEvt = xNVSE's OnHit, DxHit), Lines.<Widget> (LinesReg / LinesTick), ammo -> picture (LibAmmoMap, DxAmmoPic).
- They run only when asked for. Need.gek { channel, channel } sets _HSF+Use...; Expr.gek, Text.gek and Icon.gek (Source=) call it; DxUse.gek (every
  15 frames) starts and stops the loops; NeedZero.gek clears the flags before a rebuild (Rebuild.gek). A new channel of that kind: Channels.xml, the
  lists in Need.gek AND in Expr.gek (it only calls Need for names in its list), Text.gek's list if it is a text, DxUse.gek, NeedZero.gek.
- Lines.<Widget> is a channel on the root (_HSF+Ln<i>), not the text's own tile: a widget may only point at widgets built before it.
- Stayed in the skins: CRT's face, pulse and the words on the paper label; Outlaw's choice of the handwriting, key names, pistols drawn larger.
- Seen in game with the skins' own copies (2026-12-22 23:47, log): all scripts compile, the map finds the Capital Wasteland's picture, own UIO
  channels work. The FORESKIN versions: simulator only.
- tools/hudsim/test_need.py: small skins made on the spot, what starts for which key. Outlaw drawn before and after: the same pictures.

# 2026-12-23 (chat/string-ids): strings and arrays stay slow after a fight or a skin build - xNVSE's list of free ids
- Seen: live switch to the CRT skin 10,396 ms (22nd 23:50:04) where Outlaw took 3336 and EFT 2344. The skin is not heavier: script work counted in
  tools/hudsim within 1 % of EFT (1.117 / 1.130 million statements, 16,596 / 16,976 UDF calls). In the stall log 21 of 29 samples of those 11 s stand
  at VCRUNTIME140.dll+E8AE (`rep movsb`), called from nvse_1_4.dll+D50CD = VarIDs::PopFirst (VarMap.h:14) in VarMap<StringVar>::GetUnusedID.
- Cause: xNVSE keeps the ids of deleted variables in a sorted list (availableIDs) and gives a new one the FIRST id, so all the others move down by 4
  bytes, for every new string and every new array. The list is as long as the most variables that were ever alive at the same time in the session and
  never gets shorter. It explains three older findings here: 12-02 (new string 1.5 -> 37-40 us in and after combat, next id 51,921), 12-07 ("slow
  arrays follow the id a new array gets": low id = long list), 12-16 (rebuild in a fight 11 s instead of 3.5).
- Measured outside the game (2026-12-23 00:48, owner's PC, wine 11.23, copies of nvse_1_4.dll 6.4.9 and of the game prefix's VCRUNTIME140 14.44), one
  string made and deleted with N free ids below one in use; arrays the same within 5 %:
  | free ids | xNVSE alone | with this FORESKIN.dll |
  |---|---|---|
  | 1,000 | 0.82 us | 0.12 us |
  | 10,000 | 7.9 us | 0.08 us |
  | 50,000 | 40 us (= the 37-40 us of 12-02) | 0.08 us |
  | 100,000 | 81 us | 0.09 us |
  | 60,000 temporary strings in one go | 3200 ms, clean-up 193 ms | 4 ms, clean-up 85 ms |
  300,000 random steps with strings and 100,000 with arrays through xNVSE's own functions: every text right, no id twice. NOT run in the game yet.
- Not known: what made the list long on the 22nd (O.V.U.M. was open 23:47:56 - 23:48:17, the editor pushed everything four times 23:49:41 - 52, there
  was a fight). In a fight temporary strings are freed only at the end of the frame (12-02), so one build in that state leaves a pile.
- Repair (editor/src/varids.cpp, FORESKIN.dll 1.4.3): NVSEPlugin_Load looks for the two places in nvse_1_4.dll by their machine code (6.4.9: +D509F
  strings, +7FB5 arrays) and lets both call TakeId: free ids above the highest one in use are forgotten (xNVSE counts on from there by itself), of
  more than 1024 left the highest is taken (nothing to move), of fewer the lowest as before. Not exactly two places = another xNVSE: nothing is
  changed. [Debug] NoIdFix=1 switches it off. FORESKIN_editor.log: "xNVSE ids: ..." at the start, and one line each time the longest list has doubled
  (from 8192): when it happens tells what makes the pile. +1452B4 = strings, +13C154 = arrays.
- Do not simplify it to "take the last id": ids of strings that live on are written into the save, and a load does not list the gaps between them as
  free, so they would grow with every load (test: 336,699 after 60 sessions, 201 with xNVSE's own rule and with TakeId).
- The DLL must stay loaded from then on (xNVSE jumps into it): NVSEPlugin_Load must not return false after FixVarIds.
- Not repaired: the end of a pile (the 85 ms). Temporary strings go from the highest id down and each is put in front of the ones before it.
- xNVSE 6.4.9 (nvse_1_4.pdb matches): VarMap<T> = 64 bytes: vars +0 (buckets, count, entries), usedIDs +C, tempIDs +18, availableIDs +24 (each keys,
  count, room), cache +30, lock +38. g_StringMap +145290, g_ArrayMap +13C130; StringVarMap::Add +D4A00, Get +439A0, Delete +AE4B0, Clean +D4E10
  (once a frame); ArrayVarMap::Create +7F90, Delete +9B50. xNVSE itself is the right place for this: VarMap.h, PopFirst.
- Tests: `sh editor/test/run.sh` (xNVSE's own machine code as bytes, 11 tests), `sh editor/test/run.sh <folder>` also runs the real nvse_1_4.dll with
  this FORESKIN.dll under wine, without the game.
- wine 9.0 of Ubuntu 24.04 aborts ("free(): invalid pointer") while it makes a prefix when /run/user/<uid> does not exist: mkdir it.

# 2026-12-23 (chat/review-fixes, chat/review-fixes-2): the whole-codebase review worked in - simulator and test programs only, NOT run in the game
Every finding with proof is in the project file code-review/all-findings.md (ids C1-1 .. X1-n). Batch 1 = what was wrong in released files, a
branch of its own that can ship alone; batch 2 = the rest, on top of it. What a later change needs to know:
- **"*" AuxVars live over a save load and a new game** (only the end of the game clears them). What a script remembers of "before" must be
  forgotten in ln_FORESKIN.txt (runs at once at a load; Boot.gek comes StartDelay seconds later and the old callbacks run until then). It now also
  sets SysPAWas / StPAOffAge, or a load looks like armour put on or taken off (C.O.N.D.O.M. played its shutdown).
- Small helpers, one job each: IsNum (is the text a number, however written), Upper (capitals, leaves double-byte letters alone), CutTxt (cut to
  bytes, no letter in half), MkCol (a marker colour), IdOut (an id out of ",1,2,"), SkinName (the skin the HUD is built from - not what
  FORESKIN.ini says), SkinFall (missing skin.ini -> Vanilla and a box), FrameXY (x / y formulas; children follow a moved parent at any depth),
  GrowSum (GrowTick returns at once while no Grow= box shows).
- **An optional plugin's command goes into a file of its own** (CmpTgtSo.gek, S.A.C.K. InfVal.gek): without the plugin only that file fails to
  compile. The same command in a big script takes the whole script with it.
- Active effects (Fx channels) run on demand: Need.gek { "FxCount", "-" } from a skin's or add-on's script, again now and then.
- "%.1f" follows the Windows locale ("0,1"): Dec.gek in S.A.C.K. and B.A.N.K. A letter typed in SEARCH and the search itself go through BANK.dll 0.5
  (BANK:KeyChar, BANK:Find) for keyboards that are not English.
- A list made again (S.A.C.K. / B.A.N.K. / O.V.U.M.) moves every index: keep the thing itself (base + condition + mods) and look its place up anew
  (QiKeep.gek).
- xNVSE writes "<no name>" for a form without a name: test `Sv_Find "<"`, not the length.
- FORESKIN.dll: CheckNeeds says which required plugin is missing (box at the start); skin.ini is written back with comments, blank lines and bytes
  as they were; F11 closes O.V.U.M. first and its mouse buttons are kept from the game too (OVUM/_mm).
- The simulator (tools/hudsim) now stops at what the game stops at: unknown commands, wrong argument counts, names it does not know. A new command
  goes into sim.ARITY.
- gek_lint also finds: Ar_List with more than 20 values, `;{}` in strings, negative literals, inject strings without the end space, scripts too big.

# 2026-12-24 (chat/bank-hooks): B.A.N.K. 1.1.1 on the game's own trade menu - read in the machine code, then run in the game (below)
BANK.dll 0.6 reads and drives the open BarterMenu (1053, singleton [0x011D8FA4]); the scripts only draw. What was found:
- **BarterMenu**: +0x24 = 1 fully open (2 fading out, 4 hidden, 8 fading in), +0x80 trader, +0x84 signed total (float, more than 0 the trader pays),
  +0x88 discount, +0x8C / +0x90 caps player / trader (refreshed at the end of a rebuild), +0x94 / +0x98 mults, +0x9C / +0xA0 filters, +0xA8 player
  list, +0xD8 trader list (item = tile, record, hidden byte), +0x10C / +0x114 picks bought / sold ({record, next}), +0x11C deal made.
- A record: +0 list of ExtraDataList* (one per stack), +4 count, +8 form. The two lists ARE the whole stock (0x0046F310: merchant, his container,
  owned containers and loose things of the cell). Hidden byte 1 = left out by the game or by a mod's filter (Stewie's bBarterCheckActorBuySellFlags,
  ITR, JohnnyGuitar): not for sale. That is why the VendorFilter key is gone.
- Price: 0x0072ED00 cdecl(tile, record), the side comes from the tile. Unit value 0x004BD400 (steps of 0.1, below 0 = quest item).
- **Rounding**: the engine floors the signed total, so a purchase rounds UP and a sale rounds DOWN. Released 1.1 and batch 1 have it reversed.
- **The deal** 0x0072FD10, reached by click id 13 (0x0072D770) after the picks are filled in. No test at all in there: it never asks whether the
  player has the caps, a trader who is short pays only what is there. BANK.dll tests both first. It plays the caps sound itself.
- Buying (0x0046F640) goes by the form and takes the stacks in the order of the merged list, not the one picked: BANK.dll puts the picked stack's
  extra data first. Only one stack of a form can be taken in part, and it must be the last. A pile lying on a shelf taken in part loses the rest:
  such rows are left out of the engine's deal and done by Deal.gek (op 3: SetRefCount + AddItem).
- Rebuild 0x0072DC30 thiscall(menu, 0) destroys all rows; with an empty list under a filter it steps the filter on (fine at filter 0).
- **Esc**: 0x0070E686 is reached only in the frame Esc goes down, also with a message box on top: ask for the top menu (0x00702450) first. Stewie's
  Tweaks patches the same place without calling on: BANK.dll takes over what it finds there. EscCloses=0 leaves it alone.
- **Typed keys**: 0x00A23820 gives 0 nothing, 1 down, 2 up, one key-down a frame. Pass every release on, or the game keeps the key down. No repeat.
  In menus it runs on the main thread.
- Both hooks go in at the first trade, and take nothing once BANK:Frame stops coming (script dead, menu closed, another menu on top).
- ITR:OnMenuListRefresh is thrown away by every load (FlushOnLoad): the handler is set again at every BANK:Open. Without itr-nvse.dll BANK.dll sees a
  rebuilt list by itself (it compares the lists every frame).
- A script's SetUIFloat makes no new trait: BANK:Open makes the traits the events use.
- Tests: `sh editor/test/bank.sh` (needs wine and the toolchain): text input, planning, letters, and the real BANK.dll against a stand-in for the game
  at the game's own addresses. `python3 tools/bank/play.py`: the .gek scripts themselves, through hudsim, against a stand-in for BANK.dll.
- **First run in the game (2026-12-24 18:56, self test at Moira Brown: 11 PASS, 2 FAIL, 2 SKIP, 1 NOTE)**: every plain stack of 2 or more of the
  trader's was refused (answer 4). Cause: 0x00418770 (count of a stack, extra 0x24 at +0xC) returns a SHORT in ax, the upper half of eax is what is left
  of a pointer; read as int it is less than 0 when the game's heap lies above 2 GB. Single things carry no count (eax = 1, clean) and were fine. Fixed in
  BANK.dll 0.6.1. Check the width of every return value of an engine function, and let a stand-in leave rubbish in the unused half.
- The trader's goods, confirmed: a plain stack gets a new ExtraDataList with OriginalReference (0x20) and, from 2 on, a count (0x24); the plain row lists
  all of them, special ones are rows of their own. Two cases where +4 may be more than the lists hold (scripted base container forms, weapons from
  levelled lists): not seen, such pieces would be refused.
- Moira's prices were 1.5 % over value x mult: one factor fits all of them (entry point 17, a perk or a mod). BANK.dll takes the engine's price, so what is
  shown is what is paid. The self test works the factor out by itself.
- Esc, LEAVE and Tab all close the trade (Tab through the game's own hidden button: no "LEAVE at" line then).
- **Runs 2 and 3 (BANK.dll 0.6.1)**: Moira 13 PASS 0 FAIL 3 SKIP, Chet 17 PASS 0 FAIL 0 SKIP 1 NOTE; the owner bought 25mm Grenades 10 + 10 by hand. Shelf goods work:
  a single thing leaves the shelf (the owner looked), of a pile the rest stays.
- The NOTE is a ref that was picked up in the normal way: the pick-up 0x00953FF0 -> 0x00572270 sets form flag 0x20 (deleted) and takes the model out, never 0x800, so
  GetDisabled stays 0 and GetRefCount 1. Not a free copy.

# 2026-12-24: first game run of 1.4.3's Expr.gek and Need.gek - they did not compile
- nvse.log: "Error line 207 / Could not parse this line" (Expr.gek), line 16 (Need.gek), then hundreds of errors (every formula). Both lines were
  Sv_Find (sTok) "|a|b|c|" (from 5793fe6). Sv_Find, Sv_Count, Sv_Replace, Sv_Insert, Sv_Compare, Sv_Length ... are old commands: the text they
  work ON is a string variable's number (kParamType_Integer, xNVSE Commands_String.h) and is parsed by the game's own parser. A "literal" there
  is no number -> the line fails (checked in the game's code: quotes are dropped, then only a number or a variable will do; run in the game
  19:10 with the fix: 208 of 208 CRT widgets, no error). "0123456789" there IS a number: NotifyMsg.gek compiled and never found a digit, so "5 Stimpak(s) added" never
  became Stimpak x5 (1.4.1 too). The pipes have nothing to do with it (Sv_Find "|4," sText runs).
- Write the list into a string variable first, as Expr.gek always did with its digits. An expression in brackets works too. gek_lint checks it.

# 2026-12-24: what the self test found in the game (chat/selftest), and the repairs
- A wrapped line gets wider than its wrapwidth: 709 HUD units with 683.3 (Bender, zoom 70). The game's layout pass (0x00A12FB0) adds up
  int(width + spacing) of every letter and breaks the line when THAT passes wrapwidth / zoom; it draws with the fractions. The loss per font
  (.fnt files): 3 - 6 % for ours (up to 10 % for a line of thin letters in Outlaw_Wood, 7 - 12 % in Outlaw_Script: those can still run over a
  little). TextFit.gek: wrapwidth = MaxWidth, or 6 % less once the full-size line (M) does not fit (MaxWidth / MinFit) - always less would break
  lines that just fit, and every line Fit=Both has shrunk to MaxWidth. tools/hudsim breaks lines by the same count now; its widths for the
  test's lines are within 5 units of the game's.
- EFT tracker rows had no MaxWidth: now 1040, WrapFrom=Top, the row's plate = Stretch=W + Grow=NtfQRow<n>+0, all of row n StackOn=NtfQRowBg<n-1>
  StackDir=Down, the lower corners StackOn=NtfQRowBg4 (so they stand after row 4 in the file: StackOn needs its widget above). The line through a
  done task: GrowTall=0 (else it becomes a grey block as high as the extra lines), it crosses the first line only.
- Vanilla's tracker rows still run on in one line (small font, no plate).
- Banner / card / tracker faded in with the text before: game strings reach the text tiles every TextEvery (6) frames only. The scripts set
  HSFReg/_tcn 99 after writing their strings: the driver's next run is then a slow one.
- `python tools/hudsim/test_long.py . [picture.png]` checks all of it (12 faults with the old scripts). Run in the game 2026-12-24 23:25 (EFT):
  cards, tracker rows and banner right. A text tile is higher there than in hudsim (20 against 14.5 units at size 18, the rest is empty room).
  Afterwards, only here and not run in the game: the line through a done task ends with its letters, line breaks in SkinFall's message box.
- [CdmNeeds] "Text can hold at most two {Channel} parts" (C.O.N.D.O.M.) is already repaired on chat/condom-review.

# 2026-12-25: Return inside a loop breaks the loop of the script that called (first game run of batch 2)
- Seen in the game: every skin was only half built - EFT 13 of 333 sections, CRT 137 of 222, Vanilla 24 of 77 - always up to the first widget
  whose X is a formula. nvse.log: "Error in script FF004088 (nvseRuntimeScript356Loader) / Unexpected token type 115 (73) encountered / Failed to
  parse script data / Offset: 0x007F". Frame.gek asks the new IsNum.gek there, and IsNum left its While with Return.
- Why (xNVSE 6.4.9, Loops.cpp, Commands_Scripting.cpp): LoopManager is one stack for all scripts. While / ForEach push, Loop (Continue) and Break
  work on the top, Return pops nothing. The Loader's Loop got IsNum's While: its condition is read at IsNum's offset in the Loader's code. A script error
  inside a loop leaves the loop there in the same way. With no loop running in the scripts that called it does no harm (the next loop
  goes on top of it), so older ones never showed.
- Repaired: IsNum, Upper (core, B.A.N.K., S.A.C.K.), and the older ones NotifyMsg (the same card again), S.A.C.K. Boot, BuildGrid, BuildMark, the
  B.A.N.K. test's Boot. NotifyMsg runs from the game's message event: two like messages, while a script of any mod gives things out in a
  loop, could stop that script. Maybe also the reason for older riddles (18 compasses, S.A.C.K. 0.12.1's jump back) - not proven.
- By the same source a While whose condition is false at once takes its loop off again: nothing is left behind.
- `GetFormIDString aQ[i]` (NotifyQNew.gek line 80) is "Could not parse this line": no card for a new quest, and the file was compiled again at every look.
- Neither the lint nor hudsim knew either mistake; both do now (`python tools/hudsim/test_gek.py`). With the old scripts hudsim stops at
  the same widget as the game (Vanilla: 24).

# 2026-12-25: places far away on the map (second game run of batch 2)
- `Player.GetRefsInCell <cell of the land> 32 8 0 33000 180 MapMarker` finds the loaded cells only, five by five of 4096 units (uGridsToLoad), whatever
  depth and distance it is given: xNVSE asks world->cellMap, which has the loaded ones. Outside Megaton 5 places, with 5 / 20000 too.
- The world's own cell has them all: `GetWorldspacePersistentCell <world>` (JIP) -> `Player.GetRefsInCell <that> 32 0 0 33000 180 MapMarker` = 48 (18 within
  20000), 386 places in the TTW Capital Wasteland, 7996 references in that cell; 50 calls took less than a millisecond. The sixth
  number is the widest angle from where the caller looks: 0 is "straight ahead only" = 0 references (the older measurement).
- JIP's `GetFormRefs MapMarker` gives the places of all worlds and buildings (1131, 1 ms).
- MapScan.gek asks the loaded cells first (as before 1.4.3), then the world's cell for the rest, as far as the round part goes (the map picture is
  about 313000 units wide in the Mojave, 260000 in the Capital Wasteland, 109000 in Zion and Big MT; the round part shows 1 / zoom of it).

# 2026-12-25: the hit flash and chems (DxBody.gek; second to fifth game run of batch 2)
- Seen in the game: HP = GetPermAV Health (level, perks, 20 for each point of Endurance that has no end: clothes) + GetAVMod Health
  (JIP: all Health effects, a chem's and an armour's) - the damage. 367 = 327 + 40 with an armour, 427 with Buffout: its own +60; its Endurance
  (6 -> 10) gives no HP. The first repair (ef45668) counted 20 HP a point on top: a red flash when it was taken, a heal glow when it ended.
- A perk's own HP (Life Giver, +30) stand in BOTH numbers: GetPermAV counts abilities, and JIP's GetAVMod sums every active effect with the "recover" flag, an
  ability's too - and it is among the effects one frame before GetPermAV and the HP move (seen: effects 40 -> 70, then own 327 -> 357 and HP 367 -> 397). The sum
  of both therefore jumped by 60 for 30 HP: a red flash when the perk came, a heal glow when it went (sixth game run).
- So DxBody.gek looks how far each of the two moved since the last frame and takes for the HP's own move whichever leaves the least: both, one of the two, or none.
  What is left is a hit or a heal. (A heal of just the size of an effect that ends in the same frame would be missed: not seen, one frame is 16 ms.)
- `python tools/hudsim/test_body.py`: a hit, a heal, Buffout, clothes, an armour, a new level, a perk (with a frame between and without, while HP come back, with an
  armour): 25 cases. The script with the sum fails 5 of them, that of ef45668 11, the one before it 16.

# 2026-12-25: a house's own north (compass, round map)
- Half of the game's houses have a north marker that is turned: 192 of the 388 inner cells of FalloutNV.esm, 64 of 420 in Fallout3.esm (angle not 0). The game's map
  of the house is turned by it; FORESKIN's compass showed the world's north (Craterside Supply: 180 degrees off). It did so since the first version.
- JIP's GetCellNorthRotation (56.85) gives the marker's angle with the other sign (-180 for 180). You look, on the game's map, to your angle + that number:
  JIP's own small map turns its arrow by -(rotation + angle) (jip_fn_minimap.h, SetFloat(s_cellNorthRotation - rotation.z)).
- DxNorth.gek keeps it as "*HSFNorth" every frame; Data.gek adds it to PlayerHeading. Marks and hits are kept as PlayerHeading + an angle from where you look
  (MarkerTick, HitEvt), so they follow by themselves. MapTick.gek takes it off again: its marks lie by the world's axes.
- In a file of its own because Data.gek must compile with an older JIP (nothing newer than 55 was needed before 1.4.3; MapScan.gek needs 56.80 now).

# 2026-12-25: smaller things the game answered (self tests of batch 2, chat/selftest)
- A % in a name comes out twice: `Sv_Construct "%n" rForm` makes "50%% Buffout" of "50% Buffout". xNVSE doubles the signs of a text it puts in, and the last
  snprintf, which takes them off again, runs only when the format itself has a number or a %%. A "%z" beside a "%g" goes through it once more. `GetName rForm`
  gives the name as it is (the same GetFullName without the doubling, Commands_String.cpp). Repaired in every place where a name stands alone, 25 (S.A.C.K. 8, B.A.N.K. 6,
  core 11; the released versions have them too). As it is: "pct" for the % of effects and companions (StrSafe.gek). Left as they were at first: "%n" with a number in the same
  format ("BUY  %n  x%g ...": the last snprintf makes one sign of the two) and the log's lines with "%n". THAT WAS WRONG, the first of them froze the game: see "a % in a name
  can take the game down" below; no "%n" is left. Among the owner's 249 plugins only one container ("50% Condition Weapons") has such a name; the other 104 are effects.
- Outside, DxClock.gek compares the name of the worldspace with the place's: "50%% Megaton" was another one than "50% Megaton", so the place showed as an area of its own, and
  the way from a named place into the open land counted as an arrival.
- A text of the game put in with "%z" beside a number is read as a format itself ("% B" of "50% Buffout"!): six log lines did that with names (Debug Verbose and the bench only),
  no text for the screen. Joined with + now. gek_lint finds both kinds; tools/hudsim/gek.py treats formats as xNVSE does (tools/hudsim/test_gek.py).
- A single % in a tile's text is drawn as it is ("15 %" in S.A.C.K.'s INSPECT), a doubled one doubled: the picture shows both.
- A XML for InjectUIComponent needs its names in double quotes (%q): `<rect name='X'>` makes no tile, and nobody says so.
- A number in a trait is no text: JIP's GetUIString gives "" for it.
- The rows of the game's own trade menu have no name of their own: every child, `*:N`. JIP's GetUIString and IsComponentLoaded count N from the tile made last, which is 0
  (the scroll bar and the box, without a text, come at the end); xNVSE's GetUIFloat counts from the one made first, which is 1 (0 is the last one again). So of T tiles
  text N belongs to number T - N (231 rows of the owner's pack, 2026-12-25). A listindex below 0 = hidden, there is none of it any more; _IsEquipped 1 = worn, held or
  loaded; _Value is a text ("--" for nothing). B.A.N.K. against these rows: 87 of 87 and 221 of 221 the same count and price; worn and held things are left out there,
  loaded ammunition is not.
- The game's shield over an enemy whose armour held (DDTIconEnemy, DDTIconEnemyAP: tiles of HUDMainMenu itself, at 646 846 of 1707 x 960) is drawn in every skin, also with
  HideStock=EnemyHealth, for a moment after each hit. (Since then a word of its own hides it: "the enemy's shield" below.)
- One of the owner's armours (Raider Assassin Armor), taken off, costs 2 x 38.7 HP for a moment (GetAVDamage goes from 0 to 77 and back): the game or another mod does
  that, the red flash is right.
- DamageAV, SetPos, SetAngle take a number with a point, ForceAV, SetAV, ModAV and the count of AddItem do not ("did not compile"). A variable named like a command's
  short name does not compile either (`sQl` = SQL).
- PlaceAtMe sets somebody alive down 570 to 720 units away, whatever distance it is given; a thing comes where it was told.
- The editor gave the game's keys back in the frame in which typing ended, with the key that ended it still down: Esc after "Peek key: Set" was a new press for the
  game (pause menu, editor closed). DisableKey hides a key from the game only as long as it is on, so whatever switches keys off for typing has to wait until every
  key is up again (editor/src/main.cpp KeepKeysBlocked: up for 0.1 s, 2 s at most; S.A.C.K. and B.A.N.K. have their own way and passed the same test).
- While the editor is open EditStart has switched off every key but Esc, the console's, F11, the peek key, F5 / F9 and Print Screen; typing takes those too.
- JohnnyGuitar's screen overlay (EditorIDToFormID "JG_CameraOverlayRef_PreUI_O", FF......) is a reference without a base form at 0 0 0. GetObjectDimensions on it ends
  the game (JIP, read of address 0x20), GetDistance gives 3.4e38. DxMarks.gek with it in its list lets it go, the game goes on.
- A mouse made by a program (zwlr_virtual_pointer): its first event takes the game's pointer to the lower right corner of the screen, and a click that is that event is
  lost there. A real mouse was not seen to do that.

# 2026-12-25: S.P.E.R.M. 1.4 stopped half way, a texture replaced, three fists (the owner's load order, into a scratch folder, nothing in the mods)
- Stopped and started again it goes on where it was. Killed among the weapons (352 of 802 drawn, 330 in the cache: what the last ten seconds made is made again) and among
  the pictures (937 done since the start, 182 of them made again), Ctrl+C in both (nothing lost), killed and Ctrl+C while measuring: of what the caches knew nothing was made
  again, no half file. The result after all these stops is byte for byte that of a run straight through (5445 pictures, items.ini).
- Ctrl+C could hang 1.4 for ever (never released; 1.3 has another way of working): as an exception inside concurrent.futures.wait() it leaves the locks of the jobs taken, the
  pool's own thread waits for one of them and shutdown() for that thread. run_pool takes the signal itself now and looks between two results whether it came
  (tools/sperm/test_stop.py: 4 of 5 cases bad before, 5 of 5 right now). Not tried on Windows.
- One texture replaced by a mod on top (a Mod Organizer folder in the scratch folder, its mods links to the real ones): exactly the weapons and item pictures that use it are
  made again: 1 weapon and 1 picture (once for a texture out of a BSA, once for a loose one), 4 and 4 (a loose one that four weapons use). The other 5440 / 5425 files are
  not touched, and with the mod unticked the old pictures come back.
- A loose texture changes nothing where the BSA has an .override file beside it (it wins over loose files, xNVSE): "0 to draw" is right then, the game shows the old one too.
  452 of the 961 textures of the owner's weapon icons are in such BSAs.
- Nearly blank icons of three fist weapons (WeapUniqueLoveTap, WeapUniqueJundersBrassKnuckles, BBWeapHoloTagFist): their first model (MODL) is the pair as worn on both hands,
  two small parts at the ends of 110 units, 7 to 8 high; the picture is 0.5 to 0.8 % filled. The model on the ground (MOD4) is one knuckleduster, 7.6 to 12 %, as with the normal
  Brass Knuckles. The same shape gives them 7 x 2 cells in S.A.C.K. and B.A.N.K. (Brass Knuckles: 1 x 1), and "TTW Weapon Icons" has the first two nearly blank too.
  Repaired: weapons.lay_down() (called once in sperm.py, before icons and item pictures) takes MOD4 for a fist weapon whose first model is more than ten times as wide as
  high: 13.3 to 15.1 for these, the next of the 42 fist weapons with both models 2.6. Not MOD4 for all fists: the Boxing Gloves would fall from 38 to 10 %.
  Test: tools/sperm/test_fists.py (made-up models, 3 planted faults). On the owner's load order, into a scratch folder: of 5451 files exactly these changed: the icons of the
  three, and the item pictures of five weapons, now 1 x 1 (also Dog Tag Fist and Recompense of the Fallen, the same shape; they have no weapon icon at all, wbatch.EXCLUDE).
  A name is cut to the tile: "Holotag", "Dog Tag", "Plunkett's", "Reco." in S.A.C.K. now that the tiles are one cell wide.

# 2026-12-25: rads and water at water, read out of the game's own prompt (chat/water-numbers) - from the game's code and earlier probes, seen in the game the same day (starts 7 and 8 of the self tests)
- UpdateActivatePrompt (0x00775A00) fills two pairs of number and label, tiles 35 / 36 and 37 / 38 of the HUD. A thing with a water form (an activator, form type 0x15: sink,
  toilet, well - or open water, 0x23) gets health / sHitPointsShort ("HP") and rads / sHUDRads ("Rads"), always both, also with 0. Everything else gets weight / sWG and
  value / sVAL. Which of the four show is a bit each (8, 0x10, 0x20, 0x40) of one number at its end.
- "H2O" is Stewie's Tweaks (bWaterSourcesShowH2O): sStatsH20Abbrev and minus the thirst it takes away stand in the place of health, in hardcore mode only; not while Shift is
  held or when it takes nothing away.
- In HUDMainMenu/Info the numbers are the two justify_right_text, the labels the two justify_left_text. For one and the same command the same index is one pair: with
  JIP's GetUIString 0 = the one made last (value or rads), 1 = weight, health or H2O. Look at the label's `visible`: a tile that does not show keeps the words of the last
  thing. It has to be read with GetUIFloatAlt and the index `:00` / `:01`: GetUIFloat counts from the other end ("name:index counts from two ends"). DxDrink.gek compares the
  label with the game's own three words for it (JIP's GetStringSetting), so neither the order nor the language matters. GetStringSetting stands in the scripts of eight other
  mods here that nvse.log calls precompiled (Dialogue History, MCM Extender, Item Cards ...); our Gmst.gek with GetStringGameSetting did not compile (2026-12-11).
- The words here: "Rads" and "HP" are FalloutNV.exe's own, "H2O" comes from YUPTTW.esm; the exe has "H20" with a zero. No other of the 249 plugins changes them.
- GetCrosshairRef at open water is a thing for this one moment, not a reference: no name, TgtHasName 0. The lines of the skins take the name's place there.
- What one can drink from here: 60 activators with a water form (WNAM). For a test: the metal ones have their place at their foot (Sink 0B39A3 terrible water, Toilet
  09D785 purified: 0 rads); the others hang on a wall, set down with PlaceAtMe half of them is in the floor.
- The simulator's Stage.settle() applies MoveX.<Type> / MoveY.<Type> now when the state sets TgtPrmSet (StockTick.gek does it in the game); before, a picture of a prompt showed
  every type at the place of [<Widget>] X / Y. `name:index` counts from the tile made last there too.

# 2026-12-25: the enemy's shield (HideStock=EnemyShield, chat/release-next)
- The owner wants it gone in EFT only. HideStock=EnemyHealth stays as it was (CRT, Outlaw and other people's skins have it), so it is a word of its own.
- What the game does with DDTIconEnemy and DDTIconEnemyAP: x, y, brightness when the HUD is made (HUDMainMenu_Create 0x0076BFE0: x = the enemy bar's x + its meter's - 32),
  never again; a hit that the armour held makes one of the two visible (0x0077F490, AP ammo the second) and notes the time; HUDMainMenu_DoIdle (0x00770430), five times a
  second, gives both the HUD's opacity as alpha and makes both invisible one second after the last such hit. Picture, width and height are never set.
- So visible = 0 or alpha = 0 would be undone by the game, x holds. StockHide.gek moves both to -9999, like the XP meter and the sneak meter, and keeps their x in HSFStkO for
  a switch to a skin without the word. Visible and alpha stay the game's: DtEnemyActive (DxDT.gek) still tells the hit in a skin that hides the picture.
- `python tools/hudsim/test_shield.py`: 5 skins at the start, 11 switches and loads one after the other with six hits each, skins with other words, 12 planted faults. In the
  game: start 7 of the self tests (chat/selftest-water).

# 2026-12-25: a % in a name can take the game down (start 7 of the self tests, 14:10, B.A.N.K. with a chem called "50% Buffout")
- Seen: 15 checks passed, then the pointer went from the chem to a gun and back, and at the second look at the chem the game stood still for good. No crash log. Its main
  thread was gone, 54 others lived on, so the process stayed (state Z, an empty command line) with its last picture over the whole screen.
- Read out of its memory: ConvertLiteralPercents (GameAPI.cpp, nvse_1_4.dll 6.4.9 +782D0) doubles the % of a name that "%n" or "%c" has put in, in place. It moves the letters
  behind the sign along, but not the 0 that ends the text; the 0 is written again at the very end. So the search for the next % runs on into whatever the stack held before,
  and a % there gives memmove a length below zero. Here: "BUY  50%% Buffout", 44 bytes further the % of some older text, length -28: 47519 bytes written up to the end of the
  stack, over every exception handler on the way; then 575 faults inside the handling of the fault, until the stack was used up.
- So it is luck. With zeros behind the name nothing happens, and beside a number the doubled sign even comes out right: the first look at the same chem was fine, and so were
  all earlier tests. Every "%n" with a % in the name can do it, whatever the format looks like. The released versions have such lines too (the crosshair's name, loot, S.A.C.K.,
  B.A.N.K.).
- Repair: no "%n" and no "%c" in any script (45 lines: B.A.N.K. 12, S.A.C.K. 15, core 2, and 16 in B.A.N.K.'s own test mods, which do not ship). For the screen `"BUY  " + (GetName r) + (Sv_Construct "  x%g" n)`; for the log
  BANK\LogN.gek and SACK\LogN.gek { before, form, behind }. One more of the other kind, found on a second look at all 327 formats with a "%z" beside a number: the bench prints
  string variables of other mods (BenchIds.gek). Joined too.
- gek_lint reports every "%n" / "%c", and a string variable whose number was set by hand (`Set s to n`) counts as a text of the game. tools/hudsim: a format with a % in a "%n"
  name stops the run, whatever stands beside it; test_gek.py runs GridIn.gek itself, chem - gun - chem on both sides (the old script fails there in the line that froze the
  game), and the simulator has the game's other menus now (Sim.menu('BarterMenu')).
- A skin author's own % is another matter, not repaired (simulator only, no skin or addon of ours has one): the name of a section ("[Hp 50%]", Frame.gek) and the value of an
  option ("choice | 50%,100%", the log line in Options.gek) stand in formats with numbers. In a Text= a % is fine.
- How to look into a frozen game: the process of the game runs in a namespace of the same user, so its memory can be read through /proc/<one of the threads that still live>/mem
  when the main thread is gone (/proc/<pid>/maps and mem of the process itself are empty then). The top of the main thread's stack names the first fault: nested exceptions
  lie below it, each with its CONTEXT record (tools/selftest on chat/selftest-water saves this by itself).

# 2026-12-25: name:index counts from two ends (start 7 of the self tests, 17:31; xNVSE's and JIP's own GameTiles.cpp)
- Several tiles of one name in one parent, `name:0`, `name:1` ... JIP's commands (GetUIString, IsComponentLoaded, InjectUIComponent, UnloadUIComponent) and xNVSE's ...Alt
  (GetUIFloatAlt, SetUIFloatAlt, SetUIStringAlt) count from the tile made LAST. xNVSE's others (GetUIFloat, SetUIFloat, SetUIString) begin with the last child of all as well,
  whatever its name, and go on from the one made FIRST (Tile::GetChild walks the game's list as another kind of list). So for them 0 is the first one made - unless the very
  last child of the parent has that name, then 0 is that one. A name alone is the same as name:0, `*:N` any child.
- So one index is one tile only among commands of the same kind. Beside GetUIString take GetUIFloatAlt (with a path of its own, next point); beside SetUIFloat / SetUIString
  take GetUIFloat.
- And xNVSE has ONE list for both kinds (MemoizedMap in its Commands_UI.cpp; the installed nvse_1_4.dll 6.4.9 too: +53800 and +54A00 ask the same map, by +55480): GetUIFloat,
  SetUIFloat, SetUIString, SetUIStringEx and the three ...Alt keep the trait they have found by the TEXT of its path (capitals do not matter) until some tile of some menu is
  made or destroyed. So for `justify_left_text:0/visible` the command that asked first decides which of the two tiles all the others get, those of other mods too:
  GetUIFloatAlt reads the wrong line after someone's SetUIFloat, and SetUIFloat hides the wrong one after our GetUIFloatAlt. Way out: a text nobody else writes that means the
  same, `justify_left_text:00/visible`, `:01` (the number is read by atoi, by JIP's own StrToInt in GetUIString). JIP's commands have no such list, they look each time.
  Seen in the game (start 8, 18:47): after GetUIFloat had asked for `justify_left_text:0/x` and `:1/x` (10 and 165), GetUIFloatAlt said 10 and 165 for the same two texts and
  165 and 10 for `:00` and `:01`, which is where the words of GetUIString `:00` and `:01` stand.
- In the game's prompt (Info) something is made after the two pairs (info_seperator), so labels and numbers are swapped between the two kinds: GetUIFloat
  `justify_left_text:0/visible` belongs to the word of GetUIString `justify_left_text:1/string`. DxDrink.gek mixed them. That shows only while one of the two lines is not
  shown (another mod hides it; the game itself shows both or none): the numbers of the shown line were missing and those of the hidden one stood there. Repaired with
  GetUIFloatAlt and `:00` / `:01`; tools/hudsim counts both ways and has the one list now (Sim.nth, Sim.shared), and test_water.py has the prompt with and without something
  behind the pairs, and another script that hides a line before and after ours has asked.
- Other places that mix the two, not repaired (TODO): the "prompt probe" line of the log and the search for the name line in StockTick.gek (y by GetUIFloat, the text by
  GetUIString). The moves of the rows (InfoLeft / InfoRight) use one kind only, they are right.
- What follows from it for the prompt at an item: `justify_left_text:0 10,60 'VAL' | justify_left_text:1 165,60 'WG'` in the log is x 10 = WG and x 165 = VAL, that is weight
  on the left and value on the right, as the sample in the editor had it until 2026-12-01.

# 2026-12-25: FORESKIN 1.4.3 packed, not uploaded
- chat/release-next went into main by fast-forward, 4fd90aa -> 3025b12 (19:25). Nothing pushed, no tag. bank_test/ and bank_probe/ (dev only) came into main with it, they are in no zip.
- HSF_dev_attic/release/1.4.3: zips/ with SHA256.txt, nexus/ with one file for each field of each page ("READ ME FIRST.txt": which one goes where, in which order). Made from 3025b12:
  FORESKIN-1.4.3 5cecd563344590bf, FORESKIN-EFT-1.4.3 d9de452ae3f86e0b (see the end of this part), FORESKIN-SACK-1.1.3 33b7b4d02bc37340, FORESKIN-BANK-1.1.1 a19a2b3a5e4afd37, SPERM-1.4 e372861aaeda2ad9, in
  "not announced" FORESKIN-BONER-1.0.1 684f8fb34ede9bcd. FORESKIN.dll 3832818c61221b54, BANK.dll 0.6.1 cddb11ee73b2347c. S.H.A.F.T. 2.0 and TTW Weapon Icons have the files of the last
  release, no upload. CRT 0.1.3 and Outlaw 0.2 are not part of it.
- Checked on the zips themselves: every file is the one of the commit; all 21 tests with the five mods taken from the unpacked zips; the four skins in the simulator, the same pictures as from
  the repo, no script error, nothing skipped. Four of the tests (CRT's script, three of S.P.E.R.M.) read S.A.C.K.'s items.ini, sizes.ini and cartridges.ini, which its zip leaves out on purpose.
- Both DLLs built again from the source: 3 bytes differ, the time in the header. editor/build.sh links build/*.o, and their order goes by the shell's language: with LC_ALL=C imgui.o comes before
  imgui_draw.o, in the owner's zh_TW after it, and half a million bytes differ. So compare with LC_ALL unset.
- S.P.E.R.M.: the downloads in tools/sperm/_dl are gone. build.py --python-from takes SPERM/python out of an older package byte for byte (Python 3.12.8, numpy 2.5.5, Pillow 13.0.0). The
  finished package, started by its own SPERM.bat under Wine 11 in an empty prefix, with the owner's load order (249 plugins, 7906 items), --limit 60 and --out into a scratch folder: 301 files
  byte for byte those of the same app under Linux, the two cache files the same but for the 16th digit of four sizes. 120 s, under Linux 24 s. Not seen on a real Windows.
- The change lists held against the zips: missing were the repair of xNVSE's ids (on by default), the second digit of the hour on EFT's clock, the XP bar after a load, the enemy's bar over
  creatures without a head, magazines made bigger by a weapon mod. And "35 MB smaller download" was wrong: the sheets of the posture figures were 36 MB on the disk, but 1.9 MB of the zip.
- EFT's clock had no second digit of the hour in 1.4.1 and 1.4.2 ("1 :47"): [LocH2] Frame= is written "A if COND else B", which this key did not read before FORESKIN 1.4.3. The owner's dev
  skin has the same value as a sum (chat/eft-clock-digit 4778966, right with 1.4.2 too). It is the only key of 371 sections in which his skin.ini and the released one differ.
- That comparison is with a dev copy which already had the repairs. Before them (backup deploy-20261223-010029) it was the released 1.4.2 key for key: nothing dragged since. Three values which
  1.4.2 had taken over from his own copy were evened out by the review (7ba289f), in the zip and in his dev mod: [NtfPlate2] X=1.63 Y=7 -> 0 0 (the third card's plate lay beside its text),
  [NtfCard3] Y=-149.5 -> -145 (the fourth card, the same step as the others). Of the B.O.N.E.R. figure: [BnrTorsoH] X +0.59, [BnrLArmH] and [BnrLLegH] Y=-0.29 -> 0.
- EFT 1.4.3 asks for FORESKIN 1.4.3 (page, readme): on 1.4.2 its clock has no second digit of the hour, no water line, the shield stays, the task list does not grow. Its zip was packed
  again from d0d2487 for that (19:49): of 674 files only FORESKIN_EFT_README.txt is another one. The first zip, 1f21b11398cbadf8, lies in release/1.4.3/replaced.
- The page of B.A.N.K. is newvegas/mods/101095. No LINK-TO- is left in the texts.
- main goes to GitHub with this part of the notes (owner 2026-12-25: "推上去"), before the upload to Nexus, so that the tag sperm-v1.4 marks these sources. Looked through before it, every
  commit from 8875277 on and not only the last state (2012 versions of files, 22160 lines of text that were not public yet): no key, no private address, no log or save; no file is byte for byte one
  of the 58192 loose or 596571 packed files of the game and the other mods here; the decompiled source has three `for` lines in common with ours, MUX, VUI+ and the limb HUD none.
- /tmp is memory on the owner's computer, with a limit per user (80 %). Test output there counts too: at the limit every program of the user gets "disk quota exceeded" (19:30, a wine prefix of
  390 MB from each run of editor/test/bank.sh).

## J.E.R.K. prototype (hand-charged flashlight, `jerk/`, 2026-12-24) - not yet run in game
- VegasShaders 1.1.5 draws the flashlight and rewrites the Pip-Boy light every frame (its src/effects/Flashlight/
  Flashlight.cpp:322-341), so SetLightTraitNumeric / SetNiLightValue on that light do not last. What a script can change
  is its settings: `NVRGetSetting` / `NVRSetSetting "Shaders.Flashlight.Main" "Dimmer" | "Distance"` (src/core/
  CommandManager.cpp:192-193), in memory only; the toml is written by the VegasShaders menu's Save.
- One NVRSetSetting that changes something took about 8-10 ms (VegasShaders log, at load): change in steps, never per
  frame. So flicker = `TogglePipBoyLight 0 / 1` (JIP; no argument = state; a read in the same frame as a switch lags).
- Cartographer's presets set the same Dimmer / Distance: keep the last written value, and take any other value found
  there as the new base.
- `*` AuxVars survive a load within one game session: reset them in the `ln_` script. U (scancode 22) was free in the
  active profile (inis, scripts, plugin script text); binds kept in saves cannot be seen.

## Sounds without a plugin file: volume, pitch, stopping (J.E.R.K., 2026-12-25; from the JIP LN NVSE 57.30 source, not yet heard in game)
- A copy of a sound form (`TempCloneForm UIItemGenericUp` + `SetSoundSourceFile`) can also name one of the game's own files
  inside "Fallout - Sound.bsa"; nothing has to be shipped. The game's own ambient records say `.wav` for files that are `.ogg` in the archive.
- `SetSoundTraitNumeric snd 3 n` = n dB quieter (whole numbers, only quieter), `snd 2 n` = pitch: +1 percent a step upwards,
  -0.5 percent a step downwards (n -100 .. 100, so 0.5x .. 2x), not while the record's random-pitch flag (0) is set.
  Both also change what is playing at that moment (functions_jip/jip_fn_sound.h, Cmd_SetSoundTraitNumeric_Execute).
- "PlaySound cannot be stopped" is wrong with JIP: `StopSound snd` ends every playing instance of that form,
  `IsSoundPlaying snd` asks (same file). `SetSoundFlag snd 4 1` is the loop flag (0x10). So a loop whose pitch follows a value
  (a coil hum) should be possible: clone, loop flag, PlaySound, trait 2 now and then, StopSound. Not tried.
- The game plays its reload sounds 4 - 12 dB down, equip sounds 5 - 15, UI items 16 (SNDD / SNDX static attenuation).
- 2026-12-25: J.E.R.K. ships its own wavs instead (`jerk/sound/fx/jerk/`, first 29 files, 14 groups), cut and mixed by `jerk/tools/sfx.py`
  from generated ElevenLabs takes; the takes are not in the repo (HSF_dev_attic/jerk-sfx-in). Bald's choice for the hits: the deep
  dull thunk with a little of the rattling one under it. Each group is as loud as the game's sounds it replaced (loudest 50 ms, K curve).
  `sfx.json` = dB taken off and number of files, read by `sounds.py`, which writes Sounds.gek. Order: sfx.py, sounds.py, and after a
  change of CUES or LEAD kinetic.py and squeeze.py. The set of the game's own sounds is commit d304252.
  An install has to copy `jerk/sound` as well.
- 2026-12-25 later (Bald: "add 發電嗡嗡聲, make the drum sound lower, add bit spring sound"): the thunk 5.5 dB down and without its boom
  under 170 Hz; springs in every hit (a creak in the 0.1 s before it, `sounds.HIT`, and a short twang); the generator's hum.
  The hum is NOT a loop: every stroke plays its own swell of 0.85 - 1 s that is loudest at the hit and runs down, so they overlap to
  one hum that breathes with the strokes, and it ends by itself whatever happens to the scripts. Its pitch goes up to 12 percent
  higher with the charge (trait 2, set before each play). HumOff.gek (StopSound on its forms) cuts it at every interrupt, in every
  menu and at a load. [Sound] Hum, HumVolume. 37 files, 17 groups. Not heard in game yet: StopSound and trait 2 on clones.

## A settings page without an esp: MCM Extender (J.E.R.K., 2026-12-25; read from its scripts 1.6.3 and its wiki, not yet run in game)
- MCM Extender (Stentorious, Nexus 93642; needs The Mod Configuration Menu) builds a page from `Data/MCM/<Name>.json`. No esp, and
  the mod does not need it: without it nobody reads the file. Guide: github.com/Stentorious/MCMExtender/wiki/JSON-Structure-Guide.
- option `type`: 0 heading, 1 list (up to 10), 2 / 2.5 whole / decimal slider, 3 key, 4 ON / OFF, 5 box, 6 own two words, 7 text, 8 two or
  three sliders, 9 colour. `title`, `mouse`, `suffix`, `string` ... may be a variable (`form` + `auxVar` + `key`): a line whose words change.
- a colour per line: `decimalcolor` (red * 65536 + green * 256 + blue; in the scripts, not in the guide) or `systemcolor` (2 red, 3 green). The
  whole line has one colour, title and value together.
- order after a change: SetValue.gek writes the variable, then `call` runs (`file`: value, menu, submenu, option, json), next frame the page is
  read again. "Defaults" does that for every option. With `configINI` it writes the ini itself, but only numbers and only when the
  menu closes. J.E.R.K. leaves that out: Mcm.gek writes JERK.ini at once (Set.gek) and reads all of it again (Conf.gek), so the ini is the
  only place where a setting lives.
- Set.gek changes one line of an ini and keeps the rest byte for byte: ReadStringFromFile, slices, `WriteStringToFile path 0 "%z" (s)`.
  SetINIString under Wine drops empty lines. WriteStringToFile with append 0 writes the text as it is (skin.backup.ini of 2026-12-03 has the
  size and bytes of its original), with append 1 it puts the line break BEFORE the text.
- the master switch ([Main] Enabled, "J.E.R.K.: On / Off"): Tick.gek hands over to Off.gek, which takes everything back in the first frame. The
  menu itself never touches the hands: the switch and a new device (*JERKNd) are acted on in the first frame of the game after it.
- an ini that the game has written differs from the shipped one: an install must merge it (keep the values), not compare it.
## The Squeeze's own model (J.E.R.K., 2026-12-25; Bald: "a more real engineer generator design, I like the handmade style"; not yet seen in game)
- `squeeze.nif` + `generator.dds` / `generator_n.dds` are our own model; geometry source `jerk/tools/prop/generator.py` (reference: it was built in another chat,
  textures and all are not made again by a script here; the dark lamp glass under JERKLampRed was added after it). Dial, needle, lamp and springs still use `squeeze.dds` / `squeeze_n.dds`: an install needs all four.
  The first Squeeze (scrapper.py) is commit 4959b96. `prop/press.py` is a second design with six coils that is NOT in the mod: model, textures and clips in commit a3409d4.
- Drive: rack on the lever (radius 5.275), pinion .286 = 18.44 x the lever (192 degrees for a full press), ratchet, gear A, gear B = -4.4 A, rotor = -4.7 B, so 11 turns
  of the rotor for a press. Moving nodes ##JERKPinion, ##JERKGearA, ##JERKGearB, ##JERKRotor (about their own y), numbers in squeeze.py.
- Gear A, gear B and the rotor are in NO clip: `JERK/Wheels.gek` turns them every frame with SetNifBlockRotation, as Meter.gek does the needle. They were in the clips first
  (ece23bd) and Bald saw them roll round when the device was put away: the look at the meter ended at -144 (A) and -72 (B) degrees, the stow began at 0. That looks the same
  on a wheel with five spokes, but the engine blends between two clips by the real rotation. After letting go of U at any moment it was up to 180 degrees. Rule: a multiple
  of a wheel's symmetry is no loop where clips are blended.
- Wheels.gek gets the presses from Squeeze.gek (*JERKGs, *JERKGe, *JERKGh, written by duo.py). A's ratchet: a press takes it along, else it runs on (11.6 / s), never back; it
  stands at the latest 0.8 s after letting go. B and the rotor are true when slow and come near 1560 and 2100 degrees a second when fast: a true 11 turns in a sixth of a
  second only flickers. A itself does up to 38 degrees a frame at 60 fps, more than half of its spoke pitch: for a frame or two the spokes can seem to turn back.
- The pinion turns with the lever and stays in the clips. It stops at 178 instead of 192 degrees (squeeze.pinned): from more than 180 a blend takes the other way round.
- `test/dryrun.py gears` (2 min) runs all this frame by frame through every way the clips can follow each other, blends included. The preview film now runs the real Wheels.gek
  and blends as long as BlendIn says (it had 0.1 s for all; the roll was in the old film too, only single frames of it had been looked at).
- KF keys of something that turns fast: kfw.py keeps two keys less than 90 degrees apart, or the short way round between them is the wrong one.
- pose.FILL: the open frame counts as full, or the fingers go through its thin sheets into the hollow. For the same reason the right hand's grip has `firm` 0.25: the fingers
  bend less with each squeeze than on the solid old box (they went .26 in, now .14 at most).
- The hum is not tied to the wheels: it is one sound for each squeeze and swells to the moment the lever is home, which is when the rotor is fastest.

## J.E.R.K. 1.0.0, release candidate (2026-12-25, not uploaded, not tagged)
- Zip: `jerk/tools/package.py OUTDIR` packs the last commit (not the dev mod) and then unpacks and checks it: names, letters, leftovers, paths of
  this computer. Version in five places: Boot.gek (console and log), JERK.json (pageTitle), JERK_README.txt, ln_JERK.txt, VERSION in dryrun.py.
- Ships with Device=Kinetic, Enabled=1, ChargeKey=22 and Debug=0 (no log). `dryrun.py release` starts it without an ini, with the ini of every
  commit so far and without kNVSE.
- kNVSE is REQUIRED for the hands: ForcePlayIdle and ForceStopIdle are its commands (main.cpp, REG_CMD; there in v37 and v40, not in the source of October
  2023). It was not in the README before. Without it Prop.gek does not compile, Dev.gek says so in the console and the key charges with empty hands.
- Lowest versions: CompileScript needs xNVSE 6.3.3, JIP LN 57.30 needs 6.3.4, JohnnyGuitar 5.28 needs 6.4.9; JohnnyGuitar 5.x and kNVSE want JIP LN 57.30
  exactly. GetPipBoyMode is in JohnnyGuitar since 3.50 at the latest, GetTimePlayed since 2.60. Run in game only with 6.4.9 / 57.30 / 5.28 / kNVSE 37.
- The clips hold 62 bones of the game's 1st-person skeleton each: fixed distances between the joints (the skeleton's own numbers, no movement) and
  rotations from our tools. No key comes from another KF; the tools open KFs only to play our own again.
- `jerk/tools/page.py OUTDIR`: the four pictures for the page. The arms in them are the plain game's.

# 2026-12-26: F11 Size change "random" = texts built without a <zoom> trait (Nexus report on 1.4.1/1.4.3, owner repro)
- Text.gek wrote <zoom> only when Size > 0 or Zoom > 0. SetUIFloat cannot make a trait the XML did not declare
  (NOTES 2026-12-01), so the editor's live SetUIFloat <w>/T/zoom on such a text did nothing - the batch still logs
  "pushed", it only reports compile / run errors. Once Size is saved, the next build has <zoom> and live changes work.
- Owner repro 2026-12-26 02:36-02:42 (FORESKIN_editor.prev.log): Vanilla [Ammo] (shipped without Size) Size 120 / 10 /
  100 live = no change; skin switched away and back (rebuild with Size=100 saved) = 100 shows, then live 12 = changes.
  Editor push count 42 -> 43 values when Size first appears = the T/zoom line (TextZoomOf > 0).
- Shipped Text widgets without Size / Zoom: Vanilla 19 of 36 (HPLabel HcWater HcFood HcSleep HcRad APLabel WpnLabel
  ArmorLabel Ammo RadValue RadLabel Tgt*), EFT 0 of 56, CRT 0 of 80 - why the owner's EFT tests (2026-12-19) worked.
- With UIO 2.30 a zoom change rebuilds the text (FinalPostParse patch, NOTES 2026-12-19 CORRECTION), and UIO's text
  zoom code skips a zoom of 100 exactly (cmp 0x42C80000) or <= 0 / missing = drawn unscaled.
- Fix (chat/text-zoom-trait): Text.gek always writes a zoom, 100 when there is no Size / Zoom - same look, and the trait
  is there for the editor. Not deployed, untested in game.

# 2026-12-26: FORESKIN 1.4.4 (hotfix) packed, not uploaded
- The text zoom fix (Text.gek always declares <zoom>, editor pushes 100 for Size 0 / empty), tested by Bald in game on the
  dev mod: HPLabel (no Size saved) changes live. Versions: README line 1 + CHANGES, Boot.gek (3 log / console lines),
  HSF_EDITOR_VERSION. core/NVSE/plugins/FORESKIN.dll rebuilt. Only FORESKIN-1.4.4.zip is new: HSF_dev_attic/release/1.4.4.

# 2026-12-26: no marks on the compass (1.4.3 and 1.4.4) = xNVSE loses the end of a loop; the real reason behind the "size limit"
- Nexus report on 1.4.4: "Compass in vanilla layout doesn't work". Self test start 9 (Vanilla, 19:16): 8 marks due, none drawn, HSFReg/_mk empty, FORESKIN.log
  "[Compass] compass built already - skipped" though the Loader called Compass.gek once.
- Cause, xNVSE 6.4.9's source: Cmd_BeginLoop_Parse (Commands_Scripting.cpp) keeps a raw pointer into the compile buffer for the loop's end, which `Loop` fills in later
  (HandleLoopEnd, Hooks_Script.cpp). The buffer has 16384 bytes; RemoveScriptDataSizeLimit copies a script that outgrows it into one of twice the size and frees the old one.
  A While / ForEach open at that moment gets its end written into the freed buffer (a stray write of 4 bytes, too), the script keeps 0. The loop runs as it
  should; when it is over the script goes on at byte 0 = runs again from its first line. Compass.gek then met its own "built already" exit: marks built, never registered.
- PROVED without a start of the game: xNVSE keeps every compiled script in script_data_cache.bin beside FalloutNV.exe (ScriptDataCache.cpp; written at each start). Of 1022 script files
  of the game folder found in it (512 of ours) exactly one loop has a wrong end: Compass.gek, bytes 15493..17605, end 0 (18593 bytes in all).
  `python3 tools/lint/compiled.py --cache <that file> <mod folders>` reads it.
- So size as such does no harm (a 19506-byte script of another mod is fine: no loop at the edge). Compass.gek by release (estimate +-130): 1.0.1 / 1.1 loop 16338..18352, 1.2-1.3.1
  16421..18435, 1.4.0-1.4.2 all behind the edge, 1.4.3 / 1.4.4 15462..17574 = over it. 1.4.3 made the script SHORTER (MkCol.gek) and moved the loop onto the edge. Logs: "skipped" in every load
  with a compass since 2026-12-25 03:13, never before. All skins with Widget=CompassStrip: Vanilla, EFT, CRT and C.O.N.D.O.M.'s own; Outlaw has a round map.
- The same thing explains the 18 compasses of 2026-11-30 and the S.A.C.K. hangs (Build.gek 26 KB, Tick.gek 22.7 KB): inferred, those files are not in the cache any more.
- Fix: the marks are a script of their own (CompMark.gek), Compass.gek has about 11500 compiled bytes. CompMark registers the compass first and counts _mn up mark by mark, so
  a build that stops leaves the marks it has; it leaves at once when _mn > 0 (a script with a lost end would run for ever). CompChk.gek writes a line when fewer marks are ready than asked.
- gek_lint: compiled.py estimates the compiled size of each line (fitted to 546 scripts, at most 132 bytes off on scripts over 13000) and refuses a loop that is, or nearly is, open at
  16384, 32768... SIZE_OK is gone. hudsim loses such ends as the game does: the old Compass.gek gives the game's own log line there.
- Scripts of 20000 bytes and more (without comments; compiled): Text 20998 (18052), Loader 20998 (18208), SACK Build 20890 (18603), SACK Tick 20866 (18660), StockTick 20466 (18342), SACK Fill
  20372 (16739). Their loops stand clear of 16384 today. Closest: SACK Fill 15874..16278 = 106 bytes before it, StockTick 15747..16052 = 332 before it. A few lines more above them and they break.
- tools/hudsim/test_marks.py: marks and registration in every skin, old against new tile by tile (`test_marks.py . <older repo> <C.O.N.D.O.M.'s folder>`: 11 cases, all the same), planted faults.
- IN THE GAME (self test start 9, 2026-12-26 20:02, Compass / CompMark / CompChk.gek of 87ba6f3): marks on Vanilla's and, after a live switch, on EFT's compass: 24 of 24 ready, quest, people (one enemy, red) and
  places at the right angle with picture and colour; the game's cache: 335 scripts of ours, none without its loop end. 22 checks right. The same test on the old files at 19:16: no mark at all.
  One part could not run: Megaton's bomb, the quest is done in that save.

# 2026-12-26: FORESKIN 1.4.5 (hotfix) packed, not uploaded
- The repaired compass scripts (above) + the version: README line 1 + CHANGES, Boot.gek (3 log / console lines), HSF_EDITOR_VERSION. FORESKIN.dll rebuilt: against 1.4.4's it differs in the version digit and the
  build time in its header (a control build of the 1.4.4 source differs in the build time only). Only FORESKIN-1.4.5.zip is new: HSF_dev_attic/release/1.4.5.
- Self test start 10 (20:26, all scripts of 1.4.5 in the dev mod, the test build of the DLL): without ShowOff's list the compass shows places and the quest, no people, no script error, one line in FORESKIN.log. 15773 files as before.

## O.V.U.M. (EFT-style Pip-Boy overlay) M0 / M1 - 2026-12-17 (in game, owner's Arch + Proton)
- Control 14 = Pip-Boy (Tab, key 15). DisableControl 14 blocks the Pip-Boy AND its light. xNVSE DisableControl sets
  DIHook scriptDisable on the bound key: default IsKeyPressed / IsControlPressed (flag 1, game state) read 0 then,
  `IsKeyPressed k 2` (raw = what the player presses) still sees it. TapControl input is not raw (flag 2 ignores it).
- Tap vs hold at 500 ms works; JIP `TogglePipBoyLight x` switches the light both ways (a read in the same frame lags).
- `TapControl 14` (control enabled first) raises the game's Pip-Boy. In the owner's load order the Pip-Boy menu becomes
  a game-mode Pip-Boy about 0.5 s after it opens (MenuMode 0, arm still up - a real-time Pip-Boy mod, likely B42
  Dynamic Pip-Boy or Holo Panel, not proven). So "MenuMode went 0" is not "the player closed it": O.V.U.M. waits
  for the player's own Tab / Esc (raw) before it takes control 14 back.
- Giving controls back while the mouse button is still held makes the game attack: act on button RELEASE. Same
  for Esc (given back while held -> pause menu).
- Rects that position children need `<locus>1</locus>`, else children are placed from the parent's parent.
- `%n` with a bare PlayerRef in Sv_Construct: Open.gek failed to precompile (CLAUDE.md rule).
- One freeze 20:56 (render thread stall ~1 s after the stock Pip-Boy menu opened, VegasShaders DLSS slow frame first,
  O.V.U.M. idle) - not repeated, cause unknown. Stock.gek logs a heartbeat (frames 30/120/600/1800) while the menu is open.

## O.V.U.M. M2 step 2 first run (2026-12-17 22:4x)
- The sleep need's actor value is spelled `SleepDeprevation` (Bethesda's typo). `GetAV SleepDeprivation` makes the
  whole UDF fail ("Could not parse this line", GearStats.gek:34). Dehydration / Hunger are spelled right.
- QUICK USE key digits written as `<string>1</string>` in the injected XML did not show; now set by SetUIString
  after the inject (guess: a numeric string value is taken as a number). Untested.

### 2026-12-17 O.V.U.M. HEALTH: editor IDs
- The Doctor's Bag ALCH is `NVDoctorBag` (FalloutNV.esm 000CB05C); `DoctorsBag` does not exist (RecipeDoctorsBag is the
  recipe) and made HlUse.gek fail to precompile ("Unquoted argument 'DoctorsBag' ... Invalid operands for operator :=").
  `Stimpak` is right.

### 2026-12-18 O.V.U.M. TASKS: no SetActiveQuest script command
- FNV has no script command to set the tracked quest: PlayerCharacter::SetActiveQuest (0x009529D0) is engine-only
  (called by the Pip-Boy map, mapmenu.cpp:695); not in FalloutNV.exe's command names, not in nvse.log (xNVSE
  GetActiveQuest, JIP ClearActiveQuest only). TASKS shows UNTRACK on the tracked quest only; TRACK would need a
  FORESKIN DLL command calling 0x9529D0 (draft TkTrack in docs/ovum_TkTrack_needs_dll.gek.txt).

## 2026-12-18 O.V.U.M. M6: world map data for a HUD page (from JIP LN source, untested in game)
- Root map world: TESWorldSpace +0x70 parent, +0x4E parent flags bit 4 (use parent's map data) - walk up while set
  (JIP GetRootMapWorld). Map picture: TESWorldSpace +0x24 TESTexture (path BSString at +0x28) - not readable by
  script (GetTexturePath wants a TESTexture base form), so OVUM.dll reads it.
- Map fraction (JIP InitDimensions / InitPosMods / GetWorldMapPosMults): root cells NW (+0x88 int16 x,y) / SE (+0x8C);
  west = NWx*4096, north = (NWy+1)*4096, width = (SEx+1-NWx)*4096, height = (SEy-NWy-1)*4096 (negative);
  child world: scale +0x90, offset +0x94/+0x98, bounds +0xA0..+0xAC: if scale != 1, p = p*s + (min+max)*(1-s)/2 + off,
  else p + off; fx = 0.1015625 + 0.796875 * (x - west) / width (y the same from north). So 0.1..0.9 of a map picture
  is the world.
- Map markers: refs of base form 0x10 in each world's persistent cell (+0x34, refs tList +0xAC), ExtraMapMarker 0x2C
  (+0x0C data: TESFullName +0, flags +0x0C: 1 shown, 2 can travel, 4 hidden; type +0x0E 0..14). Icon: travel ->
  ((char**)0x011A0404)[type], else (char*)0x01075030. No script command lists markers.
- Quest targets: PlayerCharacter +0x6C4 tList<ObjectiveTarget> (ref +0x0C; teleport links data +0x24 size +0x28 ->
  door); the player's own marker is laid out the same at +0x6E8 (ref +0x6F4). Active quest +0x6B8.
- No SetActiveQuest command anywhere: PlayerCharacter::SetActiveQuest 0x009529D0 (thiscall, quest or nullptr).

## 2026-12-18 O.V.U.M. 0.10: fast travel and the player's own map marker (decompiled FNV on Bald's PC, untested in game)
- The Pip-Boy map's fast travel: PlayerCharacter::IsFastTravelAllowed 0x0093D660 (thiscall bool(pc); shows the game's
  own refusal message itself), then a FastTravelRequest (0x34 bytes, ctor 0x00456540 thiscall(req), +0x30 = the map
  marker ref) allocated with FormHeap_Allocate 0x00401000 (the game frees it with FormHeap_Free 0x00401030), handed to
  PlayerCharacter::RequestPositionPlayer 0x0093BE30 (thiscall(pc, req)). The main loop (HandlePositionPlayerRequest
  0x0093BEA0) moves the player to the marker's linked ref, else the marker, and frees req. Never call FastTravel
  0x0093CDF0 directly. JIP TravelToRef is an AI walk package, not fast travel.
- Own marker: PlayerCharacter::PlaceMarker 0x00952E60 thiscall(pc, NiPoint3 by value, TESForm *world or cell) creates
  or moves placedMarkerRef +0x6F4 and builds its path (0x00952D60; JIP hooks the calls at 0x952C69 / 0x952F6B to
  refresh its minimap); ClearMarker 0x00952F90 thiscall(pc). The map menu's picture -> world: world = min + (max - min)
  * (1.2549020 * uv - 0.1274510), z = 0 - the inverse of the JIP map maths. The compass reads the marker from the
  player, no notify needed. MapMenu at *0x011DA368 (not used).

## 2026-12-18 O.V.U.M. player preview: JIP extra cameras (JIP LN source, untested in game)
- AttachExtraCamera camName doAttach [nodeName] [pcNode] (ref command): NiCamera::Create, name, local scale 0 (JIP
  keeps the fov in the camera's local scale), near 5 / far 353840, added as a child of the node (GetNifBlock: pcNode
  bit 0 = third-person root *(ref+0x64)+0x14, else bit 1 = first-person node player+0x694; empty name = the root).
- ProjectExtraCamera camName "*Menu/tile/path" fov [pixelSize 0x100, & 0xFF0] [flags 1 grey, 2 actor culler]: renders
  the scene from that camera with BSTextureManager::GenerateRenderedTexture into the TileImage's shaderProp srcTexture
  (X8R8G8B8, square). One frame per call - call it every frame (or every n) for a live picture.
- SetNifBlockTranslation name x y z [pcNode] [transform]; SetNifBlockRotation name x y z [transform] [pcNode] (note the
  order), transform 5 = look from the block's world position to the point x y z. SetNifBlockFlag name bit set [pcNode].
- PlayerCharacter +0x64A is3rdPerson. NiAVObject flags +0x30 bit 0 = app culled; local transform +0x34 (rotate, row-major,
  translate +0x58, scale +0x64), world +0x68 (translate +0x8C); NiNode children NiTArray +0x9C (data +0xA0, capacity +0xA4).

## 2026-12-18 O.V.U.M. OVERALL v2 facts
- GetPCMiscStat names = the 43 strings of FalloutNV.exe's pointer table at VA 0x01189280 (index order): Quests Completed,
  Locations Discovered, People Killed, Creatures Killed, Locks Picked, Computers Hacked, Stimpaks Taken, Rad-X Taken,
  RadAway Taken, Chems Taken, Times Addicted, Mines Disarmed, Speech Successes, Pockets Picked, Pants Exploded, Books Read,
  Health From Stimpaks, Weapons Created, Health From Food, Water Consumed, Sandman Kills, Paralyzing Punches, Robots
  Disabled, Times Slept, Corpses Eaten, Mysterious Stranger Visits, Doctor Bags Used, Challenges Completed, Miss Fortunate
  Occurrences, Disintegrations, Have Limbs Crippled, Speech Failures, Items Crafted, Weapon Modifications, Items Repaired,
  Total Things Killed, Dismembered Limbs, Caravan Games Won, Caravan Games Lost, Barter Amount Traded, Roulette Games
  Played, Blackjack Games Played, Slots Games Played.
- Player preview probe (JIP 57.30): camera variant 0 right (lens local +X, up +Y); first person: clearing the third-person
  root's app-culled bit (+0x30 bit 0, flags seen 408A4007) for one render shows the whole body; 2.3-3.0 ms a render at 512.
- GetReputation rep 1 = fame, 0 = infamy (geck.uesp.net); GetReputationThreshold rep 0/1/2 (mixed / good / bad) 0..6.
- 0.12 run (21:24): ProjectExtraCamera works (2 ms) but draws the whole world; JIP's fov is not the true one (its
  NiViewport::SetFOV puts tan(fov) * 2/3 on the frustum: "40" = ~58 deg top to bottom), so the player looked far.
- 0.13 OVUM:PvShot draws ONLY the player: the engine's offscreen render (the calls JIP's GenerateRenderedTexture makes)
  with the player's third-person root as the scene. fnv_decomp (Bald's PC): 0xB6BEE0 = BSShaderUtil_AccumulateScene
  (camera, any NiAVObject root, culler -> NiCullingProcess::Process); 0xB6C0D0 = SetRenderCamera(camera, accumulator,
  unused); 0xB6B8D0 = BSRenderedTexture_StartOffscreen(clear flags, group = rt +8), only outside the frame; 0xB6B790 =
  EndAllAndResetRendererState; 0xB6D170 = BSTextureManager::CreateRenderTarget(0, w, h, d3d format, 0, flags, 0, msaa,
  0, 0) - flags 0 = the manager's depth buffer (+0xA8, so keep w / h within the screen), 0x100 none, 0x40 MSAA; no
  power-of-two support = rounded up. ShadowSceneNode +0x130 = bDisableLightUpdate (PreOnVisible 0xB5E870 only),
  BSShaderAccumulator +0x16C = bRenderDecals (not a background flag), +0x194 active ShadowSceneNode (lights, keep the
  world one), +0x19C render mode (8 = VATS silhouette). VATS draws single actors this way
  (FOVATSEffectManager_DrawSingleTarget 0x801450; DrawTargetToTexture 0x800F30 clears to 0,0,0,0). The race menu uses
  its own ShadowSceneNode [0x011F91C8][3] with own lights (CreateMenuLight 0x7FC400) - an option if the picture needs
  light at night. NiAlloc 0x00AA13E0 / NiFree 0x00AA1460 (ptr, size); NiRefObject vtable +4 = DeleteThis.

- 0.14 light for the picture (fnv_decomp read on Bald's PC, not checked against the exe): a geometry pass reads its
  lights at draw time (Lighting30Shader_SetupGeometryConstants_Lights 0xBBC050). Pass light 0 -> 0xB70DE0 (really
  "SetDirectionalLight"): direction NiDirectionalLight +0xF0 (the way the light travels; UpdateWorldData 0xA75CB0 copies
  world rotate column 0 there), mult = dimmer +0xC4 (clamped to 1), ambient = +0xC8 * mult, raised to at least the
  float at 0x011F947C, diffuse +0xD4 * mult * ShadowSceneLight +0xD0 (alpha +0xD4). There is no other ambient. Lights
  1+ -> SetLightColor 0xB71130: NiLight world translate +0x8C, radius = specular red +0xE0, colour +0xD4. Sun =
  [[ShadowSceneNode +0xE0] +0xF8]; ShadowSceneLight +0xF4 point, +0xF5 ambient, +0xF8 NiLight. A geometry's light list:
  BSShaderLightingProperty +0x60 (head, tail, count; item next, prev, data). Adding a light (CreateMenuLight 0x7FC400 ->
  CreateSceneLight 0xB5C940) only queues it for later frames - not for a one-off render; passes cache their light
  pointers. NiObject vtable +0x0C GetNiNode / +0x18 GetNiGeometry return the object only for that kind (JIP header).

- 0.15 (fnv_decomp): Lighting30ShaderProperty_GetRenderPasses 0xBB4740 sets pass lights[0] = the accumulator's sun
  ([[BSShaderManager_GetAccumulator 0xB4F5C0 +0x194] +0xE0]) always, then the property's active lights - so an empty
  light list (first-person body) still gets the sun. Passes are cached per property (key = pass << 8 | flags); +0x74
  light-list-changed only refreshes the light pointers. NiDX9Renderer: +0x288 IDirect3DDevice9, +0x5E0 background ARGB,
  +0x5E4 depth clear, +0x5E8 stencil clear, +0x8B8 NiDX9RenderState (shadow cache: vtbl +0x68 SetRenderState(state,
  value, 0, 0) - a direct device change must be undone, e.g. by a D3DSBT_ALL state block). Between 0xB6B8D0 and 0xB6B790
  the offscreen target + the manager's depth stay bound, inside the frame. AttachLight 0xB71560 thiscall(prop, ssl,
  NiBound*); engine relist = FenceAllLights 0xB718B0 + AttachLight + RemoveItemsAfterPos 0xB71600.
- 0.14 test: TileImage text capitals are centred at about y + 0.05 x zoom (Bender 27 / 28).


## 2026-12-19 O.V.U.M. 0.23: OVERALL look file for ChatGPT (tools/ovum/look)
- Bald 20:18 "let chatgpt hand the look": B.A.N.K.-style split. ChatGPT owns `tools/ovum/look/overall_A.py` (+ `art/*.png`);
  `make.py` turns it into `OvLook.gek` .. `OvLook8.gek` (one InjectUIComponent per top-level tile, strings ending with a
  space, Sv_Construct pieces <= 360 chars, files <= 11 KB chained by CompileScript/Call). OvBuild.gek keeps the O rect +
  preview traits and calls OvLook.gek; `_pvbg` from Pb's colour, `_pvasp` = Pv width / height. OvHit.gek reads Ot<i> x / y
  / `_hw` / `_hh`, OvRow.gek K/x from `_kx` / `_kxh`. Palette Ovum* colours of OVERALL now live in the look file.
- `gekplay.py` runs the build subset of NVSE script (Let/If/While/Call/Sv_Construct/Inject/Get/SetUI*/INI/LibPalXml) and
  keeps the injected tiles: old OvBuild vs new OvBuild + OvLook gave the same 302 tiles, same creation order, same traits
  (only new: `_hw _hh _kx _kxh`, `_pvasp` 0.70783 -> 0.707831), both font setups; 18350 cursor points gave the same OvHit
  result; OvRow K/x 28 / 12 unchanged. Injects 291 -> 143.
- `check.py` = contract + lint + sizes + gekplay build compared to the look's XML + textures + depth gaps (0 < d < 0.1) +
  copy order + numeric-only strings + trait-named tiles. `preview.py` draws the WHOLE panel (Build.gek + OvBuild via
  gekplay) with fnvdraw (= tools/bank/preview.py). Bender text top from the 0.14 rule: font 27 -6.5, 28 -7.0 font px.
- OVUM.dll 0.23: trait `_pvdump` n counts renders down, the one at 1 is saved as Config/FORESKIN/Addons/OVUM/player_shot.tga
  (GetRenderTarget 0 -> GetRenderTargetData -> TGA, before 0xB6B790). addon.ini PreviewDump=1 sets 30. Snapshot=1: OvFill
  calls OvSnap.gek -> overall_snapshot.ini (tile strings). Hand-off folder: `python3 tools/ovum/look/export.py DIR`.

## 2026-12-19 O.V.U.M. 0.24: the panel frame as a look file + live frosted glass (untested in game)
- Bald 22:12 (EFT OVERALL screenshot) "can she do the whole panel in glass? that kind of how eft do it", 22:18 "i will
  let chatgpt do other page too". The frame (Dim, plate, header, tabs T0..T5, buttons B0 / B1, texts N / C / Hint) moved
  from Build.gek into `tools/ovum/look/panel_A.py` -> `PnLook.gek` + `PnLook1.gek` (looklib PAGES: panel = P / PnLook,
  overall = P/O / OvLook; make / check / preview / export take every look file). Build.gek keeps the OVUM root + P (traits
  `_glok _glreq _gldump`) and calls PnLook.gek. Dim moved INTO P (Open.gek sets P/Dim and P/Gl x = -X, y = -Y, width =
  screen units, height 960). Click areas stay fixed in Tick.gek; check.py enforces T<n> at 24 + place * 186, 66 and
  B1 1376,806 / B0 1124,806, and forbids panel tiles named O G H S K Map (the page roots in P).
- gekplay old Build.gek vs new Build.gek + PnLook: the same 61 frame lines except the intended ones (Dim in P, depth 0.8,
  new Gl, alphas plate 150 / header 200 / tabs 210-240 / buttons 210-240). Palette keys OvumDim / Plate / Tab / TabHover /
  Button / ButtonHover no longer read (removed from addon.ini); the rest are still read by the pages.
- Render order (fnv_decomp + xNVSE source, RC 22:2x): Main_Swap 0x86FF70 = Main_DrawWorld 0x8706B0, Interface_DrawHUDMenu3D
  0x709B40, RenderOrFallback 0x7028B0 (InterfaceManager RenderMenu 0x713FB0, every menu), screenshot step, then 0x87055E
  (xNVSE DisplayFrameHook -> kMessage_OnFramePresent 24, data = int* loadingScreen, no device; before 0xB6B730 EndScene +
  Present but AFTER the menus). So a "before the menus" picture needs its own hook: OVUM.dll 0.24 scans 0x86FF70..0x870800
  for the one E8 rel32 to 0x7028B0 and points it at GlThunk (pushal/pushfl, GlFrame, popfl/popal, jmp old target).
- GlFrame (only while P `_glreq` 1 and OVUM `_on` 1): GetRenderTarget(0) (MSAA -> resolve copy first), StretchRect LINEAR
  to an engine render target (0xB6D170 fmt 22, back buffer / 4; its NiTexture +0x30 goes into Gl's shader property
  +0x60), halve `_glr` (1..6) times into X8R8G8B8 RT textures and back up. First success sets P `_glok` 1 (the look shows
  Gl with visible = `_glok`). `_gldump` (PreviewDump=1) saves the first picture as glass_shot.tga. Log lines: "glass: the
  call ... now goes through OVUM.dll" at load, "glass: first frame - target ... back buffer ...", "glass: render target".
- Bald's renderer: Vegas Shaders 1.1.5 Standalone DXVK 3.0.1 (NVSE/Plugins/VSDxvk/d3d9.dll) + DLSS Helper 1.1.2 (renders
  1704 x 960, upscales to 2560 x 1440 HDR before the UI), windowed 2560 x 1440, iMultiSample 4. Untested: whether the
  StretchRect format conversion from that target works under DXVK, D3DPOOL_DEFAULT textures on a device reset.
- RAN 12-19 22:48 (0.24, Bald's PC): hook found once (call at 0x870417). At that point the target IS the back buffer,
  2560 x 1440, format 22 (X8R8G8B8), no MSAA (DLSS has already upscaled, no HDR format here); glass RT 640 x 360; copies
  OK; 18 opens, no errors. Bald: the FIRST open showed Gl white (its white.dds tinted grey) for the whole open, later
  opens the blurred world. Gl is hidden until `_glok` 1 (set by the first good copy); the texture put into it at
  OVUM:Glass did not survive that first show, and only the next open (OVUM:Glass again) put it back. 0.24b: GlFrame
  compares Gl's shader property +0x60 with the glass NiTexture every frame and puts it back (logs "glass: Gl held
  texture ... put back" up to 6 times = proof on the next first open); OVUM:Glass no longer needs a shader property.
  PreviewDump saves glass_shot.tga at every open (Open.gek sets `_gldump` each time).
- Same run, 22:54 (Bald: "after change the page, it gone"): OVERALL said PLAYER PREVIEW OFF for the rest of the session.
  FORESKIN.log: one "preview off - OVUM.dll 0.13 did not answer OVUM:PvShot" (script read _pvok still -1 right after
  DispatchEventAlt), which set _pven 0 for the session; OVUM.dll's log shows it made / drew copies around then, no error.
  Why that one answer was missed is NOT known yet. 0.24c: a miss only hides Pv for that render and tries again (gives
  up after 120 misses in a row), logs the first 3 misses with `_pvin` = how often OVUM.dll entered PvShot (new, the
  DLL counts it first thing) to tell "handler not called" from "called, no answer".
- RAN 12-19 23:18 (0.24c, PreviewBackdrop=0 PreviewHeadRoom 30): the see-through picture WORKS - alpha fill 2 (depth +
  stencil), player_shot.tga alpha 255 on the body, 0 around, no partial values (hard aliased edge, no fringe). Head
  room measured from it: hood top = head bone + 18.7 units (16 cut 2.7) -> PreviewHeadRoom 23. Glass: "put back (1)"
  logged once at the first open, Bald: still white for that open (cause open, see below).
  Picture gone after a page change, now proven: after the first MAP visit in an open, `_pvin` stood still at 399 while
  OvPv dispatched OVUM:PvShot (3 "not answered" lines, then 120 misses) - the handler ran but PvTile() was not P/O:
  PvTile = GetChildByName(P, "O"), which searches the whole tree, and MpBuild made 8 marker tiles named O
  (Map/Mw/Qt0..7/O, the player's own light square). 0.24d: those are named Ow; PvTile only takes a tile with the Pv
  image under it (logs once otherwise); check.py: no look tile may use a name OVUM.dll looks up (P O Map Mw Pc Hr Gl
  Pv OVUM OVPV) except the contract's own Gl / Pv. Rule for every page: never reuse those names anywhere under OVUM.
- fnv_decomp facts (RC 12-19 23:4x): Tile::GetChildByName 0x00A03DA0 = depth-first PRE-ORDER from the head, strcmp
  (case-sensitive): a grandchild of an earlier sibling wins over a later direct child. Tile +0x04 children list (head,
  +0x08 tail, +0x0C count; node +0 next, +4 prev, +8 Tile*), +0x20 name (char *), +0x28 parent, +0x2C NiNode, +0x30
  flags. TileImage +0x3C spTexture, +0x40 TileShaderProperty (+0x60 texture), +0x44 texture loaded. UpdateTile
  0x00A04640 change flag 0x20 (texture) runs only while the tile is visible (else stays pending, Tile_CheckHibernating
  Tiles 0x00A078E0 runs it at the first show): it loads the filename unless spTexture is set, then SetTileTexture
  0x00BB7A10 -> +0x60. TileImage::SetTexture 0x00A20610 (thiscall, NiTexture *): filename "", spTexture = it, flags
  0x30 dirty - the engine then keeps +0x60 = spTexture itself (also after RenderResetTextures).
  0.24e: OVUM.dll looks up P, P/O, O/Pv, P/Gl among direct children only (Kid()), and puts the glass into Gl through
  TileImage::SetTexture (the first open drew white.dds: its pending texture pass ran at Gl's first show).

## 2026-12-19 O.V.U.M. 0.25: the GEAR page as a look file (tools/ovum/look/gear_A.py, untested in game)
- gear_A.py = what GearBuild + GearBuild2 drew (same tiles, order and traits) -> GrLook.gek..GrLook8.gek. GearBuild
  now injects the G root, calls GrLook, copies Gi `_cs _cols _rows x y` to G `_cs _cols _rows _gix _giy`, writes the
  QUICK USE digits, and GearBox.gek stores each click group's bounding box (G `_b<S|F|A|D|Q><x|y|r|b>`). GearBuild2.gek
  is no longer called (left in place: the PC sandbox cannot delete).
- Click areas come from the look: every clickable tile has plain x / y and `_hw _hh`; GearHit tests Ab (Cd + Ab),
  Pv / Nx, then GearHitG.gek per group (bbox first), then the grid from G's numbers. Slot / card picture boxes are
  `_ix _iy _iw _ih` (GearSlots, GearCard), pouch picture size = the tile's `_hw` (GearPouch).
- Proof (gekplay): old vs new GEAR tree identical except the new traits; GearHit old vs new over 133,500 points x 2
  states (card action on/off, pouch fills) = 0 differences.
- looklib: `repeat(prefix, count, x, y, dx, dy, ...)` (built in a script While loop with @N@ @X@ @Y@), nested
  inject of a rect too big for one inject, negatives as `(0 - n)`. gekplay: Ar_Append, PlayerRef.AuxVarGetFlt, files.
- Dev only (addon.ini Snapshot=1): GearSnap.gek / GearSnT.gek write Config/FORESKIN/Addons/OVUM/gear_snapshot.ini
  after GearList and GearSel; preview.py --page gear draws it (item icons it lacks = grey stand-ins).

## 2026-12-20 O.V.U.M. 0.26: the HEALTH page as a look file (tools/ovum/look/health_A.py, untested in game)
- health_A.py = what HlBuild drew (same 251 tiles, order and traits) -> HlLook.gek..HlLook4.gek. HlBuild now injects
  the H root (`_on _sf _fig`), calls HlLook, checks P/H/EfN, then (if a limb figure is found: INI HealthFigure, EFT
  skin dir, B.O.N.E.R. dir) sets Q0..5 / P0..2 filenames + size from Q `_fw _fh`, Fl = limb_line.dds, H `_fig` 1.
  Fl is visible only with H `_fig` (it now always exists).
- Click areas from the look: Bs / Bd (Stimpak / Doctor's Bag) have `_hw _hh`; HlHit calls the generic HitBox.gek
  {tile path, mx, my}.
- Proof (gekplay): old vs new HlBuild tree, with and without a figure = only the intended traits; HlHit old vs new over
  69,999 points = 0 differences. check.py health contract (clicks, Fl / P / E visibility, Q `_fw _fh`).
- Dev only (Snapshot=1): HlFill calls HlSnap.gek -> Config/FORESKIN/Addons/OVUM/health_snapshot.ini (generic per-tile
  writer SnapT.gek). preview.py --page health draws the figure only where its textures are found; snapshots never move
  tiles (x / y / size stay the look's; GEAR scales grid cells by the look's `_cs`).

## 2026-12-20 O.V.U.M. 0.27: the SKILLS page as a look file (tools/ovum/look/skills_A.py, untested in game)
- skills_A.py = what SkBuild drew (same 334 tiles, order and traits) -> SkLook.gek..SkLook7.gek. SkBuild now injects
  the S root (`_on _sf _sub _pp _ppn _pn _ps`), calls SkLook and checks P/S/Sv/Q6. The views Kv / Pv / Sv stay at 0, 0.
- Click areas from the look: Ks0..Ks2, Pv/P0..P12, Pv/Pb0 / Pb1 have `_hw _hh`; SkHit uses HitBox.gek. The perk row
  under the cursor = floor((my - P0 y) / (P1 y - P0 y)), then HitBox on that row (contract: one column, even steps -
  L.repeat; check.py enforces it).
- Proof (gekplay): old vs new tree = only `_hw _hh` on Ks / P / Pb; SkHit old vs new over 331,079 points (SKILLS and
  PERKS sub-tab, 9 perk rows used) = 0 differences.
- Dev only (Snapshot=1): SkFill / SkPerks call SkSnap.gek -> Config/FORESKIN/Addons/OVUM/skills_snapshot.ini (SnapT.gek
  now also writes `_tg _mx`, texts Ab Tg Gv Nt Ds, image Im, and routes page "S"). preview.py --page skills --sub 0/1/2
  (sample under the snapshot: a snapshot holds only the view that was open). Round trip render identical for all 3.

## 2026-12-20 O.V.U.M. 0.28: the TASKS page as a look file (tools/ovum/look/tasks_A.py, untested in game)
- tasks_A.py = what TkBuild drew (same 191 tiles, order and traits) -> TkLook.gek / TkLook1.gek. TkBuild now injects
  the K root (`_on _sub _qn _qp _qpn _qs`), calls TkLook and checks P/K/Bt.
- Click areas from the look: Ts0 / Ts1, R0..R13, Pb0 / Pb1, Bt have `_hw _hh`; TkHit uses HitBox.gek, the quest row
  from R0 / R1's y (contract: one column, even steps - check.py check_rows, shared with SKILLS).
- Proof (gekplay): old vs new tree = only `_hw _hh`; TkHit old vs new over 435,199 points (TRACK hidden / shown, 10
  rows used) = 0 differences.
- Dev only (Snapshot=1): TkRows calls TkSnap.gek -> tasks_snapshot.ini (SnapT: `_dn`, text Mk, page "K").
  preview.py --page tasks; round trip render identical.

## 2026-12-20 O.V.U.M. 0.29: the MAP page as a look file (tools/ovum/look/map_A.py, untested in game)
- map_A.py = what MpBuild drew (same 453 tiles under Map, order and traits) -> MpLook.gek / MpLook1.gek. MpBuild now
  injects the Map root (all its traits as before, `_kcap` 360), calls MpLook, checks P/Map/Z2 (and logs when Mk359
  is missing).
- looklib: `L.window(name, x, y, w, h, ...)` = a clipwindow rect, every tile inside gets `<clips>1</clips>` by
  itself; `image_repeat(...)` (images made in a loop, like repeat); `batch=N` copies to one inject (Mk0..Mk359 16 to
  an inject as before, `Int iHSFLkJ` declared only in a script that needs it, so the other generated scripts are
  byte for byte the same); x / y of a repeat may be an X(...) formula when dx / dy are 0.
- Contract: Mw stays at 24 / 124, 660 x 660 (MpCtl / MpGo / MpView / MpClick / MpZoomAt / MpHit and Map's
  `_tsz _tox _cwx` use it). Map things place themselves with AT(axis, half) = `_f<axis>` x Mw `_sz` + `_o<axis>` -
  half (check.py checks the formula). Pc/N stays 8 x 8 at Pc `_nx _ny` (OVUM.dll writes 7 + 15 x the direction for a
  22 x 22 Pc). The names Mw Mi Mk.. Hr Hs Qt.. Pc are only for those tiles (Child() searches).
- Click areas: Z0..Z2 and Cb have `_hw _hh`; MpHit uses HitBox.gek for them (the map window part unchanged).
- Proof (gekplay): old vs new tree = only `_hw _hh` on Cb / Z0..Z2; MpHit old vs new over 273,000 points (`_sb` 0 /
  1, a stand-in OVUM:MapHit with 3 markers - gekplay now takes DispatchEventAlt handlers in Player.events) = 0
  differences. check.py negative tests (Mw moved, Mk without AT, a button on the map, a child named Pc, Mi fixed,
  N 10 x 10, Cb without visible, 300 markers) all caught.
- Dev only (Snapshot=1): MpFill calls MpSnap.gek after a full fill -> map_snapshot.ini (Map `_ok _sb _kn`, Mw
  `_sz _ox _oy`, Mi file, texts, Qo, Pc, Qt, Hr, Hs, markers up to `_kn` with their icon file, 48 to a write).
  preview.py --page map: clip windows are cut (a big map picture is cut to the window before scaling); built-in
  sample has no map picture / icons (plain stand-ins); round trip render identical.
- preview.py reads snapshots without control characters (read_text): the game left five BEL bytes before an
  ammo name in gear_snapshot.ini (12-20 01:02 run) and ET.XML stopped --page gear / all.

## 2026-12-20 O.V.U.M. 0.30: LOCAL MAP with fog of war (Bald "map dont have local map option", picked fog; untested in game)
- How the Pip-Boy does it (fnv_decomp, read by RC; full list in editor/ovum/ovum.cpp before LocalEvent):
  MapMenu_RenderLocalMapGrid 0x0079FFB0 shoots one cell of a 5 x 5 grid per call; the per-cell getters
  GetExteriorLocalMapTexture 0x0054E640 / GetInteriorLocalMapTexture 0x0054E750 need no MapMenu (Cmd_TestLocalMap
  0x005B7B40 calls them too), leave the caller ONE reference, and each makes a NEW render target (R5G6B5, DEFAULT
  pool, 128 x 128; HighResLocalMaps.dll scales it). Exterior picture of cell gx,gy: X gx*4096 .. +4352, Y top
  gy*4096+4320 (camera -32 south); interior section g of the north-rotated cell: g*4096+2048 .. +4352, top +6400.
- Fog: GetSeenValue 0x00556870 cdecl(float *pos) 0..4 from the player's cell's seen data, kept current by
  PlayerCharacter::Update; the Pip-Boy fades a 17 x 17 vertex mesh (256 units a step). Fog is on unless the console
  ToggleFogOfWar cleared MapMenu +0x12C (no INI). OVUM.dll multiplies an 18 x 18 D3D mesh of seen/4 grey into the
  picture (SRCBLEND ZERO, DESTBLEND SRCCOLOR) - the picture is a render target, RendererData +0x24 -> D3D texture +0x64.
- Page: Map/_lm 0 world / 1 local, button Z3 (code 505, MpMode.gek keeps a view per map), Mw/Lt0..Lt24 (look
  contract), the local frame is 0..1 of the 5 x 5 cells so Mk / Qt / Pc / Hr / zoom / drag / pick work unchanged
  (local range: zoom 0.8 .. 8, 0 .. 1 kept). Doors = markers kind DOOR (name = the destination cell or world).
  OVUM:Mark places the own marker on the local map outside. _lnew 1 = new frame (another cell) -> MpFill centres.
- Proof (cloud gekplay): world / local switch keeps each view, Z3 = 505 + hover, MpHit old vs new 24,307 points: only
  the Z3 area differs. check.py: Lt0..24 / Z3 / Mi WORLD_ONLY / LT_W contract with negative tests. Untested: the
  shots themselves, v orientation (north up assumed from the camera), fog look, TileImage::SetTexture ref (logged).
- RAN 2026-12-20 12:56 (Megaton, TTW): 25 of 25 pictures 1024 x 1024 R5G6B5 (HighResLocalMaps), 4.5 ms, fog 25
  darkened 2.2 ms, getter ref 1, TileImage::SetTexture keeps its own ref (1 -> 2). Only 1 door: teleport doors are
  mostly persistent refs (world persistent cell) - 0.30b scans it too. MpJip (JIP vs DLL log line) only on the world map.

# 2026-12-20 O.V.U.M. 0.32 (Bald's 13:28 list on 0.31: 8 asks) - cloud work, untested in game
- LOCAL MAP doors: 0.30c's log "42 doors: 2 flags, 38 base +0x14C & 4" - the value read at base +0x14C (060791EE)
  is past the door form, not a flags field; the test dropped 38 of Megaton's 42 doors. Removed (OVUM.dll 0.32).
- TASKS picture smeared after a few clicks - PROVEN in fnv_decomp (Tile_Value_SetFloat 0x00A09410): a trait
  formula is worked out again from the trait's CURRENT value; the first operator works on it. tasks_A.py's _extra
  started with <add> -> added again at every refresh (screenshot positions = 360 and 1120, max 160) -> picture
  height / cropy out of range (stripes). <copy>0</copy> (kind 9 token) resets; a nested <add>..</add> with
  operators inside starts fresh from 0 (op 2024 pushes, sets 0). Fix: formulas start with a copy (tasks _extra,
  health effect ink colours had the same fault); check.py now errors on a formula that starts with another
  operator; README rule added.
- Tab bar: picked tab = solid white plate blade_*_white.png (whiten.py: white, alpha from the _on plate, filled
  inside each row).
- LOCAL MAP: Grid (mp_graticule) tile removed from map_A.py.
- PERKS: S/_pp is now the first row shown (was a page); wheel 3 rows a notch (SkWheel.gek), PREV / NEXT 13 rows,
  label = nearest page (last once the end shows).
- GEAR grid: one long grid (GearList packs rows as needed, G/_gr rows), G/_gp = first row shown; wheel 2 rows a
  notch (GearWheel -> GearScr), PREV / NEXT a screen (11 rows). GearPage gives tiles C0..C79 to items with a row in
  view, an item cut by the view's top / foot shows only its rows (picture fitted into them); *OVUMK n = tile of
  item n (-1 = not in view), Sf / Hf frames follow the tile. Not smooth (row steps) - B.A.N.K.-style easing later
  if wanted.
- GEAR cells, S.A.C.K. 1.2 / B.A.N.K. rules: category 0..8 = index 4th field else SACK\ItemCat.gek (Pic.gek ->
  *OVUMPy, cached *OVUMpy on the base form); colours SackCatDefault..Red read through FORESKIN Pal.gek
  (GearCol.gek -> *OVUMCc / *OVUMCa), flat plate (white.dds) + 1.34-unit SackItemRim outline (Rt Rb Rl Rr);
  grid = one picture gear_sackgrid.png (sackgrid.py: SackPlate, SackCell, slot light, SackGridLine 1.34 on the
  inner gaps, S.A.C.K. defaults). GEAR page 821 -> 1141 tiles (check warns).
- TREATMENT cards: Art crop of ChatGPT's gear_items sheet -> tile I, HlPic.gek puts Stimpak / NVDoctorBag's
  S.P.E.R.M. / S.A.C.K. picture in (Pic + PicPut, box 8,28 148x132).
- AMMO pouch: only the ammo the weapon in hand takes (GetEquippedObject 5 -> GetWeaponAmmo, ammo or form list type
  85), loaded first, then most, then not carried (I alpha 80, count 0 shown). No weapon / no ammo: all ammo as before.

# O.V.U.M. 0.33 (2026-12-20, Bald's 14:28 / 14:34 answers to 0.32)
- Bald on 0.32: TASKS fixed; navbar "no fix"; AMMO "cant choice"; TREATMENT picture cut; PERKS and GEAR: "remove page
  stuff, add scroll bar" (GEAR also "use smooth scroll"); local map / cell look OK.
- Navbar (PROVEN, deployed files decoded): the 0.32 white blade (whiten.py) is pure white but slanted and 180 wide;
  each tab has a sibling Band<n> image (blade_lead.dds = a FULL dark rectangle 186 x 40, alpha 105-187) at depth 4.5,
  so the dark Band showed in the blade's corners and the 6-unit gap. 0.33: A = white.dds rectangle 186 x 40 (180 for
  the last slot). whiten.py / blade_*_white.dds are no longer used.
- TREATMENT picture cut (PROVEN from the look): the raw <image name="I"> had no <zoom>; looklib's image() always writes
  <zoom>-1</zoom> (stretch to width / height). Without it the game draws the texture at its own size, cut by the tile.
  check.py now errors on an image without <zoom>.
- Clipping (fnv_decomp, RC 2026-12-20): RenderTile::Tile_UpdateTile 0x00a04640 flag 0x100 walks up to the NEAREST
  ancestor with clipwindow (any depth), takes its screen rect and writes it as a scissor into the tile's
  TileShaderProperty (+0x9C). Set once: on a clips change of an image / text (Tile_FinalPostParse 0x00a037e0) or when
  an image / text model is (re)built with clips (TileImage::CalculateNode 0x00a1fd50, TileText::CalculateNode
  0x00a21af0). Not per frame, not on own x / y. clips on a RECT does nothing. So children of a rect that moves inside
  a fixed clip window slide under the fixed scissor and are cut right; a clip window that moves / resizes later is
  stale. Off-window tiles are still drawn (cost). Cheapest forced re-clip: set clips 1 <-> 2 on each image / text.
- GEAR 0.33 smooth scroll: Gi = L.window (clip window, fixed); every tile in it has y = _ry - Gi/_gs (formula), so
  one SetUIFloat (Gi/_gs) moves the whole grid. GearWheel.gek every frame on GEAR: wheel 2 rows a notch / scroll bar
  drag (Sb, hit 122, _mp 124) set G/_gt; Gi/_gs glides 0.34 of the way a frame (0.5 while dragged, snaps under 0.5
  unit). When the top row changes, GearPage.gek {full} hands tiles out incrementally: items leaving rows r0..r0+11
  give their tile back, items coming in take free ones (132 tiles = 11 x 12 one-cell items, was 80: 0.32 log showed
  "6 / 11 items had no tile" at rows 10 / 12). Gg (S.A.C.K. grid picture, 12 rows, sackgrid.py) _ry = r0 x cs.
  GearHit: long-grid cell = rows from (my - giy + _gs) / cs, *OVUMOg (GearList: place + 1 per cell). G _pool =
  tiles the look made (GearBuild counts C0..). Texts K / N in the window left-justified at _w - 4 - me().width.
- gekplay simulation (cloud, /tmp harness): 244 random items, 76 rows, pool 132: full bind + 202 wheel frames +
  45 drag frames - every item in rows r0..r0+11 had its own tile at the right x / _ry / _w / _h, no stray or shared
  tile, Gg right, max 49 tiles in use, 56 GearPage calls; drag to foot / middle = max / max/2; thumb _ty exact;
  3000 random cursor points (mid-glide _gs 1820) = 0 GearHit mismatches. PERKS: wheel 3 rows, drag foot / middle /
  top = pp 27 / 14 / 0 of 40, bar hidden at 10 perks, SkHit 232 on the bar, rows beside it.
- AMMO: AmmoOk.gek {ammo} = 2 loaded now (GetPlayerCurrentAmmo), 1 the weapon in hand takes it and it is carried,
  0 no. Card: LOAD button (1) / "LOADED" (2). GearAct kind 4 = EquipItem the ammo (loads it). Pouch A tiles _ld =
  loaded now -> SAGE bar Ld.

0.33b: picked tab white = slanted cell between the painted separators (Band art separator stripe 471->534 px; cell left edge = slot before's right edge, whiten.py); GEAR dev snapshot was 355-569 ms per category switch (Snapshot=1), now once per page build.
0.35: navbar tabs built like B.A.N.K. buttons. Per tab T<i> (children, all zoom -1): Body = white.dds rect between the slants, LW = tab_cut_l (B.A.N.K. cut_r, top-right triangle) and RW = tab_cut_r (cut_bl, bottom-left triangle), slope 21 units over 40, centred on the 180 x 40 click area (top edge -10.5..169.5, bottom 10.5..190.5, 6-unit gaps; OVERALL straight left edge at 0). Their colour is a formula on _act (copy _act, mul (255 - v), add v): picked = 255 white, not picked = dark glass (8,13,21,118). Not picked only: sheen Cr / CrL / CrR (tab_polish = polish, tab_crown_l/r = the cut mask x polish, made from tools/bank/icons_src), glint Gn (glint_r) on the right slant, 1-unit Lip. Hover: HvBody / HvLW / HvRW white alpha 26, visible = copy _hov, gt src _act. Labels: TYPE Pic/L visible _act eq 0, INK PicOn/LOn visible _act. Band0..5, A and the tab Hot plates are gone; blade_* art and whiten.py are unused now (B0 / B1 still use blade_tab_on). preview.py --tab-hover N sets T<N>/_hov.
0.36: GEAR category column F0..F5 = B.A.N.K. style A filter buttons (gen_frame.py trap(), owner fixes 18:10x-18:12x): 34 x 34, pitch 38, x = grid - 38, no rail. Each state is a trap (top strip from x 10, Low from y 10, Cut = gear_filter_cut = B.A.N.K. cut_br 10 x 10, top-left chamfer): Idle 0x111314, Has 0x3A3D3F (visible _has), On 0xB4B8B9 (visible _act, 38 wide so it touches the grid) + OnShade (fade_to_left, black alpha 95, the last 10 units). Hot = 0xDDDFDB alpha 13. Symbol 25 x 25: rgb = copy _act, mul (ink - 255), add 255 (white / 0x17191A), alpha = _has x 175 + 80. GearList.gek sets F<c>/_has each build (iHSFOvH0..5: item count after the worn one > 0, before the category skip; F0 = anything). GearSnap already dumps F<i>/_has.
0.36 navbar (Bald: "bank's navbar not pure white tho"): tabs are B.A.N.K.'s BUY / SELL metal (classic_controls metal(part)): SILVER picked / IRON not, by_act per part, opaque. Face MID (Body/LW/RW), Crown TOP top half (tab_polish, tab_crown_l/r = top half of the slant mask x polish; tab_crown_r = B.A.N.K. crown_bl), Foot BASE bottom half (tab_reflect, tab_foot_l/r; tab_foot_r = foot_bl), GnL / Gn = EDGE alpha 183 (tab_glint on both slants: both lean the same way), Lip EDGE 1 unit. Labels PAPER / KEY_INK 1A1B1C. Preview picked: lip 251, top 225, middle 194, bottom 142 (B.A.N.K. SILVER); idle 69 / 49 / 26.
0.36b (Bald: "make ovum use same icon, bank one"): GEAR category symbols are B.A.N.K.'s own filter icons, art/gear_bcat_<filter>.png = tools/bank/icons_src cat_all / cat_wpn (weapon) / cat_gear (apparel) / cat_aid / cat_ammo / cat_misc. The old gear_cat_*.png stay in art/, unused.
0.36b caps (Bald picked "GEAR 的 CAPS 前加瓶蓋"): GEAR header split into IvW "WEIGHT a / b" + IvC "CAPS n" (GearList.gek writes both, GearSnap dumps IvC) with B.A.N.K.'s cap glyph Cu (gear_cur = icons_src cur.png, 14 x 14, CAP tint 0xB8B4A8) between them: IvC ends at 1351, Cu x = IvC x - IvC width - 17, IvW x = Cu x - 10 (right-justified, follow the rendered widths). preview.py now sets every text tile's width trait to its rendered width (like B.A.N.K.'s preview), so width formulas preview right. OVERALL letter cap badges (stat_cap) unchanged.
0.37 (Bald: "force player to put down the weapon before open ovum", "there still few hotkey like m or i that point to pipboy", "after ovum close, weapon out"): every open request goes through Req.gek {page}: a drawn weapon is put away (JIP LN SetWeaponOut 0, as Casino Weapons Reholstered's unholster.txt) and Tick opens once IsWeaponOut = 0 (root _wpn 1 since _wpt; after 2 s it opens anyway, logged); a second tap while waiting cancels and draws again. _wpo 1 = O.V.U.M. put it away: Open.gek close draws it again (SetWeaponOut 1) if GetEquippedObject 5 is valid ("ovum: weapon drawn again"). Hotkeys: lStewieAl's Tweaks [Hotkeys] iOpenMapKey / iOpenLocalMapKey / iPipboyItemsKey / iOpenQuestsKey / iPipboyStatsKey / iPipboyDataKey (Bald: Keybinder writes zzzzKeybinder.ini - M 50, , 51, I 23, J 36), read with StewVal "<key>:Hotkeys" (HkRead.gek, at Boot) into OVUM/Hk _k0..5 (pages _t 4 4 0 3 5 3), switched off with FORESKIN LibKeyGrab (HkGrab.gek) while O.V.U.M. has control 14, given back at Stock hand-over / load. Read raw on the press: closed = open on that page, open on that page = close, other page = switch. addon.ini KeepPipBoyHotkeys=1 leaves them to the game. Unproven: whether Stewie's hotkeys honour DisableKey - Tick logs "hotkey still opened the Pip-Boy" if MenuMode 1002/1003/1023 comes up within 1 s of one.
0.37b OVUM.dll (Bald 16:37 "when weapon put down, in overview, the weapon kind, put at side", OVERALL picture with the pistol at the hip, hand empty): 0.37 holsters before opening, so the copy is made with the Weapon bone under Bip01 Pelvis (1hpholster.kf "prn: Bip01 Pelvis") holding the holster's local transform. PvPose moved the bone under Bip01 R Hand (log: "Weapon bone ... moved from ..., now under Bip01 R Hand") but <WPN>Aim.KF has no Weapon track (1hpaim.kf strings: Bip01 L / R Hand, "Prn: Bip01 R Hand"; 1hpequip.kf has "Weapon"), so the old offset stayed and the gun hung beside the hip. Fix: after the move, the Equip group is activated, updated at 0 then at its last key (0x508100 m_fLastKeyTime) and deactivated, before MTIdle / Aim - the Weapon bone gets Equip's in-hand transform, drawn or holstered alike. Log: "preview: weapon in hand from <old parent> (player weapon out N) - Equip sampled at its end ...".
0.37c OVUM.dll (Bald 16:46 "make the copy holding the weapon all the time instead of pull it when switch page"): 0.37b stopped the Equip group with vtbl +0x88, which is not Deactivate - FalloutNV.exe vtables BSAnimGroupSequence 0x101DE3C / NiControllerSequence 0x1096584 have +0x88 = 0xACBB70 in both, +0x8C = 0x4EFDC0 / 0xA35030 (units.json ?Deactivate@NiControllerSequence = 0xA35030). Equip stayed active and replayed the draw with the copy's live time on every new copy (one per OVERALL showing). Now +0x8C (PvSample too), and the Weapon bone's in-hand local transform (+0x34..+0x67) is kept and written before every copy update (PvClone). Log: "Equip sampled at its end 1 (1 = then stopped, 2 = stop refused)".
0.37d (Bald 16:57 picked "拿掉" for pane_light): panel Lens tile (pane_light.dds, whole screen, depth 2, bound to Gl) removed from panel_A.py glass() - its fixed glow / white smears over the live glass read as a second unmoving layer of glass. pane_light.png / .dds stay, unused. Only PnLook.gek changed. Before / after: HSF_dev_attic/incoming/o037/lens_037d.png.
0.37e (Bald 17:12, O.V.U.M. "450 / 297" vs the game's "449/411"): the game's Pip-Boy weight (fnv_decomp inventorymenu_rtti_variant.cpp ~line 320) is BSsprintf "%d/%d" of GetActorValue(0x2E InventoryWeight) and (int) Actor_GetMaxCarryWeight 0x8A0C20 = AV 0x0D CarryWeight + ApplyPerkModifiers(0x16). O.V.U.M. rounded (%.0f) and used the bare CarryWeight AV (no perk entry, -114 here). GearList IvW and GearStats St0 now: Floor InventoryWeight / Floor (GetPerkModifier 22 CarryWeight) (JIP; ShowOff GetMaxCarryWeightPerkModified does the same).
0.38 S.P.E.C.I.A.L. breakdown (Bald 17:25, ChatGPT's spec): Sv/Q0..Q6 get _base (GetBaseAV) _gear _chem _other _pen (positive) _total (GetAV), base + gear + chem + other - pen = total; Sv/_scale = max over rows of max(total, base + bonuses), Ceil to a multiple of 5, >= 10. Source split in OVUM.dll OVUM:Special (no script command gives applied magnitude + source kind: JIP GetTempEffects = timed only with the form's magnitude, GetActiveEffects = spells only): walks Actor +0x94 MagicTarget vtbl +0x08 GetActiveEffectList; ActiveEffect +0x0C EffectItem, +0x10 active, +0x1C magnitude (signed: ValueModifierEffect::Finalize 0x82BD20 negates detrimental), +0x2C spell type (6 enchantment = gear, 7 potion = chem, else other; any negative = penalty); EffectItem::GetAffectedActorValue 0x403EA0, +0x14 EffectSetting, GetArchetype 0x810FD0 == 0 (value modifier); AV 5..11. Writes _eg _ec _eo _en per row; SkFill.gek adds base / total, puts the remainder into _other (+) or _pen (-) and logs "ovum: SPECIAL <name> remainder N" when it changes. Refreshed with the page every 60 frames (Tick). SkSnap appends Sv/_scale + the six parts. preview.py sample: STR 6+2g-1=7, PER 7+5c=12, END 9+4g+6c-2=17, CHA 3, INT 8+1o-3=6, AGI 8+1g+2c=11, LCK 9+13o=22, scale 25.
0.38b S.P.E.C.I.A.L. base counts traits (Bald 17:39 "some trait do effect point too, but its count as basic (count when choosing perk)?"): yes. Every perk requirement on a S.P.E.C.I.A.L. in FalloutNV.esm (49), TaleOfTwoWastelands.esm (41), Fallout3.esm (13), NS Hardercore / NS QuickSelect is GetPermanentActorValue (CTDA 0x1EF; no GetActorValue / GetBaseActorValue). Its condition function 0x59C680 calls ActorValueOwner slot 8 = for the player 0x93AD60 = GetBaseActorValueF + modifier group 1 (0x94C4C0). Group 1 is only written by ForceActorValue (0x93B240 AlterModifier(1)), which ValueModifierEffect::ApplyActorValueModifier uses on the player for spell type 4 (ability) with no conditions (ActiveEffect::HasConditions 0x7DF210) and base-effect flag 2 (recover, 0x403E60): traits, implants, perk abilities. Gear (6), chems (7) and conditional abilities go to group 0 (ModActorValue, temporary) - not counted. OVUM.dll now sorts those abilities into _ep (+) / _enp (-, also in _en) and logs every S.P.E.C.I.A.L. effect once (spell form id, name, type, counted or not); SkAv mode 2 = GetPermanentActorValue; SkFill _base = that + _enp (a permanent penalty stays in _pen), new _perk = the exact perk-requirement value, Nt note uses the new base. Parts still add up to _total.
0.39 ChatGPT's S.P.E.C.I.A.L. look installed as delivered (hand-off skills_A.py 17:54 sha16 b5541b8ecd17fafe, art sk_counts.png d1491e6910c3d4ad, sk_divisions.png 13c1871edce85298; built on our 0.38b skills_A.py, so nothing to merge; the other hand-off *_A.py / art are older copies, not taken): legend SCALE 0-_scale + BASE/GEAR/CHEMS/OTHER/PENALTY swatches, per-row source icons with counts (sk_counts digit atlas), stacked bar base/gear/chem/other with a struck penalty tail, cuts every point (wider at 5s, sk_divisions) up to _scale 60; '/ 10' and the sk_ticks steps gone. SkLook0..15 (12..15 new), sk_counts.dds + sk_divisions.dds new.
0.40 GEAR worn extras (Bald 18:12 "slot cant cover all, like some mod stuff", card answer "常用加固定格+其他清單"): ARMO scan of the active profile (254 plugins) - biped 7 backpack 38 items, 17 addon1 30 (24 alone: cut-off coats), 18 addon2 6 (web belt, small sack, holster), 19 addon3 1, 3 / 4 gloves 33 / 41, 8 necklace / scarf 39, 15 choker / collar 42, bandanas 1 + 9. New slots S7 BACKPACK (7) S8 RIG (first of 17 18 19 not shown) S9 GLOVES (3 else 4) S10 NECK (8 else 15), hit codes 170..173; every other worn apparel (biped 0..19 minus 5 / 6 Pip-Boy + weapon, deduped by ref) goes to the OTHER list Ow (GearSlots.gek -> *OVUMSl/Ss/Sk/Sc 11 + k, GearOw.gek fills rows W0..W11, hit codes 180..191, the wheel over Ow scrolls _top). Unequip (GearAct / GearCard) for slot <= 4 or >= 7. Log "ovum: GEAR worn: N items, slots a, other b, missing c" when it changes (missing is 0 by construction: everything not in a slot goes to OTHER). Placeholder look (gear_A.py others()), contract in check.py / README, hand-off HANDOFF-0.40.txt.
0.41 GEAR equip fix + drag and drop + right-click menu (Bald 12-20 19:00 "cant equip anything, add drag stuff, and right click menu"). CAUSE: since M6 (939d97c, MAP) Tick.gek's left-click chain sends codes >= 500 to MpClick before the GEAR branch (>= 100), and the right click only went to GearClick for 100..199 - the grid items (GearHit 1000 + n) could neither be selected nor right-clicked, so nothing in the grid could be equipped (his 19:00 log: actions only on slots / pouches, none on a grid item). Fixed by routing on _tab (GEAR first). Pip-Boy: FalloutNV.esm / TaleOfTwoWastelands.esm PipBoy 00015038 biped 0x40 (6), PipBoyGlove 00025B83 biped 0x08 (3 left hand), both non-playable (BMDT general flag 0x40) - the glove has no bit 6, so GearPip.gek names it; Pip-Boy parts never fill a slot / OTHER. Drag: GearDrag.gek (G _dst 0 idle / 1 pressed / 2 dragging after 6 units / 3 pressed elsewhere; ghost Dg, dim Dm + Gi/Dm, hint Dh via GearFit.gek: apparel by GetEquipmentSlotsMask against the slot's bipeds, weapon -> WEAPON, pistol -> SIDEARM / melee -> MELEE = NVSE SetHotkeyItem), drop in GearUp.gek (worn -> grid = unequip, S5 / S6 -> grid = ClearHotkey). Menu: GearMn.gek (main action from GearPri.gek + DROP unless quest flag 0x400 + INSPECT), rows 193..198 in GearHit, clicks in GearUp (outside / right / Esc close). Actions in GearDo.gek (1 unequip 2 equip 3 use 4 load 5 drop one 6 hotkey 7 hotkey off). Untested in game.
0.41b GEAR right-click menu + INSPECT = B.A.N.K.'s (Bald 12-20 19:24 "click menu and inspect can see how bank do, just copy it"). What B.A.N.K. does:
  - Item menu (BANK\Ctx.gek, tile BANK/Ctx from tools/bank/gen_frame.py CTX_*): opens on a right PRESS on an item, at cursor + 4 (flipped to cursor - 4 - size when it would leave the frame); 160 wide, backing CTX_GAP 0A0B0B a235 that shows as a 1-unit gap round bars 158 x 18 at a 19 pitch (CTX_BAR 242625 a235), an 18 x 18 glyph cell (1B1C1C), a 10 x 10 white glyph (icons ctx_add + / ctx_amt = / ctx_info i / ctx_rm -, tinted CTX_INK B4B6B5), the name in caps (font 2 at 46 %, x 24), a ">" (ctx_more) on rows that open the amount picker; hovered bar dark red CTX_HOT 3E0806 with text EADADA; a row it cannot do drawn at alpha 100, not hoverable / clickable. Hover tick UIMenuFocus, a row click UIMenuOK, then it closes. A click outside closes it; a right press anywhere closes it and on an item opens a new one there; another menu on top / Space / a tab switch close it; while open it takes every click and the wheel.
  - INSPECT window (BANK\Isp.gek, tile BANK/Isp, gen_frame.py ISP_*): only from the menu's INSPECT row. 480 wide, black a250, title 20 (191B1B; glass glyph, the name, a 16 x 16 dark red X 410C0C / hot 7A1712), path line ("Weapons > Rifles", from GetType / GetWeaponType / GetEquipmentSlotsMask / GetEquipType) and weight (%.2f) with st_wg, picture area 1,40 478 x 230 on istripe (1 texel a unit, tint 3C3E40) - the S.A.C.K. picture keeps its cells' shape, at most 406 x 195 and 110 a cell, a plain icon 120 x 120; stat rows (Info.gek side + 10 -> InfRow.gek panel 1, up to 16) 227 x 18 (111212) at a 21 pitch from y 278 in two columns x 8 / 243 (first half left): weapons DAMAGE DPS CONDITION AMMO, armour DAMAGE RESIST / THRESHOLD CONDITION ARMOR CLASS, aid ADDICTION CHANCE, every item WEIGHT VALUE VALUE / WEIGHT, then one row per GetItemEffectString part (red lowers / green raises; Rads, needs reversed); a description (IspDsc.gek: Descriptions items_local / items ini, B42 Descriptions, GetFormDescription without markup, else an auto line; 600 chars) under a rule, the window fitted to its laid-out height a frame later; a 1-unit 4B4F52 rim. Placed in the frame's middle, 20 up; dragged by its title; closed by X, Esc (pause menu), a tab switch, DEAL, Space. B.A.N.K. also shows a turnable 3D model (Isp3d.gek, JohnnyGuitar overlay + FORESKIN.dll BankIspPort on the BarterMenu tiles) - NOT copied.
  O.V.U.M. copy: gear_A.py Mn = the Ctx look (rows R0..R5 _has _hov _act _en, L / LH / Ic; Mn _in 1, _rw 158, _rh 19), Isp = the INSPECT look (contract in gear_A.py / check.py / README); B.A.N.K.'s glyphs copied to textures\FORESKIN\Addons\OVUM\bank. GearMn.gek rows: main action (EQUIP / UNEQUIP / USE / LOAD), DROP (dim for a quest item), INSPECT. GearUp.gek B.A.N.K.'s click rules (menu opens on the right RELEASE as all O.V.U.M. clicks; Esc closes the menu, then the window). GearIsp.gek = Isp.gek (flat picture), GearInf.gek = Info.gek (the player's first stack of the base), GearIRow = InfRow, GearDsc = IspDsc, GearAdd = InfAdd. GearHit 199 = over the window (nothing under it lights or clicks, the wheel stays). Tabs.gek closes both on a page switch / open.
0.41c GEAR INSPECT 3D model (Bald 12-20 19:47 "3D 旋轉模型沒搬過來: do that too"). Why 0.41b had no 3D: the model itself is pure script
  (BANK\Isp3d.gek, copied as SACK\Isp3d.gek): JohnnyGuitar's PostUI camera overlay reference (EditorIDToFormID "JG_CameraOverlayRef_PostUI"),
  JIP InsertNode / AttachModel of the item's world model (apparel: GetBipedModelPath 2) under BankIspR > BankIsp > BankIspYaw > BankIspOff,
  centred by GetNiBound, lit by the overlay GMSTs. Nothing there is barter-only. The barter-only piece is FORESKIN.dll's camera cut
  (editor/src/main.cpp BankIspPortEvent / IspTile ~line 566): IspTile() reads BarterMenu/BANK/Isp (_vp 1), else HUDMainMenu/HSF_Root/SACK/Isp,
  nothing else; without the cut the overlay camera draws over the whole screen, so the scripts cap zoom at 1.15 and allow no pan.
  O.V.U.M. copy (no FORESKIN.dll change): GearI3d.gek = SACK\Isp3d.gek with nodes OvIsp*, state *OVUMI3 / *OVUMI3R / *OVUMI3P, tile
  OVUM/P/G/Isp, events OVUM:IspPort / OVUM:IspPortOff. OVUM.dll 0.41c has those two events: the same viewport / frustum cut as FORESKIN.dll's,
  reading OVUM/P/G/Isp (traits _vp _vl _vr _vt _vb _vok _rfh _rfl, declared in gear_A.py, check.py contract). It saves the camera's full-screen
  values at each cut start and puts them back on IspPortOff and before a load / new game / main menu (NVSE messages 6 / 14 / 2).
  GearIsp.gek: op 2 tries GearI3d op 1 (picture centre = _px + Isp x + 240, _py + Isp y + 155), hides Isp/I on success; op 1 = B.A.N.K.'s
  controls (left drag in 1,40 478x230 turns, double press < 350 ms resets, wheel 264 / 265 there zooms, middle drag pans), GearI3d op 3 every
  frame, the flat picture back when it returns 0; op 3 removes the model. *OVUMIw 5..12 = S.A.C.K.'s *SkIw 4..11 (4 is O.V.U.M.'s button edge).
  Removed also from Tabs.gek (page switch / open), Open.gek op 0 (O.V.U.M. closes) and Boot.gek (load). The model is PostUI: it draws over
  everything inside the picture area, also the right-click menu or a drag ghost there (B.A.N.K. the same). Untested in game.
0.42 HEALTH ACTIVE EFFECTS = the Pip-Boy's list (Bald 12-20 20:00 "need show what the effect is", "also it did show all effect").
  Before: the rows came from FORESKIN's Fx channels (core DxEffects.gek: JIP GetTempEffects + GetActiveEffects 2) - name, icon, time and
  kind only, at most 12 sources, abilities only when Effects.ini names them. Now OVUM.dll event OVUM:Fx (ovum.cpp FxEvent) builds the list
  the way StatsMenu_UpdateActiveEffects (0x7DDF00, fnv_decomp statsmenu.cpp) does: walk the player's MagicTarget (+0x94, vtbl +0x08 list,
  nodes {item, next}); keep an ActiveEffect when +0x10 active, !EffectItem::IsScriptBasedEffect (0x404730), and
  !EffectSetting::IsScriptEffect (0x7DF1B0) unless the base effect has flag 0x2000; add it when the effect's AV (IsActorValueUsed 0x403EE0,
  GetAffectedActorValue 0x403EA0) has an abbreviation (0x66EB00) and (duration +0x20 != 0 or spell type +0x2C is 1 / 6 / 10 or type 4 with
  conditions, flags +0x18 & 0x80) - or when the base effect has 0x2000. Group by the MagicItem's TESForm (RTTI complete object from
  ActiveEffect +0x08), sort by name (case-insensitive). Inside a group: 0x2000 effects as their base names, the rest summed per AV
  "(int) magnitude +0x1C", "%s %+d", ", ". ALCH equip type 13 is named by the GMST at *(char**)(0x11D1EF0+4).
  So Concussion-like scripted effects and perks / traits without conditions are no longer listed (the Pip-Boy does not list them either).
  Rows: Nm, Kd (kind tag from the source: WITHDRAWAL type 10, GEAR ENCH / type 6, MEDICINE / FOOD / ALCOHOL / CHEM by ALCH equip type
  11 / 12 / 13 / other, DISEASE type 1, ABILITY type 4, else BUFF / HARMFUL by the sum's sign), T, Fx (60 chars + "  +N more"), _cat, _fid.
  Icons (HlFxIc.gek): FORESKIN's AuxVar *HSFFx:<_fid> picture when it has one (kind 3 there = NEED), else by _cat. Wheel over the list
  scrolls (H _etop), Eb / Ek bar. Hover card Ed (HlFxHov.gek every frame from Tick.gek): full AV names (L0..L9) and the base effects'
  descriptions (TESDescription::GetDescription 0x482E90 on EffectSetting +0x30), "Scripted effect - no stat changes." when nothing else.
  71999h: Enhanced Movement.esp SPEL 01045C36 EMProneAbility "Prone Bonus" (type 0) has two effects (MGEF 00031D73 AV 42, MGEF 0006AA5D
  AV 14) with duration 259,200,000 s = 72,000 h = 3,000 days - the mod's "permanent"; FORESKIN showed the time left. Now T is empty when
  more than 720 h are left (and for effects without a duration). Untested in game.
0.43 SKILLS S.P.E.C.I.A.L. portraits = Bald's paintings (12-21 01:11 "img/point/ use these for SPECIAL"). img/point/<letter>.png
  (1254 x 1254 RGB; s.png is really a 1024 WebP), by content: s soldier with rifle, p eye / ear / nose, e heart and lungs, c cigar and tie,
  i brain, a spine nerves, l clover dog tag. Resized to 128 x 128 as tools/ovum/look/art/sp_<letter>.png (make.py -> textures
  FORESKIN\Addons\OVUM\sp_<letter>.dds); skills_A.py portrait() puts them in Sv/Q0..Q6 Portrait/Art in place of sk_atlas cells 13..19,
  frame and letter key kept. Look only, no script change. Untested in game.
0.44 SKILLS cards: portraits = Bald's skill paintings (12-22 02:09 "i put all the stuff in skill folder now, put it in"). img/skill/*_pp
  (by content; several are WebP / JPEG whatever the extension, 992..2048 px, no alpha): trade = Barter, eg = Energy Weapons, bomb = Explosives,
  small = Guns, lock = Lockpick, med = Medicine, melee = Melee Weapons, fix = Repair, tech = Science, snake = Sneak, talk = Speech, eat = Survival,
  beat = Unarmed. big_pp (Minigun barrels, Big Guns) has no card: the page shows the 13 FNV / TTW skills (SkFill), Big Guns is not one.
  Centre-cropped square, 128 x 128 as art/skp_<ab>.png -> skp_<ab>.dds; skills_A.py skill_portrait() replaces the sk_atlas cells 0..12
  of Kv/K0..K12 (frame + letter key kept). sk_atlas is now unused by the look (miniature() kept). Untested in game.
0.45 SKILLS: Big Guns = the 14th card K13 (Bald 12-22 "TTW has big guns and small guns, isnt?"; his load order: SWEEP restores
  AVBigGuns "Big Guns", JIP LN jip_nvse.ini bEnableBigGunsSkill=1). How the game decides (proved, not guessed):
  - fnv_decomp actorvalue.cpp 89 registers BigGuns (33) with flags 0x2000; statsmenu.cpp 689 / 702 (Pip-Boy skill list),
    levelupmenu.cpp 1338 and tesnpc.cpp 891 skip a skill while GetFlag(av, 0x2000) is set.
  - jip_nvse.dll (mods/[DB] - JIP LN NVSE Plugin, objdump) 0x100113AD: mov ecx,[0x11D624C] (= ActorValueInfo array 0x11D61C8
    [33]); eax = 0x2000, cmovne 0x410; mov [ecx+0x44],eax - the ActorValueInfo flags word (TESForm 0x18 + FullName 0xC +
    Description 0x8 + Icon 0xC = 0x38 name, 0x3C abbreviation, 0x44 flags). 0x410 = on (as Guns / EW), 0x2000 = off.
    0x100134EA also gives it the skill derive callback 0x643BD0 (+0x4C). The ini key string is at 0x100670AC (key id 3).
  - So OVUM.dll 0.45 OVUM:BigGuns: on = ActorValueInfo[33] flags & 0x2000 clear, read live; Kv/_bg 1 / 0.
  - Governing S.P.E.C.I.A.L.: not in the AVIF record. GetSkillAttributeAndBase 0x643BF0 reads the table 0x119B144, one int per
    skill 32..45 (14 ints, the base settings table 0x119B17C follows right after); [1] = Big Guns. The Steam exe is packed, so
    it is read at run time only, and used only if all 14 are 5..11 with Barter 8 (CHR) and Energy Weapons 6 (PER): Kv/_bgv,
    SkFill shows STR..LCK, else END (Fallout 3's). OVUM_dll.log logs flags / table once per change.
  Cards: K0..K12 keep their skill (SkAv 0..12, SkTag codes), K13 = SkAv 13 BigGuns, tag code 33. Places from traits _col / _row
  (look x = _col * 752 + 42, y = _row * 76 + 254; defaults = the 0.44 grid); SkFill sets slot = i (off) or Barter 0, Big Guns 1,
  K1..K12 2..13 (on) - the Pip-Boy order with JIP. K13 visible = its _on = Kv/_bg. Big Guns off (or OVUM.dll older than 0.45):
  preview pixel-identical to 0.44 (diff bbox None). check.py evaluates me()-trait places now (me_formula). The perk list has no
  skill rows (nothing to add there). preview.py --bigguns 0 / 1. Untested in game.
0.46 (Bald 12-22 16:06: new icons, whole screen, no top bar, no gap in the navbar, skill sources):
  - Icons: img/styled_pp/*_pp (14, Big Guns too) -> art/skp_<ab>.png, img/style_point/<l>.png -> art/sp_<l>.png, same
    centre crop / 128 px as 0.43 / 0.44 (style_point letters match their pictures).
  - Whole screen: the plate Pl is sized to the screen by Open.gek like Dim / Gl (look gives 0, 0, 0, 0; panel_A.py
    contract). No window edges Bt / Bb, no header (Hd, Ha, Orbit, Ttl, Sep, Sub); N stays (Open.gek writes it), hidden.
    The panel (still 1560 x 860 units for the pages) is centred on its part below y 54: y = (960 - h + 54) / 2 - 54
    (23 at 1440p); preview.py the same.
  - Navbar: tabs 252 wide at 24 + 252 * place (were 180 at 186: a 6-unit gap), so neighbouring slants meet and the six
    fill 24 .. 1536; Tick.gek's click areas the same.
  - Skill sources: OVUM.dll 0.46 OVUM:SkillFx = SpecialEvent's walk for actor values 32..45 -> Kv/K<card> _eg _ec _eo
    _en (gear = type 6, chems = type 7, other = the rest positive, penalty = every negative). SkFill: base = GetBaseAV,
    remainder (GetAV - base - parts + penalty) into other / penalty, not into penalty when the total is 100 (the cap).
    Card: stacked meter on 0..100 (BASE GEAR CHEMS OTHER colours of the S.P.E.C.I.A.L. page, penalty struck after the
    total), source line Src (Sb Base n, icon + Sg / Sc / So, Sp), legend in Kv; V is "n / 100" only; Kn "GOLD = 100".
    _lg 1 logs effects (OVUM_dll.log "skills:") and remainders (FORESKIN.log "skill K..").
  - Build.gek's root inject got its pad space (inject_pad, one of the old hits). Untested in game.
0.46b (coordinator STEP 3: prove the skill formula, the cap, what perk requirements read, magazines; fix the split):
  - Governing table bug: GetSkillAttributeAndBase indexes 0x119B144 by ACTOR VALUE (the compiler folded the -32 in), so the
    skill entries are 0x119B144 + 4 * 32.. = 0x119B1C4 (8 7 6 6 6 9 5 9 9 10 10 8 7 7, read from FalloutNV.exe .data - only
    the .text is encrypted). 0.45 read [0..13] (garbage) and logged "governing table unexpected" (game log 12-22). Fixed
    (SkillGov()); Big Guns = [33] = 7 END.
  - Skill value: AIFormulas::CalculateSkillValue 0x643C20 (fnv_decomp aiformulas.cpp 29) = base setting + floor(attr *
    fAVDSkillPrimaryBonusMult) + ceil(Luck * fAVDSkillLuckBonusMult); GetSkillValue 0x643C90 (494) adds fAVDTagSkillBonus
    on a tag skill. Settings (name / default from .rdata via units.json): 0x11CDB30 fAVDSkillPrimaryBonusMult 2.0,
    0x11CDD84 fAVDSkillLuckBonusMult 0.5, 0x11CCF5C fAVDTagSkillBonus 10, 0x11CDB24 fAVDSkillBarterBase 3.0 (exe default;
    the ESM / mods may override - read live, value at +4). abCurrent false = attributes now, true = attributes without
    the temporary modifiers (base + permanent group).
  - Pip-Boy: StatsMenu UpdateActorValueTile 0x7DFB00 (statsmenu.cpp 383) shows GetActorValueAsInteger 0x66EF20 (floor of
    the clamped current value; ClampValue 0x66F190 flag 0x10 = 0..100 for skills) and its (+)/(-) mark is (value -
    GetPermanentActorValue) + trunc(GetSkillValue(false) - GetSkillValue(true)): the game counts an attribute raised by
    chems / gear as a skill change. Whether that part is inside the shown number could not be proven statically (the
    skill bonus slot 0x123 and the modifier groups are not decompiled, .text encrypted): OVUM.dll decides it from the live
    numbers (which of "with" / "without" the attribute part leaves the smaller remainder) and logs the decision.
  - Perk requirements on skills: FalloutNV.esm 50, DeadMoney 6, HonestHearts 4, OldWorldBlues 2, LonesomeRoad 2,
    TaleOfTwoWastelands.esm 17, Fallout3.esm 3 - all GetPermanentActorValue (CTDA 0x1EF, PERK conditions before PRKE;
    none GetActorValue / GetBaseActorValue). Condition -> ActorValueOwner slot 8 = 0x93AD60 (0.38b) = GetSkillValue(true)
    + the permanent modifiers (traits, implants, perk abilities). OVUM.dll calls the same slot (only if it is 0x93AD60).
  - Magazines: ingestibles (spell type 7) -> CHEMS (as the Pip-Boy EFFECTS list groups them).
  - OVUM.dll 0.46b OVUM:SkillFx: per card _ok _shw (Pip-Boy number) _pk (perk value) _ea (GetSkillValue false - true) _ein,
    _ep / _enp (permanent skill effects, in _pk; _enp also in _en), _eg _ec _eo _en with the attribute part split by source:
    the governing attribute and Luck (GetActorValueAsInteger) minus their temporary effects (gear / chems / other /
    penalty, permanent ones skipped), then the formula stepped through + gear, + chems, + other, - penalty (clamped 0..10);
    what the steps miss goes to other / penalty (logged). Kv _esig / _ecnt (effects on skills and S.P.E.C.I.A.L.).
    _elg logs every effect, every card's split and the settings. SkFill: total = _shw, base = _pk + _enp, remainder into
    other / penalty (not penalty at the 100 cap) and logged whenever it changes (_rm), also on the 60-frame refresh
    (Tick.gek already refills SKILLS every 60 frames while it is open). Untested in game.
0.47 SKILLS for the full-screen frame (coordinator STEP 4; NOT deployed - waits for the coordinator's frame / Open / Tick):
  - Frame assumed: P at 0, 0 of the screen, 1706 x 960, navbar y 0..40, page area x 24..1682 / y 52..888, footer y 900.
    skills_A.py: level row y 52..122 (XB 209..1497, XN badge at 1510), sub-tabs y 128..168 (224 wide, 236 apart, the
    legend BASE..PENALTY in that row: Kv from x 860, Sv from 1057 with SCALE at 880), views y 172..888.
  - SKILLS: 2 x 7 cards (x 42 / 871, 800 wide; y 178 + 101 * row), 84 x 84 portraits, name zoom 84, total "55 / 100"
    zoom 92 on the right of the name line, TAG plate before it, meter 102..800 (18 high), Gv + the source line under it.
    The source line is details()' own (source_line(): Base + count strips, icons, penalty strip) from the card's traits;
    from 100 up (a base of 100) the game's text line Src shows instead (the strips count to 99). Big Guns off: 13 cards,
    the last right slot empty.
  - PERKS: 19 rows (Pv _rows 19; P0..P18, 35 apart from y 210, list 600 wide), scroll bar 665 high; detail pane x 644,
    1038 wide, picture 256. The scripts take the row count from Pv _rows (no trait = 13: the live 0.46 look keeps
    working): SkHit / SkHov / SkList / SkPerks / SkWheel / SkClick (hit codes 210 + row, < 230) / SkSnap (P13..).
    check.py: Pv _rows 13..20, P0..P<_rows - 1> required, rows past it warned.
  - S.P.E.C.I.A.L.: seven rows 101 apart, 84 x 84 portraits, bar x 420 (row) 1140 wide (was 1020; the division atlas is
    drawn for 1020 and scaled by its zoom, height and crop by 1140 / 1020), V at the right.
  - check.py's frame constants (W 1560, page area y 108..794) are the coordinator's: it warns "reaches outside" for this
    page until the frame lands. Renders made with a local frame (scratch copy of panel_A.py at 1706 x 960, P moved to
    0, 0 by a wrapper) - nothing of it committed. Untested in game.

## O.V.U.M. 0.47: every page fills the screen (2026-12-23)
- Asked 12-23 00:06: new pictures for the skills and S.P.E.C.I.A.L., "cover the whole screen with o.v.u.m", no title
  bar, no gaps in the navbar (crop of the EFT one: one dark strip, slanted tabs, runs on empty to the right), skill
  sources like the S.P.E.C.I.A.L. ones. 0.46 (first version) only put the plate over the screen; 0.47 lays out every page.
- Frame (panel_A.py): the panel P is the 16:9 screen, 1706 x 960 units (960 = the screen's height, 1.5 px a unit at
  1440p). addon.ini Width / Height are gone, Build.gek has the size. Tab strip y 0..40 with tabs 160 apart from x 0,
  footer y 900..960, the pages use x 24..1682, y 52..888.
- Wider screens: Open.gek centres P and sets P _sx (the screen's left edge in panel units, 0 or below) and _sw (its
  width); strip, footer, plate, glass and Dim use them to reach both edges. Narrower ones (16:10 = 1536 units, 4:3 =
  1280) cut the sides: not solved, it would need the panel zoomed.
- Sizes that sat in scripts now come from the look: the MAP window (Mw x / y / width, a square) in MpView, MpZoomAt,
  MpCtl, MpGo, MpHit, MpClick; the quest rows a page (K _rows, counted by TkBuild, at most 20 = codes 410..429); the
  ACTIVE EFFECTS rows (12..40) and their width for the cursor (E0 _hw); the TREATMENT picture box (_ix _iy _iw _ih);
  letters of a slot's item name (_nc); the GEAR menu and INSPECT stay inside OVUM _w / _h.
- GEAR 13 x 14 cells of 56 with a pool of 195 tiles (before: 11 x 11, 132): the first open of GEAR builds about 770
  more tiles. FORESKIN.log "GEAR page built in" was 244 ms in 0.45 - compare.
- Checked without the game: tools/ovum/look check + preview of all pages, and the real Tick / Hit / Hov / Click scripts
  run in gekplay.py with the cursor on every tab, button, row, slot and grid cell (1134 places), wheel and scroll bars
  of GEAR / PERKS / ACTIVE EFFECTS, map zoom at the cursor, drag, limits and ON ME. Nothing of it has run in the game.
- Done on the PC after the patch (2026-12-23): the repo copies of GearBuild2, Img, OvBuild, OvPic, OvSh, Txt still had
  `"%z"` without the trailing space (the live dev copies were padded by another chat's sweep, never committed here):
  padded with tools/inject_pad.py, now byte-equal to the live ones. Preview with the real art: SKILLS legend moved from
  x 860 to 770 (PENALTY ran into the Kn note "BASE + CHEMS, GEAR, IMPLANTS"), the TAG plate from x 540 to 440 (it sat
  on the "82 / 100" total). sackgrid.py says 13 x 15 cells of 56 (the brief said 13 x 14) - not changed.
- Sharp player picture (0.47): Pv 592 x 836. PreviewSize 0 / missing = OvBuild.gek sets _pvpx = Pv height x
  iSize H / 960 (1440 lines: 1254 px) and logs it; a set PreviewSize still wins. OVUM.dll 0.47 PvShot caps the picture
  at the device's depth-stencil surface outside the render (GetDesc; the target is made without a depth buffer of its
  own and shares it), at most 2048, rounded to 16; 1024 if it cannot be read; logs "preview: picture size cap" once.
  PvAlphaFill draws over the viewport and PvDump reads the target's own desc - neither assumed 1024. Untested in game.

## O.V.U.M. 0.48: its own sounds (2026-12-25, coordinator patch, not run in game)
- Asked 12-25 22:35: "add the sound, click, scroll, these stuff and play and zip close and open backpack sound when open the ouvm".
- OVUM/Snd.gek { n }: 1 click, 2 another tab, 3 hover (HoverSound=1; with 4 at most one every 40 ms), 4 / 10 a scroll notch (two
  files in turn), 5 an item picked up (drag starts), 6 put back / dropped / hotkey taken off, 7 refused, 8 the bag's zip opened (Open.gek),
  9 zipped shut (only when it was open; Boot.gek sets _snv -1 first so the close at a load is silent). Files
  ovum/sound/fx/foreskin/ovum/*.wav, 44100 Hz mono 16 bit, ElevenLabs output made by us: fine inside the mod, never a separate pack.
- How: TempCloneForm UIItemGenericUp + SetSoundSourceFile "fx\foreskin\ovum\<name>.wav" (path under sound\), kept in the temporary
  AuxVar "*OVUMSn<n>"; every play sets SetSoundTraitNumeric 3 to OVUM _snv and plays with PlaySound x 1. addon.ini SoundVolume 0 - 100
  -> whole dB quieter (Boot.gek, steps of x 1.122 up to 94.4: 70 = 3 dB, 100 = 0 dB, 0 = off).
- Facts (fnv_decomp, JIP 57.30 source, read 12-25):
  - Cmd_PlaySound 0x5C21E0: flags 0x101 | (arg > 0 ? 0x20 : 0x40000000) - always 2D. The exe's DebugPrintSounds filter names:
    0x20 = "System", 0x40000000 = "Animation-driven". 0x20 is not turned down by the dialogue fade; the plain form stops in menus
    (B.A.N.K. in BarterMenu, 12-13), the x 1 form does not.
  - Each PlaySound makes a new instance (InitSoundForm 0xAE5870 -> InitSoundPath): the same form played again overlaps, it does not
    cut. JIP StopSound ends every instance.
  - JIP SetSoundTraitNumeric 3 SETS staticAttenuation = |n| x 100 (whole dB quieter, > 100 = silent), also on what is playing now.
    A clone keeps its source's attenuation until set: UIItemGenericUp is 15.86 dB (FalloutNV.esm SNDD), so LibPlayWav.gek, which never
    sets it, plays 16 dB down.
  - EquipItem (0x5D0060 -> QueueEquipObject(..., abPlayPickUpSounds 1)) and UnequipItem (0x5D0300, the 6th argument 1) play the
    item's own equip / put-down sound; aid plays its use sound (Actor::EquipObject 0x88C830). The script's "silent" argument only drops the
    message. So O.V.U.M. adds nothing on equip / unequip / use / load. Drop (0x5B58D0 -> RemoveItem) plays nothing.
- What the game's sounds are in Bald's profile (loudest 50 ms RMS minus the form's attenuation; EFT UI Sounds wins for the menu
  clicks, Pipboy Sound Overhaul V3 for Pip-Boy and items): UIMenuOK about -27 dBFS, UIMenuFocus -44, UIPipBoyScroll -50,
  UIMenuCancel -39, UIItemGenericUp -43 .. -50, Pip-Boy open -31, close -28, gore bag open -30 / close -34; S.A.C.K. rummage
  (heard and fine) about -28. The game has no backpack / duffel sound.
- The patch's own wavs (RMS50 / peak dBFS): click -24 / -4.2, tab -22 / -4.1, hover -38 / -18.9, scroll_0/1 -33, pick -28, put -26,
  deny -26, zip_open -23 / -14.3, zip_close -24.1 / -14.0.

## O.V.U.M. 0.49: GEAR slot ghost icons from Bald's pictures (2026-12-25, preview only, not run in game)
- Bald 12-25 23:19 gave img/gear slot/ (9 Gemini JPEGs, real JPEG, RGB, no alpha, 2048x2048 and one 2496x1664): helmet, goggles,
  gas mask, chest rig, glove, scarf, backpack, pistol, rifle. No plate vest (BODY ARMOR), knife (MELEE) or figure: those keep the
  old gear_ico_armor / gear_ico_melee / gear_wanderer. His files are only read.
- tools/ovum/look/gearicons.py makes art/gear_ico_<name>.png: alpha = luminance (black point 10, white point = the picture's 99.7th
  percentile), RGB white, cropped, LANCZOS so the longer side is 88 % of 128x128 (rifle 384x128), centred. The source lines are only
  about 0.3 px at that size, so the luminance is grey-dilated first to reach about 2.2 px lines on the canvas (the old pictograms
  have about 4). The dark fill of the drawings stays as a faint ~25 % alpha body.
- gear_A.py SLOTS: RIG 'rig', GLOVES 'gloves', NECK 'neck' (were armor / tools / head). gear_ico_tools.png is now unused (kept).
- 0.49b (12-25 23:28, Bald's two later pictures, copies in HSF_dev_attic/incoming/ovum-gear49-src/): plate vest -> gear_ico_armor
  (same method; its lines are only 100 - 143, the per-picture white point lifts them to full), standing man -> gear_wanderer: alpha
  from the flat grey, RGB the old figure's grey (198,196,193), as high as the old one (y 7..975), 1 / 0.951 wider on the canvas
  because the look draws 680x1000 at 368x569, legs centred at x 340 like the old figure. Only MELEE keeps old art (no knife yet).
- 0.49c (12-26 00:11, Bald's knife picture, copy in ovum-gear49-src/): gear_ico_melee 384x128 by gearicons.py with 4.8 px lines
  (the look draws it at 96 x 32 units, 0.375 of the file; the others at about 0.82, so 2.2 px would be under 1 px on screen).
  All 12 GEAR pictures are now Bald's.

## O.V.U.M. 0.49c: look parts called in turn, not nested (2026-12-27, not run in game)
- Bald 12-27 22:22: SKILLS "the page could not be built". FORESKIN.log: "ovum: the SKILLS look did not build its tiles (no Sv/Q6) - see
  nvse.log"; nvse.log: "Error in script 00000000 in mod Unknown or deleted script" / "Max nest depth 30 exceeded in function call."
  Logs kept in HSF_dev_attic/incoming/ovum-skills-fail-20261227/.
- Cause: every look part called the next from inside itself; SKILLS has 38 parts (SkLook .. SkLook37) since 0.47 and xNVSE stops
  at 30 nested calls. The same fix was on chat/ovum-review (765f88f, 12-24) but never came over to this branch.
- Fix (coordinator patch ovum49c-nest, = the looklib / gekplay part of 765f88f): looklib.py gives the first part a While that
  calls part 1 .. n-1 one after the other (CompileScript ("OVUM\<prefix>" + $i + ".gek")), the parts lose their tail call;
  gekplay.py refuses more than 24 nested calls. make.py: 86 *Look*.gek changed (the last part of each page stays as it was);
  the Sv_Construct / InjectUIComponent / SetUI lines of all 7 pages are the same and in the same order as before.
- Boot.gek still prints "O.V.U.M. 0.22" in its banner (hard-coded); addon.ini Version is not read by anything.

## O.V.U.M. 0.53: HEALTH figure like EFT's X-ray (2026-12-28, preview only, not run in game)
- Bald 21:27 with three EFT shots: fine is very dark, a hurt limb is red neon lines with a halo and see-through flesh
  (not a filled colour). Coordinator's neon.patch: healthfig.py makes hurt_<part>.dds too, HlBuild puts them into P1,
  health_A.py NEON with alpha from _heat (brighter the less is left), crippled = black bones. HANDOFF-0.53.txt.
- The GEAR page shows the riot silhouette too (0.52, df92177). Riot set (13 dds) in the repo, Skeleton not.
- The old EFT figure renders pixel for pixel as before. The look grew to HlLook7.gek (8 parts).

## O.V.U.M. 0.52: HEALTH figure in three layers (2026-12-28, preview only, not run in game)
- Bald 12-28 (EFT's HEALTH): gear silhouette with the rifle (never tinted), bare body, bones; a hurt limb's body and bones
  change colour together. tools/ovum/look/healthfig.py cuts three same-size pictures into limb_<part>.dds (body 40 % + bones,
  512 x 1024) and gear.dds (1024 x 1024, white DXT5, strength in the alpha).
- HlBuild.gek looks in textures\FORESKIN\Addons\OVUM\figure\<HealthFigure>\ first, then the EFT skin and B.O.N.E.R. as before.
  With gear.dds there: tile Gear gets it, H _gear 1, Fl none.dds. health_A.py: Gear tile, P0 alpha 66 instead of 190 when _gear.
- Bald's Skeleton set is kept OUT of the repo and of releases until he decides (it follows EFT's own figure closely):
  .git/info/exclude, copy in HSF_dev_attic/incoming/ovum-health52/. (The Riot set went in later, see below.)
- preview.py: snapshot line _figure=<name>. The old EFT figure renders pixel for pixel as before (checked against HEAD).
- Bald 12-28 21:19 "use riot one, and other old two": Riot set = 01_Gear_Riot (Ranger coat, helmet, M16) + the same body and bones.
  healthfig.py boxes 5 px higher (the helmet touched the top); Skeleton cut again with them.
- Bald 12-28 21:23 "riot 放進 repo" (the pose is anyone's, no game asset used): the Riot set is in the repo (figure\Riot\).
  The Skeleton set stays out (.git/info/exclude). addon.ini default is now HealthFigure=Riot. Installed 12-28 21:24 (0.51 + 0.52).
- Cutting tool and look change by the coordinator chat (patch health52.patch); addon.ini comment applied by hand.

## O.V.U.M. 0.51: chat/ovum-review merged into chat/ovum-0.16 (2026-12-27, not run in game)
- Merge of the review branch (0.48 review: GEAR by base + condition + mods, OVUM:Hotkey, Halt / Shut / PbKey / PbOk / Follow /
  WpOut, world map in buildings, NarrowScreens, [Palette] lines gone) on top of 0.50 (sounds 0.48, icons 0.49, SKILLS 0.49c, lint 0.50).
- Conflicts kept both sides: our sound calls and SoundVolume / HoverSound, review's Snapshot; our GetName lines with review's
  "<no name>" checks and "+" for modded items; GearDo: review's DropMeAlt, then Snd 6, refused hotkey Snd 7.
- Shut.gek (load with the panel open) sets _snv to -1 first: no zip sound at load, Boot.gek reads SoundVolume again later.
- Upper.gek (review) had a Return inside its While (one loop stack for all scripts): replaced by a flag.
- [Palette] gone from addon.ini: only GearBuild2 read 7 Ovum* keys and its defaults equal the old values - no colour change.
- HEALTH effects: FORESKIN 1.4.3+ runs DxEffects only while _HSF+UseFx is set; HlFxIc (every 30 frames from HlFill) calls
  FORESKIN\Need.gek "FxCount" "-", which sets it (Need.gek: "|Fx" at 0). Checked against FORESKIN 1.4.5 dev.
- OVUM.dll rebuilt from the merged ovum.cpp, version string 0.51. Every "OVUM:<event>" the scripts send exists in the DLL.
- make.py run again after the merge: 7 SkLook parts take _ok / _shw from the merged skills_A.py.

## O.V.U.M. 0.50: no "%n" left, no game text beside a number in a format, Ar_List of 31 (2026-12-27, not run in game)
- main's gek_lint (12-26) found 40 lines in OVUM + OVUMPROBE (see main's NOTES 2026-12-25 "a % in a name can take the game down").
- A name alone: `Let s := GetName r` (14 files, 19 lines). A name inside a text: `"..." + (GetName r) + (Sv_Construct "...%g" n)`
  (GearDsc, GearSlots x3, Open). Log lines with a name: the line is built in a new String_Var sHSFOvLn the same way and written with
  "%z" alone (GearDo, GearI3d, GearInf, GearIsp, GearMn, TkClick; OVUMPROBE Eff, Perks, Radio, Worn).
- OvSnap x6 / MpSnap: the game text joined with + instead of "%z" beside "%g". GearSlots' worn log line: the list of names (sHSFOvLg)
  had been put beside four "%g" - joined with + too (only found once the names came by GetName: the lint follows GetName, not "%n").
- GearSnT.gek: the 31 trait names by Sv_Split of one string, as chat/ovum-review has it (Ar_List kept the first 20).
- chat/ovum-review had none of the "%n" repairs; only the GearSnT one is taken from it.

## O.V.U.M. 0.48: the whole-codebase review of 2026-12-23 worked in (simulator and compiler only, not played)
Findings O1..O6 with proof: project file code-review/all-findings.md. What a later change needs to know:
- **Inventory references live one frame** (JIP `GetAllItemRefs`, `GetEquippedItemRef`, `GetHotkeyItemRef`): GearList keeps
  base + condition + mods of every tile in *OVUMIt / *OVUMHp / *OVUMMf and GearStk.gek {base} finds the reference again
  when something is done. xNVSE `EquipMe` / `UnequipMe` run at the end of the frame, `DropMeAlt` at once.
- GEAR shows one tile per base + condition + mods (two worn rifles of different condition are two tiles) and EQUIP /
  DROP / INSPECT / the hotkey act on that copy. The selection follows the copy, not the place in the grid.
- **Hotkeys go through OVUM.dll (event OVUM:Hotkey), not xNVSE's SetHotkeyItem**: on a stack without extra data that one adds
  a block that raises the count (a free knife). In: P/G _hkk key 1..8, the reference is thisObj. Out: P/G _hkr 1 done.
  Key 2 is the game's ammo key: never written.
- World map in a building: TES (0x011DEA10) +0x88 current world, the player at lastExteriorDoor (player +0x604), as JIP's
  minimap; targets behind doors: the first teleport link (16 bytes, door +0) whose door is on this map. g_lastRoot is only
  the fallback and is cleared at load / new game / main menu. Map/_wnew 1 = another world: zoom 1.
- RootDims says no without map data (+0x80) or without a picture: "NO WORLD MAP HERE", never the last world's picture.
- Fast travel asks the call target at 0x00798026 (Stewie's Tweaks may replace it), else 0x0093D660.
- Glass: our own D3D default-pool surfaces (GlRaw) go at close and before a device Reset (vtable 16, hooked at the first
  open, chained with FORESKIN.dll's). After a reset with the panel open it is plain until the next open.
- Local map pictures: LocalFree puts the world map tile's texture into Lt0..Lt24, else the tiles kept 25 pictures alive.
- S.P.E.C.I.A.L. / skill cards: at 10 the shown number may be cut, so what is missing to the sum of the parts is no penalty.
- FORESKIN 1.4.3 reads the effects only on demand: HlFxIc.gek asks (`FORESKIN\Need.gek "FxCount" "-"`), else its icons go empty.
- Snapshot=1 (dev) is read once in Boot.gek into OVUM/_snap; Tick reads the six hotkeys without building a path and runs
  the loop only when Hk/_pm (all six in one number) changed.
- Two traits tell scripts apart "same thing again": S/_psd (perk pane), Map/_wnew.

## SKILLS page without its last tiles: calls nested too deep (2026-12-24)
- Game run 21:45: `ovum: the SKILLS look did not build its tiles (no Sv/Q6)`, ConsoleOut.txt `Max nest depth 30 exceeded in function call`. The look's
  parts called each other (SkLook.gek called SkLook1.gek, that one SkLook2.gek ...): 38 parts since 0.47, xNVSE stops at 30.
- looklib.py now lets the first part call the others one after the other, for every page. gekplay.py refuses calls more than 24 deep.
- skills_A.py has `_ok` / `_shw` on Q0 - Q6 now: 0.48 had put them into the generated files only.
- Checked with check.py and gekplay (old files refused, new ones build all 38 parts). Not run in the game.

## O.V.U.M. 0.54: TASKS quest mini map, MAP header figures (2026-12-29, not run in game)
- Bald 12-29 01:29 Taipei, card option "A": TASKS gets a stylized quest mini map instead of the road photo, MAP's header
  three figures instead of the compass picture. Look: coordinator's ovum54-look.patch (tasks_A / map_A / check / preview,
  make_tm.py). HANDOFF-0.54.txt has the tile contract.
- OVUM:TaskMap (TkSel.gek, OVUM traits _tkh _tkl = quest id halves, _tks 1 = done / failed). Quest objectives from
  TESQuest +0x4C (BGSQuestObjective vtable 0x01047088, status +0x20 & 3 == 1), targets +0x14, each target's conditions
  (+0x04) by ConditionList::Evaluate 0x00680C60 on the target ref (JIP GetObjectiveTargets does the same). A target in
  a building: our own door search (cell refs +0xAC, DOOR + ExtraTeleport, 3 buildings deep), the engine's teleport links
  only as fallback (they are filled for the tracked quest). Positions through MapFrac / MapUnfrac into the root world.
- Clip windows (fnv_decomp tile.cpp 0x00a0... Tile set): width / height of an IMAGE re-clips, of a RECT clip window
  nothing; the scissor of a child is taken when its clips value changes (flag 0x100) and reads the window's current
  x / y / width / height then. So a window whose height is a formula is fine IF its children are re-clipped after it
  changed: OVUM.dll flips clips 1 <-> 2 on everything under Tw after each fill.
- Text: tiletext CalculateNode lays a text out at its UpdateTile (a frame later), so _nl comes from
  FontManager::GetStringDimensions 0x00A1B020 (thiscall: out NiVector3 = width, height, LINES; string, font, wrap,
  start) with wrap x 100 / zoom (preview.py's rule). Logged once: "taskmap: name [...] -> w x h, n lines".
- MAP header: OVUM:Map writes Map _ka (markers with a name), _kf (shown on the map), _kv (can travel) for the world the
  player is in, MpHead.gek the strings, the time and the date (Zeller; the game names no weekday, 19 Oct 2281 = WED).
- Checks: check.py, gek_lint (ovum 0 problems), inject_pad, gekplay dry run of MpHead (4 dates = Python's weekday) and
  MpGo, tv_test.cpp on synthetic and esm cases (see the 0.54 report).
- 0.54b: Tf / Tf0 edge fade on the world's west edge; TvKeep (18 units) for Tq1..7; Mouse.gek logs the controls
  taken back once at closing (frames, most at once) instead of every frame (12-29 00:23 run: 3653 lines, 9 controls
  re-enabled every frame by another mod - which one is not found yet; no plain-text script in the mods folder does it).
- The world map pictures in Bald's profile: textures\interface\worldmap\wasteland_nv_1024_no_map.dds and
  wasteland_2048_no_map.dds are in three BSAs - stock Fallout - Textures2 (1024 / 2048, relief), TTW's Fallout -
  Textures2 (2048 / 1024), and Nuclear Sunset Optimization Patch 10 "NS J UI T 00.bsa" (4096 x 4096 DXT, clean, with
  a .override file) - the last one is what the game shows (Bald's 00:28 shot: plain ground, roads).

## O.V.U.M. 0.55: the stale TASKS mini map, the arrow, the tab seam (2026-12-29, built, not run in game)
- Bald 20:21 (first 0.54 run): Wasteland Survival Guide showed "1.2 KM WEST", the map of "Was There A Call For Me?".
  OVUM_dll.log: one taskmap drawing at 20:19:31, none after although _lg was 1. Cause: Child(Child(ov, "P"), "K") =
  GetChildByName, depth-first over the whole tree; GEAR / HEALTH / OVERALL have texts named K. Once those were built the
  lookup found one of them, Kid(k, "Tw") was null and the event returned silently. Every page lookup in OVUM.dll now
  goes by direct children (Page(name) = OVUM/P/name); tools/ovum/look/tk_test.cpp reproduces the trap.
- Trait ids (fnv_decomp tile.cpp 2435 / 2458, tile_ob1_variant.cpp 1428, 4841): 0xFAE = clips (a change sets flag 0x100
  and is copied to the children; Tile_ReClipChildren gives a clipped child's shapes the window's scissor), 0xFFA =
  rotateangle, 0xFFB / 0xFFC = rotateaxisx / y (a change sets flag 1; the image's shapes are turned about (axisx,
  -axisy) in its own units; Tile_ApplyRotationOnChildren hands the angle and the pivot down). The 12-19 note
  "rotateangle (0xfae)" is wrong. The map menu turns the player arrow with 4090 = -heading - c - (interior ? the cell's
  north rotation : 0), TESObjectCELL::GetNorthRotation 0x00555AD0 (ExtraNorthRotation 0x43, interiors only).
- The engine's own numbers of 20:19:31 come out exactly in tv_test when the tower 0602A400 is left out (the one
  "condition false" of the log): the view maths and the target list were right, only the lookup was wrong.

### 0.55, second part (coordinator 12-29): MAP's targets, the frame on every side, the header in the snapshot
- MAP and TASKS now take the same targets: QuestTargets() (open shown objectives, conditions 0x00680C60) of the
  tracked quest (player +0x6B8) / the picked quest. Player +0x6C4's teleport links are the way FROM THE PLAYER: the
  first link on the root map is the player's own way out (all towers at Megaton's gate from inside Megaton);
  TargetOnMap now takes the last one. Map Qt0..Qt8 (9): own marker + TASKS' eight.
- The world map pictures' frame line lies exactly on the world's edge (0.1015625 / 0.8984375 of the picture): a fade
  centred there leaves it half visible (0.55 render); the fades now end 10 units past the edge (0.98 dark on it).
- Bald's 0.54 map_snapshot.ini had no header figures only because MpSnap.gek did not write them; MpHead.gek precompiled
  and runs (nvse.log 12-29 20:25 run).

## O.V.U.M. 0.56: corner marks around the effect icons, fifty level badges (2026-12-29, built, not run in game)
- Bald 12-29: frame "B" (corner marks like the map's) and badge "C" (sleeve stripes, no plate), one picture per level,
  a new rank every 10 levels (make_badge.py, from the coordinator: textures\...\OVUM\level\1..50.dds, 128 x 128
  uncompressed; fx_corners, fx_gear_0/1, fx_perk_0/1).
- HEALTH Ic 16,10 32 x 32, new Fr (fx_corners tinted with the row's kind colour). HlFxIc.gek: when the picture comes
  out as FORESKIN's Effects\buff.dds / debuff.dds (own rule or the *HSFFx AuxVar) and _cat is 5 (GEAR: enchantment form
  0x13 or archetype flag 6) or 6 (ABILITY: spell type 4), fx_gear_N / fx_perk_N (N 0 when _k0 is 1); a missing file
  keeps the old picture. Bald's 0.55 snapshot: 15 effects, 9 green arrows (7 abilities, 2 gear) all get one, 0 stay.
- LvBadge.gek { path, level }: level\<n>.dds, n whole and held 1 .. 50, set only on change. OvFill (Le), SkFill
  (XLBadge = level, XNBadge = level + 1; at iMaxCharacterLevel XN says MAX and keeps the level's own badge).
- Snapshots: OvSnap Le, SkSnap XLBadge / XNBadge, SnapT the Fr of a row. TkSnap writes no mini map values (Tw / Ty).
- emb_level.dds is no longer named by a look; tools/ovum/make_tex.py still draws it, so it stays in the repo.

## O.V.U.M. 0.57: DATA (NOTES / CHALLENGES / RADIO), OVERALL RECORDS / REPUTATION (2026-12-30, built, not run in game)
- Bald 12-29 "we got 5 page missing". Page 6 DATA (P/D, tab T6 place 6), sub-tabs NOTES CHALLENGES RADIO; OVERALL
  sub-tabs 3 RECORDS (P/O/Rc) 4 REPUTATION (P/O/Rp). Looks from the coordinator (data_A notes_A challenges_A radio_A
  records_A reputation_A); DtBuild.gek builds the rail, SubBuild.gek { view } a view the first time it shows.
- All lists, picks and moves are in OVUM.dll: one event OVUM:Data (editor/ovum/datapages.h; contract at its top, _dop
  1 hit / 2 click / 3 frame / 4 show). Scripts: DtHit DtClick DtCtl DtShow (+ DtXs, compiled only with JohnnyGuitar).
  Tick.gek: tab places Ar_List + 6, loops < 7, DtHit for tab 6 and for OVERALL _sub >= 3 after OvHit, DtCtl every frame
  there, click 30..99 -> DtClick before the GEAR / MAP branches, 99 out of the hover tick; a hover change off 30..99
  calls DtHit with -9999 so the plugin puts the view's light out. OvHit / OvHov / OvClick / OvMisc: five sub-tabs
  (20..24), OvMisc calls DtShow { 3 / 4 } instead of OvMs. Build.gek probes P/T6. Boot precompiles the Dt scripts.
- Hit codes 30..99, not 2000+: GearHov treats >= 1000 as grid items and >= 500 goes to MpClick on any page; 30..99
  fell through every branch (plumbing research of 12-29).
- Engine (research notes of 12-29, fnv_decomp, byte-matched): player notes list +0x5E4 (newest first); BGSNote name
  +0x4C, type +0x7C (0 sound 1 text 2 image 3 voice), read +0x7D, data +0x6C, owner quests +0x74; text
  0x00482E90(desc, note, 'MANT') = a shared buffer (copied at once); SetRead 0x005E9300; tapes: topic +0x2C qdi list,
  0x00619F20 / 0x0061E780 / 0x0061CAD0. Challenges DataHandler +0x98 (name +0x1C, icon +0x3C, type +0x54, threshold
  +0x58, flags u16 +0x5C, progress +0x6C, flags +0x70; the stock list rule 0x0079B600 / 0x0079B720); description
  0x00482E90(c+0x24, 0, 'DESC') is a file read -> cached per challenge. Reputation DataHandler +0x90 (max +0x40, fame
  +0x44, infamy +0x48, picture +0x28), title 0x00616710, rank 0x00616950. Misc stats 0x011C6D50[43], value 0x005A3370.
  Karma AV 23 through the actor value owner's vtable slot 3 (NOT PROVEN by a call site), band 0x0047E040, title
  0x0047E0E0. Radio: found list 0x011DD59C, FindRadioStations 0x004FF1A0 (free 0x00470470), not-Pip-Boy 0x004FEE60,
  name 0x0055D520, state *0x011DD42C (+0 ref, +0x14 signal), on 0x011DD434, SetRadioEnabled 0x008324E0,
  TunePipboyToStation 0x00832240 (never a null ref). FileFinder::Exist 0x00456A20("Data\Textures\...") 0 / 1 / 2.
- NOTES text: three text tiles of at most 10,000 letters (one tile's glyphs must stay under the engine's 16-bit index
  limit, plumbing 5), each cut at the last line break in its last quarter, else a space, else hard (NtSplit).
  PLAY is off (Bp _on 0) in 0.57 - see 0.58 below (the stock pick does run the result scripts).
- Extra misc stats are JohnnyGuitar's (GetExtraMiscStat "name"; plugin name for IsPluginInstalled is
  "JohnnyGuitarNVSE", nvse.log), not ShowOff's, and there is no command that lists them: DtXs.gek asks for the nine
  names this load order's mods declare (TTW, AutumnLeaves, SMAC, wGames).
- tools/ovum/look/dt_test.cpp runs datapages.h itself outside the game: g++ -m32 -no-pie; it maps 0x00400000..
  0x01300000 and puts a jump to a stand-in at every engine call, fakes the globals, builds the tiles from look_*.xml.
  111 checks (lists of 2714 notes, the 24,944-letter note, empty lists, names with &, filters, pages, wheel, bars, the
  radio's tune sequence, mod counters, reputation). Fixed while writing it (the test now covers both): DtShow left the old hover lit; the note
  split could leave a tiny part when a line break lay just after the part's start.
- Old pages: rendered from the 0.56 tree and from 0.57 (preview --page all): GEAR HEALTH SKILLS TASKS MAP differ only
  in the tab strip (DATA), OVERALL in the strip and its two new sub-tabs.
- 0.57b (coordinator 12-30, before the install): every engine address / offset of datapages.h checked again against the
  decomp (scratchpad res57/audit57.md): 21 functions, 7 globals, 26 offsets, all proven by a body or a stock call site
  (karma's vtable slot 3 too: StatsMenu 0x007DFE40, statsmenu.cpp:1071-1072, ActorValueOwner's 4th virtual). Still the
  karma number now comes from the script (DtShow.gek PlayerRef.GetAV Karma -> Rc _karma, as OVERALL's KARMA): no call
  into the actor from the plugin. The band stays the stock TESActorBaseData_GetAlignmentForKarma 0x0047E040 (game
  settings' limits). IsRadioStationTalkingActivator 0x004FEE60 takes one argument (declared so now).
- 0.58 PLAY / STOP for holotapes (coordinator 12-30). The stock notes page (MapMenu::HandleSelection 0x00796FD0 case 24,
  mapmenu.cpp:700-781) on a pick of a sound (type 0) / voice (type 3) note: RefreshMapData 0x00798AD0 if a tape plays
  (the stock stop: sound off, click "UIPipBoyHolotapeStop", ducking off), +0x90 = the note, SetSoundNotePlayed if new;
  type 0: GetSoundHandleByFormID(sound id, 0x101) into m_kSoundList +0x98; type 3: new Character(false) whose base is the
  note's speaker (ClearReferenceState), new Conversation(npc, player, topic), FirstItem, SelectDefaultResponseList, then
  per response: subtitle into +0xA8, TESTopicInfo::RunResultScript 0x0061F170(0 = begin, npc), voice file by path
  (0x105, volume 0.9), RunResultScript(1 = end), until NextResponse fails; both deleted; then "UIPipBoyHolotapeStart",
  BSAudio::EnableAudio (radio to 10 %), EnterDialogue. So the stock runs every line's result scripts AT THE PICK,
  before any sound (my dll_notes said otherwise: wrong). The MapMenu (*0x011DA368) lives hidden all game and its
  UpdateDialog runs every frame, so UpdateHolotapePlayback 0x0079A660 plays the queue with the Pip-Boy closed - the
  stock tape keeps playing after the Pip-Boy closes, and so does ours. A load / new game: ResetInterfaceState
  0x00706AE0 -> StopMapMenuSounds 0x00798BF0 (silent) but the ducking stays: ovum.cpp now calls NtTapeLoadStop on
  NVSE messages 2 / 6 / 14 (same stop + DeactivateMapDialogAudio 0x00AD8650 fastcall + DeactivateAudio 0x007624C0).
  O.V.U.M. 0.58 does the same calls on the same MapMenu (datapages.h NtPlay / NtStop); every address is a call target
  of the byte-matched HandleSelection (fnv_decomp build/units.json, mapmenu.cpp unit's symbols). PLAY shows only when
  the stock would play something (type 0 with a sound, type 3 with topic + speaker). Note: viewing a tape in O.V.U.M.
  0.57 marked it read without its scripts (the stock pick runs them): with 0.58 a tape's scripts run on PLAY.
  His load order (251 plugins): 202 voice notes, 4 sound notes; 33 voice notes' infos have result scripts (5 begin,
  29 end), 32 real (JacobstownAudioLog01's topic is GREETING), 3 have no info, 00ZionPillowNote has no speaker.
  dt_test: 134 checks (23 new: the exact call order of a pick, STOP, a second tape, the tape ending, a load).

## O.V.U.M. 0.59: GEAR's REPAIR, WEAPON MODS and DROP... windows (2026-12-30, built and tested off the game, not run in game)
Code: editor/ovum/bench.h (OVUM:Bench), scripts Bn*.gek, look tools/ovum/look/bench_A.py (tiles G/Rpr, G/Mdf, G/Qty,
keys Cd/Kr Cd/Km). Off-game test: tools/ovum/look/bench_test.h inside dt_test.cpp (216 checks; BENCH_DUMP=dir writes the
windows' tile values for preview.py --gear-state repair / mods --bench file.json).
- Stock repair (FNV 1.4.0.525 decomp): ComputeRepairAmount 0x00648090(int skill, float target%, float donor%, int*)
  cdecl -> percent, capped at 100. PopulateRepairMenu 0x007B6AA0 + FilterInventoryChanges 0x004D4BD0 ->
  IsItemEquivalent 0x0047BB50(donor, target): same form, the target's repair list, Jury Rigging. A same-form donor needs
  ceil(pct) < 100 and its stack's first copy not modded (0x00418BA0) nor worn; other forms any condition. O.V.U.M. also
  leaves out worn and modded donors of other forms (safety). HandleRepairMenuAction 0x007B5B40 case 14: the repair,
  player RemoveItem (vtable +0x17C) (form, xl, 1, 0, 0, 0, 0, 0, 1, 0), sound UIRepairWeapon, IncrementMiscStat
  0x004D5C60(34 Items Repaired).
- JIP LN bEnableFO3Repair (patches_game.h 4072-4200, 5434): 0x7B5DAD gets E9 into jip_nvse.dll (DoRepairItemHook),
  hooks at 0x7818B2, 0x4D4C11, 0x7B58DB, 0x7B5CED; bytes 0x7818D3 = 0x77, 0x7B5D05 = 0x76. bench.h reads it from the
  running game: 0x7B5DAD == 0xE9 and the jump lands inside jip_nvse.dll (GetModuleHandleA + PE SizeOfImage).
  Limit = min(100, fRepairSkillBase*10 + (fRepairSkillMax - fRepairSkillBase)*10 * Repair/100) (Repair: 0x0066EF20 on
  player+0xA4, av 39). Amount = min(limit, (max(a,b) + fRepairMin + min(a,b)*fRepairScavengeMult +
  (fRepairMax - fRepairMin)*limit/100)*10), a, b = target / donor percent / 10 - JIP uses the limit for the skill term.
  Same-form donors only at or below the target's condition unless the target is modded. GMST values: fRepairMin
  0x11D0884, fRepairMax 0x11CFFA4, fRepairScavengeMult 0x11D074C, fRepairSkillBase 0x11D0FF4, fRepairSkillMax 0x11D0190.
  ApplyRepair 0x007B5D80 is not called: it reads DAT_011DA760 and JIP's statics that only the inventory menu sets
  (s_pcRepairSkill 0 -> health 0). The DLL does its steps itself: split one copy off (DuplicateExtraListForContainer
  0x00412380, SetCount 0x00419AD0), SetExtraHealth 0x00419970, stat 34, RemoveItem of the shown donor copy.
- Values on the card / window: GetStackRecordValue 0x004BD400 = ComputeItemValue 0x00647C00(value, pct) + each fitted
  IMOD's value (imod+0x80), to 0.1. The SELECTED card's VALUE already is this (GearCard.gek -> ShowOff's
  GetCalculatedItemValue on the GearStk copy); only without a copy found it shows GetValue. Condition factors: weapon
  0x00646D00 (c > .75 ? 1 : 1 - (.75 - c)*.67), armour 0x00646D40 (c > .5 ? 1 : 1 - (.5 - c)). Armour DT 0x004BE180,
  AR 0x004BE060; weapon damage 0x006450F0.
- Weapon mods (WEAP +0x180 effect[3], +0x18C value A[3], +0x1AC value B[3], +0x350 IMOD[3]; getter 0x004BCF60
  GetModdedWeaponValue(eff, 0 A / 1 B)): 1 damage +A, 2 clip +(byte)A, 3 spread: min spread and spread both -A
  (clamped 0), 4 weight -A, 5 regen per shot (A unused), 6 regen seconds A + regenRate, 7 equip speed (not found),
  8 fire rate animAttackMult + A, 9 projectile speed xA (player only), 10 health +A, 11 silence (switch), 12 split beam
  projectiles +A and spread xB, 13 VATS +(byte)A, 14 scope (switch, no FOV), 15 (not found). 5 / 7 / 15 show the mod's
  own description, no number.
- Stock fit, ItemModItem 0x00783AF0: split one copy, SetWeaponModSlot 0x0042E380(1 / 2 / 4) (block 0x8D byte +0xC),
  effect 10: SetExtraHealth(GetHealth() + A) (stock bug: a copy with no health block gets -1 + A; bench.h uses the full
  health then), IncrementMiscStat(33), RemoveItem of the mod, sound "UIItemGunsSmallUp". The stock menu unequips a worn
  weapon at open and equips it at close (0x0088C790 / 0x0088C650): BnMod.gek takes it off and on again after the fit.
  The stock merges into an identical modded stack; bench.h does not (as JIP's commands) - two equal cells may show.
- Repair kits: left out. The DMT kit script works on the equipped weapon only (SetWeaponHealthPerc); our window cannot
  run it on another copy its own way.
- Stock DROP (InventoryMenu::Select 0x00780140 case 7): asks for an amount when the stack count > iInventoryAskQuantityAt
  (0x011D2418, default 5 - not in Bald's INIs, so 5); CreateQuantityMenu 0x007ABA00(max, DropInventoryItem, 0x7FFFFFFF)
  starts at the max. DropInventoryItem 0x00780C50 -> player vtable 0xF3 Actor_DropObject 0x008929A0 -> RemoveItem
  +0x17C with drop = 1 and the stack's own extra list (NULL when the stack has fewer than asked) -> one placed reference
  with the count (PlaceObject in InventoryChanges::RemoveItem 0x004C37D0), extra data copied, owner kept. Blocks: quest
  item (sDropQuestItemWarning), worn in an action, in the air, can't-unequip, no room.
  O.V.U.M. DROP... (Bald 12-30 asked for it): offered at 2 or more (not stock's 6), starts at the max like the stock;
  bench.h Qty _op 6 = RemoveItem(form, xl, n, keepOwner 1, drop 1, 0, 0, 0, 1, 0) per stack (one pile per stack; JIP's
  DropMeAlt drops weapons / armour one by one). BnDrop.gek: the selected copy first, then the lowest condition; never a
  worn weapon / armour copy; ammo in use counts (the stock drops it too).
- 0.59 fix: GearStk.gek falls back to another copy (other condition / mods, or the worn one) when the picked grid copy is
  gone (stale page). GearDo.gek's DROP and BnOpen.gek now refuse that instead of acting on the wrong copy.

### 0.59 polish (2026-12-30, same day, still off the game)
- DROP... window: every word centred in its box by O.V.U.M.'s text rule (y = centre - 0.05 x zoom); title "DROP  <NAME>"
  (over 20 letters cut to 18 + ".."), the OK button reads DROP. Qty / Rpr / Mdf grounds fully opaque (the page's words
  shone through at 252/255).
- Mod names drop the leading words they share with the weapon's name, wherever those stand in it ("10mm Pistol Laser
  Sight" on a "Silenced 10mm Pistol" -> "Laser Sight"); one word always stays.
- FIRE RATE: an automatic weapon (DNAM flags1 0x02, WEAP +0x100) shows Fire Rate (+0x134); every other one Attack
  Shots/Sec (+0x14C) - a semi-auto's Fire Rate field is 1.0 in the ESMs (Hunting Shotgun 1.67, Silenced 10mm Pistol 2.5,
  10mm Pistol 2.75). A fire-rate mod scales by (animAttackMult + A) / animAttackMult - not proven in game.
- The kind line is GearIsp.gek's words letter for letter ("Weapons > Rifles"): the engine has no shotgun class, a
  Hunting Shotgun is weapon type 5 in INSPECT too.
- Safety: the part / mod leaves the inventory last and only when the copy really holds the new health (within 0.5 hp,
  count 1, still in the entry) or the mod flag; else "bench: repair refused ..." / "bench: fit refused - the flag ...
  did not stick" and nothing is taken. The count of the part / mod / dropped item is compared before and after and a
  mismatch is logged. After a repair or fit the inventory is marked for the save the way OVUM:Hotkey does
  (0x0084A690, flag 0x20). DROP uses the same RemoveItem arguments as JIP's DropMeAlt (item, xData, n, keep owner,
  drop 1, ...), stackables in one call as JIP does.
- dt_test: 226 checks (the health / flag "did not stick" cases, the save mark, real-record fixtures). Final renders
  (artifact ovum59/final-*.png) use the records of Bald's load order: WEAP DATA / DNAM from Vanilla SWEEP.esp, IMOD
  names / DESC from NS.esp / TTW, RepairNVHuntingShotgun = the Hunting Shotgun only, Bandage (Aid Addon.esp) weight 0.1.
- Pictures: BnRpr.gek / BnMod.gek take every picture (the item, each part row, each mod card) through Pic.gek +
  PicPut.gek, the card's and the grid's own pair: the S.P.E.R.M. render first (FORESKIN/SPERM/items.ini [Icon],
  shape across x down cells), the Pip-Boy picture as a square only without one. The first final renders drew the
  records' ICON paths - a preview fault only; preview_bench.py now does what Pic.gek does (pic_of / place).
- The SELECTED card's REPAIR / MODS keys (GearCard.gek 141-178): REPAIR _has 1 only for a weapon (40) / armour (24)
  copy whose record has health (_en 0 at full condition), MODS only for a weapon with a mod slot (_en 1 when an
  unfitted slot's mod is carried). Aid, ammo, misc: neither (the card says RIGHT CLICK MORE ACTIONS); armour: REPAIR
  only; a weapon without slots: REPAIR only. The preview had forced both on (a 0.58 snapshot has no keys); now
  preview_bench.card_keys() applies the same rule from the .json's 'card'.
- JIP's repair AMOUNT, read from jip_nvse.dll itself (his copy): the limit at 0x100108E0.. (Repair from 0x0093ACB0 on
  player+0xA4, av 0x27: min(100, fRepairSkillBase*10 + (fRepairSkillMax*10 - fRepairSkillBase*10) * Repair * 0.01),
  kept at 0x10076E50); the amount at 0x100109A0 (called from the hook back to 0x7B592A): xmm5 = 0.1, a = t * 0.1,
  b = d * 0.1, (max(a,b) + fRepairMin + min(a,b) * fRepairScavengeMult + (fRepairMax - fRepairMin) * limit * 0.01)
  * 0.1, at most limit * 0.01. So bEnableFO3Repair changes the amount as well as the limit: the skill term takes the
  limit (77.2 at Repair 62) instead of Repair (62). 53.4 % + 41 % at Repair 62: stock 69.75 % (+16), JIP 72.03 %
  (+19). Bald runs bEnableFO3Repair=1, so 72 % is what his game does; the first render (69.75) used the stock rule.
  dt_test checks both numbers (228 checks).

## O.V.U.M. 0.59.1: the DATA page took no hover or click - nine undeclared channels (2026-12-31)
- Bald, 0.59 in game: DATA page NOTES / ALL picked, the list empty, nothing reacts. FORESKIN.log had "DATA page built",
  "view Nt built in 37 ms" and OVUM_dll.log "event OVUM:Data register 1", but no "data: NOTES ..." line - NtFill logs
  that on every fill, so DataEvent never saw an op. nvse.log: every Dt*.gek precompiled.
- Cause: Dt*.gek talk to datapages.h through traits of the OVUM root (_dop _dview _dmx _dmy _dcode _dwh _dbt, answers
  _dhc _dsn) and Build.gek never declared them. xNVSE's SetUIFloat makes no trait the XML did not declare (see above,
  2026-12-01): every write was lost, DataEvent read _dop 0 and returned. So 0.57 - 0.59 never filled NOTES /
  CHALLENGES / RADIO / RECORDS / REPUTATION in the game. The same fault: RECORDS' _karma, _xjg, _xv0..8, _xl0..8 (P/O/Rc,
  DtShow.gek / DtXs.gek) - the karma would have shown 0 and the mod counters never.
- Why the off-game tests passed: dt_test's tile stand-in made a trait on every write (St_SetF), and gekplay's SetUIFloat
  made one too. Both now do what the game does for script writes.
- Fix: Build.gek declares the nine channels on the OVUM root; SubBuild.gek declares the RECORDS traits on Rc.
- The DLL side: OVUM.dll's SetF / SetS go through Tile::Set 0x00A012D0 / 0x00A01350, which DO make a missing trait
  (GetOrCreateTraitValue 0x00A01000; FORESKIN:MakeSlots relies on it). So a trait only the DLL writes needs no
  declaration; one a script writes, or the DLL reads and a script writes, does.
- New checks (all fail on 0.59, pass on 0.59.1):
  - tools/ovum/look/trait_check.py: builds the tree the scripts build (check.run_game), then every SetUIFloat /
    SetUIString / GetUIFloat / GetUIString of an underscore trait under OVUM in every OVUM .gek - paths built at run
    time too (string vars followed through Let := / +=, If branches joined; a number part matches any name) - must
    name a declared trait; every trait datapages.h / bench.h / ovum.cpp reads that a script sets must be declared
    (NameN bases: _xv -> _xv0..). Then it plays DtShow 0..4, DtHit, DtClick (a code and a sub-tab), DtCtl as written
    with a stand-in for OVUM:Data that reads the channels from the tree (only engine queries patched: GetAV Karma,
    IsPluginInstalled, IsKeyPressed; Snd.gek emptied). On 0.59: 71 missing, the stand-in reads _dop / _dview missing.
    It writes look_roots.txt (git-ignored): the traits the scripts declare on the tiles dt_test makes by hand.
    DLL reads nobody sets (_pvaf _pvazf) use their fallback; listed, not an error.
  - gekplay: SetUIFloat / SetUIString on an underscore trait no XML declared is lost (Player.lost); check.py fails on it.
  - dt_test: ScriptSetF for every write that stands for a script (Hit / Click / Frame / Show, _tab _mp _on _sub,
    RECORDS' _karma / _xjg / _xv / _xl, bench _op _ck _ai _ac _top _dd _dn) writes only a trait the tile has, else a
    FAIL; the hand-made tiles (OVUM, P, P/D, P/O, P/G, the five view roots) get their traits from look_roots.txt.
    With 0.59's Build.gek: thousands of FAILs on _dop / _dmx / ... and the notes wheel / drag / hover checks fail.
- Real data from Bald's save for these views: none - the DATA page never filled in game, so no "data:" counts exist.
  dt_test's fixtures stay synthetic (2714 notes, challenges, stations, reputations, records).

## O.V.U.M. 0.59.2: WEAPON MODS card text, REPAIR row names (2026-12-31)
- Bald, 0.59.1 in game (22:02): the Beretta 92FS (mil.esp's Service Pistol, renamed by Another Millenia's script -
  [Name Choices] iServicePistol=2; no plugin has the name) has "9mm Pistol Extended Magazines"; the name took two lines
  and its second lay over "Increases ammunition capacity.". The leading words are not in the weapon's name, so
  BnShortName kept them. Also an "N" / "ON" in the gaps between the cards: the look's 'No' text ("NO MODS ARE MADE FOR
  THIS WEAPON") showed when Mdf _sel was -1, which is also "nothing picked yet".
- Fix: OVUM.dll sets the card trait _nl (the name's lines, 2 when its width is over 0.9 x the wrap; at most two
  lines, then ".."); the look puts D at 40 + 18 x _nl. The words keep two lines (a two-line name ends at 66.5, the
  words 72.2 .. 98.9, the rule Er at 109.3 - Bender line 15.6 / 13.3 units at zoom 68 / 58). 'No' shows only when C0
  _has is 0. BnShortName also drops the leading words the mod shares with another mod of the weapon ("10mm Pistol
  Silencer" + "10mm Pistol Laser Sight" on the .22 Pistol -> "Silencer", "Laser Sight").
- REPAIR rows: the name now ends 8 units before the widest gain "+100%" (FitText with "..."); 162 weapon / armour
  names of his load order ran under the gain. REPAIR's big name Nm and Pa moved up 2 units (a two-line name ended 0.6
  into the bar's MAX label).
- tools/ovum/look/bench_fit.py: reads every active plugin of the MO2 profile (item_icons/loadorder.py), lays out every
  weapon's mod cards (227 weapons), every weapon / armour name in a REPAIR row and as the big name, every item in the
  DROP... title, with the game's Bender fonts and word wrap, by bench.h's own rules (ported). 0.59: 122 cards with a
  two-line name over the words, 162 row names under the gain, 57 big names into the bar. 0.59.2: all fit. Names that
  scripts give at run time (Another Millenia) are not in it.
- dt_test: BENCH_FONTS=file (bench_fit.py --fonts-out file) measures with the game's font advances (look fonts @B@ /
  @F@ read as 28 / 27); all 235 checks pass with both measures. Renders: artifact 822054e4 ovum59/fix-mods-card.png,
  fix-mods-none.png (Bald's Beretta 92FS state, none carried, none picked; the third card's "+0.5" is the fixture's
  value, not his record's).
- Effect units (coordinator 2026-12-31): all 13 effect types of the 227 weapons with mods in his load order checked
  against the decomp. Health (10) is points: GetModdedValue 0x004BCF00 = base health + A; ItemModMenu 0x00783AF0
  SetExtraHealth(GetHealth() + A). His Service Pistol: base 160, Custom Handgun Parts A 75 ("+50%" of the 150 value
  field is the IMOD's own wording) -> HIT POINTS +75, 160 -> 235, a copy at 100 gets 175 of 235, and REPAIR / the
  card's percent take 235 as the maximum - all as bench.h did; the "+0.5" of the first render was my fixture. The one
  line that showed no unit: fire rate (8) adds A to animAttackMult (0.5 .. 1.3 here, combatformulas 729), so "FIRE
  RATE +0.25" now reads "+25%" (A / animAttackMult; 1.3 + 0.25 -> +19%). The rest are what they say: 1 damage +A,
  2 rounds +A, 3 spread -A (spread units), 4 weight -A, 9 projectile speed xA (2.0), 12 beams +A spread xB, 13 VATS +A,
  11 / 14 switches; 5 / 7 / 16 show no line.

## O.V.U.M. 0.60: the game's Vault Boy pictures as F11 options (2027-01-01, built and tested off the game, not run in game)
- Bald 12-31 23:40 "add option for game's vault boy perk, stats icon". addon.ini [Options] (FORESKIN's F11 Options page,
  AddonBeg.gek -> Options.gek; the player's choice in Config\FORESKIN\User\Addon-OVUM.ini): OvumStatPictures and
  OvumPerkPictures, choice OVUM (default, as before) / VaultBoy. Option names are global to skin + addons: hence Ovum.
  VbOpt.gek (from Open.gek) reads the slots (HSFOpt _w<i> |name, _s<i> |value - the editor changes _s live) into OVUM
  _vbs / _vbp: a change shows at the next opening.
- Before 0.60: SKILLS cards = own paintings skp_<ab>, S.P.E.C.I.A.L. rows sp_<l>, perk rows no picture, perk detail Pd/Im
  = the game's own (GetTexturePath, white, the whole file), HEALTH ability rows fx_perk_0/1. PerkIcons OVUM keeps all
  of that; the detail stays the game's picture there too (the coordinator: nothing taken away).
- OVUM.dll vbicons.h, event OVUM:Icons (SkFill / SkPerks / SkPerk / HlFxIc dispatch it): stats = ActorValueInfo icon
  (array 0x011D61C8, TESIcon +0x2C, path +0x30; flags +0x44 confirm the layout), cards K via SkillFx's av->card table
  (av 32 + i), rows Q0..6 = av 5..11. Perk rows: SkPerks.gek writes GetTexturePath into P<i>/Ic, the DLL fits it and sets
  _ic (the name moves 17 -> 51). Detail: Im's file again into Pd/Vb (240 box). HEALTH: VbAb.gek once per opening maps
  each player perk's ability entries (JIP GetPerkEntryCount / GetNthPerkEntryType 1 / GetNthPerkEntryForm) to AuxVar
  *OVUMAb:<%i of the SPEL> = the perk's picture; HlFxIc writes it into E<i>/Vb for _cat 6 rows (_fid = the source, as %i).
- Missing file (FileFinder::Exist 0) = our own picture (_vb 0). Fitting: the drawing's visible part (alpha > 24) fills
  the square box _bx _by _bs on its longer side, in the middle; the picture keeps its shape. Visible parts: vbbox.h
  (tools/ovum/look/vb_boxes.py, 483 icons of Bald's profile that come from BSAs), a loose file is read and measured by
  the DLL (DDS DXT1/3/5/32-bit and TGA), else the middle box. FOUND: 201 of the game's 657 perk / stat icons are TGA
  files named .dds (RLE type 10, 32 bit, top-left) - the game reads either; B.A.N.K.'s preview loader (fnvdraw) cannot,
  so preview.py --vault-boy decodes them with PIL itself.
- Tint: the pictures are white; Vb / Ic take the page's PAPER (rows: STEEL / light like the name).
- vb_boxes.py also checks every perk / trait name of the load order (599) beside the row picture: all fit.
- Tests: dt_test vb_test.h (26 checks: the four DDS kinds, TGA RLE bottom-up, cut files, the table sorted, cards / Big
  Guns / a missing file / 7 rows / perk rows / detail / loose file / HEALTH / back to OVUM); VB_DDS=file:path compared 40
  random real icons with vb_boxes.py's measure (all within 0.003). Untested in game: the AVIF offsets, the F11 page
  showing the two options, VbAb's JIP perk entry reading, how the pictures sit with the letter key over the corner.
- 0.60 follow-up (coordinator 16:02): in Vault Boy mode the letter key (Key picture, Ab on the skill cards, Lt on the
  S.P.E.C.I.A.L. rows) hides (`_vb eq 0`; vb_look_test.py checks the 42 tiles read a real _vb). The magenta box of the
  perk detail in the OVUM-mode preview was the preview only: the snapshot holds Pd/Im = "S6S Perks\Callous.dds" (his
  perk replacer, the same path SkPerk.gek gets from GetTexturePath since 0.59.2), which the preview did not look up in the
  MO2 profile; preview.py now reads it (and the sample's stand-in becomes the perk's real ICON).

2027-01-01 O.V.U.M. 1.0.0 rc3 (OVUM.dll 0.62): the limb pick without Aid Addon never answered in the game (Bald, OVUM clean,
not Hardcore: a Stimpak on the picked left arm healed both arms; OVUM_dll.log "0 effect(s) aimed", no other line).
Cause (fnv_decomp): AddActiveEffect 0x00823210 asks GetStatusResult for the TEMPLATE effect, whose target the constructor
leaves 0 (activeeffect.cpp:330 "pTarget = 0"); the target (+0x24) is set only on effect->Copy() afterwards
(SetSkill((int)this) = +0x24 of the copy). LpAnswer compared +0x24 with PlayerCharacter+0x94 and returned -2 without a word,
so GetStatusResult said -1 = spread over every limb (RestoreHealthStimpak 0009FE63, archetype 34, av 16, 30 / 7 = +4 each).
Now: the caster (+0x28, set by the constructor) must be PlayerCharacter+0x88 or 0; every "left to the game" reason is logged
once per arming, every answer logged with the effect's MGEF. lp_test's stand-in gives the template target 0 as the engine.
Not proven: the caster the potion path (Actor::UseAlchemyItem, not in the decomp) gives - the log line says it.

# 2026-12-31 S.P.E.R.M. 1.5: item pictures at 168 px a cell (Bald: "high res")
- Cause of the blur: pictures had 84 px a cell (one grid cell at 1440p), but INSPECT shows the same file at up to 110 units
  = 165 px a cell (a 4 x 1 item 152), so it was blown up to about twice its size.
- batch.py PX 168; margins, drop shadow, crevice radius and cartridge grain follow GRID = PX / 84, so the look is the same.
  save_dds writes two DXT5 levels, 168 and 84 px a cell: the grid shows the 84 one as before (S.A.C.K. and B.A.N.K. both
  size the picture by the tile, not by the file). Partial mip chain as S.H.A.F.T.'s textures have.
- PICVER p5: every picture is drawn again once. File 5 x as large, drawing about 2 x as long.
- Test: tools/item_icons/test_picture_size.py. Not seen in the game yet.
- 2027-01-01 quality choice (Bald: "加畫質選項"): sperm.py asks for 84 / 168 / 336 px a cell before it draws (Enter = the last
  choice, kept in _sperm_cache.json '#quality'; not asked with --quality N or without a keyboard). batch.set_quality() in every
  worker; levels go down to 84 px a cell (1 / 2 / 3). The cache stamp gets '|q84' / '|q336', 168 has none, so pictures made
  by 1.5 before the choice stay. 336 uses 2 x 2 samples a pixel, and half the processes: a 7 x 4 picture takes 2.2 GB (168: 1.4).
  Tests: tools/sperm/test_quality.py, tools/item_icons/test_picture_size.py. 84 and 336 not seen in the game.
