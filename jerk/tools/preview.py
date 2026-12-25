#!/usr/bin/env python3
"""Pictures of the Kinetic or Squeeze clips, played from the written KF files on the first-person stage at the player's FOV.

  preview.py sheet OUT.jpg        the contact sheet
  preview.py film OUT.mp4 [short] draw, two shake loops, inspect, stow at real speed (needs ffmpeg)
  preview.py film OUT.mp4 sound   the same with its sounds, and the light's sounds one after the other at the end
  preview.py strip CLIP OUT.jpg [t0 t1 n]   n frames of one clip side by side
  preview.py check                hand against generator in 3D over all clips, bare hand and Pip-Boy glove
options: --device Squeeze, --before DIR (older KF files, for the curves on the sheet), --glove, --skeleton PATH, --fov 80"""
import argparse, json, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
import common, fp, kf, pose
from fp import HERE, mat_quat

CLIPS = os.path.join(common.MOD, 'meshes', 'characters', '_male', 'idleanims', 'JERK')
BG = (96, 104, 112, 255)
LIGHT = dict(amb=(0.24, 0.24, 0.26), fill_col=(0.45, 0.48, 0.52))


class Wheels:
    """gears and rotor of the Squeeze as the mod's own script turns them (Wheels.gek, run by test/dryrun.py)"""

    def __init__(self):
        sys.path.insert(0, os.path.join(HERE, 'test')); import dryrun
        self.run = dryrun.Run; self.g = dryrun.Game(ini={'Model:Device': 'Squeeze'}); self.g.rot = {}

    def step(self, clip, t, dt):
        """a frame of dt seconds, at t in the clip -> poses"""
        g = self.g; g.temp['*JERKAp'] = [('Draw', 'Shake1', 'Shake2', 'Shake3', 'Inspect', 'Stow', 'Look').index(clip)]; g.temp['*JERKAt'] = [t * 1000]
        self.run(g, g.script('JERK\\Wheels.gek'), [dt * 1000])
        return {k[:-5]: (None, mat_quat(pose.rot('y', -a)), None) for k, a in g.rot.items() if 'Needle' not in k}


class Show:
    def __init__(self, a):
        self.a = a; src = common.Source()
        if a.skeleton: fp.Stage.__init__.__defaults__ = (fp.ARMS, a.skeleton, print)
        self.st = common.stage(glove=a.glove, src=src, prop='meshes\\jerk\\%s.nif' % a.device.lower()); d = os.path.join(CLIPS, a.device); self.kin = a.device == 'Kinetic'
        self.seq = {f[:-3]: kf.Sequence(open(os.path.join(d, f), 'rb').read()) for f in sorted(os.listdir(d)) if f.endswith('.kf')}
        self.times = json.load(open(os.path.join(HERE, a.device.lower() + '_times.json')))
        self.rest = fp.decompose(self.st.node('##JERKNeedle').rest)[1]
        self.rd = None; self.lamp = False; self.wheels = None if self.kin else Wheels(); self.turned = {}

    def needle(self, pct):
        return {'##JERKNeedle': (None, mat_quat(self.rest @ (pose.rot('z', 42 - 0.82 * pct) if self.kin else pose.rot('y', 0.82 * pct - 42))), None)}

    def pose(self, clip, t, pct=60.0, mix=None):
        """mix: (clip, time, share) of the clip that is being left"""
        s = self.seq[clip]; P = s.pose(t)
        if mix:
            Q = self.seq[mix[0]].pose(mix[1]); f = mix[2]
            P = {k: (v[0] if k not in Q or v[0] is None else v[0] + f * (Q[k][0] - v[0]),
                     v[1] if k not in Q or v[1] is None else kf._slerp(v[1], Q[k][1], f), v[2]) for k, v in P.items()}
        self.lamp = pct < 20                                            # as in game: the red lamp only at a low charge
        self.st.pose(extra={**P, **self.needle(pct), **self.turned})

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
                keep = np.array([k[6:7] in 'lr' and k[8:] in ('forearm', 'foretwist', 'hand') for k in nm])[m.skin['idx'][np.arange(len(m.v)), m.skin['wt'].argmax(1)]]
                g['tris'] = g['tris'][keep[g['tris']].all(1)]
            geo = [g for g in geo if len(g['tris'])]
        return self.rd.draw(geo, *v, size, ss=ss, bg=BG, lights=LIGHT).convert('RGB')

    def close(self, size=(720, 720), yaw=35, pitch=12, dist=34, node=common.NODE_R):
        return self.draw(size, self.st.orbit(size, self.st.node(node).world[:3, 3], yaw, pitch, dist), body=False)


