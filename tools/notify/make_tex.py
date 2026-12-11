"""Pictures for FORESKIN's notifications (1.5.0): white line drawings, alpha = shape, BC2 (DXT3) .dds, 128 x 128.
  python3 tools/notify/make_tex.py [--preview out.png]

core/textures/FORESKIN/Notify/<category>.dds  the card pictures Notify.ini [Icons] names by default:
    info (other), save, saved, warn, pickup, removed, location, karma, challenge, quest
core/textures/FORESKIN/lib/notify/spin_#.dds   12 frames of the save spinner (Icon Frames=12 Frame=NtfSpin)
core/textures/FORESKIN/lib/notify/box_0.dds    tracker checkbox, open;  box_1.dds  done (ticked)
All drawn here (no outside art)."""
import os, sys, math, argparse, importlib.util
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location('lc', os.path.join(ROOT, 'tools', 'location_clock', 'make_tex.py'))
lc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lc)

S = 128
SS = 4
W = 9 * SS            # line width (supersampled)


def canvas():
    im = Image.new('L', (S * SS, S * SS), 0)
    return im, ImageDraw.Draw(im)


def P(*xy):
    return [v * SS for v in xy]


def done(im):
    return im.resize((S, S), Image.LANCZOS)


def circle(d, cx, cy, r, w=W, fill=None):
    d.ellipse(P(cx - r, cy - r, cx + r, cy + r), outline=255 if w else None, width=w, fill=fill)


def line(d, pts, w=W):
    d.line([v * SS for p in pts for v in p], fill=255, width=w, joint='curve')
    for x, y in (pts[0], pts[-1]):
        r = w / 2 / SS
        d.ellipse(P(x - r, y - r, x + r, y + r), fill=255)


def icon_info():
    im, d = canvas()
    circle(d, 64, 64, 50)
    circle(d, 64, 40, 7, 0, 255)
    line(d, [(64, 58), (64, 90)], 12 * SS)
    return done(im)


def icon_save():
    im, d = canvas()
    d.rounded_rectangle(P(18, 18, 110, 110), radius=8 * SS, outline=255, width=W)
    d.rectangle(P(36, 18, 88, 46), outline=255, width=W)
    d.rectangle(P(70, 26, 80, 40), fill=255)
    d.rounded_rectangle(P(34, 66, 94, 110), radius=4 * SS, outline=255, width=W)
    return done(im)


def icon_saved():
    im, d = canvas()
    circle(d, 64, 64, 50)
    line(d, [(40, 66), (57, 83), (90, 48)], 11 * SS)
    return done(im)


def icon_warn():
    im, d = canvas()
    d.polygon(P(64, 14, 116, 106, 12, 106), outline=255, width=W)
    line(d, [(64, 46), (64, 76)], 12 * SS)
    circle(d, 64, 92, 7, 0, 255)
    return done(im)


def arrow_box(up):
    im, d = canvas()
    d.rounded_rectangle(P(16, 52, 112, 112), radius=6 * SS, outline=255, width=W)
    if up:
        line(d, [(64, 84), (64, 14)])
        line(d, [(44, 34), (64, 14), (84, 34)])
    else:
        line(d, [(64, 14), (64, 84)])
        line(d, [(44, 64), (64, 84), (84, 64)])
    return done(im)


def icon_location():
    im, d = canvas()
    cx, cy, r = 64, 50, 34
    pts = []
    for k in range(0, 361, 5):
        a = math.radians(k)
        if 30 < k < 150:          # the bottom opens into the point
            continue
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # from 150 deg round the top to 30 deg, then down to the tip
    arc = [(cx + r * math.cos(math.radians(k)), cy + r * math.sin(math.radians(k))) for k in range(150, 391, 5)]
    line(d, arc + [(64, 116)] + [arc[0]])
    circle(d, cx, cy, 12)
    return done(im)


def icon_karma():
    im, d = canvas()
    circle(d, 64, 64, 50)
    d.pieslice(P(14, 14, 114, 114), 90, 270, fill=255)
    circle(d, 64, 39, 25, 0, 255)
    d.ellipse(P(39, 64, 89, 114), fill=0)
    circle(d, 64, 64, 50)
    circle(d, 64, 39, 6, 0, 0)
    circle(d, 64, 89, 6, 0, 255)
    return done(im)


def icon_challenge():
    im, d = canvas()
    d.chord(P(34, -10, 94, 78), 0, 180, outline=255, width=W)
    d.line(P(34, 34, 94, 34), fill=255, width=W)
    d.arc(P(14, 30, 42, 62), 90, 270, fill=255, width=W)
    d.arc(P(86, 30, 114, 62), 270, 450, fill=255, width=W)
    line(d, [(64, 78), (64, 96)])
    d.rounded_rectangle(P(40, 96, 88, 112), radius=3 * SS, fill=255)
    return done(im)


def icon_quest():
    im, d = canvas()
    d.polygon(P(64, 10, 118, 64, 64, 118, 10, 64), outline=255, width=W)
    line(d, [(64, 38), (64, 70)], 12 * SS)
    circle(d, 64, 88, 7, 0, 255)
    return done(im)


def spinner(f, n=12):
    im, d = canvas()
    for k in range(n):
        a = math.radians(-90 + (k + f) * 360 / n)
        lvl = 255 * (0.18 + 0.82 * ((k + 1) / n) ** 1.6)
        x0, y0 = 64 + 30 * math.cos(a), 64 + 30 * math.sin(a)
        x1, y1 = 64 + 52 * math.cos(a), 64 + 52 * math.sin(a)
        d.line(P(x0, y0, x1, y1), fill=int(lvl), width=11 * SS)
    return done(im)


def checkbox(on):
    im, d = canvas()
    d.rectangle(P(20, 20, 108, 108), outline=255, width=W)
    if on:
        line(d, [(38, 64), (56, 84), (92, 40)], 12 * SS)
    return done(im)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--preview')
    a = ap.parse_args()
    icons = {'info': icon_info(), 'save': icon_save(), 'saved': icon_saved(), 'warn': icon_warn(),
             'pickup': arrow_box(False), 'removed': arrow_box(True), 'location': icon_location(),
             'karma': icon_karma(), 'challenge': icon_challenge(), 'quest': icon_quest()}
    lib = {'spin_%d' % f: spinner(f) for f in range(12)}
    lib['box_0'] = checkbox(False)
    lib['box_1'] = checkbox(True)
    out1 = os.path.join(ROOT, 'core', 'textures', 'FORESKIN', 'Notify')
    out2 = os.path.join(ROOT, 'core', 'textures', 'FORESKIN', 'lib', 'notify')
    os.makedirs(out1, exist_ok=True)
    os.makedirs(out2, exist_ok=True)
    for k, im in icons.items():
        lc.write_dds(os.path.join(out1, k + '.dds'), im)
    for k, im in lib.items():
        lc.write_dds(os.path.join(out2, k + '.dds'), im)
    if a.preview:
        allim = list(icons.values()) + list(lib.values())
        sheet = Image.new('L', (S * 8, S * ((len(allim) + 7) // 8)), 40)
        for i, im in enumerate(allim):
            sheet.paste(Image.new('L', (S, S), 255), ((i % 8) * S, (i // 8) * S), im)
        sheet.save(a.preview)
    print('wrote', len(icons), 'icons and', len(lib), 'lib pictures')


if __name__ == '__main__':
    main()
