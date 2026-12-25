// The text a player types into B.A.N.K.'s SEARCH box (bank.cpp feeds it the game's own key events, in order). No game code
// and no Windows in here: editor/test/typed.cpp checks it.
#pragma once
#include <string>

struct Typed
{
	static const size_t MOST = 20;	// letters (as Search.gek)
	std::string text;		// without the " " the scripts keep for "empty"
	int keys = 0;			// letters and Backspaces since the last Take
	bool enter = false;
	bool back = false;		// Backspace is held
	unsigned backAt = 0, backLast = 0;

	void Start(const std::string &t)
	{
		text = t == " " ? "" : t;
		keys = 0;
		enter = back = false;
	}
	void Letter(int c)
	{
		if (c < 32 || c > 255 || c == '%') return;	// (% : the scripts' strings are format strings)
		if (c == ' ' && text.empty()) return;
		if (text.size() >= MOST) return;
		text += (char)c;
		keys++;
	}
	void Back()
	{
		if (text.empty()) return;
		text.erase(text.size() - 1);
		keys++;
	}
	void BackDown(unsigned now)
	{
		Back();
		back = true;
		backAt = backLast = now;
	}
	// a held Backspace goes on: after 400 ms, then one letter every 40 ms
	void Tick(unsigned now)
	{
		if (!back || now - backAt < 400 || now - backLast < 40) return;
		backLast = now;
		Back();
	}
	std::string Shown() const { return text.empty() ? " " : text; }

	// the number pad (its keys give no letter through the keyboard layout), else 0
	static int Pad(unsigned scan)
	{
		static const char k[] = "789-456+1230.";
		if (scan >= 71 && scan <= 83) return k[scan - 71];
		if (scan == 55) return '*';
		if (scan == 181) return '/';
		return 0;
	}
};
