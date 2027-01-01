"""Where the look tools read and write (Claude's side). Two places they run:

  repo      tools/ovum/look/ in the FORESKIN source: scripts go straight into ovum/NVSE/user_defined_functions/OVUM,
            pictures into ovum/textures/FORESKIN/Addons/OVUM, look_<page>.xml next to the tools.
  hand-off  a folder of its own (HSF_dev_attic/incoming/ovum-art-chatgpt): everything made goes into out/
            (out/OVUM/OvLook*.gek, out/textures/FORESKIN/Addons/OVUM/*.dds, out/look_<page>.xml, out/render_*.png);
            the game files the tools read are copies in game/.
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
GAME = '/mnt/win-extra2/fallout_nuclear_sunset/game'


class Env:
    def __init__(self, out=None):
        self.repo = os.path.isdir(os.path.join(REPO, 'ovum', 'NVSE', 'user_defined_functions', 'OVUM')) and \
            os.path.isdir(os.path.join(REPO, 'core'))
        self.art = os.path.join(HERE, 'art')
        if self.repo and not out:
            self.gek_out = os.path.join(REPO, 'ovum', 'NVSE', 'user_defined_functions', 'OVUM')
            self.tex_out = os.path.join(REPO, 'ovum', 'textures')
            self.out = HERE
            self.udf_dirs = [os.path.join(REPO, 'ovum', 'NVSE', 'user_defined_functions'),
                             os.path.join(REPO, 'core', 'NVSE', 'user_defined_functions')]
            self.ini_dirs = [os.path.join(REPO, 'ovum', 'config'), os.path.join(REPO, 'core', 'config')]
            self.data_dirs = [os.path.join(REPO, 'ovum'), os.path.join(REPO, 'core'), os.path.join(REPO, 'eft')]
        else:
            self.out = out or os.path.join(HERE, 'out')
            self.gek_out = os.path.join(self.out, 'OVUM')
            self.tex_out = os.path.join(self.out, 'textures')
            g = os.path.join(HERE, 'game')
            self.udf_dirs = [self.out, os.path.join(g, 'NVSE', 'user_defined_functions')]
            if self.repo:
                self.udf_dirs += [os.path.join(REPO, 'ovum', 'NVSE', 'user_defined_functions'),
                                  os.path.join(REPO, 'core', 'NVSE', 'user_defined_functions')]
            self.ini_dirs = [os.path.join(g, 'config')] + ([os.path.join(REPO, 'ovum', 'config')] if self.repo else [])
            self.data_dirs = [self.out, g]
            if self.repo:
                self.data_dirs += [os.path.join(REPO, 'ovum'), os.path.join(REPO, 'core'), os.path.join(REPO, 'eft')]
        self.tex_dirs = [os.path.join(d, 'textures') for d in self.data_dirs]
        self.cache = os.path.join(HERE, 'preview_assets')

    def find_data(self, rel):
        """a file below Data\\ (rel like textures/fonts/x.fnt) in our own folders (repo / hand-off), or None"""
        rel = rel.replace('\\', '/')
        for d in self.data_dirs:
            p = ci_path(d, rel)
            if p:
                return p
        return None

    def find_texture(self, rel):
        """a texture below textures\\ (rel like FORESKIN\\Addons\\OVUM\\x.dds) in our own folders, or None"""
        rel = rel.replace('\\', '/')
        for d in self.tex_dirs:
            p = ci_path(d, rel)
            if p:
                return p
        return None


def ci_path(base, rel):
    cur = base
    for part in rel.split('/'):
        try:
            names = {n.lower(): n for n in os.listdir(cur)}
        except OSError:
            return None
        n = names.get(part.lower())
        if n is None:
            return None
        cur = os.path.join(cur, n)
    return cur if os.path.isfile(cur) else None


def write_dds(path, rgba_u8):
    """H x W x 4 uint8 RGBA -> uncompressed A8R8G8B8 .dds, one level (what OVUM.dll's backdrop reader takes too)"""
    H, W = rgba_u8.shape[:2]
    bgra = rgba_u8[:, :, [2, 1, 0, 3]].tobytes()
    hdr = struct.pack('<4sIIIIIII44x', b'DDS ', 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000, H, W, W * 4, 0, 1)
    pf = struct.pack('<IIIIIIII', 32, 0x41, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    caps = struct.pack('<IIII4x', 0x1000, 0, 0, 0)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(hdr + pf + caps + bgra)


def build_art(env, quiet=False):
    """every art/<name>.png -> <tex_out>/FORESKIN/Addons/OVUM/<name>.dds (only when the PNG is newer or the DDS missing)"""
    if not os.path.isdir(env.art):
        return []
    import numpy as np
    from PIL import Image
    made = []
    for f in sorted(os.listdir(env.art)):
        if not f.lower().endswith('.png'):
            continue
        src = os.path.join(env.art, f)
        dst = os.path.join(env.tex_out, 'FORESKIN', 'Addons', 'OVUM', os.path.splitext(f)[0] + '.dds')
        if os.path.isfile(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            continue
        im = Image.open(src).convert('RGBA')
        if im.width > 2048 or im.height > 2048:
            raise ValueError('art/%s is %d x %d: at most 2048 x 2048' % (f, im.width, im.height))
        write_dds(dst, np.asarray(im, np.uint8))
        made.append(dst)
        if not quiet:
            print('  art/%s -> %s (%d x %d)' % (f, dst, im.width, im.height))
    return made
