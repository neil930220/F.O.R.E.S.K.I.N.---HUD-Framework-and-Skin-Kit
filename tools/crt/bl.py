"""Blender helpers for the hardware pictures of the CRT skin (tools/crt).

Runs in the Blender Python module (pip install bpy, Python 3.13): no Blender window, Cycles on the CPU.
Units: 1 skin pixel (BaseHeight 1440) = 0.01 Blender units. Every helper takes skin pixels: x right, y DOWN, z towards
the viewer. The camera is orthographic and looks straight at the panel, so a widget drawn at pixel x / y in skin.ini
sits exactly on the thing modelled there.
"""
import math
import os
import random

import bpy

S = 0.01
FONTS = os.environ.get('CRT_FONTS', '/tmp/crt/fonts')


def V(x, y, z=0.0):
    return (x * S, -y * S, z * S)


# ---------------------------------------------------------------------------------------------------------------- scene
def reset(w, h, ss=2, samples=96, seed=1, key=1.0, fill=1.0, world=1.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(seed)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    cy = sc.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.max_bounces = 5
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 3
    cy.transmission_bounces = 4
    cy.seed = seed
    sc.render.film_transparent = True
    sc.render.resolution_x = w * ss
    sc.render.resolution_y = h * ss
    sc.render.resolution_percentage = 100
    sc.render.filter_size = 1.1
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '16'
    cam = bpy.data.cameras.new('cam')
    cam.type = 'ORTHO'
    cam.ortho_scale = max(w, h) * S
    ob = bpy.data.objects.new('cam', cam)
    ob.location = (w * S / 2, -h * S / 2, 20)
    sc.collection.objects.link(ob)
    sc.camera = ob
    # lights: a warm key from the top left, a weak cool one from the right, a dim room to reflect
    cx, cy_ = w * S / 2, -h * S / 2
    r = max(w, h) * S
    area('key', (cx - 0.95 * r, cy_ + 1.15 * r, 1.55 * r), (cx, cy_, 0), 0.75 * r, 42 * key * r * r, (1.0, 0.92, 0.80))
    area('rim', (cx + 1.5 * r, cy_ - 0.3 * r, 0.75 * r), (cx, cy_, 0), 0.9 * r, 7 * fill * r * r, (0.72, 0.84, 1.0))
    wo = bpy.data.worlds.new('w')
    sc.world = wo
    wo.use_nodes = True
    nt = wo.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    ra = nt.nodes.new('ShaderNodeValToRGB')
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1
    mr.inputs['From Max'].default_value = 1
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    e = ra.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.020, 0.018, 0.016, 1)
    e[1].position, e[1].color = 1.0, (0.10, 0.11, 0.12, 1)
    for p, c in ((0.40, (0.030, 0.028, 0.026, 1)), (0.56, (0.20, 0.19, 0.17, 1)), (0.66, (0.42, 0.40, 0.36, 1)),
                 (0.76, (0.16, 0.16, 0.16, 1))):
        x = e.new(p)
        x.color = c
    bg.inputs['Strength'].default_value = 0.85 * world
    nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    nt.links.new(sp.outputs['Y'], mr.inputs['Value'])
    nt.links.new(mr.outputs[0], ra.inputs[0])
    nt.links.new(ra.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    return sc


def area(name, loc, target, size, energy, color):
    from mathutils import Vector
    li = bpy.data.lights.new(name, 'AREA')
    li.energy = energy
    li.size = size
    li.color = color
    ob = bpy.data.objects.new(name, li)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(ob)
    return ob


def render(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------------------------------------------------ materials
class NT:
    """a few words for shader nodes"""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new('ShaderNodeOutputMaterial')

    def n(self, kind, **kw):
        x = self.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            setattr(x, k, v)
        return x

    def link(self, a, b):
        self.t.links.new(a, b)

    def val(self, sock, v):
        if hasattr(v, 'links'):
            self.link(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        x = self.n('Math', operation=op, use_clamp=clamp)
        self.val(x.inputs[0], a)
        self.val(x.inputs[1], b)
        if c is not None:
            self.val(x.inputs[2], c)
        return x.outputs[0]

    def pos(self, sx=1, sy=1, sz=1, rz=0.0, off=0.0):
        g = self.n('NewGeometry')
        m = self.n('Mapping')
        m.inputs['Scale'].default_value = (sx, sy, sz)
        m.inputs['Rotation'].default_value = (0, 0, rz)
        m.inputs['Location'].default_value = (off, off * 1.7, off * 0.3)
        self.link(g.outputs['Position'], m.inputs['Vector'])
        return m.outputs[0]

    def noise(self, vec, scale, detail=6.0, rough=0.55, dist=0.0):
        x = self.n('TexNoise')
        x.inputs['Scale'].default_value = scale
        x.inputs['Detail'].default_value = detail
        x.inputs['Roughness'].default_value = rough
        x.inputs['Distortion'].default_value = dist
        self.link(vec, x.inputs['Vector'])
        return x.outputs['Fac'] if 'Fac' in x.outputs else x.outputs[0]

    def ramp(self, v, a, b, lo=0.0, hi=1.0):
        x = self.n('MapRange', interpolation_type='SMOOTHSTEP')
        self.val(x.inputs['Value'], v)
        x.inputs['From Min'].default_value = a
        x.inputs['From Max'].default_value = b
        x.inputs['To Min'].default_value = lo
        x.inputs['To Max'].default_value = hi
        return x.outputs[0]

    def mix(self, f, a, b):
        x = self.n('Mix', data_type='RGBA')
        self.val(x.inputs[0], f)
        self.val(x.inputs[6], a if hasattr(a, 'links') else (*a, 1) if len(a) == 3 else a)
        self.val(x.inputs[7], b if hasattr(b, 'links') else (*b, 1) if len(b) == 3 else b)
        return x.outputs[2]

    def edge(self, radius):
        """0 on flat ground .. 1 on an outer edge or a corner: rays going INTO the part hit its other side there"""
        a = self.n('AmbientOcclusion')
        a.samples = 8
        a.inside = True
        a.inputs['Distance'].default_value = radius * S
        return self.ramp(self.math('SUBTRACT', 1.0, a.outputs['AO'], clamp=True), 0.02, 0.15)

    def ao(self, dist):
        a = self.n('AmbientOcclusion')
        a.samples = 8
        a.inputs['Distance'].default_value = dist * S
        return a.outputs['AO']


def srgb(r, g=None, b=None):
    if g is None:
        r, g, b = r

    def f(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))


def paint(name, col, steel=(134, 128, 114), wear=0.5, edge=9.0, grime=0.7, rough=0.42, bump=0.25, seed=0.0, scratch=0.5,
          rust=0.35, flat=False):
    """painted steel: bare metal on the edges and in scratches, rust round it, dirt in the corners, dust streaks"""
    m = NT(name)
    p = m.pos(off=seed)
    big = m.noise(p, 1.3, 5, 0.6)
    mid = m.noise(p, 7.0, 7, 0.62)
    fine = m.noise(p, 46.0, 4, 0.6)
    e = m.edge(edge)
    # chips: the edge plus noise over a threshold
    chip = m.math('MULTIPLY_ADD', e, 0.5, m.math('MULTIPLY_ADD', mid, 0.75, m.math('MULTIPLY', fine, 0.25)))
    th = 1.22 - 0.55 * wear
    chips = m.ramp(chip, th, th + 0.10)
    halo = m.ramp(chip, th - 0.14, th + 0.02)
    # scratches: long thin noise in two directions
    if scratch > 0:
        s1 = m.noise(m.pos(2.0, 60.0, 1.0, 0.5, seed + 3), 1.0, 3, 0.5)
        s2 = m.noise(m.pos(70.0, 2.4, 1.0, 0.35, seed + 9), 1.0, 3, 0.5)
        gate = m.ramp(m.noise(m.pos(off=seed + 5), 2.2, 3, 0.5), 0.52, 0.66)
        sc = m.math('MAXIMUM', m.ramp(s1, 0.70 - 0.05 * scratch, 0.74), m.ramp(s2, 0.71 - 0.05 * scratch, 0.75))
        sc = m.math('MULTIPLY', sc, gate)
        chips = m.math('MAXIMUM', chips, m.math('MULTIPLY', sc, 0.8))
    c = srgb(col)
    dark = tuple(x * 0.62 for x in c)
    lite = tuple(min(1, x * 1.28 + 0.006) for x in c)
    base = m.mix(m.ramp(big, 0.30, 0.72), dark, lite)
    base = m.mix(m.math('MULTIPLY', m.ramp(fine, 0.35, 0.75), 0.25), base, tuple(x * 0.75 for x in c))
    base = m.mix(m.math('MULTIPLY', halo, rust), base, srgb(74, 44, 26))
    st = srgb(steel)
    metalc = m.mix(m.ramp(mid, 0.35, 0.7), tuple(x * 0.55 for x in st), st)
    base = m.mix(chips, base, metalc)
    ao = m.ao(14)
    dirt = m.math('MULTIPLY', m.ramp(ao, 0.35, 0.96, 1.0, 0.0), grime)
    dirt = m.math('MULTIPLY', dirt, m.ramp(mid, 0.2, 0.7, 0.6, 1.0))
    base = m.mix(dirt, base, srgb(20, 16, 12))
    b = m.n('BsdfPrincipled')
    m.link(base, b.inputs['Base Color'])
    m.val(b.inputs['Metallic'], m.math('MULTIPLY', chips, 0.9))
    r = m.math('MULTIPLY_ADD', m.ramp(mid, 0.3, 0.7), 0.22, rough - 0.08)
    r = m.math('MULTIPLY_ADD', dirt, 0.35, r)
    m.val(b.inputs['Roughness'], r)
    bp = m.n('Bump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.012
    hgt = m.math('MULTIPLY_ADD', chips, -1.1, m.math('MULTIPLY_ADD', fine, 0.55, m.math('MULTIPLY', mid, 0.8)))
    m.link(hgt, bp.inputs['Height'])
    m.link(bp.outputs[0], b.inputs['Normal'])
    m.link(b.outputs[0], m.out.inputs[0])
    return m.m


def metal(name, col, rough=0.32, grime=0.6, brushed=0.0, seed=0.0, bump=0.15):
    """bare metal: screws, brass, knobs"""
    m = NT(name)
    p = m.pos(off=seed)
    mid = m.noise(p, 12.0, 6, 0.6)
    c = srgb(col)
    base = m.mix(m.ramp(mid, 0.3, 0.75), tuple(x * 0.6 for x in c), c)
    ao = m.ao(8)
    dirt = m.math('MULTIPLY', m.ramp(ao, 0.35, 0.95, 1.0, 0.0), grime)
    base = m.mix(dirt, base, srgb(18, 14, 10))
    b = m.n('BsdfPrincipled')
    m.link(base, b.inputs['Base Color'])
    m.val(b.inputs['Metallic'], m.math('SUBTRACT', 1.0, m.math('MULTIPLY', dirt, 0.7)))
    m.val(b.inputs['Roughness'], m.math('MULTIPLY_ADD', mid, 0.25, rough - 0.06))
    bp = m.n('Bump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.008
    h = m.noise(m.pos(3.0, 160.0, 3.0, 0.0, seed), 1.0, 3, 0.5) if brushed else mid
    m.link(h, bp.inputs['Height'])
    m.link(bp.outputs[0], b.inputs['Normal'])
    m.link(b.outputs[0], m.out.inputs[0])
    return m.m


def plastic(name, col, rough=0.38, grime=0.5, bump=0.12, seed=0.0, coat=0.0):
    m = NT(name)
    p = m.pos(off=seed)
    mid = m.noise(p, 9.0, 6, 0.6)
    fine = m.noise(p, 90.0, 3, 0.6)
    c = srgb(col)
    base = m.mix(m.ramp(mid, 0.3, 0.7), tuple(x * 0.72 for x in c), tuple(min(1, x * 1.15) for x in c))
    ao = m.ao(12)
    dirt = m.math('MULTIPLY', m.ramp(ao, 0.35, 0.95, 1.0, 0.0), grime)
    base = m.mix(dirt, base, srgb(14, 11, 8))
    b = m.n('BsdfPrincipled')
    m.link(base, b.inputs['Base Color'])
    m.val(b.inputs['Roughness'], m.math('MULTIPLY_ADD', mid, 0.2, rough - 0.05))
    b.inputs['Coat Weight'].default_value = coat
    bp = m.n('Bump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.01
    m.link(m.math('MULTIPLY_ADD', fine, 0.5, mid), bp.inputs['Height'])
    m.link(bp.outputs[0], b.inputs['Normal'])
    m.link(b.outputs[0], m.out.inputs[0])
    return m.m


def flat(name, col, rough=0.6, emit=0.0, metallic=0.0, alpha=1.0):
    m = NT(name)
    b = m.n('BsdfPrincipled')
    c = srgb(col)
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*c, 1)
        b.inputs['Emission Strength'].default_value = emit
    m.link(b.outputs[0], m.out.inputs[0])
    return m.m


def crt_glass(name, tint=(10, 7, 4), rough=0.10):
    """the dark tube: nearly black, glossy, so only the room shows in it"""
    m = NT(name)
    b = m.n('BsdfPrincipled')
    b.inputs['Base Color'].default_value = (*srgb(tint), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = 1.5
    m.link(b.outputs[0], m.out.inputs[0])
    return m.m


def picture(name, path, rough=0.6, bump=0.0, metallic=0.0, spec=0.5, emit=0.0):
    """an image (sRGB, its alpha used) as a material, UV-mapped by quad()"""
    m = NT(name)
    im = m.n('TexImage')
    im.image = bpy.data.images.load(path)
    im.interpolation = 'Cubic'
    im.extension = 'EXTEND'
    b = m.n('BsdfPrincipled')
    m.link(im.outputs['Color'], b.inputs['Base Color'])
    m.link(im.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Specular IOR Level'].default_value = spec
    if emit:
        m.link(im.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    if bump:
        bw = m.n('RGBToBW')
        m.link(im.outputs['Color'], bw.inputs[0])
        bp = m.n('Bump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.01
        m.link(bw.outputs[0], bp.inputs['Height'])
        m.link(bp.outputs[0], b.inputs['Normal'])
    m.link(b.outputs[0], m.out.inputs[0])
    return m.m


# ------------------------------------------------------------------------------------------------------------- geometry
def add(name, verts, faces, mat, smooth=True, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if uvs is not None:
        uv = me.uv_layers.new(name='uv')
        for lo in me.loops:
            uv.data[lo.index].uv = uvs[lo.vertex_index]
    me.update()
    ob = bpy.data.objects.new(name, me)
    if mat:
        me.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def sharp(ob, angle=0.6):
    """smooth shading that keeps edges over an angle hard"""
    me = ob.data
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > angle:
            e.smooth = False
        elif len(e.link_faces) != 2:
            e.smooth = False
    bm.to_mesh(me)
    bm.free()
    return ob


def rr(x0, y0, x1, y1, r, z, n=7):
    """one ring: a rounded rectangle at height z, 4 * (n + 1) points, clockwise seen from the front"""
    r = max(0.01, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    return pts


def circ(x, y, r, z, n=32):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]


def loft(name, rings, mat, cap0=False, cap1=True, hard=0.6):
    n = len(rings[0])
    v = [V(*p) for r in rings for p in r]
    f = []
    for k in range(len(rings) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            f.append((a + i, b + i, b + j, a + j))
    if cap0:
        f.append(tuple(range(n)))
    if cap1:
        o = (len(rings) - 1) * n
        f.append(tuple(o + i for i in reversed(range(n))))
    return sharp(add(name, v, f, mat), hard)


def bev(x0, y0, x1, y1, r, z1, b, k=4, inward=1):
    """rings of a rounded bevel of size b that ends flat at height z1 (inward 1: the ring gets smaller going up)"""
    out = []
    for i in range(k + 1):
        a = math.pi / 2 * i / k
        d = b * (1 - math.cos(a)) * inward
        out.append(rr(x0 + d, y0 + d, x1 - d, y1 - d, max(0.5, r - d), z1 - b + b * math.sin(a)))
    return out


def box(name, x0, y0, x1, y1, r, z0, z1, b, mat, hard=0.6):
    return loft(name, [rr(x0, y0, x1, y1, r, z0)] + bev(x0, y0, x1, y1, r, z1, b), mat, hard=hard)


def frame(name, o, h, z0, z1, b, depth, slope, mat, hb=2.0, hard=0.6):
    """a housing with one opening: o = (x0, y0, x1, y1, r) outside, h = the same for the opening, depth = how far its
    sloped wall goes down, slope = how much smaller it is at the bottom"""
    x0, y0, x1, y1, r = o
    a0, c0, a1, c1, hr = h
    rings = [rr(x0, y0, x1, y1, r, z0)] + bev(x0, y0, x1, y1, r, z1, b)
    # down into the opening: a small rounded lip, then the slope
    k = 3
    for i in range(k + 1):
        a = math.pi / 2 * i / k
        d = hb * (1 - math.sin(a))
        rings.append(rr(a0 - d, c0 - d, a1 + d, c1 + d, hr + d, z1 - hb * (1 - math.cos(a))))
    rings.append(rr(a0 + slope, c0 + slope, a1 - slope, c1 - slope, max(1, hr - slope * 0.4), z1 - depth))
    rings.append(rr(a0 + slope, c0 + slope, a1 - slope, c1 - slope, max(1, hr - slope * 0.4), z1 - depth - 12))
    return loft(name, rings, mat, cap1=False, hard=hard)


def glass(name, x0, y0, x1, y1, z, bulge, mat, n=24):
    v, f, uv = [], [], []
    for j in range(n + 1):
        for i in range(n + 1):
            u, w = i / n, j / n
            zz = z + bulge * (1 - (2 * u - 1) ** 2) * (1 - (2 * w - 1) ** 2)
            v.append(V(x0 + (x1 - x0) * u, y0 + (y1 - y0) * w, zz))
            uv.append((u, 1 - w))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + n + 1, a + n + 2, a + 1))
    return add(name, v, f, mat, uvs=uv)


def quad(name, x0, y0, x1, y1, z, mat, ang=0.0, n=1, warp=None):
    """a flat picture (UV 0..1); warp(u, v) -> z offset with n x n cells for paper"""
    v, f, uv = [], [], []
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    for j in range(n + 1):
        for i in range(n + 1):
            u, w = i / n, j / n
            x, y = x0 + (x1 - x0) * u - cx, y0 + (y1 - y0) * w - cy
            dz = warp(u, w) if warp else 0
            v.append(V(cx + x * ca - y * sa, cy + x * sa + y * ca, z + dz))
            uv.append((u, 1 - w))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            f.append((a, a + n + 1, a + n + 2, a + 1))
    return add(name, v, f, mat, uvs=uv)


def disc(name, x, y, prof, mat, n=32, hard=0.7):
    """a turned part: prof = [(radius, z), ...] from the outside bottom to the middle top"""
    return loft(name, [circ(x, y, max(r, 0.01), z, n) for r, z in prof], mat, hard=hard)


def screw(x, y, r, z, mat, dark, ang=None, cross=False):
    if ang is None:
        ang = random.uniform(0, 180)
    disc('washer', x, y, [(r * 1.28, z), (r * 1.28, z + 0.7), (r * 1.18, z + 1.0)], mat)
    disc('screw', x, y, [(r, z + 0.8), (r, z + 1.8), (r * 0.9, z + 2.5), (r * 0.55, z + 3.0), (r * 0.2, z + 3.15)], mat)
    for a in ((ang, ang + 90) if cross else (ang,)):
        L, w = r * 0.86, max(0.55, r * 0.17)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        p = [(-L, -w), (L, -w), (L, w), (-L, w)]
        add('slot', [V(x + u * ca - v * sa, y + u * sa + v * ca, z + 3.25) for u, v in p], [(3, 2, 1, 0)], dark, False)


def knob(x, y, r, z, h, mat, mark, ang=0.0, teeth=18):
    n = teeth * 4
    rings = []
    for rr_, zz in ((1.12, 0), (1.12, 1.5), (1.0, 2.5), (0.97, h - 2.5), (0.86, h - 0.6), (0.70, h)):
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1.0 - (0.05 if (i % 4) in (0, 1) and 2 <= zz <= h - 1 else 0.0)
            ring.append((x + r * rr_ * k * math.cos(a), y + r * rr_ * k * math.sin(a), z + zz))
        rings.append(ring)
    rings.append(circ(x, y, r * 0.60, z + h - 0.7, n))
    loft('knob', rings, mat, hard=0.5)
    a = math.radians(ang - 90)
    ca, sa = math.cos(a), math.sin(a)
    w = max(0.8, r * 0.10)
    p = [(r * 0.15, -w), (r * 0.86, -w), (r * 0.86, w), (r * 0.15, w)]
    add('mark', [V(x + u * ca - v * sa, y + u * sa + v * ca, z + h + 0.3) for u, v in p], [(3, 2, 1, 0)], mark, False)


def cable(name, pts, r, mat, ribs=0):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = r * S
    cu.bevel_resolution = 5
    cu.resolution_u = 16
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for b, p in zip(sp.bezier_points, pts):
        b.co = V(*p)
        b.handle_left_type = b.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


_fonts = {}


def text(s, x, y, size, font, mat, z, align='CENTER', extrude=0.0, ang=0.0, squeeze=1.0, spacing=1.0, bevel=0.0):
    """letters: size = the em size in pixels, y = the baseline"""
    if font not in _fonts or _fonts[font].name not in bpy.data.fonts:
        _fonts[font] = bpy.data.fonts.load(os.path.join(FONTS, font + '.ttf'))
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body = s
    cu.font = _fonts[font]
    cu.size = size * S
    cu.align_x = align
    cu.extrude = extrude * S
    cu.bevel_depth = bevel * S
    cu.space_character = spacing
    cu.resolution_u = 6
    ob = bpy.data.objects.new('t', cu)
    ob.location = V(x, y, z)
    ob.rotation_euler = (0, 0, -math.radians(ang))
    ob.scale = (squeeze, 1, 1)
    cu.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def panel(name, outline, holes, z0, z1, b, mat):
    """a flat plate with any number of holes (2D curve, extruded and bevelled); points in pixels"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = max(0.001, (z1 - z0) / 2 - b) * S
    cu.bevel_depth = b * S
    cu.bevel_resolution = 2
    for pts in [outline] + list(holes):
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for q, p in zip(sp.points, pts):
            q.co = (p[0] * S, -p[1] * S, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    ob.location = (0, 0, (z0 + z1) / 2 * S)
    cu.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def glow(x0, y0, x1, y1, z, col, strength):
    """light that falls out of a screen on its bezel, not seen by the camera"""
    m = NT('glow')
    e = m.n('Emission')
    e.inputs[0].default_value = (*srgb(col), 1)
    e.inputs[1].default_value = strength
    m.link(e.outputs[0], m.out.inputs[0])
    ob = quad('glow', x0, y0, x1, y1, z, m.m)
    ob.visible_camera = False
    ob.visible_glossy = False
    ob.visible_shadow = False
    return ob
