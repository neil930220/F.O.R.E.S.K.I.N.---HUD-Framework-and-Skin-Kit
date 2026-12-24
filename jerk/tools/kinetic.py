"""Our own first-person animation of the Kinetic (the shake generator) in the left hand: grip, draw, three shake loops,
inspect, stow. Everything is made here from numbers - no keys of other animations.

Camera space: x right, y forward, z up, game units (1 = 1.43 cm). The hand is driven by its wrist: where it is, which way
the generator's long axis points, how far the wrist bends; the arm follows by IK; the weights are simulated."""
import json, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator, CubicSpline
import common, pose
from pose import CAM, rot, unit
from fp import HERE, mat_quat, decompose
from scene import trs

FPS = 60
GRIP = os.path.join(HERE, 'kinetic_grip.json')
UP, LOW = 7.952, -7.952
SPR = 3.857
NODES = ['##JERKUpperWeight', '##JERKLowerWeight'] + ['##JERK%sSpring%d' % (s, k) for s in ('Upper', 'Lower') for k in (1, 2, 3)]


def fit_grip(st, solid, x=6.8, z=-1.32, tilt=3.0, sink=0.07, thumb=(1.0, 1.1, 2.0)):
    """seat the handle in the palm, close the fingers and lay the thumb over them: the numbers kept in kinetic_grip.json"""
    st.pose(); h = pose.Hand(st, solid, sink); att = st.node(common.NODE)
    lo, hi = 0.0, 7.0
    for _ in range(14):
        y = (lo + hi) / 2; att.local = pose.grip(60, (x, y, z), tilt); st.skel.update()
        if float(solid(st.skinned(h.sh, h.part, h.palm)[0]).min()) < -0.12: lo = y
        else: hi = y
    att.local = pose.grip(60, (x, hi, z), tilt); st.skel.update()
    f = h.fingers(); t, miss, gaps = h.thumb(thumb)
    return dict(at=[x, hi, z], tilt=tilt, fingers={k: [round(float(q), 2) for q in v[0]] for k, v in f.items()},
                thumb=[round(float(q), 2) for q in t],
                gaps={**{k: [round(float(q), 2) for q in v[1]] for k, v in f.items()}, 'thumb': [round(float(q), 2) for q in gaps]})


