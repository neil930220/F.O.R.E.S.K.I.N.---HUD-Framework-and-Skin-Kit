// O.V.U.M. 0.59: the two bench windows over GEAR - REPAIR (OVUM/P/G/Rpr) and WEAPON MODS (OVUM/P/G/Mdf).
// OVUM:Bench, dispatched by BnRpr.gek / BnMod.gek. The window's _op says what to do (the script sets it, then dispatches):
//   Rpr _op 1  start on the inventory reference it is dispatched on (the copy GearStk.gek found): the target
//           7  start again on the target the last repair left (after a repair the copy has new extra data)
//           2  one stack of the player's that may fit (dispatched on its inventory reference; Rpr _ai = the script's
//              index of its base form in *OVUMBf, _ac = how many it holds)
//           3  build the window      4  pick / unpick shown row _ck      5  scroll to _top      6  REPAIR
//   Mdf _op 1  start on the weapon copy    3 build    4 pick card _ck    6 FIT MOD
//   Qty _op 6  drop _dn pieces of the stack it is dispatched on (one pile; _dd += what went) - DROP...
// The window is written here (texts, traits); the scripts put the pictures (Rpr R<i> _src = index in *OVUMBf, Mdf C<i>
// _k = the weapon's mod slot 1..3) and play the sounds (_snd 1).
// Engine (FNV 1.4.0.525, fnv_decomp, NOTES 0.59):
//   0x0047BB50 IsItemEquivalent(donor, target) cdecl - same form / the target's repair list (runtime FLST) / Jury Rigging
//   0x00648090 ComputeRepairAmount(int skill, float target%, float donor%, int *) cdecl -> percent (stock formula)
//   0x0066EF20 ActorValueOwner::GetActorValueAsInteger(av) thiscall (player + 0xA4)
//   0x004BCF00 TESObjectWEAP::GetModdedValue(bool addHealthMod) thiscall -> max health;  0x004873D0 GetBaseHealth cdecl
//   0x004BCF60 TESObjectWEAP::GetModdedWeaponValue(effect, 0 = A / 1 = B) thiscall
//   0x00647C00 ComputeItemValue(value, condition%) cdecl;  0x00646D00 / 0x00646D40 weapon / armour condition factor
//   0x004BE180 / 0x004BE060 TESObjectARMO damage threshold / armour rating thiscall
//   0x00410360 ExtraDataList(), 0x00412380 DuplicateExtraListForContainer, 0x00419AD0 SetCount, 0x00419970
//   SetExtraHealth, 0x0042E380 SetWeaponModSlot(flag 1/2/4), 0x005AE3D0 BSSimpleList::AddHead, 0x004D5C60
//   IncrementMiscStat (34 Items Repaired, 33 Weapon Mods), TESObjectREFR vtable +0x17C RemoveItem (10 args)
// JIP LN's bEnableFO3Repair (jip_nvse patches_game.h 5434): 0x7B5DAD gets a jump into jip_nvse.dll (DoRepairItemHook);
// then the limit is min(100, fRepairSkillBase*10 + (fRepairSkillMax - fRepairSkillBase)*10 * Repair/100) and the
// amount JIP's GetRepairAmount (below), same-form parts only at or below the target's condition unless it is modded.

#ifndef BENCH_TEST
static bool BnJipHook(uint32_t at)
{
	const uint8_t *p = (const uint8_t *)at;
	if (p[0] != 0xE9) return false;
	uint32_t to = at + 5 + *(const int32_t *)(p + 1);
	HMODULE m = GetModuleHandleA("jip_nvse.dll");
	if (!m) return false;
	const uint8_t *b = (const uint8_t *)m;
	const IMAGE_NT_HEADERS *nt = (const IMAGE_NT_HEADERS *)(b + ((const IMAGE_DOS_HEADER *)b)->e_lfanew);
	return to >= (uint32_t)b && to < (uint32_t)b + nt->OptionalHeader.SizeOfImage;
}
#endif

// ---------------------------------------------------------------- engine calls
static bool BnEquiv(uint8_t *donor, uint8_t *target) { return ((bool (__cdecl *)(void *, void *))0x0047BB50)(donor, target); }
static float BnStockAmount(int skill, float t, float d) { return ((float (__cdecl *)(int, float, float, int *))0x00648090)(skill, t, d, nullptr); }
static int BnSkill() { uint8_t *pc = Player(); return pc ? ((int (__thiscall *)(void *, int))0x0066EF20)(pc + 0xA4, 39) : 0; }
static float BnWpnValue(uint8_t *w, int eff, int ab) { return ((float (__thiscall *)(void *, int, uint8_t))0x004BCF60)(w, eff, (uint8_t)ab); }
static float BnItemValue(float v, float pct) { return ((float (__cdecl *)(float, float))0x00647C00)(v, pct); }
static float BnWpnCond(float c) { return ((float (__cdecl *)(float))0x00646D00)(c); }
static float BnArmCond(float c) { return ((float (__cdecl *)(float))0x00646D40)(c); }
static float BnArmDT(uint8_t *a) { return ((float (__thiscall *)(void *))0x004BE180)(a); }
static float BnArmDR(uint8_t *a) { return ((float (__thiscall *)(void *))0x004BE060)(a); }
static void BnSetCount(uint8_t *xl, int n) { ((void (__thiscall *)(void *, short))0x00419AD0)(xl, (short)n); }
static void BnSetHealth(uint8_t *xl, float h) { ((void (__thiscall *)(void *, float))0x00419970)(xl, h); }
static void BnSetModFlag(uint8_t *xl, int f) { ((void (__thiscall *)(void *, uint8_t))0x0042E380)(xl, (uint8_t)f); }
static void BnMiscStat(int i) { ((void (__cdecl *)(int))0x004D5C60)(i); }
static void BnRemoveOne(uint8_t *form, uint8_t *xl)
{
	uint8_t *pc = Player();
	if (!pc || !form) return;
	typedef void *(__thiscall *RemoveFn)(void *, void *, void *, int, bool, void *, void *, int, bool, bool, bool);
	((RemoveFn)(*(uint32_t **)pc)[0x17C / 4])(pc, form, xl, 1, false, nullptr, nullptr, 0, false, true, false);
}

