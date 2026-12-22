"""The brown phenolic board with copper traces behind the LED bar (a picture for Blender)."""
import random
import sys

from PIL import Image, ImageDraw, ImageFilter
import numpy as np


def board(w, h, path, seed=4, scale=6, lane=None, cols=((3.2, 8.4), (42.6, 47.2, 50.0))):
    rnd = random.Random(seed)
    s = scale
    W, H = w * s, h * s
    base = Image.new('RGB', (W, H), (52, 34, 18))
    nz = np.random.default_rng(seed).normal(0, 1, (H // 4, W // 4))
    nz = np.asarray(Image.fromarray((nz * 40 + 128).clip(0, 255).astype('uint8')).resize((W, H), Image.BICUBIC)).astype(float) - 128
    a = np.asarray(base).astype(float) + nz[..., None] * 0.10
    # a woven grain
    yy, xx = np.mgrid[0:H, 0:W]
    a += (np.sin(xx * 0.9) * np.sin(yy * 0.9))[..., None] * 2.2
    im = Image.fromarray(a.clip(0, 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    cu, tin = (158, 78, 26), (168, 150, 116)

    def line(pts, wd=0.95, c=cu):
        p = [(x * s, y * s) for x, y in pts]
        d.line(p, fill=c, width=max(1, int(wd * s)), joint='curve')

    def pad(x, y, r=1.7, c=tin):
        d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=c)
        q = r * 0.42
        d.ellipse([(x - q) * s, (y - q) * s, (x + q) * s, (y + q) * s], fill=(16, 11, 7))
    for side in cols:
        n = len(side)
        for k, x in enumerate(side):
            y = rnd.uniform(4, 30)
            pts = [(x, y)]
            pad(x, y)
            cur = x
            while y < h - 14:
                y2 = min(h - 6, y + rnd.uniform(22, 90))
                pts.append((cur, y2))
                if rnd.random() < 0.30:
                    pad(cur, y2)
                    line(pts)
                    y2 += rnd.uniform(6, 14)
                    pts = [(cur, y2)]
                    pad(cur, y2)
                y = y2
            line(pts)
            pad(cur, min(h - 5, y))
        for _ in range(int(h / 70)):
            y = rnd.uniform(16, h - 16)
            a_, b_ = side[0], side[-1]
            line([(a_, y), (b_, y + (b_ - a_))], 1.0)
    if lane:
        x0, x1, ys = lane
        for y in ys:
            line([(cols[0][-1], y - 3), (x0, y)], 1.0)
            line([(x1, y), (cols[1][0], y + 3)], 1.0)
    im = im.filter(ImageFilter.GaussianBlur(s * 0.18)).resize((w * 4, h * 4), Image.LANCZOS)
    im.save(path)


if __name__ == '__main__':
    board(52, 468, sys.argv[1])
