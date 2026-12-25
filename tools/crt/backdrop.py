"""A desert road to stand the HUD in front of, for the preview pictures only (nothing of it goes into the skin). Not the game, just
something with the same light. Blender's Python module, Cycles on the CPU.

    python backdrop.py <day|night> <out.png> [size in %, 100 = 1640 x 720]      wide enough to turn the head by 20 degrees"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np

from bl import NT, add, srgb

W, H = 1640, 720                     # half size; the middle 1280 are the screen, 75 degrees wide
FOV = 75.0
rng = np.random.default_rng(5)
random.seed(5)


# ---- ground
def lattice(seed, n=64):
    return np.random.default_rng(seed).random((n, n))


def noise(x, y, scale, seed):
    """smooth value noise, 0 .. 1"""
    g = lattice(seed)
    n = len(g)
    u, v = np.asarray(x) / scale + 1000.0, np.asarray(y) / scale + 1000.0
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
    f = lambda p, q: g[p % n, q % n]
    return (f(i, j) * (1 - a) + f(i + 1, j) * a) * (1 - b) + (f(i, j + 1) * (1 - a) + f(i + 1, j + 1) * a) * b


def step(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def road(y):
    """middle of the road, metres right of the camera"""
    return 3.6 + 9.0 * np.sin(np.asarray(y) / 95.0) ** 2


def ground(x, y):
    d = np.abs(np.asarray(x) - road(y))
    off = step(2.6, 7.5, d)
    h = (noise(x, y, 1.1, 1) - 0.5) * 0.07 + (noise(x, y, 4.3, 2) - 0.5) * 0.30 + (noise(x, y, 17, 3) - 0.45) * 1.3 * step(8, 30, d)
    h = h + noise(x, y, 70, 4) ** 2 * 22 * step(35, 190, d)
    return h * off - 0.05 * (1 - off)


def terrain():
    t = np.linspace(-1, 1, 330)
    xs = np.sign(t) * (np.abs(t) ** 2.6) * 420
    s = np.linspace(0, 1, 330)
    ys = -4 + s ** 2.4 * 620
    X, Y = np.meshgrid(xs + 2.0, ys)
    Z = ground(X, Y)
    n = X.shape[1]
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange((X.shape[0] - 1) * n).reshape(-1, n)[:, :-1].ravel()
    f = np.stack([i, i + 1, i + n + 1, i + n], -1)
    return v.tolist(), f.tolist()


def haze(t, shader, col, dist, most=0.94):
    """air in front of far things"""
    cam = t.n('CameraData')
    k = t.math('SUBTRACT', 1.0, t.math('POWER', 2.718, t.math('DIVIDE', cam.outputs['View Distance'], -dist)))
    k = t.math('MULTIPLY', k, most)
    e = t.n('Emission')
    e.inputs[0].default_value = (*col, 1)
    m = t.n('MixShader')
    t.link(k, m.inputs[0])
    t.link(shader, m.inputs[1])
    t.link(e.outputs[0], m.inputs[2])
    t.link(m.outputs[0], t.out.inputs[0])


def stuff(name, a, b, scale=1.0, rough=0.9, bump=0.4, stretch=(1, 1, 1), air=None, metal=0.0, spec=0.2, detail=9.0, c=None):
    """two colours and a third in the cracks, broken up by noise"""
    t = NT(name)
    co = t.n('NewGeometry').outputs['Position']
    mp = t.n('Mapping')
    mp.inputs['Scale'].default_value = tuple(scale * s for s in stretch)
    t.link(co, mp.inputs[0])
    n1 = t.n('TexNoise')
    n1.inputs['Scale'].default_value = 1.0
    n1.inputs['Detail'].default_value = detail
    n1.inputs['Roughness'].default_value = 0.66
    t.link(mp.outputs[0], n1.inputs['Vector'])
    r = t.n('ValToRGB')
    r.color_ramp.elements[0].position = 0.34
    r.color_ramp.elements[1].position = 0.66
    r.color_ramp.elements[0].color = (*srgb(*a)[:3], 1)
    r.color_ramp.elements[1].color = (*srgb(*b)[:3], 1)
    if c:
        e = r.color_ramp.elements.new(0.27)
        e.color = (*srgb(*c)[:3], 1)
    t.link(n1.outputs[0], r.inputs[0])
    p = t.n('BsdfPrincipled')
    t.link(r.outputs[0], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Specular IOR Level'].default_value = spec
    bp = t.n('Bump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.04 / scale if scale > 1 else 0.05
    t.link(n1.outputs[0], bp.inputs['Height'])
    t.link(bp.outputs[0], p.inputs['Normal'])
    if air:
        haze(t, p.outputs[0], *air)
    else:
        t.link(p.outputs[0], t.out.inputs[0])
    return t.m


def lamp(name, col, k):
    t = NT(name)
    e = t.n('Emission')
    e.inputs[0].default_value = (*srgb(*col)[:3], 1)
    e.inputs[1].default_value = k
    t.link(e.outputs[0], t.out.inputs[0])
    return t.m


def block(name, mat, x0, y0, z0, x1, y1, z1, rot=0.0, about=None):
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    if rot:
        cx, cy = about or ((x0 + x1) / 2, (y0 + y1) / 2)
        c, s = math.cos(rot), math.sin(rot)
        v = [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c, z) for x, y, z in v]
    return add(name, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, smooth=False)


def tube(name, mat, pts, r, n=10):
    """a pipe through points, r a number or one per point"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 1.0
    cu.bevel_resolution = n // 4
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, (p, q) in enumerate(zip(sp.points, pts)):
        p.co = (*q, 1)
        p.radius = r[i] if hasattr(r, '__len__') else r
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def round_(name, mat, x, y, prof, n=40):
    """a turned thing standing at x / y: profile of (radius, height)"""
    v, f = [], []
    for r, z in prof:
        v += [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    for k in range(len(prof) - 1):
        f += [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for i in range(n)]
    f.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
    return add(name, v, f, mat)


# ---- what stands about
def shack(M, night):
    """a store with a false front, left of the road"""
    a = 0.42
    ox, oy = -11.5, 17.0

    def b(name, mat, *p):
        x0, y0, z0, x1, y1, z1 = p
        return block(name, mat, ox + x0, oy + y0, z0, ox + x1, oy + y1, z1, a, (ox, oy))
    g = float(ground(ox, oy)) - 0.3
    b('body', M['plank'], -4.2, 0, g, 4.2, 7, 3.1)
    b('front', M['plank2'], -4.6, -0.25, g, 4.6, 0.05, 5.0)
    b('cornice', M['trim'], -4.8, -0.42, 4.75, 4.8, 0.10, 5.05)
    b('porchfloor', M['trim'], -4.6, -2.4, g, 4.6, -0.2, 0.22)
    b('porchroof', M['tin'], -4.9, -2.7, 2.95, 4.9, -0.2, 3.08)
    for x in (-4.4, -1.5, 1.5, 4.4):
        b('post', M['trim'], x - 0.07, -2.45, 0.2, x + 0.07, -2.31, 2.95)
    b('door', M['dark'], -0.6, -0.30, 0.2, 0.6, -0.24, 2.35)
    for x in (-2.9, 2.9):
        b('frame', M['trim'], x - 0.85, -0.33, 0.95, x + 0.85, -0.24, 2.35)
        b('pane', M['window'], x - 0.72, -0.35, 1.07, x + 0.72, -0.31, 2.22)
        for i in range(2 if x < 0 else 1):
            b('board', M['plank'], x - 0.95, -0.42, 1.35 + i * 0.45, x + 0.95, -0.36, 1.52 + i * 0.45)
    b('sign', M['sign'], -3.0, -0.36, 3.55, 3.0, -0.27, 4.45)
    if night:
        l = bpy.data.lights.new('win', 'AREA')
        l.energy = 260
        l.color = (1.0, 0.62, 0.28)
        l.size = 1.6
        o = bpy.data.objects.new('win', l)
        c, s = math.cos(a), math.sin(a)
        for k, x in enumerate((2.9, -2.9)):
            q = o if not k else o.copy()
            px, py = x, -0.55
            q.location = (ox + px * c - py * s, oy + px * s + py * c, 1.6)
            q.rotation_euler = (math.pi / 2, 0, a)
            bpy.context.scene.collection.objects.link(q)


def poles(M):
    last = None
    for i in range(9):
        y = 9 + i * 26.0
        x = float(road(y)) + 5.2
        z = float(ground(x, y))
        lean = (rng.random() - 0.5) * 0.5
        tube('pole', M['pole'], [(x, y, z - 0.5), (x + lean, y, z + 8.2)], [0.13, 0.10], 12)
        for h, w in ((7.6, 1.15), (6.9, 0.9)):
            block('arm', M['pole'], x + lean - w, y - 0.06, z + h, x + lean + w, y + 0.06, z + h + 0.13)
        now = [(x + lean + s * w, y, z + h + 0.22) for h, w in ((7.6, 1.05), (6.9, 0.8)) for s in (-1, 1)]
        for p in now:
            round_('knob', M['dark'], p[0], p[1], [(0.05, p[2] - 0.12), (0.05, p[2]), (0.02, p[2] + 0.03)], 8)
        if last:
            for k, (p, q) in enumerate(zip(last, now)):
                if i == 4 and k == 2:
                    continue                                                    # one hangs broken
                pts = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t - 1.1 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 14)]
                tube('wire', M['dark'], pts, 0.014, 4)
        last = now


