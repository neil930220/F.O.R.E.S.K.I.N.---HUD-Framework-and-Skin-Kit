"""The Kinetic (the shake generator) in the right hand, the battery in the left one: draw, three shake loops, inspect, stow.
Hands, cable and writing are duo.py's; here is how the generator is held and moved. The right hand's numbers are written as if
it were a left hand (x mirrored)."""
import json, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline
import common, duo, rope
from duo import FPS, ease, spring, turn, unit
from fp import HERE
from scene import trs

GRIPS = os.path.join(HERE, 'kinetic_grip.json')
UP, LOW = 7.952, -7.952
SPR = 3.857
PLUG = ('##JERKLowerWeight', trs(np.array([0, 0, -9.7 - LOW]), np.eye(3), 1.0))


def grips(st):
    g = duo.fit_grip(st, 'R', st.props[0], common.NODE_R, 114.0, 6.8, -1.32, 3.0, (-1.0, 1.1, 2.0))
    b = duo.fit_grip(st, 'L', st.battery, common.NODE, 90.0, 6.7, -1.9, 0.0, (0.5, -1.1, 0.8))
    return dict(generator=g, battery=b)


def parts(up, low):
    I = np.array([1.0, 0, 0, 0]); out = {}
    for d, rest, spr, nm in ((up, UP, SPR, 'Upper'), (low, LOW, -SPR, 'Lower')):
        out['##JERK%sWeight' % nm] = (np.array([0, 0, rest + d]), I, None)
        for j, f in ((1, 1 / 6), (2, 0.5), (3, 5 / 6)): out['##JERK%sSpring%d' % (nm, j)] = (np.array([0, 0, spr + d * f]), I, None)
    return out


def bodies(S, n):
    """what the cable must stay out of"""
    q = lambda k: np.array([s[k] for s in S])
    return [rope.Block(q('low'), (0, 0, 0), (3.15, 3.15, 1.9), True, skip=range(n - 4, n + 1)), rope.Block(q('gen'), (0, 0, 7.9), (3.2, 3.2, 2.2), True),
            rope.Block(q('bat'), (0, 0, 0.5), (1.6, 1.15, 4.7), skip=(0, 1, 2)), rope.Capsule(q('le'), q('lh'), 2.3), rope.Capsule(q('lh'), q('lk'), 2.2, skip=(0, 1, 2)),
            rope.Capsule(q('re'), q('rh'), 1.9), rope.Capsule(q('rh'), q('rk'), 2.0, skip=(n, n - 1, n - 2))]


# ---- motion ---------------------------------------------------------------------------------------------------------------
# the generator (right hand, x mirrored) and the battery (left hand, as it is)
HOLD = dict(prop=np.array([-12.2, 22.5, -6.9]), axis=np.array([0.10, -0.36, 1.0]))
LOOK = dict(prop=np.array([-7.6, 16.5, -6.2]), axis=np.array([0.36, -0.86, 0.52]))
AWAY = dict(prop=np.array([-13.0, 11.5, -27.0]), axis=np.array([-0.45, 0.15, 1.0]))
BHOLD = dict(prop=np.array([-9.8, 20.0, -8.4]), axis=np.array([-0.06, -0.10, 1.0]), bend=8.0)
BLOOK = dict(prop=np.array([-10.6, 19.5, -9.8]), axis=np.array([-0.12, -0.04, 1.0]), bend=8.0)
BAWAY = dict(prop=np.array([-11.0, 12.5, -24.0]), axis=np.array([-0.30, 0.20, 1.0]), bend=2.0)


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
    # the battery hand: steadier; pulled a little the other way by each stroke, late and soft, and braced on the hard ones
    bz = spring(t, -0.075 * (s - TRAVEL / 2) - 0.0016 * v, 2 * np.pi * 3.1, 0.45) + drift(0.28)
    bx = spring(t, 0.0035 * v, 2 * np.pi * 2.4, 0.5) + drift(0.35); by = drift(0.25)
    bt = spring(t, -0.016 * v, 2 * np.pi * 3.4, 0.4) + drift(1.2)
    bg = gaussian_filter1d(np.clip(0.12 + 0.55 * eff * hard, 0, 0.9), 0.03 / h)
    z0 = lambda a: a - np.interp(0, t, a)
    npre = int(np.floor(T(pre) * FPS)); fr = np.arange(-npre, n + 1) / FPS
    g = lambda a: np.interp(fr, t, a)
    base = HOLD['axis'] / np.linalg.norm(HOLD['axis'])
    C = []
    S, L, R, X, F, G, U, D = [g(a) for a in (s - lo, lag, roll, side, fwd, grip, up, low)]
    V = g(gaussian_filter1d(v, 0.02 / h))
    BX, BY, BZ, BT, BG = [g(a) for a in (z0(bx), by, z0(bz), z0(bt), bg)]
    for i in range(len(fr)):
        C.append(dict(swing=(S[i], X[i], F[i]), lag=L[i], roll=R[i], grip=G[i], up=U[i], low=D[i],
                      shoulder=(0.35 * S[i], 0.25 * S[i]), elbow=(-0.55 - 0.012 * S[i], -0.35 + 0.0006 * V[i], -1.0),
                      bat=(BX[i], BY[i], BZ[i], BT[i], BG[i])))
    info = dict(dur=dur, ends=[e for e in ends if 0.01 < e <= dur + 1e-6], tops=[e for e in tops if 0 < e < dur],
                hits=[(a, b) for a, b in hit_u if 0 <= a < dur], pre=npre)
    return fr, C, info


