"""Mask sheet + art sheet for make_tex_clean.py / make_tex_art.py from a colour-coded animation (GIF or frames).

  python3 tools/shaft/sheet_from_gif.py <anim.gif> <first> <last> <columns> <out folder>

Takes frames first..last (0-based, inclusive) of the animation - flat colour codes on black, as the user's
anim4.gif: red = helmet, green = body armour, blue = pack, white = the rest, dark ink lines - and writes, in
<columns> per row:
  stance_sheet.png            flat masks: red helmet, green armour, white the rest of the figure, black outside
  stance_sheet_hud_alpha.png  white RGBA, the drawing in the alpha: light parts opaque, ink see-through, the coloured
                              parts mid-grey (so they read as their own areas, as in the user's own hud_alpha sheets)
The figure's shape is everything that is not background, with the ink lines inside it filled in.
Only numpy + PIL."""
import os, sys
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

BG = 45          # max channel below this = background (or an ink line)
CLOSE = 2        # px: closing radius that bridges the outline before the holes are filled
PART_CLOSE = 3   # px: closing radius of the helmet / armour areas (takes in their own ink lines)
COLOUR_A = 0.5   # alpha of the coloured parts in the art sheet, times their brightness


def filt(m, size, kind):
    im = Image.fromarray((m * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MaxFilter(size) if kind == 'max' else ImageFilter.MinFilter(size))
    return np.asarray(im) > 127


def close(m, r):
    n = 2 * r + 1
    return filt(filt(m, n, 'max'), n, 'min')


def fill_holes(m):
    """True inside the outer boundary: flood the background from the border, the rest is the figure."""
    h, w = m.shape
    pad = np.zeros((h + 2, w + 2), np.uint8)
    pad[1:-1, 1:-1] = m * 255
    im = Image.fromarray(pad).copy()          # fromarray can be read-only: floodfill would do nothing
    ImageDraw.floodfill(im, (0, 0), 128)
    return (np.asarray(im)[1:-1, 1:-1] != 128)


def frame_maps(rgb):
    f = rgb.astype(np.float32) / 255.0
    R, G, B = f[..., 0], f[..., 1], f[..., 2]
    V = f.max(-1)
    mn = f.min(-1)
    sat = np.where(V > 0, (V - mn) / np.maximum(V, 1e-6), 0)
    luma = 0.299 * R + 0.587 * G + 0.114 * B
    fig = V * 255 > BG
    # drop specks: keep only what survives a small opening
    fig = filt(filt(fig, 3, 'min'), 3, 'max') | (fig & filt(fig, 5, 'min'))
    shape = fill_holes(close(fig, CLOSE))
    red = (R > 0.55) & (G < 0.4) & (B < 0.4)
    green = (G > 0.35) & (R < 0.35) & (B < 0.35)
    red = close(red, PART_CLOSE) & shape
    green = close(green, PART_CLOSE) & shape & ~red
    coloured = (sat > 0.45) & (V > 0.25)
    A = np.where(coloured, COLOUR_A * V, luma)
    A = np.where(shape, A, 0.0)
    return shape, red, green, A


def main():
    gif, first, last, cols, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    im = Image.open(gif)
    frames = []
    for k in range(first, last + 1):
        im.seek(k)
        frames.append(np.asarray(im.convert('RGB')))
    h, w = frames[0].shape[:2]
    n = len(frames)
    rows = (n + cols - 1) // cols
    mask = np.zeros((rows * h, cols * w, 3), np.uint8)
    art = np.zeros((rows * h, cols * w, 4), np.uint8)
    art[..., :3] = 255
    for i, fr in enumerate(frames):
        shape, red, green, A = frame_maps(fr)
        y, x = (i // cols) * h, (i % cols) * w
        cell = np.zeros((h, w, 3), np.uint8)
        cell[shape] = 255
        cell[green] = (0, 255, 0)
        cell[red] = (255, 0, 0)
        mask[y:y + h, x:x + w] = cell
        art[y:y + h, x:x + w, 3] = np.clip(np.round(A * 255), 0, 255).astype(np.uint8)
    os.makedirs(out, exist_ok=True)
    Image.fromarray(mask).save(os.path.join(out, 'stance_sheet.png'))
    Image.fromarray(art, 'RGBA').save(os.path.join(out, 'stance_sheet_hud_alpha.png'))
    print('%d frames (%d..%d), %d x %d cells of %d x %d' % (n, first, last, cols, rows, w, h))


main()
