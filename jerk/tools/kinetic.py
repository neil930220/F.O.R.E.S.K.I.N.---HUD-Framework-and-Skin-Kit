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
SPRINGS = json.load(open(os.path.join(HERE, 'kinetic_springs.json')))   # each spring: 9 half turns that slide and tip (from the model)
SHORT, LONG_, REST = -0.6, 2.1, 0.6                                     # how far a head may be pushed out along the rod, and where it sits at rest
PLUG = ('##JERKLowerWeight', trs(np.array([0, 0, -9.7 - LOW]), np.eye(3), 1.0))


def grips(st):
    g = duo.fit_grip(st, 'R', st.props[0], common.NODE_R, 114.0, 6.8, -1.70, 3.0, (-1.0, 1.1, 1.2))      # between the two springs: neither thumb nor little finger reaches the coils
    b = duo.fit_grip(st, 'L', st.battery, common.NODE, 90.0, 6.7, -1.9, 0.0, (0.5, -1.1, 0.8))
    return dict(generator=g, battery=b)


def parts(up, low, nod=(0.0, 0.0)):
    """up, low: the heads' shifts from rest along the rod, both counted upwards; nod: both heads tipped about the generator's
    x and y (degrees)"""
    a = np.radians(np.hypot(*nod)); k = np.sin(a / 2) / max(a, 1e-9) * np.radians(1.0)
    N = np.array([np.cos(a / 2), nod[0] * k * 1.0, nod[1] * k * 1.0, 0.0]) if a > 1e-9 else np.array([1.0, 0, 0, 0]); out = {}
    d = {'Upper': REST + up, 'Lower': REST - low}
    out['##JERKUpperWeight'] = (np.array([0, 0, UP + d['Upper']]), N, None); out['##JERKLowerWeight'] = (np.array([0, 0, LOW - d['Lower']]), N.copy(), None)
    for q in SPRINGS:
        o = d[q['node'][6:11]]; c, e = np.radians(q['turn_deg']) / 2, o * q['tip_rad_per_unit'] / 2; sg = 1 if q['rest_z'] > 0 else -1
        out[q['node']] = (np.array([0, 0, q['rest_z'] + sg * o * q['slide']]),
                          np.array([np.cos(c) * np.cos(e), np.cos(c) * np.sin(e), np.sin(c) * np.sin(e), np.sin(c) * np.cos(e)]), None)      # Rz(turn) Rx(tip)
    return out


def bodies(S, n):
    """what the cable must stay out of"""
    q = lambda k: np.array([s[k] for s in S])
    return [rope.Block(q('low'), (0, 0, 0), (3.15, 3.15, 1.9), True, skip=range(n - 4, n + 1)), rope.Block(q('gen'), (0, 0, 8.9), (3.2, 3.2, 3.2), True),
            rope.Block(q('bat'), (0, 0, 0.5), (1.6, 1.15, 4.7), skip=(0, 1, 2)), rope.Capsule(q('le'), q('lh'), 2.3), rope.Capsule(q('lh'), q('lk'), 2.2, skip=(0, 1, 2)),
            rope.Capsule(q('re'), q('rh'), 1.9), rope.Capsule(q('rh'), q('rk'), 2.0, skip=(n, n - 1, n - 2))]


# ---- motion ---------------------------------------------------------------------------------------------------------------
# the generator (right hand, x mirrored) and the battery (left hand, as it is)
HOLD = dict(prop=np.array([-11.9, 22.6, -7.75]), axis=np.array([0.10, -0.36, 1.0]))
LOOK = dict(prop=np.array([-7.7, 17.9, -6.4]), axis=np.array([0.36, -0.86, 0.52]))
AWAY = dict(prop=np.array([-13.0, 11.5, -27.0]), axis=np.array([-0.45, 0.15, 1.0]))
BHOLD = dict(prop=np.array([-8.9, 20.0, -9.3]), axis=np.array([-0.06, -0.10, 1.0]), bend=8.0)
BLOOK = dict(prop=np.array([-10.6, 19.5, -9.8]), axis=np.array([-0.12, -0.04, 1.0]), bend=8.0)
BAWAY = dict(prop=np.array([-11.0, 12.5, -24.0]), axis=np.array([-0.30, 0.20, 1.0]), bend=2.0)


