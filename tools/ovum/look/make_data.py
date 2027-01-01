#!/usr/bin/env python3
"""O.V.U.M. 0.57 art for DATA (NOTES / CHALLENGES / RADIO) and OVERALL's RECORDS / REPUTATION, all drawn here.
usage: python3 make_data.py   -> art/nav_data dt_* nt_* ch_* rd_* kr_* .png

Icons are white on nothing (the look tints them), 96 x 96, drawn 8 times bigger and scaled down."""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, 'art')
S = 8


def icon(name, draw, n=96):
    m = Image.new('L', (n * S, n * S), 0)
    d = ImageDraw.Draw(m)

    class Pen:
        """the draw commands in icon units; v = 255 paints, 0 cuts out"""
        def poly(self, p, v=255):
            d.polygon([(x * S, y * S) for x, y in p], fill=v)

        def box(self, x0, y0, x1, y1, v=255):
            d.rectangle((x0 * S, y0 * S, x1 * S - 1, y1 * S - 1), fill=v)

        def disc(self, x, y, r, v=255):
            d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=v)

        def ring(self, x, y, r, w, v=255):
            d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), outline=v, width=int(w * S))

        def arc(self, x, y, r, w, a0, a1, v=255):
            d.arc(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), a0, a1, fill=v, width=int(w * S))

        def line(self, p, w, v=255):
            d.line([(x * S, y * S) for x, y in p], fill=v, width=int(w * S))
    draw(Pen())
    a = m.resize((n, n), Image.LANCZOS)
    Image.merge('RGBA', [Image.new('L', (n, n), 255)] * 3 + [a]).save(os.path.join(ART, name + '.png'))


def cut(x0, y0, x1, y1, c):
    """a box with cut corners (O.V.U.M.'s nav icons have them)"""
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]


def star(cx, cy, r, k=.42, turn=0.0):
    return [(cx + (r if i % 2 == 0 else r * k) * math.sin(i * math.pi / 5 + turn),
             cy - (r if i % 2 == 0 else r * k) * math.cos(i * math.pi / 5 + turn)) for i in range(10)]


# ------------------------------------------------------------------ the icons
def tape(p):
    p.poly(cut(8, 18, 88, 78, 7))
    p.box(18, 28, 78, 56, 0)
    p.box(18, 28, 78, 33)
    for x in (34, 62):
        p.disc(x, 44, 8.5)
        p.disc(x, 44, 3.4, 0)
    p.box(43, 41, 53, 47)
    p.poly([(28, 78), (33, 64), (63, 64), (68, 78)], 0)
    p.poly([(33, 78), (36.5, 68), (59.5, 68), (63, 78)])


def sheet(p):
    p.poly([(18, 8), (60, 8), (78, 26), (78, 88), (18, 88)])
    p.poly([(60, 8), (60, 26), (78, 26)], 0)
    p.poly([(63.5, 14), (63.5, 22.5), (72, 22.5)])
    for y, x1 in ((38, 68), (50, 68), (62, 68), (74, 52)):
        p.box(28, y, x1, y + 5, 0)


def frame(p):
    p.poly(cut(8, 16, 88, 80, 5))
    p.box(15, 23, 81, 73, 0)
    p.poly([(19, 69), (38, 42), (50, 58), (58, 48), (77, 69)])
    p.disc(64, 35, 5.5)


def challenge(p):
    p.disc(48, 42, 34)
    p.disc(48, 42, 28.5, 0)
    p.poly(star(48, 43, 23))
    p.poly([(30, 70), (22, 92), (33, 87), (40, 94), (45, 75)])
    p.poly([(66, 70), (74, 92), (63, 87), (56, 94), (51, 75)])


def mast(p):
    p.poly([(44.5, 40), (51.5, 40), (64, 90), (56, 90), (48, 56), (40, 90), (32, 90)])
    p.box(38, 70, 58, 75)
    p.disc(48, 34, 7.5)
    for r in (18, 30):
        p.arc(48, 34, r, 5.5, -48, 48)
        p.arc(48, 34, r, 5.5, 132, 228)


