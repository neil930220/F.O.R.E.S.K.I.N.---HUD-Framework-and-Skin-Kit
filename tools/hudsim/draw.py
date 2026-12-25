"""Draws the tiles of a Sim the way the game does: sorted by depth, straight-alpha bilinear sampling, colours multiplied.

    img = Draw(sim).frame(backdrop)          backdrop: a H x W x 3 uint8 picture, the size of the screen (16:9)"""
import math
import os
import struct

import numpy as np
from PIL import Image

from gek import GekError
from sim import H_UNITS

# A text tile's first line starts this many font units above the tile's y. Measured on in-game shots for the Bender fonts
# (docs/NOTES.md 2026-12-12: capitals' top = Y - 1 - 0.13 x Size); a font with other tallest letters may differ.
TEXT_TOP = -6.0


def load_dds(path):
    raw = open(path, 'rb').read()
    if raw[84:88] in (b'DXT5', b'DXT1', b'DXT3') or raw[:4] == b'DDS ':
        return np.asarray(Image.open(path).convert('RGBA'))
    raise GekError('not a .dds: ' + path)


class Draw:
    def __init__(self, sim, h=1440):
        self.s = sim
        self.k = h / H_UNITS
        self.h = h
        self.tex = {}
        self.ftex = {}
        self.quads = 0

    def texture(self, name):
        if name not in self.tex:
            p = self.s.find('textures/' + name)
            if not p:
                self.s.missing.add(name)
                self.tex[name] = None
            else:
                a = load_dds(p)
                self.tex[name] = Image.fromarray(a, 'RGBA').convert('RGBA')
                self.tex[name] = Image.merge('CMYK', self.tex[name].split())      # four plain channels: no premultiplying
        return self.tex[name]

    # ---- one quad
    def quad(self, tex, src, x, y, w, h, rgb, alpha, clip=None, rot=None):
        """the part src = (u0, v0, u1, v1) (texture pixels) on the rectangle x, y, w, h (screen pixels, floats);
        rot = (angle counter-clockwise, pivot x, pivot y on the screen)"""
        if w <= 0 or h <= 0 or alpha <= 0 or tex is None:
            return
        H, W = self.img.shape[:2]
        su, sv = (src[2] - src[0]) / w, (src[3] - src[1]) / h
        if rot is None:
            X0, Y0 = max(0, math.floor(x)), max(0, math.floor(y))
            X1, Y1 = min(W, math.ceil(x + w)), min(H, math.ceil(y + h))
            m = (su, 0, src[0] + (X0 - x) * su, 0, sv, src[1] + (Y0 - y) * sv)
        else:
            a, px, py = rot
            c, s = math.cos(a), math.sin(a)
            pts = [((qx - px) * c + (qy - py) * s + px, -(qx - px) * s + (qy - py) * c + py) for qx, qy in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))]
            X0, Y0 = max(0, math.floor(min(p[0] for p in pts))), max(0, math.floor(min(p[1] for p in pts)))
            X1, Y1 = min(W, math.ceil(max(p[0] for p in pts))), min(H, math.ceil(max(p[1] for p in pts)))
            # the way back: screen -> tile -> texture
            ox, oy = X0 - px, Y0 - py
            m = (c * su, -s * su, src[0] + (ox * c - oy * s + px - x) * su, s * sv, c * sv, src[1] + (ox * s + oy * c + py - y) * sv)
        if clip:
            cx0, cy0, cx1, cy1 = clip
            nx0, ny0 = max(X0, math.floor(cx0 + 0.5)), max(Y0, math.floor(cy0 + 0.5))
            nx1, ny1 = min(X1, math.floor(cx1 + 0.5)), min(Y1, math.floor(cy1 + 0.5))
            m = (m[0], m[1], m[2] + (nx0 - X0) * m[0] + (ny0 - Y0) * m[1], m[3], m[4], m[5] + (nx0 - X0) * m[3] + (ny0 - Y0) * m[4])
            X0, Y0, X1, Y1 = nx0, ny0, nx1, ny1
        if X1 <= X0 or Y1 <= Y0:
            return
        self.quads += 1
        n = (X1 - X0, Y1 - Y0)
        # clamp at the texture's edge like the game: a rim of the edge pixels round the part that is read
        a = np.asarray(tex.transform(n, Image.AFFINE, m, Image.BILINEAR)) if self.inside(m, n, tex.size) else self.clamped(tex, m, n)
        # what of each screen pixel's middle lies on the tile
        if rot is None:
            xs, ys = np.arange(X0, X1) + 0.5, np.arange(Y0, Y1) + 0.5
            cov = ((ys >= y) & (ys < y + h))[:, None] & ((xs >= x) & (xs < x + w))[None, :]
        else:
            xs, ys = np.meshgrid(np.arange(X0, X1) + 0.5 - rot[1], np.arange(Y0, Y1) + 0.5 - rot[2])
            tx, ty = xs * c - ys * s + rot[1], xs * s + ys * c + rot[2]
            cov = (tx >= x) & (tx < x + w) & (ty >= y) & (ty < y + h)
        al = a[..., 3].astype(np.float32) * (min(255.0, alpha) / 65025.0) * cov
        d = self.img[Y0:Y1, X0:X1]
        col = a[..., :3].astype(np.float32) * (np.array(rgb, np.float32) / 255.0)
        d += (np.minimum(col, 255) - d) * al[..., None]

    @staticmethod
    def inside(m, n, size):
        for X in (0.5, n[0] - 0.5):
            for Y in (0.5, n[1] - 0.5):
                u, v = m[0] * X + m[1] * Y + m[2], m[3] * X + m[4] * Y + m[5]
                if not (0.5 <= u <= size[0] - 0.5 and 0.5 <= v <= size[1] - 0.5):
                    return False
        return True

    @staticmethod
    def clamped(tex, m, n):
        t = np.asarray(tex)
        X, Y = np.meshgrid(np.arange(n[0]) + 0.5, np.arange(n[1]) + 0.5)
        u = np.clip(m[0] * X + m[1] * Y + m[2] - 0.5, 0, t.shape[1] - 1)
        v = np.clip(m[3] * X + m[4] * Y + m[5] - 0.5, 0, t.shape[0] - 1)
        u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int)
        u1, v1 = np.minimum(u0 + 1, t.shape[1] - 1), np.minimum(v0 + 1, t.shape[0] - 1)
        fu, fv = (u - u0)[..., None], (v - v0)[..., None]
        t = t.astype(np.float32)
        return (t[v0, u0] * (1 - fu) + t[v0, u1] * fu) * (1 - fv) + (t[v1, u0] * (1 - fu) + t[v1, u1] * fu) * fv

    # ---- the tree
    def collect(self):
        s, out = self.s, []

        def num(t, k, d=0.0):
            v = s.val(t, k, d)
            return v if v.__class__ is float or v.__class__ is int else 0.0

        def walk(t, ox, oy, od, clip):
            if num(t, 'visible', 1.0) == 0:
                return
            x, y, d = ox + num(t, 'x'), oy + num(t, 'y'), od + num(t, 'depth')
            if t.tag in ('image', 'text'):
                c = clip if num(t, 'clips') else None
                out.append((d, t.order, t, x, y, c))
            elif num(t, 'clipwindow'):
                clip = (x, y, x + num(t, 'width'), y + num(t, 'height'))
            for q in t.kids:
                walk(q, x, y, d, clip)
        for q in s.root.kids:
            walk(q, 0.0, 0.0, 0.0, None)
        out.sort(key=lambda e: (e[0], e[1]))
        return out, num

    def frame(self, back, only=None):
        self.img = np.array(back, np.float32)
        s, k = self.s, self.k
        out, num = self.collect()
        for d, _, t, x, y, clip in out:
            a = num(t, 'alpha', 255.0)
            if a <= 0:
                continue
            if only and not only(t):
                continue
            rgb = [num(t, c, 255.0) for c in ('red', 'green', 'blue')]
            cl = tuple(v * k for v in clip) if clip else None
            ra = num(t, 'rotateangle')
            rot = (ra, (x + num(t, 'rotateaxisx')) * k, (y + num(t, 'rotateaxisy')) * k) if ra else None
            if t.tag == 'image':
                fn = s.val(t, 'filename', '')
                if not fn:
                    continue
                tex = self.texture(fn)
                if tex is None:
                    continue
                w, h = num(t, 'width'), num(t, 'height')
                z = num(t, 'zoom', 100.0)
                if z < 0:
                    src = (0, 0, tex.size[0], tex.size[1])
                else:
                    z /= 100.0
                    if z <= 0:
                        continue
                    if not w:
                        w, h = tex.size[0] * z, tex.size[1] * z
                    cx, cy = num(t, 'cropx') / z, num(t, 'cropy') / z
                    src = (cx, cy, cx + w / z, cy + h / z)
                self.quad(tex, src, x * k, y * k, w * k, h * k, rgb, a, cl, rot)
            else:
                self.text(t, x, y, rgb, a, num, rot, cl)
        return self.img.clip(0, 255).round().astype(np.uint8)

    def fonttex(self, n):
        if n not in self.ftex:
            f = self.s.font(n)
            self.ftex[n] = None if f is None else Image.frombuffer('RGBA', (f.tw, f.th), f.tex, 'raw', 'RGBA', 0, 1)
            if f is not None:
                self.ftex[n] = Image.merge('CMYK', self.ftex[n].split())
        return self.ftex[n]

    def text(self, t, x, y, rgb, a, num, rot, clip=None):
        s, k = self.s, self.k
        n = int(num(t, 'font', 1.0))
        f, tex = s.font(n), self.fonttex(n)
        if f is None:
            return
        z = num(t, 'zoom', 100.0) / 100.0
        j = int(num(t, 'justify', 1.0))
        for i, v in enumerate(s.lines(t)):
            if not v.strip():
                continue
            w = f.width(v) * z
            px = x - (w / 2 if j == 2 else w if j == 4 else 0)
            top = y + (TEXT_TOP + i * f.line) * z
            for c in v.encode('cp1252', 'replace'):
                g = f.g[c]
                if g[9] > 0 and g[10] > 0:
                    src = (g[1] * f.tw, g[2] * f.th, g[7] * f.tw, g[8] * f.th)
                    self.quad(tex, src, (px + g[11] * z) * k, (top + (f.asc - g[13]) * z) * k, g[9] * z * k, g[10] * z * k, rgb, a, clip, rot)
                px += f.adv[c] * z
