"""Rads and water at water: what the game's own prompt says beside "Drink", as channels (DxDrink.gek) and as a line in EFT, CRT and Outlaw.
    python tools/hudsim/test_water.py [repo] [folder for pictures]
First the files as they are: nothing may be wrong. Then once for each fault of FAULTS, planted in a copy: the checks have to find it."""
import os
import re
import shutil
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import draw
import sim
from shot import Stage

R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..'))
PICS = sys.argv[2] if len(sys.argv) > 2 else None
H = 'HUDMainMenu/_HSF+'
INFO = 'HUDMainMenu/Info/'
SK = 'HUDMainMenu/HSF_Root/HSF_Skin/'

sim.ARITY.update(getcrosshairref=(0, 0), isreference=(1, 1), m_getbaseobject=(0, 0), m_isloaddoor=(0, 0), m_getmerchantcontainer=(0, 0),
                 getactivatorwatertype=(1, 1), getcrosshairwater=(0, 0), m_issneaking=(0, 0), getstringsetting=(1, 1))


# ------------------------------------------------------------------------------------------------ the game's side
class Ref(object):
    """something under the crosshair. kind: GetType of its base (21 activator, 35 water, 41 ammo ...); real = 0: open water, no reference"""

    def __init__(self, kind, name, water=None, real=1):
        self.kind, self.name, self.water, self.real = kind, name, water, real


SINK, TOILET, WELL = Ref(21, 'Sink', 'SinkWater'), Ref(21, 'Toilet', 'ToiletWater'), Ref(21, 'Well', 'WellWater')
POOL = Ref(35, '', 'WastelandWater', real=0)
AMMO = Ref(41, '9mm Round')
SWITCH = Ref(21, 'Switch')
ENGLISH = {'shudrads': 'Rads', 'sstatsh20abbrev': 'H2O', 'shitpointsshort': 'HP', 'sval': 'VAL', 'swg': 'WG'}
GERMAN = {'shudrads': 'Strahlung', 'sstatsh20abbrev': 'Wasser', 'shitpointsshort': 'TP', 'sval': 'WERT', 'swg': 'GEW'}


class Game(sim.Sim):
    """the simulator with the game's prompt on it, filled as UpdateActivatePrompt (0x00775A00) does, and something under the crosshair"""
    behind = '<image name="info_seperator"><visible>1</visible></image>'         # what is made after the two pairs in Info

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.under, self.words, self.sneak = None, dict(ENGLISH), 0
        # (in the order the game makes them: a value, its label, the other value, its label, and something behind them: test() below)
        two = ''.join('<rect name="justify_%s_text"><string></string><visible>0</visible></rect>' % x for x in ('right', 'left', 'right', 'left'))
        self.inject(self.root, '<rect name="Info"><visible>1</visible><hotrect name="justify_center_hotrect"><visible>0</visible><string></string></hotrect>%s%s</rect>' % (two, self.behind))
        t = [x for x in self.comp('HUDMainMenu/Info').kids if x.name[:8] == 'justify_' and x.tag == 'rect']
        self.first, self.last = (t[1], t[0]), (t[3], t[2])

    def prompt(self, ref, key=None, first=None, last=None):
        """first = (label, number) of the pair made first: weight, on water HP (with Stewie's Tweaks H2O); last: value, on water rads.
        None: not shown, the words of the last thing are still in it"""
        self.under = ref
        self.setuifloat(INFO + 'justify_center_hotrect/visible', 1 if key else 0)
        if key:
            self.setuistring(INFO + 'justify_center_hotrect/string', key)
        for (label, value), p in ((self.first, first), (self.last, last)):
            for t in (label, value):
                t.traits['visible'] = 1.0 if p else 0.0
            if p:
                label.traits['string'], value.traits['string'] = p
        self.ver += 1

    def getcrosshairref(self):
        return self.under

    def isreference(self, r):
        return r.real

    def m_getbaseobject(self, who=None):
        return who

    def m_isloaddoor(self, who=None):
        return 0

    def m_getmerchantcontainer(self, who=None):
        return None

    def getactivatorwatertype(self, base):
        return base.water

    def getcrosshairwater(self):
        return self.under.water if self.under else None

    def m_issneaking(self, who=None):
        return self.sneak

    def getstringsetting(self, name):
        return self.words.get(name.lower(), '')


sim.Sim = Game                                          # (what Stage makes)