// 0.59 DROP...: n pieces of one stack out as one pile, the way the stock drop does it (InventoryMenu::Select 0x00780140
// -> DropInventoryItem 0x00780C50 -> Actor_DropObject 0x008929A0 -> RemoveItem vtable +0x17C with drop = 1 and the
// stack's own extra data): PlaceObject makes ONE reference with the count, the extra data copied (owner kept)
static void BnDropN(uint8_t *form, uint8_t *xl, int n)
{
	uint8_t *pc = Player();
	if (!pc || !form || n < 1) return;
	typedef void *(__thiscall *DropFn)(void *, void *, void *, int, bool, bool, void *, void *, void *, bool, bool);
	((DropFn)(*(uint32_t **)pc)[0x17C / 4])(pc, form, xl, n, true, true, nullptr, nullptr, nullptr, true, false);
}

// ---------------------------------------------------------------- the player's inventory (ExtraContainerChanges)
static uint8_t **BnObjs()
{
	uint8_t *pc = Player();
	uint8_t *cc = pc ? XdGet(pc + 0x44, 0x15) : nullptr;
	uint8_t *ch = cc ? *(uint8_t **)(cc + 0x0C) : nullptr;
	return ch ? *(uint8_t ***)ch : nullptr;
}
static uint8_t *BnEntry(uint8_t *form)
{
	for (uint8_t **nd = BnObjs(); nd && form; nd = (uint8_t **)nd[1])
		if (nd[0] && *(uint8_t **)(nd[0] + 8) == form) return nd[0];
	return nullptr;
}
static bool BnHasXl(uint8_t *en, uint8_t *xl)
{
	for (uint8_t **x = en ? *(uint8_t ***)en : nullptr; x && xl; x = (uint8_t **)x[1])
		if (x[0] == xl) return true;
	return false;
}
// the stack's extra data list from an inventory reference (+0x20 base, +0x48 the stack's first block, as OVUM:Hotkey)
static uint8_t *BnXlOfRef(uint8_t *ref, uint8_t **form)
{
	*form = ref ? *(uint8_t **)(ref + 0x20) : nullptr;
	uint8_t *first = ref ? *(uint8_t **)(ref + 0x48) : nullptr;
	uint8_t *en = BnEntry(*form);
	if (!first || !en) return nullptr;
	for (uint8_t **x = *(uint8_t ***)en; x; x = (uint8_t **)x[1])
		if (x[0] && *(uint8_t **)(x[0] + 4) == first) return x[0];
	return nullptr;
}
static int BnCount(uint8_t *xl) { uint8_t *b = XdGet(xl, 0x24); return b ? *(int16_t *)(b + 0x0C) : 1; }
static int BnModFlags(uint8_t *xl) { uint8_t *b = XdGet(xl, 0x8D); return b ? b[0x0C] : 0; }
static bool BnWorn(uint8_t *xl) { return XdGet(xl, 0x16) || XdGet(xl, 0x17); }
static int BnKey(uint8_t *xl) { uint8_t *b = XdGet(xl, 0x4A); return b ? b[0x0C] + 1 : 0; }
static bool BnIsWeap(uint8_t *f) { return f && f[4] == 0x28; }
static bool BnIsArmo(uint8_t *f) { return f && f[4] == 0x18; }
static uint32_t BnEffect(uint8_t *w, int slot) { return *(uint32_t *)(w + 0x180 + 4 * slot); }
static uint8_t *BnModItem(uint8_t *w, int slot) { return *(uint8_t **)(w + 0x350 + 4 * slot); }
static bool BnHasEffect(uint8_t *w, int flags, uint32_t eff)
{
	for (int k = 0; k < 3; k++)
		if ((flags & (1 << k)) && BnEffect(w, k) == eff) return true;
	return false;
}
static float BnMaxHp(uint8_t *f, int flags)
{
	if (BnIsWeap(f)) return (float)((int (__thiscall *)(void *, bool))0x004BCF00)(f, BnHasEffect(f, flags, 10));
	return (float)((uint32_t (__cdecl *)(void *))0x004873D0)(f);
}
static float BnHp(uint8_t *f, uint8_t *xl)
{
	uint8_t *b = XdGet(xl, 0x25);
	return b ? *(float *)(b + 0x0C) : BnMaxHp(f, BnModFlags(xl));
}
// condition in percent, as InventoryChanges' GetHealthPercent 0x004BCDB0: min(1, health / max) * 100
static float BnPct(uint8_t *f, uint8_t *xl)
{
	float mx = BnMaxHp(f, BnModFlags(xl));
	if (mx <= 0) return 100;
	float r = BnHp(f, xl) / mx;
	return (r < 1 ? r : 1) * 100.0f;
}
static int BnValueOf(uint8_t *f) { return *(int32_t *)(f + (BnIsWeap(f) || BnIsArmo(f) ? 0x88 : 0x80)); }
// the value of one copy (GetStackRecordValue 0x004BD400: ComputeItemValue(value, condition) + the fitted mods' values)
static float BnCopyValue(uint8_t *f, int flags, float pct)
{
	float v = BnItemValue((float)BnValueOf(f), pct);
	if (BnIsWeap(f))
		for (int k = 0; k < 3; k++)
			if ((flags & (1 << k)) && BnModItem(f, k)) v += (float)*(int32_t *)(BnModItem(f, k) + 0x80);
	return floorf(v * 10 + 0.5f) / 10;
}
static std::string BnName(uint8_t *f) { return f ? StrOf(f + 0x34) : ""; }
// 0.59: the kind line as INSPECT writes it (GearIsp.gek: weapon type +0xF4, apparel slots ARMO +0x74), in capitals
static std::string BnPath(uint8_t *f)
{
	// GearIsp.gek's words, letter for letter (INSPECT's path line): the engine has no shotgun class - a Hunting Shotgun
	// is a two-hand rifle (type 5) there too
	if (BnIsWeap(f))
	{
		static const char *t[] = { "Unarmed", "Melee", "Melee", "Pistols", "Energy pistols", "Rifles", "Automatic rifles",
			"Energy rifles", "Big guns", "Launchers" };
		int k = f[0xF4];
		return std::string("Weapons > ") + (k <= 9 ? t[k] : k == 13 ? "Throwing" : "Explosives");
	}
	uint32_t m = *(uint32_t *)(f + 0x74);
	const char *a = "Accessories";
	if (m & 4) a = "Body";
	else if (m & (1 | 1024 | 512)) a = "Headgear";
	else if (m & 2048) a = "Eyewear";
	else if (m & 16384) a = "Masks";
	return std::string("Apparel > ") + a;
}
static int BnCarried(uint8_t *form)
{
	uint8_t *en = BnEntry(form);
	if (!en) return 0;
	return *(int32_t *)(en + 4);
}
// the inventory goes into the save, as OVUM:Hotkey marks it after it adds extra data (0x0084A690, flag 0x20)
static void BnMarkInv()
{
	uint8_t *pc = Player();
	if (!pc) return;
	((void (__thiscall *)(void *, void *, uint32_t, uint32_t))0x0084A690)(*(void **)0x011DDF38, pc, 0x20, 0);
}
static uint8_t *BnNewXl()
{
	uint8_t *n = (uint8_t *)GameAlloc(0x20);
	((void (__thiscall *)(void *))0x00410360)(n);
	return n;
}
// one copy of the stack xl made a stack of its own (ApplyRepair 0x007B5D80 / ItemModItem 0x00783AF0, count > 1): a copy
// of the list, count 1, put at the head of the entry's list; the old stack keeps one less
static uint8_t *BnSplit(uint8_t *en, uint8_t *xl)
{
	int n = BnCount(xl);
	if (n <= 1) return xl;
	uint8_t *c = BnNewXl();
	((void (__thiscall *)(void *, void *))0x00412380)(c, xl);
	BnSetCount(c, 1);
	BnSetCount(xl, n - 1);
	((void (__thiscall *)(void *, uint8_t **))0x005AE3D0)(*(void **)en, &c);
	return c;
}
// a copy without any extra data gets a list of its own (as OVUM:Hotkey 0.48)
static uint8_t *BnOwnXl(uint8_t *en)
{
	uint8_t *xl = BnNewXl();
	uint8_t **xs = *(uint8_t ***)en;
	if (!xs)
	{
		xs = (uint8_t **)GameAlloc(8);
		xs[0] = xs[1] = nullptr;
		*(uint8_t ***)en = xs;
	}
	if (xs[0]) ((void (__thiscall *)(void *, uint8_t **))0x005AE3D0)(xs, &xl);
	else xs[0] = xl;
	return xl;
}

