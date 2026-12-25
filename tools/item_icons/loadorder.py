"""S.A.C.K. item icons for a player's own load order: the game's files as the game sees them, and every item of the
active plugins (a later plugin's record wins).
Two sources, the rest of the tool does not care which:
  MO2(game folder, profile)  reads Mod Organizer 2's profile itself: enabled mods of modlist.txt (top = wins), their
                             loose files over the BSAs, the BSAs of the profile's archives.txt (MO2's own list; else the
                             ini's archive list) and of the active plugins, a later one winning, the stock game's Data
                             folder last. A BSA with an <name>.override file beside it wins over loose files (xNVSE).
  Data(Data folder, plugins.txt)  a real Data folder - Vortex, a manual install, or this tool started from MO2's
                             executables list (MO2 then shows it the merged folder). For the player's version."""
import os, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import count                                   # the detail-icons tools on the path
import esm, itemcat

import zlib

class BSA:
    """Fallout 3 / New Vegas BSA (version 104) and Oblivion's (103 - some New Vegas mods still ship one, e.g.
    CaliberX.bsa): the same layout; only in 104 does archive flag 0x100 mean "a file name before the data"."""
    def __init__(self, path):
        self.path, self.files = path, {}
        with open(path, 'rb') as f:
            magic, ver, foff, aflags, nfold, nfile, tfold, tfile, fflags, _ = struct.unpack('<4sIIIIIIIHH', f.read(36))
            assert magic == b'BSA\0' and ver in (103, 104), (magic, ver)
            self.ver, self.aflags = ver, aflags
            folders = [struct.unpack('<QII', f.read(16)) for _ in range(nfold)]
            recs = []
            for h, count, off in folders:
                name = ''
                if aflags & 1:
                    n = f.read(1)[0]; name = f.read(n)[:-1].decode('cp1252')
                for _ in range(count):
                    fh, size, off2 = struct.unpack('<QII', f.read(16)); recs.append((name, size, off2))
            names = f.read(tfile).split(b'\0')
            for (folder, size, off), n in zip(recs, names):
                comp = bool(aflags & 4) ^ bool(size & 0x40000000)
                self.files[(folder + '\\' + n.decode('cp1252')).lower()] = (off, size & 0x3FFFFFFF, comp)
    def read(self, p):
        off, size, comp = self.files[p.lower().replace('/', '\\')]
        with open(self.path, 'rb') as f:
            f.seek(off); data = f.read(size)
        if self.ver == 104 and self.aflags & 0x100:
            data = data[1 + data[0]:]
        if comp: data = zlib.decompress(data[4:])
        return data

def _norm(p): return p.replace('/', '\\').lower()

class _Holder:
    """what render3d / Nif callers expect from files[key]: an object with read(key)"""
    def __init__(self, src): self.src = src
    def read(self, key): return self.src.read(key)

class Source:
    """files[key] / key in files / read(key) over the merged game files (keys: lower case, backslashes)"""
    def __init__(self):
        self.loose, self.arch, self.plugins, self.plugin_paths, self.archives = {}, {}, [], {}, []
        self.over = {}                                     # files of BSAs that win over loose files (.override)
    def __contains__(self, key): key = _norm(key); return key in self.loose or key in self.arch or key in self.over
    def __getitem__(self, key):
        if key not in self: raise KeyError(key)
        return _Holder(self)
    def read(self, key):
        key = _norm(key)
        if key in self.over: return self.over[key].read(key)
        if key in self.loose:
            with open(self.loose[key], 'rb') as f: return f.read()
        return self.arch[key].read(key)
    def _scan_loose(self, root):
        for top in os.listdir(root):
            if top.lower() not in ('meshes', 'textures'): continue
            base = os.path.join(root, top)
            for d, _, fs in os.walk(base):
                rel = os.path.relpath(d, root)
                for f in fs:
                    self.loose[_norm(os.path.join(top.lower(), os.path.relpath(os.path.join(d, f), base)))] = os.path.join(d, f)
    def _load_archives(self, bsa_paths, ini_list, overrides=()):
        """bsa_paths: {lower file name: path}. Loaded: the ini's / MO2's list first, then the plugins' own, in plugin
        order. overrides: lower names of BSAs whose files win over loose files."""
        order = []
        for n in ini_list:
            if n.lower() in bsa_paths and n.lower() not in order: order.append(n.lower())
        for p in self.plugins:
            stem = os.path.splitext(p)[0].lower()
            for n in sorted(bsa_paths):
                if (n == stem + '.bsa' or n.startswith(stem + ' - ')) and n not in order: order.append(n)
        self.archives = order
        for n in order:
            try: a = BSA(bsa_paths[n])
            except Exception as ex:
                print('  BSA not read:', n, repr(ex)[:80]); continue
            for k in a.files: self.arch[k] = a
            if n in overrides:
                for k in a.files: self.over[k] = a

