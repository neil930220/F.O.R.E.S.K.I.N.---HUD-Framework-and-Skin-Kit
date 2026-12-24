#!/usr/bin/env python3
"""Pictures of the Kinetic clips, played from the written KF files on the first-person stage at the player's FOV.

  preview.py sheet OUT.jpg        the contact sheet
  preview.py film OUT.mp4         draw, two shake loops, inspect, stow at real speed (needs ffmpeg)
  preview.py strip CLIP OUT.jpg [t0 t1 n]   n frames of one clip side by side
  preview.py check                hand against generator in 3D over all clips, bare hand and Pip-Boy glove
options: --glove, --gun PATH, --skeleton PATH, --fov 80"""
import argparse, json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import common, fp, kf, pose
from fp import HERE, mat_quat

CLIPS = os.path.join(common.MOD, 'meshes', 'characters', '_male', 'idleanims', 'JERK', 'Kinetic')
BG = (96, 104, 112, 255)
LIGHT = dict(amb=(0.24, 0.24, 0.26), fill_col=(0.45, 0.48, 0.52))


class Show:
    def __init__(self, a):
        self.a = a; src = common.Source()
        if a.skeleton: fp.Stage.__init__.__defaults__ = (fp.ARMS, a.skeleton, print)
        self.st = common.stage(np.eye(4), glove=a.glove, src=src)
        if a.gun != 'none': self.st.attach('Weapon', a.gun)
        self.seq = {f[:-3]: kf.Sequence(open(os.path.join(CLIPS, f), 'rb').read()) for f in sorted(os.listdir(CLIPS)) if f.endswith('.kf')}
        self.times = json.load(open(os.path.join(HERE, 'kinetic_times.json')))
        self.rest = fp.decompose(self.st.node('##JERKNeedle').rest)[1]
        self.rd = None; self.lamp = False

    def needle(self, pct):
        return {'##JERKNeedle': (None, mat_quat(self.rest @ pose.rot('z', 42 - 0.82 * pct)), None)}

    def pose(self, clip, t, pct=60.0, mix=None):
        """mix: (clip, time, share) of the clip that is being left"""
        s = self.seq[clip]; P = s.pose(t)
        if mix:
            Q = self.seq[mix[0]].pose(mix[1]); f = mix[2]
            P = {k: (v[0] if k not in Q or v[0] is None else v[0] + f * (Q[k][0] - v[0]),
                     v[1] if k not in Q or v[1] is None else kf._slerp(v[1], Q[k][1], f), v[2]) for k, v in P.items()}
        self.lamp = pct < 20                                            # as in game: the red lamp only at a low charge
        self.st.pose(extra={**P, **self.needle(pct)})

    def draw(self, size=(1280, 720), cam=None, ss=2, body=True):
        if self.rd is None:
            import gl; self.rd = gl.Renderer(self.st.src)
        v = cam or self.st.camera(size, self.a.fov)
        geo = [g for g in self.st.geometry() if self.lamp or g['name'] != 'JERKLampRedMesh']
        if not body:                                                    # close-ups: no trunk, only the arms from the elbow on
            up = next(p for p in self.st.parts if 'upperbody' in p.label.lower())
            for g in geo:
                if g['model'] != up.label: continue
                m = next(m for m in up.shapes if m.name == g['name']); nm = [b.lower() for b in m.skin['bones']]
                keep = np.array([k in ('bip01 l forearm', 'bip01 l foretwist', 'bip01 l hand') for k in nm])[m.skin['idx'][np.arange(len(m.v)), m.skin['wt'].argmax(1)]]
                g['tris'] = g['tris'][keep[g['tris']].all(1)]
            geo = [g for g in geo if len(g['tris'])]
        return self.rd.draw(geo, *v, size, ss=ss, bg=BG, lights=LIGHT).convert('RGB')

    def close(self, size=(720, 720), yaw=35, pitch=12, dist=34):
        return self.draw(size, self.st.orbit(size, self.st.node(common.NODE).world[:3, 3], yaw, pitch, dist), body=False)


