"""Turns the drawn and rendered pictures into the skin's textures: cut, reduced, given their shadows, written as
DXT5 .dds, flip-books as sprite sheets with their ini (the format of tools/sheets/make_sheets.py).

    python export.py <work dir> <mod folder> [group ...]      groups: tower face ammo rows clock paper compass sneak misc prompt

The sides of every picture are multiples of 4."""
import glob
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'sheets'))
import numpy as np
from PIL import Image
from quicktex import RawTexture
from quicktex.s3tc import bc3
from scipy import ndimage as ndi

import phosphor
import screens
from ammo import TAGS
from layout import *        # noqa
from make_sheets import write_dds
from paper import shadowed

SKIN = 'FORESKIN/Skins/CRT'
ENC = bc3.BC3Encoder(12)
MAN = {}
WORK = MOD = None


def load(name):
    return Image.open(os.path.join(WORK, name)).convert('RGBA')


def small(name, size):
    """a render at twice the size, brought down with its alpha respected"""
    im = np.asarray(load('out/' + name + '.png')).astype(np.float32)
    k = im.shape[1] // size[0]
    h, w = size[1], size[0]
    assert im.shape[0] == h * k and im.shape[1] == w * k, (name, im.shape, size)
    im = im.reshape(h, k, w, k, 4)
    a = im[..., 3:] / 255
    rgb = (im[..., :3] * a).sum((1, 3)) / np.maximum(a.sum((1, 3)), 1e-3)
    al = a.mean((1, 3)) * 255
    return Image.fromarray(np.dstack([rgb, al]).clip(0, 255).round().astype('uint8'), 'RGBA')


def bleed(a):
    """clear pixels take the colour of the nearest seen one, so no dark rim appears when the game filters the picture"""
    seen = a[..., 3] > 6
    if seen.all() or not seen.any():
        return a
    i = ndi.distance_transform_edt(~seen, return_distances=False, return_indices=True)
    out = a.copy()
    out[..., :3] = a[..., :3][i[0], i[1]]
    return out


def pad4(a):
    h, w = a.shape[:2]
    H, W = (h + 3) // 4 * 4, (w + 3) // 4 * 4
    if (H, W) == (h, w):
        return a
    out = np.zeros((H, W, 4), np.uint8)
    out[:h, :w] = a
    return out


def encode(im):
    a = bleed(pad4(np.array(im.convert('RGBA'))))
    h, w = a.shape[:2]
    return w, h, ENC.encode(RawTexture.frombytes(a.tobytes(), w, h)).tobytes()


def put(rel, im):
    """one picture"""
    w, h, data = encode(im)
    p = os.path.join(MOD, 'textures', SKIN, rel + '.dds')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    write_dds(p, w, h, b'DXT5', data)
    MAN[rel] = [w, h]


