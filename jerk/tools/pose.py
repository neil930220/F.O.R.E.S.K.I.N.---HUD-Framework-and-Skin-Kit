"""Authoring of our own first-person poses: torso, two arms by two-bone IK from where the hands (or the prop in the
hand) should be, and fingers that close on the prop's real surface, for any squeeze of its lever.

Bone facts used (measured on the male skeleton): +x runs along every arm / finger bone; elbows flex about their local -z,
fingers about +z; in the left hand +y leaves the palm and -z is the thumb side (right hand mirrored in z)."""
import hashlib, os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import minimize
from scipy.ndimage import map_coordinates, label
from scene import trs, quat_mat
from fp import mat_quat, decompose, plain

CAM = np.array([0.0, -3.74, 118.0])
FINGERS = {'index': ('Finger1', 'Finger11', 'Finger12'), 'middle': ('Finger2', 'Finger21', 'Finger22'),
           'ring': ('Finger3', 'Finger31', 'Finger32'), 'pinky': ('Finger4', 'Finger41', 'Finger42')}
THUMB = ('Thumb1', 'Thumb11', 'Thumb12')
RATE = np.array([1.0, 1.15, 0.7])                                       # how fast the three joints close together
LIMIT = np.array([92.0, 108.0, 72.0])


def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def unit(v): return v / np.linalg.norm(v)


def ypr(yaw=0, pitch=0, roll=0):
    """prop / hand direction in camera space: yaw to the left +, pitch front up +, roll top to the right +"""
    return rot('z', yaw) @ rot('x', pitch) @ rot('y', roll)


# ---- the prop as a solid ----------------------------------------------------------------------------------------------
class Solid:
    """signed distance (negative inside) to a set of triangles, on a grid; kept in tools/_work/ by content"""

    def __init__(self, v, t, step=0.12, margin=1.6):
        key = hashlib.sha1(np.ascontiguousarray(v, 'f4').tobytes() + np.ascontiguousarray(t, 'i4').tobytes() + b'%g %g 2' % (step, margin)).hexdigest()[:16]
        work = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_work'); os.makedirs(work, exist_ok=True)
        f = os.path.join(work, key + '.npz')
        self.step, self.lo = step, v.min(0) - margin
        if os.path.exists(f): self.g = np.load(f)['g']; return
        n = np.ceil((v.max(0) + margin - self.lo) / step).astype(int) + 1
        ax = [self.lo[k] + step * np.arange(n[k]) for k in range(3)]
        P = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
        A, B, C = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        # distance: to a dense sampling of the surface
        S = [v]
        for a, b, c in zip(A, B, C):
            m = int(np.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / 0.06))
            m = min(m, 120)
            i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1)); k = i + j <= m; i, j = i[k] / m, j[k] / m
            S.append(a + i[:, None] * (b - a) + j[:, None] * (c - a))
        d = cKDTree(np.vstack(S)).query(P)[0]
        # inside or out: whole regions away from the surface by one winding number each, the skin of cells next to the
        # surface one by one (parts may overlap)
        def inside(q):
            w = np.zeros(len(q)); n = max(40, int(4e6 / len(A)))

            def part(i):
                p = q[i:i + n, None]
                a, b, c = A - p, B - p, C - p
                la, lb, lc = [np.sqrt(np.einsum('ptk,ptk->pt', x, x)) for x in (a, b, c)]
                num = np.einsum('ptk,ptk->pt', a, np.cross(b, c))
                den = la * lb * lc + np.einsum('ptk,ptk->pt', a, b) * lc + np.einsum('ptk,ptk->pt', b, c) * la + np.einsum('ptk,ptk->pt', c, a) * lb
                w[i:i + n] = np.arctan2(num, den).sum(1) / (2 * np.pi)
            with ThreadPoolExecutor(12) as ex: list(ex.map(part, range(0, len(q), n)))
            return np.abs(w) > 0.5
        lab, cnt = label((d > step).reshape(n)); lab = lab.ravel()
        near = np.nonzero(lab == 0)[0]; ins = np.zeros(len(P), bool)
        ins[near] = inside(P[near])
        for k in range(1, cnt + 1):
            m = np.nonzero(lab == k)[0]; ins[m] = inside(P[m[np.argmax(d[m])]][None])[0]
        self.g = np.where(ins, -d, d).reshape(n).astype('f4')
        np.savez_compressed(f, g=self.g)

    def __call__(self, p):
        """distance at points of the solid's own space (outside the grid: at least the margin)"""
        x = ((p - self.lo) / self.step).T
        return map_coordinates(self.g, x, order=1, mode='constant', cval=1.5)


