"""Figure pictures for a S.H.A.F.T.-style addon from a CLEANED mask sheet (the user's clean_stance_sheet.py output).

  python3 tools/shaft/make_tex_clean.py [--grid CxR] [--tex N] [--inner A] [--style lines|eft] [--tone art.png] <stance_sheet.png> <stance_sheet_lines.png> <out folder> [preview.png] [preview.gif]

--grid: columns x rows of the sheet (3x3 when left out), frames read left to right, top to bottom (4x3 = 12 frames).
--tex: texture px per skin px (2 when left out; 3 = sharper when the figure is scaled up, 2.25 x the file size).
--inner: how strong the inner lines are, 0 .. 1 (0.6 when left out).
--tone: the coloured drawing (e.g. stance_sheet_nv.png): also writes tone_<i>.dds, its light parts, drawn faint
  over the dark body so the drawing's shaded areas (a dark jacket, stockings) read as their own.
--style eft: outline + diagonal hatching instead of the drawing's lines (lines sheet: pass -).
The lines sheet may be a whole multiple of the mask sheet's size (lines_from_art.py --up 2): finer lines.

stance_sheet.png: GRID cells (3 x 3 by default), flat colours on black - red = helmet / headset, green = body armour / jacket,
everything else that is not black = body (white, blue pack, yellow hair ...). The cleaning script has already put
every frame at one scale, on one ground line, with the head on one x.
stance_sheet_lines.png: the same cells, white = the drawing's inner lines (may be left out: pass "-").
Writes four white BC2 (DXT3) pictures per frame, alpha = shape, 2 texture px per skin px:
  body_<i>.dds   the whole figure, filled (the addon tints it dark and see-through)
  line_<i>.dds   outline + inner lines + a faint glow (tinted with the skin's line colour)
  helmet_<i>.dds / armor_<i>.dds   the red / green part: half-filled with an edge (tinted by condition)
CELL_H = the cell's height in skin px (the width follows the sheet's cells). Only numpy + PIL."""
import os, sys, struct
import numpy as np
from PIL import Image, ImageFilter

GRID = (3, 3)
CELL_H = 152          # skin px (BaseHeight 1440); a 768 x 512 cell gives 228 x 152
TEX = 2               # texture px per skin px
UP = 2                # the masks are worked on at UP x the sheet's size
LINE_W = 1.4          # skin px: outline
INNER_A = 0.6         # alpha of the inner lines
GLOW_R, GLOW_A = 1.6, 0.30   # skin px radius / alpha of the glow around the outline
EDGE_W, PART_A = 1.0, 0.5    # helmet / armour: edge width, fill alpha
TONE = None            # --tone <art sheet>: writes tone_<i>.dds, the drawing's light parts (see below)
TONE_A = 0.22          # preview only: how strong the tone layer is drawn (the addon sets it with its Color alpha)
STYLE = 'lines'       # 'lines': outline + inner lines + glow; 'eft': outline + "/" hatching (the S.H.A.F.T. / EFT look)
HATCH_P, HATCH_W, HATCH_A = 5.0, 2.0, 0.24   # eft: skin px period / width, alpha of the hatching


def bc2(a):
    A4 = np.clip(np.round(a * 15.0), 0, 15).astype(np.uint8)
    H, W = A4.shape
    blk = A4.reshape(H // 4, 4, W // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    packed = (blk[:, 0::2] | (blk[:, 1::2] << 4)).astype(np.uint8)
    col = np.frombuffer(struct.pack('<HHI', 0xFFFF, 0xFFFF, 0), np.uint8)
    return np.concatenate([packed, np.tile(col, (packed.shape[0], 1))], axis=1).tobytes()


def write_dds(path, a):
    H, W = a.shape
    data = bc2(a)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT3', 0, 0, 0, 0, 0)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + data)


def box_count(m, r):
    p = np.pad(m.astype(np.int32), ((r + 1, r), (r + 1, r)))
    c = p.cumsum(0).cumsum(1)
    n = 2 * r + 1
    return c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]


def erode(m, r):
    return m if r < 1 else box_count(m, r) == (2 * r + 1) ** 2


def up(m):
    """A bool mask at UP x its size, with smooth edges."""
    h, w = m.shape
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    return np.asarray(im.resize((w * UP, h * UP), Image.BILINEAR)) > 127


def frames(sheet, lines):
    rgb = np.asarray(Image.open(sheet).convert('RGB')).astype(np.int32)
    H, W = rgb.shape[:2]
    # --tone: the coloured drawing (same size as the mask sheet), its brightness inside the figure, 0..1 (99th pct = 1)
    if TONE:
        tl = np.asarray(Image.open(TONE).convert('L')).astype(np.float32)
        top = max(1.0, float(np.percentile(tl[rgb.max(-1) > 90], 99)))
        toni = Image.fromarray(np.clip(tl / top * 255, 0, 255).astype(np.uint8))
    # the lines sheet: white lines on black, soft edges kept; it may be a multiple of the mask sheet's size (more detail)
    lni = Image.open(lines).convert('L') if lines != '-' else Image.new('L', (W, H), 0)
    lcw, lch = lni.size[0] // GRID[0], lni.size[1] // GRID[1]
    cw, ch = W // GRID[0], H // GRID[1]
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    shape = rgb.max(-1) > 90
    red = (R > 150) & (G < 120) & (B < 120)
    green = (G > 150) & (R < 150) & (B < 150)
    out = []
    for r in range(GRID[1]):
        for c in range(GRID[0]):
            s = (slice(r * ch, (r + 1) * ch), slice(c * cw, (c + 1) * cw))
            out.append(dict(shape=shape[s], red=red[s] & shape[s], green=green[s] & shape[s],
                            lines=lni.crop((c * lcw, r * lch, (c + 1) * lcw, (r + 1) * lch)),
                            tone=toni.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch)) if TONE else None))
    return out, cw, ch


