# C.O.N.D.O.M. — Complete Optic Navigation & Defense Overlay Module

Design document, first draft 2026-12-05 (branch `chat/condom`). Status: **design only, nothing built or tested yet.**

A FORESKIN add-on that takes over the HUD while the player wears power armour: the view from inside the helmet.
Asked for by Ashcrow22 on Nexus ("a power armour UI, like MUX"). Nexus tagline idea: *"Protection you wear.
Requires F.O.R.E.S.K.I.N."*

## Decisions (the user, 2026-12-05)
| Question | Chosen |
|---|---|
| Look | **Fallout phosphor**: one-colour CRT (green / amber) with scan lines, colour = the game's HUD colour (`HUD` colour word, follows the player's HUD colour setting live) |
| Visor frame vs Helmet Overlay | **Make way when Helmet Overlay is loaded**: C.O.N.D.O.M. draws its own frame only when `Helmet Overlay.esm` is not loaded |
| v1 scope | boot sequence + damage noise, defence panel, compass moved to bottom centre, enemy bracket (the one under the crosshair) |
| Framework change | **Yes**: FORESKIN 1.4.0 gets *state override sections* (`[Compass@PowerArmor]`); C.O.N.D.O.M. requires FORESKIN 1.4.0 |

Not in v1: brackets on several enemies at once (scan nearby actors every few frames and project them: costs
performance; v2), a fusion core / power bar (**FNV power armour has no charge**: nothing to read, no fake numbers).

## Packaging
Same as S.A.C.K.: bound to FORESKIN, works with every skin and in the "circumcision ver" (add-ons only, on top of
MUX or another HUD mod).
```
Data/Config/FORESKIN/Addons/CONDOM/addon.ini        widgets, palette, options
Data/Textures/FORESKIN/Addons/CONDOM/               frame, scan lines, noise frames, bracket, limb figure
Data/NVSE/plugins/scripts/ln_FORESKIN_CONDOM.txt    only if the add-on needs its own script (see Data)
Data/Sound/FORESKIN/CONDOM/                         boot hum, low-integrity beep (optional, wav)
```
Repo folder `condom/`, dev mod `FORESKIN - CONDOM (dev)`.

## When it shows
- Everything in C.O.N.D.O.M. has `ShowWhen=StIsInPowerArmor` (channel exists: `IsPowerArmor` on the body slot).
- Option (addon.ini `[Condom] Trigger=`): `PowerArmor` (default) / `Helmet` (any helmet with a power-armour
  helmet flag — *to check: whether FNV exposes that; else drop the option*).
- In the circumcision ver nothing of the other HUD mod can be hidden; C.O.N.D.O.M. just draws on top.

## The four parts

### Optic
1. **Boot sequence** on entering power armour (new channel `StPAAge`: seconds since StIsInPowerArmor went 0 -> 1,
   like `LocAge`). 0.0–0.4 s black-out fade, 0.4–1.6 s text lines appear one after another
   (`C.O.N.D.O.M. v1.0`, `SEAL ........ OK`, `OPTICS ...... OK`, `NAV ......... OK`, `DEFENSE ..... OK`;
   the last line shows `WARN` in red when the player lacks Power Armor Training), 1.6–2.2 s panels fade in, scan
   lines settle. Text widgets with `ShowWhen=StPAAge >= n`. Optional boot hum sound.
2. **Scan lines**: one tiled full-screen texture, low alpha (option `ScanAlpha=`), always on in power armour.
3. **Damage noise**: new channel `HitPulse` (0..1, jumps up when HP drops, fades out over ~0.5 s; size of the jump
   = share of max HP lost). A noise flip-book (4 frames, Frame = time-based) with alpha = HitPulse, plus a short
   horizontal tear line. **Low integrity**: when ArmorCndRatio < 0.25 a weak constant flicker (alpha pulse) and
   the integrity readout blinks.
4. **Visor frame**: dark vignette corners + thin bevel lines in the HUD colour. Shown only when Helmet Overlay is
   not loaded (`IsModLoaded "Helmet Overlay.esm"` once at load -> trait `CdmFrame`) and `Frame=1` in addon.ini.

### Navigation
1. **Compass to the bottom centre** through the new state override (below): the skin's compass is moved, not a
   second compass drawn. The add-on ships override sections for the Vanilla and EFT skins' compass names
   (`[Compass@PowerArmor]`), so it works without editing skins. In the circumcision ver: no compass move.
2. **Enemy bracket**: four corner pieces around the actor under the crosshair (`EnemyIsActive`, `EnemyScreenX/Y`),
   bracket size from `EnemyDistance` (far = small; clamp min / max), enemy health as a thin bar under it
   (`EnemyHPRatio`), distance in metres beside it. Hides the skin's own enemy HP bar in power armour
   (`HideOn=PowerArmor` on that widget via override). *To check: EnemyScreenY points at the head or the centre
   — the bracket may need an offset down.*

