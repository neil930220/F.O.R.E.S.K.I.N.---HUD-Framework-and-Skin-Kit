"""EFT-style HP bar pointer for the EFT skin: a small 'v' above the last lit pip. White, alpha = shape, BC2 (DXT3) .dds.
  python3 tools/hp_pointer/make_tex.py <out folder>   (default: eft/textures/FORESKIN/Skins/EFT/hp)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sneak_gauge'))
from make_tex import canvas, done, write_dds, SS

def pointer():
    w = h = 32
    im, d = canvas(w, h)
    s = SS
    d.line([(5 * s, 9 * s), (16 * s, 23 * s), (27 * s, 9 * s)], fill=255, width=7 * s, joint='curve')
    return done(im, w, h)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'eft/textures/FORESKIN/Skins/EFT/hp'
    os.makedirs(out, exist_ok=True)
    img = pointer()
    write_dds(os.path.join(out, 'pointer.dds'), img)
    print('wrote', os.path.join(out, 'pointer.dds'))
