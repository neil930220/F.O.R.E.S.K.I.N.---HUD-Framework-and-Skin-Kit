"""How smoothly the arm moves in the baked Kinetic clips, played one after the other as in the game: speed, acceleration and jerk of
the fist, and the same of the angles of the forearm and the wrist.

  smooth.py [DIR ...]     DIR: a folder with other KF files to compare with (default: the ones of the mod)"""
import os, sys
import numpy as np
import common, kf

HERE_ = os.path.join(common.MOD, 'meshes', 'characters', '_male', 'idleanims', 'JERK', 'Kinetic')
FPS = 60


def play(st, d, clips=('Draw', 'Shake1', 'Inspect', 'Stow'), part=None):
    """the frames of the clips in a row -> dict of tracks, [(clip, first frame)]"""
    q = {k: [] for k in ('fist', 'fore', 'upper', 'wrist', 'rod', 'left', 'head', 'low', 'elbow', 'grip')}; at = []
    for c in clips:
        s = kf.Sequence(open(os.path.join(d, c + '.kf'), 'rb').read()); n = int(round(s.stop * FPS)); at.append((c, len(q['fist'])))
        for i in range(n if c != clips[-1] else n + 1):
            P = s.pose(min(i / FPS, s.stop)); st.pose(extra=P); w = {b: st.node('Bip01 ' + b).world for b in ('R UpperArm', 'R Forearm', 'R Hand', 'L Hand')}
            a, b, h, l = w.values(); q['fist'].append(h[:3, 3].copy()); q['left'].append(l[:3, 3].copy()); u = lambda v: v / np.linalg.norm(v)
            q['upper'].append(np.degrees(u(b[:3, 3] - a[:3, 3]))); q['fore'].append(np.degrees(u(h[:3, 3] - b[:3, 3])))
            R = b[:3, :3].T @ h[:3, :3]; k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2; m = np.linalg.norm(k)
            q['wrist'].append(np.degrees(k / max(m, 1e-9) * np.arctan2(m, (np.trace(R) - 1) / 2)))
            q['elbow'].append(b[:3, 3].copy()); q['grip'].append(st.node(common.NODE_R).world[:3, 3].copy())
            q['rod'].append(np.degrees(st.node(common.NODE_R).world[:3, 2]))
            q['head'].append([np.linalg.norm(P['##jerkupperweight_jerk'][0])]); q['low'].append([np.linalg.norm(P['##jerklowerweight_jerk'][0])])
    return {k: np.array(v) for k, v in q.items()}, at


def rate(v, k):
    """length of the k-th change from frame to frame, per second^k"""
    return np.linalg.norm(np.diff(v, k, axis=0) * FPS ** k, axis=1)


def table(name, q, at):
    print(name); n = len(q['fist']); z = [a for _, a in at] + [n]
    for k, unit in (('fist', 'u'), ('fore', 'deg'), ('wrist', 'deg'), ('left', 'u')):
        for (c, a), b in list(zip(at, z[1:])) + [(('joins', None), None)]:
            r = []
            for o in (1, 2, 3):
                x = rate(q[k], o); i = np.arange(a, min(b, len(x))) if a is not None else np.array([j for s in z[1:-1] for j in range(s - 4, s + 4 - o + 1)]); w = i[x[i].argmax()]; r.append('%8.0f at %5.2f' % (x[w], (w + o / 2) / FPS))
            print('  %-5s %-8s speed %s   accel %s   jerk %s  (%s)' % (k, c, *r, unit))
    a = dict(at)['Shake1']; b = dict(at)['Inspect']
    for k in ('upper', 'fore', 'rod'):                                  # when each part turns, against the fist; rod: what the wrist holds
        f, x = [(v := q[j][a:b] - q[j][a:b].mean(0)) @ np.linalg.svd(v, full_matrices=False)[2][0] for j in ('fist', k)]; f, x = f - f.mean(), x - x.mean()
        x = x * np.sign(f @ x); L = np.arange(-8, 9); c = np.array([np.corrcoef(f[8:-8], np.roll(x, -j)[8:-8])[0, 1] for j in L]); i = int(np.clip(c.argmax(), 1, 15)); o = (c[i - 1] - c[i + 1]) / (2 * (c[i - 1] - 2 * c[i] + c[i + 1]))
        print('  %-5s follows the fist by %+.0f ms, swings %.1f deg' % (k, (L[i] + o) / FPS * 1000, np.ptp(x)))
    compass(q, a, b)
    rhythm(q, a, b)
    print('  fist travel %.1f, upper head slides %.2f, lower %.2f' % (np.ptp(q['fist'][a:b, 2]), np.ptp(q['head'][a:b]), np.ptp(q['low'][a:b])))


def angles(q):
    """degrees from frame to frame: the forearm up and down, the wrist against it (+: the generator's top towards the player), the heads' slide"""
    f, r = q['fore'] / np.degrees(1), q['rod'] / np.degrees(1); th = np.degrees(np.arcsin(f[:, 2])); w = np.degrees(np.arcsin(np.clip((f * r).sum(1), -1, 1)))
    return th, -w, q['head'][:, 0] - q['low'][:, 0]