class Rig:
    """turns one frame of controls into a pose dictionary"""

    def __init__(self, st, grip, dial_yaw=0.0):
        self.st, self.g = st, grip
        self.hand = pose.Hand(st, None)
        self.attach = pose.grip(dial_yaw, grip['at'], grip['tilt'])
        st.pose(); self.torso = pose.torso(st); st.pose(extra=self.torso)
        self.clav = {s: st.node('Bip01 %s Clavicle' % s).parent.world.copy() for s in 'LR'}
        self.report = {}

    def fingers(self, s):
        """s: 0 = resting grip, 1 = hard squeeze, below 0 = loosened"""
        for f, c in pose.FINGERS.items():
            a = np.array(self.g['fingers'][f])
            k = {'index': 0.8, 'middle': 1.0, 'ring': 1.0, 'pinky': 1.1}[f]
            self.hand.set(c, a + s * k * np.array([1.6, 2.4, 1.6]) if s > 0 else a + s * k * np.array([6.0, 6.0, 5.0]))
        t = np.array(self.g['thumb'], float)
        self.hand.set_thumb(t + (s * np.array([0, 0, 1.0, 2.0, 2.0]) if s > 0 else s * np.array([0, 0, 0, 9.0, 6.0])))
        return self.hand.pose()

    def left(self, wrist, axis, bend=12.0, elbow=(-0.55, -0.35, -1.0), shoulder=(0.0, 0.0), at_prop=False):
        """wrist (or, at_prop, the generator's middle) in camera space, axis = the way the dial end points"""
        a = unit(np.asarray(axis, float)); W = CAM + np.asarray(wrist, float); H = np.eye(3)
        self.st.pose(extra=self.torso)
        want = W.copy()
        for _ in range(8 if at_prop else 1):
            _, r = pose.arm(self.st, 'L', W, H, elbow, shoulder)
            f = unit(W - (CAM + r['elbow_at']))
            x = unit(f - a * (f @ a)); x = _turn(a, bend) @ x
            z = -a; H = np.column_stack([x, np.cross(z, x), z])
            if at_prop: W = want - H @ self.attach[:3, 3]
        p, r = pose.arm(self.st, 'L', W, H, elbow, shoulder)
        self.report = r; self.W = W - CAM
        return p

    def right(self, off=(0, 0, 0), pitch=0.0, yaw=0.0, roll=0.0):
        """the gun hand: at the right, lowered a little, barrel forward and down"""
        H = pose.ypr(8 + yaw, -14 + pitch, 6 + roll) @ np.column_stack([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])
        W = CAM + np.array([15.0, 9.5, -15.8]) + np.asarray(off, float)
        p, r = pose.arm(self.st, 'R', W, H, (0.7, -0.4, -1.0))
        nd = self.st.node('Weapon'); t, q, _ = decompose(nd.rest); p['Weapon'] = (t, mat_quat(q), None)
        for k, b in enumerate(('Finger1', 'Finger2', 'Finger3', 'Finger4')):
            for j, (sfx, deg) in enumerate((('', (20, 50, 52, 54)[k]), ('1', (45, 68, 68, 66)[k]), ('2', (25, 38, 38, 36)[k]))):
                n = self.st.node('Bip01 R ' + b + sfx); t, r0, _ = decompose(n.rest); q = mat_quat(r0)
                p['Bip01 R ' + b + sfx] = (t, mat_quat(r0 @ rot('z', deg - np.degrees(2 * np.arctan2(q[3], q[0])))), None)
        for b, d in (('Thumb1', 0), ('Thumb11', 12), ('Thumb12', 20), ('Hand01', 0), ('Hand02', 0), ('Hand03', 0), ('Hand04', 0)):
            n = self.st.node('Bip01 R ' + b); t, r0, _ = decompose(n.rest); p['Bip01 R ' + b] = (t, mat_quat(r0 @ rot('z', d)), None)
        return p

    def frame(self, c):
        """c: dict(wrist | prop, axis, bend, elbow, shoulder, grip, up, low, gun)"""
        out = dict(self.torso)
        k = dict(bend=c.get('bend', 12.0), elbow=c.get('elbow', (-0.55, -0.35, -1.0)), shoulder=c.get('shoulder', (0, 0)))
        out.update(self.left(c['wrist'], c['axis'], **k) if 'wrist' in c else self.left(c['prop'], c['axis'], at_prop=True, **k))
        out.update(self.right(*c.get('gun', ())))
        out.update(self.fingers(c.get('grip', 0.0)))
        out[common.NODE] = (self.attach[:3, 3], mat_quat(self.attach[:3, :3]), None)
        I = np.array([1.0, 0, 0, 0])
        for d, rest, spr, nm in ((c.get('up', 0.0), UP, SPR, 'Upper'), (c.get('low', 0.0), LOW, -SPR, 'Lower')):
            out['##JERK%sWeight' % nm] = (np.array([0, 0, rest + d]), I, None)
            for j, f in ((1, 1 / 6), (2, 0.5), (3, 5 / 6)): out['##JERK%sSpring%d' % (nm, j)] = (np.array([0, 0, spr + d * f]), I, None)
        return out


def _turn(a, deg):
    """rotation about the unit vector a"""
    t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


# ---- motion ---------------------------------------------------------------------------------------------------------------
HOLD = dict(prop=np.array([-11.8, 20.0, -9.0]), axis=np.array([0.10, -0.36, 1.0]))
LOOK = dict(prop=np.array([-7.6, 16.5, -6.2]), axis=np.array([0.36, -0.86, 0.52]))
AWAY = dict(prop=np.array([-20.0, 11.0, -25.5]), axis=np.array([-0.55, 0.15, 1.0]))
DIAL_YAW = 122.0


def spring(t, drive, w, z, x0=None, v0=0.0):
    """a follower: x'' = w^2 (drive - x) - 2 z w x' (small steps); follows late and overshoots when z < 1"""
    sub = 8; dt = (t[1] - t[0]) / sub
    x = np.array(drive[0] if x0 is None else x0, float); v = np.zeros_like(x) + v0; out = [x.copy()]
    for i in range(1, len(t)):
        for k in range(sub):
            d = drive[i - 1] + (drive[i] - drive[i - 1]) * (k + 1) / sub
            v = v + dt * (w * w * (d - x) - 2 * z * w * v); x = x + dt * v
        out.append(x.copy())
    return np.array(out)