### Defense (panel, left side by default)
- Body armour integrity (ArmorCnd %, bar) and helmet integrity (HelmetCnd %), colour `@Danger > @Amber > HUD by ratio`.
- DT (existing DT channel), radiation (RadValue) with a small Geiger-style tick row.
- **Limb figure**: a small power-armour silhouette, 6 parts (head, torso, arms, legs) coloured by limb condition
  — needs new channels `LimbHead LimbTorso LimbLArm LimbRArm LimbLLeg LimbRLeg` (0..1, from the actor values
  PerceptionCondition / EnduranceCondition / LeftAttackCondition / RightAttackCondition / LeftMobilityCondition /
  RightMobilityCondition). Crippled = blinking red.
- **No Power Armor Training** warning row (`PATRAINING NOT FOUND - MOBILITY LIMITED`), from a new channel
  `PATrained` (HasPerk on the Power Armor Training perk, looked up once at load; *to check: perk form in FNV and
  TTW*).
- HP / AP are shown by the panel too (big numbers) and the skin's HP / AP are hidden in power armour (the Vanilla
  skin already does `ShowWhen=!StIsInPowerArmor` on HP).

### Overlay Module (FORESKIN 1.4.0: state override sections)
New skin.ini / addon.ini syntax:
```
[Compass]
Anchor=Top
X=0
Y=40

[Compass@PowerArmor]
Anchor=Bottom
Y=-70
```
- A section `<Widget>@<State>` changes only the keys it lists while the state is on; the rest comes from `<Widget>`.
- States = the HideOn words: `PowerArmor, Aim, Sneak, Combat, Weapon`. Priority when several are on: the order
  written in the skin (`[Skin] StateOrder=`) or fixed `PowerArmor > Aim > Combat > Sneak > Weapon` (decide when
  building).
- Keys allowed in v1: `Anchor, Pivot, X, Y, Size, Alpha, Enabled, HideOn`. (Colour / texture later.)
- An add-on may carry override sections for **skin** widgets (`[Skin.Compass@PowerArmor]`); the skin's own
  override wins if it has one.
- Editor: a state drop-down at the top ("Layout: Normal / PowerArmor / ..."); dragging while a state is picked
  writes into that state's section. Shift+F11 as now.
- Mechanism (to confirm in Gen.gek / Layout.gek while building): the root tile's position is set by script
  (`SetUIFloat .../x`), so a small tick watches the state channels and, on change, re-runs the position setter for
  widgets that have override sections. No XML rebuild.
- Also useful for skin authors on its own: a different layout while aiming or sneaking. This is what makes
  C.O.N.D.O.M. "need" FORESKIN 1.4.0.

## Where the data lives
| Channel | Where | Why |
|---|---|---|
| `StPAAge`, `HitPulse`, `Limb*`, `PATrained` | **FORESKIN core** (new Dx scripts) | general: any skin can use limbs / hit flash; same "library" idea as S.A.C.K.'s functions |
| `CdmFrame` (Helmet Overlay loaded?) | add-on (load time) | only C.O.N.D.O.M. needs it |
So the add-on should need no script of its own beyond a load-time check (decide: or put the IsModLoaded check in
core as `ModLoaded:<file>` in ShowWhen — more general).

## Art to make
| Picture | How |
|---|---|
| scan lines (tile), 4 noise frames, vignette frame | generated by script (simple, one colour, tinted by HUD colour in game) |
| corner bracket piece | script |
| power-armour limb silhouette (6 parts as RGB mask, like the S.H.A.F.T. sheets) | Gemini by the user, cleaned with a script like clean_stance_sheet.py — or a simple vector one by script first |
| boot font | the game's monospace-looking font in the HUD (check which font number) |

## Build order (each step tested in game before the next)
1. Core: `StPAAge`, `HitPulse`, `Limb*`, `PATrained` channels -> check in the log / a debug text widget.
2. Core: state override sections (position keys) + editor state drop-down. Test with `[Compass@Aim]` in the
   Vanilla skin (no power armour needed for testing).
3. Add-on skeleton: addon.ini, scan lines, frame + Helmet Overlay check.
4. Defense panel + limb figure.
5. Boot sequence + damage noise + sounds.
6. Enemy bracket.
7. Release: FORESKIN 1.4.0 + C.O.N.D.O.M. 1.0 (own Nexus page), Ashcrow22 told.

## Open questions
- Should the defense panel sit left (MUX-like) or wrap the bottom with the compass? (Mock-up first.)
- Power armour helmets without the body (and the body without a helmet): show C.O.N.D.O.M. at all? Default: body
  decides.
- Does Helmet Overlay hide the game's HUD parts itself in power armour? Check its ini so the two do not fight.
