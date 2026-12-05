"""Weapon icons for FORESKIN: a white silhouette for every playable weapon of Fallout: New Vegas + its DLC, made from the
game's own meshes (BSA -> NIF -> side view). Output: core/textures/FORESKIN/Weapon/{Right,Left}/<EditorID>.dds and one
picture per weapon type in Placeholder_{Right,Left}/<type>.dds. Right = muzzle left (MUX layout), Left = mirrored.
252 x 96, white, alpha 204, BC2. Per-weapon fixes in overrides.json.

  python3 tools/weapon_icons/batch.py [--detail] [--ttw [<TTW folder>]] [--data <Fallout New Vegas\\Data>] [--out <folder>] [--preview <folder>] [EditorID ...]
"""
import os, sys, json, argparse
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import esm, render, render3d, zlib
from bsa import BSA
from nif import Nif

PLUGINS = ['FalloutNV', 'DeadMoney', 'HonestHearts', 'OldWorldBlues', 'LonesomeRoad', 'GunRunnersArsenal',
           'ClassicPack', 'MercenaryPack', 'TribalPack', 'CaravanPack']
BSAS = ['Fallout - Meshes', 'Update'] + [p + ' - Main' for p in PLUGINS[1:]]
SMALL = {0, 3, 4, 10, 11, 12}          # sidearms, fists, grenades, mines: 170 x 96
MELEE = {1, 2, 13}                     # laid along the box diagonal, grip lower right
LAUNCHER_AXES = {9: [1, 0]}            # launchers point along the mesh's Y axis
# scripted effects, test and debug forms that are not real player weapons
EXCLUDE = {'ModTest', 'NellisArtillery', 'SatcomNuclearStrike', 'WeapNVDebugMegaPistol', 'WeapTeslaChainEffect',
           'WeapTeslaChainEffect02', 'WeapTeslaChainEffect03', 'WeapTeslaChainEffect04', 'DLC05ShockBatonFX',
           'WeapNVDogTagFist', 'WeapNVDogTagFistUnique', 'TrapBaseball', 'DLC02TestGun', 'DemoLaserRifle'}
EXCLUDE_PREFIX = ('test', 'dlc03weapteslachaineffect')
# one picture per weapon type (GetWeaponType 0..13), for weapons without an icon of their own
PLACEHOLDERS = {'HandToHand': 'WeapNVBoxingGloves', 'Melee1Hand': 'WeapNVMachete', 'Melee2Hand': 'WeapSuperSledge',
                'Pistol': 'WeapNV9mmPistol', 'PistolEnergy': 'WeapLaserPistol', 'Rifle': 'WeapHuntingRifle',
                'RifleAuto': 'WeapNVAssaultCarbine', 'RifleEnergy': 'WeapLaserRifle', 'Handle': 'WeapMinigun',
                'Launcher': 'WeapMissileLauncher', 'GrenadeThrow': 'WeapGrenadeFrag', 'LandMine': 'WeapMineFrag',
                'MineDrop': 'WeapMineFrag', 'Thrown': 'WeapNVThrowingSpear'}

TEX_BSAS = ['Fallout - Textures', 'Fallout - Textures2', 'Update'] + [p + ' - Main' for p in PLUGINS[1:]]
TTW_TEX_BSAS = ['Fallout - Textures', 'Fallout - Textures2', 'Fallout3 - Textures', 'Anchorage - Main', 'ThePitt - Main',
                'BrokenSteel - Main', 'PointLookout - Main', 'Zeta - Main', 'TaleOfTwoWastelands - Textures',
                'TaleOfTwoWastelands - Main', 'YUPTTW - Main']
DETAIL_STYLE = 'bw_ink'   # see render3d: grey from the game texture, lit, hard contrast, ink lines, a little grain

TTW_PLUGINS = ['Fallout3', 'Anchorage', 'ThePitt', 'BrokenSteel', 'PointLookout', 'Zeta', 'TaleOfTwoWastelands', 'YUPTTW']
TTW_BSAS = ['Fallout - Meshes', 'Fallout3 - Meshes', 'Anchorage - Main', 'ThePitt - Main', 'BrokenSteel - Main',
            'PointLookout - Main', 'Zeta - Main', 'TaleOfTwoWastelands - Main', 'YUPTTW - Main']

