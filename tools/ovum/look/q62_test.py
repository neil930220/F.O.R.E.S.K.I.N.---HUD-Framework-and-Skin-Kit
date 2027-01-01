"""q62_test (O.V.U.M. 0.62) - the two changes of 0.62, with the real scripts in gekplay on the real built pages:
A. HEALTH: the RADAWAY / RAD-X buttons (Br / Bx) - HlHit / HlHov / HlClick / HlUse (the game's commands played by a fake:
   GetAV RadiationRads, GetItemCount, EquipItem). HlFill is not run (it needs most of the game).
B. GEAR: an item dragged onto a QUICK USE field (GearHit finds an empty field while dragging, GearDrag lights it, GearUp
   drops: GearDo op 6 with the key; key 2, ammo and a Pip-Boy part refused). GearSet / GearDo / Snd / GearDrX / BnUp /
   BnOn / GearPip are stubs that record what they were asked."""
import sys, os, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gekplay, lookenv
for k, n in (('PlayerRef.GetAV', 1), ('PlayerRef.GetItemCount', 1), ('PlayerRef.GetPermAV', 1), ('Player.IsHardcore', 0),
             ('IsModLoaded', 1), ('GetType', 1), ('DispatchEventAlt', 1), ('PlayerRef.AuxVarGetRef', 2), ('PlayerRef.AuxVarGetRef1', 1)):
    gekplay.FIXED[k] = n
P = 'HUDMainMenu/HSF_Root/OVUM/'; H = P + 'P/H/'; GP = P + 'P/G/'
ST = tempfile.mkdtemp(prefix='q62_test'); os.makedirs(os.path.join(ST, 'OVUM'))
def stub(name, params, body):
    decl = ''.join('%s %s\n' % (t, v) for t, v in params)
    open(os.path.join(ST, 'OVUM', name), 'w').write(decl + 'Begin Function { %s }\n%s\nEnd\n' % (', '.join(v for _, v in params), body))
stub('Snd.gek', [('Int', 'iHSFOvK')], '\tSetUIFloat "HUDMainMenu/HSF_Root/OVUM/_tsnd" iHSFOvK')
stub('GearSet.gek', [('Int', 'iHSFOvK')], '\tLet iHSFOvK := iHSFOvK')
stub('GearDo.gek', [('Int', 'iHSFOvD'), ('Ref', 'rHSFOvB'), ('Int', 'iHSFOvA')],
     '\tSetUIFloat "HUDMainMenu/HSF_Root/OVUM/_tdo" iHSFOvD\n\tSetUIFloat "HUDMainMenu/HSF_Root/OVUM/_tkey" iHSFOvA')
stub('GearDrX.gek', [], '\tSetUIFloat "HUDMainMenu/HSF_Root/OVUM/P/G/_dst" 0')
stub('BnUp.gek', [('Int', 'iHSFOvP'), ('Int', 'iHSFOvH'), ('Int', 'iHSFOvB')], '\tSetFunctionValue 0')
stub('BnOn.gek', [], '\tSetFunctionValue 0')
stub('GearPip.gek', [('Ref', 'rHSFOvB')], '\tSetFunctionValue 0\n\tIf Eval (GetType rHSFOvB) == 24\n\t\tIf Eval (PlayerRef.GetItemCount rHSFOvB) == 99\n\t\t\tSetFunctionValue 1\n\t\tEndIf\n\tEndIf')
# AuxVarGetRef with one argument and with two: the same scripts, the one-argument form spelt AuxVarGetRef1 for the parser
import re
SRC = os.path.join(lookenv.REPO, 'ovum', 'NVSE', 'user_defined_functions', 'OVUM')
for f in ('GearDrag.gek', 'GearUp.gek'):
    t = open(os.path.join(SRC, f), encoding='cp1252').read()
    open(os.path.join(ST, 'OVUM', f), 'w', encoding='cp1252').write(re.sub(r'AuxVarGetRef ("[^"]*")[ \t]*$', r'AuxVarGetRef1 \1', t, flags=re.M))
FORMS = {'form:w': 40, 'form:aid': 47, 'form:arm': 24, 'form:pip': 24, 'form:ammo': 41, 'form:radaway': 47, 'form:radx': 47}