def rhythm(q, a, b):
    """is it a hand or a machine? how the strokes go up and down, how long they stay at their ends, how long everything stands still, and how much
    they differ; whole strokes between frames a and b"""
    from scipy.interpolate import CubicSpline
    n = 8; T = np.arange(0, (b - a - 1) * n + 1) / FPS / n; th, w, h = [CubicSpline(np.arange(b - a) / FPS, x[a:b])(T) for x in angles(q)]; mid = (th.max() + th.min()) / 2
    c = np.flatnonzero((th[:-1] < mid) & (th[1:] >= mid)); top = [i + th[i:j].argmax() for i, j in zip(c, c[1:])]; bot = [i + th[i:j].argmin() for i, j in zip(top, top[1:])]; top = np.array(top); bot = np.array(bot)
    up, down = T[top[1:]] - T[bot], T[bot] - T[top[:-1]]; A = np.ptp(th[bot[0]:bot[-1]]); near = lambda i, s: (lambda m: (np.argmin(m[i:]) + np.argmin(m[i::-1]) - 1) / FPS / n)(s * th > s * th[i] - 0.1 * A)
    print('  strokes: up %.2f s, down %.2f s; within a tenth of the top %.2f s, of the bottom %.2f s' % (up.mean(), down.mean(), np.mean([near(i, 1) for i in top]), np.mean([near(i, -1) for i in bot])))
    acc = np.gradient(np.gradient(th, T), T); print('  turning at the top %.0f, at the bottom %.0f deg/s2 (%.1f times)' % (-acc[top].mean(), acc[bot].mean(), -acc[bot].mean() / acc[top].mean()))
    v = [np.abs(np.gradient(x, T)) for x in (th, w, h)]; run = lambda m: max([0] + [len(k) for k in ''.join('x' if i else ' ' for i in m).split()]) / FPS / n
    still = [x < 0.15 * x.max() for x in v]; print('  longest nearly still (under 15 %% of top speed): forearm %.3f s, wrist %.3f, heads %.3f; forearm and wrist %.3f; all three %.3f' % (*map(run, still), run(still[0] & still[1]), run(still[0] & still[1] & still[2])))
    one = lambda x: '%.1f %% (%.1f)' % (100 * x.std() / x.mean(), 100 * np.ptp(x) / x.mean()); print('  strokes differ, spread (most) of the mean: size %s, time %s; tops within %.1f deg, bottoms within %.1f' % (one(th[top[1:]] - th[bot]), one(np.diff(T[bot])), np.ptp(th[top]), np.ptp(th[bot])))
    on = lambda i: np.ptp(w[i:i + int(0.1 * FPS * n)]); print('  the wrist swings %.1f deg against the forearm; in the 0.1 s after the forearm turns it goes on by %.1f at the top, %.1f at the bottom' % (np.ptp(w), np.mean([on(i) for i in top]), np.mean([on(i) for i in bot])))


def circle(P):
    """the best circle through points in space: middle, radius, axis, how far the points are off it (mean, most)"""
    m = P.mean(0); w = np.linalg.svd(P - m, full_matrices=False)[2]; x, y, z = [(P - m) @ a for a in w]
    c = np.linalg.lstsq(np.column_stack([2 * x, 2 * y, np.ones(len(P))]), x * x + y * y, rcond=None)[0]; r = np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)
    off = np.hypot(np.hypot(x - c[0], y - c[1]) - r, z); return m + c[0] * w[0] + c[1] * w[1], r, w[2], off.mean(), off.max()


def compass(q, a, b):
    """is the arm a pair of compasses? the elbow's place, the arc of the grip around it"""
    e, g = q['elbow'][a:b], q['grip'][a:b]; m, r, z, off, most = circle(g); f = q['fore'][a:b] / np.degrees(1)
    turn = np.degrees(np.arccos(np.clip((f @ f.T).min(), -1, 1))); rod = q['rod'][a:b] / np.degrees(1); sq = np.degrees(np.arccos(np.clip((rod * f).sum(1), -1, 1)))
    print('  elbow stays within %.2f of its middle (%.2f from end to end), forearm turns %.1f deg, grip to elbow %.2f..%.2f' % (np.linalg.norm(e - e.mean(0), axis=1).max(), max(np.linalg.norm(e - p, axis=1).max() for p in e[::5]),
          turn, *[k(np.linalg.norm(g - e, axis=1)) for k in (np.min, np.max)]))
    print('  grip on a circle: radius %.2f, middle %.2f from the elbow, off it %.3f (most %.3f); rod to forearm %.0f..%.0f deg' % (r, np.linalg.norm(m - e.mean(0)), off, most, sq.min(), sq.max()))


if __name__ == '__main__':
    st = common.stage()
    for d in sys.argv[1:] or [HERE_]: table(d, *play(st, d))
    if sys.argv[1:]: table('now', *play(st, HERE_))
