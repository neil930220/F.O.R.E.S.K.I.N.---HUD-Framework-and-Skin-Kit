// The SEARCH box's letters (bank.cpp): what a key types with a keyboard layout, as one byte of that language's code page,
// and a search that knows the capitals of that code page. No game code in here: editor/test/letters.cpp checks it.
#pragma once
#include <windows.h>
#include <string>
#include <cstdlib>

struct Letters
{
	unsigned cp = 1252;
	bool ready = false;
	unsigned char low[256];		// byte -> its small letter

	void Use(unsigned codePage)
	{
		if (ready && cp == codePage) return;
		cp = codePage;
		ready = true;
		CPINFO ci;
		bool one = GetCPInfo(cp, &ci) && ci.MaxCharSize == 1;
		for (int i = 0; i < 256; i++)
		{
			low[i] = (unsigned char)((i >= 'A' && i <= 'Z') ? i + 32 : i);
			if (i < 128 || !one) continue;	// (two-byte letters: Chinese, Japanese, Korean have no capitals)
			char c = (char)i;
			wchar_t w = 0;
			if (MultiByteToWideChar(cp, 0, &c, 1, &w, 1) != 1) continue;
			CharLowerBuffW(&w, 1);
			char o[4];
			BOOL lost = FALSE;
			if (WideCharToMultiByte(cp, 0, &w, 1, o, 4, nullptr, &lost) == 1 && !lost) low[i] = (unsigned char)o[0];
		}
	}

	static unsigned CodePageOf(HKL kl)
	{
		char b[8] = "";
		GetLocaleInfoA(MAKELCID(LOWORD((UINT_PTR)kl), SORT_DEFAULT), LOCALE_IDEFAULTANSICODEPAGE, b, sizeof b);
		unsigned c = (unsigned)atoi(b);
		return c ? c : GetACP();	// (0: a language that has none)
	}

	// 0 = the key types no single letter
	int Key(unsigned scan, bool shift, bool altGr, HKL kl)
	{
		UINT vk = MapVirtualKeyExW(scan, MAPVK_VSC_TO_VK_EX, kl);
		if (!vk) return 0;
		BYTE ks[256] = {};
		if (shift) ks[VK_SHIFT] = ks[VK_LSHIFT] = 0x80;
		if (altGr) ks[VK_CONTROL] = ks[VK_LCONTROL] = ks[VK_MENU] = ks[VK_RMENU] = 0x80;	// (Polish letters ...)
		wchar_t w[8];
		// 4: the state of dead keys stays as it is (Windows 10 1607 and newer; ignored before)
		if (ToUnicodeEx(vk, scan, ks, w, 8, 4, kl) != 1 || w[0] < 32) return 0;
		unsigned page = CodePageOf(kl);
		CharUpperBuffW(w, 1);
		char o[4];
		BOOL lost = FALSE;
		if (WideCharToMultiByte(page, 0, w, 1, o, 4, nullptr, &lost) != 1 || lost) return 0;
		if ((unsigned char)o[0] > 127) Use(page);
		return (unsigned char)o[0];
	}

	bool Has(const std::string &name, const std::string &part)
	{
		if (!ready) Use(GetACP());
		if (part.empty()) return true;
		for (size_t i = 0; i + part.size() <= name.size(); i++)
		{
			size_t k = 0;
			while (k < part.size() && low[(unsigned char)name[i + k]] == low[(unsigned char)part[k]]) k++;
			if (k == part.size()) return true;
		}
		return false;
	}
};
