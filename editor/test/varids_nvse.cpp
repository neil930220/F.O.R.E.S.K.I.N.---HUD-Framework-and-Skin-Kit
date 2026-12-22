// FORESKIN.dll and the real xNVSE without the game: loads a copy of nvse_1_4.dll 6.4.9 (sha256 e82c5d348bac255a...), then
// FORESKIN.dll as xNVSE would, and makes strings and arrays with xNVSE's own functions before and after.
//   varids_nvse.exe         new strings and arrays must be fast afterwards, and every string right
//   varids_nvse.exe off     [Debug] NoIdFix=1 in FORESKIN.ini: must change nothing
//   varids_nvse.exe other   one byte of xNVSE's code is another one: must change nothing
// Run it in a folder of its own with FORESKIN.dll, a copy of nvse_1_4.dll and one of the game prefix's VCRUNTIME140.dll
// (WINEDLLOVERRIDES=vcruntime140=n: wine's own moves memory in another way), or: sh editor/test/run.sh <folder>
#include "../src/nvse_min.h"
#include <windows.h>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <map>
#include <random>
#include <string>
#include <vector>

// ---------------------------------------------------------------- xNVSE 6.4.9 (addresses from nvse_1_4.pdb)
static uint8_t *g_nvse;
template <class F> static F At(uint32_t rva) { return (F)(g_nvse + rva); }

static uint32_t NewString(const char *text, bool temp) { return At<uint32_t(__stdcall *)(uint8_t, const char *, bool, void **)>(0xD4A00)(1, text, temp, nullptr); }
static const char *StringText(uint32_t id)
{
	struct Text { union { char here[16]; const char *there; }; uint32_t length, room; } *t = At<Text *(__stdcall *)(uint32_t)>(0x439A0)(id);
	return !t ? nullptr : t->room > 15 ? t->there : t->here;
}
static void DeleteString(uint32_t id) { At<void(__attribute__((thiscall)) *)(void *, uint32_t)>(0xAE4B0)(At<void *>(0x145290), id); }
static void CleanStrings() { At<void (*)()>(0xD4E10)(); }		// xNVSE does it once a frame: temporary strings go
static uint32_t NewArray() { return ((uint32_t *)At<void *(__stdcall *)(uint32_t, bool, uint8_t)>(0x7F90)(1, true, 1))[4]; }
static void DeleteArray(uint32_t id) { At<void(__attribute__((thiscall)) *)(void *, uint32_t)>(0x9B50)(At<void *>(0x13C130), id); }

struct Range { uint32_t from, to; };
static const Range kArrays = { 0x7FC9, 0x7FE8 }, kStrings = { 0xD50B3, 0xD50D2 };	// what may change

// ---------------------------------------------------------------- the game's side
static std::string g_dir;
static void *QueryInterface(uint32_t) { return nullptr; }		// no messages, no scripts: FORESKIN stops there
static PluginHandle GetPluginHandle() { return 1; }
static const char *GetRuntimeDirectory() { return g_dir.c_str(); }

static bool LoadForeskin()
{
	HMODULE dll = LoadLibraryA((g_dir + "FORESKIN.dll").c_str());
	if (!dll) return printf("FORESKIN.dll does not load: %lu\n", GetLastError()), false;
	NVSEInterface nvse = {};
	nvse.nvseVersion = 0x06040090;
	nvse.runtimeVersion = 0x040020D0;
	nvse.RegisterCommand = g_nvse + 0x1000;
	nvse.QueryInterface = QueryInterface;
	nvse.GetPluginHandle = GetPluginHandle;
	nvse.GetRuntimeDirectory = GetRuntimeDirectory;
	PluginInfo info = {};
	auto query = (bool (*)(const NVSEInterface *, PluginInfo *))GetProcAddress(dll, "NVSEPlugin_Query");
	auto load = (bool (*)(NVSEInterface *))GetProcAddress(dll, "NVSEPlugin_Load");
	return query && load && query(&nvse, &info) && load(&nvse);
}

// ---------------------------------------------------------------- measuring and checking
static int g_failed;
static bool Check(bool good, const char *what)
{
	printf("%s  %s\n", good ? "ok    " : "FAILED", what);
	g_failed += !good;
	return good;
}

static double Now()
{
	LARGE_INTEGER t, f;
	QueryPerformanceCounter(&t);
	QueryPerformanceFrequency(&f);
	return t.QuadPart * 1e6 / f.QuadPart;
}

