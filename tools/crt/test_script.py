"""The skin's own scripts (crt/NVSE/user_defined_functions/FORESKIN_CRT) in the simulator: does the face do what it should, does every
ammo get its row?     python test_script.py <repo>"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'hudsim'))
sys.path.insert(0, HERE)
import ammo
import sim
from shot import Stage

R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..')
st = Stage([os.path.join(R, 'crt'), os.path.join(R, 'core')], 'CRT')
s = st.s
s.loops = {f: n for f, n in s.loops.items() if 'foreskin_crt' in f.gek.name.lower() or f.gek.name.lower().endswith(('dxuse.gek', 'dxhit.gek'))}         # only the scripts under test
_tick = s.tick
s.tick = lambda ms=0, frames=1: _tick(ms / 2, frames * 2)         # Tick.gek runs every second frame: a step of the test is two frames
FACE = ['ahead', 'left', 'right', 'blink', 'grin', 'wince', 'OUCH', 'aim', 'hit left', 'hit right', 'shout', 'sick', 'tired', 'sneak left', 'sneak right', 'pleased']
bad = []


def look():
    v = s.getuifloat('HUDMainMenu/_HSF+CrtFace')
    f = int(v) - 100
    if not 0 <= f < 64:
        bad.append('CrtFace %r' % v)
        return 0, '?', 0, 0
    t = int((v - int(v)) * 10)
    sw = (v - int(v)) * 10 - t
    return (f % 32) // 8, FACE[f % 8 + (8 if f >= 32 else 0)], t, sw


def run(sec, every=33):
    """seen faces, longest first"""
    seen = {}
    for _ in range(int(sec * 1000 / every)):
        s.tick(every)
        k = look()[1]
        seen[k] = seen.get(k, 0) + every
    return seen


def want(what, ok, got):
    print('%-4s %-44s %s' % ('ok' if ok else 'BAD', what, got))
    if not ok:
        bad.append(what)


def calm(**k):
    st.raw.clear()
    from shot import CALM
    st.state(HitPulse=0, StIsAiming=0, StIsSneaking=0, StInCombat=0, XPLevelUpActive=0, NtfBKind=0, HcSleep=0, **CALM)
    st.state(**k)
    run(3)


def hit(strength, angle=None, limb=None):
    st.state(HitPulse=0)
    s.tick(33)
    if angle is not None:
        a = object()
        s.angles[a] = angle
        s.event('OnHit', 'playerref', a)
    if limb is not None:
        st.state(LimbHitAge=0.02, LimbLastHit=limb)
    st.state(HitPulse=strength)
    s.tick(33)
    r = look()[1]
    st.state(HitPulse=0, LimbHitAge=999)
    return r


calm()
g = run(60)
want('idle: ahead most, blinks, looks both ways', set(g) == {'ahead', 'left', 'right', 'blink'} and g['ahead'] > 35000 and g['blink'] < 4000, g)
for hp, t in ((200, 0), (149, 1), (99, 2), (49, 3)):
    calm(HPCur=hp)
    want('health %d: state %d' % (hp, t), look()[0] == t, look()[0])
calm()
b = []
for _ in range(120):
    s.tick(16.7)
    b.append(look()[2])
want('two beats in 2 s when well', sum(b[i] == max(b) and b[i - 1] < max(b) for i in range(len(b))) == 2 and max(b) == 9 and min(b) == 0, b)
calm(HPCur=40)
b = []
for _ in range(240):
    s.tick(8.35)
    b.append(look()[2])
want('five beats in 2 s when dying', sum(b[i] == 9 and b[i - 1] < 9 for i in range(1, len(b))) == 5, max(b))
calm()
want('hit from the left', hit(0.4, -80) == 'hit left', '')
want('... kept for a moment', run(0.5).get('hit left', 0) > 400, '')
calm()
want('hit from the right', hit(0.4, 100) == 'hit right', '')
calm()
want('hit from ahead', hit(0.4, 5) == 'wince', '')
calm()
want('hit, no one known, left arm', hit(0.3, None, 2) == 'hit left', '')
calm()
want('hit, no one known, head', hit(0.3, None, 0) == 'wince', '')
calm()
want('a big hit', hit(1.0, -80) == 'OUCH', '')
want('... a small one does not end it', hit(0.3, 80) == 'OUCH', '')
want('... over after a second', 'OUCH' not in (run(1), run(1))[1], '')
calm()
st.state(EnemyKillAge=0.1)
want('a kill', run(0.3).get('grin', 0) > 200, '')
calm(XPLevelUpActive=1)
want('a new level', set(run(2)) == {'grin'}, '')
calm(NtfBAge=1, NtfBKind=1)
want('a quest done', set(run(2)) == {'pleased'}, '')
calm(NtfBAge=1, NtfBKind=2)
want('a quest failed: nothing', 'pleased' not in run(2), '')
calm(HPCur=80)
st.state(HPCur=120)
want('a stimpak', run(1.5).get('pleased', 0) > 700, '')
calm(AmmoRecent=0)
want('firing on and on', set(run(2)) == {'shout'}, '')
calm()
st.state(AmmoRecent=0)
want('one shot: nothing', 'shout' not in run(0.9), '')
calm(RadRate=2)
want('rads coming in', set(run(3)) == {'sick'}, '')
calm(RadValue=450)
g = run(60)
want('450 rads: sick, still blinks', g.get('sick', 0) > 27000 and 'blink' in g and 'ahead' not in g, g)
calm(StIsAiming=1)
want('aiming', set(run(3)) == {'aim'}, '')
calm(StIsSneaking=1)
g = run(40)
want('sneaking: looks about', set(g) == {'aim', 'sneak left', 'sneak right', 'blink'}, g)
calm(APCur=5)
g = run(60)
want('out of breath', g.get('tired', 0) > 27000 and 'ahead' not in g, g)

# ---- ammo
have = ammo.rows(os.path.join(R, 'crt'))


def row(edid, name, clip):
    """picture, rounds of the whole row, pieces, the label, the load's number"""
    st.ammo(edid, name)
    st.state(WpnClipSize=clip)
    s.tick(33, 8)
    p = s.getuistring('HUDMainMenu/_HSF+CrtPic')
    if not s.find('textures/' + p):
        bad.append('no picture ' + p)
    v = s.getuifloat('HUDMainMenu/_HSF+CrtRow')
    lab = [s.getuistring('HUDMainMenu/HSF_Root/HSF_Skin/HSF_AmmoName%s/T/string' % x) for x in ('', 'M', 'L')]
    n = int((v - int(v)) * 100)
    if len(set(lab)) > 1 or n != len(lab[0]):
        bad.append('label %r, letters %d' % (lab, n))
    return p.split('\\')[-1][:-4], s.getuifloat('HUDMainMenu/_HSF+CrtRounds'), int(v), lab[0], int((v * 100 - int(v * 100)) * 100)