# ------------------------------------------------------------------------------------------------ the checks
class Checks(object):
    def __init__(self, loud):
        self.bad, self.n, self.loud = [], 0, loud

    def __call__(self, what, ok, info=''):
        self.n += 1
        if self.loud or not ok and self.loud is None:
            print('%s  %s%s' % ('ok  ' if ok else 'FAIL', what, '   ' + info if info else ''))
        if not ok:
            self.bad.append(what)


NAMES = ('TgtHasRads', 'TgtRads', 'TgtHasH2O', 'TgtH2O', 'TgtHasHeal', 'TgtHeal')


def channels(s):
    return tuple(round(s.getuifloat(H + n), 2) for n in NAMES)


NONE = (0, 0, 0, 0, 0, 0)
RADS, H2O, HP = ('Rads', '14'), ('H2O', '-25'), ('HP', '5')


def numbers(check, mods, script, game=Game):
    """the channels, without a skin: the script of the prompt runs every frame as in the game"""
    s = game(mods)
    f = s.compilescript('FORESKIN\\%s.gek' % script)
    if f is None:
        return check('%s reads' % script, False, s.errors[-1])

    def at(what, right, frames=1, **k):
        if k:
            s.prompt(k.get('ref'), k.get('key', 'Drink'), k.get('first'), k.get('last'))
        for _ in range(frames):
            s.now += 16.7
            s.call(f, [])
        c = channels(s)
        check('%s: %s' % (script, what), c == right, '' if c == right else '%s, not %s' % (c, right))

    at('nothing under the crosshair', NONE, ref=None, key=None)
    at('open water, hardcore: rads and water at once', (1, 14, 1, -25, 0, 0), ref=POOL, first=H2O, last=RADS)
    at('... gone in the same frame as the prompt', NONE, ref=None, key=None)
    for r in (SINK, TOILET, WELL):
        at('%s, hardcore: the same' % r.name, (1, 14, 1, -25, 0, 0), ref=r, first=H2O, last=RADS)
    at('from there to something else at once', NONE, ref=AMMO, key='Take', first=('WG', '0.1'), last=('VAL', '2'))
    at('a switch: no water', NONE, ref=SWITCH, key='Activate')
    at('without hardcore: rads and health', (1, 14, 0, 0, 1, 5), ref=SINK, first=HP, last=RADS)
    at('only rads, an old H2O still in the tile that is not shown', (1, 14, 0, 0, 0, 0), ref=WELL, last=RADS)
    s.first[0].traits['string'], s.first[1].traits['string'] = H2O
    at('... also when that says H2O -25', (1, 14, 0, 0, 0, 0), 15)
    at('only water (another mod hides the other line), the old rads still in its tile', (0, 0, 1, -25, 0, 0), ref=SINK, first=H2O)
    at('only health', (0, 0, 0, 0, 1, 5), ref=WELL, first=HP)
    at('clean water: 0 rads are a number', (1, 0, 1, -40, 0, 0), ref=TOILET, first=('H2O', '-40'), last=('Rads', '0'))
    at('long numbers', (1, 12345, 1, -12345, 0, 0), ref=SINK, first=('H2O', '-12345'), last=('Rads', '12345'))
    at('the prompt has none of these lines', NONE, ref=WELL)
    at('words nobody knows', NONE, ref=SINK, first=('Thirst', '3'), last=('Glow', '4'))
    at('the two pairs the other way round', (1, 14, 1, -25, 0, 0), ref=TOILET, first=RADS, last=H2O)
    s.words = dict(GERMAN)
    at('another language', (1, 14, 1, -25, 0, 0), ref=WELL, first=('Wasser', '-25'), last=('Strahlung', '14'))
    s.words = dict(ENGLISH)
    s.words['sstatsh20abbrev'] = s.words['shitpointsshort'] = ''
    at('a setting that is not there does not fit an empty label', (1, 14, 0, 0, 0, 0), ref=SINK, first=('', '7'), last=RADS)
    s.words = dict(ENGLISH)
    at('a number that changes while you look: within a quarter of a second', (1, 14, 1, -25, 0, 0), ref=POOL, first=H2O, last=RADS)
    s.last[1].traits['string'] = '9'
    s.ver += 1
    at('...', (1, 9, 1, -25, 0, 0), 15)
    # another script hides one of the two lines with SetUIFloat, by the path everybody writes. xNVSE has one list of the paths it knows, for GetUIFloatAlt as well:
    # neither may get the other's tile, whoever asks first (sim.shared)
    for i in 0, 1:
        for ours in 0, 1:
            who = 'another script hides line %d, %s asked first' % (i, 'ours' if ours else 'it')
            at(who + ': both are there', (1, 14, 1, -25, 0, 0), 15, ref=SINK, first=H2O, last=RADS)
            s.inject(s.root, '<rect name="Other"></rect>')                       # (a tile is made: the list is empty)
            if ours:
                at(who + ': both are still there', (1, 14, 1, -25, 0, 0), 15)
            s.setuifloat(INFO + 'justify_left_text:%d/visible' % i, 0)
            it = s.at(INFO + 'justify_left_text:%d/visible' % i)[0]
            check('%s: %s: it hits the line it means' % (script, who), [x[0].traits['visible'] for x in (s.first, s.last)] == [float(x[0] is not it) for x in (s.first, s.last)])
            at(who + ': the other one is left', (1, 14, 0, 0, 0, 0) if it is s.first[0] else (0, 0, 1, -25, 0, 0), 15)
    at('away from it', NONE, ref=None, key=None)
    # the editor: the prompt type picked in its list, nothing under the crosshair
    s.set(SysIsEditing=1, SysShowAll=1, SysPvPrm=11)
    at("the editor's sample of a water prompt, the numbers of its own", (1, 14, 1, -25, 0, 0))
    s.set(SysPvPrm=5)
    at('... and of a door', NONE)
    s.set(SysPvPrm=11)
    at('... water again, then the editor closed', (1, 14, 1, -25, 0, 0))
    s.set(SysIsEditing=0, SysShowAll=0)
    at('...', NONE, 15)
    check('%s: no script errors' % script, not s.errors, str(s.errors[:2]))


