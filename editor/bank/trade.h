// What B.A.N.K. shows and trades, out of the trade menu's rows (bank.cpp reads those). No game code and no Windows in here:
// editor/test/trade.cpp checks it.
#pragma once
#include <cmath>
#include <cstdint>
#include <map>
#include <string>
#include <vector>

// one pile of a trader's row: it lies in a container (or on the trader), or on a shelf as a thing of its own
struct Stack { int count; bool loose; uint32_t source; int mods = 0; };	// mods: its weapon mods (0.7.1)

// one row of the menu's list: a form, or one of its stacks that differs (condition, mods, owner ...)
struct Row
{
	int side = 0;			// 1 the trader's, 2 the player's
	uint32_t form = 0;		// form id
	int type = 0;			// form type
	int count = 0;
	float value = 0, price = 0;
	bool plain = true;		// nothing special about it
	int mods = 0;			// weapon mods on it (ExtraWeaponModFlags: 1, 2, 4); differently modded copies stay apart
	std::vector<Stack> stacks;	// the trader's: where it all lies
	std::string name;
};

// one cell of a B.A.N.K. grid: everything of one form with one value and the same weapon mods
struct Cell
{
	uint32_t form;
	int type, count;
	float value, price;
	int mods;
};

// a line of the deal
struct Line { int side; uint32_t form; float value; int count; int mods = 0; };	// mods: only a copy with exactly these (0.7.1)

// What the game is to do for a deal. It takes a bought thing by its form only, pile after pile in the order of its own list,
// so bank.cpp puts the wanted piles first. That works with one pile of a form broken into, the last one: more of those wait
// for a second turn. A pile on a shelf cannot be broken into at all (the game would throw the rest away): split.
struct Sell { int row, count; };
struct Take { int row, stack, count; };
struct Turn
{
	std::vector<Sell> sells;
	std::vector<Take> takes;	// of each form in this order
	std::vector<Take> splits;	// bank.cpp's scripts do these
	std::vector<Line> later;
};

static bool SameValue(float a, float b) { return std::fabs(a - b) < 0.02f; }	// (values are in steps of 0.1)

// B.A.N.K.'s filters: 1 weapons, 2 ammo, 3 apparel, 4 aid, 5 the rest
static int FilterOf(int type)
{
	switch (type)
	{
		case 40: return 1;
		case 41: return 2;
		case 24: return 3;
		case 47: return 4;
	}
	return 5;
}

// the cells of one side. has: set to 1 for each filter with something in it (index 0: any). Match: name -> searched for?
template <class Match>
static std::vector<Cell> Cells(const std::vector<Row> &rows, int side, int filter, Match match, bool has[6])
{
	std::vector<Cell> out;
	std::multimap<uint32_t, size_t> seen;
	for (int i = 0; i < 6; i++) has[i] = false;
	for (const Row &r : rows)
	{
		if (r.side != side || !match(r.name)) continue;
		int f = FilterOf(r.type);
		has[0] = has[f] = true;
		if (filter && filter != f) continue;
		bool added = false;
		auto e = seen.equal_range(r.form);
		for (auto i = e.first; i != e.second && !added; ++i)
		{
			Cell &c = out[i->second];
			if (!SameValue(c.value, r.value) || c.mods != r.mods) continue;
			c.count += r.count;
			added = true;
		}
		if (added) continue;
		seen.insert({ r.form, out.size() });
		out.push_back({ r.form, r.type, r.count, r.value, r.price, r.mods });
	}
	return out;
}

// false: a line wants more than there is
static bool Plan(const std::vector<Row> &rows, const std::vector<Line> deal, Turn &out)
{
	out = Turn();
	std::map<int, int> sold;
	std::map<std::pair<int, int>, bool> taken;
	std::map<uint32_t, Take> broken;
	for (const Line &l : deal)
	{
		int want = l.count;
		if (want < 1) return false;
		if (l.side == 2)
		{
			// the plain ones first, so that a stack with something special on it (a hotkey) goes last
			for (int plain = 1; plain >= 0; plain--)
				for (size_t i = 0; i < rows.size() && want > 0; i++)
				{
					const Row &r = rows[i];
					if (r.side != 2 || r.form != l.form || r.plain != (plain == 1) || !SameValue(r.value, l.value) || r.mods != l.mods) continue;
					int n = r.count - sold[(int)i] < want ? r.count - sold[(int)i] : want;
					sold[(int)i] += n;
					want -= n;
				}
			if (want > 0) return false;
			continue;
		}
		// whole piles, those on shelves first; then into one that can be broken into; else into one on a shelf
		for (int step = 0; step < 4 && want > 0; step++)
			for (size_t i = 0; i < rows.size() && want > 0; i++)
			{
				const Row &r = rows[i];
				if (r.side != 1 || r.form != l.form || !SameValue(r.value, l.value)) continue;
				for (size_t k = 0; k < r.stacks.size() && want > 0; k++)
				{
					const Stack &s = r.stacks[k];
					if (s.count < 1 || taken[{ (int)i, (int)k }] || s.loose != (step == 0 || step == 3) || s.mods != l.mods) continue;
					if (step < 2 && s.count > want) continue;
					taken[{ (int)i, (int)k }] = true;
					Take t = { (int)i, (int)k, s.count < want ? s.count : want };
					want -= t.count;
					if (step == 3) out.splits.push_back(t);
					else if (step < 2) out.takes.push_back(t);
					else if (!broken.count(l.form)) broken[l.form] = t;
					else out.later.push_back({ 1, l.form, l.value, t.count, l.mods });
				}
			}
		if (want > 0) return false;
	}
	for (auto &s : sold)
		if (s.second > 0) out.sells.push_back({ s.first, s.second });
	for (auto &b : broken) out.takes.push_back(b.second);
	return true;
}

// who can pay: total more than 0 = the trader pays. 0 fine, 2 the player has not enough, 3 the trader has not
static int Pays(int total, int playerCaps, int traderCaps)
{
	if (total < 0 && -total > playerCaps) return 2;
	if (total > 0 && total > traderCaps) return 3;
	return 0;
}
