// O.V.U.M. 0.61: the game's own one-limb treatment for a limb picked on the HEALTH figure, without Aid Addon
// (OVUM:Limb). Shared by OVUM.dll (ovum.cpp) and the test outside the game (tools/ovum/look/lp_test.cpp, i686, wine).
//
// How the game does it (fnv_decomp): MagicTarget::AddActiveEffect 0x00823210 (2564 bytes, thiscall(caster, spell,
// effect), an ebp frame - JIP's ModPositiveChemDurationHook at 0x008236FD reads the effect at [ebp+0x10]) asks
// GetStatusResult 0x007E06B0 (cdecl, no arguments) for the limb of an archetype 34 (Value and Parts) or 35 (Limb
// Condition) effect and keeps it in the effect (+0x4C). GetStatusResult answers the Stats menu's selected body part
// (0x19 .. 0x1E) only while that menu is open, else -1 (-1 = the magnitude is spread over every limb).
// Here: the two rel32 calls to 0x007E06B0 inside AddActiveEffect go to LpThunk. While nothing is armed it jumps straight
// on to the old target (the Stats menu works as before). While armed (OVUM:Limb op 2, just before O.V.U.M. uses the
// item with EquipItem) it answers the picked limb's actor value, but only for an effect whose spell is the armed item
// (ActiveEffect +0x08 = the spell argument [ebp+0x0C], a check that the frame is the one expected) and whose caster is
// the player (ActiveEffect +0x28 = PlayerCharacter +0x88, its MagicCaster). 1.0.0 rc3: NOT the target (+0x24) - the
// effect asked about is the template, whose target the constructor leaves 0 (activeeffect.cpp:330 "pTarget = 0");
// AddActiveEffect sets the target only on its Copy(), after the limb is kept (magictarget.cpp, SetSkill((int)this) =
// +0x24 of the copy). rc2 compared +0x24 with the player's MagicTarget, was never true, and the Stimpak spread over
// every limb (Bald 2027-01-01 20:58, OVUM clean: both arms healed). Cleared by op 3 (the page's Tick some frames
// later, the panel's close), at a load / new game / main menu, and after kLpLife ms at the latest.
// Both calls must be found exactly (E8 rel32 to 0x007E06B0, 2 of them in the function); else nothing is patched, the
// calls there are logged and O.V.U.M. lets no limb be picked without Aid Addon.
// Layouts (JIP LN GameForms.h / GameEffects.h): AlchemyItem +0x30 MagicItem, +0x40 its effect list (node: EffectItem *,
// next); EffectItem +0x14 EffectSetting *, +0x1C ConditionList; EffectSetting +0x98 archetype (byte);
// ConditionList::Evaluate 0x00680C60 thiscall(list, runOnRef, arg2, bool *result, bool) -> true = the conditions hold.
#pragma once
#include <windows.h>
#include <cstdint>
#include <cstring>

static const uint32_t kLpStatus = 0x007E06B0, kLpAddFx = 0x00823210, kLpAddFxEnd = 0x00823210 + 2564;
static const DWORD kLpLife = 5000;

// the engine, through pointers so the test can stand in for it
struct LpEngine
{
	uint8_t *(*player)();				// PlayerCharacter *
	uint8_t *(*lookup)(uint32_t);			// LookupFormByID
	bool (*holds)(uint8_t *list, uint8_t *ref);	// ConditionList::Evaluate on the player
	DWORD (*now)();
	void (*log)(const char *fmt, ...);
};
static LpEngine g_lpE = {};

extern "C" {
uint32_t g_lpNext = kLpStatus;
int __cdecl LpAnswer(uint8_t **frame);
void LpThunk();
}
// cdecl like GetStatusResult: eax / ecx / edx are the caller's to lose. The caller's ebp is AddActiveEffect's frame.
__asm__(".section .text\n.globl _LpThunk\n_LpThunk:\n"
	"pushl %ebp\ncall _LpAnswer\naddl $4, %esp\ncmpl $-2, %eax\nje 1f\nret\n"
	"1:\njmp *_g_lpNext\n");

