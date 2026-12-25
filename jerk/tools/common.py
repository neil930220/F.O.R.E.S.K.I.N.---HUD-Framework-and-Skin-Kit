"""Shared set-up: the stage with the dynamo in the left hand, and the MO2 file source with our own files on top."""
import os, sys, time
import numpy as np
import fp, pose
from fp import HERE

MOD = os.path.abspath(os.path.join(HERE, '..'))
NODE = 'JERKAttachPointL'                                                # the battery's
NODE_R = 'JERKAttachPointR'                                              # the generator's
PROP = 'meshes\\jerk\\kinetic.nif'
BATTERY = 'meshes\\jerk\\battery.nif'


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


def standin(n=20, seg=1.5):
    """a plain box with the battery's sizes and names, until battery.nif is there"""
    from types import SimpleNamespace as NS
    from scene import Node
    root = Node('JERKBattery', np.eye(4)); nodes, shapes = [root], []

    def box(name, lo, hi, uv, parent=root, at=None):
        if parent is None:
            nd = Node(name, np.eye(4), root)
            if at is not None: nd.rest[:3, 3] = at; nd.local = nd.rest.copy()
            root.kids.append(nd); nodes.append(nd)
        else: nd = parent
        v, nn, ta, t = [], [], [], []
        for k in range(3):
            for s in (-1, 1):
                a, b = (k + 1) % 3, (k + 2) % 3; e = np.zeros(3); e[k] = s; f = np.zeros(3); f[a] = 1; g = np.cross(e, f); o = len(v)
                for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    c = e + p * f + q * g; v.append([(lo[j] + hi[j]) / 2 + c[j] * (hi[j] - lo[j]) / 2 for j in range(3)]); nn.append(e); ta.append(f)
                t += [[o, o + 1, o + 2], [o, o + 2, o + 3]]
        v, nn, ta = [np.array(x, 'f4') for x in (v, nn, ta)]
        shapes.append(NS(name=name + 'Mesh', node=nd, v=v, n=nn, tan=ta, bit=np.cross(nn, ta), uv=np.tile(np.array(uv, 'f4'), (len(v), 1)), col=None, tris=np.array(t, 'i4'),
                         tex=['textures\\JERK\\kinetic.dds', '', ''], alpha_flags=0, alpha_thr=128, f1=2181038081, skin=None,
                         mat=dict(spec=np.array([.3, .3, .3], 'f4'), emis=np.zeros(3, 'f4'), gloss=10.0, alpha=1.0, mult=1.0)))
    box('JERKBatteryBody', (-1.6, -1.15, -4.2), (1.6, 1.15, 5.2), (0.3, 0.35))
    box('JERKBatterySocket', (0.3, -0.4, 5.2), (1.1, 0.4, 6.6), (0.6, 0.6)); box('JERKBatteryPole', (-1.1, -0.4, 5.2), (-0.3, 0.4, 5.8), (0.6, 0.6))
    for i in range(n): box('##JERKCable%02d' % (i + 1), (-.16, -.16, -seg / 2), (.16, .16, seg / 2), (0.02, 0.02), None, (0.7, 0, 6.6 + seg * (i + .5)))
    box('##JERKPlug', (-.45, -.45, -1.4), (.45, .45, 0), (0.6, 0.6), None, (0.7, 0, 6.6 + n * seg + 1.4))
    return NS(label='standin battery', root=root, shapes=shapes, all_nodes=lambda: list(nodes))


def stage(glove=False, prop=PROP, src=None, battery=None):
    """both hands: the battery in the left one, the generator in the right one; props[0] is the generator"""
    src = src or Source()
    st = fp.Stage(src, arms=fp.GLOVE if glove else fp.ARMS)
    st.insert_node('Bip01 R Hand', NODE_R); st.attach(NODE_R, prop)
    st.insert_node('Bip01 L Hand', NODE); st.battery = st.attach(NODE, battery or (BATTERY if BATTERY in src else standin()))
    return st
