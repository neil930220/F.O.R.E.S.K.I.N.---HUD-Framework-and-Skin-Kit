"""0.49 GEAR slot ghost icons from Bald's own pictures (img/gear slot/, Gemini, 2026-12-25).

The sources are light line drawings with a dark fill on pure black JPEG. Each becomes a white picture whose alpha is
the luminance (levels: black point BLACK -> 0, the picture's own 99.7th percentile -> 255), cropped to the drawing,
scaled with LANCZOS so the longer side fills FILL of the canvas, centred. The lines are thickened before the scale so
that every icon ends with about LINE px lines on its canvas (the sources differ in size and stroke).
The figure (gear_wanderer) is a flat light shape: alpha from the luminance, RGB the old figure's grey, 680x1000 with the
figure as high as the old one (y 7..975), centred.
Run: python3 gearicons.py "<folder>" ["<folder>" ...]  (then make.py). The sources are only read. 0.49 used
img/gear slot/ and HSF_dev_attic/incoming/ovum-gear49-src/ (Bald's two later pictures, 12-25 23:28).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
BLACK = 10.0
FILL = 0.88
LINE = 2.2   # line width wanted on the canvas, px (the old armor and knife pictograms have about 4)

# source file name -> (icon, canvas). Mapped by what each picture shows.
MAP = {
    'Gemini_Generated_Image_1f8f1a822ea4ff8f.jpeg': ('head', (128, 128)),       # combat helmet
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(8).jpeg': ('eyes', (128, 128)),    # goggles
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(7).jpeg': ('mask', (128, 128)),    # gas mask
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(6).jpeg': ('rig', (128, 128)),     # chest rig, three pouches
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(5).jpeg': ('gloves', (128, 128)),  # glove
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(4).jpeg': ('neck', (128, 128)),    # scarf
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(3).jpeg': ('pack', (128, 128)),    # backpack
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(2).jpeg': ('pistol', (128, 128)),  # pistol
    'Gemini_Generated_Image_1f8f1a822ea4ff8f(1).jpeg': ('longgun', (384, 128)), # rifle
    'b936a661-Gemini_Generated_Image_1f8f1a822ea4ff8f9.jpeg': ('armor', (128, 128)),  # plate vest, no pouches
    'ce162f89-Gemini_Generated_Image_7c187fa0b5e7fc35.jpeg': ('melee', (384, 128), 4.8),  # combat knife (12-26 00:11); drawn at 0.375 of its file, so thicker lines
}
FIGURE = '35542943-Gemini_Generated_Image_7bdf0b456ea660981.jpeg'   # standing man with a rifle
FIGURE_RGB = (198, 196, 193)
FIGURE_TOP, FIGURE_BOTTOM = 7, 975


def line_width(mask):
    """Mean stroke width of a mask: area / half the outline length."""
    edge = mask & ~ndimage.binary_erosion(mask)
    return 2.0 * mask.sum() / max(1, edge.sum())


def convert(path, canvas, line=LINE):
    lum = np.asarray(Image.open(path).convert('L')).astype(np.float32)
    white = float(np.percentile(lum[lum > BLACK], 99.7))
    lines = lum > 0.55 * white
    ys, xs = np.where(lum > BLACK + 2)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cw, ch = canvas
    scale = min(cw * FILL / (x1 - x0), ch * FILL / (y1 - y0))
    w0 = line_width(lines[y0:y1, x0:x1])
    grow = int(round((line / scale - w0) / 2.0))
    if grow > 0:
        lum = ndimage.grey_dilation(lum, size=(2 * grow + 1, 2 * grow + 1))
        h, w = lum.shape
        x0, y0, x1, y1 = max(0, x0 - grow), max(0, y0 - grow), min(w, x1 + grow), min(h, y1 + grow)
        scale = min(cw * FILL / (x1 - x0), ch * FILL / (y1 - y0))
    a = np.clip((lum - BLACK) / (white - BLACK), 0.0, 1.0) * 255.0
    crop = Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8), 'L')
    nw, nh = max(1, round((x1 - x0) * scale)), max(1, round((y1 - y0) * scale))
    crop = crop.resize((nw, nh), Image.LANCZOS)
    alpha = Image.new('L', canvas, 0)
    alpha.paste(crop, ((cw - nw) // 2, (ch - nh) // 2))
    out = Image.new('RGBA', canvas, (255, 255, 255, 0))
    out.putalpha(alpha)
    return out, w0 * scale, max(grow, 0) * 2 * scale + w0 * scale


def find(dirs, name):
    for d in dirs:
        if os.path.isfile(os.path.join(d, name)):
            return os.path.join(d, name)
    return None


def figure(path):
    lum = np.asarray(Image.open(path).convert('L')).astype(np.float32)
    white = float(np.median(lum[lum > 60]))
    ys, xs = np.where(lum > BLACK + 2)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    a = np.clip((lum - BLACK) / (white - BLACK), 0.0, 1.0) * 255.0
    crop = Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8), 'L')
    nh = FIGURE_BOTTOM - FIGURE_TOP
    # gear_A.py draws the 680 x 1000 canvas at 368 x 569: 0.951 as wide as its shape, so the canvas is made wider
    wide = (680.0 / 1000.0) / (368.0 / 569.0)
    nw = round((x1 - x0) * nh / (y1 - y0) * wide)
    crop = crop.resize((nw, nh), Image.LANCZOS)
    # the legs (lower 40 %, no rifle) centred on the canvas, as in the old figure (its legs at x 340)
    c = np.asarray(crop).astype(np.float32)[int(nh * 0.6):]
    legs = float((c.sum(0) * np.arange(nw)).sum() / c.sum())
    alpha = Image.new('L', (680, 1000), 0)
    alpha.paste(crop, (round(340 - legs), FIGURE_TOP))
    out = Image.new('RGBA', (680, 1000), FIGURE_RGB + (0,))
    out.putalpha(alpha)
    return out


def main():
    dirs = sys.argv[1:]
    p = find(dirs, FIGURE)
    if p:
        figure(p).save(os.path.join(HERE, 'art', 'gear_wanderer.png'))
        print('wanderer (680, 1000)')
    for name, entry in MAP.items():
        icon, canvas = entry[0], entry[1]
        p = find(dirs, name)
        if not p:
            print('%-8s not found, old picture kept' % icon)
            continue
        out, before, after = convert(p, canvas, *entry[2:])
        dst = os.path.join(HERE, 'art', 'gear_ico_%s.png' % icon)
        out.save(dst)
        print('%-8s %s  line %.2f -> %.2f px' % (icon, canvas, before, after))


if __name__ == '__main__':
    main()
