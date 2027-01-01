"""O.V.U.M. 0.14 OVERALL character column pictures (Bald 2026-12-18: the left column as one full-bleed character view,
EFT-like look). All drawn here, own art (no Tarkov or other outside pictures).
  python3 tools/ovum/make_tex.py [--preview out.png]

ovum/textures/FORESKIN/Addons/OVUM/
  backdrop.dds     256 x 512  the blurred, dark, desaturated "room" behind the player + vignette (A8R8G8B8)
  grad_b.dds        16 x 128  black, see-through at the top, solid at the bottom (under the name / XP)
  grad_tr.dds      128 x 64   black, see-through on the left and at the bottom (behind the top-right numbers)
  emb_level.dds    128 x 128  the level emblem: a worn metal shield with two chevrons and a star
  karma_0..4.dds   128 x 128  karma emblems, worn metal medallions: 0 very evil, 1 evil, 2 neutral, 3 good, 4 very good
  badge_exp.dds     64 x 32   the small filled metal plate under the word EXP
Uncompressed A8R8G8B8, one level (HUD pictures are never minified much)."""
import os, sys, math, struct, argparse
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'ovum', 'textures', 'FORESKIN', 'Addons', 'OVUM')
RNG = np.random.default_rng(20261218)

# palette (Bald's spec): text #D1D3CF, secondary #939A98, metal #A5B0AE, background #101518
METAL = np.array([165, 176, 174], np.float32) / 255.0
BACK = np.array([16, 21, 24], np.float32) / 255.0


# ---------------------------------------------------------------- helpers
def write_dds(path, rgba):
    """rgba: float array H x W x 4 in 0..1 -> A8R8G8B8 .dds (BGRA bytes)."""
    H, W = rgba.shape[:2]
    a = np.clip(np.round(rgba * 255.0), 0, 255).astype(np.uint8)
    bgra = a[:, :, [2, 1, 0, 3]].tobytes()
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000, H, W, W * 4, 0, 1)
    pf = struct.pack('<IIIIIIII', 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + bgra)


def box1(a, r, axis):
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    p = np.pad(a, pad, mode='reflect')
    c = np.cumsum(p, axis=axis, dtype=np.float64)
    hi = [slice(None)] * a.ndim
    lo = [slice(None)] * a.ndim
    n = a.shape[axis]
    hi[axis] = slice(2 * r + 1, 2 * r + 1 + n)
    lo[axis] = slice(0, n)
    return ((c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)).astype(np.float32)


def blur(a, sigma):
    """~gaussian: three box passes per axis."""
    r = max(0, int(round(math.sqrt(12 * sigma * sigma / 3 + 1) / 2)))
    for _ in range(3):
        a = box1(a, r, 0)
        a = box1(a, r, 1)
    return a


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mask(size, draw_fn):
    im = Image.new('L', (size, size), 0)
    draw_fn(ImageDraw.Draw(im), size)
    return np.asarray(im, np.float32) / 255.0


def down(a, size):
    """supersampled float plane (or H x W x C) -> size x size, box filter."""
    f = a.shape[0] // size
    if a.ndim == 2:
        return a.reshape(size, f, size, f).mean(axis=(1, 3))
    return a.reshape(size, f, size, f, a.shape[2]).mean(axis=(1, 3))


def star(cx, cy, ro, ri, n=5, rot=-90.0):
    pts = []
    for k in range(2 * n):
        r = ro if k % 2 == 0 else ri
        t = math.radians(rot + k * 180.0 / n)
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


