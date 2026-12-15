#!/usr/bin/env python3
"""B.A.N.K. offline preview: draw a generated Frame_<X>.xml the way the game does, to a PNG, without the game.

usage:
  python3 preview.py [FOLDER] [--style A] [--tab buy|sell] [--deal] [--hover N] [--out render_A.png]
                     [--crop X,Y,W,H] [--zoom 4] [--watch] [--sample | --snapshot FILE] [--assets DIR]

FOLDER: the ChatGPT hand-off folder (flat Frame_A.xml / Style_A.ini) or the repo root (bank/menus/prefabs/BANK/).
Default: the folder this script is in if it holds Frame_<X>.xml, else the repo.

What it does (the parts of bethXML that gen_frame.py writes): rect / image / text tiles, copy (parent() /
sibling(X) / me()), add sub mul div eq gt min max, user traits (_w ...), visible, depth (added up through the
parents, ties in file order), alpha, red green blue, zoom -1 images stretched to width x height, text with the
game's own bitmap fonts (.fnt + .tex, Bald's load order), justify 1 / 2 / 4, wrapwidth.

Assets: looked up in preview_assets/ (next to this script) first, then in the game (MO2 mods in the active
profile's priority, overwrite, then the stock BSAs). Anything found in the game is copied into preview_assets/,
so a folder that was run once on Bald's PC works anywhere (python3 + Pillow + numpy).

Runtime data (what the scripts set when the trade screen opens) comes from a snapshot: --snapshot FILE (written
by the game, Config/FORESKIN/Addons/BANK/snapshot.ini, when there is one), else the bundled sample
(preview_sample.ini), else a built-in sample from S.A.C.K.'s items.ini.

Screen: 2560x1440 (Bald's), 960 units = screen height, so 1.5 px per unit; the frame sits at
((width_units - 1640) / 2, 40) like Make.gek puts it.
"""
import argparse, os, re, struct, sys, time, zlib, shutil, configparser
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = '/mnt/win-extra2/fallout_nuclear_sunset/game'
SCREEN = (2560, 1440)
PX = SCREEN[1] / 960.0                  # px per unit
FRAME_X = (SCREEN[0] / PX - 1640) / 2   # units
FRAME_Y = 40
# text: units per font pixel at zoom 100, and where the line's top sits against the tile's y (font px, x zoom/100).
# Calibrated against in-game shots (see CALIBRATION in the README / docs).
TEXT_K = 1.0
# Measured on Bald's 2560x1440 shot of 2026-12-13 08:28 (M6 frame, Bender Game Fonts): text matches within 1 px.
TEXT_TOP = {8: -24.83, 1: -10.88, 2: -11.1}   # font -> font px from the tile's y to the line top
TEXT_TOP_DEFAULT = -0.41                      # x line height, for fonts not measured yet

# ---------------------------------------------------------------- assets
class Assets:
    def __init__(self, cache):
        self.cache = cache
        self.mods = None
        self.bsas = None
        self.listing = {}
        self.mem = {}

    def _game_mods(self):
        if self.mods is not None:
            return self.mods
        self.mods = []
        ini = os.path.join(GAME, 'ModOrganizer.ini')
        if not os.path.isfile(ini):
            return self.mods
        prof = None
        for line in open(ini, encoding='utf-8', errors='replace'):
            if line.startswith('selected_profile='):
                prof = re.sub(r'^selected_profile=(@ByteArray\()?(.*?)\)?\s*$', r'\2', line)
        ml = os.path.join(GAME, 'profiles', prof or '', 'modlist.txt')
        self.profile = os.path.join(GAME, 'profiles', prof or '')
        self.mods.append(os.path.join(GAME, 'overwrite'))
        if os.path.isfile(ml):
            for line in open(ml, encoding='utf-8', errors='replace'):
                line = line.rstrip('\n')
                if line.startswith('+'):
                    self.mods.append(os.path.join(GAME, 'mods', line[1:]))
        return self.mods

    def _ci(self, base, rel):
        """case-insensitive path below base, or None"""
        cur = base
        for part in rel.split('/'):
            if cur not in self.listing:
                try:
                    self.listing[cur] = {n.lower(): n for n in os.listdir(cur)}
                except OSError:
                    self.listing[cur] = {}
            n = self.listing[cur].get(part.lower())
            if n is None:
                return None
            cur = os.path.join(cur, n)
        return cur

    def _bsa_index(self):
        if self.bsas is not None:
            return self.bsas
        self.bsas = {}
        data = os.path.join(GAME, '[NoDelete] Stock New Vegas', 'Data')
        if not os.path.isdir(data):
            return self.bsas
        for f in sorted(os.listdir(data)):
            if not f.lower().endswith('.bsa'):
                continue
            p = os.path.join(data, f)
            try:
                self._read_bsa(p)
            except Exception as e:
                print('bsa skipped', f, e)
        return self.bsas

    def _read_bsa(self, path):
        with open(path, 'rb') as fh:
            hd = fh.read(36)
            magic, ver, off, aflags, nfold, nfile, lfold, lfile, fflags = struct.unpack('<4sIIIIIIII', hd)
            fh.seek(off)
            folders = [struct.unpack('<QII', fh.read(16))[1] for _ in range(nfold)]
            recs = []
            for cnt in folders:
                n = fh.read(1)[0]
                name = fh.read(n)[:-1].decode('cp1252')
                for _ in range(cnt):
                    h, size, o = struct.unpack('<QII', fh.read(16))
                    recs.append((name, size, o))
            names = fh.read(lfile).split(b'\0')
        for (folder, size, o), nm in zip(recs, names):
            full = (folder + '\\' + nm.decode('cp1252')).lower().replace('\\', '/')
            self.bsas.setdefault(full, (path, size, o, aflags))

    def _from_bsa(self, rel):
        e = self._bsa_index().get(rel)
        if not e:
            return None
        path, size, o, aflags = e
        comp = bool(aflags & 4) ^ bool(size & 0x40000000)
        size &= 0x3fffffff
        with open(path, 'rb') as fh:
            fh.seek(o)
            raw = fh.read(size)
        if aflags & 0x100:
            n = raw[0]
            raw = raw[1 + n:]
        if comp:
            raw = zlib.decompress(raw[4:])
        return raw

    def get(self, rel):
        """bytes of data/<rel> (rel like textures/interface/shared/solid.dds), or None"""
        rel = rel.replace('\\', '/').lower()
        if rel in self.mem:
            return self.mem[rel]
        raw = None
        c = os.path.join(self.cache, rel)
        if os.path.isfile(c):
            raw = open(c, 'rb').read()
        else:
            for m in self._game_mods():
                p = self._ci(m, rel)
                if p and os.path.isfile(p):
                    raw = open(p, 'rb').read()
                    break
            if raw is None:
                raw = self._from_bsa(rel)
            if raw is not None:
                os.makedirs(os.path.dirname(c), exist_ok=True)
                open(c, 'wb').write(raw)
        self.mem[rel] = raw
        return raw

    def font_files(self):
        """font number -> .fnt path below data (from the profile's Fallout.ini, else the stock names)"""
        names = {1: 'Glow_Monofonto_Large', 2: 'Monofonto_Large', 3: 'Glow_Monofonto_Medium',
                 4: 'Monofonto_VeryLarge02_Dialogs2', 5: 'Fixedsys_Comp_uniform_width', 6: 'Glow_Monofonto_VL_dialogs',
                 7: 'Baked-in_Monofonto_Large', 8: 'Glow_Futura_Caps_Large'}
        out = {k: 'textures/fonts/%s.fnt' % v for k, v in names.items()}
        self._game_mods()
        prof = getattr(self, 'profile', None)
        if prof:
            ini = self._ci(prof, 'fallout.ini')
            if ini:
                for line in open(ini, encoding='utf-8', errors='replace'):
                    m = re.match(r'\s*sFontFile_(\d)\s*=\s*(.+?)\s*$', line, re.I)
                    if m and 1 <= int(m.group(1)) <= 8:
                        out[int(m.group(1))] = m.group(2).replace('\\', '/')
        return out