def _pauses(name, scale):
    t = 0.0; out = []
    for T, up, share, rest in LOOPS[name]:
        t += T
        if rest: out.append((t * scale, up, share, rest * scale)); t += rest
    return out


class Motion:
    """the clips as frame controls for Rig.frame"""

    def __init__(self, rig):
        self.rig = rig
        # the wrists that hold the two at rest; the shakes swing around the generator's
        self.w0, self.a0 = rig.wrist_of(rig.gen, HOLD), unit(HOLD['axis'])
        self.b0, self.c0 = rig.wrist_of(rig.bat, BHOLD), unit(BHOLD['axis'])
        self.down = np.array([0, 0, 1.0]) * -TRAVEL * 0.5                # strokes start this far below the hold

    def swing(self, c):
        """a shake frame -> controls"""
        s, x, f = c['swing']
        w = self.w0 + self.down + self.a0 * s + np.array([x, f, 0.0])
        # lag tips the dial end back and forth in the plane of the forearm; roll about the forearm
        side = unit(np.cross(np.array([0.32, 0.72, 0.0]), self.a0))
        a = turn(side, c['lag']) @ self.a0
        a = turn(unit(np.array([0.32, 0.72, 0.3])), c['roll']) @ a
        bx, by, bz, bt, bg = c['bat']
        return dict(gen=dict(wrist=w, axis=a, grip=c['grip'], shoulder=c['shoulder'], elbow=c['elbow']), parts=parts(c['up'], c['low']),
                    bat=dict(wrist=self.b0 + [bx, by, bz], axis=turn(side, bt) @ self.c0, bend=BHOLD['bend'], grip=bg, shoulder=(0.4 * bz, 0.0)))

    def shake(self, name):
        t, C, info = shake(name)
        return t, [self.swing(c) for c in C], info

    def path(self, dur, gen, bat):
        """a hand-made move: keys = [(time, wrist, axis, bend, grip)] for each hand, cubic through all of them, still at both ends"""
        n = int(round(dur * FPS)); t = np.arange(n + 1) / FPS; out = []
        for keys in (gen, bat):
            kt = [k[0] for k in keys]; cub = lambda i: CubicSpline(kt, np.array([np.atleast_1d(k[i]) for k in keys], float), bc_type='clamped')(np.clip(t, kt[0], kt[-1]))
            out.append((cub(1), cub(2), cub(3)[:, 0], cub(4)[:, 0]))
        W, A = out[0][:2]
        along = np.einsum('ij,ij->i', W, A / np.linalg.norm(A, axis=1, keepdims=True))
        ext = np.concatenate([np.full(1, along[0]), along]); tt = np.concatenate([[t[0] - 1 / FPS], t])
        fine = np.arange(tt[0], tt[-1], 1 / 240); al = gaussian_filter1d(CubicSpline(tt, ext)(fine), 4)
        up, _ = weight(fine, al, 8.4, 0.13); low, _ = weight(fine, al, 9.3, 0.15)
        fade = ease(t / 0.05) * ease((dur - t) / 0.12)                   # the weights are at rest at the clip's ends
        U, D = np.interp(t, fine, up) * fade, np.interp(t, fine, low) * fade
        c = lambda q, i: dict(wrist=q[0][i], axis=q[1][i], bend=q[2][i], grip=q[3][i])
        return t, [dict(gen=c(out[0], i), bat=c(out[1], i), parts=parts(U[i], D[i])) for i in range(n + 1)]


# ---- the clips --------------------------------------------------------------------------------------------------------------
LONG = {'Shake1': 'ABCABACB', 'Shake2': 'BACBCABA', 'Shake3': 'CABACBAC'}     # about 16 s each: a charge from empty without a seam in play