def book(rel, frames, cols=None):
    """a flip-book: frames in a grid, one clear block right and below each"""
    enc = [encode(f) for f in frames]
    w, h, _ = enc[0]
    n = len(enc)
    cw, ch = w + 4, h + 4
    cols = cols or min(n, 2048 // cw)
    rows = math.ceil(n / cols)
    assert cols * cw <= 2048 and rows * ch <= 2048 and cols * cw * rows * ch < 500000, (rel, cols * cw, rows * ch)
    bw, bh, sbw = w // 4, h // 4, cols * cw // 4
    out = bytearray(sbw * (rows * ch // 4) * 16)
    for i, (_, _, d) in enumerate(enc):
        c, r = i % cols, i // cols
        for y in range(bh):
            o = ((r * ch // 4 + y) * sbw + c * cw // 4) * 16
            out[o:o + bw * 16] = d[y * bw * 16:(y + 1) * bw * 16]
    p = os.path.join(MOD, 'textures', SKIN, rel + '_sheet.dds')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    write_dds(p, cols * cw, rows * ch, b'DXT5', bytes(out))
    ini = os.path.join(MOD, 'config', 'FORESKIN', 'Sheets', SKIN, rel + '_sheet.ini')
    os.makedirs(os.path.dirname(ini), exist_ok=True)
    with open(ini, 'w', newline='\r\n') as f:
        f.write('; made by tools/crt/export.py - do not edit\n[Sheet]\nGrid=%d,%d,%d,%d,%d,%d\n' % (n, cols, w, h, cw, ch))
    # the frames on their own too: FORESKIN takes them when sheets are switched off
    for i, (_, _, d) in enumerate(enc):
        write_dds(os.path.join(MOD, 'textures', SKIN, '%s_%d.dds' % (rel, i)), w, h, b'DXT5', d)
    MAN[rel] = [w, h, n]


def case(name, size, a=0.55, d=(4, 5), blur=4.5):
    return shadowed(small(name, size), a, d[0], d[1], blur)


def cut(im, box):
    return im.crop(tuple(int(round(v)) for v in box))


def arr(im):
    return np.asarray(im).astype(np.float32)


def pic(a):
    return Image.fromarray(a.clip(0, 255).round().astype('uint8'), 'RGBA')


def halo(im, col, r, amount, pad):
    """light round a lit part: a soft coloured rim that fades over r pixels; the picture grows by pad on every side"""
    a = arr(im)
    h, w = a.shape[:2]
    A = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.float32)
    A[pad:pad + h, pad:pad + w] = a
    m = A[..., 3] / 255
    g = np.clip(ndi.gaussian_filter(m, r) * amount * 1.6, 0, 1)
    al = m + g * (1 - m)
    rgb = (A[..., :3] * m[..., None] + np.array(col, np.float32) * (g * (1 - m))[..., None]) / np.maximum(al, 1e-3)[..., None]
    return pic(np.dstack([rgb, al * 255]))


# --------------------------------------------------------------------------------------------------------- groups
def tube_shine(w, h, a=1.0):
    """light on a standing glass tube: dark sides, a bright line left of the middle, a thin one at the right"""
    u = (np.arange(w) + 0.5) / w * 2 - 1
    dark = np.clip(np.abs(u) ** 2.6 * 0.62, 0, 1)
    lite = np.exp(-((u + 0.42) / 0.15) ** 2) * 0.50 + np.exp(-((u - 0.74) / 0.08) ** 2) * 0.20
    al = 1 - (1 - dark) * (1 - lite)
    rgb = lite / np.maximum(al, 1e-3) * 255
    y = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / 7.0, 0, 1)[:, None]
    A = al[None, :] * y * a
    return np.dstack([np.broadcast_to(rgb[None, :, None], (h, w, 3)), A * 255]).astype(np.float32)


def amber(im, g=0.70, b=0.75):
    """lit lamps come out of the renderer lemon yellow where they are brightest: back to amber. Reds stay as they are"""
    a = arr(im)
    r = a[..., 1] / np.maximum(a[..., 0], 1)                      # green against red: 0.5 orange, 1 yellow
    lit = np.clip((a[..., 0] - 90) / 90, 0, 1) * np.clip((a[..., 0] - a[..., 2] - 40) / 60, 0, 1)
    k = np.clip((r - 0.42) / 0.40, 0, 1) * lit
    a[..., 1] *= 1 - (1 - g) * k
    a[..., 2] *= 1 - (1 - b) * k
    return pic(a)


def over(im, top, x=0, y=0):
    out = im.copy()
    out.alpha_composite(top if isinstance(top, Image.Image) else pic(top), (int(x), int(y)))
    return out


def on_top(full, under, box):
    """the picture that turns `under` into `full` when it is drawn over it, inside the box"""
    a, b = arr(cut(full, box)), arr(cut(under, box))
    fa, ba = a[..., 3:] / 255, b[..., 3:] / 255
    al = np.where(ba < 0.999, 1 - (1 - fa) / np.maximum(1 - ba, 1e-3), 1.0).clip(0, 1)
    al = np.where(fa > 0.999, 1.0, al)
    # full = al * c + (1 - al) * under, the colours times their alpha
    c = (a[..., :3] * fa - b[..., :3] * ba * (1 - al)) / np.maximum(al, 1e-3)
    same = (np.abs(a - b).max(2, keepdims=True) < 1.5)
    al = np.where(same, 0, al)
    return pic(np.dstack([np.where(al > 0.02, c, 0), al * 255]))


def turned(leds):
    """the lamps in the other order, red at the bottom: for a bar that shows what is left instead of what you took in"""
    a = arr(leds)
    h = a.shape[0]
    y = np.arange(h) + 0.5
    m = (h - LED_N * LED_P) / 2
    i = np.clip(np.floor((y - m) / LED_P), 0, LED_N - 1)
    src = np.clip(y + (LED_N - 1 - 2 * i) * LED_P - 0.5, 0, h - 1)
    lo = np.floor(src).astype(int)
    hi, f = np.minimum(lo + 1, h - 1), (src - lo)[:, None, None]
    out = a.copy()
    row = (y > m) & (y < h - m)                                         # the frame round the lamps stays where it is
    out[row, 4:24] = (a[lo] * (1 - f) + a[hi] * f)[row, 4:24]
    return pic(out)


RACK_BOX = (T_RACK[0] - 8, T_RACK[1] - 10, TOWER[0], T_RACK[3] + 14)


def tower():
    base = small('tower', TOWER)
    lit = small('tower_lit', TOWER)
    liq = small('liquid', TOWER)
    vw, vt, vb = VIAL
    gh = vb - 2 - vt
    for i, x in enumerate(VIALS):
        x0 = int(x - vw / 2)
        shine = tube_shine(vw, gh)
        base = over(base, shine, x0, vt)
        v = over(cut(liq, (x0, vt, x0 + vw, vt + gh)), shine)
        put('tower/vial_%d' % i, v)
    full = shadowed(base, 0.55, 4, 5, 4.5)
    bare = shadowed(small('tower_bare', TOWER), 0.55, 4, 5, 4.5)
    put('tower/case', bare)
    put('tower/rack', on_top(full, bare, RACK_BOX))
    x0, y0, x1, y1 = T_LED
    leds = amber(cut(lit, (x0 - 1, y0, x1 + 1, y1)))
    put('tower/leds', leds)
    put('tower/leds_hp', turned(leds))
    cx, cy, r = T_LAMP
    q = 24
    a = arr(cut(lit, (cx - q, cy - q, cx + q, cy + q)))
    yy, xx = np.mgrid[0:2 * q, 0:2 * q] + 0.5 - q
    d = np.hypot(xx, yy)
    lens = np.clip(r + 1.0 - d, 0, 1)
    glow = np.exp(-((np.maximum(d - r, 0)) / 5.0) ** 2) * 0.55 * np.clip((q - d) / 6, 0, 1)
    al = np.maximum(lens, glow)
    rgb = a[..., :3] * lens[..., None] + np.array([255, 70, 24.]) * (1 - lens)[..., None]
    put('tower/lamp', pic(np.dstack([rgb, al * 255])))
    # the chest
    x0, y0, x1, y1 = T_CHEST_SCR
    w, h = x1 - x0, y1 - y0
    fade = np.ones(h)
    y = np.arange(h)
    fade *= 1 - 0.94 * np.clip((y - 166) / 18.0, 0, 1)                    # dark behind the pulse
    for n in ('body', 'lungs'):
        a = arr(load('out/scan_%s.png' % n).resize((w, h), Image.LANCZOS))
        a[..., 3] *= fade[:, None] if n == 'body' else 1
        put('tower/' + n, pic(a))
    H = load('out/scan_heart.png')
    put('tower/heart', H.resize((84, 96), Image.LANCZOS))
    big = H.resize((90, 103), Image.LANCZOS)
    c = Image.new('RGBA', (92, 104), (0, 0, 0, 0))
    c.paste(big, (1, 0))
    b = arr(c)
    b[..., :3] = np.clip(b[..., :3] * 1.18 + 10, 0, 255)
    put('tower/beat', pic(b))
    for n in ('face', 'chest', 'lcd'):
        put('tower/glass_' + n, load('out/glass_%s.png' % n))
    book('tower/ecg', [load('ph/ecg_%d.png' % i) for i in range(5)], cols=1)
    # the gap of the sweep has the colour of the empty tube there, or it would show as a black box
    a = arr(load('ph/sweep.png'))
    a[..., :3] = np.median(arr(bare)[y0 + 192:y0 + 222, x0 + 40:x1 - 40, :3].reshape(-1, 3), axis=0)
    put('tower/sweep', pic(a))
    for n in ('head', 'torso', 'larm', 'rarm', 'lleg', 'rleg'):
        put('tower/limb_' + n, load('ph/limb_%s.png' % n))
    book('tower/static', [load('ph/static_%d.png' % i) for i in range(4)])
    put('tower/nosignal', load('ph/nosignal.png'))
    put('tower/visor', load('ph/visor.png'))
    put('tower/meniscus', load('ph/meniscus.png'))
    put('tower/dot', load('ph/dot.png'))


def face():
    for who in ('courier', 'lady', 'ghoul'):
        for s in 'ab':
            book('face/%s/%s' % (who.capitalize(), s), [cut(load('face/face_%s_%s_%d.png' % (who, s, i)), (12, 0, 120, 132)) for i in range(32)], cols=8)


def glass_for(box, r, pitch=3, dark=0.22, gloss=0.18):
    x0, y0, x1, y1 = box
    return screens.overlay(x1 - x0, y1 - y0, r, pitch, dark, gloss)


def window_glass(w, h):
    """plain glass over the rounds: no lines, a slanted reflection, the shadow of the frame at the top"""
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    u, v = xx / w, yy / h
    dark = 0.55 * np.exp(-yy / 5.0) + 0.35 * np.exp(-xx / 4.0) + 0.25 * np.exp(-(w - 1 - xx) / 3.0) + 0.25 * np.exp(-(h - 1 - yy) / 2.0)
    s = (xx + yy * 0.75) / w
    lite = 0.0
    for c, wd, a in ((0.13, 0.055, 0.11), (0.215, 0.012, 0.09), (0.70, 0.085, 0.07), (0.83, 0.014, 0.05)):
        lite = lite + a / (1 + np.exp((np.abs(s - c) - wd / 2) * 420))
    lite = lite * (1 - 0.45 * v)
    dark = np.clip(dark, 0, 0.85)
    al = 1 - (1 - dark) * (1 - lite)
    rgb = np.where(al[..., None] > 1e-3, (lite / np.maximum(al, 1e-3))[..., None] * np.array([236, 240, 236.]), 0)
    return pic(np.dstack([rgb, al * 255]))


def ammo():
    put('ammo/case', case('ammo', AMMO))
    x0, y0, x1, y1 = A_WIN
    put('ammo/window', window_glass(x1 - x0, y1 - y0))
    put('ammo/glass_dig', glass_for(A_DIG, 5))
    put('ammo/glass_gly', glass_for(A_GLY, 3))
    book('ammo/clip', [load('ph/d_clip_%d.png' % i) for i in range(12)])
    book('ammo/res', [load('ph/d_res_%d.png' % i) for i in range(12)])
    book('ammo/load', [load('ph/load_%d.png' % i) for i in range(len(TAGS))], cols=8)
    put('ammo/needle', load('ph/needle.png'))
    put('ammo/melee', case('melee', MELEE))
    put('ammo/glass_mel', glass_for(M_GLY, 5))
    for n in ('cells_off', 'fuel_off', 'fuel_on'):
        put('ammo/' + n, small(n, (390, 70)))
    for n in ('ec', 'mf', 'ecp', 'alien'):
        put('ammo/cells_' + n, small('cells_' + n, (390, 70)))


def rows():
    for p in sorted(glob.glob(os.path.join(WORK, 'rows', '*_[ab].png'))):
        put('ammo/row/' + os.path.basename(p)[:-4], Image.open(p).convert('RGBA'))


def months():
    """the twelve month names as the calendar's red head prints them: 48 x 16, white"""
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(phosphor.FONTS, 'barlow-condensed-700.ttf'), 56)
    out = []
    for m in 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split():
        im = Image.new('L', (48 * 4, 16 * 4), 0)
        d = ImageDraw.Draw(im)
        x = 0
        w = sum(d.textlength(c, font=f) for c in m) + 5 * 2
        x = (48 * 4 - w) / 2
        for c in m:
            d.text((x, 32 + 21), c, font=f, fill=255, anchor='ls')
            x += d.textlength(c, font=f) + 5
        out.append(phosphor.white(np.asarray(im.resize((48, 16), Image.BOX)).astype(float) / 255 * 0.96))
    return out


def clock():
    put('clock/case', case('clock', CLOCK))
    lit = amber(small('clock_lit', CLOCK), 0.76)
    x0, y0, x1, y1 = C_DAYS
    pw = (x1 - x0) / 7
    fr = []
    for i in range(7):
        a = arr(cut(lit, (x0, y0 - 2, x1, y1 + 2)))
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]] + 0.5
        cell = (np.abs(xx - (i + 0.5) * pw) < pw / 2 - 2.6) & (np.abs(yy - a.shape[0] / 2) < a.shape[0] / 2 - 2.6)
        # the lamp is what is bright in its cell (and the letters on it); round it only its light
        hot = ndi.binary_fill_holes(cell & (a[..., 0] > 130)).astype(np.float32)
        lamp = ndi.gaussian_filter(hot, 0.45)
        e = np.minimum(np.minimum(xx, a.shape[1] - xx), np.minimum(yy, a.shape[0] - yy))
        g = np.clip(ndi.gaussian_filter(hot, 3.4) * 0.85, 0, 1) * np.clip(e / 3, 0, 1)
        al = 1 - (1 - lamp) * (1 - g * 0.55)
        rgb = (a[..., :3] * lamp[..., None] + np.array([255, 128, 34.]) * (al - lamp)[..., None]) / np.maximum(al, 1e-3)[..., None]
        fr.append(pic(np.dstack([rgb, al * 255])))
    book('clock/days', fr, cols=1)
    book('clock/digit', [load('ph/d_clock_%d.png' % i) for i in range(12)])
    put('clock/colon', load('ph/colon.png'))
    put('clock/glass', glass_for(C_WIN, 7))
    put('clock/cal', load('paper/calendar.png'))
    book('clock/month', months())


