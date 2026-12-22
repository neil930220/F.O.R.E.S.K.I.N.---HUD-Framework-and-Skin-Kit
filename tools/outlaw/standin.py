"""A made-up world map to test and to show the round map with when the game's own pictures are not at hand (they are never in this
repository). Grey, 2048 x 2048, roads, a river, hills. Goes into a throw-away mod folder, never into the skin.

    python standin.py <folder>          -> <folder>/textures/interface/worldmap/standin.dds"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

import dds
from ink import noise

N = 2048


def draw():
    h = noise(N, N, 420, 1, 6) + 0.45 * np.abs(noise(N, N, 160, 2, 5))
    gy, gx = np.gradient(ndi.gaussian_filter(h, 1.6))
    lit = np.clip((-gx - gy) * 16, -1, 1)
    g = 62 + 9 * h + 17 * lit
    lines = np.abs(((h * 3.2) % 1) - 0.5)
    g = np.where(lines < 0.030, g - 9, g)
    water = ndi.gaussian_filter((np.abs(np.arange(N)[None, :] - (1500 + 130 * np.sin(np.arange(N) / 210) + 40 * np.sin(np.arange(N) / 61))[:, None]) < 34).astype(float), 3)
    g = g * (1 - water) + 30 * water
    im = Image.new('L', (N, N), 0)
    d = ImageDraw.Draw(im)
    r = np.random.default_rng(9)
    pts = r.uniform(260, N - 260, (26, 2))
    pts[0] = (1012, 1020)

    def road(a, b, w):
        n = 60
        t = np.linspace(0, 1, n)[:, None]
        nrm = np.array([-(b - a)[1], (b - a)[0]])
        wob = (np.sin(t * np.pi) * (0.13 * np.sin(t * 5 + a[0]) + 0.05 * np.sin(t * 17 + b[1])))
        p = a + (b - a) * t + nrm * wob
        d.line([tuple(q) for q in p], fill=255, width=w, joint='curve')
    for i in range(len(pts)):
        o = np.argsort(np.hypot(*(pts - pts[i]).T))
        for j in o[1:3 + (i == 0)]:
            road(pts[i], pts[j], 9 if i % 3 == 0 else 5)
    for p in pts:
        for _ in range(9):
            q = p + r.normal(0, 26, 2)
            s = r.uniform(4, 10)
            d.rectangle([q[0] - s, q[1] - s * 0.6, q[0] + s, q[1] + s * 0.6], fill=190)
    m = ndi.gaussian_filter(np.asarray(im).astype(float) / 255, 0.8)
    g = g * (1 - m) + 168 * m
    return Image.fromarray(np.dstack([np.repeat(g[..., None], 3, 2), np.full((N, N), 255.0)]).clip(0, 255).astype('uint8'), 'RGBA')


if __name__ == '__main__':
    from make_sheets import write_dds
    p = os.path.join(sys.argv[1], 'textures', 'interface', 'worldmap', 'standin.dds')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    w, h, data = dds.encode(draw())
    write_dds(p, w, h, b'DXT5', data)
