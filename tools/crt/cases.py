"""The hardware: metal cases, tubes, lamps, rendered with Blender (see bl.py).

    python cases.py <what> <out dir> [--draft]      what: tower tower_lit ammo clock ...
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *            # noqa
from layout import *        # noqa
import pcb                  # noqa

OUT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/crt/out'
DRAFT = '--draft' in sys.argv
BASE = os.path.dirname(os.path.abspath(OUT))
WORK = os.path.join(BASE, 'work')
os.makedirs(OUT, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

AMBER = (255, 150, 40)


def start(w, h, **kw):
    reset(w, h, ss=1 if DRAFT else 2, samples=20 if DRAFT else 72, **kw)


def mats():
    M = {}
    M['hull'] = paint('hull', (80, 77, 62), wear=0.45, seed=1, rust=0.55)
    M['cream'] = paint('cream', (118, 106, 80), wear=0.42, seed=7, rust=0.6, rough=0.40)
    M['maroon'] = paint('maroon', (96, 30, 24), wear=0.35, seed=12, rust=0.4, edge=4)
    M['dark'] = paint('dark', (44, 43, 40), wear=0.40, seed=21, rust=0.4)
    M['steel'] = metal('steel', (150, 144, 132))
    M['brass'] = metal('brass', (176, 128, 62), seed=4)
    M['blackp'] = plastic('blackp', (26, 24, 22))
    M['rubber'] = plastic('rubber', (20, 19, 18), rough=0.6, coat=0.0)
    M['ink'] = flat('ink', (206, 192, 154))
    M['black'] = flat('black', (6, 5, 5), 0.8)
    M['tube'] = crt_glass('tube')
    return M


def seg_boxes(mat, lit=False):
    x0, y0, x1, y1 = T_LED
    for i in range(LED_N):
        yb = y1 - 5 - i * LED_P
        m = mat(i) if callable(mat) else mat
        box('seg', x0 + 5, yb - LED_P + 5, x1 - 5, yb, 2, 12, 17.5, 1.2, m)


def tape(x0, y0, x1, y1, z, s, font, size, seed=1, ang=0.0, col=(196, 178, 134), ink=(24, 20, 18), dy=0.0):
    """a strip of masking tape with something written on it"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import numpy as np
    k = 6
    w, h = int((x1 - x0) * k), int((y1 - y0) * k)
    rng = np.random.default_rng(seed)
    a = np.zeros((h, w, 4), float)
    crepe = np.asarray(Image.fromarray((rng.normal(0, 1, (h // 10, w // 2)) * 38 + 128).clip(0, 255).astype('uint8')).resize((w, h), Image.BICUBIC)).astype(float) - 128
    big = np.asarray(Image.fromarray((rng.normal(0, 1, (4, 14)) * 50 + 128).clip(0, 255).astype('uint8')).resize((w, h), Image.BICUBIC)).astype(float) - 128
    crepe = np.rot90(np.rot90(crepe))
    a[..., :3] = np.array(col, float) + crepe[..., None] * 0.20 + big[..., None] * 0.18
    a[..., 3] = 255
    for side in (0, 1):
        edge = np.cumsum(rng.normal(0, 1, h)) * 0.9
        edge = (edge - edge.min()) % (k * 3.0) + rng.uniform(0, 2, h)
        for y in range(h):
            e = int(edge[y])
            if side == 0:
                a[y, :e, 3] = 0
            else:
                a[y, w - e - 1:, 3] = 0
    im = Image.fromarray(a.clip(0, 255).astype('uint8'), 'RGBA')
    if s:
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(os.path.join(FONTS, font + '.ttf'), int(size * k))
        bb = d.textbbox((0, 0), s, font=f)
        layer = Image.new('L', (w, h), 0)
        ImageDraw.Draw(layer).text(((w - bb[2] - bb[0]) / 2, (h - bb[3] - bb[1]) / 2 + dy * k), s, font=f, fill=235)
        layer = layer.filter(ImageFilter.GaussianBlur(k * 0.12))
        im.paste(Image.new('RGBA', (w, h), (*ink, 255)), (0, 0), Image.fromarray((np.asarray(layer).astype(float) * (np.asarray(im)[..., 3] > 0)).astype('uint8')))
    p = os.path.join(WORK, 'tape_%s_%d_%d.png' % (''.join(c for c in s if c.isalnum()) or 'x', int(x0), int(y0)))
    im.save(p)
    quad('tape', x0, y0, x1, y1, z, picture('tape' + p, p, 0.75, 0.35), ang=ang)


def tower(lit=False, rack=True):
    w, h = TOWER
    start(w, h, key=1.12)
    M = mats()
    # ---- the board and the LED bar
    x0, y0, x1, y1 = T_PCB
    p = os.path.join(WORK, 'pcb.png')
    pcb.board(int(x1 - x0), int(y1 - y0), p, lane=(12, 38, [60 + LED_P * i for i in range(1, 21)]))
    bm = picture('pcb', p, 0.42, 0.5)
    box('board', x0, y0, x1, y1, 3, 0, 5, 0.8, flat('edge', (70, 46, 24)))
    quad('boardtop', x0 + 0.6, y0 + 0.6, x1 - 0.6, y1 - 0.6, 5.15, bm)
    lx0, ly0, lx1, ly1 = T_LED
    frame('ledbox', (lx0, ly0, lx1, ly1, 3), (lx0 + 3.6, ly0 + 3.6, lx1 - 3.6, ly1 - 3.6, 2), 5, 19, 1.4, 5, 0.3, M['blackp'], hb=0.8)
    box('ledbed', lx0 + 2, ly0 + 2, lx1 - 2, ly1 - 2, 2, 5, 12, 0.5, M['black'])
    off = {}

    def off_mat(i):
        c = (64, 34, 12) if i < 12 else (66, 22, 12) if i < 16 else (62, 12, 10)
        if c not in off:
            off[c] = plastic('led%d' % i, c, rough=0.25, grime=0.3, bump=0.05)
        return off[c]
    on = {}

    def on_mat(i):
        c = (255, 146, 28) if i < 12 else (255, 82, 18) if i < 16 else (255, 32, 18)
        if c not in on:
            on[c] = flat('on%d' % i, c, 0.3, emit=2.6)
        return on[c]
    seg_boxes(on_mat if lit else off_mat)
    # scale: a mark every 200 rads
    for i in range(0, LED_N + 1, 4):
        yb = ly1 - 4 - i * LED_P + (2.4 if i else 0)
        box('tick', lx1 + 0.8, yb - 0.8, lx1 + 6, yb + 0.8, 0.3, 5.1, 5.8, 0.2, M['ink'])
        box('tick', lx0 - 6, yb - 0.8, lx0 - 0.8, yb + 0.8, 0.3, 5.1, 5.8, 0.2, M['ink'])
    # rad lamp
    cx, cy, r = T_LAMP
    disc('ring', cx, cy, [(r + 4, 5), (r + 4, 12), (r + 3, 14), (r + 1, 14.6), (r, 13.6), (r - 0.5, 10)], M['steel'], 40)
    lens = flat('lens_on', (255, 60, 24), 0.2, emit=2.2) if lit else plastic('lens', (92, 26, 14), rough=0.15, grime=0.2, bump=0.02, coat=1.0)
    disc('lens', cx, cy, [(r, 9), (r, 12), (r * 0.86, 15), (r * 0.6, 17), (r * 0.3, 18), (r * 0.08, 18.3)], lens, 40)
    trefoil(cx, cy, r * 0.70, 18.9, M['black'])
    for x, y in ((x0 + 5, y0 + 5), (x1 - 8, y0 + 5)):
        screw(x, y, 3.0, 5, M['steel'], M['black'])
    # parts beside the bar
    parts(M)
    if lit:
        # the lit version is only taken for the bar and the lamp: the rest of the tower stays away (its shadow falls
        # to the right, so it changes nothing here)
        render(os.path.join(OUT, 'tower_lit.png'))
        return
    # ---- face monitor
    a, b, c, d = T_FACE
    sx0, sy0, sx1, sy1 = T_FACE_SCR
    frame('face', (a, b, c, d, 12), (sx0 - 7, sy0 - 7, sx1 + 7, sy1 + 7, 14), 0, 42, 5, 17, 7, M['cream'])
    glass('fg', sx0 - 4, sy0 - 4, sx1 + 4, sy1 + 4, 22, 6, M['tube'])
    glow(sx0 + 8, sy0 + 8, sx1 - 8, sy1 - 8, 30, AMBER, 2.0)
    for x, y in ((a + 9, b + 9), (c - 9, b + 9), (a + 9, d - 9), (c - 9, d - 9)):
        screw(x, y, 4.0, 42, M['steel'], M['black'])
    box('plate', a + 30, d - 23, a + 118, d - 8, 2, 41.5, 43.6, 0.8, M['maroon'])
    text('MEDI-SCOPE 6', a + 74, d - 11.6, 11.5, 'barlow-condensed-700', M['ink'], 43.9)
    knob(c - 42, d - 15.5, 6.6, 42, 8, M['blackp'], M['ink'], 35, teeth=12)
    # ---- the rack with the three tubes (its own picture: it is only there while there are needs to show)
    if rack:
        a, b, c, d = T_RACK
        vw, vt, vb = VIAL
        box('back', a, b + 10, c, d, 4, 0, 6, 1.2, M['dark'])
        box('top', a + 6, b, c, b + 24, 4, 6, 30, 3, M['hull'])
        box('bot', a + 6, vb - 2, c, d, 4, 6, 30, 3, M['hull'])
        vials(M)
        tape(a + 9, d - 25, c - 3, d - 9, 30.6, 'H2O  FOOD  ZZZ', 'permanent-marker-400', 9.6, seed=5, ang=-1.0)
    # ---- chest monitor
    a, b, c, d = T_CHEST
    sx0, sy0, sx1, sy1 = T_CHEST_SCR
    frame('chest', (a, b, c, d, 14), (sx0 - 8, sy0 - 7, sx1 + 8, sy1 + 7, 18), 0, 36, 5, 19, 8, M['hull'])
    glass('cg', sx0 - 4, sy0 - 4, sx1 + 4, sy1 + 4, 14, 7, M['tube'])
    glow(sx0 + 14, sy0 + 14, sx1 - 14, sy1 - 14, 24, AMBER, 2.2)
    for x, y in ((a + 10, b + 9), (c - 10, b + 9), (a + 10, d - 9), (c - 10, d - 9)):
        screw(x, y, 4.6, 36, M['steel'], M['black'])
    lx0, ly0, lx1, ly1 = T_LCD
    frame('lcd', (lx0, ly0, lx1, ly1, 5), (lx0 + 6, ly0 + 5, lx1 - 6, ly1 - 5, 3), 34, 40, 1.8, 4, 1, M['blackp'], hb=1)
    quad('lcdg', lx0 + 4, ly0 + 4, lx1 - 4, ly1 - 4, 36.6, M['tube'])
    glow(lx0 + 14, ly0 + 9, lx1 - 14, ly1 - 9, 41, AMBER, 0.5)
    knob(264, 475, 11.5, 36, 11, M['blackp'], M['ink'], 40)
    knob(304, 475, 11.5, 36, 11, M['blackp'], M['ink'], -30)
    # cables: from the small monitor to the big one, from the rack down behind it
    cable('c1', [(230, 176, 20), (243, 182, 26), (247, 196, 30), (240, 214, 20)], 3.0, M['rubber'])
    cable('c2', [(62, 60, 14), (50, 52, 18), (40, 50, 12), (36, 60, 6)], 1.7, M['rubber'])
    render(os.path.join(OUT, 'tower.png' if rack else 'tower_bare.png'))


def trefoil(cx, cy, r, z, mat):
    for k in range(3):
        a0 = math.radians(-90 + 120 * k - 30 + 60)
        pts = []
        n = 10
        for i in range(n + 1):
            a = a0 + math.radians(60) * i / n
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        for i in range(n, -1, -1):
            a = a0 + math.radians(60) * i / n
            pts.append((cx + r * 0.32 * math.cos(a), cy + r * 0.32 * math.sin(a)))
        v = [V(x, y, z) for x, y in pts]
        m = n + 1
        f = [(i, 2 * m - 1 - i, 2 * m - 2 - i, i + 1) for i in range(n)]
        add('tref', v, f, mat, False)
    v = [V(*p) for p in circ(cx, cy, r * 0.20, z, 16)]
    add('dot', v, [tuple(reversed(range(16)))], mat, False)


def parts(M):
    """a few resistors and capacitors on the board"""
    body = plastic('res', (150, 118, 74), rough=0.4)
    bands = [flat('b%d' % i, c, 0.4) for i, c in enumerate(((120, 60, 20), (170, 30, 20), (20, 20, 20), (190, 140, 30)))]
    can = metal('can', (120, 116, 110), rough=0.25)
    rnd = random.Random(8)
    for y in (150, 232, 318, 402, 462):
        x = 16.2 if rnd.random() < 0.5 else 54.5
        L = 11
        cable('leg', [(x, y - L, 7), (x, y + L, 7)], 0.5, M['steel'])
        loft('r', [[(x + 2.6 * math.cos(t) * k, yy, 8 + 2.6 * math.sin(t) * k) for t in [2 * math.pi * i / 14 for i in range(14)]]
                   for yy, k in ((y - 7, 0.75), (y - 6, 1.05), (y - 3, 0.9), (y + 3, 0.9), (y + 6, 1.05), (y + 7, 0.75))], body, cap0=True)
        for j, dy in enumerate((-4.6, -2.0, 0.6, 3.6)):
            loft('band', [[(x + 2.75 * math.cos(t), yy, 8 + 2.75 * math.sin(t)) for t in [2 * math.pi * i / 14 for i in range(14)]]
                          for yy in (y + dy, y + dy + 1.2)], bands[(j + int(y)) % 4], cap1=False)
    for x, y in ((55, 122), (15.5, 276), (55, 366)):
        disc('cap', x, y, [(4.2, 5), (4.2, 15), (3.8, 16), (3.0, 16.2), (0.5, 16.0)], can, 24)


def vials(M, liquid=None):
    """glass tubes: a dark hollow with bright edges; liquid = colour list for the filled version"""
    vw, vt, vb = VIAL
    r = vw / 2
    for k, x in enumerate(VIALS):
        if liquid:
            m = NT('liq%d' % k)
            b = m.n('BsdfPrincipled')
            c = srgb(liquid[k])
            b.inputs['Base Color'].default_value = (*c, 1)
            b.inputs['Roughness'].default_value = 0.12
            b.inputs['Coat Weight'].default_value = 1.0
            b.inputs['Coat Roughness'].default_value = 0.05
            b.inputs['Emission Color'].default_value = (*c, 1)
            b.inputs['Emission Strength'].default_value = 0.35
            m.link(b.outputs[0], m.out.inputs[0])
            mat = m.m
        else:
            m = NT('tubeg%d' % k)
            b = m.n('BsdfPrincipled')
            b.inputs['Base Color'].default_value = (*srgb((58, 57, 50)), 1)
            b.inputs['Roughness'].default_value = 0.08
            b.inputs['Coat Weight'].default_value = 1.0
            b.inputs['Coat Roughness'].default_value = 0.04
            m.link(b.outputs[0], m.out.inputs[0])
            mat = m.m
        n = 28
        rings = []
        for y in (vt - 6, vb + 4):
            rings.append([(x + r * math.cos(t), y, 18 + r * math.sin(t)) for t in [2 * math.pi * i / n for i in range(n)]])
        loft('vial', rings, mat, cap1=False)
        # graduation marks
        for j in range(1, 8):
            y = vb - 6 - j * (vb - vt - 8) / 8
            L = 5 if j % 2 == 0 else 3
            box('g', x + 1.5, y - 0.4, x + 1.5 + L, y + 0.4, 0.2, 18 + r - 0.6, 18 + r + 0.2, 0.1, M['ink'])
        for y0, y1, rr_ in ((vt - 10, vt, 1.18), (vb - 2, vb + 6, 1.18)):
            rings = []
            for y, k2 in ((y0, 0.92), (y0 + 1, 1.0), (y1 - 1, 1.0), (y1, 0.92)):
                rings.append([(x + r * rr_ * k2 * math.cos(t), y, 18 + r * rr_ * k2 * math.sin(t)) for t in [2 * math.pi * i / n for i in range(n)]])
            loft('capring', rings, M['brass'], cap0=True, cap1=True)


def vu_face(path, w, h, piv, r, word):
    """the paper dial of the condition meter"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    import numpy as np
    k = 8
    rng = np.random.default_rng(3)
    n = np.asarray(Image.fromarray((rng.normal(0, 1, (h // 2, w // 2)) * 40 + 128).clip(0, 255).astype('uint8')).resize((w * k, h * k), Image.BICUBIC)).astype(float) - 128
    yy, xx = np.mgrid[0:h * k, 0:w * k].astype(float)
    d = np.hypot((xx / (w * k) - 0.5) * 1.1, yy / (h * k) - 0.55)
    base = np.array([206, 186, 140.]) * (1.06 - 0.42 * np.clip(d, 0, 1))[..., None] + n[..., None] * 0.10
    im = Image.fromarray(base.clip(0, 255).astype('uint8'))
    dr = ImageDraw.Draw(im)
    px, py = piv
    S_ = VU_SWING

    def pt(a, rr_):
        t = math.radians(a - 90)
        return ((px + rr_ * math.cos(t)) * k, (py + rr_ * math.sin(t)) * k)
    # red field at the low end
    for q in range(60):
        a0, a1 = -S_ + 0.30 * 2 * S_ * q / 60, -S_ + 0.30 * 2 * S_ * (q + 1.3) / 60
        dr.polygon([pt(a0, r), pt(a1, r), pt(a1, r - 5), pt(a0, r - 5)], fill=(164, 34, 24))
    for q in range(60):
        a0, a1 = -S_ + 2 * S_ * q / 60, -S_ + 2 * S_ * (q + 1.3) / 60
        dr.polygon([pt(a0, r + 0.9), pt(a1, r + 0.9), pt(a1, r), pt(a0, r)], fill=(34, 26, 20))
    for i in range(11):
        a = -S_ + 2 * S_ * i / 10
        L = 6.5 if i % 5 == 0 else 3.6
        dr.line([pt(a, r), pt(a, r - L)], fill=(34, 26, 20), width=int(k * (1.2 if i % 5 == 0 else 0.8)))
    f = ImageFont.truetype(os.path.join(FONTS, 'barlow-condensed-700.ttf'), int(11.5 * k))
    bb = dr.textbbox((0, 0), word, font=f)
    dr.text((px * k - (bb[2] + bb[0]) / 2, (py - 20) * k - (bb[3] + bb[1]) / 2), word, font=f, fill=(44, 34, 26))
    im.filter(ImageFilter.GaussianBlur(k * 0.12)).resize((w * 4, h * 4), Image.LANCZOS).save(path)


def meter(face, piv, M, z, word='CND'):
    x0, y0, x1, y1 = face
    p = os.path.join(WORK, 'vu.png')
    vu_face(p, x1 - x0, y1 - y0, (piv[0] - x0, piv[1] - y0), 40, word)
    frame('vub', (x0 - 5, y0 - 5, x1 + 5, y1 + 5, 6), (x0, y0, x1, y1, 4), z - 4, z + 5, 2.2, 5, 0.5, M['blackp'], hb=1.2)
    quad('vuf', x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, z + 0.4, picture('vuf', p, 0.55))
    # the pivot cover at the bottom
    disc('cap', piv[0], piv[1] + 2, [(9, z), (9, z + 4), (8, z + 5), (4, z + 5.6), (0.5, z + 5.8)], M['blackp'], 32)
    screw(piv[0], piv[1] + 2, 2.6, z + 5.2, M['steel'], M['black'], 20)


def ammo():
    w, h = AMMO
    start(w, h, key=1.12, seed=3)
    M = mats()
    a, b, c, d = A_BOX
    # one plate with every opening: window, digit tube, small screen
    hull = M['dark']
    box('back', a, b, c, d, 12, 0, 16, 2, hull)
    wx0, wy0, wx1, wy1 = A_WIN
    dx0, dy0, dx1, dy1 = A_DIG
    gx0, gy0, gx1, gy1 = A_GLY

    def ring(x0, y0, x1, y1, r, n=8):
        return [(p[0], p[1]) for p in rr(x0, y0, x1, y1, r, 0, n)]
    panel('front', ring(a, b, c, d, 12), [ring(wx0 - 3, wy0 - 3, wx1 + 3, wy1 + 3, 7), ring(dx0 - 3, dy0 - 3, dx1 + 3, dy1 + 3, 6), ring(gx0 - 2, gy0 - 2, gx1 + 2, gy1 + 2, 4)],
          14, 36, 3.2, M['hull'])
    # the window: a black felt bed, a steel rail at the foot, a rim
    box('felt', wx0 - 4, wy0 - 4, wx1 + 4, wy1 + 4, 2, 15, 18, 0.5, plastic('felt', (20, 17, 14), rough=0.9, grime=0.2))
    frame('rim', (wx0 - 6, wy0 - 6, wx1 + 6, wy1 + 6, 8), (wx0 - 0.5, wy0 - 0.5, wx1 + 0.5, wy1 + 0.5, 4), 30, 40, 2.4, 9, 0.6, M['cream'], hb=1.4)
    loft('rail', [rr(wx0 - 2, wy1 - 6.5, wx1 + 2, wy1 + 2, 1, 18), rr(wx0 - 2, wy1 - 6.5, wx1 + 2, wy1 + 2, 1, 23), rr(wx0 - 2, wy1 - 5.5, wx1 + 2, wy1 + 2, 1, 24)], M['steel'])
    glow(wx0 + 10, wy0 + 2, wx1 - 10, wy0 + 12, 28, (255, 176, 90), 2.4)
    for x in (wx0 + 40, wx1 - 40):
        box('hinge', x - 14, b + 3.5, x + 14, wy0 - 3.5, 2, 36, 42.5, 1.4, M['steel'])
        box('pin', x - 11, b + 6.2, x + 11, b + 9.4, 1.4, 42, 45, 1.4, M['steel'])
    # digit tube and small screen
    for x0, y0, x1, y1, r in ((dx0, dy0, dx1, dy1, 5), (gx0, gy0, gx1, gy1, 3)):
        frame('scr', (x0 - 5, y0 - 5, x1 + 5, y1 + 5, r + 3), (x0, y0, x1, y1, r), 28, 39, 2.0, 7, 0.8, M['blackp'], hb=1.2)
        glass('g', x0 - 2, y0 - 2, x1 + 2, y1 + 2, 30.2, 1.2, M['tube'])
        glow(x0 + 14, y0 + 10, x1 - 14, y1 - 10, 36, AMBER, 0.8)
    tape(*A_TAG, 37, '', 'permanent-marker-400', 10, seed=9, col=(206, 190, 150))
    meter(A_VU, A_PIV, M, 38)
    for x, y in ((a + 9, b + 9), (c - 9, b + 9), (a + 9, d - 9), (c - 9, d - 9)):
        screw(x, y, 4.2, 36, M['steel'], M['black'])
    render(os.path.join(OUT, 'ammo.png'))


def melee():
    w, h = MELEE
    start(w, h, key=1.12, seed=5)
    M = mats()
    a, b, c, d = M_BOX
    x0, y0, x1, y1 = M_GLY
    frame('b', (a, b, c, d, 10), (x0 - 4, y0 - 4, x1 + 4, y1 + 4, 6), 0, 32, 3.5, 12, 2, M['hull'])
    box('fill', x1 + 5, y0 - 8, c - 4, y1 + 8, 3, 0, 31.8, 0.4, M['hull'])
    glass('g', x0 - 3, y0 - 3, x1 + 3, y1 + 3, 20, 2, M['tube'])
    glow(x0 + 10, y0 + 10, x1 - 10, y1 - 10, 27, AMBER, 0.9)
    meter(M_VU, M_PIV, M, 34)
    for x, y in ((a + 7, b + 7), (a + 7, d - 7)):
        screw(x, y, 3.6, 32, M['steel'], M['black'])
    render(os.path.join(OUT, 'melee.png'))


DAYS = ('SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT')


def clock(lit=False):
    w, h = CLOCK
    start(w, h, key=1.12, seed=6)
    M = mats()
    a, b, c, d = C_BOX
    x0, y0, x1, y1 = C_WIN
    dx0, dy0, dx1, dy1 = C_DAYS

    def ring(q0, q1, q2, q3, r, n=8):
        return [(p[0], p[1]) for p in rr(q0, q1, q2, q3, r, 0, n)]
    box('back', a, b, c, d, 12, 0, 14, 2, M['dark'])
    holes = [ring(x0 - 3, y0 - 3, x1 + 3, y1 + 3, 8)]
    pw = (dx1 - dx0) / 7
    for i in range(7):
        holes.append(ring(dx0 + i * pw + 2, dy0, dx0 + (i + 1) * pw - 2, dy1, 3, 4))
    panel('front', ring(a, b, c, d, 13), holes, 12, 38, 4.0, M['hull'])
    frame('bez', (x0 - 7, y0 - 7, x1 + 7, y1 + 7, 11), (x0, y0, x1, y1, 7), 30, 46, 3.4, 12, 2, M['cream'], hb=1.8)
    glass('g', x0 - 3, y0 - 3, x1 + 3, y1 + 3, 32, 3, M['tube'])
    glow(x0 + 16, y0 + 12, x1 - 16, y1 - 12, 41, AMBER, 1.4)
    for i in range(7):
        xa, xb = dx0 + i * pw + 2.5, dx0 + (i + 1) * pw - 2.5
        cell = flat('on%d' % i, (255, 150, 44), 0.3, emit=2.0) if lit else plastic('off%d' % i, (60, 40, 20), rough=0.25, grime=0.3, coat=1.0)
        box('lamp', xa, dy0 + 0.6, xb, dy1 - 0.6, 2.5, 26, 34, 1.6, cell)
        text(DAYS[i], (xa + xb) / 2, dy0 + 17.0, 14.5, 'barlow-condensed-700', flat('dk%d' % i, (24, 12, 4) if lit else (150, 122, 80), 0.7), 34.4)
    # a pad for the calendar and two clips on it
    q0, q1, q2, q3 = C_CAL
    box('pad', q0 - 3, q1 - 1, q2 + 3, q3 + 3, 3, 38, 40, 0.8, M['blackp'])
    for x, y in ((a + 9, b + 9), (c - 8, b + 8), (a + 9, d - 9), (c - 9, d - 9)):
        screw(x, y, 4.0, 38, M['steel'], M['black'])
    render(os.path.join(OUT, 'clock_lit.png' if lit else 'clock.png'))


def hbar(name, x0, x1, cy, cz, r, mat, n=20):
    """a round bar lying along x"""
    rings = []
    for x in (x0, x1):
        rings.append([(x, cy + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)])
    return loft(name, rings, mat, cap0=True, cap1=True)


def printer():
    """hangs from the top edge of the screen; the paper comes out under the tear bar"""
    w, h = PRN
    start(w, h, key=1.12, seed=8)
    M = mats()
    x0, x1 = 10, w - 10
    y1 = NTF_Y - 4
    box('body', x0, -60, x1, y1, 8, 0, 40, 5, M['hull'])
    box('slot', NTF_X - 6, y1 - 3, NTF_X + NTF[0] + 6, NTF_Y + 1, 1, 0, 6, 0.4, M['black'])
    # vents
    for i in range(9):
        x = 196 + i * 13
        box('vent', x, 6, x + 7, 21, 2.4, 39.4, 40.4, 0.3, M['black'])
        box('lip', x - 1.2, 5.2, x + 8.2, 7.4, 1, 40, 42.4, 0.8, M['hull'])
    # name plate, lamp, screws
    box('plate', x0 + 26, 4, x0 + 150, 23, 2.5, 39.5, 42, 0.9, M['maroon'])
    text('EVENT  RECORDER', x0 + 88, 18.2, 14, 'barlow-condensed-700', M['ink'], 42.3)
    disc('ring', x1 - 58, 13.5, [(9, 40), (9, 44), (7.6, 45.2), (6.4, 44)], M['steel'], 32)
    disc('lens', x1 - 58, 13.5, [(6.4, 41), (6.2, 44.5), (4.5, 46.6), (2, 47.6), (0.3, 47.9)], plastic('lens', (96, 50, 12), rough=0.15, grime=0.2, bump=0.02, coat=1.0), 32)
    for x in (x0 + 12, x1 - 12):
        screw(x, 13.5, 4.2, 40, M['steel'], M['black'])
    knob(x1 - 32, 13.5, 8.0, 40, 10, M['blackp'], M['ink'], 25, teeth=14)
    # the tear bar with its teeth
    ty = NTF_Y
    box('bar', NTF_X - 8, ty - 10, NTF_X + NTF[0] + 8, ty - 1.5, 1.4, 38, 45, 1.2, M['steel'])
    st = 5.25
    n = int((NTF[0] + 12) / st)
    pts = [(NTF_X - 6, ty - 2.5)] + [(NTF_X - 6 + (NTF[0] + 12) * (i + (0.5 if j else 0)) / n, ty + (3.2 if j else -0.4)) for i in range(n) for j in (0, 1)] + [(NTF_X + NTF[0] + 6, ty - 0.4), (NTF_X + NTF[0] + 6, ty - 2.5)]
    panel('teeth', pts[::-1], [], 39, 42, 0.3, M['steel'])
    for x in (NTF_X + 6, NTF_X + NTF[0] / 2, NTF_X + NTF[0] - 6):
        screw(x, ty - 5.8, 2.6, 45, M['steel'], M['black'])
    render(os.path.join(OUT, 'printer.png'))


def clipboard():
    w, H = CLIP_W, CLIP_HEAD + CLIP_LINE * CLIP_LINES + CLIP_FOOT
    start(w, H, key=1.05, seed=9)
    M = mats()
    bx0, by0, bx1 = CLIP_BOARD
    wood = paint('hardboard', (104, 70, 42), steel=(150, 108, 66), wear=0.30, edge=5, grime=0.6, rough=0.5, bump=0.35, seed=15, scratch=0.6, rust=0.0)
    box('board', bx0, by0, bx1, H - 8, 11, 0, 9, 2.4, wood)
    px0, py0, px1 = CLIP_PAPER
    sheet = picture('sheet', os.path.join(BASE, 'paper', 'clip_sheet.png'), 0.85, 0.0)
    # more sheets under it. Nothing here may change on the way down: the foot follows the sheet at any line
    old = flat('old', (150, 136, 104), 0.9)
    quad('under2', px0 + 1, py0 + 3, px1 + 3.5, H - 16.5, 9.6, old)
    quad('under1', px0 - 2.5, py0 + 2, px1 + 1, H - 17.5, 10.2, old)

    def curl(u, v):
        k = max(0.0, (v * (H - 20 - py0) - (H - 20 - py0) + 19) / 19)            # only the last 19 pixels, in the foot
        return 0.8 + 3.4 * k * k * max(0.0, u - 0.55) / 0.45
    quad('sheet', px0, py0, px1, H - 20, 10.6, sheet, n=28, warp=curl)
    # the clip: a plate that presses, a roll, the lever
    cx = w / 2
    nickel = metal('nickel', (158, 150, 136), rough=0.28, seed=2)
    loft('press', [rr(cx - 82, 34, cx + 82, 62, 6, 12), rr(cx - 82, 34, cx + 82, 62, 6, 18), rr(cx - 81, 35, cx + 81, 61, 5, 19.4), rr(cx - 78, 38, cx + 78, 58, 4, 20)], nickel)
    hbar('groove', cx - 74, cx + 74, 53.5, 19.0, 2.6, nickel)
    hbar('roll', cx - 58, cx + 58, 31, 17, 9.5, nickel, 28)
    for s_ in (-1, 1):
        hbar('end', cx + s_ * 58 - 3, cx + s_ * 58 + 3, 31, 17, 11.5, M['steel'], 28)
    # lever: a tab that stands up at the top with a hole in it
    lever = [(cx - 44, 30), (cx - 40, 13), (cx - 30, 6), (cx + 30, 6), (cx + 40, 13), (cx + 44, 30)]
    panel('lever', lever, [circ_pts(cx, 15.5, 5.2)], 20, 25, 1.4, nickel)
    for s_ in (-1, 1):
        disc('rivet', cx + s_ * 66, 45, [(4.6, 19.6), (4.4, 21.4), (3.0, 22.8), (0.4, 23.2)], M['steel'], 24)
    render(os.path.join(OUT, 'clipboard.png'))


def circ_pts(x, y, r, n=28):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def scroll(name, size, win, M, left=None, right=None):
    """a paper strip between two end boxes, thin rails above and below; only the metal is drawn"""
    w, h = size
    x0, y0, x1, y1 = win
    for a, b in ((10, x0 + 1), (x1 - 1, w - 10)):
        box('end', a, 7, b, h - 7, 8, 0, 34, 4.5, M['hull'])
        box('in', a + 6, 15, b - 6, h - 15, 4, 33.6, 35.0, 0.8, M['dark'])
    for a, b, mat in ((y0 - 7, y0 + 0.5, M['cream']), (y1 - 0.5, y1 + 7, M['cream'])):
        box('rail', x0 - 4, a, x1 + 4, b, 2.6, 8, 24, 2.4, mat)
    n = int((x1 - x0) / 68)
    for i in range(n + 1):
        x = x0 + 8 + (x1 - x0 - 16) * i / n
        for y in (y0 - 3.4, y1 + 3.2):
            disc('rv', x, y, [(1.9, 23.6), (1.8, 24.8), (1.0, 25.6), (0.2, 25.8)], M['steel'], 12)


def compass():
    w, h = CMP
    start(w, h, key=1.12, seed=10)
    M = mats()
    scroll('cmp', CMP, CMP_WIN, M)
    x0, y0, x1, y1 = CMP_WIN
    for x in (10 + 19.5, w - 10 - 19.5):
        knob(x, h / 2, 11.5, 35, 9, M['blackp'], M['ink'], 40 if x < w / 2 else -25, teeth=16)
    # the pointer
    red = plastic('red', (178, 28, 20), rough=0.30, grime=0.1, bump=0.02, coat=0.6)
    cx = (x0 + x1) / 2
    panel('ptr', [(cx - 8.5, y0 - 8.5), (cx + 8.5, y0 - 8.5), (cx + 1.0, y0 + 10), (cx - 1.0, y0 + 10)], [], 22, 28, 1.2, red)
    box('hair', cx - 0.75, y0 + 2, cx + 0.75, y1 + 1, 0.3, 24, 25.2, 0.3, red)
    render(os.path.join(OUT, 'compass.png'))


def polygraph():
    w, h = SNK
    start(w, h, key=1.12, seed=11)
    M = mats()
    scroll('snk', SNK, SNK_WIN, M)
    # left: a small speaker, right: the pen motor with its lamp
    cx, cy = 10 + 18.5, h / 2
    disc('spk', cx, cy, [(13, 35), (13, 38), (11.6, 39.4), (10.4, 38), (10.4, 35.6), (0.2, 35.6)], M['blackp'], 36)
    for r_, n in ((0, 1), (3.6, 6), (7.2, 12)):
        for i in range(n):
            a = 2 * math.pi * i / n
            disc('hole', cx + r_ * math.cos(a), cy + r_ * math.sin(a), [(1.15, 35.7), (1.15, 36.1), (0.1, 36.1)], M['steel'], 10)
    cx = w - 10 - 18.5
    disc('mot', cx, cy + 5, [(12, 35), (12, 43), (10.6, 45), (4, 45.6), (0.2, 45.6)], M['steel'], 36)
    screw(cx, cy + 5, 4.4, 45.4, M['steel'], M['black'], 30)
    disc('lamp', cx, cy - 18, [(4.6, 35), (4.6, 37), (3.6, 39.6), (0.3, 40.4)], plastic('snl', (96, 26, 14), rough=0.15, grime=0.2, bump=0.02, coat=1.0), 24)
    render(os.path.join(OUT, 'polygraph.png'))


def enemy(lit=False):
    w, h = ENM
    start(w, h, key=1.2, seed=12)
    M = mats()
    a, b, c, d = ENM_BOX
    x, y, sw, sh, p_, n = ENM_LED
    frame('b', (a, b, c, d, 5), (x - 2.4, y - 2.0, x + p_ * (n - 1) + sw + 2.4, y + sh + 2.0, 2), 0, 14, 2.2, 5, 0.6, M['dark'], hb=0.9)
    box('bed', x - 2, y - 2, x + p_ * (n - 1) + sw + 2, y + sh + 2, 1, 4, 8.6, 0.3, M['black'])
    for i in range(n):
        col = (255, 44, 22) if i < 5 else (255, 84, 20) if i < 10 else (255, 138, 28)
        dim = (62, 14, 10) if i < 5 else (62, 24, 10) if i < 10 else (62, 36, 12)
        m = flat('on%d' % i, col, 0.3, emit=2.4) if lit else plastic('of%d' % i, dim, rough=0.25, grime=0.2, bump=0.03)
        box('s', x + p_ * i, y, x + p_ * i + sw, y + sh, 1.4, 8, 12.2, 0.9, m)
    render(os.path.join(OUT, 'enemy_lit.png' if lit else 'enemy.png'))


def enemy_lit():
    enemy(True)


# ------------------------------------------------------------------------------------------------- cells and fuel
ROW = (390, 70)
CELL_TINT = {'ec': (255, 150, 40), 'mf': (255, 74, 22), 'ecp': (96, 176, 255), 'alien': (70, 255, 130)}


def turned_y(name, cx, prof, mat, n=28, hard=0.7):
    """a part turned about a standing axis: prof = [(y, radius), ...] from the foot up"""
    rings = [[(cx + r_ * math.cos(2 * math.pi * i / n), y, 20 + r_ * math.sin(2 * math.pi * i / n)) for i in range(n)] for y, r_ in prof]
    return loft(name, rings, mat, cap0=True, cap1=True, hard=hard)


def cells(kind=None):
    """ten standing power cells: dark (kind None) or lit in the colour of their kind"""
    w, h = ROW
    start(w, h, key=1.25, seed=13)
    M = mats()
    gun = metal('gun', (104, 98, 90), rough=0.35, seed=3)
    col = CELL_TINT.get(kind)
    n = 10
    p_ = w / n
    for i in range(n):
        cx = p_ * (i + 0.5)
        # foot, brass ring, glass, ring, cap, terminal
        turned_y('foot', cx, [(68.5, 13.4), (68.2, 14.2), (60.5, 14.2), (59.5, 13.2)], gun)
        turned_y('ring', cx, [(60.0, 14.6), (59.6, 15.2), (57.2, 15.2), (56.8, 14.6)], M['brass'])
        if col:
            core = flat('core%d' % i, tuple(min(255, c * 0.80 + 62) for c in col), 0.3, emit=1.25)
            halo = flat('halo%d' % i, tuple(c * 0.80 for c in col), 0.18, emit=0.62)
            turned_y('glass', cx, [(57, 12.6), (56, 13.0), (17, 13.0), (16, 12.6)], halo)
            # bright filament bars in front of the glow
            for dx in (-5.2, 0, 5.2):
                box('bar', cx + dx - 1.25, 20, cx + dx + 1.25, 53, 1.2, 33.0, 34.4, 0.5, core)
        else:
            turned_y('glass', cx, [(57, 12.6), (56, 13.0), (17, 13.0), (16, 12.6)], crt_glass('dead%d' % i, tint=(16, 13, 10), rough=0.12))
            for dx in (-5.2, 0, 5.2):
                box('bar', cx + dx - 1.0, 20, cx + dx + 1.0, 53, 1.0, 32.6, 33.6, 0.4, flat('dbar', (46, 38, 30), 0.5))
        turned_y('ring', cx, [(17.0, 14.6), (16.6, 15.2), (14.2, 15.2), (13.8, 14.6)], M['brass'])
        turned_y('cap', cx, [(14.4, 13.8), (14.0, 14.2), (8.8, 14.2), (6.6, 12.2), (6.2, 7.0)], gun)
        turned_y('term', cx, [(6.4, 5.0), (3.0, 5.0), (2.4, 4.4), (2.2, 1.0)], M['brass'])
        # two rods that hold it together
        for s_ in (-1, 1):
            box('rod', cx + s_ * 11.2 - 1.1, 15, cx + s_ * 11.2 + 1.1, 59, 0.9, 30, 32.2, 0.6, gun)
    render(os.path.join(OUT, 'cells_%s.png' % (kind or 'off')))


def fuel(lit=False):
    """a long sight glass for the flamer: empty, or full of fuel"""
    w, h = ROW
    start(w, h, key=1.25, seed=14)
    M = mats()
    cy = 37
    gun = metal('gun', (104, 98, 90), rough=0.35, seed=3)
    for a, b, s_ in ((0, 17, 1), (w - 17, w, -1)):
        hbar('cap', a, b, cy, 20, 25, gun, 40)
        hbar('ring', (b if s_ > 0 else a - 4), (b + 4 if s_ > 0 else a), cy, 20, 26.5, M['brass'], 40)
        for i in range(3):
            box('n', a + 3 + i * 4.6, cy - 24, a + 5 + i * 4.6, cy + 24, 0.8, 38, 46, 0.6, gun)
    if lit:
        hbar('liq', 21, w - 21, cy, 20, 20, flat('liq', (214, 92, 14), 0.16, emit=0.50), 40)
        hbar('hot', 21, w - 21, cy - 2, 34, 6.5, flat('hot', (250, 160, 58), 0.3, emit=0.72), 24)
    else:
        hbar('liq', 21, w - 21, cy, 20, 20, crt_glass('fg', tint=(18, 13, 9), rough=0.12), 40)
    for y in (cy - 26, cy + 26):
        hbar('rod', 8, w - 8, y, 30, 2.4, M['steel'], 14)
    for i in range(1, 10):
        x = 21 + (w - 42) * i / 10
        L = 9 if i == 5 else 5
        box('tick', x - 0.6, cy + 20 - L, x + 0.6, cy + 20, 0.2, 40, 41, 0.2, M['ink'])
    render(os.path.join(OUT, 'fuel_on.png' if lit else 'fuel_off.png'))


def fuel_on():
    fuel(True)


def row_extra():
    cells()
    fuel()
    fuel(True)


def cells_lit():
    for k_ in CELL_TINT:
        cells(k_)



LIQ = ((58, 128, 168), (168, 104, 30), (150, 140, 176))      # water, stew, milk of sleep


def liquid():
    """the three tubes filled to the top; only the glass is taken"""
    w, h = TOWER
    start(w, h, key=1.12)
    M = mats()
    a, b, c, d = T_RACK
    vb = VIAL[2]
    box('back', a, b + 10, c, d, 4, 0, 6, 1.2, M['dark'])
    box('top', a + 6, b, c, b + 24, 4, 6, 30, 3, M['hull'])
    box('bot', a + 6, vb - 2, c, d, 4, 6, 30, 3, M['hull'])
    vials(M, LIQ)
    render(os.path.join(OUT, 'liquid.png'))


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'tower':
        tower()
    elif what == 'tower_lit':
        tower(True)
    elif what == 'tower_bare':
        tower(rack=False)
    elif what == 'clock_lit':
        clock(True)
    else:
        globals()[what]()
