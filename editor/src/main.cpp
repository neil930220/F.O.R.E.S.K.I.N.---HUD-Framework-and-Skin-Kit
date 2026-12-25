// HSFEditor - the HSF skin editor as an NVSE plugin with a Dear ImGui window.
// The HUD itself stays bethXML; this DLL draws the editor and writes skin.ini.
// Round 2: editable fields, line-preserving writes, undo / revert, HUD drag hand-off, selection sync,
// keyboard input (game keys blocked while typing), hover help.
// Round 3: no rebuilds. The HUD is built once per game session; every change that can be shown live is
// written to traits on the widget tiles (Frame.gek / VisXml.gek), the rest is saved and needs a restart.
#include <windows.h>
#include <shlobj.h>
#include <d3d9.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <unordered_set>
#include <algorithm>

#include "imgui.h"
#include "imgui_impl_dx9.h"
#include "imgui_internal.h"	// ImGuiSettingsHandler: the widget list's folds are kept in FORESKIN_editor.ini
#include "nvse_min.h"
#include "skin.h"
#include "varids.h"
#include "font_cousine.inc"

#define HSF_EDITOR_VERSION "1.4.3b"
// widget slots (HSFEd/_w*, HSFRegH/_h*, HSFRegD/_d*, HSFRegG/_g*, _HSF+Fade*): Slots.gek makes the first ones, HSFReg/_cap
// says how many there are. With this DLL on FNV 1.4.0.525 they grow when they run out (MakeSlots below); without it
// the cap is the fixed 512 of the script path (kMaxWidgets, Channels.xml _HSF+Fade0 .. 511).
static const int kMaxWidgets = 512;

// ---------------------------------------------------------------- log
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

// ---------------------------------------------------------------- widget slots made by the DLL (chat/dll-slots)
// A HUD trait must exist before SetUIString / SetUIFloat can write it. Scripts can only make traits with
// InjectUIComponent "%z", and xNVSE copies that string into a 16 KB stack buffer with no length check
// (GameAPI.cpp ExtractFormattedString, char fmtBuffer[0x4000]): a 24 KB inject hung the game (2026-12-11). Here the
// engine's own tile calls make them, any number, no string. Scripts call it with DispatchEventAlt
// "FORESKIN:MakeSlots" (Slots.gek at load, SlotGrow.gek when a list is full); the editor calls MakeSlots directly.
// Game addresses, FNV 1.4.0.525 only (fnv_decomp @fnv tags; tested by SlotProbe 2026-12-11, docs/NOTES.md):
//   0x00A00940 Tile_AddUserTrait(const char *name, int index)   cdecl: name -> trait id ("_name" traits >= 10000;
//              -1 = next free id, an existing name gives its id). The name is kept in the engine's table.
//   0x00A01350 Tile::Set(int trait, const char *str, bool)      thiscall } both make the trait when missing
//   0x00A012D0 Tile::Set(int trait, float value, bool)          thiscall } (GetOrCreateTraitValue 0x00A01000)
//   0x00A00E90 Tile::FindTraitValue(int trait) -> Value *       thiscall: nullptr when missing; Value +8 = float
//   0x00A03DA0 Tile::GetChildByName(char *name)                 thiscall, depth-first
//   0x011D96C0 HUDMainMenu *;  Menu +0x04 = its TileMenu (the io() of the HUD formulas)
typedef int (__cdecl *TileAddUserTraitFn)(const char *, int);
typedef void (__thiscall *TileSetStrFn)(void *, int, const char *, bool);
typedef void (__thiscall *TileSetFltFn)(void *, int, float, bool);
typedef void *(__thiscall *TileFindValueFn)(void *, int);
typedef void *(__thiscall *TileChildByNameFn)(void *, const char *);
static const uint32_t kRuntime_1_4_0_525 = 0x040020D0;
static bool g_slotsGame = false;		// the game is 1.4.0.525: the addresses above are right
static const int kSlotHardMax = 8192;	// a runaway grow stops here

// Trait names given to Tile_AddUserTrait stay alive for the whole game (the engine keeps the pointer or a copy -
// not worth finding out): made once, never freed.
static const char *SlotTraitName(const char *pre, int i)
{
	static std::map<std::string, const char *> names;
	char buf[48];
	snprintf(buf, sizeof buf, "%s%d", pre, i);
	auto it = names.find(buf);
	if (it != names.end()) return it->second;
	char *p = (char *)malloc(strlen(buf) + 1);
	strcpy(p, buf);
	names[buf] = p;
	return p;
}

static int SlotId(const char *name) { return ((TileAddUserTraitFn)0x00A00940)(name, -1); }
static void *SlotChild(void *tile, const char *name) { return tile ? ((TileChildByNameFn)0x00A03DA0)(tile, name) : nullptr; }
static bool SlotHas(void *tile, int id) { return ((TileFindValueFn)0x00A00E90)(tile, id) != nullptr; }
static float SlotGet(void *tile, const char *name, float fallback)
{
	int id = SlotId(name);
	if (id < 10000) return fallback;
	void *v = ((TileFindValueFn)0x00A00E90)(tile, id);
	return v ? *(float *)((uint8_t *)v + 8) : fallback;
}
static void SlotSet(void *tile, const char *name, float v)
{
	int id = SlotId(name);
	if (id >= 10000) ((TileSetFltFn)0x00A012D0)(tile, id, v, false);
}

// Make the slots up to want (or, when a list is full, to twice as many). Returns the slot count, 0 when the lists are
// not there yet (HSFReg/_dll is set: "the DLL can do it"), -1 when it cannot (other game version, no HSFReg).
static int MakeSlots(int want, const char *why)
{
	if (!g_slotsGame) return -1;
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	void *root = hud ? *(void **)(hud + 4) : nullptr;
	void *reg = SlotChild(root, "HSFReg");
	if (!reg)
	{
		Log("slots (%s): no HSFReg tile - nothing made", why);
		return -1;
	}
	SlotSet(reg, "_dll", 1);
	static const char *const kList[4] = { "HSFRegH", "HSFRegD", "HSFRegG", "HSFEd" };
	static const char *const kPre[4] = { "_h", "_d", "_g", "_w" };
	void *list[4];
	for (int k = 0; k < 4; k++)
	{
		list[k] = SlotChild(root, kList[k]);
		if (!list[k]) return 0;
	}
	int have = (int)SlotGet(reg, "_capok", 0), cap = (int)SlotGet(reg, "_cap", 0);
	int used = (int)SlotGet(list[3], "_wn", 0);
	static const char *const kCount[3] = { "_hn", "_dn", "_gn" };
	for (int k = 0; k < 3; k++) used = std::max(used, (int)SlotGet(reg, kCount[k], 0));
	int target = std::max(std::max(have, cap), want);
	if (used >= target) target = std::max(used + 1, have * 2);	// a list is full (SlotGrow.gek)
	if (target > kSlotHardMax) target = kSlotHardMax;
	if (target <= have)
	{
		SlotSet(reg, "_cap", (float)have);
		if (used >= have) Log("slots (%s): all %d slots are used and %d is the most - nothing made", why, have, kSlotHardMax);
		return have;
	}
	LARGE_INTEGER f, t0, t1;
	QueryPerformanceFrequency(&f);
	QueryPerformanceCounter(&t0);
	int made = 0, chans = 0;
	for (int i = have; i < target; i++)
	{
		for (int k = 0; k < 4; k++)
		{
			int id = SlotId(SlotTraitName(kPre[k], i));
			if (id < 10000)
			{
				Log("slots (%s): the engine gave no trait id for %s%d - stopped at %d", why, kPre[k], i, i);
				target = i;
				break;
			}
			if (!SlotHas(list[k], id))
			{
				((TileSetStrFn)0x00A01350)(list[k], id, ".", false);
				made++;
			}
		}
		if (target == i) break;
		// the fade channel: 1 = shown, so a widget shows before FadeTick ever moves it (Channels.xml has 0 .. 511)
		int id = SlotId(SlotTraitName("_HSF+Fade", i));
		if (id >= 10000 && !SlotHas(root, id))
		{
			((TileSetFltFn)0x00A012D0)(root, id, 1.0f, false);
			chans++;
		}
	}
	QueryPerformanceCounter(&t1);
	double ms = (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)f.QuadPart;
	SlotSet(reg, "_capok", (float)target);
	SlotSet(reg, "_cap", (float)target);
	SlotSet(reg, "_capms", (float)ms);
	Log("slots (%s): %d -> %d slots (%d used), %d list traits and %d fade channels made in %.2f ms", why, have, target, used, made, chans, ms);
	return target;
}

// The Text widgets with a {Channel}: HSF_Skin/_t<n> (TextTick keeps their strings), counter HSF_Skin/_tn. Loader.gek
// injects the first 128 (HSFReg/_tcap, _tcapok = 128, Slots.gek); when they run out (TextGrow.gek) this makes twice as many.
static int MakeTextSlots(int want, const char *why)
{
	if (!g_slotsGame) return -1;
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	void *root = hud ? *(void **)(hud + 4) : nullptr;
	void *reg = SlotChild(root, "HSFReg"), *skin = SlotChild(root, "HSF_Skin");
	if (!reg || !skin) return -1;
	int have = (int)SlotGet(reg, "_tcapok", 0), cap = (int)SlotGet(reg, "_tcap", 0);
	if (have <= 0) return 0;	// Slots.gek has not set them yet
	int used = (int)SlotGet(skin, "_tn", 0);
	int target = std::max(std::max(have, cap), want);
	if (used >= target) target = std::max(used + 1, have * 2);
	if (target > kSlotHardMax) target = kSlotHardMax;
	if (target <= have)
	{
		SlotSet(reg, "_tcap", (float)have);
		return have;
	}
	LARGE_INTEGER f, t0, t1;
	QueryPerformanceFrequency(&f);
	QueryPerformanceCounter(&t0);
	int made = 0;
	for (int i = have; i < target; i++)
	{
		int id = SlotId(SlotTraitName("_t", i));
		if (id < 10000)
		{
			Log("text slots (%s): the engine gave no trait id for _t%d - stopped", why, i);
			target = i;
			break;
		}
		if (!SlotHas(skin, id))
		{
			((TileSetStrFn)0x00A01350)(skin, id, ".", false);
			made++;
		}
	}
	QueryPerformanceCounter(&t1);
	double ms = (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)f.QuadPart;
	SlotSet(reg, "_tcapok", (float)target);
	SlotSet(reg, "_tcap", (float)target);
	Log("text slots (%s): %d -> %d (%d used), %d made in %.2f ms", why, have, target, used, made, ms);
	return target;
}

static void MakeSlotsEvent(void *, void *)
{
	MakeSlots(0, "script");
	MakeTextSlots(0, "script");
}

// B.A.N.K. (FORESKIN:BarterDiscount, read only, no hooks): the open BarterMenu (singleton 0x011D8FA4, set by
// InitInventoryMenu 0x0072D250) keeps the dialogue discount (ShowBarterMenu N, clamped -100..100) at +0x88 and the
// skill price multipliers at +0x94 (buy) / +0x98 (sell) - decomp include/BarterMenu.h. Scripts cannot read +0x88
// (BANKPROBE 2026-12-12: JIP GetBarterPriceMult gives the multipliers only). Written as traits _disc _bm _sm onto
// the tile BarterMenu/BANK (made by BANK\Open.gek), _dll 1 = done. Nothing in the game is changed.
static void BarterDiscountEvent(void *, void *)
{
	uint8_t *bm = *(uint8_t **)0x011D8FA4;
	if (!bm) { Log("bank: BarterDiscount - no BarterMenu open"); return; }
	void *menuTile = *(void **)(bm + 4);
	void *bank = SlotChild(menuTile, "BANK");
	if (!bank) { Log("bank: BarterDiscount - BarterMenu/BANK not there"); return; }
	int disc = *(int *)(bm + 0x88);
	float buy = *(float *)(bm + 0x94), sell = *(float *)(bm + 0x98);
	SlotSet(bank, "_disc", (float)disc);
	SlotSet(bank, "_bm", buy);
	SlotSet(bank, "_sm", sell);
	SlotSet(bank, "_dll", 1.0f);
	Log("bank: BarterDiscount - discount %d, buy x%.4f, sell x%.4f", disc, buy, sell);
}

// (1.4.1) Font cap heights (FORESKIN:FontCaps): how tall the capitals of each font the game loaded are, so a skin made
// for one font (EFT: Bender 27 / 28) draws a text that the player switched to another font (Chinese, Japanese ... patches
// replace 1..8) at the same letter size: Fit = cap(design font) / cap(chosen font) (FontFit.gek). Checked in game
// 2026-12-15: fonts 7 / 8 at 18/22 and 18/34 (Bald's Bender Game Fonts) matched Bender 27 / 28 within 2 %.
// Fonts 1..8 from Fallout.ini [Fonts] sFontFile_N (MO2 gives the profile's copy), 9.. from Data\NVSE\plugins\xfonts\*.txt
// (id=path). Measured from the loose .fnt + .tex (the 'H' glyph: rows of its box with alpha > 240, in the .fnt's box
// pixels, so a 2x / 8x atlas gives the same number); a font only in a BSA (stock 1..8 without a font mod) takes the
// vanilla value of its file name. Written as traits _fc<n> (0 = unknown) and _fcok 1 onto HUDMainMenu/HSF_Root.
static std::string Lower(std::string s);
static std::string TrimStr(const std::string &s);
static float g_fontCap[90];
static bool g_fontCapDone = false;

static float StockFontCap(std::string file)
{
	file = Lower(file);
	size_t sl = file.find_last_of("\\/");
	if (sl != std::string::npos) file = file.substr(sl + 1);
	if (file.size() > 4 && file.compare(file.size() - 4, 4, ".fnt") == 0) file = file.substr(0, file.size() - 4);
	static const struct { const char *n; float c; } kStock[] = {
		{"glow_monofonto_large", 22.5f}, {"monofonto_large", 22.0f}, {"glow_monofonto_medium", 17.5f},
		{"monofonto_verylarge02_dialogs2", 26.0f}, {"fixedsys_comp_uniform_width", 18.0f}, {"glow_monofonto_vl_dialogs", 25.0f},
		{"baked-in_monofonto_large", 23.0f}, {"glow_futura_caps_large", 37.5f}, {"foreskin_bender", 18.0f}, {"foreskin_bender_bold", 18.0f}};
	for (auto &k : kStock)
		if (file == k.n) return k.c;
	return 0;
}

static float MeasureFontCap(const std::string &rel)
{
	std::string path = "Data\\" + rel;
	FILE *f = fopen(path.c_str(), "rb");
	if (!f) return StockFontCap(rel);
	unsigned char head[0x128];
	float g[14];
	bool ok = fread(head, 1, sizeof head, f) == sizeof head && fseek(f, 0x128 + 'H' * 56, SEEK_SET) == 0 && fread(g, 4, 14, f) == 14;
	fseek(f, 0, SEEK_END);
	long size = ftell(f);
	fclose(f);
	if (!ok || size != 14632 || g[0] != 0 || g[10] <= 0) return StockFontCap(rel);
	char name[0x105];
	memcpy(name, head + 12, 0x104);
	name[0x104] = 0;
	FILE *t = fopen(("Data\\textures\\fonts\\" + std::string(name) + ".tex").c_str(), "rb");
	if (!t) return StockFontCap(rel);
	uint32_t wh[2] = {0, 0};
	float cap = 0;
	if (fread(wh, 4, 2, t) == 2 && wh[0] > 0 && wh[1] > 0 && wh[0] <= 16384 && wh[1] <= 16384)
	{
		int x0 = (int)(g[1] * wh[0]), x1 = (int)ceilf(g[7] * wh[0]), y0 = (int)(g[2] * wh[1]), y1 = (int)ceilf(g[8] * wh[1]);
		x0 = std::max(0, x0); y0 = std::max(0, y0);
		x1 = std::min((int)wh[0], x1); y1 = std::min((int)wh[1], y1);
		int top = -1, bottom = -1;
		std::vector<unsigned char> row((size_t)std::max(0, x1 - x0) * 4);
		for (int y = y0; y < y1 && !row.empty(); y++)
		{
			if (fseek(t, 8 + ((long)y * wh[0] + x0) * 4, SEEK_SET) != 0 || fread(row.data(), 1, row.size(), t) != row.size()) break;
			for (size_t i = 3; i < row.size(); i += 4)
				if (row[i] > 240)
				{
					if (top < 0) top = y;
					bottom = y;
					break;
				}
		}
		if (top >= 0 && y1 > y0) cap = (bottom - top + 1) * g[10] / (y1 - y0);
	}
	fclose(t);
	return cap > 0 ? cap : StockFontCap(rel);
}

static void MeasureFontCaps()
{
	if (g_fontCapDone) return;
	g_fontCapDone = true;
	static const char *std8[8] = {"Glow_Monofonto_Large", "Monofonto_Large", "Glow_Monofonto_Medium", "Monofonto_VeryLarge02_Dialogs2",
		"Fixedsys_Comp_uniform_width", "Glow_Monofonto_VL_dialogs", "Baked-in_Monofonto_Large", "Glow_Futura_Caps_Large"};
	std::string ini;
	char docs[MAX_PATH];
	if (SUCCEEDED(SHGetFolderPathA(nullptr, CSIDL_PERSONAL, nullptr, 0, docs))) ini = std::string(docs) + "\\My Games\\FalloutNV\\Fallout.ini";
	std::string line = "fonts: capitals";
	for (int n = 1; n <= 8; n++)
	{
		char buf[MAX_PATH] = "";
		std::string def = std::string("Textures\\Fonts\\") + std8[n - 1] + ".fnt";
		if (!ini.empty()) GetPrivateProfileStringA("Fonts", ("sFontFile_" + std::to_string(n)).c_str(), def.c_str(), buf, sizeof buf, ini.c_str());
		std::string rel = buf[0] ? buf : def;
		g_fontCap[n] = MeasureFontCap(rel);
		char one[64];
		snprintf(one, sizeof one, " %d=%.1f", n, g_fontCap[n]);
		line += one;
	}
	// fonts 10 to 89, as JIP takes them: the first line of a number whose file is there
	for (int n = 9; n < 90; n++) g_fontCap[n] = 0;
	WIN32_FIND_DATAA fd;
	HANDLE h = FindFirstFileA("Data\\NVSE\\plugins\\xfonts\\*.txt", &fd);
	if (h != INVALID_HANDLE_VALUE)
	{
		do
		{
			FILE *f = fopen((std::string("Data\\NVSE\\plugins\\xfonts\\") + fd.cFileName).c_str(), "r");
			if (!f) continue;
			char l[512];
			while (fgets(l, sizeof l, f))
			{
				char *eq = strchr(l, '=');
				if (!eq) continue;
				int id = atoi(l);
				if (id < 10 || id >= 90 || g_fontCap[id] > 0) continue;
				std::string rel = TrimStr(std::string(eq + 1));
				g_fontCap[id] = MeasureFontCap(rel);
				char one[64];
				snprintf(one, sizeof one, " %d=%.1f", id, g_fontCap[id]);
				line += one;
			}
			fclose(f);
		} while (FindNextFileA(h, &fd));
		FindClose(h);
	}
	Log("%s", line.c_str());
}

static void FontCapsEvent(void *, void *)
{
	MeasureFontCaps();
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	void *root = hud ? SlotChild(*(void **)(hud + 4), "HSF_Root") : nullptr;
	if (!root) { Log("fonts: FontCaps - no HUDMainMenu/HSF_Root"); return; }
	for (int n = 1; n < 90; n++)
		if (g_fontCap[n] > 0) SlotSet(root, SlotTraitName("_fc", n), g_fontCap[n]);
	SlotSet(root, "_fcok", 1.0f);
}

// B.A.N.K. M4 (FORESKIN:BuyPerk, read only): the buy-price perk entry point (EP17 "Calculate Buy Price", 0x11), applied
// the way BarterMenu_GetSortValue 0x0072ED00 does: ApplyPerkModifiers 0x005E58F0 (cdecl, variadic: entry point, actor,
// item form, &amount) after the mult and the discount, before the rounding. In: BarterMenu/BANK traits _pfh / _pfl
// (the item's form id, high / low 16 bits - a float trait cannot hold 32 bits) and _pa (the amount); out: _pa, _pok 1.
static void BuyPerkEvent(void *, void *)
{
	uint8_t *bm = *(uint8_t **)0x011D8FA4;
	if (!bm) return;
	void *bank = SlotChild(*(void **)(bm + 4), "BANK");
	if (!bank) return;
	uint32_t id = ((uint32_t)SlotGet(bank, "_pfh", 0) << 16) | ((uint32_t)SlotGet(bank, "_pfl", 0) & 0xFFFF);
	void *form = ((void *(__cdecl *)(uint32_t))0x004839C0)(id);
	void *player = *(void **)0x11DEA3C;
	float amount = SlotGet(bank, "_pa", 0);
	if (form && player)
		((void (__cdecl *)(int, void *, ...))0x005E58F0)(0x11, player, form, &amount);
	SlotSet(bank, "_pa", amount);
	SlotSet(bank, "_pok", 1.0f);
}

// B.A.N.K. INSPECT 3D (FORESKIN:BankIspPort, owner request 2026-12-14 "keep it in window"): the item model of the
// INSPECT window is drawn by JohnnyGuitar's camera overlay (PostUI) with its own NiCamera "JG_OverlayCamera", a child
// of "JG_CameraOverlaySceneRoot" under the world scene graph's camera root (JG CameraOverlay.cpp). That camera draws
// to the whole screen; here its viewport (NiCamera::m_kPort +0x100, left right top bottom, 0..1 from the bottom left)
// is cut to the picture area and its frustum (+0xDC left right top bottom) to the same part of the original one, so
// the projection stays the same and the model is cropped at the picture's edges. In: BarterMenu/BANK/Isp traits _vp
// (1 = cut, else restore) and _vl _vr _vt _vb (the area, 0..1 of the screen, from the bottom left). Out: _vok 1 = cut.
// Restored (the values JohnnyGuitar made, saved on the first cut) whenever _vp is not 1 or the menu is gone, so Item
// Inspect Menu and other overlay users get the full screen back. Offsets: JG internal/Game/Gamebryo NiCamera.hpp
// (size 0x114), NiNode children NiTArray at +0x9C (data +0xA0, size +0xA6), NiObjectNET name +0x08; scene graph
// 0x011DEB7C (TESMain::GetWorldSceneGraph), camera root = its child 0.
static uint8_t *g_ispCam = nullptr, *g_ispRef3d = nullptr;
static bool g_ispSaved = false, g_ispCut = false;
static float g_ispFrus[4], g_ispPort[4];

static bool NiIsNode(uint8_t *o);
static uint8_t *NiChildNamed(uint8_t *node, const char *name)
{
	if (!node || !NiIsNode(node)) return nullptr;
	uint8_t **base = *(uint8_t ***)(node + 0xA0);
	uint16_t n = *(uint16_t *)(node + 0xA6);
	if (!base) return nullptr;
	for (uint16_t i = 0; i < n; i++)
	{
		uint8_t *c = base[i];
		if (!c) continue;
		const char *nm = *(const char **)(c + 8);
		if (nm && !_stricmp(nm, name)) return c;
	}
	return nullptr;
}

// NiObject virtuals (JG NiObject.hpp): slot 2 GetRTTI (NiRTTI: name +0, base +4), slot 3 IsNode (this or nullptr).
// Only nodes are walked: other objects have no children array at +0x9C.
typedef void *(__thiscall *NiVirtFn)(void *);
static bool NiIsNode(uint8_t *o) { return o && ((NiVirtFn)((*(void ***)o)[3]))(o) != nullptr; }
static const char *NiRtti(uint8_t *o)
{
	if (!o) return "";
	void *r = ((NiVirtFn)((*(void ***)o)[2]))(o);
	return r && *(const char **)r ? *(const char **)r : "";
}

static uint8_t *NiFindNamed(uint8_t *node, const char *name, int depth)
{
	if (!node || depth < 0) return nullptr;
	const char *nm = *(const char **)(node + 8);
	if (nm && !_stricmp(nm, name)) return node;
	if (depth == 0 || !NiIsNode(node)) return nullptr;
	uint8_t **base = *(uint8_t ***)(node + 0xA0);
	uint16_t mx = *(uint16_t *)(node + 0xA4), n = *(uint16_t *)(node + 0xA6);
	if (!base || n == 0 || n > mx || mx > 4096) return nullptr;
	for (uint16_t i = 0; i < n; i++)
	{
		uint8_t *r = NiFindNamed(base[i], name, depth - 1);
		if (r) return r;
	}
	return nullptr;
}

static bool g_ispDumped = false;
static void IspDump(uint8_t *node, int depth, int indent)
{
	if (!node || indent > depth) return;
	const char *nm = *(const char **)(node + 8);
	if (!NiIsNode(node)) { Log("bank: inspect port - %*s%s (%s)", indent * 2, "", nm ? nm : "<no name>", NiRtti(node)); return; }
	uint8_t **base = *(uint8_t ***)(node + 0xA0);
	uint16_t mx = *(uint16_t *)(node + 0xA4), n = *(uint16_t *)(node + 0xA6);
	Log("bank: inspect port - %*s%s (%s, %u / %u)", indent * 2, "", nm ? nm : "<no name>", NiRtti(node), n, mx);
	if (!base || n == 0 || n > mx || mx > 64) return;
	for (uint16_t i = 0; i < n; i++) IspDump(base[i], depth, indent + 1);
}

// The overlay root ("JG_CameraOverlaySceneRoot") is the parent of every overlay reference's 3D and of the two
// cameras. It hangs under the world camera root only between JG's Update and its render (AutoObjectOffset detaches
// it for the render and Update attaches it again), so a search from the world scene graph misses it at script time
// (log 23:18: "no JG_OverlayCamera found" every frame). The script gives the overlay reference's form id instead
// (Isp traits _rfh / _rfl, high / low 16 bits): its 3D (TESObjectREFR +0x64 RenderState, +0x14 NiNode) has the
// overlay root as its parent (NiAVObject +0x18). The scene graph search stays as a second way.
static uint8_t *IspCamera(void *isp)
{
	uint8_t *root = nullptr;
	uint32_t id = ((uint32_t)SlotGet(isp, "_rfh", 0) << 16) | ((uint32_t)SlotGet(isp, "_rfl", 0) & 0xFFFF);
	uint8_t *ref = id ? ((uint8_t *(__cdecl *)(uint32_t))0x004839C0)(id) : nullptr;
	uint8_t ty = ref ? ref[4] : 0;	// TESForm +4 type: 0x3A REFR (0x3B ACHR, 0x3C ACRE)
	if (ty < 0x3A || ty > 0x3C) ref = nullptr;
	uint8_t *rs = ref ? *(uint8_t **)(ref + 0x64) : nullptr;
	uint8_t *ref3d = rs ? *(uint8_t **)(rs + 0x14) : nullptr;
	uint8_t *par = ref3d ? *(uint8_t **)(ref3d + 0x18) : nullptr;
	if (ref3d) g_ispRef3d = ref3d;
	if (par && !_stricmp(*(const char **)(par + 8) ? *(const char **)(par + 8) : "", "JG_CameraOverlaySceneRoot")) root = par;
	if (!root)
	{
		uint8_t *sg = *(uint8_t **)0x011DEB7C;
		root = sg ? NiFindNamed(sg, "JG_CameraOverlaySceneRoot", 4) : nullptr;
	}
	uint8_t *cam = root ? NiChildNamed(root, "JG_OverlayCamera") : nullptr;
	if (cam && strcmp(NiRtti(cam), "NiCamera") != 0)
	{
		if (!g_ispDumped) Log("bank: inspect port - JG_OverlayCamera is a %s, not a NiCamera - left alone", NiRtti(cam));
		g_ispDumped = true;
		return nullptr;
	}
	if (!cam && !g_ispDumped)
	{
		g_ispDumped = true;
		Log("bank: inspect port - no overlay camera: ref %08X type %02X -> %p, 3D %p, its parent %p (%s), root %p", id, ty, ref, ref3d, par,
			par && *(const char **)(par + 8) ? *(const char **)(par + 8) : "-", root);
		if (root) IspDump(root, 1, 0);
	}
	return cam;
}

static void IspRestore()
{
	if (g_ispSaved && g_ispCam && g_ispCut)
	{
		memcpy(g_ispCam + 0xDC, g_ispFrus, sizeof g_ispFrus);
		memcpy(g_ispCam + 0x100, g_ispPort, sizeof g_ispPort);
		Log("bank: inspect port - overlay camera back to the full screen");
	}
	g_ispCut = false;
}

// objects below a node (the node itself not counted; children of nodes only)
static int NiCountBelow(uint8_t *node, int depth)
{
	if (!node || depth > 64 || !NiIsNode(node)) return 0;
	uint8_t **base = *(uint8_t ***)(node + 0xA0);
	uint16_t mx = *(uint16_t *)(node + 0xA4), n = *(uint16_t *)(node + 0xA6);
	if (!base || n > mx) return 0;
	int c = 0;
	for (uint16_t i = 0; i < n; i++)
		if (base[i]) c += 1 + NiCountBelow(base[i], depth + 1);
	return c;
}

// A load, a new game and the main menu: JG deletes its references, and the window can still be open then (S.A.C.K.'s is
// on the HUD). Everything about them is dropped before that (OnMessage), so freed memory is never read.
static void IspForget()
{
	IspRestore();
	g_ispRef3d = nullptr;
}

// FORESKIN:BankIspPortOff: back to the full screen, no tile read (every close path, also while the menu fades out).
// Owner report 15:37 ("after open some inspect, lag start stack"): also logs what is left on the overlay reference's
// 3D after the close - it must be the same number every time.
// Counted only while the cut is on (the reference was live this frame).
static void BankIspPortOffEvent(void *, void *)
{
	bool live = g_ispCut;
	IspRestore();
	if (live && g_ispRef3d)
	{
		uint8_t **base = *(uint8_t ***)(g_ispRef3d + 0xA0);
		uint16_t n = *(uint16_t *)(g_ispRef3d + 0xA6);
		int direct = 0;
		for (uint16_t i = 0; base && i < n; i++) if (base[i]) direct++;
		Log("bank: inspect close - overlay reference 3D keeps %d children, %d objects in all", direct, NiCountBelow(g_ispRef3d, 0));
	}
	g_ispRef3d = nullptr;
}

// S.A.C.K. 1.2 (owner request 2026-12-15, Bald: "add right click to sack as well, and inspect, note, sack and bank can
// work without other"): S.A.C.K. has its own copy of the INSPECT window on the HUD (HUDMainMenu/HSF_Root/SACK/Isp,
// the same traits). The window asking for the cut is B.A.N.K.'s (BarterMenu/BANK/Isp) when its _vp is 1, else
// S.A.C.K.'s; neither = back to the full screen. The events are also registered as FORESKIN:IspPort / IspPortOff
// (S.A.C.K. dispatches those), the Bank* names stay for B.A.N.K.
static void *IspTile()
{
	uint8_t *bm = *(uint8_t **)0x011D8FA4;
	void *isp = bm ? SlotChild(SlotChild(*(void **)(bm + 4), "BANK"), "Isp") : nullptr;
	if (isp && SlotGet(isp, "_vp", 0) == 1.0f) return isp;
	uint8_t *hm = *(uint8_t **)0x011D96C0;
	isp = hm ? SlotChild(SlotChild(SlotChild(*(void **)(hm + 4), "HSF_Root"), "SACK"), "Isp") : nullptr;
	if (isp && SlotGet(isp, "_vp", 0) == 1.0f) return isp;
	return nullptr;
}

static void BankIspPortEvent(void *, void *)
{
	void *isp = IspTile();
	if (!isp) { IspRestore(); return; }
	uint8_t *cam = IspCamera(isp);
	if (!cam) { SlotSet(isp, "_vok", 0); return; }
	if (!g_ispSaved || cam != g_ispCam)
	{
		g_ispCam = cam;
		memcpy(g_ispFrus, cam + 0xDC, sizeof g_ispFrus);
		memcpy(g_ispPort, cam + 0x100, sizeof g_ispPort);
		g_ispSaved = true;
		Log("bank: inspect port - camera frustum %.4f %.4f %.4f %.4f, port %.3f %.3f %.3f %.3f", g_ispFrus[0], g_ispFrus[1],
			g_ispFrus[2], g_ispFrus[3], g_ispPort[0], g_ispPort[1], g_ispPort[2], g_ispPort[3]);
	}
	float l = SlotGet(isp, "_vl", 0), r = SlotGet(isp, "_vr", 1), t = SlotGet(isp, "_vt", 1), b = SlotGet(isp, "_vb", 0);
	l = l < 0 ? 0 : (l > 1 ? 1 : l); r = r < 0 ? 0 : (r > 1 ? 1 : r);
	t = t < 0 ? 0 : (t > 1 ? 1 : t); b = b < 0 ? 0 : (b > 1 ? 1 : b);
	if (r - l < 0.001f || t - b < 0.001f) { IspRestore(); SlotSet(isp, "_vok", 0); return; }
	// the original frustum and port (JG: port 0 1 1 0) map the whole screen; the same fractions of both
	float fl = g_ispFrus[0], fr = g_ispFrus[1], ft = g_ispFrus[2], fb = g_ispFrus[3];
	float pl = g_ispPort[0], pr = g_ispPort[1], pt = g_ispPort[2], pb = g_ispPort[3];
	float frus[4] = { fl + (fr - fl) * l, fl + (fr - fl) * r, fb + (ft - fb) * t, fb + (ft - fb) * b };
	float port[4] = { pl + (pr - pl) * l, pl + (pr - pl) * r, pb + (pt - pb) * t, pb + (pt - pb) * b };
	memcpy(cam + 0xDC, frus, sizeof frus);
	memcpy(cam + 0x100, port, sizeof port);
	if (!g_ispCut) Log("bank: inspect port - cut to %.3f %.3f %.3f %.3f", l, r, t, b);
	g_ispCut = true;
	SlotSet(isp, "_vok", 1.0f);
}

// ---------------------------------------------------------------- game access (FNV 1.4.0.525)
static void *Player() { return *(void **)0x11DEA3C; }
static uint8_t *InterfaceMgr() { return *(uint8_t **)0x11D8A80; }	// cursorX +0x38, cursorY +0x40 (pixels)

static IDirect3DDevice9 *GameDevice()
{
	uintptr_t renderer = *(uintptr_t *)0x11F4748;	// NiDX9Renderer
	if (!renderer) return nullptr;
	return *(IDirect3DDevice9 **)(renderer + 0x288);
}

// ---------------------------------------------------------------- state
static PluginHandle				g_handle = 0;
static NVSEMessagingInterface	*g_msg = nullptr;
static NVSEScriptInterface		*g_script = nullptr;
static std::string				g_root;

struct Bridge
{
	void *exEditing = nullptr, *exSel = nullptr, *exDragReq = nullptr, *exDragDX = nullptr, *exDragDY = nullptr, *exDragWho = nullptr;
	void *scCapOn = nullptr, *scCapOff = nullptr, *scReload = nullptr, *scHasDLL = nullptr, *scDragDone = nullptr;
	void *scKeysOff = nullptr, *scKeysOn = nullptr;
	void *scShowAllOn = nullptr, *scShowAllOff = nullptr;
	void *exHudR = nullptr, *exHudG = nullptr, *exHudB = nullptr;
	void *exStkReq = nullptr, *exStkWho = nullptr, *exStkDX = nullptr, *exStkDY = nullptr, *scStkDone = nullptr, *scStkClear = nullptr;
} g_br;
static bool g_stkDragClear = false;	// a stock sample was dropped: clear its drag offset once StockStyle has run

static bool g_editing = false;
static bool g_paused = false;	// a game menu is open over the editor (EditTick sets HSFEd/_pm): panel hidden
static bool g_wantCapture = false;
static bool g_capSent = false;
static bool g_wantText = false;
static bool g_keysOff = false;
static bool g_applyAll = false;			// push every widget's live traits (another skin; what QueueDiff cannot tell apart)
// The skin's lines were changed as a whole (undo, redo, revert, Re-read): ProcessLive compares them with what the HUD
// shows (RereadQueue) and pushes only that. Pushing everything, twice, stood still for 4.5 - 5 s with 190 widgets
// (12-23); one key takes about 35 ms.
static const char *g_diffWhat = nullptr;
static void QueueDiff(const char *what) { g_diffWhat = what; }
static std::set<int> g_applyWidgets;		// push these widgets and everything inside them
static bool g_listDirty = false;			// rebuild g_widgets from g_skin - in the main loop, never while drawing
static bool g_restartDirty = false;
static bool g_rereadRequested = false;
static bool g_revertRequested = false;
static int g_peekKeyPush = -1;
static bool g_stockPush = false;	// a [Stock.*] key changed: run StockStyle.gek (ProcessLive)
static bool IsStockSection(const std::string &s) { return s.size() > 6 && _strnicmp(s.c_str(), "Stock.", 6) == 0; }
static bool g_foreignPush = false;	// a [Foreign.*] key changed: run Foreign.gek (ProcessLive)
static bool IsForeignSection(const std::string &s) { return s.size() > 8 && _strnicmp(s.c_str(), "Foreign.", 8) == 0; }
// a [Foreign.*] box dragged on the HUD: its offset (HUD units) pushed live in ProcessLive, saved to X / Y on release
static int g_fgnLiveSlot = -1;
static double g_fgnLiveX = 0, g_fgnLiveY = 0;
static bool g_fgnLiveDirty = false;
static int g_guides = -1;	// [General] Guides: guide lines on the screen while editing (0 off, 2 centre, 3 thirds, 4 quarters, 8 eighths); -1 = not read yet
static double g_snapPush = -1, g_gridPush = -1;	// Snap / Grid changed on the Settings page: push to HSFEd/_sn, _sg
static std::string g_switchTo;	// Skins page: switch to this skin folder (done in ProcessLive)
static std::vector<std::string> g_restart;	// "Widget: Key" changes that only a restart shows
static unsigned g_loopCount = 0;
static double g_lastChanSel = -2;
static bool g_showAll = true;
static bool g_showAllSent = true;
// "Show all" scope (1.4.0): 0 everything, 1 the skin, 2.. addon (file - 1 + 2), -1 the selected widget with its
// parents and children. Every widget's _pv (Frame.gek) is 1 when it is in the scope and its section has no
// Preview=0; Show all multiplies it in.
static int g_scope = 0;
static int g_scopeSent = -999;
static int g_scopeSelSent = -999;
static bool g_scopeDirty = true;
static char g_find[64] = "";
static int g_watchSel = -100;
static void *g_watchExpr = nullptr;
static double g_selOnScreen = -1;
static const char *kWatchChans[] = {"WpnIsOut", "StInCombat", "StIsSneaking", "StIsAiming", "StIsInPowerArmor",
	"HPRecent", "APRecent", "AmmoRecent", "RadRecent", "SysPeek"};
static const int kWatchCount = sizeof(kWatchChans) / sizeof(kWatchChans[0]);
static void *g_chanExpr[16];
static double g_chanVal[16];
static void *g_valueExpr = nullptr, *g_parentExpr = nullptr, *g_vrExpr = nullptr;
static double g_valueVal = -999, g_parentVis = -999, g_vrNow = 0;

static bool g_imgui = false;
static bool g_devObjs = false;
static float g_scale = 1.0f;		// the editor's size: g_baseScale (screen height / 1440) * g_uiMul ([General] EditorScale)
static float g_baseScale = 1.0f, g_uiMul = 1.0f;
static bool g_rescale = false;		// EditorScale changed: build the font and the style again before the next frame
static bool g_resetWin = false;		// Settings: put the editor window back to its first place and size
static int g_groupBoxes = -1;		// [General] GroupBoxes: boxes + name tags around widgets that hold others (-1 = not read)
static bool g_playerMode = false;		// [General] EditorPlayer=1: the editor shows the options only, no layout tools
static bool g_optUserDirty = true;
static std::string g_imguiIni;		// FORESKIN_editor.ini: where ImGui keeps the editor window's place and size
static LARGE_INTEGER g_freq, g_last;
static unsigned g_frames = 0;
static unsigned g_chars = 0, g_keys = 0;
static bool g_prevKey[256];
static bool g_resetKeys = true;

static SkinFile					g_skin;
static std::vector<WidgetInfo>	g_widgets;
static int						g_sel = -1;
static std::string				g_skinName;
static std::string				g_skinError;
// A stack of states of g_skin.lines. Only the newest is kept whole; an older one holds just the lines that differ from the
// one after it (100 whole copies of the EFT skin were about 65 MB of the 32-bit game's memory).
struct UndoStack
{
	struct Step { size_t head = 0, tail = 0; std::vector<IniLine> mid; };	// head / tail: lines equal to the next step's
	std::vector<Step> steps;
	size_t size() const { return steps.size(); }
	bool empty() const { return steps.empty(); }
	void clear() { steps.clear(); steps.shrink_to_fit(); }
	void push(const std::vector<IniLine> &now)
	{
		if (!steps.empty())
		{
			Step &s = steps.back();	// whole until now
			size_t n = s.mid.size(), m = now.size(), h = 0, t = 0;
			while (h < n && h < m && s.mid[h] == now[h]) h++;
			while (t < n - h && t < m - h && s.mid[n - 1 - t] == now[m - 1 - t]) t++;
			s.head = h;
			s.tail = t;
			s.mid = std::vector<IniLine>(s.mid.begin() + h, s.mid.begin() + (n - t));
		}
		Step w;
		w.mid = now;
		steps.push_back(std::move(w));
		if (steps.size() > 100) steps.erase(steps.begin());
	}
	std::vector<IniLine> pop()
	{
		std::vector<IniLine> r = std::move(steps.back().mid);
		steps.pop_back();
		if (!steps.empty())
		{
			Step &s = steps.back();
			std::vector<IniLine> w(r.begin(), r.begin() + s.head);
			w.insert(w.end(), s.mid.begin(), s.mid.end());
			w.insert(w.end(), r.end() - s.tail, r.end());
			s.mid = std::move(w);
			s.head = s.tail = 0;
		}
		return r;
	}
};
static UndoStack g_undo;
static UndoStack g_redo;	// what Undo took back (Redo / Ctrl+Y); a new change empties it
static std::string				g_status;
static std::string				g_help;


static const ImVec4 kAmber(0.86f, 0.64f, 0.25f, 1.0f);

// ---------------------------------------------------------------- skin
// g_skin holds the skin.ini (file 0) and behind it the addon.ini of every addon the Loader built (HSFEd/_al, in its
// order - file 1..): the widget list index is the slot in HSFEd/_w*, as the scripts count it (Loader.gek, Addon.gek).
// Overlay mode (another mod's HUD file is active, Boot.gek set HUDMainMenu/_HSFOverlay): the skin is "None".
static std::vector<std::string> g_addonNames;	// [file - 1]
static bool g_overlay = false;
static std::string g_original;
static std::vector<std::string> g_originalAddons;
static double ReadUi(const std::string &path, double fallback = 0);
static std::string ReadUiText(const std::string &path);
static void BuildList(std::vector<WidgetInfo> &out);

static DWORD g_linesRev = 1;	// grows with every change of g_skin.lines

static void LoadSkin()
{
	g_linesRev++;
	std::string hsfIni = g_root + "Data\\Config\\FORESKIN\\FORESKIN.ini";
	g_skinName = ReadIniValue(hsfIni, "General", "Skin");
	if (g_skinName.empty()) g_skinName = "Vanilla";
	g_overlay = ReadUi("HUDMainMenu/_HSFOverlay", 0) > 0.5;
	if (g_overlay) g_skinName = "None";
	std::string path = g_root + "Data\\Config\\FORESKIN\\Skins\\" + g_skinName + "\\skin.ini";
	if (!g_overlay && GetFileAttributesA(path.c_str()) == INVALID_FILE_ATTRIBUTES)
	{
		// Skin= names a skin that is not there: SkinFall.gek built Vanilla (HSFRb/_s = "|" + the skin the HUD has)
		std::string s = ReadUiText("HUDMainMenu/HSF_Root/HSFRb/_s");
		if (s.size() > 1 && s[0] == '|' && !IniEquals(s.substr(1), "None"))
		{
			g_skinName = s.substr(1);
			path = g_root + "Data\\Config\\FORESKIN\\Skins\\" + g_skinName + "\\skin.ini";
		}
	}
	g_skinError.clear();
	g_addonNames.clear();
	if (!g_skin.Load(path))
	{
		g_widgets.clear();
		g_skinError = "Cannot open " + path;
		Log("skin: cannot open %s", path.c_str());
		return;
	}
	std::string al = ReadUiText("HUDMainMenu/HSF_Root/HSF_Skin/HSFEd/_al");	// "|,A,B"
	size_t pos = al.empty() ? 0 : 1;
	while (pos < al.size())
	{
		size_t end = al.find(',', pos);
		if (end == std::string::npos) end = al.size();
		std::string n = al.substr(pos, end - pos);
		pos = end + 1;
		if (n.empty() || n == ".") continue;
		if (g_skin.AddFile(g_root + "Data\\Config\\FORESKIN\\Addons\\" + n + "\\addon.ini"))
			g_addonNames.push_back(n);
		else
			Log("addon %s: cannot open its addon.ini", n.c_str());
	}
	BuildList(g_widgets);
	if (g_sel >= (int)g_widgets.size()) g_sel = -1;
	g_optUserDirty = true;	// another skin, or read again: the player's option values too
}


// The widget list in the order the scripts gave them slots (HSFEd/_w0.._w<_wn-1>, "|name", "~name" or "!name"):
// the list index is the slot the HUD side uses (SysEditSel, drags, live pushes). Sections that were not built
// (IfMod / UnlessMod / IfSetting, 1.4.0) have no slot and are left out - counted in the ini order they shifted every
// widget after them, so a drag picked one widget and saved another.
static void BuildList(std::vector<WidgetInfo> &out)
{
	std::vector<WidgetInfo> all;
	g_skin.BuildWidgets(all);
	int n = (int)ReadUi("HUDMainMenu/HSF_Root/HSF_Skin/HSFEd/_wn", 0);
	if (n <= 0)
	{
		out = all;
		return;
	}
	out.clear();
	std::vector<bool> used(all.size(), false);
	for (int i = 0; i < n; i++)
	{
		std::string t = ReadUiText("HUDMainMenu/HSF_Root/HSF_Skin/HSFEd/_w" + std::to_string(i));
		std::string name = t.size() > 1 ? t.substr(1) : std::string();
		int found = -1;
		for (size_t j = 0; j < all.size(); j++)
			if (!used[j] && IniEquals(all[j].name, name)) { found = (int)j; break; }
		if (found < 0)
		{
			// keep the slot numbering: a placeholder nobody can pick
			WidgetInfo w;
			w.name = name.empty() ? "?" : name;
			w.type = "";
			w.enabled = false;
			out.push_back(w);
			continue;
		}
		used[found] = true;
		out.push_back(all[found]);
	}
	for (size_t i = 0; i < out.size(); i++)
	{
		out[i].parentIndex = -1;
		out[i].depth = 0;
		if (out[i].parent.empty()) continue;
		for (size_t j = 0; j < out.size(); j++)
			if (j != i && IniEquals(out[j].name, out[i].parent)) { out[i].parentIndex = (int)j; break; }
	}
	for (size_t i = 0; i < out.size(); i++)
	{
		int d = 0;
		for (int c = out[i].parentIndex; c >= 0 && d < 16; c = out[c].parentIndex) d++;
		out[i].depth = d;
	}
	int skipped = 0;
	for (size_t j = 0; j < all.size(); j++) if (!used[j]) skipped++;
	Log("widget list: %u in HUD slot order, %d sections not built (IfMod / UnlessMod / IfSetting) left out", (unsigned)out.size(), skipped);
}

// The files as they are on disk now: what Revert goes back to (g_original = skin.ini, then one per addon).
static void TakeOriginals()
{
	ReadWholeFile(g_skin.path, g_original);
	g_originalAddons.clear();
	for (size_t i = 1; i < g_skin.paths.size(); i++)
	{
		std::string t;
		ReadWholeFile(g_skin.paths[i], t);
		g_originalAddons.push_back(t);
	}
}

// The scale (HUD units per pixel of the file's BaseHeight) of the file a widget is in: the skin's, or its addon's.
static double SkinScale()
{
	double sc = ReadUi("HUDMainMenu/HSF_Root/HSF_Skin/_sc", 1);
	return sc > 0 ? sc : 1;
}

// Scale= of a widget in percent (Addon.gek / Loader.gek): a number or Opt.Name (a slider option, its slot's channel)
static double ScalePct(int f, const std::string &section)
{
	double pct = 100;
	std::string sc = g_skin.GetIn(f, section, "Scale");
	if (sc.size() > 4 && (sc.compare(0, 4, "Opt.") == 0 || sc.compare(0, 4, "opt.") == 0))
	{
		const std::string P = "HUDMainMenu/HSF_Root/HSF_Skin/HSFOpt/";
		int n = (int)ReadUi(P + "_n", 0);
		for (int i = 0; i < n && i < 64; i++)
			if (IniEquals(ReadUiText(P + "_w" + std::to_string(i)), "|" + sc.substr(4)))
			{
				pct = ReadUi("HUDMainMenu/_HSF+Opt" + std::to_string(i), 100);
				break;
			}
	}
	else if (!sc.empty())
		pct = atof(sc.c_str());
	if (pct <= 0) pct = 100;
	return pct;
}

// true when a widget of the skin itself has its own Scale= (EFT's built-in B.O.N.E.R., 2026-12-12)
static bool SkinScaled(const std::string &section)
{
	return g_skin.FileOf(section) == 0 && !g_skin.GetIn(0, section, "Scale").empty();
}

static double ScaleOf(const std::string &section)
{
	int f = g_skin.FileOf(section);
	if (f > 0)
	{
		double b = atof(g_skin.GetIn(f, "Addon", "BaseHeight").c_str());
		if (b >= 1)
			return 960.0 / b * ScalePct(f, section) / 100.0;
		return SkinScale();
	}
	// a skin widget: the skin's scale, times its own Scale= (Loader.gek, 2026-12-12)
	return SkinScale() * ScalePct(0, section) / 100.0;
}

static void CommitChange(const std::string &what)
{
	g_linesRev++;
	std::string err;
	if (!g_skin.Save(err))
	{
		g_status = err;
		Log("%s", err.c_str());
		return;
	}
	g_status = what;
	Log("saved: %s", what.c_str());
	g_listDirty = true;
	g_restartDirty = true;
}

static void QueueColour(const std::string &section, const std::string &key);
static void QueueLayout(const std::string &section, const std::string &key);

// Arrow-key nudges of one widget in a row share an undo step (MoveWidget); any other change ends the row.
static int g_mergeSel = -1;
static size_t g_mergeUndo = 0;
static DWORD g_mergeTime = 0;

// One step of undo history (the lines before a change). A new change makes the redo list void.
static void PushUndo(const std::vector<IniLine> &before)
{
	g_undo.push(before);
	g_redo.clear();
	g_mergeSel = -1;
}

static void ClearHistory()
{
	g_undo.clear();
	g_redo.clear();
}

static void QueueSection(const std::string &section)
{
	for (int i = 0; i < (int)g_widgets.size(); i++)
		if (IniEquals(g_widgets[i].name, section))
		{
			g_applyWidgets.insert(i);
			return;
		}
}

static void SetKey(const std::string &section, const std::string &key, const std::string &value)
{
	if (g_skin.Get(section, key) == value) return;
	PushUndo(g_skin.lines);
	g_skin.Set(section, key, value);
	CommitChange(section + ": " + key + " = " + value);
	if (IsStockSection(section)) g_stockPush = true;
	if (IsForeignSection(section)) g_foreignPush = true;
	QueueSection(section);
	QueueColour(section, key);
	QueueLayout(section, key);
}

static void SetKeys(const std::string &section, const std::vector<std::pair<std::string, std::string>> &kv, const std::string &what)
{
	bool change = false;
	for (auto &p : kv)
		if (g_skin.Get(section, p.first) != p.second) change = true;
	if (!change) return;
	PushUndo(g_skin.lines);
	for (auto &p : kv)
		if (g_skin.Get(section, p.first) != p.second) g_skin.Set(section, p.first, p.second);
	CommitChange(section + ": " + what);
	if (IsStockSection(section)) g_stockPush = true;
	if (IsForeignSection(section)) g_foreignPush = true;
	QueueSection(section);
}

static void FinishPick();
static std::string g_pickId;			// colour picker that is open ("" = none)

static void Undo()
{
	if (!g_pickId.empty()) FinishPick();	// a colour picker that is open: its change becomes the step taken back
	if (g_undo.empty()) return;
	g_mergeSel = -1;
	g_redo.push(g_skin.lines);
	g_skin.lines = g_undo.pop();
	CommitChange("undo");
	QueueDiff("undo");
}

static void Redo()
{
	if (!g_pickId.empty()) FinishPick();
	if (g_redo.empty()) return;
	g_undo.push(g_skin.lines);
	g_skin.lines = g_redo.pop();
	CommitChange("redo");
	QueueDiff("redo");
}

static void Revert()
{
	if (!g_original.empty()) g_revertRequested = true;
}

static std::string FormatNumber(double v)
{
	char buf[64];
	if (fabs(v - floor(v + 0.5)) < 0.0001)
		snprintf(buf, sizeof(buf), "%.0f", floor(v + 0.5));
	else
		snprintf(buf, sizeof(buf), "%g", v);
	return buf;
}

// ---------------------------------------------------------------- script bridge
static bool RunScript(void *script)
{
	if (!script || !g_script) return false;
	NVSEElement res = {};
	return g_script->CallFunction(script, Player(), nullptr, &res, 0);
}

static double ReadNumber(void *expr, double fallback)
{
	if (!expr || !g_script) return fallback;
	NVSEElement res = {};
	if (g_script->CallFunction(expr, Player(), nullptr, &res, 0) && res.type == 1) return res.num;
	return fallback;
}

static void *Snippet(const char *body)
{
	std::string text = std::string("Begin Function {}\n") + body + "\tSetFunctionValue 1\nEnd\n";
	return g_script->CompileScript(text.c_str());
}

static void CompileBridge()
{
	if (!g_script || !g_script->CompileExpression || !g_script->CompileScript)
	{
		Log("NVSE script interface missing - editor cannot see the HUD state");
		return;
	}
	g_br.exEditing = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysIsEditing\"");
	g_br.exSel = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysEditSel\"");
	g_br.exDragReq = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysDragReq\"");
	g_br.exDragDX = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysDragDX\"");
	g_br.exDragDY = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysDragDY\"");
	g_br.exDragWho = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysDragWho\"");
	g_br.scCapOn = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysEdCapture\" 1\n");
	g_br.scCapOff = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysEdCapture\" 0\n");
	g_br.scHasDLL = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysHasDLL\" 1\n");
	for (int i = 0; i < kWatchCount; i++)
	{
		std::string e = std::string("GetUIFloat \"HUDMainMenu/_HSF+") + kWatchChans[i] + "\"";
		g_chanExpr[i] = g_script->CompileExpression(e.c_str());
	}
	g_br.scShowAllOn = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysShowAll\" 1\n");
	g_br.scShowAllOff = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysShowAll\" 0\n");
	g_br.exHudR = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+HudR\"");
	g_br.exHudG = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+HudG\"");
	g_br.exHudB = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+HudB\"");
	g_br.scDragDone = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysDragReq\" 0\n");
	g_br.exStkReq = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysStkDragReq\"");
	g_br.exStkWho = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysStkDragWho\"");
	g_br.exStkDX = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysStkDragDX\"");
	g_br.exStkDY = g_script->CompileExpression("GetUIFloat \"HUDMainMenu/_HSF+SysStkDragDY\"");
	g_br.scStkDone = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysStkDragReq\" 0\n");
	g_br.scStkClear = Snippet("\tSetUIFloat \"HUDMainMenu/HSF_Root/HSF_PvEd/_dx\" 0\n\tSetUIFloat \"HUDMainMenu/HSF_Root/HSF_PvEd/_dy\" 0\n");
	g_br.scKeysOff = Snippet(
		"\tint iHSFK\n"
		"\tstring_var sHSFL\n"
		"\tlet sHSFL := \"|\"\n"
		"\tlet iHSFK := 1\n"
		"\twhile iHSFK < 221\n"
		"\t\tif eval (IsKeyDisabled iHSFK) == 0\n"
		"\t\t\tDisableKey iHSFK 1\n"
		"\t\t\tlet sHSFL += $iHSFK + \",\"\n"
		"\t\tendif\n"
		"\t\tlet iHSFK += 1\n"
		"\tloop\n"
		"\tSetUIString \"HUDMainMenu/_HSF+SysKeysOff\" (sHSFL)\n");
	g_br.scKeysOn = Snippet(
		"\tint iHSFK\n"
		"\tstring_var sHSFL\n"
		"\tstring_var sHSFV\n"
		"\tarray_var aHSFP\n"
		"\tarray_var aHSFE\n"
		"\tlet sHSFL := GetUIString \"HUDMainMenu/_HSF+SysKeysOff\"\n"
		"\tif eval (Sv_Length sHSFL) > 1\n"
		"\t\tlet aHSFP := Sv_Split (sHSFL[1:-1]) \",\"\n"
		"\t\tforeach aHSFE <- aHSFP\n"
		"\t\t\tlet sHSFV := aHSFE[\"value\"]\n"
		"\t\t\tif eval (Sv_Length sHSFV) > 0\n"
		"\t\t\t\tlet iHSFK := ToNumber sHSFV\n"
		"\t\t\t\tEnableKey iHSFK 1\n"
		"\t\t\tendif\n"
		"\t\tloop\n"
		"\tendif\n"
		"\tSetUIString \"HUDMainMenu/_HSF+SysKeysOff\" \"|\"\n");
	Log("bridge: editing %d sel %d drag %d/%d/%d/%d, capture %d/%d, (no reload) %d, dll flag %d, drag done %d, keys %d/%d",
		g_br.exEditing != nullptr, g_br.exSel != nullptr, g_br.exDragReq != nullptr, g_br.exDragDX != nullptr,
		g_br.exDragDY != nullptr, g_br.exDragWho != nullptr, g_br.scCapOn != nullptr, g_br.scCapOff != nullptr,
		g_br.scReload != nullptr, g_br.scHasDLL != nullptr, g_br.scDragDone != nullptr,
		g_br.scKeysOff != nullptr, g_br.scKeysOn != nullptr);
}

static bool g_waitPeekKey = false;	// Settings > Peek key > Set: the next key is the answer (Esc then does not close the editor)

static void FlushOptColor(bool now);
static void EndGroupDrag(bool keep);
static int g_grpDrag = -1;

static void SetKeysBlocked(bool off)
{
	if (off == g_keysOff) return;
	bool ok = RunScript(off ? g_br.scKeysOff : g_br.scKeysOn);
	g_keysOff = off;
	Log("game keys %s (%s)", off ? "blocked for typing" : "given back", ok ? "ok" : "script FAILED");
}

// Typing ends with a key that is still down (Esc, Enter, Tab, the new Peek key). Given back to the game right then it would
// be a new press there: Esc opened the pause menu and closed the editor (self test 2026-12-25). So the keys stay blocked
// until every key has been up for a moment - 2 seconds at most (a key that hangs), and never longer than the editor is open.
static void KeepKeysBlocked(bool typing)
{
	static DWORD s_typed = 0, s_down = 0;
	DWORD now = GetTickCount();
	if (typing) s_typed = s_down = now;
	else if (g_keysOff && g_editing && now - s_typed < 2000)
	{
		for (int vk = 8; vk < 256; vk++)	// (from 8 on: no mouse button)
			if (GetAsyncKeyState(vk) & 0x8000) s_down = now;
		typing = now - s_down < 100;
	}
	SetKeysBlocked(typing);
}

// ---------------------------------------------------------------- live updates (no rebuilds)
// Destroying injected tiles while the game runs corrupted memory (crash tests 2026-11-29), so the HUD is built
// once per game session. Options that can change live are traits on each widget's frame tile:
//   _ax _ay _px _py anchor / pivot, _ux _uy offset (X / Y as plain numbers, _lx _ly = built that way),
//   _bx _by _bw _bh the parent's box (_hb = built with a parent), _hd hide delay (ms), _xc HoldTick drives it,
//   _ri its HoldTick slot, and per chain level L (0 = itself, 1 = parent, ...) _xeL enabled, _xoL has a show
//   rule, _xsL_k show options, _xhL_k hide options, _xfL 'changed' seconds, _xwL custom formula switch.
// This file computes the same values as Frame.gek / VisXml.gek and writes them with SetUIFloat.
static std::vector<std::string> SplitTokens(const std::string &s);

static const std::string kSkinTiles = "HUDMainMenu/HSF_Root/HSF_Skin/";
static SkinFile g_built;
static std::vector<WidgetInfo> g_builtWidgets;
static bool g_builtTaken = false;
static std::string g_builtSkin;	// the skin folder HSF_Skin was built from (the snapshot's)
static double g_snapGen = 0;	// HSF_Root/HSFRb/_g when the snapshot was taken: Rebuild.gek counts it up
static int g_snapNotReady = 0;
static const std::string kRebuildTile = "HUDMainMenu/HSF_Root/HSFRb";
// 1.4.2: options that build widgets (IfSetting, [Opt.X] in Font= ..., Scale=) changed since the HUD was built - the
// same-skin rebuild applies them (and the restart list) without a game restart
static std::vector<std::string> g_optRebuild;
static std::map<std::string, std::string> g_optBuilt;	// "<file>|<name>" -> the option's value the HUD was built with
static void TakeOptBuilt();
static bool g_rebuildAsked = false;	// a rebuild request is on its way (Hotkey.gek closes the editor, then builds)
static DWORD g_rebuildAskedAt = 0;	// (a refused or never-run request shows the button again after 2 minutes)
static std::map<std::string, void *> g_exprCache;

static void *CachedExpr(const std::string &text)
{
	auto it = g_exprCache.find(text);
	if (it != g_exprCache.end()) return it->second;
	void *e = (g_script && g_script->CompileExpression) ? g_script->CompileExpression(text.c_str()) : nullptr;
	if (!e) Log("could not compile: %s", text.c_str());
	g_exprCache[text] = e;
	return e;
}

static double ReadUi(const std::string &path, double fallback)
{
	return ReadNumber(CachedExpr("GetUIFloat \"" + path + "\""), fallback);
}

static bool UiExists(const std::string &path)
{
	return ReadNumber(CachedExpr("IsComponentLoaded \"" + path + "\""), 0) > 0.5;
}

static std::string TilePath(const std::string &widget) { return kSkinTiles + "HSF_" + widget; }

// How many widget slots there are, made larger first when slot `need` is past the end (DLL path; else the fixed 512).
static int SlotCap(int need)
{
	int cap = (int)ReadUi(kSkinTiles + "HSFReg/_cap", kMaxWidgets);
	if (need < cap) return cap;
	int n = MakeSlots(std::max(need + 1, cap * 2), "editor");
	return n > cap ? n : cap;
}


static std::string ScriptNum(double v)
{
	char buf[64];
	snprintf(buf, sizeof(buf), "%.4f", v);
	std::string t = buf;
	if (t.find('.') != std::string::npos)
	{
		while (!t.empty() && t.back() == '0') t.pop_back();
		if (!t.empty() && t.back() == '.') t.pop_back();
	}
	if (t == "-0") t = "0";
	return t;
}

struct LiveBatch
{
	std::vector<std::string> lines;
	void Num(const std::string &path, double v)
	{
		// negative literals are avoided in script arguments (the HSF scripts never use them either)
		if (v < 0)
			lines.push_back("\tlet fHSFV := 0 - " + ScriptNum(-v) + "\n\tSetUIFloat \"" + path + "\" fHSFV\n");
		else
			lines.push_back("\tSetUIFloat \"" + path + "\" " + ScriptNum(v) + "\n");
	}
	void Str(const std::string &path, const std::string &v) { lines.push_back("\tSetUIString \"" + path + "\" \"" + v + "\"\n"); }
	void Msg(const std::string &v) { lines.push_back("\tMessageEx \"" + v + "\"\n"); }
	bool Run(const char *what)
	{
		if (lines.empty()) return true;
		bool ok = true;
		size_t i = 0;
		unsigned parts = 0, bad = 0;
		while (i < lines.size())
		{
			std::string body = "\tfloat fHSFV\n";
			unsigned n = 0;
			while (i < lines.size() && n < 60 && body.size() < 5000)
			{
				body += lines[i++];
				n++;
			}
			parts++;
			void *sc = Snippet(body.c_str());
			if (!sc || !RunScript(sc))
			{
				ok = false;
				bad++;
				Log("live: part %u of %s failed (%s)", parts, what, sc ? "run" : "compile");
			}
		}
		Log("live: %s - %u values in %u parts%s", what, (unsigned)lines.size(), parts, ok ? "" : ", SOME FAILED");
		lines.clear();
		return ok && bad == 0;
	}
};

// A key's value as the HUD is built with it: [Opt.Name] is the player's option (IniGet.gek does that for every key).
static std::string ExpandMemo(const std::string &raw);
static std::string GetX(const SkinFile &f, const std::string &section, const std::string &key) { return ExpandMemo(f.Get(section, key)); }
static std::string GetX(const std::string &section, const std::string &key) { return ExpandMemo(g_skin.Get(section, key)); }

// ---- the same rules as the scripts
static const char *kShowTok[9] = {"Weapon", "Combat", "Sneak", "Aim", "NotFull", "HPChanged", "APChanged", "AmmoChanged", "RadChanged"};
static const char *kHideTok[5] = {"PowerArmor", "Aim", "Sneak", "Combat", "Weapon"};

struct VisVals
{
	double e = 1, o = 0, f = 3, w = 0;
	double chg = 0, bel = 0, belT = 0.5, abv = 0, abvT = 1;	// ShowOn "Changes", ShowBelow / ShowAbove (percent)
	double s[9] = {};
	double h[5] = {};
};

static VisVals VisOf(const SkinFile &f, const std::string &name)
{
	VisVals v;
	if (GetX(f, name, "Enabled") == "0") v.e = 0;
	if (GetX(f, name, "Immersive") == "0") return v;	// always shown: the conditions stay in the file, switched off
	bool full = !GetX(f, name, "Value").empty();
	for (auto &t : SplitTokens(GetX(f, name, "ShowOn")))
	{
		for (int k = 0; k < 9; k++)
			if (IniEquals(t, kShowTok[k]) && (k != 4 || full))
			{
				v.s[k] = 1;
				v.o = 1;
			}
		if (IniEquals(t, "Changes"))
		{
			v.chg = 1;
			v.o = 1;
		}
	}
	if (full)
	{
		std::string b = GetX(f, name, "ShowBelow"), a = GetX(f, name, "ShowAbove");
		if (!b.empty())
		{
			v.bel = 1;
			v.belT = atof(b.c_str()) / 100.0;
			v.o = 1;
		}
		if (!a.empty())
		{
			v.abv = 1;
			v.abvT = atof(a.c_str()) / 100.0;
			v.o = 1;
		}
	}
	if (v.belT >= 1) v.belT = 0.999;
	if (v.abvT >= 1) v.abvT = 0.999;
	for (auto &t : SplitTokens(GetX(f, name, "HideOn")))
		for (int k = 0; k < 5; k++)
			if (IniEquals(t, kHideTok[k])) v.h[k] = 1;
	std::string cf = GetX(f, name, "ChangedFor");
	double c = cf.empty() ? 0 : atof(cf.c_str());
	v.f = c > 0 ? c : 3;
	v.w = GetX(f, name, "ShowWhen").empty() ? 0 : 1;
	return v;
}

static double HideDelayOf(const std::string &name)
{
	if (GetX(name, "Immersive") == "0") return 0;
	std::string hd = GetX(name, "HideDelay");
	double d = hd.empty() ? 0 : atof(hd.c_str());
	return d > 0 ? d : 0;
}

static bool HasWord(const std::string &text, const char *word)
{
	std::string a = text, b = word;
	for (auto &ch : a) ch = (char)tolower((unsigned char)ch);
	for (auto &ch : b) ch = (char)tolower((unsigned char)ch);
	return a.find(b) != std::string::npos;
}

// Frame.gek: empty = top left (0,0); otherwise centre unless the text says left/right/top/bottom.
static void PlaceOf(const std::string &text, double &fx, double &fy)
{
	if (text.empty())
	{
		fx = fy = 0;
		return;
	}
	fx = fy = 0.5;
	if (HasWord(text, "left")) fx = 0;
	if (HasWord(text, "right")) fx = 1;
	if (HasWord(text, "top")) fy = 0;
	if (HasWord(text, "bottom")) fy = 1;
}

static std::vector<int> ChainOf(int i)
{
	std::vector<int> c;
	for (int x = i, hop = 0; x >= 0 && hop < 9; hop++)
	{
		c.push_back(x);
		x = g_widgets[x].parentIndex;
	}
	return c;
}

// Built the same way it is now? (Parent and Widget type cannot change without a restart.)
static bool SameShape(int i)
{
	const WidgetInfo &w = g_widgets[i];
	if (!UiExists(TilePath(w.name))) return false;
	if (!g_builtTaken) return true;
	return IniEquals(g_built.Get(w.name, "Parent"), w.parent) && IniEquals(g_built.Get(w.name, "Widget"), w.type);
}

static std::string TrimStr(const std::string &s);

// prompt types (DxPrompt.gek numbers; 0 = Default): the editor's drop-down, [Stock.Prompt.<Type>], MoveX.<Type>
static const char *kPrmTypes[] = {"Default", "Item", "Book", "Container", "Corpse", "Door", "LoadDoor", "Terminal",
	"Person", "Merchant", "Creature", "Water", "Furniture", "Bed", "Workbench", "Reloading", "Chemistry", "Cooking",
	"Activator", "Radio", "Casino", "Other"};
// every type stands on its own (user 2026-12-01: a change to one type must not move another): parent = Default
static const int kPrmParent[] = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
static const int kPrmCount = (int)(sizeof(kPrmTypes) / sizeof(kPrmTypes[0]));
static int g_prmType = 0;		// type picked in the drop-down
// types the game can mark as stealing (TgtSteal: the action word "Steal" or the key line painted red) - taking,
// opening, an owned lock or terminal, pickpocketing, an owned bed; Other is a catch-all, so it stays. The rest never
// are: the editor's Stealing box is grey there and OWNED (ShowWhen names TgtSteal) gets no per-type move.
// Keep in step with tools/skin_owned_types.py (NO_STEAL = the types false here).
static const bool kPrmCanSteal[] = {true, true, true, true, true, true, true, true,	// Default .. Terminal
	true, true, false, false, false, true, false, false, false, false,				// Person .. Cooking
	false, false, false, true};														// Activator .. Other
static_assert(sizeof(kPrmCanSteal) / sizeof(kPrmCanSteal[0]) == sizeof(kPrmTypes) / sizeof(kPrmTypes[0]),
	"kPrmCanSteal needs one entry per prompt type");
static bool PrmCanSteal(int t) { return t <= 0 || t >= kPrmCount || kPrmCanSteal[t]; }

// widgets about the thing under the crosshair (ShowWhen names a Tgt channel) can move per prompt type:
// MoveX.<Type> / MoveY.<Type> (pixels; a type without one takes its parent's, Default = 0). Frame.gek builds
// them with _t<n>x / _t<n>y (HUD units) and _tw = 1; StockTick puts the shown type's into _tx / _ty.
static bool IsTypedWidget(const std::string &name)
{
	std::string sw = g_skin.Get(name, "ShowWhen");
	for (auto &c : sw) c = (char)tolower((unsigned char)c);
	return sw.find("tgt") != std::string::npos;
}

// a widget that shows only while stealing (ShowWhen names TgtSteal, not !TgtSteal - OWNED)
static bool IsStealWidget(const std::string &name)
{
	std::string sw = g_skin.Get(name, "ShowWhen");
	for (auto &c : sw) c = (char)tolower((unsigned char)c);
	for (size_t p = sw.find("tgtsteal"); p != std::string::npos; p = sw.find("tgtsteal", p + 1))
	{
		size_t q = p;
		while (q > 0 && sw[q - 1] == ' ') q--;
		if (q == 0 || sw[q - 1] != '!') return true;
	}
	return false;
}

// Person, Merchant: stealing there is pickpocketing (DxPrompt sets TgtPickpocket)
static bool PrmIsPickpocket(int t) { return t == 8 || t == 9; }

// a stealing widget that never shows for type t: t is never stolen, or the widget hides while pickpocketing
// (ShowWhen has !TgtPickpocket - OWNED) and stealing on t is always pickpocketing
static bool StealWidgetNeverFor(const std::string &name, int t)
{
	if (t <= 0 || !IsStealWidget(name)) return false;
	if (!PrmCanSteal(t)) return true;
	if (!PrmIsPickpocket(t)) return false;
	std::string sw;
	for (char c : g_skin.Get(name, "ShowWhen"))
		if (c != ' ') sw += (char)tolower((unsigned char)c);
	return sw.find("!tgtpickpocket") != std::string::npos;
}

static double WidgetMove(const std::string &name, const char *axis, int t, int &from)
{
	for (int c = t; c > 0; c = kPrmParent[c])
	{
		std::string v = TrimStr(GetX(name, std::string(axis) + "." + kPrmTypes[c]));
		if (!v.empty())
		{
			from = c;
			return atof(v.c_str());
		}
	}
	from = 0;
	return 0;
}

static bool IsMoveKey(const std::string &k)
{
	return k.size() > 6 && (_strnicmp(k.c_str(), "MoveX.", 6) == 0 || _strnicmp(k.c_str(), "MoveY.", 6) == 0);
}

// ---------------------------------------------------------------- formula X / Y (TgtPromptY - 100u)
// A drag changes the formula's last number term (keeping its unit: u = HUD units, else pixels at BaseHeight) or
// appends " + N" pixels. While the game runs, the difference to the formula as built is pushed as _ux / _uy (HUD
// units; Frame.gek adds them to a formula position too), as long as the rest of the formula is unchanged.
static void SplitFormula(const std::string &f, std::string &head, double &val, bool &unitU)
{
	std::string s = TrimStr(f);
	head = s;
	val = 0;
	unitU = false;
	size_t e = s.size();
	bool u = false;
	if (e > 0 && (s[e - 1] == 'u' || s[e - 1] == 'U'))
	{
		u = true;
		e--;
	}
	size_t b = e;
	while (b > 0 && (isdigit((unsigned char)s[b - 1]) || s[b - 1] == '.')) b--;
	if (b == e) return;
	if (b > 0 && (isalnum((unsigned char)s[b - 1]) || s[b - 1] == '_')) return;
	double v = atof(s.substr(b, e - b).c_str());
	size_t k = b;
	while (k > 0 && s[k - 1] == ' ') k--;
	if (k == 0)
	{
		head = "";
		val = v;
		unitU = u;
		return;
	}
	char op = s[k - 1];
	if (op != '+' && op != '-') return;
	size_t q = k - 1;
	while (q > 0 && s[q - 1] == ' ') q--;
	if (q == 0)
	{
		head = "";
		val = op == '-' ? -v : v;
		unitU = u;
		return;
	}
	char c = s[q - 1];
	if (!(isalnum((unsigned char)c) || c == '_' || c == ')' || c == '.')) return;
	head = TrimStr(s.substr(0, q));
	val = op == '-' ? -v : v;
	unitU = u;
}

static std::string JoinFormula(const std::string &head, double val, bool unitU)
{
	auto r2 = [](double v) { return floor(v * 100.0 + 0.5) / 100.0; };
	val = r2(val);
	std::string num = FormatNumber(val < 0 ? -val : val) + (unitU ? "u" : "");
	if (head.empty()) return (val < 0 ? "-" : "") + num;
	if (val == 0) return head;
	return head + (val < 0 ? " - " : " + ") + num;
}

// "A if COND else B" of a formula, the if outside brackets (ExprTop.gek); a and b without the spaces round them
static bool SplitTopIf(const std::string &s, std::string &a, std::string &cond, std::string &b)
{
	std::string l;
	int depth = 0;
	for (char c : s)
	{
		if (c == ')' || c == ']') depth--;
		l += depth > 0 ? '.' : (char)tolower((unsigned char)c);
		if (c == '(' || c == '[') depth++;
	}
	size_t i = l.find(" if ");
	if (i == std::string::npos) return false;
	size_t e = l.find(" else ", i + 4);
	if (e == std::string::npos) return false;
	a = TrimStr(s.substr(0, i));
	cond = TrimStr(s.substr(i + 4, e - i - 4));
	b = TrimStr(s.substr(e + 6));
	return true;
}

// A formula moved by d pixels (sc = HUD units a pixel): its last number term, in its own unit; both sides of an if.
static std::string MoveFormula(const std::string &f, double d, double sc)
{
	std::string a, c, b;
	if (SplitTopIf(f, a, c, b)) return MoveFormula(a, d, sc) + " if " + c + " else " + MoveFormula(b, d, sc);
	if (IsPlainNumber(f)) return FormatNumber(floor((atof(f.c_str()) + d) * 100.0 + 0.5) / 100.0);
	std::string head;
	double v;
	bool u;
	SplitFormula(f, head, v, u);
	return JoinFormula(head, v + (u ? d * sc : d), u);
}

static std::string NormFormula(const std::string &s)
{
	std::string o;
	for (char c : s)
		if (c != ' ' && c != '\t') o += (char)tolower((unsigned char)c);
	return o;
}

// the live nudge (HUD units) of a formula X / Y against the formula as built; false = the rest changed (restart)
static bool FormulaNudge(const std::string &now, const std::string &built, double sc, double &out)
{
	std::string a1, c1, b1, a0, c0, b0;
	bool if1 = SplitTopIf(now, a1, c1, b1), if0 = SplitTopIf(built, a0, c0, b0);
	if (if1 != if0) return false;
	if (if1)
	{
		// both sides moved by the same amount: that is a nudge, anything else a new formula
		double na, nb;
		if (NormFormula(c1) != NormFormula(c0) || !FormulaNudge(a1, a0, sc, na) || !FormulaNudge(b1, b0, sc, nb) || fabs(na - nb) > 0.02) return false;
		out = na;
		return true;
	}
	std::string h1, h0;
	double v1, v0;
	bool u1, u0;
	SplitFormula(now, h1, v1, u1);
	SplitFormula(built, h0, v0, u0);
	if (NormFormula(h1) != NormFormula(h0)) return false;
	out = (u1 ? v1 : v1 * sc) - (u0 ? v0 : v0 * sc);
	return true;
}

static IniIndex g_pushed;	// every key as the HUD has it now, see "what the HUD shows" below
static bool g_pushedOk = false;
static std::string g_pushedSkin;

// "WxH" (Bar, Icon, Rect)
static void SizeWH(const std::string &s, double &w, double &h)
{
	size_t x = s.find_first_of("xX");
	w = x == std::string::npos ? 0 : atof(s.c_str());
	h = x == std::string::npos ? 0 : atof(s.c_str() + x + 1);
}

// The place of a widget the way Frame.gek builds it. x / y are the place AT REST: without growth (Grow= / Stretch= /
// StackOn=), a state layout, the prompt type's own move or the prompt's rows. The tile's x / y formula adds those from
// its traits, and a child gets them from its parent through _sdx / _sdy / _grw / _grh.
struct PosCalc
{
	bool done = false;
	double x = 0, y = 0, w = 0, h = 0, ax = 0, ay = 0, px = 0, py = 0, ux = 0, uy = 0, bx = 0, by = 0, bw = 0, bh = 0;
	double dx = 0, dy = 0;			// formula X / Y: how far this push moves it (x / y are not known then)
	bool lx = false, ly = false, hb = false;
	bool fx = false, fy = false;	// formula X / Y nudged live (_ux / _uy = nx / ny)
	double nx = 0, ny = 0;
};
static std::vector<PosCalc> g_pc;
static double g_hudScale = 1, g_scrW = 0, g_scrH = 0;

static void BeginPosCalc()
{
	g_pc.assign(g_widgets.size(), PosCalc());
	g_hudScale = ReadUi(kSkinTiles + "_sc", 1);
	if (g_hudScale <= 0) g_hudScale = 1;
	g_scrW = ReadUi(kSkinTiles + "_sw", 0);
	g_scrH = ReadUi(kSkinTiles + "_sv", 0);
}

static PosCalc &CalcPos(int i)
{
	PosCalc &p = g_pc[i];
	if (p.done) return p;
	p.done = true;
	const WidgetInfo &w = g_widgets[i];
	std::string tp = TilePath(w.name);
	p.w = ReadUi(tp + "/width");
	p.h = ReadUi(tp + "/height");
	if ((!GetX(w.name, "Grow").empty() || !GetX(w.name, "Stretch").empty()) && ReadUi(tp + "/_grk") > 0.5)
	{
		p.w -= ReadUi(tp + "/_grw");
		p.h -= ReadUi(tp + "/_grh");
	}
	p.hb = ReadUi(tp + "/_hb") > 0.5;
	p.bx = 0;
	p.by = 0;
	p.bw = g_scrW;
	p.bh = g_scrH;
	if (p.hb && w.parentIndex >= 0)
	{
		PosCalc &q = CalcPos(w.parentIndex);
		p.bx = q.lx ? q.x : ReadUi(tp + "/_bx") + q.dx;
		p.by = q.ly ? q.y : ReadUi(tp + "/_by") + q.dy;
		p.bw = q.w;
		p.bh = q.h;
	}
	PlaceOf(GetX(w.name, "Anchor"), p.ax, p.ay);
	std::string piv = GetX(w.name, "Pivot");
	if (piv.empty())
	{
		p.px = p.ax;
		p.py = p.ay;
	}
	else
		PlaceOf(piv, p.px, p.py);
	std::string xs = GetX(w.name, "X"), ys = GetX(w.name, "Y");
	if (xs.empty()) xs = "0";
	if (ys.empty()) ys = "0";
	double ws = (w.file > 0 || SkinScaled(w.name)) ? ScaleOf(w.name) : g_hudScale;	// an addon's widget: its own BaseHeight; a skin widget with Scale=
	p.lx = IsPlainNumber(xs) && ReadUi(tp + "/_lx") > 0.5;
	p.ly = IsPlainNumber(ys) && ReadUi(tp + "/_ly") > 0.5;
	if (!IsPlainNumber(xs) && ReadUi(tp + "/_lx") < 0.5)
	{
		std::string bxs = ExpandMemo(g_built.Get(w.name, "X"));
		p.fx = FormulaNudge(xs, bxs.empty() ? "0" : bxs, ws, p.nx);
	}
	if (!IsPlainNumber(ys) && ReadUi(tp + "/_ly") < 0.5)
	{
		std::string bys = ExpandMemo(g_built.Get(w.name, "Y"));
		p.fy = FormulaNudge(ys, bys.empty() ? "0" : bys, ws, p.ny);
	}
	p.ux = atof(xs.c_str()) * ws;
	p.uy = atof(ys.c_str()) * ws;
	p.x = p.bx + p.bw * p.ax + p.ux - p.w * p.px;
	p.y = p.by + p.bh * p.ay + p.uy - p.h * p.py;
	if ((!p.lx || !p.ly) && g_pushedOk && IniEquals(g_pushedSkin, g_skinName))
	{
		// against what was pushed last (g_pushed gets this widget's new keys after its push)
		double ax, ay, px, py, w0 = 0, h0 = 0, w1 = 0, h1 = 0, n = 0;
		std::string opiv = ExpandMemo(g_pushed.Get(w.name, "Pivot")), oxs = ExpandMemo(g_pushed.Get(w.name, "X")), oys = ExpandMemo(g_pushed.Get(w.name, "Y"));
		PlaceOf(ExpandMemo(g_pushed.Get(w.name, "Anchor")), ax, ay);
		px = ax;
		py = ay;
		if (!opiv.empty()) PlaceOf(opiv, px, py);
		if (IniEquals(w.type, "Bar") || IniEquals(w.type, "Icon") || IniEquals(w.type, "Rect"))
		{
			SizeWH(ExpandMemo(g_pushed.Get(w.name, "Size")), w0, h0);
			SizeWH(GetX(w.name, "Size"), w1, h1);
		}
		double ow = p.w + (w0 - w1) * ws, oh = p.h + (h0 - h1) * ws;
		double obx = p.bx, oby = p.by, obw = p.bw, obh = p.bh;
		if (p.hb && w.parentIndex >= 0)
		{
			obx = ReadUi(tp + "/_bx");
			oby = ReadUi(tp + "/_by");
			obw = ReadUi(tp + "/_bw");
			obh = ReadUi(tp + "/_bh");
		}
		p.dx = p.bx + p.bw * p.ax - p.w * p.px - (obx + obw * ax - ow * px);
		p.dy = p.by + p.bh * p.ay - p.h * p.py - (oby + obh * ay - oh * py);
		std::string bxs = ExpandMemo(g_built.Get(w.name, "X")), bys = ExpandMemo(g_built.Get(w.name, "Y"));
		if (p.fx && FormulaNudge(oxs.empty() ? "0" : oxs, bxs.empty() ? "0" : bxs, ws, n)) p.dx += p.nx - n;
		if (p.fy && FormulaNudge(oys.empty() ? "0" : oys, bys.empty() ? "0" : bys, ws, n)) p.dy += p.ny - n;
	}
	return p;
}

static bool IsUnder(int i, int top)
{
	// i is top or inside it (follows the parent chain)
	for (int c = i, guard = 0; c >= 0 && guard < 16; c = g_widgets[c].parentIndex, guard++)
		if (c == top) return true;
	return false;
}

static bool InScope(int i)
{
	if (g_scope == 0) return true;
	if (g_scope > 0) return g_widgets[i].file == g_scope - 1;
	if (g_sel < 0 || g_sel >= (int)g_widgets.size()) return true;
	return IsUnder(i, g_sel) || IsUnder(g_sel, i);
}

static void PushScope()
{
	LiveBatch b;
	unsigned shown = 0;
	for (int i = 0; i < (int)g_widgets.size(); i++)
	{
		const WidgetInfo &w = g_widgets[i];
		bool on = InScope(i);
		// Preview=0 (full-screen layers, boot screens ...) stays out of Show all - unless it is the one picked alone;
		// with Show all off (the HUD as it really is) it shows when its own conditions say so
		if (on && g_showAll && IniEquals(g_skin.GetIn(w.file, w.name, "Preview"), "0") && !(g_scope < 0 && IsUnder(i, g_sel))) on = false;
		if (on) shown++;
		b.Num(TilePath(w.name) + "/_pv", on ? 1 : 0);
	}
	b.Run("show-all scope");
	Log("scope %d: %u of %u widgets in Show all", g_scope, shown, (unsigned)g_widgets.size());
}

// Rect widgets with FitTo are placed by TextTick (they wrap other widgets), so the editor leaves them alone.
static bool PlacedByTick(int i) { return !g_skin.Get(g_widgets[i].name, "FitTo").empty(); }

// Only the numbers Frame.gek's x / y formula reads are written, never x / y: a write there ends the formula, and the
// widget no longer grew to the left, followed StackOn=, a state layout or the prompt's rows until the next rebuild
// (12-23: one Undo in the EFT skin and the notification cards ran off the right edge). Needs the scripts of this version
// (_edx / _edy in a plain X / Y, _scx / _scy).
static void PushPos(LiveBatch &b, int i)
{
	if (PlacedByTick(i)) return;
	PosCalc &p = CalcPos(i);
	std::string tp = TilePath(g_widgets[i].name);
	b.Num(tp + "/_ax", p.ax);
	b.Num(tp + "/_ay", p.ay);
	b.Num(tp + "/_px", p.px);
	b.Num(tp + "/_py", p.py);
	if (p.hb)
	{
		b.Num(tp + "/_bx", p.bx);
		b.Num(tp + "/_by", p.by);
		b.Num(tp + "/_bw", p.bw);
		b.Num(tp + "/_bh", p.bh);
	}
	// the place it is built with: _sdx / _sdy (what its children add, FrameXY.gek) count from here
	b.Num(tp + "/_scx", p.bw * p.ax - p.w * p.px);
	b.Num(tp + "/_scy", p.bh * p.ay - p.h * p.py);
	if (p.lx) b.Num(tp + "/_ux", p.ux);
	if (p.ly) b.Num(tp + "/_uy", p.uy);
	if (p.fx) b.Num(tp + "/_ux", p.nx);
	if (p.fy) b.Num(tp + "/_uy", p.ny);
	if (ReadUi(tp + "/_tw") > 0.5)
	{
		const std::string &nm = g_widgets[i].name;
		for (int t = 1; t < kPrmCount; t++)
		{
			int f;
			b.Num(tp + "/_t" + std::to_string(t) + "x", WidgetMove(nm, "MoveX", t, f) * ScaleOf(nm));
			b.Num(tp + "/_t" + std::to_string(t) + "y", WidgetMove(nm, "MoveY", t, f) * ScaleOf(nm));
		}
		b.Num("HUDMainMenu/HSF_Root/HSFTyW/_dirty", 1);
		// the shown type's move at once too (StockTick would do it a frame later: no jump back after a drop)
		int cur = (int)ReadUi("HUDMainMenu/_HSF+TgtPrmSet", -1);
		if (cur >= 0 && cur < kPrmCount)
		{
			int f;
			b.Num(tp + "/_tx", cur == 0 ? 0 : WidgetMove(nm, "MoveX", cur, f) * ScaleOf(nm));
			b.Num(tp + "/_ty", cur == 0 ? 0 : WidgetMove(nm, "MoveY", cur, f) * ScaleOf(nm));
		}
	}
	b.Num(tp + "/_edx", 0);
	b.Num(tp + "/_edy", 0);
}

static void PushVis(LiveBatch &b, int i, int &nextSlot)
{
	const WidgetInfo &w = g_widgets[i];
	std::string tp = TilePath(w.name);
	std::vector<int> chain = ChainOf(i);
	bool script = false;
	for (size_t L = 0; L < chain.size(); L++)
	{
		const std::string &name = g_widgets[chain[L]].name;
		VisVals v = VisOf(g_skin, name);
		std::string l = std::to_string(L);
		b.Num(tp + "/_xe" + l, v.e);
		b.Num(tp + "/_xo" + l, v.o);
		b.Num(tp + "/_xf" + l, v.f);
		b.Num(tp + "/_xw" + l, v.w);
		b.Num(tp + "/_xg" + l, v.chg);
		b.Num(tp + "/_xb" + l, v.bel);
		b.Num(tp + "/_xt" + l, v.belT);
		b.Num(tp + "/_xu" + l, v.abv);
		b.Num(tp + "/_xv" + l, v.abvT);
		for (int k = 0; k < 9; k++) b.Num(tp + "/_xs" + l + "_" + std::to_string(k), v.s[k]);
		for (int k = 0; k < 5; k++) b.Num(tp + "/_xh" + l + "_" + std::to_string(k), v.h[k]);
		if (HideDelayOf(name) > 0) script = true;
	}
	b.Num(tp + "/_hd", HideDelayOf(w.name) * 1000.0);
	if (script && ReadUi(tp + "/_ri", -1) < 0)
	{
		if (nextSlot < SlotCap(nextSlot))
		{
			b.Str(kSkinTiles + "HSFRegH/_h" + std::to_string(nextSlot), "|" + w.name);
			b.Num(tp + "/_ri", nextSlot);
			nextSlot++;
			b.Num(kSkinTiles + "HSFReg/_hn", nextSlot);
		}
		else
		{
			script = false;
			Log("live: %s - all %d hide-delay slots are used, it hides at once", w.name.c_str(), SlotCap(0));
		}
	}
	b.Num(tp + "/_xc", script ? 1 : 0);
	if (i < SlotCap(i))
	{
		const char *pre = VisOf(g_skin, w.name).e == 0 ? "!" : IniEquals(w.type, "Rect") ? "~" : "|";
		b.Str(kSkinTiles + "HSFEd/_w" + std::to_string(i), pre + w.name);
	}
}

// ---------------------------------------------------------------- live colours
// Every coloured tile reads its colour from traits on itself: _<slot>1r .. _<slot>1a (the colour, or the "if"
// colour of "A if COND else B") and _<slot>2r .. _<slot>2a (the "else" colour). Generated/colours.txt, written
// while the HUD is built, says which tiles take which skin key: widget|tile|count|slot|which|key|part|default.
struct ColEntry
{
	std::string w, rel, slot, which, key, part, def;
	int count = 1;
};
static std::vector<ColEntry> g_cols;
static std::set<std::string> g_colKeys;		// "widget|key", lower case
static std::set<std::string> g_colPal;		// palette names, lower case
static unsigned g_colLastPush = 0;
static bool g_pickOpen = false;

static std::string Lower(std::string s)
{
	for (auto &ch : s) ch = (char)tolower((unsigned char)ch);
	return s;
}

// ---------------------------------------------------------------- what the HUD shows now (load-perf)
// g_pushed: every key as the HUD has it - the skin it was built from (TakeBuiltSnapshot), then each push copies the
// keys it applied (a widget's section, a colour key, the palette, the [Stock.*] / [Foreign.*] sections, or all of
// g_skin after a full push). F11 compares skin.ini with it and pushes only what differs (CheckReread). Keys that
// cannot change live stay as built here, so F11 finds them again - harmless: their widget is skipped again.

static void PushedAll()
{
	g_pushed.Build(g_skin);
	g_pushedOk = true;
	g_pushedSkin = g_skinName;
}

// the keys of every section whose (lower-case) name passes `want`, copied from g_skin
template <class F> static void PushedSections(F want)
{
	if (!g_pushedOk) return;
	for (auto it = g_pushed.kv.begin(); it != g_pushed.kv.end();)
	{
		size_t cut = it->first.find('\x1f');
		if (want(it->first.substr(0, cut))) it = g_pushed.kv.erase(it);
		else ++it;
	}
	for (const IniLine &l : g_skin.lines)
		if (l.kind == IniLine::kKey && want(Lower(l.section))) g_pushed.kv.emplace(IniIndex::Key(l.section, l.key), l.value);
}

static void PushedSection(const std::string &section)
{
	std::string low = Lower(section);
	PushedSections([&](const std::string &s) { return s == low; });
}

static void PushedKey(const std::string &section, const std::string &key)
{
	if (!g_pushedOk) return;
	std::string k = IniIndex::Key(section, key);
	g_pushed.kv.erase(k);
	for (const IniLine &l : g_skin.lines)
		if (l.kind == IniLine::kKey && IniEquals(l.section, section) && IniEquals(l.key, key))
		{
			g_pushed.kv.emplace(k, l.value);
			break;
		}
}

static std::string TrimStr(const std::string &s)
{
	size_t a = 0, b = s.size();
	while (a < b && isspace((unsigned char)s[a])) a++;
	while (b > a && isspace((unsigned char)s[b - 1])) b--;
	return s.substr(a, b - a);
}

static void LoadColourRegistry()
{
	g_cols.clear();
	std::string text;
	if (!ReadWholeFile(g_root + "Data\\Config\\FORESKIN\\Generated\\colours.txt", text))
	{
		Log("colours: Generated/colours.txt not found - colours change after a restart only");
		return;
	}
	size_t pos = 0;
	while (pos < text.size())
	{
		size_t end = text.find('\n', pos);
		if (end == std::string::npos) end = text.size();
		std::string line = TrimStr(text.substr(pos, end - pos));
		pos = end + 1;
		if (line.empty() || line[0] == '#') continue;
		std::vector<std::string> f;
		size_t a = 0;
		while (true)
		{
			size_t b = line.find('|', a);
			f.push_back(line.substr(a, b == std::string::npos ? std::string::npos : b - a));
			if (b == std::string::npos) break;
			a = b + 1;
		}
		if (f.size() < 8) continue;
		ColEntry e;
		e.w = f[0];
		e.rel = f[1];
		e.count = atoi(f[2].c_str());
		e.slot = f[3];
		e.which = f[4];
		e.key = f[5];
		e.part = f[6];
		e.def = f[7] == "-" ? "" : f[7];
		if (e.count < 1) e.count = 1;
		g_cols.push_back(e);
	}
	Log("colours: %u colour slots registered", (unsigned)g_cols.size());
}

static bool HasColourKey(const std::string &w, const std::string &key)
{
	for (auto &e : g_cols)
		if (IniEquals(e.w, w) && IniEquals(e.key, key)) return true;
	return false;
}

// "A if COND else B" -> x = A, y = B, cond; anything else -> x = y = the text.
static void SplitIf(const std::string &spec, std::string &x, std::string &y, std::string &cond)
{
	std::string l = Lower(spec);
	size_t i = l.find(" if "), e = l.find(" else ");
	if (i != std::string::npos && e != std::string::npos && e > i + 4)
	{
		x = TrimStr(spec.substr(0, i));
		cond = TrimStr(spec.substr(i + 4, e - i - 4));
		y = TrimStr(spec.substr(e + 6));
	}
	else
	{
		x = y = TrimStr(spec);
		cond.clear();
	}
}

// Bar.gek: a Fill is a gradient when it has '>' inside and no "if".
static bool IsGradient(const std::string &spec)
{
	size_t g = spec.find('>');
	return g != std::string::npos && g > 0 && g + 1 < spec.size() && Lower(spec).find(" if ") == std::string::npos;
}

static std::string PartOf(const std::string &spec, const std::string &part)
{
	if (part == "all" || !IsGradient(spec)) return spec;
	size_t g = spec.find('>');
	return TrimStr(part == "B" ? spec.substr(g + 1) : spec.substr(0, g));
}

// The game's HUD colour (uHUDColor, read into _HSF+HudR/G/B by DxHud.gek) - for the swatches only.
static float g_hudRGB[3] = {255, 182, 66};

// Color.gek: "r,g,b[,a]" (0-255, alpha 255 when left out), @PaletteName, or HUD[,a] = the game's HUD colour
// (live in the HUD: it follows the game's setting, e.g. a TTW wasteland switch). *game says which it was.
static int g_palFile = 0;	// the file whose colour key is being read (set by the callers that know the widget)
static const SkinFile *g_palSkin = &g_skin;	// whose palette: g_built while ColShapeSame reads a colour of the HUD as it was built
static std::string PaletteGet(const std::string &name)
{
	std::string v = g_palSkin->GetIn(0, "Palette", name);
	if (v.empty() && g_palFile > 0) v = g_palSkin->GetIn(g_palFile, "Palette", name);
	if (v.empty()) v = g_palSkin->Get("Palette", name);
	return v;
}

// What of a colour is a live link of the HUD, set when it is built (Color.gek): r g b to the game's HUD colour, or to a
// colour option's channels (alpha too, when the colour has none of its own).
struct ColLink
{
	bool rgb = false, alpha = false;
	std::string opt;	// the option's name, small letters; empty with rgb = the HUD colour
	bool operator==(const ColLink &o) const { return rgb == o.rgb && alpha == o.alpha && opt == o.opt; }
};

static bool OptColorGet(const std::string &name, std::string &out);	// a colour option's value (@Opt.Name), below
static std::vector<std::pair<std::string, std::string>> OptColorList();	// the colour options: name, value
static bool ParseRGBA(const std::string &text, float out[4], int depth = 0, ColLink *link = nullptr)
{
	std::string t = TrimStr(text);
	if (link) *link = ColLink();
	if (t.empty()) return false;
	if (t[0] == '@')
	{
		if (depth > 2) return false;
		std::string v;
		if (t.size() > 5 && IniEquals(t.substr(1, 4), "Opt."))
		{
			// @Opt.Name or @Opt.Name,alpha: the player's colour option
			std::string rest = t.substr(5), name = rest, a;
			size_t cm = rest.find(',');
			if (cm != std::string::npos)
			{
				name = rest.substr(0, cm);
				a = TrimStr(rest.substr(cm + 1));
			}
			if (!OptColorGet(TrimStr(name), v) || !ParseRGBA(v, out, depth + 1)) return false;
			if (!a.empty()) out[3] = (float)atof(a.c_str());
			if (link)
			{
				link->rgb = true;
				link->alpha = a.empty();
				link->opt = Lower(TrimStr(name));
			}
			return true;
		}
		// (1.4.1) @Name,alpha: the palette colour with its own alpha
		std::string pn = t.substr(1), pa;
		size_t pc = pn.find(',');
		if (pc != std::string::npos)
		{
			pa = TrimStr(pn.substr(pc + 1));
			pn = pn.substr(0, pc);
		}
		v = PaletteGet(TrimStr(pn));
		if (v.empty() || !ParseRGBA(v, out, depth + 1, link)) return false;
		if (!pa.empty())
		{
			// (a number only: "@A,0 > @B,215 by VALUE" is no plain colour)
			char *end = nullptr;
			out[3] = (float)strtod(pa.c_str(), &end);
			if (!end || *end) return false;
			if (link) link->alpha = false;
		}
		return true;
	}
	if (t.size() >= 3 && IniEquals(t.substr(0, 3), "HUD") && (t.size() == 3 || t[3] == ',' || isspace((unsigned char)t[3])))
	{
		std::string rest = TrimStr(t.substr(3));
		if (!rest.empty() && rest[0] == ',') rest = TrimStr(rest.substr(1));
		float a = 255.0f;
		if (!rest.empty())
		{
			char *end = nullptr;
			double v = strtod(rest.c_str(), &end);
			if (!end || *end) return false;
			a = (float)v;
		}
		for (int k = 0; k < 3; k++) out[k] = g_hudRGB[k];
		out[3] = a;
		if (link) link->rgb = true;
		return true;
	}
	std::vector<float> n;
	std::string cur;
	auto flush = [&]() -> bool {
		if (cur.empty()) return true;
		char *end = nullptr;
		double v = strtod(cur.c_str(), &end);
		if (!end || *end) return false;
		n.push_back((float)v);
		cur.clear();
		return true;
	};
	for (char ch : t)
	{
		if (ch == ',' || isspace((unsigned char)ch))
		{
			if (!flush()) return false;
		}
		else
			cur += ch;
	}
	if (!flush() || n.size() < 3) return false;
	for (int k = 0; k < 4; k++) out[k] = k < (int)n.size() ? n[k] : 255.0f;
	return true;
}

static std::string EffSpec(const SkinFile &f, const ColEntry &e)
{
	std::string s = f.Get(e.w, e.key);
	return s.empty() ? e.def : s;
}

// Same structure as when the HUD was built? (A new condition, a gradient where there was none, or a key that
// was empty and now is not, all need a restart.)
static bool ColShapeSame(const ColEntry &e)
{
	std::string b = EffSpec(g_skin, e);
	if (!g_builtTaken) return !b.empty();
	std::string a = EffSpec(g_built, e);
	if (a.empty() != b.empty()) return false;
	if (b.empty()) return true;
	if (e.part == "all" && IsGradient(b) && !IsGradient(a)) return false;
	g_palFile = g_skin.FileOf(e.w);
	std::string xa, ya, ca, xb, yb, cb;
	SplitIf(PartOf(a, e.part), xa, ya, ca);
	SplitIf(PartOf(b, e.part), xb, yb, cb);
	if (!IniEquals(ca, cb)) return false;
	float t[4];
	ColLink gxa, gya, gxb, gyb;
	g_palSkin = &g_built;	// what "@Name" was when the HUD was built
	bool pa = ParseRGBA(xa, t, 0, &gxa) && ParseRGBA(ya, t, 0, &gya);
	g_palSkin = &g_skin;
	if (!pa) return false;	// not a plain colour then ("... by VALUE", an unknown name)
	if (!ParseRGBA(xb, t, 0, &gxb) || !ParseRGBA(yb, t, 0, &gyb)) return false;
	return gxa == gxb && gya == gyb;	// the HUD colour and colour options are live links, set when the HUD is built
}

static bool ColKeyLive(const std::string &w, const std::string &key)
{
	bool any = false;
	for (auto &e : g_cols)
		if (IniEquals(e.w, w) && IniEquals(e.key, key))
		{
			any = true;
			if (!ColShapeSame(e)) return false;
		}
	return any;
}

// Does a colour text name this palette entry, itself or through another entry?
static bool UsesPalette(const std::string &spec, const std::string &name, int depth = 0)
{
	std::string l = Lower(spec), n = Lower(name);
	for (size_t p = l.find('@'); p != std::string::npos; p = l.find('@', p + 1))
	{
		size_t e = p + 1;
		while (e < l.size() && (isalnum((unsigned char)l[e]) || l[e] == '_' || l[e] == '.')) e++;
		std::string x = l.substr(p + 1, e - p - 1);
		if (x == n) return true;
		if (depth < 2 && x.compare(0, 4, "opt.") != 0 && UsesPalette(PaletteGet(x), name, depth + 1)) return true;
	}
	return false;
}

// A palette entry changed: do all colours that use it follow live? (Not one that was numbers and is a link now, and not
// "A > B by VALUE", which has the numbers built in.)
static bool PaletteKeyLive(const std::string &name)
{
	for (auto &e : g_cols)
	{
		g_palFile = g_skin.FileOf(e.w);
		if (UsesPalette(EffSpec(g_skin, e), name) && !ColShapeSame(e) && UiExists(TilePath(e.w))) return false;
	}
	for (const IniLine &l : g_skin.lines)
		if (l.kind == IniLine::kKey && l.value.find('@') != std::string::npos && Lower(l.value).find(" by ") != std::string::npos &&
			!IniEquals(l.section, "Palette") && !HasColourKey(l.section, l.key) && UsesPalette(l.value, name) && UiExists(TilePath(l.section)))
			return false;
	return true;
}

static bool PushColour(LiveBatch &b, const ColEntry &e)
{
	std::string spec = EffSpec(g_skin, e);
	if (spec.empty() || !ColShapeSame(e)) return false;
	g_palFile = g_skin.FileOf(e.w);
	std::string x, y, cond;
	SplitIf(PartOf(spec, e.part), x, y, cond);
	float c1[4], c2[4];
	ColLink g1, g2;
	if (!ParseRGBA(x, c1, 0, &g1)) return false;
	if (e.which == "12" && !ParseRGBA(y, c2, 0, &g2)) return false;
	static const char *cn[4] = {"r", "g", "b", "a"};
	for (int i = 0; i < e.count; i++)
	{
		std::string rel = e.rel;
		size_t h = rel.find('#');
		if (h != std::string::npos) rel = rel.substr(0, h) + std::to_string(i) + rel.substr(h + 1);
		std::string p = TilePath(e.w) + "/" + rel + "/_" + e.slot;
		for (int k = 0; k < 4; k++)
		{
			// links of the HUD (the game's HUD colour, a colour option) stay links: a number written there would cut them
			bool l1 = k < 3 ? g1.rgb : g1.alpha, l2 = k < 3 ? g2.rgb : g2.alpha;
			if (e.which == "12")
			{
				if (!l1) b.Num(p + "1" + cn[k], c1[k]);
				if (!l2) b.Num(p + "2" + cn[k], c2[k]);
			}
			else if (!l1)
				b.Num(p + e.which + cn[k], c1[k]);
		}
	}
	return true;
}

static void QueueColour(const std::string &section, const std::string &key)
{
	if (IniEquals(section, "Palette"))
	{
		g_colPal.insert(Lower(key));
		g_stockPush = true;	// [Stock.*] Color=@Name
	}
	else if (HasColourKey(section, key))
		g_colKeys.insert(Lower(section) + "|" + Lower(key));
}

static void PushQueuedColours(bool all)
{
	if (!all && g_colKeys.empty() && g_colPal.empty()) return;
	LiveBatch b;
	unsigned n = 0;
	for (auto &e : g_cols)
	{
		bool want = all || g_colKeys.count(Lower(e.w) + "|" + Lower(e.key)) > 0;
		if (!want && !g_colPal.empty())
		{
			std::string spec = Lower(EffSpec(g_skin, e));
			for (auto &p : g_colPal)
				if (spec.find("@" + p) != std::string::npos) want = true;
		}
		if (!want || !UiExists(TilePath(e.w))) continue;
		if (PushColour(b, e)) n++;
	}
	if (!all)
	{
		for (auto &wk : g_colKeys)
		{
			size_t bar = wk.find('|');
			PushedKey(wk.substr(0, bar), wk.substr(bar + 1));
		}
		for (auto &pn : g_colPal) PushedKey("Palette", pn);
	}
	g_colKeys.clear();
	g_colPal.clear();
	g_colLastPush = g_loopCount;
	if (n) b.Run(all ? "all colours" : "colours");
}

// ---------------------------------------------------------------- live fonts, text size, alignment, textures
// These are plain traits on existing tiles (T / S text tiles, compass letters L# / LS#, Image, Ov, O#), so the
// editor sets them directly. Same rules as Text.gek / Compass.gek / Tex.gek.
static std::string g_fontNames[9];
static std::map<std::string, bool> g_looseTex;

static std::string ReadString(void *expr)
{
	if (!expr || !g_script) return std::string();
	NVSEElement res = {};
	if (!g_script->CallFunction(expr, Player(), nullptr, &res, 0) || res.type != 3 || !res.str) return std::string();
	std::string s(res.str);
	((void (__cdecl *)(void *))0x00401030)((void *)res.str);	// FormHeap_Free: the text is a copy made for the caller
	return s;
}

static std::string ReadUiText(const std::string &path)
{
	if (!g_script) return std::string();
	return ReadString(CachedExpr("GetUIString \"" + path + "\""));
}

// The font files the game loaded (sFontFile_N in Fallout.ini), read once in the main loop.
static void ReadFontNames()
{
	static bool done = false;
	if (done || !g_script) return;
	done = true;
	for (int n = 1; n <= 8; n++)
	{
		std::string s = ReadString(CachedExpr("GetStringIniSetting \"sFontFile_" + std::to_string(n) + ":Fonts\""));
		if (n == 1 && s.empty())
		{
			Log("font names: GetStringIniSetting gave nothing - showing the standard names");
			break;
		}
		size_t sl = s.find_last_of("\\/");
		if (sl != std::string::npos) s = s.substr(sl + 1);
		if (s.size() > 4 && Lower(s.substr(s.size() - 4)) == ".fnt") s = s.substr(0, s.size() - 4);
		g_fontNames[n] = s;
	}
}

static std::string FontName(int n)
{
	static const char *std8[8] = {"Glow_Monofonto_Large", "Monofonto_Large", "Glow_Monofonto_Medium", "Monofonto_VeryLarge02_Dialogs2",
		"Fixedsys_Comp_uniform_width", "Glow_Monofonto_VL_dialogs", "Baked-in_Monofonto_Large", "Glow_Futura_Caps_Large"};
	if (n >= 1 && n <= 8) return g_fontNames[n].empty() ? std::string(std8[n - 1]) : g_fontNames[n];
	if (n == 27) return "Bender (EFT skin, Latin letters only)";
	if (n == 28) return "Bender Bold (EFT skin, Latin letters only)";
	return "font " + std::to_string(n);
}

static std::string ExpandOpts(const std::string &s);

// A Font= value as the game builds it. (1.4.1) [Opt.Name] first (the EFT skin's Font=[Opt.FontText] - IniGet.gek
// fills it in), else it read as 3 and every live push turned the skin's texts into game font 3. Kept a moment per
// value: a push of the whole skin asks it for every text and ExpandOpts reads all options.
static std::string ExpandMemo(const std::string &raw)
{
	static DWORD at = 0;
	static std::map<std::string, std::string> memo;
	if (raw.find("[Opt.") == std::string::npos) return raw;
	DWORD now = GetTickCount();
	if (now - at > 250)
	{
		memo.clear();
		at = now;
	}
	auto it = memo.find(raw);
	return it != memo.end() ? it->second : (memo[raw] = ExpandOpts(raw));
}

static int FontOf(const std::string &raw)
{
	std::string v = ExpandMemo(raw);
	if (IniEquals(TrimStr(v), "VUI"))
	{
		double vf = ReadUi(kSkinTiles + "HSFVui/_vf", 0);
		return vf > 0 ? (int)vf : 3;
	}
	int n = atoi(v.c_str());
	return (n >= 1 && n <= 30) ? n : 3;
}

// (1.4.1) [Fonts] Fit<n> of the widget's own ini (FontFit.gek): a game font 1..8 drawn smaller in a skin made for another
// font, when the size comes from Size= (as Text.gek)
static void MeasureFontCaps();

static double FontFitOf(int file, int font)
{
	if (font < 1 || font > 8) return 1;	// (only the game's own fonts, as Text.gek)
	std::string v = g_skin.GetIn(file, "Fonts", "Fit" + std::to_string(font));
	double k = v.empty() ? 0 : atof(v.c_str());
	if (k > 0) return k;
	// (1.4.1) automatic: [Fonts] Design=<the font the skin was made for>, cap heights measured (FontFit.gek does the same)
	std::string d = g_skin.GetIn(file, "Fonts", "Design");
	int design = d.empty() ? 0 : atoi(d.c_str());
	if (design < 1 || design >= 90 || design == font) return 1;
	MeasureFontCaps();
	return g_fontCap[design] > 0 && g_fontCap[font] > 0 ? g_fontCap[design] / g_fontCap[font] : 1;
}

static std::string FontPreview(const std::string &cur);
static void FontComboItems(const std::string &sec, const char *key, const std::string &cur);

static double TextZoomOf(const std::string &w)
{
	double sc = ScaleOf(w);
	std::string sz = GetX(w, "Size"), zm = GetX(w, "Zoom");
	double size = sz.empty() ? 0 : atof(sz.c_str());
	if (size > 0) return size * sc / 0.19048;
	double z = zm.empty() ? 0 : atof(zm.c_str());
	return z > 0 ? z : -1;
}

static int JustifyOf(const std::string &align)
{
	if (HasWord(align, "right")) return 4;
	if (HasWord(align, "center")) return 2;
	return 1;
}

// Tex.gek: a path inside the skin folder (or lib: for FORESKIN\lib, game: for the game's own textures), .dds added when missing.
static std::string ExpandOpts(const std::string &s);

static std::string TexPath(const std::string &spec, int file = 0)
{
	std::string s = ExpandOpts(TrimStr(spec)), base = "FORESKIN\\Skins\\" + g_skinName;
	if (file > 0 && file <= (int)g_addonNames.size()) base = "FORESKIN\\Addons\\" + g_addonNames[file - 1];
	if (Lower(s).compare(0, 4, "lib:") == 0)
	{
		base = "FORESKIN\\lib";
		s = s.substr(4);
	}
	else if (Lower(s).compare(0, 5, "game:") == 0)
	{
		base.clear();
		s = s.substr(5);
	}
	std::string cur;
	for (char ch : s + "/")
	{
		if (ch == '/' || ch == '\\')
		{
			if (!cur.empty()) base += (base.empty() ? "" : "\\") + cur;
			cur.clear();
		}
		else
			cur += ch;
	}
	if (Lower(base).find(".dds") == std::string::npos) base += ".dds";
	return base;
}

static bool TexIsLoose(const std::string &path)
{
	auto it = g_looseTex.find(path);
	if (it != g_looseTex.end()) return it->second;
	FILE *f = fopen((g_root + "Data\\Textures\\" + path).c_str(), "rb");
	if (f) fclose(f);
	g_looseTex[path] = f != nullptr;
	return f != nullptr;
}

static void PushLook(LiveBatch &b, int i)
{
	const WidgetInfo &w = g_widgets[i];
	std::string tp = TilePath(w.name);
	if (ReadUi(tp + "/_rl", 0) > 0.5)	// Rotate= built as a plain number: radians, counter-clockwise (RotRead.gek)
	{
		std::string v = GetX(w.name, "Rotate");
		if (v.empty() || IsPlainNumber(v)) b.Num(tp + "/_ra", -atof(v.c_str()) * 0.017453293);
	}
	if (IniEquals(w.type, "Text"))
	{
		if (!UiExists(tp + "/T")) return;
		bool hasS = UiExists(tp + "/S");
		// (1.5.0) MaxWidth: T and S take their zoom (and S its y) from tile M by formula - write M's zoom, not theirs
		bool hasM = UiExists(tp + "/M");
		std::string fs = g_skin.Get(w.name, "Font");
		int font = FontOf(fs);
		bool own = IsPlainNumber(ExpandMemo(fs));	// (none or VUI: no fit, as Text.gek)
		double z = TextZoomOf(w.name);
		std::string sz = GetX(w.name, "Size");
		if (z > 0 && own && !sz.empty() && atof(sz.c_str()) > 0) z *= FontFitOf(w.file, font);
		if (z <= 0) z = 100;	// Size 0 / empty: 100 = native (UIO skips 100); Text.gek now always declares <zoom>
		int j = JustifyOf(GetX(w.name, "Align"));
		for (int k = 0; k < (hasS ? 2 : 1); k++)
		{
			std::string t = tp + (k ? "/S" : "/T");
			b.Num(t + "/font", font);
			if (!hasM) b.Num(t + "/zoom", z);
			b.Num(t + "/justify", j);
		}
		if (hasM)
		{
			b.Num(tp + "/M/font", font);
			b.Num(tp + "/M/zoom", z);
			b.Num(tp + "/M/justify", j);
		}
		b.Num(tp + "/_j", j);
		if (hasS)
		{
			std::string sh = GetX(w.name, "Shadow");
			double d = (sh.empty() ? 0 : atof(sh.c_str())) * ScaleOf(w.name);
			b.Num(tp + "/S/x", d);
			if (!hasM) b.Num(tp + "/S/y", d);
			b.Num(tp + "/S/visible", d > 0 ? 1 : 0);
		}
	}
	else if (IniEquals(w.type, "CompassStrip"))
	{
		std::string ls = GetX(w.name, "LetterSize");
		double size = ls.empty() ? 0 : atof(ls.c_str());
		if (size < 1) size = 14;
		double z = size * ScaleOf(w.name) / 0.19048;
		int font = 3;
		std::string lf = g_skin.Get(w.name, "LetterFont");
		if (!lf.empty()) font = FontOf(lf);
		for (int k = 0; k < 32 && UiExists(tp + "/L" + std::to_string(k)); k++)
			for (const char *pre : {"/L", "/LS"})
			{
				std::string t = tp + pre + std::to_string(k);
				if (std::string(pre) == "/LS" && !UiExists(t)) continue;
				b.Num(t + "/font", font);
				b.Num(t + "/zoom", z);
			}
		// the distance texts have the letters' font (and a size of their own)
		for (int k = 0; k < 32 && UiExists(tp + "/D" + std::to_string(k)); k++) b.Num(tp + "/D" + std::to_string(k) + "/font", font);
	}
	else if (IniEquals(w.type, "Icon") || IniEquals(w.type, "Map"))		// (1.4.3) a Map is an Icon with a map on it
	{
		std::string tex = g_skin.Get(w.name, "Texture");
		if (!tex.empty() && UiExists(tp + "/Image")) b.Str(tp + "/Image/filename", TexPath(tex, w.file));
	}
	else if (IniEquals(w.type, "Bar") || IniEquals(w.type, "Pips"))
	{
		std::string tex = g_skin.Get(w.name, "OverlayTexture");
		std::string path = tex.empty() ? "FORESKIN\\white.dds" : TexPath(tex, w.file);
		if (IniEquals(w.type, "Bar"))
		{
			if (UiExists(tp + "/Ov")) b.Str(tp + "/Ov/filename", path);
		}
		else
			for (int k = 0; k < 60 && UiExists(tp + "/O" + std::to_string(k)); k++) b.Str(tp + "/O" + std::to_string(k) + "/filename", path);
	}
}

static bool LookKeyLive(const std::string &w, const std::string &k)
{
	std::string type = g_skin.Get(w, "Widget"), tp = TilePath(w);
	if (IniEquals(type, "Text"))
	{
		if (IniEquals(k, "Font")) return UiExists(tp + "/T");
		// (a plate or a rule is built for one side)
		if (IniEquals(k, "Align")) return UiExists(tp + "/T") && !UiExists(tp + "/P") && !UiExists(tp + "/RL");
		if (IniEquals(k, "Size") || IniEquals(k, "Zoom")) return UiExists(tp + "/T");
		if (IniEquals(k, "Shadow")) return UiExists(tp + "/S");
	}
	if (IniEquals(type, "CompassStrip") && (IniEquals(k, "LetterSize") || IniEquals(k, "LetterFont"))) return UiExists(tp + "/L0");
	if ((IniEquals(type, "Icon") || IniEquals(type, "Map")) && IniEquals(k, "Texture")) return UiExists(tp + "/Image") && !g_skin.Get(w, "Texture").empty();
	if (IniEquals(type, "Bar") && IniEquals(k, "OverlayTexture")) return UiExists(tp + "/Ov");
	if (IniEquals(type, "Pips") && IniEquals(k, "OverlayTexture")) return UiExists(tp + "/O0");
	// Rotate= (RotRead.gek): built with a plain number it has a plain _ra and _rl 1 - another number goes in live
	if (IniEquals(k, "Rotate") && ReadUi(tp + "/_rl", 0) > 0.5)
	{
		std::string v = g_skin.Get(w, "Rotate");
		return v.empty() || IsPlainNumber(v);
	}
	return false;
}

// Fades (Frame.gek / FadeTick.gek): _fc channel index, _fi/_fo fade times in ms, _fz on, _di FadeTick slot.
static double SecondsKey(const std::string &w, const char *key)
{
	std::string v = GetX(w, key);
	double d = v.empty() ? 0 : atof(v.c_str());
	return d > 0 ? d : 0;
}

static void PushFade(LiveBatch &b, int i, int &nextFade)
{
	const WidgetInfo &w = g_widgets[i];
	std::string tp = TilePath(w.name);
	if (ReadUi(tp + "/_fc", -1) < 0) return;
	double fi = SecondsKey(w.name, "FadeIn") * 1000.0, fo = SecondsKey(w.name, "FadeOut") * 1000.0;
	bool on = fi + fo > 0;
	b.Num(tp + "/_fi", fi);
	b.Num(tp + "/_fo", fo);
	if (on && ReadUi(tp + "/_di", -1) < 0)
	{
		if (nextFade < SlotCap(nextFade))
		{
			b.Str(kSkinTiles + "HSFRegD/_d" + std::to_string(nextFade), "|" + w.name);
			b.Num(tp + "/_di", nextFade);
			nextFade++;
			b.Num(kSkinTiles + "HSFReg/_dn", nextFade);
		}
		else
			on = false;
	}
	b.Num(tp + "/_fz", on ? 1 : 0);
}

// ---------------------------------------------------------------- live sizes (Layout.gek)
static const struct { const char *type, *key; bool thickness; } kSizeKeys[] = {
	{"Bar", "Size", false}, {"Bar", "Outline", true}, {"Bar", "Frame", true}, {"Bar", "Recess", true}, {"Bar", "Shadow", true},
	{"Bar", "OverlayEdge", true}, {"Pips", "PipSize", false}, {"Pips", "Gap", false}, {"Pips", "Shadow", true},
	{"Pips", "OverlayMin", false}, {"Icon", "Size", false}, {"Map", "Size", false}, {"Rect", "Size", false},
	{"CompassStrip", "Width", false}, {"CompassStrip", "Height", false}, {"CompassStrip", "Fov", false},
	{"CompassStrip", "LineY", false}, {"CompassStrip", "LineWidth", true}, {"CompassStrip", "CapHeight", true},
	{"CompassStrip", "TickSize", true}, {"CompassStrip", "LetterY", false}, {"CompassStrip", "MarkerSize", false},
	{"CompassStrip", "MarkerY", false}, {"CompassStrip", "DistanceX", false}, {"CompassStrip", "DistanceY", false},
	{"CompassStrip", "DistanceSize", true}, {"CompassStrip", "DistanceSpacing", false}, {"CompassStrip", "Shadow", true},
	{"CompassStrip", "CenterX", false}, {"CompassStrip", "StripY", false}, {"CompassStrip", "StripHeight", false},
	{"CompassStrip", "MarkerPeopleSize", false}, {"CompassStrip", "MarkerPeopleY", false},
};
static std::set<int> g_layoutWidgets;

static int SizeKeyIndex(const std::string &type, const std::string &key)
{
	for (int i = 0; i < (int)(sizeof(kSizeKeys) / sizeof(kSizeKeys[0])); i++)
		if (IniEquals(type, kSizeKeys[i].type) && IniEquals(key, kSizeKeys[i].key)) return i;
	return -1;
}

// "something" for a thickness: every number in it above 0 (TickSize is WxH)
static bool HasThickness(const std::string &v)
{
	if (v.empty()) return false;
	bool any = false;
	std::string cur;
	for (char ch : v + "x")
	{
		if (ch == 'x' || ch == 'X')
		{
			if (atof(cur.c_str()) <= 0) return false;
			any = true;
			cur.clear();
		}
		else
			cur += ch;
	}
	return any;
}

// A size can change live when the tiles it needs exist: a layer that had thickness 0 when the game started
// was never made, and FitTo plates size themselves.
static bool SizeKeyLive(const std::string &w, const std::string &key)
{
	std::string type = g_skin.Get(w, "Widget");
	int k = SizeKeyIndex(type, key);
	if (k < 0 || !UiExists(TilePath(w))) return false;
	if (IniEquals(type, "Rect") && !g_skin.Get(w, "FitTo").empty()) return false;
	if (IniEquals(key, "Size"))
	{
		// a box that grows and an Icon with Fill= have their size built in (Layout.gek leaves them alone), and a size
		// that is not WxH builds no widget at all
		double sw = 0, sh = 0;
		SizeWH(GetX(w, key), sw, sh);
		if (sw <= 0 || sh <= 0 || ReadUi(TilePath(w) + "/_grk") > 0.5 || UiExists(TilePath(w) + "/FC")) return false;
		// a sprite sheet (one tile F0, zoomed) keeps the shape of its frames (FlipSheet.gek)
		if (UiExists(TilePath(w) + "/F0") && ReadUi(TilePath(w) + "/F0/zoom", -1) > 0)
		{
			double bw = 0, bh = 0;
			SizeWH(ExpandMemo(g_built.Get(w, "Size")), bw, bh);
			if (bw > 0 && bh > 0 && fabs(sw * bh - sh * bw) > 0.02 * sw * bh) return false;
		}
	}
	if (kSizeKeys[k].thickness && g_builtTaken && HasThickness(g_built.Get(w, key)) != HasThickness(g_skin.Get(w, key))) return false;
	return true;
}

static void QueueLayout(const std::string &section, const std::string &key)
{
	for (int i = 0; i < (int)g_widgets.size(); i++)
		if (IniEquals(g_widgets[i].name, section) && SizeKeyIndex(g_widgets[i].type, key) >= 0) g_layoutWidgets.insert(i);
}

static void RunLayouts(const std::set<int> &which, bool all)
{
	std::vector<std::string> calls;
	for (int i = 0; i < (int)g_widgets.size(); i++)
	{
		if (!all && !which.count(i)) continue;
		const WidgetInfo &w = g_widgets[i];
		bool sized = false;
		for (auto &k : kSizeKeys)
			if (IniEquals(w.type, k.type)) sized = true;
		if (!sized || !SameShape(i)) continue;
		if (w.file > 0 && w.file <= (int)g_addonNames.size())
		{
			// Layout.gek reads the scale from HSF_Skin/_sc: the addon's for this call, then the skin's again
			std::string scp = "\tSetUIFloat \"" + kSkinTiles + "_sc\" ";
			calls.push_back(scp + ScriptNum(ScaleOf(w.name)) + "\n\tCall rHSFL \"FORESKIN/Addons/" + g_addonNames[w.file - 1] + "/addon\" \"" + w.name + "\"\n" +
				scp + ScriptNum(SkinScale()) + "\n");
		}
		else if (SkinScaled(w.name))
		{
			// a skin widget with its own Scale= (Loader.gek): its scale for this call, then the skin's again
			std::string scp = "\tSetUIFloat \"" + kSkinTiles + "_sc\" ";
			calls.push_back(scp + ScriptNum(ScaleOf(w.name)) + "\n\tCall rHSFL \"FORESKIN/Skins/" + g_skinName + "/skin\" \"" + w.name + "\"\n" +
				scp + ScriptNum(SkinScale()) + "\n");
		}
		else
			calls.push_back("\tCall rHSFL \"FORESKIN/Skins/" + g_skinName + "/skin\" \"" + w.name + "\"\n");
	}
	size_t i = 0;
	unsigned parts = 0;
	while (i < calls.size())
	{
		std::string body = "\tref rHSFL\n\trHSFL = CompileScript \"FORESKIN\\Layout.gek\"\n";
		for (int n = 0; n < 20 && i < calls.size(); n++) body += calls[i++];
		void *sc = Snippet(body.c_str());
		parts++;
		if (!sc || !RunScript(sc)) Log("layout: a part failed (%s)", sc ? "run" : "compile");
	}
	if (!calls.empty()) Log("layout: %u widgets resized in %u parts", (unsigned)calls.size(), parts);
}

static bool IsLiveKey(const std::string &k)
{
	static const char *keys[] = {"X", "Y", "Anchor", "Pivot", "Enabled", "Immersive", "ShowOn", "HideOn", "ChangedFor", "HideDelay", "ShowWhen", "FadeIn", "FadeOut", "ShowBelow", "ShowAbove"};
	for (auto *x : keys)
		if (IniEquals(k, x)) return true;
	return false;
}

static void ComputeRestart()
{
	g_restart.clear();
	if (!g_builtTaken || !g_skin.loaded) return;
	// (hashed: with skin + addons ~3200 keys the old pairwise search and line-by-line Get took ~70 ms a save)
	std::vector<std::pair<std::string, std::string>> seen;
	std::unordered_set<std::string> seenKeys;
	auto add = [&](const SkinFile &f) {
		for (const IniLine &l : f.lines)
		{
			if (l.kind != IniLine::kKey) continue;
			if (seenKeys.insert(IniIndex::Key(l.section, l.key)).second) seen.emplace_back(l.section, l.key);
		}
	};
	add(g_built);
	add(g_skin);
	IniIndex built, now;
	built.Build(g_built);
	now.Build(g_skin);
	std::vector<std::string> newOnes;
	for (auto &sk : seen)
	{
		std::string a = built.Get(sk.first, sk.second), b = now.Get(sk.first, sk.second);
		if (a == b) continue;
		bool wasWidget = !built.Get(sk.first, "Widget").empty(), isWidget = !now.Get(sk.first, "Widget").empty();
		if (wasWidget && !isWidget) continue;	// removed: ApplyLive hides it
		if (isWidget && !wasWidget)
		{
			bool dup = false;
			for (auto &n : newOnes)
				if (IniEquals(n, sk.first)) dup = true;
			if (!dup)
			{
				newOnes.push_back(sk.first);
				g_restart.push_back(sk.first + ": new widget");
			}
			continue;
		}
		bool widget = isWidget && wasWidget;
		bool live = widget && IsLiveKey(sk.second) && UiExists(TilePath(sk.first));
		if (live && (IniEquals(sk.second, "X") || IniEquals(sk.second, "Y")))
		{
			std::string v = b.empty() ? "0" : b;
			bool builtPlain = ReadUi(TilePath(sk.first) + (IniEquals(sk.second, "X") ? "/_lx" : "/_ly")) > 0.5;
			double n;
			live = (IsPlainNumber(v) && builtPlain) ||
				(!IsPlainNumber(v) && !builtPlain && FormulaNudge(v, a.empty() ? "0" : a, ScaleOf(sk.first), n));
		}
		if (live && IniEquals(sk.second, "ShowWhen")) live = b.empty();
		if (live && (IniEquals(sk.second, "ShowBelow") || IniEquals(sk.second, "ShowAbove")))
			live = ReadUi(TilePath(sk.first) + "/_vh") > 0.5;
		if (!live && widget && HasColourKey(sk.first, sk.second)) live = ColKeyLive(sk.first, sk.second);
		if (!live && widget && LookKeyLive(sk.first, sk.second)) live = true;
		if (!live && widget && SizeKeyLive(sk.first, sk.second)) live = true;
		if (IniEquals(sk.first, "Palette")) live = PaletteKeyLive(sk.second);
		if (IsStockSection(sk.first)) live = true;	// StockStyle.gek applies them while the game runs
		if (IsForeignSection(sk.first)) live = true;	// Foreign.gek too
		if (!live && widget && IsMoveKey(sk.second) && ReadUi(TilePath(sk.first) + "/_tw") > 0.5) live = true;
		if (IniEquals(sk.first, "Skin") && (IniEquals(sk.second, "Name") || IniEquals(sk.second, "Author") ||
			IniEquals(sk.second, "Version") || IniEquals(sk.second, "Api")))
			live = true;
		if (!live) g_restart.push_back(sk.first + ": " + sk.second);
	}
}

// Push widget i and everything inside it (or every widget).
static void ApplyLive(const std::set<int> &roots, bool all, const char *what)
{
	if (g_widgets.empty()) return;
	std::vector<char> pick(g_widgets.size(), all ? 1 : 0);
	for (int r : roots)
		if (r >= 0 && r < (int)g_widgets.size()) pick[r] = 1;
	for (size_t i = 0; i < g_widgets.size(); i++)	// parents come before their children in the file
		if (g_widgets[i].parentIndex >= 0 && pick[g_widgets[i].parentIndex]) pick[i] = 1;
	BeginPosCalc();
	LiveBatch b;
	int nextSlot = (int)ReadUi(kSkinTiles + "HSFReg/_hn", 0);
	int nextFade = (int)ReadUi(kSkinTiles + "HSFReg/_dn", 0);
	unsigned n = 0, skipped = 0;
	for (size_t i = 0; i < g_widgets.size(); i++)
	{
		if (!pick[i]) continue;
		if (!SameShape((int)i))
		{
			skipped++;
			continue;
		}
		PushPos(b, (int)i);
		PushVis(b, (int)i, nextSlot);
		PushFade(b, (int)i, nextFade);
		PushLook(b, (int)i);
		n++;
		if (!all) PushedSection(g_widgets[i].name);
	}
	if (all) PushedAll();
	// widgets the HUD was built with that are gone from skin.ini now: switch them (and what is inside them) off
	if (all && g_builtTaken)
	{
		unsigned hidden = 0;
		for (size_t k = 0; k < g_builtWidgets.size(); k++)
		{
			std::string tp = TilePath(g_builtWidgets[k].name);
			if (!UiExists(tp)) continue;
			for (int x = (int)k, L = 0; x >= 0 && L < 9; L++, x = g_builtWidgets[x].parentIndex)
			{
				bool gone = true;
				for (auto &w : g_widgets)
					if (IniEquals(w.name, g_builtWidgets[x].name) && !w.type.empty()) gone = false;
				if (gone)
				{
					b.Num(tp + "/_xe" + std::to_string(L), 0);
					hidden++;
				}
			}
		}
		if (hidden) Log("live: %u removed widgets (or widgets inside them) switched off", hidden);
	}
	b.Run(what);
	if (all) PushQueuedColours(true);
	Log("live: %u widgets pushed, %u skipped (not built, or Parent / Widget changed - restart)", n, skipped);
	ComputeRestart();
	g_watchSel = -100;
}

// Once per session: what the HUD was built from. Also checks that the C++ placement maths matches the tiles.
static void TakeBuiltSnapshot()
{
	if (g_builtTaken || !g_script) return;
	if (!UiExists(kSkinTiles + "HSFReg")) return;
	// FORESKIN 1.5.0 builds the addons after the load frame (AddonDrain.gek) and sets _HSF+SysIsSkinReady to 1 when
	// every widget is there and Generated/colours.txt is complete: wait for it (missing channel = ready, as before).
	// After 30 checks (about a minute) it is taken anyway, so a start that never sets the channel still gets one.
	int &notReady = g_snapNotReady;
	if (ReadUi("HUDMainMenu/_HSF+SysIsSkinReady", 1) < 0.5 && notReady < 30)
	{
		if (notReady++ == 0) Log("built snapshot: waiting until the skin is ready (_HSF+SysIsSkinReady)");
		return;
	}
	if (notReady > 0) Log("built snapshot: skin ready after %d checks%s", notReady, notReady >= 30 ? " - not ready, taken anyway" : "");
	LoadSkin();
	if (!g_skin.loaded) return;
	g_built = g_skin;
	g_builtWidgets = g_widgets;
	g_builtTaken = true;
	TakeOptBuilt();
	g_builtSkin = g_skinName;
	g_snapGen = ReadUi(kRebuildTile + "/_g", 0);
	PushedAll();	// the HUD was just built from this skin.ini
	LoadColourRegistry();
	ReadFontNames();
	Log("built snapshot: skin %s, %u widgets", g_skinName.c_str(), (unsigned)g_widgets.size());
	// The placement check is a debug aid: every tile path it reads is compiled into an expression the first time
	// (~0.3 ms each, ~0.5 s for 179 widgets right after the first load). Only with [Debug] Verbose=1.
	if (ReadUi("HUDMainMenu/_HSF+SysVerbose", 0) < 0.5)
	{
		Log("placement check skipped ([Debug] Verbose=0)");
		return;
	}
	BeginPosCalc();
	unsigned off = 0;
	for (size_t i = 0; i < g_widgets.size(); i++)
	{
		if (!UiExists(TilePath(g_widgets[i].name)) || PlacedByTick((int)i)) continue;
		PosCalc &p = CalcPos((int)i);
		double tx = ReadUi(TilePath(g_widgets[i].name) + "/x"), ty = ReadUi(TilePath(g_widgets[i].name) + "/y");
		if ((p.lx && fabs(tx - p.x) > 0.5) || (p.ly && fabs(ty - p.y) > 0.5))
		{
			off++;
			Log("placement check %s: tile %.1f,%.1f  computed %.1f,%.1f%s", g_widgets[i].name.c_str(), tx, ty, p.x, p.y,
				p.lx && p.ly ? "" : (p.lx ? " (Y is a formula)" : " (X is a formula)"));
		}
	}
	Log("placement check: %u of %u widgets differ (a grown, stacked or prompt widget may differ, that is fine)", off, (unsigned)g_widgets.size());
}

static void *g_exReread = nullptr, *g_scRereadDone = nullptr;

// Timing (load-perf): F11 is CheckReread + the ProcessLive pass right after it in the same main loop call; the log
// line "F11 re-read: N ms" covers both. Other passes that push something log "live pass: N ms".
static double NowMs()
{
	LARGE_INTEGER f, c;
	QueryPerformanceFrequency(&f);
	QueryPerformanceCounter(&c);
	return (double)c.QuadPart * 1000.0 / (double)f.QuadPart;
}
static const char *g_timeWhat = nullptr;
static double g_timeStart = 0;

// F11 (load-perf): what differs between skin.ini (just read into g_skin) and what the HUD shows (g_pushed) is queued
// for ProcessLive like an editor change - the same calls as SetKey. Returns "" when that was done, else why every
// widget has to be pushed as before (no record yet, another skin, a widget added or removed, a key outside the
// widget / Palette / Stock / Foreign sections).
static std::string RereadQueue(const char *what)
{
	if (!g_pushedOk) return "nothing pushed yet in this session";
	if (!IniEquals(g_pushedSkin, g_skinName)) return "another skin";
	IniIndex now;
	now.Build(g_skin);
	std::vector<std::pair<std::string, std::string>> diff;	// lower case section, key
	auto add = [&](const std::string &k) {
		size_t cut = k.find('\x1f');
		diff.emplace_back(k.substr(0, cut), k.substr(cut + 1));
	};
	for (auto &kv : now.kv)	// changed or new keys
	{
		auto it = g_pushed.kv.find(kv.first);
		if (it == g_pushed.kv.end() || it->second != kv.second) add(kv.first);
	}
	for (auto &kv : g_pushed.kv)	// keys that are gone
		if (!now.kv.count(kv.first)) add(kv.first);
	if (diff.empty())
	{
		Log("%s: the skin is as the HUD shows it - nothing to push", what);
		return "";
	}
	std::set<std::string> widgets;
	for (auto &d : diff)
	{
		const std::string &sec = d.first, &key = d.second;
		bool was = !g_pushed.Get(sec, "Widget").empty(), is = !now.Get(sec, "Widget").empty();
		if (was != is) return "[" + sec + "] " + (is ? "is a new widget" : "is no widget any more");
		if (is)
		{
			QueueSection(sec);
			QueueColour(sec, key);
			QueueLayout(sec, key);
			widgets.insert(sec);
		}
		else if (sec == "palette")
			QueueColour(sec, key);
		else if (IsStockSection(sec))
			g_stockPush = true;
		else if (IsForeignSection(sec))
			g_foreignPush = true;
		else if (sec == "skin" && (key == "name" || key == "author" || key == "version" || key == "api"))
			continue;	// shown nowhere on the HUD
		else
			return "[" + sec + "] " + key + " changed";
	}
	Log("%s: %u changed key(s), %u widget(s) pushed", what, (unsigned)diff.size(), (unsigned)widgets.size());
	return "";
}

static void CheckReread()
{
	if (!g_script) return;
	if (!g_exReread)
	{
		g_exReread = CachedExpr("GetUIFloat \"HUDMainMenu/_HSF+SysReread\"");
		g_scRereadDone = Snippet("\tSetUIFloat \"HUDMainMenu/_HSF+SysReread\" 0\n");
	}
	if (ReadNumber(g_exReread, 0) < 0.5) return;
	g_timeWhat = "F11 re-read";
	g_timeStart = NowMs();
	RunScript(g_scRereadDone);
	std::vector<IniLine> before = g_skin.lines;
	LoadSkin();
	if (g_editing && g_skin.loaded && !(before == g_skin.lines)) PushUndo(before);
	if (!g_skin.loaded)
	{
		LiveBatch m;
		m.Msg("FORESKIN: cannot open skin.ini");
		m.Run("message");
		return;
	}
	std::string full = RereadQueue("F11");
	if (!full.empty())
	{
		Log("F11: every widget pushed (%s)", full.c_str());
		RunLayouts({}, true);
		ApplyLive({}, true, "F11 re-read");
		g_stockPush = true;
		g_foreignPush = true;
	}
	else
		ComputeRestart();
	LiveBatch m;
	if (g_restart.empty())
		m.Msg("FORESKIN: skin.ini applied");
	else
		m.Msg("FORESKIN: skin.ini applied - " + std::to_string(g_restart.size()) + " changes show after a rebuild (editor: Rebuild the HUD now) or a game restart");
	m.Run("message");
	for (auto &r : g_restart) Log("needs a restart: %s", r.c_str());
}

// ---------------------------------------------------------------- skins (list, switch, save a copy)
// A skin is Data\Config\FORESKIN\Skins\<folder>\skin.ini, its pictures Data\Textures\FORESKIN\Skins\<folder>\.
// Switching writes [General] Skin= in FORESKIN.ini and applies the new skin.ini live like F11; what cannot change
// while the game runs (new widgets, counts, HideStock, BaseHeight ...) shows in the restart list.
static bool SetHsfIni(const std::string &key, const std::string &value);	// false: not saved, g_status says why
static std::string OptUserPath(int file);

struct SkinEntry
{
	std::string folder, name, author, version;
};
static std::vector<SkinEntry> g_skinList;
static bool g_skinListDirty = true;
static char g_newSkin[48] = "";

static std::string SkinsDir() { return g_root + "Data\\Config\\FORESKIN\\Skins\\"; }
static std::string SkinTexDir() { return g_root + "Data\\Textures\\FORESKIN\\Skins\\"; }

static bool IsDir(const std::string &p)
{
	DWORD a = GetFileAttributesA(p.c_str());
	return a != INVALID_FILE_ATTRIBUTES && (a & FILE_ATTRIBUTE_DIRECTORY);
}

static void ListSkins()
{
	g_skinListDirty = false;
	g_skinList.clear();
	WIN32_FIND_DATAA fd;
	HANDLE h = FindFirstFileA((SkinsDir() + "*").c_str(), &fd);
	if (h == INVALID_HANDLE_VALUE) return;
	do
	{
		std::string n = fd.cFileName;
		if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || n == "." || n == "..") continue;
		std::string ini = SkinsDir() + n + "\\skin.ini";
		if (GetFileAttributesA(ini.c_str()) == INVALID_FILE_ATTRIBUTES) continue;
		if (n.find('.') != std::string::npos)
		{
			// JIP's ini functions take what follows the last dot of the path for the extension: such a skin is never found
			Log("skin folder %s: a dot in the name - FORESKIN cannot read it, rename the folder", n.c_str());
			continue;
		}
		SkinEntry e;
		e.folder = n;
		e.name = ReadIniValue(ini, "Skin", "Name");
		e.author = ReadIniValue(ini, "Skin", "Author");
		e.version = ReadIniValue(ini, "Skin", "Version");
		bool dup = false;
		for (auto &o : g_skinList)
			if (IniEquals(o.folder, n)) dup = true;
		if (!dup) g_skinList.push_back(e);
	} while (FindNextFileA(h, &fd));
	FindClose(h);
	std::sort(g_skinList.begin(), g_skinList.end(), [](const SkinEntry &a, const SkinEntry &b) {
		return _stricmp(a.folder.c_str(), b.folder.c_str()) < 0;
	});
}

// Copies the files of src into dst (and its folders); skin.backup.ini is left behind. Returns files copied, -1 = error.
static int CopyFolder(const std::string &src, const std::string &dst)
{
	if (!IsDir(dst) && !CreateDirectoryA(dst.c_str(), nullptr)) return -1;
	int n = 0;
	WIN32_FIND_DATAA fd;
	HANDLE h = FindFirstFileA((src + "\\*").c_str(), &fd);
	if (h == INVALID_HANDLE_VALUE) return 0;
	do
	{
		std::string f = fd.cFileName;
		if (f == "." || f == "..") continue;
		if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)
		{
			int k = CopyFolder(src + "\\" + f, dst + "\\" + f);
			if (k < 0) n = -1000000;
			else n += k;
			continue;
		}
		if (IniEquals(f, "skin.backup.ini")) continue;
		if (CopyFileA((src + "\\" + f).c_str(), (dst + "\\" + f).c_str(), TRUE)) n++;
		else n = -1000000;
	} while (FindNextFileA(h, &fd));
	FindClose(h);
	return n < 0 ? -1 : n;
}

static bool ValidSkinFolder(const std::string &n, std::string &why)
{
	if (n.empty()) { why = "Type a name first"; return false; }
	for (char c : n)
		if (!isalnum((unsigned char)c) && c != '_' && c != '-')
		{
			why = "Only English letters, digits, _ and - in a skin name";
			return false;
		}
	for (auto &e : g_skinList)
		if (IniEquals(e.folder, n))
		{
			why = "There is a skin called " + e.folder + " already";
			return false;
		}
	return true;
}

// The HUD built again from the CURRENT skin (Rebuild.gek, as a skin switch: the editor closes, it waits out a fight,
// a few seconds): what the restart list and the "(rebuild)" options hold shows without a game restart.
static bool CanRebuild() { return g_builtTaken && UiExists(kRebuildTile); }
static void RequestRebuild(const char *why)
{
	if (!CanRebuild())
	{
		g_status = "The HUD cannot be rebuilt in this session (older scripts or no skin built) - a game restart shows the changes";
		return;
	}
	if (!g_pickId.empty()) FinishPick();
	LiveBatch b;
	b.Num(kRebuildTile + "/_r", 1);
	b.Run("rebuild request");
	g_rebuildAsked = true;
	g_rebuildAskedAt = GetTickCount();
	g_status = "Rebuilding the HUD from " + g_skinName + ": the editor closes and the HUD is built again (a few seconds, after the fight if you are in one). Shift + F11 opens the editor again.";
	Log("rebuild now (%s): %u restart changes, %u options - the HUD is built again (Rebuild.gek)", why,
		(unsigned)g_restart.size(), (unsigned)g_optRebuild.size());
}

static void SwitchSkin(const std::string &folder)
{
	std::string old = g_skinName;
	if (!g_pickId.empty()) FinishPick();
	// FORESKIN 1.4.2: a skin other than the one the HUD was built from is built from scratch - Hotkey.gek closes the
	// editor, waits for the end of a fight and calls Rebuild.gek (destroys HSF_Skin, Loader.gek again). Without
	// HSFRb (older scripts) the live apply below, with its restart list.
	// (what the HUD was built from is HSFRb/_s, also in the seconds before the next snapshot)
	std::string built = g_builtSkin;
	if (UiExists(kRebuildTile))
	{
		std::string s = ReadUiText(kRebuildTile + "/_s");
		if (s.size() > 1) built = s[0] == '|' ? s.substr(1) : s;
	}
	if (!IniEquals(folder, built) && UiExists(kRebuildTile))
	{
		std::string pathIni = g_root + "Data\\Config\\FORESKIN\\Skins\\" + folder + "\\skin.ini";
		if (GetFileAttributesA(pathIni.c_str()) == INVALID_FILE_ATTRIBUTES)
		{
			g_status = "Cannot open the skin " + folder + " - staying on " + old;
			return;
		}
		if (!SetHsfIni("Skin", folder)) return;	// (g_status says why)
		LiveBatch b;
		b.Num(kRebuildTile + "/_r", 1);
		b.Run("rebuild request");
		g_skinListDirty = true;
		g_status = "Switching to " + folder + ": the editor closes and the HUD is built again (a few seconds, after the fight if you are in one). Shift + F11 opens the editor again.";
		Log("skin switch: %s -> %s, the HUD is built again (Rebuild.gek)", old.c_str(), folder.c_str());
		return;
	}
	if (!SetHsfIni("Skin", folder)) return;
	LoadSkin();
	if (!g_skin.loaded)
	{
		g_status = "Cannot open the skin " + folder + " - staying on " + old;
		SetHsfIni("Skin", old);
		LoadSkin();
		g_applyAll = true;
		return;
	}
	TakeOriginals();	// Revert goes back to the skin as it was when switched to
	WriteWholeFile(SkinsDir() + folder + "\\skin.backup.ini", g_original);
	ClearHistory();
	LiveBatch b;	// EditStart reads the skin file from here
	b.Str(kSkinTiles + "HSFEd/_sf", "|FORESKIN/Skins/" + folder + "/skin");
	b.Run("skin path");
	RunLayouts({}, true);
	ApplyLive({}, true, "skin switch");
	g_restartDirty = false;
	g_skinListDirty = true;
	if (g_restart.empty())
		g_status = "Switched to " + folder;
	else
		g_status = "Switched to " + folder + " - " + std::to_string(g_restart.size()) + " changes show after a restart";
	Log("skin switched: %s -> %s, %u for a restart", old.c_str(), folder.c_str(), (unsigned)g_restart.size());
	for (auto &r : g_restart) Log("needs a restart: %s", r.c_str());
}

// A copy of the skin being edited under a new name (skin.ini with [Skin] Name = the new name, and its pictures).
static bool SaveSkinCopy(const std::string &folder)
{
	std::string why;
	if (!ValidSkinFolder(folder, why))
	{
		g_status = why;
		return false;
	}
	std::string cur = g_skinName;
	if (CopyFolder(SkinsDir() + cur, SkinsDir() + folder) < 0)
	{
		g_status = "Cannot copy the skin folder to " + folder;
		Log("skin copy failed: %s -> %s", cur.c_str(), folder.c_str());
		return false;
	}
	int pics = 0;
	if (IsDir(SkinTexDir() + cur)) pics = CopyFolder(SkinTexDir() + cur, SkinTexDir() + folder);
	SkinFile f;
	std::string err;
	if (f.Load(SkinsDir() + folder + "\\skin.ini"))
	{
		f.Set("Skin", "Name", folder);
		// paths into the skin's own folders (its figures, tables, pictures) go to the copy's
		int paths = 0;
		for (IniLine &l : f.lines)
		{
			if (l.kind != IniLine::kKey) continue;
			size_t eq = l.raw.find('=');
			std::string v = eq == std::string::npos ? "" : l.raw.substr(eq + 1), n;
			for (size_t p = 0; p < v.size();)
			{
				if (IniEquals(v.substr(p, 6), "Skins/") || IniEquals(v.substr(p, 6), "Skins\\"))
				{
					size_t e = p + 6 + cur.size();
					if (IniEquals(v.substr(p + 6, cur.size()), cur) && e < v.size() && (v[e] == '/' || v[e] == '\\'))
					{
						n += v.substr(p, 6) + folder;
						p = e;
						paths++;
						continue;
					}
				}
				n += v[p++];
			}
			if (eq != std::string::npos) l.raw = l.raw.substr(0, eq + 1) + n;
		}
		f.Save(err);
		if (paths) Log("skin copied: %d paths into Skins/%s now name the copy", paths, cur.c_str());
	}
	else
		err = "the copy's skin.ini cannot be read";
	// the player's options for it (User\<skin>.ini), so the copy looks as the skin does now
	std::string from = g_root + "Data\\Config\\FORESKIN\\User\\" + cur + ".ini", to = g_root + "Data\\Config\\FORESKIN\\User\\" + folder + ".ini";
	if (GetFileAttributesA(from.c_str()) != INVALID_FILE_ATTRIBUTES && !CopyFileA(from.c_str(), to.c_str(), TRUE))
		Log("skin copied: the options in User/%s.ini were not copied (%lu)", cur.c_str(), GetLastError());
	Log("skin copied: %s -> %s (%d pictures)", cur.c_str(), folder.c_str(), pics);
	if (pics < 0) err = "some pictures of " + cur + " could not be copied";
	if (!err.empty())
	{
		g_status = "Copy " + folder + " is not complete: " + err;
		Log("%s", g_status.c_str());
		g_skinListDirty = true;
		return false;
	}
	g_skinListDirty = true;
	return true;
}

static void ProcessLive()
{
	double passStart = NowMs();
	bool pushing = g_applyAll || g_diffWhat || g_revertRequested || g_rereadRequested || !g_switchTo.empty() || !g_layoutWidgets.empty() ||
		!g_applyWidgets.empty() || !g_colKeys.empty() || !g_colPal.empty() || g_stockPush || g_foreignPush;
	if (g_revertRequested)
	{
		g_revertRequested = false;
		if (WriteWholeFile(g_skin.path, g_original))
		{
			for (size_t i = 0; i < g_originalAddons.size() && i + 1 < g_skin.paths.size(); i++)
				WriteWholeFile(g_skin.paths[i + 1], g_originalAddons[i]);
			PushUndo(g_skin.lines);
			LoadSkin();
			g_scopeDirty = true;
			g_status = "Reverted to how the skin was when the editor opened (Undo takes it back)";
			Log("reverted");
			QueueDiff("revert");
		}
		else
			g_status = "Cannot write " + g_skin.path;
	}
	if (g_rereadRequested)
	{
		g_rereadRequested = false;
		std::vector<IniLine> before = g_skin.lines;
		LoadSkin();
		if (g_editing && !(before == g_skin.lines)) PushUndo(before);	// Undo takes the re-read back, not an older edit over it
		g_scopeDirty = true;
		g_status = "skin.ini read again";
		QueueDiff("re-read");
	}
	if (g_listDirty)
	{
		g_listDirty = false;
		BuildList(g_widgets);
		if (g_sel >= (int)g_widgets.size()) g_sel = -1;
		g_scopeDirty = true;
	}
	if (g_diffWhat)
	{
		std::string full = RereadQueue(g_diffWhat);
		if (!full.empty())
		{
			Log("%s: every widget pushed (%s)", g_diffWhat, full.c_str());
			g_applyAll = true;
		}
		g_diffWhat = nullptr;
		g_restartDirty = true;
	}
	if (!g_switchTo.empty())
	{
		std::string to = g_switchTo;
		g_switchTo.clear();
		SwitchSkin(to);
	}
	if (g_snapPush >= 0 || g_gridPush >= 0)
	{
		LiveBatch b;
		if (g_snapPush >= 0) b.Num(kSkinTiles + "HSFEd/_sn", g_snapPush);
		if (g_gridPush >= 0) b.Num(kSkinTiles + "HSFEd/_sg", g_gridPush);
		b.Run("snap settings");
		g_snapPush = g_gridPush = -1;
	}
	if (g_peekKeyPush >= 0)
	{
		LiveBatch b;
		b.Num("HUDMainMenu/_HSF+SysPeekKey", g_peekKeyPush);
		b.Run("peek key");
		g_peekKeyPush = -1;
	}
	if (g_applyAll) g_stockPush = g_foreignPush = true;
	if (g_overlay) g_stockPush = g_foreignPush = false;	// another mod's HUD: its parts are not ours to style
	if (g_applyAll || !g_layoutWidgets.empty())
	{
		RunLayouts(g_layoutWidgets, g_applyAll);
		g_layoutWidgets.clear();
	}
	if (g_applyAll || !g_applyWidgets.empty())
	{
		ApplyLive(g_applyWidgets, g_applyAll, g_applyAll ? "all widgets" : "changed widget");
		g_applyAll = false;
		g_applyWidgets.clear();
		g_restartDirty = false;
	}
	if (!g_pickOpen || g_loopCount - g_colLastPush >= 4) PushQueuedColours(false);
	if (g_stockPush && (!g_pickOpen || g_loopCount - g_colLastPush >= 4))
	{
		// the game's own HUD parts: StockStyle reads skin.ini again (the file is saved on every change)
		if (g_pickOpen)
		{
			std::string err;	// a colour picker is open: its value is not saved yet
			g_skin.Save(err);
		}
		static void *sc = nullptr;
		if (!sc) sc = Snippet("\tref rHSFS\n\trHSFS = CompileScript \"FORESKIN\\StockStyle.gek\"\n\tif eval IsFormValid rHSFS\n\t\tcall rHSFS\n\tendif\n");
		if (sc) RunScript(sc);
		g_stockPush = false;
		PushedSections([](const std::string &s) { return IsStockSection(s); });
		if (g_stkDragClear)
		{
			RunScript(g_br.scStkClear);
			g_stkDragClear = false;
		}
	}
	if (g_fgnLiveDirty && g_fgnLiveSlot >= 0)
	{
		// a [Foreign.*] box is being dragged: its offset straight into the slot the tick reads
		LiveBatch b;
		b.Num("HUDMainMenu/HSF_Root/HSFFgn/_ox" + std::to_string(g_fgnLiveSlot), g_fgnLiveX);
		b.Num("HUDMainMenu/HSF_Root/HSFFgn/_oy" + std::to_string(g_fgnLiveSlot), g_fgnLiveY);
		b.Run("foreign drag");
		g_fgnLiveDirty = false;
	}
	if (g_foreignPush && (!g_pickOpen || g_loopCount - g_colLastPush >= 4))
	{
		// other mods' HUD parts: Foreign.gek reads the [Foreign.*] sections again (and writes a new tick when the
		// paths changed)
		static void *sc = nullptr;
		if (!sc) sc = Snippet("\tref rHSFFg\n\trHSFFg = CompileScript \"FORESKIN\\Foreign.gek\"\n\tif eval IsFormValid rHSFFg\n\t\tcall rHSFFg\n\tendif\n");
		if (sc) RunScript(sc);
		g_foreignPush = false;
		PushedSections([](const std::string &s) { return IsForeignSection(s); });
	}
	if (g_restartDirty)
	{
		g_restartDirty = false;
		ComputeRestart();
	}
	if (g_timeWhat)
	{
		Log("%s: %.1f ms", g_timeWhat, NowMs() - g_timeStart);
		g_timeWhat = nullptr;
	}
	else if (pushing)
		Log("live pass: %.1f ms", NowMs() - passStart);
}

// Moves widget i by dx, dy in the pixels of its own file (the skin's BaseHeight, or its addon's), in memory only:
// X / Y (a formula: its last number term), or MoveX / MoveY.<Type> while a prompt type is picked for a widget about
// the thing under the crosshair. False = not moved (why in g_status). The callers keep the undo step and save.
static bool SetMoveKeys(int i, double dx, double dy, std::string &what)
{
	const WidgetInfo &w = g_widgets[i];
	auto r2 = [](double v) { return floor(v * 100.0 + 0.5) / 100.0; };	// grid drops land on whole numbers
	if (g_prmType > 0 && IsTypedWidget(w.name))
	{
		if (StealWidgetNeverFor(w.name, g_prmType))
		{
			// only reachable when a real owned thing is under the crosshair while such a type is picked
			g_status = w.name + " never shows for " + kPrmTypes[g_prmType] + " (stealing only, not while pickpocketing) - not moved";
			return false;
		}
		int f;
		std::string tn = kPrmTypes[g_prmType];
		double mx = WidgetMove(w.name, "MoveX", g_prmType, f) + dx, my = WidgetMove(w.name, "MoveY", g_prmType, f) + dy;
		if (dx != 0) g_skin.Set(w.name, "MoveX." + tn, FormatNumber(r2(mx)));
		if (dy != 0) g_skin.Set(w.name, "MoveY." + tn, FormatNumber(r2(my)));
		what = w.name + " moved for " + tn + " by " + FormatNumber(r2(dx)) + ", " + FormatNumber(r2(dy));
		return true;
	}
	std::string x = g_skin.Get(w.name, "X"), y = g_skin.Get(w.name, "Y");
	if (x.empty()) x = "0";
	if (y.empty()) y = "0";
	double sc = ScaleOf(w.name);
	if (sc <= 0) sc = 1;
	if (dx != 0) g_skin.Set(w.name, "X", MoveFormula(x, dx, sc));
	if (dy != 0) g_skin.Set(w.name, "Y", MoveFormula(y, dy, sc));
	what = w.name + " moved by " + FormatNumber(r2(dx)) + ", " + FormatNumber(r2(dy));
	return true;
}

// Moves widget i (and so everything inside it) by dx, dy in its own file's pixels: one undo step, saved, shown.
// merge = arrow-key nudges of the same widget close together share one undo step.
static bool MoveWidget(int i, double dx, double dy, bool merge = false)
{
	if (i < 0 || i >= (int)g_widgets.size() || (dx == 0 && dy == 0)) return false;
	std::vector<IniLine> before = g_skin.lines;
	std::string what;
	if (!SetMoveKeys(i, dx, dy, what))
	{
		g_skin.lines = before;
		g_applyWidgets.insert(i);	// back to where it was
		return false;
	}
	DWORD now = GetTickCount();
	bool join = merge && g_mergeSel == i && g_mergeUndo == g_undo.size() && g_redo.empty() && now - g_mergeTime < 1000;
	if (!join) PushUndo(before);
	g_mergeSel = merge ? i : -1;
	g_mergeUndo = g_undo.size();
	g_mergeTime = now;
	g_sel = i;
	CommitChange(what);
	g_applyWidgets.insert(i);
	return true;
}

static void ApplyHudDrag()
{
	double who = ReadNumber(g_br.exDragWho, -1);
	double dx = ReadNumber(g_br.exDragDX, 0);
	double dy = ReadNumber(g_br.exDragDY, 0);
	RunScript(g_br.scDragDone);
	int i = (int)who;
	if (i < 0 || i >= (int)g_widgets.size())
	{
		Log("drag: widget %d is not in the list", i);
		g_applyAll = true;
		return;
	}
	const WidgetInfo &w = g_widgets[i];
	// EditTick.gek gives the distance in the skin's pixels: an addon's widget saves its own (its BaseHeight), one with
	// Scale= its own too (1 for the rest)
	double k = SkinScale() / ScaleOf(w.name);
	dx *= k;
	dy *= k;
	if (!MoveWidget(i, dx, dy)) g_applyWidgets.insert(i);
}

// ---------------------------------------------------------------- prompt types ([Stock.Prompt.<Type>])
// DxPrompt.gek tells the type of the prompt on screen; StockStyle.gek reads [Stock.Prompt.<Type>] (only the keys
// that differ; the rest come from the parent type, then [Stock.Prompt]). The editor picks a type with a drop-down
// (Stock HUD page and a box beside the prompt sample): the sample then shows that type, and the prompt's numbers
// and sample drags go to that type's section. 0 = Default = [Stock.Prompt]. Keep the lists in step with DxPrompt.gek.
// the sample per type: key line, name, info row (left group = the game's justify_left_text:0, VAL on items, Rads on
// water; right = WG / H2O) and whether the type has an info row at all
struct PrmSample { const char *key, *name, *ll, *lv, *rl, *rv; bool row; };
static const PrmSample kPrmSamples[] = {
	{"Take", "Sample Item", "VAL", "4", "WG", "0.75", true},
	{"Take", "Sample Item", "VAL", "4", "WG", "0.75", true},
	{"Read", "Sample Book", "VAL", "50", "WG", "1", true},
	{"Open", "Sample Box", "", "", "", "", false},
	{"Search", "Sample Body", "", "", "", "", false},
	{"Open", "Sample Door", "", "", "", "", false},
	{"Open", "Door to Sample Town", "", "", "", "", false},
	{"Activate", "Sample Terminal", "", "", "", "", false},
	{"Talk", "Sample Person", "", "", "", "", false},
	{"Talk", "Sample Trader", "", "", "", "", false},
	{"Talk", "Sample Creature", "", "", "", "", false},
	{"Drink", "Water", "Rads", "14", "H2O", "-25", true},
	{"Sit", "Chair", "", "", "", "", false},
	{"Sleep", "Bed", "", "", "", "", false},
	{"Activate", "Workbench", "", "", "", "", false},
	{"Activate", "Reloading Bench", "", "", "", "", false},
	{"Activate", "Chemistry Set", "", "", "", "", false},
	{"Activate", "Campfire", "", "", "", "", false},
	{"Activate", "Sample Switch", "", "", "", "", false},
	{"Activate", "Radio", "", "", "", "", false},
	{"Play", "Slot Machine", "", "", "", "", false},
	{"Activate", "Sample Object", "", "", "", "", false},
};
static int g_prmSent = -1;		// type the sample was last set to
// the sample's state beside the drop-down: what the Tgt rows and the lock line are previewed with
static bool g_prmSteal = false;	// TgtSteal (OWNED rows, "Steal")
static bool g_prmHeavy = false;	// TgtOverW (TOO HEAVY)
static bool g_prmEmpty = false;	// TgtEmpty (EMPTY; containers and bodies)
static int g_prmLock = -1;		// -1 as the type has it, 0 none, 1 a lock to pick, 2 key only, 3 key only + you have it
static int g_prmStateSent = -1;
static int PrmStateKey() { return (g_prmSteal ? 1 : 0) | (g_prmHeavy ? 2 : 0) | (g_prmEmpty ? 4 : 0) | ((g_prmLock + 1) << 3); }
// the lock the type's sample has by default (DxTarget.gek): box, door, terminal a lock to pick; load door key only + key
static int PrmTypeLock(int t) { return (t == 3 || t == 5 || t == 7) ? 1 : t == 6 ? 3 : 0; }

static std::string PrmSec(int t) { return t <= 0 ? std::string("Stock.Prompt") : std::string("Stock.Prompt.") + kPrmTypes[t]; }

// the value a type uses for a key: its own, else its parent's ... else [Stock.Prompt]'s; from = the type it came
// from (-1 = nowhere, the game's / the script's default)
static std::string PrmValue(int t, const char *key, int &from)
{
	for (int c = t;; c = kPrmParent[c])
	{
		std::string v = TrimStr(g_skin.Get(PrmSec(c), key));
		if (!v.empty())
		{
			from = c;
			return v;
		}
		if (c == 0) break;
	}
	from = -1;
	return "";
}

static bool PrmHasSection(int t)
{
	std::string sec = PrmSec(t);
	for (auto &l : g_skin.lines)
		if (l.kind == IniLine::kKey && IniEquals(l.section, sec) && !TrimStr(l.value).empty()) return true;
	return false;
}

// the editor's prompt sample shows the picked type: DxPrompt.gek previews it (_HSF+SysPvPrm), the strings and the
// info row (_row) are set here
static void PushPrmSample()
{
	if (g_prmType < 0 || g_prmType >= kPrmCount) g_prmType = 0;
	const PrmSample &ps = kPrmSamples[g_prmType];
	const std::string P = "HUDMainMenu/HSF_Root/HSF_PvPrm/";
	LiveBatch b;
	b.Num("HUDMainMenu/_HSF+SysPvPrm", g_prmType);
	bool steal = g_prmSteal && PrmCanSteal(g_prmType);	// a type that is never stolen shows no OWNED
	b.Num("HUDMainMenu/_HSF+SysPvSteal", steal ? 1 : 0);
	b.Num("HUDMainMenu/_HSF+SysPvHeavy", g_prmHeavy ? 1 : 0);
	b.Num("HUDMainMenu/_HSF+SysPvEmpty", g_prmEmpty ? 1 : 0);
	b.Num("HUDMainMenu/_HSF+SysPvLock", g_prmLock);
	// the lock line ([Locked - ...]): containers, doors and terminals with a lock
	bool lockable = g_prmType == 3 || g_prmType == 5 || g_prmType == 6 || g_prmType == 7;
	int lk = g_prmLock < 0 ? PrmTypeLock(g_prmType) : g_prmLock;
	b.Num(P + "_lk", (lockable && lk > 0) ? 1 : 0);
	b.Str(P + "C/string", lk >= 2 ? "[Locked - Requires Key]" : "[Locked - Hard]");
	b.Str(P + "K/string", (steal && g_prmType <= 2) ? "Steal" : (steal && PrmIsPickpocket(g_prmType)) ? "Pickpocket" : ps.key);
	b.Str(P + "N/string", ps.name);
	if (ps.row)
	{
		b.Str(P + "WL/string", ps.ll);
		b.Str(P + "WV/string", ps.lv);
		b.Str(P + "VL/string", ps.rl);
		b.Str(P + "VV/string", ps.rv);
	}
	b.Num(P + "_row", ps.row ? 1 : 0);
	b.Run("prompt sample");
	g_prmSent = g_prmType;
	g_prmStateSent = PrmStateKey();
}

static void PrmCombo(const char *id, float width)
{
	ImGui::SetNextItemWidth(width);
	if (ImGui::BeginCombo(id, kPrmTypes[g_prmType]))
	{
		for (int t = 0; t < kPrmCount; t++)
		{
			std::string l = kPrmTypes[t];
			if (t > 0 && kPrmParent[t] > 0) l += std::string("  (") + kPrmTypes[kPrmParent[t]] + ")";
			if (t > 0 && PrmHasSection(t)) l += "  *";
			l += "##prm" + std::to_string(t);
			if (ImGui::Selectable(l.c_str(), t == g_prmType)) g_prmType = t;
		}
		ImGui::EndCombo();
	}
}

// a sample of the game's own HUD parts was dragged in the editor (EditPv.gek): add the move to [Stock.<part>] X / Y
static void ApplyStockDrag()
{
	static const char *kSecs[] = {"Stock.Crosshair", "Stock.Prompt", "Stock.Messages", "Stock.Quest", "Stock.Subtitles", "Stock.Hotkeys", "Stock.Location"};
	double who = ReadNumber(g_br.exStkWho, -1);
	double dx = ReadNumber(g_br.exStkDX, 0);
	double dy = ReadNumber(g_br.exStkDY, 0);
	RunScript(g_br.scStkDone);
	int i = (int)who;
	if (i < 0 || i >= (int)(sizeof(kSecs) / sizeof(kSecs[0])) + 7)
	{
		Log("stock drag: part %d is not known", i);
		RunScript(g_br.scStkClear);
		return;
	}
	// 7..12 = the prompt's parts (key, name, info row, separator, info left, info right): their own offsets inside
	// [Stock.Prompt]; the separator and the two info groups are on top of InfoX / InfoY
	static const char *kPartX[] = {"X", "X", "X", "X", "X", "X", "X", "KeyX", "NameX", "InfoX", "SepX", "InfoLeftX", "InfoRightX", "LockX"};
	static const char *kPartY[] = {"Y", "Y", "Y", "Y", "Y", "Y", "Y", "KeyY", "NameY", "InfoY", "SepY", "InfoLeftY", "InfoRightY", "LockY"};
	// the prompt and its parts go to the type picked in the drop-down, starting from the value that type uses now
	bool prm = i == 1 || i >= 7;
	std::string sec = prm ? PrmSec(g_prmType) : kSecs[i];
	std::string kx = kPartX[i], ky = kPartY[i];
	std::string x = TrimStr(g_skin.Get(sec, kx)), y = TrimStr(g_skin.Get(sec, ky));
	if (prm)
	{
		int f;
		x = PrmValue(g_prmType, kx.c_str(), f);
		y = PrmValue(g_prmType, ky.c_str(), f);
	}
	if (x.empty()) x = "0";
	if (y.empty()) y = "0";
	if (!IsPlainNumber(x) || !IsPlainNumber(y))
	{
		g_status = sec + ": " + kx + " / " + ky + " are not plain numbers - edit them on the Stock HUD page";
		RunScript(g_br.scStkClear);
		return;
	}
	auto r2 = [](double v) { return floor(v * 100.0 + 0.5) / 100.0; };
	SetKeys(sec, {{kx, FormatNumber(r2(atof(x.c_str()) + dx))}, {ky, FormatNumber(r2(atof(y.c_str()) + dy))}},
		"moved by " + FormatNumber(r2(dx)) + ", " + FormatNumber(r2(dy)));
	g_stockPush = true;
	g_stkDragClear = true;
}

// ---------------------------------------------------------------- HUD tile dump (FORESKIN.ini [Debug] TileDump=1)
// Writes every tile under HUDMainMenu to FORESKIN_tiles.txt in the game folder: its path, where its NiNode is drawn
// (world translate, screen pixels), the node's flags (bit 0 = culled, not drawn) and all its trait values (built-in
// ids 0xFA1.. by number, "_name" user traits >= 10000, strings such as filename). Made to find which mod draws an
// unknown piece of the HUD: look for the tile at its screen place. Once 20 s after the skin is ready and again after
// every rebuild (skin switch). Read-only; every pointer is checked before it is read.
// Tile layout (FNV 1.4.0.525, JIP Tile): +0x04 children DList (first +4, last +8, count +C; node: next, prev, data),
// +0x10 values BSSimpleArray (data +0x14, size +0x18; Value: id +0, parent +4, num +8, str +0xC), +0x20 name (char *),
// +0x28 parent, +0x2C NiNode. NiAVObject: flags +0x30, world translate +0x8C.
static int g_tileDumpWant = -1;		// -1 = not read yet, 0 = off, 1 = on
static DWORD g_tileDumpDue = 0;		// GetTickCount when the next dump runs, 0 = none planned
static double g_tileDumpGen = -1;

static bool CanRead(const void *p, size_t n) { return p && !IsBadReadPtr(p, n); }
static const char *SafeStr(const char *s)
{
	if (!CanRead(s, 1)) return "";
	for (int i = 0; i < 256; i++)
	{
		if (!CanRead(s + i, 1)) return "";
		if (!s[i]) return s;
	}
	return "(long)";
}

static void DumpTile(FILE *f, uint8_t *t, const std::string &parentPath, int depth, int &count)
{
	if (count >= 60000 || depth > 64 || !CanRead(t, 0x30)) return;
	count++;
	const char *nm = SafeStr(*(const char **)(t + 0x20));
	std::string path = parentPath.empty() ? std::string(nm) : parentPath + "/" + nm;
	fprintf(f, "%s", path.c_str());
	uint8_t *node = *(uint8_t **)(t + 0x2C);
	if (CanRead(node, 0x98))
	{
		float *w = (float *)(node + 0x8C);
		fprintf(f, "\tat %.1f %.1f\tflags %X", w[0], w[1], *(uint32_t *)(node + 0x30));
	}
	else fprintf(f, "\tno node");
	uint8_t **vals = *(uint8_t ***)(t + 0x14);
	uint32_t nv = *(uint32_t *)(t + 0x18);
	if (nv > 4096) nv = 0;
	if (nv && CanRead(vals, nv * 4))
		for (uint32_t i = 0; i < nv; i++)
		{
			uint8_t *v = vals[i];
			if (!CanRead(v, 0x10)) continue;
			uint32_t id = *(uint32_t *)v;
			const char *s = *(const char **)(v + 0xC);
			if (s && CanRead(s, 1) && *s) fprintf(f, "\t%X=\"%s\"", id, SafeStr(s));
			else fprintf(f, "\t%X=%g", id, *(float *)(v + 8));
		}
	fputc('\n', f);
	uint8_t *n = *(uint8_t **)(t + 0x04);
	for (int k = 0; n && k < 20000 && CanRead(n, 0xC); k++)
	{
		uint8_t *child = *(uint8_t **)(n + 8);
		if (child) DumpTile(f, child, path, depth + 1, count);
		n = *(uint8_t **)n;
	}
}

static void TileDump(const char *why)
{
	if (!g_slotsGame) return;
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	uint8_t *root = hud ? *(uint8_t **)(hud + 4) : nullptr;
	if (!CanRead(root, 0x30))
	{
		Log("tile dump (%s): no HUDMainMenu tile", why);
		return;
	}
	std::string file = g_root + "FORESKIN_tiles.txt";
	FILE *f = fopen(file.c_str(), "a");
	if (!f)
	{
		Log("tile dump (%s): cannot write %s", why, file.c_str());
		return;
	}
	SYSTEMTIME st;
	GetLocalTime(&st);
	fprintf(f, "==== %02d:%02d:%02d tile dump (%s), screen %d x %d\n", st.wHour, st.wMinute, st.wSecond, why,
		GetSystemMetrics(SM_CXSCREEN), GetSystemMetrics(SM_CYSCREEN));
	int count = 0;
	DumpTile(f, root, "", 0, count);
	fprintf(f, "==== %d tiles\n", count);
	fclose(f);
	Log("tile dump (%s): %d tiles written to FORESKIN_tiles.txt", why, count);
}

static void TileDumpTick()
{
	if (g_tileDumpWant < 0)
	{
		std::string v = ReadIniValue(g_root + "Data\\Config\\FORESKIN\\FORESKIN.ini", "Debug", "TileDump");
		g_tileDumpWant = atoi(v.c_str()) > 0 ? 1 : 0;
		if (g_tileDumpWant) Log("tile dump: on (FORESKIN.ini [Debug] TileDump) - 20 s after the skin is ready and after every rebuild");
	}
	if (!g_tileDumpWant || !g_script) return;
	if (ReadUi("HUDMainMenu/_HSF+SysIsSkinReady", 1) < 0.5) return;
	double gen = ReadUi(kRebuildTile + "/_g", 0);
	if (gen != g_tileDumpGen)
	{
		g_tileDumpGen = gen;
		g_tileDumpDue = GetTickCount() + 20000;
	}
	if (g_tileDumpDue && GetTickCount() >= g_tileDumpDue)
	{
		g_tileDumpDue = 0;
		char why[32];
		snprintf(why, sizeof why, "rebuild %g", gen);
		TileDump(why);
	}
	// a notification card comes up (_HSF+Ntf0On 0 -> 1, NotifyPush.gek): one dump 1 s later, while it is on screen -
	// up to 5 a session (FORESKIN_tiles.txt grows ~1 MB a dump)
	static bool cardWasOn = false;
	static int cardDumps = 0;
	static DWORD cardDue = 0;
	bool cardOn = ReadUi("HUDMainMenu/_HSF+Ntf0On", 0) > 0.5;
	if (cardOn && !cardWasOn && cardDumps < 5 && !cardDue) cardDue = GetTickCount() + 1000;
	cardWasOn = cardOn;
	if (cardDue && GetTickCount() >= cardDue)
	{
		cardDue = 0;
		cardDumps++;
		std::string line = ReadUiText("HUDMainMenu/_HSF+Ntf0Line"), title = ReadUiText("HUDMainMenu/_HSF+Ntf0Title");
		std::string shown = ReadUiText(kSkinTiles + "HSF_NtfLine0/T/string");
		Log("tile dump: card %d up - Ntf0Line \"%s\", Ntf0Title \"%s\", NtfLine0/T \"%s\", NtfCard0 visible %g alpha %g, NtfLine0 visible %g alpha %g",
			cardDumps, line.c_str(), title.c_str(), shown.c_str(), ReadUi(kSkinTiles + "HSF_NtfCard0/visible", -1),
			ReadUi(kSkinTiles + "HSF_NtfCard0/alpha", -1), ReadUi(kSkinTiles + "HSF_NtfLine0/visible", -1), ReadUi(kSkinTiles + "HSF_NtfLine0/alpha", -1));
		char why[32];
		snprintf(why, sizeof why, "card %d", cardDumps);
		TileDump(why);
	}
}

// ---------------------------------------------------------------- value check (live skin switch crash, 2026-12-19)
// A live skin switch from the editor crashed 4 times out of 5 in Stewie's Tweaks Tile__Value__RemoveFromReactionMap
// while Rebuild.gek destroyed HSF_CdmTargets (a Brackets widget): one of its Tile::Value objects was already freed and
// reused (its action list +0x10 held 0xFA2 / 0xFB3 - trait ids). Only with Stewie's [Inlines] bMenus=1 and after the
// editor had been open; with bMenus=0 four switches went fine. This finds WHEN a value breaks and keeps the HUD from
// being destroyed over a broken one:
//  - FORESKIN:ValueCheck (Rebuild.gek, before it destroys anything) and editor open / close: every tile value under
//    HSF_Skin and every entry of the engine's reaction map (0x011F3358); a broken one under HSF_Skin sets
//    HSF_Root/HSFRb/_bad 1 and Rebuild.gek does not destroy the HUD (Skin= is saved: a restart switches).
//  - FORESKIN.ini [Debug] ValueCheck=1: also the Brackets widgets (_HSF+SysMkW0..3) every 10 frames; the first broken
//    value is logged with what the HUD was doing (editor, sample boxes, marks).
// Tile::Value (fnv_decomp): id +0, tile +4, float +8, string +0xC, action list +0x10 (action: vtable +0, next +8;
// vtables are in the game's image). Reaction map (key = source value, list of dependent values): buckets 0x011F3360,
// bucket count 0x011F335C; entry {next +0, key +4, list +8}, list node {value +0, next +4}.
static int g_valChkWant = -1;		// [Debug] ValueCheck: -1 = not read yet
static double g_valChkGen = -1;		// HSFRb/_g of the HUD the "bad" state belongs to
static bool g_valChkBad = false;	// a broken value was found in this HUD build
static std::unordered_set<uintptr_t> g_okPages;	// pages found readable during one check (IsBadReadPtr is slow)

static bool CanReadFast(const void *p, size_t n)
{
	if (!p) return false;
	uintptr_t a = (uintptr_t)p & ~(uintptr_t)0xFFF, e = ((uintptr_t)p + n - 1) & ~(uintptr_t)0xFFF;
	for (; a <= e; a += 0x1000)
	{
		if (g_okPages.count(a)) continue;
		if (IsBadReadPtr((const void *)a, 1)) return false;
		g_okPages.insert(a);
		if (a == e) break;
	}
	return true;
}
static bool InGameImage(uint32_t a) { return a >= 0x00400000 && a < 0x01400000; }

struct ValStats
{
	int tiles = 0, values = 0, broken = 0, order = 0;
	uint8_t *badTile = nullptr, *badVal = nullptr;	// the first broken value: its tile, slot, pointer
	uint32_t badSlot = 0;
	std::vector<std::string> notes;
	std::unordered_set<uint8_t *> tileSet;
	void Note(const std::string &s) { if (notes.size() < 16) notes.push_back(s); }
};

static std::string TileName(uint8_t *t)
{
	if (!CanReadFast(t, 0x30)) return "?";
	const char *nm = *(const char **)(t + 0x20);
	std::string r;
	for (int i = 0; i < 128; i++)
	{
		if (!CanReadFast(nm + i, 1)) return r.empty() ? "?" : r;
		if (!nm[i]) return r;
		r += nm[i];
	}
	return r;
}
static std::string TilePathOf(uint8_t *t)
{
	std::string p;
	for (int i = 0; t && i < 12 && CanReadFast(t, 0x30); i++, t = *(uint8_t **)(t + 0x28))
		p = p.empty() ? TileName(t) : TileName(t) + "/" + p;
	return p;
}

// a value is broken when it cannot be read, belongs to another tile or its action list leads outside the game's actions
static bool ValueBroken(uint8_t *v, uint8_t *tile, char *why, size_t whyLen)
{
	if (!CanReadFast(v, 0x14)) { snprintf(why, whyLen, "value %p not readable", (void *)v); return true; }
	uint32_t id = *(uint32_t *)v;
	uint8_t *owner = *(uint8_t **)(v + 4);
	uint8_t *head = *(uint8_t **)(v + 0x10);
	if (tile && owner != tile)
	{
		snprintf(why, whyLen, "value %p id %X belongs to tile %p (not %p), action list %p", (void *)v, id, (void *)owner, (void *)tile, (void *)head);
		return true;
	}
	uint8_t *a = head;
	for (int k = 0; a && k < 512; k++)
	{
		if (!CanReadFast(a, 0xC) || !InGameImage(*(uint32_t *)a))
		{
			snprintf(why, whyLen, "value %p id %X: action %d at %p is not an action (list head %p)", (void *)v, id, k, (void *)a, (void *)head);
			return true;
		}
		a = *(uint8_t **)(a + 8);
	}
	return false;
}

static void CheckTileValues(uint8_t *t, const std::string &parentPath, int depth, ValStats &s)
{
	if (s.tiles >= 100000 || depth > 64) return;
	if (!CanReadFast(t, 0x30)) { s.broken++; s.Note(parentPath + "/?: tile not readable"); return; }
	s.tiles++;
	s.tileSet.insert(t);
	std::string path = parentPath.empty() ? TileName(t) : parentPath + "/" + TileName(t);
	uint8_t **vals = *(uint8_t ***)(t + 0x14);
	uint32_t nv = *(uint32_t *)(t + 0x18);
	if (nv > 4096) { s.broken++; s.Note(path + ": " + std::to_string(nv) + " values?"); nv = 0; }
	if (nv && !CanReadFast(vals, nv * 4)) { s.broken++; s.Note(path + ": values array not readable"); nv = 0; }
	uint32_t prev = 0;
	char why[200];
	for (uint32_t i = 0; i < nv; i++)
	{
		uint8_t *v = vals[i];
		s.values++;
		if (ValueBroken(v, t, why, sizeof why))
		{
			if (!s.badTile) { s.badTile = t; s.badSlot = i; s.badVal = v; }
			s.broken++;
			s.Note(path + ": value " + std::to_string(i) + " of " + std::to_string(nv) + ": " + why);
			continue;
		}
		uint32_t id = *(uint32_t *)v;
		if (i > 0 && id <= prev)
		{
			s.order++;
			if (s.order <= 4)
			{
				snprintf(why, sizeof why, "%s: value %u id %X comes after id %X (array not sorted / same id twice)", path.c_str(), i, id, prev);
				s.Note(why);
			}
		}
		prev = id;
	}
	uint8_t *n = *(uint8_t **)(t + 0x04);
	for (int k = 0; n && k < 20000; k++)
	{
		if (!CanReadFast(n, 0xC)) { s.broken++; s.Note(path + ": child list node not readable"); break; }
		uint8_t *child = *(uint8_t **)(n + 8);
		if (child) CheckTileValues(child, path, depth + 1, s);
		n = *(uint8_t **)n;
	}
}

static bool ValueInTile(uint8_t *v, uint8_t *tile)
{
	uint8_t **vals = *(uint8_t ***)(tile + 0x14);
	uint32_t nv = *(uint32_t *)(tile + 0x18);
	if (nv > 4096 || !CanReadFast(vals, nv * 4)) return false;
	for (uint32_t i = 0; i < nv; i++)
		if (vals[i] == v) return true;
	return false;
}

// Every reaction map entry: its key and each dependent must be a live value (readable, its tile readable, listed in
// that tile's values). Counts the ones inside the checked tiles (s.tileSet, HSF_Skin) apart: only those stop a rebuild.
static void CheckReactionMap(ValStats &s, int &entries, int &nodes, int &stale, int &staleOurs)
{
	entries = nodes = stale = staleOurs = 0;
	uint32_t nb = *(uint32_t *)0x011F335C;
	uint8_t **bk = *(uint8_t ***)0x011F3360;
	if (nb == 0 || nb > 4000000 || !CanReadFast(bk, nb * 4))
	{
		s.Note("reaction map: buckets not readable");
		return;
	}
	char why[260];
	for (uint32_t b = 0; b < nb; b++)
		for (uint8_t *e = bk[b]; e && entries < 4000000; e = *(uint8_t **)e)
		{
			if (!CanReadFast(e, 0xC)) { stale++; s.Note("reaction map: entry not readable"); break; }
			entries++;
			uint8_t *key = *(uint8_t **)(e + 4);
			uint8_t *kt = CanReadFast(key, 0x14) ? *(uint8_t **)(key + 4) : nullptr;
			bool keyOk = kt && CanReadFast(kt, 0x30) && ValueInTile(key, kt);
			bool keyOurs = kt && s.tileSet.count(kt);
			if (!keyOk)
			{
				stale++;
				if (keyOurs) staleOurs++;
				snprintf(why, sizeof why, "reaction map: key %p (tile %p %s) is not a live value", (void *)key, (void *)kt, kt ? TilePathOf(kt).c_str() : "-");
				s.Note(why);
			}
			int guard = 0;
			for (uint8_t *nd = *(uint8_t **)(e + 8); nd && guard < 400000; nd = *(uint8_t **)(nd + 4), guard++)
			{
				if (!CanReadFast(nd, 8)) { stale++; s.Note("reaction map: list node not readable"); break; }
				nodes++;
				uint8_t *it = *(uint8_t **)nd;
				uint8_t *dt = CanReadFast(it, 0x14) ? *(uint8_t **)(it + 4) : nullptr;
				if (dt && CanReadFast(dt, 0x30) && ValueInTile(it, dt)) continue;
				stale++;
				bool ours = (dt && s.tileSet.count(dt)) || keyOurs;
				if (ours) staleOurs++;
				snprintf(why, sizeof why, "reaction map: %s value %X of %s -> dependent %p (tile %p %s) is not a live value",
					keyOk ? "" : "(stale key)", keyOk ? *(uint32_t *)key : 0, keyOk ? TilePathOf(kt).c_str() : "-", (void *)it,
					(void *)dt, (dt && CanReadFast(dt, 0x30)) ? TilePathOf(dt).c_str() : "-");
				s.Note(why);
			}
		}
}

static void HexDump(const char *what, uintptr_t a, size_t n)
{
	Log("  %s: %u bytes at %08X", what, (unsigned)n, (unsigned)a);
	for (size_t o = 0; o < n; o += 16)
	{
		char line[100];
		int k = snprintf(line, sizeof line, "    %08X:", (unsigned)(a + o));
		char text[17] = {};
		for (size_t j = 0; j < 16 && o + j < n; j++)
		{
			const uint8_t *b = (const uint8_t *)(a + o + j);
			bool ok = CanReadFast(b, 1);
			if (ok) k += snprintf(line + k, sizeof line - k, " %02X", *b);
			else k += snprintf(line + k, sizeof line - k, " ??");
			text[j] = ok && *b >= 0x20 && *b < 0x7F ? (char)*b : '.';
		}
		Log("%s  %s", line, text);
	}
}

// what the first broken value looks like: the tile's values array (BSSimpleArray at +0x10: vtable, buffer +0x14, size
// +0x18, capacity +0x1C), its first slots with their ids, and the memory round the bad pointer
static void DumpBroken(const ValStats &s)
{
	if (!s.badTile || !CanReadFast(s.badTile, 0x30)) return;
	uint8_t *t = s.badTile;
	uint8_t **vals = *(uint8_t ***)(t + 0x14);
	uint32_t nv = *(uint32_t *)(t + 0x18), cap = *(uint32_t *)(t + 0x1C);
	Log("  broken: tile %p %s, slot %u, pointer %p; values array vtable %08X buffer %p size %u capacity %u",
		(void *)t, TilePathOf(t).c_str(), s.badSlot, (void *)s.badVal, *(uint32_t *)(t + 0x10), (void *)vals, nv, cap);
	if (nv <= 4096 && CanReadFast(vals, nv * 4))
		for (uint32_t i = 0; i < nv && i < 128; i++)
		{
			uint8_t *v = vals[i];
			if (CanReadFast(v, 0x14))
				Log("    slot %u: %p id %X tile %p float %g str %p actions %p", i, (void *)v, *(uint32_t *)v, *(void **)(v + 4),
					*(float *)(v + 8), *(void **)(v + 0xC), *(void **)(v + 0x10));
			else
				Log("    slot %u: %p (not readable)", i, (void *)v);
		}
	// what sits just BEFORE the buffer: 12-19 01:50 slot 0 had only its low byte zeroed (0xC1A7FC24 -> 0xC1A7FC00), the
	// mark of a string terminator written one byte past the block in front - its text names the writer
	HexDump("before the buffer", (uintptr_t)vals - 0x100, 0x100);
	HexDump("buffer (to capacity + 0x40)", (uintptr_t)vals, std::min<size_t>((size_t)std::max(nv, cap) * 4 + 0x40, 0x440));
	HexDump("round the bad pointer", (uintptr_t)s.badVal - 0x40, 0xA0);
}

// "module+offset" for a code address: the game image, a plugin DLL, or memory no module owns (a hook's trampoline)
static std::string CodeOwner(uint32_t a)
{
	char out[400];
	if (InGameImage(a)) { snprintf(out, sizeof out, "FalloutNV.exe %08X", a); return out; }
	HMODULE m = nullptr;
	if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCSTR)(uintptr_t)a, &m) && m)
	{
		char path[MAX_PATH] = {};
		GetModuleFileNameA(m, path, sizeof path);
		const char *nm = strrchr(path, '\\');
		snprintf(out, sizeof out, "%s+%X (base %p)", nm ? nm + 1 : path, (unsigned)(a - (uint32_t)(uintptr_t)m), (void *)m);
		return out;
	}
	snprintf(out, sizeof out, "%08X (no module)", a);
	return out;
}

// every call / jump in an engine function's live code (hooks and inline patches show up as targets outside the
// game image), plus where a jmp at the very start leads, following up to 4 jumps (hook -> trampoline -> ...)
static void CodeTargets(const char *what, uint32_t a, uint32_t n)
{
	HexDump(what, a, n);
	uint32_t e = a;
	for (int hop = 0; hop < 4 && CanReadFast((void *)(uintptr_t)e, 6); hop++)
	{
		const uint8_t *b = (const uint8_t *)(uintptr_t)e;
		uint32_t to;
		if (b[0] == 0xE9) to = e + 5 + *(int32_t *)(b + 1);
		else if (b[0] == 0xFF && b[1] == 0x25 && CanReadFast(*(void **)(b + 2), 4)) to = **(uint32_t **)(b + 2);
		else if (b[0] == 0x68 && b[5] == 0xC3) to = *(uint32_t *)(b + 1);
		else break;
		Log("    entry hop %d: %08X -> %s", hop + 1, e, CodeOwner(to).c_str());
		if (hop == 0 && !InGameImage(to)) HexDump("      hook code", to, 0x40);
		e = to;
	}
	for (uint32_t o = 0; o + 5 <= n; o++)
	{
		const uint8_t *b = (const uint8_t *)(uintptr_t)(a + o);
		if (!CanReadFast(b, 5) || (b[0] != 0xE8 && b[0] != 0xE9)) continue;
		uint32_t to = a + o + 5 + *(int32_t *)(b + 1);
		if (InGameImage(to)) continue;	// ordinary engine calls (and false hits on data bytes) stay quiet
		if (!CanReadFast((void *)(uintptr_t)to, 1)) continue;
		Log("    +%03X %s -> %s", o, b[0] == 0xE8 ? "call" : "jmp ", CodeOwner(to).c_str());
	}
}

static void SetRebuildBad(bool bad)
{
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	void *root = hud ? *(void **)(hud + 4) : nullptr;
	void *rb = SlotChild(root, "HSFRb");
	if (rb) SlotSet(rb, "_bad", bad ? 1.0f : 0.0f);
}

static std::string HudState()
{
	char buf[400];
	snprintf(buf, sizeof buf, "editing %d, show all %g, marks %g (near %g), Mk0On %g Mk1On %g Mk0Ds \"%s\", rebuild %g",
		g_editing ? 1 : 0, ReadUi("HUDMainMenu/_HSF+SysShowAll", -1), ReadUi("HUDMainMenu/_HSF+MkCount", -1),
		ReadUi("HUDMainMenu/_HSF+MkNear", -1), ReadUi("HUDMainMenu/_HSF+Mk0On", -1), ReadUi("HUDMainMenu/_HSF+Mk1On", -1),
		ReadUiText("HUDMainMenu/_HSF+Mk0Ds").c_str(), ReadUi(kRebuildTile + "/_g", -1));
	return buf;
}

// The whole check: every value under HSF_Skin, then the reaction map. Returns true when HSF_Skin holds a broken one.
// withState: also log what the HUD was doing (script expressions - not from inside a running script's event)
static bool ValueCheckAll(const char *why, bool withState)
{
	if (!g_slotsGame) return false;
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	void *root = hud ? *(void **)(hud + 4) : nullptr;
	uint8_t *skin = (uint8_t *)SlotChild(root, "HSF_Skin");
	if (!skin) { Log("value check (%s): no HSF_Skin", why); return false; }
	LARGE_INTEGER f, t0, t1, t2;
	QueryPerformanceFrequency(&f);
	QueryPerformanceCounter(&t0);
	g_okPages.clear();
	ValStats s;
	CheckTileValues(skin, "HSF_Skin", 0, s);
	QueryPerformanceCounter(&t1);
	int entries, nodes, stale, staleOurs;
	CheckReactionMap(s, entries, nodes, stale, staleOurs);
	QueryPerformanceCounter(&t2);
	g_okPages.clear();
	double ms1 = (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)f.QuadPart;
	double ms2 = (double)(t2.QuadPart - t1.QuadPart) * 1000.0 / (double)f.QuadPart;
	bool bad = s.broken > 0 || staleOurs > 0;
	Log("value check (%s): HSF_Skin %d tiles %d values - %d broken, %d out of order (%.1f ms); reaction map %d entries %d dependents - %d not live, %d of them HSF_Skin's (%.1f ms)%s",
		why, s.tiles, s.values, s.broken, s.order, ms1, entries, nodes, stale, staleOurs, ms2, bad ? " - BROKEN" : "");
	for (auto &n : s.notes) Log("  %s", n.c_str());
	if (bad)
	{
		if (withState) Log("  HUD state: %s", HudState().c_str());
		static double dumpedGen = -2;
		double gen = -1;
		uint8_t *rb = (uint8_t *)SlotChild(root, "HSFRb");
		if (rb) gen = SlotGet(rb, "_g", -1);
		if (gen != dumpedGen) { dumpedGen = gen; DumpBroken(s); }
		if (!g_valChkBad) SetRebuildBad(true);
		g_valChkBad = true;
	}
	return bad;
}

static void ValueCheckEvent(void *, void *)
{
	ValueCheckAll("before rebuild", false);
}

static std::string SlotGetStr(void *tile, const char *name)
{
	int id = SlotId(name);
	if (id < 10000 || !tile) return "";
	uint8_t *v = (uint8_t *)((TileFindValueFn)0x00A00E90)(tile, id);
	if (!v) return "";
	const char *str = *(const char **)(v + 0xC);
	std::string r;
	for (int i = 0; str && i < 128 && CanReadFast(str + i, 1) && str[i]; i++) r += str[i];
	return r;
}

// One check of the tiles under HSF_Skin (no reaction map, ~2 ms): on the first broken value it logs where, dumps it and
// sets HSFRb/_bad. where = what just happened (a widget built, a frame).
static bool ValueWatch(const std::string &where)
{
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	void *root = hud ? *(void **)(hud + 4) : nullptr;
	uint8_t *skin = (uint8_t *)SlotChild(root, "HSF_Skin");
	if (!skin) return false;
	g_okPages.clear();
	ValStats s;
	CheckTileValues(skin, "HSF_Skin", 0, s);
	g_okPages.clear();
	if (s.broken == 0) return false;
	Log("value check: FIRST BROKEN value seen %s (frame %u) - %d broken of %d values in %d tiles", where.c_str(), g_loopCount,
		s.broken, s.values, s.tiles);
	for (auto &n : s.notes) Log("  %s", n.c_str());
	DumpBroken(s);
	SetRebuildBad(true);
	g_valChkBad = true;
	return true;
}

// [Debug] ValueCheck=2: Loader.gek / AddonOne.gek dispatch FORESKIN:ValueStep after every widget they build
static void ValueStepEvent(void *, void *)
{
	if (g_valChkWant < 2 || g_valChkBad || !g_slotsGame) return;
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	void *root = hud ? *(void **)(hud + 4) : nullptr;
	uint8_t *ed = (uint8_t *)SlotChild(root, "HSFEd");
	int n = ed ? (int)SlotGet(ed, "_wn", 0) : 0;
	std::string name = n > 0 ? SlotGetStr(ed, SlotTraitName("_w", n - 1)) : "";
	ValueWatch("right after building widget " + std::to_string(n - 1) + " (" + name + ")");
}

// FORESKIN.ini [Debug] ValueCheck=1 / 2: every tile under HSF_Skin every 10 frames (also while it is being built)
static void ValueCheckTick()
{
	if (!g_slotsGame || !g_script) return;
	if (g_valChkWant < 0)
	{
		std::string v = ReadIniValue(g_root + "Data\\Config\\FORESKIN\\FORESKIN.ini", "Debug", "ValueCheck");
		g_valChkWant = atoi(v.c_str());
		if (g_valChkWant < 0) g_valChkWant = 0;
		Log("value check: %s (FORESKIN.ini [Debug] ValueCheck) - the whole check also runs before every rebuild",
			g_valChkWant >= 2 ? "on, HSF_Skin every 10 frames and after every widget built" : g_valChkWant ? "on, HSF_Skin every 10 frames" : "off");
		if (g_valChkWant)
		{
			// the engine code Stewie's Tweaks bMenus patches (GetOrCreateTraitValue 0xA01000, its 27 bytes at 0xA0101B),
			// the array insert it calls (0xA0CD50) and RemoveFromReactions (0xA09200) - live, decrypted
			CodeTargets("code GetOrCreateTraitValue", 0x00A01000, 0x160);
			CodeTargets("code BSSimpleArray::Insert", 0x00A0CD50, 0x1B0);
			CodeTargets("code Value::RemoveFromReactions", 0x00A09200, 0x20);
			// v3: the string / trait-name / value-lifetime code (hooked by itr-nvse, Stewie bMenus, Psycho...)
			CodeTargets("code Value::SetString", 0x00A0A300, 0x120);
			CodeTargets("code Value::SetFloat", 0x00A0A270, 0x90);
			CodeTargets("code Value::~Value", 0x00A09330, 0x60);
			CodeTargets("code Value::UpdateReactions", 0x00A09410, 0x60);
			CodeTargets("code TraitNameToID", 0x00A00940, 0x180);
			CodeTargets("code Tile_Release", 0x009FF690, 0x100);
		}
	}
	if (!g_valChkWant) return;
	bool ready = ReadUi("HUDMainMenu/_HSF+SysIsSkinReady", 1) > 0.5;
	if (ready)
	{
		double gen = ReadUi(kRebuildTile + "/_g", 0);
		if (gen != g_valChkGen)
		{
			// a new HUD: the old broken tile went with the old one (the rebuild did run) - start clean
			bool first = g_valChkGen < 0;
			g_valChkGen = gen;
			if (!first || !g_valChkBad)
			{
				g_valChkBad = false;
				SetRebuildBad(false);
			}
			ValueCheckAll("skin ready", true);
		}
	}
	if (g_valChkBad) return;
	if (ValueWatch(ready ? "in a game frame" : "while the HUD is built (skin not ready yet)"))
	{
		Log("  HUD state: %s", HudState().c_str());
		ValueCheckAll("after the first broken value", true);
	}
}

// The HUD was built again (Rebuild.gek: a skin switch, or the StressRebuild test): the snapshot of what it was built
// from is out of date - take a new one once the new HUD is ready.
static void CheckRebuilt()
{
	if (!g_builtTaken || !g_script) return;
	double gen = ReadUi(kRebuildTile + "/_g", 0);
	if (gen == g_snapGen) return;
	Log("HUD built again (rebuild %g) - a new built snapshot follows", gen);
	g_builtTaken = false;
	g_snapNotReady = 0;
	g_restart.clear();
	g_optRebuild.clear();
	g_rebuildAsked = false;
}

// ---------------------------------------------------------------- mouse buttons kept from the game (S.A.C.K. mouse mode, F11)
// DisableControl 4 / DisableKey 256 are one shared on/off flag per key in xNVSE: any mod's EnableControl 4 clears both,
// and TapControl / HoldControl only need it clear - a player's gun fired on clicks in the loot grid and the editor
// (QQ report 2026-12-17). Psycho Engine Fixes' dashboard (psycho-engine-fixes-helper/src/input.rs) shows the way that
// holds: the game's DirectInput mouse (OSInputGlobals 0x011F35CC +0x30 = xNVSE's wrapper device) gets a vtable hook on
// GetDeviceState (slot 9) that calls the original first - xNVSE has then read the real buttons (IsKeyPressed 256 2 still
// sees them) and applied its own taps / holds - and clears rgbButtons before the game reads them (fnv_decomp: the attack
// reads only this state, Controls_UpdateValues 0xA23010 -> +0x1B30). Movement and the wheel stay. After the block
// ends the buttons stay cleared until they are all up, else a button still held would reach the game as a fresh press.
// Not covered: a pad (XInput), VATS ForceUserAction, UseWeapon / FireWeapon.
typedef HRESULT(__stdcall *DIGetStateFn)(void *, DWORD, void *);
static DIGetStateFn g_origDIGetState = nullptr;
static void *volatile g_diMouse = nullptr;
static volatile LONG g_mouseBlock = 0;		// 1 = clear the buttons (set by the main loop)
static volatile LONG g_mouseLinger = 0;	// 1 = block over, buttons cleared until all are up
static volatile LONG g_mouseEaten = 0;		// presses kept from the game (for the log)
static BYTE g_mousePrev[8] = {};
static bool g_mouseHookTried = false;

static volatile LONG g_wheel = 0;	// for the editor's panel (OnPresent)

static HRESULT __stdcall HookDIGetState(void *dev, DWORD size, void *data)
{
	HRESULT hr = g_origDIGetState(dev, size, data);
	if (FAILED(hr) || !data || dev != g_diMouse || size < 16) return hr;
	if (g_editing && !g_paused)
	{
		LONG *wheel = (LONG *)data + 2;		// lZ: the turn since the last look, 120 a notch
		InterlockedExchangeAdd(&g_wheel, *wheel);
		if (g_wantCapture) *wheel = 0;		// over the panel: not for the game's camera
	}
	if (!g_mouseBlock && !g_mouseLinger) return hr;
	BYTE *b = (BYTE *)data + 12;	// DIMOUSESTATE(2): lX lY lZ, then rgbButtons[4] / [8]
	int n = size >= 20 ? 8 : 4;
	bool any = false;
	for (int i = 0; i < n; i++)
	{
		if (b[i] && !g_mousePrev[i]) InterlockedIncrement(&g_mouseEaten);
		g_mousePrev[i] = b[i];
		if (b[i]) any = true;
		b[i] = 0;
	}
	if (!g_mouseBlock && !any) g_mouseLinger = 0;
	return hr;
}

static void *GameMouseDevice()
{
	uint8_t *in = *(uint8_t **)0x011F35CC;	// OSInputGlobals *
	return in ? *(void **)(in + 0x30) : nullptr;
}

static void HookMouseDevice(void *dev)
{
	g_mouseHookTried = true;
	void **vt = dev ? *(void ***)dev : nullptr;
	if (!vt)
	{
		Log("mouse block: no game mouse device - clicks are not kept from the game");
		return;
	}
	if (vt[9] == (void *)&HookDIGetState) return;
	DWORD old;
	if (!VirtualProtect(&vt[9], sizeof(void *), PAGE_EXECUTE_READWRITE, &old))
	{
		Log("mouse block: hook failed (%lu) - clicks are not kept from the game", GetLastError());
		return;
	}
	g_origDIGetState = (DIGetStateFn)vt[9];
	vt[9] = (void *)&HookDIGetState;
	VirtualProtect(&vt[9], sizeof(void *), old, &old);
	Log("mouse block: GetDeviceState hooked (device %p, was %p)", dev, (void *)g_origDIGetState);
}

// Every frame: the buttons are kept from the game while F11 edits (no game menu over it) or S.A.C.K. is in mouse mode.
static void UpdateMouseBlock()
{
	if (!g_slotsGame) return;	// the addresses above are 1.4.0.525's
	static bool sack = false, ovum = false;
	static int why = 0;
	if ((g_loopCount % 120) == 1) {
		sack = UiExists("HUDMainMenu/HSF_Root/SACK");
		ovum = UiExists("HUDMainMenu/HSF_Root/OVUM");
	}
	int want = 0;
	if (ReadNumber(CachedExpr("MenuMode"), 0) < 0.5)
	{
		if (g_editing && !g_paused) want = 1;
		else if (sack && ReadUi("HUDMainMenu/HSF_Root/SACK/_mm", 0) > 0.5) want = 2;
		else if (ovum && ReadUi("HUDMainMenu/HSF_Root/OVUM/_mm", 0) > 0.5) want = 3;
	}
	void *dev = GameMouseDevice();
	if (want && (!g_mouseHookTried || dev != g_diMouse)) HookMouseDevice(dev);
	g_diMouse = dev;
	if (want && !g_origDIGetState) want = 0;
	if ((want != 0) != (g_mouseBlock != 0))
	{
		if (want)
		{
			g_mouseLinger = 0;
			g_mouseEaten = 0;
			Log("mouse block: buttons kept from the game (%s)", want == 1 ? "editor" : want == 2 ? "S.A.C.K. mouse mode" : "O.V.U.M.");
		}
		else
		{
			g_mouseLinger = 1;
			Log("mouse block: buttons given back once let go (%s, %ld presses kept from the game)",
				why == 1 ? "editor" : why == 2 ? "S.A.C.K. mouse mode" : "O.V.U.M.", (long)g_mouseEaten);
		}
		g_mouseBlock = want ? 1 : 0;
	}
	if (want) why = want;
}

static void OnMainLoop()
{
	g_loopCount++;
	LongList ids;
	if (NextLongList(&ids)) Log("xNVSE ids: %u free ids in the list at +%X, %u in use", ids.free, ids.at, ids.used);
	CheckRebuilt();
	if ((g_loopCount % 10) == 1) TileDumpTick();
	if ((g_loopCount % 10) == 6) ValueCheckTick();
	if ((g_loopCount % 120) == 1)
	{
		if (g_br.exHudR)
		{
			g_hudRGB[0] = (float)ReadNumber(g_br.exHudR, 255);
			g_hudRGB[1] = (float)ReadNumber(g_br.exHudG, 182);
			g_hudRGB[2] = (float)ReadNumber(g_br.exHudB, 66);
		}
		RunScript(g_br.scHasDLL);
		TakeBuiltSnapshot();
	}
	CheckReread();
	ProcessLive();

	bool editing = ReadNumber(g_br.exEditing, 0) > 0.5;
	if (editing && !g_editing)
	{
		Log("editor opened (typed chars so far %u, key changes %u)", g_chars, g_keys);
		g_resetKeys = true;
		LoadSkin();
		TakeOriginals();
		// skin.backup.ini = the skin as it was when the editor opened. A file copy: EditStart.gek can only write files
		// under 15000 characters (xNVSE's 16 KB format buffer), and the EFT skin.ini is larger.
		// (not from a file that has no [Skin] - one that broke off while it was written: the old copy is worth more then)
		bool whole = false;
		for (const IniLine &l : g_skin.lines)
			if (l.file == 0 && l.kind == IniLine::kSection && IniEquals(l.section, "Skin")) whole = true;
		if (g_skin.loaded && !whole) Log("skin backup: %s has no [Skin] - skin.backup.ini stays as it is", g_skin.path.c_str());
		if (g_skin.loaded && whole && !g_skin.path.empty())
		{
			size_t cut = g_skin.path.find_last_of("\\/");
			std::string bak = (cut == std::string::npos ? std::string() : g_skin.path.substr(0, cut + 1)) + "skin.backup.ini";
			if (CopyFileA(g_skin.path.c_str(), bak.c_str(), FALSE))
				Log("skin backup: %s copied to skin.backup.ini", g_skin.path.c_str());
			else
				Log("skin backup: copy of %s FAILED (Windows error %lu)", g_skin.path.c_str(), GetLastError());
		}
		ClearHistory();
		g_status.clear();
		g_lastChanSel = -2;
		g_showAll = true;
		g_showAllSent = true;
		g_scopeDirty = true;
		g_prmSent = -1;
		g_watchSel = -100;
		g_restartDirty = true;
		Log("skin %s: %u lines, %u widgets, %s line breaks", g_skinName.c_str(), (unsigned)g_skin.lines.size(),
			(unsigned)g_widgets.size(), g_skin.crlf ? "CRLF" : "LF");
		if (g_valChkWant == 1) ValueCheckAll("editor opened", true);
	}
	else if (!editing && g_editing)
	{
		if (!g_pickId.empty()) FinishPick();
		FlushOptColor(true);
		if (g_grpDrag >= 0)
		{
			EndGroupDrag(false);
			ImGui::ClearActiveID();	// (or the button lets go at the next opening)
		}
		g_waitPeekKey = false;
		ClearHistory();	// (opening it starts a new one)
		Log("editor closed");
		if (g_valChkWant == 1) ValueCheckAll("editor closed", true);
	}
	g_editing = editing;
	bool paused = g_editing && ReadNumber(CachedExpr("GetUIFloat \"HUDMainMenu/HSF_Root/HSF_Skin/HSFEd/_pm\""), 0) > 0.5;
	if (paused != g_paused) Log(paused ? "game menu open - panel hidden" : "game menu closed - panel back");
	g_paused = paused;
	if (g_paused)
	{
		g_wantCapture = false;
		g_wantText = false;
	}
	UpdateMouseBlock();

	KeepKeysBlocked(g_editing && (g_wantText || g_waitPeekKey));

	bool cap = g_editing && (g_wantCapture || g_playerMode);	// player mode: nothing on the HUD is picked or dragged
	if (cap != g_capSent)
	{
		RunScript(cap ? g_br.scCapOn : g_br.scCapOff);
		g_capSent = cap;
	}
	if (!g_editing) return;

	double sel = ReadNumber(g_br.exSel, -1);
	if (sel != g_lastChanSel)
	{
		if (g_lastChanSel != -2 && sel >= 0 && sel < (double)g_widgets.size()) g_sel = (int)sel;
		g_lastChanSel = sel;
	}
	if (ReadNumber(g_br.exDragReq, 0) > 0.5) ApplyHudDrag();
	if (g_br.exStkReq && ReadNumber(g_br.exStkReq, 0) > 0.5) ApplyStockDrag();

	if (g_showAll != g_showAllSent)
	{
		RunScript(g_showAll ? g_br.scShowAllOn : g_br.scShowAllOff);
		g_showAllSent = g_showAll;
		g_scopeDirty = true;
	}
	if (g_scopeDirty || g_scope != g_scopeSent || (g_scope < 0 && g_sel != g_scopeSelSent))
	{
		PushScope();
		g_scopeDirty = false;
		g_scopeSent = g_scope;
		g_scopeSelSent = g_sel;
	}
	if (g_editing && (g_prmSent != g_prmType || g_prmStateSent != PrmStateKey())) PushPrmSample();
	if (g_sel != g_watchSel)
	{
		g_watchSel = g_sel;
		g_watchExpr = g_valueExpr = g_parentExpr = g_vrExpr = nullptr;
		if (g_sel >= 0 && g_sel < (int)g_widgets.size())
		{
			const WidgetInfo &w = g_widgets[g_sel];
			std::string e = "GetUIFloat \"HUDMainMenu/HSF_Root/HSF_Skin/HSF_" + w.name + "/visible\"";
			g_watchExpr = g_script->CompileExpression(e.c_str());
			e = "GetUIFloat \"HUDMainMenu/HSF_Root/HSF_Skin/HSF_" + w.name + "/_vr\"";
			g_vrExpr = g_script->CompileExpression(e.c_str());
			if (!w.parent.empty())
			{
				e = "GetUIFloat \"HUDMainMenu/HSF_Root/HSF_Skin/HSF_" + w.parent + "/visible\"";
				g_parentExpr = g_script->CompileExpression(e.c_str());
			}
			std::string val = g_skin.Get(w.name, "Value");
			bool plain = !val.empty();
			for (char ch : val)
				if (!isalnum((unsigned char)ch)) plain = false;
			if (plain)
			{
				e = "GetUIFloat \"HUDMainMenu/_HSF+" + val + "\"";
				g_valueExpr = g_script->CompileExpression(e.c_str());
			}
		}
	}
	g_selOnScreen = g_watchExpr ? ReadNumber(g_watchExpr, -999) : -999;
	g_parentVis = g_parentExpr ? ReadNumber(g_parentExpr, -999) : -999;
	g_valueVal = g_valueExpr ? ReadNumber(g_valueExpr, -999) : -999;
	g_vrNow = g_vrExpr ? ReadNumber(g_vrExpr, 0) : 0;
	for (int i = 0; i < kWatchCount; i++) g_chanVal[i] = ReadNumber(g_chanExpr[i], 0);

}

// ---------------------------------------------------------------- window messages (keyboard for ImGui)
static ImGuiKey MapKey(WPARAM vk)
{
	switch (vk)
	{
	case VK_TAB: return ImGuiKey_Tab;
	case VK_LEFT: return ImGuiKey_LeftArrow;
	case VK_RIGHT: return ImGuiKey_RightArrow;
	case VK_UP: return ImGuiKey_UpArrow;
	case VK_DOWN: return ImGuiKey_DownArrow;
	case VK_HOME: return ImGuiKey_Home;
	case VK_END: return ImGuiKey_End;
	case VK_DELETE: return ImGuiKey_Delete;
	case VK_BACK: return ImGuiKey_Backspace;
	case VK_RETURN: return ImGuiKey_Enter;
	case VK_ESCAPE: return ImGuiKey_Escape;
	case 'A': return ImGuiKey_A;
	case 'C': return ImGuiKey_C;
	case 'F': return ImGuiKey_F;
	case 'V': return ImGuiKey_V;
	case 'X': return ImGuiKey_X;
	case 'Z': return ImGuiKey_Z;
	case 'Y': return ImGuiKey_Y;
	}
	return ImGuiKey_None;
}

// The game window gets no key messages (DirectInput keyboard), so the keyboard is polled instead.

static void PollKeyboard(ImGuiIO &io)
{
	bool shift = (GetAsyncKeyState(VK_SHIFT) & 0x8000) != 0;
	bool ctrl = (GetAsyncKeyState(VK_CONTROL) & 0x8000) != 0;
	bool alt = (GetAsyncKeyState(VK_MENU) & 0x8000) != 0;
	io.AddKeyEvent(ImGuiMod_Ctrl, ctrl);
	io.AddKeyEvent(ImGuiMod_Shift, shift);
	io.AddKeyEvent(ImGuiMod_Alt, alt);
	BYTE ks[256] = {};
	if (shift) ks[VK_SHIFT] = 0x80;
	ks[VK_NUMLOCK] = 0x01;
	if (GetKeyState(VK_CAPITAL) & 1) ks[VK_CAPITAL] = 0x01;
	// AltGr (the right Alt; Windows reports Ctrl with it): the third sign of a key, @ { [ ] } | \ on many keyboards
	bool altgr = (GetAsyncKeyState(VK_RMENU) & 0x8000) != 0;
	if (altgr) ks[VK_CONTROL] = ks[VK_MENU] = ks[VK_LCONTROL] = ks[VK_RMENU] = 0x80;
	for (int vk = 8; vk < 256; vk++)
	{
		if (vk == VK_SHIFT || vk == VK_CONTROL || vk == VK_MENU || (vk >= 0xA0 && vk <= 0xA5) || vk == VK_CAPITAL) continue;
		bool down = (GetAsyncKeyState(vk) & 0x8000) != 0;
		if (g_resetKeys)
		{
			g_prevKey[vk] = down;
			continue;
		}
		if (down == g_prevKey[vk]) continue;
		g_prevKey[vk] = down;
		g_keys++;
		ImGuiKey k = MapKey((WPARAM)vk);
		if (k != ImGuiKey_None) io.AddKeyEvent(k, down);
		if (down && (altgr || (!ctrl && !alt)))
		{
			WCHAR buf[4];
			UINT sc = MapVirtualKeyW(vk, MAPVK_VK_TO_VSC);
			int n = ToUnicode(vk, sc, ks, buf, 4, 0);
			for (int i = 0; i < n; i++)
				if (buf[i] >= 32)
				{
					io.AddInputCharacterUTF16(buf[i]);
					g_chars++;
				}
		}
	}
	g_resetKeys = false;
}

// ---------------------------------------------------------------- D3D9
typedef HRESULT(__stdcall *ResetFn)(IDirect3DDevice9 *, D3DPRESENT_PARAMETERS *);
static ResetFn g_origReset = nullptr;

static HRESULT __stdcall HookReset(IDirect3DDevice9 *dev, D3DPRESENT_PARAMETERS *pp)
{
	if (g_devObjs)
	{
		ImGui_ImplDX9_InvalidateDeviceObjects();
		g_devObjs = false;
		Log("device reset - editor graphics released");
	}
	return g_origReset(dev, pp);
}

static void HookResetVtable(IDirect3DDevice9 *dev)
{
	void **vt = *(void ***)dev;
	DWORD old;
	if (VirtualProtect(&vt[16], sizeof(void *), PAGE_EXECUTE_READWRITE, &old))
	{
		g_origReset = (ResetFn)vt[16];
		vt[16] = (void *)&HookReset;
		VirtualProtect(&vt[16], sizeof(void *), old, &old);
		Log("Reset hooked");
	}
	else
		Log("Reset hook failed (%lu)", GetLastError());
}

static void ApplyStyle(float s)
{
	ImGuiStyle &st = ImGui::GetStyle();
	ImGui::StyleColorsDark(&st);
	st.WindowRounding = 4.0f;
	st.ChildRounding = 3.0f;
	st.FrameRounding = 3.0f;
	st.GrabRounding = 3.0f;
	st.WindowBorderSize = 1.0f;
	st.ChildBorderSize = 1.0f;
	st.WindowPadding = ImVec2(10, 10);
	st.ItemSpacing = ImVec2(8, 5);
	st.WindowTitleAlign = ImVec2(0.0f, 0.5f);
	ImVec4 *c = st.Colors;
	c[ImGuiCol_Text] = ImVec4(0.79f, 0.80f, 0.82f, 1.00f);
	c[ImGuiCol_TextDisabled] = ImVec4(0.54f, 0.56f, 0.59f, 1.00f);
	c[ImGuiCol_WindowBg] = ImVec4(0.106f, 0.114f, 0.125f, 0.97f);
	c[ImGuiCol_ChildBg] = ImVec4(0.090f, 0.095f, 0.105f, 1.00f);
	c[ImGuiCol_PopupBg] = ImVec4(0.106f, 0.114f, 0.125f, 0.98f);
	c[ImGuiCol_Border] = ImVec4(0.227f, 0.243f, 0.267f, 1.00f);
	c[ImGuiCol_Separator] = ImVec4(0.227f, 0.243f, 0.267f, 1.00f);
	c[ImGuiCol_TitleBg] = ImVec4(0.130f, 0.140f, 0.150f, 1.00f);
	c[ImGuiCol_TitleBgActive] = ImVec4(0.130f, 0.140f, 0.150f, 1.00f);
	c[ImGuiCol_FrameBg] = ImVec4(0.140f, 0.150f, 0.170f, 1.00f);
	c[ImGuiCol_FrameBgHovered] = ImVec4(0.190f, 0.200f, 0.220f, 1.00f);
	c[ImGuiCol_FrameBgActive] = ImVec4(0.230f, 0.240f, 0.270f, 1.00f);
	c[ImGuiCol_Button] = ImVec4(0.170f, 0.180f, 0.200f, 1.00f);
	c[ImGuiCol_ButtonHovered] = ImVec4(0.230f, 0.240f, 0.270f, 1.00f);
	c[ImGuiCol_ButtonActive] = ImVec4(0.86f, 0.64f, 0.25f, 0.50f);
	c[ImGuiCol_Header] = ImVec4(0.86f, 0.64f, 0.25f, 0.28f);
	c[ImGuiCol_HeaderHovered] = ImVec4(0.86f, 0.64f, 0.25f, 0.16f);
	c[ImGuiCol_HeaderActive] = ImVec4(0.86f, 0.64f, 0.25f, 0.40f);
	c[ImGuiCol_CheckMark] = kAmber;
	c[ImGuiCol_SliderGrab] = kAmber;
	c[ImGuiCol_SliderGrabActive] = kAmber;
	c[ImGuiCol_TextSelectedBg] = ImVec4(0.86f, 0.64f, 0.25f, 0.35f);
	c[ImGuiCol_ScrollbarGrab] = ImVec4(0.230f, 0.240f, 0.270f, 1.00f);
	st.ScaleAllSizes(s);
}

static std::string HsfIniPath();

// The font at the editor's size and the style scaled to it (first frame, and again when EditorScale changes).
static void BuildFontAndStyle()
{
	ImGuiIO &io = ImGui::GetIO();
	g_scale = g_baseScale * g_uiMul;
	if (g_scale < 0.4f) g_scale = 0.4f;
	if (g_scale > 4.0f) g_scale = 4.0f;
	io.Fonts->Clear();
	ImFontConfig cfg;
	cfg.FontDataOwnedByAtlas = false;
	io.Fonts->AddFontFromMemoryTTF((void *)hsf_font_cousine, (int)hsf_font_cousine_len, floorf(17.0f * g_scale), &cfg);
	ImGui::GetStyle() = ImGuiStyle();	// ScaleAllSizes multiplies: start from the unscaled sizes each time
	ApplyStyle(g_scale);
	// ScaleAllSizes truncates MouseCursorScale: below 1440 lines (g_scale < 1) it became 0, ImGui's own cursor was not
	// drawn and the game's cursor (drawn before ImGui) vanished under the editor window (Nexus report, 2026-12-02)
	ImGui::GetStyle().MouseCursorScale = g_scale < 1.0f ? 1.0f : g_scale;
}

static float ReadUiMul()
{
	float m = (float)atof(ReadIniValue(HsfIniPath(), "General", "EditorScale").c_str());
	if (m <= 0) m = 1.0f;
	if (m < 0.5f) m = 0.5f;
	if (m > 2.5f) m = 2.5f;
	return m;
}

// Folded rows of the widget list (lower-case widget names, "#prompt|<group>" for a prompt group), kept between game
// sessions in FORESKIN_editor.ini as [HSFList][Folds] Folded=<key> lines (ImGui writes that file).
static std::set<std::string> g_folded;
static void *FoldReadOpen(ImGuiContext *, ImGuiSettingsHandler *, const char *name)
{
	return strcmp(name, "Folds") == 0 ? (void *)&g_folded : nullptr;
}
static void FoldReadLine(ImGuiContext *, ImGuiSettingsHandler *, void *, const char *line)
{
	if (strncmp(line, "Folded=", 7) == 0 && line[7]) g_folded.insert(line + 7);
}
static void FoldWriteAll(ImGuiContext *, ImGuiSettingsHandler *h, ImGuiTextBuffer *buf)
{
	buf->appendf("[%s][Folds]\n", h->TypeName);
	for (auto &k : g_folded) buf->appendf("Folded=%s\n", k.c_str());
	buf->append("\n");
}
static void SetFolded(const std::string &key, bool folded)
{
	bool was = g_folded.count(key) > 0;
	if (was == folded) return;
	if (folded) g_folded.insert(key);
	else g_folded.erase(key);
	ImGui::MarkIniSettingsDirty();
}

static void InitImGui(IDirect3DDevice9 *dev, float height)
{
	IMGUI_CHECKVERSION();
	ImGui::CreateContext();
	ImGuiIO &io = ImGui::GetIO();
	// the editor window's place and size are kept here between game sessions (the small overlay windows are not)
	g_imguiIni = g_root + "Data\\Config\\FORESKIN\\FORESKIN_editor.ini";
	io.IniFilename = g_imguiIni.c_str();
	{
		ImGuiSettingsHandler h;
		h.TypeName = "HSFList";
		h.TypeHash = ImHashStr("HSFList");
		h.ReadOpenFn = FoldReadOpen;
		h.ReadLineFn = FoldReadLine;
		h.WriteAllFn = FoldWriteAll;
		ImGui::AddSettingsHandler(&h);
	}
	io.LogFilename = nullptr;
	io.MouseDrawCursor = true;
	io.ConfigFlags |= ImGuiConfigFlags_NoMouseCursorChange;
	g_baseScale = height / 1440.0f;
	if (g_baseScale < 0.5f) g_baseScale = 0.5f;
	if (g_baseScale > 3.0f) g_baseScale = 3.0f;
	g_uiMul = ReadUiMul();
	BuildFontAndStyle();
	ImGui_ImplDX9_Init(dev);
	HookResetVtable(dev);
	QueryPerformanceFrequency(&g_freq);
	QueryPerformanceCounter(&g_last);
	g_imgui = true;
	Log("ImGui %s ready, scale %.2f (x%.2f), window settings in %s", IMGUI_VERSION, g_scale, g_uiMul, g_imguiIni.c_str());
}

// ---------------------------------------------------------------- help texts
static const char *HelpFor(const std::string &key)
{
	static const struct { const char *key, *text; } help[] = {
		{"X", "Horizontal offset in pixels (at the skin's BaseHeight) from the anchor point. Drag, or double-click to type."},
		{"Y", "Vertical offset in pixels from the anchor point. Negative moves up."},
		{"Anchor", "Which point of the screen (or of the parent) the widget is placed from."},
		{"Pivot", "Which point of the widget sits on the anchor. Empty = same as the anchor."},
		{"Size", "Width x height in pixels. For text: the letter size in pixels."},
		{"Width", "Width in pixels."},
		{"Height", "Height in pixels."},
		{"PipSize", "Size of one pip, width x height in pixels."},
		{"Count", "Number of pips."},
		{"Gap", "Distance from one pip to the next, in pixels."},
		{"Enabled", "0 hides the widget and everything placed inside it."},
		{"ShowWhen", "Condition with channels, e.g. WpnIsOut & !StIsInPowerArmor. Empty = always."},
		{"Text", "Shown text. {Channel} is replaced by its value, e.g. {AmmoClip}."},
		{"Align", "Left, Center or Right."},
		{"Color", "R,G,B or R,G,B,A (0-255), or a palette name like @Bone."},
		{"Font", "VUI uses your HUD font; a number picks a game font."},
		{"Shadow", "Shadow distance in pixels, 0 = none."},
		{"MaxWidth", "Longest the text may be, in pixels. Longer text shrinks and/or goes on in the next line (Fit). Needs a restart to add or remove."},
		{"Fit", "What a text longer than MaxWidth does: Wrap (default, next line), Shrink (smaller letters) or Both (smaller, then next line)."},
		{"MinFit", "Smallest letter size Fit may shrink to, in percent of Size (Shrink 50, Both 70)."},
		{"Outline", "Outer black line around the bar, in pixels. 0 = none (from 0 to more needs a restart)."},
		{"Frame", "Coloured frame inside the outline, in pixels. 0 = none (from 0 to more needs a restart)."},
		{"Recess", "Dark inner border between the frame and the fill, in pixels."},
		{"Fov", "How many degrees of view the strip shows."},
		{"CenterX", "Where the heading sits, in pixels from the left edge. Empty = the middle."},
		{"StripTexture", "One picture for all 360 degrees (bearing 0 at its left edge), drawn instead of the line, ticks and letters. game:Interface/HUD/glow_hud_comp_direction_strip is the game's own (needs a restart)."},
		{"StripAtlas", "The game atlas the strip picture is a piece of: Interface\\InterfaceShared.tai for the game's own (needs a restart)."},
		{"StripY", "Top of the strip picture inside the compass."},
		{"StripHeight", "Height of the strip picture. Empty = the compass height."},
		{"MarkerPeopleSize", "Size of the people markers. Empty = Marker size."},
		{"MarkerPeopleY", "Top of the people markers. Empty = Markers Y."},
		{"LineWidth", "Thickness of the compass line, in pixels."},
		{"CapHeight", "Height of the end caps of the compass line."},
		{"TickSize", "Size of the ticks under the letters, width x height."},
		{"LetterSize", "Compass letter size in pixels."},
		{"LetterFont", "Font of the compass letters: VUI or a game font."},
		{"Texture", "Picture file inside the skin folder (rad.dds), lib:name for the shared FORESKIN library, or game:path for the game's own textures (game:Interface/HUD/hud_icon_armor)."},
		{"Atlas", "The game atlas the texture is a piece of, e.g. Interface\\InterfaceShared.tai for most game HUD art (needs a restart)."},
		{"PipTexture", "Picture for every pip (skin folder, lib: or game:), stretched to the pip size. Empty = plain (needs a restart)."},
		{"Reverse", "1 = the pips light from the right end, the left ones go out first."},
		{"OverlayTexture", "Picture for the overlay part, inside the skin folder. Empty = plain."},
		{"Depth", "Drawing order: higher numbers are drawn on top."},
		{"Rotate", "Turns the widget about its middle, in degrees, clockwise (30; -90 stands a bar upright). A formula turns it live (HPRatio * 180). Its children turn with it. A number changes live; adding or removing it needs a restart."},
		{"Parent", "Widget this one is placed inside; it moves and hides with it."},
		{"Value", "Channel or formula that fills the bar, 0 to 1."},
		{"Fill", "Fill colour; A > B makes a gradient from empty to full."},
		{"Widget", "Kind of widget: Bar, Pips, Text, Icon, Rect, CompassStrip, Map."},
		{"MapRadius", "Round map: its radius in pixels. 0 or empty = 90 percent of half the width (reload the skin to see it)."},
		{"MapPicture", "Round map: 1 = the picture of the world map outside, 0 = always the radar. A number or a formula (reload the skin to see it)."},
		{"MapZoom", "Round map: how many times the whole world map is as wide as this one (reload the skin to see it)."},
		{"MapTurn", "Round map: 1 = turns with you, 0 = north is up (reload the skin to see it)."},
		{"MapLight", "Round map: a light veil over the picture, in percent (reload the skin to see it)."},
		{"MapPlaces", "Round map: 1 = the places you have found (reload the skin to see it)."},
		{"MapPeople", "Round map: 2 = everybody the compass shows, 1 = enemies only, 0 = nobody (reload the skin to see it)."},
		{"MapDoors", "Round map: 1 = doors near you (reload the skin to see it)."},
		{"MapQuest", "Round map: 1 = the targets of the active quest (reload the skin to see it)."},
	};
	for (auto &h : help)
		if (IniEquals(key, h.key)) return h.text;
	return nullptr;
}

static void HoverHelp(const std::string &key)
{
	if (key.empty()) return;
	if (ImGui::IsItemHovered())
	{
		const char *t = HelpFor(key);
		g_help = t ? t : (key + " - see the skin format guide");
	}
}

// ---------------------------------------------------------------- edit helpers
static std::string	g_activeField;
static float		g_activeNum = 0;
static char			g_activeText[1024];

static void Label(const char *text, const std::string &helpKey)
{
	ImGui::AlignTextToFramePadding();
	ImGui::TextDisabled("%s", text);
	HoverHelp(helpKey);
	ImGui::SameLine(150.0f * g_scale);
}

// (at least the decimals fmt has, more when the saved number has them - up to 3)
static std::string NumberFormat(float model, const char *fmt)
{
	int p = fmt[2] - '0';
	float m = 1;
	for (int i = 0; i < p; i++) m *= 10;
	while (p < 3 && fabsf(model * m - floorf(model * m + 0.5f)) > 0.001f * m) p++, m *= 10;
	return "%." + std::to_string(p) + (fmt + 3);
}

static bool EditNumber(const std::string &id, float model, float speed, float &out, const char *fmt0 = "%.0f")
{
	std::string fmts = NumberFormat(model, fmt0);
	const char *fmt = fmts.c_str();
	float v = (g_activeField == id) ? g_activeNum : model;
	ImGui::SetNextItemWidth(160.0f * g_scale);
	ImGui::DragFloat(("##" + id).c_str(), &v, speed, 0.0f, 0.0f, fmt);
	bool commit = false;
	if (ImGui::IsItemActive())
	{
		g_activeField = id;
		g_activeNum = v;
	}
	if (ImGui::IsItemDeactivatedAfterEdit() && fabsf(v - model) > 0.0005f)	// (Esc gives the old number back: nothing to save)
	{
		out = v;
		commit = true;
	}
	if (!ImGui::IsItemActive() && g_activeField == id) g_activeField.clear();
	return commit;
}

static bool EditString(const std::string &id, const std::string &model, float width, std::string &out)
{
	char buf[1024];
	if (g_activeField == id)
		memcpy(buf, g_activeText, sizeof(buf));
	else
	{
		strncpy(buf, model.c_str(), sizeof(buf) - 1);
		buf[sizeof(buf) - 1] = 0;
	}
	ImGui::SetNextItemWidth(width);
	ImGui::InputText(("##" + id).c_str(), buf, sizeof(buf));
	bool commit = false;
	if (ImGui::IsItemActive())
	{
		g_activeField = id;
		memcpy(g_activeText, buf, sizeof(buf));
	}
	if (ImGui::IsItemDeactivatedAfterEdit())
	{
		out = buf;
		commit = true;
	}
	if (!ImGui::IsItemActive() && g_activeField == id) g_activeField.clear();
	return commit;
}

// One key as a number when it is a plain number, as text otherwise.
static void KeyField(const WidgetInfo &w, const char *label, const char *key, const char *fallback, float speed = 0.5f)
{
	std::string cur = g_skin.Get(w.name, key);
	Label(label, key);
	std::string id = w.name + ":" + key;
	if (cur.empty()) cur = fallback;
	if (IsPlainNumber(cur))
	{
		float v;
		if (EditNumber(id, (float)atof(cur.c_str()), speed, v)) SetKey(w.name, key, FormatNumber(v));
	}
	else
	{
		std::string v;
		if (EditString(id, cur, 260.0f * g_scale, v)) SetKey(w.name, key, v);
	}
	HoverHelp(key);
}

// A "WxH" key as two numbers.
static void PairField(const WidgetInfo &w, const char *key, const char *labelW, const char *labelH)
{
	std::string cur = g_skin.Get(w.name, key);
	size_t x = cur.find('x');
	if (cur.empty() || x == std::string::npos)
	{
		Label(labelW, key);
		ImGui::TextDisabled("%s", cur.empty() ? "fits its content" : cur.c_str());
		return;
	}
	if (!IsPlainNumber(cur.substr(0, x)) || !IsPlainNumber(cur.substr(x + 1)))
	{
		// [Opt.Name], [Ini:...]: the text itself
		Label("Size", key);
		std::string t;
		if (EditString(w.name + ":" + key, cur, 260.0f * g_scale, t)) SetKey(w.name, key, t);
		HoverHelp(key);
		return;
	}
	float a = (float)atof(cur.substr(0, x).c_str()), b = (float)atof(cur.substr(x + 1).c_str());
	float v;
	Label(labelW, key);
	if (EditNumber(w.name + ":" + key + ":w", a, 0.5f, v) && v >= 1) SetKey(w.name, key, FormatNumber(v) + "x" + FormatNumber(b));
	HoverHelp(key);
	Label(labelH, key);
	if (EditNumber(w.name + ":" + key + ":h", b, 0.5f, v) && v >= 1) SetKey(w.name, key, FormatNumber(a) + "x" + FormatNumber(v));
	HoverHelp(key);
}

static void PlaceCombo(const WidgetInfo &w, const char *label, const char *key, const char *emptyName)
{
	static const char *places[] = {"TopLeft", "TopCenter", "TopRight", "CenterLeft", "Center", "CenterRight",
		"BottomLeft", "BottomCenter", "BottomRight"};
	std::string cur = g_skin.Get(w.name, key);
	Label(label, key);
	ImGui::SetNextItemWidth(220.0f * g_scale);
	std::string shown = cur.empty() ? emptyName : cur;
	if (ImGui::BeginCombo(("##" + w.name + ":" + key).c_str(), shown.c_str()))
	{
		if (ImGui::Selectable(emptyName, cur.empty())) SetKey(w.name, key, "");
		for (const char *p : places)
			if (ImGui::Selectable(p, IniEquals(cur, p))) SetKey(w.name, key, p);
		ImGui::EndCombo();
	}
	HoverHelp(key);
}

static void Section(const char *title)
{
	ImGui::Spacing();
	ImGui::TextColored(kAmber, "%s", title);
	ImGui::Separator();
}

// ---------------------------------------------------------------- immersive options
static const struct { const char *token, *label, *help; } kShowOn[] = {
	{"Weapon", "weapon is out", "Show while a weapon is drawn."},
	{"Combat", "in combat", "Show while you are in combat."},
	{"Sneak", "sneaking", "Show while sneaking."},
	{"Aim", "aiming", "Show while aiming down the sights."},
	{"NotFull", "not full", "Show while this widget's Value is below full (uses its Value key)."},
	{"HPChanged", "HP changed", "Show for a while after your HP changes."},
	{"APChanged", "AP changed", "Show for a while after your AP changes."},
	{"AmmoChanged", "ammo changed", "Show for a while after the clip count changes."},
	{"RadChanged", "rads changed", "Show for a while after your rads change."},
};

static std::vector<std::string> SplitTokens(const std::string &s)
{
	std::vector<std::string> out;
	std::string cur;
	for (char ch : s)
	{
		if (ch == ',' || ch == ' ' || ch == '\t')
		{
			if (!cur.empty()) out.push_back(cur);
			cur.clear();
		}
		else
			cur += ch;
	}
	if (!cur.empty()) out.push_back(cur);
	return out;
}

static const struct { const char *token, *label, *help; } kHideOn[] = {
	{"PowerArmor", "in power armor", "Hide while you wear power armor."},
	{"Aim", "aiming", "Hide while aiming down the sights."},
	{"Sneak", "sneaking", "Hide while sneaking."},
	{"Combat", "in combat", "Hide while in combat."},
	{"Weapon", "weapon out", "Hide while your weapon is out."},
};

static double ChanValue(const char *name)
{
	for (int i = 0; i < kWatchCount; i++)
		if (!strcmp(kWatchChans[i], name)) return g_chanVal[i];
	return 0;
}

static bool HasToken(const std::vector<std::string> &toks, const char *t)
{
	for (auto &x : toks)
		if (IniEquals(x, t)) return true;
	return false;
}

static bool IsImmersive(const WidgetInfo &w)
{
	std::string im = g_skin.Get(w.name, "Immersive");
	if (im == "0") return false;
	if (im == "1") return true;
	std::string hd = g_skin.Get(w.name, "HideDelay");
	if (!g_skin.Get(w.name, "Value").empty() && (!g_skin.Get(w.name, "ShowBelow").empty() || !g_skin.Get(w.name, "ShowAbove").empty())) return true;
	return !g_skin.Get(w.name, "ShowOn").empty() || !g_skin.Get(w.name, "HideOn").empty() ||
		!g_skin.Get(w.name, "ShowWhen").empty() || (!hd.empty() && atof(hd.c_str()) > 0);
}

// Is a ShowOn option true right now? -1 = cannot tell.
static int ShowTokenNow(const WidgetInfo &w, const char *t)
{
	std::string cf = g_skin.Get(w.name, "ChangedFor");
	double keep = cf.empty() ? 3.0 : atof(cf.c_str());
	if (!strcmp(t, "Weapon")) return ChanValue("WpnIsOut") != 0;
	if (!strcmp(t, "Combat")) return ChanValue("StInCombat") != 0;
	if (!strcmp(t, "Sneak")) return ChanValue("StIsSneaking") != 0;
	if (!strcmp(t, "Aim")) return ChanValue("StIsAiming") != 0;
	if (!strcmp(t, "NotFull")) return g_valueVal < -900 ? -1 : (g_valueVal < 0.999);
	if (!strcmp(t, "HPChanged")) return ChanValue("HPRecent") < keep;
	if (!strcmp(t, "APChanged")) return ChanValue("APRecent") < keep;
	if (!strcmp(t, "AmmoChanged")) return ChanValue("AmmoRecent") < keep;
	if (!strcmp(t, "RadChanged")) return ChanValue("RadRecent") < keep;
	return -1;
}

static int HideTokenNow(const char *t)
{
	if (!strcmp(t, "PowerArmor")) return ChanValue("StIsInPowerArmor") != 0;
	if (!strcmp(t, "Aim")) return ChanValue("StIsAiming") != 0;
	if (!strcmp(t, "Sneak")) return ChanValue("StIsSneaking") != 0;
	if (!strcmp(t, "Combat")) return ChanValue("StInCombat") != 0;
	if (!strcmp(t, "Weapon")) return ChanValue("WpnIsOut") != 0;
	return -1;
}

static void StatusLine(const WidgetInfo &w)
{
	const ImVec4 shownCol(0.55f, 0.80f, 0.55f, 1.0f), hiddenCol(0.86f, 0.55f, 0.35f, 1.0f);
	std::string text;
	bool shown = false;
	std::vector<std::string> show = SplitTokens(g_skin.Get(w.name, "ShowOn"));
	std::vector<std::string> hide = SplitTokens(g_skin.Get(w.name, "HideOn"));
	if (!w.enabled)
		text = "hidden - switched off (tick it in the list on the left)";
	else if (!w.parent.empty() && g_parentVis == 0)
		text = "hidden - it sits inside " + w.parent + ", which is hidden";
	else if (!IsImmersive(w))
	{
		shown = true;
		text = "shown - always";
	}
	else
	{
		for (auto &o : kHideOn)
			if (HasToken(hide, o.token) && HideTokenNow(o.token) == 1)
			{
				text = std::string("hidden - ") + o.label;
				break;
			}
		if (text.empty())
		{
			std::string yes, wait;
			bool any = false;
			auto note = [&](bool now, const std::string &label) {
				std::string &dst = now ? yes : wait;
				if (!dst.empty()) dst += ", ";
				dst += label;
			};
			for (auto &o : kShowOn)
			{
				if (!HasToken(show, o.token)) continue;
				any = true;
				note(ShowTokenNow(w, o.token) == 1, o.label);
			}
			if (HasToken(show, "Changes"))
			{
				any = true;
				note(g_vrNow > 0.5, "it changed");
			}
			std::string below = g_skin.Get(w.name, "ShowBelow"), above = g_skin.Get(w.name, "ShowAbove");
			if (!below.empty() && !g_skin.Get(w.name, "Value").empty())
			{
				any = true;
				double t = atof(below.c_str()) / 100.0;
				note(g_valueVal > -900 && g_valueVal < (t >= 1 ? 0.999 : t), "below " + below + "%");
			}
			if (!above.empty() && !g_skin.Get(w.name, "Value").empty())
			{
				any = true;
				double t = atof(above.c_str()) / 100.0;
				note(g_valueVal > -900 && g_valueVal >= (t >= 1 ? 0.999 : t), "at or above " + above + "%");
			}
			if (!any)
			{
				shown = true;
				text = "shown - no show conditions ticked";
			}
			else if (!yes.empty())
			{
				shown = true;
				text = "shown - " + yes;
			}
			else if (ChanValue("SysPeek") != 0)
			{
				shown = true;
				text = "shown - peek key held";
			}
			else if (!g_showAll && g_selOnScreen > 0)
			{
				shown = true;
				text = "shown - counting down 'Hide after'";
			}
			else
				text = "hidden - waiting for: " + wait;
		}
		if (!g_skin.Get(w.name, "ShowWhen").empty())
		{
			// the formula has the last word: ask the widget itself, when Show all does not hold it on
			if (!g_showAll && g_selOnScreen > -900 && shown != (g_selOnScreen > 0))
			{
				shown = !shown;
				text = shown ? "shown - fading out" : "hidden - its custom formula is not true now";
			}
			else if (g_showAll && shown)
				text += ", if its custom formula is true too (untick Show all to see)";
			else
				text += "  (+ custom formula)";
		}
	}
	Label("Now", "");
	ImGui::TextColored(shown ? shownCol : hiddenCol, "%s", text.c_str());
	if (g_showAll)
	{
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		ImGui::TextDisabled("(the editor shows everything - untick 'Show all' at the top to see it for real)");
	}
}

static void TokenGrid(const WidgetInfo &w, const char *key, const std::vector<std::string> &toks, int count,
	const char *const *tokens, const char *const *labels, const char *const *helps, bool notFullOk)
{
	for (int i = 0; i < count; i++)
	{
		if (i % 3 != 0) ImGui::SameLine(150.0f * g_scale + (i % 3) * 170.0f * g_scale);
		else ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		bool on = HasToken(toks, tokens[i]);
		bool disabled = !strcmp(tokens[i], "NotFull") && !notFullOk;
		ImGui::BeginDisabled(disabled);
		if (ImGui::Checkbox((std::string(labels[i]) + "##" + key + w.name).c_str(), &on))
		{
			std::string list;
			for (auto &t : toks)	// options this grid does not show stay as they are
			{
				bool mine = false;
				for (int k = 0; k < count; k++)
					if (IniEquals(t, tokens[k])) mine = true;
				if (mine) continue;
				if (!list.empty()) list += ",";
				list += t;
			}
			for (int k = 0; k < count; k++)
			{
				bool keep = (k == i) ? on : HasToken(toks, tokens[k]);
				if (!keep) continue;
				if (!list.empty()) list += ",";
				list += tokens[k];
			}
			SetKey(w.name, key, list);
		}
		ImGui::EndDisabled();
		if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
			g_help = disabled ? "This widget has no Value key, so 'not full' cannot be used." : helps[i];
	}
}

static void DrawVisibility(const WidgetInfo &w)
{
	Section("Visibility");
	bool imm = IsImmersive(w);
	Label("Show", "");
	if (ImGui::RadioButton(("always##vm" + w.name).c_str(), !imm) && imm) SetKey(w.name, "Immersive", "0");
	if (ImGui::IsItemHovered()) g_help = "Always on screen (while the game shows the HUD). The immersion settings are kept for when you switch back.";
	ImGui::SameLine();
	if (ImGui::RadioButton(("immersion##vm" + w.name).c_str(), imm) && !imm) SetKey(w.name, "Immersive", "1");
	if (ImGui::IsItemHovered()) g_help = "Only on screen when the conditions below say so.";

	if (imm)
	{
		std::vector<std::string> show = SplitTokens(g_skin.Get(w.name, "ShowOn"));
		std::vector<std::string> hide = SplitTokens(g_skin.Get(w.name, "HideOn"));
		const char *st[16], *sl[16], *sh[16];
		int sn = 0;
		for (auto &o : kShowOn) { st[sn] = o.token; sl[sn] = o.label; sh[sn] = o.help; sn++; }
		const char *ht[8], *hl[8], *hh[8];
		int hn = 0;
		for (auto &o : kHideOn) { ht[hn] = o.token; hl[hn] = o.label; hh[hn] = o.help; hn++; }

		std::string val = g_skin.Get(w.name, "Value");
		bool isText = IniEquals(w.type, "Text") && g_skin.Get(w.name, "Text").find('{') != std::string::npos;
		bool canChange = !val.empty() || isText;
		float v;

		ImGui::Spacing();
		ImGui::TextDisabled("Show when any of these is true");
		if (ImGui::IsItemHovered()) g_help = "Nothing ticked = shown, unless a 'hide when' below is true. The peek key also shows it.";

		// its own value
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		bool chg = HasToken(show, "Changes");
		ImGui::BeginDisabled(!canChange);
		if (ImGui::Checkbox(("it changes##chg" + w.name).c_str(), &chg))
		{
			std::string list;
			for (auto &t : show)
				if (!IniEquals(t, "Changes")) list += (list.empty() ? "" : ",") + t;
			if (chg) list += (list.empty() ? "" : ",") + std::string("Changes");
			SetKey(w.name, "ShowOn", list);
		}
		ImGui::EndDisabled();
		if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
			g_help = canChange ? (isText ? "Show for a while when the text it shows changes." : "Show for a while when its value (" + val + ") changes.")
							   : "This widget has no Value, so it cannot tell when it changes.";
		if (canChange)
		{
			ImGui::SameLine();
			ImGui::TextDisabled("for");
			ImGui::SameLine();
			std::string cf = g_skin.Get(w.name, "ChangedFor");
			float x = ImGui::GetCursorPosX();
			ImGui::SetCursorPosX(x);
			if (EditNumber(w.name + ":ChangedFor", cf.empty() ? 3.0f : (float)atof(cf.c_str()), 0.05f, v, "%.1f s") && v >= 0)
				SetKey(w.name, "ChangedFor", FormatNumber(v));
			if (ImGui::IsItemHovered()) g_help = "How long 'it changes' keeps it shown, in seconds.";
		}
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		{
			std::string below = g_skin.Get(w.name, "ShowBelow"), above = g_skin.Get(w.name, "ShowAbove");
			int mode = !below.empty() ? 1 : !above.empty() ? 2 : 0;
			const char *modes[] = {"its value is anything", "its value is below", "its value is at least"};
			ImGui::BeginDisabled(val.empty());
			ImGui::SetNextItemWidth(200 * g_scale);
			int m = mode;
			if (ImGui::Combo(("##thr" + w.name).c_str(), &m, modes, 3) && m != mode)
			{
				std::string pct = !below.empty() ? below : !above.empty() ? above : (m == 1 ? "50" : "100");
				SetKeys(w.name, {{"ShowBelow", m == 1 ? pct : ""}, {"ShowAbove", m == 2 ? pct : ""}}, m == 0 ? "no value rule" : modes[m]);
			}
			if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
				g_help = val.empty() ? "This widget has no Value. Set one under 'Advanced' (needs a restart)."
									 : "Show while its value (" + val + ") is below / at least a percentage. 100% = full: 'below 100' = not full.";
			ImGui::EndDisabled();
			if (mode != 0)
			{
				ImGui::SameLine();
				std::string &pct = mode == 1 ? below : above;
				if (EditNumber(w.name + ":thr", (float)atof(pct.c_str()), 0.5f, v, "%.0f %%") && v >= 0)
					SetKey(w.name, mode == 1 ? "ShowBelow" : "ShowAbove", FormatNumber(v));
				if (ImGui::IsItemHovered()) g_help = "Percent of full. 100 = full.";
			}
		}

		// situations (the first four ShowOn options); the older per-stat options only while a skin uses them
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		ImGui::TextDisabled("or while");
		TokenGrid(w, "ShowOn", show, 4, st, sl, sh, true);
		const char *ot[8], *ol[8], *oh[8];
		int on = 0;
		for (int k = 4; k < sn; k++)
			if (HasToken(show, st[k]))
			{
				ot[on] = st[k];
				ol[on] = sl[k];
				oh[on] = sh[k];
				on++;
			}
		if (on)
		{
			ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
			ImGui::TextDisabled("older options in this skin (untick to drop them)");
			TokenGrid(w, "ShowOn", show, on, ot, ol, oh, !val.empty());
		}
		ImGui::Spacing();
		std::string hd = g_skin.Get(w.name, "HideDelay");
		Label("Hide after", "HideDelay");
		if (EditNumber(w.name + ":HideDelay", hd.empty() ? 0.0f : (float)atof(hd.c_str()), 0.05f, v, "%.1f s") && v >= 0)
			SetKey(w.name, "HideDelay", FormatNumber(v));
		if (ImGui::IsItemHovered()) g_help = "Stay on screen this many seconds after the show conditions stop. 0 = hide at once.";
		std::string fin = g_skin.Get(w.name, "FadeIn"), fout = g_skin.Get(w.name, "FadeOut");
		Label("Fade in", "FadeIn");
		if (EditNumber(w.name + ":FadeIn", fin.empty() ? 0.0f : (float)atof(fin.c_str()), 0.01f, v, "%.2f s") && v >= 0)
			SetKey(w.name, "FadeIn", FormatNumber(v));
		if (ImGui::IsItemHovered()) g_help = "Seconds to fade in when it appears. 0 = at once. Everything placed inside it fades with it.";
		Label("Fade out", "FadeOut");
		if (EditNumber(w.name + ":FadeOut", fout.empty() ? 0.0f : (float)atof(fout.c_str()), 0.01f, v, "%.2f s") && v >= 0)
			SetKey(w.name, "FadeOut", FormatNumber(v));
		if (ImGui::IsItemHovered()) g_help = "Seconds to fade out when it hides (after 'Hide after'). 0 = at once.";

		ImGui::Spacing();
		ImGui::TextDisabled("Always hide when");
		TokenGrid(w, "HideOn", hide, hn, ht, hl, hh, true);

		ImGui::Spacing();
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 0.0f);
		if (!g_skin.Get(w.name, "ShowWhen").empty()) ImGui::SetNextItemOpen(true, ImGuiCond_Once);
		if (ImGui::TreeNode(("Advanced: custom formula##adv" + w.name).c_str()))
		{
			Label("Also only if", "ShowWhen");
			std::string sw;
			if (EditString(w.name + ":ShowWhen", g_skin.Get(w.name, "ShowWhen"), ImGui::GetContentRegionAvail().x, sw))
				SetKey(w.name, "ShowWhen", sw);
			HoverHelp("ShowWhen");
			ImGui::TextDisabled("Channels joined with & | ! and comparisons, e.g. AmmoUsesAmmo & !StIsInPowerArmor");
			Label("Value", "Value");
			std::string nv;
			if (EditString(w.name + ":Value", val, ImGui::GetContentRegionAvail().x, nv)) SetKey(w.name, "Value", nv);
			if (ImGui::IsItemHovered()) g_help = "What this widget shows, 0 to 1 (HPRatio, APRatio, RadRatio, XPRatio, EnemyHPRatio ...). Changing it needs a restart.";
			ImGui::TreePop();
		}
	}
	ImGui::Spacing();
	StatusLine(w);
}

// ---------------------------------------------------------------- settings page (FORESKIN.ini)
static bool g_waitPrev[256];

static std::string HsfIniPath() { return g_root + "Data\\Config\\FORESKIN\\FORESKIN.ini"; }

static std::string KeyName(int dik)
{
	if (dik <= 0) return "off";
	LONG lp = (LONG)((dik & 0x7F) << 16);
	if (dik & 0x80) lp |= 1 << 24;
	WCHAR name[64] = {};
	char out[128];
	if (GetKeyNameTextW(lp, name, 64) > 0)
	{
		WideCharToMultiByte(CP_UTF8, 0, name, -1, out, sizeof(out), nullptr, nullptr);
		return std::string(out) + " (" + std::to_string(dik) + ")";
	}
	return "key " + std::to_string(dik);
}

// FORESKIN.ini [General] for the Settings page: read once a second, not five times a frame
static DWORD g_hsfIniAt = 0;
static std::string HsfIni(const char *key)
{
	static SkinFile ini;
	DWORD now = GetTickCount();
	if (!g_hsfIniAt || now - g_hsfIniAt > 1000)
	{
		ini.Load(HsfIniPath());
		g_hsfIniAt = now ? now : 1;
	}
	return ini.Get("General", key);
}

static bool SetHsfIni(const std::string &key, const std::string &value)
{
	g_hsfIniAt = 0;
	SkinFile ini;
	if (!ini.Load(HsfIniPath()))
	{
		g_status = "Cannot open FORESKIN.ini";
		return false;
	}
	ini.Set("General", key, value);
	std::string err;
	if (!ini.Save(err))
	{
		g_status = err;
		return false;
	}
	g_status = "FORESKIN.ini: " + key + " = " + value;
	Log("saved FORESKIN.ini: %s = %s", key.c_str(), value.c_str());
	if (IniEquals(key, "PeekKey")) g_peekKeyPush = atoi(value.c_str());
	if (IniEquals(key, "Snap")) g_snapPush = atof(value.c_str());
	if (IniEquals(key, "Grid")) g_gridPush = atof(value.c_str());
	return true;
}

static void DrawSettings()
{
	ImGui::TextColored(kAmber, "Settings");
	ImGui::TextDisabled("Saved in FORESKIN.ini, for every skin");
	Section("Keys");
	int peek = atoi(HsfIni("PeekKey").c_str());
	Label("Peek key", "PeekKey");
	if (g_waitPeekKey)
	{
		ImGui::TextColored(kAmber, "press a key...  (Esc cancels)");
		for (int vk = 8; vk < 256; vk++)
		{
			if (vk == VK_SHIFT || vk == VK_CONTROL || vk == VK_MENU || vk == VK_LBUTTON || vk == VK_RBUTTON) continue;
			bool down = (GetAsyncKeyState(vk) & 0x8000) != 0;
			bool was = g_waitPrev[vk];
			g_waitPrev[vk] = down;
			if (!down || was) continue;
			g_waitPeekKey = false;
			if (vk == VK_ESCAPE) break;
			UINT sc = MapVirtualKeyW(vk, MAPVK_VK_TO_VSC_EX);
			int dik = (int)(sc & 0xFF);
			if ((sc & 0xFF00) == 0xE000) dik |= 0x80;
			if (dik > 0 && dik == atoi(HsfIni("ReloadKey").c_str())) g_status = "That is the editor's own key - pick another one";
			else if (dik > 0) SetHsfIni("PeekKey", std::to_string(dik));
			break;
		}
		ImGui::SameLine();
		if (ImGui::Button("Cancel")) g_waitPeekKey = false;
	}
	else
	{
		ImGui::TextUnformatted(KeyName(peek).c_str());
		ImGui::SameLine();
		if (ImGui::Button("Set"))
		{
			g_waitPeekKey = true;
			for (int vk = 0; vk < 256; vk++) g_waitPrev[vk] = (GetAsyncKeyState(vk) & 0x8000) != 0;
		}
		ImGui::SameLine();
		if (ImGui::Button("Clear")) SetHsfIni("PeekKey", "0");
	}
	if (ImGui::IsItemHovered() || g_waitPeekKey) g_help = "Hold this key in game to show every widget that is hidden by its 'show only when' options.";
	Section("Editor");
	{
		bool freeze = HsfIni("EditorFreeze") != "0";
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		if (ImGui::Checkbox("Freeze the player while the editor is open", &freeze)) SetHsfIni("EditorFreeze", freeze ? "1" : "0");
		if (ImGui::IsItemHovered()) g_help = "No moving, shooting, jumping, Pip-Boy or other mods' hotkeys while you edit (the HUD stays). Takes effect the next time the editor opens.";
	}
	{
		// drag snapping: Snap = distance in screen pixels, Grid = skin pixels, 0 = off (both live)
		std::string sv = HsfIni("Snap"), gv = HsfIni("Grid");
		int snap = sv.empty() ? 0 : atoi(sv.c_str()), grid = gv.empty() ? 0 : atoi(gv.c_str());
		bool on = snap > 0;
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		if (ImGui::Checkbox("Snap to the screen and to other widgets", &on)) SetHsfIni("Snap", on ? "6" : "0");
		if (ImGui::IsItemHovered()) g_help = "While you drag a widget on the HUD, its edges and centre stick to the screen edges and centre and to other widgets' edges and centres (a line shows where). Hold Ctrl to move freely.";
		if (on)
		{
			Label("Snap distance", "");
			ImGui::SetNextItemWidth(160.0f * g_scale);
			static int held = -1;	// (saved when let go)
			int v = held >= 0 ? held : snap;
			ImGui::SliderInt("##snapdist", &v, 1, 30, "%d px", ImGuiSliderFlags_AlwaysClamp);
			held = ImGui::IsItemActive() ? v : -1;
			if (ImGui::IsItemDeactivatedAfterEdit() && v != snap) SetHsfIni("Snap", std::to_string(v));
			if (ImGui::IsItemHovered()) g_help = "How close (screen pixels) a widget must come to an edge or centre line before it sticks.";
		}
		bool gon = grid > 0;
		{
			// guide lines drawn on the screen while the editor is open (the centre ones are also snap lines)
			static const char *names[] = {"Off", "Centre", "Thirds", "Quarters", "Eighths"};
			static const int divs[] = {0, 2, 3, 4, 8};
			if (g_guides < 0)
			{
				std::string gs = HsfIni("Guides");
				g_guides = gs.empty() ? 2 : atoi(gs.c_str());
			}
			int cur = 1;
			for (int i = 0; i < 5; i++)
				if (divs[i] == g_guides) cur = i;
			Label("Guide lines", "");
			ImGui::SetNextItemWidth(160.0f * g_scale);
			if (ImGui::Combo("##guides", &cur, names, 5) && divs[cur] != g_guides)
			{
				g_guides = divs[cur];
				SetHsfIni("Guides", std::to_string(g_guides));
			}
			if (ImGui::IsItemHovered()) g_help = "Lines across the screen while the editor is open, to line things up by eye. The centre lines are also where widgets snap to the middle of the screen.";
		}
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		if (ImGui::Checkbox("Snap to a grid", &gon)) SetHsfIni("Grid", gon ? "10" : "0");
		if (ImGui::IsItemHovered()) g_help = "When nothing else is close, a dropped widget's X / Y in skin.ini land on whole steps of this size (skin pixels). Hold Ctrl to move freely.";
		if (gon)
		{
			Label("Grid step", "");
			ImGui::SetNextItemWidth(160.0f * g_scale);
			static int held = -1;
			int v = held >= 0 ? held : grid;
			ImGui::SliderInt("##gridstep", &v, 1, 100, "%d", ImGuiSliderFlags_AlwaysClamp);
			held = ImGui::IsItemActive() ? v : -1;
			if (ImGui::IsItemDeactivatedAfterEdit() && v != grid) SetHsfIni("Grid", std::to_string(v));
			if (ImGui::IsItemHovered()) g_help = "Grid step in skin pixels (the numbers saved as X / Y).";
		}
	}
	int reload = atoi(HsfIni("ReloadKey").c_str());
	Label("Editor key", "ReloadKey");
	ImGui::TextUnformatted(KeyName(reload).c_str());
	ImGui::TextDisabled("Key = apply skin.ini to the HUD again, Shift + key = this editor. Change it in FORESKIN.ini (needs a restart).");

	Section("Editor window");
	{
		Label("Size", "");
		static float mul = -1;
		if (!ImGui::IsAnyItemActive() || mul < 0) mul = g_uiMul;
		ImGui::SetNextItemWidth(160.0f * g_scale);
		ImGui::SliderFloat("##uiscale", &mul, 0.5f, 2.5f, "x %.2f", ImGuiSliderFlags_AlwaysClamp);
		if (ImGui::IsItemHovered()) g_help = "How big the editor's text and controls are, on top of the size picked for your screen height. Applied when you let go of the slider.";
		if (ImGui::IsItemDeactivatedAfterEdit())
		{
			mul = floorf(mul * 20.0f + 0.5f) / 20.0f;
			if (mul != g_uiMul)
			{
				g_uiMul = mul;
				g_rescale = true;
				char buf[16];
				snprintf(buf, sizeof(buf), "%.2f", mul);
				SetHsfIni("EditorScale", buf);
			}
		}
		ImGui::SameLine();
		if (ImGui::Button("1x") && g_uiMul != 1.0f)
		{
			g_uiMul = 1.0f;
			g_rescale = true;
			SetHsfIni("EditorScale", "1");
		}
		if (ImGui::IsItemHovered()) g_help = "Back to the normal size.";
		ImGui::SameLine();
		if (ImGui::Button("Reset place")) g_resetWin = true;
		if (ImGui::IsItemHovered()) g_help = "Put this window back to the top left corner at its first size (its place and size are kept in FORESKIN_editor.ini).";
	}
	{
		if (g_groupBoxes < 0) g_groupBoxes = HsfIni("GroupBoxes") == "0" ? 0 : 1;
		bool on = g_groupBoxes != 0;
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		if (ImGui::Checkbox("Boxes around widgets that hold others", &on))
		{
			g_groupBoxes = on ? 1 : 0;
			SetHsfIni("GroupBoxes", on ? "1" : "0");
		}
		if (ImGui::IsItemHovered()) g_help = "A widget with others inside it (Parent=) gets a box and a name tag on the HUD. Drag the tag to move it with everything inside; click the tag to select it.";
	}
	Section("Shortcuts");
	ImGui::TextDisabled("Ctrl+Z undo   Ctrl+Y / Ctrl+Shift+Z redo   Ctrl+F find a widget");
	ImGui::TextDisabled("Arrow keys move the selected widget 1 pixel, Shift + arrow 10");
	ImGui::TextDisabled("(not while you type in a field)");
}

// ---------------------------------------------------------------- UI
// ---------------------------------------------------------------- colour fields
static std::string FormatRGBA(const float c[4])
{
	int v[4];
	for (int k = 0; k < 4; k++)
	{
		float x = c[k] < 0 ? 0 : c[k] > 255 ? 255 : c[k];
		v[k] = (int)(x + 0.5f);
	}
	char buf[64];
	if (v[3] >= 255)
		snprintf(buf, sizeof(buf), "%d,%d,%d", v[0], v[1], v[2]);
	else
		snprintf(buf, sizeof(buf), "%d,%d,%d,%d", v[0], v[1], v[2], v[3]);
	return buf;
}

struct ColSpec
{
	int kind = 0;	// 0 one colour, 1 gradient "a > b", 2 "a if cond else b"
	std::string a, b, cond;
};

static ColSpec ParseSpec(const std::string &spec, bool gradient)
{
	ColSpec s;
	if (gradient && IsGradient(spec))
	{
		size_t g = spec.find('>');
		s.kind = 1;
		s.a = TrimStr(spec.substr(0, g));
		s.b = TrimStr(spec.substr(g + 1));
		return s;
	}
	std::string x, y, c;
	SplitIf(spec, x, y, c);
	s.a = x;
	if (!c.empty())
	{
		s.kind = 2;
		s.b = y;
		s.cond = c;
	}
	return s;
}

static std::string JoinSpec(const ColSpec &s)
{
	if (s.kind == 1) return s.a + " > " + s.b;
	if (s.kind == 2) return s.a + " if " + s.cond + " else " + s.b;
	return s.a;
}

static std::string g_pickSection, g_pickKey;
static std::vector<IniLine> g_pickUndo;
static bool g_pickChanged = false, g_pickSeen = false;

static void FinishPick()
{
	if (g_pickChanged)
	{
		CommitChange(g_pickSection + ": " + g_pickKey + " = " + g_skin.Get(g_pickSection, g_pickKey));
		QueueColour(g_pickSection, g_pickKey);
	}
	g_pickId.clear();
	g_pickChanged = false;
	g_pickOpen = false;
}

// While the picker is open the value changes in memory and on the HUD; it is saved when the picker closes.
static void PickSet(const std::string &section, const std::string &key, const std::string &value)
{
	if (g_skin.Get(section, key) == value) return;
	if (!g_pickChanged)
	{
		PushUndo(g_pickUndo);
		g_pickChanged = true;
	}
	g_skin.Set(section, key, value);
	QueueColour(section, key);
	if (IsStockSection(section)) g_stockPush = true;
}

static ImVec4 ToVec(const float c[4]) { return ImVec4(c[0] / 255.0f, c[1] / 255.0f, c[2] / 255.0f, c[3] / 255.0f); }

static std::vector<std::pair<std::string, std::string>> PaletteEntries()
{
	std::vector<std::pair<std::string, std::string>> out;
	for (const IniLine &l : g_skin.lines)
		if (l.file == 0 && l.kind == IniLine::kKey && IniEquals(l.section, "Palette")) out.emplace_back(l.key, l.value);
	return out;
}

// One colour key: a swatch per colour in it (two for "A > B" and "A if COND else B"), a picker with the palette,
// and the raw text for anything the swatches cannot show.
static void ColourField(const std::string &section, const std::string &key, const char *label, const std::string &def, bool gradient = false)
{
	std::string spec = g_skin.Get(section, key);
	std::string eff = spec.empty() ? def : spec;
	g_palFile = g_skin.FileOf(section);
	Label(label, key);
	ColSpec cs = ParseSpec(eff, gradient);
	// "A > B by VALUE" (any colour key but a gradient's): only the text, a swatch would replace all of it
	bool blend = cs.kind == 0 && eff.find('>') != std::string::npos && Lower(eff).find(" by ") != std::string::npos;
	int parts = blend ? 0 : cs.kind == 0 ? 1 : 2;
	// the scripts take no alpha here: compass and map markers, the game's own HUD parts
	bool noAlpha = IsStockSection(section) || (IniEquals(key.substr(0, 6), "Marker") && IniEquals(key.substr(key.size() < 5 ? 0 : key.size() - 5), "Color"));
	std::string base = section + ":" + key;
	ImGui::PushID(base.c_str());
	for (int p = 0; p < parts; p++)
	{
		std::string piece = p == 0 ? cs.a : cs.b;
		if (p > 0)
		{
			ImGui::SameLine();
			ImGui::TextDisabled(cs.kind == 1 ? "to" : "else");
			ImGui::SameLine();
		}
		float c[4] = {0, 0, 0, 0};
		bool ok = ParseRGBA(piece, c);
		std::string pid = base + "#" + std::to_string(p);
		ImGui::PushID(p);
		if (!ok) c[3] = 255;	// (the picker starts at a colour that can be seen)
		if (ImGui::ColorButton("##sw", ok ? ToVec(c) : ImVec4(0, 0, 0, 0), ImGuiColorEditFlags_AlphaPreviewHalf, ImVec2(36 * g_scale, 0)))
		{
			if (!g_pickId.empty() && g_pickId != pid) FinishPick();
			g_pickId = pid;
			g_pickSection = section;
			g_pickKey = key;
			g_pickUndo = g_skin.lines;
			g_pickChanged = false;
			g_pickOpen = true;
			ImGui::OpenPopup("picker");
		}
		if (ImGui::IsItemHovered())
		{
			if (ok)
				g_help = piece + (piece[0] == '@' ? "  =  " + FormatRGBA(c) : std::string()) + "  -  click to pick a colour";
			else
				g_help = "'" + piece + "' is not a colour (r,g,b or r,g,b,a, @PaletteName, or HUD for the game's HUD colour)";
		}
		if (ImGui::BeginPopup("picker"))
		{
			if (g_pickId == pid) g_pickSeen = true;
			float f[4] = {c[0] / 255.0f, c[1] / 255.0f, c[2] / 255.0f, c[3] / 255.0f};
			ImGui::TextDisabled("%s: %s", label, piece.c_str());
			ImGui::SetNextItemWidth(260 * g_scale);
			if (noAlpha) f[3] = 1;
			if (ImGui::ColorPicker4("##cp", f, (noAlpha ? ImGuiColorEditFlags_NoAlpha : ImGuiColorEditFlags_AlphaBar) | ImGuiColorEditFlags_Uint8 | ImGuiColorEditFlags_DisplayRGB |
				ImGuiColorEditFlags_InputRGB | ImGuiColorEditFlags_NoSidePreview))
			{
				float n[4] = {f[0] * 255, f[1] * 255, f[2] * 255, f[3] * 255};
				std::string now = g_skin.Get(section, key);
				ColSpec ns = ParseSpec(now.empty() ? def : now, gradient);
				(p == 0 ? ns.a : ns.b) = FormatRGBA(n);
				PickSet(section, key, JoinSpec(ns));
			}
			ImGui::Separator();
			if (ImGui::Button("The game's HUD colour"))
			{
				std::string now = g_skin.Get(section, key);
				ColSpec ns = ParseSpec(now.empty() ? def : now, gradient);
				(p == 0 ? ns.a : ns.b) = c[3] < 254.5f && ok ? "HUD," + FormatNumber(floor(c[3] + 0.5)) : std::string("HUD");
				PickSet(section, key, JoinSpec(ns));
			}
			if (ImGui::IsItemHovered()) g_help = "HUD: follows the colour set in the game (and its changes, e.g. a TTW wasteland switch). From a plain colour to HUD needs a restart.";
			if (!IniEquals(section, "Palette"))
			{
				auto pal = PaletteEntries();
				if (!pal.empty())
				{
					ImGui::Separator();
					ImGui::TextDisabled("Palette - shared colours");
					int col = 0;
					for (auto &e : pal)
					{
						float pc[4];
						if (!ParseRGBA(e.second, pc)) continue;
						if (col++ % 8) ImGui::SameLine();
						ImGui::PushID(e.first.c_str());
						if (ImGui::ColorButton("##pal", ToVec(pc), ImGuiColorEditFlags_AlphaPreviewHalf, ImVec2(24 * g_scale, 24 * g_scale)))
						{
							std::string now = g_skin.Get(section, key);
							ColSpec ns = ParseSpec(now.empty() ? def : now, gradient);
							(p == 0 ? ns.a : ns.b) = "@" + e.first;
							PickSet(section, key, JoinSpec(ns));
						}
						if (ImGui::IsItemHovered()) ImGui::SetTooltip("@%s  (%s)", e.first.c_str(), e.second.c_str());
						ImGui::PopID();
					}
				}
			}
			{
				// colour options ([Options] kind color): the player picks them on the Options page
				bool head = false;
				int col = 0;
				for (auto &o : OptColorList())
				{
					float oc[4];
					if (!ParseRGBA(o.second, oc)) continue;
					if (!head)
					{
						ImGui::Separator();
						ImGui::TextDisabled("Colour options - the player picks them");
						head = true;
					}
					if (col++ % 8) ImGui::SameLine();
					ImGui::PushID(("opt" + o.first).c_str());
					if (ImGui::ColorButton("##optc", ToVec(oc), ImGuiColorEditFlags_AlphaPreviewHalf, ImVec2(24 * g_scale, 24 * g_scale)))
					{
						std::string now = g_skin.Get(section, key);
						ColSpec ns = ParseSpec(now.empty() ? def : now, gradient);
						(p == 0 ? ns.a : ns.b) = "@Opt." + o.first;
						PickSet(section, key, JoinSpec(ns));
					}
					if (ImGui::IsItemHovered()) ImGui::SetTooltip("@Opt.%s  (%s - a restart shows it)", o.first.c_str(), o.second.c_str());
					ImGui::PopID();
				}
			}
			ImGui::EndPopup();
		}
		else if (g_pickId == pid)
			FinishPick();
		ImGui::PopID();
	}
	if (parts) ImGui::SameLine();
	std::string v;
	if (EditString(base + ":raw", spec, ImGui::GetContentRegionAvail().x, v)) SetKey(section, key, v);
	if (ImGui::IsItemHovered())
		g_help = spec.empty() ? "Empty = the default (" + (def.empty() ? std::string("none") : def) + "). Type r,g,b[,a], @Palette, A > B or A if condition else B."
							  : "r,g,b[,a] 0-255, @PaletteName, A > B (gradient) or A if condition else B.";
	if (!gradient && !blend && IsGradient(eff))
	{
		ImGui::Indent(150.0f * g_scale);
		ImGui::TextColored(kAmber, "A > B without \"by VALUE\" is a gradient, for a bar's Fill only - use one colour here.");
		ImGui::Unindent(150.0f * g_scale);
	}
	if (cs.kind == 2)
	{
		ImGui::Indent(150.0f * g_scale);
		ImGui::TextDisabled("first colour while: %s", cs.cond.c_str());
		ImGui::Unindent(150.0f * g_scale);
	}
	ImGui::PopID();
}

static const struct { const char *type, *key, *label, *def; } kColKeys[] = {
	{"Bar", "Fill", "Fill", "255,255,255"},
	{"Bar", "EmptyColor", "Empty part", ""},
	{"Bar", "FrameColor", "Frame", "255,255,255"},
	{"Bar", "FrameLowColor", "Frame when low", ""},
	{"Bar", "OutlineColor", "Outline", "0,0,0"},
	{"Bar", "RecessColor", "Recess", "0,0,0"},
	{"Bar", "OverlayColor", "Overlay", "255,255,255"},
	{"Pips", "Color", "Colour", "255,255,255"},
	{"Pips", "LowColor", "When low", ""},
	{"Pips", "OverlayColor", "Overlay", "255,255,255"},
	{"Text", "Color", "Colour", "255,255,255"},
	{"Icon", "Color", "Colour", "255,255,255"},
	{"Map", "Color", "Ground", "255,255,255"},
	{"Map", "MapColor", "Map picture", ""},
	{"Map", "MarkerColor", "Marks", ""},
	{"Map", "MarkerHostileColor", "Enemies", ""},
	{"Map", "MarkerQuestColor", "Quest targets", ""},
	{"Rect", "Fill", "Fill", "255,255,255"},
	{"CompassStrip", "StripColor", "Strip", "255,255,255"},
	{"CompassStrip", "LineColor", "Line", "255,255,255"},
	{"CompassStrip", "TickColor", "Ticks", "255,255,255"},
	{"CompassStrip", "LetterColor", "Letters", "255,255,255"},
	{"CompassStrip", "MarkerColor", "Markers", ""},
	{"CompassStrip", "MarkerHostileColor", "Hostile markers", ""},
	{"CompassStrip", "MarkerQuestColor", "Quest markers", ""},
};

static void DrawColours(const WidgetInfo &w)
{
	bool header = false;
	for (auto &k : kColKeys)
	{
		if (!IniEquals(w.type, k.type)) continue;
		if (g_skin.Get(w.name, k.key).empty() && !HasColourKey(w.name, k.key)) continue;
		if (!header)
		{
			Section("Colours");
			header = true;
		}
		ColourField(w.name, k.key, k.label, k.def, IniEquals(w.type, "Bar") && IniEquals(k.key, "Fill"));
	}
}

// ---------------------------------------------------------------- the game's own HUD parts ([Stock.*])
// StockStyle.gek turns these keys into channels the HUD templates read, StockTick.gek moves the parts.
struct StockPart
{
	const char *sec, *title, *help;
	bool text, shadow, icons, tex, pos;
};
static const StockPart kStockParts[] = {
	{"Stock.Crosshair", "Crosshair", "The game's crosshair in the middle of the screen.", false, false, false, true, true},
	{"Stock.Prompt", "Prompt and item info", "\"E) Take\" and the name, value and weight under the crosshair.", true, true, false, false, true},
	{"Stock.Messages", "Messages", "The notes at the top left (item added, saving ...).", true, true, true, false, true},
	{"Stock.Quest", "Quest updates", "Quest added / objective lines (left).", true, true, false, false, true},
	{"Stock.Subtitles", "Subtitles", "Dialogue subtitles at the bottom.", true, true, false, false, true},
	{"Stock.Hotkeys", "Hotkeys", "The hotkey bar while a number key is held.", true, false, false, false, true},
	{"Stock.Location", "Location name", "The name shown when you enter a place.", true, true, false, false, true},
	{"Stock.HitIndicator", "Hit indicator", "The red arrow at the screen edge when something hits you.", false, false, false, false, false},
};

static void StockNumber(const char *sec, const char *key, const char *label, float def, float speed, const char *help)
{
	std::string cur = g_skin.Get(sec, key);
	float v = cur.empty() ? def : (float)atof(cur.c_str());
	Label(label, "");
	float out;
	if (EditNumber(std::string(sec) + ":" + key, v, speed, out, "%.1f")) SetKey(sec, key, FormatNumber(out));
	if (ImGui::IsItemHovered()) g_help = help;
}

// the prompt keys one type can have ([Stock.Prompt.<Type>]): grey = from the parent / Default, "reset" = drop own
static void PrmNumber(const char *key, const char *label, float def, float speed, const char *help)
{
	std::string sec = PrmSec(g_prmType);
	int from;
	std::string cur = PrmValue(g_prmType, key, from);
	float v = cur.empty() ? def : (float)atof(cur.c_str());
	bool own = from == g_prmType;
	Label(label, "");
	if (!own) ImGui::PushStyleColor(ImGuiCol_Text, ImGui::GetStyleColorVec4(ImGuiCol_TextDisabled));
	float out;
	if (EditNumber(sec + ":" + key, v, speed, out, "%.1f")) SetKey(sec, key, FormatNumber(out));
	if (!own) ImGui::PopStyleColor();
	if (ImGui::IsItemHovered()) g_help = help;
	ImGui::SameLine();
	if (own)
	{
		if (ImGui::SmallButton((std::string("reset##") + key).c_str())) SetKey(sec, key, "");
		if (ImGui::IsItemHovered()) g_help = "Drop this type's own value: it takes its parent's (or Default's) again.";
	}
	else
		ImGui::TextDisabled("from %s", from < 0 ? "the game" : kPrmTypes[from]);
}

static void PrmCheck(const char *key, const char *label, const char *help)
{
	std::string sec = PrmSec(g_prmType);
	int from;
	bool on = PrmValue(g_prmType, key, from) == "1";
	ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
	if (ImGui::Checkbox(label, &on)) SetKey(sec, key, on ? "1" : "0");
	if (ImGui::IsItemHovered()) g_help = help;
	ImGui::SameLine();
	if (from == g_prmType)
	{
		if (ImGui::SmallButton((std::string("reset##") + key).c_str())) SetKey(sec, key, "");
		if (ImGui::IsItemHovered()) g_help = "Drop this type's own value: it takes its parent's (or Default's) again.";
	}
	else
		ImGui::TextDisabled("from %s", from < 0 ? "the game" : kPrmTypes[from]);
}

static void DrawPromptType()
{
	ImGui::TextDisabled("[%s] - only the keys you change here are written; grey ones come from %s.", PrmSec(g_prmType).c_str(),
		kPrmTypes[kPrmParent[g_prmType]]);
	ImGui::TextDisabled("Font, size, colour and shadow are Default's for every type.");
	PrmCheck("Hide", "Hide", "Hide this type's prompt (it still works, it is just not drawn).");
	PrmNumber("Alpha", "Alpha", 255, 1.0f, "How solid this type's prompt is (0 = invisible, 255 = as the game draws it).");
	PrmNumber("X", "Move X", 0, 0.5f, "Move this type's whole prompt sideways.");
	PrmNumber("Y", "Move Y", 0, 0.5f, "Move this type's whole prompt up (-) or down (+).");
	PrmNumber("KeyX", "Key X", 0, 0.5f, "Move the key line (E) Open, Talk ...) sideways, on top of Move X.");
	PrmNumber("KeyY", "Key Y", 0, 0.5f, "Move the key line up (-) or down (+).");
	PrmNumber("NameX", "Name X", 0, 0.5f, "Move the name line sideways, on top of Move X.");
	PrmNumber("NameY", "Name Y", 0, 0.5f, "Move the name line up (-) or down (+).");
	PrmNumber("InfoX", "Info X", 0, 0.5f, "Move the info lines (values, lock level ...) sideways, on top of Move X.");
	PrmNumber("InfoY", "Info Y", 0, 0.5f, "Move the info lines up (-) or down (+).");
	PrmNumber("InfoLeftX", "Info left X", 0, 0.5f, "Move the left info group (VAL on items, Rads on water) sideways, on top of Info X.");
	PrmNumber("InfoLeftY", "Info left Y", 0, 0.5f, "Move the left info group up (-) or down (+), on top of Info Y.");
	PrmNumber("InfoRightX", "Info right X", 0, 0.5f, "Move the right info group (WG on items, H2O on water) sideways, on top of Info X.");
	PrmNumber("InfoRightY", "Info right Y", 0, 0.5f, "Move the right info group up (-) or down (+), on top of Info Y.");
	PrmNumber("LockX", "Lock line X", 0, 0.5f, "Move the lock line ([Locked - Hard]) sideways, on top of Info X.");
	PrmNumber("LockY", "Lock line Y", 0, 0.5f, "Move the lock line up (-) or down (+), on top of Info Y.");
	PrmCheck("SepHide", "Hide separator", "Hide the line between the info values.");
	PrmNumber("SepAlpha", "Sep. alpha", 255, 1.0f, "How solid the separator is, on top of Alpha (0 = invisible).");
	PrmNumber("SepX", "Sep. X", 0, 0.5f, "Move the separator sideways, on top of Info X.");
	PrmNumber("SepY", "Sep. Y", 0, 0.5f, "Move the separator up (-) or down (+), on top of Info Y.");
	// the floating prompt (FloatStyle.gek / DxFloat.gek)
	ImGui::TextDisabled("Floating: the prompt sits over the thing you look at (the editor's sample floats on the middle of the screen).");
	PrmCheck("Float", "Float over the thing", "This type's prompt sits over the thing under the crosshair instead of its usual place (Move X / Y are not used while it floats). The widgets under the prompt go along.");
	PrmNumber("FloatX", "Float X", 0, 0.5f, "Floating: move this type's prompt sideways from the point above the thing.");
	PrmNumber("FloatY", "Float Y", 0, 0.5f, "Floating: move this type's prompt up (-) or down (+) from the point above the thing.");
}

// a box around the prompt sample on the HUD, with the type drop-down beside it (while every widget is shown)
static void DrawPromptBox(float W, float H)
{
	double x = ReadUi("HUDMainMenu/HSF_Root/HSF_PvPrm/x", -99999), y = ReadUi("HUDMainMenu/HSF_Root/HSF_PvPrm/y", -99999);
	if (x < -99998 || y < -99998) return;
	float k = H / 960.0f, s = g_scale;
	ImVec2 a((float)(x - 12) * k, (float)(y - 95) * k), b((float)(x + 332) * k, (float)(y + 95) * k);
	ImGui::GetBackgroundDrawList()->AddRect(a, b, IM_COL32(220, 165, 64, 170), 4.0f * s, 0, 1.5f * s);
	float px = b.x + 8 * s;
	if (px + 230 * s > W) px = a.x - 238 * s;
	ImGui::SetNextWindowPos(ImVec2(px, a.y), ImGuiCond_Always);
	ImGui::SetNextWindowBgAlpha(0.88f);
	ImGuiWindowFlags fl = ImGuiWindowFlags_NoTitleBar | ImGuiWindowFlags_NoResize | ImGuiWindowFlags_AlwaysAutoResize |
		ImGuiWindowFlags_NoSavedSettings | ImGuiWindowFlags_NoFocusOnAppearing | ImGuiWindowFlags_NoNav | ImGuiWindowFlags_NoMove;
	if (ImGui::Begin("##HSFPromptType", nullptr, fl))
	{
		ImGui::TextColored(kAmber, "Prompt type");
		PrmCombo("##prmbox", 210 * s);
		if (ImGui::IsItemHovered())
			ImGui::SetTooltip("Show the sample as this kind of prompt. Drags and the Stock HUD numbers\nthen go to [%s] (keys it does not have come from its parent).", PrmSec(g_prmType).c_str());
		ImGui::TextDisabled("sample state");
		if (PrmCanSteal(g_prmType))
		{
			ImGui::Checkbox("Stealing", &g_prmSteal);
			if (ImGui::IsItemHovered())
			{
				if (PrmIsPickpocket(g_prmType))
					ImGui::SetTooltip("As if pickpocketing (TgtSteal + TgtPickpocket: the pickpocket picture, \"Pickpocket\"; OWNED hides).");
				else
					ImGui::SetTooltip("As if taking it were stealing (TgtSteal: OWNED rows, \"Steal\").");
			}
		}
		else
		{
			// the game never marks this type as stealing: grey and off (the box keeps its state for the other types)
			bool off = false;
			ImGui::BeginDisabled();
			ImGui::Checkbox("Stealing", &off);
			ImGui::EndDisabled();
			if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
				ImGui::SetTooltip("%s is never stealing in the game, so OWNED does not show here.", kPrmTypes[g_prmType]);
		}
		ImGui::SameLine();
		ImGui::Checkbox("Too heavy", &g_prmHeavy);
		if (ImGui::IsItemHovered()) ImGui::SetTooltip("As if taking it made you over-encumbered (TgtOverW: TOO HEAVY rows).");
		ImGui::Checkbox("Empty", &g_prmEmpty);
		if (ImGui::IsItemHovered()) ImGui::SetTooltip("A container or body with nothing inside (TgtEmpty: EMPTY rows).");
		static const char *kLocks[] = {"Lock: as the type", "No lock", "Lock to pick", "Key only", "Key only, have key"};
		int li = g_prmLock + 1;
		ImGui::SetNextItemWidth(210 * s);
		if (ImGui::Combo("##prmlock", &li, kLocks, 5)) g_prmLock = li - 1;
		if (ImGui::IsItemHovered())
			ImGui::SetTooltip("Containers, doors and terminals: the lock line ([Locked - ...]) and the lock rows\n(LOCK / SKILL, NEEDS A KEY, YOU HAVE THE KEY).");
		ImGui::TextDisabled("edits [%s]", PrmSec(g_prmType).c_str());
	}
	ImGui::End();
}

// ---------------------------------------------------------------- other mods' HUD parts ([Foreign.*])
// Foreign.gek puts each [Foreign.<name>] section in a slot of HUDMainMenu/HSF_Root/HSFFgn (_s name, _p path, _ox / _oy
// offset in HUD units, _hd hide) and a tick moves the tile: where its mod last put it (_bx / _by) + the offset.
// The editor shows a box on each (Show all, or this page open) and lets you drag it while the page is open.
static const std::string kFgn = "HUDMainMenu/HSF_Root/HSFFgn/";
static const int kFgnMax = 8;
static int g_fgnDrag = -1;			// slot being dragged on the HUD
static double g_fgnX0 = 0, g_fgnY0 = 0;	// its X / Y (skin pixels) when the drag started
static ImVec2 g_fgnDelta(0, 0);		// mouse movement since then (screen pixels)
static std::string g_fgnDragSec;
static char g_fgnNewName[64], g_fgnNewPath[256];

struct FgnSlot
{
	std::string name, path;
	bool exists = false, on = false;
	double x = 0, y = 0, w = 0, h = 0, bx = 0, by = 0, ox = 0, oy = 0, hd = 0, fx = 0, justify = 0;
};

static std::string FgnStrip(const std::string &s) { return (s.size() > 1 && s[0] == '|') ? s.substr(1) : std::string(); }

static bool ReadFgnSlot(int i, FgnSlot &o)
{
	std::string n = std::to_string(i);
	o.path = FgnStrip(ReadString(CachedExpr("GetUIString \"" + kFgn + "_p" + n + "\"")));
	if (o.path.empty()) return false;
	o.name = FgnStrip(ReadString(CachedExpr("GetUIString \"" + kFgn + "_s" + n + "\"")));
	o.on = ReadUi(kFgn + "_on" + n) > 0.5;
	o.bx = ReadUi(kFgn + "_bx" + n);
	o.by = ReadUi(kFgn + "_by" + n);
	o.ox = ReadUi(kFgn + "_ox" + n);
	o.oy = ReadUi(kFgn + "_oy" + n);
	o.hd = ReadUi(kFgn + "_hd" + n);
	o.fx = ReadUi(kFgn + "_fx" + n);	// Fixed=1: _ox / _oy are the place itself, not added to _bx / _by
	o.exists = UiExists(o.path);
	if (o.exists)
	{
		o.x = ReadUi(o.path + "/x");
		o.y = ReadUi(o.path + "/y");
		o.w = ReadUi(o.path + "/width");
		o.h = ReadUi(o.path + "/height");
		o.justify = ReadUi(o.path + "/justify");
	}
	return true;
}

// Fixed=1 with Anchor=Right / Center: X counts on a 16:9 screen, this is what Foreign.gek adds to it (HUD units)
static double FgnAnchorShift(const std::string &sec)
{
	if (atof(g_skin.Get(sec, "Fixed").c_str()) == 0) return 0;
	std::string a = g_skin.Get(sec, "Anchor");
	double part = IniEquals(a, "Right") ? 1 : IniEquals(a, "Center") ? 0.5 : 0;
	double sw = part > 0 ? ReadUi(kSkinTiles + "_sw", 0) : 0;
	return sw > 0 ? (sw - 5120.0 / 3) * part : 0;
}

// every slot Foreign.gek filled (have[i] false = empty slot)
static bool ReadFgnSlots(FgnSlot out[], bool have[])
{
	bool any = false;
	for (int i = 0; i < kFgnMax; i++)
	{
		have[i] = false;
		out[i] = FgnSlot();
	}
	if (!UiExists("HUDMainMenu/HSF_Root/HSFFgn")) return false;
	int n = (int)ReadUi(kFgn + "_n");
	for (int i = 0; i < n && i < kFgnMax; i++)
	{
		have[i] = ReadFgnSlot(i, out[i]);
		any = any || have[i];
	}
	return any;
}

// the slot Foreign.gek gave a section (-1 = none: not read yet, no Path, or past the 8th part)
static int FgnSlotOf(const std::string &sec, const FgnSlot slots[], const bool have[])
{
	for (int i = 0; i < kFgnMax; i++)
		if (have[i] && IniEquals("Foreign." + slots[i].name, sec)) return i;
	return -1;
}

// a parent with locus moves its children: add those parents' places (HUDMainMenu itself sits at 0, 0)
static void FgnParentPlace(const std::string &path, double &ax, double &ay)
{
	ax = ay = 0;
	size_t p = path.find('/');
	while (p != std::string::npos)
	{
		size_t q = path.find('/', p + 1);
		if (q == std::string::npos) break;
		std::string anc = path.substr(0, q);
		if (ReadUi(anc + "/locus") > 0.5)
		{
			ax += ReadUi(anc + "/x");
			ay += ReadUi(anc + "/y");
		}
		p = q;
	}
}

// what a Path key may hold: the generated tick writes it into a script line (no quotes, ; or %), | splits the list
static std::string FgnNormPath(const std::string &in, std::string &why)
{
	std::string p = TrimStr(in);
	for (char &c : p)
		if (c == '\\') c = '/';
	while (!p.empty() && p[0] == '/') p.erase(0, 1);
	while (!p.empty() && p.back() == '/') p.pop_back();
	why.clear();
	if (p.empty()) why = "the path is empty";
	else if (p.find_first_of("\";%|") != std::string::npos) why = "a path cannot hold \" ; % or |";
	return why.empty() ? p : std::string();
}

static std::string FgnFull(const std::string &p) { return _strnicmp(p.c_str(), "HUDMainMenu/", 12) == 0 ? p : "HUDMainMenu/" + p; }

static std::vector<std::string> FgnSections()
{
	std::vector<std::string> out;
	for (const IniLine &l : g_skin.lines)
	{
		if (l.kind != IniLine::kSection || !IsForeignSection(l.section)) continue;
		bool dup = false;
		for (auto &o : out)
			if (IniEquals(o, l.section)) dup = true;
		if (!dup) out.push_back(l.section);
	}
	return out;
}

static void RemoveSection(const std::string &section)
{
	bool any = false;
	for (const IniLine &l : g_skin.lines)
		if (IniEquals(l.section, section)) any = true;
	if (!any) return;
	PushUndo(g_skin.lines);
	std::vector<IniLine> keep;
	const std::vector<IniLine> &all = g_skin.lines;
	for (size_t i = 0; i < all.size(); i++)
	{
		if (IniEquals(all[i].section, section))
		{
			// what follows its last key (blank lines, a heading in comments) belongs to the next section
			size_t k = i;
			while (k < all.size() && all[k].kind == IniLine::kOther && all[k].file == all[i].file && IniEquals(all[k].section, section)) k++;
			bool last = k > i && (k == all.size() || all[k].kind == IniLine::kSection || all[k].file != all[i].file);
			if (!last) continue;
			for (; i < k; i++)
			{
				keep.push_back(all[i]);
				keep.back().section = keep.size() > 1 ? keep[keep.size() - 2].section : std::string();
			}
			i--;
			continue;
		}
		keep.push_back(all[i]);
	}
	g_skin.lines = keep;
	CommitChange("removed [" + section + "]");
	if (IsStockSection(section)) g_stockPush = true;
	if (IsForeignSection(section)) g_foreignPush = true;
}

// parts of other mods FORESKIN knows by name: offered on the page when they are on the HUD and not added yet
// fixed: added with Fixed=1 (B42 Inspect's own place jumps between 300, 500 and 1360, 773 with the font it sets at
// every inspect - an offset on top of that lands in two places)
static const struct { const char *name, *path, *what; bool fixed; } kKnownFgn[] = {
	{"B42Inspect", "B42InsText", "B42 Inspect - the ammo / weapon condition text (its frame follows it)", true},
};

static bool FgnAdd(const std::string &nameIn, const std::string &pathIn, bool fixed = false)
{
	std::string name = TrimStr(nameIn), why;
	std::string path = FgnNormPath(pathIn, why);
	if (name.empty())
	{
		g_status = "Give the part a name (letters, digits, _ and -)";
		return false;
	}
	for (char c : name)
		if (!isalnum((unsigned char)c) && c != '_' && c != '-')
		{
			g_status = "A name may hold letters, digits, _ and - only";
			return false;
		}
	if (!why.empty())
	{
		g_status = "Path: " + why;
		return false;
	}
	std::string sec = "Foreign." + name;
	for (auto &s : FgnSections())
	{
		if (IniEquals(s, sec))
		{
			g_status = "[" + sec + "] is there already";
			return false;
		}
		if (IniEquals(FgnFull(g_skin.Get(s, "Path")), FgnFull(path)))
		{
			g_status = "[" + s + "] already moves " + path;
			return false;
		}
	}
	if (fixed)
	{
		// start where it is now: its place in skin pixels
		double sc = ReadUi(kSkinTiles + "_sc", 1), px = 0, py = 0;
		if (sc <= 0) sc = 1;
		std::string full = FgnFull(path);
		if (UiExists(full))
		{
			px = floor(ReadUi(full + "/x") / sc + 0.5);
			py = floor(ReadUi(full + "/y") / sc + 0.5);
		}
		SetKeys(sec, {{"Path", path}, {"X", FormatNumber(px)}, {"Y", FormatNumber(py)}, {"Fixed", "1"}}, "added (another mod's HUD part, fixed place)");
		return true;
	}
	SetKeys(sec, {{"Path", path}, {"X", "0"}, {"Y", "0"}}, "added (another mod's HUD part)");
	return true;
}

static void DrawForeign()
{
	ImGui::TextColored(kAmber, "Other mods' HUD");
	ImGui::TextWrapped("HUD parts that other mods add (an inspect text, a meter ...). Their mod still draws them - "
		"FORESKIN only moves them (on top of where their mod puts them) or hides them. While this page is open, "
		"drag their boxes on the HUD.");
	std::vector<std::string> secs = FgnSections();
	{
		std::string tk = FgnStrip(ReadString(CachedExpr("GetUIString \"" + kFgn + "_tk\"")));
		if (!UiExists("HUDMainMenu/HSF_Root/HSFFgn"))
			ImGui::TextDisabled("Not running: Foreign.gek has not run in this game session (restart the game once).");
		else if (!secs.empty())
		{
			ImGui::TextDisabled("mover: %s", tk.empty() ? "none" : tk.c_str());
			if (ImGui::IsItemHovered())
				g_help = "The script that moves these parts every frame (zGenForeign<n> = written for these paths, ForeignTick = the generic one).";
		}
	}
	FgnSlot slots[kFgnMax];
	bool have[kFgnMax];
	ReadFgnSlots(slots, have);
	int shown = 0;
	for (const std::string &sec : secs)
	{
		ImGui::PushID(sec.c_str());
		Section(sec.substr(8).c_str());
		int slot = FgnSlotOf(sec, slots, have);
		FgnSlot st;
		if (slot >= 0) st = slots[slot];
		if (slot < 0 && shown >= kFgnMax)
			ImGui::TextColored(ImVec4(0.9f, 0.4f, 0.35f, 1.0f), "Not used: FORESKIN moves the first %d parts only", kFgnMax);
		else if (slot < 0)
			ImGui::TextColored(ImVec4(0.9f, 0.4f, 0.35f, 1.0f), "Not read yet, or no Path");
		else if (!st.exists)
			ImGui::TextColored(ImVec4(0.9f, 0.4f, 0.35f, 1.0f), "Not on the HUD now - its mod has not made it yet, or the path is wrong");
		else if (st.fx != 0)
			ImGui::TextColored(ImVec4(0.45f, 0.8f, 0.45f, 1.0f), "On the HUD - fixed place (its mod puts it at %.0f, %.0f)", st.on ? st.bx : st.x, st.on ? st.by : st.y);
		else
			ImGui::TextColored(ImVec4(0.45f, 0.8f, 0.45f, 1.0f), "On the HUD - its mod puts it at %.0f, %.0f", st.on ? st.bx : st.x, st.on ? st.by : st.y);
		if (ImGui::IsItemHovered())
			g_help = "Checked now. Some parts only exist after their mod made them (B42 Inspect: once you are in the game).";
		shown++;

		Label("Path", "");
		std::string v, why;
		if (EditString(sec + ":Path", g_skin.Get(sec, "Path"), 320 * g_scale, v))
		{
			std::string p = FgnNormPath(v, why);
			if (!why.empty())
				g_status = "Path: " + why;
			else
				SetKey(sec, "Path", p);
		}
		if (ImGui::IsItemHovered())
			g_help = "The tile under HUDMainMenu - its name= in that mod's menu XML. Children: Parent/Child, the n-th of a name: name:n.";
		bool fixed = atof(g_skin.Get(sec, "Fixed").c_str()) != 0;
		if (fixed)
		{
			StockNumber(sec.c_str(), "X", "Place X", 0, 0.5f, "Where it sits from the left edge of a 16:9 screen (pixels at BaseHeight). Fixed: its mod's own place does not count.");
			static const char *const kSides[] = {"Left", "Center", "Right"};
			std::string a = g_skin.Get(sec, "Anchor");
			int cur = IniEquals(a, "Right") ? 2 : IniEquals(a, "Center") ? 1 : 0;
			Label("Keeps to", "");
			ImGui::SetNextItemWidth(120 * g_scale);
			if (ImGui::Combo("##fgnside", &cur, kSides, 3)) SetKey(sec, "Anchor", kSides[cur]);
			if (ImGui::IsItemHovered())
				g_help = "On a screen that is not 16:9: which edge (or the middle) it keeps its distance to. No change on a 16:9 screen.";
			StockNumber(sec.c_str(), "Y", "Place Y", 0, 0.5f, "Where it sits from the top (pixels at BaseHeight).");
		}
		else
		{
			StockNumber(sec.c_str(), "X", "Move X", 0, 0.5f, "Move it sideways (pixels at BaseHeight; its mod still places it, this is added).");
			StockNumber(sec.c_str(), "Y", "Move Y", 0, 0.5f, "Move it up (-) or down (+).");
		}
		Label("Fixed place", "");
		if (ImGui::Checkbox("##fixed", &fixed))
		{
			// keep it where it is on the screen: the mod's place (skin pixels) goes into X / Y or comes out of them
			double sc = ReadUi(kSkinTiles + "_sc", 1);
			if (sc <= 0) sc = 1;
			double bx = st.on ? st.bx : st.x, by = st.on ? st.by : st.y;
			double x = atof(g_skin.Get(sec, "X").c_str()), y = atof(g_skin.Get(sec, "Y").c_str());
			double d = fixed ? 1 : -1;
			if (slot >= 0 && st.exists)
			{
				// (Anchor= counts only while it is fixed)
				double shift = 0;
				std::string a = g_skin.Get(sec, "Anchor");
				double sw = ReadUi(kSkinTiles + "_sw", 0);
				if (sw > 0) shift = (sw - 5120.0 / 3) * (IniEquals(a, "Right") ? 1 : IniEquals(a, "Center") ? 0.5 : 0);
				x = floor(x + d * (bx - shift) / sc + 0.5);
				y = floor(y + d * by / sc + 0.5);
			}
			SetKeys(sec, {{"X", FormatNumber(x)}, {"Y", FormatNumber(y)}, {"Fixed", fixed ? "1" : "0"}}, fixed ? "fixed place" : "follows its mod again");
		}
		if (ImGui::IsItemHovered())
			g_help = "On: X / Y are its place on the screen and its mod's place no longer counts - for a mod that moves it "
				"itself now and then (B42 Inspect jumps with its font). Off: X / Y are added to where its mod puts it.";
		bool hide = atof(g_skin.Get(sec, "Hide").c_str()) != 0;
		Label("Hide", "");
		if (ImGui::Checkbox("##hide", &hide)) SetKey(sec, "Hide", hide ? "1" : "0");
		if (ImGui::IsItemHovered())
			g_help = "Move it off the screen (everything that follows its place goes with it).";
		ImGui::SameLine();
		if (ImGui::Button("Reset place")) SetKeys(sec, {{"X", "0"}, {"Y", "0"}, {"Fixed", "0"}}, "place reset");
		if (ImGui::IsItemHovered()) g_help = "Back to where its mod puts it (X and Y 0, Fixed place off).";
		ImGui::SameLine();
		if (ImGui::Button("Remove")) RemoveSection(sec);
		if (ImGui::IsItemHovered()) g_help = "Drop this section: the part goes back to its mod's place (undo brings it back).";
		ImGui::PopID();
	}

	Section("Add a part");
	if ((int)secs.size() >= kFgnMax)
		ImGui::TextDisabled("%d parts already - FORESKIN moves up to %d.", (int)secs.size(), kFgnMax);
	else
	{
		bool known = false;
		for (const auto &k : kKnownFgn)
		{
			bool have = false;
			for (auto &s : secs)
				if (IniEquals(FgnFull(g_skin.Get(s, "Path")), FgnFull(k.path))) have = true;
			if (have || !UiExists(FgnFull(k.path))) continue;
			if (!known) ImGui::TextDisabled("Found on the HUD now:");
			known = true;
			ImGui::PushID(k.name);
			if (ImGui::Button("Add")) FgnAdd(k.name, k.path, k.fixed);
			ImGui::SameLine();
			ImGui::TextUnformatted(k.what);
			ImGui::PopID();
		}
		Label("Name", "");
		ImGui::SetNextItemWidth(200 * g_scale);
		ImGui::InputTextWithHint("##fgnname", "e.g. MyMeter", g_fgnNewName, sizeof(g_fgnNewName));
		if (ImGui::IsItemHovered()) g_help = "The section becomes [Foreign.<name>]. Letters, digits, _ and -.";
		Label("Path", "");
		ImGui::SetNextItemWidth(320 * g_scale);
		ImGui::InputTextWithHint("##fgnpath", "tile name, e.g. B42InsText", g_fgnNewPath, sizeof(g_fgnNewPath));
		if (ImGui::IsItemHovered())
			g_help = "The tile's name= in that mod's XML (menus\\prefabs\\..., or the file it injects). Under HUDMainMenu; Parent/Child for one inside another.";
		std::string why, p = FgnNormPath(g_fgnNewPath, why);
		if (!p.empty())
		{
			ImGui::SameLine();
			if (UiExists(FgnFull(p)))
				ImGui::TextColored(ImVec4(0.45f, 0.8f, 0.45f, 1.0f), "found");
			else
				ImGui::TextDisabled("not on the HUD now");
		}
		if (ImGui::Button("Add part") && FgnAdd(g_fgnNewName, g_fgnNewPath))
		{
			g_fgnNewName[0] = 0;
			g_fgnNewPath[0] = 0;
		}
	}
}

// the boxes on the HUD: always drawn while every widget is shown, draggable while the page is open
static void DrawForeignBoxes(float W, float H, bool interactive)
{
	(void)W;
	if (!UiExists("HUDMainMenu/HSF_Root/HSFFgn")) return;
	float k = H / 960.0f, s = g_scale;
	double sc = ReadUi(kSkinTiles + "_sc", 1);
	if (sc <= 0) sc = 1;
	ImDrawList *bl = ImGui::GetBackgroundDrawList();
	bool dragSeen = false;
	FgnSlot slots[kFgnMax];
	bool have[kFgnMax];
	ReadFgnSlots(slots, have);
	for (int i = 0; i < kFgnMax; i++)
	{
		if (!have[i]) continue;
		const FgnSlot &st = slots[i];
		double px, py;
		if (st.on)
		{
			px = (st.fx != 0 ? 0 : st.bx) + st.ox;
			py = (st.fx != 0 ? 0 : st.by) + st.oy;
		}
		else if (st.exists)
		{
			px = st.x;
			py = st.y;
		}
		else
			continue;
		double w = st.w < 80 ? 80 : st.w, h = st.h < 24 ? 24 : st.h;
		if (st.exists && st.w > 1)
		{
			// text tiles: x is the centre (justify 2) or the right end (4) of the text
			if (st.justify == 2) px -= st.w / 2;
			else if (st.justify == 4) px -= st.w;
		}
		double ax, ay;
		FgnParentPlace(st.path, ax, ay);
		px += ax;
		py += ay;
		std::string sec = "Foreign." + st.name;
		bool dragging = g_fgnDrag == i && IniEquals(g_fgnDragSec, sec);
		ImVec2 a((float)px * k, (float)py * k), b((float)(px + w) * k, (float)(py + h) * k);
		if (dragging)
		{
			// at the place the mouse holds it (the tick follows a frame or two later)
			double ux = g_fgnX0 * sc + FgnAnchorShift(sec) - st.ox, uy = (g_fgnY0 * sc) - st.oy;
			ImVec2 d((float)ux * k + g_fgnDelta.x, (float)uy * k + g_fgnDelta.y);
			a = ImVec2(a.x + d.x, a.y + d.y);
			b = ImVec2(b.x + d.x, b.y + d.y);
		}
		ImU32 col = st.hd != 0 ? IM_COL32(190, 130, 255, 190) : IM_COL32(120, 210, 255, 200);
		bl->AddRect(a, b, col, 3.0f * s, 0, (interactive ? 2.0f : 1.0f) * s);
		std::string label = st.name + (st.hd != 0 ? " (hidden)" : "") + (st.exists ? "" : " (not on the HUD)");
		bl->AddText(ImVec2(a.x + 3 * s, a.y - ImGui::GetFontSize() - 2 * s), col, label.c_str());
		if (!interactive || !st.exists) continue;

		ImGui::SetNextWindowPos(a, ImGuiCond_Always);
		ImGui::SetNextWindowSize(ImVec2(b.x - a.x, b.y - a.y), ImGuiCond_Always);
		ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
		ImGui::PushStyleVar(ImGuiStyleVar_WindowMinSize, ImVec2(4, 4));
		ImGui::PushStyleVar(ImGuiStyleVar_WindowBorderSize, 0.0f);
		ImGuiWindowFlags fl = ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoBackground | ImGuiWindowFlags_NoSavedSettings |
			ImGuiWindowFlags_NoFocusOnAppearing | ImGuiWindowFlags_NoNav | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoBringToFrontOnFocus;
		if (ImGui::Begin(("##HSFFgn" + std::to_string(i)).c_str(), nullptr, fl))
		{
			ImGui::InvisibleButton("##drag", ImVec2(b.x - a.x, b.y - a.y));
			if (ImGui::IsItemActivated())
			{
				g_fgnDrag = i;
				g_fgnDragSec = sec;
				g_fgnX0 = atof(g_skin.Get(sec, "X").c_str());
				g_fgnY0 = atof(g_skin.Get(sec, "Y").c_str());
				g_fgnDelta = ImVec2(0, 0);
			}
			if (ImGui::IsItemActive() && g_fgnDrag == i)
			{
				dragSeen = true;
				g_fgnDelta = ImGui::GetMouseDragDelta(0, 0.0f);
				g_fgnLiveSlot = i;
				g_fgnLiveX = g_fgnX0 * sc + FgnAnchorShift(sec) + g_fgnDelta.x / k;
				g_fgnLiveY = g_fgnY0 * sc + g_fgnDelta.y / k;
				g_fgnLiveDirty = true;
			}
			if (ImGui::IsItemDeactivated() && g_fgnDrag == i)
			{
				dragSeen = true;
				double nx = floor(g_fgnX0 + g_fgnDelta.x / k / sc + 0.5), ny = floor(g_fgnY0 + g_fgnDelta.y / k / sc + 0.5);
				if (nx != g_fgnX0 || ny != g_fgnY0)
					SetKeys(sec, {{"X", FormatNumber(nx)}, {"Y", FormatNumber(ny)}}, "moved on the HUD");
				g_fgnDrag = -1;
				g_fgnDelta = ImVec2(0, 0);
			}
			if (ImGui::IsItemHovered() && g_fgnDrag < 0)
				ImGui::SetTooltip("[%s]  %s\nDrag to move it (X %s, Y %s).", sec.c_str(), st.path.c_str(),
					g_skin.Get(sec, "X").empty() ? "0" : g_skin.Get(sec, "X").c_str(), g_skin.Get(sec, "Y").empty() ? "0" : g_skin.Get(sec, "Y").c_str());
		}
		ImGui::End();
		ImGui::PopStyleVar(3);
	}
	if (!dragSeen && g_fgnDrag >= 0) g_fgnDrag = -1;	// the page closed or the part went away mid-drag
}

static void DrawStock()
{
	ImGui::TextColored(kAmber, "Stock HUD");
	ImGui::TextDisabled("The game's own HUD parts. A mod that replaces one (prompts, subtitles ...) draws its own instead.");
	for (const StockPart &p : kStockParts)
	{
		ImGui::PushID(p.sec);
		Section(p.title);
		ImGui::TextDisabled("%s", p.help);
		if (IniEquals(p.sec, "Stock.Prompt"))
		{
			Label("Prompt type", "");
			PrmCombo("##prmtype", 240 * g_scale);
			if (ImGui::IsItemHovered()) g_help = "Default = every prompt. Pick a type (Door, Water ...) to give that kind of prompt its own place, Hide or Alpha - [Stock.Prompt.<Type>]. A * marks types that have their own keys.";
			if (g_prmType > 0)
			{
				DrawPromptType();
				ImGui::PopID();
				continue;
			}
		}
		bool hide = TrimStr(g_skin.Get(p.sec, "Hide")) == "1";
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		if (ImGui::Checkbox("Hide", &hide)) SetKey(p.sec, "Hide", hide ? "1" : "0");
		if (ImGui::IsItemHovered()) g_help = "Hide this part (it still works, it is just not drawn).";
		if (!hide)
		{
			if (p.pos)
			{
				StockNumber(p.sec, "X", "Move X", 0, 0.5f, "Move the whole part sideways (pixels at BaseHeight; the game still places it, this is added).");
				StockNumber(p.sec, "Y", "Move Y", 0, 0.5f, "Move the whole part up (-) or down (+).");
				if (IniEquals(p.sec, "Stock.Prompt"))
				{
					// the prompt's three parts, each moved on its own on top of X / Y
					StockNumber(p.sec, "KeyX", "Key X", 0, 0.5f, "Move the key line (E) Take, Open, Talk ...) sideways, on top of Move X.");
					StockNumber(p.sec, "KeyY", "Key Y", 0, 0.5f, "Move the key line up (-) or down (+).");
					StockNumber(p.sec, "NameX", "Name X", 0, 0.5f, "Move the name line (the item, door or person) sideways, on top of Move X.");
					StockNumber(p.sec, "NameY", "Name Y", 0, 0.5f, "Move the name line up (-) or down (+).");
					StockNumber(p.sec, "InfoX", "Info X", 0, 0.5f, "Move the info lines (WG / VAL, separator, lock level, owner ...) sideways, on top of Move X.");
					StockNumber(p.sec, "InfoY", "Info Y", 0, 0.5f, "Move the info lines up (-) or down (+).");
					StockNumber(p.sec, "InfoLeftX", "Info left X", 0, 0.5f, "Move the left info group (VAL and its value on items, Rads on water) sideways, on top of Info X.");
					StockNumber(p.sec, "InfoLeftY", "Info left Y", 0, 0.5f, "Move the left info group up (-) or down (+), on top of Info Y.");
					StockNumber(p.sec, "InfoRightX", "Info right X", 0, 0.5f, "Move the right info group (WG and its value on items, H2O on water) sideways, on top of Info X.");
					StockNumber(p.sec, "InfoRightY", "Info right Y", 0, 0.5f, "Move the right info group up (-) or down (+), on top of Info Y.");
					StockNumber(p.sec, "LockX", "Lock line X", 0, 0.5f, "Move the lock line ([Locked - Hard]) sideways, on top of Info X.");
					StockNumber(p.sec, "LockY", "Lock line Y", 0, 0.5f, "Move the lock line up (-) or down (+), on top of Info Y.");
					// the floating prompt (FloatStyle.gek / DxFloat.gek): [Stock.Prompt] Float / FloatX / FloatY / FloatEdge / FloatMax / FloatSmooth
					ImGui::TextDisabled("Floating: the prompt sits over the thing you look at (the editor's sample floats on the middle of the screen).");
					bool flt = TrimStr(g_skin.Get(p.sec, "Float")) == "1";
					ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
					if (ImGui::Checkbox("Float over the thing", &flt)) SetKey(p.sec, "Float", flt ? "1" : "0");
					if (ImGui::IsItemHovered()) g_help = "The prompt sits over the thing under the crosshair instead of its usual place (Move X / Y are not used while it floats). The widgets under the prompt go along. A prompt type can have its own setting - pick the type above.";
					StockNumber(p.sec, "FloatX", "Float X", 0, 0.5f, "Floating: move the prompt sideways from the point above the thing.");
					StockNumber(p.sec, "FloatY", "Float Y", 0, 0.5f, "Floating: move the prompt up (-) or down (+) from the point above the thing.");
					StockNumber(p.sec, "FloatEdge", "Float edge", 20, 1.0f, "Floating: the prompt stays this far inside the screen (pixels at BaseHeight).");
					StockNumber(p.sec, "FloatMax", "Float max", 0, 1.0f, "Floating: the prompt's point stays this close to the crosshair, sideways and up / down (pixels at BaseHeight). 0 = no limit. For big things, whose point can be far from where you look.");
					{
						std::string cur = g_skin.Get(p.sec, "FloatSmooth");
						float v = cur.empty() ? 0.0f : (float)atof(cur.c_str());
						Label("Float smooth", "");
						float out;
						if (EditNumber(std::string(p.sec) + ":FloatSmooth", v, 0.01f, out, "%.2f")) SetKey(p.sec, "FloatSmooth", FormatNumber(out < 0 ? 0 : out > 2 ? 2 : out));
						if (ImGui::IsItemHovered()) g_help = "Floating: how softly the prompt follows the thing, in seconds (0 = glued to it, 0.05 - 0.15 = soft).";
					}
				}
			}
			if (p.text)
			{
				std::string cur = g_skin.Get(p.sec, "Font");
				bool vui = IniEquals(TrimStr(cur), "VUI");
				Label("Font", "");
				std::string preview = TrimStr(cur).empty() ? "the game's" : FontPreview(cur);
				ImGui::SetNextItemWidth(320 * g_scale);
				if (ImGui::BeginCombo("##font", preview.c_str()))
				{
					if (ImGui::Selectable("the game's", TrimStr(cur).empty())) SetKey(p.sec, "Font", "");
					if (ImGui::Selectable("VUI - your HUD font", vui)) SetKey(p.sec, "Font", "VUI");
					FontComboItems(p.sec, "Font", cur);
					ImGui::EndCombo();
				}
				StockNumber(p.sec, "Size", "Size", 0, 0.1f, "Text size like a Text widget's Size (0 = the game's size).");
			}
			else if (p.tex)
				StockNumber(p.sec, "Zoom", "Zoom %", 100, 1.0f, "Size of the crosshair in percent, around its centre.");
			std::string col = TrimStr(g_skin.Get(p.sec, "Color"));
			bool own = !col.empty();
			ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
			if (ImGui::Checkbox("Own colour", &own)) SetKey(p.sec, "Color", own ? "255,255,255" : "");
			if (ImGui::IsItemHovered()) g_help = "Off = the game's HUD colour. On = this colour (warnings in red stay red).";
			if (own) ColourField(p.sec, "Color", "Colour", "255,255,255");
			{
				std::string a = TrimStr(g_skin.Get(p.sec, "Alpha"));
				int v = a.empty() ? 255 : atoi(a.c_str());
				Label("Alpha", "");
				ImGui::SetNextItemWidth(160.0f * g_scale);
				int nv = v;
				ImGui::SliderInt("##alpha", &nv, 0, 255, "%d", ImGuiSliderFlags_AlwaysClamp);
				if (ImGui::IsItemDeactivatedAfterEdit() && nv != v) SetKey(p.sec, "Alpha", std::to_string(nv));
				if (ImGui::IsItemHovered()) g_help = "How solid the part is (0 = invisible, 255 = as the game draws it).";
			}
			if (p.shadow) StockNumber(p.sec, "Shadow", "Shadow", 0, 0.1f, "A black copy of the text this many pixels down and right (0 = none).");
			if (p.icons)
			{
				bool icons = TrimStr(g_skin.Get(p.sec, "Icons")) != "0";
				ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
				if (ImGui::Checkbox("Icons", &icons)) SetKey(p.sec, "Icons", icons ? "1" : "0");
				if (ImGui::IsItemHovered()) g_help = "The Vault Boy picture and the line beside each message.";
			}
			if (IniEquals(p.sec, "Stock.Prompt"))
			{
				// the WG / VAL separator line (template info_seperator), StockStyle.gek: SepHide / SepAlpha / SepX / SepY / SepTexture
				ImGui::TextDisabled("Separator: the line between the info values (WG / VAL).");
				bool sepHide = TrimStr(g_skin.Get(p.sec, "SepHide")) == "1";
				ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
				if (ImGui::Checkbox("Hide separator", &sepHide)) SetKey(p.sec, "SepHide", sepHide ? "1" : "0");
				if (ImGui::IsItemHovered()) g_help = "Hide the line between WG and VAL (the info text stays).";
				bool keyHide = TrimStr(g_skin.Get(p.sec, "KeyHide")) == "1";
				ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
				if (ImGui::Checkbox("Hide the key line (E) Take)", &keyHide)) SetKey(p.sec, "KeyHide", keyHide ? "1" : "0");
				if (ImGui::IsItemHovered()) g_help = "Hide the game's key line - the key label (E)) and its word - for every prompt type. Use it when a widget shows the key instead (EFT: PrmAct).";
				if (!sepHide)
				{
					std::string a = TrimStr(g_skin.Get(p.sec, "SepAlpha"));
					int v = a.empty() ? 255 : atoi(a.c_str());
					Label("Sep. alpha", "");
					ImGui::SetNextItemWidth(160.0f * g_scale);
					int nv = v;
					ImGui::SliderInt("##sepalpha", &nv, 0, 255, "%d", ImGuiSliderFlags_AlwaysClamp);
					if (ImGui::IsItemDeactivatedAfterEdit() && nv != v) SetKey(p.sec, "SepAlpha", std::to_string(nv));
					if (ImGui::IsItemHovered()) g_help = "How solid the separator is, on top of the prompt's Alpha (0 = invisible).";
					StockNumber(p.sec, "SepX", "Sep. X", 0, 0.5f, "Move the separator sideways, on top of Info X.");
					StockNumber(p.sec, "SepY", "Sep. Y", 0, 0.5f, "Move the separator up (-) or down (+), on top of Info Y.");
					std::string cur = g_skin.Get(p.sec, "SepTexture");
					Label("Sep. picture", "Texture");
					std::string tv;
					if (EditString(std::string(p.sec) + ":SepTexture", cur, ImGui::GetContentRegionAvail().x, tv)) SetKey(p.sec, "SepTexture", tv);
					if (ImGui::IsItemHovered()) g_help = "Your own separator picture (in the skin folder, lib:name or game:path), drawn at the game's size. Empty = the game's line.";
				}
			}
			if (p.tex)
			{
				std::string cur = g_skin.Get(p.sec, "Texture");
				Label("Picture", "Texture");
				std::string v;
				if (EditString(std::string(p.sec) + ":Texture", cur, ImGui::GetContentRegionAvail().x, v)) SetKey(p.sec, "Texture", v);
				if (ImGui::IsItemHovered()) g_help = "Your own crosshair picture (in the skin folder, lib:name or game:path). Empty = the game's (or Real Reticles').";
			}
		}
		ImGui::PopID();
	}
}

// ---------------------------------------------------------------- the Prompt page (1.4.0 prompt redesign)
static bool IsPromptRoot(int i);
// Everything about the widgets under the game's prompt in one place: where they hang (the anchor), the stack
// ([Prompt] Rows / Gap, PromptLayout.gek) and a table of the prompt types with what each one changes.

// a type's prompt is not drawn (StockStyle.gek: its own Alpha / Hide, else Default's) - then it is a fixed anchor
static bool PrmHidden(int t)
{
	std::string h = TrimStr(g_skin.Get("Stock.Prompt", "Hide")), a = TrimStr(g_skin.Get("Stock.Prompt", "Alpha"));
	bool hid = h == "1" || (!a.empty() && atof(a.c_str()) <= 0);
	if (t > 0)
	{
		std::string sec = PrmSec(t);
		h = TrimStr(g_skin.Get(sec, "Hide"));
		a = TrimStr(g_skin.Get(sec, "Alpha"));
		if (!a.empty()) hid = atof(a.c_str()) <= 0;
		if (h == "1") hid = true;
		else if (h == "0" && a.empty() && hid) hid = false;
	}
	return hid;
}

static std::vector<std::string> PromptRows()
{
	std::vector<std::string> out;
	std::string s = g_skin.Get("Prompt", "Rows"), cur;
	for (size_t i = 0; i <= s.size(); i++)
	{
		if (i == s.size() || s[i] == ',')
		{
			cur = TrimStr(cur);
			if (!cur.empty()) out.push_back(cur);
			cur.clear();
		}
		else
			cur += s[i];
	}
	return out;
}

static void SetPromptRows(const std::vector<std::string> &rows)
{
	std::string s;
	for (size_t i = 0; i < rows.size(); i++) s += (i ? ", " : "") + rows[i];
	SetKey("Prompt", "Rows", s);
}

// MoveX / MoveY.<Type> keys of the widgets (that have a value)
static int TypeMoveCount(int t)
{
	if (t <= 0) return 0;
	std::string kx = std::string("MoveX.") + kPrmTypes[t], ky = std::string("MoveY.") + kPrmTypes[t];
	int n = 0;
	for (const IniLine &l : g_skin.lines)
		if (l.kind == IniLine::kKey && (IniEquals(l.key, kx) || IniEquals(l.key, ky)) && !TrimStr(l.value).empty()) n++;
	return n;
}

static int TypeOwnKeys(int t)
{
	if (t <= 0) return 0;
	std::string sec = PrmSec(t);
	int n = 0;
	for (const IniLine &l : g_skin.lines)
		if (l.kind == IniLine::kKey && IniEquals(l.section, sec) && !TrimStr(l.value).empty()) n++;
	return n;
}

static void ResetTypeMoves(int t)
{
	if (TypeMoveCount(t) == 0) return;
	std::string kx = std::string("MoveX.") + kPrmTypes[t], ky = std::string("MoveY.") + kPrmTypes[t];
	PushUndo(g_skin.lines);
	std::vector<IniLine> keep;
	for (const IniLine &l : g_skin.lines)
		if (!(l.kind == IniLine::kKey && (IniEquals(l.key, kx) || IniEquals(l.key, ky)))) keep.push_back(l);
	g_skin.lines = keep;
	CommitChange(std::string("the widgets' own places for ") + kPrmTypes[t] + " dropped");
	QueueDiff("type moves");
}

static void DrawPromptPage()
{
	ImGui::TextColored(kAmber, "Prompt");
	ImGui::TextDisabled("The widgets under the game's prompt (value, weight, lock, key, owner ...): where they hang, how they stack, per type.");

	Section("Where they hang");
	bool hid = PrmHidden(0);
	bool flt = TrimStr(g_skin.Get("Stock.Prompt", "Float")) == "1";
	if (hid)
		ImGui::TextWrapped(flt ? "The game's prompt is hidden and floats: the widgets hang on the floating box over the thing you look at - the same place for every type."
			: "The game's prompt is hidden: the widgets hang on one fixed place (the game's place + Move X / Y below) - the same for every type.");
	else
		ImGui::TextWrapped("The game's prompt is shown: the widgets follow it, also the per-type moves of its info row (Stock HUD page).");
	ImGui::TextDisabled("A type's own place for a widget: pick the type (table below), then drag the widget (MoveX / MoveY.<Type>).");
	{
		bool h = TrimStr(g_skin.Get("Stock.Prompt", "Hide")) == "1";
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		if (ImGui::Checkbox("Hide the game's prompt", &h)) SetKey("Stock.Prompt", "Hide", h ? "1" : "0");
		if (ImGui::IsItemHovered()) g_help = "Hidden, the game's prompt is only a fixed place for the widgets: its per-type moves do nothing then.";
		ImGui::SetCursorPosX(ImGui::GetCursorPosX() + 150.0f * g_scale);
		if (ImGui::Checkbox("Float over the thing", &flt)) SetKey("Stock.Prompt", "Float", flt ? "1" : "0");
		if (ImGui::IsItemHovered()) g_help = "The prompt (and the widgets on it) sits over the thing under the crosshair. In the editor the sample floats on the middle of the screen.";
	}
	if (flt)
	{
		StockNumber("Stock.Prompt", "FloatX", "Float X", 0, 0.5f, "Floating: move the anchor sideways from the point above the thing.");
		StockNumber("Stock.Prompt", "FloatY", "Float Y", 0, 0.5f, "Floating: move the anchor up (-) or down (+) from the point above the thing.");
	}
	StockNumber("Stock.Prompt", "X", "Move X", 0, 0.5f, "Not floating: move the anchor sideways from the game's place.");
	StockNumber("Stock.Prompt", "Y", "Move Y", 0, 0.5f, "Not floating: move the anchor up (-) or down (+) from the game's place.");

	Section("Stack");
	ImGui::TextWrapped("Rows listed here sit one under the other by themselves: a row that is hidden (no lock, not owned ...) leaves no hole and two rows never overlap. Give them all the same Y (where the stack starts). Changes here need a restart (or Re-read + a new game load).");
	std::vector<std::string> rows = PromptRows();
	int act = -1, actKind = 0;	// 1 up, 2 down, 3 remove
	for (int r = 0; r < (int)rows.size(); r++)
	{
		ImGui::PushID(r);
		bool exists = false;
		for (auto &w : g_widgets)
			if (IniEquals(w.name, rows[r])) exists = true;
		ImGui::Text("%d.", r + 1);
		ImGui::SameLine(40.0f * g_scale);
		if (exists) ImGui::TextUnformatted(rows[r].c_str());
		else ImGui::TextColored(ImVec4(0.9f, 0.4f, 0.35f, 1.0f), "%s (no such widget)", rows[r].c_str());
		ImGui::SameLine(260.0f * g_scale);
		if (r > 0 && ImGui::SmallButton("up")) { act = r; actKind = 1; }
		if (r > 0) ImGui::SameLine();
		if (r + 1 < (int)rows.size() && ImGui::SmallButton("down")) { act = r; actKind = 2; }
		if (r + 1 < (int)rows.size()) ImGui::SameLine();
		if (ImGui::SmallButton("remove")) { act = r; actKind = 3; }
		ImGui::PopID();
	}
	if (act >= 0)
	{
		if (actKind == 1) std::swap(rows[act], rows[act - 1]);
		else if (actKind == 2) std::swap(rows[act], rows[act + 1]);
		else rows.erase(rows.begin() + act);
		SetPromptRows(rows);
	}
	{
		Label("Add a row", "");
		ImGui::SetNextItemWidth(240.0f * g_scale);
		if (ImGui::BeginCombo("##addrow", "pick a widget"))
		{
			for (int i = 0; i < (int)g_widgets.size(); i++)
			{
				if (!IsPromptRoot(i)) continue;
				bool in = false;
				for (auto &r : rows)
					if (IniEquals(r, g_widgets[i].name)) in = true;
				if (in) continue;
				if (ImGui::Selectable(g_widgets[i].name.c_str()))
				{
					rows.push_back(g_widgets[i].name);
					SetPromptRows(rows);
				}
			}
			ImGui::EndCombo();
		}
		if (ImGui::IsItemHovered()) g_help = "The prompt widgets (placed from the prompt) that are not in the stack yet. A new row goes to the bottom.";
	}
	StockNumber("Prompt", "Gap", "Gap", 2, 0.5f, "Pixels between two rows of the stack (default 2).");

	Section("Prompt types");
	ImGui::TextDisabled("Show = the sample on the HUD becomes that type (like the drop-down on the Stock HUD page).");
	if (ImGui::BeginTable("##prmtypes", 6, ImGuiTableFlags_RowBg | ImGuiTableFlags_BordersInnerV | ImGuiTableFlags_SizingFixedFit))
	{
		ImGui::TableSetupColumn("Type");
		ImGui::TableSetupColumn("Prompt");
		ImGui::TableSetupColumn("Floats");
		ImGui::TableSetupColumn("Own keys");
		ImGui::TableSetupColumn("Widget places");
		ImGui::TableSetupColumn("");
		ImGui::TableHeadersRow();
		for (int t = 0; t < kPrmCount; t++)
		{
			ImGui::PushID(t);
			ImGui::TableNextRow();
			ImGui::TableNextColumn();
			if (t == g_prmType) ImGui::TextColored(kAmber, "%s", kPrmTypes[t]);
			else ImGui::TextUnformatted(kPrmTypes[t]);
			ImGui::TableNextColumn();
			ImGui::TextUnformatted(PrmHidden(t) ? "hidden" : "shown");
			ImGui::TableNextColumn();
			int from;
			ImGui::TextUnformatted(PrmValue(t, "Float", from) == "1" ? "yes" : "-");
			ImGui::TableNextColumn();
			int own = TypeOwnKeys(t);
			if (own) ImGui::Text("%d", own); else ImGui::TextDisabled("-");
			if (own && ImGui::IsItemHovered()) g_help = std::string("[") + PrmSec(t) + "] has its own keys" + (PrmHidden(t) ? " - the prompt is hidden, only Float / FloatX / FloatY still matter." : ".");
			ImGui::TableNextColumn();
			int mv = TypeMoveCount(t);
			if (mv) ImGui::Text("%d", mv); else ImGui::TextDisabled("-");
			if (mv && ImGui::IsItemHovered()) g_help = std::string("MoveX / MoveY.") + kPrmTypes[t] + " keys of the widgets: their own places for this type.";
			ImGui::TableNextColumn();
			if (ImGui::SmallButton("show")) g_prmType = t;
			if (ImGui::IsItemHovered()) g_help = "The prompt sample on the HUD becomes this type; drags of prompt widgets then go to this type.";
			if (t > 0)
			{
				ImGui::SameLine();
				ImGui::BeginDisabled(mv == 0);
				if (ImGui::SmallButton("reset places")) ResetTypeMoves(t);
				ImGui::EndDisabled();
				if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled)) g_help = std::string("Drop every widget's own place for ") + kPrmTypes[t] + ": they sit where Default puts them. Undo (Ctrl+Z) brings them back.";
				ImGui::SameLine();
				ImGui::BeginDisabled(own == 0);
				if (ImGui::SmallButton("reset keys")) RemoveSection(PrmSec(t));
				ImGui::EndDisabled();
				if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled)) g_help = std::string("Remove [") + PrmSec(t) + "]: this type's prompt is Default's again. Undo (Ctrl+Z) brings it back.";
			}
			ImGui::PopID();
		}
		ImGui::EndTable();
	}
}

// ---------------------------------------------------------------- skin options ([Options], 1.4.0)
// A skin or an addon declares options in its [Options] (Option1=Name | Label | kind | spec | default, Help.Name=);
// the player's values live in Data\Config\FORESKIN\User\<skin>.ini (an addon: User\Addon-<addon>.ini), [Options]
// Name=value, so an update of the skin never overwrites them. Options.gek gives each a slot (HSF_Skin/HSFOpt) and
// its number to _HSF+Opt<slot>: formulas read Opt.Name, IfSetting=Options:Name=A tests the text.
struct SkinOption
{
	int file = 0;
	std::string name, label, kind, spec, def, help;
};
static int g_playerModeRead = -1;
static std::map<std::string, std::string> g_optUser;	// "<file>|<name>" -> the player's value (read when dirty)

static std::vector<SkinOption> ReadOptions()
{
	std::vector<SkinOption> out;
	int files = 1 + (int)g_addonNames.size();
	for (int f = 0; f < files; f++)
		for (int i = 1; i <= 128; i++)
		{
			std::string line = g_skin.GetIn(f, "Options", "Option" + std::to_string(i));
			if (TrimStr(line).empty()) break;
			std::vector<std::string> p;
			std::string cur;
			for (char c : line)
			{
				if (c == '|') { p.push_back(TrimStr(cur)); cur.clear(); }
				else cur += c;
			}
			p.push_back(TrimStr(cur));
			// (1.4.1) a heading: OptionN=- | Ammo & weapon | heading - a header on the Options page, no option (no slot)
			if (p.size() >= 3 && IniEquals(p[2], "heading"))
			{
				SkinOption h;
				h.file = f;
				h.kind = "heading";
				h.label = p[1];
				out.push_back(h);
				continue;
			}
			if (p.size() < 5 || p[0].empty()) continue;
			bool dup = false;
			for (auto &o : out)
				if (o.kind != "heading" && IniEquals(o.name, p[0])) dup = true;
			if (dup) continue;
			SkinOption o;
			o.file = f;
			o.name = p[0];
			o.label = p[1].empty() ? p[0] : p[1];
			o.kind = Lower(p[2]);
			o.spec = p[3];
			o.def = p[4];
			o.help = TrimStr(g_skin.GetIn(f, "Options", "Help." + o.name));
			out.push_back(o);
		}
	return out;
}

static std::string OptUserPath(int file)
{
	std::string n = file <= 0 ? g_skinName : "Addon-" + (file - 1 < (int)g_addonNames.size() ? g_addonNames[file - 1] : std::string("?"));
	return g_root + "Data\\Config\\FORESKIN\\User\\" + n + ".ini";
}

// (1.5.0) kind folder: spec = a folder under Data, the file each choice has ("textures/X/Figures, figure.ini"): the
// subfolders that have it, by name (read again every 2 s, so a folder dropped in while the game runs shows up)
static std::vector<std::string> OptFolders(const SkinOption &o)
{
	static std::map<std::string, std::pair<DWORD, std::vector<std::string>>> cache;
	auto &c = cache[o.spec];
	DWORD now = GetTickCount();
	if (c.first && now - c.first < 2000) return c.second;
	c.first = now ? now : 1;
	c.second.clear();
	size_t comma = o.spec.find(',');
	std::string dir = TrimStr(o.spec.substr(0, comma)), file = comma == std::string::npos ? "" : TrimStr(o.spec.substr(comma + 1));
	for (auto &ch : dir)
		if (ch == '/') ch = '\\';
	std::string base = g_root + "Data\\" + dir + "\\";
	WIN32_FIND_DATAA fd;
	HANDLE h = FindFirstFileA((base + "*").c_str(), &fd);
	if (h == INVALID_HANDLE_VALUE) return c.second;
	do
	{
		std::string n = fd.cFileName;
		if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || n == "." || n == ".." || n.find(' ') != std::string::npos) continue;
		if (!file.empty() && GetFileAttributesA((base + n + "\\" + file).c_str()) == INVALID_FILE_ATTRIBUTES) continue;
		c.second.push_back(n);
	} while (FindNextFileA(h, &fd));
	FindClose(h);
	std::sort(c.second.begin(), c.second.end(), [](const std::string &a, const std::string &b) { return Lower(a) < Lower(b); });
	return c.second;
}

static std::vector<std::string> OptChoices(const SkinOption &o)
{
	if (o.kind == "folder") return OptFolders(o);
	std::vector<std::string> out;
	std::string cur;
	for (size_t i = 0; i <= o.spec.size(); i++)
	{
		// (a space ends a value too, as in Options.gek: the numbers of the choices must be the game's)
		if (i == o.spec.size() || o.spec[i] == ',' || o.spec[i] == ' ')
		{
			cur = TrimStr(cur);
			if (!cur.empty()) out.push_back(cur);
			cur.clear();
		}
		else
			cur += o.spec[i];
	}
	return out;
}

static std::string OptValue(const SkinOption &o)
{
	if (g_optUserDirty)
	{
		g_optUser.clear();
		int files = 1 + (int)g_addonNames.size();
		for (int f = 0; f < files; f++)
		{
			SkinFile u;
			if (!u.Load(OptUserPath(f))) continue;
			for (auto &l : u.lines)
				if (l.kind == IniLine::kKey && IniEquals(l.section, "Options"))
					g_optUser[std::to_string(f) + "|" + Lower(l.key)] = TrimStr(l.value);
		}
		g_optUserDirty = false;
	}
	auto it = g_optUser.find(std::to_string(o.file) + "|" + Lower(o.name));
	std::string v = it == g_optUser.end() ? std::string() : it->second;
	if (v.empty()) v = o.def;
	if (o.kind == "choice" || o.kind == "folder")
	{
		auto ch = OptChoices(o);
		bool in = false;
		for (auto &c : ch)
			if (IniEquals(c, v)) in = true;
		if (!in) v = o.def;
	}
	return v;
}

static double OptNumber(const SkinOption &o, const std::string &v)
{
	if (o.kind == "choice")
	{
		auto ch = OptChoices(o);
		for (size_t i = 0; i < ch.size(); i++)
			if (IniEquals(ch[i], v)) return (double)i;
		return 0;
	}
	return atof(v.c_str());
}

// [Opt.Name] in a key's value: the option's text (IniSub.gek does the same in game; [Ini:...] is left to the game)
static std::string ExpandOpts(const std::string &s)
{
	if (s.find("[Opt.") == std::string::npos) return s;
	std::string out = s;
	auto opts = ReadOptions();
	for (int guard = 0; guard < 16; guard++)
	{
		size_t at = out.find("[Opt."), end = at == std::string::npos ? at : out.find(']', at);
		if (end == std::string::npos) break;
		std::string name = out.substr(at + 5, end - at - 5), val;
		for (auto &o : opts)
			if (IniEquals(o.name, name)) val = OptValue(o);
		out = out.substr(0, at) + val + out.substr(end + 1);
	}
	return out;
}

// (1.4.1) a font combo's text: the number and its font, an [Opt.Name] value with the font the option holds now
static std::string FontPreview(const std::string &cur)
{
	std::string t = TrimStr(cur);
	if (IniEquals(t, "VUI")) return "VUI - your HUD font";
	int n = FontOf(t);
	std::string f = std::to_string(n) + "  " + FontName(n);
	return t.find("[Opt.") != std::string::npos ? t + " = " + f : f;
}

// (1.4.1) the choices of a font combo below "VUI": the skin's / addons' font options (an option with "font" in its
// name: picking it writes [Opt.Name], so the player's Text font / Bold font keeps ruling the widget - a number would
// fix it), then the game's fonts 1..8 and FORESKIN's Bender 27 / 28
static void FontComboItems(const std::string &sec, const char *key, const std::string &cur)
{
	std::string t = TrimStr(cur);
	bool isOpt = t.find("[Opt.") != std::string::npos;
	for (auto &o : ReadOptions())
	{
		if (IniEquals(o.kind, "heading") || Lower(o.name).find("font") == std::string::npos) continue;
		std::string v = "[Opt." + o.name + "]", val = OptValue(o);
		int n = atoi(val.c_str());
		std::string l = "follow option: " + o.label + "  " + v + " = " + val + (n > 0 ? "  " + FontName(n) : std::string());
		if (ImGui::Selectable(l.c_str(), IniEquals(t, v))) SetKey(sec, key, v);
	}
	bool vui = IniEquals(t, "VUI");
	int n = atoi(t.c_str());
	for (int f : {1, 2, 3, 4, 5, 6, 7, 8, 27, 28})
	{
		std::string l = std::to_string(f) + "  " + FontName(f);
		if (ImGui::Selectable(l.c_str(), !vui && !isOpt && n == f)) SetKey(sec, key, std::to_string(f));
	}
}

static void TakeOptBuilt()
{
	g_optUserDirty = true;	// (read from the files, not from what was picked and is not saved)
	g_optBuilt.clear();
	for (auto &o : ReadOptions())
		if (o.kind != "heading") g_optBuilt[std::to_string(o.file) + "|" + Lower(o.name)] = OptValue(o);
}

static bool OptSame(const SkinOption &o, const std::string &a, const std::string &b);

// an IfSetting somewhere tests it: widgets are built by it, so a change shows after a restart
static bool OptBuildsWidgets(const SkinOption &o)
{
	if (o.kind == "folder") return true;
	std::string needle = Lower("Options:" + o.name), text = Lower("[Opt." + o.name + "]"), word = Lower("Opt." + o.name);
	for (auto &l : g_skin.lines)
	{
		if (l.kind != IniLine::kKey) continue;
		std::string v = Lower(l.value);
		if (IniEquals(l.key, "IfSetting") && v.find(needle) != std::string::npos) return true;
		// (1.4.1) [Opt.Name] is put in when the widget is built (Font=, Texture= ...), Scale= is read then too
		if (v.find(text) != std::string::npos) return true;
		if (IniEquals(l.key, "Scale") && v.find(word) != std::string::npos) return true;
	}
	return false;
}

// the same, kept: it reads the whole skin for one option (read again after a change of the skin)
static bool OptBuildsKept(const SkinOption &o)
{
	static std::map<std::string, bool> kept;
	static DWORD rev = 0;
	if (rev != g_linesRev)
	{
		kept.clear();
		rev = g_linesRev;
	}
	std::string k = std::to_string(o.file) + "|" + Lower(o.name);
	auto it = kept.find(k);
	return it != kept.end() ? it->second : (kept[k] = OptBuildsWidgets(o));
}

// v "" = back to the default: the file gets an empty value, so a new default of a later version counts
static void SetOption(const SkinOption &o, const std::string &v0, bool save = true)
{
	const std::string v = v0.empty() ? o.def : v0;
	std::string path = OptUserPath(o.file);
	if (save) CreateDirectoryA((g_root + "Data\\Config\\FORESKIN\\User").c_str(), nullptr);
	SkinFile u;
	if (!save)
		;	// a colour being dragged: live only, saved when it rests (FlushOptColor)
	else if (u.Load(path))
	{
		u.Set("Options", o.name, v0);
		std::string err;
		if (!u.Save(err))
		{
			g_status = err;
			return;
		}
	}
	else
	{
		std::string text = "; FORESKIN: your options for this skin / addon (the editor's Options page). Delete a line for the default.\r\n[Options]\r\n" + o.name + "=" + v0 + "\r\n";
		if (!WriteWholeFile(path, text))
		{
			g_status = "Cannot write " + path;
			return;
		}
	}
	g_optUser[std::to_string(o.file) + "|" + Lower(o.name)] = v0;
	g_status = "Option " + o.name + " = " + v;
	if (save && OptBuildsWidgets(o))
	{
		// (back at the value the HUD was built with: nothing left to rebuild)
		auto was = g_optBuilt.find(std::to_string(o.file) + "|" + Lower(o.name));
		bool same = was != g_optBuilt.end() && OptSame(o, was->second, v);
		auto in = std::find(g_optRebuild.begin(), g_optRebuild.end(), o.name);
		if (same && in != g_optRebuild.end()) g_optRebuild.erase(in);
		else if (!same && in == g_optRebuild.end()) g_optRebuild.push_back(o.name);
		if (!same) g_status += " - press \"Rebuild the HUD now\" to see it";
	}
	if (save) Log("option: %s = %s (%s)", o.name.c_str(), v.c_str(), path.c_str());
	if (save && o.kind == "color") g_stockPush = true;	// [Stock.*] Color=@Opt.Name (StockStyle.gek reads its channels)
	// live: its slot's channel (Options.gek counted the same names)
	const std::string P = "HUDMainMenu/HSF_Root/HSF_Skin/HSFOpt/";
	int n = (int)ReadUi(P + "_n", 0);
	for (int i = 0; i < n && i < 64; i++)
		if (IniEquals(ReadUiText(P + "_w" + std::to_string(i)), "|" + o.name))
		{
			LiveBatch b;
			b.Num("HUDMainMenu/_HSF+Opt" + std::to_string(i), OptNumber(o, v));
			b.Str(P + "_s" + std::to_string(i), "|" + v);
			int c = (int)ReadUi(P + "_c" + std::to_string(i), -1);
			float rgba[4];
			if (o.kind == "color" && c >= 0 && c < 16 && ParseRGBA(v, rgba))
				for (int k = 0; k < 4; k++)
					b.Num("HUDMainMenu/_HSF+OptC" + std::to_string(c) + "rgba"[k], floor(rgba[k] + 0.5));
			b.Run("option");
			break;
		}
}

static bool OptColorGet(const std::string &name, std::string &out)
{
	for (auto &o : ReadOptions())
		if (o.kind == "color" && IniEquals(o.name, name))
		{
			out = OptValue(o);
			return true;
		}
	return false;
}

static std::vector<std::pair<std::string, std::string>> OptColorList()
{
	std::vector<std::pair<std::string, std::string>> out;
	for (auto &o : ReadOptions())
		if (o.kind == "color") out.push_back({o.name, OptValue(o)});
	return out;
}

// the same value (a colour: the same numbers, "200, 180, 90" = "200,180,90,255")
static bool OptSame(const SkinOption &o, const std::string &a, const std::string &b)
{
	if (o.kind != "color") return a == b;
	float x[4], y[4];
	if (!ParseRGBA(a, x) || !ParseRGBA(b, y)) return a == b;
	for (int k = 0; k < 4; k++)
		if (fabsf(x[k] - y[k]) > 0.5f) return false;
	return true;
}

// a colour option being dragged: the HUD follows live (10 a second), the file is written when it rests
static SkinOption g_optColO;
static std::string g_optColV;
static DWORD g_optColT = 0, g_optColPush = 0;
static bool g_optColPending = false;
static void FlushOptColor(bool now)
{
	if (!g_optColPending || (!now && GetTickCount() - g_optColT < 400)) return;
	g_optColPending = false;
	SetOption(g_optColO, g_optColV, true);
}

// "Saved, shown after a rebuild (N): ..." with the button that rebuilds the HUD from the current skin
static void DrawRebuildNotice()
{
	if (g_restart.empty() && g_optRebuild.empty()) return;
	std::vector<std::string> all = g_restart;
	for (auto &o : g_optRebuild) all.push_back("option " + o);
	std::string list, full;
	for (size_t r = 0; r < all.size(); r++)
	{
		if (r < 4) list += (r ? ", " : "") + all[r];
		full += (r ? ", " : "") + all[r];
	}
	if (all.size() > 4) list += ", ...";
	if (g_rebuildAsked && GetTickCount() - g_rebuildAskedAt > 120000) g_rebuildAsked = false;
	if (g_rebuildAsked)
	{
		ImGui::TextColored(kAmber, "Rebuilding the HUD (%u changes) - the editor closes for it", (unsigned)all.size());
		return;
	}
	bool can = CanRebuild();
	ImGui::BeginDisabled(!can);
	if (ImGui::SmallButton("Rebuild the HUD now")) RequestRebuild("button");
	ImGui::EndDisabled();
	if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled))
		g_help = can ? "Builds the HUD again from this skin (as a skin switch): the editor closes, it waits until a fight ends, a few seconds. Then everything listed shows - no game restart."
			: "Not possible in this session (older scripts, or the skin is not built yet) - a game restart shows the changes.";
	ImGui::SameLine();
	ImGui::TextColored(kAmber, "Saved, shown after a rebuild (%u): %s", (unsigned)all.size(), list.c_str());
	if (ImGui::IsItemHovered())
		g_help = "The HUD is built once per game session. Size, colours, text, Value, Parent, options that build widgets and similar are saved now; \"Rebuild the HUD now\" (or a game restart) shows them: " + full;
}

static void DrawOptions()
{
	FlushOptColor(false);
	ImGui::TextColored(kAmber, "Options");
	ImGui::TextDisabled("The skin's and the addons' own options. Saved for you in Config\\FORESKIN\\User - a new version of the skin keeps them.");
	DrawRebuildNotice();
	std::vector<SkinOption> opts = ReadOptions();
	if (opts.empty())
	{
		ImGui::TextWrapped("This skin and its addons have no options. A skin maker adds them in [Options] (Skin Guide: Options).");
		return;
	}
	// the label column as wide as the longest label (the usual 150 px cut long ones under the control)
	float col = 150.0f * g_scale;
	for (auto &o : opts)
		if (o.kind != "heading") col = std::max(col, ImGui::CalcTextSize(o.label.c_str()).x + 16.0f * g_scale);
	col = std::min(col, ImGui::GetContentRegionAvail().x * 0.6f);
	int lastFile = -1;
	for (size_t k = 0; k < opts.size(); k++)
	{
		const SkinOption &o = opts[k];
		if (o.file != lastFile)
		{
			lastFile = o.file;
			Section(o.file == 0 ? ("Skin: " + g_skinName).c_str() : ("Addon: " + g_addonNames[o.file - 1]).c_str());
		}
		if (o.kind == "heading")
		{
			// (1.4.1) a group of the skin's options (by widget): a lighter header under the file's own
			ImGui::Spacing();
			ImGui::TextColored(ImVec4(kAmber.x, kAmber.y, kAmber.z, 0.75f), "  %s", o.label.c_str());
			ImGui::SameLine();
			float y = ImGui::GetCursorScreenPos().y + ImGui::GetTextLineHeight() * 0.5f, x = ImGui::GetCursorScreenPos().x;
			float x2 = x + ImGui::GetContentRegionAvail().x;
			if (x2 > x) ImGui::GetWindowDrawList()->AddLine(ImVec2(x, y), ImVec2(x2, y), ImGui::GetColorU32(ImGuiCol_Separator));
			ImGui::NewLine();
			continue;
		}
		ImGui::PushID((int)k);
		std::string v = OptValue(o);
		ImGui::AlignTextToFramePadding();
		ImGui::TextDisabled("%s", o.label.c_str());
		if (ImGui::IsItemHovered()) g_help = o.help.empty() ? o.label : o.help;
		ImGui::SameLine(col);
		bool restart = OptBuildsKept(o);
		if (o.kind == "toggle")
		{
			bool on = atof(v.c_str()) != 0;
			if (ImGui::Checkbox("##opt", &on)) SetOption(o, on ? "1" : "0");
		}
		else if (o.kind == "choice" || o.kind == "folder")
		{
			auto ch = OptChoices(o);
			ImGui::SetNextItemWidth(220.0f * g_scale);
			if (ImGui::BeginCombo("##opt", v.c_str()))
			{
				for (auto &c : ch)
					if (ImGui::Selectable(c.c_str(), IniEquals(c, v))) SetOption(o, c);
				ImGui::EndCombo();
			}
		}
		else if (o.kind == "slider")
		{
			double lo = 0, hi = 1, step = 0;
			sscanf(o.spec.c_str(), "%lf , %lf , %lf", &lo, &hi, &step);
			// (2026-12-11) the value being dragged lives here: f was read again from the saved value every frame, so the
			// handle jumped back and the slider could not be dragged (only clicked)
			static std::map<std::string, float> s_drag;
			const std::string dk = std::to_string(o.file) + "|" + Lower(o.name);
			auto it = s_drag.find(dk);
			if (it != s_drag.end() && !ImGui::IsAnyItemActive())
			{
				s_drag.erase(it);	// (the editor was closed while it was held)
				it = s_drag.end();
			}
			float f = it != s_drag.end() ? it->second : (float)atof(v.c_str());
			ImGui::SetNextItemWidth(220.0f * g_scale);
			ImGui::SliderFloat("##opt", &f, (float)lo, (float)hi, step >= 1 || step == 0 ? "%.0f" : "%.2f", ImGuiSliderFlags_AlwaysClamp);
			if (ImGui::IsItemActive())
			{
				s_drag[dk] = f;
				// live while dragging (a formula's Opt.Name follows), on each new step; saved when let go
				float sn = step > 0 ? (float)(lo + floor((f - lo) / step + 0.5) * step) : f;
				std::string nv = FormatNumber(sn);
				if (nv != v)
				{
					SetOption(o, nv, false);
					// (saved also when the editor closes with the slider still held)
					g_optColO = o;
					g_optColV = nv;
					g_optColT = GetTickCount();
					g_optColPending = true;
				}
			}
			if (ImGui::IsItemDeactivated())
			{
				s_drag.erase(dk);
				g_optColPending = false;
				if (step > 0) f = (float)(lo + floor((f - lo) / step + 0.5) * step);
				SetOption(o, FormatNumber(f));
			}
		}
		else if (o.kind == "color")
		{
			float c[4] = {255, 255, 255, 255};
			if (!ParseRGBA(v, c)) ParseRGBA(o.def, c);
			float f[4] = {c[0] / 255.0f, c[1] / 255.0f, c[2] / 255.0f, c[3] / 255.0f};
			ImGui::SetNextItemWidth(260.0f * g_scale);
			if (ImGui::ColorEdit4("##opt", f, ImGuiColorEditFlags_AlphaBar | ImGuiColorEditFlags_Uint8 | ImGuiColorEditFlags_DisplayRGB |
				ImGuiColorEditFlags_InputRGB | ImGuiColorEditFlags_AlphaPreviewHalf))
			{
				float n[4] = {f[0] * 255, f[1] * 255, f[2] * 255, f[3] * 255};
				std::string nv = FormatRGBA(n);
				DWORD now = GetTickCount();
				g_optColO = o;
				g_optColV = nv;
				g_optColT = now;
				g_optColPending = true;
				g_optUser[std::to_string(o.file) + "|" + Lower(o.name)] = nv;
				if (now - g_optColPush >= 100)
				{
					g_optColPush = now;
					SetOption(o, nv, false);
				}
			}
		}
		else
			ImGui::TextDisabled("(kind \"%s\" is not known: toggle, choice, slider or color)", o.kind.c_str());
		if (ImGui::IsItemHovered())
			g_help = (o.help.empty() ? o.label : o.help) + (restart ? "  (builds widgets: shown after \"Rebuild the HUD now\" or a game restart)" : "");
		ImGui::SameLine();
		bool isDef = OptSame(o, v, o.def);
		ImGui::BeginDisabled(isDef);
		if (ImGui::SmallButton("default"))
		{
			if (g_optColPending && IniEquals(g_optColO.name, o.name)) g_optColPending = false;
			SetOption(o, "");
		}
		ImGui::EndDisabled();
		if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled)) g_help = "Back to the skin's own value: " + o.def;
		if (restart)
		{
			ImGui::SameLine();
			ImGui::TextDisabled("(rebuild)");
			if (ImGui::IsItemHovered()) g_help = "This option builds widgets: \"Rebuild the HUD now\" (top of the page) shows it in a few seconds, or a game restart.";
		}
		ImGui::PopID();
	}
}

static void DrawSkins()
{
	if (g_skinListDirty) ListSkins();
	ImGui::TextColored(kAmber, "Skins");
	ImGui::TextDisabled("Data\\Config\\FORESKIN\\Skins - the one in use is saved in FORESKIN.ini");
	Section("Installed");
	for (size_t i = 0; i < g_skinList.size(); i++)
	{
		const SkinEntry &e = g_skinList[i];
		bool cur = IniEquals(e.folder, g_skinName);
		ImGui::PushID((int)i);
		std::string label = e.folder;
		if (!e.name.empty() && !IniEquals(e.name, e.folder)) label += "  (" + e.name + ")";
		if (cur) ImGui::TextColored(kAmber, "> %s", label.c_str());
		else ImGui::Text("  %s", label.c_str());
		ImGui::SameLine(300.0f * g_scale);
		std::string who = e.author.empty() ? "" : "by " + e.author;
		if (!e.version.empty()) who += (who.empty() ? "v" : "  v") + e.version;
		ImGui::TextDisabled("%s", who.c_str());
		ImGui::SameLine(520.0f * g_scale);
		if (cur)
			ImGui::TextDisabled("in use");
		else if (ImGui::SmallButton("Use"))
			g_switchTo = e.folder;
		if (ImGui::IsItemHovered() && !cur)
			g_help = "Switch to this skin now: the editor closes and the HUD is built again from this skin (a few seconds; in a fight it waits until the fight is over).";
		ImGui::PopID();
	}
	if (g_skinList.empty()) ImGui::TextDisabled("No skins found");
	Section("Save a copy");
	ImGui::TextDisabled("Copies %s (skin.ini and its pictures) under a new name and switches to the copy.", g_skinName.c_str());
	Label("New name", "");
	ImGui::SetNextItemWidth(220.0f * g_scale);
	ImGui::InputText("##newskin", g_newSkin, sizeof(g_newSkin), ImGuiInputTextFlags_CharsNoBlank);
	if (ImGui::IsItemHovered()) g_help = "English letters, digits, _ and -. With Mod Organizer the new folders go to overwrite; move them into a mod later if you like.";
	ImGui::SameLine();
	if (ImGui::Button("Save copy"))
	{
		std::string n = g_newSkin;
		ListSkins();
		if (SaveSkinCopy(n))
		{
			g_switchTo = n;
			g_newSkin[0] = 0;
		}
	}
	if (ImGui::Button("Look again")) g_skinListDirty = true;
	if (ImGui::IsItemHovered()) g_help = "Read the Skins folder again (after you add or remove a skin by hand).";
}

static void DrawPalette()
{
	ImGui::TextColored(kAmber, "Palette");
	ImGui::TextDisabled("Shared colours of this skin. Use @Name in any colour key;");
	ImGui::TextDisabled("changing one here changes every widget that uses it.");
	Section("Colours");
	auto pal = PaletteEntries();
	if (pal.empty()) ImGui::TextDisabled("No palette colours yet.");
	for (auto &e : pal) ColourField("Palette", e.first, e.first.c_str(), "");
	ImGui::Spacing();
	static char name[48];
	ImGui::SetNextItemWidth(160 * g_scale);
	ImGui::InputTextWithHint("##newpal", "new colour name", name, sizeof(name));
	ImGui::SameLine();
	bool valid = name[0] != 0;
	for (const char *q = name; *q; q++)
		if (!isalnum((unsigned char)*q) && *q != '_') valid = false;
	bool taken = false;
	for (auto &e : pal)
		if (IniEquals(e.first, name)) taken = true;
	ImGui::BeginDisabled(!valid || taken);
	if (ImGui::Button("Add colour"))
	{
		// into the skin's own [Palette], also when an addon has one with that name
		PushUndo(g_skin.lines);
		g_skin.Set("Palette", name, "255,255,255", 0);
		CommitChange(std::string("Palette: ") + name + " = 255,255,255");
		QueueColour("Palette", name);
		name[0] = 0;
	}
	ImGui::EndDisabled();
	if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled)) g_help = taken ? "This skin has a colour with that name." : "Letters, digits and _ only. It starts white; click its swatch to pick the colour.";
}

// ---------------------------------------------------------------- font and texture fields
static void FontCombo(const WidgetInfo &w, const char *label, const char *key, const char *defName)
{
	std::string cur = g_skin.Get(w.name, key);
	Label(label, key);
	bool vui = IniEquals(TrimStr(cur), "VUI");
	std::string preview = cur.empty() ? std::string(defName) : FontPreview(cur);
	ImGui::SetNextItemWidth(320 * g_scale);
	if (ImGui::BeginCombo(("##font" + w.name + key).c_str(), preview.c_str()))
	{
		if (ImGui::Selectable("VUI - your HUD font", vui)) SetKey(w.name, key, "VUI");
		FontComboItems(w.name, key, cur);
		ImGui::EndCombo();
	}
	HoverHelp(key);
}

static void TextureField(const WidgetInfo &w, const char *label, const char *key)
{
	std::string cur = g_skin.Get(w.name, key);
	Label(label, key);
	std::string v;
	if (EditString(w.name + ":" + key, cur, ImGui::GetContentRegionAvail().x, v)) SetKey(w.name, key, v);
	HoverHelp(key);
	if (!cur.empty())
	{
		std::string path = TexPath(cur, w.file);
		ImGui::Indent(150.0f * g_scale);
		if (TexIsLoose(path))
			ImGui::TextDisabled("Textures\\%s", path.c_str());
		else
			ImGui::TextColored(kAmber, "Textures\\%s - not found as a loose file (fine if it is in a BSA)", path.c_str());
		ImGui::Unindent(150.0f * g_scale);
	}
}

static void DrawPage(const WidgetInfo &w)
{
	ImGui::TextColored(kAmber, "%s", w.name.c_str());
	if (w.parent.empty())
		ImGui::TextDisabled("%s", w.type.c_str());
	else
		ImGui::TextDisabled("%s  -  inside %s", w.type.c_str(), w.parent.c_str());

	{
		std::string mine, pre = w.name + ": ";
		for (auto &r : g_restart)
			if (r.compare(0, pre.size(), pre) == 0) mine += (mine.empty() ? "" : ", ") + r.substr(pre.size());
		if (!mine.empty()) ImGui::TextColored(kAmber, "Shown after a rebuild (the button above) or a game restart: %s", mine.c_str());
	}

	Section("Position");
	KeyField(w, "X", "X", "0");
	KeyField(w, "Y", "Y", "0");
	if (IsTypedWidget(w.name))
	{
		if (g_prmType <= 0)
			ImGui::TextDisabled("Pick a prompt type beside the prompt sample to move this for that type only.");
		else if (StealWidgetNeverFor(w.name, g_prmType))
			ImGui::TextDisabled("Never shows for %s (stealing only, not while pickpocketing) - no place of its own here.", kPrmTypes[g_prmType]);
		else
		{
			std::string tn = kPrmTypes[g_prmType];
			for (int a = 0; a < 2; a++)
			{
				const char *axis = a == 0 ? "MoveX" : "MoveY";
				std::string key = std::string(axis) + "." + tn;
				int from;
				double v = WidgetMove(w.name, axis, g_prmType, from);
				bool own = from == g_prmType;
				Label((std::string(a == 0 ? "Move X " : "Move Y ") + "(" + tn + ")").c_str(), "");
				if (!own) ImGui::PushStyleColor(ImGuiCol_Text, ImGui::GetStyleColorVec4(ImGuiCol_TextDisabled));
				float out;
				if (EditNumber(w.name + ":" + key, (float)v, 0.5f, out, "%.1f")) SetKey(w.name, key, FormatNumber(out));
				if (!own) ImGui::PopStyleColor();
				if (ImGui::IsItemHovered()) g_help = "Pixels added to X / Y while the prompt is this type (" + tn + "). Drag the widget with this type picked to set it.";
				ImGui::SameLine();
				if (own)
				{
					if (ImGui::SmallButton((std::string("reset##") + key).c_str())) SetKey(w.name, key, "");
				}
				else
					ImGui::TextDisabled("from %s", from > 0 ? kPrmTypes[from] : "Default (0)");
			}
		}
	}
	PlaceCombo(w, "Anchor", "Anchor", w.parent.empty() ? "(screen top left)" : "(parent top left)");
	PlaceCombo(w, "Pivot", "Pivot", "(same as anchor)");

	Section("Size");
	if (IniEquals(w.type, "Text"))
		KeyField(w, "Text size", "Size", "12", 0.1f);
	else if (IniEquals(w.type, "CompassStrip"))
	{
		KeyField(w, "Width", "Width", "252");
		KeyField(w, "Height", "Height", "60");
	}
	else if (IniEquals(w.type, "Pips"))
	{
		PairField(w, "PipSize", "Pip width", "Pip height");
		KeyField(w, "Count", "Count", "10", 0.1f);
		KeyField(w, "Gap", "Gap", "8", 0.1f);
	}
	else
		PairField(w, "Size", "Width", "Height");
	if (IniEquals(w.type, "Bar"))
	{
		KeyField(w, "Outline", "Outline", "0", 0.05f);
		KeyField(w, "Frame", "Frame", "0", 0.05f);
		KeyField(w, "Recess", "Recess", "0", 0.05f);
		KeyField(w, "Shadow", "Shadow", "0", 0.05f);
	}
	else if (IniEquals(w.type, "Pips"))
		KeyField(w, "Shadow", "Shadow", "0", 0.05f);
	else if (IniEquals(w.type, "CompassStrip"))
	{
		KeyField(w, "View angle", "Fov", "90", 0.5f);
		{
			std::string wd = g_skin.Get(w.name, "Width");
			std::string mid = FormatNumber(wd.empty() ? 0.0 : atof(wd.c_str()) / 2.0);
			KeyField(w, "Centre X", "CenterX", mid.c_str(), 0.1f);
		}
		if (!g_skin.Get(w.name, "StripTexture").empty())
		{
			KeyField(w, "Strip Y", "StripY", "0", 0.1f);
			std::string ht = g_skin.Get(w.name, "Height");
			KeyField(w, "Strip height", "StripHeight", ht.empty() ? "60" : ht.c_str(), 0.1f);
		}
		KeyField(w, "Line Y", "LineY", "0", 0.1f);
		KeyField(w, "Line width", "LineWidth", "0", 0.05f);
		KeyField(w, "End caps", "CapHeight", "0", 0.05f);
		PairField(w, "TickSize", "Tick width", "Tick height");
		KeyField(w, "Letters Y", "LetterY", "0", 0.1f);
		KeyField(w, "Marker size", "MarkerSize", "32", 0.1f);
		KeyField(w, "Markers Y", "MarkerY", "0", 0.1f);
		{
			std::string ms = g_skin.Get(w.name, "MarkerSize"), my = g_skin.Get(w.name, "MarkerY");
			KeyField(w, "People size", "MarkerPeopleSize", ms.empty() ? "32" : ms.c_str(), 0.1f);
			KeyField(w, "People Y", "MarkerPeopleY", my.empty() ? "0" : my.c_str(), 0.1f);
		}
	}

	if (IniEquals(w.type, "CompassStrip"))
	{
		Section("Strip picture");
		TextureField(w, "Strip", "StripTexture");
		{
			std::string cur = g_skin.Get(w.name, "StripAtlas");
			Label("Strip atlas", "StripAtlas");
			std::string v;
			if (EditString(w.name + ":StripAtlas", cur, ImGui::GetContentRegionAvail().x, v)) SetKey(w.name, "StripAtlas", v);
			HoverHelp("StripAtlas");
		}
		Section("Letters");
		KeyField(w, "Letter size", "LetterSize", "14", 0.1f);
		FontCombo(w, "Letter font", "LetterFont", "(default) 3");
	}
	DrawVisibility(w);
	DrawColours(w);
	if (IniEquals(w.type, "Map"))
	{
		// formulas or numbers of Map.gek, all of them seen after the HUD is built again
		Section("Map");
		KeyField(w, "Radius", "MapRadius", "0");
		KeyField(w, "Picture", "MapPicture", "1", 0.05f);
		KeyField(w, "Zoom", "MapZoom", "11", 0.1f);
		KeyField(w, "Turns with you", "MapTurn", "0", 0.05f);
		KeyField(w, "Lighter (%)", "MapLight", "0");
		KeyField(w, "Places", "MapPlaces", "1", 0.05f);
		KeyField(w, "People", "MapPeople", "2", 0.05f);
		KeyField(w, "Doors", "MapDoors", "1", 0.05f);
		KeyField(w, "Quest targets", "MapQuest", "1", 0.05f);
	}
	if (IniEquals(w.type, "Icon") || IniEquals(w.type, "Map"))
	{
		Section("Texture");
		TextureField(w, "Texture", "Texture");
	}
	else if ((IniEquals(w.type, "Bar") || IniEquals(w.type, "Pips")) && !g_skin.Get(w.name, "OverlayValue").empty())
	{
		Section("Texture");
		TextureField(w, "Overlay texture", "OverlayTexture");
	}

	if (IniEquals(w.type, "Text"))
	{
		Section("Text");
		Label("Text", "Text");
		std::string v;
		if (EditString(w.name + ":Text", g_skin.Get(w.name, "Text"), ImGui::GetContentRegionAvail().x, v))
			SetKey(w.name, "Text", v);
		HoverHelp("Text");
		std::string align = g_skin.Get(w.name, "Align");
		Label("Align", "Align");
		const char *opts[] = {"Left", "Center", "Right"};
		for (int i = 0; i < 3; i++)
		{
			if (i) ImGui::SameLine();
			bool on = IniEquals(align, opts[i]) || (align.empty() && i == 0);
			if (ImGui::RadioButton((std::string(opts[i]) + "##al" + w.name).c_str(), on) && !on) SetKey(w.name, "Align", opts[i]);
			HoverHelp("Align");
		}
		FontCombo(w, "Font", "Font", "(default) 3");
		KeyField(w, "Shadow", "Shadow", "0", 0.1f);
	}

	Section("All keys");
	for (size_t i = 0; i < w.keys.size(); i++)
	{
		const std::string &k = w.keys[i].first;
		Label(k.c_str(), k);
		std::string v;
		if (EditString(w.name + ":all:" + k, g_skin.Get(w.name, k), ImGui::GetContentRegionAvail().x, v))
			SetKey(w.name, k, v);
		HoverHelp(k);
	}
	static char newKey[64], newVal[256];
	ImGui::Spacing();
	ImGui::SetNextItemWidth(140.0f * g_scale);
	ImGui::InputTextWithHint("##newkey", "new key", newKey, sizeof(newKey));
	ImGui::SameLine(150.0f * g_scale);
	ImGui::SetNextItemWidth(ImGui::GetContentRegionAvail().x - 70.0f * g_scale);
	ImGui::InputTextWithHint("##newval", "value", newVal, sizeof(newVal));
	ImGui::SameLine();
	if (ImGui::Button("Add") && newKey[0])
	{
		SetKey(w.name, newKey, newVal);
		newKey[0] = 0;
		newVal[0] = 0;
	}
}

static bool g_focusFind = false;
static bool g_scrollToSel = false;	// the selection changed: unfold to it and scroll the list there
static int g_lastSel = -100;		// the selection the list last saw (a click in the list sets it too: no scroll then)

static bool HasKids(int i)
{
	for (auto &w : g_widgets)
		if (w.parentIndex == i) return true;
	return false;
}

// A prompt widget with no parent: placed from the prompt (TgtPrompt in X / Y) or named Tgt* / Prm*.
static bool IsPromptRootNow(int i)
{
	const WidgetInfo &w = g_widgets[i];
	if (w.parentIndex >= 0) return false;
	std::string n = Lower(w.name);
	if (n.compare(0, 3, "tgt") == 0 || n.compare(0, 3, "prm") == 0) return true;
	std::string x = Lower(g_skin.Get(w.name, "X")), y = Lower(g_skin.Get(w.name, "Y"));
	return x.find("tgtprompt") != std::string::npos || y.find("tgtprompt") != std::string::npos;
}

// IsPromptRootNow per widget, read again every 30 frames. (editor-lag) Once per 30 frames, not on every call in that
// frame: the list asks for every widget, often several times, and each recount was 2 linear skin.ini lookups per
// widget - ~1000 recounts x 630 lookups x thousands of lines, a hitch every half second while the editor was open.
// The recount is now one pass over the lines (the first X / Y of each section, as SkinFile::Get gives it).
static std::vector<char> g_promptRoot;
static unsigned g_promptRootFrame = 0;
static void RecountPromptRoots()
{
	std::map<std::string, std::pair<std::string, std::string>> xy;	// lower case section -> its X, Y (lower case)
	std::set<std::string> hasX, hasY;
	for (const IniLine &l : g_skin.lines)
	{
		if (l.kind != IniLine::kKey || l.key.size() != 1) continue;
		char k = (char)tolower((unsigned char)l.key[0]);
		if (k != 'x' && k != 'y') continue;
		std::string s = Lower(l.section);
		if (k == 'x' ? !hasX.insert(s).second : !hasY.insert(s).second) continue;	// the first one counts
		(k == 'x' ? xy[s].first : xy[s].second) = Lower(l.value);
	}
	g_promptRoot.assign(g_widgets.size(), 0);
	for (int j = 0; j < (int)g_widgets.size(); j++)
	{
		const WidgetInfo &w = g_widgets[j];
		if (w.parentIndex >= 0) continue;
		std::string n = Lower(w.name);
		if (n.compare(0, 3, "tgt") == 0 || n.compare(0, 3, "prm") == 0)
		{
			g_promptRoot[j] = 1;
			continue;
		}
		auto it = xy.find(n);
		if (it != xy.end() && (it->second.first.find("tgtprompt") != std::string::npos || it->second.second.find("tgtprompt") != std::string::npos))
			g_promptRoot[j] = 1;
	}
	g_promptRootFrame = g_frames;
}
static bool IsPromptRoot(int i)
{
	if (g_promptRoot.size() != g_widgets.size() || g_frames - g_promptRootFrame >= 30) RecountPromptRoots();
	return i >= 0 && i < (int)g_promptRoot.size() && g_promptRoot[i];
}

static int PromptRootOf(int i)	// the prompt widget i is (or is inside), -1 = none
{
	int top = i;
	for (int x = i, L = 0; x >= 0 && x < (int)g_widgets.size() && L < 32; L++, x = g_widgets[x].parentIndex) top = x;
	return IsPromptRoot(top) ? top : -1;
}

// Hidden in the list: a widget it is inside is folded, or its prompt group is (pkey, empty = not in one).
static bool HiddenByFold(int i, const std::string &pkey)
{
	if (!pkey.empty() && g_folded.count(pkey)) return true;
	for (int x = g_widgets[i].parentIndex, L = 0; x >= 0 && x < (int)g_widgets.size() && L < 32; L++, x = g_widgets[x].parentIndex)
		if (g_folded.count(Lower(g_widgets[x].name))) return true;
	return false;
}

// Unfolds everything the widget sits in, so a widget picked on the HUD shows in the list.
static void UnfoldTo(int i)
{
	for (int x = g_widgets[i].parentIndex, L = 0; x >= 0 && x < (int)g_widgets.size() && L < 32; L++, x = g_widgets[x].parentIndex)
		SetFolded(Lower(g_widgets[x].name), false);
	if (PromptRootOf(i) >= 0)
	{
		const WidgetInfo &w = g_widgets[i];
		std::string head = w.file == 0 ? "Skin " + g_skinName : "Addon " + (w.file - 1 < (int)g_addonNames.size() ? g_addonNames[w.file - 1] : std::string("?"));
		SetFolded("#prompt|" + Lower(head), false);
	}
}

static bool FoldArrow(bool folded, float w)
{
	ImGui::PushStyleColor(ImGuiCol_Button, ImVec4(0, 0, 0, 0));
	ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(0, 0));
	bool click = ImGui::ArrowButtonEx("##fold", folded ? ImGuiDir_Right : ImGuiDir_Down, ImVec2(w, ImGui::GetFrameHeight() * 0.8f));
	ImGui::PopStyleVar();
	ImGui::PopStyleColor();
	return click;
}
static ImVec2 g_edMin(0, 0), g_edMax(0, 0);	// the editor window on the screen (last frame)

static void DrawEditor()
{
	const float s = g_scale;
	{
		if (g_sel != g_lastSel)
		{
			g_lastSel = g_sel;
			if (g_sel >= 0 && g_sel < (int)g_widgets.size())
			{
				UnfoldTo(g_sel);
				g_scrollToSel = true;
			}
		}
	}
	g_help.clear();
	ImGuiCond first = g_resetWin ? ImGuiCond_Always : ImGuiCond_FirstUseEver;
	g_resetWin = false;
	ImGui::SetNextWindowPos(ImVec2(24 * s, 24 * s), first);
	ImGui::SetNextWindowSize(ImVec2(820 * s, 600 * s), first);
	if (!ImGui::Begin("F.O.R.E.S.K.I.N. editor###HSFEditor", nullptr, ImGuiWindowFlags_NoCollapse))
	{
		ImGui::End();
		return;
	}

	ImGui::TextColored(kAmber, "F.O.R.E.S.K.I.N.");
	ImGui::SameLine();
	ImGui::TextDisabled("skin %s  -  %u widgets", g_skinName.c_str(), (unsigned)g_widgets.size());
	const ImGuiStyle &st = ImGui::GetStyle();
	float bUndo = ImGui::CalcTextSize("Undo").x + st.FramePadding.x * 2;
	float bRedo = ImGui::CalcTextSize("Redo").x + st.FramePadding.x * 2;
	float bRevert = ImGui::CalcTextSize("Revert").x + st.FramePadding.x * 2;
	float bReload = ImGui::CalcTextSize("Re-read").x + st.FramePadding.x * 2;
	float right = bUndo + bRedo + bRevert + bReload + st.ItemSpacing.x * 3;
	ImGui::SameLine(ImGui::GetCursorPosX() + ImGui::GetContentRegionAvail().x - right);
	// options are no part of the skin: their page has "default" at each option instead
	const bool optPage = g_sel == -8;
	const char *optHelp = "Not for options (they are kept in User, not in the skin): use \"default\" beside the option.";
	ImGui::BeginDisabled(g_undo.empty() || optPage);
	if (ImGui::Button("Undo")) Undo();
	ImGui::EndDisabled();
	if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled)) g_help = optPage ? optHelp : "Take back the last change (Ctrl+Z).";
	ImGui::SameLine();
	ImGui::BeginDisabled(g_redo.empty() || optPage);
	if (ImGui::Button("Redo")) Redo();
	ImGui::EndDisabled();
	if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled)) g_help = optPage ? optHelp : "Do again what Undo took back (Ctrl+Y or Ctrl+Shift+Z).";
	ImGui::SameLine();
	ImGui::BeginDisabled(optPage);
	if (ImGui::Button("Revert")) Revert();
	ImGui::EndDisabled();
	if (ImGui::IsItemHovered(ImGuiHoveredFlags_AllowWhenDisabled)) g_help = optPage ? optHelp : "Put the whole skin back to how it was when the editor opened.";
	ImGui::SameLine();
	if (ImGui::Button("Re-read")) g_rereadRequested = true;
	if (ImGui::IsItemHovered()) g_help = "Read skin.ini again and show it on the HUD (after editing the file by hand).";
	ImGui::Checkbox("Show all widgets while editing", &g_showAll);
	if (ImGui::IsItemHovered()) g_help = "Untick to see the HUD as it really is now - with your 'show only when' and 'Hide after' settings working.";
	{
		// which widgets Show all shows
		std::string cur = "everything";
		if (g_scope == 1) cur = "the skin " + g_skinName;
		else if (g_scope >= 2 && g_scope - 2 < (int)g_addonNames.size()) cur = "addon " + g_addonNames[g_scope - 2];
		else if (g_scope < 0) cur = "the selected widget";
		ImGui::SameLine();
		ImGui::SetNextItemWidth(ImGui::GetContentRegionAvail().x);
		if (ImGui::BeginCombo("##scope", (g_scope == 0 ? std::string("show: everything") : "show only " + cur).c_str()))
		{
			if (ImGui::Selectable("everything", g_scope == 0)) g_scope = 0;
			if (ImGui::Selectable(("the skin " + g_skinName).c_str(), g_scope == 1)) g_scope = 1;
			for (int a = 0; a < (int)g_addonNames.size(); a++)
				if (ImGui::Selectable(("addon " + g_addonNames[a]).c_str(), g_scope == a + 2)) g_scope = a + 2;
			if (ImGui::Selectable("the selected widget (with its parents and children)", g_scope < 0)) g_scope = -1;
			ImGui::EndCombo();
		}
		if (ImGui::IsItemHovered()) g_help = "Show one group only while editing - the skin, one addon, or the widget you picked (with its parents and children); everything else is hidden. Widgets with Preview=0 (full-screen layers) stay out of Show all unless picked alone.";
	}
	DrawRebuildNotice();
	ImGui::Separator();

	// three lines for the help; one that is longer comes as a tooltip too (a footer that grows would move the page
	// under the mouse)
	float footer = ImGui::GetTextLineHeight() * 3 + st.ItemSpacing.y;
	ImGui::BeginChild("nav", ImVec2(230 * s, -footer), ImGuiChildFlags_Borders);
	if (g_playerModeRead < 0)
	{
		g_playerMode = ReadIniValue(HsfIniPath(), "General", "EditorPlayer") == "1";
		g_playerModeRead = 1;
		if (g_playerMode) g_sel = -8;
	}
	{
		bool pm = g_playerMode;
		if (ImGui::Checkbox("Options only", &pm))
		{
			g_playerMode = pm;
			SetHsfIni("EditorPlayer", pm ? "1" : "0");
			if (pm) g_sel = -8;
		}
		if (ImGui::IsItemHovered()) g_help = "Player mode: only the skin's options - no widget list, nothing on the HUD can be dragged. Untick for the full editor.";
	}
	if (ImGui::Selectable("Options", g_sel == -8)) g_sel = -8;
	if (ImGui::IsItemHovered()) g_help = "The skin's and the addons' own options (like a mod menu).";
	if (g_playerMode)
	{
		if (g_sel != -8) g_sel = -8;
	}
	else
	{
	if (ImGui::Selectable("Settings", g_sel == -2)) g_sel = -2;
	if (ImGui::Selectable("Palette", g_sel == -3)) g_sel = -3;
	if (g_overlay)
	{
		// another mod's HUD file is active: FORESKIN draws the addons only
		ImGui::TextDisabled("Overlay mode");
		if (ImGui::IsItemHovered()) g_help = "Another mod's HUD file is active (or the game's own): it draws the HUD, FORESKIN adds the addons on top. Skins and the Stock HUD page need FORESKIN's own HUD file to win.";
		if (g_sel == -5 || g_sel == -6 || g_sel == -4 || g_sel == -7) g_sel = -2;
	}
	else
	{
		if (ImGui::Selectable("Stock HUD", g_sel == -5)) g_sel = -5;
		if (ImGui::Selectable("Prompt", g_sel == -7)) g_sel = -7;
		if (ImGui::IsItemHovered()) g_help = "The widgets under the game's prompt: where they hang, the stack, the prompt types.";
		if (ImGui::Selectable("Other mods' HUD", g_sel == -6)) g_sel = -6;
		if (ImGui::Selectable("Skins", g_sel == -4))
		{
			g_sel = -4;
			g_skinListDirty = true;
		}
	}
	ImGui::Spacing();
	ImGui::TextDisabled("Widgets");
	// find: a widget whose name has the text (any case) shows, with the widgets it is inside
	if (g_focusFind)
	{
		ImGui::SetKeyboardFocusHere();
		g_focusFind = false;
	}
	ImGui::SetNextItemWidth(-1);
	ImGui::InputTextWithHint("##find", "find (Ctrl+F)", g_find, sizeof(g_find));
	if (ImGui::IsItemHovered()) g_help = "Type part of a name: only the widgets that match are listed, with the widgets they are inside.";
	ImGui::Separator();
	std::string find = Lower(TrimStr(g_find));
	std::vector<char> shown(g_widgets.size(), find.empty() ? 1 : 0), hit(g_widgets.size(), 0);
	if (!find.empty())
		for (int i = 0; i < (int)g_widgets.size(); i++)
		{
			if (Lower(g_widgets[i].name).find(find) == std::string::npos) continue;
			hit[i] = 1;
			for (int x = i, L = 0; x >= 0 && x < (int)g_widgets.size() && L < 32; L++, x = g_widgets[x].parentIndex) shown[x] = 1;
		}
	int files = 1 + (int)g_addonNames.size();
	for (int f = 0; f < files; f++)
	{
		// one folding group per file: the skin, then each addon (saved in its own addon.ini)
		int count = 0, match = 0;
		for (int i = 0; i < (int)g_widgets.size(); i++)
			if (g_widgets[i].file == f && !g_widgets[i].type.empty())
			{
				count++;
				if (find.empty() || hit[i]) match++;
			}
		if (count == 0) continue;
		if (!find.empty() && match == 0) continue;
		std::string head = f == 0 ? "Skin " + g_skinName : "Addon " + (f - 1 < (int)g_addonNames.size() ? g_addonNames[f - 1] : std::string("?"));
		char buf[160];
		snprintf(buf, sizeof(buf), "%s  (%d)###grp%d", head.c_str(), find.empty() ? count : match, f);
		if (!find.empty()) ImGui::SetNextItemOpen(true);
		bool open = ImGui::CollapsingHeader(buf, f == 0 ? ImGuiTreeNodeFlags_DefaultOpen : 0);
		if (ImGui::IsItemHovered()) g_help = f == 0 ? "The skin's widgets (saved in its skin.ini)." : "Widgets of an addon: they show with every skin, and what you change is saved in the addon's own addon.ini (Data\\Config\\FORESKIN\\Addons).";
		if (!open) continue;
		// rows: a widget with others inside it folds them (arrow); the prompt widgets (placed from the prompt,
		// TgtPrompt in X / Y, or named Tgt* / Prm*, with no parent) sit together under one "Prompt" row that folds too.
		// While the find field has text every match is shown, folded or not.
		std::string pkey = "#prompt|" + Lower(head);
		int nPrompt = 0;
		for (int i = 0; i < (int)g_widgets.size(); i++)
			if (g_widgets[i].file == f && !g_widgets[i].type.empty() && IsPromptRoot(i)) nPrompt++;
		std::vector<std::pair<int, int>> rows;	// widget index (-1 = the Prompt row), extra indent
		bool promptDone = false;
		for (int i = 0; i < (int)g_widgets.size(); i++)
		{
			const WidgetInfo &w = g_widgets[i];
			if (w.file != f || w.type.empty()) continue;
			int root = PromptRootOf(i);
			if (root >= 0 && nPrompt > 1)
			{
				if (promptDone) continue;
				promptDone = true;
				rows.push_back({-1, 0});
				for (int j = 0; j < (int)g_widgets.size(); j++)
					if (g_widgets[j].file == f && !g_widgets[j].type.empty() && PromptRootOf(j) >= 0) rows.push_back({j, 1});
				continue;
			}
			rows.push_back({i, 0});
		}
		float arrowW = ImGui::GetFrameHeight() * 0.8f;
		for (auto &r : rows)
		{
			if (r.first < 0)
			{
				// the Prompt row
				bool folded = g_folded.count(pkey) > 0;
				int vis = 0;
				for (int j = 0; j < (int)g_widgets.size(); j++)
					if (g_widgets[j].file == f && PromptRootOf(j) >= 0 && shown[j]) vis++;
				if (!find.empty() && vis == 0) continue;
				ImGui::PushID(pkey.c_str());
				if (FoldArrow(folded && find.empty(), arrowW)) SetFolded(pkey, !folded);
				if (ImGui::IsItemHovered()) g_help = "Fold or unfold the prompt widgets (the rows under the thing you look at).";
				ImGui::SameLine();
				ImGui::TextColored(kAmber, "Prompt  (%d)", nPrompt);
				if (ImGui::IsItemClicked()) SetFolded(pkey, !folded);
				if (ImGui::IsItemHovered()) g_help = "The prompt widgets (placed from the prompt, TgtPrompt in X / Y). Click to fold or unfold them.";
				ImGui::PopID();
				continue;
			}
			int i = r.first;
			const WidgetInfo &w = g_widgets[i];
			if (!shown[i]) continue;
			if (find.empty() && HiddenByFold(i, r.second ? pkey : std::string())) continue;
			ImGui::PushID(i);
			int depth = w.depth + r.second;
			if (depth > 0) ImGui::Indent(depth * 14.0f * s);
			if (HasKids(i))
			{
				std::string key = Lower(w.name);
				bool folded = g_folded.count(key) > 0;
				if (FoldArrow(folded && find.empty(), arrowW)) SetFolded(key, !folded);
				if (ImGui::IsItemHovered()) g_help = folded ? "Show the widgets inside this one." : "Hide the widgets inside this one in this list (only the list: nothing changes on the HUD).";
			}
			else
				ImGui::Dummy(ImVec2(arrowW, ImGui::GetFrameHeight() * 0.5f));
			ImGui::SameLine();
			bool en = w.enabled;
			ImGui::PushStyleVar(ImGuiStyleVar_FramePadding, ImVec2(1.0f * s, 1.0f * s));
			if (ImGui::Checkbox("##en", &en)) SetKey(w.name, "Enabled", en ? "1" : "0");
			ImGui::PopStyleVar();
			if (ImGui::IsItemHovered()) g_help = en ? "Untick to switch this widget off (it and everything inside it)." : "Tick to switch this widget back on.";
			ImGui::SameLine();
			std::string label = w.name;
			if (!w.enabled) ImGui::PushStyleColor(ImGuiCol_Text, st.Colors[ImGuiCol_TextDisabled]);
			if (ImGui::Selectable(label.c_str(), g_sel == i)) g_sel = g_lastSel = i;
			if (!w.enabled) ImGui::PopStyleColor();
			if (g_sel == i && (ImGui::IsWindowAppearing() || g_scrollToSel))
			{
				ImGui::SetScrollHereY();
				g_scrollToSel = false;
			}
			if (depth > 0) ImGui::Unindent(depth * 14.0f * s);
			ImGui::PopID();
		}
	}
	}	// not player mode
	g_scrollToSel = false;	// done (or the row is in a closed file group: no jump later)
	ImGui::EndChild();
	ImGui::SameLine();

	ImGui::BeginChild("page", ImVec2(0, -footer), ImGuiChildFlags_Borders);
	if (g_sel != -8) FlushOptColor(true);	// a colour option still being saved when the page changed
	if (!g_skinError.empty())
		ImGui::TextColored(ImVec4(0.9f, 0.4f, 0.35f, 1.0f), "%s", g_skinError.c_str());
	else if (g_sel == -2)
		DrawSettings();
	else if (g_sel == -3)
		DrawPalette();
	else if (g_sel == -4)
		DrawSkins();
	else if (g_sel == -5)
		DrawStock();
	else if (g_sel == -6)
		DrawForeign();
	else if (g_sel == -7)
		DrawPromptPage();
	else if (g_sel == -8)
		DrawOptions();
	else if (g_sel < 0 || g_sel >= (int)g_widgets.size())
		ImGui::TextDisabled("Pick a widget on the left, or click one on the HUD.");
	else
		DrawPage(g_widgets[g_sel]);
	ImGui::EndChild();

	if (!g_pickId.empty() && !g_pickSeen) FinishPick();	// the page changed while a picker was open
	g_pickSeen = false;
	ImGui::PushTextWrapPos(0);
	if (!g_help.empty())
	{
		float wide = ImGui::GetContentRegionAvail().x;
		ImGui::TextDisabled("%s", g_help.c_str());
		if (ImGui::CalcTextSize(g_help.c_str(), nullptr, false, wide).y > ImGui::GetTextLineHeight() * 3.5f && ImGui::BeginTooltip())
		{
			ImGui::PushTextWrapPos(wide * 0.6f);
			ImGui::TextUnformatted(g_help.c_str());
			ImGui::PopTextWrapPos();
			ImGui::EndTooltip();
		}
	}
	else if (!g_status.empty())
		ImGui::TextColored(kAmber, "%s", g_status.c_str());
	else
		ImGui::TextDisabled("Changes are saved and shown at once  -  drag widgets on the HUD too  -  F11 or Esc closes");
	ImGui::PopTextWrapPos();
	g_edMin = ImGui::GetWindowPos();
	g_edMax = ImVec2(g_edMin.x + ImGui::GetWindowWidth(), g_edMin.y + ImGui::GetWindowHeight());
	ImGui::End();
}

// ---------------------------------------------------------------- keyboard shortcuts
// Ctrl+Z undo, Ctrl+Y / Ctrl+Shift+Z redo, Ctrl+F the find field, arrow keys move the selected widget (Shift = 10).
// Never while a text field (or any other control) is in use.
static void HandleShortcuts()
{
	ImGuiIO &io = ImGui::GetIO();
	if (io.WantTextInput || ImGui::IsAnyItemActive() || g_grpDrag >= 0) return;
	bool ctrl = io.KeyCtrl, shift = io.KeyShift;
	if (ctrl && g_sel == -8 && (ImGui::IsKeyPressed(ImGuiKey_Z, false) || ImGui::IsKeyPressed(ImGuiKey_Y, false)))
	{
		g_status = "Undo does not cover options - use \"default\" beside the option";
		return;
	}
	if (ctrl && ImGui::IsKeyPressed(ImGuiKey_Z, true))
	{
		if (shift) Redo();
		else Undo();
		return;
	}
	if (ctrl && ImGui::IsKeyPressed(ImGuiKey_Y, true))
	{
		Redo();
		return;
	}
	if (ctrl && ImGui::IsKeyPressed(ImGuiKey_F, false))
	{
		g_focusFind = true;
		return;
	}
	if (ctrl || io.KeyAlt || ImGui::IsMouseDown(0) || g_pickOpen) return;
	if (g_sel < 0 || g_sel >= (int)g_widgets.size()) return;
	double step = shift ? 10 : 1, dx = 0, dy = 0;
	if (ImGui::IsKeyPressed(ImGuiKey_LeftArrow, true)) dx -= step;
	if (ImGui::IsKeyPressed(ImGuiKey_RightArrow, true)) dx += step;
	if (ImGui::IsKeyPressed(ImGuiKey_UpArrow, true)) dy -= step;
	if (ImGui::IsKeyPressed(ImGuiKey_DownArrow, true)) dy += step;
	if (dx != 0 || dy != 0) MoveWidget(g_sel, dx, dy, true);
}

// ---------------------------------------------------------------- group boxes (widgets that hold others)
// Every widget with others inside it (Parent=) gets a box around all of them and a name tag at its top left. The
// box is only drawn: clicks inside it still reach the HUD (EditTick picks the widget under the cursor). The tag is
// a small ImGui window: click = select the parent, drag = move the parent (X / Y in its file) with everything inside,
// snapping like a HUD drag (screen and other widgets' edges / centres, else the grid; Ctrl = free). While it is
// dragged the new X / Y are pushed live from a copy of the lines; on release the move is one undo step and saved.
struct TileRect
{
	float x = 0, y = 0, w = 0, h = 0;	// HUD units (960 = screen height)
	bool ok = false;
};
static std::vector<TileRect> g_tileBox;	// per widget, as on the HUD now
static std::vector<TileRect> g_grpBox;	// per widget: its own box and everything inside it (only for parents)
static unsigned g_grpFrame = 0;
static std::vector<IniLine> g_grpBase;	// the lines when the tag drag started
static TileRect g_grpStart;
static double g_grpFx = 0, g_grpFy = 0;		// the move so far, in the parent's file pixels (after snap / grid)
static double g_grpPushedX = 0, g_grpPushedY = 0;
static bool g_grpLive = false;
static double g_grpSnap = 0, g_grpGrid = 0;
static float g_grpGuideX = -1, g_grpGuideY = -1;	// snap lines (HUD units), -1 = none

static TileRect TileBox(int i)
{
	TileRect r;
	std::string p = TilePath(g_widgets[i].name);
	double x = ReadUi(p + "/x", -999);
	if (x <= -900 || ReadUi(p + "/visible", 0) <= 0) return r;
	double y = ReadUi(p + "/y", 0), w = ReadUi(p + "/width", 0), h = ReadUi(p + "/height", 0);
	if (w < 0.01)
	{
		if (!IniEquals(g_widgets[i].type, "Text")) return r;	// a box with no size of its own: only what is inside counts
		// a text: its size is on T, x is its left / centre / right end by _j (as EditTick.gek reads it)
		w = ReadUi(p + "/T/width", 0);
		h = ReadUi(p + "/T/height", 0);
		double j = ReadUi(p + "/_j", 0);
		if (w < 16) w = 16;
		if (h < 10) h = 10;
		if (j == 4) x -= w;
		else if (j == 2) x -= w / 2;
	}
	if (w < 1 || h < 1) return r;
	r.x = (float)x;
	r.y = (float)y;
	r.w = (float)w;
	r.h = (float)h;
	r.ok = true;
	return r;
}

static void Unite(TileRect &a, const TileRect &b)
{
	if (!b.ok) return;
	if (!a.ok)
	{
		a = b;
		return;
	}
	float l = std::min(a.x, b.x), t = std::min(a.y, b.y), r = std::max(a.x + a.w, b.x + b.w), btm = std::max(a.y + a.h, b.y + b.h);
	a.x = l;
	a.y = t;
	a.w = r - l;
	a.h = btm - t;
}

static bool IsInside(int j, int i)	// j is i or inside i
{
	for (int x = j, L = 0; x >= 0 && x < (int)g_widgets.size() && L < 32; L++, x = g_widgets[x].parentIndex)
		if (x == i) return true;
	return false;
}

static void ReadGroupBoxes()
{
	size_t n = g_widgets.size();
	g_tileBox.assign(n, TileRect());
	g_grpBox.assign(n, TileRect());
	for (size_t i = 0; i < n; i++) g_tileBox[i] = TileBox((int)i);
	for (size_t j = 0; j < n; j++)
	{
		if (!g_tileBox[j].ok) continue;
		for (int x = (int)j, L = 0; x >= 0 && x < (int)n && L < 32; L++, x = g_widgets[x].parentIndex) Unite(g_grpBox[x], g_tileBox[j]);
	}
}

// The move in the parent's file pixels for a drag of (hx, hy) HUD units: snapped to the screen / other widgets,
// else (plain-number X / Y) to the grid.
static void GroupMove(int i, double hx, double hy, bool free, float W, float H)
{
	double sc = ScaleOf(g_widgets[i].name);
	if (sc <= 0) sc = 1;
	g_grpGuideX = g_grpGuideY = -1;
	bool snapX = false, snapY = false;
	if (!free && g_grpSnap > 0 && H > 0)
	{
		double lim = g_grpSnap * 960.0 / H, bx = lim, by = lim;	// Snap is in screen pixels
		double sw = W * 960.0 / H;
		const TileRect &s = g_grpStart;
		double ex[3] = {s.x + hx, s.x + hx + s.w / 2, s.x + hx + s.w}, ey[3] = {s.y + hy, s.y + hy + s.h / 2, s.y + hy + s.h};
		double ddx = 0, ddy = 0;
		auto tryX = [&](double c) {
			for (double e : ex)
				if (fabs(c - e) < bx) { bx = fabs(c - e); ddx = c - e; g_grpGuideX = (float)c; snapX = true; }
		};
		auto tryY = [&](double c) {
			for (double e : ey)
				if (fabs(c - e) < by) { by = fabs(c - e); ddy = c - e; g_grpGuideY = (float)c; snapY = true; }
		};
		tryX(0); tryX(sw / 2); tryX(sw);
		tryY(0); tryY(480); tryY(960);
		for (int j = 0; j < (int)g_tileBox.size(); j++)
		{
			const TileRect &o = g_tileBox[j];
			if (!o.ok || IsInside(j, i)) continue;
			tryX(o.x); tryX(o.x + o.w / 2); tryX(o.x + o.w);
			tryY(o.y); tryY(o.y + o.h / 2); tryY(o.y + o.h);
		}
		hx += ddx;
		hy += ddy;
	}
	g_grpFx = hx / sc;
	g_grpFy = hy / sc;
	if (!free && g_grpGrid > 0 && !(g_prmType > 0 && IsTypedWidget(g_widgets[i].name)))
	{
		std::string xs, ys;
		for (const IniLine &l : g_grpBase)
			if (l.kind == IniLine::kKey && IniEquals(l.section, g_widgets[i].name))
			{
				if (IniEquals(l.key, "X") && xs.empty()) xs = l.value;
				if (IniEquals(l.key, "Y") && ys.empty()) ys = l.value;
			}
		if (xs.empty()) xs = "0";
		if (ys.empty()) ys = "0";
		if (!snapX && IsPlainNumber(xs) && g_grpFx != 0)
		{
			double x0 = atof(xs.c_str());
			g_grpFx = floor((x0 + g_grpFx) / g_grpGrid + 0.5) * g_grpGrid - x0;
		}
		if (!snapY && IsPlainNumber(ys) && g_grpFy != 0)
		{
			double y0 = atof(ys.c_str());
			g_grpFy = floor((y0 + g_grpFy) / g_grpGrid + 0.5) * g_grpGrid - y0;
		}
	}
}

static void EndGroupDrag(bool keep)
{
	int i = g_grpDrag;
	g_grpDrag = -1;
	g_grpGuideX = g_grpGuideY = -1;
	if (i < 0 || i >= (int)g_widgets.size()) return;
	g_skin.lines = g_grpBase;
	double fx = floor(g_grpFx * 100.0 + 0.5) / 100.0, fy = floor(g_grpFy * 100.0 + 0.5) / 100.0;
	if (keep && (fx != 0 || fy != 0))
	{
		if (!MoveWidget(i, fx, fy)) g_applyWidgets.insert(i);
	}
	else
	{
		if (g_grpLive) g_applyWidgets.insert(i);	// back to where it was
		if (keep) g_sel = i;
	}
	g_grpLive = false;
}

static void DrawGroupBoxes(float W, float H)
{
	if (g_groupBoxes < 0) g_groupBoxes = ReadIniValue(HsfIniPath(), "General", "GroupBoxes") == "0" ? 0 : 1;
	if (!g_groupBoxes || g_widgets.empty() || !g_skinError.empty())
	{
		if (g_grpDrag >= 0) EndGroupDrag(false);
		return;
	}
	if (g_grpDrag < 0 && ((g_grpFrame++ % 4) == 0 || g_grpBox.size() != g_widgets.size())) ReadGroupBoxes();
	if (g_grpBox.size() != g_widgets.size()) return;
	float k = H / 960.0f, s = g_scale;
	ImDrawList *bl = ImGui::GetBackgroundDrawList();
	ImGuiIO &io = ImGui::GetIO();
	std::vector<ImVec4> tags;	// tag rects placed so far (screen pixels)
	bool dragSeen = false;
	for (int i = 0; i < (int)g_widgets.size(); i++)
	{
		bool kids = false;
		for (int j = 0; j < (int)g_widgets.size() && !kids; j++)	// any order: the list follows the HUD slots
			if (g_widgets[j].parentIndex == i) kids = true;
		if (!kids || !g_widgets[i].enabled) continue;
		bool dragging = g_grpDrag == i;
		TileRect r = dragging ? g_grpStart : g_grpBox[i];
		if (!r.ok) continue;
		double sc = ScaleOf(g_widgets[i].name);
		if (sc <= 0) sc = 1;
		float ox = dragging ? (float)(g_grpFx * sc) : 0, oy = dragging ? (float)(g_grpFy * sc) : 0;
		ImVec2 a((r.x + ox) * k, (r.y + oy) * k), b((r.x + ox + r.w) * k, (r.y + oy + r.h) * k);
		bool sel = g_sel >= 0 && IsInside(g_sel, i);
		ImU32 col = dragging || g_sel == i ? IM_COL32(220, 165, 64, 230) : sel ? IM_COL32(220, 165, 64, 140) : IM_COL32(150, 200, 255, 110);
		bl->AddRect(a, b, col, 2.0f * s, 0, (g_sel == i || dragging ? 2.0f : 1.0f) * s);

		std::string label = g_widgets[i].name;
		ImVec2 ts = ImGui::CalcTextSize(label.c_str());
		float pw = 5 * s, ph = 1 * s, tw = ts.x + pw * 2, th = ts.y + ph * 2;
		ImVec2 t(a.x, a.y - th);
		if (t.y < 0) t.y = a.y;
		for (bool moved = true; moved;)
		{
			moved = false;
			for (auto &o : tags)
				if (t.x < o.z && t.x + tw > o.x && t.y < o.w && t.y + th > o.y)
				{
					t.x = o.z + 3 * s;
					moved = true;
				}
		}
		tags.push_back(ImVec4(t.x, t.y, t.x + tw, t.y + th));
		ImU32 fill = dragging || g_sel == i ? IM_COL32(220, 165, 64, 235) : IM_COL32(40, 60, 80, 215);
		ImU32 txt = dragging || g_sel == i ? IM_COL32(20, 20, 20, 255) : IM_COL32(200, 225, 255, 255);
		bl->AddRectFilled(t, ImVec2(t.x + tw, t.y + th), fill, 3.0f * s);
		bl->AddText(ImVec2(t.x + pw, t.y + ph), txt, label.c_str());

		// the tag takes the mouse, unless the editor window lies over it (that window would be under the tag's)
		bool underEditor = t.x < g_edMax.x && t.x + tw > g_edMin.x && t.y < g_edMax.y && t.y + th > g_edMin.y;
		if (underEditor && !dragging) continue;
		ImGui::SetNextWindowPos(t, ImGuiCond_Always);
		ImGui::SetNextWindowSize(ImVec2(tw, th), ImGuiCond_Always);
		ImGui::PushStyleVar(ImGuiStyleVar_WindowPadding, ImVec2(0, 0));
		ImGui::PushStyleVar(ImGuiStyleVar_WindowMinSize, ImVec2(4, 4));
		ImGui::PushStyleVar(ImGuiStyleVar_WindowBorderSize, 0.0f);
		ImGuiWindowFlags fl = ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_NoBackground | ImGuiWindowFlags_NoSavedSettings |
			ImGuiWindowFlags_NoFocusOnAppearing | ImGuiWindowFlags_NoNav | ImGuiWindowFlags_NoMove | ImGuiWindowFlags_NoBringToFrontOnFocus;
		if (ImGui::Begin(("##HSFGrp" + std::to_string(i)).c_str(), nullptr, fl))
		{
			ImGui::InvisibleButton("##tag", ImVec2(tw, th));
			if (ImGui::IsItemActivated() && g_grpDrag < 0)
			{
				g_grpDrag = i;
				g_grpBase = g_skin.lines;
				g_grpStart = g_grpBox[i];
				g_grpFx = g_grpFy = g_grpPushedX = g_grpPushedY = 0;
				g_grpLive = false;
				g_grpSnap = atof(ReadIniValue(HsfIniPath(), "General", "Snap").c_str());
				g_grpGrid = atof(ReadIniValue(HsfIniPath(), "General", "Grid").c_str());
				g_mergeSel = -1;
			}
			if (ImGui::IsItemActive() && g_grpDrag == i)
			{
				dragSeen = true;
				ImVec2 d = ImGui::GetMouseDragDelta(0, 0.0f);
				GroupMove(i, d.x / k, d.y / k, io.KeyCtrl, W, H);
				// push the new place live (every other frame at most), from the lines as they were
				if ((g_grpFx != g_grpPushedX || g_grpFy != g_grpPushedY) && (g_frames & 1) == 0)
				{
					g_skin.lines = g_grpBase;
					std::string what;
					if (SetMoveKeys(i, g_grpFx, g_grpFy, what)) g_grpLive = true;
					else g_skin.lines = g_grpBase;
					g_applyWidgets.insert(i);
					g_grpPushedX = g_grpFx;
					g_grpPushedY = g_grpFy;
				}
			}
			if (ImGui::IsItemDeactivated() && g_grpDrag == i)
			{
				dragSeen = true;
				EndGroupDrag(true);
			}
			if (ImGui::IsItemHovered() && g_grpDrag < 0)
			{
				std::string x = g_skin.Get(g_widgets[i].name, "X"), y = g_skin.Get(g_widgets[i].name, "Y");
				ImGui::SetTooltip("[%s]  X %s, Y %s\nDrag to move it with everything inside (Ctrl = no snapping).\nClick to select it.",
					g_widgets[i].name.c_str(), x.empty() ? "0" : x.c_str(), y.empty() ? "0" : y.c_str());
			}
		}
		ImGui::End();
		ImGui::PopStyleVar(3);
	}
	if (!dragSeen && g_grpDrag >= 0) EndGroupDrag(false);	// the widget went away mid-drag
	if (g_grpDrag >= 0)
	{
		ImDrawList *dl = ImGui::GetForegroundDrawList();
		ImU32 gc = IM_COL32(120, 210, 255, 200);
		if (g_grpGuideX >= 0) dl->AddLine(ImVec2(g_grpGuideX * k, 0), ImVec2(g_grpGuideX * k, H), gc, 1.5f * s);
		if (g_grpGuideY >= 0) dl->AddLine(ImVec2(0, g_grpGuideY * k), ImVec2(W, g_grpGuideY * k), gc, 1.5f * s);
	}
}

static void OnPresent(int loadingScreen)
{
	if (loadingScreen) return;
	if (g_editing && g_paused)
	{
		g_wantCapture = false;
		g_wantText = false;
		return;
	}
	if (!g_editing)
	{
		if (g_devObjs)
		{
			ImGui_ImplDX9_InvalidateDeviceObjects();
			g_devObjs = false;
		}
		g_wantCapture = false;
		g_wantText = false;
		return;
	}
	IDirect3DDevice9 *dev = GameDevice();
	if (!dev) return;

	IDirect3DSurface9 *bb = nullptr;
	if (FAILED(dev->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &bb)) || !bb) return;
	D3DSURFACE_DESC desc;
	bb->GetDesc(&desc);
	if (!g_imgui) InitImGui(dev, (float)desc.Height);

	ImGuiIO &io = ImGui::GetIO();
	io.DisplaySize = ImVec2((float)desc.Width, (float)desc.Height);
	LARGE_INTEGER now;
	QueryPerformanceCounter(&now);
	float dt = (float)(now.QuadPart - g_last.QuadPart) / (float)g_freq.QuadPart;
	g_last = now;
	io.DeltaTime = (dt > 0.0f && dt < 1.0f) ? dt : 1.0f / 60.0f;

	float cx = -1, cy = -1;
	if (uint8_t *im = InterfaceMgr())
	{
		cx = *(float *)(im + 0x38);
		cy = *(float *)(im + 0x40);
		io.AddMousePosEvent(cx, cy);
	}
	bool lmb = (GetAsyncKeyState(VK_LBUTTON) & 0x8000) != 0;
	bool rmb = (GetAsyncKeyState(VK_RBUTTON) & 0x8000) != 0;
	io.AddMouseButtonEvent(0, lmb);
	io.AddMouseButtonEvent(1, rmb);
	if (LONG z = InterlockedExchange(&g_wheel, 0)) io.AddMouseWheelEvent(0, z / 120.0f);
	PollKeyboard(io);

	if (g_rescale)
	{
		// EditorScale changed on the Settings page: new font atlas (the DX9 texture is made again by NewFrame)
		g_rescale = false;
		BuildFontAndStyle();
		ImGui_ImplDX9_InvalidateDeviceObjects();
		Log("editor size x%.2f -> scale %.2f", g_uiMul, g_scale);
	}
	ImGui_ImplDX9_NewFrame();
	g_devObjs = true;
	ImGui::NewFrame();
	if (!g_playerMode) HandleShortcuts();
	DrawEditor();
	if (!g_playerMode) DrawGroupBoxes((float)desc.Width, (float)desc.Height);
	if (g_editing && g_showAll && !g_playerMode) DrawPromptBox((float)desc.Width, (float)desc.Height);
	if (g_editing && !g_playerMode && (g_showAll || g_sel == -6)) DrawForeignBoxes((float)desc.Width, (float)desc.Height, g_sel == -6);
	{
		// snap guides from EditTick (HUD units, 960 = screen height; below -99998 = none)
		static void *exGx = nullptr, *exGy = nullptr;
		if (!exGx) exGx = CachedExpr("GetUIFloat \"HUDMainMenu/HSF_Root/HSF_Skin/HSFEd/_sgx\"");
		if (!exGy) exGy = CachedExpr("GetUIFloat \"HUDMainMenu/HSF_Root/HSF_Skin/HSFEd/_sgy\"");
		double gx = ReadNumber(exGx, -99999), gy = ReadNumber(exGy, -99999);
		float k = (float)desc.Height / 960.0f;
		ImDrawList *dl = ImGui::GetForegroundDrawList();
		ImU32 col = IM_COL32(120, 210, 255, 200);
		// guide lines ([General] Guides = how many parts each side is cut into), under the editor window
		if (g_guides < 0)
		{
			std::string gs = ReadIniValue(HsfIniPath(), "General", "Guides");
			g_guides = gs.empty() ? 2 : atoi(gs.c_str());
		}
		if (g_guides >= 2)
		{
			ImDrawList *bl = ImGui::GetBackgroundDrawList();
			float W = (float)desc.Width, H = (float)desc.Height;
			for (int i = 1; i < g_guides; i++)
			{
				bool mid = i * 2 == g_guides;
				ImU32 gc = mid ? IM_COL32(255, 255, 255, 110) : IM_COL32(255, 255, 255, 45);
				float th = (mid ? 1.5f : 1.0f) * g_scale;
				float x = (float)(int)(W * i / g_guides) + 0.5f, y = (float)(int)(H * i / g_guides) + 0.5f;
				bl->AddLine(ImVec2(x, 0), ImVec2(x, H), gc, th);
				bl->AddLine(ImVec2(0, y), ImVec2(W, y), gc, th);
			}
		}
		if (gx > -99998) dl->AddLine(ImVec2((float)gx * k, 0), ImVec2((float)gx * k, (float)desc.Height), col, 1.5f * g_scale);
		if (gy > -99998) dl->AddLine(ImVec2(0, (float)gy * k), ImVec2((float)desc.Width, (float)gy * k), col, 1.5f * g_scale);
	}
	ImGui::EndFrame();
	ImGui::Render();

	IDirect3DSurface9 *oldRT = nullptr;
	dev->GetRenderTarget(0, &oldRT);
	dev->SetRenderTarget(0, bb);
	HRESULT hr = dev->BeginScene();
	ImGui_ImplDX9_RenderDrawData(ImGui::GetDrawData());
	if (SUCCEEDED(hr)) dev->EndScene();
	if (oldRT)
	{
		dev->SetRenderTarget(0, oldRT);
		oldRT->Release();
	}
	bb->Release();

	g_wantCapture = io.WantCaptureMouse;
	g_wantText = io.WantTextInput;
	if ((g_frames++ % 600) == 0)
		Log("frame %u: cursor %.0f,%.0f lmb %d over editor %d typing %d, chars %u key changes %u", g_frames, cx, cy,
			lmb ? 1 : 0, g_wantCapture ? 1 : 0, g_wantText ? 1 : 0, g_chars, g_keys);
}

// ---------------------------------------------------------------- slot event
static NVSEEventManagerInterface *g_events = nullptr;

static void RegisterSlotEvent(NVSEInterface *nvse)
{
	if (nvse->runtimeVersion != kRuntime_1_4_0_525)
	{
		Log("slots: game %08X is not 1.4.0.525 - FORESKIN:MakeSlots not registered, the scripts make 512 slots", nvse->runtimeVersion);
		return;
	}
	g_events = (NVSEEventManagerInterface *)nvse->QueryInterface(kInterface_EventManager);
	if (!g_events || !g_events->RegisterEvent || !g_events->SetNativeEventHandler)
	{
		Log("slots: no xNVSE event interface - FORESKIN:MakeSlots not registered, the scripts make 512 slots");
		return;
	}
	bool a = g_events->RegisterEvent("FORESKIN:MakeSlots", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool b = a && g_events->SetNativeEventHandler("FORESKIN:MakeSlots", MakeSlotsEvent);
	g_slotsGame = a && b;
	Log("slots: event FORESKIN:MakeSlots register %d, handler %d", a ? 1 : 0, b ? 1 : 0);
	bool c = g_events->RegisterEvent("FORESKIN:BarterDiscount", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool d = c && g_events->SetNativeEventHandler("FORESKIN:BarterDiscount", BarterDiscountEvent);
	Log("bank: event FORESKIN:BarterDiscount register %d, handler %d", c ? 1 : 0, d ? 1 : 0);
	bool e = g_events->RegisterEvent("FORESKIN:BuyPerk", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool f = e && g_events->SetNativeEventHandler("FORESKIN:BuyPerk", BuyPerkEvent);
	Log("bank: event FORESKIN:BuyPerk register %d, handler %d", e ? 1 : 0, f ? 1 : 0);
	bool g = g_events->RegisterEvent("FORESKIN:BankIspPort", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool h = g && g_events->SetNativeEventHandler("FORESKIN:BankIspPort", BankIspPortEvent);
	Log("bank: event FORESKIN:BankIspPort register %d, handler %d", g ? 1 : 0, h ? 1 : 0);
	bool i = g_events->RegisterEvent("FORESKIN:BankIspPortOff", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool j = i && g_events->SetNativeEventHandler("FORESKIN:BankIspPortOff", BankIspPortOffEvent);
	Log("bank: event FORESKIN:BankIspPortOff register %d, handler %d", i ? 1 : 0, j ? 1 : 0);
	bool k = g_events->RegisterEvent("FORESKIN:IspPort", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool l = k && g_events->SetNativeEventHandler("FORESKIN:IspPort", BankIspPortEvent);
	bool m = g_events->RegisterEvent("FORESKIN:IspPortOff", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool n = m && g_events->SetNativeEventHandler("FORESKIN:IspPortOff", BankIspPortOffEvent);
	Log("sack: events FORESKIN:IspPort register %d handler %d, IspPortOff register %d handler %d", k ? 1 : 0, l ? 1 : 0, m ? 1 : 0, n ? 1 : 0);
	bool vs = g_events->RegisterEvent("FORESKIN:ValueStep", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool vsh = vs && g_events->SetNativeEventHandler("FORESKIN:ValueStep", ValueStepEvent);
	Log("value check: event FORESKIN:ValueStep register %d, handler %d", vs ? 1 : 0, vsh ? 1 : 0);
	bool vc = g_events->RegisterEvent("FORESKIN:ValueCheck", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool vh = vc && g_events->SetNativeEventHandler("FORESKIN:ValueCheck", ValueCheckEvent);
	Log("value check: event FORESKIN:ValueCheck register %d, handler %d", vc ? 1 : 0, vh ? 1 : 0);
	bool o = g_events->RegisterEvent("FORESKIN:FontCaps", 0, nullptr, kEventFlag_AllowScriptDispatch);
	bool q = o && g_events->SetNativeEventHandler("FORESKIN:FontCaps", FontCapsEvent);
	Log("fonts: event FORESKIN:FontCaps register %d, handler %d", o ? 1 : 0, q ? 1 : 0);
}

// ---------------------------------------------------------------- NVSE
static uint32_t g_nvseVersion;
static NVSECommandTableInterface *g_commands;

// What FORESKIN cannot run without: when it is missing its scripts do not compile and the player has no HUD at all, with nothing on the
// screen that says why. Told once at the game start.
static void CheckNeeds()
{
	std::string miss;
	if (g_nvseVersion < 0x06030030)
		miss += "- xNVSE 6.3.3 or newer (this one is " + std::to_string(g_nvseVersion >> 24) + "." + std::to_string((g_nvseVersion >> 16) & 0xFF) + "." +
			std::to_string((g_nvseVersion >> 4) & 0xFFF) + ")\n";
	if (g_commands && g_commands->GetByName)
	{
		if (!g_commands->GetByName("SetGameMainLoopCallback")) miss += "- JIP LN NVSE Plugin\n";
		if (!g_commands->GetByName("GetTimePlayed")) miss += "- JohnnyGuitar NVSE\n";
	}
	if (!GetModuleHandleA("ui_organizer.dll")) miss += "- UIO - User Interface Organizer\n";
	if (miss.empty()) { Log("needed plugins: all there"); return; }
	Log("needed plugins missing:\n%s", miss.c_str());
	MessageBoxA(nullptr, ("F.O.R.E.S.K.I.N. cannot draw the HUD. It needs, and could not find:\n\n" + miss +
		"\nInstall or update them (links on F.O.R.E.S.K.I.N.'s Nexus page), then start the game again.").c_str(),
		"F.O.R.E.S.K.I.N.", MB_OK | MB_ICONWARNING | MB_SETFOREGROUND | MB_TOPMOST);
}

static void OnMessage(NVSEMessage *msg)
{
	switch (msg->type)
	{
	case kMessage_PostLoad:
		CheckNeeds();
		break;
	case kMessage_DeferredInit:
		CompileBridge();
		break;
	case kMessage_PreLoadGame:
	case kMessage_NewGame:
	case kMessage_ExitToMainMenu:
		IspForget();
		break;
	case kMessage_MainGameLoop:
		OnMainLoop();
		break;
	case kMessage_OnFramePresent:
		OnPresent(msg->data ? *(int *)msg->data : 0);
		break;
	}
}

extern "C" __declspec(dllexport) bool NVSEPlugin_Query(const NVSEInterface *nvse, PluginInfo *info)
{
	info->infoVersion = 1;
	info->name = "FORESKIN";
	info->version = 2;
	return !nvse->isEditor;
}

// FORESKIN.log (every script appends to it) and FORESKIN_editor.log grew without end - 3.7 MB / 49,000 lines in the
// dev setup. At game start, before anything writes, the last session's files become *.prev.log (one kept) and new
// ones start. A failed move (no file yet, file in use) is not an error: they are appended to as before. Under Mod
// Organizer 2 the moves go through its virtual file system (overwrite\config\FORESKIN). (chat/perf2 WP1 a)
static int g_rotated[2] = { -1, -1 };
static void RotateLogs()
{
	static const char *const kLogs[2][2] = {
		{ "Data\\Config\\FORESKIN\\FORESKIN.log", "Data\\Config\\FORESKIN\\FORESKIN.prev.log" },
		{ "FORESKIN_editor.log", "FORESKIN_editor.prev.log" } };
	for (int i = 0; i < 2; i++)
	{
		std::string from = g_root + kLogs[i][0], to = g_root + kLogs[i][1];
		if (GetFileAttributesA(from.c_str()) == INVALID_FILE_ATTRIBUTES) { g_rotated[i] = 0; continue; }
		g_rotated[i] = MoveFileExA(from.c_str(), to.c_str(), MOVEFILE_REPLACE_EXISTING) ? 1 : -(int)GetLastError();
	}
}

extern "C" __declspec(dllexport) bool NVSEPlugin_Load(NVSEInterface *nvse)
{
	if (nvse->isEditor) return false;
	g_handle = nvse->GetPluginHandle();
	const char *dir = nvse->GetRuntimeDirectory ? nvse->GetRuntimeDirectory() : nullptr;
	g_root = dir ? dir : "";
	if (!g_root.empty() && g_root.back() != '\\' && g_root.back() != '/') g_root += '\\';
	RotateLogs();
	g_log = fopen((g_root + "FORESKIN_editor.log").c_str(), "a");
	if (g_log) fprintf(g_log, "\n==================== game start ====================\n");
	Log("HSFEditor %s loading, NVSE %08X, root [%s]", HSF_EDITOR_VERSION, nvse->nvseVersion, g_root.c_str());
	Log("logs kept as *.prev.log: FORESKIN.log %d, FORESKIN_editor.log %d (1 moved, 0 none yet, negative = Windows error)", g_rotated[0], g_rotated[1]);
	if (ReadIniValue(HsfIniPath(), "Debug", "NoIdFix") == "1") Log("xNVSE ids: NoIdFix=1, xNVSE is left as it is");
	else
	{
		int n = FixVarIds(nvse->RegisterCommand);		// from here on never return false: xNVSE would unload this DLL
		if (n == 2) Log("xNVSE ids: a new string or array no longer moves the list of free ids");
		else Log("xNVSE ids: not the xNVSE this was made for (%d), it is left as it is", n);
	}
	g_msg = (NVSEMessagingInterface *)nvse->QueryInterface(kInterface_Messaging);
	g_script = (NVSEScriptInterface *)nvse->QueryInterface(kInterface_Script);
	if (!g_msg || !g_script)
	{
		Log("messaging %p, script %p - cannot run", (void *)g_msg, (void *)g_script);
		return true;
	}
	g_nvseVersion = nvse->nvseVersion;
	g_commands = (NVSECommandTableInterface *)nvse->QueryInterface(kInterface_CommandTable);
	bool ok = g_msg->RegisterListener(g_handle, "NVSE", OnMessage);
	Log("listener %s", ok ? "registered" : "FAILED");
	RegisterSlotEvent(nvse);
	return true;
}
