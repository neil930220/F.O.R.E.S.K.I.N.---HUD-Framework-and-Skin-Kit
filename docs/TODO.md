# TODO / status (2026-11-30)

## Deployed in the dev mods, waiting for the user's in-game test
- Editor preview of the stock HUD parts ("Show all widgets while editing"):
  - quest sample: 4 objectives with checkboxes (checkboxes raised to line up with the text — check), completed line;
  - subtitle + location samples restored (an earlier edit had deleted them) — user confirmed they are back;
  - hit indicator sample pulses (1.6 s loop) with a small "Hit indicator" label;
  - hotkey sample = the game's hot-key wheel (7 slots from HotKey.xml + ammo-swap icon, slot 1 selected).
    The ammo-swap icon shows grey/white, not HUD coloured — compare with the real wheel in game.
- Stock samples snap like widgets (PvSnap.gek: screen, widgets, other samples; blue guide lines) — user: works.
- Editor guide lines (Settings > Editor > Guide lines: Off / Centre / Thirds / Quarters / Eighths, default Centre;
  `[General] Guides=` in FORESKIN.ini). Only Centre is also a snap line.
- Prompt split: `[Stock.Prompt]` KeyX/KeyY, NameX/NameY, InfoX/InfoY on top of X/Y. Key = the text_box hotrect
  (its box moves, text/label follow), name = Info lines with y < 20, info = y >= 20 (VAL/WG, lock, owner).
  Editor: separate samples "Prompt: key / name / info", whole "Stock: Prompt" grabbed between them.
  The user has dragged parts in the EFT dev skin (InfoY -100.5 ...) so the drag + save works; the real prompt
  (with Dynamic Interaction Prompts off) still to check with non-zero offsets.

- Weapon icons (branch chat/weapon-icons, NOT deployed, UNTESTED): DxWpnIcon.gek, Icon Source=WpnIcon/WpnIconFlip,
  267 icons + 14 type pictures in core/textures/FORESKIN/Weapon, Vanilla skin [WpnIcon] (Enabled=0). Check in game:
  log lines "weapon icon (by EditorID)", picture changes when switching weapons, MUX-pack icon used when there is no
  FORESKIN one, type picture for a mod weapon, editor preview sample. Then: EFT skin placement? reply to Ashcrow22.
  Editor: no hover help for Source= yet (DLL); the Texture field shows nothing for a Source icon.

## Known problems
- Real prompt with DIP off: the "E)" key label is missing. Not changed by the split; maybe Proton/Steam Input makes
  the game think a controller is connected (`_Has360Controller`) — check the controller button image too.
- An item icon (bottle) is drawn over the prompt's name line — not from FORESKIN (no image in Info). Find the mod.
- Dynamic Interaction Prompts moves Info and its lines to x -5000; with it on, [Stock.Prompt] does nothing visible.

## Next release 1.0.1
- After the user's test: `python3 tools/package.py 1.0.1`, update README / Skin Guide changelog, Nexus texts.
- The EFT dev skin has the user's in-game layout edits (stock parts moved, prompt parts) — ask whether they go
  into the shipped EFT skin.
- The EFT dev folder still has old `textures/FORESKIN/Skins/EFT/compass/*` and `ring.dds` (MUX-derived, removed from
  the release) — the user should delete them; check the uploaded EFT zip has no `compass/` folder.

## Open questions for the user
- EFT widgets with `Immersive=0`: always shown on purpose? (affects the EFT page wording)
- Player Limb HUD link; fill `LINK-TO-THE-EFT-PAGE`, `LINK-TO-THE-FORESKIN-PAGE`, `LINK-TO-PLAYER-LIMB-HUD`.
- One EFT name everywhere ("FORESKIN EFT skin" on Nexus vs "EFT HUD - a F.O.R.E.S.K.I.N. Skin").

## Ideas (not started)
- Prompt beyond DIP (proposed, waiting for the user's pick):
  1. easy: crosshair-target channels for any widget — value/weight ratio, count already carried, lock level vs
     Lockpick (terminal vs Science), owned/steal warning, overencumbered-if-taken; prompt widget examples per skin.
  2. medium: compare with equipped (DAM/DPS, DT; Stewie's Tweaks already shows stats), container loot preview,
     icons per interaction type (own or game art only — not DIP's).
  3. hard: prompt floating over the object (world-to-screen in the DLL).
  Our prompt should step aside when DIP is installed.
- Editor: widgets also snap to the stock samples; grid snap for stock samples; snap to thirds/quarters guides.
- Add-on support: Loader looks for `FORESKIN\Widgets\<Type>.gek`, Bar `FillTexture=`, an add-on author guide.
