// The SEARCH letters of BANK.dll (editor/bank/letters.h) without the game: capitals and searches in Russian, Polish, Greek and
// Chinese names, keys of the layout in use. Build and run on Windows or wine:
//   editor/llvm-mingw-*/bin/x86_64-w64-mingw32-clang++ -std=c++17 -static -o letters.exe editor/test/letters.cpp
#include "../bank/letters.h"
#include <cstdio>

static int bad = 0;
static void Is(const char *what, long a, long b)
{
	if (a != b) bad++;
	printf("%s  %s (%ld, wanted %ld)\n", a == b ? "ok " : "BAD", what, a, b);
}
static std::string To(unsigned cp, const wchar_t *w)
{
	char b[256];
	int n = WideCharToMultiByte(cp, 0, w, -1, b, 256, nullptr, nullptr);
	return n > 0 ? b : "";
}

int main()
{
	Letters l;
	l.Use(1251);
	std::string name = To(1251, L"\x42f\x434\x435\x440-\x41a\x43e\x43b\x430");	// "Yader-Kola"
	Is("Russian, typed in capitals", l.Has(name, To(1251, L"\x41a\x41e\x41b")), 1);
	Is("Russian, first letter", l.Has(name, To(1251, L"\x42f")), 1);
	Is("Russian, not in it", l.Has(name, To(1251, L"\x41b\x41b")), 0);
	Is("English in a Russian name list", l.Has("Stimpak", "STIM"), 1);
	Is("longer than the name", l.Has("AB", "ABC"), 0);
	Is("empty", l.Has("AB", ""), 1);
	l.Use(1250);
	Is("Polish", l.Has(To(1250, L"\x17b\xf3\x142ty"), To(1250, L"\xd3\x141")), 1);
	l.Use(1253);
	Is("Greek", l.Has(To(1253, L"\x3bd\x3b5\x3c1\x3cc"), To(1253, L"\x39d\x395\x3a1")), 1);
	l.Use(936);
	Is("Chinese, the same bytes", l.Has(To(936, L"\x7597\x4f24\x836f"), To(936, L"\x4f24")), 1);
	Is("code page of Russian", Letters::CodePageOf((HKL)(UINT_PTR)0x04190419), 1251);
	Is("code page of German", Letters::CodePageOf((HKL)(UINT_PTR)0x04070407), 1252);
	Is("code page of Chinese", Letters::CodePageOf((HKL)(UINT_PTR)0x08040804), 936);
	HKL k = GetKeyboardLayout(0);
	printf("layout %p\n", (void *)k);
	Is("US layout: key 30", l.Key(30, false, false, k), 'A');
	Is("US layout: key 2 with Shift", l.Key(2, true, false, k), '!');
	Is("US layout: key 39", l.Key(39, false, false, k), ';');
	Is("no letter: Enter", l.Key(28, false, false, k), 0);
	printf(bad ? "%d BAD\n" : "all fine\n", bad);
	return bad ? 1 : 0;
}