def level(im, y0, y1):
    """the light falls off towards the foot of the board: take that out of the rows between y0 and y1, so that any number of
    them can stand between head and foot without a seam"""
    a = arr(im)
    h, w = a.shape[:2]
    out = a.copy()
    for box in ((10, 18), (30, w - 30), (w - 18, w - 10)):                      # wood left, paper, wood right
        m = ndi.gaussian_filter1d(np.median(a[:, box[0]:box[1], :3].mean(2), axis=1), 9, mode='nearest')
        ref = m[y0]
        gain = np.ones(h)
        gain[y0:y1] = ref / m[y0:y1]
        q = np.arange(h - y1)
        gain[y1:] = 1 + (ref / m[y1] - 1) * np.clip(1 - q / 26.0, 0, 1)
        x = np.arange(w) + 0.5
        c = (box[0] + box[1]) / 2
        k = {10: np.clip((22 - x) / 4, 0, 1), 30: np.clip((x - 18) / 4, 0, 1) * np.clip((w - 18 - x) / 4, 0, 1), w - 18: np.clip((x - w + 22) / 4, 0, 1)}[box[0]]
        out[..., :3] += a[..., :3] * ((gain - 1)[:, None] * k[None, :])[..., None]
    return pic(out)


def paper():
    put('log/printer', case('printer', PRN))
    put('log/page', load('paper/card.png'))
    put('log/end', load('paper/card_end.png'))
    book('log/glyph', [load('paper/glyph_%d.png' % i) for i in range(12)])
    book('log/reel', [load('paper/reel_%d.png' % i) for i in range(12)])
    H = CLIP_HEAD + CLIP_LINE * CLIP_LINES + CLIP_FOOT
    b = level(shadowed(small('clipboard', (CLIP_W, H)), 0.5, 3, 4, 3.5), CLIP_HEAD, H - CLIP_FOOT)
    put('quest/head', cut(b, (0, 0, CLIP_W, CLIP_HEAD)))
    put('quest/sheet', cut(b, (0, CLIP_HEAD, CLIP_W, H - CLIP_FOOT + CLIP_LAP)))
    f = arr(cut(b, (0, H - CLIP_FOOT, CLIP_W, H)))
    t = (np.arange(CLIP_LAP) + 0.5) / CLIP_LAP
    f[:CLIP_LAP, :, 3] *= np.where(f[:CLIP_LAP, :, 3] > 250, (t * t * (3 - 2 * t))[:, None], 0)        # (the shadow beside the board: the sheet has it)
    put('quest/foot', pic(f))
    book('quest/box', [load('paper/box_%d.png' % i) for i in range(3)])
    put('quest/strike', load('paper/strike.png'))
    book('quest/strikes', [load('paper/strikes_%d.png' % i) for i in range(4)])
    for i in (0, 1):
        put('rx/label_%d' % i, load('paper/rx_%d.png' % i))
    put('banner/telegram', load('paper/telegram.png'))
    put('banner/stamp_ok', load('paper/stamp_ok.png'))
    put('banner/stamp_fail', load('paper/stamp_fail.png'))
    put('xp/tape', load('paper/xp_tape.png'))
    put('xp/punch', load('paper/xp_punch.png'))


