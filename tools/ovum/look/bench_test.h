// O.V.U.M. 0.59: the REPAIR and WEAPON MODS windows (editor/ovum/bench.h) tested with dt_test.cpp's fake game memory.
// The engine calls get stand-ins that do what fnv_decomp says they do (NOTES 0.59): the repair amount (ComputeRepair-
// Amount 0x00648090), the value (0x00647C00), the condition factors, the extra data list calls (count, health, mod flags,
// copy, add head), RemoveItem through the player's table. Inventory: ExtraContainerChanges on the player, entries
// {list, count, form}, stacks = extra data lists with blocks {+4 type, +8 next, +0xC data}.
// What it cannot show: that the game's own calls behave as the decomp reads (the first run's OVUM_dll.log "bench:" lines).
#define BENCH_TEST
static uint8_t *XdGet(uint8_t *xl, uint8_t type)
{
	for (uint8_t *b = xl ? *(uint8_t **)(xl + 4) : nullptr; b; b = *(uint8_t **)(b + 8))
		if (b[4] == type) return b;
	return nullptr;
}
static void *GameAlloc(uint32_t n) { return ((void *(__cdecl *)(uint32_t))0x00401000)(n); }
#include "../../../editor/ovum/bench.h"

// ---------------------------------------------------------------- stand-ins
static uint8_t *Blk(uint8_t *xl, uint8_t type)
{
	uint8_t *b = XdGet(xl, type);
	if (b) return b;
	b = (uint8_t *)calloc(1, 0x10);
	b[4] = type;
	*(uint8_t **)(b + 8) = *(uint8_t **)(xl + 4);
	*(uint8_t **)(xl + 4) = b;
	return b;
}
static void Unblk(uint8_t *xl, uint8_t type)
{
	for (uint8_t **pp = (uint8_t **)(xl + 4); *pp; pp = (uint8_t **)(*pp + 8))
		if ((*pp)[4] == type) { *pp = *(uint8_t **)(*pp + 8); return; }
}
static std::map<uint8_t *, std::set<uint8_t *>> g_equiv;	// target -> other forms that fit
static float g_skillV = 62;
static std::map<int, int> g_misc;
static std::vector<std::string> g_bnEv;
static bool __cdecl Sb_Equiv(uint8_t *a, uint8_t *b) { return a && b && (a == b || g_equiv[b].count(a)); }
// ComputeSkillValue 0x00648090 (gameplayformulas.cpp 230) with the ESM's fRepairMin 0.5, fRepairMax 2, fRepairScavengeMult 0.05
static float __cdecl Sb_Amount(int s, float a, float b, int * = nullptr)
{
	a /= 10; b /= 10;
	return ((a > b ? a : b) + 0.5f + (2.0f - 0.5f) * s / 100.0f + 0.05f * (a < b ? a : b)) * 10;
}
static int __thiscall Sb_AvInt(void *, int av) { return av == 39 ? (int)g_skillV : 0; }
static float __thiscall Sb_ModVal(uint8_t *w, int eff, uint8_t ab)
{
	for (int k = 0; k < 3; k++)
		if (*(uint32_t *)(w + 0x180 + 4 * k) == (uint32_t)eff) return *(float *)(w + (ab ? 0x1AC : 0x18C) + 4 * k);
	return 0;
}
static int __thiscall Sb_Modded(uint8_t *w, bool add) { return (int)(*(uint32_t *)(w + 0x98) + (add ? Sb_ModVal(w, 10, 0) : 0)); }
static uint32_t __cdecl Sb_BaseHp(uint8_t *f) { return *(uint32_t *)(f + 0x98); }
// ComputeItemValue 0x00647C00: (1 - base) * v * mult * (cond / 10) ^ exp + v * base, ESM 0.0316 / 1.5 / 0, steps of 1
static float __cdecl Sb_Value(float v, float pct)
{
	float c = pct / 10;
	if (v > 0) v = v * 0.0316f * powf(c, 1.5f);
	return fabsf(v) >= 1 ? floorf(v + 0.5f) : v;
}
static float __cdecl Sb_WCond(float c) { return c > 0.75f ? 1.0f : 1.0f - (0.75f - c) * 0.67f; }
static float __cdecl Sb_ACond(float c) { return c > 0.5f ? 1.0f : 1.0f - (0.5f - c); }
static float __thiscall Sb_DT(uint8_t *a) { return *(float *)(a + 0x200); }
static float __thiscall Sb_DR(uint8_t *a) { return *(float *)(a + 0x204); }
static void __thiscall Sb_XlCtor(uint8_t *xl) { memset(xl, 0, 0x20); *(uint32_t *)xl = 0x010143E8; }
static void __thiscall Sb_Dup(uint8_t *dst, uint8_t *src)
{
	for (uint8_t *b = *(uint8_t **)(src + 4); b; b = *(uint8_t **)(b + 8))
	{
		if (b[4] == 0x4A || b[4] == 0x16 || b[4] == 0x17) continue;	// not hotkeys, not worn (a copy for a container)
		uint8_t *c = Blk(dst, b[4]);
		memcpy(c + 0x0C, b + 0x0C, 4);
	}
	g_bnEv.push_back("dup");
}
static void __thiscall Sb_SetCount(uint8_t *xl, short n)
{
	if (n == 0 || n == 1) Unblk(xl, 0x24);
	else *(int16_t *)(Blk(xl, 0x24) + 0x0C) = n;
}
static bool g_failHp, g_failMod;	// the engine call "did nothing": the safety checks must refuse
static int g_marks;		// 0x0084A690 calls (the inventory goes into the save)
static void __thiscall Sb_SetHealth(uint8_t *xl, float h) { if (!g_failHp) *(float *)(Blk(xl, 0x25) + 0x0C) = h; g_bnEv.push_back(Fmt("hp%.1f", h)); }
static void __thiscall Sb_SetMod(uint8_t *xl, uint8_t f) { if (!g_failMod) Blk(xl, 0x8D)[0x0C] |= f; g_bnEv.push_back(Fmt("mod%d", f)); }
static void __thiscall Sb_MarkInv(void *, void *ref, uint32_t flag, uint32_t) { if (ref == g_pc && flag == 0x20) g_marks++; }
static void __thiscall Sb_AddHead(uint8_t **list, uint8_t **item)
{
	if (list[0])
	{
		uint8_t **n = (uint8_t **)calloc(1, 8);
		n[0] = list[0];
		n[1] = list[1];
		list[1] = (uint8_t *)n;
	}
	list[0] = *item;
}
static void __cdecl Sb_Misc(int i) { g_misc[i]++; g_bnEv.push_back(Fmt("stat%d", i)); }
static uint8_t **g_objs;	// the player's entries
static uint8_t *En(uint8_t *form)
{
	for (uint8_t **nd = g_objs; nd; nd = (uint8_t **)nd[1])
		if (nd[0] && *(uint8_t **)(nd[0] + 8) == form) return nd[0];
	return nullptr;
}
static void *__thiscall Sb_Remove(void *, uint8_t *form, uint8_t *xl, int n, bool keep, void *drop, void *, int, bool, bool, bool)
{
	uint8_t *en = En(form);
	if (drop) g_bnEv.push_back(Fmt("drop %d %s%s", n, BnName(form).c_str(), keep ? " owner kept" : ""));
	else g_bnEv.push_back("remove " + BnName(form));
	if (!en) return nullptr;
	*(int32_t *)(en + 4) -= n;
	if (!xl) return nullptr;
	int c = BnCount(xl);
	if (c > n) { Sb_SetCount(xl, (short)(c - n)); return nullptr; }
	uint8_t **xs = *(uint8_t ***)en;
	for (uint8_t **x = xs, **prev = nullptr; x; prev = x, x = (uint8_t **)x[1])
		if (x[0] == xl)
		{
			if (prev) prev[1] = x[1];
			else if (x[1]) { uint8_t **nx = (uint8_t **)x[1]; x[0] = nx[0]; x[1] = nx[1]; }
			else x[0] = nullptr;
			break;
		}
	return nullptr;
}

