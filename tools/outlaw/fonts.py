"""The skin's five game fonts (.fnt + .tex, the format is described in tools/fonts/make_font.py):

    Text     what the HUD says                      (Ysabeau SemiBold, old-style figures)
    Italic   the second line of a card              (Ysabeau SemiBold Italic)
    Serif    time, area, ammo; small capitals       (Libre Baskerville)
    Script   the name of a place, written           (Monsieur La Doulaise)
    Wood     the name of a place, printed           (Rokkitt ExtraBold, narrowed, worn)

    python fonts.py <out dir>                       OUTLAW_FONTS = folder with the .ttf files

A soft shadow is part of the letters of the first three, so that they can be read on a bright sky without a box."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

from ink import noise

FONTS = os.environ.get('OUTLAW_FONTS', '/tmp/rdr/fonts/ttf')
LINE = 23.0
# tallest cell above and below the baseline, in font units: the same as FORESKIN_Bender, whose place in the game's text
# tiles was measured (docs/NOTES.md 2026-12-12), because the game sets a line by its font's tallest letters
UP_ASCII, UP_ALL, DOWN = 20.5, 25.5, 7.0
TALL_ASCII, TALL_ALL = 24.5, 26.5
OV = 6                                      # letters are drawn this much larger, then reduced


def shadowed(a, s, r=0.85, k=1.0, dx=0.35):
    """a = coverage at s px per font unit: the letter over a soft shadow, a little down and right"""
    b = ndi.shift(ndi.gaussian_filter(a, r * s), (dx * s, dx * s), order=1) * k * 1.3
    b = np.clip(b, 0, 0.88)
    al = a + b * (1 - a)
    return al, 255 * a / np.maximum(al, 1e-3)


def effect_text(a, s, seed):
    return shadowed(a, s)


def effect_serif(a, s, seed):
    return shadowed(np.clip(ndi.gaussian_filter(a, 0.06 * s) * 1.25, 0, 1), s)


def effect_script(a, s, seed):
    """the pen's hairlines a little stronger, or they are gone at this size"""
    b = np.clip(ndi.gaussian_filter(a, 0.10 * s) * 2.1 - 0.12, 0, 1)
    n = noise(*a.shape, 5 * s, seed, 3)
    return b * np.clip(1.05 - 0.10 * np.clip(n, 0, 2), 0, 1), np.full_like(a, 255)