// ---------------------------------------------------------------- REPAIR
struct BnCand { uint8_t *form, *xl; int count, src; };
struct BnRow { uint8_t *form, *xl; int idx, src, key; float pct; bool same; };
static struct
{
	uint8_t *form = nullptr, *xl = nullptr;		// the copy being repaired
	std::vector<BnCand> cands;
	std::vector<BnRow> rows;
	std::vector<std::pair<uint8_t *, int>> picks;	// (stack, copy) in pick order
	int top = 0;
	bool jip = false, jipLogged = false;
} g_rp;
struct BnRule { bool jip; float cap, skill; };
static float G4(uint32_t at) { return *(float *)at; }
static BnRule BnRepairRule()
{
	BnRule r;
#ifndef BENCH_TEST
	r.jip = BnJipHook(0x007B5DAD);
#else
	r.jip = *(uint8_t *)0x007B5DAD == 0xE9;
#endif
	r.skill = (float)BnSkill();
	if (r.skill < 0) r.skill = 0;
	r.cap = 100;
	if (r.jip)
	{
		float base = G4(0x011D0FF4) * 10, top = G4(0x011D0190) * 10;	// fRepairSkillBase, fRepairSkillMax
		r.cap = base + (top - base) * r.skill / 100;
		if (r.cap > 100) r.cap = 100;
	}
	return r;
}
// the condition (percent) one part takes the target to
static float BnAmount(const BnRule &r, float t, float d)
{
	if (!r.jip)
	{
		float a = BnStockAmount((int)r.skill, t, d);
		return a < 100 ? a : 100;
	}
	// JIP GetRepairAmount: a = t / 10, b = d / 10, (max + fRepairMin + min * fRepairScavengeMult + (fRepairMax -
	// fRepairMin) * limit / 100) * 10, at most the limit
	float a = t / 10, b = d / 10, mn = G4(0x011D0884), mx = G4(0x011CFFA4);
	float v = ((a > b ? a : b) + mn + (a < b ? a : b) * G4(0x011D074C) + (mx - mn) * r.cap / 100) * 10;
	return v < r.cap ? v : r.cap;
}
static void BnLog1(const BnRule &r)
{
	if (g_rp.jipLogged) return;
	g_rp.jipLogged = true;
	Log("bench: repair rule %s (0x7B5DAD %02X), Repair %g, limit %g%%", r.jip ? "JIP bEnableFO3Repair" : "stock",
		*(uint8_t *)0x007B5DAD, r.skill, r.cap);
}
// every copy that may be used up for the target, as the stock list makes it (PopulateRepairMenu 0x007B6AA0 with
// FilterInventoryChanges 0x004D4BD0): equivalent; the target's own form below 100 % (ceil); never the target copy itself.
// O.V.U.M. also leaves out worn and modded copies of every form (the stock list only those of the target's form).
static void BnRepairRows(const BnRule &r)
{
	g_rp.rows.clear();
	uint8_t *ten = BnEntry(g_rp.form);
	float tp = g_rp.xl ? BnPct(g_rp.form, g_rp.xl) : 100;
	bool tmod = g_rp.xl && BnModFlags(g_rp.xl);
	for (auto &c : g_rp.cands)
	{
		if (!c.form || !BnEquiv(c.form, g_rp.form)) continue;
		uint8_t *en = BnEntry(c.form);
		if (!en || (c.xl && !BnHasXl(en, c.xl))) continue;
		if (c.xl && (BnWorn(c.xl) || BnModFlags(c.xl))) continue;
		bool same = c.form == g_rp.form;
		float p = c.xl ? BnPct(c.form, c.xl) : 100;
		if (same && ceilf(p) >= 100) continue;
		if (same && r.jip && !tmod && p > tp) continue;	// JIP PopulateRepairListHook
		int n = c.xl ? BnCount(c.xl) : c.count;
		for (int i = 0; i < n && g_rp.rows.size() < 200; i++)
		{
			if (c.xl && c.xl == g_rp.xl && i == 0) continue;	// the target copy
			g_rp.rows.push_back({ c.form, c.xl, i, c.src, c.xl ? BnKey(c.xl) : 0, p, same });
		}
	}
	(void)ten;
	// best first: the most it adds now, then the form's own, then less value lost
	std::stable_sort(g_rp.rows.begin(), g_rp.rows.end(), [&](const BnRow &a, const BnRow &b) {
		float ga = BnAmount(r, tp, a.pct), gb = BnAmount(r, tp, b.pct);
		if (fabsf(ga - gb) > 0.01f) return ga > gb;
		return a.pct < b.pct;
	});
}
static int BnPickAt(uint8_t *xl, int idx)
{
	for (size_t i = 0; i < g_rp.picks.size(); i++)
		if (g_rp.picks[i].first == xl && g_rp.picks[i].second == idx) return (int)i;
	return -1;
}
static const BnRow *BnRowOf(uint8_t *xl, int idx)
{
	for (auto &w : g_rp.rows) if (w.xl == xl && w.idx == idx) return &w;
	return nullptr;
}
// the condition after each pick, in pick order (chain[0] = now)
static std::vector<float> BnChain(const BnRule &r)
{
	std::vector<float> ch;
	ch.push_back(g_rp.xl ? BnPct(g_rp.form, g_rp.xl) : 100);
	for (auto &p : g_rp.picks)
	{
		const BnRow *w = BnRowOf(p.first, p.second);
		float t = ch.back();
		ch.push_back(w ? BnAmount(r, t, w->pct) : t);
	}
	return ch;
}
static std::string Fmt(const char *f, ...)
{
	char b[512];
	va_list a;
	va_start(a, f);
	vsnprintf(b, sizeof b, f, a);
	va_end(a);
	return b;
}
static std::string BnNum(float v) { return fabsf(v) >= 10 || v == floorf(v) ? Fmt("%.0f", v) : Fmt("%.1f", v); }
static void BnRepairWrite()
{
	void *w = Kid(Page("G"), "Rpr");
	if (!w) return;
	BnRule r = BnRepairRule();
	BnLog1(r);
	// picks whose copy is gone (or that no longer fit) go
	for (size_t i = 0; i < g_rp.picks.size();)
		if (!BnRowOf(g_rp.picks[i].first, g_rp.picks[i].second)) g_rp.picks.erase(g_rp.picks.begin() + i); else i++;
	std::vector<float> ch = BnChain(r);
	float now = ch.front(), aft = ch.back();
	uint8_t *f = g_rp.form;
	std::string nm = BnName(f);
	SetText(Kid(w, "N"), " ");
	SetText(Kid(w, "Nm"), nm.c_str());
	SetText(Kid(w, "Pa"), BnPath(f).c_str());
	SetF(w, "_now", now / 100);
	SetF(w, "_aft", aft / 100);
	SetF(w, "_cap", r.cap / 100);
	SetText(Kid(w, "Cx"), r.jip ? Fmt("MAX %.0f%%", floorf(r.cap + 0.5f)).c_str() : " ");
	SetText(Kid(w, "Cn"), Fmt("%.0f%%", floorf(now + 0.5f)).c_str());
	SetText(Kid(w, "Ca"), g_rp.picks.empty() ? " " : Fmt("%.0f%%", floorf(aft + 0.5f)).c_str());
	// what changes with it: hit points, damage or DT, value
	int fl = g_rp.xl ? BnModFlags(g_rp.xl) : 0;
	float mx = BnMaxHp(f, fl);
	struct K { const char *ic, *lab; std::string a, b; };
	std::vector<K> ks;
	ks.push_back({ "st_cnd", "HIT POINTS", Fmt("%.0f", floorf(now * mx / 100 + 0.5f)), Fmt("%.0f", floorf(aft * mx / 100 + 0.5f)) });
	if (BnIsWeap(f))
	{
		float d = (float)*(uint16_t *)(f + 0xA0);
		if (BnHasEffect(f, fl, 1)) d += BnWpnValue(f, 1, 0);
		ks.push_back({ "st_dmg", "DAMAGE", BnNum(d * BnWpnCond(now / 100)), BnNum(d * BnWpnCond(aft / 100)) });
	}
	else
	{
		float dt = BnArmDT(f);
		ks.push_back({ "st_shield", "DT", BnNum(dt * BnArmCond(now / 100)), BnNum(dt * BnArmCond(aft / 100)) });
		float dr = BnArmDR(f);
		if (dr > 0) ks.push_back({ "st_shield", "DR", BnNum(dr * BnArmCond(now / 100)), BnNum(dr * BnArmCond(aft / 100)) });
	}
	ks.push_back({ "cur", "VALUE", BnNum(BnCopyValue(f, fl, now)), BnNum(BnCopyValue(f, fl, aft)) });
	for (int i = 0; i < 4; i++)
	{
		void *k = Kid(w, Fmt("K%d", i).c_str());
		if (!k) continue;
		bool has = i < (int)ks.size();
		SetF(k, "_has", has ? 1.0f : 0.0f);
		if (!has) continue;
		bool up = !g_rp.picks.empty() && ks[i].a != ks[i].b;
		SetF(k, "_up", up ? 1.0f : 0.0f);
		SetFile(Kid(k, "Ic"), Fmt("FORESKIN\\Addons\\OVUM\\bank\\%s.dds", ks[i].ic).c_str());
		SetText(Kid(k, "L"), ks[i].lab);
		SetText(Kid(k, "V"), ks[i].a.c_str());
		SetText(Kid(k, "A"), (up ? ks[i].b : ks[i].a).c_str());
	}
	// the list
	int n = (int)g_rp.rows.size();
	int maxTop = n > 7 ? n - 7 : 0;
	if (g_rp.top > maxTop) g_rp.top = maxTop;
	if (g_rp.top < 0) g_rp.top = 0;
	SetF(w, "_top", (float)g_rp.top);
	SetF(w, "_rows", (float)n);
	SetF(w, "_n", n ? (float)g_rp.picks.size() : -1.0f);
	SetText(Kid(w, "Ct"), n ? Fmt("%d THAT FIT", n).c_str() : " ");
	for (int i = 0; i < 7; i++)
	{
		void *t = Kid(w, Fmt("R%d", i).c_str());
		if (!t) continue;
		int j = g_rp.top + i;
		SetF(t, "_has", j < n ? 1.0f : 0.0f);
		if (j >= n) continue;
		const BnRow &row = g_rp.rows[j];
		int at = BnPickAt(row.xl, row.idx);
		float gain;
		if (at >= 0) gain = ch[at + 1] - ch[at];
		else gain = BnAmount(r, aft, row.pct) - aft;
		bool dim = at < 0 && gain < 0.5f;
		SetF(t, "_sel", at >= 0 ? 1.0f : 0.0f);
		SetF(t, "_dim", dim ? 1.0f : 0.0f);
		SetF(t, "_src", (float)row.src);
		// 0.59.2: the name ends before the widest gain ("+100%") - 162 names of Bald's load order ran under it
		void *nt = Kid(t, "N"), *gt = Kid(t, "G");
		float nroom = GetV(gt, kTvX, 390) - TextWide(gt, "+100%") - 8 - GetV(nt, kTvX, 96);
		SetText(nt, FitText(nt, BnName(row.form), nroom).c_str());
		std::string s = Fmt("%.0f%%   VALUE %s", floorf(row.pct + 0.5f), BnNum(BnCopyValue(row.form, 0, row.pct)).c_str());
		if (row.key) s += Fmt("   ON KEY %d", row.key);
		SetText(Kid(t, "S"), s.c_str());
		SetText(Kid(t, "G"), Fmt("+%.0f%%", floorf((gain > 0 ? gain : 0) + 0.5f)).c_str());
	}
	SetText(Kid(w, "Sk"), Fmt("REPAIR SKILL %.0f", r.skill).c_str());
	int np = (int)g_rp.picks.size();
	std::string us;
	if (!n) us = " ";
	else if (now >= r.cap - 0.05f) us = r.jip ? "YOUR REPAIR SKILL TAKES IT NO FURTHER" : "IT IS IN FULL CONDITION";
	else if (!np) us = "PICK WHAT TO USE UP";
	else us = np == 1 ? "1 ITEM WILL BE USED UP" : Fmt("%d ITEMS WILL BE USED UP", np);
	SetText(Kid(w, "Us"), us.c_str());
	void *go = Kid(w, "Go");
	SetF(go, "_act", np && aft > now + 0.05f ? 1.0f : 0.0f);
	SetText(Kid(go, "L"), "REPAIR");
}
// REPAIR: each part in pick order on the copy (ApplyRepair 0x007B5D80 without its menu: amount, max health, the copy
// split off a stack, its health, Items Repaired), then the part removed (HandleRepairMenuAction 0x007B5B40 case 14)
static int BnRepairDo()
{
	BnRule r = BnRepairRule();
	int used = 0;
	auto picks = g_rp.picks;
	for (auto &p : picks)
	{
		uint8_t *en = BnEntry(g_rp.form);
		if (!en || !g_rp.xl || !BnHasXl(en, g_rp.xl)) { Log("bench: repair stopped - the copy is gone"); break; }
		const BnRow *w = BnRowOf(p.first, p.second);
		if (!w) continue;
		uint8_t *df = w->form, *dx = w->xl;
		float dp = w->pct;
		uint8_t *den = BnEntry(df);
		if (!den || (dx && !BnHasXl(den, dx))) { Log("bench: part %s gone, skipped", BnName(df).c_str()); continue; }
		float t = BnPct(g_rp.form, g_rp.xl);
		float a = BnAmount(r, t, dp);
		if (a <= t + 0.001f) { Log("bench: %s adds nothing at %.1f%%, kept", BnName(df).c_str(), t); continue; }
		float mx = BnMaxHp(g_rp.form, BnModFlags(g_rp.xl));
		float hp = (a / 100 < 1 ? a / 100 : 1) * mx;
		g_rp.xl = BnSplit(en, g_rp.xl);
		BnSetHealth(g_rp.xl, hp);
		// the part leaves the inventory last, and only when the copy really holds the new health
		if (!BnHasXl(en, g_rp.xl) || BnCount(g_rp.xl) != 1 || fabsf(BnHp(g_rp.form, g_rp.xl) - hp) > 0.5f)
		{
			Log("bench: repair refused - the copy did not take %.1f hp (has %.1f), %s kept", hp,
				BnHp(g_rp.form, g_rp.xl), BnName(df).c_str());
			break;
		}
		int dn0 = BnCarried(df);
		BnMiscStat(34);
		BnRemoveOne(df, dx);
		if (BnCarried(df) != dn0 - 1) Log("bench: part %s count %d -> %d (expected one less)", BnName(df).c_str(), dn0, BnCarried(df));
		BnMarkInv();
		used++;
		Log("bench: repaired %s %.1f%% -> %.1f%% (%.1f hp) with %s at %.1f%%", BnName(g_rp.form).c_str(), t, a, hp,
			BnName(df).c_str(), dp);
	}
	g_rp.picks.clear();
	return used;
}

