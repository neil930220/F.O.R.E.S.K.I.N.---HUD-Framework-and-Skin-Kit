"""Figure pictures for a S.H.A.F.T.-style addon in the "clear" style: the drawing itself, not a silhouette.

  python3 tools/shaft/make_tex_art.py [--grid CxR] [--tex T] <mask sheet.png> <art sheet.png> <out folder>
                                      [preview.png] [preview.gif]

mask sheet: flat colours on black - red = helmet / headset, green = body armour / jacket, anything else that is not
black = the figure (as for make_tex_clean.py).
art sheet: the same size and cells, RGBA, white with the drawing in the alpha (the user's stance_sheet_hud_alpha.png):
light parts opaque, the ink lines see-through.
--grid: columns x rows (3x3 when left out). --tex: texture px per skin px (when left out: the sheet's own cell size,
so no resampling - its full detail).
Writes per frame (BC3 / DXT5, white, alpha = picture, with mipmaps so a figure shown smaller than its texture
stays clean):
  shadow_<i>.dds   the figure's shape, a little wider and soft (the addon tints it dark: the ink lines read on a
                   bright background, and the edge stands out)
  art_<i>.dds      the drawing without the headset and the jacket (tinted bone)
  helmet_<i>.dds   the drawing of the headset only, armor_<i>.dds the jacket only (tinted by condition)
CELL_H = the cell's height in skin px. Only numpy + PIL."""
import os, sys, struct
import numpy as np
from PIL import Image, ImageFilter

GRID = (3, 3)
CELL_H = 152          # skin px (BaseHeight 1440)
TEX = None            # texture px per skin px; None = the sheet's cell size
PART_FLOOR = 0.30     # headset / jacket: at least this opaque inside their area, so the condition colour reads
SHADOW_GROW = 2.0     # skin px the shadow reaches past the figure
SHADOW_SOFT = 1.2     # skin px blur of the shadow
MIN_MIP = 16          # smallest mipmap side


# ---------------------------------------------------------------- DDS (BC3 / DXT5, colour white)
def bc3(a8):
    """a8: HxW uint8 alpha, H and W multiples of 4 -> DXT5 blocks, colour white."""
    H, W = a8.shape
    blk = a8.reshape(H // 4, 4, W // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.int32)
    a0 = blk.max(1)
    a1 = blk.min(1)
    pal = np.empty((blk.shape[0], 8), np.int32)
    pal[:, 0] = a0
    pal[:, 1] = a1
    for j in range(2, 8):
        pal[:, j] = ((8 - j) * a0 + (j - 1) * a1 + 3) // 7
    idx = np.abs(blk[:, :, None] - pal[:, None, :]).argmin(2).astype(np.uint64)
    bits = np.zeros(blk.shape[0], np.uint64)
    for i in range(16):
        bits |= idx[:, i] << np.uint64(3 * i)
    out = np.zeros((blk.shape[0], 16), np.uint8)
    out[:, 0] = a0
    out[:, 1] = a1
    for b in range(6):
        out[:, 2 + b] = ((bits >> np.uint64(8 * b)) & np.uint64(0xFF)).astype(np.uint8)
    out[:, 8:16] = np.frombuffer(struct.pack('<HHI', 0xFFFF, 0xFFFF, 0), np.uint8)
    return out.tobytes()


def mips(a):
    """a: HxW float 0..1 -> the levels (uint8), halving while both sides stay multiples of 4 and >= MIN_MIP."""
    lv = [a]
    while True:
        h, w = lv[-1].shape
        if h % 8 or w % 8 or h // 2 < MIN_MIP or w // 2 < MIN_MIP:
            break
        lv.append(lv[-1].reshape(h // 2, 2, w // 2, 2).mean((1, 3)))
    return [np.clip(np.round(x * 255), 0, 255).astype(np.uint8) for x in lv]


def write_dds(path, a):
    levels = mips(a)
    H, W = a.shape
    data = b''.join(bc3(x) for x in levels)
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000 | (0x20000 if len(levels) > 1 else 0)
    caps = 0x1000 | ((0x8 | 0x400000) if len(levels) > 1 else 0)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, flags, H, W, W * H, 0, len(levels))
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT5', 0, 0, 0, 0, 0)
    cp = struct.pack('<IIII4x', caps, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + pf + cp + data)


# ---------------------------------------------------------------- pictures
def blur(a, r):
    if r <= 0:
        return a
    im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im).astype(np.float32) / 255.0


def grow(m, r):
    if r < 1:
        return m
    n = 2 * int(r) + 1
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(n))) > 127


def cells(mask_p, art_p):
    rgb = np.asarray(Image.open(mask_p).convert('RGB')).astype(np.int32)
    art = Image.open(art_p).convert('RGBA')
    if art.size != (rgb.shape[1], rgb.shape[0]):
        sys.exit('art %s and mask %s differ in size' % (art.size, (rgb.shape[1], rgb.shape[0])))
    A = np.asarray(art)[..., 3].astype(np.float32) / 255.0
    H, W = A.shape
    cw, ch = W // GRID[0], H // GRID[1]
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    shape = rgb.max(-1) > 90
    red = (R > 150) & (G < 120) & (B < 120)
    green = (G > 150) & (R < 150) & (B < 150)
    out = []
    for r in range(GRID[1]):
        for c in range(GRID[0]):
            s = (slice(r * ch, (r + 1) * ch), slice(c * cw, (c + 1) * cw))
            out.append(dict(A=A[s], shape=shape[s] | (A[s] > 0.15), red=red[s], green=green[s]))
    return out, cw, ch