def label(im, text):
    d = ImageDraw.Draw(im); f = ImageFont.load_default(size=max(16, im.height // 26))
    x0, y0, x1, y1 = d.textbbox((12, 8), text, font=f); d.rectangle((x0 - 6, y0 - 4, x1 + 6, y1 + 4), fill=(20, 22, 24)); d.text((12, 8), text, font=f, fill=(240, 236, 220))
    return im


def sheet(sh, out):
    e = sh.times['Shake1']['strokes']
    if sh.kin:
        a, b = sh.times['Draw']['ready']; shots = [('Draw', b - 0.08, 'ready, before the first stroke'), ('Draw', b + 0.20, 'into the first stroke'), ('Shake1', 0.14, 'burst: on the way up'), ('Shake1', e[0] - 0.22, 'burst: the top, the strongest stroke'),
                 ('Shake1', e[0] - 0.10, 'burst: on the way down, faster'), ('Shake1', e[0], 'burst: the catch, the weights hit'), ('Shake1', e[4] + 0.36, 'easing off: a lower top'), ('Shake1', e[5], 'easing off: a deep, soft bottom'), ('Shake1', e[6] + 0.26, 'the next burst'), ('Inspect', 0.90, 'inspect')]
    else:
        shots = [('Draw', 0.28, 'draw 0.28 s'), ('Draw', sh.times['Draw']['ready'][1] - 0.08, 'ready: a firm hold before the first squeeze'), ('Shake1', e[3] - 0.17, 'squeeze: open'), ('Shake1', e[3] - 0.06, 'squeeze: closing'),
                 ('Shake1', e[3], 'squeeze: pressed'), ('Shake1', e[3] + 0.12, 'squeeze: opening'), ('Inspect', 0.80, 'inspect'), ('Stow', 0.26, 'stow 0.26 s')]
    H = 540 * ((len(shots) + 1) // 2); curves = sh.kin and sh.a.before; W = Image.new('RGB', (1920, H + 640 + (1640 if curves else 0)), (20, 22, 24))
    for i, (c, t, n) in enumerate(shots):
        sh.pose(c, t); W.paste(label(sh.draw((960, 540)), n), (960 * (i % 2), 540 * (i // 2)))
    for i, (yaw, n, nd) in enumerate(((100, 'right fist, from the left', common.NODE_R), (15, 'left fist, from behind', common.NODE), (-100, 'left fist, from the right', common.NODE))):
        sh.pose('Shake1', 0.0); W.paste(label(sh.close((640, 640), yaw, node=nd), n), (640 * i, H))
    if curves: W.paste(arc(sh, sh.a.before), (0, H + 640)); W.paste(plot(sh.st, sh.a.before), (0, H + 1280))
    W.save(out, quality=90); print(out)


def plot(st, before=None, size=(1920, 1000), span=5.0):
    """the first seconds of a Kinetic shake: the forearm, the wrist against it, the slide of the upper head, the battery hand;
    before: a folder with older KF files to compare with"""
    import smooth
    fps = smooth.FPS; ink, soft, grid = (236, 236, 232), (165, 165, 160), (52, 52, 50); sets = [('now', smooth.HERE_, (57, 135, 229))]
    if before: sets.insert(0, ('before (%s)' % os.path.basename(os.path.dirname(os.path.normpath(before))), before, (217, 89, 38)))
    W = Image.new('RGB', size, (25, 25, 25)); d = ImageDraw.Draw(W); f, big = [ImageFont.load_default(size=q) for q in (20, 26)]; rows = [[], [], [], []]; n = int(span * fps)
    for name, folder, col in sets:
        q = smooth.play(st, folder, ('Shake1',))[0]; th, w, _ = smooth.angles(q); z = q['left'][:, 2]
        for r, v in zip(rows, (th - th.min(), w - w[:n].mean(), q['head'][:, 0] - 7.952, z - z[:n].mean())): r.append((name, col, v[:n + 1]))
    names = (('Forearm angle, up is up', 'degrees', '%.0f from bottom to top', np.ptp), ('Wrist against the forearm', 'degrees', 'swings %.0f', np.ptp),
             ('Upper head pushed out along the rod', 'units', 'slides %.1f', np.ptp), ('Battery hand, down is down', 'units', 'moves %.1f', np.ptp))
    x0, x1, top, rh = 110, size[0] - 40, 60, (size[1] - 100) // 4; X = lambda i: x0 + (x1 - x0) * i / n
    d.text((x0, 14), 'Kinetic, the first %.0f s of a shake' % span, font=big, fill=ink)
    for k, (r, (title, unit, txt, fn)) in enumerate(zip(rows, names)):
        y0, y1 = top + rh * k + 46, top + rh * (k + 1) - 14; lo, hi = min(0, min(v.min() for *_, v in r)), max(v.max() for *_, v in r); Y = lambda v: y1 - (y1 - y0) * (v - lo) / (hi - lo)
        d.text((x0, y0 - 38), '%s (%s)' % (title, unit), font=f, fill=ink); x = x0 + 520
        for name, col, v in r:
            t = name + ': ' + txt % fn(v); d.line((x, y0 - 26, x + 34, y0 - 26), fill=col, width=4); d.text((x + 44, y0 - 38), t, font=f, fill=ink); x += 90 + d.textlength(t, font=f)
        step = next(q for q in (0.5, 1, 2, 5, 10, 500, 1000, 2000, 5000) if (hi - lo) / q <= 3.5)
        for g in np.arange(round(np.ceil(lo / step)), hi / step + 1e-6) * step:
            d.line((x0, Y(g), x1, Y(g)), fill=grid); d.text((x0 - 10, Y(g)), '%g' % (g + 0.0), font=f, fill=soft, anchor='rm')
        for name, col, v in r: d.line([(X(i), Y(a)) for i, a in enumerate(v)], fill=col, width=3, joint='curve')
    for q in range(int(span) + 1): d.text((X(q * fps), size[1] - 34), '%d s' % q, font=f, fill=soft, anchor='ma')
    return W


def arc(sh, before, size=(1920, 640)):
    """the way of the grip on the screen, and from the side with the elbow: older clips against these"""
    import smooth
    ink, soft = (236, 236, 232), (165, 165, 160); sets = [('now', smooth.HERE_, (57, 135, 229))]
    if before: sets.insert(0, ('before (%s)' % os.path.basename(os.path.dirname(os.path.normpath(before))), before, (217, 89, 38)))
    W = Image.new('RGB', size, (25, 25, 25)); d = ImageDraw.Draw(W); f, big = [ImageFont.load_default(size=q) for q in (20, 24)]; Q = [(n, c, smooth.play(sh.st, p, ('Shake1',))[0]) for n, p, c in sets]
    q = Q[-1][2]; n = 4 * 60; sh.pose('Shake1', 0.24); W.paste(sh.draw((1000, 562)), (20, 58)); vw, pr = sh.st.camera((1000, 562), sh.a.fov)[:2]; M = np.asarray(pr) @ np.asarray(vw)
    scr = lambda P: [(20 + 500 + 500 * a[0] / a[3], 58 + 281 - 281 * a[1] / a[3]) for a in np.column_stack([P, np.ones(len(P))]) @ M.T]
    for nm, c, k in Q: d.line(scr(k['grip'][:n]), fill=c, width=5, joint='curve')
    d.rectangle((0, 58 + 562, 1030, size[1]), fill=(25, 25, 25)); d.text((20, 16), 'The way of the fist on the screen (first 4 s)', font=big, fill=ink)
    # from the side: straight at the plane in which the forearm turns
    F = q['fore'][:n]; z = np.linalg.svd(F - F.mean(0), full_matrices=False)[2]; a = F.mean(0) - F.mean(0)[2] * np.array([0, 0, 1.0]); a /= np.linalg.norm(a); up = np.array([0, 0, 1.0]); o = q['elbow'][:n].mean(0); k = 18.0
    P = lambda v: [(1790 - k * float((p - o) @ a), 400 - k * float((p - o) @ up)) for p in np.atleast_2d(v)]
    x = 1070; d.text((x, 16), 'From the side of the forearm, with the elbow', font=big, fill=ink)
    for nm, c, g in Q:
        d.line((x, 68, x + 34, 68), fill=c, width=5); e = g['elbow'][:n]; t = '%s: elbow moves %.1f' % (nm, max(np.linalg.norm(e - p, axis=1).max() for p in e[::5])); d.text((x + 44, 56), t, font=f, fill=ink); x += 80 + d.textlength(t, font=f)
        lo, hi = g['grip'][:n, 2].argmin(), g['grip'][:n, 2].argmax()
        for i in (lo, hi): d.line(P(np.array([g['elbow'][i], g['grip'][i]])), fill=tuple(int(v * 0.55) for v in c), width=3)
        d.line(P(g['grip'][:n]), fill=c, width=6, joint='curve'); d.line(P(e), fill=c, width=6)
        for u, v in P(e[[lo, hi]]): d.ellipse((u - 8, v - 8, u + 8, v + 8), fill=c, outline=(25, 25, 25), width=2)
    u, v = P(o)[0]; d.text((u, v - 44), 'elbow', font=f, fill=soft, anchor='ma'); u, v = P(q['grip'][:n].mean(0))[0]; d.text((u - 24, v), 'fist', font=f, fill=soft, anchor='rm')
    return W


def film(sh, out, short=None, fps=60):
    sound = short in ('sound', 'stow'); brief = short == 'stow'; short = short and short != 'sound'; tm = sh.times; loop2 = 4.9333                                       # to the end of the second loop
    if sh.kin: import kinetic; loop2 = sum(kinetic.pacing('Shake' + k)[0] for k in kinetic.LONG['Shake1'][:2]) / 60
    plan = [('Draw', 0, tm['Draw']['length']), ('Shake1', 0, loop2), ('Inspect', 0, tm['Inspect']['length']), ('Stow', 0, tm['Stow']['length'])]
    if short: plan = [('Shake1', loop2 - 2.1, loop2)] + plan[2:]        # the last strokes, the look at the meter, the stow
    size = (1280, 720)
    if sound: extra = score(sh, plan, out + '.wav', brief)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % size, '-r', str(fps), '-i', '-', *(['-i', out + '.wav', '-c:a', 'aac', '-b:a', '256k'] if sound else []), '-threads', '4',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '24' if sound else '18', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    ends = [e for e in tm['Shake1']['strokes'] if e <= loop2 + 1e-6]; pct, needle, vel, prev = 34.0, 34.0, 0.0, None; into = {k: int(next(x for _, x in s.text_keys if x.startswith('BlendIn'))[8:]) / 30 for k, s in sh.seq.items()}
    if sh.wheels:
        for i in range(int(plan[0][1] * fps)): sh.wheels.step(plan[0][0], i / fps, 1 / fps)      # what ran before the film begins
    for clip, a, b in plan:
        n = int(round((b - a) * fps))
        for i in range(n):
            t = a + i / fps
            if clip == 'Shake1': pct = 34.0 + 3.5 / 0.55 * max([0] + [e for e in ends if e <= t])
            for _ in range(4): vel += (260 * (pct - needle) - 14 * vel) / fps / 4; needle += vel / fps / 4
            mix = (prev[0], prev[1], 1 - t / into[clip]) if prev and t < into[clip] and clip != 'Shake1' else None      # the engine's blend, as long as the clip says
            if sh.wheels: sh.turned = sh.wheels.step(clip, t, 1 / fps)
            sh.pose(clip, t, np.clip(needle, 0, 104), mix)
            p.stdin.write(sh.draw(size).tobytes()); time.sleep(float(os.environ.get('JERK_REST', 0)))      # a rest for each frame while a game runs
        prev = (clip, b)
    if sound:
        im = sh.draw(size)
        for text, sec in extra:
            for _ in range(int(round(sec * fps))): p.stdin.write((label(im.copy(), text) if text else im).tobytes())
    p.stdin.close(); print(out, 'ffmpeg', p.wait())
    if sound: os.remove(out + '.wav')


def clips(sh, plan, mix, play):
    """the sounds of the clips one after the other; gives where they end"""
    at = 0.0
    for clip, a, b in plan:
        for t, g in sorted(sh.times[clip]['cues']):
            if a <= t <= b + 1e-6: play.play(mix, at + t - a, g)
        at += b - a
    return at


def score(sh, plan, path, brief=False):
    """the sounds of the film; gives the captions of the ones at its end: (text, seconds)"""
    import sounds
    rest = [('the light: flicker (1 of 3)', 'flicker', 1.2), ('the light: flicker (2 of 3)', 'flicker', 1.2), ('the light: flicker (3 of 3)', 'flicker', 1.2), ('the light: low, 20 %', 'low', 1.5),
            ('the light: empty, goes out', 'dead', 2.0), ('the light: comes back', 'back', 1.5), ('fully charged', 'full', 1.5)][:0 if brief else None]
    total = sum(b - a for _, a, b in plan) + 0.6 + sum(q[2] for q in rest); mix = np.zeros(int((total + 1.5) * sounds.RATE))
    for seed in range(1, 400):                                          # an order in which every variant of the strokes is heard
        play = sounds.Player(seed); mix[:] = 0; at = clips(sh, plan, mix, play)
        if all(len({q[2] for q in play.log if q[1] == g}) in (0, len(sounds.GROUPS[sounds.G[g]][2])) for g in ('heavy', 'light', 'press', 'release') if g != ('light' if not sh.kin else 'release')): break
    at += 0.6
    for i, (_, g, sec) in enumerate(rest): play.play(mix, at + 0.25, g, i if g == 'flicker' else None); at += sec
    for t, g, f in play.log: print('%7.3f  %-11s %s' % (t, g, f))
    k = 0.89 / np.abs(mix).max(); print('louder by %.1f dB than the sound forms' % (20 * np.log10(k))); sounds.wav(path, mix[:int(total * sounds.RATE)], k)
    return [('', 0.6)] + [(q[0], q[2]) for q in rest]


def strip(sh, clip, out, t0=None, t1=None, n=12):
    s = sh.seq[clip]; t0 = 0.0 if t0 is None else t0; t1 = s.stop if t1 is None else t1
    W = Image.new('RGB', (480 * 4, 270 * int(np.ceil(n / 4))))
    for i, t in enumerate(np.linspace(t0, t1, int(n))):
        sh.pose(clip, t); W.paste(label(sh.draw((480, 270), ss=2), '%.3f' % t), (480 * (i % 4), 270 * (i // 4)))
    W.save(out, quality=90); print(out)


def check(sh):
    """hands against what they hold, the Pip-Boy against the battery, the cable against everything: by the real meshes"""
    st = sh.st; skip = ('glass', 'needle', 'weight', 'spring', 'dial', 'lamp', 'cable', 'plug'); lever = '-' if sh.kin else '##JERKLever'
    hands = {}
    for side, prop in (('R', st.props[0]), ('L', st.battery)):
        part = next(p for p in st.parts if {'L': 'lefthand', 'R': 'righthand'}[side] in p.label.lower()); ms = [m for m in part.shapes if m.skin]; dom = []
        for m in ms:
            names = [b.lower() for b in m.skin['bones']]; dom += [names[i] for i in m.skin['idx'][np.arange(len(m.v)), m.skin['wt'].argmax(1)]]
        hands[side] = (pose.PropSolids(st, lever=lever if side == 'R' else '-', skip=skip, prop=prop), part, ms, np.array(dom))
    pb = st.hung[0] if st.hung else None
    body = next(p for p in st.parts if 'upperbody' in p.label.lower())
    cab = sorted((n for n in st.battery.all_nodes() if n.name.lower().startswith('##jerkcable')), key=lambda n: n.name)
    for clip in ('Draw', 'Shake1', 'Inspect', 'Look', 'Stow'):
        s = sh.seq[clip]; T = np.linspace(0, min(s.stop, 9.2), 150 if s.stop < 9.2 else 230); near = {'Upper': 9.0, 'Lower': 9.0}; fore = (99.0, 0); cc = {}; pbn = 9.0; coil = (9.0, 0); top = -9.0
        worst, floats = {'R': (9, 0, ''), 'L': (9, 0, '')}, {'R': 0, 'L': 0}
        for t in T:
            sh.pose(clip, t); skin = {}
            for side, (solid, part, ms, dom) in hands.items():
                v = skin[side] = np.vstack([st.skinned(m, part)[0] for m in ms]); d = solid(v); k = int(d.argmin())
                if d[k] < worst[side][0]: worst[side] = (float(d[k]), t, dom[k])
                floats[side] = max(floats[side], max(d[dom == 'bip01 %s ' % side.lower() + f].min() for f in ('finger12', 'finger22', 'finger32', 'finger42', 'thumb12')))
            for w in near if sh.kin else ():
                lo = 5.849 - 7.952; M = np.linalg.inv(st.node('##JERK%sWeight' % w).world); q = skin['R'] @ M[:3, :3].T + M[:3, 3]; r = np.hypot(q[:, 0], q[:, 1]) < 3.1
                z = q[:, 2] if w == 'Upper' else -q[:, 2]
                if r.any(): near[w] = min(near[w], float((lo - z[r]).min()))
            if sh.kin:                                                  # the hand against the spring's coils; the head's top on the screen
                q = np.vstack([m.v @ m.node.world[:3, :3].T + m.node.world[:3, 3] for m in st.props[0].shapes if 'spring' in m.name.lower()]); coil = min(coil, (float(cKDTree(q).query(skin['R'])[0].min()), round(float(t), 2)))
                q = np.vstack([m.v @ m.node.world[:3, :3].T + m.node.world[:3, 3] for m in st.props[0].shapes if m.name.startswith('JERKLowerWeight')]); a, b = [st.node('Bip01 R ' + k).world[:3, 3] for k in ('Forearm', 'Hand')]
                v = np.vstack([st.skinned(m, body)[0] for m in body.shapes if m.skin]); u = (v - a) @ (b - a) / ((b - a) @ (b - a)); v = v[(u > 0) & (np.linalg.norm(v - a - u[:, None] * (b - a), axis=1) < 4)]
                if len(v): fore = min(fore, (float(cKDTree(v).query(q)[0].min()), round(float(t), 2)))
                m = next(m for m in st.props[0].shapes if m.name == 'JERKUpperWeightMesh'); vw, pr = st.camera((1280, 720), sh.a.fov)[:2]
                q = np.column_stack([m.v @ m.node.world[:3, :3].T + m.node.world[:3, 3], np.ones(len(m.v))]) @ np.asarray(vw).T @ np.asarray(pr).T; top = max(top, float((q[:, 1] / q[:, 3]).max()))
            pv = None
            if pb is not None:
                pv = np.vstack([m.v[::3] @ m.node.world[:3, :3].T + m.node.world[:3, 3] for m in pb.shapes if not any(k in m.name.lower() for k in fp.SKIP)])
                pbn = min(pbn, float(hands['L'][0](pv).min()))
            # the cable's middle line, without its first and last pieces, to the nearest vertex of each thing
            P = np.array([n.world[:3, 3] + f * n.world[:3, 2] for n in cab[2:-2] for f in (-0.9, -0.45, 0, 0.45, 0.9)])
            things = dict(skin, arms=np.vstack([st.skinned(m, body)[0] for m in body.shapes if m.skin]), generator=np.vstack([m.v @ m.node.world[:3, :3].T + m.node.world[:3, 3] for m in st.props[0].shapes]),
                          battery=np.vstack([m.v @ m.node.world[:3, :3].T + m.node.world[:3, 3] for m in st.battery.shapes if 'battery' in m.name.lower()]))
            if pv is not None: things['Pip-Boy'] = pv
            for k, v in things.items(): cc[k] = min(cc.get(k, (99, 0)), (float(cKDTree(v).query(P)[0].min()) - 0.24, round(float(t), 2)))
        for side in 'RL': print('%-8s %s hand deepest %.2f at %.2f s (%s); farthest finger tip %.2f' % (clip, side, -worst[side][0], *worst[side][1:], floats[side]))
        print('         room to the upper / lower weight %.2f / %.2f%s' % (near['Upper'], near['Lower'], '; Pip-Boy to battery %.2f' % pbn if pb is not None else ''))
        if sh.kin: print('         lower weight to the forearm %.2f at %.2f' % fore)
        if sh.kin: print('         hand to the coils %.2f at %.2f; the head\'s top at %.0f %% of the screen height' % (*coil, 50 + 50 * top))
        print('         cable to: ' + ', '.join('%s %.2f at %.2f' % (k, *v) for k, v in cc.items()))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('what'); ap.add_argument('rest', nargs='*')
    ap.add_argument('--glove', action='store_true'); ap.add_argument('--device', default='Kinetic')
    ap.add_argument('--before', help='older Kinetic KF files for the plot'); ap.add_argument('--skeleton'); ap.add_argument('--fov', type=float, default=80.0)
    a = ap.parse_args(); sh = Show(a)
    if a.what == 'sheet': sheet(sh, a.rest[0])
    elif a.what == 'film': film(sh, *a.rest[:2])
    elif a.what == 'strip': strip(sh, a.rest[0], a.rest[1], *[float(x) for x in a.rest[2:]])
    elif a.what == 'check': check(sh)


if __name__ == '__main__':
    main()
