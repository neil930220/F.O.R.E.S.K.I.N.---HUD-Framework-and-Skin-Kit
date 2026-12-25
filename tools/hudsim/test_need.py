"""What runs only while a skin asks for it (Need.gek, DxUse.gek, Widget=Map, Lines.<Widget>, AmmoPic), with small skins made on the spot:
    python test_need.py <repo>"""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim
from shot import Stage

R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..'))
CORE = os.path.join(R, 'core')
PARTS = ('maptick', 'linestick', 'dxmate', 'dxcaps', 'dxhit', 'dxeffects')
TMP = tempfile.mkdtemp()
bad = []


def want(what, got, right):
    ok = got == right
    print('%-4s %-66s %s' % ('ok' if ok else 'BAD', what, got if ok else '%r, not %r' % (got, right)))
    if not ok:
        bad.append(what)


def skin(name, body, ammo=None, more=()):
    d = os.path.join(TMP, name, 'config', 'FORESKIN', 'Skins', name)
    os.makedirs(d)
    open(os.path.join(d, 'skin.ini'), 'w').write('[Skin]\nName=%s\nAuthor=x\nVersion=1\nApi=0.9\nBaseHeight=1440\n%s' % (name, body))
    if ammo:
        open(os.path.join(d, 'ammo.ini'), 'w').write(ammo)
        t = os.path.join(TMP, name, 'textures', 'FORESKIN', 'Skins', name, 'ammo')
        os.makedirs(t)
        for x in ('a', 'a-hp', 'b'):
            shutil.copy(os.path.join(CORE, 'textures', 'FORESKIN', 'Map', 'mark', '19.dds'), os.path.join(t, x + '.dds'))
    return Stage([os.path.join(TMP, name), CORE, *more], name)


runs = lambda s: sorted(f.gek.name.lower().split('\\')[-1][:-4] for f in s.loops if f.gek.name.lower().split('\\')[-1][:-4] in PARTS)
ch = lambda s, n: round(s.getuifloat('HUDMainMenu/_HSF+' + n), 3)
said = lambda s, t: sum(t in x for x in s.log)
ICON = '[A]\nWidget=Icon\nX=10\nY=10\nSize=20x20\nTexture=FORESKIN/white.dds\nColor=255,255,255\n'

for mods, n, right in ((['core'], 'Vanilla', []), (['eft', 'core'], 'EFT', ['dxeffects'])):
    s = Stage([os.path.join(R, m) for m in mods], n).s
    s.tick(33, 40)
    want('%s asks for %s' % (n, right or 'nothing'), (runs(s), s.errors), (right, []))

s = skin('Plain', ICON).s
s.tick(33, 40)
want('a plain skin: nothing', runs(s), [])
s = skin('Mate', ICON + 'ShowWhen=MateKind > 0\n').s
s.tick(33, 40)
want('a formula with MateKind', runs(s), ['dxmate'])
s = skin('Name', '[T]\nWidget=Text\nX=0\nY=0\nFont=3\nSize=20\nText={MateName} {CapsNow}\n').s
s.caps = 77
s.mates = [sim.Thing('person', 0, 0, name='Rex', hp=.5, creature=0)] if hasattr(sim, 'Thing') else []
s.tick(33, 40)
want('a text with MateName and CapsNow', runs(s), ['dxcaps', 'dxmate'])
want('... CapsNow', ch(s, 'CapsNow'), 77)
if s.mates:
    want('... MateName in the text', s.getuistring('HUDMainMenu/HSF_Root/HSF_Skin/HSF_T/T/string'), 'Rex 77')
    want('... MateCount', ch(s, 'MateCount'), 1)
s = skin('Hit', ICON + 'Rotate=HitAngle\nShowWhen=HitAge < 2\n').s
s.tick(33, 40)
want('a formula with HitAngle', runs(s), ['dxhit'])
want('... none yet', ch(s, 'HitAge'), 999)
a = object()
s.angles[a] = -80
s.set(PlayerHeading=30)
s.event('OnHit', 'playerref', a)
s.tick(500)
want('... a hit from the left', (ch(s, 'HitAngle'), ch(s, 'HitBearing'), ch(s, 'HitAge')), (-80, 310, .5))
s.set(PlayerHeading=310)
s.tick(500)
want('... you turned to it', (ch(s, 'HitAngle'), ch(s, 'HitAge')), (0, 1))
s.tick(1000, 12)
want('... over', ch(s, 'HitAge'), 999)

