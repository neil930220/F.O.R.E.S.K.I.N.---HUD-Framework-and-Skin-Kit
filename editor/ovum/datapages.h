// O.V.U.M. 0.57 (Bald 12-29 "we got 5 page missing"): the stock Pip-Boy's NOTES, CHALLENGES and RADIO (page DATA,
// OVUM/P/D, views Nt / Cg / Rd) and OVERALL's RECORDS and REPUTATION (OVUM/P/O, views Rc / Rp), filled and run by the
// plugin. One event, OVUM:Data, with its input and output in OVUM traits:
//   _dop 1 hit    in _dmx _dmy (panel units). Out _dhc = the code under the cursor (30..32 DATA's sub-tabs, 40..65 the
//                 shown view's own things, 99 its scroll bar, -1 nothing); the view's _hov traits follow.
//   _dop 2 click  in _dcode (the code pressed and let go on). Out _dsn = the sound to play (Snd.gek), 0 none.
//   _dop 3 frame  in _dmx _dmy, _dwh (wheel: -1 up, 1 down, 0), _dbt (left button held). Reads OVUM _mp (2 + the
//                 code pressed: 101 = the scroll bar is dragged). Wheel, drag, the radio's scope, the needle, the
//                 notes' scroll bar. Out _dsn.
//   _dop 4 show   in _dview (0 NOTES 1 CHALLENGES 2 RADIO 3 RECORDS 4 REPUTATION): read the game's lists, fill the view.
// The hit codes of a view mean different things in each view (only one view shows at a time).
//
// Engine calls: the research notes of 2026-12-29 (scratchpad res57/dll_notes.md, dll_chal_rep.md, dll_radio.md,
// dll_fileexists.md - fnv_decomp, byte-matched). 0.57b: every address and offset below checked again against the
// decomp (scratchpad res57/audit57.md, 2026-12-30): 21 functions, 7 globals, 26 offsets, all proven by a function body
// or a stock call site. The karma number comes from the script (DtShow.gek), not from a virtual call into the actor.
// NOT PROVEN marks below are behaviour (which tape info plays, a BSA picture's size), not addresses.
#pragma once
#include <map>

static const int kTvX = 0xFA1, kTvY = 0xFA2;

// ---------------------------------------------------------------- small helpers
static uint8_t *DtHandler() { return *(uint8_t **)0x011C3F2C; }
static const char *DtSetStr(const uint8_t *s) { const char *v = s ? *(const char *const *)(s + 4) : nullptr; return v ? v : ""; }
static float DtSetFlt(const uint8_t *s) { return s ? *(const float *)(s + 4) : 0.0f; }
static std::string Commas(long long v)
{
	bool neg = v < 0;
	unsigned long long u = neg ? (unsigned long long)(-v) : (unsigned long long)v;
	std::string d = std::to_string(u), r;
	int k = 0;
	for (int i = (int)d.size() - 1; i >= 0; i--)
	{
		r.insert(r.begin(), d[i]);
		if (++k % 3 == 0 && i > 0) r.insert(r.begin(), ',');
	}
	return neg ? "-" + r : r;
}
static int CmpNoCase(const std::string &a, const std::string &b) { return _stricmp(a.c_str(), b.c_str()); }
// the name as the list sorts it: leading dots / spaces / quotes left out ("...The Harder They Fall" under T)
static std::string SortKey(const std::string &s)
{
	size_t i = 0;
	while (i < s.size() && !isalnum((unsigned char)s[i])) i++;
	return s.substr(i);
}
// the width of a text in a text tile's own units (its font, its zoom): FontManager::GetStringDimensions 0x00A1B020, as
// OVUM:TaskMap; the wrap given is huge so the string stays one line
static float TextWide(void *t, const std::string &s)
{
	void *fm = *(void **)0x011F33F8;
	if (!fm || !t || s.empty()) return 0;
	float font = GetV(t, kTvFont, 1), zoom = GetV(t, kTvZoom, 100);
	if (zoom <= 0) zoom = 100;
	float dims[3] = { 0, 0, 0 };
	((void *(__thiscall *)(void *, float *, const char *, int, float, int))0x00A1B020)(fm, dims, s.c_str(), (int)font, 100000.0f, 0);
	return dims[0] * zoom / 100.0f;
}
// a name cut to fit room (units), with "..." (the engine's own measure)
static std::string FitText(void *t, const std::string &s, float room)
{
	if (room <= 0 || TextWide(t, s) <= room) return s;
	int lo = 0, hi = (int)s.size();
	while (lo < hi)
	{
		int mid = (lo + hi + 1) / 2;
		std::string c = s.substr(0, mid);
		while (!c.empty() && (c.back() == ' ' || c.back() == ',' || c.back() == '.' || c.back() == '-')) c.pop_back();
		if (TextWide(t, c + "...") <= room) lo = mid; else hi = mid - 1;
	}
	std::string c = s.substr(0, lo);
	while (!c.empty() && (c.back() == ' ' || c.back() == ',' || c.back() == '.' || c.back() == '-')) c.pop_back();
	return c + "...";
}
// FileFinder::Exist 0x00456A20 (cdecl): 0 missing, 1 loose, 2 in a loaded BSA; the path with "Data\Textures\" in
// front, backslashes (dll_fileexists.md, PROVEN). Cached per path.
static std::map<std::string, bool> g_texHave;
static bool TexExists(const char *rel)
{
	if (!rel || !*rel) return false;
	std::string k = rel;
	auto it = g_texHave.find(k);
	if (it != g_texHave.end()) return it->second;
	std::string full = "Data\\Textures\\" + k;
	for (char &c : full) if (c == '/') c = '\\';
	bool have = false;
	if (full.size() < 250)
		have = ((int (__cdecl *)(const char *, char *, unsigned, unsigned))0x00456A20)(full.c_str(), nullptr, 0, (unsigned)-1) != 0;
	g_texHave[k] = have;
	if (!have) Log("data: picture not found, ours instead: %s", rel);
	return have;
}
static void SetXYWH(void *t, float x, float y, float w, float h)
{
	if (!t) return;
	((SetFltFn)0x00A012D0)(t, kTvX, x, false);
	((SetFltFn)0x00A012D0)(t, kTvY, y, false);
	((SetFltFn)0x00A012D0)(t, 0xFB1, w, false);
	((SetFltFn)0x00A012D0)(t, 0xFB0, h, false);
}
static void SetNum(void *t, const char *n, float v) { if (t && GetF(t, n, -12345.0f) != v) SetF(t, n, v); }
static bool Inside(void *t, float mx, float my, float ox = 0, float oy = 0)
{
	if (!t) return false;
	float x = GetV(t, kTvX, 0) + ox, y = GetV(t, kTvY, 0) + oy;
	float w = GetF(t, "_hw", 0), h = GetF(t, "_hh", 0);
	return mx >= x && my >= y && mx < x + w && my < y + h;
}
static std::string NameN(const char *p, int i) { return std::string(p) + std::to_string(i); }

// ---------------------------------------------------------------- state
struct NtItem { uint8_t *note; std::string name; int type; bool read, qs; };
struct CgItem { uint8_t *ch; std::string name; int stars, type; int prog, thr; bool done; };
struct RdItem { uint8_t *ref; std::string name; bool gone; };
struct RpItem { uint8_t *rep; std::string name; };
static struct
{
	int nfilt = 0, ntop = 0;
	uint8_t *nsel = nullptr, *nlast = nullptr;	// the note shown, the note picked last (kept for the session)
	std::vector<NtItem> nall, nlist;
	float nsy = 0, nrz = 0.0001f;
	int cfilt = 0, ctop = 0;
	bool cnear = true, chide = false;
	std::vector<CgItem> clist;
	std::vector<RdItem> rlist;
	uint8_t *rsel = nullptr;
	int rtop = 0;
	float rlast = 0, rwa = 0, rwb = 0, ram = 0, rsway = 0, rnx = -1, rsig = 0;
	std::vector<RpItem> plist;
	int ptop = 0;		// first row of cards shown
	int hovView = -1, hovCode = -1;
	LARGE_INTEGER t0 = {};
} g_dt;
static std::map<uint8_t *, std::string> g_cgDesc;	// challenge descriptions (each is a file read)

static void DtReset(const char *why)
{
	g_dt.nall.clear(); g_dt.nlist.clear(); g_dt.clist.clear(); g_dt.rlist.clear(); g_dt.plist.clear();
	g_dt.nsel = g_dt.nlast = nullptr;
	g_dt.rsel = nullptr;
	g_dt.hovView = g_dt.hovCode = -1;
	g_cgDesc.clear();
	Log("data: lists cleared (%s)", why);
}

