"""The cable between the battery and the generator: a chain of straight pieces, simulated (Verlet, positions corrected) with
gravity, kept lengths, a little stiffness and damping, pushed out of simple bodies, both ends clamped to moving parts.
Units: 1 = 1.43 cm, so gravity is 686."""
import numpy as np
from scipy.interpolate import CubicSpline

G = 686.0


def inv(T):
    R = np.eye(4); R[:3, :3] = T[:3, :3].T; R[:3, 3] = -T[:3, :3].T @ T[:3, 3]; return R


class Capsule:
    """a rod between two moving points (frames, 3)"""

    def __init__(self, a, b, r, skip=()): self.a, self.b, self.r, self.skip = np.asarray(a), np.asarray(b), r, skip

    def at(self, i, f): self.p, self.q = self.a[i] + f * (self.a[i + 1] - self.a[i]), self.b[i] + f * (self.b[i + 1] - self.b[i])

    def push(self, x, r):
        d = self.q - self.p; k = np.clip(((x - self.p) @ d) / max(d @ d, 1e-9), 0, 1); v = x - self.p - k[:, None] * d
        n = np.linalg.norm(v, axis=1); o = np.maximum(self.r + r - n, 0); o[list(self.skip)] = 0
        return v / np.maximum(n, 1e-6)[:, None] * o[:, None]


class Block:
    """a box, or (round=True) an upright cylinder, fixed to a moving frame (frames, 4, 4); half = half sizes, mid = its middle"""

    def __init__(self, T, mid, half, round=False, skip=()): self.T, self.mid, self.half, self.round, self.skip = np.asarray(T), np.asarray(mid, float), np.asarray(half, float), round, skip

    def at(self, i, f):
        T = self.T[i] + f * (self.T[i + 1] - self.T[i]); u, _, w = np.linalg.svd(T[:3, :3]); self.R, self.o = u @ w, T[:3, 3]

    def push(self, x, r):
        q = (x - self.o) @ self.R - self.mid
        if self.round:
            h = np.hypot(q[:, 0], q[:, 1]); gr, gz = self.half[0] + r - h, self.half[2] + r - np.abs(q[:, 2]); inside = (gr > 0) & (gz > 0)
            out = np.zeros_like(q); side = gr < gz
            out[side, :2] = (q[side, :2] / np.maximum(h[side], 1e-6)[:, None]) * gr[side, None]; out[~side, 2] = np.where(q[~side, 2] < 0, -1, 1) * gz[~side]
        else:
            g = self.half + r - np.abs(q); inside = (g > 0).all(1); k = g.argmin(1); out = np.zeros_like(q); n = np.arange(len(q))
            out[n, k] = np.where(q[n, k] < 0, -1, 1) * g[n, k]
        out[~inside] = 0; out[list(self.skip)] = 0
        return out @ self.R.T


