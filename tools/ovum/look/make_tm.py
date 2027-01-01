#!/usr/bin/env python3
"""O.V.U.M. 0.54 art: the TASKS mini map's plates and the MAP header's contour lines (all drawn here, nothing copied).
usage: python3 make_tm.py   -> tm_terrain.dds in the mod, art/tab_seam mp_arrow tm_contour tm_shade tm_edge tm_edge_e tm_edge_n tm_edge_s tm_glow tm_dot tm_rings mp_contour .png"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import healthfig  # noqa: E402
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'ovum', 'textures', 'FORESKIN',
                   'Addons', 'OVUM')
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art')


def save(name, alpha):
    a = (np.clip(alpha, 0, 1) * 255 + .5).astype(np.uint8)
    Image.merge('RGBA', [Image.new('L', a.shape[::-1], 255)] * 3 + [Image.fromarray(a)]).save(os.path.join(ART, name + '.png'))


def contours(w, h, seed, steps=13, octaves=((5, 1), (11, .45), (24, .16))):
    rng = np.random.default_rng(seed)
    z = np.zeros((h, w), np.float32)
    for n, k in octaves:
        t = Image.fromarray(rng.random((max(3, n * h // w + 2), n + 2)).astype(np.float32))
        z += np.asarray(t.resize((w, h), Image.BICUBIC)) * k
    v = z * steps
    gy, gx = np.gradient(v)
    return np.clip(1.25 - np.abs(v - np.round(v)) / (np.hypot(gx, gy) + 1e-4), 0, 1)


def radial(n):
    y, x = np.mgrid[0:n, 0:n] - (n - 1) / 2
    return np.hypot(x, y) / (n / 2)


def pointer(n=144, s=4):
    """the player's arrow, pointing up, its turning point in the middle"""
    im = Image.new('RGBA', (n * s, n * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def kite(tip, side, foot, notch, wing, col):
        m = n / 2
        d.polygon([(m * s, tip * s), ((m + side) * s, foot * s), (m * s, notch * s), ((m - side) * s, foot * s)], fill=col)
    kite(12, 46, 128, 104, 0, (6, 14, 16, 240))
    kite(24, 36, 118, 95, 0, (118, 226, 236, 255))
    d.polygon([(n / 2 * s, 24 * s), (n / 2 * s, 95 * s), ((n / 2 - 36) * s, 118 * s)], fill=(236, 252, 253, 255))
    im.resize((n, n), Image.LANCZOS).save(os.path.join(ART, 'mp_arrow.png'))


def seam():
    """the line between two tabs: 27 x 42 units, 4 px a unit; it leaves the picture at the top and the foot"""
    y, x = np.mgrid[0:168, 0:108] / 4.0 + .125
    mid = 3 + (y - 2) * 21 / 40
    save('tab_seam', (.65 - np.abs(x - mid) * .885) * 4 + .5)


def main():
    pointer()
    seam()
    # contour lines for a whole world map, laid on the map picture (4 MB, DXT5, straight into the mod's folder)
    t = contours(2048, 2048, 21, 17, ((8, 1), (17, .45), (37, .16))) * .5
    healthfig.write_dxt5(os.path.join(TEX, 'tm_terrain.dds'), (t * 255 + .5).astype(np.uint8))
    c = contours(1568, 524, 5) * .5
    c[:, 88::116] = np.maximum(c[:, 88::116], .12)      # a thin square grid
    c[29::116, :] = np.maximum(c[29::116, :], .12)
    save('tm_contour', c)
    m = contours(812, 212, 9) * np.linspace(0, 1, 812)[None, :] ** 1.4
    save('mp_contour', m)
    x = np.linspace(0, 1, 1024)
    k = np.clip((x - .20) / .27, 0, 1)
    k = k * k * (3 - 2 * k)
    a = np.repeat(((1 - k) * .95)[None, :], 16, 0)
    im = Image.fromarray((a * 255 + .5).astype(np.uint8))
    Image.merge('RGBA', [Image.new('L', im.size, v) for v in (7, 10, 11)] + [im]).save(os.path.join(ART, 'tm_shade.png'))
    x = np.linspace(0, 1, 260)
    e = (1 - x * x * (3 - 2 * x)) ** .8
    save('tm_edge', np.repeat(e[None, :], 8, 0))
    # 0.55 (coordinator 12-29): the same fade for the world's east, north and south edges (the map pictures draw
    # their frame and ticks on all four sides)
    save('tm_edge_e', np.repeat(e[None, ::-1], 8, 0))
    save('tm_edge_n', np.repeat(e[:, None], 8, 1))
    save('tm_edge_s', np.repeat(e[::-1, None], 8, 1))
    r = radial(256)
    g = np.exp(-(r / .42) ** 2) - np.exp(-(1 / .42) ** 2)
    save('tm_glow', np.clip(g, 0, 1) * .30)
    r = radial(32) * 16
    save('tm_dot', np.clip(15 - r, 0, 1))
    r = radial(240) * 60                                # px of the 80 unit tile at 1440p
    save('tm_rings', np.clip(1.25 - np.abs(r - 34), 0, 1) * .5 + np.clip(1.25 - np.abs(r - 56), 0, 1) * .24)


if __name__ == '__main__':
    main()
