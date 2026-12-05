"""S.A.C.K. item icons, step 1: a sample sheet - full colour renders of some items of each kind, the cell size measured
from the model, armour both as worn (biped model, front) and as it lies on the ground (world model).
  python3 tools/item_icons/sample.py [--unit 9] [--out sheet.png] [names ...]"""
import os, sys, math, argparse
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count                                  # puts the detail-icons tools on the path
import batch, render, render3d
from nif import Nif

CELL = 64                                     # preview pixels per cell
SAMPLE = [('AMMO', '10mm Round'), ('AMMO', '.308 Round'), ('ALCH', 'Stimpak'), ('ALCH', 'Nuka-Cola'),
          ('ALCH', 'RadAway'), ('ALCH', 'Purified Water'), ('ALCH', 'Jet'), ('MISC', 'Scrap Metal'),
          ('MISC', 'Wonderglue'), ('MISC', 'Sensor Module'), ('MISC', 'Pre-War Book'), ('BOOK', 'Big Book of Science'),
          ('KEYM', None), ('CCRD', None), ('CMNY', None),
          ('ARMO', 'Leather Armor'), ('ARMO', 'Combat Armor'), ('ARMO', 'T-51b Power Armor'), ('ARMO', 'Cowboy Hat'),
          ('ARMO', '~Helmet'), ('ARMO', '~Hat'), ('ARMO', '~Glasses'), ('ARMO', 'Vault 21 Jumpsuit'), ('WEAP', '9mm Pistol'),
          ('WEAP', 'Hunting Rifle'), ('IMOD', None), ('NOTE', None)]

def rot(axis, ang):
    axis = axis / np.linalg.norm(axis); c, s = math.cos(ang), math.sin(ang); x, y, z = axis
    return np.array([[c + x*x*(1-c), x*y*(1-c) - z*s, x*z*(1-c) + y*s], [y*x*(1-c) + z*s, c + y*y*(1-c), y*z*(1-c) - x*s],
                     [z*x*(1-c) - y*s, z*y*(1-c) + x*s, c + z*z*(1-c)]])

def view(P3, how):
    """image right h, image up u. 'front': a worn outfit seen from the front. 'item': Z stays up, seen a little from the
    side and above; a flat thing (a book lying down) seen from above, tilted towards the camera."""
    E = np.eye(3)
    if how == 'front':
        h, u = -E[0], E[2]
        R = rot(u, math.radians(-18)); h = R @ h            # a quarter turn so it reads as 3D
        return h, u
    ext = P3.max(0) - P3.min(0)
    big = 0 if ext[0] >= ext[1] else 1
    if ext[2] < 0.45 * min(ext[0], ext[1]):                 # lying flat: from above
        h, u = E[big].copy(), E[1 - big].copy()
        if big == 1: h, u = E[1].copy(), -E[0]
        R = rot(h, math.radians(-35)); u = R @ u
        return h, u
    h, u = E[big].copy(), E[2].copy()
    R = rot(u, math.radians(28)); h = R @ h
    c = np.cross(h, u); R = rot(h, math.radians(-14)); u = R @ u
    return h, u

def cells(sx, sy, unit, kind):
    cw = max(1, min(6, int(round(sx / unit)))); ch = max(1, min(4, int(round(sy / unit))))
    return cw, ch

