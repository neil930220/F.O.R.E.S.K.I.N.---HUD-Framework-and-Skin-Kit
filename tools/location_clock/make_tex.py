"""Pictures for the location / clock panel (EFT skin): white, alpha = shape, BC2 (DXT3) .dds.
  python3 tools/location_clock/make_tex.py [out folder] [--font Bender.otf] [--d2] [--preview out.png] [--gif out.gif]
  (default out: eft/textures/FORESKIN/Skins/EFT, default font: Bender/Jovanny Lemonad - Bender.otf in a folder above)

clock/d10_#.dds  30 frames, a drum with 0..9    (ClkRollH2, ClkRollM2, ClkRoll12H2: 3 frames per digit)
clock/d6_#.dds   30 frames, a drum with 0..5    (ClkRollM1: 5 frames per digit)
clock/d3_#.dds   30 frames, a drum with 0..2    (ClkRollH1, 24 h: 10 frames per digit)
clock/d2_#.dds   30 frames, blank and 1 (--d2)  (ClkRoll12H1, 12 h: 15 frames per digit; the EFT skin does not use it)
  Frame f shows the drum at position f / (30 / N) digits: digit floor(pos) rolling up, the next one coming in from
  below. 44 x 96 px = 22 x 48 skin px, digit caps 48 px (24 skin px). The top and bottom of the window fade out and
  the digits shrink towards them, as on a turning cylinder.
loc/brush.dds    1024 x 256: a dark dry-brush stroke (tinted by Color=), solid at the right, frayed to the left
loc/line.dds     1024 x 4: the white line, fading in from the left"""
import os, sys, math, struct, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def bc2(img):
    A = np.asarray(img, np.float32)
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


def write_dds(path, img):
    W, H = img.size
    data = bc2(img)
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x81007, H, W, len(data), 0, 0)
    pf = struct.pack('<II4sIIIII', 32, 0x4, b'DXT3', 0, 0, 0, 0, 0)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + data)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- the drum
SS = 4                      # supersampling
DW, DH = 44, 96             # frame size (texture px)
CAP = 48                    # digit cap height (texture px)
PITCH = 72                  # digit to digit on the drum, at the window's middle
RAD = 150.0                 # drum radius: the digits shrink and fade towards the window's top and bottom
FADE_IN, FADE_OUT = 28.0, 46.0   # |y| from the middle: fully shown up to FADE_IN, gone at FADE_OUT


def strip(font_path, labels):
    """the drum unrolled: one cell of PITCH px per label, the glyph's cap centred in it (SS x)"""
    upm_cap = cap_ratio(font_path)
    font = ImageFont.truetype(font_path, round(CAP * SS / upm_cap))
    n = len(labels)
    im = Image.new('L', (DW * SS, n * PITCH * SS), 0)
    d = ImageDraw.Draw(im)
    for k, s in enumerate(labels):
        if not s:
            continue
        cy = (k * PITCH + PITCH / 2) * SS
        # baseline so that the cap is centred: cap top = baseline - CAP
        d.text((DW * SS / 2, cy + CAP * SS / 2), s, font=font, fill=255, anchor='ms')
    return np.asarray(im, np.float32)


def cap_ratio(font_path):
    try:
        from fontTools.ttLib import TTFont
        t = TTFont(font_path)
        return t['OS/2'].sCapHeight / t['head'].unitsPerEm
    except Exception:
        return 0.71


def drum_frame(st, n, pos):
    """the window at drum position pos (digits, 0 .. n)"""
    H = DH * SS
    period = n * PITCH * SS
    yc = (np.arange(H) + 0.5) / SS - DH / 2            # texture px from the middle, down = +
    phi = np.arcsin(np.clip(yc / RAD, -1, 1))
    theta = PITCH / RAD
    u = phi / theta                                     # digits from the middle
    sy = ((pos + u) * PITCH + PITCH / 2) * SS - 0.5
    sy = np.mod(sy, period)
    y0 = np.floor(sy).astype(int)
    fr = (sy - y0)[:, None]
    y1 = (y0 + 1) % st.shape[0]
    rows = st[y0] * (1 - fr) + st[y1] * fr
    shade = (np.cos(phi) ** 1.5) * (1 - smoothstep(FADE_IN, FADE_OUT, np.abs(yc)))
    rows = rows * shade[:, None]
    im = Image.fromarray(np.clip(rows, 0, 255).astype(np.uint8), 'L')
    return im.resize((DW, DH), Image.BOX)


