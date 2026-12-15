#!/usr/bin/env python3
"""S.A.C.K. offline preview: run Build.gek + BuildGrid.gek's XML building (a small interpreter for the parts of the
script language they use), fill the grid with sample loot the way Fill.gek places it, and draw it with B.A.N.K.'s
renderer (tools/bank/preview.py of chat/bank: tiles, copy / add / mul ..., bitmap fonts, the game's textures).

  python3 tools/sack/preview.py [--out sack.png] [--ini addon.ini] [--state found|unsearched|searching]
                                [--crop] [--gek DIR] [--bank DIR]

--ini: the addon.ini read for [Palette], [SACK] and [SackFrame] (default: the repo's sack/config/...).
--gek: the folder with Build.gek / BuildGrid.gek (default: the repo's) - point it at an older copy for a before shot.
Pictures: S.P.E.R.M.'s mod in the game (S.P.E.R.M. Item Pictures) - items.ini sizes and categories.
"""
import argparse, math, os, re, sys, random
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
GAME = '/mnt/win-extra2/fallout_nuclear_sunset/game'
SPERM = os.path.join(GAME, 'mods', 'S.P.E.R.M. Item Pictures')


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
        e = re.sub(r'GetINIFloat\s+"([^"]+)"\s+"([^"]+)"', lambda m: repr(self.env.ini_float(m.group(1))), e)
        e = re.sub(r'GetUIFloat\s+"([^"]+)"', lambda m: repr(self.env.ui_float(m.group(1))), e)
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
        fmt, args = m.group(1), m.group(2).split()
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
        m = re.match(r'InjectUIComponent\s+"([^"]+)"\s+"%z"\s+(\w+)', s)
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
        """one document: SACK's root rect with every later inject as its child"""
        root = None
        kids = []
        for path, x in self.injected:
            if path.endswith('HSF_Root'):
                root = x
            else:
                kids.append(x)
        return root.replace('</rect>', ''.join(kids) + '</rect>', 1) if root.endswith('</rect>') else root


# ---------------------------------------------------------------- sample loot
def sperm_items():
    ini = os.path.join(SPERM, 'config', 'FORESKIN', 'SPERM', 'items.ini')
    out = {}
    if not os.path.isfile(ini):
        return out
    for line in open(ini, encoding='latin-1'):
        m = re.match(r'(\w+)=([0-9a-f]{8}),(\d+),(\d+),(\d+)', line.strip())
        if m:
            out[m.group(1)] = (m.group(2), int(m.group(3)), int(m.group(4)), int(m.group(5)))
    return out


