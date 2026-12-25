// Tests of ../src/varids.cpp without the game and without xNVSE's DLL. xNVSE's own machine code for "an unused id"
// (VarMap<StringVar>::GetUnusedID of nvse_1_4.dll 6.4.9 at 100D5090, sha256 e82c5d348bac255a...) stands in memory twice,
// as in the real DLL (once for the string map, once for the array map), and runs here before and after the change.
// Run: sh editor/test/run.sh
#include "../src/varids.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <functional>
#include <random>
#include <set>
#include <vector>
#ifdef _WIN32
#include <windows.h>
#else
#include <sys/mman.h>
#endif

typedef std::vector<uint32_t> Ids;

// ---------------------------------------------------------------- xNVSE's side
static const uint32_t kMapAt = 0x10145290;		// g_StringMap in the bytes below
static const uint8_t kGetUnusedId[] = {
	0x55, 0x8B, 0xEC, 0x51, 0x56,
	0xB9, 0xC8, 0x52, 0x14, 0x10,				// 05 mov ecx, lock
	0xE8, 0x71, 0xEC, 0xF2, 0xFF,				// 0A call Enter
	0xA1, 0xB8, 0x52, 0x14, 0x10,				// 0F mov eax, [free.num]
	0xBE, 0x01, 0x00, 0x00, 0x00,				// 14 mov esi, 1
	0x85, 0xC0, 0x74, 0x25,						// 19 none: 42
	0x8B, 0x0D, 0xB4, 0x52, 0x14, 0x10,			// 1D mov ecx, [free.keys]
	0x83, 0xC0, 0xFF,							// 23 add eax, -1
	0x8B, 0x31,									// 26 mov esi, [ecx]
	0xA3, 0xB8, 0x52, 0x14, 0x10,				// 28 mov [free.num], eax
	0x74, 0x27,									// 2D was the only one: 56
	0xC1, 0xE0, 0x02, 0x50, 0x8D, 0x41, 0x04, 0x50, 0x51,
	0xE8, 0x45, 0x94, 0x00, 0x00,				// 38 call memmove(keys, keys + 1, num * 4)
	0x83, 0xC4, 0x0C, 0xEB, 0x14,
	0x8B, 0x0D, 0xA0, 0x52, 0x14, 0x10,			// 42 mov ecx, [used.num]
	0x85, 0xC9, 0x74, 0x0A,
	0xA1, 0x9C, 0x52, 0x14, 0x10,				// 4C mov eax, [used.keys]
	0x8B, 0x74, 0x88, 0xFC, 0x46,				// 51 mov esi, [eax + ecx * 4 - 4], inc esi
	0x8B, 0x0D, 0xCC, 0x52, 0x14, 0x10,			// 56 mov ecx, [lock + 4]
	0x8B, 0xC6, 0x83, 0xE9, 0x01,
	0x89, 0x0D, 0xCC, 0x52, 0x14, 0x10,
	0x75, 0x0A,
	0xC7, 0x05, 0xC8, 0x52, 0x14, 0x10, 0x00, 0x00, 0x00, 0x00,
	0x5E, 0x8B, 0xE5, 0x5D, 0xC3 };
static const int kAddresses[] = { 0x06, 0x10, 0x1F, 0x29, 0x44, 0x4D, 0x58, 0x63, 0x6B };
static const int kEnterCall = 0x0B, kMoveCall = 0x39;

struct Map		// VarMap<StringVar>, VarMap<ArrayVar>
{
	uint32_t	buckets[3];
	IdSet		used, temp, avail;
	uint32_t	cache[2];
	uint32_t	owner, entered;
};
static_assert(sizeof(Map) == 64, "VarMap is 64 bytes in xNVSE");

static uint64_t g_moved;		// bytes moved inside the lists

static void __attribute__((thiscall)) Enter(uint32_t *lock) { lock[0] = 1234; lock[1]++; }
static void *Move(void *to, const void *from, size_t bytes) { g_moved += bytes; return memmove(to, from, bytes); }

