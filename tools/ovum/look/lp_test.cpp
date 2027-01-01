// O.V.U.M. 0.61: OVUM:Limb (editor/ovum/limbpick.h) outside the game, with the very code OVUM.dll runs - the call check
// and patch, the thunk in an ebp frame laid out like MagicTarget::AddActiveEffect's, the answer's checks and the clearing.
// i686 Windows code (the thunk is 32-bit asm), run under wine:
//   TC=<llvm-mingw>/bin; $TC/i686-w64-mingw32-clang++ -O2 -std=c++17 -static -o lp_test.exe tools/ovum/look/lp_test.cpp
//   wine lp_test.exe
// "AddActiveEffect" here is a few bytes in executable memory: push ebp / mov ebp,esp / call <status> / pop ebp / ret,
// then more calls that are never run (only counted), called cdecl(caster, spell, effect) so [ebp+0x0C] is the spell and
// [ebp+0x10] the effect as in the game. <status> stands in for GetStatusResult: -1 (the Stats menu not open).
#include <cstdio>
#include <cstdarg>
#include <vector>
#include "../../../editor/ovum/limbpick.h"

static int g_fail = 0, g_logs = 0;
static char g_last[512];
static void TLog(const char *fmt, ...)
{
	va_list a;
	va_start(a, fmt);
	vsnprintf(g_last, sizeof g_last, fmt, a);
	va_end(a);
	g_logs++;
	printf("     log: %s\n", g_last);
}
static void Ok(bool c, const char *m) { printf("%s %s\n", c ? "ok  " : "FAIL", m); if (!c) g_fail++; }

static uint8_t g_pc[0x800];			// the player: +0x94 its MagicTarget
static uint8_t *TPlayer() { return g_pc; }
struct Form { uint8_t b[0x60]; };
static Form g_stim, g_bag, g_other;
static uint8_t *TLookup(uint32_t id) { return id == 0x15169 ? g_stim.b : (id == 0xCB05C ? g_bag.b : nullptr); }
static bool g_hard = false;
// a condition list here: +0 = 0 always, 1 Hardcore only, 2 not Hardcore
static bool THolds(uint8_t *list, uint8_t *) { int k = *(int *)list; return k == 0 || (k == 1 && g_hard) || (k == 2 && !g_hard); }
static DWORD g_now = 1000;
static DWORD TNow() { return g_now; }
extern "C" int __cdecl FakeStatus() { return -1; }

// an EffectItem (+0x14 setting, +0x1C conditions) and its EffectSetting (+0x98 archetype)
struct Eff { uint8_t ei[0x30]; uint8_t es[0xA0]; uint8_t *node[2]; };
static void MakeItem(Form &f, uint32_t id, std::vector<Eff *> effs)
{
	memset(&f, 0, sizeof f);
	f.b[4] = 0x2F;
	*(uint32_t *)(f.b + 0x0C) = id;
	uint8_t **prev = (uint8_t **)(f.b + 0x40);
	for (size_t i = 0; i < effs.size(); i++)
	{
		Eff *e = effs[i];
		*(uint8_t **)(e->ei + 0x14) = e->es;
		if (i == 0) { prev[0] = e->ei; prev[1] = nullptr; }
		else { e->node[0] = e->ei; e->node[1] = nullptr; prev[1] = (uint8_t *)e->node; prev = e->node; }
	}
}
static Eff *NewEff(int arch, int cond) { Eff *e = new Eff(); memset(e, 0, sizeof *e); e->es[0x98] = (uint8_t)arch; *(int *)(e->ei + 0x1C) = cond; return e; }

// an ActiveEffect as AddActiveEffect gets it (1.0.0 rc3): +0x08 spell (MagicItem *), +0x24 target - 0, the constructor leaves
// it so and the engine sets it only on its Copy() after the limb is kept (activeeffect.cpp:330, magictarget.cpp) -, +0x28
// caster (MagicCaster *, the constructor's argument). rc2's stand-in put the player's MagicTarget in +0x24 and so passed.
struct Act { uint8_t b[0x50]; };
static Act MakeAct(uint8_t *spell, uint8_t *caster) { Act a; memset(&a, 0, sizeof a); *(uint8_t **)(a.b + 8) = spell; *(uint8_t **)(a.b + 0x28) = caster; return a; }

