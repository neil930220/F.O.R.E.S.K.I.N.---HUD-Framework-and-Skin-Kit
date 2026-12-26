"""The marks of the compass (Compass.gek, CompMark.gek, CompChk.gek): built, registered for MarkerTick.gek, and a line in the log when not.
    python test_marks.py [<repo> [<another repo> [<a folder with an addon that has a compass>]]]
With another repo (an older version of the scripts): every tile of every skin must be the same in both, but for a loop that lost its end."""
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gek
import sim
from shot import Stage

R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..'))
OLD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
ADDON = sys.argv[3] if len(sys.argv) > 3 else None
UDF = os.path.join('NVSE', 'user_defined_functions', 'FORESKIN')
SKIN = 'HUDMainMenu/HSF_Root/HSF_Skin/'
TMP = tempfile.mkdtemp()
lost = gek.lost
bad = []


def want(what, got, right):
    ok = got == right
    print('%-4s %-74s %s' % ('ok' if ok else 'BAD', what, str(got)[:80] if ok else '%r, not %r' % (got, right)))
    if not ok:
        bad.append(what)


def variant(name, base, sets):
    """a copy of a skin with other values in its compass"""
    src = os.path.join(R, base[0], 'config', 'FORESKIN', 'Skins', base[1], 'skin.ini')
    d = os.path.join(TMP, name, 'config', 'FORESKIN', 'Skins', name)
    if not os.path.isdir(d):
        os.makedirs(d)
        t = open(src, encoding='latin-1').read()
        i = t.rindex('\n[', 0, t.index('Widget=CompassStrip')) + 1
        j = t.find('\n[', i + 1)
        part = t[i:j if j > 0 else len(t)]
        for k, v in sets.items():
            part, n = re.subn(r'(?m)^%s=.*$' % k, '%s=%s' % (k, v), part)
            if not n:
                part = part.rstrip('\n') + '\n%s=%s\n' % (k, v)
        open(os.path.join(d, 'skin.ini'), 'w', encoding='latin-1').write(t[:i] + part + (t[j:] if j > 0 else ''))
    return os.path.join(TMP, name)


def files(changes):
    """a mod that lies over the core: {script: text, or a function of the text it has}"""
    d = tempfile.mkdtemp(dir=TMP)
    os.makedirs(os.path.join(d, UDF))
    for f, x in changes.items():
        if callable(x):
            t = open(os.path.join(R, 'core', UDF, f), encoding='latin-1').read()
            t, was = x(t), t
            if t == was:
                raise SystemExit('nothing planted in ' + f)
            x = t
        open(os.path.join(d, UDF, f), 'w', encoding='latin-1').write(x)
    return d


def build(mods, skin, over=None):
    """(an empty folder first: the first one's start scripts would run)"""
    return Stage([os.path.join(TMP, 'none'), *([over] if over else []), *mods], skin).s


def plain(v):
    """a trait as plain values, its formula included"""
    if isinstance(v, sim.Expr):
        return [plain(getattr(v, x)) for x in v.__slots__ if x != 'memo']
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    return v


def tiles(t, out=None, path=''):
    out = [] if out is None else out
    for k in t.kids:
        p = path + '/' + k.tag + ':' + k.name
        out.append((p, {a: plain(v) for a, v in k.traits.items()}))
        tiles(k, out, p)
    return out


def marks(s, w='Compass'):
    p = SKIN + 'HSF_' + w
    t = s.comp(p)
    n = len([k for k in t.kids if re.fullmatch(r'M\d+', k.name)])
    return n, s.getuifloat(p + '/_mn'), ('|' + w) in s.getuistring(SKIN + 'HSFReg/_mk')


said = lambda s, t: sum(t in x for x in s.log)
SKINS = [(['core'], 'Vanilla', 24), (['eft', 'core'], 'EFT', 24), (['crt', 'core'], 'CRT', 24), (['outlaw', 'core'], 'Outlaw', None)]
VARIANTS = [('Turned', ('eft', 'EFT'), dict(Rotate='20'), 24), ('Far', ('core', 'Vanilla'), dict(DistanceSize='12', DistanceX='3', MarkerPeopleSize=''), 24),
            ('Many', ('eft', 'EFT'), dict(MarkerCount='99', DistanceSize='0', MarkerTextures=''), 48), ('One', ('crt', 'CRT'), dict(MarkerCount='1'), 1),
            ('NoMarks', ('core', 'Vanilla'), dict(MarkerCount='0'), 0)]
