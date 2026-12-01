# TODO / status (2026-11-30, after the 1.0.1 release)

Start here in a new chat: read CLAUDE.md, then this file. Work in your own worktree (`FORESKIN-wt/<topic>`, branch
`chat/<topic>`), never switch branches in `FORESKIN-source`. Run git through `sh tools/sgit.sh`.

## Released
**1.0.1 is on Nexus** (2026-11-30, uploaded by the user): FORESKIN (mods/100740), EFT skin "F.O.R.E.S.K.I.N. - Escape From Tarkov Hud" (mods/100741), optional file
"TTW Weapon Icons" on the FORESKIN page. Zips: `HSF_dev_attic/release/1.0.1/`. Built from `chat/release-1.0.1`
(= main 5f99ab4 + dev skin layouts, version strings, READMEs, Nexus texts with the real links).
Checked: the EFT 1.0.1 zip has no `compass/` folder and no `ring.dds`.

## Branches
| Branch | Tip | State |
|---|---|---|
| `main` | c4f2907 | = `chat/todo-1.0.1` (fast-forwarded by the user, 2026-11-30). Start new branches from `main` |
| `chat/todo-1.0.1` | c4f2907 | merged into main (fast-forward) |
| `chat/todo-update` | this commit | TODO updates after the release. Fast-forward `main` here |
| `chat/release-1.0.1` | f821898 | 1.0.1 as published. In `chat/todo-1.0.1` |
| `chat/weapon-icons` | c28f101 | merged into main |
| `chat/rad-ap` | 44d213b | merged into main |
| `chat/prompt-target`, `chat/vanilla-compass`, `chat/info-separator` | | merged into main |
| `chat/preview-tool` | b0833c5 | NOT merged — `tools/preview`: HUD preview in the browser |

Deployed in the dev mods (`HSF_dev_attic/DEPLOYED.txt`): `main @ 5f99ab4`. The shipped skins now hold the user's
in-game layouts, so dev and shipped skins should match apart from later drags.
Git merge does not work in the sandbox (lock files, no unlink): merge file by file with `git merge-file`, then
`git commit-tree -p HEAD -p <other>` + `git update-ref` (see the prompt-target merge commits). A fast-forward of
`main` in `FORESKIN-source` also fails here (git must unlink files) - the user runs it in their own terminal.

## Next steps, in order
1. **User, in their terminal** (`FORESKIN-source`, on main): `git merge --ff-only chat/todo-update`.
2. Answer Ashcrow22 on Nexus: MUX-style weapon icons are in 1.0.1 (vanilla + DLC; TTW as optional file).
3. Decide with the user: merge `chat/preview-tool` or leave it (ask its chat for status first).
4. Prompt roadmap step 2 (Medium), below.
5. Next release: bump `HSF_EDITOR_VERSION` in `editor/src/main.cpp` (still "1.0.1-dev" in the shipped DLL).

## Prompt roadmap ("more than Dynamic Interaction Prompts")
Goal: the thing under the crosshair as data any widget can use, so skins can build their own prompt.
1. **Easy — DONE (mostly tested)**: Tgt* channels (value, weight, value/weight, count carried, over-encumbered if
   taken, stealing, lock level vs Lockpick / Science, key, container empty, actor HP, name / action / key / lock
   text) + example prompt widgets in the Vanilla and EFT skins. Left: check the rows not seen yet (see below).
2. **Medium — NEXT**:
   - compare with what you have equipped: weapon DAM / DPS, armour DT, better / worse arrows (Stewie's Tweaks already
     puts some stats on the prompt - do not duplicate);
   - container loot preview: the first few items inside (name x count) as text channels;
   - icons per interaction type (take, open, talk, pick lock, hack, sit, sleep, drink ...): the game's own art or
     pictures we draw - never DIP's textures.
3. **Hard (now easier)**: a prompt that floats over the object like DIP. TgtScreenX / TgtScreenY already give the
   point above the thing (JG world-to-screen, like the enemy bar), so a skin can do it with widgets today - no DLL
   work needed. Left: test it, smooth / clamp it at the screen edges, an example skin layout, and our prompt stepping
   aside when DIP is installed.

## Tested in game — OK
- chat/rad-ap: Vanilla AP shows ticks locked by RAD hunger/thirst/sleep as red ticks at the left end (user, 2026-11-30).
- EFT widgets with `Immersive=0` are always shown: intended — the player decides per widget with the Immersive
  setting (user, 2026-11-30).
- Nexus: EFT mod renamed to "F.O.R.E.S.K.I.N. - Escape From Tarkov Hud" (user, 2026-11-30; shipped zips keep the
  old wording until the next release).
- Editor stock previews: quest list, subtitles + location (restored), hit indicator pulse, hotkey wheel, stock samples
  drag + snap with blue guide lines, guide lines setting (Centre / Thirds / ...).
- Prompt split (KeyX/Y, NameX/Y, InfoX/Y), info row split (InfoLeft/InfoRight), separator follows InfoY + SepX/Y.
- Editor prompt sample matches the real prompt (separator needed `_HSF+PrmLaySyFix` = -35, see NOTES.md).
- Tgt channels + example rows: VAL/WG, CARRYING, TOO HEAVY, LOCK n / SKILL n (red/green), OWNED. DxTarget no longer
  floods nvse.log. "E)" key label shows again (it was hidden by Dynamic Interaction Prompts).
