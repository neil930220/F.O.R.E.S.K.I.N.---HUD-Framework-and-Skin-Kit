# O.V.U.M. looks - hand-off

O.V.U.M. is the EFT-style Pip-Boy replacement of the FORESKIN HUD framework (Fallout: New Vegas). This folder
holds the **look of its panel and of all its pages (OVERALL, GEAR, HEALTH, SKILLS, TASKS, MAP)**:
- `panel_A.py` - the frame every page sits in: the **frosted glass** behind the whole panel (the live game picture,
  blurred by OVUM.dll), the darkening, the plate (0.46: the whole screen, no header bar), the six page tabs, the two buttons.
- `overall_A.py` - the OVERALL page: the character view on the left (live 3D player, level, karma, name, XP) and
  the numbers on the right (sub-tabs, 14 number tiles, STATISTICS rows).
- `gear_A.py` - the GEAR page (inventory): worn slots, the selected item's card, AMMO / AID pouches, the item grid
  with category buttons, the stats, and the QUICK USE row in the footer.
- `health_A.py` - the HEALTH page: HP / AP, the body figure and its six limb rows, the Stimpak / Doctor's Bag
  buttons, NEEDS and ACTIVE EFFECTS.
- `skills_A.py` - the SKILLS page: level / XP bar, the sub-tabs SKILLS / PERKS / S.P.E.C.I.A.L. and their three
  views (13 skill cards, 14 with Big Guns (0.45), the perk list with its detail, 7 S.P.E.C.I.A.L. rows).
- `tasks_A.py` - the TASKS page: OPEN / COMPLETED sub-tabs, the quest list with pages, the picked quest with its
  objectives and the TRACK button.
- `map_A.py` - the MAP page: the world map window (map picture, markers, quest targets, the player), the marker card
  with its FAST TRAVEL button, the tracked quest, ZOOM + / ZOOM - / ON ME.

The looks are yours:
layout, sizes, colours, fonts, pictures, decoration. The game's scripts only fill values into named tiles (each
file's CONTRACT), so as long as those names exist, everything else may change.

## What you edit

| File | What |
|---|---|
| `panel_A.py` | the panel frame + glass (CONTRACT in its docstring and below) |
| `overall_A.py` | the OVERALL page: every tile of the page, written with a small Python API |
| `gear_A.py` | the GEAR page (CONTRACT in its docstring and below) |
| `health_A.py` | the HEALTH page (CONTRACT in its docstring and below) |
| `skills_A.py` | the SKILLS page (CONTRACT in its docstring and below) |
| `tasks_A.py` | the TASKS page (CONTRACT in its docstring and below) |
| `map_A.py` | the MAP page (CONTRACT in its docstring and below) |
| `data_A.py` | 0.57: the DATA page's rail with the sub-tabs NOTES / CHALLENGES / RADIO (CONTRACT in its docstring) |
| `notes_A.py` `challenges_A.py` `radio_A.py` | 0.57: DATA's three views, P/D/Nt Cg Rd, each built the first time it shows (CONTRACT in its docstring) |
| `records_A.py` `reputation_A.py` | 0.57: OVERALL's sub-tabs RECORDS / REPUTATION, P/O/Rc Rp (CONTRACT in its docstring) |
| `art/*.png` | pictures (RGBA PNG, up to 2048 x 2048). `art/<name>.png` becomes `textures\FORESKIN\Addons\OVUM\<name>.dds`; use it as `tex='FORESKIN\\Addons\\OVUM\\<name>.dds'`. The ones there now are today's pictures, repaint them freely. |

Do not edit the other files (tools, `game/`, `out/`). If a tool is in your way, say so in your hand-over
note: Claude changes tools, you change the look.

## The loop

```
python3 check.py        # makes the game scripts (all look files), then checks everything the game needs. 0 errors = safe
python3 preview.py      # out/render_overall.png - the whole O.V.U.M. panel, 2560 x 1440, like in game
python3 preview.py --watch                      # draws again on every save of a look file or art/
python3 preview.py --crop 100,150,800,1150 --zoom 2   # out/render_overall_crop.png
python3 preview.py --sub 1 --hover 2            # COMBAT sub-tab shown, mouse over SURVIVAL
python3 preview.py --page gear                  # out/render_gear.png - the GEAR page
python3 preview.py --page health                # out/render_health.png - the HEALTH page
python3 preview.py --page skills --sub 1        # out/render_skills.png - SKILLS, PERKS view (0 SKILLS, 2 S.P.E.C.I.A.L.)
python3 preview.py --page skills --sub 0 --bigguns 1   # 0.45: the 14th card Big Guns on (0 = off, default = the snapshot's)
python3 preview.py --page tasks                 # out/render_tasks.png - the TASKS page
python3 preview.py --page map                   # out/render_map.png - the MAP page
python3 preview.py --page all                   # every page
```

