// OVUM.dll - the small helper plugin of the O.V.U.M. add-on (EFT-style Pip-Boy overlay for F.O.R.E.S.K.I.N.).
// Ships in the add-on (NVSE\plugins\OVUM.dll), separate from FORESKIN.dll so it needs no merge with the editor DLL.
// It has no commands: xNVSE events that the scripts dispatch (DispatchEventAlt, like FORESKIN:BuyPerk), with
// their input and output in HUD traits.
//
//   OVUM:Track    the TASKS TRACK button. In: HUDMainMenu/HSF_Root/OVUM traits _qfh / _qfl (the quest's form id,
//                 high / low 16 bits - a float trait cannot hold 32 bits; both 0 = clear). Calls the engine's own
//                 PlayerCharacter::SetActiveQuest 0x009529D0 (thiscall, one argument: the quest or nullptr) - the
//                 call the Pip-Boy makes, and JIP's QueueQuestMsgHook (jip_fn_ui.h). Out: OVUM/_qok 1 set,
//                 2 cleared, -1 not a quest.
//   OVUM:Map      the MAP page (OVUM/P/Map, built by MpBuild.gek). Reads the player's map world (the root map world
//                 as JIP GetRootMapWorld: up the parent chain while "use map data of parent" is set), its world map
//                 texture, the map markers in its persistent cells and the quest targets, and writes them straight
//                 into the page's tiles (Map/Mw/Mk<i>, Qt<i>, Pc: _fx _fy = 0..1 of the map texture, _has, the
//                 marker's icon as filename). Map trait _mode 2 = only the player and the quest targets (the
//                 refresh while open).
//   OVUM:MapHit   the marker under the cursor: Map traits _hx _hy (0..1 of the texture) and _hr (radius, same unit).
//                 Out: _hi (index, -1 none, -2 the player's own marker), _hn name, _hk kind, _htr 1 = can fast travel;
//                 Mw/Hr placed on it.
//   OVUM:Travel   fast travel to map marker Map/_ti (index of the last OVUM:Map). The Pip-Boy map's own way: the game's
//                 checks (IsFastTravelAllowed - combat, weight, no fast travel here - with its own message), then a
//                 FastTravelRequest that the main loop carries out (time passes, companions follow). Out: Map/_tok
//                 1 on its way, 0 the game said no, -1 no such marker, -2 not discovered.
//   OVUM:Mark     the player's own map marker (the one the Pip-Boy map places): Map/_mkop 1 = put it at _mkx _mky
//                 (0..1 of the texture, in the map's root world), 2 = take it away. Out: _mok 1 placed (_mfx _mfy
//                 where), 2 removed, 0 failed.
//   OVUM:PvAim    the player preview (OVERALL, a JIP extra camera rendered into a tile by ProjectExtraCamera): every
//                 NiCamera named OvPv<k> that JIP's AttachExtraCamera hung under the player's third-person root is put
//                 in front of the player looking back at them - OVUM traits _pvd distance, _pvh height, _pvx sideways.
//                 <k> 0..3 = which local axis is the lens / up (probe: four at once, the screenshot picks), A = the
//                 one in use. Writes the camera's local AND world transform from the player's own position and
//                 heading (the third-person root may not be updated in first person). Out: _pvok = cameras aimed,
//                 _pv3 1 = third person. _pvfp 1 and first person: the third-person body is shown and the first-person
//                 arms hidden until OVUM:PvPost (dispatched right after ProjectExtraCamera) puts both back. Traits on
//                 the OVERALL page HSF_Root/OVUM/P/O (0.12, OvBuild.gek), else HSF_Root/OVPV (the preview probe), else OVUM.
//
//   OVUM:PvShot   0.13: PvAim + a render of ONLY the player into the OVERALL picture + PvPost (see PvShotEvent).
//                 0.14: framed by the head bone (head top / feet at set heights), any aspect, studio light.
//                 0.17: _pvcl 1 = a copy of the player is drawn (PvClone, 0.18 made by us), _pvbk 1 = the room
//                 picture is drawn first.
//   OVUM:PvFree   0.17: frees the copy of the player (OVERALL hidden / O.V.U.M. closed / before a new copy).
//   OVUM:Special  0.38: the player's active effects on S.P.E.C.I.A.L., by source, into OVUM/P/S/Sv/Q0..Q6 (see
//                 SpecialEvent); SkFill.gek adds the base and the total and makes the parts add up.
//   OVUM:BigGuns  0.45: is the Big Guns skill on (JIP bEnableBigGunsSkill) and its governing S.P.E.C.I.A.L., into
//                 OVUM/P/S/Kv traits _bg (1 on) and _bgv (5 STR .. 11 LCK, 0 unknown) - see BigGunsEvent.
//   OVUM:TaskMap  0.54: the TASKS page's quest mini map for the picked quest (see TaskMapEvent); OVUM:Map also counts
//                 the map's markers for the MAP header (Map _ka with a name, _kf found, _kv can travel).
//   OVUM:Data     0.57: the DATA page (NOTES / CHALLENGES / RADIO) and OVERALL's RECORDS / REPUTATION - datapages.h.
//   OVUM:SkillFx  0.46: the player's active effects on the 14 skills, by source, into OVUM/P/S/Kv/K0..K13 (see
//                 SkillFxEvent) - the skill cards' breakdown, as OVUM:Special for S.P.E.C.I.A.L.
//   OVUM:Bench    0.59: GEAR's bench windows - REPAIR (G/Rpr), WEAPON MODS (G/Mdf) and DROP...'s one-pile drop (G/Qty
//                 _op 6) - bench.h; the scripts BnOpen / BnRpr / BnMod / BnAmt / BnDrop.gek.
//
//   0.30 LOCAL MAP: OVUM:Map with Map trait _lm 1 draws the Pip-Boy's LOCAL map instead (see LocalEvent): the game's
//                 own per-cell local map pictures of the 5 x 5 cells (or interior sections) around the player in
//                 Mw/Lt0..Lt24, fog of war baked into them, doors + map markers + targets + the player placed in
//                 0..1 of that 5 x 5 frame (so the page's zoom / drag / pick work unchanged). Out: Map _lnew 1 = a
//                 new frame (the player went to another cell), _lok = pictures shown. OVUM:Mark places the
//                 player's own marker on it too (outside only).
//
// Map position: JIP's GetWorldMapPosMults (jip_fn_minimap.h InitDimensions / InitPosMods / GetWorldMapPosMults),
// written out in C: the position in the marker's own world is scaled / moved into the root world (TESWorldSpace
// +0x90 scale, +0x94 / +0x98 offset, +0xA0..+0xAC bounds), then x = 0.1015625 + 0.796875 * (x - west) / width,
// y the same from the north edge (cells NW +0x88, SE +0x8C, 4096 units each). FNV 1.4.0.525 only.
#include <windows.h>
#include <d3d9.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>
#include <algorithm>
#include <initializer_list>
#include <cctype>

#include "../src/nvse_min.h"

#define OVUM_DLL_VERSION "0.62"

static FILE *g_log = nullptr;
static void Log(const char *fmt, ...)
{
	if (!g_log) return;
	SYSTEMTIME t;
	GetLocalTime(&t);
	fprintf(g_log, "[%02d:%02d:%02d.%03d] ", t.wHour, t.wMinute, t.wSecond, t.wMilliseconds);
	va_list a;
	va_start(a, fmt);
	vfprintf(g_log, fmt, a);
	va_end(a);
	fputc('\n', g_log);
	fflush(g_log);
}

// ---------------------------------------------------------------- tiles (the same engine calls as FORESKIN.dll)
//   0x00A00940 Tile_AddUserTrait(name, -1) cdecl -> trait id;  0x00A01350 Tile::Set(id, str, bool) thiscall;
//   0x00A012D0 Tile::Set(id, float, bool) thiscall;  0x00A00E90 Tile::FindTraitValue(id) (Value +8 = float);
//   0x00A03DA0 Tile::GetChildByName(name) thiscall, depth-first;  0x011D96C0 HUDMainMenu *, Menu +4 = its tile.
typedef int (__cdecl *AddTraitFn)(const char *, int);
typedef void (__thiscall *SetStrFn)(void *, int, const char *, bool);
typedef void (__thiscall *SetFltFn)(void *, int, float, bool);
typedef void *(__thiscall *FindValFn)(void *, int);
typedef void *(__thiscall *ChildFn)(void *, const char *);
static const int kFilename = 0xFCC;

static int TraitId(const char *n) { return ((AddTraitFn)0x00A00940)(n, -1); }
static void *Child(void *t, const char *n) { return t ? ((ChildFn)0x00A03DA0)(t, n) : nullptr; }
#include "tkpick.h"	// Kid (direct children by name), TkFollowDraw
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
static void SetS(void *t, const char *n, const char *s)
{
	if (!t) return;
	int id = TraitId(n);
	if (id >= 10000) ((SetStrFn)0x00A01350)(t, id, s ? s : "", false);
}
static void SetFile(void *t, const char *s) { if (t) ((SetStrFn)0x00A01350)(t, kFilename, s ? s : "", false); }

static void *OvumTile()
{
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	if (!hud) return nullptr;
	void *root = Child(*(void **)(hud + 4), "HSF_Root");
	void *o = Kid(root, "OVUM");	// 0.55: a direct child of HSF_Root (the deep search only if it is not)
	return o ? o : Child(root, "OVUM");
}
// 0.55: a page of the panel (OVUM/P/<name>), direct children only. GetChildByName (Child) searches the whole tree, and
// the TASKS page's own name K is also the name of text tiles in GEAR, HEALTH and OVERALL: once those were filled,
// Child(P, "K") found one of them and OVUM:TaskMap ended silently (Bald 12-29 20:21, a stale map under another quest).
static void *Page(const char *n) { return Kid(Kid(OvumTile(), "P"), n); }
// 0.55: the player's arrow (Pc, Ty: image A with rotateangle = a copy of _rz). rotateangle (trait 0xFFA, radians,
// + = counter-clockwise on screen) turns the image's shapes about rotateaxisx / y (0xFFB / 0xFFC, the tile's own units);
// the clip window's scissor stays apart (the clips path, 0xFAE). The heading: rotation z (+0x2C, radians clockwise from
// north); in a building plus the cell's north rotation (TESObjectCELL::GetNorthRotation 0x00555AD0, 0 outside) - the
// game's own local map turns its arrow by -heading - north the same way. Never exactly 0 (the look's default is 0.0001).
static float ArrowRz(float clockwise)
{
	float r = -clockwise;
	while (r > 3.14159265f) r -= 6.2831853f;
	while (r < -3.14159265f) r += 6.2831853f;
	if (fabsf(r) < 0.0001f) r = 0.0001f;
	return r;
}
static float Facing(uint8_t *pc)
{
	float rz = *(float *)(pc + 0x2C);
	uint8_t *cell = *(uint8_t **)(pc + 0x40);
	if (cell && !*(uint8_t **)(cell + 0xC0))
		rz += ((float (__thiscall *)(void *))0x00555AD0)(cell);
	return rz;
}

// ---------------------------------------------------------------- game data (offsets: JIP LN NVSE headers)
static uint8_t *Player() { return *(uint8_t **)0x011DEA3C; }
static const char *StrOf(const uint8_t *s)	// BSString: char *data +0, UInt16 length +4
{
	const char *d = *(const char *const *)s;
	return (d && *(const uint16_t *)(s + 4)) ? d : "";
}
static void *ExtraOf(uint8_t *ref, uint32_t type)	// BaseExtraList::GetByType 0x00410220, the list at ref +0x44
{
	return ((void *(__thiscall *)(void *, uint32_t))0x00410220)(ref + 0x44, type);
}
static uint8_t *CellWorld(uint8_t *cell) { return cell ? *(uint8_t **)(cell + 0xC0) : nullptr; }
static uint8_t *RefWorld(uint8_t *ref)	// TESObjectREFR::GetParentWorld: parentCell +0x40, else ExtraPersistentCell (0x0C)
{
	if (!ref) return nullptr;
	uint8_t *cell = *(uint8_t **)(ref + 0x40);
	if (!cell)
	{
		uint8_t *x = (uint8_t *)ExtraOf(ref, 0x0C);
		if (x) cell = *(uint8_t **)(x + 0x0C);
	}
	return CellWorld(cell);
}
typedef int(__thiscall *AvIntFn)(void *, int);
static uint8_t *RootMapWorld(uint8_t *w)	// parent +0x70, parent flags +0x4E bit 4 = use the parent's map data
{
	while (w)
	{
		uint8_t *p = *(uint8_t **)(w + 0x70);
		if (!p || !(*(uint16_t *)(w + 0x4E) & 4)) break;
		w = p;
	}
	return w;
}

struct Dims { float west, north, mulX, mulY; };
static bool RootDims(uint8_t *root, Dims &d)
{
	// 0.48: a world without map data (+0x80 the picture's usable size) or without a picture (+0x28 the file) has no map
	if (!*(int32_t *)(root + 0x80) || strlen(StrOf(root + 0x28)) < 5) return false;
	int nwx = *(int16_t *)(root + 0x88), nwy = *(int16_t *)(root + 0x8A);
	int sex = *(int16_t *)(root + 0x8C), sey = *(int16_t *)(root + 0x8E);
	float w = (float)((sex + 1 - nwx) * 4096), h = (float)((sey - nwy - 1) * 4096);
	if (w == 0 || h == 0) return false;
	d.west = nwx * 4096.0f;
	d.north = (nwy + 1) * 4096.0f;
	d.mulX = 0.796875f / w;
	d.mulY = 0.796875f / h;
	return true;
}
static void MapFrac(uint8_t *w, const Dims &d, float x, float y, float &fx, float &fy)
{
	float s = *(float *)(w + 0x90), ox = *(float *)(w + 0x94), oy = *(float *)(w + 0x98);
	if (s != 1.0f)
	{
		float k = 0.5f - s * 0.5f;
		ox += (*(float *)(w + 0xA0) + *(float *)(w + 0xA8)) * k;
		oy += (*(float *)(w + 0xA4) + *(float *)(w + 0xAC)) * k;
		x *= s;
		y *= s;
	}
	fx = 0.1015625f + (x + ox - d.west) * d.mulX;
	fy = 0.1015625f + (y + oy - d.north) * d.mulY;
}

static const char *const kKinds[16] = { "LOCATION", "CITY", "SETTLEMENT", "ENCAMPMENT", "NATURAL LANDMARK", "CAVE",
	"FACTORY", "MONUMENT", "MILITARY", "OFFICE", "TOWN RUINS", "URBAN RUINS", "SEWER RUINS", "METRO", "VAULT", "DOOR" };

// the inverse of MapFrac: a point of the map picture back to a position in world w
static void MapUnfrac(uint8_t *w, const Dims &d, float fx, float fy, float &x, float &y)
{
	float s = *(float *)(w + 0x90), ox = *(float *)(w + 0x94), oy = *(float *)(w + 0x98);
	x = (fx - 0.1015625f) / d.mulX + d.west;
	y = (fy - 0.1015625f) / d.mulY + d.north;
	if (s != 1.0f && s != 0.0f)
	{
		float k = 0.5f - s * 0.5f;
		ox += (*(float *)(w + 0xA0) + *(float *)(w + 0xA8)) * k;
		oy += (*(float *)(w + 0xA4) + *(float *)(w + 0xAC)) * k;
		x = (x - ox) / s;
		y = (y - oy) / s;
	}
	else
	{
		x -= ox;
		y -= oy;
	}
}

struct Marker { float fx, fy; std::string name; int type, flags; uint8_t *ref; };
static std::vector<Marker> g_mk;
static uint8_t *g_lastRoot = nullptr, *g_shownRoot = nullptr;	// the map's world; the one the page showed last
static bool g_mapLogged = false;
static bool g_ownHas = false;	// the player's own marker on this map (OVUM:Map), for OVUM:MapHit
static float g_ownX = 0, g_ownY = 0;

// the player's own map marker (PlayerCharacter +0x6F4, placedMarkerRef; JIP's minimap reads it the same way), or null
static uint8_t *OwnMarker(uint8_t *pc)
{
	uint8_t *ref = *(uint8_t **)(pc + 0x6F4);
	if (!ref || (*(uint32_t *)(ref + 8) & 0x820)) return nullptr;	// deleted / disabled
	return ref;
}

// a quest target ref, or the door that leads to it (ObjectiveTarget: target +0x0C, teleport links BSSimpleArray at
// +0x20: data +0x24, size +0x28 - JIP's minimap does the same)
static void QuestTargets(uint8_t *q, std::vector<uint8_t *> &out, int *nObj, int *nTg, int *nFail);
// 0.55: Map/Mw Qt0..Qt8 - the player's own marker and up to eight targets, as many as TASKS shows (Tq0..Tq7)
static const int kQtSlots = 9;
static uint8_t *TargetRef(uint8_t *t)
{
	if (!t) return nullptr;
	uint8_t *ref = *(uint8_t **)(t + 0x0C);
	if (!ref) return nullptr;
	if (*(uint32_t *)(t + 0x28))
	{
		uint8_t *links = *(uint8_t **)(t + 0x24);
		ref = links ? *(uint8_t **)links : nullptr;
	}
	return ref;
}
// 0.48, for the world map: the first place of the way to the target that lies on the map of root - one of the doors
// (TeleportLink: 16 bytes, door +0; JIP GameForms.h), else the target itself
static uint8_t *RefWorld(uint8_t *ref);
static uint8_t *TargetOnMap(uint8_t *t, uint8_t *root)
{
	if (!t) return nullptr;
	uint32_t n = *(uint32_t *)(t + 0x28);
	uint8_t *links = *(uint8_t **)(t + 0x24);
	// 0.55: the links are the path FROM THE PLAYER, so the LAST one on this map is the door nearest the target (the
	// first one was the player's own way out: from inside Megaton every target sat at Megaton's gate)
	uint8_t *last = nullptr;
	for (uint32_t i = 0; links && i < n && i < 32; i++)
	{
		uint8_t *door = *(uint8_t **)(links + i * 16);
		uint8_t *w = door ? RefWorld(door) : nullptr;
		if (w && RootMapWorld(w) == root) last = door;
	}
	return last ? last : *(uint8_t **)(t + 0x0C);
}