def clips(rig):
    """{name: (times, poses, text keys, info)}, the cable in them"""
    M = Motion(rig); out = {}; wire = duo.Wire(rig.st, PLUG, bodies); rep = {}

    def solve(C):
        P = []; r = []
        for c in C: P.append(rig.frame(c)); r.append((rig.gen.report, rig.bat.report))
        return P, [wire.world(p) for p in P], r
    # the shakes: the cable swings in during the run-up; every loop's end is led back to the first loop's state there
    loops, home = {}, None
    for k in LOOPS:
        t, C, info = M.shake(k); n0 = info['pre']; P, S, r = solve(C); x = wire.run(S, settle=0.8)
        if home is None: home, first = (x[:n0 + 1], S[:n0 + 1]), C[n0]
        K = 21; f = ease(np.linspace(0, 1, K))[:, None, None]
        off = home[0][-1] - x[n0]; x[n0:n0 + K] += off * (1 - f); x[-K:] += (home[0][-K:] - x[-K:]) * f
        x[n0:n0 + K], x[-K:] = wire.tidy(x[n0:n0 + K], S[n0:n0 + K]), wire.tidy(x[-K:], S[-K:])
        loops[k] = (P[n0:], S[n0:], x[n0:], r[n0:], info, C[n0:]); rep[k] = r[n0:]
    X0 = loops['ShakeA'][2][0]
    W0, A0, G0 = first['gen']['wrist'], unit(first['gen']['axis']), first['gen']['grip']; B0, C0, H0 = first['bat']['wrist'], unit(first['bat']['axis']), first['bat']['grip']
    wa, wl = rig.wrist_of(rig.gen, AWAY), rig.wrist_of(rig.gen, LOOK); aa, al = unit(AWAY['axis']), unit(LOOK['axis'])
    ba, bl = rig.wrist_of(rig.bat, BAWAY), rig.wrist_of(rig.bat, BLOOK); ca, cl = unit(BAWAY['axis']), unit(BLOOK['axis'])
    top = M.w0 + np.array([0.5, 0.4, 1.1]); L = np.array
    # draw: the battery from below left, the generator right after it from below right, a little past the hold, down into the first stroke
    out['Draw'] = M.path(0.80, [(0.0, wa, aa, 4, 0.0), (0.12, wa + L([0.0, 0.1, 0.4]), aa, 4, 0.1), (0.28, wa + 0.30 * (top - wa) + [-1.2, 0.8, 0], unit(0.75 * aa + 0.25 * A0), 6, 0.2),
                                (0.55, top, unit(turn(L([1.0, 0, 0]), 7) @ A0), 14, 0.45), (0.80, W0, A0, 12, G0)],
                         [(0.0, ba, ca, 2, 0.1), (0.20, ba + 0.55 * (B0 - ba) + [-0.8, 0.6, 0.4], unit(0.5 * ca + 0.5 * C0), 5, 0.2), (0.40, B0 + [0.2, 0.2, 0.9], unit(C0 + [0.02, -0.06, 0]), 9, 0.25),
                          (0.58, B0 + [0, 0, -0.2], C0, 8, 0.1), (0.80, B0, C0, 8, H0)])
    # look at the meter: the generator's top to the player, a small settle, hold; the battery sinks a little
    past = wl + L([0.35, -0.45, 0.45])
    out['Inspect'] = M.path(1.10, [(0.0, W0, A0, 12, G0), (0.12, W0 + 0.25 * (wl - W0) + [-0.3, 0, 0.5], unit(0.8 * A0 + 0.2 * al), 12, 0.1),
                                   (0.36, past, unit(al + [0.05, -0.07, -0.05]), 9, 0.15), (0.52, wl + [-0.08, 0.1, -0.12], unit(al + [-0.015, 0.02, 0.015]), 11, 0.0),
                                   (0.70, wl + [0.02, 0, 0.03], al, 10.5, 0.0), (0.92, wl + [0.05, -0.03, 0.09], unit(al + [0.006, 0, 0]), 10.5, 0.0), (1.10, wl, al, 10.5, 0.0)],
                            [(0.0, B0, C0, 8, H0), (0.16, B0 + [0, 0, 0.25], C0, 8, 0.1), (0.50, bl + [0, 0, -0.25], cl, 8, 0.0), (0.75, bl + [0, 0, 0.05], cl, 8, 0.0), (1.10, bl, cl, 8, 0.0)])
    out['Stow'] = M.path(0.50, [(0.0, wl, al, 10.5, 0.0), (0.12, wl + [0.15, 0.1, 0.5], unit(al + [-0.05, 0.06, 0.05]), 11, 0.2),
                                (0.33, wl + 0.5 * (wa - wl) + [0.4, 1.6, 0], unit(0.45 * al + 0.55 * aa), 8, 0.1), (0.50, wa, aa, 4, 0.0)],
                         [(0.0, bl, cl, 8, 0.0), (0.10, bl + [0, 0, 0.3], cl, 8, 0.1), (0.30, bl + 0.55 * (ba - bl), unit(0.5 * cl + 0.5 * ca), 5, 0.1), (0.45, ba, ca, 2, 0.1), (0.50, ba, ca, 2, 0.1)])
    text = dict(Draw=[(0.0, 'start'), (0.0333, 'BlendIn:4'), (0.80, 'end')], Inspect=[(0.0, 'start'), (0.0333, 'BlendIn:7'), (1.10, 'end')],
                Stow=[(0.0, 'start'), (0.0333, 'BlendIn:2'), (0.40, 'BlendOut:4'), (0.50, 'end')])
    x = None
    for k in ('Draw', 'Inspect', 'Stow'):
        t, C = out[k]; P, S, r = solve(C); x = wire.run(S, x=dict(Draw=None, Inspect=X0, Stow=x if x is None else x[-1])[k], settle=0.8 if k == 'Draw' else 0.0)
        if k == 'Draw':                                                  # hand over to the shake
            K = 16; f = ease(np.linspace(0, 1, K))[:, None, None]; x[-K:] += (X0 - x[-1]) * f; x[-K:] = wire.tidy(x[-K:], S[-K:])
        for p, q, s in zip(P, x, S): wire.put(p, q, s)
        out[k] = (t, P, text[k], {}); rep[k] = r; check(k, wire, S)
    for k in LOOPS:
        P, S, x = loops[k][:3]; check(k, wire, S)
        for p, q, s in zip(P, x, S): wire.put(p, q, s)
    for k, order in LONG.items():
        P, t0, ends, hits = [], 0.0, [], []
        for ch in order:
            q = loops['Shake' + ch]; info = q[4]
            P += q[0][:-1]; ends += [t0 + e for e in info['ends']]; hits += [t0 + h[0] for h in info['hits']]; t0 += info['dur']
        P.append(q[0][-1]); t = np.arange(len(P)) / FPS
        out[k] = (t, P, [(0.0, 'start'), (0.0333, 'BlendIn:3'), (t[-1], 'end')], dict(ends=ends, hits=hits))
    return out, loops, rep


