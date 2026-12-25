r"""build.py --python-from: the player package made with the python\ folder of an older package (for a computer where _dl/ is gone).
  python3 tools/sperm/test_build.py"""
import os, re, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, 'build.py')
VERSION = re.search(r"^VERSION = '([^']+)'", open(BUILD, encoding='utf-8').read(), re.M).group(1)
bad = []


def check(what, ok, more=''):
    print('ok  ' if ok else 'FAIL', what, '' if ok else more)
    if not ok:
        bad.append(what)


def package(path, files):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items():
            z.writestr(n, b)


def run(*args):
    r = subprocess.run([sys.executable, BUILD, *args], capture_output=True, text=True, encoding='utf-8')
    return r.returncode, r.stdout + r.stderr


def read(path):
    z = zipfile.ZipFile(path)
    return {n: z.read(n) for n in z.namelist() if not n.endswith('/')}


tmp = tempfile.mkdtemp(prefix='sperm_test_')
PY = {'SPERM/python/python.exe': b'MZ the signed one', 'SPERM/python/python312._pth': b'python312.zip\r\n.\r\nLib\\site-packages\r\n..\\app\r\nimport site\r\n',
      'SPERM/python/Lib/site-packages/numpy/__init__.py': b'# numpy\r\n', 'SPERM/python/Lib/site-packages/PIL/_x.pyd': bytes(range(256))}
old = os.path.join(tmp, 'SPERM-old.zip')
package(old, dict(PY, **{'SPERM/app/sperm.py': b'old', 'SPERM/app/gone_since.py': b'old', 'SPERM/README.txt': b'old', 'SPERM/SPERM.bat': b'old'}))
out = os.path.join(tmp, 'out')
os.makedirs(out)
code, said = run('--python-from', old, '--out', out)
made = os.path.join(out, 'SPERM-%s.zip' % VERSION)
check('a package is made in the folder asked for', code == 0 and os.listdir(out) == [os.path.basename(made)], (code, os.listdir(out), said[-300:]))
new = read(made) if os.path.isfile(made) else {}
check('its python folder is the old one, byte for byte', {n: b for n, b in new.items() if n.startswith('SPERM/python/')} == PY)
src = lambda *p: open(os.path.join(HERE, *p), 'rb').read()
check('the app is this source', new.get('SPERM/app/sperm.py') == src('sperm.py') and new.get('SPERM/app/weapons.py') == src('weapons.py'))
check('nothing of the old app is left', bool(new) and 'SPERM/app/gone_since.py' not in new)
check('readme and start file are the ones here', new.get('SPERM/README.txt') == src('README.txt') and new.get('SPERM/SPERM.bat') == src('SPERM.bat'))
check('nothing else is in it', {n.split('/')[1] for n in new} == {'app', 'python', 'README.txt', 'SPERM.bat'}, sorted({n.split('/')[1] for n in new}))
check('the readme says the same version', src('README.txt').decode('utf-8').splitlines()[0].endswith('  ' + VERSION))

package(old, {'SPERM/app/sperm.py': b'old', 'SPERM/README.txt': b'old'})
out2 = os.path.join(tmp, 'out2')
os.makedirs(out2)
code, said = run('--python-from', old, '--out', out2)
check('a package without a Python is refused by name', code != 0 and 'python.exe' in said and not os.listdir(out2), (code, os.listdir(out2), said[-300:]))
print('%d of the checks failed' % len(bad) if bad else 'all right')
sys.exit(bool(bad))
