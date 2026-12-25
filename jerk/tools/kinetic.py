"""The Kinetic (the shake generator) in the right hand, the battery in the left one: draw, three shake loops, inspect, stow.
Hands, cable and writing are duo.py's; here is how the generator is held and moved. The right hand's numbers are written as if
it were a left hand (x mirrored)."""
import json, os, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline, PchipInterpolator
import common, duo, rope, sounds
from duo import FPS, ease, spring, turn, unit
from fp import HERE
from scene import trs

GRIPS = os.path.join(HERE, 'kinetic_grip.json')
UP, LOW = 7.952, -7.952
SPRINGS = json.load(open(os.path.join(HERE, 'kinetic_springs.json')))   # each spring: 9 half turns that slide and tip (from the model)
SHORT, LONG_, REST = -0.6, 2.1, 0.6                                     # how far a head may be pushed out along the rod, and where it sits at rest
PLUG = ('##JERKLowerWeight', trs(np.array([0, 0, -9.7 - LOW]), np.eye(3), 1.0))


def grips(st):
    g = duo.fit_grip(st, 'R', st.props[0], common.NODE_R, 114.0, 6.8, -1.70, 3.0, (-1.1, -1.5, 0.1),      # between the two springs: neither thumb nor little finger reaches the coils;
                     mid=(0, 0, 0, 32.0, 22.0), firm=0.03, bent=65.0)                                                # the thumb round the near side, over the fore and the middle finger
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


HZ, HEAD = (3.7, 3.9), (0.22, 0.7, 4.5, 0.6, 0.8)                        # the heads' springs: Hz, lower (it carries the cable) and upper; damping, soft end, its stiffness and damping, how much of the push


def head(t, along, out, x=0.0, v=0.0, acc=None):
    """a head on its spring when the grip's middle moves by `along` on the rod: its shift from rest and the force it puts on
    the grip, both counted upwards, force in units of spring stretch. out: +1 the upper head, -1 the lower one. It gets stiff and
    loses its swing towards the ends, long before the coils close or the rod would end. acc: the grip's
    acceleration along the rod, where the rod turns as well"""
    hz, z, soft, k, c, much = HZ[out > 0], *HEAD
    a, b = (SHORT - REST, LONG_ - REST) if out > 0 else (REST - LONG_, REST - SHORT)
    acc = much * (np.gradient(np.gradient(along, t), t) if acc is None else acc); w = 2 * np.pi * hz; sub = 8; dt = (t[1] - t[0]) / sub; X, F, V = [x], [x], [v]
    for i in range(1, len(t)):
        for q in range(sub):
            o = max(x - (b - soft), 0) - max((a + soft) - x, 0); f = x + k * o * abs(o) / soft
            v += dt * (-w * w * f - (2 * z + c * abs(o) / soft) * w * v - (acc[i - 1] + (acc[i] - acc[i - 1]) * (q + 1) / sub)); x += dt * v
        X.append(x); F.append(f); V.append(v)
    return np.array(X), np.array(F), np.array(V)


def inside(up, low, m=0.02):
    """never past the range the model allows"""
    return np.clip(up, SHORT - REST + m, LONG_ - REST - m), np.clip(low, REST - LONG_ + m, REST - SHORT - m)


