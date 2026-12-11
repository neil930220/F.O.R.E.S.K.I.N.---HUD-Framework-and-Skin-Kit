# B.O.N.E.R. (the LIMB add-on): status icon list (for Gemini sheets)

These are the pictures for the status icon ring (scope items 9-13). The list was built 2026-12-10 from the real
load order: MO2 profile "M - Vegas Shaders Test", 249 plugins, read-only. Every ALCH with a timed effect was
collected, plus every SPEL of type addiction (10), poison (5) or disease (1), plus the abilities that matter here.

**How to make them:** 6 sheets, each a 4 x 2 grid of light icons on black, the same way as the prompt icons.
They are cut with `tools/prompt_icons/slice.py <out> sheetN.png name1,...,name8` (a name `-` skips a cell). The
result is white 128 x 128 .dds files, so the HUD tints them (buff = HUD colour, debuff = @Danger / @Amber).

**How an icon is picked in game:**
1. **Source item's EditorID**, from an ini table in the add-on (`[LimbIcons] Psycho=psycho`).
2. **If it isn't in the table:** by the ALCH equipment type. 10 = chem, 11 = medicine, 12 = food / drink,
   13 = alcohol.
3. **Otherwise:** the generic buff or debuff icon.

So mods we don't know about still get an icon, and new mods only need an ini line.

