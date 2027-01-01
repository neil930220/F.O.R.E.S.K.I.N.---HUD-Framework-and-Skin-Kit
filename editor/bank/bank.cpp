// BANK.dll - the plugin of the B.A.N.K. add-on (EFT-style trade screen for F.O.R.E.S.K.I.N.): what the game's own trade menu
// knows and does, for the scripts. Ships in the add-on (NVSE\plugins\BANK.dll), separate from FORESKIN.dll. B.A.N.K. keeps
// the game's BarterMenu open and hidden behind its own screen, so everything here is that menu's: its two lists, its
// prices, its deal. No commands: xNVSE events that the scripts dispatch (DispatchEventAlt), with their input and output in
// traits of the tile BarterMenu/BANK (float traits, so a form id goes in two parts). Own log: BANK_dll.log in the game folder.
// 0.6 (B.A.N.K. 1.1.1) - before, the scripts gathered the stock and moved the goods and caps themselves:
//
//   BANK:Open    a trade begins (Make.gek). Makes the traits, puts the two hooks in (once per game start), starts afresh. Out:
//                _bk 1, _disc _bm _sm discount and price multipliers, _pc _tc the caps of player and trader.
//   BANK:Frame   every frame (Tick.gek). Out: _fr 1 = there is news, then _esc 1 Esc was pressed, _new 1 the game's lists
//                have changed, _tyn keys typed, _tye 1 Enter, _tq the text.
//   BANK:Type    the SEARCH box: _to 1 = typing starts with the text _tq, 0 = ends.
//   BANK:Stock   the goods of side _ss (1 trader, 2 player), filter _sf, search _sq. Out: _sn rows, _h0 - _h5 on the
//                side's grid (T / S) = which filters have something, _pc _tc.
//   BANK:Row     row _ri of that. Out: _rm _ro the form's mod index and object id (BuildRef), _rc count, _rv value, _rp price,
//                _rf its weapon mods (flags 1 2 4, 0.7).
//   BANK:Source  where does a thing of the trader's lie? In: _fh _fl the form id, high / low 16 bits, _rv value, _sf mods. Out: _rm _ro
//                the ref (a container, the trader, the thing itself on a shelf), 0 0 unknown.
//   BANK:Deal    _dop 0 a new deal, 1 a row (_ss side, _fh _fl form, _rv value, _rc count, _rf weapon mods 0.7.1), 2 do it (_dt the total in whole
//                caps, more than 0 the trader pays). Out: _dok 1 done, 2 the player has not enough caps, 3 the trader has
//                not, 4 a row is not there any more, 5 another plugin refused it, 6 the menu is not ready; _pc _tc.
//                Then _dop 3 until _rc is 0: part of a pile on a shelf was bought, which the game cannot do - the script gives
//                the player _rc of ref _rm _ro and leaves _lc there.
//
// Two places in the game are changed, both when the first trade opens:
//   0x0070E686  the call that asks "may Esc open the pause menu now?" - while B.A.N.K. is shown Esc goes to its scripts
//               (EscCloses=0 in bank.ini: not). Whatever was there before (Stewie's Tweaks) is asked first.
//   0x00A23820  the game's next key press or release - while the SEARCH box has the focus its letters are taken out here.
// The addresses and layouts below were read in the machine code (docs/NOTES.md, "B.A.N.K. 1.1.1"). FNV 1.4.0.525 only.
#include <windows.h>
#include <algorithm>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <string>
#include <vector>
#include "../src/nvse_min.h"
#include "letters.h"
#include "trade.h"
#include "typed.h"

#define BANK_DLL_VERSION "0.7.1"

static FILE *g_log = nullptr;
static bool g_escCloses = true;	// EscCloses in the same file
static bool g_debug = false;	// Debug=1 in Config/FORESKIN/Addons/BANK/bank.ini: a line per answer, else load + errors only
static void Log(const char *fmt, ...)
{
	if (!g_log) return;
	SYSTEMTIME t;
	GetLocalTime(&t);
	fprintf(g_log, "[%02d:%02d:%02d.%03d] ", t.wHour, t.wMinute, t.wSecond, t.wMilliseconds);
	va_list a;
	va_start(a, fmt);
	vfprintf(g_log, fmt, a);
	va_end(a);
	fputc('\n', g_log);
	fflush(g_log);
}

