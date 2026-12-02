"""EFT-style posture figure for the EFT skin, from a Gemini colour-coded sprite sheet.

  python3 tools/posture_figure/make_tex.py tools/posture_figure/sheet.png [out folder] [preview.png] [preview.gif]
  default out folder: eft/textures/FORESKIN/Skins/EFT/posture
sheet.png = the user's Gemini sheet (2026-12-02) with every pixel set to the nearest of its five flat colours
(black, white, red, green, blue) - the same masks as the original JPG, 22 KB instead of 500.

The sheet: a 3 x 3 grid, frame 0 (stand) top left ... 4 (crouch) centre ... 8 (prone) bottom right, flat colours
on black: helmet red, body armour green, everything else white (a blue backpack counts as body).
Writes four white BC2 (DXT3) pictures per frame, alpha = shape, 352 x 288 = 176 x 144 skin px at BaseHeight 1440:
  body_<i>.dds   the whole figure, filled (the skin tints it dark and see-through)
  line_<i>.dds   the outline + the diagonal hatching inside (the skin tints it bone)
  helmet_<i>.dds / armor_<i>.dds   the helmet / body armour: half-filled with an edge (tinted by condition)
Feet (lowest point) on one ground line; the back foot (leftmost point near the ground) on one x; one scale for all
frames, corrected per frame by the helmet's area (Gemini draws some frames a little smaller).
Only numpy + PIL, so it runs in the sandbox on the user's computer too."""
import os, sys, struct
import numpy as np
from PIL import Image, ImageFilter

GRID = (3, 3)            # columns, rows
CELL = (176, 144)        # skin px (BaseHeight 1440)
TEX = 2                  # texture px per skin px
SS = 4                   # supersampling while drawing
STAND_H = 136            # skin px: height of frame 0
GROUND = 3               # skin px from the bottom
BACK_X = 8               # skin px: where the back foot sits
LINE_W = 1.5             # skin px: outline
HATCH_P, HATCH_W, HATCH_A = 5.0, 2.0, 0.24   # skin px period / width, alpha of the hatching
EDGE_W, PART_A = 1.0, 0.5                    # helmet / armour: edge width, fill alpha


def bc2(a):
    """a: HxW float 0..1 alpha -> DXT3 blocks, colour white."""
    A4 = np.clip(np.round(a * 15.0), 0, 15).astype(np.uint8)
    H, W = A4.shape
    blk = A4.reshape(H // 4, 4, W // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    packed = (blk[:, 0::2] | (blk[:, 1::2] << 4)).astype(np.uint8)
    col = np.frombuffer(struct.pack('<HHI', 0xFFFF, 0xFFFF, 0), np.uint8)
    out = np.concatenate([packed, np.tile(col, (packed.shape[0], 1))], axis=1)
    return out.tobytes()


def write_dds(path, a):
    H, W = a.shape
    data = bc2(a)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT3', 0, 0, 0, 0, 0)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + data)


def box_count(m, r):
    """Number of set pixels in the (2r+1)^2 square around every pixel (summed-area table)."""
    p = np.pad(m.astype(np.int32), ((r + 1, r), (r + 1, r)))
    c = p.cumsum(0).cumsum(1)
    n = 2 * r + 1
    return c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]


def morph(m, size, op):
    """Square dilation ('max') / erosion ('min') of a bool mask, size = side of the square."""
    if size < 2:
        return m
    r = size // 2
    cnt = box_count(m, r)
    return cnt > 0 if op == 'max' else cnt == (2 * r + 1) ** 2


def close(m, size):
    return morph(morph(m, size, 'max'), size, 'min')


def fill_small_holes(m, max_area):
    """Background pockets not connected to the border and smaller than max_area become shape."""
    bg = ~m
    seed = np.zeros_like(m)
    seed[0, :] = bg[0, :]
    seed[-1, :] = bg[-1, :]
    seed[:, 0] = bg[:, 0]
    seed[:, -1] = bg[:, -1]
    holes = bg & ~grow(seed, bg)
    out = m.copy()
    while holes.any():
        ys, xs = np.nonzero(holes)
        one = np.zeros_like(m)
        one[ys[0], xs[0]] = True
        hole = grow(one, holes)
        if hole.sum() <= max_area:
            out |= hole
        holes &= ~hole
    return out