The preview plays the game's own build scripts and draws them with the game's bitmap fonts and textures.
Values come from `snapshot.ini` (written by the game), the player from `player_shot.png|tga` (saved by
the game); without them a sample and a grey stand-in are drawn. The glass shows `glass_shot.tga` (the game's
own blurred picture) if it is there, else the picture behind the panel blurred the way OVUM.dll does it.
GEAR / HEALTH / SKILLS / TASKS / MAP values come from `gear_snapshot.ini` / `health_snapshot.ini` /
`skills_snapshot.ini` / `tasks_snapshot.ini` / `map_snapshot.ini` (written by the game when the page shows), else a built-in sample
(SKILLS: the views the snapshot did not catch come from the sample). Places and sizes always stay yours: a snapshot from an older layout only brings
values (texts, bars, states), and the GEAR grid items keep their cells at your cell size. Item pictures are the game's own icons: where this folder does not have them
the preview draws a grey box with a cross in their place (in game the real icon is fitted into the same box).

## Page, units, layers

- HUD units: 960 = screen height (1.5 px per unit at 1440p). `x` / `y` are relative to the parent tile;
  top-level tiles are relative to the page = the panel's top left. **0.46 / 0.47: the panel is the whole screen,
  1706 x 960** (it was 1560 x 860 with a border and a title bar).
- Free area of a page: **y 42..900 over the full width**; the pages of look A use x 24..1682, y 52..888. Above is the
  tab strip (y 0..40), below the footer (y 900..960: key hint left, STOCK PIP-BOY / CLOSE right; GEAR's QUICK USE sits
  in its middle) - both from `panel_A.py`.
- Other screens: a wider screen (21:9) keeps the 1706 units in the middle; what should reach the screen's edges
  (strip, footer, plate, glass) takes `x=SX, w=SW` in `panel_A.py` (the panel's traits `_sx` / `_sw`, set when O.V.U.M.
  opens). A narrower screen (16:10 is 1536 units wide, 4:3 is 1280) cuts the pages' left and right ends - not solved.
- The page roots sit at **depth 12** in the panel: the panel's plates stay below 12, page tiles add to 12.
- Behind every page: what `panel_A.py` draws (today: glass, `Dim` alpha 66, plate `Pl` alpha 76, both the whole screen). A
  page plate with alpha below 255 lets the glass through - that is the EFT look.
