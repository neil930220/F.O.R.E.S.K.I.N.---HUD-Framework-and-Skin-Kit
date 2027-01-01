// O.V.U.M. 0.57 / 0.58: the DATA page (NOTES / CHALLENGES / RADIO, the holotape deck) and OVERALL's RECORDS / REPUTATION tested outside the game
// with the very code OVUM.dll runs (editor/ovum/datapages.h, included whole). Built 32-bit and not position independent:
//   g++ -m32 -no-pie -O1 -std=c++17 -o /tmp/dt_test tools/ovum/look/dt_test.cpp && /tmp/dt_test tools/ovum/look
// 0.59.1: run tools/ovum/look/trait_check.py first - it writes look_roots.txt (the traits the scripts declare on the
// tiles made here by hand); script writes go through ScriptSetF, which fails on a trait the game would not have.
// The game's memory from 0x00400000 to 0x01300000 is made here (mmap): every engine function datapages.h calls gets a
// jump to a stand-in below (tiles and traits, the text measure, FileFinder, note / challenge texts, radio, reputation,
// karma), every global it reads (player, DataHandler, radio state, misc stats, settings) is a fake of the game's layout
// (offsets from the research notes). The tiles are built from the look files (look_*.xml), so the hit tests use the
// places the looks draw. What it cannot show: that those offsets and calls are the game's (that is the first run's log).
#include <cstdio>
#include <cstdlib>
#include <cstdarg>
#include <cstring>
#include <cstdint>
#include <cstddef>
#include <cmath>
#include <ctime>
#include <strings.h>
#include <sys/mman.h>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <algorithm>
#include <functional>
#include <fstream>
#include <sstream>

#define __thiscall __attribute__((thiscall))
#define __cdecl __attribute__((cdecl))
#define __fastcall __attribute__((fastcall))
#define _stricmp strcasecmp
struct LARGE_INTEGER { long long QuadPart; };
static double g_clock = 1000.0;		// seconds, moved by the tests
static void QueryPerformanceFrequency(LARGE_INTEGER *f) { f->QuadPart = 1000000; }
static void QueryPerformanceCounter(LARGE_INTEGER *c) { c->QuadPart = (long long)(g_clock * 1000000.0); }
static_assert(sizeof(void *) == 4, "build with -m32: the game's layout");

// ---------------------------------------------------------------- the helpers of ovum.cpp (same code, same addresses)
static std::vector<std::string> g_logLines;
static void Log(const char *fmt, ...)
{
	char b[2048];
	va_list a;
	va_start(a, fmt);
	vsnprintf(b, sizeof b, fmt, a);
	va_end(a);
	g_logLines.push_back(b);
}
typedef int (__cdecl *AddTraitFn)(const char *, int);
typedef void (__thiscall *SetStrFn)(void *, int, const char *, bool);
typedef void (__thiscall *SetFltFn)(void *, int, float, bool);
typedef void *(__thiscall *FindValFn)(void *, int);
typedef void *(__thiscall *ChildFn)(void *, const char *);
static const int kFilename = 0xFCC;
static int TraitId(const char *n) { return ((AddTraitFn)0x00A00940)(n, -1); }
static void *Child(void *t, const char *n) { return t ? ((ChildFn)0x00A03DA0)(t, n) : nullptr; }
#include "../../../editor/ovum/tkpick.h"
static float GetF(void *t, const char *n, float fb)
{
	if (!t) return fb;
	int id = TraitId(n);
	if (id < 10000) return fb;
	void *v = ((FindValFn)0x00A00E90)(t, id);
	return v ? *(float *)((uint8_t *)v + 8) : fb;
}
static void SetF(void *t, const char *n, float v)
{
	if (!t) return;
	int id = TraitId(n);
	if (id >= 10000) ((SetFltFn)0x00A012D0)(t, id, v, false);
}
static void SetFile(void *t, const char *s) { if (t) ((SetStrFn)0x00A01350)(t, kFilename, s ? s : "", false); }
static void *OvumTile()
{
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	if (!hud) return nullptr;
	void *root = Child(*(void **)(hud + 4), "HSF_Root");
	void *o = Kid(root, "OVUM");
	return o ? o : Child(root, "OVUM");
}
static void *Page(const char *n) { return Kid(Kid(OvumTile(), "P"), n); }
static uint8_t *Player() { return *(uint8_t **)0x011DEA3C; }
static const char *StrOf(const uint8_t *s)
{
	const char *d = *(const char *const *)s;
	return (d && *(const uint16_t *)(s + 4)) ? d : "";
}
static const int kTvString = 0xFC4, kTvClips = 0xFAE, kTvHeight = 0xFB0, kTvWidth = 0xFB1, kTvFont = 0xFB9,
	kTvWrap = 0xFBA, kTvZoom = 0xFB8;
static float GetV(void *t, int id, float fb)
{
	if (!t) return fb;
	void *v = ((FindValFn)0x00A00E90)(t, id);
	return v ? *(float *)((uint8_t *)v + 8) : fb;
}
static const char *GetStr(void *t, int id)
{
	if (!t) return "";
	void *v = ((FindValFn)0x00A00E90)(t, id);
	const char *s = v ? *(const char **)((uint8_t *)v + 0x0C) : nullptr;
	return s ? s : "";
}
static void SetText(void *t, const char *s) { if (t) ((SetStrFn)0x00A01350)(t, kTvString, s && *s ? s : " ", false); }
static std::string Upper(const char *s)
{
	std::string r = s ? s : "";
	for (char &c : r) c = (char)toupper((unsigned char)c);
	return r;
}
static void Reclip(void *t)
{
	if (!t) return;
	for (uint8_t *nd = *(uint8_t **)((uint8_t *)t + 4); nd; nd = *(uint8_t **)nd)
	{
		void *c = *(void **)(nd + 8);
		if (!c) continue;
		float v = GetV(c, kTvClips, -1);
		if (v > 0) ((SetFltFn)0x00A012D0)(c, kTvClips, v == 1 ? 2.0f : 1.0f, false);
		Reclip(c);
	}
}
static std::string g_gameDir = "/nonexistent/";

#include "../../../editor/ovum/datapages.h"

// ---------------------------------------------------------------- tiles (the game's layout: +4 children, +0x20 name)
struct Node;
struct Tile
{
	void *vtable;
	Node *head;
	uint8_t pad[0x18];
	const char *name;
	Node *tail;
	Tile *parent;
};
struct Node { Node *next; Node *prev; Tile *tile; };
static_assert(offsetof(Tile, name) == 0x20, "Tile +0x20 name");
struct Val { uint32_t a, b; float f; const char *s; };	// +8 float, +0x0C string (TileValue)
static std::map<Tile *, std::map<int, Val *>> g_vals;
static std::map<std::string, int> g_traitIds;
static std::vector<std::string *> g_keep;
static Tile *MakeTile(Tile *parent, const std::string &name)
{
	Tile *t = new Tile();
	std::string *n = new std::string(name);
	g_keep.push_back(n);
	t->name = n->c_str();
	t->parent = parent;
	if (parent)
	{
		Node *nd = new Node();
		nd->tile = t;
		if (parent->tail) { parent->tail->next = nd; nd->prev = parent->tail; }
		else parent->head = nd;
		parent->tail = nd;
	}
	return t;
}
static Val *ValOf(void *t, int id, bool make)
{
	auto &m = g_vals[(Tile *)t];
	auto it = m.find(id);
	if (it != m.end()) return it->second;
	if (!make) return nullptr;
	Val *v = new Val();
	m[id] = v;
	return v;
}
static int __cdecl St_AddTrait(const char *n, int)
{
	auto it = g_traitIds.find(n);
	if (it != g_traitIds.end()) return it->second;
	int id = 10000 + (int)g_traitIds.size();
	g_traitIds[n] = id;
	return id;
}
static void *__thiscall St_FindVal(void *t, int id) { return ValOf(t, id, false); }
static void __thiscall St_SetF(void *t, int id, float v, bool) { ValOf(t, id, true)->f = v; }
static void __thiscall St_SetS(void *t, int id, const char *s, bool)
{
	std::string *k = new std::string(s ? s : "");
	g_keep.push_back(k);
	ValOf(t, id, true)->s = k->c_str();
}
static Tile *Deep(Tile *t, const char *n)
{
	for (Node *nd = t ? t->head : nullptr; nd; nd = nd->next)
	{
		if (strcmp(nd->tile->name, n) == 0) return nd->tile;
		if (Tile *r = Deep(nd->tile, n)) return r;
	}
	return nullptr;
}
static void *__thiscall St_Child(void *t, const char *n) { return Deep((Tile *)t, n); }

