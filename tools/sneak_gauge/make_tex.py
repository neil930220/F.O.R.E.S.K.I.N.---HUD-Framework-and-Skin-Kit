"""EFT-style sneak gauge pictures for the EFT skin: white, alpha = shape, BC2 (DXT3) .dds.
  python3 tools/sneak_gauge/make_tex.py <out folder>   (default: eft/textures/FORESKIN/Skins/EFT/sneak)
scale.dds  16x256 = 8x128 skin px: faint line + ticks every 15 px (slot 7 left empty, as in EFT)
arrow.dds  32x32: the '>' marker.  speaker.dds / waves.dds 32x32: speaker body / its two sound arcs."""
import os, sys, struct
import numpy as np
from PIL import Image, ImageDraw

SS = 8

def bc2(img):
    A = np.asarray(img, np.float32)
    A4 = np.clip(np.round(A / 17.0), 0, 15).astype(np.uint8)
    H, W = A4.shape
    out = bytearray()
    for by in range(0, H, 4):
        for bx in range(0, W, 4):
            blk = A4[by:by + 4, bx:bx + 4].flatten()
            for k in range(0, 16, 2):
                out.append(blk[k] | (blk[k + 1] << 4))
            out += struct.pack('<HHI', 0xFFFF, 0xFFFF, 0)
    return bytes(out)

def write_dds(path, img):
    W, H = img.size
    data = bc2(img)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT3', 0, 0, 0, 0, 0)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + data)

def canvas(w, h):
    im = Image.new('L', (w * SS, h * SS), 0)
    return im, ImageDraw.Draw(im)

def done(im, w, h):
    return im.resize((w, h), Image.LANCZOS)

def scale():
    # texture px = 2 x skin px. widget 8x128: line at x=4, ticks at y = 4 + 15*slot
    w, h = 16, 256
    im, d = canvas(w, h)
    k = 2 * SS
    cx = 8 * SS
    d.rectangle([cx - 1 * SS, 4 * k, cx + 1 * SS, (4 + 15 * 8) * k], fill=60)
    for s in [0, 1, 2, 3, 4, 5, 6, 8]:
        y = (4 + 15 * s) * k
        d.rectangle([cx - 3 * SS, y - 1.5 * SS, cx + 3 * SS, y + 1.5 * SS], fill=255)
    return done(im, w, h)

def arrow():
    w = h = 32
    im, d = canvas(w, h)
    s = SS
    d.line([(9 * s, 5 * s), (21 * s, 16 * s), (9 * s, 27 * s)], fill=255, width=6 * s, joint='curve')
    return done(im, w, h)

def speaker():
    w = h = 32
    im, d = canvas(w, h)
    s = SS
    d.rectangle([3 * s, 11 * s, 9 * s, 21 * s], fill=255)
    d.polygon([(9 * s, 11 * s), (17 * s, 4 * s), (17 * s, 28 * s), (9 * s, 21 * s)], fill=255)
    return done(im, w, h)

def waves():
    w = h = 32
    im, d = canvas(w, h)
    s = SS
    for r, a in [(6, 255), (11, 200)]:
        box = [(17 - r) * s, (16 - r) * s, (17 + r) * s, (16 + r) * s]
        d.arc(box, -50, 50, fill=a, width=int(2.5 * s))
    return done(im, w, h)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'eft/textures/FORESKIN/Skins/EFT/sneak'
    os.makedirs(out, exist_ok=True)
    pv = []
    for name, fn in [('scale', scale), ('arrow', arrow), ('speaker', speaker), ('waves', waves)]:
        img = fn()
        write_dds(os.path.join(out, name + '.dds'), img)
        pv.append(img)
        print(name, img.size)
    if len(sys.argv) > 2:  # preview png on dark grey, skin size x4
        W = 120 * 4; H = 160 * 4
        bg = Image.new('RGB', (W, H), (14, 14, 14))
        def put(img, x, y, sw, sh, col):
            m = img.resize((sw * 4, sh * 4), Image.LANCZOS)
            bg.paste(Image.new('RGB', m.size, col), (x * 4, y * 4), m)
        put(pv[0], 50, 10, 8, 128, (208, 214, 220))
        put(pv[1], 37, 10 + 4 + 15 * 6 - 4, 6, 8, (150, 155, 160))
        put(pv[2], 48, 146, 12, 12, (170, 175, 180))
        put(pv[3], 48, 146, 12, 12, (208, 214, 220))
        bg.save(sys.argv[2])
