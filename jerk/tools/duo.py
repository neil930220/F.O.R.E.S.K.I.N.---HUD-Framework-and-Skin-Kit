"""Both hands at work: the generator in the right hand, the battery in the left one, the cable between them. Everything is
made here from numbers - no keys of other animations.

Camera space: x right, y forward, z up, game units (1 = 1.43 cm). A hand is driven by its wrist: where it is, which way the
prop's long axis points, how far the wrist bends; the arm follows by IK. The right hand is written as if it were a left one
(x mirrored) and turned over at the end."""
import json, os
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import CubicSpline, make_interp_spline
import common, pose, rope, sounds
from pose import CAM, rot, unit
from fp import HERE, mat_quat, decompose

FPS = 60
MIR = np.array([-1.0, 1.0, 1.0])
PRIO = 90
ARM = ('clavicle', 'upperarm', 'forearm', 'hand', 'foretwist', 'uparmtwistbone')
LOW_PRIO = {'Bip01 NonAccum': 25, 'Bip01 Translate': 25, 'Bip01 Rotate': 25}


def turn(a, deg):
    """rotation about the unit vector a"""
    t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def ease(f):
    f = np.clip(f, 0, 1); return f * f * f * (f * (6 * f - 15) + 10)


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


def fit_grip(st, side, prop, node, yaw, x, z, tilt, thumb, sink=0.07, press=0.12, lever='-', **how):
    """seat a prop in the palm, close the fingers and lay the thumb over them: the numbers of a grip. how: for pose.Hand.thumb"""
    st.pose(); h = pose.Hand(st, pose.PropSolids(st, lever=lever, prop=prop), sink, side); att = st.node(node)
    lo, hi = 0.0, 7.0
    for _ in range(14):
        y = (lo + hi) / 2; att.local = pose.grip(yaw, (x, y, z), tilt, side=side); st.skel.update()
        if float(h.solid(st.skinned(h.sh, h.part, h.palm)[0]).min()) < -press: lo = y
        else: hi = y
    att.local = pose.grip(yaw, (x, hi, z), tilt, side=side); st.skel.update()
    f = h.fingers(); t, miss, gaps = h.thumb(thumb, **how)
    return dict(yaw=yaw, at=[x, hi, z], tilt=tilt, fingers={k: [round(float(q), 2) for q in v[0]] for k, v in f.items()},
                thumb=[round(float(q), 2) for q in t], miss=round(miss, 2),
                gaps={**{k: [round(float(q), 2) for q in v[1]] for k, v in f.items()}, 'thumb': [round(float(q), 2) for q in gaps]})


class Limb:
    """one arm with its prop"""

    def __init__(self, st, side, grip):
        self.st, self.side, self.g = st, side, grip
        self.hand = pose.Hand(st, None, side=side)
        if 'press' in grip: self.to(0.0)
        else: self.attach = pose.grip(grip['yaw'], grip['at'], grip['tilt'], side=side)
        self.flip = MIR if side == 'R' else np.ones(3)
        self.report = {}; self.press = None

    def to(self, press):
        """a prop with a lever: how far it is pressed (0 - 1) -> where the prop sits and how the fingers lie (squeeze.py's table)"""
        q = self.g['press']; n = len(q) - 1; f = float(np.clip(press, 0, 1)) * n; i = min(int(f), n - 1); f -= i; a, b = q[i], q[i + 1]
        mix = lambda k: np.array(a[k], float) + f * (np.array(b[k], float) - np.array(a[k], float))
        u, _, w = np.linalg.svd(mix('rot')); self.attach = np.eye(4); self.attach[:3, :3] = u @ w; self.attach[:3, 3] = mix('at')
        self.now = dict(fingers={k: np.array(a['fingers'][k]) + f * (np.array(b['fingers'][k]) - np.array(a['fingers'][k])) for k in a['fingers']}, thumb=mix('thumb'))

    def fingers(self, s):
        """s: 0 = resting grip, 1 = hard squeeze, below 0 = loosened; one number, or five: index, middle, ring, little finger, thumb"""
        S = np.broadcast_to(np.asarray(s, float), 5); S = np.where(S > 0, S * self.g.get('firm', 1.0), S)      # firm: how much of a squeeze shows as bend; less where only thin metal is under the finger tips
        g = self.now if 'press' in self.g else self.g
        for f, c in pose.FINGERS.items():
            a = np.array(g['fingers'][f]); s = S[('index', 'middle', 'ring', 'pinky').index(f)]
            k = {'index': 0.8, 'middle': 1.0, 'ring': 1.0, 'pinky': 1.1}[f]
            self.hand.set(c, a + s * k * np.array([1.6, 2.4, 1.6]) if s > 0 else a + s * k * np.array([6.0, 6.0, 5.0]))
        t = np.array(g['thumb'], float); s = S[4]
        self.hand.set_thumb(t + (s * np.array([0, 0, 1.0, 2.0, 2.0]) if s > 0 else s * np.array([0, 0, 0, 9.0, 6.0])))
        return self.hand.pose()

    def solve(self, torso, wrist, axis, bend=12.0, elbow=(-0.55, -0.35, -1.0), shoulder=(0.0, 0.0), at_prop=False):
        """wrist (or, at_prop, the prop's middle) in camera space, axis = the way the prop's top points; for the right hand
        all of it mirrored. The stage must carry the torso"""
        m = 1.0 if self.side == 'L' else -1.0
        a = unit(np.asarray(axis, float) * self.flip); W = CAM + np.asarray(wrist, float) * self.flip; H = np.eye(3); e = np.asarray(elbow, float) * self.flip
        want = W.copy(); z = -m * a
        for _ in range(8 if at_prop else 1):
            _, r = pose.arm(self.st, self.side, W, H, e, shoulder)
            f = unit(W - (CAM + r['elbow_at'])); x = turn(a, m * bend) @ unit(f - a * (f @ a))
            H = np.column_stack([x, np.cross(z, x), z])
            if at_prop: W = want - H @ self.attach[:3, 3]
        p, r = pose.arm(self.st, self.side, W, H, e, shoulder)
        self.report = r; self.W = (W - CAM) * self.flip
        return p