class Bare(Game):
    """nothing is made after the two pairs: the commands count the labels the same way then"""
    behind = ''


def alone(check):
    """DxDrink.gek does not compile: its channels stay empty, the rest of the prompt goes on"""
    d = planted(F + 'DxDrink.gek', '		Loop\n', '')
    s = Game([d, R + '/core'])
    f = s.compilescript('FORESKIN\\DxPrompt.gek')
    s.prompt(SINK, 'Drink', H2O, RADS)
    s.call(f, [])
    shutil.rmtree(d)
    got = s.getuifloat(H + 'TgtPrm'), s.getuistring(H + 'TgtPrmName'), s.getuistring(H + 'TgtIcon'), channels(s)
    check('DxDrink.gek does not compile: only the numbers are missing', got == (11, 'Water', 'FORESKIN\\Prompt\\prompt_water.dds', NONE), str(got))


# ---- the skins
class Boxes(draw.Draw):
    """where things are drawn, in pixels of a 2560 x 1440 screen, without drawing them"""

    def quad(self, tex, src, x, y, w, h, rgb, alpha, clip=None, rot=None):
        if w > 0 and h > 0 and alpha > 0:
            self.got.append((x, y, x + w, y + h))

    @staticmethod
    def owner(t):
        while t.parent is not None and t.parent.name != 'HSF_Skin':
            t = t.parent
        return t.name[4:]

    def of(self, name, tag=None):
        self.got = []
        self.frame(np.zeros((1, 1, 3), np.uint8), lambda t: (tag is None or t.tag == tag) and self.owner(t) == name)
        g = self.got
        return (min(b[0] for b in g), min(b[1] for b in g), max(b[2] for b in g), max(b[3] for b in g)) if g else None


# mod, skin, options, is there paper or a plate behind the line, rads and water, rads and health, only rads
SKINS = (('eft', 'EFT', {}, 1, 'RADS %s / H2O %s', 'RADS %s / HP %s', 'RADS %s'),
         ('eft', 'EFT', {'Plates': 0}, 0, 'RADS %s / H2O %s', 'RADS %s / HP %s', 'RADS %s'),
         ('crt', 'CRT', {}, 1, 'RADS %s  H2O %s', 'RADS %s  HP %s', 'RADS %s'),
         ('outlaw', 'Outlaw', {}, 0, 'Rads %s,  H2O %s', 'Rads %s,  HP %s', 'Rads %s'),
         ('outlaw', 'Outlaw', {'PromptAt': 'Thing'}, 0, 'Rads %s,  H2O %s', 'Rads %s,  HP %s', 'Rads %s'))


