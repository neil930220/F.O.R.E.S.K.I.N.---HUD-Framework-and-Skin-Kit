// vbicons.h - O.V.U.M. 0.60 (Bald 12-31 "add option for game's vault boy perk, stats icon"): the game's own Vault Boy
// pictures for the F11 options of the addon (addon.ini [Options]):
//   OvumStatPictures  "Stat pictures"  OVUM / VaultBoy -> OVUM root trait _vbs  (Open.gek, VbOpt.gek)
//   OvumPerkPictures  "Perk pictures"  OVUM / VaultBoy -> OVUM root trait _vbp
// OVUM:Icons (SkFill / SkPerks / SkPerk / HlFxIc dispatch it after they wrote their tiles) places them:
//   SKILLS  Kv/K0..K13 (skill cards), Sv/Q0..Q6/Portrait (S.P.E.C.I.A.L.): with _vbs the actor value's own icon
//           (ActorValueInfo +0x2C TESIcon, its path +0x30 - the game's array 0x011D61C8, as FxAvName) into the image Vb,
//           the parent's _vb 1 (the painting Art hides); without, or no such file: _vb 0.
//   PERKS   Pv/P<i> (the rows): the script wrote the perk's picture (GetTexturePath) into P<i>/Ic; with _vbp and the
//           file there it is fitted and the row's _ic is 1 (the name moves right), else 0.
//           Pv/Pd: the detail's Im (the script's, as before 0.60) - with _vbp the same file goes to Vb, Pd _vb 1.
//   HEALTH  H/E<i> (the ACTIVE EFFECTS rows): HlFxIc.gek wrote the perk picture of an ability into E<i>/Vb (only with
//           _vbp, "" otherwise); the row's _vb is 1 when it is shown.
// Fitting: the drawing's visible part (alpha > 24) fills Vb's box (its traits _bx _by _bs, a square) on its longer side
// and stands in the middle of it - the picture keeps its shape; the rest of the square is clear. The visible part comes
// from vbbox.h (tools/ovum/look/vb_boxes.py measured the files of the BSAs), a loose file is measured here (DDS DXT1 /
// DXT3 / DXT5 / 32-bit, or TGA - a perk icon replacer is a loose file mostly), else the middle box of all (kVbMid).
// Needs from the includer: Kid, Page, OvumTile, GetF, SetF, SetFile, GetStr, GetV, SetXYWH, kFilename, kTvX, kTvY,
// kTvWidth, kTvHeight, Log.
#include "vbbox.h"
#include <cstdio>
#include <map>
#include <string>

static std::string VbLower(const char *s)
{
	std::string r = s ? s : "";
	for (char &c : r)
	{
		if (c == '/') c = '\\';
		if (c >= 'A' && c <= 'Z') c = (char)(c - 'A' + 'a');
	}
	while (r.size() > 9 && !r.compare(0, 9, "textures\\")) r.erase(0, 9);
	return r;
}
// FileFinder::Exist 0x00456A20: 0 missing, 1 loose, 2 in a loaded BSA (datapages.h TexExists). Cached per path.
static std::map<std::string, int> g_vbWhere;
static int VbWhere(const std::string &rel)
{
	if (rel.empty() || rel.size() > 200) return 0;
	auto it = g_vbWhere.find(rel);
	if (it != g_vbWhere.end()) return it->second;
	std::string full = "Data\\Textures\\" + rel;
	int w = ((int (__cdecl *)(const char *, char *, unsigned, unsigned))0x00456A20)(full.c_str(), nullptr, 0, (unsigned)-1);
	g_vbWhere[rel] = w;
	if (!w) Log("icons: picture not found, ours instead: %s", rel.c_str());
	return w;
}

