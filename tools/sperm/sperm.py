r"""S.P.E.R.M. - Static Prop & Equipment Render Module, for S.A.C.K. (an F.O.R.E.S.K.I.N. addon).
Draws a full-colour picture of every item in YOUR load order - every mod included, as your game shows it - and tells
S.A.C.K. how many cells each one takes.

  SPERM.bat                      finds Mod Organizer 2 or the game by itself and asks if there is more than one
  SPERM.bat --mo2 "C:\\MO2"       a Mod Organizer 2 instance folder (where ModOrganizer.ini is) [--profile NAME]
  SPERM.bat --data "C:\\...\\Data"  a game Data folder (Vortex, a manual install) [--plugins plugins.txt]
  more: --out FOLDER  --jobs N (default: all cores but one)  --redo (draw everything again)

  --quality 84 | 168 | 336   pixels a grid cell of the item pictures (asked for when it is not given)
  --what items | weapons   only the S.A.C.K. item pictures / only the F.O.R.E.S.K.I.N. weapon icons (default: both)

Output - mods of their own (MO2: in your mods folder; else straight into Data):
  "S.P.E.R.M. Item Pictures":       config\\FORESKIN\\SPERM\\items.ini   textures\\FORESKIN\\SPERM\\*.dds (S.A.C.K., B.A.N.K.)
  "FORESKIN Local Weapon Icons":    textures\\FORESKIN\\Weapon\\ and WeaponDetail\\ (the weapon icon of FORESKIN skins)
It stops and goes on where it stopped: close it whenever you like. Run it again after you add or change mods.
The pictures are made from your mods' own files: for your own game, do not upload them."""
import os, sys, re, json, math, time, zlib, argparse, multiprocessing as mp

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MOD_NAME = 'S.P.E.R.M. Item Pictures'
REL_INI = os.path.join('config', 'FORESKIN', 'SPERM', 'items.ini')
REL_PIC = os.path.join('textures', 'FORESKIN', 'SPERM')
# 1.2 and older wrote the item pictures under S.A.C.K.'s folders, in a mod of this name: still read by S.A.C.K. /
# B.A.N.K. after the new folder; its pictures and cache are taken over once (nothing is drawn again)
OLD_MOD_NAME = 'S.A.C.K. Local Icons'
OLD_REL_PIC = os.path.join('textures', 'FORESKIN', 'Addons', 'SACK', 'Local')
CACHE = '_sperm_cache.json'
PICVER = 'p5'          # 1.2 p3: the new sizes; 1.3 p4: see-through shapes (alpha blend); 1.5 p5: 168 px a cell. Bump to draw every picture again
SHORT_OV = ({}, {})
QUALITY = 168          # pixels a grid cell when nothing else was chosen; its pictures carry no quality in the cache

# ---------------------------------------------------------------- finding the game
def ini_values(path):
    """[section] key=value of an ini as Qt writes it: "quotes", @ByteArray(...), doubled backslashes, and letters that are
    not English as \\xNN (Qt 5) or as they are (Qt 6). A @ByteArray holds the bytes of a UTF-8 text"""
    def undo(v):
        v = v.strip()
        if len(v) > 1 and v[0] == v[-1] == '"': v = v[1:-1]
        m = re.match(r'@ByteArray\((.*)\)$', v)
        if m: v = m.group(1)
        v = re.sub(r'\\(\\|"|x[0-9A-Fa-f]{1,4})', lambda x: x.group(1) if len(x.group(1)) == 1 else chr(int(x.group(1)[1:], 16)), v)
        if m:
            try: v = v.encode('latin-1').decode('utf-8')
            except UnicodeError: pass
        return v
    out, sec = {}, ''
    for line in open(path, encoding='utf-8-sig', errors='replace'):
        line = line.strip()
        if line.startswith('[') and line.endswith(']'): sec = line[1:-1].lower(); continue
        if '=' not in line: continue
        k, v = line.split('=', 1)
        out[(sec, k.strip().lower())] = undo(v)
    return out

def local_path(p):
    """a Windows path from an ini, usable here (Proton / Wine: Z:\\ is the Linux root)"""
    if os.name != 'nt' and re.match(r'^[A-Za-z]:\\', p):
        return ('/' + p[3:] if p[0] in 'zZ' else p).replace('\\', '/')
    return p

