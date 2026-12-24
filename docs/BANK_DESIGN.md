# B.A.N.K. — Barter And Negotiation Kit

Design document, first draft 2026-12-12 (branch `chat/bank`). Status: **design only**. The only thing built is the
probe `BANKPROBE` (`bank_probe/`, dev only), which ran in game on 2026-12-12.

An EFT-style trader screen that replaces FNV's stock barter menu. It is a FORESKIN add-on, like S.A.C.K.

## Decisions (the user, 2026-12-12)
| Question | Chosen |
|---|---|
| How to replace the barter menu | **B: a fully custom grid** (built on S.A.C.K.'s grid and S.P.E.R.M. pictures), not a restyle of barter_menu.xml |
| Loyalty levels | **None** |
| Input | **Mouse drag** (keyboard extras optional) |
| v1 scope | **BUY / SELL only** (no repair, no loyalty, no barter-for-items) |
| Layout | **Layout B** of the mockup (artifact `NnmSzdNySEonbyfXgtWkFu`, "B.A.N.K. 交易畫面 mockup") |
| How to read the dialogue discount | **A: a small read-only `FORESKIN.dll` call** that reads BarterMenu `+0x88`, with no hooks |

### Layout B (from the mockup)
- **Left: trader showcase grid.**
  - The title row carries "Chet · caps · restock".
  - A "REFRESH STORE" label.
  - A category filter column on the grid's right side.
  - A stock count of 20 or more is shown as **"A LOT"**.
- **Centre:**
  - BUY / SELL tabs and a **DEAL!** button at the top.
  - Under them, the deal area. Items dragged in are listed there with their prices and the total.
- **Right: player stash grid**, with its own category filter column and a **SEARCH** box.
- **Cells:**
  - The cell size in the mockup is 40 px.
  - Each item shows its price tag in its top-left corner.
  - Item sizes span several cells, with pictures from `items.ini` (S.P.E.R.M.).
- **Restock:** the engine has no per-vendor timer (see Merchant data). It is shown as an estimate ("~"), or the
  label is dropped. To be decided in M5.
- **SEARCH:** typing text needs key capture (DLL or UIO). If that turns out to be too much, SEARCH moves to v1.1.

## Probe evidence (BANKPROBE, 2026-12-12, Chet in Goodsprings, TTW + Nuclear Sunset, profile "M - Vegas Shaders Test")
| What | Result |
|---|---|
| JIP `SetOnMenuOpenEventHandler (udf) 1 1053` and `SetOnMenuCloseEventHandler` | work. The open event fires with the menu already built. |
| JIP `GetMenuTargetRef 1053` | **the merchant** (Chet 00104C79). Same as the dialogue speaker (`GetMenuTargetRef 1009`). |
| Barter GMSTs at menu open | 2.5 / -1.0 / 0.15 / 0.45 (Buy Base / Buy Mult / Sell Base / Sell Mult). **Not** the esm values (1.55 / -0.45 / 0.45 / 0.45): something sets them while the game runs. |
| JIP `GetBarterPriceMult 0` / `1` | 2.5 / 0.15, which matches the GMST formula at Barter 0. **The menu's real multipliers.** |
| Dialogue discount (`ShowBarterMenu 50` after `setstage VMS16b 100`) | **not** in GetBarterPriceMult: it stayed 2.5 / 0.15. Shown prices were x1.5 (Power Grinder 24 -> 36). It lives only in BarterMenu `+0x88`. |
| JIP `GetBarterGoldAlt` (on the merchant) | 548 = 48 on Chet + 500 in his container (the total the merchant can pay). Vanilla `GetBarterGold` returned 0. |
| JIP `GetMerchantContainer` | "Chet Inventory" 00104C7A, 109 stacks. Chet himself carries 7 stacks. |
| ShowOff `GetCalculatedItemValue` (on an inventory ref) | value after condition and mods (.357 revolver: base 165, calc 34). **-1 for a quest item** (Chet's Journal). |
| Predicted sell prices vs the stock menu | Power Grinder 24.0 -> 24, Drill Bit 2.1 -> 2. With the discount: 36 and 3. **Exact.** |
| `InjectUIComponent "BarterMenu" "%z" xml` | **works**. The box drew inside the trade window, on top of it, placed relative to the menu. |
| A box injected into HUDMainMenu | drawn, but **under** the trade window. FORESKIN's own root has `visible 0` during menus. |
| `mouseover` trait of the injected rect | -999 (no such trait), so the engine's hover gives nothing. `GetCursorPos X/Y` works in the menu (pixels). |

## Architecture

### 1. Opening: keep the stock menu, cover it
- A JIP `SetOnMenuOpenEventHandler` on 1053 (registered at load by `ln_FORESKIN_BANK.txt`) calls `BANK\Open.gek`.
- **The stock BarterMenu stays open.** It already holds everything B.A.N.K. needs:
  - the merchant
  - the multipliers and the discount
  - the merged stock: merchant inventory + merchant container + loose items the merchant owns in the cell, with
    leveled lists already rolled
  - the "temporary GMST" dialogue scripts' values, which those scripts put back right after `ShowBarterMenu`
- Closing it and opening our own would lose all of that and flash for a frame.
- Open.gek hides the stock menu's children: `SetUIFloat "BarterMenu/<child>/visible" 0` for each top-level child,
  so it does not depend on whose barter_menu.xml is loaded. Then it injects the B.A.N.K. root
  `BarterMenu/BANK` (one full-screen rect, `locus 1`), with the stock menu's own position cancelled.
- Esc and the stock "Leave" button still close the menu, which closes B.A.N.K. (close event -> `BANK\Close.gek`, which
  only cleans up state: the tiles go away with the menu).
- Opt-out: `[Bank] Enabled=0` in the add-on's ini, or hold a key while choosing Trade, opens the stock menu
  unchanged. This is a safety valve while B.A.N.K. is young.

### 2. Prices (exactly the engine's: decomp `BarterMenu_GetSortValue` 0x0072ED00)
```
value = GetCalculatedItemValue (inventory ref)      ; condition + weapon mods; -1 = not tradeable
mult  = GetBarterPriceMult 0 (buy) / 1 (sell)       ; read once at open
disc  = FORESKIN BarterDiscount (BarterMenu +0x88)  ; -100..100, read once at open
BUY : a = value * buyMult;  disc > 0: a *= 1 - disc/100;  disc < 0: a *= 1 + |disc|/100
      a = perk entry point "Calculate Buy Price" (17) applied  -> see Open questions
      a = |a| > 1 ? round(a) : round(a, 0.1);  price = max(a, value)
SELL: a = value * sellMult; disc > 0: a *= 1 + disc/100;  disc < 0: a *= 1 - |disc|/100
      (no perk on sell)  a = |a| > 1 ? round(a) : round(a, 0.1);  price = min(a, value)
casino chips / caravan money (form types 0x6C / 0x74): no mult.
Shown: price <= 0 -> "--" (not sellable), < 1 -> "%.1f", else "%.0f".
Deal total: sum(price * count), signed (buy +, sell -); caps moved = floor(total).
```
- Rounding is `RoundToNearestStep`: `int(x/s) + (frac >= .5)`. Script: `Floor (x / s + 0.5) * s` for x >= 0.
- Stewie's `bNoFreeBarterItems=1` (`fFreeItemCost=0.25`): a zero-value item costs 0.25 to buy in the stock menu.
  How Stewie applies it is not known. Check in M2 against the stock list, and copy it.

### 3. The DLL call (the user's choice A): `FORESKIN:BarterDiscount`
- FORESKIN.dll has no opcode range of its own. Its script-facing calls are NVSE events (`FORESKIN:MakeSlots`,
  `RegisterEvent` + `SetNativeEventHandler`, `editor/src/main.cpp` ~6751). The same pattern applies here:
  - a script does `DispatchEventAlt "FORESKIN:BarterDiscount"`
  - the native handler reads `*(BarterMenu**)0x011D8FA4`. If that is not null, it writes `+0x88` (int, clamped
    -100..100 by the engine) and the two multipliers `+0x94` / `+0x98` (floats) as traits `_disc` `_bm` `_sm` onto
    the tile `BarterMenu/BANK`, using the Tile::Set function the DLL already calls (0x00A012D0)
- Read only: no hooks, no writes to game memory except tile traits.
  - ITR NVSE hooks BarterMenu::Close / TransferItem / RefreshListbox / CompleteTransaction, so the DLL must never
    hook those addresses.
- Offsets: confirm `+0x88` / `+0x94` / `+0x98` against `include/BarterMenu.h` and the BANKPROBE numbers (mults
  must equal GetBarterPriceMult) before relying on them. Log the values once per open (with [Debug] Verbose).
- Needs a DLL rebuild (cloud shell, `editor/build.sh`). The DLL version goes up with the next FORESKIN release.

### 4. Mouse: own hit test, drag state machine
- The stock menu already shows its own cursor. No `ToggleHUDCursor` and no DisableControl dance (that was HUD-only
  for S.A.C.K.).
- Every frame while 1053 is open: a `SetGameMainLoopCallback BANK\Tick.gek 1 1 2`. Menu-mode flag 2 worked in the
  probe: Hover.gek ran in the menu.
  - Read `GetCursorPos X/Y` (pixels) and convert to UI units (`x * 960 / iSize H`, as in SACK/TickMouse.gek),
    minus the BANK root's offset.
  - Hit test against the three areas (trader grid, deal area, stash grid) and the buttons (tabs, DEAL!, filters).
  - Left button: `IsKeyPressed 256 2` (raw).
- States: `idle -> press (on an item) -> drag (moved > 4 units or held > 150 ms) -> drop (released)`.
  - While dragging, a ghost copy of the item follows the cursor (one rect, x / y set every frame) and the cell under
    it is highlighted.
  - Drop on the deal area adds the item. Drop on its own grid cancels the drag.
  - Double-click also adds the item; right-click removes it from the deal area.
- Count: a stack dragged in moves all of it. Shift-drop or a wheel turn on the deal row changes the count (v1:
  the wheel, `GetMouseWheel` / keys 264 / 265 as in S.A.C.K.).
- Hover shows the item's name, condition and price in the deal-area header (a small info line, no tooltip window
  in v1).

### 5. Two grids: S.A.C.K.'s Fill / BuildGrid, parent-path aware
- S.A.C.K. today builds ONE grid at `HUDMainMenu/HSF_Root/SACK` and keeps its state in that tile's traits and in
  `*SACK*` AuxVars. B.A.N.K. needs two, under `BarterMenu/BANK/Trader` and `BarterMenu/BANK/Stash`.
- Plan: copy the parts into `BANK\` UDFs that take the grid's parent path and an AuxVar prefix (`*BkT` / `*BkS`):
  - `Grid.gek {path, cols, rows, cell}` builds the cells G<n> + items C<k> (from BuildGrid.gek)
  - `Pack.gek {container, prefix, filter, side}` lists, sorts and packs, big first, first fit (from Fill.gek)
  - `Page.gek {path, prefix, page}` fills the item tiles
  - S.A.C.K. itself is not changed in v1. Moving the shared code into core (`FORESKIN\Grid*.gek`) so S.A.C.K. and
    B.A.N.K. share one copy is a later clean-up, and would need a FORESKIN release.
- Pictures and sizes: S.A.C.K.'s `items.ini` [Icon] (`EditorID=picture,across,down,category`, 5887 entries) and
  `textures\FORESKIN\Addons\SACK\Items`. B.A.N.K. reads S.A.C.K.'s files, so **B.A.N.K. requires S.A.C.K.**
  (simplest, no 2nd copy of thousands of pictures). Items without a picture: the Pip-Boy icon in one cell, as S.A.C.K.
  does.
- Trader list source:
  - 1st choice: the stock menu's own list (JIP `GetMenuItemListRefs` / `GetBarterItems`), so the merged stock and
    the stock filters (quest items, caps, nameless, the vendor's buy/sell flags, Stewie's flags) come for free.
  - Fallback: `GetAllItemRefs` on the merchant + `GetMerchantContainer`, with the filters copied (see 6). Pick in M2
    by comparing with the stock list.
- Player list: the same, from the stock menu's player list. That one already hides stolen-from-this-merchant items
  (`BarterMenu_RemoveStolenItems`) and quest items.
- Count >= 20 -> "A LOT" (trader side only, as in the mockup). Price tag top-left of each item (the side's price).
- Category filters: S.A.C.K.'s 8 categories from `items.ini` (ItemCat), plus "All". One column per grid.
- Paging: S.A.C.K. pages. The wheel over a grid turns its page.

### 6. DEAL!: execution and the stock menu's rules
- DEAL! is enabled when the deal area is not empty and caps allow:
  - BUY: player caps >= total
  - SELL: merchant's `GetBarterGoldAlt` >= total. The stock menu caps payment at the merchant's caps. B.A.N.K.
    shows the total in red and disables DEAL! instead (EFT style).
- Execution (one frame, script):
  - **Buy:** each item `RemoveItemTarget` (JIP, keeps condition, mods, ownership) from where it lies (merchant or
    the merchant container, as listed) to the player, with ownership cleared (clearOwnership 1, as the stock menu's
    transfer flag 0x4000 does). Caps: player -> merchant container (or merchant when there is none).
  - **Sell:** each item player -> merchant container (stock menu: `player->RemoveItem(.., target)`). Caps: from the
    merchant's sources -> player, the merchant's own inventory first, then the container (as
    CompleteBarterTransaction), up to what they have.
- Rules copied from the stock menu (decomp `BarterMenu_PlayerFirstPassFilterFunc`, `IsFilteredFromBarter`,
  `CompleteBarterTransaction`):
  - never trade quest items (`GetCalculatedItemValue == -1` or the base form's flag 0x400, see SACK/ItemCat.gek), caps,
    unplayable or nameless items
  - the merchant does not take items it owns (stolen from it)
  - the vendor's AI service flags per item type, plus Stewie's `bBarterCheckActorBuySellFlags=1`. Taken for free if
    the list comes from the stock menu.
  - selling the ammo the player has equipped clears it (the stock menu does this)
  - equipped items: the stock menu lists them, and selling one unequips it. `RemoveItemTarget` on an equipped item
    skips OnUnequip, so unequip first (`PlayerRef.UnequipItem`)
  - items with scripts (OnAdd / OnDrop) run them as in a normal transfer
- After a deal: rebuild both lists (or ask the stock menu to refresh: JIP `RefreshItemsList`), then clear the deal area.
- One undo point: none in v1. The deal area is the "cart", nothing moves before DEAL!.

### 7. Merchant data and restock
- The merchant container is on the actor reference (`ExtraMerchantContainer`, `GetMerchantContainer`), not on a
  faction.
- Restock = cell reset: `iHoursToRespawnCell` GMST (vanilla 72 h; Nuclear Sunset's value not checked), JG
  `IsCellExpired`. There is no per-vendor timer, so the title shows "restock ~Nh" counted from the first time
  B.A.N.K. opened this merchant (AuxVar on the merchant, game time), or the label is left out. Decide in M5.
- "REFRESH STORE" in the mockup is a label (EFT look), not a button, in v1.

## Crash hunt and the static-frame decision (2026-12-12)

Evidence (logs + CrashLogger copies in HSF_dev_attic/incoming/crash-2026121217*-bank*):
| Time | Build | Stage | Crash |
|---|---|---|---|
| 17:03 | M2 (double close) | closing | SetNodeAlpha 0x007124B2 <- 0x00712690, BANK tiles on the stack |
| 17:28 | M2h | 5th open, after "open done", before the first tick | C0000409, caller 0x00712690 |
| 17:37 | M2i | 3rd open, 1.2 s after a LEAVE | same |
| 17:45 | M2j (build from the main loop) | 1st open, same stage | 0x00A5C6AF, NiNode "BANK" + a refcount-0 NiNode |
| 17:51 | M2k mode 3 (frame, no grids) | 2nd open, same stage | C0000409, caller 0x00712690 |
| 17:56 | M2l mode 5 (frame injected, stock NOT hidden) | 1st open, same stage | (same family) |

Bisect (BANKMode, console `player.AuxVarSetFlt "BANKMode" N`): 1 = off: 33 opens, no crash. 2 = hide the stock
parts only (auto leave): 10 opens, no crash. 3 = frame without grids: crash. 5 = frame injected over the visible
stock menu: crash on the first open. So neither the grids nor the hiding: injecting the frame into the open
BarterMenu at runtime (InjectUIComponent, ~30 tiles) is enough.

fnv_src: 0x00712690 is inside AlphaInterface::SetNodeAlpha (0x00712450..0x007126c0), the recursive call over the
node's children - the menu fade walks the menu's node tree and reaches a freed child node. Why a runtime-injected
tile leaves a freed node there is NOT proven (the engine source of JIP's inject is not in fnv_src).

Decision: no runtime inject into BarterMenu. The frame is a static include (menus/prefabs/BANK/Frame.xml, written
by tools/bank/gen_frame.py, added to BarterMenu by UIO: uio/public/BANK.txt `BANK\Frame.xml::BarterMenu`), hidden
(visible 0) until Make.gek places and shows it; scripts only set traits. UIO is already a FORESKIN requirement.
Next (after the frame passes): the grids as a fixed pre-built cell pool in the same kind of include (2 x 80 cells
+ their picture / price / count texts), the scripts only fill traits.

Result M2m (2026-12-12 18:02): static frame, mode 3, 26 opens + LEAVE, no crash (the runtime-injected frame crashed
on the 1st-2nd open). M2n: the grids moved into Frame.xml as well - T and S each with 25 grid lines, 80 item slots
C0..C79 (rect + B background + I picture + P price + N count; multi-cell items = one slot resized by its traits,
Page.gek, as before), Hv, 6 filter buttons + labels, the filter bar, the page label. ~900 tiles, 236 KB of XML,
parsed by the engine with the menu. Grid.gek / Build.gek / Box.gek / Txt.gek stay only as the fallback when the
include is missing.


M3a (2026-12-12): Drag.gek (called by Tick every frame: press on an item of the active side, drag after 6 units with
the ghost Gh, drop on the deal area adds the whole stack, right click on a deal row removes it) and Tray.gek (rows
R0..R12, total, caps after, warning; AuxVars *BkD*; once per base). BUY / SELL switch empties the tray; items in the
tray are dimmed in their grid (Page.gek). All tiles static in Frame.xml. Open question for M4: the total is the sum
of unit price x count as shown - check it against the stock menu's total with fractional unit prices.


M4a (2026-12-12): Deal.gek on DEAL! (zone 3). BUY: container first, then the merchant, RemoveItemTarget .. 1 (clear
ownership); caps player -> container (or merchant). SELL: unequip if equipped, player -> container (or merchant);
caps merchant first, then container. Total = sum of the tray's line totals (unit price x count per list entry),
rounded to whole caps; refused when the caps do not cover it. Everything logged ("bank: DEAL ..."). Deferred: the
merchant not taking items it owns (stolen from it), the vendor's buy/sell type flags + Stewie's
bBarterCheckActorBuySellFlags on the SELL list, the EP17 buy-price perk, the stock menu's rounding of fractional
totals, the barter sound.


M4b (2026-12-12), from fnv_src bartermenu.cpp: whole caps = floor of the signed float total (CompleteBarterTransaction
0x0072fd10): a buy rounds down, a sale rounds up (tray total and DEAL! alike). SELL list: the merchant's buy / sell
type flags (IsFilteredFromBarter 0x0072e6c0 via JIP GetServiceFlag: weapons + ammo 1, armour 2, books 8, misc 1024,
keys never, aid = any of 4 / 16 / 32 / 64 - the aid kind is not read yet) and no items the merchant owns (stolen from
it; faction ownership not yet). GetBarterGoldAlt keeps its value while the menu is open: the trader's caps are
counted in BANK/_tc. Stock deal sounds: ITMBottlecapsUp (buy) / ITMBottlecapsDown (sale) - not played yet (an editor
ID in a UDF that does not resolve breaks its compile). EP17 buy-price perk: not applied, not yet compared.


M4c (2026-12-12): FORESKIN.dll event FORESKIN:BuyPerk (ApplyPerkModifiers 0x005E58F0, entry point 0x11, as
BarterMenu_GetSortValue: after mult + discount, before rounding; the form id goes in as two 16-bit traits) -> a
core DLL change, FORESKIN 1.4.1 needed. SELL list: aid by equip type (GetEquipType 10 chems -> flag 32, 11
stimpaks 64, 12 food 16, 13 alcohol 4), faction-owned items left out when the merchant is in that faction (rank
not checked). Not done: the deal sounds (ITMBottlecapsUp / Down - no safe way to name a sound in a UDF found yet;
the DLL could play them), casino chips at mult 1 (form types 108 / 116 in GetSortValue).

### M4 done
Buy / sell through DEAL!, caps both ways (trader caps counted while the menu is open), stock rounding, refusal
without caps, vendor type flags (Stewie), no buy-back of the merchant's own or its faction's items, quest items /
caps / nameless left out, equipped items unequipped before a sale, EP17 buy perk, every transfer logged.

### M5a: stash SEARCH box, debug code out (2026-12-12)
- Search.gek, static tiles only (StQ box, StQt text, StQx "X" in Frame.xml). Click the box = focus (box lighter,
  caret "_"); A-Z 0-9 space type, M5b: . , - ' / = : (numpad . - too), Shift+9 0 = ( ), Shift+= = +, Backspace deletes, Enter or a click anywhere else lets go, the X clears. The stash
  is packed again 12 frames after the last key (or at once on Enter / unfocus / X), from page 1. Pack.gek side 2
  keeps only names with the query in them (`Sv_Find`, any case). The trader side is not filtered.
- Keys while focused: `DisableKey k 1` for each of the 48 keys (Shift only read, never taken) that was not already disabled (`IsKeyDisabled`,
  list in `*BkKd`), read raw with `IsKeyPressed k 2` (edge state `*BkKp`). Given back (`EnableKey k 1`, op 3 / 4) on:
  unfocus, Enter, another menu on top (pause), LEAVE (before the stock click), the tick ending (menu gone, op 4 touches
  no tile) and every close event (op 4). Esc is never taken (pause menu works, and unfocuses).
- AuxVars: `*BkQ` query (" " = empty), `*BkSF` focus, `*BkQn` frames to the re-pack. Make.gek resets them per menu.
- Debug code removed: the BANKMode bisect switch (Open / Make / Tick), AutoLeave.gek, the 60-frame heartbeat. Open /
  tick / click / LEAVE / close / timing lines only with `Debug=1` in `Config/FORESKIN/Addons/BANK/bank.ini`
  (Boot.gek reads it into `*BkDbg` at every load). Always logged: the boot build line, the merchant / DLL discount,
  the deals, errors. The crash rules stay: static tiles only, LEAVE-only close, nothing touched after LEAVE.

### M5c: icons of engine-made items (2026-12-12)
- Bobby Pins (Lockpick 0000000A) and caps have no EditorID in game, so "Icon:"+EditorID missed and the Pip-Boy
  picture showed. Pack.gek now also tries "Icon:Fid"+form id (`Sv_Construct "%i"`, 8 hex digits), items_local then
  items - the same keys S.A.C.K. 1.2's index and Fill.gek use.

### M5d: art pass (2026-12-13)
- gen_frame.py restyled with ChatGPT (Bald's choice), reviewed here: every old tile name, parent, "_" trait, x / y /
  size / depth / visible kept (script diff of the tile tree: 0 changes), 63 new decoration tiles (1033 in all), no
  target, CRLF. Boxes now use vanilla interface\shared\solid.dds; decoration also uses shared\line\fade_to_*.dds,
  barter\barter_arrow_buy_on / sell_on.dds, stats\cond_triangle.dds - all seven found in Fallout - Textures(2).bsa
  (a UI mod replacing them changes the look). Fonts 1, 2, 5, 8 (8 = the setup's Bender font). Copies with
  <copy src="sibling(..)"> for the tab wash, filter light, hover rim, page thumb.

### M5e: stacks merged, exact entries moved (2026-12-13)
- Why things did not stack: GetAllItemRefs gives one inventory reference per entry, and the game keeps separate
  entries for the same base form when the extra data differs (owner / stolen, hotkey, condition, worn) and per source
  (merchant container vs merchant). Pack.gek now merges entries with the same base form AND the same unit value
  (stringmap "<form id> <value %.2f>" -> list index, counts summed). A different condition = a different value = its
  own cell.
- The deal tray keys rows by base + value (*BkDV), Page dims only that cell. DEAL moves the exact entries through
  Move.gek {src, dst, base, value, count, clearOwner, skipTraderOwned}: GetAllItemRefs again, first entry with that
  base and value (within 0.01), JIP `ref.RemoveMeIRAlt n clr dst`, read again after each move (max 40). BUY: the
  container first, then the merchant (not when it wears that base), owner cleared. SELL: unequip the base first,
  owner kept, entries owned by the trader skipped (same rule as Pack.gek). Logged counts are the player's count change.
- Still by base form: the unequip before a sale (if the player wears the other copy of a weapon, that one is taken
  off too, but the right copy is sold).

### Styles (M5f, 2026-12-13): A EFT Classic, C Mojave Edition
Bald's choice: two looks, picked at install time (FOMOD option later), a restart to switch - no in-game switch, no
doubled tiles. Everything is in `tools/bank/gen_frame.py`:
- `STYLE_NAMES` (key -> name), `ACTIVE` (the style written as Frame.xml / style.ini in the repo, now 'A').
- `PALETTE[key]`: the static colours `frame()` builds with (WHITE PAPER DIM EDGE LINE PANEL TAB DARK STRIP).
- `RUNTIME[key]`: the colours the scripts set, 0xRRGGBB: `SearchBox`, `SearchBoxFocus`, `SearchText`,
  `SearchTextActive` (Search.gek), `CellCat0` - `CellCat8` (Page.gek; S.A.C.K. categories 0 none, 1 blue, 2 yellow,
  3 black, 4 grey, 5 orange, 6 purple, 7 green, 8 red). 0 / missing = built-in default (style A's values).
- `frame(style)`: builds every tile of one style. Per style may differ: colours, fonts (1-8), textures (vanilla
  archive paths or FORESKIN\white.dds), decoration tiles (`trim(...)`, new unique names, depth below text 30 and
  items). Must NOT differ: functional tile names, parents, "_" traits, x / y / width / height / depth / visible,
  the click rects (BUY 680,60,138,44 / SELL 822,60,138,44 / DEAL! 680,114,280,56 / LEAVE 1480,6,150,34 / grids
  20,96,640,764 and 980,96,640,764 / deal area 680,180,280,680 / search 1400,64,210,28 / cells 56 x 56 / tray rows
  x 686, y 240 + i*40, 268 x 36); StQ, StQt, cell B, I, TbOn, Hov stay single plain rectangles. Static tiles only,
  no target, CRLF, standard-library Python, < ~300 decoration tiles per style.
- Output per style: `bank/menus/prefabs/BANK/Frame_<key>.xml`, `bank/Config/FORESKIN/Addons/BANK/Style_<key>.ini`;
  the ACTIVE one also as `Frame.xml` (UIO includes only that one) and `style.ini` (Make.gek reads [Runtime] at every
  trade open into *BkSty: 0-3 the search colours, 4-12 the categories).
- Check after a new design: a tile-tree diff of each Frame_<key>.xml against the last tested one (names, traits,
  geometry) and the texture paths against the BSAs (tools/bsa_extract.py).

### M5g: ChatGPT's styles A and C (2026-12-13)
- gen_frame.py from ChatGPT (edited in the worktree; notes in release/BANK-Styles.md, preview PNGs and two
  "skin pack" zips in release/, not in git). Checked here: regenerates byte-identical; against the tested M5f frame
  0 missing tiles, 0 changed x / y / size / depth / visible / locus, 0 changed "_" traits; A 1323 tiles (+290,
  incl. PriceShade in every slot), C 1242 (+209); no target; CRLF; no new tile at depth >= 30. Textures: the seven
  of M5d + (A) icons\pipboyimages\items\items_nuka_cola_cap.dds and five icons\typeicons\hot_keys_icon_*.dds,
  all found in Fallout - Textures(2).bsa. RUNTIME has 6 more keys (Accent, HoverVeil, WarningText, DealNormal,
  DealHover, DealDisabled): baked into the XML, no script reads them yet.
- Deployed: A (ACTIVE) as Frame.xml + style.ini. C: Frame_C.xml + Style_C.ini -> copy over Frame.xml / style.ini
  of the dev mod (or ChatGPT's BANK-Mojave.zip as an MO2 mod below B.A.N.K.), restart.

### M5 (left)
- art: EFT look (panels, fonts, the DEAL! button states, ghost / dim), deal sounds, a pickup sound on drop
- restock label (section 7) or leave it out
- packaging: B.A.N.K. as an add-on mod (bank/ = zip root) requiring FORESKIN 1.4.1 (BarterDiscount + BuyPerk
  events, the UIO include) + S.A.C.K. (pictures, ItemCat) + UIO; README, Nexus page, release zip in package.py
- the fallback runtime-inject path (Build / Grid / Box / Txt) can go once the UIO include is required

## Files
```
bank/ (repo)  ->  dev mod "FORESKIN - BANK (dev)"
  NVSE/plugins/scripts/ln_FORESKIN_BANK.txt          registers the 1053 open / close handlers (after FORESKIN boots)
  NVSE/user_defined_functions/BANK/
    Open.gek     hide stock children, inject root, read mult / discount / caps, start Tick        (< 10 KB)
    Build.gek    root, panels, tabs, DEAL!, deal area, filter columns (XML in pieces < 15000 chars each)
    Grid.gek     cells + item tiles for one grid {path, cols, rows, cell}
    Pack.gek     list + sort + pack one side {source, prefix, filter, side}
    Page.gek     fill one grid page
    Price.gek    price of one inventory ref {ref, side} -> float (formula above)
    Tick.gek     cursor, hit test, drag state machine (small: only state changes call other UDFs)
    Drag.gek     ghost item follow / drop
    Tray.gek     deal area rows, total, DEAL! enabled
    Deal.gek     execute the deal + rules
    Filter.gek   category / tab clicks
    Close.gek    clean-up of AuxVars, Tick off
  config/FORESKIN/Addons/BANK/addon.ini              [Bank] Enabled, cell size, columns, colours ([Palette], editor)
  textures/FORESKIN/Addons/BANK/                     tab / button / frame art (EFT trader look)
```
- Every UDF stays far under 16 KB of built string per inject (CLAUDE.md 16 KB rule: `Sv_Length < 15000` check,
  else SafeInject.gek). Tick-type scripts stay under ~10 KB total size: S.A.C.K. hung the game when Tick / Build
  grew too large (NOTES 0.12 / 0.13.1).
- No `;` `{` `}` in strings, no empty "" arguments, no bit operators, no negative literals (CLAUDE.md rules). Run
  `tools/lint/gek_lint.py` before every deploy.

## Changes to core FORESKIN
- **FORESKIN.dll:** the `FORESKIN:BarterDiscount` event handler (above). That is the only core change v1 needs, so
  **B.A.N.K. requires FORESKIN 1.4.1 or later** (whichever release first carries the DLL change).
- **DLL lineage (2026-12-12):** chat/bank built de20a2472497d4f6 (BarterDiscount + BuyPerk). The EFT-options thread
  built a combined DLL on chat/eft-options-dll ca250f7 = chat/bank c1e992d + its editor heading-kind changes
  (editor/src/main.cpp only), sha d743566b; it may replace de20a247 in the dev mod. Any further B.A.N.K. DLL change
  (e.g. deal sounds) must be built from chat/eft-options-dll or carry ca250f7's main.cpp changes, else the editor's
  Options headings disappear.
- Nothing else in core. B.A.N.K. lives in its own add-on folder like S.A.C.K. and does not use HSF_Root, because
  the HUD is under the trade window.
- Later (not v1): the shared grid code in core (see 5), which would need another FORESKIN release.

## Conflicts to check
- **VUIE / "[ALT] Vanilla UI Plus"**: they ship barter_menu.xml. B.A.N.K. hides children by enumerating them, so any
  barter_menu.xml should work. Test with both. Never ship or copy VUI+ files (CLAUDE.md licence rule).
- **Pip-Boy UI Tweaks**: registers its own 1053 open handler (`ln_PipBoyUITweaks.txt:336`) and ships barter prefabs.
  Check the order of handlers and that its tiles get hidden too.
- **Item Inspect Menu**: barter prefabs. Check its key does nothing harmful while B.A.N.K. is open.
- **ITR NVSE 2.2.2**: hooks BarterMenu Close / TransferItem / ShouldHideItem / RefreshListbox / CompleteTransaction
  and has `ShowBarterMenuWhitelist/Blacklist`. B.A.N.K. never calls those engine paths for moving items
  (RemoveItemTarget), so ITR's TransferItem hook does not see B.A.N.K. trades. Check that this is acceptable
  (e.g. whitelist barter must be respected: take the list from the stock menu, see 5).
- **Stewie's Tweaks**: `[Menu Search] bBarterMenu=1` (its own search in the stock menu, hidden by B.A.N.K.),
  `bBarterShowCapsChange`, `bNoFreeBarterItems` (see 2).
- **NS.esm `BRWPreActivate`**: Nuclear Sunset's buy-in-world (ShowOff OnPreActivate). Not a barter menu, not
  affected.

## Open questions
1. **Buy perks (entry point 17 "Calculate Buy Price").** There are many in this load order (S6S, EDGE, Vegas Elysium,
   TTW bobblehead, Master Trader, Scoundrel). Options:
   - (a) read the stock menu's shown price per item from its list tiles (exact, including perks and Stewie),
   - (b) let the DLL call the engine's `BarterMenu_GetSortValue` 0x0072ED00 (exact, a call, still no hook),
   - (c) drop perks (wrong when the player has one).
   Lean (a) or (b). Decide in M2 after comparing with the stock list.
2. **Speech-check discounts:** the vanilla ones go through `ShowBarterMenu N` (covered by the DLL read). Check one
   that NS / EDGE run through temporary GMSTs (the mults read at open already include them: verify once).
3. Charisma Tweaks (CHROverhaul) may change the Barter skill during dialogue. Covered, because B.A.N.K. reads the
   menu's own mults.
4. Equipped items in the stash grid: show them with a mark (EFT does) or hide them?
5. Restock label: estimate or drop (M5).
6. SEARCH text input: done in script (M5a: DisableKey + raw IsKeyPressed), no DLL needed.

## Milestones (each tested in game before the next)
| M | What | Done when |
|---|---|---|
| **M1** | DLL `FORESKIN:BarterDiscount` + skeleton: open handler, stock children hidden, empty B.A.N.K. frame (3 panels, tabs, DEAL!), Esc closes | discount / mults logged = BANKPROBE numbers; the frame covers the stock menu with every barter_menu.xml in the profile |
| **M2** | Two grids, read-only: trader + stash packed with S.P.E.R.M. pictures and sizes, price tags, "A LOT", paging | every price equals the stock menu's (incl. a discount vendor; perk decision made) |
| **M3** | Mouse: hover info, drag with ghost, drop into the deal area, remove, count, BUY / SELL tabs, running total | drag feels right at 2560x1440. Nothing moves yet. |
| **M4** | DEAL! execution + all rules of section 6 | buy / sell at 3 merchants (one with a container, one without, one with a discount) with caps and items matching what the stock menu would have done |
| **M5** | Polish: category filters, SEARCH (or v1.1), restock label, sounds, EFT art, addon.ini options, README / Nexus page | release candidate |

The BANKPROBE files stay in `FORESKIN (dev)` until M1 replaces them:
- `NVSE/plugins/scripts/ln_FORESKIN_BANKPROBE.txt`
- `NVSE/user_defined_functions/BANKPROBE/`

## M6 — EFT trader layout: deal grid, swap mark, Space, icons (2026-12-13)
- **Deal grid** (`D`, 680,240, 5 x 9 cells of 56, 45 slots, same cell look as the side grids): Tray.gek keeps the
  rows (*BkDB/C/P/V/U/W/H/Ix/Ct/Pic), DGrid.gek packs them first-fit with the true S.A.C.K. footprints and writes the
  cell map `*BkDM` (row+1 per cell). Items wider than 5 are scaled to 5 columns keeping the aspect
  (h = ceil(H*5/W), clamped 1..9); the centre column was not widened (frame 1640 must fit 1706 at 16:9). A row that
  does not fit is refused ("the deal is full - no room for that one"). Price top-left with the currency icon, count
  bottom-right. Remove: right click on it, or drag it back onto its own side's grid (Drag.gek `_ds` 1).
- **Swap mark**: an item in the deal stays in its grid, dimmed (alpha 70), with `Sw` (swap.dds) centred (Page.gek).
- **DEAL bar**: handshake, "DEAL!", total with the currency icon on the right, a SPACE chip.
- **Space = DEAL!**: barter_menu.xml binds only `<xbuttonx>`/`<xbuttonb>`, but the hidden stock lists could still
  react, so Tick.gek holds key 57 disabled while trading (`*BkSpD`) and reads it raw (`IsKeyPressed 57 2`). Fires
  only when the SEARCH box is not focused and the deal is not empty. Given back by Search.gek op 4 (LEAVE, menu
  gone, every close event) and when another menu is on top.
- **Tabs**: BUY 680-798 / SELL 802-920 with cart icons; clear button 924-960 (zone 8) = Tray op 3.
- **Filters**: icon buttons; hovering one writes its name in the info line (grid trait `_hf`).
- **Icons**: `tools/bank/make_icons.py` turns `tools/bank/icons_src/<name>.png` (64x64 RGBA, white glyph on fully
  transparent background) into `textures/FORESKIN/Addons/BANK/icons/<name>.dds` (A8R8G8B8 64x64, full mips);
  placeholder glyphs when a PNG is missing. Names: cur swap deal cart clear cat_all cat_wpn cat_ammo cat_gear
  cat_aid cat_misc. In-game sizes: cur 11-16, swap 28, deal 36, cart 24, clear 24, cat_* 28. The current set is
  ChatGPT's (HSF_dev_attic/incoming/bank-icons-chatgpt, cur = a bottle cap).

## M7 — layout unlocked for the art pass (2026-12-13)
- `gen_frame.py` LAYOUT_KEYS (52 numbers) are written to `Style_<X>.ini [Layout]`; `Layout.gek` (called by Make.gek
  once per trade menu) reads them into `*BkLy` (index = position in LAYOUT_KEYS; a missing key, <= 0 or > 2000 keeps
  the M6 number). Keys: Buy/Sell/Clear/Deal/Leave XYWH, Search XYWH + SearchClearW, hover/drop zones TZone/SZone/DZone
  XYWH, TGridX/Y + TCell, SGridX/Y + SCell, DGridX/Y + DCell, TFiltX, SFiltX, FiltY, FiltPitch, FiltW, FiltH.
- Readers: Tick.gek (all zones in a loop, search box + its X, TbOn x), GridIn.gek (grid origin / cell, filter
  buttons, FOn y), Drag.gek (deal grid hit test, ghost size by the source grid's cell), Page.gek and DGrid.gek (cell
  size: positions, footprints, picture boxes; small pictures are cell - 12). Pools stay 10 x 13 / 5 x 9 / 6 filters.
- The click-area tiles (TbB TbS TbC TbOn Deal DealHot DealOff EscB StQ, grids T S D with their lines, rail and
  hover, filter buttons + FOn + labels + icons) are built from the same numbers, so art and hit area move together.
- Item cells (T/S/D C<k>) accept any extra children via SLOT_TRIM (sized from the cell's _w/_h); the scripts only
  touch B I P N Sw by name and never walk children.
- `tools/bank/check_frame.py [folder]` enforces the crash rules (ASCII/CRLF, no target, unique names, fonts 1-8,
  allowed textures, every script path and the cell pools, [Layout] complete and inside 1640 x 880, click tiles on
  their rectangles). `gen_frame.py FOLDER` writes the style files flat into a hand-off folder.
- Verified: with the default layout the generated Frame_A.xml / Frame_C.xml are byte-identical to 2acc7b5.

## 1.1.1 — the game's own trade does the work (2026-12-24, chat/bank-hooks, untested in game)
Replaces sections 2, 3, 6 and 7 above and the stock search of 1.1. The stock menu still stays open and hidden; B.A.N.K. no longer copies its rules.
| What | Before | Now |
|---|---|---|
| Stock | Srcs / StockRef / FacSell looked through containers and the cell | BANK:Stock / BANK:Row: the menu's two lists, hidden rows left out |
| Price | formula in Pack.gek + FORESKIN:BarterDiscount / BuyPerk | the engine's price of that row (0x0072ED00) |
| Deal | Move / Loose moved item by item, caps by script | BANK:Deal: picks filled in, the engine's deal, all or nothing |
| Both ways | one side a deal, a tab switch emptied it | *BkDSd holds each row's side; total = floor(sold - bought) in BANK/_dt |
| Esc | pause menu | one step back, then LEAVE (EscCloses=1) |
| SEARCH | keys polled every frame | BANK:Type: the game's input queue, in order |
| Refresh | only after a deal of its own | BANK:Frame: _new 1 when the game built its lists again |

Order of a deal: BANK:Deal op 0, op 1 per row, op 2 (does it, _dok 1 or the reason 2 - 6), op 3 until _rc is 0 (parts of shelf piles).
