r"""S.P.E.R.M. player package (Static Prop & Equipment Render Module): draws S.A.C.K.'s item pictures for a player's
own load order. Builds tools/sperm/dist/SPERM/ and SPERM-<version>.zip:
  python\   the official embeddable Python (signed python.exe - no PyInstaller exe for antivirus to flag) + numpy, Pillow
  app\      sperm.py and the renderer's modules, copied from tools/item_icons and the weapon icon tools
  SPERM.bat, README.txt
  python3 tools/sperm/build.py            needs _dl/ (python-*-embed-amd64.zip, numpy and pillow win_amd64 cp312 wheels)
  python3 tools/sperm/build.py --python-from SPERM-1.3.zip [--out FOLDER]
                                          python\ as it is in an older package (when _dl/ is gone); --out: the zip goes there
  python3 tools/sperm/build.py --app      only app\ in a temp folder (for testing sperm.py with the system Python)"""
import os, sys, re, shutil, zipfile, glob, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
ITEM = os.path.join(REPO, 'tools', 'item_icons')
WEAP = next(c for c in [os.path.join(REPO, 'tools', 'weapon_icons'), os.path.join(REPO, '..', 'detail-icons', 'tools', 'weapon_icons')]
            if os.path.isfile(os.path.join(c, 'render3d.py')))
VERSION = '1.4'
# built in a new temp folder each time (nothing is deleted - the sandbox this was made in could not delete files)
DIST = os.path.join(tempfile.mkdtemp(prefix='sperm_'), 'SPERM')
APP = os.path.join(DIST, 'app')

def patched(src, dst, pairs):
    s = open(src, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (os.path.basename(src), a[:60], s.count(a))
        s = s.replace(a, b)
    open(dst, 'w', encoding='utf-8', newline='\n').write(s)

def build_app():
    os.makedirs(APP)
    for m in ('esm', 'nif', 'bsa', 'render', 'render3d'):
        shutil.copy(os.path.join(WEAP, m + '.py'), APP)
    patched(os.path.join(ITEM, 'sample.py'), os.path.join(APP, 'sample.py'), [
        ('import count                                  # puts the detail-icons tools on the path\nimport batch, render, render3d\n',
         'import render, render3d\n')])
    patched(os.path.join(ITEM, 'batch.py'), os.path.join(APP, 'ibatch.py'), [
        ('import count, sample, sizes as sizes_mod, cartridge\nimport batch as wbatch, render, render3d                # tools/weapon_icons (detail-icons version)\n',
         'import sample, sizes as sizes_mod, cartridge, render, render3d\ncount = wbatch = None                                  # (S.P.E.R.M.: the dev pipeline\'s parts are not used)\n')])
    patched(os.path.join(ITEM, 'loadorder.py'), os.path.join(APP, 'loadorder.py'), [
        ('import count                                   # the detail-icons tools on the path\n', '')])
    # MipTextures (local.py) as a module of its own
    s = open(os.path.join(ITEM, 'local.py'), encoding='utf-8').read()
    cls = s[s.index('class MipTextures'):s.index('\nGAME = ')]
    open(os.path.join(APP, 'miptex.py'), 'w', encoding='utf-8', newline='\n').write(
        '"""MipTextures from tools/item_icons/local.py"""\nimport render3d\n\n' + cls.rstrip() + '\n')
    shutil.copy(os.path.join(ITEM, 'itemcat.py'), APP)
    shutil.copy(os.path.join(ITEM, 'shortname.py'), APP)
    shutil.copy(os.path.join(ITEM, 'sizes.py'), APP)                     # item sizes (curve fitted to anchors)
    shutil.copy(os.path.join(ITEM, 'cartridge.py'), APP)                 # ammo: one cartridge per calibre
    shutil.copy(os.path.join(ITEM, 'generic.py'), APP)                   # keys, notes, holotapes, cards with no model
    shutil.copy(os.path.join(REPO, 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'sizes.ini'), APP)
    shutil.copy(os.path.join(REPO, 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'cartridges.ini'), APP)
    shutil.copy(os.path.join(REPO, 'sack', 'config', 'FORESKIN', 'Addons', 'SACK', 'shortnames.ini'), APP)
    shutil.copy(os.path.join(HERE, 'sperm.py'), APP)
    shutil.copy(os.path.join(HERE, 'weapons.py'), APP)                  # F.O.R.E.S.K.I.N. weapon icons
    shutil.copy(os.path.join(WEAP, 'batch.py'), os.path.join(APP, 'wbatch.py'))
    shutil.copy(os.path.join(WEAP, 'overrides.json'), APP)
    print('app written to', APP, sorted(os.listdir(APP)))

def old_python(package):
    """the python folder out of an older package, byte for byte"""
    z = zipfile.ZipFile(package)
    names = [n for n in z.namelist() if n.startswith('SPERM/python/') and not n.endswith('/')]
    if 'SPERM/python/python.exe' not in names:
        sys.exit('%s has no SPERM/python/python.exe: not a S.P.E.R.M. package' % package)
    for n in names:
        p = os.path.join(DIST, *n.split('/')[1:])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(z.read(n))
    print('python taken from', package, len(names), 'files')

def new_python():
    dl = os.path.join(HERE, '_dl')
    emb = glob.glob(os.path.join(dl, 'python-*-embed-amd64.zip'))
    whl = glob.glob(os.path.join(dl, '*.whl'))
    assert emb and len(whl) >= 2, 'put the embeddable Python zip and the numpy / pillow wheels in tools/sperm/_dl'
    py = os.path.join(DIST, 'python')
    os.makedirs(py)
    zipfile.ZipFile(emb[0]).extractall(py)
    site = os.path.join(py, 'Lib', 'site-packages')
    os.makedirs(site)
    for w in whl:
        zipfile.ZipFile(w).extractall(site)
    pth = glob.glob(os.path.join(py, 'python3*._pth'))[0]
    lines = [l for l in open(pth).read().splitlines() if l.strip() and not l.startswith('#')]
    lines += ['Lib\\site-packages', '..\\app', 'import site']
    open(pth, 'w', newline='\r\n').write('\n'.join(lines) + '\n')

def build_all(package=None, out=None):
    old_python(package) if package else new_python()
    build_app()
    shutil.copy(os.path.join(HERE, 'SPERM.bat'), DIST)
    shutil.copy(os.path.join(HERE, 'README.txt'), DIST)
    out = out or os.path.join(HERE, 'dist')
    os.makedirs(out, exist_ok=True)
    z = os.path.join(out, 'SPERM-%s.zip' % VERSION)
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as f:
        for d, _, fs in os.walk(DIST):
            for n in fs:
                p = os.path.join(d, n)
                f.write(p, os.path.join('SPERM', os.path.relpath(p, DIST)))
    print('written', z, '%.1f MB' % (os.path.getsize(z) / 1e6))

def option(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None

if __name__ == '__main__':
    build_app() if '--app' in sys.argv else build_all(option('--python-from'), option('--out'))