// the text measure: 9 units a letter at zoom 100 (the test's own font). 0.59.2: with BENCH_FONTS=file (bench_fit.py
// --fonts-out) the game's own Bender / Bender Bold advances instead - for the renders, so the dumped windows break and
// cut words as the game does (the checks are written for the 9-unit font)
static std::map<int, std::vector<float>> g_adv;
static void *__thiscall St_StrDims(void *, float *dims, const char *s, int font, float, int)
{
	auto f = g_adv.find(font);
	if (f != g_adv.end())
	{
		float w = 0;
		for (const unsigned char *c = (const unsigned char *)s; *c; c++) w += f->second[*c];
		dims[0] = w;
		dims[1] = 23;
		dims[2] = 1;
		return dims;
	}
	dims[0] = 9.0f * (float)strlen(s);
	dims[1] = 23;
	dims[2] = 1;
	return dims;
}
static std::set<std::string> g_files;		// "Data\Textures\..." that exist
static std::set<std::string> g_loose;		// 0.60: of those, the loose ones (FileFinder says 1)
static int __cdecl St_FileExist(const char *p, char *, unsigned, unsigned) { return g_loose.count(p) ? 1 : g_files.count(p) ? 2 : 0; }
static std::map<void *, std::string> g_texts;	// description -> its text (note words, challenge descriptions)
static int g_descReads = 0;
static const char *__thiscall St_DescText(void *desc, void *, uint32_t)
{
	g_descReads++;
	static std::string buf;
	auto it = g_texts.find(desc);
	buf = it == g_texts.end() ? "" : it->second;
	return buf.c_str();
}
static void __thiscall St_SetRead(void *note, bool r) { *(bool *)((uint8_t *)note + 0x7D) = r; }
static void *__cdecl St_TopicInfo(void *qdi, uint32_t i) { return ((void **)(*(uint8_t **)((uint8_t *)qdi + 0x14)))[i]; }
static void *__thiscall St_Responses(void *info, void *list) { *(void **)list = *(void **)info; return list; }
static void __thiscall St_FreeResponses(void *) {}
// radio
struct SN { void *item; SN *next; };
static std::vector<uint8_t *> g_inRange;
static std::map<uint8_t *, std::string> g_stName;
static std::set<uint8_t *> g_notPip;
static void __cdecl St_FindStations(void *, void *out, void *)
{
	SN *n = (SN *)out;
	for (size_t i = 0; i < g_inRange.size(); i++)
	{
		if (i == 0) { n->item = g_inRange[0]; continue; }
		SN *m = new SN{ g_inRange[i], nullptr };
		n->next = m;
		n = m;
	}
}
static void __thiscall St_RemoveAll(void *) {}
static bool __cdecl St_NotPip(void *base) { return g_notPip.count((uint8_t *)base) != 0; }
static const char *__thiscall St_RefName(void *ref) { return g_stName[(uint8_t *)ref].c_str(); }
static std::vector<std::string> g_radioCalls;
static bool __cdecl St_SetRadio(bool on)
{
	*(bool *)0x011DD434 = on;
	if (!on) **(uint8_t ***)0x011DD42C = nullptr;
	g_radioCalls.push_back(on ? "on" : "off");
	return true;
}
static bool __cdecl St_Tune(void *ref, bool)
{
	**(uint8_t ***)0x011DD42C = (uint8_t *)ref;
	g_radioCalls.push_back("tune " + g_stName[(uint8_t *)ref]);
	return true;
}
// reputation, karma, misc stats
static const char *__thiscall St_RepTitle(void *) { return "Accepted"; }
static uint8_t __thiscall St_RepRank(void *r, int fame) { return (uint8_t)(*(float *)((uint8_t *)r + (fame ? 0x44 : 0x48)) / 10); }
static int __cdecl St_KarmaBand(float k) { return k >= 750 ? 3 : k >= 250 ? 0 : k > -250 ? 1 : k > -750 ? 2 : 4; }
static const char *__cdecl St_KarmaTitle(void *) { return "Wanderer"; }
static int __cdecl St_MiscStat(int i) { return i == 0 ? 0 : i * 1234; }
static float g_karma = 0;
static float __thiscall St_GetAV(void *, int av) { return av == 23 ? g_karma : 0; }

// 0.58 the holotape deck: a fake MapMenu / BSAudio / dialogue that write down every call in order (g_ev)
static std::vector<std::string> g_ev;
static uint8_t *g_mm, *g_au;
static std::map<void *, void *> g_sound, g_speaker;	// note -> its sound / speaker
static std::map<void *, std::string> g_voice;			// response -> its voice file
static int g_alive = 0;								// Character + Conversation made and not deleted
static std::string Evs() { std::string r; for (auto &e : g_ev) r += e + ","; return r; }
static void *__cdecl St_Audio() { return g_au; }
static int __thiscall St_NoteType(void *n) { return *(int8_t *)((uint8_t *)n + 0x7C); }
static void *__thiscall St_NoteSound(void *n) { auto it = g_sound.find(n); return it == g_sound.end() ? nullptr : it->second; }
static void *__thiscall St_NoteTopic(void *n) { return St_NoteType(n) == 3 ? *(void **)((uint8_t *)n + 0x6C) : nullptr; }
static void *__thiscall St_NoteSpeaker(void *n) { auto it = g_speaker.find(n); return it == g_speaker.end() ? nullptr : it->second; }
static void Quiet(void *m) { *(void **)((uint8_t *)m + 0xB8) = nullptr; *(bool *)((uint8_t *)m + 0xBC) = false; }
static void __thiscall St_Refresh(void *m) { g_ev.push_back("refresh"); Quiet(m); }
static void __cdecl St_StopMapSounds() { g_ev.push_back("stopsounds"); Quiet(g_mm); }
static void __fastcall St_DeactMapDlg(void *au) { g_ev.push_back(au == g_au ? "deactdlg" : "deactdlg?"); }
static void __cdecl St_DeactAudio() { g_ev.push_back("deactaudio"); }
static void *__cdecl St_New(uint32_t n) { g_alive++; return calloc(1, n); }
static void __thiscall St_NpcDel(void *npc, uint32_t f) { g_ev.push_back(f == 1 ? "delnpc" : "delnpc?"); g_alive--; free(npc); }
static void *g_npcVt[1] = { (void *)St_NpcDel };
static void *__thiscall St_Character(void *t, bool) { *(void ***)t = g_npcVt; return t; }
static void __thiscall St_Notify(void *) { g_ev.push_back("notify"); }
static void __thiscall St_ClearRef(void *npc, void *base) { ((void **)npc)[1] = base; g_ev.push_back("base"); }
// Conversation: +0 npc, +4 the item; item: +0 info, +4 the response playing (the same getter 0x0083C820 reads +4 of
// both, as in the game where GetCurrentItem and GetActiveResponse are one folded function)
static void *__thiscall St_Conv(void *cv, void *npc, void *pc, void *topic)
{
	((void **)cv)[0] = npc;
	((void **)cv)[2] = topic;
	g_ev.push_back(pc == *(void **)0x011DEA3C ? "conv" : "conv?");
	return cv;
}
static bool __thiscall St_FirstItem(void *cv)
{
	uint8_t *topic = (uint8_t *)((void **)cv)[2];
	uint8_t *qdi = *(uint8_t **)(topic + 0x2C);
	void *info = ((void **)(*(uint8_t **)(qdi + 0x14)))[0];
	void **item = (void **)calloc(1, 8);
	item[0] = info;
	((void **)cv)[1] = item;
	return true;
}
static void *__thiscall St_Get4(void *o) { return ((void **)o)[1]; }
static bool __thiscall St_SelDefault(void *item) { void *r = *(void **)((void **)item)[0]; ((void **)item)[1] = r; return r != nullptr; }
static bool __thiscall St_NextResp(void *item) { uint8_t *r = (uint8_t *)((void **)item)[1]; r = *(uint8_t **)(r + 0x28); ((void **)item)[1] = r; return r != nullptr; }
static void *__thiscall St_GetInfo(void *item) { return ((void **)item)[0]; }
static void *__thiscall St_DlgText(void *resp) { return (uint8_t *)resp + 0x18; }
static void __thiscall St_SubAdd(void *list, void *text) { g_ev.push_back("sub:" + std::string(*(const char **)text).substr(0, 8)); (void)list; }
static void __thiscall St_Result(void *info, int which, void *npc) { g_ev.push_back(which == 0 ? "begin" : which == 1 ? "end" : "?"); (void)info; (void)npc; }
static std::string g_pathBuf;
static void *__thiscall St_VoicePath(void *resp) { static const char *p; g_pathBuf = g_voice[resp]; p = g_pathBuf.c_str(); return &p; }
static const char *__thiscall St_BStr(void *b) { return *(const char **)b; }
static void *__thiscall St_ById(void *au, void *h, uint32_t id, uint32_t fl) { ((uint32_t *)h)[0] = id; g_ev.push_back("byid:" + std::to_string(id) + "/" + std::to_string(fl)); (void)au; return h; }
static void *__thiscall St_ByPath(void *au, void *h, const char *p, uint32_t fl, void *) { ((uint32_t *)h)[0] = 7; g_ev.push_back("bypath:" + std::string(p) + "/" + std::to_string(fl)); (void)au; return h; }
static bool __thiscall St_Vol(void *, float v) { char b[32]; snprintf(b, 32, "vol%g", v); g_ev.push_back(b); return true; }
static void __thiscall St_AddTail(void *list, const void *h) { g_ev.push_back(list == g_mm + 0x98 && ((const uint32_t *)h)[0] ? "add" : "add?"); }
static void *__thiscall St_ByEdid(void *, void *h, const char *n, uint32_t fl) { g_ev.push_back(std::string(n) + "/" + std::to_string(fl)); return h; }
static bool __thiscall St_Play(void *, bool loop) { g_ev.push_back(loop ? "play?" : "play"); return true; }
static void __cdecl St_Enable() { g_ev.push_back("enable"); }
static void __thiscall St_Enter(void *au) { g_ev.push_back(au == g_au ? "enter" : "enter?"); }
static void *__thiscall St_ConvDel(void *cv, uint32_t f) { g_ev.push_back(f == 1 ? "delconv" : "delconv?"); g_alive--; free(cv); return cv; }