static bool g_lpOn = false;		// both calls patched
static bool g_lpArm = false;
static uint8_t *g_lpItem = nullptr;	// the armed AlchemyItem
static int g_lpAv = -1;			// the picked limb's actor value 25 .. 30
static DWORD g_lpT = 0;
static int g_lpHits = 0;		// effects aimed at the limb since the arming
static bool g_lpFrameNoted = false;
static bool g_lpWhyNoted = false;	// a "left to the game" reason logged since the arming
static void LpWhy(const char *why, uint8_t *eff)
{
	if (g_lpWhyNoted || !g_lpE.log) return;
	g_lpWhyNoted = true;
	g_lpE.log("limb: an effect left to the game while armed - %s (effect %p)", why, (void *)eff);
}

static void LpClear(const char *why)
{
	if (g_lpArm && g_lpE.log) g_lpE.log("limb: cleared (%s) - %d effect(s) of %08X aimed at actor value %d", why, g_lpHits,
		g_lpItem ? *(uint32_t *)(g_lpItem + 0x0C) : 0u, g_lpAv);
	g_lpArm = false;
	g_lpItem = nullptr;
	g_lpAv = -1;
}

extern "C" int __cdecl LpAnswer(uint8_t **frame)
{
	if (!g_lpArm) return -2;
	if (g_lpE.now() - g_lpT > kLpLife) { LpClear("timed out"); return -2; }
	if (!frame || IsBadReadPtr(frame + 3, 8)) return -2;
	uint8_t *spell = frame[3], *eff = frame[4];
	if (!eff || IsBadReadPtr(eff, 0x28)) return -2;
	if (*(uint8_t **)(eff + 0x08) != spell)
	{
		if (!g_lpFrameNoted && g_lpE.log) g_lpE.log("limb: an effect's spell %p is not the frame's %p - left to the game", (void *)*(uint8_t **)(eff + 0x08), (void *)spell);
		g_lpFrameNoted = true;
		return -2;
	}
	uint8_t *pc = g_lpE.player();
	if (!pc) { LpWhy("no player", eff); return -2; }
	// (no caster at all is let through too: the engine's potion path, Actor::UseAlchemyItem, is not in the decomp - the
	// armed item and the 5 s are the guard then)
	uint8_t *cst = *(uint8_t **)(eff + 0x28);
	if (cst && cst != pc + 0x88) { LpWhy("its caster is not the player", eff); return -2; }
	if (!g_lpItem || spell != g_lpItem + 0x30) { LpWhy("another item's effect", eff); return -2; }
	g_lpHits++;
	uint8_t *ei = *(uint8_t **)(eff + 0x0C), *es = ei && !IsBadReadPtr(ei, 0x18) ? *(uint8_t **)(ei + 0x14) : nullptr;
	if (g_lpE.log) g_lpE.log("limb: answer yes - effect %08X (archetype %d) of %08X aimed at actor value %d",
		es && !IsBadReadPtr(es, 0x9C) ? *(uint32_t *)(es + 0x0C) : 0u, es && !IsBadReadPtr(es, 0x9C) ? es[0x98] : -1,
		*(uint32_t *)(g_lpItem + 0x0C), g_lpAv);
	return g_lpAv;
}

