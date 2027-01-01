// O.V.U.M. 0.54: the TASKS mini map's view maths (editor/ovum/taskview.h, the very code OVUM.dll runs) outside the
// game. Build and run (any host C++ compiler):
//   c++ -O1 -std=c++17 -o /tmp/tv_test tools/ovum/look/tv_test.cpp && /tmp/tv_test < cases.txt
// One case a line: name W H hasP px py dxw dyw nt tx0 ty0 [tx1 ty1 ...]   (px .. ty = 0..1 of the map picture, the
// main target first; dxw dyw = the way from the player to it in the world, game units, north = +y).
// Out: one line a case with the view and the checks (target / shown player inside the box, picture covers the window
// where the rules ask, dots in order and apart), then the snapshot values for preview.py after "values:".
#include <cstdio>
#include <cstring>
#include <string>
#include "../../../editor/ovum/taskview.h"

static int g_kept = 0, g_all = 0;
int main()
{
	char line[4096];
	int bad = 0, n = 0;
	while (fgets(line, sizeof line, stdin))
	{
		if (line[0] == '#' || strlen(line) < 5) continue;
		char name[128];
		TvIn in = {};
		int hp = 0, used = 0;
		float dxw = 0, dyw = 0;
		if (sscanf(line, "%127s %f %f %d %f %f %f %f %d%n", name, &in.W, &in.H, &hp, &in.px, &in.py, &dxw, &dyw, &in.nt,
				&used) < 9)
			continue;
		in.hasP = hp != 0;
		const char *p = line + used;
		for (int i = 0; i < in.nt && i < 8; i++)
		{
			int u = 0;
			sscanf(p, "%f %f%n", &in.tx[i], &in.ty[i], &u);
			p += u;
		}
		TvOut o;
		TaskView(in, o);
		n++;
		// checks
		std::string why;
		auto inBox = [&](float x, float y) { return x >= 499.9f && x <= 980.1f && y >= 49.9f && y <= in.H - 49.9f; };
		if (!inBox(o.twx[0], o.twy[0])) why += " target-out-of-box";
		if (in.hasP && !inBox(o.pwx, o.pwy)) why += " player-out-of-box";
		if (o.sz < 999.9f || o.sz > 2000.1f) why += " size";
		if (in.hasP && !o.edge)
		{
			float ppx = in.px * o.sz + o.ox, ppy = in.py * o.sz + o.oy;
			if (fabsf(ppx - o.pwx) > 0.01f || fabsf(ppy - o.pwy) > 0.01f) why += " player-moved";
		}
		bool covers = o.ox <= 300.01f && o.ox + o.sz >= in.W - 0.01f && o.oy <= 0.01f && o.oy + o.sz >= in.H - 0.01f;
		for (int i = 1; i < o.nd; i++)
		{
			float a = hypotf(o.dx[i] - o.dx[i - 1], o.dy[i] - o.dy[i - 1]);
			if (a < 11.29f) why += " dots-too-close";
		}
		char words[96] = "";
		if (in.hasP) TvWords(dxw, dyw, words, sizeof words);
		printf("%-26s H %3.0f sz %6.1f off %7.1f %7.1f  target %5.1f %5.1f  player %s %5.1f %5.1f  dots %2d  cover %s  [%s]%s\n",
			name, in.H, o.sz, o.ox, o.oy, o.twx[0], o.twy[0], in.hasP ? (o.edge ? "edge" : "in  ") : "none", o.pwx, o.pwy,
			o.nd, covers ? "yes" : "part", words, why.empty() ? "  OK" : why.c_str());
		{
			int kp[8];
			int k = TvKeep(o, in.nt, kp);
			if (in.nt > 0 && kp[0] != 0) why += " main-not-kept";
			for (int a = 0; a < k; a++)
				for (int b = 0; b < a; b++)
					if (hypotf(o.twx[kp[a]] - o.twx[kp[b]], o.twy[kp[a]] - o.twy[kp[b]]) < 18) why += " rings-overlap";
			g_kept += k;
			g_all += in.nt;
		}
		if (!why.empty()) bad++;
		printf("values: %s Tw/_sz=%g Tw/_ox=%g Tw/_oy=%g Tw/Tg/_has=1 Tw/Tg/_x=%g Tw/Tg/_y=%g", name, o.sz, o.ox, o.oy, o.twx[0],
			o.twy[0]);
		int keep[8];
		int nk = TvKeep(o, in.nt, keep);
		for (int i = 0; i < 8; i++)
			if (i < nk) printf(" Tw/Tq%d/_has=1 Tw/Tq%d/_x=%g Tw/Tq%d/_y=%g Tw/Tq%d/_main=%d", i, i, o.twx[keep[i]], i, o.twy[keep[i]], i, i == 0);
			else printf(" Tw/Tq%d/_has=0", i);
		for (int i = 0; i < 48; i++)
			if (i < o.nd) printf(" Tw/Td%d/_has=1 Tw/Td%d/_x=%g Tw/Td%d/_y=%g", i, i, o.dx[i], i, o.dy[i]);
			else printf(" Tw/Td%d/_has=0", i);
		printf(" Tw/Ty/_has=%d Tw/Ty/_x=%g Tw/Ty/_y=%g Tw/Ty/_edge=%d|%s\n", in.hasP ? 1 : 0, o.pwx, o.pwy, o.edge ? 1 : 0, words);
	}
	fprintf(stderr, "%d case(s), %d failed; targets %d, shown %d (the rest within 18 units of one shown)\n", n, bad, g_all, g_kept);
	return bad ? 1 : 0;
}