class Data(Source):
    def __init__(self, data, plugins_txt, ini_list=()):
        super().__init__()
        self._scan_loose(data)
        bsas = {f.lower(): os.path.join(data, f) for f in os.listdir(data) if f.lower().endswith('.bsa')}
        self.plugin_paths = {f.lower(): os.path.join(data, f) for f in os.listdir(data) if f.lower().endswith(('.esm', '.esp'))}
        self.plugins = _read_plugins(plugins_txt, self.plugin_paths)
        self._load_archives(bsas, ini_list or _ini_archives(None))

class MO2(Source):
    def __init__(self, game, profile, stock_data):
        super().__init__()
        prof = os.path.join(game, 'profiles', profile)
        mods = []
        for line in open(os.path.join(prof, 'modlist.txt'), encoding='utf-8', errors='replace'):
            line = line.rstrip('\r\n')
            if line.startswith('+'): mods.append(line[1:])
        self.mods = mods                                          # top of the list = wins
        roots = [stock_data] + [os.path.join(game, 'mods', m) for m in reversed(mods)] + [os.path.join(game, 'overwrite')]   # low to high
        bsas, over = {}, set()
        for r in roots:
            if not os.path.isdir(r): continue
            self._scan_loose(r)
            for f in os.listdir(r):
                lf = f.lower()
                if lf.endswith('.bsa'): bsas[lf] = os.path.join(r, f)
                elif lf.endswith('.override'): over.add(lf[:-len('.override')] + '.bsa')
                elif lf.endswith(('.esm', '.esp')): self.plugin_paths[lf] = os.path.join(r, f)
        self.plugins = _read_plugins(os.path.join(prof, 'plugins.txt'), self.plugin_paths)
        listed = os.path.join(prof, 'archives.txt')
        if os.path.isfile(listed):
            order = [l.strip() for l in open(listed, encoding='utf-8', errors='replace') if l.strip() and not l.startswith('#')]
        else:
            order = _ini_archives(os.path.join(prof, 'fallout.ini'))
        self._load_archives(bsas, order, over)

def _read_plugins(path, known=()):
    """the plugin names of a plugins.txt. The game writes it in the code page of the PC, tools often in UTF-8: a name is
    read in the first encoding that gives a plugin that is there (known: lower case names)"""
    import locale
    encs = ['utf-8', locale.getpreferredencoding(False), 'cp1252', 'cp1251', 'cp1250', 'cp932', 'gbk', 'big5', 'cp949', 'cp1253', 'cp1254']
    out = []
    data = open(path, 'rb').read()
    for line in data[3 if data.startswith(b'\xef\xbb\xbf') else 0:].splitlines():
        line = line.strip().lstrip(b'*')
        if not line or line.startswith(b'#'): continue
        names = []
        for e in encs:
            try: names.append(line.decode(e))
            except (UnicodeDecodeError, LookupError): pass
        out.append(next((n for n in names if n.lower() in known), names[0] if names else line.decode('utf-8', 'replace')))
    return out

def _ini_archives(ini):
    names = ['Fallout - Invalidation.bsa', 'Fallout - Textures.bsa', 'Fallout - Textures2.bsa', 'Fallout - Meshes.bsa',
             'Fallout - Voices1.bsa', 'Fallout - Sound.bsa', 'Fallout - Misc.bsa']
    if ini and os.path.isfile(ini):
        for line in open(ini, encoding='utf-8', errors='replace'):
            m = re.match(r'\s*sarchivelist\s*=\s*(.*)', line, re.I)
            if m: names = [n.strip() for n in m.group(1).split(',') if n.strip()]
    return names

