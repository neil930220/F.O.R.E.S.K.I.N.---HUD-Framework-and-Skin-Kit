"""Add the posture figure to the MO2 dev mods WITHOUT replacing what another branch deployed there.
Idempotent: run again after another chat's deploy.sh. Never while the game runs (skin.ini).
  python3 tools/posture_figure/patch_dev.py            (from the repo root)
Shared files are replaced only when the dev copy is still main's version (BASE below) or already this branch's;
otherwise they are left alone and named, to be merged by hand."""
import os, shutil, hashlib, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = os.environ.get('FORESKIN_DEV_MODS') or os.path.join(os.path.dirname(os.path.dirname(R)), 'game', 'mods')
if not os.path.isdir(GAME):
    GAME = os.path.join(os.path.dirname(R), 'game', 'mods')
CORE = os.path.join(GAME, 'FORESKIN (dev)')
EFT = os.path.join(GAME, 'FORESKIN - EFT (dev)')
ATTIC = os.path.join(os.path.dirname(GAME), '..', 'HSF_dev_attic')
BAK = os.path.join(ATTIC, 'incoming', 'bak_posture_' + time.strftime('%Y%m%d-%H%M%S'))
U = 'NVSE/user_defined_functions/FORESKIN/'
# main bd4e6cf
BASE = {U + 'DataStart.gek': 'fef3af1276e17453', U + 'Color.gek': '768e373be74dcf99', U + 'Icon.gek': '27c5a9d450ced45e',
        U + 'Layout.gek': '6b3352eb8544fc51', 'menus/prefabs/FORESKIN/Channels.xml': 'ad175012f480282a'}
NEW = [U + 'DxPosture.gek', U + 'ColorBy.gek']
# earlier versions of this branch (replaced too)
OLD = {U + 'Icon.gek': ['2d3792c340c5ece3']}

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
def bak(p):
    os.makedirs(BAK, exist_ok=True); shutil.copy2(p, os.path.join(BAK, os.path.basename(p)))

left = []
for f, base in BASE.items():
    src, dst = os.path.join(R, 'core', f), os.path.join(CORE, f)
    have, mine = sha(dst), sha(src)
    if have == mine:
        print('same  ', f, mine)
    elif have == base or have in OLD.get(f, []):
        bak(dst); shutil.copyfile(src, dst); print('copied', f, mine, '(was', have + ')')
    else:
        left.append(f); print('LEFT  ', f, 'dev', have, '- not main, not this branch: merge by hand')
for f in NEW:
    dst = os.path.join(CORE, f)
    if os.path.exists(dst): bak(dst)
    shutil.copyfile(os.path.join(R, 'core', f), dst); print('copied', f, sha(dst))

src = os.path.join(R, 'eft/textures/FORESKIN/Skins/EFT/posture')
dst = os.path.join(EFT, 'textures/FORESKIN/Skins/EFT/posture')
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))
print('textures', len(os.listdir(src)), 'pictures ->', dst)

# skin.ini: the [Posture*] sections from the repo, added once (the player's in-game edits stay)
k = os.path.join(EFT, 'config/FORESKIN/Skins/EFT/skin.ini')
s = open(k, newline='').read()
n = '\r\n' if '\r\n' in s else '\n'
if '[Posture]' in s:
    print('skin.ini already has [Posture] - left as it is', sha(k))
else:
    r = open(os.path.join(R, 'eft/config/FORESKIN/Skins/EFT/skin.ini'), newline='').read().replace('\r\n', '\n')
    a = r.index('; Posture figure (EFT)'); b = r.index('; Weapon condition: a thin bar')
    block = r[a:b].rstrip('\n') + '\n\n'
    t = s.replace('\r\n', '\n')
    mark = '; Weapon condition: a thin bar'
    t = t.replace(mark, block + mark, 1) if mark in t else t.rstrip('\n') + '\n\n' + block
    bak(k); open(k, 'w', newline='').write(t.replace('\n', n)); print('skin.ini +[Posture] x5', sha(k))
print('backups:', BAK if os.path.isdir(BAK) else 'none')
if left:
    print('NOT DONE:', ', '.join(left))
