#!/usr/bin/env python3
"""S.A.C.K. offline preview (like B.A.N.K.'s): build the grid the way Build.gek does (a small interpreter for the
script language it uses), fill it with sample loot the way Fill.gek places it, and draw it with B.A.N.K.'s renderer
(bitmap fonts, the game's textures, S.P.E.R.M.'s pictures) on a 2560 x 1440 screen - no game needed.

  python3 preview.py .                      in a hand-off folder (made by --export)
  python3 tools/sack/preview.py             in the repo (reads Bald's dev addon.ini and the game)

  --state found|unsearched|searching|empty  --hover N  --menu ctx|amount  --inspect  --mode key|mouse
  --stolen  --title NAME  --crop X,Y,W,H --zoom 4  --bright  --watch  --show  --no-sheet  --out FILE
  --export DIR                              make a hand-off folder (runs anywhere: python3 + Pillow + numpy)

Writes render_sack.png (the screen) and render_sack_all.png (every state cut out: UNSEARCHED, searching, found,
hover, right-click menu, TAKE AMOUNT, INSPECT, empty, mouse mode + stealing).
What it cannot show: the 3D model in INSPECT (the flat picture is drawn), sounds, animation (search ring turns).
"""
import argparse, math, os, re, shutil, sys, time
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
ROOT = '/mnt/win-extra2/fallout_nuclear_sunset'
GAME = ROOT + '/game'
SPERM = os.path.join(GAME, 'mods', 'S.P.E.R.M. Item Pictures')
DEV_INI = os.path.join(GAME, 'mods', 'FORESKIN - SACK (dev)', 'config', 'FORESKIN', 'Addons', 'SACK', 'addon.ini')
HANDOFF = os.path.join(ROOT, 'HSF_dev_attic', 'incoming', 'sack-preview')
HANDOFF_ASSETS = os.path.join(HANDOFF, 'preview_assets')
TEXT_DY = 2 / 1.5   # units (2 px at 1440)
HANDOFF_BANK = os.path.join(ROOT, 'HSF_dev_attic', 'incoming', 'bank-art-chatgpt')


# ---------------------------------------------------------------- ini
def read_ini(path):
    sec, out = None, {}
    for line in open(path, encoding='latin-1'):
        line = line.strip()
        if not line or line.startswith(';'):
            continue
        m = re.match(r'\[(.+)\]$', line)
        if m:
            sec = m.group(1).lower()
            continue
        if '=' in line and sec:
            k, v = line.split('=', 1)
            out[(sec + ':' + k.strip()).lower()] = v.strip()
    return out


def gfmt(v):
    """xNVSE %g (C printf %g, 6 significant digits)"""
    return '%g' % v


# ---------------------------------------------------------------- the interpreter
def split_args(text):
    """a command's arguments: split on blanks, but a (...) group or a "..." string stays one argument"""
    out, cur, depth, q = [], '', 0, False
    for ch in text.strip():
        if ch == '"':
            q = not q
        if not q and ch == '(':
            depth += 1
        elif not q and ch == ')':
            depth -= 1
        if ch.isspace() and depth == 0 and not q:
            if cur:
                out.append(cur); cur = ''
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