SAMPLE = [  # EditorID, count, short name
    ('WeapNV9mmPistol', 1, '9mm'), ('Ammo9mm', 42, '9mm'), ('Stimpak', 3, 'Stim'), ('NukaCola', 2, 'Nuka'),
    ('WeapHuntingRifle', 1, 'Hunting'), ('OutfitWastelandHat01', 1, 'Hat'), ('Caps001', 57, 'Caps'),
    ('BoxCase9mm', 1, 'Case'), ('RadAway', 1, 'RadAway'), ('Jet', 2, 'Jet'), ('FoodCram', 1, 'Cram'),
    ('AmmoFatMans', 1, 'Nuke'), ('BobbyPin', 6, 'Pin'), ('Scrapmetal', 4, 'Scrap'),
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='sack_preview.png')
    ap.add_argument('--ini', default=os.path.join(REPO, 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'addon.ini'))
    ap.add_argument('--gek', default=os.path.join(REPO, 'sack', 'NVSE', 'user_defined_functions', 'SACK'))
    ap.add_argument('--bank', default=os.path.join(REPO, '..', 'bank', 'tools', 'bank'))
    ap.add_argument('--state', default='found', choices=('found', 'unsearched', 'searching'))
    ap.add_argument('--crop', action='store_true', help='cut the picture to the grid and its margin')
    ap.add_argument('--textures', default=os.path.join(REPO, 'sack', 'textures'),
                    help='S.A.C.K.\'s own textures folder (looked up before the game)')
    a = ap.parse_args()
    sys.path.insert(0, os.path.abspath(a.bank))
    import preview as bp
    import numpy as np
    from PIL import Image

    ini = read_ini(a.ini)
    size = ini.get('sackframe:size', '674x540').split('x')
    frame = (float(size[0]) * 960 / 1440, float(size[1]) * 960 / 1440)
    env = Env(ini, a.gek, frame)
    env.ini[('debug:nolazygrid')] = '1'
    ini_dbg = dict(env.ini)
    # NoLazyGrid is read from FORESKIN.ini: treat it as 1 so BuildGrid runs at once
    real = env.ini_float
    env.ini_float = lambda k: 1.0 if k.lower() == 'debug:nolazygrid' else real(k)
    Script(os.path.join(a.gek, 'Build.gek'), env).run()
    doc = env.xml()
    top = bp.parse(doc)
    sack = top.kids[0]
    cols, rows = int(bp.num(bp.get(sack, '_cols'))), int(bp.num(bp.get(sack, '_rows')))
    cs = bp.num(bp.get(sack, '_cs'))
    print('grid %d x %d, cell %g units, %d injects (largest %d bytes)' % (cols, rows, cs, len(env.injected), env.max_inject))

    # where on the screen: the frame's own place ([SackFrame] X / Y, centre anchor, pixels at 1440)
    fx = float(ini.get('sackframe:x', '225')) * 960 / 1440
    fy = float(ini.get('sackframe:y', '-294')) * 960 / 1440
    ox = bp.SCREEN[0] / bp.PX / 2 + fx
    oy = 480 + fy + 26
    bp.setv(top, 'SACK', 'x', ox)
    bp.setv(top, 'SACK', 'y', oy)
    bp.setv(top, 'SACK', '_on', 1)

    # the loot
    sp = sperm_items()
    items = []
    for edid, n, short in SAMPLE:
        e = sp.get(edid.lower()) or next((v for k, v in sp.items() if k.lower() == edid.lower()), None)
        if not e:
            continue
        h, w, hh, cat = e
        items.append(dict(edid=edid, pic='FORESKIN\\SPERM\\%s.dds' % h, w=w, h=hh, cat=cat, n=n, short=short))
    items.sort(key=lambda i: -i['w'] * i['h'])
    placed = pack(items, cols, rows)
    for k, it in enumerate(placed):
        c = 'SACK/C%d' % k
        found = a.state == 'found' or (a.state == 'searching' and k < len(placed) // 2)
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
                            2 if (a.state == 'searching' and k == len(placed) // 2) else 1)
    sel = placed[0] if placed else None
    if sel:
        for t, v in (('_sx', sel['x'] * cs), ('_sy', sel['y'] * cs), ('_sw', sel['w'] * cs - 1),
                     ('_sh', sel['h'] * cs - 1), ('_sv', 1)):
            bp.setv(top, 'SACK', t, v)
    title = 'DESK'
    bp.setv(top, 'SACK/Ttl', 'string', title)
    bp.setv(top, 'SACK', '_tw', len(title) * 8.4 + 22)   # Tick.gek (1.2: the name in capitals)
    bp.setv(top, 'SACK', '_so', 1)
    bp.setv(top, 'SACK', '_us', 1 if a.state == 'unsearched' else 0)
    bp.setv(top, 'SACK/Sbt', 'string', 'SEARCHED' if a.state == 'found' else 'SEARCH')
    bp.setv(top, 'SACK/Nm', 'string', placed[0]['edid'].upper() if placed else 'EMPTY')
    bp.setv(top, 'SACK/Inf', 'string', 'WEIGHT 3.5   VALUE 120   CONDITION 80%')
    bp.setv(top, 'SACK/Hint', 'string', 'E TAKE   R TAKE ALL   F OPEN')
    bp.setv(top, 'SACK/Pg', 'string', '1/1')

    # render with B.A.N.K.'s canvas; its frame offset is not used here (the SACK rect carries the place)
    bp.FRAME_X, bp.FRAME_Y = 0, 0
    assets = bp.Assets(os.path.join(os.path.abspath(a.bank), 'preview_assets'))
    own = a.textures
    get0 = assets.get

    def get(rel):
        p = os.path.join(own, *rel.replace('\\', '/').split('/')[1:]) if rel.lower().startswith('textures/') else None
        if p:
            # case-insensitive walk below sack/textures
            cur = own
            for part in rel.replace('\\', '/').split('/')[1:]:
                try:
                    names = {n.lower(): n for n in os.listdir(cur)}
                except OSError:
                    names = {}
                if part.lower() not in names:
                    cur = None
                    break
                cur = os.path.join(cur, names[part.lower()])
            if cur and os.path.isfile(cur):
                return open(cur, 'rb').read()
            sp_rel = rel.lower().replace('\\', '/')
            if sp_rel.startswith('textures/foreskin/sperm/'):
                f = os.path.join(SPERM, 'textures', 'FORESKIN', 'SPERM', os.path.basename(sp_rel))
                if os.path.isfile(f):
                    return open(f, 'rb').read()
        return get0(rel)
    assets.get = get
    fonts = assets.font_files()
    fonts[27] = 'textures/fonts/FORESKIN_Bender.fnt'
    fonts[28] = 'textures/fonts/FORESKIN_Bender_Bold.fnt'
    assets.font_files = lambda: fonts

    cv = bp.Canvas(assets, *bp.SCREEN)
    bp.TEXSIZE[0] = lambda fn: (lambda t: (t.shape[1], t.shape[0]) if t is not None else None)(cv.texture(fn))
    bd = os.path.join(assets.cache, 'backdrop.jpg')
    if os.path.isfile(bd):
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
    ntiles = sum(1 for t in walk(top) if t.tag in ('image', 'text', 'rect'))
    print('tiles: %d' % ntiles)
    for depth, order, t, x, y in bp.collect(top):
        al = bp.num(bp.get(t, 'alpha', 255.0))
        if t.tag == 'image':
            fn = bp.get(t, 'filename', '')
            if not fn:
                continue
            cv.image(fn, x, y, bp.num(bp.get(t, 'width', 0.0)), bp.num(bp.get(t, 'height', 0.0)), bp.colour(t), al)
        else:
            cv.text(str(bp.get(t, 'string', '')), bp.num(bp.get(t, 'font', 1.0)), x, y, bp.num(bp.get(t, 'zoom', 100.0)),
                    bp.num(bp.get(t, 'justify', 1.0)), bp.colour(t), al, bp.num(bp.get(t, 'wrapwidth', 0.0)))
    img = Image.fromarray((np.clip(cv.img, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
    if a.crop:
        gw, gh = cols * cs + 1, rows * cs + 1
        x0, y0 = (ox - 30) * bp.PX, (oy - 50) * bp.PX
        img = img.crop((int(x0), int(y0), int((ox + gw + 30) * bp.PX), int((oy + gh + 80) * bp.PX)))
    img.save(a.out)
    if cv.missing:
        print('missing:', ', '.join(sorted(cv.missing)))
    print('written', a.out)


if __name__ == '__main__':
    main()