// microseconds for one more variable and its end, with this many free ids below one that is in use
template <class New, class Delete> static double Micros(uint32_t freeIds, New make, Delete end)
{
	std::vector<uint32_t> pile;
	for (uint32_t i = 0; i < freeIds; i++) pile.push_back(make());
	uint32_t last = make();
	std::sort(pile.begin(), pile.end());
	while (!pile.empty()) end(pile.back()), pile.pop_back();
	double t = Now();
	for (int i = 0; i < 2000; i++) end(make());
	t = Now() - t;
	end(last);
	return t / 2000;
}

static const uint32_t kSizes[] = { 1000, 10000, 50000, 100000 };
static void Measure(const char *when, double us[2])
{
	for (uint32_t n : kSizes)
	{
		us[0] = Micros(n, [] { return NewString("text", false); }, DeleteString);
		us[1] = Micros(n, NewArray, DeleteArray);
		printf("        %s, %6u free ids: %8.3f us a string, %8.3f us an array\n", when, n, us[0], us[1]);
	}
}

// a frame in which nothing is freed (xNVSE in a fight), then the clean-up at its end
static void MeasurePile(const char *when)
{
	double start = Now();
	for (int i = 0; i < 60000; i++) NewString("text", true);
	double made = Now();
	CleanStrings();
	printf("        %s, 60000 temporary strings: %.0f ms to make, %.0f ms to clean up\n", when, (made - start) / 1000, (Now() - made) / 1000);
}

static bool StringsStayRight()
{
	std::mt19937 rnd(1);
	std::map<uint32_t, std::string> alive, temps;
	auto wrong = [](std::map<uint32_t, std::string> &m) {
		for (auto &s : m)
			if (const char *t = StringText(s.first)) { if (s.second != t) return true; }
			else return true;
		return false;
	};
	for (int step = 0; step < 300000; step++)
	{
		int what = rnd() % 8;
		if (what < 4)
		{
			bool temp = what == 3;
			int count = temp && rnd() % 5000 == 0 ? 40000 : 1;		// sometimes a pile, as in a fight
			for (int i = 0; i < count; i++)
			{
				std::string text = "string " + std::to_string(step) + "/" + std::to_string(i) + std::string(rnd() % 30, '.');
				uint32_t id = NewString(text.c_str(), temp);
				if (!id || alive.count(id) || temps.count(id)) return printf("        step %d: id %u is in use\n", step, id), false;
				(temp ? temps : alive)[id] = text;
			}
		}
		else if (what < 7 && !alive.empty())
		{
			auto it = alive.lower_bound(rnd() % (alive.rbegin()->first + 1));
			if (it->second != StringText(it->first)) return printf("        step %d: string %u is \"%s\"\n", step, it->first, StringText(it->first)), false;
			DeleteString(it->first);
			if (StringText(it->first)) return printf("        step %d: string %u is still there\n", step, it->first), false;
			alive.erase(it);
		}
		else if (rnd() % 100 == 0)
		{
			if (wrong(temps)) return printf("        step %d: a temporary string is wrong\n", step), false;
			CleanStrings();
			for (auto &t : temps)
				if (StringText(t.first)) return printf("        step %d: temporary string %u is still there\n", step, t.first), false;
			temps.clear();
		}
	}
	CleanStrings();
	if (wrong(alive)) return printf("        a string is wrong at the end\n"), false;
	printf("        %u strings alive at the end, highest id %u\n", (unsigned)alive.size(), alive.rbegin()->first);
	for (auto &s : alive) DeleteString(s.first);
	return true;
}

static bool ArraysStayApart()
{
	std::mt19937 rnd(2);
	std::map<uint32_t, bool> alive;
	for (int step = 0; step < 100000; step++)
		if (rnd() % 2)
			for (int i = rnd() % 5000 ? 1 : 10000; i; i--)
			{
				uint32_t id = NewArray();
				if (!id || !alive.emplace(id, true).second) return printf("        step %d: array %u is in use\n", step, id), false;
			}
		else if (!alive.empty())
		{
			auto it = alive.lower_bound(rnd() % (alive.rbegin()->first + 1));
			DeleteArray(it->first);
			alive.erase(it);
		}
	printf("        %u arrays alive at the end, highest id %u\n", (unsigned)alive.size(), alive.rbegin()->first);
	for (auto &a : alive) DeleteArray(a.first);
	return true;
}

