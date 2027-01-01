# F.O.R.E.S.K.I.N. — working notes for any Claude chat

F.O.R.E.S.K.I.N. (Fallout Overlay Rendering Engine & Skin Kit, INI-Native) is a HUD framework for Fallout: New Vegas / TTW
by **ImBald** (Nexus). A skin is a plain `skin.ini`; NVSE scripts build the widgets at load time; an in-game editor
(ImGui DLL) edits skins live. Released on Nexus as two mods: **FORESKIN** (framework + Vanilla skin, newvegas/mods/100740) and
**F.O.R.E.S.K.I.N. - Escape From Tarkov Hud** (the EFT skin, newvegas/mods/100741), plus the addon pages **S.H.A.F.T.** (100823), **B.O.N.E.R.** (101020), **S.A.C.K.** (100857) and **B.A.N.K.** (101095).
Next: FORESKIN 1.4.5 (hotfix: the compass has its marks again), packed 2026-12-26, NOT uploaded yet: HSF_dev_attic/release/1.4.5 (only the FORESKIN zip; EFT and the addons unchanged). It replaces the FORESKIN zips of 1.4.4 (F11 text Size live on every text, Size 0 back to native) and 1.4.3, both have that fault; a player wrote about 1.4.4 on Nexus, so it is probably up there (not told by the owner). S.P.E.R.M. 1.5 (sharper item pictures, a choice of quality) is packed 2027-01-02, NOT released yet; 1.4 is on GitHub. Packed before it: FORESKIN 1.4.3, EFT 1.4.3, S.A.C.K. 1.1.3, B.A.N.K. 1.1.1, S.P.E.R.M. 1.4 (B.O.N.E.R. 1.0.1 not announced): in main and packed 2026-12-25, tested in game by the self tests, NOT uploaded yet: HSF_dev_attic/release/1.4.3 (zips, and nexus/READ ME FIRST.txt: what goes where). Current release: FORESKIN 1.4.2 (uploaded 2026-12-19; zips in HSF_dev_attic/release/1.4.2) + EFT 1.4.2 and S.A.C.K. 1.1.2 packed with it, B.A.N.K. 1.1, S.H.A.F.T. 2.0, S.P.E.R.M. 1.3, B.O.N.E.R. 1.0 + J.E.R.K. 1.0.0 (uploaded 2026-12-25).

The user's setup: Nuclear Sunset + TTW, Mod Organizer 2, Arch Linux + Proton, 2560x1440 (16:9).

## Hard rules (licences / permissions)
- Never modify **MUX** or **"MUX - EFT HUD Skin"**, and never copy their code or assets into this repo (author forbids
  reuse). Reading them as reference is fine.
- Never bundle **VUI+** files (copyleft: derivatives must be free without registration and carry its License.txt).
  VUI+ is optional (chat/no-vui): its settings are bridged by UIBase.xml through UIO only when it is installed;
  linked, never shipped. UIO is a requirement (uio/public/FORESKIN.txt).
- Never ship the Condition Boy limb figure (Player Limb HUD + BodypartsUI.swf from arca.live); only point to it.
- `menus/prefabs/FORESKIN/HUDTemplates.xml` replaces the game's templates — vats_menu.xml includes the standard
  HUDTemplates.xml, so never ship a file at the standard path.

