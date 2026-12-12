"""EFT skin pictures for the notifications (1.5.0, the concept look): white, alpha = shape, BC2 (DXT3) .dds, all drawn
here.  python3 tools/notify/make_eft_tex.py [--preview out.png]   -> eft/textures/FORESKIN/Skins/EFT/notify/
glyph_#.dds   12 frames (Frame=Ntf<i>Glyph): 0 other, 1 save, 2 warning, 3 pickup, 4 removed, 5 place, 6 karma,
              7 challenge, 8 quest, 9 (spare), 10 done (check), 11 failed (cross)
box_#.dds     tracker checkbox: 0 open, 1 done (cross), 2 done just now (check)
corner_tl / tr / bl / br.dds   frame corners (L)      bracket.dds  four corners round the banner's picture
plate.dds     a dark plate's alpha: solid at the left, fading to the right        bullet.dds  a cartridge"""
import os, math, argparse, importlib.util
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location('nt', os.path.join(HERE, 'make_tex.py'))
nt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nt)
lc = nt.lc
SS = 4


def cv(w, h):
    im = Image.new('L', (w * SS, h * SS), 0)
    return im, ImageDraw.Draw(im)


def P(*v):
    return [x * SS for x in v]


def fin(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def tri():
    im, d = cv(128, 128)
    d.polygon(P(64, 10, 120, 112, 8, 112), fill=255)
    d.rounded_rectangle(P(57, 42, 71, 84), radius=6 * SS, fill=0)
    d.ellipse(P(57, 90, 71, 104), fill=0)
    return fin(im, 128, 128)


def check(w=16):
    im, d = cv(128, 128)
    nt.line(d, [(22, 66), (52, 96), (108, 34)], w * SS)
    return fin(im, 128, 128)


def cross(w=16):
    im, d = cv(128, 128)
    nt.line(d, [(28, 28), (100, 100)], w * SS)
    nt.line(d, [(100, 28), (28, 100)], w * SS)
    return fin(im, 128, 128)


def box(kind):
    im, d = cv(64, 64)
    d.rectangle(P(6, 6, 58, 58), outline=255, width=5 * SS)
    if kind == 1:
        nt.line(d, [(18, 18), (46, 46)], 5 * SS)
        nt.line(d, [(46, 18), (18, 46)], 5 * SS)
    elif kind == 2:
        nt.line(d, [(16, 33), (28, 45), (49, 20)], 6 * SS)
    return fin(im, 64, 64)


def corner(which, n=32, w=4):
    im, d = cv(n, n)
    d.rectangle(P(0, 0, n, w), fill=255)
    d.rectangle(P(0, 0, w, n), fill=255)
    im = fin(im, n, n)
    if 'r' in which[1]:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if which[0] == 'b':
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
    return im


def bracket():
    im = Image.new('L', (128, 128), 0)
    c = corner('tl', 36, 5)
    for wh, (x, y) in (('tl', (0, 0)), ('tr', (92, 0)), ('bl', (0, 92)), ('br', (92, 92))):
        im.paste(corner(wh, 36, 5), (x, y))
    return im


def plate():
    im = Image.new('L', (256, 32), 0)
    px = im.load()
    for x in range(256):
        a = int(255 * (1.0 - 0.75 * (x / 255) ** 1.3))
        for y in range(32):
            px[x, y] = a
    return im


def bullet():
    im, d = cv(128, 48)
    d.rectangle(P(8, 12, 72, 36), fill=255)          # case
    d.rectangle(P(4, 10, 10, 38), fill=255)          # rim
    d.polygon(P(72, 13, 96, 15, 118, 24, 96, 33, 72, 35), fill=255)   # bullet
    d.rectangle(P(70, 12, 74, 36), fill=0)           # case mouth line
    return fin(im, 128, 48)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview')
    a = ap.parse_args()
    t = tri()
    g = [nt.icon_info(), nt.icon_save(), t, nt.arrow_box(False), nt.arrow_box(True), t, t, t, t, t, check(), cross()]
    out = {('glyph_%d' % i): im for i, im in enumerate(g)}
    for k in range(3):
        out['box_%d' % k] = box(k)
    for c in ('tl', 'tr', 'bl', 'br'):
        out['corner_' + c] = corner(c)
    out['bracket'] = bracket()
    out['plate'] = plate()
    out['bullet'] = bullet()
    od = os.path.join(ROOT, 'eft', 'textures', 'FORESKIN', 'Skins', 'EFT', 'notify')
    os.makedirs(od, exist_ok=True)
    for k, im in out.items():
        lc.write_dds(os.path.join(od, k + '.dds'), im)
    if a.preview:
        sheet = Image.new('RGB', (128 * 8, 128 * 4), (30, 32, 30))
        for i, (k, im) in enumerate(out.items()):
            sheet.paste(Image.new('RGB', im.size, (170, 210, 60)), ((i % 8) * 128, (i // 8) * 128), im)
        sheet.save(a.preview)
    print('wrote', len(out))


if __name__ == '__main__':
    main()
