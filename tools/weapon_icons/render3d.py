"""Detail weapon icons: a small software rasteriser (z-buffer) over the same view as the silhouettes.
Modes: 'shade' (lighting only, grey), 'tex' (game diffuse texture as grey + lighting), 'color' (texture in colour)."""
import io
import numpy as np
from PIL import Image
import render
from nif import SHAPES

LIGHT = np.array([-0.45, 0.65, 0.62]); LIGHT /= np.linalg.norm(LIGHT)      # upper left, in front (view space)
FILL = np.array([0.6, -0.2, 0.75]); FILL /= np.linalg.norm(FILL)
HALF = LIGHT + np.array([0, 0, 1.0]); HALF /= np.linalg.norm(HALF)

class Textures:
    def __init__(self, files):
        self.files, self.cache, self.mips = files, {}, {}
    def get_for(self, shape):
        """the texture at a size close to how big the shape is on screen (a mip level, like the GPU would use)"""
        img = self.get(shape['tex'])
        if img is None: return None
        th, tw = img.shape[:2]
        f = np.sqrt(max(shape.get('uv_area', 0), 1e-9) * tw * th / max(shape.get('px_area', 1), 1.0))
        lvl = int(np.floor(np.log2(f))) if f > 1 else 0
        key = (shape['tex'].lower(), lvl)
        if key not in self.mips:
            if lvl == 0: self.mips[key] = img
            else:
                pil = Image.fromarray((img * 255).astype(np.uint8))
                pil = pil.resize((max(1, tw >> lvl), max(1, th >> lvl)), Image.BOX)
                self.mips[key] = np.asarray(pil, np.float32) / 255.0
        return self.mips[key]
    def get(self, path):
        key = path.lower().replace('/', '\\')
        if not key.startswith('textures\\'): key = 'textures\\' + key
        if key not in self.cache:
            img = None
            if key in self.files:
                try: img = np.asarray(Image.open(io.BytesIO(self.files[key].read(key))).convert('RGB'), np.float32) / 255.0
                except Exception: img = None
            self.cache[key] = img
        return self.cache[key]

def basis(anim, ov, melee_set, launcher_axes, P3=None, side='right'):
    """image right h, image up u (3D unit vectors) - the same view as the silhouette icons"""
    E = np.eye(3)
    if (anim in melee_set and 'axes' not in ov) or ov.get('melee'):
        ext = P3.max(0) - P3.min(0)
        a, b = [i for i in range(3) if i != int(np.argmin(ext))]
        P = P3[:, [a, b]]
        tip = P[np.argmax((P ** 2).sum(1))]
        ang = np.radians(158.0) - np.arctan2(tip[1], tip[0])
        c, s = np.cos(ang), np.sin(ang)
        h, u = c * E[a] - s * E[b], s * E[a] + c * E[b]
        flip_x = False
    else:
        i, j = ov.get('axes', launcher_axes.get(anim, [0, 1]))
        h, u = E[i].copy(), E[j].copy()
        flip_x = True
    if ov.get('flip_x'): flip_x = not flip_x
    if flip_x: h = -h
    if ov.get('flip_y'): u = -u
    if side == 'left': h = -h          # the other side of the weapon, muzzle to the right
    return h, u

def rasterise(shapes, h, u, box_w, box_h, canvas=(252, 96), ss=3, align='right'):
    c = np.cross(h, u)
    allv = np.vstack([s['v'] for s in shapes])
    X, Y = allv @ h, allv @ u
    lo = np.array([X.min(), Y.min()]); size = np.array([X.max(), Y.max()]) - lo
    sc = min(box_w / size[0], box_h / size[1])
    W, H = canvas
    ox = (W - size[0] * sc) if align == 'right' else 0.0; oy = (H - size[1] * sc) / 2   # Right icons right aligned, Left icons left
    Ws, Hs = W * ss, H * ss
    zbuf = np.full((Hs, Ws), -np.inf, np.float32)
    nbuf = np.zeros((Hs, Ws, 3), np.float32)
    uvbuf = np.zeros((Hs, Ws, 2), np.float32)
    sid = np.full((Hs, Ws), -1, np.int32)
    for k, s in enumerate(shapes):
        v, t = s['v'], s['tris']
        px = ((v @ h - lo[0]) * sc + ox) * ss
        py = ((lo[1] + size[1] - v @ u) * sc + oy) * ss
        pz = v @ c
        n = s['n']
        if n is None:
            n = np.zeros_like(v)
            fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
            for j in range(3): np.add.at(n, t[:, j], fn)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        nv = np.stack([n @ h, n @ u, n @ c], 1)
        uv = np.nan_to_num(s['uv'], nan=0.0, posinf=0.0, neginf=0.0) if s['uv'] is not None else np.zeros((len(v), 2))
        e1x, e1y = px[t[:, 1]] - px[t[:, 0]], py[t[:, 1]] - py[t[:, 0]]
        e2x, e2y = px[t[:, 2]] - px[t[:, 0]], py[t[:, 2]] - py[t[:, 0]]
        s['px_area'] = float(np.abs(e1x * e2y - e2x * e1y).sum() / 2)
        u1, u2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
        s['uv_area'] = float(np.abs(u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]).sum() / 2)
        for a, b, d in t:
            xs = np.array([px[a], px[b], px[d]]); ys = np.array([py[a], py[b], py[d]])
            x0, x1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), Ws - 1)
            y0, y1 = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), Hs - 1)
            if x1 < x0 or y1 < y0: continue
            area = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
            if abs(area) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w0 = ((xs[1] - gx) * (ys[2] - gy) - (xs[2] - gx) * (ys[1] - gy)) / area
            w1 = ((xs[2] - gx) * (ys[0] - gy) - (xs[0] - gx) * (ys[2] - gy)) / area
            w2 = 1 - w0 - w1
            inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not inside.any(): continue
            z = w0 * pz[a] + w1 * pz[b] + w2 * pz[d]
            zb = zbuf[y0:y1 + 1, x0:x1 + 1]
            m = inside & (z > zb)
            if not m.any(): continue
            zb[m] = z[m]
            nn = w0[..., None] * nv[a] + w1[..., None] * nv[b] + w2[..., None] * nv[d]
            nbuf[y0:y1 + 1, x0:x1 + 1][m] = nn[m]
            uu = w0[..., None] * uv[a] + w1[..., None] * uv[b] + w2[..., None] * uv[d]
            uvbuf[y0:y1 + 1, x0:x1 + 1][m] = uu[m]
            sid[y0:y1 + 1, x0:x1 + 1][m] = k
    return sid, nbuf, uvbuf, ss, zbuf

