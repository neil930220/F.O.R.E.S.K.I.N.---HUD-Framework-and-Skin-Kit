"""The skin on hudsim's stage, with a world around it: the states the previews, the film and the tests use."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'hudsim'), HERE]
from shot import Stage
from sim import Thing

P = 'FORESKIN\\Prompt\\'
W = 'FORESKIN\\WeaponDetail\\Left\\'
STAND = 'interface\\worldmap\\standin.dds'
WEAPON = dict(WpnHasIcon=1, WpnIsOut=1, WpnHasCnd=1, AmmoUsesAmmo=1, AmmoHasVar=0)


def T(who, x, y, **k):
    return Thing(who, x, y, **k)


def around():
    """what the round map finds near the well"""
    return [T('target', 9000, 14000), T('person', 900, 1500), T('person', -1600, 700), T('person', 1500, 3100), T('door', 1800, -900), T('door', -2200, 2600), T('place', 6500, -3200, marker=2),
            T('place', -7000, -4500, marker=8), T('place', -2500, 9500, marker=6)]


def stage(repo, stand=None, user=None):
    mods = [os.path.join(repo, 'outlaw'), os.path.join(repo, 'core')] + ([stand] if stand else [])
    st = Stage(mods, 'Outlaw', user=user)
    st.s.maps = {'WastelandNV': (STAND, None)} if stand else {}
    st.s.aux['*olmap'] = [0]
    st.s.me = Thing('player', 300, -400)
    return st


def weapon(st, name, kind, clip, size, reserve, cnd=.7, var=None):
    """name = picture of FORESKIN's; kind = GetWeaponType: 3 one-hand pistol ... ; var = kind of round"""
    st.s.weapontype = kind
    st.state(**dict(WEAPON, WpnIconDetailFlip=W + name + '.dds', AmmoClip=clip, WpnClipSize=max(size, 1), AmmoReserve=reserve, AmmoTotal=clip + reserve, WpnCndRatio=cnd,
                    AmmoUsesAmmo=int(size > 0), AmmoHasVar=int(bool(var)), AmmoVarUp=var or ' '))


def quest(name, *rows):
    d = dict(QstName=name, QstNameUp=name.upper(), QstAge=1)
    for i, r in enumerate(rows):
        t, done = r if isinstance(r, tuple) else (r, 0)
        d.update({'Qst%dText' % i: t, 'Qst%dDone' % i: done})
    return d


def cards(*rows):
    """title, second line, Cat, Glyph [, picture]: newest first"""
    d = {}
    for i, r in enumerate(rows):
        t, sub, cat, gl = r[:4]
        n = 'Ntf%d' % i
        d.update({n + 'Title': t, n + 'Sub': sub, n + 'Cat': cat, n + 'Glyph': gl, n + 'Age': .6 + i * .7, n + 'Hue': int(gl == 2), n + 'Spin': int(gl == 1 and cat == 1)})
        if len(r) > 4:
            d[n + 'Icon'] = r[4]
    return d


def effects(*rows):
    """picture, kind (0 good, 1 harmful, 2 addiction), part of the time left"""
    d = {}
    for i, (ic, k, left) in enumerate(rows):
        n = 'Fx%d' % i
        d.update({n + 'On': 1, n + 'Kind': k, n + 'Ratio': left, n + 'Icon': ic, n + 'Timed': 1})
    return d


def place(name, area='', age=2):
    return dict(LocName=name, LocNameUp=name.upper(), LocArea=area or ' ', LocAreaUp=area.upper() or ' ', LocHasArea=int(bool(area)), LocAge=age)


def look(action, name, key='E)', **k):
    return dict(dict(TgtOn=1, TgtKey=key, TgtAction=action, TgtName=name, TgtHasName=1), **k)


def day(st):
    s = st.s
    s.things, s.mates, s.quest, s.caps = around(), [T('person', 0, 0, name='Boone', hp=.72, fatigue=.92)], 1, 100
    st.settle()
    weapon(st, 'WeapNV357Revolver', 3, 6, 6, 125)
    st.state(HPCur=182, APCur=74, XPRatio=.42, PlayerHeading=24, ClkHour=7, ClkMin=9, ClkDate='19 OCT 2281', HcIsActive=1, HcWaterLeft=72, HcFoodLeft=88, HcSleepLeft=94, **place('Goodsprings', 'Mojave Wasteland'))
    st.state(**quest('Back in the Saddle', 'Follow Sunny Smiles to the campfire south of the water tower and wait until she is ready', 'Clear the geckos from the well', ('Talk to Sunny in the saloon', 1)))
    st.state(**cards(('Goodsprings Source', 'Discovered', 5, 5), ('You gained Karma', '', 6, 6)))
    st.state(**look('Take', 'Business Card', TgtIsItem=1, TgtValue=2, TgtWeight=.1, TgtCount=3))
    st.settle()
    s.caps = 85
    st.settle(40)


def night(st):
    s = st.s
    s.things = [T('person', -500, 2300, hostile=1), T('person', 1900, 3300, hostile=1), T('person', 2600, 900, hostile=1), T('target', -3000, 5200), T('door', -900, -1500), T('place', 5200, 5800, marker=4)]
    s.mates, s.quest, s.caps = [T('person', 0, 0, name='ED-E', creature=7, hp=.38, fatigue=.8)], 1, 100
    st.settle()
    weapon(st, 'WeapNVHuntingRifle' if False else 'WeapHuntingRifle', 5, 1, 5, 24, .22, 'AP')
    st.state(HPCur=44, APCur=31, XPRatio=.8, PlayerHeading=350, ClkHour=23, ClkMin=8, ClkDate='22 OCT 2281', HcIsActive=1, HcWaterLeft=16, HcFoodLeft=55, HcSleepLeft=38, StInCombat=1, LimbLArm=0, LimbHead=.45, LimbTorso=.7,
             ArmorHasCnd=1, ArmorCndRatio=.22, EnemyIsActive=1, EnemyScreenX=1235, EnemyScreenY=330, EnemyHPRatio=.62, **place('Vault 22', 'Mojave Wasteland'))
    st.state(**quest('There Stands the Grass', 'Find the data on the vault\'s research', 'Find Keely, the missing ghoul researcher'))
    st.state(**cards(('Left arm crippled', '', 2, 2), ('Stimpak x2', 'Used', 3, 3, P + 'prompt_item.dds')))
    st.stock(EnemyName='Legion Assassin')
    st.settle()
