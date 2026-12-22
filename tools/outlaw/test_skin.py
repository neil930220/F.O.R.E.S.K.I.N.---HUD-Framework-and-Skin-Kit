"""Builds the skin once for every value of every option, with everything on the screen at once: does FORESKIN complain, is a picture
missing, does the option change anything?     python test_skin.py <repo> <stand-in map folder> [folder for the pictures]"""
import os
import re
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image

from scenes import cards, effects, look, night, place, quest, stage, weapon, P, T

R = os.path.abspath(sys.argv[1])
STAND = sys.argv[2]                                    # folder made by standin.py
OUT = sys.argv[3] if len(sys.argv) > 3 else None


def busy(st):
    """everything on the screen at once"""
    night(st)
    st.s.things += [T('place', 3000, -3000, marker=2), T('door', 1500, 1500), T('person', -1500, -1500)]
    st.state(HPCur=40, RadRate=0, HcIsActive=1, WpnCndRatio=.4, StIsSneaking=1, SneakLevel=2, SneakMeter=2, EnemyKillAge=.2, XPIsActive=1, ExplIsActive=1, ExplScreenX=1500, ExplScreenY=900,
             **effects((P + 'prompt_item.dds', 0, .8), (P + 'prompt_item.dds', 1, .3), (P + 'prompt_item.dds', 0, .5), (P + 'prompt_item.dds', 0, .5), (P + 'prompt_item.dds', 0, .5), (P + 'prompt_item.dds', 0, .5)))
    st.state(**cards(('Saving', '', 1, 1), ('Stimpak x3', 'Added', 3, 3, P + 'prompt_item.dds'), ('Goodsprings', 'Discovered', 5, 5), ('Karma lost', '', 6, 6)))
    st.state(NtfBOn=1, NtfBAge=1, NtfBKind=1, NtfBTitle='Quest completed', NtfBName='Ghost Town Gunfight', NtfBNameUp='GHOST TOWN GUNFIGHT', **look('Open', 'Ammunition Box', TgtLocked=1, TgtLockLevel=50, TgtLockText='Average'))
    st.stock(XPGain='50')


SOME = {                                               # options that need another state to be seen
    'VitShow': dict(HPCur=200, APCur=85, StInCombat=0, LimbLArm=1, LimbHead=1, LimbTorso=1, HPRecent=9, RadRecent=9), 'BoxShow': dict(WpnIsOut=0), 'Clock': dict(StInCombat=0),
    'PlaceShow': dict(LocAge=60), 'Dead': dict(HPCur=0), 'TrackerMode': dict(QstAge=60, QstShow=0), 'AmmoLow': dict(AmmoClip=2, WpnClipSize=5),
    'FontScript': dict(LocName='Goodsprings'), 'HpLow': dict(HPCur=30, HPMax=200), 'NtfSeconds': dict(Ntf1Age=2.7, Ntf2Age=3.2), 'TopRow': dict(RadRecent=9), 'Mate': dict(StInCombat=0, HPCur=200)}


def shot(job):
    name, value, state = job
    st = stage(R, STAND, {name: value} if name else None)
    busy(st)
    st.state(**state)
    if name == 'Mate':
        st.s.mates[0].hp = 1.0
    st.settle()
    st.s.caps += 30
    st.settle(12)
    im = st.draw().convert('RGB')
    says = [x for x in st.s.log if re.match(r'\[\w+\]', x) and 'IfSetting does not match' not in x and ', Fit mode ' not in x] + [x for x in st.s.errors]
    says += ['no picture ' + x for x in sorted(st.s.missing) if not re.match(r'font [1-8]$', x)]              # (the game's own fonts are not here)
    if OUT:
        im.resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, '%s_%s.jpg' % (name or 'as_it_is', re.sub(r'\W', '_', value))), quality=88)
    return np.asarray(im.resize((640, 360), Image.BOX)).astype(int), says


def values(kind, spec, default):
    if kind == 'choice':
        v = spec.split(',')
        return [x for x in (v[:2] if v[1:2] == ['7'] else v) if x != default]                  # (a font: one other will do)
    if kind == 'toggle':
        return ['0' if default == '1' else '1']
    if kind == 'slider':
        return [x for x in spec.split(',')[:2] if x != default]
    if kind == 'color':
        return ['80,255,120']
    if kind == 'folder':
        d = os.path.join(R, 'outlaw', *spec.split(',')[0].split('/'))
        return [x for x in sorted(os.listdir(d)) if x != default]
    return []


if __name__ == '__main__':
    if OUT:
        os.makedirs(OUT, exist_ok=True)
    jobs = [('', '', {})]
    for ln in open(os.path.join(R, 'outlaw', 'config', 'FORESKIN', 'Skins', 'Outlaw', 'skin.ini')):
        m = re.match(r'Option\d+=(.*)', ln)
        if m:
            name, _, kind, spec, default = [x.strip() for x in m.group(1).split('|')]
            jobs += [(name, v, SOME.get(name, {})) for v in values(kind, spec, default)]
    bad = 0
    n, of = [int(x) for x in os.environ.get('PART', '1/1').split('/')]                # PART=2/3: the second third of the options
    jobs = jobs[:1] + jobs[1:][n - 1::of]
    with Pool(4) as p:
        res = p.map(shot, jobs, chunksize=1)
        rest = {n: (('Mate' if n == 'Mate' else ''), 'Always' if n == 'Mate' else 'base', s) for n, _, s in jobs if s}
        extra = dict(zip(rest, p.map(shot, rest.values(), chunksize=1)))
    for (n, v, s), (im, says) in zip(jobs, res):
        ref = res[0][0] if not s else extra[n][0]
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
