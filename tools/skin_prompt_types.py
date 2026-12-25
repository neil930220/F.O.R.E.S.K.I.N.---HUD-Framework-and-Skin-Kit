# DONE, kept for the record: ran once on the worktree FORESKIN-wt/prompt-types (it writes the dev skin.ini without a backup).
import sys, re
D = sys.argv[1]
W = D + '/FORESKIN-wt/prompt-types'
EFT_DEV = D + '/game/mods/FORESKIN - EFT (dev)/config/FORESKIN/Skins/EFT/skin.ini'
EFT_REPO = W + '/eft/config/FORESKIN/Skins/EFT/skin.ini'
VAN_DEV = D + '/game/mods/FORESKIN (dev)/config/FORESKIN/Skins/Vanilla/skin.ini'
VAN_REPO = W + '/core/config/FORESKIN/Skins/Vanilla/skin.ini'
TYPES = ['Item','Book','Container','Corpse','Door','LoadDoor','Terminal','Person','Merchant','Creature','Water',
         'Furniture','Bed','Workbench','Reloading','Chemistry','Cooking','Activator','Radio','Casino','Other']

class Ini:
    def __init__(s, path):
        s.path = path
        raw = open(path, 'rb').read().decode('utf-8')
        s.crlf = '\r\n' in raw
        s.lines = raw.replace('\r\n', '\n').split('\n')
    def _sec(s, name):
        st = None
        for i, l in enumerate(s.lines):
            if l.startswith('['):
                if st is not None: return st, i
                if l.strip()[1:-1].lower() == name.lower(): st = i
        return (st, len(s.lines)) if st is not None else (None, None)
    def sections(s): return [l.strip()[1:-1] for l in s.lines if l.startswith('[')]
    def keys(s, name):
        a, b = s._sec(name); out = []
        if a is None: return out
        for l in s.lines[a+1:b]:
            if '=' in l and not l.lstrip().startswith(';'):
                k, v = l.split('=', 1); out.append((k.strip(), v.strip()))
        return out
    def get(s, name, key):
        for k, v in s.keys(name):
            if k.lower() == key.lower(): return v
        return None
    def set(s, name, key, val):
        a, b = s._sec(name)
        if a is None:
            while s.lines and s.lines[-1] == '': s.lines.pop()
            s.lines += ['', '[' + name + ']', key + '=' + val, '']
            return
        last = a
        for i in range(a+1, b):
            l = s.lines[i]
            if '=' in l and not l.lstrip().startswith(';'):
                last = i
                if l.split('=', 1)[0].strip().lower() == key.lower():
                    s.lines[i] = l.split('=', 1)[0] + '=' + val; return
        s.lines.insert(last + 1, key + '=' + val)
    def section_text(s, name):
        a, b = s._sec(name)
        if a is None: return None
        while b > a + 1 and (s.lines[b-1] == '' or s.lines[b-1].startswith(';')): b -= 1
        return s.lines[a:b]
    def save(s):
        t = '\n'.join(s.lines)
        if s.crlf: t = t.replace('\n', '\r\n')
        open(s.path, 'wb').write(t.encode('utf-8'))

def num(v):
    try: return float(v)
    except: return None
def fmt(x):
    x = round(x, 2)
    return ('%g' % x) if x != int(x) else str(int(x))

# ---- 1. EFT dev: fill the types not tuned yet from the closest tuned one
eft = Ini(EFT_DEV)
FILL = {'Furniture': 'Bed'}
for t in ['Workbench','Reloading','Chemistry','Cooking','Activator','Radio','Casino','Other']: FILL[t] = 'Person'
filled = []
for t, src in FILL.items():
    if eft._sec('Stock.Prompt.' + t)[0] is not None and eft.keys('Stock.Prompt.' + t): continue
    for k, v in eft.keys('Stock.Prompt.' + src): eft.set('Stock.Prompt.' + t, k, v)
    for w in [x for x in eft.sections() if x.startswith('Tgt')]:
        for ax in ('MoveX', 'MoveY'):
            v = eft.get(w, ax + '.' + src)
            if v is not None and eft.get(w, ax + '.' + t) is None: eft.set(w, ax + '.' + t, v)
    filled.append(t + '<-' + src)
eft.save()
print('EFT filled:', ', '.join(filled))

# ---- 2. EFT repo: take the prompt sections and the Tgt widgets from the dev copy (whole sections)
eft = Ini(EFT_DEV); rep = Ini(EFT_REPO)
names = [x for x in eft.sections() if x.lower().startswith('stock.prompt') or x.startswith('Tgt')]
for n in names:
    new = eft.section_text(n)
    a, b = rep._sec(n)
    if a is None:
        while rep.lines and rep.lines[-1] == '': rep.lines.pop()
        rep.lines += [''] + new + ['']
    else:
        e = b
        while e > a + 1 and (rep.lines[e-1] == '' or rep.lines[e-1].startswith(';')): e -= 1
        rep.lines[a:e] = new
rep.save()
print('EFT repo: synced', len(names), 'sections')

# ---- 3. Vanilla (dev and repo): EFT's per-type difference from EFT Default, scaled 960/1440, on Vanilla's Default
SC = 960.0 / 1440.0
POS = ['X','Y','KeyX','KeyY','NameX','NameY','InfoX','InfoY','InfoLeftX','InfoLeftY','InfoRightX','InfoRightY','SepX','SepY']
for path in (VAN_DEV, VAN_REPO):
    van = Ini(path); wrote = 0
    for t in TYPES:
        sec = 'Stock.Prompt.' + t
        for k in POS:
            e = num(eft.get(sec, k))
            if e is None: continue
            e0 = num(eft.get('Stock.Prompt', k)) or 0.0
            d = (e - e0) * SC
            if abs(d) < 0.01: continue
            v0 = num(van.get('Stock.Prompt', k)) or 0.0
            van.set(sec, k, fmt(v0 + d)); wrote += 1
        for w in [x for x in eft.sections() if x.startswith('Tgt')]:
            if van._sec(w)[0] is None: continue
            for ax in ('MoveX', 'MoveY'):
                e = num(eft.get(w, ax + '.' + t))
                if e is None or abs(e) < 0.01: continue
                van.set(w, ax + '.' + t, fmt(e * SC)); wrote += 1
    van.save()
    print('Vanilla', 'dev' if path == VAN_DEV else 'repo', ':', wrote, 'keys')
