// BANK.dll - the small helper plugin of the B.A.N.K. add-on (EFT-style trade screen for F.O.R.E.S.K.I.N.).
// Ships in the add-on (NVSE\plugins\BANK.dll), separate from FORESKIN.dll (like O.V.U.M.'s OVUM.dll). No commands,
// no hooks, nothing in the game is changed: xNVSE events that the scripts dispatch (DispatchEventAlt), with their input
// and output in traits of the tile BarterMenu/BANK (made by BANK\Open.gek). Own log: BANK_dll.log in the game folder.
//
//   BANK:FactionSell  does a faction let its owned things be sold (the stock trade menu's rule for faction-owned
//                     stock)? In: BANK traits _fsh / _fsl = the faction's form id, high / low 16 bits (a float trait
//                     cannot hold 32 bits). Reads TESFaction flags (+0x34, the DATA dword) bit 0x200 - the engine's
//                     TESFaction_GetAllowSell 0x00578770, used by TESObjectREFR::IsAnOwner 0x005785E0 when the
//                     stock BarterMenu gathers the trader's stock (TESObjectCELL::FillBarterContainer 0x0054B260,
//                     docs/NOTES.md "stock barter sources"). Out: _fsok 1 allow sell, 0 not, -1 no such form or not a
//                     faction, -3 the traits were just made (ask again). The scripts set _fsok to -2 first: still -2 = no BANK.dll.
//
//   BANK:StockRef     is a world ref part of the trader's stock by the stock trade menu's own owner test? The exact
//                     TESObjectCELL::FillBarterContainer 0x0054B260 test: TESObjectREFR::GetOwner 0x00567790 (own
//                     owner, linked ref, encounter zone, then the cell's owner) not null and IsAnOwner 0x005785E0
//                     (merchant, false). In: _skrh / _skrl = the ref, _skmh / _skml = the merchant (actor ref).
//                     Out: _skok 1 stock, 0 an owner but not the merchant's, 2 no owner, -1 bad ref / merchant,
//                     -3 traits just made (ask again). 0.3, 2026-12-19: xNVSE GetOwner has no cell fallback and JIP
//                     GetOwnerOfCell gave NULL for Craterside Supply (Moira, TTW), so the scripts missed cell-owned stock.
//
//   BANK:KeyChar      which letter does a key type with the keyboard layout in use (the SEARCH box, 0.5)? In: _ksc = the
//                     scan code. Shift is read here. Out: _kcc = the letter as a capital, one byte in the code page of
//                     that layout's language (Cyrillic 1251 ...: what the names in a game of that language are written
//                     in); 0 = none (a dead key, a letter of two bytes), -3 traits just made (ask again).
//   BANK:Find         is _fnq a part of _fnn (strings), any case, by that code page's letters? Out: _fno 1 / 0, -3 traits
//                     just made (ask again). The script asks only when the typed text has letters outside English.
//
// Later candidates: FORESKIN.dll's FORESKIN:BarterDiscount and FORESKIN:BuyPerk (B.A.N.K. only) could move here.
// FNV 1.4.0.525 only.
#include <windows.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <string>
#include "../src/nvse_min.h"

#define BANK_DLL_VERSION "0.5"

static FILE *g_log = nullptr;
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
static void *BankTile()
{
	uint8_t *bm = *(uint8_t **)0x011D8FA4;
	if (!bm) return nullptr;
	return Child(*(void **)(bm + 4), "BANK");
}