// ---------------------------------------------------------------- tiles (the same engine calls as FORESKIN.dll)
//   0x00A00940 Tile_AddUserTrait(name, -1) cdecl -> trait id;  0x00A012D0 Tile::Set(id, float, bool) thiscall;
//   0x00A00E90 Tile::FindTraitValue(id) (Value +8 = float);  0x00A03DA0 Tile::GetChildByName(name) thiscall;
//   0x011D8FA4 BarterMenu * (InitInventoryMenu 0x0072D250), Menu +4 = its tile.
typedef int (__cdecl *AddTraitFn)(const char *, int);
typedef void (__thiscall *SetFltFn)(void *, int, float, bool);
typedef void *(__thiscall *FindValFn)(void *, int);
typedef void *(__thiscall *ChildFn)(void *, const char *);

static int TraitId(const char *n) { return ((AddTraitFn)0x00A00940)(n, -1); }
static void *Child(void *t, const char *n) { return t ? ((ChildFn)0x00A03DA0)(t, n) : nullptr; }
static float GetF(void *t, const char *n, float fb)
{
	if (!t) return fb;
	int id = TraitId(n);
	if (id < 10000) return fb;
	void *v = ((FindValFn)0x00A00E90)(t, id);
	return v ? *(float *)((uint8_t *)v + 8) : fb;
}
static void SetF(void *t, const char *n, float v)
{
	if (!t) return;
	int id = TraitId(n);
	if (id >= 10000) ((SetFltFn)0x00A012D0)(t, id, v, false);
}
//   0x00A01350 Tile::Set(id, const char *, bool) thiscall (copies the string); Value +0xC = its string.
typedef void (__thiscall *SetStrFn)(void *, int, const char *, bool);
static void SetS(void *t, const char *n, const char *v)
{
	int id = TraitId(n);
	if (t && id >= 10000) ((SetStrFn)0x00A01350)(t, id, v, false);
}
static std::string GetS(void *t, const char *n)
{
	int id = TraitId(n);
	uint8_t *v = (t && id >= 10000) ? (uint8_t *)((FindValFn)0x00A00E90)(t, id) : nullptr;
	const char *s = v ? *(const char **)(v + 0xC) : nullptr;
	return s ? s : "";
}

static uint8_t *Menu() { return *(uint8_t **)0x011D8FA4; }
static void *BankTile()
{
	uint8_t *bm = Menu();
	return bm ? Child(*(void **)(bm + 4), "BANK") : nullptr;
}


// ---------------------------------------------------------------- the trade menu
//   BarterMenu: +0x24 1 = fully open, +0x80 the trader (ref), +0x84 the deal's total (float, more than 0 the trader pays),
//   +0x88 discount (int), +0x8C / +0x90 caps of player / trader, +0x94 / +0x98 price multipliers buy / sell,
//   +0x9C / +0xA0 filters of the player's / trader's list (0 all), +0xA8 / +0xD8 those lists,
//   +0x10C / +0x114 what is picked to buy / to sell.
//   A list: +4 its first node {item, next}. Item: +0 its row (tile), +4 its record, +8 1 = hidden by the filter (the trader
//   does not deal in such things: Stewie's Tweaks, ITR and JohnnyGuitar filters too).
//   A record: +0 list {stack data, next} or 0, +4 count, +8 form. TESForm: +4 form type, +0xC form id.
//   A trader's stack data name the ref it comes from (a thing on a shelf: itself, TESObjectREFR +0x20 its form). His plain
//   things of one kind are one row, whose record lists the stack data of every place they lie in.
struct Node { void *item; Node *next; };
struct Item { void *tile; uint8_t *rec; uint8_t hidden; };
struct Raw { uint8_t *rec; std::vector<void *> extras; };	// the menu's own, good only until it builds its lists again

template <class T> static T &At(void *p, int off) { return *(T *)((uint8_t *)p + off); }
typedef uint8_t *(__thiscall *OriginFn)(void *);		// 0x00418630 stack data -> the ref it comes from
typedef short (__thiscall *CountFn)(void *);				// 0x00418770 stack data -> how many (1 if it does not say). A SHORT: the
														// upper half of eax is rubbish (as int: less than 0 above 2 GB)