static void *DtView(int v)
{
	static const char *const names[5] = { "Nt", "Cg", "Rd", "Rc", "Rp" };
	if (v < 0 || v > 4) return nullptr;
	return Kid(Page(v < 3 ? "D" : "O"), names[v]);
}
// the view the panel shows now: DATA's _sub, or OVERALL's _sub 3 / 4
static int DtShown()
{
	void *ov = OvumTile();
	int tab = (int)GetF(ov, "_tab", -1);
	if (tab == 6)
	{
		void *d = Page("D");
		if (!d || GetF(d, "_on", 0) != 1) return -1;
		int s = (int)GetF(d, "_sub", 0);
		return (s >= 0 && s <= 2) ? s : -1;
	}
	if (tab == 5)
	{
		int s = (int)GetF(Page("O"), "_sub", 0);
		return (s == 3 || s == 4) ? s : -1;
	}
	return -1;
}
static double DtNow()
{
	LARGE_INTEGER f, c;
	QueryPerformanceFrequency(&f);
	QueryPerformanceCounter(&c);
	return (double)c.QuadPart / (double)f.QuadPart;
}
// the pager: "2 / 5", one page = n items
static void DtPager(void *view, int top, int per, int count)
{
	int pages = count > 0 ? (count + per - 1) / per : 1;
	int pg = top / per + 1;
	std::string s = std::to_string(pg) + " / " + std::to_string(pages);
	SetText(Kid(view, "Pg"), s.c_str());
	SetNum(view, "_pg", (float)pg);
	SetNum(view, "_pgn", (float)pages);
}

// ================================================================= NOTES
static uint8_t *ActiveQuest() { uint8_t *pc = Player(); return pc ? *(uint8_t **)(pc + 0x6B8) : nullptr; }
static bool NoteOwnedBy(uint8_t *note, uint8_t *q)
{
	if (!q) return false;
	for (uint8_t *n = note + 0x74; n && *(uint8_t **)n; n = *(uint8_t **)(n + 4))
		if (*(uint8_t **)n == q) return true;
	return false;
}
static void NtRead()
{
	g_dt.nall.clear();
	uint8_t *pc = Player();
	if (!pc) return;
	uint8_t *aq = ActiveQuest();
	for (uint8_t *n = pc + 0x5E4; n && *(uint8_t **)n; n = *(uint8_t **)(n + 4))
	{
		uint8_t *note = *(uint8_t **)n;
		NtItem it;
		it.note = note;
		it.name = StrOf(note + 0x4C);
		it.type = *(int8_t *)(note + 0x7C);
		it.read = *(bool *)(note + 0x7D);
		it.qs = NoteOwnedBy(note, aq);
		g_dt.nall.push_back(it);	// newest first (the game's own order)
	}
}
static void NtFilter()
{
	g_dt.nlist.clear();
	for (auto &it : g_dt.nall)
	{
		bool keep = g_dt.nfilt == 0 || (g_dt.nfilt == 1 && it.qs) || (g_dt.nfilt == 2 && !it.read) ||
			(g_dt.nfilt == 3 && (it.type == 0 || it.type == 3));
		if (keep) g_dt.nlist.push_back(it);
	}
	std::stable_sort(g_dt.nlist.begin(), g_dt.nlist.end(), [](const NtItem &a, const NtItem &b)
		{ return CmpNoCase(SortKey(a.name), SortKey(b.name)) < 0; });
}
static int NtIndex(uint8_t *note)
{
	for (size_t i = 0; i < g_dt.nlist.size(); i++) if (g_dt.nlist[i].note == note) return (int)i;
	return -1;
}
// the words of a holotape: the responses of its topic's first info, a blank line between them (dll_notes.md 5)
static std::string TapeWords(uint8_t *note)
{
	std::string out;
	uint8_t *topic = *(uint8_t **)(note + 0x6C);
	if (!topic) return out;
	for (uint8_t *n = topic + 0x2C; n && *(uint8_t **)n; n = *(uint8_t **)(n + 4))
	{
		uint8_t *qdi = *(uint8_t **)n;
		uint32_t cnt = *(uint32_t *)(qdi + 0x10);
		for (uint32_t i = 0; i < cnt; i++)
		{
			uint8_t *info = ((uint8_t *(__cdecl *)(void *, uint32_t))0x00619F20)(qdi, i);
			if (!info) continue;
			void *list = nullptr;
			((void *(__thiscall *)(void *, void *))0x0061E780)(info, &list);
			for (uint8_t *r = (uint8_t *)list; r; r = *(uint8_t **)(r + 0x28))
			{
				const char *t = StrOf(r + 0x18);
				if (!*t) continue;
				if (!out.empty()) out += "\n\n";
				out += t;
			}
			((void (__thiscall *)(void *))0x0061CAD0)(&list);
			return out;		// the stock plays one info (the first that passes its conditions - NOT PROVEN for tapes with more)
		}
	}
	return out;
}
static std::string NoteWords(uint8_t *note, int type)
{
	std::string s;
	if (type == 1)
	{
		void *desc = *(void **)(note + 0x6C);
		const char *t = desc ? ((const char *(__thiscall *)(void *, void *, uint32_t))0x00482E90)(desc, note, 0x4D414E54) : nullptr;
		s = t ? t : "";		// copied at once: the engine's buffer is shared
	}
	else if (type == 3) s = TapeWords(note);
	std::string r;
	r.reserve(s.size());
	for (size_t i = 0; i < s.size(); i++)
	{
		if (s[i] == '\r') continue;
		r += s[i];
	}
	return r;
}
// the picture's size: a loose DDS's header when there is one, else square (the box's smaller side) - NOT PROVEN for
// pictures in BSAs (they get the square)
static bool DdsSize(const char *rel, int &w, int &h)
{
	std::string p = g_gameDir + "Data\\Textures\\" + rel;
	FILE *f = fopen(p.c_str(), "rb");
	if (!f) return false;
	uint8_t hd[20] = {};
	bool ok = fread(hd, 1, 20, f) == 20 && memcmp(hd, "DDS ", 4) == 0;
	fclose(f);
	if (!ok) return false;
	h = *(int *)(hd + 12);
	w = *(int *)(hd + 16);
	return w > 0 && h > 0;
}
// ---------------------------------------------------------------- 0.58: PLAY / STOP, the stock Pip-Boy's own way
// What the stock notes page does on a pick of a sound / voice note (MapMenu::HandleSelection 0x00796FD0 case 24,
// mapmenu.cpp:700-781), done against the same MapMenu object: it lives hidden all game long (preloaded by
// InterfaceManager_PreLoadMainMenus 0x00717660) and its UpdateDialog runs every frame, shown or not, so the engine's
// own UpdateHolotapePlayback 0x0079A660 plays the lines one after the other with their subtitles, also with the Pip-Boy
// (and O.V.U.M.) closed, exactly as after a stock pick. A voice note: a temporary Character with the note's speaker as
// its base and a Conversation on the note's topic choose the info by the normal dialogue rules; for each line its
// begin result script, the voice file queued, its end script (TESTopicInfo::RunResultScript 0x0061F170, which also
// marks the info said) - all at the moment of the pick, as the stock. STOP = MapMenu::RefreshMapData 0x00798AD0 (the
// stock stop: sound off, "UIPipBoyHolotapeStop", dialogue ducking off). Every address below is a call target of the
// byte-matched HandleSelection (the mapmenu.cpp unit's symbol table in fnv_decomp build/units.json); the MapMenu
// fields (+0x90 picked note, +0x98 sound list, +0xA8 subtitles, +0xB8 the line playing, +0xBC queued) are the ones that
// matched code reads (include/MapMenu.h, Menu 0x28 asserted). Research: scratchpad res58/play_notes.md.
static uint8_t *MapMenuObj() { return *(uint8_t **)0x011DA368; }
static void *AudioObj() { return ((void *(__cdecl *)())0x00453A70)(); }		// BSAudio::GetSingleton
static bool TapeBusy(uint8_t *m) { return m && (*(void **)(m + 0xB8) || *(bool *)(m + 0xBC)); }
static bool NtPlaying(uint8_t *note) { uint8_t *m = MapMenuObj(); return note && TapeBusy(m) && *(uint8_t **)(m + 0x90) == note; }
static int NoteType(uint8_t *n) { return ((int (__thiscall *)(void *))0x005E8D40)(n); }
static uint8_t *NoteSound(uint8_t *n) { return ((uint8_t *(__thiscall *)(void *))0x005E9100)(n); }
static uint8_t *NoteTopic(uint8_t *n) { return ((uint8_t *(__thiscall *)(void *))0x005E9240)(n); }
static uint8_t *NoteSpeaker(uint8_t *n) { return ((uint8_t *(__thiscall *)(void *))0x005E92A0)(n); }
// what the stock pick would play: a sound note with its sound, a voice note with a topic and a speaker
static bool NtPlayable(uint8_t *n)
{
	if (!n || !MapMenuObj()) return false;
	int t = NoteType(n);
	if (t == 0) return NoteSound(n) != nullptr;
	if (t == 3) return NoteTopic(n) && NoteSpeaker(n);
	return false;
}
static void NtStop(const char *why)
{
	uint8_t *m = MapMenuObj();
	if (!TapeBusy(m)) return;		// RefreshMapData clicks and ends the ducking even with nothing playing: never then
	*(uint8_t **)(m + 0x90) = nullptr;
	((void (__thiscall *)(void *))0x00798AD0)(m);
	Log("data: tape stopped (%s)", why);
}
static bool NtPlay(uint8_t *note)
{
	uint8_t *m = MapMenuObj();
	void *au = AudioObj();
	if (!m || !au || !note) { Log("data: tape not played: no %s", !m ? "MapMenu" : (!au ? "BSAudio" : "note")); return false; }
	int type = NoteType(note);
	if (type != 0 && type != 3) return false;
	if (TapeBusy(m)) ((void (__thiscall *)(void *))0x00798AD0)(m);	// another tape (or still queued): the stock stop first
	*(uint8_t **)(m + 0x90) = note;
	if (!*(bool *)(note + 0x7D)) ((void (__thiscall *)(void *, bool))0x005E9300)(note, true);
	typedef void *(__thiscall *HandleByIdFn)(void *, void *, uint32_t, uint32_t);
	typedef void *(__thiscall *HandleByPathFn)(void *, void *, const char *, uint32_t, void *);
	typedef void (__thiscall *AddTailFn)(void *, const void *);
	uint32_t h[3] = { 0, 0, 0 };		// BSSoundHandle (12 bytes; its destructor 0x00483710 is empty)
	int lines = 0;
	if (type == 0)
	{
		uint8_t *snd = NoteSound(note);
		if (snd)
		{
			((HandleByIdFn)0x00AD73B0)(au, h, *(uint32_t *)(snd + 0x0C), 0x101);
			((AddTailFn)0x007A19A0)(m + 0x98, h);
			*(bool *)(m + 0xBC) = true;
			lines = 1;
		}
	}
	else
	{
		uint8_t *topic = NoteTopic(note), *spk = NoteSpeaker(note);
		if (topic && spk)
		{
			void *npc = ((void *(__cdecl *)(uint32_t))0x00401000)(0x1C8);		// new Character(false)
			if (npc) npc = ((void *(__thiscall *)(void *, bool))0x008D1F40)(npc, false);
			if (!npc) { Log("data: tape not played: no Character"); return false; }
			((void (__thiscall *)(void *))0x00484490)(npc);						// NotifySaveLoadGameOfFormChange
			((void (__thiscall *)(void *, void *))0x00575690)(npc, spk);			// ClearReferenceState(speaker)
			void *cv = ((void *(__cdecl *)(uint32_t))0x00401000)(0x0C);			// new Conversation(npc, player, topic)
			if (cv) cv = ((void *(__thiscall *)(void *, void *, void *, void *))0x0083B850)(cv, npc, Player(), topic);
			if (cv)
			{
				((bool (__thiscall *)(void *))0x0083B9A0)(cv);						// FirstItem
				void *item = ((void *(__thiscall *)(void *))0x0083C820)(cv);		// GetCurrentItem
				if (item && ((bool (__thiscall *)(void *))0x0083C7B0)(item))		// SelectDefaultResponseList
				{
					do
					{
						void *resp = ((void *(__thiscall *)(void *))0x0083C820)(item);		// GetActiveResponse
						void *info = ((void *(__thiscall *)(void *))0x0084E3A0)(item);		// GetInfo
						void *text = ((void *(__thiscall *)(void *))0x006815C0)(resp);		// GetDialogueText (BSStringT&)
						((void (__thiscall *)(void *, void *))0x007A1AC0)(m + 0xA8, text);	// SubtitlesToShow.Add
						((void (__thiscall *)(void *, int, void *))0x0061F170)(info, 0, npc);	// begin result script
						void *path = ((void *(__thiscall *)(void *))0x00460140)(resp);		// GetVoiceFilePath
						const char *p = ((const char *(__thiscall *)(void *))0x00559450)(path);	// BSStringT -> const char*
						((HandleByPathFn)0x00AD7480)(au, h, p, 0x105, nullptr);
						((bool (__thiscall *)(void *, float))0x00AD89E0)(h, 0.9f);			// SetVolume
						((AddTailFn)0x007A19A0)(m + 0x98, h);
						((void (__thiscall *)(void *, int, void *))0x0061F170)(info, 1, npc);	// end result script
						*(bool *)(m + 0xBC) = true;
						lines++;
					} while (((bool (__thiscall *)(void *))0x0083C7E0)(item));				// NextResponse
				}
				((void *(__thiscall *)(void *, uint32_t))0x00798450)(cv, 1);		// delete conversation
			}
			((void *(__thiscall *)(void *, uint32_t))(*(void ***)npc)[0])(npc, 1);	// delete npc (virtual deleting destructor)
		}
	}
	if (*(bool *)(m + 0xBC))
	{
		uint32_t s[3] = { 0, 0, 0 };
		((void *(__thiscall *)(void *, void *, const char *, uint32_t))0x00AD7550)(au, s, "UIPipBoyHolotapeStart", 0x121);
		((bool (__thiscall *)(void *, bool))0x00AD8830)(s, false);
		((void (__cdecl *)())0x00762150)();											// BSAudio::EnableAudio (radio to 10 %)
		((void (__thiscall *)(void *))0x00AD85A0)(au);									// EnterDialogue
	}
	Log("data: tape [%s] %d line(s) queued", StrOf(note + 0x4C), lines);
	return lines > 0;
}
// a load, a new game, the main menu: the engine stops a MapMenu tape itself (ResetInterfaceState 0x00706AE0 ->
// StopMapMenuSounds 0x00798BF0) but leaves the radio ducked and the dialogue audio entered; here the same stop plus
// what RefreshMapData would end, without its click
static void NtTapeLoadStop(const char *why)
{
	uint8_t *m = MapMenuObj();
	if (!TapeBusy(m)) return;
	((void (__cdecl *)())0x00798BF0)();				// MapMenu::StopMapMenuSounds
	void *au = AudioObj();
	if (au) ((void (__fastcall *)(void *))0x00AD8650)(au);	// DeactivateMapDialogAudio (ends EnterDialogue)
	((void (__cdecl *)())0x007624C0)();				// BSAudio::DeactivateAudio (radio back)
	Log("data: tape stopped (%s)", why);
}
// the deck's button: shown for a note the stock would play, PLAY / STOP by the MapMenu's state
static void NtDeck(void *v)
{
	void *bp = Kid(v, "Bp");
	bool on = NtPlayable(g_dt.nsel), ply = on && NtPlaying(g_dt.nsel);
	SetNum(bp, "_on", on ? 1.0f : 0.0f);
	if (GetF(bp, "_ply", -1) != (ply ? 1.0f : 0.0f))
	{
		SetNum(bp, "_ply", ply ? 1.0f : 0.0f);
		SetText(Kid(bp, "L"), ply ? "STOP" : "PLAY");
	}
}

