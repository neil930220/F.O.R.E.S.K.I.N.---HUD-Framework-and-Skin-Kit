"""What lies over every tube: scan lines, the dark corners of the glass and the light of the room on it.

    python screens.py <out dir>"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import *        # noqa


def rrmask(w, h, r, ss=4):
    from PIL import ImageDraw
    im = Image.new('L', (w * ss, h * ss), 0)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * ss - 1, h * ss - 1], r * ss, fill=255)
    return np.asarray(im.resize((w, h), Image.BOX)).astype(float) / 255


def overlay(w, h, r, pitch=3, dark=0.30, gloss=0.16, seed=1):
    """black lines (alpha), a vignette and a soft window reflection, as one picture over the live parts"""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    u, v = (xx + 0.5) / w * 2 - 1, (yy + 0.5) / h * 2 - 1
    line = np.zeros((h, w))
    line[(yy.astype(int) % pitch) == pitch - 1] = dark
    if pitch >= 4:
        line[(yy.astype(int) % pitch) == pitch - 2] = dark * 0.45
    vig = np.clip((np.abs(u) ** 3.2 + np.abs(v) ** 3.2) ** (1 / 3.2), 0, 1.4)
    vig = np.clip((vig - 0.70) / 0.42, 0, 1) ** 1.7 * 0.80
    k = 1 - (1 - line) * (1 - vig)
    # the window: a bent bright field at the top left, its edge soft
    q = (u + 0.55) * 0.9 + (v + 0.62) * 1.25 + 0.16 * u * u
    g = np.clip(0.42 - q, 0, 1) ** 1.1
    g *= np.clip(1.15 - (np.abs(u) ** 5 + np.abs(v) ** 5), 0, 1)
    band = np.exp(-((u * 0.82 + v * 0.55 + 0.42) / 0.10) ** 2) * 0.35 * np.clip(1 - np.hypot(u + 0.45, v + 0.35) / 1.0, 0, 1)
    g = ndi.gaussian_filter(np.clip(g * 0.8 + band, 0, 1), 1.2) * gloss
    # a thin light line at the lower right rim of the glass
    d = ndi.distance_transform_edt(np.pad(rrmask(w, h, r) > 0.5, 1))[1:-1, 1:-1]
    rim = np.exp(-((d - 2.2) / 1.1) ** 2) * np.clip((u + v) * 0.55, 0, 1) * 0.22
    lite = np.clip(g + rim, 0, 1)
    a = 1 - (1 - k) * (1 - lite)
    rgb = np.where(a[..., None] > 0, (lite / np.maximum(a, 1e-4))[..., None] * np.array([232, 238, 236.]), 0)
    a = a * rrmask(w, h, r)
    return Image.fromarray(np.dstack([rgb, a * 255]).clip(0, 255).astype('uint8'), 'RGBA')


if __name__ == '__main__':
    out = sys.argv[1]
    x0, y0, x1, y1 = T_FACE_SCR
    overlay(x1 - x0, y1 - y0, 13, 3, 0.26, 0.17).save(os.path.join(out, 'glass_face.png'))
    x0, y0, x1, y1 = T_CHEST_SCR
    overlay(x1 - x0, y1 - y0, 16, 3, 0.26, 0.15).save(os.path.join(out, 'glass_chest.png'))
    x0, y0, x1, y1 = T_LCD
    overlay(x1 - x0 - 10, y1 - y0 - 8, 3, 3, 0.20, 0.20).save(os.path.join(out, 'glass_lcd.png'))
