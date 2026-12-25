// The real BANK.dll against a small stand-in for the game: the trade menu, the trader's goods, the deal, Esc and the key queue,
// put at the game's own addresses and written from what was read in its machine code (docs/NOTES.md, "B.A.N.K. 1.1.1").
// It shows that the plugin does what it is meant to with a game that behaves as read - not that the game behaves so.
// Windows or wine (editor/test/bank.sh).
#include <windows.h>
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <vector>
#include "../src/nvse_min.h"

static int bad = 0, checks = 0;
static void Is(const char *what, double a, double b)
{
	checks++;
	bool ok = a - b < 0.001 && b - a < 0.001;
	if (!ok) bad++;
	printf("%s  %s (%g, wanted %g)\n", ok ? "ok " : "BAD", what, a, b);
	fflush(stdout);
}

// ---- tiles
struct Value { uint32_t a, b; float num; const char *str; };
struct Tile { std::string name; std::map<int, Value> v; std::map<std::string, Tile *> kids; };
static std::map<std::string, int> g_ids;
static int __cdecl AddTrait(const char *n, int)
{
	auto i = g_ids.find(n);
	if (i == g_ids.end()) i = g_ids.insert({ n, 10000 + (int)g_ids.size() }).first;
	return i->second;
}
static void __fastcall SetFlt(Tile *t, void *, int id, float v, bool) { t->v[id].num = v; }
static void __fastcall SetStr(Tile *t, void *, int id, const char *s, bool) { t->v[id].str = strdup(s); }
static void *__fastcall FindVal(Tile *t, void *, int id) { auto i = t->v.find(id); return i == t->v.end() ? nullptr : &i->second; }
static void *__fastcall ChildOf(Tile *t, void *, const char *n) { auto i = t->kids.find(n); return i == t->kids.end() ? nullptr : i->second; }
static Tile g_menuTile, g_bank, g_T, g_S;
static float F(const char *n, Tile *t = &g_bank) { return t->v[AddTrait(n, -1)].num; }
static std::string S(const char *n) { const char *s = g_bank.v[AddTrait(n, -1)].str; return s ? s : ""; }
// as a script: a number goes only into a trait that is there
static void Set(const char *n, float v) { int id = AddTrait(n, -1); if (g_bank.v.count(id)) g_bank.v[id].num = v; }
static void SetText(const char *n, const char *v) { int id = AddTrait(n, -1); if (g_bank.v.count(id)) g_bank.v[id].str = strdup(v); }

// ---- goods
struct Form { void *vt; uint8_t type, p[7]; uint32_t id; const char *name; };
struct Ref { void *vt; uint8_t type, p[7]; uint32_t id; uint8_t q[0x10]; Form *base; };
static_assert(offsetof(Ref, base) == 0x20, "");
struct Extra { int count; Ref *source; float health; bool worn; bool Special() const { return health != 1 || worn; } };
struct Node { void *item; Node *next; };
struct Record { Node *extras; int count; Form *form; };
struct Item { Tile *tile; Record *rec; uint8_t hidden; };
struct Have { Form *form; Extra *extra; Ref *where; };	// where: container, trader, or the thing itself; null = the player's
static std::vector<Have> g_world;
static Ref *g_trader;
static uint8_t g_menu[0x200];
static uint32_t g_top = 1053;
static int g_playerCaps, g_traderCaps, g_refuse, g_rebuilds, g_dropped, g_deals, g_priceMult = 2;
static std::map<uint32_t, float> g_worth;

template <class T> static T &At(void *p, int off) { return *(T *)((uint8_t *)p + off); }
static void Add(Node **head, void *item)
{
	while (*head) head = &(*head)->next;
	*head = new Node{ item, nullptr };
}
static void AddInline(uint8_t *at, void *item)
{
	Node *n = (Node *)at;
	if (!n->item) { n->item = item; return; }
	while (n->next) n = n->next;
	n->next = new Node{ item, nullptr };
}
struct Goods { Node *entries; };
static Goods g_goods;
static uint8_t g_data[0x700];