def tower(M, x, y, k=1.0):
    """a water tower"""
    z = float(ground(x, y))
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube('leg', M['rust'], [(x + sx * 3.0 * k, y + sy * 3.0 * k, z - 1), (x + sx * 1.9 * k, y + sy * 1.9 * k, z + 13 * k)], 0.16 * k, 8)
    for h, w in ((4, 2.75), (8.5, 2.3)):
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            tube('brace', M['rust'], [(x + a[0] * w * k, y + a[1] * w * k, z + h * k), (x + b[0] * w * k, y + b[1] * w * k, z + h * k)], 0.07 * k, 6)
            tube('brace', M['rust'], [(x + a[0] * w * k, y + a[1] * w * k, z + h * k), (x + b[0] * (w - 0.4) * k, y + b[1] * (w - 0.4) * k, z + (h + 4.3) * k)], 0.04 * k, 6)
    round_('tank', M['tank'], x, y, [(2.9 * k, z + 12.8 * k), (3.0 * k, z + 13 * k), (3.0 * k, z + 18 * k), (0.2 * k, z + 20.2 * k)], 36)


def drum(M, x, y):
    """an oil drum with an ammunition box on it, in reach"""
    z = float(ground(x, y)) - 0.02
    p = [(0.285, 0.0), (0.295, 0.02), (0.285, 0.04)]
    for h in (0.29, 0.58):
        p += [(0.285, h - 0.025), (0.300, h), (0.285, h + 0.025)]
    p += [(0.285, 0.85), (0.297, 0.865), (0.297, 0.885), (0.280, 0.885), (0.278, 0.868), (0.001, 0.868)]
    round_('drum', M['drum'], x, y, [(r, z + h) for r, h in p], 64)
    t = z + 0.868
    a = 0.30

    def b(name, mat, *q):
        ob = block(name, mat, x + q[0], y + q[1], t + q[2], x + q[3], y + q[4], t + q[5], a, (x, y))
        m = ob.modifiers.new('b', 'BEVEL')
        m.width = 0.006
        m.segments = 2
        return ob
    b('ammo', M['olive'], -0.150, -0.085, 0.0, 0.150, 0.085, 0.165)
    b('lid', M['olive'], -0.158, -0.092, 0.150, 0.158, 0.092, 0.192)
    b('latch', M['steel'], 0.146, -0.028, 0.055, 0.162, 0.028, 0.170)
    b('band', M['yellow'], -0.1515, -0.0865, 0.045, 0.1515, 0.0865, 0.062)
    c, s = math.cos(a), math.sin(a)
    tube('handle', M['steel'], [(x + px * c, y + px * s, t + pz) for px, pz in ((-0.07, 0.192), (-0.065, 0.225), (-0.04, 0.236), (0.04, 0.236), (0.065, 0.225), (0.07, 0.192))], 0.006, 8)


