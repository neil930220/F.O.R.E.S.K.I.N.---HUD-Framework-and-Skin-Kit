"""Shared set-up: the stage with the dynamo in the left hand, and the MO2 file source with our own files on top."""
import os, sys, time
import numpy as np
import fp, pose
from fp import HERE

MOD = os.path.abspath(os.path.join(HERE, '..'))
NODE = 'JERKAttachPointL'
PROP = 'meshes\\jerk\\kinetic.nif'


class Source:
    """our mod folder first, then the game's files"""

    def __init__(self, base=None):
        self.base, self.own = base, {}
        self.cache = os.environ.get('JERK_CACHE')                           # a scratch folder for files already read
        for top in ('meshes', 'textures'):
            for d, _, fs in os.walk(os.path.join(MOD, top)):
                for f in fs:
                    p = os.path.join(d, f); self.own[os.path.relpath(p, MOD).replace('/', '\\').lower()] = p

    def _kept(self, k):
        return self.cache and os.path.join(self.cache, k.replace('\\', '#'))

    def _base(self):
        if self.base is None: self.base = fp.game_source()
        return self.base

    def __contains__(self, k):
        k = k.replace('/', '\\').lower()
        return k in self.own or bool(self.cache and os.path.exists(self._kept(k))) or k in self._base()

    def read(self, k):
        k = k.replace('/', '\\').lower()
        if k in self.own: return open(self.own[k], 'rb').read()
        f = self._kept(k)
        if f and os.path.exists(f): return open(f, 'rb').read()
        d = self._base().read(k)
        if f: os.makedirs(self.cache, exist_ok=True); open(f, 'wb').write(d)
        return d


def stage(attach, glove=False, prop=PROP, src=None):
    src = src or Source()
    st = fp.Stage(src, arms=fp.GLOVE if glove else fp.ARMS)
    st.insert_node('Bip01 L Hand', NODE, attach); st.attach(NODE, prop)
    return st