typedef bool (__thiscall *PlainFn)(void *, bool);		// 0x0041D120 stack data -> nothing in it that makes a row of its own
typedef const char *(__cdecl *NameFn)(void *);			// 0x00482720 form -> its name, "" for none

static std::vector<Row> g_rows;		// both lists as they were read last
static std::vector<Raw> g_raw;		// the same rows in the menu
static bool g_have = false;			// g_rows is this trade's
static uint32_t g_sign = 0;			// what the lists looked like then
static bool g_listEvent = false;	// ITR:OnMenuListRefresh came
static std::vector<Cell> g_cells;	// the last BANK:Stock
static std::vector<Line> g_deal;
struct Rest { uint32_t ref; int bought, left; };
static std::vector<Rest> g_rest;	// what is left of piles on shelves (BANK:Deal, _dop 3)

// a number over both lists' rows: another one = the game has built them again
static uint32_t Sign(uint8_t *bm)
{
	uint32_t h = 2166136261u;
	auto add = [&](uint32_t v) { h = (h ^ v) * 16777619u; };
	for (int off : { 0xA8, 0xD8 })
		for (Node *n = &At<Node>(bm, off + 4); n && n->item; n = n->next)
		{
			Item *it = (Item *)n->item;
			add((uint32_t)it->tile);
			add((uint32_t)it->rec);
			add(it->hidden);
			if (it->rec) add(At<int>(it->rec, 4));
		}
	return h;
}

typedef float (__cdecl *PriceFn)(void *, void *);		// 0x0072ED00 the price the engine takes (tile: which side)
typedef float (__fastcall *ValueFn)(void *);			// 0x004BD400 the value with condition and mods, less than 0 a quest item
typedef bool (__thiscall *WornFn)(void *, bool);		// 0x004BDDD0 worn / held (true: the left one of two)
typedef void (__thiscall *RebuildFn)(void *, void *);	// 0x0072DC30 both lists anew
// The weapon mods on a thing: ExtraWeaponModFlags (type 0x8D, its byte at +0xC) of its extra list. BaseExtraList: +4 the
// first block; a block: +4 its type (byte), +8 the next. Read only; no list, no mods (O.V.U.M.'s bench.h BnModFlags).
static int ModFlags(uint8_t *xl)
{
	if (!xl) return 0;
	int n = 0;
	for (uint8_t *b = At<uint8_t *>(xl, 4); b && n < 256; b = At<uint8_t *>(b, 8), n++)
		if (b[4] == 0x8D) return b[0xC] & 7;
	return 0;
}
static void ReadRows(uint8_t *bm, std::vector<Row> &rows, std::vector<Raw> &raw)
{
	rows.clear();
	raw.clear();
	for (int side = 1; side <= 2; side++)
		for (Node *n = &At<Node>(bm, (side == 1 ? 0xD8 : 0xA8) + 4); n && n->item; n = n->next)
		{
			Item *it = (Item *)n->item;
			uint8_t *rec = it->rec, *form = rec ? At<uint8_t *>(rec, 8) : nullptr;
			if (!it->tile || !form || it->hidden || At<int>(rec, 4) < 1) continue;
			// (what you wear or hold is not for sale here)
			if (side == 2 && (((WornFn)0x004BDDD0)(rec, false) || ((WornFn)0x004BDDD0)(rec, true))) continue;
			Row r;
			r.value = ((ValueFn)0x004BD400)(rec);
			if (r.value < 0) continue;
			r.price = ((PriceFn)0x0072ED00)(it->tile, rec);
			if (r.price < 0) continue;
			r.side = side;
			r.form = At<uint32_t>(form, 0xC);
			r.type = form[4];
			r.count = At<int>(rec, 4);
			r.name = ((NameFn)0x00482720)(form);
			Raw w;
			w.rec = rec;
			for (Node *x = At<Node *>(rec, 0); x && x->item; x = x->next)
			{
				w.extras.push_back(x->item);
				if (w.extras.size() == 1) { r.plain = ((PlainFn)0x0041D120)(x->item, false); r.mods = ModFlags((uint8_t *)x->item); }
				uint8_t *from = side == 1 ? ((OriginFn)0x00418630)(x->item) : nullptr;
				if (side == 1)
					r.stacks.push_back({ from ? ((CountFn)0x00418770)(x->item) : 0, from && At<uint8_t *>(from, 0x20) == form,
						from ? At<uint32_t>(from, 0xC) : 0, ModFlags((uint8_t *)x->item) });
			}
			rows.push_back(r);
			raw.push_back(w);
		}
}
static bool Same(const std::vector<Row> &a, const std::vector<Row> &b)
{
	if (a.size() != b.size()) return false;
	for (size_t i = 0; i < a.size(); i++)
		if (a[i].side != b[i].side || a[i].form != b[i].form || a[i].count != b[i].count || a[i].value != b[i].value
			|| a[i].price != b[i].price || a[i].mods != b[i].mods)
			return false;
	return true;
}
static void Read(uint8_t *bm)
{
	// a filter left on hides rows: off, and the lists anew
	if (At<int>(bm, 0x9C) || At<int>(bm, 0xA0))
	{
		At<int>(bm, 0x9C) = At<int>(bm, 0xA0) = 0;
		((RebuildFn)0x0072DC30)(bm, nullptr);
	}
	ReadRows(bm, g_rows, g_raw);
	g_sign = Sign(bm);
	g_have = true;
	g_listEvent = false;
	if (g_debug) Log("lists read: %u rows", (unsigned)g_rows.size());
}
static void SetCaps(void *bank, uint8_t *bm)
{
	SetF(bank, "_pc", (float)At<int>(bm, 0x8C));
	SetF(bank, "_tc", (float)At<int>(bm, 0x90));
}