def skull(p):
    p.disc(48, 39, 31)
    p.poly([(28, 58), (68, 58), (68, 72), (64, 84), (32, 84), (28, 72)])
    for x in (35, 61):
        p.disc(x, 43, 9.5, 0)
    p.poly([(48, 52), (54, 64), (42, 64)], 0)
    for x in (39, 48, 57):
        p.box(x - 1.8, 71, x + 1.8, 86, 0)


def aim(p):
    p.ring(48, 48, 31, 6)
    for a, b in (((48, 6), (48, 33)), ((48, 63), (48, 90)), ((6, 48), (33, 48)), ((63, 48), (90, 48))):
        p.line([a, b], 6)
    p.disc(48, 48, 5)


def burst(p):
    out = []
    for i in range(20):
        r = (43 if i % 4 == 0 else 34) if i % 2 == 0 else 20
        out.append((48 + r * math.sin(i * math.pi / 10), 48 - r * math.cos(i * math.pi / 10)))
    p.poly(out)
    p.poly(star(48, 48, 13, .5, math.pi / 5), 0)


def pin(p):
    p.disc(48, 36, 27)
    p.poly([(23.5, 47), (72.5, 47), (48, 90)])
    p.disc(48, 36, 11, 0)


def pill(p):
    a = math.pi / 4
    c, s = math.cos(a), math.sin(a)
    at = lambda u, v: (48 + u * c + v * s, 48 - u * s + v * c)
    for u in (-22, 22):
        x, y = at(u, 0)
        p.disc(x, y, 17)
    p.poly([at(-22, -17), at(22, -17), at(22, 17), at(-22, 17)])
    x, y = at(22, 0)
    p.disc(x, y, 11, 0)
    p.poly([at(3, -11), at(22, -11), at(22, 11), at(3, 11)], 0)


def take(p):
    p.poly([(41, 8), (55, 8), (55, 38), (71, 38), (48, 62), (25, 38), (41, 38)])
    p.poly([(10, 54), (22, 54), (22, 76), (74, 76), (74, 54), (86, 54), (86, 88), (10, 88)])


def tally(p):
    for x in (18, 34, 50, 66):
        p.line([(x + 3, 14), (x, 82)], 7)
    p.line([(8, 68), (86, 26)], 7)


def wrench(p):
    a = math.pi / 4
    c, s = math.cos(a), math.sin(a)
    at = lambda u, v: (48 + u * c + v * s, 48 - u * s + v * c)
    p.poly([at(-30, -8), at(24, -8), at(24, 8), at(-30, 8)])
    x, y = at(27, 0)
    p.disc(x, y, 20)
    p.poly([at(24, -7.5), at(54, -9), at(54, 9), at(24, 7.5)], 0)
    x, y = at(-31, 0)
    p.disc(x, y, 14)
    p.disc(x, y, 5.6, 0)


def loop(p):
    p.arc(48, 48, 34, 8, 200, 350)
    p.arc(48, 48, 34, 8, 20, 170)
    p.poly([(88, 24), (86, 54), (62, 40)])
    p.poly([(8, 72), (10, 42), (34, 56)])


def icons():
    for name, draw in (('ch_kill', skull), ('ch_hit', aim), ('ch_damage', burst), ('ch_place', pin), ('ch_use', pill),
                       ('ch_get', take), ('ch_count', tally), ('ch_craft', wrench), ('ch_again', loop)):
        icon(name, draw)
    icon('nav_data', tape)
    icon('dt_tape', tape)
    icon('dt_note', sheet)
    icon('dt_pic', frame)
    icon('dt_chal', challenge)
    icon('dt_radio', mast)
    icon('ch_star', lambda p: p.poly(star(48, 51, 44)))
    icon('dt_dot', lambda p: p.disc(48, 48, 40))

    def play(p):
        p.poly([(26, 14), (80, 48), (26, 82)])

    def stop(p):
        p.poly(cut(20, 20, 76, 76, 4))
    icon('dt_play', play)
    icon('dt_stop', stop)

    def reel(p):
        p.disc(48, 48, 44)
        p.disc(48, 48, 38, 0)
        p.disc(48, 48, 20)
        p.disc(48, 48, 8, 0)
        for i in range(6):
            a = i * math.pi / 3
            p.line([(48 + 7 * math.cos(a), 48 + 7 * math.sin(a)), (48 + 13 * math.cos(a), 48 + 13 * math.sin(a))], 3.4, 0)
        for i in range(3):
            a = i * 2 * math.pi / 3 + .5
            p.line([(48 + 19 * math.cos(a), 48 + 19 * math.sin(a)), (48 + 40 * math.cos(a), 48 + 40 * math.sin(a))], 4.6)
    icon('dt_reel', reel)

    # the needle's head on the dial and karma's pointer
    icon('dt_point', lambda p: p.poly([(48, 84), (14, 18), (82, 18)]))


