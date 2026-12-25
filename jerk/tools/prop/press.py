"""A second design of the Squeeze, NOT the one in the mod (that is generator.py): a hand-press generator with six coils round the rotor. squeeze.py of commit a3409d4
belongs to it. It writes only into the folder JERK_OUT.

    JERK_PROP=WORKDIR JERK_OUT=FOLDER blender -b --factory-startup -P prop/press.py -- [texture size] [samples]      -> meshes/JERK/squeeze.nif, textures/JERK/squeeze*.dds

What drives what: the lever carries a toothed arc (92 teeth to a full turn). It turns a small pinion (9) on the upper shaft by 106 degrees a press. A
ratchet on that shaft takes the big brass wheel (34) along on the press and lets it run on when the lever comes back. The wheel turns the rotor's pinion
(9): 402 degrees a press. The rotor is a heavy disc with six magnets, it spins between six coils on an iron ring; from there wires go to the rectifier
(the red fins), the capacitor, the terminal strip and the socket at the bottom. A spring throws the lever open.

Units = game units (1 = 1.43 cm). +X the lever's side, +Z up, -Y towards the player. Nodes that move: ##JERKLever, ##JERKPinion, ##JERKGear, ##JERKRotor,
##JERKSpring1 - 7 (squeeze.py), ##JERKNeedle (Meter.gek); JERKLampRed is shown and hidden, JERKDial glows."""
import sys, math, os
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; sys.argv = sys.argv[:1]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, bmesh, numpy as np
import model, bake, nifw
from model import Part, rrect, V, M
from mathutils.geometry import tessellate_polygon
from PIL import Image, ImageDraw, ImageFont
RES, SMP = [int(a) for a in ARG[:2]] if len(ARG) > 1 else (2048, 6)
OUT = bake.OUT; DATA = os.environ.get('JERK_OUT') or sys.exit('JERK_OUT: the folder to write to')

# ---- sizes ----------------------------------------------------------------------------------------------------------------
MOD = 0.0912                                                            # the teeth's size: diameter / number of teeth, the same for all four wheels
N_ARC, N_PIN, N_BIG, N_ROT = 92, 9, 34, 9
R_ = lambda n: n * MOD / 2
H = V((3.003, 0, 4.417))                                                # the lever's bolt; squeeze.py HINGE
TH = -118.0                                                             # from the bolt to the upper shaft, and from there to the rotor (degrees in x, z)
D_ = lambda a: V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
A = H + D_(TH) * (R_(N_ARC) + R_(N_PIN))                                # the upper shaft
G = A + D_(TH) * (R_(N_BIG) + R_(N_ROT))                                # the rotor's shaft
MC, MR = V((-0.55, 0, 3.36)), 1.20                                      # the meter
LAMP = V((1.30, -1.36, 2.62))
SPR = V((1.56, 0, 1.63)); SPL, SPN = 1.45, 7                              # the spring: its seat in a pocket of the frame, its length, its turns
Y_DIAL, Y_PLATE = -1.60, (-1.36, -1.25)

# ---- materials ------------------------------------------------------------------------------------------------------------
B = bake.BASE
B.update(paint=((.088, .104, .086), (.060, .072, .060), .26, .34), ochre=((.56, .320, .045), (.42, .230, .035), .24, .14), black=((.040, .041, .042), (.024, .024, .025), .35, .25),
         olive=((.115, .125, .050), (.075, .082, .034), .20, .12), coil=((.62, .215, .070), (.40, .125, .040), .75, .5), lam=((.125, .120, .118), (.075, .070, .068), .5, .3),
         ferrite=((.050, .050, .054), (.030, .030, .032), .3, .15), seln=((.36, .070, .030), (.23, .045, .022), .25, .15), leather=((.125, .060, .026), (.070, .034, .016), .14, .08),
         white=((.50, .47, .38), (.38, .34, .26), .12, .08), paper=((.42, .34, .20), (.30, .22, .12), .1, .05), lampon=((.80, .055, .030), (.70, .040, .022), .8, .8), lampoff=((.13, .010, .007), (.09, .008, .006), .8, .8))
bake.PAINTS.update({'ochre', 'black', 'olive', 'seln', 'white'}); bake.DECALS.clear(); bake.INK.update(ochre=(.018, .015, .012), paint=(.42, .39, .29))
bake.METAL.update(coil=((.16, .050, .020), .35), lam=((.13, .055, .024), .55), ferrite=((.10, .045, .022), .25))


font = lambda q: ImageFont.truetype(next(p for p in ('/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf') if os.path.exists(p)), int(q))


def decals():
    f = font
    im = Image.new('L', (400, 1240), 0); d = ImageDraw.Draw(im)          # the yellow plate's right side: what it is, and the lamp's name
    t = Image.new('L', (900, 400), 0); q = ImageDraw.Draw(t); q.text((450, 130), 'J.E.R.K.', font=f(190), fill=255, anchor='mm'); q.text((450, 300), 'HAND  DYNAMO', font=f(86), fill=255, anchor='mm')
    im.paste(t.rotate(90, expand=True), (0, 0)); d.text((200, 1010), 'LOW', font=f(150), fill=255, anchor='mm'); d.polygon([(200, 1190), (150, 1100), (250, 1100)], fill=255)
    im.save(OUT + 'plate.png'); bake.DECALS['ochre'] = (OUT + 'plate.png', 1, 1.30, 3.70, .52, 1.60, (-1,))
    im = Image.new('L', (1500, 700), 0); d = ImageDraw.Draw(im)          # the back, sprayed through a stencil
    d.text((750, 220), 'J.E.R.K.', font=f(330), fill=255, anchor='mm'); d.text((750, 500), '6V — DC   3 W', font=f(170), fill=255, anchor='mm')
    for x in (420, 700, 960, 1180): d.line([(x, 0), (x + 4, 700)], fill=0, width=16)
    im.save(OUT + 'back.png'); bake.DECALS['paint'] = (OUT + 'back.png', 1, 0.0, 3.2, 3.2, 1.5, (1,))