// ---------------------------------------------------------------- Esc and the keys
static bool g_shown = false;		// B.A.N.K. is up (BANK:Open)
static DWORD g_beat = 0;			// the last BANK:Frame: without it nothing is taken from the game
static DWORD g_thread = 0;
static bool g_esc = false;
static bool g_typing = false;
static Typed g_typed;
static Letters g_letters;

// B.A.N.K. is what the player looks at: up, its script running, nothing on top (0x00702450 is this menu the top one?)
static bool Alive()
{
	return g_shown && GetCurrentThreadId() == g_thread && GetTickCount() - g_beat < 500 && Menu()
		&& ((bool (__cdecl *)(uint32_t))0x00702450)(1053);
}

typedef bool (__cdecl *EscFn)();
static EscFn g_escOld = nullptr;
static bool __cdecl EscHook()
{
	if (g_escOld()) return true;
	if (!g_escCloses || !Alive()) return false;
	g_esc = true;
	return true;
}

// true: the SEARCH box takes this key press
static bool TakeKey(int scan)
{
	if (scan == 28 || scan == 156) { g_typed.enter = true; return true; }
	if (scan == 14) { g_typed.BackDown(GetTickCount()); return true; }
	int c = Typed::Pad(scan);
	if (!c && scan < 0x59)
	{
		HKL kl = GetKeyboardLayout(0);
		c = g_letters.Key(scan, (GetAsyncKeyState(VK_SHIFT) & 0x8000) != 0, (GetAsyncKeyState(VK_RMENU) & 0x8000) != 0, kl);
	}
	if (!c) return false;
	g_typed.Letter(c);
	return true;
}

// 0 nothing, 1 pressed, 2 released. The game deals with one press a frame and asks again after a release: a press taken out
// here is skipped, the releases all go through (Shift, Ctrl and Alt live on them).
typedef int (__thiscall *NextKeyFn)(void *, int *);
static NextKeyFn g_nextOld = nullptr;
static int __fastcall NextKeyHook(void *input, void *, int *scan)
{
	for (;;)
	{
		int r = g_nextOld(input, scan);
		if (r != 1 || !g_typing || !Alive() || !TakeKey(*scan)) return r;
	}
}

static bool Write(uint32_t at, const void *bytes, size_t n)
{
	DWORD old;
	if (!VirtualProtect((void *)at, n, PAGE_EXECUTE_READWRITE, &old)) return false;
	memcpy((void *)at, bytes, n);
	VirtualProtect((void *)at, n, old, &old);
	FlushInstructionCache(GetCurrentProcess(), (void *)at, n);
	return true;
}
static bool Jump(uint32_t at, uint8_t op, const void *to)
{
	uint8_t b[5] = { op };
	uint32_t rel = (uint32_t)to - (at + 5);
	memcpy(b + 1, &rel, 4);
	return Write(at, b, 5);
}
static uint32_t Target(uint32_t at) { return at + 5 + *(uint32_t *)(at + 1); }

