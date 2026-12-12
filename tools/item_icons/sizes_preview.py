"""Preview of the S.A.C.K. size rules (sizes.py / sizes.ini) against the old ones (12 units a cell, 5 x 4 at most), on
the game's own models (FNV + DLC):
  _work/sizes_grid.png   ~30 items laid out as S.A.C.K. does (biggest first, first free place) in an 8 x 5 grid:
                         the old sizes and pictures (ammo: its box) on the left, the new ones (ammo: a cartridge) right
  _work/sizes_diff.txt   every weapon and armour piece whose size changes, and a count for every kind of item
  _work/weapons_left.png every n-th weapon of the game (~60) as S.A.C.K. now draws it: front to the left
  python3 tools/item_icons/sizes_preview.py [--cols 8 --rows 5]"""
import os, sys, json, math, argparse, collections, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count
import batch as wbatch
sp = importlib.util.spec_from_file_location('item_batch', os.path.join(HERE, 'batch.py'))
ib = importlib.util.module_from_spec(sp); sp.loader.exec_module(ib)
import render3d
from nif import Nif
from PIL import Image, ImageDraw

SHOW = ['NukaCola', 'Stimpak', 'Jet', 'Caps001', 'WonderGlue', 'SensorModule', 'PreWarBook', 'MagazineNVGuns',
        'CigaretteCarton', 'NellisTeddyBear', 'Ammo10mm', 'Ammo9mm', 'Ammo556mm', 'Ammo308', 'Ammo12Ga', 'Ammo44magnum',
        'AmmoFatMans', 'AmmoMicroFusionCell', 'Weap10mmPistol', 'WeapNV9mmPistol', 'WeapShotgunSawedOff', 'WeapKnife',
        'WeapNVMachete', 'WeapNVServiceRifle', 'WeapLaserRifle', 'WeapHuntingRifle', 'WeapNVAntiMaterielRifle', 'WeapMinigun',
        'WeapSuperSledge', 'ArmorLeather', 'ArmorCombat', 'ArmorCombatHelmet', 'ArmorPowerT51b']

def old_cells(sx, sy, r):
    """the rule before (S.A.C.K. 1.0 - 1.0.3)"""
    cw = max(1, min(5, int(round(sx / 12.0)))); ch = max(1, min(4, int(round(sy / 12.0))))
    if r['type'] == 'ARMO' and r.get('biped', 0) & 0x4: cw, ch = max(cw, 2), max(ch, 2)
    return cw, ch

def layout(entries, cols, rows):
    """Fill.gek's layout: biggest first (stable), first free place; [(page, x, y, w, h, entry)]"""
    order = sorted(range(len(entries)), key=lambda i: -entries[i][0] * entries[i][1])
    pages, out = [[[0] * cols for _ in range(rows)]], []
    for i in order:
        w, h = min(entries[i][0], cols), min(entries[i][1], rows)
        for attempt in range(2):
            occ = pages[-1]; spot = None
            for y in range(rows - h + 1):
                for x in range(cols - w + 1):
                    if all(occ[y + b][x + a] == 0 for a in range(w) for b in range(h)): spot = (x, y); break
                if spot: break
            if spot: break
            pages.append([[0] * cols for _ in range(rows)])
        x, y = spot or (0, 0)
        for a in range(w):
            for b in range(h): pages[-1][y + b][x + a] = 1
        out.append((len(pages) - 1, x, y, w, h, i))
    return out, len(pages)