// ---------------------------------------------------------------- DDS: the visible part of the first picture
static inline int VbA(const uint8_t *p, int a, int b) { return p[a] | p[b] << 8; }
static bool VbDdsBox(const std::vector<uint8_t> &d, float box[4])
{
	if (d.size() < 128 || memcmp(d.data(), "DDS ", 4)) return false;
	auto U = [&](size_t o) { return (uint32_t)(d[o] | d[o + 1] << 8 | d[o + 2] << 16 | (uint32_t)d[o + 3] << 24); };
	int h = (int)U(12), w = (int)U(16);
	uint32_t pf = U(80), cc = U(84), bits = U(88), am = U(104);
	if (w < 1 || h < 1 || w > 4096 || h > 4096) return false;
	int fmt = 0;		// 1 DXT1, 3 DXT3, 5 DXT5, 32 = 32-bit with alpha
	if ((pf & 4) && cc == 0x31545844) fmt = 1;
	else if ((pf & 4) && cc == 0x33545844) fmt = 3;
	else if ((pf & 4) && cc == 0x35545844) fmt = 5;
	else if ((pf & 0x40) && bits == 32 && am) fmt = 32;
	if (!fmt) return false;
	int x0 = w, y0 = h, x1 = -1, y1 = -1;
	auto mark = [&](int x, int y) { if (x < x0) x0 = x; if (y < y0) y0 = y; if (x > x1) x1 = x; if (y > y1) y1 = y; };
	const uint8_t *p = d.data() + 128;
	size_t left = d.size() - 128;
	if (fmt == 32)
	{
		if (left < (size_t)w * h * 4) return false;
		int sh = 0;
		while (sh < 32 && !((am >> sh) & 1)) sh++;
		for (int y = 0; y < h; y++)
			for (int x = 0; x < w; x++)
			{
				const uint8_t *q = p + ((size_t)y * w + x) * 4;
				uint32_t v = (uint32_t)(q[0] | q[1] << 8 | q[2] << 16 | (uint32_t)q[3] << 24);
				if (((v & am) >> sh) * 255 / ((am >> sh) ? (am >> sh) : 1) > 24) mark(x, y);
			}
	}
	else
	{
		int bw = (w + 3) / 4, bh = (h + 3) / 4, bs = fmt == 1 ? 8 : 16;
		if (left < (size_t)bw * bh * bs) return false;
		for (int by = 0; by < bh; by++)
			for (int bx = 0; bx < bw; bx++)
			{
				const uint8_t *b = p + ((size_t)by * bw + bx) * bs;
				int al[16];
				if (fmt == 1)
				{
					int c0 = VbA(b, 0, 1), c1 = VbA(b, 2, 3);
					uint32_t ix = (uint32_t)(b[4] | b[5] << 8 | b[6] << 16 | (uint32_t)b[7] << 24);
					for (int i = 0; i < 16; i++) al[i] = (c0 <= c1 && ((ix >> (2 * i)) & 3) == 3) ? 0 : 255;
				}
				else if (fmt == 3)
					for (int i = 0; i < 16; i++) al[i] = ((b[i / 2] >> (4 * (i & 1))) & 15) * 17;
				else
				{
					int a0 = b[0], a1 = b[1], pal[8] = { a0, a1 };
					if (a0 > a1) for (int i = 1; i < 7; i++) pal[i + 1] = ((7 - i) * a0 + i * a1) / 7;
					else { for (int i = 1; i < 5; i++) pal[i + 1] = ((5 - i) * a0 + i * a1) / 5; pal[6] = 0; pal[7] = 255; }
					uint64_t ix = 0;
					for (int i = 0; i < 6; i++) ix |= (uint64_t)b[2 + i] << (8 * i);
					for (int i = 0; i < 16; i++) al[i] = pal[(ix >> (3 * i)) & 7];
				}
				for (int i = 0; i < 16; i++)
				{
					int x = bx * 4 + (i & 3), y = by * 4 + (i >> 2);
					if (x < w && y < h && al[i] > 24) mark(x, y);
				}
			}
	}
	if (x1 < 0) return false;
	box[0] = (float)x0 / w; box[1] = (float)y0 / h; box[2] = (float)(x1 + 1) / w; box[3] = (float)(y1 + 1) / h;
	return true;
}

