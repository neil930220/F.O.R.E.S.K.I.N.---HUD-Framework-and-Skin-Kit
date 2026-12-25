"""KF animation (NiControllerSequence) for the weapon renderer: per node name a sampler time -> (t, q, s) where any
part may be None (= keep the node's rest value). Interpolators: NiTransformInterpolator (+ NiTransformData, linear /
quadratic / TBC / XYZ rotation keys, all sampled linearly between keys) and NiBSplineCompTransformInterpolator /
NiBSplineTransformInterpolator (open uniform cubic B-spline, as the engine evaluates it)."""
import numpy as np
from scene import Nif, R, FLT_MAX


def _slerp(a, b, f):
    d = float(np.dot(a, b))
    if d < 0: b, d = -b, -d
    if d > 0.9995:
        q = a + f * (b - a)
    else:
        th = np.arccos(d); s = np.sin(th)
        q = (np.sin((1 - f) * th) * a + np.sin(f * th) * b) / s
    return q / np.linalg.norm(q)


def _euler_quat(x, y, z):
    """XYZ rotation keys: angles about X, then Y, then Z (R = Rz Ry Rx)"""
    cx, sx, cy, sy, cz, sz = np.cos(x / 2), np.sin(x / 2), np.cos(y / 2), np.sin(y / 2), np.cos(z / 2), np.sin(z / 2)
    qx = np.array([cx, sx, 0, 0]); qy = np.array([cy, 0, sy, 0]); qz = np.array([cz, 0, 0, sz])
    return _qmul(_qmul(qz, qy), qx)


def _qmul(a, b):
    w1, x1, y1, z1 = a; w2, x2, y2, z2 = b
    return np.array([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2])


def _keys(r, size, extra_quad, typ=None):
    """a KeyGroup: list of (time, value array)"""
    n = r.u32()
    if not n: return []
    typ = r.u32()
    out = []
    for _ in range(n):
        t = r.f32(); v = r.fs(size)
        if typ == 2: r.p += 4 * 2 * size
        elif typ == 3: r.p += 12
        out.append((t, v))
    return out


def _sample(keys, t, lerp):
    if not keys: return None
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    lo, hi = 0, len(keys) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if keys[mid][0] <= t: lo = mid
        else: hi = mid
    (t0, a), (t1, b) = keys[lo], keys[hi]
    f = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
    return lerp(a, b, f)


class KeyTrack:
    def __init__(self, n, data_ref):
        self.rot = self.xyz = self.tr = self.sc = None
        if data_ref < 0: return
        r = R(n.data, n.offs[data_ref])
        nr = r.u32()
        if nr:
            typ = r.u32()
            if typ == 4:
                self.xyz = [_keys(r, 1, False) for _ in range(3)]
            else:
                self.rot = []
                for _ in range(nr):
                    t = r.f32(); q = r.fs(4)
                    if typ == 3: r.p += 12
                    self.rot.append((t, q))
        self.tr = _keys(r, 3, True)
        self.sc = _keys(r, 1, True)

    def at(self, t):
        q = None
        if self.rot: q = _sample(self.rot, t, _slerp)
        elif self.xyz and any(self.xyz):
            a = [(_sample(k, t, lambda a, b, f: a + (b - a) * f) if k else np.zeros(1))[0] for k in self.xyz]
            q = _euler_quat(*a)
        tr = _sample(self.tr, t, lambda a, b, f: a + (b - a) * f) if self.tr else None
        sc = _sample(self.sc, t, lambda a, b, f: a + (b - a) * f) if self.sc else None
        return tr, q, (float(sc[0]) if sc is not None else None)


def _bspline(ctrl, nctrl, u, degree=3):
    """open uniform B-spline of degree 3 at u in [0, 1]; ctrl (nctrl, dim)"""
    nseg = nctrl - degree
    x = min(max(u, 0.0), 1.0) * nseg
    k = min(int(x), nseg - 1)        # segment: knots k+degree .. k+degree+1
    # open uniform knot vector: 0 x (degree+1), 1..nseg-1, nseg x (degree+1)
    knots = np.concatenate([np.zeros(degree), np.arange(nseg + 1, dtype=float), np.full(degree, nseg)])
    # de Boor on control points k .. k+degree
    d = [ctrl[k + j].astype(float).copy() for j in range(degree + 1)]
    i = k + degree
    for r_ in range(1, degree + 1):
        for j in range(degree, r_ - 1, -1):
            a0 = knots[j + i - degree]; a1 = knots[j + 1 + i - r_]
            al = (x - a0) / (a1 - a0) if a1 > a0 else 0.0
            d[j] = (1 - al) * d[j - 1] + al * d[j]
    return d[degree]


