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
    q = {k: [] for k in ('fist', 'fore', 'upper', 'wrist', 'rod', 'left', 'head', 'low')}; at = []
    for c in clips:
        s = kf.Sequence(open(os.path.join(d, c + '.kf'), 'rb').read()); n = int(round(s.stop * FPS)); at.append((c, len(q['fist'])))
        for i in range(n if c != clips[-1] else n + 1):
            P = s.pose(min(i / FPS, s.stop)); st.pose(extra=P); w = {b: st.node('Bip01 ' + b).world for b in ('R UpperArm', 'R Forearm', 'R Hand', 'L Hand')}
            a, b, h, l = w.values(); q['fist'].append(h[:3, 3].copy()); q['left'].append(l[:3, 3].copy()); u = lambda v: v / np.linalg.norm(v)
            q['upper'].append(np.degrees(u(b[:3, 3] - a[:3, 3]))); q['fore'].append(np.degrees(u(h[:3, 3] - b[:3, 3])))
            R = b[:3, :3].T @ h[:3, :3]; k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2; m = np.linalg.norm(k)
            q['wrist'].append(np.degrees(k / max(m, 1e-9) * np.arctan2(m, (np.trace(R) - 1) / 2)))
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
    print('  fist travel %.1f, upper head slides %.2f, lower %.2f' % (np.ptp(q['fist'][a:b, 2]), np.ptp(q['head'][a:b]), np.ptp(q['low'][a:b])))


if __name__ == '__main__':
    st = common.stage()
    for d in sys.argv[1:] or [HERE_]: table(d, *play(st, d))
    if sys.argv[1:]: table('now', *play(st, HERE_))
