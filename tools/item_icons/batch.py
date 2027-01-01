"""S.A.C.K. item icons, step 2: a full-colour picture for every item model of Fallout: New Vegas + its DLC, and the index
S.A.C.K. reads (Config\\FORESKIN\\Addons\\SACK\\items.ini: [Icon] EditorID=<picture id>,<cells across>,<cells down>).
Pictures: textures\\FORESKIN\\Addons\\SACK\\Items\\<id>.dds, DXT5, 168 px a cell and a half-size mip
(84 px, one S.A.C.K. cell at 1440p; the INSPECT window shows up to 165 px a cell there).
One picture per model (+ view): 3761 items share 971 models. Armour: its ground model (the user's pick, 2026-12-05).
Cells: sizes.py - the model's size seen from the icon's view through a curve fitted to the anchor items of sizes.ini
(1..7 across, 1..4 down; anchors / [Size] lines exact; body armour at least 2x2). Ammo: one cartridge (cartridge.py), 1x1.
  python3 tools/item_icons/batch.py --index          sizes of every model (fast, no pictures) -> items.ini
  python3 tools/item_icons/batch.py --part 0/2 [--seconds 38] [--preview]   pictures, skipping those already made
                                                     (run again until it says "all done"; two parts at once use both cores)
  New sizes (sizes.ini / sizes.py changed): --index, then touch _work/style2_since - every picture older is made again.
  --alpha: make again the pictures of models with alpha-tested shapes that are older than _work/alpha_since (touch it)"""
import os, sys, time, zlib, argparse, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count, sample, sizes as sizes_mod, cartridge
import batch as wbatch, render, render3d                # tools/weapon_icons (detail-icons version)
import generic                                         # keys, notes, holotapes, cards with no model
from nif import Nif
from PIL import Image

ROOT = os.path.join(HERE, '..', '..', 'sack')
OUT = os.path.join(ROOT, 'textures', 'FORESKIN', 'Addons', 'SACK', 'Items')
INDEX = os.path.join(ROOT, 'config', 'FORESKIN', 'Addons', 'SACK', 'items.ini')
PX = 168                                    # pixels a cell: the INSPECT window's size at 1440p (110 units = 165 px)
GRID = PX / 84.0                            # margins, shadow, crevice and grain sizes are in pixels of an 84 px cell
SS = 3                                      # samples a pixel, across and down
QUALITIES = (84, 168, 336)                  # what S.P.E.R.M. lets the player choose

def set_quality(px):
    """pixels a cell of every picture made from now on, in this process"""
    global PX, GRID, SS
    PX, GRID = px, px / 84.0
    SS = 2 if px > 168 else 3               # (336: 3 x 3 samples of a 7 x 4 picture would take gigabytes)
KINDS = ('ARMO', 'AMMO', 'ALCH', 'MISC', 'BOOK', 'KEYM', 'NOTE', 'IMOD', 'CHIP', 'CCRD', 'CMNY', 'WEAP')

SIZES = sizes_mod.load(sizes_mod.default_paths(HERE))   # fit_sizes() fits its curve to the measured anchors

def fit_sizes(measured):
    """measured: {editor id: (sx, sy)}; returns (a, p, anchor points)"""
    return SIZES.fit(measured)

def cells(sx, sy, r):
    return SIZES.cells(sx, sy, r)

# which model field a picture is made from, the first one there is. ARMO: male ground, female ground, male worn,
# female worn (companion outfits have only a worn one). WEAP: the model, then MOD4 (the world model - unarmed weapons
# like Brass Knuckles have only that); never MOD2 (the shell casing) or MOD3 (the scope)
MODEL_FIELDS = {'ARMO': ('MOD2', 'MOD4', 'MODL', 'MOD3'), 'WEAP': ('MODL', 'MOD4')}

BORROW = {}            # EditorID -> a ground model borrowed from an item of the same name (borrow_models)

def borrow_models(items):
    """armour with only a worn model (an NPC's own copy, like Ulysses' Mask with his head in it) takes the ground
    model of an armour of the same name that has one, in the same folder - from the same plugin if there is one"""
    BORROW.clear()
    ground = {}
    for r in items:
        if r['type'] == 'ARMO' and r.get('name') and (r['models'].get('MOD2') or r['models'].get('MOD4')):
            ground.setdefault(r['name'].strip().lower(), []).append(r)
    for r in items:
        if r['type'] != 'ARMO' or not r.get('name') or not r.get('edid'): continue
        m = r['models']
        if m.get('MOD2') or m.get('MOD4') or not (m.get('MODL') or m.get('MOD3')): continue
        folder = lambda p: p.replace('/', '\\').lower().rsplit('\\', 1)[0]
        worn = folder(m.get('MODL') or m.get('MOD3'))       # only from the same folder: another "Fedora" is
        g = [x for x in ground.get(r['name'].strip().lower(), [])     # not always the same hat
             if folder(x['models'].get('MOD2') or x['models'].get('MOD4')) == worn]
        if not g: continue
        g = sorted(g, key=lambda x: (x['plugin'] != r['plugin'], x['edid'].lower()))[0]
        BORROW[r['edid'].lower()] = g['models'].get('MOD2') or g['models'].get('MOD4')