// ---------------------------------------------------------------- the fake inventory
static uint8_t *Form(uint8_t type, const char *name, int value, int hp)
{
	uint8_t *f = (uint8_t *)calloc(1, 0x400);
	f[4] = type;
	char *nm = strdup(name);
	*(char **)(f + 0x34) = nm;
	*(uint16_t *)(f + 0x38) = (uint16_t)strlen(name);
	*(int32_t *)(f + 0x88) = value;
	*(int32_t *)(f + 0x80) = value;	// an IMOD's value
	*(uint32_t *)(f + 0x98) = (uint32_t)hp;
	return f;
}
static uint8_t *Weap(const char *n, int value, int hp, int dmg, int clip, float spread, float wgt)
{
	uint8_t *w = Form(0x28, n, value, hp);
	*(uint16_t *)(w + 0xA0) = (uint16_t)dmg;
	w[0xB0] = (uint8_t)clip;
	*(float *)(w + 0x104) = spread * 0.9f;
	*(float *)(w + 0x108) = spread;
	*(float *)(w + 0x90) = wgt;
	*(float *)(w + 0x130) = 1.0f;
	*(float *)(w + 0x134) = 1.0f;		// Fire Rate: read for automatic weapons only
	*(float *)(w + 0x14C) = 2.5f;		// Attack Shots/Sec: what a semi-auto fires
	w[0xF4] = 3;				// one-hand pistol
	return w;
}
static void SetSlot(uint8_t *w, int k, uint8_t *imod, int eff, float a, float b = 0)
{
	*(uint8_t **)(w + 0x350 + 4 * k) = imod;
	*(uint32_t *)(w + 0x180 + 4 * k) = (uint32_t)eff;
	*(float *)(w + 0x18C + 4 * k) = a;
	*(float *)(w + 0x1AC + 4 * k) = b;
}
static uint8_t *Entry(uint8_t *form, int count)
{
	uint8_t *en = (uint8_t *)calloc(1, 12);
	*(int32_t *)(en + 4) = count;
	*(uint8_t **)(en + 8) = form;
	uint8_t **nd = (uint8_t **)calloc(1, 8);
	nd[0] = en;
	nd[1] = (uint8_t *)g_objs;
	g_objs = nd;
	**(uint8_t ****)(XdGet(g_pc + 0x44, 0x15) + 0x0C) = g_objs;
	return en;
}
// a stack: n copies at health hp (< 0 = no health block), mod flags, worn, hotkey (0 = none)
static uint8_t *Stack(uint8_t *en, int n, float hp, int mods = 0, bool worn = false, int key = 0)
{
	uint8_t *xl = (uint8_t *)calloc(1, 0x20);
	Sb_XlCtor(xl);
	if (n > 1) *(int16_t *)(Blk(xl, 0x24) + 0x0C) = (int16_t)n;
	if (hp >= 0) *(float *)(Blk(xl, 0x25) + 0x0C) = hp;
	if (mods) Blk(xl, 0x8D)[0x0C] = (uint8_t)mods;
	if (worn) Blk(xl, 0x16);
	if (key) Blk(xl, 0x4A)[0x0C] = (uint8_t)(key - 1);
	uint8_t **xs = *(uint8_t ***)en;
	if (!xs) { xs = (uint8_t **)calloc(1, 8); *(uint8_t ***)en = xs; }
	if (xs[0]) Sb_AddHead(xs, &xl); else xs[0] = xl;
	return xl;
}
static void ResetInv()
{
	g_objs = nullptr;
	**(uint8_t ****)(XdGet(g_pc + 0x44, 0x15) + 0x0C) = nullptr;
	g_equiv.clear();
	g_misc.clear();
	g_bnEv.clear();
}
// an inventory reference of a stack, as JIP makes them: +0x20 base, +0x44 list, +0x48 the stack's first block
static uint8_t *Ref(uint8_t *form, uint8_t *xl)
{
	uint8_t *r = (uint8_t *)calloc(1, 0x80);
	*(uint8_t **)(r + 0x20) = form;
	*(uint8_t **)(r + 0x48) = xl ? *(uint8_t **)(xl + 4) : nullptr;
	return r;
}
static void *g_rpr, *g_mdf;
static void RpOp(int op, uint8_t *ref = nullptr) { ScriptSetF(g_rpr, "_op", (float)op); BenchEvent(ref ? ref : g_pc, nullptr); }
static void MdOp(int op, uint8_t *ref = nullptr) { ScriptSetF(g_mdf, "_op", (float)op); BenchEvent(ref ? ref : g_pc, nullptr); }
// what BnRpr.gek does to open: start on the copy, then every stack of the item's type, then build
static void RpOpen(uint8_t *tf, uint8_t *txl, bool again = false)
{
	if (again) RpOp(7); else RpOp(1, Ref(tf, txl));
	int i = 0;
	for (uint8_t **nd = g_objs; nd; nd = (uint8_t **)nd[1])
	{
		uint8_t *en = nd[0], *f = *(uint8_t **)(en + 8);
		if (f[4] != tf[4]) continue;
		int inXl = 0;
		for (uint8_t **x = *(uint8_t ***)en; x && x[0]; x = (uint8_t **)x[1])
		{
			ScriptSetF(g_rpr, "_ai", (float)i++);
			ScriptSetF(g_rpr, "_ac", (float)BnCount(x[0]));
			RpOp(2, Ref(f, x[0]));
			inXl += BnCount(x[0]);
		}
		if (*(int32_t *)(en + 4) > inXl)
		{
			ScriptSetF(g_rpr, "_ai", (float)i++);
			ScriptSetF(g_rpr, "_ac", (float)(*(int32_t *)(en + 4) - inXl));
			RpOp(2, Ref(f, nullptr));
		}
	}
	RpOp(3);
}
static std::string RT(int i, const char *k) { return Txt(P(g_rpr, Fmt("R%d/%s", i, k).c_str())); }
static float RF(int i, const char *k) { return N(P(g_rpr, Fmt("R%d", i).c_str()), k); }
static bool Near(float a, float b, float e = 0.01f) { return fabsf(a - b) <= e; }
static std::string Evs2() { std::string r; for (auto &e : g_bnEv) r += e + ","; return r; }
static void SetJip(bool on) { *(uint8_t *)0x007B5DAD = on ? 0xE9 : 0x55; g_rp.jipLogged = false; }