// ---------------------------------------------------------------- WEAPON MODS
static struct
{
	uint8_t *form = nullptr, *xl = nullptr;
	int pick = -1;		// card
	int slots[3] = { 0, 0, 0 }, nCards = 0;
} g_md;
// a mod's words: the effect line on the card and the stat row it changes
struct BnStat { std::string lab, now, aft; };
static std::string BnEffLine(uint8_t *w, int eff)
{
	float a = BnWpnValue(w, eff, 0), b = BnWpnValue(w, eff, 1);
	switch (eff)
	{
	case 1: return Fmt("DAMAGE +%s", BnNum(a).c_str());
	case 2: return Fmt("+%d ROUNDS", (int)(uint8_t)a);
	case 3: return Fmt("SPREAD -%s", BnNum(a).c_str());
	case 4: return Fmt("WEIGHT -%s", BnNum(a).c_str());
	case 6: return Fmt("RECHARGE %s S", BnNum(a).c_str());
	case 8:
	{
		// 0.59.2: A is added to the attack animation's speed (animAttackMult +0x130, 0.5 .. 1.3 in his load order), so
		// "+0.25" was no unit at all: the line says how much faster it fires, as the stat row below works it out
		float am = *(float *)(w + 0x130);
		if (am > 0.0001f) return Fmt("FIRE RATE +%.0f%%", a / am * 100.0f);
		return Fmt("FIRE RATE +%s", BnNum(a).c_str());
	}
	case 9: return Fmt("PROJECTILE SPEED x%s", BnNum(a).c_str());
	case 10: return Fmt("HIT POINTS +%s", BnNum(a).c_str());
	case 11: return "SILENCED";
	case 12: return Fmt("+%d BEAMS", (int)(uint8_t)a) + (b > 0 ? Fmt("  SPREAD x%s", BnNum(b).c_str()) : "");
	case 13: return Fmt("VATS +%d%%", (int)(uint8_t)a);
	case 14: return "SCOPE";
	}
	return " ";
}
// the weapon's numbers with the mod flags fl (the decomp's way per effect, NOTES 0.59)
struct BnW { float dmg, clip, spread, weight, rate, hp, regen, vats, proj, value; bool silent, scope; };
static BnW BnWeapNums(uint8_t *w, int fl, float pct)
{
	BnW n;
	n.dmg = (float)*(uint16_t *)(w + 0xA0) + (BnHasEffect(w, fl, 1) ? BnWpnValue(w, 1, 0) : 0);
	n.clip = (float)w[0xB0] + (BnHasEffect(w, fl, 2) ? (float)(uint8_t)BnWpnValue(w, 2, 0) : 0);
	n.spread = *(float *)(w + 0x108) - (BnHasEffect(w, fl, 3) ? BnWpnValue(w, 3, 0) : 0);
	if (n.spread < 0) n.spread = 0;
	n.weight = *(float *)(w + 0x90) - (BnHasEffect(w, fl, 4) ? BnWpnValue(w, 4, 0) : 0);
	// shots a second: an automatic weapon (DNAM flags1 0x02, +0x100) fires at its Fire Rate (+0x134); every other one at
	// its Attack Shots/Sec (+0x14C, the GECK works it out of the attack animation - the Fire Rate field of a semi-auto
	// is a 1.0 nobody reads: Hunting Shotgun 1.67, Silenced 10mm Pistol 2.5, 10mm Pistol 2.75 in the ESMs). A fire-rate
	// mod raises animAttackMult (+0x130) by A, so the rate goes up in that proportion (not proven in game)
	{
		float am = *(float *)(w + 0x130), fr = *(float *)(w + ((w[0x100] & 2) ? 0x134 : 0x14C));
		n.rate = fr;
		if (BnHasEffect(w, fl, 8) && am > 0.0001f) n.rate = fr * (am + BnWpnValue(w, 8, 0)) / am;
	}
	n.hp = BnMaxHp(w, fl);
	n.regen = *(float *)(w + 0x1A4) + (BnHasEffect(w, fl, 6) ? BnWpnValue(w, 6, 0) : 0);
	n.vats = (float)w[0x11C] + (BnHasEffect(w, fl, 13) ? (float)(uint8_t)BnWpnValue(w, 13, 0) : 0);
	n.proj = w[0x11E] + (BnHasEffect(w, fl, 12) ? (float)(uint8_t)BnWpnValue(w, 12, 0) : 0);
	n.silent = BnHasEffect(w, fl, 11);
	n.scope = BnHasEffect(w, fl, 14);
	n.value = BnCopyValue(w, fl, pct);
	return n;
}
static std::vector<std::string> BnWords(const std::string &s)
{
	std::vector<std::string> ww;
	for (size_t j = 0; j <= s.size();)
	{
		size_t b = s.find(' ', j);
		if (b == std::string::npos) b = s.size();
		if (b > j) ww.push_back(s.substr(j, b - j));
		j = b + 1;
	}
	return ww;
}
static std::string BnShortName(const std::string &mod, const std::string &weap, const std::vector<std::string> &mods = {})
{
	// 0.59: the mod's leading words that stand anywhere in the weapon's name go ("10mm Pistol Extended Magazines" on the
	// 10mm Pistol -> "Extended Magazines", "10mm Laser Sight" on the Silenced 10mm Pistol -> "Laser Sight"); one word stays.
	// 0.59.2: so do the leading words this mod shares with another mod of the weapon ("9mm Pistol Extended Magazines"
	// and "9mm Pistol Laser Sight" on the Beretta 92FS -> "Extended Magazines")
	std::vector<std::string> ww = BnWords(weap), mw = BnWords(mod);
	size_t share = 0;
	for (auto &o : mods)
	{
		if (o == mod) continue;
		std::vector<std::string> ow = BnWords(o);
		size_t n = 0;
		while (n < mw.size() && n < ow.size() && _stricmp(mw[n].c_str(), ow[n].c_str()) == 0) n++;
		if (n > share) share = n;
	}
	size_t i = 0, w = 0;
	while (true)
	{
		size_t a = mod.find(' ', i);
		if (a == std::string::npos) break;
		std::string wm = mod.substr(i, a - i);
		bool in = w < share;
		for (auto &x : ww) if (!wm.empty() && _stricmp(wm.c_str(), x.c_str()) == 0) in = true;
		if (!in) break;
		i = a + 1;
		w++;
	}
	std::string out = mod.substr(i);
	return out.empty() ? mod : out;
}
// a text cut with ".." to lines x room
static std::string BnFitLines(void *t, const std::string &s, float room, int lines)
{
	float all = room * lines * 0.9f;
	if (TextWide(t, s) <= all) return s;
	std::string c = FitText(t, s, all);
	if (c.size() >= 3 && c.compare(c.size() - 3, 3, "...") == 0) c = c.substr(0, c.size() - 1);
	return c;
}
static void BnModWrite()
{
	void *w = Kid(Page("G"), "Mdf");
	if (!w) return;
	uint8_t *f = g_md.form;
	int fl = g_md.xl ? BnModFlags(g_md.xl) : 0;
	float pct = g_md.xl ? BnPct(f, g_md.xl) : 100;
	std::string wn = BnName(f);
	SetText(Kid(w, "N"), " ");
	SetText(Kid(w, "Nm"), wn.c_str());
	SetText(Kid(w, "Pa"), BnPath(g_md.form).c_str());
	g_md.nCards = 0;
	for (int k = 0; k < 3; k++)
		if (BnModItem(f, k)) g_md.slots[g_md.nCards++] = k;
	int fitted = 0;
	std::vector<std::string> names;
	for (int i = 0; i < g_md.nCards; i++) names.push_back(BnName(BnModItem(f, g_md.slots[i])));
	for (int i = 0; i < 3; i++)
	{
		void *c = Kid(w, Fmt("C%d", i).c_str());
		if (!c) continue;
		bool has = i < g_md.nCards;
		SetF(c, "_has", has ? 1.0f : 0.0f);
		if (!has) continue;
		int k = g_md.slots[i];
		uint8_t *m = BnModItem(f, k);
		int st = (fl & (1 << k)) ? 2 : BnCarried(m) > 0 ? 1 : 0;
		if (st == 2) fitted++;
		if (g_md.pick == i && st != 1) g_md.pick = -1;
		SetF(c, "_st", (float)st);
		SetF(c, "_k", (float)(k + 1));
		SetF(c, "_sel", g_md.pick == i ? 1.0f : 0.0f);
		SetText(Kid(c, "Sl"), Fmt("MOD %d", k + 1).c_str());
		// 0.59.2: a name of two lines (at most; then "..") moves the words one line down (_nl, the look); they keep two
		// lines (they end at 99, the rule at 109 - bench_fit.py) - before, a long name ("9mm Pistol Extended Magazines")
		// lay over the words
		void *nt = Kid(c, "N");
		std::string nm = BnShortName(BnName(m), wn, names);
		float nroom = GetV(nt, kTvWrap, 188);
		int nl = TextWide(nt, nm) > nroom * 0.9f ? 2 : 1;
		SetF(c, "_nl", (float)nl);
		SetText(nt, BnFitLines(nt, nm, nroom, 2).c_str());
		const char *d = ((const char *(__thiscall *)(void *, void *, uint32_t))0x00482E90)(m + 0x74, m, 0x43534544);
		std::string ds = d ? d : "";
		void *dt = Kid(c, "D");
		SetText(dt, BnFitLines(dt, ds, GetV(dt, kTvWrap, 188), 2).c_str());
		SetText(Kid(c, "G"), BnEffLine(f, (int)BnEffect(f, k)).c_str());
	}
	if (g_md.pick >= g_md.nCards) g_md.pick = -1;
	SetF(w, "_sel", g_md.nCards ? (float)g_md.pick : -1.0f);
	// the numbers now and with the picked mod
	int after = fl;
	int eff = -1;
	if (g_md.pick >= 0) { after |= 1 << g_md.slots[g_md.pick]; eff = (int)BnEffect(f, g_md.slots[g_md.pick]); }
	BnW a = BnWeapNums(f, fl, pct), b = BnWeapNums(f, after, pct);
	std::vector<BnStat> vs = {
		{ "DAMAGE", BnNum(a.dmg), BnNum(b.dmg) }, { "MAGAZINE", BnNum(a.clip), BnNum(b.clip) },
		{ "SPREAD", Fmt("%.2f", a.spread), Fmt("%.2f", b.spread) }, { "WEIGHT", BnNum(a.weight), BnNum(b.weight) },
		{ "VALUE", BnNum(a.value), BnNum(b.value) } };
	BnStat six = { "FIRE RATE", BnNum(a.rate), BnNum(b.rate) };
	if (eff == 10) six = { "HIT POINTS", BnNum(a.hp), BnNum(b.hp) };
	else if (eff == 6) six = { "RECHARGE S", BnNum(a.regen), BnNum(b.regen) };
	else if (eff == 13) six = { "VATS", Fmt("%.0f%%", a.vats), Fmt("%.0f%%", b.vats) };
	else if (eff == 12) six = { "BEAMS", BnNum(a.proj), BnNum(b.proj) };
	else if (eff == 11) six = { "SILENCED", a.silent ? "YES" : "NO", b.silent ? "YES" : "NO" };
	else if (eff == 14) six = { "SCOPE", a.scope ? "YES" : "NO", b.scope ? "YES" : "NO" };
	else if (eff == 9) six = { "PROJ. SPEED", "x1", Fmt("x%s", BnNum(BnWpnValue(f, 9, 0)).c_str()) };
	vs.push_back(six);
	for (int i = 0; i < 6; i++)
	{
		void *v = Kid(w, Fmt("V%d", i).c_str());
		if (!v) continue;
		SetF(v, "_has", 1);
		bool up = vs[i].now != vs[i].aft;
		SetF(v, "_up", up ? 1.0f : 0.0f);
		SetText(Kid(v, "L"), vs[i].lab.c_str());
		SetText(Kid(v, "N"), vs[i].now.c_str());
		SetText(Kid(v, "A"), up ? vs[i].aft.c_str() : " ");
	}
	SetText(Kid(w, "Sk"), g_md.nCards ? Fmt("%d OF %d FITTED", fitted, g_md.nCards).c_str() : " ");
	std::string us = " ";
	if (g_md.pick >= 0)
	{
		us = "THE MOD IS USED UP - IT CANNOT BE TAKEN OFF AGAIN";
		// effects the engine has no number for: the mod's own words only (equip speed 7, VATS special 15 are in no
		// formula of the decomp; regen per shot 5 uses a fixed count)
		if (eff == 5 || eff == 7 || eff == 15) us = "SEE THE MOD'S OWN WORDS - " + us;
	}
	SetText(Kid(w, "Us"), us.c_str());
	void *go = Kid(w, "Go");
	SetF(go, "_act", g_md.pick >= 0 ? 1.0f : 0.0f);
	SetText(Kid(go, "L"), "FIT MOD");
}
// FIT MOD (ItemModItem 0x00783AF0 + ItemModMenu::HandleSelection 0x007838A0 case 15): one copy split off, its flag,
// the health mod's hit points (A added to its health; a copy without a health block counts as full), Weapon Mods
// stat, the mod removed. The sound and the worn weapon off / on again are the script's (Mdf _snd, _worn).
static bool BnModDo(void *w)
{
	if (g_md.pick < 0 || g_md.pick >= g_md.nCards) return false;
	int k = g_md.slots[g_md.pick], bit = 1 << k;
	uint8_t *f = g_md.form, *m = BnModItem(f, k);
	uint8_t *en = BnEntry(f), *men = BnEntry(m);
	if (!en || !men || BnCarried(m) < 1) { Log("bench: fit refused - weapon or mod gone"); return false; }
	if (g_md.xl && !BnHasXl(en, g_md.xl)) { Log("bench: fit refused - the copy is gone"); return false; }
	if (g_md.xl && (BnModFlags(g_md.xl) & bit)) return false;
	bool worn = g_md.xl && BnWorn(g_md.xl);
	float hp0 = g_md.xl ? BnHp(f, g_md.xl) : BnMaxHp(f, 0);
	uint8_t *xl = g_md.xl ? BnSplit(en, g_md.xl) : BnOwnXl(en);
	BnSetModFlag(xl, bit);
	if (BnEffect(f, k) == 10) BnSetHealth(xl, hp0 + BnWpnValue(f, 10, 0));
	// the mod leaves the inventory last, and only when the copy really carries its flag
	if (!BnHasXl(en, xl) || !(BnModFlags(xl) & bit))
	{
		Log("bench: fit refused - the flag %d did not stick (flags %d), %s kept", bit, BnModFlags(xl), BnName(m).c_str());
		g_md.xl = BnHasXl(en, xl) ? xl : nullptr;
		g_md.pick = -1;
		return false;
	}
	int mn0 = BnCarried(m);
	BnMiscStat(33);
	uint8_t **mx = *(uint8_t ***)men;
	BnRemoveOne(m, mx && mx[0] ? mx[0] : nullptr);
	if (BnCarried(m) != mn0 - 1) Log("bench: mod %s count %d -> %d (expected one less)", BnName(m).c_str(), mn0, BnCarried(m));
	BnMarkInv();
	g_md.xl = xl;
	g_md.pick = -1;
	SetF(w, "_worn", worn ? 1.0f : 0.0f);
	SetF(w, "_hp", BnHp(f, xl));
	SetF(w, "_mf", (float)BnModFlags(xl));
	Log("bench: fitted %s on %s (flags %d, %.1f hp%s)", BnName(m).c_str(), BnName(f).c_str(), BnModFlags(xl), BnHp(f, xl),
		worn ? ", worn" : "");
	return true;
}