FILL = {'JERKSqueeze': [((-2.38, -1.60, -5.88), (2.30, 1.265, 4.3)), ((-1.5, -1.60, 4.3), (2.30, 1.265, 5.2))]}     # an open frame counts as full: no finger goes through its sheets into the hollow


class PropSolids:
    """the attached prop in moving parts: everything under the lever, and the rest"""

    def __init__(self, stage, lever='JERKLever', skip=('glass', 'needle'), prop=None):
        prop = prop or stage.props[0]
        self.root = prop.root; self.fill = [(np.array(a), np.array(b)) for a, b in FILL.get(prop.root.name, ())]
        self.lever = stage.node(lever)
        rest = {id(n): n.rest for n in prop.all_nodes()}
        groups = {}
        for sh in prop.shapes:
            if any(k in sh.name.lower() for k in skip): continue
            nd, M = sh.node, np.eye(4)
            owner = self.root
            while nd is not None and id(nd) in rest:
                if nd is self.lever or nd is self.root: owner = nd; break
                M = rest[id(nd)] @ M; nd = nd.parent
            groups.setdefault(id(owner), (owner, []))[1].append((sh.v @ M[:3, :3].T + M[:3, 3], sh.tris))
        self.parts = []
        for owner, ms in groups.values():
            v, t, k = [], [], 0
            for a, b in ms: v.append(a); t.append(b + k); k += len(a)
            self.parts.append((owner, Solid(np.vstack(v), np.vstack(t))))

    def __call__(self, p):
        d = np.full(len(p), 9.0)
        for nd, s in self.parts:
            M = np.linalg.inv(nd.world)
            d = np.minimum(d, s(p @ M[:3, :3].T + M[:3, 3]))
        for lo, hi in self.fill:
            M = np.linalg.inv(self.root.world); q = np.abs(p @ M[:3, :3].T + M[:3, 3] - (lo + hi) / 2) - (hi - lo) / 2
            d = np.minimum(d, np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0))
        return d


# ---- body and arms ------------------------------------------------------------------------------------------------------
def torso(stage, raise_=(0.0, -6.0, 6.0)):
    """the trunk at rest, brought up under the camera; every bone given so that no other animation moves the left arm"""
    out = {}
    for b in ('Bip01 NonAccum', 'Bip01 Translate', 'Bip01 Rotate', 'Bip', 'Bip01 Pelvis', 'Bip01 Spine', 'Bip01 Spine1', 'Bip01 Spine2',
              'Bip01 Neck', 'Bip01 Neck1', 'Bip01 Head', 'Camera1st'):
        nd = stage.node(b)
        if nd is None: continue
        t, r, s = decompose(nd.rest)
        out[b] = (t + np.array(raise_) if b == 'Bip' else t, mat_quat(r), None)
    return out


def twist_x(R):
    q = mat_quat(R); return (np.degrees(2 * np.arctan2(q[1], q[0])) + 180) % 360 - 180