// a note's words in three text tiles of at most kNtPart letters each (one tile's glyphs stay far under the engine's
// 16-bit index limit, NOTES 0.57): each cut at the last line break in its last quarter, else the last space there,
// else hard; what does not fit ends with "...". Tested outside the game (tools/ovum/look/dt_test.cpp).
static const size_t kNtPart = 10000;
static void NtSplit(const std::string &w, std::string out[3])
{
	size_t at = 0;
	for (int i = 0; i < 3; i++)
	{
		out[i].clear();
		if (at >= w.size()) continue;
		size_t end = at + kNtPart;
		if (end >= w.size()) end = w.size();
		else
		{
			size_t lo = at + kNtPart * 3 / 4;
			size_t nl = w.rfind('\n', end - 1);
			if (nl != std::string::npos && nl >= lo) end = nl + 1;
			else
			{
				size_t sp = w.rfind(' ', end - 1);
				if (sp != std::string::npos && sp >= lo) end = sp + 1;
			}
		}
		out[i] = w.substr(at, end - at);
		at = end;
		if (i == 2 && at < w.size())
		{
			while (!out[i].empty() && (out[i].back() == '\n' || out[i].back() == ' ')) out[i].pop_back();
			out[i] += "\n...";
		}
	}
}
static void NtShowNote(void *v, uint8_t *note, bool fresh)
{
	void *hd = Kid(v, "Hd");
	bool changed = note != g_dt.nsel;
	g_dt.nsel = note;
	if (!note)
	{
		SetNum(hd, "_has", 0);
		SetNum(Kid(v, "Bp"), "_on", 0);
		SetNum(v, "_iw", 0);
		SetNum(Kid(v, "Sb"), "_on", 0);
		void *bw = Kid(v, "Bw");
		SetNum(bw, "_sy", 0);
		for (const char *n : { "Tx", "Ty", "Tz" }) SetText(Kid(bw, n), " ");
		return;
	}
	g_dt.nlast = note;
	int type = *(int8_t *)(note + 0x7C);
	int kd = type == 2 ? 2 : ((type == 0 || type == 3) ? 1 : 0);
	SetNum(hd, "_has", 1);
	SetNum(hd, "_kd", (float)kd);
	static const char *const kinds[3] = { "NOTE", "HOLOTAPE", "PICTURE" };
	SetText(Kid(hd, "Kd"), kinds[kd]);
	void *nm = Kid(hd, "Nm");
	float room = GetF(hd, "_tw", 0);
	SetText(nm, FitText(nm, StrOf(note + 0x4C), room).c_str());
	// the owner quest: the active one if it is among them, else the first
	uint8_t *aq = ActiveQuest(), *q = nullptr;
	for (uint8_t *n = note + 0x74; n && *(uint8_t **)n; n = *(uint8_t **)(n + 4))
	{
		uint8_t *o = *(uint8_t **)n;
		if (!q) q = o;
		if (o == aq) { q = o; break; }
	}
	SetNum(hd, "_qs", q ? 1.0f : 0.0f);
	SetText(Kid(hd, "Qs"), q ? Upper(StrOf(q + 0x34)).c_str() : " ");
	// 0.58: PLAY / STOP for a note the stock page would play (NtDeck)
	NtDeck(v);
	// the words, in parts of at most 10,000 letters cut at a line break
	void *bw = Kid(v, "Bw");
	std::string parts[3];
	NtSplit(NoteWords(note, type), parts);
	const char *names[3] = { "Tx", "Ty", "Tz" };
	for (int i = 0; i < 3; i++) SetText(Kid(bw, names[i]), parts[i].c_str());
	if (fresh || changed)
	{
		g_dt.nsy = 0;
		SetNum(bw, "_sy", 0);
	}
	// a picture note: its picture fitted into Ib's box
	if (type == 2)
	{
		uint8_t *tex = *(uint8_t **)(note + 0x6C);
		const char *path = tex ? StrOf(tex + 4) : "";
		void *ib = Kid(v, "Ib");
		float bw2 = GetF(ib, "_bw", 900), bh2 = GetF(ib, "_bh", 600);
		int pw = 0, ph = 0;
		float iw = bw2 < bh2 ? bw2 : bh2, ih = iw;
		if (DdsSize(path, pw, ph))
		{
			float k = bw2 / pw < bh2 / ph ? bw2 / pw : bh2 / ph;
			iw = pw * k;
			ih = ph * k;
		}
		SetFile(Kid(v, "Im"), path);
		SetNum(v, "_iw", *path ? iw : 0);
		SetNum(v, "_ih", ih);
	}
	else SetNum(v, "_iw", 0);
	// the stock marks a note read when it shows its words (SetRead 0x005E9300, saved with the game)
	if (!*(bool *)(note + 0x7D)) ((void (__thiscall *)(void *, bool))0x005E9300)(note, true);
	for (auto &it : g_dt.nall) if (it.note == note) it.read = true;
	for (auto &it : g_dt.nlist) if (it.note == note) it.read = true;
	Reclip(bw);
}
static void NtRows(void *v)
{
	for (int i = 0; i < 4; i++) SetNum(Kid(v, NameN("Nf", i).c_str()), "_act", i == g_dt.nfilt ? 1.0f : 0.0f);
	static const char *const icons[4] = { "FORESKIN\\Addons\\OVUM\\dt_tape.dds", "FORESKIN\\Addons\\OVUM\\dt_note.dds",
		"FORESKIN\\Addons\\OVUM\\dt_pic.dds", "FORESKIN\\Addons\\OVUM\\dt_tape.dds" };
	for (int i = 0; i < 17; i++)
	{
		void *r = Kid(v, NameN("R", i).c_str());
		int k = g_dt.ntop + i;
		if (!r) continue;
		if (k >= (int)g_dt.nlist.size()) { SetNum(r, "_has", 0); continue; }
		NtItem &it = g_dt.nlist[k];
		SetNum(r, "_has", 1);
		SetNum(r, "_nw", it.read ? 0.0f : 1.0f);
		SetNum(r, "_qs", it.qs ? 1.0f : 0.0f);
		SetNum(r, "_sel", it.note == g_dt.nsel ? 1.0f : 0.0f);
		void *n = Kid(r, "N");
		SetText(n, FitText(n, it.name, GetF(r, "_tw", 480)).c_str());
		SetFile(Kid(r, "Ic"), icons[(it.type >= 0 && it.type <= 3) ? it.type : 1]);
	}
	DtPager(v, g_dt.ntop, 17, (int)g_dt.nlist.size());
	int unread = 0;
	for (auto &it : g_dt.nall) if (!it.read) unread++;
	std::string dn = std::to_string(g_dt.nall.size()) + " NOTES";
	if (unread) dn += "     " + std::to_string(unread) + " NEW";
	SetText(Kid(Page("D"), "Dn"), dn.c_str());
	SetNum(v, "_n", (float)g_dt.nlist.size());
}
static void NtFill(void *v)
{
	NtRead();
	NtFilter();
	// opening: the newest note not read yet, else the one picked last, else the first row
	uint8_t *pick = nullptr;
	for (auto &it : g_dt.nall) if (!it.read) { pick = it.note; break; }
	if (!pick && g_dt.nlast)
		for (auto &it : g_dt.nall) if (it.note == g_dt.nlast) pick = it.note;
	if (pick && NtIndex(pick) < 0) { g_dt.nfilt = 0; NtFilter(); }
	if (!pick && !g_dt.nlist.empty()) pick = g_dt.nlist[0].note;
	int i = pick ? NtIndex(pick) : -1;
	g_dt.ntop = i >= 0 ? i / 17 * 17 : 0;
	NtShowNote(v, pick, pick != g_dt.nsel);
	NtRows(v);
	Log("data: NOTES %d notes, %d listed, picked [%s]", (int)g_dt.nall.size(), (int)g_dt.nlist.size(),
		pick ? StrOf(pick + 0x4C) : "");
}

