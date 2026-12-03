"""Put addon support + the S.H.A.F.T. addon into the MO2 dev mods WITHOUT replacing what another branch deployed.
Idempotent: run it again after another chat's deploy.
  python3 tools/shaft/patch_dev.py [--force] [--with-config]      (from the repo root)
- FORESKIN (dev): the changed scripts are replaced only when the dev copy is still main's version or already this
  branch's; otherwise they are left alone and named, to be merged by hand. New scripts are copied.
- FORESKIN - SHAFT (dev): made if missing (enable it in MO2), pictures copied; addon.ini only when it is not there
  yet (the player's own edits stay) or with --with-config.
- FORESKIN - EFT (dev): the old [Posture*] sections leave skin.ini and the old pictures go to
  HSF_dev_attic/_to_delete/ - only while the game is NOT running (the editor writes skin.ini): skipped when a game
  log changed in the last 3 minutes, unless --force."""
import os, sys, shutil, hashlib, time, subprocess
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = R
while not os.path.isdir(os.path.join(BASE, 'game', 'mods')) and BASE != '/':
    BASE = os.path.dirname(BASE)
GAME = os.path.join(BASE, 'game')
CORE = os.path.join(GAME, 'mods', 'FORESKIN (dev)')
EFT = os.path.join(GAME, 'mods', 'FORESKIN - EFT (dev)')
SHAFT = os.path.join(GAME, 'mods', 'FORESKIN - SHAFT (dev)')
ATTIC = os.path.join(BASE, 'HSF_dev_attic')
STAMP = time.strftime('%Y%m%d-%H%M%S')
BAK = os.path.join(ATTIC, 'incoming', 'bak_shaft_' + STAMP)
FORCE = '--force' in sys.argv
CFG = '--with-config' in sys.argv
U = 'NVSE/user_defined_functions/FORESKIN/'
CHANGED = [U + 'Loader.gek', U + 'Tex.gek', U + 'Color.gek', U + 'ColorBy.gek']
NEW = [U + 'Pal.gek', U + 'Addons.gek', U + 'Addon.gek', U + 'AddonList.gek', U + 'AddonListAlt.gek']
done = []

def sha(b): return hashlib.sha256(b).hexdigest()[:16]
def fsha(p): return sha(open(p, 'rb').read())
def bak(p):
    os.makedirs(BAK, exist_ok=True); shutil.copy2(p, os.path.join(BAK, os.path.basename(p)))
def main_blob(path):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    return subprocess.run(['git', 'show', 'main:' + path], cwd=R, env=env, capture_output=True, check=True).stdout

left = []
for f in CHANGED:
    src, dst = os.path.join(R, 'core', f), os.path.join(CORE, f)
    have, mine, base = fsha(dst), fsha(src), sha(main_blob('core/' + f))
    if have == mine:
        print('same  ', f, mine)
    elif have == base:
        bak(dst); shutil.copyfile(src, dst); done.append(os.path.basename(f)); print('copied', f, mine, '(was main', have + ')')
    else:
        left.append(f); print('LEFT  ', f, 'dev', have, 'main', base, '- another branch changed it: merge by hand')
for f in NEW:
    src, dst = os.path.join(R, 'core', f), os.path.join(CORE, f)
    if os.path.exists(dst) and fsha(dst) == fsha(src):
        print('same  ', f); continue
    if os.path.exists(dst): bak(dst)
    shutil.copyfile(src, dst); done.append(os.path.basename(f)); print('copied', f, fsha(dst))

# the addon as its own dev mod
n = 0
for d, _, files in os.walk(os.path.join(R, 'shaft')):
    for f in files:
        src = os.path.join(d, f); rel = os.path.relpath(src, os.path.join(R, 'shaft')); dst = os.path.join(SHAFT, rel)
        if rel.replace('\\', '/').startswith('config/') and os.path.exists(dst) and not CFG:
            if fsha(dst) != fsha(src): print('kept  ', rel, '(the dev copy differs - --with-config replaces it)')
            continue
        if os.path.exists(dst) and fsha(dst) == fsha(src): continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst): bak(dst)
        shutil.copyfile(src, dst); n += 1
print('SHAFT dev mod:', n, 'files copied ->', SHAFT)
if n: done.append('SHAFT dev mod %d files' % n)

# the old figure leaves the EFT dev skin (never while the game runs)
k = os.path.join(EFT, 'config/FORESKIN/Skins/EFT/skin.ini')
s = open(k, newline='').read()
if '[Posture]' in s:
    logs = [os.path.join(GAME, 'overwrite/config/FORESKIN/FORESKIN.log'), os.path.join(GAME, '[NoDelete] Stock New Vegas/nvse.log')]
    age = min([time.time() - os.path.getmtime(p) for p in logs if os.path.exists(p)] or [9999])
    if age < 180 and not FORCE:
        print('SKIPPED skin.ini: a game log changed %d s ago - the game seems to run. Close it and run this again.' % age)
        print('        (until then the EFT skin still draws its own figure: two figures on top of each other)')
    else:
        nl = '\r\n' if '\r\n' in s else '\n'
        t = s.replace('\r\n', '\n')
        a = t.find('; Posture figure (EFT)')
        if a < 0: a = t.index('[Posture]')
        b = a
        while True:   # to the first section after the Posture ones (and its comment lines)
            b = t.index('\n[', b) + 1
            if not t.startswith('[Posture', b): break
        while t.rfind('\n', 0, b - 1) >= 0 and t[t.rfind('\n', 0, b - 1) + 1:b].startswith(';'):
            b = t.rfind('\n', 0, b - 1) + 1
        cut = t[a:b]
        assert cut.count('\n[') + cut.startswith('[') == 5 and all(l.startswith('[Posture') for l in cut.split('\n') if l.startswith('[')), cut[:200]
        bak(k); open(k, 'w', newline='').write((t[:a] + t[b:]).replace('\n', nl))
        done.append('dev EFT skin.ini -[Posture] x5'); print('skin.ini: 5 [Posture*] sections removed', fsha(k))
        s = open(k, newline='').read()
else:
    print('skin.ini: no [Posture] sections (done before)')
old = os.path.join(EFT, 'textures/FORESKIN/Skins/EFT/posture')
if '[Posture]' not in s and os.path.isdir(old) and os.listdir(old):
    dst = os.path.join(ATTIC, '_to_delete', 'eft_dev_posture_' + STAMP)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    os.rename(old, dst); done.append('old EFT posture pictures -> _to_delete'); print('old pictures ->', dst)

if done:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')
    c = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=R, env=env, capture_output=True).stdout.decode().strip()
    with open(os.path.join(ATTIC, 'DEPLOYED.txt'), 'a') as f:
        f.write('%s  chat/shaft @ %s - ONLY %s (tools/shaft/patch_dev.py); backup HSF_dev_attic/incoming/bak_shaft_%s\n' % (STAMP, c, ', '.join(done), STAMP))
print('backups:', BAK if os.path.isdir(BAK) else 'none')
if left: print('NOT DONE:', ', '.join(left))
