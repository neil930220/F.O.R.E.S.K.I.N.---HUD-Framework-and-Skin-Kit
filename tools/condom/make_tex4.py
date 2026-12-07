"""C.O.N.D.O.M. bar pictures: chev_r / chev_l.dds (slanted pip, leaning right / left), hatch_0..3.dds (the right
panel's LOAD bar, 34:1) and hatchv_0..3.dds (the Visor load strip, 50:1): diagonal hazard stripes, 4 frames that
march (Frame=Flicker). White with alpha = shape; the widget's Color tints them. DXT5.
    python3 make_tex4.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def save(mask, name):
    o = Image.new('RGBA', mask.size, (255, 255, 255, 0)); o.putalpha(mask)
    o.save(os.path.join(out, name), pixel_format='DXT5')
# slanted pip: a parallelogram, 4x supersampled
S = 64; SS = 4
big = Image.new('L', (S * SS, S * SS), 0)
d = ImageDraw.Draw(big)
k = int(S * SS * 0.42)   # slant: the top is shifted this far right
d.polygon([(k, 0), (S * SS, 0), (S * SS - k, S * SS), (0, S * SS)], fill=255)
m = big.resize((S, S), Image.LANCZOS)
save(m, 'chev_r.dds'); save(m.transpose(Image.FLIP_LEFT_RIGHT), 'chev_l.dds')
# hazard stripes
def hatch(w, h, prefix, period):
    for f in range(4):
        bigm = Image.new('L', (w * SS, h * SS), 0)
        dd = ImageDraw.Draw(bigm)
        P = period * SS; off = f * P // 4
        for x0 in range(-h * SS - P, w * SS + P, P):
            x = x0 + off
            dd.polygon([(x, h * SS), (x + h * SS, 0), (x + h * SS + P // 2, 0), (x + P // 2, h * SS)], fill=255)
        mm = bigm.resize((w, h), Image.LANCZOS)
        # a thin full frame around the strip so the bar keeps its edge
        ImageDraw.Draw(mm).rectangle([0, 0, w - 1, h - 1], outline=200)
        save(mm, f'{prefix}_{f}.dds')
hatch(1088, 32, 'hatch', 24)
hatch(1600, 32, 'hatchv', 24)
print('ok')
