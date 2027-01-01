"""bneq_test (O.V.U.M. 0.62.3) - FIT MOD on a worn weapon: the same copy back in hand.
The real BnMod.gek (op 6) and BnEq.gek run in gekplay; the game's side is a small stand-in that behaves as the game did in
run 01-01 18:48: UnequipItem takes effect some frames later (the copy says IsEquipped 1 until then), and EquipMe on a copy
that still counts as worn does nothing lasting (the pending unequip then takes it off). OVUM.dll's OVUM:Bench fit is faked
(the flag on the worn copy, _snd / _hp / _mf / _worn). Three copies of the gun are carried, as in the self test.
The old way (BnMod.gek + GearStk.gek of cfa73d5, 0.62.2: EquipMe in the same frame) is run once against the same
stand-in: it has to end with empty hands, as the game did.
  python3 bneq_test.py"""
import os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gekplay, lookenv

REFS = ('rHSFOvX', 'rHSFOvR', 'rHSFOvC')
for r in REFS:
    for m, n in (('GetBaseObject', 0), ('IsEquipped', 0), ('GetItemRefCurrentHealth', 1), ('GetWeaponRefModFlags', 0)):
        gekplay.FIXED['%s.%s' % (r, m)] = n
for k, n in (('GetType', 1), ('PlayerRef.GetAllItemRefs', 4), ('PlayerRef.AuxVarGetRef', 1), ('PlayerRef.AuxVarGetFlt', 1),
             ('PlayerRef.GetItemCount', 1), ('GetWeaponItemMod', 2), ('GetHotkeyItemRef', 1), ('PlayerRef.GetEquippedItemRef', 1)):
    gekplay.FIXED[k] = n
P = 'HUDMainMenu/HSF_Root/OVUM/'
BAD = []


def ok(c, what):
    print(('ok   ' if c else 'FAIL ') + what)
    if not c:
        BAD.append(what)


class G(gekplay.Player):
    """the stand-in: copies [hp, mods, worn], a pending unequip (copy, frames left)"""
    def __init__(s, *a, lag=3, **k):
        super().__init__(*a, **k)
        s.copies = [[180.0, 0, 0], [100.0, 0, 0], [40.0, 0, 1]]      # 90 / 50 / 20 % of 200, the 20 % one worn
        s.pending, s.lag, s.t, s.msgs, s.snds, s.bit, s.skip = None, lag, 0.0, [], [], 1, 0
        s.aux['*ovumbr'] = 'form:gun'
        s.events['OVUM:Bench'] = s.bench

    def worn(s):
        return next((c for c in s.copies if c[2]), None)

    def frame(s):
        s.t += 16.0
        if s.pending:
            c, n = s.pending
            if n <= 1:
                c[2] = 0
                s.pending = None
            else:
                s.pending = (c, n - 1)

    def bench(s, _):
        if int(s.get(P + 'P/G/Mdf/_op')) != 6:
            return
        c = s.worn()
        if not c:
            return
        c[1] |= s.bit
        s.set(P + 'P/G/Mdf/_snd', 1); s.set(P + 'P/G/Mdf/_hp', c[0]); s.set(P + 'P/G/Mdf/_mf', c[1]); s.set(P + 'P/G/Mdf/_worn', 1)

    def ref(s, fr, name):
        v = fr['env'].get(name.lower())
        if not (isinstance(v, tuple) and v[0] == 'ref'):
            raise gekplay.GekError('%s is not an inventory reference: %r' % (name, v))
        return s.copies[v[1]]

    def command(s, name, args, fr, where):
        n = name.lower(); ev = lambda a: s.eval(a, fr, where)
        if n.endswith('.equipme'):
            c = s.ref(fr, name.split('.')[0])
            if s.skip > 0:
                s.skip -= 1
                return                                       # (3b / 3c: an equip the game lost)
            if c[2]:
                return                                       # still counts as worn: nothing lasting (run 01-01 18:48)
            for x in s.copies:
                x[2] = 0
            c[2] = 1
            return
        if n == 'playerref.unequipitem':
            c = s.worn()
            if c and not s.pending:
                s.pending = (c, s.lag)
            return
        if n == 'playerref.equipitem':                       # by form: the game takes a copy of its own choice
            for x in s.copies:
                x[2] = 0
            s.copies[0][2] = 1
            return
        if n == 'playerref.dispatcheventalt':
            return s.events[ev(args[0])](s)
        if n == 'messageex':
            s.msgs.append(ev(args[0])); return
        if n == 'playerref.auxvarsetref' or n == 'playerref.auxvarsetflt':
            s.aux[ev(args[0]).lower()] = ev(args[1]); return
        return super().command(name, args, fr, where)

    def eval(s, e, fr, where):
        if e[0] == 'cmd':
            nm, args = e[1], e[2]; ev = lambda a: s.eval(a, fr, where)
            if nm == 'GetTimePlayed':
                return s.t
            if nm == 'GetType':
                return 40.0
            if nm == 'PlayerRef.GetAllItemRefs':
                return [('ref', i) for i in range(len(s.copies))]
            if nm == 'PlayerRef.AuxVarGetRef':
                return s.aux.get(ev(args[0]).lower())
            if nm == 'PlayerRef.AuxVarGetFlt':
                v = s.aux.get(ev(args[0]).lower(), 0.0)
                return float(v) if not isinstance(v, str) else 0.0
            if nm == 'PlayerRef.GetItemCount':
                return 3.0
            if '.' in nm and nm.split('.')[0] in REFS:
                r, m = nm.split('.')
                c = s.ref(fr, r)
                if m == 'GetBaseObject': return 'form:gun'
                if m == 'IsEquipped': return float(c[2])
                if m == 'GetItemRefCurrentHealth': return c[0]
                if m == 'GetWeaponRefModFlags': return float(c[1])
        if e[0] == 'var' and e[1].lower() not in fr['env'] and e[1] == 'PlayerRef':
            return 'form:player'
        return super().eval(e, fr, where)


