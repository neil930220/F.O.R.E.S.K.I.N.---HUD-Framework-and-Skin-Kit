"""The item pictures' files: 168 px a cell, with the half size the grid shows as a second level.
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
img = ib.picture(shp, h, u, sx, sy, 2, 1, None)
assert img.size == (336, 168), img.size
p = os.path.join(tempfile.mkdtemp(), 'a.dds')
ib.save_dds(img, p)
d = open(p, 'rb').read()
hh, w = struct.unpack_from('<II', d, 12)
assert (w, hh) == (336, 168) and d[84:88] == b'DXT5' and struct.unpack_from('<I', d, 28)[0] == 2
assert struct.unpack_from('<I', d, 8)[0] & 0x20000 and struct.unpack_from('<I', d, 108)[0] & 0x400008 == 0x400008
assert len(d) == 128 + 336 * 168 + 168 * 84, len(d)         # DXT5: a byte a pixel
alpha = lambda im: np.asarray(im.convert('RGBA').getchannel('A'), np.float32)
assert abs(alpha(Image.open(p)) - alpha(img)).mean() < 2
small = bytearray(d[:128]); struct.pack_into('<II', small, 12, 84, 168); struct.pack_into('<I', small, 28, 1)
half = Image.open(io.BytesIO(bytes(small) + d[128 + 336 * 168:]))
assert abs(alpha(half) - alpha(img.resize((168, 84), Image.BOX))).mean() < 2
print('all right')