def arm(stage, side, wrist, hand, elbow=(-0.5, -0.3, -1.0), shoulder=(0.0, 0.0)):
    """(pose, report) for one arm; the stage must already carry the torso. wrist: the hand bone's place, hand: its 3x3
    world rotation, elbow: the way the elbow points, shoulder: (up, forward) degrees of the collar bone"""
    B = 'Bip01 %s ' % side
    pose, m = {}, (1 if side == 'L' else -1)
    clav = stage.node(B + 'Clavicle')
    P = clav.parent.world; _, r, _ = decompose(clav.rest)
    Rw = rot('y', m * shoulder[0]) @ rot('z', -m * shoulder[1]) @ P[:3, :3] @ r
    pose[B + 'Clavicle'] = (decompose(clav.rest)[0], mat_quat(P[:3, :3].T @ Rw), None)
    C = trs((P @ clav.rest)[:3, 3], Rw, 1.0)
    ua, fa, hn = [stage.node(B + b).rest[:3, 3] for b in ('UpperArm', 'Forearm', 'Hand')]
    S = C[:3, :3] @ ua + C[:3, 3]; a, b = np.linalg.norm(fa), np.linalg.norm(hn)
    D = wrist - S; dist = np.linalg.norm(D); L = min(dist, (a + b) * 0.995); u = D / dist
    e = np.asarray(elbow, float); e = unit(e - u * (e @ u))
    ca = np.clip((a * a + L * L - b * b) / (2 * a * L), -1, 1)
    E = S + a * (ca * u + np.sqrt(1 - ca * ca) * e); H = S + u * L
    xu, xf = unit(E - S), unit(H - E)
    z = -unit(np.cross(xu, xf))
    Ru, Rf = np.column_stack([xu, np.cross(z, xu), z]), np.column_stack([xf, np.cross(z, xf), z])
    pose[B + 'UpperArm'] = (ua, mat_quat(Rw.T @ Ru), None)
    pose[B + 'Forearm'] = (fa, mat_quat(Ru.T @ Rf), None)
    Rh = Rf.T @ hand
    pose[B + 'Hand'] = (hn, mat_quat(Rh), None)
    tw = twist_x(Rh)
    # the twist bone takes 0.7 of the hand's roll; roll counted from the skeleton's own middle, -90 (left)
    pose[B + 'ForeTwist'] = (np.zeros(3), mat_quat(rot('x', 0.7 * (tw + 90 * m))), None)
    nd = stage.node('Bip01 %sUpArmTwistBone' % side); t, r, _ = decompose(nd.rest)
    pose['Bip01 %sUpArmTwistBone' % side] = (t, mat_quat(r), None)
    d = hand.T @ xf
    rep = dict(short=max(0.0, dist - L), elbow=np.degrees(np.arccos(np.clip(xu @ xf, -1, 1))), roll=m * tw,
               flex=np.degrees(np.arctan2(-d[1], d[0])), ulnar=np.degrees(np.arctan2(-m * d[2], d[0])), elbow_at=E - CAM)
    return pose, rep


