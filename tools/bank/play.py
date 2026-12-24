"""Plays B.A.N.K.'s own scripts outside the game: opens a trade, moves the cursor, drags, types, deals, leaves.

    python3 tools/bank/play.py            every check, exit code 1 when one fails

The scripts (bank/NVSE/user_defined_functions/BANK) run in tools/hudsim's reader with the real Frame.xml. BANK.dll is a
stand-in written here (class Dll): it answers the BANK: events as editor/bank/bank.cpp does, on made-up goods. The real
DLL has its own test (editor/test/bank.sh). What the game does with it all is NOT tested here."""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'tools', 'hudsim'))
import gek          # noqa: E402
import sim          # noqa: E402
from gek import GekError, num          # noqa: E402

gek.WORDS['getcursorpos'] = 0


class Compiler(gek.Compiler):
    def __init__(self, name, text, commands):
        # Sv_Erase changes its string in place
        gek.Compiler.__init__(self, name, re.sub(r'(?mi)^(\s*)Sv_Erase (\w+)', r'\1Let \2 := Sv_Erase \2', text), commands)


sim.gek = type('gek', (), dict(vars(gek), Compiler=Compiler, text=staticmethod(gek.text)))
B = 'BarterMenu/BANK/'


class Form:
    def __init__(self, fid, edid, name, kind=31, weight=1.0):
        self.fid, self.edid, self.name, self.kind, self.weight = fid, edid, name, kind, weight

    def __str__(self):
        return self.name


class Dll:
    """BANK.dll: goods as [form, value, count, filter] of side 1 (trader) and 2 (player)"""

    def __init__(self, game, trader, player, caps, bm=1.5, sm=0.5):
        self.g, self.goods, self.caps, self.mult = game, {1: trader, 2: player}, caps, {1: bm, 2: sm}
        self.typing, self.text, self.keys, self.enter, self.esc, self.new = 0, '', 0, 0, 0, 0
        self.rows, self.deal, self.deals, self.rest, self.say = [], [], [], [], None

    def f(self, k, v=None):
        t = self.g.barter.by['bank'].traits
        if v is None:
            return float(t.get(k, 0))
        t[k] = float(v) if not isinstance(v, str) else v
        self.g.ver += 1

    def event(self, name):
        getattr(self, name.split(':')[1].lower())()

    def open(self):
        for k in '_fr _esc _new _tyn _tye _to _ss _sf _sn _ri _rm _ro _rc _rv _rp _fh _fl _dop _dt _dok _lc'.split():
            self.f(k, 0)
        for k in ('_tq', '_sq'):
            self.f(k, ' ')
        self.f('_disc', 0), self.f('_bm', self.mult[1]), self.f('_sm', self.mult[2])
        self.money()
        self.f('_bk', 1)

    def money(self):
        self.f('_pc', self.caps[0]), self.f('_tc', self.caps[1])

    def frame(self):
        if not (self.keys or self.enter or self.esc or self.new):
            return
        self.f('_fr', 1), self.f('_new', self.new), self.f('_esc', self.esc), self.f('_tyn', self.keys), self.f('_tye', self.enter)
        if self.keys:
            self.f('_tq', self.text or ' ')
        self.keys = self.enter = self.esc = self.new = 0

    def type(self):
        self.typing = self.f('_to') == 1
        self.text = self.g.barter.by['bank'].traits['_tq'].strip() if self.typing else ''

    def press(self, s):
        """typed letters, '<' = Backspace, '~' = Enter"""
        if not self.typing:
            return
        for c in s:
            if c == '~':
                self.enter = 1
            else:
                self.text = self.text[:-1] if c == '<' else self.text + c
                self.keys += 1

    def price(self, side, v):
        return max(math.floor(v * self.mult[side] * 10 + 0.5) / 10, 0)

    def stock(self):
        side, flt = int(self.f('_ss')), int(self.f('_sf'))
        q = self.g.barter.by['bank'].traits['_sq'].strip().lower()
        self.side = side
        self.rows = [r for r in self.goods[side] if r[2] > 0 and (flt == 0 or r[3] == flt) and q in r[0].name.lower()]
        self.f('_sn', len(self.rows))

    def row(self):
        r = self.rows[int(self.f('_ri'))]
        self.f('_rm', r[0].fid >> 24), self.f('_ro', r[0].fid & 0xFFFFFF)
        self.f('_rc', r[2]), self.f('_rv', r[1]), self.f('_rp', self.price(self.side, r[1]))

    def source(self):
        self.f('_rm', 0), self.f('_ro', 0x99)

    def form_in(self):
        return int(self.f('_fh')) << 16 | int(self.f('_fl'))

    def deal_(self):
        op = int(self.f('_dop'))
        if op == 0:
            self.deal = []
        elif op == 1:
            self.deal.append((int(self.f('_ss')), self.form_in(), round(self.f('_rv'), 3), int(self.f('_rc'))))
        elif op == 2:
            total = int(self.f('_dt'))
            ok = self.say or (2 if self.caps[0] + total < 0 else 3 if total > self.caps[1] else 1)
            got = []
            for side, fid, v, n in self.deal:
                r = next((r for r in self.goods[side] if r[0].fid == fid and abs(r[1] - v) < 0.01), None)
                if r is None or r[2] < n:
                    ok = 4
                got.append(r)
            self.f('_dok', ok)
            if ok == 1:
                for (side, fid, v, n), r in zip(self.deal, got):
                    r[2] -= n
                    o = next((x for x in self.goods[3 - side] if x[0] is r[0] and x[1] == r[1]), None)
                    if o:
                        o[2] += n
                    else:
                        self.goods[3 - side].append([r[0], r[1], n, r[3]])
                self.caps = [self.caps[0] + total, self.caps[1] - total]
                self.deals.append((total, self.deal))
                self.money()
        else:
            self.f('_rc', 0)
            if self.rest:
                fid, n, left = self.rest.pop()
                self.f('_rm', fid >> 24), self.f('_ro', fid & 0xFFFFFF), self.f('_rc', n), self.f('_lc', left)