def shade(shapes, sid, nbuf, uvbuf, ss, mode, textures):
    cov = sid >= 0
    n = nbuf / np.maximum(np.linalg.norm(nbuf, axis=2, keepdims=True), 1e-9)
    n[n[..., 2] < 0] *= -1                                     # two-sided
    diff = np.clip(n @ LIGHT, 0, 1); fill = np.clip(n @ FILL, 0, 1)
    spec = np.clip(n @ HALF, 0, 1) ** 24
    rim = (1 - np.clip(n[..., 2], 0, 1)) ** 3
    light = 0.30 + 0.70 * diff + 0.18 * fill
    H, W = sid.shape
    albedo = np.full((H, W, 3), 0.72, np.float32)
    if mode in ('tex', 'color'):
        for k, s in enumerate(shapes):
            m = sid == k
            if not m.any() or not s['tex']: continue
            img = textures.get_for(s)
            if img is None: continue
            th, tw = img.shape[:2]
            uv = uvbuf[m]
            tx = (np.mod(uv[:, 0], 1) * tw).astype(int).clip(0, tw - 1)
            ty = (np.mod(uv[:, 1], 1) * th).astype(int).clip(0, th - 1)
            albedo[m] = img[ty, tx]
        if mode == 'tex':
            g = albedo @ np.array([0.30, 0.59, 0.11], np.float32)
            g = np.clip((g - 0.5) * 1.25 + 0.55, 0, 1)        # a little more contrast, a little lighter
            albedo = np.repeat(g[..., None], 3, 2)
        else:
            albedo = np.clip(albedo * 1.15, 0, 1)
    col = albedo * light[..., None] + (0.35 * spec + 0.15 * rim)[..., None]
    if mode in ('tex', 'color') and cov.any():
        # auto exposure: dark guns must still read on a dark screen - bright part of the gun to ~0.9, lift the blacks
        lum = (col @ np.array([0.30, 0.59, 0.11], np.float32))[cov]
        hi = max(float(np.percentile(lum, 95)), 0.05)
        col = col * (0.9 / hi)
        col = 0.16 + 0.84 * np.clip(col, 0, 1)
    col = np.clip(col, 0, 1) * cov[..., None]
    # downsample (premultiplied)
    def down(a):
        return a.reshape(H // ss, ss, W // ss, ss, *a.shape[2:]).mean((1, 3))
    alpha = down(cov.astype(np.float32))
    rgb = down(col) / np.maximum(alpha[..., None], 1e-6)
    out = np.dstack([np.clip(rgb, 0, 1), alpha]) * 255
    return Image.fromarray(out.round().astype(np.uint8), 'RGBA')

def make_detail(nif, anim, ov, mode, textures, melee_set, launcher_axes, small_set, seed=0, side='right'):
    keep = lambda name, typ: not render.default_skip(name, typ)
    shapes = [s for s in nif.shapes3d(lambda name, typ: render.default_skip(name, typ)) if render.keep_shape(s['path'], len(s['tris']))]
    P3 = np.vstack([s['v'] for s in shapes])
    h, u = basis(anim, ov, melee_set, launcher_axes, P3, side)
    bw = 170 if anim in small_set else 252
    sid, nbuf, uvbuf, ss, zbuf = rasterise(shapes, h, u, bw, 96, align='left' if side == 'left' else 'right')
    if mode.startswith('bw'):
        return bw_style(shapes, sid, nbuf, uvbuf, ss, zbuf, mode, textures, seed)
    return shade(shapes, sid, nbuf, uvbuf, ss, mode, textures)


# ---------------------------------------------------------------- black and white, rough
def _blur(a, r):
    """cheap box blur (r pixels), edges clamped"""
    if r < 1: return a
    k = 2 * r + 1
    p = np.pad(a, r, mode='edge')
    c = np.cumsum(np.cumsum(p, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)

def _noise(shape, rng, scale):
    """smooth value noise 0..1 with blobs about scale pixels big"""
    n = rng.random(shape).astype(np.float32)
    for _ in range(2): n = _blur(n, max(1, int(scale)))
    n -= n.min(); n /= max(n.max(), 1e-6)
    return n

def bw_style(shapes, sid, nbuf, uvbuf, ss, zbuf, mode, textures, seed):
    rng = np.random.default_rng(seed)
    cov = sid >= 0
    H, W = sid.shape
    n = nbuf / np.maximum(np.linalg.norm(nbuf, axis=2, keepdims=True), 1e-9)
    n[n[..., 2] < 0] *= -1
    diff = np.clip(n @ LIGHT, 0, 1); fill = np.clip(n @ FILL, 0, 1)
    spec = np.clip(n @ HALF, 0, 1) ** 24
    lum = np.full((H, W), 0.7, np.float32)
    for k, sh in enumerate(shapes):
        m = sid == k
        if not m.any() or not sh['tex']: continue
        img = textures.get_for(sh)
        if img is None: continue
        th, tw = img.shape[:2]; uv = uvbuf[m]
        tx = (np.mod(uv[:, 0], 1) * tw).astype(int).clip(0, tw - 1)
        ty = (np.mod(uv[:, 1], 1) * th).astype(int).clip(0, th - 1)
        lum[m] = img[ty, tx] @ np.array([0.30, 0.59, 0.11], np.float32)
    g = lum * (0.25 + 0.75 * diff + 0.15 * fill) + 0.35 * spec
    if cov.any():                                           # exposure: the bright part of the gun to ~0.95
        g = g / max(float(np.percentile(g[cov], 96)), 0.05) * 0.95
    g = np.clip(g, 0, 1)
    # hard contrast: an S curve around the gun's own middle grey
    mid = float(np.median(g[cov])) if cov.any() else 0.5
    g = 1 / (1 + np.exp(-(g - mid) * 4.5))
    g = (g - g[cov].min()) / max(g[cov].max() - g[cov].min(), 1e-6) if cov.any() else g
    if mode == 'bw_ink':
        z = np.where(cov, zbuf, np.nan)
        zr = np.nanmax(z) - np.nanmin(z) if cov.any() else 1
        z = np.nan_to_num(z, nan=np.nanmin(z) - zr)
        dz = np.maximum(np.abs(np.diff(z, axis=0, prepend=z[:1])), np.abs(np.diff(z, axis=1, prepend=z[:, :1])))
        dn = 1 - np.minimum((n * np.roll(n, 1, 0)).sum(2), (n * np.roll(n, 1, 1)).sum(2))
        edge = ((dz > zr * 0.04) | (dn > 0.5)) & cov
        edge |= cov & ~(np.roll(cov, 1, 0) & np.roll(cov, -1, 0) & np.roll(cov, 1, 1) & np.roll(cov, -1, 1))
        edge = _blur(edge.astype(np.float32), 1) > 0.15
        g = np.where(edge, g * 0.12, g)
    if mode == 'bw_rough':
        grime = _noise((H, W), rng, 9 * ss / 3)               # uneven tone, dirt
        g = g * (0.7 + 0.3 * grime)
        # scratches: short thin bright lines
        from PIL import ImageDraw
        sc = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sc)
        ys, xs = np.nonzero(cov)
        for _ in range(int(len(xs) / (ss * ss) / 90)):
            i = rng.integers(len(xs)); a = rng.uniform(0, np.pi); L = rng.uniform(3, 10) * ss
            x0, y0 = xs[i], ys[i]
            d.line([(x0, y0), (x0 + np.cos(a) * L, y0 + np.sin(a) * L)], fill=int(rng.uniform(120, 255)), width=1)
        g = np.maximum(g, np.asarray(sc, np.float32) / 255 * 0.9 * cov)
    g = g * cov
    def down(a): return a.reshape(H // ss, ss, W // ss, ss).mean((1, 3))
    alpha = down(cov.astype(np.float32))
    gl = down(g) / np.maximum(alpha, 1e-6)
    h, w = alpha.shape
    gl = gl + rng.normal(0, 0.035 if mode != 'bw_rough' else 0.05, (h, w))           # film grain
    if mode == 'bw_rough':                                     # chipped edges: eat into the outline here and there
        chip = _noise((h, w), rng, 2)
        edge = (alpha > 0) & (alpha < 0.999) | (_blur((alpha > 0.5).astype(np.float32), 1) < 0.99) & (alpha > 0)
        alpha = np.where(edge & (chip > 0.62), alpha * 0.25, alpha)
    if mode == 'bw_stencil':
        gl = np.round(np.clip(gl, 0, 1) * 3) / 3
    gl = np.clip(gl, 0, 1)
    out = np.dstack([gl, gl, gl, alpha]) * 255
    return Image.fromarray(out.round().astype(np.uint8), 'RGBA')
