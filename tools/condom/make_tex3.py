"""C.O.N.D.O.M. target bracket corners: bracket_tl/tr/bl/br.dds, 32 x 32, white L, alpha = shape, DXT5.
    python3 make_tex3.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
S, SS, T, L = 32, 4, 3, 24
big = Image.new('L', (S * SS, S * SS), 0)
d = ImageDraw.Draw(big)
d.rectangle([0, 0, L * SS, T * SS], fill=255)
d.rectangle([0, 0, T * SS, L * SS], fill=255)
tl = big.resize((S, S), Image.LANCZOS)
for k, im in (('tl', tl), ('tr', tl.transpose(Image.FLIP_LEFT_RIGHT)), ('bl', tl.transpose(Image.FLIP_TOP_BOTTOM)), ('br', tl.transpose(Image.ROTATE_180))):
    o = Image.new('RGBA', (S, S), (255, 255, 255, 0)); o.putalpha(im)
    o.save(os.path.join(out, f'bracket_{k}.dds'), pixel_format='DXT5')
print('ok')