static void BenchEvent(void *thisObj, void *)
{
	void *g = Page("G");
	void *rw = Kid(g, "Rpr"), *mw = Kid(g, "Mdf");
	uint8_t *ref = (uint8_t *)thisObj;
	if (ref == Player()) ref = nullptr;
	int rop = rw ? (int)GetF(rw, "_op", 0) : 0, mop = mw ? (int)GetF(mw, "_op", 0) : 0;
	if (rop)
	{
		SetF(rw, "_op", 0);
		if (rop == 1 || rop == 7)
		{
			if (rop == 1)
			{
				uint8_t *form;
				g_rp.xl = BnXlOfRef(ref, &form);
				g_rp.form = form;
				g_rp.top = 0;
			}
			g_rp.cands.clear();
			g_rp.picks.clear();
			g_rp.rows.clear();
			SetF(rw, "_ok", g_rp.form && (BnIsWeap(g_rp.form) || BnIsArmo(g_rp.form)) ? 1.0f : 0.0f);
		}
		else if (rop == 2 && ref)
		{
			uint8_t *form;
			uint8_t *xl = BnXlOfRef(ref, &form);
			g_rp.cands.push_back({ form, xl, (int)GetF(rw, "_ac", 1), (int)GetF(rw, "_ai", 0) });
		}
		else if (rop == 3) { BnRepairRows(BnRepairRule()); BnRepairWrite(); }
		else if (rop == 4)
		{
			int j = g_rp.top + (int)GetF(rw, "_ck", -1);
			if (j >= g_rp.top && j < (int)g_rp.rows.size())
			{
				const BnRow &row = g_rp.rows[j];
				int at = BnPickAt(row.xl, row.idx);
				SetF(rw, "_ckr", 0);
				if (at >= 0)
				{
					g_rp.picks.erase(g_rp.picks.begin() + at);
					SetF(rw, "_ckr", 2);
				}
				else
				{
					BnRule r = BnRepairRule();
					std::vector<float> ch = BnChain(r);
					if (BnAmount(r, ch.back(), row.pct) - ch.back() >= 0.5f)
					{
						g_rp.picks.push_back({ row.xl, row.idx });
						SetF(rw, "_ckr", 1);
					}
				}
			}
			BnRepairWrite();
		}
		else if (rop == 5) { g_rp.top = (int)GetF(rw, "_top", 0); BnRepairWrite(); }
		else if (rop == 6)
		{
			int n = BnRepairDo();
			SetF(rw, "_snd", n > 0 ? 1.0f : 0.0f);
			SetF(rw, "_used", (float)n);
			// the selection follows the repaired copy (GearStk.gek *OVUMAh / *OVUMAm)
			SetF(rw, "_hp", g_rp.xl ? BnHp(g_rp.form, g_rp.xl) : -1.0f);
			SetF(rw, "_mf", g_rp.xl ? (float)BnModFlags(g_rp.xl) : 0.0f);
			SetF(rw, "_worn", g_rp.xl && BnWorn(g_rp.xl) ? 1.0f : 0.0f);
		}
	}
	// 0.59 DROP...: Qty _op 6 on one stack's inventory reference - drop _dn of it (BnDrop.gek gives at most the stack's
	// count, never a worn stack); _dd counts what went
	void *qw = Kid(g, "Qty");
	if (qw && (int)GetF(qw, "_op", 0) == 6)
	{
		SetF(qw, "_op", 0);
		uint8_t *form = nullptr;
		uint8_t *xl = ref ? BnXlOfRef(ref, &form) : nullptr;
		int n = (int)GetF(qw, "_dn", 0);
		if (xl && n > BnCount(xl)) n = BnCount(xl);
		if (!form || n < 1 || (xl && BnWorn(xl))) Log("bench: drop refused (%d)", n);
		else
		{
			int c0 = BnCarried(form);
			BnDropN(form, xl, n);
			int gone = c0 - BnCarried(form);
			if (gone != n) Log("bench: drop of %d %s took %d (count %d -> %d)", n, BnName(form).c_str(), gone, c0, c0 - gone);
			SetF(qw, "_dd", GetF(qw, "_dd", 0) + (gone > 0 ? gone : 0));
			Log("bench: dropped %d %s as one pile", gone, BnName(form).c_str());
		}
	}
	if (mop)
	{
		SetF(mw, "_op", 0);
		if (mop == 1)
		{
			uint8_t *form;
			g_md.xl = BnXlOfRef(ref, &form);
			g_md.form = form;
			g_md.pick = -1;
			SetF(mw, "_ok", BnIsWeap(form) ? 1.0f : 0.0f);
		}
		else if (!BnIsWeap(g_md.form)) return;
		else if (mop == 3) BnModWrite();
		else if (mop == 4)
		{
			int i = (int)GetF(mw, "_ck", -1);
			SetF(mw, "_ckr", 0);
			if (i >= 0 && i < g_md.nCards)
			{
				int k = g_md.slots[i];
				bool carried = !(g_md.xl && (BnModFlags(g_md.xl) & (1 << k))) && BnCarried(BnModItem(g_md.form, k)) > 0;
				if (carried) { g_md.pick = g_md.pick == i ? -1 : i; SetF(mw, "_ckr", 1); }
			}
			BnModWrite();
		}
		else if (mop == 6)
		{
			bool ok = BnModDo(mw);
			SetF(mw, "_snd", ok ? 1.0f : 0.0f);
			BnModWrite();
		}
	}
}