env = lookenv.Env(None)
ST = tempfile.mkdtemp(prefix='bneq_test'); os.makedirs(os.path.join(ST, 'OVUM'))
for nm, body in (('Snd', 'Int a\nBegin Function { a }\n\tLet a := a\nEnd\n'), ('BnSnd', 'Int a\nBegin Function { a }\n\tLet a := a\nEnd\n'),
                 ('Pic', 'Ref a\nBegin Function { a }\n\tLet a := a\nEnd\n'),
                 ('PicPut', 'String_Var a\nFloat b\nFloat c\nFloat d\nFloat e\nInt f\nBegin Function { a, b, c, d, e, f }\n\tLet f := f\nEnd\n')):
    open(os.path.join(ST, 'OVUM', nm + '.gek'), 'w').write(body)
OLD = tempfile.mkdtemp(prefix='bneq_old'); os.makedirs(os.path.join(OLD, 'OVUM'))
for f in ('BnMod.gek', 'GearStk.gek'):
    t = subprocess.run(['sh', os.path.join(lookenv.REPO, 'tools', 'sgit.sh'), 'show', 'cfa73d5:ovum/NVSE/user_defined_functions/OVUM/' + f],
                       cwd=lookenv.REPO, capture_output=True).stdout
    open(os.path.join(OLD, 'OVUM', f), 'wb').write(t)
for nm in ('Snd', 'BnSnd', 'Pic', 'PicPut'):
    open(os.path.join(OLD, 'OVUM', nm + '.gek'), 'w').write(open(os.path.join(ST, 'OVUM', nm + '.gek')).read())

MDF = ('<rect name="G"><_rf>0</_rf><rect name="Mdf"><_op>0</_op><_snd>0</_snd><_hp>0</_hp><_mf>0</_mf><_worn>0</_worn>'
       '<_ck>0</_ck><_ckr>0</_ckr><rect name="Go"><_act>1</_act></rect></rect></rect>')


def fresh(dirs, lag=3):
    g = G(dirs + env.udf_dirs, env.ini_dirs, lag=lag, exists=['textures\\fonts\\FORESKIN_Bender.fnt', 'nvse\\plugins\\xfonts\\FORESKIN_EFT.txt', 'textures\\fonts\\FORESKIN_Bender_Bold.fnt'])
    g.run('OVUM\\Build.gek')
    g.ui.inject(P + 'P', MDF, 'test')
    g.set = lambda p, v: g.command('SetUIFloat', [('lit', p), ('lit', v)], {'env': {}}, 't')
    g.get = lambda p: g.eval(('cmd', 'GetUIFloat', [('lit', p)]), {'env': {}}, 't')
    return g


def frames(g, n, tick=True):
    """n frames of the game: the stand-in's frame, then Tick's call of BnEq.gek while _meq is not 0"""
    for _ in range(n):
        g.frame()
        if tick and g.get(P + '_meq') > 0:
            g.run('OVUM\\BnEq.gek', (2,))


