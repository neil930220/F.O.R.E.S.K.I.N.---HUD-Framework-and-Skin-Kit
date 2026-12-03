"""Put addon support + the S.H.A.F.T. addon into the MO2 dev mods WITHOUT replacing what another branch deployed.
Idempotent: run it again after another chat's deploy.
  python3 tools/shaft/patch_dev.py [--force] [--with-config] [--addons-only]      (from the repo root)
  --addons-only: only the addon dev mods (FORESKIN (dev) and the EFT skin are not looked at - use it while another
  chat's version of a core file is in the dev mod).
- FORESKIN (dev): the changed scripts and the editor DLL are replaced only when the dev copy is still main's
  version (or one named in OLD) or already this branch's; otherwise they are left alone and named, to be merged by
  hand. New files are copied (scripts, Overlay.xml, the None skin).
- FORESKIN - SHAFT (dev), FORESKIN - SHAFT Operator (dev): made if missing (enable them in MO2), pictures copied;
  addon.ini only when it is not there yet (the player's own edits stay) or with --with-config.
- FORESKIN - EFT (dev): the skin keeps its own figure ([Posture*]); skin.ini gets [Skin] Includes=SHAFT so the
  addon is not loaded on top of it - only while the game is NOT running (the editor writes skin.ini): skipped when
  a game log changed in the last 3 minutes, unless --force."""
import os, sys, shutil, hashlib, time, subprocess
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = R
while not os.path.isdir(os.path.join(BASE, 'game', 'mods')) and BASE != '/':
    BASE = os.path.dirname(BASE)
GAME = os.path.join(BASE, 'game')
CORE = os.path.join(GAME, 'mods', 'FORESKIN (dev)')
EFT = os.path.join(GAME, 'mods', 'FORESKIN - EFT (dev)')
# the addons: repo folder -> dev mod
ADDONS = [('shaft', os.path.join(GAME, 'mods', 'FORESKIN - SHAFT (dev)'), 'SHAFT'),
          ('shaft_operator', os.path.join(GAME, 'mods', 'FORESKIN - SHAFT Operator (dev)'), 'SHAFT Operator'),
          ('shaft_vaultboy', os.path.join(GAME, 'mods', 'FORESKIN - SHAFT Vault Boy (dev)'), 'SHAFT Vault Boy')]
ATTIC = os.path.join(BASE, 'HSF_dev_attic')
STAMP = time.strftime('%Y%m%d-%H%M%S')
BAK = os.path.join(ATTIC, 'incoming', 'bak_shaft_' + STAMP)
FORCE = '--force' in sys.argv
CFG = '--with-config' in sys.argv
ONLY = '--addons-only' in sys.argv
U = 'NVSE/user_defined_functions/FORESKIN/'
CHANGED = [U + 'Loader.gek', U + 'Tex.gek', U + 'Color.gek', U + 'ColorBy.gek', U + 'Boot.gek', 'NVSE/plugins/FORESKIN.dll']
NEW = [U + 'Pal.gek', U + 'Addons.gek', U + 'Addon.gek', U + 'AddonList.gek', U + 'AddonListAlt.gek',
       U + 'OverlayTick.gek', 'menus/prefabs/FORESKIN/Overlay.xml', 'uio/public/FORESKIN.txt',
       'config/FORESKIN/Skins/None/skin.ini']
# versions that may be replaced besides main's: earlier ones of this branch, and for the DLL the build of
# chat/ashcrow-fixes (cursor fix only - the same lines are in this branch's editor source)
OLD = {U + 'Loader.gek': ['b640f2185061784b'], U + 'Boot.gek': ['2ffb3647682a828d', '95f93375848b0a9f'], 'NVSE/plugins/FORESKIN.dll': ['7297392dab35b991']}
done = []

def sha(b): return hashlib.sha256(b).hexdigest()[:16]
def fsha(p): return sha(open(p, 'rb').read())
def bak(p):
    os.makedirs(BAK, exist_ok=True); shutil.copy2(p, os.path.join(BAK, os.path.basename(p)))
