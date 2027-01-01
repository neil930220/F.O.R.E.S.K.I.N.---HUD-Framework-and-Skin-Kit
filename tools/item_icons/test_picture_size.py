"""The item pictures' files: 84, 168 or 336 px a cell (S.P.E.R.M. --quality), with the half sizes down to the grid's 84.
  python3 tools/item_icons/test_picture_size.py"""
import importlib.util, io, os, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
import cartridge
sp = importlib.util.spec_from_file_location('item_batch', os.path.join(HERE, 'batch.py'))
ib = importlib.util.module_from_spec(sp); sp.loader.exec_module(ib)

shp, h, u, sx, sy = cartridge.measure('556', '', cartridge.POSE)
assert ib.PX == 168
alpha = lambda im: np.asarray(im.convert('RGBA').getchannel('A'), np.float32)
p = os.path.join(tempfile.mkdtemp(), 'a.dds')
looks = {}
for px, levels in ((84, 1), (168, 2), (336, 3)):
    ib.set_quality(px)
    img = ib.picture(shp, h, u, sx, sy, 2, 1, None)
    assert img.size == (2 * px, px), img.size
    ib.save_dds(img, p)
    d = open(p, 'rb').read()
    hh, w = struct.unpack_from('<II', d, 12)
    assert (w, hh) == (2 * px, px) and d[84:88] == b'DXT5'
    assert max(struct.unpack_from('<I', d, 28)[0], 1) == levels
    assert bool(struct.unpack_from('<I', d, 8)[0] & 0x20000) == (levels > 1)
    at = 128
    for i in range(levels):                                      # each level read on its own (DXT5: a byte a pixel)
        lw, lh = w >> i, hh >> i
        one = bytearray(d[:128]); struct.pack_into('<II', one, 12, lh, lw); struct.pack_into('<I', one, 28, 1)
        im = Image.open(io.BytesIO(bytes(one) + d[at:at + lw * lh])); at += lw * lh
        assert abs(alpha(im) - alpha(img.resize((lw, lh), Image.BOX))).mean() < 2, (px, i)
    assert len(d) == at and lh == 84
    looks[px] = np.asarray(img.convert('RGBa').resize((168, 84), Image.BOX), np.float32)
for px in (84, 336):                                             # the same picture at every quality, not another look
    assert abs(looks[px] - looks[168]).mean() < 3, (px, abs(looks[px] - looks[168]).mean())
print('all right')
