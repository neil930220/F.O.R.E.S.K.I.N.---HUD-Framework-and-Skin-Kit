"""The parts of the game FORESKIN's scripts talk to: the HUD's tile tree with its live formulas, ini files, a clock.

    s = Sim([mod folders, first wins], skin='CRT')
    s.build()                 runs FORESKIN's own Loader.gek on the skin
    s.set(HPCur=120, HPRatio=0.6)
    s.tick()                  texts, fades, prompt rows ... the framework's own per-frame scripts
    s.log                     what FORESKIN.log would say"""
import math
import os
import random
import re
import struct
import xml.etree.ElementTree as ET

import gek
from gek import Arr, GekError, fmt, num

W_UNITS, H_UNITS = 2560 / 1.5, 960.0          # a 16:9 screen in HUD units


# ------------------------------------------------------------------------------------------------ tiles
class Tile:
    __slots__ = ('tag', 'name', 'parent', 'kids', 'by', 'twice', 'traits', 'memo', 'order', 'depth_')

    def __init__(self, tag, name, parent, order):
        self.tag, self.name, self.parent, self.order = tag, name, parent, order
        self.kids, self.by, self.traits, self.memo = [], {}, {}, {}
        self.twice = ()                                  # names that more than one of the kids have

    def path(self):
        p, t = [], self
        while t is not None:
            p.append(t.name)
            t = t.parent
        return '/'.join(reversed(p))


class Expr:
    __slots__ = ('ops', 'first')

    def __init__(self, first, ops):
        self.first, self.ops = first, ops


OPS = {'copy', 'add', 'sub', 'mul', 'mult', 'div', 'mod', 'min', 'max', 'floor', 'ceil', 'abs', 'round', 'eq', 'neq', 'gt', 'gte',
       'lt', 'lte', 'and', 'or', 'not', 'onlyif', 'onlyifnot'}


def number(s):
    try:
        return float(s)
    except ValueError:
        return None


def compile_el(el):
    """an element's text and operators -> a plain value or an Expr"""
    if len(el) == 0:
        t = el.text or ''
        v = number(t.strip())
        return t if v is None else v
    first = el.text.strip() if el.text and el.text.strip() else None
    if first is not None:
        v = number(first)
        first = first if v is None else v
    ops = []
    for op in el:
        if op.tag not in OPS:
            raise GekError('unknown operator <%s>' % op.tag)
        if op.get('src') is not None:
            if op.get('trait') is None:
                raise GekError('<%s src> without trait' % op.tag)
            ops.append((op.tag, 1, op.get('src').strip(), op.get('trait')))
        elif len(op):
            ops.append((op.tag, 2, compile_el(op), None))
        else:
            t = (op.text or '').strip()
            v = number(t)
            ops.append((op.tag, 0, t if v is None else v, None))
    return Expr(first, ops)


class Fnt:
    """a .fnt with its .tex"""

    def __init__(self, raw, tex):
        self.line = struct.unpack_from('<f', raw)[0]
        self.tw, self.th = struct.unpack_from('<II', tex)
        self.tex = tex[8:]
        self.g = [struct.unpack_from('<14f', raw, 0x128 + 56 * c) for c in range(256)]
        self.asc = max(self.g[c][13] for c in range(33, 127))
        self.adv = [g[11] + g[9] + g[12] for g in self.g]
        self.whole = [int(g[9] + g[12]) for g in self.g]

    def width(self, s):
        return sum(self.adv[c] for c in s.encode('cp1252', 'replace'))

    def counted(self, s):
        """what the game counts for a line break: every letter cut to a whole number (0x00A12FB0), 3 - 5 % less than is drawn"""
        return sum(self.whole[c] for c in s.encode('cp1252', 'replace'))


class Form(object):
    """a thing of the game: an EditorID and a name"""

    def __init__(self, edid, name, kind=47, equip=-1, harm=0):
        self.edid, self.name, self.kind, self.equip, self.harm = edid, name, kind, equip, harm          # kind: 47 ingestible, 20 spell

    def __str__(self):
        return self.name


class Thing(object):
    """something that stands in the world: who = person, creature, door, place, target. pos in game units, x east, y north"""

    def __init__(self, who, x=0.0, y=0.0, name='', hostile=0, hp=1.0, fatigue=1.0, creature=-1, marker=15, seen=2, world='WastelandNV', inside=0, dead=0):
        self.who, self.x, self.y, self.name, self.hostile, self.hp, self.fatigue = who, x, y, name, hostile, hp, fatigue
        self.creature, self.marker, self.seen, self.world, self.inside, self.dead = creature, marker, seen, world, inside, dead

    def __str__(self):
        return self.name