def head(t, along, out, x=0.0, v=0.0, acc=None, z=0.36):
    """a head on its spring when the grip's middle moves by `along` on the rod: its shift from rest and the force it puts on
    the grip, both counted upwards, force in units of spring stretch. out: +1 the upper head, -1 the lower one. It gets stiff and
    loses its swing in the last part before the coils close or the rod would end. acc: the grip's
    acceleration along the rod, where the rod turns as well"""
    hz, soft, k, c = 2.0 if out > 0 else 1.9, 0.8, 26.0, 2.6            # the lower one carries the cable
    a, b = (SHORT - REST, LONG_ - REST) if out > 0 else (REST - LONG_, REST - SHORT)
    acc = np.gradient(np.gradient(along, t), t) if acc is None else acc; w = 2 * np.pi * hz; sub = 8; dt = (t[1] - t[0]) / sub; X, F, V = [x], [x], [v]
    for i in range(1, len(t)):
        for q in range(sub):
            o = max(x - (b - soft), 0) - max((a + soft) - x, 0); f = x + k * o * abs(o) / soft
            v += dt * (-w * w * f - (2 * z + c * abs(o) / soft) * w * v - (acc[i - 1] + (acc[i] - acc[i - 1]) * (q + 1) / sub)); x += dt * v
        X.append(x); F.append(f); V.append(v)
    return np.array(X), np.array(F), np.array(V)


def inside(up, low, m=0.02):
    """never past the range the model allows"""
    return np.clip(up, SHORT - REST + m, LONG_ - REST - m), np.clip(low, REST - LONG_ + m, REST - SHORT - m)


# one stroke, in frames at 60: (push up, stop at the top, push down, stop at the bottom, length): the arm throws and stops, the
# heads fly on. A loop starts and ends still at the bottom, with the plain stroke, so that every loop can follow every other
STD = (13, 11, 13, 11, 1.00)
LOOPS = {
    'ShakeA': [STD, (13, 12, 13, 11, 1.05), (12, 10, 13, 11, 0.95), (14, 12, 13, 12, 1.07), STD],
    'ShakeB': [STD, (13, 12, 14, 12, 1.07), (12, 10, 12, 20, 0.93), (13, 12, 13, 11, 1.03), STD],
    'ShakeC': [STD, (12, 10, 13, 11, 0.94), (13, 11, 12, 11, 1.02), (14, 13, 13, 12, 1.08), (12, 11, 13, 11, 0.97), STD]}
TRAVEL = 8.8                                                            # units from bottom to top of a stroke of length 1
RUN = 5                                                                 # plain strokes before a loop: the springs swing evenly by then
PRE = 2 * sum(STD[:4])                                                  # frames of them that the cable gets


def push(f, p=0.84):
    """0 - 1: a firm start, faster and faster, then a hard stop (p = the share of the time spent getting faster)"""
    g = np.linspace(0, 1, 1001); v = np.where(g < p, np.sin(np.pi / 2 * np.minimum(g / p, 1)) ** 1.5, np.cos(np.pi / 2 * np.clip((g - p) / (1 - p), 0, 1)) ** 1.5)
    c = np.concatenate([[0], np.cumsum((v[1:] + v[:-1]) / 2)]); return np.interp(f, g, c / c[-1])


def strokes(seq, t0, wander):
    """[(start, end, height there, height after)] of the pushes (0 = bottom, 1 = a full stroke); wander: the strokes whose bottom may
    sit a little higher or lower"""
    out, low, t = [], 0.0, t0
    for n, (u, a, d, b, up) in enumerate(seq):
        nxt = 0.04 * (((n * 7) % 5) - 2) / 2 if n in wander else 0.0; u, a, d, b = [q / FPS for q in (u, a, d, b)]
        out += [(t, t + u, low, up), (t + u + a, t + u + a + d, up, nxt)]; t += u + a + d + b; low = nxt
    return out, t