// ---------------------------------------------------------------- local map (0.30)
// Bald 2026-12-20 "map dont have local map option" + picked fog of war. How the Pip-Boy does it (fnv_decomp, RC):
// MapMenu_RenderLocalMapGrid 0x0079FFB0 shoots one cell of a 5 x 5 grid per call (UpdateDialog calls it 25 times in a
// row) through the per-cell getters, which need no MapMenu (Cmd_TestLocalMap 0x005B7B40 calls them too):
//   exterior TESObjectCELL::GetExteriorLocalMapTexture 0x0054E640 thiscall(cell, NiPointer<NiTexture> *out),
//   interior GetInteriorLocalMapTexture 0x0054E750 thiscall(cell, gridX, gridY, out) - absolute 4096-unit sections
//   of the north-rotated interior. Both leave the caller exactly one reference (NiPointer assign 0x006E5CC0, the
//   render target's own dropped by ClearRenderedTextures 0x0054E710); each call makes a NEW render target (0x1C,
//   CreateRenderTarget 0x00B6D170), D3DFMT_R5G6B5, D3DPOOL_DEFAULT, 128 x 128 (HighResLocalMaps changes it).
// The grid function wraps each getter in NiDX9Renderer LockRenderer 0x004A0370 / UnlockRenderer 0x004A03C0
// (fastcall, renderer from 0x0043C4B0) and, around it, sets the water shader constant 0x011FF3A8 (16 bytes) to
// 0x011A9BD0 (0,0,0,1), the byte 0x011FF103 to 1, and culls (NiAVObject flags +0x30 bit 0) the land LOD node
// *0x011DEA14 and the world's water LOD root (TESWorldSpace::GetWorldTerrainManager 0x00586170, +0x0C) - copied.
// Pictures: exterior cell gx,gy = an ortho shot centred (gx*4096+2176, gy*4096+2176-32), +-2176, north up: world X
// gx*4096 .. +4352, Y top gy*4096+4320 (texture v 0 = north - the camera's orientation, not seen run). Interior
// section g: centre g*4096+4224 in rotated space (+-2176, 0x0102F05C/60), no -32. The frame (MapMenu::UpdateLocalMap
// 0x0079D410): exterior e = (x >> 12) - 2, west e*4096, north (d+5)*4096; interior the same of the rotated point
// (TESObjectCELL::AdjustCoordForNorthRotation 0x00555B10, invert 1) - 2048, west e*4096+2048, north (d+5)*4096+2048.
// Fog: TESObjectCELL_GetSeenValue 0x00556870 cdecl(float *pos) = 0..4 (the player's cell's seen data, world X/Y or
// rotated interior space; PlayerCharacter::Update keeps it current); the Pip-Boy fades a 17 x 17 vertex mesh by
// seen / 4 (256 units a step) over black, on unless the console's ToggleFogOfWar cleared MapMenu +0x12C. We darken
// the picture itself: a D3D mesh of 18 x 18 points (the last row / column = the 256-unit overlap) multiplied in.
// Doors (CollectCellReferences 0x0054DCF0, UpdateLocalMap): DOOR refs (type 0x1C) with ExtraTeleport (0x2B, data
// +0x0C: linked door +0x00), not deleted / disabled (0x820) / destroyed (0x800000) / hidden (ref flags 0x40); icon Interface\Icons\Local Map\icon_local_door.dds.
static void RefRelease(void *o);
static void RefReplace(void **slot, void *o);
struct P3 { float x, y, z; };
struct LocalFrame { uint8_t *world, *cell; bool inside; int e, d; float west, north; };
static LocalFrame g_lf = {};
static bool g_lfOk = false;		// g_lf is the frame of the pictures in Lt0..Lt24
static void *g_lt[25] = {};		// our reference to each cell picture
static int g_ltN = 0, g_ltFog = 0;
// does TileImage::SetTexture keep its own reference (ref count up by one)? Seen at the first picture set: -1 not yet,
// 1 yes (ours may go any time), 0 no (ours stays while a tile may still show it - a small leak rather than a crash)
static int g_ltTileRef = -1;
static const char *const kDoorIcon = "Interface\\Icons\\Local Map\\icon_local_door.dds";
static bool CellInside(uint8_t *cell) { return cell && (cell[0x24] & 1); }
static uint8_t *RefCell(uint8_t *ref)	// parent cell, else ExtraPersistentCell
{
	if (!ref) return nullptr;
	uint8_t *cell = *(uint8_t **)(ref + 0x40);
	if (!cell)
	{
		uint8_t *x = (uint8_t *)ExtraOf(ref, 0x0C);
		if (x) cell = *(uint8_t **)(x + 0x0C);
	}
	return cell;
}
static void NorthTurn(uint8_t *cell, float x, float y, float &ox, float &oy)
{
	P3 a = { x, y, 0 }, b = { x, y, 0 };
	((void (__thiscall *)(void *, P3 *, P3 *, int))0x00555B10)(cell, &a, &b, 1);
	ox = b.x;
	oy = b.y;
}
static void LocalXY(const LocalFrame &f, float x, float y, float &fx, float &fy)
{
	if (f.inside) NorthTurn(f.cell, x, y, x, y);
	fx = (x - f.west) / 20480.0f;
	fy = (f.north - y) / 20480.0f;
}
static bool LocalFrameOf(uint8_t *pc, LocalFrame &f)
{
	f = {};
	uint8_t *cell = *(uint8_t **)(pc + 0x40);
	if (!cell) return false;
	f.cell = cell;
	f.inside = CellInside(cell);
	float x = *(float *)(pc + 0x30), y = *(float *)(pc + 0x34);
	if (f.inside)
	{
		NorthTurn(cell, x, y, x, y);
		f.e = (((int)x - 2048) >> 12) - 2;
		f.d = (((int)y - 2048) >> 12) - 2;
		f.west = f.e * 4096.0f + 2048.0f;
		f.north = (f.d + 5) * 4096.0f + 2048.0f;
		return true;
	}
	f.world = CellWorld(cell);
	if (!f.world) return false;
	f.e = ((int)x >> 12) - 2;
	f.d = ((int)y >> 12) - 2;
	f.west = f.e * 4096.0f;
	f.north = (f.d + 5) * 4096.0f;
	return true;
}
static bool SameFrame(const LocalFrame &a, const LocalFrame &b)
{
	return a.inside == b.inside && a.e == b.e && a.d == b.d && (a.inside ? a.cell == b.cell : a.world == b.world);
}
static uint8_t *GridCell(uint8_t *world, int gx, int gy)
{
	return world ? ((uint8_t *(__thiscall *)(void *, int, int))0x005875A0)(world, gx, gy) : nullptr;
}
// the picture of section gx, gy of frame f: one reference (ours) or null
static void *LocalShot(const LocalFrame &f, int gx, int gy)
{
	uint8_t *cell = f.inside ? f.cell : GridCell(f.world, gx, gy);
	if (!cell) return nullptr;
	void *tex = nullptr;
	void *rnd = ((void *(__cdecl *)())0x0043C4B0)();
	if (rnd) ((void (__fastcall *)(void *))0x004A0370)(rnd);
	if (f.inside) ((void (__thiscall *)(void *, int, int, void **))0x0054E750)(cell, gx, gy, &tex);
	else ((void (__thiscall *)(void *, void **))0x0054E640)(cell, &tex);
	if (rnd) ((void (__fastcall *)(void *))0x004A03C0)(rnd);
	return tex;
}
static bool FogOn()
{
	uint8_t *mm = *(uint8_t **)0x011DA368;
	return !mm || mm[0x12C] != 0;
}
// darken the unseen parts straight into the picture (a render target): 18 x 18 points 256 units apart from the
// section's south-west corner, colour seen / 4, multiplied into the picture (SRCBLEND ZERO, DESTBLEND SRCCOLOR).
// Returns 1 darkened, 0 all seen (nothing drawn), < 0 failed.
static int LocalFog(void *tex, const LocalFrame &f, int gx, int gy, UINT &w, UINT &h, int &fmt)
{
	uint8_t *rd = tex ? *(uint8_t **)((uint8_t *)tex + 0x24) : nullptr;
	IDirect3DTexture9 *t = rd ? *(IDirect3DTexture9 **)(rd + 0x64) : nullptr;
	uint8_t *rnd = *(uint8_t **)0x011F4748;
	IDirect3DDevice9 *dev = rnd ? *(IDirect3DDevice9 **)(rnd + 0x288) : nullptr;
	if (!t || !dev) return -1;
	D3DSURFACE_DESC sd = {};
	if (FAILED(t->GetLevelDesc(0, &sd))) return -2;
	w = sd.Width;
	h = sd.Height;
	fmt = (int)sd.Format;
	if (!(sd.Usage & D3DUSAGE_RENDERTARGET)) return -3;
	float bx = gx * 4096.0f + (f.inside ? 2048.0f : 0.0f), by = gy * 4096.0f + (f.inside ? 2048.0f : 0.0f);
	float top = f.inside ? gy * 4096.0f + 6400.0f : gy * 4096.0f + 4320.0f;
	struct Vx { float x, y, z, w; DWORD c; };
	static Vx pt[18][18];
	int dark = 0;
	for (int i = 0; i < 18; i++)
		for (int j = 0; j < 18; j++)
		{
			float p[3] = { bx + j * 256.0f, by + i * 256.0f, 0 };
			int seen = ((int (__cdecl *)(float *))0x00556870)(p);
			if (seen < 0) seen = 0;
			if (seen > 4) seen = 4;
			if (seen < 4) dark++;
			DWORD g = (DWORD)(seen * 255 / 4);
			pt[i][j] = { (p[0] - bx) / 4352.0f * w - 0.5f, (top - p[1]) / 4352.0f * h - 0.5f, 0, 1,
				0xFF000000 | (g << 16) | (g << 8) | g };
		}
	if (!dark) return 0;
	static Vx tri[17 * 17 * 6];
	int n = 0;
	for (int i = 0; i < 17; i++)
		for (int j = 0; j < 17; j++)
		{
			tri[n++] = pt[i][j];
			tri[n++] = pt[i][j + 1];
			tri[n++] = pt[i + 1][j];
			tri[n++] = pt[i + 1][j];
			tri[n++] = pt[i][j + 1];
			tri[n++] = pt[i + 1][j + 1];
		}
	IDirect3DSurface9 *s = nullptr, *old = nullptr;
	if (FAILED(t->GetSurfaceLevel(0, &s)) || !s) return -4;
	IDirect3DStateBlock9 *sb = nullptr;
	if (FAILED(dev->CreateStateBlock(D3DSBT_ALL, &sb)) || !sb)
	{
		s->Release();
		return -5;
	}
	dev->GetRenderTarget(0, &old);
	HRESULT hr = dev->SetRenderTarget(0, s);
	bool began = false;
	if (SUCCEEDED(hr))
	{
		began = SUCCEEDED(dev->BeginScene());	// D3DERR_INVALIDCALL = already inside the engine's scene
		dev->SetVertexShader(nullptr);
		dev->SetPixelShader(nullptr);
		dev->SetFVF(D3DFVF_XYZRHW | D3DFVF_DIFFUSE);
		dev->SetTexture(0, nullptr);
		dev->SetTextureStageState(0, D3DTSS_COLOROP, D3DTOP_SELECTARG1);
		dev->SetTextureStageState(0, D3DTSS_COLORARG1, D3DTA_DIFFUSE);
		dev->SetTextureStageState(0, D3DTSS_ALPHAOP, D3DTOP_SELECTARG1);
		dev->SetTextureStageState(0, D3DTSS_ALPHAARG1, D3DTA_DIFFUSE);
		dev->SetTextureStageState(1, D3DTSS_COLOROP, D3DTOP_DISABLE);
		dev->SetTextureStageState(1, D3DTSS_ALPHAOP, D3DTOP_DISABLE);
		dev->SetRenderState(D3DRS_ZENABLE, D3DZB_FALSE);
		dev->SetRenderState(D3DRS_ZWRITEENABLE, FALSE);
		dev->SetRenderState(D3DRS_STENCILENABLE, FALSE);
		dev->SetRenderState(D3DRS_ALPHABLENDENABLE, TRUE);
		dev->SetRenderState(D3DRS_SEPARATEALPHABLENDENABLE, FALSE);
		dev->SetRenderState(D3DRS_BLENDOP, D3DBLENDOP_ADD);
		dev->SetRenderState(D3DRS_SRCBLEND, D3DBLEND_ZERO);
		dev->SetRenderState(D3DRS_DESTBLEND, D3DBLEND_SRCCOLOR);
		dev->SetRenderState(D3DRS_ALPHATESTENABLE, FALSE);
		dev->SetRenderState(D3DRS_CULLMODE, D3DCULL_NONE);
		dev->SetRenderState(D3DRS_FOGENABLE, FALSE);
		dev->SetRenderState(D3DRS_LIGHTING, FALSE);
		dev->SetRenderState(D3DRS_SCISSORTESTENABLE, FALSE);
		dev->SetRenderState(D3DRS_CLIPPING, TRUE);
		dev->SetRenderState(D3DRS_SHADEMODE, D3DSHADE_GOURAUD);
		dev->SetRenderState(D3DRS_FILLMODE, D3DFILL_SOLID);
		dev->SetRenderState(D3DRS_SRGBWRITEENABLE, FALSE);
		dev->SetRenderState(D3DRS_COLORWRITEENABLE, D3DCOLORWRITEENABLE_RED | D3DCOLORWRITEENABLE_GREEN |
			D3DCOLORWRITEENABLE_BLUE);
		hr = dev->DrawPrimitiveUP(D3DPT_TRIANGLELIST, n / 3, tri, sizeof(Vx));
		if (began) dev->EndScene();
	}
	if (old)
	{
		dev->SetRenderTarget(0, old);
		old->Release();
	}
	sb->Apply();
	sb->Release();
	s->Release();
	return FAILED(hr) ? -6 : 1;
}
static void LocalTilesOff(void *mw)
{
	char nm[8];
	for (int k = 0; k < 25; k++)
	{
		snprintf(nm, sizeof nm, "Lt%d", k);
		void *lt = Kid(mw, nm);
		if (lt) SetF(lt, "_has", 0);
	}
}
static void LocalFree(const char *why)
{
	g_lfOk = false;
	if (g_ltTileRef != 1) return;
	int n = 0;
	// 0.48: the tiles hold the pictures too (50 MB at 1024 x 1024): give them the world map tile's texture instead
	void *mw = Kid(Page("Map"), "Mw");
	uint8_t *mi = (uint8_t *)Kid(mw, "Mi");
	uint8_t *mshp = mi && *(uint32_t *)mi == 0x0106F01C ? *(uint8_t **)(mi + 0x40) : nullptr;
	void *mtex = mshp ? *(void **)(mshp + 0x60) : nullptr;
	char nm[8];
	for (int k = 0; k < 25; k++)
		if (g_lt[k])
		{
			snprintf(nm, sizeof nm, "Lt%d", k);
			uint8_t *lt = mtex ? (uint8_t *)Kid(mw, nm) : nullptr;
			if (lt && *(uint32_t *)lt == 0x0106F01C)
			{
				SetF(lt, "_has", 0);
				((void (__thiscall *)(void *, void *))0x00A20610)(lt, mtex);
				uint8_t *shp = *(uint8_t **)(lt + 0x40);
				if (shp && *(void **)(shp + 0x60) == g_lt[k]) RefReplace((void **)(shp + 0x60), mtex);
			}
			RefRelease(g_lt[k]);
			g_lt[k] = nullptr;
			n++;
		}
	if (n) Log("local: %d cell pictures let go (%s)", n, why);
	g_lfOk = false;
}
// shoot the 25 sections of frame f into Mw/Lt0..Lt24 (k = row from the north * 5 + column from the west)
static void LocalShoot(const LocalFrame &f, void *mw, bool lg)
{
	LARGE_INTEGER t0, t1, fq;
	QueryPerformanceCounter(&t0);
	// the Pip-Boy's surroundings of its shots (RenderLocalMapGrid), put back after
	uint32_t water[4];
	memcpy(water, (void *)0x011FF3A8, 16);
	uint8_t wbyte = *(uint8_t *)0x011FF103;
	memcpy((void *)0x011FF3A8, (void *)0x011A9BD0, 16);
	*(uint8_t *)0x011FF103 = 1;
	uint8_t *wlod = nullptr, *llod = *(uint8_t **)0x011DEA14;
	if (f.world)
	{
		uint8_t *tm = ((uint8_t *(__thiscall *)(void *))0x00586170)(f.world);
		wlod = tm ? *(uint8_t **)(tm + 0x0C) : nullptr;
	}
	bool wlodWas = wlod && (*(uint32_t *)(wlod + 0x30) & 1), llodWas = llod && (*(uint32_t *)(llod + 0x30) & 1);
	if (wlod) *(uint32_t *)(wlod + 0x30) |= 1;
	if (llod) *(uint32_t *)(llod + 0x30) |= 1;
	void *shot[25] = {};
	int got = 0;
	for (int k = 0; k < 25; k++)
	{
		shot[k] = LocalShot(f, f.e + k % 5, f.d + 4 - k / 5);
		if (shot[k]) got++;
	}
	if (wlod && !wlodWas) *(uint32_t *)(wlod + 0x30) &= ~1u;
	if (llod && !llodWas) *(uint32_t *)(llod + 0x30) &= ~1u;
	memcpy((void *)0x011FF3A8, water, 16);
	*(uint8_t *)0x011FF103 = wbyte;
	QueryPerformanceCounter(&t1);
	// fog, then into the tiles
	bool fog = FogOn();
	int fogged = 0, fogBad = 0, refs = -1, bad = 0;
	UINT w = 0, h = 0;
	int fmt = 0;
	char nm[8];
	// a picture is 4352 units: 256 more than its section to the east, to the north 224 (exterior: 32 to the south)
	// or 256 (interior) - placed where it was shot, the neighbours overlap the same ground
	float sz = 4352.0f / 20480.0f, lift = (f.inside ? 256.0f : 224.0f) / 20480.0f;
	for (int k = 0; k < 25; k++)
	{
		snprintf(nm, sizeof nm, "Lt%d", k);
		uint8_t *lt = (uint8_t *)Kid(mw, nm);
		void *tex = shot[k];
		if (tex && refs < 0) refs = *(int32_t *)((uint8_t *)tex + 4);
		if (tex && fog)
		{
			int r = LocalFog(tex, f, f.e + k % 5, f.d + 4 - k / 5, w, h, fmt);
			if (r > 0) fogged++;
			else if (r < 0 && fogBad++ == 0) Log("local: fog not drawn into cell picture %d (%d)", k, r);
		}
		if (!lt || *(uint32_t *)lt != 0x0106F01C)
		{
			if (lt || tex) bad++;
			RefRelease(tex);
			continue;
		}
		if (tex)
		{
			int32_t before = *(int32_t *)((uint8_t *)tex + 4);
			((void (__thiscall *)(void *, void *))0x00A20610)(lt, tex);
			if (g_ltTileRef < 0)
			{
				int32_t after = *(int32_t *)((uint8_t *)tex + 4);
				g_ltTileRef = after > before ? 1 : 0;
				Log("local: TileImage::SetTexture - picture ref count %d -> %d (%s)", before, after,
					g_ltTileRef ? "the tile keeps its own" : "the tile keeps none: ours stay");
			}
			RefRelease(g_lt[k]);	// the tile shows the new one now
			g_lt[k] = tex;
		}
		SetF(lt, "_fx", (k % 5) / 5.0f);
		SetF(lt, "_fy", (k / 5) / 5.0f - lift);
		SetF(lt, "_fw", sz);
		SetF(lt, "_fh", sz);
		SetF(lt, "_has", tex ? 1.0f : 0.0f);
	}
	g_ltN = got;
	g_ltFog = fogged;
	QueryPerformanceFrequency(&fq);
	LARGE_INTEGER t2;
	QueryPerformanceCounter(&t2);
	if (lg || !g_lfOk)
		Log("local: %s [%s] sections %d..%d x %d..%d - %d of 25 pictures (%u x %u format %d, first ref count %d) in %.1f ms, "
			"fog %s: %d darkened (%.1f ms)%s", f.inside ? "interior" : "exterior",
			f.inside ? StrOf(f.cell + 0x1C) : StrOf(f.world + 0x1C), f.e, f.e + 4, f.d, f.d + 4, got, w, h, fmt, refs,
			(t1.QuadPart - t0.QuadPart) * 1000.0 / fq.QuadPart, fog ? "on" : "off (ToggleFogOfWar)", fogged,
			(t2.QuadPart - t1.QuadPart) * 1000.0 / fq.QuadPart, bad ? " - some Lt tiles missing or not images" : "");
}
static bool g_lfLogDoors = false;
// the markers of frame f into g_mk: map markers of its world in it, then doors of its sections
static void LocalMarkers(const LocalFrame &f)
{
	g_mk.clear();
	auto in = [](float fx, float fy) { return fx >= -0.01f && fx <= 1.01f && fy >= -0.01f && fy <= 1.01f; };
	if (!f.inside)
	{
		uint8_t *pcell = *(uint8_t **)(f.world + 0x34);
		for (uint8_t *rn = pcell ? pcell + 0xAC : nullptr; rn; rn = *(uint8_t **)(rn + 4))
		{
			uint8_t *ref = *(uint8_t **)rn;
			if (!ref) continue;
			uint8_t *base = *(uint8_t **)(ref + 0x20);
			if (!base || *(uint32_t *)(base + 0x0C) != 0x10) continue;
			if (*(uint32_t *)(ref + 8) & 0x820) continue;
			uint8_t *x = (uint8_t *)ExtraOf(ref, 0x2C);
			uint8_t *md = x ? *(uint8_t **)(x + 0x0C) : nullptr;
			if (!md || !(md[0x0C] & 1)) continue;
			Marker m;
			LocalXY(f, *(float *)(ref + 0x30), *(float *)(ref + 0x34), m.fx, m.fy);
			if (!in(m.fx, m.fy)) continue;
			m.name = StrOf(md + 4);
			m.type = *(uint16_t *)(md + 0x0E);
			if (m.type > 14) m.type = 0;
			m.flags = md[0x0C];
			m.ref = ref;
			g_mk.push_back(m);
		}
	}
	std::vector<uint8_t *> cells;
	if (f.inside) cells.push_back(f.cell);
	else
	{
		// 0.30b: most doors with a teleport are persistent refs - they sit in the world's persistent cell, not in the
		// grid cells (Bald's 12:56 run in Megaton found 1 door)
		if (uint8_t *pcell = *(uint8_t **)(f.world + 0x34)) cells.push_back(pcell);
		for (int k = 0; k < 25; k++)
			if (uint8_t *c = GridCell(f.world, f.e + k % 5, f.d + 4 - k / 5)) cells.push_back(c);
	}
	std::vector<uint8_t *> seen;
	// 0.30c: Bald's 0.30b run still found 1 door in Megaton - count what each test drops (logged at a new frame)
	int nRefs = 0, nDoor = 0, nFlag = 0, nNoTp = 0, nTwice = 0, nOut = 0;
	uint32_t firstFl = 0, firstId = 0;
	for (uint8_t *cell : cells)
		for (uint8_t *rn = cell + 0xAC; rn; rn = *(uint8_t **)(rn + 4))
		{
			uint8_t *ref = *(uint8_t **)rn;
			if (!ref) continue;
			nRefs++;
			uint8_t *base = *(uint8_t **)(ref + 0x20);
			if (!base || base[4] != 0x1C) continue;
			nDoor++;
			uint32_t fl = *(uint32_t *)(ref + 8);
			if (!firstId) { firstId = *(uint32_t *)(ref + 0x0C); firstFl = fl; }
			if (fl & (0x820 | 0x800000 | 0x40)) { nFlag++; continue; }
			// 0.30d: no base-form flag test - 0.30c's run read +0x14C as 060791EE (not a flags field: past the door
			// form) and its "& 4" dropped 38 of Megaton's 42 doors
			uint8_t *x = (uint8_t *)ExtraOf(ref, 0x2B);
			uint8_t *td = x ? *(uint8_t **)(x + 0x0C) : nullptr;
			uint8_t *to = td ? *(uint8_t **)td : nullptr;
			if (!to) { nNoTp++; continue; }
			if (std::find(seen.begin(), seen.end(), ref) != seen.end()) { nTwice++; continue; }
			seen.push_back(ref);
			Marker m;
			LocalXY(f, *(float *)(ref + 0x30), *(float *)(ref + 0x34), m.fx, m.fy);
			if (!in(m.fx, m.fy)) { nOut++; continue; }
			uint8_t *dc = RefCell(to);
			if (CellInside(dc)) m.name = StrOf(dc + 0x1C);
			else if (uint8_t *dw = CellWorld(dc)) m.name = StrOf(dw + 0x1C);
			if (m.name.empty()) m.name = "DOOR";
			m.type = 15;
			m.flags = 0;
			m.ref = ref;
			g_mk.push_back(m);
		}
	if (g_lfLogDoors)
		Log("local: doors - %d cells (persistent first: %s), %d refs, %d doors: %d flags (deleted / disabled / destroyed / "
			"hidden), %d no teleport, %d twice, %d outside the frame; first door %08X ref flags %08X", (int)cells.size(),
			(!f.inside && *(uint8_t **)(f.world + 0x34)) ? "yes" : "no", nRefs, nDoor, nFlag, nNoTp, nTwice, nOut, firstId,
			firstFl);
}
// OVUM:Map with Map/_lm 1
static void LocalEvent(void *ov, void *map, void *mw, uint8_t *pc, int mode)
{
	LocalFrame f;
	if (!LocalFrameOf(pc, f))
	{
		SetF(map, "_ok", 0);
		SetF(map, "_pin", 0);
		return;
	}
	bool lg = GetF(ov, "_lg", 0) == 1;
	bool fresh = !g_lfOk || !SameFrame(f, g_lf);
	if (fresh || mode != 2)
	{
		LocalShoot(f, mw, lg);
		g_lfLogDoors = lg || fresh;
		LocalMarkers(f);
		// 0.48: "start on the player" only for another frame; coming back from the world map keeps the view
		if (!SameFrame(f, g_lf)) SetF(map, "_lnew", 1);
		g_lf = f;
		g_lfOk = true;
		mode = 1;
	}
	SetF(map, "_ok", 1);
	SetF(map, "_lok", (float)g_ltN);
	// the player and the way they face (a point ahead turned the same way: the interior picture is turned north)
	void *pct = Kid(mw, "Pc");
	float px = *(float *)(pc + 0x30), py = *(float *)(pc + 0x34), rz = *(float *)(pc + 0x2C);
	float pfx, pfy, ax, ay;
	LocalXY(f, px, py, pfx, pfy);
	LocalXY(f, px + 100.0f * sinf(rz), py + 100.0f * cosf(rz), ax, ay);
	float dx = (ax - pfx) * 20480.0f, dy = (ay - pfy) * 20480.0f, dl = sqrtf(dx * dx + dy * dy);
	if (dl < 1e-3f) { dx = 0; dy = -1; dl = 1; }
	SetF(pct, "_fx", pfx);
	SetF(pct, "_fy", pfy);
	SetF(pct, "_has", 1);
	SetF(pct, "_rz", ArrowRz(atan2f(dx, -dy)));	// 0.55: the arrow turned the way the point ahead lies on the picture
	SetF(map, "_pin", 1);
	SetF(map, "_px", pfx);
	SetF(map, "_py", pfy);
	SetF(map, "_prz", rz * 57.29578f);
	// the player's own marker and the tracked quest's targets in this frame
	int qn = 0;
	char nm[24];
	std::vector<uint8_t *> tg;
	tg.push_back(OwnMarker(pc));
	// 0.55: only targets TASKS shows too (QuestTargets: same target ref); the way to them from the player's list
	std::vector<uint8_t *> ts;
	QuestTargets(*(uint8_t **)(pc + 0x6B8), ts, nullptr, nullptr, nullptr);
	for (uint8_t *node = pc + 0x6C4; node; node = *(uint8_t **)(node + 4))
		if (uint8_t *t = *(uint8_t **)node)
			if (std::find_if(ts.begin(), ts.end(), [t](uint8_t *u) { return *(uint8_t **)(u + 0x0C) == *(uint8_t **)(t + 0x0C); }) != ts.end())
				tg.push_back(TargetRef(t));
	g_ownHas = false;
	for (size_t i = 0; i < tg.size() && qn < kQtSlots; i++)
	{
		uint8_t *ref = tg[i];
		if (!ref) continue;
		uint8_t *rc = RefCell(ref);
		if (f.inside ? rc != f.cell : (CellInside(rc) || RefWorld(ref) != f.world)) continue;
		float fx, fy;
		LocalXY(f, *(float *)(ref + 0x30), *(float *)(ref + 0x34), fx, fy);
		if (fx < 0 || fx > 1 || fy < 0 || fy > 1) continue;
		snprintf(nm, sizeof nm, "Qt%d", qn);
		void *q = Kid(mw, nm);
		SetF(q, "_fx", fx);
		SetF(q, "_fy", fy);
		SetF(q, "_has", 1);
		SetF(q, "_own", i == 0 ? 1.0f : 0.0f);
		if (i == 0)
		{
			g_ownHas = true;
			g_ownX = fx;
			g_ownY = fy;
		}
		qn++;
	}
	SetF(map, "_own", g_ownHas ? 1.0f : 0.0f);
	for (int i = qn; i < kQtSlots; i++)
	{
		snprintf(nm, sizeof nm, "Qt%d", i);
		SetF(Kid(mw, nm), "_has", 0);
	}
	SetF(map, "_qn", (float)(qn - (g_ownHas ? 1 : 0)));	// quest targets only, not the player's own marker
	if (mode == 2) return;

	SetS(map, "_wn", f.inside ? StrOf(f.cell + 0x1C) : StrOf(f.world + 0x1C));
	SetS(map, "_tex", " ");
	std::stable_sort(g_mk.begin(), g_mk.end(), [](const Marker &a, const Marker &b) { return (a.flags & 2) > (b.flags & 2); });
	int cap = (int)GetF(map, "_kcap", 0);
	int n = (int)g_mk.size() < cap ? (int)g_mk.size() : cap;
	int travel = 0, doors = 0;
	for (int i = 0; i < n; i++)
	{
		const Marker &m = g_mk[i];
		snprintf(nm, sizeof nm, "Mk%d", i);
		void *k = Kid(mw, nm);
		if (!k) { n = i; break; }
		bool tr = (m.flags & 2) != 0;
		travel += tr;
		doors += m.type == 15;
		SetFile(k, m.type == 15 ? kDoorIcon : tr ? ((const char **)0x011A0404)[m.type] : (const char *)0x01075030);
		SetF(k, "_fx", m.fx);
		SetF(k, "_fy", m.fy);
		SetF(k, "_tr", tr ? 1.0f : 0.0f);
		SetF(k, "_has", 1);
	}
	g_mk.resize(n);
	for (int i = n; i < cap; i++)
	{
		snprintf(nm, sizeof nm, "Mk%d", i);
		void *k = Kid(mw, nm);
		if (!k) break;
		if (GetF(k, "_has", 0) == 0) break;
		SetF(k, "_has", 0);
	}
	SetF(map, "_kn", (float)n);
	SetF(map, "_kt", (float)travel);
	int best = -1;
	float bd = 1e9f;
	for (int i = 0; i < n; i++)
	{
		float ex = g_mk[i].fx - pfx, ey = g_mk[i].fy - pfy, dd = ex * ex + ey * ey;
		if (dd < bd && !g_mk[i].name.empty()) { bd = dd; best = i; }
	}
	SetS(map, "_near", best >= 0 ? g_mk[best].name.c_str() : " ");
	if (lg || fresh)
		Log("local: %d markers (%d doors, %d can travel), %d targets, player %.3f %.3f", n, doors, travel, qn, pfx, pfy);
}

// ---------------------------------------------------------------- 0.54 TASKS mini map
// OVUM:TaskMap  the TASKS page's quest mini map (TkSel.gek, for the PICKED quest, tracked or not). In: OVUM traits _tkh /
//               _tkl (the quest's form id, as OVUM:Track; both 0 = none) and _tks (1 = completed / failed: no map).
//               Targets: the quest's objectives (TESQuest +0x4C lVarOrObjectives, BGSQuestObjective vtable 0x01047088,
//               status +0x20 & 3 == 1 = shown and open), each objective's targets (+0x14 tList<Target>: conditions +0x04,
//               ref +0x0C), a target only when its conditions pass (ConditionList::Evaluate 0x00680C60 on the target,
//               as JIP GetObjectiveTargets). A target in a building: the door out of it (DoorOut: the cell's doors,
//               ExtraTeleport, up to three buildings deep), else the engine's own teleport links (TargetOnMap).
//               Out into OVUM/P/K: Tw _has _sz _ox _oy, Tw/Tm filename, Tg Td0..47 Tq0..7 Ty (_has _x _y; Tq0 _main 1,
//               Ty _edge), texts Tk Tp Tx, State/_nl (the name Nm takes two lines: FontManager::GetStringDimensions
//               0x00A1B020 - a text tile's own height is only laid out a frame later, NOTES 2026-12-15).
//               The view maths: taskview.h (tested outside the game by tools/ovum/look/tv_test.cpp).
#include "taskview.h"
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
// the door out of a building towards a place on the map of root: the cell's doors (+0xAC refs, DOOR 0x1C, ExtraTeleport
// 0x2B -> linked door), the first that leads outside onto root's map; else one more building further (3 at most)
static uint8_t *DoorOut(uint8_t *cell, uint8_t *root, int depth, std::vector<uint8_t *> &seen)
{
	if (!cell || depth > 3 || std::find(seen.begin(), seen.end(), cell) != seen.end()) return nullptr;
	seen.push_back(cell);
	std::vector<uint8_t *> next;
	for (uint8_t *rn = cell + 0xAC; rn; rn = *(uint8_t **)(rn + 4))
	{
		uint8_t *ref = *(uint8_t **)rn;
		if (!ref) continue;
		uint8_t *base = *(uint8_t **)(ref + 0x20);
		if (!base || base[4] != 0x1C || (*(uint32_t *)(ref + 8) & 0x820)) continue;
		uint8_t *x = (uint8_t *)ExtraOf(ref, 0x2B);
		uint8_t *td = x ? *(uint8_t **)(x + 0x0C) : nullptr;
		uint8_t *to = td ? *(uint8_t **)td : nullptr;
		uint8_t *dc = to ? RefCell(to) : nullptr;
		if (!dc) continue;
		if (!CellInside(dc))
		{
			uint8_t *w = CellWorld(dc);
			if (w && (!root || RootMapWorld(w) == root)) return to;
		}
		else next.push_back(dc);
	}
	for (uint8_t *c : next)
		if (uint8_t *r = DoorOut(c, root, depth + 1, seen)) return r;
	return nullptr;
}
// a target's place on a map: the ref itself outside, else the door out (any root when root is null)
static uint8_t *TargetPlace(uint8_t *t, uint8_t *root)
{
	uint8_t *ref = *(uint8_t **)(t + 0x0C);
	if (!ref) return nullptr;
	uint8_t *cell = RefCell(ref);
	if (cell && !CellInside(cell)) return ref;
	std::vector<uint8_t *> seen;
	if (uint8_t *d = DoorOut(cell, root, 0, seen)) return d;
	if (root)
	{
		seen.clear();
		if (uint8_t *d = DoorOut(cell, nullptr, 0, seen)) return d;
	}
	uint8_t *o = TargetOnMap(t, root);
	return (o && RefWorld(o)) ? o : nullptr;
}
// a place in root's own coordinates (through the map picture, so a world that maps to root - the Strip - fits)
static void RootXY(uint8_t *ref, uint8_t *root, const Dims &d, float &fx, float &fy, float &x, float &y)
{
	MapFrac(RefWorld(ref), d, *(float *)(ref + 0x30), *(float *)(ref + 0x34), fx, fy);
	MapUnfrac(root, d, fx, fy, x, y);
}
// re-clip: the scissor of a tile in a clip window is taken only when its clips value changes (NOTES, RC 12-20); Tw's
// height follows the objective count, so every image under it gets clips 1 <-> 2 after a refill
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
// 0.55: the follow (TkMap.gek 0, about once a second) draws again only when the quest, the cell, the place (2 m) or the
// way the player faces (5 degrees) changed since the last drawing; a pick (TkMap.gek 1, OVUM _tkf 1) always draws
static TkFollow g_tkFollow = {};
static int g_tkMiss = 0;
// 0.55: the targets of a quest's open, shown objectives whose conditions hold (0x00680C60), as TASKS shows them;
// OVUM:Map (world and local) takes the tracked quest's the same way, so both pages show the same targets
static void QuestTargets(uint8_t *q, std::vector<uint8_t *> &out, int *nObj, int *nTg, int *nFail)
{
	for (uint8_t *node = q ? q + 0x4C : nullptr; node; node = *(uint8_t **)(node + 4))
	{
		uint8_t *o = *(uint8_t **)node;
		if (!o || *(uint32_t *)o != 0x01047088 || (*(uint32_t *)(o + 0x20) & 3) != 1) continue;
		if (nObj) ++*nObj;
		for (uint8_t *tn = o + 0x14; tn; tn = *(uint8_t **)(tn + 4))
		{
			uint8_t *t = *(uint8_t **)tn;
			if (!t || !*(uint8_t **)(t + 0x0C)) continue;
			if (nTg) ++*nTg;
			bool res = false;
			if (!((bool (__thiscall *)(void *, void *, void *, bool *, bool))0x00680C60)(t + 4, *(void **)(t + 0x0C), nullptr, &res, false))
			{
				if (nFail) ++*nFail;
				continue;
			}
			out.push_back(t);
		}
	}
}

static void TaskMapEvent(void *, void *)
{
	void *ov = OvumTile();
	void *k = Kid(Kid(ov, "P"), "K");
	void *tw = Kid(k, "Tw");
	uint8_t *pc = Player();
	bool pick = GetF(ov, "_tkf", 1) != 0;
	if (!tw || !pc)
	{
		// 0.55: never silent again (0.54 ended here when Child(P, "K") found another page's text named K)
		if (g_tkMiss < 5)
			Log("taskmap: the TASKS tiles were not found (OVUM %p, P/K %p, K/Tw %p, player %p) - nothing drawn%s", ov, k, tw,
				pc, g_tkMiss == 4 ? " (said for the last time)" : "");
		g_tkMiss++;
		return;
	}
	uint32_t id = ((uint32_t)GetF(ov, "_tkh", 0) << 16) | ((uint32_t)GetF(ov, "_tkl", 0) & 0xFFFF);
	if (!TkFollowDraw(g_tkFollow, pick, id, *(uint8_t **)(pc + 0x40), *(float *)(pc + 0x30), *(float *)(pc + 0x34),
			Facing(pc)))
		return;
	char nm[32], buf[96];
	void *tm = Kid(tw, "Tm"), *tg = Kid(tw, "Tg"), *ty = Kid(tw, "Ty");
	auto off = [&](const char *why)
	{
		SetF(tw, "_has", 0);
		SetF(tg, "_has", 0);
		SetF(ty, "_has", 0);
		for (int i = 0; i < 8; i++) { snprintf(nm, sizeof nm, "Tq%d", i); SetF(Kid(tw, nm), "_has", 0); }
		for (int i = 0; i < 48; i++) { snprintf(nm, sizeof nm, "Td%d", i); SetF(Kid(tw, nm), "_has", 0); }
		SetText(Kid(k, "Tk"), " ");
		SetText(Kid(k, "Tp"), " ");
		SetText(Kid(k, "Tx"), why);
		Reclip(tw);
	};

	// the name on two lines? (Nm's own font / wrap; wrap counts in zoomed units, as the look tools' preview)
	void *nmt = Kid(k, "Nm");
	if (void *st = Kid(k, "State"))
	{
		float font = GetV(nmt, kTvFont, 1), wrap = GetV(nmt, kTvWrap, 0), zoom = GetV(nmt, kTvZoom, 100);
		if (zoom <= 0) zoom = 100;
		float dims[3] = { 0, 0, 0 };
		void *fm = *(void **)0x011F33F8;
		const char *s = GetStr(nmt, kTvString);
		if (fm && wrap > 0 && *s)
			((void *(__thiscall *)(void *, float *, const char *, int, float, int))0x00A1B020)(fm, dims, s, (int)font,
				wrap * 100.0f / zoom, 0);
		SetF(st, "_nl", dims[2] >= 2 ? 1.0f : 0.0f);
		if (pick)
			Log("taskmap: name [%s] font %g wrap %g zoom %g -> %.1f x %.1f, %g lines", s, font, wrap, zoom, dims[0], dims[1], dims[2]);
	}

	uint8_t *q = id ? (uint8_t *)((void *(__cdecl *)(uint32_t))0x004839C0)(id) : nullptr;
	if (!q || q[4] != 0x47 || GetF(ov, "_tks", 0) != 0)
	{
		off(" ");
		return;
	}

	// the player's place (MAP's way: in a building the last door, in TES' current world)
	uint8_t *pw = CellWorld(*(uint8_t **)(pc + 0x40));
	uint8_t *at = pc;
	if (!pw)
	{
		uint8_t *tes = *(uint8_t **)0x011DEA10, *door = *(uint8_t **)(pc + 0x604);
		uint8_t *tw2 = tes ? *(uint8_t **)(tes + 0x88) : nullptr;
		at = nullptr;
		if (tw2 && door)
		{
			uint8_t *dw = RefWorld(door);
			if (!dw || RootMapWorld(dw) == RootMapWorld(tw2))
			{
				pw = dw ? dw : tw2;
				at = door;
			}
		}
	}
	uint8_t *proot = pw ? RootMapWorld(pw) : nullptr;
	Dims pd;
	if (proot && !RootDims(proot, pd)) proot = nullptr;

	// the targets of the open, shown objectives
	std::vector<uint8_t *> refs, qts;
	int nObj = 0, nTg = 0, nFail = 0;
	QuestTargets(q, qts, &nObj, &nTg, &nFail);
	for (uint8_t *t : qts)
	{
		uint8_t *p = TargetPlace(t, proot);
		if (p && std::find(refs.begin(), refs.end(), p) == refs.end()) refs.push_back(p);
	}
	// the map: the player's, if a target is on it, else the first target's world
	uint8_t *root = nullptr;
	for (uint8_t *r : refs)
		if (proot && RootMapWorld(RefWorld(r)) == proot) { root = proot; break; }
	if (!root)
		for (uint8_t *r : refs)
		{
			Dims dd;
			uint8_t *w = RootMapWorld(RefWorld(r));
			if (w && RootDims(w, dd)) { root = w; break; }
		}
	if (pick)	// 0.55: one per pick (the follow draws without a line)
		Log("taskmap: quest %08X - %d open objectives, %d targets (%d conditions false), %d places, map [%s], player map [%s]%s",
			id, nObj, nTg, nFail, (int)refs.size(), root ? StrOf(root + 0x1C) : "-", proot ? StrOf(proot + 0x1C) : "-",
			at == pc ? "" : at ? " (inside, last door)" : " (inside, no door)");
	Dims d;
	if (!root || !RootDims(root, d))
	{
		off("NO PLACE MARKED FOR THIS TASK");
		return;
	}
	bool withP = (root == proot) && at;
	float pfx = 0, pfy = 0, px = 0, py = 0;
	if (withP) RootXY(at, root, d, pfx, pfy, px, py);

	// the targets on this map, the nearest first
	struct T { float fx, fy, x, y, dd; };
	std::vector<T> ts;
	for (uint8_t *r : refs)
	{
		if (RootMapWorld(RefWorld(r)) != root) continue;
		T t;
		RootXY(r, root, d, t.fx, t.fy, t.x, t.y);
		t.dd = withP ? (t.x - px) * (t.x - px) + (t.y - py) * (t.y - py) : 0;
		ts.push_back(t);
	}
	std::stable_sort(ts.begin(), ts.end(), [](const T &a, const T &b) { return a.dd < b.dd; });
	if (ts.size() > 8) ts.resize(8);

	TvIn in = {};
	in.W = GetV(tw, kTvWidth, 1044);
	in.H = GetV(tw, kTvHeight, 286);
	in.hasP = withP;
	in.px = pfx;
	in.py = pfy;
	in.nt = (int)ts.size();
	for (int i = 0; i < in.nt; i++) { in.tx[i] = ts[i].fx; in.ty[i] = ts[i].fy; }
	TvOut o;
	TaskView(in, o);

	SetF(tw, "_sz", o.sz);
	SetF(tw, "_ox", o.ox);
	SetF(tw, "_oy", o.oy);
	const char *tex = StrOf(root + 0x28);
	if (strcmp(GetStr(tm, kFilename), tex) != 0) SetFile(tm, tex);
	SetF(tw, "_has", 1);
	SetF(tg, "_x", o.twx[0]);
	SetF(tg, "_y", o.twy[0]);
	SetF(tg, "_has", 1);
	int keep[8];
	int nk = TvKeep(o, in.nt, keep);	// not two rings on top of each other
	for (int i = 0; i < 8; i++)
	{
		snprintf(nm, sizeof nm, "Tq%d", i);
		void *t = Kid(tw, nm);
		if (i < nk)
		{
			SetF(t, "_x", o.twx[keep[i]]);
			SetF(t, "_y", o.twy[keep[i]]);
			SetF(t, "_main", i == 0 ? 1.0f : 0.0f);
		}
		SetF(t, "_has", i < nk ? 1.0f : 0.0f);
	}
	for (int i = 0; i < 48; i++)
	{
		snprintf(nm, sizeof nm, "Td%d", i);
		void *t = Kid(tw, nm);
		if (i < o.nd)
		{
			SetF(t, "_x", o.dx[i]);
			SetF(t, "_y", o.dy[i]);
		}
		SetF(t, "_has", i < o.nd ? 1.0f : 0.0f);
	}
	if (withP)
	{
		SetF(ty, "_x", o.pwx);
		SetF(ty, "_y", o.pwy);
		SetF(ty, "_edge", o.edge ? 1.0f : 0.0f);
		SetF(ty, "_rz", ArrowRz(Facing(pc)));	// 0.55: the arrow (in a building with the cell's north rotation)
	}
	SetF(ty, "_has", withP ? 1.0f : 0.0f);

	// the words: distance + way (another world: its name), the nearest place the player has found near the target
	if (withP) TvWords(ts[0].x - px, ts[0].y - py, buf, sizeof buf);
	else snprintf(buf, sizeof buf, "%s", Upper(StrOf(root + 0x1C)).c_str());
	SetText(Kid(k, "Tk"), buf);
	std::string nearName;
	float bd = 17500.0f * 17500.0f;		// 250 m
	uint8_t *dh = *(uint8_t **)0x011C3F2C;
	for (uint8_t *node = dh ? dh + 0x10 : nullptr; node; node = *(uint8_t **)(node + 4))
	{
		uint8_t *w = *(uint8_t **)node;
		if (!w || (!*(uint8_t **)(w + 0x70) && !*(int32_t *)(w + 0x80))) continue;
		uint8_t *cell = *(uint8_t **)(w + 0x34);
		if (!cell || RootMapWorld(w) != root) continue;
		for (uint8_t *rn = cell + 0xAC; rn; rn = *(uint8_t **)(rn + 4))
		{
			uint8_t *ref = *(uint8_t **)rn;
			uint8_t *base = ref ? *(uint8_t **)(ref + 0x20) : nullptr;
			if (!base || *(uint32_t *)(base + 0x0C) != 0x10 || (*(uint32_t *)(ref + 8) & 0x820)) continue;
			uint8_t *x = (uint8_t *)ExtraOf(ref, 0x2C);
			uint8_t *md = x ? *(uint8_t **)(x + 0x0C) : nullptr;
			if (!md || !(md[0x0C] & 2) || !*StrOf(md + 4)) continue;	// found by the player (can travel) only: no spoilers
			float fx, fy, mx, my;
			RootXY(ref, root, d, fx, fy, mx, my);
			float dd = (mx - ts[0].x) * (mx - ts[0].x) + (my - ts[0].y) * (my - ts[0].y);
			if (dd < bd) { bd = dd; nearName = StrOf(md + 4); }
		}
	}
	if (!nearName.empty()) snprintf(buf, sizeof buf, "NEAR  %s", Upper(nearName.c_str()).c_str());
	else snprintf(buf, sizeof buf, " ");
	SetText(Kid(k, "Tp"), buf);
	SetText(Kid(k, "Tx"), " ");
	Reclip(tw);
	if (pick)
		Log("taskmap: window %g x %g, sz %.0f off %.0f %.0f, target %.0f %.0f, player %s %.0f %.0f, %d dots, [%s] [%s]", in.W, in.H,
			o.sz, o.ox, o.oy, o.twx[0], o.twy[0], withP ? (o.edge ? "edge" : "in") : "none", o.pwx, o.pwy, o.nd,
			GetStr(Kid(k, "Tk"), kTvString), GetStr(Kid(k, "Tp"), kTvString));
}

