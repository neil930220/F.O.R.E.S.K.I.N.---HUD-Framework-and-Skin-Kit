"""Cut the B.O.N.E.R. X-ray figure (the owner's Gemini picture: grey bones in dark body parts, each part ringed by a white
outline, black around) into the six limb textures on one shared canvas, like the C.O.N.D.O.M. figure.
    python3 cut_xray.py <picture> <out dir> [preview.png]
The parts are the regions the white outline closes (connected areas of everything that is not outline), told apart by
where they sit: the top one is the head, the biggest the torso, then arms and legs by side and height. The picture's
left is the wearer's right (rarm / rleg), as in cut_limbs.py.
Out (256 x 512, white, DXT3, alpha = the drawing, so Icon Color= tints it):
  limb_<head|torso|larm|rarm|lleg|rleg>.dds  the part: bones nearly opaque, the dark body around them at about 45 percent,
                                             reaching a little under the outline so no gap shows between part and line
  limb_line.dds                              the white outlines
Prints each part's FillBox (top, bottom of the part as parts of the canvas height) for addon.ini, and with a third
argument writes a preview: the parts tinted at different conditions (full, 75, 50, 25, crippled) on a dark plate."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'prompt_icons'))
from slice import write_dds

W, H = 256, 512


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    rgb = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    lum = rgb.mean(axis=2)
    line_hard = lum > 0.8
    lab, n = ndi.label(~line_hard)
    regions = []
    for i in range(1, n + 1):
        m = lab == i
        size = int(m.sum())
        ys, xs = np.nonzero(m)
        if size < 5000 or xs.min() == 0 or ys.min() == 0:      # specks, and the background (it touches the edge)
            continue
        regions.append(dict(m=m, size=size, cx=xs.mean(), cy=ys.mean()))
    if len(regions) != 6:
        sys.exit('found %d closed parts, not 6 - the outline has a gap or a part is split' % len(regions))
    regions.sort(key=lambda r: r['cy'])
    head = regions[0]
    rest = regions[1:]
    torso = max(rest, key=lambda r: r['size'])
    rest = [r for r in rest if r is not torso]
    mid = torso['cx']
    arms = sorted(rest, key=lambda r: r['cy'])[:2]
    legs = sorted(rest, key=lambda r: r['cy'])[2:]
    parts = {'head': head, 'torso': torso,
             'rarm': min(arms, key=lambda r: r['cx']), 'larm': max(arms, key=lambda r: r['cx']),
             'rleg': min(legs, key=lambda r: r['cx']), 'lleg': max(legs, key=lambda r: r['cx'])}
    assert parts['rarm']['cx'] < mid < parts['larm']['cx'], 'arms not on both sides of the torso'

    # the canvas: the figure's box plus a margin, widened to 1 : 2
    line_soft = np.clip((lum - 0.55) / 0.35, 0, 1)
    ys, xs = np.nonzero(line_soft > 0.5)
    y0, y1 = ys.min() - 24, ys.max() + 24
    h = y1 - y0
    w = h // 2
    cx = (xs.min() + xs.max()) // 2
    x0 = cx - w // 2
    pad = max(0, -x0, -y0, x0 + w - lum.shape[1], y1 - lum.shape[0])
    if pad:
        lum = np.pad(lum, pad); line_soft = np.pad(line_soft, pad)
        for r in parts.values():
            r['m'] = np.pad(r['m'], pad)
        x0 += pad; y0 += pad; y1 += pad

    def crop(a):
        return a[y0:y0 + h, x0:x0 + w]

    def save(alpha, name):
        im = Image.fromarray((np.clip(crop(alpha), 0, 1) * 255).astype(np.uint8), 'L').resize((W, H), Image.LANCZOS)
        write_dds(os.path.join(out, name), im)
        return im

    bone = np.clip((lum - 0.10) / 0.30, 0, 1)
    ims = {}
    boxes = {}
    for name, r in parts.items():
        m = ndi.binary_dilation(r['m'], iterations=4).astype(np.float32)
        m = ndi.gaussian_filter(m, 1.0)
        alpha = m * (0.45 + 0.55 * bone)
        ims[name] = save(alpha, 'limb_%s.dds' % name)
        ys, _ = np.nonzero(crop(r['m']))
        boxes[name] = (ys.min() / h, ys.max() / h)
        print('%s: FillBox=%.3f,%.3f' % (name, boxes[name][0], boxes[name][1]))
    line = save(line_soft, 'limb_line.dds')

    if len(sys.argv) > 3:
        # preview: the parts at full, 75, 50, 25 percent and crippled, coloured like the addon (Shift style, HUD amber)
        cond = {'head': 1.0, 'torso': 0.75, 'larm': 0.5, 'rarm': 0.25, 'lleg': 0.0, 'rleg': 0.9}
        base, amber, danger = np.array([255, 182, 66]), np.array([205, 160, 30]), np.array([225, 60, 55])

        def blend(v):
            return danger + (amber - danger) * min(1, v * 2) if v < 0.5 else amber + (base - amber) * (v - 0.5) * 2

        S = 2
        plate = np.zeros((H * S, W * S, 3), np.float32) + np.array([18, 18, 20])
        for name, im in ims.items():
            a = np.asarray(im.resize((W * S, H * S), Image.LANCZOS), np.float32) / 255
            v = cond[name]
            col = blend(v)
            top, bot = boxes[name]
            level = bot - (bot - top) * v                         # the fill rises from the bottom
            rows = (np.arange(H * S) / (H * S))[:, None]
            a = a * np.where(rows >= level, 1.0, 0.30)            # FillDim 30
            plate = plate * (1 - a[..., None]) + col * a[..., None]
        a = np.asarray(line.resize((W * S, H * S), Image.LANCZOS), np.float32)[..., None] / 255 * 0.75
        plate = plate * (1 - a) + base * a
        Image.fromarray(plate.astype(np.uint8)).save(sys.argv[3])
        print('preview:', sys.argv[3], 'conditions', cond)


if __name__ == '__main__':
    main()
