"""Plays the in-game self test (bank_test/) outside the game: it has to pass on a fair game and to FAIL on every planted fault.

    python3 tools/bank/play_test.py           exit code 1 when it misses something; -v prints its log

The stand-in for BANK.dll and the game is the one of play.py, with a real bag behind it: every stack of the player is a ref
that GetAllItemRefs, GetItemCount, AddItem and GetEquippedObject see, whatever B.A.N.K.'s lists say."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import play          # noqa: E402
from play import Form, REPO, sim          # noqa: E402

gek = play.gek
CAPS = Form(0x0000000F, 'Caps001', 'Bottle Cap', 31, 0.0)


class Stack:
    """an item ref: a stack in a bag, or a thing on a shelf"""

    def __init__(self, row, fid=0):
        self.row, self.fid, self.gone = row, fid, 0
        self.name = row[0].name


class Dll(play.Dll):
    """prices as the game makes them; the faults a bad B.A.N.K. could have, by name"""
    fault, perk = '', 1

    def price(self, side, v):
        m = self.mult[side] * (1 if self.fault != 'price' or side == 1 else 1.1)
        p = v * m * (self.perk if side == 1 else 1) + (7 if self.fault == 'one price' and v == 100 else 0)
        p = math.floor(p + 0.5) if p > 1 else math.floor(p * 10 + 0.5) / 10
        return float(max(p, v) if side == 1 else min(p, v))

    def event(self, name):
        if name == 'BANK:Source':
            return self.source()
        play.Dll.event(self, name)

    def source(self):
        fid, v = self.form_in(), round(self.f('_rv'), 3)
        r = next((s for s in self.g.shelf if s.row[0].fid == fid and abs(s.row[1] - v) < 0.01 and not s.gone), None)
        r = r.fid if r else 0x99
        self.f('_rm', r >> 24), self.f('_ro', r & 0xFFFFFF)

    def deal_(self):
        op, n = int(self.f('_dop')), len(self.deals)
        if op == 2 and self.fault == 'rounding':
            self.f('_dt', self.f('_dt') + 1)
        if op == 2 and self.fault == 'no caps test':
            keep, self.caps = self.caps, [10 ** 6, 10 ** 6]
            play.Dll.deal_(self)
            self.caps = [keep[i] + self.caps[i] - 10 ** 6 for i in (0, 1)]
            self.money()
        elif op == 2 and self.fault == 'refuses':
            self.f('_dok', 6)
        else:
            play.Dll.deal_(self)
        if op != 2 or len(self.deals) == n:
            return
        for s in self.g.shelf:
            for side, fid, v, k in self.deals[-1][1]:
                if side == 1 and s.row[0].fid == fid and abs(s.row[1] - v) < 0.01:
                    if s.row[2] <= 0:
                        s.gone = 1
                    else:                       # part of a pile: Deal.gek takes it (_dop 3)
                        next(r for r in self.goods[2] if r[0].fid == fid and abs(r[1] - v) < 0.01)[2] -= k
                        if self.fault != 'shelf':
                            self.rest.append((s.fid, k, s.row[2]))
        self.new = 1
        if self.fault == 'one too many' and self.deals[-1][1][0][0] == 1:
            next(r for r in self.goods[2] if r[0].fid == self.deals[-1][1][0][1])[2] += 1
        if self.fault == 'wrong condition' and self.deals[-1][1][0][0] == 1:
            _, fid, v, k = self.deals[-1][1][0]
            r = next(r for r in self.goods[2] if r[0].fid == fid and abs(r[1] - v) < 0.01)
            o = [x for x in self.goods[1] if x[0] is r[0] and x[1] != r[1]]
            if o:
                r[2] -= k
                self.goods[2].append([r[0], o[0][1], k, r[3]])
        if self.fault == 'caps shown':
            self.f('_pc', self.f('_pc') + 1)
        if self.fault == 'takes the worn one' and self.deals[-1][1][0][:2] == (2, self.g.worn.row[0].fid):
            self.g.worn = None
        if self.fault == 'stays in stock' and self.deals[-1][1][0][0] == 1:
            _, fid, v, k = self.deals[-1][1][0]
            next(r for r in self.goods[1] if r[0].fid == fid and abs(r[1] - v) < 0.01)[2] += k


class Game(play.Game):
    def __init__(self, trader, player, caps, shelf=(), worn=None):
        play.Game.__init__(self, trader, player, caps)
        self.mods.append(os.path.join(REPO, 'bank_test'))
        self.cmds.update(EXTRA)
        self.dll = Dll(self, trader, player, caps)
        self.shelf = [Stack(r, 0x01001000 + i) for i, r in enumerate(shelf)]
        for s in self.shelf:
            s.left = s.row[2]
            self.byid[s.fid] = s
        self.worn = Stack([worn, 30.0, 1, 3]) if worn else None
        if worn:
            self.byid[worn.fid] = worn
        self.done = 0

    # ---- the player's bag
    def bag(self):
        return [Stack(r) for r in self.dll.goods[2] if r[2] > 0] + ([self.worn] if self.worn else [])

    def m_getallitemrefs(self, t=0, noworn=0, *a, who=None):
        r = gek.Arr('array')
        r.d.extend(s for s in self.bag() if (t == 0 or s.row[0].kind == t) and not (noworn and s is self.worn))
        return r

    def m_getitemcount(self, f, who=None):
        if f is CAPS or str(f).lower() == 'caps001':
            return float(self.dll.caps[0])
        return float(sum(s.row[2] for s in self.bag() if s.row[0] is f))

    def m_getrefcount(self, who=None):
        return float(getattr(who, 'left', who.row[2]))

    def m_getcalculateditemvalue(self, who=None):
        return who.row[1]

    def m_getbaseobject(self, who=None):
        return who.row[0] if isinstance(who, Stack) else play.Game.m_getbaseobject(self, who)

    def m_getdisabled(self, who=None):
        return who.gone

    def m_getequippedobject(self, slot, who=None):
        return self.worn.row[0] if self.worn and slot == 2 else None

    def m_additem(self, f, n, *a, who=None):
        r = next((r for r in self.dll.goods[2] if r[0] is f), None)
        if r:
            r[2] += int(n)
        else:
            v = next((r[1] for r in self.dll.goods[1] if r[0] is f), 50.0)
            self.dll.goods[2].append([f, v, int(n), 3])
        return 1

    def m_setrefcount(self, n, who=None):
        who.left = float(n)
        return 1

    def writestringtofile(self, path, app, f, *a):
        self.done |= path.endswith('BANK_test.done')
        return play.Game.writestringtofile(self, path, app, f, *a)


EXTRA = dict(m_getitemcount=(1, 1), m_getrefcount=(0, 0), m_getcalculateditemvalue=(0, 0), m_getdisabled=(0, 0), m_getequippedobject=(1, 1),
             m_getallitemrefs=(0, 4), m_additem=(2, 3), m_getbaseobject=(0, 0), m_setrefcount=(1, 1))
del gek.WORDS['m_getitemcount']


class Compiler(play.Compiler):
    def __init__(self, name, text, commands):
        play.Compiler.__init__(self, name, text.replace('GetItemCount Caps001', 'GetItemCount "Caps001"'), commands)


sim.gek.Compiler = Compiler


# ------------------------------------------------------------------------------------------------ the checks
def goods():
    """a trader and a player with whom every step can be done"""
    gun, ammo = Form(0x000E3778, 'Weap10mm', '10mm Pistol', 40), Form(0x0000421C, 'Ammo10mm', '10mm Round', 85, 0.0)
    stim, helm = Form(0x00015169, 'Stimpak', 'Stimpak', 47), Form(0x0100ABCD, 'WarHelmet', 'Combat Helmet', 24)
    mug, junk = Form(0x00004324, 'Mug', 'Mug', 31), Form(0x00004325, 'Tin', 'Tin Can', 31)
    drink, pin = Form(0x00004322, 'BottleWhiskey', 'Whiskey', 47), Form(0x00004323, 'Bobby', 'Bobby Pin', 31, 0.0)
    vest, mini = Form(0x00020420, 'Vest', 'Leather Armor', 24), Form(0x0000433F, 'Minigun', 'Minigun', 40)
    one, pile = [mug, 9.0, 1, 5], [junk, 4.0, 6, 5]
    trader = [[gun, 100.0, 1, 1], [gun, 41.0, 1, 1], [ammo, 0.5, 200, 2], [stim, 25.0, 5, 4], [helm, 30.0, 1, 3], [mini, 2500.0, 1, 1], one, pile]
    return dict(trader=trader, player=[[drink, 10.0, 7, 4], [pin, 1.0, 13, 5], [mini, 2400.0, 1, 1]], shelf=[one, pile], worn=vest)


def play_it(caps=(1000, 500), fault='', perk=1, **more):
    g = Game(caps=list(caps), **dict(goods(), **more))
    g.dll.fault, g.dll.perk = fault, perk
    g.call(g.compilescript('BANK\\Boot.gek'), [])
    g.call(g.compilescript('BANKTEST\\Boot.gek'), [])
    g.open()
    g.call(g.compilescript('BANKTEST\\Open.gek'), [1053])
    g.tick(16, 500)
    log = g.files.get('Data/Config/FORESKIN/BANK_test.log', [])
    if '-v' in sys.argv:
        print('\n#### %s' % (fault or 'fair'), *log, sep='\n')
    return g, log


def count(log, word):
    return sum(x.startswith(word) for x in log)


def main():
    ok = play.Check()
    g, log = play_it()
    ok('a fair game', (count(log, 'FAIL'), count(log, 'SKIP'), count(log, 'NOTE'), g.done), (0, 0, 0, 1))
    ok('it ran to its end', log[-1][:10] if log else '', '==== done:')
    for x in dict.fromkeys(g.bad()):
        ok('script error', x, None)
    # a trader with nothing, a player with nothing: steps are left out, none fails
    for name, more in (('empty trader', dict(trader=[], shelf=[])), ('empty bag', dict(player=[], worn=None)), ('no caps', dict(caps=(0, 0)))):
        g, log = play_it(**more)
        ok(name, (count(log, 'FAIL'), count(log, 'SKIP') > 0, g.done), (0, True, 1))
        for x in dict.fromkeys(g.bad()):
            ok('script error', x, None)
    g, log = play_it(perk=1.015)
    ok('a buying perk', (count(log, 'FAIL'), count(log, 'NOTE'), sum('costs 1.0' in x for x in log)), (0, 0, 1))
    g, log = play_it(fault='one price')
    ok('one price is odd', (count(log, 'FAIL'), count(log, 'NOTE')), (0, 1))
    for fault in ('price', 'rounding', 'no caps test', 'refuses', 'shelf', 'one too many', 'wrong condition', 'caps shown', 'takes the worn one',
                  'stays in stock'):
        g, log = play_it(fault=fault)
        ok('planted: ' + fault, (count(log, 'FAIL') > 0, g.done), (True, 1))
    # it runs once: the next trade of this session is a normal one
    g, log = play_it()
    n = len(log)
    g.call(g.compilescript('BANKTEST\\Boot.gek'), [])
    g.call(g.compilescript('BANKTEST\\Open.gek'), [1053])
    g.tick(16, 100)
    ok('once', (len(log), g.m_auxvargetflt('*BtRun')), (n, 0.0))
    # B.A.N.K. does not come up: the test says so and stops
    keep, play.Dll.open = play.Dll.open, lambda self: None
    g, log = play_it()
    play.Dll.open = keep
    g.tick(16, 200)
    ok('no B.A.N.K.', (count(log, 'FAIL  start'), len(g.loops)), (1, 0))
    print('%d of %d checks fine' % (ok.n - ok.bad, ok.n))
    return 1 if ok.bad else 0


if __name__ == '__main__':
    sys.exit(main())