// TGA (about 200 of the game's icons are TGA pictures named .dds - the game reads either): types 2 (plain) and 10
// (run-length), 32 bits (alpha) or 24 (all visible); descriptor bit 0x20 = rows from the top, else from the bottom
static bool VbTgaBox(const std::vector<uint8_t> &d, float box[4])
{
	if (d.size() < 18) return false;
	int type = d[2], w = d[12] | d[13] << 8, h = d[14] | d[15] << 8, bpp = d[16], top = d[17] & 0x20;
	if ((type != 2 && type != 10) || d[1] || (bpp != 32 && bpp != 24) || w < 1 || h < 1 || w > 4096 || h > 4096) return false;
	size_t o = 18 + d[0], px = (size_t)w * h, bp = (size_t)bpp / 8;
	int x0 = w, y0 = h, x1 = -1, y1 = -1;
	auto put = [&](size_t i, const uint8_t *c)
	{
		if (bp == 4 && c[3] <= 24) return;
		int x = (int)(i % w), y = (int)(i / w);
		if (!top) y = h - 1 - y;
		if (x < x0) x0 = x; if (y < y0) y0 = y; if (x > x1) x1 = x; if (y > y1) y1 = y;
	};
	size_t i = 0;
	while (i < px)
	{
		if (type == 2)
		{
			if (o + bp > d.size()) return false;
			put(i++, &d[o]);
			o += bp;
			continue;
		}
		if (o >= d.size()) return false;
		int hd = d[o++], n = (hd & 0x7F) + 1;
		if (hd & 0x80)
		{
			if (o + bp > d.size()) return false;
			for (int k = 0; k < n && i < px; k++) put(i++, &d[o]);
			o += bp;
		}
		else
			for (int k = 0; k < n && i < px; k++)
			{
				if (o + bp > d.size()) return false;
				put(i++, &d[o]);
				o += bp;
			}
	}
	if (x1 < 0) return false;
	box[0] = (float)x0 / w; box[1] = (float)y0 / h; box[2] = (float)(x1 + 1) / w; box[3] = (float)(y1 + 1) / h;
	return true;
}
static bool VbPicBox(const std::vector<uint8_t> &d, float box[4])
{
	return d.size() >= 4 && !memcmp(d.data(), "DDS ", 4) ? VbDdsBox(d, box) : VbTgaBox(d, box);
}

struct VbSeen { float b[4]; };
static std::map<std::string, VbSeen> g_vbBox;
// the visible part of a picture (rel: under textures\, lower case); where = VbWhere
static const float *VbFindBox(const std::string &rel, int where)
{
	auto it = g_vbBox.find(rel);
	if (it != g_vbBox.end()) return it->second.b;
	VbSeen s = { { kVbMid.u0, kVbMid.v0, kVbMid.u1, kVbMid.v1 } };
	const char *how = "the middle box";
	bool done = false;
	if (where == 1)
	{
		std::string full = "Data\\Textures\\" + rel;
		if (FILE *f = fopen(full.c_str(), "rb"))
		{
			std::vector<uint8_t> d;
			uint8_t buf[65536];
			size_t n;
			while ((n = fread(buf, 1, sizeof buf, f)) > 0 && d.size() < (32u << 20)) d.insert(d.end(), buf, buf + n);
			fclose(f);
			if (VbPicBox(d, s.b)) { done = true; how = "measured (loose file)"; }
		}
	}
	if (!done)
	{
		int lo = 0, hi = (int)(sizeof kVbBox / sizeof kVbBox[0]) - 1;
		while (lo <= hi)
		{
			int mid = (lo + hi) / 2, c = strcmp(rel.c_str(), kVbBox[mid].path);
			if (!c)
			{
				s = { { kVbBox[mid].u0, kVbBox[mid].v0, kVbBox[mid].u1, kVbBox[mid].v1 } };
				how = "from the table";
				break;
			}
			if (c < 0) hi = mid - 1; else lo = mid + 1;
		}
	}
	if (GetF(OvumTile(), "_lg", 0) == 1)
		Log("icons: %s - %s %.3f %.3f %.3f %.3f", rel.c_str(), how, s.b[0], s.b[1], s.b[2], s.b[3]);
	return (g_vbBox[rel] = s).b;
}
// put picture rel into image t, its drawing fitted into t's box (_bx _by _bs)
static void VbPlace(void *t, const std::string &shown, const float *b)
{
	float bx = GetF(t, "_bx", 0), by = GetF(t, "_by", 0), bs = GetF(t, "_bs", 0);
	float du = b[2] - b[0], dv = b[3] - b[1];
	if (bs <= 0 || du <= 0 || dv <= 0) return;
	float k = bs / (du > dv ? du : dv);		// the picture's side
	float x = bx + (bs - du * k) / 2 - b[0] * k, y = by + (bs - dv * k) / 2 - b[1] * k;
	if (strcmp(GetStr(t, kFilename), shown.c_str())) SetFile(t, shown.c_str());
	if (fabsf(GetV(t, kTvX, -1e9f) - x) > 0.01f || fabsf(GetV(t, kTvY, -1e9f) - y) > 0.01f ||
		fabsf(GetV(t, kTvWidth, -1) - k) > 0.01f || fabsf(GetV(t, kTvHeight, -1) - k) > 0.01f)
		SetXYWH(t, x, y, k, k);
}
// one site: the picture path (as the game names it) into image vb, flag trait fl of tile ft (1 shown, 0 not)
static bool VbSite(void *vb, void *ft, const char *fl, const char *path, bool on)
{
	if (!vb || !ft) return false;
	bool shown = false;
	if (on && path && *path)
	{
		std::string rel = VbLower(path);
		int w = rel.size() > 4 && rel.compare(rel.size() - 4, 4, ".dds") == 0 && rel.find("prompt\\none.dds") == std::string::npos
			? VbWhere(rel) : 0;
		if (w)
		{
			VbPlace(vb, path, VbFindBox(rel, w));
			shown = true;
		}
	}
	if (GetF(ft, fl, -1) != (shown ? 1.f : 0.f)) SetF(ft, fl, shown ? 1.f : 0.f);
	return shown;
}
// the icon of actor value av (ActorValueInfo +0x2C TESIcon, its path's text at +0x30)
static const char *VbAvIcon(int av)
{
	uint8_t *info = av >= 0 && av < 0x4D ? ((uint8_t **)0x011D61C8)[av] : nullptr;
	const char *s = info ? *(const char **)(info + 0x30) : nullptr;
	return s && *s ? s : nullptr;
}
static const int kVbCard[14] = { 0, 13, 1, 2, 4, 5, 6, 7, 8, 3, 9, 10, 11, 12 };	// actor value 32 + i -> card (SkillFxEvent)

