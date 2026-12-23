"""Put the EFT-style needs into the MO2 dev mods WITHOUT replacing what another branch deployed there.
Idempotent; keeps the player's in-game edits of an already deployed HcNeeds group. Never while the game runs.
  python3 tools/eft_needs/patch_dev.py   (from the repo root; SNEAK_DEV_MODS=<mods folder> to try it on a copy)"""
import os, re, shutil, hashlib, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GAME = os.environ.get('SNEAK_DEV_MODS') or os.path.join(os.path.dirname(R), 'game', 'mods')
CORE = os.path.join(GAME, 'FORESKIN (dev)'); EFT = os.path.join(GAME, 'FORESKIN - EFT (dev)')
BAK = os.path.join(os.path.dirname(R), 'HSF_dev_attic', 'incoming', 'bak_needs_' + time.strftime('%Y%m%d-%H%M%S'))
# the editor writes skin.ini while the game runs: stop when a game log changed in the last 3 minutes (--force: go on)
import sys
_G = os.path.dirname(GAME)
_age = min([time.time() - os.path.getmtime(p) for p in (os.path.join(_G, 'overwrite/config/FORESKIN/FORESKIN.log'), os.path.join(_G, '[NoDelete] Stock New Vegas/nvse.log')) if os.path.exists(p)] or [9999])
if _age < 180 and '--force' not in sys.argv:
    sys.exit('STOPPED: a game log changed %d s ago - the game seems to run. Close it and run this again (or --force).' % _age)
def rd(p): return open(p, newline='').read()
def wr(p, s): open(p, 'w', newline='').write(s)
def nl(s): return '\r\n' if '\r\n' in s else '\n'
def bak(p): os.makedirs(BAK, exist_ok=True); shutil.copy2(p, os.path.join(BAK, os.path.basename(p)))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
U = 'NVSE/user_defined_functions/FORESKIN/'

# 1. DxNeeds (+Alt): the dev copy must still be the one this branch started from, else stop
for f in ['DxNeeds.gek', 'DxNeedsAlt.gek']:
    d = os.path.join(CORE, U, f); s = rd(d)
    if 'HcWaterLeft' in s and 'SysHcWm' not in s:
        bak(d); shutil.copyfile(os.path.join(R, 'core', U, f), d)
    elif 'HcWaterLeft' not in s:
        r = rd(os.path.join(R, 'core', U, f))
        base = r[:r.index('\t; ---- EFT style:')]
        base = base.replace('\tFloat fHSFL\n\tFloat fHSFT\n\tFloat fHSFT0\n\tFloat fHSFDt\n\tFloat fHSFD\n', '')
        assert s.replace('\r\n', '\n').rstrip()[:-3].rstrip() == base.replace('\r\n', '\n').rstrip(), f + ' in the dev mod differs from this branch - merge by hand'
        bak(d); shutil.copyfile(os.path.join(R, 'core', U, f), d)
    print(f, sha(d))

# 2. Channels
c = os.path.join(CORE, 'menus/prefabs/FORESKIN/Channels.xml'); s = rd(c); n = nl(s); add = ''
for k in ['HcWaterLeft', 'HcFoodLeft', 'HcSleepLeft', 'HcWaterRate', 'HcFoodRate', 'HcSleepRate', 'HcWaterRateAbs',
          'HcFoodRateAbs', 'HcSleepRateAbs', 'SysHcT', 'SysHcW0', 'SysHcF0', 'SysHcS0',
          'SysHcWr', 'SysHcFr', 'SysHcSr', 'SysHcWm', 'SysHcFm', 'SysHcSm', 'SysHcLog']:
    if '<_HSF+%s>' % k not in s: add += '<_HSF+%s> 0 </_HSF+%s>' % (k, k) + n
if add:
    a = '<_HSF+HcSleepRatio> 0 </_HSF+HcSleepRatio>' + n; assert a in s
    bak(c); wr(c, s.replace(a, a + add, 1))
print('Channels.xml', sha(c))

# 3. textures
src = os.path.join(R, 'eft/textures/FORESKIN/Skins/EFT/needs'); dst = os.path.join(EFT, 'textures/FORESKIN/Skins/EFT/needs')
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    shutil.copyfile(os.path.join(src, f), os.path.join(dst, f)); print(f, sha(os.path.join(dst, f)))

# 4. skin.ini
k = os.path.join(EFT, 'config/FORESKIN/Skins/EFT/skin.ini'); s = rd(k); n = nl(s); t = s.replace('\r\n', '\n')
r = rd(os.path.join(R, 'eft/config/FORESKIN/Skins/EFT/skin.ini')).replace('\r\n', '\n')
if '[HcNeeds]' not in t:
    blk = r[r.index('; Hardcore needs, EFT style'):]
    blk = blk[:blk.index('[HcSleepMax]')]; rest = r[r.index('[HcSleepMax]'):]
    blk += rest[:re.search(r'\n\n', rest).end()]
    def sec(name):
        return re.search(r'^\[%s\]\n(?:[^\[;\n][^\n]*\n)*\n?' % name, t, re.M)
    for name in ['HcFood', 'HcSleep']:
        m = sec(name); t = t[:m.start()] + t[m.end():]
    w = sec('HcWater'); x = re.search(r'^X=(.*)$', w.group(0), re.M).group(1); y = float(re.search(r'^Y=(.*)$', w.group(0), re.M).group(1))
    blk = blk.replace('X=44\nY=-124\n', 'X=%s\nY=%g\n' % (x, y - 6), 1)
    c0 = t.rfind('; Hardcore needs', 0, w.start()); start = c0 if c0 != -1 and w.start() - c0 < 400 else w.start()
    t = t[:start] + blk + t[w.end():]
    for name, old, new in [('ArmorCnd', 'X=266', 'X=390'), ('HelmetCnd', 'X=340', 'X=464')]:
        m = re.search(r'^\[%s\]\n(?:[^\[;\n][^\n]*\n)*' % name, t, re.M)
        if m and ('\n' + old + '\n') in m.group(0):
            t = t[:m.start()] + m.group(0).replace('\n' + old + '\n', '\n' + new + '\n', 1) + t[m.end():]
    bak(k); wr(k, t.replace('\n', n))
print('skin.ini', sha(k), 'backups', BAK if os.path.isdir(BAK) else '-')