def inner_shadow(im, win, side=26, top=7, bottom=2.5):
    """the paper bends away at both ends and lies in the shadow of the upper rail: drawn on the case, over the paper"""
    x0, y0, x1, y1 = win
    a = arr(im)
    h, w = y1 - y0, x1 - x0
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    e = np.minimum(xx, w - xx)
    d = 0.92 * np.clip(1 - e / side, 0, 1) ** 2.2
    d = 1 - (1 - d) * (1 - 0.50 * np.exp(-yy / top * 1.6)) * (1 - 0.28 * np.exp(-(h - yy) / bottom)) * (1 - 0.30 * np.exp(-xx / 7))
    reg = a[y0:y1, x0:x1]
    al = reg[..., 3] / 255
    A = al + d * (1 - al)
    reg[..., :3] = np.where(A[..., None] > 1e-3, reg[..., :3] * al[..., None] / np.maximum(A, 1e-3)[..., None], 0)
    reg[..., 3] = A * 255
    a[y0:y1, x0:x1] = reg
    return pic(a)


def ink_marks():
    """the compass pictures of the EFT skin (ImBald's own), stamped in ink at the size they are used"""
    from make_sheets import read_dds
    src = os.path.join(HERE, '..', '..', 'eft', 'textures', 'FORESKIN', 'Skins', 'EFT', 'markers')
    out = []
    for i in range(1, 20):
        im = np.asarray(Image.open(os.path.join(src, '%d.dds' % i)).convert('RGBA')).astype(float)
        m = im[..., 3] / 255 * np.clip((im[..., :3].mean(2) - 60) / 120, 0, 1)     # white = the drawing, black = its rim
        ys, xs = np.where(m > 0.3)
        m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        s = max(m.shape)
        q = np.zeros((s, s))
        q[(s - m.shape[0]) // 2:(s - m.shape[0]) // 2 + m.shape[0], (s - m.shape[1]) // 2:(s - m.shape[1]) // 2 + m.shape[1]] = m
        k = 24 if i < 19 else 16
        big = np.asarray(Image.fromarray((q * 255).astype('uint8')).resize((k * 6, k * 6), Image.LANCZOS)).astype(float) / 255
        r = np.random.default_rng(i)
        n = ndi.zoom(r.normal(0, 1, (k, k)), 6, order=3)
        big = np.clip((ndi.gaussian_filter(big, 1.6) + 0.055 * n - 0.40) * 5, 0, 1) * np.clip(0.95 - 0.13 * np.clip(n, 0, 2), 0, 1)
        a = big.reshape(k, 6, k, 6).mean((1, 3))
        full = np.zeros((32, 32))
        o = (32 - k) // 2
        full[o:o + k, o:o + k] = a
        out.append(phosphor.white(full))
    return out


def compass():
    put('compass/case', inner_shadow(case('compass', CMP), CMP_WIN))
    s = load('paper/compass_strip.png')
    put('compass/strip', s)
    for i, m in enumerate(ink_marks()):
        put('compass/marks/%d' % (i + 1), m)


def sneak():
    put('sneak/case', inner_shadow(case('polygraph', SNK), SNK_WIN))
    put('sneak/paper', load('paper/snk_paper.png'))
    for lv in range(4):
        book('sneak/trace_%d' % lv, [load('paper/trace_%d.png' % (lv * 32 + i)) for i in range(32)], cols=4)
    # the red lamp of the machine, lit
    put('sneak/lamp', pic(np.dstack([np.zeros((24, 24, 3)) + np.array([255, 60, 26.]), arr(phosphor.dot(24))[..., 3]])))


def misc():
    e, l = small('enemy', ENM), small('enemy_lit', ENM)
    put('enemy/strip', shadowed(e, 0.5, 1, 2, 1.6))
    x, y, sw, sh, p, n = ENM_LED
    m = arr(amber(l))
    m[:, :x - 2] = 0
    m[:, int(x + p * (n - 1) + sw + 2):] = 0
    m[:y - 1] = 0
    m[y + sh + 1:] = 0
    put('enemy/lit', pic(m))


def prompt():
    """the tiny tube over a thing (60 x 60) and the round place of the badge beside it (30 x 30)"""
    k = 6

    def rr(n, box, r):
        """distance to a rounded rectangle, minus inside, in pixels"""
        yy, xx = (np.mgrid[0:n * k, 0:n * k] + 0.5) / k
        cx, cy, hw, hh = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, (box[2] - box[0]) / 2, (box[3] - box[1]) / 2
        qx, qy = np.abs(xx - cx) - hw + r, np.abs(yy - cy) - hh + r
        return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r, xx, yy

    def small_(rgb, al, n):
        a = np.dstack([rgb * al[..., None], al * 255]).reshape(n, k, n, k, 4).mean((1, 3))
        return pic(np.dstack([a[..., :3] * 255 / np.maximum(a[..., 3:], 1e-3), a[..., 3]]))
    n = 60
    d, xx, yy = rr(n, (3, 2, 55, 54), 9)
    i, _, _ = rr(n, (9.5, 8.5, 48.5, 47.5), 6.5)
    r = np.random.default_rng(3)
    grain = ndi.gaussian_filter(r.normal(0, 1, d.shape), 2.2 * k)
    grain = grain / grain.std()
    base = np.array([84, 78, 62.])[None, None] * (1.10 - 0.0065 * yy + 0.035 * grain)[..., None]
    gy, gx = np.gradient(d)
    lit = -(gx + gy * 1.4) * k / 1.7
    edge = np.exp(-((d + 1.3) / 1.2) ** 2)
    lip = np.exp(-((i - 1.2) / 1.1) ** 2)
    base = base * (1 + 0.55 * lit * edge - 0.55 * lit * lip)[..., None]
    base = np.where((i < 0)[..., None], np.array([15, 9, 5.]) * (1.6 - 0.9 * np.clip(np.hypot(xx - 29, yy - 28) / 20, 0, 1))[..., None], base)
    dark = np.exp(-(np.maximum(-i, 0) / 2.0)) * (i < 0)
    base = base * (1 - 0.75 * dark)[..., None]
    for sx, sy in ((7, 6), (51, 6), (7, 50), (51, 50)):                 # four small screws
        q = np.hypot(xx - sx, yy - sy)
        base = np.where((q < 1.7)[..., None], (np.array([150, 142, 122.]) * (0.9 + 0.25 * (sy - yy + sx - xx) / 2)[..., None]), base)
        base = np.where(((q < 1.7) & (np.abs((xx - sx) * 0.7 + (yy - sy) * 0.7) < 0.35))[..., None], np.array([40, 36, 30.]), base)
    put('prompt/tube', shadowed(small_(base.clip(0, 255), np.clip(0.5 - d * k, 0, 1), n), 0.6, 1.5, 2, 1.8))
    g = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    g.paste(screens.overlay(40, 40, 6, 3, 0.24, 0.20), (9, 8))
    put('prompt/glass', g)
    n = 30
    yy, xx = (np.mgrid[0:n * k, 0:n * k] + 0.5) / k
    q = np.hypot(xx - 14, yy - 14)
    lit = ((14 - xx) + (14 - yy) * 1.4) / np.maximum(q, 1) / 1.7
    base = np.where((q > 10.6)[..., None], np.array([92, 86, 70.]) * (1 + 0.45 * lit)[..., None], np.array([18, 11, 6.])[None, None] * (1.5 - q / 14)[..., None])
    put('prompt/badge', shadowed(small_(base.clip(0, 255), np.clip((13 - q) * k + 0.5, 0, 1), n), 0.55, 1, 1.5, 1.2))


GROUPS = dict(prompt=prompt, tower=tower, face=face, ammo=ammo, rows=rows, clock=clock, paper=paper, compass=compass, sneak=sneak, misc=misc)

if __name__ == '__main__':
    WORK, MOD = sys.argv[1], sys.argv[2]
    for g in (sys.argv[3:] or GROUPS):
        MAN.clear()
        GROUPS[g]()
        print(g, len(MAN))