def soldier(M, x, y, turn=0.0):
    """somebody with a machete, far enough away to be a shape in the dark"""
    z = float(ground(x, y))
    c, s = math.cos(turn), math.sin(turn)

    def at(p):
        return (x + p[0] * c - p[1] * s, y + p[0] * s + p[1] * c, z + p[2])

    def limb(mat, pts, r):
        tube('limb', mat, [at(p) for p in pts], r, 12)
    skin, cloth, steel = M['skin'], M['cloth'], M['steel']
    for sx, k in ((-1, 0.10), (1, -0.16)):
        limb(cloth, [(sx * 0.10, 0, 0.98), (sx * 0.15, k - 0.06, 0.52), (sx * 0.17, k + 0.10, 0.10)], [0.090, 0.066, 0.048])
        limb(M['dark'], [(sx * 0.17, k + 0.12, 0.30), (sx * 0.17, k + 0.10, 0.08), (sx * 0.18, k - 0.10, 0.05)], [0.062, 0.058, 0.045])
    limb(cloth, [(0, 0, 0.66), (0, 0, 0.92), (0, 0, 1.02)], [0.24, 0.185, 0.160])                 # the skirt
    limb(M['dark'], [(0, 0, 0.98), (0, -0.01, 1.22), (0, 0, 1.40), (0, 0.01, 1.50)], [0.150, 0.180, 0.190, 0.085])
    for sx in (-1, 1):
        limb(M['dark'], [(sx * 0.17, 0, 1.44), (sx * 0.25, 0, 1.41)], [0.075, 0.070])
    limb(skin, [(-0.24, 0, 1.40), (-0.33, -0.07, 1.14), (-0.22, -0.27, 1.02)], [0.052, 0.045, 0.036])
    limb(skin, [(0.24, 0, 1.40), (0.40, -0.04, 1.27), (0.46, -0.16, 1.52)], [0.052, 0.045, 0.036])
    limb(steel, [(0.45, -0.17, 1.44), (0.47, -0.17, 1.56), (0.55, -0.20, 2.02)], [0.018, 0.022, 0.030])
    limb(skin, [(0, 0, 1.48), (0, -0.01, 1.60)], [0.056, 0.056])
    limb(M['dark'], [(0, 0, 1.60), (0, -0.01, 1.68), (0, 0.0, 1.79)], [0.088, 0.108, 0.075])
    limb(cloth, [(0, -0.09, 1.80), (0, -0.03, 1.90), (0, 0.06, 1.90), (0, 0.13, 1.80), (0, 0.14, 1.66)], [0.020, 0.030, 0.032, 0.030, 0.018])          # the crest


