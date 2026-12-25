"""The magazine in the window: rows of upright cartridges, drawn by S.P.E.R.M. (tools/item_icons/cartridge.py).

Two pictures per calibre, both 390 x 70 skin pixels:
  <cal>_a.dds   15 places, 26 px each (pistols, revolvers, shotguns: up to 15 rounds)
  <cal>_b.dds   30 places, 13 px each (rifles, machine guns: 16 to 30 one to one, more = in proportion)
The widget clips the row from the left with Fill=, so a shot takes the round at the right away.

    python rounds.py <out dir> [--test]"""
import importlib.util
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS = os.path.join(HERE, '..', 'item_icons')
sys.path.insert(0, ITEMS)
sys.path.insert(0, os.path.join(HERE, '..', 'weapon_icons'))
import numpy as np
from PIL import Image

import cartridge

sp = importlib.util.spec_from_file_location('item_batch', os.path.join(ITEMS, 'batch.py'))
ib = importlib.util.module_from_spec(sp)
sp.loader.exec_module(ib)

RW, RH = 390, 70
LAYOUT = {'a': (15, 26), 'b': (30, 13)}
# every calibre S.P.E.R.M. knows, with the loads that look different standing in a row
VARS = {
    '9mm': ('', 'hp', 'ap'), '10mm': ('', 'hp', 'ap'), '45auto': ('', 'hp', 'ap'), '127mm': ('', 'hp'), '357': ('',), '38spl': ('',), '44mag': ('', 'sp'),
    '44spl': ('',), '45lc': ('',), '4570': ('', 'ap', 'hp'), '5mm': ('', 'ap', 'hp', 'surplus'), '556': ('', 'ap', 'hp', 'surplus'), '308': ('', 'ap', 'sp'),
    '22lr': ('',), '22250': ('',), '50mg': ('', 'ap', 'incendiary', 'explosive'), '12ga': ('', 'slug', 'magnum', 'dragon', 'flechette', 'pulse', 'bean', 'coin'),
    '20ga': ('', 'slug', 'magnum'), '25mm': ('', 'plasma', 'pulse'), '40mm': ('', 'incendiary', 'plasma'),
}
MODS = [m[0] for m in cartridge.MOD_ART]


# ------------------------------------------------------------------------ ammo that is no cartridge: drawn here, same light
L = cartridge.lathe
OLIVE, STEELY, BLACK_, RED_, YEL = (0.30, 0.34, 0.20), (0.62, 0.63, 0.62), (0.10, 0.10, 0.10), (0.72, 0.12, 0.08), (0.86, 0.68, 0.14)