class Rig:
    """turns one frame of controls into a pose dictionary: c['gen'] and c['bat'] = dict(wrist | prop, axis, bend, elbow, shoulder,
    grip), c['parts'] = the generator's moving parts"""

    def __init__(self, st, gen, bat):
        self.st = st
        st.pose(); self.torso = pose.torso(st); st.pose(extra=self.torso)
        self.gen, self.bat = Limb(st, 'R', gen), Limb(st, 'L', bat)

    def wrist_of(self, limb, d):
        if 'press' in limb.g: limb.to(d.get('press', 0.0))
        self.st.pose(extra=self.torso); limb.solve(self.torso, d['prop'], d['axis'], bend=d.get('bend', 12.0), at_prop=True); return limb.W.copy()

    def frame(self, c):
        self.st.pose(extra=self.torso)
        out = dict(self.torso)
        for limb, k, node in ((self.gen, 'gen', common.NODE_R), (self.bat, 'bat', common.NODE)):
            q = c[k]
            if 'press' in limb.g: limb.to(q.get('press', 0.0))
            a = dict(bend=q.get('bend', 12.0), elbow=q.get('elbow', (-0.55, -0.35, -1.0)), shoulder=q.get('shoulder', (0, 0)))
            out.update(limb.solve(self.torso, q['wrist'] if 'wrist' in q else q['prop'], q['axis'], at_prop='wrist' not in q, **a))
            out[node] = (limb.attach[:3, 3], mat_quat(limb.attach[:3, :3]), None)
        for limb, k in ((self.gen, 'gen'), (self.bat, 'bat')): out.update(limb.fingers(c[k].get('grip', 0.0)))
        out.update(c.get('parts', {}))
        return out


def moves(dur, *hands, ends=None):
    """hand-made moves: keys = [(time, wrist, axis, bend, grip)] for each hand, cubic through all of them, still at both ends;
    quintic if `ends` has a speed of the wrist there (up, units per second; first and last for each hand) -> times, [(wrists, axes, bends, grips)]"""
    n = int(round(dur * FPS)); t = np.arange(n + 1) / FPS; out = []
    for m, keys in enumerate(hands):
        kt = [k[0] for k in keys]; q = np.clip(t, kt[0], kt[-1]); val = lambda i: np.array([np.broadcast_to(k[i], 5) if i == 4 else np.atleast_1d(k[i]) for k in keys], float)
        if ends is None: cub = lambda i: CubicSpline(kt, val(i), bc_type='clamped')(q)
        else:                                                            # quintic: the acceleration has no steps either, and is nothing at the ends
            cub = lambda i: (lambda v: make_interp_spline(kt, v, k=5, bc_type=tuple([(1, np.array([0, 0, u], float) if i == 1 else 0 * v[0]), (2, 0 * v[0])] for u in ends[m]))(q))(val(i))
        out.append((cub(1), cub(2), cub(3)[:, 0], cub(4)))
    return t, out


