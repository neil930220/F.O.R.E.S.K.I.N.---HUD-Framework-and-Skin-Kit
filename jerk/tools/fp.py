"""The first-person stage: the 1st-person skeleton, the player's arms and hands, and props hung on a new node under a
bone (what InsertNode + AttachModel do in the game), posed by layered KFs and by our own pose dictionaries.

Space: the skeleton root's. Camera1st rests at (0, -3.74, 118) without rotation, so "camera space" here is x right,
y forward, z up from there, the same axes as the prop's."""
import os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene, kf  # noqa: E402
from scene import quat_mat, trs  # noqa: E402

GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game'))
SKELETON = 'meshes\\characters\\_1stperson\\skeletonem.nif'           # Enhanced Movement's (its script sets the ini)
MALE = 'meshes\\characters\\_male\\'
ARMS = (MALE + 'upperbody.nif', MALE + 'lefthand1st.nif', MALE + 'righthand1st.nif')
GLOVE = (MALE + 'upperbody.nif', MALE + 'lefthandpipboyglove1st.nif', MALE + 'righthand1st.nif', 'meshes\\pipboy3000\\pipboyarm.nif')
SUFFIX = '_JERK'
SKIP = ('bodycaps', 'limbcaps', 'meatneck', 'meathead', 'neckseam', 'glow', 'glare', 'static', 'lighteffect', 'screenlit', 'needleglass',
        '##pipclock', '##piprad', '##piph2o', '##pipfod', '##pipslp')


def game_source():
    """the files as the game sees them (MO2's selected profile), read only"""
    import loadorder, batch as wb
    prof = 'Default'
    for line in open(os.path.join(GAME, 'ModOrganizer.ini'), encoding='utf-8', errors='replace'):
        m = re.match(r'selected_profile=@ByteArray\((.*)\)', line.strip())
        if m: prof = m.group(1)
    return loadorder.MO2(GAME, prof, wb.find_data())


def vfov(setting, base=4 / 3):
    """vertical angle of an ini FOV value: taken as horizontal on a 4:3 picture, wider screens see more at the sides"""
    return np.degrees(2 * np.arctan(np.tan(np.radians(setting) / 2) / base))


def mat_quat(R):
    """3x3 -> (w, x, y, z)"""
    K = np.array([[R[0, 0] + R[1, 1] + R[2, 2], 0, 0, 0],
                  [R[2, 1] - R[1, 2], R[0, 0] - R[1, 1] - R[2, 2], 0, 0],
                  [R[0, 2] - R[2, 0], R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0],
                  [R[1, 0] - R[0, 1], R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1]]]) / 3
    w, v = np.linalg.eigh(K, UPLO='L')
    q = v[:, -1]
    return q if q[0] >= 0 else -q


def decompose(m):
    s = float(np.cbrt(np.linalg.det(m[:3, :3]))) or 1.0
    return m[:3, 3].copy(), m[:3, :3] / s, s


def plain(name):
    """a prop node's name without the ## and the suffix AttachModel adds"""
    n = name.lower()
    if n.endswith(SUFFIX.lower()): n = n[:-len(SUFFIX)]
    return n.lstrip('#')