class Script:
    def __init__(self, path, env):
        self.lines = [l.rstrip('\r\n') for l in open(path, encoding='latin-1')]
        self.env = env

    def run(self, args=()):
        v = {}
        params = []
        for l in self.lines:
            m = re.match(r'\s*Begin Function\s*\{(.*)\}', l)
            if m:
                params = [p.strip() for p in m.group(1).split(',') if p.strip()]
        for p, a in zip(params, args):
            v[p] = a
        self.v = v
        code = []
        for l in self.lines:
            s = l.strip()
            if not s or s.startswith(';') or s.startswith('Begin ') or s == 'End':
                continue
            if re.match(r'(Float|Int|String_Var|Ref|Array_Var|Short|Long)\s+\w+$', s):
                continue
            code.append(s)
        self.code = code
        try:
            self.block(0, len(code))
        except StopIteration:
            pass

    # -- expressions
    def expr(self, e):
        e = e.strip()
        e = re.sub(r'\bEval\b', '', e)
        e = e.replace('||', ' or ').replace('&&', ' and ')

        def call(m):
            name = m.group(1)
            return {'Floor': '_floor', 'Sv_Length': '_len', 'IsFormValid': '_true', 'ToNumber': 'float'}[name]
        e = re.sub(r'\b(Floor|Sv_Length|IsFormValid|ToNumber)\b', lambda m: call(m), e)
        # function words with a bare argument: Floor fX -> _floor(fX)
        e = re.sub(r'\b(_floor|_len|_true)\s+(\w+)', r'\1(\2)', e)
        e = re.sub(r'GetINIFloat\s+"([^"]+)"\s+("[^"]+"|\(\w+\))', lambda m: repr(self.env.ini_float(m.group(1))), e)
        e = re.sub(r'GetUIFloat\s+"([^"]+)"', lambda m: repr(self.env.ui_float(m.group(1))), e)
        e = re.sub(r'GetINIString\s+"([^"]+)"\s+("[^"]+"|\(\w+\))', "''", e)
        e = re.sub(r'IsComponentLoaded\s+"([^"]+)"', lambda m: repr(self.env.loaded(m.group(1))), e)
        e = re.sub(r'FileExists\s+"([^"]+)"', '1', e)
        e = re.sub(r'PlayerRef\.AuxVarGetFlt\s+"[^"]+"', '0', e)
        ns = dict(self.v)
        ns.update(_floor=math.floor, _len=len, _true=lambda x: 1, float=float)
        try:
            return eval(e, {'__builtins__': {}}, ns)
        except Exception as ex:
            raise RuntimeError('cannot evaluate %r: %s' % (e, ex))

    def construct(self, rest):
        m = re.match(r'"((?:[^"\\]|\\.)*)"(.*)$', rest)
        fmt, args = m.group(1), split_args(m.group(2))
        out, i = '', 0
        for tok in re.split(r'(%[qgz])', fmt):
            if tok == '%q':
                out += '"'
            elif tok == '%g':
                out += gfmt(self.expr(args[i])); i += 1
            elif tok == '%z':
                out += str(self.v.get(args[i], '')); i += 1
            else:
                out += tok
        return out

    def value(self, rhs):
        rhs = rhs.strip()
        if rhs.startswith('Sv_Construct'):
            return self.construct(rhs[len('Sv_Construct'):].strip())
        if rhs.startswith('Call '):
            parts = re.findall(r'"[^"]*"|\S+', rhs[5:])
            fn, a = parts[0], parts[1:]
            a = [x[1:-1] if x.startswith('"') else self.v.get(x, x) for x in a]
            return self.env.call(self.v.get(fn), a)
        if rhs.startswith('GetINIString'):
            # the font scripts (Fonts.gek / OptFont.gek) ask the skin's ini: the addon.ini's value when it has the key,
            # else "" (the preview has no skin ini - the scripts then keep their defaults)
            m = re.match(r'GetINIString\s+"([^"]+)"\s+("[^"]+"|\(\w+\))', rhs)
            return str(self.env.ini.get(m.group(1).lower(), '')) if m and 'Addons/SACK' in m.group(2) else ''
        if rhs.startswith('CompileScript'):
            return re.search(r'"([^"]+)"', rhs).group(1)
        if rhs.startswith('Ar_List'):
            return [x.strip().strip('"') for x in rhs[7:].split(',')]
        if rhs.startswith('"'):
            return rhs[1:-1]
        m = re.match(r'(\w+)\[(\w+)\]$', rhs)
        if m and isinstance(self.v.get(m.group(1)), list):
            return self.v[m.group(1)][int(self.expr(m.group(2)))]
        if re.match(r'\w+$', rhs) and isinstance(self.v.get(rhs), str):
            return self.v[rhs]
        return self.expr(rhs)

    # -- statements
    def find_end(self, i, open_re, close_re, mids=()):
        depth, j, marks = 0, i, []
        while j < len(self.code):
            s = self.code[j]
            if re.match(open_re, s):
                depth += 1
            elif re.match(close_re, s):
                depth -= 1
                if depth == 0:
                    return j, marks
            elif depth == 1 and any(re.match(mm, s) for mm in mids):
                marks.append(j)
            j += 1
        raise RuntimeError('no end for line %r' % self.code[i])

    def block(self, a, b):
        i = a
        while i < b:
            s = self.code[i]
            if s.startswith('If ') or s.startswith('If('):
                end, marks = self.find_end(i, r'If\b', r'EndIf\b', (r'ElseIf\b', r'Else$'))
                heads = [i] + marks
                done = False
                for k, h in enumerate(heads):
                    stop = heads[k + 1] if k + 1 < len(heads) else end
                    hs = self.code[h]
                    if hs == 'Else':
                        cond = True
                    else:
                        cond = self.expr(re.sub(r'^(ElseIf|If)\s*', '', hs))
                    if cond and not done:
                        self.block(h + 1, stop)
                        done = True
                i = end + 1
                continue
            if s.startswith('While '):
                end, _ = self.find_end(i, r'While\b', r'Loop\b')
                n = 0
                while self.expr(s[6:]):
                    self.block(i + 1, end)
                    n += 1
                    if n > 10000:
                        raise RuntimeError('loop')
                i = end + 1
                continue
            if s == 'Return':
                raise StopIteration
            self.stmt(s)
            i += 1

    def stmt(self, s):
        m = re.match(r'(?:Let\s+)?(\w+)(\[\w+\])?\s*(:=|\+=|-=|=)\s*(.*)$', s)
        if m and not s.startswith(('SetUI', 'Write', 'Inject', 'PlayerRef', 'Sv_Destruct', 'Call ')):
            name, idx, op, rhs = m.groups()
            val = self.value(rhs)
            if idx:
                self.v[name][int(self.expr(idx[1:-1]))] = val
            elif op == '+=':
                self.v[name] = self.v.get(name, '' if isinstance(val, str) else 0) + val
            elif op == '-=':
                self.v[name] = self.v.get(name, 0) - val
            else:
                self.v[name] = val
            return
        m = re.match(r'InjectUIComponent\s+"([^"]+)"\s+"%z ?"\s+(\w+)', s)
        if m:
            xml = self.v[m.group(2)]
            if len(xml) >= 15000:
                print('WARNING: inject of %d bytes (limit 15000) into %s' % (len(xml), m.group(1)))
            self.env.inject(m.group(1), xml)
            return
        if s.startswith('Call '):
            parts = re.findall(r'"[^"]*"|\S+', s[5:])
            fn = self.v.get(parts[0])
            self.env.call(fn, [x[1:-1] if x.startswith('"') else self.v.get(x, x) for x in parts[1:]], self)
            return
        m = re.match(r'SetUIFloat\s+"([^"]+)"\s+(\S+)', s)
        if m:
            self.env.ui[m.group(1)] = self.expr(m.group(2))
            return
        # everything else (logging, AuxVars, Sv_Destruct) does not change the XML


class Env:
    def __init__(self, ini, gek_dir, frame_units):
        self.ini, self.gek, self.frame = ini, gek_dir, frame_units
        self.injected = []
        self.ui = {}
        self.max_inject = 0

    def ini_float(self, key):
        v = self.ini.get(key.lower())
        try:
            return float(v)
        except (TypeError, ValueError):
            return 0.0

    def ui_float(self, path):
        if path.endswith('HSF_SackFrame/width'):
            return self.frame[0]
        if path.endswith('HSF_SackFrame/x') or path.endswith('HSF_SackFrame/y'):
            return 0.0
        return self.ui.get(path, 0.0)

    def loaded(self, path):
        if path.endswith('HSF_SackFrame') or path.endswith('/SACK'):
            return 1
        return 0

    def call(self, fn, args, caller=None):
        if fn == 'FORESKIN\\LibPalXml.gek':
            key, _, default = args
            v = self.ini.get(('palette:' + key).lower(), default)
            p = [float(x) for x in v.split(',')]
            if len(p) == 3:
                p.append(255)
            return '<red>%s</red><green>%s</green><blue>%s</blue><alpha>%s</alpha>' % tuple(gfmt(x) for x in p)
        if isinstance(fn, str) and fn.startswith('SACK\\') and os.path.isfile(os.path.join(self.gek, fn[5:])):
            Script(os.path.join(self.gek, fn[5:]), self).run([float(a) if not isinstance(a, str) else a for a in args])
            return ''
        return ''

    def inject(self, path, xml):
        self.max_inject = max(self.max_inject, len(xml))
        self.injected.append((path, xml))

    def xml(self):
        """one document: SACK's root rect, every later inject put into the tile its path names (SACK, SACK/Isp/Rows)"""
        root = None
        rest = []
        for path, x in self.injected:
            if path.endswith('HSF_Root'):
                root = ET.fromstring(x)
            else:
                rest.append((path, x))
        for path, x in rest:
            node = root
            for name in path.split('HSF_Root/', 1)[1].split('/')[1:]:
                node = next(c for c in node if c.get('name') == name)
            for el in ET.fromstring('<w>' + x + '</w>'):
                node.append(el)
        return ET.tostring(root, encoding='unicode')