class Wire:
    """the cable for a row of frames"""
    TAIL = 1.4

    def __init__(self, st, plug, bodies):
        """plug: (node of the generator, 4x4 there of ##JERKPlug); bodies: fn(list of world snapshots) -> rope bodies"""
        self.st, self.plug, self.bodies = st, plug, bodies
        ks = sorted((n for n in st.battery.all_nodes() if n.name.lower().startswith('##jerkcable')), key=lambda n: n.name.lower())
        self.names = [('##JERKCable%02d' % (i + 1)) for i in range(len(ks))]
        seg = (ks[1].rest[:3, 3] - ks[0].rest[:3, 3])[2]    # laid out straight in the file
        self.cable = rope.Cable(len(ks), seg, 0.22)
        self.socket = (0.7, 0.0, 6.6)

    def world(self, P):
        """what the simulation needs from one posed frame"""
        self.st.pose(extra=P); n = self.st.node
        return dict(bat=self.st.battery.root.world.copy(), gen=n(common.NODE_R).world.copy(), plug=n(self.plug[0]).world @ self.plug[1],
                    low=n(self.plug[0]).world.copy(), **{k: n('Bip01 ' + b).world[:3, 3].copy() for k, b in
                    (('le', 'L Forearm'), ('lh', 'L Hand'), ('lk', 'L Finger2'), ('re', 'R Forearm'), ('rh', 'R Hand'), ('rk', 'R Finger2'))})

    def ends(self, S): return self.cable.ends(np.array([s['bat'] for s in S]), np.array([s['plug'] for s in S]), self.socket, self.TAIL)

    def run(self, S, x=None, settle=0.0): return self.cable.run(self.ends(S), self.bodies(S, self.cable.n), FPS, x, settle)

    def tidy(self, x, S):
        """after a blend: lengths and clamps again"""
        e = self.ends(S)
        return np.array([self.cable.fit(a.copy(), c, (), 30) for a, c in zip(x, e)])

    def put(self, P, x, s):
        """the cable's pieces and the plug into a pose dictionary, in the battery's space"""
        for n, (p, R) in zip(self.names, self.cable.pieces(x, s['bat'])): P[n] = (p, mat_quat(R), None)
        M = rope.inv(s['bat']) @ s['plug']; P['##JERKPlug'] = (M[:3, 3], mat_quat(M[:3, :3]), None)


def write(P, t, text, path, name='SpecialIdle', thin=('##JERKCable',)):
    """frames of poses -> a KF; thin: the nodes keyed at half the rate; the arms' bones keep every key that is worth anything"""
    import kfw
    w = kfw.Writer(name, float(t[-1])); w.text = [(round(float(a), 4) if b != 'end' else float(t[-1]), b) for a, b in text]
    half = np.unique(np.append(np.arange(0, len(t), 2), len(t) - 1))
    for node in P[0]:
        T, Q = np.array([p[node][0] for p in P]), np.array([p[node][1] for p in P]); tt = t
        if node.startswith(thin): T, Q, tt = T[half], Q[half], t[half]
        still_t, still_q = np.ptp(T, 0).max() < 1e-5, np.abs(np.abs(np.einsum('ij,j->i', Q, Q[0])) - 1).max() < 1e-10
        w.add(node + '_JERK' if node.startswith('##') else node, LOW_PRIO.get(node, PRIO), tt, T[0] if still_t else T, Q[0] if still_q else Q, P[0][node][2], fine=node.lower().endswith(ARM))
    data = w.bytes(); kfw.check(data); open(path, 'wb').write(data)
    return len(data)


