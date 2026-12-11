"""Make a B.O.N.E.R. figure (six limb textures + outline + FillBox) from line art. Two ways in:

  1. One picture: white line art on black, the six parts drawn apart with black gaps (the owner's Gemini "Operator").
     Each part is one connected drawing, filled inside its outer outline (the detail lines inside close hundreds of
     regions, so this is not cut_xray.py's way). Head and torso may touch (hair over the shoulders): the touching blob
     is split by growing from the top (head) and from the chest (torso) at the same speed.
  3. One picture whose parts touch, divided only by bright white lines (an EFT-like figure in a natural pose, the
     owner's "flatchest" 2026-12-11): --seeds <file> with lines "<part> <x> <y> <radius>" (source pixels) marks
     where each part is; the parts grow from there at the same speed and stop at the white lines (lum > 0.8). The
     areas the white lines close fully are taken as they are: big ones low down are the legs, others the right
     arm (the picture's left), small slivers (between a double line) the torso. Check the --review picture.
  2. Layers, no cutting at all: a folder of six pictures, or an .ora file (GIMP: File > Export As > .ora; Krita: Save
     As > OpenRaster), or a .psd (needs the psd-tools package). One layer / file per part, all the same canvas, named
     head, torso, larm, rarm, lleg, rleg (any case; also "left arm", "arm_l", "body" ...). LEFT = the wearer's left,
     which is the picture's RIGHT. A layer is its part: transparent around it, or on black. Parts may overlap.

    python3 cut_outline.py <picture | folder | file.ora | file.psd> <out dir> [--preview P.png] [--ora parts.ora]
    python3 cut_outline.py <...> --install <Name> [--preview P.png] [--ora parts.ora]
    python3 cut_outline.py <picture> --seeds <file> ... [--review R.png]   (way 3; --review: each part in a colour)

--install writes straight into the repo's B.O.N.E.R. mod: boner/textures/FORESKIN/Addons/BONER/figure/<Name>/*.dds and
boner/config/FORESKIN/Addons/BONER/figure/<Name>/figure.ini (FillBox per part from the drawing) - the Figure option then
lists <Name>. --ora writes the parts as layers (to move or fix them in GIMP / Krita, then run this again on that file).
--preview: the parts tinted at full, 75, 50, 25 percent and crippled on a dark plate.
Out (256 x 512, white, DXT3, alpha = the drawing, so Icon Color= tints it): limb_<part>.dds (lines nearly opaque, the
inside at about 40 percent) and limb_line.dds (each part's outer outline, red when a part is crippled)."""
import io, os, re, sys, zipfile
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'prompt_icons'))
from slice import write_dds

W, H = 256, 512
BLACK = 8          # the background (JPEG black is 0..3)
PARTS = ['head', 'torso', 'larm', 'rarm', 'lleg', 'rleg']
ALIASES = {'head': ['head'], 'torso': ['torso', 'body', 'chest'],
           'larm': ['larm', 'leftarm', 'arml'], 'rarm': ['rarm', 'rightarm', 'armr'],
           'lleg': ['lleg', 'leftleg', 'legl'], 'rleg': ['rleg', 'rightleg', 'legr']}


def part_of(name):
    n = re.sub(r'[^a-z]', '', os.path.splitext(name)[0].lower())
    for p, al in ALIASES.items():
        if n in al:
            return p
    return None


# ---- way 1: one picture ------------------------------------------------------------------------------------------
def split_head(blob):
    """blob = head and torso touching: grow the top 12 % (head) and the rows from 45 % down (torso) through the blob
    at the same speed; each pixel goes to the one that reaches it first"""
    ys, xs = np.nonzero(blob)
    top, bot = ys.min(), ys.max()
    sl = (slice(top, bot + 1), slice(xs.min(), xs.max() + 1))
    b = blob[sl]
    r = np.arange(top, bot + 1)[:, None]
    a = b & (r < top + (bot - top) * 0.12)
    t = b & (r > top + (bot - top) * 0.45)
    cross = np.ones((3, 3), bool)
    while True:        # one step each, at the same time (a pixel both reach in the same step stays the head's)
        na = ndi.binary_dilation(a, cross) & b & ~t
        nt = ndi.binary_dilation(t, cross) & b & ~na
        if (na == a).all() and (nt == t).all():
            break
        a, t = na, nt
    head, torso = np.zeros_like(blob), np.zeros_like(blob)
    head[sl], torso[sl] = a, t
    return head, torso


