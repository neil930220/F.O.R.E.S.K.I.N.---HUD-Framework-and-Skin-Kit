"""Placeholder status icons for the Fx ring (1.5.0), white 128 x 128 DXT3 with alpha, so Icon Color= tints them.
    python3 make_placeholders.py core     -> core/textures/FORESKIN/Effects/ the 6 fallbacks DxEffects uses
                                             (buff, debuff, chem, medic, food, alcohol) - simple shapes, shipped
    python3 make_placeholders.py probe    -> lmb_probe/textures/FORESKIN/Effects/ a lettered ring for every other icon
                                             name of Effects.ini (dev only, until the Gemini sheets are cut)
"""
import os, re, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'prompt_icons'))
from slice import write_dds

S, SS = 128, 4                      # size, supersampling
FONT = '/usr/share/fonts/liberation/LiberationSans-Bold.ttf'

def canvas():
    im = Image.new('L', (S * SS, S * SS), 0)
    return im, ImageDraw.Draw(im)

def done(im):
    return im.resize((S, S), Image.LANCZOS)

def p(v): return int(v * SS)

def ring(d, w=10):
    d.ellipse([p(8), p(8), p(120), p(120)], outline=255, width=p(w))

def chevron(up):
    im, d = canvas(); ring(d)
    y0, y1 = (78, 46) if up else (50, 82)
    d.line([(p(38), p(y0)), (p(64), p(y1)), (p(90), p(y0))], fill=255, width=p(14), joint='curve')
    return done(im)

def pill():
    im, d = canvas()
    d.rounded_rectangle([p(18), p(44), p(110), p(84)], radius=p(20), outline=255, width=p(10))
    d.line([(p(64), p(44)), (p(64), p(84))], fill=255, width=p(10))
    return done(im)

def cross():
    im, d = canvas()
    d.rectangle([p(50), p(16), p(78), p(112)], fill=255); d.rectangle([p(16), p(50), p(112), p(78)], fill=255)
    return done(im)

def fork_knife():
    im, d = canvas()
    d.line([(p(30), p(110)), (p(92), p(22))], fill=255, width=p(10))
    d.line([(p(98), p(110)), (p(36), p(22))], fill=255, width=p(10))
    d.ellipse([p(84), p(12), p(108), p(36)], fill=255)
    return done(im)

def bottle():
    im, d = canvas()
    d.rectangle([p(54), p(12), p(74), p(40)], fill=255)
    d.rounded_rectangle([p(40), p(38), p(88), p(116)], radius=p(10), outline=255, width=p(10))
    return done(im)

def lettered(text):
    im, d = canvas(); ring(d, 8)
    size = 52 if len(text) <= 2 else 40
    f = ImageFont.truetype(FONT, p(size))
    d.text((p(64), p(66)), text, fill=255, font=f, anchor='mm')
    return done(im)

def main():
    which = sys.argv[1]
    if which == 'core':
        out = os.path.join(ROOT, 'core', 'textures', 'FORESKIN', 'Effects')
        os.makedirs(out, exist_ok=True)
        for name, img in [('buff', chevron(True)), ('debuff', chevron(False)), ('chem', pill()), ('medic', cross()),
                          ('food', fork_knife()), ('alcohol', bottle())]:
            write_dds(os.path.join(out, name + '.dds'), img); print(name)
        return
    out = os.path.join(ROOT, 'lmb_probe', 'textures', 'FORESKIN', 'Effects')
    os.makedirs(out, exist_ok=True)
    names = set()
    for line in open(os.path.join(ROOT, 'core', 'config', 'FORESKIN', 'Effects.ini'), encoding='utf-8'):
        m = re.match(r'\s*[^;\[][^=]*=([^,\s]+)', line)
        if m and m.group(1) != '-': names.add(m.group(1))
    names -= {'buff', 'debuff', 'chem', 'medic', 'food', 'alcohol'}
    for n in sorted(names):
        write_dds(os.path.join(out, n + '.dds'), lettered(n[:3].upper())); print(n)

if __name__ == '__main__':
    main()
