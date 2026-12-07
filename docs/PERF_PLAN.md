# FORESKIN performance, round 2 - plan and instructions (branch `chat/perf2`)

**Status 2026-12-07 21:55: done and closed** - WP0, the Recent cap / steps (new, found by WP0), WP2 A, WP1 and DxMarks are
built and tested in game; WP2 B, WP3, WP4 and WP5 were not needed. Results: NOTES "2026-12-07" chat/perf2 sections, TODO
"Performance round 2". The text below is the original plan.

Written 2026-12-07 by the planning chat (Claude Fable 5.2) for the chat that does the coding. Base: `main` fe3fa2d.
Nothing in this plan is built yet. Round 1 is NOTES "2026-12-02 chat/perf" (generated tick scripts, change-gated
DxTarget / DxPrompt / DxWpnIcon, StockTick with fixed paths) - read it first, it is in `main`.

The user asked for "ideas to improve FORESKIN performance", then for this document. He tests in game and reports.
Answer him in Traditional Chinese (CLAUDE.md).

## 0. How to work on this

- Read `CLAUDE.md`, then `docs/TODO.md`, then this file. Make your own worktree for the existing branch:
  `sh tools/sgit.sh worktree add ../FORESKIN-wt/perf2 chat/perf2` (the branch exists and holds this file).
- One work package (WP) = its own commits. Stop after each WP that says **STOP**: the user runs the game, you read
  the numbers, then the next WP is confirmed with him. Do not build WP2 / WP3 before the WP0 numbers are in.
- **Deploy hazard.** `HSF_dev_attic/DEPLOYED.txt` (last lines, 2026-12-06 / 12-07): the dev mods run **chat/condom's
  core** plus S.A.C.K. 1.0.3. `tools/deploy.sh` from a `main`-based worktree would put `main`'s core over it and
  C.O.N.D.O.M. stops working until that chat deploys again. Ask the user before any deploy. For WP0 the bench files
  are not touched by chat/condom (checked: `git diff --stat main...chat/condom` lists no Bench*.gek), so they can be
  copied alone onto the dev mod (back the old ones up to `HSF_dev_attic/incoming/`, add a line to DEPLOYED.txt).
- **Overlap with chat/condom** (not merged, will be FORESKIN 1.4.0). It changes `MarkerTick.gek` (16 lines),
  `Compass.gek` (8), `Loader.gek` (80), `DataStart.gek` (2), `Channels.xml` (+284), `editor/src/main.cpp` (+214) and
  the DLL binary. Before editing one of these, read `git diff main...chat/condom -- <file>` and keep your edit
  small and in another place where you can. `FORESKIN.dll` cannot be merged: after both branches are in `main` it
  has to be built again from the merged `main.cpp`. Say so in TODO when you change `main.cpp`.
- Every changed tick script keeps its old version as `<name>Alt.gek` with the fallback that DataStart / Loader
  already use (a script that does not compile must never leave the HUD without that part).
- `python3 tools/lint/gek_lint.py` before every deploy. The script rules at the end of CLAUDE.md all apply; the
  ones that bit round 1 are repeated in section 7.
- Write what you measure into `docs/NOTES.md` (new heading "2026-12-xx chat/perf2") and keep the TODO section
  "Performance round 2" current. Say exactly what is untested.

## 1. Where it stands (measured)

Last bench runs in the dev `FORESKIN.log` (they match NOTES 2026-12-02 21:13). EFT skin, 56 widgets, Megaton,
55 fps, nothing going on. ms per frame:

| Part | ms a frame | Part | ms a frame |
|---|---|---|---|
| MarkerTick (1.04 a call, every 10) | 0.104 | DxWeapon | 0.023 |
| Data | 0.086 | HoldTick (generated) | 0.023 |
| StockTick | 0.041 | FadeTick (generated) | 0.022 |
| DxTarget | 0.041 | TextTick (generated, 0.082 a call, every 6) | 0.014 |
| DxArmor | 0.037 | DxWpnIcon | 0.013 |
| ChangeTick (generated) | 0.037 | DxPrompt | 0.011 |
| DxNeeds | 0.025 | EnemyB, DxBreath, DxSneak, Hotkey, DxDT, DxExplosive, EditTick, Preview | 0.006 - 0.010 each |

