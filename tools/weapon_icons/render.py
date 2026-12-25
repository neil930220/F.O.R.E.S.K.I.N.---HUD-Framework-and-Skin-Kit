"""Silhouette weapon icons from game meshes: white, 80 percent alpha, BC2 .dds (Right = barrel left, Left = mirrored)."""
import struct, sys, os
import numpy as np
from PIL import Image, ImageDraw
from bsa import BSA
from nif import Nif, SHAPES

SS = 4  # supersampling

def default_skip(name, typ):
    n = name.lower()
    return (n in ('projectilenode', 'shellcasingnode', 'scope', '##sightingnode')
            or n.startswith('c_') or (n.startswith('backpack') and typ != 'shape'))

BEAMS = {'laser', 'laserbeam', 'beam', 'laserdot', 'lasersightbeam'}

def keep_shape(path, ntris):
    """drop marker sticks / boxes: tiny shapes hanging directly off the root and named after it; laser beams (mods)"""
    parts = path.strip('/').split('/')
    if parts[-1].split(':')[0].lower() in BEAMS: return False
    if len(parts) == 2 and parts[1].split(':')[0] == parts[0] and ntris <= 14:
        return False
    return True

def silhouette(nif, axes=(0, 1), skip=default_skip, angle=0.0):
    pts, tris = [], []
    base = 0
    for path, typ, v, t in nif.walk(lambda name, typ: skip(name, 'shape' if typ in SHAPES else typ)):
        if not keep_shape(path, len(t)): continue
        pts.append(v if axes == 'thin' else v[:, list(axes)]); tris.append(t + base); base += len(v)
    P = np.vstack(pts); T = np.vstack(tris)
    if axes == 'thin':
        return P, T
    if angle:
        a = np.radians(angle); c, s = np.cos(a), np.sin(a)
        P = P @ np.array([[c, s], [-s, c]])
    return P, T

def draw(P, T, box_w, box_h, canvas=(252, 96), align='center', flip_x=True):
    P = P.copy()
    if flip_x: P[:, 0] = -P[:, 0]
    P[:, 1] = -P[:, 1]  # image y goes down
    lo, hi = P.min(0), P.max(0); size = hi - lo
    sc = min(box_w / size[0], box_h / size[1])
    W, H = canvas
    ox = (W - size[0] * sc) / 2 if align == 'center' else (W - size[0] * sc if align == 'right' else 0)
    oy = (H - size[1] * sc) / 2
    Q = ((P - lo) * sc + [ox, oy]) * SS
    img = Image.new('L', (W * SS, H * SS), 0)
    d = ImageDraw.Draw(img)
    for a, b, c in T:
        d.polygon([tuple(Q[a]), tuple(Q[b]), tuple(Q[c])], fill=255)
    return img.resize((W, H), Image.LANCZOS)

def bc2(mask, alpha=204):
    """mask: L image (coverage). White colour, explicit 4-bit alpha."""
    A = np.asarray(mask, np.float32) / 255.0 * alpha
    A4 = np.clip(np.round(A / 17.0), 0, 15).astype(np.uint8)
    H, W = A4.shape
    out = bytearray()
    for by in range(0, H, 4):
        for bx in range(0, W, 4):
            blk = A4[by:by + 4, bx:bx + 4].flatten()
            for k in range(0, 16, 2):
                out.append(blk[k] | (blk[k + 1] << 4))
            out += struct.pack('<HHI', 0xFFFF, 0xFFFF, 0)
    return bytes(out)

