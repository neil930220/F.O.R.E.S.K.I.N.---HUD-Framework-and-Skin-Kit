"""Inner-line sheet for make_tex_clean.py from a coloured drawing that lines up with the mask sheet.

  python3 tools/shaft/lines_from_art.py <mask sheet.png> <art sheet.png> <out lines.png>

The art sheet (e.g. the user's stance_sheet_nv.png) has the same size and cells as the mask sheet. A line is a pixel
clearly darker than the morphological closing of the drawing (thin ink only - big dark areas are not lines), inside the figure's mask, not on its
edge. Writes white lines on black, the size of the sheets. Only numpy + PIL."""
import sys
import numpy as np
from PIL import Image, ImageFilter

RADIUS = 3         # px: lines up to about 2 x RADIUS wide are found
DROP = 0.25        # how much darker than that surface a line is (0..1)
EDGE = 4           # px kept free inside the mask edge (the outline is drawn from the mask)

mask_p, art_p, out_p = sys.argv[1:4]
m = np.asarray(Image.open(mask_p).convert('RGB')).max(-1) > 90
art = Image.open(art_p).convert('L')
if art.size != (m.shape[1], m.shape[0]):
    sys.exit('art %s and mask %s differ in size' % (art.size, (m.shape[1], m.shape[0])))
L = np.asarray(art).astype(np.float32) / 255.0
closed = art.filter(ImageFilter.MaxFilter(2 * RADIUS + 1)).filter(ImageFilter.MinFilter(2 * RADIUS + 1))
ink = (np.asarray(closed).astype(np.float32) / 255.0 - L) > DROP
inner = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * EDGE + 1))) > 127
lines = ink & inner
Image.fromarray((lines * 255).astype(np.uint8)).save(out_p)
print('lines: %.1f%% of the figure' % (100.0 * lines.sum() / max(1, m.sum())))
