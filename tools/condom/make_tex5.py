"""C.O.N.D.O.M. panel frames (Pip-Boy style thin lines): frame_l_open / frame_l_closed.dds (the left panel, 300 x 490 -
title gap at the top middle, a line between the numbers and the figure at 144) and frame_r_open / frame_r_closed.dds
(the right panel, 300 x 206, wider title gap), frame_v_open / frame_v_closed.dds (the Visor's ordnance box, 340 x
116, 24 px corners). Open = only the corners down the sides and along the bottom. Drawn at
2x (lines 3 px -> 1.5 px on the HUD). loadbox.dds / loadboxv.dds: a 1 px outline 2 px off the overload stripes with
[ ] at both ends (296 x 20 round the 272 x 8 bar, 424 x 20 round the Visor's 400 x 8). *_glow.dds: a soft bloom
of each, 16 px bigger on every side (the boxes 12 px). White, alpha = shape, DXT5.
    python3 make_tex5.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def save(mask, name):
    o = Image.new('RGBA', mask.size, (255, 255, 255, 0)); o.putalpha(mask)
    o.save(os.path.join(out, name), pixel_format='DXT5')
def glow(m, name, pad, K, radius=9):
    # soft CRT bloom round the lines: the same mask on a bigger canvas (pad on every side), blurred, brightened
    W, H = m.size
    g = Image.new('L', (W + 2 * pad * K, H + 2 * pad * K), 0); g.paste(m, (pad * K, pad * K))
    g = g.filter(ImageFilter.GaussianBlur(radius * K / 2))
    mx = max(1, max(g.getdata()))
    g = g.point(lambda v: min(255, int(v * 255 / mx * 1.4)))
    save(g, name)
def frame(w, h, gap, sep, closed, name, K=2, t=3, corner=40, top=True):
    W, H = w * K, h * K
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    g0, g1 = (w / 2 - gap / 2) * K, (w / 2 + gap / 2) * K
    if top:
        d.rectangle([0, 0, g0, t - 1], fill=255); d.rectangle([g1, 0, W - 1, t - 1], fill=255)   # top, broken by the title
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
    glow(m, name.replace('.dds', '_glow.dds'), 16, K)
for closed in (0, 1):
    k = 'closed' if closed else 'open'
    frame(300, 490, 150, 144, closed, f'frame_l_{k}.dds')
    frame(300, 206, 196, 0, closed, f'frame_r_{k}.dds')
    frame(340, 116, 250, 0, closed, f'frame_v_{k}.dds', corner=24)
    # _nt: no top line - the title draws it (Text Rule=), opening just as wide as the title
    frame(300, 206, 0, 0, closed, f'frame_r_{k}_nt.dds', top=False)
    frame(340, 116, 0, 0, closed, f'frame_v_{k}_nt.dds', corner=24, top=False)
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
    glow(m, name.replace('.dds', '_glow.dds'), 12, K, radius=6)
box(296, 20, 272, 'loadbox.dds')
box(424, 20, 400, 'loadboxv.dds')
print('ok')