n = k = 0
for e, r in ammo.ids(have):
    p, v6, v7, lab, tag = row(e, 'Some Round', 12)
    q = {'fuel': 'fuel_on'}.get(r, r if r.startswith('cells') else r + '_a')
    n += p == q
    k += tag == ammo.tag(e, 'Some Round')
want('every EditorID its row', n == len(ammo.ids(have)), n)
want('every EditorID its load', k == len(ammo.ids(have)), k)
n = k = m = 0
T = [x for x in ammo.TEST.replace('\n', ';').split(';')]
for t in T:
    p, v6, v7, lab, tag = row('XYZ', t, 30)
    n += p == ammo.by_name(t, have) + '_b'
    k += tag == ammo.tag('XYZ', t) or (tag == 99 and '(' in t)
    m += lab == ammo.label(t)
    if '--names' in sys.argv:
        print('%-32s %-18s %s' % (t, lab, ammo.TAGS[tag] if tag < 99 else 'as written'))
want('every name its row', n == len(T), n)
want('every name its load', k == len(T), k)
want('every name its label', m == len(T), m)
g = row('ZLAmmo762x39mmAP', '\x07\x07Round (AP)', 30)
want('EditorID of a mod, bells in its name', g[0] == '762x39_b' and g[3:] == ('ROUND', 1), g)
g = row('Ammo357Magnum', '.357 Magnum Round', 6)
want('6 shot revolver: row of 15', g[1:] == (15.0, 15, '.357 MAGNUM', 0), g)
g = row('Ammo556mm', '5.56mm', 24)
want('rifle, 24: row of 30', g[1:] == (30.0, 30, '5.56MM', 0), g)
g = row('Ammo5mm', '5mm', 240)
want('minigun, 240: the row is 240', g[1:3] == (240.0, 30), g)
g = row('AmmoSmallEnergyCell', 'Energy Cell', 30)
want('cells: the row is the magazine', g[1:] == (30.0, 10, 'ENERGY CELL', 0), g)
g = row('AmmoFlamerFuel', 'Flamer Fuel', 60)
want('fuel', g[1:] == (60.0, 60, 'FLAMER FUEL', 0), g)
g = row('Ammo12Ga', '12 Gauge Shotgun Shell', 8)
want('a long name: whole words', g[3] == '12 GAUGE SHOTGUN', g)
g = row('Nato', '5.56 NATO (M855A1)', 30)
want('a load without a word: as it is written', g[3:] == ('5.56 NATO', 99), g)
g = row('Nato', '5.56 NATO (Something else)', 30)
want('... too long: nothing', g[3:] == ('5.56 NATO', 0), g)
g = row('QqqAmmo', 'Qqq', 20)
want('unknown: plain rounds, said in the log', g[0] == '308_b' and any('no picture for the ammo' in x for x in s.log), [x for x in s.log if 'no picture' in x][-1:])
# the skin built again: the label comes back by itself
for x in ('', 'M', 'L'):
    s.setuistring('HUDMainMenu/HSF_Root/HSF_Skin/HSF_AmmoName%s/T/string' % x, '- - -')
s.tick(33, 140)
g = s.getuistring('HUDMainMenu/HSF_Root/HSF_Skin/HSF_AmmoName/T/string')
want('the label comes back after a rebuild', g == 'QQQ', g)
# an addon or another skin of this session fills FORESKIN's free channels (C.O.N.D.O.M. does): nothing here hangs on them
row('Ammo556mm', '5.56mm', 24)
a = st.draw().tobytes()
s.set(**{'Var%d' % i: 77.7 * i + 1 for i in range(8)}, **{'Pic%d' % i: 'FORESKIN\\white.dds' for i in range(8)})
want('the free channels filled by others: same picture', st.draw().tobytes() == a, '')
s.tick(33, 70)
g = tuple(round(s.getuifloat('HUDMainMenu/_HSF+' + c), 2) for c in ('CrtFace', 'CrtRounds', 'CrtRow'))
want('... and the scripts go on', g[0] >= 100 and g[1:] == (30.0, 30.06), g)
print('errors', s.errors)
print('BAD: %s' % bad if bad else 'all fine')