def model_field(r):
    """where the picture's model comes from: 'INI' (sizes.ini [Model]), 'NAME' (borrowed, borrow_models) or a field"""
    e = (r.get('edid') or '').lower()
    if e in SIZES.model: return 'INI'
    if e in BORROW: return 'NAME'
    m = r['models']
    return next((f for f in MODEL_FIELDS.get(r['type'], ('MODL',)) if m.get(f)), None)

def model_of(r):
    f = model_field(r)
    if f == 'INI': return SIZES.model[r['edid'].lower()]
    if f == 'NAME': return BORROW[r['edid'].lower()]
    return r['models'][f] if f else None

def picture_key(r):
    """what the picture is made from: 'cartridge:<calibre>:<variant>:<pose>:<sig>' for ammo of a known calibre; a
    weapon 'wl:' + its model (muzzle / blade to the left; 'wr:' when sizes.ini [Flip] turns it the other way); else the
    model's path ('meshes\\...', lower case) or None"""
    if r['type'] == 'AMMO':
        c = cartridge.calibre(r)
        if c: return cartridge.key(*c)
    m = model_of(r)
    if m and m.strip().lower() == 'none': return None   # sizes.ini [Model] EditorID=none: no picture
    if not m:                                          # no model at all: a made-up key / note / holotape / card
        k = generic.key(r, SIZES.generic)
        if k: r['generic'] = True
        return k
    k = ('meshes\\' + m).lower().replace('/', '\\')
    if r['type'] == 'WEAP': return ('wr:' if SIZES.flipped(r) else 'wl:') + k
    if r['type'] == 'ARMO' and model_field(r) in ('MODL', 'MOD3'): return 'wo:' + k     # only a worn model
    return k

# the names GetEditorID gives in game to forms the engine makes itself (seen in FORESKIN.log, 2026-12-12)
ENGINE_NAMES = {0x0A: 'BobbyPin'}

def hard_ids(r):
    """more index keys for an item the engine makes itself (falloutnv.esm form index < 0x800: Lockpick = the Bobby Pin,
    Caps001): GetEditorID does not give their plugin EditorID in game (Lockpick -> 'BobbyPin'). 'Fid0000000A' for
    Fill.gek / ShortName.gek's lookup by form id, and the engine's own name (ENGINE_NAMES) for B.A.N.K.'s lookup"""
    k = r.get('fid')
    if not (k and k[0].lower() == 'falloutnv.esm' and k[1] < 0x800): return []
    return ['Fid%08X' % k[1]] + ([ENGINE_NAMES[k[1]]] if k[1] in ENGINE_NAMES else [])

def model_key(k):
    """the model's path in a picture key ('wl:' / 'wr:' / 'wo:' taken off), None for a cartridge"""
    if k.startswith(('cartridge:', 'generic:')): return None
    return k[3:] if k[:3] in ('wl:', 'wr:', 'wo:') else k

def picture_id(k):
    return '%08x' % zlib.crc32(k.encode())

def measure_key(read, k):
    """measure() of a picture key: read(model key) -> bytes"""
    if k.startswith('cartridge:'):
        _, cal, var, pose = k.split(':')[:4]
        return cartridge.measure(cal, '' if var == '-' else var, pose)
    if k.startswith('generic:'): return generic.measure(k)
    if k[:3] in ('wl:', 'wr:'):
        n = Nif(read(k[3:]))
        return measure_shapes(shapes_of(n), face='left' if k[:3] == 'wl:' else 'right', front=projectile_node(n))
    if k[:3] == 'wo:':                                 # a worn outfit (T-pose): from the front, the body's skin left out
        shp = shapes_of(Nif(read(k[3:])))
        shp = [s for s in shp if 'characters\\' not in s['tex'].lower() and 'characters/' not in s['tex'].lower()] or shp
        return measure_shapes(shp, how='front')
    return measure(Nif(read(k)))

def jobs(data):
    """{picture id: (picture key, [items])} - one picture per mesh (or per cartridge)"""
    items = count.items(data, wbatch.PLUGINS)
    borrow_models([r for r in items.values() if r['name'] and r['edid']])
    out = {}
    for r in items.values():
        if r['type'] not in KINDS or not r['name'] or not r['edid']: continue
        key = picture_key(r)
        if not key: continue
        out.setdefault(picture_id(key), (key, []))[1].append(r)
    return out

def shapes_of(nif):
    alls = nif.shapes3d(lambda n, t: render.default_skip(n, t))
    every = [s for s in alls if '\\gore\\' not in s['tex'].lower() and not s['path'].lower().rsplit('/', 1)[-1].startswith('meat')]
    every = every or alls                    # a body part / gore item is all gore: keep it
    if not every: every = nif.shapes3d()     # everything was a skipped node name (a cleaver named like a marker)
    return [s for s in every if render.keep_shape(s['path'], len(s['tris']))] or every

def measure(nif):
    return measure_shapes(shapes_of(nif))