def load_texture(raw):
    """RGBA float32 array (0..1) from DDS / .tex bytes"""
    import io
    if raw[:4] == b'DDS ':
        im = Image.open(io.BytesIO(raw)).convert('RGBA')
        return np.asarray(im, np.float32) / 255.0
    w, h = struct.unpack_from('<II', raw)
    return np.frombuffer(raw, np.uint8, offset=8, count=w * h * 4).reshape(h, w, 4).astype(np.float32) / 255.0


class Font:
    def __init__(self, assets, fnt_rel):
        raw = assets.get(fnt_rel)
        if raw is None:
            raise FileNotFoundError(fnt_rel)
        self.line = struct.unpack_from('<f', raw)[0]
        tex = raw[12:12 + 0x104].split(b'\0')[0].decode('cp1252')
        traw = assets.get(os.path.dirname(fnt_rel) + '/' + tex + '.tex')
        if traw is None:
            raise FileNotFoundError(tex)
        self.tex = load_texture(traw)
        H, W = self.tex.shape[:2]
        self.g = {}
        for c in range(256):
            v = struct.unpack_from('<14f', raw, 0x128 + 56 * c)
            self.g[c] = dict(box=(v[1] * W, v[2] * H, v[7] * W, v[8] * H), w=v[9], h=v[10], kl=v[11], kr=v[12],
                             base=v[13])
        self.asc = max(self.g[c]['base'] for c in range(33, 127))

    def adv(self, ch):
        g = self.g.get(ch)
        return g['kl'] + g['w'] + g['kr'] if g else 0

    def width(self, s):
        return sum(self.adv(c) for c in s.encode('cp1252', 'replace'))

# ---------------------------------------------------------------- tiles
class Tile:
    __slots__ = ('tag', 'name', 'parent', 'kids', 'traits', 'order', 'memo')

    def __init__(self, tag, name, parent, order):
        self.tag, self.name, self.parent, self.order = tag, name, parent, order
        self.kids, self.traits, self.memo = [], {}, {}

    def child(self, name):
        for k in self.kids:
            if k.name == name:
                return k
        return None

    def path(self):
        p, t = [], self
        while t is not None:
            p.append(t.name)
            t = t.parent
        return '/'.join(reversed(p))


def parse(xml_text):
    s = re.sub(r'<!--.*?-->', '', xml_text, flags=re.S)
    root = ET.fromstring('<root>' + s + '</root>')
    order = [0]
    def build(el, parent):
        t = Tile(el.tag, el.get('name') or '', parent, order[0])
        order[0] += 1
        for c in el:
            if c.tag in ('rect', 'image', 'text'):
                t.kids.append(build(c, t))
            else:
                t.traits[c.tag] = c
        return t
    top = Tile('root', '', None, 0)
    for el in root:
        if el.tag in ('rect', 'image', 'text'):
            top.kids.append(build(el, top))
    return top