// ================================================================= CHALLENGES
static int CgGroup(int type)
{
	if (type == 0 || type == 1 || type == 2) return 1;
	if (type == 3 || type == 8) return 2;
	if (type == 7) return -1;
	return 3;
}
// stock pictures for a challenge with none of its own, each with its box in the card (its visible drawing fitted into
// the well with 4 units of air, measured 2026-12-29 from the files the game loads); a missing file = our own picture
struct CgPic { const char *path, *own; float x, y, w, h; };
static const CgPic kCgPic[14] = {
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_grim_reaper.dds", "ch_kill", -2.16f, -7.56f, 116.77f, 116.77f },		// 0
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_grim_reaper.dds", "ch_kill", -2.16f, -7.56f, 116.77f, 116.77f },		// 1
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_grim_reaper.dds", "ch_kill", -2.16f, -7.56f, 116.77f, 116.77f },		// 2
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_concentrated fire.dds", "ch_hit", 2.66f, 12.57f, 86.07f, 86.07f },	// 3
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds", "ch_place", -20.81f, -18.15f, 130.94f, 130.94f },	// 4
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_chemist.dds", "ch_use", -14.47f, -20.97f, 140.13f, 140.13f },		// 5
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_scrounger.dds", "ch_get", -2.77f, -4.05f, 99.10f, 99.10f },		// 6
	{ nullptr, "nav_skills", 0, 0, 0, 0 },															// 7 (never listed)
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_bloody_mess.dds", "ch_damage", -2.52f, -2.06f, 104.27f, 104.27f },	// 8
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_chemist.dds", "ch_use", -14.47f, -20.97f, 140.13f, 140.13f },		// 9
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_scrounger.dds", "ch_get", -2.77f, -4.05f, 99.10f, 99.10f },		// 10
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_tag!.dds", "ch_count", -6.77f, -10.50f, 119.93f, 119.93f },		// 11
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_hand_loader.dds", "ch_craft", -10.87f, -11.14f, 124.80f, 124.80f },	// 12
	{ "Interface\\Icons\\PipboyImages\\Perks\\perk_challenge.dds", "dt_chal", -10.84f, -4.10f, 115.09f, 115.09f } };	// 13