static uint32_t Protection(uint32_t rva)
{
	MEMORY_BASIC_INFORMATION m = {};
	VirtualQuery(g_nvse + rva, &m, sizeof m);
	return m.Protect;
}

int main(int argc, char **argv)
{
	setvbuf(stdout, nullptr, _IONBF, 0);
	std::string mode = argc > 1 ? argv[1] : "";
	char here[MAX_PATH];
	GetCurrentDirectoryA(sizeof here, here);
	g_dir = std::string(here) + "\\";
	for (const char *d : { "Data", "Data\\Config", "Data\\Config\\FORESKIN" }) CreateDirectoryA((g_dir + d).c_str(), nullptr);
	if (FILE *f = fopen((g_dir + "Data\\Config\\FORESKIN\\FORESKIN.ini").c_str(), "w"))
	{
		fprintf(f, "[General]\nSkin=None\n[Debug]\n%s", mode == "off" ? "NoIdFix=1\n" : "");
		fclose(f);
	}
	g_nvse = (uint8_t *)LoadLibraryA((g_dir + "nvse_1_4.dll").c_str());
	if (!g_nvse) return printf("nvse_1_4.dll does not load: %lu\n", GetLastError()), 2;
	auto nt = (IMAGE_NT_HEADERS *)(g_nvse + ((IMAGE_DOS_HEADER *)g_nvse)->e_lfanew);
	uint32_t code = nt->OptionalHeader.BaseOfCode, size = nt->OptionalHeader.SizeOfCode;
	if (code + size < 0xDE000 || memcmp(g_nvse + 0xD5090, "\x55\x8B\xEC\x51\x56\xB9", 6)) return printf("this is not nvse_1_4.dll 6.4.9\n"), 2;

	double before[2] = {}, after[2] = {};
	if (mode == "") Measure("before", before), MeasurePile("before");
	if (mode == "other")
	{
		DWORD old;
		VirtualProtect(g_nvse + 0xD50C1, 1, PAGE_EXECUTE_READWRITE, &old);
		g_nvse[0xD50C1] ^= 1;		// shl eax, 3
		VirtualProtect(g_nvse + 0xD50C1, 1, old, &old);
	}
	std::vector<uint8_t> text(g_nvse + code, g_nvse + code + size);
	uint32_t protect[2] = { Protection(kArrays.from), Protection(kStrings.from) };

	if (!Check(LoadForeskin(), "FORESKIN.dll loads as a plugin")) return 1;

	uint32_t changed[2] = {}, elsewhere = 0;
	for (uint32_t i = 0; i < size; i++)
		if (g_nvse[code + i] != text[i])
		{
			uint32_t at = code + i;
			if (at >= kArrays.from && at < kArrays.to) changed[0]++;
			else if (at >= kStrings.from && at < kStrings.to) changed[1]++;
			else elsewhere++;
		}
	printf("        bytes changed: arrays %u, strings %u, elsewhere %u\n", changed[0], changed[1], elsewhere);
	Check(!elsewhere, "nothing else in xNVSE's code is changed");
	Check(Protection(kArrays.from) == protect[0] && Protection(kStrings.from) == protect[1], "the code is write-protected as before");
	if (mode != "") Check(!changed[0] && !changed[1], "xNVSE is left alone");
	else
	{
		Check(changed[0] && changed[1], "both places are changed");
		Measure("after ", after);
		MeasurePile("after ");
		Check(after[0] < before[0] / 10, "strings: 10 times faster at 100,000 free ids");
		Check(after[1] < before[1] / 10, "arrays: 10 times faster at 100,000 free ids");
		Check(StringsStayRight(), "300,000 steps with strings: every text right, no id twice");
		Check(ArraysStayApart(), "100,000 steps with arrays: no id twice");
	}
	if (FILE *f = fopen((g_dir + "FORESKIN_editor.log").c_str(), "r"))
	{
		for (char line[400]; fgets(line, sizeof line, f);)
			if (strstr(line, "xNVSE ids")) printf("        log: %s", line);
		fclose(f);
	}
	printf("%d failed\n", g_failed);
	fflush(stdout);
	TerminateProcess(GetCurrentProcess(), g_failed != 0);		// xNVSE's own end needs the game
	return 0;
}
