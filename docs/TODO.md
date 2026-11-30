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

- Prompt separator (branch chat/info-separator, UNTESTED in game): `template_info_seperator` is now a rect with
  HSF_IS (game line) / HSF_ISC (SepTexture) children, like the crosshair. `[Stock.Prompt]` SepHide, SepAlpha,
  SepX/SepY (on top of InfoX/InfoY - before this the line stayed put when InfoY moved the WG/VAL text), SepTexture;
  colour/alpha follow the prompt. Editor 1.0.1-dev: Stock HUD > Prompt has the separator fields. Check: line
  still drawn with Hide off, follows InfoY in the EFT dev skin (InfoY -100.5), SepHide=1, colour = @Bone,
  weapons (DAM / WG / VAL, more than one separator?).
- Prompt info row split (same branch, UNTESTED): `[Stock.Prompt]` InfoLeftX/Y (WG label+value), InfoRightX/Y (VAL),
  on top of InfoX/Y. StockTick.gek tags justify_left_text:0/1 and justify_right_text:0/1 with `_hg` 1 / 2 by
  comparing their x (smaller x = left); StockText.xml adds the container's _plx/_ply or _prx/_pry. StockTick also
  copies the real layout (name, separator, label/value x, row y) into `_HSF+PrmLay*` and logs "prompt layout: ..."
  - read that line from FORESKIN.log after the first test and put the numbers in Channels.xml as defaults.
  Editor sample now = the real layout (name y 2 like the game, not -23; separator image; WG / VAL as 4 tiles);
  new drag samples "Prompt: info row / separator / info left / info right" (EditPv 7..12, DLL kPartX/Y).
  Check: log line, groups move alone, sample matches the real prompt, drag + save of each new sample, separator
  drag box position (guessed: sep y - 25, 40 high).

- Vanilla compass (branch chat/vanilla-compass, UNTESTED): CompassStrip StripTexture (game strip
  glow_hud_comp_direction_strip scrolled as 3 copies, _pd/_ox like letters), CenterX, MarkerPeopleSize/Y (MarkerSlot
  sets per-kind size/y/_ox when a slot changes kind, from _ms#/_my#/_mo# on the compass rect), vanilla marker
  pictures centred on their drawing (0.29 / 0.27 of the width - also moves EFT markers a little). Vanilla skin 1.3:
  Fov 121.29, CenterX 146 (the bracket notch - guessed from the user's vanilla screenshot, a hostile tick under it),
  markers 32 / people 16 at y 17. Quest / place icons sit higher than the game's (y 38, the game hangs them ~20 px
  under the line) because the skin's compass is 26 px lower than the probe and they would leave the screen.
  Check: strip scrolls the right way and N is north (compare a cardinal with the map), no seam at 360, CenterX,
  people ticks touch the line, hostile red, editor live edit of CenterX / StripY / People size.
- Second compass on screen (user 21:28 / 21:36): NOT the game's - Generated/skin.xml showed HSF_Compass built 18-19
  times in one load (a zero-run letters While inside Compass.gek, called from the Loader's ForEach); the editor drag
  moved one copy, the rest stayed. Fixed with If iHSFCount > 0. The probe added to StockTick had a ';' in a string
  and broke its compile (stock parts did not move in that session) - removed. template_compass_window x -5000 /
  alpha 0 kept (harmless). DxTarget.gek (chat/prompt-target)
  floods nvse.log with GetBaseObject / GetPos errors on an invalid ref - tell that chat.

## Known problems
- Real prompt with DIP off: the "E)" key label is missing. Not changed by the split; maybe Proton/Steam Input makes
  the game think a controller is connected (`_Has360Controller`) — check the controller button image too.
- An item icon (bottle) is drawn over the prompt's name line — not from FORESKIN: it is ySI - Contextual Prompts
  (enabled in the user's profile).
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
- Prompt beyond DIP:
  1. DONE on branch chat/prompt-target (2026-11-30). Tested in game OK: VAL/WG, CARRYING, TOO HEAVY, LOCK/SKILL
     colour, OWNED, editor sample separator (PrmLaySyFix). Not seen yet: NEEDS A KEY / YOU HAVE THE KEY, EMPTY,
     actor HP, TgtScreenX/Y. Was: DxTarget.gek -> Tgt* channels (Skin Guide section 11),
     text channels TgtName/TgtAction/TgtKey/TgtLockText, `{Channel:N}` decimals in Text, TgtScreenX/Y (floating)
     and TgtPromptX/Y (under the game's prompt). Example widgets [TgtWorth] ... [TgtOwned] in both skins
     (rows at TgtPromptY + 128u / 146u / 164u, OWNED at - 76u) — positions still to tune in game.
  2. medium: compare with equipped (DAM/DPS, DT; Stewie's Tweaks already shows stats), container loot preview,
     icons per interaction type (own or game art only — not DIP's).
  3. hard: prompt floating over the object (world-to-screen in the DLL).
  Our prompt should step aside when DIP is installed.
- Editor: widgets also snap to the stock samples; grid snap for stock samples; snap to thirds/quarters guides.
- Add-on support: Loader looks for `FORESKIN\Widgets\<Type>.gek`, Bar `FillTexture=`, an add-on author guide.
