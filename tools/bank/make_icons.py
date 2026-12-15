#!/usr/bin/env python3
"""B.A.N.K. icons -> bank/textures/FORESKIN/Addons/BANK/icons/<name>.dds (standard library only).

Source: tools/bank/icons_src/<name>.png when it exists - 64 x 64 RGBA (8 bit, non-interlaced; RGB / grey also
read), a WHITE glyph on a fully transparent background, nothing else baked in (boxes, shadows and colours are UI
tiles / XML tints). Otherwise a simple placeholder glyph is drawn here with the same spec.
Output: uncompressed 32-bit A8R8G8B8 DDS, 64 x 64 with a full mip chain (64 .. 1), so the game can show it at
12 - 32 units without shimmering. The colour channels are forced to white (the alpha carries the glyph); the XML
tints the tile.
"""
import math
import struct
import sys
import zlib
from pathlib import Path

NAMES = ('cur', 'swap', 'deal', 'cart', 'clear', 'cat_all', 'cat_wpn', 'cat_ammo', 'cat_gear', 'cat_aid',
         'cat_misc', 'st_shield', 'st_cnd', 'st_wg', 'st_vw', 'st_dmg', 'st_dps', 'st_fx', 'st_add', 'ctx_info', 'ctx_add', 'ctx_amt', 'ctx_rm', 'ctx_more', 'isp_glass')
SIZE = 64
HERE = Path(__file__).resolve().parent
SRC = HERE / 'icons_src'
OUT = HERE.parents[1] / 'bank/textures/FORESKIN/Addons/BANK/icons'


