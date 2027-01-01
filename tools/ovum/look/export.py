#!/usr/bin/env python3
"""Make (or refresh) the ChatGPT hand-off folder for the O.V.U.M. looks (panel frame, OVERALL, GEAR and HEALTH pages).

usage:  python3 tools/ovum/look/export.py DIR [--addon-ini FILE] [--keep-look]

DIR gets the tools, the look files (panel_A.py, overall_A.py, gear_A.py, health_A.py, skills_A.py, tasks_A.py, map_A.py), PNG copies of O.V.U.M.'s pictures in art/, and in game/ the game files the tools
read (Build.gek, OvBuild.gek, GearBuild.gek, GearBox.gek, HlBuild.gek, SkBuild.gek, TkBuild.gek, MpBuild.gek, Img.gek, Txt.gek, addon.ini, FORESKIN\\white.dds, FORESKIN\\Prompt\\none.dds, the Bender fonts). A look file or art/
PNG already in DIR is kept when --keep-look is given (refresh the tools only); otherwise an existing DIR is moved to
DIR/old-<time>/ first. On Bald's PC the first preview.py run fills preview_assets/ from the game (MO2 + BSAs).
"""
import argparse, os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
TOOLS = ['looklib.py', 'lookenv.py', 'make.py', 'check.py', 'preview.py', 'gekplay.py', 'README.md', 'PROMPT.md']
GEK = ['Build.gek', 'OvBuild.gek', 'GearBuild.gek', 'GearBox.gek', 'HlBuild.gek', 'SkBuild.gek', 'TkBuild.gek', 'MpBuild.gek', 'Img.gek', 'Txt.gek']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--addon-ini', help='the addon.ini to copy (default: the repo one)')
    ap.add_argument('--keep-look', action='store_true')
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    if os.path.isdir(d) and os.listdir(d) and not a.keep_look:
        old = os.path.join(d, 'old-' + time.strftime('%Y%m%d-%H%M%S'))
        os.makedirs(old)
        for n in os.listdir(d):
            if not n.startswith('old-'):
                shutil.move(os.path.join(d, n), os.path.join(old, n))
        print('earlier contents moved to', old)
    os.makedirs(d, exist_ok=True)
    for n in TOOLS:
        shutil.copy2(os.path.join(HERE, n), os.path.join(d, n))
    shutil.copy2(os.path.join(REPO, 'tools', 'bank', 'preview.py'), os.path.join(d, 'fnvdraw.py'))
    shutil.copy2(os.path.join(REPO, 'tools', 'lint', 'gek_lint.py'), os.path.join(d, 'gek_lint.py'))
    sys.dont_write_bytecode = True
    sys.path.insert(0, HERE)
    import make
    for n in make.LOOKS:      # a look file already there stays with --keep-look (a new one, e.g. panel_A.py, is added)
        if not (a.keep_look and os.path.isfile(os.path.join(d, n))):
            shutil.copy2(os.path.join(HERE, n), os.path.join(d, n))
            print('look file', n, 'copied')
    udf = os.path.join(d, 'game', 'NVSE', 'user_defined_functions', 'OVUM')
    os.makedirs(udf, exist_ok=True)
    for n in GEK:
        shutil.copy2(os.path.join(REPO, 'ovum', 'NVSE', 'user_defined_functions', 'OVUM', n), os.path.join(udf, n))
    ini = os.path.join(d, 'game', 'config', 'FORESKIN', 'Addons', 'OVUM')
    os.makedirs(ini, exist_ok=True)
    shutil.copy2(a.addon_ini or os.path.join(REPO, 'ovum', 'config', 'FORESKIN', 'Addons', 'OVUM', 'addon.ini'),
                 os.path.join(ini, 'addon.ini'))
    tex = os.path.join(d, 'game', 'textures')
    os.makedirs(os.path.join(tex, 'FORESKIN', 'Addons', 'OVUM'), exist_ok=True)
    os.makedirs(os.path.join(tex, 'fonts'), exist_ok=True)
    shutil.copy2(os.path.join(REPO, 'core', 'textures', 'FORESKIN', 'white.dds'), os.path.join(tex, 'FORESKIN', 'white.dds'))
    os.makedirs(os.path.join(tex, 'FORESKIN', 'Prompt'), exist_ok=True)     # GEAR: the empty picture of a slot
    shutil.copy2(os.path.join(REPO, 'core', 'textures', 'FORESKIN', 'Prompt', 'none.dds'),
                 os.path.join(tex, 'FORESKIN', 'Prompt', 'none.dds'))
    # HEALTH: the EFT skin's B.O.N.E.R. figure (the game puts it into Q0..Q5 / Fl when installed) - for the preview only
    fig = os.path.join(REPO, 'eft', 'textures', 'FORESKIN', 'Skins', 'EFT', 'boner', 'figure', 'EFT')
    if os.path.isdir(fig):
        dst = os.path.join(tex, 'FORESKIN', 'Skins', 'EFT', 'boner', 'figure', 'EFT')
        os.makedirs(dst, exist_ok=True)
        for n in os.listdir(fig):
            if n.lower().endswith('.dds'):
                shutil.copy2(os.path.join(fig, n), os.path.join(dst, n))
    src = os.path.join(REPO, 'ovum', 'textures', 'FORESKIN', 'Addons', 'OVUM')
    for n in os.listdir(src):
        shutil.copy2(os.path.join(src, n), os.path.join(tex, 'FORESKIN', 'Addons', 'OVUM', n))
    for n in os.listdir(os.path.join(REPO, 'eft', 'textures', 'fonts')):
        if n.lower().startswith('foreskin_bender'):
            shutil.copy2(os.path.join(REPO, 'eft', 'textures', 'fonts', n), os.path.join(tex, 'fonts', n))
    # art/: PNG copies of O.V.U.M.'s pictures to repaint (only missing ones are written)
    import numpy as np
    from PIL import Image
    import fnvdraw
    art = os.path.join(d, 'art')
    os.makedirs(art, exist_ok=True)
    for n in sorted(os.listdir(src)):
        if n.lower().endswith('.dds'):
            p = os.path.join(art, os.path.splitext(n)[0] + '.png')
            if not os.path.isfile(p):
                rgba = fnvdraw.load_texture(open(os.path.join(src, n), 'rb').read())
                Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA').save(p)
                # the DDS made back from an untouched PNG must not count as new: date the PNG like its source
                t = os.path.getmtime(os.path.join(src, n))
                os.utime(p, (t, t))
    os.makedirs(os.path.join(d, 'out'), exist_ok=True)
    print('hand-off ready:', d)


if __name__ == '__main__':
    main()
