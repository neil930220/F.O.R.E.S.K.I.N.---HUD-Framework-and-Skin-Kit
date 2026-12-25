"""The Squeeze (the hand-press generator) in the right hand, the battery in the left one: draw, three loops of squeezes, inspect,
stow. Hands, cable and writing are duo.py's. The lever lies along the palm and the thumb's base and stays there, the fingers around the
far side pull the box towards it, so the box moves in the hand; the thumb comes over the hinge to the near side. The right hand's
numbers are written as if it were a left hand (x mirrored)."""
import json, os
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline
import common, duo, pose, rope, sounds
from duo import FPS, ease, spring, turn, unit
from fp import HERE, mat_quat, decompose
from scene import trs

PROP = 'meshes\\jerk\\squeeze.nif'
GRIPS = os.path.join(HERE, 'squeeze_grip.json')
OPEN = 10.4                                                             # degrees from the lever's rest to pressed home
HINGE = np.array([3.003, 0.0, 4.417])
PLUG = ('JERKBody', trs(np.array([0.085, 0.0, -5.89]), np.eye(3), 1.0))
SPRING = np.array([2.27, 0.0, 1.63])
# the drive (prop/generator.py): the lever's rack turns the pinion, a ratchet takes gear A along, A turns B, B the rotor
UPPER, MIDDLE, SHAFT = np.array([0.599, 0, -0.598]), np.array([-0.658, 0, -1.222]), np.array([0.0, 0, -2.55])
PINION, B_A, ROTOR_A = 5.275 / 0.286, 4.4, 4.4 * 4.7                    # pinion to lever, B to A, rotor to A
SLOWS, SHOWN = 11.6, dict(B=26.0, Rotor=35.0)                           # A by itself: share of its speed lost in a second; the most that is shown, degrees a frame: any faster only flickers


def lever(rest, s): return rest @ trs(np.zeros(3), pose.rot('y', OPEN * s), 1.0)


def seat(st, h, yaw, x, z, lean, deep):
    """how far from the hand's bones the box must be so that the lever just presses into the palm and the thumb's base (their skin as it stands)"""
    rows = np.concatenate([h.palm, h.rows['Thumb1']] + [h.rows[c[0]] for c in pose.FINGERS.values()]); use = np.zeros(len(h.sh.v), bool); use[rows] = True
    t = h.sh.tris[use[h.sh.tris].all(1)]; w = np.array([[a, b, 6 - a - b] for a in range(7) for b in range(7 - a)]) / 6; v = st.skinned(h.sh, h.part, np.arange(len(h.sh.v)))[0]
    M = np.linalg.inv(st.node('Bip01 R Hand').world); P = np.einsum('kj,njc->nkc', w, v[t]).reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    lever_ = next(p for p in h.solid.parts if p[0] is h.solid.lever)

    def gap(y):
        A = np.linalg.inv(pose.grip(yaw, (x, y, z), 0.0, lean, 'R') @ h.solid.lever.rest); return lever_[1](P @ A[:3, :3].T + A[:3, 3])
    y = 10.0
    for step in (0.4, 0.1, 0.02, 0.005):
        while gap(y - step).min() > -deep: y -= step
    d = gap(y); A = np.linalg.inv(pose.grip(yaw, (x, y, z), 0.0, lean, 'R')); q = (P @ A[:3, :3].T + A[:3, 3])[d < 0.12][:, 2]
    print('seat %.2f, the palm lies on the lever from z %.1f to %.1f' % (y, q.min(), q.max())); return y