# ---- shapes ---------------------------------------------------------------------------------------------------------------
class P(Part):
    """a Part that lays out its own texture islands, in real size: what is turned or drawn out is one strip, every flat side one piece"""
    def __init__(s, name, pivot=(0, 0, 0)): super().__init__(name, pivot); s.uv = s.bm.loops.layers.uv.new('UVMap'); s.k = 0

    def isle(s): s.k += 1; return s.k * 37.0 % 1009

    def flat(s, faces):
        """one flat piece, seen along its normal"""
        faces = list(faces); faces[0].normal_update(); n = faces[0].normal.copy(); a = n.orthogonal().normalized() if max(abs(q) for q in n) < .999 else V((0, 0, 1)) if abs(n.z) < .9 else V((1, 0, 0)); b = n.cross(a); o = s.isle()
        for f in faces:
            for l in f.loops: l[s.uv].uv = (l.vert.co @ a + o, l.vert.co @ b)

    def loft(s, rings, mat, cap0=True, cap1=True, closed=False, smooth=True):
        old = set(s.bm.faces); R = super().loft(rings, mat, cap0, cap1, closed, smooth); n = len(R[0]); o = s.isle(); at = {}
        long = lambda r: [(r[(i + 1) % n].co - r[i].co).length for i in range(n)]; best = max(R, key=lambda r: sum(long(r))); U = np.concatenate([[0], np.cumsum(long(best))]); v = 0.0
        for j, r in enumerate(R):
            if j: v += max(.004, float(np.mean([(p.co - q.co).length for p, q in zip(r, R[j - 1])])))
            for i, q in enumerate(r): at[q] = (i, v)
        for f in s.bm.faces:
            if f in old: continue
            if len(f.verts) == n and len({at[q][1] for q in f.verts}) == 1: s.flat([f]); continue
            i = [at[l.vert][0] for l in f.loops]; wrap = max(i) == n - 1 and min(i) == 0 and n > 2
            for l in f.loops: k, w = at[l.vert]; l[s.uv].uv = (U[n if wrap and k == 0 else k] + o, w)
        return R

    def box(s, c, d, mat, bevel=0.06, rot=None, seg=1):
        old = set(s.bm.faces); super().box(c, d, mat, bevel, rot, seg)
        new = [f for f in s.bm.faces if f not in old]; q = (rot or M.Identity(3)).transposed(); six = {}
        for f in new: f.normal_update(); n = q @ f.normal; k = max(range(3), key=lambda i: abs(n[i]) + .01 * i); six.setdefault((k, n[k] > 0), []).append(f)
        for v in six.values(): v.sort(key=lambda f: -f.calc_area()); s.flat(v)

    def plate(s, line, lo, hi, mat, holes=(), axis='y', smooth=False):
        """a sheet of any outline with holes, cut out of a plane and lo..hi thick: axis 'y' takes (x, z), 'x' (y, z), 'z' (x, y)"""
        to = {'y': lambda a, b, c: V((a, c, b)), 'x': lambda a, b, c: V((c, a, b)), 'z': lambda a, b, c: V((a, b, c))}[axis]; mi = s._m(mat); loops = [list(line)] + [list(h) for h in holes]
        flat = [p for l in loops for p in l]; tri = tessellate_polygon([[V((a, b, 0)) for a, b in l] for l in loops]); vs = [[s.bm.verts.new(to(a, b, c)) for a, b in flat] for c in (lo, hi)]
        def face(v, uv):
            try: f = s.bm.faces.new(v)
            except ValueError: return
            f.material_index = mi; f.smooth = True
            for l, q in zip(f.loops, uv): l[s.uv].uv = q
        o0, o1 = s.isle(), s.isle(); P0, P1 = [(a + o0, b) for a, b in flat], [(o1 - a, b) for a, b in flat]
        for a, b, c in tri: face([vs[0][a], vs[0][b], vs[0][c]], (P0[a], P0[b], P0[c])); face([vs[1][c], vs[1][b], vs[1][a]], (P1[c], P1[b], P1[a]))
        k = 0
        for l in loops:
            n = len(l); o = s.isle(); u = 0.0
            for i in range(n): a, b = k + i, k + (i + 1) % n; d = math.dist(flat[a], flat[b]); face([vs[0][a], vs[0][b], vs[1][b], vs[1][a]], ((u + o, 0), (u + d + o, 0), (u + d + o, hi - lo), (u + o, hi - lo))); u += d
            k += n

    def bolt(s, p, axis, r=.15, h=.11, mat='steel', n=6, shank=0.0):
        """a nut with the end of its rod; shank: how far the rod goes back"""
        s.lathe([(r, -.01), (r, h * .8), (r * .86, h)], mat, p, axis, n, cap0=False); s.lathe([(r * .52, -shank), (r * .52, h * 1.45), (r * .40, h * 1.75)], mat, p, axis, 8, cap0=shank > 0)

    def slot(s, p, axis, r=.12, mat='steel', turn=.5):
        """a round head with a slot"""
        ax = V(axis).normalized(); s.lathe([(r, -.01), (r, .035), (r * .8, .065)], mat, p, ax, 10, cap0=False); q = V((0, 0, 1)).rotation_difference(ax).to_matrix()
        s.box(V(p) + ax * .062, (r * 1.45, r * .24, .012), 'dark', 0, q @ M.Rotation(turn, 3, 'Z'))

    def bead(s, a, b, r=.055, n=9, seed=1):
        """a weld seam, hand laid"""
        a, b = V(a), V(b); rng = np.random.default_rng(seed); k = [a.lerp(b, i / (n - 1)) for i in range(n)]
        s.tube([p + V(rng.uniform(-.012, .012, 3)) for p in k], [r * (1.15 if i % 2 else .82) * rng.uniform(.9, 1.1) for i in range(n)], 'steel', 6)