def mo2_instance(folder, profile=None):
    ini = ini_values(os.path.join(folder, 'ModOrganizer.ini'))
    base = local_path(ini.get(('settings', 'base_directory'), '')) or folder
    def d(key, default):
        v = ini.get(('settings', key))
        return local_path(v.replace('%BASE_DIR%', base)) if v else os.path.join(base, default)
    game = local_path(ini.get(('general', 'gamepath'), ''))
    return dict(mode='mo2', folder=folder, game=game, mods=d('mod_directory', 'mods'), profiles=d('profiles_directory', 'profiles'),
                overwrite=d('overwrite_directory', 'overwrite'),
                profile=profile or ini.get(('general', 'selected_profile'), 'Default'))

def find_mo2():
    seen, found = set(), []
    starts = [os.getcwd(), HERE]
    for s in starts:                       # this folder or one above it (unpacked inside the MO2 folder)
        p = os.path.abspath(s)
        for _ in range(4):
            if os.path.isfile(os.path.join(p, 'ModOrganizer.ini')) and p not in seen: seen.add(p); found.append(p)
            p = os.path.dirname(p)
    la = os.environ.get('LOCALAPPDATA')
    if la and os.path.isdir(os.path.join(la, 'ModOrganizer')):    # MO2's global instances
        for n in sorted(os.listdir(os.path.join(la, 'ModOrganizer'))):
            p = os.path.join(la, 'ModOrganizer', n)
            if os.path.isfile(os.path.join(p, 'ModOrganizer.ini')) and p not in seen: seen.add(p); found.append(p)
    out = []
    for p in found:
        try:
            m = mo2_instance(p)
            if os.path.isfile(os.path.join(m['game'], 'FalloutNV.exe')) or os.path.isfile(os.path.join(m['game'], 'Data', 'FalloutNV.esm')):
                out.append(m)
        except Exception: pass
    return out

def find_game_data():
    try:
        import winreg
        for k in (r'SOFTWARE\WOW6432Node\Bethesda Softworks\FalloutNV', r'SOFTWARE\Bethesda Softworks\FalloutNV'):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, k) as h:
                    p = os.path.join(winreg.QueryValueEx(h, 'Installed Path')[0], 'Data')
                    if os.path.isfile(os.path.join(p, 'FalloutNV.esm')): return p
            except OSError: pass
    except ImportError: pass
    return None

def data_spec(data, plugins=None):
    la = os.environ.get('LOCALAPPDATA', '')
    plugins = plugins or os.path.join(la, 'FalloutNV', 'plugins.txt')
    docs = os.path.join(os.path.expanduser('~'), 'Documents', 'My Games', 'FalloutNV', 'Fallout.ini')
    return dict(mode='data', data=data, plugins=plugins, ini=docs)

def choose(a):
    if a.mo2: return mo2_instance(a.mo2, a.profile)
    if a.data: return data_spec(a.data, a.plugins)
    opts = [(m, 'Mod Organizer 2: %s (profile "%s")' % (m['folder'], m['profile'])) for m in find_mo2()]
    g = find_game_data()
    if g: opts.append((data_spec(g), 'the game\'s Data folder: %s (Vortex / manual install)' % g))
    if not opts:
        sys.exit('No Mod Organizer 2 and no Fallout New Vegas found. Start it with --mo2 "MO2 folder" or --data "Data folder".')
    if len(opts) == 1:
        print('Using', opts[0][1]); return opts[0][0]
    print('Which one?')
    for i, (_, t) in enumerate(opts, 1): print('  %d  %s' % (i, t))
    while True:
        r = input('number: ').strip()
        if r.isdigit() and 1 <= int(r) <= len(opts): return opts[int(r) - 1][0]

def missing(spec):
    """what of the chosen game / MO2 folder is not there, as a message, else None"""
    if spec['mode'] == 'mo2':
        prof = os.path.join(spec['profiles'], spec['profile'])
        if not os.path.isfile(os.path.join(prof, 'modlist.txt')) or not os.path.isfile(os.path.join(prof, 'plugins.txt')):
            have = sorted(os.listdir(spec['profiles'])) if os.path.isdir(spec['profiles']) else []
            return 'No Mod Organizer 2 profile here: %s\nChoose one with --profile "NAME"%s' % (prof, ': ' + ', '.join(have) if have else '.')
        data = os.path.join(spec['game'], 'Data')
        if not os.path.isdir(data): return 'No game Data folder here: %s\nGive it with --game-data "...\\Data".' % data
    else:
        if not os.path.isdir(spec['data']): return 'No such folder: %s' % spec['data']
        if not os.path.isfile(spec['plugins']): return 'No plugins.txt here: %s\nGive it with --plugins "...\\plugins.txt".' % spec['plugins']