def right_grip(st, yaw, x, z, lean, thumb, sink=0.07, press=0.12, steps=5):
    """the hand around lever and box, at `steps` points from open to pressed: the lever lies along the palm and the thumb's base, the fingers go
    around the far side and hold the box where they touch it, the thumb comes over the hinge to the near side"""
    st.pose(); node = st.node('##JERKLever'); rest = node.rest.copy(); att = st.node(common.NODE_R)
    h = pose.Hand(st, pose.PropSolids(st, lever='##JERKLever', prop=st.props[0], skip=('glass', 'needle', 'spring')), sink, 'R')
    lay = lambda t: h.thumb(thumb, t, mid=(0, 0, -15, 30, 15), firm=0.08, bent=50.0)
    for c in pose.FINGERS.values(): h.set(c, (66, 35, 20))
    t = np.array([-8.0, 32, -40, 43, 36]); h.set_thumb(t)
    for _ in range(3): y = seat(st, h, yaw, x, z, lean, press); att.local = pose.grip(yaw, (x, y, z), 0.0, lean, 'R'); st.skel.update(); t = lay(t)[0]
    A0 = pose.grip(yaw, (x, y, z), 0.0, lean, 'R'); S = np.linspace(0, 1, steps); F, T, to = [], [], {}
    def put(s): L = lever(rest, s); att.local = A0 @ rest @ np.linalg.inv(L); node.local = L; st.skel.update(); return att.local.copy()
    for s in S:
        put(s); f = {k: h.wrap(c, to.get(k)) for k, c in pose.FINGERS.items()}; F.append(f); T.append(lay(T[-1] if T else t)[0])
        if not to: to = {k: v[2][0] for k, v in f.items()}                # the tips stay where they are on the box: the fingers close with it
    T = np.array([np.polyval(np.polyfit(S, c, 2), S) for c in np.array(T).T]).T; out = []
    for s, f, t in zip(S, F, T):
        A = put(s); h.set_thumb(t); [h.set(pose.FINGERS[k], v[0]) for k, v in f.items()]
        out.append(dict(at=[round(float(q), 4) for q in A[:3, 3]], rot=[[round(float(q), 6) for q in r] for r in A[:3, :3]],
                        fingers={k: [round(float(q), 2) for q in v[0]] for k, v in f.items()}, thumb=[round(float(q), 2) for q in t]))
        print('press %.2f: palm %.2f, thumb %s gaps %s; %s' % (s, float(h.solid(st.skinned(h.sh, h.part, h.palm)[0]).min()), np.round(t).tolist(), [round(h.gap(b), 2) for b in pose.THUMB],
              '; '.join('%s %s tip %s gap %.2f' % (k, np.round(v[0]).tolist(), v[2].round(1).tolist(), v[1][2]) for k, v in f.items())))
    return dict(yaw=yaw, at=[x, y, z], tilt=0.0, lean=lean, press=out)


def parts(rest, s):
    """lever and springs for a press of s"""
    L = lever(rest, s); d = -(HINGE[2] - SPRING[2]) * np.sin(np.radians(OPEN * s)); I = np.array([1.0, 0, 0, 0]); out = {'##JERKLever': (L[:3, 3], mat_quat(L[:3, :3]), None)}
    for j, f in ((1, 1 / 6), (2, 0.5), (3, 5 / 6)): out['##JERKSpring%d' % j] = (SPRING + [d * f, 0, 0], I, None)
    out['##JERKPinion'] = (UPPER, about_y(-OPEN * s * PINION), None)
    return out


def about_y(deg): return np.array([np.cos(np.radians(deg) / 2), 0.0, np.sin(np.radians(deg) / 2), 0.0])


def coast(y, w=0.0):
    """what the wheels do for a row of presses (one value a frame): {name: degrees, all counted forwards} and gear A's last speed. Gear A follows the
    pinion while that is faster and runs on by itself otherwise; B and the rotor turn with it, but never look faster than SHOWN"""
    k = 8; dt = 1 / FPS / k; q = np.interp(np.linspace(0, len(y) - 1, (len(y) - 1) * k + 1), np.arange(len(y)), y); at = dict(A=0.0, B=0.0, Rotor=0.0); out = [dict(at)]
    for i, u in enumerate(np.maximum(np.diff(q), 0) / dt * OPEN * PINION):
        w = max(u, w * (1 - SLOWS * dt)); at['A'] += w * dt
        for n, r in (('B', B_A), ('Rotor', ROTOR_A)): c = SHOWN[n] * FPS; at[n] += c * (1 - np.exp(-w * r / c)) * dt
        if i % k == k - 1: out.append(dict(at))
    return {n: np.array([o[n] for o in out]) for n in at}, w


