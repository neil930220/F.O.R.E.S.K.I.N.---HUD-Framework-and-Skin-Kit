#!/usr/bin/env python3
"""The weapon-mod mark of O.V.U.M., S.A.C.K. and B.A.N.K.: mods_1.dds .. mods_3.dds, the number of weapon mods fitted on that copy.
Drawn here (no outside picture): light bone pips (the panels' text colour 229 231 221) with a dark edge, so they read on every
category colour. Look A: only the pips, one per mod. Look B: a small wrench and the pips beside it.
The tile in game is 24 x 6 HUD units (36 x 9 pixels at 1440p), in the bottom-left corner of the item's cell.
    python3 tools/modmark/make_modmark.py A|B <out folder> [--png]      writes mods_1.dds .. mods_3.dds (and .png with --png)"""
import math, struct, sys
from pathlib import Path
from PIL import Image, ImageDraw

W, H = 128, 32                      # texture (24 x 6 units: 5.33 texels a unit)
S = 8                               # drawn 8 times bigger, then made small (soft edges)
BONE = (229, 231, 221)
EDGE = (14, 15, 13)
U = W / 24.0                        # texels a HUD unit


def shapes(look, n):
    """the mark as filled shapes on the big canvas: ('r', x0, y0, x1, y1) rectangles, ('p', points) polygons, ('e', box) ellipses"""
    k = U * S
    out = []
    if look == 'A':
        pip, gap, x = 4.2, 1.6, 1.0
    else:
        pip, gap = 3.6, 1.3
        # the wrench: a thick handle from bottom left up to an open jaw top right, 5.2 units square
        cx, cy, r = 4.1, 2.15, 1.7               # the jaw's ring (units)
        out.append(('e', (cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k))
        a = math.radians(225)                    # the handle goes down-left from the ring
        hx, hy = cx + math.cos(a) * 3.0, cy - math.sin(a) * 3.0
        w = 0.78
        nx, ny = math.sin(a) * w, math.cos(a) * w
        out.append(('p', [((cx + nx) * k, (cy + ny) * k), ((cx - nx) * k, (cy - ny) * k), ((hx - nx) * k, (hy - ny) * k), ((hx + nx) * k, (hy + ny) * k)]))
        out.append(('e', (hx - w) * k, (hy - w) * k, (hx + w) * k, (hy + w) * k))
        # the jaw's mouth: a notch cut out of the ring towards top right (drawn later as a hole)
        out.append(('hole', [((cx) * k, (cy) * k), ((cx + 2.6) * k, (cy - 0.9) * k), ((cx + 0.9) * k, (cy - 2.6) * k)]))
        out.append(('holee', (cx - 0.55) * k, (cy - 0.55) * k, (cx + 0.55) * k, (cy + 0.55) * k))
        x = 7.6
    top = (6 - pip) / 2
    for i in range(n):
        x0 = x + i * (pip + gap)
        out.append(('r', x0 * k, top * k, (x0 + pip) * k, (top + pip) * k))
    return out


def mask(look, n, grow=0.0):
    """the shapes as one alpha mask on the big canvas, grown by grow texels (the dark edge)"""
    m = Image.new('L', (W * S, H * S), 0)
    d = ImageDraw.Draw(m)
    g = grow * S
    holes = []
    for s in shapes(look, n):
        if s[0] == 'r':
            d.rectangle((s[1] - g, s[2] - g, s[3] + g, s[4] + g), fill=255)
        elif s[0] == 'e':
            d.ellipse((s[1] - g, s[2] - g, s[3] + g, s[4] + g), fill=255)
        elif s[0] == 'p':
            d.polygon(s[1], fill=255)
            if g:
                d.line(s[1] + [s[1][0]], fill=255, width=int(2 * g), joint='curve')
        else:
            holes.append(s)
    for s in holes:
        if s[0] == 'hole':
            pts = s[1]
            if g:                               # (the hole shrinks by the edge: the edge lines its inside too)
                cx = sum(p[0] for p in pts) / 3
                cy = sum(p[1] for p in pts) / 3
                pts = [(cx + (p[0] - cx) * 0.78, cy + (p[1] - cy) * 0.78) for p in pts]
            d.polygon(pts, fill=0)
        elif not g:                             # (the small hole in the ring: the dark edge fills it, the core leaves it open)
            d.ellipse((s[1], s[2], s[3], s[4]), fill=0)
    return m.resize((W, H), Image.LANCZOS)


def picture(look, n):
    edge = mask(look, n, 3.0)
    core = mask(look, n)
    im = Image.new('RGBA', (W, H), EDGE + (0,))
    im.putalpha(edge.point(lambda v: v * 235 // 255))
    top = Image.new('RGBA', (W, H), BONE + (0,))
    top.putalpha(core)
    return Image.alpha_composite(im, top)


def write_dds(path, im):
    """uncompressed A8R8G8B8 with a full mip chain (the way B.A.N.K.'s own icons are written)"""
    levels, w, h = [], im.width, im.height
    a = im
    while True:
        levels.append(a)
        if w == 1 and h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
        a = a.resize((w, h), Image.BOX)
    head = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x8 | 0x20000, im.height, im.width, im.width * 4, 0, len(levels))
    pf = struct.pack('<IIIIIIII', 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack('<IIII4x', 0x1000 | 0x8 | 0x400000, 0, 0, 0)
    body = bytearray()
    for lv in levels:
        r, g, b, al = lv.split()
        body += Image.merge('RGBA', (b, g, r, al)).tobytes()
    Path(path).write_bytes(head + pf + caps + bytes(body))


if __name__ == '__main__':
    look, out = sys.argv[1], Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for n in (1, 2, 3):
        im = picture(look, n)
        write_dds(out / ('mods_%d.dds' % n), im)
        if '--png' in sys.argv:
            im.save(out / ('mods_%d.png' % n))
    print('look %s: mods_1..3.dds in %s' % (look, out))