def render(f, cw, ch):
    k = ch * UP / CELL_H                      # worked px per skin px
    tw = int(round(cw * CELL_H * TEX / ch / 4)) * 4      # DXT blocks: a multiple of 4
    th = CELL_H * TEX
    shape, red, green = up(f['shape']), up(f['red']), up(f['green'])
    red &= shape
    green &= shape
    lines = np.asarray(f['lines'].resize((cw * UP, ch * UP), Image.LANCZOS)).astype(np.float32) / 255.0
    lw = max(1, int(round(LINE_W * k / 2)))   # erode radius: a band of about LINE_W
    outline = shape & ~erode(shape, lw * 2)
    lines = np.clip(lines, 0, 1) * erode(shape, lw)
    glow = np.asarray(Image.fromarray((shape * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(GLOW_R * k))).astype(np.float32) / 255.0
    glow = np.where(shape, 0.0, np.clip(glow * 2.0, 0, 1) * GLOW_A)
    if STYLE == 'eft':
        yy, xx = np.mgrid[0:shape.shape[0], 0:shape.shape[1]]
        stripes = ((xx + yy) % (HATCH_P * k)) < HATCH_W * k
        hatch_in = erode(shape, lw * 2 + max(1, int(round(0.5 * k))))
        line = np.where(outline, 1.0, np.where(stripes & hatch_in, HATCH_A, 0.0))
    else:
        line = np.maximum(np.maximum(outline * 1.0, lines * INNER_A), glow)
    ew = max(1, int(round(EDGE_W * k)))

    def part(m):
        return np.where(m & ~erode(m, ew), 1.0, np.where(m, PART_A, 0.0))

    def down(a):
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        return np.asarray(im.resize((tw, th), Image.BOX)).astype(np.float32) / 255.0

    out = dict(body=down(shape.astype(np.float32)), line=down(line), helmet=down(part(red)), armor=down(part(green)))
    if f.get('tone') is not None:
        # the light parts of the drawing (skin, shirt, boots) lighter than its dark ones (jacket, stockings, hair
        # shading): the addon draws it faint over the dark body, so areas the drawing shades read as their own
        tone = np.asarray(f['tone'].resize((cw * UP, ch * UP), Image.LANCZOS)).astype(np.float32) / 255.0
        out['tone'] = down(np.clip(tone, 0, 1) * erode(shape, lw * 2))
    return out


def over(dst, a, col, alpha=1.0):
    a = (a * alpha)[..., None]
    return np.array(col, np.float32) / 255.0 * a + dst * (1 - a)


def compose(lay, bg, linecol, hcol, acol, parts=(True, True)):
    img = np.zeros(lay['body'].shape + (3,), np.float32) + np.array(bg, np.float32) / 255.0
    img = over(img, lay['body'], (0, 0, 0), 0.55)
    if 'tone' in lay: img = over(img, lay['tone'], linecol, TONE_A)
    if parts[1]: img = over(img, lay['armor'], acol)
    if parts[0]: img = over(img, lay['helmet'], hcol)
    img = over(img, lay['line'], linecol)
    return Image.fromarray((img * 255).astype(np.uint8))


if __name__ == '__main__':
    while len(sys.argv) > 2 and sys.argv[1].startswith('--'):
        opt, val = sys.argv[1], sys.argv[2]
        if opt == '--grid':
            GRID = tuple(int(v) for v in val.lower().split('x'))
        elif opt == '--tex':
            TEX = int(val)
        elif opt == '--inner':
            INNER_A = float(val)
        elif opt == '--style':
            STYLE = val
        elif opt == '--tone':
            TONE = val
        elif opt == '--tone-a':
            TONE_A = float(val)
        else:
            sys.exit('unknown option ' + opt)
        del sys.argv[1:3]
    sheet, lines, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    fr, cw, ch = frames(sheet, lines)
    lays = []
    for i, f in enumerate(fr):
        lay = render(f, cw, ch)
        lays.append(lay)
        for name, a in lay.items():
            write_dds(os.path.join(out, '%s_%d.dds' % (name, i)), a)
    h, w = lays[0]['body'].shape
    print('%d frames, pictures %d x %d = %d x %d skin px' % (len(lays), w, h, w // TEX, h // TEX))
    if len(sys.argv) > 4:
        bone, amber, danger, hud = (208, 214, 220), (205, 160, 30), (225, 60, 55), (255, 182, 66)
        rows = [((60, 62, 58), bone, bone, bone, (True, True)), ((110, 120, 125), bone, amber, danger, (True, True)),
                ((22, 22, 22), hud, hud, hud, (False, True))]
        gc, gr = GRID
        im = Image.new('RGB', (w * gc, h * gr * len(rows)))
        for r, (bg, lc, hc, ac, sp) in enumerate(rows):
            for i, lay in enumerate(lays):
                im.paste(compose(lay, bg, lc, hc, ac, sp), ((i % gc) * w, r * gr * h + (i // gc) * h))
        im.save(sys.argv[4])
    if len(sys.argv) > 5:
        n = len(lays)
        seq = list(range(n)) + [n - 1] * 6 + list(range(n - 1, -1, -1)) + [0] * 6
        ims = [compose(lays[i], (40, 42, 40), (208, 214, 220), (208, 214, 220), (205, 160, 30)) for i in seq]
        ims[0].save(sys.argv[5], save_all=True, append_images=ims[1:], duration=80, loop=0)
