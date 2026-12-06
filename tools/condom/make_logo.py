"""C.O.N.D.O.M.'s own emblem (an original design): a ring, a helmet with a visor slit, three bars under it.
White, alpha = shape, 256 x 256 DXT5.   python3 make_logo.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
S, K = 256, 4
im = Image.new('L', (S * K, S * K), 0); d = ImageDraw.Draw(im)
def c(v): return int(v * K)
d.ellipse([c(8), c(8), c(248), c(248)], outline=255, width=c(10))
d.ellipse([c(24), c(24), c(232), c(232)], outline=255, width=c(3))
# helmet: dome + jaw
d.pieslice([c(68), c(52), c(188), c(172)], 180, 360, fill=255)
d.rectangle([c(68), c(111), c(188), c(160)], fill=255)
d.polygon([(c(68), c(160)), (c(188), c(160)), (c(168), c(184)), (c(88), c(184))], fill=255)
# visor slit (cut out)
d.rounded_rectangle([c(84), c(112), c(172), c(130)], radius=c(8), fill=0)
# three bars
for i, w in enumerate((80, 60, 40)):
    y = 196 + i * 12
    d.rectangle([c(128 - w / 2), c(y), c(128 + w / 2), c(y + 6)], fill=255)
im = im.resize((S, S), Image.LANCZOS)
o = Image.new('RGBA', (S, S), (255, 255, 255, 0)); o.putalpha(im)
o.save(os.path.join(out, 'logo_condom.dds'), pixel_format='DXT5')
Image.merge('RGB', (im, im, im)).save(os.path.join(out, 'logo_condom_preview.png'))
print('ok')