# 1. the old way (0.62.2) against the stand-in: empty hands, as in the game
g = fresh([OLD])
g.run('OVUM\\BnMod.gek', (6, 0)); frames(g, 10, tick=False)
ok(g.worn() is None and g.copies[2][1] == 1, 'old way (EquipMe in the same frame): the hands empty after the fit, mod 1 on the 20 %% copy - as in the game (%s)' % g.copies)
ok(any('still marked worn before 1' in l for l in g.log), 'old way: its log says "still marked worn before 1" as in the game')

# 2. the new way: mod 1, then mod 2, on the one worn copy; the panel closed in between does not matter
g = fresh([ST])
g.set(P + '_on', 0)
g.run('OVUM\\BnMod.gek', (6, 0))
ok(g.get(P + '_meq') == 1 and g.worn() is g.copies[2], 'new: after the fit the put-back is pending (_meq 1), the copy still says worn')
g.run('OVUM\\BnMod.gek', (6, 0))
ok(g.copies[2][1] == 1 and g.get(P + '_meq') == 1, 'new: a second FIT MOD while it is pending is refused (no fit, still pending)')
frames(g, 30)
ok(g.worn() is g.copies[2] and g.copies[2][:2] == [40.0, 1] and g.get(P + '_meq') == 0, 'new: mod 1 - the same copy (40 hp, mods 1) worn again, pending done (%s)' % g.copies)
ok(any('equip 1 of the modded copy after' in l and 'a copy still said worn 0' in l for l in g.log), 'new: equipped once no copy said worn: %s' % [l for l in g.log if 'equip 1' in l])
ok(any('is worn again' in l for l in g.log) and not g.msgs, 'new: checked worn, no corner message')
g.bit = 2
g.run('OVUM\\BnMod.gek', (6, 0)); frames(g, 30)
ok(g.worn() is g.copies[2] and g.copies[2][:2] == [40.0, 3], 'new: mod 2 - both mods on the one copy, worn, health 40 as before (%s)' % g.copies)
ok([c[:3] for c in g.copies[:2]] == [[180.0, 0, 0], [100.0, 0, 0]], 'new: the other two copies as they were')

# 3. the game never lets go (the unequip stays pending, the copy in hand): after 2 s it is left as it is, no message
g = fresh([ST], lag=10 ** 6)
g.run('OVUM\\BnMod.gek', (6, 0)); frames(g, 400)
ok(g.get(P + '_meq') == 0 and not g.msgs and g.worn() is g.copies[2] and any('still says worn after' in l for l in g.log), 'never let go: after 2 s the copy still in hand is left as it is, logged, no message: %s' % [l for l in g.log if 'WEAPON MODS' in l][-1:])
# 3b. the first EquipMe is lost (the stand-in ignores it): checked, once more, worn
g = fresh([ST]); g.skip = 1
g.run('OVUM\\BnMod.gek', (6, 0)); frames(g, 60)
ok(g.worn() is g.copies[2] and g.get(P + '_meq') == 0 and any('- once more' in l for l in g.log) and any('is worn again' in l and 'equip 2' in l for l in g.log) and not g.msgs, 'first equip lost: not worn at the check, once more, worn after equip 2')
# 3c. both EquipMe lost: the gun stays in the bag with its mod, one corner message
g = fresh([ST]); g.skip = 2
g.run('OVUM\\BnMod.gek', (6, 0)); frames(g, 90)
ok(g.worn() is None and g.copies[2][1] == 1 and g.get(P + '_meq') == 0 and len(g.msgs) == 1 and any('still not worn after 2 equips' in l for l in g.log), 'both equips lost: in the bag with its mod, logged, one corner message: %s' % g.msgs)

# 4. a weapon not worn: no pending put-back (the fit as before)
g = fresh([ST])
g.copies[2][2] = 0
g.events['OVUM:Bench'] = lambda _: (g.copies[1].__setitem__(1, 1), g.set(P + 'P/G/Mdf/_snd', 1), g.set(P + 'P/G/Mdf/_hp', 100), g.set(P + 'P/G/Mdf/_mf', 1), g.set(P + 'P/G/Mdf/_worn', 0))
g.run('OVUM\\BnMod.gek', (6, 0)); frames(g, 5)
ok(g.get(P + '_meq') == 0 and g.worn() is None and not any('WEAPON MODS' in l for l in g.log), 'not worn: nothing pending, nothing equipped')

ok(not g.lost, 'no write to an undeclared trait: %s' % g.lost)
shutil.rmtree(ST, ignore_errors=True); shutil.rmtree(OLD, ignore_errors=True)
print('bneq_test: %d failed' % len(BAD))
sys.exit(1 if BAD else 0)
