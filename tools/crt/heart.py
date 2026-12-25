"""The heart of the chest scan (HP): a soft 3D shape, shaded like something the tube glows from inside.

    python heart.py <out dir>     scan_heart.png, 4 x (84 x 96 skin pixels)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from numba import njit
from PIL import Image
from scipy import ndimage as ndi

from sdf import *           # noqa

HW, HH = 84, 96             # skin pixels
HX, HY = 40.0, 52.0         # the origin of the shape in that picture
K = 4


@njit(**F)
def scene(x, y, z, P):
    # chambers
    d = cap(x, y, z, -1.0, -4.0, 0.0, 15.5, 27.0, 3.0, 21.0, 7.5)
    d = smin(d, ell(x, y, z, -8.0, 4.0, 8.0, 18.0, 20.0, 15.0), 9.0)
    d = smin(d, ell(x, y, z, 4.0, 14.0, 8.0, 16.0, 17.0, 13.0), 8.0)
    # the groove between them
    g = cap(x, y, z, 3.0, -14.0, 24.0, 17.0, 26.0, 16.0, 1.6, 1.0)
    d = smax(d, -g, 3.5)
    # auricles
    r = ell(x, y, z, -21.0, -13.0, 5.0, 10.0, 12.5, 11.0)
    d = smin(d, r, 5.0)
    l = ell(x, y, z, 17.5, -14.0, 3.0, 8.0, 6.5, 8.0)
    d = smin(d, l, 4.0)
    m = 1
    # aorta: up, over, down behind
    a = cap(x, y, z, -4.0, -14.0, 6.0, -6.5, -28.0, 6.0, 7.2, 7.0)
    a = smin(a, cap(x, y, z, -6.5, -28.0, 6.0, -1.0, -37.0, 4.0, 7.0, 6.8), 4.0)
    a = smin(a, cap(x, y, z, -1.0, -37.0, 4.0, 9.0, -37.5, 0.0, 6.8, 6.4), 4.0)
    a = smin(a, cap(x, y, z, 9.0, -37.5, 0.0, 16.5, -29.0, -6.0, 6.4, 6.0), 4.0)
    a = smin(a, cap(x, y, z, 16.5, -29.0, -6.0, 18.0, -8.0, -12.0, 6.0, 5.6), 4.0)
    a = smin(a, cap(x, y, z, -4.0, -39.0, 4.0, -7.0, -52.0, 4.0, 2.9, 2.6), 2.5)
    a = smin(a, cap(x, y, z, 2.0, -41.0, 3.0, 2.0, -53.0, 2.0, 2.5, 2.3), 2.5)
    a = smin(a, cap(x, y, z, 8.0, -41.0, 0.0, 12.0, -52.0, -1.0, 2.6, 2.4), 2.5)
    # pulmonary trunk in front of it
    p = cap(x, y, z, 5.0, -8.0, 15.0, 9.5, -23.0, 10.0, 7.0, 6.4)
    p = smin(p, cap(x, y, z, 9.5, -23.0, 10.0, 21.0, -27.0, 3.0, 5.6, 4.2), 3.5)
    p = smin(p, cap(x, y, z, 21.0, -27.0, 3.0, 31.0, -25.0, -2.0, 4.0, 3.2), 2.5)
    # great veins
    v = cap(x, y, z, -19.5, -51.0, 0.0, -19.5, -18.0, 2.0, 4.8, 5.2)
    v = smin(v, cap(x, y, z, -15.0, 8.0, -6.0, -15.0, 26.0, -8.0, 5.0, 4.0), 3.0)
    q = cap(x, y, z, -21.0, -20.0, -4.0, -32.0, -23.0, -4.0, 3.2, 2.8)
    dd = d
    if a < dd - 0.2:
        m = 2
    dd = smin(dd, a, 2.0)
    if p < dd - 0.2:
        m = 3
    dd = smin(dd, p, 1.6)
    if v < dd - 0.2:
        m = 4
    dd = smin(dd, v, 2.0)
    if q < dd - 0.2:
        m = 3
    dd = smin(dd, q, 1.6)
    return dd, m


def coronary(X, Y):
    """arteries on the front, as distance fields in x / y"""
    from scan import cr
    lines = [([(3, -13), (6, -4), (9, 6), (13, 17), (17, 29)], 1.15), ([(6, -4), (14, 0), (21, 8), (24, 17)], 0.8), ([(9, 6), (16, 12), (20, 21)], 0.6),
             ([(-3, -14), (-13, -8), (-19, 2), (-17, 14), (-8, 24), (4, 30)], 1.0), ([(-19, 2), (-10, 6), (-2, 14)], 0.65), ([(-17, 14), (-9, 14), (-3, 21)], 0.55),
             ([(8, 3), (2, 6), (-1, 12)], 0.5)]
    out = np.zeros_like(X)
    for pts, r in lines:
        c = cr(pts, 10)
        d = np.full_like(X, 1e9)
        for q in range(len(c) - 1):
            ax, ay = c[q]
            bx, by = c[q + 1]
            dx, dy = bx - ax, by - ay
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(X - ax - t * dx, Y - ay - t * dy))
        out = np.maximum(out, np.clip(1.3 - d / (r * 0.62), 0, 1))
    return out


def picture():
    go, sh = marcher(scene)
    ss = 2
    w, h = HW * K * ss, HH * K * ss
    s = 1.0 / (K * ss)
    P = np.zeros(1)
    dep, mat, nor, ao, pos = go(P, w, h, -HX, -HY, s, s, 40.0, -30.0, 0.0, 160, 1.6)
    hit = mat > 0
    L = np.array([-0.50, -0.62, 0.60])
    L /= np.linalg.norm(L)
    dif = np.clip((nor * L).sum(-1), 0, 1)
    fres = (1 - np.clip(nor[..., 2], 0, 1)) ** 2.2
    Hh = L + np.array([0, 0, 1.0])
    Hh /= np.linalg.norm(Hh)
    spec = np.clip((nor * Hh).sum(-1), 0, 1) ** 38
    base = np.zeros(mat.shape + (3,))
    cols = {1: (214, 36, 30), 2: (240, 74, 52), 3: (170, 40, 50), 4: (128, 40, 58)}
    for m, c in cols.items():
        base[mat == m] = c
    X, Y = pos[..., 0], pos[..., 1]
    rng = np.random.default_rng(4)
    n = ndi.gaussian_filter(rng.normal(0, 1, mat.shape), 2.2 * K * ss)
    n /= n.std()
    fib = np.sin((X * 0.75 + Y * 1.15) * 2.4 + n * 1.2) * 0.06
    muscle = (mat == 1)
    lum = 0.20 + 0.72 * dif + 0.10 * n * 0.5
    lum = lum * (0.30 + 0.70 * ao)
    lum = lum * (1 + fib * muscle)
    col = base * lum[..., None]
    col += np.array([255, 96, 70]) * (0.75 * fres * (0.35 + 0.65 * ao))[..., None]
    cor = coronary(X, Y) * muscle * np.clip(nor[..., 2] * 1.6, 0, 1)
    col = col * (1 - 0.72 * cor[..., None]) + np.array([255, 176, 128]) * (0.72 * cor * (0.45 + 0.6 * dif))[..., None]
    col += np.array([255, 226, 206]) * (spec * 0.75)[..., None]
    a = hit.astype(float)
    pm = np.dstack([col.clip(0, 255) * a[..., None], a * 255])
    pm = pm.reshape(h // ss, ss, w // ss, ss, 4).mean((1, 3))
    a = pm[..., 3:4] / 255
    rgb = np.where(a > 0.003, pm[..., :3] / np.maximum(a, 0.003), 0)
    return np.dstack([rgb, a[..., 0] * 255])


if __name__ == '__main__':
    out = sys.argv[1]
    im = picture()
    Image.fromarray(im.clip(0, 255).astype('uint8'), 'RGBA').save(os.path.join(out, 'scan_heart.png'))
