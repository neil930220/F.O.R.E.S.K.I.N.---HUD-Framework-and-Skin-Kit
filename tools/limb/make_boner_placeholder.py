"""B.O.N.E.R. placeholder pictures - DEV ONLY, never shipped (they live in boner_placeholder/, which package.py does not
know). They stand in until the real figure (the owner's Gemini picture, cut with tools/condom/cut_limbs.py) and the icons
are made, so the addon can be built and tested now.
    python3 make_boner_placeholder.py
-> boner_placeholder/textures/FORESKIN/Addons/BONER/
     figure/<EFT|VaultBoy|Anatomy>/limb_<head|torso|larm|rarm|lleg|rleg>.dds   a block figure, 256 x 512, one part each,
         white, alpha = the part (all on one canvas, so in game they are Icons of the same Size at the same place)
     figure/<..>/limb_line.dds   the outline of every block
     ico_rad / ico_water / ico_food / ico_sleep / ico_weight / ico_ap .dds   lettered rings, 128 x 128
The same blocks go into all three figure folders (only the label differs), so every Figure= option shows something.
Prints each part's FillBox (top, bottom as parts of the height) - the addon.ini uses these numbers.
Pictures: white with alpha (DXT3), so Icon Color= tints them fully."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'prompt_icons'))
sys.path.insert(0, HERE)
from slice import write_dds
from make_placeholders import lettered

OUT = os.path.join(ROOT, 'boner_placeholder', 'textures', 'FORESKIN', 'Addons', 'BONER')
K = 4; W, H = 256, 512
FONT = '/usr/share/fonts/liberation/LiberationSans-Bold.ttf'


def mirror(r):
    x0, y0, x1, y1, rad = r
    return (W - x1, y0, W - x0, y1, rad)


# blocks (x0, y0, x1, y1, corner radius); front view, the wearer's right side is the picture's left
head = [(102, 10, 154, 74, 18)]
torso = [(74, 82, 182, 196, 12), (84, 200, 172, 222, 8)]
rarm = [(30, 84, 70, 190, 10), (36, 194, 64, 264, 8)]
rleg = [(84, 228, 125, 350, 8), (86, 354, 123, 496, 8)]
PARTS = {'head': head, 'torso': torso, 'rarm': rarm, 'larm': [mirror(r) for r in rarm],
         'rleg': rleg, 'lleg': [mirror(r) for r in rleg]}


def mask(blocks, inset=0):
    m = Image.new('L', (W * K, H * K), 0)
    d = ImageDraw.Draw(m)
    for x0, y0, x1, y1, rad in blocks:
        d.rounded_rectangle([(x0 + inset) * K, (y0 + inset) * K, (x1 - inset) * K, (y1 - inset) * K],
                            radius=max(1, rad - inset) * K, fill=255)
    return m


def small(m):
    return m.resize((W, H), Image.LANCZOS)


def figure(folder, label):
    out = os.path.join(OUT, 'figure', folder)
    os.makedirs(out, exist_ok=True)
    line = Image.new('L', (W * K, H * K), 0)
    for name, blocks in PARTS.items():
        write_dds(os.path.join(out, 'limb_%s.dds' % name), small(mask(blocks)))
        ring = mask(blocks)
        ring.paste(0, mask=mask(blocks, 3))
        line.paste(255, mask=ring)
        ys = [b[1] for b in blocks] + [b[3] for b in blocks]
        if folder == 'EFT':
            print('%s: FillBox=%.3f,%.3f' % (name, min(ys) / H, max(ys) / H))
    # the figure's name small under the feet, so a screenshot tells which Figure= is on
    d = ImageDraw.Draw(line)
    d.text((W * K // 2, 506 * K), label, fill=255, font=ImageFont.truetype(FONT, 9 * K), anchor='mb')
    write_dds(os.path.join(out, 'limb_line.dds'), small(line))


def main():
    for folder, label in (('EFT', 'PLACEHOLDER EFT'), ('VaultBoy', 'PLACEHOLDER VAULT BOY'), ('Anatomy', 'PLACEHOLDER ANATOMY')):
        figure(folder, label)
    for name, text in (('rad', 'RAD'), ('water', 'H2O'), ('food', 'FD'), ('sleep', 'ZZ'), ('weight', 'KG'), ('ap', 'AP')):
        write_dds(os.path.join(OUT, 'ico_%s.dds' % name), lettered(text))
    print('->', OUT)


if __name__ == '__main__':
    main()
