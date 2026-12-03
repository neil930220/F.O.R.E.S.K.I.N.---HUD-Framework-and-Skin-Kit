#!/usr/bin/env python3
"""Build a Fallout NV / Gamebryo bitmap font (.fnt + .tex) from an OTF/TTF.

usage: make_font.py <font.otf> <out dir> <name> [--cap 18] [--line 23] [--width 512] [--ss 2]

Writes <out dir>/<name>.fnt and <name>.tex (the .fnt names its texture <name>; the game looks for it next
to the .fnt). Glyphs are the 256 Windows-1252 bytes; bytes with no glyph get an empty box with the space's advance.

.fnt layout (from stock / VUI+ / MAPMO fonts, all 14632 bytes):
  float lineHeight, uint32 textureCount (1), uint32 1, char name[0x104], 24 zero bytes   -> 0x128
  256 x 14 floats: texIndex, u0 v0 (top left), u1 v1 (top right), u2 v2 (bottom left), u3 v3 (bottom right),
                   width, height (box px), kernLeft, kernRight, baseline (box top to baseline)
  advance = kernLeft + width + kernRight.
.tex: uint32 width, uint32 height, then width*height RGBA (white, alpha = coverage).

Metrics match Glow_Monofonto_Medium (font 3, the VUI+ HUD font): line 23, caps about 18 px, so a skin's Size
means the same size as with Font=VUI.
"""
import struct, sys, argparse
from PIL import Image, ImageFont, ImageDraw
from fontTools.ttLib import TTFont

ap = argparse.ArgumentParser()
ap.add_argument("font"); ap.add_argument("out"); ap.add_argument("name")
ap.add_argument("--cap", type=float, default=18.0)
ap.add_argument("--line", type=float, default=23.0)
ap.add_argument("--width", type=int, default=512)
ap.add_argument("--ss", type=int, default=1, help="texture pixels per font unit (2 = twice the resolution, same size in game)")
a = ap.parse_args()

tt = TTFont(a.font)
upm = tt["head"].unitsPerEm
cap = getattr(tt["OS/2"], "sCapHeight", 0) or int(upm * 0.7)
cmap = tt.getBestCmap()
px = a.cap * upm / cap
font = ImageFont.truetype(a.font, size=round(px * a.ss))
print(f"{a.name}: pixel size {round(px)} (cap {cap}/{upm})")

PAD = a.ss  # 1 font unit of empty border
S = float(a.ss)
glyphs = []  # (code, char or None, image or None, l, t, adv)
space_adv = font.getlength(" ")
for c in range(256):
    try:
        ch = bytes([c]).decode("cp1252")
    except UnicodeDecodeError:
        ch = None
    if ch is None or c < 32 or ord(ch) not in cmap:
        glyphs.append((c, None, None, 0, 0, space_adv if c >= 32 else 0))
        continue
    adv = font.getlength(ch)
    l, t, r, b = font.getbbox(ch, anchor="ls")
    if r <= l or b <= t:  # space and other blanks
        glyphs.append((c, ch, None, 0, 0, adv))
        continue
    w, h = r - l + 2 * PAD, b - t + 2 * PAD
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((PAD - l, PAD - t), ch, font=font, fill=255, anchor="ls")
    glyphs.append((c, ch, im, l, t, adv))

# shelf packing, tallest first; one 1x1 empty cell at (0,0) for blank glyphs
W = a.width
order = sorted([g for g in glyphs if g[2] is not None], key=lambda g: -g[2].size[1])
pos = {}
x, y, shelf = 2, 0, 1
for g in order:
    w, h = g[2].size
    if x + w + 1 > W:
        x, y, shelf = 0, y + shelf + 1, 0
    pos[g[0]] = (x, y)
    x += w + 1
    shelf = max(shelf, h)
H = 1
while H < y + shelf + 1:
    H *= 2
atlas = Image.new("L", (W, H), 0)
for g in order:
    atlas.paste(g[2], pos[g[0]])

out = bytearray(struct.pack("<fII", a.line, 1, 1))
nm = a.name.encode("ascii")
out += nm + b"\0" * (0x104 - len(nm)) + b"\0" * 24
assert len(out) == 0x128
for c, ch, im, l, t, adv in glyphs:
    if im is None:
        u, v = 0.5 / W, 0.5 / H
        out += struct.pack("<14f", 0, u, v, u, v, u, v, u, v, 0, 0, 0, adv / S, 0)
        continue
    w, h = im.size
    x0, y0 = pos[c]
    x1, y1 = x0 + w, y0 + h
    kl = max(0, l - PAD)  # stock fonts never use a negative left kern
    kr = adv - kl - w
    base = -t + PAD
    # the .fnt is in font units, the texture in pixels: with --ss 2 the game draws the same size from twice the pixels
    out += struct.pack("<14f", 0, x0 / W, y0 / H, x1 / W, y0 / H, x0 / W, y1 / H, x1 / W, y1 / H,
                       w / S, h / S, kl / S, kr / S, base / S)
assert len(out) == 14632
open(f"{a.out}/{a.name}.fnt", "wb").write(out)

alpha = atlas.tobytes()
tex = bytearray(struct.pack("<II", W, H))
px4 = bytearray(W * H * 4)
px4[0::4] = b"\xff" * (W * H); px4[1::4] = b"\xff" * (W * H); px4[2::4] = b"\xff" * (W * H)
px4[3::4] = alpha
tex += px4
open(f"{a.out}/{a.name}.tex", "wb").write(tex)
atlas.save(f"{a.out}/{a.name}_preview.png")
print(f"  atlas {W}x{H}, {len(order)} glyphs, line {a.line}")
