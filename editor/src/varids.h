// xNVSE keeps the ids of deleted string and array variables in a sorted list and gives a new variable the first one
// (VarMap.h, VarIDs::PopFirst): the whole rest of the list moves down by one number for every new variable. After a pile
// of tens of thousands of strings (a fight, a skin build) every new string costs 40 us instead of 1.5 for the rest of the
// session: a skin switch took 10 s instead of 3 (docs/NOTES.md 2026-12-22). These functions change that one step in
// xNVSE's code in memory.
#pragma once
#include <cstddef>
#include <cstdint>

struct IdSet		// xNVSE Set<UInt32>: sorted, each number once
{
	uint32_t	*keys;
	uint32_t	num, alloc;
};

// The places in xNVSE's code that take an id from a list, one for strings and one for arrays. Gives how many there are;
// anything but 2 = not the xNVSE this was made for, change nothing.
int FindIdCode(uint8_t *code, size_t size, uint8_t *at[2]);

// Changes one of them (the memory must be writable).
void PatchIdCode(uint8_t *at);

// Both steps for the xNVSE that holds this address, before any script runs. 2 = changed. Anything else = nothing changed:
// so many places found, negative = Windows error. xNVSE then calls into this DLL: it must stay loaded.
int FixVarIds(const void *inNvse);

// The longest list an id was taken from: true when it is long (8192 or more) and has doubled since the last true.
struct LongList
{
	uint32_t	at;			// place of the list in nvse_1_4.dll (6.4.9: 1452B4 strings, 13C154 arrays)
	uint32_t	free, used;
};
bool NextLongList(LongList *out);