static void Jump(uint32_t at, void *to)
{
	uint8_t *p = (uint8_t *)at;
	p[0] = 0xE9;
	*(int32_t *)(p + 1) = (int32_t)((uint8_t *)to - (p + 5));
}

// ---------------------------------------------------------------- the look files -> tiles
static int TraitOf(const std::string &tag)
{
	static const std::map<std::string, int> k = { { "x", 0xFA1 }, { "y", 0xFA2 }, { "width", 0xFB1 }, { "height", 0xFB0 },
		{ "string", 0xFC4 }, { "filename", 0xFCC }, { "clips", 0xFAE }, { "font", 0xFB9 }, { "wrapwidth", 0xFBA }, { "zoom", 0xFB8 } };
	auto it = k.find(tag);
	if (it != k.end()) return it->second;
	if (!tag.empty() && tag[0] == '_') return St_AddTrait(tag.c_str(), -1);
	return 0;
}
static std::string Unesc(const std::string &s)
{
	std::string r;
	for (size_t i = 0; i < s.size(); i++)
	{
		if (s[i] == '&')
		{
			size_t e = s.find(';', i);
			std::string n = s.substr(i + 1, e - i - 1);
			r += n == "amp" ? "&" : n == "lt" ? "<" : n == "gt" ? ">" : n == "quot" ? "\"" : n == "apos" ? "'" : "?";
			i = e;
		}
		else r += s[i];
	}
	return r;
}
// a small reader for the generated look XML: tiles rect / image / text with a name, value elements with a plain text
static void LoadLook(Tile *under, const std::string &path)
{
	std::ifstream f(path);
	if (!f) { printf("cannot read %s\n", path.c_str()); exit(2); }
	std::stringstream ss;
	ss << f.rdbuf();
	std::string s = ss.str();
	struct El { std::string tag; Tile *tile; bool kids; size_t textAt; };
	std::vector<El> st;
	Tile *cur = under;
	size_t i = 0;
	while ((i = s.find('<', i)) != std::string::npos)
	{
		size_t e = s.find('>', i);
		std::string in = s.substr(i + 1, e - i - 1);
		if (in[0] == '/')
		{
			El el = st.back();
			st.pop_back();
			if (el.tile) cur = el.tile->parent;
			else if (!el.kids && cur)
			{
				int id = TraitOf(el.tag);
				std::string text = Unesc(s.substr(el.textAt, i - el.textAt));
				if (id == 0xFC4 || id == 0xFCC) St_SetS(cur, id, text.c_str(), false);
				else if (id) St_SetF(cur, id, text == "@B@" ? 28.0f : text == "@F@" ? 27.0f : (float)atof(text.c_str()), false);
			}
			if (!st.empty()) st.back().kids = true;
		}
		else
		{
			bool self = in.back() == '/';
			std::string tag = in.substr(0, in.find_first_of(" /"));
			if (!st.empty()) st.back().kids = true;
			if (!self)
			{
				El el{ tag, nullptr, false, e + 1 };
				size_t np = in.find("name=\"");
				if ((tag == "rect" || tag == "image" || tag == "text") && np != std::string::npos)
				{
					std::string nm = in.substr(np + 6, in.find('"', np + 6) - np - 6);
					el.tile = MakeTile(cur, nm);
					cur = el.tile;
				}
				st.push_back(el);
			}
		}
		i = e + 1;
	}
}

// ---------------------------------------------------------------- checks
static int g_fail = 0, g_ok = 0;
static void Check(bool c, const char *what, const std::string &got = "")
{
	if (c) g_ok++;
	else { g_fail++; printf("FAIL  %s%s%s\n", what, got.empty() ? "" : "  got: ", got.c_str()); }
}
static std::string Txt(void *t) { return t ? GetStr(t, kTvString) : "(no tile)"; }
static std::string Fl(void *t) { return t ? GetStr(t, kFilename) : "(no tile)"; }
static float N(void *t, const char *n) { return GetF(t, n, -999); }
static void *P(void *t, const char *path)
{
	std::string p = path, part;
	std::stringstream ss(p);
	while (t && std::getline(ss, part, '/')) t = Kid(t, part.c_str());
	return t;
}
// OVUM traits the scripts set, then the event, as DtHit.gek / DtClick.gek / DtCtl.gek / DtShow.gek do
// 0.59.1: a script's SetUIFloat makes no trait the XML did not declare (the game drops the write: the DATA page of 0.59
// never got _dop / _dview). ScriptSetF writes only a trait the tile has and fails a check otherwise; the tiles made
// here by hand get their traits from look_roots.txt (trait_check.py: what Build.gek / DtBuild.gek / SubBuild.gek declare)
static std::string PathOf(void *t)
{
	std::string s;
	for (Tile *x = (Tile *)t; x; x = x->parent) s = std::string(x->name) + (s.empty() ? "" : "/") + s;
	return s;
}
static void ScriptSetF(void *t, const char *n, float v)
{
	if (!t || !ValOf(t, TraitId(n), false))
	{
		Check(false, "a script writes a trait no XML declared - the game drops it", PathOf(t) + "/" + n);
		return;
	}
	SetF(t, n, v);
}
static std::vector<std::pair<std::string, std::pair<std::string, float>>> g_roots;
static void LoadRoots(const std::string &path)
{
	std::ifstream f(path);
	if (!f) { printf("cannot read %s - run trait_check.py first\n", path.c_str()); exit(2); }
	std::string ln;
	while (std::getline(f, ln))
	{
		if (ln.empty() || ln[0] == '#') continue;
		std::stringstream ss(ln);
		std::string at, nm;
		float v = 0;
		ss >> at >> nm >> v;
		g_roots.push_back({ at, { nm, v } });
	}
}
static void DeclareRoots(void *t, const char *at)
{
	int n = 0;
	for (auto &r : g_roots)
		if (r.first == at) { St_SetF(t, TraitId(r.second.first.c_str()), r.second.second, false); n++; }
	if (!n) { printf("look_roots.txt has nothing for %s\n", at); exit(2); }
}
static Tile *g_ov;
static int Hit(float x, float y) { ScriptSetF(g_ov, "_dmx", x); ScriptSetF(g_ov, "_dmy", y); ScriptSetF(g_ov, "_dop", 1); DataEvent(nullptr, nullptr); return (int)GetF(g_ov, "_dhc", -9); }
static int Click(int code) { ScriptSetF(g_ov, "_dcode", (float)code); ScriptSetF(g_ov, "_dop", 2); DataEvent(nullptr, nullptr); return (int)GetF(g_ov, "_dsn", -9); }
static int Frame(float x, float y, int wheel, bool held = false)
{
	ScriptSetF(g_ov, "_dmx", x); ScriptSetF(g_ov, "_dmy", y); ScriptSetF(g_ov, "_dwh", (float)wheel); ScriptSetF(g_ov, "_dbt", held ? 1.0f : 0.0f);
	ScriptSetF(g_ov, "_dop", 3);
	DataEvent(nullptr, nullptr);
	return (int)GetF(g_ov, "_dsn", -9);
}
static void Show(int view) { ScriptSetF(g_ov, "_dview", (float)view); ScriptSetF(g_ov, "_dop", 4); DataEvent(nullptr, nullptr); }
static float Cx(void *t) { return GetV(t, kTvX, 0) + GetF(t, "_hw", 0) / 2; }
static float Cy(void *t) { return GetV(t, kTvY, 0) + GetF(t, "_hh", 0) / 2; }

