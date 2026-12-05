"""S.A.C.K. item icons: a contact sheet of some made pictures, on grey cells, with the item name (quality check).
  python3 tools/item_icons/overview.py [count] [seed] [out.png]"""
import os, sys, random
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count                                   # the detail-icons tools first: their batch.py is 'batch'
import importlib.util
_sp = importlib.util.spec_from_file_location('item_batch', os.path.join(HERE, 'batch.py'))
batch = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(batch)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 70
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, '_work', 'overview.png')
J = batch.jobs(batch.wbatch.find_data())
png = os.path.join(HERE, '_work', 'png')
have = sorted(f[:-4] for f in os.listdir(png) if f.endswith('.png') and '_' not in f)
random.Random(seed).shuffle(have)
pick = have[:n]
C = 42                                            # half size: 42 px a cell on the sheet
tiles = []
for pid in pick:
    im = Image.open(os.path.join(png, pid + '.png'))
    cw, ch = im.width // batch.PX, im.height // batch.PX
    im = im.resize((cw * C, ch * C), Image.LANCZOS)
    rs = J[pid][1] if pid in J else []
    tiles.append((im, cw, ch, (rs[0]['type'] + ' ' + rs[0]['name'])[:20] if rs else pid))
W = 15 * C + 16 * 6
rows, row, x = [], [], 6
for t in sorted(tiles, key=lambda t: -t[2]):
    w = max(t[0].width, 6.5 * 7)
    if x + w > W and row: rows.append(row); row, x = [], 6
    row.append(t); x += w + 6
if row: rows.append(row)
H = sum(max(t[0].height for t in r) + 18 for r in rows) + 6
sheet = Image.new('RGB', (W, H), (28, 30, 32)); d = ImageDraw.Draw(sheet)
y = 6
for r in rows:
    x = 6
    for im, cw, ch, lab in r:
        for i in range(cw):
            for j in range(ch):
                d.rectangle([x + i * C, y + j * C, x + (i + 1) * C - 1, y + (j + 1) * C - 1], fill=(58, 61, 64), outline=(90, 94, 98))
        sheet.paste(im, (x, y), im); d.text((x, y + im.height + 2), lab[:max(6, int(max(im.width, 45) / 6.5))], fill=(190, 195, 200))
        x += max(im.width, int(6.5 * 7)) + 6
    y += max(t[0].height for t in r) + 18
sheet.save(out); print(out, sheet.size, len(have), 'pictures')