def render_item(nif, how, unit, textures, kind):
    skip = lambda name, typ: render.default_skip(name, typ)
    every = [s for s in nif.shapes3d(skip) if '\\gore\\' not in s['tex'].lower() and not s['path'].lower().rsplit('/', 1)[-1].startswith('meat')]
    shapes = [s for s in every if render.keep_shape(s['path'], len(s['tris']))] or every     # a plain box is the whole model
    if how == 'front':                                       # worn outfits carry the exposed body: leave the skin out
        shapes = [s for s in shapes if 'characters\\' not in s['tex'].lower() and 'characters/' not in s['tex'].lower()] or shapes
    P3 = np.vstack([s['v'] for s in shapes])
    h, u = view(P3, how)
    X, Y = P3 @ h, P3 @ u
    sx, sy = X.max() - X.min(), Y.max() - Y.min()
    cw, ch = cells(sx, sy, unit, kind)
    W, H = cw * CELL, ch * CELL
    pad = 6
    bw, bh = W - 2 * pad, H - 2 * pad
    sc = min(bw / sx, bh / sy)
    tw, th = max(4, int(math.ceil(sx * sc))), max(4, int(math.ceil(sy * sc)))
    sid, nbuf, uvbuf, ss, zbuf = render3d.rasterise(shapes, h, u, tw, th, canvas=(tw, th))
    img = render3d.shade(shapes, sid, nbuf, uvbuf, ss, 'color', textures)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.paste(img, ((W - tw) // 2, (H - th) // 2), img)
    return out, (cw, ch), (sx, sy), len(shapes)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--unit', type=float, default=12.0)
    ap.add_argument('--out', default=os.path.join(HERE, '_work', 'sample.png')); ap.add_argument('names', nargs='*')
    a = ap.parse_args()
    data = batch.find_data()
    _, files = batch.load(data)
    textures = render3d.Textures(files)
    items = count.items(data, batch.PLUGINS)
    want = [w for w in SAMPLE if not a.names or (w[1] in a.names)]
    tiles = []
    for kind, name in want:
        cand = [r for r in items.values() if r['type'] == kind and r['name'] and (name is None or r['name'] == name
                or (name.startswith('~') and name[1:].lower() in r['name'].lower()))]
        if not cand: print('not found', kind, name); continue
        r = sorted(cand, key=lambda r: r['edid'])[0]
        jobs = [('MODL', 'item')]                         # MOD2 of a weapon is its shell casing
        if kind == 'ARMO':
            jobs = ([('MODL', 'front')] if r['models'].get('MODL') else []) + ([('MOD2', 'item')] if r['models'].get('MOD2') else [])
        for slot, how in jobs:
            path = r['models'].get(slot)
            if not path: continue
            key = ('meshes\\' + path).lower().replace('/', '\\')
            try:
                if key not in files: raise KeyError('mesh not in the BSAs: ' + key)
                img, cl, sz, n = render_item(Nif(files[key].read(key)), how, a.unit, textures, kind)
                label = '%s %s\n%dx%d  %.0fx%.0f u  %s' % (kind, r['name'][:22], cl[0], cl[1], sz[0], sz[1], 'worn' if how == 'front' else ('ground' if kind == 'ARMO' else ''))
                tiles.append((img, label)); print(label.replace('\n', ' | '), flush=True)
            except Exception as ex:
                print('FAIL', kind, r['name'], slot, repr(ex)[:150], flush=True)
    # sheet: rows of tiles on an EFT-like grey cell grid
    gap, lab = 10, 30
    rows, row, x = [], [], 0
    for t in tiles:
        if x + t[0].width > 6 * CELL * 2 + 40 and row: rows.append(row); row, x = [], 0
        row.append(t); x += t[0].width + gap
    if row: rows.append(row)
    Wsh = max(sum(t[0].width + gap for t in r) for r in rows) + gap
    Hsh = sum(max(t[0].height for t in r) + lab + gap for r in rows) + gap
    sheet = Image.new('RGB', (Wsh, Hsh), (28, 30, 32)); d = ImageDraw.Draw(sheet)
    y = gap
    for r in rows:
        x = gap; rh = max(t[0].height for t in r)
        for img, label in r:
            for i in range(img.width // CELL):
                for j in range(img.height // CELL):
                    d.rectangle([x + i * CELL, y + j * CELL, x + (i + 1) * CELL - 1, y + (j + 1) * CELL - 1], fill=(58, 61, 64), outline=(90, 94, 98))
            sheet.paste(img, (x, y), img)
            d.multiline_text((x, y + img.height + 2), label, fill=(200, 205, 210), spacing=1)
            x += img.width + gap
        y += rh + lab + gap
    os.makedirs(os.path.dirname(a.out), exist_ok=True); sheet.save(a.out); print('sheet', a.out, sheet.size)