class Sim(object):
    def __init__(self, mods, skin='CRT', user=None, ini=None, plugins=(), quiet=True):
        self.mods = mods
        self.skin = skin
        self.root = Tile('menu', 'HUDMainMenu', None, 0)
        self.menus = {'hudmainmenu': self.root}
        self.pathlist = {}                   # the paths with two answers that were asked for (shared)
        self.count = 1
        self.ver = 1
        self.now = 100000.0                  # GetTimePlayed 0, ms
        self.log = []
        self.console = []
        self.aux = {}
        self.fn = {}
        self.inis = {}
        self.loops = {}                      # script -> every how many frames
        self.running = []                    # the While / ForEach loops that run now, of all scripts (loop_in)
        self.later = []                      # CallAfterSeconds: (when, script)
        self.frame = 0
        self.plugins = {p.lower() for p in plugins}
        self.ammo = None                     # Form: what is in the player's weapon
        self.events = {}
        self.me = Thing('player')            # where the player stands
        self.things = []                     # Things round them
        self.mates = []                      # those who follow
        self.caps = 0
        self.weapontype = -1
        self.fx, self.spells = [], []        # active effects, see m_gettempeffects
        self.maps = {}                       # world -> (picture, parent world or None)
        self.quest = 0
        self.forms = {}
        self.angles = {}                     # who -> degrees off the way the player looks
        self.rng = random.Random(1)
        self.missing = set()
        self.errors = []
        self.files = {}
        self.fonts = {}
        self.over = {('foreskin/foreskin', 'general', 'skin'): skin}
        for k, v in (user or {}).items():     # the player's options
            self.over[('foreskin/user/' + skin.lower(), 'options', k.lower())] = str(v)
        for k, v in (ini or {}).items():
            f, sec, key = k
            self.over[(f.lower(), sec.lower(), key.lower())] = str(v)
        self.cmds = {}
        for n, (lo, hi) in ARITY.items():
            self.cmds[n] = (lo, hi)
        self.skip = SKIP
        self.dirs = {}
        for rel in self.uio('HUDMainMenu'):
            self.rootfile(rel)
        self.inject(self.root, '<rect name="HSF_Root"><locus>1</locus><x>0</x><y>0</y><visible>1</visible></rect>')
        self.root.traits['visible'] = 1.0
        self.root.traits['locus'] = 1.0
        self.extra = {('screen', 'width'): W_UNITS, ('screen', 'height'): H_UNITS}

    # ------------------------------------------------------------------------------------ UIO
    def uio(self, menu):
        """the files UIO puts onto a menu: uio/public/*.txt of every mod, two lines each: <file below menus/prefabs>::<menu>,
        then the condition (here: true, #file = that file is there, !#file = it is not)"""
        out = []
        for m in self.mods:
            d = os.path.join(m, 'uio', 'public')
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else ():
                ln = [x.strip() for x in open(os.path.join(d, f), encoding='utf-8-sig') if x.strip()]
                for what, cond in zip(ln[::2], ln[1::2]):
                    rel, _, to = what.partition('::')
                    if cond.lower() == 'true':
                        ok = True
                    elif cond.lstrip('!').startswith('#') and '&&' not in cond:
                        ok = (self.find('menus/prefabs/' + cond.lstrip('!')[1:]) is not None) != cond.startswith('!')
                    else:
                        raise GekError('%s: condition %r is not known here' % (f, cond))
                    if ok and to == menu:
                        out.append('menus/prefabs/' + rel)
        return out

    def rootfile(self, rel):
        """the traits of such a file, onto the root of the HUD: channels start with what stands there"""
        p = self.find(rel)
        if p is None:
            raise GekError('UIO: %s is not there' % rel)
        x = ET.fromstring('<r>' + re.sub(r'<!--.*?-->', '', re.sub(r'(</?)_HSF\+', r'\1_HSF__', open(p, encoding='utf-8').read()), flags=re.S) + '</r>')
        for el in x:
            v = compile_el(el)
            self.root.traits[el.tag.replace('_HSF__', '_HSF+')] = v.strip() if isinstance(v, str) else v

    # ------------------------------------------------------------------------------------ files
    def find(self, rel):
        """a file of the first mod folder that has it, upper / lower case ignored"""
        rel = rel.replace('\\', '/').lower()
        for m in self.mods:
            if m not in self.dirs:
                d = {}
                for base, _, fs in os.walk(m):
                    for f in fs:
                        p = os.path.join(base, f)
                        d[os.path.relpath(p, m).replace(os.sep, '/').lower()] = p
                self.dirs[m] = d
            p = self.dirs[m].get(rel)
            if p:
                return p
        return None

    def ini(self, name):
        """a file below Data/Config as {section: (name, {key: value})}, as Windows reads it"""
        k = name.replace('\\', '/').lower()
        if k.endswith('.ini'):
            k = k[:-4]
        if k not in self.inis:
            p = self.find('config/' + k + '.ini')
            d = {}
            if p:
                sec = None
                for ln in open(p, encoding='utf-8-sig', errors='replace'):
                    ln = ln.strip()
                    if not ln or ln[0] == ';':
                        continue
                    if ln[0] == '[':
                        n = ln[1:ln.index(']')] if ']' in ln else ln[1:]
                        sec = d.setdefault(n.lower(), (n, {}))
                    elif sec is not None and '=' in ln:
                        a, b = ln.split('=', 1)
                        a, b = a.strip(), b.strip()
                        if len(b) > 1 and b[0] == b[-1] and b[0] in '"\'':
                            b = b[1:-1]
                        sec[1].setdefault(a.lower(), (a, b))
            self.inis[k] = d
        return k, self.inis[k]

    def getinistring(self, key, name):
        k, d = self.ini(name)
        sec, key = key.split(':', 1)
        o = self.over.get((k, sec.lower(), key.lower()))
        if o is not None:
            return o
        s = d.get(sec.lower())
        return s[1].get(key.lower(), (None, ''))[1] if s else ''

    def getinifloat(self, key, name):
        return self.tonumber(self.getinistring(key, name))

    def getinisection(self, sec, name):
        k, d = self.ini(name)
        s = d.get(sec.lower())
        # JIP leaves out keys whose value starts with "="
        return Arr('stringmap', {a: b for a, b in (s[1].values() if s else ()) if b[:1] != '='})

    def getinisectionnames(self, name):
        return Arr('array', [s[0] for s in self.ini(name)[1].values()])

    def fileexists(self, p):
        p = p.replace('\\', '/')
        return 1 if self.find(p[5:] if p.lower().startswith('data/') else p) else 0

    # ------------------------------------------------------------------------------------ tiles
    def inject(self, par, xml):
        try:
            # a + in a trait name is fine for the game, not for an XML reader
            el = ET.fromstring('<r>' + re.sub(r'(</?_\w+)\+', r'\1__PLUS__', xml) + '</r>')
        except ET.ParseError as e:
            raise GekError('XML cannot be read (%s): %s' % (e, xml[:300]))
        for c in el:
            if c.tag in ('rect', 'image', 'text', 'nif', 'hotrect'):
                self.tile(c, par)
            else:
                par.traits[c.tag.replace('__PLUS__', '+')] = compile_el(c)
        self.ver += 1

    def tile(self, el, par):
        t = Tile(el.tag, el.get('name') or '', par, self.count)
        self.count += 1
        self.pathlist = {}
        par.kids.append(t)
        if par.by.setdefault(t.name.lower(), t) is not t:
            par.twice = {*par.twice, t.name.lower()}
        for c in el:
            if c.tag in ('rect', 'image', 'text', 'nif', 'hotrect'):
                self.tile(c, t)
            else:
                t.traits[c.tag.replace('__PLUS__', '+')] = compile_el(c)

    def menu(self, name):
        """another menu of the game beside the HUD, empty: the place of B.A.N.K. (BarterMenu) and S.A.C.K. (ContainerMenu)"""
        return self.menus.setdefault(name.lower(), Tile('menu', name, None, 0))

    def at(self, path):
        """tile and trait of HUDMainMenu/a/b/trait, as xNVSE's GetUIFloat, SetUIFloat and SetUIString find it"""
        p = path.replace('\\', '/').split('/')
        t = self.menus.get(p[0].lower())
        if t is None:
            return None, None
        for n in p[1:-1]:
            n = n.lower()
            if ':' not in n and n not in t.twice:
                t = t.by.get(n)
            else:
                t = self.nth(t, n, self.jip)
                self.many = 1
            if t is None:
                return None, None
        return t, p[-1]

    jip = many = 0

    def jipat(self, path):
        """the same as JIP's GetUIString and xNVSE's GetUIFloatAlt find it"""
        self.jip = 1
        try:
            return self.at(path)
        finally:
            self.jip = 0

    def shared(self, path, alt=0):
        """what GetUIFloat, SetUIFloat, SetUIString and (alt) GetUIFloatAlt work on. xNVSE keeps what it has found by the text of the path, in ONE list for
        all of them (its MemoizedMap), until a tile is made or unloaded. So where two tiles have the same name, whoever asked for that very text first
        decides for the others as well, whatever end they count from. (JIP's commands look each time)"""
        self.many = 0
        t, k = self.jipat(path) if alt else self.at(path)
        if not self.many:                                # (only one tile it can be)
            return t, k
        if path.lower() not in self.pathlist and t is not None and k in t.traits:
            self.pathlist[path.lower()] = t, k
        return self.pathlist.get(path.lower(), (t, k))

    @staticmethod
    def nth(t, n, jip):
        """one of several tiles of the same name, by name:index (without: 0; *:index: whatever its name). JIP's commands and xNVSE's ...Alt count from the
        tile made last. xNVSE's others begin with the last child of all as well, but go on from the one made first (its GameTiles.cpp walks the game's list
        as another kind of list). So of two tiles that have another one behind them 0 is not the same for both (seen in the game, 2026-12-25)"""
        n, _, i = n.partition(':')
        q = [x for x in (reversed(t.kids) if jip else t.kids[-1:] + t.kids[:-1]) if n == '*' or x.name.lower() == n]
        i = int(i or 0)
        return q[i] if i < len(q) else None

    def comp(self, path):
        """a tile, as JIP's IsComponentLoaded, InjectUIComponent and UnloadUIComponent find it"""
        p = path.replace('\\', '/').split('/')
        t = self.menus.get(p[0].lower())
        if t is None:
            return None
        for n in p[1:]:
            n = n.lower()
            t = t.by.get(n) if ':' not in n and n not in t.twice else self.nth(t, n, 1)
            if t is None:
                return None
        return t

    def ref(self, tile, src):
        if src == 'me()':
            return tile
        if src == 'parent()':
            return tile.parent
        if src == 'io()':
            return self.root
        if src.startswith('sibling('):
            return tile.parent.by.get(src[8:-1].lower())
        if src.startswith('child('):
            return tile.by.get(src[6:-1].lower())
        if src in ('screen()', 'globals()'):
            return src[:-2]
        # a tile's name: beside this one, else further up
        n = src.lower()
        t = tile.parent
        while t is not None:
            if n in t.by:
                return t.by[n]
            t = t.parent
        raise GekError('%s: no tile %s' % (tile.path(), src))

    def val(self, tile, trait, default=0.0):
        if tile.__class__ is str:
            return self.extra.get((tile, trait), 0.0)
        v = tile.traits.get(trait)
        if v is None:
            if trait in ('width', 'height') and tile.tag == 'text':
                return self.textsize(tile)[0 if trait == 'width' else 1]
            if trait in ('filewidth', 'fileheight'):
                z = self.texsize(self.val(tile, 'filename', ''))
                return float(z[0 if trait == 'filewidth' else 1])
            return default
        if v.__class__ is not Expr:
            return v
        m = tile.memo.get(trait)
        if m is not None and m[0] == self.ver:
            if m[1] is None:
                raise GekError('%s/%s reads itself' % (tile.path(), trait))
            return m[1]
        tile.memo[trait] = (self.ver, None)
        r = self.run(tile, v)
        tile.memo[trait] = (self.ver, r)
        return r

    def run(self, tile, e):
        v = e.first
        for op, kind, a, b in e.ops:
            if kind == 1:
                a = self.val(self.ref(tile, a), b)
            elif kind == 2:
                a = self.run(tile, a) if a.__class__ is Expr else a
            if op == 'copy':
                v = a
                continue
            if v is None:
                v = 0.0
            if v.__class__ is str:
                v = number(v.strip()) or 0.0
            if a.__class__ is str:
                a = number(a) or 0.0
            if op == 'add':
                v = v + a
            elif op == 'mul' or op == 'mult':
                v = v * a
            elif op == 'sub':
                v = v - a
            elif op == 'div':
                v = v / a if a else 0.0
            elif op == 'max':
                v = v if v > a else a
            elif op == 'min':
                v = v if v < a else a
            elif op == 'neq':
                v = 1.0 if v != a else 0.0
            elif op == 'eq':
                v = 1.0 if v == a else 0.0
            elif op == 'gt':
                v = 1.0 if v > a else 0.0
            elif op == 'gte':
                v = 1.0 if v >= a else 0.0
            elif op == 'lt':
                v = 1.0 if v < a else 0.0
            elif op == 'lte':
                v = 1.0 if v <= a else 0.0
            elif op == 'floor':
                v = float(math.floor(v))
            elif op == 'ceil':
                v = float(math.ceil(v))
            elif op == 'abs':
                v = abs(v)
            elif op == 'round':
                v = float(math.floor(v + 0.5))
            elif op == 'mod':
                v = math.fmod(v, a) if a else 0.0
            elif op == 'and':
                v = 1.0 if v and a else 0.0
            elif op == 'or':
                v = 1.0 if v or a else 0.0
            elif op == 'not':
                v = 0.0 if a else 1.0
            elif op == 'onlyif':
                v = v if a else 0.0
            elif op == 'onlyifnot':
                v = 0.0 if a else v
        return 0.0 if v is None else v

    # ---- text and picture sizes
    FONTFILES = {}

    def font(self, n):
        n = int(n)
        if n not in self.fonts:
            f = None
            for m in self.mods:
                x = os.path.join(m, 'NVSE', 'plugins', 'xfonts')
                if f is None and os.path.isdir(x):
                    for t in sorted(os.listdir(x)):
                        for ln in open(os.path.join(x, t), encoding='latin-1'):
                            q = re.match(r'\s*(\d+)\s*=\s*(\S+)', ln)
                            if q and int(q.group(1)) == n:
                                f = self.find(q.group(2))
            if f is None and n in self.FONTFILES:
                f = self.FONTFILES[n]
            if f is None:
                self.missing.add('font %d' % n)
                self.fonts[n] = None
            else:
                raw = open(f, 'rb').read()
                name = raw[12:12 + 0x104].split(b'\0')[0].decode('cp1252')
                t = self.find('textures/fonts/' + name + '.tex') or os.path.join(os.path.dirname(f), name + '.tex')
                self.fonts[n] = Fnt(raw, open(t, 'rb').read())
        return self.fonts[n]

    def lines(self, t):
        """the text's lines: one, or as many as its <wrapwidth> makes of it"""
        s = self.val(t, 'string', '')
        s = s if isinstance(s, str) else '%g' % s
        w = self.val(t, 'wrapwidth', 0.0)
        f = self.font(self.val(t, 'font', 1.0))
        if not w or f is None:
            return [s]
        z = self.val(t, 'zoom', 100.0) / 100
        out, cur = [], ''
        for word in s.split(' '):
            n = (cur + ' ' + word) if cur else word
            if cur and f.counted(n) * z > w:
                out.append(cur)
                cur = word
            else:
                cur = n
        return out + [cur]

    def textsize(self, t):
        f = self.font(self.val(t, 'font', 1.0))
        z = self.val(t, 'zoom', 100.0) / 100
        if f is None:
            return 0.0, 0.0
        ln = self.lines(t)
        return max(f.width(s) for s in ln) * z, f.line * z * len(ln)

    SIZES = {}

    def texsize(self, name):
        if not name:
            return 0, 0
        if name not in self.SIZES:
            p = self.find('textures/' + name)
            if not p:
                self.missing.add(name)
                self.SIZES[name] = (0, 0)
            else:
                h = open(p, 'rb').read(20)
                hh, ww = struct.unpack_from('<II', h, 12)
                self.SIZES[name] = (ww, hh)
        return self.SIZES[name]

    # ------------------------------------------------------------------------------------ commands
    def getuifloat(self, path):
        return self.numof(*self.shared(path))

    def numof(self, t, k):
        # a trait that is not there gives -999, as in xNVSE (Commands_UI.cpp); a text has a width and height of its own
        if t is None or (k not in t.traits and not (k in ('width', 'height') and t.tag in ('text', 'image'))):
            return -999.0
        v = self.val(t, k)
        if isinstance(v, str):
            v = number(v.strip())
            return 0.0 if v is None else v
        return float(v)

    def getuifloatalt(self, path):
        """GetUIFloatAlt gives -999 for a trait that is not there"""
        t, k = self.shared(path, 1)
        return -999.0 if t is None or k not in t.traits else self.numof(t, k)

    def setuifloat(self, path, v):
        t, k = self.shared(path)
        # the game makes no new trait here: the number is lost
        if t is None or k not in t.traits:
            e = 'SetUIFloat: %s - no such %s' % (path, 'tile' if t is None else 'trait')
            if e not in self.errors:
                self.errors.append(e)
            return 0
        v = struct.unpack('<f', struct.pack('<f', float(num(v))))[0]          # a trait keeps 32 bits
        if t.traits.get(k) != v:
            t.traits[k] = v
            self.ver += 1
        return 1

    def getuistring(self, path):
        t, k = self.jipat(path)
        if t is None:
            return ''
        v = self.val(t, k, '')
        return v if isinstance(v, str) else '%g' % v

    def setuistring(self, path, f, *a):
        t, k = self.shared(path)
        if a:                                   # (the game's takes no format: a % stays as it is)
            f = fmt(f, a)
        # the game makes no new string trait here
        if t is None or (k not in t.traits):
            if t is not None:
                self.errors.append('SetUIString: %s has no such trait' % path)
            return 0
        if t.traits.get(k) != f:
            t.traits[k] = f
            self.ver += 1
        return 1

    def iscomponentloaded(self, path):
        return 1 if self.comp(path) else 0

    def injectuicomponent(self, path, f, *a):
        t = self.comp(path)
        x = fmt(f, a) if ('%' in f or a) else f
        if len(x) > 16000:
            raise GekError('inject of %d letters into %s (the game hangs over 16 KB)' % (len(x), path))
        if t is None:
            self.errors.append('inject: no tile %s' % path)
            return 0
        self.inject(t, x)
        return 1

    def unloaduicomponent(self, path):
        t = self.comp(path)
        if t is not None and t.parent is not None:
            t.parent.kids.remove(t)
            t.parent.by.pop(t.name.lower(), None)
            self.pathlist = {}
            self.ver += 1
        return 1

    # ---- strings
    def sv_length(self, s):
        return len(gek.text(s))

    def sv_construct(self, f, *a):
        return fmt(f, a)

    def sv_find(self, needle, hay, start=0, n=-1):
        h = gek.text(hay).lower()
        i = h.find(gek.text(needle).lower(), int(start))
        return i

    def sv_split(self, s, seps):
        return Arr('array', [p for p in re.split('[' + re.escape(seps) + ']', gek.text(s)) if p != ''])

    def sv_toupper(self, s):
        return s.upper()

    def sv_tolower(self, s):
        return s.lower()

    def sv_getchar(self, s, i):
        return ord(s[int(i)])

    def sv_replace(self, *a):
        raise GekError('Sv_Replace is not done')

    def tonumber(self, s, *_):
        if not isinstance(s, str):
            return float(num(s))
        m = re.match(r'\s*([-+]?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?)', s, re.I)
        return float(m.group(1)) if m else 0.0

    # ---- arrays
    def ar_size(self, a):
        return len(a) if a is not None else -1

    def ar_construct(self, kind):
        return Arr(kind.lower())

    def ar_append(self, a, v):
        a.d.append(v)
        return 1

    def ar_list(self, *a):
        if len(a) > 20:
            raise GekError('Ar_List takes 20 values at most')
        return Arr('array', a)

    def ar_haskey(self, a, k):
        if a is None:
            return 0
        if a.kind == 'array':
            return 1 if 0 <= num(k) < len(a) else 0
        return 1 if (str(k).lower() if a.kind == 'stringmap' else k) in a.d else 0

    def ar_find(self, v, a, *_):
        """the key of the first element that is this value; -99999 when there is none (xNVSE's error number)"""
        if a is None:
            return -99999
        for i, x in (enumerate(a.d) if a.kind == 'array' else a.d.items()):
            if x is v or (not isinstance(x, Arr) and x == v):
                return i
        return -99999

    def typeof(self, v):
        if isinstance(v, Arr):
            return {'array': 'Array', 'map': 'Map', 'stringmap': 'StringMap'}[v.kind]
        return 'String' if isinstance(v, str) else 'Number' if isinstance(v, (int, float)) else 'Form'

    # ---- scripts
    def compilescript(self, name, *_):
        k = name.replace('\\', '/').lower()
        if k not in self.fn:
            self.fn[k] = None
            if k not in self.skip:
                p = self.find('NVSE/user_defined_functions/' + k)
                if not p:
                    self.log.append('(sim) no script %s' % name)
                else:
                    try:
                        c = gek.Compiler(name, open(p, encoding='utf-8', errors='replace').read(), self.cmds)
                        self.fn[k] = c.compile()
                    except GekError as e:
                        self.errors.append(str(e))
                        self.log.append('(sim) %s' % e)
        return self.fn[k]

    def isformvalid(self, f):
        return 1 if f is not None else 0

    # the running loops of all scripts, as xNVSE keeps them (gek.py, compile)
    def loop_in(self, name, line):
        self.running.append((name, line, object()))
        return self.running[-1]

    def loop_at(self, me):
        top = self.running[-1] if self.running else None
        if top is not me:
            raise GekError('the loop of line %d goes on with the loop of %s (line %d), which was left with a Return'
                           % (me[1], top[0] if top else '?', top[1] if top else 0))

    def loop_out(self, me):
        self.loop_at(me)
        self.running.pop()

    def argcheck(self, name, args, n):
        if len(args) != n:
            raise GekError('%s takes %d arguments, got %d' % (name, n, len(args)))

    def call(self, f, args):
        if f is None:
            raise GekError('Call of a script that did not compile')
        try:
            return f(self, args)
        except GekError as e:
            if not getattr(e, 'seen', None):
                import sys
                tb = sys.exc_info()[2]
                ln = None
                while tb is not None:
                    if tb.tb_frame.f_code.co_name == 'fn' and tb.tb_frame.f_code.co_filename == '<%s>' % f.gek.name:
                        ln = f.gek.map2.get(tb.tb_lineno)
                    tb = tb.tb_next
                e.seen = True
                e.args = ('%s line %s: %s' % (f.gek.name, ln, e.args[0]),)
            raise

    def setgamemainloopcallback(self, f, on, every=1, flags=1):
        self.loops.pop(f, None)
        if on:
            self.loops[f] = int(every)
        return 1

    def callafterseconds(self, sec, f, *a):
        self.later.append((self.now + num(sec) * 1000, f))
        return 1

    def menumode(self, *a):
        return 0

    def gettimeplayed(self, *_):
        return self.now

    def writestringtofile(self, path, app, f, *a):
        s = fmt(f, a)
        if path.lower().endswith('foreskin.log'):
            self.log.append(s)
        else:
            self.files.setdefault(path, []).append(s)
        return 1

    def printc(self, f, *a):
        self.console.append(fmt(f, a))
        return 1

    def ismodloaded(self, p):
        return 1 if p.lower() in self.plugins else 0

    def floor(self, v):
        return math.floor(num(v))

    def abs(self, v):
        return abs(num(v))

    def dispatcheventalt(self, *a):
        return 0

    def iskeypressed(self, *a):
        return 0

    def getfoldersinfolder(self, path, *a):
        """the folders of every mod, as one Data folder: the add-ons that are in `mods` are loaded"""
        out = {}
        for m in self.mods:
            d = m
            for part in path.replace('\\', '/').strip('/').split('/'):
                d = next((os.path.join(d, x) for x in (os.listdir(d) if d and os.path.isdir(d) else ()) if x.lower() == part.lower()), None)
            for x in sorted(os.listdir(d)) if d else ():
                if os.path.isdir(os.path.join(d, x)):
                    out.setdefault(x.lower(), x)
        return Arr('array', [out[k] for k in sorted(out)])

    # ---- the little of the world the skins' own scripts ask for
    def getplayercurrentammo(self):
        return self.ammo

    def geteditorid(self, f):
        return f.edid if f is not None else ''

    def getname(self, f):
        """a thing without a name is "<no name>", an empty reference nothing"""
        return (f.name or '<no name>') if hasattr(f, 'name') else ''

    def getrandompercent(self):
        return self.rng.randrange(100)

    def m_getheadingangle(self, ref, who=None):
        return self.angles.get(ref, 0.0)

    # ---- places and people (Thing). A map picture is 1 = 300000 game units wide, its middle is 0 / 0
    MAPW = 300000.0

    def form(self, edid):
        if edid is None:
            return None
        return self.forms.setdefault(edid, Form(edid, edid))

    def one(self, who):
        return self.me if isinstance(who, str) else who

    def m_getpos(self, axis, who=None):
        t = self.one(who)
        return {'x': t.x, 'y': t.y, 'z': 0.0}[axis]

    def m_getworldmapposmults(self, a, b, who=None):
        t = self.one(who)
        if t.inside:
            return a, b
        return 0.5 + t.x / self.MAPW, 0.5 - t.y / self.MAPW

    def m_isininterior(self, who=None):
        return self.one(who).inside

    def m_getparentcell(self, who=None):
        return self.form('cell inside' if self.one(who).inside else 'cell')

    def m_getparentworldspace(self, who=None):
        t = self.one(who)
        return None if t.inside else self.form(t.world)

    def testexpr(self, f):
        n = len(self.running)
        try:
            f()
            return 1
        except GekError:
            del self.running[n:]
            return 0

    def getworldspacemaptexture(self, w):
        t = self.maps.get(w.edid, ('', None))[0]
        if not t:
            raise GekError('%s has no map picture' % w.edid)
        return t

    def getworldspaceparentworldspace(self, w):
        return self.form(self.maps.get(w.edid, ('', None))[1])

    def getactivequest(self):
        return self.form('quest') if self.quest else None

    def getactiveobjectives(self):
        return Arr('array', [10])

    def getobjectiveteleportlinks(self, q, o):
        return Arr('array', [Arr('array', [t]) for t in self.things if t.who == 'target'])

    def getcompasstargets(self):
        return Arr('array', [t for t in self.things if t.who in ('person', 'creature')])

    def getworldspacepersistentcell(self, world):
        return self.form('the cell of ' + str(world)) if world else None

    def m_getrefsincell(self, cell, kind, depth, taken, dist, angle, base=None, who=None):
        """outside a cell knows the loaded cells around you only, five by five of 4096 units, whatever the depth is; the world's own
        (persistent) cell knows every one of its places (both measured in the game, 2026-12-25)"""
        w = {28: 'door', 32: 'place'}[int(kind)]
        far = str(cell).startswith('the cell of ') or self.me.inside
        return Arr('array', [t for t in self.things if t.who == w and math.hypot(t.x - self.me.x, t.y - self.me.y) <= dist
                             and (far or max(abs(t.x - self.me.x), abs(t.y - self.me.y)) < 10240)])

    def m_getdisabled(self, who=None):
        return 0

    def m_getdead(self, who=None):
        return self.one(who).dead

    def m_iscompasshostile(self, who=None):
        return who.hostile

    def m_getteleportdoor(self, who=None):
        return 'door'

    def m_ismapmarker(self, who=None):
        return 1 if who.who == 'place' else 0

    def m_getmapmarkervisible(self, who=None):
        return who.seen

    def m_getmapmarkertype(self, who=None):
        return who.marker

    def getteammates(self):
        return Arr('array', self.mates)

    def m_getav(self, av, who=None):
        return 200.0 * {'health': who.hp, 'fatigue': who.fatigue}[av]

    def m_getbaseav(self, av, who=None):
        return 200.0

    def m_getcreaturetype(self, who=None):
        return who.creature

    def m_getitemcount(self, what, who=None):
        return self.caps

    def m_getequippedobject(self, slot, who=None):
        return self.form('weapon') if self.weapontype >= 0 else None

    def getweapontype(self, w):
        return self.weapontype

    # ---- what is on the player (DxEffects.gek): fx = [(Form, base effect Form, seconds left, full time)] with a time, spells = [Form] without
    def m_gettempeffects(self, who=None):
        return Arr('array', [Arr('array', [f, b, 1.0, left, None, full]) for f, b, left, full in self.fx])

    def m_getactiveeffects(self, kind, who=None):
        return Arr('array', [f for f in self.spells if not f.harm])

    def m_isspelltargetalt(self, f, who=None):
        return 1 if f in self.spells else 0

    def editoridtoformid(self, e):
        return next((f for f in self.spells if f.edid.lower() == e.lower()), None)

    def gettype(self, f):
        return f.kind

    def getequiptype(self, f):
        return f.equip

    def getbaseeffectflag(self, f, n):
        return 1 if f.harm and int(n) == 2 else 0

    def seteventhandler(self, name, f):
        self.events.setdefault(name.lower(), []).append(f)
        return 1

    def removeeventhandler(self, name, f):
        if f in self.events.get(name.lower(), []):
            self.events[name.lower()].remove(f)
        return 1

    def event(self, name, *args):
        for f in self.events.get(name.lower(), []):
            self.call(f, list(args))

    # ---- values kept on the player
    def m_auxvargetflt(self, name, i=0, who=None):
        v = self.aux.get(name.lower(), [])
        return v[int(i)] if int(i) < len(v) else 0.0

    def m_auxvarsetflt(self, name, x, i=0, who=None):
        v = self.aux.setdefault(name.lower(), [])
        i = int(i)
        while len(v) <= i:
            v.append(0.0)
        v[i] = x
        return 1

    def m_auxvargetstr(self, name, i=0, who=None):
        v = self.aux.get(name.lower(), [])
        return v[int(i)] if int(i) < len(v) else ''

    m_auxvarsetstr = m_auxvarsetflt
    m_auxvarsetref = m_auxvarsetflt

    def m_auxvargetref(self, name, i=0, who=None):
        v = self.aux.get(name.lower(), [])
        return v[int(i)] if int(i) < len(v) else None

    def m_auxvarsize(self, name, who=None):
        return len(self.aux.get(name.lower(), []))

    def m_auxvarerase(self, name, i=0, who=None):
        v = self.aux.get(name.lower(), [])
        if int(i) < len(v):
            v.pop(int(i))
        return 1

    # ------------------------------------------------------------------------------------ from outside
    def build(self):
        self.root.traits['_HSF+SysIsSkinReady'] = 0.0
        f = self.compilescript('FORESKIN\\Loader.gek')
        if f is None:
            raise GekError(self.errors[-1])
        self.call(f, [])
        # DataStart.gek is not run here (its scripts read the game); the part that starts what a skin asks for is (Need.gek)
        if self.find('NVSE/user_defined_functions/FORESKIN/DxUse.gek'):
            self.setuifloat('HUDMainMenu/_HSF+HitAge', 999)
            self.setgamemainloopcallback(self.compilescript('FORESKIN\\DxUse.gek'), 1, 15, 1)
        self.setuifloat('HUDMainMenu/_HSF+SysIsSkinReady', 1)
        self.kill_loops = dict(self.loops)

    def script(self, rel):
        """a file of NVSE/plugins/scripts (ln_..., it has no Begin): run once"""
        c = gek.Compiler(rel, 'Begin Function {}\n' + open(self.find('NVSE/plugins/scripts/' + rel), encoding='latin-1').read() + '\nEnd\n', self.cmds)
        self.call(c.compile(), [])

    def set(self, **k):
        for n, v in k.items():
            t = '_HSF+' + n
            if t not in self.root.traits:
                raise GekError('%s is not a channel' % n)
            self.root.traits[t] = v if isinstance(v, str) else float(v)
        self.ver += 1

    def tick(self, ms=0, frames=1):
        """the framework's per-frame scripts, `frames` times, the clock moved on by `ms` each"""
        for _ in range(frames):
            self.now += ms
            self.frame += 1
            for x in [x for x in self.later if x[0] <= self.now]:
                self.later.remove(x)
                self.call(x[1], [])
            for f, every in list(self.loops.items()):
                if self.frame % max(every, 1) == 0:
                    self.call(f, [])