SAME = dict(A=72.0, B=72.0, Rotor=120.0)                                # after so many degrees a wheel looks the same again
WAY = dict(A=-1, B=1, Rotor=-1)


def wheels(cl):
    """the wheels into the finished clips. A shake starts where the draw leaves them and ends there again (the few degrees that takes are spread over the
    whole clip); in the look at the meter they run down to where they stood at first"""
    press = lambda k: np.array([-2 * np.degrees(np.arctan2(p['##JERKPinion'][1][2], p['##JERKPinion'][1][0])) for p in cl[k][1]]) / (OPEN * PINION)
    draw, w1 = coast(press('Draw')); at = {n: a[-1] for n, a in draw.items()}; turned = {'Draw': draw}; w0 = w1
    for _ in range(3): w0 = coast(press('Shake1'), w0)[1]               # the speed that is left from one shake to the next
    for k in cl:
        if k == 'Draw': continue
        a, _ = coast(press(k), w0 if k.startswith('Shake') or k == 'Inspect' else 0.0); f = np.linspace(0, 1, len(cl[k][1]))
        if k.startswith('Shake'): a = {n: at[n] + q + f * (round(q[-1] / SAME[n]) * SAME[n] - q[-1]) for n, q in a.items()}
        elif k == 'Inspect': print('the rotor stands after %.2f s' % (np.argmax(a['Rotor'] > a['Rotor'][-1] - 1) / FPS)); a = {n: q + at[n] + (-q[-1] - at[n]) % SAME[n] for n, q in a.items()}
        turned[k] = a
    for k, a in turned.items():
        cl[k][1][:] = [dict(p, **{'##JERK' + ('Gear' + n if n in 'AB' else n): (c, about_y(WAY[n] * a[n][i]), None) for n, c in (('A', UPPER), ('B', MIDDLE), ('Rotor', SHAFT))}) for i, p in enumerate(cl[k][1])]
    v = {n: np.diff(q) for n, q in turned['Shake1'].items()}; print('a frame in Shake1: ' + '; '.join('%s %.1f..%.1f' % (n, q.min(), q.max()) for n, q in v.items()))


def grips(st):
    g = right_grip(st, 140.0, 5.8, -2.4, 2.0, (2.0, -1.8, 4.4))
    b = duo.fit_grip(st, 'L', st.battery, common.NODE, 90.0, 6.7, -1.9, 0.0, (0.5, -1.1, 0.8))
    return dict(generator=dict(g, firm=0.25), battery=b)                    # the back is an open frame: the tips must not come through it


def bodies(S, n):
    """what the cable must stay out of"""
    q = lambda k: np.array([s[k] for s in S])
    return [rope.Block(q('gen'), (0.3, -0.3, -0.3), (2.7, 1.6, 5.4), skip=range(n - 3, n + 1)), rope.Block(q('bat'), (0, 0, 0.5), (1.6, 1.15, 4.7), skip=(0, 1, 2)),
            rope.Capsule(q('le'), q('lh'), 2.3), rope.Capsule(q('lh'), q('lk'), 2.2, skip=(0, 1, 2)), rope.Capsule(q('re'), q('rh'), 1.9), rope.Capsule(q('rh'), q('rk'), 2.0)]


# ---- motion ---------------------------------------------------------------------------------------------------------------
HOLD = dict(prop=np.array([-7.6, 18.5, -5.4]), axis=np.array([0.05, -0.16, 1.0]), bend=-2.0)
LOOK = dict(prop=np.array([-6.6, 15.6, -4.4]), axis=np.array([0.05, -0.20, 1.0]), bend=-2.0)
AWAY = dict(prop=np.array([-15.0, 12.0, -25.0]), axis=np.array([-0.35, 0.10, 1.0]), bend=6.0)
BHOLD = dict(prop=np.array([-9.8, 20.0, -8.4]), axis=np.array([-0.06, -0.10, 1.0]), bend=8.0)
BLOOK = dict(prop=np.array([-11.6, 18.6, -9.4]), axis=np.array([0.16, -0.02, 1.0]), bend=8.0)
BAWAY = dict(prop=np.array([-11.0, 12.5, -24.0]), axis=np.array([-0.30, 0.20, 1.0]), bend=2.0)
FOLLOW = 0.55                                                            # the share of the lever's turn that the hand makes, the box the rest