def script(times, name, path, clips):
    """lengths and stroke ends of the clips as a script (milliseconds) for Boot.gek; clips: the order of Play.gek"""
    ms = lambda q: [int(round(v * 1000)) for v in q]; out = []
    def arr(q, var):
        for i in range(0, len(q), 20):
            out.append('\tLet %s := Ar_List %s' % ('aHSFA' if i == 0 else 'aHSFB', ', '.join(map(str, q[i:i + 20]))))
            if i: out.append('\tAr_Cat aHSFA aHSFB')
        out.append('\tPlayerRef.AuxVarSetFromArr "%s" aHSFA' % var)
    arr(ms([times[c]['length'] for c in clips]), '*JERKLn'); arr(ms(times['Draw']['ready']), '*JERKWt')
    cues = [sounds.pack([(t, g) for t, g in times[c]['cues']]) for c in clips]; arr(np.cumsum([0] + [len(q) for q in cues]).tolist(), '*JERKCs'); arr([v for q in cues for v in q], '*JERKCu')
    for i, c in enumerate([c for c in clips if times[c]['strokes']]): arr(ms(times[c]['strokes']), '*JERKK%d' % (i + 1))
    turn = [times[c].get('turn', []) for c in clips]; more = ''
    if any(turn):
        arr(np.cumsum([0] + [len(q) for q in turn]).tolist(), '*JERKGs'); arr(ms([e for q in turn for e, _, _ in q]), '*JERKGe'); arr([int(round(d * 1000)) * 1000 + int(round(a)) for q in turn for _, d, a in q], '*JERKGh')
        more = '\t; *JERKGs, *JERKGe, *JERKGh the presses that turn the wheels, see Wheels.gek\n'
    open(path, 'w').write('Array_Var aHSFA\nArray_Var aHSFB\n\nBegin Function {}\n\n\t; made by jerk/tools/duo.py from the %s clips, milliseconds: *JERKLn their lengths (draw, shake 1 - 3, inspect,\n'
                          '\t; stow, look), *JERKWt from when to when in the draw the hands wait, *JERKK1 - 3 where the strokes of the shake clips end,\n'
                          '\t; *JERKCu the sounds of all clips in order (milliseconds * 100 + group, see Sounds.gek), *JERKCs where each clip\'s begin\n%s%s\n\tLet aHSFA := Ar_Null\n\tLet aHSFB := Ar_Null\n\nEnd\n' % (name, more, '\n'.join(out)))


def check_ends(k, wire, S):
    e = wire.ends(S); h = wire.cable.hold; d = np.linalg.norm(e[:, h + 1] - e[:, h], axis=1); full = wire.cable.seg * (wire.cable.n - 2 * h)
    print('%-8s cable ends %.1f..%.1f apart of %.1f%s' % (k, d.min(), d.max(), full, '   TOO SHORT' if d.max() > 0.97 * full else ''))


def bake(rig, wire, loops, long, shake, others, text, flow=False):
    """{name: (times, poses, text keys, info)}, the cable in them. shake(loop name) -> (times, controls, info); others(first frame of
    a loop) -> {Draw, Inspect, Stow: (times, controls)}; long: {clip: order of the loops}. flow: the clips around the shakes
    move with them at the seam, so the cable does as well"""
    out, rep, names, home = {}, {}, list(loops), None; loops = {}

    def solve(C):
        P = []; r = []
        for c in C: P.append(rig.frame(c)); r.append((rig.gen.report, rig.bat.report))
        return P, [wire.world(p) for p in P], r
    # the shakes: the cable swings in during the run-up; every loop's end is led back to the first loop's state there
    for k in names:
        t, C, info = shake(k); n0 = info['pre']; P, S, r = solve(C); x = wire.run(S, settle=0.8)
        if home is None: home, first = (x[:n0 + 1].copy(), S[:n0 + 1]), C[n0]
        K = 21; f = ease(np.linspace(0, 1, K))[:, None, None]
        off = home[0][-1] - x[n0]; x[n0:n0 + K] += off * (1 - f); x[-K:] += (home[0][-K:] - x[-K:]) * f
        x[n0:n0 + K], x[-K:] = wire.tidy(x[n0:n0 + K], S[n0:n0 + K]), wire.tidy(x[-K:], S[-K:])
        loops[k] = (P[n0:], S[n0:], x[n0:], r[n0:], info, C[n0:]); rep[k] = r[n0:]
    X0 = loops[names[0]][2][0]; out.update(others(first)); x = None; ready = out.pop('ready', None); keep = {}
    for k in ('Draw', 'Inspect', 'Stow'):
        t, C = out[k]; P, S, r = solve(C); K = 16
        if flow and k != 'Draw':                                         # the last half second before it again, so that the cable comes in swinging
            y, Q = home if k == 'Inspect' else before; q = min(30, len(Q) - 1); x0 = y[-1]
            x = wire.run(Q[-1 - q:-1] + S, x=y[-1 - q])[q:]; K = 20; x[:K] += (x0 - x[0]) * (1 - ease(np.linspace(0, 1, K)))[:, None, None]; x[:K] = wire.tidy(x[:K], S[:K])
        else: x = wire.run(S, x=dict(Draw=None, Inspect=X0, Stow=x if x is None else x[-1])[k], settle=0.8 if k == 'Draw' else 0.0)
        if k == 'Draw':                                                  # hand over to the shake
            f = ease(np.linspace(0, 1, K))[:, None, None]; x[-K:] += ((home[0][-K:] if flow else X0) - (x[-K:] if flow else x[-1])) * f; x[-K:] = wire.tidy(x[-K:], S[-K:])
        before = keep[k] = (x.copy(), S)
        for p, q, s in zip(P, x, S): wire.put(p, q, s)
        out[k] = (t, P, text[k], {}); rep[k] = r; check_ends(k, wire, S)
    if ready:                                                            # the look from the ready pose: the cable as it hangs then, and to where the other look leaves it
        k, K = 'Look', 20; t, C = out[k]; P, S, r = solve(C); y, Q = keep['Draw']; i = int(round((ready[0] + 0.05) * FPS)); f = ease(np.linspace(0, 1, K))[:, None, None]
        x = wire.run(Q[i - 20:i] + S, x=y[i - 20])[20:]; x[:K] += (y[i] - x[0]) * (1 - f); x[-K:] += (keep['Inspect'][0][-K:] - x[-K:]) * f; x = wire.tidy(x, S)
        for p, q, s in zip(P, x, S): wire.put(p, q, s)
        out[k] = (t, P, text[k], {}); rep[k] = r; check_ends(k, wire, S); out['Draw'][3]['ready'] = ready
    for k in names:
        P, S, x = loops[k][:3]; check_ends(k, wire, S)
        for p, q, s in zip(P, x, S): wire.put(p, q, s)
    for k, order in long.items():
        P, t0, ends, cues, turn = [], 0.0, [], [], []
        for ch in order:
            q = loops['Shake' + ch]; info = q[4]
            P += q[0][:-1]; ends += [t0 + e for e in info['ends']]; cues += [(t0 + c, g) for c, g in info['cues']]; turn += [(t0 + e, *q) for e, *q in info.get('turn', ())]; t0 += info['dur']
        P.append(q[0][-1]); t = np.arange(len(P)) / FPS
        out[k] = (t, P, [(0.0, 'start'), (0.0333, 'BlendIn:3'), (t[-1], 'end')], dict(ends=ends, cues=cues, **(dict(turn=turn) if turn else {})))
    return out, loops, rep