def rocks(M):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1)
    base = bpy.context.object
    v = np.array([tuple(p.co) for p in base.data.vertices])
    shapes = []
    for k in range(5):
        q = v * (1 + 0.45 * (noise(v[:, 0] * 2 + 9 * k, v[:, 1] * 2 + v[:, 2] * 1.7, 0.9, 20 + k) - 0.5)[:, None])
        q = np.sign(q) * np.minimum(np.abs(q), 0.74 + 0.1 * k)                 # flat sides
        me = base.data.copy()
        for p, w in zip(me.vertices, q):
            p.co = w
        me.materials.clear()
        me.materials.append(M['rock'])
        shapes.append(me)
    bpy.data.objects.remove(base)
    n = 0
    while n < 620:
        y = 2.0 + rng.random() ** 2.2 * 170
        x = (rng.random() - 0.5) * (12 + 1.9 * y)
        d = abs(x - float(road(y)))
        if d < 3.2 or (abs(x) < 0.7 and y < 4):
            continue
        s = 0.03 + rng.random() ** 6 * (0.55 if y > 9 else 0.18) + 0.0012 * y
        ob = bpy.data.objects.new('rock', shapes[n % 5])
        ob.location = (x, y, float(ground(x, y)) + s * 0.15)
        ob.scale = (s * (0.8 + rng.random() * 0.7), s * (0.8 + rng.random() * 0.7), s * (0.5 + rng.random() * 0.4))
        ob.rotation_euler = (0, 0, rng.random() * 6.3)
        bpy.context.scene.collection.objects.link(ob)
        n += 1