**Addiction (cheaper option, proposed):** no picture per addiction. Each withdrawal spell shows **the chem's own icon
plus one shared red "withdrawal" corner badge** (sheet 5, cell 6). That is 1 picture instead of 15. Variants of a
chem share its icon (Ultrajet / Dixon's Jet / Rocket = Jet; Slasher = Psycho; all Mentats flavours = Mentats).

**Colour icons (owner's choice, 2026-12-10 23:53):** the owner draws the sheets in full colour, with each icon in its
own square frame, same cell order. Cut them with `tools/prompt_icons/slice.py --color <out> sheetN.png names`.
- It keeps the colours and removes only the black that reaches the cell's edge, so dark parts inside a frame stay.
- The output is DXT5 with alpha, 128 x 128.
- B.O.N.E.R. shows them untinted (`BnrIconColor=Original`, the default).
- With colour icons, harm shows as a red line under the icon instead of a red tint. The line is full for an untimed
  harmful effect.
- Round each icon a thin rounded line in the HUD colour by default (`BnrFrame=Frame`, a widget with frame.dds, not baked into the icons); `Tile` = the dark tile, `Off` = none. `slice.py --frame W,R` can bake a frame into the pictures instead (not used).

**Done 2026-12-11:** the owner's 6 colour sheets (img/eff1..6) are cut into `core/textures/FORESKIN/Effects/` (46
pictures, DXT5, 128 x 128); preview: `docs/LIMB_ICONS_preview.png`. slice.py --color now trims each cell to its frame
(the largest non-black blob, black = max channel <= 8) so dark frames stay whole. The lettered dev stand-ins are gone.
The `withdrawal` badge sits 14 x 14 on the top-right corner of a Kind 2 slot (BnrFxW0..7, +8 widgets; the red line stays).

## Shared Gemini prompt (paste first, then the sheet's two rows)

> A 4 by 2 grid of eight video-game HUD status icons on a pure black background. Each icon is centred in its own
> equal cell with a wide empty margin. No borders, no grid lines, no text, no letters, no numbers. Style: flat
> pure-white silhouettes with bold clean strokes, slightly rugged military / post-apocalyptic tactical HUD look,
> readable at 32 pixels. The same line weight and the same visual size for all eight. No shading, no gradients,
> no colour.
> Row 1, left to right: ... Row 2, left to right: ...

## Sheet 1: medical (buffs)

| # | name (file) | prompt for the cell | maps to (EditorID; plugin if not vanilla / TTW) |
|---|---|---|---|
| 1 | `stimpak` | a medical syringe with a plunger, tilted 45° | Stimpak, NVSuperStimpak, NVDLC04AutoInjectStimpak, NVDLC04AutoInjectSuperStimpak |
| 2 | `powder` | a small cloth pouch tied with string, a few grains spilling | HealingPowder, NVHealingPowderLegate (+ Bitter Drink if timed) |
| 3 | `bandage` | a rolled bandage with a loose end | Bandage, BandageMilitary, Splint, MedkitArmy, Antiseptic, BloodDrawKit, BloodDrawKitStable (Aid Addon.esp) |
| 4 | `food` | a fork and knife crossed | any food (ALCH food flag / type 12) with a timed health effect: hardcore food healing |
| 5 | `blood` | a blood bag (IV pouch with a tube) | BloodPack, BloodPackStable (NS.esp) |
| 6 | `radaway` | an IV bag with a radiation trefoil on it | RadAway |
| 7 | `radx` | a pill with a shield outline behind it | RadX (also rad-resistance abilities: RadImmunity, NVDLC04MarkedMenRadResist, NVDLC03RadiationResistanceAE) |
| 8 | `antidote` | a small vial with a drop and a snake-fang mark | NVDLC02Antivenom, NVDLC04Tourniquet, CloudAntitoxin (DMT) |

## Sheet 2: combat chems

| # | name | prompt | maps to |
|---|---|---|---|
| 1 | `psycho` | a syringe with a jagged red-line-style zigzag (rage) beside it, drawn in white | Psycho, Slasher, WithdrawalPsycho |
| 2 | `buffout` | a large round pill with a flexed arm | Buffout, Steroids, CombatStim (Aid Addon.esp), WithdrawalBuffout, WithdrawalCombatStim |
| 3 | `jet` | a small inhaler canister with a puff of vapour | Jet, JetDixon, MS09Ultrajet, Rocket, WithdrawalJet, MS09WithdrawalUltrajet |
| 4 | `turbo` | an inhaler with speed lines and a small clock face | NVTurbo, TurboNoAddict, NVDLC03ImplantGRX, WithdrawalTurbo |
| 5 | `medx` | a syringe with a shield/plate behind it (damage resistance) | Morphine (Med-X), MorphineSyrette, Painkillers / Solvitol (Aid Addon.esp), WithdrawalMorphine |
| 6 | `mentats` | a round tin of mints with a brain outline on the lid | Mentats, MS15Mentat01/02/03, PartyTimeMentats (NS.esp), WithdrawalMentats |
| 7 | `steady` | an inhaler with a crosshair | NVSteadyChem, WithdrawalSteady |
| 8 | `rebound` | an inhaler with a circular arrow (refresh) | NVReboundChem, WithdrawalRebound |

## Sheet 3: other chems and consumables

| # | name | prompt | maps to |
|---|---|---|---|
| 1 | `hydra` | an inhaler with a bone and a plus sign | NVHydra, WithdrawalHydra |
| 2 | `fixer` | a pill bottle with a wrench crossing it | NVFixer (Healing Systems.esp) |
| 3 | `cateye` | a cat's eye (slit pupil) | NVCateye |
| 4 | `stealth` | a small belt-worn device with a fading human silhouette | StealthBoy, StealthBoyNoStopCombat |
| 5 | `herbal` | a leaf and a small wooden bowl | DLC herbal / creature brews: NVDLC02DarkDatura, NVDLC01GhostSight, NVDLC02BloodShield, NVDLC04FungalPurgative, NVDLC02WeapBindRitual, NVDLC02SacredDaturaRoot, NVDLC03NightstalkerSqueezins, AntNectar, MS04FireAntNectar, AntQueenPheromones, arcWaspPheromones, arcRedSting, ArcBloodHoney (Another Creature Add-on), NVCoyoteTobaccoFruit, WithdrawalAntNectar, WithdrawalTobacco |
| 6 | `alcohol` | a bottle and a short glass | every ALCH type 13 / WithdrawalAlcohol: Beer, Whiskey, Scotch, Vodka, Wine, Moonshine, Absinthe, tequilas, NVAtomicCocktail, NVDLC03BattleBrew, ScotchGood, Stinger drinks (Stinger.esp) ... |
| 7 | `soda` | a soda bottle with a bottle cap beside it | Nuka-Cola family (incl. Girdershade GI101NukaCola*, 00GSNukaCola, AWNukaColaFresh), SSBottleFull, AWBubblegumFresh, AWWakeUpBrew, WithdrawalQuantumNukacola |
| 8 | `magazine` | an open magazine with a star burst | all MagazineNV* (skill magazines, 270 s) |

## Sheet 4: body state (from FORESKIN channels or the hardcore stages)

| # | name | prompt | maps to |
|---|---|---|---|
| 1 | `radsick` | a radiation trefoil inside a cracked circle | Radiation200/400/600/800/1000 spells (channel RadStageId; the stage is drawn as pips / a number beside it) |
| 2 | `radin` | a Geiger counter with a needle in the red | RadRate > 0 (taking rads now); creature rad attacks (GhoulRadiation*, NukalurkAttack, Bad Touch Radiation Exposure ...) |
| 3 | `thirst` | a water drop with a crack through it | Dehydration200..1000 (HcWater, stage + time to next) |
| 4 | `hunger` | an empty bowl with a spoon | Starvation200..1000 (HcFood) |
| 5 | `sleepy` | a half-closed eye with "z" shapes (no letters: use three small zigzags) | SleepDeprivation200..1000 (HcSleep) |
| 6 | `rested` | a pillow with a small sun / sparkle | PlayerWellRested, WellRestedSpell |
| 7 | `overweight` | a heavy backpack with a downward arrow | LoadRatio > 1 |
| 8 | `aploss` | a lightning bolt with a downward arrow | APLossRatio > 0 (AP lost to hardcore needs / rads) |

## Sheet 5: harmful effects and badges

| # | name | prompt | maps to |
|---|---|---|---|
| 1 | `poison` | a drop with a skull inside | every SPEL type 5: BarkScorpionPoison, CazadorPoison, DeathClawPoison, NightstalkerPoison, RadScorpion1/2Poison, DLC03RadScorpion3Poison, NVDLC02DarkDaturaPoison, NVDLC02GreenGeckoPoison, NVDLC02SacredDaturaPoison, NVDLC04TunnelerPoison; Bad Touch Toxin Exposure |
| 2 | `bleed` | three falling blood drops | New Blood.esp: AEBleedingBase, AEBleedingSevere, AEBleedingLong, AEBleedingSevereAndLong, AEBleedingHemmorhage2-5, AEBleedLimb* |
| 3 | `concussion` | a head silhouette with small stars / sparks around it | PlayerConcussed (head crippled) |
| 4 | `burning` | a flame | DWHBadTouchFireEffect (Bad Touch.esm) |
| 5 | `shock` | a broken lightning zigzag inside a circle | DWHBadTouchShockEffect (Bad Touch.esm) |
| 6 | `withdrawal` | **corner badge**: a small solid circle with a downward arrow (drawn over a chem icon) | every SPEL type 10 (Withdrawal*): chem icon + this badge |
| 7 | `mind` | a head profile with a crack / spiral inside | MentalStabilitySystemTTW.esp: SanityUnstableEffect, SanityDerangedEffect, SanityInsaneEffect, SanityCyberpsychosis (tint by severity); SanityStableEffect, SanityDrug (Antipsychotics) as a buff |
| 8 | `dream` | a crescent moon with a small cloud | NS.esm sleep moods SleepEffect* (green: Hope, HadGumdrops, Luck, PreWar; red: Bedbugs, Brahmin, Drunk, Firefight, NoGumdrops, Sadness, Terrified, Tired, Vault); FastTravelPished (Drunk) |

## Sheet 6: fallbacks and extras (2 cells free)

| # | name | prompt | maps to |
|---|---|---|---|
| 1 | `buff` | an upward chevron inside a circle | unknown helpful effect |
| 2 | `debuff` | a downward chevron inside a circle | unknown harmful effect |
| 3 | `chem` | a plain capsule pill | unknown ALCH type 10 (e.g. Antipsychotics, Toothpaste (DMT), aaaHopeFlower (3DNPC)) |
| 4 | `medic` | a plain medical cross | unknown ALCH type 11 |
| 5 | `restore` | a bone with a plus sign | DoctorLimbRestoration, NVDLC03TorsoRestoration (heal animation, item 15) |
| 6 | `sprint` | a running leg with sweat drops | EMSprintDrain (Enhanced Movement.esp) |
| 7 | `-` | (free; leave the cell empty) | |
| 8 | `-` | (free) | |

46 pictures in all. Not counted on purpose: weapon poisons the player puts on blades (TTWPoison*, Cloud Kiss,
Bleak Venom, Meltdown, Silver Sting, Tremble, Mother Darkness). They are ALCH items the player applies to weapons,
not effects on the player.