def weight(t, along, hz, z, stop=0.6, bounce=0.35):
    """a weight on its spring: its shift against the grip when the grip's middle moves by `along` on the long axis;
    hits the end of its travel at +-stop and bounces"""
    acc = np.gradient(np.gradient(along, t), t); w = 2 * np.pi * hz
    sub = 12; dt = (t[1] - t[0]) / sub; x = v = 0.0; out = [0.0]; hits = []
    for i in range(1, len(t)):
        for k in range(sub):
            a = acc[i - 1] + (acc[i] - acc[i - 1]) * (k + 1) / sub
            v += dt * (-w * w * x - 2 * z * w * v - a); x += dt * v
            if abs(x) > stop:
                x = np.sign(x) * stop
                if v * x > 0:
                    if abs(v) > 6: hits.append((t[i], abs(v)))
                    v = -bounce * v
        out.append(x)
    return np.array(out), hits


# one stroke: (seconds, up length, share of the time going up, pause at the bottom); a loop starts and ends at the bottom
FIRST, LAST = (0.29, 1.00, 0.57, 0.0), (0.30, 0.94, 0.57, 0.0)
LOOPS = {
    'ShakeA': [FIRST, (0.27, 1.08, 0.56, 0), (0.28, 0.98, 0.58, 0), (0.25, 0.88, 0.57, 0), (0.29, 1.22, 0.60, 0), (0.27, 1.02, 0.55, 0), LAST],
    'ShakeB': [FIRST, (0.30, 1.16, 0.60, 0), (0.33, 1.42, 0.62, 0), (0.27, 0.92, 0.56, 0), (0.26, 0.80, 0.57, 0.13), (0.29, 1.05, 0.58, 0), LAST],
    'ShakeC': [FIRST, (0.25, 0.86, 0.55, 0), (0.24, 0.92, 0.56, 0), (0.25, 1.00, 0.56, 0), (0.28, 1.18, 0.59, 0), (0.31, 1.34, 0.61, 0), (0.26, 0.90, 0.56, 0), LAST]}
TRAVEL = 5.6                                                            # units from bottom to top of a stroke of length 1


def strokes(seq, t0, wander):
    """turning points of the height (0 = bottom, 1 = a full stroke) and the times where the strokes end and turn at the
    top; wander: the strokes whose bottom may sit a little higher or lower"""
    kt, kv, ends, tops, low = [t0], [0.0], [], [], 0.0
    for n, (T, up, share, rest) in enumerate(seq):
        t = kt[-1]; nxt = 0.07 * (((n * 7) % 5) - 2) / 2 if n in wander else 0.0
        kt += [t + T * share, t + T]; kv += [up, nxt]; low = nxt
        tops.append(t + T * share); ends.append(t + T)
        if rest: kt.append(t + T + rest); kv.append(low)
    return np.array(kt), np.array(kv), ends, tops