def render(f, cw, ch):
    tex = TEX if TEX else ch / CELL_H
    th = int(round(CELL_H * tex / 4)) * 4
    tw = int(round(cw * th / ch / 4)) * 4
    k = th / CELL_H                                   # texture px per skin px
    def fit(a, resample=Image.LANCZOS):
        if a.shape == (th, tw):
            return a.astype(np.float32)
        im = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).resize((tw, th), resample)
        return np.asarray(im).astype(np.float32) / 255.0
    A = fit(f['A'])
    shape = fit(f['shape'].astype(np.float32), Image.BILINEAR) > 0.5
    red = blur(fit(f['red'].astype(np.float32), Image.BILINEAR), 0.6 * k / 2)
    green = blur(fit(f['green'].astype(np.float32), Image.BILINEAR), 0.6 * k / 2)
    green = green * (1 - red)
    parts = np.clip(red + green, 0, 1)
    def part(m):
        return m * (PART_FLOOR + (1 - PART_FLOOR) * A) * (A > 0.02) + m * PART_FLOOR * (A <= 0.02) * shape
    shadow = blur(grow(shape, SHADOW_GROW * k).astype(np.float32), SHADOW_SOFT * k)
    return dict(shadow=shadow, art=A * (1 - parts), helmet=part(red), armor=part(green)), tw, th


# ---------------------------------------------------------------- preview
def over(dst, a, col):
    a = np.clip(a, 0, 1)[..., None] * (col[3] / 255.0 if len(col) > 3 else 1.0)
    return np.array(col[:3], np.float32) / 255.0 * a + dst * (1 - a)


def compose(lay, bg, hcol, acol, worn=(True, True)):
    img = np.zeros(lay['art'].shape + (3,), np.float32) + np.array(bg, np.float32) / 255.0
    bare = (208, 214, 220, 90)
    img = over(img, lay['shadow'], (0, 0, 0, 150))
    img = over(img, lay['art'], (208, 214, 220))
    img = over(img, lay['armor'], acol if worn[1] else bare)
    img = over(img, lay['helmet'], hcol if worn[0] else bare)
    return Image.fromarray((img * 255).astype(np.uint8))


if __name__ == '__main__':
    while len(sys.argv) > 2 and sys.argv[1].startswith('--'):
        opt, val = sys.argv[1], sys.argv[2]
        if opt == '--grid':
            GRID = tuple(int(v) for v in val.lower().split('x'))
        elif opt == '--tex':
            TEX = float(val)
        else:
            sys.exit('unknown option ' + opt)
        del sys.argv[1:3]
    mask_p, art_p, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    fr, cw, ch = cells(mask_p, art_p)
    lays = []
    for i, f in enumerate(fr):
        lay, tw, th = render(f, cw, ch)
        lays.append(lay)
        for name, a in lay.items():
            write_dds(os.path.join(out, '%s_%d.dds' % (name, i)), a)
    sw = int(round(tw * CELL_H / th))
    print('%d frames, pictures %d x %d (%d mipmaps) = %d x %d skin px' % (len(lays), tw, th, len(mips(lays[0]['art'])), sw, CELL_H))
    bone, amber, danger = (208, 214, 220), (205, 160, 30), (225, 60, 55)
    if len(sys.argv) > 4:
        gc, gr = GRID
        # rows: dark ground / bright sky, everything good / worn + broken / nothing worn; then the real size (1440p)
        rows = [((45, 47, 45), bone, bone, (True, True)), ((175, 185, 195), amber, danger, (True, True)),
                ((90, 80, 60), bone, bone, (False, False))]
        im = Image.new('RGB', (tw * gc, th * gr * len(rows)))
        for r, (bg, hc, ac, wn) in enumerate(rows):
            for i, lay in enumerate(lays):
                im.paste(compose(lay, bg, hc, ac, wn), ((i % gc) * tw, r * gr * th + (i // gc) * th))
        im.save(sys.argv[4])
        small = Image.new('RGB', (sw * gc, CELL_H * gr * 2))
        for r, bg in enumerate([(45, 47, 45), (175, 185, 195)]):
            for i, lay in enumerate(lays):
                p = compose(lay, bg, bone, amber).resize((sw, CELL_H), Image.BOX)
                small.paste(p, ((i % gc) * sw, r * gr * CELL_H + (i // gc) * CELL_H))
        root, ext = os.path.splitext(sys.argv[4])
        small.save(root + '_1440p' + ext)
    if len(sys.argv) > 5:
        n = len(lays)
        seq = list(range(n)) + [n - 1] * 6 + list(range(n - 1, -1, -1)) + [0] * 6
        ims = [compose(lays[i], (45, 47, 45), bone, amber) for i in seq]
        ims[0].save(sys.argv[5], save_all=True, append_images=ims[1:], duration=70, loop=0)