def shake(name):
    """one loop: (times, list of frame controls, info), with a run-up of plain strokes. The heads are simulated from the hand's
    path; in the last stroke what is left of the loop's own swing is led back to the even one"""
    pre, post = [STD] * RUN, [STD] * 2
    T = lambda s: sum(sum(x[:4]) for x in s) / FPS
    m = len(LOOPS[name]); P, stop = strokes(pre + LOOPS[name] + post, -T(pre), range(RUN + 1, RUN + m - 2))
    dur = T(LOOPS[name]); n = int(round(dur * FPS)); std = sum(STD[:4]) / FPS
    h = 1 / 240; t = np.arange(round(-T(pre) * 240), round(stop * 240) + 1) * h; at = lambda a: int(round((a - t[0]) / h))
    y = np.zeros_like(t)
    for a, b, p, q in P: y[t >= a - 1e-9] = p + (q - p) * push(np.clip((t[t >= a - 1e-9] - a) / (b - a), 0, 1))
    y = gaussian_filter1d(y, 0.009 / h, mode='nearest')
    s = TRAVEL * y                                                      # travel of the wrist along the stroke
    rng = np.random.default_rng({'ShakeA': 3, 'ShakeB': 11, 'ShakeC': 23}[name])
    env = np.clip(np.minimum(t, dur - t) / 0.6, 0, 1); env = env * env * (3 - 2 * env)

    def drift(amp, step=0.6):
        """slow wandering, nothing at the seams"""
        k = np.arange(t[0] - 2, t[-1] + 2, step); return amp * CubicSpline(k, rng.uniform(-1, 1, len(k)))(t) * env
    # the heads and the hand pull on each other: the arm gives a little when a spring is at its end
    give = np.zeros_like(t); i0, i1, k = at(0), at(dur), at(std) - at(0); lead = ease(np.arange(k + 1) / k)

    def even(a):
        """the last stroke of a loop led to the same place in the run-up"""
        a = a.copy(); a[i1 - k:i1 + 1] += lead * (a[i0 - k:i0 + 1] - a[i1 - k:i1 + 1]); a[i1 + 1:i1 + 1 + k] = a[i0 - k + 1:i0 + 1]; return a
    for _ in range(4):
        (up, fu, vu), (low, fl, vl) = head(t, s + give, 1), head(t, s + give, -1)
        up, fu, low, fl, vu, vl = [even(a) for a in (up, fu, low, fl, vu, vl)]; pull = fu + fl
        pull = 3 * np.tanh(pull / 3); give = even(spring(t, 0.075 * pull, 2 * np.pi * 3.4, 0.6))
    up, low = inside(up, low); s = s + give; v = np.gradient(s, h)
    # the wrist flicks ahead of the arm: tipped up before the push up has got going, tipped down before the push down, a little past
    # it at each stop, and it gives way when the heads come to their ends
    ahead = np.interp(t + 0.045, t, y)
    lag = even(spring(t, 12.5 * (ahead - 0.5) - 0.9 * pull, 2 * np.pi * 4.6, 0.48))
    roll = even(spring(t, v * 0.040, 2 * np.pi * 3.2, 0.5)) + drift(1.6)
    side = 0.055 * s + even(spring(t, v * 0.006, 2 * np.pi * 2.6, 0.5)) + drift(0.35)
    fwd = 0.012 * (s - TRAVEL / 2) ** 2 + 0.10 * s + drift(0.30)        # an arc around the elbow, hardly nearer to the eyes at the top
    # the heads nod after the wrist, sideways to the rod
    nod = lambda a, g: 2.3 * np.tanh(g * even(spring(t, a, 2 * np.pi * 2.6, 0.22) - a) / 2.3)
    nl, nr = nod(lag, 0.30), nod(roll, 0.30)
    # the fist closes hard while it throws and while it stops the weights
    eff = np.clip(gaussian_filter1d(np.abs(np.gradient(v, h)), 0.030 / h) / 900 + gaussian_filter1d(np.abs(pull), 0.03 / h) / 9, 0, 1)
    grip = 0.08 + 1.05 * eff
    for T0, rest in _pauses(name): grip -= 0.95 * np.exp(-((t - T0 - rest * 0.6) / 0.08) ** 2)      # the hand opens a little and takes a new hold
    grip = even(gaussian_filter1d(np.clip(grip, -0.7, 1.2), 0.025 / h))
    lo = np.interp(0, t, s)
    # the battery hand: steadier; pulled a little the other way by each stroke, late and soft, and braced on the hard ones
    bz = even(spring(t, -0.085 * (s - TRAVEL / 2) - 0.007 * v, 2 * np.pi * 2.4, 0.42)) + drift(0.28)
    bx = even(spring(t, 0.006 * v, 2 * np.pi * 1.9, 0.5)) + drift(0.35); by = drift(0.25)
    bt = even(spring(t, -0.045 * v, 2 * np.pi * 2.3, 0.4)) + drift(1.2)
    bg = even(gaussian_filter1d(np.clip(0.10 + 0.40 * eff, 0, 0.9), 0.04 / h))
    z0 = lambda a: a - np.interp(0, t, a)
    fr = np.arange(-PRE, n + 1) / FPS; g = lambda a: np.interp(fr, t, a)
    S, L, R, X, F, G, U, D, NL, NR, V = [g(a) for a in (s - lo, lag, roll, side, fwd, grip, up, low, nl, nr, gaussian_filter1d(v, 0.02 / h))]
    BX, BY, BZ, BT, BG = [g(a) for a in (z0(bx), by, z0(bz), z0(bt), bg)]; C = []
    for i in range(len(fr)):
        C.append(dict(swing=(S[i], X[i], F[i]), lag=L[i], roll=R[i], grip=G[i], up=U[i], low=D[i], nod=(NL[i], NR[i]),
                      shoulder=(0.30 * S[i], 0.20 * S[i] + 0.006 * V[i]), elbow=(-0.55 - 0.022 * S[i], -0.35 + 0.0020 * V[i], -1.0),
                      bat=(BX[i], BY[i], BZ[i], BT[i], BG[i])))
    # a charge pulse each time the heads come to an end after a stop: two for a stroke
    mid = gaussian_filter1d((up + low) / 2, 2); ends = []
    for a, b, p, q in P:
        if -1e-6 <= a < dur - 1e-6:
            i, j = at(b - 0.05), at(b + 0.14); ends.append(float(t[i + (mid[i:j] * np.sign(q - p)).argmax()]))
    info = dict(dur=dur, ends=ends, hits=[], pre=PRE, tail=(U[:PRE + 1], D[:PRE + 1], NL[:PRE + 1], NR[:PRE + 1]), speed=(np.interp(0, t, vu), np.interp(0, t, vl)),
                heads=(up[i0:i1 + 1], low[i0:i1 + 1], s[i0:i1 + 1], t[i0:i1 + 1], lag[i0:i1 + 1], grip[i0:i1 + 1], [q for q in P if -1e-6 <= q[0] < dur - 1e-6]))
    return fr, C, info