// ---------------------------------------------------------------- the game's data
static uint8_t *Mem(size_t n) { uint8_t *p = (uint8_t *)calloc(1, n); return p; }
static void BStr(uint8_t *at, const std::string &s)
{
	std::string *k = new std::string(s);
	g_keep.push_back(k);
	*(const char **)at = k->c_str();
	*(uint16_t *)(at + 4) = (uint16_t)s.size();
}
static void Push(uint8_t *head, void *item)		// tList: node {item, next} with the first node inline
{
	if (!*(void **)head) { *(void **)head = item; return; }
	uint8_t *n = head;
	while (*(uint8_t **)(n + 4)) n = *(uint8_t **)(n + 4);
	uint8_t *m = Mem(8);
	*(void **)m = item;
	*(uint8_t **)(n + 4) = m;
}
static uint8_t *g_pc;
static uint8_t *MakeQuest(const std::string &name) { uint8_t *q = Mem(0x80); BStr(q + 0x34, name); return q; }
static uint8_t *MakeNote(const std::string &name, int type, bool read, uint8_t *quest, const std::string &words)
{
	uint8_t *n = Mem(0x80);
	BStr(n + 0x4C, name);
	*(int8_t *)(n + 0x7C) = (int8_t)type;
	*(bool *)(n + 0x7D) = read;
	if (quest) Push(n + 0x74, quest);
	if (type == 1)
	{
		uint8_t *desc = Mem(16);
		*(uint8_t **)(n + 0x6C) = desc;
		g_texts[desc] = words;
	}
	else if (type == 3 || type == 0)
	{
		// topic +0x2C list of qdi; qdi +0x10 count, +0x14 (test only) infos; info +0 (test only) the responses
		uint8_t *topic = Mem(0x40), *qdi = Mem(0x20), *info = Mem(8), *r1 = Mem(0x30), *r2 = Mem(0x30);
		BStr(r1 + 0x18, words);
		BStr(r2 + 0x18, "(end of tape)");
		*(uint8_t **)(r1 + 0x28) = r2;
		*(uint8_t **)info = r1;
		void **infos = (void **)Mem(8);
		infos[0] = info;
		*(uint32_t *)(qdi + 0x10) = 1;
		*(void ***)(qdi + 0x14) = infos;
		Push(topic + 0x2C, qdi);
		*(uint8_t **)(n + 0x6C) = topic;
	}
	else if (type == 2)
	{
		uint8_t *tex = Mem(16);
		BStr(tex + 4, "Interface\\Notes\\photo.dds");
		*(uint8_t **)(n + 0x6C) = tex;
	}
	return n;
}
static void SetNotes(const std::vector<uint8_t *> &newestFirst)
{
	memset(g_pc + 0x5E4, 0, 8);
	for (uint8_t *n : newestFirst) Push(g_pc + 0x5E4, n);
}
static uint8_t *g_dh;
static uint8_t *MakeChal(const std::string &name, int type, int prog, int thr, uint16_t df, uint32_t rf, const std::string &icon = "")
{
	uint8_t *c = Mem(0x80);
	BStr(c + 0x1C, name);
	BStr(c + 0x3C, icon);
	*(int32_t *)(c + 0x54) = type;
	*(int32_t *)(c + 0x58) = thr;
	*(uint16_t *)(c + 0x5C) = df;
	*(int32_t *)(c + 0x6C) = prog;
	*(uint32_t *)(c + 0x70) = rf;
	g_texts[c + 0x24] = "Do the thing " + name;
	Push(g_dh + 0x98, c);
	return c;
}
static uint8_t *MakeRep(const std::string &name, float fame, float inf, const std::string &pic = "")
{
	uint8_t *r = Mem(0x60);
	BStr(r + 0x1C, name);
	BStr(r + 0x28, pic);
	*(float *)(r + 0x40) = 100;
	*(float *)(r + 0x44) = fame;
	*(float *)(r + 0x48) = inf;
	Push(g_dh + 0x90, r);
	return r;
}
static uint8_t *MakeStation(const std::string &name, bool disabled = false, bool notPip = false)
{
	uint8_t *ref = Mem(0x60), *base = Mem(0x20);
	*(uint32_t *)(ref + 8) = disabled ? 0x800 : 0;
	*(uint8_t **)(ref + 0x20) = base;
	g_stName[ref] = name;
	if (notPip) g_notPip.insert(base);
	return ref;
}
static std::string Repeat(const std::string &s, size_t n) { std::string r; while (r.size() < n) r += s; return r.substr(0, n); }

#include "bench_test.h"	// 0.59: REPAIR / WEAPON MODS (editor/ovum/bench.h)
#include "vb_test.h"	// 0.60: the game's Vault Boy pictures (editor/ovum/vbicons.h)