def effect_wood(a, s, seed):
    """printed with old wooden type: the edges chewed, bare spots where the ink did not take"""
    e = noise(*a.shape, 1.7 * s, seed, 3)
    b = ndi.gaussian_filter(a, 0.22 * s)
    b = np.clip((b - 0.5 + 0.13 * e) * 7 / 1.0 + 0.5, 0, 1)
    spots = noise(*a.shape, 1.1 * s, seed + 300, 2)
    big = noise(*a.shape, 5.0 * s, seed + 600, 2)
    grain = noise(a.shape[0], max(a.shape[1] // 8, 4), 0.7 * s, seed + 900, 1)
    grain = np.repeat(grain, 8, 1)
    grain = np.pad(grain, ((0, 0), (0, max(0, a.shape[1] - grain.shape[1]))), 'edge')[:, :a.shape[1]]
    b = b * (1 - np.clip((spots + 0.55 * big - 1.75) * 3, 0, 1)) * (1 - 0.8 * np.clip((grain + 0.4 * big - 2.0) * 3, 0, 1))
    return shadowed(b, s, 0.5, 0.6, 0.45)


#        name                     font file                       capitals, texture px per unit, border, width, extra advance, sheet, effect
SET = {
    'Text': ('FORESKIN_Outlaw', 'ysabeau-latin-600-normal.ttf', 18, 1.6, 1.7, 0.96, 0.0, 512, effect_text),
    'Italic': ('FORESKIN_Outlaw_Italic', 'ysabeau-latin-600-italic.ttf', 18, 1.6, 1.7, 0.97, 0.0, 512, effect_text),
    'Serif': ('FORESKIN_Outlaw_Serif', 'libre-baskerville-latin-500-normal.ttf', 18, 1.6, 1.7, 0.94, 0.5, 512, effect_serif),
    'Script': ('FORESKIN_Outlaw_Script', 'monsieur-la-doulaise-latin-400-normal.ttf', 13.6, 5.0, 0.4, 1.0, 0.0, 1024, effect_script),
    'Wood': ('FORESKIN_Outlaw_Wood', 'rokkitt-latin-800-normal.ttf', 18, 3.0, 1.3, 0.60, 0.7, 1024, effect_wood),
}
SMALL = {'Serif': ('libre-baskerville-latin-600-normal.ttf', 0.76)}     # small letters are small capitals of this font
ONLY = {'Script': 127, 'Wood': 127}                                     # letters above are left out (the font has none worth it)


def build(key, out):
    name, ttf, CAP, ss, pad, squeeze, extra, AW, fx = SET[key]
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
    small = None
    if key in SMALL:
        t2 = TTFont(os.path.join(FONTS, SMALL[key][0]))
        small = ImageFont.truetype(os.path.join(FONTS, SMALL[key][0]), size=CAP * SMALL[key][1] * t2['head'].unitsPerEm / t2['OS/2'].sCapHeight * k)
    big = font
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
        if ch is None or c < 32 or ord(ch) not in cmap or c >= ONLY.get(key, 256):
            met[c] = (0, 0, 0, 0 if c < 32 else big.getlength(' ') / k * squeeze + extra, 0)
            continue
        font = big
        if small is not None and ch.islower() and len(ch.upper()) == 1:
            font, ch = small, ch.upper()
        adv = font.getlength(ch) / k * squeeze + extra
        l, t, r, bt = font.getbbox(ch, anchor='ls')
        if r <= l or bt <= t:
            met[c] = (0, 0, 0, adv, 0)
            continue
        # the tallest letters are pressed together until they fit the limits above
        up = int(round((UP_ASCII if c < 127 else UP_ALL) * ss))
        dn = int(round(DOWN * ss))
        tall = int((TALL_ASCII if c < 127 else TALL_ALL) * ss) - P - 1
        # the part over the line and the part under it are fitted each on its own, so that a p keeps the size of an o
        sq = min(1.0, (up - 1) * OV / max(-t, 1))
        if ch == 'Q':
            sq *= 0.9                     # its tail needs the room
        sd = min(1.0, (dn - 1) * OV / max(bt, 1), max(tall * OV + t * sq, 1) / max(bt, 1)) if bt > 0 else 1.0
        # one cell on the texture's pixel grid: left edge of the ink floor()ed, room for the effect all round
        L = int(np.floor(l * squeeze / OV)) - P
        T = max(-up, int(np.floor(t * sq / OV)) - P)
        if ch == '|':
            T = -up                       # one plain letter reaches the limit exactly, whatever the border is
        R = int(np.ceil(r * squeeze / OV)) + P
        B = min(dn, T + int((TALL_ASCII if c < 127 and c != 124 else TALL_ALL) * ss), int(np.ceil(bt * (sd if bt > 0 else sq) / OV)) + P)
        W, H = R - L, B - T
        wide = int(round(W * OV / squeeze))
        parts = []
        for y0, y1, k_ in ((T, min(B, 0), sq), (max(T, 0), B, sd)):
            if y1 > y0:
                q = Image.new('L', (wide, int(round((y1 - y0) * OV / k_))), 0)
                ImageDraw.Draw(q).text((-L * OV / squeeze, -y0 * OV / k_), ch, font=font, fill=255, anchor='ls')
                parts.append(q.resize((W * OV, (y1 - y0) * OV), Image.BILINEAR))
        im = Image.new('L', (W * OV, H * OV), 0)
        y0 = 0
        for q in parts:
            im.paste(q, (0, y0))
            y0 += q.size[1]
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
        shift = L / ss + extra / 2 if key == 'Script' else max(0.0, L / ss + extra / 2)
        met[c] = (W / ss, H / ss, shift, adv - shift - W / ss, -T / ss)
    top = max(m[4] for m in met.values()), max(met[c][4] for c in range(33, 127)), max(m[1] - m[4] for m in met.values())
    assert abs(top[0] - UP_ALL) < 0.6 and abs(top[1] - UP_ASCII) < 0.6 and abs(top[2] - DOWN) < 0.6, (name, top)
    # shelves, tallest first
    order = sorted(cells, key=lambda c: -cells[c][0].shape[0])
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

if __name__ == '__main__':
    for key in SET:
        build(key, sys.argv[1])
