"""The B.O.N.E.R. status ring's slot tile: a dark rounded square with a light outline, 64 x 64 DXT5
(boner/textures/FORESKIN/Addons/BONER/tile.dds). The outline is white and the inside near black, so Icon Color= tints
the outline (red for a harmful effect) and the inside stays dark behind the effect's picture.
    python3 make_boner_tile.py"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'boner', 'textures', 'FORESKIN', 'Addons', 'BONER', 'tile.dds'))
S, K = 64, 8
im = Image.new('RGBA', (S * K, S * K), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.rounded_rectangle([2 * K, 2 * K, (S - 2) * K, (S - 2) * K], radius=10 * K, fill=(255, 255, 255, 255))
d.rounded_rectangle([5 * K, 5 * K, (S - 5) * K, (S - 5) * K], radius=7 * K, fill=(22, 22, 24, 205))
im = im.resize((S, S), Image.LANCZOS)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
im.save(OUT, pixel_format='DXT5')
print(OUT)
