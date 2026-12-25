"""Everything that glows on a tube: seven-segment digits, the pulse, the little patient, static, the needle.

White with the brightness in the alpha, so the skin gives it the phosphor colour.

    python phosphor.py <out dir>"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

from layout import *        # noqa

SS = 8
FONTS = os.environ.get('CRT_FONTS', '/tmp/crt/fonts')


def white(a):
    """alpha 0 .. 1 at the final size -> a white picture"""
    a = np.clip(a, 0, 1)
    return Image.fromarray(np.dstack([np.full(a.shape + (3,), 255.0), a * 255]).round().astype('uint8'), 'RGBA')


def down(a, k=SS):
    h, w = a.shape
    return a.reshape(h // k, k, w // k, k).mean((1, 3))


# ---------------------------------------------------------------------------------------------- seven segments
SEG = {0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg', 10: '', 11: 'g'}


def seven(n, w, h, dw, dh, t, slant=0.09, ghost=0.075, glow=0.55, gr=None):
    """digit n on a w x h cell; the digit itself is dw x dh, its segments t thick. 10 = nothing lit, 11 = a dash"""
    W, H = w * SS, h * SS
    x0, y0 = (w - dw) / 2, (h - dh) / 2
    x1, y1, ym = x0 + dw, y0 + dh, h / 2
    g = t * 0.13 + 0.25                       # gap between segments
    q = t / 2

    def hor(y, a, b):
        return [(a + g, y), (a + g + q, y - q), (b - g - q, y - q), (b - g, y), (b - g - q, y + q), (a + g + q, y + q)]

    def ver(x, a, b):
        return [(x, a + g), (x + q, a + g + q), (x + q, b - g - q), (x, b - g), (x - q, b - g - q), (x - q, a + g + q)]
    l, r, tp, bt = x0 + q, x1 - q, y0 + q, y1 - q
    P = dict(a=hor(tp, l, r), g=hor(ym, l, r), d=hor(bt, l, r), f=ver(l, tp, ym), b=ver(r, tp, ym), e=ver(l, ym, bt), c=ver(r, ym, bt))

    def draw(which):
        im = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(im)
        for s in which:
            d.polygon([((x + (h / 2 - y) * slant) * SS, y * SS) for x, y in P[s]], fill=255)
        return np.asarray(im).astype(float) / 255
    lit = draw(SEG[n])
    all_ = draw('abcdefg')
    gr = gr or t * 0.9
    out = np.maximum(all_ * ghost, lit)
    halo = ndi.gaussian_filter(lit, gr * SS) * glow + ndi.gaussian_filter(lit, gr * 0.4 * SS) * 0.30
    # the light is gone at the border of the cell, so neighbours show no edge
    e = np.minimum.outer(np.minimum(np.arange(H), np.arange(H)[::-1]), np.minimum(np.arange(W), np.arange(W)[::-1])) / (t * 0.75 * SS)
    halo = np.clip(halo, 0, 1) * np.clip(e, 0, 1) ** 1.2
    return white(down(1 - (1 - out) * (1 - halo)))


def digits():
    out = {}
    for i in range(12):
        out['d_clock_%d' % i] = seven(i, C_DIG[2], C_DIG[3], 24, 40, 5.0)
        out['d_clip_%d' % i] = seven(i, A_CLIP[2], A_CLIP[3], 20, 37, 4.6)
        out['d_res_%d' % i] = seven(i, A_RES[2], A_RES[3], 9.6, 18, 2.5, ghost=0.06, gr=1.8)
    # the colon of the clock and the bar between clip and reserve
    for name, w, h, dots in (('colon', C_COLON, C_DIG[3], [(9.2, 16.5), (7.0, 31.5)]),):
        im = Image.new('L', (w * SS, h * SS), 0)
        d = ImageDraw.Draw(im)
        for x, y in dots:
            d.rounded_rectangle(((x - 2.5) * SS, (y - 2.5) * SS, (x + 2.5) * SS, (y + 2.5) * SS), 1.2 * SS, fill=255)
        a = np.asarray(im).astype(float) / 255
        out[name] = white(down(np.maximum(a, np.clip(ndi.gaussian_filter(a, 4.0 * SS) * 0.7 + ndi.gaussian_filter(a, 1.6 * SS) * 0.3, 0, 1))))
    return out


# ------------------------------------------------------------------------------------------------------- the pulse
ECG = (226, 40)


def ecg():
    """five traces: well, strained, bad, dying, gone. The beat sits where the script lets the heart jump: at the
    middle of every n-th part of the width (n = 2, 3, 4, 5)."""
    w, h = ECG
    out = {}
    for lv in range(5):
        r = np.random.default_rng(20 + lv)
        k = SS
        X = np.arange(w * k) / k
        y = np.zeros_like(X)
        if lv < 4:
            n = (2, 3, 4, 5)[lv]
            amp = (15.0, 15.0, 13.0, 8.0)[lv]
            for i in range(n):
                c = (i + 0.5) * w / n
                s = (1.0, 0.86, 0.72, 0.62)[lv]
                a = amp * (1 + (0, 0.08, 0.20, 0.35)[lv] * r.normal())
                d = (X - c) / s
                if lv == 3 and i % 2:                     # every other beat is an odd one
                    y += a * (0.9 * np.exp(-((d - 1) / 5.5) ** 2) - 0.7 * np.exp(-((d - 12) / 6) ** 2))
                    continue
                y += a * (0.13 * np.exp(-((d + 17) / 4.6) ** 2) - 0.16 * np.exp(-((d + 4.2) / 1.5) ** 2) + 1.0 * np.exp(-(d / 1.9) ** 2)
                          - 0.34 * np.exp(-((d - 4.2) / 1.8) ** 2) + 0.24 * np.exp(-((d - 20) / 7.0) ** 2))
            y += ndi.gaussian_filter1d(r.normal(0, 1, len(X)), 1.3 * k) * (0.8, 1.2, 2.0, 2.6)[lv]
        else:
            y += ndi.gaussian_filter1d(r.normal(0, 1, len(X)), 5 * k) * 0.8
        yy = h * 0.62 - y
        im = Image.new('L', (w * k, h * k), 0)
        ImageDraw.Draw(im).line([(a * k, b * k) for a, b in zip(X[::2], yy[::2])], fill=255, width=int(1.5 * k), joint='curve')
        a = np.asarray(im).astype(float) / 255
        a = np.maximum(a, np.clip(ndi.gaussian_filter(a, 2.4 * k) * 0.95, 0, 0.6))
        out['ecg_%d' % lv] = white(down(a))
    # the sweep: a dot with a dark gap behind it, black and white in one picture
    sw, sh = 46, h
    u = (np.arange(sw) + 0.5)
    gap = np.where(u < 5, 0, np.clip(1 - (u - 5) / (sw - 5), 0, 1)) ** 0.8
    gap = np.where(u < 5, np.clip((u - 3.5) / 1.5, 0, 1), gap)
    im = np.zeros((sh, sw, 4))
    v = np.arange(sh) + 0.5
    im[..., 3] = gap[None, :] * 245 * np.clip(np.minimum(v, sh - v) / 6, 0, 1)[:, None]
    out['sweep'] = Image.fromarray(im.round().astype('uint8'), 'RGBA')
    return out


# --------------------------------------------------------------------------------------------------- the little patient
FIG = (44, 68)


def limbs():
    """six parts of a plain mannequin on one 44 x 68 canvas"""
    w, h = FIG
    k = SS

    def part(fn):
        im = Image.new('L', (w * k, h * k), 0)
        fn(ImageDraw.Draw(im))
        a = np.asarray(im).astype(float) / 255
        a = ndi.gaussian_filter(a, 0.35 * k)
        a = np.clip((a - 0.35) / 0.3, 0, 1)
        core = ndi.gaussian_filter(a, 1.1 * k)
        body = a * (0.55 + 0.45 * np.clip(1.6 - 1.5 * core, 0, 1))       # brighter at the rim, like a scan
        return white(np.maximum(down(body), down(np.clip(ndi.gaussian_filter(a, 1.6 * k) * 0.5, 0, 1)) * 0.6))

    def cap(d, x0, y0, x1, y1, r0, r1):
        n = 26
        for i in range(n + 1):
            t = i / n
            x, y, r = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r0 + (r1 - r0) * t
            d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=255)

    def head(d):
        d.ellipse((17.6 * k, 2.6 * k, 26.4 * k, 13.6 * k), fill=255)
        d.rectangle((20.2 * k, 12.4 * k, 23.8 * k, 14.8 * k), fill=255)

    def torso(d):
        d.polygon([(x * k, y * k) for x, y in ((14.8, 16.6), (29.2, 16.6), (28.2, 27), (27.0, 31), (28.6, 37.2), (15.4, 37.2), (17.0, 31), (15.8, 27))], fill=255)

    def arm(s):
        def f(d):
            c = 22
            cap(d, c + s * 9.6, 18.8, c + s * 11.4, 27.0, 2.3, 1.9)
            cap(d, c + s * 11.4, 27.0, c + s * 13.4, 37.0, 1.9, 1.5)
        return f

    def leg(s):
        def f(d):
            c = 22
            cap(d, c + s * 3.9, 40.4, c + s * 4.4, 51.0, 2.9, 2.2)
            cap(d, c + s * 4.4, 51.0, c + s * 4.8, 62.6, 2.2, 1.6)
            cap(d, c + s * 4.8, 63.4, c + s * 7.0, 64.6, 1.5, 1.3)
        return f
    # his left is on the right side of the picture
    P = dict(head=head, torso=torso, larm=arm(1), rarm=arm(-1), lleg=leg(1), rleg=leg(-1))
    return {'limb_' + n: part(f) for n, f in P.items()}


# --------------------------------------------------------------------------------------------------------- static
def static(w, h, px, n, seed, word=None):
    out = []
    r = np.random.default_rng(seed)
    gw, gh = math.ceil(w / px), math.ceil(h / px)
    for i in range(n):
        a = r.random((gh, gw)) ** 2.0
        a = np.maximum(a * 0.95, ndi.uniform_filter1d(r.random((gh, gw)), 5, axis=1) * 0.55)
        bar = (np.arange(gh) - (i + 0.5) * gh / n) / (gh * 0.10)
        a *= (0.62 + 0.5 * np.exp(-bar ** 2))[:, None]
        a = np.repeat(np.repeat(a, px, 0), px, 1)[:h, :w]
        out.append(white(a))
    return out


def no_signal():
    """the words over the static, on a dark band"""
    w, h = 134, 134
    k = 1
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(os.path.join(FONTS, 'vt323-400.ttf'), 26)
    d.text((w / 2, h / 2 - 9), 'NO', font=f, fill=255, anchor='mm')
    d.text((w / 2, h / 2 + 11), 'SIGNAL', font=f, fill=255, anchor='mm')
    a = np.asarray(im).astype(float) / 255
    glow = np.clip(ndi.gaussian_filter(a, 3) * 0.9, 0, 0.7)
    lit = np.maximum(a, glow)
    band = np.zeros((h, w))
    band[36:97, 18:116] = 0.80
    band = ndi.gaussian_filter(band, 2.0)
    A = 1 - (1 - lit) * (1 - band)
    rgb = np.where(A[..., None] > 0.003, 255 * lit[..., None] / np.maximum(A[..., None], 0.003), 0) * np.ones(3)
    return Image.fromarray(np.dstack([rgb, A * 255]).clip(0, 255).round().astype('uint8'), 'RGBA')


LOAD = (64, 16)


def loads():
    """the kind of load as a small word, at the right end of its picture (ammo.py: which word for which ammo)"""
    from ammo import TAGS
    w, h = LOAD
    out = []
    f = ImageFont.truetype(os.path.join(FONTS, 'vt323-400.ttf'), 18)
    for t in TAGS:
        im = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = 'L'
        d.text((w - 2, h - 3), t, font=f, fill=255, anchor='rs')
        a = np.asarray(im).astype(float) / 255
        out.append(white(np.maximum(a, np.clip(ndi.gaussian_filter(a, 1.6) * 0.8, 0, 0.45))))
    return out


def needle(size=88, length=36.0, tail=5.0):
    """a needle that turns about the middle of its square picture"""
    k = SS
    c = size / 2
    im = Image.new('L', (size * k, size * k), 0)
    d = ImageDraw.Draw(im)
    d.polygon([((c - 1.15) * k, (c + tail) * k), ((c + 1.15) * k, (c + tail) * k), ((c + 0.42) * k, (c - length) * k), ((c - 0.42) * k, (c - length) * k)], fill=255)
    a = down(np.asarray(im).astype(float) / 255)
    return white(np.clip(a * 1.25, 0, 1))


def meniscus():
    """the bright rim of the liquid in a tube, 18 x 6"""
    w, h = 18, 6
    yy, xx = np.mgrid[0:h * SS, 0:w * SS].astype(float) / SS
    q = np.hypot((xx - 9) / 7.6, (yy - 3) / 2.1)
    rim = np.exp(-((q - 0.88) / 0.17) ** 2)
    top = (q < 0.9) * 0.40
    return white(down(np.clip(rim + top, 0, 1)))


def visor():
    """power armour: what the camera in the helmet sees round the face"""
    w, h = 134, 134
    k = 4
    yy, xx = np.mgrid[0:h * k, 0:w * k].astype(float) / k
    u, v = (xx - w / 2) / (w / 2), (yy - h * 0.50) / (h / 2)
    # the opening: a wide rounded shape with a bridge at the bottom
    d = (np.abs(u / 0.90) ** 3.4 + np.abs((v - 0.02) / 0.80) ** 3.0) ** (1 / 3.2) - 1
    nose = np.exp(-(u / 0.24) ** 2) * np.clip((v - 0.42) / 0.4, 0, 1) * 0.34
    d = d + nose
    a = np.clip(d * 26 + 0.5, 0, 1)
    shade = np.clip(1 - np.clip(-d, 0, 1) / 0.20, 0, 1) ** 2 * 0.55 * (1 - a)
    lit = np.exp(-((d - 0.045) / 0.020) ** 2) * np.clip(0.25 - 0.9 * v - 0.5 * u, 0, 1)
    rgb = np.array([22, 20, 18.])[None, None, :] * (1 + 0.4 * np.clip(-v - u, -1, 1))[..., None] + lit[..., None] * np.array([110, 98, 78.])
    A = 1 - (1 - a) * (1 - shade)
    out = np.dstack([rgb * A[..., None], A[..., None] * 255]).reshape(h, k, w, k, 4).mean((1, 3))
    al = out[..., 3:] / 255
    rgb = np.where(al > 0.004, out[..., :3] / np.maximum(al, 0.004), 0)
    im = Image.fromarray(np.dstack([rgb, out[..., 3:]]).clip(0, 255).round().astype('uint8'), 'RGBA')
    return im


def dot(n=24):
    yy, xx = np.mgrid[0:n, 0:n] + 0.5 - n / 2
    q = np.hypot(xx, yy) / (n / 2)
    return white(np.clip(np.exp(-(q / 0.42) ** 2) - 0.004, 0, 1))


def build(out):
    os.makedirs(out, exist_ok=True)
    P = {}
    P.update(digits())
    P.update(ecg())
    P.update(limbs())
    for i, s in enumerate(static(134, 134, 3, 4, 5)):
        P['static_%d' % i] = s
    P['nosignal'] = no_signal()
    for i, s in enumerate(loads()):
        P['load_%d' % i] = s
    P['needle'] = needle()
    P['meniscus'] = meniscus()
    P['visor'] = visor()
    P['dot'] = dot()
    for n, im in P.items():
        im.save(os.path.join(out, n + '.png'))
    return P


if __name__ == '__main__':
    build(sys.argv[1])