# The arm works like a pair of compasses: the elbow is the point that stays, the forearm the leg that turns, and the fist with the
# generator runs on the arc around it. A stroke is not the same thing up and down: slowly up, a float at the top, faster down, a
# short springy catch at the bottom. And nothing turns together: the forearm first, then the wrist, then fingers and heads. A loop
# starts and ends at the bottom of the plain stroke, so that every loop can follow every other one; in between no stroke is like another
PERIOD = 36                                                             # frames at 60 of one plain stroke: the one that gathers speed for a burst
# A hard shake comes in bursts: five or six quick strokes, the first the strongest, then the arm eases off for one or two, lower and
# softer, and gathers again. Each stroke of a loop: its seconds, its top, the bottom after it (1 = plain), how hard the arm works
LOOPS = {'ShakeA': [(0.495, 1.13, 1.12, 1.0), (0.475, 0.97, 0.90, 1.0), (0.525, 1.07, 1.06, 1.0), (0.485, 0.88, 0.95, 1.0), (0.530, 1.00, 0.88, 0.8), (0.760, 0.84, 1.22, 0.0), (0.640, 0.95, 1.0, 0.5)],
         'ShakeB': [(0.490, 1.14, 1.08, 1.0), (0.515, 1.00, 0.97, 1.0), (0.470, 0.89, 1.08, 1.0), (0.525, 1.07, 0.89, 1.0), (0.485, 0.92, 1.02, 1.0), (0.540, 1.01, 0.89, 0.8), (0.720, 0.90, 1.14, 0.1), (0.790, 0.80, 1.20, 0.0), (0.620, 0.96, 1.0, 0.5)],
         'ShakeC': [(0.500, 1.11, 1.10, 1.0), (0.485, 1.02, 0.94, 1.0), (0.470, 0.89, 0.90, 1.0), (0.525, 1.07, 1.09, 1.0), (0.500, 0.94, 0.95, 1.0), (0.545, 0.98, 0.93, 0.7), (0.800, 0.82, 1.18, 0.0), (0.630, 0.98, 1.0, 0.5)]}
SWING, WAVE = 18.6, (0.08, 0.06)                                        # degrees from bottom to top; the second waves that make top and bottom, up and down differ
RUN = 9                                                                 # plain strokes before a loop: the springs swing evenly by then
PRE = 4 * PERIOD                                                        # frames of them that the cable gets
FORE = (40.0, 12.0)                                                     # the forearm in the middle of the swing: degrees inwards from straight ahead, degrees up
READY, LEAN = -9.0, 30.0                                                # the arm's angle while it waits for the first stroke; degrees the generator leans to the player then
WRIST = (-12.3, -9.2)                                                   # and where the wrist is then: x, z
REACH = 25.6                                                            # from the elbow to the middle of the generator's grip
LOOSE = (4.3, 0.60)                                                     # the wrist as a spring between forearm and fist: Hz, damping. It comes about 0.05 s after the forearm
PULL = 685.0                                                            # gravity, units per second squared


def _wave():
    p = np.linspace(0, 2 * np.pi, 200001); h = np.cos(p) - WAVE[0] * np.cos(2 * p) + WAVE[1] * np.sin(2 * p); lo, hi = h.argmin(), h.argmax()
    return p[lo], (p[hi] - p[lo]) / (2 * np.pi) % 1, (h[hi] + h[lo]) / 2, h[hi] - h[lo]


P0, TOP, MID, SPAN = _wave()                                            # TOP: the share of a stroke that goes up


def wave(u):
    """the plain stroke, -0.5 at the bottom (u whole) .. 0.5 at the top"""
    p = 2 * np.pi * np.asarray(u) + P0; return (np.cos(p) - WAVE[0] * np.cos(2 * p) + WAVE[1] * np.sin(2 * p) - MID) / SPAN


def hump(x, w): return ease(1 - np.abs(x) / w)


def pacing(name):
    """a loop's strokes in time: (frames, stroke numbers, their times, the places of its table on the stroke numbers)"""
    L = LOOPS[name]; m = len(L); std = PERIOD / FPS; fu_ = np.linspace(0, m, m * 4000 + 1); at = [0, *(np.arange(m) + 0.5), m]
    # the pace runs smoothly from stroke to stroke and is the plain one at the seams; a whole number of frames for the loop
    pace = PchipInterpolator(at, [std, *(q[0] for q in L), std])(fu_); add = lambda y: np.concatenate([[0], np.cumsum((y[1:] + y[:-1]) / 2)]) * (fu_[1] - fu_[0]); n = int(round(add(pace)[-1] * FPS))
    room = np.sin(np.pi * fu_ / m) ** 2; return n, fu_, add(pace + room * (n / FPS - add(pace)[-1]) / add(room)[-1]), at