// the call sites, checked and patched (main thread, plugin load). code = the function's bytes as they are now
// (in the game the function itself, in the test a copy at another address: base = where code lies, va = its address)
static int LpFind(const uint8_t *code, uint32_t va, uint32_t len, uint32_t target, uint32_t *at, int max)
{
	int n = 0;
	for (uint32_t i = 0; i + 5 <= len; i++)
		if (code[i] == 0xE8 && va + i + 5 + *(const int32_t *)(code + i + 1) == target)
		{
			if (n < max) at[n] = i;
			n++;
		}
	return n;
}
static bool LpInstall(uint8_t *code, uint32_t va, uint32_t len, uint32_t target, uint32_t thunk)
{
	uint32_t at[4] = {};
	int n = LpFind(code, va, len, target, at, 4);
	if (n != 2)
	{
		g_lpE.log("limb: OFF - %d calls to %08X in AddActiveEffect (want 2); every call there:", n, (unsigned)target);
		for (uint32_t i = 0; i + 5 <= len; i++)
			if (code[i] == 0xE8 || code[i] == 0xE9)
			{
				uint32_t t = va + i + 5 + *(const int32_t *)(code + i + 1);
				if (t >= 0x00401000 && t < 0x00E00000 && code[i] == 0xE8 && t != target) continue;	// the game's own
				g_lpE.log("limb:   %08X %s %08X  bytes %02X %02X %02X %02X %02X", (unsigned)(va + i), code[i] == 0xE8 ? "call" : "jmp ",
					(unsigned)t, code[i], code[i + 1], code[i + 2], code[i + 3], code[i + 4]);
			}
		return false;
	}
	for (int k = 0; k < 2; k++)
	{
		uint8_t *p = code + at[k];
		DWORD old = 0;
		if (!VirtualProtect(p, 5, PAGE_EXECUTE_READWRITE, &old))
		{
			g_lpE.log("limb: OFF - VirtualProtect failed at %08X", (unsigned)(va + at[k]));
			if (k == 1)	// the first one back as it was
			{
				uint8_t *q = code + at[0];
				if (VirtualProtect(q, 5, PAGE_EXECUTE_READWRITE, &old))
				{
					*(int32_t *)(q + 1) = (int32_t)(target - (va + at[0] + 5));
					VirtualProtect(q, 5, old, &old);
				}
			}
			return false;
		}
		*(int32_t *)(p + 1) = (int32_t)(thunk - (va + at[k] + 5));
		VirtualProtect(p, 5, old, &old);
		FlushInstructionCache(GetCurrentProcess(), p, 5);
	}
	g_lpOn = true;
	g_lpE.log("limb: the calls to GetStatusResult at %08X and %08X now go through OVUM.dll", (unsigned)(va + at[0]), (unsigned)(va + at[1]));
	return true;
}

// does the item (an AlchemyItem) have an archetype 34 / 35 effect whose conditions hold for the player now?
static bool LpItemTakesLimb(uint8_t *item)
{
	uint8_t *pc = g_lpE.player();
	if (!item || !pc || item[4] != 0x2F) return false;	// ALCH
	for (uint8_t **nd = (uint8_t **)(item + 0x40); nd; nd = (uint8_t **)nd[1])
	{
		uint8_t *ei = nd[0];
		uint8_t *es = ei ? *(uint8_t **)(ei + 0x14) : nullptr;
		if (!es || (es[0x98] != 34 && es[0x98] != 35)) continue;
		if (g_lpE.holds(ei + 0x1C, pc)) return true;
	}
	return false;
}

// OVUM:Limb - the OVUM root's traits: _lsq 1 = may the item _lsi (1 Stimpak, 2 Doctor's Bag) take a picked limb now
// (_lsr 1 / 0; 0 also when the calls are not patched), 2 = arm it for actor value _lsav (_lsr 1 = armed), 3 = clear
// (_lsr = the effects aimed since the arming).
static uint8_t *LpItem(int which)
{
	return which == 1 ? g_lpE.lookup(0x00015169) : (which == 2 ? g_lpE.lookup(0x000CB05C) : nullptr);	// Stimpak, NVDoctorBag
}
static float LpOp(int op, int which, int av)
{
	if (op == 1) return g_lpOn && LpItemTakesLimb(LpItem(which)) ? 1.0f : 0.0f;
	if (op == 2)
	{
		LpClear("armed again");
		uint8_t *it = LpItem(which);
		if (!g_lpOn || !it || av < 25 || av > 30) return 0.0f;
		g_lpItem = it;
		g_lpAv = av;
		g_lpT = g_lpE.now();
		g_lpHits = 0;
		g_lpWhyNoted = false;
		g_lpArm = true;
		g_lpE.log("limb: armed %08X for actor value %d", *(uint32_t *)(it + 0x0C), av);
		return 1.0f;
	}
	if (op == 3)
	{
		float h = g_lpArm ? (float)g_lpHits : 0.0f;
		LpClear("by the page");
		return h;
	}
	return 0.0f;
}
