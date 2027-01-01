"""The GEAR grid drawn by S.A.C.K.'s rules: art/gear_sackgrid.png.

0.32 (Bald: "inv block look stuff use same rule as sack and bank"). S.A.C.K. 1.2 / B.A.N.K. draw the item grid as
  SackPlate 10,12,13,150 under the whole grid, each cell SackCell 20,20,21,70 (cs - 1 square, 1 unit from the
  line on its left / top), a light at the top of each cell fading down (slot_down: white, alpha 255 -> 0 down the
  cell, tinted SackSlotLight 255,255,255,11) and the grid lines SackGridLine 35,35,35 solid, 1.34 units, on the
  gaps between the cells.
Here it is one picture (S.A.C.K.'s default colours) instead of 2 tiles a cell: 121 cells would be 242 tiles more.
The item cells on top take S.A.C.K.'s category colours at run time (GearPage.gek).
Run: python3 sackgrid.py  (then make.py). Sizes from gear_A.py (CS, COLS, ROWS + 1 - 0.33 smooth scroll), 2 px a unit.
"""
import os
import re

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PX = 2.0
PLATE = (10, 12, 13, 150)
CELL = (20, 20, 21, 70)
SLOT = (255, 255, 255, 11)
LINE = (35, 35, 35, 255)
LINE_W = 1.34


def over(dst, rgb, a):
    """straight-alpha 'over': dst (h, w, 4 float 0..1) gets colour rgb at alpha a (h, w or scalar)"""
    a = np.broadcast_to(np.asarray(a, np.float32), dst.shape[:2])[..., None]
    da = dst[..., 3:4]
    oa = a + da * (1 - a)
    col = np.where(oa > 0, (np.asarray(rgb, np.float32) * a + dst[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-6), 0)
    dst[..., :3] = col
    dst[..., 3:4] = oa


def main():
    src = open(os.path.join(HERE, 'gear_A.py')).read()
    cs, cols, rows = (float(v) for v in re.search(
        r'GRID_X, GRID_Y, CS, COLS, ROWS = [\d.]+, [\d.]+, ([\d.]+), ([\d.]+), ([\d.]+)', src).groups())
    # 0.33: one row more than the view - the picture scrolls with the grid (Gi/Gg), the row coming in shows under it
    cols, rows = int(cols), int(rows) + 1
    w, h = int(round(cs * cols * PX)), int(round(cs * rows * PX))
    img = np.zeros((h, w, 4), np.float32)
    over(img, np.array(PLATE[:3]) / 255, PLATE[3] / 255)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    ux, uy = (xs + 0.5) / PX, (ys + 0.5) / PX           # pixel centre in units
    cx, cy = ux % cs, uy % cs                            # place inside its cell
    inside = (cx >= 1) & (cy >= 1)
    over(img, np.array(CELL[:3]) / 255, np.where(inside, CELL[3] / 255, 0))
    fall = np.clip(1 - (cy - 1) / (cs - 1), 0, 1)        # slot_down: 1 at the cell's top, 0 at its foot
    over(img, np.array(SLOT[:3]) / 255, np.where(inside, fall * SLOT[3] / 255, 0))
    # lines on the inner gaps (k = 1 .. n - 1): 1.34 units centred on the 1-unit gap k * cs .. k * cs + 1
    lx = np.zeros((h, w), bool)
    for k in range(1, cols):
        lx |= np.abs(ux - (k * cs + 0.5)) <= LINE_W / 2
    for k in range(1, rows):
        lx |= np.abs(uy - (k * cs + 0.5)) <= LINE_W / 2
    over(img, np.array(LINE[:3]) / 255, np.where(lx, LINE[3] / 255, 0))
    out = os.path.join(HERE, 'art', 'gear_sackgrid.png')
    Image.fromarray((img * 255 + 0.5).clip(0, 255).astype(np.uint8), 'RGBA').save(out)
    print('%s: %d x %d px (%g x %g units, %d x %d cells of %g)' % (out, w, h, w / PX, h / PX, cols, rows, cs))


if __name__ == '__main__':
    main()