def from_picture(path):
    rgb = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    mx = rgb.max(axis=2)
    lum = mx / 255
    drawn = ndi.binary_opening(mx > BLACK, iterations=1)
    lab, n = ndi.label(drawn)
    sizes = ndi.sum(np.ones_like(mx), lab, range(1, n + 1))
    order = np.argsort(sizes)[::-1]
    blobs = [lab == i + 1 for i in order if sizes[i] > drawn.sum() * 0.01]
    small = [i for i in order if sizes[i] <= drawn.sum() * 0.01]
    info = lambda m: (np.nonzero(m)[1].mean(), np.nonzero(m)[0].mean(), int(m.sum()))
    if len(blobs) == 5:
        head, torso = split_head(blobs[0])          # the biggest is head + torso
        rest = blobs[1:]
        print('head and torso touch: split them')
    elif len(blobs) == 6:
        bs = sorted(blobs, key=lambda m: info(m)[1])
        head = bs[0]
        torso = max(bs[1:], key=lambda m: info(m)[2])
        rest = [m for m in bs[1:] if m is not torso]
    else:
        sys.exit('found %d parts, not 5 or 6 - a gap is closed somewhere (or a part is in two pieces)' % len(blobs))
    rest.sort(key=lambda m: info(m)[1])
    arms, legs = rest[:2], rest[2:]
    side = lambda pair: (min(pair, key=lambda m: info(m)[0]), max(pair, key=lambda m: info(m)[0]))
    rarm, larm = side(arms)            # the picture's left is the wearer's right
    rleg, lleg = side(legs)
    raw = {'head': head, 'torso': torso, 'rarm': rarm, 'larm': larm, 'rleg': rleg, 'lleg': lleg}
    # filled inside the outer outline (a closing first, so a hair-thin gap in the outline does not leak)
    parts = {k: ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)) | m for k, m in raw.items()}
    parts['torso'] &= ~parts['head']   # hair over the shoulders stays the head's
    # small bits apart from the parts (a hair tip, a strand end): to the part they are nearest, if within 2 % of the
    # picture's height; farther ones (specks) are left out
    if small:
        dist, near = {}, None
        for k, m in parts.items():
            dist[k] = ndi.distance_transform_edt(~m)
        lim = mx.shape[0] * 0.02
        kept, lost = 0, 0
        for i in small:
            b = (lab == i + 1) & drawn
            d = {k: dist[k][b].min() for k in parts}
            k = min(d, key=d.get)
            if d[k] <= lim:
                parts[k] |= b
                kept += int(b.sum())
            else:
                lost += int(b.sum())
        print('small bits: %d pixels joined to the nearest part, %d pixels left out (specks)' % (kept, lost))
    return {k: (m, lum, rgb) for k, m in parts.items()}


