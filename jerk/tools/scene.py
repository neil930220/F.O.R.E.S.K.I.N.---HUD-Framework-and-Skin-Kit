"""Fallout 3 / New Vegas NIF 20.2.0.7 (user 11, BS 34) scene reading for the weapon renderer: node tree, shapes with
skinning, texture sets, alpha. Builds on tools/weapon_icons/nif.py (header, block offsets, geometry)."""
import os, sys, struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..', 'tools', 'weapon_icons'), os.path.join(HERE, '..', '..', 'tools', 'item_icons')]
from nif import Nif, R, NODES, SHAPES  # noqa: E402

FLT_MAX = 3.0e38


def trs(t, rot, s):
    m = np.eye(4)
    m[:3, :3] = rot * s
    m[:3, 3] = t
    return m


def quat_mat(q):
    """(w, x, y, z) -> 3x3 rotation for column vectors"""
    w, x, y, z = q / max(np.linalg.norm(q), 1e-12)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


class Node:
    def __init__(self, name, local, parent=None):
        self.name, self.local, self.rest, self.parent = name, local.copy(), local.copy(), parent
        self.kids = []
        self.world = None

    def update(self, M=np.eye(4)):
        self.world = M @ self.local
        for k in self.kids:
            k.update(self.world)


class Shape:
    pass


def _read_avobj(n, i):
    """name, flags, 4x4 local, reader positioned after collision ref"""
    r = R(n.data, n.offs[i])
    name = n.s(r.i32()); ne = r.u32(); r.p += 4 * ne; r.i32()
    flags = r.u32() if n.flags32 else r.u16()
    t = r.fs(3); rot = r.fs(9).reshape(3, 3); sc = r.f32()
    nprop = r.u32(); props = [r.i32() for _ in range(nprop)]; r.i32()
    # NIF stores the rotation row-major as the matrix for column vectors (= quat_mat of the
    # skeleton's own quaternion interpolators, see NOTES)
    return name, flags, trs(t, rot, sc), props, r


def _geom(n, i):
    """vertices, normals, tangents, bitangents, colours, uvs, triangles of NiTriShapeData / NiTriStripsData"""
    r = R(n.data, n.offs[i])
    r.i32(); nv = r.u16(); r.u8(); r.u8()
    v = r.fs(3 * nv).reshape(-1, 3) if r.u8() else np.zeros((nv, 3))
    vf = r.u16()
    if n.bsver > 34: r.u32()
    nrm = tan = bit = None
    if r.u8():
        nrm = r.fs(3 * nv).reshape(-1, 3)
        if vf & 4096:
            tan = r.fs(3 * nv).reshape(-1, 3); bit = r.fs(3 * nv).reshape(-1, 3)
    r.p += 16
    col = r.fs(4 * nv).reshape(-1, 4) if r.u8() else None
    uv = r.fs(2 * nv).reshape(-1, 2) if vf & 1 else None
    _, tris = n.geom(i)
    return v, nrm, tan, bit, col, uv, tris


def _texset(n, p):
    """(diffuse, normal, glow) paths of a BSShaderPPLightingProperty and its shader flags"""
    r = R(n.data, n.offs[p])
    r.i32(); ne = r.u32(); r.p += 4 * ne; r.i32()
    r.u16(); stype = r.u32(); f1 = r.u32(); f2 = r.u32(); r.f32()
    out = ['', '', '']
    if n.types[p] == 'BSShaderNoLightingProperty':
        r.u32(); out[0] = r.szstr(); return out, f1, f2
    r.u32(); ts = r.i32()
    if ts >= 0 and n.types[ts] == 'BSShaderTextureSet':
        q = R(n.data, n.offs[ts]); cnt = q.i32()
        for k in range(cnt):
            s = q.szstr()
            if k < 3: out[k] = s
    return out, f1, f2


def _alpha(n, p):
    r = R(n.data, n.offs[p]); r.i32(); ne = r.u32(); r.p += 4 * ne; r.i32()
    f = r.u16(); thr = r.u8()
    return f, thr


def _material(n, p):
    r = R(n.data, n.offs[p]); r.i32(); ne = r.u32(); r.p += 4 * ne; r.i32()
    spec = r.fs(3); emis = r.fs(3); gloss = r.f32(); alpha = r.f32(); emult = r.f32()
    return dict(spec=spec, emis=emis, gloss=gloss, alpha=alpha, emult=emult)


