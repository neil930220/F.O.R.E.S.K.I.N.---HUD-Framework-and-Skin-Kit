// O.V.U.M. 0.54: the TASKS mini map's view (pure maths, no game calls). It is included by ovum.cpp and also by
// tools/ovum/look/tv_test.cpp, which runs it outside the game on real target places from the esm files.
//
// In: the window size W x H (HUD units), the player and the targets as places on the world map picture (0..1 of
// the picture, as OVUM:Map's _fx / _fy). Out: the picture's side sz and offset ox / oy in the window, every
// thing's middle in window units, the dots of the line. The rules (coordinator brief 0.54, Bald's "A" 12-29):
//  - the middle of the player and the main target sits at x 740, y H / 2; sz as large as possible with both inside
//    the box x 500..980, y 50..H-50, limited to 1000..2000;
//  - if they do not fit at 1000: the main target goes to the edge of the box in its direction from the middle, the
//    player is held at the box on the line to the target (edge 1);
//  - then the offset moves so the picture covers the window from x 300 to the right edge and top to bottom where
//    that is possible without pushing the target (or a shown player) out of the box;
//  - dots: from 20 units after the player to 27 before the target, 11.3 apart; more than 48 = wider apart;
//  - TvKeep: a target less than 18 units from one already shown is left out (the main one first).
// No player: the main target at the middle, sz 1500.
#pragma once
#include <cmath>

struct TvIn
{
	float W, H;
	bool hasP;
	float px, py;		// the player, 0..1 of the picture
	int nt;				// targets (at most 8), the main one first
	float tx[8], ty[8];
};
struct TvOut
{
	float sz, ox, oy;
	float pwx, pwy;
	bool edge;
	float twx[8], twy[8];
	int nd;
	float dx[48], dy[48];
};

static inline float TvClamp(float v, float a, float b) { return v < a ? a : v > b ? b : v; }

