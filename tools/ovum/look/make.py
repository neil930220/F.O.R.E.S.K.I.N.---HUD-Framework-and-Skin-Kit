#!/usr/bin/env python3
r"""Turn a look file into the game scripts that build the page.

usage:  python3 make.py [LOOK_FILE ...] [--out DIR]

LOOK_FILE  default: every look file next to this script (panel_A.py = the frame, overall_A.py = OVERALL)
--out DIR  where everything made goes (DIR/OVUM/PnLook*.gek + OvLook*.gek, DIR/textures/..., DIR/look_<page>.xml). Default: in
           the repo, the O.V.U.M. folders (scripts, textures) and this folder; in a hand-off folder, its out/ folder.
Pictures: every art/<name>.png becomes textures\FORESKIN\Addons\OVUM\<name>.dds (use 'FORESKIN\\Addons\\OVUM\\<name>.dds' in the look).

Then run check.py (the game's limits) and preview.py (a picture, no game needed).
"""
import argparse, glob, importlib.util, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True   # no __pycache__ in the hand-off folder
sys.path.insert(0, HERE)
import looklib  # noqa: E402
import lookenv  # noqa: E402


def load_look(path):
    spec = importlib.util.spec_from_file_location('look_' + os.path.splitext(os.path.basename(path))[0], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    look = mod.build()
    if not isinstance(look, looklib.Look):
        raise SystemExit('%s: build() must return the Look' % path)
    look.source = path
    return look


def make(look_path, out=None, quiet=False):
    env = lookenv.Env(out)
    art = lookenv.build_art(env, quiet)
    look = load_look(look_path)
    files = looklib.scripts(look, os.path.basename(look_path))
    gdir, xdir = env.gek_out, env.out
    os.makedirs(gdir, exist_ok=True)
    os.makedirs(xdir, exist_ok=True)
    for name, body in files.items():
        with open(os.path.join(gdir, name), 'w', encoding='cp1252', newline='') as fh:
            fh.write(body)
    stale = [p for p in glob.glob(os.path.join(gdir, look.prefix + '*.gek'))
             if os.path.basename(p) not in files and re.match(r'^%s\d*\.gek$' % look.prefix, os.path.basename(p), re.I)]
    xml_path = os.path.join(xdir, 'look_%s.xml' % look.page)
    with open(xml_path, 'w', encoding='cp1252', newline='\n') as fh:
        fh.write(looklib.page_xml(look))
    if not quiet:
        n = sum(1 for _ in iter_tiles(look))
        print('%s: %d top-level tiles, %d tiles in all' % (os.path.basename(look_path), len(look.kids), n))
        for name, body in files.items():
            print('  %-14s %6d bytes  -> %s' % (name, len(body), gdir))
        print('  %-14s %6d bytes  -> %s' % (os.path.basename(xml_path), os.path.getsize(xml_path), xdir))
        for p in stale:
            print('  NOTE: %s is left over from a bigger look - nothing calls it any more (delete it if you like)' % p)
    return look, files, gdir, xml_path


LOOKS = ('panel_A.py', 'overall_A.py', 'gear_A.py', 'health_A.py', 'skills_A.py', 'tasks_A.py', 'map_A.py',
         'data_A.py', 'notes_A.py', 'challenges_A.py', 'radio_A.py', 'records_A.py', 'reputation_A.py')     # the look files make / check / preview use, in build order


def look_files(env=None):
    """the look files next to the tools (repo: tools/ovum/look, hand-off: its folder) that exist"""
    return [os.path.join(HERE, n) for n in LOOKS if os.path.isfile(os.path.join(HERE, n))]


def make_all(out=None, quiet=False, paths=None):
    """make every look file; returns {page: (look, files, gdir, xml_path)}"""
    env = lookenv.Env(out)
    res = {}
    for p in paths or look_files(env):
        look, files, gdir, xml = make(p, out, quiet)
        res[look.page] = (look, files, gdir, xml)
    return res


def iter_tiles(node):
    for k in node.kids:
        if k.tag != 'raw':
            yield k
            yield from iter_tiles(k)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('look', nargs='*', help='look files (default: %s)' % ', '.join(LOOKS))
    ap.add_argument('--out')
    a = ap.parse_args()
    try:
        make_all(a.out, paths=a.look or None)
    except ValueError as e:
        raise SystemExit('look error: %s' % e)


if __name__ == '__main__':
    main()