# ---------------------------------------------------------------- sample loot
def sperm_items(path):
    """S.P.E.R.M.'s items.ini: EditorID -> (picture, w, h, category), and [Short] names"""
    out, short, sec = {}, {}, None
    if not path or not os.path.isfile(path):
        return out, short
    for line in open(path, encoding='latin-1'):
        line = line.strip()
        if line.startswith('['):
            sec = line.lower()
            continue
        m = re.match(r'(\w+)=([0-9a-fx_]+),(\d+),(\d+),(\d+)$', line)
        if m and sec == '[icon]':
            out[m.group(1).lower()] = (m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5)))
        elif sec == '[short]' and '=' in line:
            k, v = line.split('=', 1)
            short[k.strip().lower()] = v.strip()
    return out, short


# EditorID, count, name (as %n gives it), weight, value, condition 0..1 or None
SAMPLE = [
    ('WeapLaserRifle', 1, 'Laser Rifle', 8, 1200, 0.62), ('ArmorLeather', 1, 'Leather Armor', 15, 160, 0.8),
    ('WeapHuntingRifle', 1, 'Hunting Rifle', 10, 2000, 0.45), ('WeapNVMachete', 1, 'Machete', 2, 50, 0.9),
    ('WeapNV9mmPistol', 1, '9mm Pistol', 2, 75, 0.7), ('OutfitWastelandHat01', 1, 'Motorcycle Helmet', 2, 10, 0.5),
    ('RadAway', 1, 'RadAway', 0, 20, None), ('DuctTape', 2, 'Duct Tape', 0.5, 5, None),
    ('Stimpak', 3, 'Stimpak', 0, 75, None), ('NukaCola', 2, 'Nuka-Cola', 1, 20, None),
    ('Whiskey', 1, 'Whiskey', 1, 10, None), ('Ammo9mm', 42, '9mm Round', 0, 1, None),
    ('Caps001', 57, 'Bottle Cap', 0, 1, None), ('Jet', 2, 'Jet', 0, 20, None), ('BobbyPin', 6, 'Bobby Pin', 0, 1, None),
    ('AmmoMicroFusionCell', 24, 'Microfusion Cell', 0, 1, None),
]


def pack(items, cols, rows):
    """first fit, left to right, top to bottom (like Fill.gek)"""
    used = [[0] * cols for _ in range(rows)]
    out = []
    for it in items:
        w, h = min(it['w'], cols), min(it['h'], rows)
        done = False
        for y in range(rows - h + 1):
            for x in range(cols - w + 1):
                if all(not used[y + j][x + i] for j in range(h) for i in range(w)):
                    for j in range(h):
                        for i in range(w):
                            used[y + j][x + i] = 1
                    out.append(dict(it, x=x, y=y, w=w, h=h))
                    done = True
                    break
            if done:
                break
    return out


# ---------------------------------------------------------------- inputs (hand-off folder or the repo)
class Inputs:
    """where everything comes from. A hand-off folder (made by --export) holds: preview.py, bank_render.py, gek/,
    addon.ini, textures/, preview_assets/ (cache: fonts, game textures, S.P.E.R.M. pictures, backdrop.jpg)."""
    def __init__(self, folder, a):
        flat = folder and os.path.isdir(os.path.join(folder, 'gek')) and \
            os.path.isfile(os.path.join(folder, 'bank_render.py'))
        self.flat = flat
        if flat:
            self.gek = os.path.join(folder, 'gek')
            self.ini = os.path.join(folder, 'addon.ini')
            self.textures = os.path.join(folder, 'textures')
            self.bank = os.path.join(folder, 'bank_render.py')
            self.cache = os.path.join(folder, 'preview_assets')
            self.out_dir = folder
        else:
            self.gek = os.path.join(REPO, 'sack', 'NVSE', 'user_defined_functions', 'SACK')
            self.ini = DEV_INI if os.path.isfile(DEV_INI) else os.path.join(
                REPO, 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'addon.ini')
            self.textures = os.path.join(REPO, 'sack', 'textures')
            self.bank = os.path.join(REPO, 'tools', 'bank', 'preview.py')
            self.cache = HANDOFF_ASSETS
            self.out_dir = HANDOFF
        self.gek = a.gek or self.gek
        self.ini = a.ini or self.ini
        self.textures = a.textures or self.textures
        self.bank = a.bank or self.bank
        if os.path.isdir(self.bank):
            self.bank = os.path.join(self.bank, 'preview.py')
        self.cache = a.assets or self.cache

    def watched(self):
        out = [self.ini]
        for d in (self.gek, self.textures):
            for base, _, files in os.walk(d):
                out += [os.path.join(base, f) for f in files if f.lower().endswith(('.gek', '.dds'))]
        return out


def load_bank(path):
    import importlib.util
    spec = importlib.util.spec_from_file_location('bank_render', path)
    m = importlib.util.module_from_spec(spec)
    sys.modules['bank_render'] = m
    spec.loader.exec_module(m)
    return m