# ------------------------------------------------------------------ plates
def noise(w, h, cell, seed, order=Image.BICUBIC):
    rng = np.random.default_rng(seed)
    t = Image.fromarray(rng.random((max(2, h // cell + 2), max(2, w // cell + 2))).astype(np.float32))
    return np.asarray(t.resize((w, h), order), np.float32)


def save(name, rgb, a):
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 1) * 255])
    Image.fromarray((out + .5).astype(np.uint8), 'RGBA').save(os.path.join(ART, name + '.png'))


def paper(name='nt_paper', w=1566, h=1047):
    """a worn sheet (light): fibres, stains, folds, a torn edge, two holes at the left. The look tints it."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 226 + (noise(w, h, 260, 1) - .5) * 26 + (noise(w, h, 60, 2) - .5) * 12 + (noise(w, h, 6, 3) - .5) * 9 \
        + (noise(w, h, 2, 4, Image.BILINEAR) - .5) * 12
    # fibres: short bright and dark strokes
    f = Image.new('L', (w, h), 128)
    d = ImageDraw.Draw(f)
    rng = np.random.default_rng(5)
    for _ in range(2600):
        a, l = rng.random() * math.pi, 6 + rng.random() * 22
        px, py = rng.random() * w, rng.random() * h
        d.line([(px, py), (px + math.cos(a) * l, py + math.sin(a) * l)], fill=int(128 + (rng.random() - .5) * 60))
    v += (np.asarray(f.filter(ImageFilter.GaussianBlur(.7)), np.float32) - 128) * .16
    # folds: two across, one down
    for pos, axis in ((h * .335, 0), (h * .668, 0), (w * .5, 1)):
        t = (y if axis == 0 else x) - pos + (noise(w, h, 90, int(pos)) - .5) * 5
        v += np.exp(-(t / 1.6) ** 2) * -20 + np.exp(-((t - 3) / 2.4) ** 2) * 11 + np.exp(-(t / 26) ** 2) * -5
    # stains towards the edges
    e = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y))
    v -= np.exp(-e / 34) * 34 * (.45 + noise(w, h, 40, 8))
    s = np.clip((noise(w, h, 200, 9) - .66) * 4, 0, 1)
    v -= s * 15
    warm = np.stack([v, v * .985 - s * 3, v * .915 - s * 9 - np.exp(-e / 60) * 9], -1)
    # the torn edge
    r = 3 + noise(w, h, 9, 10) * 6 + noise(w, h, 34, 11) * 5
    a = np.clip((e - r) / 1.8, 0, 1)
    for hy in (h * .2, h * .8):
        rr = np.hypot(x - 42, y - hy)
        a *= np.clip((rr - 13) / 1.6, 0, 1)
        warm -= (np.exp(-((rr - 15) / 4) ** 2) * 30)[..., None]
    save(name, warm, a)


def screen(name, w, h, col, seed):
    """a dark glass with a graticule (the radio's scope)"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2)
    r2 = cx ** 2 * .6 + cy ** 2 * .9
    v = np.clip(1.05 - r2 * .72, .18, 1)
    base = np.array(col, np.float32)
    rgb = base * v[..., None] * .16 + np.array([4, 7, 7])
    line = np.zeros((h, w), np.float32)
    step = h / 8
    n = int(w / 2 / step) + 1
    for i in range(-n, n + 1):
        t = np.abs(x - (w / 2 + i * step))
        line = np.maximum(line, np.clip(1.1 - t, 0, 1) * (.62 if i else 1))
    for i in range(-4, 5):
        t = np.abs(y - (h / 2 + i * step))
        line = np.maximum(line, np.clip(1.1 - t, 0, 1) * (.62 if i else 1))
    # small ticks on the two axes
    tick = step / 5
    onx = (np.abs(y - h / 2) < 5) & (np.abs((x - w / 2 + tick * .5) % tick - tick * .5) < 1)
    ony = (np.abs(x - w / 2) < 5) & (np.abs((y - h / 2 + tick * .5) % tick - tick * .5) < 1)
    line = np.maximum(line, (onx | ony) * .9)
    rgb += (base * .42)[None, None] * (line * v * .62)[..., None]
    rgb += (noise(w, h, 3, seed) - .5)[..., None] * 3
    save(name, rgb, np.full((h, w), .94, np.float32))


def wave(name, w, h, parts, thick, seed):
    """a line that closes on itself after w pixels (so it can roll on without an end): sum of whole waves"""
    ss = 3
    W, H = w * ss, h * ss
    t = np.arange(W + 1) / W * 2 * math.pi
    rng = np.random.default_rng(seed)
    v = np.zeros_like(t)
    for n, k in parts:
        v += k * np.sin(n * t + rng.random() * 6.28)
    env = .62 + .38 * np.sin(2 * t + 1) * np.sin(3 * t + 2)
    v = v * env
    v = v / np.abs(v).max() * .86
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    pts = [(i, H / 2 - v[i % W] * H / 2) for i in range(-60, W + 61, 2)]
    d.line(pts, fill=255, width=int(thick * ss), joint='curve')
    core = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255
    # the glow wraps round the seam
    wide = np.concatenate([core[:, -40:], core, core[:, :40]], 1)
    g = Image.fromarray((wide * 255).astype(np.uint8))
    glow = np.asarray(g.filter(ImageFilter.GaussianBlur(7)), np.float32)[:, 40:-40] / 255
    glow2 = np.asarray(g.filter(ImageFilter.GaussianBlur(2.2)), np.float32)[:, 40:-40] / 255
    a = np.clip(core + glow2 * .55 + glow * .75, 0, 1)
    save(name, np.full((h, w, 3), 255, np.float32), a)


def dial(name='rd_dial', w=1494, h=111, side=24):
    """the tuning scale (996 x 74 units at 1.5 px): aged glass lit from behind, long marks at the tenths, middle ones at the
    halves. The scale 0 .. 1 runs from `side` px to w - side."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    lit = .62 + .42 * np.exp(-((x - w / 2) / (w * .36)) ** 2)
    lit *= 1 - .42 * np.exp(-y / 9) - .16 * np.exp(-(h - 1 - y) / 7)
    lit *= 1 - .3 * np.exp(-np.minimum(x, w - 1 - x) / 26)
    v = lit + (noise(w, h, 120, 31) - .5) * .09 + (noise(w, h, 3, 32) - .5) * .045
    rgb = np.array((222, 208, 166), np.float32) * v[..., None]
    a = np.zeros((h, w), np.float32)
    n, foot = 100, h - 22
    for i in range(n + 1):
        cx = side + i * (w - 2 * side) / n
        l = 40 if i % 10 == 0 else 28 if i % 5 == 0 else 17
        k = .95 if i % 10 == 0 else .75 if i % 5 == 0 else .5
        c = np.clip((1.9 if i % 10 == 0 else 1.5) - np.abs(np.arange(w) - cx), 0, 1) * k
        a[foot - l:foot] = np.maximum(a[foot - l:foot], c)
    a[foot:foot + 2, side - 6:w - side + 6] = .8
    ink = np.array((50, 42, 30), np.float32)
    rgb = rgb * (1 - a[..., None]) + ink * a[..., None]
    # a dark metal lip round it
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    lip = np.clip(3.2 - e, 0, 1)[..., None]
    rgb = rgb * (1 - lip) + np.array((38, 36, 32), np.float32) * lip
    save(name, rgb, np.ones((h, w), np.float32))


def karma(name='kr_scale', w=1200, h=24):
    """very evil (red) - neutral (steel) - very good (blue-green), with a dark mark at each step"""
    x = np.linspace(-1, 1, w)[None, :, None]
    evil, mid, good = (np.array(c, np.float32) for c in ((206, 70, 52), (150, 156, 150), (112, 190, 178)))
    t = np.abs(x)
    rgb = np.where(x < 0, mid * (1 - t) + evil * t, mid * (1 - t) + good * t)
    rgb = np.repeat(rgb, h, 0) * np.linspace(1.08, .78, h)[:, None, None]
    a = np.ones((h, w), np.float32)
    for s in (-.75, -.25, .25, .75):         # the game's own steps: -750 -250 250 750
        a *= 1 - np.clip(2.2 - np.abs(np.arange(w) - (s + 1) / 2 * (w - 1)), 0, 1) * .8
    save(name, rgb, a)


def shell(name='dt_shell', w=366, h=222):
    """a cassette's shell (122 x 74 units at 3 px): the two reels are their own tiles at 27, 20 and 67, 20 (28 x 28)"""
    k = 4
    im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = lambda pts: [(x * 3 * k, y * 3 * k) for x, y in pts]
    box = lambda x0, y0, x1, y1, r, c: d.rounded_rectangle((x0 * 3 * k, y0 * 3 * k, x1 * 3 * k, y1 * 3 * k), r * 3 * k, fill=c)
    d.polygon(p(cut(0, 0, 122, 74, 4)), fill=(26, 28, 28, 255))
    d.polygon(p(cut(1, 1, 121, 73, 3.6)), fill=(74, 77, 74, 255))
    d.polygon(p(cut(2, 2, 120, 72, 3.2)), fill=(50, 53, 52, 255))
    # the label: worn paper, two stripes
    box(9, 6, 113, 54, 2.5, (199, 193, 170, 255))
    box(9, 6, 113, 10.5, 2, (176, 96, 58, 255))
    box(9, 12, 113, 13.4, 0, (176, 96, 58, 255))
    # the window the reels sit in, the tape between them
    box(23, 17, 99, 51, 5, (58, 58, 52, 255))
    box(24, 18, 98, 50, 4.4, (16, 17, 17, 255))
    d.ellipse([v * 3 * k for v in (22.5 + 2, 15.5 + 2, 59.5 - 2, 52.5 - 2)], fill=(47, 34, 26, 255))
    d.ellipse([v * 3 * k for v in (70, 23, 92, 45)], fill=(47, 34, 26, 255))
    box(56, 24, 66, 44, 1, (36, 38, 38, 255))
    # the foot with its holes, the screws
    d.polygon(p([(27, 72), (32, 58), (90, 58), (95, 72)]), fill=(38, 40, 40, 255))
    for x in (39, 61, 83):
        d.ellipse([v * 3 * k for v in (x - 2.4, 63 - 2.4, x + 2.4, 63 + 2.4)], fill=(12, 13, 13, 255))
    for x, y in ((5.4, 5.4), (116.6, 5.4), (5.4, 68.6), (116.6, 68.6)):
        d.ellipse([v * 3 * k for v in (x - 1.7, y - 1.7, x + 1.7, y + 1.7)], fill=(112, 116, 112, 255))
        d.line(p([(x - 1.1, y - 1.1), (x + 1.1, y + 1.1)]), fill=(30, 32, 32, 255), width=2 * k)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    rgb = a[..., :3] + (noise(w, h, 5, 21) - .5)[..., None] * 15 + (noise(w, h, 40, 22) - .5)[..., None] * 16
    rgb *= np.linspace(1.12, .86, h)[:, None, None]
    save(name, rgb, a[..., 3] / 255)


def main():
    icons()
    shell()
    paper()
    screen('rd_screen', 1536, 570, (150, 206, 188), 3)
    wave('rd_wave_a', 1024, 256, ((3, 1), (7, .6), (11, .42), (17, .25), (29, .16)), 3.2, 4)
    wave('rd_wave_b', 1024, 256, ((2, .9), (5, .7), (13, .35), (19, .2)), 2.4, 9)
    dial()
    karma()


if __name__ == '__main__':
    main()