// as the game's: a short in ax. With a stored count (2 or more) the upper half of eax is what is left of a pointer, and the
// game's heap may lie above 2 GB (read as an int that is less than 0: the 25mm Grenades nobody could buy, 2026-12-24)
static uint32_t g_half = 0x9A3B0000;
static uint32_t __fastcall CountOf(Extra *e) { return e->count > 1 ? g_half | (uint16_t)e->count : 1; }
static Ref *__fastcall OriginOf(Extra *e) { return e->source; }
static bool __fastcall IsPlain(Extra *e, void *, bool) { return !e->Special(); }
static const char *__cdecl NameOf(Form *f) { return f->name; }
static bool __fastcall Worn(Record *r, void *, bool left) { return !left && r->extras && ((Extra *)r->extras->item)->worn; }
static float __fastcall Worth(Record *r) { return g_worth[r->form->id] * (r->extras ? ((Extra *)r->extras->item)->health : 1); }
static bool InTrader(Tile *t)
{
	for (Node *n = &At<Node>(g_menu, 0xDC); n && n->item; n = n->next) if (((Item *)n->item)->tile == t) return true;
	return false;
}
static float __cdecl Price(Tile *t, Record *r) { return Worth(r) * (InTrader(t) ? g_priceMult : 0.5f); }
static bool Loose(const Have &h) { return h.where && h.where->base == h.form; }