def find_ttw():
    for c in ['../game/mods', '../../game/mods']:
        p = os.path.join(HERE, '..', '..', c)
        if os.path.isdir(p):
            for d in os.listdir(p):
                if os.path.isfile(os.path.join(p, d, 'TaleOfTwoWastelands.esm')): return os.path.join(p, d)
    sys.exit('TTW folder not found - pass --ttw <folder>')

def find_data():
    for c in ['../game/[NoDelete] Stock New Vegas/Data', '../../game/[NoDelete] Stock New Vegas/Data']:
        p = os.path.join(HERE, '..', '..', c)
        if os.path.isfile(os.path.join(p, 'FalloutNV.esm')): return p
    sys.exit('Fallout New Vegas Data folder not found - pass --data')

def load(data, ttw=None):
    """ttw: the installed Tale of Two Wastelands folder -> only the weapons FNV + DLC do not have"""
    def read(folder, plugins):
        w = {}
        for p in plugins:
            for r in esm.weapons(os.path.join(folder, p + '.esm')).values():
                if r.get('edid'): w[r['edid']] = r
        return w
    weap = read(data, PLUGINS)
    if ttw:
        base = set(weap)
        weap.update(read(ttw, TTW_PLUGINS))
        weap = {e: r for e, r in weap.items() if e not in base}
    weap = {e: r for e, r in weap.items()
            if r.get('model') and not r.get('dflags', 0) & 0x80 and e not in EXCLUDE
            and not e.lower().startswith(EXCLUDE_PREFIX)}
    files = {}
    for folder, names in [(data, BSAS + TEX_BSAS)] + ([(ttw, TTW_BSAS + TTW_TEX_BSAS)] if ttw else []):
        for b in names:
            if not os.path.isfile(os.path.join(folder, b + '.bsa')): continue
            a = BSA(os.path.join(folder, b + '.bsa'))
            for k in a.files: files[k] = a
    return weap, files

def auto_axes(nif, anim, ov):
    """a weapon that would stand upright with the usual axes (a mod's launcher modelled like a rifle, ...) is laid down
    on its two longest axes instead; the game's own weapons never stand, so their pictures stay as they are"""
    if 'axes' in ov or ov.get('melee') or anim in MELEE or anim in (0, 10, 11, 12): return ov   # fists, grenades, mines stand on purpose
    import numpy as np
    P3, _ = render.silhouette(nif, axes='thin')
    ext = P3.max(0) - P3.min(0)
    i, j = LAUNCHER_AXES.get(anim, [0, 1])
    if ext[j] <= ext[i] * 1.6: return ov
    o = [int(k) for k in np.argsort(-ext)]
    return dict(ov, axes=o[:2])

def make(nif, anim, ov):
    bw = 170 if anim in SMALL else 252
    if (anim in MELEE and 'axes' not in ov) or ov.get('melee'):
        P3, T = render.silhouette(nif, axes='thin')
        P, T = render.melee_pose(P3, T, (bw, 96))
        flip_x = False
    else:
        ov = auto_axes(nif, anim, ov)
        axes = ov.get('axes', LAUNCHER_AXES.get(anim, [0, 1]))
        P, T = render.silhouette(nif, axes=tuple(axes), angle=ov.get('angle', 0))
        flip_x = True
    if ov.get('flip_y'): P[:, 1] = -P[:, 1]
    if ov.get('flip_x'): flip_x = not flip_x
    return render.draw(P, T, bw, 96, align='right', flip_x=flip_x)

def make_detail(nif, anim, ov, textures, edid):
    """(Right, Left): the weapon's right side muzzle left, its real left side muzzle right"""
    seed = zlib.crc32(edid.encode())
    ov = auto_axes(nif, anim, ov)
    return tuple(render3d.make_detail(nif, anim, ov, DETAIL_STYLE, textures, MELEE, LAUNCHER_AXES, SMALL, seed, side)
                 for side in ('right', 'left'))