circ = lambda c, r, n=16, a0=0.0: [(c[0] + r * math.cos(a0 + 2 * math.pi * i / n), c[1] + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]
xz = lambda v: (v[0], v[2])


def rounded(pts, r, k=4):
    """a polygon with its corners rounded; r: one radius or one for each corner"""
    out = []; n = len(pts); rr = r if isinstance(r, (list, tuple)) else [r] * n
    for i in range(n):
        p, a, b = [np.array(pts[j % n], float) for j in (i, i - 1, i + 1)]; q = rr[i]
        if q <= 0: out.append(tuple(p)); continue
        u, w = (a - p) / np.linalg.norm(a - p), (b - p) / np.linalg.norm(b - p); h = math.acos(max(-1, min(1, float(u @ w)))) / 2; t = min(q / math.tan(h), .48 * min(np.linalg.norm(a - p), np.linalg.norm(b - p)))
        for j in range(k): f = j / (k - 1); out.append(tuple((1 - f) ** 2 * (p + t * u) + 2 * f * (1 - f) * p + f * f * (p + t * w)))
    return out


def tooth(c, r, n, mid):
    """one tooth's outline points round c, about the direction mid (degrees), counter-clockwise"""
    p = 360 / n; out = []
    for da, dr in ((-.33, -1.15), (-.25, 0.0), (-.125, .92), (.125, .92), (.25, 0.0), (.33, -1.15)):
        a = math.radians(mid + da * p); q = r + dr * MOD; out.append((c[0] + q * math.cos(a), c[1] + q * math.sin(a)))
    return out


def wheel(c, n, a0): return [p for i in range(n) for p in tooth(c, R_(n), n, a0 + 360 * i / n)]


def bez(p, n=12):
    p = [V(q) for q in p]; return [((1 - t) ** 3) * p[0] + 3 * ((1 - t) ** 2) * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3] for t in [i / (n - 1) for i in range(n)]]


def chain(*p, k=5):
    """a soft curve through points"""
    p = [V(q) for q in p]; q = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for i in range(k): t = i / k; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-1]]


