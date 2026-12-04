"""S.A.C.K. item icons, step 2: a full-colour picture for every item model of Fallout: New Vegas + its DLC, and the index
S.A.C.K. reads (Config\\FORESKIN\\Addons\\SACK\\items.ini: [Icon] EditorID=<picture id>,<cells across>,<cells down>).
Pictures: textures\\FORESKIN\\Addons\\SACK\\Items\\<id>.dds, DXT5, 84 px a cell (one S.A.C.K. cell at 1440p).
One picture per model (+ view): 3761 items share 971 models. Armour: its ground model (the user's pick, 2026-12-05).
Cells: the model's size seen from the icon's view, 12 game units a cell, 1..5 across, 1..4 down; body armour at least 2x2.
  python3 tools/item_icons/batch.py --index          sizes of every model (fast, no pictures) -> items.ini
  python3 tools/item_icons/batch.py --part 0/2 [--seconds 38] [--preview]   pictures, skipping those already made
                                                     (run again until it says "all done"; two parts at once use both cores)
  --alpha: make again the pictures of models with alpha-tested shapes that are older than _work/alpha_since (touch it)"""
import os, sys, time, zlib, argparse, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count, sample
import batch as wbatch, render, render3d                # tools/weapon_icons (detail-icons version)
from nif import Nif
from PIL import Image

ROOT = os.path.join(HERE, '..', '..', 'sack')
OUT = os.path.join(ROOT, 'textures', 'FORESKIN', 'Addons', 'SACK', 'Items')
INDEX = os.path.join(ROOT, 'config', 'FORESKIN', 'Addons', 'SACK', 'items.ini')
UNIT, PX = 12.0, 84
KINDS = ('ARMO', 'AMMO', 'ALCH', 'MISC', 'BOOK', 'KEYM', 'NOTE', 'IMOD', 'CHIP', 'CCRD', 'CMNY', 'WEAP')

def cells(sx, sy, r):
    cw = max(1, min(5, int(round(sx / UNIT)))); ch = max(1, min(4, int(round(sy / UNIT))))
    if r['type'] == 'ARMO' and r.get('biped', 0) & 0x4:       # upper body: at least 2 x 2
        cw, ch = max(cw, 2), max(ch, 2)
    return cw, ch

def model_of(r):
    m = r['models']
    return (m.get('MOD2') or m.get('MODL')) if r['type'] == 'ARMO' else m.get('MODL')

def jobs(data):
    """{picture id: (mesh key, [items])} - one picture per mesh"""
    items = count.items(data, wbatch.PLUGINS)
    out = {}
    for r in items.values():
        if r['type'] not in KINDS or not r['name'] or not r['edid']: continue
        m = model_of(r)
        if not m: continue
        key = ('meshes\\' + m).lower().replace('/', '\\')
        pid = '%08x' % zlib.crc32(key.encode())
        out.setdefault(pid, (key, []))[1].append(r)
    return out

def shapes_of(nif):
    alls = nif.shapes3d(lambda n, t: render.default_skip(n, t))
    every = [s for s in alls if '\\gore\\' not in s['tex'].lower() and not s['path'].lower().rsplit('/', 1)[-1].startswith('meat')]
    every = every or alls                    # a body part / gore item is all gore: keep it
    if not every: every = nif.shapes3d()     # everything was a skipped node name (a cleaver named like a marker)
    return [s for s in every if render.keep_shape(s['path'], len(s['tris']))] or every

def measure(nif):
    import numpy as np
    shapes = shapes_of(nif)
    P3 = np.vstack([s['v'] for s in shapes])
    h, u = sample.view(P3, 'item')
    X, Y = P3 @ h, P3 @ u
    return shapes, h, u, X.max() - X.min(), Y.max() - Y.min()

_alpha = {}
def tex_alpha(textures, path):
    """the alpha channel of a texture (0..1) or None"""
    import io, numpy as np
    key = path.lower().replace('/', '\\')
    if not key.startswith('textures\\'): key = 'textures\\' + key
    if key not in _alpha:
        a = None
        if key in textures.files:
            try:
                im = Image.open(io.BytesIO(textures.files[key].read(key)))
                if 'A' in im.getbands(): a = np.asarray(im.getchannel('A'), np.float32) / 255.0
            except Exception: a = None
        _alpha[key] = a
    return _alpha[key]

def cut_alpha(shapes, sid, uvbuf, textures):
    """alpha-tested shapes (NiAlphaProperty): drop the pixels the game would not draw (texture alpha < 0.5)"""
    import numpy as np
    for k, s in enumerate(shapes):
        if not s.get('alpha') or not s['tex']: continue
        a = tex_alpha(textures, s['tex'])
        if a is None: continue
        m = sid == k
        if not m.any(): continue
        th, tw = a.shape; uv = uvbuf[m]
        tx = (np.mod(uv[:, 0], 1) * tw).astype(int).clip(0, tw - 1)
        ty = (np.mod(uv[:, 1], 1) * th).astype(int).clip(0, th - 1)
        keep = a[ty, tx] >= 0.5
        idx = np.nonzero(m)
        sid[idx[0][~keep], idx[1][~keep]] = -1

