"""Builds the skin once for every value of every option, with everything on the screen at once: does FORESKIN complain, is a picture
missing, does the option change anything?     python test_skin.py <repo> [folder for the pictures]"""
import os
import re
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'hudsim'))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image

from shot import Stage

R = os.path.abspath(sys.argv[1])
OUT = sys.argv[2] if len(sys.argv) > 2 else None
P = 'FORESKIN\\Prompt\\'
BUSY = dict(
    HPCur=92, APCur=40, RadValue=420, RadRate=1.5, RadRecent=0, HPRecent=0, HcIsActive=1, HcWaterLeft=62, HcFoodLeft=35, HcSleepLeft=80, LimbLArm=0, LimbHead=.4,
    AmmoClip=5, WpnClipSize=24, AmmoReserve=150, AmmoUsesAmmo=1, WpnIsOut=1, WpnHasCnd=1, WpnCndRatio=.4, WpnHasIcon=1, WpnIconDetail='FORESKIN\\WeaponDetail\\Right\\WeapNVServiceRifle.dds',
    ArmorHasCnd=1, ArmorCnd=87, ArmorCndRatio=.87, HelmetHasCnd=1, HelmetCnd=60, HelmetCndRatio=.6, DtValue=12, BreathIsActive=0, Flicker=2, StInCombat=1, ClkHour=16,
    StIsSneaking=1, SneakLevel=2, LocAge=2, LocNameUp='GOODSPRINGS', LocAreaUp='MOJAVE WASTELAND', LocHasArea=1,
    QstNameUp='THEY WENT THAT-A-WAY', Qst0Text='Follow the trail of the men who tried to kill you.', Qst1Text='Ask about the Great Khans in Primm.', Qst1Done=1, QstAge=1,
    Ntf0Title='Stimpak x3', Ntf0Sub='Added', Ntf0Cat=3, Ntf0Icon=P + 'prompt_container.dds', Ntf0Age=.5, Ntf0Glyph=3, Ntf1Title='Goodsprings', Ntf1Sub='Discovered', Ntf1Cat=5, Ntf1Glyph=5, Ntf1Age=1.6,
    Ntf2Title='Saving', Ntf2Cat=1, Ntf2Spin=1, Ntf2Glyph=1, Ntf2Age=2.4, Ntf3Title='Karma lost', Ntf3Cat=6, Ntf3Glyph=6, Ntf3Age=3.6,
    NtfBOn=1, NtfBAge=1, NtfBKind=1, NtfBTitle='QUEST COMPLETED', NtfBName='Ghost Town Gunfight',
    XPIsActive=1, XPRatio=.7, EnemyIsActive=1, EnemyScreenX=1500, EnemyScreenY=640, EnemyHPRatio=.6,
    TgtOn=1, TgtHasIcon=1, TgtHasName=1, TgtName='Ammunition Box', TgtKey='E)', TgtAction='Open', TgtLocked=1, TgtLockLevel=50, TgtLockSkill=32, TgtHasBadge=1,
    TgtIcon=P + 'prompt_container.dds', TgtBadge=P + 'state_locked.dds')
MELEE = dict(AmmoUsesAmmo=0, BreathIsActive=1, BreathRatio=.5, BreathSec=12)            # the small box, and under water


def shot(job):
    name, value, state = job
    st = Stage([os.path.join(R, 'crt'), os.path.join(R, 'core')], 'CRT', user={name: value} if name else None)
    st.ammo('Ammo556mmArmorPiercing', '5.56mm, Armor Piercing')
    st.state(**BUSY)
    st.state(**state)
    st.stock(EnemyName='POWDER GANGER', XPGain='+50', XPLevel='4', XPNextLevel='5', SneakText='CAUTION', RadRateText='+2', RadRateLabel='RADS')
    st.markers([(0, 0, 0, 1, 100, 0), (20, 0, 1, 18, 120, 0), (-15, 1, 0, 19, 30, 1)])
    st.settle()
    im = st.draw().convert('RGB')
    says = [x for x in st.s.log if re.match(r'\[\w+\]', x) and 'IfSetting does not match' not in x and ', Fit mode ' not in x] + [x for x in st.s.errors if 'IsInInterior' not in x]
    says += ['no picture ' + x for x in sorted(st.s.missing) if not re.match(r'font [1-8]$', x)]              # (the game's own fonts are not here)
    if OUT:
        im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, '%s_%s.jpg' % (name or 'as_it_is', re.sub(r'\W', '_', value))), quality=88)
    return np.asarray(im.resize((640, 360), Image.BOX)).astype(int), says


def values(kind, spec, default):
    if kind == 'choice':
        v = re.split(r'[ ,]+', spec)
        return [x for x in (v[:2] if v[1:2] == ['7'] else v) if x != default]                  # (a font: one other will do)
    if kind == 'toggle':
        return ['0' if default == '1' else '1']
    if kind == 'slider':
        return [x for x in spec.split(',')[:2] if x != default]
    if kind == 'color':
        return ['80,255,120']
    if kind == 'folder':
        d = os.path.join(R, 'crt', *spec.split(',')[0].split('/'))
        return [x for x in sorted(os.listdir(d)) if x != default]
    return []


if __name__ == '__main__':
    if OUT:
        os.makedirs(OUT, exist_ok=True)
    jobs = [('', '', {}), ('', 'melee', MELEE)]
    for ln in open(os.path.join(R, 'crt', 'config', 'FORESKIN', 'Skins', 'CRT', 'skin.ini')):
        m = re.match(r'Option\d+=(.*)', ln)
        if m:
            name, _, kind, spec, default = [x.strip() for x in m.group(1).split('|')]
            state = MELEE if name == 'ShowMelee' else dict(WpnIsOut=0) if name == 'AmmoShow' else dict(HPCur=200, APCur=85, StInCombat=0, RadRate=0, HPRecent=9, RadRecent=9) if name == 'VitShow' else {}
            jobs += [(name, v, state) for v in values(kind, spec, default)]
    base = {}
    bad = 0
    with Pool(4) as p:
        res = p.map(shot, jobs, chunksize=1)
        extra = {str(s): shot(('', 'base', s)) for _, _, s in jobs if s and s != MELEE}
    for (n, v, s), (im, says) in zip(jobs, res):
        ref = res[0][0] if not s else res[1][0] if s == MELEE else extra[str(s)][0]
        d = np.abs(im - ref).max(2) > 12
        note = ''
        if n and not d.any():
            note = '  (looks the same in this state)'
        yx = np.argwhere(d)
        where = '%4d,%4d - %4d,%4d' % (*(yx.min(0)[::-1] * 4), *(yx.max(0)[::-1] * 4 + 4)) if len(yx) else '-'
        print('%-16s %-12s %6d  %s%s' % (n, v, d.sum(), where, note))
        for x in says:
            bad += 1
            print('      ' + x)
    print('%d builds, %s' % (len(jobs), 'all fine' if not bad else '%d to look at' % bad))