## Layout
| Path | What |
|---|---|
| `core/` | the FORESKIN mod exactly as it ships (zip root) |
| `eft/` | the EFT skin mod as it ships |
| `ttw/` | optional "TTW Weapon Icons" file (textures only; deploy.sh puts it into the FORESKIN dev mod) |
| `crt/` | the CRT & paper skin mod as it ships (own version in its skin.ini). Dev mod `FORESKIN - CRT (dev)`. Made by `tools/crt/` (README there: skin.ini is the original once it was arranged in game) |
| `outlaw/` | the Outlaw skin mod as it ships (western: round map, cores, weapon box; own version in its skin.ini). Dev mod `FORESKIN - Outlaw (dev)`. Made by `tools/outlaw/` (README there) |
| `shaft/` | the S.H.A.F.T. addon mod as it ships (posture figure; `Config/FORESKIN/Addons/SHAFT/addon.ini` + pictures). Dev mod `FORESKIN - SHAFT (dev)` |
| `jerk/` | J.E.R.K. as it ships, a mod of its own that does not need FORESKIN (hand-charged flashlight). `jerk/tools/` makes and tests it and stays out of the zip: `jerk/tools/package.py OUTDIR` packs it, `python3 jerk/tools/test/dryrun.py` runs its scripts without the game. Dev mod `JERK (dev)`; tools/deploy.sh does not copy it |
| `editor/` | editor DLL source (`src/main.cpp`, `skin.cpp`; `varids.cpp` = a repair of xNVSE in memory, docs/NOTES.md 2026-12-23), vendored Dear ImGui 1.91.9 (MIT), `build.sh`, `test/run.sh` (tests without the game) |
| `nexus/` | Nexus page texts (BBCode + plain) |
| `docs/NOTES.md` | long dev log (findings, probe results, hashes) — search it before re-discovering something |
| `docs/TODO.md` | open work, untested items, ideas |
| `tools/` | `deploy.sh` (repo -> MO2 dev mods), `package.py` (release zips), `bsa_extract.py`, `lint/gek_lint.py` (quick .gek checks before a game start: undeclared variables, unclosed blocks, long lines), `hudsim/` (a skin without the game; `python3 tools/hudsim/test_need.py`) |
| `tools/hudsim/` | a skin outside the game: runs FORESKIN's own .gek scripts in Python and draws the HUD in any state (tests, previews; README there) |

## Where things are on the user's computer
- Connected folder `fallout_nuclear_sunset` = `/mnt/win-extra2/fallout_nuclear_sunset` (real path; use it for
  device_commit_files). In device_bash it is `/sessions/<session id>/mnt/fallout_nuclear_sunset` (the id changes per
  chat — check with `ls /sessions/*/mnt`).
- This repo: `fallout_nuclear_sunset/FORESKIN-source`.
- MO2 dev mods the game runs: `game/mods/FORESKIN (dev)` and `game/mods/FORESKIN - EFT (dev)`
  (`HSF Framework (dev)` is the old, disabled one). Active MO2 profile is set by the user (now "M - Vegas Shaders Test").
- Logs: `game/overwrite/config/FORESKIN/FORESKIN.log`, `game/[NoDelete] Stock New Vegas/nvse.log`,
  `FORESKIN_editor.log` in the game root.
- Backups / scratch: `HSF_dev_attic/incoming/`, release copies `HSF_dev_attic/release/`, deploy log
  `HSF_dev_attic/DEPLOYED.txt`.

## The Claude sandbox on that computer (device_bash)
- Can create, overwrite and rename files; **cannot delete** (rm / rmdir / unlink fail). So: no `git rm`, no branch
  switches that delete files, no `git gc`/`prune`, no `git clean`. Ask the user to delete things, or move files to a
  `_to_delete/` folder and tell them.
