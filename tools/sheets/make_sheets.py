"""Flip-book sprite sheets (memory trim, FORESKIN 1.5.0).

A flip-book widget (Frames= + Texture=..._#.dds) used to be one image tile per frame (24 for a posture layer, 30 for a
clock digit). With a sheet it is ONE tile: Icon.gek points it at <base>_sheet.dds and picks the frame with the game's
cropx / cropy traits (texture offset in tile units) and zoom (texture size = its pixels x zoom / 100) - worked out
from TileImage's UV code (decomp tile_ob1_variant.cpp, RenderTile::Tile_UpdateTile; cropx = trait 4032, cropy = 4031).

For every frame set <base>_0.dds .. <base>_<N-1>.dds (same size, DXT3 or DXT5) under the given folders this writes
  <base>_sheet.dds   the frames in a grid, copied block for block (lossless: no new compression). A cell is the frame
                     rounded up to whole 4x4 blocks plus one clear block right and below (no bleeding between frames
                     when the game filters the picture). At most 4096 wide and high.
  <mod>/config/FORESKIN/Sheets/<path of the sheet under textures/ without .dds>.ini
                     [Sheet] Grid=N,Cols,FrameW,FrameH,CellW,CellH - Icon.gek reads it; no file = the old frame tiles.
and with --preview a png of every sheet (scaled down, cell lines in grey) for checking by eye.

    python3 tools/sheets/make_sheets.py <mod folder> <folder under textures/ to scan> [...] [--preview out_dir]
e.g. python3 tools/sheets/make_sheets.py eft FORESKIN/Skins/EFT/clock FORESKIN/Skins/EFT/notify FORESKIN/Skins/EFT/shaft/figure
"""
import os, re, sys, struct, math

MAX = 4096


def read_dds(p):
    b = open(p, 'rb').read()
    assert b[:4] == b'DDS ', p
    h, w = struct.unpack_from('<II', b, 12)
    pf_flags, fourcc = struct.unpack_from('<I4s', b, 80)
    if fourcc not in (b'DXT3', b'DXT5'):
        return None
    bw, bh = (w + 3) // 4, (h + 3) // 4
    data = b[128:128 + bw * bh * 16]
    assert len(data) == bw * bh * 16, p
    return w, h, fourcc, data


def write_dds(p, w, h, fourcc, data):
    hdr = bytearray(128)
    hdr[0:4] = b'DDS '
    # size, flags (caps | height | width | pixelformat | linearsize), height, width, linear size, depth, mips
    struct.pack_into('<IIIIIII', hdr, 4, 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, h, w, len(data), 0, 1)
    struct.pack_into('<II4s', hdr, 76, 32, 0x4, fourcc)          # pixel format: size, FOURCC, the code
    struct.pack_into('<I', hdr, 108, 0x1000)                      # caps: texture
    open(p, 'wb').write(bytes(hdr) + data)


def clear_block(fourcc):
    # DXT3: 64 bits of 4-bit alpha (all 0) + a colour block; DXT5: alpha endpoints 0, 0 and indices 0 = alpha 0
    return bytes(16)


def build(mod, rel, preview):
    tdir = os.path.join(mod, 'textures', rel)
    sets = {}
    for root, _, files in os.walk(tdir):
        for f in files:
            m = re.match(r'(.+)_(\d+)\.dds$', f, re.I)
            if m:
                sets.setdefault((root, m.group(1)), {})[int(m.group(2))] = os.path.join(root, f)
    made = []
    for (root, base), frames in sorted(sets.items()):
        n = len(frames)
        if n < 2 or sorted(frames) != list(range(n)):
            continue
        dds = [read_dds(frames[i]) for i in range(n)]
        if any(d is None for d in dds) or len({(d[0], d[1], d[2]) for d in dds}) != 1:
            print('skip (not one size / DXT3-5):', os.path.join(root, base))
            continue
        fw, fh, fourcc, _ = dds[0]
        bw, bh = (fw + 3) // 4, (fh + 3) // 4
        cbw, cbh = bw + 1, bh + 1                       # one clear block right and below
        cw, ch = cbw * 4, cbh * 4
        cols = min(n, MAX // cw)
        rows = math.ceil(n / cols)
        cols = math.ceil(n / rows)                      # as few empty cells as the rows allow (12 = 6 x 2, not 10 x 2)
        if rows * ch > MAX:
            print('skip (sheet over %d high):' % MAX, os.path.join(root, base)); continue
        sbw, sbh = cols * cbw, rows * cbh
        clear = clear_block(fourcc)
        out = bytearray(clear * (sbw * sbh))
        for i, d in enumerate(dds):
            c, r = i % cols, i // cols
            for y in range(bh):
                src = d[3][(y * bw) * 16:(y * bw + bw) * 16]
                o = ((r * cbh + y) * sbw + c * cbw) * 16
                out[o:o + bw * 16] = src
        sheet = os.path.join(root, base + '_sheet.dds')
        write_dds(sheet, sbw * 4, sbh * 4, fourcc, bytes(out))
        relsheet = os.path.relpath(sheet, os.path.join(mod, 'textures'))[:-4].replace('\\', '/')
        ini = os.path.join(mod, 'config', 'FORESKIN', 'Sheets', relsheet + '.ini')
        os.makedirs(os.path.dirname(ini), exist_ok=True)
        with open(ini, 'w', newline='\r\n') as f:
            f.write('; made by tools/sheets/make_sheets.py from %s_0 .. %s_%d.dds - do not edit\n' % (base, base, n - 1))
            f.write('[Sheet]\nGrid=%d,%d,%d,%d,%d,%d\n' % (n, cols, fw, fh, cw, ch))
        old = sum(os.path.getsize(frames[i]) for i in range(n))
        print('%-70s %2d frames %dx%d -> %dx%d (%d x %d), %d KB (frames %d KB)' % (
            relsheet, n, fw, fh, sbw * 4, sbh * 4, cols, rows, os.path.getsize(sheet) // 1024, old // 1024))
        made.append(sheet)
        if preview:
            from PIL import Image, ImageDraw
            im = Image.open(sheet).convert('RGBA')
            bg = Image.new('RGBA', im.size, (60, 64, 68, 255)); bg.alpha_composite(im)
            dr = ImageDraw.Draw(bg)
            for c in range(cols + 1):
                dr.line([(c * cw, 0), (c * cw, im.height)], fill=(150, 150, 150, 255))
            for r in range(rows + 1):
                dr.line([(0, r * ch), (im.width, r * ch)], fill=(150, 150, 150, 255))
            s = min(1.0, 1600 / bg.width)
            if s < 1:
                bg = bg.resize((int(bg.width * s), int(bg.height * s)), Image.LANCZOS)
            os.makedirs(preview, exist_ok=True)
            bg.save(os.path.join(preview, relsheet.replace('/', '_') + '.png'))
    return made


if __name__ == '__main__':
    a = sys.argv[1:]
    preview = None
    if '--preview' in a:
        i = a.index('--preview'); preview = a[i + 1]; del a[i:i + 2]
    mod, rels = a[0], a[1:]
    total = []
    for rel in rels:
        total += build(mod, rel, preview)
    print(len(total), 'sheets')