static void CgRead()
{
	g_dt.clist.clear();
	uint8_t *dh = DtHandler();
	if (!dh) return;
	for (uint8_t *n = dh + 0x98; n; n = *(uint8_t **)(n + 4))
	{
		uint8_t *c = *(uint8_t **)n;
		if (!c) continue;
		int type = *(int32_t *)(c + 0x54);
		uint16_t df = *(uint16_t *)(c + 0x5C);
		uint32_t rf = *(uint32_t *)(c + 0x70);
		int prog = *(int32_t *)(c + 0x6C);
		// the stock list (0x0079B600 / 0x0079B720): not locked, not hidden while nothing is done, type 7 never
		if ((df & 1) && !(rf & 1)) continue;
		if (prog <= 0 && !(df & 4) && !(rf & 4)) continue;
		if (CgGroup(type) < 0) continue;
		CgItem it;
		it.ch = c;
		it.type = type;
		it.prog = prog;
		it.thr = *(int32_t *)(c + 0x58);
		it.done = (rf & 2) != 0;
		std::string nm = StrOf(c + 0x1C);
		int stars = 0;
		while (!nm.empty() && (nm.back() == '*' || nm.back() == ' '))
		{
			if (nm.back() == '*') stars++;
			nm.pop_back();
		}
		it.name = nm;
		it.stars = stars > 3 ? 3 : stars;
		g_dt.clist.push_back(it);
	}
}
static std::vector<CgItem> CgShownList()
{
	std::vector<CgItem> l;
	for (auto &it : g_dt.clist)
	{
		if (g_dt.cfilt && CgGroup(it.type) != g_dt.cfilt) continue;
		if (g_dt.chide && it.done) continue;
		l.push_back(it);
	}
	std::stable_sort(l.begin(), l.end(), [](const CgItem &a, const CgItem &b)
	{
		if (g_dt.cnear)
		{
			if (a.done != b.done) return !a.done;
			if (!a.done)
			{
				double fa = a.thr > 0 ? (double)a.prog / a.thr : 0, fb = b.thr > 0 ? (double)b.prog / b.thr : 0;
				if (fa != fb) return fa > fb;
			}
		}
		return CmpNoCase(SortKey(a.name), SortKey(b.name)) < 0;
	});
	return l;
}
static void CgFill(void *v)
{
	for (int i = 0; i < 4; i++) SetNum(Kid(v, NameN("Cf", i).c_str()), "_act", i == g_dt.cfilt ? 1.0f : 0.0f);
	SetNum(Kid(v, "Cs0"), "_act", g_dt.cnear ? 1.0f : 0.0f);
	SetNum(Kid(v, "Cs1"), "_act", g_dt.chide ? 1.0f : 0.0f);
	std::vector<CgItem> l = CgShownList();
	if (g_dt.ctop >= (int)l.size()) g_dt.ctop = 0;
	g_dt.ctop = g_dt.ctop / 18 * 18;
	for (int i = 0; i < 18; i++)
	{
		void *c = Kid(v, (std::string(1, "ABC"[i % 3]) + std::to_string(i / 3)).c_str());
		int k = g_dt.ctop + i;
		if (!c) continue;
		if (k >= (int)l.size()) { SetNum(c, "_has", 0); continue; }
		CgItem &it = l[k];
		SetNum(c, "_has", 1);
		SetNum(c, "_dn", it.done ? 1.0f : 0.0f);
		SetNum(c, "_nw", (!it.done && it.prog <= 0) ? 1.0f : 0.0f);
		float fr = it.thr > 0 ? (float)it.prog / it.thr : 0;
		SetNum(c, "_fr", it.done ? 1.0f : (fr > 1 ? 1 : (fr < 0 ? 0 : fr)));
		SetNum(c, "_st", (float)it.stars);
		void *nt = Kid(c, "N");
		float room = GetF(c, "_tw", 430) - (it.stars ? 9 + 15 * it.stars : 0);
		SetText(nt, FitText(nt, it.name, room).c_str());
		auto d = g_cgDesc.find(it.ch);
		if (d == g_cgDesc.end())
		{
			const char *t = ((const char *(__thiscall *)(void *, void *, uint32_t))0x00482E90)(it.ch + 0x24, nullptr, 0x43534544);
			d = g_cgDesc.emplace(it.ch, t ? t : "").first;		// copied at once (one shared buffer, a file read)
		}
		SetText(Kid(c, "D"), d->second.c_str());
		std::string val = it.done ? "DONE" : Commas(it.prog) + " / " + Commas(it.thr);
		SetText(Kid(c, "V"), val.c_str());
		// the picture: the one the game has at run time, else the stock one of its kind, else ours
		void *im = Kid(c, "I");
		float ix = GetF(c, "_ix", 14), iy = GetF(c, "_iy", 17), iw = GetF(c, "_iw", 72), ih = GetF(c, "_ih", 72);
		const char *own = StrOf(it.ch + 0x3C);
		const CgPic &sp = kCgPic[(it.type >= 0 && it.type <= 13) ? it.type : 13];
		if (*own && TexExists(own))
		{
			SetFile(im, own);
			SetXYWH(im, ix, iy, iw, ih);
		}
		else if (sp.path && TexExists(sp.path))
		{
			SetFile(im, sp.path);
			SetXYWH(im, sp.x, sp.y, sp.w, sp.h);
		}
		else
		{
			SetFile(im, (std::string("FORESKIN\\Addons\\OVUM\\") + sp.own + ".dds").c_str());
			SetXYWH(im, ix, iy, iw, ih);
		}
	}
	DtPager(v, g_dt.ctop, 18, (int)l.size());
	int done = 0;
	for (auto &it : g_dt.clist) if (it.done) done++;
	std::string dn = std::to_string(done) + " OF " + std::to_string(g_dt.clist.size()) + " DONE";
	SetText(Kid(Page("D"), "Dn"), dn.c_str());
	SetNum(v, "_n", (float)l.size());
}

// ================================================================= RADIO
struct SNode { void *item; SNode *next; };
static uint8_t *RadioState() { return *(uint8_t **)0x011DD42C; }
static bool RadioOn() { return *(bool *)0x011DD434; }
static uint8_t *RadioPlaying() { uint8_t *s = RadioState(); return (RadioOn() && s) ? *(uint8_t **)s : nullptr; }
static void RdRead()
{
	g_dt.rlist.clear();
	uint8_t *pc = Player();
	if (!pc || !*(uint8_t **)(pc + 0x40)) return;		// no cell yet (FindRadioStations needs one)
	SNode inRange = { nullptr, nullptr };
	((void (__cdecl *)(void *, void *, void *))0x004FF1A0)(pc, &inRange, nullptr);
	std::vector<uint8_t *> seen;
	auto add = [&](uint8_t *ref)
	{
		if (!ref || std::find(seen.begin(), seen.end(), ref) != seen.end()) return;
		seen.push_back(ref);
		if (*(uint32_t *)(ref + 0x08) & 0x800) return;			// disabled
		void *base = *(void **)(ref + 0x20);
		if (((bool (__cdecl *)(void *))0x004FEE60)(base)) return;	// not a Pip-Boy station
		RdItem it;
		it.ref = ref;
		const char *nm = ((const char *(__thiscall *)(void *))0x0055D520)(ref);
		it.name = nm ? nm : "";
		it.gone = true;
		for (SNode *m = &inRange; m && m->item; m = m->next) if (m->item == ref) { it.gone = false; break; }
		g_dt.rlist.push_back(it);
	};
	for (SNode *n = (SNode *)0x011DD59C; n && n->item; n = n->next) add((uint8_t *)n->item);
	for (SNode *m = &inRange; m && m->item; m = m->next) add((uint8_t *)m->item);
	((void (__thiscall *)(void *))0x00470470)(&inRange);
	std::stable_sort(g_dt.rlist.begin(), g_dt.rlist.end(), [](const RdItem &a, const RdItem &b)
		{ return CmpNoCase(SortKey(a.name), SortKey(b.name)) < 0; });
}
static RdItem *RdFind(uint8_t *ref)
{
	for (auto &it : g_dt.rlist) if (it.ref == ref) return &it;
	return nullptr;
}
static void RdRows(void *v)
{
	uint8_t *ply = RadioPlaying();
	int n = (int)g_dt.rlist.size();
	if (g_dt.rtop > n - 12) g_dt.rtop = n - 12;
	if (g_dt.rtop < 0) g_dt.rtop = 0;
	for (int i = 0; i < 12; i++)
	{
		void *r = Kid(v, NameN("R", i).c_str());
		int k = g_dt.rtop + i;
		if (!r) continue;
		if (k >= n) { SetNum(r, "_has", 0); continue; }
		RdItem &it = g_dt.rlist[k];
		SetNum(r, "_has", 1);
		SetNum(r, "_far", it.gone ? 1.0f : 0.0f);
		SetNum(r, "_sel", it.ref == g_dt.rsel ? 1.0f : 0.0f);
		SetNum(r, "_ply", it.ref == ply ? 1.0f : 0.0f);
		void *nt = Kid(r, "N");
		SetText(nt, FitText(nt, it.name, 400).c_str());
		SetText(Kid(r, "S"), it.ref == ply ? "ON AIR" : (it.gone ? "OUT OF RANGE" : " "));
	}
	RdItem *sel = RdFind(g_dt.rsel);
	void *hs = Kid(v, "Hs"), *bt = Kid(v, "Bt");
	SetNum(hs, "_has", sel ? 1.0f : 0.0f);
	SetNum(hs, "_ply", (sel && sel->ref == ply) ? 1.0f : 0.0f);
	if (sel)
	{
		void *nm = Kid(hs, "Nm");
		SetText(nm, FitText(nm, sel->name, 700).c_str());
		SetText(Kid(hs, "St"), sel->ref == ply ? "ON AIR" : (sel->gone ? "OUT OF RANGE" : "OFF"));
	}
	SetNum(bt, "_on", (sel && !sel->gone) ? 1.0f : 0.0f);
	SetNum(bt, "_ply", (sel && sel->ref == ply) ? 1.0f : 0.0f);
	SetText(Kid(bt, "L"), (sel && sel->ref == ply) ? "TURN OFF" : "TUNE IN");
	// the tuning scale
	for (int i = 0; i < 12; i++)
	{
		void *m = Kid(v, NameN("Dm", i).c_str());
		if (!m) continue;
		if (i >= n) { SetNum(m, "_has", 0); continue; }
		RdItem &it = g_dt.rlist[i];
		SetNum(m, "_has", 1);
		SetNum(m, "_fx", (float)(i + 1) / (float)(n + 1));
		bool s = it.ref == g_dt.rsel, p = it.ref == ply;
		SetNum(m, "_sel", s ? 1.0f : 0.0f);
		SetNum(m, "_ply", p ? 1.0f : 0.0f);
		SetNum(m, "_lb", (n <= 5 || s || p) ? 1.0f : 0.0f);
		SetText(Kid(m, "N"), it.name.c_str());
	}
	std::string dn = std::to_string(n) + (n == 1 ? " STATION" : " STATIONS");
	SetText(Kid(Page("D"), "Dn"), dn.c_str());
	SetNum(v, "_n", (float)n);
}
static void RdFill(void *v)
{
	RdRead();
	uint8_t *ply = RadioPlaying();
	if (ply && RdFind(ply)) g_dt.rsel = ply;
	else if (!RdFind(g_dt.rsel))
	{
		g_dt.rsel = nullptr;
		for (auto &it : g_dt.rlist) if (!it.gone) { g_dt.rsel = it.ref; break; }
	}
	g_dt.rlast = 0;
	RdRows(v);
	Log("data: RADIO %d stations, playing [%s]", (int)g_dt.rlist.size(),
		ply ? ((const char *(__thiscall *)(void *))0x0055D520)(ply) : "");
}
// a station picked (row or TUNE IN / TURN OFF): the stock Pip-Boy's own sequence (HandleSelection case 25)
static int RdTune(uint8_t *ref)
{
	RdItem *it = RdFind(ref);
	if (!it) return 0;
	g_dt.rsel = ref;
	if (it->gone) return 1;
	bool was = RadioPlaying() == ref;
	if (RadioOn()) ((bool (__cdecl *)(bool))0x008324E0)(false);
	if (!was)
	{
		((bool (__cdecl *)(bool))0x008324E0)(true);
		((bool (__cdecl *)(void *, bool))0x00832240)(ref, false);
	}
	Log("data: radio %s [%s]", was ? "off" : "tuned to", it->name.c_str());
	return 1;
}