- No network. git 2.34 is there. The repo has `core.createObject=rename` and `core.fileMode=false` set for this.
- **Run git through `sh tools/sgit.sh ...` in the sandbox**, never plain `git`: git removes its `*.lock` files when
  it ends without writing, the sandbox cannot, and a left-over `index.lock` blocks every later git command (also
  in the user's terminal). sgit moves left-over locks to `.git/stale-locks/`. The user's own terminal uses plain git.
- The DLL cannot be built there: build in a cloud shell (below) and bring the DLL back.

## Working together (several chats at once)
- One chat = one branch: `git switch -c chat/<topic>` from `main`. Commit small, clear messages. Never rewrite or
  force-push history; never commit on top of someone else's branch without asking.
- Merge to `main` only when the user has tested the change in game and said so.
- Only **one** chat deploys to the dev mods at a time — they are shared. Check `HSF_dev_attic/DEPLOYED.txt` (last
  line = what the game runs now) and tell the user what you are replacing.
- Write down what you learned (probe results, engine behaviour, why something failed) in `docs/NOTES.md`, and keep
  `docs/TODO.md` current. The next chat starts with only this repo.

## Deploy and test
1. `sh tools/deploy.sh` (in device_bash or the user's terminal). It copies changed files only, backs the old ones up,
   prints sha256 (16 hex), skips `config/` unless `--with-config`.
2. **Skin files**: the editor saves its in-memory skin over `skin.ini`. Never overwrite a skin.ini while the game
   runs; merge with the dev copy first (the user drags things in game and those edits live only there).
3. XML and DLL changes need a game restart; .gek scripts are compiled when first called (restart to be safe).
4. Say exactly what is untested. The user tests in game and reports with screenshots / logs.

## Building the editor DLL (cloud shell with network)
```
sh editor/setup_toolchain.sh     # once: llvm-mingw 20241217 (i686)
sh editor/build.sh               # -> editor/build/HSFEditor.dll
cp editor/build/HSFEditor.dll core/NVSE/plugins/FORESKIN.dll
```
Version string: `HSF_EDITOR_VERSION` in `editor/src/main.cpp`; `Boot.gek` prints the framework version.

## Release
`python3 tools/package.py <version>` -> `release/FORESKIN-<v>.zip`, `release/FORESKIN-EFT-<v>.zip` (from `core/`,
`eft/`, never from the dev folders). Before: README / Skin Guide / Nexus texts updated, `config/FORESKIN/FORESKIN.ini`
ships `Skin=Vanilla`, no probe or test files in `core/`. Zips and page texts of each release: `HSF_dev_attic/release/<v>/zips` and `nexus`.
S.P.E.R.M. (GitHub release, tag `sperm-v<v>`, not Nexus): `python3 tools/sperm/build.py --python-from <last SPERM zip> --out <folder>`.

## Script (.gek, NVSE UDF) rules learned the hard way
- `Sv_Destruct` takes at most 9 names, `Ar_List` at most 20 values (the rest is dropped without a word; `Ar_Append`
  the others). Avoid `|| Eval`. No negative literals as arguments, nor in a plain
  `If x > -1` ("Failed to precompile", C.O.N.D.O.M. Post.gek): write `(0 - n)` or `>= 0`. (`If iX > -1` compiles in EditTick.gek: the
  real cause is not known. When a file fails for no visible reason, take these forms out first.)
- No bit operators `&` `|` in a UDF file (`(i & 1) == 0`, `i | 1`): "Failed to precompile" (C.O.N.D.O.M. Tick.gek,
  2026-12-06). Use a counter or separate flags. (Seen to compile: a plain `Let iX := iX & 1024`, S.A.C.K. ItemCat.gek.)
- A UDF with parameters: every parameter needs its own declaration (`Int a`, `String_Var b`), and those (and the other
  locals) go ABOVE `Begin Function { a, b }`. Missing or below it, xNVSE says "Could not parse user function parameter
  list". `Begin Function {}` may declare locals inside.
- A string_var as a string argument of a command needs parentheses: `SetUIString "path" (sVar)`. Bare `sVar` is taken
  as the literal text "sVar" (the HUD showed "sHGO"). Numbers are fine bare: `SetUIFloat "path" fVar`.
- Do not name locals like console commands or their short aliases (`fW` = ForceWeather `fw`): the script then fails to
  compile, and CompileScript says nothing in nvse.log. Generated scripts use an HG prefix (fHGF, sHGO).
- **16 KB rule**: xNVSE copies a `"%z"` (and every format) argument into a 16 KB stack buffer with no length check
  (GameAPI.cpp ExtractFormattedString, `char fmtBuffer[0x4000]`). A longer string hangs the game (24 KB inject at
  "loading skin", 2026-12-11). Check `If Eval (Sv_Length sXml) < 15000` before `InjectUIComponent ... "%z"` of a built
  string, else call `SafeInject.gek { path, xml }` (logs the skip) - not SafeInject for every inject (~1 s of load); the same limit holds for
  `WriteStringToFile`. Widget slots past 512 are made by the DLL (FORESKIN:MakeSlots, Slots.gek / SlotGrow.gek).
- **No loop where the compiled script passes 16384 bytes** (32768, ...): xNVSE's buffer grows there, a `While` / `ForEach` open at that moment loses its end and the script runs again from its
  first line when the loop is over (no compass marks in 1.4.3 / 1.4.4, 2026-12-26; also behind the old "size limit"). gek_lint estimates it; the truth after a start of the game:
  `python3 tools/lint/compiled.py --cache "<game>/script_data_cache.bin" <mod folders>`. Move code into a script of its own; making a script shorter can break it too.
- Every `InjectUIComponent` XML string ends with a space: `"%z "`, or a space before the closing quote of a literal XML
  string. The engine's LoadCompressedXML (0xA1CE70, used by both UIO's and JIP's inject paths) allocates strlen bytes,
  copies the XML while dropping removable whitespace, and writes its 0 terminator at the copied length - one byte PAST
  the block for a compact XML. Under Psycho's heap (blocks packed with no header) that zeroed the low byte of a
  neighbour's pointer (a tile's values array) and caused random crashes after live skin switches (2026-12-19). The
  copy drops a space after the closing `>`, so the 0 stays inside. `tools/inject_pad.py` fixes files, gek_lint flags
  a missing one.
- No empty `""` as a command's argument (`PlayerRef.AuxVarSetStr "*X" ""`): "Failed to precompile" (DxNotify /
  NotifyQuest, 2026-12-12). Put "" in a string_var and pass `(sVar)`. A UDF `Call` with "" is fine. gek_lint checks it.
