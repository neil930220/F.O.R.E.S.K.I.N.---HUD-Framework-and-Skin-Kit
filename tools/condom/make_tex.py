"""C.O.N.D.O.M. pictures (v1 skeleton): scan lines and the visor corners. White, alpha = shape, DXT5 .dds.
    python3 make_tex.py <out dir>      (-> scan.dds, corner_dark_<tl|tr|bl|br>.dds, corner_line_<..>.dds)
Tinted in game: scan lines Color=HUD,<a>, corner lines Color=HUD, the dark corners Color=0,0,0,<a>.
"""
import sys, os
from PIL import Image, ImageDraw, ImageFilter

out = sys.argv[1]
os.makedirs(out, exist_ok=True)

# scan lines: 16 x 1024, a 3-row period (bright, faint, clear); stretched to the screen height
scan = Image.new('RGBA', (16, 1024), (255, 255, 255, 0))
px = scan.load()
for y in range(1024):
    a = (200, 60, 0)[y % 3]
    for x in range(16):
        px[x, y] = (255, 255, 255, a)
scan.save(os.path.join(out, 'scan.dds'), pixel_format='DXT5')

# the top-left corner (512 x 512 at BaseHeight 1440); the other three are mirrors of it
S = 512
SS = 4  # supersample
big = S * SS
dark = Image.new('L', (big, big), 0)
d = ImageDraw.Draw(dark)
poly = [(0, 0), (330, 0), (150, 95), (60, 170), (0, 250)]
d.polygon([(x * SS, y * SS) for x, y in poly], fill=255)
dark = dark.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(10))

line = Image.new('L', (big, big), 0)
l = ImageDraw.Draw(line)
w = 3 * SS
edge = [(330, 0), (150, 95), (60, 170), (0, 250)]
l.line([(x * SS, y * SS) for x, y in edge], fill=255, width=w, joint='curve')
# small ticks along the edge
for (x0, y0), (x1, y1) in ((edge[1], (170, 125)), (edge[2], (82, 196))):
    l.line([(x0 * SS, y0 * SS), (x1 * SS, y1 * SS)], fill=255, width=2 * SS)
line = line.resize((S, S), Image.LANCZOS)


def white_with(alpha):
    im = Image.new('RGBA', alpha.size, (255, 255, 255, 0))
    im.putalpha(alpha)
    return im


flips = {
    'tl': lambda im: im,
    'tr': lambda im: im.transpose(Image.FLIP_LEFT_RIGHT),
    'bl': lambda im: im.transpose(Image.FLIP_TOP_BOTTOM),
    'br': lambda im: im.transpose(Image.ROTATE_180),
}
for k, f in flips.items():
    white_with(f(dark)).save(os.path.join(out, f'corner_dark_{k}.dds'), pixel_format='DXT5')
    white_with(f(line)).save(os.path.join(out, f'corner_line_{k}.dds'), pixel_format='DXT5')

# a preview on grey
prev = Image.new('RGBA', (1280, 720), (90, 100, 95, 255))
g = (110, 255, 150)
for k, pos in (('tl', (0, 0)), ('tr', (1280 - 256, 0)), ('bl', (0, 720 - 256)), ('br', (1280 - 256, 720 - 256))):
    da = flips[k](dark).resize((256, 256))
    la = flips[k](line).resize((256, 256))
    blk = Image.new('RGBA', (256, 256), (0, 0, 0, 255)); blk.putalpha(da.point(lambda v: v * 220 // 255))
    grn = Image.new('RGBA', (256, 256), g + (255,)); grn.putalpha(la)
    prev.alpha_composite(blk, pos); prev.alpha_composite(grn, pos)
sl = scan.resize((1280, 720))
sg = Image.new('RGBA', (1280, 720), g + (255,)); sg.putalpha(sl.getchannel('A').point(lambda v: v * 30 // 255))
prev.alpha_composite(sg)
prev.convert('RGB').save(os.path.join(out, 'preview.png'))
print('ok')