def _pauses(name):
    t = 0.0; out = []
    for x in LOOPS[name]:
        t += sum(x[:4]) / FPS
        if x[3] > 16: out.append((t - x[3] / FPS, x[3] / FPS))
    return out


class Motion:
    """the clips as frame controls for Rig.frame"""

    def __init__(self, rig):
        self.rig = rig
        # the wrists that hold the two at rest; the shakes swing around the generator's
        self.w0, self.a0 = rig.wrist_of(rig.gen, HOLD), unit(HOLD['axis'])
        self.b0, self.c0 = rig.wrist_of(rig.bat, BHOLD), unit(BHOLD['axis'])
        self.down = np.array([0, 0, 1.0]) * -TRAVEL * 0.5                # strokes start this far below the hold
        self.side, self.fore = unit(np.cross(np.array([0.32, 0.72, 0.0]), self.a0)), unit(np.array([0.32, 0.72, 0.3]))
        rig.frame(dict(gen=dict(wrist=self.w0, axis=self.a0), bat=dict(wrist=self.b0, axis=self.c0))); rig.st.pose(extra=rig.frame(dict(gen=dict(wrist=self.w0, axis=self.a0), bat=dict(wrist=self.b0, axis=self.c0))))
        R = rig.st.node(common.NODE_R).world[:3, :3]                     # turns written for a left hand are the other way round in the mirror
        self.nod = -np.array([R.T @ (self.side * duo.MIR), R.T @ (self.fore * duo.MIR)])[:, :2]; self.tail = None

    def swing(self, c):
        """a shake frame -> controls"""
        s, x, f = c['swing']
        w = self.w0 + self.down + self.a0 * s + np.array([x, f, 0.0])
        # lag tips the dial end back and forth in the plane of the forearm; roll about the forearm
        a = turn(self.side, c['lag']) @ self.a0
        a = turn(self.fore, c['roll']) @ a
        bx, by, bz, bt, bg = c['bat']
        return dict(gen=dict(wrist=w, axis=a, grip=c['grip'], shoulder=c['shoulder'], elbow=c['elbow']), parts=parts(c['up'], c['low'], np.array(c['nod']) @ self.nod),
                    bat=dict(wrist=self.b0 + [bx, by, bz], axis=turn(self.side, bt) @ self.c0, bend=BHOLD['bend'], grip=bg, shoulder=(0.4 * bz, 0.0)))

    def shake(self, name):
        t, C, info = shake(name)
        if self.tail is None: self.tail, self.speed = info['tail'], info['speed']
        return t, [self.swing(c) for c in C], info

    def path(self, dur, gen, bat, first=False, last=False):
        """a hand-made move: keys = [(time, wrist, axis, bend, grip)] for each hand, cubic through all of them, still at both ends.
        The heads swing with it: first = they come from the shakes and die down, last = they go over into the shakes"""
        t, out = duo.moves(dur, gen, bat); n = len(t) - 1
        W, A = out[0][:2]
        fine = np.arange(0, t[-1] + 1 / 480, 1 / 240); at = lambda q: np.interp(fine, t, q); a = A / np.linalg.norm(A, axis=1, keepdims=True)
        w = np.array([gaussian_filter1d(CubicSpline(t, W[:, k])(fine), 4, mode='nearest') for k in range(3)])          # what counts is the push along the rod as it lies then
        acc = sum(np.gradient(np.gradient(w[k], fine), fine) * at(a[:, k]) for k in range(3))
        u, l, nl, nr = self.tail
        X = [np.interp(t, fine, head(fine, None, o, *((q[-1], v) if first else (0.0, 0.0)), acc=acc, z=0.13)[0]) for o, q, v in ((1, u, self.speed[0]), (-1, l, self.speed[1]))]
        N = [q[-1] * np.exp(-t / 0.28) * np.cos(2 * np.pi * 2.4 * t) if first else 0 * t for q in (nl, nr)]
        if last:
            k = 14; f = ease(np.arange(k) / (k - 1)); X = [np.append(x[:-k], x[-k:] + f * (q[-k:] - x[-k:])) for x, q in zip(X, (u, l))]
            N = [np.append(x[:-k], f * q[-k:]) for x, q in zip(N, (nl, nr))]
        else: X, N = [[a * ease((dur - t) / 0.20) for a in q] for q in (X, N)]       # at rest at the clip's end
        U, D = inside(*X); c = lambda q, i: dict(wrist=q[0][i], axis=q[1][i], bend=q[2][i], grip=q[3][i])
        return t, [dict(gen=c(out[0], i), bat=c(out[1], i), parts=parts(U[i], D[i], np.array([N[0][i], N[1][i]]) @ self.nod)) for i in range(n + 1)]


