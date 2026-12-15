#!/usr/bin/env python3
"""S.A.C.K. 1.2 header pictures (owner 2026-12-15, Bald's "SEARCHED" crop): white, alpha = shape, DXT3.
pill.dds     256x64: a rounded block (the SEARCH / SEARCHED button), drawn 76 x 17 units
pill_rim.dds 256x64: its thin border only
check.dds    64x64: a check mark"""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'sneak_gauge'))
from make_tex import write_dds

SS = 8
out = os.path.join(os.path.dirname(__file__), '..', '..', 'sack', 'textures', 'FORESKIN', 'Addons', 'SACK')
W, H, R = 256, 64, 14


def rr(inset, fill=255):
    im = Image.new('L', (W * SS, H * SS), 0)
    ImageDraw.Draw(im).rounded_rectangle([inset * SS, inset * SS, (W - inset) * SS - 1, (H - inset) * SS - 1],
                                         radius=(R - inset) * SS, fill=fill)
    return im


write_dds(os.path.join(out, 'pill.dds'), rr(1).resize((W, H), Image.LANCZOS))
ring = Image.new('L', (W * SS, H * SS), 0)
ring.paste(rr(1), (0, 0))
ring.paste(0, mask=rr(4))
write_dds(os.path.join(out, 'pill_rim.dds'), ring.resize((W, H), Image.LANCZOS))
im = Image.new('L', (64 * SS, 64 * SS), 0)
ImageDraw.Draw(im).line([(8 * SS, 34 * SS), (24 * SS, 50 * SS), (56 * SS, 14 * SS)], fill=255, width=10 * SS, joint='curve')
write_dds(os.path.join(out, 'check.dds'), im.resize((64, 64), Image.LANCZOS))
print('written pill.dds, pill_rim.dds, check.dds to', os.path.normpath(out))

# rfr_00 .. rfr_23.dds 32x32 (owner 2026-12-15 13:51Z, Bald's "SEARCHING 1.5s" crop, "can we do bit anim?"): the
# refresh glyph (two arcs with arrow heads) turned 7.5 degrees clockwise a frame (14:01Z "more smooth?": the glyph looks
# the same turned 180 degrees, so 24 frames are half a turn; PopTick.gek picks the frame every game frame)
import math
B = 32 * SS
g = Image.new('L', (B, B), 0)
d = ImageDraw.Draw(g)
c, r, wd = B / 2, 11 * SS, int(3 * SS)
for start in (200, 20):
    d.arc([c - r, c - r, c + r, c + r], start=start, end=start + 125, fill=255, width=wd)
    a = math.radians(start + 125)
    tip = (c + r * math.cos(a), c + r * math.sin(a))
    tang = a + math.pi / 2
    h = 6 * SS
    pts = [(tip[0] + h * math.cos(tang), tip[1] + h * math.sin(tang)),
           (tip[0] + h * 0.9 * math.cos(a), tip[1] + h * 0.9 * math.sin(a)),
           (tip[0] - h * 0.9 * math.cos(a), tip[1] - h * 0.9 * math.sin(a))]
    d.polygon(pts, fill=255)
for k in range(24):
    write_dds(os.path.join(out, 'rfr_%02d.dds' % k), g.rotate(-7.5 * k, resample=Image.BICUBIC).resize((32, 32), Image.LANCZOS))
print('written rfr_00..23.dds')