**Total 0.538 ms = 3.0 percent of the frame** (18.0 ms). In combat 0.73 ms. An empty UDF call costs 0.0055 ms, so
about 0.10 ms of the total (19 every-frame parts) is the price of being called at all.

So the average is small. A script-only round 2 can win about 0.2 to 0.3 ms at most. The reasons to do it anyway:

1. **Nothing added since 2026-12-02 has been measured.** `Bench.gek`'s list has 22 names and stops at round 1.
   Not in it: `DxFloat`, `DxPosture`, `DxAmmo`, `DxClock` (all every frame, DataStart's list), the foreign-HUD tick
   (`ForeignTick` or the generated `zGenForeign<n>`), `OverlayTick` (overlay mode), S.A.C.K.'s `SACK\Tick.gek`
   (every frame, game AND menu mode), and on chat/condom `DxBody`, `DxMarks`, `DxSuit`, `DxView`, `StateTick`.
2. **Every bench so far was taken inside Megaton / Brass Lantern.** MarkerTick scans statics around the player; in
   the open wasteland that list is much longer (see WP2). Never measured.
3. **Only script time has ever been measured.** What the game spends on FORESKIN's tiles (trait updates when a
   channel changes, drawing) is unknown.
4. **Only the quiet path is measured** (Bench calls a part again and again in one frame). One-off costs - a
   container opening with S.A.C.K., a weapon swap, a new prompt - are not.

## 2. What the code already does (do not redo)

Checked in `main` on 2026-12-07:

- `DxClock.gek` (446 lines, every frame): all its strings (date, place names) are made only when the game minute
  changes or on an arrival. What runs every frame is float work only, roughly 35 commands. Unmeasured.
- `DxAmmo`, `DxWpnIcon`, `DxTarget`, `DxPrompt`: return early unless their ref / state changed (AuxVar refs).
- `DxFloat`: no strings on the per-frame path (paths are built only when the prompt type changes).
- `DxPosture`: floats only, returns when the animation is at rest.
- Compass markers: the tile's `x` comes from its bearing `_b` minus the live `_HSF+PlayerHeading` **in XML**
  (`Compass.gek`, `_d` -> `_w` -> `x`). They already turn smoothly between MarkerTick runs. What MarkerTick
  does every 10 frames is find the things and write bearing, picture and distance text.
- The editor DLL does almost nothing per frame while the editor is closed (one cached script expression).

Two things from the first idea list were wrong and are corrected here: DxClock's string work is already gated,
and marker positions are already XML-driven.

## 3. Goals

Targets, to be revised once WP0 has numbers:

- T1 quiet (Megaton, EFT skin, S.A.C.K. installed): all parts counted, new ones included, at or under the old
  0.54 ms a frame.
- T2 open wasteland: no single callback call over 0.5 ms (today MarkerTick is 1.04 ms a call in Megaton already).
- T3 in combat and right after it: at or under 0.8 ms a frame with the new parts counted.
- T4 `FORESKIN.log`: one previous session kept, the rest gone; a normal session at default settings under about
  200 lines.

Not goals: changing how anything looks or behaves, new skin keys, a native data layer (WP5 is a note only).

## 4. Work packages

### WP0 - Bench v2: measure what is not measured (first, STOP after it)

Files: `Bench.gek`, `BenchPath.gek`, new `Bench*.gek` helpers, `DataStart.gek` (one string), `Hotkey.gek` untouched
(Ctrl + FORESKIN key already restarts the bench). All of it behind `[Debug] Bench=1` as today.

a. **The parts list comes from what was registered, not from a literal.** In `DataStart.gek`'s `ForEach` build a
   `|`-list of the names it really started (`DxFoo` or `DxFooAlt`) and store it in a root string channel (suggest
   `_HSF+SysParts`; declare it in `Channels.xml` the way the other `Sys*` text channels are, never empty - see
   DxAmmo's comment about empty strings). `Bench.gek` appends that list to its own (Loader-registered ticks stay
   literal: they have Debug keys and the generated-driver logic). Result: parts another branch adds to DataStart's
   list are benched without touching Bench again. chat/condom changes 2 lines in DataStart - keep yours apart.
