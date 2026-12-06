"""C.O.N.D.O.M. boot emblems: the user's Gemini pictures (white on black) -> logo_<n>.dds, 512 x 512, white, alpha = the
picture's brightness (JPEG noise cut), DXT5. Frame n of the CdmLogoBig / CdmLogoSmall flip-books (Frame=Var1).
    python3 make_logos.py <dir with the pictures> <out dir>
logo_0 is C.O.N.D.O.M.'s own (make_logo.py, resized here when given as logo_condom.dds next to the script's out)."""
import sys, os
import numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
MAP = {1: 'Gemini_Generated_Image_na70usna70usna70.jpeg',   # Brotherhood of Steel
       2: 'Gemini_Generated_Image_5eiymn5eiymn5eiy.jpeg',   # The Enclave
       3: 'Gemini_Generated_Image_ya2jkwya2jkwya2j.jpeg',   # NCR salvaged unit - no power
       4: 'Gemini_Generated_Image_wzir6cwzir6cwzir.jpeg',   # West-Tek
       5: 'Gemini_Generated_Image_celt2bcelt2bcelt.jpeg',   # U.S. Army
       6: 'Gemini_Generated_Image_182cf1182cf1182c.jpeg',   # gear and sword
       7: 'Gemini_Generated_Image_rvywytrvywytrvyw.jpeg'}   # NCR heavy division
def save(alpha, name):
    im = Image.new('RGBA', alpha.size, (255, 255, 255, 0)); im.putalpha(alpha)
    im.save(os.path.join(out, name), pixel_format='DXT5')
for n, f in MAP.items():
    g = np.asarray(Image.open(os.path.join(src, f)).convert('L')).astype(np.float32)
    a = np.clip((g - 40) * (255 / 175), 0, 255).astype(np.uint8)
    save(Image.fromarray(a, 'L').resize((512, 512), Image.LANCZOS), f'logo_{n}.dds')
own = os.path.join(out, '..', 'logo', 'logo_condom.dds')
if os.path.exists(own):
    a = Image.open(own).getchannel('A').resize((512, 512), Image.LANCZOS)
    save(a, 'logo_0.dds')
print('ok')