def projectile_node(nif):
    """where a gun's ProjectileNode is (model space), or None - the muzzle"""
    import numpy as np, nif as nifmod
    found = []
    def rec(i, M, depth):
        if depth > 40 or nif.types[i] not in nifmod.NODES: return
        name, flags, m, extra = nif.avobj(i); Wm = M @ m
        if name.lower().startswith('projectilenode'): found.append(Wm[:3, 3].copy())
        for c in extra:
            if c >= 0 and not found: rec(c, Wm, depth + 1)
    try: rec(getattr(nif, 'root', 0), np.eye(4), 0)
    except Exception: return None
    return found[0] if found else None

def muzzle(P3, front=None):
    """the weapon's front (muzzle, blade, hammer head) as a unit vector along its longest level axis: the side its
    ProjectileNode is on (guns, launchers - 167 of the 168 game guns with one along X have it at +X, the launchers
    lying along Y at -Y); without one, + along that axis - the game's own convention (melee and thrown weapons lie
    along +Y, blade / head first; the hand-at-the-origin guess got the throwing spears wrong)"""
    import numpy as np
    ext = P3.max(0) - P3.min(0)
    big = 0 if ext[0] >= ext[1] else 1
    v = np.zeros(3); v[big] = 1
    if front is not None and abs(front[big]) > 0.1 * ext[big] and front[big] < 0: v[big] = -1
    return v

def measure_shapes(shapes, face=None, front=None, how='item'):
    """face 'left' / 'right': a weapon, its front turned to that side of the picture (the camera goes round the
    weapon - its other side shows, nothing is mirrored)"""
    import numpy as np
    P3 = np.vstack([s['v'] for s in shapes])
    h, u = sample.view(P3, how)
    if face:
        right = muzzle(P3, front) @ h > 0
        if right == (face == 'left'):                  # the camera goes half round the picture's up axis: right
            h = -h                                     # becomes left, up stays up (turning round the world Z put
                                                       # the item view's guns upside down - grips and scopes on top)
    X, Y = P3 @ h, P3 @ u
    return shapes, h, u, X.max() - X.min(), Y.max() - Y.min()

_alpha = {}
def tex_alpha(textures, path):
    """the alpha channel of a texture (0..1) or None"""
    import io, numpy as np
    key = path.lower().replace('/', '\\')
    if not key.startswith('textures\\'): key = 'textures\\' + key
    if key not in _alpha:
        a = None
        if key in textures.files:
            try:
                im = Image.open(io.BytesIO(textures.files[key].read(key)))
                if 'A' in im.getbands(): a = np.asarray(im.getchannel('A'), np.float32) / 255.0
            except Exception: a = None
        _alpha[key] = a
    return _alpha[key]

def cut_alpha(shapes, sid, uvbuf, textures):
    """alpha-tested shapes (NiAlphaProperty): drop the pixels the game would not draw (texture alpha < 0.5)"""
    import numpy as np
    for k, s in enumerate(shapes):
        if not s.get('alpha') or s.get('blend') or not s['tex']: continue
        a = tex_alpha(textures, s['tex'])
        if a is None: continue
        m = sid == k
        if not m.any(): continue
        th, tw = a.shape; uv = uvbuf[m]
        tx = (np.mod(uv[:, 0], 1) * tw).astype(int).clip(0, tw - 1)
        ty = (np.mod(uv[:, 1], 1) * th).astype(int).clip(0, th - 1)
        keep = a[ty, tx] >= 0.5
        idx = np.nonzero(m)
        sid[idx[0][~keep], idx[1][~keep]] = -1

def uses_alpha(nif):
    return any(s.get('alpha') for s in shapes_of(nif))

