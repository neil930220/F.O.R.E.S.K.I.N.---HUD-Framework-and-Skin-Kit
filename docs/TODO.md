# TODO / status (2026-12-26, FORESKIN 1.4.5 packed)

Start here in a new chat: read CLAUDE.md, then this file. Work in your own worktree (`FORESKIN-wt/<topic>`, branch
`chat/<topic>`), never switch branches in `FORESKIN-source`. Run git through `sh tools/sgit.sh`.

## S.P.E.R.M. 1.5 - merged into main and packed 2027-01-02 (owner: "併", "pack release"), NOT released
- GitHub release with the tag sperm-v1.5, text: nexus/SPERM_github_release.txt. SPERM-1.5.zip sha256 e7c4e14cc0bff256; python\ is the one of 1.4, byte for byte.
- After the release: the S.A.C.K., B.A.N.K. and O.V.U.M. page texts still link to sperm-v1.4.
- The packed app ran through on a made-up load order under Linux (question, 168, 336, Enter). Not run: the 1.5 zip on Windows / Wine; 84 and 336 in the game.

## FORESKIN 1.4.5 (hotfix, the marks on the compass) - merged into main and packed 2026-12-26 (owner's card: "合併並打包 1.4.5"), NOT pushed, NOT uploaded
- HSF_dev_attic/release/1.4.5 ("READ ME FIRST.txt"). Cause and checks: NOTES 2026-12-26, "no marks on the compass" and "FORESKIN 1.4.5 packed".
- The scripts were tested in the game (self test start 9: Vanilla and EFT). Start 10 (ShowOff's list not to be asked) passed as well, with the 1.4.5 scripts.
  Not in the game: CRT, the bomb in Megaton as a goal (that quest is done in the test save), the rebuilt FORESKIN.dll itself (the self test has its own build).
- After the upload: "Current release" in CLAUDE.md.
- Later: S.A.C.K.'s Fill.gek has a loop 106 compiled bytes before the edge: move something out before adding a line above it.

## Live text Size: always declare <zoom> (2026-12-26) - in 1.4.4, tested by the owner in game
- Cause proved: texts built without Size / Zoom have no zoom trait; SetUIFloat cannot create it (NOTES 2026-12-26).
- Fix: Text.gek writes <zoom>100</zoom> when there is no Size / Zoom (UIO draws 100 unscaled).
- test: Vanilla, fresh start, F11: change Size of Ammo / HcFood / APLabel (shipped without Size) - changes at once; look of
  every Vanilla text unchanged before any edit.

## J.E.R.K. 1.0.0 (chat/jerk-proto) - UPLOADED to Nexus by the owner 2026-12-25
- Zip, page text and pictures: HSF_dev_attic/release/jerk-1.0.0 (zip packed from 4b56165, sha256 753021a9b43afdfe). Page text: nexus/JERK_nexus_page.txt, its
  LINK-TO-JERK is still to fill in.
- In JERK (dev) is 1716674, not the zip: the same but for the version, Debug=1, texts and messages. The zip itself has not been run in the game.
- Not tried in the game: New Vegas Reloaded; no shaders at all; the base game without TTW; removing it in the middle of a save; a gamepad.
- Open question to the owner: do the Squeeze's gears stand still while it is put away (Wheels.gek, 1716674)? No log can show it. Since that install
  the logs have 1 round with the Squeeze and 8 with the Kinetic with a weapon to put away, it came back each time, no script error.

## RELEASE FORESKIN 1.4.3, EFT 1.4.3, S.A.C.K. 1.1.3, B.A.N.K. 1.1.1, S.P.E.R.M. 1.4 - merged into main and packed 2026-12-25 (owner: "合併並打包"), main pushed to GitHub (owner: "推上去"), NOT uploaded
- HSF_dev_attic/release/1.4.3: zips/ and nexus/ ("READ ME FIRST.txt" has the order and which file goes into which field). Hashes and checks: NOTES "FORESKIN 1.4.3 packed".
- Order of the upload: S.P.E.R.M. first, as a release on GitHub with the tag sperm-v1.4 (the owner makes it): the pages of S.A.C.K. and B.A.N.K. link to it. Then FORESKIN, EFT, S.A.C.K., B.A.N.K.
- After it: "Current release" in CLAUDE.md, the date here.
- B.O.N.E.R. 1.0.1 is packed, not announced (zips/not announced). S.H.A.F.T. 2.0 and TTW Weapon Icons have the files of the last release: no upload.
- EFT 1.4.3 asks for FORESKIN 1.4.3 (the second digit of its clock's hour is missing on 1.4.2), so chat/eft-clock-digit 4778966 (that line in a form 1.4.2 reads too, as in the owner's dev
  skin) is not needed for it.
- editor/test/bank.sh leaves its folder in /tmp (a wine prefix, 390 MB each time): it should clean up after itself.

## The review of 2026-12-23 worked in (chat/release-next = chat/review-fixes + chat/review-fixes-2 + repairs) - in the dev mods since 2026-12-25 01:38, the last repairs since 18:43, TESTED in game by the self tests (chat/selftest, chat/selftest-water), merged into main 2026-12-25
- Batch 1 (chat/review-fixes): the released files + B.A.N.K. 1.1. Batch 2 (chat/review-fixes-2, on top): everything else, also S.P.E.R.M. 1.4. O.V.U.M. 0.48 is on
  chat/ovum-review (on chat/ovum-0.16), C.O.N.D.O.M. on chat/condom-review (on chat/condom): neither is in here, neither was tested.
- The owner's list of what to try in game is one document (link in the project's review thread); the self tests went through it item by item, the table of results is
  in the same thread. How they work: tools/selftest/README.md (chat/selftest).
- Repaired on the way, each proven in the game: loops left with Return and quest cards (f475bbb), far places at a low MapZoom (03d1cb0), false hit flashes at Buffout,
  armour, perks (5befad7, fd6b035, a889cc5), the compass in houses whose north is turned (f5d1620), the Esc that ends typing in the editor (cbe1ad5).
- Decided by the owner 2026-12-25: EFT hides the game's enemy shield (HideStock=EnemyShield, a word of its own; every other skin leaves the shield). Seen in the
  game 2026-12-25 17:33 (start 7 of the self tests): away in EFT, there in Vanilla and Outlaw, also after EFT. The prompt at water has rad and water numbers in EFT, CRT,
  Outlaw now, see below.
- Repaired after that, start 7 of the self tests (tools/selftest/batch2_names.py): a name with a % sign showed two. On 2026-12-25 14:10 this start showed worse: a % in a name
  put in by "%n" can take the game down (NOTES 2026-12-25). Every "%n" is gone since then. Seen in the game 17:26 - 17:29: B.A.N.K. 20 times to and fro over such a name,
  S.A.C.K., the HUD's names, all right; 18:46 (start 8) B.A.N.K.'s own log (*BkDbg) with such names too.
- S.P.E.R.M. 1.4: goes on after a stop, draws only what a new texture changes, Ctrl+C no longer hangs it, fist weapons are no longer nearly blank (NOTES 2026-12-25).
- "TTW Weapon Icons" (ttw/) still has two nearly blank pictures: WeapUniqueLoveTap and WeapUniqueJundersBrassKnuckles (Weapon/Left and Weapon/Right). Left as they are on
  purpose (2026-12-25). S.P.E.R.M. 1.4 draws both right on the player's own computer, and its folder lies below that mod.
- Found on the way, not repaired: a % in the name of a section of a skin.ini or in the value of an option (choice | 50%,100%) is read as a format while the skin loads (simulator
  only; no skin or addon of ours has one). Leave such sections out with a line in the log, and join the option's log line.
- Ideas about "%n" (NOTES 2026-12-25): tell the xNVSE project (ConvertLiteralPercents loses the closing 0; the owner's word first, it is a message to other people), or
  FORESKIN.dll repairs it in memory for every mod, like varids.cpp: nvse_1_4.dll 6.4.9 +782F0, 46 8B C3 2B C6 -> 8B C3 2B C6 46 (the 0 is moved along).
- Found on the way, not repaired: StockTick.gek reads y by GetUIFloat and the text by GetUIString with one index (the search for the name line, the "prompt probe" line of
  the log); the two count from opposite ends (NOTES 2026-12-25). It works by luck, the other tiles have the text "[EMPTY]". GetUIFloatAlt with `:00`, and StockTickAlt.gek with it.
- Most likely the wrong way round since 2026-12-01, for the same reason: the editor's sample of the prompt has VAL on the left and WG on the right (StockPreview.xml,
  kPrmSamples in main.cpp, Skin Guide, editor help). The game has WG on the left. Look at an item in Vanilla first. The moves (InfoLeft / InfoRight) are right, only the words are not.
- Small, not repaired: S.A.C.K. at 600 x 600 in mouse mode: "E DONE" touches the page number. The line under the grid shows the value of a new item, INSPECT that of this one.
- Not tested: S.P.E.R.M. on a real Windows (its package runs under Wine 11, NOTES 2026-12-25), a gamepad, a keyboard with AltGr, JohnnyGuitar switched off.
- The owner's own bank.ini needs VendorFilter=1 (the filter of Stewie's Tweaks is on there) - with batch 1 only; chat/bank-hooks has no such key any more. FORESKIN (dev) has its own FORESKIN.ini, BootEnd.gek,
  Effects.ini and Vanilla skin.ini: copy single files, no deploy.sh from these branches.

## Rads and water at water (chat/water-numbers, merged into chat/release-next 2026-12-25 after the owner's "add them") - in the dev mods since 2026-12-25 18:43, SEEN in the game 17:29 and 18:47 (starts 7 and 8 of the self tests)
- Channels TgtRads, TgtH2O, TgtHeal with TgtHasRads, TgtHasH2O, TgtHasHeal, read out of the game's own prompt by DxDrink.gek (core), and one line each in EFT, CRT
  (skin.ini + make_skin.py) and Outlaw (both places of its prompt, the same). Vanilla shows the game's prompt itself: nothing changed there. No DLL, no picture.
- Seen in the game: open water and a sink in the three skins with hardcore on and off (health stands there without it, "RADS 14 / HP 5"), Outlaw at the thing, a fountain, a
  toilet, nothing at a missile.
- Repaired after that: when another mod hides one of the two lines, the wrong one counted as shown (NOTES 2026-12-25, name:index counts from two ends). Seen in the game 18:47:
  each of the two lines hidden, numbers of five digits, a sink in the three skins.
- Outside the game: tools/hudsim/test_water.py (428 checks, 29 planted faults). In the game: tools/selftest/batch2_water.py on chat/selftest-water.
- Not tested: a language patch in the game (the simulator has the words of the German one).
- In the dev mods with the % repair and the shield, 51 files (DEPLOYED.txt 2026-12-25 18:48:20; the way back: undo.py in HSF_dev_attic/incoming/
  deploy-20261225-184346-percent-water-shield). The skin.ini of EFT and CRT were merged with the dev copies there (the owner drags things in the game): so again the next time.

## B.A.N.K. 1.1.1 on the game's own trade (chat/bank-hooks, 2026-12-24, on chat/review-fixes-2) - in FORESKIN - BANK (dev), TESTED in game 2026-12-24: self test at Moira and Chet all PASS with BANK.dll 0.6.1, merged into main 2026-12-25
- Owner's pick from the UI hook catalogue, to ship as part of 1.1.1: Esc (T08-04), stock (T16-03), price (T16-06), the deal (T16-05), list refresh
  (T24-07), typed keys (T18-03). Not done: opening B.A.N.K. instead of the menu (T08-08): stock, price and deal need the menu's object.
- BANK.dll 0.6.1 and the scripts belong together (Boot.gek checks the plugin version). Copy both, then restart the game. The deleted scripts (Srcs,
  StockRef, FacSell, Loose, Move, FindTx, KeyChr) may stay in a dev folder, nobody calls them.
- The B.A.N.K. of batch 1 (chat/review-fixes) rounds a deal the wrong way round (up to 1 cap); fixed only here.
- Game tests: section "B.A.N.K. 交易改用遊戲自己的" of the test list. Before every change: `python3 tools/bank/play.py` and `sh editor/test/bank.sh`.
- `bank_test/` = a self test for the game (dev mod only, package.py does not know it): copy its NVSE folder into FORESKIN - BANK (dev), load a throwaway
  save, open a trade. It buys, sells and is refused by itself, counts caps and items before and after with the game's own commands and writes PASS / FAIL /
  SKIP to Config/FORESKIN/BANK_test.log (overwrite). It runs once; BANK_test.done beside the log stops the next one. Take the files out again afterwards.
  Esc, typing, dragging, sounds and looks stay a job for the eye. `python3 tools/bank/play_test.py` plays it outside the game, with planted faults.

## B.A.N.K. 1.1 (chat/bank-loose-stock, 2026-12-19): owned loose items + faction stock + BANK.dll - TESTED in game, release candidate
- Srcs.gek -> *BkLoose (world refs: item types of TESObjectCELL::FillBarterContainer, keys out, carryable lights only).
  Owner test: script (XOWN else GetOwnerOfCell; merchant base / leveled base, or a faction with allow-sell the merchant
  is in, FacSell.gek -> BANK:FactionSell), and when that says no, the engine's own test (StockRef.gek -> BANK:StockRef:
  TESObjectREFR::GetOwner 0x00567790 + IsAnOwner 0x005785E0). Loose.gek buys (SetOwnership + Activate PlayerRef).
- Tested: Chet 82 loose items, a shelf buy picked up the world ref (21:2x); Moira at night (22:08): FactionSell
  0001FEFD allow sell 1, 64 loose items, 33 stock sources (TV, Brahmin Skull, Plunger shown). Moira by day: the cell has
  no owner at runtime (TTW TTWMegatonDoor01Script sets MegatonCratersideSupplyFaction only 20-08 h; the engine's
  GetOwner also says none) -> nothing, the same as the stock trade menu. Not seen yet: a ref that only BANK:StockRef
  takes (owner from an encounter zone / linked ref) - the summary line counts them ("by the BANK.dll engine test").
- Diagnosis lines (srcs - merchant / not stock / owned container, BANK_dll.log per answer) only with Debug=1 (0.4).
- Later: FORESKIN.dll's FORESKIN:BarterDiscount / FORESKIN:BuyPerk (B.A.N.K. only) could move into BANK.dll. The stock
  merchant service filter is applied to the loose items only, not yet to the merchant's / containers' own items.

## B.A.N.K.: trader stock from containers the merchant owns in its cell (chat/bank-owned-stock 593f211, 2026-12-19) - DEPLOYED 21:02, TESTED in game 21:05 (owner: "販賣機 work"; log: 14 AVM opens, "stock source - owned container AVM Container", 2 stock sources, 4-12 ammo kinds listed), MERGED into main
- Nexus report (Ashcrow22): Ammo Vending Machines shows no stock in B.A.N.K. Fix copies the stock rule (NOTES "stock barter
  sources"): new BANK/Srcs.gek, Make/Pack/Info/Deal use *BkSrc. Test: an AVM machine with B.A.N.K. on (ammo listed, buy
  works, log "stock source - owned container AVM Container"), and a vanilla trader with a merchant container still works.
- Left out: owned loose items in the trader's cell, faction owners (allow-sell flag), the merchant's current-weapon ammo filter.

## RELEASE FORESKIN 1.4.2 + EFT 1.4.2 + S.A.C.K. 1.1.2 (B.A.N.K. waits: its injects only run without the UIO include) - UPLOADED to Nexus by the owner 2026-12-19 ~17:40 (FORESKIN 1.4.2; EFT / S.A.C.K. upload not confirmed). Zips in HSF_dev_attic/release/1.4.2. Re-packed 17:45 with DLL d27eaad930a7a865 (Fit help text only) for a re-upload: FORESKIN-1.4.2.zip e2b9331be7ed3b8e (first upload 5f53c1e7 in zips/first-upload). One crash 17:36 in the dev test (text eip "FORM" in another mod's CallWhen lambda, NOTES) - not tied to 1.4.2; the next session (17:36:58) did not crash, owner: no A/B test
- Candidate: HSF_dev_attic/release-1.4.2-candidate/FORESKIN-1.4.2.zip, sha256 95cfea5dacb2829b, FORESKIN.dll 61d137356a0f1a79
  (built from main 6386c57). vs the 1.4.1 zip: 14 new .gek, none removed, 48 changed. Deployed to FORESKIN (dev) 17:20.
- Before upload: Bald starts the game on the dev mod (log "FORESKIN 1.4.2 active", no "addon BANK: ..." line, the F11
  editor, a skin switch, Rebuild the HUD now). Then the Nexus texts in nexus/FORESKIN_nexus_page.txt (1.4.2 parts).
- 17:3x: chat/sack-font-crash-1.1.1 merged (16b4a55; core FORESKIN.ini now lists NoLazyGrid=0), S.A.C.K. 1.1.2 (8a4472f).
  Zips now: FORESKIN-1.4.2.zip 5f53c1e78dc96a89 (old 95cfea5d in candidate/old), FORESKIN-EFT-1.4.2.zip da870483b97876d9,
  FORESKIN-SACK-1.1.2.zip d673fef99714c015.
- RotProbe.gek / StressTick.gek ship inert (gated by [Debug] RotProbe / SlotStress / StressRebuild = 0), like the Bench files.
- nexus/FORESKIN_nexus_page.txt is the one kept current; FORESKIN_nexus_description.bbcode.txt is its description part, made anew 2026-12-25.
## Slow strings after a fight or a skin build: FORESKIN.dll repairs xNVSE (branch chat/string-ids, 2026-12-23) - in 1.4.3, seen in the game 2026-12-25, on by default ([Debug] NoIdFix=1 = off)
- NOTES "2026-12-23 (chat/string-ids)". The branch holds chat/skin-scripts-core; its FORESKIN.dll (1.4.3) = both changes.
- Look at in game: FORESKIN_editor.log says at the start "xNVSE ids: a new string or array no longer moves the list of free ids". A skin switch right
  after a fight or after the editor takes about 3 s, not 10. A line "xNVSE ids: N free ids in the list at +1452B4" (strings) or +13C154 (arrays) tells
  when a pile was made: look at what the other logs say at that time.
- Then: tell the xNVSE developers (PopFirst in VarMap.h) - the owner's decision. The Nexus text and the readme of 1.4.3 say what it does and how to switch it off.

## The skins' scripts in FORESKIN (branch chat/skin-scripts-core, 2026-12-23, owner "oh,i already try it,yeah,start move it") - in 1.4.3, in main; the self tests used them in the game 2026-12-25 (places far away, marks at the rim, caps line), the rest below is for the eye
- FORESKIN 1.4.3 (scripts, Channels.xml, DLL), Outlaw 0.2 and CRT 0.1.3 belong together: an old Outlaw on the new FORESKIN still runs on its own
  scripts, the new ones need the new FORESKIN.
- Look at in game: FORESKIN.log has "data part ... started" for Outlaw (MapTick, LinesTick, DxMate, DxCaps) and CRT (DxHit), none with EFT or Vanilla.
  Outlaw as before: map, marks, companion with its name, caps line, room under long texts. CRT: the face looks to the side of a hit.
  Live switch Outlaw -> EFT -> CRT: the parts stop and start. Editor: a Map widget has a Map section, Size and colours.
- The same map in the Mojave, in a child world (Strip, Freeside) and in a building: not seen in game with either version.

## Outlaw skin (outlaw/, branch chat/outlaw-skin, 2026-12-22, owner "try this one ... go wild, a preview after you done all") - 0.1.1 played 2026-12-22, all scripts ran; 0.2 = its scripts in FORESKIN (above), in main since 2026-12-25, not released
- Third skin after four pictures the owner sent: western, round map, cores + bars, weapon box, painted place name. Needs FORESKIN 1.4.2.
- Checked outside the game only: every option value builds without a complaint or a missing picture (tools/outlaw/test_skin.py), the six
  scripts in 34 checks (test_script.py), lint clean. Previews: pictures.py, film.py (their map is a made-up stand-in).
- First run 2026-12-22 (0.1.1, Capital Wasteland, about 2.5 minutes, live switch EFT -> Outlaw -> CRT): 192 widgets, 0 skipped, all six scripts
  compile, own channels there, map picture found, no error. Load frame 3336 ms. How it looks: the owner has not said yet. Not seen: Mojave, interiors.
- 0.1.2 (not deployed): [Foreign.B42Inspect] has a fixed place, 800 / 1240. Its size there is a guess.
- Look at in game, in this order:
  1. nvse.log: do Tick / MapBuild / World / Scan / Slow / Lines.gek compile? FORESKIN.log: "outlaw: map picture ..." and any "[...] cannot".
     Money line, companion box, map = the channels of its own work (uio/public/FORESKIN_Outlaw.txt).
  2. Round map: does the picture show and is it where you are (compare with the Pip-Boy)? Seams between its strips? Frame time.
  3. Blips: enemies, doors, places; quest target on the rim; Zion, Big MT, DC; buildings = rings; option North = Turning.
  4. Written place names: the font has negative left kerning, which no font of the game uses. Letters cut or apart -> fonts.py, `shift`.
  5. Long objectives / messages / names: does the text under them make room (Lines.gek reads T/height and M/height)?
  6. Companion box (person, Rex, ED-E), caps line, lightning bar in hardcore / rads / breath, key names longer than a letter.
  7. The world map pictures are dark (average 40 - 58 of 255): is "Lighter map" 20 % enough?
- Then: real screenshots, Nexus page, name for the page (no trademark of the other game in it).

## CRT skin (crt/, branch chat/crt-skin, 2026-12-22, owner "go wild, a preview after you done all") - 0.1.2 played 2026-12-22, all scripts ran; 0.1.3 (above) in main since 2026-12-25, not released; 0.1.4 = chat/crt-face-color, not merged
- New skin next to EFT: amber tubes (face, X-ray with heart = HP and lungs = AP, rad lamps, real cartridges in the ammo box, clock) and
  paper (print-out, clipboard, telegram, compass, polygraph, punched tape, labels). Needs FORESKIN 1.4.2 (Rotate=, Fit=Wrap).