def line(check, over, spec, pics=None):
    """one skin at water: from the words in the game's prompt to the line on the screen"""
    mod, skin, user, paper, both, heal, only = spec
    who = skin + ''.join(', %s=%s' % x for x in user.items())
    st = Stage(over + [R + '/' + mod, R + '/core'], skin, user=user)
    s = st.s
    s.setgamemainloopcallback(s.compilescript('FORESKIN\\DxPrompt.gek'), 1, 1)
    b = Boxes(s)
    ini = 'FORESKIN/Skins/%s/skin' % skin
    mine = [t.name[4:] for t in s.comp(SK[:-1]).kids if t.name[4:7] in ('Prm', 'Tgt')]
    skinrows = [n for n in mine if n.startswith('Tgt') and s.comp(SK + 'HSF_%s/T' % n)]
    font = {}

    def shown():
        return [n for n in mine if s.getuifloat(SK + 'HSF_%s/visible' % n) and b.of(n)]

    def at(what, ref, first, last, right, key='Drink', kind=6, **k):
        s.prompt(ref, key, first, last)
        named = 1 if ref.real else 0
        st.state(**dict(dict(TgtOn=1, TgtKind=kind, TgtKey='E)', TgtAction=key, TgtHasName=named, TgtName=ref.name if named else ' ', TgtIsItem=0), **k))
        st.settle(8)
        v = shown()
        rows = [n for n in v if n in skinrows]
        t = [s.getuistring(SK + 'HSF_%s/T/string' % n) for n in rows]
        what = '%s: %s' % (who, what)
        if pics:
            at.n += 1
            im = st.draw()
            im.crop((1960, 1090, 2560, 1440) if skin == 'Outlaw' and not user else (980, 690, 1580, 1040)).save('%s/%s_%02d.png' % (pics, (skin + ''.join('_%s' % x for x in user.values())), at.n))
        check(what, t == right, '"%s"%s' % ('" "'.join(t), '' if t == right else ', not %s' % right))
        if len(rows) != 1 or not right:
            return
        n = rows[0]
        x0, y0, x1, y1 = b.of(n, 'text')
        z = (s.getuifloat(SK + 'HSF_%s/T/font' % n), s.getuifloat(SK + 'HSF_%s/T/zoom' % n))
        font.setdefault('is', z)
        check(what + ', the letters keep their size', z == font['is'] and all(s.getinistring('%s:%s' % (n, a), ini) == s.getinistring('%s:%s' % (n.replace(n.rstrip('T')[3:], 'Lock', 1), a), ini) for a in ('Font', 'Size')),
              'font %g at %g percent' % z)
        check(what + ', on the screen', x0 >= 0 and x1 <= 2560 and y0 >= 0 and y1 <= 1440, '%.0f - %.0f' % (x0, x1))
        if paper:
            p = b.of(n, 'image')
            check(what + ', inside its panel', p is not None and p[0] <= x0 - 3 and p[2] >= x1 + 3 and p[1] <= y0 and p[3] >= y1, 'letters %.0f - %.0f, panel %s' % (x0, x1, p and '%.0f - %.0f' % (p[0], p[2])))
        me = b.of(n)
        rest = {o: b.of(o) for o in v if o != n and o != 'PrmBlotT'}
        hit = [o for o, r in rest.items() if me[0] < r[2] and r[0] < me[2] and me[1] < r[3] and r[1] < me[3]]
        check(what + ', covers nothing', not hit, ' '.join(hit))
        gap = min(max(r[1] - me[3], me[1] - r[3]) for r in rest.values())
        check(what + ', no hole between', gap < 20, '%.0f pixels to the next part' % gap)
    at.n = 0

    if not {'TgtRads', 'TgtH2O', 'TgtHeal'} <= {n[5:] for n in s.root.traits if n.startswith('_HSF+')}:
        return check('%s: the channels are there' % who, False)
    at('a sink', SINK, H2O, RADS, [both % (14, -25)])
    at('open water', POOL, H2O, RADS, [both % (14, -25)])
    at('a sink, no hardcore', SINK, HP, RADS, [heal % (14, 5)])
    at('a sink, only rads', TOILET, None, RADS, [only % 14])
    at('open water, only rads', POOL, None, RADS, [only % 14])
    at('clean water', WELL, ('H2O', '-40'), ('Rads', '0'), [both % (0, -40)])
    at('long numbers', SINK, ('H2O', '-12345'), ('Rads', '12345'), [both % (12345, -12345)])
    at('long numbers, open water', POOL, ('H2O', '-12345'), ('Rads', '12345'), [both % (12345, -12345)])
    at('a prompt without these lines', WELL, None, None, [])
    at('a switch', SWITCH, None, None, [], key='Activate')
    at('a round of ammo', AMMO, ('WG', '0.1'), ('VAL', '2'), {'EFT': ['VAL/WG 20.0'], 'CRT': ['VAL 2  WG 0.1'], 'Outlaw': ['Worth $2,  0.1 lb']}[skin], key='Take', kind=1, TgtIsItem=1, TgtValue=2, TgtWeight=.1, TgtVW=20)
    said = [x for x in s.log if any(x.startswith('[%s]' % n) for n in mine) and 'IfSetting' not in x and ', Fit mode ' not in x]
    check('%s: nothing to complain about' % who, not s.errors and not said, str((s.errors + said)[:2]))