def shake(name):
    """one loop: (times, list of frame controls, info). Simulated with a run-up and a run-out of the same strokes that every
    loop begins and ends with, so the state at the seams is the same for all three"""
    pre, post = [FIRST, (0.28, 1.0, 0.57, 0), LAST], [FIRST, (0.28, 1.0, 0.57, 0)]
    T = lambda s: sum(x[0] + x[3] for x in s)
    m = len(LOOPS[name]); kt, kv, ends, tops = strokes(pre + LOOPS[name] + post, -T(pre), range(len(pre) + 1, len(pre) + m - 2))
    n = int(round(T(LOOPS[name]) * FPS)); dur = n / FPS
    scale = dur / T(LOOPS[name])                                        # the loop lasts whole frames
    kt = np.where(kt > 0, kt * scale, kt); ends = [e * scale if e > 0 else e for e in ends]; tops = [e * scale if e > 0 else e for e in tops]
    h = 1 / 240; t = np.arange(np.floor(kt[0] * 240), np.floor(kt[-1] * 240) + 1) * h
    # smooth half waves between the turning points: no speed at the ends, soft turn
    y = np.empty_like(t)
    for i in range(len(kt) - 1):
        m = (t >= kt[i]) & (t <= kt[i + 1]); f = (t[m] - kt[i]) / (kt[i + 1] - kt[i])
        y[m] = kv[i] + (kv[i + 1] - kv[i]) * (1 - np.cos(np.pi * f)) / 2
    y[t < kt[0]] = kv[0]; y[t > kt[-1]] = kv[-1]
    y = gaussian_filter1d(y, 0.010 / h, mode='nearest')
    s = TRAVEL * y                                                      # travel of the wrist along the stroke
    v = np.gradient(s, h)
    rng = np.random.default_rng({'ShakeA': 3, 'ShakeB': 11, 'ShakeC': 23}[name])
    env = np.clip(np.minimum(t, dur - t) / 0.35, 0, 1); env = env * env * (3 - 2 * env)

    def drift(amp, step=0.33):
        """slow wandering, nothing at the seams"""
        k = np.arange(t[0] - 1, t[-1] + 1, step); return amp * CubicSpline(k, rng.uniform(-1, 1, len(k)))(t) * env
    # the wrist trails the forearm and swings past it at each turn: driven by the speed, a soft fast follower
    lag = spring(t, -v * 0.095, 2 * np.pi * 5.2, 0.42)
    roll = spring(t, v * 0.045, 2 * np.pi * 4.2, 0.5) + drift(2.2)
    side = 0.055 * s + spring(t, v * 0.0045, 2 * np.pi * 3.0, 0.5) + drift(0.45)
    fwd = -0.10 * s + drift(0.35)
    acc = np.abs(np.gradient(v, h)); eff = gaussian_filter1d(acc, 0.05 / h) / 2200.0
    hard = np.interp(t, np.array(ends) - 0.05, [x[1] for x in (pre + LOOPS[name] + post)])
    grip = np.clip(eff * hard, 0, 1.3)
    for T0, _, _, rest in _pauses(name, scale):
        grip -= 1.1 * np.exp(-((t - T0 - rest * 0.55) / 0.06) ** 2)      # the hand opens a little and takes a new hold
    grip = gaussian_filter1d(grip, 0.018 / h)
    along = s + 0.09 * lag * 6.0 * np.pi / 180
    up, hit_u = weight(t, along, 8.4, 0.13); low, hit_l = weight(t, along, 9.3, 0.15)
    lo = np.interp(0, t, s)
    fr = np.arange(n + 1) / FPS
    g = lambda a: np.interp(fr, t, a)
    base = HOLD['axis'] / np.linalg.norm(HOLD['axis'])
    C = []
    S, L, R, X, F, G, U, D = [g(a) for a in (s - lo, lag, roll, side, fwd, grip, up, low)]
    V = g(gaussian_filter1d(v, 0.02 / h))
    for i in range(n + 1):
        C.append(dict(swing=(S[i], X[i], F[i]), lag=L[i], roll=R[i], grip=G[i], up=U[i], low=D[i],
                      shoulder=(0.35 * S[i], 0.25 * S[i]), elbow=(-0.55 - 0.012 * S[i], -0.35 + 0.0006 * V[i], -1.0),
                      gun=((0.10 * np.sin(2 * np.pi * fr[i] / dur), 0.0, -0.035 * (S[i] - TRAVEL / 2)), 0.0012 * V[i], 0.0, 0.10 * R[i])))
    info = dict(dur=dur, ends=[e for e in ends if 0.01 < e <= dur + 1e-6], tops=[e for e in tops if 0 < e < dur],
                hits=[(a, b) for a, b in hit_u if 0 <= a < dur], up=U, low=D)
    return fr, C, info


def _pauses(name, scale):
    t = 0.0; out = []
    for T, up, share, rest in LOOPS[name]:
        t += T
        if rest: out.append((t * scale, up, share, rest * scale)); t += rest
    return out


def ease(f):
    f = np.clip(f, 0, 1); return f * f * f * (f * (6 * f - 15) + 10)


