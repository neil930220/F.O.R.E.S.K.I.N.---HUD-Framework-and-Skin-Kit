// O.V.U.M. 0.55: the tile lookup by direct children and the TASKS mini map's follow decision, shared by OVUM.dll
// (ovum.cpp) and the test outside the game (tools/ovum/look/tk_test.cpp, built 32-bit so the tile layout is the game's).
#pragma once
#include <cstdint>
#include <cstring>
#include <cmath>

// 0.24e: GetChildByName 0x00A03DA0 is depth-first pre-order from the head (fnv_decomp, RC 12-19): a grandchild of an
// earlier sibling wins over a later direct child. Only the direct children here: Tile +0x04 children list head
// (node +0x00 next, +0x08 the Tile), Tile +0x20 name (char * first), names compared case-sensitive like the engine.
static void *Kid(void *t, const char *n)
{
	if (!t) return nullptr;
	for (uint8_t *nd = *(uint8_t **)((uint8_t *)t + 4); nd; nd = *(uint8_t **)nd)
	{
		uint8_t *c = *(uint8_t **)(nd + 8);
		const char *s = c ? *(const char **)(c + 0x20) : nullptr;
		if (s && strcmp(s, n) == 0) return c;
	}
	return nullptr;
}

// 0.55: the follow (TkMap.gek 0, about once a second) draws again only when the quest, the cell, the place (more than
// 140 units = 2 m) or the way the player faces (more than 0.0873 rad = 5 degrees) changed since the last drawing;
// a pick (TkMap.gek 1) always draws. True = draw now (the state is then the new one).
struct TkFollow
{
	bool have;
	uint32_t quest;
	const void *cell;
	float x, y, rz;
};
static bool TkFollowDraw(TkFollow &f, bool pick, uint32_t quest, const void *cell, float x, float y, float rz)
{
	float turn = fabsf(rz - f.rz);
	while (turn > 3.14159265f) turn = fabsf(turn - 6.2831853f);
	if (!pick && f.have && quest == f.quest && cell == f.cell &&
		(x - f.x) * (x - f.x) + (y - f.y) * (y - f.y) < 140.0f * 140.0f && turn < 0.0873f)
		return false;
	f.have = true;
	f.quest = quest;
	f.cell = cell;
	f.x = x;
	f.y = y;
	f.rz = rz;
	return true;
}
