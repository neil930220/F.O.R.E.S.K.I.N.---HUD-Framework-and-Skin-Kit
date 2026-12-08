"""Offline preview of a C.O.N.D.O.M. panel (tools/condom/preview_panel.py): the parent Rect and its children from
addon.ini, drawn with the game's font 1 and the addon's textures (in ./tex), in a made-up game state, so a layout can be
checked without starting the game. Font 1 comes from the FORESKIN preview bake (tools/preview/bake_preview.py --out
x.html): font1.fnt / font1.dds next to this script are its "fonts" "1" fnt and tex[0], base64 + gzip (the .tex is
width, height, then B G R A). Fixed: Tint = Brotherhood green, Frame=Open, Glow=1.
    python3 preview_panel.py <addon.ini> <parent section> <out.png> [layout] [scale] [Channel=value ...]
    e.g. ... CdmVOrd v.png Visor 2 AmmoHasVar=0 AmmoBaseUp='MICROFUSION CELL' AmmoClipRatio=0.16"""
import sys, re, struct, math, configparser
from PIL import Image, ImageDraw
INI, PARENT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
LAYOUT = sys.argv[4] if len(sys.argv) > 4 else 'Visor'
K = float(sys.argv[5]) if len(sys.argv) > 5 else 2.0
CH = dict(WpnIsOut=1, AmmoUsesAmmo=1, AmmoHasVar=1, WpnHasCnd=1, WpnClipSize=30, AmmoClip=20, AmmoReserve=282,
          AmmoClipRatio=20/30, WpnCndRatio=0.74, WpnCnd=74, APRatio=0.64, APCur=76, LoadRatio=0.8, LoadCur=304,
          LoadMax=380, ViewSwayX=0, ViewSwayY=0, Blink=1, Flicker=0, StIsInPowerArmor=1, StPAAge=20, Var4=9, PAModel=1)
STR = dict(AmmoBaseUp='5.56 NATO', AmmoVarUp='MATCH')
for kv in sys.argv[6:]:
    k, v = kv.split('=', 1)
    try: CH[k] = float(v)
    except ValueError: STR[k] = v
SET = {'Condom:Layout': LAYOUT, 'Condom:Frame': 'Open', 'Condom:Glow': '1'}
cp = configparser.RawConfigParser(strict=False); cp.optionxform = str
cp.read_string(open(INI, encoding='utf-8', errors='replace').read())
PAL = {k: v for k, v in cp.items('Palette')}
TINT = [70, 255, 140]
def ev(expr):
    e = str(expr)
    e = re.sub(r'\bfloor\(', 'math.floor(', e)
    e = e.replace('&', ' and ').replace('|', ' or ').replace('!', ' not ').replace(' not =', '!=')
    e = re.sub(r'\b([A-Za-z_]\w*)\b', lambda m: m.group(1) if m.group(1) in ('and', 'or', 'not', 'math', 'floor', 'min', 'max') else repr(CH.get(m.group(1), 0)), e)
    return float(eval(e))
def col(spec):
    spec = spec.strip()
    m = re.match(r'(.*) if (.*) else (.*)$', spec)
    if m: return col(m.group(1)) if ev(m.group(2)) else col(m.group(3))
    p = [x.strip() for x in spec.split(',')]
    if p[0] == 'Tint': rgb = TINT; a = float(p[1]) if len(p) > 1 else 255
    elif p[0].startswith('@'):
        q = PAL[p[0][1:]].split(','); rgb = [float(x) for x in q[:3]]; a = float(q[3]) if len(q) > 3 else 255
        if len(p) > 1: a = float(p[1])
    else: rgb = [float(x) for x in p[:3]]; a = float(p[3]) if len(p) > 3 else 255
    return [int(rgb[0]), int(rgb[1]), int(rgb[2]), a]
def ifok(sec):
    s = sec.get('IfSetting')
    if not s: return True
    for cond in s.split('&'):
        k, v = cond.strip().split('=', 1)
        if SET.get(k.strip()) not in [x.strip() for x in v.split(',')]: return False
    return True
# ---- font 1
fnt = open('font1.fnt', 'rb').read(); tex = open('font1.dds', 'rb').read()
tw_, th_ = struct.unpack('<II', tex[:8])
ftex = Image.frombytes('RGBA', (tw_, th_), tex[8:8 + tw_ * th_ * 4], 'raw', 'BGRA')
lineH = struct.unpack('<f', fnt[:4])[0]
G = []
for c in range(256):
    o = 0x128 + 56 * c; f = lambda i: struct.unpack('<f', fnt[o + 4 * i:o + 4 * i + 4])[0]
    G.append(dict(w=f(9), h=f(10), l=f(11), r=f(12), top=f(13), u0=f(1), v0=f(2), u1=f(7), v1=f(8)))