def setup_assets(bp, inp):
    """B.A.N.K.'s asset finder (cache, then the game) with S.A.C.K.'s own textures and S.P.E.R.M.'s pictures first;
    the font list kept in the cache so a folder without the game draws the same fonts"""
    assets = bp.Assets(inp.cache)
    get0 = assets.get

    def own(rel):
        cur = inp.textures
        for part in rel.replace('\\', '/').split('/')[1:]:
            try:
                names = {n.lower(): n for n in os.listdir(cur)}
            except OSError:
                return None
            if part.lower() not in names:
                return None
            cur = os.path.join(cur, names[part.lower()])
        return open(cur, 'rb').read() if os.path.isfile(cur) else None

    def get(rel):
        r = rel.lower().replace('\\', '/')
        if r.startswith('textures/'):
            raw = own(rel)
            if raw is not None:
                return raw
            if r.startswith('textures/foreskin/sperm/'):
                c = os.path.join(inp.cache, r)
                if os.path.isfile(c):
                    return open(c, 'rb').read()
                f = os.path.join(SPERM, 'textures', 'FORESKIN', 'SPERM', os.path.basename(r))
                if os.path.isfile(f):
                    raw = open(f, 'rb').read()
                    os.makedirs(os.path.dirname(c), exist_ok=True)
                    open(c, 'wb').write(raw)
                    return raw
        return get0(rel)
    assets.get = get

    fl = os.path.join(inp.cache, 'fonts.txt')
    fonts0 = assets.font_files()
    if getattr(assets, 'profile', None):
        os.makedirs(inp.cache, exist_ok=True)
        open(fl, 'w').write(''.join('%d=%s\n' % kv for kv in sorted(fonts0.items())))
    elif os.path.isfile(fl):
        fonts0 = {int(k): v.strip() for k, v in (l.split('=', 1) for l in open(fl) if '=' in l)}
    fonts0[27] = 'textures/fonts/FORESKIN_Bender.fnt'
    fonts0[28] = 'textures/fonts/FORESKIN_Bender_Bold.fnt'
    assets.font_files = lambda: dict(fonts0)

    # S.P.E.R.M.'s list, kept in the cache too
    items = os.path.join(inp.cache, 'sperm_items.ini')
    src = os.path.join(SPERM, 'config', 'FORESKIN', 'SPERM', 'items.ini')
    if os.path.isfile(src):
        os.makedirs(inp.cache, exist_ok=True)
        if not os.path.isfile(items) or os.path.getmtime(src) > os.path.getmtime(items):
            shutil.copyfile(src, items)
    # the blurred game picture behind (B.A.N.K.'s)
    bd = os.path.join(inp.cache, 'backdrop.jpg')
    if not os.path.isfile(bd):
        for p in (os.path.join(HANDOFF_BANK, 'preview_assets', 'backdrop.jpg'),
                  os.path.join(os.path.dirname(inp.bank), 'preview_assets', 'backdrop.jpg')):
            if os.path.isfile(p):
                os.makedirs(inp.cache, exist_ok=True)
                shutil.copyfile(p, bd)
                break
    return assets, items


# ---------------------------------------------------------------- one picture
class Look:
    """what one picture shows"""
    def __init__(self, state='found', hover=0, menu=None, inspect=False, mode='key', stolen=False, title=None,
                 ak=2, flash=0, sl=None, desc=None):
        # ak: the glyph's frame 0..23 (7.5 degrees each); sl: the slide 0..1 (None = 1 while searching, else 0)
        self.ak, self.flash = ak, flash
        self.desc = desc   # INSPECT description (None: B42 Descriptions' text from the game folder if there, else made)
        self.sl = sl if sl is not None else (1 if state == 'searching' else 0)
        self.state, self.hover, self.menu, self.inspect = state, hover, menu, inspect
        self.mode, self.stolen, self.title = mode, stolen, title


def hint(look):
    """Hint.gek (E take, R all, F open: the addon.ini's keys)"""
    if look.state == 'unsearched':
        return 'E  SEARCH      F  OPEN'
    if look.mode == 'mouse':
        return 'CLICK  SEARCH   DBL CLICK  TAKE   RMB  MENU / STOP   R  ALL   E  DONE'
    return 'E  LOOT      R  ALL      F  OPEN'


def build(bp, inp, ini):
    size = ini.get('sackframe:size', '674x540').split('x')
    frame = (float(size[0]) * 960 / 1440, float(size[1]) * 960 / 1440)
    env = Env(ini, inp.gek, frame)
    real = env.ini_float
    # NoLazyGrid is read from FORESKIN.ini: treat it as 1 so BuildGrid runs at once
    env.ini_float = lambda k: 1.0 if k.lower() == 'debug:nolazygrid' else real(k)
    Script(os.path.join(inp.gek, 'Build.gek'), env).run()
    # the menu, the amount picker and the INSPECT window (Pop.gek makes them the first time they are needed)
    for g in ('PopCtx.gek', 'PopAmt.gek', 'PopIsp.gek'):
        if os.path.isfile(os.path.join(inp.gek, g)):
            Script(os.path.join(inp.gek, g), env).run()
    return env


