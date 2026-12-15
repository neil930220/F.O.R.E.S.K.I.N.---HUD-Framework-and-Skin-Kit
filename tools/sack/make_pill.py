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