# one squeeze: (seconds, how far, share of the time closing, pause with the hand open)
FIRST, LAST = (0.42, 0.97, 0.42, 0.0), (0.42, 0.95, 0.42, 0.0)
LOOPS = {
    'ShakeA': [FIRST, (0.38, 1.00, 0.40, 0), (0.36, 0.94, 0.42, 0), (0.40, 1.00, 0.44, 0), (0.44, 1.00, 0.46, 0), LAST],
    'ShakeB': [FIRST, (0.35, 0.92, 0.42, 0), (0.33, 0.88, 0.42, 0), (0.46, 1.00, 0.50, 0.16), (0.38, 1.00, 0.40, 0), LAST],
    'ShakeC': [FIRST, (0.40, 1.00, 0.42, 0), (0.34, 0.86, 0.40, 0), (0.32, 0.84, 0.42, 0), (0.37, 0.96, 0.42, 0), (0.48, 1.00, 0.48, 0), LAST]}
LONG = {'Shake1': 'ABCABAC', 'Shake2': 'BACBCAB', 'Shake3': 'CABACBA'}


def squeezes(name):
    """one loop: (times, frame controls, info), with a run-up and a run-out of the same squeezes for all three"""
    pre, post = [FIRST, (0.40, 1.0, 0.42, 0), LAST], [FIRST, (0.40, 1.0, 0.42, 0)]; T = lambda s: sum(x[0] + x[3] for x in s)
    n = int(round(T(LOOPS[name]) * FPS)); dur = n / FPS; scale = dur / T(LOOPS[name]); h = 1 / 240
    kt, kv, shut, rests, t0 = [-T(pre)], [0.0], [], [], -T(pre)
    rng = np.random.default_rng({'ShakeA': 5, 'ShakeB': 12, 'ShakeC': 29}[name]); own = range(len(pre) + 1, len(pre) + len(LOOPS[name]) - 1); much = []
    for i, (D, deep, share, rest) in enumerate(pre + LOOPS[name] + post):
        open_, home = (rng.uniform(0.0, 0.10), rng.uniform(0.02, 0.06)) if i in own else (0.0, 0.035)          # not always quite open again, not always held as long
        much.append(rng.uniform(0.75, 1.25) if i in own else 1.0)
        kt += [t0 + D * share, t0 + D * share + home, t0 + D]; kv += [deep, deep, open_]; shut.append(t0 + D * share); t0 += D
        if rest: kt.append(t0 + rest); kv.append(open_); rests.append((t0, rest)); t0 += rest
    sc = lambda a: np.where(np.asarray(a, float) > 0, np.asarray(a, float) * scale, a)
    kt, shut = sc(kt), sc(shut); rests = [(a * scale if a > 0 else a, b * scale) for a, b in rests]
    t = np.arange(np.floor(kt[0] * 240), np.floor(kt[-1] * 240) + 1) * h; y = np.zeros_like(t)
    for i in range(len(kt) - 1):
        m = (t >= kt[i]) & (t <= kt[i + 1]); f = (t[m] - kt[i]) / (kt[i + 1] - kt[i])
        # closing: slowly at first, then firmly home against the spring; opening: the spring throws the hand open, the last bit takes its time
        g = f ** 1.5 if kv[i + 1] > kv[i] else f ** 0.6
        y[m] = kv[i] + (kv[i + 1] - kv[i]) * (1 - np.cos(np.pi * g)) / 2
    y = np.clip(gaussian_filter1d(y, 0.009 / h, mode='nearest'), 0, 1); v = np.gradient(y, h)
    env = np.clip(np.minimum(t, dur - t) / 0.35, 0, 1); env = env * env * (3 - 2 * env)

    def drift(amp, step=0.36):
        k = np.arange(t[0] - 1, t[-1] + 1, step); return amp * CubicSpline(k, rng.uniform(-1, 1, len(k)))(t) * env
    each = gaussian_filter1d(np.interp(t, shut, much), 0.06 / h); each = 1 + (each - 1) * env; press = lambda late=0.0: np.interp(t - late, t, y ** 2)
    force = gaussian_filter1d(press() * each, 0.02 / h)                   # no two squeezes pull at the arm alike
    # the hand gives way to its own pull: down and in with each squeeze, a small hop when it opens; the forearm turns in a little
    dip = spring(t, -0.55 * force - 0.012 * v, 2 * np.pi * 4.2, 0.42) + drift(0.22); inn = spring(t, 0.38 * force, 2 * np.pi * 4.6, 0.45) + drift(0.25)
    fwd = spring(t, 0.30 * force, 2 * np.pi * 3.4, 0.5) + drift(0.25); roll = spring(t, 2.6 * force, 2 * np.pi * 4.0, 0.45) + drift(1.3); nod = spring(t, -2.4 * force, 2 * np.pi * 3.8, 0.42) + drift(1.0)
    # the fingers do not pull all at once: the middle one first, the little one last; the thumb presses with them
    grip = []
    for late, a in ((0.020, 0.45), (0.0, 0.62), (0.018, 0.58), (0.042, 0.50), (0.010, 0.45)):
        q = a * press(late) * each
        for r0, b in rests: q = q - 0.9 * np.exp(-((t - late - r0 - b * 0.5) / 0.06) ** 2)          # lets go a little and takes a new hold
        grip.append(gaussian_filter1d(q, 0.018 / h))
    # the other arm braces: late, small
    bz = spring(t, 0.22 * force, 2 * np.pi * 2.8, 0.45) + drift(0.24); bx = spring(t, -0.16 * force, 2 * np.pi * 2.6, 0.5) + drift(0.28); by = drift(0.22)
    bt = spring(t, 1.1 * force, 2 * np.pi * 3.0, 0.4) + drift(1.1); bg = gaussian_filter1d(0.10 + 0.40 * force, 0.03 / h)
    npre = int(np.floor(T(pre) * FPS)); fr = np.arange(-npre, n + 1) / FPS; z = lambda a: np.interp(fr, t, a) - np.interp(0, t, a); g = lambda a: np.interp(fr, t, a)
    q = dict(y=g(y), dip=z(dip), inn=z(inn), fwd=z(fwd), roll=z(roll), nod=z(nod), bx=z(bx), by=z(by), bz=z(bz), bt=z(bt), bg=g(bg))
    G = np.column_stack([g(a) for a in grip]); C = [dict({k: float(a[i]) for k, a in q.items()}, grip=G[i]) for i in range(len(fr))]
    ends = [float(e) for e in shut if 0.01 < e <= dur + 1e-6]; cues = [c for e in ends for c in ((e - sounds.LEAD, 'press'), (e - sounds.SWELL['s_hum'], 's_hum'))]
    for e in ends: i = np.searchsorted(t, e); cues.append((float(t[i + np.argmax(y[i:] < 0.2)]), 'release'))        # the lever is back at its stop
    return fr, C, dict(dur=dur, ends=ends, cues=cues, pre=npre)