KINDS = [b'ARMO', b'AMMO', b'ALCH', b'MISC', b'BOOK', b'KEYM', b'NOTE', b'IMOD', b'CHIP', b'CCRD', b'CMNY', b'WEAP']

def items(src, log=print):
    """{(origin plugin, form index): item} over the active plugins, a later plugin's record winning"""
    out = {}
    text = lambda b: b.rstrip(b'\0').decode('cp1252', 'replace')          # (a name in UTF-8 / Shift-JIS has bytes cp1252 lacks)
    for p in src.plugins:
        path = src.plugin_paths.get(p.lower())
        if not path: log('  plugin not found: ' + p); continue
        try: recs, origin = itemcat.records(path, set(KINDS))
        except Exception as ex:
            log('  plugin not read: %s %s' % (p, repr(ex)[:80])); continue
        for key, (t, subs, flags) in recs.items():
            e = text(subs.get(b'EDID', b''))
            m = {k.decode(): text(subs[k]) for k in (b'MODL', b'MOD2', b'MOD3', b'MOD4') if k in subs}
            biped = struct.unpack_from('<I', subs[b'BMDT'], 0)[0] if t == b'ARMO' and len(subs.get(b'BMDT', b'')) >= 4 else 0
            # the EditorIDs this form had in earlier plugins: an override may rename it (Caliber.esm AmmoFatMans ->
            # ammoFatMan, STARS OutfitWastelandHat01 -> HelmetMotorcycle) while GetEditorID in game still gives the old
            # one (B.A.N.K. found 4 such items only in the old S.A.C.K. set, 2026-12-15) - the index has them too
            old = out.get(key)
            alias = (old.get('aliases', set()) | {old['edid']}) - {e} if old and old.get('edid') else set()
            out[key] = dict(type=t.decode(), edid=e, name=text(subs.get(b'FULL', b'')),
                            models=m, plugin=p, biped=biped, cat=itemcat.category(t, subs, flags))
            if t == b'AMMO' and len(subs.get(b'DAT2', b'')) >= 16:          # the case it leaves (hand-load MISC item)
                cf = struct.unpack_from('<I', subs[b'DAT2'], 12)[0]
                if cf: out[key]['casing_key'] = origin(cf)
            out[key]['fid'] = key                                          # (origin plugin, form index)
            if alias: out[key]['aliases'] = alias
            if t == b'WEAP':                                               # animation type, flags (0x80 = not playable)
                d = subs.get(b'DNAM', b'')
                out[key]['anim'], out[key]['dflags'] = (struct.unpack_from('<I', d, 0)[0], d[12]) if len(d) >= 13 else (0, 0)
            if t == b'NOTE' and subs.get(b'DATA'):                         # 0 sound, 1 text, 2 image, 3 voice
                out[key]['note'] = subs[b'DATA'][0]
    for r in out.values():                     # the case's EditorID / name (S.P.E.R.M. ammo: a hint at the calibre)
        c = out.get(r.pop('casing_key', None))
        if c: r['casing'] = (c['edid'], c['name'])
    return out

if __name__ == '__main__':
    import time, collections
    t = time.time()
    import batch as wbatch
    game = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'game'))
    prof = sys.argv[1] if len(sys.argv) > 1 else re.search(r'selected_profile=@ByteArray\((.*)\)', open(os.path.join(game, 'ModOrganizer.ini'), encoding='utf-8', errors='replace').read()).group(1)
    src = MO2(game, prof, wbatch.find_data())
    print('profile %s: %d mods, %d plugins, %d loose files, %d archives (%d files) - %.1f s' % (prof, len(src.mods), len(src.plugins), len(src.loose), len(src.archives), len(src.arch), time.time() - t))
    it = items(src)
    named = [r for r in it.values() if r['name'] and r['edid']]
    c = collections.Counter(r['type'] for r in named)
    print('%d named items %s - %.1f s' % (len(named), dict(c.most_common()), time.time() - t))