def bushes(M):
    shapes = []
    for k in range(4):
        r = np.random.default_rng(40 + k)
        vs, fs = [], []
        for i in range(260):
            az, el = r.random() * 6.283, 0.25 + 1.25 * r.random() ** 0.8
            L = 0.55 + 0.45 * r.random()
            d = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
            side = np.cross(d, r.normal(size=3))
            side /= np.linalg.norm(side)
            a = d * 0.06
            w = 0.008 + 0.010 * r.random()
            q = len(vs)
            vs += [tuple(a - side * w), tuple(a + side * w), tuple(d * L * 0.62 + side * w * 1.6), tuple(d * L), tuple(d * L * 0.62 - side * w * 1.6)]
            fs.append((q, q + 1, q + 2, q + 3, q + 4))
        me = bpy.data.meshes.new('bush')
        me.from_pydata(vs, [], fs)
        me.materials.append(M['bush' if k % 2 else 'straw'])
        shapes.append(me)
    n = 0
    while n < 520:
        y = 3.2 + rng.random() ** 1.9 * 190
        x = (rng.random() - 0.5) * (12 + 1.9 * y)
        if abs(x - float(road(y))) < 3.4 or (abs(x) < 1.2 and y < 6):
            continue
        s = 0.22 + rng.random() ** 2 * 0.65
        ob = bpy.data.objects.new('bush', shapes[n % 4])
        ob.location = (x, y, float(ground(x, y)) - 0.03)
        ob.scale = (s, s, s * (0.7 + 0.4 * rng.random()))
        ob.rotation_euler = (0, 0, rng.random() * 6.3)
        bpy.context.scene.collection.objects.link(ob)
        n += 1


def mountains(mat, dist, top, seed):
    a = np.linspace(-1.25, 1.25, 700)
    rows = np.linspace(0, 1, 26)
    k = np.zeros_like(a)
    for s, w in ((0.42, 1.0), (0.17, 0.52), (0.07, 0.26), (0.028, 0.12), (0.011, 0.05)):
        k += (1 - np.abs(noise(a, a * 0, s, seed + int(s * 100)) * 2 - 1)) * w
    k = (k - k.min()) / (k.max() - k.min())
    k = 0.25 + 0.75 * k
    v = []
    for t in rows:
        rough = (noise(a * 60, np.full_like(a, t * 9), 1.3, seed + 7) - 0.5) * 0.16 * (1 - t) * t * 4
        h = top * (k * t + rough * k)
        r = dist * (1 + 0.32 * t)
        v += list(zip(np.sin(a) * r, np.cos(a) * r, h - 6))
    n = len(a)
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n - 1)]
    add('mount', [tuple(map(float, p)) for p in v], f, mat)