def num(v):
    if isinstance(v, (int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def ref(tile, src):
    src = src.strip()
    if src.startswith('parent('):
        return tile.parent
    if src.startswith('me('):
        return tile
    m = re.match(r'sibling\((.*)\)', src)
    if m and tile.parent is not None:
        return tile.parent.child(m.group(1))
    m = re.match(r'child\((.*)\)', src)
    if m:
        return tile.child(m.group(1))
    return None


def nested(tile, el):
    # evaluate el's child operators like a trait of tile (a temporary trait holding them)
    key = '__n%d' % id(el)
    tile.traits[key] = el
    tile.memo.pop(key, None)
    v = get(tile, key, 0.0)
    del tile.traits[key]
    tile.memo.pop(key, None)
    return v


TEXSIZE = [None]   # fn -> (w, h) of the texture, for filewidth / fileheight


def get(tile, trait, default=0.0):
    if tile is None:
        return default
    if trait in ('filewidth', 'fileheight') and TEXSIZE[0]:
        fn = get(tile, 'filename', '')
        wh = TEXSIZE[0](fn) if fn else None
        return float(wh[0 if trait == 'filewidth' else 1]) if wh else 0.0
    if trait in tile.memo:
        return tile.memo[trait]
    el = tile.traits.get(trait)
    if el is None:
        tile.memo[trait] = default
        return default
    tile.memo[trait] = default      # loop guard
    val = el.text.strip() if el.text and el.text.strip() else None
    is_str = trait in ('string', 'filename')
    if val is not None and not is_str:
        val = num(val)
    for op in el:
        if op.get('src') is not None:
            arg = get(ref(tile, op.get('src')), op.get('trait'), '' if op.get('trait') in ('string', 'filename') else 0.0)
        elif len(op):
            arg = nested(tile, op)   # an operator holding operators (VUI+ style): their value
        else:
            arg = op.text.strip() if op.text else ''
            if not is_str or op.tag != 'copy':
                arg = num(arg)
        t = op.tag
        if t == 'copy':
            val = arg
        elif t == 'add':
            val = num(val) + num(arg)
        elif t == 'sub':
            val = num(val) - num(arg)
        elif t in ('mul', 'mult'):
            val = num(val) * num(arg)
        elif t == 'div':
            val = num(val) / num(arg) if num(arg) else 0.0
        elif t == 'eq':
            val = 1.0 if num(val) == num(arg) else 0.0
        elif t == 'neq':
            val = 1.0 if num(val) != num(arg) else 0.0
        elif t == 'gt':
            val = 1.0 if num(val) > num(arg) else 0.0
        elif t == 'gte':
            val = 1.0 if num(val) >= num(arg) else 0.0
        elif t == 'lt':
            val = 1.0 if num(val) < num(arg) else 0.0
        elif t == 'lte':
            val = 1.0 if num(val) <= num(arg) else 0.0
        elif t == 'min':
            val = min(num(val), num(arg))
        elif t == 'max':
            val = max(num(val), num(arg))
        elif t == 'onlyif':
            val = val if num(arg) else 0.0
        elif t == 'not':
            val = 0.0 if num(val) else 1.0
        elif t == 'and':
            val = 1.0 if num(val) and num(arg) else 0.0
        elif t == 'or':
            val = 1.0 if num(val) or num(arg) else 0.0
        else:
            print('unknown op', t, 'in', tile.path(), trait)
    if val is None:
        val = default
    tile.memo[trait] = val
    return val


def setv(top, path, trait, value):
    t = top
    for part in path.split('/'):
        if not part:
            continue
        t = t.child(part)
        if t is None:
            return False
    el = ET.Element(trait)
    el.text = str(value)
    t.traits[trait] = el
    return True

# ---------------------------------------------------------------- runtime state (what the scripts set)
def read_ini(path):
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    cp.read_string(open(path, encoding='utf-8', errors='replace').read())
    return cp


def builtin_sample(assets):
    """a trader and a stash of S.A.C.K. items (the first ones that have a picture)"""
    raw = assets.get('config/FORESKIN/Addons/SACK/items.ini')
    want_t = ['WeapNVHuntingRifle', 'WeapNV357Revolver', 'WeapNVMachete', 'Stimpak', 'RadAway', 'WeapNVVarmintRifle',
              'Ammo10mm', 'Ammo357Magnum', 'NukaCola', 'Purified Water', 'WeapNV9mmPistol', 'WeapLaserPistol',
              'ArmorLeather', 'Ammo12Ga', 'Ammo556mm', 'MedX', 'Buffout', 'WeapNVCattleProd']
    want_s = ['Ammo308', 'WeapNVCaravanShotgun', 'Ammo44Magnum', 'NukaColaQuartz', 'Cigarettes', 'Ammo10mm',
              'Stimpak', 'Psycho', 'Jet', 'ScrapMetal', 'WeapNVSledgehammer', 'Sunset Sarsaparilla', 'BobbyPin',
              'Mentats', 'AmmoEnergyCell', 'WeapNVBrushGun', 'PurifiedWater', 'Whiskey', 'CateyeFlavor']
    items = {}
    if raw:
        sec = None
        for line in raw.decode('utf-8', 'replace').splitlines():
            line = line.strip()
            if line.startswith('['):
                sec = line
            elif sec == '[Icon]' and '=' in line and not line.startswith(';'):
                k, v = line.split('=', 1)
                p = v.split(',')
                if len(p) >= 4:
                    items[k] = (p[0], int(p[1]), int(p[2]), int(p[3]))
    rnd = np.random.default_rng(7)
    keys = sorted(items)
    big = [k for k in keys if items[k][1] * items[k][2] > 1 and items[k][1] <= 6 and items[k][2] <= 4]
    small = [k for k in keys if items[k][1] * items[k][2] == 1]
    good = re.compile(r'^(Ammo|Nuka|Stim|MedX|RadAway|RadX|Buffout|Psycho|Jet|Mentats|Food|Whiskey|Beer|Scotch|Vodka|'
                      r'Sunset|Cig|Grenade|Mine|Scrap|Sensor|Fission|Duct|Wonderglue|Purified|Water|Dirty|Iguana|'
                      r'Pork|Cram|Fancy|Salisbury|Instamash|Dandy|Bloatfly|Gecko|Microfusion|EnergyCell|Electron)', re.I)
    small = [k for k in small if good.match(k)] or small
    def side(nbig, nsmall, mult, seed):
        r = np.random.default_rng(seed)
        names = list(r.choice(big, nbig, replace=False)) + list(r.choice(small, nsmall, replace=False))
        rows = []
        for k in names:
            pic, w, h, cat = items[k]
            v = float(r.integers(20, 900)) if w * h > 1 else round(float(r.uniform(0.2, 25)), 1)
            c = 1 if w * h > 1 else int(r.integers(1, 80))
            rows.append(dict(pic='FORESKIN\\Addons\\SACK\\Items\\%s.dds' % pic, w=w, h=h, cat=cat,
                             price=round(v * mult, 1), count=c, name=k))
        return rows
    if not items:
        return dict(title='no S.A.C.K. items.ini found', trader=[], stash=[])
    return dict(title='Moira Brown   -   TRADER CAPS 497   -   YOUR CAPS 1804   -   DISCOUNT 0',
                trader=side(14, 40, 1.0, 3), stash=side(22, 110, 0.15, 5))


def read_snapshot(path):
    """snapshot.ini (game) / preview_sample.ini: [Bank] Title=..., [T] / [S] Item<n>=pic|w|h|cat|price|count"""
    cp = read_ini(path)
    snap = dict(title=cp.get('Bank', 'Title', fallback='.'), trader=[], stash=[])
    for sec, key in (('T', 'trader'), ('S', 'stash')):
        if not cp.has_section(sec):
            continue
        for k, v in cp.items(sec):
            p = v.split('|')
            if len(p) >= 6:
                snap[key].append(dict(pic=p[0], w=int(float(p[1])), h=int(float(p[2])), cat=int(float(p[3])),
                                      price=float(p[4]), count=int(float(p[5])),
                                      name=p[6] if len(p) > 6 else 'item',
                                      x=int(float(p[7])) if len(p) > 8 else None,
                                      y=int(float(p[8])) if len(p) > 8 else None))
    return snap


def write_sample(snap, path):
    lines = ['; B.A.N.K. preview sample (tools/bank/preview.py). [T] trader, [S] stash:',
             '; Item<n>=picture|cells across|cells down|colour category 0-8|price|count|name', '[Bank]',
             'Title=' + snap['title']]
    for sec, key in (('T', 'trader'), ('S', 'stash')):
        lines.append('[%s]' % sec)
        for i, r in enumerate(snap[key]):
            lines.append('Item%d=%s|%d|%d|%d|%g|%d|%s' % (i, r['pic'], r['w'], r['h'], r['cat'], r['price'], r['count'],
                                                         r.get('name', 'item')))
    open(path, 'w').write('\n'.join(lines) + '\n')


def pack(rows, cols=10):
    """first fit, biggest first, in one tall grid 10 wide (like Pack.gek since M8). Returns [(row, x, y)], rows."""
    g = np.zeros((0, cols), bool)
    out = []
    for r in sorted(rows, key=lambda r: (-(r['w'] * r['h']), -r['h'])):
        w, h = min(r['w'], cols), r['h']
        if r.get('x') is not None:
            out.append((r, r['x'], r['y']))
            continue
        y = 0
        while True:
            if len(g) < y + h:
                g = np.vstack([g, np.zeros((y + h - len(g), cols), bool)])
            hit = next((x for x in range(cols - w + 1) if not g[y:y + h, x:x + w].any()), None)
            if hit is not None:
                g[y:y + h, hit:hit + w] = True
                out.append((dict(r, w=w, h=h), hit, y))
                break
            y += 1
    return out, len(g)


SCROLL = [0]
SACK_CAT = [None]   # the item cells' colours from S.A.C.K.'s addon.ini, mixed as SackCol.gek does


def sack_cell_colours(assets):
    raw = assets.get('config/FORESKIN/Addons/SACK/addon.ini')
    if not raw:
        return None
    pal = {}
    for line in raw.decode('latin-1').splitlines():
        m = re.match(r'\s*(Sack\w+)\s*=\s*([\d, ]+)$', line)
        if m:
            pal[m.group(1)] = [int(v) for v in re.split(r'[, ]+', m.group(2).strip())]
    def mix(v, under):
        a = v[3] / 255 if len(v) > 3 else 1
        return [c * a + u * (1 - a) for c, u in zip(v[:3], under)]
    under = mix(pal.get('SackCell', [16, 18, 20, 180]), [20, 20, 20])
    out = []
    for k in ('Default', 'Blue', 'Yellow', 'Black', 'Grey', 'Orange', 'Violet', 'Green', 'Red'):
        v = pal.get('SackCat' + k)
        if not v or len(v) < 3:
            out.append(None)
            continue
        r, g, b = (int(x + 0.5) for x in mix(v, under))
        out.append(r * 65536 + g * 256 + b)
    return out
ZONE = [0]


def price_str(p):
    if p <= 0:
        return '--'
    if p < 1:
        return '%.1f' % p
    return '%.0f' % p


def apply_state(top, snap, style_ini, layout, tab, deal, hover):
    B = 'BANK'
    setv(top, B, 'visible', 1)
    setv(top, B, '_tab', 0 if tab == 'buy' else 1)
    setv(top, B, '_hz', ZONE[0])
    setv(top, 'BANK/TbOn', 'x', layout.get('BuyX' if tab == 'buy' else 'SellX', 630))
    setv(top, 'BANK/Ttl', 'string', snap['title'])
    cat = [int(style_ini.get('CellCat%d' % i, 0x1A1C1E)) for i in range(9)]
    if SACK_CAT[0]:
        cat = [s if s is not None else c for s, c in zip(SACK_CAT[0], cat)]
    in_deal = []
    for g, key, cs in (('T', 'trader', layout.get('TCell', 56)), ('S', 'stash', layout.get('SCell', 56))):
        allp, nrows = pack(snap[key])
        sc = max(0.0, min(float(SCROLL[0]), nrows - 13.0))
        off = int(sc)
        fo = (sc - off) * cs
        # smooth scroll, like Page.gek / Scroll.gek: the items touching rows off .. off + 13 get _cy / _ch, the
        # frame moves them up by _fo and cuts them to the view
        placed = [(r, x, y) for r, x, y in allp if y < off + 14 and y + r['h'] > off][:140]
        side = 0 if g == 'T' else 1
        cheap = sorted(range(len(placed)), key=lambda k: placed[k][0]['price'] * placed[k][0]['count'])[:3]
        for k, (r, x, y) in enumerate(placed):
            c = 'BANK/%s/C%d' % (g, k)
            tp, bt = max(y, off), min(y + r['h'], off + 13)
            setv(top, c, 'x', x * cs); setv(top, c, '_cy', (y - off) * cs)
            setv(top, c, '_w', r['w'] * cs); setv(top, c, '_ch', r['h'] * cs)
            setv(top, c, '_ix', 4); setv(top, c, '_iy', 4)
            setv(top, c, '_iw', r['w'] * cs - 7); setv(top, c, '_ih', r['h'] * cs - 7)
            setv(top, c + '/I', 'filename', r['pic'])
            dimmed = deal and side == (0 if tab == 'buy' else 1) and k in cheap
            if dimmed:
                in_deal.append(r)
            setv(top, c + '/I', 'alpha', 70 if dimmed else 255)
            setv(top, c + '/Sw', 'visible', 1 if dimmed else 0)
            col = cat[r['cat'] if 0 <= r['cat'] <= 8 else 0]
            setv(top, c + '/B', 'red', col >> 16); setv(top, c + '/B', 'green', (col >> 8) & 255)
            setv(top, c + '/B', 'blue', col & 255)
            setv(top, c + '/P', 'string', price_str(r['price']))
            n = r['count']
            setv(top, c + '/N', 'string', 'A LOT' if side == 0 and n >= 20 else (str(n) if n > 1 else ' '))
            setv(top, c, '_on', 1)
            if hover is not None and g == 'T' and k == hover:
                for t, v in (('x', x * cs), ('width', r['w'] * cs), ('visible', 1)):
                    setv(top, 'BANK/T/Hv', t, v)
                setv(top, 'BANK/T', '_hy', (y - off) * cs); setv(top, 'BANK/T', '_hh', r['h'] * cs)
                setv(top, 'BANK/Info', 'string', 'BUY  %s  x%d  -  %s caps each  (value %.0f)' % (
                    r.get('name', 'item'), r['count'], price_str(r['price']), r['price']))
                # owner fix 18:32x: the tooltip as Tick.gek places it (cursor in the cell's middle, +12 / +16)
                gx0, gy0 = layout.get('TGridX', 14), layout.get('TGridY', 78)
                setv(top, 'BANK/Tip/TipN', 'string', r.get('label') or r.get('name', 'item'))
                setv(top, 'BANK/Tip/TipP', 'string', price_str(r['price']))
                setv(top, 'BANK/Tip', 'x', gx0 + x * cs + r['w'] * cs / 2 + 12)
                setv(top, 'BANK/Tip', 'y', gy0 + (tp - off) * cs + (bt - tp) * cs / 2 + 16)
                setv(top, 'BANK/Tip', 'visible', 1)
        setv(top, 'BANK/%sPg' % g, 'string', ' ')
        setv(top, 'BANK/%s' % g, '_rows', nrows)
        setv(top, 'BANK/%s' % g, '_pgn', max(1.0, nrows / 13.0))
        setv(top, 'BANK/%s' % g, '_pg', off)
        setv(top, 'BANK/%s' % g, '_sc', sc)
        setv(top, 'BANK/%s' % g, '_fo', fo)
        # filter buttons (Pack.gek): which filters have items on this side, guessed from the EditorID
        has = [0] * 6
        for r in snap[key]:
            n = r.get('name', '').lower()
            f = 1 if n.startswith('weap') else 2 if n.startswith('ammo') else 3 if re.match(r'(armor|outfit|helmet|hat)', n) \
                else 4 if re.match(r'(stim|med|rad|buff|psycho|jet|mentats|food|whiskey|beer|nuka|sunset|purified|water)', n) else 5
            has[f] = 1
        has[0] = 1 if any(has[1:]) else 0
        for i in range(6):
            setv(top, 'BANK/' + g, '_h%d' % i, has[i])
    # the deal
    dc = layout.get('DCell', 76)
    if in_deal:
        rows = [dict(r, w=min(r['w'], 5), h=min(r['h'], 9), x=None) for r in in_deal]
        total = 0
        dp, _ = pack(rows, 5)
        for k, (r, x, y) in enumerate([e for e in dp if e[2] + e[0]['h'] <= 9][:45]):
            c = 'BANK/D/C%d' % k
            setv(top, c, 'x', x * dc); setv(top, c, 'y', y * dc)
            setv(top, c, '_w', r['w'] * dc); setv(top, c, '_h', r['h'] * dc)
            setv(top, c, '_ix', 4); setv(top, c, '_iy', 4)
            setv(top, c, '_iw', r['w'] * dc - 7); setv(top, c, '_ih', r['h'] * dc - 7)
            setv(top, c + '/I', 'filename', r['pic']); setv(top, c + '/I', 'alpha', 255)
            setv(top, c + '/Sw', 'visible', 0)
            col = cat[r['cat'] if 0 <= r['cat'] <= 8 else 0]
            setv(top, c + '/B', 'red', col >> 16); setv(top, c + '/B', 'green', (col >> 8) & 255)
            setv(top, c + '/B', 'blue', col & 255)
            line = r['price'] * r['count']
            total += line
            setv(top, c + '/P', 'string', price_str(line))
            setv(top, c + '/N', 'string', str(r['count']) if r['count'] > 1 else ' ')
            setv(top, c, 'visible', 1)
        setv(top, B, '_dn', len(in_deal))
        setv(top, 'BANK/DlT', 'visible', 0)
        t = '%.0f' % total
        setv(top, 'BANK/DlTot', 'string', t)
        if tab == 'buy':
            setv(top, 'BANK/DlSum', 'string', 'YOU PAY  ' + t)
            setv(top, 'BANK/DlCap', 'string', 'your caps after the deal: %.0f' % (1804 - total))
        else:
            setv(top, 'BANK/DlSum', 'string', 'YOU RECEIVE  ' + t)
            setv(top, 'BANK/DlCap', 'string', 'trader caps after the deal: %.0f' % (497 - total))
        setv(top, 'BANK/Info', 'string', 'IN THE DEAL - drag more items, SPACE or DEAL! to trade')

# ---------------------------------------------------------------- drawing
class Canvas:
    def __init__(self, assets, w, h):
        self.a = assets
        self.img = np.zeros((h, w, 3), np.float32)
        self.tex = {}
        self.fonts = {}
        self.missing = set()
        self.font_rel = assets.font_files()

    def texture(self, fn):
        key = fn.lower()
        if key not in self.tex:
            raw = self.a.get('textures/' + fn.replace('\\', '/'))
            if raw is None:
                self.missing.add(fn)
                self.tex[key] = None
            else:
                try:
                    self.tex[key] = load_texture(raw)
                except Exception as e:
                    self.missing.add(fn + ' (%s)' % e)
                    self.tex[key] = None
        return self.tex[key]

    def font(self, n):
        if n not in self.fonts:
            try:
                self.fonts[n] = Font(self.a, self.font_rel.get(n, ''))
            except Exception as e:
                self.missing.add('font %d (%s)' % (n, e))
                self.fonts[n] = None
        return self.fonts[n]

    def blit(self, rgba, x, y):
        """premultiplied-free 'over' of an RGBA float array at pixel x, y"""
        h, w = rgba.shape[:2]
        H, W = self.img.shape[:2]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        s = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
        a = s[..., 3:4]
        d = self.img[y0:y1, x0:x1]
        d *= 1 - a
        d += s[..., :3] * a

    def image(self, fn, x, y, w, h, rgb, alpha, zoom=-1.0, cx=0.0, cy=0.0):
        t = self.texture(fn)
        X0, Y0 = round(x * PX), round(y * PX)
        X1, Y1 = round((x + w) * PX), round((y + h) * PX)
        pw, ph = X1 - X0, Y1 - Y0
        if pw <= 0 or ph <= 0 or alpha <= 0:
            return
        if t is None:
            src = np.ones((ph, pw, 4), np.float32)
            src[..., :3] = (1, 0, 1)
        else:
            im = Image.fromarray((t * 255).astype(np.uint8), 'RGBA')
            if zoom >= 0:
                # a fixed zoom: the texture at zoom / 100 units per texture pixel, moved by cropx / cropy, cut to w x h
                k = zoom / 100.0 * PX
                im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR)
                ox, oy = round(cx * PX), round(cy * PX)
                canvas = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
                canvas.paste(im, (-ox, -oy))
                im = canvas
            else:
                im = im.resize((pw, ph), Image.BILINEAR)
            src = np.asarray(im, np.float32) / 255.0
            src = src.copy()
        src[..., :3] *= np.array(rgb, np.float32) / 255.0
        src[..., 3] *= min(255, max(0, alpha)) / 255.0
        self.blit(src, X0, Y0)

    def text(self, s, fontn, x, y, zoom, justify, rgb, alpha, wrap):
        f = self.font(int(fontn))
        if f is None or alpha <= 0 or not s:
            return
        sc = zoom / 100.0 * TEXT_K          # units per font px
        lines = []
        for para in s.split('\n'):
            if wrap and wrap > 0:
                cur = ''
                for word in para.split(' '):
                    t = (cur + ' ' + word) if cur else word
                    if cur and f.width(t) * sc > wrap:
                        lines.append(cur)
                        cur = word
                    else:
                        cur = t
                lines.append(cur)
            else:
                lines.append(para)
        top = y + TEXT_TOP.get(int(fontn), TEXT_TOP_DEFAULT * f.line) * sc
        col = np.array(rgb, np.float32) / 255.0
        H, W = f.tex.shape[:2]
        for li, line in enumerate(lines):
            bs = line.encode('cp1252', 'replace')
            lw = f.width(line) * sc
            if int(justify) == 2:
                px = x - lw / 2
            elif int(justify) == 4:
                px = x - lw
            else:
                px = x
            ly = top + li * f.line * sc
            for ch in bs:
                g = f.g[ch]
                if g['w'] > 0 and g['h'] > 0:
                    u0, v0, u1, v1 = g['box']
                    gx = px + g['kl'] * sc
                    gy = ly + (f.asc - g['base']) * sc
                    X0, Y0 = round(gx * PX), round(gy * PX)
                    pw = max(1, round(g['w'] * sc * PX))
                    ph = max(1, round(g['h'] * sc * PX))
                    crop = f.tex[int(round(v0)):int(round(v1)), int(round(u0)):int(round(u1))]
                    if crop.size:
                        im = Image.fromarray((crop[..., 3] * 255).astype(np.uint8), 'L').resize((pw, ph), Image.LANCZOS)
                        a = np.asarray(im, np.float32)[..., None] / 255.0 * (min(255, alpha) / 255.0)
                        src = np.concatenate([np.broadcast_to(col, (ph, pw, 3)), a], 2)
                        self.blit(src, X0, Y0)
                px += f.adv(ch) * sc


def collect(top):
    """visible drawable tiles with absolute x, y and summed depth"""
    out = []
    def walk(t, ox, oy, od, vis):
        if t.tag != 'root':
            v = get(t, 'visible', 1.0)
            if num(v) == 0:
                return
            ox += num(get(t, 'x', 0.0))
            oy += num(get(t, 'y', 0.0))
            od += num(get(t, 'depth', 0.0))
            if t.tag in ('image', 'text'):
                out.append((od, t.order, t, ox, oy))
        for k in t.kids:
            walk(k, ox, oy, od, vis)
    walk(top, 0, 0, 0, True)
    out.sort(key=lambda e: (e[0], e[1]))
    return out


def colour(t):
    return (num(get(t, 'red', 255.0)), num(get(t, 'green', 255.0)), num(get(t, 'blue', 255.0)))


def bright_scene():
    y = np.linspace(0, 1, SCREEN[1])[:, None, None]
    x = np.linspace(0, 1, SCREEN[0])[None, :, None]
    sky = np.array([0.55, 0.72, 0.92]) * (1 - y) + np.array([0.95, 0.9, 0.8]) * y
    sand = np.array([0.86, 0.74, 0.55]) * (0.85 + 0.15 * np.sin(x * 40 + y * 9))
    img = np.where(y < 0.45, sky, sand)
    return np.broadcast_to(img, (SCREEN[1], SCREEN[0], 3)).astype(np.float32)


BACKDROP = [None]


INFO = [None]
MENU = [None]   # M9: 'grid' / 'deal' item menu, 'amount' picker (Ctx.gek)
FRAME_WH = [1640, 880]   # the BANK rect's width / height (render)
INSPECT = [None]   # owner request 2026-12-14: the INSPECT window (Isp.gek) with an armor / aid / weapon sample
ISP_SAMPLES = {
    'armor': ('NCR Trooper Armor', 'Apparel > Body', 'FORESKIN\\Addons\\SACK\\Items\\ac0bedca.dds', 3, 2, 'Body wear.'),
    'aid': ('Salisbury Steak', 'Aid > Food', 'FORESKIN\\Addons\\SACK\\Items\\8e9cf7c3.dds', 1, 1, 'Food.'),
    'weapon': ('Proton Axe', 'Weapons > Melee', 'FORESKIN\\Addons\\SACK\\Items\\347b1424.dds', 6, 2,
               'A heavy axe whose blade is wrapped in a proton field. Every hit drains a little charge and the '
               'target\'s energy weapons spark and fail.'),
}
TSEARCH = [None]
# owner request 2026-12-13: --info armor|aid|weapon fills the Inf panel the way Info.gek does (sample numbers)
INFO_SAMPLES = {
    'armor': dict(rows=[('Damage resist', '13', 'st_shield'), ('Damage threshold', '9', 'st_shield'),
                        ('Condition', '532/760', 'st_cnd'), ('Armor class', 'Medium', 'st_shield')],
                  r3=('14.00', '132', '9.4'), eff='Fire Resis. +20, Crit. Chan. +5, Sneak -5'),
    'aid': dict(rows=[('Addiction chance', '4 %', 'st_add')], r3=('1.00', '20', '20.0'),
                eff='H2O +100, PER -1, INT -1, Rad. Resis. +10, Rads -75 (-1x1.2m), STR +2'),
    'weapon': dict(rows=[('Damage', '34', 'st_dmg'), ('DPS', '98', 'st_dps'), ('Condition', '412/750', 'st_cnd'),
                         ('Ammo', '5.56mm Round', 'cat_ammo')], r3=('7.00', '115', '16.4'), eff=''),
}
TONES = {0: (200, 202, 202), 1: (176, 24, 24), 2: (110, 154, 90)}


def fill_info(top, kind):
    """what Info.gek / InfRow.gek write: rows K0.. from the top (glyph, NAME, value, tone), the rest hidden"""
    d, P = INFO_SAMPLES[kind], 'BANK/Inf/'
    setv(top, 'BANK/Inf', 'visible', 1)
    setv(top, 'BANK/InfHint', 'visible', 0)
    rows = [(n, v, ic, 0) for n, v, ic in d['rows']]
    rows += [(n, v, ic, 0) for n, v, ic in zip(('Weight', 'Value', 'Value / weight'), d['r3'], ('st_wg', 'cur', 'st_vw'))]
    for part in (p.strip() for p in d['eff'].split(',') if p.strip()):
        cut = [i for i in (part.find(' +'), part.find(' -')) if i > 0]
        if cut:
            i = min(cut)
            tone = 1 if part[i+1] == '-' else 2
            if part[:i] == 'Rads':
                tone = 3 - tone
            rows.append((part[:i], part[i+1:], 'st_fx', tone))
        else:
            rows.append((part, ' ', 'st_fx', 0))
    for k, (n, v, ic, tone) in enumerate(rows[:10]):
        q = P + 'K%d/' % k
        setv(top, q + 'Ic', 'filename', 'FORESKIN\\Addons\\BANK\\icons\\%s.dds' % ic)
        setv(top, q + 'L', 'string', n.upper())
        setv(top, q + 'V', 'string', v)
        for ch, c in zip(('red', 'green', 'blue'), TONES[tone]):
            setv(top, q + 'V', ch, c)
        setv(top, P + 'K%d' % k, 'visible', 1)


def info_rows(kind):
    d = INFO_SAMPLES[kind]
    rows = [(n, v, ic, 0) for n, v, ic in d['rows']]
    rows += [(n, v, ic, 0) for n, v, ic in zip(('Weight', 'Value', 'Value / weight'), d['r3'], ('st_wg', 'cur', 'st_vw'))]
    for part in (p.strip() for p in d['eff'].split(',') if p.strip()):
        cut = [i for i in (part.find(' +'), part.find(' -')) if i > 0]
        if cut:
            i = min(cut)
            tone = 1 if part[i+1] == '-' else 2
            if part[:i] == 'Rads':
                tone = 3 - tone
            rows.append((part[:i], part[i+1:], 'st_fx', tone))
        else:
            rows.append((part, ' ', 'st_fx', 0))
    return rows


def fill_inspect(top, kind):
    """what Isp.gek writes: name, path, weight, the picture (cells' shape kept), the rows in two columns, the
    description when there is one; centred on the frame"""
    name, path, pic, w, h, desc = ISP_SAMPLES[kind]
    P = 'BANK/Isp'
    setv(top, P + '/N', 'string', name)
    setv(top, P + '/Pa', 'string', path)
    setv(top, P + '/Wg', 'string', INFO_SAMPLES[kind]['r3'][0])
    s = min(406 / w, 195 / h, 110)
    iw, ih = int(w * s), int(h * s)
    for k, v in (('filename', pic), ('width', iw), ('height', ih), ('x', 1 + (478 - iw) // 2), ('y', 40 + (230 - ih) // 2)):
        setv(top, P + '/I', k, v)
    rows = info_rows(kind)[:16]
    half = (len(rows) + 1) // 2
    for k, (n, v, ic, tone) in enumerate(rows):
        q = P + '/Rows/K%d' % k
        setv(top, q + '/Ic', 'filename', 'FORESKIN\\Addons\\BANK\\icons\\%s.dds' % ic)
        setv(top, q + '/L', 'string', n.upper())
        setv(top, q + '/V', 'string', v)
        for ch, c in zip(('red', 'green', 'blue'), TONES[tone]):
            setv(top, q + '/V', ch, c)
        setv(top, q, 'x', 8 if k < half else 243)
        setv(top, q, 'y', 278 + 21 * (k if k < half else k - half))
        setv(top, q, 'visible', 1)
    hh = 278 + 21 * half + 4
    # 2026-12-15: always a description (IspDsc.gek falls back to an auto line); height as Isp.gek estimates it
    setv(top, P + '/DR', 'y', hh); setv(top, P + '/D', 'y', hh + 6)
    setv(top, P + '/D', 'string', desc or 'An item.')
    setv(top, P + '/DR', 'visible', 1); setv(top, P + '/D', 'visible', 1)
    hh += 17 * ((len(desc or 'An item.') + 74) // 75) + 12
    hh += 4
    setv(top, P, '_h', hh)
    setv(top, P, 'x', (FRAME_WH[0] - 480) // 2)
    setv(top, P, 'y', max(0, (FRAME_WH[1] - hh) // 2 - 20))
    setv(top, P, 'visible', 1)


def fill_menu(top, kind):
    """what Ctx.gek writes: the item menu at a showcase item (BUY), or the amount picker, the second row hovered"""
    x, y = 300, 330
    if kind == 'amount':
        setv(top, 'BANK/Amt', 'x', x); setv(top, 'BANK/Amt', 'y', y)
        # owner fix 21:5x: the Tarkov split dialog - Ctx.gek's knob / fill placement (12 of 40, 38 caps each)
        setv(top, 'BANK/Amt/N', 'string', 'MERCENARY COMBAT VEST')
        setv(top, 'BANK/Amt/Q', 'string', '12')
        setv(top, 'BANK/Amt/M', 'string', '/ 40')
        setv(top, 'BANK/Amt/P', 'string', '456')
        kx = 12 + round(11 / 39 * (168 - 7))
        setv(top, 'BANK/Amt/Kn', 'x', kx)
        setv(top, 'BANK/Amt/Fl', 'width', kx - 12 + 3)
        setv(top, 'BANK/Amt/B2/H', 'visible', 1)
        setv(top, 'BANK/Amt', 'visible', 1)
        return
    rows = (('ADD TO DEAL', 1, 'ctx_add', 0), ('ADD AMOUNT', 1, 'ctx_amt', 1), ('INSPECT', 1, 'ctx_info', 0)) \
        if kind == 'grid' else (('CHANGE AMOUNT', 0, 'ctx_amt', 1), ('REMOVE', 1, 'ctx_rm', 0))
    for i, (t, on, ic, more) in enumerate(rows):
        q = 'BANK/Ctx/R%d' % i
        setv(top, q, 'visible', 1)
        for n in ('T', 'TH'):
            setv(top, q + '/' + n, 'string', t)
        setv(top, q + '/Ic', 'filename', 'FORESKIN\\Addons\\BANK\\icons\\%s.dds' % ic)
        setv(top, q + '/Gt', 'visible', more)
        for n in ('T', 'Ic', 'Gt'):
            setv(top, q + '/' + n, 'alpha', 255 if on else 100)
    setv(top, 'BANK/Ctx/R%d/H' % (len(rows) - 1), 'visible', 1)
    setv(top, 'BANK/Ctx', '_h', 1 + 19 * len(rows))
    setv(top, 'BANK/Ctx', 'x', x); setv(top, 'BANK/Ctx', 'y', y)
    setv(top, 'BANK/Ctx', 'visible', 1)
    setv(top, 'BANK', '_pin', 1)


def render(frame_xml, style_ini_path, snap, assets, tab='buy', deal=False, hover=None, background=None):
    global FRAME_X, FRAME_Y
    src = open(frame_xml, encoding='cp1252', errors='replace').read()
    # owner fix 18:29x: placed like Make.gek - centred on the screen by the BANK rect's own width and height
    m = re.search(r'<rect name="BANK">.*?<width>(\d+)</width><height>(\d+)</height>', src)
    fw, fh = (int(m.group(1)), int(m.group(2))) if m else (1640, 880)
    FRAME_WH[:] = [fw, fh]
    FRAME_X, FRAME_Y = (SCREEN[0] / PX - fw) // 2, (960 - fh) // 2
    top = parse(src)
    sty = read_ini(style_ini_path) if style_ini_path and os.path.isfile(style_ini_path) else None
    runtime = dict(sty.items('Runtime')) if sty and sty.has_section('Runtime') else {}
    layout = {k: num(v) for k, v in sty.items('Layout')} if sty and sty.has_section('Layout') else {}
    layout.setdefault('TCell', layout.get('TGridCell', 56))
    for k in list(layout):
        if k.endswith('Cell') or k.endswith('GridCell'):
            pass
    lay = dict(layout)
    lay['TCell'] = layout.get('TCell', 56)
    lay['SCell'] = layout.get('SCell', 56)
    lay['DCell'] = layout.get('DCell', 76)
    if TSEARCH[0]:
        # owner request 2026-12-14: the trader's SEARCH box typed (Pack.gek keeps names containing it, any case)
        q = TSEARCH[0].upper()
        snap = dict(snap, trader=[r for r in snap['trader']
                                  if q in (r.get('label') or r.get('name', '')).upper()])
    apply_state(top, snap, runtime, lay, tab, deal, hover)
    if TSEARCH[0]:
        setv(top, 'BANK/TrQt', 'string', TSEARCH[0].upper())
        setv(top, 'BANK/TrQx', 'visible', 1)
    if INFO[0]:
        fill_info(top, INFO[0])
    if MENU[0]:
        fill_menu(top, MENU[0])
    if INSPECT[0]:
        fill_inspect(top, INSPECT[0])
    cv = Canvas(assets, *SCREEN)
    TEXSIZE[0] = lambda fn: (lambda t: (t.shape[1], t.shape[0]) if t is not None else None)(cv.texture(fn))
    bd = BACKDROP[0] or os.path.join(assets.cache, 'backdrop.jpg')
    if background is None and bd == 'bright':
        background = bright_scene()
    elif background is None and os.path.isfile(bd):
        b = Image.open(bd).convert('RGB')
        if b.size == SCREEN:
            background = np.asarray(b, np.float32) / 255.0
    if background is not None:
        cv.img[:] = background
    else:
        cv.img[:] = (0.07, 0.065, 0.06)
    # owner fix 18:32x: a text tile's width trait is its rendered width in game (the tooltip box reads it)
    def walk(t):
        yield t
        for k in t.kids:
            yield from walk(k)
    for t in walk(top):
        if t.tag == 'text' and 'width' not in t.traits:
            f = cv.font(int(num(get(t, 'font', 1.0))))
            st = str(get(t, 'string', ''))
            if f is not None and st.strip():
                el = ET.Element('width')
                el.text = str(f.width(st) * num(get(t, 'zoom', 100.0)) / 100.0 * TEXT_K)
                t.traits['width'] = el
    for t in walk(top):
        t.memo.clear()
    for depth, order, t, x, y in collect(top):
        x += FRAME_X
        y += FRAME_Y
        a = num(get(t, 'alpha', 255.0))
        if t.tag == 'image':
            fn = get(t, 'filename', '')
            if not fn:
                continue
            cv.image(fn, x, y, num(get(t, 'width', 0.0)), num(get(t, 'height', 0.0)), colour(t), a,
                     num(get(t, 'zoom', -1.0)), num(get(t, 'cropx', 0.0)), num(get(t, 'cropy', 0.0)))
        else:
            s = get(t, 'string', '')
            cv.text(str(s), num(get(t, 'font', 1.0)), x, y, num(get(t, 'zoom', 100.0)), num(get(t, 'justify', 1.0)),
                    colour(t), a, num(get(t, 'wrapwidth', 0.0)))
    img = Image.fromarray((np.clip(cv.img, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
    return img, cv.missing


def find_inputs(folder, style):
    cands = [(os.path.join(folder, 'Frame_%s.xml' % style), os.path.join(folder, 'Style_%s.ini' % style)),
             (os.path.join(folder, 'bank/menus/prefabs/BANK/Frame_%s.xml' % style),
              os.path.join(folder, 'bank/Config/FORESKIN/Addons/BANK/Style_%s.ini' % style))]
    for f, s in cands:
        if os.path.isfile(f):
            return f, s
    sys.exit('no Frame_%s.xml in %s' % (style, folder))


def main():
    sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', nargs='?')
    ap.add_argument('--style', default='A')
    ap.add_argument('--tab', default='buy', choices=('buy', 'sell'))
    ap.add_argument('--zone', type=int, default=0, help='hover zone _hz (1 BUY, 2 SELL, 8 clear; shaped hovers)')
    ap.add_argument('--scroll', type=float, default=0, help='rows scrolled in the trader and stash grids, may be fractional (smooth scroll)')
    ap.add_argument('--deal', action='store_true', help='put three items into the deal (DEAL active, deal grid)')
    ap.add_argument('--hover', type=int, help='hover frame on trader cell N')
    ap.add_argument('--tsearch', help="text typed into the trader's SEARCH box")
    ap.add_argument('--menu', choices=('grid', 'deal', 'amount'), help='M9: the item menu or the amount picker')
    ap.add_argument('--inspect', choices=('armor', 'aid', 'weapon'), help='the INSPECT window with a sample item')
    ap.add_argument('--info', choices=('armor', 'aid', 'weapon'), help='show the item info panel with sample stats')
    ap.add_argument('--snapshot', help='snapshot.ini from the game')
    ap.add_argument('--sample', action='store_true', help='use the bundled / built-in sample, not the game snapshot')
    ap.add_argument('--out')
    ap.add_argument('--crop', help='X,Y,W,H in frame units: also write <out>_crop.png, zoomed')
    ap.add_argument('--zoom', type=int, default=4)
    ap.add_argument('--assets', help='asset cache folder (default preview_assets next to this script)')
    ap.add_argument('--watch', action='store_true', help='render again whenever an input changes (opens imv too)')
    ap.add_argument('--show', action='store_true', help='open the pictures in imv (auto-reloads when they change)')
    ap.add_argument('--backdrop', help='picture behind the frame (default preview_assets/backdrop.jpg); "bright" = a sunny test scene')
    ap.add_argument('--no-sheet', action='store_true', help='skip render_<X>_all.png (four states in one picture)')
    a = ap.parse_args()
    SCROLL[0] = a.scroll
    INFO[0] = a.info
    MENU[0] = a.menu
    INSPECT[0] = a.inspect
    TSEARCH[0] = a.tsearch
    ZONE[0] = a.zone

    folder = a.folder
    BACKDROP[0] = a.backdrop
    if not folder:
        folder = HERE if os.path.isfile(os.path.join(HERE, 'Frame_%s.xml' % a.style)) else os.path.normpath(
            os.path.join(HERE, '..', '..'))
    frame, style_ini = find_inputs(folder, a.style)
    assets = Assets(a.assets or os.path.join(HERE, 'preview_assets'))
    SACK_CAT[0] = sack_cell_colours(assets)
    out = a.out or os.path.join(folder if os.path.isfile(os.path.join(folder, 'Frame_%s.xml' % a.style)) else HERE,
                                'render_%s.png' % a.style)

    def snapshot():
        game_snap = os.path.join(GAME, 'overwrite', 'config', 'FORESKIN', 'Addons', 'BANK', 'snapshot.ini')
        for p in ([a.snapshot] if a.snapshot else []) + ([] if a.sample else [game_snap]):
            if p and os.path.isfile(p):
                return read_snapshot(p), p
        for p in (os.path.join(HERE, 'preview_sample.ini'), os.path.join(folder, 'preview_sample.ini')):
            if os.path.isfile(p):
                return read_snapshot(p), p
        s = builtin_sample(assets)
        p = os.path.join(HERE, 'preview_sample.ini')
        write_sample(s, p)
        return s, p + ' (new)'

    def once():
        snap, src = snapshot()
        t0 = time.time()
        img, missing = render(frame, style_ini, snap, assets, a.tab, a.deal, a.hover)
        img.save(out)
        msg = 'wrote %s' % out
        if not a.no_sheet:
            states = (('BUY', 'buy', False, None), ('SELL', 'sell', False, None),
                      ('BUY + 3 items in the deal', 'buy', True, None), ('hover on an item', 'buy', False, 0))
            sheet = Image.new('RGB', SCREEN, (0, 0, 0))
            hw, hh = SCREEN[0] // 2, SCREEN[1] // 2
            from PIL import ImageDraw
            for i, (label, tab, deal, hov) in enumerate(states):
                im, m2 = render(frame, style_ini, snap, assets, tab, deal, hov)
                missing |= m2
                im = im.resize((hw, hh), Image.LANCZOS)
                ImageDraw.Draw(im).text((10, 6), label, fill=(255, 210, 60), font_size=26)
                sheet.paste(im, ((i % 2) * hw, (i // 2) * hh))
            sp = os.path.splitext(out)[0] + '_all.png'
            sheet.save(sp)
            msg += ' and ' + sp
        msg += ' (%.1f s, %s, data %s)' % (time.time() - t0, os.path.basename(frame), src)
        if a.crop:
            x, y, w, h = [float(v) for v in a.crop.split(',')]
            box = [round((x + FRAME_X) * PX), round((y + FRAME_Y) * PX), round((x + w + FRAME_X) * PX),
                   round((y + h + FRAME_Y) * PX)]
            c = img.crop(box)
            c = c.resize((c.width * a.zoom, c.height * a.zoom), Image.NEAREST)
            cp = os.path.splitext(out)[0] + '_crop.png'
            c.save(cp)
            msg += ', crop ' + cp
        print(msg)
        for m in sorted(missing):
            print('  missing:', m)

    def show():
        import subprocess
        viewer = shutil.which('imv') or shutil.which('imv-wayland')
        pics = [out] + ([] if a.no_sheet else [os.path.splitext(out)[0] + '_all.png'])
        if viewer:
            subprocess.Popen([viewer] + pics, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            print('opened in imv (left / right arrow: next picture; it reloads when the file changes)')
        else:
            print('open', ' and '.join(pics), 'in an image viewer')

    if not a.watch:
        once()
        if a.show:
            show()
        return
    gen = os.path.join(folder, 'gen_frame.py') if os.path.isfile(os.path.join(folder, 'gen_frame.py')) \
        else os.path.join(folder, 'tools', 'bank', 'gen_frame.py')
    watched = [frame, style_ini, gen]
    stamp = None
    shown = False
    print('watching', ', '.join(os.path.basename(p) for p in watched), '- Ctrl+C stops')
    while True:
        cur = tuple(os.path.getmtime(p) if os.path.isfile(p) else 0 for p in watched)
        if cur != stamp:
            if stamp is not None and cur[2] != stamp[2] and os.path.isfile(gen):
                # gen_frame.py changed: write the frame first (flat into a hand-off folder, else the repo)
                import subprocess
                args = [sys.executable, gen] + ([folder] if os.path.dirname(gen) == folder else [])
                r = subprocess.run(args, capture_output=True, text=True)
                print((r.stdout + r.stderr).strip()[-400:])
                cur = tuple(os.path.getmtime(p) if os.path.isfile(p) else 0 for p in watched)
            stamp = cur
            try:
                once()
            except Exception as e:
                print('render failed:', e)
            if not shown:
                show()
                shown = True
        time.sleep(1)


if __name__ == '__main__':
    main()