def label(im, text):
    d = ImageDraw.Draw(im); f = ImageFont.load_default(size=max(16, im.height // 26))
    x0, y0, x1, y1 = d.textbbox((12, 8), text, font=f); d.rectangle((x0 - 6, y0 - 4, x1 + 6, y1 + 4), fill=(20, 22, 24)); d.text((12, 8), text, font=f, fill=(240, 236, 220))
    return im


def sheet(sh, out):
    e = sh.times['Shake1']['strokes']; mid = lambda i, f: e[i] + f * (e[i + 1] - e[i])
    shots = [('Draw', 0.26, 'draw 0.26 s'), ('Draw', 0.70, 'draw 0.70 s'), ('Shake1', mid(3, 0.28), 'shake: going up'), ('Shake1', mid(3, 0.60), 'shake: top'),
             ('Shake1', mid(3, 0.80), 'shake: going down'), ('Shake1', e[4], 'shake: bottom'), ('Inspect', 0.80, 'inspect'), ('Stow', 0.26, 'stow 0.26 s')]
    W = Image.new('RGB', (1920, 4 * 540 + 640), (20, 22, 24))
    for i, (c, t, n) in enumerate(shots):
        sh.pose(c, t); W.paste(label(sh.draw((960, 540)), n), (960 * (i % 2), 540 * (i // 2)))
    for i, (yaw, n) in enumerate(((35, 'fist, from behind left'), (-100, 'fist, from the right'), (-150, 'fist, from the front right'))):
        sh.pose('Shake1', 0.0); W.paste(label(sh.close((640, 640), yaw), n), (640 * i, 2160))
    W.save(out, quality=90); print(out)


def film(sh, out, fps=60):
    tm = sh.times; loop2 = 1.95 + 2.1667
    plan = [('Draw', 0, 0.70), ('Shake1', 0, loop2), ('Inspect', 0, 1.10), ('Stow', 0, 0.50)]
    size = (1280, 720)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % size, '-r', str(fps), '-i', '-', '-threads', '4',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    ends = [e for e in tm['Shake1']['strokes'] if e <= loop2 + 1e-6]; pct, needle, vel, prev = 34.0, 34.0, 0.0, None
    for clip, a, b in plan:
        n = int(round((b - a) * fps))
        for i in range(n):
            t = a + i / fps
            if clip == 'Shake1': pct = 34.0 + 3.5 * np.mean(np.diff([0] + ends)) / 0.55 * sum(e <= t for e in ends)
            for _ in range(4): vel += (260 * (pct - needle) - 14 * vel) / fps / 4; needle += vel / fps / 4
            mix = (prev[0], prev[1], 1 - t / 0.1) if prev and t < 0.1 and clip != 'Shake1' else None
            sh.pose(clip, t, np.clip(needle, 0, 104), mix)
            p.stdin.write(sh.draw(size).tobytes())
        prev = (clip, b)
    p.stdin.close(); print(out, 'ffmpeg', p.wait())


def strip(sh, clip, out, t0=None, t1=None, n=12):
    s = sh.seq[clip]; t0 = 0.0 if t0 is None else t0; t1 = s.stop if t1 is None else t1
    W = Image.new('RGB', (480 * 4, 270 * int(np.ceil(n / 4))))
    for i, t in enumerate(np.linspace(t0, t1, int(n))):
        sh.pose(clip, t); W.paste(label(sh.draw((480, 270), ss=2), '%.3f' % t), (480 * (i % 4), 270 * (i // 4)))
    W.save(out, quality=90); print(out)


def check(sh):
    solid = pose.PropSolids(sh.st, lever='-', skip=('glass', 'needle', 'weight', 'spring', 'dial', 'lamp'))
    hand = next(p for p in sh.st.parts if 'lefthand' in p.label.lower()); ms = [m for m in hand.shapes if m.skin]
    dom = []
    for m in ms:
        names = [b.lower() for b in m.skin['bones']]; dom += [names[i] for i in m.skin['idx'][np.arange(len(m.v)), m.skin['wt'].argmax(1)]]
    dom = np.array(dom)
    for clip in ('Draw', 'Shake1', 'Inspect', 'Stow'):
        s = sh.seq[clip]; worst, floats, near = (9, 0, ''), 0, {'Upper': 9.0, 'Lower': 9.0}
        for t in np.linspace(0, min(s.stop, 6.4), 150):
            sh.pose(clip, t); v = np.vstack([sh.st.skinned(m, hand)[0] for m in ms]); d = solid(v); k = int(d.argmin())
            if d[k] < worst[0]: worst = (float(d[k]), t, dom[k])
            tips = [d[dom == 'bip01 l ' + f].min() for f in ('finger12', 'finger22', 'finger32', 'finger42', 'thumb12')]
            floats = max(floats, max(tips))
            for w in near:
                lo = 5.849 - 7.952; M = np.linalg.inv(sh.st.node('##JERK%sWeight' % w).world); q = v @ M[:3, :3].T + M[:3, 3]; r = np.hypot(q[:, 0], q[:, 1]) < 3.1
                z = q[:, 2] if w == 'Upper' else -q[:, 2]
                if r.any(): near[w] = min(near[w], float((lo - z[r]).min()))
        pb = sh.st.hung[0] if sh.st.hung else None
        if pb is not None:
            box = pose.PropSolids(sh.st, lever='-', skip=('glass', 'needle')) if not hasattr(sh, 'whole') else sh.whole; sh.whole = box
            c = (9, 0)
            for t in np.linspace(0, min(s.stop, 6.4), 100):
                sh.pose(clip, t)
                for m in pb.shapes:
                    if any(k in m.name.lower() for k in fp.SKIP): continue
                    W = m.node.world; d = box(m.v[::3] @ W[:3, :3].T + W[:3, 3]).min(); c = min(c, (float(d), t))
            print('         Pip-Boy to generator: %.2f at %.2f s' % c)
        print('%-8s deepest %.2f at %.2f s (%s); farthest finger tip %.2f; room to the upper / lower weight %.2f / %.2f' % (clip, -worst[0], worst[1], worst[2], floats, near['Upper'], near['Lower']))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('what'); ap.add_argument('rest', nargs='*')
    ap.add_argument('--glove', action='store_true'); ap.add_argument('--gun', default='weapons\\1handpistol\\10mmpistol.nif')
    ap.add_argument('--skeleton'); ap.add_argument('--fov', type=float, default=80.0)
    a = ap.parse_args(); sh = Show(a)
    if a.what == 'sheet': sheet(sh, a.rest[0])
    elif a.what == 'film': film(sh, a.rest[0])
    elif a.what == 'strip': strip(sh, a.rest[0], a.rest[1], *[float(x) for x in a.rest[2:]])
    elif a.what == 'check': check(sh)


if __name__ == '__main__':
    main()