base = lineH - (G[65]['h'] - G[65]['top'])
def text_w(s, z): return sum(G[min(ord(ch), 255)]['w'] + G[min(ord(ch), 255)]['l'] + G[min(ord(ch), 255)]['r'] for ch in s) * z
def tinted(img, c):
    r, g, b, a = img.split()
    out = Image.merge('RGBA', (r.point(lambda v: v * c[0] // 255), g.point(lambda v: v * c[1] // 255), b.point(lambda v: v * c[2] // 255), a.point(lambda v: int(v * c[3] / 255))))
    return out
def draw_text(canvas, s, x, y, z, c):
    pen = x; bl = y + base * z
    for ch in s:
        g = G[min(ord(ch), 255)]
        if g['w'] > 0 and g['u1'] > g['u0']:
            piece = ftex.crop((int(g['u0'] * tw_), int(g['v0'] * th_), int(g['u1'] * tw_), int(g['v1'] * th_)))
            W, H = max(1, round(g['w'] * z * K)), max(1, round(g['h'] * z * K))
            piece = tinted(piece.resize((W, H), Image.LANCZOS), c)
            canvas.alpha_composite(piece, (round((pen + g['l'] * z) * K), round((bl - g['top'] * z) * K)))
        pen += (g['w'] + g['l'] + g['r']) * z
TEXC = {}
def texture(name):
    if name not in TEXC:
        try: TEXC[name] = Image.open('tex/' + name).convert('RGBA')
        except Exception: TEXC[name] = Image.new('RGBA', (4, 4), (255, 255, 255, 255))
    return TEXC[name]
def blit(canvas, name, x, y, w, h, c):
    if w <= 0 or h <= 0 or c[3] <= 0: return
    im = tinted(texture(name).resize((max(1, round(w * K)), max(1, round(h * K))), Image.LANCZOS), c)
    canvas.alpha_composite(im, (round(x * K), round(y * K)))
# ---- parent and children
P = dict(cp.items(PARENT)); pw, ph = [float(v) for v in P['Size'].split('x')]
pad = 40
canvas = Image.new('RGBA', (int((pw + 2 * pad) * K), int((ph + 2 * pad) * K)), (24, 34, 30, 255))
# a little noise background like a scene
ImageDraw.Draw(canvas).rectangle([0, 0, canvas.width, canvas.height // 2], fill=(34, 44, 38, 255))
fc = col(P.get('Fill', '0,0,0,0'))
ov = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); ImageDraw.Draw(ov).rectangle([pad * K, pad * K, (pad + pw) * K, (pad + ph) * K], fill=(fc[0], fc[1], fc[2], int(fc[3])))
canvas.alpha_composite(ov)
kids = []
for i, s in enumerate(cp.sections()):
    d = dict(cp.items(s))
    if d.get('Parent') == PARENT and d.get('Enabled', '1') == '1' and ifok(d):
        if 'ShowWhen' in d and not ev(d['ShowWhen']): continue
        kids.append((float(d.get('Depth', 5 if d.get('Widget') == 'Text' else 1)), i, s, d))
kids.sort()
for _, _, s, d in kids:
    x = pad + ev(d.get('X', '0')); y = pad + ev(d.get('Y', '0')); w = d['Widget']
    if w == 'Icon' and 'Fill' in d:
        sw, sh = [float(v) for v in d['Size'].split('x')]
        c = col(d.get('Color', '255,255,255')); dim = float(d.get('FillDim', 28)) / 100
        blit(canvas, d['Texture'], x, y, sw, sh, c[:3] + [c[3] * dim])
        a, b = [float(v) for v in d.get('FillBox', '0,1').split(',')]
        f = max(0, min(1, ev(d['Fill'])))
        cut = (b - (b - a) * f) * sh            # from the bottom: the full picture below the fill line
        full = tinted(texture(d['Texture']).resize((max(1, round(sw * K)), max(1, round(sh * K))), Image.LANCZOS), c)
        full = full.crop((0, round(cut * K), full.width, full.height))
        canvas.alpha_composite(full, (round(x * K), round((y + cut) * K)))
    elif w == 'Icon':
        sw, sh = [float(v) for v in d['Size'].split('x')]
        blit(canvas, d['Texture'], x, y, sw, sh, col(d.get('Color', '255,255,255')))
    elif w == 'Text':
        st = re.sub(r'\{(\w+)(?::\d)?\}', lambda m: STR.get(m.group(1), str(int(round(CH.get(m.group(1), 0))))), d['Text'])
        z = float(d.get('Size', 18)) / 19.048
        tw = text_w(st, z); al = d.get('Align', 'Left').lower()
        x0 = x - tw / 2 if al == 'center' else x - tw if al == 'right' else x
        c = col(d.get('Color', '255,255,255')); shd = float(d.get('Shadow', 0))
        # calibrated against an in-game screenshot (2026-12-08): the game draws a text 5 + 0.4 x Size px higher than
        # the font's own line box puts it
        y -= 5 + 0.4 * float(d.get('Size', 18))
        if shd > 0: draw_text(canvas, st, x0 + shd, y + shd, z, [0, 0, 0, c[3]])
        draw_text(canvas, st, x0, y, z, c)
    elif w == 'Pips':
        n = int(d['Count']); pw_, ph_ = [float(v) for v in d['PipSize'].split('x')]; gap = float(d.get('Gap', 0))
        v = max(0, min(1, ev(d.get('Value', '1')))) * n
        c = col(d.get('Color', '255,255,255'))
        if 'LowColor' in d and ev(d.get('Value', '1')) < float(d.get('LowAt', 0)): c = col(d['LowColor'])
        rev = d.get('Reverse') == '1'
        for i in range(n):
            if not v > i: continue
            px = x + ((n - 1 - i) if rev else i) * (pw_ + gap)
            blit(canvas, d.get('PipTexture', 'white.dds'), px, y, pw_, ph_, c)
canvas.convert('RGB').save(OUT); print('ok', OUT, canvas.size)