class Motion:
    def __init__(self, rig, rest):
        self.rig, self.rest = rig, rest; self.b0, self.c0 = rig.wrist_of(rig.bat, BHOLD), unit(BHOLD['axis']); self.a0 = unit(HOLD['axis'])

    def held(self, axis, s):
        """the hand's long axis for a box axis wanted at an open lever: it turns FOLLOW of the press against the box"""
        return turn(np.array([0, 1.0, 0]), -FOLLOW * OPEN * s) @ unit(axis)

    def frame(self, c):
        a = turn(np.array([1.0, 0, 0]), c['nod']) @ turn(np.array([0, 1.0, 0]), 0.35 * c['roll']) @ self.held(self.a0, c['y'])
        return dict(gen=dict(prop=HOLD['prop'] + [c['inn'], c['fwd'], c['dip']], axis=a, bend=HOLD['bend'] + 1.6 * c['y'], grip=c['grip'], press=c['y'], shoulder=(0.5 * c['dip'], 0.3 * c['fwd']), elbow=(-0.55 - 0.010 * c['roll'], -0.35, -1.0)),
                    parts=parts(self.rest, c['y']),
                    bat=dict(wrist=self.b0 + [c['bx'], c['by'], c['bz']], axis=turn(np.array([0, 1.0, 0]), c['bt']) @ self.c0, bend=BHOLD['bend'], grip=c['bg'], shoulder=(0.4 * c['bz'], 0.0)))

    def loop(self, name):
        t, C, info = squeezes(name); return t, [self.frame(c) for c in C], info

    def path(self, dur, gen, bat, press=(), ends=None):
        """press: [(time, how far)] of a squeeze inside the move"""
        t, out = duo.moves(dur, gen, bat, ends=ends); y = np.interp(t, *zip(*press)) if press else np.zeros(len(t))
        if press: y = gaussian_filter1d(y, 2.0 if ends else 1.5, mode='nearest')
        c = lambda q, i: dict(wrist=q[0][i], axis=q[1][i], bend=q[2][i], grip=q[3][i])
        return t, [dict(gen=dict(c(out[0], i), press=y[i]), bat=c(out[1], i), parts=parts(self.rest, y[i])) for i in range(len(t))]