// ================================================================= RECORDS
static const char *const kXsName[9] = { "Blue Books Found", "Bobbleheads Found", "Captives Rescued", "Contracts Completed",
	"Justice Served", "People Mezzed", "Printing Cards Found", "Attacks Parried", "Video Poker Games Played" };
static void RcFill(void *v)
{
	uint8_t **ms = (uint8_t **)0x011C6D50;
	for (int i = 0; i < 43; i++)
	{
		void *r = Kid(v, NameN("R", i).c_str());
		if (!r) continue;
		uint8_t *e = ms[i];
		int val = e ? ((int (__cdecl *)(int))0x005A3370)(i) : 0;
		SetText(Kid(r, "K"), e ? DtSetStr(*(uint8_t **)e) : " ");
		SetText(Kid(r, "V"), Commas(val).c_str());
		SetNum(r, "_z", val == 0 ? 1.0f : 0.0f);
	}
	// karma: the band, the title, the number, the picture (dll_chal_rep.md D)
	uint8_t *pc = Player();
	if (pc)
	{
		// 0.57b: the number from the script (DtShow.gek: PlayerRef.GetAV Karma into Rc _karma, as OVERALL's KARMA) - no
		// virtual call into the actor; the band by the stock StatsMenu's own function (its game settings' limits)
		float karma = GetF(v, "_karma", 0);
		int band = ((int (__cdecl *)(float))0x0047E040)(karma);	// TESActorBaseData_GetAlignmentForKarma, audit57
		if (band < 0 || band > 4) band = 1;
		static const uint32_t kAlign[5] = { 0x011D41B0, 0x011D3204, 0x011D457C, 0x011D4FFC, 0x011D31D4 };
		static const char *const kPic[5] = { "Interface\\Icons\\PipboyImages\\Karma icons\\karma_good.dds",
			"Interface\\Icons\\PipboyImages\\Karma icons\\karma_neutral.dds", "Interface\\Icons\\PipboyImages\\Karma icons\\karma_bad.dds",
			"Interface\\Icons\\PipboyImages\\Karma icons\\karma_saintly.dds", "Interface\\Icons\\PipboyImages\\Karma icons\\karma_evil.dds" };
		const char *title = ((const char *(__cdecl *)(void *))0x0047E0E0)(pc);
		SetText(Kid(v, "Ks"), Upper(DtSetStr((uint8_t *)kAlign[band])).c_str());
		void *kt = Kid(v, "Kt");
		SetText(kt, FitText(kt, title ? title : "", 600).c_str());
		SetText(Kid(v, "Kv"), Commas((long long)floorf(karma + 0.5f)).c_str());
		float fx = karma / 2000.0f + 0.5f;
		SetNum(Kid(v, "Kn"), "_fx", fx < 0 ? 0 : (fx > 1 ? 1 : fx));
		void *kb = Kid(v, "Kb");
		float s = GetF(kb, "_bw", 134), sh = GetF(kb, "_bh", 134);
		if (sh < s) s = sh;
		SetFile(Kid(v, "Ki"), kPic[band]);
		SetNum(v, "_iw", s);	// the karma pictures are square (256 x 256)
		SetNum(v, "_ih", s);
		Log("data: RECORDS karma %.0f band %d title [%s]", karma, band, title ? title : "");
	}
	// the counters mods add (JohnnyGuitar's extra misc stats, read by DtXs.gek into Rc _xv<i> / _xl<i>)
	struct X { int i; float v; };
	std::vector<X> xs;
	if (GetF(v, "_xjg", 0) == 1)
		for (int i = 0; i < 9; i++)
		{
			float val = GetF(v, NameN("_xv", i).c_str(), 0);
			if (val > 0 || GetF(v, NameN("_xl", i).c_str(), 0) == 1) xs.push_back({ i, val });
		}
	std::stable_sort(xs.begin(), xs.end(), [](const X &a, const X &b)
	{
		if ((a.v > 0) != (b.v > 0)) return a.v > 0;
		return _stricmp(kXsName[a.i], kXsName[b.i]) < 0;
	});
	if (xs.size() > 5) xs.resize(5);
	void *xt = Kid(v, "Xt");
	SetNum(xt, "_has", xs.empty() ? 0.0f : 1.0f);
	SetNum(xt, "_n", (float)xs.size());
	for (int i = 0; i < 5; i++)
	{
		void *r = Kid(v, NameN("X", i).c_str());
		if (!r) continue;
		if (i >= (int)xs.size()) { SetNum(r, "_has", 0); continue; }
		SetNum(r, "_has", 1);
		SetNum(r, "_z", xs[i].v == 0 ? 1.0f : 0.0f);
		SetText(Kid(r, "K"), kXsName[xs[i].i]);
		SetText(Kid(r, "V"), Commas((long long)xs[i].v).c_str());
	}
}

