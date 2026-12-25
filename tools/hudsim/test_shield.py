"""The game's shield over an enemy whose armour held (HideStock=EnemyShield, StockHide.gek): gone in EFT, there in every other skin, also after
a live switch in both directions, another load and hit after hit.
    python tools/hudsim/test_shield.py [repo]
First the files as they are: nothing may be wrong. Then once for each fault of FAULTS, planted in a copy: the checks have to find it."""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim
from test_water import Checks, planted

R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..'))
O = 'HUDMainMenu/'
MODS = [os.path.join(R, x) for x in ('eft', 'crt', 'outlaw', 'core')]
SKINS = ('Vanilla', 'None', 'CRT', 'Outlaw', 'EFT')
WORDS = ('EnemyHealth', 'XPMeter', 'SneakMeter', 'Messages', 'Quest', 'EnemyShield')
# where the game has put its parts when the HUD is made (two places for the two shields here, in the game it is one)
PLACE = {'DDTIconEnemy': 646, 'DDTIconEnemyAP': 640, 'EnemyHealth/enemy_health_bracket': 678, 'EnemyHealth/justify_center_text': 700, 'XPMeter': 500, 'SneakMeter': 853}


class Game(sim.Sim):
    """the simulator with the game's side of the shield (HUDMainMenu_Create 0x0076BFE0, a hit 0x0077F490, HUDMainMenu_DoIdle 0x00770430):
    place, picture and size are set when the HUD is made and never again; a hit switches one of the two on, one second later both are
    switched off, and five times a second both get the HUD's opacity"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.skip = set(self.skip) - {'foreskin/stockhide.gek'}
        n = lambda tag, name, x: '<%s name="%s"><visible>1</visible><alpha>255</alpha><x>%d</x><y>846</y></%s>' % (tag, name, x, tag)
        self.inject(self.root, '<rect name="EnemyHealth"><visible>1</visible><_HSFHide>0</_HSFHide>%s%s</rect>' % tuple(n('image', p.split('/')[1], x) for p, x in PLACE.items() if '/' in p))
        for p, x in PLACE.items():
            if '/' not in p:
                self.inject(self.root, n('image', p, x))
        for p in ('DDTIconEnemy', 'DDTIconEnemyAP'):
            self.setuifloat(O + p + '/visible', 0)

    def hit(self, ap):
        self.setuifloat(O + 'DDTIconEnemy' + ('AP' if ap else '') + '/visible', 1)

    def idle(self, over=False):
        for p in ('DDTIconEnemy', 'DDTIconEnemyAP'):
            self.setuifloat(O + p + '/alpha', 255)
            if over:
                self.setuifloat(O + p + '/visible', 0)

    def seen(self):
        """what of the two is on the screen: {name: x}"""
        r = {}
        for p in ('DDTIconEnemy', 'DDTIconEnemyAP'):
            v, a, x, y = (self.getuifloat('%s%s/%s' % (O, p, t)) for t in ('visible', 'alpha', 'x', 'y'))
            if v > 0 and a > 0 and -32 < x < 1707 and -32 < y < 960:
                r[p] = x
        return r

    def places(self, *names):
        return {p: self.getuifloat(O + p + '/x') for p in names or PLACE}

    def load(self, skin):
        """what the loader does with HideStock, at a load and at a live switch"""
        self.call(self.compilescript('FORESKIN\\StockHide.gek'), ['FORESKIN/Skins/%s/skin' % skin])


class Says(Checks):
    """what was seen only stands beside a check that failed"""

    def __call__(self, what, ok, info=''):
        super().__call__(what, ok, '' if ok else str(info))


def hits(c, g, what, there):
    """three hits, ordinary and armour piercing ones: is the shield there, at its own place"""
    r = []
    for ap in (0, 1) * 3:
        g.hit(ap)
        g.idle()
        n = 'DDTIconEnemy' + ('AP' if ap else '')
        r.append(g.seen() == ({n: PLACE[n]} if there else {}) or '%s: %s' % (n, g.seen() or 'nothing'))
        g.idle(over=True)
        if g.seen():
            r.append('it stays')
    c('%s: the shield is %s' % (what, 'there' if there else 'away'), set(r) == {True}, [x for x in r if x is not True][:1])


def shield(c, first):
    mods = first + MODS
    # ---- the words
    for s in SKINS:
        w = [x.strip() for x in sim.Sim(mods, skin=s).getinistring('Skin:HideStock', 'FORESKIN/Skins/%s/skin' % s).split(',') if x.strip()]
        c('%s: every word of HideStock is one that FORESKIN knows' % s, set(w) <= set(WORDS), w)
        c('%s: EnemyShield %s' % (s, 'is among them' if s == 'EFT' else 'is not'), ('EnemyShield' in w) == (s == 'EFT'), w)
    # ---- the game starts with each skin
    for s in SKINS:
        g = Game(mods, skin=s)
        g.build()
        hits(c, g, 'the game starts with ' + s, s != 'EFT')
        c('%s: no script error' % s, not g.errors, g.errors[:2])
    # ---- one session, from skin to skin; the same one again is another load
    g = Game(mods, skin='EFT')
    was = 'EFT'
    g.build()
    for s in ('EFT', 'Vanilla', 'EFT', 'Outlaw', 'Outlaw', 'EFT', 'EFT', 'CRT', 'EFT', 'None', 'Vanilla'):
        g.load(s)
        hits(c, g, '%s after %s' % (s, was), s != 'EFT')
        was = s
    c('Vanilla in the end: every part of the game is where it was', g.places() == PLACE, g.places())
    # ---- switched while it is on the screen
    g.hit(1)
    g.load('EFT')
    c('switched to EFT while it is on the screen: gone at once', not g.seen(), g.seen())
    g.load('Vanilla')
    c('and back while it is still on: there again', g.seen() == {'DDTIconEnemyAP': PLACE['DDTIconEnemyAP']}, g.seen())
    g.idle(over=True)
    # ---- skins of other people
    k = ('foreskin/skins/vanilla/skin', 'skin', 'hidestock')
    bar = ('EnemyHealth/enemy_health_bracket', 'EnemyHealth/justify_center_text')
    for words, there, healthy in (('EnemyHealth', True, False), ('EnemyShield', False, True), ('XPMeter, EnemyShield', False, True), ('EnemyShield,EnemyHealth', False, False), ('', True, True)):
        g.over[k] = words
        g.load('Vanilla')
        hits(c, g, 'a skin with HideStock=%s' % words, there)
        c('a skin with HideStock=%s: the bar with the name is %s' % (words, 'there' if healthy else 'away'), (g.places(*bar) == {x: PLACE[x] for x in bar}) == healthy, g.places(*bar))
    # ---- a skin can still draw a sign of its own
    g = Game(mods, skin='EFT')
    g.build()
    f = g.compilescript('FORESKIN\\DxDT.gek')
    r = []
    for ap in (0, 1):
        g.hit(ap)
        g.call(f, [])
        r.append(g.getuifloat(O + '_HSF+DtEnemyActive'))
        g.idle(over=True)
        g.call(f, [])
        r.append(g.getuifloat(O + '_HSF+DtEnemyActive'))
    c('EFT: DtEnemyActive still tells a hit that the armour held', r == [1, 0, 1, 0], r)
    # ---- the files it goes by
    x = open(g.find('menus/main/hud_main_menu.xml'), encoding='latin-1').read()
    c("FORESKIN's HUD file has both tiles", all(re.search(r'<image name="%s">' % n, x) for n in ('DDTIconEnemy', 'DDTIconEnemyAP')))
    x = re.search(r'(?ms)^  HideStock=.*?^  Includes=', open(os.path.join(R, 'core', 'FORESKIN_Skin_Guide.txt'), encoding='utf-8', newline='').read().replace('\r\n', '\n'))
    c('the Skin Guide has every word', x and all(w in x.group(0) for w in WORDS), [w for w in WORDS if not x or w not in x.group(0)])


# ------------------------------------------------------------------------------------------------ faults
F = 'core/NVSE/user_defined_functions/FORESKIN/StockHide.gek'
EFT = 'eft/config/FORESKIN/Skins/EFT/skin.ini'
HIDE = 'SetUIFloat "HUDMainMenu/DDTIconEnemy%s/x" fHSFT1\n\t\t\t'
FAULTS = (
    ('EFT without the word', EFT, ('Skin', 'HideStock'), 'EnemyHealth,XPMeter,SneakMeter,Messages,Quest'),
    ('EFT with a slip in it', EFT, ('Skin', 'HideStock'), 'EnemyHealth,XPMeter,SneakMeter,Messages,Quest,EnemyShields'),
    ('CRT has it too', 'crt/config/FORESKIN/Skins/CRT/skin.ini', ('Skin', 'HideStock'), 'EnemyHealth,XPMeter,SneakMeter,Messages,Quest,EnemyShield'),
    ('it goes with the enemy bar', F, 'If Eval (Sv_Find "EnemyShield" sHSFType) > -1', 'If Eval (Sv_Find "EnemyHealth" sHSFType) > -1'),
    ('the armour piercing one is forgotten', F, HIDE % 'AP' + 'SetUIFloat "HUDMainMenu/HSF_Root/HSFStkO/_hd" 1', 'SetUIFloat "HUDMainMenu/HSF_Root/HSFStkO/_hd" 1'),
    ('switched off, not moved: the next hit shows it', F, HIDE % '' + HIDE % 'AP', (HIDE % '' + HIDE % 'AP').replace('/x" fHSFT1', '/visible" 0')),
    ('see-through, not moved: the game sets its opacity', F, HIDE % '' + HIDE % 'AP', (HIDE % '' + HIDE % 'AP').replace('/x" fHSFT1', '/alpha" 0')),
    ('nobody notes that it is hidden: it never comes back', F, 'SetUIFloat "HUDMainMenu/HSF_Root/HSFStkO/_hd" 1', ''),
    ('it does not come back in a skin that hides the enemy bar', F, 'If Eval (Sv_Find "EnemyShield" sHSFType) < 0', 'If Eval (Sv_Find "Enemy" sHSFType) < 0'),
    ('it comes back at the left edge', F, 'Let fHSFT1 := GetUIFloat "HUDMainMenu/HSF_Root/HSFStkO/_dx"', 'Let fHSFT1 := 0'),
    ('both come back at the place of the first', F, 'Let fHSFT1 := GetUIFloat "HUDMainMenu/HSF_Root/HSFStkO/_px"\n\t\t\t', ''),
    ('its place is not kept', F, '<_dx>%g</_dx>', '<_dy>%g</_dy>'))


if __name__ == '__main__':
    c = Says(True)
    shield(c, [])
    print('%d checks, %s' % (c.n, 'all fine' if not c.bad else '%d wrong' % len(c.bad)))
    miss = 0
    for what, rel, old, new in FAULTS if not c.bad else ():
        d = planted(rel, old, new)
        q = Says(False)
        try:
            shield(q, [d])
        except sim.GekError as e:
            q('breaks off: %s' % e, False)
        shutil.rmtree(d)
        miss += not q.bad
        print('%s  planted: %s   %s' % ('ok  ' if q.bad else 'FAIL', what, 'found by %d of %d, first "%s"' % (len(q.bad), q.n, q.bad[0]) if q.bad else 'nobody noticed'))
    if not c.bad:
        print('%d faults planted, %s' % (len(FAULTS), 'each found' if not miss else '%d not found' % miss))
    sys.exit(1 if c.bad or miss else 0)