def others(rig, M, first):
    """draw, inspect and stow around the first frame of the squeezes"""
    out = {}; L = np.array; g, b = first['gen'], first['bat']
    W0, A0, N0, G0 = rig.wrist_of(rig.gen, g), unit(g['axis']), g['bend'], g['grip']; B0, C0, H0 = b['wrist'], unit(b['axis']), b['grip']
    wa, wl = rig.wrist_of(rig.gen, AWAY), rig.wrist_of(rig.gen, LOOK); aa, al, na, nl = unit(AWAY['axis']), unit(LOOK['axis']), AWAY['bend'], LOOK['bend']
    ba, bl = rig.wrist_of(rig.bat, BAWAY), rig.wrist_of(rig.bat, BLOOK); ca, cl = unit(BAWAY['axis']), unit(BLOOK['axis'])
    top = W0 + L([0.4, 0.3, 1.1])
    # draw: up to a ready pose a little nearer to the eyes, a moment there (the hand opens and takes a firm hold), a small first press on the way into the squeezes
    up, still, go = 0.46, 0.45, 0.36; dur = up + still + go; WR, BR = W0 + 0.35 * (wl - W0) + L([0, 0, 0.45]), B0 + L([0.05, 0.1, 0.2]); AR = unit(A0 + [0.0, -0.10, 0]); a, b, e = up + 0.36 * still, up + 0.82 * still, up + still
    q = lambda t, z=0.0: (t, WR + [0, 0, z], AR, N0 + 1)
    out['Draw'] = M.path(dur, [(0.0, wa, aa, na, 0.0), (0.22, wa + 0.62 * (WR - wa) + [-0.8, 0.8, 0], unit(0.45 * aa + 0.55 * AR), 0.4 * na + 0.6 * N0, 0.2), (*q(up), 0.15), (*q(a, -0.10), -0.35), (*q(b, 0.0), 0.55), (*q(e, 0.05), 0.4), (dur - 0.08, W0 + [0, 0, 0.03], A0, N0, 0.15), (dur, W0, A0, N0, G0)],
                         [(0.0, ba, ca, 2, 0.1), (0.20, ba + 0.65 * (B0 - ba) + [-0.6, 0.5, 0.2], unit(0.4 * ca + 0.6 * C0), 5.5, 0.2), (up, BR, C0, 8, 0.15), (a, BR + [0, 0, -0.25], C0, 8, 0.2), (b, BR + [0, 0, -0.05], C0, 8, 0.5), (e, BR + [0, 0, -0.08], C0, 8, 0.3), (dur, B0, C0, 8, H0)],
                         [(0.0, 0.0), (e, 0.0), (e + 0.12, 0.35), (e + 0.17, 0.35), (dur - 0.03, 0.0), (dur, 0.0)], ends=((45, 0), (40, 0)))
    # held for a good second to be read: a breath, never quite still
    out['Look'] = M.path(1.65, [(*q(0.0), 0.0), (0.42, wl + [0.05, -0.08, 0.02], al, nl, 0.1), (0.72, wl + [0.02, 0, -0.03], al, nl, 0.0), (1.20, wl + [0.05, -0.04, 0.10], unit(al + [0.006, -0.012, 0]), nl, 0.0), (1.65, wl, al, nl, 0.0)], [(0.0, BR + [0, 0, -0.15], C0, 8, 0.2), (0.45, bl + [0, 0, -0.08], cl, 8, 0.0), (1.10, bl + [0, 0, 0.07], cl, 8, 0.0), (1.65, bl, cl, 8, 0.0)])
    out['ready'] = (up + 0.12, e)
    out['Inspect'] = M.path(1.80, [(0.0, W0, A0, N0, G0), (0.12, W0 + 0.22 * (wl - W0) + [-0.2, 0, 0.35], unit(0.8 * A0 + 0.2 * al), N0, 0.1), (0.36, wl + [0.3, -0.35, 0.35], unit(al + [0.03, -0.05, 0]), nl - 1, 0.15),
                                   (0.52, wl + [-0.06, 0.08, -0.10], unit(al + [-0.01, 0.015, 0]), nl + 0.5, 0.0), (0.70, wl + [0.02, 0, 0.03], al, nl, 0.0), (1.00, wl + [0.0, 0, -0.03], al, nl, 0.0), (1.38, wl + [0.05, -0.04, 0.10], unit(al + [0.006, -0.012, 0]), nl, 0.0), (1.80, wl, al, nl, 0.0)],
                            [(0.0, B0, C0, 8, H0), (0.16, B0 + [0, 0, 0.25], C0, 8, 0.1), (0.50, bl + [0, 0, -0.25], cl, 8, 0.0), (0.75, bl + [0, 0, 0.05], cl, 8, 0.0), (1.25, bl + [0, 0, -0.06], cl, 8, 0.0), (1.80, bl, cl, 8, 0.0)])
    out['Stow'] = M.path(0.50, [(0.0, wl, al, nl, 0.0), (0.12, wl + [0.15, 0.1, 0.45], unit(al + [-0.05, 0.05, 0]), nl, 0.2), (0.33, wl + 0.5 * (wa - wl) + [0.3, 1.4, 0], unit(0.45 * al + 0.55 * aa), 0.5 * (na + nl), 0.1), (0.50, wa, aa, na, 0.0)],
                         [(0.0, bl, cl, 8, 0.0), (0.10, bl + [0, 0, 0.3], cl, 8, 0.1), (0.30, bl + 0.55 * (ba - bl), unit(0.5 * cl + 0.5 * ca), 5, 0.1), (0.45, ba, ca, 2, 0.1), (0.50, ba, ca, 2, 0.1)])
    return out


