"""S.P.E.R.M. style preview: the same items in STYLE 1 (old) and STYLE 2 (new), on S.A.C.K.'s cell colour.
  python3 tools/item_icons/style_preview.py [--profile P] [--out sheet.png] [names ...]"""
import os, sys, re, time, zlib, argparse, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loadorder
import batch as wbatch                                   # tools/weapon_icons (detail-icons version)
from nif import Nif
from PIL import Image, ImageDraw
_sp = importlib.util.spec_from_file_location('item_batch', os.path.join(HERE, 'batch.py'))
ib = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(ib)
_sl = importlib.util.spec_from_file_location('item_local', os.path.join(HERE, 'local.py'))
lo = importlib.util.module_from_spec(_sl); _sl.loader.exec_module(lo)

NAMES = ['Stimpak', 'Nuka-Cola', '10mm Pistol', 'Hunting Rifle', 'Leather Armor', 'Scrap Metal', 'Purified Water',
         'Wonderglue', 'Combat Armor', 'Cowboy Hat', 'Sensor Module', 'Big Book of Science']

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--profile'); ap.add_argument('--out', default=os.path.join(HERE, '_work', 'style_preview.png'))
    ap.add_argument('names', nargs='*')
    a = ap.parse_args()
    t0 = time.time()
    prof = a.profile or re.search(r'selected_profile=@ByteArray\((.*)\)', open(os.path.join(lo.GAME, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    src = loadorder.MO2(lo.GAME, prof, wbatch.find_data())
    its = loadorder.items(src, log=lambda s: None)
    want = a.names or NAMES
    pick = []
    for nm in want:
        r = next((r for r in its.values() if r['type'] in ib.KINDS and r['name'] == nm and lo.model_key(r)), None)
        if r: pick.append(r)
    textures = lo.MipTextures(src)
    rows = []
    for r in pick:
        try:
            shapes, h, u, sx, sy = ib.measure(Nif(src.read(lo.model_key(r))))
            w, hh = ib.cells(sx, sy, r)
            rows.append((r['name'], ib.picture(shapes, h, u, sx, sy, w, hh, textures, style=1),
                         ib.picture(shapes, h, u, sx, sy, w, hh, textures, style=2)))
        except Exception as ex:
            print('skip', r['name'], repr(ex)[:80])
    cell = (16, 18, 20)
    Wd = max(o.width for _, o, _ in rows) if rows else 100
    Ht = sum(max(o.height, 1) + 18 for _, o, _ in rows) + 10
    sheet = Image.new('RGB', (2 * Wd + 40, Ht), (8, 8, 8))
    d = ImageDraw.Draw(sheet)
    y = 5
    for nm, o, n in rows:
        for i, im in enumerate((o, n)):
            x = 10 + i * (Wd + 20)
            sheet.paste(Image.new('RGB', im.size, cell), (x, y + 14))
            sheet.paste(im, (x, y + 14), im)
        d.text((10, y), nm + '   (old | new)', fill=(200, 200, 200))
        y += im.height + 18
    sheet.save(a.out)
    print('written', a.out, len(rows), 'items, %.0f s' % (time.time() - t0))
