# B.O.N.E.R. (Biometric Overlay: Needs, Effects & Radiation) - design (chat/limb, 2026-12-10)

This is a FORESKIN-native body health panel with a status icon ring, in the style of Escape From Tarkov (EFT). It
replaces the need for Player Limb HUD (another author's mod: we only point to it and never ship it). Name chosen by the user 2026-12-10: **B.O.N.E.R. - Biometric Overlay: Needs, Effects & Radiation**. The addon folder will be `Addons/BONER`, the widget prefix `Bnr`. The branch stays chat/limb and the probe stays LMBPROBE.

## Status (2026-12-10 evening) - BUILT, NOT DEPLOYED, UNTESTED

- LMBPROBE round 1 (ring icons) and round 2 (time bars + `{Fx<i>Time}`) ran without a crash: the probe stage is done.
- **Figure art (user's card 2026-12-10 22:31):** the owner draws an EFT-style front figure with Gemini (prompt from
  Claude), then `tools/condom/cut_limbs.py` cuts it into the 6 parts. Until then a block figure stands in.
- **Core (FORESKIN 1.5.0 dev):** `LimbLastHit` / `LimbHit0..5` / `LimbHeal0..5` come from JohnnyGuitar's
  `SetOnActorValueChangeEventHandler` on actor values 25..30. The coordinator chose this over the frame compare.
  - `DxLimbReg.gek` is called by DataStart at every load. It removes and then re-adds the handler, so the handler
    is never registered twice.
  - `DxLimbEvt.gek` is the handler. It only sets channels.
  - `DxBody.gek` eases the pulses back every frame. It also sets `LimbMin`, `LimbHitAge` and `HealOn` (HP or a
    part rising).
  - `DxNeeds.gek` adds `HcWaterNext` / `HcFoodNext` / `HcSleepNext`, the game hours to the next stage.
- **Addon `boner/`** (`Addons/BONER`, prefix `Bnr`), written once by `tools/limb/make_boner_ini.py`:
  - About 58 widgets are built with EFT + Hud: the panel, 4 frame lines, 6 parts, 6 flash overlays, the outline,
    8 ring slots x 3, the needs, rad, load and AP rows. 13 Text widgets have holes.
  - Figure skins and the colour mode are IfSetting variants (restart). The other options are live `Opt.` reads.
- **Placeholders `boner_placeholder/`** come from `tools/limb/make_boner_placeholder.py`. They are dev only and
  package.py does not know them. deploy.sh syncs `boner/` and `boner_placeholder/` into `FORESKIN - BONER (dev)`,
  but the first addon.ini copy needs to be done by hand, because config/ is skipped.
- **EFT figure = the owner's Gemini X-ray picture** (2026-12-10 22:53), `tools/limb/figure_eft_gemini.jpg`.
  - It was cut by `tools/limb/cut_xray.py` into `boner/textures/FORESKIN/Addons/BONER/figure/EFT/`. The parts are the
    regions the white outline closes, telling them apart by their position.
  - Alpha is 45 percent for the body and up to 100 percent for the bones.
  - There is a preview at `tools/limb/figure_eft_preview.png`.
  - The placeholder EFT folder is gone. VaultBoy / Anatomy are still placeholders.
- **Layout v0.2 (2026-12-10 23:15, user):** smaller, like Player Limb HUD.
  - The figure is 100x200 with no plate and no frame (the frame flash is dropped).
  - Effects are a column right of the figure: a tile (`tile.dds`, made by `make_boner_tile.py`), the picture on it, and
    a time bar stuck under it. There is no countdown text. 8 slots, 6 shown by default.
  - The needs, rad, AP and weight rows are removed.
  - 38 widgets.
  - The panel keeps the user's in-game drag: the figure's top is where it was.
  - The full list of effects in the load order is `docs/LIMB_EFFECTS_FULL.md`, made by `tools/limb/effects_list.py`.
- **Top of the column (2026-12-10 23:35, user card "add as option, default off"):** tiles from channels come before
  the game's effects. Each one moves the tiles below it down one step.
  - Option `BnrNeedTiles` (default off) adds 4 tiles: water / food / sleep in hardcore, and rad sickness while there
    are rads. Each is red from the first stage. The bar under it shows what is left of the current stage.
  - While those tiles show, the game's stage effects leave the column. Effects.ini kind 3 (core 1.5.0) is a need or
    rad stage, and DxEffects lists kind 3 last (pass 2), so leaving them out leaves no hole in the column.
  - Always on: taking rads now (`RadRate > 0.05`) and over-encumbered (`LoadRatio > 1`).
  - 54 widgets in total.
- **Colour icons (2026-12-10 23:55):**
  - `BnrIconColor=Original|Tint` (default Original, restart to change): Original draws the icon at full tile size
    with Color=255,255,255. Tint is the old small white icon, tinted.
  - `BnrFrame` (Off / Frame / Tile, default Frame): a thin rounded HUD-colour line round each icon (icon 3 px smaller inside it), or the dark tile behind it, or nothing. frame.dds by make_boner_tile.py.
  - The line under an icon now also shows, full, for an untimed harmful effect (red). Channel tiles always have a
    line.
  - The channel tiles' pictures come from `textures/FORESKIN/Effects` (`game:`), like the effects, so one set of
    art serves both.
  - 56 widgets in total.
- **Budget:** EFT 78 + CONDOM 102 + SACK 1 + BONER 58 = 239 of 256 widgets. **LMBPROBE (35) must be switched
  off** when BONER is on.
- **Waiting on art:**
  - the figure pictures (EFT, and later VaultBoy / Anatomy), then their FillBox numbers;
  - the 6 small row icons;
  - the 46 effect icons from LIMB_ICONS.md (they go to core `textures/FORESKIN/Effects/`).

## Scope picked by the user (2026-12-10)

**In v1:**
- **2. Fill per part:** each body part fills by its condition, the way the C.O.N.D.O.M. figure does (`Icon Fill=`).
- **4. Hit flash and shake:** the part that was hit flashes and shakes. **No floating damage number.**
- **7. Display modes:** always / when hurt / in combat. Shown briefly on any damage.
- **8. Power armour:** hidden in power armour, where C.O.N.D.O.M.'s figure takes over.
- **9. Radiation:** rad sickness stage (icon plus stage).
- **10. Hardcore needs:** stage of each need plus the time to the next stage.
- **11. Load and AP:** over-encumbered, and AP lost to needs.
- **12. Active chems** with the time left.
- **13. Other effects:** addiction, poison, Well Rested, Stimpak healing (and the other effects in LIMB_ICONS.md).
- **15. Heal animation:** the part refills, with a green pulse.
- **17. Panel on hit:** the panel border flashes and shakes.

**Options:**
- **19. Figure skins:** EFT grey figure, Vault Boy style, anatomical.
- **20. Colour modes:** follow HUD / custom / dim vs red shift when hurt.

**Dropped:** 1 (numbers), 3 (HP line), 5 (brain), 6 (crippled text), 14 (healing hint), 16 (companions),
18 (hit direction).

## New core channels (FORESKIN data layer, open to every skin, like DxBody)

| channel | how |
|---|---|
| `LimbHead` .. `LimbRLeg`, `LimbCrippled` | already there (DxBody.gek, every frame, GetAV ...Condition / 100) |
| `LimbLastHit` (0 head, 1 torso, 2 L arm, 3 R arm, 4 L leg, 5 R leg, -1 none) | DxBody compares each limb with its last frame value (AuxVar). The **event route** is `SetOnActorValueChangeEventHandler` on actor values 25-30 for the player, as Player Limb HUD does. It is exact even with several hits in one frame, but it is one more handler. Proposal: start with the frame compare, because it costs nothing new. |
| `LimbHitAge` (seconds since a limb last went down, 999 none) | same place |
| `LimbHit0` .. `LimbHit5` (0..1, jumps to 1 when that part drops, back to 0 in 0.6 s) | a pulse per part, so each part's flash is just `Color=... + LimbHit2 * ...` and needs no script |
| `LimbHeal0` .. `LimbHeal5` and `HealOn` | **heal detection:** a part's value rising (per part), and `HealOn` = 1 while a timed Restore Health effect runs (from GetTempEffects) or HP rises |
| `FxCount`, and `Fx<i>Icon` (text: icon name), `Fx<i>Left` (seconds), `Fx<i>Ratio` (left / duration), `Fx<i>Bad` (0 buff, 1 debuff, 2 withdrawal), for i = 0..11 | **new DxEffects part, every 15 frames:** `PlayerRef.GetTempEffects` (timed, with seconds left) + `PlayerRef.GetActiveEffects 2` (abilities, addictions, diseases, hardcore stages; no time). Each source item is mapped to an icon by the `[LimbIcons]` table (EditorID -> icon name). Unknown ALCH types fall back to chem / medic / food / alcohol, then to buff / debuff. Sorted: debuffs first, then by time left. |

**The commands (checked 2026-12-10 in the JIP LN NVSE source, `functions_jip/jip_fn_effect.h`; the installed JIP has
both):**
- `actor.GetTempEffects`: returns an array, sorted by time left, of `[source item, base effect, magnitude, seconds left, caster, duration]`.
  It only lists timed effects of these archetypes: value modifier, script (with flag 0x2000), 11-13, 24, and >33.
- `actor.GetActiveEffects filter`: returns the unique source items. Filter values: 1 = enchantments, 2 = spells,
  4 = ingestibles, default = all.

**Not used:**
- xNVSE 6.4.9 has no GetNthActiveEffect* commands.
- JohnnyGuitar has `GetTempIngestibleEffects` / `ModNthTempEffectTimeLeft`. They are not needed because JIP covers it.
- ITR NVSE (`ModifyPositiveChemDuration`) changes chem durations. GetTempEffects reads the real time left, so it
  stays correct.

**Probe:** `lmb_probe/` (addon LMBPROBE) shows both lists on screen and logs them to
`Data/Config/FORESKIN/LMBPROBE.log`. It is used to check what really shows up for hardcore stages, Well Rested,
addictions and New Blood bleeding, before DxEffects is written.

## Widgets (an addon `addon.ini`, built into the EFT skin like S.H.A.F.T. with `Includes=`)

- **Figure:** 6 Icons on one shared canvas (`Lmb<Part>`), with `Texture=<skin>/limb_<part>.dds`, `Fill=Limb<Part>`,
  `FillBox` per part, and `Color=@Danger if Limb<Part> < 0.01 else (Tint blend by value)`.
  - **Hit:** the X / Y offset is `+ LimbHit<i> * shake`, and the colour is lifted to white by `LimbHit<i>`.
  - **Crippled:** blinks (`Blink`).
  - **Heal:** a second copy of the part tinted green, with alpha `LimbHeal<i>` (the green pulse). The fill rising
    is the "refill".
- **Panel frame:** a Rect plate plus corner pictures. Its colour and X/Y take `HitPulse` (border flash and shake, item 17).
- **Status ring / row:** 12 slots of `Icon Source=Fx<i>Icon`. Each has a small `Bar` or `Pips` under it for
  `Fx<i>Ratio` (time left) and a Text `{Fx<i>Left}` (seconds, 1:30 style). The rad stage and the needs stage are
  pips beside their icon.
  - **Needs core work:** a `Source=` that takes a text channel as a picture name in the addon's folder. Today
    `Source=` only knows WpnIcon / TgtIcon. The alternative is 46 Icons with ShowWhen, which is too many widgets:
    256 is the limit for the whole HUD.
- **Display modes** (`[Limb] Show=Always|Hurt|Combat`), all by `ShowWhen` plus FadeOut:
  - Hurt: `ShowWhen=LimbMin < 0.999 | HPRecent < 4` (needs a `LimbMin` channel or a formula).
  - Combat: `StInCombat | HPRecent < 4`.
- **Power armour:** `HideOn=PowerArmor` on all of them. C.O.N.D.O.M. already draws the power armour limbs.
- **Widget count:** about 6 parts + 6 heal copies + frame 3 + ring 12 x 3 = 51. The EFT skin with S.H.A.F.T. and
  C.O.N.D.O.M. must stay under 256 (check the log count).

## Options (`[Limb]` keys in addon.ini, the editor edits them)

- `Figure=EFT|VaultBoy|Anatomy`: the texture folder per figure. One figure ships first.
- `ColorMode=Hud|Custom`, `HurtStyle=Dim|Red`, `Custom=R,G,B`, `CrippleColor=`: they feed the Tint channels the way
  C.O.N.D.O.M.'s Theme does (an addon script writes TintR/G/B).
- `Show=`, `Ring=0/1`, `RingMax=` (how many icons).

## Open points

- The figure art: the user makes it with Gemini, with the same colour code as the power armour figure, then
  `tools/condom/cut_limbs.py`. The 46 status icons are listed in `docs/LIMB_ICONS.md`.
- ~~The core `Source=<text channel>` for Icons~~ DECIDED 2026-12-10 (user): core feature. Built on chat/limb (FORESKIN 1.5.0 dev): Icon `Source=Fx<i>Icon` / `Pic<i>`, DxEffects.gek, Config/FORESKIN/Effects.ini, fallback pictures in core/textures/FORESKIN/Effects/. Untested in game. A smaller option is `Frames=` flip-books: one sheet of
  N pictures per slot with `Frame=Fx<i>IconId`. That works today without core changes, but needs every icon
  numbered.
- Frame compare vs the actor value event handler for `LimbLastHit` (test with LMBPROBE-style logging).
- Do hardcore stages / Well Rested show in `GetActiveEffects 2`? GetActiveEffects needs magnitude > 0 or flag 0x100.
  To be seen with LMBPROBE.
