#!/usr/bin/env python3
"""S.A.C.K. pictures: white, alpha = shape, BC2 (DXT3) .dds, like the other FORESKIN pictures.
  python3 tools/sack/make_tex.py [out folder]   (default: sack/textures/FORESKIN/SACK)
hatch.dds    64x64: diagonal lines, for the cells of things not found yet (stretched over a cell)
spinner.dds  32x32: three quarters of a ring, turned by the HUD while a container is searched"""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'sneak_gauge'))
from make_tex import write_dds

SS = 8
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', '..', 'sack', 'textures', 'FORESKIN', 'SACK')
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
print('written to', out)
