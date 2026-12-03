#!/usr/bin/env python3
"""Build the two Nexus zips from the repo (never from the game's dev folders).

    python3 tools/package.py 1.0.1      ->  release/FORESKIN-1.0.1.zip, release/FORESKIN-EFT-1.0.1.zip,
                                         release/FORESKIN-TTW-Weapon-Icons-1.0.1.zip

The zip roots are the contents of core/, eft/, ttw/ and the addon folders (what MO2 installs as a mod).
Addons (shaft/, shaft_operator/) -> release/FORESKIN-<addon folder name, _ as ->-<its own version>.zip,
e.g. FORESKIN-SHAFT-1.0.zip, FORESKIN-SHAFT-Operator-1.0.zip.
"""
import os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def pack(src, out):
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, dirs, files in os.walk(src):
            dirs.sort()
            rel = os.path.relpath(d, src)
            # (a folder with nothing in it is left out: the sandbox cannot delete emptied folders)
            if rel != '.' and any(fs for _, _, fs in os.walk(d)):
                z.write(d, rel + '/')
            for f in sorted(files):
                p = os.path.join(d, f)
                z.write(p, os.path.relpath(p, src))
    print(out, os.path.getsize(out), 'bytes')

if len(sys.argv) != 2:
    sys.exit(__doc__)
v = sys.argv[1]
os.makedirs(os.path.join(ROOT, 'release'), exist_ok=True)
pack(os.path.join(ROOT, 'core'), os.path.join(ROOT, 'release', 'FORESKIN-%s.zip' % v))
pack(os.path.join(ROOT, 'eft'), os.path.join(ROOT, 'release', 'FORESKIN-EFT-%s.zip' % v))
pack(os.path.join(ROOT, 'ttw'), os.path.join(ROOT, 'release', 'FORESKIN-TTW-Weapon-Icons-%s.zip' % v))
# an addon has its own page and its own version ([Addon] Version= in its addon.ini)
for mod in ('shaft', 'shaft_operator', 'shaft_vaultboy'):
    base = os.path.join(ROOT, mod, 'config', 'FORESKIN', 'Addons')
    for name in sorted(os.listdir(base)):
        ini = os.path.join(base, name, 'addon.ini')
        if not os.path.isfile(ini):
            continue
        sv = '?'
        for line in open(ini):
            if line.startswith('Version='):
                sv = line.split('=', 1)[1].strip()
        pack(os.path.join(ROOT, mod), os.path.join(ROOT, 'release', 'FORESKIN-%s-%s.zip' % (name.replace('_', '-'), sv)))
