#!/usr/bin/env python3
"""A HEALTH figure in three layers (O.V.U.M. 0.52), like Bald's reference (12-28):
    gear silhouette with the rifle (never tinted)            ->  FOLDER/gear.dds
    body + bones, cut into the six limbs (tinted together)   ->  FOLDER/limb_head.dds torso larm rarm lleg rleg
    the same limbs as a red neon light, for the hurt state   ->  FOLDER/hurt_head.dds ...

    python3 healthfig.py GEAR BODY BONES FOLDER
    python3 healthfig.py GEAR art/gear_wanderer.png      the same silhouette behind the GEAR page's slots (0.52)

FOLDER = .../textures/FORESKIN/Addons/OVUM/figure/<name>; addon.ini HealthFigure=<name> shows it (HlBuild.gek).
Three pictures of the same size with a transparent background, drawn on top of each other (Bald's set of 12-28,
1087 x 1446: 01_Gear_v2, 02_Body_v2, 03_Skeleton_v2). Only their alpha is used. The limbs are 512 x 1024 (1 : 2), the
gear 1024 x 1024 stretched to GEAR_BOX: white, the strength is in the alpha (DXT5). health_A.py places both with BOX and
GEAR_BOX. "left" = the man's left = right in the picture.
"""
import os
import struct
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1087, 1446                    # the canvas every number below is in
BOX = (255, 45, 860, 1255)           # what the parts show, 1 : 2
GEAR_BOX = (22, 45, 860, 1255)       # the same height, wider: the rifle
PARTS = ('head', 'torso', 'larm', 'rarm', 'lleg', 'rleg')
SKULL = 212                           # the skull ends here
BODY_A, FILL_A = 0.20, 0.16          # how strong the flesh / the inside of a bone is; the bones' outlines are 1
SOFT = 9                              # the limbs fade into each other over about 2 x this at the joints

# region of each part (first match wins, the rest is torso); cut at the joints
REGIONS = {
    0: [(460, 0), (460, 214), (700, 214), (700, 0)],
    3: [(492, 215), (489, 325), (474, 400), (470, 432), (452, 500), (440, 580), (400, 640), (390, 720), (250, 720), (250, 215)],
    2: [(684, 215), (688, 300), (706, 325), (709, 408), (735, 520), (740, 720), (870, 720), (870, 215)],
    5: [(380, 625), (475, 630), (500, 620), (509, 650), (526, 688), (566, 714), (566, 1446), (300, 1446)],
    4: [(566, 714), (614, 684), (613, 655), (605, 632), (612, 608), (640, 602), (740, 615), (870, 1446), (566, 1446)],
}


def load(path):
    im = Image.open(path).convert('RGBA')
    if im.size != (W, H):
        sys.exit('%s is %d x %d, not %d x %d' % ((path,) + im.size + (W, H)))
    return np.asarray(im, np.float32)[..., 3] / 255


def pil(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), 'L')


def write_dxt5(path, a):
    """a: H x W uint8 alpha -> white DXT5 .dds, one level"""
    h, w = a.shape
    k = a.reshape(h // 4, 4, w // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.int32)
    hi, lo = k.max(1, keepdims=True), k.min(1, keepdims=True)
    step = np.where(hi > lo, np.rint((hi - k) * 7 / np.maximum(hi - lo, 1)), 0).astype(np.uint64)   # 0 = hi .. 7 = lo
    idx = np.where(step == 0, 0, np.where(step == 7, 1, step + 1)).astype(np.uint64)                # DXT5's order
    bits = (idx << (np.arange(16, dtype=np.uint64) * np.uint64(3))).sum(1, dtype=np.uint64)
    blk = np.zeros((len(k), 16), np.uint8)
    blk[:, 0], blk[:, 1] = hi[:, 0], lo[:, 0]
    blk[:, 2:8] = bits.astype('<u8').view(np.uint8).reshape(-1, 8)[:, :6]
    blk[:, 8:12] = 255                                                                              # both colours white
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, h, w, w * h, 0, 1)
    hdr += struct.pack('<II4sIIIII', 32, 0x4, b'DXT5', 0, 0, 0, 0, 0) + struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + blk.tobytes())


