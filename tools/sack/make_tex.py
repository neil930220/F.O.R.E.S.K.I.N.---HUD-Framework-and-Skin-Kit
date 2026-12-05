#!/usr/bin/env python3
"""S.A.C.K. pictures: white, alpha = shape, BC2 (DXT3) .dds, like the other FORESKIN pictures.
  python3 tools/sack/make_tex.py [out folder]   (default: sack/textures/FORESKIN/SACK)
hatch.dds    64x64: diagonal lines, for the cells of things not found yet (stretched over a cell)
spinner.dds  32x32: three quarters of a ring, turned by the HUD while a container is searched (header)
ring_trail.dds 64x64: faint track + bright arc with a fading tail, turned in the cell being searched"""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'sneak_gauge'))
from make_tex import write_dds

SS = 8
out = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(os.path.dirname(__file__), '..', '..', 'sack', 'textures', 'FORESKIN', 'Addons', 'SACK')
os.makedirs(out, exist_ok=True)

W = 64
im = Image.new('L', (W * SS, W * SS), 0)
d = ImageDraw.Draw(im)
step = 8 * SS          # a line every 8 px, 4 px wide (EFT: stripes and gaps about the same), top-left to bottom-right (EFT, 0.13); tiles without a seam
for k in range(-W * SS, 2 * W * SS, step):
    d.line([(k, 0), (k + W * SS, W * SS)], fill=255, width=int(4 * SS))
write_dds(os.path.join(out, 'hatch.dds'), im.resize((W, W), Image.LANCZOS))

W = 32
im = Image.new('L', (W * SS, W * SS), 0)
d = ImageDraw.Draw(im)
d.arc([4 * SS, 4 * SS, 28 * SS, 28 * SS], start=0, end=270, fill=255, width=int(3.5 * SS))
write_dds(os.path.join(out, 'spinner.dds'), im.resize((W, W), Image.LANCZOS))
# frames for turning without rotateangle (its pivot did not stay put in game): spin_00..23, 15 deg clockwise each
for k in range(24):
    write_dds(os.path.join(out, 'spin_%02d.dds' % k), im.rotate(-15 * k, resample=Image.BICUBIC).resize((W, W), Image.LANCZOS))
print('written to', out)

# ring_trail.dds 64x64: the ring in the cell being searched (EFT): a faint full track (alpha 0.22) and a bright arc
# whose head is at 0 deg (right) and whose tail fades out (linearly) over 150 deg behind it (towards -150, i.e. counter-clockwise
# on screen), so the arc reads as a trail while the HUD turns the picture clockwise. Flip: python ... --ccw
import math
W = 64
CCW = '--ccw' in sys.argv
big = W * SS
im = Image.new('L', (big, big), 0)
px = im.load()
c = big / 2
r_out, r_in = 30.0 * SS, 24.0 * SS
for y in range(big):
    for x in range(big):
        dx, dy = x + 0.5 - c, y + 0.5 - c
        r = math.hypot(dx, dy)
        if r_in <= r <= r_out:
            a = math.degrees(math.atan2(dy, dx))      # screen: y down, so angles grow clockwise
            if CCW:
                a = -a
            behind = (-a) % 360                         # degrees behind the head
            arc = 1.0 - behind / 150.0 if behind <= 150 else 0.0
            px[x, y] = int(255 * max(0.22, arc))
write_dds(os.path.join(out, 'ring_trail.dds'), im.resize((W, W), Image.LANCZOS))
# frames ring_00..23: the head 15 deg further clockwise each (Tick.gek swaps the file name, nothing rotates)
for k in range(24):
    write_dds(os.path.join(out, 'ring_%02d.dds' % k), im.rotate(-15 * k, resample=Image.BICUBIC).resize((W, W), Image.LANCZOS))
print('ring_trail.dds written', 'ccw' if CCW else 'cw')

# hatch_wide.dds 1024x640: the same stripes for the whole grid ("UNSEARCHED"), one picture without the cell lines.
# 8 x 5 cells of 56 units = 449 x 281 units over 1024 x 640 px (0.44 units a px), so a stripe every 16 px (8 wide)
# is the cells' spacing (hatch.dds: 8 of 64 px over 55 units = 6.9 units).
W, H = 1024, 640
im = Image.new('L', (W * 2, H * 2), 0)
d = ImageDraw.Draw(im)
for k in range(-H * 2, W * 2 + H * 2, 32):
    d.line([(k, 0), (k + H * 2, H * 2)], fill=255, width=16)
write_dds(os.path.join(out, 'hatch_wide.dds'), im.resize((W, H), Image.LANCZOS))
print('hatch_wide.dds written')

