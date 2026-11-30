#!/usr/bin/env python3
"""Build the two Nexus zips from the repo (never from the game's dev folders).

    python3 tools/package.py 1.0.1      ->  release/FORESKIN-1.0.1.zip, release/FORESKIN-EFT-1.0.1.zip,
                                         release/FORESKIN-TTW-Weapon-Icons-1.0.1.zip

The zip roots are the contents of core/, eft/ and ttw/ (what MO2 installs as a mod).
"""
import os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def pack(src, out):
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, dirs, files in os.walk(src):
            dirs.sort()
            rel = os.path.relpath(d, src)
            if rel != '.':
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
