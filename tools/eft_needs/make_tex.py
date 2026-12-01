"""EFT-style hardcore needs pictures for the EFT skin: white (tinted by the skin's Color), alpha = shape, BC2 .dds.
  python3 tools/eft_needs/make_tex.py [out folder] [preview.png]   (default: eft/textures/FORESKIN/Skins/EFT/needs)
water.dds (drop), food.dds (lightning, as EFT's energy), sleep.dds (zzz) 64x64; up.dds / down.dds 16x16 rate arrows."""
import os, sys, math
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sneak_gauge'))
from make_tex import write_dds

SS = 8

def canvas(n):
    im = Image.new('L', (n * SS, n * SS), 0)
    return im, ImageDraw.Draw(im)

def done(im, n):
    return im.resize((n, n), Image.LANCZOS)

def water():
    im, d = canvas(64); s = SS
    pts = []
    cx, cy, r = 32, 42, 17          # round bottom, point at the top
    for i in range(0, 361, 3):
        a = math.radians(i)
        pts.append((cx + r * math.sin(a), cy + r * math.cos(a) * 1.0))
    # build the tear: circle bottom half + tangents to a tip
    tip = (32, 4)
    body = [p for p in pts if p[1] >= cy - 6]
    body.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
    poly = [tip] + [p for p in sorted(body, key=lambda p: -math.atan2(p[0] - cx, p[1] - cy))]
    d.polygon([(x * s, y * s) for x, y in poly], fill=255)
    # shine: a soft lighter-than-nothing streak (lower alpha) on the left
    d.arc([(cx - 11) * s, (cy - 11) * s, (cx + 11) * s, (cy + 11) * s], 120, 200, fill=120, width=3 * s)
    return done(im, 64)

def food():
    im, d = canvas(64); s = SS
    bolt = [(38, 3), (14, 36), (29, 36), (23, 61), (50, 25), (34, 25), (42, 3)]
    d.polygon([(x * s, y * s) for x, y in bolt], fill=255)
    return done(im, 64)

def zee(d, x, y, w, t):
    s = SS
    h = w
    d.rectangle([x * s, y * s, (x + w) * s, (y + t) * s], fill=255)
    d.rectangle([x * s, (y + h - t) * s, (x + w) * s, (y + h) * s], fill=255)
    d.polygon([((x + w - t * 1.3) * s, (y + t) * s), ((x + w) * s, (y + t) * s),
               ((x + t * 1.3) * s, (y + h - t) * s), (x * s, (y + h - t) * s)], fill=255)

def sleep():
    im, d = canvas(64)
    zee(d, 4, 34, 26, 6)
    zee(d, 30, 16, 18, 4.5)
    zee(d, 48, 4, 12, 3.2)
    return done(im, 64)

def tri(up):
    im, d = canvas(16); s = SS
    p = [(2, 13), (14, 13), (8, 3)] if up else [(2, 3), (14, 3), (8, 13)]
    d.polygon([(x * s, y * s) for x, y in p], fill=255)
    return done(im, 16)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'eft/textures/FORESKIN/Skins/EFT/needs'
    os.makedirs(out, exist_ok=True)
    pics = {}
    for name, fn in [('water', water), ('food', food), ('sleep', sleep), ('up', lambda: tri(True)), ('down', lambda: tri(False))]:
        pics[name] = fn(); write_dds(os.path.join(out, name + '.dds'), pics[name]); print(name, pics[name].size)
    if len(sys.argv) > 2:   # rough preview at skin size x3 (DejaVu in place of the VUI font)
        k = 3
        bg = Image.new('RGB', (340 * k, 34 * k), (16, 16, 18))
        def put(img, x, y, w, h, col):
            m = img.resize((w * k, h * k), Image.LANCZOS)
            bg.paste(Image.new('RGB', m.size, col), (x * k, y * k), m)
        dr = ImageDraw.Draw(bg)
        def font(sz):
            for f in ['/usr/share/fonts/TTF/DejaVuSansCondensed.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf']:
                if os.path.exists(f): return ImageFont.truetype(f, sz * k)
            return ImageFont.load_default()
        rows = [('water', (70, 160, 225), '86', '1.25'), ('food', (232, 190, 60), '71', '0.83'), ('sleep', (165, 155, 230), '89', '0.42')]
        for i, (n, col, v, r) in enumerate(rows):
            x0 = 6 + i * 110; y0 = 6
            put(pics[n], x0, y0, 22, 22, col)
            f = font(22); w = dr.textlength(v, font=f)
            dr.text(((x0 + 62) * k - w, (y0 - 3) * k), v, font=f, fill=(200, 214, 222))
            put(pics['down'], x0 + 65, y0 + 1, 7, 7, (150, 155, 160))
            dr.text(((x0 + 73) * k, (y0 - 1) * k), r, font=font(10), fill=(150, 155, 160))
            dr.text(((x0 + 65) * k, (y0 + 11) * k), '/100', font=font(11), fill=(150, 155, 160))
        bg.save(sys.argv[2])