- `Ar_List` keeps 20 values, the rest is dropped without a word: `Ar_Append`, or `Sv_Split` of one string.
- JIP's ini functions have 64 bytes for a section name (60 letters), its AuxVars 80 for a name.
- A UDF `Call` takes at most 10 arguments after the script: more is "More args provided than expected by function or
  command" and the CALLER fails to precompile (B.A.N.K. Build.gek, 2026-12-12). Pack values (colour = r*65536+g*256+b).
- A format `%n` needs a Ref variable: `Sv_Construct "%n" PlayerRef` fails to precompile (O.V.U.M. Open.gek,
  2026-12-17). `Let rRef := PlayerRef` first.
- Lines under 500 characters. In callback UDFs declare locals inside `Begin Function {}` where needed.
- No `;` inside a string literal: it starts a comment and the file fails to precompile (nvse.log only says
  "Failed to precompile"). The same for `{` `}` in strings or comments (C.O.N.D.O.M. Post.gek, 2026-12-06 - it still failed
  without them; Text.gek has them and compiles).
- Never let a `While` run zero times in a widget script (called from the Loader's `ForEach`): the Loader then built
  the same widget again and again (18 compasses). Wrap such a loop in `If count > 0`.
- Never leave a `While` / `ForEach` with `Return`: xNVSE has one stack of running loops for all scripts and `Return` takes none
  off it, so the `Loop` of the script that called goes on with the loop left there (every skin stopped at its first widget placed
  by a formula, 2026-12-25). `Break` and a flag, or end the loop by its condition. gek_lint checks it, hudsim stops there.
- No array element as the argument of a plain command (`GetFormIDString aList[i]`): "Could not parse this line". Put it into a
  variable first; xNVSE's own take one (Ar_*, TypeOf, ToNumber, Call). gek_lint checks it.
- Never `%n` or `%c` in a format, alone or beside a number: a % in the name ("50% Buffout") can end the game at once (xNVSE doubles the % in place, loses
  the end of the text and writes on over the stack; B.A.N.K. in the game, 2026-12-25). Join: `Let s := "BUY  " + (GetName rForm) + (Sv_Construct "  x%g" n)`; a line
  of the log with a name: `Call (CompileScript "BANK\LogN.gek") "taken: " rForm " x3"` (S.A.C.K. has the same, SACK\LogN.gek).
  A text of the game by `%z` beside a number (`"%z x%g"`) is read as a format itself, a % in it can crash: join with `+` as well. `"%z"` alone is safe.
  gek_lint finds all of these.
- `Floor` / `Ceil` (every Float command argument) take a 32-bit float: `Floor (4294967295 / 16777216)` = 256 (white HUD
  turned magenta, DxHud.gek 2026-12-19). Check the result back in doubles (`If r * 16777216 > v`).
- String slices `s[a:b]` are inclusive. `GetTimePlayed 0` returns **milliseconds**.
- `name:index` paths: GetUIFloat / SetUIFloat / SetUIString count from the tile made first, GetUIString and every ...Alt (GetUIFloatAlt) from the one made
  last. Never one index for both kinds: beside GetUIString read numbers with GetUIFloatAlt, and write the index `:00`, `:01` there: xNVSE keeps what a path means by
  its text, in one list for all its commands and all mods, so for `:0` whoever asked first decides which tile it is (DxDrink.gek; docs/NOTES.md 2026-12-25).
- `Immersive=0` makes a widget always shown and ignores ShowWhen.
- Colour word `HUD` follows the game's HUD colour live (`_HSF+HudR/G/B`, DxHud.gek every 15 frames).
- HUD units: 960 = screen height; skin pixels are at the skin's `BaseHeight`, scale `_sc`.

## Talking with the user
The user writes English or Chinese; answer in Traditional Chinese unless asked otherwise. Propose the next step and
let them confirm; always say what is untested.