def _skin(n, si):
    """bones (block ids), per-bone skin->bone matrices, overall matrix, per-vertex (index, weight) lists"""
    r = R(n.data, n.offs[si])
    data = r.i32(); r.i32(); r.i32()
    nb = r.u32(); bones = [r.i32() for _ in range(nb)]
    q = R(n.data, n.offs[data])
    rot = q.fs(9).reshape(3, 3); t = q.fs(3); s = q.f32()
    overall = trs(t, rot, s)
    nb2 = q.u32(); hasw = q.u8()
    mats, weights = [], []
    for b in range(nb2):
        rot = q.fs(9).reshape(3, 3); t = q.fs(3); s = q.f32()
        mats.append(trs(t, rot, s))
        q.p += 16
        nvw = q.u16()
        w = []
        if hasw:
            for _ in range(nvw):
                vi = q.u16(); wt = q.f32(); w.append((vi, wt))
        weights.append(w)
    return bones, mats, overall, weights


class Model:
    """one NIF: its node tree (by block id and by name) and its shapes"""

    def __init__(self, data, label=''):
        self.nif = n = Nif(data)
        self.label = label
        self.nodes, self.byname, self.shapes = {}, {}, []
        self.root = self._rec(n.root, None)

    def _rec(self, i, parent):
        n = self.nif
        typ = n.types[i]
        if typ not in NODES and typ not in SHAPES:
            return None
        name, flags, m, props, r = _read_avobj(n, i)
        node = Node(name, m, parent)
        node.hidden = bool(flags & 1)
        self.nodes[i] = node
        self.byname.setdefault(name.lower(), node)
        if parent is not None:
            parent.kids.append(node)
        if typ in NODES:
            nc = r.u32()
            for c in [r.i32() for _ in range(nc)]:
                if c >= 0:
                    self._rec(c, node)
        else:
            data = r.i32(); skin = r.i32()
            if data >= 0 and not node.hidden:
                self._shape(i, node, name, props, data, skin)
        return node

    def _shape(self, i, node, name, props, data, skin):
        n = self.nif
        v, nrm, tan, bit, col, uv, tris = _geom(n, data)
        if not len(v) or not len(tris):
            return
        sh = Shape()
        sh.name, sh.node, sh.model = name, node, self
        sh.v, sh.n, sh.tan, sh.bit, sh.col, sh.uv, sh.tris = v, nrm, tan, bit, col, uv, tris
        sh.tex, sh.f1, sh.f2 = ['', '', ''], 0, 0
        sh.alpha_flags, sh.alpha_thr, sh.mat = 0, 128, None
        for p in props:
            if p < 0: continue
            t = n.types[p]
            if t in ('BSShaderPPLightingProperty', 'Lighting30ShaderProperty', 'BSShaderNoLightingProperty'):
                sh.tex, sh.f1, sh.f2 = _texset(n, p)
            elif t == 'NiAlphaProperty':
                sh.alpha_flags, sh.alpha_thr = _alpha(n, p)
            elif t == 'NiMaterialProperty':
                sh.mat = _material(n, p)
        sh.skin = None
        if skin >= 0 and n.types[skin] in ('NiSkinInstance', 'BSDismemberSkinInstance'):
            bones, mats, overall, weights = _skin(n, skin)
            nv = len(v)
            # up to 4 influences per vertex
            idx = np.zeros((nv, 4), np.int32); wt = np.zeros((nv, 4), np.float32); cnt = np.zeros(nv, np.int32)
            for b, w in enumerate(weights):
                for vi, x in w:
                    if vi >= nv: continue
                    k = cnt[vi]
                    if k < 4:
                        idx[vi, k] = b; wt[vi, k] = x; cnt[vi] += 1
                    else:  # replace the smallest
                        j = int(np.argmin(wt[vi]))
                        if x > wt[vi, j]: idx[vi, j] = b; wt[vi, j] = x
            s = wt.sum(1, keepdims=True); wt = np.where(s > 0, wt / np.maximum(s, 1e-9), wt)
            sh.skin = dict(bones=[n.s(R(n.data, n.offs[b]).i32()) if b >= 0 else '' for b in bones],
                           mats=mats, overall=overall, idx=idx, wt=wt)
        self.shapes.append(sh)

    def update(self, M=np.eye(4)):
        self.root.update(M)

    def all_nodes(self):
        return list(self.nodes.values())
