"""S.A.C.K. / S.P.E.R.M.: made-up pictures for items that have no model at all - keys, notes, holotapes, caravan cards.
Only used when nothing else gives a model (the record's fields, a borrowed same-name model, sizes.ini [Model]).
  KEYM  a key (a keycard when the name / EditorID says card or pass)
  NOTE  a sheet of paper (text / image notes) or a holotape (sound / voice notes - NOTE DATA 0 / 3)
  CCRD  a caravan card: its face (rank and suit from the name) or its back
sizes.ini [Generic] Key=brass / Note=plain / Holotape=grey / Card=face picks the look (none: no picture, the
Pip-Boy icon stays); [Model] EditorID=none keeps one item without a picture. Always 1 x 1.
Meshes are made like cartridge.py's (flat colours, batch.shade_sperm), lying in the X-Z plane, the camera along +Y."""
import math, re, zlib
import numpy as np

VERSION = 'g1'          # bump when these pictures change (S.P.E.R.M. draws them again)

BRASS = (0.80, 0.60, 0.28)
STEEL = (0.70, 0.71, 0.72)
LOOKS = {
    'key': ['brass', 'steel', 'tag'],
    'keycard': ['white', 'blue'],
    'note': ['plain', 'old', 'clip'],
    'holotape': ['grey', 'olive', 'orange'],
    'card': ['face', 'red', 'blue'],
}
CHOICE = {k: v[0] for k, v in LOOKS.items()}          # sizes.ini [Generic] sets these ('none': no picture)

# ---------------------------------------------------------------- what an item gets
CARD_WORDS = re.compile(r'key\s*card|keycard|card\s*key|access\s*card|pass\s*card|\bpass\b|id\s*card', re.I)

def kind(r):
    """'key' / 'keycard' / 'note' / 'holotape' / 'card' or None"""
    t = r['type']
    if t == 'KEYM':
        return 'keycard' if CARD_WORDS.search(r.get('name') or '') or CARD_WORDS.search(r.get('edid') or '') else 'key'
    if t == 'NOTE': return 'holotape' if r.get('note') in (0, 3) else 'note'
    if t == 'CCRD': return 'card'
    return None

SUITS = {'hearts': 'H', 'diamonds': 'D', 'clubs': 'C', 'spades': 'S'}
RANKS = {'ace': 'A', 'king': 'K', 'queen': 'Q', 'jack': 'J', 'joker': '*'}

def card_face(r):
    """'<rank><suit>' from the name ('2 of Clubs - Black Chip' -> '2C'), '' when it says none"""
    n = (r.get('name') or '').lower()
    s = next((v for k, v in SUITS.items() if k in n), '')
    m = re.search(r'\b(10|[2-9]|ace|king|queen|jack|joker)\b', n)
    rank = (RANKS.get(m.group(1), m.group(1)) if m else '')
    if rank == '*': return '*'
    return rank + s if rank and s else ''

def key(r, choice=None):
    """'generic:<kind>:<look>[:<card face>]' or None; choice: sizes.ini [Generic] ({kind: look})"""
    k = kind(r)
    if not k: return None
    look = (choice or {}).get(k, CHOICE.get(k, 'none'))
    if look != 'none' and look not in LOOKS[k]: look = CHOICE[k]
    if look == 'none': return None
    if k == 'card' and look == 'face':
        f = card_face(r)
        return 'generic:card:face:' + f if f else 'generic:card:red'
    return 'generic:%s:%s' % (k, look)

# ---------------------------------------------------------------- mesh parts
def _shape(V, N, UV, T, color, spec=0.6, metal=0.0, image=None, **look):
    return dict(v=np.array(V, float), n=np.array(N, float), uv=np.array(UV, float), tris=np.array(T, np.int64),
                tex='', alpha=False, path='generic', color=np.array(color, np.float32), spec=spec, metal=metal,
                look=look, image=image)

def _ear(poly):
    """triangles of a simple polygon (counter-clockwise), ear clipping"""
    idx = list(range(len(poly))); out = []
    P = [np.array(p, float) for p in poly]
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for j in range(len(idx)):
            i0, i1, i2 = idx[j - 1], idx[j], idx[(j + 1) % len(idx)]
            a, b, c = P[i0], P[i1], P[i2]
            if cross(a, b, c) <= 1e-12: continue
            if any(cross(a, b, P[q]) >= 0 and cross(b, c, P[q]) >= 0 and cross(c, a, P[q]) >= 0
                   for q in idx if q not in (i0, i1, i2)): continue
            out.append((i0, i1, i2)); idx.pop(j); break
        else: break
    if len(idx) == 3: out.append(tuple(idx))
    return out