def grid_image(placed, npages, pics, cols, rows, cell, title):
    gap = 14
    W = cols * cell + 2; H = rows * cell + 2
    img = Image.new('RGB', (W, 30 + npages * (H + gap)), (24, 26, 28))
    d = ImageDraw.Draw(img)
    d.text((4, 8), title, fill=(230, 230, 230))
    for p in range(npages):
        oy = 30 + p * (H + gap)
        for y in range(rows):
            for x in range(cols):
                d.rectangle([1 + x * cell, oy + 1 + y * cell, x * cell + cell, oy + y * cell + cell], fill=(52, 55, 58), outline=(80, 84, 88))
    for pg, x, y, w, h, i in placed:
        pic, label, ow, oh = pics[i]
        oy = 30 + pg * (H + gap)
        tw, th = w * cell - 1, h * cell - 1
        q = min(tw / ow, th / oh)                    # Fill.gek 1.1: letterboxed when cut down to the grid
        iw, ih = max(1, int(ow * q)), max(1, int(oh * q))
        im = pic.resize((iw, ih), Image.LANCZOS)
        X, Y = 1 + x * cell, oy + 1 + y * cell
        d.rectangle([X, Y, X + tw, Y + th], fill=(70, 74, 60), outline=(120, 124, 100))
        img.paste(im, (X + (tw - iw) // 2, Y + (th - ih) // 2), im)
        d.text((X + 3, Y + 2), label, fill=(240, 240, 240))
    return img

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--cols', type=int, default=8); ap.add_argument('--rows', type=int, default=5)
    ap.add_argument('--cell', type=int, default=56)
    a = ap.parse_args()
    data = wbatch.find_data(); _, files = wbatch.load(data)
    read = lambda k: files[k].read(k)
    items = count.items(data, wbatch.PLUGINS)
    named = [r for r in items.values() if r['type'] in ib.KINDS and r['name'] and r['edid']]
    work = os.path.join(HERE, '_work'); os.makedirs(work, exist_ok=True)
    mp = os.path.join(work, 'preview_measure.json')
    meas = json.load(open(mp)) if os.path.isfile(mp) else {}
    keys = {}
    for r in named:
        m = ib.model_of(r)
        if m: keys.setdefault(('meshes\\' + m).lower().replace('/', '\\'), []).append(r)
    for k in keys:
        if k in meas or k not in files: continue
        try: meas[k] = list(ib.measure_key(read, k)[3:])
        except Exception as ex: meas[k] = None
    json.dump(meas, open(mp, 'w'))
    by_edid = {}
    for k, rs in keys.items():
        if meas.get(k):
            for r in rs: by_edid[r['edid']] = meas[k]
    fa, fp, pts = ib.fit_sizes(by_edid)
    head = 'cells = %.4f x size ^ %.3f  (anchors: %s)' % (fa, fp, ', '.join('%s %.1f u -> %d' % x for x in pts))
    print(head)
    # ---- the diff
    rows, kinds = [], collections.defaultdict(collections.Counter)
    for r in sorted(named, key=lambda r: (r['type'], r['edid'].lower())):
        m = ib.model_of(r); k = ('meshes\\' + m).lower().replace('/', '\\') if m else None
        if not k or not meas.get(k): continue
        sx, sy = meas[k]
        o, n = old_cells(sx, sy, r), ib.cells(sx, sy, r)
        kinds[r['type']]['same' if o == n else 'changed'] += 1
        if o != n:
            kinds[r['type']]['%dx%d -> %dx%d' % (o + n)] += 1
            if r['type'] in ('WEAP', 'ARMO'): rows.append((r['type'], r['edid'], r['name'], sx, sy, o, n))
    with open(os.path.join(work, 'sizes_diff.txt'), 'w', encoding='utf-8') as f:
        f.write(head + '\nold: 12 game units a cell, at most 5 x 4.  new: sizes.py / sizes.ini, at most 7 x 4.  '
                'Upper-body armour at least 2 x 2 in both.\nAmmo: 1 x 1 always (new).\n\n')
        f.write('== how many items change, by kind (FNV + DLC, items with a name and a model)\n')
        for t, c in sorted(kinds.items()):
            f.write('%s  same %d, changed %d' % (t, c['same'], c['changed']))
            f.write(('   ' + ', '.join('%s: %d' % (x, n) for x, n in c.most_common() if '->' in x)) if c['changed'] else '')
            f.write('\n')
        f.write('\n== every weapon and armour piece that changes (view size in game units: old -> new)\n')
        for t, e, nm, sx, sy, o, n in rows:
            f.write('%-4s %-34s %-30s %6.1f x %5.1f   %dx%d -> %dx%d\n' % (t, e, nm[:30], sx, sy, *o, *n))
    print('diff:', os.path.join(work, 'sizes_diff.txt'), '%d weapons / armour change' % len(rows))
    # ---- the grids
    textures = render3d.Textures(files)
    by = {r['edid'].lower(): r for r in named}
    olds, news = [], []
    for e in SHOW:
        r = by.get(e.lower())
        if not r: print('not found', e); continue
        m = ib.model_of(r); k = ('meshes\\' + m).lower().replace('/', '\\')
        if not meas.get(k): print('no model', e); continue
        sx, sy = meas[k]
        if r['type'] == 'WEAP': k = ib.picture_key(r)          # old pictures: the same view as before, front right
        if r['type'] == 'WEAP': k = 'wr:' + k[3:] if k.startswith('wl:') else 'wl:' + k[3:]
        o = old_cells(sx, sy, r); n = ib.cells(sx, sy, r)
        shp, h, u, mx, my = ib.measure_key(read, k)
        olds.append((ib.picture(shp, h, u, mx, my, o[0], o[1], textures), '%dx%d' % o, o[0], o[1]))
        nk = ib.picture_key(r)
        if nk != k:
            shp, h, u, mx, my = ib.measure_key(read, nk)
        news.append((ib.picture(shp, h, u, mx, my, n[0], n[1], textures), '%dx%d' % n, n[0], n[1]))
        print('%-26s old %dx%d  new %dx%d%s' % (e, o[0], o[1], n[0], n[1], '  (cartridge)' if nk != k else ''))
    po, npo = layout([(p[2], p[3]) for p in olds], a.cols, a.rows)
    pn, npn = layout([(p[2], p[3]) for p in news], a.cols, a.rows)
    A = grid_image(po, npo, olds, a.cols, a.rows, a.cell, 'OLD  (12 u a cell, max 5x4, ammo = box)  %d pages' % npo)
    B = grid_image(pn, npn, news, a.cols, a.rows, a.cell, 'NEW  (anchors, max 7x4, ammo = cartridge)  %d pages' % npn)
    sheet = Image.new('RGB', (A.width + B.width + 30, max(A.height, B.height) + 24), (24, 26, 28))
    sheet.paste(A, (0, 0)); sheet.paste(B, (A.width + 30, 0))
    ImageDraw.Draw(sheet).text((4, sheet.height - 18), head, fill=(200, 200, 200))
    out = os.path.join(work, 'sizes_grid.png')
    sheet.save(out); print('grid:', out)
    # ---- weapons facing left: every n-th weapon with a name and a model, each in its new cells
    ws = sorted({ib.model_of(r).lower(): r for r in named if r['type'] == 'WEAP' and ib.model_of(r)
                 and meas.get(('meshes\\' + ib.model_of(r)).lower().replace('/', '\\'))}.values(), key=lambda r: r['edid'].lower())
    ws = ws[::max(1, len(ws) // 60)]
    cell, pad, colw = 40, 8, 7 * 40 + 8
    tiles = []
    for r in ws:
        k = ib.picture_key(r)
        shp, h, u, mx, my = ib.measure_key(read, k)
        w, hh = ib.cells(mx, my, r)
        tiles.append((ib.picture(shp, h, u, mx, my, w, hh, textures).resize((w * cell, hh * cell), Image.LANCZOS), r))
    cols = 4
    rowsh = []
    for i in range(0, len(tiles), cols): rowsh.append(max(t[0].height for t in tiles[i:i + cols]) + 16)
    sheet = Image.new('RGB', (cols * (colw + pad) + pad, sum(rowsh) + pad), (24, 26, 28)); d = ImageDraw.Draw(sheet)
    y = pad
    for i in range(0, len(tiles), cols):
        for j, (im, r) in enumerate(tiles[i:i + cols]):
            x = pad + j * (colw + pad)
            d.rectangle([x, y, x + im.width - 1, y + im.height - 1], fill=(52, 55, 58))
            sheet.paste(im, (x, y), im)
            d.text((x, y + im.height + 1), r['edid'][:34], fill=(200, 200, 200))
        y += rowsh[i // cols]
    out = os.path.join(work, 'weapons_left.png'); sheet.save(out); print('weapons:', out, len(tiles))