def save_detail(out, sub, name, pair):
    render.write_dds_bc3(os.path.join(out, sub + 'Right', name + '.dds'), pair[0])
    render.write_dds_bc3(os.path.join(out, sub + 'Left', name + '.dds'), pair[1])

def save(out, sub, name, m):
    render.write_dds(os.path.join(out, sub + 'Right', name + '.dds'), m)
    render.write_dds(os.path.join(out, sub + 'Left', name + '.dds'), m.transpose(Image.FLIP_LEFT_RIGHT))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--data'); ap.add_argument('--out', default=os.path.join(HERE, '..', '..', 'core', 'textures', 'FORESKIN', 'Weapon'))
    ap.add_argument('--preview', default=os.path.join(HERE, '_work', 'png')); ap.add_argument('only', nargs='*')
    ap.add_argument('--ttw', nargs='?', const='auto', help='TTW weapons only (folder of the installed TTW; default: find it)')
    ap.add_argument('--detail', action='store_true', help='detail icons (WeaponDetail, BC3) instead of silhouettes')
    ap.add_argument('--list', action='store_true', help='only print the EditorIDs that would be made (for splitting a run)')
    a = ap.parse_args()
    if a.ttw:
        if a.out.endswith(os.path.join('core', 'textures', 'FORESKIN', 'Weapon')):
            a.out = os.path.join(HERE, '..', '..', 'ttw', 'textures', 'FORESKIN', 'Weapon')
        a.preview = os.path.join(HERE, '_work', 'png_ttw')
    if a.detail:
        a.out = a.out.rstrip('/\\') + 'Detail' if a.out.rstrip('/\\').endswith('Weapon') else a.out
        a.preview += '_detail'
    overrides = json.load(open(os.path.join(HERE, 'overrides.json')))
    weap, files = load(a.data or find_data(), (find_ttw() if a.ttw == 'auto' else a.ttw) if a.ttw else None)
    textures = render3d.Textures(files)
    if a.list:
        print('\n'.join(sorted(weap))); sys.exit(0)
    os.makedirs(a.preview, exist_ok=True)
    cache, log, made = {}, [], {}
    for e, r in sorted(weap.items()):
        if a.only and e not in a.only: continue
        ov = overrides.get(e, {})
        model = ov.get('model', r['model'])
        key = ('meshes\\' + model).lower().replace('/', '\\')
        anim = r.get('anim', 0)
        try:
            ck = (key, json.dumps(ov, sort_keys=True), anim)
            if a.detail:
                ck = ck + (e,)          # the grain seed is per EditorID
                m = made[e] = make_detail(Nif(files[key].read(key)), anim, ov, textures, e)
                save_detail(a.out, '', e, m)
                m[0].save(os.path.join(a.preview, e + '.png'))
            else:
                if ck not in cache: cache[ck] = make(Nif(files[key].read(key)), anim, ov)
                m = made[e] = cache[ck]
                save(a.out, '', e, m)
                m.save(os.path.join(a.preview, e + '.png'))
            if len(log) % 25 == 0: print(len(log), e, flush=True)
            log.append((e, 'ok', model, anim))
        except Exception as ex:
            log.append((e, 'FAIL ' + repr(ex)[:120], model, anim))
    if not a.ttw and all(e in made for e in PLACEHOLDERS.values()):
        for t, e in PLACEHOLDERS.items():
            if a.detail: save_detail(a.out, 'Placeholder_', t, made[e])
            else: save(a.out, 'Placeholder_', t, made[e])
    with open(os.path.join(HERE, '_work', ('batch_log_ttw' if a.ttw else 'batch_log') + ('_detail' if a.detail else '') + '.txt'), 'w') as f:
        for row in log: f.write('\t'.join(map(str, row)) + '\n')
    print(sum(1 for r in log if r[1] == 'ok'), 'ok', sum(1 for r in log if r[1] != 'ok'), 'failed')
    for r in log:
        if r[1] != 'ok': print(r)