def frame():
    b = P('JERKBody')
    # the chassis: one sheet, cut by hand, folded at the left for the fingertips and at the right for the lever
    b.plate(rounded([(-2.35, -4.40), (-1.70, -5.20), (1.60, -5.20), (2.12, -4.80), (2.12, -3.60), (1.56, -3.20)] + [xz(G + D_(a) * 2.24) for a in range(-42, 43, 12)] + [(1.80, .62), (2.20, 1.00), (2.20, 5.0), (-1.75, 5.0), (-2.35, 4.45)], [.25, .3, .3, .2, .2, .1] + [0] * 8 + [.1, .1, .05, .25, .25]), 1.07, 1.23, 'paint', [circ((-1.75, 1.2), .20, 12)])
    b.plate(rounded([(1.20, -4.60), (-.16, -4.35), (-.30, -4.15), (-.30, 1.25), (-.12, 1.45), (1.20, 1.85)], .14), -2.35, -2.21, 'paint', [circ((.55, z), .19, 12) for z in (-3.9, 1.05)], axis='x')
    b.plate(rounded([(1.20, .70), (-.35, 1.05), (-.55, 1.30), (-.55, 4.95), (1.20, 4.95)], .12), 2.20, 2.35, 'paint', [circ((.0, 2.75), .27, 12), circ((.62, 3.55), .22, 12), circ((.62, 1.95), .22, 12)], axis='x')
    # a rubber hose slit open and pushed over the left edge: that is where the fingers pull
    b.tube([(-2.28, -.30, z) for z in np.linspace(-4.2, 1.2, 12)], .15, 'rubber', 8)
    # the top: a plate for the thumb with a rubber pad, the bottom: a shelf for the socket
    b.plate(rounded([(-2.2, 1.23), (2.35, 1.23), (2.35, -1.10), (2.05, -1.30), (-1.95, -1.30), (-2.2, -1.05)], [.05, .05, .15, .1, .1, .15]), 4.98, 5.12, 'paint', axis='z')
    b.plate(rounded([(.30, .85), (2.22, .85), (2.22, -1.12), (.30, -1.12)], .18), 5.11, 5.23, 'rubber', axis='z')
    for i in range(6): b.box((1.26, -.90 + i * .31, 5.235), (1.62, .13, .05), 'rubber', .02)
    b.plate(rounded([(-1.75, 1.23), (1.80, 1.23), (1.80, -.72), (1.50, -.98), (-1.45, -.98), (-1.75, -.72)], [.05, .05, .15, .1, .1, .15]), -5.20, -5.06, 'paint', axis='z')
    b.lathe([(.44, -5.21), (.44, -5.40), (.34, -5.46), (.34, -5.89)], 'brass', (.085, 0, 0), (0, 0, 1), 14, cap0=False); b.lathe([(.56, -5.32), (.56, -5.21)], 'steel', (.085, 0, 0), (0, 0, 1), 6)
    # the lever's bearing: two ears welded to the right side
    ear = rounded([(2.22, 3.55), (2.95, 3.80), (3.44, 4.20), (3.44, 4.72), (3.10, 4.96), (2.22, 4.96)], [.03, .1, .25, .3, .1, .03])
    for q in (-1, 1): b.plate(ear, *sorted((q * .57, q * .72)), 'steel'); b.bead((2.37, q * .74, 3.65), (2.37, q * .74, 4.88), seed=3 + q)
    b.lathe([(.15, -.76), (.15, .76)], 'steel', H, (0, 1, 0), 10); b.bolt(H + V((0, -.72, 0)), (0, -1, 0), .25, .15); b.bolt(H + V((0, .72, 0)), (0, 1, 0), .23, .13)
    # the spring sits in a tube that goes through the right side
    b.lathe([(.05, 1.49), (.40, 1.49), (.45, 1.54), (.45, 2.43), (.42, 2.45), (.39, 2.43), (.39, 1.55), (.05, 1.55)], 'steel', V((0, 0, 1.63)), (1, 0, 0), 16, False, False); b.lathe([(.56, 2.33), (.56, 2.41), (.44, 2.41)], 'steel', V((0, 0, 1.63)), (1, 0, 0), 6, False, False)

    # ---- the iron ring with six poles, bolted to three rods
    cut = []; seg = 7
    for i in range(6):
        m = 90 + 60 * i; w = .20                                        # the pole's half width
        a = lambda r: math.degrees(math.asin(w / r)); q = lambda r, d: (G.x + r * math.cos(math.radians(m + d)), G.z + r * math.sin(math.radians(m + d)))
        cut += [q(1.68, a(1.68) - 60 + (60 - 2 * a(1.68)) * k / seg) for k in range(seg + 1)] + [q(1.10, -a(1.10)), q(1.02, -21), q(.94, -21), q(.92, -10), q(.92, 0), q(.92, 10), q(.94, 21), q(1.02, 21), q(1.10, a(1.10))]
    b.plate(circ(xz(G), 1.98, 48), -.28, .50, 'lam', [cut])
    for a in (0, 120, 240):
        p = G + D_(a + 30) * 1.98; b.box(p + V((0, .1, 0)), (.42, .34, .36), 'steel', .05, M.Rotation(-math.radians(a + 30), 3, 'Y')); q = G + D_(a + 30) * 2.03
        b.lathe([(.09, 0), (.09, 1.25)], 'steel', V((q.x, -.16, q.z)), (0, 1, 0), 8); b.bolt((q.x, -.16, q.z), (0, -1, 0), .14, .10)
    # six coils, wound by hand: rows of wire, a paper collar at both ends, enamelled links from one to the next
    for i in range(6):
        m = 90 + 60 * i; e = D_(m); t = D_(m + 90); rows = 7; lay = []; rng = np.random.default_rng(20 + i); put = lambda r, w, d, k=3: [G + e * r + t * x + V((0, y + .11, 0)) for x, y, _ in rrect(w, d, .17, 0, k=k)]
        for j in range(rows):
            r = 1.17 + .44 * (j + .5) / rows; w, d = .98 + .86 * (r - 1.1), 1.20 + rng.uniform(-.03, .03); w += rng.uniform(-.02, .02); lay += [put(r - .027, w - .055, d - .055), put(r, w, d), put(r + .024, w - .02, d - .02)]
        b.loft(lay, 'coil')
        for r0, w in ((1.115, 1.02), (1.625, 1.44)): b.loft([put(r0, w, 1.27, 3), put(r0 + .04, w, 1.27, 3)], 'paper')
        n = D_(m + 60); s0, s1 = G + e * 1.42 + t * .42 + V((0, -.47, 0)), G + n * 1.42 - D_(m + 150) * .42 + V((0, -.47, 0)); c = G + D_(m + 30) * 1.78 + V((0, -.50 - .05 * (i % 2), 0))
        if i != 4: b.tube(bez([s0, s0 + t * .1 + e * .3 + V((0, -.10, 0)), c, s1], 10), .036, 'coil', 6)
    # a piece of cloth tape holds one of them
    m = 90 + 60 * 2; e, t = D_(m), D_(m + 90); b.loft([[G + e * r + t * x + V((0, y + .11, 0)) for x, y, _ in rrect(1.30 + o, 1.26 + o, .18, 0, k=3)] for r, o in ((1.28, 0), (1.30, .04), (1.48, .05), (1.50, 0))], 'cloth')

    # ---- the strap in front: the bearings of both shafts, on two rods
    u, v = D_(TH), D_(158); p0, p1 = G + u * 2.24, A + v * 1.86; end = lambda p, a, r, n=8: [xz(p + D_(a - 90 + 180 * i / n) * r) for i in range(n + 1)]
    waist = lambda p, a, r: [xz(p + D_(a + d) * r) for d in (-35, -12, 12, 35)]                                        # the bar is wider round a bearing
    b.plate(end(p0, TH, .22) + waist(G, TH + 90, .33) + end(A, TH + 180, .33) + waist(G, TH - 90, .33), -1.76, -1.64, 'steel', [circ(xz(G), .20, 12), circ(xz(A), .20, 12)])
    b.plate(end(p1, 158, .21) + end(A, 158 + 180, .29), -1.735, -1.625, 'steel', [circ(xz(A), .20, 12)])                                  # a second one, welded on
    e = [A + v * .34 + D_(158 + q) * .20 + V((0, -1.745, 0)) for q in (90, -90)]; b.bead(*e, r=.045, n=7)
    for p in (G, A): b.lathe([(.125, -1.58), (.27, -1.58), (.27, -1.80), (.22, -1.86), (.125, -1.86)], 'brass', V((p.x, 0, p.z)), (0, 1, 0), 14, False, False)
    b.lathe([(.05, 0), (.075, .02), (.075, .10), (.04, .13)], 'brass', V((A.x + .13, -1.83, A.z + .20)), (0, -1, .5), 8)              # an oiler
    for p in (p0, p1):
        b.lathe([(.125, -1.64), (.125, 1.09)], 'steel', V((p.x, 0, p.z)), (0, 1, 0), 8); b.bolt((p.x, -1.76, p.z), (0, -1, 0), .17, .12); b.lathe([(.18, -1.64), (.18, -1.58)], 'steel', V((p.x, 0, p.z)), (0, 1, 0), 10); b.lathe([(.20, .98), (.20, 1.07)], 'steel', V((p.x, 0, p.z)), (0, 1, 0), 6)
    for p in (G, A): b.lathe([(.32, .84), (.32, 1.08)], 'brass', V((p.x, 0, p.z)), (0, 1, 0), 12)

    # ---- the meter: a round instrument in a yellow plate on four rods
    plate = rounded([(-2.18, 2.45), (-1.72, 1.90), (.62, 1.90), (1.02, 2.12), (1.78, 2.12), (1.86, 2.30), (1.80, 4.52), (1.42, 4.86), (-1.84, 4.90), (-2.20, 4.50)], .13)
    b.plate(plate, *Y_PLATE, 'ochre', [circ(xz(MC), MR + .02, 28)])
    for x, z in ((-1.95, 2.52), (-1.90, 4.62), (1.50, 4.52)): b.lathe([(.10, -1.25), (.10, 1.08)], 'brass', (x, 0, z), (0, 1, 0), 6); b.slot((x, Y_PLATE[0], z), (0, -1, 0), .13, turn=x + z)
    b.slot((.92, Y_PLATE[0], 4.62), (0, -1, 0), .10, 'brass', .2); b.slot((-.4, Y_PLATE[0], 2.02), (0, -1, 0), .08, 'brass', 1.1) if 0 else None
    c0 = V((MC.x, 0, MC.z)); f = (0, -1, 0)
    b.lathe([(MR - .25, .28), (MR + .0, .40), (MR + .0, 1.27)], 'black', c0, f, 28, True, False)
    b.lathe([(MR + .20, 1.34), (MR + .22, 1.40), (MR + .22, 1.50), (MR + .14, 1.60), (MR + .13, 1.72), (MR + .06, 1.78), (MR - .01, 1.76), (MR - .01, 1.55)], 'steel', c0, f, 36, False, False)
    b.lathe([(MR, 1.585), (.02, 1.585)], 'black', c0, f, 28, False, True)
    for a in (20, 140, 260): b.slot(c0 + D_(a) * (MR + .18) + V((0, -1.50, 0)), f, .07, 'brass', a)
    for x in (-.3, .3): b.lathe([(.12, .10), (.12, .22), (.06, .22), (.06, .30)], 'brass', c0 + V((x, 0, -.35)), f, 6)
    # the lamp's socket and the dark glass in it; the lit one lies over it
    b.lathe([(.32, .0), (.32, .07), (.27, .12), (.21, .12), (.21, .04)], 'steel', LAMP, f, 14, False, False); b.lathe(LENS[0], 'lampoff', LAMP, f, 12, False)

    # ---- what makes a battery's current of it: rectifier fins on a rod, a capacitor in a clip, the terminal strip
    r0 = V((-1.02, -.30, -4.26)); b.lathe([(.07, -.98), (.07, .98)], 'steel', r0, (1, 0, 0), 8)
    for i in range(7): b.box(r0 + V((-.66 + .22 * i, 0, 0)), (.045, .92, .92), 'seln', .012, M.Rotation(.02 * ((i * 5) % 3 - 1), 3, 'Y'))
    for i in range(6): b.lathe([(.15, -.07), (.15, .07)], 'paper', r0 + V((-.55 + .22 * i, 0, 0)), (1, 0, 0), 8, False, False)
    for q in (-1, 1): b.bolt(r0 + V((q * .80, 0, 0)), (q, 0, 0), .16, .11); b.plate(rounded([(-.17, -5.07), (.17, -5.07), (.17, -4.12), (-.17, -4.12)], [0, 0, .15, .15]), r0.x + q * .74 - .03, r0.x + q * .74 + .03, 'steel', axis='x') if 0 else b.box((r0.x + q * .76, .02, -4.66), (.06, .34, .84), 'steel', .015)
    k0 = V((1.18, .02, -4.02)); b.lathe([(.36, -.86), (.43, -.80), (.43, .74), (.38, .80), (.34, .76)], 'olive', k0, (1, 0, 0), 18); b.lathe([(.33, .75), (.33, .80)], 'paper', k0, (1, 0, 0), 14, False)
    b.lathe([(.435, -.60), (.442, -.58), (.442, -.50), (.435, -.48)], 'white', k0, (1, 0, 0), 18, False, False); b.lathe([(.44, -.13), (.475, -.13), (.475, .13), (.44, .13)], 'steel', k0, (1, 0, 0), 18, False, False)
    b.box(k0 + V((0, -.30, -.52)), (.26, .07, .62), 'steel', .02)
    for z in (-.14, .14): b.lathe([(.045, .78), (.045, .92)], 'brass', k0 + V((0, z, 0)), (1, 0, 0), 6)
    ts = V((1.02, -.70, -4.80)); b.box(ts, (1.30, .34, .44), 'bakelite', .04)
    for i in range(3): x = ts.x - .43 + .43 * i; b.box((x, -.88, -4.80), (.26, .05, .34), 'brass', .015); b.slot((x, -.90, -4.76), f, .095, 'steel', .4 + i)
    for i in range(2): b.box((ts.x - .215 + .43 * i, -.90, -4.80), (.05, .12, .46), 'bakelite', .015)
    # the wires, one after the other as the current runs
    m4, m5 = 90 + 60 * 4, 90 + 60 * 5; s = G + D_(m4) * 1.42 + D_(m4 + 90) * .42 + V((0, -.47, 0)); red, blk = 'wire', 'rubber'
    b.tube(chain(s, s + V((.1, -.12, -.25)), (1.62, -.62, -3.05), (1.95, -.55, -3.50), (1.96, -.30, -4.62), (.2, -.50, -4.98), (-.10, -.32, -4.75), (-.12, -.30, -4.40)), .055, blk, 6)
    s = G + D_(m4 - 60) * 1.42 - D_(m4 + 30) * .42 + V((0, -.47, 0)); b.tube(chain(s, s + V((-.25, -.16, -.05)), (-1.72, -.50, -3.10), (-2.04, -.40, -3.75), (-2.0, -.30, -4.20), (-1.90, -.30, -4.26)), .055, red, 6)
    b.tube(chain((-1.35, -.72, -4.62), (-1.0, -.86, -4.86), (-.3, -.84, -4.95), (.25, -.92, -4.98), (.59, -.92, -4.86)), .055, red, 6)
    b.tube(chain((2.10, .16, -4.02), (2.12, -.3, -4.2), (1.95, -.80, -4.55), (1.60, -.95, -4.72), (1.45, -.93, -4.80)), .055, red, 6); b.tube(chain((2.10, -.12, -4.02), (2.08, -.5, -4.25), (1.5, -.88, -4.50), (1.12, -.98, -4.62), (1.02, -.93, -4.78)), .05, blk, 6)
    # two thin leads up the left side to the meter, taped to the edge
    for x, y, c, mat in ((-2.06, -.12, .3, red), (-2.02, .02, -.3, 'coil')): b.tube(chain((-1.62, y - .55, -4.60), (-1.95, y - .30, -4.72), (x, y, -4.2), (x, y, -2.6), (x + .02, y - .05, -.6), (x, y, 1.0), (x + .12, y - .10, 1.75), (-1.5 + .4 * (c > 0), -.12, 2.55), (MC.x + c, -.18, MC.z - .36)), .045, mat, 6)
    for z, a in ((.35, .06), (-2.75, -.05)):
        q = M.Rotation(a, 3, 'X'); o = V((-2.20, -.12, z)); b.loft([[o + q @ V((x * (1 + e), y * (1 + e), h)) for x, y, _ in rrect(.46, .62, .16, 0, k=3)] for h, e in ((-.21, 0), (-.18, .05), (.17, .06), (.21, 0))], 'cloth')
    b.box((-2.42, .16, .18), (.03, .20, .44), 'cloth', .01, M.Rotation(.5, 3, 'X'))
    return b.finish()