class Cable:
    def __init__(self, n=40, seg=1.125, r=0.22, stiff=0.10, damp=1.6, sub=8, it=26, hold=2, spans=(4, 2), drag=0.20):
        """hold: pieces kept straight at each end; spans: points this many pieces apart want to stay a straight line apart;
        drag: the cable's own friction"""
        self.n, self.seg, self.r, self.stiff, self.damp, self.sub, self.it, self.hold, self.spans, self.drag = n, seg, r, stiff, damp, sub, it, hold, spans, drag
        self.fixed = list(range(hold + 1)) + list(range(n - hold, n + 1))

    def ends(self, bat, plug, socket, tail=1.4):
        """the clamped points: the socket and `hold` pieces up from it; as many below the plug's cable end, that end"""
        h = np.arange(self.hold + 1) * self.seg
        a = np.array([[socket[0], socket[1], socket[2] + d, 1.0] for d in h]); b = np.array([[0, 0, -tail - d, 1.0] for d in h[::-1]])
        return np.concatenate([np.einsum('fij,kj->fki', bat, a), np.einsum('fij,kj->fki', plug, b)], 1)[..., :3]

    def fit(self, x, c, bodies, it):
        """x: the points; c: the clamped points. Lengths, stiffness, bodies"""
        n, L = self.n, self.seg; w = np.ones(n + 1); w[self.fixed] = 0
        x[self.fixed] = c
        sets = [np.arange(k, n, 2) for k in (0, 1)]; bend = [(m, np.arange(k, n - m + 1, m + 1)) for m in self.spans for k in range(m + 1)]
        for q in range(it):
            for m, i in bend:                                           # stiffness: points m pieces apart want to be m L apart
                j = i + m; d = x[j] - x[i]; l = np.linalg.norm(d, axis=1); s = w[i] + w[j]
                k = np.where(l < 0.725 * m * L, 0.5, self.stiff) * (l - m * L) / np.maximum(l, 1e-6) / np.maximum(s, 1) * (s > 0)
                x[i] += (k * w[i])[:, None] * d; x[j] -= (k * w[j])[:, None] * d
            if q % 3 == 2 or q == it - 3:
                for b in bodies: x += b.push(x, self.r) * w[:, None]
            for i in sets * 2:
                j = i + 1; d = x[j] - x[i]; l = np.linalg.norm(d, axis=1); s = w[i] + w[j]
                k = (l - L) / np.maximum(l, 1e-6) / np.maximum(s, 1) * (s > 0)
                x[i] += (k * w[i])[:, None] * d; x[j] -= (k * w[j])[:, None] * d
        return x

    def start(self, c):
        """a first guess: a hanging bow between the clamped points"""
        h = self.hold; f = np.linspace(0, 1, self.n - 2 * h + 1)[:, None]; m = c[h] + f * (c[h + 1] - c[h])
        for sag in np.linspace(0, 40, 400):
            y = m - np.array([0, 0, 4.0]) * sag * f * (1 - f)
            if np.linalg.norm(np.diff(y, axis=0), axis=1).sum() >= self.seg * (self.n - 2 * h): break
        return np.vstack([c[:h], y, c[h + 2:]])

    def run(self, ends, bodies=(), fps=60, x=None, settle=0.0):
        """ends (frames, clamped points, 3) -> points (frames, n + 1, 3); settle: seconds held still first"""
        F = len(ends); cs = CubicSpline(np.arange(F), ends, axis=0) if F > 2 else (lambda t: ends[0])
        x = self.start(ends[0]) if x is None else x.copy(); y = x.copy(); dt = 1 / fps / self.sub; g = np.array([0, 0, -G * dt * dt])
        out = []

        def step(c, slow):
            nonlocal x, y
            v = (x - y) * np.exp(-slow * dt)
            v = v + self.drag * (np.vstack([v[:1], v[:-1]]) + np.vstack([v[1:], v[-1:]]) - 2 * v)       # the cable's own friction
            y = x; x = self.fit(x + v + g, c, bodies, self.it)
        for b in bodies: b.at(0, 0.0)
        for k in range(int(settle * fps * self.sub)): step(ends[0], 6.0)
        if settle: y = x.copy()
        out.append(x.copy())
        for i in range(F - 1):
            for k in range(self.sub):
                f = (k + 1) / self.sub
                for b in bodies: b.at(i, f)
                step(cs(i + f), self.damp)
            out.append(x.copy())
        return np.array(out)

    def pieces(self, x, bat):
        """points of one frame -> [(place, 3x3)] of the pieces in the battery's space; +Z along the piece, turned as little as possible"""
        T = inv(bat); p = x @ T[:3, :3].T + T[:3, 3]; out = []; R = np.eye(3)
        for a, b in zip(p[:-1], p[1:]):
            z = (b - a) / np.linalg.norm(b - a); v = np.cross(R[:, 2], z); c = R[:, 2] @ z
            K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); R = (np.eye(3) + K + K @ K / (1 + c)) @ R
            u, _, w = np.linalg.svd(R); R = u @ w; out.append(((a + b) / 2, R.copy()))
        return out


def self_test():
    """two still ends 20 apart: the cable must hang still, keep its length and stay off a box in its way"""
    A, B = np.eye(4), np.eye(4); B[:3, 3] = [20, 2, 3]
    c = Cable(); e = c.ends(np.repeat(A[None], 120, 0), np.repeat(B[None], 120, 0), (0.7, 0, 6.6))
    x = c.run(e, settle=1.5); l = np.linalg.norm(np.diff(x, axis=1), axis=2)
    print('lengths %.3f..%.3f of %.2f; moves in the last second %.4f; lowest %.1f' % (l.min(), l.max(), c.seg, np.abs(x[-1] - x[60]).max(), x[-1][:, 2].min()))
    bl = Block(np.repeat(np.eye(4)[None], 120, 0), (10, 1, -6), (3, 3, 2)); y = c.run(e, [bl], settle=1.5)
    bl.at(0, 0); print('deepest in the box %.3f' % np.linalg.norm(bl.push(y[-1], c.r), axis=1).max())
    # the pieces put back give the points
    P = c.pieces(x[-1], A); q = np.array([p - R[:, 2] * c.seg / 2 for p, R in P]); print('pieces against points %.3f' % np.abs(q - x[-1][:-1]).max())


if __name__ == '__main__': self_test()
