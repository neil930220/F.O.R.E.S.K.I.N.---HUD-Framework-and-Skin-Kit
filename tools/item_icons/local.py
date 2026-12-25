"""S.A.C.K. item icons for the player's own load order (every item of the active plugins, as it looks in this game -
mods that change an item's model or textures included). Output, a mod folder of its own:
  config\\FORESKIN\\Addons\\SACK\\items_local.ini   [Icon] EditorID=<picture>,<across>,<down>  (S.A.C.K. reads it first)
  textures\\FORESKIN\\Addons\\SACK\\Local\\<picture>.dds
Made from other mods' files: for the player's own game, not to be shared.
  python3 tools/item_icons/local.py [--profile P] [--out FOLDER] [--seconds 38] [--part 0/2]
Run it again until it says "all done": it measures every model first (sizes), then writes the index, then makes the
pictures; each run goes on where the last stopped. Two runs at once with --part 0/2 and 1/2 use two cores."""
import os, sys, re, json, time, zlib, argparse, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loadorder, shortname
SHORT_OV = shortname.overrides(os.path.join(HERE, '..', '..', 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'shortnames.ini'))
import batch as wbatch, render3d                       # tools/weapon_icons (detail-icons version)
from nif import Nif
_sp = importlib.util.spec_from_file_location('item_batch', os.path.join(HERE, 'batch.py'))
ib = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(ib)