def wheels(d2):
    w = [('d10', [str(i) for i in range(10)]), ('d6', [str(i) for i in range(6)]), ('d3', ['0', '1', '2'])]
    if d2:
        w.append(('d2', ['', '1']))
    return w


# ---------------------------------------------------------------- brush and line
def noise1(rng, n, scales):
    out = np.zeros(n)
    for sc, amp in scales:
        k = max(2, n // sc + 2)
        pts = rng.random(k)
        xs = np.linspace(0, k - 1, n)
        out += amp * np.interp(xs, np.arange(k), pts)
    return out


def blur1(a, r):
    k = np.ones(2 * r + 1) / (2 * r + 1)
    return np.convolve(np.pad(a, r, mode='edge'), k, mode='valid')


def brush(W=1024, H=256, seed=11):
    rng = np.random.default_rng(seed)
    x = np.arange(W)[None, :].astype(np.float32)
    y = np.arange(H)[:, None].astype(np.float32)
    # ragged top / bottom edges along x
    top = 50 + 24 * noise1(rng, W, [(200, 1.0), (50, 0.3), (12, 0.1)])[None, :]
    bot = 202 - 24 * noise1(rng, W, [(200, 1.0), (50, 0.3), (12, 0.1)])[None, :]
    env = smoothstep(top - 18, top + 18, y) * (1 - smoothstep(bot - 18, bot + 18, y))
    # bristles: every row starts at its own x (the frayed left end), neighbours alike (blurred noise)
    r = blur1(rng.random(H), 2)
    r = (r - r.min()) / (r.max() - r.min())
    start = (60 + 330 * (1 - r))[:, None]
    length = (240 + 160 * blur1(rng.random(H), 3))[:, None]
    horiz = smoothstep(start, start + length, x) ** 1.3
    # the paint is a bit uneven along the stroke: slow 2-D blotches, a little per-row texture
    blot = np.zeros((H, W), np.float32)
    for sc, amp in [(96, 0.6), (32, 0.4)]:
        g = rng.random((H // sc + 3, W // sc + 3)).astype(np.float32)
        gi = np.array(Image.fromarray((g * 255).astype(np.uint8)).resize((W + 2 * sc, H + 2 * sc), Image.BICUBIC),
                      np.float32)[sc:sc + H, sc:sc + W] / 255
        blot += amp * gi
    blot = 0.82 + 0.18 * (blot - blot.min()) / (blot.max() - blot.min())
    rowt = (0.9 + 0.1 * blur1(rng.random(H), 1))[:, None]
    grain = 0.94 + 0.06 * rng.random((H, W))
    right = 1 - smoothstep(W - 48, W - 2, x)
    a = env * horiz * blot * rowt * grain * right
    a = np.clip(a / max(a.max(), 1e-6), 0, 1) * 255
    return Image.fromarray(a.astype(np.uint8), 'L')


def line(W=1024, H=4):
    x = np.arange(W, dtype=np.float32)
    a = smoothstep(0, 0.42 * W, x) ** 1.2 * 255
    return Image.fromarray(np.repeat(a[None, :], H, 0).astype(np.uint8), 'L')


# ---------------------------------------------------------------- preview
def preview(out_png, frames, bru, lin, font_path, bold_path, gif=None):
    """the panel roughly as the EFT skin lays it out (skin px x 2), on a bright sky - the font sizes of the game's
    Bender font are an estimate"""
    k = 2
    PW, PH = 620, 190
    rx = PW - 40                                         # the panel's right edge (skin px)
    ry = 40

    def scene(digits):
        bg = Image.new('RGB', (PW * k, PH * k))
        g = np.linspace(0, 1, PH * k)[:, None, None]
        sky = (np.array([150, 170, 190]) * (1 - g) + np.array([205, 190, 160]) * g)
        bg = Image.fromarray(np.broadcast_to(sky, (PH * k, PW * k, 3)).astype(np.uint8))
        def put(img, x, y, w, h, col, alpha=1.0):
            m = img.resize((int(w * k), int(h * k)), Image.LANCZOS)
            m = m.point(lambda v: int(v * alpha))
            bg.paste(Image.new('RGB', m.size, col), (int(x * k), int(y * k)), m)
        put(bru, rx + 56 - 720, ry - 44, 720, 200, (6, 8, 10), 0.86)
        bone = (208, 214, 220)
        cr = cap_ratio(font_path)
        def text(s, size, x, y, fp, col=bone, align='r'):
            f = ImageFont.truetype(fp, round(size * 0.945 * k / cr))
            d = ImageDraw.Draw(bg)
            w = f.getlength(s)
            xx = x * k - (w if align == 'r' else (w / 2 if align == 'c' else 0))
            # y = top of the text line; cap top about 0.12 of the line below it
            d.text((xx, (y + size * 1.28 * 0.12) * k + size * 0.945 * k), s, font=f, fill=col, anchor='ls')
        text('| 19 OCT 2281', 20, rx, ry + 0, font_path)
        for (img, x) in zip(digits, [rx - 242, rx - 222, rx - 190, rx - 170]):
            put(img, x - 22, ry - 13, 22, 48, bone)
        text(':', 24, rx - 216, ry - 4, bold_path, align='c')
        put(lin, rx - 470, ry + 34, 470, 2, bone)
        text('MOJAVE WASTELAND', 15, rx, ry + 42, bold_path, col=(208, 214, 220))
        text('GOODSPRINGS', 40, rx, ry + 62, bold_path)
        return bg

    # a still at 21:34
    still = scene([frames['d3'][20], frames['d10'][3], frames['d6'][15], frames['d10'][12]])
    still.save(out_png)
    if gif:
        # the arrival spin as DxClock plays it: from 00:00, left to right 0.09 s apart, speed = max(5, 4.5 * left)
        targets = [('d3', 3, 2), ('d10', 10, 1), ('d6', 6, 3), ('d10', 10, 4)]
        state = [[0.0, t + n, 0.09 * i] for i, (_, n, t) in enumerate(targets)]
        ims = []
        dt = 1 / 30
        for step in range(60):
            for i, (nm, n, t) in enumerate(targets):
                p, r, dl = state[i]
                if r > 0:
                    if dl > 0:
                        dl -= dt
                    else:
                        sp = max(5.0, r * 4.5)
                        st = min(r, sp * dt)
                        r -= st
                        p += st
                        if r < 0.001:
                            r = 0
                            p = math.floor(p + 0.5)
                        while p >= n:
                            p -= n
                    state[i] = [p, r, dl]
            fr = []
            for i, (nm, n, t) in enumerate(targets):
                f = int(math.floor(state[i][0] * 30 / n + 0.001)) % 30
                fr.append(frames[nm][f])
            ims.append(scene(fr).convert('P', palette=Image.ADAPTIVE))
        ims += [ims[-1]] * 30
        ims[0].save(gif, save_all=True, append_images=ims[1:], duration=33, loop=0)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?', default='eft/textures/FORESKIN/Skins/EFT')
    # the Bender folder next to the repo (fallout_nuclear_sunset/Bender), looked for upwards from here
    font = 'Jovanny Lemonad - Bender.otf'
    up = here
    for _ in range(6):
        up = os.path.dirname(up)
        if os.path.exists(os.path.join(up, 'Bender', font)):
            font = os.path.join(up, 'Bender', font)
            break
    ap.add_argument('--font', default=font)
    ap.add_argument('--bold', default=None)
    ap.add_argument('--drum', default=None, help='font of the drum digits (default: the bold one)')
    ap.add_argument('--d2', action='store_true')
    ap.add_argument('--preview')
    ap.add_argument('--gif')
    a = ap.parse_args()
    bold = a.bold or a.font.replace('Bender.otf', 'Bender-Bold.otf')
    os.makedirs(os.path.join(a.out, 'clock'), exist_ok=True)
    os.makedirs(os.path.join(a.out, 'loc'), exist_ok=True)
    frames = {}
    for name, labels in wheels(a.d2):
        st = strip(a.drum or bold, labels)
        n = len(labels)
        frames[name] = []
        for f in range(30):
            im = drum_frame(st, n, f / (30 / n))
            frames[name].append(im)
            write_dds(os.path.join(a.out, 'clock', '%s_%d.dds' % (name, f)), im)
        print(name, n, 'digits, 30 frames', im.size)
    b = brush()
    write_dds(os.path.join(a.out, 'loc', 'brush.dds'), b)
    l = line()
    write_dds(os.path.join(a.out, 'loc', 'line.dds'), l)
    print('brush', b.size, 'line', l.size)
    if a.preview:
        preview(a.preview, frames, b, l, a.font, bold, a.gif)
        print('preview', a.preview, a.gif or '')