def save(device, cl, loops, rep):
    """the KF files, their times and the script with them; prints what the joints do and how well the loops meet"""
    out = os.path.join(common.MOD, 'meshes', 'characters', '_male', 'idleanims', 'JERK', device); os.makedirs(out, exist_ok=True); times = {}
    for k, (t, P, text, info) in cl.items():
        size = write(P, t, text, os.path.join(out, k + '.kf'))
        print('%-8s %5.2f s %4d kB  strokes %d' % (k, t[-1], size // 1024, len(info.get('ends', []))))
        times[k] = dict(length=round(float(t[-1]), 4), strokes=[round(e, 3) for e in info.get('ends', [])], cues=[(round(t, 3), g) for t, g in info.get('cues') or sounds.CUES[device][k]], **(dict(ready=[round(e, 3) for e in info['ready']]) if 'ready' in info else {}), **(dict(turn=[[round(e, 3) for e in q] for q in info['turn']]) if 'turn' in info else {}))
    json.dump(times, open(os.path.join(HERE, device.lower() + '_times.json'), 'w'), indent=1)
    script(times, device, os.path.join(common.MOD, 'NVSE', 'user_defined_functions', 'JERK', device + '.gek'), ('Draw', 'Shake1', 'Shake2', 'Shake3', 'Inspect', 'Stow', 'Look'))
    for k, r in rep.items():
        for i, nm in enumerate(('right', 'left')):
            q = lambda w: '%.0f..%.0f' % (min(x[i][w] for x in r), max(x[i][w] for x in r))
            print('%-8s %-5s elbow %s roll %s flex %s ulnar %s short %.2f' % (k, nm, q('elbow'), q('roll'), q('flex'), q('ulnar'), max(x[i]['short'] for x in r)))
    A = next(iter(loops.values()))[0][0]
    for k, q in loops.items():
        for nm, P in (('start', q[0][0]), ('end', q[0][-1])):
            dt = max((np.linalg.norm(P[n][0] - A[n][0]), n) for n in A); da = max((np.degrees(2 * np.arccos(min(1, abs(P[n][1] @ A[n][1])))), n) for n in A)
            print('%s %s against A: moved %.3f (%s), turned %.2f deg (%s)' % (k, nm, *dt, *da))