def shake(name):
    """one loop: (times, list of frame controls, info), with a run-up of plain strokes. The heads are simulated from the hand's
    path; in the last stroke what is left of the loop's own swing is led back to the even one"""
    L = LOOPS[name]; m = len(L); std = PERIOD / FPS; n, fu_, ft, at = pacing(name); dur = n / FPS
    h = 1 / 240; i0 = RUN * PERIOD * 4; i1, k = i0 + n * 4, PERIOD * 4; t = (np.arange(i1 + 2 * k + 1) - i0) * h
    rng = np.random.default_rng({'ShakeA': 3, 'ShakeB': 11, 'ShakeC': 23}[name]); env = ease(np.minimum(t, dur - t) / 1.1)

    def drift(amp, step=0.8):
        """slow wandering, nothing at the seams"""
        q = np.arange(t[0] - 2, t[-1] + 2, step); return amp * CubicSpline(q, rng.uniform(-1, 1, len(q)))(t) * env

    def strokes(t): return np.where(t < 0, t / std, np.where(t > dur, m + (t - dur) / std, np.interp(t, ft, fu_)))

    def hand(late=0.0):
        """the curve, about -0.5 .. 0.5, `late` seconds after the hand; tops and bottoms are higher and lower each for itself"""
        u = strokes(t - late); x = wave(u); f = ease(x + 0.5)
        return x * (1 + f * sum((q[1] - 1) * hump(u - i - TOP, TOP) for i, q in enumerate(L)) + (1 - f) * sum((q[2] - 1) * hump(u - i - 1, 0.5) for i, q in enumerate(L)))
    turns = strokes(t); effort = np.where((turns < 0) | (turns > m), L[-1][3], PchipInterpolator(at, [L[-1][3], *(q[3] for q in L), L[-1][3]])(np.clip(turns, 0, m)))
    s = np.radians(SWING) * REACH * hand()          # way of the grip on the arc, around its middle: that is what drives the heads
    lead = ease(np.arange(k + 1) / k)

    def even(a):
        """the last stroke of a loop led to the same place in the run-up"""
        a = a.copy(); a[i1 - k:i1 + 1] += lead * (a[i0 - k:i0 + 1] - a[i1 - k:i1 + 1]); a[i1 + 1:i1 + 1 + k] = a[i0 - k + 1:i0 + 1]; return a

    def each(amp):
        """a factor that is another one for each stroke, 1 at the seams"""
        return 1 + sum(a * hump(turns - i - 1, 0.6) for i, a in enumerate(amp * rng.permutation(np.linspace(-1, 1, m - 1)))) * env
    # the heads and the hand pull on each other: the arm gives a little, softly, when the springs are at their ends
    give = np.zeros_like(t)
    for _ in range(4):
        acc = np.gradient(np.gradient(s + give, t), t) + PULL * (np.cos(np.radians(FORE[1]) + (s + give) / REACH) - np.cos(np.radians(FORE[1])))        # leaning back takes weight off the springs
        (up, fu, vu), (low, fl, vl) = head(t, None, 1, acc=acc), head(t, None, -1, acc=acc)
        up, fu, low, fl, vu, vl = [even(a) for a in (up, fu, low, fl, vu, vl)]
        pull = gaussian_filter1d(3 * np.tanh((fu + fl) / 3), 0.03 / h); give = even(spring(t, 0.05 * pull, 2 * np.pi * 3.6, 1.0))
    up, low = inside(up, low); s = s + give; v = np.gradient(s, h)
    th = np.degrees(s / REACH); vt = np.gradient(th, h)                 # the forearm's angle
    load = np.clip(-pull, 0, None); load = even(gaussian_filter1d(load * load / (load + 0.4), 0.02 / h))         # the weights in the hand, at the bottom only
    # the generator hangs on the wrist as on a soft spring: it comes after the forearm and goes on when that has turned; at the bottom the weights
    # pull it down some more and it springs back, at the top it tips over slowly
    rod = even(spring(t, th + 0.35 * pull * each(0.25), 2 * np.pi * LOOSE[0], LOOSE[1]))
    # up and down are not the same line: outwards on the way up, inwards on the way down, and the forearm rolls with it
    side = vt / 110 * each(0.2); roll = even(spring(t, 2.2 * side + 1.8 * (effort - L[-1][3]), 2 * np.pi * 4.0, 0.7)) + drift(0.9); yaw = even(spring(t, 1.6 * side, 2 * np.pi * 4.6, 0.8)) + drift(0.35)
    # the heads nod after the wrist, sideways to the rod
    nod = lambda a, g: 2.3 * np.tanh(g * even(spring(t, a, 2 * np.pi * 4.2, 0.27) - a) / 2.3)
    nl, nr = nod(rod, 0.16), nod(roll, 0.35)
    # the fist closes last, after the wrist has taken the weights, one finger after the other, and lets go again slowly; at the top only a little
    grip = [even(spring(t, np.interp(t - late, t, 0.02 + 0.16 * effort + a * load + 0.08 * np.clip(pull, 0, None)), 2 * np.pi * 4.2, 0.75)) for late, a in ((0.03, 0.30), (0.02, 0.35), (0.01, 0.38), (0.0, 0.40), (0.013, 0.32))]
    # the elbow is not bolted down: it sinks half a unit under the weights and comes back
    sink = even(spring(t, load * each(0.3), 2 * np.pi * 4.0, 0.7))
    # the battery hand feels every catch too, late and never the same; it is held firm in a burst and hangs a little when the arm eases off
    felt = even(spring(t, np.interp(t - 0.03, t, load * each(0.45)), 2 * np.pi * 3.2, 0.5)); slack = even(spring(t, L[-1][3] - effort, 2 * np.pi * 1.3, 0.8))
    bz = -0.30 * felt - 0.14 * hand(0.06) - 0.45 * slack + drift(0.22); bx = even(spring(t, 0.004 * v, 2 * np.pi * 3.0, 0.7)) + drift(0.35); by = -0.10 * felt + drift(0.25)
    bt = 1.0 * felt - 0.9 * hand(0.12) + 1.6 * slack + drift(1.2); bg = even(gaussian_filter1d(0.10 + 0.16 * felt - 0.10 * slack, 0.02 / h))
    fr = np.arange(-PRE, n + 1 + PERIOD) / FPS; g = lambda a: np.interp(fr, t, a); C = []
    q = {k: g(a) for k, a in dict(fore=th, yaw=yaw, sink=sink, rod=rod, roll=roll, up=up, low=low).items()}; N, H, B = [np.column_stack([g(a) for a in x]) for x in ((nl, nr), grip, (bx, by, bz, bt, bg))]
    for i in range(len(fr)): C.append(dict({k: float(a[i]) for k, a in q.items()}, nod=tuple(N[i]), grip=H[i], bat=tuple(B[i])))
    # a charge pulse, and the click with it, each time the heads hit the bottom: once for a stroke, twice would be a rattle
    mid = gaussian_filter1d((up + low) / 2, 2); ends = []; w = int(0.12 / h)
    for q in range(1, m + 1): lo = int(np.searchsorted(turns, q)) - w; ends.append(float(t[lo + int((-mid[lo:lo + 2 * w]).argmax())]))
    info = dict(dur=dur, ends=ends, cues=[c for e, q in zip(ends, L) for c in (((e - sounds.HIT, 'heavy'), (e - sounds.SWELL['hum'], 'hum')) if q[3] > 0.6 else ((e - sounds.HIT, 'light'), (e - sounds.SWELL['hum_low'], 'hum_low')))], effort=np.interp(np.arange(n + 1) / FPS, t, effort), pre=PRE, frames=n, speed=(np.interp(0, t, vu), np.interp(0, t, vl)))
    r = lambda a: '%.2f..%.2f' % (a[i0:i1].min(), a[i0:i1].max())
    print(name, ' '.join('%s %s' % (k, r(a)) for k, a in dict(fore=th, wrist=rod - th, roll=roll, yaw=yaw, pull=pull, load=load, grip=grip[3], sink=sink, up=up, low=low, bz=bz, bt=bt).items()))
    return fr, C, info