def strip(M):
    """the lights of the city behind the hills, and its tower"""
    r = np.random.default_rng(8)
    d = 640
    for i in range(46):
        a = -0.16 + 0.21 * r.random() ** 0.9
        w, h = 4 + 7 * r.random(), 7 + 15 * r.random() ** 2
        x, y = math.sin(a) * d, math.cos(a) * d
        block('house', M['night'], x - w, y, 0, x + w, y + 5, h)
        for _ in range(int(3 + h * 0.35)):
            u, z = (r.random() * 2 - 1) * w * 0.85, h * (0.25 + 0.7 * r.random())
            block('l', M['lamp%d' % r.integers(3)], x + u - 0.4, y - 0.3, z, x + u + 0.4, y - 0.1, z + 0.5)
    x, y = math.sin(-0.075) * d, math.cos(-0.075) * d
    k = 0.60
    round_('needle', M['night'], x, y, [(q * k, z * k) for q, z in ((3.6, 0), (2.4, 78), (2.4, 84), (9.5, 88), (11, 93), (10.4, 97), (5, 101), (1.0, 104), (0.4, 122))], 28)
    for z, q, n in ((90.5, 10.6, 26), (95.5, 10.9, 26), (99.0, 7.6, 16)):
        for i in range(n):
            c = 2 * math.pi * i / n
            if math.sin(c) < 0.2:
                u, v = x + q * k * math.cos(c), y + q * k * math.sin(c)
                block('l', M['lamp1' if z > 91 else 'lamp0'], u - 0.35, v - 0.7, z * k, u + 0.35, v - 0.4, z * k + 0.5)


def world(night):
    w = bpy.data.worlds.new('w')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    n = t.nodes
    n.clear()
    out = n.new('ShaderNodeOutputWorld')
    bg = n.new('ShaderNodeBackground')
    co = n.new('ShaderNodeTexCoord')
    sep = n.new('ShaderNodeSeparateXYZ')
    t.links.new(co.outputs['Generated'], sep.inputs[0])
    ramp = n.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    cols = ((0.0, (74, 62, 58)), (0.05, (46, 44, 56)), (0.22, (18, 22, 36)), (0.8, (7, 9, 18))) if night else ((0.0, (236, 214, 168)), (0.07, (214, 204, 172)), (0.24, (142, 166, 166)), (0.75, (74, 112, 134)))
    e[0].position, e[0].color = cols[0][0], (*srgb(*cols[0][1])[:3], 1)
    e[1].position, e[1].color = cols[3][0], (*srgb(*cols[3][1])[:3], 1)
    for p, c in cols[1:3]:
        x = e.new(p)
        x.color = (*srgb(*c)[:3], 1)
    t.links.new(sep.outputs[2], ramp.inputs[0])
    # thin clouds, drawn out along the horizon
    mp = n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.6, 1.6, 8.5)
    t.links.new(co.outputs['Generated'], mp.inputs[0])
    ns = n.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 1.7
    ns.inputs['Detail'].default_value = 10
    ns.inputs['Roughness'].default_value = 0.62
    t.links.new(mp.outputs[0], ns.inputs['Vector'])
    r2 = n.new('ShaderNodeValToRGB')
    r2.color_ramp.elements[0].position = 0.50
    r2.color_ramp.elements[1].position = 0.78
    r2.color_ramp.elements[1].color = (0.55, 0.55, 0.55, 1) if not night else (0.25, 0.25, 0.25, 1)
    t.links.new(ns.outputs[0], r2.inputs[0])
    mix = n.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    t.links.new(r2.outputs[0], mix.inputs['Factor'])
    a, b = [s for s in mix.inputs if s.type == 'RGBA']
    t.links.new(ramp.outputs[0], a)
    b.default_value = (*srgb(*((52, 46, 50) if night else (250, 236, 208)))[:3], 1)
    col = [s for s in mix.outputs if s.type == 'RGBA'][0]
    if night:
        vo = n.new('ShaderNodeTexVoronoi')
        vo.inputs['Scale'].default_value = 190
        t.links.new(co.outputs['Generated'], vo.inputs['Vector'])
        r3 = n.new('ShaderNodeValToRGB')
        r3.color_ramp.elements[0].position = 0.0
        r3.color_ramp.elements[0].color = (0.9, 0.92, 1, 1)
        r3.color_ramp.elements[1].position = 0.075
        r3.color_ramp.elements[1].color = (0, 0, 0, 1)
        t.links.new(vo.outputs['Distance'], r3.inputs[0])
        ad = n.new('ShaderNodeMix')
        ad.data_type = 'RGBA'
        ad.blend_type = 'ADD'
        ad.inputs['Factor'].default_value = 1.0
        a2, b2 = [s for s in ad.inputs if s.type == 'RGBA']
        t.links.new(col, a2)
        t.links.new(r3.outputs[0], b2)
        col = [s for s in ad.outputs if s.type == 'RGBA'][0]
    t.links.new(col, bg.inputs[0])
    bg.inputs[1].default_value = 0.85 if night else 1.0
    t.links.new(bg.outputs[0], out.inputs[0])