// dump the windows' tile values for preview.py --bench (key "tiles")
static void DumpVals(Tile *t, const std::string &path, std::string &out);
static void DumpWin(void *w, const std::string &pre, std::string &out)
{
	for (Node *nd = w ? ((Tile *)w)->head : nullptr; nd; nd = nd->next)
	{
		Tile *t = nd->tile;
		std::string path = pre + t->name;
		DumpVals(t, path, out);
		DumpWin(t, path + "/", out);
	}
}
// one tile's own values (the window's too: _now _aft _cap _n ... live on Rpr itself)
static void DumpVals(Tile *t, const std::string &path, std::string &out)
{
	{
		for (auto &kv : g_vals[t])
		{
			std::string key;
			if (kv.first == kTvString) key = "string";
			else if (kv.first == kFilename) key = "filename";
			else for (auto &tr : g_traitIds) if (tr.second == kv.first) key = tr.first;
			if (key.empty() || (key != "string" && key != "filename" && key[0] != '_')) continue;
			std::string v = (key == "string" || key == "filename") ? (kv.second->s ? kv.second->s : "") : Fmt("%g", kv.second->f);
			std::string e;
			for (char c : v) { if (c == '"' || c == '\\') e += '\\'; e += c; }
			out += Fmt("  \"%s/%s\": \"%s\",\n", path.c_str(), key.c_str(), e.c_str());
		}
	}
}
static void Dump(void *w, const char *name, const std::string &file)
{
	std::string out = "{\"tiles\": {\n";
	DumpVals((Tile *)w, name, out);
	DumpWin(w, std::string(name) + "/", out);
	out += Fmt("  \"%s/_on\": \"1\"\n}}\n", name);
	FILE *f = fopen(file.c_str(), "w");
	if (f) { fputs(out.c_str(), f); fclose(f); }
}