static void TaskView(const TvIn &in, TvOut &o)
{
	const float BX0 = 500, BX1 = 980, BY0 = 50, BY1 = in.H - 50, CX = 740, CY = in.H * 0.5f;
	o.edge = false;
	o.nd = 0;
	o.pwx = o.pwy = 0;
	float tx = in.tx[0], ty = in.ty[0];
	float twx, twy;		// the main target in the window
	if (!in.hasP)
	{
		o.sz = 1500;
		twx = CX;
		twy = CY;
	}
	else
	{
		float ddx = fabsf(tx - in.px), ddy = fabsf(ty - in.py);
		float sz = 2000;
		if (ddx > 1e-6f && (BX1 - BX0) / ddx < sz) sz = (BX1 - BX0) / ddx;
		if (ddy > 1e-6f && (BY1 - BY0) / ddy < sz) sz = (BY1 - BY0) / ddy;
		float mx = (tx + in.px) * 0.5f, my = (ty + in.py) * 0.5f;
		if (sz >= 1000)
		{
			o.sz = sz;
			twx = CX + (tx - mx) * sz;
			twy = CY + (ty - my) * sz;
		}
		else
		{
			// too far apart: the target on the box's edge in its direction from the middle
			o.sz = 1000;
			float vx = (tx - in.px) * 0.5f * 1000, vy = (ty - in.py) * 0.5f * 1000;
			float s = 1;
			if (fabsf(vx) > 1e-6f && (CX - BX0) / fabsf(vx) < s) s = (CX - BX0) / fabsf(vx);
			if (fabsf(vy) > 1e-6f && (CY - BY0) / fabsf(vy) < s) s = (CY - BY0) / fabsf(vy);
			twx = CX + vx * s;
			twy = CY + vy * s;
		}
	}
	o.ox = twx - tx * o.sz;
	o.oy = twy - ty * o.sz;
	// the player's true place in the window (it may be outside the box)
	float ppx = in.px * o.sz + o.ox, ppy = in.py * o.sz + o.oy;
	bool pin = in.hasP && ppx >= BX0 - 0.01f && ppx <= BX1 + 0.01f && ppy >= BY0 - 0.01f && ppy <= BY1 + 0.01f;

	// cover x 300 .. W and 0 .. H with the picture where the target (and a player inside the box) stay in the box
	float lox = BX0 - twx, hix = BX1 - twx, loy = BY0 - twy, hiy = BY1 - twy;
	if (pin)
	{
		lox = fmaxf(lox, BX0 - ppx);
		hix = fminf(hix, BX1 - ppx);
		loy = fmaxf(loy, BY0 - ppy);
		hiy = fminf(hiy, BY1 - ppy);
	}
	float sx = 0, sy = 0;
	if (o.ox > 300) sx = 300 - o.ox;
	else if (o.ox + o.sz < in.W) sx = in.W - (o.ox + o.sz);
	if (o.oy > 0) sy = -o.oy;
	else if (o.oy + o.sz < in.H) sy = in.H - (o.oy + o.sz);
	sx = TvClamp(sx, fminf(lox, 0), fmaxf(hix, 0));
	sy = TvClamp(sy, fminf(loy, 0), fmaxf(hiy, 0));
	o.ox += sx;
	o.oy += sy;
	twx += sx;
	twy += sy;
	for (int i = 0; i < in.nt && i < 8; i++)
	{
		o.twx[i] = in.tx[i] * o.sz + o.ox;
		o.twy[i] = in.ty[i] * o.sz + o.oy;
	}
	o.twx[0] = twx;
	o.twy[0] = twy;
	if (!in.hasP) return;

	// the player: where it is, else held at the box on the line from the target
	ppx = in.px * o.sz + o.ox;
	ppy = in.py * o.sz + o.oy;
	if (ppx < BX0 - 0.01f || ppx > BX1 + 0.01f || ppy < BY0 - 0.01f || ppy > BY1 + 0.01f)
	{
		float vx = ppx - twx, vy = ppy - twy, t = 1;
		if (vx > 1e-6f) t = fminf(t, (BX1 - twx) / vx);
		if (vx < -1e-6f) t = fminf(t, (BX0 - twx) / vx);
		if (vy > 1e-6f) t = fminf(t, (BY1 - twy) / vy);
		if (vy < -1e-6f) t = fminf(t, (BY0 - twy) / vy);
		if (t < 0) t = 0;
		ppx = twx + vx * t;
		ppy = twy + vy * t;
		o.edge = true;
	}
	o.pwx = ppx;
	o.pwy = ppy;

	// the dots
	float lx = twx - ppx, ly = twy - ppy, len = sqrtf(lx * lx + ly * ly);
	float run = len - 20 - 27;
	if (len < 1e-3f || run < 0) return;
	int n = (int)floorf(run / 11.3f) + 1;
	float step = 11.3f;
	if (n > 48)
	{
		n = 48;
		step = run / 47;
	}
	for (int i = 0; i < n; i++)
	{
		float d = 20 + i * step;
		o.dx[i] = ppx + lx / len * d;
		o.dy[i] = ppy + ly / len * d;
	}
	o.nd = n;
}

// the targets to show: the main one, then each other one whose middle is 18 units or more from every one already
// shown (targets on top of each other gave a pile of rings). Out: their numbers in keep[], the count returned.
static int TvKeep(const TvOut &o, int nt, int keep[8])
{
	int n = 0;
	for (int i = 0; i < nt && i < 8; i++)
	{
		bool tooNear = false;
		for (int j = 0; j < n && !tooNear; j++)
		{
			float dx = o.twx[i] - o.twx[keep[j]], dy = o.twy[i] - o.twy[keep[j]];
			tooNear = dx * dx + dy * dy < 18.0f * 18.0f;
		}
		if (!tooNear) keep[n++] = i;
	}
	return n;
}

// "1.4 KM  EAST": 70 game units = 1 m; under 30 m "HERE"; under 1000 m in tens of metres. dxw / dyw = the way in the
// world (north = +y).
static void TvWords(float dxw, float dyw, char *out, int cap)
{
	static const char *const kWay[8] = { "NORTH", "NORTH EAST", "EAST", "SOUTH EAST", "SOUTH", "SOUTH WEST", "WEST",
		"NORTH WEST" };
	float m = sqrtf(dxw * dxw + dyw * dyw) / 70.0f;
	if (m < 30)
	{
		snprintf(out, cap, "HERE");
		return;
	}
	float a = atan2f(dxw, dyw) * 57.29578f;		// clockwise from north
	int k = (int)floorf((a + 360.0f + 22.5f) / 45.0f) % 8;
	if (m < 995)
		snprintf(out, cap, "%d M  %s", (int)(floorf(m / 10 + 0.5f) * 10), kWay[k]);
	else
		snprintf(out, cap, "%.1f KM  %s", m / 1000.0f, kWay[k]);
}
