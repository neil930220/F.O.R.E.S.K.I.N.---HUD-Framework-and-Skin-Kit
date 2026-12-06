"""C.O.N.D.O.M. glow pictures for the rest of the HUD (soft blurred copies, drawn under the real thing):
chev_r_glow / chev_l_glow.dds (the slanted pip, 57 percent of the picture - so a glow pip is the pip size / 0.57),
bracket_tl/tr/bl/br_glow.dds (the 32 px corner on a 56 px canvas, 12 px round it), line_glow.dds (a 520 x 2 line on
552 x 36). White, alpha = shape, DXT5.
    python3 make_tex6.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def save(mask, name):
    o = Image.new('RGBA', mask.size, (255, 255, 255, 0)); o.putalpha(mask)
    o.save(os.path.join(out, name), pixel_format='DXT5')
def bloom(m, radius, gain=1.4):
    g = m.filter(ImageFilter.GaussianBlur(radius))
    mx = max(1, max(g.tobytes()))
    return g.point(lambda v: min(255, int(v * 255 / mx * gain)))
# slanted pip glow: 64 px pip on 112 px
S, P = 64, 24
m = Image.new('L', (S + 2 * P, S + 2 * P), 0); d = ImageDraw.Draw(m)
k = int(S * 0.42)
d.polygon([(P + k, P), (P + S, P), (P + S - k, P + S), (P, P + S)], fill=255)
g = bloom(m, 9)
save(g, 'chev_r_glow.dds'); save(g.transpose(Image.FLIP_LEFT_RIGHT), 'chev_l_glow.dds')
# corner glow: the bracket L (32 px, 3 px thick, 24 long) at 4x on 56 px
K = 4; C, PB, T, L = 32, 12, 3, 24
m = Image.new('L', ((C + 2 * PB) * K, (C + 2 * PB) * K), 0); d = ImageDraw.Draw(m)
o = PB * K
d.rectangle([o, o, o + L * K, o + T * K], fill=255); d.rectangle([o, o, o + T * K, o + L * K], fill=255)
g = bloom(m, 5 * K).resize((C + 2 * PB, C + 2 * PB), Image.LANCZOS)
for name, im in (('tl', g), ('tr', g.transpose(Image.FLIP_LEFT_RIGHT)), ('bl', g.transpose(Image.FLIP_TOP_BOTTOM)), ('br', g.transpose(Image.ROTATE_180))):
    save(im, f'bracket_{name}_glow.dds')
# line glow: 520 x 2 on 552 x 34, at 2x
K = 2
m = Image.new('L', (552 * K, 36 * K), 0); d = ImageDraw.Draw(m)
d.rectangle([16 * K, 17 * K, 536 * K, 19 * K - 1], fill=255)
save(bloom(m, 7 * K), 'line_glow.dds')
print('ok')