class BSplineTrack:
    def __init__(self, n, i, comp):
        r = R(n.data, n.offs[i])
        self.t0 = r.f32(); self.t1 = r.f32(); sd = r.i32(); bd = r.i32()
        self.T = r.fs(3); q = r.fs(4); self.Q = q; self.S = r.f32()
        self.h = [r.u32(), r.u32(), r.u32()]
        self.range = [(r.f32(), r.f32()) for _ in range(3)] if comp else None
        q = R(n.data, n.offs[bd]); self.nctrl = q.u32()
        q = R(n.data, n.offs[sd])
        nf = q.u32(); self.floats = q.fs(nf)
        nc = q.u32(); self.compact = np.frombuffer(n.data, '<i2', nc, q.p).astype(float) / 32767.0
        self.comp = comp

    def _ctrl(self, k, dim):
        h = self.h[k]
        if h == 0xFFFF or h == 0xFFFFFFFF: return None
        if self.comp:
            off, half = self.range[k]
            c = self.compact[h:h + self.nctrl * dim] * half + off
        else:
            c = self.floats[h:h + self.nctrl * dim]
        return c.reshape(self.nctrl, dim)

    def at(self, t):
        u = (t - self.t0) / (self.t1 - self.t0) if self.t1 > self.t0 else 0.0
        out = []
        for k, dim in ((0, 3), (1, 4), (2, 1)):
            c = self._ctrl(k, dim)
            if c is None:
                v = (self.T, self.Q, np.array([self.S]))[k]
                out.append(None if abs(float(v.flat[0])) >= FLT_MAX else v)
            else:
                out.append(_bspline(c, self.nctrl, u))
        tr, q, sc = out
        if q is not None: q = q / np.linalg.norm(q)
        return tr, q, (float(sc[0]) if sc is not None else None)


class StaticTrack:
    def __init__(self, tr, q, s):
        self.v = (tr, q, s)

    def at(self, t):
        return self.v


class Sequence:
    def __init__(self, data):
        n = self.nif = Nif(data)
        i = n.types.index('NiControllerSequence')
        r = R(n.data, n.offs[i])
        self.name = n.s(r.i32())
        nb = r.u32(); r.u32()
        blocks, self.prio = [], {}
        for _ in range(nb):
            interp = r.i32(); r.i32(); prio = r.u8()
            node = n.s(r.i32()); prop = n.s(r.i32()); ctype = n.s(r.i32()); r.i32(); r.i32()
            blocks.append((interp, node, ctype))
            if ctype == 'NiTransformController': self.prio[node.lower()] = prio
        r.f32(); tk = r.i32(); self.cycle = r.u32(); self.freq = r.f32()
        self.start = r.f32(); self.stop = r.f32()
        r.i32(); self.accum = n.s(r.i32())
        self.text_keys = self._text_keys(tk)
        self.tracks = {}
        self.types = {}
        for interp, node, ctype in blocks:
            if interp < 0 or ctype != 'NiTransformController': continue
            t = n.types[interp]
            self.types[t] = self.types.get(t, 0) + 1
            if t == 'NiTransformInterpolator':
                q = R(n.data, n.offs[interp])
                tr = q.fs(3); rot = q.fs(4); sc = q.f32(); data = q.i32()
                if data >= 0:
                    self.tracks[node.lower()] = KeyTrack(n, data)
                else:
                    self.tracks[node.lower()] = StaticTrack(None if abs(tr[0]) >= FLT_MAX else tr,
                                                            None if abs(rot[0]) >= FLT_MAX else rot,
                                                            None if abs(sc) >= FLT_MAX else sc)
            elif t in ('NiBSplineCompTransformInterpolator', 'NiBSplineTransformInterpolator'):
                self.tracks[node.lower()] = BSplineTrack(n, interp, t.startswith('NiBSplineComp'))

    def _text_keys(self, i):
        if i < 0: return []
        n = self.nif
        r = R(n.data, n.offs[i]); r.i32()
        cnt = r.u32()
        return [(r.f32(), n.s(r.i32())) for _ in range(cnt)]

    def pose(self, t):
        """{node name (lower): (translation or None, quat or None, scale or None)}"""
        return {k: tr.at(t) for k, tr in self.tracks.items()}
