"""C.O.N.D.O.M. ordnance box (the 'Plaintext' ammo block of the right panel): ordbox.dds = a 280 x 86 frame in the
look of text-mode box drawing (L corners, broken top / bottom, dashed sides), drawn at 2x; ordbox_glow.dds = its soft
copy on 312 x 118 (16 px round it); dither.dds = a 2 px checkerboard 224 x 12 (the empty part of a bar). *_w: the
same 340 wide (glow 372 x 118, dither 288 x 12) for the Visor box.
White, alpha = shape, DXT5.
    python3 make_tex7.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def save(mask, name):
    o = Image.new('RGBA', mask.size, (255, 255, 255, 0)); o.putalpha(mask)
    o.save(os.path.join(out, name), pixel_format='DXT5')
def frame(K, pad, W=280):
    H, T = 86, 1.5
    m = Image.new('L', ((W + 2 * pad) * K, (H + 2 * pad) * K), 0); d = ImageDraw.Draw(m)
    def r(x0, y0, x1, y1):
        d.rectangle([(pad + x0) * K, (pad + y0) * K, (pad + x1) * K - 1, (pad + y1) * K - 1], fill=255)
    A = 10                                    # corner arm
    for (x, sx) in ((0, 1), (W, -1)):
        for (y, sy) in ((0, 1), (H, -1)):
            xa, xb = sorted((x, x + sx * A)); ya, yb = sorted((y, y + sy * A))
            xt = sorted((x, x + sx * T)); yt = sorted((y, y + sy * T))
            r(xa, yt[0], xb, yt[1]); r(xt[0], ya, xt[1], yb)
    r(A + 5, 0, W - A - 5, T); r(A + 5, H - T, W - A - 5, H)          # top / bottom, a gap after each corner
    y = A + 6
    while y + 10 <= H - A - 6:                                        # dashed sides
        r(0, y, T, y + 10); r(W - T, y, W, y + 10); y += 15
    return m
for W, sfx in ((280, ''), (340, '_w')):          # _w: the wider Visor box (long ammo names)
    save(frame(2, 0, W), f'ordbox{sfx}.dds')
    g = frame(2, 16, W).filter(ImageFilter.GaussianBlur(10))
    mx = max(1, max(g.tobytes())); g = g.point(lambda v: min(255, int(v * 255 / mx * 1.4)))
    save(g, f'ordbox{sfx}_glow.dds')
for w, sfx in ((224, ''), (288, '_w')):
    m = Image.new('L', (w, 12), 0)
    for yy in range(12):
        for xx in range(w):
            if ((xx // 2) + (yy // 2)) % 2 == 0: m.putpixel((xx, yy), 255)
    save(m, f'dither{sfx}.dds')
print('ok')
