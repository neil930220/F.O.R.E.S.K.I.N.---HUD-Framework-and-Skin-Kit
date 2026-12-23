# DONE, kept for the record: ran once, needs /tmp/skinfix.py which is gone - it cannot start any more.
import sys
import sys; sys.argv = [sys.argv[0], sys.argv[1]]; exec(open('/tmp/skinfix.py').read().split('# ---- 1.')[0])
D = sys.argv[1]
def drop_section(s, name):
    a, b = s._sec(name)
    if a is None: return
    while b > a + 1 and s.lines[b-1].startswith(';'): b -= 1   # keep comments that belong to the next section
    del s.lines[a:b]
def drop_key(s, name, key):
    a, b = s._sec(name)
    if a is None: return
    s.lines[a:b] = [l for l in s.lines[a:b] if l.split('=', 1)[0].strip().lower() != key.lower() or l.lstrip().startswith(';')]
# 1. EFT: every section that differs, dev -> repo
dev = Ini(EFT_DEV); rep = Ini(EFT_REPO); n = 0
for name in dev.sections():
    if dev.keys(name) == rep.keys(name): continue
    new = dev.section_text(name); a, b = rep._sec(name)
    if a is None:
        while rep.lines and rep.lines[-1] == '': rep.lines.pop()
        rep.lines += [''] + new + ['']
    else:
        e = b
        while e > a + 1 and (rep.lines[e-1] == '' or rep.lines[e-1].startswith(';')): e -= 1
        rep.lines[a:e] = new
    n += 1
rep.save(); print('EFT repo: %d sections synced from dev' % n)
rep = Ini(EFT_REPO)
left = [x for x in dev.sections() if dev.keys(x) != rep.keys(x)]
print('EFT still different:', left)
# 2. Vanilla: drop the old per-type keys, convert again from the EFT dev skin
eft = Ini(EFT_DEV)
SC = 960.0 / 1440.0
POS = ['X','Y','KeyX','KeyY','NameX','NameY','InfoX','InfoY','InfoLeftX','InfoLeftY','InfoRightX','InfoRightY','SepX','SepY']
for path in (VAN_DEV, VAN_REPO):
    van = Ini(path)
    for t in TYPES: drop_section(van, 'Stock.Prompt.' + t)
    for w in [x for x in van.sections() if x.startswith('Tgt')]:
        for t in TYPES:
            drop_key(van, w, 'MoveX.' + t); drop_key(van, w, 'MoveY.' + t)
    wrote = 0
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
a = Ini(VAN_DEV); b = Ini(VAN_REPO)
print('Vanilla dev vs repo, prompt / Tgt sections different:', [x for x in a.sections() if (x.startswith('Stock.Prompt') or x.startswith('Tgt')) and a.keys(x) != b.keys(x)])