def vanilla(check, over):
    st = Stage(over + [R + '/core'], 'Vanilla')
    st.s.setgamemainloopcallback(st.s.compilescript('FORESKIN\\DxPrompt.gek'), 1, 1)
    st.s.prompt(SINK, 'Drink', H2O, RADS)
    st.state(TgtOn=1, TgtKind=6, TgtKey='E)', TgtAction='Drink', TgtHasName=1, TgtName='Sink')
    st.settle(8)
    b = Boxes(st.s)
    v = [t.name[4:] for t in st.s.comp(SK[:-1]).kids if t.name[4:7] in ('Prm', 'Tgt') and b.of(t.name[4:], 'text')]
    check('Vanilla: the game shows it itself, no words of ours', not v and not st.s.errors, ' '.join(v))


# ------------------------------------------------------------------------------------------------ faults
F = 'core/NVSE/user_defined_functions/FORESKIN/'
EFT, CRT, OUT = ('%s/config/FORESKIN/Skins/%s/skin.ini' % x for x in (('eft', 'EFT'), ('crt', 'CRT'), ('outlaw', 'Outlaw')))
# what is wrong, file, text or (section, key), another text or value, where it shows: a script or a line of SKINS
FAULTS = (
    ('the words of a line that is not shown count', F + 'DxDrink.gek', 'If Eval fHSFV > 0 && (Sv_Length sHSFLab) > 0', 'If Eval (Sv_Length sHSFLab) > 0', 'DxPrompt'),
    ('visible is read from the other end of the two lines', F + 'DxDrink.gek', 'GetUIFloatAlt (', 'GetUIFloat (', 'DxPrompt'),
    ('the path everybody writes: whoever asks first decides', F + 'DxDrink.gek', 'justify_left_text:0%.0f/', 'justify_left_text:%.0f/', 'DxPrompt'),
    ('an empty label is a setting that is not there', F + 'DxDrink.gek', 'If Eval fHSFV > 0 && (Sv_Length sHSFLab) > 0', 'If fHSFV > 0', 'DxPrompt'),
    ('the first pair is always the rads', F + 'DxDrink.gek', 'If Eval sHSFLab == sHSFR', 'If iHSFK == 0', 'DxPrompt'),
    ('the number of the other pair', F + 'DxDrink.gek', 'justify_right_text:%.0f/string" iHSFK', 'justify_right_text:%.0f/string" (1 - iHSFK)', 'DxPrompt'),
    ('only the first pair is read', F + 'DxDrink.gek', 'While iHSFK < 2', 'While iHSFK < 1', 'DxPrompt'),
    ('English words', F + 'DxDrink.gek', 'Let sHSFR := GetStringSetting "sHUDRads"', 'Let sHSFR := "Rads"', 'DxPrompt'),
    ('health is taken for water', F + 'DxDrink.gek', 'Let iHSFHasH := 1', 'Let iHSFHasW := 1', 'DxPrompt'),
    ('no sample in the editor', F + 'DxDrink.gek', 'If iHSFTy == 11 && iHSFSmp == 1', 'If iHSFTy == 99', 'DxPrompt'),
    ('the numbers stay when you look away', F + 'DxPrompt.gek', 'If iHSFT == 11 || fHSFC == 11', 'If iHSFT == 11', 'DxPrompt'),
    ('... and in the simpler script', F + 'DxPromptAlt.gek', 'If iHSFT == 11 || fHSFC == 11', 'If iHSFT == 11', 'DxPromptAlt'),
    ('open water only', F + 'DxPrompt.gek', 'If iHSFT == 11 || fHSFC == 11', 'If (iHSFT == 11 && iHSFReal == 0) || fHSFC == 11', 'DxPrompt'),
    ('sinks, toilets and wells only', F + 'DxPrompt.gek', 'If iHSFT == 11 || fHSFC == 11', 'If (iHSFT == 11 && iHSFReal == 1) || fHSFC == 11', 'DxPrompt'),
    ('a channel that is not declared', 'core/menus/prefabs/FORESKIN/Channels.xml', '<_HSF+TgtH2O> 0 </_HSF+TgtH2O>\n', '', 'DxPrompt'),
    ('EFT: the line with rads alone shows as well', EFT, ('TgtDrinkRads', 'ShowWhen'), 'TgtOn & TgtHasRads', 0),
    ('EFT: open water keeps the place of a name free', EFT, ('TgtDrink', 'Y'), 'TgtPromptY - 14.6', 0),
    ('EFT: the line lies on the name', EFT, ('TgtDrink', 'Y'), 'TgtPromptY - 35.6', 0),
    ('EFT: smaller letters', EFT, ('TgtDrink', 'Size'), '12', 0),
    ('EFT: long numbers shrink', EFT, ('TgtDrink', 'Shadow'), '1\nMaxWidth=170\nFit=Shrink', 0),
    ('EFT: no plate', EFT, ('TgtDrinkHP', 'Plate'), '20,22,24,0', 0),
    ('EFT, no plates: the line lies on the name', EFT, ('TgtDrinkRads', 'Y'), 'TgtPromptY - 35.6', 1),
    ('CRT: no line without hardcore', CRT, ('TgtDrinkHP', 'ShowWhen'), 'TgtOn & TgtHasHeal & TgtHasH2O', 2),
    ('CRT: the paper is too narrow', CRT, ('TgtDrink', 'PlatePadX'), '-3', 2),
    ('CRT: another word', CRT, ('TgtDrink', 'Text'), 'RAD {TgtRads}  H2O {TgtH2O}', 2),
    ('Outlaw: open water keeps the place of a name free', OUT, ('TgtDrink', 'Y'), '-176 - 5.49', 3),
    ('Outlaw: a line of the corner is missing', OUT, ('TgtDrinkRads', 'IfSetting'), 'Options:PromptAt=Thing', 3),
    ('Outlaw: rads and health swapped', OUT, ('TgtDrinkHPT', 'Text'), 'Rads {TgtHeal},  HP {TgtRads}', 4),
    ('Outlaw: the line under the thing lies on the name', OUT, ('TgtDrinkT', 'Y'), 'TgtPromptY - 75.2', 4))