static void AddRow(int side, Form *f, int count, const std::vector<Extra *> &x)
{
	Record *r = new Record{ nullptr, count, f };
	for (Extra *e : x) Add(&r->extras, e);
	AddInline(g_menu + (side == 1 ? 0xDC : 0xAC), new Item{ new Tile, r, (uint8_t)(f->type == 30) });	// (lights: this trader has no use for)
}
static void __fastcall Rebuild(void *, void *, void *)
{
	g_rebuilds++;
	memset(g_menu + 0xDC, 0, 8);
	memset(g_menu + 0xAC, 0, 8);
	g_goods.entries = nullptr;
	for (int side = 1; side <= 2; side++)
	{
		std::vector<Form *> forms;
		for (Have &h : g_world) if ((h.where != nullptr) == (side == 1) && std::find(forms.begin(), forms.end(), h.form) == forms.end()) forms.push_back(h.form);
		for (Form *f : forms)
		{
			Record *entry = new Record{ nullptr, 0, f };
			std::vector<Extra *> plain;
			int n = 0;
			for (Have &h : g_world)
			{
				if (h.form != f || (h.where != nullptr) != (side == 1)) continue;
				Extra *e = h.extra;
				if (side == 1)
				{
					if (!e->Special() || Loose(h)) e = new Extra(*e);	// a copy for the list; special ones in a container are the real thing
					e->source = h.where;
				}
				entry->count += e->count;
				Add(&entry->extras, e);
				if (e->Special()) AddRow(side, f, e->count, { e });
				else { plain.push_back(e); n += e->count; }
			}
			if (n) AddRow(side, f, n, side == 1 ? plain : std::vector<Extra *>());
			if (side == 1) Add(&g_goods.entries, entry);
		}
	}
	At<int>(g_menu, 0x8C) = g_playerCaps;
	At<int>(g_menu, 0x90) = g_traderCaps;
}
static Record *__fastcall FindEntry(Goods *g, void *, Form *f, int, int)
{
	for (Node *n = g->entries; n; n = n->next) if (((Record *)n->item)->form == f) return (Record *)n->item;
	return nullptr;
}
static void Give(Form *f, float health, int n) { g_world.push_back({ f, new Extra{ n, nullptr, health, false }, nullptr }); }
static int Has(Form *f, bool player, float health = -1)
{
	int n = 0;
	for (Have &h : g_world) if (h.form == f && (h.where == nullptr) == player && (health < 0 || h.extra->health == health)) n += h.extra->count;
	return n;
}
// TESDataHandler 0x0046F640 as read: by form only, pile after pile
static void Buy(Form *f, int left)
{
	Record *e = FindEntry(&g_goods, nullptr, f, 1, 0);
	for (Node *n = e ? e->extras : nullptr; n && left > 0; )
	{
		Extra *x = (Extra *)n->item;
		Node *at = n;
		n = n->next;
		Ref *src = x->source;
		if (!src) continue;
		int k = x->count < left ? x->count : left;
		bool whole = left >= x->count;
		for (size_t i = 0; i < g_world.size(); i++)
		{
			Have &h = g_world[i];
			if (h.form != f || h.where != src || h.extra->health != x->health || h.extra->count < k) continue;
			if (Loose(h))
			{
				if (h.extra->count > k) g_dropped += h.extra->count - k;	// the game loses the rest
				g_world.erase(g_world.begin() + i);
				(void)at;
			}
			else if (h.extra->count == k) g_world.erase(g_world.begin() + i);
			else h.extra->count -= k;
			break;
		}
		Give(f, x->health, k);
		if (whole) x->source = nullptr;
		left -= k;
	}
}
static void __fastcall Click(uint8_t *m, void *, int id, void *)
{
	if (id != 13) { printf("BAD  click %d\n", id); bad++; return; }
	Node *b = (Node *)(m + 0x10C), *s = (Node *)(m + 0x114);
	if (g_refuse && s->item) { Rebuild(m, nullptr, nullptr); return; }
	g_deals++;
	for (Node *n = b; n && n->item; n = n->next) Buy(((Record *)n->item)->form, ((Record *)n->item)->count);
	for (Node *n = s; n && n->item; n = n->next)
	{
		Record *r = (Record *)n->item;
		Extra *x = r->extras ? (Extra *)r->extras->item : nullptr;
		int left = r->count;
		for (size_t i = 0; i < g_world.size() && left > 0; i++)
		{
			Have &h = g_world[i];
			if (h.form != r->form || h.where || (x ? h.extra != x : h.extra->Special())) continue;
			int k = h.extra->count < left ? h.extra->count : left;
			g_world.push_back({ h.form, new Extra{ k, nullptr, h.extra->health, false }, g_trader });
			g_world[i].extra->count -= k;
			if (!g_world[i].extra->count) { g_world.erase(g_world.begin() + i); i--; }
			left -= k;
		}
	}
	float t = At<float>(m, 0x84);
	int amount = (int)floorf(t);
	int pay = amount > 0 ? (amount < g_traderCaps ? amount : g_traderCaps) : -(-amount < g_playerCaps ? -amount : g_playerCaps);
	g_playerCaps += pay;
	g_traderCaps -= pay;
	At<float>(m, 0x84) = 0;
	memset(m + 0x10C, 0, 0x10);
	Rebuild(m, nullptr, nullptr);
}
static void *__cdecl Alloc(uint32_t n) { return calloc(1, n); }
static void *__fastcall NewRecord(Record *r, void *, Form *f, int n) { r->form = f; r->count = n; r->extras = nullptr; return r; }
// (the record's list is made by its constructor: +0 points to a head; a head without a thing in it counts as empty)
static void __fastcall AddHead(void *list, void *, void **x) { ((Node *)list)->item = *x; }
static void *__fastcall NewRecordHead(Record *r, void *, Form *f, int n) { NewRecord(r, nullptr, f, n); r->extras = new Node{ nullptr, nullptr }; return r; }
static void __fastcall AddTail(uint8_t *list, void *, void **x) { AddInline(list, *x); }
static void __fastcall Empty(Node *n) { n->item = nullptr; n->next = nullptr; }
static int g_freed;
static void __fastcall Free(void *, void *, int) { g_freed++; }
static bool __cdecl IsTop(uint32_t id) { return g_top == id; }

// ---- Esc and keys
static bool g_stewie = false;
static bool __cdecl EscAsk() { return g_stewie; }
static std::vector<std::pair<int, int>> g_keys;
static int __fastcall NextKey(void *, void *, int *scan)
{
	if (g_keys.empty()) return 0;
	auto k = g_keys.front();
	g_keys.erase(g_keys.begin());
	*scan = k.second;
	return k.first;
}

static void Jmp(uint32_t at, const void *to, uint8_t op = 0xE9)
{
	*(uint8_t *)at = op;
	*(uint32_t *)(at + 1) = (uint32_t)to - at - 5;
}

