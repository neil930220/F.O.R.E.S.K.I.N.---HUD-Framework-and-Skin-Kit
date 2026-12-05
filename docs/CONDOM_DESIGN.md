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

## Extras picked 2026-12-05 (from the idea list the user brought; "pick some or all, if suitable")
Rule used: keep what reads a real game value or is a cheap overlay; no fake numbers; anything that needs nearby-actor
scans or unproven hit detection waits.

**v1.0 (added)**
| Extra | How | Notes |
|---|---|---|
| Visor cracks | 3 crack overlays (stages) by HelmetCndRatio < 0.6 / 0.35 / 0.15, at the visor edges | separate from the damage noise (noise = this hit, cracks = helmet state) |
| Low HP alarm | red edge pulse when HPRatio < 0.25, + log line `ARMOR INTEGRITY CRITICAL` when ArmorCndRatio < 0.25 | merges the "low integrity flicker" above |
| Radiation interference | edge flicker whose rate follows the Geiger tick rate (RadValue change per second) | merges with the Geiger tick row in the defense panel |
| Shutdown on exit | CRT collapse (picture squeezes to a line, then a dot, ~0.4 s) when StIsInPowerArmor 1 -> 0 | needs channel `StPAOffAge` (seconds since leaving), so the widgets may stay up 0.4 s after the armour is off |
| Kill confirm | bracket flashes + `TARGET NEUTRALIZED` for ~1 s when the bracketed enemy dies | TgtDead / EnemyHPRatio -> 0 while bracketed |
| Low ammo | ammo number beside the crosshair, red + blink when AmmoClip <= 25 % of the clip | clip size: JIP's weapon clip rounds (to check name). The skin's own ammo stays (no HideOn) |
| Servo overload | servo bar in the defense panel = carried weight / carry weight; red + `SERVO OVERLOAD` when over | real values (player's inventory weight and CarryWeight AV) |
| Typewriter | C.O.N.D.O.M.'s own texts (boot lines, warnings, log) appear letter by letter with a cursor | only our texts, NOT the game's messages / quest updates (those are stock tiles FORESKIN restyles; typing them is a separate, riskier job) |
| System log | a small corner log scrolling real states: `SERVO L-LEG 72%` (limb condition), `SEAL OK`, `RAD 140`, `LOAD 312/390` | real data only, no "COOLANT 98%" fake lines |
| Faction theme | option `Theme=Hud` (default, game HUD colour) / `Faction`: picks the palette by the worn armour from lists in addon.ini - BOS green, Enclave red-black, NCR salvaged amber; unknown armour (other mods) -> HUD colour | form lists written per game (FNV / TTW / DLC); players can add their mods' armours |
| HUD inertia | C.O.N.D.O.M.'s widgets sit under one parent; each frame the parent is offset by the camera turn (heading / pitch change), springs back. Options `Inertia=1`, `InertiaStrength=` | only our widgets sway, not the skin's (the moved compass stays still). Some players get motion sick -> easy off |

**v1.1** (need research first)
- Landing shake: HUD jolt + noise burst after a fall (JIP is already required: check air time / velocity commands).
- EMP fault: when hit by pulse weapons the whole HUD glitches, blacks out ~1 s and re-runs a short boot. Needs a
  reliable hit event with the weapon / ammo (form list of pulse weapons) - check JIP / JohnnyGuitar hit events.

**v2**
- Motion tracker (Aliens-style blips of nearby actors) - same actor scan as multi-enemy brackets, do them together.

**Left out**
- Noise meter: FNV power armour has no noise value to read; a meter would be made up.
- Rangefinder: already in v1 (distance beside the bracket).
- Armour part diagram: already in v1 (limb figure). It is a power-armour silhouette, not the S.H.A.F.T. human
  figure, so no shared art.

## Where the data lives
| Channel | Where | Why |
|---|---|---|
| `StPAAge`, `StPAOffAge`, `HitPulse`, `Limb*`, `PATrained`, `WpnClipSize`, `LoadRatio`, `RadRate`, camera turn (`CamDX`, `CamDY`) | **FORESKIN core** (new Dx scripts) | general: any skin can use limbs / hit flash; same "library" idea as S.A.C.K.'s functions |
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
4. Defense panel + limb figure + servo bar + system log.
5. Boot sequence + shutdown + typewriter + damage noise + visor cracks + low HP / radiation edges + sounds.
6. Enemy bracket + kill confirm + low ammo.
7. Faction theme + HUD inertia.
8. Release: FORESKIN 1.4.0 + C.O.N.D.O.M. 1.0 (own Nexus page), Ashcrow22 told. Then v1.1 (landing, EMP).

## Open questions
- Should the defense panel sit left (MUX-like) or wrap the bottom with the compass? (Mock-up first.)
- Power armour helmets without the body (and the body without a helmet): show C.O.N.D.O.M. at all? Default: body
  decides.
- Does Helmet Overlay hide the game's HUD parts itself in power armour? Check its ini so the two do not fight.
