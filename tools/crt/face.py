"""The face on the small monitor: a courier, modelled as a soft 3D shape and squeezed into chunky pixels.

One sheet = 4 health tiers x 8 expressions. Every frame is the same head with other muscles (brow, lids, eyes, mouth,
turn), so the face really looks around; blood, bruises and the eye that swells shut come on with the tiers. The
render is turned into 44 x 44 pixels with a few colour ramps (skin, hair, blood, gauze, leather), like a digitised
1993 sprite, and each pixel is 3 skin pixels wide so it sits on the scan lines of the tube.

    python face.py <out dir> [--who courier|lady|ghoul] [--test]"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from numba import njit
from PIL import Image

from sdf import *           # noqa

N = 44                      # sprite pixels
SS = 6
PX = 3                      # skin pixels per sprite pixel

# parameters
YAW, PITCH, ROLL, EX, EY, LID_L, LID_R, BROW, BROWH, OPEN, WIDE, SMILE, TEETH, SQUINT, SMIRK, PUFF, SEX, GHOUL, HAIR = range(19)
NP = 24


@njit(**F)
def hash3(x, y, z):
    n = math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453
    return n - math.floor(n)


@njit(**F)
def vnoise(x, y, z):
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                w = (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if c else 1 - fz)
                r += w * hash3(ix + a, iy + b, iz + c)
    return r


@njit(**F)
def headspace(x, y, z, P):
    y -= 0.45
    z += 0.15
    x, z = rot(x, z, P[YAW])
    y, z = rot(y, z, P[PITCH])
    x, y = rot(x, y, P[ROLL])
    return x, y + 0.45, z - 0.15


@njit(**F)
def skin(x, y, z, P):
    """head without hair, eyes and mouth hole"""
    ax = abs(x)
    sx = P[SEX]
    gh = P[GHOUL]
    d = ell(x, y, z, 0.0, -0.28, -0.12, 0.69, 0.74, 0.84)
    d = smin(d, ell(x, y, z, 0.0, 0.24, 0.10, 0.575 - 0.055 * sx, 0.72 - 0.03 * sx, 0.64), 0.16)
    # jaw and chin
    jw = 0.40 - 0.15 * sx - 0.05 * gh
    drop = 0.10 * P[OPEN]
    d = smin(d, rbox(x, y, z, 0.0, 0.62 + drop, 0.14, jw, 0.22, 0.40, 0.17), 0.20)
    d = smin(d, ell(x, y, z, 0.0, 0.83 - 0.02 * sx + drop, 0.47, 0.18 - 0.07 * sx, 0.12 - 0.02 * sx, 0.15 - 0.02 * sx), 0.14)
    # cheek bones, puffed cheeks
    d = smin(d, ell(ax, y, z, 0.41, 0.24 - 0.03 * max(P[SMILE], 0.0), 0.43 - 0.02 * sx, 0.15 - 0.03 * sx, 0.12 - 0.02 * sx, 0.16 - 0.03 * sx), 0.14)
    if P[PUFF] > 0:
        d = smin(d, ell(ax, y, z, 0.38, 0.52, 0.42, 0.20 * P[PUFF] + 0.02, 0.18 * P[PUFF] + 0.02, 0.18), 0.10)
    if gh > 0:
        d = smax(d, -ell(ax, y, z, 0.47, 0.46, 0.55, 0.13, 0.20, 0.16), 0.12)
    # eye sockets
    d = smax(d, -ell(ax, y, z, 0.265, 0.005, 0.80, 0.19, 0.125, 0.22), 0.10)
    # brow ridge: angle and height are the expression
    b = P[BROW]
    h = P[BROWH]
    y_in = -0.135 + 0.085 * b - 0.07 * h
    y_out = -0.175 - 0.055 * b - 0.05 * h
    br = cap(ax, y, z, 0.075, y_in, 0.735, 0.40, y_out, 0.585, 0.070 - 0.038 * sx, 0.055 - 0.030 * sx)
    d = smin(d, br, 0.09)
    # frown lines between the brows
    if b > 0.2:
        d = smax(d, -cap(ax, y, z, 0.035, -0.26, 0.80, 0.040, -0.10, 0.82, 0.012, 0.016), 0.03)
    # nose
    if gh < 0.5:
        n = cap(x, y, z, 0.0, -0.09, 0.70, 0.0, 0.25, 0.86 - 0.02 * sx, 0.052 - 0.010 * sx, 0.075 - 0.022 * sx)
        n = smin(n, sphere(x, y, z, 0.0, 0.275, 0.875 - 0.02 * sx, 0.092 - 0.030 * sx), 0.06)
        n = smin(n, ell(ax, y, z, 0.082 - 0.020 * sx, 0.315, 0.775, 0.062 - 0.016 * sx, 0.050 - 0.010 * sx, 0.075), 0.05)
        d = smin(d, n, 0.07)
        d = smax(d, -ell(ax, y, z, 0.048, 0.372, 0.845, 0.026, 0.022, 0.040), 0.02)
    else:
        d = smax(d, -ell(ax, y, z, 0.052, 0.25, 0.76, 0.046, 0.105, 0.16), 0.04)
        d = smin(d, cap(x, y, z, 0.0, -0.09, 0.70, 0.0, 0.17, 0.72, 0.045, 0.030), 0.05)
    # folds from the nose to the mouth
    sm = abs(P[SMILE]) * 0.5 + 0.5 * P[TEETH] + 0.25
    d = smax(d, -cap(ax, y, z, 0.135, 0.36, 0.80, 0.27 + 0.05 * P[SMILE], 0.60, 0.665, 0.010 + 0.016 * sm, 0.012 + 0.014 * sm), 0.05)
    # ears
    e = ell(ax, y, z, 0.705, 0.03, -0.10, 0.065, 0.165, 0.115)
    e = smax(e, -ell(ax, y, z, 0.765, 0.02, -0.03, 0.040, 0.10, 0.060), 0.03)
    d = smin(d, e, 0.04)
    if gh > 0:
        d += 0.030 * (vnoise(x * 9, y * 9, z * 9) - 0.5) + 0.018 * (vnoise(x * 21, y * 21, z * 21) - 0.5)
    return d


@njit(**F)
def mouth_y(ax, x, P):
    """the line of the mouth: corners up for a smile; SMIRK lifts one side"""
    s = P[SMILE] + P[SMIRK] * x * 3.0
    return 0.585 - 0.10 * s * (ax / 0.22) ** 1.6 + 0.02


@njit(**F)
def scene(X, Y, Z, P):
    x, y, z = headspace(X, Y, Z, P)
    ax = abs(x)
    d = skin(x, y, z, P)
    m = 1
    # mouth: lips round a line, a hole when it opens, teeth behind
    w = 0.19 + 0.09 * P[WIDE] - 0.02 * P[SEX]
    my = mouth_y(min(ax, w), clamp(x, -w, w), P)
    op = P[OPEN]
    fz = 0.735 - 0.55 * (ax * ax)                                     # the face bends back at the sides
    taper = clamp(1.0 - (ax / w) ** 2, 0.0, 1.0)
    up = my - 0.018 - 0.055 * op * taper
    lo = my + 0.020 + 0.30 * op * taper
    lipw = (0.030 + 0.010 * P[SEX]) * (0.35 + 0.65 * taper)
    if ax < w + 0.12:
        dx = max(ax - w, 0.0)
        ul = math.sqrt(dx * dx + (y - up) ** 2 + (z - fz + 0.015) ** 2) - lipw
        ll = math.sqrt(dx * dx + (y - lo - 0.012) ** 2 + (z - fz + 0.02) ** 2) - lipw * 1.18
        lp = min(ul, ll)
        if lp < d - 0.004:
            m = 7
        d = smin(d, lp, 0.045)
        # the hole
        hh = max(0.010, (lo - up) * 0.5 - 0.008)
        cy = (lo + up) * 0.5
        hole = max(max(abs(y - cy) - hh * math.sqrt(taper + 1e-6), ax - w * 0.97), 0.50 - z)
        if hole < 0.02 and -hole > d - 0.012:
            m = 8
        d = smax(d, -hole, 0.012)
        # teeth
        if op > 0.05 or P[TEETH] > 0.05:
            tz = fz - 0.055
            gap = 0.5 * op * 0.20
            th = 0.030 + 0.030 * max(P[TEETH], 0.35 * op)
            t1 = max(max(abs(y - (up + 0.018 + th * 0.6)) - th, abs(z - tz) - 0.035), ax - w * 0.86)
            t2 = max(max(abs(y - (lo - 0.018 - th * 0.5)) - th * (0.9 if P[TEETH] > 0.05 else 0.45), abs(z - tz + 0.01) - 0.035), ax - w * 0.80)
            t = (t1 if op > 0.6 and P[TEETH] < 0.05 else min(t1, t2)) * 0.8
            if t < d:
                d = t
                m = 9
    # eyes
    for s in range(2):
        sg = -1.0 if s == 0 else 1.0
        lid = P[LID_L] if s == 0 else P[LID_R]
        cx, cy, cz = sg * 0.265, 0.005, 0.555
        ball = sphere(x, y, z, cx, cy, cz, 0.150)
        # upper lid closes down, lower lid comes up when squinting
        rl = 0.172
        sh = sphere(x, y, z, cx, cy, cz, rl)
        qy, qz = y - cy, z - cz
        tilt = -0.10 * sg * P[BROW] * (x - cx) * 6.0
        a_up = -0.095 + (1.0 - lid) * 0.165 + tilt * 0.35
        a_lo = 0.090 - 0.070 * P[SQUINT] - 0.02 * (1.0 - lid)
        up_l = max(sh, qy - a_up - 0.25 * (qz - rl))
        lo_l = max(sh, a_lo - qy)
        li = min(up_l, lo_l)
        if li < d - 0.002:
            d = smin(d, li, 0.02)
            m = 1 if li > -10 else m
        if ball < d:
            d = ball
            m = 2 if s == 0 else 3
    # hair: a rough cap over the skull with a hair line, sideburns
    gh = P[GHOUL]
    hs = P[HAIR]
    r = ell(x, y, z, 0.0, -0.31, -0.14, 0.722, 0.795, 0.865)
    th = math.atan2(x, z + 0.2)
    fr = vnoise(th * 4.2 + 3.0, y * 2.2 + 0.6 * th, 1.0)
    fr2 = vnoise(th * 11.0, y * 4.0 + 1.4 * th, 5.0)
    r += -0.105 * fr - 0.045 * fr2 + 0.060
    line = y + 0.50 + 0.05 * math.sin(x * 7.0 + 0.6) - 0.20 * (vnoise(x * 7.5, 1.0, 2.0) - 0.5)       # over the forehead
    side = max(ax * 0.9 - 0.52, 0.0) * -1.75
    line2 = line + side * (1.0 if z < 0.35 else 0.55)
    if hs > 0.5:
        line2 = min(line2, max(y - 1.2, 0.50 - ax + 0.05 * y))
        r = min(r, ell(ax, y, z, 0.62, 0.30, 0.02, 0.17, 0.72, 0.34) - 0.05 * fr)
    rr_ = smax(r, line2 * 0.75, 0.05)
    if gh > 0.5:
        rr_ = max(rr_, 0.55 - vnoise(x * 4.2 + 9, y * 3.0, z * 4.2))
    if rr_ < d - 0.001:
        d = rr_
        m = 4
    # gauze round the head, over the wound
    if gh < 0.5:
        bx, by = x, y
        by += 0.10 * x
        b = ell(x, y, z, 0.0, -0.27, -0.12, 0.725, 0.78, 0.875)
        b += 0.010 * math.sin(by * 62.0 + x * 3.0)
        b = smax(b, abs(by + 0.415) - 0.085, 0.02)
        if b < d:
            d = b
            m = 5
    # neck and collar, not turned with the head
    nk = cap(X, Y, Z, 0.0, 0.75, -0.14, 0.0, 1.7, -0.20, 0.36 - 0.07 * P[SEX], 0.42)
    d2 = smin(d, nk, 0.10) if m == 1 else min(d, nk)
    if nk < d and m != 1:
        m = 1
    d = d2
    return d * 0.9, m


GO, SHADOW = marcher(scene)

# colour ramps, dark to light (sRGB)
RAMP = {
    'skin': [(26, 11, 8), (52, 22, 14), (80, 38, 24), (108, 56, 34), (136, 76, 48), (164, 98, 64), (190, 122, 82), (212, 148, 104), (232, 176, 130), (246, 206, 164)],
    'ghoul': [(28, 12, 8), (56, 24, 16), (84, 38, 26), (112, 56, 38), (138, 76, 54), (162, 100, 72), (182, 124, 94), (202, 150, 118), (220, 176, 146), (236, 204, 176)],
    'hair': [(14, 9, 7), (30, 19, 13), (48, 31, 20), (68, 45, 28), (92, 62, 38), (120, 84, 52), (150, 110, 70)],
    'dhair': [(10, 7, 8), (22, 14, 13), (38, 22, 18), (58, 32, 24), (84, 46, 32), (114, 66, 44), (146, 92, 62)],
    'gauze': [(40, 31, 24), (72, 60, 46), (104, 90, 70), (138, 122, 98), (170, 154, 126), (200, 186, 158), (226, 214, 190)],
    'coat': [(12, 9, 7), (26, 18, 13), (42, 29, 19), (60, 42, 27), (80, 57, 37), (102, 74, 49), (126, 94, 64)],
    'shirt': [(24, 22, 18), (46, 43, 34), (70, 66, 52), (96, 90, 72), (122, 116, 94)],
    'blood': [(30, 2, 3), (58, 5, 5), (90, 9, 8), (124, 15, 12), (158, 26, 18), (192, 46, 30)],
    'lip': [(44, 14, 12), (76, 28, 22), (106, 46, 34), (134, 66, 50), (160, 88, 68), (184, 112, 88)],
    'rouge': [(58, 12, 14), (100, 26, 26), (142, 42, 38), (176, 64, 54), (202, 94, 78), (222, 128, 108)],
    'tooth': [(70, 58, 40), (120, 104, 78), (172, 156, 124), (212, 200, 168), (238, 230, 204)],
    'eye': [(60, 46, 40), (120, 104, 92), (176, 162, 148), (214, 204, 190), (240, 234, 222)],
}


def lum_ramp(name, v, dith):
    r = np.array(RAMP[name], float)
    n = len(r)
    i = np.clip(np.floor(v * n + dith), 0, n - 1).astype(int)
    return r[i]


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.47


def noise2(seed, sc, shape):
    from scipy import ndimage as ndi
    r = np.random.default_rng(seed).normal(0, 1, shape)
    r = ndi.gaussian_filter(r, sc)
    return r / r.std()


def vn(a, b):
    """2D value noise 0 .. 1 on arrays"""
    ia, ib = np.floor(a), np.floor(b)
    fa, fb = a - ia, b - ib
    fa, fb = fa * fa * (3 - 2 * fa), fb * fb * (3 - 2 * fb)

    def h(p, q):
        v = np.sin(p * 127.1 + q * 311.7) * 43758.5453
        return v - np.floor(v)
    return (h(ia, ib) * (1 - fa) + h(ia + 1, ib) * fa) * (1 - fb) + (h(ia, ib + 1) * (1 - fa) + h(ia + 1, ib + 1) * fa) * fb


def blood_mask(hx, hy, hz, tier, who):
    """cuts and drips in head space; returns 0 .. 1 blood, 0 .. 1 bruise"""
    b = np.zeros_like(hx)
    br = np.zeros_like(hx)

    def drip(x0, y0, y1, w, wob=0.03, head=1.6, ph=0.0):
        t = np.clip((hy - y0) / (y1 - y0 + 1e-6), 0, 1)
        cx = x0 + wob * np.sin((hy - y0) * 9 + ph)
        ww = w * (1.0 - 0.45 * t) * np.where(hy < y0, 0, 1)
        k = np.clip(1.3 - np.abs(hx - cx) / np.maximum(ww, 1e-4), 0, 1) * (hy < y1)
        s = np.clip(1.3 - np.hypot(hx - cx, (hy - y0) * 1.3) / (w * head), 0, 1)
        e = np.clip(1.3 - np.hypot(hx - (x0 + wob * np.sin((y1 - y0) * 9 + ph)), hy - y1) / (w * 0.95), 0, 1)
        return np.maximum(np.maximum(k, s), e)

    def cut(x0, y0, x1, y1, w):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((hx - x0) * dx + (hy - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.clip(1.3 - np.hypot(hx - x0 - t * dx, hy - y0 - t * dy) / w, 0, 1)
    front = hz > 0.05
    if tier >= 1:
        b = np.maximum(b, cut(0.34, 0.20, 0.50, 0.30, 0.030))
        b = np.maximum(b, drip(0.40, 0.25, 0.42, 0.026))
        b = np.maximum(b, drip(-0.36, -0.36, -0.20, 0.035))
    if tier >= 2:
        b = np.maximum(b, drip(-0.36, -0.36, 0.34, 0.050, 0.035, 2.0))
        b = np.maximum(b, drip(-0.045, 0.36, 0.60, 0.034, 0.015, 1.2))
        b = np.maximum(b, drip(0.40, 0.25, 0.70, 0.036, 0.03))
        br = np.maximum(br, np.clip(1.35 - np.hypot((hx - 0.27) / 1.15, hy - 0.05) / 0.19, 0, 1))
    if tier >= 3:
        b = np.maximum(b, drip(-0.20, -0.36, 0.10, 0.055, 0.04, 2.2, 1.0))
        b = np.maximum(b, drip(-0.44, -0.30, 0.66, 0.075, 0.04, 2.4, 2.0))
        b = np.maximum(b, drip(0.12, -0.36, -0.02, 0.040, 0.03, 1.8, 3.0))
        b = np.maximum(b, drip(0.050, 0.36, 0.72, 0.042, 0.02, 1.4))
        b = np.maximum(b, drip(-0.06, 0.62, 0.95, 0.055, 0.03, 1.5))
        b = np.maximum(b, cut(-0.10, 0.10, 0.12, 0.05, 0.032))
        br = np.maximum(br, np.clip(1.35 - np.hypot((hx + 0.42) / 1.1, hy - 0.36) / 0.20, 0, 1))
    return b * front, br * front


def shade(P, tier, who='courier', seed=1):
    n = N * SS
    view = 1.075                                            # half width seen: the head fills the tube
    s = 2 * view / n
    dep, mat, nor, ao, pos = GO(P, n, n, -view, -view - 0.085, s, s, 1.6, -1.2, 9.0, 110, 0.055)
    hit = mat > 0
    L = np.array([-0.55, -0.62, 0.70])
    L /= np.linalg.norm(L)
    L2 = np.array([0.92, -0.05, 0.10])
    L2 /= np.linalg.norm(L2)
    shd = SHADOW(P, pos, mat, *L, 1.4, 7.0)
    dif = np.clip((nor * L).sum(-1), 0, 1) * (0.25 + 0.75 * shd)
    rim = np.clip((nor * L2).sum(-1), 0, 1) ** 1.6
    Hh = L + np.array([0, 0, 1.0])
    Hh /= np.linalg.norm(Hh)
    spec = np.clip((nor * Hh).sum(-1), 0, 1) ** 26
    v = 0.13 + 0.80 * dif + 0.20 * rim + 0.18 * np.clip(nor[..., 2], 0, 1)
    v = v * (0.34 + 0.66 * ao) * 1.26
    # head space of every point, for paint
    x, y, z = pos[..., 0], pos[..., 1] - 0.45, pos[..., 2] + 0.15

    def r(a, b, t):
        c, q = math.cos(t), math.sin(t)
        return c * a + q * b, -q * a + c * b
    x, z = r(x, z, P[YAW])
    y, z = r(y, z, P[PITCH])
    x, y = r(x, y, P[ROLL])
    hx, hy, hz = x, y + 0.45, z - 0.15
    blood, bruise = blood_mask(hx, hy, hz, tier, who)
    rag = noise2(3, SS * 0.8, hx.shape) * 0.16
    blood = np.clip(blood * 1.5 + rag * (blood > 0.02) - 0.35, 0, 1)
    out = np.zeros((n, n, 3))
    dith = np.repeat(np.repeat(np.tile(BAYER, (N // 4 + 1, N // 4 + 1))[:N, :N], SS, 0), SS, 1) * 0.42
    skinr = 'ghoul' if who == 'ghoul' else 'skin'
    sk = np.isin(mat, (1,))
    vs = v.copy()
    # stubble: a darker, cooler jaw
    stub = np.clip((hy - 0.40) / 0.16, 0, 1) * np.clip((hz + 0.15) / 0.3, 0, 1) * np.clip((1.02 - hy) / 0.12, 0, 1)
    side = np.clip((np.abs(hx) - 0.42) / 0.12, 0, 1) * np.clip((hy + 0.05) / 0.2, 0, 1)
    stub = np.maximum(stub, side * 0.8)
    if who == 'courier':
        gr = noise2(9, SS * 0.45, hx.shape)
        vs = np.where(sk, vs * (1 - 0.30 * stub * (0.75 + 0.25 * gr)), vs)
    if who == 'ghoul':
        mott = noise2(12, SS * 1.6, hx.shape)
        vs = np.where(sk, vs * (1 + 0.13 * mott), vs)
    if tier == 3 and who != 'ghoul':
        vs = vs * 0.97
    vs = vs + spec * 0.12 * sk
    c = lum_ramp(skinr, np.clip(vs * 0.98, 0, 0.999), dith)
    if who == 'courier':
        k = (0.40 * stub * sk)[..., None]
        c = c * (1 - k) + (c * np.array([0.72, 0.76, 0.80])) * k
    if who == 'lady':
        ck = np.clip(1.2 - np.hypot((np.abs(hx) - 0.40) / 1.2, hy - 0.30) / 0.17, 0, 1) * 0.18
        c = c * (1 - ck[..., None]) + np.array([200, 96, 78]) * ck[..., None] * (0.4 + v[..., None])
    # bruises: violet
    k = (bruise * 0.62 * sk)[..., None]
    c = c * (1 - k) + (c.mean(-1, keepdims=True) * np.array([0.74, 0.46, 0.66])) * k
    out[sk] = c[sk]
    # brows
    b, h = P[BROW], P[BROWH]
    axh = np.abs(hx)
    t = np.clip((axh - 0.075) / 0.325, 0, 1)
    ylin = (-0.135 + 0.085 * b - 0.07 * h) * (1 - t) + (-0.175 - 0.055 * b - 0.05 * h) * t - 0.012
    brow = (np.abs(hy - ylin) < (0.052 - 0.020 * P[SEX]) * (1 - 0.45 * t)) & (axh > 0.055) & (axh < 0.43) & sk & (hz > 0.3)
    if who != 'ghoul':
        out[brow] = lum_ramp('dhair' if who == 'lady' else 'hair', np.clip(v * 0.62, 0, 0.99), dith)[brow]
    mm = {4: 'dhair' if who == 'lady' else 'hair', 5: 'gauze', 6: 'coat', 7: 'rouge' if who == 'lady' else 'lip', 9: 'tooth', 10: 'shirt'}
    th = np.arctan2(hx, hz + 0.2)
    hn = vn(th * 9.0 + 2, hy * 2.6 + th * 1.2) * 1.3 + vn(th * 21.0, hy * 4.0 + th * 2.0) * 0.8 - 1.0
    for q, name in mm.items():
        vv = v
        if q == 4:
            vv = v * (0.80 + 0.55 * hn)
        if q == 7:
            vv = v * 0.95
        if q == 9:
            vv = v * 1.15 + 0.10
            gapx = np.abs(((hx / 0.052) % 1.0) - 0.5) > 0.40
            vv = np.where(gapx, vv * 0.60, vv)
        sel = mat == q
        if sel.any():
            out[sel] = lum_ramp(name, np.clip(vv, 0, 0.999), dith)[sel]
    out[mat == 8] = np.array([28, 6, 6]) + 26 * np.clip(v[mat == 8], 0, 1)[:, None] * np.array([1, 0.25, 0.2])
    # eyes: white, a ring of colour, the pupil and one light
    for q, sg in ((2, -1), (3, 1)):
        sel = mat == q
        if not sel.any():
            continue
        cx, cy = sg * 0.265 + P[EX] * 0.085, 0.005 + P[EY] * 0.055
        dd = np.hypot(hx - cx, hy - cy)
        cc = lum_ramp('eye', np.clip(v * 1.05 + 0.16, 0, 0.999), dith * 0.5)
        if tier >= 3:
            cc = cc * np.array([1.0, 0.80, 0.74])
        iris = np.array([92, 128, 120.]) if who == 'courier' else np.array([84, 118, 62.]) if who == 'lady' else np.array([150, 140, 70.])
        cc[dd < 0.076] = iris * 0.80
        cc[dd < 0.060] = iris
        cc[dd < 0.036] = (12, 9, 9)
        out[sel] = cc[sel]
    # the gauze: a dark red spot over the wound
    sel = mat == 5
    sp = np.clip(1.3 - np.hypot((hx + 0.30) / 1.25, hy + 0.42) / (0.085 + 0.045 * tier), 0, 1)
    k = (sp * 0.95 * sel)[..., None]
    out = out * (1 - k) + lum_ramp('blood', np.clip(v * 0.9 + 0.08, 0, 0.999), dith) * k
    # blood on the skin, the hair and the lips
    wet = lum_ramp('blood', np.clip(v * 0.95 + spec * 0.6 + 0.05, 0, 0.999), dith)
    k = (np.clip(blood * 1.4, 0, 1) * np.isin(mat, (1, 7, 4, 9)))[..., None]
    out = out * (1 - k) + wet * k
    # a soft dark line where parts meet (reads as ink at this size)
    a = hit.astype(float)
    pm = np.dstack([out * a[..., None], a * 255]).reshape(N, SS, N, SS, 4).mean((1, 3))
    al = pm[..., 3] / 255
    rgb = np.where(al[..., None] > 0.02, pm[..., :3] / np.maximum(al, 0.02)[..., None], 0)
    em = np.isin(mat, (2, 3)).astype(float).reshape(N, SS, N, SS).mean((1, 3)) > 0.40
    top = em & ~np.vstack([np.zeros((1, N), bool), em[:-1]])
    jj, ii = np.where(top)
    k = 0.30 if who == 'lady' else 0.55
    for j, i in zip(jj, ii):
        if j > 0:
            rgb[j - 1, i] *= k
    # squeeze the average colours back to few steps: the sprite look
    q = 10.0
    rgb = np.clip(np.round(rgb / q) * q, 0, 255)
    alpha = np.where(al > 0.42, 255, 0)
    # contrast between neighbours (a small unsharp)
    from scipy import ndimage as ndi
    bl = ndi.gaussian_filter(rgb, (0.9, 0.9, 0))
    rgb = np.clip(rgb + 0.45 * (rgb - bl), 0, 255)
    return np.dstack([rgb, alpha]).astype('uint8')


def pose(**kw):
    P = np.zeros(NP)
    P[LID_L] = P[LID_R] = 0.78
    for k, v in kw.items():
        P[globals()[k]] = v
    return P


# expression 0 .. 7 of the first sheet
LOOKS = [
    dict(BROW=0.35, SMILE=-0.10),                                                       # 0 ahead
    dict(BROW=0.35, SMILE=-0.10, YAW=0.36, EX=-0.95),                                   # 1 looks left
    dict(BROW=0.35, SMILE=-0.10, YAW=-0.36, EX=0.95),                                   # 2 looks right
    dict(BROW=0.25, SMILE=-0.10, LID_L=0.0, LID_R=0.0),                                 # 3 blinks
    dict(BROW=1.15, SMILE=0.85, WIDE=1.0, TEETH=1.0, OPEN=0.30, SQUINT=0.6, SMIRK=0.08, PITCH=0.06, LID_L=0.7, LID_R=0.7),      # 4 grins
    dict(BROW=1.0, SMILE=-0.55, WIDE=0.55, TEETH=1.0, OPEN=0.12, SQUINT=1.0, LID_L=0.35, LID_R=0.35, ROLL=0.10, PITCH=0.05),   # 5 winces
    dict(BROW=-0.9, BROWH=1.0, OPEN=1.0, WIDE=0.10, LID_L=1.25, LID_R=1.25, PITCH=-0.08),                 # 6 OUCH
    dict(BROW=1.25, SMILE=-0.25, SQUINT=0.75, LID_L=0.62, LID_R=0.62, PITCH=0.08),      # 7 aims, narrow eyes
]
LOOKS2 = [
    dict(BROW=0.95, SMILE=-0.5, WIDE=0.45, TEETH=1.0, OPEN=0.10, SQUINT=0.9, LID_L=0.45, LID_R=0.45, YAW=0.52, EX=-1.0, ROLL=-0.06),      # 0 hit from the left
    dict(BROW=0.95, SMILE=-0.5, WIDE=0.45, TEETH=1.0, OPEN=0.10, SQUINT=0.9, LID_L=0.45, LID_R=0.45, YAW=-0.52, EX=1.0, ROLL=0.06),       # 1 hit from the right
    dict(BROW=1.3, OPEN=0.75, WIDE=0.55, TEETH=0.9, SQUINT=0.7, LID_L=0.8, LID_R=0.8, SMILE=-0.2, PITCH=0.04),                            # 2 shouts (long fire)
    dict(BROW=-0.7, BROWH=0.3, SMILE=-0.55, LID_L=0.55, LID_R=0.55, PUFF=1.0, EY=0.3),                                                    # 3 sick (rads)
    dict(BROW=-0.45, SMILE=-0.15, LID_L=0.38, LID_R=0.38, PITCH=0.10, EY=0.5),                                                            # 4 tired
    dict(BROW=0.7, SMILE=-0.05, SQUINT=0.55, LID_L=0.58, LID_R=0.58, YAW=0.30, EX=-1.0),                                                  # 5 sneaks, left
    dict(BROW=0.7, SMILE=-0.05, SQUINT=0.55, LID_L=0.58, LID_R=0.58, YAW=-0.30, EX=1.0),                                                  # 6 sneaks, right
    dict(BROW=-0.35, BROWH=0.9, SMILE=0.55, WIDE=0.45, SMIRK=0.35, LID_L=1.0, LID_R=1.0, ROLL=-0.05),                                     # 7 pleased (level up, healed)
]


def frame(look, tier, who='courier'):
    P = pose(**look)
    if who == 'lady':
        P[SEX] = 1.0
        P[HAIR] = 1.0
        P[BROWH] += 0.25
        if P[LID_L] > 0.6:
            P[LID_L] += 0.08
            P[LID_R] += 0.08
    if who == 'ghoul':
        P[GHOUL] = 1.0
    # the tiers wear the face down: lids, brows, the left eye swells shut
    if tier >= 2:
        P[LID_R] = min(P[LID_R], 0.62 if look.get('OPEN', 0) < 0.9 else 0.8)
        P[SQUINT] = max(P[SQUINT], 0.35)
        P[SMILE] -= 0.12
    if tier >= 3:
        P[LID_R] = min(P[LID_R], 0.16)
        P[LID_L] = min(P[LID_L], P[LID_L] * 0.82)
        P[ROLL] += 0.07
        P[PITCH] += 0.05
        P[SMILE] -= 0.15
        if P[OPEN] < 0.15:
            P[OPEN] += 0.14
    return shade(P, tier, who)


def grow(a, k=PX):
    return np.repeat(np.repeat(a, k, 0), k, 1)


if __name__ == '__main__':
    out = sys.argv[1]
    who = sys.argv[sys.argv.index('--who') + 1] if '--who' in sys.argv else 'courier'
    test = '--test' in sys.argv
    tiers = (0, 2) if test else range(4)
    for k, looks in enumerate((LOOKS, LOOKS2)):
        rows = []
        for t in tiers:
            row = []
            for e, lk in enumerate(looks):
                f = frame(lk, t, who)
                row.append(f)
                if not test:
                    Image.fromarray(grow(f), 'RGBA').save(os.path.join(out, 'face_%s_%s_%d.png' % (who, 'ab'[k], t * 8 + e)))
            rows.append(np.concatenate(row, 1))
        a = grow(np.concatenate(rows, 0), 4)
        bg = Image.new('RGBA', (a.shape[1], a.shape[0]), (14, 9, 5, 255))
        bg.alpha_composite(Image.fromarray(a, 'RGBA'))
        bg.convert('RGB').save(os.path.join(out, 'facesheet_%s_%s.png' % (who, 'ab'[k])))