// 0.54 MAP header: the markers of root's map - with a name (hidden ones too), found (shown on the map), can travel
static void MapCounts(void *map, uint8_t *root)
{
	int all = 0, found = 0, travel = 0;
	uint8_t *dh = *(uint8_t **)0x011C3F2C;
	for (uint8_t *node = (dh && root) ? dh + 0x10 : nullptr; node; node = *(uint8_t **)(node + 4))
	{
		uint8_t *w = *(uint8_t **)node;
		if (!w || (!*(uint8_t **)(w + 0x70) && !*(int32_t *)(w + 0x80))) continue;
		uint8_t *cell = *(uint8_t **)(w + 0x34);
		if (!cell || RootMapWorld(w) != root) continue;
		for (uint8_t *rn = cell + 0xAC; rn; rn = *(uint8_t **)(rn + 4))
		{
			uint8_t *ref = *(uint8_t **)rn;
			uint8_t *base = ref ? *(uint8_t **)(ref + 0x20) : nullptr;
			if (!base || *(uint32_t *)(base + 0x0C) != 0x10 || (*(uint32_t *)(ref + 8) & 0x820)) continue;
			uint8_t *x = (uint8_t *)ExtraOf(ref, 0x2C);
			uint8_t *md = x ? *(uint8_t **)(x + 0x0C) : nullptr;
			if (!md || !*StrOf(md + 4)) continue;
			all++;
			found += (md[0x0C] & 1) != 0;
			travel += (md[0x0C] & 2) != 0;
		}
	}
	SetF(map, "_ka", (float)all);
	SetF(map, "_kf", (float)found);
	SetF(map, "_kv", (float)travel);
}

static void MapEvent(void *, void *)
{
	void *ov = OvumTile();
	void *map = Page("Map");
	void *mw = Kid(map, "Mw");
	uint8_t *pc = Player();
	if (!mw || !pc) return;
	int mode = (int)GetF(map, "_mode", 1);
	if (mode != 2)
	{
		// 0.54: the header's figures, the same on the world and the local map (the world the player is in, else TES' one)
		uint8_t *cw = CellWorld(*(uint8_t **)(pc + 0x40));
		uint8_t *tes = *(uint8_t **)0x011DEA10;
		if (!cw && tes) cw = *(uint8_t **)(tes + 0x88);
		MapCounts(map, cw ? RootMapWorld(cw) : g_lastRoot);
	}
	if (GetF(map, "_lm", 0) == 1)
	{
		LocalEvent(ov, map, mw, pc, mode);
		return;
	}
	if (mode != 2)
	{
		LocalTilesOff(mw);
		LocalFree("the world map shown");
	}
	uint8_t *pw = CellWorld(*(uint8_t **)(pc + 0x40));
	// 0.48: in a building the world outside is TES' current one (+0x88) and the player's place the last door they came in
	// through (player +0x604) - the way JIP's minimap does it; before, only a world this page had been opened in was known
	uint8_t *at = pc;
	bool inside = !pw;
	if (inside)
	{
		uint8_t *tes = *(uint8_t **)0x011DEA10, *door = *(uint8_t **)(pc + 0x604);
		uint8_t *tw = tes ? *(uint8_t **)(tes + 0x88) : nullptr;
		if (tw && door)
		{
			uint8_t *dw = RefWorld(door);
			if (!dw || RootMapWorld(dw) == RootMapWorld(tw))
			{
				pw = dw ? dw : tw;
				at = door;
			}
		}
		if (!pw && tw) g_lastRoot = RootMapWorld(tw);	// the map without the player's place
	}
	uint8_t *root = pw ? RootMapWorld(pw) : g_lastRoot;
	Dims d;
	if (!root || !RootDims(root, d))
	{
		SetF(map, "_ok", 0);
		SetF(map, "_pin", 0);
		if (!g_mapLogged) Log("map: no map world here (no map data or no map picture)");
		return;
	}
	// 0.48: another world than the one last seen: the view starts anew (MpFill.gek)
	if (g_shownRoot && g_shownRoot != root) SetF(map, "_wnew", 1);
	g_shownRoot = root;
	g_lastRoot = root;
	SetF(map, "_ok", 1);

	// the player
	void *pct = Kid(mw, "Pc");
	float pfx = 0, pfy = 0;
	if (pw)
	{
		MapFrac(pw, d, *(float *)(at + 0x30), *(float *)(at + 0x34), pfx, pfy);
		SetF(pct, "_fx", pfx);
		SetF(pct, "_fy", pfy);
		SetF(pct, "_has", 1);
		SetF(map, "_pin", 1);
		SetF(map, "_px", pfx);
		SetF(map, "_py", pfy);
		// the way the player faces: 0.55 the arrow (Pc/A turned by _rz), in a building with the cell's north rotation
		float rz = Facing(pc);
		SetF(map, "_prz", rz * 57.29578f);
		SetF(pct, "_rz", ArrowRz(rz));
	}
	else
	{
		SetF(pct, "_has", 0);
		SetF(map, "_pin", 0);
	}

	// the player's own marker first (always shown, its own look: _own 1), then the quest targets of the tracked quest
	// (0.55: QuestTargets of the tracked quest, player +0x6B8 - the same targets as TASKS, conditions checked; before,
	// player +0x6C4), each at its place as on TASKS (TargetPlace: the ref outside, else the door out of its building). TargetOnMap took the first teleport link on this
	// map, and the links are the way FROM THE PLAYER: from inside Megaton all seven towers of "Was There A Call For Me?"
	// stood at Megaton's gate (Bald's 0.54 map snapshot, 12-29 20:21). One place once.
	int qn = 0;
	char nm[24];
	std::vector<uint8_t *> tg;
	tg.push_back(OwnMarker(pc));
	{
		std::vector<uint8_t *> ts;
		QuestTargets(*(uint8_t **)(pc + 0x6B8), ts, nullptr, nullptr, nullptr);
		for (uint8_t *t : ts)
		{
			uint8_t *p = TargetPlace(t, root);
			if (p && std::find(tg.begin() + 1, tg.end(), p) == tg.end()) tg.push_back(p);
		}
	}
	g_ownHas = false;
	for (size_t i = 0; i < tg.size() && qn < kQtSlots; i++)
	{
		uint8_t *ref = tg[i];
		uint8_t *w = RefWorld(ref);
		if (!ref || !w || RootMapWorld(w) != root) continue;
		float fx, fy;
		MapFrac(w, d, *(float *)(ref + 0x30), *(float *)(ref + 0x34), fx, fy);
		snprintf(nm, sizeof nm, "Qt%d", qn);
		void *q = Kid(mw, nm);
		SetF(q, "_fx", fx);
		SetF(q, "_fy", fy);
		SetF(q, "_has", 1);
		SetF(q, "_own", i == 0 ? 1.0f : 0.0f);
		if (i == 0)
		{
			g_ownHas = true;
			g_ownX = fx;
			g_ownY = fy;
		}
		qn++;
	}
	SetF(map, "_own", g_ownHas ? 1.0f : 0.0f);
	for (int i = qn; i < kQtSlots; i++)
	{
		snprintf(nm, sizeof nm, "Qt%d", i);
		SetF(Kid(mw, nm), "_has", 0);
	}
	SetF(map, "_qn", (float)(qn - (g_ownHas ? 1 : 0)));	// quest targets only, not the player's own marker
	if (mode == 2) return;

	// the world: name, map texture (TESWorldSpace +0x18 full name, +0x24 TESTexture: path at +0x28)
	SetS(map, "_wn", StrOf(root + 0x1C));
	SetS(map, "_tex", StrOf(root + 0x28));

	// the map markers: refs to the MapMarker static (form id 0x10) with ExtraMapMarker (0x2C), flag 1 = shown on the
	// map, 2 = can fast travel; in the persistent cell (+0x34, refs +0xAC) of every world that maps to this root
	g_mk.clear();
	std::vector<const char *> icons;
	uint8_t *dh = *(uint8_t **)0x011C3F2C;
	for (uint8_t *node = dh ? dh + 0x10 : nullptr; node; node = *(uint8_t **)(node + 4))
	{
		uint8_t *w = *(uint8_t **)node;
		if (!w) continue;
		if (!*(uint8_t **)(w + 0x70) && !*(int32_t *)(w + 0x80)) continue;
		uint8_t *cell = *(uint8_t **)(w + 0x34);
		if (!cell || RootMapWorld(w) != root) continue;
		for (uint8_t *rn = cell + 0xAC; rn; rn = *(uint8_t **)(rn + 4))
		{
			uint8_t *ref = *(uint8_t **)rn;
			if (!ref) continue;
			uint8_t *base = *(uint8_t **)(ref + 0x20);
			if (!base || *(uint32_t *)(base + 0x0C) != 0x10) continue;
			if (*(uint32_t *)(ref + 8) & 0x820) continue;	// deleted / disabled
			uint8_t *x = (uint8_t *)ExtraOf(ref, 0x2C);
			uint8_t *md = x ? *(uint8_t **)(x + 0x0C) : nullptr;
			if (!md || !(md[0x0C] & 1)) continue;
			Marker m;
			MapFrac(w, d, *(float *)(ref + 0x30), *(float *)(ref + 0x34), m.fx, m.fy);
			m.name = StrOf(md + 4);
			m.type = *(uint16_t *)(md + 0x0E);
			m.flags = md[0x0C];
			m.ref = ref;
			if (m.type > 14) m.type = 0;
			g_mk.push_back(m);
		}
	}
	// travel ones first, so a full page drops the undiscovered ones
	std::stable_sort(g_mk.begin(), g_mk.end(), [](const Marker &a, const Marker &b) { return (a.flags & 2) > (b.flags & 2); });
	int cap = (int)GetF(map, "_kcap", 0);
	int n = (int)g_mk.size() < cap ? (int)g_mk.size() : cap;
	int travel = 0;
	for (int i = 0; i < n; i++)
	{
		const Marker &m = g_mk[i];
		snprintf(nm, sizeof nm, "Mk%d", i);
		void *k = Kid(mw, nm);
		if (!k) { n = i; break; }
		bool tr = (m.flags & 2) != 0;
		travel += tr;
		SetFile(k, tr ? ((const char **)0x011A0404)[m.type] : (const char *)0x01075030);
		SetF(k, "_fx", m.fx);
		SetF(k, "_fy", m.fy);
		SetF(k, "_tr", tr ? 1.0f : 0.0f);
		SetF(k, "_has", 1);
	}
	int found = (int)g_mk.size();
	g_mk.resize(n);
	for (int i = n; i < cap; i++)
	{
		snprintf(nm, sizeof nm, "Mk%d", i);
		void *k = Kid(mw, nm);
		if (!k) break;
		if (GetF(k, "_has", 0) == 0) break;	// the rest were never filled
		SetF(k, "_has", 0);
	}
	SetF(map, "_kn", (float)n);
	SetF(map, "_kt", (float)travel);

	// the nearest marker to the player, for "NEAR ..."
	int best = -1;
	float bd = 1e9f;
	if (pw)
		for (int i = 0; i < n; i++)
		{
			float dx = g_mk[i].fx - pfx, dy = g_mk[i].fy - pfy, dd = dx * dx + dy * dy;
			if (dd < bd && !g_mk[i].name.empty()) { bd = dd; best = i; }
		}
	SetS(map, "_near", best >= 0 ? g_mk[best].name.c_str() : " ");

	if (!g_mapLogged || GetF(ov, "_lg", 0) == 1)
	{
		g_mapLogged = true;
		Log("map: world [%s] (%08X) texture [%s], cells NW %d,%d SE %d,%d, markers %d shown (%d found, %d can travel, page has %d), "
			"targets %d, player %s %.4f %.4f", StrOf(root + 0x1C), *(uint32_t *)(root + 0x0C), StrOf(root + 0x28),
			*(int16_t *)(root + 0x88), *(int16_t *)(root + 0x8A), *(int16_t *)(root + 0x8C), *(int16_t *)(root + 0x8E),
			n, found, travel, cap, qn, inside && pw ? "inside, last door" : pw ? "at" : "inside, not on the map", pfx, pfy);
		if (n > 0)
			Log("map: marker 0 [%s] kind %d flags %d at %.4f %.4f, icon [%s], undiscovered icon [%s]", g_mk[0].name.c_str(),
				g_mk[0].type, g_mk[0].flags, g_mk[0].fx, g_mk[0].fy, ((const char **)0x011A0404)[g_mk[0].type] ? ((const char **)0x011A0404)[g_mk[0].type] : "-",
				(const char *)0x01075030);
	}
}

static void MapHitEvent(void *, void *)
{
	void *map = Page("Map");
	if (!map) return;
	float hx = GetF(map, "_hx", -1), hy = GetF(map, "_hy", -1), r = GetF(map, "_hr", 0.01f);
	int best = -1;
	float bd = r * r;
	for (size_t i = 0; i < g_mk.size(); i++)
	{
		float dx = g_mk[i].fx - hx, dy = g_mk[i].fy - hy, dd = dx * dx + dy * dy;
		if (dd <= bd) { bd = dd; best = (int)i; }
	}
	// the player's own marker wins a tie (so it can always be picked to take it away)
	if (g_ownHas)
	{
		float dx = g_ownX - hx, dy = g_ownY - hy;
		if (dx * dx + dy * dy <= bd) best = -2;
	}
	SetF(map, "_hi", (float)best);
	void *hr = Kid(Kid(map, "Mw"), "Hr");
	if (best == -2)
	{
		SetS(map, "_hn", "YOUR MARKER");
		SetS(map, "_hk", "PLACED BY YOU");
		SetF(map, "_htr", 0);
		SetF(hr, "_fx", g_ownX);
		SetF(hr, "_fy", g_ownY);
		SetF(hr, "_has", 1);
		return;
	}
	if (best < 0)
	{
		SetF(hr, "_has", 0);
		return;
	}
	const Marker &m = g_mk[best];
	SetS(map, "_hn", m.name.empty() ? "UNNAMED" : m.name.c_str());
	SetS(map, "_hk", kKinds[m.type]);
	SetF(map, "_htr", (m.flags & 2) ? 1.0f : 0.0f);
	SetF(hr, "_fx", m.fx);
	SetF(hr, "_fy", m.fy);
	SetF(hr, "_has", 1);
}

static void TrackEvent(void *, void *)
{
	void *ov = OvumTile();
	uint8_t *pc = Player();
	if (!ov || !pc) return;
	uint32_t id = ((uint32_t)GetF(ov, "_qfh", 0) << 16) | ((uint32_t)GetF(ov, "_qfl", 0) & 0xFFFF);
	uint8_t *q = id ? (uint8_t *)((void *(__cdecl *)(uint32_t))0x004839C0)(id) : nullptr;
	if (id && (!q || q[4] != 0x47))
	{
		SetF(ov, "_qok", -1);
		Log("track: %08X is not a quest", id);
		return;
	}
	((void (__thiscall *)(void *, void *))0x009529D0)(pc, q);
	uint8_t *now = *(uint8_t **)(pc + 0x6B8);
	SetF(ov, "_qok", q ? 1.0f : 2.0f);
	Log("track: %08X -> active quest now %08X", id, now ? *(uint32_t *)(now + 0x0C) : 0);
}

// ---------------------------------------------------------------- fast travel and the player's own marker
// What the Pip-Boy's world map does (FNV 1.4.0.525, read in the decompiled game 2026-12-18):
//   0x0093D660 PlayerCharacter::IsFastTravelAllowed thiscall bool(pc) - shows the game's own "can't" message itself
//   0x00401000 FormHeap_Allocate cdecl(size) (xNVSE GameAPI.cpp; the game frees the request with FormHeap_Free)
//   0x00456540 FastTravelRequest constructor thiscall(req), 0x34 bytes, +0x30 = the map marker
//   0x0093BE30 PlayerCharacter::RequestPositionPlayer thiscall(pc, req) - queued; the main loop moves the player to the
//              marker's linked ref (else the marker), lets the time pass, brings the companions, frees req
//   0x00952E60 PlayerCharacter::PlaceMarker thiscall(pc, NiPoint3 by value, TESForm *world) - creates or moves +0x6F4
//   0x00952F90 PlayerCharacter::ClearMarker thiscall(pc)
static void TravelEvent(void *, void *)
{
	void *map = Page("Map");
	uint8_t *pc = Player();
	if (!map || !pc) return;
	int i = (int)GetF(map, "_ti", -1);
	if (i < 0 || i >= (int)g_mk.size() || !g_mk[i].ref)
	{
		SetF(map, "_tok", -1);
		Log("travel: no marker %d (page has %d)", i, (int)g_mk.size());
		return;
	}
	const Marker &m = g_mk[i];
	uint8_t *x = (uint8_t *)ExtraOf(m.ref, 0x2C);
	uint8_t *md = x ? *(uint8_t **)(x + 0x0C) : nullptr;
	if (!md || !(md[0x0C] & 2))
	{
		SetF(map, "_tok", -2);
		Log("travel: [%s] is not discovered", m.name.c_str());
		return;
	}
	// 0.48: the check the game's own map calls (0x00798026): Stewie's Tweaks can replace that call (ShowOff reads it too)
	uint32_t chk = 0x0093D660;
	uint8_t *site = (uint8_t *)0x00798026;
	if (site[0] == 0xE8) chk = (uint32_t)(site + 5) + *(uint32_t *)(site + 1);
	uint32_t ok = ((uint32_t (__thiscall *)(void *))chk)(pc) & 0xFF;
	if (!ok)
	{
		SetF(map, "_tok", 0);
		Log("travel: to [%s] - the game says not now (combat, too heavy, or no fast travel here)", m.name.c_str());
		return;
	}
	uint8_t *req = (uint8_t *)((void *(__cdecl *)(uint32_t))0x00401000)(0x34);
	if (!req)
	{
		SetF(map, "_tok", 0);
		Log("travel: no memory for the request");
		return;
	}
	((void *(__thiscall *)(void *))0x00456540)(req);
	*(uint8_t **)(req + 0x30) = m.ref;
	((void (__thiscall *)(void *, void *))0x0093BE30)(pc, req);
	SetF(map, "_tok", 1);
	Log("travel: to [%s] (marker %08X) requested", m.name.c_str(), *(uint32_t *)(m.ref + 0x0C));
}

static void MarkEvent(void *, void *)
{
	void *map = Page("Map");
	uint8_t *pc = Player();
	if (!map || !pc) return;
	int op = (int)GetF(map, "_mkop", 0);
	SetF(map, "_mok", 0);
	if (op == 2)
	{
		((void (__thiscall *)(void *))0x00952F90)(pc);
		g_ownHas = false;
		SetF(map, "_mok", 2);
		SetF(map, "_own", 0);
		Log("mark: removed (placed ref now %p)", (void *)OwnMarker(pc));
		return;
	}
	float fx = GetF(map, "_mkx", -1), fy = GetF(map, "_mky", -1);
	if (GetF(map, "_lm", 0) == 1)
	{
		// 0.30: on the local map (outside): the place in the 5 x 5 frame
		if (op != 1 || !g_lfOk || g_lf.inside || !g_lf.world || fx < 0 || fx > 1 || fy < 0 || fy > 1)
		{
			Log("mark: not placed on the local map (op %d, frame %d, %s, at %.4f %.4f)", op, g_lfOk ? 1 : 0,
				g_lf.inside ? "inside" : "outside", fx, fy);
			return;
		}
		float lx = g_lf.west + fx * 20480.0f, ly = g_lf.north - fy * 20480.0f;
		((void (__thiscall *)(void *, float, float, float, void *))0x00952E60)(pc, lx, ly, 0.0f, g_lf.world);
		uint8_t *lr = OwnMarker(pc);
		if (!lr || RefWorld(lr) != g_lf.world)
		{
			Log("mark: PlaceMarker at %.0f %.0f left no marker in this world (ref %p)", lx, ly, (void *)lr);
			return;
		}
		LocalXY(g_lf, *(float *)(lr + 0x30), *(float *)(lr + 0x34), g_ownX, g_ownY);
		g_ownHas = true;
		SetF(map, "_mfx", g_ownX);
		SetF(map, "_mfy", g_ownY);
		SetF(map, "_own", 1);
		SetF(map, "_mok", 1);
		Log("mark: placed on the local map at %.0f %.0f (%.4f %.4f), ref %08X", lx, ly, g_ownX, g_ownY, *(uint32_t *)(lr + 0x0C));
		return;
	}
	uint8_t *root = g_lastRoot;
	Dims d;
	if (op != 1 || !root || !RootDims(root, d) || fx < 0 || fx > 1 || fy < 0 || fy > 1)
	{
		Log("mark: not placed (op %d, map %p, at %.4f %.4f)", op, (void *)root, fx, fy);
		return;
	}
	float x, y;
	MapUnfrac(root, d, fx, fy, x, y);
	// a NiPoint3 by value = three floats on the stack, x first
	((void (__thiscall *)(void *, float, float, float, void *))0x00952E60)(pc, x, y, 0.0f, root);
	uint8_t *ref = OwnMarker(pc);
	uint8_t *w = RefWorld(ref);
	if (!ref || !w || RootMapWorld(w) != root)
	{
		Log("mark: PlaceMarker at %.0f %.0f left no marker on this map (ref %p, world %p)", x, y, (void *)ref, (void *)w);
		return;
	}
	MapFrac(w, d, *(float *)(ref + 0x30), *(float *)(ref + 0x34), g_ownX, g_ownY);
	g_ownHas = true;
	SetF(map, "_mfx", g_ownX);
	SetF(map, "_mfy", g_ownY);
	SetF(map, "_own", 1);
	SetF(map, "_mok", 1);
	Log("mark: placed in [%s] at %.0f %.0f (map %.4f %.4f, asked %.4f %.4f), ref %08X", StrOf(w + 0x1C), *(float *)(ref + 0x30),
		*(float *)(ref + 0x34), g_ownX, g_ownY, fx, fy, *(uint32_t *)(ref + 0x0C));
}

// ---------------------------------------------------------------- player preview camera
// NiAVObject (JIP netimmerse.h): name +0x08, parent +0x18, flags +0x30, local transform +0x34 (rotate 3x3 row-major,
// translate +0x58, scale +0x64), world transform +0x68 (rotate, translate +0x8C, scale +0x98); NiNode children
// NiTArray +0x9C (data +0xA0, capacity UInt16 +0xA4). Player third-person root = *(player +0x64) +0x14 (JIP GetNifBlock).
// Gamebryo maps v' = R * v, so a matrix column is where that local axis points.
static int g_pvAxis = 0;	// the variant OvPvA uses (OVUM trait _pvax)
static bool g_pvSwap = false;	// PvAim showed the third-person body / hid the first-person arms for one render
static uint8_t *g_pvRoot = nullptr, *g_pvFp = nullptr;
static uint32_t g_pvRootFlags = 0, g_pvFpFlags = 0;
static void *PvTile()
{
	// 0.12: the OVERALL page (OVUM/P/O) holds the preview traits; the probe's OVPV, then OVUM, only without it
	uint8_t *hud = *(uint8_t **)0x011D96C0;
	if (!hud) return nullptr;
	void *root = Child(*(void **)(hud + 4), "HSF_Root");
	void *ov = Kid(root, "OVUM");
	if (!ov) ov = Child(root, "OVUM");
	void *pg = Kid(Kid(ov, "P"), "O");
	if (pg)
	{
		// 0.24d: GetChildByName searches the whole tree, and the MAP page's marker tiles were named O as well: after a
		// MAP visit this found one of them, PvShot answered nothing and the picture stopped (Bald 12-19 23:2x, _pvin
		// stood still). MpBuild names them Ow now; only a tile with the Pv image under it counts as the OVERALL page.
		uint8_t *pic = (uint8_t *)Kid(pg, "Pv");
		if (pic && *(uint32_t *)pic == 0x0106F01C) return pg;
		static bool warned = false;
		if (!warned) Log("preview: OVUM/P/O by name is a tile without the Pv image (another tile named O?) - no picture");
		warned = true;
		return nullptr;
	}
	void *t = Child(root, "OVPV");
	return t ? t : ov;
}
static void PvMatrix(int variant, const float D[3], const float U[3], float M[3][3])
{
	// variant: which local axis looks (fwd) and which is up; the third column = cross product, kept right-handed
	static const int fw[4] = { 0, 0, 1, 2 }, upi[4] = { 1, 2, 2, 1 };
	static const float fs[4] = { 1, 1, 1, -1 };
	int f = fw[variant & 3], u = upi[variant & 3], k = 3 - f - u;
	float cf[3] = { D[0] * fs[variant & 3], D[1] * fs[variant & 3], D[2] * fs[variant & 3] }, cu[3] = { U[0], U[1], U[2] }, ck[3];
	// columns i, j in cyclic order give k = i x j
	const float *a = cf, *b = cu;
	float sign = 1;
	if (!((f + 1) % 3 == u)) sign = -1;	// (f, u) not cyclic: k = -(f x u)
	ck[0] = sign * (a[1] * b[2] - a[2] * b[1]);
	ck[1] = sign * (a[2] * b[0] - a[0] * b[2]);
	ck[2] = sign * (a[0] * b[1] - a[1] * b[0]);
	for (int r = 0; r < 3; r++)
	{
		M[r][f] = cf[r];
		M[r][u] = cu[r];
		M[r][k] = ck[r];
	}
}

