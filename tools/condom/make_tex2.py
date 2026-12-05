"""C.O.N.D.O.M. effect pictures (step 5): noise, shutdown collapse, visor cracks, edge vignette. White, alpha = shape, DXT5.
    python3 make_tex2.py <out dir>
noise_0..11.dds   256 x 144: 4 noise frames x 3 strengths (frame = Flicker + 4 * strength), with a tear band
collapse_0..7.dds 512 x 256: the CRT switch-off - the picture squeezes to a bright line (0-4), the line to a dot (5-7)
crack_0..2.dds    1024 x 576: visor cracks, 3 stages (each adds to the one before), white
edge.dds          512 x 288: a soft frame around the screen edge (low HP red, radiation flicker)
"""
import sys, os, random, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out = sys.argv[1]
os.makedirs(out, exist_ok=True)


def save(alpha_img, name):
    im = Image.new('RGBA', alpha_img.size, (255, 255, 255, 0))
    im.putalpha(alpha_img)
    im.save(os.path.join(out, name + '.dds'), pixel_format='DXT5')


rng = np.random.default_rng(7)
# ---- noise: speckle + horizontal streaks + one tear band per frame
for s, strength in enumerate((0.25, 0.5, 0.85)):
    for f in range(4):
        w, h = 256, 144
        a = rng.random((h, w)) ** 3 * 255 * strength
        rows = rng.random(h) < 0.08
        a[rows, :] += 90 * strength
        ty = int(rng.integers(10, h - 14))
        a[ty:ty + int(rng.integers(2, 6)), :] += 160 * strength
        a = np.clip(a, 0, 255).astype(np.uint8)
        save(Image.fromarray(a, 'L'), f'noise_{f + 4 * s}')

# ---- collapse: 8 frames
W, H = 512, 256
for f in range(8):
    img = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(img)
    if f <= 4:
        bh = int(H * (1 - f / 4.6))          # band height shrinks
        bh = max(bh, 4)
        y0 = (H - bh) // 2
        d.rectangle([0, y0, W, y0 + bh], fill=int(40 + 30 * f))
        d.rectangle([0, H // 2 - 2, W, H // 2 + 2], fill=255)
    else:
        lw = int(W * (1 - (f - 4) / 3.4))
        lw = max(lw, 10)
        x0 = (W - lw) // 2
        d.rectangle([x0, H // 2 - 2, x0 + lw, H // 2 + 2], fill=255)
        d.ellipse([W // 2 - 8, H // 2 - 8, W // 2 + 8, H // 2 + 8], fill=255)
    img = img.filter(ImageFilter.GaussianBlur(2))
    save(img, f'collapse_{f}')

# ---- cracks: branching lines from impact points near the edges, 3 stages
random.seed(11)
CW, CH, SS = 1024, 576, 2


def impact(d, ix, iy, base, spread, reach):
    """glass: straight radial cracks with small kinks, plus broken rings joining neighbours"""
    n = random.randint(7, 11)
    rays = []
    for k in range(n):
        ang = base + spread * (k / (n - 1) - 0.5) + random.uniform(-0.12, 0.12)
        length = reach * random.uniform(0.45, 1.0)
        pts, x, y = [(ix, iy)], ix, iy
        segs = random.randint(2, 4)
        for sgi in range(segs):
            ang += random.uniform(-0.12, 0.12)
            x += math.cos(ang) * length / segs
            y += math.sin(ang) * length / segs
            pts.append((x, y))
        rays.append(pts)
        d.line([(px * SS, py * SS) for px, py in pts], fill=255, width=int(1.6 * SS))
    for ring in (0.22, 0.45):
        for k in range(n - 1):
            if random.random() < 0.7:
                r1, r2 = rays[k], rays[k + 1]
                i1 = min(len(r1) - 1, max(1, int(round(ring * (len(r1) - 1) * 2))))
                i2 = min(len(r2) - 1, max(1, int(round(ring * (len(r2) - 1) * 2))))
                p1, p2 = r1[i1], r2[i2]
                mx, my = (p1[0] + p2[0]) / 2 + random.uniform(-6, 6), (p1[1] + p2[1]) / 2 + random.uniform(-6, 6)
                d.line([(p1[0] * SS, p1[1] * SS), (mx * SS, my * SS), (p2[0] * SS, p2[1] * SS)], fill=200, width=int(1.1 * SS))
    d.ellipse([(ix - 4) * SS, (iy - 4) * SS, (ix + 4) * SS, (iy + 4) * SS], fill=220)


impacts = [
    [(70, 470, -0.6)],
    [(960, 90, 2.6), (40, 120, 0.4)],
    [(980, 520, -2.5), (520, 20, 1.6), (20, 300, 0.1)],
]
layer = Image.new('L', (CW * SS, CH * SS), 0)
for stage, group in enumerate(impacts):
    d = ImageDraw.Draw(layer)
    for (ix, iy, base) in group:
        impact(d, ix, iy, base, 2.2, random.uniform(170, 260))
    save(layer.resize((CW, CH), Image.LANCZOS), f'crack_{stage}')

# ---- edge frame
EW, EH = 512, 288
yy, xx = np.mgrid[0:EH, 0:EW]
dx = np.minimum(xx, EW - 1 - xx) / (EW * 0.18)
dy = np.minimum(yy, EH - 1 - yy) / (EH * 0.18)
dist = np.clip(np.minimum(dx, dy), 0, 1)
a = ((1 - dist) ** 2 * 255).astype(np.uint8)
save(Image.fromarray(a, 'L'), 'edge')

# preview
prev = Image.new('RGB', (1024, 576), (40, 46, 42))
for i, name in enumerate(('crack_2', 'edge')):
    pass
cr = Image.open(os.path.join(out, 'crack_2.dds')).getchannel('A')
prev.paste((230, 240, 235), mask=cr)
Image.open(os.path.join(out, 'noise_9.dds')).convert('RGBA').resize((340, 190)).save(os.path.join(out, 'prev_noise.png'))
prev.save(os.path.join(out, 'prev_crack.png'))
print('ok')
