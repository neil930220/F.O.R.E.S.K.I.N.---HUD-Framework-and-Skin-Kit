#!/usr/bin/env python3
"""S.A.C.K. pictures: white, alpha = shape, BC2 (DXT3) .dds, like the other FORESKIN pictures.
  python3 tools/sack/make_tex.py [out folder]   (default: sack/textures/FORESKIN/SACK)
hatch.dds    64x64: diagonal lines, for the cells of things not found yet (stretched over a cell)
spinner.dds  32x32: three quarters of a ring, turned by the HUD while a container is searched (header)
ring_trail.dds 64x64: faint track + bright arc with a fading tail, turned in the cell being searched"""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'sneak_gauge'))
from make_tex import write_dds

SS = 8
out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(os.path.dirname(__file__), '..', '..', 'sack', 'textures', 'FORESKIN', 'Addons', 'SACK')
os.makedirs(out, exist_ok=True)

W = 64
im = Image.new('L', (W * SS, W * SS), 0)
d = ImageDraw.Draw(im)
step = 8 * SS          # a line every 8 px, 4 px wide (EFT: stripes and gaps about the same), bottom-left to top-right; tiles without a seam
for k in range(-W * SS, 2 * W * SS, step):
    d.line([(k, W * SS), (k + W * SS, 0)], fill=255, width=int(4 * SS))
write_dds(os.path.join(out, 'hatch.dds'), im.resize((W, W), Image.LANCZOS))

W = 32
im = Image.new('L', (W * SS, W * SS), 0)
d = ImageDraw.Draw(im)
d.arc([4 * SS, 4 * SS, 28 * SS, 28 * SS], start=0, end=270, fill=255, width=int(3.5 * SS))
write_dds(os.path.join(out, 'spinner.dds'), im.resize((W, W), Image.LANCZOS))
# frames for turning without rotateangle (its pivot did not stay put in game): spin_00..23, 15 deg clockwise each
for k in range(24):
    write_dds(os.path.join(out, 'spin_%02d.dds' % k), im.rotate(-15 * k, resample=Image.BICUBIC).resize((W, W), Image.LANCZOS))
print('written to', out)

# ring_trail.dds 64x64: the ring in the cell being searched (EFT): a faint full track (alpha 0.22) and a bright arc
# whose head is at 0 deg (right) and whose tail fades out (linearly) over 150 deg behind it (towards -150, i.e. counter-clockwise
# on screen), so the arc reads as a trail while the HUD turns the picture clockwise. Flip: python ... --ccw
import math
W = 64
CCW = '--ccw' in sys.argv
big = W * SS
im = Image.new('L', (big, big), 0)
px = im.load()
c = big / 2
r_out, r_in = 30.0 * SS, 24.0 * SS
for y in range(big):
    for x in range(big):
        dx, dy = x + 0.5 - c, y + 0.5 - c
        r = math.hypot(dx, dy)
        if r_in <= r <= r_out:
            a = math.degrees(math.atan2(dy, dx))      # screen: y down, so angles grow clockwise
            if CCW:
                a = -a
            behind = (-a) % 360                         # degrees behind the head
            arc = 1.0 - behind / 150.0 if behind <= 150 else 0.0
            px[x, y] = int(255 * max(0.22, arc))
write_dds(os.path.join(out, 'ring_trail.dds'), im.resize((W, W), Image.LANCZOS))
# frames ring_00..23: the head 15 deg further clockwise each (Tick.gek swaps the file name, nothing rotates)
for k in range(24):
    write_dds(os.path.join(out, 'ring_%02d.dds' % k), im.rotate(-15 * k, resample=Image.BICUBIC).resize((W, W), Image.LANCZOS))
print('ring_trail.dds written', 'ccw' if CCW else 'cw')

# hatch_wide.dds 1024x640: the same stripes for the whole grid ("UNSEARCHED"), one picture without the cell lines.
# 8 x 5 cells of 56 units = 449 x 281 units over 1024 x 640 px (0.44 units a px), so a stripe every 16 px (8 wide)
# is the cells' spacing (hatch.dds: 8 of 64 px over 55 units = 6.9 units).
W, H = 1024, 640
im = Image.new('L', (W * 2, H * 2), 0)
d = ImageDraw.Draw(im)
for k in range(-H * 2, W * 2 + H * 2, 32):
    d.line([(k, H * 2), (k + H * 2, 0)], fill=255, width=16)
write_dds(os.path.join(out, 'hatch_wide.dds'), im.resize((W, H), Image.LANCZOS))
print('hatch_wide.dds written')
