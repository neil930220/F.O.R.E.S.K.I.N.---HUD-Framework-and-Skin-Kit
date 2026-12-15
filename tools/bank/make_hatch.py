#!/usr/bin/env python3
"""B.A.N.K. hatch -> bank/textures/FORESKIN/Addons/BANK/icons/hatch.dds (standard library only).

The cover over the grid the deal does not take from (BUY: the stash, SELL: the showcase). Owner fix 20:5x (Bald, an
Escape From Tarkov crop: "same stuff of the sack unsearch stuff, but 2 times the line"): S.A.C.K.'s unsearched-cell
hatch (FORESKIN-source/sack/textures/FORESKIN/Addons/SACK/hatch_soft.dds: 64 x 64, 4 soft diagonal stripes per cell,
alpha = g((x - y) mod 16)) with twice the stripes - 8 per B.A.N.K. cell.

The texture covers the whole 10 x 13 cell grid at zoom -1 (one cell = 64 texels, so 640 x 832) and the stripes run
at 45 degrees on screen. White, the alpha carries the stripes; the XML tints it. Uncompressed A8R8G8B8, no mips (the
grid is shown at about 1 : 1.4 at 1440p).

  python3 tools/bank/make_hatch.py              # the shipped texture
  python3 tools/bank/make_hatch.py --inspect    # the INSPECT window's picture backing (istripe.dds)
  python3 tools/bank/make_hatch.py --thick OUT  # a variant for comparison: SACK spacing, stripes twice as wide
"""
import math
import struct
import sys
from pathlib import Path

CELL, COLS, ROWS = 64, 10, 13
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'bank/textures/FORESKIN/Addons/BANK/icons/hatch.dds'

# hatch_soft.dds row 0, alpha (one 16-texel period); the stripe is the high part
SACK = (238, 221, 204, 170, 136, 85, 51, 34, 17, 34, 51, 85, 136, 170, 204, 221)


def profile(t, thick):
    """alpha at phase t in [0, 1) of a period"""
    if not thick:
        # the SACK profile, sampled linearly (period 8 texels: every other value)
        f = t * 16
        i = int(f) % 16
        a, b = SACK[i], SACK[(i + 1) % 16]
        return a + (b - a) * (f - int(f))
    # SACK spacing, stripe twice as wide: high for ~70 % of the period, soft edges
    d = min(t, 1 - t)          # 0 at the stripe's middle, 0.5 between stripes
    edge = 0.35
    if d <= edge - 0.06:
        return 238
    if d >= edge + 0.06:
        return 17
    return 17 + (238 - 17) * (edge + 0.06 - d) / 0.12


def build(thick):
    w, h = CELL * COLS, CELL * ROWS
    period = 16 if thick else 8
    alpha = bytearray(w * h)
    for y in range(h):
        row = y * w
        for x in range(w):
            # 2 x 2 supersampling against aliasing
            s = 0.0
            for oy in (0.25, 0.75):
                for ox in (0.25, 0.75):
                    t = ((x + ox) - (y + oy)) / period
                    s += profile(t - math.floor(t), thick)
            alpha[row + x] = int(s / 4 + 0.5)
    return w, h, alpha


def build_inspect(w=478, h=230, period=13):
    """Owner request 2026-12-14 (Bald's Tarkov inspect crop): the INSPECT window's picture backing, istripe.dds -
    one texel per unit of the 478 x 230 picture area (gen_frame.py ISP_*), so the stripes stay at 45 degrees; wide
    soft stripes (about half the period), period 13 units like the crop's ~20 px at 724 px.
    Owner fix 22:2x (Bald: "make middle this bit white"): a soft light behind the item - measured in the crop, the
    stripes are ~45 grey at the middle (a little below it), ~5 at 80 % of the half width, ~2 at the top / bottom:
    glow = exp(-(2.6 dx^2 + 4.2 dy^2)) (a little wider than measured: in the preview it read darker), dx / dy from the middle in half sizes; alpha = glow x (0.25 + 0.75 stripe), so
    the gaps get a faint light too. Tinted by ISP_STRIPE."""
    alpha = bytearray(w * h)
    for y in range(h):
        for x in range(w):
            s = 0.0
            for oy in (0.25, 0.75):
                for ox in (0.25, 0.75):
                    t = ((x + ox) - (y + oy)) / period
                    t -= math.floor(t)
                    d = min(t, 1 - t)
                    s += 255 if d <= 0.2 else 0 if d >= 0.3 else 255 * (0.3 - d) / 0.1
            dx = (x + 0.5 - w / 2) / (w / 2)
            dy = (y + 0.5 - h * 0.55) / (h / 2)
            glow = math.exp(-(2.6 * dx * dx + 4.2 * dy * dy))
            alpha[y * w + x] = int(glow * (0.25 * 255 + 0.75 * s / 4) + 0.5)
    return w, h, alpha


def write_dds(path, w, h, alpha):
    head = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x8, h, w, w * 4, 0, 1)
    pf = struct.pack('<IIIIIIII', 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    body = bytearray(w * h * 4)
    body[0::4] = b'\xff' * (w * h)
    body[1::4] = b'\xff' * (w * h)
    body[2::4] = b'\xff' * (w * h)
    body[3::4] = alpha
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(head + pf + caps + bytes(body))


def main(argv):
    if '--inspect' in argv:
        rest = [a for a in argv if a != '--inspect']
        out = Path(rest[0]) if rest else OUT.with_name('istripe.dds')
        w, h, alpha = build_inspect()
        write_dds(out, w, h, alpha)
        print(f'{out}  {w} x {h}  inspect stripes')
        return
    thick = '--thick' in argv
    rest = [a for a in argv if a != '--thick']
    out = Path(rest[0]) if rest else OUT
    w, h, alpha = build(thick)
    write_dds(out, w, h, alpha)
    print(f'{out}  {w} x {h}  {"thick" if thick else "2x SACK stripes"}')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