def uses_alpha(nif):
    return any(s.get('alpha') for s in shapes_of(nif))

def picture(shapes, h, u, sx, sy, cw, ch, textures):
    import math
    W, H = cw * PX, ch * PX
    pad = 5
    sc = min((W - 2 * pad) / sx, (H - 2 * pad) / sy)
    tw, th = max(4, int(math.ceil(sx * sc))), max(4, int(math.ceil(sy * sc)))
    sid, nbuf, uvbuf, ss, zbuf = render3d.rasterise(shapes, h, u, tw, th, canvas=(tw, th))
    cut_alpha(shapes, sid, uvbuf, textures)
    img = render3d.shade(shapes, sid, nbuf, uvbuf, ss, 'color', textures)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.paste(img, ((W - tw) // 2, (H - th) // 2), img)
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--index', action='store_true'); ap.add_argument('--part', default='0/1')
    ap.add_argument('--seconds', type=float, default=38); ap.add_argument('--preview', action='store_true')
    ap.add_argument('--alpha', action='store_true', help='make again the pictures of models with alpha-tested shapes')
    a = ap.parse_args()
    t0 = time.time()
    data = wbatch.find_data()
    _, files = wbatch.load(data)
    J = jobs(data)
    if a.index:
        lines, sizes, bad = [], {}, []
        for pid, (key, rs) in sorted(J.items()):
            try:
                if key not in files: raise KeyError('not in the BSAs')
                shapes, h, u, sx, sy = measure(Nif(files[key].read(key)))
                for r in rs:
                    cw, ch = cells(sx, sy, r)
                    lines.append((r['edid'], '%s,%d,%d' % (pid, cw, ch)))
                    sizes.setdefault(pid, set()).add((cw, ch))
            except Exception as ex:
                bad.append((key, repr(ex)[:100]))
        os.makedirs(os.path.dirname(INDEX), exist_ok=True)
        with open(INDEX, 'w', newline='\r\n') as f:
            f.write('; S.A.C.K. item pictures and sizes, made by tools/item_icons/batch.py from the game\'s own models.\n')
            f.write('; EditorID=<picture in textures\\FORESKIN\\Addons\\SACK\\Items>,<cells across>,<cells down>\n[Icon]\n')
            for e, v in sorted(lines, key=lambda x: x[0].lower()): f.write('%s=%s\n' % (e, v))
        json.dump({p: sorted(s) for p, s in sizes.items()}, open(os.path.join(HERE, '_work', 'sizes.json'), 'w'))
        print('index: %d items, %d pictures, %d models failed' % (len(lines), len(sizes), len(bad)))
        for b in bad[:15]: print('  FAIL', b)
        sys.exit(0)
    sizes = {p: [tuple(x) for x in s] for p, s in json.load(open(os.path.join(HERE, '_work', 'sizes.json'))).items()}
    k, n = map(int, a.part.split('/'))
    todo = [p for i, p in enumerate(sorted(sizes)) if i % n == k]
    textures = render3d.Textures(files)
    done = made = 0
    alpha_since = os.path.getmtime(os.path.join(HERE, '_work', 'alpha_since')) if os.path.isfile(os.path.join(HERE, '_work', 'alpha_since')) else 0
    for pid in todo:
        for cw, ch in sizes[pid]:
            name = pid if (cw, ch) == sizes[pid][0] else '%s_%dx%d' % (pid, cw, ch)
            path = os.path.join(OUT, name + '.dds')
            if os.path.isfile(path):
                # --alpha: made again when its model has alpha-tested shapes and it is older than _work/alpha_since
                if not a.alpha or os.path.getmtime(path) > alpha_since: done += 1; continue
                key = J[pid][0]
                if not uses_alpha(Nif(files[key].read(key))): done += 1; continue
            if time.time() - t0 > a.seconds: break
            key = J[pid][0]
            shapes, h, u, sx, sy = measure(Nif(files[key].read(key)))
            img = picture(shapes, h, u, sx, sy, cw, ch, textures)
            os.makedirs(OUT, exist_ok=True)
            img.save(path, pixel_format='DXT5')
            if a.preview: img.save(os.path.join(HERE, '_work', 'png', name + '.png'))
            made += 1
    total = sum(len(s) for p, s in sizes.items() if p in set(todo))
    print('part %s: %d made now, %d of %d there%s (%.0f s)' % (a.part, made, done + made, total,
          ' - all done' if done + made >= total else '', time.time() - t0))