def fill(bp, top, ini, look, sp, short):
    sack = top.kids[0]
    cols, rows = int(bp.num(bp.get(sack, '_cols'))), int(bp.num(bp.get(sack, '_rows')))
    cs = bp.num(bp.get(sack, '_cs'))
    # where on the screen: [SackFrame] X / Y (centre anchor, pixels at 1440), the grid 40 units under its top (1.2)
    fx = float(ini.get('sackframe:x', '225')) * 960 / 1440
    fy = float(ini.get('sackframe:y', '-294')) * 960 / 1440
    sw = bp.SCREEN[0] / bp.PX
    ox, oy = sw / 2 + fx, 480 + fy + 40
    bp.setv(top, 'SACK', 'x', ox)
    bp.setv(top, 'SACK', 'y', oy)
    bp.setv(top, 'SACK', '_on', 1)

    items = []
    if look.state != 'empty':
        for edid, n, name, wg, val, cnd in SAMPLE:
            e = sp.get(edid.lower())
            if not e:
                continue
            pic, w, h, cat = e
            items.append(dict(edid=edid, pic='FORESKIN\\SPERM\\%s.dds' % pic, w=w, h=h, cat=cat, n=n, name=name,
                              wg=wg, val=val, cnd=cnd, short=short.get(edid.lower(), name)))
    items.sort(key=lambda i: -i['w'] * i['h'])
    placed = pack(items, cols, rows)
    half = len(placed) // 2
    for k, it in enumerate(placed):
        c = 'SACK/C%d' % k
        found = look.state == 'found' or (look.state == 'searching' and k < half)
        for t, v in (('x', it['x'] * cs + 1), ('y', it['y'] * cs + 1), ('_w', it['w'] * cs - 1), ('_h', it['h'] * cs - 1),
                     ('_ix', 0), ('_iy', 0), ('_iw', it['w'] * cs - 1), ('_ih', it['h'] * cs - 1),
                     ('_has', 1), ('_rv', 1 if found else 0), ('_kc', it['cat']), ('_cv', 1 if it['n'] > 1 else 0),
                     ('_hp', -1)):
            bp.setv(top, c, t, v)
        bp.setv(top, c + '/I', 'filename', it['pic'])
        for s in ('S1', 'S2', 'S3', 'S4'):
            bp.setv(top, c + '/' + s, 'filename', it['pic'])
        bp.setv(top, c + '/N', 'string', str(it['n']))
        for s in ('K', 'Kd0', 'Kd1', 'Kd2', 'Kd3'):
            if sack.child('C%d' % k).child(s) is not None:
                bp.setv(top, c + '/' + s, 'string', it['short'] if found else '???')
        if not found:
            for j in range(it['h']):
                for i in range(it['w']):
                    bp.setv(top, 'SACK/G%d' % ((it['y'] + j) * cols + it['x'] + i), '_uf',
                            2 if (look.state == 'searching' and k == half) else 1)
    # the selection / hover (Sel.gek): the name and the weight / value / condition line under the grid
    sel = None
    hv = look.hover
    if look.menu == 'amount' or look.menu == 'ctx':
        hv = next((k for k, it in enumerate(placed) if it['n'] > 1), 0)
    if placed and hv is not None and 0 <= hv < len(placed) and look.state == 'turnedup':
        # turned up, not examined (???): Sel.gek puts the veil on it but names nothing
        sel = placed[hv]
        for t, v in (('_sx', sel['x'] * cs), ('_sy', sel['y'] * cs), ('_sw', sel['w'] * cs - 1),
                     ('_sh', sel['h'] * cs - 1), ('_sv', 1)):
            bp.setv(top, 'SACK', t, v)
        sel = None
        bp.setv(top, 'SACK/Nm', 'string', ' ')
        bp.setv(top, 'SACK', '_iv', 0)
    elif placed and hv is not None and 0 <= hv < len(placed) and look.state in ('found', 'searching') and \
            (look.state == 'found' or hv < half):
        sel = placed[hv]
        for t, v in (('_sx', sel['x'] * cs), ('_sy', sel['y'] * cs), ('_sw', sel['w'] * cs - 1),
                     ('_sh', sel['h'] * cs - 1), ('_sv', 1)):
            bp.setv(top, 'SACK', t, v)
        nm = '%s (%d)' % (sel['name'], sel['n']) if sel['n'] > 1 else sel['name']
        # Sel.gek 1.2: the info bar's right side - weight, value of one item, condition in percent
        bp.setv(top, 'SACK/Nm', 'string', nm)
        bp.setv(top, 'SACK/Wv', 'string', '%.1f' % sel['wg'])
        bp.setv(top, 'SACK/Vl', 'string', '%.0f' % sel['val'])
        if sel['cnd'] is not None:
            bp.setv(top, 'SACK/Cn', 'string', '%.0f%%' % math.floor(sel['cnd'] * 100 + 0.5))
        bp.setv(top, 'SACK', '_cn', 1 if sel['cnd'] is not None else 0)
        bp.setv(top, 'SACK', '_iv', 1)
    else:
        bp.setv(top, 'SACK/Nm', 'string', 'EMPTY' if look.state == 'empty' else ' ')
        bp.setv(top, 'SACK', '_iv', 0)
    title = (look.title or 'DESK').upper()
    bp.setv(top, 'SACK/Ttl', 'string', title)
    bp.setv(top, 'SACK/TtlS', 'string', title)   # Tick.gek 1.2: the red copy shown while stealing
    bp.setv(top, 'SACK', '_so', 1)
    # Tick.gek: _qs searching (ring, SEARCHING, X, time), _sbv the button active (something left to turn up)
    srch = look.state == 'searching'
    bp.setv(top, 'SACK', '_qs', 1 if srch else 0)
    bp.setv(top, 'SACK', '_sbv', 1 if srch else (-1 if look.state == 'unsearched' else 0))
    bp.setv(top, 'SACK/St', 'string', '1.5s')
    bp.setv(top, 'SACK/Sts', 'string', '1.5s')
    # PopTick.gek: the turning glyph's frame (7.5 degrees, from the angle _sa that also drives the rim's breathing),
    # the slide _sl with the X and time faded by it, the SEARCHED flash
    bp.setv(top, 'SACK', '_sa', look.ak * 7.5 * 3.14159265 / 180 * 2 % 6.2832)
    bp.setv(top, 'SACK/Sp', 'filename', 'FORESKIN\\Addons\\SACK\\rfr_%02d.dds' % look.ak)
    bp.setv(top, 'SACK/SbF', 'alpha', look.flash)
    bp.setv(top, 'SACK', '_sl', look.sl)
    fade = max(0.0, look.sl * 5 - 4)   # the X and the time: only over the slide's last fifth
    for t in ('Cx', 'Cxt', 'St'):
        bp.setv(top, 'SACK/' + t, 'alpha', 255 * fade)
    bp.setv(top, 'SACK/Sts', 'alpha', 170 * fade)
    bp.setv(top, 'SACK', '_st', 1 if look.stolen else 0)
    bp.setv(top, 'SACK', '_us', 1 if look.state == 'unsearched' else 0)
    bp.setv(top, 'SACK/Sbt', 'string', {'unsearched': 'SEARCH', 'searching': 'SEARCHING'}.get(look.state, 'SEARCHED'))
    bp.setv(top, 'SACK/Hint', 'string', hint(look))
    bp.setv(top, 'SACK/Pg', 'string', ' ')   # Fill.gek: '1 / 2' only with more than one page

    # the cursor where a menu opens: the middle of the selected item
    cx = ox + (sel['x'] + sel['w'] / 2) * cs if sel else ox + cs
    cy = oy + (sel['y'] + sel['h'] / 2) * cs if sel else oy + cs
    if look.menu == 'ctx' and sel:
        # Pop.gek: TAKE / TAKE AMOUNT (">" opens the picker, off for a single item) / INSPECT, the second row hovered
        for i, (t, ic, more) in enumerate((('TAKE', 'ctx_add', 0), ('TAKE AMOUNT', 'ctx_amt', 1), ('INSPECT', 'ctx_info', 0))):
            q = 'SACK/Ctx/R%d' % i
            on = 0 if (i == 1 and sel['n'] <= 1) else 1
            bp.setv(top, q, 'visible', 1)
            bp.setv(top, q + '/H', 'visible', 1 if i == 1 else 0)
            for n in ('T', 'TH'):
                bp.setv(top, q + '/' + n, 'string', t)
            bp.setv(top, q + '/Ic', 'filename', 'FORESKIN\\Addons\\SACK\\icons\\%s.dds' % ic)
            bp.setv(top, q + '/Gt', 'visible', more)
            for n in ('T', 'Ic', 'Gt'):
                bp.setv(top, q + '/' + n, 'alpha', 255 if on else 100)
        h = 1 + 19 * 3
        x, y = cx + 4, cy + 4
        if x + 160 > sw:
            x = cx - 4 - 160
        if y + h > 960:
            y = cy - 4 - h
        bp.setv(top, 'SACK/Ctx', '_h', h)
        bp.setv(top, 'SACK/Ctx', 'x', x - ox)
        bp.setv(top, 'SACK/Ctx', 'y', y - oy)
        bp.setv(top, 'SACK/Ctx', 'visible', 1)
    if look.menu == 'amount' and sel:
        # Pop.gek: the split dialog at the cursor - name, amount, "/ most", value, knob and fill (12 of most)
        am = max(1, round(sel['n'] * 0.3))
        mx = sel['n']
        bp.setv(top, 'SACK/Amt', 'x', cx + 4 - ox)
        bp.setv(top, 'SACK/Amt', 'y', cy + 4 - oy)
        bp.setv(top, 'SACK/Amt/N', 'string', sel['name'].upper())
        bp.setv(top, 'SACK/Amt/Q', 'string', '%d' % am)
        bp.setv(top, 'SACK/Amt/M', 'string', '/ %d' % mx)
        bp.setv(top, 'SACK/Amt/P', 'string', '%d' % math.floor(sel['val'] * am))
        kx = 12 + math.floor((am - 1) / max(1, mx - 1) * 161 + 0.5)
        bp.setv(top, 'SACK/Amt/Kn', 'x', kx)
        bp.setv(top, 'SACK/Amt/Fl', 'width', kx - 9)
        bp.setv(top, 'SACK/Amt/B2/H', 'visible', 1)
        bp.setv(top, 'SACK/Amt', 'visible', 1)
    if look.inspect and placed:
        it = placed[0]   # the biggest item (Isp.gek: the grid tile's own picture, its shape kept)
        k = 0
        P = 'SACK/Isp'
        bp.setv(top, P + '/N', 'string', it['name'])
        bp.setv(top, P + '/Pa', 'string', 'Weapons > Energy' if it['edid'].startswith('Weap') else 'Misc')
        bp.setv(top, P + '/Wg', 'string', '%.2f' % it['wg'])
        bp.setv(top, P + '/I', 'filename', it['pic'])
        iw, ih = it['w'] * cs - 1, it['h'] * cs - 1
        s = min(406 / iw, 195 / ih, 110 * it['w'] / iw)
        iw, ih = math.floor(iw * s), math.floor(ih * s)
        for t, v in (('width', iw), ('height', ih), ('x', 1 + math.floor((478 - iw) / 2)),
                     ('y', 40 + math.floor((230 - ih) / 2)), ('visible', 1)):
            bp.setv(top, P + '/I', t, v)
        # Info.gek -> InfRow.gek: name, value, glyph, tone (0 ink, 1 red, 2 green)
        irows = [('Damage', '22', 'st_dmg', 0), ('DPS', '63', 'st_dps', 0),
                ('Condition', '%d/%d' % (round(it['cnd'] * 500) if it['cnd'] else 500, 500), 'st_cnd', 0),
                ('Ammo', 'Microfusion Cell', 'cat_ammo', 0), ('Weight', '%.2f' % it['wg'], 'st_wg', 0),
                ('Value', '%d' % it['val'], 'cur', 0), ('Value / weight', '%.1f' % (it['val'] / max(it['wg'], 0.01)),
                                                         'st_vw', 0),
                ('Crit. chance', 'x1.5', 'st_fx', 2), ('Weapon spread', '+0.4', 'st_fx', 1)]
        half_r = (len(irows) + 1) // 2
        tones = {0: (200, 202, 202), 1: (176, 24, 24), 2: (110, 154, 90)}
        for k, (n, v, ic, tone) in enumerate(irows):
            q = P + '/Rows/K%d' % k
            bp.setv(top, q + '/Ic', 'filename', 'FORESKIN\\Addons\\SACK\\icons\\%s.dds' % ic)
            bp.setv(top, q + '/L', 'string', n.upper())
            bp.setv(top, q + '/V', 'string', v)
            for ch, c in zip(('red', 'green', 'blue'), tones[tone]):
                bp.setv(top, q + '/V', ch, c)
            bp.setv(top, q, 'x', 8 if k < half_r else 243)
            bp.setv(top, q, 'y', 278 + 21 * (k if k < half_r else k - half_r))
            bp.setv(top, q, 'visible', 1)
        hh = 278 + 21 * half_r + 4
        bp.setv(top, P + '/DR', 'y', hh)
        bp.setv(top, P + '/D', 'y', hh + 6)
        # IspDsc.gek: own table, B42 Descriptions, the form's, else a line made from the kind (never empty)
        desc = look.desc if look.desc is not None else b42_text(it['edid'])
        if not desc:
            desc = 'An energy rifle. Uses Microfusion Cell.' if it['edid'].startswith('Weap') else 'Miscellaneous item.'
        desc = desc if len(desc) <= 600 else desc[:597] + '...'
        bp.setv(top, P + '/D', 'string', desc)
        bp.setv(top, P + '/DR', 'visible', 1)
        bp.setv(top, P + '/D', 'visible', 1)
        hh += 17 * ((len(desc) + 74) // 75) + 12 + 4   # Isp.gek's estimate (the game measures the text if it can)
        bp.setv(top, P, '_h', hh)
        bp.setv(top, P, 'x', math.floor((sw - 480) / 2) - ox)
        bp.setv(top, P, 'y', max(0, math.floor((960 - hh) / 2) - 40) - oy)
        bp.setv(top, P, 'visible', 1)
    gw, gh = cols * cs + 1, rows * cs + 1
    box = [ox - 12, oy - 48, ox + gw + 12, oy + gh + 74]
    for p, w in (('SACK/Ctx', 160), ('SACK/Amt', 190), ('SACK/Isp', 480)):
        t = top.kids[0]
        for n in p.split('/')[1:]:
            t = t.child(n) if t is not None else None
        if t is not None and bp.num(bp.get(t, 'visible', 0.0)):
            x0, y0 = ox + bp.num(bp.get(t, 'x', 0.0)), oy + bp.num(bp.get(t, 'y', 0.0))
            hgt = bp.num(bp.get(t, '_h', 0.0)) or 140
            box = [min(box[0], x0 - 12), min(box[1], y0 - 12), max(box[2], x0 + w + 12), max(box[3], y0 + hgt + 12)]
    return dict(ox=ox, oy=oy, cs=cs, cols=cols, rows=rows, box=box, n=len(placed))


def b42_text(edid):
    """B42 Descriptions' text for an EditorID from the game folder's mods (repo mode, preview only), else None"""
    import glob
    root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'game', 'mods'))
    for f in sorted(glob.glob(os.path.join(root, '*', '[Cc]onfig', 'B42Descriptions', '*', '*.ini'))):
        try:
            for line in open(f, encoding='cp1252', errors='replace'):
                k, _, v = line.partition('=')
                if v and k.strip().lower() == edid.lower():
                    return v.strip()
        except OSError:
            pass
    return None