# ---- the hand -----------------------------------------------------------------------------------------------------------
class Hand:
    """a hand's mesh on the stage, by finger joint; closes on a PropSolids. The right hand is the left one mirrored in z"""

    def __init__(self, stage, solid, sink=0.07, side='L'):
        self.st, self.solid, self.sink = stage, solid, sink
        self.B = 'Bip01 %s ' % side; self.m = 1 if side == 'L' else -1
        self.part = next(p for p in stage.parts if {'L': 'lefthand', 'R': 'righthand'}[side] in p.label.lower())
        self.sh = max(self.part.shapes, key=lambda s: len(s.v))
        names = [b.lower() for b in self.sh.skin['bones']]
        dom = self.sh.skin['idx'][np.arange(len(self.sh.v)), np.argmax(self.sh.skin['wt'], 1)]
        owner = np.array([names[i] for i in dom])
        self.rows = {}
        for chain in list(FINGERS.values()) + [THUMB]:
            for b in chain: self.rows[b] = np.nonzero(owner == (self.B + b).lower())[0]
        self.palm = np.nonzero(np.isin(owner, [self.B.lower() + b for b in ('hand', 'hand01', 'hand02', 'hand03', 'hand04', 'foretwist')]))[0]
        # rest rotation without its own bend, so that an angle of 0 is a straight joint
        self.base = {}
        for b in self.rows:
            t, r, _ = decompose(stage.node(self.B + b).rest); q = mat_quat(r)
            tz = np.degrees(2 * np.arctan2(q[3], q[0]))
            self.base[b] = (t, r @ rot('z', -tz), tz)

    def set(self, chain, ang):
        """a finger's joints (degrees) straight onto the stage's nodes"""
        for b, a in zip(chain, ang):
            t, r, _ = self.base[b]
            self.st.node(self.B + b).local = trs(t, r @ rot('z', a), 1.0)
        nd = self.st.node(self.B + chain[0]); nd.update(nd.parent.world)

    def gap(self, b):
        """smallest distance of a joint segment's skin to the prop"""
        v = self.st.skinned(self.sh, self.part, self.rows[b])[0]
        return float(self.solid(v).min())

    def close(self, chain, start=(0.0, 5.0, 5.0)):
        """close until each segment rests on the prop: (angles, gaps). A touching segment stops its own joint and those
        before it; the joints after it go on"""
        a = np.array(start, float); self.set(chain, a)
        for step in (4.0, 1.0, 0.25):
            live = [True] * 3
            while any(live):
                b = np.minimum(a + step * RATE * live, LIMIT)
                self.set(chain, b)
                hit = [k for k in range(3) if self.gap(chain[k]) < -self.sink]
                if hit:
                    for k in range(max(hit) + 1): live[k] = False
                    self.set(chain, a); continue
                live = [l and b[k] < LIMIT[k] for k, l in enumerate(live)]
                a = b
        self.set(chain, a)
        return a, np.array([self.gap(c) for c in chain])

    def wrap(self, chain, to=None, reach=-2.6, easy=58.0):
        """laid around something wide: the knuckle's bend is tried out, the two joints after it close until they touch: (angles, gaps, the tip's
        place in the prop's space). Best is the way that brings the tip furthest around (towards x = reach), or, with `to`, that keeps it at
        this x, with little air under the finger and a knuckle not bent much over `easy` degrees"""
        I = np.linalg.inv(self.solid.root.world); tip = self.st.node(self.B + chain[2]); gaps = lambda: np.array([self.gap(c) for c in chain])

        def lay(k):
            a = np.array([k, 4.0, 3.0]); self.set(chain, a)
            if gaps().min() < -self.sink: return None
            for step in (6.0, 1.5, 0.4, 0.1):
                while a[1] < LIMIT[1] - step:
                    b = a + step * np.array([0, 1.0, 0.55]); self.set(chain, b)
                    if gaps().min() < -self.sink: break
                    a = b
            self.set(chain, a); g = gaps(); q = (I @ tip.world @ [1.7, 0.6, 0, 1])[:3]
            c = 2.0 * max(0.0, g.min()) + 0.5 * max(0.0, g[2]) + 0.15 * max(0.0, g[1]) + 0.03 * max(0.0, k - easy)
            return c + (0.30 * max(0.0, q[0] - reach) if to is None else 0.8 * abs(q[0] - to)), a, g, q
        ks = np.arange(16.0, 91.0, 5.0); best = None
        for step in (1.25, 0.3, 0.0):
            for r in map(lay, ks):
                if r and (best is None or r[0] < best[0]): best = r
            if best is None: raise ValueError('no way around for ' + chain[0])
            ks = np.clip(best[1][0] + step * np.arange(-3, 4), 5, 91)
        self.set(chain, best[1])
        return best[1:]

    def fingers(self):
        """all four closed: {finger: (angles, gaps)}"""
        return {f: self.close(c) for f, c in FINGERS.items()}

    def thumb(self, target, start=None, mid=(0, 0, 0, 14.0, 5.0), firm=0.02, bent=75.0):
        """thumb laid on the prop with its pad near target (the prop's space): (5 angles, tip distance, gaps).
        Angles: Thumb1 turned about its x, y, z against rest, then the bends of Thumb11 and Thumb12. mid: the angles it likes best,
        firm: how much, bent: the furthest that the two outer joints may bend"""
        M = self.solid.root.world; goal = M[:3, :3] @ np.asarray(target, float) + M[:3, 3]
        rows = np.concatenate([self.rows[b] for c in FINGERS.values() for b in c])
        fv, fn = self.st.skinned(self.sh, self.part, rows)[:2]; tree = cKDTree(fv)

        def self_gap(v):
            """thumb skin against finger skin: signed by the finger's normals"""
            dd, k = tree.query(v, distance_upper_bound=2.0); ok = np.isfinite(dd)
            return float(((v[ok] - fv[k[ok]]) * fn[k[ok]]).sum(1).min()) if ok.any() else 2.0
        self.self_gap = self_gap
        mid = np.array(mid, float); wid = np.array([30.0, 25, 30, 30, 35])

        def cost(x):
            self.set_thumb(x)
            c = firm * (((x - mid) / wid) ** 2).sum() + 5 * (np.maximum(0, np.abs(x[:3]) - 40) ** 2).sum()
            c += 5 * (np.maximum(0, -8 - x[3:]) ** 2).sum() + 5 * (np.maximum(0, x[3:] - bent) ** 2).sum()
            for b in THUMB:
                v = self.st.skinned(self.sh, self.part, self.rows[b])[0]; g = self.solid(v)
                c += 40 * max(0.0, -self.sink - g.min()) ** 2
                if b != 'Thumb1':
                    s = self_gap(v); c += 40 * max(0.0, -self.sink - s) ** 2
                    if b == 'Thumb12': c += 0.3 * max(0.0, min(g.min(), s)) ** 2
            return c + 0.12 * ((self.tip() - goal) ** 2).sum()
        best = None
        for s in ([start] if start is not None else [mid, mid + [0, 15, 15, 10, 15], mid + [15, -15, 0, 15, 15], mid + [-15, 0, 20, 5, 20]]):
            r = minimize(cost, np.asarray(s, float), method='Nelder-Mead', options=dict(maxiter=500, xatol=0.1, fatol=1e-4, initial_simplex=np.vstack([s, np.asarray(s, float) + np.diag([10.0] * 5)])))
            if best is None or r.fun < best.fun: best = r
        self.set_thumb(best.x)
        return best.x, float(np.linalg.norm(self.tip() - goal)), np.array([self.gap(b) for b in THUMB])

    def tip(self):
        n = self.st.node(self.B + 'Thumb12').world
        return n[:3, :3] @ np.array([1.7, 0.6, 0.0]) + n[:3, 3]

    def set_thumb(self, x):
        nd = self.st.node(self.B + 'Thumb1'); t, r, _ = decompose(nd.rest)
        nd.local = trs(t, r @ rot('x', self.m * x[0]) @ rot('y', self.m * x[1]) @ rot('z', x[2]), 1.0)
        for b, a in zip(THUMB[1:], x[3:]):
            t, r, _ = self.base[b]; self.st.node(self.B + b).local = trs(t, r @ rot('z', a), 1.0)
        nd.update(nd.parent.world)

    def pose(self):
        """the hand's joints as they stand on the stage, as a pose dictionary"""
        out = {}
        for b in list(self.rows) + ['Hand01', 'Hand02', 'Hand03', 'Hand04']:
            t, r, _ = decompose(self.st.node(self.B + b).local); out[self.B + b] = (t, mat_quat(r), None)
        return out


def grip(yaw=45.0, at=(5.0, 3.6, -0.6), tilt=0.0, lean=0.0, side='L'):
    """the attach node under Bip01 L Hand (R: at, tilt and lean mirrored; the prop's y is still the way yaw says): the prop's z on the thumb side, its y = palm direction turned by yaw towards
    the fingers; tilt turns it in the palm's plane, lean tips its top away from the palm"""
    c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    m = 1.0 if side == 'L' else -1.0
    z = np.array([0, 0, -m]); y = np.array([s, c, 0.0]); x = np.cross(y, z)
    at = np.array(at, float) * [1, 1, m]; tilt, lean = m * tilt, m * lean
    return trs(np.array(at, float), rot('y', tilt) @ rot('x', lean) @ np.column_stack([x, y, z]), 1.0)


def hand_from_prop(prop_at, prop_rot, attach):
    """the hand bone's (place, rotation) that puts the attached prop at a camera-space place and direction"""
    M = trs(CAM + np.asarray(prop_at, float), prop_rot, 1.0) @ np.linalg.inv(attach)
    return M[:3, 3], M[:3, :3]