class G(gekplay.Player):
    def __init__(s, *a, **k):
        super().__init__(*a, **k)
        s.rads = 0; s.count = {'form:radaway': 2, 'form:radx': 1, 'form:stim': 3, 'form:bag': 1, 'form:pip': 99}; s.used = []
    def command(s, name, args, fr, where):
        if name.lower() == 'playerref.equipitem':
            it = s.eval(args[0], fr, where); s.used.append(it); s.count[it] -= 1; return
        return super().command(name, args, fr, where)
    def eval(s, e, fr, where):
        if e[0] == 'var' and e[1].lower() not in fr['env']:
            m = {'radaway': 'form:radaway', 'radx': 'form:radx', 'stimpak': 'form:stim', 'nvdoctorbag': 'form:bag',
                 'radiationrads': 'radiationrads', 'health': 'health'}
            if e[1].lower() in m: return m[e[1].lower()]
        if e[0] == 'cmd':
            nm, args = e[1], e[2]; ev = lambda a: s.eval(a, fr, where)
            if nm == 'PlayerRef.GetAV': return float(s.rads if ev(args[0]) == 'radiationrads' else 100)
            if nm == 'PlayerRef.GetPermAV': return 100.0
            if nm == 'PlayerRef.GetItemCount': return float(s.count.get(ev(args[0]), 0))
            if nm == 'Player.IsHardcore': return 0.0
            if nm == 'IsModLoaded': return 1.0
            if nm in ('PlayerRef.AuxVarGetRef', 'PlayerRef.AuxVarGetRef1'): return s.aux.get(('playerref', ev(args[0]).lower()))
            if nm == 'GetType': return float(FORMS.get(ev(args[0]), 0))
            if nm == 'IsFormValid':
                v = ev(args[0])
                if isinstance(v, str) and v.startswith('form:'): return 1.0
        return super().eval(e, fr, where)

env = lookenv.Env(None)
def fresh(page):
    g = G([ST] + env.udf_dirs, env.ini_dirs, exists=['textures\\fonts\\FORESKIN_Bender.fnt', 'nvse\\plugins\\xfonts\\FORESKIN_EFT.txt', 'textures\\fonts\\FORESKIN_Bender_Bold.fnt'])
    g.run('OVUM\\Build.gek')
    g.ui.inject('HUDMainMenu/HSF_Root/OVUM', '<_tsnd>0</_tsnd><_tdo>0</_tdo><_tkey>0</_tkey> ', 't')
    g.run('OVUM\\HlBuild.gek' if page == 'H' else 'OVUM\\GearBuild.gek')
    g.set = lambda p, v: g.command('SetUIFloat', [('lit', p), ('lit', v)], {'env': {}}, 't')
    g.get = lambda p: g.eval(('cmd', 'GetUIFloat', [('lit', p)]), {'env': {}}, 't')
    g.set(P + '_on', 1); g.set(P + 'P/' + page + '/_on', 1)
    return g
fails = []
def ok(c, m): print(('ok   ' if c else 'FAIL ') + m); c or fails.append(m)

# ---------------- A. HEALTH
g = fresh('H')
g.scripts['ovum\\hlfill.gek'] = gekplay.Script('fill', 'Begin Function {}\nEnd\n')
def mid(t): return g.get(H + t + '/x') + g.get(H + t + '/_hw') / 2, g.get(H + t + '/y') + g.get(H + t + '/_hh') / 2
ok(all(g.ui.tile(H + t) is not None for t in ('Bs', 'Bd', 'Br', 'Bx')), 'the four TREATMENT buttons are built')
ok(g.run('OVUM\\HlHit.gek', mid('Br')) == 302 and g.run('OVUM\\HlHit.gek', mid('Bx')) == 303, 'Br -> 302, Bx -> 303')
ok(g.run('OVUM\\HlHit.gek', mid('Bs')) == 300 and g.run('OVUM\\HlHit.gek', mid('Bd')) == 301, 'Bs / Bd keep 300 / 301')
boxes = {t: (g.get(H + t + '/x'), g.get(H + t + '/y'), g.get(H + t + '/_hw'), g.get(H + t + '/_hh')) for t in ('Bs', 'Bd', 'Br', 'Bx')}
over = [(a, b) for a in boxes for b in boxes if a < b and not (boxes[a][0] + boxes[a][2] <= boxes[b][0] or boxes[b][0] + boxes[b][2] <= boxes[a][0] or boxes[a][1] + boxes[a][3] <= boxes[b][1] or boxes[b][1] + boxes[b][3] <= boxes[a][1])]
ok(not over, 'the buttons do not overlap %s' % over)
ok(max(b[1] + b[3] for b in boxes.values()) < g.get(H + 'N0/y'), 'the buttons end above the first NEEDS row')
g.run('OVUM\\HlHov.gek', (302,)); ok(g.get(H + 'Br/_hov') == 1 and g.get(H + 'Bx/_hov') == 0 and g.get(H + 'Bs/_hov') == 0, 'hover 302 lights RadAway only')
g.run('OVUM\\HlHov.gek', (303,)); ok(g.get(H + 'Bx/_hov') == 1 and g.get(H + 'Br/_hov') == 0, 'hover 303 lights Rad-X only')
ok(g.run('OVUM\\HlUse.gek', (2,)) == 2 and g.run('OVUM\\HlUse.gek', (3,)) == 1, 'counts: RadAway 2, Rad-X 1')
g.rads = 0; ok(g.run('OVUM\\HlUse.gek', (22,)) == 0 and g.run('OVUM\\HlUse.gek', (23,)) == 1, 'rads 0: RadAway would not help, Rad-X would')
g.set(P + '_tsnd', 0); g.run('OVUM\\HlClick.gek', (302,))
ok(g.used == [] and g.get(P + '_tsnd') == 7, 'RadAway at 0 rads: refused sound, nothing used')
g.rads = 120; g.run('OVUM\\HlClick.gek', (302,))
ok(g.used == ['form:radaway'] and g.count['form:radaway'] == 1 and g.get(P + '_on') == 1, 'RadAway at 120 rads: one used, the panel stays')
ok(g.get(H + '_sf') == 25, 'the page refills after the use (_sf 25)')
g.run('OVUM\\HlClick.gek', (303,)); ok(g.used[-1] == 'form:radx' and g.count['form:radx'] == 0, 'Rad-X: one used')
g.set(P + '_tsnd', 0); g.run('OVUM\\HlClick.gek', (303,)); ok(len(g.used) == 2 and g.get(P + '_tsnd') == 7, 'Rad-X none left: refused, nothing used')
g.count['form:radaway'] = 0; g.set(P + '_tsnd', 0); g.run('OVUM\\HlClick.gek', (302,)); ok(len(g.used) == 2 and g.get(P + '_tsnd') == 7, 'RadAway none carried: refused')
g.set(P + '_lg', 1); g.set(H + '_lp', 3); g.count['form:radaway'] = 1; g.run('OVUM\\HlClick.gek', (302,))
ok(g.used[-1] == 'form:radaway' and g.get(P + '_lsw') == 0, 'a picked limb arms nothing for RadAway')
ok(any('used 12' in l for l in g.log), 'log line "HEALTH used 12"')