// aim every OvPv<k> camera: dist in front of the player, h above the feet, side sideways (root space). 0.17: org /
// heading = in front of something else (the clone at org, facing heading), and no first-person swap.
static void PvAimAt(void *ov, float dist, float h, float side, const float *org = nullptr, float heading = 0)
{
	uint8_t *pc = Player();
	if (!ov || !pc) return;
	uint8_t *rs = *(uint8_t **)(pc + 0x64);
	uint8_t *root = rs ? *(uint8_t **)(rs + 0x14) : nullptr;
	int n = 0;
	bool lg = GetF(ov, "_pvlg", 0) == 1;
	if (!root)
	{
		SetF(ov, "_pvok", 0);
		if (lg) Log("preview: the player has no third-person root");
		return;
	}
	g_pvAxis = (int)GetF(ov, "_pvax", 0);
	float th = org ? heading : *(float *)(pc + 0x2C), sn = sinf(th), cs = cosf(th);
	// heading as a matrix (local +Y = forward = (sin, cos, 0), local +X = right = (cos, -sin, 0))
	float H[3][3] = { { cs, sn, 0 }, { -sn, cs, 0 }, { 0, 0, 1 } };
	float px = org ? org[0] : *(float *)(pc + 0x30), py = org ? org[1] : *(float *)(pc + 0x34), pz = org ? org[2] : *(float *)(pc + 0x38);
	// in the root's own space: in front (+Y), looking back (-Y), up +Z
	const float D[3] = { 0, -1, 0 }, U[3] = { 0, 0, 1 };
	uint16_t cap = *(uint16_t *)(root + 0xA4);
	uint8_t **kids = *(uint8_t ***)(root + 0xA0);
	for (int i = 0; kids && i < cap; i++)
	{
		uint8_t *o = kids[i];
		if (!o) continue;
		const char *nm = *(const char **)(o + 8);
		if (!nm || strncmp(nm, "OvPv", 4) != 0) continue;
		int v = nm[4] == 'A' ? g_pvAxis : nm[4] - '0';
		if (v < 0 || v > 3) continue;
		float M[3][3];
		PvMatrix(v, D, U, M);
		float *lr = (float *)(o + 0x34), *lt = (float *)(o + 0x58), *wr = (float *)(o + 0x68), *wt = (float *)(o + 0x8C);
		for (int r = 0; r < 3; r++)
			for (int c = 0; c < 3; c++)
			{
				lr[r * 3 + c] = M[r][c];
				wr[r * 3 + c] = H[r][0] * M[0][c] + H[r][1] * M[1][c] + H[r][2] * M[2][c];
			}
		lt[0] = side;
		lt[1] = dist;
		lt[2] = h;
		wt[0] = px + H[0][0] * side + H[0][1] * dist;
		wt[1] = py + H[1][0] * side + H[1][1] * dist;
		wt[2] = pz + h;
		n++;
		if (lg)
			Log("preview: %s variant %d at %.0f %.0f %.0f (player %.0f %.0f %.0f, heading %.1f), lens %.2f %.2f %.2f", nm, v,
				wt[0], wt[1], wt[2], px, py, pz, th * 57.29578f, wr[0 * 3 + (v == 2 ? 1 : v == 3 ? 2 : 0)],
				wr[1 * 3 + (v == 2 ? 1 : v == 3 ? 2 : 0)], wr[2 * 3 + (v == 2 ? 1 : v == 3 ? 2 : 0)]);
	}
	bool third = *(uint8_t *)(pc + 0x64A) != 0;
	SetF(ov, "_pvok", (float)n);
	SetF(ov, "_pv3", third ? 1.0f : 0.0f);
	if (!org && !third && GetF(ov, "_pvfp", 0) == 1 && !g_pvSwap)
	{
		// first person: NiAVObject flags +0x30 bit 0 = app culled. Body on, arms (player +0x694) off, for one render
		g_pvRoot = root;
		g_pvFp = *(uint8_t **)(pc + 0x694);
		g_pvRootFlags = *(uint32_t *)(root + 0x30);
		*(uint32_t *)(root + 0x30) &= ~1u;
		if (g_pvFp)
		{
			g_pvFpFlags = *(uint32_t *)(g_pvFp + 0x30);
			*(uint32_t *)(g_pvFp + 0x30) |= 1u;
		}
		g_pvSwap = true;
		if (lg) Log("preview: first person - body flags %08X (culled %d), arms %p shown for the render", g_pvRootFlags, g_pvRootFlags & 1, (void *)g_pvFp);
	}
	if (lg) SetF(ov, "_pvlg", 0);
}
static void PvAimEvent(void *, void *)
{
	void *ov = PvTile();
	if (ov) PvAimAt(ov, GetF(ov, "_pvd", 230), GetF(ov, "_pvh", 70), GetF(ov, "_pvx", 0));
}

static void PvPostEvent(void *, void *)
{
	if (!g_pvSwap) return;
	g_pvSwap = false;
	if (g_pvRoot) *(uint32_t *)(g_pvRoot + 0x30) = (*(uint32_t *)(g_pvRoot + 0x30) & ~1u) | (g_pvRootFlags & 1u);
	if (g_pvFp) *(uint32_t *)(g_pvFp + 0x30) = (*(uint32_t *)(g_pvFp + 0x30) & ~1u) | (g_pvFpFlags & 1u);
}

// ---------------------------------------------------------------- player picture: only the player (0.13)
// Bald 2026-12-18 21:25: JIP's ProjectExtraCamera drew the whole world behind the player - he wants only the character,
// sharper. The engine's own offscreen render, the same calls JIP LN's GenerateRenderedTexture makes (read as a
// reference): a render target from BSTextureManager [0x011F91A8] 0x00B6D170 (thiscall: 0, w, h, D3D format, 6 x 0),
// clear 0x00B6B8D0 (cdecl: 7 = colour / stencil / depth, target +8), cull 0x00B6BEE0 (cdecl: camera, scene, culler),
// draw 0x00B6C0D0 (cdecl: camera, accumulator, culler), end 0x00B6B790. The scene handed to the cull is the player's
// third-person root instead of the ShadowSceneNode [0x011F91C8], so nothing else is drawn; the renderer's background
// colour (NiDX9Renderer [0x011F4748] +0x5E0, ARGB) is ours for the render; ShadowSceneNode +0x130 (no light
// processing) is set meanwhile. The culler: BSCullingProcess 0x004A0EB0 (0xC8 bytes, +0x90 top cull mode 3 = ignore
// multibounds, +0xC4 accumulator) + BSShaderAccumulator 0x00B660D0 (0x63, 1, 0x2F7) right after it (+0x194 shadow
// scene, +0x16C bRenderDecals, +0x19C render mode 0), made once with NiAlloc 0x00AA13E0. fnv_decomp (Bald's PC): the
// cull is BSShaderUtil_AccumulateScene (any NiAVObject root), the draw SetRenderCamera uses only camera + accumulator,
// and VATS draws single actors the same way (FOVATSEffectManager_DrawSingleTarget 0x801450). The texture goes into the
// TileImage (vtable 0x0106F01C) +0x40 shader property +0x60, the render target's NiTexture is at +0x30.
static uint8_t *g_pvCull = nullptr;
static bool g_pvAf = true;	// PvAlphaFill on, its depth test (D3DCMP_GREATER: the body is in front of the clear depth)
static float g_pvAz = 1.0f;	// the quad's depth used (the renderer's depth clear, logged)
static DWORD g_pvZf = D3DCMP_GREATER;
static void RefRelease(void *o)
{
	if (o && InterlockedDecrement((volatile LONG *)((uint8_t *)o + 4)) <= 0)
		(*(void (__thiscall **)(void *))(*(uint8_t **)o + 4))(o);	// NiRefObject::DeleteThis
}
static void RefReplace(void **slot, void *o)
{
	void *old = *slot;
	if (old == o) return;
	if (o) InterlockedIncrement((volatile LONG *)((uint8_t *)o + 4));
	*slot = o;
	RefRelease(old);
}
static uint8_t *PvCuller()
{
	if (g_pvCull) return g_pvCull;
	uint8_t *ssn = *(uint8_t **)0x011F91C8;
	if (!ssn) return nullptr;
	uint8_t *mem = (uint8_t *)((void *(__cdecl *)(uint32_t))0x00AA13E0)(0xC8 + 0x280);
	if (!mem) return nullptr;
	memset(mem, 0, 0xC8 + 0x280);
	((void *(__thiscall *)(void *, uint32_t))0x004A0EB0)(mem, 0);
	uint8_t *acc = mem + 0xC8;
	((void *(__thiscall *)(void *, uint32_t, uint32_t, uint32_t))0x00B660D0)(acc, 0x63, 1, 0x2F7);
	*(uint32_t *)(acc + 4) = 2;	// never freed
	*(uint8_t **)(acc + 0x194) = ssn;
	*(uint8_t **)(mem + 0xC4) = acc;
	*(uint32_t *)(mem + 0x90) = 3;
	g_pvCull = mem;
	Log("preview: culler made at %p (accumulator %p, shadow scene %p)", (void *)mem, (void *)acc, (void *)ssn);
	return mem;
}
// 0.15: the see-through picture (0.14 test 2026-12-18 22:04): the body's own shaders leave the target's alpha at 0
// (only alpha-blended hair / fringe showed). So after the draw, quads of our own over the whole target write alpha 1
// wherever the body wrote depth, fixed function. Every device state is put back by a D3D state block (the engine's
// own state cache stays right). NiDX9Renderer +0x288 = IDirect3DDevice9 (JIP netimmerse.h).
// 0.16: 0.15 read the depth clear at +0x5E4 as 0.0 and its GREATER test passed nowhere. Now it needs no clear value:
// the body is where the stored depth is neither 0 nor 1 (cleared to one of them, standard or reversed depth). Quad 1 at
// z 0, test NOTEQUAL, marks stencil 1 (no colour); quad 2 at z 1, test NOTEQUAL and stencil EQUAL 1, writes alpha 1.
// Without a stencil buffer quad 2 alone runs (body = depth not 1: right for standard depth).
static int PvAlphaFill(float, DWORD)
{
	uint8_t *rnd = *(uint8_t **)0x011F4748;
	IDirect3DDevice9 *dev = rnd ? *(IDirect3DDevice9 **)(rnd + 0x288) : nullptr;
	if (!dev) return -1;
	IDirect3DStateBlock9 *sb = nullptr;
	if (FAILED(dev->CreateStateBlock(D3DSBT_ALL, &sb)) || !sb) return -2;
	D3DVIEWPORT9 vp;
	if (FAILED(dev->GetViewport(&vp))) { sb->Release(); return -3; }
	bool stencil = false;
	IDirect3DSurface9 *ds = nullptr;
	if (SUCCEEDED(dev->GetDepthStencilSurface(&ds)) && ds)
	{
		D3DSURFACE_DESC dd;
		if (SUCCEEDED(ds->GetDesc(&dd)))
			stencil = dd.Format == D3DFMT_D24S8 || dd.Format == D3DFMT_D24X4S4 || dd.Format == D3DFMT_D15S1 || dd.Format == D3DFMT_D24FS8;
		ds->Release();
	}
	dev->SetVertexShader(nullptr);
	dev->SetPixelShader(nullptr);
	dev->SetFVF(D3DFVF_XYZRHW | D3DFVF_DIFFUSE);
	dev->SetTexture(0, nullptr);
	dev->SetTextureStageState(0, D3DTSS_COLOROP, D3DTOP_SELECTARG1);
	dev->SetTextureStageState(0, D3DTSS_COLORARG1, D3DTA_DIFFUSE);
	dev->SetTextureStageState(0, D3DTSS_ALPHAOP, D3DTOP_SELECTARG1);
	dev->SetTextureStageState(0, D3DTSS_ALPHAARG1, D3DTA_DIFFUSE);
	dev->SetTextureStageState(1, D3DTSS_COLOROP, D3DTOP_DISABLE);
	dev->SetTextureStageState(1, D3DTSS_ALPHAOP, D3DTOP_DISABLE);
	dev->SetRenderState(D3DRS_ZENABLE, D3DZB_TRUE);
	dev->SetRenderState(D3DRS_ZWRITEENABLE, FALSE);
	dev->SetRenderState(D3DRS_ZFUNC, D3DCMP_NOTEQUAL);
	dev->SetRenderState(D3DRS_ALPHABLENDENABLE, FALSE);
	dev->SetRenderState(D3DRS_SEPARATEALPHABLENDENABLE, FALSE);
	dev->SetRenderState(D3DRS_ALPHATESTENABLE, FALSE);
	dev->SetRenderState(D3DRS_CULLMODE, D3DCULL_NONE);
	dev->SetRenderState(D3DRS_FOGENABLE, FALSE);
	dev->SetRenderState(D3DRS_LIGHTING, FALSE);
	dev->SetRenderState(D3DRS_SCISSORTESTENABLE, FALSE);
	dev->SetRenderState(D3DRS_CLIPPING, FALSE);
	dev->SetRenderState(D3DRS_DEPTHBIAS, 0);
	dev->SetRenderState(D3DRS_SLOPESCALEDEPTHBIAS, 0);
	dev->SetRenderState(D3DRS_FILLMODE, D3DFILL_SOLID);
	dev->SetRenderState(D3DRS_TWOSIDEDSTENCILMODE, FALSE);
	struct Vx { float x, y, z, w; DWORD c; };
	float x0 = (float)vp.X - 0.5f, y0 = (float)vp.Y - 0.5f, x1 = x0 + (float)vp.Width, y1 = y0 + (float)vp.Height;
	HRESULT hr = S_OK;
	if (stencil)
	{
		Vx v[4] = { { x0, y0, 0, 1, 0xFFFFFFFF }, { x1, y0, 0, 1, 0xFFFFFFFF }, { x0, y1, 0, 1, 0xFFFFFFFF }, { x1, y1, 0, 1, 0xFFFFFFFF } };
		dev->SetRenderState(D3DRS_COLORWRITEENABLE, 0);
		dev->SetRenderState(D3DRS_STENCILENABLE, TRUE);
		dev->SetRenderState(D3DRS_STENCILFUNC, D3DCMP_ALWAYS);
		dev->SetRenderState(D3DRS_STENCILREF, 1);
		dev->SetRenderState(D3DRS_STENCILMASK, 0xFF);
		dev->SetRenderState(D3DRS_STENCILWRITEMASK, 0xFF);
		dev->SetRenderState(D3DRS_STENCILFAIL, D3DSTENCILOP_KEEP);
		dev->SetRenderState(D3DRS_STENCILZFAIL, D3DSTENCILOP_ZERO);
		dev->SetRenderState(D3DRS_STENCILPASS, D3DSTENCILOP_REPLACE);
		hr = dev->DrawPrimitiveUP(D3DPT_TRIANGLESTRIP, 2, v, sizeof(Vx));
		dev->SetRenderState(D3DRS_STENCILFUNC, D3DCMP_EQUAL);
		dev->SetRenderState(D3DRS_STENCILZFAIL, D3DSTENCILOP_KEEP);
		dev->SetRenderState(D3DRS_STENCILPASS, D3DSTENCILOP_KEEP);
	}
	else dev->SetRenderState(D3DRS_STENCILENABLE, FALSE);
	dev->SetRenderState(D3DRS_COLORWRITEENABLE, D3DCOLORWRITEENABLE_ALPHA);
	Vx w[4] = { { x0, y0, 1, 1, 0xFFFFFFFF }, { x1, y0, 1, 1, 0xFFFFFFFF }, { x0, y1, 1, 1, 0xFFFFFFFF }, { x1, y1, 1, 1, 0xFFFFFFFF } };
	HRESULT hr2 = dev->DrawPrimitiveUP(D3DPT_TRIANGLESTRIP, 2, w, sizeof(Vx));
	sb->Apply();
	sb->Release();
	return FAILED(hr) || FAILED(hr2) ? -4 : stencil ? 2 : 1;
}
static int g_pvFill = 0;	// the last PvAlphaFill result (logged)
// 0.17: the room picture drawn INTO the render before the body (PreviewBackdrop=1): the picture is then opaque, the
// body needs no alpha at all, hair edges blend over the room. Our own fixed-function quad right after the clear (no
// depth test / write), the device put back by a D3D state block. The texture: textures\FORESKIN\Addons\OVUM\backdrop.dds
// (A8R8G8B8, made by tools/ovum/make_tex.py), read once with fopen (MO2's virtual folder answers it), D3DPOOL_MANAGED.
static std::string g_gameDir;
static IDirect3DTexture9 *g_pvBackTex = nullptr;
static bool g_pvBackTried = false;
static int g_pvBackOk = 0;	// last PvBackdrop result (logged)
static IDirect3DTexture9 *PvBackTex(IDirect3DDevice9 *dev)
{
	if (g_pvBackTex || g_pvBackTried) return g_pvBackTex;
	g_pvBackTried = true;
	std::string path = g_gameDir + "Data\\Textures\\FORESKIN\\Addons\\OVUM\\backdrop.dds";
	FILE *f = fopen(path.c_str(), "rb");
	if (!f) { Log("preview: no room picture %s", path.c_str()); return nullptr; }
	uint8_t hd[128];
	uint32_t w = 0, h = 0, bits = 0;
	if (fread(hd, 1, 128, f) == 128 && memcmp(hd, "DDS ", 4) == 0)
	{
		h = *(uint32_t *)(hd + 12);
		w = *(uint32_t *)(hd + 16);
		bits = *(uint32_t *)(hd + 88);
	}
	if (bits != 32 || w < 4 || h < 4 || w > 2048 || h > 2048)
	{
		fclose(f);
		Log("preview: room picture %s is not a 32-bit uncompressed DDS (%u x %u, %u bits)", path.c_str(), w, h, bits);
		return nullptr;
	}
	std::vector<uint8_t> px((size_t)w * h * 4);
	size_t got = fread(px.data(), 1, px.size(), f);
	fclose(f);
	if (got != px.size()) { Log("preview: room picture cut short (%u of %u bytes)", (unsigned)got, (unsigned)px.size()); return nullptr; }
	IDirect3DTexture9 *tex = nullptr;
	if (FAILED(dev->CreateTexture(w, h, 1, 0, D3DFMT_A8R8G8B8, D3DPOOL_MANAGED, &tex, nullptr)) || !tex)
	{
		Log("preview: CreateTexture for the room picture failed");
		return nullptr;
	}
	D3DLOCKED_RECT lr;
	if (FAILED(tex->LockRect(0, &lr, nullptr, 0))) { tex->Release(); Log("preview: LockRect failed"); return nullptr; }
	for (uint32_t y = 0; y < h; y++) memcpy((uint8_t *)lr.pBits + (size_t)y * lr.Pitch, px.data() + (size_t)y * w * 4, w * 4);
	tex->UnlockRect(0);
	g_pvBackTex = tex;
	Log("preview: room picture loaded, %u x %u", w, h);
	return tex;
}
static int PvBackdrop()
{
	uint8_t *rnd = *(uint8_t **)0x011F4748;
	IDirect3DDevice9 *dev = rnd ? *(IDirect3DDevice9 **)(rnd + 0x288) : nullptr;
	if (!dev) return -1;
	IDirect3DTexture9 *tex = PvBackTex(dev);
	if (!tex) return -5;
	IDirect3DStateBlock9 *sb = nullptr;
	if (FAILED(dev->CreateStateBlock(D3DSBT_ALL, &sb)) || !sb) return -2;
	D3DVIEWPORT9 vp;
	if (FAILED(dev->GetViewport(&vp))) { sb->Release(); return -3; }
	dev->SetVertexShader(nullptr);
	dev->SetPixelShader(nullptr);
	dev->SetFVF(D3DFVF_XYZRHW | D3DFVF_TEX1);
	dev->SetTexture(0, tex);
	dev->SetTexture(1, nullptr);
	dev->SetTextureStageState(0, D3DTSS_COLOROP, D3DTOP_SELECTARG1);
	dev->SetTextureStageState(0, D3DTSS_COLORARG1, D3DTA_TEXTURE);
	dev->SetTextureStageState(0, D3DTSS_ALPHAOP, D3DTOP_SELECTARG1);
	dev->SetTextureStageState(0, D3DTSS_ALPHAARG1, D3DTA_TEXTURE);
	dev->SetTextureStageState(0, D3DTSS_TEXCOORDINDEX, 0);
	dev->SetTextureStageState(0, D3DTSS_TEXTURETRANSFORMFLAGS, D3DTTFF_DISABLE);
	dev->SetTextureStageState(1, D3DTSS_COLOROP, D3DTOP_DISABLE);
	dev->SetTextureStageState(1, D3DTSS_ALPHAOP, D3DTOP_DISABLE);
	dev->SetSamplerState(0, D3DSAMP_MINFILTER, D3DTEXF_LINEAR);
	dev->SetSamplerState(0, D3DSAMP_MAGFILTER, D3DTEXF_LINEAR);
	dev->SetSamplerState(0, D3DSAMP_MIPFILTER, D3DTEXF_NONE);
	dev->SetSamplerState(0, D3DSAMP_ADDRESSU, D3DTADDRESS_CLAMP);
	dev->SetSamplerState(0, D3DSAMP_ADDRESSV, D3DTADDRESS_CLAMP);
	dev->SetSamplerState(0, D3DSAMP_SRGBTEXTURE, FALSE);
	dev->SetRenderState(D3DRS_SRGBWRITEENABLE, FALSE);
	dev->SetRenderState(D3DRS_ZENABLE, D3DZB_FALSE);
	dev->SetRenderState(D3DRS_ZWRITEENABLE, FALSE);
	dev->SetRenderState(D3DRS_STENCILENABLE, FALSE);
	dev->SetRenderState(D3DRS_COLORWRITEENABLE, 0xF);
	dev->SetRenderState(D3DRS_ALPHABLENDENABLE, FALSE);
	dev->SetRenderState(D3DRS_ALPHATESTENABLE, FALSE);
	dev->SetRenderState(D3DRS_CULLMODE, D3DCULL_NONE);
	dev->SetRenderState(D3DRS_FOGENABLE, FALSE);
	dev->SetRenderState(D3DRS_LIGHTING, FALSE);
	dev->SetRenderState(D3DRS_SCISSORTESTENABLE, FALSE);
	dev->SetRenderState(D3DRS_FILLMODE, D3DFILL_SOLID);
	struct Vt { float x, y, z, w, u, v; };
	float x0 = (float)vp.X - 0.5f, y0 = (float)vp.Y - 0.5f, x1 = x0 + (float)vp.Width, y1 = y0 + (float)vp.Height;
	Vt v[4] = { { x0, y0, 0.5f, 1, 0, 0 }, { x1, y0, 0.5f, 1, 1, 0 }, { x0, y1, 0.5f, 1, 0, 1 }, { x1, y1, 0.5f, 1, 1, 1 } };
	HRESULT hr = dev->DrawPrimitiveUP(D3DPT_TRIANGLESTRIP, 2, v, sizeof(Vt));
	sb->Apply();
	sb->Release();
	return SUCCEEDED(hr) ? 1 : -4;
}
static bool g_pvBk = false;	// draw the room picture into the render (trait _pvbk)
// 0.23 (Bald 2026-12-19 20:18 "let chatgpt hand the look"): the look tools' offline preview (tools/ovum/look/preview.py)
// shows the real player picture. Trait _pvdump n > 0 on O: the n-th render from now is also saved, once, as
// Data\Config\FORESKIN\Addons\OVUM\player_shot.tga (32-bit, top-left first; MO2 puts it in overwrite). Read back from
// our render target while it is still bound (GetRenderTarget 0 -> GetRenderTargetData into system memory); any
// failure is only logged.
static int g_pvDump = 0;
// 0.24: also the glass picture (glass_shot.tga); one writer for both
static int DumpSurface(IDirect3DDevice9 *dev, IDirect3DSurface9 *rs, const char *file, D3DSURFACE_DESC &d)
{
	IDirect3DSurface9 *sys = nullptr;
	int r = -3;
	if (SUCCEEDED(rs->GetDesc(&d)) && (d.Format == D3DFMT_A8R8G8B8 || d.Format == D3DFMT_X8R8G8B8) && d.MultiSampleType == D3DMULTISAMPLE_NONE
		&& SUCCEEDED(dev->CreateOffscreenPlainSurface(d.Width, d.Height, d.Format, D3DPOOL_SYSTEMMEM, &sys, nullptr)) && sys)
	{
		r = -4;
		D3DLOCKED_RECT lr;
		if (SUCCEEDED(dev->GetRenderTargetData(rs, sys)) && SUCCEEDED(sys->LockRect(&lr, nullptr, D3DLOCK_READONLY)))
		{
			std::string path = g_gameDir + "Data\\Config\\FORESKIN\\Addons\\OVUM\\" + file;
			FILE *f = fopen(path.c_str(), "wb");
			r = -5;
			if (f)
			{
				uint8_t hd[18] = { 0, 0, 2 };
				*(uint16_t *)(hd + 12) = (uint16_t)d.Width;
				*(uint16_t *)(hd + 14) = (uint16_t)d.Height;
				hd[16] = 32;
				hd[17] = 0x28;	// 8 alpha bits, rows top first
				fwrite(hd, 1, 18, f);
				std::vector<uint8_t> row((size_t)d.Width * 4);
				for (UINT y = 0; y < d.Height; y++)
				{
					memcpy(row.data(), (uint8_t *)lr.pBits + (size_t)y * lr.Pitch, row.size());
					if (d.Format == D3DFMT_X8R8G8B8)
						for (UINT x = 0; x < d.Width; x++) row[x * 4 + 3] = 255;
					fwrite(row.data(), 1, row.size(), f);
				}
				fclose(f);
				r = 1;
			}
			sys->UnlockRect();
		}
		sys->Release();
	}
	return r;
}
static int PvDump(int pw, int ph)
{
	uint8_t *rnd = *(uint8_t **)0x011F4748;
	IDirect3DDevice9 *dev = rnd ? *(IDirect3DDevice9 **)(rnd + 0x288) : nullptr;
	if (!dev) return -1;
	IDirect3DSurface9 *rs = nullptr;
	if (FAILED(dev->GetRenderTarget(0, &rs)) || !rs) return -2;
	D3DSURFACE_DESC d = {};
	int r = DumpSurface(dev, rs, "player_shot.tga", d);
	Log("preview: picture saved for the look tools - %d (1 = Data\\Config\\FORESKIN\\Addons\\OVUM\\player_shot.tga, below 0 = failed), %u x %u, format %u, render %d x %d",
		r, (unsigned)d.Width, (unsigned)d.Height, (unsigned)d.Format, pw, ph);
	rs->Release();
	return r;
}

// 0.47 (PreviewSize 0 = as sharp as the screen): the picture's render target is made with no depth buffer of its own
// (0xB6D170 flags 0) and draws with the one the device holds outside a render - the texture manager's, screen-sized.
// A target larger than that buffer draws nothing past its edge, so the picture stays within it: its size read with
// GetDesc, capped at 2048. When it cannot be read the old 1024 cap stays. The chosen cap is logged once.
static bool g_pvCapLogged = false;
static void PvDepthCap(int &capW, int &capH)
{
	uint8_t *rnd = *(uint8_t **)0x011F4748;
	IDirect3DDevice9 *dev = rnd ? *(IDirect3DDevice9 **)(rnd + 0x288) : nullptr;
	IDirect3DSurface9 *ds = nullptr;
	D3DSURFACE_DESC dd = {};
	bool ok = dev && SUCCEEDED(dev->GetDepthStencilSurface(&ds)) && ds && SUCCEEDED(ds->GetDesc(&dd)) && dd.Width >= 128 && dd.Height >= 128;
	if (ds) ds->Release();
	if (ok)
	{
		capW = dd.Width > 2048 ? 2048 : (int)dd.Width;
		capH = (dd.Height > 2048 ? 2048 : (int)dd.Height) & ~15;
	}
	if (!g_pvCapLogged)
	{
		g_pvCapLogged = true;
		if (ok) Log("preview: picture size cap %d x %d (depth buffer %u x %u, format %u)", capW, capH, (unsigned)dd.Width, (unsigned)dd.Height, (unsigned)dd.Format);
		else Log("preview: picture size cap %d x %d (the depth buffer could not be read)", capW, capH);
	}
}

static int PvRender(uint8_t *cam, uint8_t *scene, uint8_t *pic, int pw, int ph, uint32_t argb, bool alpha)
{
	uint8_t *cp = PvCuller(), *tm = *(uint8_t **)0x011F91A8, *rnd = *(uint8_t **)0x011F4748;
	if (!cp || !tm || !rnd) return -2;
	uint8_t *shp = *(uint8_t **)(pic + 0x40);
	if (!shp) return -3;
	typedef void *(__thiscall *GetRtFn)(void *, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
		uint32_t, uint32_t);
	uint8_t *rt = (uint8_t *)((GetRtFn)0x00B6D170)(tm, 0, pw, ph, alpha ? 21 : 22, 0, 0, 0, 0, 0, 0);
	if (!rt) return -4;
	InterlockedIncrement((volatile LONG *)(rt + 4));
	uint8_t *acc = *(uint8_t **)(cp + 0xC4), *ssn = *(uint8_t **)(acc + 0x194);
	uint8_t nlp = ssn ? *(ssn + 0x130) : 0;
	if (ssn) *(ssn + 0x130) = 1;
	*(uint32_t *)(acc + 0x19C) = 0;
	uint32_t bg0 = *(uint32_t *)(rnd + 0x5E0);
	*(uint32_t *)(rnd + 0x5E0) = argb;
	*(acc + 0x16C) = 0;	// bRenderDecals off (fnv_decomp: read by RenderBlendedDecals 0xB64E30; the Pip-Boy clears it too)
	((void (__cdecl *)(uint32_t, void *))0x00B6B8D0)(7, *(void **)(rt + 8));
	g_pvBackOk = g_pvBk ? PvBackdrop() : 0;
	((void (__cdecl *)(void *, void *, void *))0x00B6BEE0)(cam, scene, cp);
	((void (__cdecl *)(void *, void *, void *))0x00B6C0D0)(cam, acc, cp);
	g_pvAz = *(float *)(rnd + 0x5E4);	// NiDX9Renderer fDepthClear: what 0xB6B8D0 cleared the depth to
	g_pvFill = alpha && g_pvAf ? PvAlphaFill(g_pvAz, g_pvZf) : 0;
	if (g_pvDump) PvDump(pw, ph);
	((void (__cdecl *)())0x00B6B790)();
	if (ssn) *(ssn + 0x130) = nlp;
	*(uint32_t *)(rnd + 0x5E0) = bg0;
	RefReplace((void **)(shp + 0x60), *(void **)(rt + 0x30));
	RefRelease(rt);
	return 1;
}