def render(bp, inp, ini, assets, look, sp, short, backdrop=None):
    import numpy as np
    from PIL import Image
    env = build(bp, inp, ini)
    top = bp.parse(env.xml())
    info = fill(bp, top, ini, look, sp, short)
    info['injects'], info['largest'] = len(env.injected), env.max_inject
    bp.FRAME_X, bp.FRAME_Y = 0, 0
    cv = bp.Canvas(assets, *bp.SCREEN)
    bp.TEXSIZE[0] = lambda fn: (lambda t: (t.shape[1], t.shape[0]) if t is not None else None)(cv.texture(fn))
    bd = backdrop or os.path.join(assets.cache, 'backdrop.jpg')
    if bd == 'bright':
        cv.img[:] = bp.bright_scene()
    elif os.path.isfile(bd):
        b = Image.open(bd).convert('RGB').resize(bp.SCREEN)
        cv.img[:] = np.asarray(b, np.float32) / 255.0
    else:
        cv.img[:] = (0.07, 0.065, 0.06)

    def walk(t):
        yield t
        for k in t.kids:
            yield from walk(k)
    for t in walk(top):
        if t.tag == 'text' and 'width' not in t.traits:
            f = cv.font(int(bp.num(bp.get(t, 'font', 1.0))))
            st = str(bp.get(t, 'string', ''))
            if f is not None and st.strip():
                el = ET.Element('width')
                el.text = str(f.width(st) * bp.num(bp.get(t, 'zoom', 100.0)) / 100.0)
                t.traits['width'] = el
                el = ET.Element('height')
                el.text = str(f.line * bp.num(bp.get(t, 'zoom', 100.0)) / 100.0)
                t.traits['height'] = el
    for t in walk(top):
        t.memo.clear()
    info['tiles'] = sum(1 for t in walk(top) if t.tag in ('image', 'text', 'rect'))
    for depth, order, t, x, y in bp.collect(top):
        al = bp.num(bp.get(t, 'alpha', 255.0))
        if t.tag == 'image':
            fn = bp.get(t, 'filename', '')
            if not fn:
                continue
            cv.image(fn, x, y, bp.num(bp.get(t, 'width', 0.0)), bp.num(bp.get(t, 'height', 0.0)), bp.colour(t), al)
        else:
            # calibrated on an in-game shot (Metal Box, 2026-12-15): the game draws S.A.C.K.'s texts 2 px lower
            cv.text(str(bp.get(t, 'string', '')), bp.num(bp.get(t, 'font', 1.0)), x, y + TEXT_DY, bp.num(bp.get(t, 'zoom', 100.0)),
                    bp.num(bp.get(t, 'justify', 1.0)), bp.colour(t), al, bp.num(bp.get(t, 'wrapwidth', 0.0)))
    img = Image.fromarray((np.clip(cv.img, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
    return img, cv.missing, info


SHEET = [
    ('UNSEARCHED', dict(state='unsearched')),
    ('searching (half found, ??? cells)', dict(state='searching', hover=0)),
    ('found, the first item selected', dict(state='found', hover=0)),
    ('hover / selection on a small item', dict(state='found', hover=9)),
    ('right-click menu', dict(state='found', menu='ctx')),
    ('TAKE AMOUNT', dict(state='found', menu='amount')),
    ('INSPECT (flat picture)', dict(state='found', inspect=True)),
    ('empty container', dict(state='empty', title='Metal Box')),
    ('mouse mode, stealing', dict(state='found', hover=2, mode='mouse', stolen=True, title='Filing Cabinet')),
]


def main():
    sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', nargs='?', help='a hand-off folder (made by --export); default: the repo + the game')
    ap.add_argument('--state', default='found', choices=('found', 'unsearched', 'searching', 'turnedup', 'empty'))
    ap.add_argument('--hover', type=int, default=0, help='select / hover item N (-1: none)')
    ap.add_argument('--desc', help='the INSPECT description text (default: B42 Descriptions from the game folder, else made)')
    ap.add_argument('--menu', choices=('ctx', 'amount'), help='the right-click menu or the TAKE AMOUNT dialog')
    ap.add_argument('--inspect', action='store_true', help='the INSPECT window for the biggest item')
    ap.add_argument('--mode', default='key', choices=('key', 'mouse'), help='key line under the grid')
    ap.add_argument('--stolen', action='store_true', help='taking is stealing (red title)')
    ap.add_argument('--title', help='container name (default DESK)')
    ap.add_argument('--out', help='picture (default <folder>/render_sack.png)')
    ap.add_argument('--crop', help='X,Y,W,H in units from the grid\'s top left: also write <out>_crop.png, zoomed')
    ap.add_argument('--zoom', type=int, default=4)
    ap.add_argument('--bright', action='store_true', help='a sunny test scene behind instead of the game picture')
    ap.add_argument('--backdrop', help='picture behind (default preview_assets/backdrop.jpg)')
    ap.add_argument('--no-sheet', action='store_true', help='skip render_sack_all.png (every state in one picture)')
    ap.add_argument('--watch', action='store_true', help='render again when a .gek / .dds / the ini changes (opens imv)')
    ap.add_argument('--show', action='store_true', help='open the pictures in imv (it reloads when they change)')
    ap.add_argument('--export', metavar='DIR', help='make a hand-off folder: this script, B.A.N.K.\'s renderer, the '
                                                   '.gek files, the ini, the textures and the asset cache')
    ap.add_argument('--ini', help='addon.ini (default: the folder\'s, else Bald\'s dev mod, else the repo\'s)')
    ap.add_argument('--gek', help='folder with Build.gek ... (default: the folder\'s gek/, else the repo\'s)')
    ap.add_argument('--bank', help='B.A.N.K.\'s preview.py (bank_render.py in a hand-off folder)')
    ap.add_argument('--textures', help='S.A.C.K.\'s own textures folder (looked up before the game)')
    ap.add_argument('--assets', help='asset cache folder (default preview_assets)')
    a = ap.parse_args()

    if a.export:
        export(a)
        return
    inp = Inputs(a.folder, a)
    bp = load_bank(inp.bank)
    os.makedirs(inp.out_dir, exist_ok=True)
    out = a.out or os.path.join(inp.out_dir, 'render_sack.png')
    look = Look(a.state, None if a.hover < 0 else a.hover, a.menu, a.inspect, a.mode, a.stolen, a.title, desc=a.desc)
    backdrop = 'bright' if a.bright else a.backdrop

    def once():
        from PIL import Image, ImageDraw
        t0 = time.time()
        ini = read_ini(inp.ini)
        assets, items_ini = setup_assets(bp, inp)
        sp, short = sperm_items(items_ini)
        img, missing, info = render(bp, inp, ini, assets, look, sp, short, backdrop)
        img.save(out)
        msg = 'wrote %s' % out
        if a.crop:
            x, y, w, h = [float(v) for v in a.crop.split(',')]
            px = bp.PX
            c = img.crop((round((info['ox'] + x) * px), round((info['oy'] + y) * px),
                          round((info['ox'] + x + w) * px), round((info['oy'] + y + h) * px)))
            c = c.resize((c.width * a.zoom, c.height * a.zoom), Image.NEAREST)
            cp = os.path.splitext(out)[0] + '_crop.png'
            c.save(cp)
            msg += ', crop ' + cp
        if not a.no_sheet:
            panels = []
            for label, kw in SHEET:
                im, m2, inf2 = render(bp, inp, ini, assets, Look(**kw), sp, short, backdrop)
                missing |= m2
                b = [round(v * bp.PX) for v in inf2['box']]
                panels.append((label, im.crop(b)))
            cw = [max(p.width for _, p in panels[c::3]) for c in range(3)]
            rh = [max(p.height for _, p in panels[r * 3:r * 3 + 3]) + 34 for r in range(3)]
            sheet = Image.new('RGB', (sum(cw), sum(rh)), (0, 0, 0))
            d = ImageDraw.Draw(sheet)
            for i, (label, p) in enumerate(panels):
                x0, y0 = sum(cw[:i % 3]), sum(rh[:i // 3])
                sheet.paste(p, (x0, y0 + 34))
                d.text((x0 + 10, y0 + 4), label, fill=(255, 210, 60), font_size=24)
            sp_ = os.path.splitext(out)[0] + '_all.png'
            sheet.save(sp_)
            msg += ' and ' + sp_
            # the header's animation: the slide into SEARCHING (eased 0 .. 1), the glyph turning and the rim breathing,
            # the slide back with the SEARCHED flash
            strip = []
            for kw in [dict(state='searching', sl=v, ak=0) for v in (0.0, 0.6, 0.9)] + \
                      [dict(state='searching', ak=k) for k in (0, 8, 16)] + \
                      [dict(state='found', sl=v, flash=f) for v, f in ((0.9, 105), (0.4, 60), (0.0, 0))]:
                im, m2, inf2 = render(bp, inp, ini, assets, Look(**kw), sp, short, backdrop)
                x1 = (inf2['ox'] + inf2['cols'] * inf2['cs'] + 4) * bp.PX
                y0 = (inf2['oy'] - 37) * bp.PX
                strip.append(im.crop((round(x1 - 160 * bp.PX), round(y0), round(x1), round(y0 + 34 * bp.PX))))
            an = Image.new('RGB', (strip[0].width * 3, strip[0].height * 3), (0, 0, 0))
            for i, p in enumerate(strip):
                an.paste(p, ((i % 3) * p.width, (i // 3) * p.height))
            an = an.resize((an.width * 2, an.height * 2), Image.NEAREST)
            ap_ = os.path.splitext(out)[0] + '_anim.png'
            an.save(ap_)
            msg += ' and ' + ap_
        msg += ' (%.1f s; grid %d x %d, cell %g units, %d items, %d injects, largest %d bytes; ini %s)' % (
            time.time() - t0, info['cols'], info['rows'], info['cs'], info['n'], info['injects'], info['largest'], inp.ini)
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
    stamp, shown = None, False
    print('watching', inp.gek, inp.textures, inp.ini, '- Ctrl+C stops')
    while True:
        files = inp.watched()
        cur = tuple(sorted((p, os.path.getmtime(p)) for p in files if os.path.isfile(p)))
        if cur != stamp:
            stamp = cur
            try:
                once()
            except Exception as e:
                print('render failed:', e)
            if not shown:
                show()
                shown = True
        time.sleep(1)


def export(a):
    """a hand-off folder like B.A.N.K.'s bank-art-chatgpt: runs anywhere with python3 + Pillow + numpy"""
    d = os.path.abspath(a.export)
    inp = Inputs(None, a)
    os.makedirs(os.path.join(d, 'gek'), exist_ok=True)
    shutil.copyfile(os.path.abspath(__file__), os.path.join(d, 'preview.py'))
    shutil.copyfile(inp.bank, os.path.join(d, 'bank_render.py'))
    readme = os.path.join(HERE, 'README_preview.txt')
    if os.path.isfile(readme):
        shutil.copyfile(readme, os.path.join(d, 'README.txt'))
    for f in os.listdir(inp.gek):
        if f.lower().endswith('.gek'):
            shutil.copyfile(os.path.join(inp.gek, f), os.path.join(d, 'gek', f))
    shutil.copyfile(inp.ini, os.path.join(d, 'addon.ini'))
    if os.path.isdir(os.path.join(d, 'textures')):
        shutil.rmtree(os.path.join(d, 'textures'))
    shutil.copytree(inp.textures, os.path.join(d, 'textures'))
    if os.path.abspath(inp.cache) != os.path.join(d, 'preview_assets') and os.path.isdir(inp.cache):
        shutil.copytree(inp.cache, os.path.join(d, 'preview_assets'), dirs_exist_ok=True)
    print('hand-off folder', d, '- run: python3 preview.py .  (in that folder)')


if __name__ == '__main__':
    main()