class MipTextures(render3d.Textures):
    """render3d.Textures, but a DDS is decoded only at the mip level the shape needs (mod textures are 2K / 4K: decoding
    all of it and shrinking it afterwards was most of the time). Falls back to the full decode for anything else."""
    BLOCK = {b'DXT1': 8, b'DXT3': 16, b'DXT5': 16}
    def __init__(self, files):
        super().__init__(files)
        self.used = set()                      # the textures asked for since the last forget()
    def forget(self):
        """lets go of every texture (two items hardly ever share one); returns the ones used since the last time"""
        used, self.used = sorted(self.used), set()
        self.cache.clear(); self.mips.clear()
        return used
    def get_for(self, shape):
        import io, struct, numpy as np
        from PIL import Image
        path = shape['tex'].lower().replace('/', '\\')
        key = path if path.startswith('textures\\') else 'textures\\' + path
        self.used.add(key)
        if key not in self.files: return None
        if key not in self.cache:
            try:
                d = self.files[key].read(key)
                h, w = struct.unpack_from('<II', d, 12); mips = struct.unpack_from('<I', d, 28)[0] or 1
                four = d[84:88]
                self.cache[key] = (d, w, h, mips, four) if d[:4] == b'DDS ' and four in self.BLOCK else None
            except Exception: self.cache[key] = None
        meta = self.cache[key]
        if meta is None: return super().get_for(shape)
        d, w, h, mips, four = meta
        f = np.sqrt(max(shape.get('uv_area', 0), 1e-9) * w * h / max(shape.get('px_area', 1), 1.0))
        lvl = min(int(np.floor(np.log2(f))) if f > 1 else 0, mips - 1)
        mk = (key, lvl)
        if mk not in self.mips:
            bs, off, lw, lh = self.BLOCK[four], 128, w, h
            for _ in range(lvl):
                off += max(1, (lw + 3) // 4) * max(1, (lh + 3) // 4) * bs; lw, lh = max(1, lw >> 1), max(1, lh >> 1)
            size = max(1, (lw + 3) // 4) * max(1, (lh + 3) // 4) * bs
            hdr = bytearray(d[:128]); struct.pack_into('<II', hdr, 12, lh, lw); struct.pack_into('<I', hdr, 28, 1)
            try:
                img = Image.open(io.BytesIO(bytes(hdr) + d[off:off + size])).convert('RGB')
                self.mips[mk] = np.asarray(img, np.float32) / 255.0
            except Exception:
                return super().get_for(shape)
        return self.mips[mk]

GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game'))
WORK = os.path.join(HERE, '_work', 'local')

def model_key(r):
    m = ib.model_of(r)
    return ('meshes\\' + m).lower().replace('/', '\\') if m else None

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--profile'); ap.add_argument('--out', default=os.path.join(GAME, 'mods', 'FORESKIN - SACK (dev)'))
    ap.add_argument('--seconds', type=float, default=38); ap.add_argument('--part', default='0/1')
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(WORK, exist_ok=True)
    prof = a.profile or re.search(r'selected_profile=@ByteArray\((.*)\)', open(os.path.join(GAME, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    src = loadorder.MO2(GAME, prof, wbatch.find_data())
    its = [r for r in loadorder.items(src, log=lambda s: None).values() if r['type'] in ib.KINDS and r['name'] and r['edid']]
    ib.borrow_models(its)
    jobs = {}
    for r in its:
        k = ib.picture_key(r)                                   # a mesh, or one cartridge for ammo (cartridge.py)
        if k: jobs.setdefault(ib.picture_id(k), (k, []))[1].append(r)
    # 1. sizes of every model (the view's width / height in game units), kept between runs
    sp = os.path.join(WORK, 'sizes.json')
    sizes = json.load(open(sp)) if os.path.isfile(sp) else {}
    k, n = map(int, a.part.split('/'))
    todo = [p for p in sorted(jobs) if p not in sizes]
    if todo:
        if k != 0:
            print('part %s: waiting for part 0 to measure the models (%d left)' % (a.part, len(todo))); sys.exit(0)
        for p in todo:
            if time.time() - t0 > a.seconds: break
            key = jobs[p][0]
            try:
                if ib.model_key(key) and ib.model_key(key) not in src: raise KeyError('not in the game files')
                _, _, _, sx, sy = ib.measure_key(src.read, key)
                sizes[p] = [float(sx), float(sy)]
            except Exception as ex:
                sizes[p] = 'FAIL ' + repr(ex)[:100]
        json.dump(sizes, open(sp, 'w'))
        left = sum(1 for p in jobs if p not in sizes)
        print('measured: %d of %d models (%d failed)%s (%.0f s)' % (len(jobs) - left, len(jobs), sum(1 for v in sizes.values() if isinstance(v, str)), '' if left else ' - run again for the pictures', time.time() - t0))
        if left: sys.exit(0)
    # 2. the index (every run writes it again - cheap)
    pics = {}
    lines = []
    ib.fit_sizes({r['edid']: sizes[p] for p, (key, rs) in jobs.items() if isinstance(sizes.get(p), list) for r in rs})
    for p, (key, rs) in jobs.items():
        if not isinstance(sizes.get(p), list): continue
        sx, sy = sizes[p]
        for r in rs:
            w, h = ib.cells(sx, sy, r)
            lines.append((r['edid'], p, w, h, r.get('cat', 0), shortname.for_item(r, w, SHORT_OV) or '-')); pics.setdefault(p, set()).add((w, h))
            for e in ib.hard_ids(r): lines.append((e,) + lines[-1][1:])           # Bobby Pin, caps: by form id too
    first = {p: sorted(s)[0] for p, s in pics.items()}
    name = lambda p, w, h: p if (w, h) == first[p] else '%s_%dx%d' % (p, w, h)
    ini = os.path.join(a.out, 'config', 'FORESKIN', 'Addons', 'SACK', 'items_local.ini')
    if k == 0:
        os.makedirs(os.path.dirname(ini), exist_ok=True)
        seen = {}
        for e, p, w, h, c, sn in lines: seen[e.lower()] = (e, '%s,%d,%d,%d' % (name(p, w, h), w, h, c), sn)
        with open(ini, 'w', encoding='cp1252', errors='replace', newline='\r\n') as f:
            f.write('; S.A.C.K. pictures for this load order (profile %s), made by tools/item_icons/local.py\n' % prof)
            f.write('; from this game\'s own files - for this game only, not to be shared.\n[Icon]\n')
            for e, v, sn in sorted(seen.values(), key=lambda x: x[0].lower()): f.write('%s=%s\n' % (e, v))
            f.write('\n[Short]\n')
            for e, v, sn in sorted(seen.values(), key=lambda x: x[0].lower()): f.write('%s=%s\n' % (e, sn))
    # 3. the pictures (this part's share)
    out = os.path.join(a.out, 'textures', 'FORESKIN', 'Addons', 'SACK', 'Local')
    os.makedirs(out, exist_ok=True)
    mine = [p for i, p in enumerate(sorted(pics)) if i % n == k]
    textures = MipTextures(src)
    style_since = os.path.getmtime(os.path.join(WORK, 'style2_since')) if os.path.isfile(os.path.join(WORK, 'style2_since')) else 0
    made = done = bad = 0
    for p in mine:
        for w, h in sorted(pics[p]):
            path = os.path.join(out, name(p, w, h) + '.dds')
            if os.path.isfile(path) and os.path.getmtime(path) > style_since: done += 1; continue   # else: older than WORK/style2_since - made again
            if time.time() - t0 > a.seconds: break
            try:
                shapes, hh, uu, sx, sy = ib.measure_key(src.read, jobs[p][0])
                ib.picture(shapes, hh, uu, sx, sy, w, h, textures).save(path, pixel_format='DXT5')
                made += 1
            except Exception as ex:
                bad += 1
                with open(os.path.join(WORK, 'fail_%d.txt' % k), 'a') as f: f.write('%s %s %s\n' % (p, jobs[p][0], repr(ex)[:120]))
    total = sum(len(pics[p]) for p in mine)
    print('part %s: %d items in the index, pictures %d of %d there, %d made now, %d failed%s (%.0f s)' % (a.part, len(lines), done + made, total, made, bad, ' - all done' if done + made + bad >= total else '', time.time() - t0))