// ---------------------------------------------------------------- 0.14: framing + studio light
// Bald 2026-12-18 21:37: the character fills the column (head ~5 %, feet ~86 %), lit like a studio portrait.
// Framing: the third-person skeleton's "Bip01 Head" (found by name; NiObject vtable +0x0C GetNiNode returns the object
// only for nodes, +0x18 GetNiGeometry only for geometry - JIP netimmerse.h, read as a reference) gives the height of
// the head over the root (both from the same skeleton, so a first-person body that is not moved still fits); the
// camera height and the frustum are worked out from it, the picture is w x h = aspect (_pvasp) x size.
// Light (fnv_decomp, Bald's PC): a geometry pass reads its lights at draw time; light 0 is directional - NiLight +0xC4
// dimmer, +0xC8 ambient (the shader's only ambient), +0xD4 diffuse, NiDirectionalLight +0xF0 the direction the light
// travels; ShadowSceneLight +0xD0 LOD dimmer, +0xF4 point light, +0xF8 its NiLight; the sun = [[ssn +0xE0] +0xF8];
// the float at 0x011F947C is a lowest ambient grey. So for our render only the sun becomes a warm key light from the
// camera's top left with a cool ambient; every byte is put back right after the render.
static float g_pvTop = 0;	// the smoothed head-top height (the camera does not breathe with the idle animation)
typedef void *(__thiscall *NiCastFn)(void *);
static uint8_t *PvNode(uint8_t *o, int slot) { return o ? (uint8_t *)((NiCastFn)(*(void ***)o)[slot])(o) : nullptr; }
static uint8_t *PvFind(uint8_t *n, const char *name, int depth)
{
	if (!n || depth > 48) return nullptr;
	const char *nm = *(const char **)(n + 8);
	if (nm && strcmp(nm, name) == 0) return n;
	if (!PvNode(n, 3)) return nullptr;
	uint16_t cap = *(uint16_t *)(n + 0xA4), cnt = *(uint16_t *)(n + 0xA6);
	if (cnt > cap) cnt = cap;
	uint8_t **kids = *(uint8_t ***)(n + 0xA0);
	for (int i = 0; kids && i < cnt; i++)
	{
		uint8_t *r = PvFind(kids[i], name, depth + 1);
		if (r) return r;
	}
	return nullptr;
}
// ---------------------------------------------------------------- 0.18: a copy of the player, made by us
// Bald 2026-12-19 17:50 "why cant we somehow copy the player". 0.17 called the engine's own Oblivion paper doll,
// PlayerCharacter::CloneInventory3D 0x950C20 (create = 1): it CRASHED on Bald's PC (18:18, BSSimpleList::AddTail
// 0x905820 with this = NULL, called from its idle-KF loop: the Oblivion MTIdle.KF list is never made in FNV). It also
// hangs the copy on pc +0x69C and an Animation on pc +0x6A0, which the game then reads (PlayerCharacter_GetAnimation
// 0x950A10 returns +0x6A0 first, MiddleHighProcess 0x928D90 makes +0x6A4 effects every frame while +0x69C is set).
// 0.18 does create's first half ourselves (fnv_decomp, RC 12-19 ~18:25) and keeps the copy in our own pointer only:
//   shadow flag [0x11FA00C] on (0x951900 get / 0x951910 set, cdecl), ProcessLists 0x11E0E80 FinishGeometryDecalEffects
//   0x974C30 + UpdateInterfaceTempEffects 0x974420 (0.0), bhkForceController_RemoveForce 0xCB9650 (cdecl) on the
//   reference's node (vtbl +0x1D0) and on the third-person 3D (0x950BB0 pc, false); the root's controllers taken off
//   (+0x0C, NiObjectNET::RemoveAllControllers 0xA5C050) around CloneObject 0xA5D2C0 (thiscall source, cloning process:
//   0x1C bytes, ctor 0x4AD050 (this, 1.0f), dtor 0x4AD270) and given back (setter 0xA5C000); then on the copy:
//   RemoveAllControllers, Animation_ClearControllersInterpolators 0x499160 (cdecl), RemoveProperty 0xA5B230 (0 =
//   alpha), UpdateProperties 0xA5A040, SetAlphaOnNode 0xB6BB30 (cdecl, 1.0), RecursiveReadyInventoryNode 0x951940
//   (thiscall pc, node: no controllers / collision, children shown), TESNPC::AttachHeadParts 0x6062E0 (thiscall npc =
//   0x7AF430 pc, refr, node), a new face fade node (NiAlloc 0x1C0, ctor 0x649680) handed to BSFaceGenNiNodeBiped /
//   BSFaceGenNiNodeSkinned (vtbl +0x104), UpdateAllChildrenMorphData 0x663050 (true) on the skinned one, refraction
//   off 0xB68770 (cdecl). Skipped: the Animation / idle KFs, the lights hand-off to the interface scene (0xB5F150), the
//   HighProcess +0x580 effect, pc +0x69C / +0x6A0. "ArrowBone" / "magicNode" (create removes their children) and
//   "HeadMeshForExport_FaceGenAndMorphs:0" (create hides it) are app-culled instead. Freed: 0x663050 (true) on both
//   face nodes, then our reference dropped. Every game thiscall goes through PvThis, which puts esp back whatever the
//   callee pops (argument counts come from the decompiler, not from the encrypted exe).
extern "C" uint32_t PvThis(void *fn, void *self, int n, const uint32_t *args);
__asm__(".section .text\n.globl _PvThis\n_PvThis:\n"
	"pushl %ebp\nmovl %esp, %ebp\npushl %esi\npushl %edi\npushl %ebx\n"
	"movl 16(%ebp), %ecx\nmovl 20(%ebp), %esi\n"
	"1:\ntestl %ecx, %ecx\njz 2f\ndecl %ecx\npushl (%esi,%ecx,4)\njmp 1b\n"
	"2:\nmovl 12(%ebp), %ecx\ncalll *8(%ebp)\n"
	"leal -12(%ebp), %esp\npopl %ebx\npopl %edi\npopl %esi\npopl %ebp\nret\n");
static uint32_t T0(uint32_t fn, void *s) { return PvThis((void *)fn, s, 0, nullptr); }
static uint32_t T1(uint32_t fn, void *s, uint32_t a) { return PvThis((void *)fn, s, 1, &a); }
static uint32_t T2(uint32_t fn, void *s, uint32_t a, uint32_t b) { uint32_t v[2] = { a, b }; return PvThis((void *)fn, s, 2, v); }
static uint32_t VT(void *o, int off) { return (*(uint32_t **)o)[off / 4]; }
static uint32_t FBits(float f) { uint32_t u; memcpy(&u, &f, 4); return u; }
static uint8_t *g_pvClone = nullptr, *g_pvClFrom = nullptr;
// 0.37c: the copy's Weapon bone and its in-hand local transform (rotate 3 x 3 +0x34, translate +0x58, scale +0x64)
static uint8_t *g_pvWpBone = nullptr;
static float g_pvWpT[13];	// our copy (one reference held) and the body it came from
static bool g_pvClLog = false;	// log the next copy's details
// 0.22: the copy's own Animation kept while it lives (MTIdle + the weapon's aim stance playing), its start time, and
// the copy the framing height belongs to
static uint8_t *g_pvAnim = nullptr, *g_pvTopCl = nullptr;
static LARGE_INTEGER g_pvAnimT0;
static uint8_t *PvFind(uint8_t *n, const char *name, int depth);
static void PvFree(const char *why)
{
	uint8_t *cl = g_pvClone, *an = g_pvAnim;
	g_pvClone = g_pvClFrom = g_pvAnim = g_pvTopCl = nullptr;
	g_pvWpBone = nullptr;
	// ~Animation 0x48FB50 stops every sequence (DeactivateAllSequences 0x48FEF0), removes the manager, releases the
	// root: first, while the copy still has our reference
	if (an) T1(0x00418D20, an, 1);
	if (!cl) return;
	const char *fn[2] = { "BSFaceGenNiNodeBiped", "BSFaceGenNiNodeSkinned" };
	for (int i = 0; i < 2; i++)
	{
		uint8_t *n = PvFind(cl, fn[i], 0);
		if (n && T0(VT(n, 0x0C), n)) T1(0x00663050, n, 1);
	}
	LONG rc = *(volatile LONG *)(cl + 4);
	RefRelease(cl);
	Log("preview: copy of the player freed (%s), it had %ld reference(s)%s", why, (long)rc, an ? ", its animation stopped" : "");
}
static void PvFreeEvent(void *, void *) { PvFree("OVERALL hidden"); }
// fnv_decomp (RC 12-19): CloneObject copies LOCAL transforms + flags only (NiAVObject::CopyMembers 0xA5AC90) - the
// copy's world transforms stay identity until updated. 0xA59C60 = vtable +0xA4 UpdateDownwardPass(data, 0) (+ the
// parent's upward pass: the copy has no parent). NiUpdateData (12 bytes, ctor 0x43D410): float time, bool
// updateControllers, bool multiThreaded, 3 x 0.
struct PvUpd { float t; uint8_t ctl, mt, b6, b7, b8, pad[3]; };
static void PvClUpdate(uint8_t *cl, float t = 0.0f, bool ctl = false)
{
	PvUpd d = { t, (uint8_t)(ctl ? 1 : 0), 0, 0, 0, 0, { 0, 0, 0 } };
	T1(0x00A59C60, cl, (uint32_t)&d);
}
static uint8_t *PvMakeCopy(uint8_t *pc)
{
	uint8_t shadow = ((uint8_t (__cdecl *)())0x00951900)();
	((void (__cdecl *)(uint32_t))0x00951910)(1);
	T0(0x00974C30, (void *)0x011E0E80);
	T1(0x00974420, (void *)0x011E0E80, FBits(0.0f));
	void *refNode = (void *)T0(VT(pc, 0x1D0), pc);
	if (refNode) ((void (__cdecl *)(void *))0x00CB9650)(refNode);
	uint8_t *root = (uint8_t *)T1(0x00950BB0, pc, 0);
	uint8_t *node = nullptr;
	if (root)
	{
		((void (__cdecl *)(void *))0x00CB9650)(root);
		void *ctl = *(void **)(root + 0x0C);
		if (ctl) InterlockedIncrement((volatile LONG *)((uint8_t *)ctl + 4));
		T0(0x00A5C050, root);
		alignas(8) uint8_t cp[0x40];
		memset(cp, 0, sizeof(cp));
		T1(0x004AD050, cp, FBits(1.0f));
		uint8_t *obj = (uint8_t *)T1(0x00A5D2C0, root, (uint32_t)cp);
		T0(0x004AD270, cp);
		T1(0x00A5C000, root, (uint32_t)ctl);
		if (ctl) RefRelease(ctl);
		if (obj)
		{
			InterlockedIncrement((volatile LONG *)(obj + 4));
			node = (uint8_t *)T0(VT(obj, 0x0C), obj);
			if (!node) RefRelease(obj);
		}
		Log("preview: copy - CloneObject of %p gave %p (node %p), controllers %p given back (now %p)", (void *)root, (void *)obj,
			(void *)node, ctl, *(void **)(root + 0x0C));
	}
	if (node)
	{
		T0(0x00A5C050, node);
		((void (__cdecl *)(void *))0x00499160)(node);
		T1(0x00A5B230, node, 0);
		T0(0x00A5A040, node);
		((void (__cdecl *)(void *, float))0x00B6BB30)(node, 1.0f);
		T1(0x00951940, pc, (uint32_t)node);
		void *npc = (void *)T0(0x007AF430, pc);
		if (npc) T2(0x006062E0, npc, (uint32_t)pc, (uint32_t)node);
		uint8_t *fade = (uint8_t *)((void *(__cdecl *)(uint32_t))0x00AA13E0)(0x1C0);
		if (fade)
		{
			T0(0x00649680, fade);
			InterlockedIncrement((volatile LONG *)(fade + 4));
			const char *fn[2] = { "BSFaceGenNiNodeBiped", "BSFaceGenNiNodeSkinned" };
			for (int i = 0; i < 2; i++)
			{
				uint8_t *n = PvFind(node, fn[i], 0);
				if (!n || !T0(VT(n, 0x0C), n)) continue;
				T1(VT(n, 0x104), n, (uint32_t)fade);
				if (i == 1) T1(0x00663050, n, 1);
			}
			RefRelease(fade);
		}
		((void (__cdecl *)(void *, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))0x00B68770)(node, 0, FBits(0.0f), 0, FBits(0.0f), 0);
		const char *hide[3] = { "ArrowBone", "magicNode", "HeadMeshForExport_FaceGenAndMorphs:0" };
		for (int i = 0; i < 3; i++)
		{
			uint8_t *n = PvFind(node, hide[i], 0);
			if (n) *(uint32_t *)(n + 0x30) |= 1u;
		}
	}
	((void (__cdecl *)(uint32_t))0x00951910)(shadow);
	return node;
}
// ---------------------------------------------------------------- 0.19: a fixed pose for the copy
// Bald 2026-12-19 19:07: the copy should stand in the idle stance of the weapon in hand, turned a little to the
// viewer's right, whatever the player was doing (running, jumping). fnv_decomp (RC 12-19 ~19:30): an Animation
// (0x13C bytes from FormHeap 0x401000, ctor 0x48F810) Init 0x48FFD0 (anim, BSSimpleList<char*> *files, root, actor,
// activate) makes its own NiControllerManager on the root, loads each KF (group from the file name), and with activate
// samples group 0 (MTIdle) once - it touches nothing of the actor. The list (8-byte nodes {item, next}, strings) must be
// game heap: Init frees it. TESObjectREFR_BuildKFFileList 0x566970 (refr, 12 = every weapon) gives the player's own KF
// list (Meshes-relative paths, only files that exist): we keep MTIdle.KF, <WPN>Idle.KF and <WPN>Equip.KF of the
// player's skeleton folder and free the rest. Then: the Equip group's TESAnimGroup (sequence 0x48F7F0, +0x30 =
// "prn:" parent name) says which node holds a drawn weapon: the copy's "Weapon" bone is moved there (vtbl +0xDC
// AttachChild, it leaves its old parent - a holstered weapon is in the copy, on the holster node); the <WPN>Idle group
// (map [anim +0xDC] GetAt 0x49C390, vtbl +0x10 GetSequenceAtIndex(-1), Activate 0xA34F20, Update with controllers,
// vtbl +0x8C Deactivate - 0.37c: was +0x88, see PvPose) is sampled once; the Animation is deleted (0x418D20, 1): the bones keep the pose. Weapon:
// Actor_GetCurrentWeapon 0x8A1710, type char +0xF4, weaponGroups int[14] at 0x0118A838 (group 1..11 = H2H 1HM 2HM 1HP
// 2HR 2HA 2HH 2HL 1GT 1MD 1LM).
// 0.20 (Bald 19:31: "hold the weapon up, ready stand"; RC read the 0.19 log + Fallout - Meshes.bsa + fnv_decomp): FNV has
// NO <WPN>Idle.KF - group (wg << 8) | 0 falls back to plain Idle (ResolveAnimGroup 0x495740), so 0.19 stood in MTIdle
// with the gun hanging. The weapon-drawn stance is <WPN>Aim.KF (group 0x11, weapon raised and shouldered; AimUp 0x12 /
// AimDown 0x13 are small pitch layers we do not load), iron sights <WPN>AimIS.KF (0x14). Both carry a "Weapon" node
// track (plus Bip01 L / R Hand), so the gun's place in the hand comes from the KF. The Equip group's TESAnimGroup +0x30
// read NULL at runtime (2hrequip / 1hpequip text keys say "prn: Bip01 R Hand", 2hrholster "prn: Bip01 Spine2"), so the
// parent falls back to "Bip01 R Hand". Stance (_pvpose): 1 = Aim (ready), 2 = AimIS, 3 = relaxed (MTIdle only).
// 0.21 (0.20 log: "weapon aim group 0411 has no sequence"; RC fnv_decomp): Init's AddModel 0x490500 QUEUES every KF but
// group types 0 / 23 / 224 when ShouldQueueAnimations 0x490E60 says so - true for any root that is not the player's
// own 1st / 3rd person node: the map gets an empty entry, the KF waits on anim +0x104 for Animation_Update (which we
// avoid). So only MTIdle goes through Init's list; Aim / Equip are bound right after: LoadKF 0x4471C0 thiscall(model
// loader [0x011C3B3C], Meshes-relative path) -> KFModel, AddModel(anim, model, queue false) makes the sequence, binds it
// and adds it to the manager - the same calls Init makes, the dtor 0x418D20 cleans them up with the rest.
static bool PvBindKF(uint8_t *anim, const char *path, const char *what)
{
	void *ldr = *(void **)0x011C3B3C;
	uint8_t *m = ldr && path ? (uint8_t *)T1(0x004471C0, ldr, (uint32_t)path) : nullptr;
	bool ok = m && (T2(0x00490500, anim, (uint32_t)m, 0) & 0xFF) != 0;
	Log("preview: pose - %s %s: model %p, bound %d", what, path ? path : "-", (void *)m, ok ? 1 : 0);
	return ok;
}
static uint32_t TN(uint32_t fn, void *s, std::initializer_list<uint32_t> a)
{
	uint32_t v[8];
	int n = 0;
	for (uint32_t x : a) if (n < 8) v[n++] = x;
	return PvThis((void *)fn, s, n, v);
}
static void *GameAlloc(uint32_t n) { return ((void *(__cdecl *)(uint32_t))0x00401000)(n); }
static void GameFree(void *p) { if (p) ((void (__cdecl *)(void *))0x00401030)(p); }
static const char *BaseName(const char *p)
{
	const char *b = p;
	for (const char *q = p; *q; q++) if (*q == '\\' || *q == '/') b = q + 1;
	return b;
}
static bool PvSample(uint8_t *anim, uint8_t *node, uint16_t code, const char *what)
{
	uint8_t *map = *(uint8_t **)(anim + 0xDC), *sb = nullptr;
	if (!map || !(TN(0x0049C390, map, { code, (uint32_t)&sb }) & 0xFF) || !sb) { Log("preview: pose - no %s group %04X", what, code); return false; }
	uint8_t *seq = (uint8_t *)T1(VT(sb, 0x10), sb, 0xFFFFFFFF);
	if (!seq) { Log("preview: pose - %s group %04X has no sequence", what, code); return false; }
	bool on = (TN(0x00A34F20, seq, { 100, 1, FBits(1.0f), FBits(0.0f), 0, 0 }) & 0xFF) != 0;
	PvUpd d = { 0.0f, 1, 0, 0, 0, 0, { 0, 0, 0 } };
	T1(0x00A59C60, node, (uint32_t)&d);
	if (on) TN(VT(seq, 0x8C), seq, { FBits(0.0f), 0 });
	Log("preview: pose - %s group %04X sampled (activate %d)", what, code, on ? 1 : 0);
	return on;
}
// 0.22 (Bald 20:04 "can we make it move, like breath, do the idle anim"): the sequences stay active and looping, the
// Animation is kept (g_pvAnim) and every render updates the copy with controllers at the seconds since it was made
// (PvClone). fnv_decomp + the KFs (RC 12-19 20:15): the game activates a group with priority 0 (ActivateControllerSequence
// 0x47AAB0); AttachInterpolators 0xA30900 uses each KF block's own priority (the passed one only for 0xFF blocks), and
// the highest priority per bone gets the full weight. mtidle.kf ("Idle", 4 s loop) is all 10; 2hraim.kf ("Aim", 3 s
// loop) is 25 legs / 30 spine-head / 35 arms / 45 fingers + Weapon, so Aim drives the whole body with its own motion and
// MTIdle adds the face (HeadAnims blinking), pauldrons and the rest Aim lacks - the game's own layering. The first
// update after Activate(startOver) is local time 0 whatever t (offset -INF -> -t), later ones play on (loop wraps);
// t must not go backwards. Text-key effects only run in Animation_Update (not called).
static uint8_t *PvSeq(uint8_t *anim, uint16_t code)
{
	uint8_t *map = *(uint8_t **)(anim + 0xDC), *sb = nullptr;
	if (!map || !(TN(0x0049C390, map, { code, (uint32_t)&sb }) & 0xFF) || !sb) return nullptr;
	return (uint8_t *)T1(VT(sb, 0x10), sb, 0xFFFFFFFF);
}
static uint8_t *PvStart(uint8_t *anim, uint16_t code, int prio, const char *what)
{
	uint8_t *seq = PvSeq(anim, code);
	bool on = seq && (TN(0x00A34F20, seq, { (uint32_t)(prio & 0xFF), 1, FBits(1.0f), FBits(0.0f), 0, 0 }) & 0xFF) != 0;
	Log("preview: pose - %s group %04X %s (priority %d)", what, code, on ? "playing" : seq ? "did not start" : "has no sequence", prio);
	return on ? seq : nullptr;
}
static uint8_t *PvPose(uint8_t *pc, uint8_t *node, int stance, bool live)
{
	static const int kGroups[14] = { 1, 2, 3, 4, 4, 5, 6, 5, 7, 8, 9, 10, 11, 9 };
	static const char *kPfx[12] = { "", "H2H", "1HM", "2HM", "1HP", "2HR", "2HA", "2HH", "2HL", "1GT", "1MD", "1LM" };
	uint8_t *wp = (uint8_t *)T0(0x008A1710, pc);
	int type = wp ? *(int8_t *)(wp + 0xF4) : -1, wg = 0;
	if (type >= 0 && type < 14)
	{
		wg = ((int *)0x0118A838)[type];
		if (wg < 1 || wg > 11) { Log("preview: pose - weaponGroups[%d] reads %d, using %d", type, wg, kGroups[type]); wg = kGroups[type]; }
	}
	const char *mp = (const char *)T0(0x005715D0, pc);
	char dir[200] = "";
	if (mp && strlen(mp) < 190)
	{
		strcpy(dir, mp);
		char *b = (char *)BaseName(dir);
		if (b > dir) b[-1] = 0; else dir[0] = 0;
	}
	char want[3][48];
	snprintf(want[0], 48, "mtidle.kf");
	static const char *kStance[4] = { "", "aim", "aimis", "" };
	if (stance < 1 || stance > 3) stance = 1;
	uint16_t pose = (uint16_t)((wg << 8) | (stance == 2 ? 0x14 : 0x11));
	snprintf(want[1], 48, "%s%s.kf", stance == 3 ? "-" : kPfx[wg], kStance[stance]);
	snprintf(want[2], 48, "%sequip.kf", kPfx[wg]);
	for (int i = 1; i < 3; i++) for (char *c = want[i]; *c; c++) *c = (char)tolower((unsigned char)*c);
	// the player's own KF list, kept: the three files in the skeleton's folder (any folder if none there)
	uint8_t *all = (uint8_t *)T1(0x00566970, pc, 12);
	char *pick[3] = { nullptr, nullptr, nullptr };
	int count = 0;
	size_t dl = strlen(dir);
	for (int pass = 0; pass < 2; pass++)
		for (uint8_t *n = all; n; n = *(uint8_t **)(n + 4))
		{
			char *s = *(char **)n;
			if (!s) continue;
			if (pass == 0) count++;
			char lb[64];
			const char *b = BaseName(s);
			if (strlen(b) >= sizeof(lb)) continue;
			int k = 0;
			for (; b[k]; k++) lb[k] = (char)tolower((unsigned char)b[k]);
			lb[k] = 0;
			bool inDir = dl && (size_t)(b - s) == dl + 1 && _strnicmp(s, dir, dl) == 0;
			for (int i = 0; i < 3; i++)
				if (!pick[i] && (i == 0 || wg) && strcmp(lb, want[i]) == 0 && (pass == 1 || inDir)) pick[i] = s;
		}
	Log("preview: pose - stance %d, weapon %p type %d group %d (%s), skeleton folder \"%s\", KF list %p with %d files: %s / %s / %s", stance, (void *)wp, type, wg,
		kPfx[wg], dir, (void *)all, count, pick[0] ? pick[0] : "-", pick[1] ? pick[1] : "-", pick[2] ? pick[2] : "-");
	// our list (game heap: Init frees it) holds only MTIdle; Aim / Equip stay ours (PvBindKF), the other strings and the
	// old list freed
	uint8_t *lst = nullptr;
	if (pick[0])
	{
		lst = (uint8_t *)GameAlloc(8);
		if (lst) memset(lst, 0, 8);
	}
	for (uint8_t *n = all; n; n = *(uint8_t **)(n + 4))
	{
		char *s = *(char **)n;
		if (!s) continue;
		if (s == pick[1] || s == pick[2]) { if (!lst) GameFree(s); }
		else if (lst && s == pick[0]) T1(0x00905820, lst, (uint32_t)&s);
		else GameFree(s);
		*(char **)n = nullptr;
	}
	if (all) T1(0x004702F0, all, 1);
	if (!lst) return nullptr;
	uint8_t *anim = (uint8_t *)GameAlloc(0x13C);
	if (!anim) { GameFree(lst); GameFree(pick[1]); GameFree(pick[2]); return nullptr; }
	memset(anim, 0, 0x13C);
	T0(0x0048F810, anim);
	bool ok = (TN(0x0048FFD0, anim, { (uint32_t)lst, (uint32_t)node, (uint32_t)pc, 1 }) & 0xFF) != 0;
	Log("preview: pose - Init %d (MTIdle sampled), manager %p, map %p", ok ? 1 : 0, *(void **)(anim + 0xD8), *(void **)(anim + 0xDC));
	bool up = ok && *(void **)(anim + 0xD8) && *(void **)(anim + 0xDC);
	bool eq = up && wg && pick[2] && PvBindKF(anim, pick[2], "equip");
	bool aim = up && wg && pick[1] && PvBindKF(anim, pick[1], "aim");
	GameFree(pick[1]);
	GameFree(pick[2]);
	if (eq)
	{
		// the drawn weapon's parent, from the Equip group's "prn:" text key
		uint8_t *map = *(uint8_t **)(anim + 0xDC), *sb = nullptr;
		uint16_t code = (uint16_t)((wg << 8) | 0x18);
		if (map && (TN(0x0049C390, map, { code, (uint32_t)&sb }) & 0xFF) && sb)
		{
			uint8_t *seq = (uint8_t *)T1(VT(sb, 0x10), sb, 0xFFFFFFFF);
			uint8_t *grp = seq ? (uint8_t *)T0(0x0048F7F0, seq) : nullptr;
			const char *prn = grp ? *(const char **)(grp + 0x30) : nullptr;
			if (!prn || !*prn) prn = "Bip01 R Hand";
			uint8_t *bone = PvFind(node, "Weapon", 0), *par = prn && *prn ? PvFind(node, prn, 0) : nullptr;
			uint8_t *old = bone ? *(uint8_t **)(bone + 0x18) : nullptr;
			if (bone && par && old != par && T0(VT(par, 0x0C), par))
			{
				InterlockedIncrement((volatile LONG *)(bone + 4));
				T2(VT(par, 0xDC), par, (uint32_t)bone, 1);
				RefRelease(bone);
			}
			Log("preview: pose - weapon parent \"%s\" (%p), Weapon bone %p moved from %p, now under %p", prn ? prn : "-", (void *)par, (void *)bone,
				(void *)old, bone ? *(void **)(bone + 0x18) : nullptr);
			// 0.37b (Bald 16:37: "when weapon put down, in overview, the weapon kind, put at side"): since O.V.U.M. 0.37 puts
			// the weapon away before opening, the copy is made with it holstered - the Weapon bone under "Bip01 Pelvis"
			// (1hpholster.kf "prn: Bip01 Pelvis") with the holster's LOCAL transform. Moved under the hand it kept that
			// offset: <WPN>Aim.KF has no Weapon track (1hpaim.kf: only Bip01 L / R Hand + "Prn: Bip01 R Hand"), so the gun
			// hung at the hip. The in-hand transform is the Equip group's Weapon track at its end (1hpequip.kf has one):
			// that group is sampled once at its last key (fnv_decomp GetEndKeyTime 0x508100 = m_fLastKeyTime) and
			// deactivated, before MTIdle / Aim start - drawn or holstered, the copy holds the weapon the same way.
			bool out = (T0(0x008A16D0, pc) & 0xFF) != 0;
			const char *from = old && *(const char **)(old + 8) ? *(const char **)(old + 8) : "-";
			int sampled = 0;
			float end = 0.0f;
			if (seq && bone && (TN(0x00A34F20, seq, { 100, 1, FBits(1.0f), FBits(0.0f), 0, 0 }) & 0xFF) != 0)
			{
				end = ((float (__thiscall *)(void *))0x00508100)(seq);
				if (end < 0.0f || end > 60.0f) end = 0.0f;
				PvUpd d0 = { 0.0f, 1, 0, 0, 0, 0, { 0, 0, 0 } };
				T1(0x00A59C60, node, (uint32_t)&d0);
				PvUpd d1 = { end > 0.01f ? end - 0.001f : end, 1, 0, 0, 0, 0, { 0, 0, 0 } };
				T1(0x00A59C60, node, (uint32_t)&d1);
				// 0.37c (Bald 16:46 "make the copy holding the weapon all the time instead of pull it when switch page"):
				// 0.37b called vtbl +0x88 to stop Equip, but that slot is not Deactivate - FalloutNV.exe vtables
				// BSAnimGroupSequence 0x101DE3C / NiControllerSequence 0x1096584: +0x88 = 0xACBB70 (the same in both, a
				// NiObject query), +0x8C = 0x4EFDC0 / 0xA35030 = Deactivate (fnv_decomp units.json
				// ?Deactivate@NiControllerSequence = 0xA35030). So Equip stayed active and replayed the draw from 0 with
				// the copy's live time on every new copy (each time OVERALL shows). +0x8C now, and its answer logged.
				sampled = (TN(VT(seq, 0x8C), seq, { FBits(0.0f), 0 }) & 0xFF) ? 1 : 2;
				// the in-hand transform kept and written before every update (PvClone): nothing can pull it away
				if (bone)
				{
					memcpy(g_pvWpT, bone + 0x34, sizeof(g_pvWpT));
					g_pvWpBone = bone;
				}
			}
			Log("preview: weapon in hand from %s (player weapon out %d) - Equip sampled at its end %d (1 = then stopped, 2 = stop refused) (%.2f s), Weapon bone local translate %.1f %.1f %.1f",
				from, out ? 1 : 0, sampled, (double)end, bone ? *(float *)(bone + 0x58) : 0.0f, bone ? *(float *)(bone + 0x5C) : 0.0f,
				bone ? *(float *)(bone + 0x60) : 0.0f);
		}
		else Log("preview: pose - no equip group %04X", code);
	}
	const char *aw = stance == 2 ? "weapon aim (iron sights)" : "weapon aim";
	if (live && up)
	{
		uint8_t *s0 = PvStart(anim, 0, 0, "MTIdle");
		uint8_t *s1 = aim ? PvStart(anim, pose, 0, aw) : nullptr;
		if (s0 || s1)
		{
			PvClUpdate(node, 0.0f, true);
			return anim;
		}
	}
	if (aim) PvSample(anim, node, pose, aw);
	T1(0x00418D20, anim, 1);
	return nullptr;
}

static uint8_t *PvClone(uint8_t *pc, uint8_t *root, int pose, float turn, bool live)
{
	if (g_pvClone && root != g_pvClFrom) PvFree("body rebuilt");
	uint8_t *cl = g_pvClone;
	if (!cl)
	{
		LARGE_INTEGER f, t0, t1;
		QueryPerformanceFrequency(&f);
		QueryPerformanceCounter(&t0);
		cl = PvMakeCopy(pc);
		if (cl && pose > 0) g_pvAnim = PvPose(pc, cl, pose, live);
		QueryPerformanceCounter(&g_pvAnimT0);
		QueryPerformanceCounter(&t1);
		g_pvClone = cl;
		g_pvClFrom = cl ? root : nullptr;
		g_pvClLog = true;
		Log("preview: copy of the player made - %p from the body %p, %.2f ms, slots +0x69C %p +0x6A0 %p (not ours)", (void *)cl,
			(void *)root, (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)f.QuadPart, *(void **)(pc + 0x69C), *(void **)(pc + 0x6A0));
		if (!cl) return nullptr;
	}
	// placed at 0 0 0 facing +Y turned by _pvturn degrees to the viewer's right (the camera looks along -Y: its right is
	// -X, so the heading is negative), app cull off (a first-person body's copy has it on)
	float *lr = (float *)(cl + 0x34), *lt = (float *)(cl + 0x58);
	uint32_t fl = *(uint32_t *)(cl + 0x30);
	if (g_pvClLog)
		Log("preview: copy as made - flags %08X, local rotate %.2f %.2f %.2f / %.2f %.2f %.2f / %.2f %.2f %.2f, translate %.1f %.1f %.1f, scale %.2f, %u children, references %ld",
			fl, lr[0], lr[1], lr[2], lr[3], lr[4], lr[5], lr[6], lr[7], lr[8], lt[0], lt[1], lt[2], *(float *)(cl + 0x64),
			(unsigned)*(uint16_t *)(cl + 0xA6), (long)*(volatile LONG *)(cl + 4));
	float hh = -turn * 0.017453293f, hs = sinf(hh), hc = cosf(hh);
	const float R[9] = { hc, hs, 0, -hs, hc, 0, 0, 0, 1 };
	memcpy(lr, R, sizeof(R));
	lt[0] = lt[1] = lt[2] = 0;
	*(uint32_t *)(cl + 0x30) = fl & ~1u;
	float at = 0.0f;
	if (g_pvAnim)
	{
		LARGE_INTEGER f, n;
		QueryPerformanceFrequency(&f);
		QueryPerformanceCounter(&n);
		at = (float)((double)(n.QuadPart - g_pvAnimT0.QuadPart) / (double)f.QuadPart);
	}
	if (g_pvWpBone) memcpy(g_pvWpBone + 0x34, g_pvWpT, sizeof(g_pvWpT));
	PvClUpdate(cl, at, g_pvAnim != nullptr);
	if (g_pvClLog)
	{
		uint8_t *hd = PvFind(cl, "Bip01 Head", 0);
		Log("preview: copy placed - flags %08X, world translate %.1f %.1f %.1f, head bone %p at %.1f %.1f %.1f", *(uint32_t *)(cl + 0x30),
			*(float *)(cl + 0x8C), *(float *)(cl + 0x90), *(float *)(cl + 0x94), (void *)hd, hd ? *(float *)(hd + 0x8C) : 0.0f,
			hd ? *(float *)(hd + 0x90) : 0.0f, hd ? *(float *)(hd + 0x94) : 0.0f);
		g_pvClLog = false;
	}
	return cl;
}