cases = [([os.path.join(R, m) for m in mods], n, k, None) for mods, n, k in SKINS]
cases += [([variant(n, b, sets), *([os.path.join(R, b[0])] if b[0] != 'core' else []), os.path.join(R, 'core')], n, k, None) for n, b, sets, k in VARIANTS]
if ADDON:
    cases += [([os.path.join(R, 'core'), ADDON], 'Vanilla', 24, 'addon'), ([os.path.join(R, 'eft'), os.path.join(R, 'core'), ADDON], 'EFT', 24, 'addon')]

for mods, n, k, extra in cases:
    s = build(mods, n)
    if k is not None:
        want('%s%s: marks, _mn, known to MarkerTick' % (n, ' + addon' if extra else ''), marks(s), (k, k, k > 0))
    if extra:
        names = s.getuistring(SKIN + 'HSFReg/_mk')
        want('    the compasses with marks', names.count('|') >= 2, True)
        for w in names[1:].split('|')[1:]:
            want('    ' + w, marks(s, w)[1:], (24, True))
    want('    nothing in the log, no error', (said(s, 'marks are ready'), said(s, 'built already'), s.errors), (0, 0, []))
    if OLD:
        gek.lost = lambda *a: []
        o = build([m.replace(R, OLD, 1) if m.startswith(R + os.sep) else m for m in mods], n)
        gek.lost = lost
        a, b = tiles(s.root), tiles(o.root)
        want('    the same tiles as before (%d)' % len(b), [(x[0], n, x[1].get(n), y[1].get(n)) for x, y in zip(a, b) for n in {**x[1], **y[1]} if x[0] != y[0] or x[1].get(n) != y[1].get(n)][:2] + [len(a) - len(b)], [0])
        inside = [p for p, _ in a if '/image:M' in p or '/text:D' in p]
        want('    marks and distances among them', len(inside) > 0, bool(k))

VAN = [os.path.join(R, 'core')]
print('-- planted')
# the loop of the marks at the edge of xNVSE's buffer again: so much code above it
pad = '\tLet sHSFText := "%s"\n' % ('x' * 400)
mark = lambda t: t.replace('\tLet iHSFI := 0\n\tWhile iHSFI < fHSFMk', pad * 26 + '\tLet iHSFI := 0\n\tWhile iHSFI < fHSFMk')
s = build(VAN, 'Vanilla', files({'CompMark.gek': mark}))
want('its loop without an end: the script is one of those', bool(lost(open(s.find('NVSE/user_defined_functions/FORESKIN/CompMark.gek'), encoding='latin-1').read())), True)
want('    it does not hang, and the marks are there', (marks(s), s.errors), ((24, 24, True), []))
half = lambda t: t.replace('\t\tLet iHSFI += 1\n', '\t\tLet iHSFI += 1\n\t\tIf iHSFI == 7\n\t\t\tSetUIFloat (sHSFPath + "/_mn") iHSFI\n\t\t\tLet fHSFMk := 0\n\t\tEndIf\n')
s = build(VAN, 'Vanilla', files({'CompMark.gek': half}))
want('stops after 7 marks: those 7 work, one line in the log', (marks(s), said(s, 'only 7 of 24 marks')), ((7, 7, True), 1))
s = build(VAN, 'Vanilla', files({'CompMark.gek': lambda t: 'this is no script\n' + t}))
want('CompMark.gek does not compile: a line in the log', (marks(s)[1:], said(s, 'only 0 of 24 marks')), ((0, False), 1))
s = build(VAN, 'Vanilla', files({'CompMark.gek': lambda t: t.replace('HSFReg/_mk" ("|" + sHSFName)', 'HSFReg/_mq" ("|" + sHSFName)')}))
want('not registered: a line in the log', said(s, 'marks are ready (registered at'), 1)
if OLD:
    old = open(os.path.join(OLD, 'core', UDF, 'Compass.gek'), encoding='latin-1').read()
    if lost(old, 0):
        for mods, n, k in SKINS[:3]:
            s = build([os.path.join(R, m) for m in mods], n, files({'Compass.gek': old}))
            want('the old Compass.gek in %s: no marks known, "built already" as in the game' % n, (marks(s)[1:], said(s, 'built already')), ((0, False), 1))
shutil.rmtree(TMP)
print('%d bad' % len(bad))
sys.exit(1 if bad else 0)