ARITY = dict(
    getuifloat=(1, 1), getuifloatalt=(1, 1), setuifloat=(2, 2), getuistring=(1, 1), setuistring=(2, 20), iscomponentloaded=(1, 1),
    injectuicomponent=(2, 20), unloaduicomponent=(1, 1), sv_length=(1, 1), sv_construct=(1, 20), sv_find=(2, 4), sv_split=(2, 2),
    sv_toupper=(1, 1), sv_tolower=(1, 1), sv_getchar=(2, 2), sv_replace=(2, 8), tonumber=(1, 2), ar_size=(1, 1), ar_construct=(1, 1),
    ar_append=(2, 2), ar_list=(0, 20), ar_haskey=(2, 2), ar_find=(2, 3), getworldspacepersistentcell=(1, 1), typeof=(1, 1), compilescript=(1, 2), isformvalid=(1, 1),
    setgamemainloopcallback=(2, 4), callafterseconds=(2, 4), gettimeplayed=(0, 1), writestringtofile=(3, 20), printc=(1, 20),
    ismodloaded=(1, 1), floor=(1, 1), abs=(1, 1), dispatcheventalt=(1, 15), iskeypressed=(1, 2), getfoldersinfolder=(1, 2), menumode=(0, 1),
    getinistring=(2, 3), getinifloat=(2, 3), getinisection=(2, 2), getinisectionnames=(1, 1), fileexists=(1, 1),
    m_auxvargetflt=(1, 2), m_auxvarsetflt=(2, 3), m_auxvargetstr=(1, 2), m_auxvarsetstr=(2, 3), m_auxvarsize=(1, 1), m_auxvarerase=(1, 2),
    m_auxvargetref=(1, 2), m_auxvarsetref=(2, 3), getplayercurrentammo=(0, 0), geteditorid=(1, 1), getrandompercent=(0, 0), m_getheadingangle=(1, 1),
    seteventhandler=(2, 2), removeeventhandler=(2, 2),
    m_getpos=(1, 1), m_getworldmapposmults=(2, 2), m_isininterior=(0, 0), m_getparentcell=(0, 0), m_getparentworldspace=(0, 0),
    getworldspacemaptexture=(1, 1), getworldspaceparentworldspace=(1, 1), getactivequest=(0, 0), getactiveobjectives=(0, 0),
    getobjectiveteleportlinks=(2, 2), getcompasstargets=(0, 0), m_getrefsincell=(6, 7), m_getdisabled=(0, 0), m_getdead=(0, 0),
    m_iscompasshostile=(0, 0), m_getteleportdoor=(0, 0), m_ismapmarker=(0, 0), m_getmapmarkervisible=(0, 0), m_getmapmarkertype=(0, 0),
    getteammates=(0, 0), m_getav=(1, 1), m_getbaseav=(1, 1), m_getcreaturetype=(0, 0), m_getitemcount=(1, 1), m_getequippedobject=(1, 1),
    getweapontype=(1, 1), m_gettempeffects=(0, 0), m_getactiveeffects=(0, 1), m_isspelltargetalt=(1, 1), editoridtoformid=(1, 1), gettype=(1, 1), getname=(1, 1),
    getequiptype=(1, 1), getbaseeffectflag=(2, 2))

# scripts about the world or the game's own HUD parts: not part of a skin's picture
SKIP = {'foreskin/' + n + '.gek' for n in ('markertick', 'enemyb', 'bench', 'stockhide', 'stockstyle', 'foreign', 'gen', 'bootend', 'datastart', 'holdtick_', 'markertickalt',
                                           'stocktick', 'rebuild')}
