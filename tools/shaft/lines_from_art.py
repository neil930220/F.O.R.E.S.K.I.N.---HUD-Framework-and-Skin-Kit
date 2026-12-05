"""Inner-line sheet for make_tex_clean.py from a coloured drawing that lines up with the mask sheet.

  python3 tools/shaft/lines_from_art.py [--up N] [--lo L] [--hi H] <mask sheet.png> <art sheet.png> <out lines.png>

The art sheet (e.g. the user's stance_sheet_nv.png) has the same size and cells as the mask sheet. A line is ink:
a pixel darker than the morphological closing of the drawing (max then min filter), so thin strokes count and big
dark areas do not. The lines keep their soft edges (grey = partly ink), inside the figure's mask minus a thin edge
(the outline is drawn from the mask). --up N works at N x the sheet's size (Lanczos) and writes the lines that big:
smoother, finer strokes; --lo / --hi: lower = fainter strokes count too (make_tex_clean.py takes a lines sheet that is a whole multiple of the mask sheet).
White lines on black. Only numpy + PIL."""
import sys
import numpy as np
from PIL import Image, ImageFilter

RADIUS = 3         # sheet px: strokes up to about 2 x RADIUS wide are found
LO, HI = 0.10, 0.32  # darker than the closing by LO = no ink, by HI or more = full ink
EDGE = 3           # sheet px kept free inside the mask edge

UPN = 1
while len(sys.argv) > 2 and sys.argv[1].startswith('--'):
    if sys.argv[1] == '--up':
        UPN = int(sys.argv[2])
    elif sys.argv[1] == '--lo':
        LO = float(sys.argv[2])
    elif sys.argv[1] == '--hi':
        HI = float(sys.argv[2])
    else:
        sys.exit('unknown option ' + sys.argv[1])
    del sys.argv[1:3]
mask_p, art_p, out_p = sys.argv[1:4]
mimg = Image.open(mask_p).convert('RGB')
art = Image.open(art_p).convert('L')
if art.size != mimg.size:
    sys.exit('art %s and mask %s differ in size' % (art.size, mimg.size))
W, H = art.size[0] * UPN, art.size[1] * UPN
if UPN > 1:
    art = art.resize((W, H), Image.LANCZOS)
m = np.asarray(mimg).max(-1) > 90
mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * EDGE + 1))
inner = np.asarray(mi.resize((W, H), Image.BILINEAR)).astype(np.float32) / 255.0
r = RADIUS * UPN
closed = art.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.MinFilter(2 * r + 1))
d = (np.asarray(closed).astype(np.float32) - np.asarray(art).astype(np.float32)) / 255.0
ink = np.clip((d - LO) / (HI - LO), 0, 1) * inner
Image.fromarray((ink * 255).round().astype(np.uint8)).save(out_p)
print('lines: %d x %d, %.1f%% of the figure' % (W, H, 100.0 * (ink > 0.5).sum() / max(1, (inner > 0.5).sum())))