- Second compass bug fixed (compass was built 18 times by the Loader).

## Deployed but not checked yet
- Tgt rows not seen: NEEDS A KEY / YOU HAVE THE KEY (key-only door), EMPTY (empty container), actor HP
  (TgtHPRatio), TgtScreenX/Y (point above the thing), Tgt widgets in the EFT skin.
- Vanilla compass details: strip scrolls the right way / N is north, no seam at 360, CenterX 146 under the notch,
  people ticks touch the line, hostile red, editor live edit of CenterX / StripY / People size.
- Hotkey wheel ammo-swap icon is grey/white, not HUD coloured — compare with the real wheel.
- Separator: SepHide=1, SepTexture, colour @Bone in EFT; weapons with a DAM row (one separator only — probe found
  info_seperator:0 only, for items).
- `_HSF+PrmLaySyFix` (-35) was measured at 2560x1440 — check another resolution.

## Weapon icons (released in 1.0.1)
- User tested the icons in game: works. Vanilla skin ships [WpnIcon] Enabled=1; EFT skin [WeaponIcon] above the ammo
  count, @Bone. Editor: no hover help for Source= (DLL).
- TTW icons (`ttw/`, optional file): tested in game by the user (2026-11-30). If not done yet: check TTW's rules on
  Fallout 3 derived files.

## Known problems / notes
- Dynamic Interaction Prompts (now off in profile M) moves Info and its lines to x -5000: [Stock.Prompt] and the
  Tgt rows under the prompt do nothing visible with it on. Our prompt work should step aside when DIP is installed.
- The bottle icon on the prompt name line is ySI - Contextual Prompts, not FORESKIN.
- Editor "Show all" shows every Tgt example row at once (ShowWhen ignored) — they pile up in the editor only.
- The editor prompt sample sits at its default place (centre, y 560 + Stock Y), not on the real prompt: Preview.gek
  has no container for it (Info). Could use Info now that DIP is off.
- Separator: the real line is drawn ~35 units higher than its numbers say (cause unknown). Before the rect change the
  pure vanilla line was below the WG/VAL row — ask the user which look is right if it comes up.
- `.git/stale-locks/` fills up with lock files moved by sgit; the user can empty it. `.git/cursor/` is Cursor's
  index — leave it alone.

## Open questions for the user
(none)

## Performance (not started)
- Text widget limit 32 is only the number of registry slots `_t0.._t31` that Loader.gek builds in HSF_Skin (string
  traits must exist in XML before Set/GetUIString work); Text.gek refuses slot > 31. TextTick loops `_tn` (texts
  actually used), not the slots, so empty slots cost ~nothing. The EFT skin is at 30 after the EFT needs row.
  1. Raise to 64: Loader `While iHSFLen < 32` -> 64, Text.gek `> 31` -> 63 and its message, Skin Guide section 12.
  2. Static texts (no `{Channel}`, e.g. `/100`) should not take a slot: TextTick rebuilds them every frame for
     nothing. Register a slot only when the text has holes (_n > 0); frees 3+ in the EFT skin at once.
- Measure: TextTick cost per Text widget per frame (string building + SetUIString every frame even when the value
  did not change) - only write when the string changed? DxSneak walks GetActorsByProcessingLevel 0 every 100 ms.

## Ideas (not started)
- Editor: spread the Tgt example rows in "Show all"; widgets snap to stock samples; grid snap for stock samples;
  snap to the thirds / quarters guide lines.
- Add-on support: Loader looks for `FORESKIN\Widgets\<Type>.gek`, Bar `FillTexture=`, an add-on author guide.

## Reference (details of finished work)
- Tgt channels: Skin Guide section 11; DxTarget.gek. Text `{Channel:N}` decimals. Example widgets [TgtWorth] ...
  [TgtOwned] in both skins: item rows TgtPromptY + 88u / 112u / 136u, lock rows + 92u / 116u, OWNED - 100u.
- Prompt parts: `[Stock.Prompt]` KeyX/Y, NameX/Y (lines y < 20), InfoX/Y (y >= 20), InfoLeftX/Y, InfoRightX/Y,
  SepHide/SepAlpha/SepX/SepY/SepTexture. Real layout logged as "prompt layout: ..." -> `_HSF+PrmLay*` defaults.
- Editor drag samples (EditPv.gek): Crosshair, Prompt (+ key / name / info row / separator / info left / right),
  Messages, Quest, Subtitles, Hotkeys, Location. The DLL saves part drags to the matching [Stock.Prompt] keys.

## chat/sneak-gauge + chat/eft-needs (deployed 2026-12-01, not checked yet)
- EFT sneak gauge: marker slides with SneakMeter (DxSneak, JIP detection values). Bands -100 / -20 / 0 / +100 from
  the first log line; check the "sneak meter: level .. at value .." lines in FORESKIN.log to calibrate.
- EFT needs row (icon, left /100, rate per game hour): text Y offsets, rate after one game hour, GameDaysPassed in a UDF.
- chat/eft-needs holds both; main (a9c0002) not merged in yet (sandbox git merge fails on index.lock).
