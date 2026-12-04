"""Animated GIF of a S.H.A.F.T.-style addon, made from its shipped files (addon.ini + the DDS flip-books).

  python3 tools/shaft/preview_addon.py <addon mod folder> <out.gif> [--bg R,G,B] [--state good|worn|bare] [--scale S]

The addon mod folder is the zip root (e.g. shaft_operator). Every Icon widget with Texture=..._#.dds and Frames= is
drawn in Depth order with its Color (palette names from [Palette]; "A > B > C by X" uses A..C by the state: good =
the last, worn = the middle, broken (not used) = the first). ShowWhen=XHasCnd shows in good / worn, !XHasCnd in bare.
The figure goes stand -> crouch -> prone and back, with a hold at each end (about the game's speed).
Reads DXT3 and DXT5 (white colour, the picture in the alpha). Only numpy + PIL."""
import os, re, sys, glob, configparser
import numpy as np
from PIL import Image


def dds_alpha(path):
    d = open(path, 'rb').read()
    H, W = int.from_bytes(d[12:16], 'little'), int.from_bytes(d[16:20], 'little')
    fourcc = d[84:88]
    n = (H // 4) * (W // 4)
    blk = np.frombuffer(d[128:128 + n * 16], np.uint8).reshape(n, 16)
    if fourcc == b'DXT3':
        lo, hi = blk[:, :8] & 15, blk[:, :8] >> 4
        a = np.stack([lo, hi], 2).reshape(n, 16).astype(np.float32) / 15.0
    elif fourcc == b'DXT5':
        a0, a1 = blk[:, 0].astype(np.int32), blk[:, 1].astype(np.int32)
        pal = np.zeros((n, 8), np.int32)
        pal[:, 0], pal[:, 1] = a0, a1
        big = a0 > a1
        for j in range(2, 8):
            pal[:, j] = np.where(big, ((8 - j) * a0 + (j - 1) * a1) // 7, 0)
        for j in range(2, 6):
            pal[:, j] = np.where(big, pal[:, j], ((6 - j) * a0 + (j - 1) * a1) // 5)
        pal[:, 6] = np.where(big, pal[:, 6], 0)
        pal[:, 7] = np.where(big, pal[:, 7], 255)
        bits = np.zeros(n, np.uint64)
        for b in range(6):
            bits |= blk[:, 2 + b].astype(np.uint64) << np.uint64(8 * b)
        idx = np.stack([(bits >> np.uint64(3 * i)) & np.uint64(7) for i in range(16)], 1).astype(np.int64)
        a = np.take_along_axis(pal, idx, 1).astype(np.float32) / 255.0
    else:
        sys.exit('%s: %s not supported' % (path, fourcc))
    return a.reshape(H // 4, W // 4, 4, 4).transpose(0, 2, 1, 3).reshape(H, W)


def colour(text, pal, state):
    text = text.strip()
    m = re.match(r'(.+?)\s+by\s+\w+$', text)
    if m:
        parts = [p.strip() for p in m.group(1).split('>')]
        text = parts[-1] if state == 'good' else parts[len(parts) // 2]
    if text.startswith('@'):
        text = pal.get(text[1:].lower(), '208,214,220')
    v = [int(x) for x in text.split(',')]
    return v[:3], (v[3] / 255.0 if len(v) > 3 else 1.0)


def main():
    args = sys.argv[1:]
    opts = {'--bg': '45,47,45', '--state': 'good', '--scale': '1'}
    while len(args) > 2 and args[-2] in opts:
        opts[args[-2]] = args[-1]
        args = args[:-2]
    i = 0
    rest = []
    while i < len(args):
        if args[i] in opts:
            opts[args[i]] = args[i + 1]
            i += 2
        else:
            rest.append(args[i])
            i += 1
    mod, out = rest
    state = opts['--state']
    ini = glob.glob(os.path.join(mod, 'config', 'FORESKIN', 'Addons', '*', 'addon.ini'))[0]
    name = os.path.basename(os.path.dirname(ini))
    tex = os.path.join(mod, 'textures', 'FORESKIN', 'Addons', name)
    cp = configparser.ConfigParser(strict=False, interpolation=None, comment_prefixes=(';',))
    cp.optionxform = str
    cp.read(ini)
    pal = {k.lower(): v for k, v in cp['Palette'].items()} if cp.has_section('Palette') else {}
    layers = []
    for sec in cp.sections():
        s = cp[sec]
        if s.get('Widget') != 'Icon' or '#' not in s.get('Texture', '') or s.get('Enabled', '1') != '1':
            continue
        show = s.get('ShowWhen', '').strip()
        if show.startswith('!') and state != 'bare':
            continue
        if show and not show.startswith('!') and state == 'bare':
            continue
        frames = int(s['Frames'])
        pics = [dds_alpha(os.path.join(tex, s['Texture'].replace('#', str(f)))) for f in range(frames)]
        rgb, a = colour(s['Color'], pal, state)
        layers.append((float(s.get('Depth', '1')), pics, rgb, a))
    layers.sort(key=lambda l: l[0])
    n = len(layers[0][1])
    H, W = layers[0][1][0].shape
    bg = np.array([int(x) for x in opts['--bg'].split(',')], np.float32) / 255.0
    def frame(f):
        img = np.zeros((H, W, 3), np.float32) + bg
        for _, pics, rgb, a in layers:
            al = np.clip(pics[f], 0, 1)[..., None] * a
            img = np.array(rgb, np.float32) / 255.0 * al + img * (1 - al)
        im = Image.fromarray((img * 255).astype(np.uint8))
        sc = float(opts['--scale'])
        return im if sc == 1 else im.resize((int(W * sc), int(H * sc)), Image.LANCZOS)
    pics = [frame(f) for f in range(n)]
    seq = [0] * 10 + list(range(n)) + [n - 1] * 12 + list(range(n - 1, -1, -1))
    step = max(20, int(round(1000 / 3 / ((n - 1) / 2))))     # one posture step = about a third of a second
    pics[seq[0]].save(out, save_all=True, append_images=[pics[i] for i in seq[1:]], duration=[step if 0 < k < len(seq) else step for k in range(len(seq))], loop=0, optimize=True)
    print('%s: %s, %d frames, %d layers, %d x %d' % (out, name, n, len(layers), pics[0].size[0], pics[0].size[1]))


main()