// ================================================================= REPUTATION
static void RpRead()
{
	g_dt.plist.clear();
	uint8_t *dh = DtHandler();
	if (!dh) return;
	for (uint8_t *n = dh + 0x90; n; n = *(uint8_t **)(n + 4))
	{
		uint8_t *r = *(uint8_t **)n;
		if (!r) break;
		float fame = *(float *)(r + 0x44), inf = *(float *)(r + 0x48);
		if (!(fame > 0 || inf > 0)) continue;		// the stock list rule (0x007DD8C0)
		g_dt.plist.push_back({ r, StrOf(r + 0x1C) });
	}
	std::stable_sort(g_dt.plist.begin(), g_dt.plist.end(), [](const RpItem &a, const RpItem &b)
		{ return CmpNoCase(a.name, b.name) < 0; });
}
static void RpCards(void *v)
{
	int n = (int)g_dt.plist.size(), rows = (n + 1) / 2;
	if (g_dt.ptop > rows - 6) g_dt.ptop = rows - 6;
	if (g_dt.ptop < 0) g_dt.ptop = 0;
	for (int i = 0; i < 12; i++)
	{
		void *c = Kid(v, (std::string(1, "AB"[i % 2]) + std::to_string(i / 2)).c_str());
		int k = g_dt.ptop * 2 + i;
		if (!c) continue;
		if (k >= n) { SetNum(c, "_has", 0); continue; }
		uint8_t *r = g_dt.plist[k].rep;
		float mx = *(float *)(r + 0x40), fame = *(float *)(r + 0x44), inf = *(float *)(r + 0x48);
		if (mx <= 0) mx = 1;
		int rf = ((uint8_t (__thiscall *)(void *, int))0x00616950)(r, 1);
		int ri = ((uint8_t (__thiscall *)(void *, int))0x00616950)(r, 0);
		SetNum(c, "_has", 1);
		SetNum(c, "_good", rf > ri ? 1.0f : 0.0f);
		SetNum(c, "_bad", ri > rf ? 1.0f : 0.0f);
		float a = fame / mx, b = inf / mx;
		SetNum(c, "_fm", a > 1 ? 1 : (a < 0 ? 0 : a));
		SetNum(c, "_in", b > 1 ? 1 : (b < 0 ? 0 : b));
		void *nt = Kid(c, "N");
		SetText(nt, FitText(nt, g_dt.plist[k].name, 350).c_str());
		const char *t = ((const char *(__thiscall *)(void *))0x00616710)(r);
		SetText(Kid(c, "T"), t ? t : " ");
		SetText(Kid(c, "Vf"), Commas((long long)fame).c_str());
		SetText(Kid(c, "Vi"), Commas((long long)inf).c_str());
		const char *pic = StrOf(r + 0x28);
		void *im = Kid(c, "I");
		SetFile(im, (*pic && TexExists(pic)) ? pic : "FORESKIN\\Addons\\OVUM\\sec_people.dds");
		SetXYWH(im, GetF(c, "_ix", 14), GetF(c, "_iy", 12), GetF(c, "_iw", 100), GetF(c, "_ih", 100));
	}
	void *rs = Kid(v, "Rs");
	SetNum(rs, "_on", rows > 6 ? 1.0f : 0.0f);
	if (rows > 6)
	{
		float h = GetF(rs, "_hh", 782), th = h * 6.0f / rows;
		if (th < 40) th = 40;
		SetNum(rs, "_th", th);
		SetNum(rs, "_ty", (h - th) * g_dt.ptop / (float)(rows - 6));
	}
	SetText(Kid(v, "Rz"), n ? " " : "NOBODY KNOWS YOU YET");
	SetNum(v, "_n", (float)n);
}