class Motion:
    """the clips as frame controls for Rig.frame"""

    def __init__(self, rig):
        self.rig = rig
        # the wrist that holds the generator at HOLD; the shakes swing around it
        rig.left(HOLD['prop'], HOLD['axis'], at_prop=True); self.w0 = rig.W.copy(); self.a0 = unit(HOLD['axis'])
        self.down = np.array([0, 0, 1.0]) * -TRAVEL * 0.5                # strokes start this far below the hold

    def swing(self, c):
        """a shake frame -> wrist, axis"""
        s, x, f = c['swing']
        w = self.w0 + self.down + self.a0 * s + np.array([x, f, 0.0])
        # lag tips the dial end back and forth in the plane of the forearm; roll about the forearm
        side = unit(np.cross(np.array([0.32, 0.72, 0.0]), self.a0))
        a = _turn(side, c['lag']) @ self.a0
        a = _turn(unit(np.array([0.32, 0.72, 0.3])), c['roll']) @ a
        return {**{k: v for k, v in c.items() if k not in ('swing', 'lag', 'roll')}, 'wrist': w, 'axis': a}

    def shake(self, name):
        t, C, info = shake(name)
        return t, [self.swing(c) for c in C], info

    def wrist_of(self, d):
        self.rig.left(d['prop'], d['axis'], at_prop=True); return self.rig.W.copy()

    def path(self, dur, keys, gun=None):
        """a hand-made move: keys = [(time, wrist, axis, bend, grip)], cubic through all of them, still at both ends"""
        n = int(round(dur * FPS)); t = np.arange(n + 1) / FPS
        kt = [k[0] for k in keys]
        cub = lambda i: CubicSpline(kt, np.array([np.atleast_1d(k[i]) for k in keys], float), bc_type='clamped')(t)
        W, A, B, G = cub(1), cub(2), cub(3)[:, 0], cub(4)[:, 0]
        along = np.einsum('ij,ij->i', W, A / np.linalg.norm(A, axis=1, keepdims=True))
        ext = np.concatenate([np.full(1, along[0]), along]); tt = np.concatenate([[t[0] - 1 / FPS], t])
        fine = np.arange(tt[0], tt[-1], 1 / 240); al = gaussian_filter1d(CubicSpline(tt, ext)(fine), 4)
        up, _ = weight(fine, al, 8.4, 0.13); low, _ = weight(fine, al, 9.3, 0.15)
        U, D = np.interp(t, fine, up), np.interp(t, fine, low)
        fade = ease((t - 0) / 0.05) * ease((dur - t) / 0.12)            # the weights are at rest at the clip's ends
        return t, [dict(wrist=W[i], axis=A[i], bend=B[i], grip=G[i], up=U[i] * fade[i], low=D[i] * fade[i],
                        gun=gun(t[i]) if gun else ()) for i in range(n + 1)]


# ---- the clips --------------------------------------------------------------------------------------------------------------
LONG = {'Shake1': 'ABCABACB', 'Shake2': 'BACBCABA', 'Shake3': 'CABACBAC'}     # about 16 s each: a charge from empty without a seam in play
PRIO = 90
LOW_PRIO = {'Bip01 NonAccum': 25, 'Bip01 Translate': 25, 'Bip01 Rotate': 25}


def clips(rig):
    """{name: (times, controls, text keys, info)}"""
    M = Motion(rig); out = {}
    loops = {k: M.shake(k) for k in LOOPS}
    s0 = loops['ShakeA'][1][0]; W0, A0 = s0['wrist'], unit(s0['axis'])
    wa, wl = M.wrist_of(AWAY), M.wrist_of(LOOK)
    aa, al = unit(AWAY['axis']), unit(LOOK['axis'])
    top = M.w0 + np.array([0.5, 0.4, 1.1])
    # draw: up from below left, a little past the hold, then down into the first stroke's start
    out['Draw'] = (*M.path(0.70, [(0.0, wa, aa, 4, 0.0), (0.16, wa + 0.28 * (top - wa) + [-1.2, 0.8, 0], unit(0.75 * aa + 0.25 * A0), 6, 0.2),
                                  (0.44, top, unit(self_tilt(A0, 7)), 14, 0.45), (0.70, W0, A0, 12, 0.0)], gun=lambda t: ((0, 0, 0),)),
                   [(0.0, 'start'), (0.0333, 'BlendIn:4'), (0.70, 'end')], {})
    # look at the meter: thumb side to the player, a small settle, hold
    past = wl + np.array([0.35, -0.45, 0.45])
    out['Inspect'] = (*M.path(1.10, [(0.0, W0, A0, 12, 0.0), (0.12, W0 + 0.25 * (wl - W0) + [-0.3, 0, 0.5], unit(0.8 * A0 + 0.2 * al), 12, 0.1),
                                     (0.36, past, unit(al + [0.05, -0.07, -0.05]), 9, 0.15), (0.52, wl + [-0.08, 0.1, -0.12], unit(al + [-0.015, 0.02, 0.015]), 11, 0.0),
                                     (0.70, wl + [0.02, 0, 0.03], al, 10.5, 0.0), (0.92, wl + [0.05, -0.03, 0.09], unit(al + [0.006, 0, 0]), 10.5, 0.0), (1.10, wl, al, 10.5, 0.0)]),
                      [(0.0, 'start'), (0.0333, 'BlendIn:7'), (1.10, 'end')], {})
    out['Stow'] = (*M.path(0.50, [(0.0, wl, al, 10.5, 0.0), (0.12, wl + [0.15, 0.1, 0.5], unit(al + [-0.05, 0.06, 0.05]), 11, 0.2),
                                  (0.33, wl + 0.5 * (wa - wl) + [0.4, 1.6, 0], unit(0.45 * al + 0.55 * aa), 8, 0.1), (0.50, wa, aa, 4, 0.0)]),
                   [(0.0, 'start'), (0.0333, 'BlendIn:2'), (0.40, 'BlendOut:4'), (0.50, 'end')], {})
    for k, order in LONG.items():
        C, t0, ends, hits = [], 0.0, [], []
        for ch in order:
            t, c, info = loops['Shake' + ch]
            C += c[:-1]; ends += [t0 + e for e in info['ends']]; hits += [t0 + h[0] for h in info['hits']]; t0 += info['dur']
        C.append(c[-1]); t = np.arange(len(C)) / FPS
        out[k] = (t, C, [(0.0, 'start'), (0.0333, 'BlendIn:3'), (t[-1], 'end')], dict(ends=ends, hits=hits))
    out['_loops'] = loops
    return out