# ---- way 3: parts that touch, divided by white lines --------------------------------------------------------------
def from_lines(path, seeds):
    rgb = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    mx = rgb.max(axis=2)
    lum = rgb.mean(axis=2) / 255
    d = ndi.binary_closing(mx > 10, iterations=2)
    holes = ndi.binary_fill_holes(d) & ~d
    hl, hn = ndi.label(holes)
    hs = ndi.sum(np.ones_like(mx), hl, range(1, hn + 1))
    sil = d | np.isin(hl, [i + 1 for i in range(hn) if hs[i] < 3000])   # small holes only (a hand on the hip: open)
    line = lum > 0.8
    allowed = sil & ~line
    lab, n = ndi.label(allowed)
    sz = ndi.sum(np.ones_like(mx), lab, range(1, n + 1))
    order = np.argsort(sz)[::-1]
    hh, ww = mx.shape
    ids = {p: i + 1 for i, p in enumerate(PARTS)}
    mk = np.zeros((hh, ww), np.int16)
    big = lab == order[0] + 1
    yy, xx = np.mgrid[0:hh, 0:ww]
    seeded = np.zeros((hh, ww), np.int16)
    for ln in open(seeds):
        f = ln.split('#')[0].split()
        if len(f) == 4 and f[0] in ids:
            x, y, r = (float(v) for v in f[1:])
            seeded[allowed & ((xx - x) ** 2 + (yy - y) ** 2 < r * r)] = ids[f[0]]
        elif len(f) == 3 and f[0] in ids and f[1] == 'above':      # "head above 300": every pixel above y=300
            seeded[allowed & (yy < float(f[2]))] = ids[f[0]]
    has_seed = set(np.unique(lab[seeded > 0]).tolist())
    for k in range(1, len(order)):
        if sz[order[k]] < 3000:
            break
        if order[k] + 1 in has_seed:
            continue           # a closed area with a seed in it: the seed says which part (vault boy 2026-12-11)
        m = lab == order[k] + 1
        ys, xs = np.nonzero(m)
        if ys.mean() > hh * 0.5 and m.sum() > 50000:
            mk[m] = ids['rleg'] if xs.mean() < ww / 2 else ids['lleg']
        elif m.sum() > 10000:
            mk[m] = ids['rarm']
        else:
            mk[m] = ids['torso']
    mk[seeded > 0] = seeded[seeded > 0]
    cur = mk.copy()
    for _ in range(5000):          # one step each at the same time, through the area between the white lines
        g = ndi.grey_dilation(cur, size=(3, 3))
        new = np.where((cur == 0) & allowed & (g > 0), g, cur)
        if (new == cur).all():
            break
        cur = new
    for _ in range(400):           # then into the white lines, all parts at once: a line goes to the part beside it
        g = ndi.grey_dilation(cur, size=(3, 3))   # (not to a far part that only touches it: the vault boy's neck)
        new = np.where((cur == 0) & sil & (g > 0), g, cur)
        if (new == cur).all():
            break
        cur = new
    idx = ndi.distance_transform_edt(cur <= 0, return_distances=False, return_indices=True)
    full = cur[idx[0], idx[1]]     # what was not reached: the nearest part
    full[~sil] = 0
    parts = {p: full == i for p, i in ids.items()}
    for p, m in parts.items():
        if not m.any():
            sys.exit('no %s - add a seed for it' % p)
    return {p: (m, lum, rgb) for p, m in parts.items()}


def write_review(parts, path):
    cols = {'head': (255, 60, 60), 'torso': (60, 200, 255), 'larm': (255, 220, 60), 'rarm': (120, 255, 120),
            'lleg': (220, 120, 255), 'rleg': (255, 150, 40)}
    m0, lum, _ = parts['head']
    img = np.zeros(m0.shape + (3,), np.float32)
    for p, (m, l, _) in parts.items():
        img[m] = np.array(cols[p]) * (0.35 + 0.65 * l[m, None])
    Image.fromarray(img.astype(np.uint8)).save(path)
    print('review:', path, '(head red, torso blue, larm yellow, rarm green, lleg violet, rleg orange)')


# ---- way 2: layers -----------------------------------------------------------------------------------------------
def layer_part(im):
    """one layer (RGBA on its canvas) -> mask, lum, rgb"""
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3] / 255
    mx = rgb.max(axis=2) * al
    if (al < 0.5).mean() > 0.02:       # see-through around the part
        m = al > 0.5
    else:                               # drawn on black
        m = ndi.binary_opening(mx > BLACK, iterations=1)
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=3)) | m
    return m, mx / 255, rgb


