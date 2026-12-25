#!/usr/bin/env python3
"""The KF writer against the reader: random tracks written, read back and compared at many times; and, with KF paths
of files that work in the game as arguments, the same block walk over them (their header / sequence layout printed
beside ours). Prints numbers, exits 1 on a difference."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import kf, kfw
from scene import R


def layout(data):
    n = kf.Sequence(data).nif; r = R(data, n.offs[0])
    r.i32(); c = r.u32(); r.u32(); e = data[r.p:r.p + 29]; r.p += 29 * c
    w = r.f32(); tk = r.i32(); cyc = r.u32(); fr = r.f32(); r.p += 8; mgr = r.i32(); acc = n.s(r.i32()); notes = r.u16()
    return dict(root=n.types[0], roots=data[n.offs[-1] + n.sizes[-1]:].hex(), controller=int.from_bytes(e[4:8], 'little', signed=True),
                ctrl_id=e[21:29].hex(), weight=w, textkeys=n.types[tk], cycle=cyc, freq=fr, manager=mgr, accum=acc, notes=notes)


def main():
    rng = np.random.default_rng(7)
    T = np.linspace(0, 2, 61)
    w = kfw.Writer('SpecialIdle', 2.0)
    w.text = [(0.0, 'start'), (0.0333, 'BlendIn:4'), (1.9, 'BlendOut:5'), (2.0, 'end')]
    want = {}

    def smooth(dim, amp):
        ph, fq = rng.uniform(0, 6.28, (3, dim)), rng.uniform(0.3, 1.5, (3, dim))
        return amp * sum(np.sin(fq[i] * 6.28 * T[:, None] + ph[i]) for i in range(3)) / 3
    for k in range(12):
        q = smooth(4, 1.0) + rng.normal(size=4); q /= np.linalg.norm(q, axis=1, keepdims=True)
        t = smooth(3, 10.0)
        mode = k % 4
        a = dict(trans=t if mode in (0, 3) else (t[0] if mode == 1 else None), rot=q if mode in (0, 1) else q[0],
                 scale=1 + 0.2 * smooth(1, 1)[:, 0] if mode == 3 else None)
        w.add('Node%d' % k, 90 + k, T, **a); want['node%d' % k] = a
    data = w.bytes(); s = kf.Sequence(data)
    print('ours   ', len(data), 'bytes', kfw.check(data)); print('       ', layout(data))
    ok = s.name == 'SpecialIdle' and s.cycle == 2 and s.accum == 'Bip01' and s.stop == 2.0 and len(s.text_keys) == 4
    ok &= all(s.prio['node%d' % k] == 90 + k for k in range(12))
    et = er = es = 0
    for i, t in enumerate(T):
        for nm, (tr, q, sc) in s.pose(t).items():
            a = want[nm]
            for v, g, kind in ((a['trans'], tr, 't'), (a['rot'], q, 'r'), (a['scale'], sc, 's')):
                if v is None:
                    ok &= g is None; continue
                v = np.asarray(v); per_key = len(v) == len(T); v = v[i] if per_key else v
                if kind == 'r': er = max(er, np.degrees(2 * np.arccos(min(1, abs(float(v @ (g / np.linalg.norm(g))))))))
                elif kind == 't': et = max(et, np.abs(v - g).max())
                else: es = max(es, abs(float(v) - g))
    print('read back: name/cycle/priorities/text keys %s; largest error %.4f units, %.3f deg, %.4f scale' % (ok, et, er, es))
    ok = ok and et < 0.01 and er < 0.1 and es < 0.01
    for p in sys.argv[1:]:
        d = open(p, 'rb').read(); print('\n%s\n        %d bytes %s\n        %s' % (os.path.basename(p), len(d), kfw.check(d), layout(d)))
    print('OK' if ok else 'DIFFERENT'); sys.exit(0 if ok else 1)


main()