struct PvKeep { uint8_t *p; int n; uint8_t b[0x40]; };
static void Keep(PvKeep &k, uint8_t *p, int n) { k.p = p; k.n = n; if (p) memcpy(k.b, p, n); }
static void Back(PvKeep &k) { if (k.p) memcpy(k.p, k.b, k.n); k.p = nullptr; }

//   OVUM:PvShot   0.13: aim the cameras (as PvAim), then draw ONLY the player (camera OvPvA) into OVUM/P/O/Pv, then put
//                 the first-person flags back (as PvPost). Traits on O: _pvfov true vertical field of view in degrees,
//                 _pvpx picture height (pixels, 128..the depth buffer, at most 2048; 0.47), _pvbg background r * 65536 + g * 256 + b, _pvba its alpha
//                 (255 = solid, 0 = see-through: a texture with alpha). 0.14: _pvasp width / height of the picture,
//                 _pvauto 1 = frame by the head (_pvtop / _pvbot the head top / the feet as 0..1 of the height, _pvhr
//                 units over the head bone; _pvd the distance, the fov follows), _pvlit 1 = studio light (_pvamb
//                 ambient grey, _pvkey key light). 0.15: _pvaf 1 = see-through picture gets alpha 1 on the body. Out: _pvok cameras aimed, _pvr 1 drawn (0 no
//                 camera, -1 no picture tile, -2..-4 engine parts missing), _pvms milliseconds, _pvfv the fov used.
static void PvShotEvent(void *, void *)
{
	void *ov = PvTile();
	uint8_t *pc = Player();
	if (ov) SetF(ov, "_pvin", GetF(ov, "_pvin", 0) + 1);	// 0.24c: proof the handler ran (OvPv logs it after a miss)
	if (!ov || !pc) return;
	bool lg = GetF(ov, "_pvlg", 0) == 1;
	uint8_t *pic = (uint8_t *)Kid(ov, "Pv");
	if (!pic || *(uint32_t *)pic != 0x0106F01C)
	{
		SetF(ov, "_pvok", 0);
		SetF(ov, "_pvr", -1);
		if (lg) Log("preview: no picture tile OVUM/P/O/Pv");
		return;
	}
	uint8_t *rs = *(uint8_t **)(pc + 0x64);
	uint8_t *root = rs ? *(uint8_t **)(rs + 0x14) : nullptr;
	// 0.17: _pvcl 1 = draw the copy of the player (PvClone) instead of the live body; it stands at its own world
	// translate facing +Y (heading 0), lit by the interface shadow scene's sun. No copy: the live body as before.
	// 0.19: _pvpose = the copy's stance (PvPose; 0.20: 0 = the pose of the moment, 1 = weapon up ready, 2 = iron sights,
	// 3 = relaxed), _pvturn degrees to the right
	// 0.22: _pvanim 1 = the copy keeps playing its stance (breathing), 0 = one frame
	uint8_t *cl = root && GetF(ov, "_pvcl", 0) == 1 ? PvClone(pc, root, (int)GetF(ov, "_pvpose", 0), GetF(ov, "_pvturn", 0), GetF(ov, "_pvanim", 0) == 1) : nullptr;
	uint8_t *body = cl ? cl : root;
	float *corg = cl ? (float *)(cl + 0x8C) : nullptr;
	float fov = GetF(ov, "_pvfov", 40), dist = GetF(ov, "_pvd", 200), h = GetF(ov, "_pvh", 64), side = GetF(ov, "_pvx", 0);
	if (fov < 5) fov = 5;
	if (fov > 120) fov = 120;
	if (dist < 40) dist = 40;
	float asp = GetF(ov, "_pvasp", 1);
	if (asp < 0.25f || asp > 4.0f) asp = 1;
	float t = tanf(fov * 0.5f * 0.017453293f), btop = 0;
	uint8_t *head = nullptr;
	if (body && GetF(ov, "_pvauto", 0) == 1 && (head = PvFind(body, "Bip01 Head", 0)) != nullptr)
	{
		float top = *(float *)(head + 0x8C + 8) - *(float *)(body + 0x8C + 8) + GetF(ov, "_pvhr", 16);
		if (top >= 30 && top <= 400)
		{
			// 0.22: a copy's framing is fixed when it is made (it breathes, the camera does not)
			bool fresh = cl && g_pvTopCl != cl;
			if (cl && !fresh && g_pvTop > 0) top = g_pvTop;
			g_pvTopCl = cl;
			g_pvTop = fresh || g_pvTop <= 0 || fabsf(top - g_pvTop) > 60 ? top : g_pvTop + (top - g_pvTop) * 0.2f;
			float ft = GetF(ov, "_pvtop", 0.05f), fb = GetF(ov, "_pvbot", 0.86f);
			if (ft < 0 || fb > 1 || fb - ft < 0.2f) { ft = 0.05f; fb = 0.86f; }
			float V = g_pvTop / (fb - ft);
			h = g_pvTop + ft * V - 0.5f * V;
			t = 0.5f * V / dist;
			btop = g_pvTop;
		}
		else if (lg) Log("preview: head %.0f over the root - not used", top);
	}
	PvAimAt(ov, dist, h, side, corg, 0);
	uint8_t *cam = nullptr;
	if (root)
	{
		uint16_t cap = *(uint16_t *)(root + 0xA4);
		uint8_t **kids = *(uint8_t ***)(root + 0xA0);
		for (int i = 0; kids && i < cap && !cam; i++)
		{
			const char *nm = kids[i] ? *(const char **)(kids[i] + 8) : nullptr;
			if (nm && strcmp(nm, "OvPvA") == 0) cam = kids[i];
		}
	}
	if (!cam)
	{
		PvPostEvent(nullptr, nullptr);
		SetF(ov, "_pvok", 0);
		SetF(ov, "_pvr", 0);
		if (lg) Log("preview: no camera OvPvA under the player's root");
		return;
	}
	float *fr = (float *)(cam + 0xDC);	// NiFrustum: left right top bottom near far, ortho +0x18
	fr[0] = -t * asp;
	fr[1] = t * asp;
	fr[2] = t;
	fr[3] = -t;
	fr[4] = 10.0f;
	fr[5] = dist * 3.0f + 400.0f;
	*(cam + 0xDC + 0x18) = 0;
	int px = (int)GetF(ov, "_pvpx", 1024);
	if (px < 128) px = 128;
	// the target shares the texture manager's depth buffer (CreateRenderTarget flags 0): keep it within that buffer
	// (0.47: its size read live, at most 2048; 1024 when it cannot be read - the cap of 0.13 .. 0.46)
	int capW = 1024, capH = 1024;
	PvDepthCap(capW, capH);
	if (px > capH) px = capH;
	px &= ~15;
	int pw = ((int)(px * asp + 8)) & ~15;
	if (pw < 64) pw = 64;
	if (pw > (capW & ~15)) pw = capW & ~15;
	uint32_t rgb = (uint32_t)GetF(ov, "_pvbg", 0) & 0xFFFFFF;
	int a = (int)GetF(ov, "_pvba", 255);
	if (a < 0) a = 0;
	if (a > 255) a = 255;

	// the studio light, for this render only. fnv_decomp (0.15 lookup): the lit pass's light 0 is ALWAYS the sun of the
	// accumulator's shadow scene ([acc +0x194] +0xE0, Lighting30ShaderProperty_GetRenderPasses 0xBB4740), whatever the
	// geometry's own light list holds (empty for a first-person body), read at draw time. So retuning that sun's NiLight
	// between the cull and the end of the draw lights only our picture. (0.14's rim on a borrowed point light: dropped.)
	PvKeep kSun, kDir, kSsl, kFloor;
	kSun.p = kDir.p = kSsl.p = kFloor.p = nullptr;
	// 0.17: the copy belongs to the interface shadow scene [0x011F91C8 + 4] (its sun is never the world's daylight)
	uint8_t *ssn = *(uint8_t **)(0x011F91C8 + (cl ? 4 : 0)), *cp0 = PvCuller();
	uint8_t *acc0 = cp0 ? *(uint8_t **)(cp0 + 0xC4) : nullptr;
	if (acc0 && ssn) *(uint8_t **)(acc0 + 0x194) = ssn;	// the world's (or the interface's) shadow scene now
	uint8_t *sunSsl = ssn ? *(uint8_t **)(ssn + 0xE0) : nullptr;
	uint8_t *sun = sunSsl ? *(uint8_t **)(sunSsl + 0xF8) : nullptr;
	bool lit = GetF(ov, "_pvlit", 0) == 1 && body && sun;
	if (lit)
	{
		float amb = GetF(ov, "_pvamb", 0.3f), key = GetF(ov, "_pvkey", 1.0f);
		float th = cl ? 0.0f : *(float *)(pc + 0x2C), sn = sinf(th), cs = cosf(th);
		float Hm[3][3] = { { cs, sn, 0 }, { -sn, cs, 0 }, { 0, 0, 1 } };
		if (btop <= 0) btop = h * 1.6f;
		// key: from the camera's top left (the player's right, in front, above) toward the chest
		float kp[3] = { side + 0.6f * dist, 0.8f * dist, h + 0.8f * dist }, ct[3] = { 0, 0, btop * 0.6f }, d[3], dw[3];
		for (int i = 0; i < 3; i++) d[i] = ct[i] - kp[i];
		float L = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
		for (int i = 0; i < 3; i++) d[i] /= L;
		for (int i = 0; i < 3; i++) dw[i] = Hm[i][0] * d[0] + Hm[i][1] * d[1] + Hm[i][2] * d[2];
		float *f = (float *)(sun + 0xC4), *o = (float *)(sun + 0xF0);
		if (lg)
			Log("preview: sun before - shadow scene %p (accumulator's %p), sun %p light %p, dimmer %.2f, ambient %.2f %.2f %.2f, diffuse %.2f %.2f %.2f, dir %.2f %.2f %.2f, LOD %.2f, floor %.2f",
				(void *)ssn, acc0 ? *(void **)(acc0 + 0x194) : nullptr, (void *)sunSsl, (void *)sun, f[0], f[1], f[2], f[3], f[4], f[5], f[6],
				o[0], o[1], o[2], *(float *)(sunSsl + 0xD0), *(float *)0x011F947C);
		Keep(kSun, sun + 0xC4, 0x28);
		Keep(kDir, sun + 0xF0, 12);
		Keep(kSsl, sunSsl + 0xD0, 4);
		f[0] = 1.0f;
		f[1] = amb * 0.95f; f[2] = amb * 0.98f; f[3] = amb * 1.05f;	// ambient, a little cool
		f[4] = key * 1.0f; f[5] = key * 0.95f; f[6] = key * 0.88f;	// key, a little warm
		memcpy(sun + 0xF0, dw, 12);
		*(float *)(sunSsl + 0xD0) = 1.0f;
		Keep(kFloor, (uint8_t *)0x011F947C, 4);
		if (*(float *)0x011F947C < amb) *(float *)0x011F947C = amb;
		if (lg)
			Log("preview: studio light - ambient %.2f, key %.2f, key dir %.2f %.2f %.2f (from the camera's top left)", amb, key, dw[0], dw[1], dw[2]);
	}
	else if (lg) Log("preview: own light off or no sun (shadow scene %p, sun %p)", (void *)ssn, (void *)sun);

	// see-through: alpha 1 where the body is (PvAlphaFill): _pvaf 1 on, _pvazf the depth test (D3DCMP, 5 = greater
	// than the quad at the renderer's own depth clear +0x5E4, i.e. in front of it)
	g_pvAf = GetF(ov, "_pvaf", 1) == 1;
	// 0.17: _pvbk 1 = the room picture drawn into the render first: an opaque picture, no alpha fill needed
	g_pvBk = GetF(ov, "_pvbk", 0) == 1;
	if (g_pvBk) a = 255;
	g_pvZf = (DWORD)GetF(ov, "_pvazf", 5);
	if (g_pvZf < 1 || g_pvZf > 8) g_pvZf = D3DCMP_GREATER;
	// 0.23: _pvdump n > 0 counts renders down; the one at 1 is saved for the look tools (PvDump)
	float dn = GetF(ov, "_pvdump", 0);
	g_pvDump = 0;
	if (dn >= 1)
	{
		g_pvDump = dn < 1.5f ? 1 : 0;
		SetF(ov, "_pvdump", dn - 1);
	}
	LARGE_INTEGER f, t0, t1;
	QueryPerformanceFrequency(&f);
	QueryPerformanceCounter(&t0);
	int r = PvRender(cam, body, pic, pw, px, ((uint32_t)a << 24) | rgb, a < 255);
	g_pvDump = 0;
	QueryPerformanceCounter(&t1);
	Back(kSun);
	Back(kDir);
	Back(kSsl);
	Back(kFloor);
	PvPostEvent(nullptr, nullptr);
	float ms = (float)((double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)f.QuadPart);
	float fv = 2.0f * atanf(t) * 57.29578f;
	SetF(ov, "_pvr", (float)r);
	SetF(ov, "_pvms", ms);
	SetF(ov, "_pvfv", fv);
	if (lg) Log("preview: only the player drawn - %s %p, %d x %d px, fov %.1f, camera %.0f up %.0f away, head top %.0f (%s), background %08X, room picture %d (1 = drawn, 0 = off, below 0 = failed), alpha fill %d (2 = depth + stencil, 1 = depth only; renderer depth clear %.4f, test %u), result %d, %.2f ms",
		cl ? "copy" : "live body", (void *)body, pw, px, fv, h, dist, btop, head ? "head bone" : "fixed", ((uint32_t)a << 24) | rgb, g_pvBackOk, g_pvFill, g_pvAz, (unsigned)g_pvZf, r, ms);
}

// ---------------------------------------------------------------- 0.24: the frosted glass (panel look tile P/Gl)
// Bald 2026-12-19 22:12 (EFT screenshot): "can she do the whole panel in glass? that kind of how eft do it". Menu tiles
// cannot blur what is behind them, so OVUM.dll does it: every frame while O.V.U.M. is open, right BEFORE the interface
// draws its menus, the current render target (world + image space, no HUD / menus) is copied to a quarter size
// (StretchRect, linear), halved _glr more times and doubled back up (a cheap smooth blur) into an engine render target
// whose NiTexture is the Gl image's texture (TileImage +0x40 shader property +0x60, as the player picture). Only GPU
// copies run per frame; nothing runs while O.V.U.M. is closed.
// Where (fnv_decomp, RC 2026-12-19 22:2x): Main_Swap 0x86FF70 draws the world (Main_DrawWorld 0x8706B0), the HUD menu
// 3D pass (Interface_DrawHUDMenu3D 0x709B40), then RenderOrFallback 0x7028B0 = InterfaceManager RenderMenu 0x713FB0 (all
// menus, HUDMainMenu with O.V.U.M. too), then 0xB6B730 (EndScene + Present). xNVSE's OnFramePresent runs at that last
// call (Hooks_Gameplay.cpp: WriteRelCall 0x87055E): too late, the menus are drawn. So the one rel32 call to 0x7028B0
// inside Main_Swap is found by scanning and pointed at GlThunk, which runs GlFrame and jumps on to the old target with
// the stack untouched. Not found exactly once = no glass (logged with what was found). Vegas Shaders' DXVK / DLSS: the
// target's size and format are logged at the first frame (DLSS upscales before the menus, RC: NvrDlssHelper.log).
// OVUM:Glass (Open.gek): P trait _glreq 1 = O.V.U.M. opened (bind, the copies start), 0 = closed (they stop).
// P trait _glok 1 = a picture is in Gl (the look shows Gl with visible = P's _glok). Gl trait _glr = blur steps 1..6.
// P trait _gldump 1 = save the first blurred picture once as Data\Config\FORESKIN\Addons\OVUM\glass_shot.tga (preview).
extern "C" { uint32_t g_glNext = 0x007028B0; void GlFrame(); void GlThunk(); }
__asm__(".section .text\n.globl _GlThunk\n_GlThunk:\n"
	"pushal\npushfl\ncall _GlFrame\npopfl\npopal\n"
	"jmp *_g_glNext\n");
static bool g_glHook = false, g_glOk = false, g_glLogged = false, g_glNoted = false, g_glErr = false;
static void *g_glOv = nullptr, *g_glP = nullptr, *g_glTile = nullptr;	// OVUM, OVUM/P, P/Gl while open (OVUM:Glass)
static uint8_t *g_glRt = nullptr;			// the engine render target (BSRenderedTexture), our reference
static IDirect3DSurface9 *g_glDst = nullptr;		// its D3D surface = blur level 0
static IDirect3DTexture9 *g_glTex[8] = {};
static IDirect3DSurface9 *g_glLv[8] = {};		// levels 1..6 (half each)
static IDirect3DSurface9 *g_glFull = nullptr;		// a full-size copy when the target is multisampled
static UINT g_glW = 0, g_glH = 0;
static int g_glLevels = 3, g_glDump = 0, g_glMade = 0, g_glRebind = 0;
static IDirect3DDevice9 *Device()
{
	uint8_t *rnd = *(uint8_t **)0x011F4748;
	return rnd ? *(IDirect3DDevice9 **)(rnd + 0x288) : nullptr;
}
// what this plugin made in D3D's default pool itself: a device reset (alt-tab in exclusive fullscreen) fails while any
// of it lives. The engine looks after its own render target (g_glRt).
static void GlRaw()
{
	for (int i = 0; i < 8; i++)
	{
		if (g_glLv[i]) g_glLv[i]->Release();
		if (g_glTex[i]) g_glTex[i]->Release();
		g_glLv[i] = nullptr;
		g_glTex[i] = nullptr;
	}
	if (g_glFull) g_glFull->Release();
	if (g_glDst) g_glDst->Release();
	g_glFull = g_glDst = nullptr;
	g_glMade = 0;
}
static void GlRelease()
{
	GlRaw();
	RefRelease(g_glRt);
	g_glRt = nullptr;
	g_glW = g_glH = 0;
}
typedef HRESULT(__stdcall *ResetFn)(IDirect3DDevice9 *, D3DPRESENT_PARAMETERS *);
static ResetFn g_glReset = nullptr;
static HRESULT __stdcall GlHookReset(IDirect3DDevice9 *dev, D3DPRESENT_PARAMETERS *pp)
{
	if (g_glDst) Log("glass: device reset - our surfaces let go");
	GlRaw();
	return g_glReset(dev, pp);
}
// 0.48: once, at the first open (FORESKIN.dll hooks the same slot for its editor; each calls the one before it)
static void GlHookDevice(IDirect3DDevice9 *dev)
{
	if (g_glReset) return;
	void **vt = *(void ***)dev;
	DWORD old = 0;
	if (!VirtualProtect(&vt[16], sizeof(void *), PAGE_EXECUTE_READWRITE, &old)) return;
	g_glReset = (ResetFn)vt[16];
	vt[16] = (void *)&GlHookReset;
	VirtualProtect(&vt[16], sizeof(void *), old, &old);
}
// the D3D surface of the engine's render target (g_glRt), as blur level 0
static bool GlSurface(IDirect3DDevice9 *dev, UINT w, UINT h)
{
	((void (__cdecl *)(uint32_t, void *))0x00B6B8D0)(7, *(void **)(g_glRt + 8));
	dev->GetRenderTarget(0, &g_glDst);
	((void (__cdecl *)())0x00B6B790)();
	D3DSURFACE_DESC dd = {};
	if (g_glDst) g_glDst->GetDesc(&dd);
	if (g_glDst && dd.Width == w && dd.Height == h) return true;
	Log("glass: the render target's surface is %p %u x %u, want %u x %u - not shown", (void *)g_glDst, dd.Width, dd.Height, w, h);
	return false;
}
static void GlFree(const char *why)
{
	g_glOv = g_glP = g_glTile = nullptr;
	if (g_glRt || g_glDst) Log("glass: freed (%s)", why);
	GlRelease();
	g_glOk = false;
}
// the call to RenderOrFallback inside Main_Swap -> GlThunk (main thread, at plugin load)
static void GlInstall()
{
	uint8_t *a = (uint8_t *)0x0086FF70, *e = (uint8_t *)0x00870800;
	uint8_t *hit = nullptr;
	int n = 0;
	for (uint8_t *p = a; p < e; p++)
		if (p[0] == 0xE8 && (uint32_t)(p + 5 + *(int32_t *)(p + 1)) == 0x007028B0)
		{
			hit = p;
			n++;
		}
	if (n != 1)
	{
		Log("glass: OFF - %d calls to 0x7028B0 in Main_Swap (want 1); calls after Interface_DrawHUDMenu3D 0x709B40:", n);
		for (uint8_t *p = a; p < e; p++)
			if (p[0] == 0xE8 && (uint32_t)(p + 5 + *(int32_t *)(p + 1)) == 0x00709B40)
			{
				int k = 0;
				for (uint8_t *q = p + 5; q < p + 0x60 && k < 4; q++)
					if (q[0] == 0xE8)
					{
						Log("glass:   %p call %08X", (void *)q, (unsigned)(uint32_t)(q + 5 + *(int32_t *)(q + 1)));
						k++;
					}
			}
		return;
	}
	DWORD old = 0;
	if (!VirtualProtect(hit, 5, PAGE_EXECUTE_READWRITE, &old))
	{
		Log("glass: OFF - VirtualProtect failed at %p", (void *)hit);
		return;
	}
	*(int32_t *)(hit + 1) = (int32_t)((uint8_t *)GlThunk - (hit + 5));
	VirtualProtect(hit, 5, old, &old);
	FlushInstructionCache(GetCurrentProcess(), hit, 5);
	g_glHook = true;
	Log("glass: the call to RenderOrFallback at %p now goes through OVUM.dll", (void *)hit);
}
static bool GlLevels(IDirect3DDevice9 *dev, UINT w, UINT h)
{
	if (g_glMade >= g_glLevels) return true;
	for (int i = 1; i <= g_glLevels; i++)
	{
		if (g_glLv[i]) continue;
		UINT lw = w >> i, lh = h >> i;
		if (lw < 4) lw = 4;
		if (lh < 4) lh = 4;
		HRESULT hr = dev->CreateTexture(lw, lh, 1, D3DUSAGE_RENDERTARGET, D3DFMT_X8R8G8B8, D3DPOOL_DEFAULT, &g_glTex[i], nullptr);
		if (FAILED(hr) || !g_glTex[i] || FAILED(g_glTex[i]->GetSurfaceLevel(0, &g_glLv[i])))
		{
			Log("glass: blur level %d (%u x %u) could not be made (%08X)", i, lw, lh, (unsigned)hr);
			return false;
		}
	}
	g_glMade = g_glLevels;
	return true;
}
extern "C" void GlFrame()
{
	if (g_glTile && !g_glDst && g_glOk && g_glP)
	{
		// the device was reset with the panel open: the plain panel until it is opened again
		SetF(g_glP, "_glok", 0);
		g_glOk = false;
	}
	if (!g_glTile || !g_glDst) return;
	if (!g_glOv || GetF(g_glOv, "_on", 0) != 1) return;	// closed some other way: no copies
	IDirect3DDevice9 *dev = Device();
	if (!dev) return;
	// 0.24b: Bald's first open showed Gl white (its own white.dds), later opens the glass. Gl is hidden until _glok goes
	// 1 and the tile can drop the texture put into it meanwhile (the player picture is put in at every render, so it
	// never showed this): put it back whenever Gl's shader property holds anything else (a pointer compare a frame)
	uint8_t *gshp = *(uint8_t **)((uint8_t *)g_glTile + 0x40);
	void *gtex = g_glRt ? *(void **)(g_glRt + 0x30) : nullptr;
	if (gshp && gtex && *(void **)(gshp + 0x60) != gtex)
	{
		if (g_glRebind < 6)
			Log("glass: Gl held texture %p (shader property %p), not the glass %p - put back (%d)", *(void **)(gshp + 0x60),
				(void *)gshp, gtex, g_glRebind + 1);
		g_glRebind++;
		RefReplace((void **)(gshp + 0x60), gtex);
	}
	IDirect3DSurface9 *src = nullptr;
	if (FAILED(dev->GetRenderTarget(0, &src)) || !src) return;
	D3DSURFACE_DESC sd = {};
	src->GetDesc(&sd);
	if (!g_glLogged)
	{
		IDirect3DSurface9 *bb = nullptr;
		dev->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &bb);
		D3DSURFACE_DESC bd = {};
		if (bb) bb->GetDesc(&bd);
		Log("glass: first frame - target %p %u x %u format %u msaa %u, back buffer %p %u x %u format %u msaa %u, glass %u x %u, %d steps",
			(void *)src, sd.Width, sd.Height, (unsigned)sd.Format, (unsigned)sd.MultiSampleType, (void *)bb, bd.Width, bd.Height,
			(unsigned)bd.Format, (unsigned)bd.MultiSampleType, g_glW, g_glH, g_glLevels);
		if (bb) bb->Release();
		g_glLogged = true;
	}
	HRESULT hr = S_OK;
	IDirect3DSurface9 *from = src;
	if (sd.MultiSampleType != D3DMULTISAMPLE_NONE)
	{
		if (!g_glFull)
			hr = dev->CreateRenderTarget(sd.Width, sd.Height, sd.Format, D3DMULTISAMPLE_NONE, 0, FALSE, &g_glFull, nullptr);
		if (g_glFull) hr = dev->StretchRect(src, nullptr, g_glFull, nullptr, D3DTEXF_NONE);
		from = g_glFull;
	}
	if (SUCCEEDED(hr) && from) hr = dev->StretchRect(from, nullptr, g_glDst, nullptr, D3DTEXF_LINEAR);
	if (SUCCEEDED(hr) && GlLevels(dev, g_glW, g_glH))
	{
		for (int i = 1; i <= g_glLevels && SUCCEEDED(hr); i++)
			hr = dev->StretchRect(i == 1 ? g_glDst : g_glLv[i - 1], nullptr, g_glLv[i], nullptr, D3DTEXF_LINEAR);
		for (int i = g_glLevels - 1; i >= 0 && SUCCEEDED(hr); i--)
			hr = dev->StretchRect(g_glLv[i + 1], nullptr, i == 0 ? g_glDst : g_glLv[i], nullptr, D3DTEXF_LINEAR);
	}
	src->Release();
	if (FAILED(hr))
	{
		if (!g_glErr) Log("glass: a copy failed (%08X) - target %u x %u format %u msaa %u; glass stays as it is", (unsigned)hr,
			sd.Width, sd.Height, (unsigned)sd.Format, (unsigned)sd.MultiSampleType);
		g_glErr = true;
		return;
	}
	if (!g_glOk && g_glP)
	{
		SetF(g_glP, "_glok", 1);
		g_glOk = true;
	}
	if (g_glDump)
	{
		D3DSURFACE_DESC d = {};
		int r = DumpSurface(dev, g_glDst, "glass_shot.tga", d);
		Log("glass: picture saved for the look tools - %d (1 = Data\\Config\\FORESKIN\\Addons\\OVUM\\glass_shot.tga), %u x %u",
			r, d.Width, d.Height);
		g_glDump = 0;
	}
}
// OVUM:Glass (script time, from Open.gek): P/_glreq 1 = opened: find Gl, make / keep the render target, put its texture
// into Gl; 0 = closed: the per-frame copies stop (the texture stays until a load)
// ---------------------------------------------------------------- 0.38: S.P.E.C.I.A.L. by source (OVUM:Special)
// Bald 12-20 17:25 (ChatGPT's spec): each Sv/Q row gets _base _gear _chem _other _pen _total. No script command gives
// an active effect's applied magnitude with its source kind (JIP GetTempEffects: timed ones only, magnitude of the
// form; GetActiveEffects: the spells, no magnitudes), so the player's own list is walked here. fnv_decomp:
//   Actor +0x94 MagicTarget (ActorValueOwner at +0xA4, as Actor_GetMaxCarryWeight reads it), vtbl +0x08
//   GetActiveEffectList -> BSSimpleList<ActiveEffect *> nodes {item, next};
//   ActiveEffect (ctor 0x803D30): +0x0C EffectItem *, +0x10 bool active (AdvanceEffect: conditions true and not
//   terminated), +0x1C magnitude (set from the effect item, negated by ValueModifierEffect::Finalize 0x82BD20 when the
//   base effect is detrimental to that actor value - so signed as applied), +0x2C spell type (4 ability, 6 enchantment
//   = an equipped object's object effect, 7 potion = AlchemyItem: chems, food, drink, 10 addiction ...);
//   EffectItem::GetAffectedActorValue 0x403EA0, EffectItem +0x14 EffectSetting, EffectSetting::GetArchetype 0x810FD0
//   (0 = value modifier). S.P.E.C.I.A.L. = actor values 5 (Strength) .. 11 (Luck).
// Out on Sv/Q<i>: _eg gear, _ec chems, _eo other (positive sums), _en penalties (negative sums, as a positive number);
// on Sv: _esig a signature of the list (count + sum of the counted magnitudes), _ecnt effects counted.
// 0.38b (Bald 12-20 17:39: traits count as base when choosing perks): every perk requirement on a S.P.E.C.I.A.L. in
// FalloutNV.esm (49), TaleOfTwoWastelands.esm (41), Fallout3.esm (13) and the NS plugins is GetPermanentActorValue
// (CTDA function 0x1EF; none use GetActorValue / GetBaseActorValue). Its condition function 0x59C680 calls
// ActorValueOwner slot 8, for the player 0x93AD60 = GetBaseActorValueF + modifier group 1 (0x94C4C0). Group 1 is
// written only by ForceActorValue (PlayerCharacter_PermanentModActorValueF 0x93B240 -> AlterModifier(1)), which
// ValueModifierEffect::ApplyActorValueModifier uses for the player when the spell type is 4 (ability), the active
// effect has no conditions (ActiveEffect::HasConditions 0x7DF210) and the base effect has flag 2 (recover,
// EffectSetting::IsFlagSet 0x403E60); everything else goes through ModActorValue (group 0, temporary: gear, chems,
// conditional abilities) or DamageActorValue. Such abilities (traits, implants, perk abilities) are what the perk
// check counts: _ep their positive sum (no longer in _eo), _enp their negative sum (also in _en).
// _elg 1: one line per S.P.E.C.I.A.L. effect (spell form id, name for abilities, type, counted by the perk check).
static uint8_t *FxForm(uint8_t *mi);
static void SpecialEvent(void *, void *)
{
	void *ov = OvumTile();
	void *sv = Kid(Kid(Kid(ov, "P"), "S"), "Sv");
	uint8_t *pc = Player();
	if (!sv || !pc) return;
	float g[7] = {}, c[7] = {}, o[7] = {}, n[7] = {}, ep[7] = {}, enp[7] = {};
	bool lg = GetF(sv, "_elg", 0) == 1;
	static const char *avn[7] = { "STR", "PER", "END", "CHA", "INT", "AGI", "LCK" };
	int cnt = 0, all = 0;
	float sig = 0;
	uint8_t *mt = pc + 0x94;
	uint8_t *lst = (uint8_t *)T0(VT(mt, 0x08), mt);
	for (uint8_t *nd = lst; nd && all < 4096; nd = *(uint8_t **)(nd + 4), all++)
	{
		uint8_t *ae = *(uint8_t **)nd;
		if (!ae || !*(uint8_t *)(ae + 0x10)) continue;
		uint8_t *ei = *(uint8_t **)(ae + 0x0C);
		uint8_t *es = ei ? *(uint8_t **)(ei + 0x14) : nullptr;
		if (!ei || !es || (int)T0(0x00810FD0, es) != 0) continue;
		int av = (int)T0(0x00403EA0, ei) - 5;
		if (av < 0 || av > 6) continue;
		float m = *(float *)(ae + 0x1C);
		int ty = *(int *)(ae + 0x2C);
		if (m != m || m == 0) continue;
		bool perm = ty == 4 && !(T0(0x007DF210, ae) & 0xFF) && (T1(0x00403E60, es, 2) & 0xFF);
		if (lg)
		{
			uint8_t *sp = *(uint8_t **)(ae + 0x08);
			const char *spn = nullptr;
			if (sp && ty == 4 && !IsBadReadPtr(sp, 0x20))
			{
				spn = *(const char **)(sp + 0x1C);
				if (spn && IsBadStringPtrA(spn, 64)) spn = nullptr;
			}
			uint8_t *sf = sp ? FxForm(sp) : nullptr;	// (sp + 0x0C is no form id: MagicItem has its effect list there)
			Log("special: %s %+.0f from %08X %s - type %d%s", avn[av], m, sf ? *(uint32_t *)(sf + 0x0C) : 0u,
				spn ? spn : "", ty, perm ? ", counted by perk requirements (permanent)" : "");
		}
		if (m < 0)
		{
			n[av] -= m;
			if (perm) enp[av] -= m;
		}
		else if (perm) ep[av] += m;
		else if (ty == 6) g[av] += m;
		else if (ty == 7) c[av] += m;
		else o[av] += m;
		cnt++;
		sig += m * (float)(av + 1) + (float)ty * 0.01f;
	}
	char nm[4] = { 'Q', '0', 0, 0 };
	for (int i = 0; i < 7; i++)
	{
		nm[1] = (char)('0' + i);
		void *q = Kid(sv, nm);
		// the Pip-Boy's own number: cut at the game's cap, so the parts below may add up to more (0.48)
		SetF(q, "_shw", (float)((AvIntFn)0x0066EF20)(pc + 0xA4, 5 + i));
		SetF(q, "_ok", 1);
		SetF(q, "_eg", g[i]);
		SetF(q, "_ec", c[i]);
		SetF(q, "_eo", o[i]);
		SetF(q, "_en", n[i]);
		SetF(q, "_ep", ep[i]);
		SetF(q, "_enp", enp[i]);
	}
	SetF(sv, "_esig", sig + (float)cnt * 1000.0f);
	SetF(sv, "_ecnt", (float)cnt);
	if (lg)
	{
		SetF(sv, "_elg", 0);
		Log("special: %d active effects, %d on S.P.E.C.I.A.L. - STR g%.0f c%.0f o%.0f -%.0f, PER g%.0f c%.0f o%.0f -%.0f, END g%.0f c%.0f o%.0f -%.0f, CHA g%.0f c%.0f o%.0f -%.0f, INT g%.0f c%.0f o%.0f -%.0f, AGI g%.0f c%.0f o%.0f -%.0f, LCK g%.0f c%.0f o%.0f -%.0f",
			all, cnt, g[0], c[0], o[0], n[0], g[1], c[1], o[1], n[1], g[2], c[2], o[2], n[2], g[3], c[3], o[3], n[3],
			g[4], c[4], o[4], n[4], g[5], c[5], o[5], n[5], g[6], c[6], o[6], n[6]);
		Log("special: counted by perk requirements (permanent abilities: traits, implants, perks) - STR +%.0f -%.0f, PER +%.0f -%.0f, END +%.0f -%.0f, CHA +%.0f -%.0f, INT +%.0f -%.0f, AGI +%.0f -%.0f, LCK +%.0f -%.0f",
			ep[0], enp[0], ep[1], enp[1], ep[2], enp[2], ep[3], enp[3], ep[4], enp[4], ep[5], enp[5], ep[6], enp[6]);
	}
}