static void Hooks()
{
	static bool done = false;
	if (done) return;
	done = true;
	const uint32_t esc = 0x0070E686, key = 0x00A23820;
	if (*(uint8_t *)esc == 0xE8)
	{
		g_escOld = (EscFn)Target(esc);
		if (!Jump(esc, 0xE8, (void *)EscHook)) g_escOld = nullptr;
	}
	Log("Esc: %s (before: %08X)", g_escOld ? "ready" : "NOT taken over - Esc opens the pause menu", (uint32_t)g_escOld);
	static const uint8_t clean[6] = { 0x55, 0x8B, 0xEC, 0x83, 0xEC, 0x20 };
	const uint8_t *k = (const uint8_t *)key;
	if (*k == 0xE9) g_nextOld = (NextKeyFn)Target(key);		// another plugin is there: it comes after this one
	else if (!memcmp(k, clean, 6))
	{
		uint8_t *t = (uint8_t *)VirtualAlloc(nullptr, 32, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
		if (t)
		{
			memcpy(t, clean, 6);
			Jump((uint32_t)t + 6, 0xE9, (void *)(key + 6));
			g_nextOld = (NextKeyFn)t;
		}
	}
	if (g_nextOld && !Jump(key, 0xE9, (void *)NextKeyHook)) g_nextOld = nullptr;
	Log("typing: %s", g_nextOld ? "ready" : "NOT taken over (another plugin changed 0x00A23820) - the SEARCH boxes stay empty");
}

// ---------------------------------------------------------------- events
static NVSEEventManagerInterface *g_events = nullptr;

// ITR-NVSE: the game has built a menu's list again (params[0] the menu's id)
static void ListRefreshed(void *, void *params)
{
	if (*(int *)params == 1053) g_listEvent = true;
}

static void OpenEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) { Log("Open - BarterMenu/BANK not there"); return; }
	// a script's SetUIFloat does not make a trait that the tile does not have
	for (const char *n : { "_fr", "_esc", "_new", "_tyn", "_tye", "_to", "_ss", "_sf", "_sn", "_ri", "_rm", "_ro", "_rc", "_rv",
		"_rp", "_rf", "_sf", "_fh", "_fl", "_dop", "_dt", "_dok", "_lc" })
		SetF(bank, n, 0);
	SetS(bank, "_tq", " ");
	SetS(bank, "_sq", " ");
	uint8_t *bm = Menu();
	SetF(bank, "_disc", (float)At<int>(bm, 0x88));
	SetF(bank, "_bm", At<float>(bm, 0x94));
	SetF(bank, "_sm", At<float>(bm, 0x98));
	Hooks();
	// (set for every trade: loading a save takes the handler away again; twice is refused)
	bool itr = GetModuleHandleA("itr-nvse.dll") != nullptr;
	if (itr) g_events->SetNativeEventHandler("ITR:OnMenuListRefresh", ListRefreshed);
	g_have = g_esc = g_typing = false;
	g_cells.clear();
	g_deal.clear();
	g_rest.clear();
	g_thread = GetCurrentThreadId();
	g_beat = GetTickCount();
	g_shown = true;
	SetCaps(bank, bm);
	SetF(bank, "_bk", 1);
	if (g_debug)
		Log("Open - discount %d, buy x%.4f, sell x%.4f, caps %d / %d, ITR %d", At<int>(bm, 0x88), At<float>(bm, 0x94),
			At<float>(bm, 0x98), At<int>(bm, 0x8C), At<int>(bm, 0x90), itr ? 1 : 0);
}

static void FrameEvent(void *, void *)
{
	uint8_t *bm = Menu();
	void *bank = BankTile();
	if (!bank || !g_shown) return;
	DWORD now = GetTickCount();
	g_beat = now;
	bool fresh = false;
	if (g_have && (g_listEvent || Sign(bm) != g_sign))
	{
		std::vector<Row> before = g_rows;
		Read(bm);
		fresh = !Same(before, g_rows);
		if (g_debug) Log("the game built its lists again: %s", fresh ? "other goods" : "the same goods");
	}
	if (g_typing)
	{
		if (g_typed.back && !(GetAsyncKeyState(VK_BACK) & 0x8000)) g_typed.back = false;
		g_typed.Tick(now);
	}
	if (!fresh && !g_esc && !g_typed.keys && !g_typed.enter) return;
	SetF(bank, "_fr", 1);
	SetF(bank, "_new", fresh ? 1 : 0);
	SetF(bank, "_esc", g_esc ? 1 : 0);
	SetF(bank, "_tyn", (float)g_typed.keys);
	SetF(bank, "_tye", g_typed.enter ? 1 : 0);
	if (g_typed.keys) SetS(bank, "_tq", g_typed.Shown().c_str());
	if (fresh) SetCaps(bank, bm);
	g_esc = g_typed.enter = false;
	g_typed.keys = 0;
}

