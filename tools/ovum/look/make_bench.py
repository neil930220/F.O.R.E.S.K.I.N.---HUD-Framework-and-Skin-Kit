#!/usr/bin/env python3
"""O.V.U.M. 0.59 art for the bench windows (REPAIR, WEAPON MODS), all drawn here.
usage: python3 make_bench.py   -> art/be_*.png"""
import math
from make_data import icon


def wrench(p):
    # an open-end spanner lying from bottom left to top right
    a = math.radians(-45)
    ca, sa = math.cos(a), math.sin(a)
    t = lambda x, y: (48 + x * ca - y * sa, 48 + x * sa + y * ca)
    p.poly([t(-30, -8), t(24, -8), t(24, 8), t(-30, 8)])
    for s, r in ((1, 20), (-1, 16)):
        p.disc(*t(s * 32, 0), r)
        g = 8 if s > 0 else 6
        p.poly([t(s * 26, -g), t(s * 60, -g - 2), t(s * 60, g + 2), t(s * 26, g)], 0)


def mod(p):
    # a rail with three teeth, a screw going in from above
    p.box(10, 62, 86, 78)
    for x in (10, 34, 58):
        p.box(x + 2, 52, x + 18, 62)
    p.poly([(38, 10), (58, 10), (58, 20), (38, 20)])
    p.box(43, 20, 53, 42)
    p.poly([(38, 34), (58, 34), (48, 46)])


def to(p):
    p.poly([(20, 14), (36, 14), (74, 48), (36, 82), (20, 82), (56, 48)])


def box(p):
    p.box(10, 10, 86, 86)
    p.box(17, 17, 79, 79, 0)


def check(p):
    p.poly([(22, 48), (30, 40), (43, 53), (67, 27), (75, 35), (43, 70)])


if __name__ == '__main__':
    for n, f in (('wrench', wrench), ('mod', mod), ('to', to), ('box', box), ('check', check)):
        icon('be_' + n, f)
        print('art/be_%s.png' % n)
