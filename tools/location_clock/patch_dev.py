"""chat/location-clock into the MO2 dev mods, as small patches on whatever versions are there (other branches' files
stay as they are). Idempotent.   python3 tools/location_clock/patch_dev.py [--skin]   (from the repo root)
FORESKIN (dev): DxClock.gek (new), DataStart.gek (+ "DxClock" in the part list), Text.gek (+ the clock / place text
channels), Channels.xml (+ the clock / place channels).
FORESKIN - EFT (dev): textures clock\\*.dds, loc\\*.dds. With --skin also the dev EFT skin.ini: the location / clock block
before the stock section and [Stock.Location] Hide=1 - ONLY with the game closed (the editor saves its own copy over
skin.ini). Backups: HSF_dev_attic/incoming/bak_clock_<time>/, a line in HSF_dev_attic/DEPLOYED.txt."""
import os, sys, shutil, hashlib, time, glob, subprocess
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = R
while not os.path.isdir(os.path.join(BASE, 'game', 'mods')) and BASE != '/':
    BASE = os.path.dirname(BASE)
CORE = os.path.join(BASE, 'game', 'mods', 'FORESKIN (dev)')
EFT = os.path.join(BASE, 'game', 'mods', 'FORESKIN - EFT (dev)')
ATTIC = os.path.join(BASE, 'HSF_dev_attic')
STAMP = time.strftime('%Y%m%d-%H%M%S')
BAK = os.path.join(ATTIC, 'incoming', 'bak_clock_' + STAMP)
U = 'NVSE/user_defined_functions/FORESKIN/'
SKIN = '--skin' in sys.argv
done = []

def rd(p): return open(p, newline='').read()
def h(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
def backup(p, root):
    if os.path.exists(p):
        b = os.path.join(BAK, os.path.relpath(p, root if root else BASE))
        os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(p, b)
def wr(p, s, root):
    backup(p, root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p + '.new', 'w', newline='').write(s); os.replace(p + '.new', p)
    done.append(os.path.relpath(p, root)); print('patched', os.path.relpath(p, root), h(p))
def cp(src, dst, root):
    if os.path.exists(dst) and open(src, 'rb').read() == open(dst, 'rb').read():
        return False
    backup(dst, root)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst + '.new'); os.replace(dst + '.new', dst)
    return True

# 1. DxClock.gek
src = os.path.join(R, 'core', U, 'DxClock.gek'); dst = os.path.join(CORE, U, 'DxClock.gek')
if cp(src, dst, CORE): done.append('DxClock.gek'); print('copied  DxClock.gek', h(dst))
else: print('ok      DxClock.gek')

# 2. DataStart: the part list
p = os.path.join(CORE, U, 'DataStart.gek'); s = rd(p)
nl = '\r\n' if '\r\n' in s else '\n'
lines = s.split(nl)
k = [i for i, l in enumerate(lines) if 'Let aHSFParts := Ar_List' in l]
assert k, 'DataStart: no part list'
if '"DxClock"' in lines[k[0]]: print('ok      DataStart.gek')
else:
    lines[k[0]] = lines[k[0]].rstrip() + ', "DxClock"'
    wr(p, nl.join(lines), CORE)

# 3. Text.gek: the text channels the framework writes
p = os.path.join(CORE, U, 'Text.gek'); s = rd(p)
key = 'Let sHSFText := "|TgtName|'
i = s.find(key)
assert i >= 0, 'Text.gek: no text channel list'
j = s.index('"', i + len(key))
if 'ClkDate' in s[i:j]: print('ok      Text.gek')
else: wr(p, s[:j] + 'ClkDate|ClkAmPm|LocName|LocArea|LocNameUp|LocAreaUp|' + s[j:], CORE)

# 4. Channels.xml: the clock / place block from this branch
p = os.path.join(CORE, 'menus/prefabs/FORESKIN/Channels.xml'); s = rd(p)
if '_HSF+ClkHour>' in s: print('ok      Channels.xml')
else:
    src = rd(os.path.join(R, 'core/menus/prefabs/FORESKIN/Channels.xml')).replace('\r\n', '\n')
    a = src.index('<!-- the game clock and the place')
    b = src.index('<_HSF+SysLocShown>-</_HSF+SysLocShown>\n') + len('<_HSF+SysLocShown>-</_HSF+SysLocShown>\n')
    blk = src[a:b]
    nl = '\r\n' if '\r\n' in s else '\n'
    blk = blk.replace('\n', nl)
    anchor = '<_HSF+SysPosT> 0 </_HSF+SysPosT>' + nl
    if anchor in s: s = s.replace(anchor, anchor + blk, 1)
    else: s = s.rstrip() + nl + blk
    wr(p, s, CORE)

# 5. EFT textures
n = 0
for f in sorted(glob.glob(os.path.join(R, 'eft/textures/FORESKIN/Skins/EFT/clock/*.dds')) +
                glob.glob(os.path.join(R, 'eft/textures/FORESKIN/Skins/EFT/loc/*.dds'))):
    rel = os.path.relpath(f, os.path.join(R, 'eft'))
    if cp(f, os.path.join(EFT, rel), EFT): n += 1
print('copied  %d EFT textures (clock / loc)' % n)
if n: done.append('%d EFT textures' % n)

# 6. the dev EFT skin.ini (game closed only)
if SKIN:
    p = os.path.join(EFT, 'config/FORESKIN/Skins/EFT/skin.ini'); s = rd(p)
    nl = '\r\n' if '\r\n' in s else '\n'
    src = rd(os.path.join(R, 'eft/config/FORESKIN/Skins/EFT/skin.ini')).replace('\r\n', '\n')
    t = s
    if '[LocPanel]' not in t:
        a = src.index('; ---- Location and clock, top right')
        b = src.index("; ---- The game's own HUD parts")
        blk = src[a:b].replace('\n', nl)
        anchor = "; ---- The game's own HUD parts"
        if anchor in t: t = t.replace(anchor, blk + anchor, 1)
        else:
            i = t.find('[Stock.')
            t = (t[:i] + blk + t[i:]) if i >= 0 else (t.rstrip() + nl + nl + blk)
    # [Stock.Location] Hide=1 (only when the section has no Hide= yet)
    # (the section header on its own line - the block's comment names [Stock.Location] too)
    i = t.find(nl + '[Stock.Location]' + nl)
    if i >= 0:
        i += len(nl)
        e = t.find(nl + '[', i + 1)
        sec = t[i:e if e >= 0 else len(t)]
        if 'Hide=1' not in sec:
            new = sec.replace(nl + 'Hide=0', '') if (nl + 'Hide=0') in sec else sec
            new = '[Stock.Location]' + nl + 'Hide=1' + new[len('[Stock.Location]'):]
            t = t[:i] + new + t[i + len(sec):]
    if t != s: wr(p, t, EFT)
    else: print('ok      dev EFT skin.ini')
else:
    print('skipped the dev EFT skin.ini (run with --skin while the game is closed)')

if done:
    try:
        head = subprocess.run(['git', '-C', R, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
    except Exception:
        head = ''
    with open(os.path.join(ATTIC, 'DEPLOYED.txt'), 'a', newline='') as f:
        f.write('%s  chat/location-clock @ %s - ONLY patches (tools/location_clock/patch_dev.py): %s; backup %s\n'
                % (STAMP, head, ', '.join(done), os.path.relpath(BAK, BASE)))
    print('backup', os.path.relpath(BAK, BASE))
