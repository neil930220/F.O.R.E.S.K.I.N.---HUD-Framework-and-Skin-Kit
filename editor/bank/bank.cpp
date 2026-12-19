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
// Later candidates: FORESKIN.dll's FORESKIN:BarterDiscount and FORESKIN:BuyPerk (B.A.N.K. only) could move here.
// FNV 1.4.0.525 only.
#include <windows.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <string>
#include "../src/nvse_min.h"

#define BANK_DLL_VERSION "0.2"

static FILE *g_log = nullptr;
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
		Log("FactionSell - traits _fsh _fsl _fsok made on BarterMenu/BANK, ask again");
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
	Log("FactionSell %08X - flags %08X, allow sell %d", id, flags, ok);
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
	Log("BANK.dll %s, NVSE %08X, game %08X", BANK_DLL_VERSION, nvse->nvseVersion, nvse->runtimeVersion);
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
		{ "BANK:FactionSell", FactionSellEvent } };
	for (auto &e : evs)
	{
		bool a = ev->RegisterEvent(e.name, 0, nullptr, kEventFlag_AllowScriptDispatch);
		bool b = a && ev->SetNativeEventHandler(e.name, e.fn);
		Log("event %s register %d, handler %d", e.name, a ? 1 : 0, b ? 1 : 0);
	}
	return true;
}