LENS = ([(.215, .03), (.205, .15), (.14, .23), (.05, .26)], [(.222, .03), (.212, .156), (.146, .238), (.052, .268)])
# the old lever's sides at these heights, so that the palm finds the same lever: (z, inner x, outer x)
SIDE = [(-4.28, 4.33, 4.70), (-4.10, 4.24, 4.82), (-3.55, 4.14, 4.84), (-2.85, 4.10, 4.82), (-2.15, 4.04, 4.76), (-1.45, 3.96, 4.66), (-1.10, 3.92, 4.61), (-.40, 3.66, 4.35), (.30, 3.41, 4.03), (1.00, 3.20, 3.78), (1.70, 3.02, 3.55), (2.40, 2.96, 3.51), (3.10, 2.92, 3.49), (3.80, 2.84, 3.41)]


def lever():
    """a bar of sheet folded to a channel, a leather pad where the palm lies, the toothed arc bolted on in front"""
    l = P('JERKLever', H); eye = [xz(H + D_(a) * .36) for a in range(-20, 215, 25)]
    for q in (-1, 1): l.plate([(x0, z) for z, x0, _ in SIDE[::-1]][::-1][::-1] + [(x1 - .03, z) for z, _, x1 in SIDE] + eye, *sorted((q * .33, q * .45)), 'steel', [circ((3.27, 2.6), .13, 10), circ((3.6, .30), .12, 10)] if q > 0 else [circ((3.27, 2.6), .13, 10)])
    n = len(SIDE); ring = [[(x1 - .16, -.42, z), (x1, -.42, z), (x1 + .0, .42, z), (x1 - .16, .42, z)] for z, _, x1 in SIDE] + [[(3.24, -.42, 4.10), (3.40, -.42, 4.10), (3.40, .42, 4.10), (3.24, .42, 4.10)], [(3.18, -.42, 4.62), (3.33, -.42, 4.66), (3.33, .42, 4.66), (3.18, .42, 4.62)]]
    l.loft(ring, 'steel'); l.lathe([(.30, -.54), (.30, .54)], 'steel', H, (0, 1, 0), 14)
    pad = [r for r in SIDE if -4.0 < r[0] < -.9]; rr = []
    for i in range(15):
        z = -3.92 + i * 2.95 / 14; xi, xo = [float(np.interp(z, [r[0] for r in SIDE], [r[k] for r in SIDE])) for k in (1, 2)]; e = -.05 if i in (0, 14) else .012 * (i % 2)
        rr.append([(x + (xi + xo) / 2, y, z) for x, y, _ in rrect(xo - xi + .05 + e, .98 + e, .24, 0, k=5)])
    l.loft(rr, 'leather')
    for z in (-3.72, -1.18): xi, xo = [float(np.interp(z, [r[0] for r in SIDE], [r[k] for r in SIDE])) for k in (1, 2)]; l.loft([[(x + (xi + xo) / 2, y, z + h) for x, y, _ in rrect(xo - xi + .10 + o, 1.03 + o, .25, 0, k=5)] for h, o in ((-.10, -.07), (-.08, 0), (.08, 0), (.10, -.07))], 'cloth')
    # the arc: teeth from 7 degrees past the pinion at rest to 7 past it at the end of the press
    ra, p = R_(N_ARC), 360 / N_ARC; ks = range(-2, 8); arc = [q for k in ks for q in tooth(xz(H), ra, N_ARC, TH + k * p)]; a0, a1 = TH - 2.6 * p, TH + 7.6 * p; at = lambda a, r: xz(H + D_(a) * r)
    line = [at(a0, ra - .10)] + arc + [at(a1, ra - .02)] + [at(a, ra + .02) for a in np.linspace(a1 + 1, -86, 2)] + rounded([(3.86, .02), (4.02, .20), (3.84, 1.02), (3.40, 1.16)], [.08, .1, .1, .08]) + [at(a, ra - .50) for a in np.linspace(-90, a0 + 2.5, 9)] + [at(a0 + .6, ra - .40), at(a0, ra - .25)]
    l.plate(line, -1.44, -1.27, 'steel', [circ(at(a, ra - .28), .11, 10) for a in (-94, -101, -108)])
    for x, z in ((3.62, .28), (3.55, .80)): l.lathe([(.13, .40), (.13, 1.27)], 'brass', (x, 0, z), (0, -1, 0), 6); l.bolt((x, -1.44, z), (0, -1, 0), .15, .10)
    l.lathe([(.33, 0), (.33, .09), (.25, .09)], 'steel', V((3.02, 0, 1.63)), (-1, 0, 0), 12, False, False); l.box((3.10, 0, 1.63), (.10, .80, .84), 'steel', .02)
    return l.finish()