def main_blob(path):
    # main's version: from git, or (outside the sandbox git does not know this worktree - its .git file holds the
    # sandbox path) from the main checkout FORESKIN-source
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    r = subprocess.run(['git', 'show', 'main:' + path], cwd=R, env=env, capture_output=True)
    if r.returncode == 0:
        return r.stdout
    return open(os.path.join(BASE, 'FORESKIN-source', path), 'rb').read()

left = []
for f in ([] if ONLY else CHANGED):
    src, dst = os.path.join(R, 'core', f), os.path.join(CORE, f)
    have, mine, base = fsha(dst), fsha(src), sha(main_blob('core/' + f))
    if have == mine:
        print('same  ', f, mine)
    elif have == base or have in OLD.get(f, []):
        # (written beside it and renamed over it: the game may have the old file open)
        bak(dst); shutil.copyfile(src, dst + '.new'); os.replace(dst + '.new', dst)
        done.append(os.path.basename(f)); print('copied', f, mine, '(was', have + ')')
    else:
        left.append(f); print('LEFT  ', f, 'dev', have, 'main', base, '- another branch changed it: merge by hand')
for f in ([] if ONLY else NEW):
    src, dst = os.path.join(R, 'core', f), os.path.join(CORE, f)
    if os.path.exists(dst) and fsha(dst) == fsha(src):
        print('same  ', f); continue
    if os.path.exists(dst): bak(dst)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst); done.append(os.path.basename(f)); print('copied', f, fsha(dst))

# each addon as its own dev mod
for repo, SHAFT, label in ADDONS:
    n = 0
    for d, _, files in os.walk(os.path.join(R, repo)):
        for f in files:
            src = os.path.join(d, f); rel = os.path.relpath(src, os.path.join(R, repo)); dst = os.path.join(SHAFT, rel)
            if rel.replace('\\', '/').startswith('config/') and os.path.exists(dst) and not CFG:
                if fsha(dst) != fsha(src): print('kept  ', rel, '(the dev copy differs - --with-config replaces it)')
                continue
            if os.path.exists(dst) and fsha(dst) == fsha(src): continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst): bak(dst)
            shutil.copyfile(src, dst); n += 1
    print(label, 'dev mod:', n, 'files copied ->', SHAFT)
    if n: done.append('%s dev mod %d files' % (label, n))

# the EFT skin keeps its own figure and says so: [Skin] Includes=SHAFT (never written while the game runs)
k = os.path.join(EFT, 'config/FORESKIN/Skins/EFT/skin.ini')
s = open(k, newline='').read()
if ONLY:
    print('skin.ini: not looked at (--addons-only)')
elif 'Includes=' in s:
    print('skin.ini: has Includes= already')
elif '[Posture]' not in s:
    print('skin.ini: no [Posture] in the dev skin - Includes not added (the addon draws the figure)')
else:
    logs = [os.path.join(GAME, 'overwrite/config/FORESKIN/FORESKIN.log'), os.path.join(GAME, '[NoDelete] Stock New Vegas/nvse.log')]
    age = min([time.time() - os.path.getmtime(p) for p in logs if os.path.exists(p)] or [9999])
    if age < 180 and not FORCE:
        print('SKIPPED skin.ini: a game log changed %d s ago - the game seems to run. Close it and run this again.' % age)
        print('        (without [Skin] Includes=SHAFT the skin\'s figure and the addon\'s show on top of each other)')
    else:
        nl = '\r\n' if '\r\n' in s else '\n'
        i = s.index('BaseHeight='); j = s.index(nl, i) + len(nl)
        bak(k); open(k, 'w', newline='').write(s[:j] + 'Includes=SHAFT' + nl + s[j:])
        done.append('dev EFT skin.ini +[Skin] Includes=SHAFT'); print('skin.ini: [Skin] Includes=SHAFT added', fsha(k))

if done:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    c = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=R, env=env, capture_output=True).stdout.decode().strip()
    with open(os.path.join(ATTIC, 'DEPLOYED.txt'), 'a') as f:
        f.write('%s  chat/shaft @ %s - ONLY %s (tools/shaft/patch_dev.py); backup HSF_dev_attic/incoming/bak_shaft_%s\n' % (STAMP, c, ', '.join(done), STAMP))
print('backups:', BAK if os.path.isdir(BAK) else 'none')
if left: print('NOT DONE:', ', '.join(left))
