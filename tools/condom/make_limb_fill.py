"""C.O.N.D.O.M. limb figure as fill levels (the HUD colour changes with the faction, so condition is shown by how full
each part is, not by its colour): limb_<part>_0..10.dds from limb_<part>.dds - the part's own box (its alpha) fills
from the bottom up to n/10, the rest stays at 28 percent. Frame=Limb<part> * 10.
    python3 make_limb_fill.py <folder with limb_*.dds> <out dir>"""
import sys, os
from PIL import Image
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
for part in ('head', 'torso', 'larm', 'rarm', 'lleg', 'rleg'):
    im = Image.open(os.path.join(src, f'limb_{part}.dds')).convert('RGBA')
    a = im.split()[3]
    box = a.point(lambda v: 255 if v > 20 else 0).getbbox()
    top, bot = box[1], box[3]
    for n in range(11):
        cut = bot - (bot - top) * n / 10.0
        dim = a.point(lambda v: int(v * 0.28))
        full = Image.new('L', a.size, 0)
        full.paste(a.crop((0, int(cut), a.size[0], a.size[1])), (0, int(cut)))
        # keep the brighter of the two
        px_d, px_f = dim.load(), full.load()
        res = Image.new('L', a.size, 0); pr = res.load()
        for y in range(a.size[1]):
            for x in range(a.size[0]):
                pr[x, y] = max(px_d[x, y], px_f[x, y])
        o = Image.new('RGBA', a.size, (255, 255, 255, 0)); o.putalpha(res)
        o.save(os.path.join(out, f'limb_{part}_{n}.dds'), pixel_format='DXT5')
print('ok')
