"""The chest scan: an X-ray drawn from anatomy, not from a photo.

Ribs, spine, collar bones, shoulder blades and arms are 3D curves; every bone adds the length an X-ray would travel in
it (a tube with a bright shell), so front and back ribs cross like on a real plate. Lungs and heart are separate
pictures: they fill with AP and HP in the game. All of it is white with the brightness in the alpha: the skin tints it.

    python scan.py <out dir>        writes scan_*.png at 4 x (250 x 232 skin pixels = the chest screen)
"""
import math
import os
import sys

import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi

K = 4                       # working pixels per skin pixel
W, H = 250, 232
CX = 125.0
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/crt/out'


def cr(pts, n=16, closed=False):
    """Catmull-Rom through points -> dense polyline"""
    p = np.array(pts, float)
    m = len(p)
    out = []
    rng = range(m if closed else m - 1)
    for i in rng:
        p0 = p[(i - 1) % m] if closed or i > 0 else 2 * p[0] - p[1]
        p1, p2 = p[i % m], p[(i + 1) % m]
        p3 = p[(i + 2) % m] if closed or i + 2 < m else 2 * p[-1] - p[-2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


@njit(parallel=True, fastmath=True)
def tube(w, h, k, seg, shell):
    """seg: n x 7 (x0 y0 x1 y1 r0 r1 weight) in skin pixels; the nearest piece of ONE bone gives the chord length"""
    out = np.zeros((h * k, w * k))
    n = seg.shape[0]
    for j in prange(h * k):
        y = (j + 0.5) / k
        for i in range(w * k):
            x = (i + 0.5) / k
            best = 1e9
            br = 1.0
            bw = 0.0
            for s in range(n):
                x0, y0, x1, y1, r0, r1, we = seg[s]
                dx, dy = x1 - x0, y1 - y0
                l2 = dx * dx + dy * dy + 1e-9
                t = ((x - x0) * dx + (y - y0) * dy) / l2
                t = 0.0 if t < 0 else 1.0 if t > 1 else t
                ex, ey = x - x0 - t * dx, y - y0 - t * dy
                r = r0 + (r1 - r0) * t
                d = math.sqrt(ex * ex + ey * ey) / r
                if d < best:
                    best = d
                    br = r
                    bw = we
            if best < 1.0:
                a = math.sqrt(1 - best * best) * br
                q = best / shell
                b = math.sqrt(1 - q * q) * br * shell if q < 1 else 0.0
                out[j, i] = bw * (a - 0.72 * b)
    return out


def bone(poly, r, weight=1.0, shell=0.72, r1=None):
    """poly n x 2 (+ optional weight column), radius r (or r .. r1)"""
    p = np.asarray(poly, float)
    n = len(p)
    rr = np.linspace(r, r if r1 is None else r1, n)
    ww = p[:, 2] if p.shape[1] > 2 else np.ones(n)
    seg = np.array([[p[i, 0], p[i, 1], p[i + 1, 0], p[i + 1, 1], rr[i], rr[i + 1], weight * (ww[i] + ww[i + 1]) / 2] for i in range(n - 1)])
    return tube(W, H, K, seg, shell)


def poly_mask(pts, blur=0.0):
    s = 2
    im = Image.new('L', (W * K * s, H * K * s), 0)
    ImageDraw.Draw(im).polygon([(x * K * s, y * K * s) for x, y in pts], fill=255)
    a = np.asarray(im.resize((W * K, H * K), Image.BOX)).astype(float) / 255
    return ndi.gaussian_filter(a, blur * K) if blur else a


def mir(pts, side):
    """anatomy is given for +x (the viewer's right); side -1 mirrors it"""
    return [(CX + side * x, y) for x, y in pts]


def bones():
    acc = np.zeros((H * K, W * K))
    # ribs: ellipses round the chest, the back half clear, the front half faint and falling
    ws = [31, 48, 60, 68, 73, 77, 79, 80, 78, 73, 62]
    drop = [15, 25, 33, 39, 44, 48, 51, 49, 42, 32, 20]
    for side in (-1, 1):
        for i in range(11):
            y0 = 27 + i * 15.2
            tmax = math.pi * (0.90 if i < 7 else 0.90 - 0.10 * (i - 6))
            pts = []
            for q in range(61):
                t = tmax * q / 60
                x = 6 + (ws[i] - 6) * math.sin(min(t, math.pi / 2)) if t < math.pi / 2 else ws[i] * math.sin(t) + 6 * (1 - math.sin(t))
                u = t / math.pi
                y = y0 - 5.0 * math.sin(math.pi * min(1, u / 0.42)) * (1 - u) + drop[i] * u ** 1.35
                wgt = 1.0 if u < 0.46 else max(0.42, 1.0 - (u - 0.46) * 3.2)
                pts.append((CX + side * x, y, wgt))
            r = 2.7 if i else 2.4
            # two halves apart: where they cross, both count
            m = 32
            acc += bone(pts[:m], r, 0.42)
            acc += bone(pts[m - 1:], r * 0.98, 0.42)
        # collar bone, S-shaped
        acc += bone(cr(mir([(7, 45), (24, 38), (44, 37), (62, 34), (80, 29), (93, 31)], side)), 3.0, 0.36, 0.7, 3.8)
        # shoulder blade: a thin plate with thick edges, and its spine
        bl = cr(mir([(47, 47), (70, 38), (92, 40), (86, 58), (78, 92), (71, 116), (62, 100), (52, 74)], side), closed=True)
        acc += poly_mask(bl) * 0.16
        acc += bone(np.vstack([bl, bl[:1]]), 1.7, 0.18, 0.6)
        acc += bone(cr(mir([(54, 58), (74, 46), (94, 34), (103, 36)], side)), 2.6, 0.24, 0.7)
        # upper arm: head and shaft
        hd = poly_mask(cr(mir([(99, 42), (108, 40), (115, 47), (114, 58), (105, 63), (96, 57), (94, 48)], side), closed=True), 0.4)
        acc += hd * 0.30
        acc += bone(cr(mir([(106, 58), (108, 90), (111, 130), (113, 190), (114, 236)], side)), 6.2, 0.13, 0.66, 5.4)
    # spine: bodies, pedicles, spinous processes
    y = -6.0
    k = 0
    while y < 240:
        big = min(1.0, max(0.0, (y - 5) / 190))
        w, h = 7.0 + 3.8 * big, 9.6 + 5.0 * big
        gap = 2.0 + 0.8 * big
        for s in (-1, 1):
            pts = cr([(CX - w, y), (CX + w, y), (CX + w * 0.86, y + h / 2), (CX + w, y + h), (CX - w, y + h), (CX - w * 0.86, y + h / 2)], 8, True)
        m = poly_mask(pts, 0.35)
        acc += m * 0.52
        edge = m - ndi.gaussian_filter(m, 1.5 * K) * 0.96
        acc += np.clip(edge, 0, 1) * 0.55
        for s in (-1, 1):
            acc += bone([(CX + s * w * 0.60, y + h * 0.30), (CX + s * w * 0.60, y + h * 0.58)], 2.0, 0.24, 0.5)
            acc += bone([(CX + s * w * 0.85, y + h * 0.36), (CX + s * (w + 6.5), y + h * 0.20)], 1.9, 0.18, 0.6)      # transverse
        acc += bone([(CX, y + h * 0.45), (CX, y + h * 1.02)], 1.8, 0.30, 0.6)
        y += h + gap
        k += 1
    # breast bone, faint over the spine
    st = cr([(CX - 9, 46), (CX + 9, 46), (CX + 7, 60), (CX + 5.5, 72), (CX + 7, 100), (CX + 5, 122), (CX, 134), (CX - 5, 122), (CX - 7, 100), (CX - 5.5, 72), (CX - 7, 60)], 10, True)
    acc += poly_mask(st, 0.6) * 0.10
    return acc


def outline_pts():
    return cr([(CX - 20, -8), (CX - 21, 8), (CX - 27, 19), (CX - 52, 26), (CX - 86, 24), (CX - 108, 32), (CX - 121, 52), (CX - 126, 90), (CX - 130, 150),
               (CX - 132, 244), (CX - 96, 244), (CX - 95, 190), (CX - 92, 140), (CX - 87, 101), (CX - 84, 122), (CX - 82, 160), (CX - 77, 200), (CX - 75, 244),
               (CX + 75, 244), (CX + 77, 200), (CX + 82, 160), (CX + 84, 122), (CX + 87, 101), (CX + 92, 140), (CX + 95, 190), (CX + 96, 244), (CX + 132, 244),
               (CX + 130, 150), (CX + 126, 90), (CX + 121, 52), (CX + 108, 32), (CX + 86, 24), (CX + 52, 26), (CX + 27, 19), (CX + 21, 8), (CX + 20, -8)], 14, True)


LUNG_L = [(-16, 44), (-26, 33), (-37, 33), (-50, 46), (-62, 70), (-70, 98), (-74.5, 128), (-76, 158), (-73, 172), (-64, 166), (-50, 157), (-36, 155), (-23, 160),
          (-14, 166), (-11.5, 150), (-13, 122), (-15, 98), (-12, 78), (-12, 60)]
LUNG_R = [(16, 44), (26, 33), (37, 33), (50, 46), (62, 70), (70, 98), (74.5, 130), (76, 162), (73, 177), (64, 172), (54, 164), (45, 162), (41.5, 150), (39, 134),
          (31, 116), (20, 102), (14, 90), (12, 76), (12, 60)]


def lungs_pts(which):
    return cr([(CX + x, y) for x, y in (LUNG_L if which < 0 else LUNG_R)], 14, True)


def tree(side, seed=3):
    """windpipe, bronchi and their branches: a recursive tree kept inside the lung"""
    rng = np.random.default_rng(seed + (side > 0))
    inside = poly_mask(lungs_pts(side)) > 0.5
    dist = ndi.distance_transform_edt(inside) / K
    segs = []

    def ok(x, y, m):
        i, j = int(x * K), int(y * K)
        return 0 <= i < W * K and 0 <= j < H * K and dist[j, i] > m

    def grow(x, y, a, r, L, depth):
        n = 5
        pts = [(x, y)]
        for q in range(n):
            a += rng.normal(0, 0.11)
            x2, y2 = x + math.cos(a) * L / n, y + math.sin(a) * L / n
            if depth > 0 and not ok(x2, y2, 1.6):
                break
            x, y = x2, y2
            pts.append((x, y))
        for q in range(len(pts) - 1):
            segs.append((*pts[q], *pts[q + 1], r * (1 - 0.06 * q), r * (1 - 0.06 * (q + 1)), 1.0))
        if depth >= 6 or len(pts) < 3:
            return
        for s in (-1, 1):
            grow(x, y, a + s * rng.uniform(0.28, 0.62), r * rng.uniform(0.62, 0.78), L * rng.uniform(0.70, 0.90), depth + 1)
        if depth in (1, 2, 3):
            grow(*pts[len(pts) // 2], a + rng.choice((-1, 1)) * rng.uniform(0.6, 1.0), r * 0.55, L * 0.7, depth + 1)
    x0, y0 = CX + side * 3, 78
    x1, y1 = CX + side * 17, 92
    segs.append((x0, y0, x1, y1, 3.0, 2.5, 1.0))
    base = 0.0 if side > 0 else math.pi
    grow(x1, y1, base + side * 0.95, 2.1, 22, 1)
    grow(x1, y1, base - side * 0.62, 1.9, 21, 1)
    grow(x1, y1, base + side * 0.20, 1.6, 20, 2)
    return np.array(segs)


def line_art(segs, soft=0.35):
    """sum of soft lines (each segment on its own, brightest wins)"""
    out = np.zeros((H * K, W * K))
    order = np.argsort(segs[:, 4])
    s = 2
    im = Image.new('L', (W * K * s, H * K * s), 0)
    d = ImageDraw.Draw(im)
    for q in order:
        x0, y0, x1, y1, r0, r1, w = segs[q]
        v = int(max(60, min(255, 70 + 85 * r0)))
        rr = max(0.42, (r0 + r1) / 2)
        d.line([(x0 * K * s, y0 * K * s), (x1 * K * s, y1 * K * s)], fill=v, width=max(1, int(rr * 2 * K * s * 0.62)))
        d.ellipse([(x1 - rr * 0.62) * K * s, (y1 - rr * 0.62) * K * s, (x1 + rr * 0.62) * K * s, (y1 + rr * 0.62) * K * s], fill=v)
    out = np.asarray(im.resize((W * K, H * K), Image.BOX)).astype(float) / 255
    return ndi.gaussian_filter(out, soft * K * 0.5)


def lung(side):
    pts = lungs_pts(side)
    m = poly_mask(pts)
    d = ndi.distance_transform_edt(m > 0.5) / K
    R = 17.0
    q = np.clip(d / R, 0, 1)
    rim = (1 - q) ** 2.4                                   # the edge seen from the side: bright
    t = tree(side)
    tr = line_art(t)
    # fissures between the lobes
    fis = np.zeros_like(m)
    lines = [[(CX - 15, 108), (CX - 40, 104), (CX - 71, 112)], [(CX - 22, 158), (CX - 46, 132), (CX - 73, 104)]] if side < 0 else [[(CX + 38, 156), (CX + 50, 120), (CX + 64, 76)]]
    for ln in lines:
        fis = np.maximum(fis, np.clip(bone(cr(ln), 0.9, 1.4, 0.3), 0, 1))
    rng = np.random.default_rng(5)
    speck = ndi.gaussian_filter(rng.normal(0, 1, m.shape), 1.1 * K)
    speck /= speck.std()
    cloud = ndi.gaussian_filter(rng.normal(0, 1, m.shape), 7 * K)
    cloud /= cloud.std()
    a = 0.20 + 0.52 * rim + 0.05 * speck * (1 - rim) + 0.05 * cloud + 0.18 * fis
    a = a * m
    a = np.maximum(a, tr * 0.85 * m) + 0.22 * ndi.gaussian_filter(tr, 1.6 * K) * m
    # a clean outline
    ed = np.clip(m - ndi.binary_erosion(m > 0.5, iterations=int(1.2 * K)).astype(float), 0, 1)
    a = np.maximum(a, ndi.gaussian_filter(ed, 0.25 * K) * 0.95)
    return np.clip(a, 0, 1), m


def body():
    """soft tissue and bones on the plate"""
    o = outline_pts()
    m = poly_mask(o)
    d = ndi.distance_transform_edt(m > 0.5) / K
    soft = np.clip(d / 26, 0, 1) ** 0.6 * 0.085 * m
    # the belly under the diaphragm is thicker
    dome = poly_mask(cr([(CX - 84, 246), (CX - 82, 176), (CX - 62, 166), (CX - 38, 157), (CX - 14, 166), (CX + 14, 170), (CX + 42, 163), (CX + 62, 172), (CX + 82, 182), (CX + 84, 246)], 12, True), 1.4)
    soft += dome * 0.10 * m
    air = np.maximum(poly_mask(lungs_pts(-1), 1.0), poly_mask(lungs_pts(1), 1.0))
    soft *= 1 - 0.75 * air
    b = bones()
    b = 1 - np.exp(-b * 0.62)
    b = ndi.gaussian_filter(b, 0.22 * K)
    trachea = bone(cr([(CX, -6), (CX + 1, 30), (CX, 62), (CX, 78)]), 5.0, 0.12, 0.8)
    a = soft + b * 0.80
    a = a * (0.55 + 0.45 * m) - 0
    rng = np.random.default_rng(2)
    n = ndi.gaussian_filter(rng.normal(0, 1, a.shape), 0.55 * K)
    a = a * (1 + 0.10 * n / n.std())
    a += np.clip(trachea, 0, 1) * 0.10
    # the thin outline of the subject
    ed = np.clip(m - ndi.binary_erosion(m > 0.5, iterations=int(1.0 * K), border_value=1).astype(float), 0, 1)
    # the gap between arm and side only faintly: a bright spike there reads as a pulse
    yy, xx = (np.mgrid[0:m.shape[0], 0:m.shape[1]] + 0.5) / K
    gap = np.clip((yy - 84) / 14, 0, 1) * np.clip((np.abs(xx - CX) - 70) / 6, 0, 1) * np.clip((102 - np.abs(xx - CX)) / 6, 0, 1)
    ed = ndi.gaussian_filter(ed, 0.3 * K) * (1 - 0.68 * gap)
    a = np.maximum(a, ed * 0.72)
    a += 0.16 * ndi.gaussian_filter(ed, 2.2 * K)
    return np.clip(a, 0, 1)


def save(a, name):
    im = Image.new('RGBA', (a.shape[1], a.shape[0]), (255, 255, 255, 0))
    im.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')))
    im.save(os.path.join(OUT, name))


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    save(body(), 'scan_body.png')
    l, _ = lung(-1)
    r, _ = lung(1)
    save(np.maximum(l, r), 'scan_lungs.png')