typedef int (__cdecl *AddFn)(void *, void *, void *);
static uint8_t *MakeCode(int calls, uint32_t target)
{
	uint8_t *c = (uint8_t *)VirtualAlloc(nullptr, 4096, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
	memset(c, 0xCC, 4096);
	int o = 0;
	c[o++] = 0x55; c[o++] = 0x89; c[o++] = 0xE5;
	for (int k = 0; k < calls; k++)
	{
		if (k == 1) { c[o++] = 0x5D; c[o++] = 0xC3; o += 10; }	// the run ends after the first call
		c[o] = 0xE8; *(int32_t *)(c + o + 1) = (int32_t)(target - ((uint32_t)c + o + 5)); o += 5;
	}
	if (calls < 2) { c[o++] = 0x5D; c[o++] = 0xC3; }
	return c;
}
static int Calls(uint8_t *c, uint32_t target) { uint32_t at[4]; return LpFind(c, (uint32_t)c, 200, target, at, 4); }

int main()
{
	g_lpE = { TPlayer, TLookup, THolds, TNow, TLog };
	uint32_t st = (uint32_t)&FakeStatus, th = (uint32_t)&LpThunk;
	g_lpNext = st;
	// the game's records: Stimpak Value-and-Parts outside Hardcore, the bag Limb-Condition in Hardcore + its script effect
	MakeItem(g_stim, 0x15169, { NewEff(0, 1), NewEff(34, 2) });
	MakeItem(g_bag, 0xCB05C, { NewEff(35, 1), NewEff(35, 1), NewEff(1, 2) });
	MakeItem(g_other, 0x123456, { NewEff(34, 0) });
	uint8_t *mt = g_pc + 0x88;	// the player's MagicCaster (the name kept from rc2's MagicTarget)

	// 1. the call check
	uint8_t *one = MakeCode(1, st), *three = MakeCode(3, st);
	uint8_t keep1[64], keep3[64];
	memcpy(keep1, one, 64); memcpy(keep3, three, 64);
	Ok(!LpInstall(one, (uint32_t)one, 200, st, th) && !g_lpOn && !memcmp(keep1, one, 64), "1 call: refused, bytes unchanged");
	Ok(strstr(g_last, "call") != nullptr, "   and the calls there are logged");
	Ok(!LpInstall(three, (uint32_t)three, 200, st, th) && !g_lpOn && !memcmp(keep3, three, 64), "3 calls: refused, bytes unchanged");
	uint8_t *other = MakeCode(2, (uint32_t)&TNow);	// calls going elsewhere (another plugin's hook)
	Ok(!LpInstall(other, (uint32_t)other, 200, st, th), "2 calls elsewhere: refused");
	Ok(LpOp(1, 1, 0) == 0 && LpOp(2, 2, 27) == 0, "refused: op 1 says no, op 2 arms nothing");
	uint8_t *code = MakeCode(2, st);
	Ok(LpInstall(code, (uint32_t)code, 200, st, th) && g_lpOn, "2 calls: patched");
	Ok(Calls(code, th) == 2 && Calls(code, st) == 0, "   both now go to the thunk");
	AddFn add = (AddFn)code;

	// 2. op 1 - may the item take a limb now
	g_hard = false;
	Ok(LpOp(1, 1, 0) == 1 && LpOp(1, 2, 0) == 0, "not Hardcore: Stimpak yes, bag no (its Limb-Condition effects need Hardcore)");
	g_hard = true;
	Ok(LpOp(1, 1, 0) == 0 && LpOp(1, 2, 0) == 1, "Hardcore: Stimpak no, bag yes");

	// 3. the answer
	Act a = MakeAct(g_bag.b + 0x30, mt);
	Ok(add(nullptr, g_bag.b + 0x30, a.b) == -1, "nothing armed: the game's answer (-1)");
	Ok(LpOp(2, 2, 27) == 1, "armed: bag, actor value 27");
	Ok(add(nullptr, g_bag.b + 0x30, a.b) == 27, "the bag's effect on the player: 27");
	Act o = MakeAct(g_other.b + 0x30, mt);
	Ok(add(nullptr, g_other.b + 0x30, o.b) == -1, "another item in between: the game's answer");
	Act npc = MakeAct(g_bag.b + 0x30, g_pc + 0x400);
	Ok(add(nullptr, g_bag.b + 0x30, npc.b) == -1, "the bag cast by someone else: the game's answer");
	Act tgt = MakeAct(g_bag.b + 0x30, g_pc + 0x400);
	*(uint8_t **)(tgt.b + 0x24) = g_pc + 0x94;
	Ok(add(nullptr, g_bag.b + 0x30, tgt.b) == -1, "   also when its target were the player (the target is not what is checked)");
	Act none = MakeAct(g_bag.b + 0x30, nullptr);
	Ok(add(nullptr, g_bag.b + 0x30, none.b) == 27, "no caster (the potion path unknown): the armed item decides, 27");
	Ok(*(uint8_t **)(a.b + 0x24) == nullptr, "rc3: the player's effect has target 0 as in the engine - and got 27 above");
	int logs = g_logs;
	Ok(add(nullptr, g_stim.b + 0x30, a.b) == -1 && g_logs == logs + 1, "a frame whose spell is not the effect's: the game's answer, logged once");
	add(nullptr, g_stim.b + 0x30, a.b);
	Ok(g_logs == logs + 1, "   not logged again");
	Ok(add(nullptr, g_bag.b + 0x30, a.b) == 27, "the second bag effect: 27");
	Ok(LpOp(3, 0, 0) == 3, "op 3: 3 effects aimed");
	Ok(add(nullptr, g_bag.b + 0x30, a.b) == -1 && !g_lpArm, "cleared: the game's answer");
	Ok(LpOp(3, 0, 0) == 0, "op 3 again: 0");

	// 4. time out, load, arming another
	LpOp(2, 1, 25);
	g_now += kLpLife + 1;
	Act s = MakeAct(g_stim.b + 0x30, mt);
	Ok(add(nullptr, g_stim.b + 0x30, s.b) == -1 && !g_lpArm, "after 5 s: cleared, the game's answer");
	LpOp(2, 1, 25);
	LpClear("before a load");
	Ok(!g_lpArm && add(nullptr, g_stim.b + 0x30, s.b) == -1, "cleared at a load");
	LpOp(2, 1, 25);
	LpOp(2, 2, 30);
	Ok(add(nullptr, g_stim.b + 0x30, s.b) == -1 && add(nullptr, g_bag.b + 0x30, a.b) == 30, "arming the bag lets the Stimpak go");
	Ok(LpOp(2, 2, 31) == 0 && LpOp(2, 2, 24) == 0 && !g_lpArm, "actor values outside 25 .. 30: not armed");
	Ok(LpOp(2, 3, 27) == 0, "an unknown item: not armed");

	printf("lp_test: %d failed\n", g_fail);
	return g_fail ? 1 : 0;
}
