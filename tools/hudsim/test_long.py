"""Long texts in the EFT skin's cards and tracker, and the names on the quest banner, played with FORESKIN's own scripts.
    python tools/hudsim/test_long.py [repo] [picture.png]
The simulator breaks lines the way the game counts them (sim.py Fnt.counted), so what is checked is what is drawn."""
import os, sys, tempfile
R = os.path.abspath(([a for a in sys.argv[1:] if not a.endswith('.png')] or [os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))])[0])
PIC = ([a for a in sys.argv[1:] if a.endswith('.png')] or [''])[0]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim

H = 'HUDMainMenu/_HSF+'
SK = 'HUDMainMenu/HSF_Root/HSF_Skin/'
bad = 0


def check(name, ok, info=''):
    global bad
    bad += not ok
    print('%s  %s%s' % ('ok  ' if ok else 'FAIL', name, '   ' + info if info else ''))


gen = tempfile.mkdtemp()
g = sim.Sim([R + '/eft', R + '/core', gen], skin='EFT')
g.build()
n = g.getuifloat


def w(name, k='x'):
    return n(SK + 'HSF_%s/%s' % (name, k))


def run(frames=40):
    for i in range(frames):
        g.now += 16
        for f in list(g.loops):
            if any(t in f.gek.name.lower() for t in ('growtick', 'texttick', 'fadetick', 'holdtick')):
                g.call(f, [])


def drawn(name):
    """left, top, right, bottom of the letters"""
    t = SK + 'HSF_%s/T/' % name
    x, y = w(name) + n(t + 'x'), w(name, 'y') + n(t + 'y')
    return x, y, x + n(t + 'width'), y + n(t + 'height')


def lines(name):
    return round(n(SK + 'HSF_%s/T/height' % name) / n(SK + 'HSF_%s/M/height' % name)) if g.comp(SK + 'HSF_%s/M' % name) else 1


LONG = 'This is a much longer line for a card, about as long as the messages some mods send to the player'
LONGER = LONG + ', and it goes on and on until it does not fit into one line of the widest card any more, so it has to wrap'
TASK = 'Talk to the man at the bar about the old radio tower on the hill, the missing caravan and the key'
TASK2 = TASK + ' that opens the box behind the counter, then come back before the night is over and tell nobody about it at all'
sc = n(SK + '_sc')

# ---- cards
for i, s in enumerate(['Short', LONG, LONGER, 'A line of a middle length for a card, a bit wider']):
    g.set(**{'Ntf%dOn' % i: 1, 'Ntf%dCat' % i: 1, 'Ntf%dAge' % i: 0, 'Ntf%dHasSub' % i: 0})
    g.setuistring(H + 'Ntf%dLine' % i, s)
run()
last = None
for i in range(4):
    c, l = 'NtfCard%d' % i, 'NtfLine%d' % i
    x, y, x2, y2 = drawn(l)
    cx, cy, cw, ch = w(c), w(c, 'y'), w(c, 'width'), w(c, 'height')
    check('card %d: the letters stay in the card' % i, x >= cx and x2 <= cx + cw + 0.5 and y >= cy - 1 and y2 <= cy + ch + 1, '%d line(s), letters to %.1f of %.1f, card %.1f x %.1f' % (lines(l), x2, cx + cw, cw, ch))
    if last is not None:
        check('card %d does not cover the one below' % i, cy + ch <= last + 2)
    last = cy
check('a short card is one line', lines('NtfLine0') == 1 and lines('NtfLine3') == 1)

# a line that fits in one is not broken: as wide as the wrap allows, to a letter
f = g.font(27)
s = 'a'
z = n(SK + 'HSF_NtfLine0/M/zoom') / 100
limit = 1025 * sc
while f.width(s + (' ab' if len(s) % 7 == 0 else 'b')) * z <= limit:
    s += ' ab' if len(s) % 7 == 0 else 'b'
g.setuistring(H + 'Ntf0Line', s)
run()
check('a line that just fits stays one line', lines('NtfLine0') == 1, '%.1f of %.1f' % (f.width(s) * z, limit))

# ---- tracker
rows = [TASK, 'Short', TASK2, 'Find the key', 'Come back']
done = [0, 0, 1, 0, 2]


def track(rows):
    g.set(QstOn=1, QstAge=0, QstShow=1, QstRows=len(rows), QstCount=2)
    g.setuistring(H + 'QstNameUp', 'WAS THERE A CALL FOR ME?')
    for i in range(5):
        g.set(**{'Qst%dOn' % i: 1 if i < len(rows) else 0, 'Qst%dDone' % i: done[i]})
        g.setuistring(H + 'Qst%dText' % i, rows[i] if i < len(rows) else ' ')
    run()


