#include "varids.h"
#include <algorithm>
#include <cstring>

// Up to this many free ids xNVSE's own way stays: a string costs 0.8 us at 1000 free ids, 40 us at 50,000.
static const uint32_t kFew = 1024;

static LongList g_longest;
static uint8_t *g_nvse;

// The id for a new variable. xNVSE calls it with its lock held and at least one id in the list.
static uint32_t __attribute__((fastcall)) TakeId(IdSet *avail)
{
	const IdSet *used = avail - 2;		// VarMap: usedIDs, tempIDs, availableIDs
	uint32_t top = used->num ? used->keys[used->num - 1] : 0;
	uint32_t *ids = avail->keys;
	if (avail->num > g_longest.free) g_longest = { (uint32_t)avail - (uint32_t)g_nvse, avail->num, used->num };
	// a long list is not needed above the highest id in use: without that part xNVSE counts on from there. A few stay,
	// so that the id given out is one taken from the list, as in xNVSE: it cannot be given to a second thread that asks
	// before the first one's variable is in the map.
	uint32_t n = (uint32_t)(std::upper_bound(ids, ids + avail->num, top) - ids);
	n = std::max(n, std::min(avail->num, kFew));
	avail->num = n - 1;
	if (n > kFew) return ids[n - 1];
	uint32_t first = ids[0];
	memmove(ids, ids + 1, (n - 1) * sizeof *ids);
	return first;
}

// xNVSE 6.4.9, VarMap<T>::GetUnusedID between its lock and unlock (nvse_1_4.dll +D509F strings, +7FB5 arrays)
enum { X = -1 };		// part of an address
static const short kCode[] = {
	0xA1, X, X, X, X,				// 00 mov eax, [avail.num]
	0xBE, 1, 0, 0, 0,				// 05 mov esi, 1
	0x85, 0xC0, 0x74, 0x25,			// 0A if (!eax) goto 33
	0x8B, 0x0D, X, X, X, X,			// 0E mov ecx, [avail.keys]
	0x83, 0xC0, 0xFF,				// 14 add eax, -1
	0x8B, 0x31,						// 17 mov esi, [ecx]
	0xA3, X, X, X, X,				// 19 mov [avail.num], eax
	0x74, 0x27,						// 1E if (!eax) goto 47
	0xC1, 0xE0, 2, 0x50,			// 20 push eax * 4
	0x8D, 0x41, 4, 0x50, 0x51,		// 24 push ecx + 4, push ecx
	0xE8, X, X, X, X,				// 29 call memmove
	0x83, 0xC4, 0x0C, 0xEB, 0x14,	// 2E goto 47
	0x8B, 0x0D, X, X, X, X,			// 33 mov ecx, [used.num]
	0x85, 0xC9, 0x74, 0x0A,			// 39 if (!ecx) goto 47
	0xA1, X, X, X, X,				// 3D mov eax, [used.keys]
	0x8B, 0x74, 0x88, 0xFC, 0x46,	// 42 mov esi, [eax + ecx * 4 - 4], inc esi
};									// 47 esi = the id
static const int kCodeSize = sizeof kCode / sizeof *kCode;

static uint32_t U32(const uint8_t *p)
{
	uint32_t v;
	memcpy(&v, p, 4);
	return v;
}

static bool IsIdCode(const uint8_t *p)
{
	for (int i = 0; i < kCodeSize; i++)
		if (kCode[i] != X && p[i] != kCode[i]) return false;
	uint32_t avail = U32(p + 0x10), used = avail - 2 * sizeof(IdSet);
	return U32(p + 0x01) == avail + 4 && U32(p + 0x1A) == avail + 4 && U32(p + 0x35) == used + 4 && U32(p + 0x3E) == used;
}

int FindIdCode(uint8_t *code, size_t size, uint8_t *at[2])
{
	int found = 0;
	for (size_t i = 0; i + kCodeSize <= size; i++)
		if (IsIdCode(code + i))
		{
			if (found < 2) at[found] = code + i;
			found++;
		}
	return found;
}

void PatchIdCode(uint8_t *at)
{
	uint8_t *p = at + 0x14;
	uint32_t avail = U32(at + 0x10), call = (uint32_t)&TakeId - (uint32_t)(p + 10);
	memset(p, 0xCC, 0x33 - 0x14);
	p[0] = 0xB9;					// mov ecx, avail
	memcpy(p + 1, &avail, 4);
	p[5] = 0xE8;					// call TakeId
	memcpy(p + 6, &call, 4);
	p[10] = 0x8B, p[11] = 0xF0;		// mov esi, eax
	p[12] = 0xEB, p[13] = 0x25;		// goto 47
}

#ifdef _WIN32
#include <windows.h>

int FixVarIds(const void *inNvse)
{
	HMODULE dll = nullptr;
	GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (const char *)inNvse, &dll);
	if (!dll) return 0;
	uint8_t *base = (uint8_t *)dll, *at[2];
	const IMAGE_SECTION_HEADER *text = IMAGE_FIRST_SECTION((const IMAGE_NT_HEADERS *)(base + ((const IMAGE_DOS_HEADER *)base)->e_lfanew));
	int found = FindIdCode(base + text->VirtualAddress, text->Misc.VirtualSize, at);
	if (found != 2) return found;
	DWORD old[2], rw;
	for (int i = 0; i < 2; i++)
		if (!VirtualProtect(at[i], kCodeSize, PAGE_EXECUTE_READWRITE, &old[i]))
		{
			int error = (int)GetLastError();
			if (i) VirtualProtect(at[0], kCodeSize, old[0], &rw);
			return -error;
		}
	g_nvse = base;
	for (int i = 1; i >= 0; i--)
	{
		PatchIdCode(at[i]);
		FlushInstructionCache(GetCurrentProcess(), at[i], kCodeSize);
		VirtualProtect(at[i], kCodeSize, old[i], &rw);
	}
	return 2;
}
#endif

bool NextLongList(LongList *out)
{
	static uint32_t next = 8192;
	if (g_longest.free < next) return false;
	*out = g_longest;
	next = g_longest.free * 2;
	return true;
}
