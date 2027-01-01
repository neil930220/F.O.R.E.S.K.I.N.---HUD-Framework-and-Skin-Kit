"""The picked tab's solid white cell: art/blade_cell_white.png (and blade_cellL_white.png for the first tab).

0.32 (Bald: "navbar is not full white") made blade_*_white from the hover plates - their left edge is 30 units right of
the separator the dark bar has painted in, so a dark wedge showed. 0.33 used a plain rectangle - Bald 15:04: "ofc need
to be 斜邊形狀, that was the goal".
The bar: Band<n> (blade_lead / blade_tab, 186 units a slot) is a translucent dark plate with a painted diagonal
separator at its right end. A tab's visible cell runs from the separator on its left (the slot before: its right
edge - 186 units) to its own separator. Both edges come from the real art: the right edge of blade_tab_white.png
(which sits on the separator's left side, measured on the PC: 474 px at the top -> 536 px at the bottom, 3 px a unit).
blade_cell_white.png = 210 x 40 units at 3 px a unit, placed at tab x - 30: alpha = (inside the right edge) and (right
of the slot before's right edge, its exact antialias turned round - the two cells meet without a gap or a seam).
blade_cellL_white.png = 180 x 40 units placed at tab x 0, straight left edge (the first slot has no slot before it).
Run: python3 whiten.py  (then make.py).
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PX = 3          # px a unit in the blade art (540 px = 180 units)
SLOT = 186 * PX  # 558 px from one slot to the next
OFF = 30 * PX    # the picture starts 30 units left of the tab
W = OFF + 180 * PX  # 630 px = 210 units


def main():
    src = np.asarray(Image.open(os.path.join(HERE, 'art', 'blade_tab_white.png')).convert('RGBA')).astype(np.float32)
    a = src[..., 3]
    h, sw = a.shape
    half = sw // 2
    right = np.zeros_like(a)
    right[:, half:] = a[:, half:]   # only the right edge of the plate
    right[:, :half] = 255.0
    cell = np.zeros((h, W), np.float32)
    lead = np.zeros((h, W), np.float32)
    for p in range(W):
        x = p - OFF                  # tab px
        ra = right[:, x] if 0 <= x < sw else (np.full(h, 255.0) if x < 0 else np.zeros(h))
        xp = x + SLOT                # the same place in the slot before's own px
        la = 255.0 - right[:, xp] if 0 <= xp < sw else (np.zeros(h) if xp < 0 else np.full(h, 255.0))
        cell[:, p] = np.minimum(ra, la)
        lead[:, p] = ra
    lead = lead[:, OFF:]
    for name, alpha, off in (('blade_cell_white', cell, OFF), ('blade_cellL_white', lead, 0)):
        out = np.zeros((h, alpha.shape[1], 4), np.uint8)
        out[..., :3] = 255
        out[..., 3] = alpha.clip(0, 255).astype(np.uint8)
        Image.fromarray(out, 'RGBA').save(os.path.join(HERE, 'art', name + '.png'))
        rows = []
        for y in (0, h // 2, h - 1):
            xs = np.nonzero(alpha[y] > 128)[0]
            rows.append('y%d %d..%d' % (y, xs[0] - off, xs[-1] - off) if len(xs) else 'y%d none' % y)
        print('%s.png %d x %d, alpha>128 in tab px: %s' % (name, alpha.shape[1], h, ', '.join(rows)))


if __name__ == '__main__':
    main()