def write_file(path, data):
    """beside it first, then put in its place: never half a file, and a file that is a link (a mod manager's staging
    folder) stays as it was"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'wb') as f: f.write(data)
    os.replace(path + '.tmp', path)

def write_dds(path, mask):
    W, H = mask.size
    data = bc2(mask)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT3', 0, 0, 0, 0, 0)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    write_file(path, hdr + pf + caps + data)

def preview(mask):
    """the icon as it would look on a dark HUD"""
    W, H = mask.size
    bg = Image.new('RGB', (W, H), (20, 24, 20))
    white = Image.new('RGB', (W, H), (255, 255, 255))
    a = mask.point(lambda v: v * 204 // 255)
    bg.paste(white, (0, 0), a)
    return bg


def melee_pose(P3, T, box=(252, 96)):
    """side view of the flat face, grip (mesh origin) lower right, tip upper left, laid along the box"""
    ext = P3.max(0) - P3.min(0)
    keep = [i for i in range(3) if i != int(np.argmin(ext))]
    P = P3[:, keep]
    tip = P[np.argmax((P ** 2).sum(1))]
    base = np.arctan2(tip[1], tip[0])
    best = None
    for deg in [158.0]:
        a = np.radians(deg) - base
        c, s = np.cos(a), np.sin(a)
        Q = P @ np.array([[c, s], [-s, c]])
        size = Q.max(0) - Q.min(0)
        sc = min(box[0] / size[0], box[1] / max(size[1], 1e-6))
        if best is None or sc > best[0] * 1.02: best = (sc, Q)
    return best[1], T


def _bleed(gray, alpha, it=6):
    """carry the grey of the gun into the clear pixels around it, so filtering does not pull in black at the edges"""
    g = gray.astype(np.float32); w = (alpha > 0).astype(np.float32)
    acc, wt = g * w, w.copy()
    for _ in range(it):
        p = np.pad(acc, 1, mode='edge'); q = np.pad(wt, 1, mode='edge')
        acc2 = sum(p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        wt2 = sum(q[1 + dy:q.shape[0] - 1 + dy, 1 + dx:q.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        fill = (wt == 0) & (wt2 > 0)
        acc = np.where(fill, acc2 / np.maximum(wt2, 1e-6), acc); wt = np.where(fill, 1.0, wt)
    return np.where(alpha > 0, g, acc)

def bc3_grey(img):
    """BC3 / DXT5 for a grey picture with alpha (RGBA image whose R = G = B)"""
    a = np.asarray(img.convert('RGBA'))
    H, W = a.shape[:2]
    alpha = a[..., 3].astype(np.float32)
    gray = _bleed(a[..., 0], alpha)
    def blocks(x): return x.reshape(H // 4, 4, W // 4, 4).transpose(0, 2, 1, 3).reshape(-1, 16)
    A, G = blocks(alpha), blocks(gray)
    nb = len(A)
    # alpha: a0 = max, a1 = min, 8-step palette
    a0 = A.max(1).round().astype(np.int64); a1 = A.min(1).round().astype(np.int64)
    pal = np.stack([a0, a1] + [((7 - k) * a0 + k * a1) / 7 for k in range(1, 7)], 1).astype(np.float32)
    # palette order in the file: 0 = a0, 1 = a1, 2..7 = blends from a0 to a1
    ai = np.abs(A[:, :, None] - pal[:, None, :]).argmin(2)
    ai[a0 == a1] = 0
    bits = np.zeros(nb, np.uint64)
    for i in range(16): bits |= ai[:, i].astype(np.uint64) << np.uint64(3 * i)
    # colour: grey max / min as RGB565
    gmax, gmin = G.max(1), G.min(1)
    def enc(g):
        r5 = np.clip(np.round(g * 31 / 255), 0, 31).astype(np.int64); g6 = np.clip(np.round(g * 63 / 255), 0, 63).astype(np.int64)
        return (r5 << 11) | (g6 << 5) | r5, (r5 * 255 / 31 * 0.3 + g6 * 255 / 63 * 0.59 + r5 * 255 / 31 * 0.11)
    c0, p0 = enc(gmax); c1, p1 = enc(gmin)
    cp = np.stack([p0, p1, (2 * p0 + p1) / 3, (p0 + 2 * p1) / 3], 1)
    ci = np.abs(G[:, :, None] - cp[:, None, :]).argmin(2)
    ci[c0 <= c1] = 0
    c0 = np.where(c0 < c1, c1, c0)
    cbits = np.zeros(nb, np.uint64)
    for i in range(16): cbits |= ci[:, i].astype(np.uint64) << np.uint64(2 * i)
    out = bytearray()
    for k in range(nb):
        out += struct.pack('<BB', int(a0[k]), int(a1[k])) + int(bits[k]).to_bytes(6, 'little')
        out += struct.pack('<HHI', int(c0[k]), int(c1[k]), int(cbits[k]))
    return bytes(out)

def write_dds_bc3(path, img):
    W, H = img.size
    data = bc3_grey(img)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT5', 0, 0, 0, 0, 0)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    write_file(path, hdr + pf + caps + data)