// ---------------------------------------------------------------- 0.42: ACTIVE EFFECTS = the Pip-Boy's list (OVUM:Fx)
// Bald 12-20 20:00 ("need show what the effect is") / 20:01 (the Pip-Boy STATS > EFFECTS list "did show all effect").
// The HEALTH rows used to be FORESKIN's Fx channels (DxEffects.gek: JIP GetTempEffects + GetActiveEffects 2, name /
// icon / time only, 12 sources, abilities only when Effects.ini lists them). Now the list is built the way the game's
// own StatsMenu::UpdateActiveEffects 0x7DDF00 builds it (fnv_decomp fallout/interface/menus/statsmenu.cpp):
//   - the player's active effects (MagicTarget +0x94, vtbl +0x08 list, stop at the first empty node), each one kept
//     when ActiveEffect +0x10 (active) is set, its effect item is not the script-based one (EffectItem::
//     IsScriptBasedEffect 0x404730) and its base effect is no script effect (EffectSetting::IsScriptEffect 0x7DF1B0)
//     unless it has flag 0x2000;
//   - then added when (the effect item uses an actor value - EffectItem::IsActorValueUsed 0x403EE0 - that has an
//     abbreviation - ActorValue_GetActorValueAbbreviation 0x66EB00 - and (duration +0x20 != 0, or spell type +0x2C is
//     1 disease / 6 enchantment / 10 addiction, or 4 ability with conditions: flags +0x18 bit 0x80)), or the base
//     effect has flag 0x2000 (StatsMenu: a named effect);
//   - grouped by the spell's form (AddEffectToGroup 0x7E08A0: dynamic_cast<TESForm*>(ActiveEffect +0x08) - an
//     enchantment's group is the ENCH, named like the item), groups sorted by full name, case ignored (0x7E0480);
//   - in a group: flag 0x2000 effects as their base effect's name (sorted by name, once each), the others summed per
//     actor value ((int) magnitude +0x1C, 0x7E0A20; a new actor value goes to the FRONT of the list), shown as
//     "<abbreviation> %+d" when not 0, all joined with ", "; an ingestible with equip type 13 is named by the GMST at
//     0x11D1EF0 (the game's word for alcohol) instead of its own name.
// Ours on top (not in the Pip-Boy): the kind (WITHDRAWAL for addictions, GEAR / CHEM / FOOD / ALCOHOL / MEDICINE /
// DISEASE / ABILITY by source, else BUFF / HARMFUL; red when more of its values are negative than positive) and the
// time left of a timed group (longest of its effects: duration +0x20 - elapsed +0x04), hidden past 720 h: Enhanced
// Movement.esp's "Prone Bonus" (SPEL EMProneAbility 01045C36) is a spell of type 0 whose two effects last 259200000 s
// (3000 days) - its "permanent" - which FORESKIN's channel showed as 71999h.
// In (OVUM/P/H): _etop first list index on row E0, _ehov the hovered row (-1 none), _elg 1 = log the list once.
// Out: rows E0..En: _has, _k0.._k3, _cat (1 chem 2 medicine 3 food 4 alcohol 5 gear 6 ability 7 withdrawal 8 disease
// 0 other), _fid (the source's form id, 8 hex), texts Nm Kd T Fx (Fx = the effects line, cut to about 60 characters with "+N more"); H _ecnt (groups),
// _etop (clamped), _erows (rows the look has). Ed (the hover card): _on, texts N K, L0..L9 (one effect each, the
// actor value's full name), D (the base effects' descriptions, TESDescription::GetDescription 0x482E90, chunk DESC).
struct FxData { int av; int mag; };
struct FxGroup
{
	uint32_t fid = 0;
	uint8_t ftype = 0;
	uint8_t *form = nullptr;
	std::string name, sortName;
	std::vector<uint8_t *> named;		// base effects with flag 0x2000
	std::vector<FxData> data;		// front = the newest actor value
	std::vector<uint8_t *> settings;	// every base effect seen (the hover card's descriptions)
	bool type[11] = {};
	float left = -1;
	int equip = -1;
};
static bool FxRead(const void *p, size_t n) { return p && !IsBadReadPtr(p, n); }
static const char *FxStr(const char *s) { return s && !IsBadStringPtrA(s, 256) ? s : nullptr; }
static uint8_t *FxForm(uint8_t *mi)	// dynamic_cast<TESForm*>(MagicItem*): the complete object by its RTTI locator
{
	if (!FxRead(mi, 8)) return nullptr;
	uint8_t **vt = *(uint8_t ***)mi;
	if (!FxRead(vt - 1, 4)) return nullptr;
	uint8_t *col = vt[-1];
	if (!FxRead(col, 8)) return nullptr;
	uint8_t *f = mi - *(int *)(col + 4);
	if (!FxRead(f, 0x20)) return nullptr;
	uint8_t t = f[4];
	return t == 0x13 || t == 0x14 || t == 0x2F ? f : nullptr;	// ENCH, SPEL, ALCH
}
static const char *FxAbbr(int av) { return av >= 0 && av < 0x4D ? FxStr(((const char *(__cdecl *)(int))0x0066EB00)(av)) : nullptr; }
static const char *FxAvName(int av)
{
	uint8_t *info = av >= 0 && av < 0x4D ? ((uint8_t **)0x011D61C8)[av] : nullptr;
	const char *s = FxRead(info, 0x20) ? FxStr(*(const char **)(info + 0x1C)) : nullptr;
	return s && *s ? s : FxAbbr(av);
}
static const char *FxEsName(uint8_t *es) { return FxRead(es, 0x40) ? FxStr(*(const char **)(es + 0x3C)) : nullptr; }	// TESFullName +0x38
static std::string FxSafe(const std::string &s)	// no % in a tile string (the game reads it as a format code)
{
	std::string o;
	for (char c : s) { if (c == '%') o += " pct"; else o += c; }
	return o;
}
static void SetText(void *t, const std::string &s)
{
	if (t) ((SetStrFn)0x00A01350)(t, 0xFC4, s.empty() ? " " : FxSafe(s).c_str(), true);
}
static std::vector<FxGroup> g_fx;
static void FxBuild()
{
	g_fx.clear();
	uint8_t *pc = Player();
	if (!pc) return;
	uint8_t *mt = pc + 0x94;
	uint8_t *nd = (uint8_t *)T0(VT(mt, 0x08), mt);
	for (int n = 0; nd && n < 4096; nd = *(uint8_t **)(nd + 4), n++)
	{
		uint8_t *ae = *(uint8_t **)nd;
		if (!ae) break;
		if (!ae[0x10]) continue;
		uint8_t *ei = *(uint8_t **)(ae + 0x0C);
		uint8_t *es = ei ? *(uint8_t **)(ei + 0x14) : nullptr;
		if (!ei || !es) continue;
		if (T0(0x00404730, ei) & 0xFF) continue;
		bool named = (T1(0x00403E60, es, 0x2000) & 0xFF) != 0;
		if ((T0(0x007DF1B0, es) & 0xFF) && !named) continue;
		int ty = *(int *)(ae + 0x2C);
		float dur = *(float *)(ae + 0x20);
		bool cond = (*(uint32_t *)(ae + 0x18) & 0x80) != 0;
		int av = (T0(0x00403EE0, ei) & 0xFF) ? (int)T0(0x00403EA0, ei) : -1;
		bool keep = av >= 0 && FxAbbr(av) && (dur != 0 || ty == 1 || ty == 6 || ty == 10 || (ty == 4 && cond));
		if (!keep && !named) continue;
		uint8_t *form = FxForm(*(uint8_t **)(ae + 0x08));
		if (!form) continue;
		uint32_t fid = *(uint32_t *)(form + 0x0C);
		FxGroup *g = nullptr;
		for (auto &x : g_fx) if (x.fid == fid) { g = &x; break; }
		if (!g)
		{
			g_fx.emplace_back();
			g = &g_fx.back();
			g->fid = fid;
			g->form = form;
			g->ftype = form[4];
			uint8_t *mi = *(uint8_t **)(ae + 0x08);
			const char *nm = FxStr(*(const char **)(mi + 4));	// MagicItem: TESFullName first, its BSString at +4
			g->sortName = nm ? nm : "";
			g->name = g->sortName;
			if (g->ftype == 0x2F && FxRead(form + 0xA0, 4))
			{
				g->equip = *(int *)(form + 0xA0);		// AlchemyItem +0x9C BGSEquipType, its type at +4
				if (g->equip == 13)
				{
					const char *al = FxStr(*(const char **)(0x011D1EF0 + 4));
					if (al && *al) g->name = al;
				}
			}
		}
		if (ty >= 0 && ty <= 10) g->type[ty] = true;
		if (std::find(g->settings.begin(), g->settings.end(), es) == g->settings.end()) g->settings.push_back(es);
		if (dur > 0)
		{
			float left = dur - *(float *)(ae + 0x04);
			if (left > g->left) g->left = left;
		}
		if (named)
		{
			if (std::find(g->named.begin(), g->named.end(), es) == g->named.end()) g->named.push_back(es);
			continue;
		}
		int mag = (int)*(float *)(ae + 0x1C);
		bool found = false;
		for (auto &d : g->data) if (d.av == av) { d.mag += mag; found = true; break; }
		if (!found) g->data.insert(g->data.begin(), FxData{ av, mag });
	}
	for (auto &g : g_fx)
		std::stable_sort(g.named.begin(), g.named.end(), [](uint8_t *a, uint8_t *b) {
			const char *x = FxEsName(a), *y = FxEsName(b);
			return _stricmp(x ? x : "", y ? y : "") < 0; });
	std::stable_sort(g_fx.begin(), g_fx.end(), [](const FxGroup &a, const FxGroup &b) { return _stricmp(a.sortName.c_str(), b.sortName.c_str()) < 0; });
}
// the parts of a group's effects line: named effects, then "<abbreviation> +n" (full = the actor value's full name)
static std::vector<std::string> FxParts(const FxGroup &g, bool full)
{
	std::vector<std::string> p;
	for (uint8_t *es : g.named) { const char *s = FxEsName(es); if (s && *s) p.push_back(s); }
	char b[160];
	for (auto &d : g.data)
	{
		if (!d.mag) continue;
		const char *s = full ? FxAvName(d.av) : FxAbbr(d.av);
		snprintf(b, sizeof b, "%s %+d", s ? s : "?", d.mag);
		p.push_back(b);
	}
	return p;
}
static int FxKind(const FxGroup &g, const char *&tag, int &cat)
{
	int pos = 0, neg = 0;
	for (auto &d : g.data) { if (d.mag > 0) pos++; else if (d.mag < 0) neg++; }
	bool bad = neg > pos;
	tag = nullptr;
	cat = 0;
	if (g.type[10]) { tag = "WITHDRAWAL"; cat = 7; return 2; }
	if (g.ftype == 0x13 || g.type[6]) { tag = "GEAR"; cat = 5; }
	else if (g.ftype == 0x2F)
	{
		if (g.equip == 11) { tag = "MEDICINE"; cat = 2; }
		else if (g.equip == 12) { tag = "FOOD"; cat = 3; }
		else if (g.equip == 13) { tag = "ALCOHOL"; cat = 4; }
		else { tag = "CHEM"; cat = 1; }
	}
	else if (g.type[1]) { tag = "DISEASE"; cat = 8; bad = true; }
	else if (g.type[4]) { tag = "ABILITY"; cat = 6; }
	if (!tag) tag = bad ? "HARMFUL" : "BUFF";
	return bad ? 1 : 0;
}
static std::string FxTime(float left)
{
	if (left <= 0 || left > 720.0f * 3600.0f) return "";	// no timer, or a mod's "permanent" (see above)
	char b[32];
	int s = (int)left;
	if (s >= 3600) snprintf(b, sizeof b, "%dh %02dm", s / 3600, s / 60 % 60);
	else snprintf(b, sizeof b, "%d:%02d", s / 60, s % 60);
	return b;
}
static void FxEvent(void *, void *)
{
	void *h = Kid(Kid(OvumTile(), "P"), "H");
	if (!h) return;
	FxBuild();
	int rows = 0;
	char nm[8];
	for (; rows < 64; rows++) { snprintf(nm, sizeof nm, "E%d", rows); if (!Kid(h, nm)) break; }
	int cnt = (int)g_fx.size();
	int top = (int)GetF(h, "_etop", 0);
	if (top > cnt - rows) top = cnt - rows;
	if (top < 0) top = 0;
	SetF(h, "_etop", (float)top);
	SetF(h, "_ecnt", (float)cnt);
	SetF(h, "_erows", (float)rows);
	for (int r = 0; r < rows; r++)
	{
		snprintf(nm, sizeof nm, "E%d", r);
		void *row = Kid(h, nm);
		int i = top + r;
		if (i >= cnt) { SetF(row, "_has", 0); continue; }
		const FxGroup &g = g_fx[i];
		const char *tag;
		int cat, k = FxKind(g, tag, cat);
		std::vector<std::string> p = FxParts(g, false);
		std::string line;
		size_t used = 0;
		for (; used < p.size(); used++)
		{
			std::string next = line.empty() ? p[used] : line + ", " + p[used];
			if (next.size() > 60 && used > 0) break;
			line = next;
		}
		if (used < p.size()) { char b[24]; snprintf(b, sizeof b, "  +%d more", (int)(p.size() - used)); line += b; }
		SetText(Kid(row, "Nm"), g.name);
		SetText(Kid(row, "Kd"), tag);
		SetText(Kid(row, "T"), FxTime(g.left));
		SetText(Kid(row, "Fx"), line);
		for (int j = 0; j < 4; j++) { char t[4] = { '_', 'k', (char)('0' + j), 0 }; SetF(row, t, j == k ? 1.0f : 0.0f); }
		SetF(row, "_cat", (float)cat);
		char fx[12];
		snprintf(fx, sizeof fx, "%08X", g.fid);	// as xNVSE's %i: FORESKIN's *HSFFx:<id> picture cache (HlFxIc.gek)
		SetS(row, "_fid", fx);
		SetF(row, "_has", 1);
	}
	// the hover card
	void *ed = Kid(h, "Ed");
	int hov = (int)GetF(h, "_ehov", -1);
	int gi = top + hov;
	if (ed && hov >= 0 && hov < rows && gi < cnt)
	{
		const FxGroup &g = g_fx[gi];
		const char *tag;
		int cat;
		FxKind(g, tag, cat);
		SetText(Kid(ed, "N"), g.name);
		std::string t = FxTime(g.left);
		SetText(Kid(ed, "K"), t.empty() ? std::string(tag) : std::string(tag) + "   " + t + " left");
		std::vector<std::string> p = FxParts(g, true);
		int nl = 0;
		for (; nl < 10; nl++)
		{
			snprintf(nm, sizeof nm, "L%d", nl);
			void *l = Kid(ed, nm);
			if (!l) break;
			std::string s;
			if (nl < (int)p.size()) s = (nl == 9 && p.size() > 10) ? "+" + std::to_string(p.size() - 9) + " more" : p[nl];
			SetText(l, s);
			SetF(l, "_has", nl < (int)p.size() ? 1.0f : 0.0f);
		}
		SetF(ed, "_n", (float)(p.size() < 10 ? p.size() : 10));
		std::string d;
		for (uint8_t *es : g.settings)
		{
			const char *s = FxStr((const char *)T2(0x00482E90, es + 0x30, 0, 0x43534544));
			if (!s || !*s) continue;
			if (d.find(s) != std::string::npos) continue;
			if (!d.empty()) d += "  ";
			d += s;
			if (d.size() > 400) { d.resize(400); d += "..."; break; }
		}
		if (d.empty() && p.empty()) d = "Scripted effect - no stat changes.";
		SetText(Kid(ed, "D"), d);
		SetF(ed, "_ds", d.empty() ? 0.0f : 1.0f);
		SetF(ed, "_row", (float)hov);
		SetF(ed, "_on", 1);
	}
	else if (ed) SetF(ed, "_on", 0);
	if (GetF(h, "_elg", 0) == 1)
	{
		SetF(h, "_elg", 0);
		Log("effects: %d groups (the Pip-Boy's list), rows %d, top %d", cnt, rows, top);
		for (auto &g : g_fx)
		{
			std::string s;
			for (auto &x : FxParts(g, false)) s += (s.empty() ? "" : ", ") + x;
			const char *tag;
			int cat;
			FxKind(g, tag, cat);
			Log("effects:   %08X %02X %s | %s | %s %s", g.fid, g.ftype, g.name.c_str(), s.c_str(), tag, FxTime(g.left).c_str());
		}
	}
}

static void GlassEvent(void *, void *)
{
	void *ov = OvumTile();
	void *pp = Kid(ov, "P");
	if (!pp) return;
	bool lg = GetF(ov, "_lg", 0) == 1;
	if (GetF(pp, "_glreq", 0) != 1)
	{
		g_glOv = g_glP = g_glTile = nullptr;
		GlRaw();	// 0.48: nothing of ours stays in the default pool while O.V.U.M. is closed
		return;
	}
	uint8_t *gl = (uint8_t *)Kid(pp, "Gl");
	if (!g_glHook || !gl || *(uint32_t *)gl != 0x0106F01C)
	{
		if (lg || !g_glNoted) Log("glass: not shown - %s", !g_glHook ? "no hook (see the load lines)" : "the panel look has no Gl image");
		g_glNoted = true;
		return;
	}
	uint8_t *shp = *(uint8_t **)(gl + 0x40);	// may be none yet: GlFrame puts the texture in once there is one
	IDirect3DDevice9 *dev = Device();
	uint8_t *tm = *(uint8_t **)0x011F91A8;
	if (!dev || !tm)
	{
		Log("glass: not shown - no device / no texture manager");
		return;
	}
	int lv = (int)GetF(gl, "_glr", 3);
	if (lv < 1) lv = 1;
	if (lv > 6) lv = 6;
	IDirect3DSurface9 *bb = nullptr;
	D3DSURFACE_DESC bd = {};
	if (SUCCEEDED(dev->GetBackBuffer(0, 0, D3DBACKBUFFER_TYPE_MONO, &bb)) && bb)
	{
		bb->GetDesc(&bd);
		bb->Release();
	}
	UINT w = bd.Width / 4, h = bd.Height / 4;
	if (w < 64) w = 64;
	if (h < 36) h = 36;
	if (g_glRt && (w != g_glW || h != g_glH || lv != g_glLevels)) GlRelease();
	g_glLevels = lv;
	GlHookDevice(dev);
	if (g_glRt && !g_glDst && !GlSurface(dev, w, h)) GlRelease();
	if (!g_glRt)
	{
		typedef void *(__thiscall *GetRtFn)(void *, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
			uint32_t, uint32_t);
		uint8_t *rt = (uint8_t *)((GetRtFn)0x00B6D170)(tm, 0, w, h, 22, 0, 0, 0, 0, 0, 0);
		if (!rt)
		{
			Log("glass: no render target %u x %u", w, h);
			return;
		}
		InterlockedIncrement((volatile LONG *)(rt + 4));
		g_glRt = rt;
		if (!GlSurface(dev, w, h))
		{
			GlRelease();
			return;
		}
		g_glW = w;
		g_glH = h;
		Log("glass: render target %u x %u, %d blur steps", w, h, lv);
	}
	// 0.24e: through the engine's own TileImage::SetTexture 0x00A20610 (thiscall, NiTexture *; fnv_decomp mapmenu.cpp:
	// filename "", spTexture +0x3C = it, change flags 0x30 -> dirty). Tile::UpdateTile 0x00A04640 then installs
	// spTexture into the shader property +0x60 at every texture pass itself - also the one that runs at the first show
	// of a hidden tile (Tile_CheckHibernatingTiles 0x00A078E0), which loaded white.dds over our +0x60 poke (Bald 12-19:
	// first open white, 0.24b's put back did not help). Only when Gl does not hold it already.
	void *gtex = *(void **)(g_glRt + 0x30);
	if (*(void **)(gl + 0x3C) != gtex)
	{
		((void (__thiscall *)(void *, void *))0x00A20610)(gl, gtex);
		Log("glass: texture set into Gl through TileImage::SetTexture (spTexture %p, shader property %p)", *(void **)(gl + 0x3C), (void *)shp);
	}
	g_glOv = ov;
	g_glP = pp;
	g_glTile = gl;
	g_glOk = false;
	g_glErr = false;
	if (GetF(pp, "_gldump", 0) >= 1)
	{
		g_glDump = 1;
		SetF(pp, "_gldump", 0);
	}
}

// ---------------------------------------------------------------- plugin
// ---------------------------------------------------------------- 0.45: Big Guns (OVUM:BigGuns)
// The game shows a skill in the Pip-Boy SKILLS list and on level up only while its ActorValueInfo flag 0x2000 is clear
// (fnv_decomp statsmenu.cpp 689 / 702, levelupmenu.cpp 1338, tesnpc.cpp 891: !GetFlag(av, 0x2000)). FNV registers
// BigGuns (33) with flags 0x2000 (actorvalue.cpp 89). JIP LN's bEnableBigGunsSkill writes that word (jip_nvse.dll
// 0x100113AD: mov ecx,[0x11D624C] = the ActorValueInfo array 0x11D61C8 [33]; flags +0x44 = 0x410 on, 0x2000 off). So
// on = the flag 0x2000 clear, read live. Governing S.P.E.C.I.A.L.: the game's own table GetSkillAttributeAndBase
// (0x643BF0) reads, indexed by the ACTOR VALUE: 0x119B144 + 4 * av (0.46b: 0.45 read it from [0] and logged
// "unexpected"; the base-setting table 0x119B17C is indexed the same way, so its skill entries start at 0x119B1FC).
// FalloutNV.exe .data, read from the file: [32..45] = 8 7 6 6 6 9 5 9 9 10 10 8 7 7 (Barter CHR, Big Guns END, Energy
// Weapons PER, ...). Used only when the whole table looks right (every entry 5..11, Barter 8 CHR, Energy Weapons 6 PER).
static const int *SkillGov()
{
	const int *gov = (const int *)0x0119B144 + 32;
	bool ok = gov[0] == 8 && gov[2] == 6;
	for (int i = 0; i < 14 && ok; i++) ok = gov[i] >= 5 && gov[i] <= 11;
	return ok ? gov : nullptr;
}
static void BigGunsEvent(void *, void *)
{
	void *kv = Kid(Kid(Kid(OvumTile(), "P"), "S"), "Kv");
	if (!kv) return;
	uint8_t **avi = (uint8_t **)0x011D61C8;
	uint8_t *bg = avi[33];
	uint32_t fl = bg ? *(uint32_t *)(bg + 0x44) : 0x2000;
	bool on = bg && (fl & 0x2000) == 0;
	const int *gov = SkillGov();
	bool ok = gov != nullptr;
	int g = ok ? gov[1] : 0;
	SetF(kv, "_bg", on ? 1.0f : 0.0f);
	SetF(kv, "_bgv", (float)g);
	static int s_last = -1;
	int key = (on ? 1 : 0) * 100 + g;
	if (key != s_last)
	{
		s_last = key;
		Log("big guns: ActorValueInfo %p flags %08X -> %s, governing table %s, Big Guns %d", bg, fl, on ? "on" : "off",
			ok ? "ok" : "unexpected", g);
	}
}