static void TypeEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) return;
	g_typing = GetF(bank, "_to", 0) == 1;
	g_typed.Start(g_typing ? GetS(bank, "_tq") : "");
}

static void StockEvent(void *, void *)
{
	uint8_t *bm = Menu();
	void *bank = BankTile();
	if (!bank) return;
	int side = (int)GetF(bank, "_ss", 1), filter = (int)GetF(bank, "_sf", 0);
	std::string q = GetS(bank, "_sq");
	if (q == " ") q.clear();
	if (!g_have || Sign(bm) != g_sign) Read(bm);
	bool has[6];
	g_cells = Cells(g_rows, side, filter, [&](const std::string &n) { return g_letters.Has(n, q); }, has);
	void *grid = Child(bank, side == 1 ? "T" : "S");
	for (int i = 0; i < 6; i++)
	{
		char n[4] = { '_', 'h', (char)('0' + i), 0 };
		SetF(grid, n, has[i] ? 1 : 0);
	}
	SetCaps(bank, bm);
	SetF(bank, "_sn", (float)g_cells.size());
}

static void SetRef(void *bank, uint32_t id)
{
	SetF(bank, "_rm", (float)(id >> 24));
	SetF(bank, "_ro", (float)(id & 0xFFFFFF));
}
static uint32_t FormIn(void *bank) { return ((uint32_t)GetF(bank, "_fh", 0) << 16) | ((uint32_t)GetF(bank, "_fl", 0) & 0xFFFF); }

static void RowEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) return;
	size_t i = (size_t)GetF(bank, "_ri", 0);
	if (i >= g_cells.size()) { SetRef(bank, 0); return; }
	const Cell &c = g_cells[i];
	SetRef(bank, c.form);
	SetF(bank, "_rc", (float)c.count);
	SetF(bank, "_rv", c.value);
	SetF(bank, "_rp", c.price);
	SetF(bank, "_rf", (float)c.mods);
}

static void SourceEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) return;
	uint32_t form = FormIn(bank), src = 0;
	float v = GetF(bank, "_rv", 0);
	int mods = (int)GetF(bank, "_sf", 0);	// (0.7.1: the copy with these weapon mods; none has them: the first, as before)
	bool found = false;
	for (const Row &r : g_rows)
		if (r.side == 1 && r.form == form && SameValue(r.value, v) && !r.stacks.empty())
		{
			if (!found) src = r.stacks[0].source;
			found = true;
			for (const Stack &s : r.stacks)
				if (s.mods == mods) { src = s.source; return SetRef(bank, src); }
		}
	SetRef(bank, src);
}

// ---------------------------------------------------------------- the deal
//   0x0072D770 BarterMenu's click, id 13 = accept: CompleteBarterTransaction 0x0072FD10 (goods, caps, OnSell, statistics,
//   sound), then both lists anew. It asks nothing, so whether both can pay is asked here.
//   0x00401000 the game's memory, 0x004BC550 makes a record in it, 0x005AE3D0 / 0x00905820 put a thing at the head / end of a
//   list, 0x00470470 empties a list, 0x004459E0 deletes a record.
//   [0x011C3F2C] +0x628 the trader's goods put together (InventoryChanges); 0x004BFBA0 its record of a form.
static void AddPick(uint8_t *bm, int list, uint8_t *form, int count, void *extra)
{
	void *rec = ((void *(__cdecl *)(uint32_t))0x00401000)(0xC);
	rec = ((void *(__thiscall *)(void *, void *, int))0x004BC550)(rec, form, count);
	if (extra) ((void (__thiscall *)(void *, void **))0x005AE3D0)(At<void *>(rec, 0), &extra);
	((void (__thiscall *)(void *, void **))0x00905820)((uint8_t *)bm + list, &rec);
}
static bool NoPicks(uint8_t *bm) { return !At<void *>(bm, 0x10C) && !At<void *>(bm, 0x114); }
static void DropPicks(uint8_t *bm)
{
	for (int list : { 0x10C, 0x114 })
	{
		for (Node *n = &At<Node>(bm, list); n && n->item; n = n->next)
			((void (__thiscall *)(void *, int))0x004459E0)(n->item, 1);
		((void (__thiscall *)(void *))0x00470470)((uint8_t *)bm + list);
	}
	At<float>(bm, 0x84) = 0;
}

