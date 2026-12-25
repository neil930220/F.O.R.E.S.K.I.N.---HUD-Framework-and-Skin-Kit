"""Pictures -> the skin's DXT5 .dds, flip-books -> sprite sheets with their ini (the format of tools/sheets/make_sheets.py)."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sheets'))
import numpy as np
from quicktex import RawTexture
from quicktex.s3tc import bc3
from scipy import ndimage as ndi

from make_sheets import write_dds

SKIN = 'FORESKIN/Skins/Outlaw'
ENC = bc3.BC3Encoder(12)
MAN = {}
MOD = None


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
        f.write('; made by tools/outlaw/art.py - do not edit\n[Sheet]\nGrid=%d,%d,%d,%d,%d,%d\n' % (n, cols, w, h, cw, ch))
    # the frames on their own too: FORESKIN takes them when sheets are switched off
    for i, (_, _, d) in enumerate(enc):
        write_dds(os.path.join(MOD, 'textures', SKIN, '%s_%d.dds' % (rel, i)), w, h, b'DXT5', d)
    MAN[rel] = [w, h, n]
