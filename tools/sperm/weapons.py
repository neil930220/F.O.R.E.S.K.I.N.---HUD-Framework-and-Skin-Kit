"""S.P.E.R.M. weapon pictures for F.O.R.E.S.K.I.N.'s weapon icon (Source=WpnIcon / WpnIconDetail): every weapon of the
load order - mods, TTW, and the game's own (so a weapon replacer's new model shows) - as the white silhouette and the
detailed black-and-white picture, both sides. Same files and names as FORESKIN's own:
  textures\\FORESKIN\\Weapon\\{Right,Left}\\<EditorID>.dds        (BC2, white, alpha 204)
  textures\\FORESKIN\\WeaponDetail\\{Right,Left}\\<EditorID>.dds  (BC3, grey + ink lines; Left = the other side)
FORESKIN's DxWpnIcon looks there first, so nothing else has to change."""
import os, re, json
MOD_NAME = 'FORESKIN Local Weapon Icons'
CACHE = '_sperm_weapons.json'
VERSION = 'w1'            # bump when the pictures change, so every weapon is drawn again
REL = os.path.join('textures', 'FORESKIN')

def lay_down(src, items):
    """A fist weapon whose first model is the pair as worn on both hands (two small parts far apart: Love Tap, Plunkett's Valid
    Points, Holotag Fist, Dog Tag Fist, Recompense of the Fallen, 13 to 15 times as wide as high; no other of the 42 fist
    weapons has more than 2.6) is shown by its model on the ground (MOD4), like the plain Brass Knuckles: else its icon is
    nearly blank and its item picture 7 x 2 cells large"""
    import render
    from nif import Nif
    for r in items.values():
        m = r['models']
        if r['type'] != 'WEAP' or r.get('anim', 0) != 0 or not (m.get('MODL') and m.get('MOD4')): continue
        k, g = (('meshes\\' + m[f]).lower().replace('/', '\\') for f in ('MODL', 'MOD4'))
        if k not in src or g not in src: continue
        try: P, _ = render.silhouette(Nif(src.read(k)))
        except Exception: continue                          # (a model that cannot be read is named when it is drawn)
        w, h = P.max(0) - P.min(0)
        if w > 10 * h: r['models'] = dict(m, MODL=m['MOD4'])

def collect(src, items):
    """{EditorID: (model key, anim type)} - the playable weapons among loadorder.items(). A weapon without a model of its
    own has its world model (MOD4: Brass Knuckles and other unarmed ones). A weapon that a later plugin renames has its
    picture under the old name too: GetEditorID gives that one in game"""
    import wbatch
    out, old = {}, {}
    for r in items.values():
        if r['type'] != 'WEAP' or r.get('dflags', 0) & 0x80: continue
        m = r['models'].get('MODL') or r['models'].get('MOD4')
        if not m: continue
        k = ('meshes\\' + m).lower().replace('/', '\\')
        if k not in src: continue
        for names, d in (((r['edid'],), out), (r.get('aliases', ()), old)):
            for e in names:
                if e and not re.search(r'[\\/:*?"<>|]', e) and e not in wbatch.EXCLUDE and not e.lower().startswith(wbatch.EXCLUDE_PREFIX):
                    d[e] = (k, r.get('anim', 0))
    have = {e.lower() for e in out}
    out.update({e: v for e, v in old.items() if e.lower() not in have})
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