ELBOW = tuple(unit(np.array([-0.55, -0.35, -1.0])))                     # where the elbows point when nothing else is said
SHOULDER = (2.0, 1.4)                                                   # the right collar bone while shaking: up, forward


class Motion:
    """the clips as frame controls for Rig.frame"""

    def __init__(self, rig):
        self.rig = rig
        # the wrists that hold the two at rest; the shakes swing around the generator's
        # shoulder and elbow stay, the forearm turns about a level axis across it; the generator square to the forearm
        rig.st.pose(extra=rig.torso); rig.st.pose(extra={**rig.torso, **rig.gen.solve(rig.torso, HOLD['prop'], HOLD['axis'], shoulder=SHOULDER)}); at = lambda b: (rig.st.node('Bip01 R ' + b).world[:3, 3] - duo.CAM) * duo.MIR
        self.s0, a, b = at('UpperArm'), np.linalg.norm(at('Forearm') - at('UpperArm')), np.linalg.norm(at('Hand') - at('Forearm')); z, e = np.radians(FORE)
        self.f0 = b * np.array([np.sin(z) * np.cos(e), np.cos(z) * np.cos(e), np.sin(e)]); q = np.array([WRIST[0], 0, WRIST[1]]) - self.f0 - self.s0
        self.e0 = q + [0, np.sqrt(a * a - q[0] ** 2 - q[2] ** 2) - q[1], 0]                 # the elbow from the shoulder, so far ahead as the upper arm reaches
        self.low = unit(np.cross(self.e0, [0, 0, 1.0])), -0.24 * 180 / np.pi / np.hypot(*self.e0[:2])          # how the upper arm turns for a sinking elbow: axis, degrees
        self.hinge = unit(np.cross(self.f0, [0, 0, 1.0])); self.a0 = unit(np.cross(self.hinge, self.f0)); self.w0 = self.s0 + self.e0 + self.f0
        print('shoulder to elbow', self.e0, 'elbow', self.s0 + self.e0, 'wrist', self.w0, 'rod', self.a0)
        self.b0, self.c0 = rig.wrist_of(rig.bat, BHOLD), unit(BHOLD['axis'])
        self.side, self.fore = unit(np.cross(np.array([0.32, 0.72, 0.0]), self.a0)), unit(np.array([0.32, 0.72, 0.3]))
        rig.frame(dict(gen=dict(wrist=self.w0, axis=self.a0), bat=dict(wrist=self.b0, axis=self.c0))); rig.st.pose(extra=rig.frame(dict(gen=dict(wrist=self.w0, axis=self.a0), bat=dict(wrist=self.b0, axis=self.c0))))
        R = rig.st.node(common.NODE_R).world[:3, :3]                     # turns written for a left hand are the other way round in the mirror
        self.nod = -np.array([R.T @ (self.side * duo.MIR), R.T @ (self.fore * duo.MIR)])[:, :2]; self.plain = None

    def swing(self, c):
        """a shake frame -> controls"""
        e = turn(self.low[0], self.low[1] * c['sink']) @ self.e0           # shoulder to elbow
        w = self.s0 + e + turn(np.array([0, 0, 1.0]), c['yaw']) @ turn(self.hinge, c['fore']) @ self.f0
        a = turn(self.fore, c['roll']) @ turn(self.hinge, c['rod']) @ self.a0
        bx, by, bz, bt, bg = c['bat']
        return dict(gen=dict(wrist=w, axis=a, grip=c['grip'], shoulder=SHOULDER, elbow=tuple(unit(e))), parts=parts(c['up'], c['low'], np.array(c['nod']) @ self.nod),
                    bat=dict(wrist=self.b0 + [bx, by, bz], axis=turn(self.side, bt) @ self.c0, bend=BHOLD['bend'], grip=bg, shoulder=(0.4 * bz, 0.0)))

    def shake(self, name):
        t, C, info = shake(name); n = PRE + info['frames'] + 1; q = [self.swing(c) for c in C]
        if self.plain is None: self.plain, self.raw, self.speed = q, C, info['speed']          # frames of the plain strokes before and after a seam
        return t[:n], q[:n], info

    def seam(self, i): return self.plain[PRE + i]

    def join(self, hand, frames, shift=0.0):
        """keys for path(): the hand exactly as it moves in the shakes, some frames before (-) or after (+) a seam"""
        return [(shift + i / FPS, (c := self.seam(i)[hand])['wrist'], unit(c['axis']), c.get('bend', 12.0), c['grip']) for i in frames]

    def ready(self, still, go):
        """the frames before the shakes: the arm rests ready on its elbow for `still` seconds, the generator leaning to the player so that its
        meter shows, the hand opens a little and takes a firm hold; then in `go` seconds a small dip, and the shakes begin from there"""
        n, m = int(round(still * FPS)), int(round(go * FPS)); out = []; bump = lambda t, a, w: np.exp(-((t - a) / w) ** 2); w = self.swing({**self.raw[PRE], 'fore': READY})['gen']['wrist']
        lean = unit(np.cross([0, 0, 1.0], -w * [1, 1, 0]))
        for i in range(n + m + 1):
            t = i / FPS; f = float(ease((i - n) / m)); c = self.raw[PRE + max(i - n - m, -PRE)]; th = READY + 0.5 * np.sin(2 * np.pi * t / 1.5)
            grip = 0.15 - 0.50 * bump(t, 0.36 * still, 0.075) + 0.75 * bump(t, 0.82 * still, 0.10)
            own = dict(fore=th, yaw=0.0, sink=0.0, rod=READY, roll=0.0, grip=grip, up=0.0, low=0.0, nod=(0.0, 0.0), bat=(0.0, 0.0, -0.22 * bump(t, 0.30 * still, 0.14), 0.8 * bump(t, 0.36 * still, 0.16), 0.10 + 0.40 * bump(t, 0.55 * still, 0.12)))
            q = self.swing({k: tuple((1 - f) * np.array(v) + f * np.array(c[k])) if isinstance(v, tuple) else (1 - f) * v + f * c[k] for k, v in own.items()})
            q['gen']['axis'] = turn(lean, LEAN * (1 - float(ease((i - n + 8) / (m + 5))))) @ q['gen']['axis']; out.append(q)
        return out

    def path(self, dur, gen, bat, first=0, last=0, ends=((0, 0), (0, 0)), lead=None):
        """a hand-made move: keys = [(time, wrist, axis, bend, grip)] for each hand, cubic through all of them. first, last: so many
        frames at the start / the end are the shakes' own ones, so that nothing stops or jumps at the seam; after `first` the stroke goes
        on and fades into the keys. lead: other frames to end with, as many as `last` and one, that run into the shakes themselves; with
        `first`, the frame to begin from, at rest. ends: how fast each hand's
        wrist goes there otherwise (up, units per second). The heads swing with it"""
        t, out = duo.moves(dur, gen, bat, ends=ends); n = len(t) - 1; ctl = []; seam = (lambda j: lead[max(j + last, 0) if last else 0]) if lead else self.seam
        near = ease(1 - (t - first / FPS) / 0.28) if first else ease((t - dur + last / FPS) / 0.28 + 1) if last else 0 * t; far = 0 if first else -n                  # 1 at the shakes' seam
        slow = ease(1 - (t - first / FPS) / 0.66) if first else ease(t / (dur - last / FPS)) if last else near              # the elbow takes its time
        for (W, A, B, G), hand in zip(out, ('gen', 'bat')):
            q = []
            for i in range(n + 1):
                j = i if first and i <= first else i - n if last and i >= n - last else None
                if j is not None: q.append(dict(seam(j)[hand])); continue
                c = seam(int(np.clip(i + far, -PRE, PERIOD)))[hand] if slow[i] > 0 else {}; f = slow[i]; mix = lambda a, b: tuple(np.array(a, float) * (1 - f) + f * np.array(b, float))
                w, a, b, k = (W[i], A[i], B[i], G[i]) if not first or f <= 0 else [(1 - f) * np.array(x) + f * np.array(y) for x, y in ((W[i], c['wrist']), (unit(A[i]), unit(c['axis'])), (B[i], c.get('bend', 12.0)), (G[i], c['grip']))]
                q.append(dict(wrist=w, axis=a, bend=b, grip=k, shoulder=mix((0, 0), c.get('shoulder', (0, 0))), elbow=mix(ELBOW, c.get('elbow', ELBOW))))
            ctl.append(q)
        W, A = np.array([c['wrist'] for c in ctl[0]]), np.array([unit(c['axis']) for c in ctl[0]])
        if lead: near = ease((t - dur) / 0.28 + 1) if last else 0 * t       # the heads swing by themselves until the stroke begins
        fine = np.arange(0, t[-1] + 1 / 480, 1 / 240); at = lambda q: np.interp(fine, t, q)
        w = np.array([gaussian_filter1d(CubicSpline(t, W[:, k])(fine), 4, mode='nearest') for k in range(3)])          # what counts is the push along the rod as it lies then
        acc = sum(np.gradient(np.gradient(w[k], fine), fine) * at(A[:, k]) for k in range(3)); r = self.raw[PRE]
        X = [np.interp(t, fine, head(fine, None, o, *((r[q], v) if first and not lead else (0.0, 0.0)), acc=acc)[0]) for o, q, v in ((1, 'up', self.speed[0]), (-1, 'low', self.speed[1]))]
        raw = [self.raw[PRE + i + far] if near[i] > 0 else None for i in range(n + 1)]
        own = lambda k, i: raw[i][k] if raw[i] else 0.0
        X = [np.array([a + near[i] * (own(k, i) - a) for i, a in enumerate(x)]) for x, k in zip(X, ('up', 'low'))]
        N = np.array([near[i] * np.array(own('nod', i)) * np.ones(2) for i in range(n + 1)])
        if not last: X = [a * ease((dur - t) / 0.30) for a in X]         # at rest at the clip's end
        U, D = inside(*X)
        return t, [dict(gen=ctl[0][i], bat=ctl[1][i], parts=parts(U[i], D[i], N[i] @ self.nod)) for i in range(n + 1)]


