"""Makes the pictures of the Outlaw skin.      python art.py <mod folder> [group ...]

groups: box cores bars map cards prompt place sneak enemy misc"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import dds
import icons
from ink import *        # noqa
from layout import *     # noqa


def notched(x, y, w, h, r):
    """a rectangle whose corners are bitten off by quarter circles"""
    return ('M%g %g L%g %g A%g %g 0 0 0 %g %g L%g %g A%g %g 0 0 0 %g %g L%g %g A%g %g 0 0 0 %g %g L%g %g A%g %g 0 0 0 %g %g Z' % (
        x + r, y, x + w - r, y, r, r, x + w, y + r, x + w, y + h - r, r, r, x + w - r, y + h, x + r, y + h, r, r, x, y + h - r, x, y + r, r, r, x + r, y))


def line(d, w):
    return '<path d="%s" fill="none" stroke="#fff" stroke-width="%g"/>' % (d, w)


def dark_ground(cov, seed, top=0.80, grain=0.05, tone=14):
    """black lacquer with a little grain, a touch lighter towards the lower right"""
    h, w = cov.shape
    yy, xx = np.mgrid[0:h, 0:w] / max(h, w)
    n = noise(h, w, w / 7, seed, 4)
    al = cov * np.clip(top - 0.10 * (xx + yy - 0.8) + grain * n, 0, 1)
    rgb = np.clip(tone + 5 * n, 0, 60)[..., None] * np.array([1.0, 0.97, 0.92])
    return np.dstack([rgb, al * 255]).astype(np.float32)


def box_pic(size, r, seed, lw=1.7, top=0.80, frame=True, inset=0.0):
    """notched box with 4 px of shadow round it"""
    P = size + 8
    d = notched(4 + inset, 4 + inset, size - 2 * inset, size - 2 * inset, r)
    cov = svg('<path d="%s"/>' % d, P, P)
    sh = shade(cov, 2.2 * SS, 0.55)
    im = over(flat(sh, (0, 0, 0)), dark_ground(cov, seed, top))
    if frame:
        a = worn(svg(line(d, lw), P, P), seed + 5, 0.55)
        thin = worn(svg(line(notched(7 + inset, 7 + inset, size - 6 - 2 * inset, size - 6 - 2 * inset, r), 0.6), P, P), seed + 6, 0.7) * 0.35
        im = over(im, flat(np.maximum(a, thin), (236, 234, 228)))
    a = im[..., 3:]
    out = down(np.dstack([im[..., :3] * a, a]))
    return pic(np.dstack([out[..., :3] / np.maximum(out[..., 3:], 1e-3), out[..., 3:]]))


def box():
    dds.put('box/weapon', box_pic(BOX, 13, 11))
    dds.put('box/mate', box_pic(MATE, 10, 21))
    dds.put('card/tile', box_pic(TILE, 8, 31, top=0.90, frame=False))
    dds.put('card/tile_line', box_pic(TILE, 8, 33, top=0.90))
    # six sides, for what is no thing: places, quests, challenges
    P = TILE + 8
    c, r = P / 2, TILE / 2
    d = 'M%g %g L%g %g L%g %g L%g %g L%g %g L%g %g L%g %g L%g %g Z' % (c - 16, 4, c + 16, 4, c + r - 4, 16, c + r - 4, P - 16, c + 16, P - 4, c - 16, P - 4, c - r + 4, P - 16, c - r + 4, 16)
    cov = svg('<path d="%s"/>' % d, P, P)
    im = over(flat(shade(cov, 2.2 * SS, 0.55), (0, 0, 0)), dark_ground(cov, 41, 0.90))
    a = down(np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]]))
    dds.put('card/hexagon', pic(np.dstack([a[..., :3] / np.maximum(a[..., 3:], 1e-3), a[..., 3:]])))


def disc(P, r, top=0.92, seed=3):
    cov = svg('<circle cx="%g" cy="%g" r="%g"/>' % (P / 2, P / 2, r), P, P)
    im = over(flat(shade(cov, 1.8 * SS, 0.5), (0, 0, 0)), dark_ground(cov, seed, top, tone=8))
    a = down(np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]]))
    return np.dstack([a[..., :3] / np.maximum(a[..., 3:], 1e-3), a[..., 3:]])


def arc(P, r, a0, a1, w):
    """from a0 to a1 degrees clockwise, 0 = up"""
    p = [(P / 2 + r * math.sin(math.radians(a)), P / 2 - r * math.cos(math.radians(a))) for a in (a0, a1)]
    return line('M%.3f %.3f A%g %g 0 %d 1 %.3f %.3f' % (*p[0], r, r, a1 - a0 > 180, *p[1]), w)


def ring_book(rel, P, r, w, n, gap, start=0.0, span=360.0, rest=0.24):
    """0 .. n of n pieces lit, the others faint"""
    step = span / n
    on = [worn(svg(arc(P, r, start + i * step + gap / 2, start + (i + 1) * step - gap / 2, w), P, P), 100 + i, 0.14) for i in range(n)]
    fr = []
    for k in range(n + 1):
        a = down(sum(on[i] * (1.0 if i < k else rest) for i in range(n)).clip(0, 1))
        fr.append(pic(over(flat(shade(a, 1.0, 0.55), (0, 0, 0)), flat(a))))
    dds.book(rel, fr)


def cores():
    dds.put('core/disc', pic(disc(CORE, 17.5)))
    for n, b in icons.CORES.items():
        s = {'heart': 21, 'eye': 25, 'bolt': 23, 'rads': 23, 'lungs': 24}[n]
        dds.put('core/' + n, inked('<g transform="translate(%g %g) scale(%g)">%s</g>' % ((CORE - s) / 2, (CORE - s) / 2, s / 64, b), CORE, CORE, 7, wear=0.10))
    ring_book('core/ring', CORE, 21.6, 4.6, 12, 5.5)
    ring_book('core/third', CORE, 21.6, 4.6, 4, 5.5, 0, 120)
    a = down(worn(svg(arc(CORE, 21.6, 3.5, 56.5, 4.6), CORE, CORE), 9, 0.14))
    dds.put('core/sixth', pic(over(flat(shade(a, 1.0, 0.55), (0, 0, 0)), flat(a))))
    # an effect: smaller, the ring is the time left
    dds.put('core/small', pic(disc(40, 13.5)))
    ring_book('core/time', 40, 16.6, 3.2, 12, 7)
    for n, b in icons.STATUS.items():
        dds.put('core/' + n, inked('<g transform="translate(11 11) scale(%g)">%s</g>' % (18 / 64, b), 40, 40, 5, wear=0.08))
    # the mark in the weapon box: rings like a target, the outer one = condition
    ring_book('box/cond', 36, 14.2, 3.0, 12, 7, rest=0.20)
    dds.put('box/mark', inked('<circle cx="18" cy="18" r="8.6" fill="none" stroke="#fff" stroke-width="2.6"/><circle cx="18" cy="18" r="3.4"/>', 36, 36, 6, wear=0.1, rim=0.5))
    for i, b in enumerate(icons.MATES):
        MATE_PICS.append(engrave(b, 56, 50 + i))
    dds.book('box/who', MATE_PICS)


MATE_PICS = []


def engrave(body, P, seed):
    """a stamp-like picture: the shape with strokes of a graver over it"""
    a = svg(body, P, P, box=(0, 0, 64, 64))
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / SS
    depth = np.clip(ndi.distance_transform_edt(a > 0.5) / (6.0 * SS), 0, 1)
    wave = np.sin((xx * 0.55 + yy * 1.0 + 1.6 * np.sin(xx / 9.0)) * 2 * np.pi / 2.2)
    light = np.clip(0.55 + 0.6 * depth - 0.5 * (xx / P) - 0.28 * (yy / P), 0, 1)
    ink = np.clip((light * 2.0 - 0.55 + wave * 0.6) * 1.6 + 0.75, 0.30, 1)
    edge = (depth < 0.16) * 0.55
    k = np.maximum(ink, edge)
    al = down(worn(a, seed, 0.10, scale=6))
    c = down(k * a) / np.maximum(down(a), 1e-3)
    return pic(np.dstack([np.repeat((c * 238)[..., None], 3, 2), al * 255]))


def bars():
    W, H = BAR
    x0, y0, x1, y1 = 4, 4, W - 4, H - 4
    r = '<rect x="%g" y="%g" width="%g" height="%g"/>'
    cov = svg(r % (x0, y0, x1 - x0, y1 - y0), W, H)
    im = over(flat(shade(cov, 1.8 * SS, 0.5), (0, 0, 0)), dark_ground(cov, 61, 0.62))
    ln = worn(svg(line('M%g %g H%g V%g H%g' % (x0, y0 + .7, x1 - .7, y1 - .7, x0), 1.5), W, H), 62, 0.6)
    im = over(im, flat(ln, (238, 236, 230)))
    a = down(np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]]))
    dds.put('bar/frame', pic(np.dstack([a[..., :3] / np.maximum(a[..., 3:], 1e-3), a[..., 3:]])))
    # the leather: grey, the skin gives it its colour. Lit from above, scuffed, a worn end
    fx0, fy0, fx1, fy1 = FILL
    w, h = (fx1 - fx0), (fy1 - fy0)
    n = noise(h * SS, w * SS, 5 * SS, 71, 4)
    f = noise(h * SS, w * SS, 1.5 * SS, 72, 2)
    v = (np.arange(h * SS) + .5) / (h * SS)
    base = 0.80 + 0.17 * np.cos((v - 0.22) * math.pi) - 0.10 * (v > 0.9)
    k = np.clip(base[:, None] + 0.055 * n + 0.045 * f, 0, 1)
    scr = noise(h * SS, w * SS, 3 * SS, 73, 1)
    k = np.clip(k + 0.12 * (scr > 2.0), 0, 1)
    rim = np.minimum(np.minimum(np.arange(h * SS), np.arange(h * SS)[::-1]) / (1.0 * SS), 1)[:, None]
    al = np.clip(rim + 0.0, 0, 1) * np.clip(1.0 - 0.10 * np.clip(n - 1.2, 0, 2), 0, 1)
    A = np.zeros((H * SS, W * SS), np.float32)
    K = np.full((H * SS, W * SS), 0.8, np.float32)
    s = (slice(fy0 * SS, fy1 * SS), slice(fx0 * SS, fx1 * SS))
    A[s], K[s] = al, k
    c = down(K * A) / np.maximum(down(A), 1e-3)
    dds.put('bar/fill', pic(np.dstack([np.repeat((c * 255)[..., None], 3, 2), down(A) * 255])))
    # a thin one for an enemy, 200 x 16: frame and filling
    W, H = 200, 16
    cov = svg(r % (4, 4, W - 8, H - 8), W, H)
    im = over(flat(shade(cov, 1.6 * SS, 0.6), (0, 0, 0)), dark_ground(cov, 65, 0.60))
    im = over(im, flat(worn(svg(line('M4.5 4.5 H%g V%g H4.5 Z' % (W - 4.5, H - 4.5), 1.0), W, H), 66, 0.6) * 0.85, (238, 236, 230)))
    a = down(np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]]))
    dds.put('enemy/frame', pic(np.dstack([a[..., :3] / np.maximum(a[..., 3:], 1e-3), a[..., 3:]])))
    A = np.zeros((H, W), np.float32)
    A[5:11, 5:W - 5] = 1
    K = np.clip(0.88 + 0.05 * noise(H, W, 5, 67, 2), 0, 1) * np.where(np.arange(H) < 8, 1.0, 0.86)[:, None]
    dds.put('enemy/fill', pic(np.dstack([np.repeat((K * 255)[..., None], 3, 2), A * 255])))


def map_():
    P = MAPP
    c = P / 2
    R = MAPR + 2.0
    yy, xx = (np.mgrid[0:P * SS, 0:P * SS] + 0.5) / SS - c
    d = np.hypot(xx, yy)
    # the ground under everything: dark glass
    a = np.clip((MAPR + 1 - d) * SS / 2, 0, 1)
    n = noise(P * SS, P * SS, 60 * SS, 81, 3)
    rgb = np.dstack([30 + 3 * n, 33 + 3 * n, 36 + 3 * n])
    q = down(np.dstack([rgb, a * 255 * 0.80]))
    dds.put('map/ground', pic(q[4:-4, 4:-4] if False else q))
    fwput('veil', pic(flat(down(a.astype(np.float32)))))
    # over the map: the dark inner edge that hides the ends of the strips, the shadow outside, the worn line
    edge = np.clip(1 - np.abs(d - (MAPR - 0.5)) / 5.5, 0, 1) ** 0.6 * 0.95
    inner = np.where(d < MAPR, np.clip((d - (MAPR - 34)) / 34, 0, 1) ** 2.2 * 0.62, 0)
    outer = np.where(d >= MAPR, np.exp(-((d - MAPR) / 5.5) ** 2) * 0.55, 0)
    al = np.maximum(np.maximum(edge, inner), outer)
    im = np.dstack([np.zeros((P * SS, P * SS, 3), np.float32) + 6, al * 255]).astype(np.float32)
    ln = svg('<circle cx="%g" cy="%g" r="%g" fill="none" stroke="#fff" stroke-width="2.3"/>' % (c, c, R), P, P)
    ln = worn(ln, 82, 0.55, scale=14)
    im = over(im, flat(ln, (238, 238, 236)))
    q = down(np.dstack([im[..., :3] * im[..., 3:], im[..., 3:]]))
    dds.put('map/ring', pic(np.dstack([q[..., :3] / np.maximum(q[..., 3:], 1e-3), q[..., 3:]])))
    # north and the three points: a picture of its own, so that it can turn
    t = c - R
    body = '<path d="M%g %g L%g %g L%g %g Z"/>' % (c, t - 14.5, c + 9, t + 4.5, c - 9, t + 4.5)
    for deg in (90, 180, 270):
        body += '<path transform="rotate(%g %g %g)" d="M%g %g L%g %g L%g %g L%g %g Z"/>' % (deg, c, c, c, t - 9, c + 4.2, t, c, t + 9, c - 4.2, t)
    m = down(svg(body, P, P))
    half = down(svg('<path d="M%g %g L%g %g L%g %g Z"/>' % (c, t - 14.5, c + 9, t + 4.5, c, t + 1), P, P))
    im = over(flat(shade(m, 2.0, 0.8), (0, 0, 0)), np.dstack([np.repeat((255 - 74 * half)[..., None], 3, 2), m * 255]))
    dds.put('map/north', pic(im))
    # you
    b = icons.hole('<path d="M20 3 C23 11 30 15 30 24 A10 10 0 0 1 10 24 C10 15 17 11 20 3 Z"/>', '<circle cx="20" cy="24" r="4.8"/>')
    dds.put('map/you', inked(b, 40, 40, 4, wear=0.0, rim=1.0, rim_r=1.5))
    # inside a building: three thin rings and a cross of ticks, so that the points have something to stand on
    g = ''.join('<circle cx="%g" cy="%g" r="%g" fill="none" stroke="#fff" stroke-width="1"/>' % (c, c, MAPR * k) for k in (0.33, 0.66))
    g += ''.join('<path transform="rotate(%g %g %g)" d="M%g %g V%g" stroke="#fff" stroke-width="1"/>' % (x, c, c, c, c - MAPR + 8, c - MAPR + 26) for x in range(0, 360, 30))
    dds.put('map/rings', pic(flat(down(worn(svg(g, P, P), 85, 0.6)))))
    # the marks 1 - 17: FORESKIN's own set (Escape From Tarkov skin), smaller; 18 what the quest wants, 19 people, 20 hostile
    src = os.path.join(HERE, '..', '..', 'eft', 'textures', 'FORESKIN', 'Skins', 'EFT', 'markers')
    for i in range(1, 18):
        m = np.asarray(Image.open(os.path.join(src, '%d.dds' % i)).convert('RGBA')).astype(np.float32)
        k = m[..., 3:] / 255
        m = np.dstack([m[..., :3] * k, k * 255])
        im = Image.merge('RGBA', [Image.fromarray(m[..., j]).resize((40, 40), Image.LANCZOS).convert('L') for j in range(4)])
        m = np.asarray(im).astype(np.float32)
        fwput('mark/%d' % i, pic(np.dstack([m[..., :3] / np.maximum(m[..., 3:] / 255, 1e-2), m[..., 3:]])))
    fwput('mark/18', inked('<circle cx="20" cy="20" r="10.5" fill="none" stroke="#fff" stroke-width="4.4"/><circle cx="20" cy="20" r="4"/>', 40, 40, 4, wear=0, rim=1.0))
    fwput('mark/19', inked('<circle cx="20" cy="20" r="7"/>', 40, 40, 4, wear=0, rim=1.0))


def cards():
    fr = []
    for i, b in enumerate(icons.GLYPHS):
        fr.append(engrave(b, 52, 200 + i) if i not in (10, 11) else inked(b, 52, 52, 200 + i, box=(0, 0, 64, 64), wear=0.3))
    dds.book('card/glyph', fr)
    # the watch's hand goes round while the game saves
    fr = []
    for i in range(12):
        b = icons.hole('<circle cx="32" cy="38" r="22"/><rect x="28" y="9" width="8" height="8"/>' + icons.path('M25 8 C25 1 39 1 39 8', 3.2), '<circle cx="32" cy="38" r="16.5"/>')
        b += '<g transform="rotate(%g 32 38)">%s</g><circle cx="32" cy="38" r="2.8"/>' % (30 * i, icons.path('M32 38 L32 26', 3.8))
        fr.append(inked(b, 52, 52, 230, box=(0, 0, 64, 64), wear=0.1))
    dds.book('card/watch', fr)
    P = 40
    dds.put('card/honor', pic(over(np.asarray(pic(disc(P, 16))).astype(np.float32), np.asarray(inked('<g transform="translate(8 7) scale(%g)">%s</g>' % (24 / 64, icons.HATMAN), P, P, 8, wear=0.05)).astype(np.float32))))
    # a bottle cap for the money line
    teeth = icons.star(21, 30, 26)
    b = icons.hole(teeth, '<circle cx="32" cy="32" r="20.5" fill="none" stroke-width="2.4"/>' + icons.star(5, 13, 5.4))
    dds.put('card/cap', inked(b, 32, 32, 8, box=(0, 0, 64, 64), wear=0.12, rim=0.8))


def prompt():
    # the white key disc and one that is held back; wide ones for keys with longer names
    for n, w in (('key', 48), ('key_wide', 92)):
        P = 48
        b = '<rect x="%g" y="6" width="%g" height="36" rx="18"/>' % (6, w - 12)
        a = down(worn(svg(b, w, P), 91, 0.10, scale=6))
        in_ = down(svg('<rect x="9.5" y="9.5" width="%g" height="29" rx="14.5" fill="none" stroke="#fff" stroke-width="1.2"/>' % (w - 19), w, P))
        im = over(flat(shade(a, 2.4, 0.7), (0, 0, 0)), np.dstack([np.repeat((250 - 95 * in_)[..., None], 3, 2), a * 255]))
        dds.put('prompt/' + n, pic(im))
    # soft dark ground behind text without a box: a wide blot, fades out at the ends
    W, H = 400, 48
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = np.abs(xx / (W - 1) * 2 - 1), np.abs(yy / (H - 1) * 2 - 1)
    al = np.clip(1 - u ** 2.6, 0, 1) * np.clip((1 - v ** 3.0), 0, 1) * 0.62 * np.clip(1 + 0.06 * noise(H, W, 26, 92, 3), 0, 1.3)
    dds.put('prompt/blot', pic(flat(al, (0, 0, 0))))


def brush_mask(W, H, seed, y0, y1, left, dry=0.5, both=False):
    """one stroke of a wide dry brush: bristles run along x, the edges are ragged, the left end runs dry"""
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    lines = ndi.gaussian_filter1d(r.normal(0, 1, H), 0.8)
    lines /= lines.std()
    wob = ndi.gaussian_filter1d(r.normal(0, 1, W), 46)
    wob = wob / wob.std() * 2.2
    streak = ndi.gaussian_filter(r.normal(0, 1, (H, W)).astype(np.float32), (0.7, 34))
    streak /= streak.std()
    fine = ndi.gaussian_filter(r.normal(0, 1, (H, W)).astype(np.float32), (0.6, 3))
    fine /= fine.std()
    top = np.clip((yy - y0 - wob[None, :] - 1.8 * fine - 3.0 * np.maximum(streak, 0)) / 2.2, 0, 1)
    bot = np.clip((y1 - yy + wob[None, ::-1] - 1.8 * fine - 3.0 * np.maximum(streak, 0)) / 2.2, 0, 1)
    start = left + 60 * lines[:, None] * 0.55 + 26 * streak
    l = np.clip((xx - start) / 210, 0, 1)
    if both:                                                   # ... and the right one too
        end = left + 60 * np.roll(lines, 37)[:, None] * 0.55 + 26 * streak
        l = np.minimum(l, np.clip((W - 1 - xx - end) / 210, 0, 1))
    # wet in the middle, only a breath of the bristles there; dry where it starts and ends
    d = np.clip(1.25 * l + (0.62 * (1 - l) ** 0.8 + 0.05) * streak + 0.22 - dry * (1 - l) * (streak < 0.35), 0, 1) * np.clip(l * 3, 0, 1)
    return top * bot * d


def place():
    W, H = BRUSH
    a = brush_mask(W, H, 5, 16, H - 26, 40)
    yy = np.arange(H, dtype=np.float32)[:, None] / H
    xx = np.arange(W, dtype=np.float32)[None, :] / W
    a = a * np.clip(1.06 - np.clip(yy - 0.42, 0, 1) * 1.45, 0, 1) * np.clip((xx - 0.02) * 1.9, 0, 1)
    sp = noise(H, W, 2.2, 6, 1)
    dust = (sp > 2.55) * np.clip(1.0 - yy * 1.2, 0, 1) * a
    im = flat(np.clip(a * 0.90 * (1 + 0.035 * noise(H, W, 40, 7, 3)), 0, 0.94), (9, 9, 9))
    im = over(im, flat(dust * 0.42, (225, 222, 214)))
    dds.put('place/brush', pic(im))
    # the line: worn, thinner to the left where it runs out
    W, H = 560, 12
    a = svg('<path d="M0 6.2 L%d 4.9 L%d 7.1 L0 6.4 Z"/>' % (W - 4, W - 4), W, H)
    a = worn(a, 12, 0.65, scale=16) * np.clip(np.arange(W * SS) / (W * SS) * 1.8, 0.0, 1)[None, :]
    a = down(a)
    dds.put('place/line', pic(over(flat(shade(a, 1.3, 0.8), (0, 0, 0)), flat(a, (238, 237, 232)))))
    # quest done / failed: one stroke across, runs dry at both ends
    W, H = 1000, 190
    a = brush_mask(W, H, 15, 14, H - 14, 26, both=True)
    dust = (noise(H, W, 2.2, 17, 1) > 2.6) * a
    im = over(flat(np.clip(a * 0.86, 0, 0.92), (9, 9, 9)), flat(dust * 0.4, (225, 222, 214)))
    dds.put('banner/brush', pic(im))
    # the medal over it
    P = 112
    b = icons.hole('<circle cx="56" cy="56" r="43"/>', '<circle cx="56" cy="56" r="38.5" fill="none" stroke-width="1.6"/>' + icons.star(5, 27, 11.5, 56, 56))
    lau = ''
    for s in (-1, 1):
        for i in range(8):
            t = math.radians(200 + i * 17)
            x, y = 56 + s * 50.5 * -math.sin(t) * -1, 56 + 50.5 * -math.cos(t)
            lau += '<ellipse transform="translate(%.1f %.1f) rotate(%.1f)" rx="7.5" ry="2.7"/>' % (x, y, s * (math.degrees(t) + 28))
    dds.put('banner/medal', inked(b + lau, P, P, 18, wear=0.35, rim=0.7))
    b = icons.hole('<circle cx="56" cy="56" r="43"/>', '<circle cx="56" cy="56" r="38.5" fill="none" stroke-width="1.6"/><g transform="translate(34 32) scale(0.69)">%s</g>' % icons.SKULL)
    dds.put('banner/skull', inked(b, P, P, 19, wear=0.35, rim=0.7))
    # tracker: the band behind the lines, faded to the left, a ragged top and foot
    for n, H, t, f in (('top', 24, 1, 0), ('sheet', 560, 0, 0), ('foot', 24, 0, 1)):
        W = 680
        rr = np.random.default_rng(23)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        fine = ndi.gaussian_filter1d(rr.normal(0, 1, W), 5)
        fine = fine / fine.std() * 1.6
        a = np.clip((xx / W - 0.02) * 1.7, 0, 1) ** 1.3 * 0.70
        if t:
            a = a * np.clip((yy - 12 - fine[None, :]) / 5, 0, 1)
        if f:
            a = a * np.clip((12 - yy + fine[None, :]) / 5, 0, 1)
        dds.put('quest/' + n, pic(flat(a, (6, 6, 6))))
    b = '<path d="M12 3 L21 12 L12 21 L3 12 Z" fill="none" stroke="#fff" stroke-width="2.2"/>'
    f1 = inked(b, 24, 24, 24, wear=0.2, rim=0.5)
    f2 = inked(b + '<path d="M12 7.2 L16.8 12 L12 16.8 L7.2 12 Z"/>', 24, 24, 24, wear=0.2, rim=0.5)
    dds.book('quest/point', [f1, f2])


def sneak():
    """an eye that opens in five steps, and the arc of twelve over it"""
    P = 72
    fr = []
    for i in range(5):
        o = (0.03, 0.30, 0.55, 0.8, 1.0)[i]
        u, l = 36 - 15.5 * o, 36 + 12.5 * o
        lid = 'M12 36 C20 %.1f 29 %.1f 36 %.1f C43 %.1f 52 %.1f 60 36 C52 %.1f 43 %.1f 36 %.1f C29 %.1f 20 %.1f 12 36 Z' % (36 - 10 * o, u, u, u, 36 - 10 * o, 36 + 9 * o, l, l, l, 36 + 9 * o)
        b = '<clipPath id="c%d"><path d="%s"/></clipPath>' % (i, lid)
        b += '<path d="%s" fill="none" stroke="#fff" stroke-width="3"/>' % lid
        b += '<g clip-path="url(#c%d)"><circle cx="36" cy="35" r="8.4"/></g>' % i
        for k in range(5):                                       # lashes
            t = math.radians(-50 + 25 * k)
            x, y = 36 + 20 * math.sin(t), 36 - 14 * o * math.cos(t) - 2
            b += '<path d="M%.1f %.1f L%.1f %.1f" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/>' % (x, y - 2, x + 6 * math.sin(t) * 1.2, y - 2 - 5.5 * math.cos(t))
        fr.append(inked(b, P, P, 95, wear=0.15))
    dds.book('sneak/eye', fr)
    dds.put('sneak/disc', pic(disc(P, 30)))
    ring_book('sneak/ring', P, 33.2, 3.4, 12, 6)


def misc():
    dds.put('enemy/dead', inked('<path d="M10 10 L38 38 M38 10 L10 38" fill="none" stroke="#fff" stroke-width="4.6" stroke-linecap="round"/>', 48, 48, 31, wear=0.35, rim=0.6))
    dds.put('enemy/skull', inked(icons.SKULL, 28, 28, 32, box=(0, 0, 64, 64), wear=0.1, rim=0.7))
    b = icons.path('M44 22 C46 12 52 14 56 6', 2.6) + icons.star(8, 7, 3, 56, 7)
    for x in (12, 25, 38):
        b += '<rect x="%d" y="22" width="11.5" height="36" rx="2.5"/>' % x
    b = icons.hole(b, icons.cutpath('M8 34 L54 34 M8 47 L54 47', 2.4))
    dds.put('enemy/dynamite', inked(b, 44, 44, 33, box=(0, 0, 64, 64), wear=0.12, rim=0.8))
    dds.put('dot', inked('<circle cx="16" cy="16" r="4.2"/>', 32, 32, 31, wear=0, rim=0.8, rim_r=1.2))
    # no health left: everything goes dark from the rim
    W, H = 640, 360
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.hypot((xx / W - .5) * 2, (yy / H - .5) * 2)
    dds.put('dead/dark', pic(flat(np.clip(0.42 + 0.55 * d, 0, 0.94), (26, 4, 3))))
    dds.put('dead/hurt', pic(flat(np.clip((d - 0.62) / 0.8, 0, 1) ** 1.6 * 0.9 * np.clip(1 + 0.12 * noise(H, W, 60, 41, 4), 0, 2), (120, 8, 6))))
    W, H = 760, 170
    a = brush_mask(W, H, 25, 12, H - 12, 20, both=True)
    dds.put('dead/brush', pic(flat(a * 0.86, (8, 6, 6))))


def fwput(rel, im):
    """a picture of FORESKIN's round map (Widget=Map), used by every skin that has one: core/textures/FORESKIN/Map"""
    was = dds.MOD, dds.SKIN
    dds.MOD, dds.SKIN = os.path.join(HERE, '..', '..', 'core'), 'FORESKIN/Map'
    dds.put(rel, im)
    dds.MOD, dds.SKIN = was


GROUPS = dict(box=box, cores=cores, bars=bars, map=map_, cards=cards, prompt=prompt, place=place, sneak=sneak, misc=misc)

if __name__ == '__main__':
    dds.MOD = sys.argv[1]
    for g in sys.argv[2:] or GROUPS:
        GROUPS[g]()
        print(g)