int main(int argc, char **argv)
{
	std::string dir = argc > 1 ? argv[1] : "tools/ovum/look";
	void *m = mmap((void *)0x00400000, 0x00F00000, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
	if (m != (void *)0x00400000) { printf("cannot map the game's memory at 0x00400000\n"); return 2; }
	Jump(0x00A00940, (void *)St_AddTrait);
	Jump(0x00A00E90, (void *)St_FindVal);
	Jump(0x00A012D0, (void *)St_SetF);
	Jump(0x00A01350, (void *)St_SetS);
	Jump(0x00A03DA0, (void *)St_Child);
	Jump(0x00A1B020, (void *)St_StrDims);
	Jump(0x00456A20, (void *)St_FileExist);
	Jump(0x00482E90, (void *)St_DescText);
	Jump(0x005E9300, (void *)St_SetRead);
	Jump(0x00619F20, (void *)St_TopicInfo);
	Jump(0x0061E780, (void *)St_Responses);
	Jump(0x0061CAD0, (void *)St_FreeResponses);
	Jump(0x004FF1A0, (void *)St_FindStations);
	Jump(0x00470470, (void *)St_RemoveAll);
	Jump(0x004FEE60, (void *)St_NotPip);
	Jump(0x0055D520, (void *)St_RefName);
	Jump(0x008324E0, (void *)St_SetRadio);
	Jump(0x00832240, (void *)St_Tune);
	Jump(0x00616710, (void *)St_RepTitle);
	Jump(0x00616950, (void *)St_RepRank);
	Jump(0x0047E040, (void *)St_KarmaBand);
	Jump(0x0047E0E0, (void *)St_KarmaTitle);
	Jump(0x005A3370, (void *)St_MiscStat);
	Jump(0x00453A70, (void *)St_Audio);
	Jump(0x005E8D40, (void *)St_NoteType);
	Jump(0x005E9100, (void *)St_NoteSound);
	Jump(0x005E9240, (void *)St_NoteTopic);
	Jump(0x005E92A0, (void *)St_NoteSpeaker);
	Jump(0x00798AD0, (void *)St_Refresh);
	Jump(0x00798BF0, (void *)St_StopMapSounds);
	Jump(0x00AD8650, (void *)St_DeactMapDlg);
	Jump(0x007624C0, (void *)St_DeactAudio);
	Jump(0x00401000, (void *)St_New);
	Jump(0x008D1F40, (void *)St_Character);
	Jump(0x00484490, (void *)St_Notify);
	Jump(0x00575690, (void *)St_ClearRef);
	Jump(0x0083B850, (void *)St_Conv);
	Jump(0x0083B9A0, (void *)St_FirstItem);
	Jump(0x0083C820, (void *)St_Get4);
	Jump(0x0083C7B0, (void *)St_SelDefault);
	Jump(0x0083C7E0, (void *)St_NextResp);
	Jump(0x0084E3A0, (void *)St_GetInfo);
	Jump(0x006815C0, (void *)St_DlgText);
	Jump(0x007A1AC0, (void *)St_SubAdd);
	Jump(0x0061F170, (void *)St_Result);
	Jump(0x00460140, (void *)St_VoicePath);
	Jump(0x00559450, (void *)St_BStr);
	Jump(0x00AD73B0, (void *)St_ById);
	Jump(0x00AD7480, (void *)St_ByPath);
	Jump(0x00AD89E0, (void *)St_Vol);
	Jump(0x007A19A0, (void *)St_AddTail);
	Jump(0x00AD7550, (void *)St_ByEdid);
	Jump(0x00AD8830, (void *)St_Play);
	Jump(0x00762150, (void *)St_Enable);
	Jump(0x00AD85A0, (void *)St_Enter);
	Jump(0x00798450, (void *)St_ConvDel);
	*(void **)0x011F33F8 = Mem(16);		// FontManager
	if (const char *fp = getenv("BENCH_FONTS"))
	{
		std::ifstream ff(fp);
		int fn, c;
		float a;
		while (ff >> fn >> c >> a)
		{
			auto &v = g_adv[fn];
			if (v.empty()) v.assign(256, 0.0f);
			if (c >= 0 && c < 256) v[c] = a;
		}
		printf("BENCH_FONTS: %d fonts from %s\n", (int)g_adv.size(), fp);
	}

	// the panel: HUDMainMenu / HSF_Root / OVUM / P / D (rail + Nt Cg Rd), O (Rc Rp)
	Tile *hud = MakeTile(nullptr, "HUDMainMenu");
	uint8_t *menu = Mem(16);
	*(Tile **)(menu + 4) = hud;
	*(uint8_t **)0x011D96C0 = menu;
	Tile *root = MakeTile(hud, "HSF_Root");
	g_ov = MakeTile(root, "OVUM");
	Tile *p = MakeTile(g_ov, "P");
	Tile *d = MakeTile(p, "D"), *o = MakeTile(p, "O");
	LoadRoots(dir + "/look_roots.txt");
	DeclareRoots(g_ov, ".");
	DeclareRoots(p, "P");
	DeclareRoots(d, "P/D");
	DeclareRoots(o, "P/O");
	LoadLook(d, dir + "/look_data.xml");
	const char *vn[5] = { "Nt", "Cg", "Rd", "Rc", "Rp" };
	const char *vf[5] = { "notes", "challenges", "radio", "records", "reputation" };
	Tile *view[5];
	for (int i = 0; i < 5; i++)
	{
		view[i] = MakeTile(i < 3 ? d : o, vn[i]);
		DeclareRoots(view[i], ((i < 3 ? "P/D/" : "P/O/") + std::string(vn[i])).c_str());
		LoadLook(view[i], dir + "/look_" + vf[i] + ".xml");
	}
	ScriptSetF(g_ov, "_tab", 6); ScriptSetF(g_ov, "_mp", 0);
	ScriptSetF(d, "_on", 1); ScriptSetF(d, "_sub", 0);
	ScriptSetF(o, "_on", 0); ScriptSetF(o, "_sub", 0);

	g_pc = Mem(0x800);
	*(uint8_t **)0x011DEA3C = g_pc;
	g_dh = Mem(0x100);
	*(uint8_t **)0x011C3F2C = g_dh;

	// ======================================================== NOTES
	Tile *nt = view[0];
	// empty
	SetNotes({});
	Show(0);
	Check(Txt(P(d, "Dn")) == "0 NOTES", "notes empty: Dn", Txt(P(d, "Dn")));
	Check(N(P(nt, "R0"), "_has") == 0, "notes empty: no rows");
	Check(N(P(nt, "Hd"), "_has") == 0, "notes empty: no head");
	Check(Txt(P(nt, "Pg")) == "1 / 1", "notes empty: pager", Txt(P(nt, "Pg")));
	Check(Click(62) == 7, "notes empty: NEXT refused");
	Check(Click(44) == 0, "notes empty: a row does nothing");
	Check(Hit(Cx(P(nt, "R0")), Cy(P(nt, "R0"))) == -1, "notes empty: an empty row does not answer the cursor");
	Check(N(P(nt, "Sb"), "_on") == 0, "notes empty: no scroll bar");

	// 2714 notes: names with &, dots, case; the active quest owns some; tapes; one of 24,944 letters
	uint8_t *qa = MakeQuest("Ain't That a Kick in the Head"), *qb = MakeQuest("Back in the Saddle");
	*(uint8_t **)(g_pc + 0x6B8) = qa;
	std::vector<uint8_t *> notes;
	srand(57);
	const char *w1[] = { "alpha", "Bravo", "charlie", "Delta", "echo", "Foxtrot", "golf", "Hotel", "india", "Juliet" };
	std::string longWords;
	for (int i = 0; longWords.size() < 24944; i++)
		longWords += Repeat("word" + std::to_string(i) + " ", 7 + i % 50) + (i % 9 == 0 ? "\n\n" : "");
	longWords = longWords.substr(0, 24944);
	uint8_t *longNote = nullptr, *ampNote = nullptr, *dotNote = nullptr;
	for (int i = 0; i < 2714; i++)
	{
		std::string name = std::string(w1[rand() % 10]) + " " + w1[rand() % 10] + " " + std::to_string(i);
		int type = i % 7 == 0 ? 3 : (i % 11 == 0 ? 2 : (i % 13 == 0 ? 0 : 1));
		bool read = i > 40;
		uint8_t *q = i % 5 == 0 ? qa : (i % 5 == 1 ? qb : nullptr);
		std::string words = "Words of " + name + ".\nSecond line.";
		if (i == 100) { name = "Dead Money & You: a very long holotape name that will not fit in the row at all"; ampNote = nullptr; }
		if (i == 200) { name = "...The Harder They Fall"; }
		if (i == 300) { name = "Long letter"; type = 1; words = longWords; }
		uint8_t *n = MakeNote(name, type, read, q, words);
		if (i == 100) ampNote = n;
		if (i == 200) dotNote = n;
		if (i == 300) longNote = n;
		notes.push_back(n);
	}
	SetNotes(notes);	// notes[0] newest
	g_dt.nlast = nullptr;
	Show(0);
	Check(g_dt.nall.size() == 2714, "notes: all 2714 read");
	Check(Txt(P(d, "Dn")) == "2714 NOTES     40 NEW", "notes: Dn counts (41 new, the one shown is read now)", Txt(P(d, "Dn")));
	// the opening pick is the newest unread one (notes[0]); it is now read
	Check(g_dt.nsel == notes[0], "notes: opens on the newest unread note");
	Check(*(bool *)(notes[0] + 0x7D), "notes: shown note marked read (SetRead)");
	bool sorted = true;
	for (size_t i = 1; i < g_dt.nlist.size(); i++)
		if (CmpNoCase(SortKey(g_dt.nlist[i - 1].name), SortKey(g_dt.nlist[i].name)) > 0) sorted = false;
	Check(sorted, "notes: A-Z (case ignored, leading dots skipped)");
	Check(NtIndex(dotNote) >= 0 && SortKey(g_dt.nlist[NtIndex(dotNote)].name) == "The Harder They Fall", "notes: '...The Harder' sorts under T");
	Check(Txt(P(nt, "Pg")).find(" / 160") != std::string::npos, "notes: 160 pages of 17", Txt(P(nt, "Pg")));
	int unreadRows = 0;
	for (int i = 0; i < 17; i++) unreadRows += N(P(nt, ("R" + std::to_string(i)).c_str()), "_nw") == 1;
	// filters
	Check(Click(41) == 1, "notes: QUEST filter click");
	bool allQa = !g_dt.nlist.empty();
	for (auto &it : g_dt.nlist) if (!it.qs) allQa = false;
	Check(allQa && g_dt.nlist.size() == 543, "notes: QUEST = the active quest's notes (543)", std::to_string(g_dt.nlist.size()));
	Check(Click(42) == 1 && g_dt.nlist.size() == 40, "notes: NEW = 40 unread left", std::to_string(g_dt.nlist.size()));
	Click(43);
	bool tapes = true;
	for (auto &it : g_dt.nlist) if (it.type != 0 && it.type != 3) tapes = false;
	Check(tapes && !g_dt.nlist.empty(), "notes: TAPES only sound / voice notes");
	Check(Click(40) == 1 && g_dt.nlist.size() == 2714, "notes: ALL again");
	// pages
	Check(Click(61) == 7, "notes: PREV on page 1 refused");
	for (int i = 0; i < 159; i++) Click(62);
	Check(Txt(P(nt, "Pg")) == "160 / 160", "notes: NEXT to the last page", Txt(P(nt, "Pg")));
	Check(Click(62) == 7, "notes: NEXT on the last page refused");
	Check(N(P(nt, "R10"), "_has") == 1 && N(P(nt, "R11"), "_has") == 0, "notes: the last page has 2714 - 159*17 = 11 rows");
	Check(Hit(Cx(P(nt, "R11")), Cy(P(nt, "R11"))) == -1, "notes: an empty row on the last page does not answer");
	// a row: hit lights it, click shows the note
	int h = Hit(Cx(P(nt, "R3")), Cy(P(nt, "R3")));
	Check(h == 47 && N(P(nt, "R3"), "_hov") == 1, "notes: R3 under the cursor = 47, lit", std::to_string(h));
	Hit(Cx(P(nt, "R5")), Cy(P(nt, "R5")));
	Check(N(P(nt, "R3"), "_hov") == 0 && N(P(nt, "R5"), "_hov") == 1, "notes: the light moves with the cursor");
	Hit(-9999, -9999);
	Check(N(P(nt, "R5"), "_hov") == 0, "notes: off the page the light goes out (Tick.gek -9999)");
	Check(Click(47) == 1 && N(P(nt, "R3"), "_sel") == 1, "notes: a row click shows its note");
	Check(Click(47) == 0, "notes: the shown note clicked again: nothing");
	// the & note and the long name (Hd _tw is a formula of _kd in the look: here the NOTE value, 600)
	SetF(P(nt, "Hd"), "_tw", 600);
	g_dt.ntop = NtIndex(ampNote) / 17 * 17;
	NtRows(nt);
	Click(44 + NtIndex(ampNote) % 17);
	std::string nm = Txt(P(nt, "Hd/Nm"));
	Check(nm.find("Dead Money & You") == 0 && nm.size() >= 3 && nm.substr(nm.size() - 3) == "...", "notes: '&' name kept, long name cut with ...", nm);
	Check(Txt(P(nt, "Hd/Kd")) == "NOTE", "notes: kind NOTE", Txt(P(nt, "Hd/Kd")));
	// the 24,944-letter note in three parts
	g_dt.ntop = NtIndex(longNote) / 17 * 17;
	NtRows(nt);
	Click(44 + NtIndex(longNote) % 17);
	std::string a = Txt(P(nt, "Bw/Tx")), b = Txt(P(nt, "Bw/Ty")), c = Txt(P(nt, "Bw/Tz"));
	Check(a.size() <= 10000 && b.size() <= 10000 && c.size() <= 10000, "notes: 24,944 letters: each part at most 10,000",
		std::to_string(a.size()) + " " + std::to_string(b.size()) + " " + std::to_string(c.size()));
	Check(a + b + c == longWords, "notes: 24,944 letters: all of it, nothing lost or added");
	Check(a.back() == '\n' || a.back() == ' ', "notes: a part ends at a line break or a space");
	{
		std::string parts[3];
		std::string big = Repeat("x", 35000);
		NtSplit(big, parts);
		Check(parts[0].size() == 10000 && parts[2].size() == 10004 && parts[2].substr(10000) == "\n...", "notes: no break at all: hard cuts, '...' at the end");
		std::string para = Repeat("abc def ghi\n", 40000);
		NtSplit(para, parts);
		Check(parts[0].size() >= 7500 && parts[0].back() == '\n' && parts[2].substr(parts[2].size() - 4) == "\n...", "notes: 480,000 letters: cut at lines, ends with ...");
		NtSplit("", parts);
		Check(parts[0].empty() && parts[1].empty() && parts[2].empty(), "notes: no words: three empty parts");
	}
	// scrolling the sheet: Tz's place + height as the engine lays it out (a frame later); whole lines
	{
		void *bw = P(nt, "Bw"), *tz = P(nt, "Bw/Tz");
		float ln = GetF(bw, "_ln", 0), hgt = GetF(bw, "_h", 0);
		// Tz's y follows Bw _sy in the look (Tx y = 3.6 - _sy, Ty and Tz below it): the engine does it, here Lay
		St_SetF(tz, kTvHeight, 3000.0f, false);
		auto Lay = [&]() { St_SetF(tz, kTvY, 8000.0f - GetF(bw, "_sy", 0), false); };
		g_dt.nsy = 0;
		SetF(bw, "_sy", 0);
		Lay();
		float sx = GetV(bw, kTvX, 0) + 50, sy = GetV(bw, kTvY, 0) + 50;
		auto Frame = [&](float x, float y, int w, bool held = false) { int r = ::Frame(x, y, w, held); Lay(); return r; };
		int s = Frame(sx, sy, 1);
		float y1 = GetF(bw, "_sy", -1);
		Check(s == 4 && fabsf(y1 - 3 * ln) < 0.01f, "notes: the wheel over the sheet scrolls 3 lines", std::to_string(y1) + " ln " + std::to_string(ln));
		Check(N(P(nt, "Sb"), "_on") == 1, "notes: long text: scroll bar on");
		for (int i = 0; i < 1000; i++) Frame(sx, sy, 1);
		float y2 = GetF(bw, "_sy", -1), whole = 11000 + 8;
		float r = y2 / ln;
		Check(fabsf(r - roundf(r)) < 0.01f && y2 + hgt >= whole - 0.5f && y2 + hgt - ln < whole, "notes: scrolled to the end, whole lines",
			std::to_string(y2));
		Check(Frame(sx, sy, 1) == 0, "notes: at the end the wheel does nothing (no sound)");
		Frame(sx, sy, -1);
		Check(GetF(bw, "_sy", -1) < y2, "notes: wheel up scrolls back");
		// the bar dragged to the top
		ScriptSetF(g_ov, "_mp", 101);
		Check(Hit(-9999, -9999) == 99, "notes: while the bar is dragged it keeps the cursor (99)");
		Frame(sx, GetV(P(nt, "Sb"), kTvY, 0) - 100, 0, true);
		Check(GetF(bw, "_sy", -1) == 0, "notes: bar dragged up: the top");
		ScriptSetF(g_ov, "_mp", 0);
		Hit(-9999, -9999);
	}
	// the list wheel turns the page
	g_dt.ntop = 0; NtRows(nt);
	Check(Frame(300, 300, 1) == 4 && Txt(P(nt, "Pg")) == "2 / 160", "notes: wheel over the list: next page", Txt(P(nt, "Pg")));
	// a picture note and a tape
	{
		uint8_t *pic = nullptr, *tape = nullptr;
		for (auto &it : g_dt.nlist) { if (!pic && it.type == 2) pic = it.note; if (!tape && it.type == 3) tape = it.note; }
		NtShowNote(nt, pic, true);
		Check(Txt(P(nt, "Hd/Kd")) == "PICTURE" && N(nt, "_iw") > 0 && N(nt, "_iw") == N(nt, "_ih"), "notes: a picture note: PICTURE, square fallback");
		NtShowNote(nt, tape, true);
		Check(Txt(P(nt, "Hd/Kd")) == "HOLOTAPE" && Txt(P(nt, "Bw/Tx")).find("(end of tape)") != std::string::npos && N(nt, "_iw") == 0,
			"notes: a tape: HOLOTAPE, its words", Txt(P(nt, "Bw/Tx")).substr(0, 60));
		Check(N(P(nt, "Bp"), "_on") == 0, "notes: PLAY stays off");
		// 0.58 PLAY: the stock pick's calls, in its order (MapMenu::HandleSelection case 24)
		uint8_t *tape2 = nullptr, *snote = nullptr, *text = nullptr;
		for (auto &it : g_dt.nlist)
		{
			if (!tape2 && it.type == 3 && it.note != tape) tape2 = it.note;
			if (!snote && it.type == 0) snote = it.note;
			if (!text && it.type == 1) text = it.note;
		}
		Check(tape2 && snote && text, "deck: the test list has two tapes, a sound note, a text note");
		g_mm = Mem(0x200); g_au = Mem(0x40);
		*(uint8_t **)0x011DA368 = g_mm;
		auto Resp = [](uint8_t *n, int i) {
			uint8_t *qdi = *(uint8_t **)(*(uint8_t **)(n + 0x6C) + 0x2C);
			uint8_t *r = *(uint8_t **)((void **)(*(uint8_t **)(qdi + 0x14)))[0];
			return i ? *(uint8_t **)(r + 0x28) : r;
		};
		g_voice[Resp(tape, 0)] = "Sound\\Voice\\a.ogg"; g_voice[Resp(tape, 1)] = "Sound\\Voice\\b.ogg";
		g_ev.clear();
		NtShowNote(nt, tape, true);
		Check(N(P(nt, "Bp"), "_on") == 0 && g_ev.empty(), "deck: a voice note without a speaker: no PLAY (the stock plays nothing)", Evs());
		Check(Hit(Cx(P(nt, "Bp")), Cy(P(nt, "Bp"))) != 63, "deck: the hidden PLAY does not answer the cursor");
		g_speaker[tape] = Mem(0x40); g_speaker[tape2] = Mem(0x40);
		NtShowNote(nt, tape, true);
		Check(N(P(nt, "Bp"), "_on") == 1 && N(P(nt, "Bp"), "_ply") == 0, "deck: a voice note with topic + speaker: PLAY shown");
		Check(Hit(Cx(P(nt, "Bp")), Cy(P(nt, "Bp"))) == 63, "deck: PLAY = 63");
		*(bool *)(tape + 0x7D) = false;
		g_ev.clear();
		Check(Click(63) == 0, "deck: PLAY leaves the sound to the stock start");
		std::string want = "notify,base,conv,sub:" + std::string(*(const char **)(Resp(tape, 0) + 0x18)).substr(0, 8) + ",begin,bypath:Sound\\Voice\\a.ogg/261,vol0.9,add,end,"
			"sub:(end of ,begin,bypath:Sound\\Voice\\b.ogg/261,vol0.9,add,end,delconv,delnpc,UIPipBoyHolotapeStart/289,play,enable,enter,";
		Check(Evs() == want, "deck: PLAY = the stock pick: per line subtitle, begin script, voice, end script; then start sound, ducking", Evs());
		Check(g_alive == 0, "deck: the Character and the Conversation are deleted", std::to_string(g_alive));
		Check(*(bool *)(tape + 0x7D) && *(uint8_t **)(g_mm + 0x90) == tape && *(bool *)(g_mm + 0xBC), "deck: marked played, MapMenu's note, queued");
		Check(N(P(nt, "Bp"), "_ply") == 1 && Txt(P(nt, "Bp/L")) == "STOP", "deck: playing: STOP", Txt(P(nt, "Bp/L")));
		float rz0 = N(P(nt, "Bp"), "_rz");
		g_clock += 0.1; Frame(0, 0, 0); g_clock += 0.1; Frame(0, 0, 0);
		Check(N(P(nt, "Bp"), "_rz") != rz0, "deck: the reels turn while it plays");
		g_ev.clear();
		Click(63);
		Check(Evs() == "refresh," && *(uint8_t **)(g_mm + 0x90) == nullptr, "deck: STOP = RefreshMapData (the stock stop)", Evs());
		Check(N(P(nt, "Bp"), "_ply") == 0 && Txt(P(nt, "Bp/L")) == "PLAY", "deck: stopped: PLAY again");
		g_ev.clear();
		NtStop("again");
		Check(g_ev.empty(), "deck: STOP with nothing playing does nothing (no click)", Evs());
		// another tape while one plays: the stock stop first
		Click(63);
		g_ev.clear();
		NtShowNote(nt, tape2, true);
		Check(N(P(nt, "Bp"), "_ply") == 0, "deck: another note shown: its own PLAY (the first still plays)");
		Click(63);
		Check(g_ev.size() > 1 && g_ev[0] == "refresh" && *(uint8_t **)(g_mm + 0x90) == tape2, "deck: a second tape stops the first", Evs());
		// the tape ends by itself (or the stock Pip-Boy stops it): the deck follows on the next frame
		Quiet(g_mm);
		Frame(0, 0, 0);
		Check(N(P(nt, "Bp"), "_ply") == 0 && Txt(P(nt, "Bp/L")) == "PLAY", "deck: ended by itself: PLAY");
		// a load: the engine's own silent stop + the ducking ended
		Click(63);
		g_ev.clear();
		NtTapeLoadStop("load");
		Check(Evs() == "stopsounds,deactdlg,deactaudio," && !*(bool *)(g_mm + 0xBC), "deck: a load stops it, radio back", Evs());
		g_ev.clear();
		NtTapeLoadStop("load");
		Check(g_ev.empty(), "deck: a load with nothing playing does nothing", Evs());
		// a sound note: its sound by form id
		NtShowNote(nt, snote, true);
		Check(N(P(nt, "Bp"), "_on") == 0, "deck: a sound note without a sound: no PLAY");
		uint8_t *snd = Mem(0x20);
		*(uint32_t *)(snd + 0x0C) = 0x1234;
		g_sound[snote] = snd;
		NtShowNote(nt, snote, true);
		Check(N(P(nt, "Bp"), "_on") == 1, "deck: a sound note with a sound: PLAY");
		g_ev.clear();
		Click(63);
		Check(Evs() == "byid:4660/257,add,UIPipBoyHolotapeStart/289,play,enable,enter,", "deck: a sound note = the stock's", Evs());
		Click(63);
		// a text note: no deck
		NtShowNote(nt, text, true);
		Check(N(P(nt, "Bp"), "_on") == 0, "deck: a text note: no PLAY");
		*(uint8_t **)0x011DA368 = nullptr;
	}
	// the quest line: the active quest when it owns the note
	NtShowNote(nt, notes[5], true);
	Check(Txt(P(nt, "Hd/Qs")) == "AIN'T THAT A KICK IN THE HEAD", "notes: owner quest in capitals", Txt(P(nt, "Hd/Qs")));
	// reopening: no unread left -> the last picked
	for (auto n : notes) *(bool *)(n + 0x7D) = true;
	g_dt.nlast = notes[777];
	Show(0);
	Check(g_dt.nsel == notes[777], "notes: reopened with nothing new: the note picked last");
	// a filter that hides the pick goes back to ALL
	g_dt.nfilt = 3; *(bool *)(notes[1] + 0x7D) = false;
	Show(0);
	Check(g_dt.nfilt == 0 && g_dt.nsel == notes[1], "notes: the new pick not in the filter: ALL");

	// ======================================================== CHALLENGES
	ScriptSetF(d, "_sub", 1);
	Tile *cg = view[1];
	Show(1);
	Check(Txt(P(d, "Dn")) == "0 OF 0 DONE" && N(P(cg, "A0"), "_has") == 0, "challenges empty", Txt(P(d, "Dn")));
	Check(Click(65) == 7, "challenges empty: NEXT refused");
	g_files.insert("Data\\Textures\\Interface\\Icons\\PipboyImages\\Perks\\perk_grim_reaper.dds");
	g_files.insert("Data\\Textures\\Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds");
	g_files.insert("Data\\Textures\\Interface\\Icons\\Challenge\\mine.dds");
	MakeChal("Locked one", 0, 5, 10, 1, 0);							// locked, not unlocked: out
	MakeChal("Hidden zero", 4, 0, 10, 0, 0);							// nothing done, not show-zero: out
	MakeChal("Shown zero", 4, 0, 10, 4, 0);								// show-zero: in, NEW
	MakeChal("Never seven", 7, 5, 10, 0, 0);							// type 7: out
	MakeChal("Kill 25000 things **", 0, 18400, 25000, 0, 0);			// 0.736
	MakeChal("A Trusty Kill", 1, 9, 10, 0, 0);							// 0.9
	MakeChal("B Trusty Kill", 2, 9, 10, 0, 0);							// 0.9, A-Z after A
	MakeChal("Done one ***", 3, 10, 10, 0, 2);							// done
	MakeChal("Own picture", 4, 3, 10, 0, 0, "Interface\\Icons\\Challenge\\mine.dds");
	MakeChal("Missing own picture", 5, 1, 10, 0, 0, "Interface\\Icons\\Challenge\\gone.dds");
	MakeChal("Damage one", 8, 2, 10, 0, 0);
	for (int i = 0; i < 30; i++) MakeChal("Filler " + std::to_string(100 + i), 11, i, 100, 0, 0);
	Show(1);
	Check(g_dt.clist.size() == 37, "challenges: the stock list rules (37 of 41: Filler 100 has 0 done)", std::to_string(g_dt.clist.size()));
	Check(Txt(P(d, "Dn")) == "1 OF 37 DONE", "challenges: Dn", Txt(P(d, "Dn")));
	{
		std::vector<CgItem> l = CgShownList();
		Check(l[0].name == "A Trusty Kill" && l[1].name == "B Trusty Kill" && l[2].name == "Kill 25000 things", "challenges: NEAREST FIRST, ties A-Z",
			l[0].name + " | " + l[1].name + " | " + l[2].name);
		Check(l.back().name == "Done one" && l.back().stars == 3, "challenges: done last, stars stripped", l.back().name);
		Check(l[2].stars == 2, "challenges: '**' = 2 stars");
	}
	Check(Txt(P(cg, "A0/N")) == "A Trusty Kill", "challenges: card A0 name", Txt(P(cg, "A0/N")));
	Check(Txt(P(cg, "C0/V")) == "18,400 / 25,000", "challenges: value with commas", Txt(P(cg, "C0/V")));
	Check(Fl(P(cg, "A0/I")) == "Interface\\Icons\\PipboyImages\\Perks\\perk_grim_reaper.dds" && fabsf(GetV(P(cg, "A0/I"), kTvWidth, 0) - 116.77f) < 0.01f,
		"challenges: KILL = perk_grim_reaper in its box", Fl(P(cg, "A0/I")));
	Check(N(P(cg, "C0"), "_st") == 2, "challenges: card stars");
	int descReads = g_descReads;
	CgFill(cg);
	Check(g_descReads == descReads, "challenges: descriptions read once (cached)");
	// A-Z
	Check(Click(44) == 1, "challenges: NEAREST off");
	Check(CgShownList()[0].name == "A Trusty Kill" && CgShownList()[2].name == "Damage one", "challenges: A-Z", CgShownList()[2].name);
	Click(44);
	// filters: KILL / DAMAGE / OTHER, hide done
	Click(41);
	Check(N(cg, "_n") == 3, "challenges: KILL filter = 3");
	Click(42);
	Check(N(cg, "_n") == 2, "challenges: DAMAGE filter = 2 (types 3, 8)");
	Click(43);
	Check(N(cg, "_n") == 32, "challenges: OTHER filter = 32", std::to_string(N(cg, "_n")));
	Click(40); Click(45);
	Check(N(cg, "_n") == 36, "challenges: HIDE DONE = 36");
	Click(45);
	// pictures of the others
	{
		std::vector<CgItem> l = CgShownList();
		void *op = nullptr;
		for (int i = 0; i < 18 && !op; i++)
			if (Txt(P(cg, (std::string(1, "ABC"[i % 3]) + std::to_string(i / 3) + "/N").c_str())) == "Own picture")
				op = P(cg, (std::string(1, "ABC"[i % 3]) + std::to_string(i / 3)).c_str());
		Check(op && Fl(Kid(op, "I")) == "Interface\\Icons\\Challenge\\mine.dds", "challenges: the game's own picture first");
		// page 2 holds the rest; the missing own picture falls to the stock (chemist, not there) -> ours
		bool sawMissing = false, sawPlace = false;
		for (int pg = 0; pg < 3; pg++)
		{
			for (int i = 0; i < 18; i++)
			{
				std::string cn = std::string(1, "ABC"[i % 3]) + std::to_string(i / 3);
				if (Txt(P(cg, (cn + "/N").c_str())) == "Missing own picture")
					sawMissing = Fl(P(cg, (cn + "/I").c_str())) == "FORESKIN\\Addons\\OVUM\\ch_use.dds";
				if (Txt(P(cg, (cn + "/N").c_str())) == "Shown zero")
					sawPlace = Fl(P(cg, (cn + "/I").c_str())) == "Interface\\Icons\\PipboyImages\\Perks\\perk_explorer.dds" &&
						N(P(cg, cn.c_str()), "_nw") == 1;
			}
			Frame(0, 0, 1);
		}
		Check(sawMissing, "challenges: own picture and stock missing: ours (ch_use)");
		Check(sawPlace, "challenges: PLACE = perk_explorer, nothing done = NEW");
	}
	g_dt.ctop = 0; CgFill(cg);
	Check(Txt(P(cg, "Pg")) == "1 / 3", "challenges: 37 = 3 pages of 18", Txt(P(cg, "Pg")));
	Check(Frame(0, 0, 1) == 4 && Txt(P(cg, "Pg")) == "2 / 3", "challenges: wheel = next page");
	Check(Click(64) == 1 && Click(64) == 7, "challenges: PREV to 1, then refused");
	h = Hit(Cx(P(cg, "B1")), Cy(P(cg, "B1")));
	Check(h == 50, "challenges: card B1 = 50 (reading order)", std::to_string(h));

	// ======================================================== RADIO
	ScriptSetF(d, "_sub", 2);
	Tile *rd = view[2];
	*(uint8_t **)(g_pc + 0x40) = Mem(0x100);		// a cell
	uint8_t *state = Mem(0x20);
	*(uint8_t **)0x011DD42C = state;
	*(bool *)0x011DD434 = false;
	Show(2);
	Check(Txt(P(d, "Dn")) == "0 STATIONS" && N(P(rd, "Bt"), "_on") == 0, "radio empty", Txt(P(d, "Dn")));
	Check(Hit(Cx(P(rd, "Bt")), Cy(P(rd, "Bt"))) == -1, "radio empty: the button does not answer");
	uint8_t *nvr = MakeStation("Radio New Vegas"), *mojave = MakeStation("Mojave Music Radio"), *bs = MakeStation("Black Mountain Radio");
	uint8_t *off = MakeStation("Disabled Radio", true), *quest = MakeStation("Some quest beacon", false, true);
	uint8_t *far = MakeStation("Ranger Station Charlie");
	Push((uint8_t *)0x011DD59C, nvr); Push((uint8_t *)0x011DD59C, far); Push((uint8_t *)0x011DD59C, off);
	g_inRange = { mojave, nvr, bs, quest };
	Show(2);
	Check(g_dt.rlist.size() == 4, "radio: discovered + in range, disabled and non-Pip-Boy out", std::to_string(g_dt.rlist.size()));
	Check(g_dt.rlist[0].name == "Black Mountain Radio" && g_dt.rlist[3].name == "Ranger Station Charlie", "radio: A-Z");
	Check(g_dt.rlist[3].gone && !g_dt.rlist[0].gone, "radio: out of range marked");
	Check(Txt(P(rd, "R3/S")) == "OUT OF RANGE", "radio: OUT OF RANGE row", Txt(P(rd, "R3/S")));
	Check(g_dt.rsel == bs, "radio: opening pick = the first in range");
	Check(Txt(P(rd, "Bt/L")) == "TUNE IN" && N(P(rd, "Bt"), "_on") == 1, "radio: TUNE IN");
	g_radioCalls.clear();
	Check(Click(52) == 1 && *(uint8_t **)state == bs, "radio: TUNE IN plays it");
	Check(g_radioCalls.size() == 2 && g_radioCalls[0] == "on" && g_radioCalls[1] == "tune Black Mountain Radio", "radio: on + tune (it was off)");
	Check(Txt(P(rd, "Bt/L")) == "TURN OFF" && Txt(P(rd, "R0/S")) == "ON AIR", "radio: TURN OFF, ON AIR");
	g_radioCalls.clear();
	Click(42);		// Radio New Vegas
	Check(*(uint8_t **)state == nvr && g_radioCalls.size() == 3 && g_radioCalls[0] == "off", "radio: another station: off, on, tune");
	g_radioCalls.clear();
	Click(52);
	Check(!*(bool *)0x011DD434 && g_radioCalls.size() == 1 && g_radioCalls[0] == "off", "radio: TURN OFF");
	g_radioCalls.clear();
	Click(43);
	Check(g_dt.rsel == far && g_radioCalls.empty() && N(P(rd, "Bt"), "_on") == 0, "radio: out of range: picked only, no button");
	Click(41);
	g_clock += 1;
	Frame(0, 0, 0);
	g_clock += 0.1;
	Frame(0, 0, 0);
	Check(GetF(P(rd, "Wv"), "_wa", 0) > 0 && N(rd, "_nx") > 0, "radio: the scope rolls, the needle has a place");
	*(uint8_t *)(state + 0x14) = 84;
	g_clock += 1;
	Frame(0, 0, 0);
	Check(Txt(P(rd, "Sg/V")) == "84 %", "radio: signal text", Txt(P(rd, "Sg/V")));
	Check(N(P(rd, "Dm0"), "_lb") == 1 && fabsf(N(P(rd, "Dm0"), "_fx") - 0.2f) < 0.001f, "radio: scale marks (4 stations: labels, 1/5)");

	// ======================================================== RECORDS
	ScriptSetF(g_ov, "_tab", 5);
	ScriptSetF(o, "_on", 1); ScriptSetF(o, "_sub", 3);
	Tile *rc = view[3];
	uint8_t *setsPool = Mem(43 * 16);
	for (int i = 0; i < 43; i++)
	{
		uint8_t *e = Mem(8), *set = setsPool + i * 16;
		std::string *k = new std::string("Stat " + std::to_string(i));
		g_keep.push_back(k);
		*(const char **)(set + 4) = k->c_str();
		*(uint8_t **)e = set;
		((uint8_t **)0x011C6D50)[i] = e;
	}
	const uint32_t al[5] = { 0x011D41B0, 0x011D3204, 0x011D457C, 0x011D4FFC, 0x011D31D4 };
	const char *aln[5] = { "Good", "Neutral", "Evil", "Very Good", "Very Evil" };
	for (int i = 0; i < 5; i++) *(const char **)(al[i] + 4) = aln[i];
	void **vt = (void **)Mem(16);
	vt[3] = (void *)St_GetAV;
	*(void ***)(g_pc + 0xA4) = vt;
	g_karma = 500;		// the actor value the plugin no longer reads: the script's number below counts
	ScriptSetF(rc, "_karma", -1000);	// DtShow.gek: PlayerRef.GetAV Karma
	ScriptSetF(rc, "_xjg", 1);
	for (int i = 0; i < 9; i++) { ScriptSetF(rc, ("_xv" + std::to_string(i)).c_str(), 0); ScriptSetF(rc, ("_xl" + std::to_string(i)).c_str(), 0); }
	ScriptSetF(rc, "_xv1", 12); ScriptSetF(rc, "_xv7", 3); ScriptSetF(rc, "_xl0", 1); ScriptSetF(rc, "_xl6", 1); ScriptSetF(rc, "_xl8", 1); ScriptSetF(rc, "_xl2", 1);
	Show(3);
	Check(Txt(P(rc, "R5/K")) == "Stat 5" && Txt(P(rc, "R5/V")) == "6,170", "records: a misc stat row", Txt(P(rc, "R5/V")));
	Check(N(P(rc, "R0"), "_z") == 1, "records: a zero row is dimmed");
	Check(Txt(P(rc, "Ks")) == "VERY EVIL" && Txt(P(rc, "Kv")) == "-1,000" && N(P(rc, "Kn"), "_fx") == 0, "records: karma band, value, needle",
		Txt(P(rc, "Ks")) + " " + Txt(P(rc, "Kv")));
	Check(Txt(P(rc, "X0/K")) == "Attacks Parried" && Txt(P(rc, "X1/K")) == "Bobbleheads Found" && Txt(P(rc, "X2/K")) == "Blue Books Found",
		"records: mod counters above 0 first, then A-Z", Txt(P(rc, "X0/K")) + " | " + Txt(P(rc, "X1/K")) + " | " + Txt(P(rc, "X2/K")));
	Check(N(P(rc, "Xt"), "_n") == 5 && N(P(rc, "X4"), "_has") == 1, "records: five at most");
	ScriptSetF(rc, "_xjg", 0);
	Show(3);
	Check(N(P(rc, "Xt"), "_has") == 0 && N(P(rc, "X0"), "_has") == 0, "records: without JohnnyGuitar no mod counters");

	// ======================================================== REPUTATION
	ScriptSetF(o, "_sub", 4);
	Tile *rp = view[4];
	Show(4);
	Check(Txt(P(rp, "Rz")) == "NOBODY KNOWS YOU YET" && N(P(rp, "A0"), "_has") == 0 && N(P(rp, "Rs"), "_on") == 0, "reputation empty");
	MakeRep("Unknown", 0, 0);
	MakeRep("NCR", 50, 10, "Interface\\Icons\\PipboyImages\\Rep\\ncr.dds");
	MakeRep("caesar's Legion", 0, 80);
	for (int i = 0; i < 14; i++) MakeRep("Town " + std::to_string(10 + i), 5, 0);
	Show(4);
	Check(g_dt.plist.size() == 16 && g_dt.plist[0].name == "caesar's Legion" && g_dt.plist[1].name == "NCR", "reputation: known only, A-Z (case ignored)");
	Check(N(P(rp, "A0"), "_bad") == 1 && N(P(rp, "B0"), "_good") == 1, "reputation: good / bad by rank");
	Check(Fl(P(rp, "B0/I")) == "FORESKIN\\Addons\\OVUM\\sec_people.dds", "reputation: missing picture: ours");
	Check(N(P(rp, "Rs"), "_on") == 1 && Txt(P(rp, "Rz")) == " ", "reputation: 8 rows of cards: scroll bar");
	Check(Frame(Cx(P(rp, "A0")), Cy(P(rp, "A0")), 1) == 4 && g_dt.ptop == 1, "reputation: wheel = one row");
	for (int i = 0; i < 5; i++) Frame(0, 0, 1);
	Check(g_dt.ptop == 2, "reputation: stops at the last row (8 - 6)");
	ScriptSetF(g_ov, "_mp", 101);
	Frame(0, -500, 0, true);
	Check(g_dt.ptop == 0, "reputation: bar dragged up: the top");
	ScriptSetF(g_ov, "_mp", 0);
	h = Hit(Cx(P(rp, "B2")), Cy(P(rp, "B2")));
	Check(h == 45, "reputation: card B2 = 45", std::to_string(h));
	// OVERALL's other sub-tabs: no DATA view, nothing answers
	ScriptSetF(o, "_sub", 1);
	Check(Hit(Cx(P(rp, "B2")), Cy(P(rp, "B2"))) == -1 && N(P(rp, "B2"), "_hov") == 0, "overall COMBAT: the hidden view does not answer, its light is out");
	// a view shown again: the old light goes out
	ScriptSetF(o, "_sub", 4);
	Hit(Cx(P(rp, "A1")), Cy(P(rp, "A1")));
	Show(4);
	Check(N(P(rp, "A1"), "_hov") == 0, "reputation: shown again: the light was put out");

	TestBench(p, dir, getenv("BENCH_DUMP"));
	TestIcons(p, dir);

	printf("%s - %d checks, %d failed\n", g_fail ? "FAILED" : "all passed", g_ok + g_fail, g_fail);
	if (argc > 2) for (auto &l : g_logLines) printf("  log: %s\n", l.c_str());
	return g_fail ? 1 : 0;
}