# ---------------- B. GEAR
g = fresh('G')
def qmid(k): return g.get(GP + 'Q%d/x' % k) + 25, g.get(GP + 'Q%d/y' % k) + 25
for k in range(8): g.set(GP + 'Q%d/_has' % k, 1 if k == 0 else 0)
ok(g.run('OVUM\\GearHit.gek', qmid(0)) == 160 and g.run('OVUM\\GearHit.gek', qmid(3)) == -1, 'no drag: only a full field answers')
g.set(GP + '_dst', 2)
ok(g.run('OVUM\\GearHit.gek', qmid(3)) == 163 and g.run('OVUM\\GearHit.gek', qmid(0)) == 160, 'dragging: an empty field answers too')
def drag(item, slot=-1):
    g.aux[('playerref', '*ovumdr')] = item
    g.set(GP + '_dst', 2); g.set(GP + '_dss', slot); g.set(GP + '_dtg', -1); g.set(P + '_tdo', 0); g.set(P + '_tkey', 0); g.set(P + '_tsnd', 0)
def hint(code):
    g.set(P + '_mp', 3); mx, my = qmid(code - 160)
    g.run('OVUM\\GearDrag.gek', (mx, my, code))
    return g.get(GP + 'Dh/_on'), g.get(GP + 'Dh/_ok'), g.get(GP + 'Dh/x'), g.get(GP + 'Q%d/x' % (code - 160))
def drop(code):
    mx, my = qmid(code - 160)
    return g.run('OVUM\\GearUp.gek', (1005, code, 1, mx, my))
drag('form:aid'); on, okk, x, qx = hint(163); ok(on == 1 and okk == 1 and x == qx, 'aid held over field 4: lit green on that field')
ok(drop(163) == 1 and g.get(P + '_tdo') == 6 and g.get(P + '_tkey') == 4 and g.get(GP + '_dst') == 0, 'aid dropped on field 4: GearDo 6, key 4')
drag('form:aid'); on, okk, x, qx = hint(161); ok(on == 1 and okk == 0, 'over field 2 (ammo switch): lit red')
ok(drop(161) == 1 and g.get(P + '_tdo') == 0 and g.get(P + '_tsnd') == 7, 'dropped on key 2: refused sound, nothing set')
drag('form:w'); ok(drop(160) == 1 and g.get(P + '_tdo') == 6 and g.get(P + '_tkey') == 1, 'weapon on the full field 1: key 1 (the old item lets go in OVUM.dll)')
drag('form:arm'); ok(drop(167) == 1 and g.get(P + '_tkey') == 8, 'apparel on field 8: key 8')
drag('form:ammo'); hint(165); ok(g.get(GP + 'Dh/_ok') == 0 and drop(165) == 1 and g.get(P + '_tdo') == 0 and g.get(P + '_tsnd') == 7, 'ammo: red, refused')
drag('form:pip'); ok(drop(165) == 1 and g.get(P + '_tdo') == 0, 'a Pip-Boy part: refused')
drag('form:w', 5); ok(drop(164) == 1 and g.get(P + '_tdo') == 6 and g.get(P + '_tkey') == 5, 'a worn slot\'s item (SIDEARM) on field 5: key 5')
drag('form:aid'); g.set(P + '_tdo', 0); g.run('OVUM\\GearUp.gek', (1005, 163, 2, 0, 0)); ok(g.get(P + '_tdo') == 0, 'right button over a field: nothing set')
print('lost writes:', g.lost[:5]); print('q62_test: %d failed' % len(fails)); sys.exit(1 if fails else 0)