# ---- the clips --------------------------------------------------------------------------------------------------------------
LONG = {'Shake1': 'ABCA', 'Shake2': 'BCAB', 'Shake3': 'CABC'}             # about 17 s each: a charge from empty without a seam in play


def others(rig, M):
    """draw, inspect and stow: their ends at the shakes are the shakes' own frames"""
    out = {}; L = np.array; c = M.seam(0); W0, A0, B0, C0 = c['gen']['wrist'], unit(c['gen']['axis']), c['bat']['wrist'], unit(c['bat']['axis'])
    wa, wl = rig.wrist_of(rig.gen, AWAY), rig.wrist_of(rig.gen, LOOK); aa, al = unit(AWAY['axis']), unit(LOOK['axis'])
    ba, bl = rig.wrist_of(rig.bat, BAWAY), rig.wrist_of(rig.bat, BLOOK); ca, cl = unit(BAWAY['axis']), unit(BLOOK['axis'])
    # draw: the battery from below left, the generator after it from below right; a moment held ready; then the arm goes over into the strokes
    still, go = 0.45, 22 / FPS; lead = M.ready(still, go); J = len(lead) - 1; up_ = 28 / FPS; dur = up_ + J / FPS; j = lambda hand: [(up_ + i / FPS, c[hand]['wrist'], unit(c[hand]['axis']), c[hand].get('bend', 12.0), c[hand]['grip']) for i, c in enumerate(lead)]
    w, a = j('gen')[0][1:3]; b, d = j('bat')[0][1:3]
    out['Draw'] = M.path(dur, [(0.0, wa, aa, 4, 0.0), (0.24, wa + 0.62 * (w - wa) + [-0.8, 0.8, 0], unit(0.45 * aa + 0.55 * a), 8, 0.2)] + j('gen'),
                         [(0.0, ba, ca, 2, 0.1), (0.21, ba + 0.65 * (b - ba) + [-0.6, 0.5, 0.2], unit(0.4 * ca + 0.6 * d), 5.5, 0.2)] + j('bat'), last=J, ends=((45, 0), (40, 0)), lead=lead)
    # look at the meter: the hand goes on with its stroke and turns the generator's top to the player, a small settle; the battery sinks a little.
    # Then it is held for a good second to be read: never quite still, a breath, the dial tipped a little to the eyes and back
    up = 1.2; look = lambda T, at, axis, bend, rise: [(0.0, at - [0, 0, rise], axis, bend, 0.0), (T - 0.95, at + [0.04, 0.0, -0.16], axis, bend, 0.05), (T - 0.45, at + [-0.03, -0.05, 0.02], unit(axis + [0.0, -0.012, 0.02]), bend, 0.03), (T, at, axis, bend, 0.0)]
    out['Inspect'] = M.path(1.80, look(1.80, wl, al, 10.5, 0.9), look(1.80, bl, cl, 8, 0.6), first=3, ends=((0, up), (0, up * 0.6)))
    # the same from the ready pose, for a key that is only tapped: no stroke begins
    out['Look'] = M.path(1.65, look(1.65, wl, al, 10.5, 0.9), look(1.65, bl, cl, 8, 0.6), first=1, ends=((0, up), (0, up * 0.6)), lead=[{**lead[8], 'gen': {**lead[8]['gen'], 'grip': 0.15}}])
    out['ready'] = (up_ + 0.12, up_ + still)
    out['Stow'] = M.path(0.60, [(0.0, wl, al, 10.5, 0.0), (0.16, wl + [0.12, 0.15, 0.10], unit(al + [-0.05, 0.06, 0.05]), 11, 0.15),
                                (0.38, wl + 0.52 * (wa - wl) + [0.3, 1.0, 0], unit(0.48 * al + 0.52 * aa), 7.5, 0.1), (0.60, wa, aa, 4, 0.0)],
                         [(0.0, bl, cl, 8, 0.0), (0.14, bl + [0, 0, 0.08], cl, 8, 0.1), (0.36, bl + 0.52 * (ba - bl), unit(0.5 * cl + 0.5 * ca), 4.7, 0.1), (0.60, ba, ca, 2, 0.1)], ends=((up, -15), (up * 0.6, -12)))
    return out


TEXT = dict(Draw=[(0.0, 'start'), (0.0333, 'BlendIn:4'), (1.23, 'end')], Inspect=[(0.0, 'start'), (0.0333, 'BlendIn:7'), (1.80, 'end')], Look=[(0.0, 'start'), (0.0333, 'BlendIn:7'), (1.65, 'end')],
            Stow=[(0.0, 'start'), (0.0333, 'BlendIn:2'), (0.50, 'BlendOut:4'), (0.60, 'end')])


def main():
    st = common.stage()
    if not os.path.exists(GRIPS): json.dump(grips(st), open(GRIPS, 'w'), indent=1)
    g = json.load(open(GRIPS)); rig = duo.Rig(st, g['generator'], g['battery']); M = Motion(rig)
    wire = duo.Wire(st, PLUG, bodies); wire.cable.damp = 4.5              # a heavy, tired cable: the fast strokes must not whip it through the view
    duo.save('Kinetic', *duo.bake(rig, wire, LOOPS, LONG, M.shake, lambda first: others(rig, M), TEXT, flow=True))


if __name__ == '__main__': main()
