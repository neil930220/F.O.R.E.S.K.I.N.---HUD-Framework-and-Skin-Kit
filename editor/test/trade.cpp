// B.A.N.K.'s goods and deals (editor/bank/trade.h) without the game:
//   g++ -std=c++17 -Wall -Wextra -o /tmp/trade editor/test/trade.cpp && /tmp/trade
#include "../bank/trade.h"
#include <cstdio>

static int bad = 0;
static void Is(const char *what, long a, long b)
{
	if (a != b) bad++;
	printf("%s  %s (%ld, wanted %ld)\n", a == b ? "ok " : "BAD", what, a, b);
}
static Row R(int side, uint32_t form, int type, int count, float value, bool plain, const char *name)
{
	Row r;
	r.side = side; r.form = form; r.type = type; r.count = count; r.value = value; r.price = value * 2; r.plain = plain;
	r.name = name;
	if (side == 1) r.stacks = { { count, false, 0x99 } };
	return r;
}

int main()
{
	std::vector<Row> rows = {
		R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol"),		// 0
		R(1, 0x10, 40, 1, 40.1f, false, "9mm Pistol"),		// 1
		R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol"),		// 2
		R(1, 0x20, 41, 300, 1, true, "9mm Round"),			// 3
		R(2, 0x20, 41, 20, 1, false, "9mm Round"),			// 4 (a hotkey)
		R(2, 0x20, 41, 50, 1, true, "9mm Round"),			// 5
		R(2, 0x30, 31, 3, 0.1f, true, "Tin Can"),			// 6
		R(2, 0x40, 47, 2, 20, true, "Stimpak"),				// 7
	};
	auto all = [](const std::string &) { return true; };
	bool h[6];
	auto t = Cells(rows, 1, 0, all, h);
	Is("trader cells: one form, two values, and the ammo", (long)t.size(), 3);
	Is("same value added up", t[0].count, 2);
	Is("other value apart", t[1].count, 1);
	Is("has weapons", h[1], 1);
	Is("has ammo", h[2], 1);
	Is("no aid", h[4], 0);
	auto s = Cells(rows, 2, 0, all, h);
	Is("player cells", (long)s.size(), 3);
	Is("ammo of two stacks", s[0].count, 70);
	s = Cells(rows, 2, 5, all, h);
	Is("filter the rest", (long)s.size(), 1);
	Is("the other filters still lit", h[4], 1);
	s = Cells(rows, 2, 0, [](const std::string &n) { return n.find("Stim") != std::string::npos; }, h);
	Is("search", (long)s.size(), 1);
	Is("a filter without a hit is dark", h[2], 0);

	Turn p;
	Is("deal both ways", Plan(rows, { { 1, 0x10, 55.5f, 1 }, { 2, 0x20, 1, 60 } }, p), 1);
	Is("one bought", (long)p.takes.size(), 1);
	Is("bought row", p.takes[0].row, 0);
	Is("sold from two stacks", (long)p.sells.size(), 2);
	Is("the hotkeyed one gives only what is missing", p.sells[0].row == 4 && p.sells[0].count == 10, 1);
	Is("the plain one all", p.sells[1].row == 5 && p.sells[1].count == 50, 1);
	Is("the worn-out one", Plan(rows, { { 1, 0x10, 40.1f, 1 } }, p) && p.takes[0].row == 1, 1);
	Is("more than there is", Plan(rows, { { 1, 0x10, 55.5f, 3 } }, p), 0);
	Is("more than you have", Plan(rows, { { 2, 0x40, 20, 3 } }, p), 0);
	Is("not there at that value", Plan(rows, { { 1, 0x10, 50, 1 } }, p), 0);
	Is("the same thing in two lines", Plan(rows, { { 1, 0x10, 55.5f, 1 }, { 1, 0x10, 55.5f, 1 } }, p) && p.takes[1].row == 2, 1);
	Is("nothing of it", Plan(rows, { { 2, 0x30, 0.1f, 0 } }, p), 0);

	// piles: 24 on a shelf, 100 in a box, 10 on a shelf, 50 on the trader
	rows[3].stacks = { { 24, true, 1 }, { 100, false, 2 }, { 10, true, 3 }, { 50, false, 4 } };
	Is("60 rounds", Plan(rows, { { 1, 0x20, 1, 60 } }, p), 1);
	Is("both shelves whole, then into the box", (long)p.takes.size(), 3);
	Is("shelf 1", p.takes[0].stack == 0 && p.takes[0].count == 24, 1);
	Is("shelf 2", p.takes[1].stack == 2 && p.takes[1].count == 10, 1);
	Is("the box last", p.takes[2].stack == 1 && p.takes[2].count == 26, 1);
	Is("no shelf broken into", (long)p.splits.size(), 0);
	Is("5 rounds come out of the box", Plan(rows, { { 1, 0x20, 1, 5 } }, p) && p.takes.size() == 1 && p.takes[0].stack == 1, 1);
	rows[3].stacks = { { 24, true, 1 } };
	Is("only a shelf: split", Plan(rows, { { 1, 0x20, 1, 5 } }, p) && p.takes.empty() && p.splits.size() == 1 && p.splits[0].count == 5, 1);
	rows[0].stacks[0].count = 2;
	rows[1].stacks[0].count = 3;
	Is("two of a kind broken into", Plan(rows, { { 1, 0x10, 55.5f, 2 }, { 1, 0x10, 40.1f, 1 } }, p), 1);
	rows[2].stacks[0].count = 4;
	Is("each value in part", Plan(rows, { { 1, 0x10, 55.5f, 1 }, { 1, 0x10, 40.1f, 1 } }, p), 1);
	Is("one now", (long)p.takes.size(), 1);
	Is("one later", p.later.size() == 1 && SameValue(p.later[0].value, 40.1f) && p.later[0].count == 1, 1);
	Is("then that one", Plan(rows, p.later, p) && p.takes.size() == 1 && p.takes[0].row == 1 && p.later.empty(), 1);

	// 0.7: weapon mods are part of a cell's key (the mark on the cell, _rf)
	{
		std::vector<Row> m = { R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol"), R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol"),
			R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol"), R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol") };
		m[1].mods = 1; m[2].mods = 5; m[3].mods = 1;
		auto c = Cells(m, 1, 0, all, h);
		Is("other mods apart", (long)c.size(), 3);
		Is("no mods", c[0].mods == 0 && c[0].count == 1, 1);
		Is("the same mods added up", c[1].mods == 1 && c[1].count == 2, 1);
		Is("two mods", c[2].mods == 5 && c[2].count == 1, 1);
	}

	// 0.7.1: a deal line takes only the copy with its weapon mods (same form, same value)
	{
		std::vector<Row> m = { R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol"), R(1, 0x10, 40, 1, 55.5f, false, "9mm Pistol"),
			R(2, 0x10, 40, 1, 55.5f, false, "9mm Pistol"), R(2, 0x10, 40, 1, 55.5f, false, "9mm Pistol") };
		m[0].stacks[0].mods = 0; m[1].stacks[0].mods = 3; m[1].mods = 3;
		m[2].mods = 0; m[3].mods = 4;
		Turn q;
		Is("buy the modded one", Plan(m, { { 1, 0x10, 55.5f, 1, 3 } }, q) && q.takes.size() == 1 && q.takes[0].row == 1, 1);
		Is("buy the plain one", Plan(m, { { 1, 0x10, 55.5f, 1, 0 } }, q) && q.takes.size() == 1 && q.takes[0].row == 0, 1);
		Is("sell the modded one", Plan(m, { { 2, 0x10, 55.5f, 1, 4 } }, q) && q.sells.size() == 1 && q.sells[0].row == 3, 1);
		Is("sell the plain one", Plan(m, { { 2, 0x10, 55.5f, 1, 0 } }, q) && q.sells.size() == 1 && q.sells[0].row == 2, 1);
		Is("mods nobody has", Plan(m, { { 1, 0x10, 55.5f, 1, 1 } }, q), 0);
		Is("one of each in one deal", Plan(m, { { 1, 0x10, 55.5f, 1, 3 }, { 1, 0x10, 55.5f, 1, 0 }, { 2, 0x10, 55.5f, 1, 4 },
			{ 2, 0x10, 55.5f, 1, 0 } }, q) && q.takes.size() == 2 && q.sells.size() == 2, 1);
		Is("each taken once", q.takes[0].row != q.takes[1].row && q.sells[0].row != q.sells[1].row, 1);
	}

	Is("you can pay", Pays(-13, 13, 0), 0);
	Is("you cannot", Pays(-14, 13, 999), 2);
	Is("the trader can", Pays(100, 0, 100), 0);
	Is("the trader cannot", Pays(101, 0, 100), 3);
	printf(bad ? "%d wrong\n" : "all fine\n", bad);
	return bad ? 1 : 0;
}
