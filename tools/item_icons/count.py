"""S.A.C.K. item icons: how many items of each kind, how many different models (FNV + DLC, TTW).
  python3 tools/item_icons/count.py [--ttw]"""
import os, sys, collections, struct
HERE = os.path.dirname(os.path.abspath(__file__))
# the detail-icons version of tools/weapon_icons (has esm.records, render3d) - until chat/detail-icons is merged
for c in [os.path.join(HERE, '..', '..', '..', 'detail-icons', 'tools', 'weapon_icons'), os.path.join(HERE, '..', 'weapon_icons')]:
    if os.path.isfile(os.path.join(c, 'render3d.py')): sys.path.insert(0, c); break
import esm, batch
sys.path.insert(0, HERE); import itemcat
KINDS = [b'ARMO', b'AMMO', b'ALCH', b'MISC', b'BOOK', b'KEYM', b'NOTE', b'IMOD', b'CHIP', b'CCRD', b'CMNY', b'WEAP']
def items(folder, plugins):
    out = {}
    for p in plugins:
        path = os.path.join(folder, p + '.esm')
        if not os.path.isfile(path): continue
        recs, origin = itemcat.records(path, set(KINDS))
        for key, (t, subs, flags) in recs.items():
            e = subs.get(b'EDID', b'').rstrip(b'\0').decode('cp1252')
            m = {k.decode(): subs[k].rstrip(b'\0').decode('cp1252') for k in (b'MODL', b'MOD2', b'MOD3', b'MOD4') if k in subs}
            biped = struct.unpack_from('<I', subs[b'BMDT'], 0)[0] if t == b'ARMO' and len(subs.get(b'BMDT', b'')) >= 4 else 0
            out[key] = dict(type=t.decode(), edid=e, name=subs.get(b'FULL', b'').rstrip(b'\0').decode('cp1252', 'replace'), models=m, plugin=p, biped=biped, cat=itemcat.category(t, subs, flags))
            if t == b'AMMO' and len(subs.get(b'DAT2', b'')) >= 16:          # the case it leaves (hand-load MISC item)
                cf = struct.unpack_from('<I', subs[b'DAT2'], 12)[0]
                if cf: out[key]['casing_key'] = origin(cf)
            out[key]['fid'] = key                                          # (origin plugin, form index)
            if t == b'NOTE' and subs.get(b'DATA'):                         # 0 sound, 1 text, 2 image, 3 voice
                out[key]['note'] = subs[b'DATA'][0]
    for r in out.values():                     # the case's EditorID / name (S.P.E.R.M. ammo: a hint at the calibre)
        c = out.get(r.pop('casing_key', None))
        if c: r['casing'] = (c['edid'], c['name'])
    return out
if __name__ == '__main__':
    data = batch.find_data()
    it = items(data, batch.PLUGINS)
    if '--ttw' in sys.argv:
        it.update(items(batch.find_ttw(), batch.TTW_PLUGINS))
    named = {k: r for k, r in it.items() if r['name']}
    c = collections.Counter(r['type'] for r in named.values())
    def model(r):
        m = r['models']
        return (m.get('MOD2') or m.get('MODL') or '').lower() if r['type'] == 'ARMO' else m.get('MODL', '').lower()
    mods = collections.defaultdict(set)
    for r in named.values():
        if model(r): mods[r['type']].add(model(r))
    print('items with a name (shown in game), by kind - and different models')
    for t, n in c.most_common(): print('  %s %5d  %5d models' % (t, n, len(mods[t])))
    print('  total %d items, %d models' % (sum(c.values()), len(set().union(*mods.values()))))