# ---------------------------------------------------------------- worn metal
def metal(outer, field, glyph, size, seed, wear=0.5):
    """Masks at the supersampled size -> RGBA 'worn metal' picture (size x size).
    outer: the whole shape, field: the sunk inner plate, glyph: the raised sign on it."""
    S = outer.shape[0]
    rng = np.random.default_rng(seed)
    # height: rim up, field down, glyph up again
    h = 0.55 * outer + (-0.30) * field + 0.55 * glyph
    hb = blur(h, S / 140.0)
    gy, gx = np.gradient(hb)
    k = S / 6.0
    lit = np.clip(0.5 + (-gx * 0.55 - gy * 0.85) * k, 0.0, 1.0)  # light from the top left
    yy = np.linspace(0, 1, S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
    # brushed metal: fine horizontal streaks + slow mottling
    streak = blur(rng.standard_normal((S, S)).astype(np.float32), 1.0)
    streak = box1(box1(streak, S // 40, 1), S // 60, 1)
    streak = streak / (np.abs(streak).max() + 1e-6)
    mott = blur(rng.standard_normal((S, S)).astype(np.float32), S / 18.0)
    mott = mott / (np.abs(mott).max() + 1e-6)
    base = 0.50 - 0.20 * yy                      # top lighter
    base = base + 0.08 * outer * (1 - field)     # the rim a bit brighter
    base = base - 0.17 * field * (1 - glyph)     # the sunk plate darker
    base = base + 0.10 * glyph
    v = base + (lit - 0.5) * 0.62 + streak * 0.05 + mott * 0.08
    # grime: dark in the corners and recesses (where the height drops next to a raised part), dirty patches
    cav = np.clip(blur(h, S / 40.0) - h, 0, 1)
    v = v - cav * 0.55
    grime = blur(rng.standard_normal((S, S)).astype(np.float32), S / 10.0)
    grime = (grime - grime.min()) / (grime.max() - grime.min() + 1e-6)
    v = v * (0.72 + 0.28 * smoothstep(0.25, 0.75, grime))
    # scratches: thin random strokes, lighter on the rim/glyph, darker on the field
    sc = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(sc)
    for _ in range(int(26 * wear) + 6):
        x0, y0 = rng.uniform(0, S, 2)
        ang = rng.uniform(-0.9, 0.9) + (0 if rng.random() < 0.6 else math.pi / 2)
        L = rng.uniform(S * 0.05, S * 0.28)
        x1, y1 = x0 + L * math.cos(ang), y0 + L * math.sin(ang)
        d.line([(x0, y0), (x1, y1)], fill=int(rng.uniform(90, 255)), width=max(1, S // 256))
    sc = blur(np.asarray(sc, np.float32) / 255.0, 0.6)
    v = v + sc * 0.18 * (0.4 + 0.6 * (outer * (1 - field) + glyph)) - sc * 0.10 * field * (1 - glyph)
    # wear: the edges eaten a little (alpha), pits on the face
    ns = blur(rng.standard_normal((S, S)).astype(np.float32), S / 90.0)
    ns = (ns - ns.min()) / (ns.max() - ns.min() + 1e-6)
    edge = blur(outer, S / 120.0)
    alpha = np.clip(smoothstep(0.35, 0.65, edge + (ns - 0.5) * 0.35 * wear), 0, 1) * outer.clip(0, 1)
    alpha = np.maximum(alpha, outer * smoothstep(0.75, 0.95, edge))
    pits = smoothstep(0.74, 0.90, ns) * 0.30 * wear
    v = v - pits
    # dark outline under the glyph (it stands out of the plate)
    sh = blur(np.roll(np.roll(glyph, S // 90, 0), S // 120, 1), S / 100.0) * field * (1 - glyph)
    v = v - sh * 0.35
    v = np.clip(v, 0.02, 1.0)
    rgb = v[:, :, None] * (METAL / METAL.max())[None, None, :]
    # a touch of contrast and a cool tint toward the palette's metal
    rgb = np.clip(rgb * 1.08, 0, 1)
    out = np.dstack([rgb, alpha])
    o = down(out, size)
    # straight (not premultiplied) colour: undo the alpha weighting of the box filter
    a = o[:, :, 3:4]
    o[:, :, :3] = np.where(a > 1e-3, down(out[:, :, :3] * out[:, :, 3:4], size) / np.maximum(a, 1e-3), o[:, :, :3])
    return np.clip(o, 0, 1)


# ---------------------------------------------------------------- pictures
def backdrop(W=256, H=512, DW=470, DH=664):
    """Designed in the column's own shape (470 x 664 panel units), stored 256 x 512 (stretched back in game)."""
    w, h = 2 * DW, 2 * DH
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    img = np.ones((h, w, 3), np.float32) * BACK

    def blob(cx, cy, sx, sy, col, k):
        g = np.exp(-(((u - cx) / sx) ** 2 + ((v - cy) / sy) ** 2) * 0.5)
        return g[:, :, None] * (np.array(col, np.float32) / 255.0 - BACK)[None, None, :] * k

    # the blurred room: blue-grey upper left, muted teal right, warm brown low left, cool light high right
    img += blob(0.18, 0.28, 0.26, 0.20, (66, 80, 94), 0.80)
    img += blob(0.86, 0.46, 0.22, 0.24, (44, 82, 84), 0.75)
    img += blob(0.24, 0.80, 0.26, 0.14, (92, 70, 50), 0.70)
    img += blob(0.74, 0.14, 0.20, 0.12, (70, 84, 96), 0.55)
    img += blob(0.62, 0.70, 0.22, 0.16, (70, 62, 52), 0.40)
    # two far, soft light shafts (a door, a lamp) - only a hint
    shaft = np.exp(-((u - 0.08) / 0.035) ** 2 * 0.5) * smoothstep(0.05, 0.35, v) * (1 - smoothstep(0.55, 0.85, v))
    img += shaft[:, :, None] * (np.array([96, 88, 72], np.float32) / 255.0 - BACK) * 0.35
    shaft = np.exp(-((u - 0.93) / 0.03) ** 2 * 0.5) * smoothstep(0.10, 0.30, v) * (1 - smoothstep(0.40, 0.70, v))
    img += shaft[:, :, None] * (np.array([70, 92, 98], np.float32) / 255.0 - BACK) * 0.30
    # blurred room shapes: a lit doorway right, a dark shelf left, a pipe, the wall / floor edge
    def rect(x0, y0, x1, y1, soft):
        a = smoothstep(x0 - soft, x0 + soft, u) * (1 - smoothstep(x1 - soft, x1 + soft, u))
        b = smoothstep(y0 - soft * 0.7, y0 + soft * 0.7, v) * (1 - smoothstep(y1 - soft * 0.7, y1 + soft * 0.7, v))
        return a * b
    door = rect(0.72, 0.22, 0.90, 0.64, 0.06)
    img += door[:, :, None] * (np.array([58, 88, 90], np.float32) / 255.0 - BACK) * 0.55
    shelf = rect(0.02, 0.30, 0.26, 0.58, 0.06)
    img *= (1 - 0.30 * shelf)[:, :, None]
    for yy0 in (0.36, 0.47):
        img += (rect(0.03, yy0, 0.25, yy0 + 0.008, 0.02))[:, :, None] * (np.array([80, 70, 56], np.float32) / 255.0) * 0.18
    pipe = rect(-0.1, 0.095, 0.62, 0.115, 0.02)
    img += pipe[:, :, None] * (np.array([70, 76, 80], np.float32) / 255.0) * 0.16
    floor = smoothstep(0.58, 0.66, v)
    img += floor[:, :, None] * (np.array([62, 56, 48], np.float32) / 255.0 - BACK) * 0.22
    # a soft lighter halo behind the upper body (the silhouette reads against it) and the floor under the feet
    img += blob(0.50, 0.40, 0.30, 0.26, (54, 62, 66), 0.55)
    img += blob(0.50, 0.875, 0.34, 0.030, (70, 66, 58), 0.55)
    contact = np.exp(-(((u - 0.5) / 0.10) ** 2 + ((v - 0.866) / 0.009) ** 2) * 0.5)
    img *= (1 - 0.45 * contact)[:, :, None]
    # slow mottling (a blurred, unknown place), then desaturate a little
    m = blur(RNG.standard_normal((h // 4, w // 4)).astype(np.float32), 10.0)
    m = np.kron(m / (np.abs(m).max() + 1e-6), np.ones((4, 4), np.float32))
    img *= (1 + 0.10 * m)[:, :, None]
    lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
    img = img * 0.75 + lum[:, :, None] * 0.25
    # vignette: corners and edges, more at the bottom (text there) and a little at the top
    r = np.sqrt(((u - 0.5) / 0.62) ** 2 + ((v - 0.47) / 0.66) ** 2)
    vig = 1 - 0.78 * smoothstep(0.38, 1.10, r)
    vig *= 1 - 0.55 * smoothstep(0.86, 1.0, v)
    vig *= 1 - 0.30 * (1 - smoothstep(0.0, 0.10, v))
    img *= vig[:, :, None]
    # film grain (restrained) + dither against banding
    img += RNG.standard_normal((h, w, 1)).astype(np.float32) * 0.006
    small = Image.fromarray(np.clip(img * 255, 0, 255).astype(np.uint8), 'RGB').resize((W, H), Image.LANCZOS)
    a = np.asarray(small, np.float32) / 255.0
    a = a + (RNG.random(a.shape, np.float32) - RNG.random(a.shape, np.float32)) / 255.0
    return np.dstack([np.clip(a, 0, 1), np.ones((H, W), np.float32)]), img


def grad_b(W=16, H=128):
    t = np.linspace(0, 1, H, dtype=np.float32)
    a = smoothstep(0.0, 1.0, t) ** 1.3
    out = np.zeros((H, W, 4), np.float32)
    out[:, :, 3] = a[:, None]
    return out


def grad_tr(W=128, H=64):
    x = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    a = smoothstep(0.0, 0.85, x) * (1 - smoothstep(0.45, 1.0, y))
    out = np.zeros((H, W, 4), np.float32)
    out[:, :, 3] = a
    return out


def emb_level(size=128, S=512):
    def shield(inset):
        def f(d, s):
            m = s * inset
            top, mid, bot = s * 0.10 + m, s * 0.62, s * 0.95 - m * 1.35
            l, r = s * 0.12 + m, s * 0.88 - m
            d.polygon([(l, top + s * 0.04), (s * 0.5, top - s * 0.04 + m * 0.2), (r, top + s * 0.04), (r, mid),
                       (s * 0.5, bot), (l, mid)], fill=255)
        return f
    outer = mask(S, shield(0.0))
    field = mask(S, shield(0.075))

    def glyph(d, s):
        w = s * 0.075
        for k, y in enumerate((0.52, 0.66)):
            y0 = s * y
            d.line([(s * 0.27, y0 + s * 0.08), (s * 0.5, y0 - s * 0.04), (s * 0.73, y0 + s * 0.08)], fill=255,
                   width=int(w), joint='curve')
        d.polygon(star(s * 0.5, s * 0.30, s * 0.115, s * 0.047), fill=255)
    g = mask(S, glyph) * field
    return metal(outer, field, g, size, 11, wear=0.7)


def medallion(glyph_fn, seed, wear=0.55, crack=False, S=512, size=128):
    def ring(r):
        return lambda d, s: d.ellipse([s * (0.5 - r), s * (0.5 - r), s * (0.5 + r), s * (0.5 + r)], fill=255)
    outer = mask(S, ring(0.45))
    field = mask(S, ring(0.37))
    g = mask(S, glyph_fn) * field
    if crack:
        rng = np.random.default_rng(seed + 5)
        c = Image.new('L', (S, S), 0)
        d = ImageDraw.Draw(c)
        x, y = S * 0.70, S * 0.08
        for _ in range(7):
            nx, ny = x - rng.uniform(0.02, 0.08) * S, y + rng.uniform(0.06, 0.11) * S
            d.line([(x, y), (nx, ny)], fill=255, width=S // 110)
            x, y = nx, ny
        cm = np.asarray(c, np.float32) / 255.0
        outer = outer * (1 - cm)
        field = field * (1 - cm)
        g = g * (1 - cm)
    return metal(outer, field, g, size, seed, wear=wear)


def karma_glyphs():
    def very_good(d, s):
        d.polygon(star(s * 0.5, s * 0.52, s * 0.20, s * 0.085), fill=255)
        for k in range(12):
            t = math.radians(k * 30)
            cx, cy = s * 0.5 + s * 0.29 * math.cos(t), s * 0.5 + s * 0.29 * math.sin(t)
            d.ellipse([cx - s * 0.022, cy - s * 0.022, cx + s * 0.022, cy + s * 0.022], fill=255)

    def good(d, s):
        d.polygon(star(s * 0.5, s * 0.52, s * 0.24, s * 0.10), fill=255)

    def neutral(d, s):
        w = int(s * 0.04)
        d.line([(s * 0.5, s * 0.24), (s * 0.5, s * 0.72)], fill=255, width=w)
        d.line([(s * 0.26, s * 0.34), (s * 0.74, s * 0.34)], fill=255, width=w)
        d.polygon([(s * 0.40, s * 0.74), (s * 0.60, s * 0.74), (s * 0.5, s * 0.70)], fill=255)
        d.rectangle([s * 0.38, s * 0.73, s * 0.62, s * 0.77], fill=255)
        for cx in (0.29, 0.71):
            d.line([(s * cx, s * 0.35), (s * (cx - 0.08), s * 0.52)], fill=255, width=int(s * 0.018))
            d.line([(s * cx, s * 0.35), (s * (cx + 0.08), s * 0.52)], fill=255, width=int(s * 0.018))
            d.chord([s * (cx - 0.11), s * 0.44, s * (cx + 0.11), s * 0.60], 0, 180, fill=255)
        d.ellipse([s * 0.47, s * 0.21, s * 0.53, s * 0.27], fill=255)

    def horns(d, s, low=0.0):
        for side in (-1, 1):
            pts = []
            for k in range(13):
                t = k / 12.0
                x = 0.5 + side * (0.10 + 0.17 * math.sin(t * 1.9))
                y = 0.62 - 0.38 * t + 0.10 * t * t + low
                pts.append((x, y))
            outer_pts = []
            for k, (x, y) in enumerate(pts):
                wdt = 0.06 * (1 - k / 12.0) + 0.006
                outer_pts.append((s * (x - side * wdt), s * y))
            inner_pts = [(s * (x + side * 0.02 * (1 - k / 12.0)), s * y) for k, (x, y) in enumerate(pts)]
            d.polygon(outer_pts + inner_pts[::-1], fill=255)

    def skull(d, s, dy=0.0):
        # cranium, cheeks, jaw; eyes and nose cut out (drawn 0)
        d.ellipse([s * 0.31, s * (0.25 + dy), s * 0.69, s * (0.60 + dy)], fill=255)
        d.rounded_rectangle([s * 0.37, s * (0.50 + dy), s * 0.63, s * (0.74 + dy)], radius=s * 0.04, fill=255)
        d.ellipse([s * 0.355, s * (0.43 + dy), s * 0.475, s * (0.54 + dy)], fill=0)
        d.ellipse([s * 0.525, s * (0.43 + dy), s * 0.645, s * (0.54 + dy)], fill=0)
        d.polygon([(s * 0.5, s * (0.55 + dy)), (s * 0.47, s * (0.62 + dy)), (s * 0.53, s * (0.62 + dy))], fill=0)
        for k in range(4):
            x = 0.405 + k * 0.063
            d.rectangle([s * x, s * (0.67 + dy), s * (x + 0.02), s * (0.745 + dy)], fill=0)

    def evil(d, s):
        skull(d, s, 0.02)

    def very_evil(d, s):
        horns(d, s, -0.06)
        skull(d, s, 0.05)
    return [very_evil, evil, neutral, good, very_good]


def badge_exp(W=64, H=32, SS=8):
    S_w, S_h = W * SS, H * SS
    im = Image.new('L', (S_w, S_h), 0)
    d = ImageDraw.Draw(im)
    c = 4 * SS
    d.polygon([(c, SS), (S_w - c, SS), (S_w - SS, c), (S_w - SS, S_h - c), (S_w - c, S_h - SS), (c, S_h - SS),
               (SS, S_h - c), (SS, c)], fill=255)
    m = np.asarray(im, np.float32) / 255.0
    yy = np.linspace(0, 1, S_h, dtype=np.float32)[:, None] * np.ones((1, S_w), np.float32)
    rng = np.random.default_rng(7)
    streak = box1(rng.standard_normal((S_h, S_w)).astype(np.float32), SS * 6, 1)
    streak /= np.abs(streak).max() + 1e-6
    v = 0.86 - 0.20 * yy + streak * 0.04
    e = blur(m, SS * 0.8)
    v = v - (1 - smoothstep(0.55, 0.95, e)) * 0.30 * m   # darker edge = a thin bevel
    v = v + (yy < 0.22) * 0.05 * m
    rgb = np.clip(v[:, :, None] * (METAL / METAL.max())[None, None, :], 0, 1)
    out = np.dstack([rgb, m])
    o = out.reshape(H, SS, W, SS, 4).mean(axis=(1, 3))
    a = o[:, :, 3:4]
    prem = (out[:, :, :3] * out[:, :, 3:4]).reshape(H, SS, W, SS, 3).mean(axis=(1, 3))
    o[:, :, :3] = np.where(a > 1e-3, prem / np.maximum(a, 1e-3), o[:, :, :3])
    return np.clip(o, 0, 1)


# ---------------------------------------------------------------- preview (layout check only, not shipped)
def preview(path, pics, big):
    from PIL import ImageFont
    F = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
    FB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
    if not os.path.exists(F):
        F = FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    K = 2  # preview pixels per panel unit
    W, H = 470 * K, 664 * K
    bg = Image.fromarray(np.clip(big * 255, 0, 255).astype(np.uint8), 'RGB').resize((W, H), Image.LANCZOS).convert('RGBA')

    def put(name, x, y, w, h, tint=(255, 255, 255, 255)):
        a = pics[name]
        im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), 'RGBA').resize((int(w * K), int(h * K)), Image.LANCZOS)
        if tint != (255, 255, 255, 255):
            arr = np.asarray(im, np.float32)
            arr *= np.array(tint, np.float32)[None, None, :] / 255.0
            im = Image.fromarray(arr.astype(np.uint8), 'RGBA')
        bg.alpha_composite(im, (int(x * K), int(y * K)))
    # a stand-in figure (grey capsule shapes), head at 5 %, feet at 86 %
    fig = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fig)
    top, feet = 0.05 * 664, 0.86 * 664
    hh = feet - top
    cx = 235

    def P(x, y):
        return (x * K, y * K)
    col = (58, 60, 58, 255)
    d.ellipse([*P(cx - 14, top), *P(cx + 14, top + 0.13 * hh)], fill=col)
    d.rounded_rectangle([*P(cx - 40, top + 0.15 * hh), *P(cx + 40, top + 0.52 * hh)], radius=16 * K, fill=col)
    d.rounded_rectangle([*P(cx - 34, top + 0.50 * hh), *P(cx - 4, feet)], radius=10 * K, fill=col)
    d.rounded_rectangle([*P(cx + 4, top + 0.50 * hh), *P(cx + 34, feet)], radius=10 * K, fill=col)
    d.rounded_rectangle([*P(cx - 58, top + 0.16 * hh), *P(cx - 40, top + 0.50 * hh)], radius=8 * K, fill=col)
    d.rounded_rectangle([*P(cx + 40, top + 0.16 * hh), *P(cx + 58, top + 0.50 * hh)], radius=8 * K, fill=col)
    bg.alpha_composite(fig)
    put('grad_b', 0, 664 - 124, 470, 124, (0, 0, 0, 200))
    put('grad_tr', 470 - 210, 0, 210, 102, (0, 0, 0, 175))
    dr = ImageDraw.Draw(bg)

    def text(x, y, s, size, colr, font=F, anchor='la', shadow=True):
        f = ImageFont.truetype(font, int(size * K))
        if shadow:
            dr.text(((x + 1.5) * K, (y + 1.5) * K), s, font=f, fill=(0, 0, 0, 170), anchor=anchor)
        dr.text((x * K, y * K), s, font=f, fill=colr, anchor=anchor)
    PRI, SEC = (209, 211, 207, 255), (147, 154, 152, 255)
    put('emb_level', 14, 13, 54, 54)
    text(76, 40, '11', 46, PRI, anchor='lm')
    labels = ['Q', 'D', 'K', 'L', 'C', 'KARMA']
    vals = ['5', '21', '263', '24', '15', '-1000']
    for i in range(6):
        cxl = 279 + (i % 2) * 86
        y = 14 + (i // 2) * 22
        text(cxl, y, labels[i], 13, SEC, shadow=False)
        text(cxl + 78, y, vals[i], 13, PRI, anchor='ra', shadow=False)
    put('karma_0', 22, 93, 64, 64)
    text(54, 162, 'VERY EVIL', 12, PRI, anchor='ma')
    text(54, 178, '-1000', 12, SEC, anchor='ma')
    text(235, 574, 'wolfram', 24, PRI, font=FB, anchor='ma')
    put('badge_exp', 179, 609, 44, 19)
    text(201, 618.5, 'EXP', 11, (28, 31, 30, 255), font=FB, anchor='mm', shadow=False)
    text(231, 618.5, '8,932', 18, PRI, anchor='lm')
    dr.rectangle([115 * K, 638 * K, 355 * K, 640 * K], fill=(165, 176, 174, 50))
    dr.rectangle([115 * K, 638 * K, (115 + 240 * 0.62) * K, 640 * K], fill=(122, 132, 80, 255))
    text(235, 644, '1,518 XP TO LEVEL 12', 11, SEC, anchor='ma', shadow=False)
    bg.convert('RGB').save(path)
    print('preview', path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview')
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    pics = {}
    bd, big = backdrop()
    pics['backdrop'] = bd
    pics['grad_b'] = grad_b()
    pics['grad_tr'] = grad_tr()
    pics['emb_level'] = emb_level()
    for i, g in enumerate(karma_glyphs()):
        pics[f'karma_{i}'] = medallion(g, 100 + i, wear=0.45 + 0.12 * (4 - i) / 4, crack=False)
    pics['badge_exp'] = badge_exp()
    for name, a in pics.items():
        write_dds(os.path.join(OUT, name + '.dds'), a)
        print(f'{name}.dds  {a.shape[1]} x {a.shape[0]}')
    if args.preview:
        preview(args.preview, pics, big)


if __name__ == '__main__':
    main()