def open_source(spec):
    import loadorder
    if spec['mode'] == 'mo2':
        return _mo2(loadorder, spec)
    return loadorder.Data(spec['data'], spec['plugins'], loadorder._ini_archives(spec['ini']))

def _mo2(loadorder, spec):
    """loadorder.MO2 with the profiles / mods folders of the instance (they may be set elsewhere in MO2's settings)"""
    stock =os.path.join(spec['game'], 'Data')
    class M(loadorder.MO2):
        def __init__(self):
            loadorder.Source.__init__(self)
            prof = os.path.join(spec['profiles'], spec['profile'])
            mods = [l.rstrip('\r\n')[1:] for l in open(os.path.join(prof, 'modlist.txt'), encoding='utf-8', errors='replace') if l.startswith('+')]
            self.mods = mods
            import weapons
            roots = [stock] + [os.path.join(spec['mods'], m) for m in reversed(mods) if m not in (MOD_NAME, OLD_MOD_NAME, weapons.MOD_NAME)]
            roots.append(spec['overwrite'])                     # MO2's Overwrite wins over every mod
            bsas, over = {}, set()
            for r in roots:
                if not os.path.isdir(r): continue
                self._scan_loose(r)
                for f in os.listdir(r):
                    lf = f.lower()
                    if lf.endswith('.bsa'): bsas[lf] = os.path.join(r, f)
                    elif lf.endswith('.override'): over.add(lf[:-len('.override')] + '.bsa')
                    elif lf.endswith(('.esm', '.esp')): self.plugin_paths[lf] = os.path.join(r, f)
            self.plugins = loadorder._read_plugins(os.path.join(prof, 'plugins.txt'), self.plugin_paths)
            listed = os.path.join(prof, 'archives.txt')
            if os.path.isfile(listed):
                order = [l.strip() for l in open(listed, encoding='utf-8', errors='replace') if l.strip() and not l.startswith('#')]
            else:
                order = loadorder._ini_archives(os.path.join(prof, 'fallout.ini'))
            self._load_archives(bsas, order, over)
    return M()

def take_over_old(spec, a, out, pics_dir, cp):
    """S.P.E.R.M. 1.2 output (S.A.C.K. Local Icons, under Addons\\SACK) -> the new folders, once: its cache (nothing is
    measured again) and pictures are copied, so there are pictures until each is drawn again (the old mod stays)"""
    if os.path.isfile(cp) or a.redo: return
    old = os.path.join(spec['mods'], OLD_MOD_NAME) if spec['mode'] == 'mo2' and not a.out else out
    ocp, opic = os.path.join(old, CACHE), os.path.join(old, OLD_REL_PIC)
    if not (os.path.isfile(ocp) and os.path.isdir(opic)): return
    import shutil
    n = 0
    for f in os.listdir(opic):
        if f.lower().endswith('.dds') and not os.path.isfile(os.path.join(pics_dir, f)):
            shutil.copy2(os.path.join(opic, f), os.path.join(pics_dir, f)); n += 1
    shutil.copy2(ocp, cp)
    print('  took over %d pictures of S.P.E.R.M. 1.2 from %s (each is drawn again once)' % (n, old))

def out_folder(spec, a, name=MOD_NAME):
    if a.out: return a.out
    return os.path.join(spec['mods'], name) if spec['mode'] == 'mo2' else spec['data']

# ---------------------------------------------------------------- the quality
def last_quality(cp):
    """the quality the pictures there were made with, QUALITY when there are none or the cache does not say"""
    import ibatch
    try: q = json.load(open(cp, encoding='utf-8')).get('#quality')
    except (OSError, ValueError, AttributeError): q = None
    return q if q in ibatch.QUALITIES else QUALITY