- Checked outside the game only (tools/hudsim): all 54 option values build without a complaint or a missing picture, the scripts in
  about 30 situations, all 104 ammo of the game + 69 names of other mods. Previews: tools/crt/preview.py, film.py.
- Look at in game, in this order:
  1. nvse.log: do Tick / Hit / Ammo / Label.gek compile? FORESKIN.log: any "[...] cannot", "crt:" lines, any "CrtFace is not a channel"
     (then UIO did not take uio/public/FORESKIN_CRT.txt)?
  2. Fonts 23 - 26 there (no box letters)? Do the typed lines sit on the paper's rules (the height is an estimate, TEXT_TOP in draw.py)?
  3. Face: looks at the side of a hit, OUCH at a big one, grin at a kill, shout while firing, sick from rads, aim / sneak.
  4. Ammo box: change of ammo and weapon, magazines over 30, cells, flamer; mod ammo without a picture = a "crt: no picture" line.
  5. Meter needles turn (Rotate= with a formula). Clipboard with long objectives. Labels with chems. Hardcore tubes.
  6. Frame time (Bench) against EFT; load time.
- Later: the clipboard counts letters to know how many lines an objective takes (LINES in tools/crt/make_skin.py, 1 in 10 long ones is half
  a line off). FORESKIN 1.4.2 knows the real height (_th from TextFit.gek), the rows could follow that.
- Once the own channels (UIO) are seen working in game: tell skin and addon authors about them in the Skin Guide (sections 12 and 15).
- C.O.N.D.O.M. with this skin: left out ([Skin] Includes=). Its scripts do not ask whether it was loaded (HSFEd/_al): in power armour
  the boot sounds play and B42 Inspect / Player Limb HUD hide although its HUD is not there - the same with [Addons] CONDOM=0.
  To do in CONDOM\Boot.gek: leave when HSFEd/_al has no CONDOM. Nicer later: let it take over - [<case>@PowerArmor] Hide=1 for the
  Medi-Scope, the ammo box, the compass and the polygraph, with IfSetting=[Ini:FORESKIN/Addons/CONDOM/addon:Addon:Api|0]=0.9.
- Then: real screenshots, Nexus page, name for the page.

## Rotate= for every widget (branch chat/widget-rotate, 2026-12-19, owner "ok" + "do it fully") - TESTED in game, merged into main 2026-12-19
- Tested in game 2026-12-19 (9849b20): [HP] Pips, [AP] Bar (with its gradient fill and overlay), [HcFood] Text turn.
- Tested 2026-12-19 11:55 Taipei (620bf30, owner "ok, seem work"): Icon (WeaponIcon), Icon Fill= turned (B.O.N.E.R.
  figure, bright fill along the slant), Parent= children (the whole B.O.N.E.R. panel with its effect icons).
- Tested 2026-12-19 12:01 (owner "ok, it work"): CompassStrip (letters / ticks mode), Rect as a parent ([HcNeeds]),
  the editor's live change of a plain-number Rotate.