def check(k, wire, S):
    e = wire.ends(S); h = wire.cable.hold; d = np.linalg.norm(e[:, h + 1] - e[:, h], axis=1); full = wire.cable.seg * (wire.cable.n - 2 * h)
    print('%-8s cable ends %.1f..%.1f apart of %.1f%s' % (k, d.min(), d.max(), full, '   TOO SHORT' if d.max() > 0.97 * full else ''))


def script(times):
    duo.script(times, 'Kinetic', os.path.join(common.MOD, 'NVSE', 'user_defined_functions', 'JERK', 'Kinetic.gek'), ('Draw', 'Shake1', 'Shake2', 'Shake3', 'Inspect', 'Stow'))


def main():
    st = common.stage()
    if not os.path.exists(GRIPS): json.dump(grips(st), open(GRIPS, 'w'), indent=1)
    g = json.load(open(GRIPS)); rig = duo.Rig(st, g['generator'], g['battery'])
    out = os.path.join(common.MOD, 'meshes', 'characters', '_male', 'idleanims', 'JERK', 'Kinetic'); os.makedirs(out, exist_ok=True)
    cl, loops, rep = clips(rig); times = {}
    for k, (t, P, text, info) in cl.items():
        size = duo.write(P, t, text, os.path.join(out, k + '.kf'))
        print('%-8s %5.2f s %4d kB  strokes %d' % (k, t[-1], size // 1024, len(info.get('ends', []))))
        times[k] = dict(length=round(float(t[-1]), 4), strokes=[round(e, 3) for e in info.get('ends', [])])
    json.dump(times, open(os.path.join(HERE, 'kinetic_times.json'), 'w'), indent=1)
    script(times)
    for k, r in rep.items():
        for i, nm in enumerate(('right', 'left')):
            q = lambda w: '%.0f..%.0f' % (min(x[i][w] for x in r), max(x[i][w] for x in r))
            print('%-8s %-5s elbow %s roll %s flex %s ulnar %s short %.2f' % (k, nm, q('elbow'), q('roll'), q('flex'), q('ulnar'), max(x[i]['short'] for x in r)))
    A = loops['ShakeA'][0][0]
    for k, q in loops.items():
        for nm, P in (('start', q[0][0]), ('end', q[0][-1])):
            dt = max((np.linalg.norm(P[n][0] - A[n][0]), n) for n in A); da = max((np.degrees(2 * np.arccos(min(1, abs(P[n][1] @ A[n][1])))), n) for n in A)
            print('%s %s against A: moved %.3f (%s), turned %.2f deg (%s)' % (k, nm, *dt, *da))


if __name__ == '__main__':
    main()