def _ccw(poly):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))
    return poly if a > 0 else poly[::-1]

def slab(poly, t0, t1, color, image=None, box=None, **kw):
    """a flat piece: polygon [(x, z)] in the picture's plane, from depth t0 to t1 (towards the camera = -Y).
    The front face's uv = (x, z) over box (x0, z0, x1, z1) (default the polygon's own), for an image."""
    poly = _ccw([tuple(p) for p in poly])
    n = len(poly)
    xs, zs = [p[0] for p in poly], [p[1] for p in poly]
    x0, z0, x1, z1 = box or (min(xs), min(zs), max(xs), max(zs))
    uvf = lambda x, z: ((x - x0) / ((x1 - x0) or 1), 1 - (z - z0) / ((z1 - z0) or 1))
    V, N, UV, T = [], [], [], []
    tri = _ear(poly)
    for y, ny, flip in ((-t1, -1.0, False), (-t0, 1.0, True)):          # front (towards the camera), back
        b = len(V)
        for x, z in poly: V.append((x, y, z)); N.append((0, ny, 0)); UV.append(uvf(x, z))
        for a, c, d in tri: T.append((b + a, b + d, b + c) if not flip else (b + a, b + c, b + d))
    for i in range(n):                                                 # the edge
        (xa, za), (xb, zb) = poly[i], poly[(i + 1) % n]
        dx, dz = xb - xa, zb - za; l = math.hypot(dx, dz) or 1
        nx, nz = dz / l, -dx / l
        b = len(V)
        for x, z in ((xa, za), (xb, zb)):
            for y in (-t0, -t1):
                V.append((x, y, z)); N.append((nx, 0, nz)); UV.append((0.0, 0.0))
        T += [(b, b + 2, b + 3), (b, b + 3, b + 1)]
    return _shape(V, N, UV, T, color, image=image, **kw)

def ring(cx, cz, r0, r1, t0, t1, color, n=40, **kw):
    """a flat washer: outer radius r1, hole r0"""
    a = np.linspace(0, 2 * math.pi, n + 1)
    V, N, UV, T = [], [], [], []
    for y, ny in ((-t1, -1.0), (-t0, 1.0)):
        b = len(V)
        for c in a:
            for r in (r0, r1): V.append((cx + r * math.cos(c), y, cz + r * math.sin(c))); N.append((0, ny, 0)); UV.append((c / 6.283, r))
        for k in range(n): T += [(b + 2 * k, b + 2 * k + 1, b + 2 * k + 3), (b + 2 * k, b + 2 * k + 3, b + 2 * k + 2)]
    for r, s in ((r1, 1), (r0, -1)):
        b = len(V)
        for c in a:
            for y in (-t0, -t1): V.append((cx + r * math.cos(c), y, cz + r * math.sin(c))); N.append((s * math.cos(c), 0, s * math.sin(c))); UV.append((c / 6.283, y))
        for k in range(n): T += [(b + 2 * k, b + 2 * k + 1, b + 2 * k + 3), (b + 2 * k, b + 2 * k + 3, b + 2 * k + 2)]
    return _shape(V, N, UV, T, color, **kw)

def sheet(x0, z0, x1, z1, t, color, nx=12, nz=16, **kw):
    """a thin rectangle with its front cut into a grid (so it can bend smoothly - curl()); the back is plain"""
    V, N, UV, T = [], [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x, z = x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz
            V.append((x, -t, z)); N.append((0, -1, 0)); UV.append((i / nx, 1 - j / nz))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i; b = a + 1; c = a + nx + 1; d = c + 1
            T += [(a, d, b), (a, c, d)]
    front = _shape(V, N, UV, T, color, **kw)
    back = slab([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0, t * 0.9, tuple(c * 0.85 for c in color), spec=kw.get('spec', 0.3))
    return [front, back]

def rounded(x0, z0, x1, z1, r, k=6):
    """a rounded rectangle's outline"""
    pts = []
    for cx, cz, a0 in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)):
        for j in range(k + 1):
            a = math.radians(a0 + 90 * j / k); pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts

def curl(shp, amount, axis=0):
    """bend a flat piece a little (paper): depth += amount * (x or z across it)^2"""
    for s in shp:
        v = s['v']; c = v[:, 0 if axis == 0 else 2]
        lo, hi = c.min(), c.max()
        w = (c - (lo + hi) / 2) / max(hi - lo, 1e-9) * 2
        v[:, 1] += amount * w * w
        s['n'] = None                                  # worked out again from the bent triangles
    return shp

