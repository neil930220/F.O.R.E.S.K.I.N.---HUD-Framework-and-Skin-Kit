// O.V.U.M. 0.60: the F11 options "Stat pictures" / "Perk pictures" (editor/ovum/vbicons.h, included whole) on the SKILLS
// and HEALTH looks: the game's ActorValueInfo icons on the cards and S.P.E.C.I.A.L. rows, the perk rows' and the
// detail's picture, an ability's perk picture on HEALTH; the fitting (drawing box -> image place), the DDS reader,
// a missing file, the switch back. VB_DDS=<file.dds>:<path under textures> also measures a real file against vbbox.h.
#include "../../../editor/ovum/vbicons.h"

static std::vector<uint8_t> VtDds(int fmt, int w, int h, int x0, int y0, int x1, int y1)
{
	// a w x h picture, visible (alpha 255) inside [x0, x1) x [y0, y1), clear elsewhere
	std::vector<uint8_t> d(128, 0);
	memcpy(d.data(), "DDS ", 4);
	auto P32 = [&](size_t o, uint32_t v) { for (int i = 0; i < 4; i++) d[o + i] = (uint8_t)(v >> (8 * i)); };
	P32(4, 124); P32(12, (uint32_t)h); P32(16, (uint32_t)w); P32(76, 32);
	auto in = [&](int x, int y) { return x >= x0 && x < x1 && y >= y0 && y < y1; };
	if (fmt == 32)
	{
		P32(80, 0x41); P32(88, 32); P32(92, 0xFF0000); P32(96, 0xFF00); P32(100, 0xFF); P32(104, 0xFF000000u);
		for (int y = 0; y < h; y++)
			for (int x = 0; x < w; x++) { uint8_t px[4] = { 255, 255, 255, (uint8_t)(in(x, y) ? 255 : 0) }; d.insert(d.end(), px, px + 4); }
		return d;
	}
	P32(80, 4); P32(84, fmt == 1 ? 0x31545844 : fmt == 3 ? 0x33545844 : 0x35545844);
	for (int by = 0; by < (h + 3) / 4; by++)
		for (int bx = 0; bx < (w + 3) / 4; bx++)
		{
			uint8_t b[16] = {};
			int n = 0;
			if (fmt == 1)
			{
				b[0] = 0x00; b[1] = 0x00; b[2] = 0xFF; b[3] = 0xFF;		// c0 <= c1: index 3 = clear
				uint32_t ix = 0;
				for (int i = 0; i < 16; i++) if (!in(bx * 4 + (i & 3), by * 4 + (i >> 2))) ix |= 3u << (2 * i);
				for (int i = 0; i < 4; i++) b[4 + i] = (uint8_t)(ix >> (8 * i));
				n = 8;
			}
			else if (fmt == 3)
			{
				for (int i = 0; i < 16; i++) if (in(bx * 4 + (i & 3), by * 4 + (i >> 2))) b[i / 2] |= (uint8_t)(15 << (4 * (i & 1)));
				n = 16;
			}
			else
			{
				b[0] = 255; b[1] = 0;		// a0 > a1: index 0 = 255, 1 = 0
				uint64_t ix = 0;
				for (int i = 0; i < 16; i++) if (!in(bx * 4 + (i & 3), by * 4 + (i >> 2))) ix |= 1ull << (3 * i);
				for (int i = 0; i < 6; i++) b[2 + i] = (uint8_t)(ix >> (8 * i));
				n = 16;
			}
			d.insert(d.end(), b, b + n);
		}
	return d;
}

