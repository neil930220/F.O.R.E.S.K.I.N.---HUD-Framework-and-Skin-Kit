"""A picture of a skin in any state, without the game: FORESKIN's own scripts build the skin (sim.py), draw.py paints it.

    from shot import Stage
    st = Stage(['crt', 'core'], 'CRT', user={'Clock': '12h'})
    st.state(HPCur=80, AmmoClip=21)                 channels; ratios and the like that follow from them are filled in
    st.stock(EnemyName='Legion Assassin')           texts the game itself owns
    st.markers([(75, 0, 1, 18, 120, 0)])            compass: bearing, hostile, quest, picture, metres, 1 = person
    st.settle()                                     fades over
    st.draw(back).save('x.png')

or from the shell, the state in a json file ({"user": {}, "state": {}, "stock": {}, "markers": []}):

    python shot.py <repo> <skin mod folder> <skin> <state.json> <out.png> [x0,y0,x1,y1 [zoom]]"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw
import sim

STOCK = {'EnemyName': 'EnemyHealth/justify_center_text', 'XPGain': 'XPMeter/XPAmount', 'XPLevel': 'XPMeter/XPLastLevel',
         'XPNextLevel': 'XPMeter/XPNextLevel', 'XPLevelUp': 'XPMeter/XPLevelUp', 'SneakText': 'SneakMeter/sneak_nif',
         'RadRateText': 'RadiationMeter/radiation_text_value', 'RadRateLabel': 'RadiationMeter/radiation_text'}

# a new game's quiet state: well, nothing going on
CALM = dict(HPCur=200, HPMax=200, APCur=85, APMax=85, RadValue=0, RadRate=0, ClkHour=14, ClkMin=37, ClkDay=19, ClkMonth=10, ClkYear=2281, PlayerHeading=0,
            LimbHead=1, LimbTorso=1, LimbLArm=1, LimbRArm=1, LimbLLeg=1, LimbRLeg=1, LocAge=999, NtfBAge=999, EnemyKillAge=999, HPRecent=999, APRecent=999,
            AmmoRecent=999, RadRecent=999, LimbHitAge=999, HcWaterLeft=100, HcFoodLeft=100, HcSleepLeft=100, Blink=1, Flicker=0, TgtPromptX=1280, TgtPromptY=880)


class Stage:
    """mods: the skin's folder first, then FORESKIN's; a start script of the skin (NVSE/plugins/scripts/ln_*.txt) runs too"""

    def __init__(self, mods, skin, user=None, h=1440):
        self.s = s = sim.Sim(mods, skin=skin, user=user)
        self.mods, self.skin, self.h = mods, skin, h
        for name, path in STOCK.items():
            a, b = path.split('/')
            if s.comp('HUDMainMenu/' + a) is None:
                s.inject(s.root, '<rect name="%s"><visible>0</visible></rect>' % a)
            s.inject(s.comp('HUDMainMenu/' + a), '<text name="%s"><string> </string></text>' % b)
        s.build()
        self.d = draw.Draw(s, h)
        self.raw = {}
        d = os.path.join(mods[0], 'NVSE', 'plugins', 'scripts')
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else ():
            if f.startswith('ln_') and len(mods) > 1:
                s.script(f)
        self.state(**CALM)
        self.settle()

    # ---- what goes on
    def state(self, **k):
        self.raw.update(k)
        r = self.raw
        d = {}

        def ratio(n, a, b):
            if n not in r and r.get(b):
                d[n] = min(r[a] / r[b], 1.0)
        ratio('HPRatio', 'HPCur', 'HPMax')
        ratio('APRatio', 'APCur', 'APMax')
        d.setdefault('RadRatio', r['RadValue'] / 1000)
        if r.get('WpnClipSize'):
            d['AmmoClipRatio'] = r.get('AmmoClip', 0) / r['WpnClipSize']
        d['LimbMin'] = min(r['Limb' + n] for n in ('Head', 'Torso', 'LArm', 'RArm', 'LLeg', 'RLeg'))
        d['ClkHour12'] = (r['ClkHour'] - 1) % 12 + 1
        d['ClkPM'] = 1 if r['ClkHour'] >= 12 else 0
        if 'ClkAmPm' not in r:
            d['ClkAmPm'] = 'PM' if r['ClkHour'] >= 12 else 'AM'
        for i in range(5):
            t = r.get('Qst%dText' % i)
            if t is not None:
                d['Qst%dLen' % i] = len(t)
                d['Qst%dOn' % i] = 1
        if 'Qst0Text' in r:
            d['QstRows'] = sum('Qst%dText' % i in r for i in range(5))
            d.setdefault('QstOn', 1)
            d.setdefault('QstShow', 1)
        for i in range(4):
            if 'Ntf%dTitle' % i in r:
                d['Ntf%dOn' % i] = 1
                d['Ntf%dHasSub' % i] = 1 if r.get('Ntf%dSub' % i, '').strip() else 0
        for n in ('Water', 'Food', 'Sleep'):
            d['Hc%s' % n] = (100 - r['Hc%sLeft' % n]) * 10
        d['WpnCnd'] = round(r.get('WpnCndRatio', 0) * 100)
        d.update({a: b for a, b in r.items()})
        self.s.set(**d)

    def ammo(self, edid, name):
        """the ammo in the weapon; its name channels come from FORESKIN's own script"""
        s = self.s
        s.ammo = sim.Form(edid, name)
        s.call(s.compilescript('FORESKIN\\DxAmmo.gek'), [])
        for n in ('AmmoName', 'AmmoNameUp', 'AmmoBaseUp', 'AmmoVarUp', 'AmmoHasVar'):
            self.raw[n] = s.root.traits['_HSF+' + n]

    def stock(self, **k):
        for n, v in k.items():
            self.s.setuistring('HUDMainMenu/%s/string' % STOCK[n], v)

    def markers(self, rows, widget='Compass'):
        """as MarkerTick.gek writes them"""
        p = 'HUDMainMenu/HSF_Root/HSF_Skin/HSF_%s/' % widget
        s = self.s
        tex = s.getuistring(p + '_mt')[1:]
        for i in range(int(s.getuifloat(p + '_mn'))):
            m = p + 'M%d/' % i
            if i >= len(rows):
                s.setuifloat(m + '_v', 0)
                continue
            b, host, quest, pic, dist, kind = rows[i]
            s.setuifloat(m + '_p', kind)
            v = s.getuifloat(p + '_ms%d' % kind)
            if v > 0:
                s.setuifloat(m + 'width', v)
                s.setuifloat(m + 'height', v)
                s.setuifloat(m + 'y', s.getuifloat(p + '_my%d' % kind))
                s.setuifloat(m + '_ox', s.getuifloat(p + '_mo%d' % kind))
            for k, v in (('_b', b), ('_c', host), ('_q', quest), ('_v', 1)):
                s.setuifloat(m + k, v)
            s.setuistring(m + 'filename', tex + '%d.dds' % pic)

    def moves(self):
        """what StockTick.gek does for a prompt of another type (TgtPrmSet): MoveX.<Type> / MoveY.<Type> of the skin's widgets"""
        s, w, t = self.s, 'HUDMainMenu/HSF_Root/HSFTyW/_', int(self.s.getuifloat('HUDMainMenu/_HSF+TgtPrmSet'))
        if t < 0 or s.comp(w[:-2]) is None:
            return
        for i in range(int(s.getuifloat(w + 'n'))):
            p = 'HUDMainMenu/HSF_Root/HSF_Skin/HSF_%s/_' % s.getuistring(w + 'w%d' % i)[1:]
            for a in 'xy':
                s.setuifloat(p + 't' + a, s.getuifloat(p + 't%d%s' % (t, a)))

    def settle(self, n=60, ms=60):
        for _ in range(2):
            self.s.tick(0, 6)
        self.moves()
        self.s.tick(ms, n)
        f = self.s.compilescript('FORESKIN\\PromptLayout.gek')
        for _ in range(2):
            self.s.call(f, [])
            self.s.tick(0, 6)

    def draw(self, back=None, only=None):
        if back is None:
            back = np.full((self.h, self.h * 16 // 9, 3), (112, 104, 90), np.uint8)
        return Image.fromarray(self.d.frame(np.asarray(back), only))


def main():
    repo, mod, skin, state, out = sys.argv[1:6]
    j = json.load(open(state))
    st = Stage([mod, os.path.join(repo, 'core')], skin, j.get('user'))
    st.state(**j.get('state', {}))
    st.stock(**j.get('stock', {}))
    st.markers(j.get('markers', []))
    st.settle()
    im = st.draw()
    if len(sys.argv) > 6:
        im = im.crop(tuple(int(v) for v in sys.argv[6].split(',')))
    if len(sys.argv) > 7:
        z = float(sys.argv[7])
        im = im.resize((round(im.size[0] * z), round(im.size[1] * z)), Image.LANCZOS)
    im.save(out)
    for e in st.s.errors:
        print('ERROR', e)
    for m in sorted(st.s.missing):
        print('MISSING', m)
    for ln in st.s.log:
        if re.search(r'cannot|must|not a |required|too many|bigger|skipped', ln):
            print('LOG', ln)


if __name__ == '__main__':
    main()