s = skin('Fx', ICON + 'ShowWhen=Fx0On\n[P]\nWidget=Icon\nX=50\nY=50\nSize=20x20\nSource=Fx1Icon\nColor=255,255,255\n').s
chem, med, off, perk, hungry = sim.Form('Buffout', 'Buffout', equip=10), sim.Form('X1', 'Bad stuff', equip=11), sim.Form('WithdrawalBuffout', 'Buffout withdrawal', 20, harm=1), sim.Form('PerkX', 'A perk', 20), \
    sim.Form('Radiation200', 'Hungry', 20, harm=1)
s.fx = [(chem, chem, 30.0, 60.0), (med, med, 90.0, 90.0)]
s.spells = [perk, off, hungry]
s.aux.pop('*hsffxun', None)                                      # (looked up once a session: the stage has run already)
s.tick(33, 40)
want('effects: a formula with Fx0On', runs(s), ['dxeffects'])
got = [(s.getuistring('HUDMainMenu/_HSF+Fx%dName' % i), ch(s, 'Fx%dKind' % i), ch(s, 'Fx%dRatio' % i)) for i in range(int(ch(s, 'FxCount')))]
print('    ', got, [x for x in s.log if 'harmful' in x])
want('... harmful before helpful before needs', [g[1] for g in got], sorted([g[1] for g in got], key=lambda k: {1: 0, 2: 0, 0: 1, 3: 2}[k]))
want('... the buffs with their time', [g for g in got if g[1] == 0], [('Buffout', 0, .5), ('Bad stuff', 0, 1)])
want('... four in all', len(got), 4)
want('... no perk', [g for g in got if g[0] == 'A perk'], [])
s.fx = []
s.spells = []
s.tick(33, 40)
want('... over', (ch(s, 'FxCount'), ch(s, 'Fx0On'), s.getuistring('HUDMainMenu/_HSF+Fx1Icon')), (0, 0, 'FORESKIN\\Prompt\\none.dds'))

s = skin('Long', ICON + '[%s]\nWidget=Icon\nX=1\nY=1\nSize=2x2\nTexture=FORESKIN/white.dds\n[C]\nWidget=Icon\nX=1\nY=1\nSize=2x2\nTexture=FORESKIN/white.dds\n' % ('N' * 70)).s
want('a section name of 70 letters is left out, the next one is there', (said(s, 'over 60 letters'), s.iscomponentloaded('HUDMainMenu/HSF_Root/HSF_Skin/HSF_C')), (1, 1))

GROW = '[Box]\nWidget=Icon\nX=10\nY=10\nSize=100x40\nTexture=FORESKIN/white.dds\nGrow=T+20\nMaxGrow=600\nShowWhen=QstOn\n[T]\nWidget=Text\nParent=Box\nX=5\nY=5\nFont=16\nSize=20\nText={QstName}\n'
st = skin('Grow', GROW, more=[os.path.join(R, 'outlaw')])
s = st.s
B = 'HUDMainMenu/HSF_Root/HSF_Skin/HSF_Box/'
st.state(QstOn=0, QstName='A quest with quite a long name for this box')
s.tick(33, 40)
want('Grow=: nothing shows, nothing is measured', (s.getuifloat('HUDMainMenu/HSF_Root/HSF_Skin/HSFGrS/_sn'), s.getuifloat('HUDMainMenu/HSF_Root/HSF_Skin/HSFGrS/_sv'), s.getuifloat(B + '_grw')), (1, 0, 0))
st.state(QstOn=1)
s.tick(33, 2)
want('... it shows: wider at once', (s.getuifloat('HUDMainMenu/HSF_Root/HSF_Skin/HSFGrS/_sv') > 0, s.getuifloat(B + '_grw') > 50), (True, True))

