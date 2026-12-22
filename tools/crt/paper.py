"""Everything that is paper: print-outs, the clipboard sheet, tags, the compass strip, the calendar, stamps.

Paper is a height field: fibres, creases (slopes that change along random lines), a curl at the edges; it is lit from
the top left like the metal parts. Print is ink: a little uneven, darker where the type bit into the sheet.

    python paper.py <out dir>"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi

from layout import *        # noqa

K = 4
FONTS = os.environ.get('CRT_FONTS', '/tmp/crt/fonts')
MANILA = (214, 194, 150)
BOND = (222, 210, 178)
INK = (34, 27, 24)
RED = (158, 30, 24)


def rng(seed):
    return np.random.default_rng(seed)


def noise(w, h, sc, seed, oct=3):
    out = np.zeros((h, w))
    amp = 1.0
    r = rng(seed)
    for o in range(oct):
        s = max(1.0, sc / 2 ** o)
        gw, gh = max(2, int(w / s) + 2), max(2, int(h / s) + 2)
        g = r.normal(0, 1, (gh, gw))
        z = ndi.zoom(g, (h / (gh - 1) * 1.0, w / (gw - 1) * 1.0), order=3)[:h, :w]
        out += amp * z
        amp *= 0.5
    return out / out.std()


class Paper:
    """a sheet of w x h skin pixels inside a canvas with a margin for its shadow"""

    def __init__(self, w, h, col=BOND, seed=1, margin=6, creases=5, crumple=0.5, curl=1.0, stains=1, edge=0.5, age=0.6):
        self.w, self.h, self.m = w, h, margin
        self.W, self.H = (w + 2 * margin) * K, (h + 2 * margin) * K
        W, H = self.W, self.H
        self.seed = seed
        r = rng(seed)
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        self.x, self.y = xx / K - margin, yy / K - margin
        # height: fine fibres, broad waves, creases
        hgt = 0.040 * noise(W, H, 3.0, seed, 2) + 0.045 * noise(W, H, 7.0, seed + 1, 2) + 0.95 * crumple * noise(W, H, 130 * K / 4, seed + 2, 1)
        for i in range(creases):
            a = r.uniform(0, math.pi)
            px, py = r.uniform(0, w), r.uniform(0, h)
            d = (self.x - px) * math.sin(a) - (self.y - py) * math.cos(a)
            t = (self.x - px) * math.cos(a) + (self.y - py) * math.sin(a)
            fade = np.exp(-(t / (0.35 * max(w, h))) ** 2)
            hgt += r.choice((-1, 1)) * r.uniform(0.04, 0.12) * crumple * 2 * np.abs(d) * np.exp(-np.abs(d) / 26) * fade
        # the ends come up a little
        u = self.x / w * 2 - 1
        v = self.y / h * 2 - 1
        hgt += curl * 2.2 * (np.abs(u) ** 9 + 0.6 * np.abs(v) ** 7)
        self.hgt = hgt
        self.mask = ((self.x >= 0) & (self.x < w) & (self.y >= 0) & (self.y < h)).astype(float)
        c = np.array(col, float)
        rgb = np.zeros((H, W, 3)) + c
        rgb *= (1 + 0.013 * noise(W, H, 150, seed + 5, 2) + 0.017 * noise(W, H, 2.4, seed + 6, 1))[..., None]
        self.fibres(rgb, r)
        # yellow and dirty towards the edges
        dd = np.minimum(np.minimum(self.x, w - self.x), np.minimum(self.y, h - self.y))
        n = noise(W, H, 40, seed + 7, 3)
        e = np.clip(1 - dd / (15 + 5 * n), 0, 1) ** 1.6 * age
        rgb = rgb * (1 - e[..., None] * np.array([0.22, 0.32, 0.46]))
        for i in range(stains):
            cx, cy, R = r.uniform(0.1, 0.9) * w, r.uniform(0.0, 1.0) * h, r.uniform(14, 30)
            q = np.hypot(self.x - cx, self.y - cy) + 1.6 * noise(W, H, 26, seed + 20 + i, 2)
            ring = np.exp(-((q - R) / 1.6) ** 2) * 0.20 + (q < R) * 0.05
            rgb = rgb * (1 - ring[..., None] * np.array([0.35, 0.55, 0.80]))
        # specks
        for i in range(int(w * h / 900)):
            cx, cy = r.uniform(0, w), r.uniform(0, h)
            q = np.hypot(self.x - cx, self.y - cy)
            rgb *= 1 - (np.clip(1.4 - q / r.uniform(0.35, 0.8), 0, 1) * r.uniform(0.1, 0.35))[..., None]
        self.rgb = rgb
        self.edge = edge

    def fibres(self, rgb, r):
        """short curled hairs in the pulp, some dark, some pale"""
        for tone in (0, 1):
            im = Image.new('L', (self.W, self.H), 0)
            d = ImageDraw.Draw(im)
            for i in range(int(self.w * self.h / 330)):
                x, y, a, L = r.uniform(0, self.W), r.uniform(0, self.H), r.uniform(0, 6.28), r.uniform(2, 6) * K
                b = a + r.normal(0, 0.7)
                m = (x + L / 2 * math.cos(a), y + L / 2 * math.sin(a))
                d.line([(x, y), m, (m[0] + L / 2 * math.cos(b), m[1] + L / 2 * math.sin(b))], fill=int(r.uniform(60, 220)), width=1)
            q = ndi.gaussian_filter(np.asarray(im).astype(float) / 255, 0.6)[..., None]
            rgb *= (1 - 0.17 * q) if tone == 0 else (1 + 0.10 * q)

    # ---------------------------------------------------------------- shape
    def tear(self, side, amp=2.4, seed=0, off=0.0):
        """a torn edge, `off` inside the sheet; its rim shows the white core"""
        r = rng(self.seed * 7 + seed)
        n = self.W if side in ('top', 'bottom') else self.H
        z = ndi.gaussian_filter1d(r.normal(0, 1, n), 5 * K / 4) * 2.2 + ndi.gaussian_filter1d(r.normal(0, 1, n), 1.1 * K / 4) * 0.8 + ndi.gaussian_filter1d(r.normal(0, 1, n), 22 * K / 4) * 5
        z = (z - z.min()) / (z.max() - z.min()) * amp
        if side in ('top', 'bottom'):
            d = (self.y if side == 'top' else self.h - self.y) - off - z[None, :]
        else:
            d = (self.x if side == 'left' else self.w - self.x) - off - z[:, None]
        self.mask *= np.clip(d * K, 0, 1)
        rim = np.exp(-np.clip(d, 0, 9) / 0.9) * 0.55
        self.rgb = self.rgb * (1 - rim[..., None]) + np.array([240, 232, 212.]) * rim[..., None]

    def perf(self, side, step=3.2, depth=1.1):
        """torn along a perforation: small teeth"""
        t = self.x if side in ('top', 'bottom') else self.y
        z = depth * (0.5 + 0.5 * np.sign(np.sin(t * 2 * math.pi / step)))
        d = {'top': self.y - z, 'bottom': self.h - self.y - z, 'left': self.x - z, 'right': self.w - self.x - z}[side]
        self.mask *= np.clip(d * K, 0, 1)

    def hole(self, cx, cy, r_, soft=0.6):
        d = np.hypot(self.x - cx, self.y - cy) - r_
        self.mask *= np.clip(d * K + 0.5, 0, 1)
        self.hgt += 0.25 * np.exp(-np.clip(d, 0, 9) / 0.8)

    def cut(self, pts):
        """keep only what is inside this outline"""
        im = Image.new('L', (self.W, self.H), 0)
        ImageDraw.Draw(im).polygon([((x + self.m) * K, (y + self.m) * K) for x, y in pts], fill=255)
        self.mask *= np.asarray(im).astype(float) / 255

    # ---------------------------------------------------------------- print
    def ink(self, mask, col=INK, strength=0.92, bite=0.35, worn=0.35, seed=3):
        """mask 0 .. 1 at K scale: ink on the sheet, thinner in blotches"""
        n = noise(self.W, self.H, 5.0, self.seed * 3 + seed, 2) * 0.5 + noise(self.W, self.H, 1.6, self.seed * 3 + seed + 1, 1) * 0.5
        a = np.clip(mask * (strength - worn * np.clip(0.4 + 0.5 * n, 0, 1)), 0, 1)
        self.rgb = self.rgb * (1 - a[..., None]) + np.array(col, float) * a[..., None]
        self.hgt -= bite * 0.3 * ndi.gaussian_filter(mask, K * 0.25)

    def layer(self):
        im = Image.new('L', (self.W, self.H), 0)
        return im, ImageDraw.Draw(im)

    def text(self, s, x, y, size, font, col=INK, anchor='ls', ang=0.0, jitter=0.0, **kw):
        """size = em pixels, x / y on the baseline"""
        f = ImageFont.truetype(os.path.join(FONTS, font + '.ttf'), int(round(size * K)))
        im, d = self.layer()
        if jitter:
            r = rng(self.seed + len(s) + int(x * 3 + y))
            w = sum(f.getlength(c) for c in s)
            px = (x + self.m) * K - (w / 2 if anchor[0] == 'm' else w if anchor[0] == 'r' else 0)
            for c in s:
                o = Image.new('L', im.size, 0)
                ImageDraw.Draw(o).text((px + r.normal(0, 0.12 * K), (y + self.m) * K + r.normal(0, jitter * K)), c, font=f, fill=int(r.uniform(190, 255)), anchor='l' + anchor[1])
                im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(o)))
                px += f.getlength(c)
        else:
            d.text(((x + self.m) * K, (y + self.m) * K), s, font=f, fill=255, anchor=anchor)
        if ang:
            im = im.rotate(-ang, Image.BICUBIC, center=((x + self.m) * K, (y + self.m) * K))
        self.ink(np.asarray(im).astype(float) / 255, col, **kw)

    def line(self, x0, y0, x1, y1, w=0.8, col=INK, dash=None, **kw):
        im, d = self.layer()
        if dash:
            L = math.hypot(x1 - x0, y1 - y0)
            t = 0
            while t < L:
                a, b = t / L, min(1, (t + dash[0]) / L)
                d.line([((x0 + (x1 - x0) * a + self.m) * K, (y0 + (y1 - y0) * a + self.m) * K), ((x0 + (x1 - x0) * b + self.m) * K, (y0 + (y1 - y0) * b + self.m) * K)], fill=255, width=max(1, int(w * K)))
                t += dash[0] + dash[1]
        else:
            d.line([((x0 + self.m) * K, (y0 + self.m) * K), ((x1 + self.m) * K, (y1 + self.m) * K)], fill=255, width=max(1, int(w * K)))
        self.ink(np.asarray(im).astype(float) / 255, col, **kw)

    def lines(self, segs, col=INK, **kw):
        """many straight lines (x0, y0, x1, y1, width, strength 0 .. 1) in one go"""
        im, d = self.layer()
        for x0, y0, x1, y1, w, a in sorted(segs, key=lambda q: q[5]):
            wd = max(1, int(round(w * K)))
            d.line([((x0 + self.m) * K, (y0 + self.m) * K), ((x1 + self.m) * K, (y1 + self.m) * K)], fill=int(255 * a), width=wd)
        self.ink(np.asarray(im).astype(float) / 255, col, **kw)

    def fill(self, x0, y0, x1, y1, col, a=0.5):
        m = ((self.x >= x0) & (self.x < x1) & (self.y >= y0) & (self.y < y1)).astype(float) * a
        self.rgb = self.rgb * (1 - m[..., None]) + np.array(col, float) * m[..., None]

    # ---------------------------------------------------------------- light
    def lit(self, shadow=0.5, dx=2.4, dy=3.2, blur=2.6, gain=1.0):
        gy, gx = np.gradient(self.hgt * K)
        s = 0.55
        nx, ny, nz = -gx * s, -gy * s, np.ones_like(gx)
        l = np.sqrt(nx * nx + ny * ny + nz * nz)
        L = np.array([-0.46, -0.58, 0.67])
        L /= np.linalg.norm(L)
        d = (nx * L[0] + ny * L[1] + nz * L[2]) / l
        d = d / L[2]                                        # 1 on the flat sheet
        rgb = self.rgb * np.clip(0.30 + 0.70 * d, 0.2, 1.5)[..., None] * gain
        # thickness: a light line on the lit edges, a dark one on the others
        m = self.mask
        g1 = ndi.shift(m, (0.9 * K / 2, 0.9 * K / 2), order=1)
        g2 = ndi.shift(m, (-0.9 * K / 2, -0.9 * K / 2), order=1)
        lite = np.clip(m - g1, 0, 1)
        darkk = np.clip(m - g2, 0, 1)
        rgb = rgb * (1 - 0.35 * darkk[..., None]) + 38 * lite[..., None]
        a = m
        sh = ndi.gaussian_filter(ndi.shift(m, (dy * K, dx * K), order=1), blur * K) * shadow
        al = a + sh * (1 - a)
        out = np.dstack([rgb * a[..., None], al * 255])
        out = out.reshape(self.H // K, K, self.W // K, K, 4).mean((1, 3))
        al = out[..., 3:4] / 255
        rgb = np.where(al > 0.004, out[..., :3] / np.maximum(al, 0.004), 0)
        return Image.fromarray(np.dstack([rgb, out[..., 3:4]]).clip(0, 255).round().astype('uint8'), 'RGBA')


def card():
    """one page of the event print-out: fan-fold paper with sprocket holes and a pale green bar; pages follow each other
    without a seam, so every page has the same edges"""
    w, h = NTF
    p = Paper(w, h, BOND, seed=11, margin=0, creases=0, crumple=0.16, curl=0.0, stains=0, age=0.0)
    p.rgb *= (1 - 0.16 * np.exp(-p.x / 7) - 0.16 * np.exp(-(w - p.x) / 7))[..., None]
    p.fill(19, 0, w - 19, h / 2, (150, 166, 118), 0.20)
    for y in np.arange(6.75, h, 13.5):
        p.hole(8, y, 2.7)
        p.hole(w - 8, y, 2.7)
    for x in (17.0, w - 17.0):
        p.line(x, 0, x, h, 0.5, (120, 104, 78), dash=(1.35, 1.35), strength=0.6)
    p.line(0, h - 0.5, w, h - 0.5, 0.6, (120, 104, 78), dash=(2.6, 1.6), strength=0.7)
    return p.lit(shadow=0.0)


def card_end():
    """the torn end under the last page, with the shadow it throws"""
    w, h = NTF[0], NTF_END
    p = Paper(w, h, BOND, seed=12, margin=0, creases=0, crumple=0.16, curl=0.0, stains=0, age=0.0)
    p.rgb *= (1 - 0.16 * np.exp(-p.x / 7) - 0.16 * np.exp(-(w - p.x) / 7))[..., None]
    p.fill(19, 0, w - 19, h, (150, 166, 118), 0.20)
    for x in (8, w - 8):
        p.hole(x, 6.75, 2.7)
    p.tear('bottom', 11.0, off=3.0)
    return p.lit(shadow=0.5, dx=0.6, dy=1.6, blur=1.2)


# ------------------------------------------------------------------------------------------------------- hand and stamps
def scribble(w, h, strokes, col=(255, 255, 255), wid=1.6, seed=1, grain=0.45):
    """pencil or pen strokes (lists of points) as white with alpha: the skin gives them their colour"""
    r = rng(seed)
    k = 8
    im = Image.new('L', (w * k, h * k), 0)
    d = ImageDraw.Draw(im)
    for st in strokes:
        pts = np.array(st, float)
        t = np.linspace(0, len(pts) - 1, 60 * (len(pts) - 1) + 1)
        i0 = np.clip(np.floor(t).astype(int), 0, len(pts) - 2)
        f = (t - i0)[:, None]
        p0, p1 = pts[np.maximum(i0 - 1, 0)], pts[i0]
        p2, p3 = pts[i0 + 1], pts[np.minimum(i0 + 2, len(pts) - 1)]
        c = 0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
        c += ndi.gaussian_filter1d(r.normal(0, 1, c.shape), 9, axis=0) * 0.9
        pr = 0.80 + 0.35 * np.sin(np.linspace(0.3, 2.9, len(c))) + ndi.gaussian_filter1d(r.normal(0, 1, len(c)), 6) * 0.35
        for (x, y), q in zip(c, pr):
            R = wid * k * 0.5 * max(0.35, q)
            d.ellipse((x * k - R, y * k - R, x * k + R, y * k + R), fill=255)
    a = np.asarray(im).astype(float) / 255
    n = ndi.zoom(r.normal(0, 1, (h * 2, w * 2)), k / 2, order=1)[:h * k, :w * k]
    a *= np.clip(1 - grain * np.clip(n * 0.6 + 0.25, 0, 1), 0, 1)
    a = a.reshape(h, k, w, k).mean((1, 3))
    return Image.fromarray(np.dstack([np.zeros((h, w, 3)) + np.array(col), a * 255]).clip(0, 255).round().astype('uint8'), 'RGBA')


def boxes():
    """the box before a task: open / ticked / ticked just now (a second, heavier tick)"""
    sq = [[(3.5, 4.2), (17.5, 3.6)], [(17.2, 3.2), (17.8, 17.6)], [(18.2, 17.2), (3.8, 17.8)], [(4.0, 18.2), (3.4, 3.8)]]
    tick = [[(6.0, 10.5), (9.6, 15.6), (13.0, 9.0), (20.5, 0.9)]]
    a = scribble(22, 22, sq, wid=1.3, seed=1)
    b = scribble(22, 22, sq + tick, wid=1.7, seed=2)
    c = scribble(22, 22, sq + tick + [[(6.4, 11.4), (9.8, 16.6), (13.8, 9.2), (21.0, 1.4)]], wid=2.1, seed=3, grain=0.3)
    return [a, b, c]


def glyphs():
    """what kind of note it is, drawn with a pen: 0 other, 1 save, 2 warning, 3 got, 4 gone, 5 place, 6 karma, 7 challenge,
    8 quest, 9 spare, 10 done, 11 failed"""
    def ring(cx, cy, r, n=9, a0=-1.5, over=0.25):
        t = np.linspace(a0, a0 + 2 * math.pi + over, n)
        return [(cx + r * math.cos(q), cy + r * math.sin(q)) for q in t]

    def seg(*p):
        out = []
        for a, b in zip(p[:-1], p[1:]):
            out.append([a, ((a[0] + b[0]) / 2 + 0.25, (a[1] + b[1]) / 2 - 0.2), b])
        return out
    star = [(17 + 12.5 * math.sin(2 * math.pi * i * 2 / 5), 18 - 12.5 * math.cos(2 * math.pi * i * 2 / 5)) for i in range(6)]
    P = [
        [ring(17, 17, 12.5)] + seg((17, 15.5), (17, 24)) + [ring(17, 10.6, 0.7, 5)],
        seg((5, 5), (25, 4.6), (29.4, 9), (29, 29), (5.2, 29.4), (5, 5)) + seg((10, 5.5), (10.2, 13), (22.5, 12.8), (22.6, 5.2)) + seg((10, 29), (10, 19.4), (24, 19.2), (24.2, 29)),
        seg((17, 4), (30.5, 28.6), (3.4, 28.8), (17, 4)) + seg((17, 12.4), (17, 20.4)) + [ring(17, 24.6, 0.7, 5)],
        seg((17, 3), (17, 20)) + seg((10.6, 13.6), (17, 20.6), (23.6, 13.4)) + seg((4.6, 20), (5, 29.6), (29.2, 29.2), (29.4, 19.6)),
        seg((17, 21), (17, 4)) + seg((10.6, 10.6), (17, 3.8), (23.6, 10.8)) + seg((4.6, 20), (5, 29.6), (29.2, 29.2), (29.4, 19.6)),
        [[(17, 31), (12, 23), (7.6, 14.6), (9.6, 7), (17, 3.4), (24.4, 7), (26.4, 14.6), (22, 23), (17, 31)], ring(17, 13, 3.6, 7)],
        seg((17, 4), (17, 29)) + seg((10.4, 30), (23.6, 30)) + seg((5.6, 9.4), (17, 7), (28.4, 9.4)) + [[(1.8, 19.4), (5.6, 9.8), (9.6, 19.2)], [(1.4, 19.4), (5.6, 23.4), (9.9, 19.4)], [(24.4, 19.4), (28.4, 9.8), (32.2, 19.2)], [(24, 19.4), (28.4, 23.4), (32.4, 19.4)]],
        [s_ for s_ in seg(*star)],
        seg((7, 6), (27, 5.6), (27.2, 30), (7.2, 30.4), (7, 6)) + seg((13, 6), (13.4, 2.8), (20.6, 2.6), (21, 6)) + seg((11, 13), (23.4, 12.6)) + seg((11, 18.4), (23, 18.2)) + seg((11, 24), (19, 23.8)),
        seg((17, 5), (17, 22)) + [ring(17, 28.2, 0.9, 5)],
        [[(4.6, 18.6), (12.2, 27.6), (18.6, 15.4), (30.4, 4.6)]],
        [[(6, 6.2), (15.6, 16), (28.2, 28.6)], [(28, 5.4), (18.4, 15.6), (5.4, 28.6)]],
    ]
    return [scribble(34, 34, q, wid=2.5 if i < 10 else 3.6, seed=30 + i, grain=0.25) for i, q in enumerate(P)]


def reels():
    """the tape that runs while the game is saved: a reel with three holes, 12 pictures for a third of a turn"""
    k = 8
    yy, xx = np.mgrid[0:34 * k, 0:34 * k].astype(float) / k - 17
    q, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    out = []
    for f in range(12):
        t = (a + f / 12 * 2 * math.pi / 3) % (2 * math.pi / 3) - math.pi / 3
        hole = np.hypot(q * np.cos(t) - 8.6, q * np.sin(t)) - 3.5
        m = np.clip((15.2 - q) * k / 2, 0, 1) * np.clip(hole * k / 2, 0, 1) * np.clip((q - 2.2) * k / 2, 0, 1)
        m *= 1 - 0.55 * np.exp(-((q - 13.6) / 0.5) ** 2)
        out.append(Image.fromarray(np.dstack([np.full((34, 34, 3), 255.0), m.reshape(34, k, 34, k).mean((1, 3)) * 235]).round().astype('uint8'), 'RGBA'))
    return out


def strike():
    """a long pencil line through a task, 384 x 10; the skin shows as much of it as the text is long"""
    r = rng(5)
    x = np.linspace(2, 382, 24)
    y = 5 + np.cumsum(r.normal(0, 0.35, 24))
    y = 5 + (y - np.linspace(y[0], y[-1], 24)) * 0.8
    return scribble(384, 10, [list(zip(x, y))], wid=1.5, seed=8, grain=0.4)


def strikes():
    """the pencil through a task of 2, 3, 4 or 5 lines (16 apart, the first 8 below the top): one long slash through the middle, right for the
    line more or less that the text may have; 4 pictures of 340 x 84"""
    out = []
    for n in range(2, 6):
        r = rng(70 + n)
        h = 16 * n
        y = np.linspace(h - 5.5, 5.5, 20)
        x = np.linspace(4, 322 - 10 * (n == 2), 20)
        bow = np.sin(np.linspace(0, np.pi, 20))
        y = y + bow * (1.4 + n * 0.9) + np.cumsum(r.normal(0, 0.28, 20)) * bow
        out.append(scribble(340, 84, [list(zip(x, y))], wid=1.6, seed=80 + n, grain=0.4))
    return out


def stamp(word, col, w, h, seed=1, ang=-7.0, size=46, font='saira-stencil-one-400', sub=None):
    """a rubber stamp: double frame, letters, ink missing in blotches"""
    k = 8
    im = Image.new('L', (w * k, h * k), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(FONTS, font + '.ttf'), size * k)
    bb = d.textbbox((0, 0), word, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    cx, cy = w * k / 2, h * k / 2
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), word, font=f, fill=255)
    px, py = 13 * k, 9 * k
    box_ = (cx - tw / 2 - px, cy - th / 2 - py, cx + tw / 2 + px, cy + th / 2 + py)
    d.rounded_rectangle(box_, 5 * k, outline=255, width=int(3.2 * k))
    d.rounded_rectangle((box_[0] + 5 * k, box_[1] + 5 * k, box_[2] - 5 * k, box_[3] - 5 * k), 2.5 * k, outline=255, width=int(1.0 * k))
    im = im.rotate(-ang, Image.BICUBIC, center=(cx, cy))
    a = np.asarray(im).astype(float) / 255
    a = ndi.gaussian_filter(a, 0.35 * k)
    r = rng(seed)
    n1 = ndi.zoom(r.normal(0, 1, (h // 2 + 2, w // 2 + 2)), 2 * k, order=3)[:h * k, :w * k]
    n2 = ndi.zoom(r.normal(0, 1, (h + 2, w + 2)), k, order=1)[:h * k, :w * k]
    n3 = ndi.zoom(r.normal(0, 1, (h // 14 + 3, w // 14 + 3)), 14 * k, order=3)[:h * k, :w * k]
    rim = np.clip(a * 1.0 - ndi.gaussian_filter(a, 1.1 * k) * 0.55, 0, 1)      # ink gathers at the rim of the letters
    q = np.clip((a + 0.10 * n1 + 0.07 * n2 - 0.42) * 6, 0, 1)
    q *= np.clip(0.74 + 0.35 * rim - 0.17 * np.clip(n1, 0, 2) - 0.15 * np.clip(n2, 0, 2) + 0.12 * n3, 0.10, 1)
    q = q.reshape(h, k, w, k).mean((1, 3))
    return Image.fromarray(np.dstack([np.zeros((h, w, 3)) + np.array(col), q * 255]).clip(0, 255).round().astype('uint8'), 'RGBA')


# ------------------------------------------------------------------------------------------------------------ telegram
def telegram():
    w, h = BNR
    x0, y0, x1, y1 = BNR_P
    p = Paper(x1 - x0, y1 - y0, (214, 190, 128), seed=31, margin=10, creases=4, crumple=0.55, curl=0.8, stains=1, age=0.7)
    pw, ph = x1 - x0, y1 - y0
    p.tear('right', 3.0)
    p.perf('left', 4.0, 1.4)
    # printed form: a heading, rules, a faint seal
    p.fill(12, 9, pw - 14, 25, (92, 34, 26), 0.10)
    p.text('MOJAVE  EXPRESS   \u2014   TELEGRAPH  SERVICE', 20, 21.0, 11.5, 'josefin-sans-700', (112, 44, 32), strength=0.80)
    p.line(12, 9, pw - 14, 9, 0.9, (112, 44, 32), strength=0.7)
    p.line(12, 25, pw - 14, 25, 0.9, (112, 44, 32), strength=0.7)
    p.line(20, 66, pw - 230, 66, 0.5, (112, 44, 32), strength=0.42)
    p.line(20, 91, pw - 230, 91, 0.5, (112, 44, 32), strength=0.42)
    im = p.lit(shadow=0.55)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.paste(im, (x0 - 10, y0 - 10))
    return out


def rx(bad):
    """a pharmacy label: a sign, room for the name, a coupon with the time"""
    w, h = RX
    x0, y0, x1, y1 = RX_P
    lw, lh = x1 - x0, y1 - y0
    p = Paper(lw, lh, (226, 216, 188) if not bad else (228, 204, 176), seed=52 + bad, margin=6, creases=2, crumple=0.35, curl=0.5, stains=0, age=0.45)
    p.perf('right', 3.4, 1.2)
    p.tear('left', 2.0)
    col = (164, 36, 26) if bad else (30, 84, 70)
    p.line(30, 2.6, lw - 4, 2.6, 0.8, col, strength=0.75)
    p.line(30, lh - 2.6, lw - 4, lh - 2.6, 0.8, col, strength=0.75)
    t = RX_TIME - x0
    p.line(t, 1, t, lh - 1, 0.7, (70, 60, 50), dash=(2.2, 1.8), strength=0.55)
    p.fill(4.5, 3, 26.5, lh - 3, col, 0.86)
    if bad:
        im, d = p.layer()
        k = lambda q: ((q[0] + p.m) * K, (q[1] + p.m) * K)
        d.polygon([k((15.5, 5.5)), k((25.0, 22.5)), k((6.0, 22.5))], fill=255)
        d.line([k((15.5, 10.5)), k((15.5, 17.2))], fill=0, width=int(2.4 * K))
        d.ellipse([k((14.2, 18.6)), k((16.8, 21.2))], fill=0)
        p.ink(np.asarray(im).astype(float) / 255, (236, 222, 192), strength=0.96, worn=0.2)
    else:
        p.text('R', 6.6, 20.0, 19, 'josefin-sans-700', (236, 226, 198), strength=0.98, worn=0.15)
        p.text('x', 16.4, 24.6, 14, 'josefin-sans-700', (236, 226, 198), strength=0.98, worn=0.15)
    im = p.lit(shadow=0.5, dx=1.8, dy=2.4, blur=2.0)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.paste(im, (x0 - 6, y0 - 6))
    return out


# ------------------------------------------------------------------------------------------------------- chart papers
def grid(p, w, h, step, big, col=(168, 92, 70), a=0.42):
    segs = []
    for i, x in enumerate(np.arange(0, w + 0.1, step)):
        segs.append((x, 0, x, h, 0.55 if i % big else 0.9, 0.55 if i % big else 1.0))
    for i, y in enumerate(np.arange(0, h + 0.1, step)):
        segs.append((0, y, w, y, 0.55 if i % big else 0.9, 0.55 if i % big else 1.0))
    p.lines(segs, col, strength=a, worn=0.12, bite=0)


def compass_strip():
    """360 degrees, north at the left edge; ends meet without a seam"""
    x0, y0, x1, y1 = CMP_WIN
    h = y1 - y0
    W = int(round(360 * (x1 - x0) / CMP_FOV))
    pd = W / 360
    p = Paper(W, h, BOND, seed=41, margin=0, creases=0, crumple=0.0, curl=0.0, stains=0, age=0.0)
    red, ink = (164, 60, 44), INK
    r_, k_, tx = [(0, h - 1.2, W, h - 1.2, 0.8, 0.75), (0, h - 27.5, W, h - 27.5, 0.5, 0.5)], [], []
    for d in range(0, 361):
        x = d * pd
        if d % 15 == 0:
            L, wd = 9.0, 1.3
        elif d % 5 == 0:
            L, wd = 6.5, 0.9
        else:
            L, wd = 3.2, 0.5
        (r_ if d % 45 else k_).append((x, h - 1, x, h - 1 - L, wd, 1.0))
    p.lines(r_, red, strength=0.80, worn=0.1, bite=0)
    p.lines(k_, ink, strength=0.90, worn=0.1, bite=0)
    names = {0: 'N', 45: 'NE', 90: 'E', 135: 'SE', 180: 'S', 225: 'SW', 270: 'W', 315: 'NW'}
    layers = {}

    def put(s_, x, y, size, font, col):
        if col not in layers:
            layers[col] = p.layer()
        f = ImageFont.truetype(os.path.join(FONTS, font + '.ttf'), int(round(size * K)))
        layers[col][1].text((x * K, y * K), s_, font=f, fill=255, anchor='ms')
    for d in range(0, 361, 15):
        x = d * pd
        q = d % 360
        if q in names:
            put(names[q], x, h - 11.0, 21 if len(names[q]) == 1 else 16.5, 'special-elite-400', RED if q == 0 else ink)
        else:
            put('%d' % q, x, h - 11.6, 10.5, 'barlow-condensed-500', red)
    for col, (im, _) in layers.items():
        p.ink(np.asarray(im).astype(float) / 255, col, strength=0.96, worn=0.15)
    im = p.lit(shadow=0.0)
    # make the texture of the two ends meet: blend the last 60 px towards a mirrored copy of what follows the seam
    a = np.asarray(im).astype(float)
    plain = Paper(W, h, BOND, seed=41, margin=0, creases=0, crumple=0.0, curl=0.0, stains=0, age=0.0).lit(shadow=0.0)
    b = np.asarray(plain).astype(float)
    n = 48
    for i in range(n):
        t = 0.5 * (i + 0.5) / n
        c = W - n + i
        tgt = b[:, :1, :3].mean((0, 1)) * t * 2 + b[:, c:c + 1, :3].mean((0, 1)) * (1 - t * 2)
        a[:, c, :3] += tgt - b[:, c:c + 1, :3].mean((0, 1))
    return Image.fromarray(a.clip(0, 255).round().astype('uint8'), 'RGBA')


def snk_paper():
    x0, y0, x1, y1 = SNK_WIN
    w, h = x1 - x0, y1 - y0
    p = Paper(w, h, BOND, seed=51, margin=0, creases=0, crumple=0.12, curl=0.0, stains=0, age=0.0)
    im, d = p.layer()
    grid(p, w, h, 6.5, 4)
    p.fill(0, 0, 112, h, BOND, 0.75)
    p.line(112, 0, 112, h, 1.0, (168, 92, 70), strength=0.8)
    return p.lit(shadow=0.0)


SNK_AMP = (1.3, 7.0, 13.0, 19.0)


SNK_N = 32


def snk_traces():
    """level 0 hidden (a slow pulse) .. 3 danger (wild); 32 pictures each, the trace runs to the left and the pen at the
    right end follows it. Every level loops."""
    w, h = SNK_TR
    k = 4
    out = []
    for lv in range(4):
        r = rng(60 + lv)
        L = 256.0                                          # one loop, px
        X = np.arange(int(L * k)) / k
        amp = SNK_AMP[lv]
        y = np.zeros_like(X)
        ph = 2 * math.pi * X / L
        if lv == 0:
            for c in (40, 168):
                d = X - c
                y += amp * (1.1 * np.exp(-((d + 9) / 4) ** 2) - 1.0 * np.exp(-((d + 1.5) / 1.6) ** 2) + 4.2 * np.exp(-((d - 1) / 1.7) ** 2) - 1.6 * np.exp(-((d - 5) / 2) ** 2) + 1.4 * np.exp(-((d - 17) / 6) ** 2))
            y += 0.5 * np.sin(3 * ph)
        else:
            for n in range((6, 7, 8)[lv - 1], (24, 34, 46)[lv - 1]):
                y += r.normal(0, 1) * np.sin(n * ph + r.uniform(0, 6.28)) / (1 + 0.03 * n)
            y = y / np.abs(y).max() * amp
            env = 0.55 + 0.45 * np.sin(ph * (2 if lv < 3 else 3) + 1.0)
            y *= env
            if lv == 3:
                tri = np.abs(((X / 9.0) % 1) * 2 - 1) * 2 - 1
                y = 0.55 * y + 0.60 * amp * tri * (0.45 + 0.55 * np.abs(np.sin(ph * 2.5)))
        for f in range(SNK_N):
            im = Image.new('L', (w * k, h * k), 0)
            d = ImageDraw.Draw(im)
            tip = w - 22.0
            xs = np.arange(0, int(tip * k)) / k
            src = (xs - tip + (f + 1) * L / SNK_N) % L
            yy = h / 2 + np.interp(src, X, -y, period=L)
            pts = [(a * k, b * k) for a, b in zip(xs, yy)]
            wid = (1.25, 1.35, 1.45, 1.6)[lv]
            d.line(pts, fill=235, width=int(round(wid * k)), joint='curve')
            # the pen: a thin arm from the right end to the tip
            ty = yy[-1]
            d.line([(tip * k, ty * k), ((w - 1) * k, (h / 2 + (ty - h / 2) * 0.35) * k)], fill=255, width=int(2.0 * k))
            d.ellipse(((tip - 2.0) * k, (ty - 2.0) * k, (tip + 2.0) * k, (ty + 2.0) * k), fill=255)
            a = np.asarray(im).astype(float).reshape(h, k, w, k).mean((1, 3))
            fade = np.clip(np.arange(w) / 9.0, 0, 1)
            a = a * fade[None, :]
            out.append(Image.fromarray(np.dstack([np.full((h, w, 3), 255.0), a]).clip(0, 255).round().astype('uint8'), 'RGBA'))
    return out


# ------------------------------------------------------------------------------------------------------- punched tape
def xp_tape(punched):
    w, h = XPT
    x0, y0, x1, y1 = XP_TAPE
    tw, th = x1 - x0, y1 - y0
    p = Paper(tw, th, (216, 180, 116), seed=71, margin=0, creases=0, crumple=0.10, curl=0.0, stains=0, age=0.0)
    r = rng(5)
    # an oiled tape: a little see-through at the holes' rims; both ends cut like an arrow
    p.cut([(0, 0), (tw - 9, 0), (tw, th / 2), (tw - 9, th), (0, th), (9, th / 2)])
    rows = [6.4, 11.7, 22.3, 27.6]
    n = int(round((tw - 2 * XP_LEAD) / XP_PITCH))
    dark = np.zeros((p.H, p.W))
    for i in range(int(tw / XP_PITCH)):
        cx = XP_LEAD + XP_PITCH * (i + 0.5) - math.ceil(XP_LEAD / XP_PITCH) * XP_PITCH
        if 12 < cx < tw - 12:
            q = np.hypot(p.x - cx, p.y - 17.0)
            dark = np.maximum(dark, np.clip((1.05 - q) * K, 0, 1))
        j = i - math.ceil(XP_LEAD / XP_PITCH)
        if punched and 0 <= j < n:
            bits = [r.random() < 0.62 for _ in rows]
            if not any(bits):
                bits[r.integers(0, 4)] = True
            for y, b in zip(rows, bits):
                if b:
                    q = np.hypot(p.x - cx, p.y - y)
                    dark = np.maximum(dark, np.clip((1.95 - q) * K, 0, 1))
    p.rgb = p.rgb * (1 - dark[..., None]) + np.array([26, 18, 12.]) * dark[..., None]
    p.hgt -= 0.6 * ndi.gaussian_filter(dark, 0.5 * K)
    im = p.lit(shadow=0.0)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.paste(im, (x0, y0))
    return shadowed(out, 0.0 if punched else 0.5)


def shadowed(im, a=0.5, dx=2, dy=3, blur=2.4, spread=0.0):
    """a soft shadow behind a picture, inside its own canvas: it runs out before the canvas ends, or the cut would show as a
    straight line in the world"""
    m = np.asarray(im).astype(float)
    al = m[..., 3] / 255
    h, w = al.shape
    e = np.minimum(np.minimum(np.arange(w), np.arange(w)[::-1])[None, :], np.minimum(np.arange(h), np.arange(h)[::-1])[:, None])
    t = np.clip(e / (blur * 1.6), 0, 1)
    sh = ndi.gaussian_filter(ndi.shift(al, (dy, dx), order=1), blur) * a * t * t * (3 - 2 * t)
    A = al + sh * (1 - al)
    rgb = np.where(A[..., None] > 0.004, m[..., :3] * al[..., None] / np.maximum(A[..., None], 0.004), 0)
    return Image.fromarray(np.dstack([rgb, A * 255]).clip(0, 255).round().astype('uint8'), 'RGBA')


# ----------------------------------------------------------------------------------------------------------- calendar
def calendar():
    """the pad on the clock, without the numbers"""
    x0, y0, x1, y1 = C_CAL
    w, h = x1 - x0, y1 - y0
    p = Paper(w, h, (226, 216, 188), seed=81, margin=3, creases=1, crumple=0.3, curl=0.5, stains=0, age=0.5)
    p.fill(0, 0, w, 19, (150, 34, 26), 0.92)
    p.perf('top', 3.0, 0.7)
    for x in (13, w - 13):
        p.hole(x, 3.6, 1.5)
    p.line(6, h - 15.5, w - 6, h - 15.5, 0.5, (120, 100, 80), strength=0.7)
    return p.lit(shadow=0.45, dx=1.0, dy=1.4, blur=0.9)


def clip_sheet(path):
    """the sheet on the clipboard, flat and unlit: cases.py puts it under the clip"""
    x0, y0, x1 = CLIP_PAPER
    H = CLIP_HEAD + CLIP_LINE * CLIP_LINES + CLIP_FOOT
    w, h = x1 - x0, H - 20 - y0
    p = Paper(w, h, BOND, seed=91, margin=0, creases=5, crumple=0.42, curl=0.0, stains=1, age=0.55)
    top = CLIP_HEAD - y0
    p.line(0, top - 1.5, w, top - 1.5, 1.0, (164, 60, 44), strength=0.55)
    p.line(0, top + 1.0, w, top + 1.0, 0.6, (164, 60, 44), strength=0.45)
    for i in range(1, CLIP_LINES + 2):
        y = top + CLIP_LINE * i + 6.6                                       # just under the letters (make_skin.quest)
        p.line(0, y, w, y, 0.55, (74, 104, 130), strength=0.30, worn=0.1)
    p.line(38, 0, 38, h, 0.7, (164, 60, 44), strength=0.45, worn=0.1)
    p.lit(shadow=0).save(path)


ALL = dict(rx_0=lambda: rx(0), rx_1=lambda: rx(1), card=card, card_end=card_end, telegram=telegram, compass_strip=compass_strip, snk_paper=snk_paper,
           xp_tape=lambda: xp_tape(False), xp_punch=lambda: xp_tape(True), calendar=calendar, strike=strike,
           stamp_ok=lambda: stamp('SUCCESS', (24, 74, 62), *STAMP, seed=4, size=44),
           stamp_fail=lambda: stamp('FAILED', (150, 24, 18), *STAMP, seed=7, size=48, ang=6))

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    want = [a for a in sys.argv[2:] if not a.startswith('-')]
    for n, f in ALL.items():
        if not want or n in want:
            f().save(os.path.join(out, n + '.png'))
    if not want or 'box' in want:
        for i, b in enumerate(boxes()):
            b.save(os.path.join(out, 'box_%d.png' % i))
        for i, b in enumerate(glyphs()):
            b.save(os.path.join(out, 'glyph_%d.png' % i))
        for i, b in enumerate(reels()):
            b.save(os.path.join(out, 'reel_%d.png' % i))
    if not want or 'strikes' in want:
        for i, b in enumerate(strikes()):
            b.save(os.path.join(out, 'strikes_%d.png' % i))
    if not want or 'trace' in want:
        for i, b in enumerate(snk_traces()):
            b.save(os.path.join(out, 'trace_%d.png' % i))
    if not want or 'clip' in want:
        clip_sheet(os.path.join(out, 'clip_sheet.png'))
