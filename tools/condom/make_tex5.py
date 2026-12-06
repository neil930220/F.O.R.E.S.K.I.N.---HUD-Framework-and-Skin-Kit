"""C.O.N.D.O.M. panel frames (Pip-Boy style thin lines): frame_l_open / frame_l_closed.dds (the left panel, 300 x 490 -
title gap at the top middle, a line between the numbers and the figure at 144) and frame_r_open / frame_r_closed.dds
(the right panel, 300 x 206, wider title gap). Open = only the corners down the sides and along the bottom. Drawn at
2x (lines 3 px -> 1.5 px on the HUD). loadbox.dds / loadboxv.dds: a 1 px outline 2 px off the overload stripes with
[ ] at both ends (296 x 20 round the 272 x 8 bar, 424 x 20 round the Visor's 400 x 8). White, alpha = shape, DXT5.
    python3 make_tex5.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def save(mask, name):
    o = Image.new('RGBA', mask.size, (255, 255, 255, 0)); o.putalpha(mask)
    o.save(os.path.join(out, name), pixel_format='DXT5')
def frame(w, h, gap, sep, closed, name, K=2, t=3, corner=40):
    W, H = w * K, h * K
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    g0, g1 = (w / 2 - gap / 2) * K, (w / 2 + gap / 2) * K
    d.rectangle([0, 0, g0, t - 1], fill=255); d.rectangle([g1, 0, W - 1, t - 1], fill=255)       # top, broken by the title
    c = corner * K
    if closed:
        d.rectangle([0, 0, t - 1, H - 1], fill=255); d.rectangle([W - t, 0, W - 1, H - 1], fill=255)
        d.rectangle([0, H - t, W - 1, H - 1], fill=255)
    else:
        for y0, y1 in ((0, c), (H - c, H - 1)):
            d.rectangle([0, y0, t - 1, y1], fill=255); d.rectangle([W - t, y0, W - 1, y1], fill=255)
        d.rectangle([0, H - t, c, H - 1], fill=255); d.rectangle([W - c, H - t, W - 1, H - 1], fill=255)
    if sep:
        d.rectangle([10 * K, sep * K, W - 10 * K, sep * K + 1], fill=150)
    save(m, name)
for closed in (0, 1):
    k = 'closed' if closed else 'open'
    frame(300, 490, 150, 144, closed, f'frame_l_{k}.dds')
    frame(300, 206, 196, 0, closed, f'frame_r_{k}.dds')
def box(w, h, inner_w, name, K=4):
    W, H = w * K, h * K
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    bx0 = (w - inner_w) / 2 * K; bx1 = W - bx0
    d.rectangle([bx0 - 2 * K, 4 * K, bx1 + 2 * K, 16 * K - 1], outline=255, width=K)     # 1 px outline, 2 px off the bar
    for x in (0, W - 5 * K):    # [ and ]
        d.rectangle([x, 0, x + 5 * K - 1, H - 1], outline=255, width=K)
        if x == 0: d.rectangle([x + K, K, x + 5 * K - 1, H - 1 - K], fill=0)
        else: d.rectangle([x, K, x + 4 * K - 1, H - 1 - K], fill=0)
    save(m, name)
box(296, 20, 272, 'loadbox.dds')
box(424, 20, 400, 'loadboxv.dds')
print('ok')