def turning():
    """the two halves of the upper shaft and the rotor"""
    s = P('JERKPinion', A); c = xz(A)                                    # turned by the arc: pinion, ratchet wheel
    s.plate(wheel(c, N_PIN, TH + 180 + 180 / N_PIN), -1.50, -1.20, 'steel'); s.lathe([(.12, -1.93), (.12, -.60)], 'steel', V((A.x, 0, A.z)), (0, 1, 0), 10)
    saw = [q for i in range(14) for q in ((c[0] + .62 * math.cos(2 * math.pi * i / 14), c[1] + .62 * math.sin(2 * math.pi * i / 14)), (c[0] + .48 * math.cos(2 * math.pi * (i + .12) / 14), c[1] + .48 * math.sin(2 * math.pi * (i + .12) / 14)))]
    s.plate(saw, -1.17, -1.06, 'steel'); s.slot((A.x, -1.93, A.z), (0, -1, 0), .11, 'steel', .4); pin = s.finish()
    g = P('JERKGear', A); hol = [circ(xz(A + D_(TH + 36 + 72 * i) * 1.00), .27 + (.02 if i == 2 else 0), 14) for i in range(5)]
    g.plate(wheel(c, N_BIG, TH), -.98, -.80, 'brass', hol); g.lathe([(.36, -1.03), (.36, -.70), (.30, -.62), (.30, .84)], 'steel', V((A.x, 0, A.z)), (0, 1, 0), 14)
    for a in (20, 200):                                                 # two pawls with their bolts and springs
        p = A + D_(a) * .82; t = D_(a + 90); e = D_(a); g.plate([xz(p + e * .09 - t * .08), xz(p + e * .10 + t * .10), xz(p - e * .20 + t * .42), xz(p - e * .30 + t * .40), xz(p - e * .08 - t * .08)][::1], -1.16, -1.05, 'steel'); g.slot((p.x, -1.16, p.z), (0, -1, 0), .085, 'brass', a); g.box((p.x, -1.02, p.z), (.14, .08, .14), 'brass', .01)
        g.tube([p + e * .16 + t * k + V((0, -1.08, 0)) for k in (-.1, .15, .36)] + [p - e * .10 + t * .40 + V((0, -1.08, 0))], .022, 'steel', 5)
    q = A + D_(TH + 72) * 1.30; g.plate([xz(q + D_(TH + 72 + a) * r) for a, r in ((90, .06), (180, .10), (270, .06), (0, .10))], -.985, -.975, 'white') if 0 else None
    gear = g.finish()
    r = P('JERKRotor', G); o = V((G.x, 0, G.z)); y = (0, 1, 0)
    r.lathe([(.125, -1.93), (.125, .86)], 'steel', o, y, 10); r.slot((G.x, -1.93, G.z), (0, -1, 0), .115, 'steel', .9); r.plate(wheel(xz(G), N_ROT, TH + 180 + 180 / N_ROT), -1.06, -.72, 'steel')
    r.lathe([(.30, -.72), (.30, -.60)], 'brass', o, y, 12)
    # the heavy disc: thick at the rim, five holes drilled in it, one side marked with yellow paint
    hol = [circ(xz(G + D_(72 * i + 10) * .60), .155, 12) for i in range(5)]; r.plate(circ(xz(G), .86, 40), -.58, -.46, 'steel', hol); r.lathe([(.80, -.60), (.84, -.66), (.985, -.66), (1.0, -.64), (1.0, -.44), (.80, -.42)], 'seln', o, y, 40, False, False)
    a = [D_(d) for d in np.linspace(-13, 13, 5)]; r.loft([[tuple(G + e * q + V((0, h, 0))) for e in a for q in (r1,)] + [tuple(G + e * q + V((0, h, 0))) for e in a[::-1] for q in (r2,)] for h, r1, r2 in ((-.655, .84, .99), (-.668, .845, .985))], 'ochre')
    # the magnets on their iron core, held by a wire band
    r.lathe([(.56, -.44), (.56, .52)], 'lam', o, y, 18)
    for i in range(6):
        m = 60 * i; w = 25; pts = [xz(G + D_(m + d) * .85) for d in np.linspace(-w, w, 6)] + [xz(G + D_(m + d) * .55) for d in np.linspace(w, -w, 4)]; r.plate(pts, -.36, .54, 'ferrite')
        e = D_(m + 12); r.plate([xz(G + D_(m + d) * q) for d, q in ((-14, .78), (14, .78), (14, .62), (-14, .62))], -.367, -.36, 'white' if i % 2 else 'seln')
    rot = r.finish(); return pin, gear, rot