static int VbIcons()
{
	void *ov = OvumTile();
	if (!ov) return 0;
	bool st = GetF(ov, "_vbs", 0) == 1, pk = GetF(ov, "_vbp", 0) == 1;
	int n = 0;
	char nm[8];
	if (void *s = Page("S"))
	{
		if (void *kv = Kid(s, "Kv"))
			for (int i = 0; i < 14; i++)
			{
				snprintf(nm, sizeof nm, "K%d", kVbCard[i]);
				void *k = Kid(kv, nm);
				n += VbSite(Kid(k, "Vb"), k, "_vb", st ? VbAvIcon(32 + i) : nullptr, st);
			}
		if (void *sv = Kid(s, "Sv"))
			for (int i = 0; i < 7; i++)
			{
				snprintf(nm, sizeof nm, "Q%d", i);
				void *q = Kid(Kid(sv, nm), "Portrait");
				n += VbSite(Kid(q, "Vb"), q, "_vb", st ? VbAvIcon(5 + i) : nullptr, st);
			}
		if (void *pv = Kid(s, "Pv"))
		{
			int rows = (int)GetF(pv, "_rows", 13);
			for (int i = 0; i < rows && i < 40; i++)
			{
				snprintf(nm, sizeof nm, "P%d", i);
				void *p = Kid(pv, nm);
				if (!p) break;
				void *ic = Kid(p, "Ic");
				bool has = GetF(p, "_has", 0) == 1;
				n += VbSite(ic, p, "_ic", has && ic ? GetStr(ic, kFilename) : nullptr, pk && has);
			}
			if (void *pd = Kid(pv, "Pd"))
			{
				void *im = Kid(pd, "Im");
				n += VbSite(Kid(pd, "Vb"), pd, "_vb", im ? GetStr(im, kFilename) : nullptr, pk);
			}
		}
	}
	if (void *h = Page("H"))
		for (int i = 0; i < 40; i++)
		{
			snprintf(nm, sizeof nm, "E%d", i);
			void *e = Kid(h, nm);
			if (!e) break;
			void *vb = Kid(e, "Vb");
			bool has = GetF(e, "_has", 0) == 1;
			n += VbSite(vb, e, "_vb", has && vb ? GetStr(vb, kFilename) : nullptr, pk && has);
		}
	return n;
}
