#!/usr/bin/env python3
"""The J.E.R.K. zip for Nexus:  package.py OUTDIR  ->  JERK-<version>.zip and JERK-<version>.zip.sha256
Its root is what goes into Data (like tools/package.py does for the addons), taken from the last commit, never from the dev mod or
from files that are not committed. tools/ stays out. Then the zip is unpacked into an empty folder and looked at: every
file equal to the commit, every path that the scripts, models and the page name is there with the same letters (upper and lower
case), nothing that nobody names, no home folder or build path in any file."""
import hashlib, io, os, re, subprocess, sys, tempfile, zipfile
MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = ('.ini', '.txt', '.json', '.gek', '.kf', '.nif', '.dds', '.wav')


def git(*a): return subprocess.run(['git', '-C', MOD, *a], capture_output=True, check=True).stdout


def pack(out):
    assert not git('status', '--porcelain', '--', '.', ':!tools').strip(), 'something in jerk/ is not committed'
    names = [n for n in git('ls-tree', '-r', '--name-only', '-z', 'HEAD', '.').decode().split('\0') if n and not n.startswith('tools/')]
    files = {n: git('show', 'HEAD:./' + n) for n in sorted(names)}; v = re.match(r'J\.E\.R\.K\. ([\d.]+) ', files['JERK_README.txt'].decode()).group(1)
    for n, t in (('NVSE/plugins/scripts/ln_JERK.txt', 'J.E.R.K. %s,'), ('MCM/JERK.json', '"pageTitle": "J.E.R.K. %s"'), ('NVSE/user_defined_functions/JERK/Boot.gek', '"J.E.R.K. %s"')): assert t % v in files[n].decode(), n
    when = tuple(int(x) for x in git('log', '-1', '--format=%cd', '--date=format:%Y %m %d %H %M %S').split()); path = os.path.join(out, 'JERK-%s.zip' % v); os.makedirs(out, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        dirs = sorted({'/'.join(n.split('/')[:i]) + '/' for n in files for i in range(1, n.count('/') + 1)})
        for n in sorted(dirs + list(files)): z.writestr(zipfile.ZipInfo(n, when), files.get(n, b''), zipfile.ZIP_DEFLATED if n in files else zipfile.ZIP_STORED)
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest(); open(path + '.sha256', 'w').write('%s  %s\n' % (h, os.path.basename(path)))
    print('%s  %d bytes  %d files  %s\nsha256 %s' % (path, os.path.getsize(path), len(files), git('log', '-1', '--format=%h %s').decode().strip(), h)); return path, files


def check(path, files):
    with tempfile.TemporaryDirectory() as d:
        with zipfile.ZipFile(path) as z: assert z.testzip() is None; z.extractall(d)
        got = {os.path.relpath(os.path.join(r, f), d).replace(os.sep, '/') for r, _, fs in os.walk(d) for f in fs}; assert got == set(files), got ^ set(files)
        data = {n: open(os.path.join(d, n), 'rb').read() for n in got}
    assert data == files; low = {}
    for n in data: assert low.setdefault(n.lower(), n) == n, 'two names that differ only in case: ' + n
    for p in {'/'.join(n.split('/')[:i]) for n in data for i in range(1, n.count('/') + 1)}: assert low.setdefault(p.lower(), p) == p, 'two folders that differ only in case: ' + p
    used, loose = set(), []

    def need(p, who):
        p = p.replace('\\', '/').strip('/'); q = low.get(p.lower())
        assert q, '%s names %s: not in the zip' % (who, p)
        if q != p: loose.append((who, p, q))
        used.add(q)
    text = {n: b.decode('ascii') for n, b in data.items() if n.endswith(('.gek', '.txt', '.ini', '.json'))}      # plain ASCII, or this stops
    for n, t in text.items():
        if n.endswith('.gek') or '/scripts/' in n:
            for m in re.findall(r'CompileScript "([^"]+)"', t): need('NVSE/user_defined_functions/' + m, n)
            for m in re.findall(r'"((?:meshes|textures|sound|fx|JERK|characters)\\[^"]+\.(?:nif|kf|dds|wav))"', t, re.I): need({'f': 'sound/', 'J': 'meshes/', 'c': 'meshes/'}.get(m[0], '') + m, n)
    for m in re.findall(r'"value": "(JERK/[^"]+)"', text['MCM/JERK.json']): need('NVSE/user_defined_functions/' + m, 'JERK.json')
    need(re.search(r'"file": "([^"]+)"', text['MCM/JERK.json']).group(1), 'JERK.json')
    for n, b in data.items():
        if n.endswith('.nif'):
            for m in re.findall(rb'textures\\[ -~]+?\.dds', b, re.I): need(m.decode(), n)
    # Dev.gek puts these paths together
    for dev in ('Kinetic', 'Squeeze'):
        need('meshes/JERK/%s.nif' % dev, 'Dev.gek')
        for c in ('Draw', 'Shake1', 'Shake2', 'Shake3', 'Inspect', 'Stow', 'Look'): need('meshes/characters/_male/idleanims/JERK/%s/%s.kf' % (dev, c), 'Dev.gek')
    need('meshes/JERK/battery.nif', 'Dev.gek'); used |= {'config/JERK/JERK.ini', 'JERK_README.txt', 'MCM/JERK.json'}
    assert not set(data) - used, 'nobody names %s' % (set(data) - used)
    for n, b in data.items():
        assert n.endswith(KINDS), n
        m = re.search(rb'/home/|/mnt/|/tmp/|/root/|/Users/|[A-Z]:\\[A-Za-z ]{3,}\\|@gmail|neil', b, re.I); assert not m, (n, m)
        if n.endswith('.wav'): assert b[12:16] == b'fmt ' and b[36:40] == b'data' and int.from_bytes(b[40:44], 'little') + 44 in (len(b), len(b) - 1), n + ': more than sound in it'
    print('unpacked into an empty folder: %d files equal to the commit, all named by something and there, no paths of this computer, no metadata in the sounds' % len(data))
    print('same path in other letters (Windows and Proton do not care): ' + (', '.join(sorted({'%s for %s' % (p, q) for _, p, q in loose})) or 'none'))


if __name__ == '__main__': check(*pack(sys.argv[1]))