def spring():
    """one turn in each node; squeeze.py slides them together"""
    out = []; n = 12; R, w, L = .31, .045, SPL
    for i in range(SPN):
        s = P('JERKSpring%d' % (i + 1), SPR); s.tube([SPR + V((L * (i + k / n) / SPN, R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n))) for k in range(n + 1)], w, 'steel', 6); out.append(s.finish(80))
    return out


PIVOT = .62                                                             # the needle's axis below the dial's middle


def needle():
    c = V((MC.x, Y_DIAL - .055, MC.z - PIVOT)); n = P('JERKNeedle', c); n.plate([(c.x - .05, c.z - .20), (c.x + .05, c.z - .20), (c.x + .030, c.z + .95), (c.x, c.z + 1.42), (c.x - .030, c.z + .95)], c.y - .012, c.y + .012, 'black')
    n.lathe([(.11, -.01), (.11, .05), (.07, .075)], 'brass', c, (0, -1, 0), 10); return n.finish()


def lamp(): l = P('JERKLampRed', LAMP); l.lathe(LENS[1], 'lampon', LAMP, (0, -1, 0), 12, False); return l.finish(60)


def face(S=1024):
    """the dial: empty at 42 degrees left, full at 40 right of the needle's axis (Meter.gek)"""
    U = S / (2 * MR); px, py = S / 2, S / 2 + PIVOT * U; im = Image.new('RGB', (S * 2, S * 2), (224, 206, 158)); d = ImageDraw.Draw(im); INK, RED, GRN = (32, 27, 22), (168, 30, 18), (52, 92, 46); K = 2
    ang = lambda p: math.radians(-42 + .82 * p); pt = lambda p, r: (K * (px + math.sin(ang(p)) * r * U), K * (py - math.cos(ang(p)) * r * U))
    arc = lambda a, b, r0, r1, c: d.polygon([pt(a + (b - a) * i / 50, r1) for i in range(51)] + [pt(b - (b - a) * i / 50, r0) for i in range(51)], fill=c)
    arc(0, 20, 1.24, 1.40, RED); arc(80, 100, 1.24, 1.40, GRN); arc(-1, 101, 1.40, 1.425, INK)
    for p in range(0, 101, 5): d.line([pt(p, 1.16 if p % 25 == 0 else 1.28), pt(p, 1.42)], fill=INK, width=22 if p % 25 == 0 else 10)
    f = lambda q: font(q * K); t = lambda x, y, s, q, c=INK: d.text((K * S * x, K * S * y), s, font=f(q), fill=c, anchor='mm')
    t(.205, .47, 'E', 100, RED); t(.795, .47, 'F', 100, GRN); t(.5, .585, 'CHARGE', 92); t(.5, .885, 'J.E.R.K.  6 V', 44)
    a = np.asarray(im.resize((S, S), Image.LANCZOS)).astype(float); rng = np.random.default_rng(4); noise = lambda n: np.asarray(Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC)).astype(float) / 255
    y, x = np.mgrid[0:S, 0:S]; r = np.hypot(x - S / 2, y - S / 2) / (S / 2); m = 1 - .16 * (noise(6) - .5) - .12 * (noise(28) - .5) - .07 * (noise(300) - .5); m *= 1 - .40 * np.clip((r - .72) / .28, 0, 1) ** 1.6
    s = np.clip((noise(9) * .6 + noise(40) * .4 - .62) * 5, 0, 1)[..., None]; a = a * m[..., None]; a = a * (1 - .3 * s) + np.array([112, 74, 34]) * .3 * s
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---- to the game ----------------------------------------------------------------------------------------------------------
def arrays(ob):
    """vertices (from the node's own origin), normals, uv, triangles; one vertex for each different corner"""
    me = ob.data; me.calc_loop_triangles(); n = len(me.loops); li = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', li); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[li]
    no = np.array([c.vector for c in me.corner_normals]); uv = np.empty(n * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * [1, -1] + [0, 1]; t = np.array([q.loops for q in me.loop_triangles])
    _, first, inv = np.unique(np.round(np.hstack([co, no, uv]), 4), axis=0, return_index=True, return_inverse=True); t = inv.reshape(-1)[t]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])]
    p = co[first][t]; t = t[np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-7]; used, inv = np.unique(t, return_inverse=True); return co[first][used], no[first][used], uv[first][used], inv.reshape(-1, 3)


