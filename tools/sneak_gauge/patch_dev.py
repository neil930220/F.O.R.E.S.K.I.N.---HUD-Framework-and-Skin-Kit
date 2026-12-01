"""Add the sneak gauge to the MO2 dev mods WITHOUT replacing what another branch deployed there.
Idempotent: run again after another chat's deploy.sh. Never while the game runs (skin.ini).
  python3 tools/sneak_gauge/patch_dev.py            (from the repo root)"""
import os, re, shutil, hashlib, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = os.environ.get('SNEAK_DEV_MODS') or os.path.join(os.path.dirname(R), 'game', 'mods')
CORE = os.path.join(GAME, 'FORESKIN (dev)')
EFT = os.path.join(GAME, 'FORESKIN - EFT (dev)')
BAK = os.path.join(os.path.dirname(R), 'HSF_dev_attic', 'incoming', 'bak_sneak_' + time.strftime('%Y%m%d-%H%M%S'))

def rd(p): return open(p, newline='').read()
def wr(p, s): open(p, 'w', newline='').write(s)
def nl(s): return '\r\n' if '\r\n' in s else '\n'
def bak(p):
    os.makedirs(BAK, exist_ok=True); shutil.copy2(p, os.path.join(BAK, os.path.basename(p)))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]

# 1. Data.gek: take the repo's SneakLevel block into the dev copy
d = os.path.join(CORE, 'NVSE/user_defined_functions/FORESKIN/Data.gek')
s = rd(d)
if '_HSF+SneakLevel' not in s:
    r = rd(os.path.join(R, 'core/NVSE/user_defined_functions/FORESKIN/Data.gek'))
    blk = r[r.index('\t; SneakLevel:'):r.index('\tSetUIFloat "HUDMainMenu/_HSF+SneakLevel" fHSFLvl')]
    blk += '\tSetUIFloat "HUDMainMenu/_HSF+SneakLevel" fHSFLvl' + nl(r)
    a = '\tSetUIFloat "HUDMainMenu/_HSF+SneakAlert" fHSFRatio' + nl(s)
    assert a in s and '\tFloat fHSFPv' in s
    bak(d)
    s = s.replace('\tFloat fHSFPv', '\tFloat fHSFPv' + nl(s) + '\tFloat fHSFLvl' + nl(s) + '\tString_Var sHSFSnk' + nl(s) + '\tString_Var sHSFGs', 1)
    blk = blk.replace('\r\n', '\n').replace('\n', nl(s))
    s = s.replace(a, a + nl(s) + blk, 1)
    wr(d, s)
print('Data.gek', sha(d))

# 2. Channels.xml
c = os.path.join(CORE, 'menus/prefabs/FORESKIN/Channels.xml')
s = rd(c)
if '_HSF+SneakLevel' not in s:
    a = '<_HSF+SneakAlert> 0 </_HSF+SneakAlert>' + nl(s)
    assert a in s
    bak(c); wr(c, s.replace(a, a + '<_HSF+SneakLevel> 0 </_HSF+SneakLevel>' + nl(s), 1))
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
names = ['SneakGauge', 'SneakScale', 'SneakArrow', 'SneakSpeaker', 'SneakWaves']
t = s.replace('\r\n', '\n')
# drop an earlier copy of the gauge block
if '; Sneak gauge (EFT posture scale)' in t:
    a0 = t.index('; Sneak gauge (EFT posture scale)')
    m = re.search(r'^\[SneakWaves\]\n(?:[^\[;\n][^\n]*\n|\n)*', t[a0:], re.M)
    t = t[:a0] + t[a0 + m.end():]
m = re.search(r'^\[Sneak\]\n((?:[^\[;\n][^\n]*\n|\n)*)', t, re.M)
sec = m.group(1).rstrip('\n') + '\n'
sec = re.sub(r'^Enabled=.*$', 'Enabled=0', sec, flags=re.M) if re.search(r'^Enabled=', sec, re.M) else sec + 'Enabled=0\n'
t = t[:m.start(1)] + sec + '\n' + gauge + '\n' + t[m.end(1):]
wr(k, t.replace('\n', n))
print('skin.ini', sha(k), 'backups', BAK)