# ---- the clips --------------------------------------------------------------------------------------------------------------
LONG = {'Shake1': 'ABCA', 'Shake2': 'BCAB', 'Shake3': 'CABC'}             # about 17 s each: a charge from empty without a seam in play


def others(rig, M, first):
    """draw, inspect and stow around the first frame of the shakes"""
    out = {}
    W0, A0, G0 = first['gen']['wrist'], unit(first['gen']['axis']), first['gen']['grip']; B0, C0, H0 = first['bat']['wrist'], unit(first['bat']['axis']), first['bat']['grip']
    wa, wl = rig.wrist_of(rig.gen, AWAY), rig.wrist_of(rig.gen, LOOK); aa, al = unit(AWAY['axis']), unit(LOOK['axis'])
    ba, bl = rig.wrist_of(rig.bat, BAWAY), rig.wrist_of(rig.bat, BLOOK); ca, cl = unit(BAWAY['axis']), unit(BLOOK['axis'])
    top = M.w0 + np.array([0.5, 0.4, 1.1]); L = np.array
    # draw: the battery from below left, the generator right after it from below right, a little past the hold, down into the first stroke
    out['Draw'] = M.path(0.80, [(0.0, wa, aa, 4, 0.0), (0.12, wa + L([0.0, 0.1, 0.4]), aa, 4, 0.1), (0.25, wa + 0.32 * (top - wa) + [-1.2, 0.8, 0], unit(0.75 * aa + 0.25 * A0), 6, 0.2),
                                (0.45, top, unit(turn(L([1.0, 0, 0]), 14) @ A0), 14, 0.35), (0.50, top + [0, 0, 0.15], unit(turn(L([1.0, 0, 0]), 13) @ A0), 14, 0.6),
                                (0.69, W0 + [0, 0, 0.12], unit(turn(L([1.0, 0, 0]), -3) @ A0), 12, 0.8), (0.80, W0, A0, 12, G0)],
                         [(0.0, ba, ca, 2, 0.1), (0.20, ba + 0.55 * (B0 - ba) + [-0.8, 0.6, 0.4], unit(0.5 * ca + 0.5 * C0), 5, 0.2), (0.40, B0 + [0.2, 0.2, 0.9], unit(C0 + [0.02, -0.06, 0]), 9, 0.25),
                          (0.58, B0 + [0, 0, -0.2], C0, 8, 0.1), (0.80, B0, C0, 8, H0)], last=True)
    # look at the meter: the generator's top to the player, a small settle, hold; the battery sinks a little
    past = wl + L([0.35, -0.45, 0.45])
    out['Inspect'] = M.path(1.10, [(0.0, W0, A0, 12, G0), (0.12, W0 + 0.25 * (wl - W0) + [-0.3, 0, 0.5], unit(0.8 * A0 + 0.2 * al), 12, 0.1),
                                   (0.36, past, unit(al + [0.05, -0.07, -0.05]), 9, 0.15), (0.52, wl + [-0.08, 0.1, -0.12], unit(al + [-0.015, 0.02, 0.015]), 11, 0.0),
                                   (0.70, wl + [0.02, 0, 0.03], al, 10.5, 0.0), (0.92, wl + [0.05, -0.03, 0.09], unit(al + [0.006, 0, 0]), 10.5, 0.0), (1.10, wl, al, 10.5, 0.0)],
                            [(0.0, B0, C0, 8, H0), (0.16, B0 + [0, 0, 0.25], C0, 8, 0.1), (0.50, bl + [0, 0, -0.25], cl, 8, 0.0), (0.75, bl + [0, 0, 0.05], cl, 8, 0.0), (1.10, bl, cl, 8, 0.0)], first=True)
    out['Stow'] = M.path(0.50, [(0.0, wl, al, 10.5, 0.0), (0.12, wl + [0.15, 0.1, 0.5], unit(al + [-0.05, 0.06, 0.05]), 11, 0.2),
                                (0.33, wl + 0.5 * (wa - wl) + [0.4, 1.6, 0], unit(0.45 * al + 0.55 * aa), 8, 0.1), (0.50, wa, aa, 4, 0.0)],
                         [(0.0, bl, cl, 8, 0.0), (0.10, bl + [0, 0, 0.3], cl, 8, 0.1), (0.30, bl + 0.55 * (ba - bl), unit(0.5 * cl + 0.5 * ca), 5, 0.1), (0.45, ba, ca, 2, 0.1), (0.50, ba, ca, 2, 0.1)])
    return out


TEXT = dict(Draw=[(0.0, 'start'), (0.0333, 'BlendIn:4'), (0.80, 'end')], Inspect=[(0.0, 'start'), (0.0333, 'BlendIn:7'), (1.10, 'end')],
            Stow=[(0.0, 'start'), (0.0333, 'BlendIn:2'), (0.40, 'BlendOut:4'), (0.50, 'end')])


def main():
    st = common.stage()
    if not os.path.exists(GRIPS): json.dump(grips(st), open(GRIPS, 'w'), indent=1)
    g = json.load(open(GRIPS)); rig = duo.Rig(st, g['generator'], g['battery']); M = Motion(rig)
    duo.save('Kinetic', *duo.bake(rig, duo.Wire(st, PLUG, bodies), LOOPS, LONG, M.shake, lambda first: others(rig, M, first), TEXT))


if __name__ == '__main__': main()