b. **Foreign tick.** Read `Foreign.gek` lines 170-285: it registers either a generated `zGenForeign<n>.gek` or
   `ForeignTick.gek`, and nothing when the skin has no `[Foreign.*]`. Bench the one that runs (`HSFFgn/_n` > 0).
c. **Add-on ticks.** If `IsComponentLoaded "HUDMainMenu/HSF_Root/SACK"`: bench `SACK\Tick.gek` (label it "game and
   menu mode"). Same pattern for `CONDOM\Tick.gek` once that exists in the tree. In overlay mode: `OverlayTick`.
d. **MarkerTick by section** (new `BenchMarkers.gek`, called once per run like BenchPath; 30 ms loop each, log
   microseconds and the list sizes):
   - `GetActiveObjectives` + `GetObjectiveTeleportLinks` for the active quest,
   - `GetCompassTargets`,
   - `Player.GetRefsInCell cell 28 2 0 2100 90` (doors) - log `Ar_Size`,
   - `Player.GetRefsInCell cell 32 5 0 20000 90` (statics, for map markers) - log `Ar_Size` AND how many pass
     `IsMapMarker`,
   - the same call with a base-form filter: `... 32 5 0 20000 90 MapMarker` - log `Ar_Size` (must equal the
     IsMapMarker count above; see WP2 for where this form comes from),
   - `GetRefsInCell (GetWorldspacePersistentCell world) 32 0 1 0 0 MapMarker` (exterior only) - log `Ar_Size`,
   - one `MarkerSlot.gek` call (slot 0, then restore),
   - `CompileScript "FORESKIN\MarkerSlot.gek"` alone (is the repeat call free?).
e. **What one log line costs**: 20 x `WriteStringToFile "Data/Config/FORESKIN/bench_scratch.txt" 0 "x"` timed
   (mode 0 keeps the file one line long). Log "one log line costs N ms".
f. **Channel fan-out**: what a changing channel costs in trait updates. For `_HSF+PlayerHeading`, `_HSF+HPRatio`,
   `_HSF+AmmoClip`: loop `SetUIFloat` with two alternating values for 30 ms (put the old value back after), against
   the same loop writing an unchanged value, and against a trait nobody reads (a new `HSFReg` trait, see section 7
   on names). If "changing" costs the same as "unchanged", the game defers the update and this probe says
   nothing - log that and move on.
g. **Drawing, A/B in one session**: add steps that measure the average frame over 3 s four times, A B A B, where
   B hides FORESKIN's drawing. Find a safe switch first (in overlay mode `HSF_Root/visible` is an expression and
   a SetUIFloat on it does not stick; an existing hide trait or `HSF_Skin`'s visibility may be the place) and
   restore it afterwards, also when the bench is interrupted by a load. Tell the user to stand still and not
   touch the mouse while the message is up. Log each of the four numbers; under 0.3 ms difference = "not
   measurable", do not chase it.
h. **One-off costs**, only while Bench=1, with `GetTimePlayed 0` before / after and a log line when over 2 ms:
   S.A.C.K. open -> "first frame of the grid ran through" (`Tick.gek` 315 .. 645: Fill + Build + BuildGrid),
   `DxWpnIcon` on a weapon change, `DxTarget` / `DxPrompt` on a new target, `Loader` in all, `Gen` in all.
   S.A.C.K. files are the add-on's: keep the timing lines tiny, and note that a S.A.C.K. release is needed only if
   something there is then changed.

The bench total line should then list three sums: every-frame parts, parts with an interval, add-ons.

**STOP.** Ask the user to run, with the EFT skin and Bench=1, Ctrl + FORESKIN key once in each place (section 5).
Then write the table into NOTES and decide WP2 - WP4 with him.

### WP1 - the log (independent of the numbers; can be done while waiting)

Facts: every `WriteStringToFile ... FORESKIN.log` uses append; nothing ever truncates it. The dev log is 3.7 MB,
49,099 lines, 300 "==== FORESKIN" headers. Users' logs grow the same way. `FORESKIN_editor.log` (DLL, opened "a")
is 842 KB. Boot's comment says why lines are written before each step: after a crash the last line names it - so
the file must not be emptied by a script at start (the user restarts, the evidence is gone).

a. **Rotation in the DLL**, in `NVSEPlugin_Load` before anything is written: move `Data\Config\FORESKIN\FORESKIN.log`
   to `FORESKIN.prev.log` (`MoveFileExA` with `MOVEFILE_REPLACE_EXISTING`), and `FORESKIN_editor.log` to
   `FORESKIN_editor.prev.log`, then open the editor log as today. A failed move is not an error: carry on
   appending. Keep it in one small function (chat/condom also edits `main.cpp`). Build per CLAUDE.md "Building the
   editor DLL"; bump `HSF_EDITOR_VERSION` only with the release.
   UNTESTED and to check in game: under Mod Organizer 2 both files end up in `overwrite/config/FORESKIN` (not in
   the real Data folder), and a second game start leaves exactly one `.prev.log`.
   README + Nexus texts: "after a crash send FORESKIN.log; if you started the game again since, FORESKIN.prev.log".
b. **Quiet by default.** New `[Debug] Verbose=0` in `FORESKIN.ini` (dev ini: 1), read once in Boot into a channel
   (suggest `_HSF+SysVerbose`). Lines written while playing are skipped unless it is 1. The check goes inside the
   branch that already exists for the event, so it costs nothing per frame. Sites in `core` (line numbers of
   `main`): DxAmmo 42, DxArmor 37 / 84, DxBreath 32, DxClock 322, DxDT 32 / 43, DxExplosive 31 / 46, DxHud 33,
   DxNeeds 33 / 117 / 126, DxSneak 76, DxWeapon 48, DxWpnIcon 121 / 122, StockTick 112 / 511 / 591 (and the Sv_Construct
   that builds the "prompt probe" text at 99 - skip building it too), EditTick 540 (the "edit: cursor" line every
   90 frames while editing: 5,400 lines in the dev log). The `...Alt.gek` copies have the same lines.
   Always written, whatever Verbose says: Boot, Loader, DataStart, Gen, Addons, every "did not compile" /
   fallback / error line, bench lines.
   S.A.C.K. (`sack/`: Tick 315 / 645 / 735, Fill 596 and the per-item line at 741, Open 35, TickMouse, the "build
   step" lines of Build and BuildGrid - 15,381 of the dev log's 49,099 lines start with "sack:"): same switch. Read it so that an older FORESKIN without the
   channel still logs (a missing trait does not read as 0 - Boot's overlay check relies on a negative value;
   verify what `GetUIFloat` returns for a missing root trait and write the test accordingly). This is a S.A.C.K.
   change: it ships with the next S.A.C.K. version, tell the user.

### WP2 - MarkerTick: scan less, make fewer strings (after WP0 d; the biggest known single cost)

What it does today, every 10 frames (`MarkerTick.gek`, 200 lines): active quest objectives and their teleport
links; `GetCompassTargets`; doors via `GetRefsInCell cell 28 2 0 2100 90`; map markers via
`GetRefsInCell cell 32 5 0 20000 90` - that is **every static** within 20,000 units in the front half-circle,
each checked in script with `GetDisabled` and `IsMapMarker`; then `MarkerSlot.gek` per marker.

`MarkerSlot.gek` per marker and call: two string parameters (path, picture file), a local path string, picture
path built by the caller (`sHSFTex + $type + ".dds"`), `Sv_Construct` for the distance, `SetUIString filename`
every time. That is 4 to 6 new string vars per marker per run - the thing NOTES 2026-12-02 20:26 found to cost
about 37 microseconds each during and after combat.

Step A - cheap, same behaviour:
- Add the base-form filter so the game returns map markers only: `... 32 5 0 20000 90 MapMarker`. Seen in an
  installed mod: Modern Minimap, `WorldMap/BuildMarkerArray.gek` line 23:
  `GetRefsInCell rCell 32 0 1 0 0 MapMarker` with `rCell = GetWorldspacePersistentCell rWorldSpace`.
  UNTESTED with depth 5 from the player's own cell - WP0 d compares the counts. If they differ, use the
  persistent-cell form (all map markers of the worldspace) and filter by distance yourself, cached as in step B.
- `MarkerSlot`: no string parameters. Pass the slot number and a picture number; build paths inside the command
  arguments (`SetUIFloat (sHSFPath + "/M" + $n + "/_b") v` style is cheap, a `Let` into a fresh local is not -
  NOTES 2026-12-02 21:05). The compass path itself can live in a string trait read once per MarkerTick run.
- Write `filename` only when the slot's picture changed, the distance text only when the rounded number changed:
  two new traits per slot, declared in `Compass.gek`'s injected XML (M tiles have `_b _c _q _p _v _d _w _pd _ox`,
  D tiles `_b _c _q _v _r _pd _ox _rh _oy _d _w`; suggest `_ti` and `_dn`, start -1). New traits appear at the
  next game start (the skin is built once per session).
- The clearing loop at the end writes `_v 0` to every unused slot on every run: clear only from the new count up
  to the last run's count (`HSFReg/_mu` already holds it).

Step B - only if step A leaves a run over about 0.3 ms outdoors:
- Doors and map markers do not move. Keep their refs in temporary AuxVar lists on the player (pattern: DxClock's
  `*HSFClkP` with an index; e.g. `*HSFMkDoor`, `*HSFMkMap`) and scan again only when the player's parent cell
  changed, after a load, when the compass widget changed, or every 3 s. Scan without the 90 degree limit then
  (check how GetRefsInCell takes "no angle limit"), and apply the old limits (2,100 / 20,000 units, +-90 degrees,
  disabled, `GetMapMarkerVisible`) per run on the cached refs so what shows is the same.
- Quest targets the same way if WP0 d says the objective calls are slow: cache key = active quest + objective
  ids + cell.
- People (`GetCompassTargets`) stay as they are, every run.
- Slot order today: quest, people, doors, map markers, first come first served up to `MarkerCount` (24 in both
  shipped skins). Keep that order and that priority.

Old script kept as `MarkerTickAlt.gek` / `MarkerSlotAlt.gek`, picked by Loader when the new one does not compile.
To check in game: markers for quest, people (hostile colour), doors, places; distance numbers and their rows;
`MarkerTextures=vanilla` (the "@" branch) and a skin with `DistanceSize=0` (Vanilla skin); interior and exterior;
walking through a cell border; fast travel.

### WP3 - call less often (after WP0; small and safe, expect about 0.1 ms)

- **Slower interval for parts that only follow events.** Read each part before deciding. Rule: a part that
  mirrors something that moves or fades every frame, or that animates by frame time, stays at 1; a part that
  reads a state that changes on an event goes to 6. From reading: DxWeapon, DxArmor, DxNeeds (0.085 ms together)
  are event-like; DxAmmo and DxWpnIcon are, but already cost little; DxDT follows a stock picture's alpha - look
  first; DxExplosive, DxBreath, DxPosture, DxFloat, DxTarget, DxPrompt stay at 1. Keep `Bench.gek`'s interval
  list in step (or better: store the interval with the name in the WP0 a list).
- **DxClock**: if WP0 says more than about 0.02 ms a frame, split it: the clock, the arrival checks and LocAge
  every 6 frames, the wheel animation in its own every-frame part that returns at once unless `SysClkAct` is 1.
  Check how the skins use `LocAge` first (a fade driven by it would step at 10 a second).
- **Data.gek**: `IsModLoaded "RAD.esp"` runs twice a frame and `GetFormFromMod "RAD.esp" "ADD"` up to twice.
  Work both out once in DataStart (a `Sys` channel for the flag, an AuxVar ref for the form) and read those.
- Interval callbacks registered together fire in the same frame. If `SetGameMainLoopCallback` has no way to
  offset them, leave it - at these sizes it does not matter.
- Not worth it: taking EditTick / Preview out of the loop while the editor is closed (0.012 ms together, and the
  editor's start-up order is easy to break).

### WP4 - only if a WP0 number says so

| WP0 finding | Then |
|---|---|
| `SACK\Tick` quiet over 0.03 ms | Order its early-outs: `_rf` -> `CompileScript "FORESKIN\LibFollow.gek"` + Call runs every frame; follow the frame only when it moved or the editor is open |
| zGenText in combat still near 0.15 ms a frame | The game-string texts (Rad label / value, EnemyName, XP, Sneak): compare a number first (ref, value) and read the string only when it changed |
| A S.A.C.K. open over about 8 ms | Spread Fill / Build over two or three frames, or build cells once and only refill |
| PlayerHeading fan-out large (tens of microseconds per change) | 24 marker tiles + 24 distance tiles + the compass letters all recompute on every turn; consider a lower default `MarkerCount`, or one moving parent tile for the letters |
| Drawing A/B over 0.5 ms | Find which widgets: hide groups in turn (Debug keys), count tiles per widget in `Config\FORESKIN\Generated\skin.xml`, cut shadow / plate tiles that are not visible |
| One log line over 0.3 ms | Check nothing logs while playing at Verbose=0 (WP1 b), S.A.C.K. included |
| New strings per call in combat for any new part (the "string id a -> b" column) | Same cure as round 1: no fresh string locals on the per-frame path |

### WP5 - a native data layer in FORESKIN.dll (note only; do not start without the user saying so)

The only step that changes the order of magnitude: reading the values and writing the traits in C++ removes
most of the 0.5 ms and the slow-string state with it. Today the DLL reaches the game only through compiled
script expressions (`g_br`, `RunScript`, `ReadNumber`) plus three addresses (player, interface manager,
renderer); `nvse_min.h` is 81 lines. A data layer needs real game structures (actor values, the tile tree) -
the decompiled source is on the user's computer (`fnv_src/fnv_decomp`). Cost: crashes instead of a missing HUD
part when something is wrong, more code to keep, and the .gek layer has to stay as the fallback (FORESKIN works
without the DLL today - check that this is still wanted). Reason to start: FORESKIN over 1 ms a frame in a
normal scene after WP0 - WP3, or C.O.N.D.O.M. adding more than 0.5 ms. First candidate: MarkerTick (pure data
gathering, no layout).

## 5. What the user runs (give him this list in Chinese)

Dev `FORESKIN.ini`: `Bench=1`, EFT skin, S.A.C.K. installed. In each place press Ctrl + the FORESKIN key (F11),
wait for the "FORESKIN bench: x ms a frame" message, then go on:

1. Megaton, standing still (compares with 2026-12-02).
2. Open wasteland, outside, looking at the horizon with several map markers on the compass.
3. In a fight with an enemy health bar showing.
4. Ten seconds after that fight.
5. Sneaking near people.
6. Crosshair on a container with S.A.C.K.'s grid open; then open three or four containers of different sizes.

Then send `FORESKIN.log` (overwrite/config/FORESKIN). Set `Bench=0` again afterwards.

## 6. Done means

- WP0: the six runs are in NOTES as a table, with a short "what is expensive" paragraph, and the targets in
  section 3 are confirmed or changed.
- Each later WP: bench before / after from the same place, the in-game checks listed in the WP confirmed by the
  user, `...Alt.gek` fallback in place, NOTES + TODO written, changelog line for the next release.
- Merging into `main`, packaging and uploading are the user's.

## 7. Traps that are already known

- **Trait names collide silently.** Round 1 added `_bw` to Text.gek; Frame.gek already had a `_bw` and every
  anchored text sat in the wrong place (TODO "CAUSE FOUND 22:4x"). Before adding a trait, grep the name in
  `core/NVSE/user_defined_functions/FORESKIN/*.gek` and `core/menus`.
- A string var as an argument needs parentheses: `SetUIString "path" (sVar)`.
- Do not name locals like console commands or their aliases (`fW`); a script then fails to compile without a
  line in nvse.log. Generated scripts use the `HG` prefix.
- `Sv_Destruct` takes at most 9 names; no negative literals as arguments (`(0 - n)`); no `;` inside a string.
- Never let a `While` run zero times in a widget script called from the Loader's `ForEach`.
- In and after combat a new string var costs about 37 microseconds instead of 1.5: a local's first assignment
  in a call, `GetUIString` / `Sv_Construct` results, `Ar_List`, string parameters. A path built inside a
  command's argument and `Let` into a var that already holds a string stay cheap.
- XML and DLL changes need a game restart; the skin is built once per game session.
- The bench measures the quiet path. A part that only looks cheap because nothing changed is the reason for
  WP0 h.

## 8. Open questions for the user

1. Base: `chat/perf2` starts from `main`. Is that right, or should the work sit on top of chat/condom (then it
   ships with 1.4.0 and there is nothing to merge twice)?
2. May the dev mods be switched to a `main`-based core for the test runs, or should only the bench files go onto
   the build that is deployed now?
3. Does the result go out as 1.3.2 or wait for 1.4.0?
