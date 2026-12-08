"""C.O.N.D.O.M. limb figure, block style (like a power armour damage readout: rounded blocks, no drawing detail):
limb_<head|torso|larm|rarm|lleg|rleg>.dds = each part's blocks filled (alpha 120, the game's Fill= draws it full or dim),
limb_line.dds = a 2 px outline round every block, drawn on top. 256 x 512, front view (larm = the wearer's left = the
picture's right). White, alpha = shape, DXT5. Prints each part's FillBox (top, bottom as parts of the height).
    python3 make_limb_blocks.py <out dir>"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
K = 4; W, H = 256, 512
def mirror(r): x0, y0, x1, y1, rad = r; return (W - x1, y0, W - x0, y1, rad)
# blocks (x0, y0, x1, y1, corner radius) in the 256 x 512 picture; the wearer's right side is the picture's left
head = [(102, 10, 154, 74, 16)]
torso = [(74, 82, 182, 196, 12), (84, 200, 172, 222, 8)]                       # chest, hip plate
rarm = [(24, 82, 71, 124, 12), (34, 128, 62, 190, 7), (34, 194, 62, 244, 7), (38, 248, 58, 264, 5)]   # pauldron, upper, fore, hand
rleg = [(84, 228, 125, 330, 8), (86, 334, 123, 350, 5), (86, 354, 123, 462, 8), (80, 466, 125, 496, 8)]  # thigh, knee, shin, boot
parts = {'head': head, 'torso': torso, 'rarm': rarm, 'larm': [mirror(r) for r in rarm],
         'rleg': rleg, 'lleg': [mirror(r) for r in rleg]}
def mask(blocks, inset=0):
    m = Image.new('L', (W * K, H * K), 0); d = ImageDraw.Draw(m)
    for x0, y0, x1, y1, rad in blocks:
        d.rounded_rectangle([(x0 + inset) * K, (y0 + inset) * K, (x1 - inset) * K, (y1 - inset) * K], radius=max(1, (rad - inset)) * K, fill=255)
    return m
def save(m, name, alpha=255):
    m = m.resize((W, H), Image.LANCZOS).point(lambda v: v * alpha // 255)
    o = Image.new('RGBA', (W, H), (255, 255, 255, 0)); o.putalpha(m)
    o.save(os.path.join(out, name), pixel_format='DXT5')
line = Image.new('L', (W * K, H * K), 0)
for name, blocks in parts.items():
    save(mask(blocks), f'limb_{name}.dds', 120)
    outer = mask(blocks); inner = mask(blocks, 2)
    ring = Image.eval(Image.merge('L', [outer]), lambda v: v)
    ring.paste(0, mask=inner)
    line = Image.composite(ring, line, ring)
    ys = [b[1] for b in blocks] + [b[3] for b in blocks]
    print(f'{name}: FillBox={min(ys) / H:.3f},{max(ys) / H:.3f}')
save(line, 'limb_line.dds')
