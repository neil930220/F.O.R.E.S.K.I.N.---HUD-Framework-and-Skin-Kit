"""Cut a line-art B.O.N.E.R. figure (the owner's Gemini "Operator" picture, 2026-12-11: white line art on black, the six
parts drawn apart with black gaps between them, lots of detail lines inside) into the six limb textures, like cut_xray.py.
    python3 cut_outline.py <picture> <out dir> [preview.png]
Unlike the X-ray, the parts are not the regions the lines close (the detail lines close hundreds): each part is one
connected drawing (anything not black), filled inside its outer outline. Head and torso may touch (hair over the
shoulders): then the touching blob is split by growing from the top (head) and from the chest (torso) at the same speed,
so a strand of hair goes to the part it hangs from. The picture's left is the wearer's right (rarm / rleg).
Out (256 x 512, white, DXT3, alpha = the drawing, so Icon Color= tints it):
  limb_<part>.dds  the part filled: lines nearly opaque, the inside at about 40 percent
  limb_line.dds    each part's outer outline (turns red when a part is crippled)
Prints each part's FillBox; with a third argument writes a preview (full, 75, 50, 25, crippled), as cut_xray.py."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'prompt_icons'))
from slice import write_dds

W, H = 256, 512
BLACK = 8          # the background (JPEG black is 0..3)


def split_head(blob):
    """blob = head and torso touching: grow the top 12 % (head) and the rows from 45 % down (torso) through the blob
    at the same speed; each pixel goes to the one that reaches it first"""
    ys, _ = np.nonzero(blob)
    top, bot = ys.min(), ys.max()
    rows = np.arange(blob.shape[0])[:, None]
    ys, xs = np.nonzero(blob)
    sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    b = blob[sl]
    r = rows[sl[0]]
    a = b & (r < top + (bot - top) * 0.12)
    t = b & (r > top + (bot - top) * 0.45)
    cross = np.ones((3, 3), bool)
    while True:        # one step each, at the same time (a pixel both reach in the same step stays the head's)
        na = ndi.binary_dilation(a, cross) & b & ~t
        nt = ndi.binary_dilation(t, cross) & b & ~na
        if (na == a).all() and (nt == t).all():
            break
        a, t = na, nt
    lab = np.zeros(blob.shape, np.int8)
    lab[sl][a] = 1
    lab[sl][t] = 2
    return blob & (lab == 1), blob & (lab == 2)


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    rgb = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
    mx = rgb.max(axis=2)
    lum = mx / 255
    drawn = ndi.binary_opening(mx > BLACK, iterations=1)
    lab, n = ndi.label(drawn)
    sizes = ndi.sum(np.ones_like(mx), lab, range(1, n + 1))
    order = np.argsort(sizes)[::-1]
    blobs = [lab == i + 1 for i in order if sizes[i] > drawn.sum() * 0.01]
    info = lambda m: (np.nonzero(m)[1].mean(), np.nonzero(m)[0].mean(), int(m.sum()))
    if len(blobs) == 5:
        head, torso = split_head(blobs[0])          # the biggest is head + torso
        rest = blobs[1:]
    elif len(blobs) == 6:
        bs = sorted(blobs, key=lambda m: info(m)[1])
        head = bs[0]
        torso = max(bs[1:], key=lambda m: info(m)[2])
        rest = [m for m in bs[1:] if m is not torso]
    else:
        sys.exit('found %d parts, not 5 or 6' % len(blobs))
    rest.sort(key=lambda m: info(m)[1])
    arms, legs = rest[:2], rest[2:]
    side = lambda pair: (min(pair, key=lambda m: info(m)[0]), max(pair, key=lambda m: info(m)[0]))
    rarm, larm = side(arms)
    rleg, lleg = side(legs)
    raw = {'head': head, 'torso': torso, 'rarm': rarm, 'larm': larm, 'rleg': rleg, 'lleg': lleg}
    # filled inside the outer outline (a closing first, so a hair-thin gap in the outline does not leak)
    parts = {k: ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)) | m for k, m in raw.items()}
    for k in ('head', 'torso'):        # the split leaves the strands in front of the torso: keep each part whole
        parts[k] = ndi.binary_fill_holes(parts[k])
    parts['torso'] &= ~parts['head']   # hair over the shoulders stays the head's

    every = np.zeros_like(drawn)
    for m in parts.values():
        every |= m
    ys, xs = np.nonzero(every)
    y0, y1 = ys.min() - 24, ys.max() + 24
    h = y1 - y0
    w = h // 2
    cx = (xs.min() + xs.max()) // 2
    x0 = cx - w // 2
    pad = max(0, -x0, -y0, x0 + w - lum.shape[1], y1 - lum.shape[0])
    if pad:
        lum = np.pad(lum, pad)
        parts = {k: np.pad(m, pad) for k, m in parts.items()}
        x0 += pad; y0 += pad; y1 += pad

    def crop(a):
        return a[y0:y0 + h, x0:x0 + w]

    def save(alpha, name):
        im = Image.fromarray((np.clip(crop(alpha), 0, 1) * 255).astype(np.uint8), 'L').resize((W, H), Image.LANCZOS)
        write_dds(os.path.join(out, name), im)
        return im

    ink = np.clip((lum - 0.10) / 0.50, 0, 1)        # the detail lines (light grey .. white)
    ims, boxes = {}, {}
    ring = np.zeros(lum.shape, np.float32)
    k = max(2, h // 700)                              # outline width in source pixels (~1.5 px on the canvas)
    for name, m in parts.items():
        mf = ndi.gaussian_filter(m.astype(np.float32), 1.0)
        ims[name] = save(mf * (0.40 + 0.60 * ink), 'limb_%s.dds' % name)
        edge = m & ~ndi.binary_erosion(m, iterations=k * 2)
        ring = np.maximum(ring, ndi.gaussian_filter(edge.astype(np.float32), 1.0) * 1.4)
        yy, _ = np.nonzero(crop(m))
        boxes[name] = (yy.min() / h, yy.max() / h)
        print('%s: FillBox=%.3f,%.3f' % (name, boxes[name][0], boxes[name][1]))
    line = save(np.clip(ring, 0, 1), 'limb_line.dds')

    if len(sys.argv) > 3:
        cond = {'head': 1.0, 'torso': 0.75, 'larm': 0.5, 'rarm': 0.25, 'lleg': 0.0, 'rleg': 0.9}
        base, amber, danger = np.array([255, 182, 66]), np.array([205, 160, 30]), np.array([225, 60, 55])

        def blend(v):
            return danger + (amber - danger) * min(1, v * 2) if v < 0.5 else amber + (base - amber) * (v - 0.5) * 2

        S = 2
        plate = np.zeros((H * S, W * S, 3), np.float32) + np.array([18, 18, 20])
        for name, im in ims.items():
            a = np.asarray(im.resize((W * S, H * S), Image.LANCZOS), np.float32) / 255
            v = cond[name]
            top, bot = boxes[name]
            level = bot - (bot - top) * v
            rows = (np.arange(H * S) / (H * S))[:, None]
            a = a * np.where(rows >= level, 1.0, 0.30)
            plate = plate * (1 - a[..., None]) + blend(v) * a[..., None]
        a = np.asarray(line.resize((W * S, H * S), Image.LANCZOS), np.float32)[..., None] / 255 * 0.75
        plate = plate * (1 - a) + base * a
        Image.fromarray(plate.astype(np.uint8)).save(sys.argv[3])
        print('preview:', sys.argv[3], 'conditions', cond)


if __name__ == '__main__':
    main()