- Not seen in game yet: Fill= from Top / Left turned (EFT fills from the bottom only), a StripTexture compass, a Rect's
  own visible fill turned (EFT's rects are see-through).
- Not done: Brackets (boxes sit on enemies on the screen - nothing to turn), the editor's drag box stays square
  (drawn by the edit scripts from the unturned rect), a StripTexture compass is not cut when turned, an addon's
  compass reads Rotate from the skin file only (CompInj.gek has no file), a child with its own Rotate inside a turned
  parent turns by both angles about the parent's middle (not a true composition).
- Text pivot: X / Y point (a Text rect is 0 x 0; where the engine puts the axis for Align=Center / Right is unknown).

## Live skin switch, step 2: the real switch (branch claude/project-thread-p7a56d, 2026-12-16, owner "ok") - BUILT, NOT DEPLOYED, UNTESTED in game
- Rebuild.gek: unload HSF_Skin + Loader + BootEnd, counts HSF_Root/HSFRb/_g. HSFRb (Loader, outside HSF_Skin): _r ask,
  _m combat message said, _s "|" + built skin. Hotkey.gek: _r=1 -> EditEnd 1 if editing, wait while IsInCombat, then
  Rebuild; FORESKIN key with Skin= different from _s -> _r=1 (works without the DLL).
- DLL (51faeb49): Skins page "Use" with another skin than the built one -> Skin= + _r=1 (old live path when HSFRb is
  missing); CheckRebuilt() retakes the built snapshot when _g changes.
- StockHide.gek (out of Loader, which was at 20.8 of 21 KB): HideStock + HSFStkO keeps the stock x values from before
  the first hide; a skin without EnemyHealth/XPMeter/SneakMeter in HideStock puts them back.
- Loader fix: the state-layout reset loop used iHSFKeep as its counter, so a rebuild skipped the HSFAq load-times values
  ("skin  loaded - 0 widgets").
- Test: EFT -> Vanilla -> EFT on the Skins page, and Skin= + F11; in combat (waits, message); stock XP / sneak / enemy
  health back on Vanilla; editor opens on the new skin with an empty restart list; S.A.C.K./B.A.N.K. still work.
- Not handled: addons' own roots outside HSF_Skin stay as they are (they do not depend on the skin).

## Live skin switch, step 1: teardown stress test (branch claude/project-thread-p7a56d, 2026-12-16, owner "做 1 的壓力測試版") - BUILT, NOT DEPLOYED, UNTESTED in game
- FORESKIN.ini [Debug] StressRebuild=N, StressGap=s: BootEnd.gek starts StressTick.gek (once per load, 10 s later);
  each step (game mode only, editor closed, addons not pending): UnloadUIComponent HSF_Skin, Loader.gek, BootEnd.gek.
- Test: StressRebuild=20 on EFT + addons, then play ~10 min in Megaton with grenades (the 2026-11-29 repro); A/B with
  and without the heap replacer. Check FORESKIN.log "stress:" lines, widget counts equal each rebuild, editor still works.
- Not handled yet (only matters for the real switch): addon roots outside HSF_Skin (HSF_Root/SACK, BANK ...), HSFSt
  entries, DLL built snapshot (g_builtTaken never retaken), HideStock un-hide.


## [Foreign.*] Fixed=1 - B42 Inspect text jumping (2026-12-17/19) - TESTED in game 2026-12-19 (owner "ok, it work"), merged into main
- Foreign.gek / ForeignTick.gek: slot _fx, X / Y = the place when Fixed=1. Editor: Fixed place checkbox, Place X / Y,
  B42Inspect added fixed. Skin Guide section 11. NOTES "2026-12-17 [Foreign.*] Fixed=1".
- Deployed 2026-12-19: scripts 12:09, DLL 12:29 (2bf2b3b08fc17648 = c9e16e7 value-check v2 + Rotate editor patch +
  this editor patch; patches in HSF_dev_attic/incoming/deploy-20261219-120948-foreign-fixed/dll-not-deployed).
  The DLL in main is built from main (no value-check v2) - same as before for that branch.
- Lesson: the .gek change and the editor DLL must go in together - the old editor saves X / Y as an offset, the new
  tick read it as a place with Fixed=1 and the text went off the screen (owner saw nothing on inspect).

## Text MaxWidth / Fit + Grow boxes (2026-12-18/19, chat/text-fit-dev) - TESTED OK in game 2026-12-19, merged to main
- Text.gek + new TextFit.gek; EFT + Vanilla notify / tracker / banner texts use it; editor PushLook writes M/zoom (DLL not rebuilt).
- Test: F7 samples with a long text, a quest with a long name, F11 Size change on NtfQName.
- 2026-12-19 owner: boxes grow instead of smaller letters - Grow= / MaxGrow= / Stretch= / StackOn= (Grow.gek, GrowTick.gek),
  Fit default Wrap. EFT cards (grow left, wrap past 1100 px, push the cards above), tracker and banner wider; Vanilla
  cards, tracker, banner wider. TESTED OK in game by the owner 2026-12-19 ("all work"), merged to main.
  Open: Bar does not stretch (Vanilla NtfBar0 progress line stays 347); tracker rows cannot push each other when they
  wrap; editor DLL Size change on a Grow box replaces the width formula until restart.
## 1.4.2: S.A.C.K. crash with the EFT font (Nexus report 2026-12-16, fixed for the reporter by Font=3) - BUILT, packed as FORESKIN-SACK-1.1.1.zip (sha e0a8054cdddc61e0, project files release-1.4.1-fix/), UNTESTED in game
- Reporter (Windows, Vanilla skin, EFT files present) crashed ~1 s after "S.A.C.K. active" (CrashLogger: freed child of a
  text tile under HSF_Root/SACK, render pass). addon.ini [SACK] Font=3 stopped it. NoAddonDefer=1 alone did not.
- Cause: SACK\Fonts.gek picks 27/28 when textures\fonts\FORESKIN_Bender*.fnt exists, without checking that the game
  registered them (NVSE\plugins\xfonts\FORESKIN_EFT.txt). Grid.gek has the same Bender_Bold check.
- Fix (owner 2026-12-16 "fix the bug"): SACK\Fonts.gek Font=0 picks Bender only when the .fnt AND
  xfonts\FORESKIN_EFT.txt exist AND the active skin has [Fonts] Design=27 (EFT), else font 3. Grid.gek needs no change
  (it takes _fbd from Build). FORESKIN.ini [Debug] now lists NoLazyGrid=0. addon.ini comment updated.
- Test: EFT skin -> FORESKIN.log "sack: fonts 27 / 28"; Vanilla skin with EFT files -> "sack: fonts 3 / 3", no crash.
- 2026-12-17: tested OK on dev, 1.1.1 uploaded. Reporter crashed again on the EFT skin (SACK still 27/28 there). Owner: keep
  Bender, Font=3 note added to README / addon.ini / Nexus texts (next S.A.C.K. zip). Second report -> stop auto Bender in SACK.

## S.P.E.R.M. 1.2 sizes + cartridges (branch chat/sperm-sizes, 2026-12-12) - shipped set regenerated + SPERM-1.2.zip packed, NOT run in game
- k12 (2026-12-13): shipped set redrawn (71 cartridge dds, df8b1fc), SPERM-1.2.zip repacked, deployed to SACK (dev) +
  S.A.C.K. Local Icons 11:30. Owner tested in game 2026-12-13 13:39: works.
- Next: deploy S.A.C.K. items.ini + Items + Fill.gek to the dev mod (game closed, owner's go) and test in game; then
  S.A.C.K. / S.P.E.R.M. release texts.
- Previews: tools/item_icons/_work/sizes_grid.png, sizes_diff.txt, cartridges.png, weapons_left.png (git-ignored;
  remake with sizes_preview.py / cartridge.py). Waiting for the owner's look (round 2: weapons face left,
  cartridges_local.ini, [Flip], [Max] ARMO=4x3).
- Round 3 (cartridge metal look / parts / variants): previews cartridge_compare.png, ammo_all_1..4.png - waiting for the owner.
- Then: batch.py --index + touch _work/style2_since + --part runs (shipped items.ini / Items\*.dds), build.py zip,
  Fill.gek in game (letterbox only shows with Cols < 7 or Rows < 4).
- Armour cap [Max] ARMO=4x3 was the coordinator's suggestion, not the owner's ask - drop the line if he wants big armour.
- Open: 1x1 ammo boxes ("Ammo Box [50]") keep the box picture.

## RELEASE FORESKIN 1.4.0 + EFT 1.4.0 + B.O.N.E.R. 1.0 - packaged 2026-12-12 13:25 from release/1.4.0 (= chat/eft-boner a5d3020 + release commits), UPLOADED to Nexus by the user 2026-12-12 14:50
Zips + Nexus texts: HSF_dev_attic/release-1.4.0-candidate/zips/ (FORESKIN-1.4.0 625a7e27, FORESKIN-EFT-1.4.0 d1b95bb4,
FORESKIN-BONER-1.0 c6b804e0). Tested in game by the owner 2026-12-12 ("OK": B.O.N.E.R. in EFT + quest cards); the
packaged core / EFT files equal the dev mods except FORESKIN.ini (Skin=Vanilla, no test keys), Vanilla skin.ini (repo,
owner's choice), version / comment lines and docs. TTW icons, S.H.A.F.T., S.A.C.K.: no new upload (S.A.C.K. on this
branch has unreleased log changes = a later 1.0.4). CONDOM is NOT in this branch (stays on chat/condom).
After the upload: merge release/1.4.0 into main (owner, terminal).

## Memory cuts for big load orders without a heap replacer (2026-12-13, owner "說明 + 全部減量") - BUILT, NOT DEPLOYED, UNTESTED in game
- chat/mem-trim (from main f9ec9dc): f23f9bb heap replacer note (READMEs + Nexus texts); a91a885 Verbose "count (...)" log lines (CountXml/CountLog); 9dae2c4 flip-books on sprite sheets (FlipSheet.gek, 33 sheets + Sheets/*.ini sidecars, Debug:NoSpriteSheet=1 = old frames).
- chat/sack-lazy (from chat/sperm-sizes 102acf9): 80128ae unsearched/halo DXT5; b3a6d8d grid built on first open (Grid.gek, Debug:NoLazyGrid=1 = old).
- chat/condom-mem (from chat/condom 50e8b01): 4161db5 crack_l1..3 at 1024x572 (lines look softer).
- Skipped: lazy notifications (clashes with Gen/faders/slots/DLL snapshot, ~0.2 MiB left after sheets); trait trim (the DLL PushVis live-sets every _xsL_k/_xhL_k; needs a DLL change; Frame.gek 20977/21000 bytes).
- DEPLOYED 2026-12-13 12:31 (backup deploy-20261213-123109-mem-trim); owner "feel ok". Runs 12:34 / 12:38: load frame 2204 -> 3255 / 3369 ms (Icon "rest" +1.7 s, not a cold cache), flip-book drain after the load 5928 -> 669 ms, S.A.C.K. grid 98 ms on first open, same widgets / warnings.
- Step 2 a8779d8 DEPLOYED 12:43; runs A 12:45 (sheets 1745 ms, 1721 of it the inject = picture read; ini 23 ms) and B 12:47 SheetLateTex=1 (load frame 1496 ms, but the reads moved into the CONDOM build: longest frame 77 -> 488 ms). Step 3 (BUILT, NOT DEPLOYED): late pictures on by default, FlipLate waits for _HSF+SysIsSkinReady, one a frame, logs each frame after a set and the longest. Was: FlipSheet timing line "load times of the sprite sheets" (ini read / Layer / inject / rest, always on; per sheet with Verbose) + [Debug] SheetLateTex=1 (default off): sheet tile injected without a picture, FlipLate.gek sets it one a game frame after the load and logs the ms. No Sheets ini cache: GetINIString is ~0.4 ms through MO2 (NOTES 2026-12-10), 28 reads ~12 ms - not the 1.1 s.
- Run 13:15 (64f79b9 deployed 12:50): load frame 1794 ms, addons 4839 ms (longest 76), sheet picture frames: figure sheets 3296x696 449-518 ms each, clock 65-70, notify 24-87. Step 4 (BUILT): [Debug] SheetMaxSide (default 2048, -1 = no limit) - the figure sheets fall back to lazy frame tiles; sheet files kept.
- Test: sheets show the right frame (clock, notify spin, posture figures), crop/zoom as decomp says, S.A.C.K. first-open hitch, Verbose count lines.

## Non-English text / CJK fonts (chat/cjk-fonts from main 5acd219, 2026-12-14) - BUILT, NOT DEPLOYED, UNTESTED in game
- S.A.C.K. Font=0 follows the skin's FontText / FontBold (SACK/OptFont.gek) at the skin's [Fonts] Fit (zooms x Fit,
  grid names via *SACKFz). FontFit cache per ini (*HSFFit<n><file>). Editor: FontOf expands [Opt.*] (live pushes set
  font 3 on every EFT text before), Fit in live text zoom, font combos: 27 / 28 + "follow option" entries.
  READMEs (core, EFT, S.A.C.K.) "Non-English text / 中文", Skin Guide [Fonts] Fit<n>.
- DLL a31bfd490bf34db4 (main-based). Dev stack (chat/bank-ispclip f0da767) + the same patch: 9eb651c2659b4551 in
  HSF_dev_attic/cjk-fonts/. editor-snapready / bank-ispclip need the patch (applies with offset 209).
- Check: EFT FontText=7 / FontBold=8 -> S.A.C.K. title, item names, SEARCH, UNSEARCHED in font 7/8 at Bender size;
  F11 drag of an EFT text keeps Bender (or the option's font); font combo shows "[Opt.FontText] = 27 Bender";
  chat/sack-lazy builds the grid later - *SACKFz is set in Build.gek, still there.

## EFT skin options for 1.4.1, split by widget (chat/eft-options from chat/notify-l10n ad05bc5, 2026-12-12) - NOT DEPLOYED, NOT RUN in game
- Owner picked options 1,2,3,4,6,8,10,11,12,13,14,15 and "headings on one Options page". EFT [Options] now 37 options
  under 12 headings: AmmoMode (Off default, = the old Enabled=0), Needs, ShowLoc + Clock 12h (clock\d2_#.dds,
  LocH1x12, LocAmPm), ShowCompass, ShowSneak, ShowEnemyBar / ShowEnemyName, ApShow / ApBelow, HpLow, NtfCards /
  NtfSeconds / NtfTrackerMode (Notify.ini default), AccentColor (NtfLime), TextColor (Bone), Opacity.
- Core: heading kind (Options.gek + editor, DLL 9bd673557e421149), PalCol.gek (@Name,alpha; @Opt palette in
  gradients - ColorBy), OpaMul.gek ([Skin] Opacity= in Color / ColorBy / Compass), NotifyMsg Age reset on merge.
- To check: FORESKIN.log has no "cannot be read" / "is not an option"; Options page headers; each option (live ones
  at once, restart ones after a restart); 12 h clock + AM / PM position; opacity slider fades the whole HUD
  (B.O.N.E.R., compass markers too); Text colour changes the posture armour gradient and Bone texts; Accent colour
  the card glyphs and the done objectives; load time unchanged (OpaMul per colour).
## First-load trim C: addons built after the load frame (chat/addon-defer from main 0e23074, owner 2026-12-13 "合併,接著做 C") - DEPLOYED 2026-12-13 00:51 (chat/addon-defer-dev), TESTED 00:55 (owner "seem ok": load frame 3309 -> 1723 ms, longest frame 3370 -> 1798, same counts); fixes deployed 00:59; DLL snapshot wait chat/editor-snapready e4c41e4 (DLL b5404e639ba9314c) DEPLOYED 01:06, TESTED 01:12 (owner "seem ok": snapshot after the build, 308 widgets, 464 colour slots; CONDOM starts after the addons)
- Addons.gek queues the addons on HSF_Skin/HSFAq; AddonDrain.gek (main loop, game mode) builds them AddonBudgetMs a game
  frame (AddonBeg / AddonOne per section / AddonEnd), then LoadEnd.gek (Gen, Foreign, load lines, LoadXc 0) and BootEnd.gek
  (SysIsSkinReady 1, FlipDrain, Hotkey, EditTick). [Debug] NoAddonDefer=1 = old path, AddonBudgetMs=10. NOTES 2026-12-13.
- C.O.N.D.O.M. Boot waits for SysIsSkinReady (chat/condom-ready from chat/condom).
- Check in game: same widget / addon counts as before; "load frame done in" much under 3309 ms; "addons: built after the
  load in N game frames ... longest game frame"; addon faders start hidden (no flash); quickload in the middle of the
  build carries on ("addons: still being built"); F11 / editor work after it; editor colours (colours.txt, see NOTES risk);
  C.O.N.D.O.M. visor cracks / HelmetOverlay switch; NoAddonDefer=1 gives the old log.

## First-load trim A + B (chat/load-trim from chat/bank c1e992d, owner 2026-12-12 "做 A+B") - DEPLOYED 2026-12-13 00:03 (chat/load-trim-dev 098ed05), TESTED in game 00:06 (owner "feel bit faster": 3917 -> 3309 ms, Gen 466 -> 34, same widgets / warnings), MERGED into main (cherry-picked onto main as chat/load-trim-main, without chat/bank)
- A: fewer ini reads (IfSetA.gek, IniOnce.gek, Bar / Rect via section, Pal via load cache); B: Gen compiles one file a
  game frame after the load (GenDrain.gek, HSFGq). [Debug] NoReadTrim=1, NoGenDefer=1 = old paths. NOTES 2026-12-12 chat/load-trim.
- Check in game: same widget count / warnings in FORESKIN.log; Verbose=1 Generated/skin.xml identical with and without
  NoReadTrim=1; "load times" lines vs 4317 / 2310 / 1395 / 470; four "gen: zGen<K> runs instead of" lines + "gen: deferred
  compiles done"; texts / fades / hide delays still work; quickload right after a load still ends with all four swapped.
- Next (not approved): pass the section array to the widget scripts (needs room in Frame / Loader), addons built in
  slices over later frames (see NOTES study).

## B.O.N.E.R. built into the EFT skin (chat/eft-boner from chat/limb, owner 2026-12-12 "內建,照 S.H.A.F.T. 的做法") - DEPLOYED 13:10, UNTESTED in game
- Core: Scale= also for skin widgets (Loader.gek -> WScale.gek; editor ScaleOf / RunLayouts), DLL d90dfec51eed9185.
  Loader.gek is ~20990 of the 21000-byte limit (three log lines shortened to fit) - move something out before adding.
- EFT skin.ini = dev copy + 178 Bnr* widgets, Options 5-18 (defaults: Show Always, 4 slots, figure 130 %), Includes+=BONER;
  pictures textures\FORESKIN\Skins\EFT\boner, figures config\FORESKIN\Skins\EFT\boner\figure\<EFT|UMP45|VaultBoy>.
- To check: panel shows (FORESKIN.log no Scale= / Texture errors), figure 130 % and the size sliders after a restart,
  Figure option lists EFT / UMP45 / VaultBoy, drags of the panel and of a child in the editor land right, the separate
  addon is not loaded ("addon BONER" absent in the log), load time.
- After the OK: release candidate (EFT zip + core zip with the new DLL / Loader / WScale, README / Nexus EFT text).

## S.H.A.F.T. 2.0 - six figures in one addon + in the EFT skin (chat/shaft-figures from chat/eft-options b336645, 2026-12-12) - BUILT, NOT DEPLOYED, UNTESTED in game
- Folder option ShaftFigure (SHAFT, Operator, VaultBoy, SHAFTClear, OperatorClear, VaultBoyClear), ShaftShow, ShaftColors,
  ShaftOff, ShaftSize; pictures 1.5x shown size DXT5 (35 MB a copy). IfSet.gek: [Opt.]/[Ini:] in IfSetting.
- Test in game: each of the 6 figures (stand / crouch / prone, armour + helmet colours, Off layers on the Clear ones,
  Operator's tone), Options page lists the 6, Size 50/150/200 (stays on its bottom-left corner), Show Combat / Weapon,
  Colours Hud, FORESKIN.log has no "[Ini:...] not found" / "not built - IfSetting" lines for layers that should be
  there, load time of the skin.
- Replaces chat/posture-small (97ac542, not merged, not deployed). Old shaft_* folders stay in the repo; package.py still
  packs them - decide before the next release (S.H.A.F.T. 2.0 = one zip; Nexus page text to rewrite).

## First-load hitch: lazy flip-book frames + Gen a file at a time + faders start hidden (chat/lazy-flip, 2026-12-12) - TESTED in game 11:47 (8.7 -> 4.2 s, no second freeze), MERGED into chat/limb d0eda76; dev runs LazyFlipPerFrame=2
- Icon.gek: frame 0 of each flip-book at load, the rest queued on HSFLz and built by FlipDrain.gek (Boot.gek, every
  frame, LazyFlipPerFrame default 3), then the flip-book warm-up again. Gen: zGen files written once each (GenTxt, GenReg).
- [Debug] NoLazyFlip=1, LazyFlipPerFrame=N, NoGenBatch=1 (defaults need no ini change). NOTES 2026-12-12 chat/lazy-flip.
- Check in game: load time A/B, "flip-books:" lines, posture / clock / notify spinner animate after ~1-2 s, no S.H.A.F.T.
  lag on first stance changes, "gen: written" split; then decide a real Gen cache and the per-picture bench.

## EFT notifications (chat/notify from chat/limb 792c69f, 2026-12-11/12) - BUILT, UNTESTED in game
Probe rounds 1-3 done (notify_probe/, results NOTES "2026-12-11/12 chat/notify"). The feature (Skin Guide section 18):
core NotifyStart / NotifyMsg / NotifyPush / NotifyCopy / NotifyQuest / NotifyQEnd (+QDone/QFail/QReg/Trim) / DxNotify.gek,
Config/FORESKIN/Notify.ini, channels Ntf* / Qst* / NtfB* (Bnr was taken by B.O.N.E.R.), textures FORESKIN/Notify/*.dds +
lib/notify (spin_0..11, box_0/1; tools/notify/make_tex.py), widgets tools/notify/skin_blocks.py (EFT: 45 widgets,
HideStock+=Messages, Options NtfTracker / NtfBanner; Vanilla: same set, HideStock unchanged, tracker / banner options off).
To test (user's profile has Smooth Notifications -> Auto steps back): Notify.ini Takeover=Force, or SN off in MO2.
Tested 2026-12-12: cards show ("Game saved" screenshot) after the "" precompile fix (8e7472c). Text centred, TestKey (F7,
NotifyTest.gek) and F11 re-reading Notify.ini added after that.
Untested / to check in game:
- the game's tile really hidden by StkMsgAlpha 0 (else: Messages x -9999 like the other HideStock parts)
- SetDefaultMessageTime QueueTime 0.25 makes the event come quickly (messages arrive one by one otherwise)
- IsPluginInstalled "ShowOffNVSE Plugin" is the right name (log: "ShowOff xNVSE is not installed" = wrong)
- Force with SN: SN's handler removed (CompileScript gives the same script?) and its NSM_B boxes gone
- Sv_Construct "%r" splits the two lines; "N Name(s) added" parse; merge xN; save spinner -> Game saved
- quest watch: objective done / new cards, active-quest change card, tracker flash + J hold, banner on complete / fail
- Rect Fill "A > B > C > D by Ntf<i>Hue" on the strip; lib:notify/spin_#.dds Frames path
- load time: +45 widgets (EFT load was ~5.5 s in the last log)
Later: card slide-in animation; stack direction option; strike-through for done objectives; Vanilla [Stock.Messages]
styling when takeover is off.

## Load speed (chat/load-perf from chat/condom b13e914, 2026-12-09/10) - TESTED in game (user "ok" 2026-12-10), MERGED into chat/condom (fast-forward); ships in 1.4.0
First load EFT + CONDOM + SACK: 5.1-5.9 s -> 2.8-3.0 s (2026-12-10 18:50 / 18:52). F11 with no change 19 ms (was est. 2-3 s).
What did it: skin.ini sections read once with JIP GetINISection (IniGet.gek) - GetINIString costs ~0.37 ms a call through
MO2; skin.xml + placement check only with Verbose=1; colours.txt batched (170 -> 5 ms); F11 pushes only changed keys.
Switches: [Debug] NoIniSection=1 (old key-by-key reads), NoExprCache=1 (no formula cache). LoadBench.gek / IniCheck.gek
are kept but not called (LoadXc.gek mode 0 says where to call them again). Details NOTES "2026-12-09 chat/load-perf" on.
Open:
- skin.xml A/B (Verbose=1, NoExprCache 0 vs 1, compare Generated/skin.xml) never done; the NoExprCache=1 file is in
  HSF_dev_attic/incoming/loadperf-ab/. The Expr / ancestor cache saves ~nothing (formulas 30-70 ms in all): candidate
  for removal (XcGet / XcPut / LoadXc cache part) after that A/B.
- What is left of the 2.9 s: InjectUIComponent ~0.85 s (real image / text tiles - not parsing, bench), Gen ~0.45 s
  (could reuse the generated scripts when skin.ini did not change - medium risk), Frame ~0.45 s, Layer ~0.25 s.
- GetINISection leaves out keys with an empty value or a value that starts with "=" (IniGet reads a missing Text= again).
- Ammo name without leading control characters (Caliber.esm BEL): not yet seen in the log (needs Verbose=1).
- S.H.A.F.T. / EFT posture figure "a bit laggy" (user 2026-12-10, existed before) - not looked at; ask which kind.

## Skin options v2: color kind (chat/skin-options-2 from chat/condom dadac86, user 2026-12-10 "第二版?" / "same using 編輯器") - TESTED OK by the user 2026-12-10 20:55 ("ok, it work"; after the Options.gek precompile fix 89dc56e and the editor sample key line fix d8ae019), MERGED into chat/condom 2026-12-10 20:58 (fast-forward), ships in 1.4.0
- [Options] OptionN=Name | Label | color | | r,g,b[,a]: Options.gek gives it a colour slot (HSFOpt/_nc, _c<i>, 16) and
  writes _HSF+OptC<c>r/g/b/a (Channels.xml). Colour keys read @Opt.Name or @Opt.Name,alpha (Color.gek + OptCol.gek),
  both sides of "A if COND else B", and through [Palette] (Accent=@Opt.Accent). Not in gradients (ColorBy), Compass,
  StockStyle palettes.
- Editor: Options page ColorEdit4 with alpha (live push 10/s while dragging, file written 0.4 s after it rests),
  default button compares the numbers; the widget colour picker lists the colour options (@Opt.Name).
- EFT: Option2=PlateColor (default 20,22,24,215 = the old plate colour), the 8 Plate= lines use @Opt.PlateColor.
- To test: picker changes plates live; see-through; default; restart keeps the value; Plates off still hides them.

## Skin options, like MCM (chat/skin-options from chat/condom f7be76a, user 2026-12-10 "照你的") - TESTED OK by the user 2026-12-10 20:16 (Plates toggle works, label layout fixed), MERGED into chat/condom 2026-12-10 20:19 (fast-forward), ships in 1.4.0
[Options] Option<n>=Name | Label | kind | spec | default (+ Help.Name) in skin.ini / addon.ini; Options.gek (Loader before the
skin's widgets, Addon.gek before each addon's) gives slots in HSF_Skin/HSFOpt (_n, _w<i>, _s<i>) and numbers in
_HSF+Opt<i> (Channels.xml, 64). Player values: Config/FORESKIN/User/<skin>.ini, User/Addon-<addon>.ini. Opt.Name in
formulas (Expr.gek), IfSetting=Options:Name=A (IfSet.gek). Editor: nav "Options" page (toggle / choice / slider,
default button, (restart) when an IfSetting uses it), "Options only" checkbox = [General] EditorPlayer=1 (no widget
list, HUD capture on, no group tags / prompt box). EFT: Plates toggle on the 8 dark plates.
- v2: color kind; an in-game key for the Options page without the editor.

## Prompt redesign (chat/prompt-anchor from chat/prompt-keyhide, user 2026-12-09 "完整版(分步部署)") - TESTED in game by the user ("seems ok" 22:49; key badge fix 207f155 applied to dev after that, look once), MERGED into chat/condom 2026-12-09 22:50 (fast-forward, with chat/editor-fold + chat/prompt-keyhide + chat/noname-prompt 0917743); ships in 1.4.0
- Open: the editor Prompt page not reported on yet; eft/ skin.ini differs from the dev copy (the user's in-game drags, 144 lines) - SYNCED dev -> eft/ 2026-12-09 22:52 (user "同步").
Why: the hidden stock prompt still anchored the widgets under it (22 [Stock.Prompt.<Type>] sections, X/Y/InfoX/InfoY
nobody sees), the editor sample did not float while the game did, so drags in the editor landed elsewhere.
- Stage 1 (88bcf25, deployed 2026-12-09 22:11, TESTED OK by the user 22:24): a hidden prompt (type Alpha 0) = fixed anchor: game's place +
  [Stock.Prompt] X/Y, or the floating box's top centre (DxFloat); the editor sample floats (screen middle).
  tools/prompt_anchor_migrate.py moved the old per-type offsets into MoveX/Y.<Type> (EFT: Container, Door, LoadDoor,
  Terminal; 78 values; marks [Stock.Prompt] PromptAnchor=2). Also brings chat/noname-prompt (0917743) into the branch.
- Stage 2 (626ec75, deployed 2026-12-09 22:25 with 3 + 4, UNTESTED): [Prompt] Rows / Gap; Frame.gek gives a listed row _sk (added to y), PromptLayout.gek
  (every frame while TgtOn) sets _sk = height + Gap of the rows above it that are visible. Inert until a skin has Rows.
- Stage 3 (deployed 22:25, UNTESTED): editor nav "Prompt" page (DLL ab448464fe38bd6d): anchor (Hide, Float, X/Y, FloatX/Y),
  stack editor (rows up/down/remove/add, Gap - needs a restart), type table (shown/hidden, floats, own keys,
  widget places, show / reset places / reset keys). Stock HUD float text says the sample floats now.
- Stage 4: tools/prompt_stack_migrate.py --rows A,B,C (rows' Y = first row's Y, their MoveY.<Type> dropped, backup).
  EFT rows (user OK 22:24, dev skin migrated 22:25): TgtWorth, TgtCarry, TgtEmpty, TgtOwned, TgtLock,
  TgtKeyNeed, TgtKeyHave, TgtHeavy; icons / badges / PrmAct / PrmName stay free).
- Untested guesses: a Text widget's tile height is a good row height; Sv_Split ", " skips empty pieces.

## Performance round 2 (chat/perf2, 2026-12-07: ROUND CLOSED by the user 21:55 - all tested in game; NOT merged)
Plan and instructions: `docs/PERF_PLAN.md` (read it after CLAUDE.md). Order: WP0 Bench v2 -> STOP, the user runs six
bench places (PERF_PLAN section 5) -> WP1 log (one previous file kept, quiet by default) -> WP2 MarkerTick (map-marker
filter, fewer strings, cached lists) -> WP3 slower intervals for event-like parts.
- WP0 built (commits 8574a92, 9b4d0b7; NOTES "2026-12-07 chat/perf2"): parts list from DataStart (_HSF+SysParts), foreign /
  StateTick / OverlayTick / S.A.C.K. / C.O.N.D.O.M. ticks, three sums, BenchMarkers, BenchLog, BenchFan, BenchDraw (A/B),
  one-off timings. ALL UNTESTED: that the new scripts compile, MapMarker as a GetRefsInCell base-form filter,
  GetWorldspacePersistentCell, the HSF_Skin/visible switch for the A/B (and that it comes back after a load / Ctrl + key /
  editor / menu during the 13 s), the S.A.C.K. Tick lines.
- Deployed 2026-12-07 (DEPLOYED.txt 20261207-120258): dev mods = chat/condom's core + WP0, S.A.C.K. 1.0.3 + the two
  timing lines, dev ini Bench=1 (set it back to 0 after the bench runs). Stage kept in HSF_dev_attic/incoming/perf2-wp0-stage.
- 2026-12-07 20:2x WP0 TESTED by the user: all compiled, six places benched (7 runs) - table and "what is expensive" in
  NOTES "WP0 bench results". Quiet 1.24 ms (was 0.54), combat 2.47, after combat 2.21. Biggest: the Recent channels
  (Data 0.37-0.47, 159 readers each), DxMarks in combat 0.9-1.0, MarkerTick outdoors 2-3 ms a call, log lines 0.35-0.8 ms.
  MapMarker base-form filter confirmed (same counts, 7x faster); persistent-cell form returns 0 - not usable.
  User 20:24: order OK - Recent cap, WP2, WP1, DxMarks.
- Recent cap (36900d1): TESTED OK 2026-12-07 20:41 - widgets still come and go; quiet Data 0.37 -> 0.10, in all 1.47 -> 0.96.
- WP2 A MarkerTick (0207210, deployed 2026-12-07, Bench=1): MapMarker filter, no MarkerSlot calls (one number array,
  one write loop), picture / distance text only on a change (M/_ti, D/_dq), clearing up to compass _lu. MarkerTickAlt
  fallback. UNTESTED: compiles ("MarkerTickAlt runs instead" must NOT be in the log); markers for quest, people (hostile
  colour), doors, places; distance numbers and their rows; interior / exterior; cell border; fast travel; markers that
  leave the compass go away. Not tested here: MarkerTextures=vanilla, DistanceSize=0 (Vanilla skin).
  Bench: wasteland 2.2-3.1 -> 0.38-0.41 ms a call, Megaton 1.03 -> 0.53 (compiled, no Alt). Looks in game: OK (user 20:57).
- WP1 (9bbfa51 Verbose, 9216a84 DLL log rotation): TESTED OK 2026-12-07 21:19 (rotation, 138-line session) - still to see:
  a second start replacing the .prev.log. Original test list:
  compiles; at a game start FORESKIN.log and FORESKIN_editor.log become *.prev.log (MO2: in overwrite\config\FORESKIN /
  game folder; the editor log's 2nd line says "logs kept as *.prev.log: ... 1"); a second start leaves exactly one
  .prev.log each; with Verbose=0 a session of play adds no "data:" / "sack:" / "prompt" / "edit: cursor" lines; with
  Verbose=1 they come back. S.A.C.K. changes (Boot / Tick / Open / Scripted, on 1.0.2 here; dev has 1.0.3 + patch) ship
  with the next S.A.C.K. version - port them onto chat/release-sack-1.0.3 then.
  Changelog 1.4.0: "FORESKIN.log is started new at every game start (the last one kept as FORESKIN.prev.log); what
  happens while playing is only logged with [Debug] Verbose=1; MarkerTick / Recent channels faster (perf round 2)".
- REVIEW 2026-12-07 21:3x (NOTES): DxMarks ran for nobody in the combat runs; the Recent cap does nothing in a fight.
- 8d9109a (user OK 21:30, deployed, Bench=1): DxMarks bones only while a Brackets widget shows (SysMkW0..3 / SysMkWn from
  Brackets.gek), as offsets from GetPos; otherwise place + size box, no arrays; no empty array a frame. DxMarksAlt.
  Recent in 0.1 s steps. BENCHED 21:54 (NOTES): DxMarks combat 0.99 -> 0.07 (no boxes) / 0.29-0.45 (boxes), Data 0.47 ->
  0.07, combat in all 2.47 -> 0.92-1.32. Boxes OK by eye (user 21:55). Earlier list: ("DxMarksAlt runs instead" must NOT be in the log); in power armour the
  boxes sit on the enemies as before - running ones too, no stepping; corpses (ragdoll) boxed; box appears when PA goes
  on with enemies around; "show when changed" widgets still work. Bench in combat out of PA (was DxMarks 0.99, Data
  0.47) and in PA. Not done (changed from the review): "return when no widget uses Mk" - a reliable test would need
  every channel reference (Expr, Text, Source, Color); the no-bones mode costs almost nothing.
- S.A.C.K. Tick.gek changed (two timing lines, Bench only): ships with the next S.A.C.K. version.
- User 2026-12-07: chat/perf2 goes on top of chat/condom (ships with 1.4.0). chat/condom 67cf08f merged into chat/perf2
  (merge commit; condom keeps going - merge it again when it moves on). Bench now picks up DxSuit / DxBody / DxView /
  DxMarks (SysParts), StateTick (HSFSt) and CONDOM\Tick.gek. When main.cpp changes here (WP1 log rotation), the DLL is
  built from this branch's main.cpp, which already holds condom's editor changes.
- CLOSED 2026-12-07 21:55. Result (bench, EFT + CONDOM + SACK): quiet outdoors 1.48 -> ~1.0 ms, indoors 1.47 -> 0.96,
  combat 2.47 -> 0.92-1.32, MarkerTick 3 -> 0.4 ms a call, no log lines while playing. Dev ini: Bench=0, Verbose=0.
  To merge (user's terminal, chat/perf2 contains chat/condom 67cf08f): after C.O.N.D.O.M. is done, merge chat/condom
  into chat/perf2 again if it moved on, then chat/perf2 into main - or ship both as 1.4.0 from chat/perf2.
  FORESKIN.dll in the branch = condom's editor + log rotation (4a8eb3264f69d16e); rebuild if condom's main.cpp changes.
  S.A.C.K. changes (Tick / Boot / Open / Scripted) go into the next S.A.C.K. version, onto chat/release-sack-1.0.3.
  Left for later (small): DxMarks with boxes 0.3-0.45 (8 slots of projections), Fade / Change ticks ~0.08 each (grow
  with widgets), SACK\Tick quiet 0.036, PlayerHeading fan-out 75 us a turn, a second start replacing .prev.log
  (unseen), the slow-array state (xNVSE array ids), editor skin.ini backup never made for files over 16383 chars
  (EditStart ReadStringFromFile limit - EFT skin.ini is 30 KB; the DLL could do it). WP5 native layer: not needed now.
  Scratch to delete by hand: HSF_dev_attic/incoming/perf2-wp0-stage, perf2-build, _to_delete/perf2-DataStart.gek.rej.
Note: the round-1 section "Performance (chat/perf ...)" further down still says "not merged" - its work IS in main
(Gen.gek, Bench.gek, the change-gated Dx parts); only the branch's last TODO commit 84000c0 is not.

## B.O.N.E.R. addon - built 2026-12-10 on chat/limb (commits after 6628bff), NOT DEPLOYED, UNTESTED
- **Core:** limb events (DxLimbReg / DxLimbEvt, JohnnyGuitar AV change event), LimbMin, LimbHitAge, HealOn,
  Hc*Next. Addon `boner/`; placeholders in `boner_placeholder/` (never ship).
- **To check in game:**
  - FORESKIN.log "limb events on";
  - one part flashes white and jolts per hit, and the panel border flashes;
  - a stimpak makes parts pulse green and refill;
  - no false flash on loading a save, and none after VATS;
  - Show modes; hidden in power armour;
  - the ring slots and their times;
  - the needs hours text; the rad pips;
  - the load line when over-encumbered;
  - the widget count stays under 256 (LMBPROBE off).
- **Deploy:** create the MO2 mod `FORESKIN - BONER (dev)`, copy `boner/config` by hand, then run deploy.sh.
- **Waiting on art:** figure (Gemini, cut_limbs.py), FillBox per figure, row icons, the 46 effect icons.

## B.O.N.E.R. - Fx core built 2026-12-10 on chat/limb, UNTESTED: Icon Source=Fx<i>Icon / Pic<i>, DxEffects.gek (Fx channels, every 15 frames), Effects.ini, core fallback icons, LMBPROBE ring test. To check in game: ring swaps pictures, times count down, withdrawal/needs/Well Rested show, GetEquipType on an ALCH gives 10-13, FORESKIN.log 'data: effect source' lines. deploy needs --with-config for Effects.ini.

## LIMB / health add-on (idea, NOT started - user 2026-12-06: "to do list, not now")
User does not want a plain copy of Player Limb HUD (another author's mod) - only if it does more. Picked as wanted:
- hit-location flash: the part whose condition just dropped flashes (+ a small floating damage number)
- status icon ring (Tarkov buff / debuff row): rad sickness stage, hardcore needs stages, active chems with time left
  (check JIP active-effect commands), addiction / poison only if readable
Other ideas offered (not picked yet): per-part % numbers, total HP line, immersive show-on-damage mode, crippled
effect text (verify game data), healing suggestion from inventory (Doctor's Bag / Stimpak / Hydra counts, NO MEDICAL),
companion mini figures. Built-in for the EFT skin like S.H.A.F.T.; hides in power armour for C.O.N.D.O.M.
Needs a human figure picture (Gemini prompt in chat, same colour code as the PA figure, tools/condom/cut_limbs.py).
Name (user 2026-12-10): B.O.N.E.R. - Biometric Overlay: Needs, Effects & Radiation. Design: docs/LIMB_DESIGN.md, icons: docs/LIMB_ICONS.md, probe: lmb_probe/ (branch chat/limb).

## UPLOADED (user 2026-12-09 00:46): FORESKIN 1.3.1 (+ EFT 1.3.1), S.A.C.K. 1.0.3, S.P.E.R.M. 1.1 are all on Nexus.
Their branches (chat/release-sack-1.0.3, chat/sack, chat/sperm-weapons) are still not merged into main.
1.4.0 / C.O.N.D.O.M. 1.0 release DELAYED by the user (2026-12-09 00:45).

## RELEASE FORESKIN 1.4.0 + C.O.N.D.O.M. 1.0 - packaged 2026-12-09 00:1x (chat/condom), NOT uploaded
Zips: HSF_dev_attic/release/1.4.0/FORESKIN-1.4.0.zip and FORESKIN-CONDOM-1.0.zip (the others in that folder are
rebuilt copies of unchanged addons - S.A.C.K. there is old: S.A.C.K. 1.0.3 is chat/release-sack-1.0.3, its zip in
release/SACK-1.0.3). Repacked 2026-12-09 00:4x after merging chat/perf2 (perf round 2 ships with 1.4.0). chat/noname-prompt
(tested OK 00:35) is NOT in it - ask the user.
C.O.N.D.O.M. ships the Visor layout only (user). Still open: Nexus pages (FORESKIN changelog 1.4.0, a C.O.N.D.O.M.
page), merge chat/condom to main after upload, CDMPROBE out of the dev mod, Text Rule= did not cut in game (not in
the Guide).

## C.O.N.D.O.M. (power armour HUD add-on) - chat/condom, status 2026-12-06 15:30
Design: docs/CONDOM_DESIGN.md, log: docs/NOTES.md. Needs FORESKIN 1.4.0 (core changes on this branch).
WORKS in game: core channels (DxSuit/DxBody/DxView), state layouts [W@State] + Hide=1, IfMod/UnlessMod, 160 slots,
skeleton, defense panel + limb figure, boot/shutdown, noise/cracks/warnings, kill confirm, ammo, inertia, sounds +
Helmet Overlay hand-over, typed POST + emblem scroll (slower, Var4 settle clock - Enclave ok), Widget=Brackets +
DxMarks (boxes on every hostile, corpse KIA boxes).
WRITTEN, NOT RUN: Brackets polish (TextFor=Focus, FarDist/FarAlpha, DeadFade, AimScale/AimPad); faction theme
colours; NCR salvaged no-power gag; Outcast boot; per-faction emblems except those seen.
Open: sounds from the game's BSA (servo / hydraulic / clank); per-model colours (idea); typewriter for other texts.
Release prep: Skin Guide (state sections, IfMod/UnlessMod, SkinScale, Var0..7, new channels - Brackets/Mk done),
default Theme - done (Faction; Enclave blue, Outcast red), US Army seal on Nexus (logo_5) - done (Fallout Department of the Army seal), Nexus page, package
FORESKIN 1.4.0 + C.O.N.D.O.M. 1.0, remove CDMPROBE from the dev mod, editor DLL 1.4.0-dev build string.

## Editor QoL (chat/editor-qol-2 = chat/condom + chat/editor-qol, worktree FORESKIN-wt/editor-qol-2, 2026-12-09) - TESTED OK by the user 2026-12-09 21:29 ("ok, that is done"; group tag drag + undo seen in the log), MERGED into chat/condom 2026-12-09 21:30 with chat/empty-plate (ships in 1.4.0)
Deployed 21:26 with chat/empty-plate (Text.gek: no plate behind an empty text - the dark square under the prompt). DLL a9b0099d543402a3.
HSF_EDITOR_VERSION stays 1.4.0 (part of the unreleased 1.4.0, user 2026-12-09). chat/editor-qol (from main) is the same work on the old base - keep this one.
1. Ctrl+Z undo, Ctrl+Y / Ctrl+Shift+Z redo (new redo list g_redo; Redo button), Ctrl+F = find field. Arrow keys move
   the selected widget 1 pixel of its file (Shift 10) through the drag path (MoveWidget / SetMoveKeys: formula X / Y,
   MoveX/Y.<Type>); a row of nudges within 1 s = one undo step. Not while a field / control is in use.
2. Window place and size: ImGui's own ini, Data\Config\FORESKIN\FORESKIN_editor.ini (Settings: "Reset place").
3. Ctrl+F focuses the find field chat/condom already had; a match now also lists the widgets it is inside (indented).
4. Settings > Editor window: Size slider (x0.5 - x2.5, [General] EditorScale), font atlas rebuilt live.
5. Group boxes ([General] GroupBoxes=1): every widget with children gets a box + name tag on the HUD; drag the tag =
   move the parent (snap to screen / other widgets / grid like EditTick, Ctrl = free, live while dragging, one undo
   step), click the tag = select the parent. DLL only (DrawGroupBoxes), EditTick.gek unchanged: the tag is an ImGui
   window, so the HUD hit test is off while the mouse is on it (SysEdCapture). Tags under the editor window are inert.
To test: see the report in the project thread.

## Release 1.3.1 (chat/release-1.3.1, packaged 2026-12-05 20:2x, UPLOADED - user 2026-12-09)

## S.P.E.R.M. 1.1 (branch chat/sperm-weapons, 2026-12-05) - packaged, NOT run on Windows, NOT merged
- Weapon icons (silhouette + detail, both sides) for every weapon of the load order -> MO2 mod "FORESKIN Local Weapon
  Icons". Ran on the user's profile with the system Python: 781 / 781. Zip: HSF_dev_attic/release/sperm-1.1/SPERM-1.1.zip.
- Before upload: run SPERM.bat on Windows (or the user's Proton/Wine); GitHub release sperm-v1.1; S.A.C.K. / FORESKIN
  page texts: mention weapon icons (no S.A.C.K. needed for them). After it: the TTW Weapon Icons file is optional
  (S.P.E.R.M. makes the same for a TTW player).
## Release 1.3.1 (chat/release-1.3.1, packaged 2026-12-05 20:2x, NOT uploaded yet)
Content: PlateY= (FORESKIN), EFT skin with the S.H.A.F.T. Smooth figure + PlateY=-3. Version strings 1.3.1: Boot.gek,
README, main.cpp, DLL (its one "1.3.0" string patched again - editor source unchanged), EFT README (needs 1.3.1).
Nexus texts: FORESKIN + EFT (New in 1.3.1, Files tab, changelog). Zips: HSF_dev_attic/release/1.3.1/ - upload
FORESKIN-1.3.1 and FORESKIN-EFT-1.3.1; TTW icons unchanged (same content as 1.3.0, no upload); S.H.A.F.T. Smooth
1.1 zip for the S.H.A.F.T. page if not uploaded yet. Checked in the zips: 1.3.1 strings, PlateY, 96 figure
pictures, Includes=SHAFT,SHAFT_Smooth, no B42Inspect / probe / local files.

## EFT skin: built-in figure = S.H.A.F.T. Smooth (chat/eft-smooth-figure, 2026-12-05 19:5x; TESTED OK by the user 20:06 "look good")
User: pick the 'FORESKIN - SHAFT Smooth (dev)' figure into the EFT skin. eft/textures/.../posture: the 96 Smooth
pictures (old 9-frame 0..8 overwritten); [Posture*] Size 270x152, Frames 24, Frame = min(PostureAnim,1) * 10 +
max(PostureAnim - 1,0) * 13; Includes=SHAFT,SHAFT_Smooth. Same edit on the user's dev EFT skin (his X / Y kept).
To check: figure animates stand / crouch / prone smoothly, not stretched, helmet / armour colours, does the wider box
(270 vs 176) overlap the HP / status widgets - drag in the editor. Changelog: "EFT: the posture figure is the new
smooth 24-frame drawing (S.H.A.F.T. Smooth)."

## Plate text centred up / down (chat/plate-centre, TESTED OK by the user 2026-12-05 19:20: "ok, it work")
Text widget key PlateY= (pixels, scaled; minus = plate up). Bender letters sit high in the line, so the plates hung
under them; EFT skin: PlateY=-3 on all 9 plated texts. Changelog line for the next release: "Fix: EFT prompt texts
centred in their plates (new Text key PlateY=)."

## Released
**1.0.1 is on Nexus** (2026-11-30, uploaded by the user): FORESKIN (mods/100740), EFT skin "F.O.R.E.S.K.I.N. - Escape From Tarkov Hud" (mods/100741), optional file
"TTW Weapon Icons" on the FORESKIN page. Zips: `HSF_dev_attic/release/1.0.1/`. Built from `chat/release-1.0.1`
(= main 5f99ab4 + dev skin layouts, version strings, READMEs, Nexus texts with the real links).
Checked: the EFT 1.0.1 zip has no `compass/` folder and no `ring.dds`.

## Release 1.3.0 + S.A.C.K. 1.0 + S.P.E.R.M. 1.0 (packaged 2026-12-05 17:0x, last S.A.C.K. fixes 17:47, UPLOADED by the user - said so 2026-12-05 18:17; S.A.C.K. page ID not recorded yet)
Branch `chat/release-1.3.0` (worktree FORESKIN-wt/release-1.3.0) = main 63efa36 (detail weapon icons, S.H.A.F.T.
Smooth addons, S.A.C.K. merged by the user) + version strings 1.3.0 (Boot.gek on chat/sack already; EFT README; editor
DLL 28ac09393805d704 = the 1.2.0 DLL b040ea52bd1a60db with its one "1.2.0" string patched to "1.3.0" - the editor
source did not change since 1.2.0 and the llvm-mingw toolchain is not on the device; main.cpp's HSF_EDITOR_VERSION
says 1.3.0 for the next real build) + changelogs (FORESKIN: detail weapon pictures, library; EFT: detailed weapon
picture) + Nexus texts (FORESKIN, EFT, new S.A.C.K. page with the S.P.E.R.M. section; S.H.A.F.T. unchanged).
Zips + texts: `HSF_dev_attic/release/1.3.0/`: FORESKIN-1.3.0 (FOMOD), FORESKIN-EFT-1.3.0, FORESKIN-TTW-Weapon-Icons-1.3.0
(NEW upload: detailed pictures added), FORESKIN-SACK-1.0, SPERM-1.0.zip (for GitHub, release tag sperm-v1.0), the
S.H.A.F.T. zips (same content as the uploaded ones - NOT to re-upload).
Checked in the zips: DLL / Boot say 1.3.0, Skin=Vanilla, 01 HUD = hud_main_menu.xml only, no probe / Generated /
backup files, the 8 Lib*.gek in core, EFT skin uses Source=WpnIconDetail, S.A.C.K. ships its repo default place
(X=225 Y=-294, not the user's dev drag) and no items_local.ini / Local pictures.
NOT RUN: the patched DLL (deployed to the dev mod: look for "HSFEditor 1.3.0 loading" in FORESKIN_editor.log).
NOT checked in game before S.A.C.K. 1.0: a theft, Shift / Ctrl + Enter, R take all, the fixes "putting things in no longer resets the search" "the search is kept in the save", the short names, the short search of an empty container (17:1x - 17:4x). S.P.E.R.M. not run on Windows.
Order: S.A.C.K. page first, then LINK-TO-SACK in the FORESKIN / EFT texts; GitHub release sperm-v1.0 (repo public)
for LINK-TO-SPERM. After the upload: `git merge --ff-only chat/release-1.3.0` from FORESKIN-source (user).

## Release 1.2.0 (packaged 2026-12-03 23:2x, UPLOADED to Nexus by the user - said so 2026-12-03 23:56; S.H.A.F.T. page ID not recorded yet)
Branch `chat/release-1.2.0` (worktree FORESKIN-wt/release-1.2.0) = main f7eef5b + chat/bender-2x (2x Bender fonts, the
user looked at them in game: fine) + chat/compass-icons (EFT markers/1..19.dds - main's EFT skin.ini already said
MarkerTextures=markers but main had no marker pictures) + version strings 1.2.0 (Boot.gek, READMEs, editor DLL
b040ea52bd1a60db = source of a1534bcc6c76a953 with HSF_EDITOR_VERSION "1.2.0"; the "-dev" rebuild differed only in
the PE timestamp) + changelogs + Nexus texts (FORESKIN, EFT, new S.H.A.F.T. page: one page, three main files).
Zips + texts: `HSF_dev_attic/release/1.2.0/` (FORESKIN-1.2.0 FOMOD, FORESKIN-EFT-1.2.0, FORESKIN-SHAFT-1.0,
-SHAFT-Operator-1.0, -SHAFT-VaultBoy-1.0; the TTW zip is unchanged - not re-uploaded).
Checked in the zips: DLL / Boot say 1.2.0, Skin=Vanilla, 01 HUD = hud_main_menu.xml only, no probe / Generated /
backup files, EFT: 19 markers, 2x fonts, no compass/ or ring.dds, every texture in skin.ini exists. Every file equals
the dev mods except docs, version strings, the user's dev config (Skin=EFT), the dev Vanilla skin (older + Float=1
test), the dev EFT skin's [Foreign.B42Inspect] (his own B42 Inspect place - left out) and the dev SHAFT addon.ini
(test drags from 2026-12-03 19:54 / 20:19 - the repo default ships).
NOT RUN: the 1.2.0 DLL / Boot.gek (only the version string changed). Quick check: install the zip in MO2, start, look
for "FORESKIN 1.2.0 active" in FORESKIN.log and "HSFEditor 1.2.0 loading" in FORESKIN_editor.log.
Nexus: AI disclosure is asked in the upload form since 2026-11-03 (existing pages by 2027-01-02); the page texts
carry a suggested tag + explanation - the user decides. Order: create the S.H.A.F.T. page first, then fill
LINK-TO-SHAFT in the FORESKIN / EFT texts.
After the upload: merge into main (user, terminal: `git merge --ff-only chat/release-1.2.0` from FORESKIN-source).

## Release 1.1.0 (packaged 2026-12-02, UPLOADED to Nexus by the user - said so 2026-12-03 00:36)
Branch `chat/release-1.1.0` (main ab9e2bb + Vanilla dev layouts, version strings, editor DLL rebuilt as "1.1.0" (same
code: a rebuild with the old string differs from the old DLL in 2 bytes only), READMEs, Nexus texts + changelogs).
Zips + texts: `HSF_dev_attic/release/1.1.0/`. DLL + Boot.gek deployed to the dev mod for a quick start test.
After the user's test + upload: merge into main (user, terminal: `git merge --ff-only chat/release-1.1.0`).

## Branches (2026-12-02)
| Branch | State |
|---|---|
| `main` | ab9e2bb: chat/prompt-types (fast-forwarded by the user) + chat/eft-needs (holds chat/sneak-gauge) merged (2026-12-02) |
| `chat/prompt-types`, `chat/sneak-gauge`, `chat/eft-needs` | merged into main. Still not checked in game: Vanilla per-type layouts (converted), the long-name rise (_tz) |
| `chat/preview-tool` | b0833c5, NOT merged - `tools/preview`: HUD preview in the browser |
| `chat/prompt-owned` | TESTED OK by the user 2026-12-02 22:36, NOT merged (fast-forward of main: user's terminal) - OWNED only on types that can be stolen and never while pickpocketing (TgtPickpocket), steal / pickpocket picture replaces the type picture and turns red, TgtBadge = lock / box only, editor DLL 38fcd13044aeba1e (Stealing grey on never-stolen types, Pickpocket sample). All deployed. Not in the packaged 1.1.0 zips |
| `chat/foreign-hud` | TESTED OK by the user 2026-12-03 00:09 (B42 Inspect text moved in game), NOT merged (fast-forward of main: user's terminal) - [Foreign.<name>]: move / hide other mods' HUD parts (B42 Inspect ...), Foreign.gek + ForeignTick.gek, Loader call, editor page "Other mods' HUD" (DLL ec37e499d6d542d7), Skin Guide section 11 (old 11-13 -> 12-14). Changelog line for the next release: "New: move or hide HUD parts that other mods add ([Foreign.<name>], editor page Other mods' HUD) - e.g. B42 Inspect's text." |
| `chat/ashcrow-fixes` | TESTED OK by the user 2026-12-03 19:15 (ammo name; hide rules seen with it), NOT merged - three bugs from Ashcrow22's Nexus post (2026-12-02): white box as weapon icon while unarmed (EFT Immersive=0), editor cursor gone over the editor window below 1440p, ammo name only in the editor. Editor DLL 7297392dab35b991 (main source + cursor line). See the section below. Changelog line: "Fixed: white box as weapon icon with no weapon out; mouse cursor hidden by the editor window below 1440p; ammo name missing with a weapon's normal ammo." For the release after 1.1.0 (1.1.0 is uploaded without them) |
| `chat/float-prompt` | 2026-12-03, deployed, NOT RUN in game - the floating prompt ([Stock.Prompt] Float=1, see its section below). Editor DLL 80c910d3d211ac44 |
| `chat/perf` | tested OK 2026-12-02, NOT merged - limits 96 / 64, Bench, generated tick scripts, change-gated data parts (see Performance) |
| `chat/location-clock` | 2026-12-03, panel seen working in game (23:01), NOT merged - EFT skin location + clock panel (top right, on arrival, drum digits) and the framework's clock / place channels (DxClock.gek). See the section below |
| older `chat/*` | merged |

The dev mods hold chat/prompt-types + the sneak-gauge / eft-needs patches (see `HSF_dev_attic/DEPLOYED.txt`). Do not run
`tools/deploy.sh` from one branch while the other's patches are in the dev mod: it overwrites them (happened
2026-12-01 23:55, restored from the deploy backup) - copy only the files you changed, and log it.
Git merge does not work in the sandbox (lock files, no unlink): merge file by file with `git merge-file`, then
`git commit-tree -p HEAD -p <other>` + `git update-ref` (see the prompt-target merge commits). A fast-forward of
`main` in `FORESKIN-source` also fails here (git must unlink files) - the user runs it in their own terminal.

## Next steps, in order
Done 2026-12-02: main fast-forwarded to chat/prompt-types; sneak-gauge / eft-needs tested by the user and merged.
1. Answer Ashcrow22 on Nexus: MUX-style weapon icons are in 1.0.1 (vanilla + DLC; TTW as optional file). Their 2026-12-02
   bug post (3 bugs) -> `chat/ashcrow-fixes`; ask them for skin (EFT?) and resolution (1080p?) to confirm.
2. Check the Vanilla skin's per-type prompt layouts in game (converted from the EFT ones).
3. Decide with the user: merge `chat/preview-tool` or leave it (ask its chat for status first).
4. Prompt roadmap step 2 leftovers (compare with equipped, container loot preview) / the loot menu (below).
5. Next release: bump `HSF_EDITOR_VERSION` in `editor/src/main.cpp` (still "1.0.1-dev" in the DLL).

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
   - **Prompt types — step A TESTED OK 2026-12-01** (EFT skin: [Stock.Prompt.Water] Hide=1 hides the water prompt,
     [Stock.Prompt.Door] Y=-150 moves the load door's prompt up (LoadDoor inherits Door), no nvse.log errors; types
     seen right: Item, Container, LoadDoor, Terminal, Person, Merchant, Water, Furniture, Activator. Not seen yet:
     plain Door, Book, Corpse, Creature, Bed, the benches, Radio, Casino). Open: GetUIString of _HSF+TgtPrmName /
     TgtName reads empty in StockTick (probe names blank) - check {TgtPrmName} in a Text widget.
   - **Skins synced 2026-12-01 23:00** (user: EFT dev looks OK): tools/skin_sync_types.py - every differing EFT
     section dev -> repo (24), Vanilla per-type keys dropped and converted again from the EFT dev skin (dev + repo).
     Vanilla per-type layouts are still converted values, not checked in game.
   - **Per-type layouts in both shipped skins (2026-12-01, user asked; NOT checked in game for Vanilla)**:
     tools/skin_prompt_types.py. EFT dev: the 9 untuned types filled (Furniture <- Bed; Workbench, Reloading,
     Chemistry, Cooking, Activator, Radio, Casino, Other <- Person; prompt keys + Tgt widget moves), then every
     [Stock.Prompt*] and [Tgt*] section copied into the repo EFT skin. Vanilla (dev + repo): each type = Vanilla's
     [Stock.Prompt] + (EFT type - EFT Default) * 960/1440; Tgt widget moves = EFT's * 960/1440. User decided:
     EFT [Stock.Prompt.Water] Hide=1 removed (dev + repo); the EFT dev's other changes (Sneak X=-929, Subtitles Y,
     XPBar / XPLevelUp Y, XP* Enabled=1) kept and copied into the repo EFT skin - repo EFT = dev EFT now.
   - **2026-12-01: no type inherits another any more** (user: changing Container moved Corpse) - StockStyle aHSFPar,
     Frame aHSFTwP, editor kPrmParent all 0 (= Default). The arrays stay, in case a parent chain is wanted again.
   - **Prompt icons (2026-12-01)**: the user drew them himself (Gemini, 4 x 2 sheets in HSF_dev_attic/incoming/icons,
     sheet_0..2); tools/prompt_icons/slice.py cuts them into core/textures/FORESKIN/Prompt/*.dds (128 x 128, white
     DXT3, brightness = alpha). All 32 done: prompt_<type> for every type (+ prompt_casino_alt), state_pickpocket /
     empty / locked / key / lockpick / hack / steal, compare_better / worse / same (sheet_3). Framework (TESTED OK by
     the user, 2026-12-02): DxPrompt sets TgtIcon / TgtBadge (picture paths) + TgtHasIcon / TgtHasBadge; Icon Source=TgtIcon /
     TgtBadge; none.dds (clear); example [TgtIcon] / [TgtBadge] in both skins (repo and dev copies). Later maybe: an Icon widget that picks its picture by TgtPrm
     (e.g. Texture.Door=...), example widgets in the skins.
   - **Prompt types — step C TESTED OK 2026-12-01** (Stealing preview, formula drags, sample on the real prompt,
     per-type Tgt places all used by the user): the Tgt widgets with the prompt types. Frame.gek: a
     widget whose ShowWhen names a Tgt channel is not forced on by Show all (shows when its own _vc holds); DxTarget
     previews sample data per SysPvPrm (locked box / door / terminal, key-only load door with the key, body, person)
     + SysPvSteal (editor "Stealing" box beside the drop-down); TgtPromptX/Y add the type's InfoX/Y minus Default's.
     Fixes the old "Show all piles every Tgt row up" problem.
     + Formula X / Y can be dragged now (user: "can't move the OWNED" - every Tgt row is TgtPromptY + Nu): the DLL
     changes the formula's last number term in its own unit (u or pixels) or appends " + N"; Frame.gek adds _ux / _uy
     to formula positions too, the DLL pushes the difference to the built formula there (live while the rest of the
     formula is unchanged). EditTick.gek also refused the grab ("placed by a formula") - now only without the DLL.
     + The editor's prompt sample now sits on the real prompt (Preview.gek reads Info; off the screen: StockTick's
     HSFStk _bx1/_by1, the place the game last gave it). Before, the sample sat at the usual place (y 560 + Y) while
     TgtPromptY followed the real prompt (y ~804 in the EFT setup), so OWNED dragged under the sample landed 280u
     above the real prompt (user screenshots 2026-12-01). Tgt rows placed in the editor before this need a new drag.
     + Per-type places for Tgt widgets (user: "OWNED's position needs to differ per type"): MoveX.<Type> /
     MoveY.<Type> in the widget's section (pixels, parent types inherit, Default 0). Frame.gek: widgets whose ShowWhen
     names Tgt get _tw=1, _t<n>x/_t<n>y, x/y + _tx/_ty, and a line in HSF_Root/HSFTyW (_n, _w<i>="|name");
     StockTick copies the TgtPrmSet type's moves into _tx/_ty. Editor: drag with a type picked -> MoveX/Y.<Type>
     (Default: the X / Y formula, every type follows); widget page shows Move X/Y (<Type>) with grey/reset. Works
     (user, after declaring HSFTyW _w0.._w39).
   - **Prompt types — step B TESTED OK 2026-12-01** (user: looks good; drags saved to [Stock.Prompt.Bed] / LoadDoor /
     Door, Default still to [Stock.Prompt], no FORESKIN errors in nvse.log). Sample values (VAL 4 / WG 0.75, Rads / H2O)
     show now (user); the one-off "sample probe" block is removed again. Was: editor DLL drop-down (Stock HUD page + a box beside the
     prompt sample), per-type sample strings / info row (_row), drags + numbers to [Stock.Prompt.<Type>] (grey =
     inherited, "reset" drops the own key), TgtPrmSet (editor Default = [Stock.Prompt] set on an item sample).
     Sample WG / VAL labels were swapped against the game (probe: left group = VAL, right = WG) - fixed in the
     sample, Skin Guide and editor help. One-off "sample probe" log in StockTick (why the sample values did not
     show) - remove once read.
     Was: DxPrompt.gek (+Alt)
     -> TgtPrm / TgtPrmName; StockStyle reads [Stock.Prompt.<Type>] with parents into HSF_Root/HSFPrmT; StockTick
     copies the shown type's set and logs "prompt probe <Type>" once per type. Step B = the editor DLL (drop-down,
     per-type samples, saving to the type's section; `_HSF+SysPvPrm` already picks the preview type). Until B the
     editor's prompt drags still go to [Stock.Prompt] while the sample shows the preview type (default Item).
   - **Prompt types (plan, 2026-11-30)** — one finer `TgtPromptType` channel in DxTarget,
     used by (a) per-type prompt layouts and (b) the per-type icons above. See NOTES.md "Prompt types".
     - Types: Default / Item / Container / Door / LoadDoor / Locked (key / pick) / Terminal / Person / Merchant /
       Corpse / Water / Chair / Bed / Book / Workbench / Reloading / Chemistry / Cooking / Radio / Casino / Activator.
     - Detection (own code, DIP only read as reference): GetType of the base (28 door, 27 container, 39 furniture,
       23 terminal, 21/51 activator, 42/43 actor, GetIsItem); IsLoadDoor, GetLocked + key, GetNumItems, GetDead,
       GetMerchantContainer, GetActivatorWaterType; ground water = `GetCrossHairWater && GetIsActivationPromptShown`
       (today DxTarget drops water: no real ref). Book / Sleep / Pickpocket from the key-line text, workbenches etc.
       from name keywords -> keep the keyword list in an ini (other languages / renamed objects), not hard-coded.
     - Layouts: `[Stock.Prompt.<Type>]` holds only the keys that differ from `[Stock.Prompt]` (inherit the rest).
       StockStyle loads every set into `_HSF+StkPrm<Type>*`; the switch copies the current type's set into
       `_HSF+StkPrm*` in DxTarget (same frame as the detection, no one-frame jump). XML unchanged. First version:
       X/Y + part offsets + Sep + Hide + Alpha; font / colour per type later.
     - Editor (DLL): a box around the prompt sample with a type drop-down (ImGui window at HUD units * H/960, like the
       snap guides); sample strings per type via SetUIString (Door: Open / Door to Freeside, Water: Drink ...,
       no WG/VAL where the type has none); numbers + drags save to the selected type's section; inherited keys grey
       with a reset button.
     - Probe first: log the game's prompt layout per type (door / terminal lock line is probably not the WG/VAL tile
       pair; `_HSF+PrmLay*` only updates on item prompts).
     - Before starting: in the editor sample VAL / WG sit on top of "Sample Item" and their values (0.75 / 4) do not
       show — ask the user if that is their drag or a bug.
3. **Hard — BUILT 2026-12-03 on `chat/float-prompt`, NOT RUN in game**: the game's own prompt floats over the thing
   like DIP: [Stock.Prompt] Float=1 (+ FloatX / FloatY / FloatEdge / FloatMax / FloatSmooth, per type Float / FloatX /
   FloatY). See "Floating prompt" below.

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

## chat/ashcrow-fixes (deployed 2026-12-03 00:16, UNTESTED)
Ashcrow22 (Nexus, 2026-12-02, Chinese): 1) unarmed -> weapon icon is a white rectangle; 2) F11 editor: the mouse vanishes
over the editor window ("under the menu's layer"); 3) the ammo name only shows while the editor is open. The user never
saw any of them (1440p, always armed, tested the ammo name with Match ammo).
1. `_HSF+WpnIcon` / `WpnIconFlip` started as `FORESKIN\white.dds` and DxWpnIcon only set WpnHasIcon 0 when there is no
   picture. The EFT [WeaponIcon] has Immersive=0 (ShowWhen ignored) -> no weapon since the game started = white 189x72 box;
   after holstering / unequipping it kept the last weapon. Fix: start value and "no picture" = `FORESKIN\Prompt\none.dds`
   (DxWpnIcon + DxWpnIconAlt). User chose: unarmed shows nothing (no HandToHand picture).
2. ImGui 1.91.9 `ScaleAllSizes` does `MouseCursorScale = ImTrunc(MouseCursorScale * scale)`; g_scale = height / 1440, so
   1080p (0.75) -> 0: ImGui's software cursor (io.MouseDrawCursor) was not drawn, and the game's cursor is drawn before
   ImGui (under the window). Fix: InitImGui sets MouseCursorScale = max(1, g_scale) after ApplyStyle. DLL 7297392dab35b991.
3. {AmmoName} read `HUDMainMenu/AmmoTypeLabel/string`; the game fills it only while another ammo than the weapon's first
   one is loaded (Stewie's ini: "if an alternate ammo type is equipped"), so with normal ammo only the editor sample showed.
   Fix: new data part DxAmmo.gek (DataStart list) writes `_HSF+AmmoName` = Sv_Construct "%n" GetPlayerCurrentAmmo, only when
   the ammo ref (AuxVar *HSFAmmoRef) or the preview flag (_HSF+SysAmmoPv) changes; "5.56mm" in the editor preview with no
   ammo; Text.gek takes AmmoName from the framework-text list (like TgtName). Uses the ammo's FULL name - with Stewie's
   [Ammo Label] bUsePipboyName=1 the game's label showed the short name; there is no script command for the short name.
To test: EFT skin, unarmed save, restart + load (no white box); resolution 1920x1080 + F11 (cursor over the window);
a weapon with its first ammo (name shows; FORESKIN.log "data: ammo name [...]"), swap ammo (name changes).
1.1.0 was uploaded without these fixes - they go into the next release.
User test 2026-12-03 19:04: DxAmmo works (log: "data: ammo name [9x19mm Parabellum]" / "[9mm (Junk)]" on swaps). User:
the EFT ammo count showed "0 / 0" with a melee weapon / no weapon - wants it gone then. EFT skin (repo + dev): [Ammo]
ShowWhen=AmmoUsesAmmo, [WeaponCnd] ShowWhen=WpnHasCnd, [WeaponIcon] ShowWhen=WpnHasIcon, Immersive=0 dropped from the three
(Immersive=0 ignores ShowWhen) - still shown while holstered (no WpnIsOut). UNTESTED. Melee weapons keep condition + icon.
2026-12-03 19:15 user: "it work" - ammo name shows after Channels.xml declared _HSF+AmmoName as "-" (an EMPTY XML
trait keeps no text: SetUIString does not stick, GetUIString reads ""). Same likely for TgtName / TgtAction / TgtKey /
TgtLockText / TgtPrmName (all declared empty; see "reads empty" above) - not changed yet.

## Detail weapon icons (branch chat/detail-icons, 2026-12-05) - TESTED OK by the user 2026-12-05 00:07 (EFT skin), NOT merged
- tools/weapon_icons: render3d.py (software rasteriser: z-buffer, normals, UVs, the shape's diffuse texture with mip
  levels, lighting) + style bw_ink (the user's pick of tex / color / shade / bw / bw_ink / bw_rough / bw_stencil).
  batch.py --detail -> core/textures/FORESKIN/WeaponDetail/{Right,Left,Placeholder_*} (267 + 14, BC3, 14 MB),
  --detail --ttw=auto -> ttw/textures/FORESKIN/WeaponDetail (145, 6.9 MB). Left = the weapon's real other side.
- Channels WpnIconDetail / WpnIconDetailFlip (DxWpnIcon + Alt), Icon Source=WpnIconDetail(Flip). EFT skin uses it.
- Check in game: log "data: weapon detail icon -> [FORESKIN\WeaponDetail\Right\...]", the EFT icon is the grey ink
  picture tinted @Bone, a mod weapon falls back (MUX icon / detailed type picture), WpnIconDetailFlip side.
- Odd ones to look at later: NVDLC01WeapKnifeSpear(Clean) is a white wedge, WeapNVLongFuseDynamite a white bar,
  hand-to-hand weapons are blocks.
- Running it: 0.3 s a weapon; device_bash kills background jobs when the call returns, so big runs go in chunks of
  ~84 with two processes (tools/weapon_icons/_work/run_chunk.sh is scratch, see NOTES).

## Weapon icons (released in 1.0.1)
- User tested the icons in game: works. Vanilla skin ships [WpnIcon] Enabled=1; EFT skin [WeaponIcon] above the ammo
  count, @Bone. Editor: no hover help for Source= (DLL).
- TTW icons (`ttw/`, optional file): tested in game by the user (2026-11-30). If not done yet: check TTW's rules on
  Fallout 3 derived files.

## Known problems / notes
- Clean Vanilla HUD (+ its Fallout 3 Style Redone Patch): a 4096 atlas with its own InterfaceShared.tai - the strip
  glow_hud_comp_direction_strip is only 0.356 wide there (N to past E), not 360 degrees in 0.999. The Vanilla skin's
  compass (StripAtlas) then shows a third of the strip stretched: huge letters (user's screenshot 2026-12-03 20:25).
  User chose: switch those two mods off (README Compatibility says so). Ideas if it comes up again: StripTexture
  without the atlas (the single .dds), or read the .tai at load and leave the atlas out when the strip is not 0.999.
- Dynamic Interaction Prompts (now off in profile M) moves Info and its lines to x -5000: [Stock.Prompt] and the
  Tgt rows under the prompt do nothing visible with it on. Our prompt work should step aside when DIP is installed.
- The bottle icon on the prompt name line is ySI - Contextual Prompts, not FORESKIN.
- (fixed in step C, untested) Editor "Show all" showed every Tgt example row at once.
- (fixed 2026-12-01, chat/prompt-types) The editor prompt sample sat at its default place, not on the real prompt.
- Separator: the real line is drawn ~35 units higher than its numbers say (cause unknown). Before the rect change the
  pure vanilla line was below the WG/VAL row — ask the user which look is right if it comes up.
- `.git/stale-locks/` fills up with lock files moved by sgit; the user can empty it. `.git/cursor/` is Cursor's
  index — leave it alone.

## Open questions for the user
- 2026-12-03 22:29 (EFT skin, editor): user: [RadLabel] / [RadValue] (Parent=RadIcon) and the XP texts ([XPLevel] /
  [XPNext] / [XPGain], Parent=XPBar, and [XPLevelUp]) "keep getting messed up in the editor, their place changes on its
  own; Revert puts them back". All are Text widgets placed from a parent. Cause NOT found. Editor log: Revert runs
  "layout: 35 widgets resized" + "live: all widgets" (a full push fixes it), a drag only pushes the dragged widget.
  User 22:32: it happens "after reread" (the editor's Re-read / F11), Revert fixes it. Both set g_applyAll (RunLayouts +
  ApplyLive all), so a second full push repairs what the first leaves: the children look placed with parent width 0
  (_bw; only Anchor=TopRight ... children show it). WHY the first push reads a wrong parent size is NOT understood.
  Workaround in the DLL (a1534bcc6c76a953, deployed, NOT RUN): 3 frames after every full push one more full push.
  If it still happens: log p.bw / q.w per parented widget in ApplyLive.
  CAUSE FOUND 22:4x: Text.gek declared its own trait `_bw` (bench write counter, commit bf151bc, chat/perf) after
  Frame.gek's `_bw` (the parent box width) - the later one wins, so EVERY Text with a Parent started with parent width
  0: wrong place for Anchor Right / Center / Bottom children until the editor's full push set _bw again (its
  "placement check" at game start logged exactly this: XPNext tile 716.7, computed 1016.7). Renamed to `_bq` in
  Text.gek / TextTick.gek / Bench.gek (dev patched in place). TESTED OK by the user 2026-12-03 22:44 ("ok it work"). Is bf151bc in the released 1.1.0? -> check;
  if yes it is a bug in the release (EFT XP numbers, RAD/SEC) - changelog: "Fixed: texts placed from a parent's right
  edge sat at its left". The DLL's second full push (769f8ff) was NOT harmless: with Grow= it moved boxes by
  the grown width once more (review 2026-12-23, D2-1). Taken out.
  Also: other chats patch the dev mod at the same time (chat/location-clock 22:02 patched Text.gek / DataStart /
  Channels in place) - my whole-file Text.gek copies had dropped its channel list; put back in the dev file. Patch dev
  files in place, do not copy whole files, while several chats are deploying.
  Asked the user: right at opening the editor or after a drag / a type change in the prompt drop-down; only since
  today (chat/float-prompt: Text.gek Plate, skin edited from outside while the game ran)?

## Prompt lock line + sample state (2026-12-01 23:55, TESTED OK by the user 2026-12-02)
User: "[Locked - Hard]" overlapped OWNED in game and TOO HEAVY never showed in the editor. Added: LockX / LockY in
[Stock.Prompt] and per type (StockText _gk = centred info line moves by _pcx / _pcy; channels StkPrmCX / CY; per-type
set is 18 values now, 396 total); editor sample "C" ([Locked - ...], on for lockable types with a lock), drag sample
13 "Prompt: lock line"; sample state beside the drop-down: Stealing, Too heavy, Empty, Lock (as type / none / pick /
key only / have key) -> SysPvSteal / Heavy / Empty / Lock, DxTarget preview applies them.

## Loot menu (idea 2026-12-01, not started) - user likes the EFT grid mode
**2026-12-04: named S.A.C.K. (Search & Asset Container Kit), branch `chat/sack` (worktree FORESKIN-wt/sack).
Feasibility checked (NOTES "2026-12-04 (chat/sack)"): feasible, nothing built yet. Waiting for the user's choices:
input (keys / wheel first, or mouse cursor), cells (all 1x1 first, or Tarkov sizes from the start).
Proposed order: 0 probes in game (RemoveItemTarget + OnAdd / quest items / worn gear on a body, SendStealingAlarm)
-> 1 small version (grid of 1x1 cells, keys + wheel, take / take all / open the game's menu, pictures we have)
-> 2 pictures for all items + sizes -> 3 searching -> 4 cursor / drag (DLL).**
**2026-12-04 19:5x: the user chose keys + wheel and 1x1 cells. Prototype 0.1 built (`sack/`, dev mod
`FORESKIN - SACK (dev)`, NOTES "S.A.C.K. prototype 0.1"), deployed, NOT RUN. To check in game (JLM off in JAM's
settings, the dev mod enabled in MO2, game restarted):**
1. FORESKIN.log: "sack: building the grid", "sack: grid built - 24 cells", "==== S.A.C.K. prototype 0.1 active", no
   "did not compile"; nvse.log clean.
2. Look at an unlocked container / a dead body: the grid shows right of the crosshair, the game's prompt is gone,
   title = its name, items with pictures and counts, "EMPTY" for an empty one. Log: "sack: open ...", "sack: fill ...".
3. Wheel and arrow keys move the frame; name / WG / VAL under the grid follow. Does the wheel still zoom the camera?
4. E takes the selected stack (sound, log "sack: took ... had a, has b"), R everything, F opens the game's menu;
   after closing that menu the grid is back. Look away: grid gone, E works on everything else again.
5. An owned container (red title): take something unseen and seen - karma / the owner's reaction as in the game?
6. A body in armour: take the armour - does the body change? A container with more than 24 kinds: pages ("1 / 2").
7. Locked / scripted containers and living people: the game's own prompt, S.A.C.K. stays away.
**2026-12-04 19:47 FIRST RUN OK (user: "work pretty well"; NOTES "FIRST RUN OK"): 1, 2, 4 (take; not R / F by the
log) seen working, all scripts compile, Pip-Boy pictures for every item. Still open: 3 (wheel zoom - ask), the open
key, 5 (theft), 6 (did the body change; pages), a weapon in a container (wide icon), 7.**
**19:52 user: 3 OK (no camera zoom), 6 body changes OK (naked). Still open: the open key, theft, pages, a weapon in a container, 7.**
**19:53 user: theft, open key, pages, weapon icons tested too (the log agrees) - the prototype list is done.
Searching built as 0.2 (NOTES "searching built"), deployed, NOT RUN - needs a game restart. To check: a container
opens as "?" cells, one item appears every 0.8 s with a bar on the cell being searched; E on a "?" does nothing,
R takes only what is found; look away and back: found items stay found, the search goes on; Search=0 in SACK.ini
shows everything at once; pages beyond the first get searched too (the mark is only on the page shown).**
**20:01 user: searching 0.2 TESTED OK ("ok, it work"). Not merged into main (nothing of main is touched; sack/ is new).
Next candidates: search time by size / value / skill + sound; part of a stack, one cell per condition; pictures for
all items + sizes (waits for chat/detail-icons); skin.ini styling + editor drag (as a real FORESKIN addon).**
**20:0x user chose the take details. Built as 0.3, deployed, NOT RUN (needs a game restart): [SACK] Stacks=1 - one cell
per stack (GetAllItemRefs), condition bar on weapons / armour (red under 30 percent), "CND n / 100" under the grid;
Shift + take = one, Ctrl + take = half; a whole stack of a base form that is in the list twice goes by RemoveMeIR
(TakeIR.gek). To check: the same gun in two conditions = two cells and E takes the picked one (log "by its own stack
1"); Shift / Ctrl + E on ammo (counts in the log); bars and CND right; worn armour on a body when the body also
carries a second one (RemoveMeIR path: does the body change?); searching still right after a partial take.
If anything in the list goes wrong: Stacks=0 is the old way.**
**20:22 / 20:34 user: 0.3 OK (two 9mm Pistols = two cells, Shift + take; condition 0 on clothes off bodies is real).
Ctrl + take (half) not pressed yet.
20:37 user sent EFT search screenshots ("the style") -> 0.4 built, deployed, NOT RUN (game restart): hatched cells with
black shapes, "???" / "?/?", short name on found items, header "SEARCHING m:ss" + turning ring, page under the grid.
To check: the look against EFT; does the ring turn (and around its middle); names cut at 10 letters readable; the
plain dark cells on the hatching (no shape since 0.6.1, user asked) visible enough; timer counts; all gone when everything is found.**
**20:47 user asked for the search details -> 0.5 built, deployed, NOT RUN (same restart as 0.4): time by weight and value,
Perception + Lockpick (containers) / Survival (bodies), a tick per found item; SACK.ini SearchBySize / SearchByValue /
SearchSkill / SearchSound. To check: "search factor" and "searching item n - t ms" in the log look sensible, heavy
things quick and caps / valuables slow, the tick plays and is not annoying, overall pace.**
**20:54 user gave a rummaging mp3 -> 0.6 built, deployed, NOT RUN: three 1 s wav pieces played while searching
(SearchRummage=1; the found tick SearchSound now 0). To check: is it heard at all (log "sack: rummaging sounds made",
nvse.log errors from Rum.gek), loudness, the joins between pieces, the up to 1 s that plays on after the search.**
**21:00 user: 0.4 / 0.5 / 0.6 TESTED OK ("ok, it work", his loot sound plays). Not said: ring turning, pace, look vs EFT.**
Goal: FORESKIN's own loot menu for containers / bodies, styled by the skin, with an **EFT-style grid** (items as
tiles in a backpack grid, like Escape from Tarkov) as the look the user wants first; a list mode for other skins.
- Per item: picture (weapon silhouettes we ship; Pip-Boy category art or our own for the rest), count, condition bar.
- Compare with what you have equipped: DAM / DPS, DT with compare_better / worse / same (textures\FORESKIN\Prompt).
- Value per weight (gold when worth carrying), weight after taking it / over-encumbered warning, stolen items red.
- Sort / filter (value, weight, type, "worth taking").
- Layout in skin.ini and draggable in the editor like everything else.
- **EFT searching** (user 2026-12-01): a container / body opens with every cell unknown (a "?" tile, a spinner
  over the one being searched); items are revealed one at a time, top-left first, each after a search time.
  Ideas: time per item from its size / weight / value (bigger things show faster, small valuable things slower),
  shortened by Perception or a skill (Lockpick? Survival?) and a perk; settings in FORESKIN.ini (off / fast / EFT).
  Only revealed items can be taken. Remember what was searched per container (aux var on the ref - forget it when
  the container respawns its items); bodies the player killed could count as searched. Searching stops when you
  walk away or get hit, and goes on where it stopped. A search sound per item (a game sound, or none).
  Timer: GetTimePlayed in the per-frame data script, like the hit sample in Preview.gek.
- Hard parts: taking items ourselves (take / take all, stealing = crime, scripted / quest items), key and wheel
  input while the menu is open, living next to JAM's Just Loot Menu (step aside or let the user pick one), never
  copy JAM code. JLM data seen so far: HUDMainMenu/JLM, JLMHidePrompt sets Info/visible 0 (NOTES "Just Assorted Mods").
- Cheaper first step if wanted: extra info beside JAM's loot window (icons, compare, VAL/WG) and leave taking to JLM.
## Performance (chat/perf, TESTED OK 2026-12-02 21:18, not merged yet)
Done on the branch (details NOTES "2026-12-02 chat/perf"):
- Text slots `_t0.._t63` (was 32); only texts with a `{Channel}` take one (EFT 30 -> 22, Vanilla 20 -> 7).
- Widget slots 96 (was 40): HSFEd `_w` (editor drag list + fade channel), HSFReg `_h/_d/_g`, HSFTyW, `_HSF+Fade0..95`,
  DLL `kMaxWidgets` (rebuilt, sha 7fecec106ad404a7). The EFT skin has 56 widgets: 16 (HcSleepUp .. TgtBadge, all Tgt
  rows) were past 40 = not draggable on the HUD, no fade. A widget past 96 is now logged.
- `Bench.gek` ([Debug] Bench=1; dev FORESKIN.ini has Bench=1 now): FORESKIN.log "bench:" lines a few seconds after
  each load, Ctrl + F11 again.
To check in game: Loader/Text/Bench compile (nvse.log), EFT Tgt rows / ArmorCnd draggable in the editor ("hover .. of 56"
in the log), texts still update, the bench lines (non-zero numbers, call counts), Ctrl + F11 runs it again, plain F11
still reloads.
TESTED 2026-12-02: compiles, Tgt rows draggable (index 53), bench works. Results in NOTES: quiet 0.75 ms a frame (4 percent),
combat 1.64 ms - TextTick 2.24 ms a call in combat (8x quiet). bf151bc (deployed) names the text that is rewritten: user
runs the bench in combat again.
2026-12-02 21:13: DxTarget / DxPrompt / DxWpnIcon change-gated (AuxVar), StockTick fixed paths - combat 0.73 ms a frame (was
4.5), quiet 0.50 (was 0.8). TESTED OK by the user in game 2026-12-02 21:18 (HUD as before). Dev ini Bench=0 again. To do: merge chat/perf into
main in the user's terminal (`git merge --ff-only chat/perf`; main is its base), then the next release (chat/release-1.1.0
is not in main yet - its version strings / READMEs / Nexus texts must come along). Optional: zGenText game-string texts (0.16 ms a frame in combat).
2026-12-02 21:00: generated tick scripts (Gen.gek) run - combat 4.5 -> 2.0 ms a frame, quiet 0.8 -> 0.7 (NOTES). To check by
the user: HUD texts / fades / hide delays / show-when-changes behave as before. Next candidates (strings every frame,
slow in and after combat): DxTarget 0.5 ms, DxPrompt 0.37, StockTick 0.3, DxWpnIcon 0.2 - do their string work only
when the crosshair target / weapon / prompt changes; zGenText game-string texts (~19 strings a call).
Older: read the bench numbers in a few situations (quiet, prompt on a container, combat with an enemy bar, sneaking near
NPCs) and only then optimise. Candidates (not measured): StockTick (Ar_List x4-6 + ~50 GetUIFloat every frame, no
early-out), DxPrompt (Sv_Split of 22 names every frame while a prompt shows), TextTick FitTo part (Sv_Split per
FitTo rect every 6 frames), Loader 1.4 s for the EFT skin at the first load (one stop, not per frame).
Not needed any more: "only write when the string changed" - TextTick already compares with T/string first; it runs
every 6 frames, not every frame.

## Floating prompt (chat/float-prompt, 2026-12-03: FIRST RUN OK 21:38 - it floats (EFT skin, a seated Megaton Settler); the rest of the list not checked)
User 21:38 (screenshot): the prompt is far too high over a person seen from close by - "can it be lower". Two causes:
the point was head bone + 20 (now + 12, DxTarget + Alt, needs a game restart), and "bottom of Info's box on the point"
leaves the box's lower part empty in the EFT skin, whose parts are all moved up (KeyY -75, NameY -29 ...; name's bottom
is about at Info's top). Dev EFT skin: [Stock.Prompt] FloatY=110 as a first guess (user tunes it in the editor: Stock
HUD > Prompt > Float Y, per type too). Once the user has values he likes: put FloatY (and per-type ones) into the repo
EFT and Vanilla skins, so Float=1 looks right there without tuning. Idea if skins keep needing this: measure the
prompt's lowest drawn line instead of using the box.
The game's prompt (Info) sits over the thing under the crosshair and follows it; the Tgt rows go along. Details: NOTES
"2026-12-03 chat/float-prompt", Skin Guide section 10 (Float=).
Files: new DxFloat.gek, FloatStyle.gek; a few lines in StockTick.gek (Info block), StockStyle.gek (calls FloatStyle),
DxTarget.gek + Alt (TgtScreenOn), DataStart.gek (list), Channels.xml (TgtScreenOn), editor DLL (Stock HUD page).
Shipped skins do not set Float (off). For the test the dev EFT and Vanilla skins got Float=1 in [Stock.Prompt].
To check in game (needs a game restart: Channels.xml and the DLL changed):
1. FORESKIN.log: "data part DxFloat started", "floating prompt on (Default 1 ...)", no "did not compile"; nvse.log clean.
2. An item on a table / the floor: the prompt is over it, follows while you walk and turn, the Tgt rows (VAL/WG,
   CARRYING, OWNED ...) stay on the prompt, no jitter. Then a container, a door, a load door, a person, a terminal.
3. Look away: the prompt is gone; a thing whose point is off the screen: the prompt at its usual place.
4. Near the screen edge (look at a thing from close above / below): the prompt stays inside (FloatEdge).
5. Editor (F11) > Stock HUD > Prompt: Float over the thing off / on changes it live; Float X / Y move it; a type
   (Door) with Float off stays at its usual place while items float; "reset" takes Default's again.
6. FloatSmooth 0.1: follows softly; FloatMax 200: stays near the crosshair.
7. Dynamic Interaction Prompts on: its prompt only, ours stays hidden (not seen floating on top of DIP's).
Known / to decide after the first look: the start place (bottom of the box on the point - too high over small
things?), which types should float in the shipped skins (doors?), people: head + 20 bobs with the idle animation.
Not built: a preview in the editor (the sample has no thing to float over), a different point per type (centre of
the thing instead of above it).
Changelog line for the next release: "New: the prompt can float over the thing you look at ([Stock.Prompt] Float=1,
editor: Stock HUD > Prompt > Float over the thing; per prompt type too). New channel TgtScreenOn."

## EFT-style prompt labels (chat/float-prompt; user 2026-12-03 22:55 after arranging it in the editor: "ok, good enough")
22:56: the dev EFT skin.ini (the user's layout, all sections) copied into eft/ - without [Foreign.B42Inspect] (his own
setup). So the repo EFT skin now ships Float=1, FloatY, [Stock.Prompt] Hide=1, [PrmAct] / [PrmName] / [TgtBadgeKey],
plates on the Tgt rows. Told the user: this makes floating + the label prompt the EFT skin's default for everybody, and
hides what other mods add to the game's prompt - his call before the release. Vanilla repo skin: no Float (off).
Before the release: README / Nexus texts / changelog (Float, Plate, TgtScreenOn, the _bw fix), HSF_EDITOR_VERSION.
(older notes of this section follow)
User showed EFT's interaction menu (action on a light box, hand, name on a dark box) and wants that for the EFT skin;
preview shown in chat, "ok, cool"; user: no "3 items" count on containers. Built: Text widget key Plate= (+ PlatePadX /
PlatePadY) in Text.gek - an image child sized from sibling(T) width / height in XML, so no lag (a FitTo Rect is placed
every 6 frames and would trail a floating prompt). Not in colours.txt (the editor cannot live-edit a plate colour yet).
Dev EFT skin only (repo eft/ skin NOT changed - copy over once the user has arranged it): [Stock.Prompt] Hide=1,
[PrmAct] ({TgtKey} {TgtAction}, plate @Danger if TgtSteal else @Bone), [PrmName], Plate on the Tgt rows, TgtOwned
Enabled=0. Backup of the skin before: HSF_dev_attic/incoming/bak_float_* (EFT_skin.ini).
User 21:51 (screenshot, item): plates WORK on VAL/WG, CARRYING, TOO HEAVY (about 3 px left of centre: left pad ~8,
right ~2 - not fixed yet); [PrmAct] / [PrmName] drew nothing: TgtKey / TgtAction / TgtName were declared EMPTY in
Channels.xml and an empty trait keeps no text (the AmmoName finding) - now declared as "-" (all five Tgt strings;
this also explains the blank names in "prompt probe"). Needs a game restart. NOT RUN.
User 21:54 (5 screenshots): [PrmAct] / [PrmName] show, red plate while stealing works. Name plates were too short
for long names (Brass Lantern Terminal: plate ~176 px, text 210; the .fnt advance sum gives 209, so the measure is
right) = the plate kept an older text's width: the engine writes T/width without notifying dependents. Text.gek: the
plate's width / x formulas now also read _HSF+SysStkN * 0 (changes every frame) to force a re-read. NOT RUN.
Layout still the first guess: icon over the action plate, badge on the name, lock / too-heavy rows far below.
22:1x plate probe (now removed): [PrmName] T width 126 units for "Brass Lantern Cooler" = the .fnt advance sum, P width
= T + 2 pad, P x = -half: the traits are right (the short plate at 22:12 was most likely still the old Text.gek).
T height is 14 units at Size 15, the capitals sit in its upper part. User 22:22: texts not centred up / down in the
plate -> PlateFit (percent of T height, default 86). User: the badge has one place but NEEDS A KEY and LOCK n / SKILL n
start at different x -> dev EFT skin: [TgtBadgeKey] (TgtLockLevel > 100) split from [TgtBadge] (<= 100). NOT RUN.
To check: plates show and fit the text (centre aligned), red plate when stealing, nvse.log / FORESKIN.log clean
("Plate colour ... cannot be read"), does T/width give the drawn width with Bender (plate too wide / narrow?),
places (first guesses - the user drags them), FloatY=110 was tuned for the old text.
Lost with Hide=1: what other mods add to the game's prompt (Stewie's rows, ySI's icon) and the game's WG / VAL / DAM rows.

## Addons + S.H.A.F.T. (chat/shaft, 2026-12-03: built, deployed to the dev mods, NOT RUN yet)
The posture figure is now the addon S.H.A.F.T. (shaft/, own Nexus page, needs FORESKIN); FORESKIN loads every
Data/Config/FORESKIN/Addons/<Name>/addon.ini after the skin. Details: NOTES "2026-12-03 chat/shaft", Skin Guide 15.
The EFT skin keeps the figure built in ([Posture*], [Skin] Includes=SHAFT - the addon is not loaded on it).
Dev: `python3 tools/shaft/patch_dev.py` (again with the game closed: it adds Includes=SHAFT to the dev EFT skin).
The user enables "FORESKIN - SHAFT (dev)" in MO2.
First run OK (2026-12-03 19:3x): EFT skips SHAFT (Includes), Vanilla loads it (5 widgets).
Second round, TESTED OK by the user 2026-12-03: the editor lists / drags / saves addon widgets (Shaft Y saved in
addon.ini); overlay mode on MUX through UIO (uio/public/FORESKIN.txt) - MUX's HUD + the figure.
Not checked yet: overlay on the game's / VUI+'s own HUD (hide FORESKIN's hud_main_menu.xml), the editor in overlay
mode, Vanilla / EFT skins with the channels now declared twice (UIO), Skin=None looks as described.
Next: 1. those checks. 2. how players get overlay mode: load order text, or the HUD file as its own small package
("FORESKIN - HUD": installed = skins, not installed = overlay). 3. release: FORESKIN version with addons + overlay
(README: UIO needed for overlay - already a requirement through VUI+), VERSION-TO-FILL / LINK-TO-FORESKIN in
nexus/SHAFT_nexus_page.txt, screenshots, HSF_EDITOR_VERSION. 4. merge into main (user: git merge --ff-only chat/shaft
after main is merged in here - chat/ashcrow-fixes touches the same DLL line).

## S.H.A.F.T. Operator (chat/shaft, 2026-12-03: SEEN WORKING in the user's screenshots 21:09 - stand, crouch, colours)
A second figure addon from the user's own sheet (stance_out1: anime-style operator, headset = helmet layer, jacket =
armour layer): shaft_operator/ -> Data/Config/FORESKIN/Addons/SHAFT_Operator/addon.ini ([ShaftOp*], 228x152) +
36 pictures, made by tools/shaft/make_tex_clean.py from tools/shaft/operator/*.png. Dev mod "FORESKIN - SHAFT
Operator (dev)" (python3 tools/shaft/patch_dev.py --addons-only); the user enables it in MO2. Working name - the
user may rename it (folder name, section names, README, zip name follow).
To check in game: it shows on Vanilla next to S.H.A.F.T. (5 widgets more in the log), pictures not stretched / cut
(456x304 BC2, not a power of two - the SHAFT ones are 352x288 and work), the animation, headset / jacket colours, drag
in the editor. Known: nothing stops two figures from showing (S.H.A.F.T. + Operator, or the EFT skin's built-in one
+ Operator - Includes=SHAFT does not cover SHAFT_Operator); the README tells the player to switch one off. An
[Addon] Replaces= key would solve it - not built.
The user's other sheet (stance_out) is Vault Boy: not made into pictures by the assistant (its own limit on drawing
known characters). This is NOT a project rule: the Condition Boy rule in CLAUDE.md is about another author's mod, and
the user says Vault Boy art can be uploaded (his Player Limb HUD page has a "Vault Boy Style" file).

## S.H.A.F.T. Vault Boy (chat/shaft, 2026-12-03: config only, NOT RUN)
shaft_vaultboy/ = addon SHAFT_VaultBoy ([ShaftVB*], 152x152, BaseHeight 1440), README, in patch_dev / package /
deploy lists. Pictures: made by the user with make_tex_clean.py from stance_out (304x304 BC2), copied by him into
shaft_vaultboy/textures/FORESKIN/Addons/SHAFT_VaultBoy/ - not by the assistant. Same checks as Operator.

## FOMOD: "Full" / "Circumcised" install (chat/shaft, 2026-12-03: TESTED OK by the user in MO2, 21:09)
Answer to "how do players get overlay mode": FORESKIN-<v>.zip is now a FOMOD (tools/package.py pack_fomod). One
question: "Full F.O.R.E.S.K.I.N." (00 Core + 01 HUD = as before) or "Circumcised (addons only - keep your HUD)"
(00 Core only: no menus/main/hud_main_menu.xml -> no HSF_Root -> overlay mode by itself). Name by the user.
No script / DLL change; the repo layout and the dev mod are unchanged (the split happens when packing).
Test zip: release/fomod-test/FORESKIN-1.2.0-test.zip. User 21:09: "FOMOD work" + screenshots of the Operator figure
on two other HUDs (one of them the vanilla-style HUD), standing and crouching, headset coloured by condition.
Still to check: Vortex (not available here); the editor in overlay mode.

## VUI+ optional (chat/no-vui; 2026-12-03: TESTED OK by the user with VUI+ (20:24) and without it (21:17))
UIBase.xml through UIO only when VUI+ is installed, Font=VUI falls back to font 3. NOTES "2026-12-03 chat/no-vui".
Test with VUI+ (main menu: no installation error; Pip-Boy; a Font=VUI text) and, harder, without it (the user's
list has VUIE and VUI+ patches). chat/shaft is in main (2026-12-03 21:1x) and main is merged in here (ef05fef):
this branch can be fast-forwarded into main. Run without VUI+ 21:17 (profile M: VUI+, VUIE and the VUI+ patches
all off): "it work", log: skin Vanilla loaded - 33 widgets, 0 skipped, addon SHAFT_VaultBoy 5 widgets, own HUD file.

## Location + clock panel (chat/location-clock, 2026-12-03: SEEN WORKING in the user's screenshot 23:01, not merged)
Framework: DxClock.gek (new data part) - Clk* (time, date, AM/PM, drum frames ClkRoll*), Loc* (LocName, LocArea, ..Up,
LocHasArea, LocAge = seconds since an arrival), Text.gek knows the new text channels, Skin Guide 6 / 12, README "next".
EFT skin: top-right panel (brush, "21:34 | 19 OCT 2281", line, area, place), [Stock.Location] Hide=1, textures from
tools/location_clock/make_tex.py. Dev deploy: tools/location_clock/patch_dev.py (+ --skin with the game closed).
To check in game:
- [x] FORESKIN.log: "data part DxClock started", "skin EFT loaded - 78 widgets, 0 skipped", "data: arrival 1 ..." (23:00)
- [ ] the panel on load, entering / leaving a building, walking into Goodsprings, fast travel, wait, sleep; fades out
- [ ] drums spin up from 00:00 and settle on the game time; one step per game minute; 23:59 -> 00:00
- [x] Megaton: "18:18 | 31 AUG 2277 / CAPITAL WASTELAND / MEGATON" (parent worldspace), Brass Lantern in Megaton (log)
- [ ] open wasteland = worldspace only (title moves up); Mojave named places (Goodsprings)
- [ ] peek key spins the clock; editor: panel shown, spins every 6 s, widgets draggable; gap between clock and date
Ideas: a clock addon for other skins (12 h variant with --d2); HideOn=Combat for the panel if it gets in the way.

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

## chat/sneak-gauge + chat/eft-needs (TESTED OK by the user and merged into main, 2026-12-02)
- EFT sneak gauge: marker slides with SneakMeter (DxSneak, JIP detection values). Bands -100 / -20 / 0 / +100 from
  the first log line; calibrated (user tested).
- EFT needs row (icon, left /100, rate per game hour): text Y offsets and rate checked in game (user).
- chat/eft-needs holds both; main (a9c0002) not merged in yet (sandbox git merge fails on index.lock).

- [tested OK in game 2026-12-02, merged] chat/hp-pointer: EFT skin HP grey background pips ([HPBack], Parent=HP, Value=1) + v pointer over the last lit pip ([HPPointer], hp/pointer.dds). Later + [HPStrip] dark grey band behind the whole bar (HP Depth=2, HPBack 1, pointer 4). Check: grey row under lit pips, pointer follows HP pip by pip, red below 30%, radiation blocks still on top.

## chat/bender-font (tested OK in game 2026-12-02, merged)
- Bender font (27) / Bender Bold (28) via xfonts for every EFT text. Check: fonts load (no Monofonto fallback), baseline
  and line height look right next to icons, sizes similar to before, prompt / messages / subtitles, umlauts.
- If the .fnt guess is off: tools/fonts/make_font.py (cap / line options) and re-run.
- If big texts look soft: a 2x "Bender Large" font (line 46) for Ammo / XPLevelUp with halved Size.
- Editor: Font combos list only 1..8 (FontCombo, Stock Font) - add the xfonts ids (27, 28) there; needs a DLL build.

**S.A.C.K. 1.0.1 PACKAGED (chat/release-sack-1.0.1, on top of chat/release-1.3.1), UPLOADED by the user - said so 2026-12-05 22:46.**
HSF_dev_attic/release/SACK-1.0.1/: FORESKIN-SACK-1.0.1.zip (its scripts byte-identical to the dev mod tested in game
21:20-21:29), SACK_nexus_page.txt (Files tab 1.0.1, changelog), SACK_nexus_description.bbcode.txt (new section
"Scripted containers and quest bodies", "Still the game's own menu everywhere?"). After the upload: merge
chat/release-1.3.1 then chat/release-sack-1.0.1 (fast-forward). Not tested in game: theft by RemoveMeIRAlt, the
too-old MessageEx, OnOpen / OnClose containers.

**S.A.C.K. 1.0.2 PACKAGED (chat/release-sack-1.0.2, on top of main 5fda449) - mouse buttons hidden in mouse mode (DisableKey 256/257, _ck), Ashcrow22: a click on an item fired the gun. TESTED by the user 2026-12-06 20:17 (clicks on items work, no shot in mouse mode, buttons back after it) - ready to upload.**

## chat/shaft-lag (2026-12-10)
- TESTED OK 2026-12-10 (user: no lag): flip-book warm-up (DxPosture / Icon / Channels.xml) for the S.H.A.F.T. lag on the first stance changes.
  Check FORESKIN.log "flip-book warm-up done" and "posture ->" lines; if alpha ~0 tiles turn out not to load, try a
  larger SysWarmA or one frame at a time.

## B.O.N.E.R. figures as folders (2026-12-11, chat/limb) - untested in game
- Figure= is a folder option (textures/FORESKIN/Addons/BONER/figure/<Name>/ + figure.ini); core [Opt.Name] /
  [Ini:file:Section:Key|default] in key values (IniSub.gek via IniGet.gek); editor lists the folders.
- Tested 2026-12-11: "../textures/..." is NOT read (GetINIString / GetINISectionNames) - figure.ini moved to
  config/FORESKIN/Addons/BONER/figure/<Name>/figure.ini (pictures stay in textures/.../figure/<Name>/).
- Idea, not done: effect icon packs the same way (DxEffects would need an Effects folder option in core; today it reads
  textures\FORESKIN\Effects\<icon>.dds directly).
- VaultBoy / Anatomy placeholder figures have no figure.ini: no longer offered.

- 2026-12-12 chat/notify-l10n: font options + [Fonts] Fit tested OK in game by Bald (fonts 7 / 8 keep the Bender letter size). Chinese itself untested (needs a CJK plugin + fonts - ask the Nexus player).
## chat/bank: B.A.N.K. (EFT trader screen) - BANKPROBE (2026-12-12, NOT RUN in game)
Dev-only listener `bank_probe/` (deployed into FORESKIN (dev)): on BarterMenu 1053 open logs merchant
(GetMenuTargetRef 1053 / 1009), barter GMSTs at that moment, Barter skill, JIP GetBarterPriceMult 0/1, caps
(GetBarterGold, GetBarterGoldAlt), GetMerchantContainer, 8 stacks per side with ShowOff GetCalculatedItemValue, HUD
visibility; injects a red "B.A.N.K. PROBE" box into BarterMenu (logs mouseover) and shows a blue HUD box while
trading. Log: Data/Config/FORESKIN/BANKPROBE.log. Feasibility findings: see the report in the project thread.
- 2026-12-12 16:08 M1 deployed, NOT RUN in game: FORESKIN (dev) FORESKIN.dll 1d547dbbef7b5cab (BarterDiscount event),
  new dev mod `FORESKIN - BANK (dev)` (must be ticked in MO2), BANKPROBE moved out of FORESKIN (dev) into
  HSF_dev_attic/incoming/deploy-20261212-160838-bank-m1. Check: frame covers the stock menu, discount 0 / 50 at Chet,
  ESC closes, zones / tab clicks in FORESKIN.log, frame placement on 16:9 (4:3 would overflow: 1640 units wide).

### B.A.N.K. M8: scrolling grids (2026-12-13, untested in game)
- Trader and stash grids scroll instead of paging: Pack.gek packs one tall grid (_rows), _pg = first row shown,
  wheel 2 rows a notch, hold the left button on the outer 10 units inside a grid to drag the view (GridIn.gek).
- Items cut by the view's edge show the part inside; picture hidden when cut, price on a top cut, count on a bottom
  cut (_ct / _cb). Picture cropping (FNV cropoffsety / cropy) not tried yet.
- 140 slots a grid: Frame.xml is ~1 MB (was 600 KB). Watch the menu's open time.
- S.A.C.K. made-up pictures (generic.py): owner picks the looks from _work/generic_items.png, then make the shipped
  items.ini again + S.P.E.R.M. zip. Untested in game: whether notes / holotapes appear in the grid at all.
- (chat/update-rate, done, tested in game 2026-12-19) ammo count every frame, AmmoReserve without the magazine,
  AmmoTotal, reload flicker fix. Ideas: editor Settings page sliders for TextEvery / MarkerEvery (needs DLL); measure
  MarkerEvery=3/5 cost (Bench) and maybe lower the default.

## Editor click fires the weapon (QQ report 2026-12-17, branch claude/project-thread-cofs78) - UNTESTED
- Cause found: EditStart never DisableKey'd 256 (LMB), only control 4, so an attack/animation mod that reads the button
  itself still fired on a click in F11 (the same bug S.A.C.K. fixed in 1.0.2). Fix: 256 frozen too (in _pk, so EditKeys
  gives it back under a game menu), and EditTick takes back control 4 / key 256 when another mod switches them on again.
- Test: F11, click and drag widgets and ImGui panel (DLL reads GetAsyncKeyState, should still work), open a container
  over the editor (LMB must work in it), close F11 (LMB/attack back).
- S.A.C.K. already does both; if it still fires there, the other mod reads raw input (IsKeyPressed 256 2 / DLL).
  Waiting on the player's mod list, mouse vs controller, keyboard vs mouse mode.
## Menu clicks fire the weapon (QQ report 2026-12-17, branch claude/project-thread-cofs78) - TESTED by the owner 2026-12-19, merged (chat/mouse-block), ships in 1.4.2
- FORESKIN.dll 1.4.2: mouse buttons zeroed in the game's DirectInput GetDeviceState while F11 edits or S.A.C.K. is in
  mouse mode (see NOTES 2026-12-19). EditStart / EditTick also freeze key 256.
- Test: F11 - click / drag widgets and the panel (must still work), no shot; open a container over F11 (clicks work in it).
  S.A.C.K. mouse mode - click / double click / right click items (must still work), no shot; leave mouse mode while
  holding the button - no shot on release. FORESKIN_editor.log: "mouse block: GetDeviceState hooked", "buttons kept
  from the game", "given back ... N presses". With Psycho's dashboard open too: both still work.
- Not covered: pad trigger, VATS, UseWeapon / FireWeapon; O.V.U.M. / B.A.N.K. HUD-cursor modes (add their flags if needed).

## O.V.U.M. - EFT-style Pip-Boy overlay (2026-12-17, owner picked A: real-time HUD overlay, stock Pip-Boy as fallback) - M0 probe WRITTEN, NOT DEPLOYED, NOT RUN in game
- Plan: https://claude.ai/artifact/1QpTg57UeY7RtKNmzhyjN2 (tabs GEAR / HEALTH / SKILLS / TASKS / MAP; milestones M0 probe .. M7 release).
- ovum_probe/ (new files only, like BANKPROBE): ln_FORESKIN_OVUMPROBE.txt + UDF OVUMPROBE/{Boot,Menu,Tick,Perks,Eff,Radio,Worn}.gek,
  log Data/Config/FORESKIN/OVUMPROBE.log. Logs every change of the Pip-Boy key (control 14: raw key + IsControlPressed) and
  every open of menus 1002 / 1003 / 1023. F8 (game mode): DisableControl 14 for 20 s then EnableControl 14, and one read of
  GetPlayerPerks, GetActiveEffects, GetPipboyRadio, GetEquippedItemRef 0..19. Do not save during the 20 s.
- The run should answer: does DisableControl 14 stop the Pip-Boy (tap) and the light (hold); is the key still readable
  while off (so O.V.U.M. can open on tap and call TogglePipBoyLight on hold); what the three JIP reads return.
- Guessed, not compiled: control 14 = Pip-Boy, MenuMode with no argument in a Let, the array element kinds.
- Run 1 (12-17 19:51): all compile; control 14 = Tab; DisableControl 14 blocks the Pip-Boy AND the light (owner: pressed,
  nothing opened); EnableControl restores. Default IsKeyPressed / IsControlPressed read 0 while disabled (flag 1 =
  game state). xNVSE source: DisableControl = DIHook scriptDisable on the bound key; IsKeyPressed k 2 = rawState, still
  set. Reads OK: GetPlayerPerks 37 (traits in it), GetActiveEffects 16, GetEquippedItemRef slots.
- M0b (Tick + Boot): raw read flag 2; during the test TAP < 500 ms logged, HOLD 500 ms -> TogglePipBoyLight flips the
  light. Not deployed yet.
- Run 2 (M0b, 20:02): no crash (the 19:59 crash was at load, before F8, not repeated). Raw flag-2 read saw every press
  while control 14 was off: 7 taps (47-174 ms), 2 holds at 500 ms; TogglePipBoyLight on and off both worked (owner:
  light went off; the same-frame read-back lags). After EnableControl Tab normal again. KEY PATH PROVEN.

## O.V.U.M. M1 shell (ovum/, 2026-12-17) - DEPLOYED to FORESKIN (dev), owner 21:08 "seem alr" (3a7195b)
- ln_FORESKIN_OVUM.txt (6 s after load) + UDF OVUM/{Boot,Build,Txt,Img,Open,Mouse,Tabs,Stock,Tick}.gek +
  config/FORESKIN/Addons/OVUM/addon.ini ([OVUM] Enabled, HoldMs, Width, Height, Font, Log + [Palette] Ovum*).
- Panel under HUDMainMenu/HSF_Root/OVUM (built once per session): dim screen, plate + border, header (O.V.U.M., name +
  level), tabs GEAR / HEALTH / SKILLS / TASKS / MAP (placeholder page texts), footer hint, buttons STOCK PIP-BOY + CLOSE.
- Tick (game + menu): keeps control 14 off in game mode (_own), raw Tab: tap opens / closes, hold = light; open: Mouse.gek
  (copy of S.A.C.K.'s, own traits), Esc taken with LibKeyGrab and read raw, hover + left click on tabs / buttons.
- STOCK PIP-BOY (Stock.gek): close, EnableControl 14, next frame TapControl 14, wait for a menu, back in game mode ->
  Tick takes 14 again. UNTESTED: whether TapControl opens the Pip-Boy.
- S.A.C.K.: O.V.U.M. does not open while its grid shows; S.A.C.K. _en set 0 while O.V.U.M. is open, restored after.
- Not done in M1: open / close sound, game pause or slow time, controller, F11 editor placement.
- M1 in game 12-17 20:3x: panel opens (needs ~6 s after load), layout fixed with <locus>1</locus> (0902806). STOCK
  PIP-BOY: TapControl 14 DOES raise the Pip-Boy, but with Realtime Pip-Boy Map / Pip-Boy panel mini the raised Pip-Boy
  is game mode (no MenuMode), the 120-frame timeout gave the key back to O.V.U.M. and the player could not lower it.
  Stock.gek now keeps the key with the game until a menu closes or the player presses + lets go of it, then 1 s.
- Next: M2 GEAR (backpack grid + worn slots on S.A.C.K. / B.A.N.K. grid code). Open: shorter start delay (6 s),
  open / close sound, pause or slow time option, F11 editor placement, controller.

## O.V.U.M. M2 GEAR step 1 (ovum/, 2026-12-17) - TESTED OK in game 21:40 / 21:45 (843b8b7, 48ba4b6)
- Look: Bald's EFT GEAR screenshot (21:10); mockup https://claude.ai/artifact/D5Mam8SX31NqYJLqnLnN9u (own art only).
  Bald 21:22: no OVERALL tab; worn things hidden from the grid; step 1 = worn slots + grid + equip / use.
- New UDFs: Pic (S.P.E.R.M. / S.A.C.K. picture lookup, same order as S.A.C.K. Fill), PicPut (fit a picture in a box),
  GearBuild (page under OVUM/P/G, built the first time GEAR shows: 7 slots, card, header, 6 categories, 11 x 11 grid of
  56, 80 item tiles, frames), GearList (GetAllItems, worn one taken off the count, caps out, category order then size,
  first-fit pages, AuxVars *OVUM...), GearPage, GearSlots (biped 0/10, 11, 14, 2, 5 + first pistol / melee on hotkeys
  via JIP GetHotkeyItemRef), GearSel, GearCard, GearHit / GearHov / GearClick (codes 100.. slots, 110.. categories,
  120/121 page, 130 action, 1000+n item), GearAct (UnequipItem / EquipItem, aid = EquipItem = use; refresh now + 3
  frames later via G/_rf).
- Changed: Build (root traits _mr _fn _fb), Tabs (GEAR page), Tick (GEAR hit test, hover, left / right click on release,
  _rf refresh), Open (_mr), Boot (compile check of the 12 GEAR parts, "0.2 (M2 GEAR)"), addon.ini 0.2 + 6 colours.
- Untested / guesses: GetHotkeyItemRef return, EquipItem on ALCH using it up in game mode, ShortName via S.A.C.K.,
  time of GearList on open (logged), fixed layout assumes the default panel size 2340 x 1290.
- Step 2 (next): middle AMMO / AID pouches, bottom stats row + QUICK USE 1-8, drop, hotkey assign, mouse wheel pages,
  silhouette art behind the slots.

## O.V.U.M. M2 GEAR step 2 (ovum/, 2026-12-17) - WRITTEN, gek_lint clean, NOT compiled in game yet
- Middle column: AMMO pouch A0..A6 (ammo in hands first, then most) and AID pouch D0..D6 (equip type 10 / 11 meds
  and chems first, then most); card moved down to y 312. Footer: stats St0..St5 (WEIGHT, HP, RADS, H2O, FOOD, SLEEP,
  bars from _fr; needs = AV / 1000, 0 without Hardcore) and QUICK USE Q0..Q7 = the game's hotkeys 1-8. Key hint
  hidden on GEAR (the footer sits there), back on the other tabs.
- New UDFs GearBuild2 (tiles), GearPouch (fill, AuxVars *OVUMPa / *OVUMPd / *OVUMQk, PlayerRef = empty), GearStats
  (every 30 frames while GEAR is shown, Tick G/_sf). Selection kind 3 (_gsk 3, base form in *OVUMSel): left click
  shows the card, right click acts (equip / use) at once; codes 140.. ammo, 150.. aid, 160.. quick use.
- Untested / guesses: GetEquipType on ALCH bases, GetPlayerCurrentAmmo, needs AVs scale, pouch tiles have no
  "selected" frame yet (hover only), Version 0.3.
- Still open: drop, hotkey assign (drag to QUICK USE), mouse wheel pages, silhouette art behind the slots.

## O.V.U.M. OVERALL tab (ovum/, 2026-12-17) - TESTED in game 23:20 (all values match the Pip-Boy); XP bar fix e4e15e9 deployed, not seen yet
- Bald picked an OVERVIEW tab (card A, 22:49) and sent EFT OVERALL / HEALTH / SKILLS / TASKS screenshots; mockup
  https://claude.ai/artifact/D5Mam8SX31NqYJLqnLnN9u (5 boards) - "all seem ok" 23:03.
- Six tabs now, shown in EFT's order OVERALL GEAR HEALTH SKILLS MAP TASKS; page numbers unchanged (0 GEAR .. 4 MAP),
  OVERALL = 5 and the page shown at the first open. Place list 1,2,3,5,4,0 in Build.gek and Tick.gek.
- New UDFs: OvBuild (page under P/O), OvFill (level, name, karma title, HP / AP, S.P.E.C.I.A.L., limbs + crippled,
  DT / karma / caps, XP bar by iXPBase / fXPLevelUpMult, days / caps tiles, rows NOW + HEALTH AND CONDITION; again
  every 60 frames), OvRow (one row), OvXP (GetAV XP alone), OvQuest (active objective alone), OvMisc (GetPCMiscStat
  by name for 12 tiles + 8 GENERAL rows, alone so a bad name only blanks those).
- Untested / guesses: AV name XP, GetPCMiscStat "Name" syntax and names, GetActiveObjectives on no objective,
  exterior cell names (falls back to the worldspace), row text size at zoom 58, XP formula vs the Pip-Boy's %.
- Later: Reputation and Challenges sections, S.H.A.F.T. figure on the character plate, addictions in the rows.

## O.V.U.M. SKILLS tab = M4 (ovum/, 2026-12-17, Bald "SKILLS" 23:21) - TESTED in game 23:36 (all three sub-tabs, tags, perk pictures OK); bar / base fixes b12c759 + 6e0506a deployed 23:37
- Page 2 under P/S (EFT SKILLS layout from the mockup): level + XP bar on top, sub-tabs SKILLS / PERKS / S.P.E.C.I.A.L.
- UDFs: SkBuild (tiles), SkFill (XP, sub-tab views, skills cards: value / 100 + base and bonus, governing stat, gold
  when 100; S.P.E.C.I.A.L. rows: value / 10, base + bonus; every 60 frames from Tick, the perk list only on show),
  SkAv (GetAV / GetBaseAV by index), SkTag (tag skills via GetClassTraitNumeric (PlayerRef.GetClass) 0..3),
  SkList (GetPlayerPerks, traits first, AuxVar *OVUMPk, 13 a page), SkPerks (rows: name, TRAIT / RANK n via
  HasPerkRank), SkPerk (detail: GetTexturePath picture, GetFormDescription text), SkHit / SkHov / SkClick (codes 200+).
- Untested / guesses: are the player's tags really in the player's class (else TAG marks wrong or missing),
  GetTexturePath of a perk = its Pip-Boy picture path, description length / wrap, GetBaseAV vs the Pip-Boy's base.
- Later: skill icons (Pip-Boy skill pictures), unspent skill points, max rank per perk, Reputation (planned for
  OVERALL).

## O.V.U.M. HEALTH tab = M3 (ovum/, 2026-12-17, Bald "HEALTH" 23:38) - TESTED OK 12-18 00:04 (after the NVDoctorBag fix 2a1c21a)
- Page 1 under P/H (mockup Health board): left plate HP / AP, body figure Q0..Q5 = B.O.N.E.R. limb pictures (EFT skin
  copy first, then the B.O.N.E.R. addon; addon.ini HealthFigure=EFT / UMP45 / VaultBoy; none = plain boxes), each part
  in three tints (fine / hurt < 67 / crippled 0), six limb labels with bars, buttons STIMPAK / DOCTOR'S BAG (count,
  EquipItem by editor ID in HlUse.gek). Right: NEEDS (rads, H2O, food, sleep 0..1000 + stage), ACTIVE EFFECTS 12 rows
  from the core Fx channels (DxEffects.gek: icon, name, kind, time left). Refresh every 30 frames.
- UDFs HlBuild, HlFill, HlUse, HlHit / HlHov / HlClick (codes 300 / 301). Version 0.6.
- Untested / guesses: editor IDs Stimpak / DoctorsBag in the load order, figure tint look, FxCount filled in dev
  (needs FORESKIN 1.5.0 data layer), effect icons present, label positions vs the figure.
- Later: click a limb to heal just it (the stock Pip-Boy can; script has no such call), addictions list with what they
  do, effect magnitudes ("+25 DT").

## O.V.U.M. TASKS tab = M5 (ovum/, 2026-12-18, Bald "TASKS" 00:06) - TESTED OK 00:20 (UNTRACK only); TRACK via OVUM.dll in M6 (below)
- Page 3 under P/K: sub-tabs OPEN / COMPLETED (JIP GetQuests 0 / 1), the tracked quest first, 14 rows a page with
  ACTIVE / FAILED (GetQuestFlag 6) / DONE marks; right: name, state, OBJECTIVES (GetQuestObjectives q 0 open, q 1
  done, GetObjectiveText, 10 shown), TRACK button = SetActiveQuest (TkTrack.gek alone - unverified command) / untrack
  = JIP ClearActiveQuest. Names and objective texts go through StrSafe (no % on screen). Read at every show.
- Also: SkPerk descriptions now go through StrSafe (a perk text with % would crash the game).
- Not in v1: NOTES (no command lists the player's notes - LN AddNoteNS only adds; the stock Pip-Boy keeps them),
  quest locations / SHOW ON MAP (needs MAP), quest pictures.

## O.V.U.M. MAP tab = M6 + TRACK (ovum/ + editor/ovum/, 2026-12-18, Bald "ok,keep going") - TESTED OK 19:54 (after fixes 0b1aa9b MpJip, 52d14a7 clips)
- New helper plugin OVUM.dll (source editor/ovum/ovum.cpp, `sh editor/ovum/build.sh` with the editor's llvm-mingw,
  output ovum/NVSE/plugins/OVUM.dll). Separate from FORESKIN.dll on purpose: the dev FORESKIN.dll is built from
  local branches on Bald's PC (cjk-fonts-devstack ...), a second small DLL needs no merge. Events only (no opcodes):
  OVUM:Track, OVUM:Map, OVUM:MapHit; log OVUM_dll.log in the game folder. FNV 1.4.0.525 only.
- TRACK: TkSel shows TRACK on open quests, TRACKED - UNTRACK on the tracked one. TkClick passes the quest's form id
  in OVUM/_qfh + _qfl (as B.A.N.K. BuyPerk) and dispatches OVUM:Track -> PlayerCharacter::SetActiveQuest 0x009529D0
  (thiscall, quest or nullptr; JIP QueueQuestMsgHook calls it the same way). _qok 1 set / -1 not a quest / 0 no DLL.
- MAP page 4 under P/Map (MpBuild / MpView / MpFill / MpCard / MpQuest / MpHit / MpHov / MpClick, codes 500+,
  markers 600 + index): world map picture (root map world's TESTexture +0x24, path via the DLL) in a clipwindow
  660 x 660, zoom 1 / 2 / 4 (picture 825 * z, only 0.1..0.9 of it is world - JIP's constants), click the map = zoom
  in there, ZOOM + / ZOOM - / ON ME. Up to 360 markers (game's own icons, undiscovered icon when not travel-able),
  quest targets of the tracked quest + the player's own marker (8), player square. Right: world name, place (cell
  name / NEAR nearest marker / INSIDE), marker card (hover), tracked quest + 6 open objectives, counts.
- Map position = JIP GetWorldMapPosMults written out in C (DLL) - FORESKIN.log (Log=1) prints DLL vs JIP for the
  player at every MAP show: they must match.
- Tested 2026-12-18: TRACK sets the active quest; Capital Wasteland map + 31 markers (game icons) + 8 targets; DLL vs
  JIP player 0.5587/0.6846 vs 0.5586/0.6845; clipping OK at zoom x4. Lessons: JIP output vars need (parentheses);
  every tile inside a clipwindow needs clips 1. Still to watch: marker icon paths (OVUM_dll.log prints the first), map tint (palette OvumMap),
  interior start (no map until the player was outside once this session), TTW worlds, clipwindow at zoom 2/4.
- 0.30 (2026-12-20, untested): LOCAL MAP with fog (NOTES 2026-12-20). Watch: OVUM_dll.log "local:" lines (pictures,
  size, ref counts, fog), pictures upside down / shifted, interiors, a cell change while open (_lnew).
- Not in v1: fast travel (TravelToRef, needs the game's checks), local map (0.30), player heading arrow, mouse-wheel zoom,
  drag to pan, custom marker placing.
- 2026-12-18 19:54 Bald "地圖再加料, more smooth control" -> 0.9 (TESTED OK 20:08, Bald "ok,it work"): drag to move (left press that
  moves > 6 units; MpCtl _dg 3 makes MpClick skip the click), wheel 264 / 265 zooms 1.25 a notch at the cursor (keys
  taken from the game while O.V.U.M. is open, Open.gek), zoom 1 .. 8 continuous, the view glides 30 % a frame to its
  target (MpGo / MpZoomAt / MpCtl; anchored zoom keeps the map point under the cursor), right click zooms out, ZOOM +/-
  x2 / x0.5, ON ME glides to the player. Player facing = a nose square (OVUM.dll writes Pc _nx / _ny from rotation z),
  map refresh every 10 frames. Fast travel still open: needs the engine's fast-travel function (fnv_src on Bald's PC).
- 2026-12-18 20:10 Bald "快速旅行,also player 標記" -> 0.10 (TESTED OK 20:49: travel to Vault 101 arrived, the game's
  refusal is its corner HUD line; marker place / move / remove OK, placed = asked to 4 decimals, remove nulls +0x6F4): OVUM.dll events OVUM:Travel (the Pip-Boy
  map's own way: IsFastTravelAllowed 0x93D660, FastTravelRequest 0x34 bytes from FormHeap_Allocate + ctor 0x456540,
  marker at +0x30, RequestPositionPlayer 0x93BE30; Map/_ti in, _tok 1 / 0 game says no / -1 / -2 undiscovered) and
  OVUM:Mark (PlaceMarker 0x952E60 with x/y = MapFrac's inverse in the root map world, z 0; ClearMarker 0x952F90).
  MapHit also hits the player's own marker (_hi -2 -> code 590); the own marker is Qt0 with a light look (_own).
  Scripts: left click on a marker picks it (accent frame Hs, card "PICKED", button Cb 504 FAST TRAVEL when discovered /
  REMOVE MARKER on the own one, MpAct.gek); left click on the map drops the pick + zooms in; RIGHT CLICK on the map puts
  the own marker there (right-click zoom out is gone - wheel / ZOOM - instead), right click on it takes it away.
  Fast travel closes O.V.U.M. Card messages for refusals (Map/_ms, _mst). Still to watch: interior start (map world
  from g_lastRoot), compass showing the own marker.

## O.V.U.M. OVERALL v2 = Bald's EFT OVERALL screenshot (2026-12-18 20:50) + live 3D player preview (his pick 20:54)
- Mockup: board Overview.dc.html on the Design canvas (claude.ai/artifact/D5Mam8SX31NqYJLqnLnN9u): left = level emblem +
  big level + mini stats, karma picture, PLAYER PREVIEW, name + XP; right = sub-tabs GENERAL / COMBAT / SURVIVAL (7 x 2
  tiles each from the 43 Pip-Boy misc stats), STATISTICS sections. Bald: build it (2026-12-18 21:10).
- Preview = JIP LN AttachExtraCamera (a NiCamera hung under the player's third-person root, pcNode 1) +
  ProjectExtraCamera "cam" "*HUDMainMenu/<tile path>" fov px (renders the scene from that camera into a TileImage's
  texture, one frame per call). OVUM.dll 0.11 OVUM:PvAim writes the camera's local + world transform from the player's
  position / heading (in front at _pvd 230, height _pvh 70, looking back), OVUM:PvPost puts back the body / arms flags
  it swapped for a first-person render (_pvfp 1). Probe ovum_pvprobe/ (OVPVPROBE, dev only): F8 = four cameras with
  four axis conventions (VIEW A..D) -> which one is upright and facing the player; F10 = first-person mode; log
  Data/Config/FORESKIN/OVPVPROBE.log (render ms). NOT RUN. Unknowns: camera axis convention, first person (is the
  third-person body culled or detached, is it animated), cost a render, the world behind the player in the picture.
- Probe run 2026-12-18 21:03 (JIP 57.30): VIEW A = variant 0 (lens local +X, up +Y) right; third person whole body;
  first person + F10 whole body too (root app-culled bit cleared for the render, arms hidden); 2.3-3.0 ms a render.
- 0.12 BUILT (not run): OvBuild / OvFill / OvMisc rewritten to the mockup. Left: emblem + level, mini stats Mn0..5,
  live picture Pv (440 x 440, OvPv.gek: camera OvPvA attached on OVERALL show, rendered every PreviewEvery frames,
  taken away on tab change / close, hung again when PvAim finds none), karma box, name, XP + bar + to next level.
  Right: sub-tabs Ot0..2 (codes 20..22, OvHit / OvHov / OvClick) -> tiles via OvMs0 / OvMs1 / OvMs2 (OvTile, OvNum
  commas), STATISTICS R0..R33 two columns: Common stats 0..8, Health 9..16, Reputation 17..28 (OvRep: JIP
  GetLoadedTypeArray 104 + GetReputation, raw fame / infamy, no titles yet), Casino and Caravan 29..33. addon.ini
  Preview / PreviewDistance 200 / PreviewHeight 64 / PreviewFov 40 / PreviewEvery 2 / PreviewFirstPerson 1, palette
  OvumSubActive / OvumTextDark / OvumPreviewBack. OVUM.dll 0.12 reads the _pv traits from OVUM/P/O. Untested: all of
  it in game - framing, the picture at night (no light of its own), tile icon colour by SetUIFloat red/green/blue,
  GetLoadedTypeArray 104 = REPU, GetReputation in a Let (the wiki says it may only work in an if), SPECIAL / limbs
  gone from OVERALL (on SKILLS / HEALTH). Remove the OVPVPROBE files from the dev mod with this deploy.
- 0.12 RAN 2026-12-18 21:24 (no compile errors, no crash, render 2 ms); Bald: "only draw char, not the env, and better
  res". 0.13 BUILT (not run): OVUM.dll OVUM:PvShot = aim + draw only the player's third-person root into Pv (cleared to
  the Pb plate colour, PreviewSize 1024, true fov), OvPv.gek uses it instead of ProjectExtraCamera. PreviewSeeThrough=1
  = A8R8G8B8 cleared to alpha 0 (test only: shader alpha may show through the body). Untested: lighting of the body
  in first person (its light lists may be stale when the main pass culls it), decals off, cost at 1024.
- 0.13 RAN 2026-12-18 21:35 (0.80-0.88 ms a render, first and third person, no crash). Bald 21:37: redo the left column
  like EFT's character profile (long spec + 2 pictures). 0.14 BUILT (not run): left column = one full-bleed view: own
  pictures (tools/ovum/make_tex.py -> ovum/textures/FORESKIN/OVUM: blurred room backdrop with vignette, level emblem,
  karma_0..4 medallions, EXP plate, two shades), no plates / borders; level emblem + big level top left, Q D / K L /
  C KARMA as a 2 x 3 grid top right on a shade, karma emblem + name + value at 14 %, name 88 %, EXP plate + XP 93 %,
  2-unit olive bar + "XP TO LEVEL" 97 %; texts with a black copy <name>s (OvSh.gek), pictures via OvPic.gek.
  OVUM.dll 0.14 PvShot: picture 470:664 (_pvasp, 720 x 1024 px), framed by the head bone ("Bip01 Head" + PreviewHeadRoom
  16 over the root; head top 5 %, feet 86 %; PreviewDistance 320 -> fov follows, ~30 deg), studio light for the render
  only (sun NiLight retuned: warm key from the camera's top left, ambient 0.30, floor 0x011F947C; rim = a point light
  already in the body's light lists moved behind the player; all restored), light lists logged once. PreviewSeeThrough
  now 1 by default. Untested: all of it in game - body alpha in the see-through picture (hair, skin), key light
  direction sign, whether the sun is the body's light 0 (first person / interiors), rim (needs a point light), the
  head bone found in first person, text sizes / places with Bender, emblem looks.
- 0.14 RAN 2026-12-18 22:04: layout shows; the body came out see-through (only alpha-blended hair / fringe bits) - the
  body shaders leave the target's alpha at 0. Light lists empty on every part (sun "in 0 of 102") - but the lit pass's
  light 0 is the accumulator's sun anyway. 0.15 BUILT (not run): OVUM.dll PvAlphaFill = own quad after the draw, alpha
  only, depth test GREATER at the renderer's depth clear (+0x5E4), D3D state block restores the device (the engine's
  NiDX9RenderState cache stays right); accumulator +0x194 kept = world shadow scene; rim hack dropped (PreviewRim gone);
  log "sun before" values. Text y fixed (capitals centre at y + 0.05 x zoom): BaV 151, Nm 700, Xk 735, Xv 734, Xn 765;
  grid 287 + 94i, value at 82 / 94, zoom 50. Untested: the fill (depth clear value, state block), key light look.
- 0.15 RAN 22:37: still see-through - renderer +0x5E4 read 0.0 (reversed depth, or not the clear value), so the
  GREATER quad at z 0 passed nowhere. OVUM.dll 0.16 (not run): no clear value needed - quad at z 0 NOTEQUAL marks
  stencil 1, quad at z 1 NOTEQUAL + stencil EQUAL 1 writes alpha 1 (body = depth neither 0 nor 1); no stencil format ->
  only quad 2. Same run: CRASH 0.3 s after the first MAP open in Megaton (AI linear task thread, Megaton settler's
  ActorMover, eip 0x41200000 = 10.0f; no OVUM / FORESKIN in the stack). Other threads deployed at 22:10 (update rate)
  and ~22:32 (TileDump FORESKIN.dll) the same evening - cause open; retry MAP.
- Later: reputation titles (each faction's own thresholds); a rim light (would need a light attached to the body's
  lists for one render - AttachLight 0xB71560 + undo, risky).
- O.V.U.M. 0.25 GEAR look file (gear_A.py -> GrLook*.gek, click areas from the look, GearSnap): UNTESTED in game -
  open GEAR, click slots / grid / pouches / categories / PREV NEXT / card button; with Snapshot=1 copy
  gear_snapshot.ini to the hand-off. GearBuild2.gek unused (delete on the PC by hand).
- O.V.U.M. 0.26 HEALTH look file (health_A.py -> HlLook*.gek, HitBox, HlSnap): UNTESTED in game - open HEALTH, check
  the figure sits as before, click Stimpak / Doctor's Bag; with Snapshot=1 copy health_snapshot.ini to the hand-off.
- O.V.U.M. 0.27 SKILLS look file (skills_A.py -> SkLook*.gek, SkHit from the look, SkSnap): UNTESTED in game - open
  SKILLS, click the three sub-tabs, perk rows, PREV / NEXT; with Snapshot=1 copy skills_snapshot.ini to the hand-off.
- O.V.U.M. 0.28 TASKS look file (tasks_A.py -> TkLook*.gek, TkHit from the look, TkSnap): UNTESTED in game - open
  TASKS, click OPEN / COMPLETED, quest rows, PREV / NEXT, TRACK; with Snapshot=1 copy tasks_snapshot.ini to the hand-off.
- O.V.U.M. 0.29 MAP look file (map_A.py -> MpLook*.gek, MpHit buttons from the look, MpSnap): UNTESTED in game -
  open MAP, check it looks as before (markers, targets, player, zoom / drag, FAST TRAVEL, own marker), click ZOOM + /
  ZOOM - / ON ME; FORESKIN.log "MAP page built in .. ms (look MpLook, 360 marker places)"; with Snapshot=1 copy
  map_snapshot.ini to the hand-off.

## O.V.U.M. 0.32 - untested in game (2026-12-20)
- TASKS: click many quests, the picture stays right (no stripes), Nm / St / objectives in place.
- HEALTH: effect row ink colours stay right after effects change (same formula fault fixed).
- Tab bar: picked tab solid white, its label / icon dark and readable.
- LOCAL MAP: no grid lines; doors - more than 1 door in Megaton (log "local: doors" line).
- PERKS: wheel scrolls 3 rows, PREV / NEXT, picking a row after scrolling picks the right perk.
- GEAR: wheel scrolls 2 rows, PREV / NEXT a screen, items cut at the top / foot, hover + selection frames, cursor
  cells, 80-tile limit log line, colours from S.A.C.K.'s palette (log "GEAR cell colours"), grid picture look.
- TREATMENT pictures; AMMO pouch with a gun (only its ammo, not carried dim) and with melee (all ammo).
- O.V.U.M. 0.33 UNTESTED in game (Bald 14:28 list):
  - navbar: the picked tab is a full white rectangle (no dark corner / gap);
  - HEALTH TREATMENT: Stimpak / Doctor's Bag pictures whole, fitted in the card;
  - AMMO: select an ammo the weapon takes -> LOAD on the card (or right click) switches the weapon's ammo; the loaded
    one shows a SAGE bar and "LOADED" on the card. NOT proven: that EquipItem on ammo switches the loaded ammo
    (FORESKIN.log "GEAR action 4" line, then the bar moves);
  - PERKS: no PREV / NEXT / page; scroll bar right of the rows (shown with more than 13), wheel 3 rows, press / drag
    on the bar; rows still click;
  - GEAR: no PREV / NEXT / page line; wheel glides 2 rows, scroll bar drag / press; items slide under the grid's top
    and foot edge cut cleanly (clip window); every item has a tile at any scroll place (log "no tile left" gone);
    hover / selection frames follow; clicks hit the item under the cursor mid-glide; category change goes to the top;
  - GEAR page now 1610 tiles (was 1148): FORESKIN.log "GEAR page built in .. ms" - compare with 0.32;
  - right-justify was replaced by left-justify + me().width for K / N in the grid (in-game width trait on text).
- O.V.U.M. 0.47 (every page fills the screen, skill sources, new pictures): UNTESTED in game - go through all tabs;
  GEAR scroll / drag / right-click menu / INSPECT with the 3D model; HEALTH figure, ACTIVE EFFECTS card and wheel; MAP
  zoom, drag, markers, FAST TRAVEL; TASKS rows 15..18, PREV / NEXT, TRACK; PERKS scroll; the skill cards' source
  numbers against the Pip-Boy. Log: "page built in" per page, OVUM_dll.log for the skill rule it picked.
- O.V.U.M. on 16:10 and 4:3 screens: the panel's sides are cut (it is laid out for 1706 units) - would need a zoom of
  the whole panel.
- [ ] 0.47 sharp player picture: check FORESKIN.log "player picture N px" and OVUM_dll.log "picture size cap" on 2560x1440; the picture must not be cut at its bottom edge.
- [ ] O.V.U.M. 0.48 sounds: untested in game (zip on open / close, clicks, tab, hover tick, scroll, pick / put / refused; SoundVolume, HoverSound; no doubled sound on equip / use).
- [ ] O.V.U.M. 0.49 GEAR ghost icons from Bald's pictures: untested in game (empty slots, all 12 pictures Bald's: 11 icons + the figure).
- [x] O.V.U.M. 0.49c SKILLS page: look parts called in turn (was 38 deep, xNVSE stops at 30) - TESTED OK by Bald 2026-12-27 23:01 (log: SKILLS page built in 42 ms, all 7 pages built, no nest-depth error).
- [ ] O.V.U.M. 0.50: the 40 lint lines of main repaired (GetName, joined texts, Sv_Split) - untested in game: names in GEAR slots / card / inspect / menu, OVERALL, MAP, TASKS, SKILLS perks, the dev snapshots and log lines.
- [ ] O.V.U.M. 0.51 (review merged): untested in game - hotkeys 1, 3-8 from GEAR (save + load after), EQUIP / DROP of one of two copies, world map inside a building, load with the panel open (no zip sound), NarrowScreens=0, HEALTH active effects, OVUM_dll.log says 0.51.
- [ ] O.V.U.M. 0.52 HEALTH three-layer figure (HealthFigure=Riot in the dev ini; Riot set in the repo, Skeleton not): untested in game - fine / hurt / crippled tints of body + bones together, gear silhouette untinted, the rifle not cut off; HealthFigure=EFT unchanged. Bald decides whether the Skeleton set may ship.
- [ ] O.V.U.M. 0.53 HEALTH neon (hurt = red lines + halo, brighter when lower; crippled = black bones; fine very dark) and the GEAR riot silhouette: untested in game.
- [ ] O.V.U.M. 0.54 TASKS quest mini map (OVUM:TaskMap: targets of the picked quest, door out of buildings, other world, no target) and MAP header figures (places found / all, can travel, time, date): untested in game - the window's height with 10 objectives (clips flip), State/_nl for a two-line name, Tp never names an unfound place.
- [ ] O.V.U.M. 0.55 (stale map fixed, arrow, map follows the player, tab seam, contour lines on the map): untested in game - pick several quests after GEAR / HEALTH / OVERALL were open (each its own map; Wasteland Survival Guide in Megaton = HERE), walk with TASKS open (the map moves about once a second), the arrow on MAP and TASKS turns with the player (inside a building too), the picked tab has no white corner. Second part: MAP shows the same targets as TASKS (Was There A Call For Me? in Megaton: 8 towers, none at the gate, "8 ON THIS MAP"); no frame / ticks at the TASKS map's right, top or bottom edge; map_snapshot.ini has Fv0 Fv1 Fv2 Fk2 _kf _ka _kv.

## O.V.U.M. 0.48 (review 2026-12-23) - to test in game
Nothing of it was played. The list for the person is in the review thread's test list; the risky ones: OVUM:Hotkey
(save + load after it), EquipMe / DropMeAlt on the picked copy, world map in a building, first open after alt-tab in
exclusive fullscreen, percent signs in perk / quest names (row names are not run through StrSafe).
- [ ] O.V.U.M. 0.56 (effect icon corner marks, gear / ability pictures, fifty level badges): untested in game - HEALTH: abilities and gear show the vest / figure picture instead of the green arrow, corner marks in the row's colour; OVERALL and SKILLS: the badge of the level (11 = star + half a stripe), SKILLS right = next level, MAX keeps the level's.
- [ ] O.V.U.M. 0.57 DATA (NOTES / CHALLENGES / RADIO) and OVERALL RECORDS / REPUTATION: untested in game - FORESKIN.log "DATA page built", "view Nt / Cg / Rd / Rc / Rp built"; OVUM_dll.log "data: NOTES n notes", "data: CHALLENGES n listed", "data: RADIO n stations", "data: RECORDS karma k band b", "data: REPUTATION n known" match the stock Pip-Boy; a note marked read in the stock list after O.V.U.M. showed it; a tape's words; a picture note's size (BSA-only pictures drawn square); the radio tunes / turns off like the stock (and keeps playing after O.V.U.M. closes); karma value right (vtable slot 3 not proven); mod counters with JohnnyGuitar (DtXs.gek compiles); OVERALL sub-tabs 4 / 5 hide GENERAL's tiles.
- [ ] O.V.U.M. 0.58 holotape PLAY / STOP: untested in game - PLAY only on tapes the stock plays; a voice note plays its lines with subtitles like a stock pick (OVUM_dll.log "data: tape [name] n line(s) queued"); a tape with result scripts (MS08 notes, Ulysses logs, Point Lookout DLC04FF05) does what the stock pick does, once; STOP stops it with the stock click; another tape stops the first; it keeps playing after O.V.U.M. closes (as stock) and the deck shows STOP when reopened; a load / new game / main menu stops it and the radio is loud again ("data: tape stopped (load)"); the stock Pip-Boy notes page sees the same tape playing.
- [ ] O.V.U.M. 0.60 F11 Stat pictures / Perk pictures = VaultBoy: untested in game - the two options on F11, SKILLS cards / S.P.E.C.I.A.L. rows / perk rows / perk page with the game's pictures at the next opening, HEALTH ability rows with their perk's picture, back to OVUM = as 0.59.2.
- [ ] O.V.U.M. 0.59.2 WEAPON MODS cards / REPAIR rows: untested in game - the Beretta 92FS card: name on two lines, words below, nothing between the cards with none picked; a long REPAIR row name ends in ... before the gain.
- [ ] O.V.U.M. 0.59.1 DATA page channels: untested in game - NOTES list fills (OVUM_dll.log "data: NOTES n notes, m listed"), hover lights a row, a click shows the note, wheel / bar scroll, page change, ALL / filters; CHALLENGES, RADIO (tune / off), RECORDS (karma number, mod counters with JohnnyGuitar), REPUTATION fill and react. 0.57 - 0.59 never filled these in game (see NOTES "0.59.1"), so the whole 0.57 / 0.58 list below is first seen now.
- [ ] O.V.U.M. 0.59 REPAIR / WEAPON MODS / DROP... (GEAR): untested in game - menu rows REPAIR / MODS / DROP... and the card's
  REPAIR / MODS keys (dim at full condition / no mod carried, still open); REPAIR: rows as the stock Repair menu lists
  them (same-form copies, the repair list, the hotkey on the small line), nothing picked at the start, pick order
  gains, dim rows refused, REPAIR repairs the shown copy only, UIRepairWeapon, Items Repaired +n, the window stays with
  fresh numbers; with JIP bEnableFO3Repair the MAX mark and limit; scroll past 7 rows. WEAPON MODS: FITTED / YOU HAVE
  ONE / NOT CARRIED, FIT MOD on a worn weapon (off and on again, the 3D shows the mod), on a bag copy of a stack (only
  that one), health mod, UIItemGunsSmallUp, Weapon Mods stat. DROP...: 19 bandages (window at 19, WEIGHT 436 > 417),
  HALF / ALL / - / + / Shift / wheel / slider / typed digits / Backspace / Enter, typed 0 + OK = nothing, one pile on
  the ground, 1000s of ammo, a mixed weapon stack drops only that condition, Esc / X / right click / click outside close
  only the window; the number keys work again after (hotkeys 1-8). OVUM_dll.log "bench:" lines.
  Polish: words centred in DROP... (title DROP  <NAME>), no page words through the windows, mod short names, FIRE
  RATE = Attack Shots/Sec for semi-autos, kind line as INSPECT; no "bench: ... refused" / count-mismatch lines in
  OVUM_dll.log on good repairs / fits / drops, and repaired / modded copies keep their state after save + load.
