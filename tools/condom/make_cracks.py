"""C.O.N.D.O.M. visor cracks from the user's three pictures (getcrack/1..3.jpeg, white cracks on black, each layer
only its own corner): crack_l1..3.dds, brightness -> alpha (black = clear), white, 2048 x 1144, DXT5. The HUD stacks
them (layer 2 adds to 1, 3 to both), so a crack never moves when the helmet gets worse.
    python3 make_cracks.py <folder with 1.jpeg 2.jpeg 3.jpeg> <out dir>"""
import sys, os
from PIL import Image
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
for n in (1, 2, 3):
    im = Image.open(os.path.join(src, f'{n}.jpeg')).convert('L').resize((2048, 1144), Image.LANCZOS)
    a = im.point(lambda v: 0 if v < 14 else min(255, int((v - 14) * 1.35)))
    o = Image.new('RGBA', a.size, (255, 255, 255, 0)); o.putalpha(a)
    o.save(os.path.join(out, f'crack_l{n}.dds'), pixel_format='DXT5')
print('ok')