# ---- 0.13: pictures in grey (RGBA, DXT5 - Pillow), tinted by their palette colour (white = as drawn)
def save_rgba(name, im):
    im.save(os.path.join(out, name))      # uncompressed A8R8G8B8: DXT5 banded the dark gradients and tinted them green

def grad_box(w, h, top, bottom, radius=0, edge=0.0, hilite=0.0, shade=0.0, shape=None):
    """w x h grey box: top..bottom brightness, a 1 px highlight line on top (hilite), a darker bottom line (shade),
    sides darker by edge (inner shadow), rounded corners (radius px). shape(x, y) -> 0..1 alpha (optional)."""
    big = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    px = big.load()
    for y in range(h * SS):
        fy = y / (h * SS - 1)
        for x in range(w * SS):
            v = top + (bottom - top) * fy
            gx, gy = x // SS, y // SS
            if gy == 0:
                v += hilite
            if gy == h - 1:
                v -= shade
            if gx == 0 or gx == w - 1:
                v -= edge
            a = 1.0
            if radius:
                cx = min(max(x / SS, radius), w - radius)
                cy = min(max(y / SS, radius), h - radius)
                if math.hypot(x / SS - cx, y / SS - cy) > radius:
                    a = 0.0
            if shape:
                a *= shape(x / SS, y / SS)
            g = int(255 * max(0.0, min(1.0, v)))
            px[x, y] = (g, g, g, int(255 * a))
    return big.resize((w, h), Image.LANCZOS)

# title tab: a little metal - light top line, bright to darker down, darker sides and bottom line
save_rgba('tab.dds', grad_box(128, 32, 1.0, 0.62, edge=0.18, hilite=0.25, shade=0.35))
# its right end: cut on a slant (wide at the top, narrow at the bottom) into the search block
save_rgba('slant.dds', grad_box(16, 32, 1.0, 0.62, hilite=0.25, shade=0.35, shape=lambda x, y: 1.0 if x <= 16 * (1 - y / 32.0) else 0.0))
# the search block (spinner, SEARCHING): dark, slightly lighter top, rounded 3 px
save_rgba('btn.dds', grad_box(128, 32, 1.0, 0.72, radius=3, hilite=0.2, shade=0.25))
# the red X button: rounded 4 px, lighter top
save_rgba('xbtn.dds', grad_box(32, 32, 1.0, 0.68, radius=4, hilite=0.25, shade=0.3))

# unsearched.dds 768x480 (uncompressed, 1.4 MB): the whole grid before the search - near black, very dark "\" stripes (the cells' spacing
# at 8 x 5), darker towards the middle (the word stands out), a thin dark edge with a soft shadow inside
W, H = 768, 480
st = Image.new('L', (W * 2, H * 2), 0)
d = ImageDraw.Draw(st)
for k in range(-H * 2, W * 2 + H * 2, 24):
    d.line([(k, 0), (k + H * 2, H * 2)], fill=255, width=12)
st = st.resize((W, H), Image.LANCZOS)
sp = st.load()
im = Image.new('RGBA', (W, H))
px = im.load()
for y in range(H):
    for x in range(W):
        nx, ny = (x + 0.5) / W * 2 - 1, (y + 0.5) / H * 2 - 1
        rr = min(1.0, math.hypot(nx, ny) / 1.2)
        mid = 0.45 + 0.55 * rr                       # 0.45 in the middle .. 1 at the corners
        e = min(x, y, W - 1 - x, H - 1 - y)
        inner = 0.55 + 0.45 * min(1.0, e / 14.0)     # soft shadow along the inside of the edge
        base, line = 15, 34
        v = (base + (line - base) * sp[x, y] / 255.0 * mid) * inner
        if e < 2:
            v = 7
        g = int(v)
        px[x, y] = (g, g, g, 250)
save_rgba('unsearched.dds', im)
print('0.13 pictures written: tab slant btn xbtn unsearched')

# ---- 0.14: softer, thicker stripes (carbon-fibre like, EFT), a flatter header that fits together on a slant
from PIL import ImageFilter
TAB_RIGHT = 0.55     # the tab's brightness at its right end = the slant piece's

def soft_stripes(w, h, period, width, blur, wrap=True):
    """'\\\\' stripes, white on black, blurred; period = px along a row. 0.14.10: drawn 4x larger and scaled down, and
    width None = half the period measured across the stripes (dark and light equally wide - PIL's width is across
    the line, the period along a row is sqrt(2) wider). wrap: drawn 3 x 3 and cut out, so the tile has no seam."""
    S4 = 4
    k = 3 if wrap else 1
    if width is None:
        width = period / math.sqrt(2) / 2
    im = Image.new('L', (w * k * S4, h * k * S4), 0)
    d = ImageDraw.Draw(im)
    for x0 in range(-h * k * S4, w * k * S4 + h * k * S4, period * S4):
        d.line([(x0, 0), (x0 + h * k * S4, h * k * S4)], fill=255, width=max(1, int(round(width * S4))))
    im = im.resize((w * k, h * k), Image.LANCZOS)
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return im.crop((w, h, 2 * w, 2 * h)) if wrap else im