def from_layers(path):
    found = {}
    if os.path.isdir(path):
        for f in sorted(os.listdir(path)):
            p = part_of(f)
            if p and f.lower().endswith(('.png', '.webp', '.tga', '.jpg', '.jpeg')):
                found[p] = Image.open(os.path.join(path, f))
    elif path.lower().endswith('.ora'):
        z = zipfile.ZipFile(path)
        st = ET.fromstring(z.read('stack.xml'))
        img = st if st.tag == 'image' else st.find('image')
        cw, ch = int(img.get('w')), int(img.get('h'))
        for ly in st.iter('layer'):
            p = part_of(ly.get('name', ''))
            if not p or ly.get('visibility', 'visible') == 'hidden':
                continue
            canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
            piece = Image.open(io.BytesIO(z.read(ly.get('src')))).convert('RGBA')
            canvas.alpha_composite(piece, (int(float(ly.get('x', 0))), int(float(ly.get('y', 0)))))
            found[p] = canvas
    elif path.lower().endswith('.psd'):
        try:
            from psd_tools import PSDImage
        except ImportError:
            sys.exit('.psd needs the psd-tools package (pip install psd-tools) - or save the file as .ora')
        psd = PSDImage.open(path)
        for ly in psd.descendants():
            p = part_of(ly.name)
            if p and not ly.is_group():
                canvas = Image.new('RGBA', psd.size, (0, 0, 0, 0))
                canvas.alpha_composite(ly.composite().convert('RGBA'), (ly.left, ly.top))
                found[p] = canvas
    elif path.lower().endswith('.kra'):
        sys.exit('.kra keeps its layers in Krita\'s own format: in Krita use File > Save As > OpenRaster (.ora)')
    missing = [p for p in PARTS if p not in found]
    if missing:
        sys.exit('no layer for %s (names: head, torso, larm, rarm, lleg, rleg - see the top of this file)' % ', '.join(missing))
    sizes = {im.size for im in found.values()}
    if len(sizes) > 1:
        sys.exit('the layers are not all the same size: %s' % sizes)
    return {p: layer_part(found[p]) for p in PARTS}


# ---- out ---------------------------------------------------------------------------------------------------------
def write_ora(parts, path):
    """the parts as layers (the drawing's own pixels, see-through around each part), head on top"""
    hh, ww = next(iter(parts.values()))[0].shape
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('mimetype', 'image/openraster', compress_type=zipfile.ZIP_STORED)
        stack = ['<?xml version="1.0" encoding="UTF-8"?>', '<image w="%d" h="%d" version="0.0.3"><stack>' % (ww, hh)]
        for p in ['head', 'larm', 'rarm', 'torso', 'lleg', 'rleg']:
            m, lum, rgb = parts[p]
            im = Image.fromarray(np.dstack([rgb, m * 255]).astype(np.uint8), 'RGBA')
            buf = io.BytesIO()
            im.save(buf, 'PNG')
            z.writestr('data/%s.png' % p, buf.getvalue())
            stack.append('<layer name="%s" src="data/%s.png" x="0" y="0" opacity="1.0" visibility="visible"/>' % (p, p))
        flat = Image.new('RGB', (ww, hh))
        for p in PARTS:
            m, lum, rgb = parts[p]
            flat.paste(Image.fromarray(rgb.astype(np.uint8)), (0, 0), Image.fromarray((m * 255).astype(np.uint8)))
        buf = io.BytesIO()
        flat.save(buf, 'PNG')
        z.writestr('mergedimage.png', buf.getvalue())
        flat.thumbnail((256, 256))
        buf = io.BytesIO()
        flat.save(buf, 'PNG')
        z.writestr('Thumbnails/thumbnail.png', buf.getvalue())
        z.writestr('stack.xml', '\n'.join(stack + ['</stack></image>']))
    print('layers:', path)