static void TestBench(Tile *p, const std::string &dir, const char *dumpDir)
{
	Jump(0x0047BB50, (void *)Sb_Equiv);
	Jump(0x00648090, (void *)Sb_Amount);
	Jump(0x0066EF20, (void *)Sb_AvInt);
	Jump(0x004BCF60, (void *)Sb_ModVal);
	Jump(0x004BCF00, (void *)Sb_Modded);
	Jump(0x004873D0, (void *)Sb_BaseHp);
	Jump(0x00647C00, (void *)Sb_Value);
	Jump(0x00646D00, (void *)Sb_WCond);
	Jump(0x00646D40, (void *)Sb_ACond);
	Jump(0x004BE180, (void *)Sb_DT);
	Jump(0x004BE060, (void *)Sb_DR);
	Jump(0x00410360, (void *)Sb_XlCtor);
	Jump(0x00412380, (void *)Sb_Dup);
	Jump(0x00419AD0, (void *)Sb_SetCount);
	Jump(0x00419970, (void *)Sb_SetHealth);
	Jump(0x0042E380, (void *)Sb_SetMod);
	Jump(0x005AE3D0, (void *)Sb_AddHead);
	Jump(0x004D5C60, (void *)Sb_Misc);
	Jump(0x0084A690, (void *)Sb_MarkInv);
	// the ESM's repair settings where JIP reads them (value = Setting + 4)
	*(float *)0x011D0884 = 0.5f;	// fRepairMin
	*(float *)0x011CFFA4 = 2.0f;	// fRepairMax
	*(float *)0x011D074C = 0.05f;	// fRepairScavengeMult
	*(float *)0x011D0FF4 = 4.0f;	// fRepairSkillBase
	*(float *)0x011D0190 = 10.0f;	// fRepairSkillMax
	// the player: RemoveItem in its table, ExtraContainerChanges in its list
	static void *vt[0x100];
	vt[0x17C / 4] = (void *)Sb_Remove;
	*(void ***)g_pc = vt;
	uint8_t *cc = (uint8_t *)calloc(1, 0x10);
	cc[4] = 0x15;
	uint8_t **data = (uint8_t **)calloc(1, 16);
	*(uint8_t ***)(cc + 0x0C) = data;
	*(uint8_t **)(g_pc + 0x48) = cc;
	Tile *g = MakeTile(p, "G");
	DeclareRoots(g, "P/G");
	LoadLook(g, dir + "/look_gear.xml");
	g_rpr = P(g, "Rpr");
	g_mdf = P(g, "Mdf");
	Check(g_rpr && g_mdf, "bench: the look has Rpr and Mdf");
	if (!g_rpr || !g_mdf) return;

	// ======================================================== REPAIR, stock rule
	SetJip(false);
	ResetInv();
	uint8_t *hs = Weap("Hunting Shotgun", 380, 200, 77, 5, 1.25f, 9);
	uint8_t *ps = Weap("Police Shotgun", 1500, 160, 55, 6, 1.0f, 7);
	uint8_t *fs = Weap("Field Shotgun", 4000, 175, 60, 5, 1.0f, 8);
	uint8_t *pis = Weap("10mm Pistol", 200, 90, 20, 12, 0.5f, 3);
	hs[0xF4] = ps[0xF4] = fs[0xF4] = 5;	// two-hand rifles (the game's shotguns)
	g_equiv[hs] = { ps, fs };
	uint8_t *eHs = Entry(hs, 4), *eP = Entry(ps, 1), *eF = Entry(fs, 1);
	Entry(pis, 1);
	uint8_t *tgt = Stack(eHs, 1, 200 * 0.534f);
	uint8_t *d41 = Stack(eHs, 2, 200 * 0.41f, 0, false, 3);	// two copies at 41 %, on key 3
	Stack(eHs, 1, 200 * 0.30f, 1);		// modded: left out
	uint8_t *pol = Stack(eP, 1, 160 * 0.22f);
	Stack(eF, 1, 175 * 0.64f, 0, true);	// worn: left out
	g_skillV = 62;
	RpOpen(hs, tgt);
	Check(N(g_rpr, "_ok") == 1, "repair: started");
	Check(N(g_rpr, "_rows") == 3, "repair: 3 parts (2 x HS 41 %, Police; not the modded HS, not the worn Field, not the pistol)",
		Fmt("%g", N(g_rpr, "_rows")));
	Check(N(g_rpr, "_n") == 0 && Txt(P(g_rpr, "Ca")) == " ", "repair: nothing picked at the start");
	Check(Txt(P(g_rpr, "Cn")) == "53%", "repair: now 53%", Txt(P(g_rpr, "Cn")));
	Check(Txt(P(g_rpr, "Cx")) == " " && Near(N(g_rpr, "_cap"), 1), "repair: stock - no MAX");
	// stock amount with HS 41 %: (5.34 + 0.5 + 1.5 * 0.62 + 0.05 * 4.1) * 10 = 69.75 -> +16
	int iHs = RT(0, "N") == "Hunting Shotgun" ? 0 : 1;
	Check(RT(iHs, "N") == "Hunting Shotgun" && RT(iHs, "G") == "+16%", "repair: HS 41% adds 16", RT(iHs, "N") + " " + RT(iHs, "G"));
	Check(RT(iHs, "S").find("ON KEY 3") != std::string::npos, "repair: the hotkey on the small line", RT(iHs, "S"));
	Check(RT(2, "N") == "Police Shotgun" && RT(2, "G") == Fmt("+%.0f%%", floorf(Sb_Amount(62, 53.4f, 22) - 53.4f + 0.5f)),
		"repair: Police 22% adds (5.34 + .5 + .93 + .11) * 10 - 53.4 = 15, sorted last", RT(2, "N") + " " + RT(2, "G"));
	Check(N(P(g_rpr, "Go"), "_act") == 0, "repair: button off with nothing picked");
	// pick the Police first, then a HS: gains in pick order
	int iPol = -1;
	for (int i = 0; i < 3; i++) if (RT(i, "N") == "Police Shotgun") iPol = i;
	ScriptSetF(g_rpr, "_ck", (float)iPol);
	RpOp(4);
	float a1 = Sb_Amount(62, 53.4f, 22);
	Check(Near(N(g_rpr, "_aft"), a1 / 100, 0.001f), "repair: after Police", Fmt("%g / %g", N(g_rpr, "_aft"), a1 / 100));
	ScriptSetF(g_rpr, "_ck", (float)iHs);
	RpOp(4);
	float a2 = Sb_Amount(62, a1, 41);
	Check(Near(N(g_rpr, "_aft"), a2 / 100, 0.001f), "repair: after Police then HS", Fmt("%g / %g", N(g_rpr, "_aft"), a2 / 100));
	Check(RT(iHs, "G") == Fmt("+%.0f%%", floorf(a2 - a1 + 0.5f)), "repair: HS's gain counted from after the Police", RT(iHs, "G"));
	Check(Txt(P(g_rpr, "Us")) == "2 ITEMS WILL BE USED UP" && N(P(g_rpr, "Go"), "_act") == 1, "repair: 2 used up, button on");
	Check(N(P(g_rpr, "K0"), "_up") == 1 && Txt(P(g_rpr, "K0/L")) == "HIT POINTS", "repair: hit points row changes");
	Check(Txt(P(g_rpr, "K3/L")) == "VALUE" || Txt(P(g_rpr, "K2/L")) == "VALUE", "repair: a VALUE row");
	if (dumpDir) Dump(g_rpr, "Rpr", std::string(dumpDir) + "/bench_repair.json");
	// unpick the Police: the HS is counted from now again
	ScriptSetF(g_rpr, "_ck", (float)iPol);
	RpOp(4);
	Check(N(g_rpr, "_n") == 1 && Near(N(g_rpr, "_aft"), Sb_Amount(62, 53.4f, 41) / 100, 0.001f), "repair: unpicked, chain again");
	ScriptSetF(g_rpr, "_ck", (float)iPol);
	RpOp(4);
	// picked again: now after the HS
	a1 = Sb_Amount(62, 53.4f, 41);
	a2 = Sb_Amount(62, a1, 22);
	// REPAIR: target a single copy -> health in place, 2 removed, 2 stat counts
	g_bnEv.clear();
	RpOp(6);
	Check(N(g_rpr, "_used") == 2 && N(g_rpr, "_snd") == 1, "repair: 2 used", Fmt("%g", N(g_rpr, "_used")));
	Check(Near(BnPct(hs, tgt), a2, 0.01f), "repair: the target's condition", Fmt("%g / %g", BnPct(hs, tgt), a2));
	Check(g_misc[34] == 2, "repair: Items Repaired + 2");
	Check(Evs2() == Fmt("hp%.1f,stat34,remove Hunting Shotgun,hp%.1f,stat34,remove Police Shotgun,", a1 * 2, a2 * 2),
		"repair: in pick order: health, stat, part", Evs2());
	Check(*(int32_t *)(eP + 4) == 0 && BnCount(d41) == 1 && *(int32_t *)(eHs + 4) == 3, "repair: exactly the shown copies gone");
	RpOpen(hs, nullptr, true);
	Check(N(g_rpr, "_rows") == 1 && Txt(P(g_rpr, "Cn")) == Fmt("%.0f%%", floorf(a2 + 0.5f)), "repair: stays open with fresh numbers",
		Fmt("%g %s", N(g_rpr, "_rows"), Txt(P(g_rpr, "Cn")).c_str()));

	// ======================================================== target in a stack of 3 (copies of the same condition)
	ResetInv();
	eHs = Entry(hs, 3);
	uint8_t *st3 = Stack(eHs, 3, 200 * 0.5f);
	RpOpen(hs, st3);
	Check(N(g_rpr, "_rows") == 2, "stack: the other 2 copies of the stack are parts", Fmt("%g", N(g_rpr, "_rows")));
	ScriptSetF(g_rpr, "_ck", 0);
	RpOp(4);
	g_bnEv.clear();
	RpOp(6);
	Check(Evs2().find("dup,") == 0, "stack: the target copy split off first", Evs2());
	Check(BnCount(st3) == 1 && *(int32_t *)(eHs + 4) == 2, "stack: old stack 3 -> 1 left (one split, one used)",
		Fmt("%d %d", BnCount(st3), *(int32_t *)(eHs + 4)));
	Check(g_rp.xl != st3 && Near(BnPct(hs, g_rp.xl), Sb_Amount(62, 50, 50)), "stack: the split copy repaired");
	Check(Near(BnPct(hs, st3), 50), "stack: the copy left is untouched");

	// ======================================================== safety: the health did not stick -> refused, the part kept
	ResetInv();
	eHs = Entry(hs, 2);
	uint8_t *sf = Stack(eHs, 1, 200 * 0.5f);
	Stack(eHs, 1, 200 * 0.5f);
	RpOpen(hs, sf);
	ScriptSetF(g_rpr, "_ck", 0);
	RpOp(4);
	g_bnEv.clear();
	g_failHp = true;
	int m0 = g_misc[34], k0 = g_marks;
	RpOp(6);
	g_failHp = false;
	Check(N(g_rpr, "_used") == 0 && *(int32_t *)(eHs + 4) == 2 && g_misc[34] == m0 && Evs2().find("remove") == std::string::npos,
		"safety: repair refused when the health did not stick, the part stays", Evs2());
	RpOpen(hs, sf);
	ScriptSetF(g_rpr, "_ck", 0);
	RpOp(4);
	RpOp(6);
	Check(N(g_rpr, "_used") == 1 && *(int32_t *)(eHs + 4) == 1 && g_marks == k0 + 1, "safety: a good repair marks the inventory for the save");

	// ======================================================== worn target, 100 %, nothing that fits
	ResetInv();
	eHs = Entry(hs, 1);
	uint8_t *wt = Stack(eHs, 1, 200 * 0.7f, 0, true);
	RpOpen(hs, wt);
	Check(N(g_rpr, "_n") == -1 && N(P(g_rpr, "Go"), "_act") == 0, "nothing fits: _n -1, button off");
	eP = Entry(ps, 1);
	Stack(eP, 1, 160 * 0.5f);
	g_equiv[hs] = { ps };
	RpOpen(hs, wt);
	ScriptSetF(g_rpr, "_ck", 0);
	RpOp(4);
	RpOp(6);
	Check(BnWorn(wt) && Near(BnPct(hs, wt), Sb_Amount(62, 70, 50)), "worn target: repaired in place, still worn");
	ResetInv();
	eHs = Entry(hs, 2);
	uint8_t *full = Stack(eHs, 1, -1);
	uint8_t *x999 = Stack(eHs, 1, 200 * 0.99999f);
	RpOpen(hs, full);
	Check(N(g_rpr, "_rows") == 0 && N(g_rpr, "_n") == -1, "100%: a 99.999% copy of the same form is no part (ceil = 100)",
		Fmt("%g", N(g_rpr, "_rows")));
	*(float *)(XdGet(x999, 0x25) + 0x0C) = 200 * 0.985f;
	RpOpen(hs, full);
	Check(N(g_rpr, "_rows") == 1 && RF(0, "_dim") == 1, "100%: a 98.5% copy is a part, but adds nothing to a full one: dim",
		Fmt("%g %g", N(g_rpr, "_rows"), RF(0, "_dim")));
	ScriptSetF(g_rpr, "_ck", 0);
	RpOp(4);
	Check(N(g_rpr, "_n") == 0 && N(g_rpr, "_ckr") == 0, "100%: a dim row cannot be picked");

	// ======================================================== JIP bEnableFO3Repair
	SetJip(true);
	ResetInv();
	g_equiv[hs] = { ps };
	eHs = Entry(hs, 3);
	eP = Entry(ps, 1);
	tgt = Stack(eHs, 1, 200 * 0.534f);
	Stack(eHs, 1, 200 * 0.41f);
	Stack(eHs, 1, 200 * 0.60f);		// same form, better than the target: JIP leaves it out
	Stack(eP, 1, 160 * 0.90f);		// another form at any condition
	RpOpen(hs, tgt);
	float cap = 40 + 60 * 0.62f;
	Check(Near(N(g_rpr, "_cap"), cap / 100, 0.0001f) && Txt(P(g_rpr, "Cx")) == "MAX 77%", "jip: limit 77.2%", Txt(P(g_rpr, "Cx")));
	Check(N(g_rpr, "_rows") == 2, "jip: the HS at 60% (above the target) left out", Fmt("%g", N(g_rpr, "_rows")));
	// JIP amount: (max + .5 + min * .05 + 1.5 * cap / 100) * 10, at most cap
	auto jipA = [&](float t, float d) { float a = t / 10, b = d / 10; float v = ((a > b ? a : b) + .5f + (a < b ? a : b) * .05f + 1.5f * cap / 100) * 10; return v < cap ? v : cap; };
	int iP = RT(0, "N") == "Police Shotgun" ? 0 : 1;
	ScriptSetF(g_rpr, "_ck", (float)iP);
	RpOp(4);
	Check(Near(N(g_rpr, "_aft"), jipA(53.4f, 90) / 100, 0.0001f), "jip: Police 90% -> the limit", Fmt("%g / %g", N(g_rpr, "_aft") * 100, jipA(53.4f, 90)));
	Check(RF(1 - iP, "_dim") == 1, "jip: at the limit the other part adds nothing: dim");
	if (dumpDir) Dump(g_rpr, "Rpr", std::string(dumpDir) + "/bench_repair_jip.json");
	RpOp(6);
	Check(Near(BnPct(hs, tgt), cap, 0.01f), "jip: repaired to the limit, not beyond");
	RpOpen(hs, nullptr, true);
	Check(Txt(P(g_rpr, "Us")) == "YOUR REPAIR SKILL TAKES IT NO FURTHER", "jip: at the limit", Txt(P(g_rpr, "Us")));
	SetJip(false);

	// ======================================================== armour
	ResetInv();
	uint8_t *ca = Form(0x18, "Combat Armor", 500, 400);
	*(float *)(ca + 0x200) = 15;
	*(float *)(ca + 0x204) = 0;
	*(uint32_t *)(ca + 0x74) = 4;		// the body slot
	uint8_t *eA = Entry(ca, 2);
	uint8_t *at = Stack(eA, 1, 400 * 0.3f);
	Stack(eA, 1, 400 * 0.6f);
	RpOpen(ca, at);
	Check(Txt(P(g_rpr, "Pa")) == "Apparel > Body" && Txt(P(g_rpr, "K1/L")) == "DT", "armour: DT row", Txt(P(g_rpr, "K1/L")));
	Check(Txt(P(g_rpr, "K1/V")) == BnNum(15 * Sb_ACond(0.3f)), "armour: DT now with the condition factor", Txt(P(g_rpr, "K1/V")));
	ScriptSetF(g_rpr, "_ck", 0);
	RpOp(4);
	RpOp(6);
	Check(Near(BnPct(ca, at), Sb_Amount(62, 30, 60)), "armour: repaired");

	// ======================================================== scroll past 7
	ResetInv();
	eHs = Entry(hs, 11);
	tgt = Stack(eHs, 1, 200 * 0.2f);
	Stack(eHs, 10, 200 * 0.3f);
	RpOpen(hs, tgt);
	Check(N(g_rpr, "_rows") == 10 && RF(6, "_has") == 1, "scroll: 10 rows, 7 shown");
	ScriptSetF(g_rpr, "_top", 99);
	RpOp(5);
	Check(N(g_rpr, "_top") == 3, "scroll: stops at 10 - 7", Fmt("%g", N(g_rpr, "_top")));
	ScriptSetF(g_rpr, "_ck", 6);
	RpOp(4);
	Check(RF(6, "_sel") == 1 && N(g_rpr, "_n") == 1, "scroll: the 10th row picked through the shown row 6");

	// ======================================================== WEAPON MODS
	ResetInv();
	uint8_t *s10 = Weap("Silenced 10mm Pistol", 200, 90, 30, 12, 0.55f, 3.5f);
	uint8_t *mExt = Form(0x67, "Silenced 10mm Pistol Extended Magazines", 75, 0);
	uint8_t *mLas = Form(0x67, "10mm Laser Sight", 65, 0);
	uint8_t *mTrg = Form(0x67, "Fast Trigger", 75, 0);
	g_texts[mExt + 0x74] = "Increases the magazine size of the pistol. A much longer text that goes on and on about how good the mod is for the gun and more.";
	g_texts[mLas + 0x74] = "Tighter spread.";
	g_texts[mTrg + 0x74] = "Fires faster.";
	SetSlot(s10, 0, mExt, 2, 4);
	SetSlot(s10, 1, mLas, 3, 0.2f);
	SetSlot(s10, 2, mTrg, 8, 0.5f);
	uint8_t *eS = Entry(s10, 2);
	uint8_t *sw = Stack(eS, 2, 90 * 0.701f, 1);		// 2 copies, extended mags fitted
	Entry(mLas, 1);
	MdOp(1, Ref(s10, sw));
	MdOp(3);
	Check(N(g_mdf, "_ok") == 1 && N(g_mdf, "_sel") == -1, "mods: started, nothing picked");
	Check(N(P(g_mdf, "C0"), "_st") == 2 && N(P(g_mdf, "C1"), "_st") == 1 && N(P(g_mdf, "C2"), "_st") == 0, "mods: FITTED / HAVE ONE / NOT CARRIED");
	Check(Txt(P(g_mdf, "C0/N")) == "Extended Magazines", "mods: the short name", Txt(P(g_mdf, "C0/N")));
	std::string dd = Txt(P(g_mdf, "C0/D"));
	Check(dd.size() > 2 && dd.compare(dd.size() - 2, 2, "..") == 0 && dd.compare(dd.size() - 3, 3, "...") != 0, "mods: long words cut with ..", dd);
	Check(Txt(P(g_mdf, "Sk")) == "1 OF 3 FITTED", "mods: 1 of 3", Txt(P(g_mdf, "Sk")));
	Check(Txt(P(g_mdf, "V1/N")) == "16", "mods: magazine with the fitted mod 12 + 4", Txt(P(g_mdf, "V1/N")));
	ScriptSetF(g_mdf, "_ck", 2);
	MdOp(4);
	Check(N(g_mdf, "_sel") == -1 && N(g_mdf, "_ckr") == 0, "mods: a mod not carried cannot be picked");
	ScriptSetF(g_mdf, "_ck", 1);
	MdOp(4);
	Check(N(g_mdf, "_sel") == 1 && N(P(g_mdf, "Go"), "_act") == 1, "mods: laser picked");
	Check(Txt(P(g_mdf, "V2/N")) == "0.55" && Txt(P(g_mdf, "V2/A")) == "0.35" && N(P(g_mdf, "V2"), "_up") == 1, "mods: spread 0.55 -> 0.35",
		Txt(P(g_mdf, "V2/N")) + " " + Txt(P(g_mdf, "V2/A")));
	Check(N(P(g_mdf, "V5"), "_up") == 0 && Txt(P(g_mdf, "V5/L")) == "FIRE RATE" && Txt(P(g_mdf, "V5/N")) == "2.5",
		"mods: fire rate 2.5 a second, unchanged", Txt(P(g_mdf, "V5/N")));
	Check(Txt(P(g_mdf, "C1/N")) == "Laser Sight", "mods: shared words go wherever they stand in the weapon's name", Txt(P(g_mdf, "C1/N")));
	Check(Txt(P(g_mdf, "Pa")) == "Weapons > Pistols", "mods: the kind line as INSPECT", Txt(P(g_mdf, "Pa")));
	Check(BnShortName("Pistol", "10mm Pistol") == "Pistol" && BnShortName("Fast Trigger", "10mm Pistol") == "Fast Trigger",
		"mods: one word stays, other names kept");
	Check(Near(BnWeapNums(s10, 4, 1).rate, 2.5f * 1.5f), "mods: a fire-rate mod +0.5 on animAttackMult 1 -> x1.5",
		Fmt("%g", BnWeapNums(s10, 4, 1).rate));
	if (dumpDir) Dump(g_mdf, "Mdf", std::string(dumpDir) + "/bench_mods.json");
	g_bnEv.clear();
	MdOp(6);
	Check(N(g_mdf, "_snd") == 1 && N(g_mdf, "_worn") == 0, "mods: fitted");
	Check(Evs2() == "dup,mod2,stat33,remove 10mm Laser Sight,", "mods: split, flag, stat, mod removed", Evs2());
	Check(BnCount(sw) == 1 && BnModFlags(g_md.xl) == 3 && BnModFlags(sw) == 1, "mods: only the one copy got the laser");
	Check(N(P(g_mdf, "C1"), "_st") == 2 && Txt(P(g_mdf, "Sk")) == "2 OF 3 FITTED", "mods: card says FITTED");
	// safety: the flag did not stick -> refused, the mod stays
	{
		ResetInv();
		uint8_t *e2 = Entry(s10, 1);
		uint8_t *s2 = Stack(e2, 1, 90 * 0.5f);
		uint8_t *eL = Entry(mLas, 1);
		MdOp(1, Ref(s10, s2));
		MdOp(3);
		ScriptSetF(g_mdf, "_ck", 1);
		MdOp(4);
		g_bnEv.clear();
		g_failMod = true;
		int k0 = g_marks;
		MdOp(6);
		g_failMod = false;
		Check(*(int32_t *)(eL + 4) == 1 && Evs2().find("remove") == std::string::npos && g_marks == k0 && N(g_mdf, "_snd") != 1,
			"safety: fit refused when the flag did not stick, the mod stays", Evs2());
		ScriptSetF(g_mdf, "_ck", 1);
		MdOp(4);
		MdOp(6);
		Check(*(int32_t *)(eL + 4) == 0 && BnModFlags(s2) == 2 && g_marks == k0 + 1, "safety: then fitted, inventory marked");
	}
	// the health mod on a worn copy without a health block; every effect type has words
	uint8_t *mHp = Form(0x67, "Reinforced Parts", 50, 0);
	SetSlot(s10, 2, mHp, 10, 50);
	ResetInv();
	eS = Entry(s10, 1);
	uint8_t *wn = Stack(eS, 1, -1, 0, true);
	Entry(mHp, 1);
	MdOp(1, Ref(s10, wn));
	ScriptSetF(g_mdf, "_ck", 2);
	MdOp(4);
	Check(Txt(P(g_mdf, "V5/L")) == "HIT POINTS" && Txt(P(g_mdf, "V5/N")) == "90" && Txt(P(g_mdf, "V5/A")) == "140", "mods: hit points 90 -> 140",
		Txt(P(g_mdf, "V5/N")) + " " + Txt(P(g_mdf, "V5/A")));
	MdOp(6);
	Check(N(g_mdf, "_worn") == 1 && Near(BnHp(s10, wn), 140) && Near(BnPct(s10, wn), 100), "mods: worn copy, full health + 50 = 140 of 140",
		Fmt("%g", BnHp(s10, wn)));
	for (int e = 1; e <= 15; e++)
	{
		SetSlot(s10, 0, mExt, e, 2, 1.5f);
		std::string l = BnEffLine(s10, e);
		bool none = e == 5 || e == 7 || e == 15;
		Check(none ? l == " " : (l.size() > 2 && l.find("nan") == std::string::npos), Fmt("mods: effect %d has words", e).c_str(), l);
	}
	// a weapon without mod slots: no cards
	MdOp(1, Ref(pis, nullptr));
	MdOp(3);
	Check(N(g_mdf, "_sel") == -1 && N(P(g_mdf, "C0"), "_has") == 0, "mods: no slots, no cards");

	// ======================================================== DROP...: n of one stack as one pile, never a worn one
	void *qty = Kid(g_rpr ? ((Tile *)g_rpr)->parent : nullptr, "Qty");
	Check(qty != nullptr, "drop: the look has Qty");
	if (qty)
	{
		uint8_t *band = Form(0x2F, "Bandage", 2, 0);
		ResetInv();
		uint8_t *eB = Entry(band, 19);
		uint8_t *sb = Stack(eB, 7, -1);
		ScriptSetF(qty, "_dd", 0);
		ScriptSetF(qty, "_dn", 5);
		ScriptSetF(qty, "_op", 6);
		BenchEvent(Ref(band, sb), nullptr);
		Check(Evs2() == "drop 5 Bandage owner kept," && N(qty, "_dd") == 5 && BnCount(sb) == 2 && *(int32_t *)(eB + 4) == 14,
			"drop: 5 of a 7 stack in one call, owner kept", Evs2());
		g_bnEv.clear();
		ScriptSetF(qty, "_dn", 9);
		ScriptSetF(qty, "_op", 6);
		BenchEvent(Ref(band, sb), nullptr);
		Check(Evs2() == "drop 2 Bandage owner kept," && N(qty, "_dd") == 7, "drop: clamped to what the stack holds", Evs2());
		g_bnEv.clear();
		uint8_t *wx = Stack(Entry(s10, 1), 1, 50, 0, true);
		ScriptSetF(qty, "_dn", 1);
		ScriptSetF(qty, "_op", 6);
		BenchEvent(Ref(s10, wx), nullptr);
		Check(g_bnEv.empty() && N(qty, "_dd") == 7, "drop: a worn copy is refused", Evs2());
		g_bnEv.clear();
		ScriptSetF(qty, "_dn", 0);
		ScriptSetF(qty, "_op", 6);
		BenchEvent(Ref(band, nullptr), nullptr);
		Check(g_bnEv.empty(), "drop: 0 does nothing", Evs2());
	}

	// ======================================================== 0.59.2: a long mod name (Bald 2026-12-31, Beretta 92FS:
	// "9mm Pistol Extended Magazines" lay over its words)
	{
		ResetInv();
		uint8_t *bw = Weap("Beretta 92FS", 200, 90, 30, 15, 0.55f, 3.5f);
		uint8_t *mE = Form(0x67, "9mm Pistol Extended Magazines", 75, 0);
		g_texts[mE + 0x74] = "Increases ammunition capacity. A second sentence that would need a second line here.";
		SetSlot(bw, 0, mE, 2, 5);
		uint8_t *eB = Entry(bw, 1);
		uint8_t *bx = Stack(eB, 1, 90, 1);
		MdOp(1, Ref(bw, bx));
		MdOp(3);
		void *c0 = P(g_mdf, "C0");
		std::string nm = Txt(P(c0, "N")), ds = Txt(P(c0, "D"));
		Check(nm == "9mm Pistol Extended Magazines" && N(c0, "_nl") == 2, "mods: one mod - its long name stays whole, two lines", nm);
		Check(TextWide(P(c0, "D"), ds) <= GetV(P(c0, "D"), kTvWrap, 188) * 2 * 0.9f && ds.compare(ds.size() - 2, 2, "..") == 0,
			"mods: under a two-line name the words keep two lines", ds);
		uint8_t *mL = Form(0x67, "9mm Pistol Laser Sight", 65, 0);
		g_texts[mL + 0x74] = "Decreases spread.";
		SetSlot(bw, 1, mL, 3, 0.2f);
		MdOp(1, Ref(bw, bx));
		MdOp(3);
		Check(Txt(P(c0, "N")) == "Extended Magazines" && Txt(P(g_mdf, "C1/N")) == "Laser Sight", "mods: words two mods share at the start go",
			Txt(P(c0, "N")) + " / " + Txt(P(g_mdf, "C1/N")));
		Check(N(c0, "_nl") == 1 && N(P(g_mdf, "C1"), "_nl") == 1, "mods: short names - one line, the words two");
		uint8_t *mX = Form(0x67, "A Very Long Mod Name That Goes On Past Two Whole Lines Of The Card", 65, 0);
		SetSlot(bw, 1, mX, 3, 0.2f);
		MdOp(1, Ref(bw, bx));
		MdOp(3);
		std::string xn = Txt(P(g_mdf, "C1/N"));
		Check(N(P(g_mdf, "C1"), "_nl") == 2 && xn.compare(xn.size() - 2, 2, "..") == 0
			&& TextWide(P(g_mdf, "C1/N"), xn) <= GetV(P(g_mdf, "C1/N"), kTvWrap, 188) * 2 * 0.9f, "mods: a name past two lines ends in ..", xn);
		// Bald's window (2026-12-31 22:02): the Service Pistol of mil.esp, renamed "Beretta 92FS" by Another Millenia's
		// script; its mods and words as his load order has them; none carried, none picked (the dump is for the renders)
		ResetInv();
		// mil.esp's record: value 150, health 160, weight 2.5, damage 18, clip 15, spread 0.35, animAttackMult 1.25,
		// 3.125 shots a second; mods (effect, A, B): 2 / 5 / 3, 11 / 15 / 2, 10 / 75 / 1
		uint8_t *sv = Weap("Beretta 92FS", 150, 160, 18, 15, 0.35f, 2.5f);
		*(float *)(sv + 0x130) = 1.25f;
		*(float *)(sv + 0x14C) = 3.125f;
		uint8_t *m1 = Form(0x67, "9mm Pistol Extended Magazines", 75, 0);
		uint8_t *m2 = Form(0x67, "10mm Pistol Silencer", 100, 0);
		uint8_t *m3 = Form(0x67, "Custom Handgun Parts", 100, 0);
		g_texts[m1 + 0x74] = "Increases ammunition capacity.";
		g_texts[m2 + 0x74] = "Decreases gunshot noise.";
		g_texts[m3 + 0x74] = "Increases condition (+50%).";
		SetSlot(sv, 0, m1, 2, 5);
		SetSlot(sv, 1, m2, 11, 15);
		SetSlot(sv, 2, m3, 10, 75);
		uint8_t *eSv = Entry(sv, 1);
		uint8_t *svx = Stack(eSv, 1, 100);
		MdOp(1, Ref(sv, svx));
		MdOp(3);
		Check(N(g_mdf, "_sel") == -1 && N(P(g_mdf, "C0"), "_has") == 1 && N(P(g_mdf, "C0"), "_nl") == 2
			&& Txt(P(g_mdf, "C0/N")) == "9mm Pistol Extended Magazines" && Txt(P(g_mdf, "C0/D")) == "Increases ammunition capacity.",
			"mods: Bald's Beretta 92FS - the long name on two lines, its words below", Txt(P(g_mdf, "C0/D")));
		if (dumpDir) Dump(g_mdf, "Mdf", std::string(dumpDir) + "/bench_fix_mods.json");
		// the health mod in points, as the engine (GetModdedValue 0x004BCF00: base health + A; ItemModMenu 0x00783AF0:
		// SetExtraHealth(GetHealth() + A)): HIT POINTS +75, 160 -> 235; the copy (100 of 160) gets 175 of 235
		Check(Txt(P(g_mdf, "C2/G")) == "HIT POINTS +75", "mods: Custom Handgun Parts adds 75 points (+50% of 150 base)", Txt(P(g_mdf, "C2/G")));
		Entry(m3, 1);
		MdOp(1, Ref(sv, svx));
		MdOp(3);
		ScriptSetF(g_mdf, "_ck", 2);
		MdOp(4);
		Check(Txt(P(g_mdf, "V5/L")) == "HIT POINTS" && Txt(P(g_mdf, "V5/N")) == "160" && Txt(P(g_mdf, "V5/A")) == "235",
			"mods: HIT POINTS 160 -> 235", Txt(P(g_mdf, "V5/N")) + " -> " + Txt(P(g_mdf, "V5/A")));
		MdOp(6);
		uint8_t *nx = g_md.xl;
		Check(nx && Near(BnHp(sv, nx), 175) && Near(BnMaxHp(sv, BnModFlags(nx)), 235) && Near(BnPct(sv, nx), 175.0f / 235 * 100, 0.01f),
			"mods: fitted - the copy 100 + 75 = 175 of a maximum 235 (74 %), the maximum REPAIR and the card use",
			nx ? Fmt("%g of %g", BnHp(sv, nx), BnMaxHp(sv, BnModFlags(nx))) : "no copy");

		// a REPAIR row of a long name ends before the gain (162 names of his load order ran under "+16%")
		ResetInv();
		uint8_t *cnc = Weap("Cosmic Throwing Knife Spear, Clean, Super-Heated", 500, 200, 60, 6, 1.0f, 8);
		uint8_t *eC = Entry(cnc, 2);
		uint8_t *ct = Stack(eC, 1, 200 * 0.5f);
		Stack(eC, 1, 200 * 0.4f);
		RpOpen(cnc, ct);
		void *r0 = P(g_rpr, "R0");
		std::string rn = Txt(P(r0, "N"));
		float rEnd = GetV(P(r0, "N"), kTvX, 0) + TextWide(P(r0, "N"), rn);
		float gL = GetV(P(r0, "G"), kTvX, 0) - TextWide(P(r0, "G"), "+100%");
		Check(N(r0, "_has") == 1 && rn.compare(rn.size() - 3, 3, "...") == 0 && rEnd <= gL - 8, "repair: a long row name is cut before the gain",
			rn + Fmt("  ends %.0f, gain from %.0f", rEnd, gL));
	}

	// ======================================================== the final pictures: the records of Bald's load order
	// (2026-12-30, profile "M - Vegas Shaders Test"; WEAP DATA / DNAM of the winning override, Vanilla SWEEP.esp;
	// IMOD names from NS.esp; repair list RepairNVHuntingShotgun = Hunting Shotgun only). JIP bEnableFO3Repair is on in
	// his jip_nvse.ini. Repair skill 62 is an example. Runs always; the dumps only with BENCH_DUMP.
	{
		auto real = [](uint8_t *w, int anim, float animMult, float minSp, float sp, float aam, float rate, float shots)
		{
			w[0xF4] = (uint8_t)anim;
			*(float *)(w + 0xF8) = animMult;
			*(float *)(w + 0x104) = minSp;
			*(float *)(w + 0x108) = sp;
			*(float *)(w + 0x130) = aam;
			*(float *)(w + 0x134) = rate;
			*(float *)(w + 0x14C) = shots;
		};
		SetJip(true);
		g_skillV = 62;
		ResetInv();
		uint8_t *rh = Weap("Hunting Shotgun", 380, 200, 77, 5, 1.25f, 7.5f);
		real(rh, 5, 1.0f, 1.25f, 1.25f, 1.5f, 1.0f, 1.6666670f);
		SetSlot(rh, 0, Form(0x67, "Hunting Shotgun Choke", 150, 0), 3, 0.6f);
		SetSlot(rh, 1, Form(0x67, "Hunting Shotgun Long Tube", 175, 0), 2, 3);
		g_equiv[rh] = {};
		uint8_t *eR = Entry(rh, 4);
		uint8_t *rt = Stack(eR, 1, 200 * 0.534f);
		Stack(eR, 2, 200 * 0.41f);
		Stack(eR, 1, 200 * 0.30f);
		RpOpen(rh, rt);
		int i41 = RT(0, "S").find("41%") == 0 ? 0 : 1;
		ScriptSetF(g_rpr, "_ck", (float)i41);
		RpOp(4);
		Check(N(g_rpr, "_rows") == 3 && N(g_rpr, "_n") == 1, "final: Hunting Shotgun, 3 rows (2 x 41 %, 30 %), one picked",
			Fmt("%g", N(g_rpr, "_rows")));
		// the exact case of the first render: 53.4 %, donor 41 %, Repair 62. Stock: (5.34 + .5 + 1.5 * .62 + .05 * 4.1) * 10
		// = 69.75 (+16). JIP bEnableFO3Repair (jip_nvse.dll 0x100109A0, the hook at 0x7B58DB): the skill term takes
		// the limit 77.2 instead of the skill: (5.34 + .5 + 1.5 * .772 + .05 * 4.1) * 10 = 72.03 (+19)
		Check(Near(N(g_rpr, "_aft") * 100, 72.03f, 0.01f) && RT(i41, "G") == "+19%", "final: JIP 53.4 % + 41 % at Repair 62 = 72.03 % (+19)",
			Fmt("%g %s", N(g_rpr, "_aft") * 100, RT(i41, "G").c_str()));
		Check(Near(BnAmount(BnRule{ false, 100, 62 }, 53.4f, 41) , 69.75f, 0.01f), "final: the same case by the stock rule = 69.75 % (+16)",
			Fmt("%g", BnAmount(BnRule{ false, 100, 62 }, 53.4f, 41)));
		if (dumpDir)
			Dump(g_rpr, "Rpr", std::string(dumpDir) + "/bench_final_repair.json");

		ResetInv();
		uint8_t *sp = Weap("Silenced 10mm Pistol", 200, 90, 30, 12, 0.55f, 3.5f);
		real(sp, 3, 0.9f, 0.5f, 0.55f, 0.85f, 1.0f, 2.5f);
		uint8_t *mE = Form(0x67, "10mm Pistol Extended Magazines", 75, 0);
		uint8_t *mL = Form(0x67, "10mm Pistol Laser Sight", 65, 0);
		uint8_t *mF = Form(0x67, "Silenced 10mm Pistol Fast Trigger", 75, 0);
		g_texts[mE + 0x74] = "Increases ammunition capacity.";	// the IMODs' DESC
		g_texts[mL + 0x74] = "Decreases spread.";
		g_texts[mF + 0x74] = "Increases rate of fire.";
		SetSlot(sp, 0, mE, 2, 4);
		SetSlot(sp, 1, mL, 3, 0.2f);
		SetSlot(sp, 2, mF, 8, 0.5f);
		uint8_t *eSp = Entry(sp, 1);
		uint8_t *spx = Stack(eSp, 1, 90 * 0.70f, 1);	// extended magazines fitted
		Entry(mL, 1);
		Entry(mF, 1);
		MdOp(1, Ref(sp, spx));
		MdOp(3);
		ScriptSetF(g_mdf, "_ck", 1);
		MdOp(4);
		Check(Txt(P(g_mdf, "C1/N")) == "Laser Sight" && Txt(P(g_mdf, "C2/N")) == "Fast Trigger" && Txt(P(g_mdf, "V5/N")) == "2.5",
			"final: Silenced 10mm Pistol, short mod names, 2.5 shots a second", Txt(P(g_mdf, "C2/N")) + " " + Txt(P(g_mdf, "V5/N")));
		// 0.59.2: the fire-rate mod's A (0.5) goes onto animAttackMult 0.85: 59 % faster, not "+0.5"
		Check(Txt(P(g_mdf, "C2/G")) == "FIRE RATE +59%", "final: Fast Trigger says +59 %", Txt(P(g_mdf, "C2/G")));
		if (dumpDir)
			Dump(g_mdf, "Mdf", std::string(dumpDir) + "/bench_final_mods.json");
		SetJip(false);
	}
}