class Game(sim.Sim):
    def __init__(self, trader, player, caps, ini=None):
        sim.Sim.__init__(self, [os.path.join(REPO, 'bank'), os.path.join(REPO, 'core')], skin='Vanilla', ini=ini)
        self.cmds.update(EXTRA)
        self.byid = {r[0].fid: r[0] for r in trader + player}
        self.merchant = Form(0x99, 'Chet', 'Chet', 42)
        self.byid[0x99] = self.merchant
        self.dll = Dll(self, trader, player, caps)
        self.dll_there = 1
        self.mode, self.cur, self.down, self.off = 1053, [0, 0], set(), set()
        self.left, self.moved, self.sounds = 0, [], []
        self.barter = None
        self.fn['bank/snd.gek'] = lambda h, a: self.sounds.append(int(a[0]))
        self.fn['bank/itemcat.gek'] = lambda h, a: 0
        self.fn['bank/isp3d.gek'] = lambda h, a: 0                    # the 3D model: the game's own nodes

    # ---- the menu
    def open(self):
        self.barter = sim.Tile('menu', 'BarterMenu', None, 0)
        self.barter.traits.update(x=0.0, y=0.0, visible=1.0)
        self.extra.update({('screen', 'width'): sim.W_UNITS, ('screen', 'height'): 960.0})
        parts = 'BM_MainRect BM_Background BM_Items_FocusRect BM_Container_FocusRect BM_ItemsRect BM_ContainerRect BM_CapsFlow BM_ItemIcon BM_ItemData ' \
                'BM_BottomBracket BM_list_template_container'
        t = ''.join('<rect name="%s"><visible>1</visible></rect>' % p for p in parts.split())
        self.inject(self.barter, '<rect name="NOGLOW_BRANCH"><visible>1</visible>%s<rect name="BM_ButtonRect"><visible>1</visible>'
                    '<rect name="BM_ButtonX"><visible>1</visible></rect><rect name="BM_ButtonB"><visible>1</visible></rect></rect></rect>' % t)
        x = open(self.find('menus/prefabs/BANK/Frame.xml'), encoding='utf-8').read()
        self.inject(self.barter, re.sub(r'<!--.*?-->', '', x, flags=re.S))
        self.call(self.compilescript('BANK\\Open.gek'), [1053])
        self.tick(16, 8)

    def at(self, path):
        if not path.lower().startswith('bartermenu/'):
            return sim.Sim.at(self, path)
        t = self.barter
        p = path.split('/')
        for n in p[1:-1]:
            t = t.by.get(n.lower()) if t else None
        return (t, p[-1]) if t else (None, None)

    def comp(self, path):
        if not path.lower().startswith('bartermenu'):
            return sim.Sim.comp(self, path)
        t = self.barter
        for n in path.split('/')[1:]:
            t = t.by.get(n.lower()) if t else None
        return t

    def num(self, k):
        return self.getuifloat(B + k)

    def str(self, k):
        return self.getuistring(B + k)

    # ---- the player's hands (B.A.N.K. units, as *BkLy has them)
    def ly(self, i):
        return self.m_auxvargetflt('*BkLy', i)

    def go(self, x, y, frames=2):
        self.cur = [(x + self.num('_ox')) * 1.5, (y + self.num('_oy')) * 1.5]
        self.tick(16, frames)

    def key(self, k, frames=2):
        self.down.add(k)
        self.tick(16, frames)
        self.down.discard(k)
        self.tick(16, frames)

    def click(self, x, y):
        self.go(x, y)
        self.key(256)

    def zone(self, i):
        return self.ly(i) + self.ly(i + 2) / 2, self.ly(i + 1) + self.ly(i + 3) / 2

    def cell(self, side, name):
        """where a thing lies on a grid"""
        a = {1: '*BkT', 2: '*BkS'}[side]
        o = {1: 37, 2: 40}[side]
        for i, f in enumerate(self.aux.get(a.lower() + 'b', [])):
            if f and f.name == name:
                c = self.ly(o + 2)
                return self.ly(o) + (self.m_auxvargetflt(a + 'X', i) + .5) * c, self.ly(o + 1) + (self.m_auxvargetflt(a + 'Y', i) + .5) * c
        raise AssertionError('%s is not on side %d' % (name, side))

    def drag(self, a, b):
        self.go(*a)
        self.down.add(256)
        self.tick(16, 2)
        self.go((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        self.go(*b)
        self.down.discard(256)
        self.tick(16, 2)

    def bad(self):
        # (hiding these two works in the game, Frame.xml gives them no <visible> of their own)
        return [e for e in self.errors if '/DlT/visible' not in e and '/InfHint/visible' not in e] + [x for x in self.log if x.startswith('(sim)')]

    # ---- commands
    def ids(self, f, a):
        a, i = list(a), 0
        for m in gek.FMT.finditer(f):
            if m.group(1) in '%qr':
                continue
            if m.group(1).lower() == 'i':
                if not isinstance(a[i], (Form, str)) or a[i] in ('player', 'playerref'):
                    raise GekError('%%i got %r' % (a[i],))
                a[i] = '%08X' % a[i].fid
            i += 1
        return a

    def sv_construct(self, f, *a):
        return gek.fmt(f, self.ids(f, a))

    def writestringtofile(self, path, app, f, *a):
        return sim.Sim.writestringtofile(self, path, app, f, *self.ids(f, a))

    def tonumber(self, s, hexa=0):
        return int(s, 16) if hexa else sim.Sim.tonumber(self, s)

    def dispatcheventalt(self, name, *a):
        if self.dll_there and name.lower().startswith('bank:'):
            if name == 'BANK:Deal':
                self.dll.deal_()
            else:
                self.dll.event(name)
        return 1

    def iskeypressed(self, k, how=1):
        return 1 if int(k) in self.down else 0

    def getcursorpos(self, axis):
        return self.cur[0 if axis == 'x' else 1]

    def getactivemenumode(self):
        return self.mode

    def getnumericinisetting(self, n):
        return {'isize w:display': 2560, 'isize h:display': 1440}[n.lower()]

    def iskeydisabled(self, k):
        return 1 if int(k) in self.off else 0

    def disablekey(self, k, *_):
        self.off.add(int(k))
        return 1

    def enablekey(self, k, *_):
        self.off.discard(int(k))
        return 1

    def clickmenubutton(self, p):
        assert self.comp(p) is not None
        self.left += 1
        return 1

    def buildref(self, m, i):
        return self.byid.get(int(m) << 24 | int(i))

    def getmenutargetref(self, *_):
        return self.merchant

    def geteditorid(self, f):
        return f.edid

    def getweight(self, f):
        return f.weight

    def gettype(self, f):
        return f.kind

    def m_getbaseobject(self, who=None):
        return who if isinstance(who, Form) else self.merchant

    def m_getallitemrefs(self, *a, who=None):
        return gek.Arr('array')

    def m_setrefcount(self, n, who=None):
        self.moved.append(('left', who.name, n))
        return 1

    def m_additem(self, f, n, *a, who=None):
        self.moved.append(('got', f.name, n))
        return 1

    def m_getactorvalue(self, a, who=None):
        return 100.0

    def getpluginversion(self, n):
        return {'foreskin': 3, 'bank': 2}[n.lower()]

    def messageex(self, f, *a):
        self.console.append(f)
        return 1

    def setonmenuopeneventhandler(self, *a):
        return 1

    setonmenucloseeventhandler = setonmenuopeneventhandler

    # JIP: no index = the whole array goes; an array only grows by one at its end
    def m_auxvarerase(self, name, i=None, who=None):
        if i is None:
            self.aux.pop(name.lower(), None)
            return 1
        return sim.Sim.m_auxvarerase(self, name, i)

    def m_auxvarsetflt(self, name, x, i=0, who=None):
        if int(i) > len(self.aux.get(name.lower(), [])):
            if x != 0:                       # (a dropped 0 reads as 0 all the same)
                raise GekError('AuxVar %s[%d] set with %d in it: JIP drops that' % (name, i, len(self.aux.get(name.lower(), []))))
            return 0
        return sim.Sim.m_auxvarsetflt(self, name, x, i)

    m_auxvarsetstr = m_auxvarsetflt
    m_auxvarsetref = m_auxvarsetflt

    def sv_erase(self, s, at=0, n=None):
        at = int(at)
        return s[:at] + (s[at + int(n):] if n is not None else '')

    def sv_substring(self, s, at, n=None):
        return s[int(at):] if n is None else s[int(at):int(at) + int(n)]

    def geticonpath(self, f):
        return 'Interface\\Icons\\x.dds'

    def getbipediconpath(self, n, f):
        return 'Interface\\Icons\\x.dds'

    def text0(self, *a, **k):
        return ''

    def getvalue(self, f):
        return 1

    def zero(self, *a, **k):
        return 0


EXTRA = dict(getcursorpos=(1, 1), getactivemenumode=(0, 0), getnumericinisetting=(1, 1), iskeydisabled=(1, 1), disablekey=(1, 2), enablekey=(1, 2),
             clickmenubutton=(1, 1), buildref=(2, 2), getmenutargetref=(1, 1), getweight=(1, 1), m_getbaseobject=(0, 0), m_getallitemrefs=(0, 4),
             m_setrefcount=(1, 1), m_additem=(2, 3), getpluginversion=(1, 1), messageex=(1, 9), setonmenuopeneventhandler=(3, 3),
             setonmenucloseeventhandler=(3, 3), getvalue=(1, 1), sv_substring=(2, 3), sv_erase=(1, 3),
             geticonpath=(1, 1), getbipediconpath=(2, 2))
gek.WORDS['m_getactorvalue'] = 0
EXTRA['m_getactorvalue'] = (1, 1)
for n, a in dict(getweaponammo=1, listgetnthform=2, getattackdamage=1, getarmorar=1, getarmordt=1, getac=1, gethealth=1, getflagslow=1, getequipmentslotsmask=1,
                 getsourcemodindex=1, getaddictionchance=1, asciitochar=1,
                 m_getcalculateditemvalue=0, m_getcalculatedweapondamage=0, m_getcalculatedweapondps=0, m_getarmoreffectivedr=0,
                 m_getarmoreffectivedt=0, m_getitemrefcurrenthealth=1).items():
    EXTRA[n] = (a, a)
    setattr(Game, n, Game.zero)
for n in ('getformdescription', 'getmodname', 'm_getitemeffectstring'):
    EXTRA[n] = (0 if n[1] == '_' else 1,) * 2
    setattr(Game, n, Game.text0)


# ------------------------------------------------------------------------------------------------ the checks
def goods():
    g = Form(0x000E3778, 'Weap10mm', '10mm Pistol', 40)
    r = Form(0x000421C, 'Ammo10mm', '10mm Round', 85, 0.0)
    s = Form(0x00015169, 'Stimpak', 'Stimpak', 47)
    j = Form(0x0100ABCD, 'WarHelmet', 'Combat Helmet', 24)
    w = Form(0x00004322, 'BottleWhiskey', 'Whiskey', 47)
    b = Form(0x00004323, 'Bobby', 'Bobby Pin', 31, 0.0)
    return [[g, 100.0, 1, 1], [g, 41.0, 1, 1], [r, 1.0, 200, 2], [s, 25.0, 5, 4], [j, 30.0, 1, 3]], [[w, 10.0, 7, 4], [b, 1.0, 13, 5], [s, 25.0, 3, 4]]


class Check:
    def __init__(self):
        self.n, self.bad = 0, 0

    def __call__(self, what, got, want):
        self.n += 1
        if got != want:
            self.bad += 1
            print('BAD  %s: %r, not %r' % (what, got, want))


def start(caps=(1000, 500), **k):
    t, p = goods()
    g = Game(t, p, list(caps), **k)
    g.call(g.compilescript('BANK\\Boot.gek'), [])
    g.open()
    return g


def rows(g):
    return [(f.name, int(c), int(s)) for f, c, s in zip(g.aux.get('*bkdb', []), g.aux.get('*bkdc', []), g.aux.get('*bkdsd', []))]


def main():
    ok = Check()
    deal = lambda g: g.zone(33)
    buy, sell, dealb, leave, clear, box = 0, 4, 12, 16, 8, 20

    # ---- opened: both lists, caps, prices
    g = start()
    ok('shown', g.num('visible'), 1.0)
    ok('trader rows', g.num('T/_cnt'), 5.0)
    ok('player rows', g.num('S/_cnt'), 3.0)
    ok('title', g.str('Ttl/string'), 'Chet   -   TRADER CAPS 500   -   YOUR CAPS 1000   -   DISCOUNT 0')
    ok('prices', sorted(g.aux['*bktp']), [1.5, 37.5, 45.0, 61.5, 150.0])

    # ---- a deal both ways
    g.drag(g.cell(1, 'Combat Helmet'), deal(g))
    ok('one bought', rows(g), [('Combat Helmet', 1, 1)])
    ok('pay', g.str('DlSum/string'), 'YOU PAY  45')
    g.click(*g.zone(sell))
    ok('SELL keeps the deal', rows(g), [('Combat Helmet', 1, 1)])
    g.drag(g.cell(2, 'Whiskey'), deal(g))
    ok('and one sold', rows(g), [('Combat Helmet', 1, 1), ('Whiskey', 7, 2)])
    ok('10 less', g.str('DlSum/string'), 'YOU PAY  10')
    ok('signs', (g.str('D/C0/P/string'), g.str('D/C1/P/string')), ('-45', '+5'))
    g.drag(g.cell(2, 'Bobby Pin'), deal(g))                    # 13 at 0.5: 6.5 -> pay 3.5, the game takes 4
    ok('a purchase rounds up', (g.num('_dt'), g.str('DlSum/string')), (-4.0, 'YOU PAY  4'))
    g.click(*g.zone(dealb))
    ok('the deal', g.dll.deals, [(-4, [(1, 0x0100ABCD, 30.0, 1), (2, 0x4322, 10.0, 7), (2, 0x4323, 1.0, 13)])])
    ok('deal grid empty', (rows(g), g.num('_dn'), g.str('Info/string')), ([], 0.0, 'DEAL done'))
    ok('lists anew', (g.num('T/_cnt'), g.num('S/_cnt')), (6.0, 2.0))
    ok('caps', g.str('Ttl/string'), 'Chet   -   TRADER CAPS 504   -   YOUR CAPS 996   -   DISCOUNT 0')

    # ---- a sale alone, rounded down; the same thing on both sides; taken out again
    g = start()
    g.click(*g.zone(sell))
    g.drag(g.cell(2, 'Bobby Pin'), deal(g))
    ok('a sale rounds down', (g.num('_dt'), g.str('DlSum/string')), (6.0, 'YOU RECEIVE  6'))
    g.drag(g.cell(2, 'Stimpak'), deal(g))
    g.click(*g.zone(buy))
    g.drag(g.cell(1, 'Stimpak'), deal(g))
    ok('the same thing both ways', rows(g), [('Bobby Pin', 13, 2), ('Stimpak', 3, 2), ('Stimpak', 5, 1)])
    c = g.ly(45)
    g.drag((g.ly(43) + c * 1.5, g.ly(44) + c * .5), g.zone(29))
    ok('dragged out', rows(g), [('Bobby Pin', 13, 2), ('Stimpak', 5, 1)])
    ok('total follows', g.num('_dt'), -181.0)
    g.click(*g.zone(clear))
    ok('cleared', (rows(g), g.num('_dt')), ([], 0.0))
    g.key(57)
    ok('an empty deal is refused', (g.dll.deals, g.sounds[-1]), ([], 5))

    # ---- refusals: nothing is lost
    g = start(caps=(10, 500))
    g.drag(g.cell(1, 'Stimpak'), deal(g))
    ok('warned', g.str('DlWarn/string'), 'NOT ENOUGH CAPS')
    g.key(57)
    ok('too few caps', (g.str('Info/string'), rows(g), g.dll.deals), ('DEAL refused - not enough caps', [('Stimpak', 5, 1)], []))
    g = start(caps=(10, 20))
    g.click(*g.zone(sell))
    g.drag(g.cell(2, 'Stimpak'), deal(g))
    ok('warned too', g.str('DlWarn/string'), 'THE TRADER HAS NOT ENOUGH CAPS')
    g.key(57)
    ok('trader too poor', g.str('Info/string'), 'DEAL refused - the trader can only pay 20 caps')
    g.dll.caps[1] = 500
    for no, text in ((4, 'something in it is not there any more, take it out'), (5, 'the trader does not take one of these things'), (6, 'try again in a moment')):
        g.dll.say = no
        g.key(57)
        ok('refusal %d' % no, g.str('Info/string'), 'DEAL refused - ' + text)
    g.dll.say = None
    g.dll.rest = [(0x15169, 2, 3), (0x421C, 5, 1)]
    g.key(57)
    ok('piles on a shelf', g.moved, [('left', '10mm Round', 1), ('got', '10mm Round', 5), ('left', 'Stimpak', 3), ('got', 'Stimpak', 2)])

    # ---- the search box, Esc step by step, keys given back
    g = start()
    g.click(*g.zone(box))
    ok('typing', (g.dll.typing, len(g.off) > 50), (True, True))
    g.dll.press('whx<i')
    g.tick(16, 20)
    ok('found', (g.aux['*bkq'][0], g.num('S/_cnt'), g.str('StQt/string')), ('whi', 1.0, 'whi_'))
    g.key(57)
    ok('Space does not deal while typing', g.sounds.count(5), 0)
    g.dll.press('s~')
    g.tick(16, 20)
    ok('Enter', (g.aux['*bkq'][0], g.dll.typing, g.str('StQt/string'), sorted(g.off)), ('whis', False, 'whis', [57]))
    g.click(*g.zone(box))
    g.dll.esc = 1
    g.tick(16, 3)
    ok('Esc leaves the box first', (g.dll.typing, g.left, g.num('visible')), (False, 0, 1.0))
    g.dll.esc = 1
    g.tick(16, 5)
    ok('then the trade, once', (g.left, sorted(g.off)), (1, []))
    g.dll.esc = 1
    g.tick(16, 5)
    ok('never twice', g.left, 1)
    g.barter = sim.Tile('menu', 'BarterMenu', None, 0)
    g.tick(16, 3)
    ok('the scripts stop', len(g.loops), 0)

    # ---- Esc: a drag, the item menu, the amount picker, INSPECT
    g = start()
    a = g.cell(1, '10mm Round')
    g.go(*a)
    g.down.add(256)
    g.tick(16, 2)
    g.go(a[0] + 80, a[1])
    ok('dragging', g.num('_dg'), 2.0)
    g.dll.esc = 1
    g.tick(16, 1)
    ok('Esc drops it', (g.num('_dg'), g.num('Gh/visible'), g.left), (0.0, 0.0, 0))
    g.down.clear()
    g.tick(16, 2)
    ok('nothing in the deal', rows(g), [])
    g.go(*a)
    g.key(257)
    ok('item menu', g.num('_cx') > 0, True)
    g.dll.esc = 1
    g.tick(16, 2)
    ok('Esc closes it', (g.num('_cx'), g.left), (0.0, 0))
    g.click(*g.zone(leave))
    g.tick(16, 3)
    ok('LEAVE', g.left, 1)

    # ---- a part of a stack: the amount picker, from the grid and from the deal
    def row(g, i):
        g.click(g.num('Ctx/x') + 40, g.num('Ctx/y') + 1 + 19 * i + 9)
    g = start()
    a = g.cell(1, '10mm Round')
    g.go(*a)
    g.key(257)
    row(g, 1)
    ok('picker', g.num('_cx'), 2.0)
    for k in (3, 6, 28):
        g.key(k)
    ok('25 of 200', (rows(g), g.num('_cx'), g.num('_dt'), g.str('DlSum/string')), ([('10mm Round', 25, 1)], 0.0, -38.0, 'YOU PAY  38'))
    g.go(g.ly(43) + 20, g.ly(44) + 20)
    g.key(257)
    row(g, 0)
    for k in (2, 11, 28):
        g.key(k)
    ok('changed to 10', (rows(g), g.num('_dt')), ([('10mm Round', 10, 1)], -15.0))
    g.go(*a)
    g.key(257)
    row(g, 1)
    g.dll.esc = 1
    g.tick(16, 2)
    ok('Esc closes the picker only', (g.num('_cx'), g.left, rows(g)), (0.0, 0, [('10mm Round', 10, 1)]))
    ok('keys back', sorted(g.off), [57])
    g.go(g.ly(43) + 20, g.ly(44) + 20)
    g.key(257)
    row(g, 1)
    ok('REMOVE', (rows(g), g.num('_dt')), ([], 0.0))

    # ---- the game builds its lists again
    g = start()
    g.drag(g.cell(1, 'Combat Helmet'), deal(g))
    g.dll.goods[1].append([Form(0xFF000801, '', 'Mug', 31), 2.0, 3, 5])
    g.byid[0xFF000801] = g.dll.goods[1][-1][0]
    g.dll.new = 1
    g.tick(16, 3)
    ok('a new thing shows up, the deal stays', (g.num('T/_cnt'), rows(g)), (6.0, [('Combat Helmet', 1, 1)]))

    # ---- another menu on top; no BANK.dll
    g.click(*g.zone(box))
    g.mode = 1013
    g.tick(16, 3)
    ok('the keys go back', (sorted(g.off), g.dll.typing), ([], False))
    g.mode = 1053
    t, p = goods()
    n = Game(t, p, [1, 1])
    n.dll_there = 0
    n.call(n.compilescript('BANK\\Boot.gek'), [])
    n.open()
    ok('no BANK.dll: the stock menu', (n.num('visible'), n.getuifloat('BarterMenu/NOGLOW_BRANCH/BM_MainRect/visible')), (0.0, 1.0))

    for x in dict.fromkeys(g.bad()):
        ok('script error', x, None)
    print('%d of %d checks fine' % (ok.n - ok.bad, ok.n))
    return 1 if ok.bad else 0


if __name__ == '__main__':
    sys.exit(main())