def out(a, box, size, path):
    write_dxt5(path, np.asarray(pil(a).resize(size, Image.LANCZOS, box=box)))


def blur(a, r):
    """a gaussian that keeps the floats (PIL's 8 bits would show steps in the faint parts)"""
    im = Image.fromarray(a.astype(np.float32), 'F')
    n = int(r * 3 + 1)
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / r) ** 2)
    k /= k.sum()
    a = np.apply_along_axis(np.convolve, 0, np.asarray(im), k, 'same')
    return np.apply_along_axis(np.convolve, 1, a, k, 'same').astype(np.float32)


def over(a, b):
    return a + (1 - a) * b


def outlines(bones):
    """the bones as an X-ray's bright lines. The drawing has them, but for the skull, which is filled white: there the
    lines are its own edge and what is drawn inside"""
    solid = np.clip((blur(bones, 1.6) - 0.10) * 8, 0, 1)
    edge = np.clip((solid - blur(solid, 2.2)) * 2.4, 0, 1)
    detail = blur(np.abs(bones - blur(bones, 3.5)) * solid, 0.8) * 2.6
    skull = np.clip(np.maximum(edge * 0.95, detail), 0, 1)
    head = np.clip((SKULL - np.arange(H, dtype=np.float32)) / 8, 0, 1)[:, None]
    return skull * head + np.clip((bones - 0.12) * 1.15, 0, 1) ** 1.25 * (1 - head)


def gear_page(src, path):
    """680 x 1000 for gear_A.py's Figure tile (368 x 569, so the canvas is not square to the screen)"""
    al = pil(load(src))
    al = al.crop(al.point(lambda v: 255 if v > 20 else 0).getbbox())
    h = 557
    w = h * al.width / al.height
    al = al.resize((round(w * 680 / 368), round(h * 1000 / 569)), Image.LANCZOS)
    im = Image.new('L', (680, 1000), 0)
    im.paste(al, (4, 10))                # flush left: the rifle goes out to the left, the head should stay near the middle
    o = Image.new('RGBA', im.size, (255, 255, 255, 0))
    o.putalpha(im)
    o.save(path)


def main():
    if len(sys.argv) == 3:
        return gear_page(*sys.argv[1:])
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    gear, body, bones = (load(p) for p in sys.argv[1:4])
    d = sys.argv[4]
    os.makedirs(d, exist_ok=True)
    for name, a, b in (('body outside the gear', body, gear), ('bones outside the body', bones, body)):
        print('%s: %.2f %%' % (name, 100 * float(np.where(b < 0.5, a, 0).sum() / a.sum())))
    lines = outlines(bones)
    # fine / crippled: thin outlines on a faint body. Hurt: a soft lit body, brighter lines, a glow round them
    calm = over(over(blur(body, 1.5) * BODY_A, bones * FILL_A), lines * 0.95)
    flesh = blur(body, 6) * (0.45 + 0.55 * blur(body, 22)) * 0.42       # soft, a little darker towards its edge
    glow = np.clip(blur(lines, 5) * 0.45, 0, 0.30)
    neon = over(over(flesh, glow), np.clip(blur(lines, 0.7) * 1.25, 0, 1) * 0.95)
    rest = np.ones((H, W), np.float32)
    for part in (0, 3, 2, 5, 4, 1):
        if part == 1:
            m = rest
        else:
            m = Image.new('L', (W, H), 0)
            ImageDraw.Draw(m).polygon(REGIONS[part], fill=255)
            m = np.minimum(np.asarray(m.filter(ImageFilter.GaussianBlur(SOFT)), np.float32) / 255, rest)
            rest = rest - m
        out(calm * m, BOX, (512, 1024), '%s/limb_%s.dds' % (d, PARTS[part]))
        out(neon * m, BOX, (512, 1024), '%s/hurt_%s.dds' % (d, PARTS[part]))
    rim = np.clip(gear - blur(gear, 2.5), 0, 1) * 2 * gear      # a thin lighter edge
    out(np.clip(gear * 0.55 + rim * 0.45, 0, 1), GEAR_BOX, (1024, 1024), '%s/gear.dds' % d)


if __name__ == '__main__':
    main()
