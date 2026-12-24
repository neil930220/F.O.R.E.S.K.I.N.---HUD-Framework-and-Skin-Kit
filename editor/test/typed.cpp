// B.A.N.K.'s SEARCH text (editor/bank/typed.h) without the game:
//   g++ -std=c++17 -Wall -Wextra -o /tmp/typed editor/test/typed.cpp && /tmp/typed
#include "../bank/typed.h"
#include <cstdio>

static int bad = 0;
static void Is(const char *what, const std::string &a, const std::string &b)
{
	if (a != b) bad++;
	printf("%s  %s (\"%s\", wanted \"%s\")\n", a == b ? "ok " : "BAD", what, a.c_str(), b.c_str());
}

int main()
{
	Typed t;
	t.Start(" ");
	Is("empty", t.Shown(), " ");
	t.Letter(' ');
	Is("no blank first", t.Shown(), " ");
	for (char c : std::string("STIM PAK")) t.Letter(c);
	Is("in order", t.Shown(), "STIM PAK");
	Is("keys", std::to_string(t.keys), "8");
	t.Letter('%');
	Is("no %", t.Shown(), "STIM PAK");
	t.BackDown(1000);
	Is("Backspace", t.Shown(), "STIM PA");
	t.Tick(1300);
	Is("not yet", t.Shown(), "STIM PA");
	t.Tick(1400);
	t.Tick(1420);
	Is("held: one", t.Shown(), "STIM P");
	t.Tick(1440);
	Is("held: two", t.Shown(), "STIM ");
	t.back = false;
	t.Tick(3000);
	Is("let go", t.Shown(), "STIM ");
	t.Start("10MM");
	for (int i = 0; i < 30; i++) t.Letter('A');
	Is("20 at most", std::to_string(t.text.size()), "20");
	t.Start("A");
	t.BackDown(0xFFFFFF00u);
	t.Letter('B');
	t.Tick(0x00000100u);
	Is("over the clock's end", t.Shown(), " ");
	Is("pad 7", std::string(1, (char)Typed::Pad(71)), "7");
	Is("pad 0", std::string(1, (char)Typed::Pad(82)), "0");
	Is("pad .", std::string(1, (char)Typed::Pad(83)), ".");
	Is("pad -", std::string(1, (char)Typed::Pad(74)), "-");
	printf(bad ? "%d BAD\n" : "all fine\n", bad);
	return bad ? 1 : 0;
}
