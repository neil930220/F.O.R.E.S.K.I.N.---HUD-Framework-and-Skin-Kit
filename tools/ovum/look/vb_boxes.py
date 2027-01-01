#!/usr/bin/env python3
"""vb_boxes (0.60): the game's own Vault Boy pictures for O.V.U.M.'s F11 options "Perk pictures" / "Stat pictures".

The game's icons (AVIF ICON: S.P.E.C.I.A.L. and skills, PERK ICON: perks and traits) are white drawings on a clear
512 x 512 (or 256) square, each placed differently in it. OVUM.dll fits each drawing's visible part (alpha > 24) into
its box (vbicons.h VbPlace), so it needs that part: this tool measures every icon of the MO2 profile's active plugins
as the game resolves the file (loose over BSA, the winning BSA) and writes editor/ovum/vbbox.h - only the files that
come from a BSA (OVUM.dll measures a loose file itself when it shows it: a perk icon replacer is a loose file mostly).
A file of no table and no loose copy gets the middle box of all (kVbMid).

It also checks the PERKS list rows: every perk / trait name of the load order beside the small picture (N at x 51
instead of 17) must end 12 units before its rank text (Kd, right-justified at LIST_W - 16).

  python3 vb_boxes.py [--profile NAME] [--header OUT] [--montage PNG]
Exit 1 when a name does not fit (they are listed).
"""
import io, os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'item_icons')))
ALPHA = 24
HEADER = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'editor', 'ovum', 'vbbox.h'))


def source(profile=None):
    import loadorder, batch, itemcat
    game = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', '..', 'game'))
    if profile is None:
        profile = re.search(r'selected_profile=@ByteArray\((.*)\)',
                            open(os.path.join(game, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    src = loadorder.MO2(game, profile, batch.find_data())
    recs = {}
    for p in src.plugins:
        path = src.plugin_paths.get(p.lower())
        if not path:
            continue
        try:
            r, _ = itemcat.records(path, {b'AVIF', b'PERK'})
        except Exception:
            continue
        recs.update(r)
    return profile, src, recs


def text(subs, k):
    return subs.get(k, b'').rstrip(b'\0').decode('cp1252', 'replace')


def measure(data):
    """the visible part of a picture: (u0, v0, u1, v1) as parts of its width / height, None = nothing visible"""
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > ALPHA else 0).getbbox()
    if not bb:
        return None
    w, h = im.size
    return (bb[0] / w, bb[1] / h, bb[2] / w, bb[3] / h)


def main(argv):
    args = dict(zip(argv[::2], argv[1::2]))
    profile, src, recs = source(args.get('--profile'))
    icons, perks = {}, []
    for key, (t, s, fl) in recs.items():
        ic = text(s, b'ICON').replace('/', '\\')
        if t == b'PERK':
            d = s.get(b'DATA', b'')
            # DATA: trait, min level, ranks, playable, hidden (the list shows what GetPlayerPerks gives: not hidden)
            if text(s, b'FULL') and len(d) >= 5 and not d[4]:
                perks.append((text(s, b'FULL'), d[0], d[2]))
        if ic:
            icons.setdefault(ic.lower(), (t.decode(), text(s, b'FULL')))
    boxes, loose, missing, blank = {}, 0, [], []
    for p, (t, name) in sorted(icons.items()):
        k = 'textures\\' + p
        if k not in src:
            missing.append(p)
            continue
        if k in src.loose and k not in src.over:
            loose += 1                     # measured by OVUM.dll in the game
            continue
        try:
            b = measure(src.read(k))
        except Exception as e:
            print('vb_boxes: cannot read %s (%s)' % (p, e))
            continue
        if b is None:
            blank.append(p)
        else:
            boxes[p] = b
    mid = tuple(sorted(b[i] for b in boxes.values())[len(boxes) // 2] for i in range(4)) if boxes else (0, 0, 1, 1)
    print('vb_boxes: %s - %d icon paths (%d from BSAs measured, %d loose, %d missing, %d blank), middle box %s'
          % (profile, len(icons), len(boxes), loose, len(missing), len(blank), ' '.join('%.3f' % v for v in mid)))
    out = args.get('--header')
    if out:
        with open(out, 'w', newline='\n') as f:
            f.write('// vbbox.h - written by tools/ovum/look/vb_boxes.py (MO2 profile "%s"), do not edit.\n'
                    '// The visible part (alpha > %d) of the game\'s Vault Boy icons that come from a BSA: path (lower case,\n'
                    '// under textures\\), left top right bottom as parts of the picture. Sorted for VbFind.\n'
                    'struct VbBox { const char *path; float u0, v0, u1, v1; };\n'
                    'static const VbBox kVbMid = { "", %.4ff, %.4ff, %.4ff, %.4ff };\n'
                    'static const VbBox kVbBox[%d] = {\n' % (profile, ALPHA, *mid, len(boxes)))
            for p in sorted(boxes):
                f.write('\t{ "%s", %.4ff, %.4ff, %.4ff, %.4ff },\n' % (p.replace('\\', '\\\\'), *boxes[p]))
            f.write('};\n')
        print('vb_boxes: %d boxes written to %s' % (len(boxes), out))
    if args.get('--montage'):
        from PIL import Image
        sel = sorted(boxes)[:64]
        W = 96
        m = Image.new('RGBA', (W * 8, W * ((len(sel) + 7) // 8)), (24, 28, 30, 255))
        for i, p in enumerate(sel):
            im = Image.open(io.BytesIO(src.read('textures\\' + p))).convert('RGBA')
            u0, v0, u1, v1 = boxes[p]
            w, h = im.size
            im = im.crop((int(u0 * w), int(v0 * h), int(u1 * w + .999), int(v1 * h + .999)))
            im.thumbnail((W - 8, W - 8))
            m.alpha_composite(im, (i % 8 * W + (W - im.width) // 2, i // 8 * W + (W - im.height) // 2))
        m.save(args['--montage'])
    # the PERKS rows with a picture
    from bench_fit import Fonts, F
    import skills_A as S
    fs = Fonts()
    bad = []
    right = S.LIST_W - 16
    for name, trait, ranks in perks:
        kd = 'TRAIT' if trait else 'RANK %d' % max(1, ranks)
        room = right - fs.wide(F, 55, kd) - 12 - S.ICON_X1
        w = fs.wide(F, 67, name)
        if w > room:
            bad.append((w - room, name, kd))
    bad.sort(reverse=True)
    print('vb_boxes: %d perk / trait names checked beside the picture, %d too long%s'
          % (len(perks), len(bad), ''.join('\n  %r (%s) over by %.1f' % (n, k, o) for o, n, k in bad[:15])))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