static void Insert(IdSet &s, uint32_t id)
{
	if (s.num == s.alloc) s.keys = (uint32_t *)realloc(s.keys, (s.alloc = s.alloc ? s.alloc * 2 : 4) * 4);
	uint32_t *p = std::lower_bound(s.keys, s.keys + s.num, id);
	if (p < s.keys + s.num && *p == id) return;
	if (size_t rest = s.keys + s.num - p) Move(p + 1, p, rest * 4);
	*p = id;
	s.num++;
}
static void Erase(IdSet &s, uint32_t id)
{
	uint32_t *p = std::lower_bound(s.keys, s.keys + s.num, id);
	if (p == s.keys + s.num || *p != id) return;
	s.num--;
	if (size_t rest = s.keys + s.num - p) Move(p, p + 1, rest * 4);
}

// a piece of xNVSE: both maps and the code of both. The string code lies behind the array code, as in the DLL.
struct Nvse
{
	static const int kSize = 4096, kArraysAt = 0x340, kStringsAt = 0x9C3;
	Map		strings = {}, arrays = {};
	uint8_t	*code;

	Nvse()
	{
#ifdef _WIN32
		code = (uint8_t *)VirtualAlloc(nullptr, kSize, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
#else
		code = (uint8_t *)mmap(nullptr, kSize, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
#endif
		memset(code, 0xCC, kSize);
		Put(kArraysAt, arrays);
		Put(kStringsAt, strings);
	}
	void Put(int at, Map &map)
	{
		uint8_t *p = code + at;
		memcpy(p, kGetUnusedId, sizeof kGetUnusedId);
		for (int a : kAddresses) *(uint32_t *)(p + a) += (uint32_t)&map - kMapAt;
		*(uint32_t *)(p + kEnterCall) = (uint32_t)&Enter - (uint32_t)(p + kEnterCall + 4);
		*(uint32_t *)(p + kMoveCall) = (uint32_t)&Move - (uint32_t)(p + kMoveCall + 4);
	}
	bool Fix()
	{
		uint8_t *at[2];
		if (FindIdCode(code, kSize, at) != 2) return false;
		PatchIdCode(at[0]);
		PatchIdCode(at[1]);
		return true;
	}
	uint32_t UnusedId(Map &map) { return ((uint32_t(*)())(code + (&map == &strings ? kStringsAt : kArraysAt)))(); }

	// what xNVSE does for a new variable and for a deleted one
	uint32_t New(Map &map, bool temp = false)
	{
		uint32_t id = UnusedId(map);
		Insert(map.used, id);
		if (temp) Insert(map.temp, id);
		return id;
	}
	static void Delete(Map &map, uint32_t id)
	{
		Erase(map.used, id);
		Erase(map.temp, id);
		Insert(map.avail, id);
	}
};

static void Fill(IdSet &s, uint32_t from, uint32_t to, const std::set<uint32_t> &without = {})
{
	for (uint32_t i = from; i <= to; i++)
		if (!without.count(i)) Insert(s, i);
}

// ---------------------------------------------------------------- the tests
static int g_failed;
#define CHECK(what, ...) do { if (!(what)) { g_failed++; printf("  FAILED line %d: %s: ", __LINE__, #what); printf(__VA_ARGS__); printf("\n"); return; } } while (0)

static void FindsBothPlaces()
{
	Nvse n;
	uint8_t *at[2] = {};
	int found = FindIdCode(n.code, n.kSize, at);
	CHECK(found == 2, "found %d", found);
}

// What makes a list long is not known: the log gets a line when one is long, and again each time it has doubled.
// (Runs before the other tests: the longest list so far is kept for the whole session.)
static void LongListsAreReportedWhenTheyDouble()
{
	Nvse n;
	n.Fix();
	LongList l = {};
	auto pile = [&](Map &map, uint32_t ids) {
		Fill(map.used, 1, 3);
		Fill(map.avail, 4, ids + 3);
		n.New(map);
	};
	pile(n.arrays, 5000);
	CHECK(!NextLongList(&l), "5000 ids reported");
	pile(n.strings, 9000);
	CHECK(NextLongList(&l), "9000 ids not reported");
	CHECK(l.at == (uint32_t)&n.strings.avail && l.free == 9000 && l.used == 3, "strings %d, %u free, %u in use", l.at == (uint32_t)&n.strings.avail, l.free, l.used);
	CHECK(!NextLongList(&l), "reported twice");
	pile(n.strings, 17000);
	CHECK(!NextLongList(&l), "17000 ids reported after 9000");
	pile(n.arrays, 18000);
	CHECK(NextLongList(&l) && l.at == (uint32_t)&n.arrays.avail && l.free == 18000, "18000 array ids not reported");
}

// the 8 seconds of the slow skin switch: one string alive with a high id, tens of thousands of free ids below it
static void NewStringMovesAlmostNothingInALongList()
{
	Nvse n;
	n.Fix();
	Insert(n.strings.used, 60000);
	Fill(n.strings.avail, 1, 59999);
	g_moved = 0;
	for (int i = 0; i < 1000; i++) n.Delete(n.strings, n.New(n.strings, true));
	CHECK(g_moved < 1000 * 64, "%llu bytes moved for 1000 strings", (unsigned long long)g_moved);
}

// after a pile of strings is gone nothing holds the high ids: they are not worth a list
static void FreeIdsAboveTheHighestInUseAreForgottenButAFew()
{
	Nvse n;
	n.Fix();
	Fill(n.strings.used, 1, 10);
	Fill(n.strings.avail, 11, 60000);
	uint32_t a = n.New(n.strings), b = n.New(n.strings);
	CHECK(a == 11 && b == 12, "%u, %u", a, b);
	CHECK(n.strings.avail.num > 0 && n.strings.avail.num <= 1024, "%u still listed", n.strings.avail.num);
}

// xNVSE asks for the id under its lock and puts the variable in the map under it again: a second thread may ask in
// between. While free ids are listed both get one of their own.
static void TwoThreadsAtOnceGetTwoIds()
{
	for (uint32_t top : { 10u, 1500u, 60001u })
	{
		Nvse n;
		n.Fix();
		Fill(n.arrays.used, 1, 10);
		Insert(n.arrays.used, top);
		Fill(n.arrays.avail, 11, 60000, { top });
		uint32_t a = n.UnusedId(n.arrays), b = n.UnusedId(n.arrays);
		CHECK(a != b, "both got %u (highest in use %u)", a, top);
	}
}

static void FewFreeIdsAreUsedLowestFirst()
{
	Nvse n;
	n.Fix();
	Fill(n.strings.used, 1, 2000, { 5, 17, 900 });
	Fill(n.strings.avail, 5, 5);
	Fill(n.strings.avail, 17, 17);
	Fill(n.strings.avail, 900, 900);
	Ids got;
	for (int i = 0; i < 4; i++) got.push_back(n.New(n.strings));
	CHECK(got == Ids({ 5, 17, 900, 2001 }), "%u %u %u %u", got[0], got[1], got[2], got[3]);
}

static void EveryFreeIdIsGivenOnce()
{
	Nvse n;
	n.Fix();
	Insert(n.strings.used, 20000);
	Fill(n.strings.avail, 1, 19999);
	std::set<uint32_t> got;
	for (int i = 0; i < 19999; i++) got.insert(n.New(n.strings));
	CHECK(got.size() == 19999 && *got.begin() == 1 && *got.rbegin() == 19999, "%u ids, %u to %u", (unsigned)got.size(), *got.begin(), *got.rbegin());
	uint32_t next = n.New(n.strings);
	CHECK(next == 20001, "then %u", next);
}

static void FirstIdIsOne()
{
	Nvse n;
	n.Fix();
	uint32_t a = n.New(n.strings);
	n.Delete(n.strings, a);
	uint32_t b = n.New(n.strings);
	CHECK(a == 1 && b == 1, "%u, then %u", a, b);
}

// strings and arrays come and go for a long time, sometimes in big piles
static void NoIdIsEverInUseTwice()
{
	Nvse n;
	n.Fix();
	std::mt19937 rnd(20261222);
	std::set<uint32_t> alive[2];
	Map *map[2] = { &n.strings, &n.arrays };
	for (int step = 0; step < 4000; step++)
	{
		int m = rnd() % 2;
		int count = rnd() % 100 ? rnd() % 20 : 1500 + rnd() % 3000;
		bool make = rnd() % 2;
		for (int i = 0; i < count; i++)
			if (make)
			{
				uint32_t id = n.New(*map[m], rnd() % 2);
				CHECK(id && alive[m].insert(id).second, "step %d: map %d gave %u again", step, m, id);
			}
			else if (!alive[m].empty())
			{
				auto it = alive[m].lower_bound(rnd() % (*alive[m].rbegin() + 1));
				n.Delete(*map[m], *it);
				alive[m].erase(it);
			}
		const IdSet &u = map[m]->used, &f = map[m]->avail;
		CHECK(Ids(u.keys, u.keys + u.num) == Ids(alive[m].begin(), alive[m].end()), "step %d: the ids in use are wrong", step);
		CHECK(std::adjacent_find(f.keys, f.keys + f.num, std::greater_equal<uint32_t>()) == f.keys + f.num, "step %d: free list not sorted", step);
		for (uint32_t i = 0; i < f.num; i++) CHECK(!alive[m].count(f.keys[i]), "step %d: %u is free and in use", step, f.keys[i]);
		CHECK(!map[m]->entered && !map[m]->owner, "step %d: the lock stays closed", step);
	}
}

// ids of strings that live on are written into the save game, and a load does not list the gaps between them as free.
// So a rule that gives such strings high ids lets the numbers grow with every load, without end.
static uint32_t HighestIdAfterSessions(bool fix)
{
	std::mt19937 rnd(7);
	Ids saved;
	for (int session = 0; session < 60; session++)
	{
		Nvse n;
		if (fix) n.Fix();
		for (uint32_t id : saved) Insert(n.strings.used, id);
		for (int round = 0; round < 6; round++)
		{
			Ids pile;
			for (int i = 3000 + rnd() % 3000; i; i--) pile.push_back(n.New(n.strings, true));
			for (uint32_t id : pile) n.Delete(n.strings, id);
			for (int i = 0; i < 3; i++)
			{
				if (saved.size() > 200)
				{
					size_t old = rnd() % saved.size();
					n.Delete(n.strings, saved[old]);
					saved.erase(saved.begin() + old);
				}
				saved.push_back(n.New(n.strings));
			}
		}
	}
	return *std::max_element(saved.begin(), saved.end());
}
static void IdsDoNotGrowWithEveryLoad()
{
	uint32_t before = HighestIdAfterSessions(false), after = HighestIdAfterSessions(true);
	CHECK(after <= before, "highest id %u, with xNVSE's own rule %u", after, before);
}

// another xNVSE: any other byte in the code means that it may do something else
static void OtherCodeIsLeftAlone()
{
	uint8_t *at[2];
	std::set<int> address;
	for (int a : { 0x10, 0x1F, 0x29, kMoveCall, 0x44, 0x4D })
		for (int i = 0; i < 4; i++) address.insert(a + i);
	for (int i = 0x0F; i < 0x56; i++)
	{
		Nvse n;
		n.code[n.kStringsAt + i] ^= address.count(i) ? 0x10 : 0x01;
		if (i >= kMoveCall && i < kMoveCall + 4) continue;		// where memmove is does not matter
		int found = FindIdCode(n.code, n.kSize, at);
		CHECK(found == 1, "byte %02X changed: found %d", i, found);
	}
}

static void ReadsNothingBehindTheCode()
{
	Nvse n;
	uint8_t *at[2];
	for (int cut = 0; cut < 0x56; cut++)
	{
		int found = FindIdCode(n.code, n.kStringsAt + cut, at);
		CHECK(found == 1, "%02X bytes of the second: found %d", cut, found);
	}
}

int main()
{
	setvbuf(stdout, nullptr, _IONBF, 0);
	static const struct { const char *name; void (*run)(); } kTests[] = {
		{ "long lists are reported when they double", LongListsAreReportedWhenTheyDouble },
		{ "finds both places", FindsBothPlaces },
		{ "a new string moves almost nothing in a long list", NewStringMovesAlmostNothingInALongList },
		{ "free ids above the highest one in use are forgotten, but a few", FreeIdsAboveTheHighestInUseAreForgottenButAFew },
		{ "two threads at once get two ids", TwoThreadsAtOnceGetTwoIds },
		{ "few free ids are used lowest first", FewFreeIdsAreUsedLowestFirst },
		{ "every free id is given once", EveryFreeIdIsGivenOnce },
		{ "the first id is 1", FirstIdIsOne },
		{ "no id is ever in use twice", NoIdIsEverInUseTwice },
		{ "ids do not grow with every load", IdsDoNotGrowWithEveryLoad },
		{ "other code is left alone", OtherCodeIsLeftAlone },
		{ "reads nothing behind the code", ReadsNothingBehindTheCode },
	};
	for (auto &t : kTests)
	{
		int before = g_failed;
		t.run();
		printf("%s  %s\n", g_failed == before ? "ok    " : "FAILED", t.name);
	}
	printf("%d of %d failed\n", g_failed, (int)(sizeof kTests / sizeof *kTests));
	return g_failed != 0;
}