// ---------------------------------------------------------------- events
// TESForm: +0x04 form type (UInt8, 8 = TESFaction), +0x0C form id. LookupFormByID 0x004839C0 (cdecl).
static void FactionSellEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) { Log("FactionSell - BarterMenu/BANK not there"); return; }
	// 0.2: a script's SetUIFloat does not make a trait the tile does not have (21:19 in game: id 00000000) - the
	// first call makes _fsh / _fsl / _fsok and answers -3, FacSell.gek then writes the id again and asks again
	int idh = TraitId("_fsh");
	if (idh < 10000 || !((FindValFn)0x00A00E90)(bank, idh) || !((FindValFn)0x00A00E90)(bank, TraitId("_fsl")))
	{
		SetF(bank, "_fsh", 0);
		SetF(bank, "_fsl", 0);
		SetF(bank, "_fsok", -3);
		if (g_debug) Log("FactionSell - traits _fsh _fsl _fsok made on BarterMenu/BANK, ask again");
		return;
	}
	uint32_t hi = (uint32_t)GetF(bank, "_fsh", 0), lo = (uint32_t)GetF(bank, "_fsl", 0);
	uint32_t id = ((hi & 0xFFFF) << 16) | (lo & 0xFFFF);
	uint8_t *f = id ? (uint8_t *)((void *(__cdecl *)(uint32_t))0x004839C0)(id) : nullptr;
	if (!f || f[4] != 8)
	{
		SetF(bank, "_fsok", -1);
		Log("FactionSell %08X - %s", id, f ? "not a faction" : "no such form");
		return;
	}
	uint32_t flags = *(uint32_t *)(f + 0x34);
	int ok = (flags & 0x200) ? 1 : 0;
	SetF(bank, "_fsok", (float)ok);
	if (g_debug) Log("FactionSell %08X - flags %08X, allow sell %d", id, flags, ok);
}

// world ref / actor ref by id (TESForm +4 type 0x3A REFR, 0x3B ACHR, 0x3C ACRE)
static uint8_t *RefById(uint32_t id)
{
	uint8_t *f = id ? (uint8_t *)((void *(__cdecl *)(uint32_t))0x004839C0)(id) : nullptr;
	return (f && f[4] >= 0x3A && f[4] <= 0x3C) ? f : nullptr;
}
static uint32_t IdOf(void *bank, const char *h, const char *l)
{
	uint32_t hi = (uint32_t)GetF(bank, h, 0), lo = (uint32_t)GetF(bank, l, 0);
	return ((hi & 0xFFFF) << 16) | (lo & 0xFFFF);
}
static bool HasTraits(void *bank, const char *const *n, int c)
{
	for (int i = 0; i < c; i++)
	{
		int id = TraitId(n[i]);
		if (id < 10000 || !((FindValFn)0x00A00E90)(bank, id)) return false;
	}
	return true;
}

typedef void *(__thiscall *GetOwnerFn)(void *);
typedef bool (__thiscall *IsAnOwnerFn)(void *, void *, bool);
static int g_skLogged = 0;
static void StockRefEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) { Log("StockRef - BarterMenu/BANK not there"); return; }
	static const char *const tr[] = { "_skrh", "_skrl", "_skmh", "_skml", "_skok" };
	if (!HasTraits(bank, tr, 5))
	{
		for (int i = 0; i < 4; i++) SetF(bank, tr[i], 0);
		SetF(bank, "_skok", -3);
		g_skLogged = 0;
		if (g_debug) Log("StockRef - traits _skrh _skrl _skmh _skml _skok made on BarterMenu/BANK, ask again");
		return;
	}
	uint32_t rid = IdOf(bank, "_skrh", "_skrl"), mid = IdOf(bank, "_skmh", "_skml");
	uint8_t *ref = RefById(rid), *mer = RefById(mid);
	if (!ref || !mer || mer[4] == 0x3A)
	{
		SetF(bank, "_skok", -1);
		Log("StockRef %08X merchant %08X - bad ref or merchant", rid, mid);
		return;
	}
	uint8_t *own = (uint8_t *)((GetOwnerFn)0x00567790)(ref);
	int ok = 2;
	if (own) ok = ((IsAnOwnerFn)0x005785E0)(ref, mer, false) ? 1 : 0;
	SetF(bank, "_skok", (float)ok);
	// a new trade screen (2 s quiet) logs again
	static DWORD last = 0;
	DWORD now = GetTickCount();
	if (now - last > 2000) g_skLogged = 0;
	last = now;
	// the first answers, enough to see the owner chain at work without a line per ref
	if (g_debug && g_skLogged < 24)
	{
		g_skLogged++;
		Log("StockRef %08X merchant %08X - owner %08X (type %d), stock %d", rid, mid,
			own ? *(uint32_t *)(own + 0x0C) : 0, own ? own[4] : 0, ok);
	}
}

