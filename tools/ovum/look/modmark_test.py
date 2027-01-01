"""modmark_test (O.V.U.M. 1.0.0 rc2) - the weapon-mod mark in the GEAR grid.
1. The real lines of GearPage.gek that set the mark (from its "1.0.0 rc2" comment to the Mm SetUIString) run in gekplay, cut
   out into a small UDF of their own (gekplay cannot read the rest of GearPage: arrays), for the mod flags 0..7 and a short name
   and an empty one (" "): Mm/filename has to be none.dds / mods_1..3.dds by the number of mods, the name has to end in "+"
   exactly when mods are fitted and the name is not empty.
2. look_gear.xml (made by make.py from gear_A.py): every item tile Gi/C<n> has the Mm image, 32 x 8, bottom left, at a depth no
   other child of the tile has, starting with none.dds.
3. The three pictures are in the mod: textures/FORESKIN/Addons/OVUM/mods_1..3.dds, 128 x 32.
  python3 modmark_test.py"""
import os, re, shutil, struct, sys, tempfile
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gekplay, lookenv

env = lookenv.Env()
BAD = []


def ok(c, what):
    print(('ok   ' if c else 'FAIL ') + what)
    if not c:
        BAD.append(what)


# ---- 1. the lines of GearPage.gek
src = open(os.path.join(lookenv.REPO, 'ovum', 'NVSE', 'user_defined_functions', 'OVUM', 'GearPage.gek'), encoding='cp1252').read().replace('\r', '').split('\n')
a = next(n for n, l in enumerate(src) if '1.0.0 rc2' in l)
b = next(n for n, l in enumerate(src) if '/Mm/filename' in l)
body = [l for l in src[a:b + 1]]
TMP = tempfile.mkdtemp(prefix='modmark-')
os.makedirs(os.path.join(TMP, 'T'))
open(os.path.join(TMP, 'T', 'Mark.gek'), 'w', encoding='cp1252').write('\n'.join(
    ['Int iHSFOvJ', 'Int iHSFOvMf', 'Int iHSFOvMn', 'String_Var sHSFOvS', 'String_Var sHSFOvT', 'String_Var sHSFOvI', '',
     'Begin Function { iHSFOvJ, sHSFOvS }', '\tLet sHSFOvT := "HUDMainMenu/HSF_Root/T/C0"'] + body +
    ['\tSetUIString (sHSFOvT + "/K/string") (sHSFOvS)', 'End', '']))


class G(gekplay.Player):
    pass


g = G([TMP] + env.udf_dirs, env.ini_dirs)
g.ui.inject('HUDMainMenu/HSF_Root', '<rect name="T"><rect name="C0"><text name="K"><string> </string></text><image name="Mm"><filename>x</filename></image></rect></rect>', 'test')
get = lambda p: g.eval(('cmd', 'GetUIString', [('lit', 'HUDMainMenu/HSF_Root/T/C0/' + p)]), {'env': {}}, 't')
PIC = {0: 'FORESKIN\\Prompt\\none.dds', 1: 'FORESKIN\\Addons\\OVUM\\mods_1.dds', 2: 'FORESKIN\\Addons\\OVUM\\mods_2.dds', 3: 'FORESKIN\\Addons\\OVUM\\mods_3.dds'}
for name in ('Varmint Rifle', ' '):
    for mf in range(8):
        g.aux[('*ovummf', 0)] = float(mf)
        g.run('T\\Mark.gek', (0, name))
        n = bin(mf).count('1')
        pic, nm = get('Mm/filename'), get('K/string')
        ok(pic == PIC[n] and nm.strip() == (name + '+' if n and name != ' ' else name).strip(), 'flags %d, name "%s": mark %s, name "%s"' % (mf, name, pic, nm))
shutil.rmtree(TMP)

# ---- 2. the tile in the look
x = ET.fromstring('<w>' + open(os.path.join(HERE, 'look_gear.xml'), encoding='utf-8').read().split('\n', 1)[1] + '</w>')
gi = [t for t in x.iter('rect') if t.get('name') == 'Gi'][0]
cells = [t for t in gi if t.tag == 'rect' and re.fullmatch(r'C\d+', t.get('name') or '')]
good = 0
for c in cells:
    kids = [k for k in c if k.get('name')]
    mm = [k for k in kids if k.get('name') == 'Mm']
    if len(mm) != 1 or mm[0].tag != 'image':
        continue
    m = mm[0]
    dep = m.findtext('depth')
    same = [k.get('name') for k in kids if k is not m and k.findtext('depth') == dep]
    if (m.findtext('width'), m.findtext('height'), m.findtext('x'), m.findtext('filename')) == ('32', '8', '3', 'FORESKIN\\Prompt\\none.dds') and not same \
            and '<add>-11</add>' in ET.tostring(m.find('y'), encoding='unicode'):
        good += 1
ok(len(cells) == 195 and good == 195, 'look_gear.xml: %d item tiles, %d with the Mm image (32 x 8 at x 3, y _h - 11, own depth, none.dds)' % (len(cells), good))

# ---- 3. the pictures
for n in (1, 2, 3):
    p = os.path.join(lookenv.REPO, 'ovum', 'textures', 'FORESKIN', 'Addons', 'OVUM', 'mods_%d.dds' % n)
    h = open(p, 'rb').read(128) if os.path.isfile(p) else b''
    ok(h[:4] == b'DDS ' and struct.unpack('<II', h[12:20]) == (32, 128), 'mods_%d.dds in the mod, 128 x 32' % n)
print('%d FAIL' % len(BAD) if BAD else 'ALL OK')
sys.exit(1 if BAD else 0)