def plate(pts, ang, t, color, spec=0.6):
    """a flat fin: pts = [(r, z)...] in the half plane at angle `ang` (degrees), t thick"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    n = np.array([-s, c, 0.0])
    P = np.array([[r * c, r * s, z] for r, z in pts], float)
    V, N, T = [], [], []
    for sg in (1, -1):
        b = len(V)
        for p in P:
            V.append(p + n * sg * t / 2)
            N.append(n * sg)
        for i in range(1, len(P) - 1):
            T.append((b, b + i, b + i + 1))
    m = len(P)
    for i in range(m):                                                # the rim
        a, d = P[i], P[(i + 1) % m]
        e = d - a
        o = np.cross(e, n)
        o /= max(np.linalg.norm(o), 1e-9)
        b = len(V)
        for q, sg in ((a, 1), (d, 1), (d, -1), (a, -1)):
            V.append(q + n * sg * t / 2)
            N.append(o)
        T += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    V = np.array(V, float)
    return dict(v=V, n=np.array(N, float), uv=np.zeros((len(V), 2)), tris=np.array(T, np.int64), tex='', alpha=False, path='cartridge',
                color=np.array(color, np.float32), spec=spec, metal=0.0, look={})


def ogive(R, z0, n, tip=0.0, kind='spitzer'):
    return cartridge.nose_profile(R, z0, n, kind, tip)


def fins(k, pts, t, color, a0=45):
    return [plate(pts, a0 + 360 / k * i, t, color) for i in range(k)]


def missile():
    out = [L([[0, 0, False], [17, 0, False], [20, 14, False], [30, 20, False], [30, 62, False]], STEELY, 1.0, metal=0.6),
           L([[30, 62, False], [30, 196, False]], OLIVE, 0.6), L([[30.6, 150, False], [30.6, 160, False]], YEL, 0.6),
           L([[30, 196, False], [30, 206, False]], BLACK_, 0.5)]
    nose = ogive(30, 206, 84, 3)
    out.append(L(nose[:9], OLIVE, 0.6))
    out.append(L(nose[8:] + [[0, nose[-1][1], False]], RED_, 0.7))
    return out + fins(4, [(29, 6), (54, 0), (54, 30), (29, 74)], 3.4, OLIVE)


def mininuke():
    body = []
    for i in range(19):
        t = i / 18
        z = 52 + 158 * t
        r = 58 * math.sqrt(max(1 - ((t - 0.5) / 0.5) ** 2 * 0.93, 0)) * (1 - 0.12 * t)
        body.append([max(r, 6), z, True])
    out = [L(body[:11], OLIVE, 0.8), L(body[10:13], YEL, 0.8), L(body[12:], OLIVE, 0.8), L([[13, 206, False], [13, 214, True], [7, 222, True], [0, 224, False]], STEELY, 1.2, metal=0.8),
           L([[0, 14, False], [17, 14, False], [20, 60, False]], STEELY, 1.0, metal=0.6),
           L([[50, 2, False], [54, 2, False], [54, 34, False], [50, 34, False], [50, 2, False]], OLIVE, 0.8)]
    return out + fins(4, [(14, 6), (52, 6), (52, 30), (40, 62), (18, 74)], 3.4, OLIVE)


def rocket():
    out = [L([[0, 0, False], [12, 0, False], [15, 12, False], [19, 16, False], [19, 60, False]], BLACK_, 0.8), L([[19, 60, False], [19, 170, False]], RED_, 0.8),
           L([[19.5, 150, False], [19.5, 158, False]], (0.85, 0.83, 0.78), 0.6), L(ogive(19, 170, 58, 2) + [[0, 228, False]], STEELY, 1.2, metal=0.8)]
    return out + fins(4, [(18, 4), (36, 0), (36, 22), (18, 50)], 2.6, RED_)


def nail():
    return [L([[0, 0, False], [4.4, 0, False], [4.4, 1.4, False], [1.9, 2.4, False], [1.9, 58, False], [0.1, 68, False]], (0.66, 0.67, 0.70), 1.3, metal=0.9)]


def spike():
    rust = (0.46, 0.27, 0.16)
    return [L([[0, 0, False], [17, 0, False], [17, 8, True], [11, 14, False], [9, 20, False], [8.4, 118, False], [6.5, 134, True], [0.6, 158, False]], rust, 0.7, n=4 * 2,
              metal=0.3, wear=0.7, seed=5)]


def dart():
    glass = (0.36, 0.62, 0.26)
    return [L([[0, 0, False], [9, 0, False], [6, 24, True], [3.4, 34, False]], RED_, 0.4, ribs=12), L([[3.4, 34, False], [6.4, 36, False], [6.4, 42, False]], STEELY, 1.2, metal=0.9),
            L([[6.0, 42, False], [6.0, 74, False]], glass, 1.3), L([[6.4, 74, False], [6.4, 79, False], [3, 83, True], [1.0, 86, False], [0.7, 118, False], [0.1, 122, False]], STEELY, 1.2, metal=0.9)]


def bb():
    out = []
    for i in range(4):
        z = 4.6 * i
        out.append(L([[2.25 * math.sin(math.pi * k / 14), z + 2.25 - 2.25 * math.cos(math.pi * k / 14), 0 < k < 14] for k in range(15)], (0.80, 0.48, 0.26), 1.4, metal=0.9))
    return out


def flare():
    return [L([[0, 0, False], [15, 0, False], [15, 2, False], [13.4, 2, False], [13.4, 14, False]], cartridge.ALU, 1.4, metal=0.8), L([[13, 14, False], [13, 66, False]], (0.90, 0.34, 0.08), 0.5, ribs=16),
            L([[13, 66, False], [13, 74, True], [10, 78, False], [0, 78, False]], (0.88, 0.86, 0.80), 0.4)]


def film():
    return [L([[0, 0, False], [12.6, 0, False], [12.6, 4, False]], STEELY, 1.2, metal=0.8), L([[12, 4, False], [12, 16, False]], BLACK_, 0.8), L([[12, 16, False], [12, 34, False]], YEL, 0.7),
            L([[12.6, 34, False], [12.6, 38, False], [5, 38, False], [5, 47, False], [0, 47, False]], STEELY, 1.2, metal=0.8)]


def bolt():
    wood = (0.46, 0.30, 0.16)
    out = [L([[0, 0, False], [3.2, 0, False], [3.2, 178, False]], wood, 0.5), L([[3.4, 178, False], [7.5, 186, False], [0.2, 214, False]], STEELY, 1.4, metal=0.9)]
    return out + fins(3, [(2.6, 8), (15, 4), (15, 34), (2.6, 52)], 1.4, (0.80, 0.78, 0.70), 30)


ODD = dict(missile=missile, mininuke=mininuke, rocket=rocket, nail=nail, spike=spike, dart=dart, bb=bb, flare=flare, film=film, bolt=bolt)


def measure(cal, var):
    if cal not in ODD:
        return cartridge.measure(cal, var, 'upright')
    shp = cartridge.posed(ODD[cal](), 'upright')
    h, u = cartridge.view('upright')
    P = np.vstack([s['v'] for s in shp])
    X, Y = P @ h, P @ u
    return shp, h, u, X.max() - X.min(), Y.max() - Y.min()


def one(cal, var, pw, ph):
    """one round, as wide / high as it fits; its foot on the bottom line"""
    shp, h, u, sx, sy = measure(cal, var)
    fill = 0.62 + 0.38 * shp[0].get('icon_fill', 1.0)                # small calibres stay a little smaller
    sc = min(pw / sx, ph * fill / sy)
    k = 4
    tw, th = max(4, int(round(sx * sc * k))), max(4, int(round(sy * sc * k)))
    sid, nbuf, uvbuf, ss, zbuf = ib.rasterise_fast(shp, h, u, tw, th, canvas=(tw, th))
    img = ib.shade_sperm(shp, sid, nbuf, uvbuf, ss, zbuf, None)
    return img, k


def row(cal, var, lay):
    n, pitch = LAYOUT[lay]
    gap = 2.2 if lay == 'a' else 0.9
    img, k = one(cal, var, pitch - gap, RH - 5)
    a = np.asarray(img).astype(float) / 255
    # a little darker towards the foot (the rail) and a brighter shoulder, so a row of thirty still reads as single rounds
    h, w = a.shape[:2]
    g = np.linspace(1.06, 0.74, h)[:, None, None]
    a[..., :3] = np.clip(a[..., :3] * g, 0, 1)
    if lay == 'b':
        x = np.abs(np.linspace(-1, 1, w))[None, :, None]
        a[..., :3] *= 1 - 0.30 * np.clip((x - 0.62) / 0.38, 0, 1)
    img = Image.fromarray((a * 255).round().astype('uint8'), 'RGBA')
    big = Image.new('RGBA', (RW * k, RH * k), (0, 0, 0, 0))
    for i in range(n):
        cx = (i + 0.5) * pitch * k
        big.alpha_composite(img, (int(round(cx - w / 2)), RH * k - h - 2 * k))
    arr = np.asarray(big).astype(float)
    al = arr[..., 3:4] / 255
    pm = np.dstack([arr[..., :3] * al, arr[..., 3:4]]).reshape(RH, k, RW, k, 4).mean((1, 3))
    al = pm[..., 3:4] / 255
    rgb = np.where(al > 0.003, pm[..., :3] / np.maximum(al, 0.003), 0)
    return Image.fromarray(np.dstack([rgb, pm[..., 3:4]]).clip(0, 255).round().astype('uint8'), 'RGBA')


def names():
    for c, vs in VARS.items():
        for v in vs:
            yield c, v
    for c in MODS + list(ODD):
        yield c, ''


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    if '--test' in sys.argv:
        from PIL import ImageDraw
        T = [('9mm', ''), ('10mm', 'hp'), ('45auto', ''), ('44mag', ''), ('4570', ''), ('556', ''), ('308', 'ap'), ('5mm', ''), ('50mg', ''), ('12ga', ''), ('20ga', ''), ('40mm', ''), ('338lapua', '')]
        if '--odd' in sys.argv:
            T = [(c, '') for c in ODD]
        im = Image.new('RGB', (2 * 400 + 10, len(T) * 80), (24, 20, 16))
        for j, (c, v) in enumerate(T):
            for i, l in enumerate('ab'):
                r = row(c, v, l)
                im.paste(r, (8 + i * 400, 6 + j * 80), r)
        im.save(os.path.join(out, 'rows_test.png'))
        sys.exit()
    only = [a for a in sys.argv[2:] if a[0] != '-']
    for c, v in names():
        if only and c not in only:
            continue
        for l in LAYOUT:
            row(c, v, l).save(os.path.join(out, '%s%s_%s.png' % (c, v and '-' + v, l)))
