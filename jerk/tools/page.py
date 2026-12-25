#!/usr/bin/env python3
"""The pictures of the Nexus page, 1920x1080: page.py OUTDIR  ->  jerk-page-1.jpg ... jerk-page-4.jpg
Drawn from the mod's own files on the preview stage. The arms are the player's from the game's files, seen like in a screenshot."""
import os, sys, types
import numpy as np
from PIL import Image, ImageFilter
import common, preview

SIZE = (1920, 1080)
LIGHTS = dict(key_dir=(-0.55, 0.75, 0.55), key_col=(1.35, 1.20, 1.00), fill_dir=(0.8, 0.0, 0.45), fill_col=(0.20, 0.25, 0.33),
              rim_dir=(0.35, 0.55, -1.0), rim_col=(1.3, 1.2, 1.05), amb=(0.13, 0.13, 0.15))


def show(device):
    return preview.Show(types.SimpleNamespace(device=device, glove=False, skeleton=None, fov=80, before=None))


def finish(im, spot=(0.5, 0.5), wide=0.75, out=None):
    """over a dark ground with a pool of light behind the subject; the light on the subject falls off to the edges as well"""
    W, H = SIZE; y, x = np.mgrid[0:H, 0:W]; r = np.hypot((x / W - spot[0]) * 1.25, (y / H - spot[1]) * 0.95) / wide
    pool = np.exp(-(r ** 2) * 2.2)[..., None]; noise = np.random.default_rng(1).normal(0, 0.0035, (H, W, 1))
    ground = np.array([0.022, 0.024, 0.028]) + pool * np.array([0.150, 0.138, 0.122]) + noise
    a = np.asarray(im, float) / 255; c, al = a[..., :3], a[..., 3:]
    c = c * (0.62 + 0.55 * np.clip(pool * 1.25, 0, 1)); c = np.clip(c, 0, 1); c = c * c * (3 - 2 * c) * 0.45 + c * 0.55      # a little contrast
    soft = np.asarray(Image.fromarray((al[..., 0] * 255).astype('u1')).filter(ImageFilter.GaussianBlur(38)), float)[..., None] / 255
    o = ground * (1 - 0.45 * soft) * (1 - al) + c * al
    q = Image.fromarray((np.clip(o, 0, 1) * 255 + 0.5).astype('u1')); q.save(out, quality=94, subsampling=0); print(out, os.path.getsize(out))


def draw(sh, geo, cam, ss=2):
    import gl
    if sh.rd is None: sh.rd = gl.Renderer(sh.st.src)
    return sh.rd.draw(geo, *cam, SIZE, ss=ss, bg=(24, 23, 22, 0), lights=LIGHTS)


def geometry(sh, arms=True): return [g for g in sh.st.geometry(arms=arms) if sh.lamp or g['name'] != 'JERKLampRedMesh']


def down(sh, fov, deg):
    """the player's view, the head bowed by some degrees"""
    v, p = sh.st.camera(SIZE, fov); a = np.radians(deg); R = np.eye(4); R[1:3, 1:3] = [[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]
    return R @ v, p


def main(out):
    import gl
    os.makedirs(out, exist_ok=True); p = lambda k: os.path.join(out, 'jerk-page-%d.jpg' % k); k, s = show('Kinetic'), show('Squeeze')
    s.rd = k.rd = gl.Renderer(k.st.src)                                 # one context for both
    k.pose('Shake1', k.times['Shake1']['strokes'][0] - 0.20, 64); finish(draw(k, geometry(k), down(k, 66, 0)), (0.5, 0.5), 0.95, p(1))
    s.pose('Shake1', s.times['Shake1']['strokes'][1] - 0.10, 64); finish(draw(s, geometry(s), down(s, 60, 7.5)), (0.5, 0.55), 0.95, p(2))
    # the meter at a low charge: straight at the dial, a little from the side
    s.pose('Inspect', 0.9, 9); M = s.st.node('##JERKNeedle').world; R, c = M[:3, :3], M[:3, 3]; B = s.st.node('JERKBody').world[:3, :3]
    eye = c + B @ np.array([4.0, -18, 3.5]); finish(draw(s, geometry(s), (gl.look_at(eye, c + B @ np.array([1.9, 0, -1.5]), B[:, 2]), gl.perspective(26, 16 / 9, 13, 300))), (0.5, 0.5), 0.80, p(3))
    # both devices, without hands, battery and cable
    both = []
    for sh, x, y, turn, bow, lean in ((k, -4.6, 0, 0, 30, -14), (s, 6.6, -5, -22, 6, 4)):
        sh.pose('Shake1', 0.0, 70); W = np.linalg.inv(sh.st.node('JERKBody').world); t = np.radians(turn)
        Z = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1.0]]); f, l = np.radians(bow), np.radians(lean)
        Z = np.array([[np.cos(l), 0, np.sin(l)], [0, 1, 0], [-np.sin(l), 0, np.cos(l)]]) @ np.array([[1, 0, 0], [0, np.cos(f), -np.sin(f)], [0, np.sin(f), np.cos(f)]]) @ Z; T = Z @ W[:3, :3]
        for g in geometry(sh, arms=False):
            if 'battery' in g['model'].lower() or 'cable' in g['name'].lower(): continue
            g = dict(g); g['v'] = g['v'] @ T.T + Z @ W[:3, 3] + np.array([x, y, 0])
            for q in ('n', 'tan', 'bit'): g[q] = None if g[q] is None else g[q] @ T.T
            both.append(g)
    v = np.vstack([g['v'] for g in both]); lo, hi = v.min(0), v.max(0); print('both', lo.round(1), hi.round(1)); c = (lo + hi) / 2
    finish(draw(k, both, (gl.look_at(c + np.array([0, -47, 5.0]), c, np.array([0, 0, 1.0])), gl.perspective(26, 16 / 9, 1, 300))), (0.5, 0.5), 0.85, p(4))


if __name__ == '__main__': main(sys.argv[1])