def grow(seed, inside):
    """All pixels of `inside` 4-connected to `seed`."""
    cur = seed & inside
    while True:
        n = cur.copy()
        n[1:, :] |= cur[:-1, :]
        n[:-1, :] |= cur[1:, :]
        n[:, 1:] |= cur[:, :-1]
        n[:, :-1] |= cur[:, 1:]
        n &= inside
        if (n == cur).all():
            return cur
        cur = n


def classify(rgb):
    R, G, B = (rgb[..., k].astype(np.int32) for k in range(3))
    mx = rgb.max(-1).astype(np.int32)
    shape = mx > 90
    red = (R > 150) & (G < 120) & (B < 120)
    green = (G > 150) & (R < 150) & (B < 150)
    return shape, red, green


def frames_from_sheet(path):
    rgb = np.asarray(Image.open(path).convert('RGB'))
    H, W = rgb.shape[:2]
    cw, ch = W / GRID[0], H / GRID[1]
    out = []
    for r in range(GRID[1]):
        for c in range(GRID[0]):
            x0, y0 = int(round(c * cw)), int(round(r * ch))
            x1, y1 = int(round((c + 1) * cw)), int(round((r + 1) * ch))
            cell = rgb[y0:y1, x0:x1]
            shape, red, green = classify(cell)
            # Gemini's thin black inner lines and small holes (eyes, belt) become body
            shape = close(shape, 5)
            shape = fill_small_holes(shape, 220)
            red = fill_small_holes(close(red, 5), 400) & shape
            green = fill_small_holes(close(green, 5), 400) & shape
            ys, xs = np.nonzero(shape)
            if len(ys) == 0:
                raise SystemExit('empty cell %d,%d' % (c, r))
            edge = shape[0, :].any() or shape[-1, :].any() or shape[:, 0].any() or shape[:, -1].any()
            if edge:
                print('warning: frame %d touches its cell border (cut off?)' % len(out))
            out.append(dict(shape=shape, red=red, green=green))
    return out


def place(frames):
    """Per frame: scale (source px -> skin px) and offset."""
    areas = np.array([f['red'].sum() for f in frames], np.float64)
    med = np.median(areas)
    h0 = np.nonzero(frames[0]['shape'].any(1))[0]
    stand_h = h0.max() - h0.min() + 1
    res = []
    for i, f in enumerate(frames):
        k = 1.0
        if areas[i] > 0:
            k = float(np.clip(np.sqrt(med / areas[i]), 0.9, 1.12))
        k0 = float(np.clip(np.sqrt(med / areas[0]), 0.9, 1.12)) if areas[0] > 0 else 1.0
        s = STAND_H / (stand_h * k0) * k
        ys, xs = np.nonzero(f['shape'])
        bottom = ys.max()
        band = ys >= bottom - 0.22 * stand_h
        back = xs[band].min()
        res.append((s, back, bottom))
    return res