static void TestIcons(Tile *p, const std::string &dir)
{
	// the DDS reader: each format, a drawing at 40..90 x 20..110 of 128 x 128
	for (int fmt : { 1, 3, 5, 32 })
	{
		float b[4] = {};
		bool ok = VbDdsBox(VtDds(fmt, 128, 128, 40, 20, 90, 110), b);
		char what[64];
		snprintf(what, sizeof what, "icons: DDS format %d - the visible part", fmt);
		Check(ok && fabsf(b[0] - 40 / 128.f) < 1e-4f && fabsf(b[1] - 20 / 128.f) < 1e-4f && fabsf(b[2] - 90 / 128.f) < 1e-4f &&
			fabsf(b[3] - 110 / 128.f) < 1e-4f, what, std::to_string(b[0] * 128) + " " + std::to_string(b[1] * 128) + " " +
			std::to_string(b[2] * 128) + " " + std::to_string(b[3] * 128));
	}
	{
		float b[4] = {};
		Check(!VbDdsBox(VtDds(5, 64, 64, 0, 0, 0, 0), b), "icons: DDS with nothing visible: no box (the middle box is used)");
		std::vector<uint8_t> cut = VtDds(5, 512, 512, 1, 1, 9, 9);
		cut.resize(cut.size() / 2);
		Check(!VbDdsBox(cut, b), "icons: a cut DDS file is refused");
	}
	{
		// TGA, run-length, rows from the bottom: a 8 x 4 picture, visible pixels at (2..4, 1) counted from the top
		std::vector<uint8_t> t = { 0, 0, 10, 0, 0, 0, 0, 0, 0, 0, 0, 0, 8, 0, 4, 0, 32, 8 };
		auto run = [&](int n, uint8_t a) { t.push_back((uint8_t)(0x80 | (n - 1))); uint8_t c[4] = { 255, 255, 255, a }; t.insert(t.end(), c, c + 4); };
		run(8, 0); run(8, 0);					// rows 3, 2 (from the top)
		run(2, 0); run(3, 255); run(3, 0);		// row 1
		run(8, 0);								// row 0
		float b[4] = {};
		Check(VbPicBox(t, b) && b[0] == 2 / 8.f && b[1] == 1 / 4.f && b[2] == 5 / 8.f && b[3] == 2 / 4.f, "icons: TGA run-length, bottom-up: the visible part",
			std::to_string(b[0]) + " " + std::to_string(b[1]) + " " + std::to_string(b[2]) + " " + std::to_string(b[3]));
	}
	if (const char *real = getenv("VB_DDS"))
	{
		std::string a = real, file = a.substr(0, a.find(':')), rel = a.substr(a.find(':') + 1);
		std::ifstream f(file, std::ios::binary);
		std::vector<uint8_t> d((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
		float b[4] = {};
		bool ok = VbPicBox(d, b);
		const float *t = VbFindBox(VbLower(rel.c_str()), 2);
		Check(ok && fabsf(b[0] - t[0]) < 0.003f && fabsf(b[1] - t[1]) < 0.003f && fabsf(b[2] - t[2]) < 0.003f && fabsf(b[3] - t[3]) < 0.003f,
			"icons: a real game file measured here = vb_boxes.py's table", rel);
	}
	// the table is sorted (VbFindBox searches it by halves)
	bool sorted = true;
	for (size_t i = 1; i < sizeof kVbBox / sizeof kVbBox[0]; i++) if (strcmp(kVbBox[i - 1].path, kVbBox[i].path) >= 0) sorted = false;
	Check(sorted, "icons: vbbox.h is sorted and has no path twice");

	// SKILLS and HEALTH from their looks
	Tile *s = MakeTile(p, "S"), *h = MakeTile(p, "H");
	LoadLook(s, dir + "/look_skills.xml");
	LoadLook(h, dir + "/look_health.xml");
	// the game's ActorValueInfo array: S.P.E.C.I.A.L. 5..11, skills 32..45 (Big Guns 33), each its icon path at +0x30
	static std::string avp[0x4D];
	for (int av = 0; av < 0x4D; av++)
	{
		uint8_t *info = Mem(0x50);
		((uint8_t **)0x011D61C8)[av] = info;
		if ((av >= 5 && av <= 11) || (av >= 32 && av <= 45))
		{
			avp[av] = av <= 11 ? "Interface\\Icons\\PipboyImages\\S.P.E.C.I.A.L\\SPECIAL_" + std::to_string(av) + ".dds"
				: "Interface\\Icons\\Stats\\Skills_" + std::to_string(av) + ".dds";
			*(const char **)(info + 0x30) = avp[av].c_str();
			if (av != 37) g_files.insert("Data\\Textures\\" + VbLower(avp[av].c_str()));	// Medicine's file is missing
		}
	}
	// a real one from the table: Barter (32) = interface\icons\stats\skills_barter.dds
	avp[32] = "Interface\\Icons\\Stats\\Skills_Barter.dds";
	*(const char **)(((uint8_t **)0x011D61C8)[32] + 0x30) = avp[32].c_str();
	g_files.insert("Data\\Textures\\interface\\icons\\stats\\skills_barter.dds");

	void *kv = P(s, "Kv"), *sv = P(s, "Sv"), *pv = P(s, "Pv");
	void *k0 = P(kv, "K0"), *q0 = P(sv, "Q0/Portrait");
	// off (as before 0.60)
	VbIcons();
	Check(N(k0, "_vb") == 0 && N(q0, "_vb") == 0, "icons off: the paintings stay");
	// stats on
	ScriptSetF(g_ov, "_vbs", 1);
	int n = VbIcons();
	void *vb = P(k0, "Vb");
	Check(N(k0, "_vb") == 1 && Fl(vb) == "Interface\\Icons\\Stats\\Skills_Barter.dds", "icons: Barter card: the game's picture", Fl(vb));
	{
		// skills_barter.dds from the table, fitted into Vb's box (_bx _by _bs) on its longer side, in the middle
		const float *b = VbFindBox("interface\\icons\\stats\\skills_barter.dds", 2);
		float bx = N(vb, "_bx"), by = N(vb, "_by"), bs = N(vb, "_bs"), du = b[2] - b[0], dv = b[3] - b[1];
		float k = bs / std::max(du, dv), x = GetV(vb, kTvX, 0), y = GetV(vb, kTvY, 0), w = GetV(vb, kTvWidth, 0), hh = GetV(vb, kTvHeight, 0);
		float l = x + b[0] * w, t = y + b[1] * hh, r = x + b[2] * w, bo = y + b[3] * hh;
		Check(b[0] != kVbMid.u0 && fabsf(w - k) < 0.01f && fabsf(w - hh) < 0.01f, "icons: the picture keeps its shape (square, the drawing's longer side = the box)");
		Check(l >= bx - 0.01f && t >= by - 0.01f && r <= bx + bs + 0.01f && bo <= by + bs + 0.01f &&
			(fabsf(r - l - bs) < 0.02f || fabsf(bo - t - bs) < 0.02f) && fabsf((l + r) / 2 - (bx + bs / 2)) < 0.02f && fabsf((t + bo) / 2 - (by + bs / 2)) < 0.02f,
			"icons: the drawing fills the box on its longer side, in the middle",
			std::to_string(l) + " " + std::to_string(t) + " " + std::to_string(r) + " " + std::to_string(bo));
	}
	Check(N(P(kv, "K13"), "_vb") == 1 && Fl(P(kv, "K13/Vb")) == avp[33], "icons: Big Guns (av 33) = card K13", Fl(P(kv, "K13/Vb")));
	Check(N(P(kv, "K12"), "_vb") == 1 && Fl(P(kv, "K12/Vb")) == avp[45], "icons: Unarmed (av 45) = card K12");
	Check(N(P(kv, "K5"), "_vb") == 0, "icons: Medicine's file missing: the painting stays");
	for (int i = 0; i < 7; i++)
	{
		std::string q = "Q" + std::to_string(i) + "/Portrait";
		if (N(P(sv, q.c_str()), "_vb") != 1 || Fl(P(sv, (q + "/Vb").c_str())) != avp[5 + i]) { Check(false, "icons: S.P.E.C.I.A.L. row pictures", q); break; }
		if (i == 6) Check(true, "icons: the seven S.P.E.C.I.A.L. rows show their own icons");
	}
	Check(n == 20, "icons: 13 skill cards + Big Guns - Medicine + 7 S.P.E.C.I.A.L. = 20 shown", std::to_string(n));
	Check(N(P(pv, "P0"), "_ic") == 0 && N(P(pv, "Pd"), "_vb") == 0, "icons: perks off while only stats are on");
	// perks on: rows (the script wrote each row's picture into Ic), the detail (Im), a perk without a picture
	ScriptSetF(g_ov, "_vbp", 1);
	ScriptSetF(P(pv, "P0"), "_has", 1); SetFile(P(pv, "P0/Ic"), "Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds");
	ScriptSetF(P(pv, "P1"), "_has", 1); SetFile(P(pv, "P1/Ic"), "FORESKIN\\Prompt\\none.dds");
	ScriptSetF(P(pv, "P2"), "_has", 1); SetFile(P(pv, "P2/Ic"), "Interface\\Icons\\PipboyImages\\Perks\\perk_gone.dds");
	ScriptSetF(P(pv, "P3"), "_has", 0); SetFile(P(pv, "P3/Ic"), "Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds");
	g_files.insert("Data\\Textures\\interface\\icons\\pipboyimages\\perks\\perk_explorer.dds");
	ScriptSetF(P(pv, "Pd"), "_has", 1); SetFile(P(pv, "Pd/Im"), "Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds");
	VbIcons();
	Check(N(P(pv, "P0"), "_ic") == 1 && Fl(P(pv, "P0/Ic")) == "Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds", "icons: perk row: its picture beside the name");
	Check(N(P(pv, "P1"), "_ic") == 0 && N(P(pv, "P2"), "_ic") == 0 && N(P(pv, "P3"), "_ic") == 0, "icons: a perk without a picture / a missing file / an empty row: no picture, the name stays at 17");
	Check(N(P(pv, "Pd"), "_vb") == 1 && Fl(P(pv, "Pd/Vb")) == Fl(P(pv, "Pd/Im")) && GetV(P(pv, "Pd/Im"), kTvWidth, 0) == 256,
		"icons: perk detail: the same picture fitted into Vb, Im (the old place) untouched");
	{
		void *ic = P(pv, "P0/Ic");
		float bs = N(ic, "_bs"), by = N(ic, "_by");
		const float *b = VbFindBox("interface\\icons\\pipboyimages\\perks\\perk_explorer.dds", 2);
		float t = GetV(ic, kTvY, 0) + b[1] * GetV(ic, kTvHeight, 0), bo = GetV(ic, kTvY, 0) + b[3] * GetV(ic, kTvHeight, 0);
		Check(t >= by - 0.01f && bo <= by + bs + 0.01f, "icons: the row picture stays inside its row's box");
	}
	// a loose file (a perk icon replacer): measured from the file itself - here it cannot be opened: the table / middle box
	g_loose.insert("Data\\Textures\\interface\\icons\\pipboyimages\\perks\\perk_loose.dds");
	g_files.insert("Data\\Textures\\interface\\icons\\pipboyimages\\perks\\perk_loose.dds");
	SetFile(P(pv, "P1/Ic"), "Interface\\Icons\\PipboyImages\\Perks\\perk_loose.dds");
	VbIcons();
	{
		const float *b = VbFindBox("interface\\icons\\pipboyimages\\perks\\perk_loose.dds", 1);
		Check(N(P(pv, "P1"), "_ic") == 1 && b[0] == kVbMid.u0 && b[3] == kVbMid.v1, "icons: a loose file that cannot be read: the middle box");
	}
	// HEALTH: an ability row with its perk's picture (HlFxIc.gek wrote it into Vb), a chem row without
	ScriptSetF(P(h, "E0"), "_has", 1); SetFile(P(h, "E0/Vb"), "Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds");
	ScriptSetF(P(h, "E1"), "_has", 1); SetFile(P(h, "E1/Vb"), "FORESKIN\\Prompt\\none.dds");
	VbIcons();
	Check(N(P(h, "E0"), "_vb") == 1 && N(P(h, "E1"), "_vb") == 0, "icons: HEALTH: the ability row shows its perk's picture, the other its own");
	// all off again: everything as before
	ScriptSetF(g_ov, "_vbs", 0);
	ScriptSetF(g_ov, "_vbp", 0);
	n = VbIcons();
	Check(n == 0 && N(k0, "_vb") == 0 && N(q0, "_vb") == 0 && N(P(pv, "P0"), "_ic") == 0 && N(P(pv, "Pd"), "_vb") == 0 && N(P(h, "E0"), "_vb") == 0,
		"icons: both options back to OVUM: every place as before");
	// the look: Art hides only with _vb, the name moves only with _ic (formulas of look_skills.xml)
	Check(g_logLines.size() < 100000, "icons: done");
}
