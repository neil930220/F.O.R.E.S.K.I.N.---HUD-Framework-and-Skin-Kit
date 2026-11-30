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

def keep_shape(path, ntris):
    """drop marker sticks / boxes: tiny shapes hanging directly off the root and named after it"""
    parts = path.strip('/').split('/')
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

def write_dds(path, mask):
    W, H = mask.size
    data = bc2(mask)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT3', 0, 0, 0, 0, 0)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + data)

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
