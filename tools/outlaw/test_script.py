"""The skin's script and the parts of FORESKIN it asks for (Need.gek, Widget=Map, Lines.<Widget>) in the simulator: money, companion, names,
keys, lines, map.
    python test_script.py <repo> <stand-in map folder>"""
import sys

from scenes import T, cards, look, place, quest, stage, weapon

R, STAND = sys.argv[1:3]
bad = []
st = stage(R, STAND)
s = st.s
V = lambda n: s.getuifloat('HUDMainMenu/_HSF+' + (0, 'CapsDelta', 'MateStamina', 'OutKind', 'MateKind', 'MateHP', 'CapsDir')[n])
O = 'HUDMainMenu/HSF_Root/HSF_Skin/'
M = O + 'HSF_Compass/Map/'


def want(what, got, right, tol=0.002):
    ok = abs(got - right) <= tol if isinstance(right, (int, float)) else got == right
    print('%-4s %-62s %s' % ('ok' if ok else 'BAD', what, got if ok else '%r, not %r' % (got, right)))
    if not ok:
        bad.append(what)


def run(sec=1.5):
    s.tick(33, int(sec * 30))


def lines(w):
    """what Lines.<w> says in a formula"""
    for i in range(int(s.getuifloat('HUDMainMenu/_HSF+LnN'))):
        if s.getuistring('HUDMainMenu/_HSF+LnW%d' % i) == '|' + w:
            return int(s.getuifloat('HUDMainMenu/_HSF+Ln%d' % i))


kind = lambda: s.getuifloat('HUDMainMenu/_HSF+MapKind')


s.caps = 100
run(3)
st.settle(90)
want('caps: quiet when the count is the same', V(6), 0)
s.caps = 85
run()
want('caps: 15 spent', (V(1), V(6)), (15.0, -1.0))
s.caps = 65
run()
want('caps: 20 more while it still says so', (V(1), V(6)), (35.0, -1.0))
run(5)
want('caps: gone after 4 s', V(6), 0)
s.caps = 165
run()
want('caps: 100 earned', (V(1), V(6)), (100.0, 1.0))

want('companion: nobody', V(4), 0)
s.mates = [T('person', 0, 0, name='Boone', hp=.7, fatigue=.9)]
run()
want('companion: a person', (V(4), round(V(5), 3), round(V(2), 3)), (1.0, .7, .9))
s.mates.append(T('person', 0, 0, name='Rex', hp=.3, creature=0, fatigue=1.2))
run()
want('companion: the worst off of two, an animal', (V(4), round(V(5), 3), V(2)), (2.0, .3, 1.0))
want('companion: its name', s.getuistring(O + 'HSF_MateName/T/string'), 'Rex')
s.mates[1].dead = 1
run()
want('companion: not a dead one', V(4), 1)
s.mates = [T('person', 0, 0, name='ED-E', hp=.5, creature=6)]
run()
want('companion: a machine', V(4), 3)

for n, pr in (('Goodsprings', 0), ('Vault 22', 1), ('HELIOS One', 1), ('Camp McCarran', 0), ('Hoover Dam', 0), ('NCR Sharecropper Farms', 1), ('Great Khan Encampment', 0), ('Ranger Station Foxtrot by the Lake', 1)):
    st.state(**place(n))
    run()
    want('name: %s is %s' % (n, ('written', 'printed')[pr]), int(V(3)) // 2 % 2, pr)
s.me.inside = 1
st.state(**place('Goodsprings'))
run()
want('name: printed in a building', int(V(3)) // 2 % 2, 1)
s.me.inside = 0
for k, a, b in (('E)', 'E', 0), ('Enter)', 'Enter', 1), ('F', 'F', 0)):
    st.state(**look('Open', 'Box', key=k))
    run()
    want('key: %s' % k, (s.getuistring(O + 'HSF_PrmKey/T/string'), int(V(3)) // 4), (a, b))
for k, n, v in ((3, 'WeapNV357Revolver', 1), (5, 'WeapNVServiceRifle', 0)):
    weapon(st, n, k, 5, 6, 9)
    run()
    want('weapon: %s is %s' % (n, 'a pistol' if v else 'long'), int(V(3)) % 2, v)

TEXTS = ['NtfQRow%d' % i for i in range(5)] + ['NtfQName', 'PrmName'] + ['NtfLine%d' % i for i in range(4)]
want('lines: all of one', [lines(x) for x in TEXTS], [1] * 11)
st.state(**quest('Short', 'Go', 'Kill the Fiend leaders Violet, Driver Nephi and Cook-Cook, and bring their heads to Major Dhatri at once'))
st.state(**cards(('Saving', '', 1, 1), ("Lucky's Exceptionally Long Named Hunting Revolver x2", 'Added', 3, 3)))
run()
want('lines: objectives 1 and 2', (lines('NtfQRow0'), lines('NtfQRow1')), (1, 3))
want('lines: message 2', (lines('NtfLine0'), lines('NtfLine1')), (1, 2))
want('map: a picture of this world', kind(), 1)
x, y = s.getuifloat(M + '_pu'), s.getuifloat(M + '_pv')
s.me.x += 9000
run(1)
want('map: goes east with you', s.getuifloat(M + '_pu') > x and abs(s.getuifloat(M + '_pv') - y) < 1e-4, True)
s.maps['Freeside'] = ('', 'WastelandNV')
s.me.world = 'Freeside'
run(1)
want('map: a part of a world has its parent\'s picture', kind(), 1)
s.me.world = 'Nowhere'
run(1)
want('map: rings in a world without a picture', kind(), 2)
for i in range(8):                                     # what an addon does with FORESKIN's free ones is nothing to the skin
    s.setuifloat('HUDMainMenu/_HSF+Var%d' % i, 0)
s.me.world, s.mates = 'WastelandNV', [T('person', 0, 0, name='Boone', hp=.7)]
run()
want('channels: not one of FORESKIN\'s free ones is used', [s.getuifloat('HUDMainMenu/_HSF+Var%d' % i) for i in range(8)], [0.0] * 8)
want('channels: the companion stays all the same', V(4), 1)
print(sorted(set(s.errors)) or 'no errors')
print('all fine' if not bad and not s.errors else '%d wrong' % len(bad))