# ---------------------------------------------------------------- the pictures drawn on faces (PIL)
def _img(w, h, bg):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (w, h), tuple(int(c * 255) for c in bg))
    return im, ImageDraw.Draw(im)

def _arr(im):
    return np.asarray(im, np.float32) / 255.0

def _font(size):
    """a bold font: Windows' Arial (S.P.E.R.M.), DejaVu (Linux), else Pillow's own"""
    from PIL import ImageFont
    for f in ('arialbd.ttf', 'DejaVuSans-Bold.ttf', '/usr/share/fonts/TTF/DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(f, size)
        except Exception: pass
    try: return ImageFont.load_default(size)
    except Exception: return ImageFont.load_default()

def paper_image(old=False):
    bg = (0.86, 0.80, 0.64) if old else (0.93, 0.92, 0.88)
    im, d = _img(240, 320, bg)
    rng = np.random.default_rng(3)
    ink = (60, 56, 52) if old else (70, 74, 86)
    d.rectangle([28, 26, 150, 38], fill=ink)                         # a heading
    y = 62
    while y < 292:
        w = int(rng.uniform(140, 186)) if y < 270 else 110
        d.rectangle([28, y, 28 + w, y + 5], fill=ink); y += 18
    if old:                                                          # stains, a darker edge
        a = _arr(im)
        yy, xx = np.mgrid[0:320, 0:240]
        edge = np.clip(1 - np.minimum.reduce([xx, yy, 239 - xx, 319 - yy]) / 26.0, 0, 1) ** 2
        st = np.exp(-(((xx - 170) / 40.0) ** 2 + ((yy - 230) / 34.0) ** 2))
        a = a * (1 - 0.22 * edge - 0.14 * st)[..., None]
        return a
    return _arr(im)

def suit(d, suit, cx, cy, r, col):
    """a suit sign drawn from circles and polygons (no font needed), r = half its height"""
    if suit == 'D':
        d.polygon([(cx, cy - r), (cx + 0.72 * r, cy), (cx, cy + r), (cx - 0.72 * r, cy)], fill=col); return
    if suit in 'HS':
        s = 1 if suit == 'H' else -1                                 # a spade is a heart upside down, with a stem
        c = 0.5 * r; oy = cy - s * 0.42 * r
        for ox in (cx - c, cx + c): d.ellipse([ox - c, oy - c, ox + c, oy + c], fill=col)
        d.polygon([(cx - 2 * c + 0.06 * r, oy + s * 0.25 * c), (cx + 2 * c - 0.06 * r, oy + s * 0.25 * c), (cx, cy + s * r)], fill=col)
        if suit == 'S':
            d.polygon([(cx, cy + 0.45 * r), (cx - 0.42 * r, cy + r * 1.05), (cx + 0.42 * r, cy + r * 1.05)], fill=col)
        return
    c = 0.36 * r                                                     # clubs: three leaves and a stem
    for ox, oy in ((cx, cy - 0.55 * r), (cx - 0.52 * r, cy + 0.12 * r), (cx + 0.52 * r, cy + 0.12 * r)):
        d.ellipse([ox - c, oy - c, ox + c, oy + c], fill=col)
    d.polygon([(cx, cy - 0.1 * r), (cx - 0.42 * r, cy + r * 1.0), (cx + 0.42 * r, cy + r * 1.0)], fill=col)

def card_face_image(face):
    im, d = _img(240, 340, (0.95, 0.94, 0.90))
    d.rounded_rectangle([6, 6, 233, 333], 18, outline=(180, 176, 168), width=3)
    if face == '*':
        d.text((120, 170), 'JOKER', fill=(40, 40, 40), font=_font(48), anchor='mm'); return _arr(im)
    rank, s = face[:-1], face[-1]
    col = (176, 30, 34) if s in 'HD' else (30, 30, 32)
    d.text((22, 14), rank, fill=col, font=_font(64))
    suit(d, s, 46, 106, 18, col)
    suit(d, s, 132, 200, 62, col)
    return _arr(im)

def card_back_image(col):
    c = tuple(int(v * 255) for v in col)
    im, d = _img(240, 340, (0.95, 0.94, 0.90))
    d.rounded_rectangle([14, 14, 225, 325], 12, fill=c)
    lt = tuple(min(255, int(v * 1.35) + 20) for v in c)
    for k in range(-340, 480, 22):                                   # a lattice
        d.line([(k, 14), (k + 340, 354)], fill=lt, width=3); d.line([(k + 340, 14), (k, 354)], fill=lt, width=3)
    d.rounded_rectangle([14, 14, 225, 325], 12, outline=(245, 242, 232), width=6)
    d.ellipse([80, 130, 160, 210], fill=c, outline=(245, 242, 232), width=6)
    return _arr(im)

def label_image(col):
    im, d = _img(200, 80, col)
    d.rectangle([12, 14, 120, 22], fill=(70, 66, 60)); d.rectangle([12, 34, 170, 40], fill=(110, 104, 96))
    d.rectangle([12, 50, 150, 56], fill=(110, 104, 96))
    return _arr(im)

def keycard_image(col, band):
    im, d = _img(340, 214, col)
    d.rectangle([0, 0, 340, 54], fill=tuple(int(v * 255) for v in band))
    d.rectangle([22, 84, 112, 184], fill=(150, 150, 150)); d.rectangle([132, 92, 312, 104], fill=(60, 60, 60))
    d.rectangle([132, 120, 282, 130], fill=(100, 100, 100)); d.rectangle([132, 146, 252, 156], fill=(100, 100, 100))
    d.rounded_rectangle([250, 18, 300, 40], 4, fill=(212, 178, 90))    # chip
    return _arr(im)

# ---------------------------------------------------------------- the items
def key_mesh(look):
    col = STEEL if look == 'steel' else BRASS
    met = 1.0
    bow = ring(-15, 0, 4.2, 11.5, 0, 2.2, col, metal=met, spec=1.4)
    teeth = [(-4.5, 3), (30, 3), (33, 1.5), (33, -0.5), (31, -0.5), (31, -5), (28.5, -5), (27, -3), (25, -3), (23.5, -5.5),
             (21, -5.5), (19.5, -3), (17.5, -3), (16, -6), (13, -6), (13, -3), (-4.5, -3)]
    blade = slab(teeth, 0, 2.0, col, metal=met, spec=1.4)
    neck = slab([(-5, -4.5), (-1, -4.5), (-1, 4.5), (-5, 4.5)], 0, 2.4, col, metal=met, spec=1.4)
    groove = slab([(1, 0.2), (29, 0.2), (29, 1.0), (1, 1.0)], 2.0, 2.15, tuple(c * 0.45 for c in col), metal=0.6, spec=0.6)
    out = [bow, blade, neck, groove]
    if look == 'tag':                                                 # a paper tag on a string through the bow
        tag = [(-40, -6), (-24, -6), (-21, -1), (-21, 1), (-24, 6), (-40, 6)]
        im, d = _img(160, 120, (0.90, 0.84, 0.66))
        d.ellipse([128, 50, 142, 64], fill=(60, 52, 40)); d.rectangle([16, 40, 106, 52], fill=(70, 60, 50)); d.rectangle([16, 66, 86, 74], fill=(110, 96, 80))
        out.append(slab(tag, 0.4, 0.7, (1, 1, 1), image=_arr(im), spec=0.2))
        out.append(slab([(-22.5, -0.35), (-14.6, -0.35), (-14.6, 0.35), (-22.5, 0.35)], 0.7, 1.4, (0.75, 0.70, 0.60), spec=0.2))
    return out, 'key'

def keycard_mesh(look):
    col, band = ((0.92, 0.92, 0.90), (0.20, 0.40, 0.70)) if look == 'white' else ((0.25, 0.42, 0.70), (0.90, 0.75, 0.20))
    im = keycard_image(col, band)
    return [slab(rounded(0, 0, 54, 34, 3), 0, 0.9, (1, 1, 1), image=im, spec=0.9)], 'flat'

def note_mesh(look):
    img = paper_image(old=(look == 'old'))
    out = curl(sheet(0, 0, 60, 80, 0.25, (1, 1, 1), image=img, spec=0.15), 3.0, axis=0)
    if look == 'clip':
        c = STEEL
        out += [slab([(14, 72), (16, 72), (16, 86), (14, 86)], 0.4, 1.0, c, metal=1.0, spec=1.2),
                slab([(24, 72), (26, 72), (26, 86), (24, 86)], 0.4, 1.0, c, metal=1.0, spec=1.2),
                slab([(14, 84), (26, 84), (26, 86), (14, 86)], 0.4, 1.0, c, metal=1.0, spec=1.2),
                slab([(17.5, 75), (22.5, 75), (22.5, 77), (17.5, 77)], 0.4, 1.0, c, metal=1.0, spec=1.2),
                slab([(17.5, 75), (19.5, 75), (19.5, 82), (17.5, 82)], 0.4, 1.0, c, metal=1.0, spec=1.2),
                slab([(20.5, 75), (22.5, 75), (22.5, 82), (20.5, 82)], 0.4, 1.0, c, metal=1.0, spec=1.2)]
    return out, 'paper'

HOLO = {'grey': (0.30, 0.31, 0.32), 'olive': (0.33, 0.36, 0.24), 'orange': (0.78, 0.45, 0.16)}
def holotape_mesh(look):
    body = HOLO[look]
    out = [slab(rounded(0, 0, 44, 30, 2.5), 0, 8, body, spec=0.7)]
    out.append(slab(rounded(4, 12, 40, 27, 1), 8, 8.25, (1, 1, 1), image=label_image((0.90, 0.86, 0.72)), spec=0.2))
    out.append(slab(rounded(10, 2.5, 34, 10, 1.5), 8, 8.2, tuple(c * 0.45 for c in body), spec=0.5))
    for cx in (16, 28):
        out.append(ring(cx, 6.2, 0.0001, 2.2, 8.2, 8.5, (0.08, 0.08, 0.08), spec=0.3))
        out.append(ring(cx, 6.2, 1.0, 1.5, 8.5, 8.8, (0.75, 0.75, 0.72), metal=0.8, spec=1.0))
    out.append(slab([(0, 29.6), (44, 29.6), (44, 30), (0, 30)], 0, 8, tuple(c * 0.75 for c in body), spec=0.4))
    return out, 'box'

def card_mesh(look, face=''):
    if look == 'face': im = card_face_image(face or 'AS')
    else: im = card_back_image((0.66, 0.12, 0.12) if look == 'red' else (0.16, 0.26, 0.58))
    out = [slab(rounded(0, 0, 56, 80, 4), 0, 0.4, (1, 1, 1), image=im, spec=0.5)]
    return out, 'paper'

# ---------------------------------------------------------------- pose, measure
def _rot(axis, deg):
    a = np.asarray(axis, float); a /= np.linalg.norm(a); t = math.radians(deg)
    c, s = math.cos(t), math.sin(t); x, y, z = a
    return np.array([[c + x*x*(1-c), x*y*(1-c) - z*s, x*z*(1-c) + y*s], [y*x*(1-c) + z*s, c + y*y*(1-c), y*z*(1-c) - x*s],
                     [z*x*(1-c) - y*s, z*y*(1-c) + x*s, c + z*z*(1-c)]])

POSES = {   # turned so its thickness shows a little; the key lies diagonally, tip to the top right
    'key': _rot((1, 0, 0), -24) @ _rot((0, 1, 0), -38),
    'flat': _rot((1, 0, 0), 26) @ _rot((0, 0, 1), 10) @ _rot((0, 1, 0), -8),
    'paper': _rot((1, 0, 0), 24) @ _rot((0, 0, 1), 8) @ _rot((0, 1, 0), 6),
    'box': _rot((1, 0, 0), 22) @ _rot((0, 0, 1), -14) @ _rot((0, 1, 0), -6),
}

def shapes(k):
    parts = k.split(':')
    what, look = parts[1], parts[2]
    face = parts[3] if len(parts) > 3 else ''
    if what == 'key': shp, pose = key_mesh(look)
    elif what == 'keycard': shp, pose = keycard_mesh(look)
    elif what == 'note': shp, pose = note_mesh(look)
    elif what == 'holotape': shp, pose = holotape_mesh(look)
    else: shp, pose = card_mesh(look, face)
    R = POSES[pose]
    out = []
    for s in shp:
        t = dict(s); t['v'] = s['v'] @ R.T
        t['n'] = None if s['n'] is None else s['n'] @ R.T
        out.append(t)
    return out

def measure(k):
    """like batch.measure: (shapes, h, u, sx, sy)"""
    shp = shapes(k)
    h, u = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    P = np.vstack([s['v'] for s in shp])
    X, Y = P @ h, P @ u
    return shp, h, u, X.max() - X.min(), Y.max() - Y.min()

def all_keys():
    out = []
    for k, looks in LOOKS.items():
        for l in looks:
            out.append('generic:%s:%s' % (k, l) + (':QH' if (k, l) == ('card', 'face') else ''))
    return out
