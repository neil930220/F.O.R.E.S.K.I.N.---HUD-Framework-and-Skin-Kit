"""modmark_test (S.A.C.K. 1.1.4) - the weapon-mod mark in S.A.C.K.'s cells, in the simulator (tools/hudsim).
1. The real ModMark.gek for the mod flags 0..7 (*SACKMf): the cell's Mm picture has to be none.dds / mods_1..3.dds by the number
   of mods fitted.
2. BuildGrid.gek's item template: every item tile C<n> has the Mm image (32 x 8, x 3, y _h - 14, visible = _rv) at a depth no
   other child of the tile has - checked on the XML BuildGrid.gek injects (tools/sack/check_xml.py's way of filling formats).
3. BuildGrid.gek compiles in the simulator (Fill.gek cannot: no GetNumItems there), Fill.gek calls ModMark.gek; the three pictures are in the mod.
  python3 tools/sack/modmark_test.py"""
import os, re, struct, sys
import xml.etree.ElementTree as ET
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(R, 'tools', 'hudsim'))
import gek, sim

bad = 0


def check(name, ok, info=''):
    global bad
    bad += not ok
    print('%s  %s%s' % ('ok  ' if ok else 'FAIL', name, '   ' + str(info) if info else ''))


g = sim.Sim([R + '/core', R + '/sack'], skin='Vanilla')
S = R + '/sack/NVSE/user_defined_functions/SACK/'
# ---- 1. ModMark.gek
f = g.compilescript('SACK\\ModMark.gek')
check('ModMark.gek compiles', f is not None, g.errors)
g.inject(g.comp('HUDMainMenu/HSF_Root'), '<rect name="C3"><image name="Mm"><filename>x</filename></image></rect>')
PIC = {0: 'FORESKIN\\Prompt\\none.dds', 1: 'FORESKIN\\Addons\\SACK\\mods_1.dds', 2: 'FORESKIN\\Addons\\SACK\\mods_2.dds', 3: 'FORESKIN\\Addons\\SACK\\mods_3.dds'}
if f:
    for mf in range(8):
        g.m_auxvarsetflt('*SACKMf', mf, 5)
        g.call(f, ['HUDMainMenu/HSF_Root/C3', 5])
        got = g.getuistring('HUDMainMenu/HSF_Root/C3/Mm/filename')
        check('flags %d: %s' % (mf, got), got == PIC[bin(mf).count('1')])
# ---- 2. the template
vars_, pay = {}, []
for line in open(S + 'BuildGrid.gek', encoding='latin-1'):
    m = re.match(r'\s*(sHSF\w+)\s*(\+?=)\s*Sv_Construct\s+"(.*?)"(.*)$', line.strip())
    if m:
        name, op, fmt, args = m.groups()
        zs = [a for a in re.findall(r'\b(sHSF\w+)', args)]
        k = [0]

        def z(mm):
            k[0] += 1
            return vars_.get(zs[k[0] - 1], '') if k[0] - 1 < len(zs) else ''
        txt = re.sub(r'%z', z, fmt.replace('%q', '"')).replace('%g', '1')
        vars_[name] = (vars_.get(name, '') + txt) if op == '+=' else txt
    if 'InjectUIComponent "HUDMainMenu/HSF_Root/SACK" "%z " sHSFXml' in line:
        pay.append(vars_.get('sHSFXml', ''))
items = [p for p in pay if '<image name="Mm">' in p]
ok2 = False
if items:
    t = ET.fromstring(items[-1])
    kids = [k for k in t if k.get('name')]
    mm = [k for k in kids if k.get('name') == 'Mm']
    if len(mm) == 1:
        m = mm[0]
        same = [k.get('name') for k in kids if k is not m and k.findtext('depth') == m.findtext('depth')]
        y = ET.tostring(m.find('y'), encoding='unicode')
        ok2 = (m.findtext('width'), m.findtext('height'), m.findtext('x')) == ('32', '8', '3') and '<add>-14</add>' in y and '_rv' in ET.tostring(m.find('visible'), encoding='unicode') and not same
        check('the item tile has Mm 32 x 8 at x 3, y _h - 14, visible _rv, depth %s of its own' % m.findtext('depth'), ok2, same)
if not ok2 and not items:
    check('the item tile has the Mm image', False, 'not in BuildGrid.gek\'s item XML')
# ---- 3. the rest
for n in ('BuildGrid',):                                           # (Fill.gek: the simulator has no GetNumItems)
    check('%s.gek compiles in the simulator' % n, g.compilescript('SACK\\%s.gek' % n) is not None, g.errors[-2:])
fill = open(S + 'Fill.gek', encoding='latin-1').read()
check('Fill.gek compiles ModMark.gek once and calls it per cell', fill.count('CompileScript "SACK\\ModMark.gek"') == 1 and 'Call rHSFMmFn sHSFCell iHSFIdx' in fill)
for n in (1, 2, 3):
    p = R + '/sack/textures/FORESKIN/Addons/SACK/mods_%d.dds' % n
    h = open(p, 'rb').read(128) if os.path.isfile(p) else b''
    check('mods_%d.dds in the mod, 128 x 32' % n, h[:4] == b'DDS ' and struct.unpack('<II', h[12:20]) == (32, 128))
print('ALL OK' if not bad else '%d FAIL' % bad)
sys.exit(1 if bad else 0)
