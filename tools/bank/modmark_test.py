"""modmark_test (B.A.N.K. 1.1.2) - the weapon-mod mark in B.A.N.K.'s grids, in the simulator (tools/hudsim).
1. The real ModMark.gek for the mod flags 0..7 (*BkTMf / *BkSMf, Pack.gek): the slot's Mm picture has to be none.dds /
   mods_1..3.dds by the number of mods fitted.
2. Grid.gek's slot: Mm image 32 x 8 at x 3, y _h - 11, at a depth no other child of the slot has.
3. Pack / Page / GridIn / ModMark compile in the simulator; Pack reads _rf, Page calls ModMark, GridIn puts the "+";
   the three pictures are in the mod.
  python3 tools/bank/modmark_test.py"""
import os, re, struct, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(R, 'tools', 'hudsim'))
import gek, sim

bad = 0


def check(name, ok, info=''):
    global bad
    bad += not ok
    print('%s  %s%s' % ('ok  ' if ok else 'FAIL', name, '   ' + str(info) if info else ''))


g = sim.Sim([R + '/core', R + '/bank'], skin='Vanilla')
S = R + '/bank/NVSE/user_defined_functions/BANK/'
# ---- 1. ModMark.gek
f = g.compilescript('BANK\\ModMark.gek')
check('ModMark.gek compiles', f is not None, g.errors)
g.inject(g.comp('HUDMainMenu/HSF_Root'), '<rect name="C3"><image name="Mm"><filename>x</filename></image></rect>')
PIC = {0: 'FORESKIN\\Prompt\\none.dds', 1: 'FORESKIN\\Addons\\BANK\\mods_1.dds', 2: 'FORESKIN\\Addons\\BANK\\mods_2.dds', 3: 'FORESKIN\\Addons\\BANK\\mods_3.dds'}
if f:
    for side in ('*BkT', '*BkS'):
        for mf in range(8):
            g.m_auxvarsetflt(side + 'Mf', mf, 5)
            g.call(f, ['HUDMainMenu/HSF_Root/C3/', side, 5])
            got = g.getuistring('HUDMainMenu/HSF_Root/C3/Mm/filename')
            check('%s flags %d: %s' % (side, mf, got), got == PIC[bin(mf).count('1')])
# ---- 2. the slot
grid = open(S + 'Grid.gek', encoding='latin-1').read()
slot = ''.join(re.findall(r'Let sHSFX \+= Sv_Construct "(.*?)"(?: iHSFK)?\s*$', grid, re.M)).replace('%q', '"').replace('%g', '0')
kids = re.findall(r'<(image|text) name="(\w+)">.*?<depth>([\d.]+)</depth>', slot)
mm = re.search(r'<image name="Mm">(.*?)</image>', slot)
depths = {n: d for _, n, d in kids}
ok = bool(mm) and all(s in mm.group(1) for s in ('<x>3</x>', '<width>32</width>', '<height>8</height>', 'trait="_h"/><add>-11</add>'))
check('the slot has Mm 32 x 8 at x 3, y _h - 11', ok)
check('Mm depth %s is its own' % depths.get('Mm'), 'Mm' in depths and list(depths.values()).count(depths['Mm']) == 1, depths)
check('a slot block stays under 15000 characters (8 slots)', 8 * len(slot) < 15000, 8 * len(slot))
# ---- 3. the rest
for n in ('Page', 'GridIn', 'Grid'):                              # (Pack.gek: the simulator has no BuildRef)
    check('%s.gek compiles in the simulator' % n, g.compilescript('BANK\\%s.gek' % n) is not None, g.errors[-2:])
src = {n: open(S + n + '.gek', encoding='latin-1').read() for n in ('Pack', 'Page', 'GridIn')}
check('Pack.gek reads _rf and keeps it as Mf', 'GetUIFloat "BarterMenu/BANK/_rf"' in src['Pack'] and 'AuxVarSetFlt (sHSFA + "Mf")' in src['Pack'])
check('Page.gek calls ModMark.gek per slot', src['Page'].count('CompileScript "BANK\\ModMark.gek"') == 1 and 'Call rHSFMm sHSFS sHSFA iHSFJ' in src['Page'])
check('GridIn.gek puts "+" after the name', 'Let sHSFNm += "+"' in src['GridIn'] and src['GridIn'].count('+ sHSFNm +') == 2)
for n in (1, 2, 3):
    p = R + '/bank/textures/FORESKIN/Addons/BANK/mods_%d.dds' % n
    h = open(p, 'rb').read(128) if os.path.isfile(p) else b''
    check('mods_%d.dds in the mod, 128 x 32' % n, h[:4] == b'DDS ' and struct.unpack('<II', h[12:20]) == (32, 128))
print('ALL OK' if not bad else '%d FAIL' % bad)
sys.exit(1 if bad else 0)