def render(f, s, back, bottom):
    """Draw one frame at SS x texture size: returns dict of float 0..1 alpha maps at texture size."""
    k = TEX * SS
    Wt, Ht = CELL[0] * k, CELL[1] * k
    sc = s * k
    ox = BACK_X * k - back * sc
    oy = (CELL[1] - GROUND) * k - (bottom + 1) * sc

    def warp(m):
        h, w = m.shape
        im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
        big = im.resize((max(1, int(round(w * sc))), max(1, int(round(h * sc)))), Image.BILINEAR)
        can = Image.new('L', (Wt, Ht), 0)
        can.paste(big, (int(round(ox)), int(round(oy))))
        return np.asarray(can) > 127

    shape, red, green = warp(f['shape']), warp(f['red']), warp(f['green'])
    red &= shape
    green &= shape
    lw = int(round(LINE_W * k))
    inner = morph(shape, 2 * lw + 1, 'min')
    outline = shape & ~inner
    yy, xx = np.mgrid[0:Ht, 0:Wt]
    p, w = HATCH_P * k, HATCH_W * k
    stripes = ((xx + yy) % p) < w          # "/" lines, as in EFT
    hatch_in = morph(inner, 2 * int(0.5 * k) + 1, 'min')
    line = np.where(outline, 1.0, np.where(stripes & hatch_in, HATCH_A, 0.0))
    ew = max(1, int(round(EDGE_W * k)))

    def part(m):
        inn = morph(m, 2 * ew + 1, 'min')
        return np.where(m & ~inn, 1.0, np.where(m, PART_A, 0.0))

    def down(a):
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        return np.asarray(im.resize((CELL[0] * TEX, CELL[1] * TEX), Image.BOX)).astype(np.float32) / 255.0

    return dict(body=down(shape.astype(np.float32)), line=down(line), helmet=down(part(red)), armor=down(part(green)))


def tint(a, col, alpha=1.0):
    rgba = np.zeros(a.shape + (4,), np.float32)
    rgba[..., :3] = np.array(col, np.float32) / 255.0
    rgba[..., 3] = a * alpha
    return rgba


def over(dst, src):
    a = src[..., 3:4]
    dst[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a)
    return dst


def compose(lay, bg, hcol, acol, show_parts=(True, True)):
    h, w = lay['body'].shape
    img = np.zeros((h, w, 4), np.float32)
    img[..., :3] = np.array(bg, np.float32) / 255.0
    img = over(img, tint(lay['body'], (0, 0, 0), 0.55))
    img = over(img, tint(lay['line'], (208, 214, 220)))
    if show_parts[0]:
        img = over(img, tint(lay['helmet'], hcol))
    if show_parts[1]:
        img = over(img, tint(lay['armor'], acol))
    return Image.fromarray((img[..., :3] * 255).astype(np.uint8))


if __name__ == '__main__':
    sheet = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'eft/textures/FORESKIN/Skins/EFT/posture'
    os.makedirs(out, exist_ok=True)
    frames = frames_from_sheet(sheet)
    pl = place(frames)
    lays = []
    for i, (f, (s, back, bottom)) in enumerate(zip(frames, pl)):
        lay = render(f, s, back, bottom)
        lays.append(lay)
        for name, a in lay.items():
            write_dds(os.path.join(out, '%s_%d.dds' % (name, i)), a)
        print('frame %d: scale %.3f skin px per sheet px' % (i, s))
    if len(sys.argv) > 3:   # preview: all frames, three looks (good / worn / broken + no helmet), at 2x skin size
        bone, amber, danger = (208, 214, 220), (205, 160, 30), (225, 60, 55)
        rows = [((60, 62, 58), bone, bone, (True, True)),
                ((110, 120, 125), amber, danger, (True, True)),
                ((22, 22, 22), danger, amber, (False, True))]
        w, h = lays[0]['body'].shape[1], lays[0]['body'].shape[0]
        sheet_im = Image.new('RGB', (w * len(lays), h * len(rows)))
        for r, (bg, hc, ac, sp) in enumerate(rows):
            for i, lay in enumerate(lays):
                sheet_im.paste(compose(lay, bg, hc, ac, sp), (i * w, r * h))
        sheet_im.save(sys.argv[3])
    if len(sys.argv) > 4:   # animation stand -> prone -> stand, ~12 fps, skin size x2
        seq = list(range(len(lays))) + [len(lays) - 1] * 6 + list(range(len(lays) - 1, -1, -1)) + [0] * 6
        ims = [compose(lays[i], (40, 42, 40), (208, 214, 220), (205, 160, 30)) for i in seq]
        ims[0].save(sys.argv[4], save_all=True, append_images=ims[1:], duration=80, loop=0)