def build(parts, out, preview=None):
    os.makedirs(out, exist_ok=True)
    every = np.zeros_like(parts['head'][0])
    for m, _, _ in parts.values():
        every |= m
    ys, xs = np.nonzero(every)
    y0, y1 = ys.min() - 24, ys.max() + 24
    h = y1 - y0
    w = h // 2
    cx = (xs.min() + xs.max()) // 2
    x0 = cx - w // 2
    shape = every.shape
    pad = max(0, -x0, -y0, x0 + w - shape[1], y1 - shape[0])
    if pad:
        parts = {k: (np.pad(m, pad), np.pad(l, pad), None) for k, (m, l, _) in parts.items()}
        x0 += pad; y0 += pad; y1 += pad

    def crop(a):
        return a[y0:y0 + h, x0:x0 + w]

    def save(alpha, name):
        im = Image.fromarray((np.clip(crop(alpha), 0, 1) * 255).astype(np.uint8), 'L').resize((W, H), Image.LANCZOS)
        write_dds(os.path.join(out, name), im)
        return im

    ims, boxes = {}, {}
    ring = None
    k = max(2, h // 700)                              # outline width in source pixels (~1.5 px on the canvas)
    for name in PARTS:
        m, lum, _ = parts[name]
        ink = np.clip((lum - 0.10) / 0.50, 0, 1)      # the detail lines (light grey .. white)
        mf = ndi.gaussian_filter(m.astype(np.float32), 1.0)
        ims[name] = save(mf * (0.40 + 0.60 * ink), 'limb_%s.dds' % name)
        edge = m & ~ndi.binary_erosion(m, iterations=k * 2)
        e = ndi.gaussian_filter(edge.astype(np.float32), 1.0) * 1.4
        ring = e if ring is None else np.maximum(ring, e)
        yy, _ = np.nonzero(crop(m))
        boxes[name] = (yy.min() / h, yy.max() / h)
        print('%s: FillBox=%.3f,%.3f' % (name, boxes[name][0], boxes[name][1]))
    line = save(np.clip(ring, 0, 1), 'limb_line.dds')

    if preview:
        cond = {'head': 1.0, 'torso': 0.75, 'larm': 0.5, 'rarm': 0.25, 'lleg': 0.0, 'rleg': 0.9}
        base, amber, danger = np.array([255, 182, 66]), np.array([205, 160, 30]), np.array([225, 60, 55])

        def blend(v):
            return danger + (amber - danger) * min(1, v * 2) if v < 0.5 else amber + (base - amber) * (v - 0.5) * 2

        S = 2
        plate = np.zeros((H * S, W * S, 3), np.float32) + np.array([18, 18, 20])
        for name, im in ims.items():
            a = np.asarray(im.resize((W * S, H * S), Image.LANCZOS), np.float32) / 255
            v = cond[name]
            top, bot = boxes[name]
            level = bot - (bot - top) * v
            rows = (np.arange(H * S) / (H * S))[:, None]
            a = a * np.where(rows >= level, 1.0, 0.30)
            plate = plate * (1 - a[..., None]) + blend(v) * a[..., None]
        a = np.asarray(line.resize((W * S, H * S), Image.LANCZOS), np.float32)[..., None] / 255 * 0.75
        plate = plate * (1 - a) + base * a
        Image.fromarray(plate.astype(np.uint8)).save(preview)
        print('preview:', preview, 'conditions', cond)
    return boxes


def write_figure_ini(path, name, boxes):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='\r\n') as f:
        f.write('; B.O.N.E.R. figure: its pictures are limb_<part>.dds (and limb_line.dds) in the folder of the same name in\n'
                '; textures\\FORESKIN\\Addons\\BONER\\figure (256 x 512 is fine).\n'
                '; FillBox = top,bottom of each part\'s drawing as parts of the picture\'s height (where the fill rises).\n'
                '[Figure]\nName=%s\n\n[FillBox]\n' % name)
        for p in PARTS:
            f.write('%s=%.3f,%.3f\n' % (p, boxes[p][0], boxes[p][1]))
    print('figure.ini:', path)


def main():
    args = sys.argv[1:]

    def opt(flag):
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return None

    preview, ora, name = opt('--preview'), opt('--ora'), opt('--install')
    seeds, review = opt('--seeds'), opt('--review')
    if len(args) < 1 or (not name and len(args) < 2):
        sys.exit(__doc__)
    src = args[0]
    layered = os.path.isdir(src) or src.lower().endswith(('.ora', '.psd', '.kra'))
    parts = from_layers(src) if layered else from_lines(src, seeds) if seeds else from_picture(src)
    if review:
        write_review(parts, review)
    if ora:
        write_ora(parts, ora)
    if name:
        out = os.path.join(ROOT, 'boner', 'textures', 'FORESKIN', 'Addons', 'BONER', 'figure', name)
    else:
        out = args[1]
    boxes = build(parts, out, preview)
    if name:
        write_figure_ini(os.path.join(ROOT, 'boner', 'config', 'FORESKIN', 'Addons', 'BONER', 'figure', name,
                                      'figure.ini'), name, boxes)


if __name__ == '__main__':
    main()