def ask_quality(last):
    """pixels a grid cell, typed by the player; Enter = the last choice"""
    import ibatch
    print('Quality of the item pictures, in pixels a grid cell:\n'
          '   84  the smallest files; blurred in the INSPECT window\n'
          '  168  sharp in the INSPECT window at 1440p; 5 x the disk space of 84\n'
          '  336  for 4K; 21 x the disk space of 84, the slowest\n'
          'Another quality than last time draws every picture again.')
    while True:
        try: r = input('quality (Enter = %d): ' % last).strip()
        except EOFError: print(); return last
        if not r: return last
        if r in [str(q) for q in ibatch.QUALITIES]: return int(r)
        print('Type 84, 168 or 336.')

def stamp(w, h, style, quality, more):
    """what a drawn picture is, for the cache: with another stamp it is drawn again"""
    return '%dx%d|%s|%d%s%s' % (w, h, PICVER, style, more, '' if quality == QUALITY else '|q%d' % quality)

# ---------------------------------------------------------------- the work, in worker processes
W = {}
def init(spec):
    import signal, miptex, ibatch
    signal.signal(signal.SIGINT, signal.SIG_IGN)           # Ctrl+C: the main process stops everything in order
    ibatch.set_quality(spec.get('quality', QUALITY))
    W['src'] = open_source(spec)
    W['tex'] = miptex.MipTextures(W['src'])

def forget():
    """frees the textures of the picture just made; returns their names"""
    import ibatch
    ibatch._alpha.clear()
    return W['tex'].forget()

def good_size(v):
    return isinstance(v, (list, tuple)) and all(math.isfinite(x) and x > 0 for x in v)

def measure_one(job):
    import ibatch
    pid, key = job
    try:
        _, _, _, sx, sy = ibatch.measure_key(W['src'].read, key)
        v = [float(sx), float(sy)]
        if not good_size(v): raise ValueError('the model has no size: %s x %s' % tuple(v))
        return pid, v, None
    except Exception as ex:
        return pid, 'FAIL ' + repr(ex)[:100], None

def draw_one(job):
    """-> (the picture's name, error or None, its textures)"""
    import ibatch
    n, key, w, h, path = job
    err = None
    try:
        shapes, hh, uu, sx, sy = ibatch.measure_key(W['src'].read, key)
        ibatch.save_dds(ibatch.picture(shapes, hh, uu, sx, sy, w, h, W['tex']), path + '.tmp')
        os.replace(path + '.tmp', path)
    except Exception as ex:
        err = repr(ex)[:120]
    return n, err, forget()

def draw_weapon(job):
    import weapons
    e, key, anim, ov, out = job
    err = None
    try: weapons.draw(W['src'].read, W['tex'], e, key, anim, ov, out)
    except Exception as ex: err = repr(ex)[:120]
    return e, err, forget()

def work(fn, jobs):
    return [fn(j) for j in jobs]

def load_cache(path, redo=False):
    if redo or not os.path.isfile(path): return {}
    try: return json.load(open(path, encoding='utf-8'))
    except ValueError:
        print('  %s cannot be read: everything is drawn again' % path); return {}

def save_cache(path, cache):
    with open(path + '.tmp', 'w', encoding='utf-8') as f: json.dump(cache, f)
    os.replace(path + '.tmp', path)