# hatch.dds 64x64 (alpha, tinted SackHatch over the SackUnsearched cell): 0.14.2 - 8 dark + 8 light stripes a cell
# (user), just softened
write_dds(os.path.join(out, 'hatch.dds'), soft_stripes(64, 64, 16, None, 1.0))     # 0.14.12: 4 dark + 4 light a cell (user picked A)
# 0.14.14: hatch.dds = the cell being turned up (SackScan / SackScanHatch); hatch_soft.dds = the cells of an item not
# examined yet - more blur, the frosted look (SackUnsearched / SackHatch)
write_dds(os.path.join(out, 'hatch_soft.dds'), soft_stripes(64, 64, 16, None, 1.6))

# unsearched.dds 768x480: near black, wide soft stripes of low contrast, darker in the middle, no frame at its edge
W, H = 768, 480
sp = soft_stripes(W, H, 24, None, 1.8).load()     # a cell (56 units = 96 px) holds 4 + 4 stripes, as hatch.dds
im = Image.new('RGBA', (W, H))
px = im.load()
# 0.14.13: the user's greys for the plate - light band #1E1E1E (26..34), dark groove #0E0E0E (12..16), the blur
# makes the midtone (#141414) between them; a 2 px edge #060606 (5..8)
LIGHT, DARK, EDGE = 30, 14, 6
for y in range(H):
    for x in range(W):
        t = sp[x, y] / 255.0
        g = int(round(LIGHT + (DARK - LIGHT) * t))
        al = int(round(165 + 50 * t))   # 0.14.15 frosted: light bands let the world through more than the grooves
        if min(x, y, W - 1 - x, H - 1 - y) < 2:
            g, al = EDGE, 255
        px[x, y] = (g, g, g, al)
save_rgba('unsearched.dds', im)

# tab.dds: no frame lines - a little brighter on the left, fading to the right (TAB_RIGHT at its end)
big = Image.new('RGBA', (128, 32))
px = big.load()
for y in range(32):
    for x in range(128):
        g = int(255 * (1.0 - (1.0 - TAB_RIGHT) * x / 127.0))
        px[x, y] = (g, g, g, 255)
save_rgba('tab.dds', big)
# slant.dds: the tab's right end, cut "\\" (0.14.1: the bottom reaches further right - a trapezoid), in the tab's end colour
save_rgba('slant.dds', grad_box(16, 32, TAB_RIGHT, TAB_RIGHT, shape=lambda x, y: 1.0 if x <= 16 * (y / 32.0) else 0.0))
# btn.dds: the search block - its left edge cut "\\" at the same slope (8 of 100 units across, over its height),
# so it sits beside the slant with an even gap; right corners rounded 3 px
SL = 128 * 8 / 100.0
def btn_shape(x, y):
    if x < SL * (y / 32.0):
        return 0.0
    r = 3.0
    if x > 128 - r:
        cy = min(max(y, r), 32 - r)
        if math.hypot(x - (128 - r), y - cy) > r:
            return 0.0
    return 1.0
save_rgba('btn.dds', grad_box(128, 32, 1.0, 0.75, hilite=0.15, shape=btn_shape))
print('0.14 pictures written: hatch unsearched tab slant btn')

# ---- 0.14.7: soft dark "fog" behind an item's short name (top right) and count (bottom right) - black, alpha only
fog = Image.new('RGBA', (64, 32))
px = fog.load()
for y in range(32):
    for x in range(64):
        a = (1 - y / 31.0) ** 1.6 * (0.3 + 0.7 * (x / 63.0) ** 0.8) * 0.8
        px[x, y] = (0, 0, 0, int(255 * a))
save_rgba('fog_t.dds', fog)
save_rgba('fog_b.dds', fog.transpose(Image.FLIP_TOP_BOTTOM))
print('0.14.7 fog_t / fog_b written')

# ---- 0.14.8: halo.dds - a soft dark "fog" shadow around the whole panel (header + grid). Stretched over the panel
# plus 14 units each side (8 x 5 cells: 477 x 330 units); the panel itself covers its middle.
W, H, M = 512, 354, 15
im = Image.new('L', (W, H), 0)
ImageDraw.Draw(im).rounded_rectangle([M, M, W - 1 - M, H - 1 - M], radius=4, fill=int(255 * 0.65))
im = im.filter(ImageFilter.GaussianBlur(7))
halo = Image.new('RGBA', (W, H), (0, 0, 0, 0))
halo.putalpha(im)
save_rgba('halo.dds', halo)
print('0.14.8 halo written')