- `depth` orders layers (children add to their parent's depth). Overlapping layers must be **0.1 or more
  apart** (or exactly equal), or the game draws them in either order.

## API (every look file)

```python
L = Look('overall')        # Look('panel') in panel_A.py
L.image(name, x, y, w, h, tex='FORESKIN\\white.dds', color=(r,g,b[,a]), depth=1, visible=None, **traits)
L.text(name, x, y, string=' ', font='F', justify=1, color=(r,g,b[,a]), zoom=100, depth=30, visible=None, wrap=None)
L.shadow_text(name, x, y, ...)   # plus a black copy '<name>s' 1.5 units down-right (alpha 170), one layer under
r = L.rect(name, x, y, depth=6, visible=None, **traits)   # a group; r.image / r.text / r.rect add children
t = L.repeat('C', 80, x, y, dx=0, dy=0, depth=6, visible=None, **traits)   # C0..C79, alike but x + i*dx, y + i*dy;
                                                         # add children to t once (the game builds them in a loop)
X('<copy src="parent()" trait="_fr"/><mul>240</mul>')    # a number worked out by the game (bethXML operators)
```

- `font`: `'F'` = the O.V.U.M. text font, `'B'` = its bold (both chosen at run time: Bender with the EFT
  skin's fonts, else game font 3), or a game font number 1-8.
- `justify`: 1 left (x = left edge), 2 centre, 4 right (x = right edge). `zoom`: 100 = the font as drawn.
- `color` multiplies the picture (white = as drawn). `FORESKIN\\white.dds` + a colour = a plain box.
- `visible`: None (always), 0 / 1, or the name of a trait of the **parent** (`'_act'` = shown while the
  parent's `_act` is 1).
- `**traits`: your own number traits, names starting with `_` (e.g. `_hw=210`).
- Tile names: a letter then letters / digits, unique among siblings (not case sensitive), and never a trait
  name (x, y, width, height, depth, string, ...).
- Operators inside `X(...)`: `copy` (src `parent()`, `me()`, `sibling(Name)` of a tile made *before* it,
  `screen()`), `add sub mul div min max eq neq gt gte lt lte and or not onlyif`.

## Panel CONTRACT (panel_A.py, check.py enforces it)

| Name | Kind | What |
|---|---|---|
| `Gl` | image | **the frosted glass**: OVUM.dll puts the live game picture into it every frame (taken before the HUD and menus are drawn, then blurred on the GPU). The game stretches it over the whole screen: give `0, 0, 0, 0` (plain numbers). Keep `tex='FORESKIN\white.dds'` and `visible='_glok'` (on once the DLL has a picture). `color` tints it (white = as is). Trait `_glr` = how frosted, whole number 1 (light) .. 6 (very). |
| `Dim` | image | whole screen like `Gl` (`0, 0, 0, 0`): its colour darkens what is under it (the glass too when its depth is above `Gl`'s); all that is left if there is no glass picture |
| `Pl` | image | (0.46) the plate, whole screen like `Gl` (`0, 0, 0, 0`, the game sets the place and size) |
| `T0`..`T5` | rect | page tabs at **fixed places** (the click areas do not move), 160 x 40 each, side by side with no gap (0.46), **y 0**: `T5` OVERALL x 0, `T0` GEAR x 160, `T1` HEALTH x 320, `T2` SKILLS x 480, `T4` MAP x 640, `T3` TASKS x 800. Traits `_act` (this page) and `_hov` (mouse over) set by scripts. Children are yours. |
| `B1` | rect | CLOSE button, **fixed** x 1522 y 912, click area 160 x 36, trait `_hov` |
| `B0` | rect | STOCK PIP-BOY button, **fixed** x 1270 y 912, click area 240 x 36, trait `_hov` |
| `N` | text | `<name>    LEVEL <n>` (0.46: hidden, the title bar is gone - keep the tile) |
| `C` | text | the text of a tab without a page of its own |
| `Hint` | text | the key hint line |

Not allowed as panel tile names: `O G H S K Map` (the pages' own tiles). Panel plates over the page area at
depth 12 or more cover every page (check.py warns).

## OVERALL CONTRACT (overall_A.py, check.py enforces it)

The scripts write into these, so keep their **names, kinds, children and traits**, all of them **top-level**
(directly on the page). Where they are, how big, which colour / font / zoom: yours.

| Name | Kind | The game puts in |
|---|---|---|
| `Pv` | image | the live 3D player picture. Keep `tex='FORESKIN\\white.dds'`, colour white, `visible='_pvon'`; plain number width / height - **its width : height is the render's aspect** (max 1024 px each way). The room behind the player is `art/backdrop.png`, drawn *inside* the picture. |
| `Pb` | image | hidden (`visible=0`); its colour = clear colour of the picture (only with PreviewBackdrop=0) |
| `Pt` | text | status line over the picture ("PLAYER PREVIEW", errors); empty while the picture shows |
| `BaV` `BaVs` | text | level (e.g. `24`) and its shadow copy (`shadow_text` makes both) |
| `Nm` `Nms` | text | the character's name (can be long: up to ~30 letters) |
| `Kt` `Kts` / `Kv` `Kvs` | text | karma title (`VERY GOOD` ... `VERY EVIL`) / karma value (`312`) |
| `Ke` | image | karma emblem: scripts swap the file to `FORESKIN\Addons\OVUM\karma_0..4.dds` (0 very evil .. 4 very good) - repaint `art/karma_0..4.png`, keep the names |
| `Xv` `Xvs` | text | XP (`9,450`) |
| `Xn` | text | `1,350 XP TO LEVEL 25` |
| `Xp` | rect | XP bar group, trait `_fr` 0..1 (scripts set it). Draw the fill with width `X('<copy src="parent()" trait="_fr"/><mul>W</mul>')` |
| `Mn0`..`Mn5` | rect | each with a text child `V`: the numbers Q / D / K / L / C / KARMA (the keys are yours) |
| `Ot0`..`Ot2` | rect | sub-tab buttons GENERAL / COMBAT / SURVIVAL: traits `_act` (shown), `_ina` (not shown), `_hov` (mouse over) set by scripts; `_hw` / `_hh` = the click area's width / height from the rect's x / y |
| `M0`..`M13` | rect | number tiles of the shown sub-tab: children `I` (image; scripts tint it per stat), `Ic` (icon letter), `V` (value, up to ~7 letters), `L` (label, up to ~18 letters) |
| `R0`..`R33` | rect | STATISTICS rows, 0-16 left column, 17-33 right: trait `_hd` (1 = section header row, set by scripts), `_kx` / `_kxh` (the key's x on a normal / header row); children `K` (key) and `V` (value, up to 44 letters) |

Anything else (plates, lines, frames, labels, pictures) you may add, move or remove.

## GEAR CONTRACT (gear_A.py, check.py enforces it)

The scripts fill and click these, so keep their **names, kinds, children and traits**. Where, how big, which colour /
font / zoom: yours. **Click areas**: every clickable tile is a **top-level** rect (only `Ab` sits inside `Cd`) with
plain-number `x` / `y` and `_hw` / `_hh` = the width / height of its click area from its x / y. The game reads them,
so the cursor follows your layout; keep each tile's drawing inside its box, and boxes must not overlap.

| Name | Kind | The game puts in |
|---|---|---|
| `S0`..`S6` | rect | worn slots HEADWEAR EYEWEAR MASK OUTFIT WEAPON SIDEARM MELEE: traits `_hov` `_sel` `_has` `_cw` (condition 0..1, -1 none); `_hw` `_hh` = click area = slot size (the item name is cut to `_hw`); `_ix _iy _iw _ih` = the box the item picture is fitted into; 0.47 optional `_nc` = how many letters of the item name fit (without it the old rule from `_hw`). Children `I` image (picture), `L` text (slot name), `N` text (item name), `Q` text (ammo on the weapon slot) |
| `S7`..`S10` | rect | (0.40) worn extras BACKPACK (biped 7) RIG (addon 17 / 18 / 19) GLOVES (3 / 4) NECK (necklace 8 / choker 15): the same traits and children as `S0`..`S6`; click = select, right click = unequip |
| `Ow` | rect | (0.40) OTHER WORN: every worn apparel no slot shows. Traits `_n` (items) `_top` (first shown, the wheel over it scrolls) `_rows` (rows shown, 1..12) `_ry` (first row's y in Ow) `_rh` (row height) `_hw` `_hh` (click / wheel area, `_hh` >= `_ry + _rows * _rh`) `_nc` (name letters). Children `Ct` text ("7" or "1-4 / 7") and `W0`..`W11` rects at y `_ry + i * _rh` (traits `_has _hov _sel _cw _ix _iy _iw _ih`, children `I` image, `N` text; keep `visible` = own `_has`). Show a "none" text with `visible` = Ow `_n` == 0 |
| `Dg` `Dm` `Dh` | rect | (0.41) drag and drop: `Dg` the ghost (traits `_on` `_gw` `_gh` = the picture box, the cursor at its middle; child `I` image), `Dm` dims the dragged slot / OTHER row (`_on` `_w` `_h`; `Gi/Dm` the same for a grid item inside the grid window, `x _ry _w _h _on`), `Dh` the slot under a dragged item (`_on` `_ok` 1 takes it / 0 does not, `_w` `_h`). Scripts set x / y; keep them top-level with a high depth |
| `Mn` | rect | (0.41, 0.41b = B.A.N.K.'s item menu) the right-click menu: traits `_on` `_n` (rows) `_rw` (row click width) `_rh` (row pitch) `_in` (rows' inset); rows `R0`..`R5` at y `_in + i * _rh` (traits `_has _hov _act _en` (0 = dim, not clickable), children `L` text EQUIP / UNEQUIP / USE / LOAD / DROP / INSPECT, `LH` the same text hovered, `Ic` image the row glyph). Scripts set its x / y at the cursor |
| `Isp` | rect | (0.41b) the INSPECT window, B.A.N.K.'s: traits `_on` `_w` (width = click area) `_h` (scripts set it) `_ds` (description shown), (0.41c) `_vp` `_vl` `_vr` `_vt` `_vb` `_vok` `_rfh` `_rfl` (the 3D model's camera cut, OVUM.dll OVUM:IspPort: declare them with plain numbers); children `N` `Pa` `Wg` `D` text, `I` image (picture, set inside 1, 40, 478 x 230), `DR` image, `Cls` rect (close X, trait `_hov`, 16 x 16), `Rows` rect with `K0`..`K15` (trait `_has`; `Ic` image, `L` `V` text; scripts place them). Dragged by its top 20 units |
| `Cd` | rect | card of the selected item: traits `_has` `_act` (has an action), `_ix _iy _iw _ih` picture box. Children `I` image, `Nm` (name), `Inf` (description, wraps), `Hk` (keys line), `V0`..`V3` (WEIGHT VALUE CONDITION COUNT values), `Ab` rect = action button (`_hov`, `_hw _hh` from Cd's x/y + Ab's x/y, child `L` text EQUIP / UNEQUIP / USE; `visible='_act'`) |
| `IvW` `IvP` | text | the weight / caps line, the page `1 / 4` |
| `Pv` `Nx` | rect | PREV / NEXT page buttons: `_hov`, `_hw _hh` |
| `F0`..`F5` | rect | category buttons ALL WPN APP AID AMMO MISC: `_hov` `_act`, `_hw _hh` |
| `Gi` | rect | the item grid: traits `_cs` (cell size) `_cols` `_rows` - the grid is `_cols` x `_rows` cells of `_cs` units from Gi's x / y (the inventory is packed into it; clicks use the same numbers). Children `C0`..`C<n>` (make them with `repeat`; at least `_cols` x (`_rows` + 1) of them so the rows can glide, at most 400 - today 13 x 15 = 195; the script counts them): item tiles, scripts set `x y _w _h` (size in units), `_r _g _b _a` (category colour), `_cv` (count shown), `_has`; `visible=X('<copy src="me()" trait="_has"/>')`; children `I` image, `K` text (short name), `N` text (count). `Sf` / `Hf` rect: selection / cursor frames, scripts set `x y _w _h _on` |
| `A0`..`A6` `D0`..`D6` `Q0`..`Q7` | rect | AMMO pouch, AID pouch, QUICK USE (hotkeys 1-8): `_has _hov _cv`, `_hw _hh` = the tile size (the picture fills it). Children `I` image, `K` text, `N` text; Q also `Ky` (the key digit) |
| `St0`..`St5` | rect | footer stats WEIGHT HP RADS H2O FOOD SLEEP: `_fr` (0..1), child `V` text |

QUICK USE sits in the panel's footer, between the key hint (up to about x 405) and the buttons (from x 1270). Names OVUM.dll
looks up (`Map OVUM OVPV HSF_Root`) are not allowed for any tile.

## HEALTH CONTRACT (health_A.py, check.py enforces it)

| Name | Kind | The game puts in |
|---|---|---|
| `HpV` `ApV` | text | hit points `285 / 300`, action points `82 / 90` |
| `Q0`..`Q5` | rect | the body figure: HEAD TORSO LEFT ARM RIGHT ARM LEFT LEG RIGHT LEG. Traits `_s0` fine / `_s1` hurt / `_s2` crippled (one is 1); `_fw _fh` = size of the figure picture. Children `P0 P1 P2` image = the part fine / hurt / crippled: keep `visible='_s0'` / `'_s1'` / `'_s2'`, their colour is that state's tint. Their x / y / size here are the plain boxes shown when no figure is installed; with a figure the game puts the part's picture (B.O.N.E.R., 256 x 512, every part in its place, white) into P0..P2 at 0, 0, `_fw` x `_fh` of Q - so give all six Q the same x / y |
| `Fl` | image | the figure's outline picture: keep `visible='_fig'` (shown only with a figure; the game sets the file) |
| `L0`..`L5` | rect | limb rows (Q's order): `_fr` (condition 0..1), `_cr` crippled, `_hu` hurt; children `N` (name) `V` (`87%`) text |
| `Bs` `Bd` | rect | Stimpak / Doctor's Bag buttons: `_hov _has`, `_hw _hh` = click area from x / y (top-level, plain numbers, no overlap); child `L` text (`STIMPAK   6`), child `I` image = the item's picture, fitted by the game into the box `_ix _iy _iw _ih` (0.47: the box is yours, plain numbers) |
| `NdR` `EfR` `EfN` | text | NEEDS header right side, ACTIVE EFFECTS count, the "no effects" line |
| `N0`..`N3` | rect | NEEDS rows RADS H2O FOOD SLEEP: `_fr` (0..1), `_bad`; children `Nm V St` text |
| `E0`..`E14` | rect | ACTIVE EFFECTS rows, 12 to 40 of them (0.47: the scripts count what the look has, 15 today; make them with `repeat`); `_hw` = the row's width for the cursor; `visible=X('<copy src="me()" trait="_has"/>')`, kind `_k0`..`_k3` (buff, harmful, withdrawal, need - one is 1); `_cat` (0 buff/harmful, 1 chem, 2 medicine, 3 food, 4 alcohol, 5 gear, 6 ability, 7 withdrawal, 8 disease), `_fid` (source form id text); children `Ic` image (the game sets the icon), `Nm` (name) `Kd` (`GEAR` / `CHEM` / `ABILITY` ...) `T` (time left, empty when it does not run out) `Fx` (`PER -2, INT -2` - long ones end `  +2 more`) text. The rows scroll: the game fills E0.. from the list's scroll top |
| `Eb` `Ek` | image | the effects scroll bar: track `Eb` (keep it at the list's right edge, full list height) and knob `Ek` (the game sets its y and height, both from Eb's y; shown only when the list is longer than the rows) |
| `Ed` | rect | the hover card for the row under the cursor, top-level, high depth: traits `_on` (keep `visible=X('<copy src="me()" trait="_on"/>')`) `_row` `_n` (lines L shown) `_ds` (has a description) `_w` `_h` (the game sets `_h` and y to fit). Children `N` (name) `K` (`GEAR   2:14 left`) text, `L0`..`L9` text (`Perception +1`, keep `visible` = me() `_has`), `D` text (description, wrap; place it below the shown lines, e.g. y = `_n * 20 + 44` of Ed) |

The figure pictures in `game/textures` are B.O.N.E.R.'s (the EFT skin's copy), there for the preview only: do not
repaint or rename them.

## SKILLS CONTRACT (skills_A.py, check.py enforces it)

| Name | Kind | The game puts in |
|---|---|---|
| `XL` `XN` `XC` `XR` | text | level `12`, next level `13`, `LEVEL 12    1250 XP`, `750 XP TO LEVEL 13` |
| `XB` | rect | the XP bar: `_fr` (0..1) - draw the fill with width `X('<copy src="parent()" trait="_fr"/><mul>W</mul>')` |
| `Ks0`..`Ks2` | rect | sub-tabs SKILLS / PERKS / S.P.E.C.I.A.L.: `_act` (shown), `_hov`, `_hw _hh` = click area from x / y (top-level, plain numbers, no overlap) |
| `Kn` | text | the right side of the sub-tab row (a legend line) |
| `Kv` `Pv` `Sv` | rect | the three views, one shown at a time: keep `visible=X('<copy src="me()" trait="_on"/>')`, `_on=0` and **x 0, y 0** |
| `Kv/K0`..`K13` | rect | skill cards: `_fr` (0..1), `_tg` tagged, `_mx` maxed, 0.45 `_col` `_row` (the card's grid place, the game sets them - Pip-Boy order, K1..K12 one slot on while Big Guns shows); `K13` = Big Guns, trait `_on`, keep `visible=X('<copy src="me()" trait="_on"/>')` (shown only while the game has the skill, JIP LN `bEnableBigGunsSkill`); `Kv` traits `_bg` `_bgv` (the game writes them); children `Ab` (two letters) `N` (name) `Tg` (`TAG`) `Gv` (`AGI`) `V` (`55 / 100`) text; 0.46 traits `_base` `_gear` `_chem` `_other` `_pen` `_total` (value by source, 0..100) and the source line `Src` (rect) with texts `Sb` (`Base 50`) `Sg` `Sc` `So` (`+5`) `Sp` (`-3`); 0.46b working traits (the game writes them, keep them on every card) `_ok` `_shw` (the Pip-Boy's number) `_pk` (what perk requirements read) `_ea` `_ein` (the part an attribute raised by gear / chems adds) `_ep` `_enp` (permanent) `_rm` (unexplained remainder), `Kv` `_esig` `_ecnt` |
| `Pv` | rect | 0.47: trait `_rows` = the number of perk rows (13..20, 19 in the full-screen look; no trait = 13) - SkHit / SkHov / SkList / SkPerks / SkWheel / SkClick / SkSnap read it |
| `Pv/P0`..`P18` | rect | perk rows (0.47: `_rows` of them, were 13; make them with `repeat`: one column, the same distance apart): `visible=X('<copy src="me()" trait="_has"/>')`, `_hov _sel`, `_hw _hh` = click area; children `N` (name) `Kd` (`RANK 2` / `TRAIT`) text |
| `Pv/Pb0` `Pv/Pb1` | rect | PREV / NEXT perk page: `_hov`, `_hw _hh` |
| `Pv/Pg` | text | `1 / 3` |
| `Pv/Pd` | rect | the picked perk: `_has`; children `Nm Kd Ds` text (name, kind, description up to 1200 letters), `Im` image (the game sets the Pip-Boy picture) |
| `Sv/Q0`..`Q6` | rect | S.P.E.C.I.A.L. rows: `_fr` (value / 10, kept as before); children `N` (name) `V` (value) `Nt` (`base 6  +2`) text. **0.38** numbers: `_base` (**0.38b** the points the game counts for perk requirements, including traits and implants: GetPermanentActorValue with any permanent penalty added back - a trait like Small Frame's +1 is base, not other), `_gear` (equipped items' object effects), `_chem` (chems, food, drink), `_other` (other bonuses the perk check does **not** count: abilities with conditions, anything else), `_pen` (all penalties added up, as a **positive** number), `_total` (the value the game uses now). Always `_base + _gear + _chem + _other - _pen = _total`. **0.38b** optional `_perk`: the exact value perk requirements read (`_base` minus permanent penalties, e.g. a -1 trait) - show it or ignore it. No cap: values above 10 happen |
| `Sv` (trait) | rect | **0.38** `_scale`: the full length every row shares - the largest of `_total` and `_base + _gear + _chem + _other` over the seven rows, rounded up to a multiple of 5, at least 10 (no cap at 10 or 15). Size a segment as part / `_scale`; penalties are taken off the bonuses, so draw `_base + _gear + _chem + _other` and mark the last `_pen` as lost. Read again about once a second while S.P.E.C.I.A.L. is open |

## TASKS CONTRACT (tasks_A.py, check.py enforces it)

| Name | Kind | The game puts in |
|---|---|---|
| `Ts0` `Ts1` | rect | sub-tabs OPEN / COMPLETED: `_act` (shown), `_hov`, `_hw _hh` = click area from x / y |
| `Tn` | text | `9 OPEN` / `30 DONE    2 FAILED` |
| `R0`..`R17` | rect | quest rows, 10 to 20 of them (0.47: the scripts count what the look has, 18 today; make them with `repeat`: one column, the same distance apart): `visible=X('<copy src="me()" trait="_has"/>')`, `_hov _sel`, `_hw _hh`; children `N` (quest name) `Mk` (`ACTIVE` / `FAILED` / `DONE`) text |
| `Pb0` `Pb1` | rect | PREV / NEXT quest page: `_hov`, `_hw _hh` |
| `Pg` | text | `1 / 3` |
| `Nm` `St` `Ol` `Om` | text | the picked quest's name (up to 50 letters), state (`OPEN` `ACTIVE` `COMPLETED` `FAILED`), `OBJECTIVES    2 OPEN    3 DONE`, `+ 4 more done` |
| `O0`..`O9` | rect | objective rows: `visible=X('<copy src="me()" trait="_has"/>')`, `_dn` (done); child `T` text (up to 108 letters - give it a `wrap`) |
| `Bt` | rect | the TRACK button: `visible=X('<copy src="me()" trait="_on"/>')`, `_hov`, `_has` (tracked), `_hw _hh`; child `L` text (`TRACK` / `TRACKED  -  UNTRACK`) |

All clickable TASKS tiles (Ts, R, Pb, Bt) sit directly on the page; their click areas may not overlap.

## MAP CONTRACT (map_A.py, check.py enforces it)

| Name | Kind | The game puts in |
|---|---|---|
| `Mw` | rect | the map window, made with `L.window(...)`: 0.47 anywhere on the page and any size, but **a square** of 300 units or more with plain numbers (836 today; zoom, drag and marker picking read it); traits `_sz _ox _oy` (the map picture's size / offset; start with 1.25 x the side, -0.125 x the side twice), `_lm` (0 world map, 1 local map - the script sets it); `visible=X('<copy src="parent()" trait="_ok"/><eq>1</eq>')`. Every tile inside gets `<clips>1</clips>` by itself. |
| `Mw/Mi` | image | the world map picture (the game sets its file); keep `MAP_PIC` (x / y / width / height = copies of `_ox _oy _sz`) and `visible=WORLD_ONLY` (hidden on the local map) |
| `Mw/Lt0`..`Lt24` | image | the LOCAL map: the game's own picture of each of the 5 x 5 cells around the player (OVUM.dll puts it in, fog of war already in it), made with `L.image_repeat`: `_fx _fy _fw _fh _has`, `visible=USED`, x / y = `AT('x', 0)` / `AT('y', 0)`, width / height = `LT_W` / `LT_H`. Their colour tints the game's grey picture. |
| `Mw/Mk0`..`Mk359` | image | map markers, made with `L.image_repeat` (OVUM.dll gives each the game's marker icon): `_fx _fy _has _tr` (can fast travel), `visible=USED`, x / y = `AT('x', half width)` / `AT('y', half height)` |
| `Mw/Hr` `Mw/Hs` | rect | the hover box and the picked-marker frame: `_fx _fy _has`, `visible=USED`, x / y = `AT(...)` |
| `Mw/Qt0`..`Qt7` | rect | quest targets and the player's own marker (`_own` 1): `_fx _fy _has _own`, `visible=USED`, x / y = `AT(...)` |
| `Mw/Pc` | rect | the player: `_fx _fy _has _nx _ny`, `visible=USED`, x / y = `AT(..., 11)`; child `N` image 8 x 8 at x / y = copies of `_nx _ny` (OVUM.dll writes them for a 22 x 22 Pc) |
| `Mx` | text | `NO WORLD MAP HERE` / `THE MAP NEEDS OVUM.DLL ...` (shown where Mw is not) |
| `Wn` `Lc` | text | `MOJAVE WASTELAND`, `NEAR  GOODSPRINGS` / `INSIDE  ...` |
| `Ct` `Cn` `Ck` | text | the marker card: `PICKED  MARKER` / `NEAREST MARKER` ..., the marker's name, its kind or a hint line |
| `Cb` | rect | the card's button: `visible='_sb'`, `_hov`, `_hw _hh` = click area; child `L` text (`FAST TRAVEL` / `REMOVE MARKER`) |
| `Qh` `Qn` | text | `TRACKED QUEST    -    2 ON THIS MAP`, the quest's name |
| `Qo0`..`Qo5` | rect | its open objectives: `visible=X('<copy src="me()" trait="_has"/>')`; child `T` text (give it a `wrap`) |
| `Cc` | text | `MARKERS 42    CAN TRAVEL 17    ZOOM x2.0` |
| `Z0` `Z1` `Z2` | rect | ZOOM + / ZOOM - / ON ME: `_hov`, `_hw _hh` = click area |
| `Z3` | rect | the WORLD MAP / LOCAL MAP switch: `_hov`, `_hw _hh` = click area; child `L` text (the map it switches to) |

On the local map the markers are doors (the game's door icon), map markers and quest targets near the player;
`python3 preview.py --page map --sub 1` draws it (the cell pictures as plain squares - the game renders them live).

`Cb` and `Z0`..`Z3` sit directly on the page; their click areas may not overlap each other or the map window. The
names `Mw Mi Mk.. Lt.. Hr Hs Qt.. Pc` are only for those tiles (the game finds them by name). The preview's map picture and
marker icons are the game's when a `map_snapshot.ini` from the game and the game's files are there, else plain
stand-ins.

## Game limits (check.py tells you)

- A text whose string is only a number (`'125'`) is **not drawn** by the game: add a letter, or leave it to
  the scripts.
- `;` `{` `}` cannot be in any string.
- A tile may only `copy` from tiles made **before** it (order in the file).
- A formula (`X(...)`) must **start with a `copy`** (`<copy src=... trait=.../>` or `<copy>0</copy>`). The game
  works a formula out again each time a tile it reads changes, starting from the trait's OLD value: one that starts
  with `<add>` keeps adding (0.31 TASKS: the picture grew and smeared after a few clicks). `<add>` with operators
  inside it is fine after the first copy (the inner part starts from 0).
- Every tile costs load time: today's page has about 300; stay well under ~900.
- An `<image>` needs `<zoom>-1</zoom>` (looklib's `image()` writes it) - without it the game draws the texture at
  its own size and cuts it at the tile's edge (0.32 HEALTH TREATMENT pictures came out cropped). A crop on purpose
  (`raw()` with its own `<zoom>` / `<cropx>`) is fine.
- Inside a clip window (`L.window`, GEAR's `Gi`, MAP's `Mw`) use left-justified texts and place them by their own
  width (`<copy src="me()" trait="width"/>`) - a clipped text that is not left-justified was cut wrongly.
- GEAR (0.33): the item grid `Gi` is a clip window the long list scrolls under - every tile in it keeps
  `y = its _ry - Gi _gs`; the item tiles C0.. are handed out by the game as rows scroll in.
- Own art only: no Escape From Tarkov / other games' pictures, logos or fonts (inspiration is fine).

## Hand-over

When `check.py` says OK and the preview looks right, tell Bald it is done (one line on what changed). Claude
checks the folder and installs it **as delivered** (scripts + pictures), then Bald sees it in game.

## For Claude / the Remote Control session (not for ChatGPT)

- Install: `python3 check.py` here must say OK. Copy `out/OVUM/PnLook*.gek` + `OvLook*.gek` + `GrLook*.gek` + `HlLook*.gek` + `SkLook*.gek` + `TkLook*.gek` + `MpLook*.gek` to the repo's
  `ovum/NVSE/user_defined_functions/OVUM/` (remove stale higher-numbered ones there), the look files
  (`panel_A.py`, `overall_A.py`, `gear_A.py`, `health_A.py`, `skills_A.py`, `tasks_A.py`, `map_A.py`) to `tools/ovum/look/`, `art/*.png` to `tools/ovum/look/art/`, and every `out/textures/FORESKIN/Addons/OVUM/*.dds`
  whose bytes differ from the repo's to `ovum/textures/FORESKIN/Addons/OVUM/`. In the repo `python3
  tools/ovum/look/check.py` must say OK too. Commit, run tools/inject_pad.py over the OVUM scripts before a
  deploy (the generated injects already end with a space), deploy with the game closed.
- Real values / player for the preview: dev addon.ini `Snapshot=1` and `PreviewDump=1`; after OVERALL was open
  a few seconds, copy `game/overwrite/config/FORESKIN/Addons/OVUM/overall_snapshot.ini` to `snapshot.ini`,
  `player_shot.tga` and `glass_shot.tga` (PreviewDump=1 saves the glass once at open) here. After GEAR was open
  (an item clicked), copy `gear_snapshot.ini` from the same folder here too; after HEALTH was open,
  `health_snapshot.ini`; after SKILLS was open (best on PERKS), `skills_snapshot.ini`; after TASKS, `tasks_snapshot.ini`; after MAP,
  `map_snapshot.ini`.
- CALIBRATION: text placement for the Bender fonts (`TEXT_TOP` in preview.py) comes from a rule measured on
  the 0.14 shot; check it against an in-game OVERALL shot (same values via the snapshot) and correct it.
