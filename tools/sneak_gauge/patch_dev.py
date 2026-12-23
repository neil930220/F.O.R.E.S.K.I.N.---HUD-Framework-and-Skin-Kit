"""Add the sneak gauge to the MO2 dev mods WITHOUT replacing what another branch deployed there.
Idempotent: run again after another chat's deploy.sh. Never while the game runs (skin.ini).
  python3 tools/sneak_gauge/patch_dev.py            (from the repo root)"""
import os, re, shutil, hashlib, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = os.environ.get('SNEAK_DEV_MODS') or os.path.join(os.path.dirname(R), 'game', 'mods')
CORE = os.path.join(GAME, 'FORESKIN (dev)')
EFT = os.path.join(GAME, 'FORESKIN - EFT (dev)')
BAK = os.path.join(os.path.dirname(R), 'HSF_dev_attic', 'incoming', 'bak_sneak_' + time.strftime('%Y%m%d-%H%M%S'))
# the editor writes skin.ini while the game runs: stop when a game log changed in the last 3 minutes (--force: go on)
import sys
_G = os.path.dirname(GAME)
_age = min([time.time() - os.path.getmtime(p) for p in (os.path.join(_G, 'overwrite/config/FORESKIN/FORESKIN.log'), os.path.join(_G, '[NoDelete] Stock New Vegas/nvse.log')) if os.path.exists(p)] or [9999])
if _age < 180 and '--force' not in sys.argv:
    sys.exit('STOPPED: a game log changed %d s ago - the game seems to run. Close it and run this again (or --force).' % _age)

def rd(p): return open(p, newline='').read()
def wr(p, s): open(p, 'w', newline='').write(s)
def nl(s): return '\r\n' if '\r\n' in s else '\n'
def bak(p):
    os.makedirs(BAK, exist_ok=True); shutil.copy2(p, os.path.join(BAK, os.path.basename(p)))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]

# 1. sneak data part: DxSneak.gek (+ Alt) into the dev mod, "DxSneak" into DataStart's list,
#    and the first version's SneakLevel block taken out of Data.gek again
U = 'NVSE/user_defined_functions/FORESKIN/'
for f in ['DxSneak.gek', 'DxSneakAlt.gek']:
    shutil.copyfile(os.path.join(R, 'core', U, f), os.path.join(CORE, U, f)); print(f, sha(os.path.join(CORE, U, f)))
d = os.path.join(CORE, U, 'DataStart.gek')
s = rd(d)
if '"DxSneak"' not in s:
    assert '"DxTarget", ' in s
    bak(d); wr(d, s.replace('"DxTarget", ', '"DxTarget", "DxSneak", ', 1))
print('DataStart.gek', sha(d))
d = os.path.join(CORE, U, 'Data.gek')
s = rd(d)
if '_HSF+SneakLevel' in s:
    n = nl(s); bak(d)
    for v in ['\tFloat fHSFLvl', '\tString_Var sHSFSnk', '\tString_Var sHSFGs']:
        s = s.replace(v + n, '', 1)
    i = s.index(n + '\t; SneakLevel:'); j = s.index('\tSetUIFloat "HUDMainMenu/_HSF+SneakLevel" fHSFLvl' + n)
    s = s[:i + len(n)] + s[j + len('\tSetUIFloat "HUDMainMenu/_HSF+SneakLevel" fHSFLvl' + n):]
    s = s.replace('fHSFRatio' + n + n + n, 'fHSFRatio' + n + n, 1)
    wr(d, s)
print('Data.gek', sha(d))

# 2. Channels.xml
c = os.path.join(CORE, 'menus/prefabs/FORESKIN/Channels.xml')
s = rd(c); n = nl(s); add = ''
for k in ['SneakLevel', 'SneakMeter', 'SneakValue', 'SysSnkOn', 'SysSnkT', 'SysSnkF', 'SysSnkLog', 'SysSnkPrev']:
    if '<_HSF+%s>' % k not in s:
        add += '<_HSF+%s> 0 </_HSF+%s>' % (k, k) + n
if add:
    a = '<_HSF+SneakAlert> 0 </_HSF+SneakAlert>' + n
    assert a in s
    bak(c); wr(c, s.replace(a, a + add, 1))
print('Channels.xml', sha(c))

# 3. textures
src = os.path.join(R, 'eft/textures/FORESKIN/Skins/EFT/sneak')
dst = os.path.join(EFT, 'textures/FORESKIN/Skins/EFT/sneak')
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    shutil.copyfile(os.path.join(src, f), os.path.join(dst, f)); print(f, sha(os.path.join(dst, f)))

# 4. skin.ini: [Sneak] off, the five gauge sections from the repo (replaced if already there)
k = os.path.join(EFT, 'config/FORESKIN/Skins/EFT/skin.ini')
s = rd(k); n = nl(s)
r = rd(os.path.join(R, 'eft/config/FORESKIN/Skins/EFT/skin.ini')).replace('\r\n', '\n')
g0 = r.index('; Sneak gauge (EFT posture scale)'); g1 = r.index('; Weapon condition: a thin bar')
gauge = r[g0:g1].rstrip('\n') + '\n'
bak(k)
t = s.replace('\r\n', '\n')
if '[SneakGauge]' in t:
    # already there: keep the player's in-game edits, only bring the repo's SneakArrow Y formula and comments
    ry = re.search(r'^\[SneakArrow\]\n(?:[^\[;\n][^\n]*\n)*?Y=([^\n]*)\n', r, re.M).group(1)
    m = re.search(r'^\[SneakArrow\]\n(?:[^\[;\n][^\n]*\n)*?Y=([^\n]*)\n', t, re.M)
    t = t[:m.start(1)] + ry + t[m.end(1):]
    for old, new in [('(SneakLevel 0 to 3).', '(SneakMeter 0 to 3).'),
                     ('slots are 15 px apart\n', 'slots are 15 px apart. SneakMeter slides\n; it between them: the closer the watchers are to the next level, the higher it sits.\n')]:
        if new not in t: t = t.replace(old, new, 1)
else:
    m = re.search(r'^\[Sneak\]\n((?:[^\[;\n][^\n]*\n|\n)*)', t, re.M)
    sec = m.group(1).rstrip('\n') + '\n'
    sec = re.sub(r'^Enabled=.*$', 'Enabled=0', sec, flags=re.M) if re.search(r'^Enabled=', sec, re.M) else sec + 'Enabled=0\n'
    t = t[:m.start(1)] + sec + '\n' + gauge + '\n' + t[m.end(1):]
wr(k, t.replace('\n', n))
print('skin.ini', sha(k), 'backups', BAK)