def dds(path, im, fmt):
    """DXT1 / DXT5 with all smaller sizes"""
    import io, struct
    w, h = im.size; mips = []; a = im
    while True:
        c = a if fmt == 'DXT5' else a.convert('RGB'); c = c.resize((max(4, a.size[0]), max(4, a.size[1]))) if min(a.size) < 4 else c; b = io.BytesIO(); c.save(b, 'DDS', pixel_format=fmt); n = ((c.size[0] + 3) // 4) * ((c.size[1] + 3) // 4) * (16 if fmt == 'DXT5' else 8); mips.append(b.getvalue()[-n:])
        if a.size == (1, 1): break
        a = a.resize((max(1, a.size[0] // 2), max(1, a.size[1] // 2)), Image.BOX)
    hd = struct.pack('<4s7I44x', b'DDS ', 124, 0xA1007, h, w, len(mips[0]), 0, len(mips)) + struct.pack('<2I4s5I', 32, 4, fmt.encode(), 0, 0, 0, 0, 0) + struct.pack('<5I', 0x401008, 0, 0, 0, 0); assert len(hd) == 128; open(path, 'wb').write(hd + b''.join(mips))


def pack(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin_method='FRACTION', margin=2.5 / RES if RES > 1000 else .0025, rotate=True, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')


def main():
    model.clear(); decals(); body = frame(); lev = lever(); pin, gear, rot = turning(); spr = spring(); obs = [body, lev, pin, gear, rot, *spr, needle(), lamp()]
    for x in obs: bm = bmesh.new(); bm.from_mesh(x.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(x.data); bm.free(); print(x.name, len(x.data.polygons))
    pack(obs); img = bpy.data.images.new('atlas', RES, RES, float_buffer=True); img.colorspace_settings.name = 'Non-Color'
    sets = [bake.setup(m, img, None) for m in bpy.data.materials if m.name in B and m.users]; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = SMP; sc.world = bpy.data.worlds.new('w'); mg = max(2, RES // 512)
    if os.environ.get('JERK_THREADS'): sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ['JERK_THREADS'])
    pic = {}
    for key, typ in (('d', 'EMIT'), ('s', 'EMIT'), ('n', 'NORMAL')):
        for tr, e, ou in sets:
            for l in list(ou.inputs[0].links): tr.links.remove(l)
            tr.links.new(e[key], ou.inputs[0])
        for i, x in enumerate(obs):                                     # what moves is lit alone; the body with the wheels in it, without the lever
            for o in obs: o.hide_render = o is not x and not (x is body and o in (pin, gear, rot))
            bpy.ops.object.select_all(action='DESELECT'); x.select_set(True); bpy.context.view_layer.objects.active = x; bpy.ops.object.bake(type=typ, normal_space='TANGENT', use_clear=i == 0, margin=mg)
        a = np.empty(RES * RES * 4, np.float32); img.pixels.foreach_get(a); a = np.clip(a.reshape(RES, RES, 4)[::-1, :, :3], 0, 1)
        if key == 'd': a = np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055)
        pic[key] = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(pic[key]).save(OUT + key + '.png'); print('baked', key, flush=True)
    T, ME = os.path.join(DATA, 'textures', 'JERK'), os.path.join(DATA, 'meshes', 'JERK'); os.makedirs(T, exist_ok=True); os.makedirs(ME, exist_ok=True)
    n = pic['n'].copy(); n[..., 1] = 255 - n[..., 1]; n[n[..., 2] < 8] = (128, 128, 255)                            # the game wants green down
    dds(os.path.join(T, 'squeeze.dds'), Image.fromarray(pic['d']), 'DXT1'); dds(os.path.join(T, 'squeeze_n.dds'), Image.fromarray(np.dstack([n, pic['s'][..., 0]]), 'RGBA'), 'DXT5')
    dds(os.path.join(T, 'squeeze_dial.dds'), face().resize((512, 512), Image.LANCZOS), 'DXT1'); dds(os.path.join(T, 'squeeze_dial_n.dds'), Image.new('RGBA', (16, 16), (128, 128, 255, 40)), 'DXT5')
    tx = ('textures\\JERK\\squeeze.dds', 'textures\\JERK\\squeeze_n.dds'); mesh = lambda o, nm, **k: nifw.shape(nm, *arrays(o), tx, **k); at = lambda o: tuple(o.location)
    k = 32; an = np.linspace(0, 2 * np.pi, k, endpoint=False); q = np.vstack([[0, 0], np.column_stack([np.cos(an), np.sin(an)])]) * (MR + .005)
    dl = nifw.shape('JERKDial', np.column_stack([q[:, 0] + MC.x, np.full(k + 1, Y_DIAL), q[:, 1] + MC.z]), np.tile([0, -1.0, 0], (k + 1, 1)), q * [1, -1] / (2 * MR) + .5, [(0, i + 1, (i + 1) % k + 1) for i in range(k)], ('textures\\JERK\\squeeze_dial.dds', 'textures\\JERK\\squeeze_dial_n.dds'), spec=(.25, .25, .25), emit=(.42, .30, .15))
    kids = [mesh(body, 'JERKBodyMesh'), dl] + [nifw.node('##' + o.name, at(o), None, [mesh(o, o.name + 'Mesh')]) for o in obs[1:-1]] + [nifw.node('JERKLampRed', at(obs[-1]), None, [mesh(obs[-1], 'JERKLampRedMesh', emit=(.9, .9, .9))])]
    size = nifw.save(os.path.join(ME, 'squeeze.nif'), nifw.node('JERKSqueeze', kids=[nifw.node('JERKBody', kids=kids)]))
    print('squeeze.nif %d bytes, A %s G %s' % (size, A[:], G[:])); bpy.ops.wm.save_as_mainfile(filepath=OUT + 'press.blend')


if __name__ == '__main__': main()