// the wanted piles of a form to the front of the trader's goods, in the order they are to be taken
static bool Order(uint8_t *form, const std::vector<void *> &want)
{
	uint8_t *goods = At<uint8_t *>(*(uint8_t **)0x011C3F2C, 0x628);
	void *rec = goods ? ((void *(__thiscall *)(void *, void *, int, int))0x004BFBA0)(goods, form, 1, 0) : nullptr;
	if (!rec) return false;
	std::vector<Node *> nodes;
	std::vector<void *> rest;
	for (Node *n = At<Node *>(rec, 0); n && n->item; n = n->next)
	{
		nodes.push_back(n);
		if (std::find(want.begin(), want.end(), n->item) == want.end()) rest.push_back(n->item);
	}
	if (rest.size() + want.size() != nodes.size()) return false;	// one of them is not there
	for (size_t i = 0; i < nodes.size(); i++) nodes[i]->item = i < want.size() ? want[i] : rest[i - want.size()];
	return true;
}

// one turn of the game's deal; the answer as _dok
static int DealTurn(uint8_t *bm, const Turn &t, int total)
{
	struct Buy { uint8_t *form; int count; std::vector<void *> piles; };
	std::vector<Buy> buys;
	for (const Take &k : t.takes)
	{
		uint8_t *form = At<uint8_t *>(g_raw[k.row].rec, 8);
		auto b = std::find_if(buys.begin(), buys.end(), [&](const Buy &x) { return x.form == form; });
		if (b == buys.end()) b = buys.insert(b, { form, 0, {} });
		b->count += k.count;
		b->piles.push_back(g_raw[k.row].extras[k.stack]);
	}
	for (const Buy &b : buys)
		if (!Order(b.form, b.piles)) return 4;
	for (const Buy &b : buys) AddPick(bm, 0x10C, b.form, b.count, b.piles[0]);
	for (const Sell &s : t.sells)
	{
		const Raw &w = g_raw[s.row];
		AddPick(bm, 0x114, At<uint8_t *>(w.rec, 8), s.count, w.extras.empty() ? nullptr : w.extras[0]);
	}
	At<float>(bm, 0x84) = (float)total;
	((void (__thiscall *)(void *, int, void *))0x0072D770)(bm, 13, nullptr);
	g_have = false;		// (every row, record and pile of before is gone)
	if (NoPicks(bm)) return 1;
	DropPicks(bm);
	return 5;
}

static int DoDeal(uint8_t *bm, int total)
{
	if (At<int>(bm, 0x24) != 1) return 6;
	if (!NoPicks(bm)) DropPicks(bm);
	Read(bm);
	Turn t;
	if (g_deal.empty() || !Plan(g_rows, g_deal, t)) return 4;
	int no = Pays(total, At<int>(bm, 0x8C), At<int>(bm, 0x90));
	if (no) return no;
	int r = DealTurn(bm, t, total);
	if (r != 1) return r;
	for (int turn = 1; ; turn++)
	{
		for (const Take &k : t.splits)
		{
			// (g_rows is still what the turn was planned with)
			const Stack &s = g_rows[k.row].stacks[k.stack];
			g_rest.push_back({ s.source, k.count, s.count - k.count });
		}
		if (t.later.empty()) return 1;
		Read(bm);
		if (turn > 40 || !Plan(g_rows, t.later, t) || DealTurn(bm, t, 0) != 1)
		{
			Log("Deal - PAID, but turn %d of the goods failed (%u lines)", turn + 1, (unsigned)t.later.size());
			return 1;
		}
	}
}