class Stage:
    def __init__(self, src, arms=ARMS, skeleton=SKELETON, log=print):
        self.src, self.log = src, log
        self.skel = scene.Model(src.read(skeleton), skeleton)
        self.parts = []
        for a in arms:
            if a in src: self.parts.append(scene.Model(src.read(a), a))
            else: log('missing body part %s' % a)
        self.named = {}
        for nd in self.skel.all_nodes(): self.named.setdefault(nd.name.lower(), nd)
        self.props, self.prop_nodes = [], {}
        # the Pip-Boy is a rigid model the game hangs on the forearm's twist bone
        self.hung = [m for m in self.parts if 'pipboyarm' in m.label.lower()]
        for m in self.hung:
            hook = self.named['bip01 l foretwist']; m.root.parent = hook; hook.kids.append(m.root)
        self.skel.update()

    def insert_node(self, parent, name, local=None):
        """InsertNode: an empty node under a bone; local = its rest transform"""
        nd = scene.Node(name, np.eye(4) if local is None else np.asarray(local, float), self.named[parent.lower()])
        nd.parent.kids.append(nd); self.named[name.lower()] = nd
        self.skel.nodes['+' + name] = nd
        self.skel.update()
        return nd

    def attach(self, node, model):
        """AttachModel: a NIF (load order path, file on disk, or a ready model) under a node"""
        if isinstance(model, str):
            if os.path.exists(model): model = scene.Model(open(model, 'rb').read(), model)
            else:
                p = model.replace('/', '\\').lower().lstrip('\\')
                if not p.startswith('meshes\\'): p = 'meshes\\' + p
                model = scene.Model(self.src.read(p), p)
        hook = self.named[node.lower()]
        model.root.parent = hook; hook.kids.append(model.root)
        self.props.append(model)
        for nd in model.all_nodes(): self.prop_nodes.setdefault(plain(nd.name), nd)
        self.skel.update()
        return model

    def node(self, name):
        return self.named.get(name.lower()) or self.prop_nodes.get(plain(name))

    def pose(self, layers=(), extra=None):
        """layers: [(Sequence, time)], per node the highest priority wins (a later layer on a tie); extra: our own
        {node: (translation, quat, scale)}, any part None = rest, over everything"""
        for m in [self.skel] + self.props + self.parts:
            for nd in m.all_nodes(): nd.local = nd.rest.copy()
        best = {}
        for seq, t in layers:
            for name, v in seq.pose(t).items():
                pr = seq.prio.get(name, 0)
                if name not in best or pr >= best[name][0]: best[name] = (pr, v)
        todo = {k: v for k, (pr, v) in best.items()}
        todo.update({k.lower(): v for k, v in (extra or {}).items()})
        for name, (tr, q, s) in todo.items():
            nd = self.node(name)
            if nd is None: continue
            t0, r0, s0 = decompose(nd.rest)
            nd.local = trs(tr if tr is not None else t0, quat_mat(np.asarray(q, float)) if q is not None else r0,
                           s if s is not None else s0)
        self.skel.update()
        for p in self.parts:
            if p not in self.hung: p.update()

    def skinned(self, sh, model, rows=None):
        """a skinned shape's vertices (or only some) and direction vectors in root space"""
        sk = sh.skin
        mats = []
        for b, name in enumerate(sk['bones']):
            nd = self.named.get(name.lower()) or model.byname.get(name.lower())
            mats.append((nd.world if nd is not None else np.eye(4)) @ sk['mats'][b])
        pick = slice(None) if rows is None else rows
        M = np.einsum('vk,vkij->vij', sk['wt'][pick], np.array(mats)[sk['idx'][pick]])
        v = np.einsum('vij,vj->vi', M[:, :3, :3], sh.v[pick]) + M[:, :3, 3]

        def rot(x):
            if x is None: return None
            y = np.einsum('vij,vj->vi', M[:, :3, :3], x[pick])
            return y / np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-9)
        return v, rot(sh.n), rot(sh.tan), rot(sh.bit)

    def geometry(self, arms=True, props=True):
        out = []
        for m in (self.props if props else []) + (self.parts if arms else []):
            for sh in m.shapes:
                nm = sh.name.lower()
                if m in self.parts and (any(p in nm for p in SKIP) or not sh.tex[0] or nm == 'arms:0'): continue
                if sh.skin: v, n, ta, bi = self.skinned(sh, m)
                else:
                    W = sh.node.world; A = W[:3, :3]
                    v = sh.v @ A.T + W[:3, 3]
                    n, ta, bi = [None if x is None else x @ A.T for x in (sh.n, sh.tan, sh.bit)]
                out.append(dict(v=v, n=n, tan=ta, bit=bi, uv=sh.uv, col=sh.col, tris=sh.tris, tex=sh.tex, af=sh.alpha_flags,
                                at=sh.alpha_thr, f1=sh.f1, mat=sh.mat, model=m.label, name=sh.name))
        return out

    # ---- cameras -------------------------------------------------------------------------------------------------
    def camera(self, size, fov=80.0, near=1.0):
        """the player's own view: Camera1st looks along its +Y, +Z up. fov = fDefault1stPersonFOV"""
        from gl import look_at, perspective
        c = self.named['camera1st'].world
        return look_at(c[:3, 3], c[:3, 3] + c[:3, 1], c[:3, 2]), perspective(vfov(fov), size[0] / size[1], near, 1000.0)

    def orbit(self, size, centre, yaw, pitch, dist, fov=30.0):
        from gl import look_at, perspective
        yaw, pitch = np.radians(yaw), np.radians(pitch)
        d = np.array([np.sin(yaw) * np.cos(pitch), np.cos(yaw) * np.cos(pitch), -np.sin(pitch)])
        up = np.array([0, 0, 1.0]) if abs(pitch) < 1.5 else np.array([np.sin(yaw), np.cos(yaw), 0])
        return look_at(centre - d * dist, centre, up), perspective(fov, size[0] / size[1], 1.0, 2000.0)