// ================================================================= hit, click, frame
// the things of a view that answer the cursor: code -> tile name
static void DtTargets(int view, std::vector<std::pair<int, std::string>> &t)
{
	t.clear();
	if (view == 0)
	{
		for (int i = 0; i < 4; i++) t.push_back({ 40 + i, NameN("Nf", i) });
		for (int i = 0; i < 17; i++) t.push_back({ 44 + i, NameN("R", i) });
		t.push_back({ 61, "Pb0" }); t.push_back({ 62, "Pb1" }); t.push_back({ 63, "Bp" }); t.push_back({ 99, "Sb" });
	}
	else if (view == 1)
	{
		for (int i = 0; i < 4; i++) t.push_back({ 40 + i, NameN("Cf", i) });
		t.push_back({ 44, "Cs0" }); t.push_back({ 45, "Cs1" });
		for (int i = 0; i < 18; i++) t.push_back({ 46 + i, std::string(1, "ABC"[i % 3]) + std::to_string(i / 3) });
		t.push_back({ 64, "Pb0" }); t.push_back({ 65, "Pb1" });
	}
	else if (view == 2)
	{
		for (int i = 0; i < 12; i++) t.push_back({ 40 + i, NameN("R", i) });
		t.push_back({ 52, "Bt" });
	}
	else if (view == 4)
	{
		for (int i = 0; i < 12; i++) t.push_back({ 40 + i, std::string(1, "AB"[i % 2]) + std::to_string(i / 2) });
		t.push_back({ 99, "Rs" });
	}
}
static void DtHover(int view, int code)
{
	if (view == g_dt.hovView && code == g_dt.hovCode) return;
	std::vector<std::pair<int, std::string>> t;
	if (g_dt.hovView >= 0)
	{
		void *ov = DtView(g_dt.hovView);
		DtTargets(g_dt.hovView, t);
		for (auto &p : t) if (p.first == g_dt.hovCode) SetNum(Kid(ov, p.second.c_str()), "_hov", 0);
	}
	void *d = Page("D");
	for (int i = 0; i < 3; i++) SetNum(Kid(d, NameN("Ds", i).c_str()), "_hov", (code == 30 + i) ? 1.0f : 0.0f);
	if (view >= 0)
	{
		void *v = DtView(view);
		DtTargets(view, t);
		for (auto &p : t) if (p.first == code) SetNum(Kid(v, p.second.c_str()), "_hov", 1);
	}
	g_dt.hovView = view;
	g_dt.hovCode = code;
}
static int DtHit(float mx, float my)
{
	int view = DtShown();
	int code = -1;
	void *ov = OvumTile();
	if (GetF(ov, "_tab", -1) == 6)
	{
		void *d = Page("D");
		for (int i = 0; i < 3; i++) if (Inside(Kid(d, NameN("Ds", i).c_str()), mx, my)) code = 30 + i;
	}
	if (GetF(ov, "_mp", 0) == 101 && view >= 0) code = 99;		// the scroll bar keeps the cursor while dragged
	void *v = DtView(view);
	if (code < 0 && v)
	{
		std::vector<std::pair<int, std::string>> t;
		DtTargets(view, t);
		for (auto &p : t)
		{
			void *tl = Kid(v, p.second.c_str());
			if (!tl) continue;
			if (p.second[0] == 'R' && p.second[1] != 's' && GetF(tl, "_has", 0) != 1) continue;
			if ((p.second[0] == 'A' || p.second[0] == 'B' || p.second[0] == 'C') && isdigit((unsigned char)p.second[1]) &&
				GetF(tl, "_has", 0) != 1) continue;
			if ((p.second == "Sb" || p.second == "Rs" || p.second == "Bt" || p.second == "Bp") && GetF(tl, "_on", 0) != 1) continue;
			if (Inside(tl, mx, my)) { code = p.first; break; }
		}
	}
	DtHover(view, code);
	return code;
}
static int DtClick(int code)
{
	int view = DtShown();
	void *v = DtView(view);
	if (!v) return 0;
	if (view == 0)
	{
		if (code >= 40 && code <= 43)
		{
			g_dt.nfilt = code - 40;
			g_dt.ntop = 0;
			NtFilter();
			NtRows(v);
			return 1;
		}
		if (code >= 44 && code <= 60)
		{
			int k = g_dt.ntop + code - 44;
			if (k >= (int)g_dt.nlist.size()) return 0;
			uint8_t *note = g_dt.nlist[k].note;
			if (note == g_dt.nsel) return 0;
			NtShowNote(v, note, true);
			NtRows(v);
			return 1;
		}
		if (code == 61 || code == 62)
		{
			int t = g_dt.ntop + (code == 61 ? -17 : 17);
			if (t < 0 || t >= (int)g_dt.nlist.size()) return 7;
			g_dt.ntop = t;
			NtRows(v);
			return 1;
		}
		if (code == 63 && g_dt.nsel)
		{
			// the stock pick of the same sound note while it plays stops it; else it (re)starts it
			if (NtPlaying(g_dt.nsel)) NtStop("STOP");
			else NtPlay(g_dt.nsel);
			NtDeck(v);
			NtRows(v);
			return 0;		// the stock start / stop sounds play
		}
	}
	else if (view == 1)
	{
		if (code >= 40 && code <= 43) { g_dt.cfilt = code - 40; g_dt.ctop = 0; CgFill(v); return 1; }
		if (code == 44) { g_dt.cnear = !g_dt.cnear; g_dt.ctop = 0; CgFill(v); return 1; }
		if (code == 45) { g_dt.chide = !g_dt.chide; g_dt.ctop = 0; CgFill(v); return 1; }
		if (code == 64 || code == 65)
		{
			int n = (int)GetF(v, "_n", 0), t = g_dt.ctop + (code == 64 ? -18 : 18);
			if (t < 0 || t >= n) return 7;
			g_dt.ctop = t;
			CgFill(v);
			return 1;
		}
	}
	else if (view == 2)
	{
		if (code >= 40 && code <= 51)
		{
			int k = g_dt.rtop + code - 40;
			if (k >= (int)g_dt.rlist.size()) return 0;
			RdTune(g_dt.rlist[k].ref);
			RdRead();
			RdRows(v);
			return 1;
		}
		if (code == 52 && g_dt.rsel)
		{
			RdTune(g_dt.rsel);
			RdRead();
			RdRows(v);
			return 1;
		}
	}
	return 0;
}
// the NOTES text: its whole height (a frame late, the engine lays it out), the scroll bar, whole lines
static int NtScroll(void *v, float mx, float my, int wheel, bool drag)
{
	void *bw = Kid(v, "Bw"), *sb = Kid(v, "Sb");
	if (!bw || !sb) return 0;
	void *tz = Kid(bw, "Tz");
	float h = GetF(bw, "_h", 574), ln = GetF(bw, "_ln", 17.94f);
	if (ln < 1) ln = 17.94f;
	float whole = GetV(tz, kTvY, 0) + GetV(tz, kTvHeight, 0) + g_dt.nsy + 8;
	float maxsy = whole > h ? ceilf((whole - h) / ln - 0.01f) * ln : 0;
	float sy = g_dt.nsy;
	int snd = 0;
	float bx = GetV(bw, kTvX, 0), by = GetV(bw, kTvY, 0);
	bool overSheet = mx >= bx && mx < bx + GetV(bw, kTvWidth, 900) && my >= by && my < by + h;
	if (wheel && overSheet) sy += wheel * 3 * ln;
	float th = whole > h ? h * h / whole : h;
	if (th < 40) th = 40;
	if (drag && maxsy > 0)
	{
		float sby = GetV(sb, kTvY, 0);
		float f = (my - sby - th / 2) / (h - th);
		f = f < 0 ? 0 : (f > 1 ? 1 : f);
		sy = floorf(f * maxsy / ln + 0.5f) * ln;
	}
	if (sy > maxsy) sy = maxsy;
	if (sy < 0) sy = 0;
	if (sy != g_dt.nsy)
	{
		g_dt.nsy = sy;
		SetF(bw, "_sy", sy);
		snd = 4;
	}
	SetNum(sb, "_on", maxsy > 0 ? 1.0f : 0.0f);
	SetNum(sb, "_th", th);
	SetNum(sb, "_hh", h);
	SetNum(sb, "_ty", maxsy > 0 ? (h - th) * sy / maxsy : 0);
	SetNum(sb, "_hov", (drag || g_dt.hovCode == 99) ? 1.0f : 0.0f);
	return snd;
}
static int DtFrame(float mx, float my, int wheel, bool held)
{
	int view = DtShown();
	void *v = DtView(view);
	if (!v) return 0;
	void *ov = OvumTile();
	bool drag = held && GetF(ov, "_mp", 0) == 101;
	int snd = 0;
	double now = DtNow();
	static double last = 0;
	float dt = (last > 0 && now - last < 0.5) ? (float)(now - last) : 0.0f;
	last = now;
	if (view == 0)
	{
		// the deck follows the tape (it ends by itself, or the stock Pip-Boy / a load stopped it); the reels turn
		NtDeck(v);
		void *bp = Kid(v, "Bp");
		if (GetF(bp, "_ply", 0) == 1)
		{
			g_dt.nrz += 2.6f * dt;
			if (g_dt.nrz > 6.2831853f) g_dt.nrz -= 6.2831853f;
			SetF(bp, "_rz", g_dt.nrz);
		}
		snd = NtScroll(v, mx, my, wheel, drag);
		// over the list the wheel turns the page
		if (wheel && mx >= 24 && mx < 624 && my >= 146 && my < 826)
		{
			int t = g_dt.ntop + wheel * 17;
			if (t >= 0 && t < (int)g_dt.nlist.size()) { g_dt.ntop = t; NtRows(v); snd = 4; }
		}
	}
	else if (view == 1)
	{
		if (wheel)
		{
			int n = (int)GetF(v, "_n", 0), t = g_dt.ctop + wheel * 18;
			if (t >= 0 && t < n) { g_dt.ctop = t; CgFill(v); snd = 4; }
		}
	}
	else if (view == 2)
	{
		if (wheel && g_dt.rlist.size() > 12)
		{
			int t = g_dt.rtop + wheel;
			if (t >= 0 && t <= (int)g_dt.rlist.size() - 12) { g_dt.rtop = t; RdRows(v); snd = 4; }
		}
		// twice a second: in range / playing / the signal
		if (now - g_dt.rlast > 0.5)
		{
			g_dt.rlast = (float)now;
			RdRead();
			if (!RdFind(g_dt.rsel)) g_dt.rsel = RadioPlaying();
			RdRows(v);
			uint8_t *st = RadioState();
			g_dt.rsig = (RadioOn() && st) ? st[0x14] / 100.0f : 0;
			void *sg = Kid(v, "Sg");
			SetNum(sg, "_fr", g_dt.rsig);
			std::string s = (RadioOn() && st) ? std::to_string((int)st[0x14]) + " %" : " ";
			SetText(Kid(sg, "V"), s.c_str());
		}
		// the scope: the waves roll, their height eases to the signal with a slow sway, flat when off
		void *wv = Kid(v, "Wv");
		float ww = GetF(wv, "_ww", 1020);
		if (ww < 1) ww = 1020;
		bool on = RadioPlaying() != nullptr;
		g_dt.rwa = fmodf(g_dt.rwa + 260.0f * dt, ww);
		g_dt.rwb = fmodf(g_dt.rwb + 170.0f * dt, ww);
		g_dt.rsway += dt;
		float target = on ? 0.3f + 0.5f * g_dt.rsig + 0.06f * sinf(g_dt.rsway * 1.3f) : 0.0f;
		float k = dt * 4.0f;
		g_dt.ram += (target - g_dt.ram) * (k > 1 ? 1 : k);
		if (!on && g_dt.ram < 0.01f) g_dt.ram = 0;
		SetF(wv, "_wa", g_dt.rwa);
		SetF(wv, "_wb", g_dt.rwb);
		SetF(wv, "_am", g_dt.ram);
		// the needle eases to the picked station in a quarter of a second
		int n = (int)g_dt.rlist.size(), si = -1;
		for (int i = 0; i < n; i++) if (g_dt.rlist[i].ref == g_dt.rsel) si = i;
		float want = si >= 0 ? (float)(si + 1) / (n + 1) : 0.0f;
		if (g_dt.rnx < 0) g_dt.rnx = want;
		float kk = dt / 0.25f;
		g_dt.rnx += (want - g_dt.rnx) * (kk > 1 ? 1 : kk);
		SetNum(v, "_nx", g_dt.rnx);
	}
	else if (view == 4)
	{
		int rows = ((int)g_dt.plist.size() + 1) / 2, t = g_dt.ptop;
		if (wheel) t += wheel;
		void *rs = Kid(v, "Rs");
		if (drag && rows > 6)
		{
			float h = GetF(rs, "_hh", 782), th = GetF(rs, "_th", 100), y = GetV(rs, kTvY, 106);
			float f = (my - y - th / 2) / (h - th);
			f = f < 0 ? 0 : (f > 1 ? 1 : f);
			t = (int)floorf(f * (rows - 6) + 0.5f);
		}
		if (t > rows - 6) t = rows - 6;
		if (t < 0) t = 0;
		if (t != g_dt.ptop) { g_dt.ptop = t; RpCards(v); snd = 4; }
		SetNum(rs, "_hov", (drag || g_dt.hovCode == 99) ? 1.0f : 0.0f);
	}
	return snd;
}
static void DtShow(int view)
{
	void *v = DtView(view);
	if (!v) { Log("data: view %d is not built", view); return; }
	void *d = Page("D");
	if (view <= 2)
		for (int i = 0; i < 3; i++) SetNum(Kid(d, NameN("Ds", i).c_str()), "_act", i == view ? 1.0f : 0.0f);
	DtHover(-1, -1);	// the light of what the cursor was over goes out (the next hit lights it again)
	if (view == 0) NtFill(v);
	else if (view == 1) { CgRead(); CgFill(v); Log("data: CHALLENGES %d listed", (int)g_dt.clist.size()); }
	else if (view == 2) { g_dt.rnx = -1; RdFill(v); }
	else if (view == 3) RcFill(v);
	else if (view == 4) { RpRead(); RpCards(v); Log("data: REPUTATION %d known", (int)g_dt.plist.size()); }
}
static void DataEvent(void *, void *)
{
	void *ov = OvumTile();
	if (!ov) return;
	int op = (int)GetF(ov, "_dop", 0);
	if (op == 1) SetF(ov, "_dhc", (float)DtHit(GetF(ov, "_dmx", 0), GetF(ov, "_dmy", 0)));
	else if (op == 2) SetF(ov, "_dsn", (float)DtClick((int)GetF(ov, "_dcode", -1)));
	else if (op == 3) SetF(ov, "_dsn", (float)DtFrame(GetF(ov, "_dmx", 0), GetF(ov, "_dmy", 0), (int)GetF(ov, "_dwh", 0),
		GetF(ov, "_dbt", 0) == 1));
	else if (op == 4) DtShow((int)GetF(ov, "_dview", -1));
}
