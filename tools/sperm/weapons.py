"""S.P.E.R.M. weapon pictures for F.O.R.E.S.K.I.N.'s weapon icon (Source=WpnIcon / WpnIconDetail): every weapon of the
load order - mods, TTW, and the game's own (so a weapon replacer's new model shows) - as the white silhouette and the
detailed black-and-white picture, both sides. Same files and names as FORESKIN's own:
  textures\\FORESKIN\\Weapon\\{Right,Left}\\<EditorID>.dds        (BC2, white, alpha 204)
  textures\\FORESKIN\\WeaponDetail\\{Right,Left}\\<EditorID>.dds  (BC3, grey + ink lines; Left = the other side)
FORESKIN's DxWpnIcon looks there first, so nothing else has to change."""
import os, json
MOD_NAME = 'FORESKIN Local Weapon Icons'
CACHE = '_sperm_weapons.json'
VERSION = 'w1'            # bump when the pictures change, so every weapon is drawn again
REL = os.path.join('textures', 'FORESKIN')

def collect(src, log=print):
    """{EditorID: (model key, anim type)} - the playable weapons of the load order, a later plugin winning"""
    import esm, wbatch
    weap = {}
    for p in src.plugins:
        path = src.plugin_paths.get(p.lower())
        if not path: continue
        try:
            for r in esm.weapons(path).values():
                if r.get('edid'): weap[r['edid']] = r
        except Exception as ex:
            log('  plugin not read: %s %s' % (p, repr(ex)[:80]))
    out = {}
    for e, r in weap.items():
        if not r.get('model') or r.get('dflags', 0) & 0x80 or e in wbatch.EXCLUDE or e.lower().startswith(wbatch.EXCLUDE_PREFIX):
            continue
        k = ('meshes\\' + r['model']).lower().replace('/', '\\')
        if k in src: out[e] = (k, r.get('anim', 0))
    return out

def overrides():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overrides.json')
    return json.load(open(p)) if os.path.isfile(p) else {}

def paths(out, e):
    return [os.path.join(out, REL, d, s, e + '.dds') for d in ('Weapon', 'WeaponDetail') for s in ('Right', 'Left')]

def draw(src_read, textures, e, key, anim, ov, out):
    """both pictures of one weapon, both sides"""
    import wbatch, render
    from nif import Nif
    from PIL import Image
    nif = Nif(src_read(key))
    sil = wbatch.make(nif, anim, ov)
    det = wbatch.make_detail(nif, anim, ov, textures, e)
    pr, pl, dr, dl = paths(out, e)
    render.write_dds(pr, sil)
    render.write_dds(pl, sil.transpose(Image.FLIP_LEFT_RIGHT))
    render.write_dds_bc3(dr, det[0])
    render.write_dds_bc3(dl, det[1])
