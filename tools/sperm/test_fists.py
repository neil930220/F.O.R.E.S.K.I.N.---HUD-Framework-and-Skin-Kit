#!/usr/bin/env python3
"""Fist weapons whose first model is the pair as worn on both hands (Love Tap, Plunkett's Valid Points, Holotag Fist): S.P.E.R.M. has to
show the model on the ground, for the weapon icon and for the item picture. Every other weapon keeps its first model.
    python3 tools/sperm/test_fists.py        needs no game files: the models are made up. The planted faults have to be found."""
import os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
FIST, SPEAR, RIFLE = 0, 2, 5                       # the weapon's animation type

# a model: boxes (low corner, high corner)
WORN = [((-55, -4, 0), (-49, 4, 5)), ((49, -4, 0), (55, 4, 5))]         # 110 x 8
DUSTER = [((-5, -3, 0), (5, 3, 2))]
GLOVES = [((-20, -4, 0), (-8, 4, 8)), ((8, -4, 0), (20, 4, 8))]         # 40 x 8: the widest pair but these three
STICK = [((-60, -2, 0), (60, 2, 4))]
MODELS = {'worn': WORN, 'duster': DUSTER, 'gloves': GLOVES, 'stick': STICK, 'broken': None}
# name: (animation type, first model, model on the ground, the one to be shown)
WEAPONS = {'LoveTap': (FIST, 'worn', 'duster', 'duster'), 'BoxingGloves': (FIST, 'gloves', 'duster', 'gloves'), 'Spear': (SPEAR, 'stick', 'duster', 'stick'),
           'Rifle': (RIFLE, 'stick', 'duster', 'stick'), 'OnlyWorn': (FIST, 'worn', None, 'worn'), 'NotThere': (FIST, 'worn', 'lost', 'worn'),
           'Broken': (FIST, 'broken', 'duster', 'broken'), 'BrassKnuckles': (FIST, None, 'duster', 'duster')}
FAULTS = {'all wide pairs': ('> 10 *', '> 4 *'), 'other weapons too': ("r.get('anim', 0) != 0 or ", ''), 'a lost model': (' or g not in src', '')}


def play(app):
    sys.path.insert(0, app)
    import numpy as np
    import loadorder, nif, render

    class Model:
        """what the pictures ask of a model"""
        def __init__(s, data):
            s.boxes = MODELS[data.decode()]
            if s.boxes is None:
                raise ValueError('no model')
            s.root, s.types = 0, ['none']

        def walk(s, skip=None):
            for i, (a, b) in enumerate(s.boxes):
                v = np.array([[(a, b)[x][0], (a, b)[y][1], (a, b)[z][2]] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
                yield '/root/part%d' % i, 'NiTriShape', v, np.array([(p, q, r) for p in range(8) for q in range(p) for r in range(q)])

        def shapes3d(s, skip=None):
            return [dict(path=p, v=v, n=None, uv=None, tris=t, tex='', alpha=None, blend=None) for p, _, v, t in s.walk()]
    nif.Nif = Model

    class Source(dict):
        plugins = []

        def read(s, k):
            return s[k]
    key = lambda m: 'meshes\\%s.nif' % m
    src = Source({key(m): m.encode() for m in MODELS})
    items = {(0, i): dict(type='WEAP', edid=e, name=e, anim=a, dflags=0, models={k: v and v + '.nif' for k, v in (('MODL', m), ('MOD4', g))})
             for i, (e, (a, m, g, _)) in enumerate(WEAPONS.items())}
    import ibatch, sperm, wbatch, weapons
    got = {}
    loadorder.items = lambda src, log=None: items
    sperm.open_source, sperm.missing = lambda spec: src, lambda spec: None
    sperm.run_weapons = lambda spec, src, a, its: got.update(icon={e: k for e, (k, _) in weapons.collect(src, its).items()})
    sperm.run_items = lambda spec, src, a, t0, its: got.update(item={r['edid']: ibatch.model_key(ibatch.picture_key(r)) for r in its.values()})
    sys.argv = ['sperm.py', '--data', app, '--plugins', os.devnull, '--quality', '168']
    sperm.main()
    bad = 0
    for e, (_, _, _, want) in WEAPONS.items():
        for what in ('icon', 'item'):
            ok = got[what].get(e) == key(want)
            bad += not ok
            print('%s %-14s %s: %s' % ('ok ' if ok else 'BAD', e, 'weapon icon ' if what == 'icon' else 'item picture', got[what].get(e)))
    full = float((np.asarray(wbatch.make(Model(src.read(got['icon']['LoveTap'])), FIST, {})) > 40).mean())
    bad += full < .05
    print('%s LoveTap        its icon is %.1f percent filled' % ('ok ' if full >= .05 else 'BAD', full * 100))
    _, _, _, sx, sy = ibatch.measure_key(src.read, 'wl:' + got['item']['LoveTap'])
    bad += sx > 20
    print('%s LoveTap        its item picture is made for %.0f x %.0f' % ('ok ' if sx <= 20 else 'BAD', sx, sy))
    return bad


def main():
    from test_stop import app
    folder = app()
    run = lambda f: subprocess.run([sys.executable, os.path.abspath(__file__), f], capture_output=True, text=True)
    p = run(folder)
    print(p.stdout + p.stderr[-1500:], end='')
    bad = p.returncode
    for name, (a, b) in FAULTS.items():
        d = tempfile.mkdtemp(prefix='sperm_fault_') + '/app'
        shutil.copytree(folder, d)
        s = open(d + '/weapons.py', encoding='utf-8').read()
        if s.count(a) != 1:
            print('BAD planted fault "%s": nothing to change' % name)
            bad = 1
            continue
        open(d + '/weapons.py', 'w', encoding='utf-8').write(s.replace(a, b))
        q = run(d)
        hit = [l for l in q.stdout.splitlines() if l.startswith('BAD')] or q.stderr.splitlines()[-1:]
        print('%s planted fault "%s": %s' % ('ok ' if q.returncode else 'BAD', name, hit[0] if q.returncode else 'not found'))
        bad |= not q.returncode
    return bad


if __name__ == '__main__':
    sys.exit(bool(play(sys.argv[1]) if len(sys.argv) > 1 else main()))