def rasterise_fast(shapes, h, u, box_w, box_h, canvas, ss=3):
    """render3d.rasterise (same inputs and outputs, right-aligned), but the triangles are drawn in batches with numpy,
    by the size of their bounding box (up to 64 samples across), only bigger ones one by one. Same result, 2-5 x faster."""
    import numpy as np
    c = np.cross(h, u)
    allv = np.vstack([s['v'] for s in shapes])
    X, Y = allv @ h, allv @ u
    lo = np.array([X.min(), Y.min()]); size = np.array([X.max(), Y.max()]) - lo
    sc = min(box_w / size[0], box_h / size[1])
    W, H = canvas
    ox = (W - size[0] * sc); oy = (H - size[1] * sc) / 2
    Ws, Hs = W * ss, H * ss
    zbuf = np.full(Hs * Ws, -np.inf, np.float32)
    nbuf = np.zeros((Hs * Ws, 3), np.float32)
    uvbuf = np.zeros((Hs * Ws, 2), np.float32)
    sid = np.full(Hs * Ws, -1, np.int32)
    PX, PY, PZ, NV, UV, TR, TS = [], [], [], [], [], [], []
    base = 0
    for k, s in enumerate(shapes):
        v, t = s['v'], s['tris']
        px = ((v @ h - lo[0]) * sc + ox) * ss
        py = ((lo[1] + size[1] - v @ u) * sc + oy) * ss
        n = s['n']
        if n is None:
            n = np.zeros_like(v)
            fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
            for j in range(3): np.add.at(n, t[:, j], fn)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        uv = s['uv'] if s['uv'] is not None else np.zeros((len(v), 2))
        e1x, e1y = px[t[:, 1]] - px[t[:, 0]], py[t[:, 1]] - py[t[:, 0]]
        e2x, e2y = px[t[:, 2]] - px[t[:, 0]], py[t[:, 2]] - py[t[:, 0]]
        s['px_area'] = float(np.abs(e1x * e2y - e2x * e1y).sum() / 2)
        u1, u2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
        s['uv_area'] = float(np.abs(u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]).sum() / 2)
        PX.append(px); PY.append(py); PZ.append(v @ c); NV.append(np.stack([n @ h, n @ u, n @ c], 1)); UV.append(uv)
        TR.append(t.astype(np.int64) + base); TS.append(np.full(len(t), k, np.int32)); base += len(v)
    PX, PY, PZ = np.concatenate(PX), np.concatenate(PY), np.concatenate(PZ).astype(np.float32)
    NV, UV, TR, TS = np.concatenate(NV), np.concatenate(UV), np.concatenate(TR), np.concatenate(TS)
    xs, ys = PX[TR], PY[TR]
    x0 = np.maximum(np.floor(xs.min(1)), 0).astype(np.int64); x1 = np.minimum(np.ceil(xs.max(1)), Ws - 1).astype(np.int64)
    y0 = np.maximum(np.floor(ys.min(1)), 0).astype(np.int64); y1 = np.minimum(np.ceil(ys.max(1)), Hs - 1).astype(np.int64)
    area = (xs[:, 1] - xs[:, 0]) * (ys[:, 2] - ys[:, 0]) - (xs[:, 2] - xs[:, 0]) * (ys[:, 1] - ys[:, 0])
    ok = (x1 >= x0) & (y1 >= y0) & (np.abs(area) >= 1e-9)
    span = np.maximum(x1 - x0, y1 - y0) + 1
    def merge(pix, z, tri, w0, w1, w2):
        if not len(pix): return
        o = np.lexsort((z, pix))                       # by pixel, then z: the last of each pixel is the nearest
        pix, z, tri, w0, w1, w2 = pix[o], z[o], tri[o], w0[o], w1[o], w2[o]
        last = np.ones(len(pix), bool); last[:-1] = pix[1:] != pix[:-1]
        pix, z, tri, w0, w1, w2 = pix[last], z[last], tri[last], w0[last], w1[last], w2[last]
        win = z > zbuf[pix]
        pix, z, tri, w0, w1, w2 = pix[win], z[win], tri[win], w0[win], w1[win], w2[win]
        a_, b_, d_ = TR[tri, 0], TR[tri, 1], TR[tri, 2]
        zbuf[pix] = z
        nbuf[pix] = w0[:, None] * NV[a_] + w1[:, None] * NV[b_] + w2[:, None] * NV[d_]
        uvbuf[pix] = w0[:, None] * UV[a_] + w1[:, None] * UV[b_] + w2[:, None] * UV[d_]
        sid[pix] = TS[tri]
    for S in (2, 4, 8, 16, 32, 64):
        sel = np.nonzero(ok & (span <= S) & (span > S // 2 if S > 2 else True))[0]
        step = max(100, 300000 // (S * S))
        for chunk in range(0, len(sel), step):
            T = sel[chunk:chunk + step]
            dx, dy = np.meshgrid(np.arange(S), np.arange(S)); dx, dy = dx.ravel(), dy.ravel()
            gxi = x0[T, None] + dx[None, :]; gyi = y0[T, None] + dy[None, :]
            gx, gy = gxi + 0.5, gyi + 0.5
            txs, tys = xs[T], ys[T]
            ar = area[T][:, None]
            w0 = ((txs[:, 1, None] - gx) * (tys[:, 2, None] - gy) - (txs[:, 2, None] - gx) * (tys[:, 1, None] - gy)) / ar
            w1 = ((txs[:, 2, None] - gx) * (tys[:, 0, None] - gy) - (txs[:, 0, None] - gx) * (tys[:, 2, None] - gy)) / ar
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & (gxi <= x1[T, None]) & (gyi <= y1[T, None])
            if not m.any(): continue
            r_, c_ = np.nonzero(m)
            tri = T[r_]
            ww0, ww1, ww2 = w0[r_, c_], w1[r_, c_], w2[r_, c_]
            z = (ww0 * PZ[TR[tri, 0]] + ww1 * PZ[TR[tri, 1]] + ww2 * PZ[TR[tri, 2]]).astype(np.float32)
            merge(gyi[r_, c_] * Ws + gxi[r_, c_], z, tri, ww0, ww1, ww2)
    for t in np.nonzero(ok & (span > 64))[0]:          # the big ones, one by one
        gx, gy = np.meshgrid(np.arange(x0[t], x1[t] + 1) + 0.5, np.arange(y0[t], y1[t] + 1) + 0.5)
        tx, ty = xs[t], ys[t]
        w0 = ((tx[1] - gx) * (ty[2] - gy) - (tx[2] - gx) * (ty[1] - gy)) / area[t]
        w1 = ((tx[2] - gx) * (ty[0] - gy) - (tx[0] - gx) * (ty[2] - gy)) / area[t]
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any(): continue
        z = (w0 * PZ[TR[t, 0]] + w1 * PZ[TR[t, 1]] + w2 * PZ[TR[t, 2]])[m].astype(np.float32)
        pix = ((gy[m] - 0.5).astype(np.int64)) * Ws + (gx[m] - 0.5).astype(np.int64)
        merge(pix, z, np.full(len(pix), t), w0[m], w1[m], w2[m])
    return sid.reshape(Hs, Ws), nbuf.reshape(Hs, Ws, 3), uvbuf.reshape(Hs, Ws, 2), ss, zbuf.reshape(Hs, Ws)

# S.P.E.R.M. (Static Prop & Equipment Render Module - the user's name for these pictures). STYLE 2 (S.A.C.K. 0.15):
# darker and more solid than the weapon icons' 'color' shading - less ambient, no albedo boost, crevices darkened from
# the depth buffer (cheap ambient occlusion), lower exposure, and a soft drop shadow under the item. STYLE 1 = the old
# look (render3d.shade 'color').
STYLE = 2

def _box(a, r):
    import numpy as np
    if r < 1: return a
    k = 2 * r + 1
    p = np.pad(a, r, mode='edge')
    c = np.pad(np.cumsum(np.cumsum(p, 0), 1), ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

def _vnoise(u, v, fu, cell, seed, oct=3):
    """value noise on a lathe's (around 0..1, height mm): periodic around, smooth; 0..1"""
    import numpy as np
    rng = np.random.default_rng(seed)
    out = np.zeros_like(u); amp = 1.0; tot = 0.0
    for o in range(oct):
        nu, sz = fu * 2 ** o, cell / 2 ** o
        tab = rng.random((nu, 512)).astype(np.float32)
        x = u * nu; y = v / sz + 256
        x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
        fx = x - x0; fy = y - y0; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        a = tab[x0 % nu, y0 % 512]; b = tab[(x0 + 1) % nu, y0 % 512]
        c = tab[x0 % nu, (y0 + 1) % 512]; d = tab[(x0 + 1) % nu, (y0 + 1) % 512]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy); tot += amp; amp *= 0.5
    return out / tot

def _studio(n, card=0.0):
    """the made-up photo studio a metal reflects (view space: x right, y up, z to the camera): a big soft box above,
    a strip light on the left, a dark floor, grey walls"""
    import numpy as np
    r = 2 * n[..., 2:3] * n - np.array([0, 0, 1.0], np.float32)
    rx, ry = r[..., 0], r[..., 1]
    ss = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    env = 0.48 + 0.10 * ry
    env = env + 1.10 * ss(0.30, 0.55, ry) * (1 - 0.35 * ss(0.85, 1.0, ry))     # soft box
    env = env + 0.75 * ss(-0.55, -0.70, rx) * (1 - ss(-0.88, -0.97, rx)) * (ry > -0.3)   # strip on the left
    env = env * (1 - 0.50 * ss(-0.10, -0.50, ry))                              # floor
    if card:                                           # a white bounce card low on the left: lights a case head
        env = env + card * ss(-0.15, -0.55, rx) * ss(-0.15, -0.55, ry)   # turned down-left to the camera
    return env

STUDIO_CARD = 0.8      # cartridges only (their head, turned to the camera, would mirror the dark floor)
EXPO_MAX = 1.25        # cartridges only: a hull turned from the light is not blown out

METAL_TONE = (0.46, 0.84)        # cartridge metal: reflection strength, colour saturation (1 = as the colour is)

def shade_sperm(shapes, sid, nbuf, uvbuf, ss, zbuf, textures):
    import numpy as np
    cart = any(s.get('path') == 'cartridge' for s in shapes)
    cov = sid >= 0
    n = nbuf / np.maximum(np.linalg.norm(nbuf, axis=2, keepdims=True), 1e-9)
    n[n[..., 2] < 0] *= -1
    diff = np.clip(n @ render3d.LIGHT, 0, 1); fill = np.clip(n @ render3d.FILL, 0, 1)
    spec = np.clip(n @ render3d.HALF, 0, 1) ** 24
    rim = (1 - np.clip(n[..., 2], 0, 1)) ** 3
    light = 0.16 + 0.84 * diff ** 1.15 + 0.10 * fill
    H, W = sid.shape
    albedo = np.full((H, W, 3), 0.6, np.float32)
    sp = np.ones((H, W), np.float32)
    metal = np.zeros((H, W), np.float32)
    for k, s in enumerate(shapes):
        m = sid == k
        if not m.any(): continue
        if s.get('color') is not None:                 # a made mesh (cartridge.py): a flat colour, its own shine
            albedo[m] = s['color']; sp[m] = s.get('spec', 1.0); metal[m] = s.get('metal', 0.0)
            look = s.get('look') or {}
            uu, vv = uvbuf[m][:, 0], uvbuf[m][:, 1]
            if look.get('wear'):                       # tarnish and spots
                w = look['wear']; nz = _vnoise(uu, vv, 18, 1.4, look.get('seed', 0))
                spot = np.clip((nz - 0.58) / 0.12, 0, 1) * w
                dull = 1 - 0.35 * w * _vnoise(uu, vv, 4, 8.0, look.get('seed', 0) + 1, 2)
                a = albedo[m] * dull[:, None]
                albedo[m] = a * (1 - spot[:, None]) + np.array([0.26, 0.20, 0.11], np.float32) * spot[:, None]
                metal[m] = metal[m] * (1 - 0.9 * spot) * (1 - 0.3 * w); sp[m] = sp[m] * (1 - 0.8 * spot)
            if look.get('ribs'):                       # ribbed hull
                albedo[m] = albedo[m] * (0.88 + 0.12 * np.cos(2 * np.pi * uu * look['ribs']))[:, None]
            if look.get('folds'):                      # star crimp: dark fold lines
                f = np.clip(np.cos(2 * np.pi * uu * look['folds']), 0, 1) ** 6
                albedo[m] = albedo[m] * (1 - 0.55 * f)[:, None]
            if s.get('image') is not None:             # a picture on it (generic.py: paper, card faces, labels)
                im = s['image']; ih, iw = im.shape[:2]
                tx = (np.clip(uu, 0, 1) * (iw - 1)).astype(int); ty = (np.clip(vv, 0, 1) * (ih - 1)).astype(int)
                albedo[m] = im[ty, tx] * np.asarray(s['color'], np.float32)
            continue
        if not s['tex']: continue
        img = textures.get_for(s)
        if img is None: continue
        th, tw = img.shape[:2]
        uv = uvbuf[m]
        tx = (np.mod(uv[:, 0], 1) * tw).astype(int).clip(0, tw - 1)
        ty = (np.mod(uv[:, 1], 1) * th).astype(int).clip(0, th - 1)
        albedo[m] = img[ty, tx]
    # ambient occlusion from depth: darker where the surface lies deeper than what is around it
    ao = np.ones((H, W), np.float32)
    if cov.any():
        z = np.where(cov, zbuf, np.nan).astype(np.float32)
        zr = float(np.nanmax(z) - np.nanmin(z)) or 1.0
        zf = np.where(cov, z, np.nanmin(z))
        near = round(4 * ss * GRID)
        wgt = _box(cov.astype(np.float32), near)
        avg = _box(np.where(cov, zf, 0), near) / np.maximum(wgt, 1e-6)
        occl = np.clip((avg - zf) / (0.06 * zr), 0, 1)
        ao = 1 - 0.5 * occl
    col = albedo * (light * ao)[..., None] + (0.22 * spec * sp + 0.05 * rim)[..., None]
    expo = 1.0
    if cov.any():                                      # exposure from the plain shading only (metal has its own)
        lum = (col @ np.array([0.30, 0.59, 0.11], np.float32))[cov]
        hi = max(float(np.percentile(lum, 95)), 0.05)
        expo = 0.80 / hi if hi > 0.80 or hi < 0.5 else 1.0
        if EXPO_MAX and cart:
            expo = min(expo, EXPO_MAX)                 # a made mesh (cartridge): a hull turned from the light stays dark
    if metal.any():                                    # metal: mostly the studio it reflects, tinted by its colour
        env = _studio(n, STUDIO_CARD if cart else 0.0) * (0.55 + 0.45 * diff)
        g, sat = METAL_TONE
        grey = (albedo @ np.array([0.30, 0.59, 0.11], np.float32))[..., None]
        tint = grey + (albedo - grey) * sat
        refl = tint * (env * ao)[..., None] * g + (0.30 * g / 0.46 * spec ** 2 * sp)[..., None]
        if cart:
            # A narrow strip reflection and a dim return on the shadow edge. Break up
            # the polish at tile scale so the grain survives supersampling and DXT5.
            across = (n[..., 1] - n[..., 0]) * 0.7071
            strip = np.exp(-((across - 0.55) / 0.125) ** 2)
            edge = np.exp(-((across + 0.86) / 0.07) ** 2)
            refl += ((0.20 * strip + 0.12 * edge) * ao * sp)[..., None]
            y, x = np.nonzero(cov)
            grain = _vnoise(x.astype(np.float32) / W, y.astype(np.float32) / (ss * GRID),
                            max(2, int(W / (3 * ss * GRID))), 3, 19) - 0.5
            refl[cov] *= (1.0 + 0.80 * grain[:, None])
        col = col * expo * (1 - 0.85 * metal[..., None]) + refl * (0.85 * metal[..., None]); expo = 1.0
    if cov.any():
        col = 0.04 + 0.96 * np.clip(col * expo, 0, 1)
    col = np.clip(col, 0, 1) * cov[..., None]
    def down(a):
        return a.reshape(H // ss, ss, W // ss, ss, *a.shape[2:]).mean((1, 3))
    alpha = down(cov.astype(np.float32))
    rgb = down(col) / np.maximum(alpha[..., None], 1e-6)
    if metal.any():                                    # a touch of dither against banding in DXT5
        rgb = rgb + (np.random.default_rng(7).random(rgb.shape, np.float32) - 0.5) / 255
    out = np.dstack([np.clip(rgb, 0, 1), alpha]) * 255
    return Image.fromarray(out.round().astype(np.uint8), 'RGBA')

def drop_shadow(img, dx=2, dy=3, blur=3, strength=0.55):
    from PIL import ImageFilter
    dx, dy, blur = round(dx * GRID), round(dy * GRID), blur * GRID
    a = img.split()[3].filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * strength))
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    sh.paste(Image.new('RGBA', img.size, (0, 0, 0, 255)), (dx, dy), a)
    sh.alpha_composite(img)
    return sh

def see_through(img, sid, uvbuf, ss, shapes, draw, textures):
    """alpha-blended shapes (a plastic bag, glass): the picture without them shows through each of their pixels as
    much as the texture's alpha lets it (S.P.E.R.M. 1.3 - they were cut at alpha 0.5 like alpha-tested ones, which
    left holes in the Blood Draw Kit's bag). Same framing: the blended shapes stay in, with no triangles"""
    import numpy as np
    back, _, _, _ = draw([dict(s, tris=np.zeros((0, 3), np.int64)) if s.get('blend') else s for s in shapes])
    t = np.zeros(sid.shape, np.float32)                # how much of what is behind shows, per sample
    for k, s in enumerate(shapes):
        if not s.get('blend'): continue
        m = sid == k
        if not m.any(): continue
        a = tex_alpha(textures, s['tex']) if s['tex'] else None
        if a is None: continue
        th, tw = a.shape; uv = uvbuf[m]
        tx = (np.mod(uv[:, 0], 1) * tw).astype(int).clip(0, tw - 1)
        ty = (np.mod(uv[:, 1], 1) * th).astype(int).clip(0, th - 1)
        t[m] = 1 - a[ty, tx]
    H, W = sid.shape
    t = t.reshape(H // ss, ss, W // ss, ss).mean((1, 3))[..., None]
    f = np.asarray(img, np.float32) / 255; b = np.asarray(back, np.float32) / 255
    fa, ba = f[..., 3:], b[..., 3:]
    # with something behind it (a poster in its frame, a skull in a helmet) the surface is as see-through as the game
    # draws it; with nothing behind it (a bulb, a glass, the Blood Draw Kit's bag on the dark grid) it is solid where its
    # alpha is 0.25 or more and gone below - see-through there it was a dark ghost of itself, and cut at 0.5 it had holes
    t = np.where(ba > 0.5, t, np.where(t <= 0.75, 0.0, 1.0))
    pm = f[..., :3] * fa * (1 - t) + b[..., :3] * ba * t       # premultiplied: the bag over what is behind it
    al = fa * (1 - t) + ba * t
    out = np.dstack([pm / np.maximum(al, 1e-6), al])
    return Image.fromarray((out.clip(0, 1) * 255).round().astype(np.uint8), 'RGBA')

def picture(shapes, h, u, sx, sy, cw, ch, textures, style=None):
    import math
    style = STYLE if style is None else style
    W, H = cw * PX, ch * PX
    pad = round((6 if style >= 2 else 5) * GRID)
    sc = min((W - 2 * pad) / sx, (H - 2 * pad) / sy)
    sc *= shapes[0].get('icon_fill', 1.0)
    tw, th = max(4, int(math.ceil(sx * sc))), max(4, int(math.ceil(sy * sc)))
    def draw(shp):
        sid, nbuf, uvbuf, ss, zbuf = rasterise_fast(shp, h, u, tw, th, canvas=(tw, th), ss=SS)
        cut_alpha(shp, sid, uvbuf, textures)
        if style >= 2: return shade_sperm(shp, sid, nbuf, uvbuf, ss, zbuf, textures), sid, uvbuf, ss
        return render3d.shade(shp, sid, nbuf, uvbuf, ss, 'color', textures), sid, uvbuf, ss
    img, sid, uvbuf, ss = draw(shapes)
    if any(s.get('blend') for s in shapes):
        img = see_through(img, sid, uvbuf, ss, shapes, draw, textures)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.paste(img, ((W - tw) // 2, (H - th) // 2), img)
    return drop_shadow(out) if style >= 2 else out

def save_dds(img, path):
    """DXT5 with its half sizes down to 84 px a cell, which the grid shows (without them the game skips pixels when it
    makes the picture smaller). Each is a multiple of 4 wide and high, as DXT wants"""
    import io, struct
    def level(im):
        f = io.BytesIO(); im.save(f, format='DDS', pixel_format='DXT5'); return f.getvalue()
    big = level(img)
    d, more = bytearray(big[:128]), []
    for i in range(1, (PX // 84).bit_length()):
        more.append(level(img.resize((img.width >> i, img.height >> i), Image.BOX))[128:])
    if more:
        struct.pack_into('<I', d, 8, struct.unpack_from('<I', d, 8)[0] | 0x20000)         # DDSD_MIPMAPCOUNT
        struct.pack_into('<I', d, 28, 1 + len(more))
        struct.pack_into('<I', d, 108, struct.unpack_from('<I', d, 108)[0] | 0x400008)    # DDSCAPS_COMPLEX | MIPMAP
    with open(path, 'wb') as f: f.write(bytes(d) + big[128:] + b''.join(more))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--index', action='store_true'); ap.add_argument('--part', default='0/1')
    ap.add_argument('--seconds', type=float, default=38); ap.add_argument('--preview', action='store_true')
    ap.add_argument('--alpha', action='store_true', help='make again the pictures of models with alpha-tested shapes')
    a = ap.parse_args()
    t0 = time.time()
    data = wbatch.find_data()
    _, files = wbatch.load(data)
    J = jobs(data)
    if a.index:
        lines, sizes, bad, meas = [], {}, [], {}
        read = lambda k: files[k].read(k)
        for pid, (key, rs) in sorted(J.items()):
            try:
                if model_key(key) and model_key(key) not in files: raise KeyError('not in the BSAs')
                meas[pid] = measure_key(read, key)[3:]
            except Exception as ex:
                bad.append((key, repr(ex)[:100]))
        fa, fp, pts = fit_sizes({r['edid']: meas[p] for p, (k, rs) in J.items() if p in meas for r in rs})
        print('cells = %.4f x size ^ %.3f, from %s' % (fa, fp, ', '.join('%s %.1f -> %d' % x for x in pts)))
        for pid, (key, rs) in sorted(J.items()):
            if pid not in meas: continue
            sx, sy = meas[pid]
            for r in rs:
                cw, ch = cells(sx, sy, r)
                lines.append((r['edid'], pid, cw, ch, r.get('cat', 0)))
                for e in hard_ids(r): lines.append((e, pid, cw, ch, r.get('cat', 0)))
                sizes.setdefault(pid, set()).add((cw, ch))
        # the picture's file: <id> for the model's first size, <id>_<w>x<h> for another (as the picture pass names them)
        first = {p: sorted(s)[0] for p, s in sizes.items()}
        lines = [(e, '%s,%d,%d,%d' % (p if (w, h) == first[p] else '%s_%dx%d' % (p, w, h), w, h, c)) for e, p, w, h, c in lines]
        os.makedirs(os.path.dirname(INDEX), exist_ok=True)
        with open(INDEX, 'w', newline='\r\n') as f:
            f.write('; S.A.C.K. item pictures and sizes, made by tools/item_icons/batch.py from the game\'s own models.\n')
            f.write('; EditorID=<picture in textures\\FORESKIN\\Addons\\SACK\\Items>,<cells across>,<cells down>,<colour category, itemcat.py>\n[Icon]\n')
            for e, v in sorted(lines, key=lambda x: x[0].lower()): f.write('%s=%s\n' % (e, v))
        json.dump({p: sorted(s) for p, s in sizes.items()}, open(os.path.join(HERE, '_work', 'sizes.json'), 'w'))
        print('index: %d items, %d pictures, %d models failed' % (len(lines), len(sizes), len(bad)))
        for b in bad[:15]: print('  FAIL', b)
        sys.exit(0)
    sizes = {p: [tuple(x) for x in s] for p, s in json.load(open(os.path.join(HERE, '_work', 'sizes.json'))).items()}
    k, n = map(int, a.part.split('/'))
    todo = [p for i, p in enumerate(sorted(sizes)) if i % n == k]
    textures = render3d.Textures(files)
    done = made = 0
    style_since = os.path.getmtime(os.path.join(HERE, '_work', 'style2_since')) if os.path.isfile(os.path.join(HERE, '_work', 'style2_since')) else 0
    alpha_since = os.path.getmtime(os.path.join(HERE, '_work', 'alpha_since')) if os.path.isfile(os.path.join(HERE, '_work', 'alpha_since')) else 0
    for pid in todo:
        for cw, ch in sizes[pid]:
            name = pid if (cw, ch) == sizes[pid][0] else '%s_%dx%d' % (pid, cw, ch)
            path = os.path.join(OUT, name + '.dds')
            if os.path.isfile(path) and os.path.getmtime(path) < style_since:
                pass                                   # older than _work/style2_since: made again in STYLE 2
            elif os.path.isfile(path):
                # --alpha: made again when its model has alpha-tested shapes and it is older than _work/alpha_since
                if not a.alpha or os.path.getmtime(path) > alpha_since: done += 1; continue
                key = J[pid][0]
                if not model_key(key) or not uses_alpha(Nif(files[model_key(key)].read(model_key(key)))): done += 1; continue
            if time.time() - t0 > a.seconds: break
            key = J[pid][0]
            shapes, h, u, sx, sy = measure_key(lambda k: files[k].read(k), key)
            img = picture(shapes, h, u, sx, sy, cw, ch, textures)
            os.makedirs(OUT, exist_ok=True)
            save_dds(img, path)
            if a.preview: img.save(os.path.join(HERE, '_work', 'png', name + '.png'))
            made += 1
    total = sum(len(s) for p, s in sizes.items() if p in set(todo))
    print('part %s: %d made now, %d of %d there%s (%.0f s)' % (a.part, made, done + made, total,
          ' - all done' if done + made >= total else '', time.time() - t0))
