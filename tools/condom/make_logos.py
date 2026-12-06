"""C.O.N.D.O.M. boot emblems: the user's Gemini pictures (white on black) -> logo_<n>.dds, 512 x 512, white, alpha = the
picture's brightness (JPEG noise cut), DXT5. Frame n of the CdmLogoBig / CdmLogoSmall flip-books (Frame=Var1).
    python3 make_logos.py <dir with the pictures> <out dir>
All eight are the user's pictures (~/FNV/img); make_logo.py's own emblem is no longer used."""
import sys, os
import numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
MAP = {0: 'common.jpg',     # C.O.N.D.O.M. / common (other suits)
       1: 'Bos.jpeg',       # Brotherhood of Steel
       2: 'E.jpeg',         # The Enclave
       3: 'Ncrs.jpeg',      # NCR salvaged unit - no power
       4: 'West-Tek.jpeg',  # West-Tek
       5: 'Us.jpeg',        # U.S. Army
       6: 'Outcast.jpeg',   # Brotherhood Outcasts
       7: 'Ncr.jpeg'}       # NCR heavy division   # NCR heavy division
def save(alpha, name):
    im = Image.new('RGBA', alpha.size, (255, 255, 255, 0)); im.putalpha(alpha)
    im.save(os.path.join(out, name), pixel_format='DXT5')
for n, f in MAP.items():
    g = np.asarray(Image.open(os.path.join(src, f)).convert('L')).astype(np.float32)
    a = np.clip((g - 40) * (255 / 175), 0, 255).astype(np.uint8)
    save(Image.fromarray(a, 'L').resize((512, 512), Image.LANCZOS), f'logo_{n}.dds')
print('ok')