# (font 16 is the Outlaw skin's: the game's own fonts are not in this repository)
LONG = '[L]\nWidget=Text\nX=0\nY=%s\nFont=16\nSize=20\nMaxWidth=200\nFit=Wrap\nText={QstName}\n'
st = skin('Lines', LONG % '10' + '[B]\nWidget=Icon\nX=0\nY=20 * Lines.L + 20 * Lines.Later\nSize=20x20\nTexture=FORESKIN/white.dds\nColor=255,255,255\n[Later]\nWidget=Text\nX=0\nY=90\nFont=3\nSize=20\nText=x\n', more=[os.path.join(R, 'outlaw')])
s = st.s
st.state(QstName='A quest with a name that is far too long for a place this narrow')
s.tick(33, 40)
n = ch(s, 'Ln0')
want('Lines.: counted, the later text too', (runs(s), n >= 2, ch(s, 'Ln1'), ch(s, 'LnN')), (['linestick'], True, 1, 2))
y = s.getuifloat('HUDMainMenu/HSF_Root/HSF_Skin/HSF_B/y')
st.state(QstName='Short')
s.tick(33, 40)
want('... the widget moves by whole lines', round((y - s.getuifloat('HUDMainMenu/HSF_Root/HSF_Skin/HSF_B/y')) / (20 * 960 / 1440), 2), n - 1)

s = skin('Pic', ICON + '[P]\nWidget=Icon\nX=50\nY=50\nSize=20x20\nSource=AmmoPic\nColor=255,255,255\n',
         '[Pictures]\nPath=ammo/#.dds\nDefault=b\n[Ids]\nAmmoX=a\n[Names]\n1=5.56|.223>a\n[Loads]\n1=hollow>hp\n').s
P = 'FORESKIN\\Skins\\Pic\\ammo\\'
for e, n, p in (('AmmoX', 'What', 'a'), ('Q', '5.56mm hollow point', 'a-hp'), ('Q2', '.223 round', 'a'), ('Q3', 'nothing known', 'b')):
    s.ammo = sim.Form(e, n)
    s.tick(33, 30)
    want('AmmoPic: %s, %s' % (e, n), s.getuistring('HUDMainMenu/_HSF+AmmoPic').lower(), (P + p + '.dds').lower())
s.ammo = None
s.tick(33, 30)
want('AmmoPic: no ammo', s.getuistring('HUDMainMenu/_HSF+AmmoPic'), 'FORESKIN\\Prompt\\none.dds')
s.ammo = sim.Form('Q3', 'nothing known')
s.tick(33, 30)
want('AmmoPic: a knife, then the same gun again', s.getuistring('HUDMainMenu/_HSF+AmmoPic').lower(), (P + 'b.dds').lower())

MAP = '[Disc]\nWidget=Map\nX=40\nY=40\nSize=200x200\nTexture=FORESKIN/Map/veil.dds\nColor=20,20,20,180\n'
st = skin('Map1', MAP + '[Other]\nWidget=Map\nX=400\nY=40\nSize=200x200\nTexture=FORESKIN/Map/veil.dds\n' + ICON + 'ShowWhen=MapKind == 2\n')
s = st.s
s.tick(33, 40)
M = 'HUDMainMenu/HSF_Root/HSF_Skin/HSF_Disc/Map/'
want('Widget=Map in six lines: runs', (runs(s), s.getuifloat(M + '_ok'), ch(s, 'MapKind')), (['maptick'], 1, 2))
want('... the second one is refused, said in the log', said(s, 'one at a time'), 1)
want('... radius 90 percent of half the width', round(s.getuifloat(M + '_r') * 1.5, 2), 90)
s.setuifloat('HUDMainMenu/HSF_Root/HSF_Skin/HSF_Disc/visible', 0)
s.setuifloat(M + '_pu', 5)
s.tick(33, 12)
want('... not shown: nothing is done', s.getuifloat(M + '_pu'), 5)
s = skin('Map2', MAP + 'MapRadius=80\nMapZoom=MapKind +\nMarkerColor=1,2,3\nMarkerSize=40\nMarkerTextures=mine\nMapPeople=1\n').s
want('Map keys: a formula that cannot be read is said, the usual zoom', (said(s, 'MapZoom=['), s.getuifloat(M + '_oz')), (1, 11))
want('Map keys: the others', [round(s.getuifloat(M + x), 2) for x in ('_br', '_bg', '_bb', '_s0', '_oe')] + [s.getuistring(M + '_mt').lower()], [1, 2, 3, 40, 1, 'foreskin\\skins\\map2\\mine\\'])

