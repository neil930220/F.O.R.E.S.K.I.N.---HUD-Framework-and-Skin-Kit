"""The skin's four game fonts (.fnt + .tex, the format is described in tools/fonts/make_font.py):

    CRT    letters of a terminal with their glow             (VT323)
    Type   a worn typewriter, a little narrower than drawn   (Special Elite)
    Tape   white letters pressed into label tape             (Overpass Mono)
    Hand   a marker pen                                      (Permanent Marker)

    python fonts.py <out dir> [--test picture.png]

The game keeps a font's .tex in its own memory without smaller copies, so the letters are drawn at about the size they
are used at (SS texture pixels per font unit) and the sheets stay at 512 x 512."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

FONTS = os.environ.get('CRT_FONTS', '/tmp/crt/fonts')
CAP, LINE = 18.0, 23.0
# tallest cell above and below the baseline, in font units: the same as FORESKIN_Bender, whose place in the game's text
# tiles was measured (docs/NOTES.md 2026-12-12), because the game sets a line by its font's tallest letters
UP_ASCII, UP_ALL, DOWN = 20.5, 25.5, 7.0
TALL_ASCII, TALL_ALL = 24.5, 26.5
OV = 8                                      # letters are drawn this much larger, then reduced


def effect_crt(a, s, seed):
    """a = coverage at s px per font unit: the letter and its light"""
    g = ndi.gaussian_filter(a, 1.15 * s) * 0.80 + ndi.gaussian_filter(a, 0.5 * s) * 0.35
    al = np.maximum(a, np.clip(g, 0, 0.72))
    return al, np.ones_like(a) * 255


def effect_type(a, s, seed):
    """ribbon ink: soft rims, a few pale spots"""
    r = np.random.default_rng(seed)
    n = ndi.zoom(r.normal(0, 1, (a.shape[0] // 9 + 2, a.shape[1] // 9 + 2)), 9, order=1)[:a.shape[0], :a.shape[1]]
    al = np.clip(ndi.gaussian_filter(a, 0.10 * s) * (1.06 - 0.16 * np.clip(n, 0, 2)), 0, 1)
    return al, np.ones_like(a) * 255


def effect_tape(a, s, seed):
    """pressed letters: rounded, white where the plastic is stretched, a dark side at the lower right"""
    b = ndi.gaussian_filter(a, 0.42 * s)
    b = np.clip((b - 0.40) / 0.24, 0, 1)
    d = np.clip(ndi.distance_transform_edt(b > 0.5) / (1.35 * s), 0, 1)
    dy, dx = np.gradient(ndi.gaussian_filter(b, 0.45 * s))
    lit = np.clip((-dx - dy) * -1.0 * s, -1, 1)
    side = np.clip(ndi.shift(b, (0.75 * s, 0.75 * s), order=1) - b, 0, 1)
    al = np.maximum(b, side * 0.55)
    rgb = np.where(b > side, 255 * np.clip(0.80 + 0.20 * d + 0.10 * lit, 0, 1), 0)
    return al, rgb


def effect_hand(a, s, seed):
    r = np.random.default_rng(seed)
    n = ndi.zoom(r.normal(0, 1, (a.shape[0] // 14 + 2, a.shape[1] // 14 + 2)), 14, order=1)[:a.shape[0], :a.shape[1]]
    return np.clip(ndi.gaussian_filter(a, 0.08 * s) * (1.0 - 0.10 * np.clip(n, 0, 2)), 0, 1), np.ones_like(a) * 255


#        name                  font file                 texture px per unit, empty border (units), width, extra advance, effect
SET = {
    'CRT': ('FORESKIN_CRT', 'vt323-400.ttf', 1.5, 3.0, 1.0, 0.6, effect_crt),
    'Type': ('FORESKIN_CRT_Type', 'special-elite-400.ttf', 1.5, 1.0, 0.93, 0.0, effect_type),
    'Tape': ('FORESKIN_CRT_Tape', 'overpass-mono-700.ttf', 1.5, 1.6, 0.88, 1.5, effect_tape),
    'Hand': ('FORESKIN_CRT_Hand', 'permanent-marker-400.ttf', 1.5, 1.0, 0.94, 0.0, effect_hand),
}


def build(key, out):
    name, ttf, ss, pad, squeeze, extra, fx = SET[key]
    path = os.path.join(FONTS, ttf)
    tt = TTFont(path)
    upm = tt['head'].unitsPerEm
    gs = tt.getGlyphSet()
    cmap = tt.getBestCmap()
    from fontTools.pens.boundsPen import BoundsPen
    b = BoundsPen(gs)
    gs[cmap[ord('H')]].draw(b)
    cap = b.bounds[3]
    k = ss * OV
    font = ImageFont.truetype(path, size=CAP * upm / cap * k)
    P = int(round(pad * ss))
    cells, met = {}, {}
    for c in range(256):
        try:
            ch = bytes([c]).decode('cp1252')
        except UnicodeDecodeError:
            ch = None
        if c == 0x81:
            # a byte that is no letter: an empty cell as tall as the tallest one of Bender
            h = int(round(TALL_ALL * ss))
            cells[c] = (np.zeros((h, 2)), np.full((h, 2), 255.0))
            met[c] = (2 / ss, h / ss, 0, 0, UP_ALL)
            continue
        if ch is None or c < 32 or ord(ch) not in cmap:
            met[c] = (0, 0, 0, 0 if c < 32 else font.getlength(' ') / k * squeeze + extra, 0)
            continue
        adv = font.getlength(ch) / k * squeeze + extra
        l, t, r, bt = font.getbbox(ch, anchor='ls')
        if r <= l or bt <= t:
            met[c] = (0, 0, 0, adv, 0)
            continue
        # the tallest letters are pressed together until they fit the limits above
        up = int(round((UP_ASCII if c < 127 else UP_ALL) * ss))
        dn = int(round(DOWN * ss))
        sq = min(1.0, (up - 1) * OV / max(-t, 1), (dn - 1) * OV / max(bt, 1))
        tall = int((TALL_ASCII if c < 127 else TALL_ALL) * ss) - 2 * P - 2
        sq = min(sq, tall * OV / max(bt - t, 1))
        # one cell on the texture's pixel grid: left edge of the ink floor()ed, room for the effect all round
        L = int(np.floor(l * squeeze / OV)) - P
        T = max(-up, int(np.floor(t * sq / OV)) - P)
        if ch == '|':
            T = -up                       # one plain letter reaches the limit exactly, whatever the border is
        R = int(np.ceil(r * squeeze / OV)) + P
        B = min(dn, T + int(TALL_ALL * ss), int(np.ceil(bt * sq / OV)) + P)
        W, H = R - L, B - T
        im = Image.new('L', (int(round(W * OV / squeeze)), int(round(H * OV / sq))), 0)
        ImageDraw.Draw(im).text((-L * OV / squeeze, -T * OV / sq), ch, font=font, fill=255, anchor='ls')
        a = np.asarray(im.resize((W * OV, H * OV), Image.BILINEAR)).astype(float) / 255
        al, rgb = fx(a, k, c)
        al = al.reshape(H, OV, W, OV)
        rgb = rgb.reshape(H, OV, W, OV)
        A = al.mean((1, 3))
        C = np.where(A > 0.004, (rgb * al).mean((1, 3)) / np.maximum(A, 0.004), 255)
        # nothing may be left at the border of the cell, or neighbours show a line
        fade = np.minimum(1, np.minimum.outer(np.minimum(np.arange(H), np.arange(H)[::-1]) + 0.0, np.minimum(np.arange(W), np.arange(W)[::-1]) + 0.0) / max(1.0, P * 0.55))
        A = A * fade
        cells[c] = (A, C)
        # the pen starts at the cell's left edge at the earliest (the game's fonts never use a negative left kern)
        shift = max(0.0, L / ss + extra / 2)
        met[c] = (W / ss, H / ss, shift, adv - shift - W / ss, -T / ss)
    top = max(m[4] for m in met.values()), max(met[c][4] for c in range(33, 127)), max(m[1] - m[4] for m in met.values())
    assert abs(top[0] - UP_ALL) < 0.6 and abs(top[1] - UP_ASCII) < 0.6 and abs(top[2] - DOWN) < 0.6, (name, top)
    # shelves, tallest first
    order = sorted(cells, key=lambda c: -cells[c][0].shape[0])
    AW = 512
    pos, x, y, shelf = {}, 2, 0, 1
    for c in order:
        h, w = cells[c][0].shape
        if x + w + 1 > AW:
            x, y, shelf = 0, y + shelf + 1, 0
        pos[c] = (x, y)
        x += w + 1
        shelf = max(shelf, h)
    AH = 256
    while AH < y + shelf + 1:
        AH *= 2
    at = np.zeros((AH, AW, 4), np.uint8)
    at[..., :3] = 255
    for c, (A, C) in cells.items():
        x, y = pos[c]
        h, w = A.shape
        at[y:y + h, x:x + w, :3] = C.clip(0, 255).round()[..., None]
        at[y:y + h, x:x + w, 3] = (A * 255).clip(0, 255).round()
    d = bytearray(struct.pack('<fII', LINE, 1, 1)) + name.encode() + b'\0' * (0x104 - len(name)) + b'\0' * 24
    for c in range(256):
        w, h, kl, kr, base = met[c]
        if not w:
            u, v = 0.5 / AW, 0.5 / AH
            d += struct.pack('<14f', 0, u, v, u, v, u, v, u, v, 0, 0, 0, kr, 0)
            continue
        x0, y0 = pos[c]
        x1, y1 = x0 + cells[c][0].shape[1], y0 + cells[c][0].shape[0]
        d += struct.pack('<14f', 0, x0 / AW, y0 / AH, x1 / AW, y0 / AH, x0 / AW, y1 / AH, x1 / AW, y1 / AH, w, h, kl, kr, base)
    assert len(d) == 14632
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, name + '.fnt'), 'wb').write(d)
    open(os.path.join(out, name + '.tex'), 'wb').write(struct.pack('<II', AW, AH) + at.tobytes())
    print('%s: %d letters, sheet %d x %d, capital %.1f, A advance %.1f' % (name, len(cells), AW, AH, CAP, sum(met[65][i] for i in (0, 2, 3))))


class Fnt:
    """draws text the way the game does: every letter a quad from the .tex, scaled; for the previews"""

    def __init__(self, folder, name):
        d = open(os.path.join(folder, name + '.fnt'), 'rb').read()
        t = open(os.path.join(folder, name + '.tex'), 'rb').read()
        self.w, self.h = struct.unpack_from('<II', t, 0)
        self.tex = np.frombuffer(t, np.uint8, self.w * self.h * 4, 8).reshape(self.h, self.w, 4).astype(np.float32)
        self.g = [struct.unpack_from('<14f', d, 0x128 + 56 * c) for c in range(256)]

    def width(self, s):
        return sum(self.g[c][9] + self.g[c][11] + self.g[c][12] for c in s.encode('cp1252', 'replace'))

    def draw(self, canvas, s, x, y, k, col, alpha=1.0):
        """canvas = float RGB array; x = pen, y = baseline, k = screen px per font unit"""
        pen = x
        for c in s.encode('cp1252', 'replace'):
            g = self.g[c]
            w, h, kl, kr, base = g[9], g[10], g[11], g[12], g[13]
            if w:
                x0, y0 = pen + kl * k, y - base * k
                X0, Y0, X1, Y1 = int(np.floor(x0)), int(np.floor(y0)), int(np.ceil(x0 + w * k)), int(np.ceil(y0 + h * k))
                X0c, Y0c, X1c, Y1c = max(X0, 0), max(Y0, 0), min(X1, canvas.shape[1]), min(Y1, canvas.shape[0])
                if X1c > X0c and Y1c > Y0c:
                    tx0, ty0, tx1, ty1 = g[1] * self.w, g[2] * self.h, g[7] * self.w, g[8] * self.h
                    gx = (np.arange(X0c, X1c) + 0.5 - x0) / (w * k) * (tx1 - tx0) + tx0 - 0.5
                    gy = (np.arange(Y0c, Y1c) + 0.5 - y0) / (h * k) * (ty1 - ty0) + ty0 - 0.5
                    ok = np.outer((gy >= ty0 - 0.5) & (gy <= ty1 - 0.5), (gx >= tx0 - 0.5) & (gx <= tx1 - 0.5))
                    q = np.stack([ndi.map_coordinates(self.tex[..., i], np.meshgrid(gy, gx, indexing='ij'), order=1, mode='nearest') for i in range(4)], -1)
                    a = (q[..., 3] / 255 * alpha * ok)[..., None]
                    canvas[Y0c:Y1c, X0c:X1c] = canvas[Y0c:Y1c, X0c:X1c] * (1 - a) + q[..., :3] / 255 * np.array(col, np.float32) * a
            pen += (w + kl + kr) * k
        return pen


def test(out, png):
    """the letters at the sizes the skin uses, on their grounds"""
    im = np.zeros((330, 900, 3), np.float32) + np.array([96, 84, 66], np.float32)
    im[0:92, :] = (12, 9, 6)
    im[92:206, :] = (222, 210, 178)
    F = {k: Fnt(out, SET[k][0]) for k in SET}
    y = 22
    for size in (14, 18, 26):
        F['CRT'].draw(im, 'HP 200/200  DT 24  ARM 85%  12.4 RAD/s  READY 0123456789', 8, y, 0.0525 * size, (255, 158, 52))
        y += 8 + size
    y = 112
    for size in (13, 16, 22):
        F['Type'].draw(im, 'Find the Courier who shot you in Goodsprings. ITEM ADDED (12)', 8, y, 0.0525 * size, (38, 30, 24))
        F['Hand'].draw(im, 'STOLEN! ask Benny', 690, y, 0.0525 * size, (158, 30, 24))
        y += 14 + size
    y = 222
    for size, col in ((14, (140, 26, 22)), (18, (24, 24, 26)), (24, (24, 60, 110))):
        s = 'GOODSPRINGS CEMETERY  [E] TAKE'
        k = 0.0525 * size
        w = F['Tape'].width(s) * k
        im[int(y - 21 * k):int(y + 4 * k), 8:int(20 + w)] = col
        F['Tape'].draw(im, s, 12, y, k, (240, 236, 224))
        y += 18 + size
    a = Image.fromarray(im.clip(0, 255).astype('uint8'))
    a.resize((1800, 660), Image.LANCZOS).save(png)


if __name__ == '__main__':
    out = sys.argv[1]
    for key in SET:
        build(key, out)
    if '--test' in sys.argv:
        test(out, sys.argv[sys.argv.index('--test') + 1])