static void DealEvent(void *, void *)
{
	uint8_t *bm = Menu();
	void *bank = BankTile();
	if (!bank) return;
	int op = (int)GetF(bank, "_dop", 0);
	if (op == 0)
	{
		g_deal.clear();
		g_rest.clear();
	}
	else if (op == 1)
		g_deal.push_back({ (int)GetF(bank, "_ss", 1), FormIn(bank), GetF(bank, "_rv", 0), (int)GetF(bank, "_rc", 0), (int)GetF(bank, "_rf", 0) });
	else if (op == 2)
	{
		int total = (int)GetF(bank, "_dt", 0), pc = At<int>(bm, 0x8C), tc = At<int>(bm, 0x90);
		int ok = DoDeal(bm, total);
		Log("Deal - %u lines, total %d: %s (%d); caps %d / %d -> %d / %d", (unsigned)g_deal.size(), total, ok == 1 ? "done" : "refused",
			ok, pc, tc, At<int>(bm, 0x8C), At<int>(bm, 0x90));
		SetCaps(bank, bm);
		SetF(bank, "_dok", (float)ok);
	}
	else if (op == 3)
	{
		static bool some = false;
		SetF(bank, "_rc", 0);
		if (!g_rest.empty())
		{
			Rest r = g_rest.back();
			g_rest.pop_back();
			some = true;
			SetRef(bank, r.ref);
			SetF(bank, "_rc", (float)r.bought);
			SetF(bank, "_lc", (float)r.left);
			Log("Deal - %d of the pile %08X on a shelf, %d stay there", r.bought, r.ref, r.left);
		}
		else if (some)
		{
			some = false;
			((RebuildFn)0x0072DC30)(bm, nullptr);	// the lists still have the whole pile
			g_have = false;
		}
	}
}

// ---------------------------------------------------------------- plugin
extern "C" __declspec(dllexport) bool NVSEPlugin_Query(const NVSEInterface *nvse, PluginInfo *info)
{
	info->infoVersion = 1;
	info->name = "BANK";
	info->version = 3;		// (Boot.gek asks for 2: 0.6; 3 = 0.7, _rf)
	return !nvse->isEditor;
}

extern "C" __declspec(dllexport) bool NVSEPlugin_Load(NVSEInterface *nvse)
{
	if (nvse->isEditor) return false;
	const char *dir = nvse->GetRuntimeDirectory ? nvse->GetRuntimeDirectory() : nullptr;
	std::string root = dir ? dir : "";
	if (!root.empty() && root.back() != '\\' && root.back() != '/') root += '\\';
	g_log = fopen((root + "BANK_dll.log").c_str(), "w");
	std::string ini = root + "Data\\Config\\FORESKIN\\Addons\\BANK\\bank.ini";
	g_debug = GetPrivateProfileIntA("BANK", "Debug", 0, ini.c_str()) == 1;
	g_escCloses = GetPrivateProfileIntA("BANK", "EscCloses", 1, ini.c_str()) != 0;
	Log("BANK.dll %s, NVSE %08X, game %08X, debug %d", BANK_DLL_VERSION, nvse->nvseVersion, nvse->runtimeVersion, g_debug ? 1 : 0);
	if (nvse->runtimeVersion != 0x040020D0)
	{
		Log("not FNV 1.4.0.525 - no events, the game's own trade menu stays");
		return true;
	}
	auto *ev = (NVSEEventManagerInterface *)nvse->QueryInterface(kInterface_EventManager);
	if (!ev || !ev->RegisterEvent || !ev->SetNativeEventHandler)
	{
		Log("no xNVSE event interface - the game's own trade menu stays");
		return true;
	}
	g_events = ev;
	struct { const char *name; NVSEEventManagerInterface::NativeEventHandler fn; } evs[] = {
		{ "BANK:Open", OpenEvent }, { "BANK:Frame", FrameEvent }, { "BANK:Type", TypeEvent }, { "BANK:Stock", StockEvent },
		{ "BANK:Row", RowEvent }, { "BANK:Source", SourceEvent }, { "BANK:Deal", DealEvent } };
	for (auto &e : evs)
	{
		bool a = ev->RegisterEvent(e.name, 0, nullptr, kEventFlag_AllowScriptDispatch);
		bool b = a && ev->SetNativeEventHandler(e.name, e.fn);
		Log("event %s register %d, handler %d", e.name, a ? 1 : 0, b ? 1 : 0);
	}
	return true;
}