# the places: a cell of the land knows the loaded cells only, the ones further off come from the world's own cell (1.4.3)
def places(zoom, at, more=''):
    """the marks of the map: {(x, y) in game units: how often}. The picture is 300000 units wide in the simulator"""
    places.n += 1
    st = skin('Places%d' % places.n, MAP + 'MapPeople=1\nMapDoors=0\nMapQuest=0\nMapZoom=%g\n%s' % (zoom, more))
    st.s.maps = {'WastelandNV': ('FORESKIN\\Prompt\\none.dds', None)}
    st.s.aux['*hsfmapk'] = [0]                      # (asked before there was a picture)
    st.s.me = sim.Thing('player', 10000, -20000)
    st.s.things = [sim.Thing('place', 10000 + x, -20000 + y, 'Place') for x, y in at]
    st.s.tick(33, 40)
    r = {}
    for i in range(int(st.s.getuifloat(M + '_nb'))):
        k = tuple(round(300000 * a) for a in (st.s.getuifloat(M + 'B%d/_u' % i) - 0.5 - 10000 / 300000.0, 0.5 - st.s.getuifloat(M + 'B%d/_v' % i) + 20000 / 300000.0))
        r[k] = r.get(k, 0) + (st.s.getuifloat(M + 'B%d/_on' % i) == 1)
    return r, st.s


places.n = 0
NEAR, FAR = [(3000, 4000), (-9000, 9000)], [(12000, 1000), (0, -30000), (26000, 26000)]
r, s = places(4, NEAR + FAR + [(30000, 30000)])
want('Map, zoom 4: a picture is there', ch(s, 'MapKind'), 1)
want('... the places out to the rim, each once, none beyond it', r, {k: 1 for k in NEAR + FAR})
r, s = places(11, NEAR + FAR)
want('... zoom 11: as far as the round part goes', r, {k: 1 for k in NEAR + [(12000, 1000)]})
r, s = places(24, NEAR + FAR)
want('... zoom 24: the loaded ones, as before', r, {k: 1 for k in NEAR})
r, s = places(4, [(11000 + 300 * i, 500 * i) for i in range(40)] + NEAR)
want('... more than 28: the near ones first', (len(r), all(k in r for k in NEAR), max(r.values())), (28, True, 1))
r, s = places(4, NEAR + FAR, 'MapPicture=0\n')
want('... as radar: the loaded ones', ch(s, 'MapKind') == 2 and int(s.getuifloat(M + '_nb')), len(NEAR))

# a house with its own north (DxNorth.gek: "*HSFNorth" = -90, the north marker looks to 90 degrees): that one is up, or the way you look
for mode, look, north, up in ((0, 30, 0, 0), (0, 30, -90, 90), (0, 300, -180, 180), (1, 30, 0, 30), (1, 30, -90, 30), (1, 200, -315, 200)):
    s = skin('North%d_%d%d' % (mode, look, -north), MAP + 'MapTurn=%d\n' % mode).s
    s.aux['*hsfnorth'] = [north]
    s.set(PlayerHeading=(look + north) % 360)            # (Data.gek)
    s.tick(33, 12)
    want('Map, MapTurn=%d, you look to %d, the north of the house %d' % (mode, look, -north % 360), round(s.getuifloat(M + '_rr') * 57.29578) % 360, up)

# the HUD built again: with the same skin, then nobody asks any more
z = s.compilescript('FORESKIN\\NeedZero.gek')
s.call(z, [])
want('before a new build: every flag is 0', [ch(s, x) for x in ('UseMap', 'UseMate', 'UseCaps', 'UseHit', 'UseFx', 'UseAmmoPic', 'LnN', 'MapKind')], [0] * 8)
s.tick(33, 30)
want('... and what ran stops', runs(s), [])
print(s.errors or 'no errors')
shutil.rmtree(TMP)
print('BAD: %s' % bad if bad else 'all fine')