// ---------------------------------------------------------------- the SEARCH box's letters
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

#include "letters.h"

static Letters g_letters;

static void KeyCharEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) return;
	static const char *const tr[] = { "_ksc", "_kcc" };
	if (!HasTraits(bank, tr, 2))
	{
		SetF(bank, "_ksc", 0);
		SetF(bank, "_kcc", -3);
		return;
	}
	bool shift = (GetAsyncKeyState(VK_SHIFT) & 0x8000) != 0;
	unsigned scan = (unsigned)GetF(bank, "_ksc", 0);
	int c = g_letters.Key(scan, shift, GetKeyboardLayout(0));
	SetF(bank, "_kcc", (float)c);
	if (g_debug) Log("KeyChar %u shift %d - %d (code page %u)", scan, shift ? 1 : 0, c, g_letters.cp);
}

static void FindEvent(void *, void *)
{
	void *bank = BankTile();
	if (!bank) return;
	static const char *const tr[] = { "_fnn", "_fnq", "_fno" };
	if (!HasTraits(bank, tr, 3))
	{
		SetS(bank, "_fnn", ".");
		SetS(bank, "_fnq", ".");
		SetF(bank, "_fno", -3);
		return;
	}
	SetF(bank, "_fno", g_letters.Has(GetS(bank, "_fnn"), GetS(bank, "_fnq")) ? 1.0f : 0.0f);
}

// ---------------------------------------------------------------- plugin
extern "C" __declspec(dllexport) bool NVSEPlugin_Query(const NVSEInterface *nvse, PluginInfo *info)
{
	info->infoVersion = 1;
	info->name = "BANK";
	info->version = 1;
	return !nvse->isEditor;
}

extern "C" __declspec(dllexport) bool NVSEPlugin_Load(NVSEInterface *nvse)
{
	if (nvse->isEditor) return false;
	const char *dir = nvse->GetRuntimeDirectory ? nvse->GetRuntimeDirectory() : nullptr;
	std::string root = dir ? dir : "";
	if (!root.empty() && root.back() != '\\' && root.back() != '/') root += '\\';
	g_log = fopen((root + "BANK_dll.log").c_str(), "w");
	g_debug = GetPrivateProfileIntA("BANK", "Debug", 0, (root + "Data\\Config\\FORESKIN\\Addons\\BANK\\bank.ini").c_str()) == 1;
	Log("BANK.dll %s, NVSE %08X, game %08X, debug %d", BANK_DLL_VERSION, nvse->nvseVersion, nvse->runtimeVersion, g_debug ? 1 : 0);
	if (nvse->runtimeVersion != 0x040020D0)
	{
		Log("not FNV 1.4.0.525 - no events (faction-owned stock stays off)");
		return true;
	}
	auto *ev = (NVSEEventManagerInterface *)nvse->QueryInterface(kInterface_EventManager);
	if (!ev || !ev->RegisterEvent || !ev->SetNativeEventHandler)
	{
		Log("no xNVSE event interface - no events");
		return true;
	}
	struct { const char *name; NVSEEventManagerInterface::NativeEventHandler fn; } evs[] = {
		{ "BANK:FactionSell", FactionSellEvent }, { "BANK:StockRef", StockRefEvent },
		{ "BANK:KeyChar", KeyCharEvent }, { "BANK:Find", FindEvent } };
	for (auto &e : evs)
	{
		bool a = ev->RegisterEvent(e.name, 0, nullptr, kEventFlag_AllowScriptDispatch);
		bool b = a && ev->SetNativeEventHandler(e.name, e.fn);
		Log("event %s register %d, handler %d", e.name, a ? 1 : 0, b ? 1 : 0);
	}
	return true;
}