# ---- PNG reader (colour types 0, 2, 4, 6; bit depth 8)
def read_png(path):
    data = path.read_bytes()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'{path}: not a PNG')
    pos, idat, w = 8, b'', 0
    while pos < len(data):
        n, kind = struct.unpack('>I4s', data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if kind == b'IHDR':
            w, h, depth, ctype, _, _, inter = struct.unpack('>IIBBBBB', body)
            if depth != 8 or inter or ctype not in (0, 2, 4, 6):
                raise ValueError(f'{path}: need 8-bit, non-interlaced grey / RGB / RGBA (type {ctype}, depth {depth})')
        elif kind == b'IDAT':
            idat += body
        elif kind == b'IEND':
            break
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * ch
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for i in range(stride):
            a = line[i - ch] if i >= ch else 0
            b = prev[i]
            c = prev[i - ch] if i >= ch else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        rows.append(line)
        prev = line
    alpha = []
    for line in rows:
        for x in range(w):
            px = line[x * ch:(x + 1) * ch]
            if ch == 4:
                alpha.append(px[3])
            elif ch == 2:
                alpha.append(px[1])
            else:  # no alpha: brightness is the glyph
                alpha.append(sum(px) // len(px))
    return w, h, alpha


def resize(w, h, alpha, size):
    """Box filter to size x size."""
    out = []
    for y in range(size):
        y0, y1 = y * h // size, max(y * h // size + 1, (y + 1) * h // size)
        for x in range(size):
            x0, x1 = x * w // size, max(x * w // size + 1, (x + 1) * w // size)
            s = n = 0
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    s += alpha[yy * w + xx]
                    n += 1
            out.append(s // n)
    return out


# ---- placeholder glyphs: coverage by 4 x 4 supersampling of shape tests in a 64 x 64 box
def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def in_poly(px, py, pts):
    inside = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[i - 1]
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def line(*pts, w=5):
    return ('line', pts, w)


def rect(x, y, w, h):
    return ('poly', ((x, y), (x + w, y), (x + w, y + h), (x, y + h)))


def ring(cx, cy, r, w=5):
    return ('ring', cx, cy, r, w)


def disc(cx, cy, r):
    return ('disc', cx, cy, r)


def poly(*pts):
    return ('poly', pts)


def hole(shape):
    return ('cut', shape)


def hit(shape, x, y):
    k = shape[0]
    if k == 'line':
        pts, w = shape[1], shape[2]
        return any(seg_dist(x, y, *pts[i], *pts[i + 1]) <= w / 2 for i in range(len(pts) - 1))
    if k == 'ring':
        _, cx, cy, r, w = shape
        return abs(math.hypot(x - cx, y - cy) - r) <= w / 2
    if k == 'disc':
        _, cx, cy, r = shape
        return math.hypot(x - cx, y - cy) <= r
    if k == 'poly':
        return in_poly(x, y, shape[1])
    return False


def cap_teeth():
    pts = []
    for i in range(42):
        a = math.pi * 2 * i / 42
        r = 27 if i % 2 == 0 else 23.5
        pts.append((32 + r * math.cos(a), 32 + r * math.sin(a)))
    return pts


GLYPHS = {
    # bottle cap: crimped rim, a ring and a star-ish dot inside
    'cur': [poly(*cap_teeth()), hole(disc(32, 32, 19)), ring(32, 32, 13, 4), disc(32, 32, 5)],
    # two opposed arrows
    'swap': [line((10, 22), (48, 22)), poly((46, 12), (58, 22), (46, 32)),
             line((16, 42), (54, 42)), poly((18, 32), (6, 42), (18, 52))],
    # two hands meeting (placeholder): forearms + clasped knuckles
    'deal': [line((4, 40), (20, 30), w=8), line((60, 40), (44, 30), w=8), poly((18, 24), (34, 18), (46, 30), (34, 44), (22, 38)),
             line((26, 30), (38, 40), w=3), line((30, 26), (42, 36), w=3), hole(line((24, 34), (30, 40), w=2))],
    # shopping cart
    'cart': [line((4, 12), (14, 12), (22, 42), (52, 42), w=5), poly((16, 18), (58, 18), (52, 36), (21, 36)),
             disc(26, 52, 5), disc(48, 52, 5)],
    # eraser on a line
    'clear': [line((14, 40), (36, 18), (52, 34), (30, 56), (14, 40), w=5), poly((14, 40), (25, 29), (41, 45), (30, 56)),
              line((8, 58), (56, 58), w=4)],
    # four squares
    'cat_all': [rect(10, 10, 19, 19), rect(35, 10, 19, 19), rect(10, 35, 19, 19), rect(35, 35, 19, 19)],
    # pistol
    'cat_wpn': [poly((6, 18), (58, 18), (58, 30), (34, 30), (30, 34), (22, 34), (22, 54), (8, 54), (12, 30), (6, 30)),
                hole(rect(24, 34, 0.1, 0.1)), line((24, 34), (30, 42), w=3)],
    # three cartridges
    'cat_ammo': [p for x in (14, 32, 50) for p in (rect(x - 6, 24, 12, 32), disc(x, 24, 6), poly((x - 6, 24), (x, 8), (x + 6, 24)))],
    # vest
    'cat_gear': [poly((20, 6), (28, 6), (32, 16), (36, 6), (44, 6), (56, 18), (52, 58), (12, 58), (8, 18)),
                 hole(poly((28, 20), (36, 20), (36, 56), (28, 56)))],
    # cross in a rounded box
    'cat_aid': [poly((8, 14), (56, 14), (56, 56), (8, 56)), poly((22, 8), (42, 8), (42, 14), (22, 14)),
                hole(rect(28, 22, 8, 26)), hole(rect(19, 31, 26, 8))],
    # cog
    'cat_misc': [p for i in range(8) for p in [line((32 + 18 * math.cos(i * math.pi / 4), 32 + 18 * math.sin(i * math.pi / 4)),
                                                     (32 + 27 * math.cos(i * math.pi / 4), 32 + 27 * math.sin(i * math.pi / 4)), w=9)]]
                + [disc(32, 32, 20), hole(disc(32, 32, 8))],
    # info panel stat rows (owner fix 2026-12-14, Bald's Tarkov crop: a small grey glyph before each stat name)
    # shield (resist / threshold / class)
    'st_shield': [poly((32, 4), (56, 12), (54, 34), (32, 60), (10, 34), (8, 12))],
    # wrench (condition)
    'st_cnd': [line((14, 50), (40, 24), w=9), ring(44, 20, 11, 7), hole(poly((44, 20), (60, 4), (62, 20)))],
    # kettlebell (weight)
    'st_wg': [ring(32, 18, 10, 6), poly((14, 30), (50, 30), (56, 58), (8, 58))],
    # 3 x 3 dots (value per weight)
    'st_vw': [disc(x, y, 6) for x in (14, 32, 50) for y in (14, 32, 50)],
    # crosshair (damage)
    'st_dmg': [ring(32, 32, 20, 5), line((32, 2), (32, 22)), line((32, 42), (32, 62)), line((2, 32), (22, 32)),
               line((42, 32), (62, 32)), disc(32, 32, 4)],
    # bolt (damage per second)
    'st_dps': [poly((38, 2), (12, 36), (30, 36), (24, 62), (52, 26), (34, 26), (44, 2))],
    # four-point star (an effect)
    'st_fx': [poly((32, 2), (39, 25), (62, 32), (39, 39), (32, 62), (25, 39), (2, 32), (25, 25))],
    # capsule (addiction)
    'st_add': [line((18, 46), (46, 18), w=20), hole(line((31, 33), (33, 31), w=3))],
    # item menu rows (M9, owner fix 21:4x): "i" (INSPECT), plus (ADD TO DEAL), a stack (AMOUNT), minus (REMOVE)
    'ctx_info': [disc(32, 12, 7), rect(25, 24, 14, 32), rect(19, 24, 8, 6), rect(19, 50, 26, 8)],
    'ctx_add': [rect(26, 8, 12, 48), rect(8, 26, 48, 12)],
    'ctx_amt': [rect(10, 8, 44, 12), rect(10, 26, 44, 12), rect(10, 44, 44, 12)],
    'ctx_rm': [rect(8, 26, 48, 12)],
    # owner request 2026-12-14: the INSPECT window's title glyph (Bald's Tarkov crop: a magnifying glass)
    'isp_glass': [ring(26, 26, 17, 7), line((38, 38), (56, 56), w=10)],
    # ">" - the row opens something
    'ctx_more': [line((18, 8), (44, 32), (18, 56), w=10)],
}


def draw(shapes):
    out = []
    for y in range(SIZE):
        for x in range(SIZE):
            n = 0
            for sy in range(4):
                for sx in range(4):
                    px, py = x + (sx + 0.5) / 4, y + (sy + 0.5) / 4
                    on = False
                    for s in shapes:
                        if s[0] == 'cut':
                            if on and hit(s[1], px, py):
                                on = False
                        elif hit(s, px, py):
                            on = True
                    n += on
            out.append(n * 255 // 16)
    return out


# ---- DDS writer: A8R8G8B8, mips
def write_dds(path, alpha):
    levels, size, a = [], SIZE, alpha
    while True:
        levels.append(a)
        if size == 1:
            break
        half = size // 2
        a = [(a[(2 * y) * size + 2 * x] + a[(2 * y) * size + 2 * x + 1] + a[(2 * y + 1) * size + 2 * x]
              + a[(2 * y + 1) * size + 2 * x + 1] + 2) // 4 for y in range(half) for x in range(half)]
        size = half
    head = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x8 | 0x20000, SIZE, SIZE,
                       SIZE * 4, 0, len(levels))
    pf = struct.pack('<IIIIIIII', 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack('<IIII4x', 0x1000 | 0x8 | 0x400000, 0, 0, 0)
    body = bytearray()
    for lv in levels:
        for v in lv:
            body += bytes((255, 255, 255, v))  # B G R A
    path.write_bytes(head + pf + caps + bytes(body))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # every PNG in icons_src too, not only the built-in names (new art textures need no edit here)
    extra = sorted(p.stem for p in SRC.glob('*.png') if p.stem not in NAMES) if SRC.is_dir() else []
    for name in tuple(NAMES) + tuple(extra):
        src = SRC / f'{name}.png'
        if src.exists():
            w, h, alpha = read_png(src)
            if (w, h) != (SIZE, SIZE):
                alpha = resize(w, h, alpha, SIZE)
            how = f'from {src.name} ({w} x {h})'
        else:
            alpha = draw(GLYPHS[name])
            how = 'placeholder'
        write_dds(OUT / f'{name}.dds', alpha)
        print(f'{name}.dds  {how}')


if __name__ == '__main__':
    sys.exit(main())