// ---- xNVSE
static std::map<std::string, NVSEEventManagerInterface::NativeEventHandler> g_ev;
static bool RegisterEv(const char *n, uint8_t, uint8_t *, uint32_t) { g_ev[n] = nullptr; return true; }
static bool SetHandler(const char *n, NVSEEventManagerInterface::NativeEventHandler f) { g_ev[n] = f; return true; }
static NVSEEventManagerInterface g_em = { RegisterEv, nullptr, nullptr, SetHandler };
static void *Query(uint32_t id) { return id == kInterface_EventManager ? &g_em : nullptr; }
static const char *Dir() { return ".\\"; }
static void Send(const char *n) { if (g_ev[n]) g_ev[n](nullptr, nullptr); else { printf("BAD  no event %s\n", n); bad++; } }

static int Rows(int side, int filter = 0, const char *q = " ")
{
	Set("_ss", side); Set("_sf", filter); SetText("_sq", q); Set("_sn", 0);
	Send("BANK:Stock");
	return (int)F("_sn");
}
static uint32_t RowAt(int i) { Set("_ri", i); Send("BANK:Row"); return ((uint32_t)F("_rm") << 24) | (uint32_t)F("_ro"); }
static void NewDeal() { Set("_dop", 0); Send("BANK:Deal"); }
static void Want(int side, Form *f, float value, int n)
{
	Set("_dop", 1); Set("_ss", side); Set("_fh", (float)(f->id >> 16)); Set("_fl", (float)(f->id & 0xFFFF)); Set("_rv", value); Set("_rc", n);
	Send("BANK:Deal");
}
static int Do(int total) { Set("_dok", 0); Set("_dt", total); Set("_dop", 2); Send("BANK:Deal"); return (int)F("_dok"); }
static int Frame() { Set("_fr", 0); Send("BANK:Frame"); return (int)F("_fr"); }
typedef bool (__cdecl *Ask)();

