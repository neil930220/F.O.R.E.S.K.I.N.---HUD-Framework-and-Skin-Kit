"""Prototype sheet: silhouette vs detail modes for a few weapons (scratch, not part of the build)."""
import os, sys, json, time
from PIL import Image, ImageDraw
import batch, render, render3d
from bsa import BSA
from nif import Nif
D = batch.find_data()
weap, files = batch.load(D)
TEX = ['Fallout - Textures', 'Fallout - Textures2', 'Update'] + [p + ' - Main' for p in batch.PLUGINS[1:]]
tfiles = {}
for b in TEX:
    a = BSA(os.path.join(D, b + '.bsa'))
    for k in a.files: tfiles[k] = a
tx = render3d.Textures(tfiles)
ov_all = json.load(open('overrides.json'))
cols = sys.argv.pop(1).split(',') if len(sys.argv) > 1 and ',' in sys.argv[1] else ['silhouette', 'shade', 'tex', 'color']
names = sys.argv[1:] or ['WeapNV357Revolver', 'WeapNVServiceRifle', 'WeapNVMachete']
S = int(os.environ.get('SHEET_SCALE', '2'))
img = Image.new('RGB', (len(cols) * (252 * S + 8), len(names) * (96 * S + 22)), (50, 50, 50)); d = ImageDraw.Draw(img)
for k, c in enumerate(cols): d.text((k * (252 * S + 8) + 4, 2), c, fill=(255, 220, 0))
for r, e in enumerate(names):
    w = weap[e]; key = ('meshes\\' + w['model']).lower().replace('/', '\\'); ov = ov_all.get(e, {})
    nif = Nif(files[key].read(key)); anim = w.get('anim', 0)
    for k, c in enumerate(cols):
        t = time.time()
        if c == 'silhouette':
            m = batch.make(nif, anim, ov)
            ic = Image.new('RGBA', m.size, (255, 255, 255, 0)); ic.putalpha(m.point(lambda v: v * 204 // 255))
        else:
            import zlib
            ic = render3d.make_detail(nif, anim, ov, c, tx, batch.MELEE, batch.LAUNCHER_AXES, batch.SMALL, zlib.crc32(e.encode()))
            ic.save(f'_work/proto_{e}_{c}.png')
        cell = Image.new('RGB', ic.size, (24, 26, 24)); cell.paste(ic, (0, 0), ic)
        img.paste(cell.resize((252 * S, 96 * S), Image.LANCZOS), (k * (252 * S + 8), 16 + r * (96 * S + 22)))
        print(e, c, round(time.time() - t, 2), 's')
os.makedirs('_work', exist_ok=True)
img.save('_work/proto_sheet.png')