def self_tilt(a, deg):
    """the dial end leaning back to the player by deg"""
    return _turn(np.array([1.0, 0, 0]), deg) @ a


def write(rig, clip, path, name='SpecialIdle'):
    """solve every frame and write the KF; returns the arm reports"""
    import kfw
    t, C, text, info = clip
    P, rep = [], []
    for c in C: P.append(rig.frame(c)); rep.append(rig.report)
    w = kfw.Writer(name, float(t[-1])); w.text = [(round(float(a), 4) if b != 'end' else float(t[-1]), b) for a, b in text]
    for node in P[0]:
        T, Q = np.array([p[node][0] for p in P]), np.array([p[node][1] for p in P])
        still_t, still_q = np.ptp(T, 0).max() < 1e-5, np.abs(np.abs(Q @ Q[0]) - 1).max() < 1e-10
        nm = node + '_JERK' if node.startswith('##') else node
        w.add(nm, LOW_PRIO.get(node, PRIO), t, T[0] if still_t else T, Q[0] if still_q else Q)
    data = w.bytes(); kfw.check(data); open(path, 'wb').write(data)
    return P, rep


def main():
    st = common.stage(pose.grip())
    if not os.path.exists(GRIP): json.dump(fit_grip(st, pose.PropSolids(st, lever='-')), open(GRIP, 'w'), indent=1)
    rig = Rig(st, json.load(open(GRIP)), DIAL_YAW)
    out = os.path.join(common.MOD, 'meshes', 'characters', '_male', 'idleanims', 'JERK', 'Kinetic'); os.makedirs(out, exist_ok=True)
    cl = clips(rig); times = {}
    for k, c in cl.items():
        if k == '_loops': continue
        P, rep = write(rig, c, os.path.join(out, k + '.kf'))
        g = lambda q: '%.0f..%.0f' % (min(r[q] for r in rep), max(r[q] for r in rep))
        print('%-8s %5.2f s %4d kB  elbow %s roll %s flex %s ulnar %s short %.2f  strokes %d  weights %.2f..%.2f' % (
            k, c[0][-1], os.path.getsize(os.path.join(out, k + '.kf')) // 1024, g('elbow'), g('roll'), g('flex'), g('ulnar'), max(r['short'] for r in rep),
            len(c[3].get('ends', [])), min(x.get('up', 0) for x in c[1]), max(x.get('up', 0) for x in c[1])))
        times[k] = dict(length=round(float(c[0][-1]), 4), strokes=[round(e, 3) for e in c[3].get('ends', [])])
    json.dump(times, open(os.path.join(HERE, 'kinetic_times.json'), 'w'), indent=1)
    for k, (t, C, info) in cl['_loops'].items():
        a, b = C[0], C[-1]
        d = lambda q: np.abs(np.asarray(a[q]) - np.asarray(b[q])).max()
        vel = lambda q: np.abs((np.asarray(C[1][q]) - np.asarray(a[q])) - (np.asarray(b[q]) - np.asarray(C[-2][q]))).max()
        first = cl['_loops']['ShakeA'][1][0]
        print('%s %.3f s, %d strokes (%.1f a second); seam: wrist %.3f (turn %.3f), axis %.4f, grip %.3f, weights %.3f %.3f; start against A: wrist %.3f weights %.3f' % (
            k, info['dur'], len(info['ends']), len(info['ends']) / info['dur'], d('wrist'), vel('wrist'), d('axis'), d('grip'), d('up'), d('low'),
            np.abs(a['wrist'] - first['wrist']).max(), abs(a['up'] - first['up'])))


if __name__ == '__main__':
    main()