// ---------------------------------------------------------------- 0.46: skills by source (OVUM:SkillFx)
// Bald 12-22 "add skill src like you did for point": the same walk as SpecialEvent over the player's active effects
// (value modifiers only), for the skills 32 (Barter) .. 45 (Unarmed). Card order (SkFill.gek / SkAv.gek): K0 Barter,
// K1 Energy Weapons, K2 Explosives, K3 Guns, K4 Lockpick, K5 Medicine, K6 Melee, K7 Repair, K8 Science, K9 Sneak,
// K10 Speech, K11 Survival, K12 Unarmed, K13 Big Guns.
// 0.46b (coordinator STEP 3) - what the game does, fnv_decomp + FalloutNV.exe .rdata / .data (the .text is encrypted):
//   - skill value = AIFormulas::CalculateSkillValue 0x643C20: base setting + floor(attribute * fAVDSkillPrimaryBonusMult)
//     + ceil(Luck * fAVDSkillLuckBonusMult) (aiformulas.cpp 29; defaults 2.0 / 0.5, settings 0x11CDB30 / 0x11CDD84,
//     value at +4 - read live, a mod may change them), + fAVDTagSkillBonus (0x11CCF5C, 10) on a tag skill
//     (GetSkillValue 0x643C90, aiformulas.cpp 494). abCurrent false = the attributes as they are now (with chems and
//     gear), true = the attributes without the temporary modifiers.
//   - the Pip-Boy (StatsMenu UpdateActorValueTile 0x7DFB00, statsmenu.cpp 383) shows GetActorValueAsInteger 0x66EF20
//     (floor of the current value, ClampValue 0x66F190: skills 0..100) and marks (+)/(-) on (value - permanent) +
//     trunc(GetSkillValue(false) - GetSkillValue(true)): the game itself counts an attribute raised by chems / gear as
//     a change of the skill. That difference (_ea) is split by source here: the attribute and Luck step by step from
//     their value without temporary effects through + gear, + chems, + other, - penalties, each step's change of the
//     formula to that source; what the steps do not explain goes to other / penalty (logged).
//   - perk requirements on skills: every one in FalloutNV.esm (50), the four story DLCs (14), TaleOfTwoWastelands.esm
//     (17) and Fallout3.esm (3) is GetPermanentActorValue (CTDA 0x1EF) - its condition calls ActorValueOwner slot 8 =
//     0x93AD60 for the player (0.38b): GetSkillValue(true) + the permanent modifiers (traits, implants, perk abilities:
//     type 4 with no conditions and the recover flag) - not chems, gear, conditional abilities or magazines. _pk = that
//     value, called the same way (only when slot 8 is 0x93AD60); permanent skill effects are _ep (+) / _enp (-).
//   - magazines (skill books' timed +10/+20) are ingestibles (spell type 7): CHEMS, like the Pip-Boy's EFFECTS list.
// Out on each card: _ok 1, _shw the Pip-Boy's number, _pk the perk-requirement value, _eg gear (enchantment, type 6),
// _ec chems (ingestible, type 7), _eo other (positive), _en penalties (every negative magnitude and attribute loss, as a
// positive number), _ep / _enp permanent (in _pk), _ea the attribute part the game counts (in eg / ec / eo / en when
// _ein 1 = the shown number holds it), _ein. Kv: _esig (changes when an effect on a skill / S.P.E.C.I.A.L. changes),
// _ecnt. Kv _elg 1 = log every counted effect and the attribute split once.
typedef float(__cdecl *SkillValueFn)(void *, int, bool);
typedef float(__thiscall *AvFloatFn)(void *, int);
static float SkClampAttr(float v) { return v < 0 ? 0 : (v > 10 ? 10 : v); }
static float SkFormula(float a, float l)
{
	float pm = *(float *)(0x011CDB30 + 4), lm = *(float *)(0x011CDD84 + 4);
	return floorf(SkClampAttr(a) * pm) + ceilf(SkClampAttr(l) * lm);
}
static void SkillFxEvent(void *, void *)
{
	void *kv = Kid(Kid(Kid(OvumTile(), "P"), "S"), "Kv");
	uint8_t *pc = Player();
	if (!kv || !pc) return;
	static const int card[14] = { 0, 13, 1, 2, 4, 5, 6, 7, 8, 3, 9, 10, 11, 12 };	// actor value 32 + i -> card
	float g[14] = {}, c[14] = {}, o[14] = {}, n[14] = {}, ep[14] = {}, enp[14] = {};
	float ag[7] = {}, ac[7] = {}, ao[7] = {}, an[7] = {};
	bool lg = GetF(kv, "_elg", 0) == 1;
	int cnt = 0, all = 0;
	float sig = 0;
	uint8_t *mt = pc + 0x94;
	uint8_t *lst = (uint8_t *)T0(VT(mt, 0x08), mt);
	for (uint8_t *nd = lst; nd && all < 4096; nd = *(uint8_t **)(nd + 4), all++)
	{
		uint8_t *ae = *(uint8_t **)nd;
		if (!ae || !*(uint8_t *)(ae + 0x10)) continue;
		uint8_t *ei = *(uint8_t **)(ae + 0x0C);
		uint8_t *es = ei ? *(uint8_t **)(ei + 0x14) : nullptr;
		if (!ei || !es || (int)T0(0x00810FD0, es) != 0) continue;
		int avr = (int)T0(0x00403EA0, ei);
		float m = *(float *)(ae + 0x1C);
		int ty = *(int *)(ae + 0x2C);
		if (m != m || m == 0) continue;
		bool perm = ty == 4 && !(T0(0x007DF210, ae) & 0xFF) && (T1(0x00403E60, es, 2) & 0xFF);
		if (avr >= 5 && avr <= 11)
		{
			// attributes: only the temporary ones move GetSkillValue(false) away from GetSkillValue(true)
			int a = avr - 5;
			if (!perm)
			{
				if (m < 0) an[a] -= m;
				else if (ty == 6) ag[a] += m;
				else if (ty == 7) ac[a] += m;
				else ao[a] += m;
			}
			sig += m * (float)(avr + 1) + (float)ty * 0.01f;
			continue;
		}
		int av = avr - 32;
		if (av < 0 || av > 13) continue;
		int k = card[av];
		if (lg)
		{
			uint8_t *sp = *(uint8_t **)(ae + 0x08);
			Log("skills: K%d (av %d) %+.0f from %08X - type %d%s", k, av + 32, m,
				sp && FxForm(sp) ? *(uint32_t *)(FxForm(sp) + 0x0C) : 0u, ty, perm ? ", counted by perk requirements (permanent)" : "");
		}
		if (m < 0)
		{
			n[k] -= m;
			if (perm) enp[k] -= m;
		}
		else if (perm) ep[k] += m;
		else if (ty == 6) g[k] += m;
		else if (ty == 7) c[k] += m;
		else o[k] += m;
		cnt++;
		sig += m * (float)(avr + 1) + (float)ty * 0.01f;
	}
	// the game's own numbers: owner = the player's ActorValueOwner (pc + 0xA4, Actor_InventoryWeightModifiedCallback)
	void *own = pc + 0xA4;
	const int *gov = SkillGov();
	bool perkOk = VT(own, 0x20) == 0x0093AD60;
	static int s_in = -1;	// does the shown number hold the attribute part: -1 not seen yet, 0 no, 1 yes
	char nm[4] = { 'K', 0, 0, 0 };
	for (int i = 0; i < 14; i++)
	{
		int k = card[i], av = 32 + i;
		if (k < 10) { nm[1] = (char)('0' + k); nm[2] = 0; }
		else { nm[1] = '1'; nm[2] = (char)('0' + k - 10); }
		void *q = Kid(kv, nm);
		if (!q) continue;
		float shw = (float)((AvIntFn)0x0066EF20)(own, av);
		float pk = perkOk ? floorf(((AvFloatFn)VT(own, 0x20))(own, av)) : -1;
		float d = ((SkillValueFn)0x00643C90)(own, av, false) - ((SkillValueFn)0x00643C90)(own, av, true);
		float dg = 0, dc = 0, dn = 0, dO = 0, r = 0;
		if (gov && d == d)
		{
			int a = gov[i] - 5;
			float ac0 = (float)((AvIntFn)0x0066EF20)(own, gov[i]), lc0 = (float)((AvIntFn)0x0066EF20)(own, 11);
			float a0 = ac0 - ag[a] - ac[a] - ao[a] + an[a], l0 = lc0 - ag[6] - ac[6] - ao[6] + an[6];
			// 0.48: the shown number may be cut at the game's cap (10), so what the effects add up to is not what is in it:
			// start from the perk value, it never has a temporary effect in it (SkFormula cuts the steps at 10 itself)
			if (perkOk && ac0 >= 10) a0 = floorf(((AvFloatFn)VT(own, 0x20))(own, gov[i]));
			if (perkOk && lc0 >= 10) l0 = floorf(((AvFloatFn)VT(own, 0x20))(own, 11));
			if (a == 6) l0 = a0;
			float s0 = SkFormula(a0, l0);
			float s1 = SkFormula(a0 + ag[a], l0 + ag[6]);
			float s2 = SkFormula(a0 + ag[a] + ac[a], l0 + ag[6] + ac[6]);
			float s3 = SkFormula(a0 + ag[a] + ac[a] + ao[a], l0 + ag[6] + ac[6] + ao[6]);
			float s4 = SkFormula(ac0, a == 6 ? ac0 : lc0);
			dg = s1 - s0; dc = s2 - s1; dO = s3 - s2; dn = s3 - s4;
			r = d - (s4 - s0);
			if (r > 0) dO += r;
			else dn -= r;
			if (lg && (r >= 0.5f || r <= -0.5f))
				Log("skills: K%d attribute part %g, steps explain %g (attribute %g, luck %g, without temporary %g / %g) - remainder %g",
					k, d, s4 - s0, ac0, lc0, a0, l0, r);
		}
		else dO = d > 0 ? d : 0, dn = d < 0 ? -d : 0;
		// in the shown number or not: compare what is left above the perk value with and without the attribute part
		bool in = s_in != 0;
		if (pk >= 0 && shw < 100 && (d >= 0.5f || d <= -0.5f))
		{
			float t = shw - pk - (g[k] + c[k] + o[k]) + (n[k] - enp[k]);
			float e0 = fabsf(t), e1 = fabsf(t - d);
			int was = s_in;
			s_in = e1 <= e0 ? 1 : 0;
			in = s_in == 1;
			if (was != s_in)
				Log("skills: the shown skill %s the attribute part (K%d: shown %g, perk value %g, effects %g, attribute part %g)",
					in ? "holds" : "does not hold", k, shw, pk, g[k] + c[k] + o[k] - (n[k] - enp[k]), d);
		}
		SetF(q, "_ok", 1);
		SetF(q, "_shw", shw);
		SetF(q, "_pk", pk);
		SetF(q, "_ea", d);
		SetF(q, "_ein", in ? 1.0f : 0.0f);
		SetF(q, "_ep", ep[k]);
		SetF(q, "_enp", enp[k]);
		SetF(q, "_eg", g[k] + (in ? dg : 0));
		SetF(q, "_ec", c[k] + (in ? dc : 0));
		SetF(q, "_eo", o[k] + (in ? dO : 0));
		SetF(q, "_en", n[k] + (in ? dn : 0));
		if (lg)
			Log("skills: K%d shown %g, perk value %g, gear %g (+%g attribute), chems %g (+%g), other %g (+%g), penalty %g (+%g), permanent +%g -%g",
				k, shw, pk, g[k], dg, c[k], dc, o[k], dO, n[k], dn, ep[k], enp[k]);
	}
	SetF(kv, "_esig", sig + (float)cnt * 1000.0f);
	SetF(kv, "_ecnt", (float)cnt);
	if (lg)
	{
		SetF(kv, "_elg", 0);
		Log("skills: %d active effects, %d on skills, governing table %s, perk value %s, settings x%g / luck x%g", all, cnt,
			gov ? "ok" : "unexpected", perkOk ? "from slot 8 (0x93AD60)" : "not available", *(float *)(0x011CDB30 + 4), *(float *)(0x011CDD84 + 4));
	}
}

extern "C" __declspec(dllexport) bool NVSEPlugin_Query(const NVSEInterface *nvse, PluginInfo *info)
{
	info->infoVersion = 1;
	info->name = "OVUM";
	info->version = 1;
	return !nvse->isEditor;
}

// 0.17: the copy of the player is freed before a save is read, at a new game and on the way to the main menu (xNVSE
// PluginAPI.h order: ExitToMainMenu 2, PreLoadGame 6, NewGame 14), on the main thread
static void I3Off(const char *why);
#include "datapages.h"	// 0.57: OVUM:Data - DATA (NOTES / CHALLENGES / RADIO), OVERALL RECORDS / REPUTATION

#include "limbpick.h"	// 0.61: OVUM:Limb - the game's one-limb treatment for the limb picked on HEALTH (no Aid Addon)
static uint8_t *LpEnPlayer() { return Player(); }
static uint8_t *LpEnLookup(uint32_t id) { return (uint8_t *)((void *(__cdecl *)(uint32_t))0x004839C0)(id); }
static bool LpEnHolds(uint8_t *list, uint8_t *ref)
{
	bool res = false;
	return ((bool (__thiscall *)(void *, void *, void *, bool *, bool))0x00680C60)(list, ref, nullptr, &res, false);
}
static DWORD LpEnNow() { return GetTickCount(); }
static void LimbEvent(void *, void *)
{
	void *ov = OvumTile();
	if (!ov) return;
	int op = (int)GetF(ov, "_lsq", 0);
	SetF(ov, "_lsq", 0);
	SetF(ov, "_lsr", LpOp(op, (int)GetF(ov, "_lsi", 0), (int)GetF(ov, "_lsav", 0)));
}
static void OnNvseMessage(NVSEMessage *msg)
{
	if (!msg) return;
	if (msg->type == 2 || msg->type == 6 || msg->type == 14)
	{
		const char *why = msg->type == 2 ? "to the main menu" : (msg->type == 6 ? "before a load" : "new game");
		NtTapeLoadStop(why);	// 0.58: a tape never sounds on after a load
		DtReset(why);
	}
	if (msg->type == 2 || msg->type == 6 || msg->type == 14)
	{
		// 0.48: another game may be in another world (the world pointers live on in the plugin)
		g_lastRoot = g_shownRoot = nullptr;
		memset(&g_lf, 0, sizeof g_lf);
	}
	if (msg->type == 2 || msg->type == 6 || msg->type == 14) LpClear(msg->type == 2 ? "to the main menu" : (msg->type == 6 ? "before a load" : "new game"));
	if (msg->type == 2 || msg->type == 6 || msg->type == 14) I3Off(msg->type == 2 ? "to the main menu" : (msg->type == 6 ? "before a load" : "new game"));
	if (msg->type == 2) { PvFree("to the main menu"); GlFree("to the main menu"); LocalFree("to the main menu"); }
	else if (msg->type == 6) { PvFree("before a load"); GlFree("before a load"); LocalFree("before a load"); }
	else if (msg->type == 14) { PvFree("new game"); GlFree("new game"); LocalFree("new game"); }
}

// ---------------------------------------------------------------- OVUM:Hotkey (0.48)
// Put one stack of the player's inventory on a hotkey, or take a hotkey off - done the way JIP LN does it
// (jip_fn_inventory.h SetHotkeyItemRef, jip_core.cpp ClearHotkey / InventoryRef::CreateExtraData), with the engine's own
// heap, block tables and list calls. Not xNVSE's SetHotkeyItem: on an item without any extra data it adds a block that
// raises the count by one (a free copy) and has no table (NULL vtable). JIP's own command does nothing when the key is
// still empty.
// The script calls it on the inventory reference of the stack ("rRef.DispatchEventAlt"), key 1..8 in OVUM/P/G _hkk;
// without a reference the key is only taken off. OVUM/P/G _hkr: 1 done, 0 not.
// ExtraDataList (0x20): +0 table 0x10143E8, +4 first block; block (0x10): +0 table, +4 type, +8 next, +0xC data.
// Reference +0x20 base form, +0x44 its extra list (an inventory reference points at the stack's blocks).
static uint8_t *XdGet(uint8_t *xl, uint8_t type)
{
	for (uint8_t *b = xl ? *(uint8_t **)(xl + 4) : nullptr; b; b = *(uint8_t **)(b + 8))
		if (b[4] == type) return b;
	return nullptr;
}
static const uint8_t kXdContainerChanges = 0x15, kXdHotkey = 0x4A;
static void HotkeyOff(uint8_t **objs, int key)
{
	for (uint8_t **nd = objs; nd; nd = (uint8_t **)nd[1])
	{
		uint8_t *en = nd[0];
		uint8_t **xs = en ? *(uint8_t ***)en : nullptr;
		for (uint8_t **x = xs, **prev = nullptr; x; prev = x, x = (uint8_t **)x[1])
		{
			uint8_t *hk = XdGet(x[0], kXdHotkey);
			if (!hk || hk[0x0C] != key) continue;
			T1(0x00410140, x[0], kXdHotkey);
			if (!*(uint8_t **)(x[0] + 4))
			{
				// nothing left on it: the block list goes, the copy is a plain one again
				GameFree(x[0]);
				uint8_t **nx = (uint8_t **)x[1];
				if (prev) { prev[1] = (uint8_t *)nx; GameFree(x); }
				else if (nx) { x[0] = nx[0]; x[1] = nx[1]; GameFree(nx); }
				else x[0] = nullptr;
			}
			return;
		}
	}
}
static void HotkeyEvent(void *thisObj, void *)
{
	void *g = Kid(Kid(OvumTile(), "P"), "G");
	uint8_t *pc = Player();
	if (!g || !pc) return;
	SetF(g, "_hkr", 0);
	int key = (int)GetF(g, "_hkk", 0) - 1;
	uint8_t *cc = XdGet(pc + 0x44, kXdContainerChanges);
	uint8_t *ch = cc ? *(uint8_t **)(cc + 0x0C) : nullptr;
	uint8_t **objs = ch ? *(uint8_t ***)ch : nullptr;
	if (key < 0 || key > 7 || !objs) return;
	uint8_t *ref = (uint8_t *)thisObj, *base = ref && ref != pc ? *(uint8_t **)(ref + 0x20) : nullptr;
	if (!base)
	{
		HotkeyOff(objs, key);
		SetF(g, "_hkr", 1);
		return;
	}
	uint8_t *first = *(uint8_t **)(ref + 0x48), *en = nullptr, *xl = nullptr;
	if (base[4] != 0x28 && base[4] != 0x18 && base[4] != 0x2F) return;	// weapon, armour, aid
	for (uint8_t **nd = objs; nd && !en; nd = (uint8_t **)nd[1])
		if (nd[0] && *(uint8_t **)(nd[0] + 8) == base) en = nd[0];
	if (!en) { Log("hotkey %d: no inventory entry for %08X", key + 1, *(uint32_t *)(base + 0x0C)); return; }
	if (first)
	{
		for (uint8_t **x = *(uint8_t ***)en; x && !xl; x = (uint8_t **)x[1])
			if (x[0] && *(uint8_t **)(x[0] + 4) == first) xl = x[0];
		if (!xl) { Log("hotkey %d: the stack of %08X is gone", key + 1, *(uint32_t *)(base + 0x0C)); return; }
	}
	uint8_t *hk = XdGet(xl, kXdHotkey);
	if (!hk || hk[0x0C] != key)
	{
		HotkeyOff(objs, key);	// never the stack's own list: that one holds another key or none
		if (!xl)
		{
			// a copy without extra data gets a list of its own (one without a count block is one copy of the entry's count)
			xl = (uint8_t *)GameAlloc(0x20);
			memset(xl, 0, 0x20);
			*(uint32_t *)xl = 0x010143E8;
			uint8_t **xs = *(uint8_t ***)en;
			if (!xs)
			{
				xs = (uint8_t **)GameAlloc(8);
				xs[0] = xs[1] = nullptr;
				*(uint8_t ***)en = xs;
			}
			if (xs[0])
			{
				uint8_t **nx = (uint8_t **)GameAlloc(8);
				nx[0] = xs[0];
				nx[1] = xs[1];
				xs[1] = (uint8_t *)nx;
			}
			xs[0] = xl;
		}
		if (hk) hk[0x0C] = (uint8_t)key;
		else
		{
			hk = (uint8_t *)GameAlloc(0x10);
			memset(hk, 0, 0x10);
			*(uint32_t *)hk = 0x0101592C;
			hk[4] = kXdHotkey;
			hk[0x0C] = (uint8_t)key;
			T1(0x0040FF60, xl, (uint32_t)hk);
		}
		uint32_t a[3] = { (uint32_t)pc, 0x20, 0 };	// the inventory goes into the save
		PvThis((void *)0x0084A690, *(void **)0x011DDF38, 3, a);
	}
	SetF(g, "_hkr", 1);
}

#include "bench.h"	// 0.59: OVUM:Bench - the GEAR REPAIR and WEAPON MODS windows
#include "vbicons.h"	// 0.60: OVUM:Icons - the game's Vault Boy pictures (F11 Stat pictures / Perk pictures)
static void IconsEvent(void *, void *)
{
	int n = VbIcons();
	static int s_last = -1;
	if (n != s_last && GetF(OvumTile(), "_lg", 0) == 1)
		Log("icons: %d of the game's pictures shown (stats %g, perks %g)", n, GetF(OvumTile(), "_vbs", 0), GetF(OvumTile(), "_vbp", 0));
	s_last = n;
}

// ---------------------------------------------------------------- GEAR INSPECT 3D (OVUM:IspPort / IspPortOff, 0.41c)
// Bald 12-20 19:47 ("3D model not moved over: do that too"). The turnable item model of the GEAR INSPECT window is
// B.A.N.K.'s / S.A.C.K.'s (GearI3d.gek, a copy of SACK\Isp3d.gek): JohnnyGuitar's PostUI camera overlay reference with
// JIP InsertNode / AttachModel. Their camera cut lives in FORESKIN.dll (FORESKIN:IspPort, editor/src/main.cpp), and
// its IspTile() reads only BarterMenu/BANK/Isp and HUDMainMenu/HSF_Root/SACK/Isp: O.V.U.M.'s window is neither, so
// that event never cuts for us and the zoom would stay capped at 1.15 with no pan. This is the same cut, for
// HUDMainMenu/HSF_Root/OVUM/P/G/Isp: JohnnyGuitar's overlay camera "JG_OverlayCamera" (a child of
// "JG_CameraOverlaySceneRoot", the parent of the overlay reference's 3D) gets its viewport (NiCamera +0x100, left right
// top bottom, 0..1 from the bottom left) cut to the picture area and its frustum (+0xDC) to the same part of the
// original one: the projection stays, the model is cropped at the picture's edges. In: Isp traits _vp (1 = cut),
// _vl _vr _vt _vb (0..1 of the screen), _rfh / _rfl (the overlay reference's form id, high / low 16 bits). Out: _vok
// 1 = cut. OVUM:IspPortOff (every close path) puts the saved full-screen values back. Offsets as FORESKIN.dll's
// (JG NiCamera.hpp size 0x114; NiNode children +0xA0 data, +0xA4 capacity, +0xA6 count; NiObjectNET name +0x08;
// TESObjectREFR +0x64 RenderState, +0x14 its NiNode; NiAVObject +0x18 parent; scene graph 0x011DEB7C).
static uint8_t *g_i3Cam = nullptr, *g_i3Ref3d = nullptr;
static bool g_i3Saved = false, g_i3Cut = false, g_i3Noted = false;
static float g_i3Frus[4], g_i3Port[4];
typedef void *(__thiscall *I3VirtFn)(void *);
static bool I3IsNode(uint8_t *o) { return o && ((I3VirtFn)((*(void ***)o)[3]))(o) != nullptr; }
static const char *I3Rtti(uint8_t *o)
{
	if (!o) return "";
	void *r = ((I3VirtFn)((*(void ***)o)[2]))(o);
	return r && *(const char **)r ? *(const char **)r : "";
}
static const char *I3Name(uint8_t *o) { const char *n = o ? *(const char **)(o + 8) : nullptr; return n ? n : ""; }
static uint8_t *I3Find(uint8_t *node, const char *name, int depth)	// depth 1 = the direct children only
{
	if (!node || !I3IsNode(node)) return nullptr;
	uint8_t **base = *(uint8_t ***)(node + 0xA0);
	uint16_t mx = *(uint16_t *)(node + 0xA4), n = *(uint16_t *)(node + 0xA6);
	if (!base || n == 0 || n > mx || mx > 4096) return nullptr;
	for (uint16_t i = 0; i < n; i++)
		if (base[i] && !_stricmp(I3Name(base[i]), name)) return base[i];
	if (depth <= 1) return nullptr;
	for (uint16_t i = 0; i < n; i++)
	{
		uint8_t *r = I3Find(base[i], name, depth - 1);
		if (r) return r;
	}
	return nullptr;
}
static void *I3Tile()
{
	void *isp = Kid(Kid(Kid(OvumTile(), "P"), "G"), "Isp");
	return isp && GetF(isp, "_vp", 0) == 1.0f ? isp : nullptr;
}
static uint8_t *I3Camera(void *isp)
{
	uint32_t id = ((uint32_t)GetF(isp, "_rfh", 0) << 16) | ((uint32_t)GetF(isp, "_rfl", 0) & 0xFFFF);
	uint8_t *ref = id ? ((uint8_t *(__cdecl *)(uint32_t))0x004839C0)(id) : nullptr;	// LookupFormByID
	uint8_t ty = ref ? ref[4] : 0;	// 0x3A REFR, 0x3B ACHR, 0x3C ACRE
	if (ty < 0x3A || ty > 0x3C) ref = nullptr;
	uint8_t *rs = ref ? *(uint8_t **)(ref + 0x64) : nullptr;
	uint8_t *ref3d = rs ? *(uint8_t **)(rs + 0x14) : nullptr;
	uint8_t *par = ref3d ? *(uint8_t **)(ref3d + 0x18) : nullptr;
	uint8_t *root = nullptr;
	if (ref3d) g_i3Ref3d = ref3d;
	if (par && !_stricmp(I3Name(par), "JG_CameraOverlaySceneRoot")) root = par;
	if (!root)
	{
		uint8_t *sg = *(uint8_t **)0x011DEB7C;
		root = sg && !_stricmp(I3Name(sg), "JG_CameraOverlaySceneRoot") ? sg : I3Find(sg, "JG_CameraOverlaySceneRoot", 4);
	}
	uint8_t *cam = I3Find(root, "JG_OverlayCamera", 1);
	if (cam && strcmp(I3Rtti(cam), "NiCamera") != 0)
	{
		if (!g_i3Noted) Log("inspect 3D port - JG_OverlayCamera is a %s, not a NiCamera - left alone", I3Rtti(cam));
		g_i3Noted = true;
		return nullptr;
	}
	if (!cam && !g_i3Noted)
	{
		g_i3Noted = true;
		Log("inspect 3D port - no overlay camera: ref %08X type %02X -> %p, 3D %p, its parent %p (%s), root %p", id, ty, ref,
			ref3d, par, I3Name(par), root);
	}
	return cam;
}
static void I3Restore()
{
	if (g_i3Saved && g_i3Cam && g_i3Cut)
	{
		memcpy(g_i3Cam + 0xDC, g_i3Frus, sizeof g_i3Frus);
		memcpy(g_i3Cam + 0x100, g_i3Port, sizeof g_i3Port);
		Log("inspect 3D port - overlay camera back to the full screen");
	}
	g_i3Cut = false;
}
static int I3CountBelow(uint8_t *node, int depth)
{
	if (!node || depth > 64 || !I3IsNode(node)) return 0;
	uint8_t **base = *(uint8_t ***)(node + 0xA0);
	uint16_t mx = *(uint16_t *)(node + 0xA4), n = *(uint16_t *)(node + 0xA6);
	if (!base || n > mx) return 0;
	int c = 0;
	for (uint16_t i = 0; i < n; i++)
		if (base[i]) c += 1 + I3CountBelow(base[i], depth + 1);
	return c;
}
static void IspPortOffEvent(void *, void *)
{
	bool live = g_i3Cut;
	I3Restore();
	// what stays on the overlay reference's 3D after a close: the same number every time (B.A.N.K.'s lag check);
	// only while the cut was on this frame (after a load JohnnyGuitar deletes its references: the pointer is dropped)
	if (live && g_i3Ref3d)
	{
		uint8_t **base = *(uint8_t ***)(g_i3Ref3d + 0xA0);
		uint16_t n = *(uint16_t *)(g_i3Ref3d + 0xA6);
		int direct = 0;
		for (uint16_t i = 0; base && i < n; i++) if (base[i]) direct++;
		Log("inspect 3D close - overlay reference 3D keeps %d children, %d objects in all", direct, I3CountBelow(g_i3Ref3d, 0));
	}
	g_i3Ref3d = nullptr;
}
// 0.41c: a load / new game / main menu with the cut on (the overlay camera still lives here): the full screen back
static void I3Off(const char *why)
{
	if (g_i3Cut) Log("inspect 3D port - %s", why);
	I3Restore();
	g_i3Ref3d = nullptr;
	g_i3Cam = nullptr;
	g_i3Saved = false;
}
static void IspPortEvent(void *, void *)
{
	void *isp = I3Tile();
	if (!isp) { I3Restore(); return; }
	uint8_t *cam = I3Camera(isp);
	if (!cam) { SetF(isp, "_vok", 0); return; }
	// the full-screen values are saved when a cut starts (not while one of ours is on: those are cut values)
	if (!g_i3Cut || cam != g_i3Cam)
	{
		g_i3Cam = cam;
		memcpy(g_i3Frus, cam + 0xDC, sizeof g_i3Frus);
		memcpy(g_i3Port, cam + 0x100, sizeof g_i3Port);
		g_i3Saved = true;
		Log("inspect 3D port - camera frustum %.4f %.4f %.4f %.4f, port %.3f %.3f %.3f %.3f", g_i3Frus[0], g_i3Frus[1],
			g_i3Frus[2], g_i3Frus[3], g_i3Port[0], g_i3Port[1], g_i3Port[2], g_i3Port[3]);
		if (g_i3Port[0] != 0 || g_i3Port[1] != 1 || g_i3Port[2] != 1 || g_i3Port[3] != 0)
			Log("inspect 3D port - the port is not JohnnyGuitar's full screen (0 1 1 0): another cut is on (B.A.N.K. / S.A.C.K.?)");
	}
	float l = GetF(isp, "_vl", 0), r = GetF(isp, "_vr", 1), t = GetF(isp, "_vt", 1), b = GetF(isp, "_vb", 0);
	l = l < 0 ? 0 : (l > 1 ? 1 : l); r = r < 0 ? 0 : (r > 1 ? 1 : r);
	t = t < 0 ? 0 : (t > 1 ? 1 : t); b = b < 0 ? 0 : (b > 1 ? 1 : b);
	if (r - l < 0.001f || t - b < 0.001f) { I3Restore(); SetF(isp, "_vok", 0); return; }
	float fl = g_i3Frus[0], fr = g_i3Frus[1], ft = g_i3Frus[2], fb = g_i3Frus[3];
	float pl = g_i3Port[0], pr = g_i3Port[1], pt = g_i3Port[2], pb = g_i3Port[3];
	float frus[4] = { fl + (fr - fl) * l, fl + (fr - fl) * r, fb + (ft - fb) * t, fb + (ft - fb) * b };
	float port[4] = { pl + (pr - pl) * l, pl + (pr - pl) * r, pb + (pt - pb) * t, pb + (pt - pb) * b };
	memcpy(cam + 0xDC, frus, sizeof frus);
	memcpy(cam + 0x100, port, sizeof port);
	if (!g_i3Cut) Log("inspect 3D port - cut to %.3f %.3f %.3f %.3f", l, r, t, b);
	g_i3Cut = true;
	SetF(isp, "_vok", 1.0f);
}

extern "C" __declspec(dllexport) bool NVSEPlugin_Load(NVSEInterface *nvse)
{
	if (nvse->isEditor) return false;
	const char *dir = nvse->GetRuntimeDirectory ? nvse->GetRuntimeDirectory() : nullptr;
	std::string root = dir ? dir : "";
	if (!root.empty() && root.back() != '\\' && root.back() != '/') root += '\\';
	g_gameDir = root;
	g_log = fopen((root + "OVUM_dll.log").c_str(), "w");
	Log("OVUM.dll %s, NVSE %08X, game %08X", OVUM_DLL_VERSION, nvse->nvseVersion, nvse->runtimeVersion);
	if (nvse->runtimeVersion != 0x040020D0)
	{
		Log("not FNV 1.4.0.525 - no events (TRACK and the MAP page stay off)");
		return true;
	}
	GlInstall();
	g_lpE = { LpEnPlayer, LpEnLookup, LpEnHolds, LpEnNow, Log };
	LpInstall((uint8_t *)kLpAddFx, kLpAddFx, kLpAddFxEnd - kLpAddFx, kLpStatus, (uint32_t)&LpThunk);
	auto *msg = (NVSEMessagingInterface *)nvse->QueryInterface(kInterface_Messaging);
	bool ml = msg && msg->RegisterListener && nvse->GetPluginHandle && msg->RegisterListener(nvse->GetPluginHandle(), "NVSE", OnNvseMessage);
	Log("NVSE messages (copy freed at load / new game / main menu): %d", ml ? 1 : 0);
	auto *ev = (NVSEEventManagerInterface *)nvse->QueryInterface(kInterface_EventManager);
	if (!ev || !ev->RegisterEvent || !ev->SetNativeEventHandler)
	{
		Log("no xNVSE event interface - no events");
		return true;
	}
	struct { const char *name; NVSEEventManagerInterface::NativeEventHandler fn; } evs[] = {
		{ "OVUM:Track", TrackEvent }, { "OVUM:Map", MapEvent }, { "OVUM:MapHit", MapHitEvent },
		{ "OVUM:Travel", TravelEvent }, { "OVUM:Mark", MarkEvent }, { "OVUM:PvAim", PvAimEvent },
		{ "OVUM:PvPost", PvPostEvent }, { "OVUM:PvShot", PvShotEvent }, { "OVUM:PvFree", PvFreeEvent },
		{ "OVUM:Glass", GlassEvent }, { "OVUM:Special", SpecialEvent }, { "OVUM:IspPort", IspPortEvent },
		{ "OVUM:IspPortOff", IspPortOffEvent }, { "OVUM:Fx", FxEvent }, { "OVUM:BigGuns", BigGunsEvent }, { "OVUM:SkillFx", SkillFxEvent },
		{ "OVUM:Hotkey", HotkeyEvent }, { "OVUM:TaskMap", TaskMapEvent }, { "OVUM:Data", DataEvent },
		{ "OVUM:Bench", BenchEvent }, { "OVUM:Icons", IconsEvent }, { "OVUM:Limb", LimbEvent } };
	for (auto &e : evs)
	{
		bool a = ev->RegisterEvent(e.name, 0, nullptr, kEventFlag_AllowScriptDispatch);
		bool b = a && ev->SetNativeEventHandler(e.name, e.fn);
		Log("event %s register %d, handler %d", e.name, a ? 1 : 0, b ? 1 : 0);
	}
	return true;
}
