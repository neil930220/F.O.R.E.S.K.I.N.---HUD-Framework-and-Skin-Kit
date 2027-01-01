// O.V.U.M. 0.55: what bit 0.54 (Bald 12-29 20:21, a stale mini map under another quest), tested outside the game with
// the very code OVUM.dll runs (editor/ovum/tkpick.h: Kid, TkFollowDraw). Built 32-bit so the tile layout is the game's:
//   g++ -m32 -O1 -std=c++17 -o /tmp/tk_test tools/ovum/look/tk_test.cpp && /tmp/tk_test
// 1) a tile tree in which OVERALL, GEAR, HEALTH, SKILLS and MAP are built before TASKS (and the other way round), each
//    with texts named K as the looks make them: the engine's GetChildByName (0x00A03DA0, depth-first pre-order, modelled
//    here as Deep) finds another page's K, Kid finds the TASKS page;
// 2) three quest picks one after the other, then the follow (same place, 1 m, 3 m, 6 degrees, another quest, another
//    cell): a pick always draws, the follow only when something changed.
#include <cstdio>
#include <cstdlib>
#include <cstddef>
#include <vector>
#include "../../../editor/ovum/tkpick.h"

struct Node;
struct Tile
{
	void *vtable;	// +0x00
	Node *head;		// +0x04 children list
	uint8_t pad[0x18];
	const char *name;	// +0x20
	Node *tail;
};
struct Node
{
	Node *next;		// +0x00
	Node *prev;		// +0x04
	Tile *tile;		// +0x08
};
static_assert(sizeof(void *) == 4, "build with -m32: the game's tile layout");
static_assert(offsetof(Tile, name) == 0x20, "Tile +0x20 name");

static Tile *Make(Tile *parent, const char *name)
{
	Tile *t = new Tile();
	t->name = name;
	if (parent)
	{
		Node *n = new Node();
		n->tile = t;
		n->prev = parent->tail;
		if (parent->tail) parent->tail->next = n;
		else parent->head = n;
		parent->tail = n;
	}
	return t;
}
// the engine's GetChildByName: depth-first pre-order from the head (a grandchild of an earlier sibling wins)
static Tile *Deep(Tile *t, const char *n)
{
	for (Node *nd = t ? t->head : nullptr; nd; nd = nd->next)
	{
		if (nd->tile->name && strcmp(nd->tile->name, n) == 0) return nd->tile;
		if (Tile *r = Deep(nd->tile, n)) return r;
	}
	return nullptr;
}

// the pages as the looks build them (names from overall_A / gear_A / health_A / skills_A / map_A / tasks_A + TkBuild)
static Tile *Page(Tile *p, const char *which)
{
	if (!strcmp(which, "OVERALL"))
	{
		Tile *o = Make(p, "O");
		for (int i = 0; i < 6; i++) { Tile *r = Make(o, "R"); Make(r, "K"); Make(r, "V"); }
		Make(o, "Pv");
		return o;
	}
	if (!strcmp(which, "GEAR"))
	{
		Tile *g = Make(p, "G");
		for (int i = 0; i < 20; i++) { Tile *c = Make(g, "C"); Make(c, "I"); Make(c, "K"); Make(c, "N"); }
		return g;
	}
	if (!strcmp(which, "HEALTH"))
	{
		Tile *h = Make(p, "H");
		Tile *ed = Make(h, "Ed");
		Make(ed, "N");
		Make(ed, "K");
		Make(ed, "D");
		return h;
	}
	if (!strcmp(which, "SKILLS"))
	{
		Tile *s = Make(p, "S");
		Make(s, "Sv");
		return s;
	}
	if (!strcmp(which, "MAP"))
	{
		Tile *m = Make(p, "Map");
		Tile *mw = Make(m, "Mw");
		Make(mw, "Mi");
		Tile *pc = Make(mw, "Pc");
		Make(pc, "A");
		return m;
	}
	Tile *k = Make(p, "K");	// TASKS
	for (const char *n : { "Nm", "State", "Tk", "Tp", "Tx", "Bt" }) Make(k, n);
	Tile *tw = Make(k, "Tw");
	for (const char *n : { "Tm", "Tg", "Ty" }) Make(tw, n);
	return k;
}

static int g_bad = 0;
static void Check(bool ok, const char *what)
{
	printf("%s  %s\n", ok ? "ok  " : "FAIL", what);
	if (!ok) g_bad++;
}

