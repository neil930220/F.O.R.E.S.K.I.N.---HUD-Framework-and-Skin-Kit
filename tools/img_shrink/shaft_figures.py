#!/usr/bin/env python3
"""S.H.A.F.T. 2.0 figures (2026-12-12): the six figures of the old separate S.H.A.F.T. addons become folders of one
addon (and of the EFT skin), picked by a folder option like B.O.N.E.R.'s. This writes, for each figure, its pictures
shrunk to 1.5x the size they are shown at 1440p (1:1 at 2160p; image-load bench: the load cost follows the file size,
~43 ms for a 370 KB picture) as DXT5 (the art is white with soft alpha), and its figure.ini.

  python3 tools/img_shrink/shaft_figures.py            (from the repo root; needs ImageMagick 7 'magick')

Sources: the old addon folders shaft_smooth/ ... (kept in the repo). Targets:
  shaft/config/FORESKIN/Addons/SHAFT/figure/<Name>/figure.ini   shaft/textures/FORESKIN/Addons/SHAFT/figure/<Name>/
  eft/config/FORESKIN/Skins/EFT/shaft/figure/<Name>/figure.ini   eft/textures/FORESKIN/Skins/EFT/shaft/figure/<Name>/
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

# name, source folder, texture folder in it, shown size, frames, crouch frame, frames crouch -> prone, back, line,
# tone layer, faint "Off" layers, description
FIGS = [
    ('SHAFT', 'shaft_smooth', 'SHAFT_Smooth', (270, 152), 24, 10, 13, 'body', 'line', 0, 0,
     'The S.H.A.F.T. soldier (was S.H.A.F.T. Smooth): dark body, outline and hatching'),
    ('Operator', 'shaft_operator_smooth_classic', 'SHAFT_OperatorSmoothClassic', (260, 152), 12, 3, 8, 'body', 'line', 1, 0,
     'Anime-style operator (was S.H.A.F.T. Operator Smooth Classic): dark body, light parts faint, outline'),
    ('VaultBoy', 'shaft_vaultboy_smooth_classic', 'SHAFT_VaultBoySmoothClassic', (235, 152), 12, 3, 8, 'body', 'line', 0, 0,
     'Vault Boy style (was S.H.A.F.T. Vault Boy Smooth Classic): dark body, outline'),
    ('SHAFTClear', 'shaft_smooth_clear', 'SHAFT_SmoothClear', (270, 152), 24, 10, 13, 'shadow', 'art', 0, 1,
     'The soldier in the clear style (was S.H.A.F.T. Smooth Clear): the drawing on a soft shadow'),
    ('OperatorClear', 'shaft_operator_smooth', 'SHAFT_OperatorSmooth', (260, 152), 12, 3, 8, 'shadow', 'art', 0, 1,
     'The operator in the clear style (was S.H.A.F.T. Operator Smooth)'),
    ('VaultBoyClear', 'shaft_vaultboy_smooth', 'SHAFT_VaultBoySmooth', (234, 152), 12, 3, 8, 'shadow', 'art', 0, 1,
     'Vault Boy in the clear style (was S.H.A.F.T. Vault Boy Smooth)'),
]
TARGETS = [('shaft/config/FORESKIN/Addons/SHAFT/figure', 'shaft/textures/FORESKIN/Addons/SHAFT/figure'),
           ('eft/config/FORESKIN/Skins/EFT/shaft/figure', 'eft/textures/FORESKIN/Skins/EFT/shaft/figure')]

INI = """; S.H.A.F.T. figure: its pictures are <layer>_<frame>.dds in the folder of the same name in the figure folder of the
; textures (see the README). Only English letters, digits and symbols. A comment must be on its own line.
; Size = the size on the HUD (pixels at 1440, the pictures can be bigger), Frames = pictures per layer,
; frame 0 = standing, Crouch = the crouching frame, Down = frames from crouching to prone (prone = Crouch + Down).
; Back = the dark see-through layer (its pictures' name), Line = the drawing on it, Tone=1: a faint tone_ layer
; between them, Off=1: armour and helmet drawn faint when you wear none (the player can switch that off).
[Figure]
Name={desc}
Size={w}x{h}
Frames={frames}
Crouch={crouch}
Down={down}
Back={back}
Line={line}
Tone={tone}
Off={off}
"""

def main():
    jobs = []
    for name, src, tex, (w, h), frames, crouch, down, back, line, tone, off, desc in FIGS:
        sd = os.path.join(src, 'textures', 'FORESKIN', 'Addons', tex)
        pw, ph = round(w * 1.5), round(h * 1.5)
        for cfg, tx in TARGETS:
            os.makedirs(os.path.join(cfg, name), exist_ok=True)
            with open(os.path.join(cfg, name, 'figure.ini'), 'w', newline='\r\n') as f:
                f.write(INI.format(desc=desc, w=w, h=h, frames=frames, crouch=crouch, down=down, back=back,
                                   line=line, tone=tone, off=off))
            od = os.path.join(tx, name)
            os.makedirs(od, exist_ok=True)
            for fn in sorted(os.listdir(sd)):
                if fn.lower().endswith('.dds'):
                    jobs.append(['magick', os.path.join(sd, fn), '-filter', 'Lanczos', '-resize', f'{pw}x{ph}!',
                                 '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=0',
                                 '-define', 'dds:cluster-fit=true', os.path.join(od, fn)])
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(lambda c: subprocess.run(c).returncode, jobs):
            if r:
                sys.exit('magick failed')
    print(len(jobs), 'pictures written')

if __name__ == '__main__':
    main()