TEXT = dict(Draw=[(0.0, 'start'), (0.0333, 'BlendIn:4'), (1.23, 'end')], Look=[(0.0, 'start'), (0.0333, 'BlendIn:7'), (1.65, 'end')], Inspect=[(0.0, 'start'), (0.0333, 'BlendIn:7'), (1.80, 'end')],
            Stow=[(0.0, 'start'), (0.0333, 'BlendIn:2'), (0.40, 'BlendOut:4'), (0.50, 'end')])


def main():
    st = common.stage(prop=PROP); rest = st.node('##JERKLever').rest.copy()
    if not os.path.exists(GRIPS): json.dump(grips(st), open(GRIPS, 'w'), indent=1)
    g = json.load(open(GRIPS)); rig = duo.Rig(st, g['generator'], g['battery']); M = Motion(rig, rest)
    cl, loops, rep = duo.bake(rig, duo.Wire(st, PLUG, bodies), LOOPS, LONG, M.loop, lambda first: others(rig, M, first), TEXT)
    wheels(cl); a, b = cl['Draw'][1][-1], loops['ShakeA'][0][0]
    print('draw to squeeze: moved %.3f' % max(np.linalg.norm(a[k][0] - b[k][0]) for k in b))
    duo.save('Squeeze', cl, loops, rep)


if __name__ == '__main__': main()
