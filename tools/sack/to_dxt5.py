"""S.A.C.K. memory trim (chat/sack-lazy): the two uncompressed pictures unsearched.dds (768x480) and halo.dds
(512x354) as DXT5 (1.41 + 0.69 MiB -> 0.35 + 0.18 MiB). Sizes become multiples of 4 (DXT works in 4x4 blocks): 354
-> 356 with one clear row added at the top and one at the bottom (halo is a fog round a box, so the box stays centred
- the widget stretches it to its own size). A compare png: old over a mid grey, new, and the difference x8.
    python3 to_dxt5.py <textures/FORESKIN/Addons/SACK> <compare.png>"""
import sys, os
from PIL import Image, ImageChops
d, cmp_png = sys.argv[1], sys.argv[2]
rows = []
for name in ('unsearched.dds', 'halo.dds'):
    p = os.path.join(d, name)
    old = Image.open(p).convert('RGBA')
    w, h = old.size
    im = old
    if w % 4 or h % 4:
        nw, nh = (w + 3) // 4 * 4, (h + 3) // 4 * 4
        im = Image.new('RGBA', (nw, nh), (0, 0, 0, 0)); im.paste(old, ((nw - w) // 2, (nh - h) // 2))
    im.save(p, pixel_format='DXT5')
    new = Image.open(p).convert('RGBA')
    if new.size != old.size:
        new = new.crop(((new.width - w) // 2, (new.height - h) // 2, (new.width - w) // 2 + w, (new.height - h) // 2 + h))
    print(name, old.size, '->', Image.open(p).size, os.path.getsize(p), 'bytes')
    row = Image.new('RGBA', (w * 3 + 16, h), (0, 0, 0, 255))
    for i, x in enumerate((old, new)):
        bg = Image.new('RGBA', (w, h), (110, 110, 110, 255)); bg.alpha_composite(x); row.paste(bg, (i * (w + 8), 0))
    a = Image.new('RGBA', (w, h), (110, 110, 110, 255)); a.alpha_composite(old)
    b = Image.new('RGBA', (w, h), (110, 110, 110, 255)); b.alpha_composite(new)
    diff = ImageChops.difference(a.convert('RGB'), b.convert('RGB')).point(lambda v: min(255, v * 8))
    row.paste(diff, (2 * (w + 8), 0))
    rows.append(row)
out = Image.new('RGBA', (max(r.width for r in rows), sum(r.height + 8 for r in rows)), (0, 0, 0, 255))
y = 0
for r in rows:
    out.paste(r, (0, y)); y += r.height + 8
out.save(cmp_png)
