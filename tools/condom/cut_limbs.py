"""Cut the C.O.N.D.O.M. limb figure out of a flat-colour picture (Gemini): one colour per part on black.
    python3 cut_limbs.py <picture> <out dir> [W H]     (default 256 x 512)
Colours (by hue, shaded parts count too): red = head, green = torso, yellow = right arm (viewer's left),
blue = left arm (viewer's right), cyan = right leg (viewer's left), magenta = left leg (viewer's right).
Out: limb_head / limb_torso / limb_larm / limb_rarm / limb_lleg / limb_rleg .dds (white, alpha = the part, a hair
smaller so the outline shows between them, baked at 45 % alpha) and limb_line.dds (the outline of every part, white), DXT5,
plus preview.png. All share one canvas, so in game they are Icons of the same Size at the same place.
"""
import sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, out = sys.argv[1], sys.argv[2]
W, H = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (256, 512)
os.makedirs(out, exist_ok=True)

rgb = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
# hue in degrees
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
d = np.where(mx - mn < 1e-6, 1e-6, mx - mn)
hue = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
sat = (mx - mn) / np.maximum(mx, 1e-6)
fg = (mx > 0.22) & (sat > 0.45)

parts = [('head', 0), ('rarm', 60), ('torso', 120), ('rleg', 180), ('larm', 240), ('lleg', 300)]
labels = np.zeros(mx.shape, np.int32)
best = np.full(mx.shape, 999.0)
for i, (name, h0) in enumerate(parts, 1):
    dh = np.abs((hue - h0 + 180) % 360 - 180)
    take = fg & (dh < best) & (dh < 30)
    labels[take] = i
    best = np.where(take, dh, best)

# clean every part: fill small holes, drop specks, keep detail gaps (knee lines) wider than a few px
masks = []
for i in range(1, 7):
    m = labels == i
    m = ndi.binary_opening(m, iterations=2)
    m = ndi.binary_closing(m, iterations=2)
    lab, n = ndi.label(m)
    if n > 1:
        sizes = ndi.sum(m, lab, range(1, n + 1))
        keep = np.isin(lab, [k + 1 for k, s in enumerate(sizes) if s > 400])
        m = keep
    masks.append(m)

union = np.any(masks, axis=0)
ys, xs = np.nonzero(union)
y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
pad = 12
y0, x0 = max(0, y0 - pad), max(0, x0 - pad)
y1, x1 = min(union.shape[0] - 1, y1 + pad), min(union.shape[1] - 1, x1 + pad)
bw, bh = x1 - x0 + 1, y1 - y0 + 1
# fit into W x H keeping the aspect, centred
scale = min(W / bw, H / bh)
fw, fh = int(round(bw * scale)), int(round(bh * scale))
ox, oy = (W - fw) // 2, (H - fh) // 2


def place(mask_f):
    """float mask (0..1) of the cropped area -> W x H alpha."""
    im = Image.fromarray((mask_f[y0:y1 + 1, x0:x1 + 1] * 255).astype(np.uint8), 'L').resize((fw, fh), Image.LANCZOS)
    canvas = Image.new('L', (W, H), 0)
    canvas.paste(im, (ox, oy))
    return canvas


def save(alpha, name):
    im = Image.new('RGBA', (W, H), (255, 255, 255, 0))
    im.putalpha(alpha)
    im.save(os.path.join(out, name + '.dds'), pixel_format='DXT5')
    return im


# outline: the edge of every part (and of the holes in it), about 6 px wide in the 512 canvas (2 px on the HUD at
# 180 px tall); the fills are baked at FILL alpha so a tinted Icon is see-through and the outline stands out
FILL = 0.45
lw = max(2, int(round(6 / scale)))
line = np.zeros(union.shape, bool)
fills = []
for m in masks:
    inner = ndi.binary_erosion(m, iterations=lw)
    line |= m & ~inner
    fills.append(ndi.binary_erosion(m, iterations=lw // 2 + 1))
line_a = save(place(line.astype(np.float32)), 'limb_line')
out_names = {'head': 'limb_head', 'torso': 'limb_torso', 'rarm': 'limb_rarm', 'larm': 'limb_larm',
             'rleg': 'limb_rleg', 'lleg': 'limb_lleg'}
fill_imgs = {}
for (name, _), f in zip(parts, fills):
    fill_imgs[name] = save(place(f.astype(np.float32) * FILL), out_names[name])

# preview: phosphor green, right leg crippled (red), left arm hurt (amber)
prev = Image.new('RGBA', (W * 2, H), (10, 18, 12, 255))
cols = {'rleg': (225, 60, 55), 'larm': (205, 160, 30)}
for name, im in fill_imgs.items():
    c = cols.get(name, (110, 255, 150))
    a = np.asarray(im)[..., 3].astype(np.float32)
    layer = Image.new('RGBA', (W, H), c + (255,))
    layer.putalpha(Image.fromarray(a.astype(np.uint8)))
    prev.alpha_composite(layer, (0, 0))
    prev.alpha_composite(layer, (W, 0))
ln = Image.new('RGBA', (W, H), (110, 255, 150, 255))
ln.putalpha(line_a.getchannel('A'))
prev.alpha_composite(ln, (W, 0))
prev.save(os.path.join(out, 'preview.png'))
print('figure box', bw, 'x', bh, '-> ', fw, 'x', fh, 'at', ox, oy, 'line px', lw,
      'parts', [int(m.sum()) for m in masks])