int main()
{
	// 1) the tile lookup, pages opened in Bald's order (OVERALL, GEAR, HEALTH, SKILLS, MAP, then TASKS)
	{
		Tile *ov = Make(nullptr, "OVUM");
		Tile *p = Make(ov, "P");
		Make(ov, "Gl");
		Tile *k = nullptr;
		for (const char *pg : { "OVERALL", "GEAR", "HEALTH", "SKILLS", "MAP", "TASKS" })
		{
			Tile *t = Page(p, pg);
			if (!strcmp(pg, "TASKS")) k = t;
		}
		Tile *old = Deep(Deep(ov, "P"), "K");
		Check(old != k, "0.54 lookup (GetChildByName P, K) finds another page's text K - the bug");
		Check(Kid(old, "Tw") == nullptr, "0.54: that K has no Tw, so OVUM:TaskMap ended silently");
		Tile *nk = (Tile *)Kid(Kid(ov, "P"), "K");
		Check(nk == k, "0.55 lookup Kid(Kid(OVUM, P), K) = the TASKS page");
		Check(Kid(nk, "Tw") != nullptr && Kid(Kid(nk, "Tw"), "Ty") != nullptr, "0.55: K/Tw/Ty found");
		Check(Kid(Kid(Kid(ov, "P"), "Map"), "Mw") != nullptr, "0.55: P/Map/Mw found by direct children");
	}
	// the 0.54 run as it happened: TASKS built first (the first pick drew), GEAR filled later (every later pick silent)
	{
		Tile *ov = Make(nullptr, "OVUM");
		Tile *p = Make(ov, "P");
		Tile *g = Make(p, "G");		// GEAR's page tile exists, its cells come with the first GEAR fill
		Tile *k = Page(p, "TASKS");
		Check(Deep(Deep(ov, "P"), "K") == k, "0.54 before GEAR was filled: the first pick found TASKS (Bald's 20:19:31 map)");
		for (int i = 0; i < 3; i++) { Tile *c = Make(g, "C"); Make(c, "K"); }
		Check(Deep(Deep(ov, "P"), "K") != k, "0.54 after GEAR was filled: TASKS no longer found (no map line after 20:19:31)");
		Check(Kid(Kid(ov, "P"), "K") == k, "0.55: still found after GEAR was filled");
	}

	// 2) picks and the follow
	TkFollow f = {};
	int cellA = 0, cellB = 0;
	const uint32_t wsg = 0x06014E96, call = 0x600269BB, mq01 = 0x06014E87;
	float x = -4044.0f, y = -26571.0f, rz = 1.2f;
	Check(TkFollowDraw(f, true, call, &cellA, x, y, rz), "pick 1 (Was There A Call For Me?) draws");
	Check(TkFollowDraw(f, true, wsg, &cellA, x, y, rz), "pick 2 (Wasteland Survival Guide) draws - 0.54 drew nothing here");
	Check(f.quest == wsg, "the map is the picked quest's");
	Check(TkFollowDraw(f, true, mq01, &cellA, x, y, rz), "pick 3 (Following in His Footsteps) draws");
	Check(TkFollowDraw(f, true, mq01, &cellA, x, y, rz), "the same quest picked again draws (a pick always draws)");
	Check(!TkFollowDraw(f, false, mq01, &cellA, x, y, rz), "follow, nothing changed: no drawing");
	Check(!TkFollowDraw(f, false, mq01, &cellA, x + 70.0f, y, rz), "follow, 1 m: no drawing");
	Check(TkFollowDraw(f, false, mq01, &cellA, x + 210.0f, y, rz), "follow, 3 m: draws");
	Check(!TkFollowDraw(f, false, mq01, &cellA, x + 210.0f, y, rz + 0.06f), "follow, turned 3.4 degrees: no drawing");
	Check(TkFollowDraw(f, false, mq01, &cellA, x + 210.0f, y, rz + 0.105f), "follow, turned 6 degrees: draws");
	Check(TkFollowDraw(f, false, mq01, &cellA, x + 210.0f, y, rz + 0.105f - 6.2831853f) == false,
		"follow, the same way one turn round: no drawing");
	Check(TkFollowDraw(f, false, wsg, &cellA, x + 210.0f, y, rz + 0.105f), "follow, another quest: draws");
	Check(TkFollowDraw(f, false, wsg, &cellB, x + 210.0f, y, rz + 0.105f), "follow, another cell (a door): draws");
	printf("%s - %d failed\n", g_bad ? "FAILED" : "all passed", g_bad);
	return g_bad ? 1 : 0;
}