def scene(night, pct):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = 72
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.max_bounces = 3
    cy.sample_clamp_indirect = 3
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = pct
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast' if not night else 'None'
    sc.view_settings.exposure = 0.2 if not night else 0.9
    world(night)
    fog = (srgb(214, 198, 164)[:3], 900.0) if not night else (srgb(44, 42, 54)[:3], 420.0)
    d = lambda *c: tuple(int(v) for v in c)
    M = dict(
        sand=stuff('sand', (150, 122, 86), (196, 166, 122), 0.55, bump=0.55, air=fog, c=(112, 90, 66)),
        road=stuff('road', (86, 80, 74), (112, 104, 94), 2.2, bump=0.5, air=fog, c=(54, 50, 47)),
        paintline=stuff('line', (150, 124, 62), (186, 160, 92), 5.0, bump=0.2, air=fog, c=(96, 88, 76)),
        rock=stuff('rock', (120, 98, 78), (172, 146, 116), 2.5, bump=0.7, air=fog, c=(84, 70, 58)),
        bush=stuff('bush', (92, 92, 56), (134, 128, 80), 3.0, bump=0, air=fog), straw=stuff('straw', (150, 126, 82), (186, 160, 112), 3.0, bump=0, air=fog),
        plank=stuff('plank', (112, 92, 72), (150, 128, 102), 1.4, bump=0.9, stretch=(5, 5, 0.5), air=fog, c=(62, 50, 40)),
        plank2=stuff('plank2', (134, 116, 90), (170, 150, 120), 1.4, bump=0.9, stretch=(5, 5, 0.5), air=fog, c=(74, 60, 46)),
        trim=stuff('trim', (92, 74, 58), (124, 102, 80), 2.0, bump=0.6, air=fog, c=(56, 45, 36)),
        tin=stuff('tin', (118, 104, 90), (146, 92, 62), 1.2, bump=0.5, air=fog, metal=0.4, rough=0.6),
        dark=stuff('dark', (30, 26, 23), (42, 37, 32), 3.0, bump=0.2, air=fog), pole=stuff('pole', (74, 60, 48), (106, 88, 70), 2.0, bump=0.8, stretch=(4, 4, 0.4), air=fog),
        rust=stuff('rust', (104, 66, 44), (140, 98, 68), 1.5, bump=0.5, air=fog), tank=stuff('tank', (150, 140, 120), (126, 82, 56), 0.5, bump=0.4, air=fog, stretch=(1, 1, 0.35)),
        drum=stuff('drum', (126, 62, 46), (104, 74, 56), 5.0, bump=0.35, rough=0.55, metal=0.25, spec=0.4, c=(64, 44, 34)),
        olive=stuff('olive', (76, 84, 52), (92, 98, 62), 9.0, bump=0.2, rough=0.5, spec=0.4, c=(120, 104, 78)), steel=stuff('steel', (120, 114, 104), (150, 144, 132), 20.0, bump=0.1, rough=0.35, metal=0.9),
        skin=stuff('skin', (150, 104, 78), (170, 122, 92), 6.0, bump=0.1), cloth=stuff('cloth', (112, 34, 28), (138, 46, 36), 6.0, bump=0.3),
        yellow=stuff('yellow', (190, 156, 60), (206, 174, 80), 30.0, bump=0.1, rough=0.5, c=(90, 88, 60)),
        sign=stuff('sign', (150, 70, 50), (176, 112, 80), 1.6, bump=0.4, stretch=(1, 1, 4), air=fog, c=(150, 136, 112)),
        far=stuff('far', (128, 96, 76), (160, 128, 100), 0.02, bump=0.0, air=(fog[0], fog[1] * 0.95, 0.97), stretch=(1, 1, 3), c=(100, 78, 66)),
        window=lamp('window', (255, 150, 62), 2.0) if night else stuff('window', (40, 42, 42), (58, 60, 56), 2.0, rough=0.15, bump=0, spec=0.8, air=fog),
        night=lamp('night', (34, 32, 42), 0.5), lamp0=lamp('l0', (255, 190, 100), 3.2), lamp1=lamp('l1', (255, 116, 56), 3.2), lamp2=lamp('l2', (170, 210, 255), 2.4))
    v, f = terrain()
    add('ground', v, f, M['sand'])
    # the road and its worn middle line
    ys = np.concatenate([np.arange(-4, 60, 0.8), np.arange(60, 420, 4.0)])
    c = road(ys)
    rv, rf = [], []
    for y, x in zip(ys, c):
        rv += [(float(x + s * 2.7), float(y), float(0.012 + 0.05 * (1 - (s) ** 2))) for s in np.linspace(-1, 1, 9)]
    for j in range(len(ys) - 1):
        rf += [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for i in range(8)]
    add('road', rv, rf, M['road'])
    for y in np.arange(1.0, 200, 5.4):
        q = np.linspace(y, y + 2.6, 5)
        lv = [(float(road(a)) + s * 0.07, float(a), 0.068) for a in q for s in (-1, 1)]
        add('line', lv, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], M['paintline'])
    shack(M, night)
    poles(M)
    tower(M, 34, 88)
    drum(M, 0.02, 3.15)
    if night:
        soldier(M, -1.75, 9.2, 0.25)
    rocks(M)
    bushes(M)
    mountains(M['far'], 700, 105, 60)
    mountains(M['far'], 1150, 235, 90)
    if night:
        strip(M)
    s = bpy.data.lights.new('sun', 'SUN')
    s.energy, s.angle, s.color = (4.6, 0.012, (1.0, 0.83, 0.60)) if not night else (0.34, 0.02, (0.58, 0.72, 1.0))
    o = bpy.data.objects.new('sun', s)
    o.rotation_euler = (math.radians(62), 0, math.radians(-52 if not night else 38))
    sc.collection.objects.link(o)
    cam = bpy.data.cameras.new('cam')
    cam.sensor_width = 36
    cam.lens = 18 / (math.tan(math.radians(FOV / 2)) * W / 1280)
    cam.clip_end = 5000
    cam.dof.use_dof = False
    co = bpy.data.objects.new('cam', cam)
    co.location = (0, 0, 1.68)
    co.rotation_euler = (math.radians(90 - 12.0), 0, 0)
    sc.collection.objects.link(co)
    sc.camera = co


if __name__ == '__main__':
    scene(sys.argv[1] == 'night', int(sys.argv[3]) if len(sys.argv) > 3 else 100)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.abspath(sys.argv[2])
    bpy.ops.render.render(write_still=True)