int main(int args, char **)
{
	// the game's addresses, taken before Windows puts anything there: this program starts itself again for that
	void *const space = (void *)0x00400000;
	if (args < 2)
	{
		char me[MAX_PATH], line[MAX_PATH + 8];
		GetModuleFileNameA(nullptr, me, sizeof me);
		snprintf(line, sizeof line, "\"%s\" go", me);
		STARTUPINFOA si = { sizeof si };
		PROCESS_INFORMATION p = {};
		if (!CreateProcessA(me, line, nullptr, nullptr, TRUE, CREATE_SUSPENDED, nullptr, nullptr, &si, &p)) return 1;
		if (!VirtualAllocEx(p.hProcess, space, 0x00DE0000, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE))
			printf("BAD  the game's addresses are taken (%lu)\n", GetLastError());
		ResumeThread(p.hThread);
		WaitForSingleObject(p.hProcess, INFINITE);
		DWORD code = 1;
		GetExitCodeProcess(p.hProcess, &code);
		return (int)code;
	}
	Jmp(0x00A00940, (void *)AddTrait); Jmp(0x00A012D0, (void *)SetFlt); Jmp(0x00A01350, (void *)SetStr);
	Jmp(0x00A00E90, (void *)FindVal); Jmp(0x00A03DA0, (void *)ChildOf);
	Jmp(0x00418630, (void *)OriginOf); Jmp(0x00418770, (void *)CountOf); Jmp(0x0041D120, (void *)IsPlain); Jmp(0x00482720, (void *)NameOf);
	Jmp(0x004BDDD0, (void *)Worn); Jmp(0x004BD400, (void *)Worth); Jmp(0x0072ED00, (void *)Price); Jmp(0x0072DC30, (void *)Rebuild);
	Jmp(0x004BFBA0, (void *)FindEntry); Jmp(0x0072D770, (void *)Click); Jmp(0x00401000, (void *)Alloc); Jmp(0x004BC550, (void *)NewRecordHead);
	Jmp(0x005AE3D0, (void *)AddHead); Jmp(0x00905820, (void *)AddTail); Jmp(0x00470470, (void *)Empty); Jmp(0x004459E0, (void *)Free);
	Jmp(0x00702450, (void *)IsTop); Jmp(0x0070EDF0, (void *)EscAsk);
	Jmp(0x0070E686, (void *)0x0070EDF0, 0xE8); *(uint8_t *)0x0070E68B = 0xC3;	// call; ret
	static const uint8_t prolog[7] = { 0x55, 0x8B, 0xEC, 0x83, 0xEC, 0x20, 0xC9 };	// ... leave, then the stand-in
	memcpy((void *)0x00A23820, prolog, 7);
	Jmp(0x00A23827, (void *)NextKey);

	g_bank.kids = { { "T", &g_T }, { "S", &g_S } };
	g_menuTile.kids["BANK"] = &g_bank;
	*(uint8_t **)0x011D8FA4 = g_menu;
	*(uint8_t **)0x011C3F2C = g_data;
	At<Goods *>(g_data, 0x628) = &g_goods;
	At<Tile *>(g_menu, 4) = &g_menuTile;
	At<int>(g_menu, 0x24) = 1;
	At<int>(g_menu, 0x88) = 10;
	At<float>(g_menu, 0x94) = 2;
	At<float>(g_menu, 0x98) = 0.5f;
	g_playerCaps = 500;
	g_traderCaps = 300;

	Form pistol = { 0, 40, {}, 0x0000434F, "9mm Pistol" }, ammo = { 0, 41, {}, 0x08004A6B, "9mm Round" }, stim = { 0, 47, {}, 0x00015169, "Stimpak" },
		can = { 0, 31, {}, 0x000EA01F, "Tin Can" }, armor = { 0, 24, {}, 0xFF000812, "Leather Armor" }, lamp = { 0, 30, {}, 0x00012345, "Lamp" };
	g_worth = { { pistol.id, 100 }, { ammo.id, 1 }, { stim.id, 20 }, { can.id, 1 }, { armor.id, 60 }, { lamp.id, 5 } };
	Form chest = { 0, 27, {}, 0x99, "Chest" }, man = { 0, 42, {}, 0x98, "Chet" };
	Ref box = { 0, 0x3A, {}, 0x0A000111, {}, &chest }, trader = { 0, 0x3B, {}, 0x00104C0C, {}, &man }, shelf = { 0, 0x3A, {}, 0x00105555, {}, &ammo };
	g_trader = &trader;
	g_world = {
		{ &pistol, new Extra{ 2, nullptr, 0.9f, false }, &box }, { &pistol, new Extra{ 3, nullptr, 0.5f, false }, &box },
		{ &pistol, new Extra{ 2, nullptr, 0.9f, false }, &trader },
		{ &ammo, new Extra{ 24, nullptr, 1, false }, &shelf }, { &ammo, new Extra{ 100, nullptr, 1, false }, &box }, { &ammo, new Extra{ 50, nullptr, 1, false }, &trader },
		{ &stim, new Extra{ 5, nullptr, 1, false }, &box }, { &lamp, new Extra{ 1, nullptr, 1, false }, &box },
		{ &armor, new Extra{ 1, nullptr, 0.8f, true }, nullptr }, { &armor, new Extra{ 1, nullptr, 0.4f, false }, nullptr },
		{ &can, new Extra{ 7, nullptr, 1, false }, nullptr }, { &stim, new Extra{ 2, nullptr, 1, false }, nullptr } };
	Rebuild(g_menu, nullptr, nullptr);

	HMODULE dll = LoadLibraryA("BANK.dll");
	Is("BANK.dll loads", dll != nullptr, 1);
	if (!dll) return 1;
	PluginInfo pi = {};
	NVSEInterface nv = {};
	nv.runtimeVersion = 0x040020D0;
	nv.QueryInterface = Query;
	nv.GetRuntimeDirectory = Dir;
	Is("query", ((bool (*)(const NVSEInterface *, PluginInfo *))GetProcAddress(dll, "NVSEPlugin_Query"))(&nv, &pi), 1);
	Is("plugin version", pi.version, 2);
	Is("load", ((bool (*)(NVSEInterface *))GetProcAddress(dll, "NVSEPlugin_Load"))(&nv), 1);
	Ask esc = (Ask)0x0070E686;
	typedef int (__thiscall *Next)(void *, int *);
	Next next = (Next)0x00A23820;
	int k = 0;

	Send("BANK:Open");
	Is("open", F("_bk"), 1);
	Is("discount", F("_disc"), 10);
	Is("caps", F("_pc") * 1000 + F("_tc"), 500300);

	Is("trader rows", Rows(1), 4);
	Is("pistol in good shape, two places", RowAt(0) == pistol.id && F("_rc") == 4, 1);
	Is("its value", F("_rv"), 90);
	Is("its price", F("_rp"), 180);
	Is("all rounds together", RowAt(2) == ammo.id && F("_rc") == 174, 1);
	Is("trader's filters: weapons, ammo, aid", F("_h1", &g_T) * 100 + F("_h2", &g_T) * 10 + F("_h4", &g_T), 111);
	Is("no apparel", F("_h3", &g_T), 0);
	Is("ammo only", Rows(1, 2), 1);
	Is("search 9MM", Rows(1, 0, "9MM"), 3);
	Is("player rows without the worn armour", Rows(2), 3);
	Is("a form made in the game", RowAt(0) == armor.id, 1);
	Is("its price", F("_rp"), 12);

	Set("_fh", (float)(ammo.id >> 16)); Set("_fl", (float)(ammo.id & 0xFFFF)); Set("_rv", 1);
	Send("BANK:Source");
	Is("the rounds lie on the shelf first", (((uint32_t)F("_rm") << 24) | (uint32_t)F("_ro")) == shelf.id, 1);

	// buy a worn pistol (not the first of its form), sell the armour and three cans
	NewDeal(); Want(1, &pistol, 50, 1); Want(2, &armor, 24, 1); Want(2, &can, 1, 3);
	Is("deal both ways", Do(-87), 1);
	Is("the worn pistol came", Has(&pistol, true, 0.5f), 1);
	Is("no other", Has(&pistol, true), 1);
	Is("two of them are left", Has(&pistol, false, 0.5f), 2);
	Is("one armour gone, the worn one stays", Has(&armor, true), 1);
	Is("cans", Has(&can, true) * 10 + Has(&can, false), 43);
	Is("caps after", F("_pc") * 1000 + F("_tc"), 413387);
	Is("picks empty", At<int>(g_menu, 0x10C) | At<int>(g_menu, 0x114), 0);
	Is("the lists follow: my pistol", (Rows(2, 1), RowAt(0) == pistol.id), 1);

	// two values of one form, both in part: two turns, one payment
	g_deals = 0;
	NewDeal(); Want(1, &pistol, 90, 1); Want(1, &pistol, 50, 1);
	Is("two kinds in part", Do(-280), 1);
	Is("one good", Has(&pistol, true, 0.9f), 1);
	Is("two worn", Has(&pistol, true, 0.5f), 2);
	Is("caps once", F("_pc"), 133);
	Is("in two turns", g_deals, 2);

	// 60 rounds: the shelf whole, the rest out of the box
	NewDeal(); Want(1, &ammo, 1, 60);
	Is("60 rounds", Do(-120), 1);
	Is("got them", Has(&ammo, true), 60);
	Is("nothing lost", Has(&ammo, true) + Has(&ammo, false) + g_dropped, 174);
	Is("nothing thrown away", g_dropped, 0);

	// refusals: nothing moves
	int before = g_deals;
	NewDeal(); Want(1, &stim, 20, 5);
	Is("too dear", Do(-200), 2);
	NewDeal(); Want(2, &pistol, 90, 1);
	Is("the trader is short", Do(9999), 3);
	NewDeal(); Want(1, &stim, 20, 6);
	Is("not that many", Do(-1), 4);
	g_refuse = 1;
	NewDeal(); Want(2, &stim, 20, 1);
	Is("another plugin says no", Do(10), 5);
	Is("its picks are gone", At<int>(g_menu, 0x10C) | At<int>(g_menu, 0x114), 0);
	Is("the total too", At<float>(g_menu, 0x84), 0);
	Is("record given back", g_freed, 1);
	g_refuse = 0;
	At<int>(g_menu, 0x24) = 2;
	Is("closing", Do(10), 6);
	At<int>(g_menu, 0x24) = 1;
	Is("no deal happened", g_deals, before);

	// a shelf only: 5 of 24
	g_world.push_back({ &ammo, new Extra{ 24, nullptr, 1, false }, &shelf });
	for (size_t i = 0; i < g_world.size(); i++) if (g_world[i].form == &ammo && g_world[i].where && !Loose(g_world[i])) g_world.erase(g_world.begin() + i--);
	Rebuild(g_menu, nullptr, nullptr);
	NewDeal(); Want(1, &ammo, 1, 5);
	Is("5 off a shelf", Do(-10), 1);
	Set("_dop", 3); Send("BANK:Deal");
	Is("for the script", F("_rc") * 100 + F("_lc"), 519);
	Is("which one", (((uint32_t)F("_rm") << 24) | (uint32_t)F("_ro")) == shelf.id, 1);
	int rb = g_rebuilds;
	Send("BANK:Deal");
	Is("no more", F("_rc"), 0);
	Is("lists anew after it", g_rebuilds - rb, 1);
	Is("paid", g_playerCaps, 3);
	Is("nothing thrown away", g_dropped, 0);

	// Esc and typing
	Rows(1); Rows(2);
	Is("quiet frame", Frame(), 0);
	Is("Esc is ours", esc(), 1);
	Is("news", Frame(), 1);
	Is("Esc told", F("_esc"), 1);
	Is("told once", Frame(), 0);
	g_top = 1001;
	Is("a message box on top: the game's", esc(), 0);
	g_top = 1053;
	g_stewie = true;
	Is("the plugin before is asked first", esc(), 1);
	Is("and keeps it", Frame(), 0);
	g_stewie = false;

	g_keys = { { 1, 30 }, { 2, 30 } };
	Is("no search box: the key goes through", next(g_menu, &k) == 1 && k == 30, 1);
	next(g_menu, &k);
	SetText("_tq", " "); Set("_to", 1); Send("BANK:Type");
	g_keys = { { 1, 31 }, { 2, 31 }, { 1, 20 }, { 1, 23 }, { 2, 20 }, { 1, 50 }, { 1, 14 }, { 1, 50 }, { 1, 1 } };
	std::string seen;
	for (int r; (r = next(g_menu, &k)); ) seen += (r == 1 ? "d" : "u") + std::to_string(k) + " ";
	Is("only releases and Esc get to the game", seen == "u31 u20 d1 ", 1);
	Is("news", Frame(), 1);
	Is("typed in order", S("_tq") == "STIM", 1);
	Is("keys", F("_tyn"), 6);
	g_keys = { { 1, 28 } };
	next(g_menu, &k);
	Frame();
	Is("Enter", F("_tye"), 1);
	Set("_to", 0); Send("BANK:Type");
	g_keys = { { 1, 18 } };
	Is("typing ended", next(g_menu, &k) == 1 && k == 18, 1);

	// the game builds its lists by itself
	Rebuild(g_menu, nullptr, nullptr);
	Is("the same goods: no news", Frame(), 0);
	Give(&stim, 1, 1);
	Rebuild(g_menu, nullptr, nullptr);
	Is("other goods: news", Frame() == 1 && F("_new") == 1, 1);
	Is("once", Frame(), 0);

	Sleep(600);
	Is("the script stopped: Esc is the game's", esc(), 0);
	Frame();
	*(uint8_t **)0x011D8FA4 = nullptr;
	Is("menu gone: Esc is the game's", esc(), 0);
	Send("BANK:Frame"); Send("BANK:Stock"); Send("BANK:Deal"); Send("BANK:Open");
	Is("no menu, no crash", 1, 1);
	*(uint8_t **)0x011D8FA4 = g_menu;
	Send("BANK:Open");
	Is("a second trade: Esc", esc(), 1);
	Is("hooked once", Frame(), 1);
	printf("%d of %d checks fine\n", checks - bad, checks);
	fflush(stdout);
	return bad ? 1 : 0;
}