def planted(rel, old, new):
    """a mod folder with this one file changed"""
    b = open(os.path.join(R, rel), encoding='latin-1', newline='').read()
    if isinstance(old, tuple):
        m = re.search(r'(\n\[%s\]\r?\n(?:(?!\[).*\n)*?%s=)(.*?)(\r?\n)' % old, b)
        old, new = m.group(0), m.group(1) + new.replace('\n', m.group(3)) + m.group(3)
    else:
        old, new = (x.replace('\n', '\r\n') if '\r\n' in b else x for x in (old, new))
    if b.count(old) != 1:
        raise SystemExit('%s: %d times in %s' % (old, b.count(old), rel))
    d = tempfile.mkdtemp()
    p = os.path.join(d, rel.split('/', 1)[1])
    os.makedirs(os.path.dirname(p))
    open(p, 'w', encoding='latin-1', newline='').write(b.replace(old, new))
    return d


if __name__ == '__main__':
    if PICS:
        os.makedirs(PICS, exist_ok=True)
    c = Checks(True)
    for script in ('DxPrompt', 'DxPromptAlt'):
        numbers(c, [R + '/core'], script)
        numbers(c, [R + '/core'], script, Bare)
    alone(c)
    for x in SKINS:
        line(c, [], x, PICS)
    vanilla(c, [])
    print('%d checks, %s' % (c.n, 'all fine' if not c.bad else '%d wrong' % len(c.bad)))
    miss = 0
    for what, rel, old, new, where in FAULTS:
        d = planted(rel, old, new)
        q = Checks(False)
        try:
            if isinstance(where, str):
                numbers(q, [d, R + '/core'], where)
            else:
                line(q, [d], SKINS[where])
        except sim.GekError as e:
            q('breaks off: %s' % e, False)
        shutil.rmtree(d)
        miss += not q.bad
        print('%s  planted: %s   %s' % ('ok  ' if q.bad else 'FAIL', what, 'found by %d of %d, first "%s"' % (len(q.bad), q.n, q.bad[0]) if q.bad else 'nobody noticed'))
    print('%d faults planted, %s' % (len(FAULTS), 'each found' if not miss else '%d not found' % miss))
    sys.exit(1 if c.bad or miss else 0)