track(['Short', 'Short', 'Short', 'Find the key', 'Come back'])
old = {k: (w(k), w(k, 'y')) for i in range(5) for k in ('NtfQRowBg%d' % i, 'NtfQBox%d' % i, 'NtfQRow%d' % i, 'NtfQStrike%d' % i)}
old['c'] = w('NtfQCornerBL', 'y')
check('short tasks: rows where the skin puts them', all(abs(old['NtfQRowBg%d' % i][1] - old['NtfQRowBg0'][1] - 34 * i * sc) < 0.1 for i in range(5)))
track(rows)
qx, qw = w('NtfQuest'), w('NtfQuest', 'width')
end = None
for i in range(5):
    x, y, x2, y2 = drawn('NtfQRow%d' % i)
    b = 'NtfQRowBg%d' % i
    by, bh = w(b, 'y'), w(b, 'height')
    check('task %d: the letters stay in their row' % i, x2 <= qx + qw + 0.5 and y >= by and y2 <= by + bh + 6 * sc and abs(w(b, 'width') - qw) < 0.5, '%d line(s), letters to %.1f of %.1f, y %.1f - %.1f in %.1f - %.1f' % (lines('NtfQRow%d' % i), x2, qx + qw, y, y2, by, by + bh))
    if end is not None:
        check('task %d starts where the one above ends' % i, abs(by - end) < 0.1)
    d = by - old[b][1]
    check('task %d: box and line move with the row' % i, all(abs(w(k % i, 'y') - old[k % i][1] - d) < 0.1 for k in ('NtfQBox%d', 'NtfQStrike%d')))
    check('task %d: the line through ends with the letters' % i, w('NtfQStrike%d' % i) + w('NtfQStrike%d' % i, 'width') <= x2 + 1.5 and w('NtfQStrike%d' % i, 'height') < 2)
    end = by + bh
check('the lower corners are at the end', abs(w('NtfQCornerBL', 'y') - old['c'] - (end - (old['NtfQRowBg4'][1] + 34 * sc))) < 0.1 and abs(w('NtfQCornerBR', 'y') - w('NtfQCornerBL', 'y')) < 0.1)
if PIC:
    import numpy
    from draw import Draw
    from PIL import Image
    Image.fromarray(Draw(g).frame(numpy.full((1440, 2560, 3), (112, 104, 90), numpy.uint8))).crop((1360, 200, 2560, 1440)).save(PIC)
track([TASK2, 'Short'])
check('two tasks, the first of several lines: corners below them', abs(w('NtfQCornerBL', 'y') - (w('NtfQRowBg1', 'y') + w('NtfQRowBg1', 'height')) - (old['c'] - old['NtfQRowBg4'][1] - 34 * sc)) < 0.1)
track(['Short'] * 5)
check('short again: back in their places', all(abs(w(k, 'y') - v[1]) < 0.1 for k, v in old.items() if k != 'c') and w('NtfQuest', 'width') < qw)

# ---- the banner: the texts written with the generated driver, as in the game (every _tev frames)
g.skip = set()
os.makedirs(gen + '/NVSE/user_defined_functions/T')
for again in range(2):                                          # the driver is written only when its parts compile
    g.call(g.compilescript('FORESKIN\\GenTxt.gek'), ['T\\', 'Gen/'])
    for f, s in g.files.items():
        if f.startswith('Gen/'):
            open(gen + '/NVSE/user_defined_functions/T/' + f[4:], 'w').write('\n'.join(s) if isinstance(s, list) else s)
    g.dirs = {}
    for f in [f for f in g.fn if f.startswith('t/')]:
        del g.fn[f]
g.setuifloat(SK + 'HSFReg/_ts', 1)
drv = g.compilescript('T\\zGenText.gek')
check('the text driver is there', drv is not None)


class Quest(object):
    def __init__(s, name): s.name = name
    def __str__(s): return s.name


sim.Sim.getname = lambda s, q: q.name
sim.Sim.getquestobjectives = lambda s, q, c: sim.Arr('array', [10])
sim.ARITY.update(getname=(1, 1), getquestobjectives=(2, 2))
g.cmds.update(getname=(1, 1), getquestobjectives=(2, 2))
g.aux['*ntfbanner'] = [1.0]
names = [w[1:] for w in (g.getuistring(SK + '_t%d' % i) for i in range(int(n(SK + '_tn')))) if 'NtfBName' in g.getuistring(SK + 'HSF_%s/_ca' % w[1:])]
for late in range(6):
    g.setuifloat(SK + 'HSFReg/_tcn', late)
    g.call(g.compilescript('FORESKIN\\NotifyQEnd.gek'), [Quest('Quest %d' % late), 1])
    g.call(drv, [])
    s = [g.getuistring(SK + 'HSF_%s/T/string' % w) for w in names]
    check('banner: the new name is there in the next frame (%d)' % late, s and all(('QUEST %d' % late) in x.upper() for x in s) and n(H + 'NtfBOn') == 1, str(s))

print('%d fault(s)' % bad if bad else 'all right', g.errors[:3])
sys.exit(1 if bad else 0)