def run_pool(fn, jobs, n, spec, label, seconds, take, save):
    """fn over jobs in n processes; take(result) for each one, save() every ten seconds and at the end, however it ends.
    True when it was stopped (Ctrl+C, --seconds). Ctrl+C is only written down and read between two results: as an exception
    it could come while cf.wait() holds the locks of all jobs, and the end then waited for them for ever"""
    import signal, concurrent.futures as cf
    from concurrent.futures.process import BrokenProcessPool
    if not jobs: return False
    t0, done, last, saved = time.time(), 0, 0, time.time()
    n = max(1, min(n, len(jobs), 61))                      # (Windows: at most 61)
    stop = []
    before = signal.signal(signal.SIGINT, lambda *a: stop.append(1))
    ex = cf.ProcessPoolExecutor(n, initializer=init, initargs=(spec,))
    todo = set()
    try:
        some = 8 if fn is measure_one else 1
        todo = {ex.submit(work, fn, jobs[i:i + some]) for i in range(0, len(jobs), some)}
        while todo:
            ready, _ = cf.wait(todo, timeout=1, return_when=cf.FIRST_COMPLETED)
            for f in ready:
                for r in f.result(): take(r); done += 1
                todo.discard(f)
            now = time.time()
            if done and (now - last > 1 or not todo):
                last, eta = now, (now - t0) / done * (len(jobs) - done)
                print('\r  %s: %d of %d  (%d:%02d left)   ' % (label, done, len(jobs), eta // 60, eta % 60), end='', flush=True)
            if now - saved > 10: save(); saved = now
            if seconds and now - t0 > seconds: stop.append(1)
            if stop: break
    except BrokenProcessPool:
        sys.exit('\nOne of the %d processes was ended from outside - mostly because the memory was full. What is done is kept: '
                 'start it again, with fewer processes (--jobs %d).' % (n, max(1, n // 2)))
    finally:
        print()
        save()
        ex.shutdown(wait=True, cancel_futures=True)        # the ones being made are finished
        for f in todo:
            if f.done() and not f.cancelled() and not f.exception():
                for r in f.result(): take(r)
        save()
        signal.signal(signal.SIGINT, before)
    return bool(stop)

# ---------------------------------------------------------------- main
def where(src, key):
    """the file a game path comes from and its time: '<name>|<mtime>', '' when there is none"""
    import loadorder
    k = loadorder._norm(key)
    if k in src.over: p = src.over[k].path
    elif k in src.loose: p = src.loose[k]
    elif k in src.arch: p = src.arch[k].path
    else: return ''
    try: return '%s|%d' % (os.path.basename(p).lower(), int(os.path.getmtime(p)))
    except OSError: return os.path.basename(p).lower()

def tex_signature(src, textures):
    """the same for the textures of a picture - a retexture makes it again"""
    return '%08x' % zlib.crc32('\n'.join(t + '|' + where(src, t) for t in textures).encode('utf-8', 'replace'))

def signature(src, key):
    """where the model comes from - a changed mod makes its picture again"""
    import cartridge
    if key.startswith('cartridge:'): return 'cartridge|' + cartridge.VERSION
    if key.startswith('generic:'):
        import generic; return 'generic|' + generic.VERSION
    import ibatch
    if key.startswith(('wl:', 'wr:')):              # weapons: measured again after the facing fix (w2: upright)
        return signature(src, ibatch.model_key(key)) + '|w2'
    return where(src, ibatch.model_key(key))

def main():
    ap = argparse.ArgumentParser(description='S.P.E.R.M. - item pictures for S.A.C.K., for your own load order')
    ap.add_argument('--mo2'); ap.add_argument('--profile'); ap.add_argument('--data'); ap.add_argument('--plugins')
    ap.add_argument('--game-data', help='MO2: the game\'s own Data folder, if MO2\'s gamePath is not right here')
    ap.add_argument('--out'); ap.add_argument('--jobs', type=int)
    ap.add_argument('--redo', action='store_true'); ap.add_argument('--seconds', type=float, default=0, help=argparse.SUPPRESS)
    ap.add_argument('--limit', type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument('--what', choices=('all', 'items', 'weapons'), default='all', help='only item pictures or only weapon icons')
    ap.add_argument('--quality', type=int, choices=(84, 168, 336), help='pixels a grid cell of the item pictures (default: you are asked; 168)')
    ap.add_argument('--sizes', help='your own item sizes (like sizes.ini); default: sizes_local.ini next to SPERM.bat')
    a = ap.parse_args()
    own_jobs, a.jobs = a.jobs, a.jobs or max(1, (os.cpu_count() or 2) - 1)
    print('S.P.E.R.M. - Static Prop & Equipment Render Module (S.A.C.K. item pictures, F.O.R.E.S.K.I.N. weapon icons)\n')
    spec = choose(a)
    if a.game_data: spec['game'] = os.path.dirname(os.path.abspath(a.game_data))
    t0 = time.time()
    print('Reading your load order ...')
    import loadorder, ibatch, shortname, cartridge, weapons
    global SHORT_OV
    SHORT_OV = shortname.overrides(os.path.join(HERE, 'shortnames.ini'))
    for p in (os.path.join(HERE, 'shortnames_local.ini'), os.path.join(HERE, '..', 'shortnames_local.ini')):    # the player's own win
        for d, own in zip(SHORT_OV, shortname.overrides(p)): d.update(own)
    no = missing(spec)
    if no: sys.exit(no)
    if a.what in ('all', 'items'):
        last = last_quality(os.path.join(out_folder(spec, a), CACHE))
        spec['quality'] = a.quality or (ask_quality(last) if sys.stdin and sys.stdin.isatty() else last)
        print('Item pictures: %d pixels a grid cell' % spec['quality'])
        t0 = time.time()                               # (not the time the question stood there)
    for l in cartridge.PROBLEMS: print('  not used:', l)
    src = open_source(spec)
    left_out = []
    def log(l): left_out.append(l); print(l)
    all_items = loadorder.items(src, log=log)
    if left_out: print('  %d plugin(s) left out: their items keep the Pip-Boy picture' % len(left_out))
    weapons.lay_down(src, all_items)
    stopped = False
    if a.what in ('all', 'weapons'): stopped = run_weapons(spec, src, a, all_items)
    if spec.get('quality', 0) > QUALITY and not own_jobs: a.jobs = max(1, a.jobs // 2)     # (up to 2 GB a process)
    if a.what in ('all', 'items') and not stopped: stopped = run_items(spec, src, a, t0, all_items)
    if stopped: print('\nStopped - run it again to go on.')

def run_weapons(spec, src, a, all_items):
    """F.O.R.E.S.K.I.N. weapon icons; True when stopped before the end"""
    import weapons
    ws = weapons.collect(src, all_items)
    out = out_folder(spec, a, weapons.MOD_NAME)
    cp = os.path.join(out, weapons.CACHE)
    os.makedirs(out, exist_ok=True)
    cache = load_cache(cp, a.redo)
    tex = cache.setdefault('#textures', {})            # EditorID -> [the textures' names, their signature]
    ov = weapons.overrides()
    want = {e: '%s|%s|%s' % (weapons.VERSION, signature(src, k), json.dumps(ov.get(e, {}), sort_keys=True)) for e, (k, _) in ws.items()}
    todo = [(e, ws[e][0], ws[e][1], ov.get(e, {}), out) for e in sorted(ws)
            if cache.get(e) != want[e] or (e in tex and tex_signature(src, tex[e][0]) != tex[e][1])
            or not all(os.path.isfile(p) for p in weapons.paths(out, e))]
    if a.limit: todo = todo[:a.limit]
    print('Weapon icons: %d weapons, %d to draw' % (len(ws), len(todo)))
    bad = []
    def take(r):
        e, err, used = r
        if err: bad.append((e, err)); cache.pop(e, None)
        else: cache[e] = want[e]; tex[e] = [used, tex_signature(src, used)]
    stopped = run_pool(draw_weapon, todo, a.jobs, spec, 'weapons drawn', a.seconds, take, lambda: save_cache(cp, cache))
    fp = os.path.join(out, '_sperm_failed_weapons.txt')
    if bad or (os.path.isfile(fp) and not stopped):
        with open(fp, 'w', encoding='utf-8') as f:
            for e, err in bad: f.write('%s %s %s\n' % (e, ws[e][0], err))
    if stopped: return True
    print('Weapon icons done: %d%s. Written to: %s' % (len(ws) - len(bad), (', %d failed - see _sperm_failed_weapons.txt' % len(bad)) if bad else '', out))
    if spec['mode'] == 'mo2':
        print('In Mod Organizer 2: press F5, tick "%s" and place it below F.O.R.E.S.K.I.N. (and its TTW Weapon Icons).\n' % weapons.MOD_NAME)
    return False

def run_items(spec, src, a, t0, all_items):
    """S.A.C.K. / B.A.N.K. item pictures and their index; True when stopped before the end"""
    import ibatch, shortname        # (shortname: lost when 1.1's run_items met main's short names)
    its = [r for r in all_items.values() if r['type'] in ibatch.KINDS and r['name'] and r['edid']]
    import sizes as sizes_mod
    ib_model = ibatch.model_key
    paths = sizes_mod.default_paths(HERE) + ([a.sizes] if a.sizes else [])
    ibatch.SIZES = sizes_mod.load(paths)
    for l in ibatch.SIZES.problems: print('  item sizes:', l)
    ibatch.borrow_models(its)
    jobs = {}
    for r in its:
        k = ibatch.picture_key(r)
        if k and (ib_model(k) is None or ib_model(k) in src): jobs.setdefault(ibatch.picture_id(k), (k, []))[1].append(r)
    print('  %d plugins, %d items, %d different pictures (%d ammo as one cartridge, %d keys / notes / cards without a model as a made-up one) (%.0f s)' % (
        len(src.plugins), len(its), len(jobs), sum(len(rs) for k, rs in jobs.values() if k.startswith('cartridge:')),
        sum(len(rs) for k, rs in jobs.values() if k.startswith('generic:')), time.time() - t0))
    print('  item sizes from:', ', '.join(paths) or '(built in)')
    out = out_folder(spec, a)
    pics_dir = os.path.join(out, REL_PIC)
    os.makedirs(pics_dir, exist_ok=True)
    cp = os.path.join(out, CACHE)
    take_over_old(spec, a, out, pics_dir, cp)
    cache = load_cache(cp, a.redo)
    cache['#quality'] = spec['quality']                # the next run's Enter
    for f in os.listdir(pics_dir):
        if f.endswith('.tmp'): os.remove(os.path.join(pics_dir, f))          # left by a run that was ended half-way
    sig = {p: signature(src, k) for p, (k, _) in jobs.items()}
    stale = [p for p in cache if p in sig and cache[p].get('sig') != sig[p]]
    for p in stale:                                   # its model changed: measure and draw again
        for f in os.listdir(pics_dir):
            if f.startswith(p): os.remove(os.path.join(pics_dir, f))
        del cache[p]
    if a.redo:
        for f in os.listdir(pics_dir):
            if f.endswith('.dds'): os.remove(os.path.join(pics_dir, f))
    # 1. sizes
    # a model that could not be read is tried again every run (a newer S.P.E.R.M. may read it: 1.3 the Nuclear
    # Sunset Jet and the STARS Daniel's hat)
    todo = [(p, jobs[p][0]) for p in sorted(jobs) if not good_size(cache.get(p, {}).get('size'))]
    if a.limit: todo = todo[:a.limit]
    if todo:
        print('Measuring %d models ...' % len(todo))
        def take(r): cache[r[0]] = {'size': r[1], 'sig': sig[r[0]]}
        if run_pool(measure_one, todo, a.jobs, spec, 'measured', a.seconds, take, lambda: save_cache(cp, cache)): return True
    # 2. the index: the size curve fitted to the anchor items as this game's models are, then every item's cells
    measured = {r['edid']: cache[p]['size'] for p, (key, rs) in jobs.items() if good_size(cache.get(p, {}).get('size')) for r in rs}
    fa, fp, pts = ibatch.SIZES.fit(measured)
    print('  cells = %.4f x size ^ %.3f (from %d anchor items)' % (fa, fp, len(pts)))
    pics, lines, renamed = {}, [], []
    for p, (key, rs) in jobs.items():
        v = cache.get(p, {}).get('size')
        if not good_size(v): continue
        for r in rs:
            w, h = ibatch.cells(v[0], v[1], r)
            lines.append((r['edid'], p, w, h, r.get('cat', 0), shortname.for_item(r, w, SHORT_OV) or '-')); pics.setdefault(p, set()).add((w, h))
            for e in ibatch.hard_ids(r): lines.append((e,) + lines[-1][1:])   # Bobby Pin, caps: by form id too
            for e in sorted(r.get('aliases', ())): renamed.append((e,) + lines[-1][1:])   # an EditorID an override changed
    first = {p: sorted(s)[0] for p, s in pics.items()}
    name = lambda p, w, h: p if (w, h) == first[p] else '%s_%dx%d' % (p, w, h)
    ini = os.path.join(out, REL_INI)
    os.makedirs(os.path.dirname(ini), exist_ok=True)
    seen = {}
    for e, p, w, h, c, sn in lines: seen[e.lower()] = (e, name(p, w, h), w, h, c, sn)
    for e, p, w, h, c, sn in renamed:                  # never over a form that has this EditorID now
        if e and e.lower() not in seen: seen[e.lower()] = (e, name(p, w, h), w, h, c, sn)
    def write_index():
        """only items whose picture is there: the others show their Pip-Boy picture"""
        there = {f.lower() for f in os.listdir(pics_dir)}
        rows = sorted((x for x in seen.values() if x[1].lower() + '.dds' in there), key=lambda x: x[0].lower())
        with open(ini + '.tmp', 'w', encoding='cp1252', errors='replace', newline='\r\n') as f:
            f.write('; Item pictures for this load order (S.A.C.K., B.A.N.K.), made by S.P.E.R.M. - from your own game files, do not share.\n[Icon]\n')
            for e, n, w, h, c, sn in rows: f.write('%s=%s,%d,%d,%d\n' % (e, n, w, h, c))
            f.write('\n[Short]\n')
            for e, n, w, h, c, sn in rows: f.write('%s=%s\n' % (e, sn))
        os.replace(ini + '.tmp', ini)
        return len(rows)
    # 3. the pictures - one that is there but was drawn at another size (or before this version) is drawn again
    import cartridge
    # a new cartridge VERSION draws only the cartridges again
    import generic
    ver = lambda k: ('|' + cartridge.VERSION) if k.startswith('cartridge:') else ('|' + generic.VERSION) if k.startswith('generic:') else ''
    want = lambda w, h, p: stamp(w, h, ibatch.STYLE, spec['quality'], ver(jobs[p][0]))
    def current(p, w, h):
        n = name(p, w, h)
        if not os.path.isfile(os.path.join(pics_dir, n + '.dds')) or cache[p].get('drawn', {}).get(n) != want(w, h, p): return False
        t = cache[p].get('tex')                      # [the textures' names, their signature]; not there before 1.4
        return not t or tex_signature(src, t[0]) == t[1]
    todo = [(name(p, w, h), jobs[p][0], w, h, os.path.join(pics_dir, name(p, w, h) + '.dds'))
            for p in sorted(pics) for w, h in sorted(pics[p])
            if not current(p, w, h)]
    if a.limit: todo = todo[:a.limit]
    total = sum(len(s) for s in pics.values())
    bad = []
    if todo:
        print('Drawing %d pictures (%d already there) with %d processes ...' % (len(todo), total - len(todo), a.jobs))
        write_index()
        of = {name(p, w, h): (p, w, h) for p in pics for w, h in pics[p]}
        def take(r):
            n, err, used = r
            p, w, h = of[n]
            if err: bad.append((p, err)); cache[p].get('drawn', {}).pop(n, None); return
            t = [used, tex_signature(src, used)]
            if cache[p].get('tex', t) != t: cache[p]['drawn'] = {}       # its other sizes have the old textures still
            cache[p]['tex'] = t
            cache[p].setdefault('drawn', {})[n] = want(w, h, p)
        if run_pool(draw_one, todo, a.jobs, spec, 'drawn', a.seconds, take, lambda: save_cache(cp, cache)):
            write_index(); return True
    listed = write_index()
    # every item left without a picture, and why (models that could not be read or drawn) - also the old file goes
    unread = [(p, cache[p]['size']) for p in sorted(jobs) if isinstance(cache.get(p, {}).get('size'), str)]
    gaps = unread + bad
    fp = os.path.join(out, '_sperm_failed.txt')
    if gaps or os.path.isfile(fp):
        with open(fp, 'w', encoding='utf-8') as f:
            f.write('; items S.P.E.R.M. could not make a picture for - they show their Pip-Boy picture\n')
            for p, e in gaps:
                f.write('%s %s %s - %s\n' % (p, jobs[p][0], e, ', '.join(sorted(r['edid'] for r in jobs[p][1]))))
    if unread:
        print('  %d models could not be read (%d items without a picture) - see _sperm_failed.txt' % (len(unread), sum(len(jobs[p][1]) for p, _ in unread)))
    print('\nDone: %d items, %d pictures%s (%.0f s).' % (listed, total - len(bad), (', %d failed - see _sperm_failed.txt' % len(bad)) if bad else '', time.time() - t0))
    print('Written to:', out)
    if spec['mode'] == 'mo2':
        print('In Mod Organizer 2: press F5 (refresh) and tick "%s" (anywhere below F.O.R.E.S.K.I.N.).' % MOD_NAME)
        if os.path.isdir(os.path.join(spec['mods'], OLD_MOD_NAME)):
            print('Its pictures are in the new mod now: you can untick (or remove) the old "%s".' % OLD_MOD_NAME)
    return False

if __name__ == '__main__':
    mp.freeze_support()
    try:
        main()
    except KeyboardInterrupt:
        print('\nStopped - run it again to go on.')
