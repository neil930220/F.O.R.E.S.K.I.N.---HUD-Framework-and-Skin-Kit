# TODO / status (2026-11-30, end of the long prompt chat)

Start here in a new chat: read CLAUDE.md, then this file. Work in your own worktree (`FORESKIN-wt/<topic>`, branch
`chat/<topic>`), never switch branches in `FORESKIN-source`. Run git through `sh tools/sgit.sh`.

## Branches
| Branch | Tip | State |
|---|---|---|
| `main` | = prompt-target | **start new branches here** (fast-forwarded to prompt-target 2026-11-30) |
| `chat/prompt-target` | = main | done: info-separator + vanilla-compass + Tgt work, all in main. Deployed. |
| `chat/info-separator` | 94509b1 | merged into prompt-target (via vanilla-compass) |
| `chat/vanilla-compass` | bb1b251 | merged into prompt-target |
| `chat/weapon-icons` | (see log) | main merged in (2026-11-30 22:4x); NOT merged into main — weapon icons from game meshes, WpnIcon channels, Icon Source=. Untested in game |
| `chat/preview-tool` | b0833c5 | NOT merged — `tools/preview`: HUD preview in the browser |

Deployed in the dev mods (`HSF_dev_attic/DEPLOYED.txt`): `chat/prompt-target @ 37f999c` (+ skin-only commits).
Git merge does not work in the sandbox (lock files): merge file by file with `git merge-file`, then
`git commit-tree -p HEAD -p <other>` + `git update-ref` (see the prompt-target merge commits).

## Next steps, in order
1. ~~Merge `chat/prompt-target` into `main`~~ — done (fast-forward).
2. Decide with the user: merge `chat/weapon-icons` and `chat/preview-tool` (ask their chats for status first).
3. **Release 1.0.1** — PACKAGED on `chat/release-1.0.1` (2026-11-30): dev skin layouts taken into core/ and eft/, Boot.gek says 1.0.1, README / EFT README changelog, Nexus texts + upload fields + changelog; zips copied to `HSF_dev_attic/release/1.0.1/`. User uploads by hand. Editor DLL unchanged (still reports "1.0.1-dev"). Nexus: FORESKIN = mods/100740, EFT = mods/100741 (filled in nexus/). Old plan: `python3 tools/package.py 1.0.1` from the merged main; README + Skin Guide changelog;
   Nexus texts (new: prompt parts, Tgt channels, guide lines, compass strip, separator keys).
   - Ask: do the user's in-game layout edits in the dev EFT / Vanilla skins go into the shipped skins?
     (stock parts moved, prompt part offsets, Tgt rows). The repo skins hold the clean versions + Tgt examples.
   - The EFT dev folder still has old `textures/FORESKIN/Skins/EFT/compass/*` and `ring.dds` (MUX-derived) — the user
     deletes them; check the uploaded EFT zip has no `compass/` folder.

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
- Editor stock previews: quest list, subtitles + location (restored), hit indicator pulse, hotkey wheel, stock samples
  drag + snap with blue guide lines, guide lines setting (Centre / Thirds / ...).
- Prompt split (KeyX/Y, NameX/Y, InfoX/Y), info row split (InfoLeft/InfoRight), separator follows InfoY + SepX/Y.
- Editor prompt sample matches the real prompt (separator needed `_HSF+PrmLaySyFix` = -35, see NOTES.md).
- Tgt channels + example rows: VAL/WG, CARRYING, TOO HEAVY, LOCK n / SKILL n (red/green), OWNED. DxTarget no longer
  floods nvse.log. "E)" key label shows again (it was hidden by Dynamic Interaction Prompts).
- Second compass bug fixed (compass was built 18 times by the Loader).

## Deployed but not checked yet
- chat/rad-ap: Vanilla AP shows ticks locked by RAD hunger/thirst/sleep as red ticks at the left end (Pips overlay with Reverse=1).
- Tgt rows not seen: NEEDS A KEY / YOU HAVE THE KEY (key-only door), EMPTY (empty container), actor HP
  (TgtHPRatio), TgtScreenX/Y (point above the thing), Tgt widgets in the EFT skin.
- Vanilla compass details: strip scrolls the right way / N is north, no seam at 360, CenterX 146 under the notch,
  people ticks touch the line, hostile red, editor live edit of CenterX / StripY / People size.
- Hotkey wheel ammo-swap icon is grey/white, not HUD coloured — compare with the real wheel.
- Separator: SepHide=1, SepTexture, colour @Bone in EFT; weapons with a DAM row (one separator only — probe found
  info_seperator:0 only, for items).
- `_HSF+PrmLaySyFix` (-35) was measured at 2560x1440 — check another resolution.

## Weapon icons (chat/weapon-icons) - untested
- Check in game: FORESKIN.log "data part DxWpnIcon started" (or the Alt), "weapon icon (by EditorID) for
  [|WeapNV9mmPistol|3] -> [FORESKIN\Weapon\Right\WeapNV9mmPistol.dds]" (empty EditorID = GetEditorID gives nothing;
  empty path = FileExists not relative to Data), picture changes with the weapon, a mod weapon gets its type picture
  (or its MUX-pack icon), editor "Show all" sample with no weapon out.
- Vanilla skin [WpnIcon] ships Enabled=0 (the dev Vanilla skin.ini has it Enabled=1 for the test - set it back or
  keep the user's choice). EFT skin: [WeaponIcon] above the ammo count, @Bone, enabled (repo + dev).
  Editor: no hover help for Source= (DLL).
- User tested the icons: works (2026-11-30). TTW icons added as ttw/ (optional file) - untested in game. Before
  uploading it: check TTW's rules on Fallout 3 derived files; Nexus optional file + page text.
- Then answer Ashcrow22 on Nexus (asked for MUX-style weapon icons).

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
- EFT widgets with `Immersive=0`: always shown on purpose? (affects the EFT page wording)
- Player Limb HUD link; fill `LINK-TO-THE-EFT-PAGE`, `LINK-TO-THE-FORESKIN-PAGE`, `LINK-TO-PLAYER-LIMB-HUD`.
- One EFT name everywhere ("FORESKIN EFT skin" on Nexus vs "EFT HUD - a F.O.R.E.S.K.I.N. Skin").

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
