"""chat/no-vui into the MO2 dev mod "FORESKIN (dev)", as small text patches on whatever versions are there
(other branches' files stay as they are). Idempotent.   python3 tools/no_vui/patch_dev.py   (from the repo root)
- menus/main/hud_main_menu.xml (also when hidden in MO2: .mohidden): the UIBase.xml include goes
- uio/public/FORESKIN.txt: + FORESKIN/UIBase.xml with the condition "VUI+ is installed"
- Text.gek, Compass.gek, Loader.gek: Font=VUI falls back to game font 3 without VUI+"""
import os, shutil, hashlib, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = R
while not os.path.isdir(os.path.join(BASE, 'game', 'mods')) and BASE != '/':
    BASE = os.path.dirname(BASE)
CORE = os.path.join(BASE, 'game', 'mods', 'FORESKIN (dev)')
ATTIC = os.path.join(BASE, 'HSF_dev_attic')
STAMP = time.strftime('%Y%m%d-%H%M%S')
BAK = os.path.join(ATTIC, 'incoming', 'bak_novui_' + STAMP)
U = 'NVSE/user_defined_functions/FORESKIN/'
OLDF = '<font><copy src=%qglobals%q trait=%q_VUI+HudMainFont%q/></font>'
FB = '<copy src=%qglobals%q trait=%q_VUI+HudMainFont%q/><add><copy src=%qglobals%q trait=%q_VUI+HudMainFont%q/><lt>1</lt><mul>3</mul></add>'
done = []

def rd(p): return open(p, newline='').read()
def wr(p, s):
    os.makedirs(BAK, exist_ok=True); shutil.copy2(p, os.path.join(BAK, os.path.basename(p)))
    open(p + '.new', 'w', newline='').write(s); os.replace(p + '.new', p)
    done.append(os.path.basename(p)); print('patched', os.path.relpath(p, CORE), hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16])

# 1. the HUD file
for name in ('hud_main_menu.xml', 'hud_main_menu.xml.mohidden'):
    p = os.path.join(CORE, 'menus/main', name)
    if not os.path.exists(p): continue
    s = rd(p)
    nl = '\r\n' if '\r\n' in s else '\n'
    inc = '\t<include src="FORESKIN\\UIBase.xml"/>' + nl
    if inc in s: wr(p, s.replace(inc, '\t<!-- FORESKIN\\UIBase.xml: UIO adds it when VUI+ is installed (uio\\public\\FORESKIN.txt) -->' + nl, 1))
    else: print('ok     ', name, '(no UIBase include)')

# 2. the UIO list
p = os.path.join(CORE, 'uio/public/FORESKIN.txt')
src = rd(os.path.join(R, 'core/uio/public/FORESKIN.txt'))
if os.path.exists(p) and rd(p) == src: print('ok      uio/public/FORESKIN.txt')
elif os.path.exists(p): wr(p, src)
else:
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', newline='').write(src); done.append('FORESKIN.txt (new)'); print('new     uio/public/FORESKIN.txt')

# 3. the font fallback
for f in ('Text.gek', 'Compass.gek'):
    p = os.path.join(CORE, U + f); s = rd(p)
    if OLDF in s: wr(p, s.replace(OLDF, '<font>' + FB + '</font>'))
    else: print('ok     ', f)
p = os.path.join(CORE, U + 'Loader.gek'); s = rd(p)
if OLDF in s or '<_vf><copy src=%qglobals%q trait=%q_VUI+HudMainFont%q/></_vf>' in s:
    nl = '\r\n' if '\r\n' in s else '\n'
    old = '<_vf><copy src=%qglobals%q trait=%q_VUI+HudMainFont%q/></_vf></rect>"'
    assert old in s
    i = s.rfind(nl, 0, s.index(old)) + len(nl)
    s = s[:i] + '\tsHSFPre = Sv_Construct "' + FB + '"' + nl + s[i:]
    s = s.replace(old, '<_vf>%z</_vf></rect>" sHSFPre', 1)
    out = []
    for l in s.split(nl):
        if OLDF in l: l = l.replace(OLDF, '<font>%z</font>').rstrip() + ' sHSFPre'
        out.append(l)
    wr(p, nl.join(out))
else: print('ok      Loader.gek')

if done:
    with open(os.path.join(ATTIC, 'DEPLOYED.txt'), 'a') as f:
        f.write('%s  chat/no-vui - ONLY text patches in FORESKIN (dev): %s (tools/no_vui/patch_dev.py: UIBase.xml through UIO when VUI+ is installed, Font=VUI falls back to font 3); backup HSF_dev_attic/incoming/bak_novui_%s\n' % (STAMP, ', '.join(done), STAMP))
